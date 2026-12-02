<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot-rust project
-->

# template-polyglot-rust-core

Compiled core of template-polyglot-rust, used by template-polyglot-rust when installed.

[![GitHub Release](https://img.shields.io/github/v/release/markurtz/template-polyglot-rust?label=Release)](https://github.com/markurtz/template-polyglot-rust/releases)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue)](https://github.com/markurtz/template-polyglot-rust/blob/main/LICENSE)

The Rust engine of [template-polyglot-rust](https://github.com/markurtz/template-polyglot-rust#readme) for Python: a PyO3 binding of the core crate, shipped as one abi3 wheel per platform. `template-polyglot-rust` uses it when it is installed and falls back to pure Python when it is not, so most people install it through that package's `fast` extra.

## Installation

```bash
uv add "template-polyglot-rust[fast]"
# or: pip install "template-polyglot-rust[fast]"
```

<!-- >>> template:demo -->
## Usage

The same functions as `template_polyglot_rust`, running in Rust (this sample runs as a test with `mise run test-docs`):

```python
import template_polyglot_rust_core

stats = template_polyglot_rust_core.analyze("the cat and the hat")
assert stats.words == 5
assert stats.top_words[0] == ("the", 2)
```
<!-- <<< template:demo -->

## Links

- [Documentation](https://markurtz.github.io/template-polyglot-rust)
- [Changelog](https://github.com/markurtz/template-polyglot-rust/blob/main/CHANGELOG.md)
- [Repository](https://github.com/markurtz/template-polyglot-rust) and [issues](https://github.com/markurtz/template-polyglot-rust/issues)

## Development

```bash
mise run python-ext:test-unit   # tests of the compiled module
mise run python-ext:stubs       # regenerate the committed .pyi stubs
mise run python-ext:build       # release wheel and sdist into dist/
```

## License

Licensed under the Apache License 2.0: see [LICENSE](https://github.com/markurtz/template-polyglot-rust/blob/main/LICENSE) and [NOTICE](https://github.com/markurtz/template-polyglot-rust/blob/main/NOTICE).
