<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Polyglot Repos

The polyglot size puts more than one language in one repo. The primary language sits at the root, laid out as its own scaffolder makes it, and every other block takes a folder of its own.

## Layout

| Folder | Holds | Blocks |
| :-- | :-- | :-- |
| `.` | The primary package: `pyproject.toml` and `src/` for a Python root, the core crate for a Rust root, the web app for a web root | python, rust or web |
| `crates/` | The Cargo workspace's crates: `core` (unless it is the root), `cli`, `python-ext`, `wasm` | rust, cli, python-ext, wasm |
| `apps/` | Deployable apps: `apps/web`, `apps/api` with its migrations, `apps/desktop` | web, api, db, desktop |
| `notebooks/` | marimo notebooks over the primary package | notebooks |
| `packages/` | Shared libraries that are not the primary package: `packages/client` | contract |

The rust block's `crates/core` holds the logic, and the other crates only wrap it. The python-ext binding is a uv workspace member, and the root package imports it when the binding is installed, falling back to pure Python when it is not. The wasm crate is also the npm package. The api app is a second uv workspace member with its own image, and the db block adds its tables, Alembic migrations and a Postgres compose service. The contract block generates a typed TypeScript client from the API's `openapi.json` into `packages/client`, which the web app uses to save analyses. The desktop block wraps the web build in Tauri; its crate is a Cargo workspace of its own, so only its jobs install the Linux webview libraries. The web app is a pnpm workspace member and reads its versions from the catalog in `pnpm-workspace.yaml`. The `node` block holds that workspace, oxlint and oxfmt. It turns on by itself when wasm or web is on and is never offered.

## Choosing the primary

The `primary` question picks the package at the root:

| Primary | Root | Moves | Offers |
| :-- | :-- | :-- | :-- |
| python | the Python package, as in the python size | nothing | every block |
| rust | the core crate: the root `Cargo.toml` is both the workspace and the package, named `<slug>` | the CLI crate becomes `<slug>-cli` (its binary keeps `<slug>`) | docs, rust, cli, wasm, web, desktop |
| web | the web app: its `package.json` is also the pnpm workspace root, and its tests stay in `tests/` and `e2e/` | `crates/core` keeps its place | docs, web, rust, cli, wasm, desktop |

The Python package and the blocks built on it (python-ext, api, db, contract, notebooks and oci) need the Python root in this release.

Pick by what the repo must ship, not by which language holds the most code:

| You are building | Primary | Why |
| :-- | :-- | :-- |
| A Python library or CLI, with or without a Rust core for speed | python | python-ext, notebooks and oci all build on the Python package |
| A web app with an HTTP API and a database (for example Next.js, FastAPI and Postgres) | python | api, db and contract need the Python root; the web app sits in `apps/web` |
| A Rust library or CLI published to crates.io, with optional wasm and a web or desktop front end | rust | the root crate is what users install, and no Python is needed |
| A web app first, with Rust crates (wasm) beside it and no Python | web | the root `package.json` is the app and the pnpm workspace |

When in doubt, take python: it offers every block. A container image (oci) for a Rust or web root is not offered yet. `template:adopt` picks the primary from what the repo's root holds; for a Rust root it leaves a binary in `src/main.rs` for review, since the root crate becomes the library and the command line lives in `crates/cli`.

`mise run gen` draws the package graph from each block's `uses` list in `block.toml`, and writes it into `AGENTS.md` and `docs/reference/packages.md`.

## Toolchains

| Language | Installed by | Pinned in |
| :-- | :-- | :-- |
| Rust | rustup, from `rust-toolchain.toml` (an exact stable release the weekly bump moves, with the wasm target when wasm is on) | `rust-toolchain.toml`; cargo subcommands in `.config/mise/conf.d/rust.toml` |
| Node and pnpm | mise | `.config/mise/conf.d/node.toml`; packages in the pnpm catalog, each at least 7 days old |
| wasm-pack, wasm-bindgen, binaryen | mise | `.config/mise/conf.d/wasm.toml`; the wasm-bindgen CLI must equal the crate's exact pin (`wasm:lint` checks) |

## The demo on each surface

The text-stats demo runs the same counting rule everywhere, so every surface gives the same numbers:

| Surface | Where | Tests |
| :-- | :-- | :-- |
| Rust core | `crates/core/src/lib.rs` (`src/lib.rs` for a Rust root) | unit, doctest, integration; property tests and a cargo-fuzz target with `fuzzing`; criterion benchmarks with `benchmarks` |
| CLI | `crates/cli` (`<slug> stats`) | runs the built binary |
| Python binding | `crates/python-ext` | pytest against the compiled module |
| WebAssembly | `crates/wasm` (`analyze`) | wasm-bindgen-test in Node and headless Chrome, Vitest on the built package |
| Web app | `apps/web` (the root for a web root; a textarea) | Vitest and Testing Library, Playwright with axe |
| Notebook | `notebooks/stats.py` (a chart of the top words) | run headless |
| API | `apps/api` (`POST /stats`; `POST /analyses` stores one with db) | pytest through the ASGI app, the image's `/health` and schema; migrations on SQLite and Postgres |

`mise run template:strip` removes the demo and leaves one test in each crate and app to grow from.

## Releases

One tag releases every package at the tag's version. `release:stamp` writes the version into `Cargo.toml` and the wasm `package.json` before the build, until gitversioned stamps them itself. The release workflow then publishes to each registry the answers name: PyPI (the root package and the binding wheels), crates.io (a dry run while `crates_dry_run` is on), npm (a dry run while `npm_dry_run` is on, with provenance) and GHCR. The CLI's archives and installers come from dist and are attached to the GitHub release.

## Render matrix

The matrix's `stack` factor adds the polyglot blocks to pairwise and full coverage: `crates` (rust, cli, python-ext), `wasm-astro` (rust, wasm and an Astro app), `all` (every block with Next.js), `rust-first` (a Rust root with cli, wasm, web and desktop) and `web-first` (an Astro root with rust and wasm). The `every` registries value publishes to every registry the row's blocks can reach. Single-block polyglot renders, such as rust alone or Astro without docs, are integration variants in `tests/integration/conftest.py`.
