<!--
Copyright 2026 markurtz

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
-->

# AGENTS.md — AI Agent & Coding Assistant Guide

This file gives AI coding assistants the context, commands and boundaries for working in this repository.

## System Overview

`markurtz/template` is the copier source that renders every repo of the standard in three sizes: general, python and polyglot. It is itself a Python-size repo: uv for Python, mise for tools and verbs.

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
| `mise run lint` | ruff, rumdl, taplo and typos |
| `mise run types` | ty over `src/`, `extensions/`, `tests/` and `docs/.gen/` |
| `mise run security` | Ruff security rules |
| `mise run test-unit` | Unit tests |
| `mise run test-int` | Render every example and check the trees |
| `mise run test-e2e` | Run each render's own `setup` and `check` |
| `mise run cov` | Coverage for unit and integration tests |
| `mise run check` | format check, lint, types and unit tests |
| `mise run docs:build` | Build the docs site |
| `mise run render <example>` | Render `examples/<example>` into `.renders/<example>` |

Run `mise run check` before every commit and `mise run test-int` after any change under `template/`, `blocks/`, `includes/` or `extensions/`.

## Code Standards

- Every file starts with the Apache-2.0 license header.
- Modules: docstring first, imports at module level only (sorted), then `__all__`, then public constants (annotated with `Annotated[..., "description"]`), classes, public functions, and private helpers last.
- Docstrings use Sphinx fields (`:param:`, `:returns:`, `:raises:`).
- Identifiers are at least three characters, except standard abbreviations.
- Tests: one `Test<Name>` class per function or class, a one-line docstring per test, one intent marker (`smoke`, `sanity`, `regression`), and the tier marker set with `pytestmark`.
- Templates never hard-code a block folder; use `paths('<block>')` or `block_folders`.

## Boundaries

- Never edit `.copier-answers.yml` in a render by hand, or committed snapshots without re-rendering.
- A change to rendered output must update `tests/snapshots/`.
- Commits and PR titles are Conventional Commits with a block scope (`core`, `docs`, ...) or `deps`, `ci`, `docs`, `release`.
