<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-rust project
-->

# @markurtz/hello-agentic-polyglot-rust

WebAssembly build of hello-agentic-polyglot-rust, for browsers, bundlers and Node.

[![GitHub Release](https://img.shields.io/github/v/release/markurtz/hello-agentic-polyglot-rust?label=Release)](https://github.com/markurtz/hello-agentic-polyglot-rust/releases)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue)](https://github.com/markurtz/hello-agentic-polyglot-rust/blob/main/LICENSE)

The Rust core of [hello-agentic-polyglot-rust](https://github.com/markurtz/hello-agentic-polyglot-rust#readme) compiled to WebAssembly: a wasm-bindgen binding with TypeScript types, for browsers, bundlers and Node.

## Installation

```bash
pnpm add @markurtz/hello-agentic-polyglot-rust
# or: npm install @markurtz/hello-agentic-polyglot-rust
```

<!-- >>> hello-agentic:demo -->
## Usage

In browsers and bundlers, initialize the module once before calling exports:

```ts
import init, { analyze } from "@markurtz/hello-agentic-polyglot-rust";

await init(); // fetches and compiles index_bg.wasm once
const stats = analyze("the cat and the hat", 1);
console.log(stats.words, stats.topWords); // 5 [["the", 2]]
```

In Node, the package's `"node"` export condition loads `index_bg.wasm` automatically (and `await init()` is a safe no-op if sharing code across runtimes):

```ts
import { analyze } from "@markurtz/hello-agentic-polyglot-rust";

const stats = analyze("the cat and the hat", 1);
console.log(stats.words, stats.topWords); // 5 [["the", 2]]
```
<!-- <<< hello-agentic:demo -->

## Links

- [Documentation](https://markurtz.github.io/hello-agentic-polyglot-rust)
- [Changelog](https://github.com/markurtz/hello-agentic-polyglot-rust/blob/main/CHANGELOG.md)
- [Repository](https://github.com/markurtz/hello-agentic-polyglot-rust) and [issues](https://github.com/markurtz/hello-agentic-polyglot-rust/issues)

## Development

```bash
mise run wasm:test-unit   # wasm-bindgen tests in Node
mise run wasm:test-int    # the same in headless Chrome, Node package entrypoint tests, then Vitest on the built package
mise run wasm:build       # pkg/ (wasm-pack, wasm-opt -Oz, size budget) and the npm tarball in dist/
```

## License

Licensed under the Apache License 2.0: see [LICENSE](https://github.com/markurtz/hello-agentic-polyglot-rust/blob/main/LICENSE) and [NOTICE](https://github.com/markurtz/hello-agentic-polyglot-rust/blob/main/NOTICE).
