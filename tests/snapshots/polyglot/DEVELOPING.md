<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
-->

# Developing `template-polyglot`

This guide provides instructions for setting up your development environment, navigating the project structure, and adhering to our coding standards.

## Setup & Prerequisites

Every tool this repository uses is pinned and installed by [mise](https://mise.jdx.dev), so laptops, the dev container and CI run the same versions through the same commands.

### Supported Operating Systems

- **macOS & Linux**: Fully supported, actively tested, and maintained.
- **Windows**: Not officially tested. Windows users should use [WSL 2](https://learn.microsoft.com/windows/wsl/) or the [Development Environment Container](#development-environment-container-devcontainer).

### Development Environment Container (.devcontainer)

- **Requirements**: [Docker](https://www.docker.com/products/docker-desktop/) (or another container runtime) and an editor with Dev Containers support, such as [VS Code](https://code.visualstudio.com/) with the **[Dev Containers](https://code.visualstudio.com/docs/devcontainers/containers)** extension, or [GitHub Codespaces](https://github.com/features/codespaces).
- **Usage**:
  1. Clone this repository: `git clone https://github.com/markurtz/template-polyglot.git`
  1. Open the project folder in VS Code.
  1. When prompted, choose "Reopen in Container".
  1. The container installs mise through its dev container feature and runs `mise run setup`, which installs every pinned tool and the git hooks.

### Local Setup

- **[Git](https://git-scm.com/)**: Version control. See the [Git documentation](https://git-scm.com/doc) for installation.
- **[mise](https://mise.jdx.dev)**: Installs the pinned tools and runs every task. Install it with the [mise installation guide](https://mise.jdx.dev/getting-started.html), then [activate it in your shell](https://mise.jdx.dev/getting-started.html#activate-mise) so the pinned tools are on your `PATH`.

Then, from the repository root:

```bash
mise trust          # allow this repository's mise.toml
mise run setup      # install the pinned tools and the git hooks; never prompts
```

> [!TIP]
> **Local environment variables**: copy `.env.example` to `.env` (it is gitignored) to set optional switches such as `CHANGED_ONLY=1`. mise loads `.env` for every task.

## Developer Quickstart

- **Branch & Code**: Create your feature branch and make changes:

  ```bash
  git checkout -b feat/my-contribution
  ```

- **Format**: Rewrite files in place:

  ```bash
  mise run format
  ```

- **Check (the local gate)**: Format check, lint, types, unit tests, and derived files up to date. Run it before every push:

  ```bash
  mise run check
  ```

  *(While iterating, `mise run check:fast` runs the format check, lint and types on changed files only; the git hooks run it on every commit.)*

- **Security**: Secret, dependency, config and workflow scans:

  ```bash
  mise run security
  ```

- **Push**: Push your changes to open a Pull Request:

  ```bash
  git push -u origin feat/my-contribution
  ```

## Repository Structure

This repository is composed of **blocks**: each block owns a folder, its tool pins in `.config/mise/conf.d/<block>.toml`, and its tasks (`<block>:<verb>`). The enabled blocks are listed in `.config/blocks.toml`.

| Block | Folder | Description |
| :---- | :----- | :---------- |
| `core` | `.` | Community and policy files, repo tooling, workflows and the derived-file tasks |
| `oci` | `.` | Container image on Docker Hardened Images: hadolint, dclint, trivy, container-structure-test and GHCR publishing |
| `python` | `.` | Root Python package: uv, ruff, ty, pytest, Sybil, coverage, checked wheel builds and the API reference |
| `api` | `apps/api` | FastAPI service in apps/api over the root package: a uv workspace member with a committed, drift-checked openapi.json, shipped as its own image |
| `rust` | `crates/core` | Rust core crate in a cargo workspace: rustfmt, clippy, cargo-machete, nextest, llvm-cov, cargo-deny and cargo-hack |
| `cli` | `crates/cli` | Rust command line over the core crate: clap, anyhow and tracing, with release archives and installers built by dist |
| `db` | `apps/api/migrations` | The API's database: SQLModel tables, Alembic migrations in apps/api/migrations checked against the models, and a Postgres compose service |
| `docs` | `docs` | Zensical documentation site published to GitHub Pages |
| `python-ext` | `crates/python-ext` | Python binding of the core crate: PyO3 built by maturin as an abi3 wheel, with committed pyo3-stub-gen stubs |
| `node` | `.` | Root pnpm workspace for the JavaScript packages: Node and pnpm pins, catalogs, oxlint and oxfmt |
| `wasm` | `crates/wasm` | WebAssembly binding of the core crate: wasm-bindgen built by wasm-pack, shrunk by wasm-opt within a size budget, published to npm |
| `web` | `apps/web` | Static web app (Next.js or Astro) in strict TypeScript: Vitest and Testing Library, Playwright with axe, size-limit, Lighthouse CI and TypeDoc, deployed to GitHub Pages under /app/ |

Key locations:

- `mise.toml`: settings, `[env]` and the verb registry. Tool pins live in `.config/mise/conf.d/`.
- `.mise/tasks/<block>/`: file tasks, such as `.mise/tasks/core/lint`.
- `.config/`: tool configuration (`rumdl.toml`, `yamllint.yaml`, `typos.toml`, `gitleaks.toml`, ...).
- `.github/`: workflows, issue forms, the PR template, `CODEOWNERS` and Dependabot.
- `docs/`: the documentation site, built with [Zensical](https://zensical.org).

## Coding Workflows

All commands are mise tasks. Root verbs fan out to every enabled block that implements them, so `mise run lint` runs `core:lint` and every other block's lint. Run one block's task directly with `mise run <block>:<verb>`, and list everything with `mise tasks`.

### Standard Verbs

| Verb | Description | Implemented by |
| :--- | :---------- | :------------- |
| `mise run setup` | Install tools, dependencies and git hooks. Never prompts | `core:setup`, `python:setup`, `api:setup`, `rust:setup`, `node:setup` |
| `mise run format` | Rewrite files (--check only reports) | `core:format`, `oci:format`, `python:format`, `rust:format`, `node:format` |
| `mise run lint` | Static checks that do not need types | `core:lint`, `oci:lint`, `python:lint`, `api:lint`, `rust:lint`, `db:lint`, `python-ext:lint`, `node:lint`, `wasm:lint` |
| `mise run types` | Type checking | `python:types`, `web:types` |
| `mise run security` | Secret, dependency, config and license scans | `core:security`, `oci:security`, `rust:security` |
| `mise run test-unit` | Unit tests | `python:test-unit`, `api:test-unit`, `rust:test-unit`, `python-ext:test-unit`, `wasm:test-unit`, `web:test-unit` |
| `mise run test-int` | Integration tests | `core:test-int`, `python:test-int`, `rust:test-int`, `db:test-int`, `docs:test-int`, `wasm:test-int` |
| `mise run test-e2e` | End-to-end tests against built artifacts | `oci:test-e2e`, `python:test-e2e`, `api:test-e2e`, `cli:test-e2e`, `db:test-e2e`, `web:test-e2e` |
| `mise run test-docs` | Code samples in the docs | `python:test-docs` |
| `mise run cov` | Coverage reports (lcov and Markdown) | `python:cov`, `rust:cov` |
| `mise run build` | Build artifacts and run package checks | `oci:build`, `python:build`, `api:build`, `rust:build`, `cli:build`, `docs:build`, `python-ext:build`, `wasm:build`, `web:build` |
| `mise run docs` | Build API reference for each block | `python:docs`, `web:docs` |
| `mise run compat` | API and minimum-version compatibility | `rust:compat` |
| `mise run check` | Format check, lint, types, unit tests, and derived files up to date | the verbs above |
| `mise run check:fast` | Format check, lint and types on changed files only | the verbs above |
| `mise run gen` | Regenerate derived files (`AGENTS.md`, `CODEOWNERS`, Dependabot, labels, ...) | `agents:gen`, `repo:gen` |

### Quality Assurance & Static Analysis

#### Code Formatting

- **Tools**: [rumdl](https://rumdl.dev) for Markdown, [yamlfmt](https://github.com/google/yamlfmt) for YAML, [taplo](https://taplo.tamasfe.dev/) for TOML and [shfmt](https://github.com/mvdan/sh) for shell scripts and shell file tasks.
- **Usage**: `mise run format` rewrites files in place; `mise run format --check` only reports. Pass file paths to limit the run: `mise run format README.md`.

#### Linting & Verification

- **Tools**: rumdl, [yamllint](https://yamllint.readthedocs.io/), taplo (schema validation), [ShellCheck](https://www.shellcheck.net/), [typos](https://github.com/crate-ci/typos), [actionlint](https://github.com/rhysd/actionlint) for workflows and [reuse](https://reuse.software) for SPDX license headers.
- **Usage**: `mise run lint`. Results print to the terminal and a non-zero exit fails CI.

#### Security & Vulnerability Auditing

- **Tools**: [gitleaks](https://github.com/gitleaks/gitleaks) (secrets), [OSV-Scanner](https://google.github.io/osv-scanner/) (dependencies), [Trivy](https://trivy.dev/) (configuration) and [zizmor](https://docs.zizmor.sh/) (workflows).
- **Usage**: `mise run security`. Set `SECURITY_OFFLINE=1` to skip the scanners that need the network. zizmor runs its online audits when `GH_TOKEN` is set.

### Testing Strategy & Suites

| Suite | Command | What it covers |
| :---- | :------ | :------------- |
| Unit | `mise run test-unit` | Isolated tests of single modules or functions |
| Integration | `mise run test-int` | Interactions between modules, plus a link check of every Markdown file with [lychee](https://lychee.cli.rs) (`LINKS_OFFLINE=1` checks local links only) |
| End-to-end | `mise run test-e2e` | Built artifacts and runnable examples |
| Coverage | `mise run cov` | Coverage reports in lcov and Markdown |

#### Test Pathways

Every test is tagged with one pathway, which sets how often CI runs it:

- **`smoke`**: fast, critical-path checks. Run on every pull request.
- **`sanity`**: detailed tests of core behavior and edge cases. Run on pushes to `main`.
- **`regression`**: deep tests and past bugs. Run nightly, weekly and before releases.

Running a suite without filters runs every pathway.

## Git Hooks

`mise run setup` installs git hooks with [prek](https://prek.j178.dev) from `.config/pre-commit.yaml`. On every commit they fix file hygiene issues, format the staged files, run `mise run check:fast` and scan the staged changes for secrets. Set `CORE_HOOKS=pre-commit` to use [pre-commit](https://pre-commit.com) instead; both read the same file.

## Updating from the Template

This repository was generated from [markurtz/template](https://github.com/markurtz/template). The answers used are recorded in `.copier-answers.yml`, and copier itself is pinned in `.config/mise/conf.d/core.toml`. A weekly workflow opens a `copier update` pull request; to do the same by hand:

```bash
mise run template:update            # latest release; conflicts stay as inline markers
mise run template:blocks --add docs # turn a block on or off at the current version
mise run check
```

Commit or stash local changes first. Files that start with a "Managed by markurtz/template" header come from the template; local edits to them are kept, but may conflict on update.

If this repository was created with GitHub's **Use this template**, run `mise run template:init` once to answer the questions for your project and replace the showcase files.

<!-- >>> template:demo -->
The package ships a small demo feature, text-stats (the `stats` command, `stats.py`, `sources.py`, their tests and `examples/text-stats/`), so every tool has real code to check from the first commit. When you are ready to replace it, run `mise run template:strip` (add `--dry-run` to preview). It deletes files marked `template:demo-file:`, removes the lines between `>>> template:demo` and `<<< template:demo` comments and lines that end in a `template:demo` comment, and refreshes the derived files. Later `copier update` runs keep the demo removed.
<!-- <<< template:demo -->

## Continuous Integration

The PR pipeline (`.github/workflows/pr.yml`) runs the same verbs as your machine. Its `ci-ok` job is the only required check and passes when every other job passes. The build stage runs `mise run python:build`, and the end-to-end stage tests that wheel rather than an editable install. To do the same locally:

```bash
mise run build
PYTHON_WHEEL=$(ls dist/*.whl) mise run test-e2e
```

## Container Image

The `Dockerfile` builds on [Docker Hardened Images](https://docs.docker.com/dhi/) from `dhi.io`: a `-dev` build stage installs the locked runtime dependencies and the wheel from `mise run python:build`, and the runtime stage has no shell and runs as the `nonroot` user. The build context is an allowlist (`.dockerignore`), so nothing else in the checkout reaches it.

```bash
docker login dhi.io      # once, with a Docker account
mise run oci:build       # this machine's platform; OCI_PLATFORMS=linux/amd64,linux/arm64 for both
mise run oci:test-e2e    # container-structure-test (.config/cst.yaml)
mise run oci:security    # trivy image scan
docker compose up        # compose.yaml plus compose.override.yaml, runs the image oci:build made
```

Without Docker, or without a `dhi.io` login, these tasks skip with a note, so `setup` and `check` still pass. In CI the build stage builds and tests an amd64 image on every PR (it needs `DHI_USERNAME` and `DHI_TOKEN` in the `dhi` environment, see `SECRETS.md`). `main.yml` pushes a multi-arch `ghcr.io/markurtz/template-polyglot:dev` and each release pushes `X.Y.Z`, `X.Y`, `X` and `latest`, all with an SBOM, provenance and a GitHub attestation.

## Releasing

Releases start from a tag `vX.Y.Z` on `main`:

1. Move the `[Unreleased]` entries in `CHANGELOG.md` into a `## [X.Y.Z]` section in a pull request, and merge it.
1. Run the `release-manual` workflow (Actions, then Run workflow) with the version. It checks the changelog section with `mise run release:verify` and tags `main` as the bots app. The `release-tags` ruleset lets only the bots app and admins create `v*` tags, so an admin can also push the tag by hand.

Pushing the tag starts `.github/workflows/release.yml`, which checks the tag with `mise run release:verify`, builds the assets with `mise run release:build` (every package, `THIRD_PARTY_LICENSES.txt`, the source archive, its SBOM and `SHA256SUMS`), waits for an owner's approval in the `release` environment, then publishes.

`release-pr.yml` will replace the manual step with a release pull request written from the Conventional Commits once gitversioned can write the changelog. It stays off until the repository variable `RELEASE_PR_ENABLED` is `true`.

The `pypi` job uploads the wheel and sdist to TestPyPI with trusted publishing, so no token is stored. Before the first release, add a trusted publisher on test.pypi.org for this repository, the workflow `release.yml` and the environment `pypi`.
