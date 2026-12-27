# CLAUDE.md

Prometheus Reengineering's organization repository. GitHub gives a repository named `.github` two roles:
`profile/README.md` is the organization's profile page, and its community health files are the defaults for repositories
that lack their own: `CONTRIBUTING.md` shows in every repository without one, so its opening lines and its AI section
stay general. On top of that, it holds the org's rules and the CI every repository runs from here. Read
[README.md](README.md) for what's where.

## Layout

- `GUIDELINES.md`: what every repository has in common. It's the canonical source: a repository's `CONTRIBUTING.md` or
  `CLAUDE.md` that disagrees with it gets fixed, or this file does. A rule changed here still has to be applied in each
  repository; nothing enforces it.
- `RELEASE_NOTES.md`: the pattern every release's notes follow.
- `profile/`: the org profile page. Its text lives in the images' `alt` text, so a change to an image needs its `alt`
  updated too.
- Shared CI, used `@v1` by every repository (its callers are listed in each file's header):
  - `ci/action.yml`, a composite action that sets `PROMETHEUS_CI` to the `ci/` folder for the steps after it. On
    Windows it goes through `cygpath -m` (`D:/a/...`), since Python there can't read `/d/a/...`. The scripts
    (`coverage_report.py`, `game_coverage.py`, `pr_report.py`, `lcov_jacoco.py`, `download_artifacts.py`, `recording.py`) use only
    the standard library and are run with `python3 -I`, with each repository's own arguments.
  - `skip-duplicates/action.yml` wraps `fkirc/skip-duplicate-actions`, pinned to a commit, and renames its output to
    `skip`.
  - `release-check/action.yml`, the first step of every `release.yml`: asks the API whether the tag is a version and
    its commit is on the default branch. This repository's own release runs it from its checkout (`./release-check`).
  - `ci/badges/render.js` draws badges as SVG with `badge-maker`, shields.io's own library (Node, versions pinned by the
    lockfile, installed with `--ignore-scripts`). `report.yml` runs it for unit tests, games and coverage;
    `.github/workflows/badges.yml` runs it every hour for what `ci/org_badges.py` asks GitHub (downloads, the data
    repositories' Record and Build) and puts those on this repository's `badges` branch.
  - `.github/workflows/report.yml`, a reusable workflow (`workflow_call`) each repository calls from its
    `pr-report.yml` on `workflow_run`, with `secrets: inherit` for the org secret `DISCORD_CI_WEBHOOK`.

## Non-obvious

- **report.yml never runs the caller's code.** It runs with write permissions and secrets on runs that may come from a
  fork's pull request, so it sparse-checks out only this repository's `ci/`, at its `ref` input (default `v1`), into
  `.prometheus-ci`, and reads the test run's artifacts. Keep it that way: no checkout of the caller, and no executing
  anything from its artifacts.
- **A re-run keeps the first attempt's artifacts**, under the same names. `gh run download` unpacks both into one folder,
  so `report.yml` downloads with `download_artifacts.py`, which takes the newest of each name by its date (ids aren't in
  order). `actions/download-artifact` already does that.
- **The badges' JSON stays next to the SVGs** on every `badges` branch: READMEs of older commits, and anything else
  that reads the shields.io endpoints, still use it.
- **`recording.py` is both ends of a recorded session**: the data repositories publish with it and the patches replay with
  it, so the snapshot's layout (flat, with a `manifest.json` holding `recordedAt` and `run`) is changed only here. On
  Windows it starts the replay through WMI, since the runner ends every process a step started when the step ends.
- **Releases move the major tag.** Callers use `@v1`, so a merge here reaches nobody until a `v1.x.y` tag is pushed.
  `release.yml` then publishes the release (notes from `.github/release-notes/<tag>.md`) and moves `v1` through the
  REST API, since a git push of that ref from the job's token is refused. Creating `v1` the first time was refused too
  (HTTP 422), and it was created by hand; the job warns with the commands to run when that happens.
- **Try a change before releasing it.** Point a repository's `uses:` lines at the branch and pass report.yml
  `ref: <branch>`, and check its run's checks, badges and Discord embed. A `workflow_run` workflow only runs from a
  repository's default branch, so the report side shows only after the caller's change is on its `main`.
- **A change that breaks callers** (an input, an output, a script's arguments) is `v2`: callers move one at a time.
- **This repository's own CI** (`ci.yml`) compiles the scripts on Linux and Windows, through `./ci` as callers use
  it, replays minecraft-essential-data's recording with `recording.py`, tries `./release-check` on tags it must accept and refuse, and runs actionlint (a pinned release, checked by its sha256). Whether the reports come out right is only seen in
  the repositories that use them.
- Only the `paths-ignore` list can't be shared (GitHub has no way to share triggers): `GUIDELINES.md` holds the
  canonical list, which each repository copies.

## Working here

- Conventional Commits; work goes on a branch and through a pull request, as in every repository.
- Workflows: `permissions: contents: read` by default, write only on the job that needs it, `persist-credentials: false`
  on checkouts, `actions/*` by major tag, third-party actions pinned to a commit.
