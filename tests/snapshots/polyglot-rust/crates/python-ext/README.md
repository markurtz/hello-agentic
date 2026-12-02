<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-rust project
-->

# hello-agentic-polyglot-rust-core

Compiled core of hello-agentic-polyglot-rust, used by hello-agentic-polyglot-rust when installed.

[![GitHub Release](https://img.shields.io/github/v/release/markurtz/hello-agentic-polyglot-rust?label=Release)](https://github.com/markurtz/hello-agentic-polyglot-rust/releases)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue)](https://github.com/markurtz/hello-agentic-polyglot-rust/blob/main/LICENSE)

The Rust engine of [hello-agentic-polyglot-rust](https://github.com/markurtz/hello-agentic-polyglot-rust#readme) for Python: a PyO3 binding of the core crate, shipped as one abi3 wheel per platform. `hello-agentic-polyglot-rust` uses it when it is installed and falls back to pure Python when it is not, so most people install it through that package's `fast` extra.

## Installation

```bash
uv add "hello-agentic-polyglot-rust[fast]"
# or: pip install "hello-agentic-polyglot-rust[fast]"
```

<!-- >>> hello-agentic:demo -->
## Usage

The same functions as `hello_agentic_polyglot_rust`, running in Rust (this sample runs as a test with `mise run test-docs`):

```python
import hello_agentic_polyglot_rust_core

stats = hello_agentic_polyglot_rust_core.analyze("the cat and the hat")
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
mise run python-ext:test-unit   # tests of the compiled module
mise run python-ext:stubs       # regenerate the committed .pyi stubs
mise run python-ext:build       # release wheel and sdist into dist/
```

## License

Licensed under the Apache License 2.0: see [LICENSE](https://github.com/markurtz/hello-agentic-polyglot-rust/blob/main/LICENSE) and [NOTICE](https://github.com/markurtz/hello-agentic-polyglot-rust/blob/main/NOTICE).
