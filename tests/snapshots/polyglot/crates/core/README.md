<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot project
-->

# hello-agentic-polyglot-core

Core library of hello-agentic-polyglot.

[![GitHub Release](https://img.shields.io/github/v/release/markurtz/hello-agentic-polyglot?label=Release)](https://github.com/markurtz/hello-agentic-polyglot/releases)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue)](https://github.com/markurtz/hello-agentic-polyglot/blob/main/LICENSE)

The Rust core of [hello-agentic-polyglot](https://github.com/markurtz/hello-agentic-polyglot#readme): the command line, the Python binding and the WebAssembly package wrap it, so every surface gives the same results.

## Installation

```bash
cargo add hello-agentic-polyglot-core
```

<!-- >>> hello-agentic:demo -->
## Usage

Count the words of a text and rank the most common ones (this sample runs as a doctest with `mise run rust:test-unit`):

```rust
let stats = hello_agentic_polyglot_core::analyze("the cat and the hat", 10);
assert_eq!(stats.words, 5);
assert_eq!(stats.top_words[0], ("the".to_string(), 2));
```
<!-- <<< hello-agentic:demo -->

## Links

- [Documentation](https://markurtz.github.io/hello-agentic-polyglot)
- [Changelog](https://github.com/markurtz/hello-agentic-polyglot/blob/main/CHANGELOG.md)
- [Repository](https://github.com/markurtz/hello-agentic-polyglot) and [issues](https://github.com/markurtz/hello-agentic-polyglot/issues)

## Development

```bash
mise run rust:test-unit   # unit tests and doctests, this README's samples included
mise run rust:test-int    # tests/ in this crate
mise run rust:cov         # line coverage into coverage/rust.lcov
```

## License

Licensed under the Apache License 2.0: see [LICENSE](https://github.com/markurtz/hello-agentic-polyglot/blob/main/LICENSE) and [NOTICE](https://github.com/markurtz/hello-agentic-polyglot/blob/main/NOTICE).
