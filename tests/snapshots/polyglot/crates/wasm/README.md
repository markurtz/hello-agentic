<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
-->

# @markurtz/template-polyglot

The core of [template-polyglot](https://github.com/markurtz/template-polyglot) compiled to WebAssembly, for browsers and bundlers: a wasm-bindgen binding of the Rust core crate, with TypeScript types.

```bash
npm install @markurtz/template-polyglot
```

```ts
import init, { version } from "@markurtz/template-polyglot";

await init(); // fetches and compiles index_bg.wasm once
console.log(version());
```

```bash
mise run wasm:test-unit   # wasm-bindgen tests in Node
mise run wasm:test-int    # the same in headless Chrome, then Vitest on the built package
mise run wasm:build       # pkg/ (wasm-pack, wasm-opt -Oz, size budget) and the npm tarball in dist/
```
