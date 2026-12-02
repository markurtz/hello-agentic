<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot-web project
-->

# template-polyglot-web-core

Core library of template-polyglot-web.

[![GitHub Release](https://img.shields.io/github/v/release/markurtz/template-polyglot-web?label=Release)](https://github.com/markurtz/template-polyglot-web/releases)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue)](https://github.com/markurtz/template-polyglot-web/blob/main/LICENSE)

The Rust core of [template-polyglot-web](https://github.com/markurtz/template-polyglot-web#readme).

## Installation

```bash
cargo add template-polyglot-web-core
```

<!-- >>> template:demo -->
## Usage

Count the words of a text and rank the most common ones (this sample runs as a doctest with `mise run rust:test-unit`):

```rust
let stats = template_polyglot_web_core::analyze("the cat and the hat", 10);
assert_eq!(stats.words, 5);
assert_eq!(stats.top_words[0], ("the".to_string(), 2));
```
<!-- <<< template:demo -->

## Links

- [Documentation](https://markurtz.github.io/template-polyglot-web)
- [Changelog](https://github.com/markurtz/template-polyglot-web/blob/main/CHANGELOG.md)
- [Repository](https://github.com/markurtz/template-polyglot-web) and [issues](https://github.com/markurtz/template-polyglot-web/issues)

## Development

```bash
mise run rust:test-unit   # unit tests and doctests, this README's samples included
mise run rust:test-int    # tests/ in this crate
mise run rust:cov         # line coverage into coverage/rust.lcov
```

## License

Licensed under the Apache License 2.0: see [LICENSE](https://github.com/markurtz/template-polyglot-web/blob/main/LICENSE) and [NOTICE](https://github.com/markurtz/template-polyglot-web/blob/main/NOTICE).
