---
name: rust
description: Conventions for the Cargo workspace, its bindings and the MSRV. Use when you change Rust code or a Cargo.toml.
paths: ["crates/core/**", "crates/cli/**", "crates/python-ext/**", "crates/wasm/**", "Cargo.toml", "Cargo.lock", "rust-toolchain.toml", ".config/deny.toml"]
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot project
Managed by markurtz/hello-agentic (version in .copier-answers.yml) — local edits are kept by copier update but may conflict
-->

# Rust Workspace

## Layout

| Path | Holds |
| :--- | :---- |
| `crates/core/` | The core crate (hello-agentic-polyglot-core): all the logic; the other crates only wrap it |
| `crates/cli/` | The command line (hello-agentic-polyglot, binary `hello-agentic-polyglot`): clap, anyhow, tracing |
| `crates/python-ext/` | The PyO3 binding, built by maturin; its `.pyi` stubs are generated (`mise run python-ext:stubs`) |
| `crates/wasm/` | The wasm-bindgen binding, also the npm package; wasm-bindgen is pinned exactly to the CLI in `.config/mise/conf.d/wasm.toml` |
| `Cargo.toml` (root) | The workspace: shared package fields, one version per dependency, lints |

## Rules

- Add a dependency once, in `[workspace.dependencies]`, and opt in from a crate with `name.workspace = true`.
- The MSRV is `rust-version` in the root `Cargo.toml`; `mise run rust:compat` builds across `--feature-powerset` on it (paired in CI `rust-compat` with tag-baseline `rust:semver`). Do not use a newer language or std feature without raising it in a change of its own.
- clippy runs pedantic with warnings as errors, `unsafe_code` is forbidden, and `unreachable_pub`, `missing_docs`, and `rustdoc::broken_intra_doc_links` warn (`rust:docs` treats rustdoc warnings as errors). Fix the lint; `#[allow]` needs a comment saying why.
- Every public item has a doc comment; examples in doc comments run as tests.
- Stage 1 `rust-quality` runs formatting, clippy + `cargo machete --with-metadata`, and `rust:security` (`cargo-deny`).
- A behavior change in the core belongs in the core with its tests, then in each wrapper's tests.
- Versions stay `0.0.0` in the repo; `release:stamp` writes the tag's version at release time.

## Verbs

`mise run rust:format`, `rust:lint`, `rust:security`, `rust:test-unit`, `rust:test-int`, `rust:cov`, `rust:docs`, `rust:compat`, `rust:semver` (against the latest `v*` tag), `rust:build`, `rust:fuzz`, `rust:bench`.
