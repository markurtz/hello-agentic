<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# 04 Stack and Tooling

This document names every tool a render uses, grouped by block. For each tool it gives the category, where the tool is pinned, the config file it reads and the verb that runs it. It also lists the version matrices, the swaps and the environment switches. [03 Rendered Repo Specification](03-rendered-repo.md) says where each file lives. [05 CI/CD](05-ci-cd-release.md) says which CI job runs each verb.

## 1. Pinning Rules

| Rule | Requirement |
| :-- | :-- |
| One installer | mise installs every command-line tool. Nothing else needs to be installed except Docker (from Docker Desktop or the system), git and, for Rust, rustup. |
| Where pins live | Each block's command-line tools go in `.config/mise/conf.d/<block>.toml`, which is rendered from `blocks/<block>/tools.toml.jinja`. Language dependencies go in the language's own manifest and lockfile (`pyproject.toml` + `uv.lock`, `Cargo.toml` + `Cargo.lock`, `pnpm-workspace.yaml` catalog + `pnpm-lock.yaml`). |
| No double pins | A tool is pinned in one place only. If a tool is a uv group, a Cargo dependency or a pnpm catalog entry, it is never also a mise pin. |
| Lockfile | `.config/mise/mise.lock` records each tool's exact version, URL and checksum for `linux-x64`, `linux-arm64`, `macos-arm64` and `windows-x64`. The first render writes it with `mise lock`, and it is committed. |
| Exact versions | mise pins are exact versions. Python lower bounds use `>=x.y,<next-major` for pre-1.0 and fast-moving packages, and `>=x.y` for stable runtime dependencies. pnpm catalog entries are exact. Cargo workspace dependencies use caret versions. The one exception is `wasm-bindgen`, which is pinned `=` because it must match its CLI. |
| Ownership after render | The template writes a pin once. After that, Renovate owns it through its mise, pep621, cargo, npm, dockerfile and github-actions managers, and `copier update` never rewrites it. |
| Backends | `aqua`/core first, then `github:<owner>/<repo>` for release binaries, `pipx:` (run through uvx) for Python tools, and `npm:` for Node tools. A Python tool that needs a plugin uses `uvx_args = "--with ..."`. |
| Supply chain | pnpm uses `minimumReleaseAge: 10080` (7 days) and `strictDepBuilds: true`. Renovate uses the same 7-day `minimumReleaseAge`. |
| mise version | Root `mise.toml` sets `min_version = "2026.11.0"`. |

## 2. Version Matrices

The generator keeps the offered versions in `extensions/versions.py`. One answer drives every file that names a version.

| Constant | Value (0.6.x) | Used by |
| :-- | :-- | :-- |
| `PYTHON_VERSIONS` | 3.11, 3.12, 3.13, 3.14, 3.15 | `python_versions` choices. Also feeds `requires-python` (the minimum), classifiers, `.python-version` (the minimum), ruff `target-version`, and the CI matrix (all versions weekly, the minimum and maximum on PRs through `pr_matrix`) |
| `PYTHON_PRERELEASES` | none | Versions whose CI cells are allowed to fail |
| `NODE_LTS` | 26, 24 (newest first) | `node_lts` choices. Apps run on the first. Published packages are tested on every LTS line chosen |
| `NODE_RELEASES` | 26 → 26.13.1, 24 → 24.22.3 | The exact `node` pin in `conf.d/node.toml` |
| `RUST_STABLE` | 1.100.0 | The `rust-toolchain.toml` `channel` |
| `RUST_MSRV` | 1.98 (stable minus two) | `rust-version` in `[workspace.package]`, checked by `rust:compat` |
| Core interpreter | python 3.13 | The `python` pin in `conf.d/core.toml`, used by file tasks and pipx tools. It is separate from the project's Python |
| Container base | `dhi.io/python:<max>` / `-dev`, `dhi.io/uv:<minor>` | Docker Hardened Images for every Dockerfile. `dhi.io/postgres:<major>` for the db block |

## 3. Core Block (Every Render)

| Category | Tool | Pin | Config | Verb or task |
| :-- | :-- | :-- | :-- | :-- |
| Task runner, tools | mise | system install, `min_version` | `mise.toml`, `.config/mise/conf.d/*.toml`, `mise.lock` | all |
| Git hooks | prek (swap: pre-commit) | mise | `.pre-commit-config.yaml` | `hooks:install`, `hooks:run` |
| Markdown format and lint | rumdl (swap: mdformat with gfm and frontmatter plugins) | mise | `.config/rumdl.toml` | `core:format`, `core:lint` |
| YAML format | yamlfmt | mise | `.config/yamlfmt.yaml` | `core:format` |
| YAML lint | yamllint (`--strict`) | mise `pipx:` | `.config/yamllint.yaml` | `core:lint` |
| TOML format and lint | taplo | mise | `.config/taplo.toml` | `core:format`, `core:lint` |
| Shell format | shfmt | mise | `.editorconfig` | `core:format` |
| Shell lint | shellcheck (`--external-sources`) | mise | inline directives | `core:lint` |
| Spelling | typos | mise | `.config/typos.toml` | `core:lint` |
| Workflow lint | actionlint | mise | `.config/actionlint.yaml` | `core:lint` |
| Workflow security | zizmor (offline without `GH_TOKEN`) | mise | `.config/zizmor.yml` | `core:lint`, `core:security` |
| Action pin lock (opt-in) | gh-actions-lock | mise `github:` | `.github/workflows/actions.lock` | `repo:lock-actions`. `core:lint` verifies it only when the file exists |
| Agent file lint | agnix | mise `github:` | `.config/agnix.toml` | `agents:verify` |
| Licensing | reuse (`lint --lines`) | mise `pipx:` | `REUSE.toml` | `core:lint` |
| README standard | built-in file task | n/a | `.config/readme.toml` | `core:readme` (called by `core:lint`) |
| Links | lychee | mise | `.config/lychee.toml` | `core:lint` (offline), `core:test-int` (online unless `LINKS_OFFLINE=1`) |
| Secrets | gitleaks | mise | `.config/gitleaks.toml` | `core:security`, pre-commit hook (staged) |
| Dependency vulnerabilities | osv-scanner (every lockfile) | mise | `.config/osv-scanner.toml` | `core:security` |
| Config and IaC scan, image scan | trivy | mise | `.config/trivy.yaml` | `core:security` (config), `oci:security` (image) |
| SBOM | syft | mise | none | `release:build` |
| Versioning and release | gitversioned | mise `pipx:` (and a Python build requirement) | `pyproject.toml` / `CHANGELOG.md` | `release:*` |
| Template updates | copier with copier-template-extensions | mise `pipx:` with `uvx_args` | `.copier-answers.yml` | `hello-agentic:update`, `hello-agentic:blocks` |
| Python tool runner | uv | mise | none | pipx backend, `python:*` |
| Agent workflow compiler | gh-aw (only with `agent_workflows`) | mise `github:` | `.github/workflows/agent-*.md` | `agents:compile` |
| Generic file hygiene | pre-commit-hooks (large files over 1 MB, case conflict, shebangs, merge markers, symlinks, final newline, LF, trailing space) | `rev` frozen to a SHA in `.pre-commit-config.yaml` | same | `hooks:run` |

The pre-commit hook runs, in order: the generic hygiene hooks, then `mise run format`, then `mise run check:fast` and then `gitleaks git --pre-commit --staged`.

## 4. Docs Block

| Category | Tool | Pin | Config | Verb or task |
| :-- | :-- | :-- | :-- | :-- |
| Site generator | Zensical (0.1.x) | uv `docs` group when the python block is on, otherwise mise `pipx:zensical` | `zensical.toml` | `docs:build`, `docs:serve` |
| Python API pages | mkdocstrings-python | uv `docs` group | `zensical.toml` | `docs:build` |
| Versioned deploys | mike | uvx at run time | `gh-pages` branch | `docs:deploy` (`MIKE_SOURCE`) |
| Prose | Vale (warnings only) | mise | `.config/vale.ini`, `.config/vale/styles/` | `docs:prose` |
| Site links | lychee | core pin | `.config/lychee.toml` | `docs:links` (offline), `docs:links-external` (weekly; only 404 and 410 fail; 7-day cache) |
| PR previews | built-in file tasks | n/a | `PAGES_DIR` | `docs:preview`, `docs:prune` |

## 5. Python Block

### 5.1 Tools

| Category | Tool | Pin | Config | Verb or task |
| :-- | :-- | :-- | :-- | :-- |
| Env and lock | uv (workspace: the root package plus every Python package under `packages/`, `apps/api`, `crates/python-ext`) | core mise pin | `pyproject.toml` `[tool.uv]`, `uv.lock` | `python:setup` |
| Build backend | hatchling with the gitversioned build hook (writes a gitignored `version.py`) | `build-system.requires` | `[tool.hatch.*]` | `python:build` |
| Format | ruff format plus isort rules | uv `lint` group | `[tool.ruff]` | `python:format` |
| Lint | ruff (security rules included) | uv `lint` group | `[tool.ruff.lint]` | `python:lint` |
| pyproject validation | validate-pyproject (with packaging) | mise `pipx:` | none | `python:lint` |
| Types | ty (swap: mypy strict) | uv `lint` group | `[tool.ty]`, `[tool.mypy]` | `python:types` |
| Tests | pytest with `-n auto --strict-markers --strict-config -ra` and `xfail_strict` | uv `test` group | `[tool.pytest.ini_options]` | `python:test-*` |
| Test plugins | pytest-asyncio, pytest-cov, pytest-mock, pytest-xdist, pytest-rerunfailures (opt-in per test only), respx, httpx2, hypothesis (ci and dev profiles), sybil | uv `test` group | `tests/conftest.py` | `python:test-*`, `python:test-docs` |
| Coverage | coverage.py (branch, `fail_under = 80`), diff-cover for changed lines (`COVERAGE_BASE`) | uv `test` group | `[tool.coverage]` | `python:cov`, `core:coverage-baseline` |
| Wheel checks | twine check, check-wheel-contents, pydistcheck | mise `pipx:` | none | `python:build` |
| License notices | pip-licenses | mise `pipx:` | none | `release:notices` |
| CLI reference | built-in file task (Typer) | n/a | none | `python:docs` |

### 5.2 Dependency Groups

| Group | Contents |
| :-- | :-- |
| `test` | pytest, pytest-asyncio, pytest-cov, diff-cover, pytest-mock, pytest-rerunfailures, pytest-xdist, respx, httpx2, sybil, hypothesis |
| `lint` | ruff, ty. mypy is present but commented out, ready for the swap |
| `docs` | zensical, mkdocstrings-python |
| `notebooks` | marimo, altair (only with the notebooks block) |
| `dev` | includes every group above. `python:setup` installs all extras and groups for every workspace member |

### 5.3 Root Package Runtime Defaults

These defaults apply only to the root Python package, never to packages under `packages/`.

| Dependency | Purpose |
| :-- | :-- |
| httpx | HTTP client, mocked with respx in tests |
| pydantic | Data models |
| pydantic-settings | One `BaseSettings` class with an env prefix taken from the package name (`<PKG>_LOG_LEVEL`, ...) |
| rich | CLI output and the `RichHandler` log handler |
| typer | The CLI in `__main__.py`, exposed as the `<name>` script |
| Extra `opentelemetry` | opentelemetry-api, opentelemetry-sdk, opentelemetry-instrumentation-logging |
| Extra `fast` | The `<name>-core` PyO3 binding (only with python-ext) |

Logging uses the standard library `logging` module everywhere. loguru is not used.

## 6. oci Block

| Category | Tool | Pin | Config | Verb or task |
| :-- | :-- | :-- | :-- | :-- |
| Build | Docker buildx (SBOM and provenance attestations, `OCI_PLATFORMS`) | system | `Dockerfile`, `.dockerignore` | `oci:build` |
| Dockerfile lint | hadolint | mise | `.config/hadolint.yaml` | `oci:lint` |
| Compose format and lint | dclint (from npm, because its binaries are musl only) | mise `npm:` (adds `node` when the node block is off) | `.config/dclint.yaml` | `oci:format`, `oci:lint` |
| Image tests | container-structure-test | mise | `.config/cst.yaml` | `oci:test-e2e` |
| Image scan | trivy (`image`) | core pin | `.config/trivy.yaml` | `oci:security` |
| Base images | Docker Hardened Images, a multi-stage uv build to a non-root runtime | Renovate dockerfile manager | `Dockerfile` | n/a |

## 7. Rust Blocks

### 7.1 rust

| Category | Tool | Pin | Config | Verb or task |
| :-- | :-- | :-- | :-- | :-- |
| Toolchain | rustup with rustfmt, clippy, llvm-tools-preview (adds `wasm32-unknown-unknown` with wasm) | `rust-toolchain.toml` (exact stable) | same | `rust:setup` |
| Format | rustfmt (defaults; edition from `Cargo.toml`) | toolchain | none | `rust:format` |
| Lint | clippy (pedantic, warnings fail) and cargo-machete (unused dependencies) | toolchain, mise `github:` | `[workspace.lints]` | `rust:lint` |
| Tests | cargo-nextest | mise | `.config/nextest.toml` | `rust:test-unit`, `rust:test-int` |
| Property tests, benchmarks | proptest, criterion | workspace dependencies | per crate | `rust:test-*`, `rust:bench` |
| Coverage | cargo-llvm-cov | mise `github:` | none | `rust:cov` |
| MSRV | cargo-hack (`--rust-version`) | mise `github:` | `rust-version` | `rust:compat` |
| Supply chain | cargo-deny (advisories, licenses, bans, sources) | mise | `deny.toml` | `rust:security` |
| SemVer | cargo-semver-checks | mise `github:` | none | `rust:semver` (release PRs) |
| License notices | cargo-about | mise `github:` | `.config/about.toml`, `.config/about.hbs` | `release:notices` |
| API docs | rustdoc to `docs/api/rust/` | toolchain | none | `rust:docs` |
| Fuzzing (only with `fuzzing`) | cargo-fuzz on nightly, Linux only | mise `github:` with `os = ["linux"]` | `crates/core/fuzz/` | `rust:fuzz` (`FUZZ_SECONDS`) |
| Lints | `unsafe_code = "forbid"`, `missing_docs = "warn"`, clippy `pedantic` (with `module_name_repetitions` allowed) | `Cargo.toml` | same | n/a |
| Release profile | `lto = "thin"`, `codegen-units = 1`. A `dist` profile inherits it and adds `strip` | `Cargo.toml` | same | n/a |

### 7.2 cli, python-ext and wasm

| Block | Tool | Pin | Purpose | Verb or task |
| :-- | :-- | :-- | :-- | :-- |
| cli | cargo-dist | mise (`cargo-dist-version` in `[workspace.metadata.dist]`) | Release archives for five targets (macOS arm64 and x64, Linux arm64 and x64 gnu, Windows x64 msvc), shell and PowerShell installers, a Homebrew formula when it is on | `cli:build`, `cli:test-e2e` |
| cli | clap (derive), anyhow, tracing, tracing-subscriber | workspace dependencies | The binary | n/a |
| python-ext | maturin | mise `github:` (release wheels). The editable build uses the maturin in the crate's `pyproject.toml` | abi3 wheels (`abi3-py<min>`) | `python-ext:build` |
| python-ext | abi3audit | mise `pipx:` | Checks the wheel uses only the stable ABI | `python-ext:build` |
| python-ext | pyo3, pyo3-stub-gen | workspace dependencies | Binding and committed `.pyi` stubs | `python-ext:stubs`, `python-ext:lint` |
| wasm | wasm-pack, wasm-bindgen CLI (must equal the crate version exactly), binaryen `wasm-opt` | mise `github:` | npm package built with `npm pack` into `dist/`, within `WASM_SIZE_BUDGET` | `wasm:build`, `wasm:lint` |
| wasm | wasm-bindgen-test (Node and headless Chrome via `CHROMEDRIVER`), Vitest browser mode with Playwright | workspace dependency, pnpm catalog | Tests | `wasm:test-unit`, `wasm:test-int` |

## 8. Node Blocks

### 8.1 node (internal)

The node block turns on with web, wasm, contract or desktop. It owns the pnpm workspace.

| Category | Tool | Pin | Config | Verb or task |
| :-- | :-- | :-- | :-- | :-- |
| Runtime | node | mise (`NODE_RELEASES[first LTS]`) | `conf.d/node.toml` | all |
| Package manager | pnpm (one workspace, one lockfile, one catalog) | mise | `pnpm-workspace.yaml`, `pnpm-lock.yaml` | `node:setup` |
| Publisher | npm 11.15 or later (staged publishing, allow-git) | mise `npm:npm` | none | `release:publish` path |
| Format | oxfmt (swap: Prettier) | pnpm catalog | `.config/oxfmtrc.json` | `node:format` |
| Lint | oxlint (warnings fail) | pnpm catalog | `.config/oxlintrc.json` | `node:lint` |
| Types | TypeScript 6 (strict). It is the last JavaScript-API line, which TypeDoc and `astro check` need | pnpm catalog | per-package `tsconfig.json` | `*:types` |

Workspace members: `crates/wasm`, `apps/web`, `packages/client`, `apps/desktop`, `examples/*/ts`, `examples/*/web`. Packages depend on `catalog:`, and internal packages on `workspace:*`.

### 8.2 web, contract and desktop

| Block | Category | Tool | Verb or task |
| :-- | :-- | :-- | :-- |
| web | Framework | `web_framework` answer: `next` (default; Next.js 16 static export to `out/`, React 19) or `astro` (Astro 7 static build with `@astrojs/react` islands, checked by `@astrojs/check`) | `web:build`, `web:serve` |
| web | Unit and component tests | Vitest, jsdom, Testing Library (react, dom, jest-dom, user-event), MSW blocking real requests | `web:test-unit` |
| web | Browser tests | Playwright with `@axe-core/playwright`, run against a live API (`WEB_E2E_API_PORT`) | `web:test-e2e` |
| web | Budgets | size-limit (`@size-limit/file`, 200 kB of JavaScript), Lighthouse CI (`@lhci/cli`, `lighthouserc.json`) | `web:build`, CI |
| web | API docs | TypeDoc to `docs/api/ts/` | `web:docs` |
| web | Deploy | Built-in file tasks to `app/` on `gh-pages`, with PR previews at `/pr-<n>/app/` | `web:deploy`, `web:preview` |
| contract | Client generator | `@hey-api/openapi-ts` from `apps/api/openapi.json` to `packages/client/src/generated/` | `contract:gen`, `contract:build` |
| contract | Tests and types | Vitest with MSW, and tsc in strict mode | `contract:test-unit`, `contract:types` |
| desktop | Shell | Tauri 2 (`@tauri-apps/cli` in the catalog, tauri crates in `apps/desktop/src-tauri/Cargo.lock`) | `desktop:serve`, `desktop:build` (`DESKTOP_BUNDLES`) |
| desktop | Rust checks | rustfmt, clippy pedantic, cargo test, cargo-deny on the desktop crate (its own lockfile) | `desktop:format`, `desktop:lint`, `desktop:test-unit`, `desktop:security` |

The web stack is deliberately small. It does not include Tailwind, shadcn/ui, TanStack or tsdown, and there is no shared `packages/tsconfig`.

## 9. Python App Blocks

| Block | Tools (locked in `uv.lock`) | Verb or task |
| :-- | :-- | :-- |
| api | FastAPI, uvicorn. The image builds with the oci tools from `apps/api/Dockerfile` | `api:serve` (`API_HOST`, `API_PORT`), `api:openapi` (`--check`), `api:lint` (hadolint plus schema drift), `api:test-unit` (TestClient over httpx2), `api:build`, `api:test-e2e` (`API_IMAGE`) |
| db | SQLModel, Alembic, psycopg (binary). Postgres runs from `dhi.io/postgres` in `compose.yaml` | `db:revision`, `db:upgrade` (`DATABASE_URL`), `db:lint` (`alembic check` on SQLite), `db:test-int` (up, down, up on SQLite), `db:test-e2e` (Postgres container, `DB_IMAGE`) |
| notebooks | marimo, altair (the `notebooks` group) | `notebooks:serve`, `notebooks:lint` (`marimo check`), `notebooks:test-int` (headless run) |

## 10. Verb Registry

The root `mise.toml` defines the verbs. Each verb fans out to the `<block>:<verb>` tasks of the enabled blocks through `depends`. The exception is `format`, which runs its block tasks one after another so that two formatters never write the same file at once. A block implements only the verbs that make sense for it.

| Verb | Blocks that implement it (polyglot render) | Notes |
| :-- | :-- | :-- |
| `setup` | core, python, api, rust, node, contract | Never prompts. Installs tools, dependencies, hooks and agent links |
| `format` | core, oci, python, rust, node, desktop | `--check` reports only. Takes optional file arguments |
| `lint` | core, oci, python, api, rust, node, db, desktop, notebooks, python-ext, wasm | No type information needed |
| `types` | python, contract, web | |
| `security` | core, oci, rust, desktop | `SECURITY_OFFLINE=1` skips the online scanners |
| `test-unit` | python, api, rust, contract, web, desktop, python-ext, wasm | |
| `test-int` | core, python, rust, db, docs, notebooks, wasm | |
| `test-e2e` | core, oci, python, api, cli, db, web | Runs against built artifacts |
| `test-docs` | python | Sybil |
| `cov` | python, rust | Writes lcov and Markdown to `coverage/` |
| `build` | oci, python, api, rust, cli, contract, web, desktop, docs, python-ext, wasm | |
| `docs` | python, rust, web | API reference |
| `compat` | rust | |
| `check` | composite | `format --check`, `lint`, `types`, `test-unit`, `gen --check` |
| `check:fast` | composite | `format --check`, `lint` and `types` in parallel with `CHANGED_ONLY=1` |
| `gen` | composite | `examples:gen`, `agents:gen`, `agents:compile`, `repo:gen` in that order. `--check` fails on drift |
| `hooks` | core | Same as `hooks:install` |

Other task groups that are not verbs: `agents:*`, `docs:*`, `examples:gen`, `example`, `test-examples`, `release:*`, `repo:*` and `template:*`. [08 Generator Engineering](08-generator-engineering.md) and [05 CI/CD](05-ci-cd-release.md) describe them.

### 10.1 Task Implementation Rules

| Rule | Requirement |
| :-- | :-- |
| Inline or file | A task of three lines or fewer is inline in `mise.toml` (`.config/mise/conf.d/` holds only pins). Longer tasks are file tasks in `.mise/tasks/<group>/<name>`. |
| Languages | File tasks are bash 3.2 compatible (macOS default) with `set -euo pipefail`, or PEP 723 Python scripts with only the standard library. Helpers start with `_` (`_lib.sh`, `_examples.py`) and are not tasks. |
| Arguments | Flags and arguments are declared with mise `usage`. Variadic file arguments are split back with `eval "set -- ${usage_files:-}"`. |
| Output | Every task begins with a one-line `description` written as an imperative sentence. `core_run "<label>" <cmd>` prints a label and keeps going so that one run reports every failure. |
| Exit status | Non-zero on any failure. `--check` modes never write files. |
| Portability | Tasks run on Linux, macOS and Windows (Git Bash). A tool that is not available on a platform is skipped with a message, never silently. |

## 11. Swaps and Environment Switches

A swap replaces a pre-1.0 tool with a stable fallback through the same verb. Swaps are commented out in `mise.toml` `[env]` and documented in `.env.example`.

| Variable | Default | Alternatives | Effect |
| :-- | :-- | :-- | :-- |
| `CORE_HOOKS` | `prek` | `pre-commit` | Git hook runner |
| `CORE_MARKDOWN` | `rumdl` | `mdformat` | Markdown formatter |
| `PYTHON_TYPES` | `ty` | `mypy` | Type checker. The mypy line in the `lint` group must be uncommented too |
| `NODE_FORMAT` | `oxfmt` | `prettier` | JavaScript and TypeScript formatter. Prettier must be added to the root devDependencies |

| Switch | Effect |
| :-- | :-- |
| `CHANGED_ONLY=1`, `CHANGED_BASE` | Limits format, lint and types to files changed since the base (default `origin/main`) |
| `SECURITY_OFFLINE=1` | Skips osv-scanner, trivy and cargo-deny advisories, and runs zizmor offline |
| `LINKS_OFFLINE=1` | lychee checks local links only |
| `GH_TOKEN` | zizmor online audits, the gh CLI and release tasks |
| `OCI_IMAGE`, `OCI_PLATFORMS`, `API_IMAGE`, `DB_IMAGE` | Image names and platforms |
| `PYTHON_WHEEL` | `python:test-e2e` installs this wheel instead of the source |
| `COVERAGE_BASE` | `python:cov` adds coverage of lines changed since that ref |
| `WASM_SIZE_BUDGET` | Largest `.wasm` in bytes that `wasm:build` accepts |
| `DESKTOP_BUNDLES` | Installer formats for `desktop:build` |
| `FUZZ_SECONDS` | Seconds per fuzz target (default 60) |
| `API_HOST`, `API_PORT`, `API_CORS_ORIGINS`, `DATABASE_URL` | API and database runtime settings |
| `PAGES_DIR`, `MIKE_SOURCE` | Where the docs and web deploy tasks stage `gh-pages` |
| `PYO3_PYTHON` | Set in `mise.toml` (python-ext) to `.venv`'s interpreter so pyo3 never builds against whichever Python comes first on PATH |
| `<PKG>_LOG_LEVEL`, `<PKG>_OPENTELEMETRY` | The root package's settings |

mise loads `.env` (gitignored) for every task through `_.file = ".env"`. CI sets the same keys from `vars.*` and `secrets.*`.
