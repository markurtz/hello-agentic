<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Polyglot Example

The polyglot showcase, published as [template-polyglot](https://github.com/markurtz/template-polyglot). It renders the python showcase with Python as the primary (root) package, plus a Cargo workspace:

- `crates/core/` holds the demo's Rust core, checked with rustfmt, clippy, nextest, cargo-deny, cargo-machete and cargo-hack, with llvm-cov coverage.
- `crates/cli/` is the `template-polyglot` command line (clap), released as dist archives and installers and published to crates.io (a dry run for the showcase).
- `crates/python-ext/` is the PyO3 binding, `template-polyglot-core` on PyPI: one abi3 wheel per platform, with committed pyo3-stub-gen stubs. The root package uses it through its `fast` extra and falls back to pure Python without it.
- `crates/wasm/` is the wasm-bindgen binding, `@markurtz/template-polyglot` on npm (a dry run for the showcase): built by wasm-pack, shrunk by wasm-opt within a size budget, tested in Node, headless Chrome and a Vitest browser test. It sits in the root pnpm workspace, linted by oxlint and formatted by oxfmt.
- `apps/web/` is the Next.js web app (static export, strict TypeScript), published to GitHub Pages under `/app/`: Vitest and Testing Library with MSW, Playwright with axe, a size-limit budget, TypeDoc into the docs and Lighthouse CI on PR previews. Astro is the other `web_framework` choice.
- `apps/api/` is the FastAPI service (`template-polyglot-api`, not published), with a committed `openapi.json` checked against the app and its own image on ghcr.io.
- `apps/api/migrations/` holds the Alembic migrations for the API's SQLModel tables, checked against the models on SQLite and on Postgres, which compose runs beside the API.

Each later block (contract, desktop, notebooks) joins this example as it lands.

| Answer | Value |
| :-- | :-- |
| size | polyglot |
| primary | python |
| blocks | core, docs, python, oci, rust, cli, python-ext, wasm, web |
| web_framework | next |
| registries | pypi (TestPyPI), crates (dry run), npm (dry run), ghcr |
| pages | on |

```bash
mise run render polyglot
cd .renders/polyglot
mise run setup
mise run check
```
