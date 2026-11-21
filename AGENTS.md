# AGENTS.md: markurtz/template

This repo is the copier source that renders every repo of the standard. It is a Python-size repo: uv for Python, mise for tools and verbs.

## Setup

```sh
mise run setup
```

## Verbs

| Command | Does |
| --- | --- |
| `mise run setup` | Install tools, dependencies and git hooks |
| `mise run format` | Rewrite files (`-- --check` only reports) |
| `mise run lint` | ruff, rumdl, taplo and typos |
| `mise run types` | ty over `src/`, `extensions/` and `tests/` |
| `mise run test-unit` | Unit tests for the extensions and helpers |
| `mise run test-render` | Render the showcases and run their own `setup` and `check` |
| `mise run test-update` | `copier update` from the last tag to the working tree |
| `mise run check` | format check, lint, types and unit tests |
| `mise run render <showcase>` | Render `showcases/<showcase>.yml` into `.renders/<showcase>` |

## Layout

| Path | Holds |
| --- | --- |
| `copier.yml` | Questions, validators, tasks and composition settings |
| `template/` | The rendered tree. Files ending in `.jinja` are rendered; names may hold `{% if %}` conditions |
| `blocks/<block>/` | `block.toml` metadata plus fragments that shared files include |
| `extensions/` | Jinja extensions, loaded by copier-template-extensions |
| `src/template_tools/` | Generator tooling run with uv |
| `showcases/` | Answers files for the showcase renders |
| `tests/` | `unit/`, `render/`, `update/` and committed `snapshots/` |

## Rules

- Templates never hard-code a block folder; use `paths('<block>')`.
- Shared files are thin shells that loop over `blocks | enabled_blocks` and include each block's fragment.
- A change to rendered output must update `tests/snapshots/`.
- Commits and PR titles are Conventional Commits.
