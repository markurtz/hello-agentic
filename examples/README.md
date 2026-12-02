<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Template Examples

Each folder here is one complete set of copier answers plus a README that explains what it renders. The examples double as the generator's test fixtures: every one is rendered, checked and snapshotted on every PR, and the published showcase examples are pushed as their own GitHub template repositories on each release.

## Prerequisites

1. **Install the tools:** `mise run setup` from the repository root installs copier, uv and every pinned tool.
1. **Trust the hello-agentic:** renders load the generator's Jinja extensions and run post-render tasks, so `copier` is always called with `--trust`. The `render` task passes it for you.

> [!NOTE]
> Renders use the working tree, including uncommitted changes, so you can see the effect of an edit before you commit it.

## Example Index

| Example | Size | Blocks | Published as | Description |
| :-- | :-- | :-- | :-- | :-- |
| **[`general/`](general/)** | general | core, docs | [hello-agentic-apache2.0](https://github.com/markurtz/hello-agentic-apache2.0) | The general showcase: community and policy files, the full `.github/`, mise verbs and a Zensical docs site, with no language code. |
| **[`minimal/`](minimal/)** | general | core | Not published | The smallest legal render. Guards the core block against accidentally depending on another block. |
| **[`python/`](python/)** | python | core, docs, python, oci | [hello-agentic-python](https://github.com/markurtz/hello-agentic-python) | The python showcase: a root package built with hatchling and gitversioned, uv dependency groups, ruff, ty, pytest tiers, Sybil and coverage, plus the docs site and GHCR image. |
| **[`rust/`](rust/)** | rust | core, docs, rust, oci | Not published | Single-package Rust showcase: root crate with Cargo, clippy, nextest, criterion benchmarks, cargo-fuzz, a Zensical docs site and a GHCR image. |
| **[`web-next/`](web-next/)** | web | core, docs, web, oci | Not published | Single-package Next.js showcase: static-export app with strict TypeScript, Vitest, Playwright, Lighthouse CI, a Zensical docs site and a GHCR image. |
| **[`web-astro/`](web-astro/)** | web | core, docs, web | Not published | Single-package Astro showcase: static site with strict TypeScript, Vitest, Playwright, Lighthouse CI and a Zensical docs site. |
| **[`polyglot/`](polyglot/)** | polyglot | every block | [hello-agentic-polyglot](https://github.com/markurtz/hello-agentic-polyglot) | The polyglot showcase: the python showcase plus a Cargo workspace (the demo's Rust core, its CLI, its Python binding and its WebAssembly package), a Next.js web app, a FastAPI service with a database and a typed client, marimo notebooks and a Tauri desktop app. |
| **[`polyglot-rust/`](polyglot-rust/)** | polyglot (primary: rust) | core, docs, rust, cli, python, python-ext, wasm, oci | Not published | Rust-first polyglot showcase: root Rust crate, CLI, Python workspace package with PyO3 binding, WebAssembly package, Zensical docs site and GHCR image. |
| **[`polyglot-web/`](polyglot-web/)** | polyglot (primary: web) | core, docs, web, python, rust, api, db, contract, desktop, oci | Not published | Web-first polyglot showcase: root Next.js app, FastAPI service with Postgres migrations and typed client, Python package, Rust core, Tauri desktop app, Zensical docs site and GHCR images. |
| **[`polyglot-service/`](polyglot-service/)** | polyglot (primary: python) | core, docs, python, api, db, notebooks, oci | Not published | Python-first service polyglot showcase: root Python package, FastAPI service with Postgres migrations, marimo notebooks, Zensical docs site and GHCR images. |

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

1. Create `examples/<name>/answers.yml`. Showcase `answers.yml` files follow the **explicit-pinning policy**: pin identity and shape fields (`project_name`, `description`, `owner`, `author_name`, `year`, `license_holder`, `size`, `primary` for `polyglot`, `blocks`, `pages`, `github_discussions`, and `registries` when applicable) so renders stay stable across copier defaults changes.
1. Add `examples/<name>/cli.md` passing `--skip-tasks` to `uv run --quiet hello-agentic render <name> --skip-tasks` and checking `.renders/<name>/.config/blocks.toml` (matching `network = false` in the manifest).
1. Add `examples/<name>/README.md` describing what the render contains, its pinned answers and how to render and check it.
1. Register `[example.<name>]` in `examples/manifest.toml` (tagging `published` vs `local-showcase`), add a row to the **Example Index** above, and add `"examples/<name>.md"` to the `Examples` nav in `zensical.toml`.
1. Run `mise run gen`, `mise run snapshots` and `mise run test-int`, and commit the new snapshot under `tests/snapshots/<name>/`.

For more details, see the [Contributing Guide](https://github.com/markurtz/hello-agentic/blob/main/.github/CONTRIBUTING.md).
