<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

<h1 align="center">markurtz/template</h1>

<p align="center">
  <em>One copier generator for agentic-ready repos: general, Python and polyglot.</em>
</p>

<p align="center">
  <!-- Release Status -->
  <a href="https://github.com/markurtz/template/releases">
    <img src="https://img.shields.io/github/v/release/markurtz/template?label=Release" alt="GitHub Release">
  </a>
  <a href="https://copier.readthedocs.io/">
    <img src="https://img.shields.io/badge/Built%20with-copier-blue" alt="Built with copier">
  </a>
  <br/>
  <!-- CI/CD & Build Status -->
  <a href="https://github.com/markurtz/template/actions/workflows/ci.yml">
    <img src="https://github.com/markurtz/template/actions/workflows/ci.yml/badge.svg" alt="CI Status">
  </a>
  <br/>
  <!-- Issues & License -->
  <a href="https://github.com/markurtz/template/issues?q=is%3Aissue+is%3Aopen">
    <img src="https://img.shields.io/github/issues/markurtz/template?label=Issues%20Open" alt="Open Issues">
  </a>
  <a href="https://opensource.org/licenses/Apache-2.0">
    <img src="https://img.shields.io/badge/License-Apache%202.0-blue.svg" alt="License">
  </a>
</p>

<p align="center">
  <a href="https://markurtz.github.io/template/">Documentation</a> |
  <a href="https://github.com/markurtz/template/milestones">Roadmap</a> |
  <a href="https://github.com/markurtz/template/issues">Issues</a> |
  <a href="https://github.com/markurtz/template/discussions">Discussions</a>
</p>

______________________________________________________________________

## Overview

`markurtz/template` is the [copier](https://copier.readthedocs.io/) source behind one repo standard in three sizes. A render gives you a repo where people, CI and coding agents run the same commands: every tool is pinned and run through [mise](https://mise.jdx.dev/) verbs, every workflow is generated from the blocks you turn on, and the agent instructions are generated from the same verb registry so they never drift. Rendered repos take template updates through a weekly `copier update` PR.

### Why Use This Template?

- **One command vocabulary:** `mise run setup`, `format`, `lint`, `types`, `test-unit`, `check` and the other standard verbs work the same in every repo and every block.
- **Blocks, not forks:** turn on core, docs, python, rust, web, oci and more; each block adds its files, tools, verbs, CI jobs and owners, and nothing renders for a block that is off.
- **Agent-ready by default:** `AGENTS.md` is generated from the mise tasks and checked in CI; provider files for Antigravity, Claude, Codex, Copilot, Cursor and Gemini come from one `.config/agents.toml`.
- **Secure pipelines:** `permissions: {}` and SHA-pinned actions everywhere, OIDC publishing, attestations and SBOMs, and a single required `ci-ok` check.
- **Updates that land:** vendored files carry a managed header, migrations move files for you, and `copier update` arrives as a reviewable PR.

### Comparisons

| Feature | GitHub template repo | Plain copier template | `markurtz/template` |
| :-- | :-- | :-- | :-- |
| **Updates after creation** | None; copies drift | `copier update` | Weekly `copier update` PR with migrations |
| **Optional parts** | Delete by hand | Conditional files | Blocks with requirements, verbs, CI jobs and owners |
| **Commands** | Per repo | Per template | Standard mise verbs across every block |
| **Agent instructions** | Hand-written | Hand-written | Generated from the verb registry, drift-checked |
| **CI** | Copied once | Copied once | Generated per block, one required check |

## Quick Start

### Installation

```bash
# copier plus the extension loader the template needs
uv tool install copier --with copier-template-extensions
```

### Create a Repo

```bash
copier copy --trust gh:markurtz/template my-project
cd my-project
mise run setup
mise run check
```

`--trust` is required: the template loads its own Jinja extensions and runs post-render tasks (`git init` and `mise run gen`).

### Choose a Size

| Size | Showcase | Blocks |
| :-- | :-- | :-- |
| general | [template-apache2.0](https://github.com/markurtz/template-apache2.0) | core, docs |
| python | [template-python](https://github.com/markurtz/template-python) | core, docs, python, oci |
| polyglot | [template-polyglot](https://github.com/markurtz/template-polyglot) | core, docs, python, oci, rust, cli, python-ext, wasm, web, api, db, contract, notebooks, desktop |

> [!NOTE]
> The polyglot size's `primary` question puts a Python package, a Rust crate or a web app at the root. The Python package and the blocks built on it need the Python root in this release; see [Polyglot Repos](docs/guides/polyglot.md#choosing-the-primary).

Answer non-interactively with `--defaults --data`:

```bash
copier copy --trust --defaults --data project_name="My Project" gh:markurtz/template my-project
```

## Component Architecture

- `copier.yml`: questions, validators, post-render tasks and composition settings.
- `template/`: the rendered tree. Files ending in `.jinja` are rendered; file names may hold `{% if %}` conditions so a block's files appear only when it is on.
- `blocks/<block>/`: each block's `block.toml` metadata plus the fragments that shared files (`mise.toml`, workflows, `.gitignore`) include.
- `includes/`: Jinja macros shared by templates, such as the managed-file header.
- `extensions/`: Jinja extensions for block metadata, names, versions and formatting, loaded through copier-template-extensions.
- `src/template_tools/`: the generator's tooling, run with `uv run template-tools`.
- `examples/`: copier answers for each showcase and test render.
- `tests/`: `unit/`, `integration/` and `e2e/` tiers plus committed `snapshots/`.
- `docs/`: the generator's Zensical documentation site.

## Advanced Usage & Documentation

The [documentation site](https://markurtz.github.io/template/) covers every question, the block catalog, the verb reference, updating rendered repos and adopting existing ones.

## Contributing

We welcome contributions! Please see [CONTRIBUTING.md](https://github.com/markurtz/template/blob/main/CONTRIBUTING.md) for guidelines and [DEVELOPING.md](https://github.com/markurtz/template/blob/main/DEVELOPING.md) for development setup instructions.

Ensure you adhere to our [Code of Conduct](https://github.com/markurtz/template/blob/main/CODE_OF_CONDUCT.md) in all community interactions.

## Support & Security

- For help and general questions, see [SUPPORT.md](https://github.com/markurtz/template/blob/main/SUPPORT.md).
- To report a security vulnerability, please refer to our [Security Policy](https://github.com/markurtz/template/blob/main/SECURITY.md).

## License

Licensed under the Apache License 2.0. See the [LICENSE](https://github.com/markurtz/template/blob/main/LICENSE) and [NOTICE](https://github.com/markurtz/template/blob/main/NOTICE) files for details.

The repo follows the [REUSE specification](https://reuse.software/): every file carries a two-line SPDX header, [`REUSE.toml`](https://github.com/markurtz/template/blob/main/REUSE.toml) covers files that cannot hold comments, and `mise run lint` runs `reuse lint`. Repos rendered from the template get the same setup with their own project name as the copyright holder.

## Citations

If you use this template or the repos it generates in your research, please cite it using the following BibTeX entry:

```bibtex
@software{markurtz_template,
  author = {Kurtz, Mark},
  title = {markurtz/template: agentic-ready repo templates},
  year = 2026,
  url = {https://github.com/markurtz/template}
}
```
