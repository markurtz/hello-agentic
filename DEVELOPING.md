<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Developing `markurtz/template`

This guide covers the generator's tools, its layout, how renders are tested and how to see the effect of a change on every rendered repo.

## Setup & Prerequisites

The generator is a Python-size repo of its own standard: [mise](https://mise.jdx.dev) pins every tool and runs every verb, and [uv](https://docs.astral.sh/uv/) manages the Python environment.

### Supported Operating Systems

- **macOS & Linux:** supported and tested; CI runs the end-to-end tier on both.
- **Windows:** not tested. Use [WSL 2](https://learn.microsoft.com/windows/wsl/).

### Local Setup

- **[Git](https://git-scm.com/)** 2.30 or newer.
- **[mise](https://mise.jdx.dev)**, [activated in your shell](https://mise.jdx.dev/getting-started.html#activate-mise).

```bash
git clone https://github.com/markurtz/template.git
cd template
mise trust
mise run setup      # pinned tools, the uv environment and the git hooks
```

## Developer Quickstart

```bash
git checkout -b feat/my-change
mise run format                 # rewrite files
mise run check                  # format check, lint, types, unit tests
mise run test-int               # render every example and check the trees
mise run render general         # look at a render in .renders/general
mise run snapshots              # refresh tests/snapshots/ when rendered output changes
```

## Repository Structure

| Path | Holds |
| :-- | :-- |
| `copier.yml` | Questions, validators, post-render tasks and composition settings |
| `template/` | The rendered tree; `.jinja` files are rendered, and file names may hold `{% if %}` conditions |
| `blocks/<block>/` | `block.toml` metadata plus the fragments shared files include |
| `includes/` | Shared Jinja macros: the managed-file header and the CI helpers |
| `extensions/` | Jinja extensions for blocks, names, versions and formatting; each is self-contained because copier loads them by file path |
| `src/template_tools/` | The `template-tools` CLI and its modules: `render`, `snapshots`, `matrix`, `selfhost`, `adopt` (with `codemods`), `migrations` and `version` |
| `examples/<name>/answers.yml` | Answers for each showcase and test render |
| `tests/` | `unit/`, `integration/`, `e2e/` and `matrix/` tiers, plus committed `snapshots/` |
| `docs/` | The generator's [Zensical](https://zensical.org) site; reference pages come from macros in `docs/.gen/macros.py` |

## Coding Workflows

| Verb | Does |
| :-- | :-- |
| `mise run setup` | Install tools, dependencies and git hooks. Never prompts |
| `mise run format` | Rewrite files (`--check` only reports): ruff, rumdl and taplo |
| `mise run lint` | ruff, rumdl, taplo, typos, actionlint and reuse |
| `mise run types` | ty over `src/`, `extensions/`, `tests/` and `docs/.gen/` (`PYTHON_TYPES=mypy` swaps it) |
| `mise run security` | Ruff security rules and a zizmor audit of the generator's workflows |
| `mise run test-unit` | Unit tests for extensions and tooling |
| `mise run test-int` | Render every example and check the rendered trees |
| `mise run test-e2e` | Render every example and run each render's own setup, verbs and git hooks |
| `mise run test-matrix` | Render each matrix case and run its own setup and `check` (`MATRIX=pairwise`, `full` or `none`) |
| `mise run cov` | Unit and integration coverage (lcov and Markdown) |
| `mise run check` | Format check, lint, types and unit tests |
| `mise run docs:build` / `docs:serve` | Build (strict) or serve the docs site |
| `mise run docs:test-int` | Build the site and check every link in it with lychee (`LINKS_OFFLINE=1` checks local links only) |
| `mise run self [--check]` | Copy the shared tool configs from the generator's own render (`.config/self.yml`); `--check` fails on drift, also of shared tool pins |
| `mise run render <example>` | Render an example into `.renders/<example>` |
| `mise run snapshots [examples]` | Refresh `tests/snapshots/` |
| `mise run matrix [pairwise\|full]` | List the render matrix cases and what each one changes |
| `mise run template:adopt <repo> [--answers <file>] [--apply]` | Plan adopting an existing repo; `--apply` does it on a `template/adopt` branch |

### Testing Strategy

| Tier | What it covers |
| :-- | :-- |
| Unit | The extensions' filters and validators and the CLI, with no render |
| Integration | Every example (plus edge-case variants) renders, matches its snapshot, holds no stray Jinja, passes REUSE, keeps shell tasks bash 3.2 safe, and takes a `copier update` across a template release without conflicts. The rendered Python tasks are imported and tested function by function |
| End-to-end | Each render runs `mise run setup`, then its own `format --check`, `lint`, `security`, `check`, `gen --check`, docs build, preview and prune, release checks, and git hooks, including a hook that blocks a commit holding a token |
| Matrix | Each matrix case renders, runs `mise run setup` and passes its own `check`. The pairwise set (about 20 cases) holds every legal pair of answer values at least once; the full set renders every legal size, block and registry combination |

### Render Matrix

The examples cover the showcases; the matrix in `src/template_tools/matrix.py` covers the combinations between them. Its factors are the answers that change what renders: size, the polyglot stack (which language blocks and which primary), the docs and oci blocks, registries, the PyPI index, Python versions, fuzzing, Pages, Discussions, agent providers and agent review. Rules drop the combinations copier refuses, such as GHCR without the oci block. The pairwise set is a greedy search over every legal row, so it covers every legal pair (allpairspy drops pairs once rules apply), and its case names are stable. The integration tier renders the pairwise cases too, so every structural test runs over them. CI runs the pairwise set at `check` level on every pull request and the full set nightly.

```bash
mise run matrix                      # list the pairwise cases
MATRIX=full mise run test-matrix     # every block and registry combination
```

Every test carries one intent marker: `smoke` (critical path), `sanity` (core behavior and edge cases) or `regression` (past bugs and deep checks). Select one with `-m`, for example `uv run pytest tests/integration -m smoke`.

### Snapshots

`tests/snapshots/<example>/` is the full tree copier renders for that example, post-render tasks skipped. The template commit is replaced by a fixed marker, so a snapshot changes only when output does. When a template change is intended, run `mise run snapshots` and commit the result; the diff is the review of what every rendered repo will receive.

### Testing on macOS's bash

Rendered shell tasks must run on bash 3.2, which macOS ships as `/bin/bash`. An integration test rejects the bash 4 constructs that break there (`mapfile`, unguarded empty-array expansions), and CI runs the end-to-end tier nightly on macOS with `/bin` first on `PATH`. To do the same locally on a Mac:

```bash
PATH="/bin:/usr/bin:$PATH" mise run test-e2e
```

## Git Hooks

`mise run setup` installs git hooks with [prek](https://prek.j178.dev) from `.config/prek.toml`. They fix file hygiene, then run `mise run format` and `mise run lint`.

## Continuous Integration

`.github/workflows/ci.yml` runs the local gate, security lint, the docs build and the integration tier on every pull request, and adds the end-to-end tier on Linux and macOS on `main`, nightly and on demand. Its `ci-ok` job is the only required check. Actions are pinned to full commit SHAs and the workflow starts from `permissions: {}`.

## Releasing

Releases are tagged `vX.Y.Z` from `main` after the `## [Unreleased]` section of [CHANGELOG.md](CHANGELOG.md) is renamed for the version. Rendered repos pick the release up through their weekly `copier update` pull request; changes they must act on are listed under **Migrations**.

Before each tag, recheck what the template copies from upstream conventions:

- How Claude Code, Codex, Copilot, Cursor, Gemini CLI and Antigravity load `AGENTS.md`, skills and hooks (`NATIVE_SKILLS` and `PROVIDER_FILES` in the `agents:gen` task), and whether GitHub Copilot code review still needs `.github/copilot-instructions.md`.
- The [OpenSSF Baseline](https://baseline.openssf.org/) controls behind the OSPS Baseline docs page, and the [Security Insights](https://github.com/ossf/security-insights) schema version `repo:gen` writes.
