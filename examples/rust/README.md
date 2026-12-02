<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Rust Example

The single-package Rust showcase (rendered and tested locally; not published as a separate template repository). It renders the general size with a root Rust crate (`src/lib.rs`, `Cargo.toml`) checked with rustfmt, clippy, nextest, criterion benchmarks, `cargo-fuzz` targets, cargo-deny, cargo-machete, cargo-hack, cargo-semver-checks and llvm-cov coverage, plus a Zensical docs site and a hardened `Dockerfile`, Compose setup and GHCR image.

| Answer | Value |
| :-- | :-- |
| size | rust |
| blocks | core, docs, rust, oci |
| benchmarks | on |
| fuzzing | on |
| registries | crates (dry run), ghcr |
| pages | on |

```bash
mise run render rust
cd .renders/rust
mise run setup
mise run check
```
