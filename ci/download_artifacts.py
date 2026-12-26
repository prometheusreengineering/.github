"""Downloads a workflow run's artifacts, each into <dir>/<name>/: python3 -I download_artifacts.py <run id> <dir> <name or pattern>...

A re-run of the failed jobs keeps the first attempt's artifacts next to its own, under the same names. `gh run download`
unpacks both into one folder in no useful order, so the failed attempt's results could win. This takes only the newest
artifact of each name.

Needs GH_TOKEN and GITHUB_REPOSITORY. Exits with 1 if the run has nothing that matches.
"""

import fnmatch
import json
import os
import subprocess
import sys
import tempfile
import zipfile


def gh(*args, **kwargs):
    return subprocess.run(["gh", "api", *args], check=True, **kwargs)


def newest(artifacts, patterns):
    """The newest unexpired artifact of each name that matches a pattern, by name."""
    chosen = {}
    for artifact in sorted(artifacts, key=lambda a: (a["created_at"], a["id"])):
        if not artifact["expired"] and any(fnmatch.fnmatchcase(artifact["name"], p) for p in patterns):
            chosen[artifact["name"]] = artifact
    return chosen


def main():
    run, folder, *patterns = sys.argv[1:]
    repo = os.environ["GITHUB_REPOSITORY"]
    pages = gh("--paginate", "--slurp", f"repos/{repo}/actions/runs/{run}/artifacts?per_page=100", stdout=subprocess.PIPE)
    chosen = newest([a for page in json.loads(pages.stdout) for a in page["artifacts"]], patterns)
    if not chosen:
        print(f"Run {run} has no artifact named {', '.join(patterns)}")
        return 1
    for name, artifact in sorted(chosen.items()):
        with tempfile.TemporaryFile() as archive:
            gh(f"repos/{repo}/actions/artifacts/{artifact['id']}/zip", stdout=archive)
            # A fork's run made these: zipfile keeps every file inside the folder and never creates a symbolic link.
            with zipfile.ZipFile(archive) as files:
                files.extractall(os.path.join(folder, name))
        print(f"{name} ({artifact['created_at']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
