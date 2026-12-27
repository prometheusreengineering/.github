#!/usr/bin/env python3
"""Writes the badges no test run makes, as shields.io endpoints for badges/render.js to draw.

  org_badges.py <out>

  <out>/<repository>/downloads.json   every download of every release, for the repositories in DOWNLOADS
  <out>/<repository>/<workflow>.json  whether the workflow's last run on main passed, for those in WORKFLOWS
  <out>/discord.json                  a fixed badge: an online count would be out of date most of the time

badges.yml runs it every hour and puts the SVGs on this repository's badges branch, which the READMEs show. A repository
whose README gets one of these badges is added here first. Any request that fails ends the script, so the badges stay
as they are until the next run.

GITHUB_TOKEN and GITHUB_API_URL come from Actions; the token only reads public repositories.
Only the standard library.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

OWNER = "prometheusreengineering"
DOWNLOADS = ("minecraft-badlion", "minecraft-dawn", "minecraft-essential", "minecraft-labyclient", "minecraft-lunar",
             "minecraft-polyplus", "prometheus-minecraft", "verity")
WORKFLOWS = {name: ("record", "build") for name in (
    "minecraft-dawn-data", "minecraft-essential-data", "minecraft-labyclient-data", "minecraft-lunar-data",
    "minecraft-polyplus-data")}
DISCORD = {"schemaVersion": 1, "label": "", "message": "Discord", "color": "#5865f2"}
# What a run says about the workflow. Any other conclusion (cancelled, skipped) says nothing, so an older run counts.
CONCLUSIONS = {"success": ("passing", "brightgreen"), "failure": ("failing", "red"), "timed_out": ("failing", "red"),
               "startup_failure": ("failing", "red")}


def get(path, attempts=3):
    url = os.environ.get("GITHUB_API_URL", "https://api.github.com") + path
    request = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "prometheus-org-badges",
    })
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.load(response)
        except urllib.error.HTTPError as e:
            if e.code < 500 or attempt == attempts:
                raise SystemExit("%s: HTTP %d" % (path, e.code))
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if attempt == attempts:
                raise SystemExit("%s: %s" % (path, e))
        time.sleep(2 * attempt)


def count(number):
    """As shields.io shortens it, rounded: 999, 1.2k, 12k, 1.2M."""
    if number < 1000:
        return str(number)
    for size, unit in ((10 ** 3, "k"), (10 ** 6, "M")):
        tenths = (number * 10 + size // 2) // size
        if tenths < 100 and tenths % 10:
            return "%d.%d%s" % (tenths // 10, tenths % 10, unit)
        whole = (number + size // 2) // size
        if whole < 1000 or unit == "M":
            return "%d%s" % (whole, unit)


def downloads(repository):
    total, page = 0, 1
    while True:
        releases = get("/repos/%s/%s/releases?per_page=100&page=%d" % (OWNER, repository, page))
        total += sum(asset["download_count"] for release in releases for asset in release["assets"])
        if len(releases) < 100:
            break
        page += 1
    # shields.io's colours for a download count
    color = next((color for limit, color in ((1, "red"), (10, "yellow"), (100, "yellowgreen"), (1000, "green"))
                  if total < limit), "brightgreen")
    return {"schemaVersion": 1, "label": "downloads", "message": count(total), "color": color}


def workflow(repository, name):
    runs = get("/repos/%s/%s/actions/workflows/%s.yml/runs?branch=main&status=completed&per_page=50"
               % (OWNER, repository, name))["workflow_runs"]
    # A pull request from a fork's own main has that branch name too.
    message, color = next((CONCLUSIONS[run["conclusion"]] for run in runs
                           if run["event"] != "pull_request" and run["conclusion"] in CONCLUSIONS),
                          ("no status", "lightgrey"))
    return {"schemaVersion": 1, "label": name, "message": message, "color": color}


def main(argv):
    if len(argv) != 1:
        raise SystemExit(__doc__)
    with ThreadPoolExecutor(6) as pool:
        asked = {repository + "/downloads": pool.submit(downloads, repository) for repository in DOWNLOADS}
        for repository, names in WORKFLOWS.items():
            for name in names:
                asked["%s/%s" % (repository, name)] = pool.submit(workflow, repository, name)
        badges = {path: answer.result() for path, answer in asked.items()}
    badges["discord"] = DISCORD
    for path, badge in badges.items():
        file = os.path.join(argv[0], *(path + ".json").split("/"))
        os.makedirs(os.path.dirname(file), exist_ok=True)
        with open(file, "w", encoding="utf-8") as out:
            json.dump(badge, out)
    print("%d badge(s)" % len(badges))


if __name__ == "__main__":
    main(sys.argv[1:])
