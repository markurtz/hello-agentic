<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-rust project
-->

# hello-agentic-polyglot-rust

Rust-first polyglot template with a root Rust crate, a CLI, a Python package and PyO3 binding, a WebAssembly package, a Zensical docs site and a container image

[![GitHub Release](https://img.shields.io/github/v/release/markurtz/hello-agentic-polyglot-rust?label=Release)](https://github.com/markurtz/hello-agentic-polyglot-rust/releases)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue)](https://github.com/markurtz/hello-agentic-polyglot-rust/blob/main/LICENSE)

Python package of [hello-agentic-polyglot-rust](https://github.com/markurtz/hello-agentic-polyglot-rust#readme).

## Installation

```bash
uv add hello-agentic-polyglot-rust
```

<!-- >>> hello-agentic:demo -->
## Usage

Count the words of a text (this sample runs under `mise run python:test-docs`):

```python
from hello_agentic_polyglot_rust import analyze

stats = analyze("the cat and the hat", 10)
assert stats.words == 5
assert stats.top_words[0] == ("the", 2)
```
<!-- <<< hello-agentic:demo -->

## Links

- [Documentation](https://markurtz.github.io/hello-agentic-polyglot-rust)
- [Changelog](https://github.com/markurtz/hello-agentic-polyglot-rust/blob/main/CHANGELOG.md)
- [Repository](https://github.com/markurtz/hello-agentic-polyglot-rust) and [issues](https://github.com/markurtz/hello-agentic-polyglot-rust/issues)

## Development

```bash
mise run python:test-unit  # unit tests
mise run python:test-int   # integration and CLI tests
mise run python:cov        # branch coverage into coverage/python.lcov
```

## License

Licensed under the Apache License 2.0: see [LICENSE](https://github.com/markurtz/hello-agentic-polyglot-rust/blob/main/LICENSE) and [NOTICE](https://github.com/markurtz/hello-agentic-polyglot-rust/blob/main/NOTICE).
