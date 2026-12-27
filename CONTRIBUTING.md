# Contributing

Want help contributing? Join the [Discord](https://discord.gg/BFDWmPfmXg)!

Please use [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) in your pull request titles.

GitHub also shows this file for every Prometheus Reengineering repository without a `CONTRIBUTING.md` of its own. There,
the lines above and the [AI](#ai) policy apply; the rest is about this repository.

## Code Contributions

This repository holds what every Prometheus Reengineering repository shares: the [guidelines](GUIDELINES.md), the
[release notes pattern](RELEASE_NOTES.md), the organization's [profile](profile/README.md), and the CI they all run from
here (the `ci`, `skip-duplicates` and `release-check` actions, and the `report.yml` reusable workflow; see the
[README](README.md)).
[CLAUDE.md](CLAUDE.md) has the details and the non-obvious parts.

A change to `GUIDELINES.md` changes the rules for every repository, so it also needs each repository brought in line
with it.

### Testing

CI (`.github/workflows/ci.yml`) compiles the scripts on Linux and Windows through the `ci` action, as the repositories
use it, tries the release check on tags it must accept and refuse, and runs
[actionlint](https://github.com/rhysd/actionlint) on the workflows. Locally:

```sh
python3 -I -m py_compile ci/*.py
actionlint .github/workflows/*.yml
```

Whether the reports come out right only shows in a repository that uses them. Try a change there before it's released:

1. Push your change to a branch here.
2. In a repository, point its `uses: prometheusreengineering/.github/...@v1` lines at your branch, and pass `report.yml`
   `ref: <your branch>`.
3. Check that repository's run: its Tests, Games and Coverage checks, its badges and its Discord embed. `report.yml`
   runs on `workflow_run`, which GitHub only starts from a repository's default branch.

### Rules

- **The scripts use only Python's standard library**, and run on the Python of both runners (Linux and Windows), called
  with `python3 -I`. The one exception is `ci/badges/`, which draws the badges with Node and shields.io's `badge-maker`,
  installed from its lockfile.
- **`report.yml` never checks out or runs the calling repository's code.** It has write permissions and secrets, on
  runs that can come from a fork's pull request: it reads only that run's artifacts and this repository's `ci/`.
- **Workflows read by default** (`permissions: contents: read`), give write access only to the job that needs it, and
  check out with `persist-credentials: false`. `actions/*` go by major tag; other actions are pinned to a commit.
- **Don't break a caller in `v1`.** Changing an input, an output or a script's arguments in a way an existing caller
  can't follow is a `v2`.

### Releasing

Write the release notes in `.github/release-notes/v<version>.md` (in [the pattern every release follows](RELEASE_NOTES.md)),
merge them to `main`, then push a tag like `v1.1.0`. The release workflow creates the GitHub release with those notes
and moves `v1` to it, which is when the change reaches every repository. If it can't move `v1`, it says how to move it
by hand.

### AI

The use of AI-generated code is allowed so long as
 - It is used alongside human-generated code (fully vibe-coded PRs are not allowed)
 - You are the one creating and discussing the PR. We do not want to talk to your agent.
 - You are able to explain the code your agent has written as if you wrote it.
