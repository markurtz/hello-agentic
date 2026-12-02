<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot-rust project
-->

<!-- >>> template:header -->
<h1 align="center">template-polyglot-rust</h1>

<p align="center">
  <em>Rust-first polyglot template with a root Rust crate, a CLI, a Python package and PyO3 binding, a WebAssembly package, a Zensical docs site and a container image</em>
</p>
<!-- <<< template:header -->

<!-- >>> template:badges -->
<p align="center">
  <a href="https://github.com/markurtz/template-polyglot-rust/releases">
    <img src="https://img.shields.io/github/v/release/markurtz/template-polyglot-rust?label=Release" alt="GitHub Release">
  </a>
  <br/>
  <a href="https://github.com/markurtz/template-polyglot-rust/actions/workflows/main.yml">
    <img src="https://github.com/markurtz/template-polyglot-rust/actions/workflows/main.yml/badge.svg?branch=main" alt="CI">
  </a>
  <a href="https://scorecard.dev/viewer/?uri=github.com/markurtz/template-polyglot-rust">
    <img src="https://api.scorecard.dev/projects/github.com/markurtz/template-polyglot-rust/badge" alt="OpenSSF Scorecard">
  </a>
  <a href="https://github.com/markurtz/template-polyglot-rust/actions/workflows/agents-verify.yml">
    <img src="https://github.com/markurtz/template-polyglot-rust/actions/workflows/agents-verify.yml/badge.svg?branch=main" alt="Agent-ready">
  </a>
  <br/>
  <a href="https://github.com/markurtz/template-polyglot-rust/blob/main/LICENSE">
    <img src="https://img.shields.io/badge/License-Apache%202.0-blue" alt="License: Apache 2.0">
  </a>
</p>
<!-- <<< template:badges -->

<!-- >>> template:links -->
<p align="center">
  <a href="https://markurtz.github.io/template-polyglot-rust">Documentation</a> |
  <a href="https://markurtz.github.io/template-polyglot-rust/latest/examples/">Examples</a> |
  <a href="https://github.com/markurtz/template-polyglot-rust/blob/main/CHANGELOG.md">Changelog</a> |
  <a href="https://github.com/markurtz/template-polyglot-rust/milestones">Roadmap</a> |
  <a href="https://github.com/markurtz/template-polyglot-rust/issues">Issues</a>
</p>
<!-- <<< template:links -->

<!-- >>> template:status -->
> [!NOTE]
> Pre-1.0: the API may change between minor releases.
<!-- <<< template:status -->

## Overview

<!-- Describe what this project does and who it is for in two or three sentences. -->

`template-polyglot-rust`: Rust-first polyglot template with a root Rust crate, a CLI, a Python package and PyO3 binding, a WebAssembly package, a Zensical docs site and a container image.

<!-- >>> template:demo -->
## Example

Count the words in a text from Rust (this sample runs as a doctest with `mise run rust:test-unit`):

```rust
let stats = template_polyglot_rust::analyze("the cat and the hat", 10);
assert_eq!(stats.words, 5);
assert_eq!(stats.top_words[0], ("the".to_string(), 2));
```

Or run the command line from the workspace:

```bash
cargo run -p template-polyglot-rust-cli -- stats README.md --top 5
```
<!-- <<< template:demo -->

## Why Use template-polyglot-rust?

<!-- List three to six benefits a reader can check for themselves. -->

- **Agent-ready from day one:** [AGENTS.md](https://github.com/markurtz/template-polyglot-rust/blob/main/AGENTS.md) is generated from the repository's own tasks and checked in CI, so people and AI coding agents get the same, accurate instructions.
- **One command per job:** every tool is pinned and run through [mise](https://mise.jdx.dev) verbs (`mise run setup`, `check`, `security`), identically on laptops, in the dev container and in CI.
- **Secure by default:** secret, dependency, configuration and workflow scans on every change, SHA-pinned actions, and least-privilege workflows.
- **License clean:** every file carries an SPDX header or a [REUSE.toml](https://github.com/markurtz/template-polyglot-rust/blob/main/REUSE.toml) entry, checked on every change.

## Comparisons

<!-- Compare this project with the alternatives your users consider, in three columns or fewer. -->

| Feature | Typical setup | template-polyglot-rust |
| :-- | :-- | :-- |
| **Tool versions** | Whatever is installed locally | Pinned per repository, installed by `mise run setup` |
| **Local and CI** | Separate scripts that drift apart | The same mise verbs in both |
| **Agent guidance** | Hand-written, often stale | Generated from the tasks and drift-checked in CI |

<!-- Say who should pick something else, and what. -->

**When not to use it:** for a one-off script that will never be released or shared.

<!-- >>> template:install -->
## Installation

Requires Python >=3.11.

From TestPyPI (this showcase publishes there, not to PyPI):

```bash
pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ template-polyglot-rust
```

The container image, from GitHub Container Registry:

```bash
docker run --rm ghcr.io/markurtz/template-polyglot-rust:latest --help
```
<!-- <<< template:install -->

<!-- >>> template:packages -->
## Packages

| Package | Path | Registry | Docs |
| :-- | :-- | :-- | :-- |
| [`template-polyglot-rust`](https://github.com/markurtz/template-polyglot-rust/blob/main/README.md) | `/` | not published | [Docs](https://markurtz.github.io/template-polyglot-rust) |
| [`template-polyglot-rust-cli`](https://github.com/markurtz/template-polyglot-rust/blob/main/crates/cli/README.md) | `crates/cli/` | not published | [Docs](https://markurtz.github.io/template-polyglot-rust) |
| [`template-polyglot-rust-core`](https://github.com/markurtz/template-polyglot-rust/blob/main/crates/python-ext/README.md) | `crates/python-ext/` | [TestPyPI](https://test.pypi.org/project/template-polyglot-rust-core/) | [Docs](https://markurtz.github.io/template-polyglot-rust) |
| [`@markurtz/template-polyglot-rust`](https://github.com/markurtz/template-polyglot-rust/blob/main/crates/wasm/README.md) | `crates/wasm/` | not published | [Docs](https://markurtz.github.io/template-polyglot-rust) |
| [`template-polyglot-rust`](https://github.com/markurtz/template-polyglot-rust/blob/main/packages/python/README.md) | `packages/python/` | [TestPyPI](https://test.pypi.org/project/template-polyglot-rust/) | [Docs](https://markurtz.github.io/template-polyglot-rust) |
<!-- <<< template:packages -->

<!-- >>> template:docs -->
## Documentation

- [Getting started](https://markurtz.github.io/template-polyglot-rust/latest/getting-started/): install it and run it for the first time.
- [Guides](https://markurtz.github.io/template-polyglot-rust/latest/guides/): how to use each part of template-polyglot-rust.
- [Concepts](https://markurtz.github.io/template-polyglot-rust/latest/concepts/): how template-polyglot-rust works and why.
- [Reference](https://markurtz.github.io/template-polyglot-rust/latest/reference/): every module, command and option.
- [Examples](https://markurtz.github.io/template-polyglot-rust/latest/examples/): runnable examples, tested in CI.
- [llms.txt](https://markurtz.github.io/template-polyglot-rust/latest/llms.txt): the docs index for AI agents (every page also has a Markdown copy).
- [Changelog](https://github.com/markurtz/template-polyglot-rust/blob/main/CHANGELOG.md): what changed in each release.
<!-- <<< template:docs -->

<!-- >>> template:contributing -->
## Contributing

Contributions are welcome: [CONTRIBUTING.md](https://github.com/markurtz/template-polyglot-rust/blob/main/.github/CONTRIBUTING.md) covers the workflow and [DEVELOPING.md](https://github.com/markurtz/template-polyglot-rust/blob/main/DEVELOPING.md) the tools. Set up a checkout with [mise](https://mise.jdx.dev), which installs every pinned tool:

```bash
git clone https://github.com/markurtz/template-polyglot-rust.git
cd template-polyglot-rust
mise trust && mise run setup
```

Sign off every commit (`git commit -s`) under the [Developer Certificate of Origin](https://developercertificate.org). AI-assisted contributions follow [AI_POLICY.md](https://github.com/markurtz/template-polyglot-rust/blob/main/.github/AI_POLICY.md). Everyone follows the [Code of Conduct](https://github.com/markurtz/template-polyglot-rust/blob/main/.github/CODE_OF_CONDUCT.md).
<!-- <<< template:contributing -->

<!-- >>> template:support -->
## Support & Security

- Questions and help: [SUPPORT.md](https://github.com/markurtz/template-polyglot-rust/blob/main/.github/SUPPORT.md).
- Report a vulnerability privately through [GitHub](https://github.com/markurtz/template-polyglot-rust/security/advisories/new), never in a public issue; [SECURITY.md](https://github.com/markurtz/template-polyglot-rust/blob/main/.github/SECURITY.md) has the policy.
<!-- <<< template:support -->

<!-- >>> template:license -->
## License

Licensed under the Apache License 2.0. See the [LICENSE](https://github.com/markurtz/template-polyglot-rust/blob/main/LICENSE) and [NOTICE](https://github.com/markurtz/template-polyglot-rust/blob/main/NOTICE) files for details. Every file carries SPDX license and copyright tags, or an entry in [REUSE.toml](https://github.com/markurtz/template-polyglot-rust/blob/main/REUSE.toml), following the [REUSE specification](https://reuse.software). Each release attaches `THIRD_PARTY_LICENSES.txt`, the licenses of the runtime dependencies.
<!-- <<< template:license -->

<!-- >>> template:citation -->
## Citation

If you use template-polyglot-rust in your research, please cite it (GitHub's "Cite this repository" button reads the same [CITATION.cff](https://github.com/markurtz/template-polyglot-rust/blob/main/CITATION.cff)):

```bibtex
@software{template_polyglot_rust,
  author = {Kurtz, Mark},
  title = {template-polyglot-rust},
  year = {2026},
  url = {https://github.com/markurtz/template-polyglot-rust}
}
```
<!-- <<< template:citation -->
