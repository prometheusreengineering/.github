# Release notes

Every Prometheus Reengineering release uses this pattern. The notes live in the repository as
`.github/release-notes/v<version>.md`, and the release workflow publishes them when the tag is pushed.

## Tag and title

- The tag is `v<major>.<minor>.<patch>`, following [Semantic Versioning](https://semver.org): a breaking change bumps
  the major, a new feature the minor, fixes alone the patch. What counts is what breaks for the people using the
  project, not how a commit is labelled.
- The title is the repository's name as its README's heading writes it, then the version without the `v`:
  `minecraft-lunar 2.1.0`, `prometheus-minecraft 2.1.0`, `Verity 1.3.0`. The release workflow sets it.

## Sections

An opening line, then these sections, always in this order. Leave out any section that would be empty.

1. **Opening line, no heading.** One sentence on what this release means for the person using it.
2. **`## Breaking changes`**: what stops working, each with its migration as `old` → `new`. First, so nobody upgrades
   past it.
3. **`## Upgrading from v<N>`**: only for a major release that needs steps beyond the breaking changes.
4. **`## New`**: features.
5. **`## Fixed`**: bugs, described by what the user saw.
6. **`## Changed`**: behavior that's different but doesn't break anything.
7. **`## Limits`**: known limitations and anything not tested.
8. **`## Also`**: one line each for the rest: performance, license, CI, docs.
9. **`## Install`**: how to get it (see below).
10. **`## Credits`**: only when the release builds on someone else's work.

## Writing

- Write for the person who uses the project (a player, a developer depending on a library), never from commit messages.
- A bullet in New, Fixed, Changed, Breaking changes and Limits starts with a short **bold phrase** that ends with a
  period, followed by full sentences. Sub-bullets and a short code sample carry the detail.
- Fixed says what the user saw, not what the code did: "**The logo in F5 is no longer black.**"
- Only what is verified: what CI or a person checked. Anything untested goes in Limits.
- Each bullet's own text (before its sub-bullets) ends with the pull requests behind it and the issues it closes, in
  parentheses: `(#17, closes #5 and
  #16)`, `(#9)`. GitHub links `#<n>` within the repository; another repository's is `owner/repo#<n>`. A change pushed
  to the default branch without a pull request gets no link. Find them with `gh pr list --state merged` and the
  pull requests' closing issues.
- No commit hashes, "full changelog" links, emoji or hype words.
- Short enough to read on one screen; a major release may run longer.

## Install, by kind of project

- **A patch:** players need nothing new. Link the Prometheus loader; it downloads the latest release of every patch on
  each launch.
- **The loader:** where to download it and where to put it, in one or two lines.
- **A library:** the Maven repository and dependency, in a `xml` block with the released version.
- **Verity:** the action's `uses:` line, and the CLI's download.
- **A site:** no Install section; say where it's live in the opening line if that's new.

## Template

```markdown
<What this release means for the person using it, in one sentence.>

## Breaking changes

- **<What breaks>.** <Why, and what to do instead.> (#<pull request>)
  - `<old>` → `<new>`

## New

- **<Feature>.** <What it does and how to use it.> (#<pull request>, closes #<issue>)

## Fixed

- **<What the user saw is fixed>.** <When it happened, if that helps.> (#<pull request>, fixes #<issue>)

## Changed

- **<What's different>.** <What it was before.>

## Limits

- **<Limitation>.** <Where and why.>

## Also

- <One line.>

## Install

<How to get it.>
```
