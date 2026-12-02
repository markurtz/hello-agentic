---
name: python
description: Conventions for the Python package in packages/python/src/hello_agentic_polyglot_rust/ and its tests. Use when you change Python code, its settings or its dependencies.
paths: ["packages/python/src/**", "packages/python/tests/**", "packages/python/pyproject.toml", "pyproject.toml"]
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-rust project
Managed by markurtz/hello-agentic (version in .copier-answers.yml) — local edits are kept by copier update but may conflict
-->

# Python Package

## Layout

| Path | Holds |
| :--- | :---- |
| `packages/python/src/hello_agentic_polyglot_rust/` | The package (`settings.py`, when present, reads environment keys listed in `.env.example`) |
| `packages/python/tests/unit/`, `packages/python/tests/integration/`, `packages/python/tests/e2e/` | One folder per tier; the folder sets the tier, a marker sets the pathway |
| `packages/python/pyproject.toml` | Package metadata and build configuration |
| `pyproject.toml` | Workspace dependencies, dependency groups and every tool's settings |

## Rules

- Add dependencies with `uv add <name>` (`uv add --group dev <name>` for tools); never edit `uv.lock` by hand.
- Every public function, class and module has a docstring with `:param:` and `:returns:` lines, and every module lists `__all__`.
- Constants are typed with `Annotated[type, "what it is"]`.
- Log through `logging.getLogger(__name__)`; never print from library code.
- Type-check with `mise run python:types`; do not add `# type: ignore` without a reason in the same comment.
- Tests are classes (`TestThing`), one per unit, each test tagged `smoke`, `sanity` or `regression`.
- Docstring examples run as tests (`mise run python:test-docs`), so keep them true.

## Verbs

`mise run python:format`, `python:lint`, `python:types`, `python:security`, `python:test-unit`, `python:test-int`, `python:test-e2e`, `python:test-docs`, `python:cov` (coverage report) and `python:build` (wheel and sdist into `dist/`).
