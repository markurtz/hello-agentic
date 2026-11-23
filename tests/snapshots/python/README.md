<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-python project
-->

<!-- >>> template:header -->
<h1 align="center">template-python</h1>

<p align="center">
  <em>Python package template with uv, ruff, ty, pytest and a Zensical docs site</em>
</p>
<!-- <<< template:header -->

<!-- >>> template:badges -->
<p align="center">
  <a href="https://github.com/markurtz/template-python/releases">
    <img src="https://img.shields.io/github/v/release/markurtz/template-python?label=Release" alt="GitHub Release">
  </a>
  <br/>
  <a href="https://github.com/markurtz/template-python/actions/workflows/main.yml">
    <img src="https://github.com/markurtz/template-python/actions/workflows/main.yml/badge.svg" alt="CI">
  </a>
  <a href="https://scorecard.dev/viewer/?uri=github.com/markurtz/template-python">
    <img src="https://api.scorecard.dev/projects/github.com/markurtz/template-python/badge" alt="OpenSSF Scorecard">
  </a>
  <a href="https://github.com/markurtz/template-python/actions/workflows/agents-verify.yml">
    <img src="https://github.com/markurtz/template-python/actions/workflows/agents-verify.yml/badge.svg" alt="Agent-ready">
  </a>
  <br/>
  <a href="https://github.com/markurtz/template-python/blob/main/LICENSE">
    <img src="https://img.shields.io/badge/License-Apache%202.0-blue.svg" alt="License: Apache 2.0">
  </a>
  <a href="https://api.reuse.software/info/github.com/markurtz/template-python">
    <img src="https://api.reuse.software/badge/github.com/markurtz/template-python" alt="REUSE compliant">
  </a>
</p>
<!-- <<< template:badges -->

<!-- >>> template:links -->
<p align="center">
  <a href="https://markurtz.github.io/template-python">Documentation</a> |
  <a href="https://markurtz.github.io/template-python/examples/">Examples</a> |
  <a href="https://github.com/markurtz/template-python/blob/main/CHANGELOG.md">Changelog</a> |
  <a href="https://github.com/markurtz/template-python/milestones">Roadmap</a> |
  <a href="https://github.com/markurtz/template-python/issues">Issues</a>
</p>
<!-- <<< template:links -->

<!-- >>> template:status -->
> [!NOTE]
> Pre-1.0: the API may change between minor releases.
<!-- <<< template:status -->

## Overview

<!-- Describe what this project does and who it is for in two or three sentences. -->

`template-python`: Python package template with uv, ruff, ty, pytest and a Zensical docs site.

<!-- >>> template:demo -->
## Example

Count the words in a file from the command line:

```bash
uv run template-python stats README.md --top 5
```

Or from Python (this sample runs as a test with `mise run test-docs`):

```python
from template_python import analyze

stats = analyze("the cat and the hat", top=1)
assert stats.words == 5
assert stats.top_words == [("the", 2)]
```
<!-- <<< template:demo -->

## Why Use template-python?

<!-- List three to six benefits a reader can check for themselves. -->

- **Agent-ready from day one:** [AGENTS.md](https://github.com/markurtz/template-python/blob/main/AGENTS.md) is generated from the repository's own tasks and checked in CI, so people and AI coding agents get the same, accurate instructions.
- **One command per job:** every tool is pinned and run through [mise](https://mise.jdx.dev) verbs (`mise run setup`, `check`, `security`), identically on laptops, in the dev container and in CI.
- **Secure by default:** secret, dependency, configuration and workflow scans on every change, SHA-pinned actions, and least-privilege workflows.
- **License clean:** every file carries an SPDX header or a [REUSE.toml](https://github.com/markurtz/template-python/blob/main/REUSE.toml) entry, checked on every change.

## Comparisons

<!-- Compare this project with the alternatives your users consider, in three columns or fewer. -->

| Feature | Typical setup | template-python |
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
pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ template-python
```

The container image, from GitHub Container Registry:

```bash
docker run --rm ghcr.io/markurtz/template-python:latest --help
```
<!-- <<< template:install -->

<!-- >>> template:packages -->
<!-- <<< template:packages -->

<!-- >>> template:docs -->
## Documentation

- [Getting started](https://markurtz.github.io/template-python/getting-started/): install it and run it for the first time.
- [Guides](https://markurtz.github.io/template-python/guides/): how to use each part of template-python.
- [Reference](https://markurtz.github.io/template-python/reference/): every module, command and option.
- [Use with AI](https://markurtz.github.io/template-python/use-with-ai/): llms.txt and a Markdown copy of every page, for coding agents.
- [Examples](https://markurtz.github.io/template-python/examples/): runnable examples, tested in CI.
- [llms.txt](https://github.com/markurtz/template-python/blob/main/llms.txt): the docs index for language models, with the whole site in [llms-full.txt](https://github.com/markurtz/template-python/blob/main/llms-full.txt).
- [Changelog](https://github.com/markurtz/template-python/blob/main/CHANGELOG.md): what changed in each release.
<!-- <<< template:docs -->

<!-- >>> template:contributing -->
## Contributing

Contributions are welcome: [CONTRIBUTING.md](https://github.com/markurtz/template-python/blob/main/CONTRIBUTING.md) covers the workflow and [DEVELOPING.md](https://github.com/markurtz/template-python/blob/main/DEVELOPING.md) the tools. Set up a checkout with [mise](https://mise.jdx.dev), which installs every pinned tool:

```bash
git clone https://github.com/markurtz/template-python.git
cd template-python
mise trust && mise run setup
```

Sign off every commit (`git commit -s`) under the [Developer Certificate of Origin](https://developercertificate.org). AI-assisted contributions follow [AI_POLICY.md](https://github.com/markurtz/template-python/blob/main/AI_POLICY.md). Everyone follows the [Code of Conduct](https://github.com/markurtz/template-python/blob/main/CODE_OF_CONDUCT.md).
<!-- <<< template:contributing -->

<!-- >>> template:support -->
## Support & Security

- Questions and help: [SUPPORT.md](https://github.com/markurtz/template-python/blob/main/SUPPORT.md).
- Report a vulnerability privately through [GitHub](https://github.com/markurtz/template-python/security/advisories/new), never in a public issue; [SECURITY.md](https://github.com/markurtz/template-python/blob/main/SECURITY.md) has the policy.
<!-- <<< template:support -->

<!-- >>> template:license -->
## License

Licensed under the Apache License 2.0. See the [LICENSE](https://github.com/markurtz/template-python/blob/main/LICENSE) and [NOTICE](https://github.com/markurtz/template-python/blob/main/NOTICE) files for details. Every file carries SPDX license and copyright tags, or an entry in [REUSE.toml](https://github.com/markurtz/template-python/blob/main/REUSE.toml), following the [REUSE specification](https://reuse.software). Each release attaches `THIRD_PARTY_LICENSES.txt`, the licenses of the runtime dependencies.
<!-- <<< template:license -->

<!-- >>> template:citation -->
## Citation

If you use template-python in your research, please cite it (GitHub's "Cite this repository" button reads the same [CITATION.cff](https://github.com/markurtz/template-python/blob/main/CITATION.cff)):

```bibtex
@software{template_python,
  author = {Kurtz, Mark},
  title = {template-python},
  year = {2026},
  url = {https://github.com/markurtz/template-python}
}
```
<!-- <<< template:citation -->
