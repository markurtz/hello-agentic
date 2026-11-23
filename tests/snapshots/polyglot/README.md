<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
-->

<!-- >>> template:header -->
<h1 align="center">template-polyglot</h1>

<p align="center">
  <em>Polyglot template with a Python root package, Rust crates, WebAssembly, a web app, an API, notebooks, a desktop app and a Zensical docs site</em>
</p>
<!-- <<< template:header -->

<!-- >>> template:badges -->
<p align="center">
  <a href="https://github.com/markurtz/template-polyglot/releases">
    <img src="https://img.shields.io/github/v/release/markurtz/template-polyglot?label=Release" alt="GitHub Release">
  </a>
  <br/>
  <a href="https://github.com/markurtz/template-polyglot/actions/workflows/main.yml">
    <img src="https://github.com/markurtz/template-polyglot/actions/workflows/main.yml/badge.svg" alt="CI">
  </a>
  <a href="https://scorecard.dev/viewer/?uri=github.com/markurtz/template-polyglot">
    <img src="https://api.scorecard.dev/projects/github.com/markurtz/template-polyglot/badge" alt="OpenSSF Scorecard">
  </a>
  <a href="https://github.com/markurtz/template-polyglot/actions/workflows/agents-verify.yml">
    <img src="https://github.com/markurtz/template-polyglot/actions/workflows/agents-verify.yml/badge.svg" alt="Agent-ready">
  </a>
  <br/>
  <a href="https://github.com/markurtz/template-polyglot/blob/main/LICENSE">
    <img src="https://img.shields.io/badge/License-Apache%202.0-blue.svg" alt="License: Apache 2.0">
  </a>
  <a href="https://api.reuse.software/info/github.com/markurtz/template-polyglot">
    <img src="https://api.reuse.software/badge/github.com/markurtz/template-polyglot" alt="REUSE compliant">
  </a>
</p>
<!-- <<< template:badges -->

<!-- >>> template:links -->
<p align="center">
  <a href="https://markurtz.github.io/template-polyglot">Documentation</a> |
  <a href="https://markurtz.github.io/template-polyglot/examples/">Examples</a> |
  <a href="https://github.com/markurtz/template-polyglot/blob/main/CHANGELOG.md">Changelog</a> |
  <a href="https://github.com/markurtz/template-polyglot/milestones">Roadmap</a> |
  <a href="https://github.com/markurtz/template-polyglot/issues">Issues</a>
</p>
<!-- <<< template:links -->

<!-- >>> template:status -->
> [!NOTE]
> Pre-1.0: the API may change between minor releases.
<!-- <<< template:status -->

## Overview

<!-- Describe what this project does and who it is for in two or three sentences. -->

`template-polyglot`: Polyglot template with a Python root package, Rust crates, WebAssembly, a web app, an API, notebooks, a desktop app and a Zensical docs site.

<!-- >>> template:demo -->
## Example

Count the words in a file from the command line:

```bash
uv run template-polyglot stats README.md --top 5
```

Or from Python (this sample runs as a test with `mise run test-docs`):

```python
from template_polyglot import analyze

stats = analyze("the cat and the hat", top=1)
assert stats.words == 5
assert stats.top_words == [("the", 2)]
```
<!-- <<< template:demo -->

## Why Use template-polyglot?

<!-- List three to six benefits a reader can check for themselves. -->

- **Agent-ready from day one:** [AGENTS.md](https://github.com/markurtz/template-polyglot/blob/main/AGENTS.md) is generated from the repository's own tasks and checked in CI, so people and AI coding agents get the same, accurate instructions.
- **One command per job:** every tool is pinned and run through [mise](https://mise.jdx.dev) verbs (`mise run setup`, `check`, `security`), identically on laptops, in the dev container and in CI.
- **Secure by default:** secret, dependency, configuration and workflow scans on every change, SHA-pinned actions, and least-privilege workflows.
- **License clean:** every file carries an SPDX header or a [REUSE.toml](https://github.com/markurtz/template-polyglot/blob/main/REUSE.toml) entry, checked on every change.

## Comparisons

<!-- Compare this project with the alternatives your users consider, in three columns or fewer. -->

| Feature | Typical setup | template-polyglot |
| :-- | :-- | :-- |
| **Tool versions** | Whatever is installed locally | Pinned per repository, installed by `mise run setup` |
| **Local and CI** | Separate scripts that drift apart | The same mise verbs in both |
| **Agent guidance** | Hand-written, often stale | Generated from the tasks and drift-checked in CI |

<!-- Say who should pick something else, and what. -->

**When not to use it:** for a one-off script that will never be released or shared.

<!-- >>> template:install -->
## Installation

Requires Python >=3.11 and Linux, macOS or Windows for the desktop app.

From TestPyPI (this showcase publishes there, not to PyPI):

```bash
pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ template-polyglot
```

The container image, from GitHub Container Registry:

```bash
docker run --rm ghcr.io/markurtz/template-polyglot:latest --help
```

The desktop app: download the installer for your platform from the [latest release](https://github.com/markurtz/template-polyglot/releases/latest).
<!-- <<< template:install -->

<!-- >>> template:packages -->
## Packages

| Package | Path | Registry | Docs |
| :-- | :-- | :-- | :-- |
| [`template-polyglot`](https://github.com/markurtz/template-polyglot/blob/main/README.md) | `/` | [TestPyPI](https://test.pypi.org/project/template-polyglot/) | [Docs](https://markurtz.github.io/template-polyglot) |
| [`template-polyglot`](https://github.com/markurtz/template-polyglot/blob/main/crates/cli/README.md) | `crates/cli/` | not published | [Docs](https://markurtz.github.io/template-polyglot) |
| [`template-polyglot-core`](https://github.com/markurtz/template-polyglot/blob/main/crates/core/README.md) | `crates/core/` | not published | [Docs](https://markurtz.github.io/template-polyglot) |
| [`template-polyglot-core`](https://github.com/markurtz/template-polyglot/blob/main/crates/python-ext/README.md) | `crates/python-ext/` | [TestPyPI](https://test.pypi.org/project/template-polyglot-core/) | [Docs](https://markurtz.github.io/template-polyglot) |
| [`@markurtz/template-polyglot`](https://github.com/markurtz/template-polyglot/blob/main/crates/wasm/README.md) | `crates/wasm/` | not published | [Docs](https://markurtz.github.io/template-polyglot) |
| [`template-polyglot-api`](https://github.com/markurtz/template-polyglot/blob/main/apps/api/README.md) | `apps/api/` | app, not published | [Docs](https://markurtz.github.io/template-polyglot) |
| [`template-polyglot-desktop`](https://github.com/markurtz/template-polyglot/blob/main/apps/desktop/README.md) | `apps/desktop/` | app, not published | [Docs](https://markurtz.github.io/template-polyglot) |
| [`template-polyglot-web`](https://github.com/markurtz/template-polyglot/blob/main/apps/web/README.md) | `apps/web/` | app, not published | [Docs](https://markurtz.github.io/template-polyglot) |
| [`@markurtz/template-polyglot-client`](https://github.com/markurtz/template-polyglot/blob/main/packages/client/README.md) | `packages/client/` | not published | [Docs](https://markurtz.github.io/template-polyglot) |
<!-- <<< template:packages -->

<!-- >>> template:docs -->
## Documentation

- [Getting started](https://markurtz.github.io/template-polyglot/getting-started/): install it and run it for the first time.
- [Guides](https://markurtz.github.io/template-polyglot/guides/): how to use each part of template-polyglot.
- [Reference](https://markurtz.github.io/template-polyglot/reference/): every module, command and option.
- [Use with AI](https://markurtz.github.io/template-polyglot/use-with-ai/): llms.txt and a Markdown copy of every page, for coding agents.
- [Examples](https://markurtz.github.io/template-polyglot/examples/): runnable examples, tested in CI.
- [llms.txt](https://github.com/markurtz/template-polyglot/blob/main/llms.txt): the docs index for language models, with the whole site in [llms-full.txt](https://github.com/markurtz/template-polyglot/blob/main/llms-full.txt).
- [Changelog](https://github.com/markurtz/template-polyglot/blob/main/CHANGELOG.md): what changed in each release.
<!-- <<< template:docs -->

<!-- >>> template:contributing -->
## Contributing

Contributions are welcome: [CONTRIBUTING.md](https://github.com/markurtz/template-polyglot/blob/main/CONTRIBUTING.md) covers the workflow and [DEVELOPING.md](https://github.com/markurtz/template-polyglot/blob/main/DEVELOPING.md) the tools. Set up a checkout with [mise](https://mise.jdx.dev), which installs every pinned tool:

```bash
git clone https://github.com/markurtz/template-polyglot.git
cd template-polyglot
mise trust && mise run setup
```

Sign off every commit (`git commit -s`) under the [Developer Certificate of Origin](https://developercertificate.org). AI-assisted contributions follow [AI_POLICY.md](https://github.com/markurtz/template-polyglot/blob/main/AI_POLICY.md). Everyone follows the [Code of Conduct](https://github.com/markurtz/template-polyglot/blob/main/CODE_OF_CONDUCT.md).
<!-- <<< template:contributing -->

<!-- >>> template:support -->
## Support & Security

- Questions and help: [SUPPORT.md](https://github.com/markurtz/template-polyglot/blob/main/SUPPORT.md).
- Report a vulnerability privately through [GitHub](https://github.com/markurtz/template-polyglot/security/advisories/new), never in a public issue; [SECURITY.md](https://github.com/markurtz/template-polyglot/blob/main/SECURITY.md) has the policy.
<!-- <<< template:support -->

<!-- >>> template:license -->
## License

Licensed under the Apache License 2.0. See the [LICENSE](https://github.com/markurtz/template-polyglot/blob/main/LICENSE) and [NOTICE](https://github.com/markurtz/template-polyglot/blob/main/NOTICE) files for details. Every file carries SPDX license and copyright tags, or an entry in [REUSE.toml](https://github.com/markurtz/template-polyglot/blob/main/REUSE.toml), following the [REUSE specification](https://reuse.software). Each release attaches `THIRD_PARTY_LICENSES.txt`, the licenses of the runtime dependencies.
<!-- <<< template:license -->

<!-- >>> template:citation -->
## Citation

If you use template-polyglot in your research, please cite it (GitHub's "Cite this repository" button reads the same [CITATION.cff](https://github.com/markurtz/template-polyglot/blob/main/CITATION.cff)):

```bibtex
@software{template_polyglot,
  author = {Kurtz, Mark},
  title = {template-polyglot},
  year = {2026},
  url = {https://github.com/markurtz/template-polyglot}
}
```
<!-- <<< template:citation -->
