<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

<!-- >>> hello-agentic:header -->
<h1 align="center">markurtz/hello-agentic</h1>

<p align="center">
  <em>One copier generator for agentic-ready repos: general, Python, Rust, web and polyglot.</em>
</p>
<!-- <<< hello-agentic:header -->

<!-- >>> hello-agentic:badges -->
<p align="center">
  <a href="https://github.com/markurtz/hello-agentic/releases">
    <img src="https://img.shields.io/github/v/release/markurtz/hello-agentic?label=Release" alt="GitHub Release">
  </a>
  <a href="https://copier.readthedocs.io/">
    <img src="https://img.shields.io/badge/Built%20with-copier-blue" alt="Built with copier">
  </a>
  <br/>
  <a href="https://github.com/markurtz/hello-agentic/actions/workflows/main.yml">
    <img src="https://github.com/markurtz/hello-agentic/actions/workflows/main.yml/badge.svg?branch=main" alt="CI">
  </a>
  <a href="https://scorecard.dev/viewer/?uri=github.com/markurtz/hello-agentic">
    <img src="https://api.scorecard.dev/projects/github.com/markurtz/hello-agentic/badge" alt="OpenSSF Scorecard">
  </a>
  <a href="https://github.com/markurtz/hello-agentic/actions/workflows/agents-verify.yml">
    <img src="https://github.com/markurtz/hello-agentic/actions/workflows/agents-verify.yml/badge.svg?branch=main" alt="Agent-ready">
  </a>
  <br/>
  <a href="https://github.com/markurtz/hello-agentic/blob/main/LICENSE">
    <img src="https://img.shields.io/badge/License-Apache%202.0-blue" alt="License: Apache 2.0">
  </a>
</p>
<!-- <<< hello-agentic:badges -->

<!-- >>> hello-agentic:links -->
<p align="center">
  <a href="https://markurtz.github.io/hello-agentic">Documentation</a> |
  <a href="https://markurtz.github.io/hello-agentic/latest/examples/">Examples</a> |
  <a href="https://github.com/markurtz/hello-agentic/blob/main/CHANGELOG.md">Changelog</a> |
  <a href="https://github.com/markurtz/hello-agentic/milestones">Roadmap</a> |
  <a href="https://github.com/markurtz/hello-agentic/issues">Issues</a>
</p>
<!-- <<< hello-agentic:links -->

<!-- >>> hello-agentic:status -->
> [!NOTE]
> Pre-1.0: questions, blocks and generated files may change between minor releases; each release's CHANGELOG lists the migrations.
<!-- <<< hello-agentic:status -->

## Overview

`markurtz/hello-agentic` is the [copier](https://copier.readthedocs.io/) source behind one repo standard in five sizes. A render gives you a repo where people, CI and coding agents run the same commands: every tool is pinned and run through [mise](https://mise.jdx.dev/) verbs, every workflow is generated from the blocks you turn on, and the agent instructions are generated from the same verb registry so they never drift. Rendered repos take template updates through a weekly `copier update` PR.

## Why Use This Template?

- **One command vocabulary:** `mise run setup`, `format`, `lint`, `types`, `test-unit`, `check` and the other standard verbs work the same in every repo and every block.
- **Blocks, not forks:** turn on `core`, `docs`, `python`, `rust`, `web`, `oci` and more; each block adds its files, tools, verbs, CI jobs and owners, and nothing renders for a block that is off.
- **Agent-ready by default:** `AGENTS.md` is generated from the mise tasks and checked in CI; provider files for Antigravity, Claude, Codex, Copilot, Cursor and Gemini come from one `.config/agents.toml`.
- **Secure pipelines:** `permissions: {}` and SHA-pinned actions everywhere, OIDC publishing, attestations and SBOMs, and a single required `ci-ok` check.
- **Updates that land:** vendored files carry a managed header, migrations move files for you, and `copier update` arrives as a reviewable PR.

## Comparisons

| Feature | GitHub template repo | `markurtz/hello-agentic` |
| :-- | :-- | :-- |
| **Updates after creation** | None; copies drift | Weekly `copier update` PR with migrations |
| **Optional parts** | Delete by hand | Blocks with requirements, verbs, CI jobs and owners |
| **Agent instructions** | Hand-written | Generated from the verb registry, drift-checked |
| **CI** | Copied once | Generated per block, one required check |

**When not to use it:** for a repo that will never take template updates, a plain GitHub template repo is less to learn.

## Installation

Requires copier 9.19+ with [copier-template-extensions](https://github.com/copier-org/copier-template-extensions), Python 3.11+ (copier's own) and [mise](https://mise.jdx.dev), which installs every other tool per repo.

```bash
uv tool install copier --with copier-template-extensions
```

Render a repo (`--trust` lets the template load its Jinja extensions and run `git init` and `mise run gen` after rendering):

```bash
copier copy --trust https://github.com/markurtz/hello-agentic my-project
cd my-project
mise run setup
mise run check
```

Answer non-interactively with `--defaults --data`:

```bash
copier copy --trust --defaults --data project_name="My Project" https://github.com/markurtz/hello-agentic my-project
```

## Template Sizes

| Size | Showcase | Blocks |
| :-- | :-- | :-- |
| general | [hello-agentic-apache2.0](https://github.com/markurtz/hello-agentic-apache2.0) | `core`, `docs` |
| python | [hello-agentic-python](https://github.com/markurtz/hello-agentic-python) | `core`, `docs`, `python`, `oci` |
| rust | — *(single-package Rust)* | `core`, `docs`, `rust`, `oci` |
| web | — *(single-package web)* | `core`, `docs`, `web`, `node`, `oci` |
| polyglot | [hello-agentic-polyglot](https://github.com/markurtz/hello-agentic-polyglot) | `core`, `docs`, `python`, `oci`, `rust`, `cli`, `python-ext`, `wasm`, `web`, `api`, `db`, `contract`, `notebooks`, `desktop` |

> [!NOTE]
> The polyglot size's `primary` question puts a Python package, a Rust crate or a web app at the root, with secondary packages in workspace folders; see [Polyglot Repos](https://markurtz.github.io/hello-agentic/latest/guides/polyglot/#choosing-the-primary).

<!-- >>> hello-agentic:docs -->
## Documentation

- [Getting started](https://markurtz.github.io/hello-agentic/latest/getting-started/): install it and run it for the first time.
- [Guides](https://markurtz.github.io/hello-agentic/latest/guides/): how to use each part of markurtz/hello-agentic.
- [Concepts](https://markurtz.github.io/hello-agentic/latest/concepts/): how markurtz/hello-agentic works and why.
- [Reference](https://markurtz.github.io/hello-agentic/latest/reference/): every module, command and option.
- [Examples](https://markurtz.github.io/hello-agentic/latest/examples/): runnable examples, tested in CI.
- [llms.txt](https://markurtz.github.io/hello-agentic/latest/llms.txt): the docs index for AI agents (every page also has a Markdown copy).
- [Changelog](https://github.com/markurtz/hello-agentic/blob/main/CHANGELOG.md): what changed in each release.
<!-- <<< hello-agentic:docs -->

<!-- >>> hello-agentic:contributing -->
## Contributing

Contributions are welcome: [CONTRIBUTING.md](https://github.com/markurtz/hello-agentic/blob/main/.github/CONTRIBUTING.md) covers the workflow and [DEVELOPING.md](https://github.com/markurtz/hello-agentic/blob/main/DEVELOPING.md) the tools. Set up a checkout with [mise](https://mise.jdx.dev), which installs every pinned tool:

```bash
git clone https://github.com/markurtz/hello-agentic.git
cd hello-agentic
mise trust && mise run setup
```

Sign off every commit (`git commit -s`) under the [Developer Certificate of Origin](https://developercertificate.org). AI coding agents read [AGENTS.md](https://github.com/markurtz/hello-agentic/blob/main/AGENTS.md); AI-assisted contributions follow [AI_POLICY.md](https://github.com/markurtz/hello-agentic/blob/main/.github/AI_POLICY.md). Everyone follows the [Code of Conduct](https://github.com/markurtz/hello-agentic/blob/main/.github/CODE_OF_CONDUCT.md).
<!-- <<< hello-agentic:contributing -->

<!-- >>> hello-agentic:support -->
## Support & Security

- Questions and help: [SUPPORT.md](https://github.com/markurtz/hello-agentic/blob/main/.github/SUPPORT.md).
- Report a vulnerability privately through [GitHub](https://github.com/markurtz/hello-agentic/security/advisories/new), never in a public issue; [SECURITY.md](https://github.com/markurtz/hello-agentic/blob/main/.github/SECURITY.md) has the policy.
<!-- <<< hello-agentic:support -->

<!-- >>> hello-agentic:license -->
## License

Licensed under the Apache License 2.0. See the [LICENSE](https://github.com/markurtz/hello-agentic/blob/main/LICENSE) and [NOTICE](https://github.com/markurtz/hello-agentic/blob/main/NOTICE) files for details. Every file carries SPDX license and copyright tags, or an entry in [REUSE.toml](https://github.com/markurtz/hello-agentic/blob/main/REUSE.toml), following the [REUSE specification](https://reuse.software). Each release attaches `THIRD_PARTY_LICENSES.txt`, the licenses of the runtime dependencies.
<!-- <<< hello-agentic:license -->

<!-- >>> hello-agentic:citation -->
## Citation

If you use markurtz/hello-agentic in your research, please cite it (GitHub's "Cite this repository" button reads the same [CITATION.cff](https://github.com/markurtz/hello-agentic/blob/main/CITATION.cff)):

```bibtex
@software{markurtz_hello_agentic,
  author = {Kurtz, Mark},
  title = {markurtz/hello-agentic: agentic-ready repo templates},
  version = {0.6.1},
  year = {2026},
  url = {https://github.com/markurtz/hello-agentic}
}
```
<!-- <<< hello-agentic:citation -->
