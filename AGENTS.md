<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# AGENTS.md — AI Agent & Coding Assistant Guide

This file gives AI coding assistants the context, commands and boundaries for working in this repository.

## System Overview

`markurtz/template` is the copier source that renders every repo of the standard in three sizes: general, python and polyglot. It is itself a Python-size repo: uv for Python, mise for tools and verbs. Its editor, git, spell-check, Markdown, TOML, link-check and workflow-audit configs are rendered from its own templates by `mise run self`; edit the template, not those copies.

- **Primary Languages:** Python 3.11+, Jinja templates, TOML and YAML
- **Package and Tool Managers:** uv (Python), mise (tools and tasks)
- **Key Dependencies:** copier, copier-template-extensions, Jinja2, Typer, Zensical

## Core Directories & Architecture

- `copier.yml`: questions, validators, post-render tasks and composition settings.
- `template/`: the rendered tree. `.jinja` files are rendered; file names may hold `{% if %}` conditions.
- `blocks/<block>/`: `block.toml` metadata plus fragments that shared files include.
- `includes/`: shared Jinja macros, such as the managed-file header.
- `extensions/`: Jinja extensions, each self-contained because copier loads them by file path.
- `src/template_tools/`: generator tooling and the `template-tools` CLI.
- `examples/<name>/answers.yml`: copier answers for each showcase and test render.
- `tests/`: `unit/`, `integration/`, `e2e/` and committed `snapshots/`.
- `docs/`: the Zensical site; reference pages are built by macros in `docs/.gen/macros.py`.

## Environment & Developer Workflows

```bash
mise run setup
```

| Command | Does |
| :-- | :-- |
| `mise run format` | Rewrite files (`--check` only reports) |
| `mise run lint` | ruff, rumdl, taplo, typos, actionlint and reuse |
| `mise run types` | ty over `src/`, `extensions/`, `tests/` and `docs/.gen/` |
| `mise run security` | Ruff security rules and zizmor over `.github/` |
| `mise run test-unit` | Unit tests |
| `mise run test-int` | Render every example and check the trees |
| `mise run test-e2e` | Run each render's own `setup` and `check` |
| `mise run test-matrix` | Run `check` in each pairwise matrix render (`MATRIX=full` for every block combination) |
| `mise run cov` | Coverage for unit and integration tests |
| `mise run check` | format check, lint, types and unit tests |
| `mise run docs:build` | Build the docs site (strict) |
| `mise run docs:test-int` | Check every link in the built site |
| `mise run self` | Re-copy the shared tool configs from the generator's own render (`--check` fails on drift) |
| `mise run render <example>` | Render `examples/<example>` into `.renders/<example>` |
| `mise run snapshots [examples]` | Refresh `tests/snapshots/` after a change to rendered output |
| `mise run matrix [pairwise\|full]` | List the render matrix cases |
| `mise run template:adopt <repo>` | Plan adopting an existing repo (`--apply` does it on a branch) |

Run `mise run check` before every commit and `mise run test-int` after any change under `template/`, `blocks/`, `includes/` or `extensions/`.

## Code Standards

- Every file starts with the two-line SPDX header (`SPDX-License-Identifier: Apache-2.0` and `SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project`) in the file's comment style; Jinja sources use a `{# ... -#}` comment. Files that cannot hold comments are listed in `REUSE.toml`. `reuse lint` runs in `mise run lint`.
- Modules: docstring first, imports at module level only (sorted), then `__all__`, then public constants (annotated with `Annotated[..., "description"]`), classes, public functions, and private helpers last.
- Docstrings use Sphinx fields (`:param:`, `:returns:`, `:raises:`).
- Identifiers are at least three characters, except standard abbreviations.
- Tests: one `Test<Name>` class per function or class, a one-line docstring per test, one intent marker (`smoke`, `sanity`, `regression`), and the tier marker set with `pytestmark`.
- Templates never hard-code a block folder; use `paths('<block>')` or `block_folders`.

## Boundaries

- Never edit `.copier-answers.yml` in a render by hand, or committed snapshots without re-rendering.
- A change to rendered output must update `tests/snapshots/` with `mise run snapshots`, committed with the change.
- Rendered shell tasks must run on bash 3.2 (macOS `/bin/bash`): no `mapfile`, and expand arrays that may be empty as `${arr[@]+"${arr[@]}"}`.
- Commits and PR titles are Conventional Commits with a block scope (`core`, `docs`, ...) or `deps`, `ci`, `docs`, `release`.
