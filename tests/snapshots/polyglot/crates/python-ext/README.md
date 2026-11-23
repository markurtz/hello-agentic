<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
-->

# template-polyglot-core

Compiled core of template-polyglot, used by template-polyglot when installed.

[![GitHub Release](https://img.shields.io/github/v/release/markurtz/template-polyglot?label=Release)](https://github.com/markurtz/template-polyglot/releases)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](https://github.com/markurtz/template-polyglot/blob/main/LICENSE)

The Rust engine of [template-polyglot](https://github.com/markurtz/template-polyglot#readme) for Python: a PyO3 binding of the core crate, shipped as one abi3 wheel per platform. `template-polyglot` uses it when it is installed and falls back to pure Python when it is not, so most people install it through that package's `fast` extra.

## Installation

```bash
uv add "template-polyglot[fast]"
# or: pip install "template-polyglot[fast]"
```

<!-- >>> template:demo -->
## Usage

The same functions as `template_polyglot`, running in Rust (this sample runs as a test with `mise run test-docs`):

```python
import template_polyglot_core

stats = template_polyglot_core.analyze("the cat and the hat")
assert stats.words == 5
assert stats.top_words[0] == ("the", 2)
```
<!-- <<< template:demo -->

## Links

- [Documentation](https://markurtz.github.io/template-polyglot)
- [Changelog](https://github.com/markurtz/template-polyglot/blob/main/CHANGELOG.md)
- [Repository](https://github.com/markurtz/template-polyglot) and [issues](https://github.com/markurtz/template-polyglot/issues)

## Development

```bash
mise run python-ext:test-unit   # tests of the compiled module
mise run python-ext:stubs       # regenerate the committed .pyi stubs
mise run python-ext:build       # release wheel and sdist into dist/
```

## License

Licensed under the Apache License 2.0: see [LICENSE](https://github.com/markurtz/template-polyglot/blob/main/LICENSE) and [NOTICE](https://github.com/markurtz/template-polyglot/blob/main/NOTICE).
