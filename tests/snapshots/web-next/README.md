<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-web-next project
-->

<!-- >>> hello-agentic:header -->
<h1 align="center">hello-agentic-web-next</h1>

<p align="center">
  <em>Next.js static web app template with strict TypeScript, Vitest, Playwright, Lighthouse CI, a Zensical docs site and a container image</em>
</p>
<!-- <<< hello-agentic:header -->

<!-- >>> hello-agentic:badges -->
<p align="center">
  <a href="https://github.com/markurtz/hello-agentic-web-next/releases">
    <img src="https://img.shields.io/github/v/release/markurtz/hello-agentic-web-next?label=Release" alt="GitHub Release">
  </a>
  <br/>
  <a href="https://github.com/markurtz/hello-agentic-web-next/actions/workflows/main.yml">
    <img src="https://github.com/markurtz/hello-agentic-web-next/actions/workflows/main.yml/badge.svg?branch=main" alt="CI">
  </a>
  <a href="https://scorecard.dev/viewer/?uri=github.com/markurtz/hello-agentic-web-next">
    <img src="https://api.scorecard.dev/projects/github.com/markurtz/hello-agentic-web-next/badge" alt="OpenSSF Scorecard">
  </a>
  <a href="https://github.com/markurtz/hello-agentic-web-next/actions/workflows/agents-verify.yml">
    <img src="https://github.com/markurtz/hello-agentic-web-next/actions/workflows/agents-verify.yml/badge.svg?branch=main" alt="Agent-ready">
  </a>
  <br/>
  <a href="https://github.com/markurtz/hello-agentic-web-next/blob/main/LICENSE">
    <img src="https://img.shields.io/badge/License-Apache%202.0-blue" alt="License: Apache 2.0">
  </a>
</p>
<!-- <<< hello-agentic:badges -->

<!-- >>> hello-agentic:links -->
<p align="center">
  <a href="https://markurtz.github.io/hello-agentic-web-next">Documentation</a> |
  <a href="https://markurtz.github.io/hello-agentic-web-next/latest/examples/">Examples</a> |
  <a href="https://github.com/markurtz/hello-agentic-web-next/blob/main/CHANGELOG.md">Changelog</a> |
  <a href="https://github.com/markurtz/hello-agentic-web-next/milestones">Roadmap</a> |
  <a href="https://github.com/markurtz/hello-agentic-web-next/issues">Issues</a>
</p>
<!-- <<< hello-agentic:links -->

<!-- >>> hello-agentic:status -->
> [!NOTE]
> Pre-1.0: the API may change between minor releases.
<!-- <<< hello-agentic:status -->

## Overview

<!-- Describe what this project does and who it is for in two or three sentences. -->

`hello-agentic-web-next`: Next.js static web app template with strict TypeScript, Vitest, Playwright, Lighthouse CI, a Zensical docs site and a container image.

<!-- >>> hello-agentic:demo -->
## Example

Start the local development server or build the static site:

```bash
mise run web:serve   # dev server with live reload
mise run web:build   # static site in out/
```
<!-- <<< hello-agentic:demo -->

## Why Use hello-agentic-web-next?

<!-- List three to six benefits a reader can check for themselves. -->

- **Agent-ready from day one:** [AGENTS.md](https://github.com/markurtz/hello-agentic-web-next/blob/main/AGENTS.md) is generated from the repository's own tasks and checked in CI, so people and AI coding agents get the same, accurate instructions.
- **One command per job:** every tool is pinned and run through [mise](https://mise.jdx.dev) verbs (`mise run setup`, `check`, `security`), identically on laptops, in the dev container and in CI.
- **Secure by default:** secret, dependency, configuration and workflow scans on every change, SHA-pinned actions, and least-privilege workflows.
- **License clean:** every file carries an SPDX header or a [REUSE.toml](https://github.com/markurtz/hello-agentic-web-next/blob/main/REUSE.toml) entry, checked on every change.

## Comparisons

<!-- Compare this project with the alternatives your users consider, in three columns or fewer. -->

| Feature | Typical setup | hello-agentic-web-next |
| :-- | :-- | :-- |
| **Tool versions** | Whatever is installed locally | Pinned per repository, installed by `mise run setup` |
| **Local and CI** | Separate scripts that drift apart | The same mise verbs in both |
| **Agent guidance** | Hand-written, often stale | Generated from the tasks and drift-checked in CI |

<!-- Say who should pick something else, and what. -->

**When not to use it:** for a one-off script that will never be released or shared.

<!-- >>> hello-agentic:install -->
## Installation

The container image, from GitHub Container Registry:

```bash
docker run --rm ghcr.io/markurtz/hello-agentic-web-next:latest --help
```
<!-- <<< hello-agentic:install -->

<!-- >>> hello-agentic:packages -->
<!-- <<< hello-agentic:packages -->

<!-- >>> hello-agentic:docs -->
## Documentation

- [Getting started](https://markurtz.github.io/hello-agentic-web-next/latest/getting-started/): install it and run it for the first time.
- [Guides](https://markurtz.github.io/hello-agentic-web-next/latest/guides/): how to use each part of hello-agentic-web-next.
- [Concepts](https://markurtz.github.io/hello-agentic-web-next/latest/concepts/): how hello-agentic-web-next works and why.
- [Reference](https://markurtz.github.io/hello-agentic-web-next/latest/reference/): every module, command and option.
- [Examples](https://markurtz.github.io/hello-agentic-web-next/latest/examples/): runnable examples, tested in CI.
- [llms.txt](https://markurtz.github.io/hello-agentic-web-next/latest/llms.txt): the docs index for AI agents (every page also has a Markdown copy).
- [Changelog](https://github.com/markurtz/hello-agentic-web-next/blob/main/CHANGELOG.md): what changed in each release.
<!-- <<< hello-agentic:docs -->

<!-- >>> hello-agentic:contributing -->
## Contributing

Contributions are welcome: [CONTRIBUTING.md](https://github.com/markurtz/hello-agentic-web-next/blob/main/.github/CONTRIBUTING.md) covers the workflow and [DEVELOPING.md](https://github.com/markurtz/hello-agentic-web-next/blob/main/DEVELOPING.md) the tools. Set up a checkout with [mise](https://mise.jdx.dev), which installs every pinned tool:

```bash
git clone https://github.com/markurtz/hello-agentic-web-next.git
cd hello-agentic-web-next
mise trust && mise run setup
```

Sign off every commit (`git commit -s`) under the [Developer Certificate of Origin](https://developercertificate.org). AI-assisted contributions follow [AI_POLICY.md](https://github.com/markurtz/hello-agentic-web-next/blob/main/.github/AI_POLICY.md). Everyone follows the [Code of Conduct](https://github.com/markurtz/hello-agentic-web-next/blob/main/.github/CODE_OF_CONDUCT.md).
<!-- <<< hello-agentic:contributing -->

<!-- >>> hello-agentic:support -->
## Support & Security

- Questions and help: [SUPPORT.md](https://github.com/markurtz/hello-agentic-web-next/blob/main/.github/SUPPORT.md).
- Report a vulnerability privately through [GitHub](https://github.com/markurtz/hello-agentic-web-next/security/advisories/new), never in a public issue; [SECURITY.md](https://github.com/markurtz/hello-agentic-web-next/blob/main/.github/SECURITY.md) has the policy.
<!-- <<< hello-agentic:support -->

<!-- >>> hello-agentic:license -->
## License

Licensed under the Apache License 2.0. See the [LICENSE](https://github.com/markurtz/hello-agentic-web-next/blob/main/LICENSE) and [NOTICE](https://github.com/markurtz/hello-agentic-web-next/blob/main/NOTICE) files for details. Every file carries SPDX license and copyright tags, or an entry in [REUSE.toml](https://github.com/markurtz/hello-agentic-web-next/blob/main/REUSE.toml), following the [REUSE specification](https://reuse.software). Each release attaches `THIRD_PARTY_LICENSES.txt`, the licenses of the runtime dependencies.
<!-- <<< hello-agentic:license -->

<!-- >>> hello-agentic:citation -->
## Citation

If you use hello-agentic-web-next in your research, please cite it (GitHub's "Cite this repository" button reads the same [CITATION.cff](https://github.com/markurtz/hello-agentic-web-next/blob/main/CITATION.cff)):

```bibtex
@software{hello_agentic_web_next,
  author = {Kurtz, Mark},
  title = {hello-agentic-web-next},
  year = {2026},
  url = {https://github.com/markurtz/hello-agentic-web-next}
}
```
<!-- <<< hello-agentic:citation -->
