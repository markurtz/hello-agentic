<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# 03 Rendered Repo Specification

This document defines the structure of a rendered repo: where things go, what each size contains, and what the important files must say. The complete per-file list, with the condition that renders each file, is the appendix [03a File Catalogue](03a-file-catalogue.md). Tools and verbs are in [04](04-stack.md), workflows in [05](05-ci-cd-release.md), agent files in [06](06-agent-layer.md) and the docs site in [07](07-docs-site.md).

## 1. Placement Rules

1. The primary block sits at the root exactly as its own scaffolder would lay it out. Outside polyglot, the primary is Python (python size) or nothing (general size).

2. Other blocks go in the folder their community expects:

   | Folder | Holds | Blocks |
   | :-- | :-- | :-- |
   | `crates/<block>/` | Rust crates | `rust` (as `crates/core`), `cli`, `python-ext`, `wasm` |
   | `apps/<block>/` | Deployable things | `web`, `api`, `desktop` |
   | `packages/<block>/` | Libraries | `contract` (as `packages/client`) |
   | `notebooks/` | marimo notebooks | `notebooks` |
   | `apps/api/migrations/` | Alembic migrations | `db` |

3. Each package keeps its native layout inside its folder.

4. One workspace and one lockfile per language, at the root: `pyproject.toml` + `uv.lock`, `Cargo.toml` + `Cargo.lock`, `package.json` + `pnpm-workspace.yaml` + `pnpm-lock.yaml`. The desktop app's Tauri crate is its own Cargo workspace with its own `Cargo.lock`.

5. A language that is present but not primary gets a root manifest that anchors the workspace without shipping anything: a virtual Cargo manifest, or a private `package.json`.

6. Only enabled blocks render. There is no empty folder, no config for an unused tool, no job for a missing block and no task for a missing verb.

7. A block's name is identical everywhere: folder, verb prefix, label `block:<name>`, commit scope, CODEOWNERS entry and filter key.

8. Tool configs live in `.config/` unless the tool or its community expects them elsewhere (Rust's `rustfmt.toml`, `rust-toolchain.toml`, `deny.toml`; `zensical.toml`; `Dockerfile`; `compose*.yaml`; `.editorconfig`; `.pre-commit-config.yaml`). Each mise task passes the config path to tools that do not look in `.config/` themselves.

9. Never ship a Makefile, justfile, `.nvmrc`, `.node-version`, `.tool-versions`, `scripts/` folder, AUTHORS, CONTRIBUTORS or `.mailmap`.

## 2. Trees per Size

### 2.1 Every Size (core)

The `minimal` example (general size, no blocks) is exactly this set.

```text
<name>/
├─ README.md  CONTRIBUTING.md  DEVELOPING.md  CODE_OF_CONDUCT.md  SECURITY.md  SUPPORT.md
├─ GOVERNANCE.md  MAINTAINERS.md  AI_POLICY.md  ACCESSIBILITY.md  CHANGELOG.md  SECRETS.md
├─ AGENTS.md  CLAUDE.md  GEMINI.md            # agent instructions (06)
├─ LICENSE  NOTICE  LICENSES/{Apache-2.0,CC-BY-SA-4.0}.txt  REUSE.toml
├─ CITATION.cff  codemeta.json  publiccode.yml
├─ mise.toml                                 # settings, [env], verb registry
├─ .copier-answers.yml  .editorconfig  .env.example  .gitattributes  .gitignore
├─ .git-blame-ignore-revs  .git_archival.txt  .pre-commit-config.yaml
├─ .config/
│  ├─ mise/conf.d/core.toml                  # tool pins, one file per block
│  ├─ blocks.toml  agents.toml  community.toml  readme.toml   # inputs of mise run gen
│  └─ actionlint.yaml  agnix.toml  gitleaks.toml  lychee.toml  osv-scanner.toml  rumdl.toml
│     taplo.toml  trivy.yaml  typos.toml  yamlfmt.yaml  yamllint.yaml  zizmor.yml
├─ .mise/tasks/{agents,core,examples,release,repo,template}/ + example, test-examples
├─ .github/
│  ├─ workflows/                             # 05: pr, ci, main, nightly, weekly, release*, ...
│  ├─ actions/{setup,pr-info,ci-failure}/action.yml
│  ├─ ISSUE_TEMPLATE/{bug_report,feature_request,question,agent-task,config}.yml
│  ├─ PULL_REQUEST_TEMPLATE.md  VULNERABILITY_REPORT.yml  settings.toml
│  ├─ CODEOWNERS  filters.yml  labeler.yml  renovate.json5  security-insights.yml   # derived
│  ├─ copilot-instructions.md  hooks/agents.json                                   # derived (Copilot)
│  └─ FUNDING.yml                            # only with the funding answer
├─ .agents/{hooks.json, hooks/*.py, skills/<skill>/SKILL.md}
├─ .claude/{settings.json, skills -> ../.agents/skills}  .codex/  .cursor/  .gemini/
├─ .devcontainer/devcontainer.json  .vscode/{extensions,settings}.json
└─ examples/{README.md, CONTRIBUTING.md, manifest.toml}
```

### 2.2 General Size

Core plus, by default, the docs block:

```text
├─ zensical.toml
├─ docs/                     # 07: index, getting-started, guides, concepts, reference, project, community, use-with-ai
├─ .config/vale.ini  .config/vale/styles/config/vocabularies/Project/accept.txt
├─ .config/mise/conf.d/docs.toml
└─ .mise/tasks/docs/{gen,preview,prune,_pages.sh}
```

The `oci` block may be added (a root image without language code). No `pyproject.toml`, `Cargo.toml` or `package.json` renders in the general size; the docs tools come from mise pins.

### 2.3 Python Size

General plus the python and oci blocks (both on by default; notebooks offered):

```text
├─ pyproject.toml  uv.lock  .python-version  conftest.py
├─ src/<pkg>/{__init__.py, __main__.py, settings.py, py.typed}   # + demo: stats.py, sources.py
├─ tests/{README.md, conftest.py, unit/, integration/, e2e/}
├─ Dockerfile  .dockerignore  compose.yaml  compose.override.yaml  compose.deploy.yaml
├─ .config/{cst.yaml, dclint.yaml, hadolint.yaml}
├─ .config/mise/conf.d/{python,oci}.toml
├─ .mise/tasks/python/{docs,format,lint}  .mise/tasks/core/coverage-baseline  .mise/tasks/hello-agentic/strip
├─ examples/<topic>/...      # demo topics: text-stats, top-words, compare-texts, cli-stats, url-stats, served-text
├─ examples/compose.yaml     # services the examples start
└─ docs/.scripts/griffe_code_blocks.py  docs/getting-started/installation.md  + demo pages
```

### 2.4 Polyglot Size, Python Primary

Python size plus every other block:

```text
├─ Cargo.toml  Cargo.lock  rust-toolchain.toml  deny.toml          # virtual workspace
├─ crates/
│  ├─ core/        Cargo.toml, src/lib.rs, tests/, benches/ (benchmarks), fuzz/ (fuzzing), README.md, LICENSE, NOTICE
│  ├─ cli/         Cargo.toml, src/main.rs, tests/cli.rs
│  ├─ python-ext/  Cargo.toml, pyproject.toml (maturin), src/lib.rs, src/bin/stub_gen.rs,
│  │               python/<pkg>_core/{__init__.py, py.typed, _native/__init__.pyi}, tests/
│  └─ wasm/        Cargo.toml, package.json, src/lib.rs, tests/{web.rs, package.test.ts}, vitest.config.ts
├─ package.json  pnpm-workspace.yaml  pnpm-lock.yaml  .npmrc                # private workspace root
├─ apps/
│  ├─ web/         package.json, next.config.ts | astro.config.mjs, src/{app,components,lib}, tests/, e2e/,
│  │               playwright.config.ts, vitest.config.ts, lighthouserc.json, typedoc.json, tsconfig.json
│  ├─ api/         pyproject.toml, Dockerfile, openapi.json, alembic.ini, src/<pkg>_api/, migrations/, tests/
│  └─ desktop/     package.json, src-tauri/{Cargo.toml, Cargo.lock, tauri.conf.json, build.rs,
│                  capabilities/default.json, icons/, src/{lib.rs, main.rs}}
├─ packages/client/  package.json, openapi-ts.config.ts, src/index.ts (+ generated/, never committed), tests/
├─ notebooks/      explore.py, stats.py, README.md
├─ .config/{about.toml, about.hbs, nextest.toml, oxfmtrc.json, oxlintrc.json}
└─ <block>/AGENTS.md  for every package folder (crates/*, apps/*, packages/*, notebooks, apps/api/migrations)
```

Package READMEs and copies of `LICENSE` and `NOTICE` sit in each publishable crate folder, because cargo, maturin and npm package only files inside the crate.

### 2.5 Rust-First Root (Polyglot, `primary: rust`)

| Difference from 2.4 | Detail |
| :-- | :-- |
| Root crate | `Cargo.toml` is `[package] <name>` plus `[workspace]`; `src/lib.rs` at the root is the core; `tests/`, `benches/`, `fuzz/` at the root |
| CLI crate | `crates/cli`, package `<name>-cli`, binary `<name>` |
| No Python | The python, python-ext, api, db, contract, notebooks and oci blocks are not offered in this release |
| Examples | Root `examples/` still holds cross-surface examples; single-crate examples are `[[example]]` entries in the root `Cargo.toml` pointing into `examples/<topic>/` |

### 2.6 Web-First Root (Polyglot, `primary: web`)

| Difference from 2.4 | Detail |
| :-- | :-- |
| Root app | The root `package.json` is the app and the pnpm workspace root; `src/`, `public/`, framework config, `tsconfig.json`, `tests/`, `e2e/` at the root |
| No `apps/web` | Desktop still lives in `apps/desktop` |
| Rust | A virtual workspace over `crates/` when rust is on |
| No Python | As 2.5 |

## 3. Root Files

| File | Must contain |
| :-- | :-- |
| `README.md` | The README standard ([§3.1](#31-readme)) |
| `CONTRIBUTING.md` | What is accepted and not accepted; code of conduct and security pointers; ways to contribute; finding a task; talking to maintainers; first-response promise (`response_days`, generated); setup block; making the change; commit scopes (generated); DCO sign-off; PR lifecycle and stale policy (generated); license of contributions; optional stacked PRs |
| `DEVELOPING.md` | Prerequisites (generated); setup (local, dev container, cloud agents); everyday verbs (generated table with implementing blocks); repository layout (generated block table); environment keys (generated from `.env.example`); quality checks; testing tiers and intent markers; examples; docs; CI job-to-command map (generated); dependency policy; git hooks; updating from the template; demo note (demo region); container image (oci); releasing; troubleshooting; package notes (generated) |
| `CODE_OF_CONDUCT.md` | Contributor Covenant 3.0 verbatim, with the `conduct_contact` address (or private reports to maintainers when empty) |
| `SECURITY.md` | Supported versions (generated); reporting through GitHub private vulnerability reporting, with `security_contact` as fallback only when set (generated); timeline: acknowledge in `ack_days`, triage in 14 days, fix targets by severity, disclose at `disclosure_days` or on fix (generated); scope; safe harbour; verifying releases; how the repo stays secure (maintainer account hygiene, SLSA Build L2); threat model; policy owner and yearly review date (generated) |
| `SUPPORT.md` | Security pointer; where to find help (docs, Discussions when on, issues); opening a new issue; commercial support |
| `GOVERNANCE.md` | Model (`governance_model`: one lead or council); contributor ladder; adding, removing and emeritus maintainers; security response; releases; changing the document |
| `MAINTAINERS.md` | Current and emeritus maintainers with areas and access to sensitive resources (generated from `.config/community.toml`) |
| `AI_POLICY.md` | Nine parts: stance (allow with responsibility); disclose AI use (`Assisted-by:` trailer); a person is responsible; issues, comments and security reports; agents in this repo (generated from `.config/agents.toml`); good first issues are for people; what is not accepted; exceptions; prompt injection is abuse; copyright; reporting problems. No maintainer exemption |
| `ACCESSIBILITY.md` | Commitment, known limitations, how to report a barrier. Every size |
| `CHANGELOG.md` | Header note that entries come from PR titles and the release PR acts as Unreleased; `## [Unreleased]` with scope sections; Keep a Changelog types plus Deprecated; a **Migrations** heading per release when renders must act |
| `SECRETS.md` | Generated, values never: every secret and variable with environment, user, how to create it, optional flag; a bootstrap checklist (npm 2FA and no tokens, crates.io trusted publishing, revoke legacy tokens) |
| `CITATION.cff` | Software citation; optional `preferred-citation` from the answer; `version` and `date-released` stamped at release |
| `codemeta.json`, `publiccode.yml` | Generated from CITATION.cff and the answers (CodeMeta 3.0, publiccode 0.4) |
| `LICENSE`, `LICENSES/` | Apache-2.0 text; `LICENSES/` holds every license REUSE references (Apache-2.0, CC-BY-SA-4.0 for the Code of Conduct) |
| `NOTICE` | Copyright line for `license_holder` and `year`; generated "Third-party components" section listing every package in the lockfiles |
| `REUSE.toml` | Annotations for files that cannot carry a header: lockfiles, JSON, images, generated folders, caches |
| `ROADMAP.md`, `ADOPTERS.md` | Only with `roadmap: true`; written once |
| `.copier-answers.yml` | Written by copier; never edited by hand |
| `.editorconfig` | UTF-8, LF, final newline, trimmed whitespace, 2-space default with language overrides |
| `.env.example` | Every key any task reads, grouped by block, commented, all commented out; `.env` is gitignored and loaded by mise |
| `.gitattributes` | `* text=auto eol=lf`; binary types; `linguist-generated` on lockfiles, `.pyi`, SECRETS.md, llms*.txt, the answers file, codemeta, publiccode, security-insights, blocks.toml, `*.lock.yml`; `export-subst` on `.git_archival.txt`; `export-ignore` on `.github`, agent folders, `.devcontainer`, `.vscode`, `tests`; `linguist-documentation` on `docs/**` |
| `.gitignore` | Sectioned: operating systems; IDEs, editors and AI assistants (shared settings stay committed); environments and secrets; logs, caches, coverage; languages and package managers; build outputs; then a `>>> repo:gen >>>` region with every enabled block's `ignore` list |
| `.git-blame-ignore-revs` | Formatting commits for blame; written once; `core:setup` sets `blame.ignoreRevsFile` |
| `.git_archival.txt` | `git archive` substitution so versions resolve from source archives |
| `.pre-commit-config.yaml` | Hooks run by prek (or pre-commit): file hygiene, format of staged files, `mise run check:fast`, secret scan |
| `mise.toml` | `min_version`; `[settings] lockfile_platforms`; `[env]` with `_.file = ".env"` and commented swaps; root verbs; `check`, `check:fast`, `gen`; every block's inline tasks |

### 3.1 README

Sections in this order. Managed sections sit between `<!-- >>> hello-agentic:<id> -->` and `<!-- <<< hello-agentic:<id> -->` and are rewritten by `repo:gen` from `.config/readme.toml`, the manifests and CITATION.cff. User sections are never rewritten.

| # | Section | Kind | When | Content |
| :-: | :-- | :-- | :-- | :-- |
| 0 | SPDX header | first lines | always | Two-line SPDX HTML comment |
| 1 | `header` | managed | always | Centered title (or `<picture>` logo with a light fallback) and the tagline, which must equal the manifests' description |
| 2 | `badges` | managed | always | Up to three rows (package, quality, community): registry or Release, CI, OpenSSF Scorecard, OpenSSF Best Practices (only with `bestpractices_id`), Agent-ready, License, REUSE |
| 3 | `links` | managed | always | Documentation, Examples, Changelog, Roadmap, Issues, Discussions (only when on) |
| 4 | `status` | managed | below 1.0 | One `> [!NOTE]` line |
| 5 | Overview | user | always | Two or three sentences |
| 6 | `demo` | managed | python, rust, cli, web | A tested 10 to 30 line sample |
| 7 | Why use it | user | always | Three to six checkable bullets |
| 8 | Comparisons | user | always | A small table and a "when not to use it" line |
| 9 | `install` | managed | a published block | Requirements line, then one block per enabled channel (uv/pip, cargo, pnpm/npm, docker, release downloads) |
| 10 | `packages` | managed | more than one package | Package, path, registry and docs table |
| 11 | `docs` | managed | always | Three to five deep links, plus llms.txt |
| 12 | `contributing` | managed | always | CONTRIBUTING and DEVELOPING links, setup block, DCO, AGENTS.md and AI_POLICY.md, Code of Conduct |
| 13 | `support` | managed | always | SUPPORT, SECURITY, private vulnerability reporting |
| 14 | `license` | managed | always | LICENSE, NOTICE, REUSE note, third-party licenses |
| 15 | `citation` | managed | always | BibTeX generated from CITATION.cff |

Rules: no hand-written table of contents; 120 to 220 rendered lines; warn past 300 lines or 9 badges (`core:readme`). Published package READMEs (`crates/*`, `packages/client`) use absolute URLs only, no Mermaid, math, inline SVG or `style`, and follow the package layout: name and description, badge row, role with a back-link, install, a tested sample, links, `## Development` with the package's verbs, license line.

## 4. `.config/`

| File | Holds |
| :-- | :-- |
| `mise/conf.d/<block>.toml` | The block's tool pins. Written once (`_skip_if_exists`); Renovate's mise manager updates them |
| `mise/mise.lock` | Tool lockfile for four platforms; written by the first render's `mise lock` |
| `blocks.toml` | The enabled blocks' resolved block.toml data (folder for this primary, owners expanded). Input to `mise run gen`; changed only by `hello-agentic:blocks` |
| `agents.toml` | The agent layer's single source ([06](06-agent-layer.md)) |
| `community.toml` | Maintainers, governance model, response, security and conduct contacts, funding. Seeded from the answers; input to `repo:gen` for MAINTAINERS, CODEOWNERS and the community regions. Edit this file, not the answers |
| `readme.toml` | Inputs of the README's managed regions (tagline, logo, extra badges and links) |
| `actionlint.yaml` | Runner labels and ignores for gh-aw keys |
| `agnix.toml` | Agent-file linter settings |
| `gitleaks.toml` | Secret scan rules and allowlist |
| `lychee.toml` | Link check settings, cache and exclusions |
| `osv-scanner.toml` | Vulnerability ignores, each with a reason and an expiry date |
| `rumdl.toml` | Markdown lint and format rules |
| `taplo.toml` | TOML format and lint rules |
| `trivy.yaml` | Config scan settings |
| `typos.toml` | Spelling exceptions and excluded files |
| `yamlfmt.yaml`, `yamllint.yaml` | YAML format and lint rules |
| `zizmor.yml` | Workflow audit settings and justified ignores |
| `vale.ini`, `vale/` (docs) | Prose lint with the project vocabulary (`accept.txt`, written once) |
| `cst.yaml`, `dclint.yaml`, `hadolint.yaml` (oci) | Image structure tests, compose lint, Dockerfile lint |
| `nextest.toml`, `about.toml`, `about.hbs` (rust) | Test profiles (`ci`: retries 2, JUnit), third-party license template |
| `oxlintrc.json`, `oxfmtrc.json` (node) | JS and TS lint and format |

## 5. `.mise/tasks/`

| Folder | Tasks | Notes |
| :-- | :-- | :-- |
| `agents/` | `gen`, `compile`, `verify`, `hook`, `links` | [06](06-agent-layer.md) |
| `core/` | `format`, `lint`, `security`, `test-int`, `readme`, `coverage-baseline` (python), `_lib.sh` | Changed-only mode via `CHANGED_ONLY` |
| `examples/` | `gen`, `_examples.py`; root `example`, `test-examples` | Manifest-driven runner |
| `release/` | `verify`, `build`, `notices`, `publish`, `pr`, `stamp` (rust or node), `_lib.sh` | [05](05-ci-cd-release.md) |
| `repo/` | `gen`, `apply`, `lock-actions`, `pr`, `_readme.py`, `_community.py`, `_metadata.py` | Derived files and settings as code |
| `template/` | `update`, `blocks`, `init`, `strip` (with demo) | Template lifecycle |
| `docs/` | `gen`, `preview`, `prune`, `_pages.sh` | [07](07-docs-site.md) |
| `python/`, `node/` | `format`, `lint`, `docs` | Longer block tasks |
| `desktop/` | `_cargo.sh` | Shared Cargo helper for the Tauri crate |

Every file task: executable; a `#MISE description="..."` line; `#USAGE` lines for flags; Python tasks are PEP 723 scripts with `dependencies = []` (standard library only) run by `uv run --script`; shell tasks are bash 3.2 compatible (no `mapfile`, no unguarded empty-array expansion). Files starting with `_` are helpers, not tasks.

## 6. Language Trees

### 6.1 Python (Root Package)

| Path | Contents |
| :-- | :-- |
| `pyproject.toml` | Sectioned with `# ====` banners and a comment on every setting. Build: hatchling + gitversioned (version from git tags, `src/<pkg>/version.py` generated and ignored). `requires-python = ">=<min of python_versions>"`, a classifier per version. Runtime dependencies: typer, rich, pydantic, pydantic-settings, httpx; extra `opentelemetry`. Script `<name> = "<pkg>.__main__:main"`. Dependency groups `test`, `lint`, `docs`, `examples`, `notebooks` (notebooks block), `dev`. Tool settings for ruff (rule families commented), ty, pytest, coverage |
| `src/<pkg>/__init__.py` | Public API re-exports, `__version__`, a `NullHandler` on the package logger |
| `src/<pkg>/__main__.py` | The typer app: a root callback with `--log-level` and `--version`, the commands, `configure_logging` (RichHandler; OpenTelemetry handler when the extra is installed and enabled) |
| `src/<pkg>/settings.py` | One `BaseSettings` class, env prefix `<PKG>_`, a `LogLevel` enum |
| `src/<pkg>/py.typed` | Typing marker |
| `tests/` | `unit/`, `integration/`, `e2e/` with tier markers via `pytestmark`; `conftest.py`; `README.md` explaining tiers and intent markers |
| `conftest.py` (root) | Sybil collection of Python code blocks in README.md and `docs/**/*.md` |
| `.python-version` | The newest supported Python, read by uv and mise |

pytest settings: `addopts = "-n auto --strict-markers --strict-config -ra"`, `asyncio_mode = "auto"`, `xfail_strict = true`, `filterwarnings = ["error"]`, markers `unit`, `integration`, `e2e`, `smoke`, `sanity`, `regression`.

### 6.2 Rust

| Path | Contents |
| :-- | :-- |
| `Cargo.toml` | `resolver = "3"`; members (crates, examples' Rust legs); `[workspace.package]` (edition 2024, `rust-version` = latest stable minus 2, license, repository); `[workspace.dependencies]`; `[workspace.lints]` (`unsafe_code = "forbid"` except the binding, clippy pedantic as warn); release profile; `[workspace.metadata.dist]` and `[profile.dist]` for the CLI |
| `rust-toolchain.toml` | The exact stable toolchain with rustfmt, clippy, llvm-tools-preview |
| `deny.toml` | Licenses Apache-2.0, MIT, BSD-2/3, ISC, Unicode-3.0, Zlib, MPL-2.0; crates.io only; duplicate majors warn |
| `crates/core` | `<name>-core` (`<name>` when Rust is primary): `src/lib.rs` with the public API and a README doctest struct, `tests/`, `benches/` (criterion, `benchmarks`), `fuzz/` (cargo-fuzz, `fuzzing`) |
| `crates/cli` | Binary `<name>`: clap derive, anyhow, tracing; `tests/cli.rs` |
| `crates/python-ext` | PyO3 `abi3-py311` module `<pkg>_core._native`; maturin `pyproject.toml` with `python-source = "python"`; committed `.pyi` stubs from `src/bin/stub_gen.rs` |
| `crates/wasm` | `cdylib` + `rlib`; wasm-bindgen API; `package.json` for the npm package `@<scope>/<name>`; wasm-bindgen tests and a Vitest browser test of the built package |

### 6.3 Node and Web

| Path | Contents |
| :-- | :-- |
| `package.json` (root) | Private; `packageManager` pnpm; `engines`; shared dev tools (oxlint, oxfmt) |
| `pnpm-workspace.yaml` | Packages (`crates/wasm`, `apps/web`, `packages/client`, `apps/desktop`, `examples/*/ts`, `examples/*/web`); `catalog:` with every shared version, exact pins at least 7 days old |
| `.npmrc` | `allow-git=none` and workspace settings |
| `apps/web` | Next.js (`output: "export"`) or Astro static build served under `/app/`; strict TypeScript (`noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`); `src/app` (or `src/pages`), `src/components`, `src/lib` (TypeDoc entry); Vitest + Testing Library + MSW in `tests/`; Playwright + axe in `e2e/` (with the API as a second web server); size-limit budget in `package.json`; `lighthouserc.json` |
| `packages/client` | `@<scope>/<name>-client`: Hey API `openapi-ts.config.ts`; `src/generated/` written on setup and build, never committed; compiled to `dist/`; Vitest with MSW |

### 6.4 API, Database and Notebooks

| Path | Contents |
| :-- | :-- |
| `apps/api/pyproject.toml` | uv workspace member `<name>-api` depending on the root package; FastAPI, uvicorn, SQLModel and Alembic (db) |
| `apps/api/src/<pkg>_api/` | `create_app()` factory, `/health`, demo routes (`POST /stats`, `POST /analyses`, `GET /analyses/{id}`), CORS from `API_CORS_ORIGINS`, stable operation ids, `openapi.py` writer, `db.py` and `migrate.py` (db) |
| `apps/api/openapi.json` | Committed; `api:openapi --check` fails on drift |
| `apps/api/Dockerfile` | Separate DHI-based image for the API |
| `apps/api/migrations/` | Alembic `env.py`, `script.py.mako`, `versions/0001_*.py`; `alembic check` against the models in lint |
| `notebooks/` | marimo notebooks as plain `.py` files with PEP 723 headers; run headless in `test-int` |

### 6.5 Desktop

| Path | Contents |
| :-- | :-- |
| `apps/desktop/package.json` | Tauri CLI and scripts |
| `apps/desktop/src-tauri/` | Own Cargo workspace and lockfile; `tauri.conf.json` with `frontendDist` pointing at the web app's static build; `capabilities/default.json`; placeholder icons; `src/lib.rs` commands calling the core crate |

### 6.6 Containers

| Path | Contents |
| :-- | :-- |
| `Dockerfile` | Multi-stage on Docker Hardened Images (`dhi.io`): a dev stage installs with `uv sync --frozen`, the runtime stage is non-root (`USER 65532:65532`) with no shell. Labels from OCI annotations |
| `.dockerignore` | Keeps the context small and free of secrets |
| `compose.yaml` | Shared services (the app; Postgres with db) |
| `compose.override.yaml` | Local development overrides (picked up automatically) |
| `compose.deploy.yaml` | Production-like overrides (published images, no source mounts), used in e2e |

## 7. Examples

| Path | Contents |
| :-- | :-- |
| `examples/manifest.toml` | Single source of truth: `[defaults]` (`status`, `level`, `timeout`, `services`, `env`, `network`, `surfaces`) and one `[example.<topic>]` per folder (`title`, `summary`, `blocks`, `tags`, optional `path`) |
| `examples/README.md` | Index; its table region is written by `examples:gen` |
| `examples/CONTRIBUTING.md` | Inclusion and eviction policy and the canonical skeleton |
| `examples/compose.yaml` | Services examples start (served-text) |
| `examples/<topic>/README.md` | Title and purpose; level, surfaces, services and env table; Run (`mise run example <topic>` and the raw command); expected output; how it works; next |
| `examples/<topic>/main.py` | Single-surface Python leg; `main()` asserts its own results and exits non-zero on failure |
| `examples/<topic>/{python,rust,ts,web}/` | Legs of a cross-surface topic; Rust legs are crates in the Cargo workspace; TS and web legs are private pnpm packages |
| `examples/<topic>/cli.md` | Console transcript checked by the runner (`...` wildcard) |

No `examples/_shared/` and no `__init__.py`; each example is standalone. Example-only Python dependencies go in the `examples` dependency group.

## 8. Demo Feature: Text Statistics

Showcases carry one small feature on every surface, so every tool has real code to check from the first commit. All of it is marked for `hello-agentic:strip`.

| Surface | Provides | Topic(s) |
| :-- | :-- | :-- |
| Python package | `analyze(text, top=10) -> Stats(words, chars, lines, top_words)` (pydantic model), using the compiled core when `<pkg>_core` is installed and a pure-Python fallback otherwise; `read_source()` for files, stdin and URLs (httpx); CLI command `<name> stats [PATH|URL] [--top N] [--json]` | text-stats, top-words, compare-texts, cli-stats, url-stats |
| Rust core | `analyze(text, top) -> Stats`, unit and property tests, a criterion bench, a fuzz target | text-stats, top-words |
| Rust CLI | `<name> stats FILE [--top] [--json]` | cli-stats |
| Python binding | The same `analyze` from Rust, with stubs | |
| WASM | `analyze()` for the browser and Node | text-stats (ts) |
| Web app | A text area that analyzes locally with WASM and saves through the client | text-stats (web) |
| API | `POST /stats`, `POST /analyses` (stores with db), `GET /analyses/{id}`, `/health` | served-text |
| Desktop | The web UI in a Tauri window | |
| Notebooks | Explore statistics interactively | explore-stats |

The general size ships no demo code. `example_surfaces()` in `extensions/blocks.py` decides which topics and legs render for the enabled blocks.
