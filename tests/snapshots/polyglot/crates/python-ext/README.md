<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
-->

# template-polyglot-core

The compiled core of [template-polyglot](https://github.com/markurtz/template-polyglot) for Python: a PyO3 binding of the Rust core crate, shipped as one abi3 wheel per platform. `template-polyglot` uses it when it is installed and falls back to pure Python when it is not.

```bash
pip install "template-polyglot[fast]"
```

```bash
mise run python-ext:test-unit   # tests of the compiled module
mise run python-ext:stubs       # regenerate the committed .pyi stubs
mise run python-ext:build       # release wheel and sdist into dist/
```
