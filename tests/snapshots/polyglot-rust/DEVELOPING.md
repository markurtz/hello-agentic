<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-rust project
-->

# Developing `hello-agentic-polyglot-rust`

This guide is for working on hello-agentic-polyglot-rust itself: setting up a checkout, the commands you run every day, how the repository is laid out, and how tests, docs and releases work. How to get a change accepted is in [CONTRIBUTING.md](.github/CONTRIBUTING.md); agents also read [AGENTS.md](AGENTS.md), which lists the same commands in short form.

## Prerequisites

Every tool this repository uses is pinned and installed by [mise](https://mise.jdx.dev), so laptops, the dev container, cloud agents and CI run the same versions through the same commands. You install only [Git](https://git-scm.com/) and mise ([installation guide](https://mise.jdx.dev/getting-started.html), then [activate it in your shell](https://mise.jdx.dev/getting-started.html#activate-mise)), plus [rustup](https://rustup.rs) for the Rust toolchain pinned in `rust-toolchain.toml`.

<!-- >>> hello-agentic:prereqs -->
<!-- <<< hello-agentic:prereqs -->

## Setup

### Local

```bash
git clone https://github.com/markurtz/hello-agentic-polyglot-rust.git
cd hello-agentic-polyglot-rust
mise trust          # allow this repository's .config/mise/config.toml
mise run setup      # install the pinned tools and the git hooks; never prompts
mise run check      # the local gate: it should pass on a fresh clone
mise run build      # build from source and verify the packaged artifacts
```

Required SDKs and tools are pinned in `.config/mise/conf.d/` (checksum-locked in `.config/mise/mise.lock`), and library dependencies are pinned in each ecosystem's lockfile.

> [!TIP]
> **Local environment variables**: copy `.env.example` to `.env` (it is gitignored) to set optional switches such as `CHANGED_ONLY=1`. mise loads `.env` for every task. The keys are listed under [Environment](#environment).

### Dev Container

Open the folder in an editor with Dev Containers support, such as [VS Code](https://code.visualstudio.com/docs/devcontainers/containers) or [GitHub Codespaces](https://github.com/features/codespaces), and choose "Reopen in Container". The container installs mise, rustup and the required system libraries and runs `mise run setup`. It needs [Docker](https://www.docker.com/products/docker-desktop/) or another container runtime.

### Cloud Agents

Cloud agent sandboxes run the same `mise run setup`; [AGENTS.md](AGENTS.md) has the one-line bootstrap for a sandbox without mise, and [Cloud Agents](docs/project/agents/cloud.md) lists per-agent setup locations and the network allowlist.

## Everyday Verbs

All commands are mise tasks. Root verbs fan out to every enabled block that implements them, so `mise run lint` runs `core:lint` and every other block's lint. Run one block's task with `mise run <block>:<verb>`, and list everything with `mise tasks`. Pass file paths to limit a run, such as `mise run format README.md`.

<!-- >>> hello-agentic:verbs -->
<!-- <<< hello-agentic:verbs -->

## Repository Layout

The repository is composed of **blocks**: each block owns a folder, its tool pins in `.config/mise/conf.d/<block>.toml`, and its tasks (`<block>:<verb>`). The enabled blocks are listed in `.config/blocks.toml`; turn one on or off with `mise run hello-agentic:blocks`.

<!-- >>> hello-agentic:layout -->
<!-- <<< hello-agentic:layout -->

Key locations:

- `.config/mise/config.toml`: settings, `[env]` and the verb registry.
- `.config/mise/tasks/<block>/`: file tasks, such as `.config/mise/tasks/core/lint`.
- `.config/`: tool configuration (`rumdl.toml`, `yamllint.yaml`, `typos.toml`, `gitleaks.toml`, ...) and the inputs of the generated files (`blocks.toml`, `agents.toml`, `community.toml`, `readme.toml`).
- `.github/`: workflows, issue forms, the PR template, `CODEOWNERS` and the Renovate config.
- `docs/`: the documentation site, built with [Zensical](https://zensical.org).

## Environment

<!-- >>> hello-agentic:env -->
<!-- <<< hello-agentic:env -->

`.config/mise/config.toml` enables top-level `redactions` for credential-shaped keys (`*_TOKEN`, `*_SECRET`, `*_KEY`, `*_PASSWORD`, `DATABASE_URL`) so values loaded from `.env` are masked in `mise run` task output while boolean switches stay readable.

## Quality Checks

- **Formatting:** [rumdl](https://rumdl.dev) for Markdown, [yamlfmt](https://github.com/google/yamlfmt) for YAML, [tombi](https://tombi-toml.github.io/tombi/) for TOML, [oxfmt](https://oxc.rs/docs/guide/usage/formatter) for JSON/JSONC/JSON5 and [shfmt](https://github.com/mvdan/sh) for shell, plus each block's own formatter. `mise run format` rewrites files; `mise run format --check` only reports.
- **Linting:** rumdl, [yamllint](https://yamllint.readthedocs.io/), tombi, [ShellCheck](https://www.shellcheck.net/), [typos](https://github.com/crate-ci/typos), [jactionlint](https://github.com/jdx/jactionlint), [reuse](https://reuse.software) for SPDX headers and [lychee](https://lychee.cli.rs) for links (local links offline on every `mise run lint`; external links weekly in CI, or with `mise run core:test-int`).
- **Security:** [gitleaks](https://github.com/gitleaks/gitleaks), [osv-scanner](https://google.github.io/osv-scanner/), [trivy](https://trivy.dev/) and [zizmor](https://docs.zizmor.sh/) through `mise run security`. Set `SECURITY_OFFLINE=1` to skip the scanners that need the network.

## Testing

| Suite | Command | What it covers |
| :---- | :------ | :------------- |
| Unit | `mise run test-unit` | Isolated tests of single modules or functions |
| Integration | `mise run test-int` | Interactions between modules |
| End-to-end | `mise run test-e2e` | Built artifacts and runnable examples |
| Coverage | `mise run cov` | Coverage reports in lcov and Markdown |

Tests are grouped in classes, one per unit under test, and every test is tagged with one pathway, which sets how often CI runs it (`TEST_CADENCE=pr|main|nightly|weekly`):

- **`smoke`**: fast, critical-path checks. Run on every pull request (unit, integration, and end-to-end).
- **`sanity`**: detailed tests of core behavior and expected edge cases. Unit and integration suites run on every pull request (`TEST_CADENCE=pr`); end-to-end browser tests run on `main`.
- **`regression`**: deep tests and past bugs. Unit and integration suites run on `main`, `nightly`, and `weekly`; tests tagged `on_nightly` or `on_weekly` are deferred to those cadences.

Running a suite without filters runs every pathway.

### Examples

`examples/manifest.toml` lists every example under `examples/`, with its surfaces, services and whether it needs the network. `mise run example <topic>` runs one (`--surface` picks a leg) and `mise run test-examples` runs them all; `mise run test-e2e` includes them, and CI runs them against the built wheel. Examples that need the network run in the weekly workflow (`mise run test-examples --network`). `examples/CONTRIBUTING.md` says what makes a good example, and `mise run gen` checks the manifest and rewrites the index in `examples/README.md`.

## Docs

`mise run docs:serve` serves the site with live reload, and `mise run docs:build` builds it as CI does. The project and community pages under `docs/project/` include the root and `.github/` files, so edit the source file, never the page.

## Continuous Integration

The PR pipeline (`.github/workflows/pr.yml`, with its stages in `ci.yml`) runs the same verbs as your machine, so `mise run check` passing locally means the quality stage passes. The `main` ruleset requires `ci-ok` (covering every job in `pr.yml` and `ci.yml`) and `pr | hygiene` (from `.github/workflows/pr-hygiene.yml`, so title and PR body edits turn green without restarting CI). The targets: lint feedback within 5 minutes, and `ci-ok` within 15 minutes for a typical pull request with warm caches; a job that pushes past them is worth splitting or caching. Each job runs these commands:

<!-- >>> hello-agentic:ci -->
<!-- <<< hello-agentic:ci -->

In the build stage, `python-build` runs `mise run python:build`, and `python-test-e2e` tests that wheel rather than an editable install. To do the same locally:

```bash
mise run build
PYTHON_WHEEL=$(ls dist/*.whl) mise run test-e2e
```

## Dependency Policy

- **Updates:** Renovate runs as a workflow in this repository (`dependencies.yml`, with the bots app token) and opens grouped pull requests every Monday from `.github/renovate.json5`: one group per package manager for minor and patch updates, a `toolchain` group for Actions, images and the mise pins in `.config/mise/conf.d/`, and one pull request per major update. A release must be 7 days old first (14 for a major), so a bad release has time to be pulled. Development dependencies and image digests merge themselves once `ci-ok` passes; Actions and runtime dependencies wait for a person. The Dependency Dashboard issue lists what is pending, and ticking a box there runs Renovate at once.
- **Template updates** arrive the same way: Renovate's `copier` manager opens a pull request when markurtz/hello-agentic releases.
- **Security updates** are not held by the schedule or the release age: Renovate opens them as soon as GitHub or OSV publishes an advisory.
- **Emergency cooldown overrides:** Package managers enforce the 7-day release age locally as well. During an urgent advisory fix inside that window, pass `uv lock --exclude-newer false` for uv, set `CARGO_REGISTRY_GLOBAL_MIN_PUBLISH_AGE=0` for Cargo (confirmed on `cargo 1.100.1`), or list the advisory package temporarily in `minimumReleaseAgeExclude` inside `pnpm-workspace.yaml`.
- **New dependencies** need a reason in the pull request, a license compatible with Apache-2.0 (release builds list every third-party license in `THIRD_PARTY_LICENSES.txt`), and an active upstream. Large or unusual ones start as an issue (see [GOVERNANCE.md](GOVERNANCE.md)).
- **Vulnerabilities** in dependencies are found by `osv-scanner` on every pull request; an ignore in `.config/osv-scanner.toml` needs a reason and an expiry date.

## Git Hooks

`mise run setup` installs the git pre-commit hook (`mise run hooks:install`, which writes it with `mise generate git-pre-commit`). On each commit it runs `mise run hooks:run`: [prek](https://prek.j178.dev) with the hooks in `.pre-commit-config.yaml`. On every commit they fix file hygiene issues, format the staged files, run `mise run check:fast` and scan the staged changes for secrets. In CI, `core-quality` also runs the file-hygiene checks across the whole repository (`SKIP=format,check-fast,gitleaks prek run -c .pre-commit-config.yaml --all-files`).

## Updating from the Template

This repository was generated from [markurtz/hello-agentic](https://github.com/markurtz/hello-agentic). The answers used are recorded in `.copier-answers.yml`, and copier itself is pinned in `.config/mise/conf.d/core.toml`. Renovate's `copier` manager (`dependencies.yml`) opens a pull request when a new template release ships; to update by hand:

```bash
mise run hello-agentic:update            # latest release; conflicts stay as inline markers
mise run hello-agentic:blocks --add docs # turn a block on or off at the current version
mise run check
```

Commit or stash local changes first. Files that start with a "Managed by markurtz/hello-agentic" header come from the template; local edits to them are kept, but may conflict on update.

If this repository was created with GitHub's **Use this template**, run `mise run hello-agentic:init` once to answer the questions for your project and replace the showcase files.

<!-- >>> hello-agentic:demo -->
The package ships a small demo feature, text-stats (the `stats` command, `stats.py`, `sources.py`, their tests and the examples under `examples/`), so every tool has real code to check from the first commit. When you are ready to replace it, run `mise run hello-agentic:strip` (add `--dry-run` to preview). It deletes files marked `hello-agentic:demo-file:`, removes the lines between `>>> hello-agentic:demo` and `<<< hello-agentic:demo` comments and lines that end in a `hello-agentic:demo` comment, and refreshes the derived files. Later `copier update` runs keep the demo removed.
<!-- <<< hello-agentic:demo -->

## Container Image

The `Dockerfile` builds on [Docker Hardened Images](https://docs.docker.com/dhi/) from `dhi.io`: a `-dev` build stage installs the locked runtime dependencies and the wheel from `mise run python:build`, and the runtime stage has no shell and runs as the `nonroot` user. The build context is an allowlist (`.dockerignore`), so nothing else in the checkout reaches it.

```bash
docker login dhi.io      # once, with a Docker account
mise run oci:build       # this machine's platform; OCI_PLATFORMS=linux/amd64,linux/arm64 for both
mise run oci:test-e2e    # container-structure-test (.config/cst.yaml)
mise run oci:security    # trivy image scan
docker compose up        # compose.yaml plus compose.override.yaml, runs the image oci:build made
```

Without Docker, or without a `dhi.io` login, these tasks skip with a note, so `setup` and `check` still pass. In CI the build stage builds and tests an amd64 image on every PR (it needs `DHI_USERNAME` and `DHI_TOKEN` in the `dhi` environment, see `.github/SECRETS.md`). `main.yml` pushes a multi-arch `ghcr.io/markurtz/hello-agentic-polyglot-rust:dev` and each release pushes `X.Y.Z`, `X.Y`, `X` and `latest`, all with an SBOM, provenance and a GitHub attestation.

## Releasing

Releases start from a tag `vX.Y.Z` on `main`:

1. Move the `[Unreleased]` entries in `CHANGELOG.md` into a `## [X.Y.Z] - YYYY-MM-DD` section, stamp `version` and `date-released` in `CITATION.cff`, run `mise run repo:gen`, and merge the pull request.
1. Run the `release-manual` workflow (Actions, then Run workflow) with the version. It checks the changelog section with `mise run release:verify` and tags `main` as the bots app. The `release-tags` ruleset lets only the bots app and admins create `v*` tags, so an admin can also push the tag by hand.

Pushing the tag starts `.github/workflows/release.yml`, which checks the tag with `mise run release:verify`, builds the assets with `mise run release:build` (every package, `THIRD_PARTY_LICENSES.txt`, the source archive, its SBOM and `SHA256SUMS`), waits for an owner's approval in the `release` environment, then publishes.

`release-pr.yml` automates release pull requests from Conventional Commits when the repository variable `RELEASE_PR_ENABLED` is `true` (kept `false` by default while `release-manual.yml` is the active release path). With it on, the release pull request is the changelog's "Unreleased" section: each merged pull request's title becomes an entry, and gitversioned stamps the version into the manifests and `CITATION.cff`. A maintainer can add the `agent:changelog` label to the release pull request to have an agent rewrite that release's section: it groups related entries, writes clearer summaries and checks the Migrations list, then pushes one commit to the pull request for review. It never tags or publishes.

People never edit released changelog sections, create `v*` tags outside these workflows, or publish packages from a laptop.

The `pypi` job uploads the wheel and sdist to TestPyPI with trusted publishing, so no token is stored. Before the first release, add a trusted publisher on test.pypi.org for this repository, the workflow `release.yml` and the environment `pypi`.

The `crates` job publishes the workspace crates to crates.io with trusted publishing (`release.yml`, environment `crates`), so no API token is stored (configured as a dry run in this repository). Before the first release, add the trusted publisher on each crate's crates.io settings.

The `npm` job publishes the package to npm with OIDC trusted publishing and provenance (`npm publish --provenance` in `release.yml`, environment `npm`), so no token is stored (configured as a dry run in this repository). Before the first release, add the trusted publisher on npmjs.com for this repository, the workflow `release.yml` and the environment `npm`.

## Troubleshooting

- **A tool is missing or the wrong version:** run `mise install`, then `mise doctor`. Make sure mise is [activated](https://mise.jdx.dev/getting-started.html#activate-mise) in your shell, so the pinned tools come first on your `PATH`.
- **`mise run check` says a generated file is out of date:** run `mise run gen` and commit the result. Never edit a file or region marked as generated.
- **A git hook fails on commit:** run the command it names (usually `mise run format` or `mise run check:fast`), stage the fixes and commit again.
- **Link check failures:** `mise run lint` and `LINKS_OFFLINE=1 mise run core:test-int` check local links only; `mise run core:test-int` checks external links too. Fix local links; for an external one that is down, wait for the weekly run before adding it to `.config/lychee.toml`.

## Package Notes

<!-- >>> hello-agentic:packages -->
<!-- <<< hello-agentic:packages -->
