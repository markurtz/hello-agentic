<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
-->

# template-polyglot

Command line for template-polyglot.

[![GitHub Release](https://img.shields.io/github/v/release/markurtz/template-polyglot?label=Release)](https://github.com/markurtz/template-polyglot/releases)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue)](https://github.com/markurtz/template-polyglot/blob/main/LICENSE)

The `template-polyglot` command of [template-polyglot](https://github.com/markurtz/template-polyglot#readme), a thin layer over the [template-polyglot-core](https://github.com/markurtz/template-polyglot/blob/main/crates/core/README.md) crate.

## Installation

```bash
cargo install template-polyglot
```

Or a prebuilt binary: each [GitHub release](https://github.com/markurtz/template-polyglot/releases/latest) carries archives for Linux (GNU and static musl), macOS and Windows (x64 and ARM64) with shell completions and manpages, plus installers targeting `$XDG_BIN_HOME` / `~/.local/bin` (`%USERPROFILE%\.local\bin` on Windows):

```bash
curl --proto '=https' --tlsv1.2 -LsSf https://github.com/markurtz/template-polyglot/releases/latest/download/template-polyglot-installer.sh | sh
```

```powershell
powershell -ExecutionPolicy Bypass -c "irm https://github.com/markurtz/template-polyglot/releases/latest/download/template-polyglot-installer.ps1 | iex"
```

<!-- >>> template:demo -->
## Usage

```bash
template-polyglot stats README.md --top 5
echo "the cat and the hat" | template-polyglot stats - --json
```
<!-- <<< template:demo -->

## Links

- [Documentation](https://markurtz.github.io/template-polyglot)
- [Changelog](https://github.com/markurtz/template-polyglot/blob/main/CHANGELOG.md)
- [Repository](https://github.com/markurtz/template-polyglot) and [issues](https://github.com/markurtz/template-polyglot/issues)

## Development

```bash
mise run cli:assets     # generate shell completions and manpages into target/cli-assets/
mise run cli:test-e2e   # run the release binary on a sample text
mise run cli:build      # this platform's release archive, into target/distrib/
```

## License

Licensed under the Apache License 2.0: see [LICENSE](https://github.com/markurtz/template-polyglot/blob/main/LICENSE) and [NOTICE](https://github.com/markurtz/template-polyglot/blob/main/NOTICE).
