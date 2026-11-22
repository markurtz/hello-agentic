<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
-->

# template-polyglot-core

The core library of [template-polyglot](../../README.md). Every other surface wraps it: the command line, the Python binding and the WebAssembly package.

```bash
mise run rust:test-unit   # unit tests and doctests
mise run rust:test-int    # tests/ in this crate
mise run rust:cov         # line coverage into coverage/rust.lcov
```
