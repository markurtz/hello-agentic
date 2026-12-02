<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot project
-->

# hello-agentic-polyglot

Command line for hello-agentic-polyglot.

[![GitHub Release](https://img.shields.io/github/v/release/markurtz/hello-agentic-polyglot?label=Release)](https://github.com/markurtz/hello-agentic-polyglot/releases)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue)](https://github.com/markurtz/hello-agentic-polyglot/blob/main/LICENSE)

The `hello-agentic-polyglot` command of [hello-agentic-polyglot](https://github.com/markurtz/hello-agentic-polyglot#readme), a thin layer over the [hello-agentic-polyglot-core](https://github.com/markurtz/hello-agentic-polyglot/blob/main/crates/core/README.md) crate.

## Installation

```bash
cargo install hello-agentic-polyglot
```

Or a prebuilt binary: each [GitHub release](https://github.com/markurtz/hello-agentic-polyglot/releases/latest) carries archives for Linux (GNU and static musl), macOS and Windows (x64 and ARM64) with shell completions and manpages, plus installers targeting `$XDG_BIN_HOME` / `~/.local/bin` (`%USERPROFILE%\.local\bin` on Windows):

```bash
curl --proto '=https' --tlsv1.2 -LsSf https://github.com/markurtz/hello-agentic-polyglot/releases/latest/download/hello-agentic-polyglot-installer.sh | sh
```

```powershell
powershell -ExecutionPolicy Bypass -c "irm https://github.com/markurtz/hello-agentic-polyglot/releases/latest/download/hello-agentic-polyglot-installer.ps1 | iex"
```

<!-- >>> hello-agentic:demo -->
## Usage

```bash
hello-agentic-polyglot stats README.md --top 5
echo "the cat and the hat" | hello-agentic-polyglot stats - --json
```
<!-- <<< hello-agentic:demo -->

## Links

- [Documentation](https://markurtz.github.io/hello-agentic-polyglot)
- [Changelog](https://github.com/markurtz/hello-agentic-polyglot/blob/main/CHANGELOG.md)
- [Repository](https://github.com/markurtz/hello-agentic-polyglot) and [issues](https://github.com/markurtz/hello-agentic-polyglot/issues)

## Development

```bash
mise run cli:assets     # generate shell completions and manpages into target/cli-assets/
mise run cli:test-e2e   # run the release binary on a sample text
mise run cli:build      # this platform's release archive, into target/distrib/
```

## License

Licensed under the Apache License 2.0: see [LICENSE](https://github.com/markurtz/hello-agentic-polyglot/blob/main/LICENSE) and [NOTICE](https://github.com/markurtz/hello-agentic-polyglot/blob/main/NOTICE).
