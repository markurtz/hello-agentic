<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Rust-First Polyglot Example

The Rust-first polyglot showcase (rendered and tested locally; not published as a separate template repository). It places the Rust crate at the repository root (`src/lib.rs`, `Cargo.toml`) and adds workspace packages around it:

- `crates/cli/` is the `hello-agentic-polyglot-rust-cli` command-line binary (clap), with cargo-dist installers and crates.io dry-run publishing.
- `packages/python/` is the `hello-agentic-polyglot-rust` Python workspace package (`uv`), backed by `crates/python-ext/` (`hello-agentic-polyglot-rust-core` PyO3 abi3 wheel, TestPyPI).
- `crates/wasm/` is the `@markurtz/hello-agentic-polyglot-rust` WebAssembly binding in the pnpm workspace (npm dry run).
- `docs/` holds the Zensical docs site, and `Dockerfile` / Compose ship the GHCR container image.

| Answer | Value |
| :-- | :-- |
| size | polyglot |
| primary | rust |
| blocks | core, docs, rust, cli, python, python-ext, wasm, oci |
| registries | crates (dry run), pypi (TestPyPI), npm (dry run), ghcr |
| pages | on |

```bash
mise run render polyglot-rust
cd .renders/polyglot-rust
mise run setup
mise run check
```
