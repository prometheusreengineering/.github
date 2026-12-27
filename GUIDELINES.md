# Guidelines

What every Prometheus Reengineering repository has in common, so they stay consistent. A repository's own
`CONTRIBUTING.md` and `CLAUDE.md` add what is specific to it. When one of them disagrees with this page, fix one of the
two. Releases follow [RELEASE_NOTES.md](RELEASE_NOTES.md).

## Every repository

- **`README.md`**:
  - The heading is the repository's name (`# minecraft-lunar`), followed by one sentence on what it does.
  - Then its badges: downloads and Discord where they apply, then Unit tests, Verity and Coverage. Each is an SVG our
    CI draws, never an image from shields.io, so they show while it's down:
    - Unit tests, Verity and Coverage: `unit-tests.svg`, `games.svg` and `coverage.svg` on the repository's own
      `badges` branch.
    - Downloads, Discord, and a data repository's Record and Build: `<repository>/downloads.svg`, `discord.svg`,
      `<repository>/record.svg` and `<repository>/build.svg` on this repository's `badges` branch. A new repository is
      added to `ci/org_badges.py` first.
- **`CONTRIBUTING.md`**: how to build and test, the commit style, and the AI policy (the `### AI` section, the same in
  every repository).
- **`CLAUDE.md`**: the project's layout and the non-obvious parts, for agents and people alike.
- **`LICENSE`**: AGPL-3.0-or-later.
- **`.github/release-notes/`**: one file per release (see [RELEASE_NOTES.md](RELEASE_NOTES.md)).

## Java

| What | Java |
|---|---|
| Code that runs in the game: patches, the loader, minecraft-lib, jsonproxy, `verity-api`, Verity's samples | Compiled with `--release 8` (`maven.compiler.release`) |
| Building and testing, locally and in CI | Temurin 25 |
| Everything else: Verity itself, the tools only our CI runs (fake servers, replays), and tests | Compiled for 25 |
| Tests of the libraries, and of anything else the oldest games run outside a game test | Compiled for 8, and also run on a Java 8 JVM (Surefire's `jvm`), as minecraft-lib does |
| minecraft-badlion | Temurin 21, the Java its client ships with |
| The game | Whatever runtime its launcher ships; Verity picks it |

- Java 8 code uses no `var`, `List.of`, records or newer APIs; `--release 8` fails the build if it does.
- minecraft-labyclient compiles with source and target 8 instead: `--release 8` hides the `java.lang.Record` LabyMod's
  records need. So check there that a Java class or method you use exists in Java 8.
- The only exceptions are classes that only a newer Java loads, compiled on their own: jsonproxy's `java11` client,
  minecraft-dawn-data's `replay-agent` and minecraft-labyclient-data's `redirect`.

## Build

- **Build tool:** Maven for every Java repository; Gradle (Kotlin DSL) for Verity only.
- **Coordinates:**
  - The groupId is `ing.prometheusreengineer.minecraft` (`ing.prometheusreengineer` for jsonproxy).
  - Code goes under `ing.prometheusreengineer.minecraft.<project>`, so patches on one class path never clash.
  - A patch's version is `<version>-<patch>`, such as `2.1.0-lunar`.
- **Tests:** JUnit Jupiter 5.14.4, Surefire 3.5.2, JaCoCo 0.8.14. Bump these in every repository at once.
- **Game libraries:** minecraft-lib, Mixin, Guava and ASM are `provided`: the game or the loader brings them.
- **Web:**
  - Node comes from `.node-version`; tests run on Vitest.
  - Sites are Cloudflare Workers with static assets, deployed only by `release.yml` on a tag.

## Patches

- **No crash, ever:**
  - The mixin config is `required: false` with `defaultRequire: 0`, so a moved target only skips its mixin.
  - Anything found at runtime fails with a warning, never an exception into the game.
- **Targets:** only unobfuscated classes, always with `remap = false`. When there is no such hook, find the class by its
  structure at runtime instead of naming obfuscated classes.
- **State on disk:** under `OS.getConfigFolder()` (overridden by `PROMETHEUS_FOLDER`), never relative to the working
  directory.
- **Logging:** minecraft-lib's `Log`, never `java.util.logging`, by its rules.
- **Entry points:** none. The loader registers the mixin config and calls the `PrometheusPatch`, which must not touch
  the client's classes.

## CI

- **What runs:**
  - Unit tests on Linux and Windows.
  - Patches and the loader start every supported Minecraft version in game with Verity
    (`prometheusreengineering/verity@v2`).
  - A daily scheduled run catches new versions and outside changes, in the repositories that test against something
    others release: the patches, the loader, Verity and assetviewer. The libraries, minecraft-badlion and the website
    have nothing that changes without a commit, so they have none.
  - A game that never ran counts as failed.
- **Triggers:**
  - Pushes to the default branch, pull requests, manual runs, and the daily schedule where there is one. Pushes and pull requests ignore what no build
    or test reads, with this `paths-ignore` list (plus anything a repository knows it doesn't read):
    ```yaml
    paths-ignore: &unaffected
      # Nothing the build or the game run reads: docs, git and GitHub settings, and local development setup (IntelliJ,
      # Nix, direnv). Not .gitattributes, which changes the checkout's line endings.
      - "**.md"
      - LICENSE
      - "**/.gitignore"
      - .github/ISSUE_TEMPLATE/**
      - .idea/**
      - .run/**
      - flake.nix
      - flake.lock
      - .envrc
    ```
  - A push to `main` that a passing run already tested skips every job: the first job, `duplicates`, runs
    `prometheusreengineering/.github/skip-duplicates@v1`.
  - A new push to a pull request cancels its run in progress.
- **Reports:**
  - `pr-report.yml` calls `prometheusreengineering/.github/.github/workflows/report.yml@v1`, which posts the Tests,
    Games and Coverage check runs and one Discord embed per run to the CI channel.
  - Runs on `main` push the badges to the orphan `badges` branch.
  - A failing scheduled run keeps an issue open until it passes.
- **Pull request comments:** none, except a site's preview link, posted once.
- **Coverage:** unit tests and games are merged by source line. Each game is reported against the classes it ran.
- **Shared CI:** what every repository runs the same way lives in this repository, never copied:
  - `ci/`: `coverage_report.py`, `game_coverage.py`, `pr_report.py`, `lcov_jacoco.py`,
    `download_artifacts.py` and `recording.py`. A workflow runs `prometheusreengineering/.github/ci@v1`, then `python3 -I "$PROMETHEUS_CI/<script>.py" ...`.
  - `skip-duplicates/` and `.github/workflows/report.yml`, above, and `release-check/`, below.
  - Change them here, try the change in a repository at the branch, then release: a `v1.x.y` tag moves `v1`, which
    every repository uses. A change that breaks a caller is `v2`.
  - Only the `paths-ignore` list is still copied, since GitHub can't share triggers: this file holds it.
- **Security:**
  - Workflows default to `permissions: contents: read`; write access goes only to the job that needs it.
  - Checkouts use `persist-credentials: false`.
  - Pull requests need no account, token or secret, so forks run as is: the games replay a recorded session.
- **Recorded sessions:** each patch's games run signed in, against what the client's real servers sent.
  - A `minecraft-<client>-data` repository signs the plain client in with the test account a few times a day, on `main`
    only, and publishes the session without the account's own data on its `snapshot` branch. Its login never goes in a
    patch's repository.
  - The patch's build job fetches that snapshot once and hands it to every game job, which replays it on loopback.
  - `recording.py` does both ends, and opens an issue in the data repository when recording keeps failing.
  - The data repository also keeps every cosmetic it has ever seen, so one the client stops listing isn't lost.
- **Actions:**
  - `actions/*` go by major tag: `checkout@v7`, `setup-java@v6`, `setup-node@v7`, `upload-artifact@v7`,
    `download-artifact@v8`, `cache@v6`, `github-script@v9`. Bump them in every repository together.
  - Third-party actions are pinned to a commit.
  - Our own actions and reusable workflows go by major tag: `prometheusreengineering/verity@v2`,
    `prometheusreengineering/.github/...@v1`.
- **Downloads:** cache anything CI downloads from a server that sometimes fails it, such as the JaCoCo jars from Maven
  Central.

## Commits and pull requests

- **Commits:** [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/), small and focused, one logical
  step each.
- **Pull requests:**
  - Work goes on a branch and through a pull request.
  - CI must pass before a merge.
  - Never commit secrets, tokens or account files.
- **AI:** allowed alongside human-written code, by someone who opens and discusses the pull request themselves and can
  explain every line (each `CONTRIBUTING.md` has the full policy).

## Releases

- **Versions:** [Semantic Versioning](https://semver.org), by what breaks for the people using the project.
- **How:**
  - A `chore(release): v<version>` commit bumps the version (`pom.xml` or `package.json`) and adds the notes.
  - Then push the tag `v<version>`.
  - `release.yml` starts with `prometheusreengineering/.github/release-check@v1`, which refuses a tag that isn't on the
    default branch, then builds, tests and publishes.
- **Release only a green `main`:** the loader downloads every patch's latest release on each launch, so a patch
  release reaches every player at once.

## Writing

- **Plain words:**
  - Docs, notes and UI text are written for the person using the project.
  - Only verified claims.
  - No hype words or emoji.
- **Names:** use the repository names as their READMEs write them: minecraft-lunar, prometheus-minecraft, Verity.
- **Privacy:** no account names, tokens or personal details in clips, screenshots, logs or test data.
