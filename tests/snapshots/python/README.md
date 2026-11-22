<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-python project
-->

<h1 align="center">template-python</h1>

<p align="center">
  <em>Python package template with uv, ruff, ty, pytest and a Zensical docs site</em>
</p>

<p align="center">
  <!-- Release Status -->
  <a href="https://github.com/markurtz/template-python/releases">
    <img src="https://img.shields.io/github/v/release/markurtz/template-python?label=Release" alt="GitHub Release">
  </a>
  <br/>
  <!-- CI/CD & Build Status -->
  <a href="https://github.com/markurtz/template-python/actions/workflows/main.yml">
    <img src="https://github.com/markurtz/template-python/actions/workflows/main.yml/badge.svg" alt="CI Status">
  </a>
  <a href="https://github.com/markurtz/template-python/actions/workflows/security.yml">
    <img src="https://github.com/markurtz/template-python/actions/workflows/security.yml/badge.svg" alt="Security">
  </a>
  <a href="https://github.com/markurtz/template-python/actions/workflows/agents-verify.yml">
    <img src="https://github.com/markurtz/template-python/actions/workflows/agents-verify.yml/badge.svg" alt="Agent-ready">
  </a>
  <br/>
  <!-- Issues & License -->
  <a href="https://github.com/markurtz/template-python/issues?q=is%3Aissue+is%3Aopen">
    <img src="https://img.shields.io/github/issues/markurtz/template-python?label=Issues%20Open" alt="Open Issues">
  </a>
  <a href="https://opensource.org/licenses/Apache-2.0">
    <img src="https://img.shields.io/badge/License-Apache%202.0-blue.svg" alt="License">
  </a>
  <a href="https://api.reuse.software/info/github.com/markurtz/template-python">
    <img src="https://api.reuse.software/badge/github.com/markurtz/template-python" alt="REUSE Compliant">
  </a>
</p>

<p align="center">
  <a href="https://markurtz.github.io/template-python">Documentation</a> |
  <a href="https://github.com/markurtz/template-python/milestones">Roadmap</a> |
  <a href="https://github.com/markurtz/template-python/issues">Issues</a>
</p>

______________________________________________________________________

## Overview

<!-- Describe what this project does and who it is for in two or three sentences. -->

`template-python`: Python package template with uv, ruff, ty, pytest and a Zensical docs site.

### Why Use template-python?

<!-- List the three to six benefits that set this project apart. -->

- **Agent-ready from day one:** [AGENTS.md](https://github.com/markurtz/template-python/blob/main/AGENTS.md) is generated from the repository's own tasks and checked in CI, so people and AI coding agents get the same, accurate instructions.
- **One command per job:** every tool is pinned and run through [mise](https://mise.jdx.dev) verbs (`mise run setup`, `check`, `security`), identically on laptops, in the dev container and in CI.
- **Secure by default:** secret, dependency, configuration and workflow scans on every change, SHA-pinned actions, and least-privilege workflows.
- **License clean:** every file carries an SPDX header or a [REUSE.toml](https://github.com/markurtz/template-python/blob/main/REUSE.toml) entry, checked on every change.

### Comparisons

<!-- Compare this project with the alternatives your users consider. -->

| Feature              | Typical setup                     | template-python                                  |
| :------------------- | :-------------------------------- | :-------------------------------------------------- |
| **Tool versions**    | Whatever is installed locally     | Pinned per repository, installed by `mise run setup` |
| **Local and CI**     | Separate scripts that drift apart | The same mise verbs in both                         |
| **Agent guidance**   | Hand-written, often stale         | Generated from the tasks and drift-checked in CI    |
| **Licensing**        | A LICENSE file                    | SPDX headers, NOTICE and REUSE.toml, linted         |

## Quick Start

### Installation

Install the package from TestPyPI:

```bash
pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ template-python
```

To work on it, clone the repository and set it up:

```bash
git clone https://github.com/markurtz/template-python.git
cd template-python
mise trust && mise run setup
```

### Core Usage Example

```bash
# Format, lint, type check, unit test and verify derived files
mise run check

# List every task, including each block's own tasks
mise tasks
```

<!-- >>> template:demo -->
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

## Component Architecture

- `/` (core): Community and policy files, repo tooling, workflows and the derived-file tasks.
- `docs` (docs): Zensical documentation site published to GitHub Pages.
- `/` (oci): Container image on Docker Hardened Images: hadolint, dclint, trivy, container-structure-test and GHCR publishing.
- `/` (python): Root Python package: uv, ruff, ty, pytest, Sybil, coverage, checked wheel builds and the API reference.
- `.config/`: tool configuration, tool pins (`mise/conf.d/`) and the enabled blocks (`blocks.toml`).
- `.mise/tasks/`: file tasks behind each `mise run <block>:<verb>`.
- `.github/`: workflows, issue forms, the PR template and Dependabot.

## Advanced Usage & Documentation

For detailed guides, configuration and reference pages, visit the [Documentation](https://markurtz.github.io/template-python).

## Contributing

We welcome contributions! Please see [CONTRIBUTING.md](https://github.com/markurtz/template-python/blob/main/CONTRIBUTING.md) for guidelines and [DEVELOPING.md](https://github.com/markurtz/template-python/blob/main/DEVELOPING.md) for development setup instructions. AI-assisted contributions follow [AI_POLICY.md](https://github.com/markurtz/template-python/blob/main/AI_POLICY.md).

Ensure you adhere to our [Code of Conduct](https://github.com/markurtz/template-python/blob/main/CODE_OF_CONDUCT.md) in all community interactions.

## Support & Security

- For help and general questions, see [SUPPORT.md](https://github.com/markurtz/template-python/blob/main/SUPPORT.md).
- To report a security vulnerability, please refer to our [Security Policy](https://github.com/markurtz/template-python/blob/main/SECURITY.md).

## License

Licensed under the Apache License 2.0. See the [LICENSE](https://github.com/markurtz/template-python/blob/main/LICENSE) and [NOTICE](https://github.com/markurtz/template-python/blob/main/NOTICE) files for details. Every file carries SPDX license and copyright tags, or an entry in [REUSE.toml](https://github.com/markurtz/template-python/blob/main/REUSE.toml), following the [REUSE specification](https://reuse.software). Each release attaches `THIRD_PARTY_LICENSES.txt`, the licenses of the runtime dependencies.

## Citations

If you use this repository or the resulting software in your research, please cite it using the following BibTeX entry (also available from [CITATION.cff](https://github.com/markurtz/template-python/blob/main/CITATION.cff)):

```bibtex
@software{template_python,
  author = {Kurtz, Mark},
  title = {template-python},
  year = 2026,
  url = {https://github.com/markurtz/template-python}
}
```
