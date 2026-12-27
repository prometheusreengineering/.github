# .github

Prometheus Reengineering's organization repository: the [profile](profile/README.md), the
[guidelines](GUIDELINES.md) every repository follows, the [release notes pattern](RELEASE_NOTES.md), and the CI every
repository shares.

## Shared CI

| Path | Use it as | What it does |
|:-----|:----------|:-------------|
| [`ci/`](ci) | `uses: prometheusreengineering/.github/ci@v1` | Sets `PROMETHEUS_CI` to the scripts' folder: `coverage_report.py`, `game_coverage.py`, `pr_report.py`, `lcov_jacoco.py`, `download_artifacts.py`, `recording.py`. |
| [`skip-duplicates/`](skip-duplicates) | `uses: prometheusreengineering/.github/skip-duplicates@v1` | Skips a push to `main` that a passing run already tested. |
| [`release-check/`](release-check) | `uses: prometheusreengineering/.github/release-check@v1` | Fails a release whose tag isn't a version, or whose commit isn't on the default branch. |
| [`report.yml`](.github/workflows/report.yml) | `uses: prometheusreengineering/.github/.github/workflows/report.yml@v1` | Turns a test run into the Tests, Games and Coverage checks, badges, the daily-run issue and a Discord embed. |
| [`badges.yml`](.github/workflows/badges.yml) | runs here, every hour | Draws the badges no test run makes (downloads, Record, Build, Discord) onto this repository's `badges` branch. |

Each file's header shows how to call it. To change one:

1. Change it on a branch here.
2. Try the change in a repository: point the `uses:` lines at the branch, and pass report.yml `ref: <branch>`.
3. Release: a `v1.x.y` tag moves `v1`, which every repository uses. A change that breaks a caller is `v2`.

## License

AGPL-3.0-or-later © Prometheus Reengineering
