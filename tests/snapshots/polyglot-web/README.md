<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot-web project
-->

<!-- >>> template:header -->
<h1 align="center">template-polyglot-web</h1>

<p align="center">
  <em>Web-first polyglot template with a root Next.js app, a FastAPI service with a database and typed client, a Python package, a Rust core, a Tauri desktop app, a Zensical docs site and container images</em>
</p>
<!-- <<< template:header -->

<!-- >>> template:badges -->
<p align="center">
  <a href="https://github.com/markurtz/template-polyglot-web/releases">
    <img src="https://img.shields.io/github/v/release/markurtz/template-polyglot-web?label=Release" alt="GitHub Release">
  </a>
  <br/>
  <a href="https://github.com/markurtz/template-polyglot-web/actions/workflows/main.yml">
    <img src="https://github.com/markurtz/template-polyglot-web/actions/workflows/main.yml/badge.svg?branch=main" alt="CI">
  </a>
  <a href="https://scorecard.dev/viewer/?uri=github.com/markurtz/template-polyglot-web">
    <img src="https://api.scorecard.dev/projects/github.com/markurtz/template-polyglot-web/badge" alt="OpenSSF Scorecard">
  </a>
  <a href="https://github.com/markurtz/template-polyglot-web/actions/workflows/agents-verify.yml">
    <img src="https://github.com/markurtz/template-polyglot-web/actions/workflows/agents-verify.yml/badge.svg?branch=main" alt="Agent-ready">
  </a>
  <br/>
  <a href="https://github.com/markurtz/template-polyglot-web/blob/main/LICENSE">
    <img src="https://img.shields.io/badge/License-Apache%202.0-blue" alt="License: Apache 2.0">
  </a>
</p>
<!-- <<< template:badges -->

<!-- >>> template:links -->
<p align="center">
  <a href="https://markurtz.github.io/template-polyglot-web">Documentation</a> |
  <a href="https://markurtz.github.io/template-polyglot-web/latest/examples/">Examples</a> |
  <a href="https://github.com/markurtz/template-polyglot-web/blob/main/CHANGELOG.md">Changelog</a> |
  <a href="https://github.com/markurtz/template-polyglot-web/milestones">Roadmap</a> |
  <a href="https://github.com/markurtz/template-polyglot-web/issues">Issues</a>
</p>
<!-- <<< template:links -->

<!-- >>> template:status -->
> [!NOTE]
> Pre-1.0: the API may change between minor releases.
<!-- <<< template:status -->

## Overview

<!-- Describe what this project does and who it is for in two or three sentences. -->

`template-polyglot-web`: Web-first polyglot template with a root Next.js app, a FastAPI service with a database and typed client, a Python package, a Rust core, a Tauri desktop app, a Zensical docs site and container images.

<!-- >>> template:demo -->
## Example

Start the local development server or build the static site:

```bash
mise run web:serve   # dev server with live reload
mise run web:build   # static site in out/
```
<!-- <<< template:demo -->

## Why Use template-polyglot-web?

<!-- List three to six benefits a reader can check for themselves. -->

- **Agent-ready from day one:** [AGENTS.md](https://github.com/markurtz/template-polyglot-web/blob/main/AGENTS.md) is generated from the repository's own tasks and checked in CI, so people and AI coding agents get the same, accurate instructions.
- **One command per job:** every tool is pinned and run through [mise](https://mise.jdx.dev) verbs (`mise run setup`, `check`, `security`), identically on laptops, in the dev container and in CI.
- **Secure by default:** secret, dependency, configuration and workflow scans on every change, SHA-pinned actions, and least-privilege workflows.
- **License clean:** every file carries an SPDX header or a [REUSE.toml](https://github.com/markurtz/template-polyglot-web/blob/main/REUSE.toml) entry, checked on every change.

## Comparisons

<!-- Compare this project with the alternatives your users consider, in three columns or fewer. -->

| Feature | Typical setup | template-polyglot-web |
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
pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ template-polyglot-web
```

The container images, from GitHub Container Registry:

```bash
docker run --rm ghcr.io/markurtz/template-polyglot-web:latest --help
docker run --rm -p 8000:8000 ghcr.io/markurtz/template-polyglot-web-api:latest
```

The desktop app: download the installer for your platform from the [latest release](https://github.com/markurtz/template-polyglot-web/releases/latest).
<!-- <<< template:install -->

<!-- >>> template:packages -->
## Packages

| Package | Path | Registry | Docs |
| :-- | :-- | :-- | :-- |
| [`template-polyglot-web-core`](https://github.com/markurtz/template-polyglot-web/blob/main/crates/core/README.md) | `crates/core/` | not published | [Docs](https://markurtz.github.io/template-polyglot-web) |
| [`template-polyglot-web-api`](https://github.com/markurtz/template-polyglot-web/blob/main/apps/api/README.md) | `apps/api/` | [GHCR](https://github.com/markurtz/template-polyglot-web/pkgs/container/template-polyglot-web-api) | [Docs](https://markurtz.github.io/template-polyglot-web) |
| [`template-polyglot-web-desktop`](https://github.com/markurtz/template-polyglot-web/blob/main/apps/desktop/README.md) | `apps/desktop/` | app, not published | [Docs](https://markurtz.github.io/template-polyglot-web) |
| [`@markurtz/template-polyglot-web-client`](https://github.com/markurtz/template-polyglot-web/blob/main/packages/client/README.md) | `packages/client/` | not published | [Docs](https://markurtz.github.io/template-polyglot-web) |
| [`template-polyglot-web`](https://github.com/markurtz/template-polyglot-web/blob/main/packages/python/README.md) | `packages/python/` | [TestPyPI](https://test.pypi.org/project/template-polyglot-web/) | [Docs](https://markurtz.github.io/template-polyglot-web) |
<!-- <<< template:packages -->

<!-- >>> template:docs -->
## Documentation

- [Getting started](https://markurtz.github.io/template-polyglot-web/latest/getting-started/): install it and run it for the first time.
- [Guides](https://markurtz.github.io/template-polyglot-web/latest/guides/): how to use each part of template-polyglot-web.
- [Concepts](https://markurtz.github.io/template-polyglot-web/latest/concepts/): how template-polyglot-web works and why.
- [Reference](https://markurtz.github.io/template-polyglot-web/latest/reference/): every module, command and option.
- [Examples](https://markurtz.github.io/template-polyglot-web/latest/examples/): runnable examples, tested in CI.
- [llms.txt](https://markurtz.github.io/template-polyglot-web/latest/llms.txt): the docs index for AI agents (every page also has a Markdown copy).
- [Changelog](https://github.com/markurtz/template-polyglot-web/blob/main/CHANGELOG.md): what changed in each release.
<!-- <<< template:docs -->

<!-- >>> template:contributing -->
## Contributing

Contributions are welcome: [CONTRIBUTING.md](https://github.com/markurtz/template-polyglot-web/blob/main/.github/CONTRIBUTING.md) covers the workflow and [DEVELOPING.md](https://github.com/markurtz/template-polyglot-web/blob/main/DEVELOPING.md) the tools. Set up a checkout with [mise](https://mise.jdx.dev), which installs every pinned tool:

```bash
git clone https://github.com/markurtz/template-polyglot-web.git
cd template-polyglot-web
mise trust && mise run setup
```

Sign off every commit (`git commit -s`) under the [Developer Certificate of Origin](https://developercertificate.org). AI-assisted contributions follow [AI_POLICY.md](https://github.com/markurtz/template-polyglot-web/blob/main/.github/AI_POLICY.md). Everyone follows the [Code of Conduct](https://github.com/markurtz/template-polyglot-web/blob/main/.github/CODE_OF_CONDUCT.md).
<!-- <<< template:contributing -->

<!-- >>> template:support -->
## Support & Security

- Questions and help: [SUPPORT.md](https://github.com/markurtz/template-polyglot-web/blob/main/.github/SUPPORT.md).
- Report a vulnerability privately through [GitHub](https://github.com/markurtz/template-polyglot-web/security/advisories/new), never in a public issue; [SECURITY.md](https://github.com/markurtz/template-polyglot-web/blob/main/.github/SECURITY.md) has the policy.
<!-- <<< template:support -->

<!-- >>> template:license -->
## License

Licensed under the Apache License 2.0. See the [LICENSE](https://github.com/markurtz/template-polyglot-web/blob/main/LICENSE) and [NOTICE](https://github.com/markurtz/template-polyglot-web/blob/main/NOTICE) files for details. Every file carries SPDX license and copyright tags, or an entry in [REUSE.toml](https://github.com/markurtz/template-polyglot-web/blob/main/REUSE.toml), following the [REUSE specification](https://reuse.software). Each release attaches `THIRD_PARTY_LICENSES.txt`, the licenses of the runtime dependencies.
<!-- <<< template:license -->

<!-- >>> template:citation -->
## Citation

If you use template-polyglot-web in your research, please cite it (GitHub's "Cite this repository" button reads the same [CITATION.cff](https://github.com/markurtz/template-polyglot-web/blob/main/CITATION.cff)):

```bibtex
@software{template_polyglot_web,
  author = {Kurtz, Mark},
  title = {template-polyglot-web},
  year = {2026},
  url = {https://github.com/markurtz/template-polyglot-web}
}
```
<!-- <<< template:citation -->
