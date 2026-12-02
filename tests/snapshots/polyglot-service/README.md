<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project
-->

<!-- >>> hello-agentic:header -->
<h1 align="center">hello-agentic-polyglot-service</h1>

<p align="center">
  <em>Python-first service polyglot template with a root Python package, a FastAPI service with a database, marimo notebooks, a Zensical docs site and container images</em>
</p>
<!-- <<< hello-agentic:header -->

<!-- >>> hello-agentic:badges -->
<p align="center">
  <a href="https://github.com/markurtz/hello-agentic-polyglot-service/releases">
    <img src="https://img.shields.io/github/v/release/markurtz/hello-agentic-polyglot-service?label=Release" alt="GitHub Release">
  </a>
  <br/>
  <a href="https://github.com/markurtz/hello-agentic-polyglot-service/actions/workflows/main.yml">
    <img src="https://github.com/markurtz/hello-agentic-polyglot-service/actions/workflows/main.yml/badge.svg?branch=main" alt="CI">
  </a>
  <a href="https://scorecard.dev/viewer/?uri=github.com/markurtz/hello-agentic-polyglot-service">
    <img src="https://api.scorecard.dev/projects/github.com/markurtz/hello-agentic-polyglot-service/badge" alt="OpenSSF Scorecard">
  </a>
  <a href="https://github.com/markurtz/hello-agentic-polyglot-service/actions/workflows/agents-verify.yml">
    <img src="https://github.com/markurtz/hello-agentic-polyglot-service/actions/workflows/agents-verify.yml/badge.svg?branch=main" alt="Agent-ready">
  </a>
  <br/>
  <a href="https://github.com/markurtz/hello-agentic-polyglot-service/blob/main/LICENSE">
    <img src="https://img.shields.io/badge/License-Apache%202.0-blue" alt="License: Apache 2.0">
  </a>
</p>
<!-- <<< hello-agentic:badges -->

<!-- >>> hello-agentic:links -->
<p align="center">
  <a href="https://markurtz.github.io/hello-agentic-polyglot-service">Documentation</a> |
  <a href="https://markurtz.github.io/hello-agentic-polyglot-service/latest/examples/">Examples</a> |
  <a href="https://github.com/markurtz/hello-agentic-polyglot-service/blob/main/CHANGELOG.md">Changelog</a> |
  <a href="https://github.com/markurtz/hello-agentic-polyglot-service/milestones">Roadmap</a> |
  <a href="https://github.com/markurtz/hello-agentic-polyglot-service/issues">Issues</a>
</p>
<!-- <<< hello-agentic:links -->

<!-- >>> hello-agentic:status -->
> [!NOTE]
> Pre-1.0: the API may change between minor releases.
<!-- <<< hello-agentic:status -->

## Overview

<!-- Describe what this project does and who it is for in two or three sentences. -->

`hello-agentic-polyglot-service`: Python-first service polyglot template with a root Python package, a FastAPI service with a database, marimo notebooks, a Zensical docs site and container images.

<!-- >>> hello-agentic:demo -->
## Example

Count the words in a file from the command line:

```bash
uv run hello-agentic-polyglot-service stats README.md --top 5
```

Or from Python (this sample runs as a test with `mise run test-docs`):

```python
from hello_agentic_polyglot_service import analyze

stats = analyze("the cat and the hat", top=1)
assert stats.words == 5
assert stats.top_words == [("the", 2)]
```
<!-- <<< hello-agentic:demo -->

## Why Use hello-agentic-polyglot-service?

<!-- List three to six benefits a reader can check for themselves. -->

- **Agent-ready from day one:** [AGENTS.md](https://github.com/markurtz/hello-agentic-polyglot-service/blob/main/AGENTS.md) is generated from the repository's own tasks and checked in CI, so people and AI coding agents get the same, accurate instructions.
- **One command per job:** every tool is pinned and run through [mise](https://mise.jdx.dev) verbs (`mise run setup`, `check`, `security`), identically on laptops, in the dev container and in CI.
- **Secure by default:** secret, dependency, configuration and workflow scans on every change, SHA-pinned actions, and least-privilege workflows.
- **License clean:** every file carries an SPDX header or a [REUSE.toml](https://github.com/markurtz/hello-agentic-polyglot-service/blob/main/REUSE.toml) entry, checked on every change.

## Comparisons

<!-- Compare this project with the alternatives your users consider, in three columns or fewer. -->

| Feature | Typical setup | hello-agentic-polyglot-service |
| :-- | :-- | :-- |
| **Tool versions** | Whatever is installed locally | Pinned per repository, installed by `mise run setup` |
| **Local and CI** | Separate scripts that drift apart | The same mise verbs in both |
| **Agent guidance** | Hand-written, often stale | Generated from the tasks and drift-checked in CI |

<!-- Say who should pick something else, and what. -->

**When not to use it:** for a one-off script that will never be released or shared.

<!-- >>> hello-agentic:install -->
## Installation

Requires Python >=3.11.

From TestPyPI (this showcase publishes there, not to PyPI):

```bash
pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ hello-agentic-polyglot-service
```

The container images, from GitHub Container Registry:

```bash
docker run --rm ghcr.io/markurtz/hello-agentic-polyglot-service:latest --help
docker run --rm -p 8000:8000 ghcr.io/markurtz/hello-agentic-polyglot-service-api:latest
```
<!-- <<< hello-agentic:install -->

<!-- >>> hello-agentic:packages -->
## Packages

| Package | Path | Registry | Docs |
| :-- | :-- | :-- | :-- |
| [`hello-agentic-polyglot-service`](https://github.com/markurtz/hello-agentic-polyglot-service/blob/main/README.md) | `/` | [TestPyPI](https://test.pypi.org/project/hello-agentic-polyglot-service/) | [Docs](https://markurtz.github.io/hello-agentic-polyglot-service) |
| [`hello-agentic-polyglot-service-api`](https://github.com/markurtz/hello-agentic-polyglot-service/blob/main/apps/api/README.md) | `apps/api/` | [GHCR](https://github.com/markurtz/hello-agentic-polyglot-service/pkgs/container/hello-agentic-polyglot-service-api) | [Docs](https://markurtz.github.io/hello-agentic-polyglot-service) |
<!-- <<< hello-agentic:packages -->

<!-- >>> hello-agentic:docs -->
## Documentation

- [Getting started](https://markurtz.github.io/hello-agentic-polyglot-service/latest/getting-started/): install it and run it for the first time.
- [Guides](https://markurtz.github.io/hello-agentic-polyglot-service/latest/guides/): how to use each part of hello-agentic-polyglot-service.
- [Concepts](https://markurtz.github.io/hello-agentic-polyglot-service/latest/concepts/): how hello-agentic-polyglot-service works and why.
- [Reference](https://markurtz.github.io/hello-agentic-polyglot-service/latest/reference/): every module, command and option.
- [Examples](https://markurtz.github.io/hello-agentic-polyglot-service/latest/examples/): runnable examples, tested in CI.
- [llms.txt](https://markurtz.github.io/hello-agentic-polyglot-service/latest/llms.txt): the docs index for AI agents (every page also has a Markdown copy).
- [Changelog](https://github.com/markurtz/hello-agentic-polyglot-service/blob/main/CHANGELOG.md): what changed in each release.
<!-- <<< hello-agentic:docs -->

<!-- >>> hello-agentic:contributing -->
## Contributing

Contributions are welcome: [CONTRIBUTING.md](https://github.com/markurtz/hello-agentic-polyglot-service/blob/main/.github/CONTRIBUTING.md) covers the workflow and [DEVELOPING.md](https://github.com/markurtz/hello-agentic-polyglot-service/blob/main/DEVELOPING.md) the tools. Set up a checkout with [mise](https://mise.jdx.dev), which installs every pinned tool:

```bash
git clone https://github.com/markurtz/hello-agentic-polyglot-service.git
cd hello-agentic-polyglot-service
mise trust && mise run setup
```

Sign off every commit (`git commit -s`) under the [Developer Certificate of Origin](https://developercertificate.org). AI-assisted contributions follow [AI_POLICY.md](https://github.com/markurtz/hello-agentic-polyglot-service/blob/main/.github/AI_POLICY.md). Everyone follows the [Code of Conduct](https://github.com/markurtz/hello-agentic-polyglot-service/blob/main/.github/CODE_OF_CONDUCT.md).
<!-- <<< hello-agentic:contributing -->

<!-- >>> hello-agentic:support -->
## Support & Security

- Questions and help: [SUPPORT.md](https://github.com/markurtz/hello-agentic-polyglot-service/blob/main/.github/SUPPORT.md).
- Report a vulnerability privately through [GitHub](https://github.com/markurtz/hello-agentic-polyglot-service/security/advisories/new), never in a public issue; [SECURITY.md](https://github.com/markurtz/hello-agentic-polyglot-service/blob/main/.github/SECURITY.md) has the policy.
<!-- <<< hello-agentic:support -->

<!-- >>> hello-agentic:license -->
## License

Licensed under the Apache License 2.0. See the [LICENSE](https://github.com/markurtz/hello-agentic-polyglot-service/blob/main/LICENSE) and [NOTICE](https://github.com/markurtz/hello-agentic-polyglot-service/blob/main/NOTICE) files for details. Every file carries SPDX license and copyright tags, or an entry in [REUSE.toml](https://github.com/markurtz/hello-agentic-polyglot-service/blob/main/REUSE.toml), following the [REUSE specification](https://reuse.software). Each release attaches `THIRD_PARTY_LICENSES.txt`, the licenses of the runtime dependencies.
<!-- <<< hello-agentic:license -->

<!-- >>> hello-agentic:citation -->
## Citation

If you use hello-agentic-polyglot-service in your research, please cite it (GitHub's "Cite this repository" button reads the same [CITATION.cff](https://github.com/markurtz/hello-agentic-polyglot-service/blob/main/CITATION.cff)):

```bibtex
@software{hello_agentic_polyglot_service,
  author = {Kurtz, Mark},
  title = {hello-agentic-polyglot-service},
  year = {2026},
  url = {https://github.com/markurtz/hello-agentic-polyglot-service}
}
```
<!-- <<< hello-agentic:citation -->
