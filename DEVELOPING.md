<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Developing `markurtz/hello-agentic`

This guide is for working on the generator itself: setting up a checkout, the commands you run every day, how the repository is laid out, and how tests, docs and releases work. How to get a change accepted is in [CONTRIBUTING.md](.github/CONTRIBUTING.md); agents also read [AGENTS.md](AGENTS.md), which lists the same commands in short form.

## Prerequisites

Every tool this repository uses is pinned and installed by [mise](https://mise.jdx.dev), so laptops, the dev container, cloud agents and CI run the same versions through the same commands. You install only [Git](https://git-scm.com/) and mise ([installation guide](https://mise.jdx.dev/getting-started.html), then [activate it in your shell](https://mise.jdx.dev/getting-started.html#activate-mise)).

<!-- >>> hello-agentic:prereqs -->
- **Linux:** primary CI platform (every pull request).
- **macOS:** supported locally and tested in CI on `nightly` runs and pull requests labelled `ci:full-os` or `ci:full`.
- **Windows:** tested in CI on `nightly` and `ci:full-os` language matrices; local shell tasks require [WSL 2](https://learn.microsoft.com/windows/wsl/) or the dev container.
- **Bare containers:** a bare Debian or Ubuntu container also needs `apt-get install -y git curl ca-certificates` first.
<!-- <<< hello-agentic:prereqs -->

## Setup

### Local

```bash
git clone https://github.com/markurtz/hello-agentic.git
cd hello-agentic
mise trust          # allow this repository's .config/mise/config.toml
mise run setup      # install the pinned tools and the git hooks; never prompts
mise run check      # the local gate: it should pass on a fresh clone
mise run build      # build from source and verify the packaged artifacts
```

Required SDKs and tools are pinned in `.config/mise/conf.d/` (checksum-locked in `.config/mise/mise.lock`), and library dependencies are pinned in each ecosystem's lockfile.

> [!TIP]
> **Local environment variables**: copy `.env.example` to `.env` (it is gitignored) to set optional switches such as `CHANGED_ONLY=1`. mise loads `.env` for every task. The keys are listed under [Environment](#environment).

### Dev Container

Open the folder in an editor with Dev Containers support, such as [VS Code](https://code.visualstudio.com/docs/devcontainers/containers) or [GitHub Codespaces](https://github.com/features/codespaces), and choose "Reopen in Container". The container installs mise and runs `mise run setup`. It needs [Docker](https://www.docker.com/products/docker-desktop/) or another container runtime.

### Cloud Agents

Cloud agent sandboxes run the same `mise run setup`; [AGENTS.md](AGENTS.md) has the one-line bootstrap for a sandbox without mise, and [Cloud Agents](docs/project/agents/cloud.md) lists per-agent setup locations and the network allowlist.

## Everyday Verbs

All commands are mise tasks. Root verbs fan out to every enabled block that implements them, so `mise run lint` runs `core:lint` and every other block's lint. Run one block's task with `mise run <block>:<verb>`, and list everything with `mise tasks`. Pass file paths to limit a run, such as `mise run format README.md`.

<!-- >>> hello-agentic:verbs -->
| Command | Description | Implemented by |
| :------ | :---------- | :------------- |
| `mise run build` | Build artifacts and run package checks | `docs:build`, `python:build` |
| `mise run check` | Format check, lint, types, unit tests, and derived files up to date | - |
| `mise run compat` | API and minimum-version compatibility | - |
| `mise run cov` | Coverage reports (lcov and Markdown) | `python:cov` |
| `mise run defaults` | Render the owner's .github defaults repository from defaults/ into .renders/github-defaults | - |
| `mise run docs` | Build API reference for each block | `python:docs` |
| `mise run example` | Run one example from examples/manifest.toml, starting its services first | - |
| `mise run format` | Rewrite files (--check only reports) | `core:format`, `python:format` |
| `mise run gen` | Regenerate derived files (AGENTS.md, CODEOWNERS, dependency config, labels, ...) | `docs:gen` |
| `mise run lint` | Static checks that do not need types | `core:lint`, `docs:lint`, `python:lint` |
| `mise run matrix` | List the render matrix cases (pairwise or full) and what each changes | - |
| `mise run render` | Render an example into .renders/<example> from the working tree | - |
| `mise run schema` | Write docs/schema/ (answers schemas and structure manifest) from copier.yml and template/ (--check: fail on drift) | - |
| `mise run security` | Secret, dependency, config and license scans | `core:security`, `python:security` |
| `mise run self` | Keep the generator's managed files equal to its own render (--check: fail on drift) | - |
| `mise run setup` | Install tools, dependencies and git hooks. Never prompts | `core:setup`, `python:setup` |
| `mise run snapshots` | Refresh tests/snapshots/ from the examples after changing rendered output | - |
| `mise run test-docs` | Code samples in the docs | `python:test-docs` |
| `mise run test-e2e` | End-to-end tests against built artifacts | `core:test-e2e`, `docs:test-e2e`, `python:test-e2e` |
| `mise run test-examples` | Run every example (end-to-end tier and weekly); --network adds the ones that need it | - |
| `mise run test-int` | Integration tests | `core:test-int`, `python:test-int` |
| `mise run test-matrix` | Render each matrix case and run its setup and check (MATRIX=pairwise, full or none) | - |
| `mise run test-renders` | Render each example and run the render's own verbs (-- --flavour minimal, general, python, rust, web-next, web-astro, polyglot, polyglot-rust, polyglot-web, polyglot-service or lifecycle) | - |
| `mise run test-unit` | Unit tests | `python:test-unit` |
| `mise run types` | Type checking | `python:types` |
| `mise run validate` | Check an answers file against docs/schema/ (a .copier-answers.yml, or a --data-file) | - |
<!-- <<< hello-agentic:verbs -->

## Repository Layout

The repository is composed of **blocks**: each block owns a folder, its tool pins in `.config/mise/conf.d/<block>.toml`, and its tasks (`<block>:<verb>`). The enabled blocks are listed in `.config/blocks.toml`; turn one on or off with `mise run hello-agentic:blocks`.

<!-- >>> hello-agentic:layout -->
| Block | Folder | What it is |
| :---- | :----- | :--------- |
| `core` | `.` | Community and policy files, repo tooling, workflows and the derived-file tasks |
| `docs` | `docs` | Zensical documentation site published to GitHub Pages |
| `python` | `.` | Python package: uv, ruff, ty, pytest, Sybil, coverage, checked wheel builds and the API reference |
<!-- <<< hello-agentic:layout -->

Key locations:

- `.config/mise/config.toml`: settings, `[env]` and the verb registry.
- `.config/mise/tasks/<block>/`: file tasks, such as `.config/mise/tasks/core/lint`.
- `.config/`: tool configuration (`rumdl.toml`, `yamllint.yaml`, `typos.toml`, `gitleaks.toml`, ...) and the inputs of the generated files (`blocks.toml`, `agents.toml`, `community.toml`, `readme.toml`).
- `.github/`: workflows, issue forms, the PR template, `CODEOWNERS` and the Renovate config.
- `docs/`: the documentation site, built with [Zensical](https://zensical.org).

### Generator Layout

The generator is a python-size render of its own template. On top of the files every such render has, it holds the template and its tooling:

| Path | Holds |
| :-- | :-- |
| `copier.yml` | Questions, validators, post-render tasks and composition settings |
| `template/` | The rendered tree; `.jinja` files are rendered, and file names may hold `{% if %}` conditions |
| `blocks/<block>/` | `block.toml` metadata plus the fragments shared files include |
| `includes/` | Shared Jinja macros: the managed-file header and the CI helpers |
| `extensions/` | Jinja extensions for blocks, names, versions and formatting; each is self-contained because copier loads them by file path |
| `defaults/` | The owner's `.github` defaults repository (`mise run defaults` renders it) |
| `src/hello_agentic/` | The `hello-agentic` CLI: `render`, `snapshots`, `matrix`, `selfhost`, `adopt` (with `codemods`), `migrations` and `defaults` |
| `examples/<name>/` | The copier answers (`answers.yml`) for each showcase and test render, with a `cli.md` that renders it |
| `tests/` | `unit/`, `integration/`, `e2e/`, `renders/` and `matrix/` tiers, plus committed `snapshots/` |
| `.config/self.yml` | The answers that describe the generator itself |
| `.config/mise/conf.d/generator.toml` | The tasks only a generator has |
| `docs/.scripts/generator_macros.py` | The question, block and verb reference pages, on top of the render's own macros |

### Self-Hosting

`mise run self` renders the template with `.config/self.yml` and keeps every file such a render manages equal to the render: workflows, actions, mise tasks, agent setup, tool configs and the policy files. The demo lines are stripped as `mise run hello-agentic:strip` would, and a short overlay in `src/hello_agentic/selfhost.py` adds what only a generator needs (its Jinja sources, snapshots and renders are not this repo's code, so the checks leave them alone). Files a render owns after its first copy (this guide, the README, the changelog, `pyproject.toml`, `zensical.toml`, the docs pages, code and tests) are written once and then edited here. `mise run self --check` and the integration tier fail when a managed file drifts. So edit the template, never the copy, then run `mise run self`.

The generator's own tasks, in `.config/mise/conf.d/generator.toml`:

| Task | Does |
| :-- | :-- |
| `mise run self [--check]` | Keep the managed files equal to the generator's own render, then refresh the derived files |
| `mise run render <example>` | Render an example into `.renders/<example>` from the working tree |
| `mise run snapshots [examples]` | Refresh `tests/snapshots/` after a change to rendered output |
| `mise run test-renders [args]` | Render each example and run its own verbs (`-k python` for one flavour) |
| `mise run test-matrix` | Render each matrix case and run its own `setup` and `check` (`MATRIX=pairwise`, `full` or `none`) |
| `mise run matrix [pairwise\|full]` | List the render matrix cases and what each one changes |
| `mise run defaults` | Render the owner's `.github` defaults repository into `.renders/github-defaults` |
| `mise run hello-agentic:adopt <repo> [--answers <file>] [--apply]` | Plan adopting an existing repo; `--apply` does it on a `hello-agentic/adopt` branch |

## Environment

<!-- >>> hello-agentic:env -->
mise loads `.env` (copy `.env.example`); uncomment only the keys you want to override.

| Key | What it does |
| :-- | :----------- |
| `CHANGED_ONLY` | 1 limits per-file formatters and linters to files changed since CHANGED_BASE (type checks stay whole-project). |
| `CHANGED_BASE` | Base ref for CHANGED_ONLY. |
| `SECURITY_LICENSE_STRICT` | 1 fails python:security on non-allowlisted dependency licenses. |
| `SECURITY_OFFLINE` | 1 skips mise audit, osv-scanner and trivy, and runs zizmor offline. |
| `LINKS_OFFLINE` | 1 makes the link check skip remote links. |
| `GH_TOKEN` | GitHub token for zizmor's online audits and the gh CLI (read-only is enough). |
| `HELLO_AGENTIC_OFFLINE` | 1 skips the registry name checks in renders (set in generator.toml). |
<!-- <<< hello-agentic:env -->

`.config/mise/config.toml` enables top-level `redactions` for credential-shaped keys (`*_TOKEN`, `*_SECRET`, `*_KEY`, `*_PASSWORD`, `DATABASE_URL`) so values loaded from `.env` are masked in `mise run` task output while boolean switches stay readable.

## Quality Checks

- **Formatting:** [rumdl](https://rumdl.dev) for Markdown, [yamlfmt](https://github.com/google/yamlfmt) for YAML, [tombi](https://tombi-toml.github.io/tombi/) for TOML, [oxfmt](https://oxc.rs/docs/guide/usage/formatter) for JSON/JSONC/JSON5 and [shfmt](https://github.com/mvdan/sh) for shell, plus each block's own formatter. `mise run format` rewrites files; `mise run format --check` only reports.
- **Linting:** rumdl, [yamllint](https://yamllint.readthedocs.io/), tombi, [ShellCheck](https://www.shellcheck.net/), [typos](https://github.com/crate-ci/typos), [jactionlint](https://github.com/jdx/jactionlint), [reuse](https://reuse.software) for SPDX headers and [lychee](https://lychee.cli.rs) for links (local links offline on every `mise run lint`; external links weekly in CI, or with `mise run core:test-int`).
- **Security:** [gitleaks](https://github.com/gitleaks/gitleaks), [osv-scanner](https://google.github.io/osv-scanner/), [trivy](https://trivy.dev/) and [zizmor](https://docs.zizmor.sh/) through `mise run security`. Set `SECURITY_OFFLINE=1` to skip the scanners that need the network.

## Testing

| Suite | Command | What it covers |
| :---- | :------ | :------------- |
| Unit | `mise run test-unit` | The extensions' filters and validators and the CLI, with no render |
| Integration | `mise run test-int` | Every example (plus edge-case variants and the pairwise matrix cases) renders, matches its snapshot, holds no stray Jinja, passes REUSE, keeps shell tasks bash 3.2 safe, and takes a `copier update` across a template release. The generator's managed files match its own render |
| End-to-end | `mise run test-e2e` | The installed `hello-agentic` command (CI tests the built wheel) and the examples, each of which renders its answers |
| Renders | `mise run test-renders` | Each render runs `mise run setup`, then its own `format --check`, `lint`, `security`, `check`, `gen --check`, docs build, preview and prune, release checks and git hooks |
| Matrix | `mise run test-matrix` | Each matrix case renders, runs `mise run setup` and passes its own `check` |
| Coverage | `mise run cov` | Coverage reports in lcov and Markdown |

Tests are grouped in classes, one per unit under test, and every test is tagged with one pathway, which sets how often CI runs it (`TEST_CADENCE=pr|main|nightly|weekly`):

- **`smoke`**: fast, critical-path checks. Run on every pull request (unit, integration, and end-to-end).
- **`sanity`**: detailed tests of core behavior and expected edge cases. Unit and integration suites run on every pull request (`TEST_CADENCE=pr`); end-to-end browser tests run on `main`.
- **`regression`**: deep tests and past bugs. Unit and integration suites run on `main`, `nightly`, and `weekly`; tests tagged `on_nightly` or `on_weekly` are deferred to those cadences.

Running a suite without filters runs every pathway.

The renders and matrix tiers are slow and fill a small disk, so `.github/workflows/generator.yml` runs them on `main`, weekly and on pull requests labelled `ci:full`, one job per flavour. Locally, run one flavour at a time: `mise run test-renders -k "python and not lifecycle"`, then `-k lifecycle`.

### Render Matrix

The examples cover the showcases; the matrix in `src/hello_agentic/matrix.py` covers the combinations between them. Its factors are the answers that change what renders: size, the polyglot stack (which language blocks and which primary), the docs and oci blocks, registries, the PyPI index, Python versions, fuzzing, Pages, Discussions, agent providers and agent review. Rules drop the combinations copier refuses, such as GHCR without the oci block. The pairwise set is a greedy search over every legal row, so it covers every legal pair, and its case names are stable. The integration tier renders the pairwise cases too, so every structural test runs over them.

```bash
mise run matrix                      # list the pairwise cases
MATRIX=full mise run test-matrix     # every block and registry combination
```

### Snapshots

`tests/snapshots/<example>/` is the full tree copier renders for that example, post-render tasks skipped. The template commit is replaced by a fixed marker, so a snapshot changes only when output does. When a template change is intended, run `mise run snapshots` and commit the result; the diff is the review of what every rendered repo will receive.

### Testing on macOS bash

Rendered shell tasks must run on bash 3.2, which macOS ships as `/bin/bash`. An integration test rejects the bash 4 constructs that break there (`mapfile`, unguarded empty-array expansions), and the generator workflow runs the python renders on macOS with `/bin` first on `PATH`. To do the same locally on a Mac:

```bash
PATH="/bin:/usr/bin:$PATH" mise run test-renders -k "python and not lifecycle"
```

### Examples

`examples/manifest.toml` lists every example under `examples/`: here, each one is a set of copier answers whose `cli.md` renders it. `mise run example <topic>` runs one (`--surface` picks a leg) and `mise run test-examples` runs them all; `mise run test-e2e` includes them, and CI runs them against the built wheel. Examples that need the network run in the weekly workflow (`mise run test-examples --network`). `examples/CONTRIBUTING.md` says what makes a good example, and `mise run gen` checks the manifest and rewrites the index in `examples/README.md`.

## Docs

`mise run docs:serve` serves the site with live reload, and `mise run docs:build` builds it as CI does. The project and community pages under `docs/project/` include the root and `.github/` files, so edit the source file, never the page.

## Continuous Integration

The PR pipeline (`.github/workflows/pr.yml`, with its stages in `ci.yml`) runs the same verbs as your machine, so `mise run check` passing locally means the quality stage passes. The `main` ruleset requires `ci-ok` (covering every job in `pr.yml` and `ci.yml`) and `pr | hygiene` (from `.github/workflows/pr-hygiene.yml`, so title and PR body edits turn green without restarting CI). The targets: lint feedback within 5 minutes, and `ci-ok` within 15 minutes for a typical pull request with warm caches; a job that pushes past them is worth splitting or caching. Each job runs these commands:

<!-- >>> hello-agentic:ci -->
| Workflow | Job | Commands |
| :------- | :-- | :------- |
| `agents-verify.yml` | agent-ready \| verify | `mise run agents:verify` |
| `ci.yml` | quality \| core | `mise run core:format --check`, `mise run core:lint` |
| `ci.yml` | security \| core | `mise run core:security`, `mise run repo:lock-actions` |
| `ci.yml` | derived files \| core | `mise run gen --check` |
| `ci.yml` | quality \| docs | `mise run docs:lint` |
| `ci.yml` | quality \| python | `mise run python:format --check`, `mise run python:lint`, `mise run python:types`, `mise run python:security` |
| `ci.yml` | test \| python (…, …) | `mise run python:test-unit`, `mise run python:test-int` |
| `ci.yml` | test-docs \| python | `mise run python:test-docs` |
| `ci.yml` | coverage \| python | `mise run python:cov` |
| `ci.yml` | build \| python | `mise run python:build` |
| `ci.yml` | e2e \| examples | `mise run test-examples` |
| `ci.yml` | test-e2e \| python (…, …) | `mise run python:test-e2e` |
| `ci.yml` | build \| docs | `mise run docs:build`, `mise run docs:test-e2e` |
| `generator.yml` | generator \| renders (…, …) | `mise run test-renders` |
| `generator.yml` | generator \| matrix | `mise run matrix`, `mise run test-matrix` |
| `main.yml` | deploy dev \| docs | `mise run docs:deploy` |
| `maintenance.yml` | cleanup \| daily | `mise run docs:prune` |
| `nightly.yml` | coverage \| baseline | `mise run core:coverage-baseline`, `mise run repo:pr` |
| `previews.yml` | preview \| docs | `mise run docs:preview` |
| `release-manual.yml` | release \| tag | `mise run release:verify` |
| `release-pr.yml` | release \| pr | `mise run release:pr` |
| `release.yml` | release \| verify | `mise run release:verify` |
| `release.yml` | release \| build | `mise run release:build` |
| `release.yml` | release \| GitHub | `mise run release:publish` |
| `release.yml` | release \| docs | `mise run docs:deploy` |
| `security.yml` | security \| core (full history) | `mise run core:security` |
| `weekly.yml` | links \| full check | `mise run core:test-int`, `mise run docs:links-external` |
| `weekly.yml` | weekly \| examples (network included) | `mise run test-examples` |
| `weekly.yml` | weekly \| tests (on_weekly included) | `mise run python:test-unit`, `mise run python:test-int` |
| `weekly.yml` | settings \| drift | `mise run repo:apply --check` |
<!-- <<< hello-agentic:ci -->

The build stage runs `mise run python:build`, and the end-to-end stage tests that wheel rather than an editable install. To do the same locally:

```bash
mise run build
PYTHON_WHEEL=$(ls dist/*.whl) mise run test-e2e
```

## Dependency Policy

- **Updates:** Renovate runs as a workflow in this repository (`dependencies.yml`, with the bots app token) and opens grouped pull requests every Monday from `.github/renovate.json5`: one group per package manager for minor and patch updates, a `toolchain` group for Actions, images and the mise pins in `.config/mise/conf.d/`, and one pull request per major update. A release must be 7 days old first (14 for a major), so a bad release has time to be pulled. Development dependencies and image digests merge themselves once `ci-ok` passes; Actions and runtime dependencies wait for a person. The Dependency Dashboard issue lists what is pending, and ticking a box there runs Renovate at once.
- **Template updates** arrive the same way: Renovate's `copier` manager opens a pull request when markurtz/hello-agentic releases.
- **Security updates** are not held by the schedule or the release age: Renovate opens them as soon as GitHub or OSV publishes an advisory.
- **Emergency cooldown overrides:** Package managers enforce the 7-day release age locally as well. During an urgent advisory fix inside that window, pass a scoped override (`uv lock --exclude-newer false`).
- **New dependencies** need a reason in the pull request, a license compatible with Apache-2.0 (release builds list every third-party license in `THIRD_PARTY_LICENSES.txt`), and an active upstream. Large or unusual ones start as an issue (see [GOVERNANCE.md](GOVERNANCE.md)).
- **Vulnerabilities** in dependencies are found by `osv-scanner` on every pull request; an ignore in `.config/osv-scanner.toml` needs a reason and an expiry date.

## Git Hooks

`mise run setup` installs the git pre-commit hook (`mise run hooks:install`, which writes it with `mise generate git-pre-commit`). On each commit it runs `mise run hooks:run`: [prek](https://prek.j178.dev) with the hooks in `.pre-commit-config.yaml`. On every commit they fix file hygiene issues, format the staged files, run `mise run check:fast` and scan the staged changes for secrets. In CI, `core-quality` also runs the file-hygiene checks across the whole repository (`SKIP=format,check-fast,gitleaks prek run -c .pre-commit-config.yaml --all-files`).

## Updating from the Template

This repository is its own template: `mise run self` takes every template change at once, so there is no `copier update` here. The answers are recorded in `.copier-answers.yml` and `.config/self.yml`, and copier itself is pinned in `.config/mise/conf.d/core.toml`. The tasks a render uses to update stay available:

```bash
mise run hello-agentic:update            # latest release; conflicts stay as inline markers
mise run hello-agentic:blocks --add docs # turn a block on or off at the current version
mise run check
```

Files that start with a "Managed by markurtz/hello-agentic (its own render)" header come from the template; change the template, then run `mise run self`.

## Releasing

Releases start from a tag `vX.Y.Z` on `main`:

1. Move the `[Unreleased]` entries in `CHANGELOG.md` into a `## [X.Y.Z] - YYYY-MM-DD` section, stamp `version` and `date-released` in `CITATION.cff`, run `mise run repo:gen`, and merge the pull request.
1. Run the `release-manual` workflow (Actions, then Run workflow) with the version. It checks the changelog section with `mise run release:verify` and tags `main` as the bots app. The `release-tags` ruleset lets only the bots app and admins create `v*` tags, so an admin can also push the tag by hand.

Pushing the tag starts `.github/workflows/release.yml`, which checks the tag with `mise run release:verify`, builds the assets with `mise run release:build` (every package, `THIRD_PARTY_LICENSES.txt`, the source archive, its SBOM and `SHA256SUMS`), waits for an owner's approval in the `release` environment, then publishes.

`release-pr.yml` automates release pull requests from Conventional Commits when the repository variable `RELEASE_PR_ENABLED` is `true` (kept `false` by default while `release-manual.yml` is the active release path). With it on, the release pull request is the changelog's "Unreleased" section: each merged pull request's title becomes an entry, and gitversioned stamps the version into the manifests and `CITATION.cff`. A maintainer can add the `agent:changelog` label to the release pull request to have an agent rewrite that release's section: it groups related entries, writes clearer summaries and checks the Migrations list, then pushes one commit to the pull request for review. It never tags or publishes.

People never edit released changelog sections, create `v*` tags outside these workflows, or publish packages from a laptop.

## Troubleshooting

- **A tool is missing or the wrong version:** run `mise install`, then `mise doctor`. Make sure mise is [activated](https://mise.jdx.dev/getting-started.html#activate-mise) in your shell, so the pinned tools come first on your `PATH`.
- **`mise run check` says a generated file is out of date:** run `mise run gen` and commit the result. Never edit a file or region marked as generated.
- **A git hook fails on commit:** run the command it names (usually `mise run format` or `mise run check:fast`), stage the fixes and commit again.
- **Link check failures:** `mise run lint` and `LINKS_OFFLINE=1 mise run core:test-int` check local links only; `mise run core:test-int` checks external links too. Fix local links; for an external one that is down, wait for the weekly run before adding it to `.config/lychee.toml`.

## Package Notes

<!-- >>> hello-agentic:packages -->
Everything lives at the root; there are no package folders.
<!-- <<< hello-agentic:packages -->
