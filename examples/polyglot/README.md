<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Polyglot Example

The polyglot showcase, published as [template-polyglot](https://github.com/markurtz/template-polyglot). It renders the python showcase with Python as the primary (root) package, plus a Cargo workspace: `crates/core/` holds the demo's Rust core, checked with rustfmt, clippy, nextest, cargo-deny, cargo-machete and cargo-hack, with llvm-cov coverage. Each later block (cli, python-ext, wasm, web, api, db, contract, desktop, notebooks) joins this example as it lands.

| Answer | Value |
| :-- | :-- |
| size | polyglot |
| primary | python |
| blocks | core, docs, python, oci, rust |
| registries | pypi (TestPyPI), ghcr |
| pages | on |

```bash
mise run render polyglot
cd .renders/polyglot
mise run setup
mise run check
```
