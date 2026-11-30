<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Template Examples

Each folder here is one complete set of copier answers plus a README that explains what it renders. The examples double as the generator's test fixtures: every one is rendered, checked and snapshotted on every PR, and the showcase examples are published as their own GitHub template repositories on each release.

## Prerequisites

1. **Install the tools:** `mise run setup` from the repository root installs copier, uv and every pinned tool.
1. **Trust the template:** renders load the generator's Jinja extensions and run post-render tasks, so `copier` is always called with `--trust`. The `render` task passes it for you.

> [!NOTE]
> Renders use the working tree, including uncommitted changes, so you can see the effect of an edit before you commit it.

## Example Index

| Example | Size | Blocks | Published as | Description |
| :-- | :-- | :-- | :-- | :-- |
| **[`general/`](general/)** | general | core, docs | [template-apache2.0](https://github.com/markurtz/template-apache2.0) | The general showcase: community and policy files, the full `.github/`, mise verbs and a Zensical docs site, with no language code. |
| **[`minimal/`](minimal/)** | general | core | Not published | The smallest legal render. Guards the core block against accidentally depending on another block. |
| **[`python/`](python/)** | python | core, docs, python, oci | [template-python](https://github.com/markurtz/template-python) | The python showcase: a root package built with hatchling and gitversioned, uv dependency groups, ruff, ty, pytest tiers, Sybil and coverage, plus the docs site. |
| **[`polyglot/`](polyglot/)** | polyglot | every block | [template-polyglot](https://github.com/markurtz/template-polyglot) | The polyglot showcase: the python showcase plus a Cargo workspace (the demo's Rust core, its CLI, its Python binding and its WebAssembly package), a Next.js web app, a FastAPI service with a database and a typed client, marimo notebooks and a Tauri desktop app. |

## Rendering an Example

```bash
# Render into .renders/<example>/ (recreated on every run)
mise run render general

# Then work inside the render like any other repo
cd .renders/general
mise run setup
mise run check
```

> [!TIP]
> **Run renders from the repository root.** The `render` task resolves `examples/<name>/answers.yml` relative to it.

## Adding an Example

1. Create `examples/<name>/answers.yml` with only the answers that differ from the defaults.
1. Add a `README.md` next to it describing what the render contains and why it exists.
1. Add a row to the **Example Index** above.
1. Run `mise run snapshots`, then `mise run test-int`, and commit the new snapshot under `tests/snapshots/<name>/`.

For more details, see the [Contributing Guide](https://github.com/markurtz/template/blob/main/.github/CONTRIBUTING.md).
