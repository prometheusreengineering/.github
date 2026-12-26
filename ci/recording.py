#!/usr/bin/env python3
"""Recorded sessions: publishes them from a data repository, and replays them to a patch's games.

A minecraft-<client>-data repository signs the plain client in with the test account a few times a day and publishes
what the client's servers sent, without the account's own data, on its `snapshot` branch: one commit, replaced each
time, holding the recording, the jar that replays it on loopback, and manifest.json.

In a patch's workflow:

  recording.py fetch <owner/repo> <dir> [--max-age <hours>]
  recording.py start <dir> --jar <name> --ready <port or file> [--java <java>] [-- <the jar's arguments>...]
  recording.py finish <dir> --unanswered <file> [--changes <file>]

In a data repository's record workflow:

  recording.py remember <catalog.json> <cosmetics.json> [--gone <gone.json>]
  recording.py publish <dir>
  recording.py alert --result <success|failure> [--title <title>] --body <file>

fetch downloads the snapshot as one archive, so its files always belong together. Run it once per run, in the build
job, and hand <dir> to the game jobs as an artifact: then every game replays the same session. A snapshot older than
--max-age (48) warns instead of failing: it still tests the patch.

start runs <dir>/<jar> in the background and waits until its port on 127.0.0.1 answers, or its file exists. The
replay outlives the step; its output goes to <dir>/replay.log, its process id to <dir>/replay.pid.

finish stops the replay and lists in the job summary what the recording couldn't answer. It fails if --changes, the
file where the replay writes the requests the patch should have answered itself (an equip, an emote), has any: a
player's change would have reached the client's servers.

remember merges a catalog, a JSON object of cosmetics by id, into the repository's list of every cosmetic the client has
ever had, and commits that to the default branch: one the client stops listing stays, and the patch still has it.
With --gone, those are also written to a file of their own, for a patch that only needs them and not the whole list.

publish pushes <dir> as the snapshot branch's only commit. alert opens an issue when a second recording in a row
failed, with <file> as its text after the link to the run, and closes it at the next success. All three need GH_TOKEN.

Standard library only, on Linux and Windows.
"""

import argparse
import datetime
import io
import json
import os
import pathlib
import re
import shutil
import signal
import socket
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request

BOT = ("github-actions[bot]", "41898282+github-actions[bot]@users.noreply.github.com")
WINDOWS = os.name == "nt"


def summary(text):
    print(text)
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(text + "\n")


def download(url):
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                return response.read()
        except OSError as e:
            if attempt == 4:
                raise SystemExit(f"::error::{url}: {e}")
            time.sleep(5 * (attempt + 1))


def fetch(args):
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", args.repo):
        raise SystemExit(f"::error::{args.repo} isn't <owner>/<repo>")
    archive = download(f"https://codeload.github.com/{args.repo}/tar.gz/refs/heads/snapshot")
    args.dir.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(archive)) as files:
        for member in files:
            # <repo>-snapshot/<file>: the snapshot is flat, and anything else in it is none of ours
            name = pathlib.PurePosixPath(member.name)
            if member.isfile() and len(name.parts) == 2:
                (args.dir / name.name).write_bytes(files.extractfile(member).read())
    manifest = json.loads((args.dir / "manifest.json").read_text(encoding="utf-8"))
    recorded = datetime.datetime.fromisoformat(manifest["recordedAt"].replace("Z", "+00:00"))
    age = (datetime.datetime.now(datetime.timezone.utc) - recorded).total_seconds() / 3600
    summary(f"Replaying the session [recorded {manifest['recordedAt']}]({manifest['run']}) by {args.repo}.")
    if age > args.max_age:
        print(f"::warning::The recorded session is {age:.0f} h old. Check {args.repo}'s Record workflow and its issues.")


def ready(target):
    if not target.isdigit():
        return os.path.exists(target)
    try:
        socket.create_connection(("127.0.0.1", int(target)), timeout=1).close()
        return True
    except OSError:
        return False


def launch(command, log):
    """Starts command so that it outlives this step, and returns its process id."""
    if not WINDOWS:
        with open(log, "wb") as out:
            return subprocess.Popen(command, stdout=out, stderr=subprocess.STDOUT, start_new_session=True).pid
    # The runner ends every process a step started (a job object) with the step. One started through WMI is outside it.
    # It gets the machine's environment, not the step's, hence java's full path.
    line = f'cmd /c "{subprocess.list2cmdline(command)} > {subprocess.list2cmdline([str(log)])} 2>&1"'
    script = ("$r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments "
              "@{ CommandLine = $env:REPLAY_COMMAND; CurrentDirectory = $env:REPLAY_DIR }; "
              "if ($r.ReturnValue -ne 0) { exit 1 }; $r.ProcessId")
    result = subprocess.run(["powershell", "-NoProfile", "-Command", script], check=True, capture_output=True, text=True,
                            env={**os.environ, "REPLAY_COMMAND": line, "REPLAY_DIR": os.getcwd()})
    return int(result.stdout)


def start(args):
    if ready(args.ready):
        raise SystemExit(f"::error::{args.ready} is already there, so the replay's start couldn't be told from it")
    java = args.java or (os.path.join(os.environ["JAVA_HOME"], "bin", "java") if "JAVA_HOME" in os.environ else "java")
    java = shutil.which(java) or java
    log = args.dir / "replay.log"
    pid = launch([java, "-jar", str(args.dir / args.jar), *args.arguments], log)
    (args.dir / "replay.pid").write_text(str(pid))
    for _ in range(120):
        if ready(args.ready):
            print(log.read_text(encoding="utf-8", errors="replace"))
            return
        time.sleep(0.5)
    print(log.read_text(encoding="utf-8", errors="replace"))
    raise SystemExit("::error::The replay did not start")


def alive(pid):
    if WINDOWS:
        listed = subprocess.run(["tasklist", "/NH", "/FI", f"PID eq {pid}"], capture_output=True, text=True).stdout
        return str(pid) in listed.split()
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False


def stop(pid):
    """Ends the replay and waits for it, so the files it writes are complete and its port is free."""
    if WINDOWS:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True)
    elif alive(pid):
        os.kill(pid, signal.SIGTERM)
    for _ in range(40):
        if not alive(pid):
            return
        time.sleep(0.25)
    print(f"::warning::The replay (process {pid}) didn't stop")


def lines(path):
    return [line for line in path.read_text(encoding="utf-8").splitlines() if line] if path and path.exists() else []


def finish(args):
    pid = args.dir / "replay.pid"
    if pid.exists():
        stop(int(pid.read_text()))
        pid.unlink()
    unanswered, changes = lines(args.unanswered), lines(args.changes)
    if unanswered:
        summary("### Requests the recording had no answer for\n```\n" + "\n".join(unanswered) + "\n```")
    if changes:
        summary("### Changes that reached the client's server\n```\n" + "\n".join(changes) + "\n```")
        raise SystemExit("::error::The patch let a player's change through to the client's server")


def git(folder, *args):
    subprocess.run(["git", "-C", str(folder), *args], check=True)


def merge(known, catalog):
    """known with catalog's cosmetics added or updated, and what changed, in words."""
    if not catalog or not all(isinstance(entry, dict) for entry in catalog.values()):
        raise SystemExit("::error::The catalog is empty or isn't an object of cosmetics by id")
    new = sorted(catalog.keys() - known.keys())
    changed = sorted(i for i in catalog.keys() & known.keys() if catalog[i] != known[i])
    said = [f"{verb} {len(ids)}" for verb, ids in (("add", new), ("update", changed)) if ids]
    return {**known, **catalog}, " and ".join(said), new


def write(path, cosmetics):
    """One line each, so a commit shows which cosmetics changed."""
    rows = ",\n".join(f"{json.dumps(i)}: {json.dumps(cosmetics[i], ensure_ascii=False, sort_keys=True)}"
                      for i in sorted(cosmetics))
    path.write_text("{\n" + rows + "\n}\n", encoding="utf-8", newline="\n")


def remember(args):
    catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
    repo, token = os.environ["GITHUB_REPOSITORY"], os.environ["GH_TOKEN"]
    # On top of the branch as it is now: a commit may have landed during the run.
    branch = os.environ.get("GITHUB_REF_NAME", "main")
    git(".", "fetch", "-q", "origin", branch)
    git(".", "checkout", "-q", "-B", branch, f"origin/{branch}")
    known = json.loads(args.list.read_text(encoding="utf-8")) if args.list.exists() else {}
    merged, said, new = merge(known, catalog)
    gone = known.keys() - catalog.keys()
    write(args.list, merged)
    files = [str(args.list)]
    if args.gone:
        write(args.gone, {i: known[i] for i in gone})
        files.append(str(args.gone))
    git(".", "add", *files)
    if subprocess.run(["git", "diff", "--cached", "--quiet"]).returncode == 0:
        print(f"No new cosmetics; {len(known)} known, {len(gone)} no longer listed.")
        return
    said = said or f"{len(gone)} no longer listed"
    summary(f"### Cosmetics: {said}\n```\n" + "\n".join(new) + "\n```")
    git(".", "-c", f"user.name={BOT[0]}", "-c", f"user.email={BOT[1]}", "commit", "-q", "-m", f"cosmetics: {said}")
    git(".", "push", "-q", f"https://x-access-token:{token}@github.com/{repo}.git", f"HEAD:{branch}")


def publish(args):
    json.loads((args.dir / "manifest.json").read_text(encoding="utf-8"))["recordedAt"]
    repo, token = os.environ["GITHUB_REPOSITORY"], os.environ["GH_TOKEN"]
    with tempfile.TemporaryDirectory() as folder:
        shutil.copytree(args.dir, folder, dirs_exist_ok=True)
        git(folder, "init", "-q", "-b", "snapshot")
        git(folder, "add", ".")
        git(folder, "-c", f"user.name={BOT[0]}", "-c", f"user.email={BOT[1]}", "commit", "-q", "-m", "snapshot")
        # One commit, replaced each time: readers see the old files or the new ones, and no history piles up.
        git(folder, "push", "-q", "-f", f"https://x-access-token:{token}@github.com/{repo}.git", "snapshot")


def gh(*args):
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout.strip()


def alert(args):
    run, repo = os.environ["GITHUB_RUN_ID"], os.environ["GITHUB_REPOSITORY"]
    os.environ["GH_REPO"] = repo
    url = f"{os.environ['GITHUB_SERVER_URL']}/{repo}/actions/runs/{run}"
    issues = json.loads(gh("issue", "list", "--state", "open", "--limit", "200", "--json", "number,title"))
    number = next((str(i["number"]) for i in issues if i["title"] == args.title), None)
    if args.result == "success":
        if number:
            gh("issue", "close", number, "--comment", f"Recording works again: {url}")
        return
    if number:
        print(f"Issue #{number} is already open.")
        return
    # One failure is usually a blip, e.g. Maven Central rate-limiting the runner. An expired login or a broken recorder
    # fails every run, so only the second in a row counts.
    workflow = gh("api", f"repos/{repo}/actions/runs/{run}", "--jq", ".workflow_id")
    runs = json.loads(gh("run", "list", "--workflow", workflow, "--status", "completed", "--limit", "20",
                         "--json", "databaseId,conclusion"))
    earlier = [r["conclusion"] for r in runs
               if str(r["databaseId"]) != run and r["conclusion"] in ("success", "failure")]
    if earlier[:1] != ["failure"]:
        print("The first failure in a row, so no issue yet.")
        return
    body = f"Recording failed twice in a row, most recently: {url}\n\n{args.body.read_text(encoding='utf-8')}"
    print(gh("issue", "create", "--title", args.title, "--label", "bug", "--body", body))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("fetch")
    p.add_argument("repo")
    p.add_argument("dir", type=pathlib.Path)
    p.add_argument("--max-age", type=float, default=48)
    p = commands.add_parser("start")
    p.add_argument("dir", type=pathlib.Path)
    p.add_argument("--jar", required=True)
    p.add_argument("--ready", required=True)
    p.add_argument("--java")
    p = commands.add_parser("finish")
    p.add_argument("dir", type=pathlib.Path)
    p.add_argument("--unanswered", type=pathlib.Path, required=True)
    p.add_argument("--changes", type=pathlib.Path)
    p = commands.add_parser("remember")
    p.add_argument("catalog", type=pathlib.Path)
    p.add_argument("list", type=pathlib.Path)
    p.add_argument("--gone", type=pathlib.Path)
    p = commands.add_parser("publish")
    p.add_argument("dir", type=pathlib.Path)
    p = commands.add_parser("alert")
    p.add_argument("--result", required=True)
    p.add_argument("--title", default="Recording is failing")
    p.add_argument("--body", type=pathlib.Path, required=True)
    argv = sys.argv[1:]
    split = argv.index("--") if "--" in argv else len(argv)
    args = parser.parse_args(argv[:split])
    args.arguments = argv[split + 1:]
    globals()[args.command](args)


if __name__ == "__main__":
    main()
