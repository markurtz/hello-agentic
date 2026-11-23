<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
-->

# @markurtz/template-polyglot

WebAssembly build of template-polyglot, for browsers and bundlers.

[![GitHub Release](https://img.shields.io/github/v/release/markurtz/template-polyglot?label=Release)](https://github.com/markurtz/template-polyglot/releases)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](https://github.com/markurtz/template-polyglot/blob/main/LICENSE)

The Rust core of [template-polyglot](https://github.com/markurtz/template-polyglot#readme) compiled to WebAssembly: a wasm-bindgen binding with TypeScript types, for browsers, bundlers and Node.

## Installation

```bash
pnpm add @markurtz/template-polyglot
# or: npm install @markurtz/template-polyglot
```

<!-- >>> template:demo -->
## Usage

```ts
import init, { analyze } from "@markurtz/template-polyglot";

await init(); // fetches and compiles index_bg.wasm once
const stats = analyze("the cat and the hat", 1);
console.log(stats.words, stats.topWords); // 5 [["the", 2]]
```

In Node, which cannot fetch a file URL, pass the module's bytes to `init`:

```ts
import { readFile } from "node:fs/promises";
import init, { analyze } from "@markurtz/template-polyglot";

await init({ module_or_path: await readFile(new URL(import.meta.resolve("@markurtz/template-polyglot/index_bg.wasm"))) });
```
<!-- <<< template:demo -->

## Links

- [Documentation](https://markurtz.github.io/template-polyglot)
- [Changelog](https://github.com/markurtz/template-polyglot/blob/main/CHANGELOG.md)
- [Repository](https://github.com/markurtz/template-polyglot) and [issues](https://github.com/markurtz/template-polyglot/issues)

## Development

```bash
mise run wasm:test-unit   # wasm-bindgen tests in Node
mise run wasm:test-int    # the same in headless Chrome, then Vitest on the built package
mise run wasm:build       # pkg/ (wasm-pack, wasm-opt -Oz, size budget) and the npm tarball in dist/
```

## License

Licensed under the Apache License 2.0: see [LICENSE](https://github.com/markurtz/template-polyglot/blob/main/LICENSE) and [NOTICE](https://github.com/markurtz/template-polyglot/blob/main/NOTICE).
