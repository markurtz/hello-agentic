<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# 02 Architecture

This document describes how the generator is built and how a rendered repo works at run time. File-level detail is in [03](03-rendered-repo.md) (rendered repo) and [08](08-generator-engineering.md) (generator repo).

## 1. System Context

```mermaid
flowchart LR
    gen["markurtz/hello-agentic<br/>(copier source)"]
    copier["copier + copier-template-extensions"]
    repo["Rendered repo"]
    mise["mise<br/>(tools + verbs)"]
    gh["GitHub<br/>(Actions, Pages, settings)"]
    reg["Registries<br/>(PyPI, crates.io, npm, GHCR)"]
    agents["Coding agents<br/>(local and CI)"]
    renovate["Renovate workflow"]

    gen -->|copier copy / update| copier --> repo
    repo --> mise
    repo -->|workflows| gh
    gh -->|OIDC publish| reg
    agents -->|AGENTS.md, skills, hooks| repo
    renovate -->|copier, mise, lockfile PRs| repo
    renovate -.->|reads releases| gen
```

| Component | Role |
| :-- | :-- |
| Generator | Holds the questions, the template tree, the block metadata and fragments, the Jinja extensions and the tooling that tests and releases it |
| copier (9.19 or newer) with copier-template-extensions | Asks the questions, loads the extensions, renders the tree, runs post-render tasks, and later replays local changes on `copier update` |
| Rendered repo | Self-contained: every workflow, task, script and config it runs is vendored into it |
| mise | Installs every pinned tool per repo and runs every command as a task |
| GitHub | Runs the vendored workflows, hosts Pages, holds the settings applied from `.github/settings.toml` |
| Renovate | Runs inside each repo as a workflow; updates dependencies, tool pins, lockfiles, actions and the copier template version |
| Coding agents | Read AGENTS.md and the provider files locally; run as GitHub Agentic Workflows in CI |

## 2. Generator Parts

| Part | Path | Responsibility |
| :-- | :-- | :-- |
| Questions | `copier.yml` | Every question, its type, choices, default, condition and validator; copier settings (`_subdirectory: template`, `_templates_suffix: .jinja`, `_jinja_extensions`, `_skip_if_exists`, `_exclude`, `_tasks`, `_migrations`, `_message_after_copy`) |
| Template tree | `template/` | The rendered tree. `.jinja` files are rendered; other files copy verbatim. Path segments may hold Jinja; a segment that renders empty drops the file or folder |
| Block metadata | `blocks/<block>/block.toml` | The single declaration of a block ([§4](#4-blocks)) |
| Block fragments | `blocks/<block>/*.jinja`, `blocks/<block>/ci/<stage>.yml.jinja` | Text a shared template includes once per enabled block |
| Shared macros | `includes/*.jinja` | Header macros (`managed.jinja`), workflow helpers and action pins (`ci.jinja`), agent, link, example, package-README and Rust helpers |
| Jinja extensions | `extensions/*.py` | `blocks`, `names`, `versions`, `fmt` ([§5](#5-jinja-extensions)). Each module is self-contained because copier loads it by file path |
| Tooling | `src/hello_agentic/` | The `hello-agentic` CLI: render, snapshots, matrix, self-hosting, adoption, migrations, defaults, schema and structure ([08](08-generator-engineering.md)) |
| Migrations | `src/hello_agentic/migrations/` | Standard-library scripts copier runs on update when a release crosses their version |
| Examples | `examples/<name>/answers.yml` | Answer sets for the showcases and test renders |
| Snapshots | `tests/snapshots/<example>/` | The full committed render of each example, the review surface for output changes |
| Defaults | `defaults/` | The owner's `.github` defaults repository (community files GitHub shows for repos without their own) |

## 3. Render Pipeline

```mermaid
flowchart TD
    q["1 Ask questions<br/>(copier.yml, file order)"] --> v["2 Validate<br/>(per-question validators,<br/>block_errors)"]
    v --> ctx["3 Context hook<br/>(BlocksContext adds enabled_blocks,<br/>block_folders, crate names, example surfaces)"]
    ctx --> paths["4 Render path names<br/>(empty segment = skip)"]
    paths --> files["5 Render .jinja files<br/>(shells include block fragments)"]
    files --> tasks["6 Post-render tasks<br/>(git init, mise run gen, lockfiles,<br/>mise lock, repo:gen, git add)"]
    tasks --> msg["7 Message<br/>(next steps, name warnings)"]
```

| Step | Detail |
| :-- | :-- |
| 1 Questions | Asked in file order. Each default may be Jinja over earlier answers. A question whose `when` renders false is not asked, not recorded in `.copier-answers.yml`, and keeps its default in the render context |
| 2 Validation | Each question's validator renders to an error message or empty text. `blocks` runs `block_errors(blocks, size, primary)`, which enforces the size, primary and `requires` rules |
| 3 Context | `BlocksContext` (a copier-template-extensions `ContextHook`) adds `enabled_blocks` (selected plus `core`, plus internal blocks pulled in by `requires`, in dependency order), `block_folders` (each block's folder for the chosen primary), `core_crate`, `core_lib`, `cli_crate` and `example_surfaces` |
| 4 Paths | Every path segment renders. Conditional names such as `{% if 'rust' in enabled_blocks %}crates{% endif %}` drop whole subtrees. Folders that move with the primary use `{{ block_folders['web'] }}` |
| 5 Files | Shared files are thin shells that loop over `enabled_blocks` and include `blocks/<b>/<fragment>.jinja` with `ignore missing`. Composition is on text; there is no post-render merge |
| 6 Tasks | On `copy` only: `git init --initial-branch=main`; `mise trust`, `mise install uv`, `mise run gen`; `uv lock`, `cargo generate-lockfile` (root and desktop), `pnpm install --lockfile-only` for enabled ecosystems; `mise lock` (skipped with `HELLO_AGENTIC_OFFLINE=1`); `mise run repo:gen` again so NOTICE sees the lockfiles; `git add --all`. Each task degrades to a printed hint when its tool is missing |
| 7 Message | Next steps (`mise run setup`, `mise run check`) and any registry name warnings |

Trust: the extensions, `_tasks` and `_migrations` run code, so every `copier copy` and `copier update` passes `--trust`.

## 4. Blocks

A block is the unit of optional function. Everything about a block is declared once in `blocks/<block>/block.toml` and resolved into the render as `.config/blocks.toml`.

### 4.1 Catalogue

| Block | Kind | Folder (Python primary) | Requires | What it adds |
| :-- | :-- | :-- | :-- | :-- |
| `core` | core | `.` | | Community and policy files, repo tooling, every workflow, the derived-file tasks. Always on |
| `docs` | site | `docs` | core | Zensical site on GitHub Pages |
| `python` | lib | `.` (root package) | core | Root Python package: uv, ruff, ty, pytest, Sybil, coverage, checked builds, API reference |
| `oci` | app | `.` | core | Root container image on Docker Hardened Images, compose files, hadolint, dclint, trivy, structure tests, GHCR |
| `rust` | crate | `crates/core` | core | Core crate in a Cargo workspace |
| `cli` | crate | `crates/cli` | rust | Rust command line over the core crate, released with dist |
| `python-ext` | crate | `crates/python-ext` | rust, python | PyO3 binding built by maturin as an abi3 wheel |
| `wasm` | crate | `crates/wasm` | rust, node | wasm-bindgen binding published to npm |
| `web` | app | `apps/web` | node | Static Next.js or Astro app on Pages under `/app/` |
| `api` | app | `apps/api` | python, oci | FastAPI service with a committed `openapi.json`, its own image |
| `db` | lib | `apps/api/migrations` | api | SQLModel tables, Alembic migrations, a Postgres compose service |
| `contract` | lib | `packages/client` | api, node | Typed TypeScript client generated from `openapi.json` |
| `notebooks` | lib | `notebooks` | python | marimo notebooks run as integration tests |
| `desktop` | app | `apps/desktop` | web, rust | Tauri 2 shell around the web app's static build |
| `node` | root (internal) | `.` | core | Root pnpm workspace, Node and pnpm pins, oxlint, oxfmt. On when web, wasm or contract is on |

### 4.2 block.toml Fields

| Field | Type | Meaning |
| :-- | :-- | :-- |
| `name` | string | Must equal the folder name |
| `description` | string | One line; feeds docs, AGENTS.md and DEVELOPING.md |
| `kind` | `core`, `root`, `lib`, `app`, `crate`, `site` | Decides whether the block gets a package AGENTS.md (lib, app, crate outside the root) |
| `folder` | string | The block's folder; `{name}` expands; the primary block's folder becomes `.` |
| `internal` | bool | Never offered; turned on by `requires` |
| `requires` | list | Blocks that must be on. Internal ones are added silently; others are a validation error |
| `uses` | list | Blocks whose code this one consumes when present (change detection widens along these edges) |
| `ecosystems` | list | Package ecosystems for Renovate and change detection (`cargo@src-tauri` names a sub-folder) |
| `verbs` | list | Root verbs this block implements as `<block>:<verb>` |
| `paths` | list | Globs the block owns: CODEOWNERS, labels, change filters |
| `watch` | list | Extra paths that trigger this block's jobs without being owned by it |
| `owners` | string | CODEOWNERS owner, `{owner}` expands |
| `swap` | table | Pre-1.0 tool to its fallback |
| `ignore` | list | `.gitignore` entries `repo:gen` writes |
| `secrets` | array of tables | `name`, `kind` (secret or variable), `environment`, `used_by`, `how`, `optional`; feeds SECRETS.md |
| `hosts` | list | Network hosts setup needs; feeds the cloud-agent docs and harden-runner allowlists |
| `system` | list | apt packages a bare container needs |
| `editor` | table | `extensions` and `settings` merged into `.vscode/` and the dev container |
| `root` | table | `paths` and `ignore` to use when the block is the primary |

The contract is published as `docs/schema/block.schema.json`.

### 4.3 Composition Mechanisms

| Case | Mechanism |
| :-- | :-- |
| A whole file or folder belongs to a block | Conditional path segment: `{% if 'oci' in enabled_blocks %}Dockerfile{% endif %}.jinja` |
| A shared file needs each block's part (mise.toml, ci.yml, .env.example, conf.d pins) | A shell template loops over `enabled_blocks` and includes `blocks/<b>/<fragment>` with `ignore missing` |
| A path depends on the primary | `block_folders[name]` or `paths(name)`; templates never hard-code a block folder |
| A root verb fans out | `mise.toml` writes `depends = ["<b>:<verb>", ...]` from `verb_blocks(verb)`; a verb no block has prints a skip line |
| A CI stage gets each block's jobs | `ci.yml` includes `blocks/<b>/ci/<stage>.yml.jinja` for stages quality, functional, integrity, build, e2e |
| Editor settings | `editor_config(blocks)` merges every enabled block's `[editor]` table |
| Demo code | Marked with `hello-agentic:demo-file:`, `>>> hello-agentic:demo` / `<<< hello-agentic:demo` regions, or a trailing `hello-agentic:demo` comment, so `hello-agentic:strip` can remove it |

Fragment files must not end in a newline (the render's end-of-file fixer would rewrite the join on the first commit).

### 4.4 Block Fragments

| Fragment | Included by | Holds |
| :-- | :-- | :-- |
| `mise.toml.jinja` | `template/mise.toml.jinja` | The block's inline tasks (`<block>:<verb>`, helpers) |
| `tools.toml.jinja` | `template/.config/mise/conf.d/<block>.toml.jinja` | The block's tool pins, written once per repo |
| `env.toml.jinja` | `mise.toml` `[env]` | Commented swap switches and env defaults |
| `env.example.jinja` | `.env.example` | The block's environment keys with comments |
| `gitignore.jinja` | `.gitignore` | Core's sectioned ignore list (other blocks use `ignore` in block.toml) |
| `ci/<stage>.yml.jinja` | `.github/workflows/ci.yml` | The block's jobs in that stage |

### 4.5 Sizes and Primaries

| Size | Offered | Required | On by default |
| :-- | :-- | :-- | :-- |
| general | docs, oci | | docs |
| python | docs, python, oci, notebooks | python | docs, python, oci |
| polyglot (primary python) | every selectable block | python | every selectable block |
| polyglot (primary rust) | docs, rust, cli, wasm, web, desktop | rust | the offered ones |
| polyglot (primary web) | docs, web, rust, cli, wasm, desktop | web | the offered ones |

A non-Python primary moves its block to `.`: a Rust-first root's `Cargo.toml` is both the workspace and the core package (crate `<name>`, CLI crate `<name>-cli`); a web-first root's `package.json` is the app and the pnpm workspace root.

## 5. Jinja Extensions

| Extension | Globals | Filters |
| :-- | :-- | :-- |
| `blocks.py` `BlocksExtension` | `block(name)`, `paths(name)`, `all_blocks()`, `block_errors()`, `size_error()`, `primary_error()`, `size_choices()`, `size_defaults()`, `editor_config()`, `root_verbs`, `agent_workflows` | `enabled_blocks`, `verb_blocks(verb)`, `relpath(start)` |
| `blocks.py` `BlocksContext` | Context hook: `enabled_blocks`, `block_folders`, `core_crate`, `core_lib`, `cli_crate`, `example_surfaces` | |
| `names.py` `NamesExtension` | Validators `text_error`, `slug_error`, `repo_name_error`, `owner_error`, `handle_error`, `email_error`, `npm_scope_error`, `package_error`, `maintainers_error`; `registry_names()`, `name_warnings()` | `slugify`, `package_name`, `crate_name`, `npm_name` |
| `versions.py` `VersionsExtension` | `PYTHON_VERSIONS`, `NODE_LTS`, `RUST_STABLE` and the other version constants, `current_year()` | `sort_versions`, `python_min`, `python_classifiers`, `pr_matrix` |
| `fmt.py` `FmtExtension` | | `indent_block`, `py_str`, `json_doc`, `toml_value`, `toml_key`, `yaml_list`, `job_ids` |

Every validator returns an empty string or the error text. Registry checks never fail a render: they are skipped offline, on any network error, and with `HELLO_AGENTIC_OFFLINE` set.

## 6. Rendered Repo Run Time

### 6.1 The Verb Registry

```mermaid
flowchart LR
    user["person / CI job / agent"] -->|mise run lint| root["root verb lint"]
    root --> c["core:lint"]
    root --> p["python:lint"]
    root --> r["rust:lint"]
    root --> n["node:lint"]
    c --> tools["rumdl, yamllint, taplo, shellcheck,<br/>typos, actionlint, reuse, lychee"]
    p --> ruff["ruff, validate-pyproject"]
```

| Layer | File | Holds |
| :-- | :-- | :-- |
| Settings and env | `mise.toml` `[settings]`, `[env]` | `lockfile_platforms`, `.env` loading, swap switches |
| Root verbs | `mise.toml` | One task per root verb, `depends` on each implementing block task |
| Inline block tasks | `mise.toml` | Short `<block>:<verb>` tasks |
| File tasks | `.mise/tasks/<block>/<name>` | Longer tasks: PEP 723 Python run by uv (standard library only) or bash 3.2. Each has a `#MISE description=` line and `#USAGE` flags. Files starting with `_` are shared modules, not tasks |
| Tool pins | `.config/mise/conf.d/<block>.toml` | One file per enabled block; `mise.toml` has no `[tools]` table |
| Lockfile | `.config/mise/mise.lock` | Exact version, URL and checksum per tool for linux-x64, linux-arm64, macos-arm64 and windows-x64 |

Every CI job, git hook, agent hook and doc refers to tasks by name, never to a raw tool command.

### 6.2 Derived Files

```mermaid
flowchart LR
    blocks[".config/blocks.toml"] --> rg["repo:gen"]
    agentscfg[".config/agents.toml"] --> rg
    agentscfg --> ag["agents:gen"]
    community[".config/community.toml"] --> rg
    readme[".config/readme.toml"] --> rg
    locks["lockfiles"] --> rg
    tasks["mise tasks --json"] --> ag
    blocks --> ag
    envx[".env.example"] --> ag
    skills[".agents/skills/"] --> ag
    manifest["examples/manifest.toml"] --> eg["examples:gen"]
    ag --> ac["agents:compile<br/>(gh aw compile)"]
    rg --> out1["CODEOWNERS, renovate.json5, labeler.yml,<br/>filters.yml, SECRETS.md, NOTICE, codemeta,<br/>publiccode, security-insights, managed regions"]
    ag --> out2["AGENTS.md (root + packages), provider files,<br/>docs/community/agents/, DEVELOPING tables"]
    ac --> out3["agent-*.lock.yml"]
    eg --> out4["examples/README.md index"]
```

`mise run gen` runs `examples:gen`, `agents:gen`, `agents:compile` and `repo:gen` in that order. With `--check` each one writes nothing, lists stale files and exits 1. Derived files are written in the repo, not by the template, so they follow the repo's own task, folder and config changes without waiting for a template release.

### 6.3 Ownership of Files

| Class | Examples | Who changes it | How copier update treats it |
| :-- | :-- | :-- | :-- |
| Managed (vendored) | Workflows, actions, `.mise/tasks/**`, tool configs, `mise.toml` | The template | Updated; local edits are replayed and may conflict |
| Written once | `.config/mise/conf.d/*.toml`, Vale vocabulary, `.git-blame-ignore-revs`, ROADMAP.md, ADOPTERS.md | The repo (Renovate for pins) | `_skip_if_exists`: never overwritten |
| Derived | AGENTS.md, CODEOWNERS, renovate.json5, SECRETS.md, NOTICE, ... | `mise run gen` in the repo | Regenerated; drift fails CI |
| Mixed | README.md, CONTRIBUTING.md, SECURITY.md, AI_POLICY.md, MAINTAINERS.md, DEVELOPING.md | Managed regions by gen, the rest by the project | Regions regenerate; project text is kept |
| Project | Source code, tests, docs pages, CHANGELOG entries | The project | Replayed as local changes |
| Lockfiles | `uv.lock`, `Cargo.lock`, `pnpm-lock.yaml`, `mise.lock` | The repo and Renovate | Written once after the first render |
| Answers | `.copier-answers.yml` | copier only | Never edited by hand |

Vendored files carry the header line `Managed by markurtz/hello-agentic (version in .copier-answers.yml) — local edits are kept by copier update but may conflict`.

### 6.4 Update Lifecycle

```mermaid
sequenceDiagram
    participant G as Generator release vX.Y.Z
    participant R as Renovate (in repo)
    participant C as copier update
    participant CI as PR pipeline
    G->>R: new tag visible
    R->>C: copier manager runs copier update --trust
    C->>C: render new version, replay local diff, run _migrations
    C->>R: changed files (conflicts as inline markers)
    R->>R: postUpgradeTasks: mise run gen
    R->>CI: opens PR "template vX.Y.Z"
    CI->>CI: ci-ok
```

| Tool | Purpose |
| :-- | :-- |
| `mise run hello-agentic:update` | Take the latest release by hand; conflicts stay inline |
| `mise run hello-agentic:blocks --add <b> / --remove <b>` | `copier update` with a new `blocks` answer at the current version, then gen |
| `mise run hello-agentic:init` | Make a repo created with "Use this template" from a showcase into a new project: ask the questions, re-render, optionally strip the demo |
| `mise run hello-agentic:strip` | Remove the demo: demo files, demo regions and lines, demo example folders; then gen and format. Idempotent |
| `_migrations` | Idempotent standard-library steps for renders older than a release (for example raising tool pins, moving tests) |

### 6.5 Self-Hosting

The generator is a python-size render of its own template, described by `.config/self.yml`. `mise run self` renders that answer set, strips the demo as `hello-agentic:strip` would, applies a small generator overlay (ignore and REUSE entries for the template sources and snapshots), and makes every managed file in the repo equal to the render. Files a render owns after its first copy (README, CHANGELOG, `pyproject.toml`, `zensical.toml`, docs pages, code and tests) are seeded once and then edited in the generator. Managed regions are ignored in the comparison and kept on write. `mise run self --check` fails on drift and runs in the integration tier. The rule for contributors: change the template, never the copy, then run `mise run self`.

## 7. Package Graph (Polyglot, Python Primary)

```mermaid
flowchart LR
    core["crates/core"] --> pyext["crates/python-ext"]
    core --> wasm["crates/wasm"]
    core --> cli["crates/cli"]
    core --> tauri["apps/desktop/src-tauri"]
    root["root Python package"] --> api["apps/api"]
    pyext -.->|optional native backend| root
    wasm --> web["apps/web"]
    api -->|openapi.json| client["packages/client"]
    client --> web
    web -->|static build| tauri
```

These edges are allowed and no others. Change detection widens along them (a change in `crates/core` runs every block that uses it), and the root AGENTS.md and DEVELOPING.md draw the graph.

## 8. Security Model

| Boundary | Control |
| :-- | :-- |
| Template to repo | Everything is vendored; nothing calls the generator at run time; updates arrive only as reviewed PRs |
| Workflow tokens | `permissions: {}` per file, grants per job; read-only default token; fork PRs get no secrets |
| Writes from automation | A GitHub App token minted per job from the `bots` environment; only it may create `v*` tags |
| Publishing | OIDC trusted publishing bound to an environment name; one owner approval in `release` |
| Third-party code in CI | Actions pinned by SHA and limited to an allowlist; harden-runner first in every job |
| Untrusted PR content | `workflow_run` reporters never check out PR code and parse artifacts only as data |
| Agents | Read-only CI agents, writes through safe outputs, maintainer-only triggers, protected paths enforced by hooks, CODEOWNERS and a `needs-human` label |
| Contributions | DCO sign-off on every human commit; agents never sign off |
