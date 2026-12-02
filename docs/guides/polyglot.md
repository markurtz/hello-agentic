---
title: "Polyglot Repos"
description: "Layout, primary selection, pinned toolchains, demo surfaces, releases, and matrix coverage for polyglot repos."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Polyglot Repos

The polyglot size puts more than one language or deployable component in one repo. Single-package sizes (`python`, `rust`, `web`) keep their own package at the repo root. In `polyglot`, the chosen `primary` language stays at the repo root following its native root layout (`src/`/`tests/` + `pyproject.toml`, `Cargo.toml`, or `package.json`), while secondary packages, crates, and apps live in virtual workspace folders.

## Layout

| Folder | Holds | Blocks |
| :-- | :-- | :-- |
| `.` | Primary package (`python`, `rust`, or `web` at root), workspace coordinators, and repo configuration | `core`, `node`, primary block |
| `packages/` | Shared libraries and workspaces: `packages/python` (when `python` is non-primary), `packages/client` | `python`, `contract` |
| `crates/` | Cargo workspace crates: `core` (when `rust` is non-primary), `cli`, `python-ext`, `wasm` | `rust`, `cli`, `python-ext`, `wasm` |
| `apps/` | Deployable apps: `apps/web` (when `web` is non-primary), `apps/api` with its migrations, `apps/desktop` | `web`, `api`, `db`, `desktop` |
| `notebooks/` | marimo notebooks over the Python package | `notebooks` |

The `rust` block sits at `.` when `rust` is primary and in `crates/core` otherwise, while the other crates wrap it. The `python` block sits at `.` when `python` is primary (both single-package `python` and `polyglot` with `primary = "python"`), and moves to `packages/python` as a virtual workspace member when another language leads; `python-ext` is a uv workspace member that imports it when built. The `wasm` crate is also the npm package. The `api` app is a uv workspace member with its own image, and the `db` block adds its tables, Alembic migrations and a Postgres compose service. The `contract` block generates a typed TypeScript client from the API's `openapi.json` into `packages/client`, which the web app uses to save analyses. The `desktop` block wraps the web build in Tauri; its crate is a Cargo workspace of its own, so only its jobs install the Linux webview libraries. The `web` app sits at `.` when `web` is primary and in `apps/web` otherwise, reading its versions from the catalog in `pnpm-workspace.yaml`. While `core` provides `oxfmt` for JSON/JSONC/JSON5 across every repo, the `node` block manages the pnpm workspace and adds `oxlint` alongside `oxfmt` for JavaScript and TypeScript. It turns on by itself when `wasm`, `web`, `contract` or `desktop` is on and is never offered.

## Choosing the primary

In `polyglot`, `primary` chooses which language leads at the repo root (`.`), controls README install channel ordering and primary metadata, and sets which language block is required (`python`, `rust`, or `web`). Pick by what the repo leads with, or start from `size = "rust"` / `size = "web"` when building a single-package repo:

| Target | Primary / Size | Where packages live | Offers |
| :-- | :-- | :-- | :-- |
| A polyglot repo leading with Python (or with API + Postgres + notebooks) | `size = "polyglot"`, `primary = "python"` | `.` (`src/`, `tests/`), `crates/*`, `apps/*` | every block |
| A polyglot repo leading with Rust (crates, wasm, optional CLI/web/desktop/Python) | `size = "polyglot"`, `primary = "rust"` | `.` (`src/`, `tests/`), `crates/*`, `apps/*`, `packages/python` | every block |
| A polyglot repo leading with the web app, alongside crates or services | `size = "polyglot"`, `primary = "web"` | `.` (`src/`, `tests/`, `e2e/`), `crates/*`, `apps/api`, `packages/python` | every block |
| A single-package Rust or web repo with no sibling packages | `size = "rust"` or `size = "web"` | `.` | `docs`, self, `oci` |

`mise run gen` (`agents:gen`) draws the package graph from each block's `uses` list in `block.toml`, and writes it into `AGENTS.md` and `DEVELOPING.md` (`docs/project/developing.md#repository-layout`).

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

`mise run hello-agentic:strip` removes the demo and leaves one test in each crate and app to grow from.

## Releases

One tag releases every package at the tag's version. `release:stamp` writes the version into `Cargo.toml` and the wasm `package.json` before the build, until gitversioned stamps them itself. The release workflow then publishes to each registry the answers name: PyPI (the root package and the binding wheels), crates.io (a dry run while `crates_dry_run` is on), npm (a dry run while `npm_dry_run` is on; OIDC `--provenance` is passed only on live publishes) and GHCR. The CLI's archives and installers come from dist and are attached to the GitHub release.

## Render matrix

The matrix's `stack` factor adds the polyglot blocks to pairwise and full coverage: `crates` (`rust`, `cli`, `python-ext`), `wasm-astro` (`rust`, `wasm` and an Astro app), `all` (every block with Next.js), `rust-first` (a Rust root with `cli`, `wasm`, `web` and `desktop`), `rust-first-py` (a Rust root with `python` and `python-ext`), `web-first` (an Astro root with `rust` and `wasm`), and `web-first-py` (a Next.js root with `python`, `api`, `db` and `contract`), alongside single-package `size = "rust"` and `size = "web"` renders. The `every` registries value publishes to every registry the row's blocks can reach. Single-block polyglot renders, such as `rust` alone or Astro without `docs`, are integration variants in `tests/integration/conftest.py`.
