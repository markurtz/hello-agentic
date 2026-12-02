<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-web project
-->

# hello-agentic-polyglot-web

Web-first polyglot template with a root Next.js app, a FastAPI service with a database and typed client, a Python package, a Rust core, a Tauri desktop app, a Zensical docs site and container images

[![GitHub Release](https://img.shields.io/github/v/release/markurtz/hello-agentic-polyglot-web?label=Release)](https://github.com/markurtz/hello-agentic-polyglot-web/releases)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue)](https://github.com/markurtz/hello-agentic-polyglot-web/blob/main/LICENSE)

Python package of [hello-agentic-polyglot-web](https://github.com/markurtz/hello-agentic-polyglot-web#readme).

## Installation

```bash
uv add hello-agentic-polyglot-web
```

<!-- >>> hello-agentic:demo -->
## Usage

Count the words of a text (this sample runs under `mise run python:test-docs`):

```python
from hello_agentic_polyglot_web import analyze

stats = analyze("the cat and the hat", 10)
assert stats.words == 5
assert stats.top_words[0] == ("the", 2)
```
<!-- <<< hello-agentic:demo -->

## Links

- [Documentation](https://markurtz.github.io/hello-agentic-polyglot-web)
- [Changelog](https://github.com/markurtz/hello-agentic-polyglot-web/blob/main/CHANGELOG.md)
- [Repository](https://github.com/markurtz/hello-agentic-polyglot-web) and [issues](https://github.com/markurtz/hello-agentic-polyglot-web/issues)

## Development

```bash
mise run python:test-unit  # unit tests
mise run python:test-int   # integration and CLI tests
mise run python:cov        # branch coverage into coverage/python.lcov
```

## License

Licensed under the Apache License 2.0: see [LICENSE](https://github.com/markurtz/hello-agentic-polyglot-web/blob/main/LICENSE) and [NOTICE](https://github.com/markurtz/hello-agentic-polyglot-web/blob/main/NOTICE).
