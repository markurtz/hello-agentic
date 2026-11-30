<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T28` — Local DX: Hooks, Editor, Git Hygiene & Containers

- **Task ID:** `T28` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/tooling/git-hooks-editor-and-devcontainer.md`
- **Priority / Scope:** `P2` · `R+B` *(with block-merged and optional-block variance across `python`, `rust`, `node`, `oci`, `docs`, `web`, `db`, `notebooks`, `desktop`)*
- **Current Stage:** `Done` *(Stages A–D complete; `.config/mise/**` template deltas staged cleanly in `.renders/t28-protected-mise.patch` for maintainer application)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** Approved (`2026-11-29`)
- **Preflight Baseline (`2026-11-24`):** Branch `main`; working tree dirty with maintainer's in-progress baseline (left untouched; brief left uncommitted per boundaries).

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

Local developer experience (DX) spans four coupled layers: **Git commit hooks**, **cross-editor formatting and IDE config**, **Git repository hygiene** (line endings, diffs, archives, blame, ignores), and **reproducible development containers**. When these layers drift from CI, contributors hit slow hook friction, spurious whitespace diffs, leaky `.gitignore` files, or "works in CI, fails in my editor" mismatches.

- **Bind local hooks to the same task verbs CI runs, driven by a fast single-binary runner:** Duplicating linter pins across `.pre-commit-config.yaml`, `pyproject.toml`, `mise.toml`, and CI workflows creates silent version skew. Modern setups invoke the repo's unified task runner via `language: system` local hooks (`mise run format`, `mise run check:fast`, `mise exec -- gitleaks ...`), run fast file-hygiene checks with a Rust/Go runner such as [`prek`](https://github.com/j178/prek/blob/master/README.md) (`v0.5.11`, `2026-11-16`), and keep `.pre-commit-config.yaml` YAML-compatible and SHA-pinned (`# frozen: vX.Y.Z`) so both upstream [`pre-commit`](https://github.com/pre-commit/pre-commit/releases/tag/v4.7.0) and [Renovate's `pre-commit` manager](https://github.com/renovatebot/renovate/blob/main/lib/modules/manager/pre-commit/readme.md) work cleanly.
- **Separate universal formatting rules in `.editorconfig` from declarative IDE hints in `.vscode/`:** Editor-agnostic formatting rules (`root = true`, `charset = utf-8`, `end_of_line = lf`, indentation, final newline, and trailing-whitespace exceptions for Markdown hard breaks) belong in [`.editorconfig`](https://github.com/editorconfig/specification/blob/master/index.rst), which editors and CLI formatters like [`shfmt`](https://github.com/mvdan/sh/blob/master/cmd/shfmt/shfmt.1.scd) read directly. Committed `.vscode/settings.json` and `.vscode/extensions.json` should stay purely declarative (formatters, excludes, extension IDs) and respect VS Code Workspace Trust—never committing auto-running `.vscode/tasks.json` or machine-local workspace state.
- **Make Git attributes, ignores, archives, and blame history explicit:** Normalizing line endings with `* text=auto eol=lf` in [`.gitattributes`](https://github.com/git/git/blob/master/Documentation/gitattributes.adoc), tagging binaries and generated/docs files for [GitHub Linguist](https://github.com/github-linguist/linguist/blob/main/docs/overrides.md), excluding CI/editor/agent scaffolding from release tarballs with `export-ignore` while substituting tag metadata via `export-subst`, and committing `.git-blame-ignore-revs` per [`git-blame(1)`](https://github.com/git/git/blob/master/Documentation/git-blame.adoc) keep diffs, archives, language stats, and blame attribution accurate across macOS, Linux, and Windows.
- **Reuse the host setup path inside Dev Containers and align lifecycle hooks with cloud prebuilds:** Rather than maintaining a parallel `.devcontainer/Dockerfile` that drifts from laptops and CI, modern Dev Containers layer minimal [Dev Container Features](https://github.com/devcontainers/spec/blob/main/docs/specs/devcontainerjson-reference.md) (`mise`, `github-cli`, and `docker-outside-of-docker` when Docker is needed) onto a maintained base image, install block OS packages in `onCreateCommand`, and execute `mise run setup` in `updateContentCommand` (`waitFor` default) so cloud prebuilds (e.g., GitHub Codespaces) cache dependencies before user assignment.
- **Treat hooks, IDE configs, and container manifests as security boundaries:** Recent 2024–2026 Git and VS Code vulnerabilities demonstrate that `.git/hooks/`, `.vscode/settings.json`, `.vscode/mcp.json`, and `.devcontainer/devcontainer.json` (`initializeCommand`) are code-execution surfaces. Guard them with `CODEOWNERS`, agent protected-path rules, Workspace Trust discipline, and digest-pinned base images.

### Authoritative Specifications, Standards & Frameworks

- **[`prek` Configuration, Built-in Hooks & Compatibility (`j178/prek` `v0.5.11`, `2026-11-16`)](https://github.com/j178/prek/blob/master/docs/configuration.md):** Supports `prek.toml`, `.pre-commit-config.yaml`, and `.pre-commit-config.yml` (in that precedence order). Per [`docs/built-in-hooks.md`](https://github.com/j178/prek/blob/master/docs/built-in-hooks.md) and [`docs/reference/built-in-hooks.md`](https://github.com/j178/prek/blob/master/docs/reference/built-in-hooks.md), `prek` provides 33 built-in Rust hooks under `repo: builtin` and **22 automatic fast-path hooks** for `https://github.com/pre-commit/pre-commit-hooks`. Crucially, in automatic fast-path mode `prek` **still clones the remote repository and prepares the fallback environment** on first setup (requiring network on first preparation), whereas `repo: builtin` skips cloning and network entirely at the cost of breaking upstream `pre-commit` compatibility. Also documents `prek update --cooldown-days`, priority-based parallel hook execution, and workspace mode ([`docs/diff.md`](https://github.com/j178/prek/blob/master/docs/diff.md), [`docs/compatibility.md`](https://github.com/j178/prek/blob/master/docs/compatibility.md)).
- **[`mise generate git-pre-commit` & `mise generate devcontainer` (`jdx/mise` `v2026.11.14`, `2026-11-24`)](https://github.com/jdx/mise/blob/main/docs/cli/generate/git-pre-commit.md):** `mise generate git-pre-commit --write --task <TASK>` writes an executable `.git/hooks/pre-commit` shim (honoring `core.hooksPath`) that exports `STAGED` and `MISE_PRE_COMMIT=1` and runs `exec mise run <TASK>`. Notice its own docs point to [`jdx/hk`](https://github.com/jdx/hk/blob/main/README.md) for a full Git hook manager. Meanwhile, [`mise generate devcontainer`](https://github.com/jdx/mise/blob/main/docs/cli/generate/devcontainer.md) and [`src/cli/generate/devcontainer.rs`](https://github.com/jdx/mise/blob/main/src/cli/generate/devcontainer.rs) generate a feature-based `devcontainer.json` with `ghcr.io/devcontainers-extra/features/mise:1` and `hverlin.mise-vscode` (supporting `--mount-mise-data` to persist tools in a Docker volume). [`docs/ide-integration.md`](https://github.com/jdx/mise/blob/main/docs/ide-integration.md) documents `mise activate --shims` for GUI editors and `mise lsp` (added in `2026.10.18`).
- **[EditorConfig Specification (`editorconfig/specification`)](https://github.com/editorconfig/specification/blob/master/index.rst) & [`shfmt(1)` (`mvdan/sh` `v3.14.1`, `2026-09-06`)](https://github.com/mvdan/sh/blob/master/cmd/shfmt/shfmt.1.scd):** Defines `root = true`, glob matching (`*`, `**`, `{a,b}`), last-matching-section precedence, and `unset`. `shfmt` reads EditorConfig natively whenever no CLI parser/printer flags are passed (`--filename` is needed for stdin). In `shfmt`, **`language_dialect` and `case_indent` supersede the older spellings `shell_variant` and `switch_case_indent`** (which remain accepted with lower precedence). Non-standard `[[shell]]`/`[[bash]]` sections are warned in `shfmt(1)` as outside the EditorConfig spec.
- **[Git Attributes, Ignore & Blame Specs (`gitattributes(5)`, `gitignore(5)`, `git-blame(1)`)](https://github.com/git/git/blob/master/Documentation/gitattributes.adoc):** Specifies `* text=auto eol=lf` normalization, `binary` macro (`-diff -merge -text`), `export-subst`, `export-ignore`, language-aware `diff=<driver>`, and custom attributes queried via `git check-attr --stdin`. [`Documentation/config/blame.adoc`](https://github.com/git/git/blob/master/Documentation/config/blame.adoc) and [`Documentation/blame-options.adoc`](https://github.com/git/git/blob/master/Documentation/blame-options.adoc) govern `blame.ignoreRevsFile`; **Git `2.52.0`** ([`RelNotes/2.52.0.adoc`](https://github.com/git/git/blob/master/Documentation/RelNotes/2.52.0.adoc)) added the `:(optional)` prefix for path configs such as `blame.ignoreRevsFile`, **Git `2.54.0`–`2.55.0`** ([`RelNotes/2.54.0.adoc`](https://github.com/git/git/blob/master/Documentation/RelNotes/2.54.0.adoc), [`RelNotes/2.55.0.adoc`](https://github.com/git/git/blob/master/Documentation/RelNotes/2.55.0.adoc)) introduced config-based multi-hook execution with parallel support, and `git/git` `master`'s `Documentation/config/blame.adoc` now documents automatic fallback to a root `.git-blame-ignore-revs` file.
- **[GitHub Linguist Overrides (`github-linguist/linguist` `v9.7.0`, `2026-08-26`)](https://github.com/github-linguist/linguist/blob/main/docs/overrides.md):** Defines `.gitattributes` overrides `linguist-generated=true` (excludes from language stats and collapses diffs in GitHub PRs), `linguist-documentation=true` (excludes from stats), `linguist-vendored=true`, `linguist-language=<name>`, and `linguist-detectable`.
- **[Development Container Specification (`devcontainers/spec`)](https://github.com/devcontainers/spec/blob/main/docs/specs/devcontainer-reference.md) & [Metadata Reference](https://github.com/devcontainers/spec/blob/main/docs/specs/devcontainerjson-reference.md):** Defines `.devcontainer/devcontainer.json` precedence, lifecycle ordering (`initializeCommand` on host -> `onCreateCommand` -> `updateContentCommand` -> `postCreateCommand` -> `postStartCommand` -> `postAttachCommand`), `waitFor` (defaults to `updateContentCommand`), and `containerEnv` vs `remoteEnv` (explicitly recommending `containerEnv` over `remoteEnv` unless referencing existing container vars like `PATH`, and confirming `${containerWorkspaceFolder}` works in `Any` property). Also covers `devcontainers/images` [`base-ubuntu` `v3.0.14`](https://github.com/devcontainers/images/blob/main/src/base-ubuntu/manifest.json) (`noble`/24.04, `resolute`/26.04, `jammy`/22.04) and [`devcontainers/features/docker-outside-of-docker` `1.10.3`](https://github.com/devcontainers/features/blob/main/src/docker-outside-of-docker/devcontainer-feature.json).
- **[Renovate `pre-commit` & `devcontainer` Managers (`renovatebot/renovate`)](https://github.com/renovatebot/renovate/blob/main/lib/modules/manager/pre-commit/readme.md):** The `pre-commit` manager is disabled by default (`{"pre-commit": {"enabled": true}}`) and preserves `# frozen: vX.Y.Z` SHA pins only if the file is already SHA-pinned (`pinDigests: true` fails on unpinned tags). The [`devcontainer` manager](https://github.com/renovatebot/renovate/blob/main/lib/modules/manager/devcontainer/readme.md) extracts image tags from `image` and `features` in `.devcontainer/devcontainer.json`.
- **[VS Code Extension Ecosystem Docs (`mise-vscode`, `ty-vscode`, `Docker DX`, `Even Better TOML`)](https://github.com/hverlin/mise-vscode/blob/main/README.md):** [`astral-sh/ty-vscode`](https://github.com/astral-sh/ty-vscode/blob/main/README.md) (`2026.112.0`) documents setting `python.languageServer: "None"` automatically to avoid running two Python language servers and respects Untrusted Workspaces by falling back to its bundled binary. [`docker/vscode-extension`](https://github.com/docker/vscode-extension/blob/main/README.md) (`v0.19.1`, Docker DX) pairs with Microsoft's Container Tools (`ms-azuretools.vscode-containers`, referenced in `docker-outside-of-docker`'s feature metadata) after the 2025 split of `ms-azuretools.vscode-docker`. [`tamasfe/taplo`](https://github.com/tamasfe/taplo/blob/master/editors/vscode/package.json) (`0.10.0`, `2025-05-23`) exposes `evenBetterToml.taplo.configFile.path`.

#### Current State of Repository Tooling (Verified `2026-11-24`)

| Tool / Extension / Image | Repo Pin | Latest Verified (`2026-11-24`) | Notes & Deprecations |
| :--- | :--- | :--- | :--- |
| **`prek`** | `0.5.11` | [`v0.5.11`](https://github.com/j178/prek/releases) (`2026-11-16`) | Current. Drop-in Rust `pre-commit` runner with 22 automatic fast-path hooks. |
| **`pre-commit/pre-commit-hooks`** | `v6.0.0` (SHA) | [`v6.0.0`](https://github.com/pre-commit/pre-commit-hooks/releases) (`2025-08-09`) | Current. Adds `check-illegal-windows-names`; `v6.0.0` is latest release. |
| **`pre-commit` *(swap)*** | Unpinned (`uvx pre-commit`) | [`v4.7.0`](https://github.com/pre-commit/pre-commit/releases) (`2026-10-13`) | Active; `pre-commit hazmat` in `v4.5.0+` not implemented by `prek`. |
| **`gitleaks`** | `8.30.1` | [`v8.30.1`](https://github.com/gitleaks/gitleaks/releases) (`2026-03-21`) | Current. Runs staged scan in `.pre-commit-config.yaml`. |
| **`shfmt` (`mvdan/sh`)** | `3.14.1` | [`v3.14.1`](https://github.com/mvdan/sh/releases) (`2026-09-06`) | Current. Reads `.editorconfig`; `shell_variant`/`switch_case_indent` superseded by `language_dialect`/`case_indent`. |
| **`jdx/hk` *(alt)*** | — | [`v2.14.0`](https://github.com/jdx/hk/releases) (`2026-11-23`) | Active Rust+Pkl hook manager with file locks & `hk install --global` (Git `2.54+`). |
| **`evilmartians/lefthook` *(alt)*** | — | [`v2.2.3`](https://github.com/evilmartians/lefthook/releases) (`2026-11-24`) | Active Go hook manager; no remote hook-repo isolation. |
| **`typicode/husky` / `lint-staged` *(alts)*** | — | [`v9.1.7`](https://github.com/typicode/husky/releases) (`2024-11-18`) / [`v17.6.2`](https://github.com/lint-staged/lint-staged/releases) (`2026-11-22`) | Node-only hook ecosystem. |
| **`devcontainers/base:ubuntu-24.04`** | `ubuntu-24.04` (unpinned digest) | [`base-ubuntu` `v3.0.14`](https://github.com/devcontainers/images/blob/main/src/base-ubuntu/manifest.json) | Active; `v3.0.14` supports `jammy` (22.04), `noble` (24.04), `resolute` (26.04). |
| **`devcontainers-extra/features/mise:1`** | `:1` | [`v1.0.0`](https://github.com/devcontainers-extra/features/blob/main/src/mise/devcontainer-feature.json) | Active continuation of `devcontainers-contrib`; [Issue #244](https://github.com/devcontainers-extra/features/issues/244) flags single-maintainer scope limits. |
| **`editorconfig.editorconfig`** | Recommended | [`v0.18.2`](https://github.com/editorconfig/editorconfig-vscode/releases) (`2026-04-08`) | Current. |
| **`hverlin.mise-vscode`** | Recommended | [`v1.32.0`](https://github.com/hverlin/mise-vscode/releases) (`2026-10-26`) | Current; README recommends `tombi-toml.tombi` for TOML schema/completion. |
| **`tamasfe.even-better-toml`** | Recommended | [`0.10.0`](https://github.com/tamasfe/taplo/releases) (`2025-05-23`) | Upstream `taplo` stagnant since May 2025; `tombi-toml.tombi` is active alternative. |
| **`redhat.vscode-yaml`** | Recommended | [`2.0.0`](https://github.com/redhat-developer/vscode-yaml/releases) (`2026-10-16`) | Current. |
| **`rvben.rumdl`** | Recommended | [`v0.3.6`](https://github.com/rvben/rumdl/releases) (`2026-11-24`) | Active (`core.toml` pins `0.3.5`). |
| **`timonwong.shellcheck`** | Recommended | [`v0.48.4`](https://github.com/timonwong/vscode-shellcheck/releases) (`2026-10-25`) | Current. |
| **`tekumara.typos-vscode`** | Recommended | [`v0.1.58`](https://github.com/tekumara/typos-lsp/releases) (`2026-11-06`) | Current. |
| **`github.vscode-github-actions`** | Recommended | [`release-v0.32.3`](https://github.com/github/vscode-github-actions/releases) (`2026-07-15`) | Current. |
| **`docker.docker`** | Recommended (`oci`) | [`v0.19.1`](https://github.com/docker/vscode-extension/releases) (`2026-11-19`) | Current (Docker DX; companion to `ms-azuretools.vscode-containers`). |
| **`exiasr.hadolint`** | Recommended (`oci`) | [`1.2.0`](https://github.com/exiasr/vscode-hadolint/releases) (`2026-10-04`) | Current. |
| **`charliermarsh.ruff`** | Recommended (`python`) | [`2026.98.0`](https://github.com/astral-sh/ruff-vscode/releases) (`2026-11-19`) | Current. |
| **`astral-sh.ty`** | Recommended (`python`) | [`2026.112.0`](https://github.com/astral-sh/ty-vscode/releases) (`2026-11-23`) | Current. |
| **`rust-lang.rust-analyzer`** | Recommended (`rust`) | [`2026-11-23`](https://github.com/rust-lang/rust-analyzer/releases) (`2026-11-23`) | Current. |
| **`oxc.oxc-vscode`** | Recommended (`node`) | [`oxlint_v1.95.0`](https://github.com/oxc-project/oxc/releases) (`2026-11-23`) | Current. |

### Common Production Setups & Trade-Off Patterns

| Approach / Pattern | Strengths (Strongest Case For It) | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **`mise generate git-pre-commit` + `prek` (with `pre-commit` YAML swap) *(adopted)*** | Single-binary Rust runner (`prek`) executes 22 `pre-commit-hooks` natively at C/Rust speed while reading standard `.pre-commit-config.yaml`; `mise` task shim invokes `format`, `check:fast`, and `gitleaks` so commits run CI's exact pinned tools; `CORE_HOOKS=pre-commit` keeps an immediate exit hatch. | Automatic fast path still clones `pre-commit-hooks` on first install; `prek` does not honor `.gitattributes` `skip-checks` (handled via top-level `exclude`); `uvx pre-commit` swap lacks a pinned version. | Polyglot templates needing fast local hooks, upstream `.pre-commit-config.yaml` portability, and Renovate compatibility. |
| **`jdx/hk` (`v2.14.0`)** | Native Pkl-typed configuration (`hk.pkl`) with read/write file locks enabling safe concurrent fixers/linters, `mise x` integration, built-in `oxfmt`/`ruff`/`shfmt` adapters, and `hk install --global` on Git `2.54+`. | Pkl config is unfamiliar to many contributors; no compatibility with `.pre-commit-config.yaml` ecosystems or `pre-commit` fallback; no `pre-commit-hooks` manifest parity. | `mise`-native teams ready to standardize exclusively on `hk` + Pkl (e.g., `jdx/mise`). |
| **`evilmartians/lefthook` (`v2.2.3`)** | Fast single Go binary, simple `lefthook.yml`, built-in `{staged_files}` globbing, parallel execution, `lefthook-local.yml` overrides, and AI-agent hook support. | No isolated environment provisioning for third-party hook repos; no Renovate `pre-commit` ecosystem parity; requires separate install/config from `mise` unless wrapped. | Go/Node/Ruby teams wanting parallel shell-command orchestration in YAML without `pre-commit` repos. |
| **Upstream `pre-commit` (`v4.7.0`) directly** | Canonical reference implementation (`pre-commit` spec); widest ecosystem of remote hook repos; supports `pre-commit hazmat`. | Written in Python (requires `virtualenv`/`pip` per hook env); `pre-commit-hooks` run in Python; runs 14 `git diff` checks across 13 hooks vs `0` in `prek` fast path. | Pure-Python repos already inside a `uv`/`virtualenv` workflow where startup latency is tolerable. |
| **`husky` (`v9.1.7`) + `lint-staged` (`v17.6.2`)** | Zero extra install for JS/TS repos via `npm install` `prepare` script; `lint-staged` handles partial-staging stash/restore cleanly. | Node.js runtime dependency; unsuitable for non-Node (`minimal`, `python`, `rust`) repositories. | JS/TS-only repositories. |
| **Native Git hooks (`core.hooksPath` / Git `2.54+` `hook.*`)** | Zero third-party hook manager; Git `2.54`–`2.55` supports multi-hook config entries and parallel execution natively. | No built-in file-type filtering, staged-file stashing, or portable cross-repo hook catalog; `core.hooksPath` in repo config is a trust hazard if auto-applied. | Minimal repos running a single shell script. |
| **Feature-based Dev Container (`base:ubuntu` + `mise` feature) *(adopted)*** | Zero Dockerfile drift: container runs `mise run setup` identically to laptops and CI; declarative JSON merges `.vscode` extensions/settings cleanly. | Relies on `devcontainers-extra/features/mise:1` (third-party fork); `postCreateCommand` runs after user assignment rather than during Codespaces prebuilds; omits block `system` apt packages (`rust`, `desktop`) and Docker socket access (`oci`, `db`). | Repos whose toolchain is already encapsulated in `mise.toml`. |
| **Custom `.devcontainer/Dockerfile` / Compose Dev Container** | Full OS package control (`apt`/`dnf`, `setfacl` umask fixes, pre-warmed caches, sidecar Postgres/Redis). | Duplicates toolchain installation between `Dockerfile`, CI, and laptop docs; slower to maintain across OS updates. | Heavy C/C++/systems stacks (e.g., CPython) or multi-service DB development. |
| **Committed `.vscode/{settings,extensions}.json` + `.editorconfig` *(adopted)*** | Gives every contributor one-click recommended extensions and repo-scoped formatter settings without overwriting personal global settings; `.editorconfig` covers non-VS Code editors. | Stale extension IDs or POSIX-only interpreter paths (`.venv/bin/python`) break Windows contributors or fight unselected extensions. | Teams using VS Code, Cursor, or Dev Containers alongside CLI editors. |

### Open-Source Repository Benchmarks (Read Directly from Live Files on `2026-11-24`)

Seven actively maintained open-source repositories were inspected directly from their live repository configurations:

| Repository | Git Hooks & Hygiene | Editor & Dev Container Setup | Key Observations |
| :--- | :--- | :--- | :--- |
| **[`astral-sh/ruff`](https://github.com/astral-sh/ruff/blob/main/.pre-commit-config.yaml)** | `.pre-commit-config.yaml` (166 lines, `priority: 0` for `prek` concurrency, SHA-pinned `pre-commit-hooks` `v6.0.0`, `typos`, `zizmor`, `actionlint` manual stage), [`.gitattributes`](https://github.com/astral-sh/ruff/blob/main/.gitattributes) (`* text=auto eol=lf`, explicit `eol=crlf`/`cr` fixtures, `linguist-generated=true`), [`.git-blame-ignore-revs`](https://github.com/astral-sh/ruff/blob/main/.git-blame-ignore-revs) (42 lines) | [`.editorconfig`](https://github.com/astral-sh/ruff/blob/main/.editorconfig) (`root = true`, `indent_size = 2`, 4 for `rs,py,pyi,toml`, `.snap` no trim), [`.vscode/settings.json`](https://github.com/astral-sh/ruff/blob/main/.vscode/settings.json) (10 lines), `.devcontainer/devcontainer.json` (Cargo cache volume + `postCreateCommand`) | Uses `prek` `priority: 0` on `.pre-commit-config.yaml` while preserving upstream YAML compatibility; marks generated schemas `-diff linguist-generated=true`. |
| **[`jdx/mise`](https://github.com/jdx/mise/blob/main/hk.pkl)** | [`hk.pkl`](https://github.com/jdx/mise/blob/main/hk.pkl) (186 lines, `hk@2.0.0`, invokes `mise x oxfmt -- ...`, `shfmt -w -s`, `taplo`), [`.gitattributes`](https://github.com/jdx/mise/blob/main/.gitattributes) (`.mise/locks/** -text`, `linguist-vendored`, `linguist-generated=true`), `.gitignore` | [`.editorconfig`](https://github.com/jdx/mise/blob/main/.editorconfig) (`switch_case_indent = true`, `simplify = true`, 2 spaces for shell), no committed `.vscode/` or `.devcontainer/` | Explicitly documents why `.mise/locks/** -text` is needed if `* text=auto eol=lf` were absent; keeps `hk.pkl` fast by leaving `clippy` out of pre-commit. |
| **[`fastapi/fastapi`](https://github.com/fastapi/fastapi/blob/master/.pre-commit-config.yaml)** | `.pre-commit-config.yaml` (114 lines, SHA-pinned `v6.0.0` `pre-commit-hooks` + `typos` + local `uv run ruff`/`mypy`/`ty` hooks) | [`.gitignore`](https://github.com/fastapi/fastapi/blob/master/.gitignore) ignores `.vscode` and `.idea` completely; no `.editorconfig` or `.devcontainer/` | Deliberately keeps editor config personal by ignoring `.vscode`, relying solely on `pre-commit` + CI for formatting enforcement. |
| **[`python/cpython`](https://github.com/python/cpython/blob/main/.gitattributes)** | `.pre-commit-config.yaml` (158 lines, SHA-pinned `ruff-pre-commit`, `v6.0.0` `pre-commit-hooks`), [`.gitattributes`](https://github.com/python/cpython/blob/main/.gitattributes) (`[attr]generated linguist-generated=true diff=generated`, `diff=cpp`/`python`/`markdown`, `[attr]noeol -text`) | [`.editorconfig`](https://github.com/python/cpython/blob/main/.editorconfig) (15 lines, 3-space `.rst`), [`.devcontainer/devcontainer.json`](https://github.com/python/cpython/blob/main/.devcontainer/devcontainer.json) (uses `onCreateCommand`, `updateContentCommand`, and `postCreateCommand` with `setfacl` umask fix) | Uses `.gitattributes` `diff=python`/`diff=markdown` hunk headers and `[attr]generated`; separates container creation (`onCreateCommand`) from prebuildable build (`updateContentCommand`). |
| **[`biomejs/biome`](https://github.com/biomejs/biome/blob/main/.devcontainer/devcontainer.json)** | No `.pre-commit-config.yaml`; [`.gitattributes`](https://github.com/biomejs/biome/blob/main/.gitattributes) (150 lines, `* text=auto eol=lf` + `linguist-generated=true`), [`.gitignore`](https://github.com/biomejs/biome/blob/main/.gitignore) ignores `.vscode/*`, `.zed/*`, `.claude` | [`.editorconfig`](https://github.com/biomejs/biome/blob/main/.editorconfig) (17 lines, `indent_style = tab` default, space for `yml/md/rs/json`), `.devcontainer/devcontainer.json` (24 lines, `CARGO_TARGET_DIR=/tmp/biome-target`, `hostRequirements.storage: "48gb"`) | Uses `containerEnv` + `hostRequirements` in `devcontainer.json` to keep Cargo build trees fast and prevent out-of-disk Codespaces failures. |
| **[`copier-org/copier`](https://github.com/copier-org/copier/blob/master/.vscode/settings.json)** | `.pre-commit-config.yaml` (73 lines, local `editorconfig-checker`, `biome`, `ruff`, `tombi`, `rumdl`, `commitizen`), `.gitignore` | [`.editorconfig`](https://github.com/copier-org/copier/blob/master/.editorconfig) (16 lines), `.vscode/settings.json` (uses `tombi-toml.tombi` for `[toml]`), [`.devcontainer/devcontainer.json`](https://github.com/copier-org/copier/blob/master/.devcontainer/devcontainer.json) (Dockerfile + `postStartCommand` running `mise install --locked`) | Runs `editorconfig-checker` in hooks, uses `tombi-toml.tombi` instead of `even-better-toml`, and sets `python.defaultInterpreterPath: "${workspaceFolder}/.venv/bin/python"`. |
| **[`pydantic/pydantic`](https://github.com/pydantic/pydantic/blob/main/.pre-commit-config.yaml)** | `.pre-commit-config.yaml` (59 lines, `no-commit-to-branch`, `yamlfmt`, `zizmor`, `pygrep` `invisible-unicode` check), [`.git-blame-ignore-revs`](https://github.com/pydantic/pydantic/blob/main/.git-blame-ignore-revs) (15 lines) | [`.gitignore`](https://github.com/pydantic/pydantic/blob/main/.gitignore) ignores `.vscode/` and `.idea/`; no `.editorconfig` or `.devcontainer/` | Demonstrates lightweight `pygrep` invisible-Unicode hook and disciplined `.git-blame-ignore-revs` tracking across Black -> Ruff -> markdownlint migrations. |

### Failure Modes, Incidents & Empirical Evidence

- **Git clone & hook execution CVEs (`2024–2026`):**
  - **[`CVE-2024-32002` (`GHSA-8h77-4q3w-gfgv`, `2024-05-14`)](https://github.com/git/git/security/advisories/GHSA-8h77-4q3w-gfgv):** Symlink + case-insensitive filesystem path confusion during `git clone --recurse-submodules` allowed writing executable hooks directly into `.git/hooks/`, triggering RCE on clone.
  - **[`CVE-2025-48384` (`GHSA-vwqx-4fm8-6qc9`, `2025-07-08`)](https://github.com/git/git/security/advisories/GHSA-vwqx-4fm8-6qc9):** Unquoted trailing `\r` in Git config writes caused submodule path misinterpretation and arbitrary file writes into `.git/hooks/` (RCE on clone on Linux/macOS; patched in Git `2.50.1`).
  - **[`CVE-2026-111760` (`GHSA-vp2w-7xxj-jvxr`, `2026-11-10`)](https://github.com/git/git/security/advisories/GHSA-vp2w-7xxj-jvxr):** Cache-entry pathname length overflow allowed even **non-recursive** clones of malicious repositories to replace `.git` with an attacker-controlled gitfile and execute code via `core.fsmonitor` on `git status` (patched in Git `2.50.2`–`2.56.1`).
- **VS Code Workspace Trust bypasses via `.vscode/settings.json` & `.vscode/mcp.json` (`2026-11-10`):**
  - **[`CVE-2026-121663` (`GHSA-x5cm-xmvw-73rv`)](https://github.com/microsoft/vscode/security/advisories/GHSA-x5cm-xmvw-73rv):** A non-object value at a settings-group key in `.vscode/settings.json` wiped `security.workspace.trust.enabled`, auto-launching workspace MCP servers without a trust prompt (patched in VS Code `1.145.3`).
  - **[`CVE-2026-121662` (`GHSA-fp22-hgv9-mq6q`)](https://github.com/microsoft/vscode/security/advisories/GHSA-fp22-hgv9-mq6q):** A `__proto__` key in `.vscode/mcp.json` or `.vscode/settings.json` polluted `Object.prototype` during settings merge, executing workspace MCP servers even inside Restricted Mode (patched in VS Code `1.145.3`).
  - **[`CVE-2026-119985` (`GHSA-g3fj-wc2g-v3j5`)](https://github.com/microsoft/vscode/security/advisories/GHSA-g3fj-wc2g-v3j5):** Network workspace trust bypass in VS Code `< 1.145.3`. *Implication:* Workspace editor configs must stay minimal, audited, and protected by `CODEOWNERS` and agent guards.
- **`prek` vs. `pre-commit` empirical benchmark ([`prek` Benchmarks, `2026-10-05`](https://github.com/j178/prek/blob/master/docs/benchmark.md)):** Measured on macOS (`Apple M3 Pro`, 12 cores, 960 files, 13 hooks from `pre-commit-hooks` `v6.0.0`, `prek 0.5.5` vs `pre-commit 4.6.1`, pooled median of 30 runs): upstream `pre-commit` took `1,942 ms`; `prek` with `PREK_NO_FAST_PATH=1` took `1,534 ms` (-21%); automatic fast path dropped runtime to `105 ms` (14.59x speedup over `1,534 ms`); priority scheduling dropped it to `94 ms`; splitting into two concurrent projects reached `80 ms` (24.29x faster than `pre-commit`). Critically, `pre-commit` ran `14` `git diff` calls across 13 hooks vs `0` in `prek`'s fast path (when all hook mutation outcomes are known).
- **Missing `.git-blame-ignore-revs` crashes `git blame` (verified locally `2026-11-24` on Apple Git `2.39.5`):** When `blame.ignoreRevsFile` is set to `.git-blame-ignore-revs` without `:(optional)` (unavailable before Git `2.52.0`), an empty/comment-only `.git-blame-ignore-revs` exits `0`, whereas deleting `.git-blame-ignore-revs` causes `git blame` to fail with exit `128` (`fatal: could not open object name list: .git-blame-ignore-revs`).
- **Case-insensitive APFS `Icon?` vs `icons/` collision:** macOS Finder creates `Icon\r` files inside customized folders ([`github/gitignore` `Global/macOS.gitignore`](https://github.com/github/gitignore/blob/main/Global/macOS.gitignore) uses `Icon[\r]` to avoid matching normal files). Using `Icon?` instead avoids putting literal carriage returns in `.gitignore` (which `mixed-line-ending --fix=lf` would strip), but on case-insensitive macOS APFS `Icon?` also matches a 5-letter `icons/` directory—requiring an explicit `!icons/` negation (see [`blocks/core/gitignore.jinja:13-16`](../../blocks/core/gitignore.jinja)).
- **Windows CRLF corruption of lockfile sidecars:** [`jdx/mise`'s `.gitattributes`](https://github.com/jdx/mise/blob/main/.gitattributes) notes that CRLF checkout conversion corrupts `.mise/locks/**` digests unless `* text=auto eol=lf` or `-text` is enforced.

### What Changed in the Last 12 Months (`Nov 2025 – Nov 2026`)

1. **`prek` (`v0.5.11`, `2026-11-16`):** Rapidly matured into the standard Rust drop-in replacement for `pre-commit`, adding 33 `repo: builtin` hooks, 22 automatic fast-path hooks, priority concurrency, workspace mode, `prek update --cooldown-days`, and `prek util yaml-to-toml`.
2. **Parallel hook alternatives (`jdx/hk` `v2.14.0`, `lefthook` `v2.2.3`):** `hk` introduced lock-protected parallel linters in Pkl plus `hk install --global` (Git `2.54+`) and packslip agent skills; `lefthook` reached `v2.2.3` (`2026-11-24`).
3. **Git `2.52`–`2.56` & `CVE-2026-111760`:** Git `2.52.0` added `:(optional)` for path configs (`blame.ignoreRevsFile`), Git `2.54.0`–`2.55.0` added config-based parallel hooks, `git/git` `master` documented default root `.git-blame-ignore-revs` lookup, and `CVE-2026-111760` (`2026-11-10`) showed non-recursive clone RCEs.
4. **VS Code `1.145.3` security & extension shifts (`2025–2026`):** November 2026 patched three Workspace Trust bypasses (`CVE-2026-121663`, `CVE-2026-121662`, `CVE-2026-119985`); `docker.docker` (`v0.19.1`) split from `ms-azuretools.vscode-containers`; `astral-sh.ty` (`2026.112.0`), `oxc.oxc-vscode` (`oxlint_v1.95.0`), and `tombi-toml.tombi` matured as Rust-backed IDE integrations while `tamasfe/taplo` saw no releases after `0.10.0` (`2025-05-23`).
5. **Dev Container ecosystem shifts:** `devcontainers/images` `base-ubuntu` (`v3.0.14`) added `ubuntu-26.04` (`resolute`), while `devcontainers-extra/features` published [Issue #244](https://github.com/devcontainers-extra/features/issues/244) warning of maintainer bandwidth limits and Debian/Ubuntu focus.

### Derivations & Design Rules (`D1`–`D6`, `R1`–`R6`)

- **Derivations:**
  - **`D1` (`Fact · H`):** `prek` executes 22 `pre-commit-hooks` checks natively at Rust speed (`105 ms` vs. `1,942 ms` in benchmark; `0` vs. `14` `git diff` calls) while keeping `.pre-commit-config.yaml` compatible with upstream `pre-commit` and Renovate.
  - **`D2` (`Inference · H`):** Unpinned `uvx pre-commit` introduces non-deterministic drift into `CORE_HOOKS=pre-commit` compatibility tests, whereas exact pinning (`uvx pre-commit==4.7.0`) restores reproducibility parity with `mise.toml`.
  - **`D3` (`Observed · H`):** T27 updated `.editorconfig` to place `[*.{py,pyi}]` / `.config/mise/tasks/` overrides cleanly for all 17 Python files (`4` `_*.py` + `13` PEP 723 tasks) and use `shfmt` `v3.14.1`'s `language_dialect` / `case_indent`.
  - **`D4` (`Observed · H`):** Block-scoping `.vscode/settings.json` prevents Python/Docs clutter in `minimal` renders, cross-OS `${workspaceFolder}/.venv` avoids POSIX path failures on Windows, `.gitattributes` `diff=` drivers and scoped `*.pyi` improve diffs and Linguist stats, and unconditional `blame.ignoreRevsFile` protects macOS Apple Git `2.39.5` (which lacks `:(optional)`).
  - **`D5` (`Fact · H`):** Running `mise run setup` inside `updateContentCommand` populates GitHub Codespaces prebuilds before user assignment, matching `ubuntu-26.04` (`includes/ci.jinja:66`) while `oci`/`db` containers add `docker-outside-of-docker:1` and container image updates pin digests via Renovate/Dependabot.
  - **`D6` (`Fact · H`):** 2024–2026 Git and VS Code CVEs (`CVE-2024-32002`, `CVE-2025-48384`, `CVE-2026-111760`, `CVE-2026-121663`, `CVE-2026-121662`, `CVE-2026-119985`) confirm `.git/hooks/`, `.vscode/`, `.gitattributes`, `.config/mise/`, and `.devcontainer/` are executable trust boundaries.
- **Design Rules (`R1`–`R6`):**
  - **`R1` (`D1`, `D2` · `Recommendation · H`):** Drive staged hooks via `mise` verbs on YAML-compatible `prek` at root `.pre-commit-config.yaml` with `--markdown-linebreak-ext=md`, mirror the 8 `pre-commit-hooks` cleanly in `core-quality` (`C1`), and settle `CORE_HOOKS=pre-commit` pinning vs. retirement (`C2`).
  - **`R2` (`D3` · `Done in T27 · H`):** Keep `.editorconfig` covering all 17 Python files/tasks under `.config/mise/tasks/` with `language_dialect` / `case_indent` (`G1`/`G2` resolved by T27; guard via regression test).
  - **`R3` (`D4` · `Recommendation · H`):** Keep `.vscode/` strictly declarative and block-scoped, protect Markdown hard breaks (`"[markdown]"."files.trimTrailingWhitespace": false`), use cross-OS `${workspaceFolder}/.venv`, add JSX/TSX in `node` (`[jsonc]` & `tombi-toml.tombi` landed by T27), and add `marimo-team.vscode-marimo` in `notebooks`.
  - **`R4` (`D4` · `Recommendation · H`):** Keep `* text=auto eol=lf`, add language `diff=` drivers + `*.wasm binary` + `.config/mise/locks/** linguist-generated=true`, scope `*.pyi` to `python-ext`, trim `.gitignore` loop blank lines, anchor `/out/`, keep `Icon?` + `!icons/`, and keep unconditional `blame.ignoreRevsFile`.
  - **`R5` (`D5` · `Recommendation · H`):** Upgrade Dev Container base to `ubuntu-26.04` (matching CI's `ci.pinned.linux`), layer `docker-outside-of-docker:1` for `oci`/`db`, run `mise run setup` in `updateContentCommand`, and pin digests across Renovate/Dependabot (`C3`). *Watch item:* Replace `devcontainers-extra/features/mise:1` if `#244` stalls upstream.
  - **`R6` (`D6` · `Fact · H`):** Keep `.pre-commit-config.yaml`, `.gitattributes`, `.config/mise/**`, and `.devcontainer/**` protected under `CODEOWNERS` and `.config/agents.toml`, with zero `.vscode/tasks.json` or `initializeCommand`.

### Verified Primary Sources & General References

| Source / Spec | Type | Version / Date | Accessed | URL | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`j178/prek` Releases & Docs** | Official Docs / Releases | `v0.5.11` (`2026-11-16`) | `2026-11-24` | <https://github.com/j178/prek/blob/master/docs/configuration.md> | Config precedence (`prek.toml` vs `.pre-commit-config.yaml`), workspace mode, `--config`. |
| **`prek` Built-in Hooks & Reference** | Official Docs | `master` | `2026-11-24` | <https://github.com/j178/prek/blob/master/docs/reference/built-in-hooks.md> | 33 `repo: builtin` hooks, 22 automatic fast-path hooks, cloning behavior ([`built-in-hooks.md`](https://github.com/j178/prek/blob/master/docs/built-in-hooks.md)). |
| **`prek` Differences & Compatibility** | Official Docs | `master` | `2026-11-24` | <https://github.com/j178/prek/blob/master/docs/diff.md> | `prek` vs `pre-commit` CLI, `--cooldown-days`, `yaml-to-toml`, `hazmat` omission ([`compatibility.md`](https://github.com/j178/prek/blob/master/docs/compatibility.md)). |
| **`prek` Benchmarks** | Empirical Study | `2026-10-05` (`prek 0.5.5`) | `2026-11-24` | <https://github.com/j178/prek/blob/master/docs/benchmark.md> | `1,942 ms` -> `105 ms` -> `80 ms` timings; 14 vs 0 `git diff` calls. |
| **`pre-commit` & `pre-commit-hooks`** | Official Repo / Manifest | `v4.7.0` / `v6.0.0` | `2026-11-24` | <https://github.com/pre-commit/pre-commit-hooks/blob/v6.0.0/.pre-commit-hooks.yaml> | Hook IDs (`check-added-large-files`, `trailing-whitespace`, `check-illegal-windows-names`, etc.). |
| **`jdx/hk` & `evilmartians/lefthook`** | Official Repo READMEs | `v2.14.0` / `v2.2.3` | `2026-11-24` | <https://github.com/jdx/hk/blob/main/README.md> | Pkl config, file locks, `hk install --global`; [`lefthook` README](https://github.com/evilmartians/lefthook/blob/master/README.md). |
| **`mise generate git-pre-commit` & `devcontainer`** | Official Docs / Source | `v2026.11.14` (`2026-11-24`) | `2026-11-24` | <https://github.com/jdx/mise/blob/main/docs/cli/generate/git-pre-commit.md> | Hook shim (`STAGED`, `MISE_PRE_COMMIT=1`); [`devcontainer.md`](https://github.com/jdx/mise/blob/main/docs/cli/generate/devcontainer.md), [`devcontainer.rs`](https://github.com/jdx/mise/blob/main/src/cli/generate/devcontainer.rs), [`ide-integration.md`](https://github.com/jdx/mise/blob/main/docs/ide-integration.md). |
| **EditorConfig Specification** | Official Spec | `master` | `2026-11-24` | <https://github.com/editorconfig/specification/blob/master/index.rst> | `root = true`, section globs, `unset`, last-match-wins precedence. |
| **`shfmt(1)` Manual (`mvdan/sh`)** | Official Man Page | `v3.14.1` (`2026-09-06`) | `2026-11-24` | <https://github.com/mvdan/sh/blob/master/cmd/shfmt/shfmt.1.scd> | EditorConfig support; `language_dialect` & `case_indent` superseding `shell_variant` & `switch_case_indent`. |
| **Git `gitattributes`, `gitignore`, `git-blame` & RelNotes** | Official Specs | Git `2.52`–`2.56` | `2026-11-24` | <https://github.com/git/git/blob/master/Documentation/gitattributes.adoc> | `text=auto eol=lf`, `export-ignore`, `export-subst`, `diff=`; [`gitignore.adoc`](https://github.com/git/git/blob/master/Documentation/gitignore.adoc), [`git-blame.adoc`](https://github.com/git/git/blob/master/Documentation/git-blame.adoc), [`config/blame.adoc`](https://github.com/git/git/blob/master/Documentation/config/blame.adoc), [`RelNotes/2.52.0`](https://github.com/git/git/blob/master/Documentation/RelNotes/2.52.0.adoc), [`2.54.0`](https://github.com/git/git/blob/master/Documentation/RelNotes/2.54.0.adoc), [`2.55.0`](https://github.com/git/git/blob/master/Documentation/RelNotes/2.55.0.adoc). |
| **GitHub Linguist Overrides** | Official Docs | `v9.7.0` (`2026-08-26`) | `2026-11-24` | <https://github.com/github-linguist/linguist/blob/main/docs/overrides.md> | `linguist-generated`, `linguist-documentation`, `linguist-vendored`, `linguist-language`. |
| **Dev Container Specification & Reference** | Official Spec | `main` | `2026-11-24` | <https://github.com/devcontainers/spec/blob/main/docs/specs/devcontainer-reference.md> | Lifecycle order, `containerEnv` vs `remoteEnv`, `waitFor`, `${containerWorkspaceFolder}` ([`devcontainerjson-reference.md`](https://github.com/devcontainers/spec/blob/main/docs/specs/devcontainerjson-reference.md)). |
| **Dev Container Base Image & Features** | Official Manifests | `v3.0.14` / `1.10.3` / `1.0.0` | `2026-11-24` | <https://github.com/devcontainers/images/blob/main/src/base-ubuntu/manifest.json> | Ubuntu tags (`noble`, `resolute`); [`docker-outside-of-docker`](https://github.com/devcontainers/features/blob/main/src/docker-outside-of-docker/devcontainer-feature.json); [`devcontainers-extra` mise](https://github.com/devcontainers-extra/features/blob/main/src/mise/devcontainer-feature.json) & [Issue #244](https://github.com/devcontainers-extra/features/issues/244). |
| **Renovate `pre-commit` & `devcontainer` Managers** | Official Docs | `main` | `2026-11-24` | <https://github.com/renovatebot/renovate/blob/main/lib/modules/manager/pre-commit/readme.md> | Opt-in `pre-commit`, `# frozen:` preservation; [`devcontainer` manager](https://github.com/renovatebot/renovate/blob/main/lib/modules/manager/devcontainer/readme.md). |
| **VS Code Extension Docs & Manifests** | Official Docs / Repos | `2025–2026` | `2026-11-24` | <https://github.com/hverlin/mise-vscode/blob/main/README.md> | [`ty-vscode`](https://github.com/astral-sh/ty-vscode/blob/main/README.md) (`python.languageServer: "None"`), [`docker/vscode-extension`](https://github.com/docker/vscode-extension/blob/main/README.md) (`v0.19.1`), [`taplo` `package.json`](https://github.com/tamasfe/taplo/blob/master/editors/vscode/package.json). |
| **Git & VS Code Security Advisories** | Security Advisories | `2024–2026` | `2026-11-24` | <https://github.com/git/git/security/advisories/GHSA-vp2w-7xxj-jvxr> | `CVE-2026-111760`, [`CVE-2025-48384`](https://github.com/git/git/security/advisories/GHSA-vwqx-4fm8-6qc9), [`CVE-2024-32002`](https://github.com/git/git/security/advisories/GHSA-8h77-4q3w-gfgv); VS Code [`CVE-2026-121663`](https://github.com/microsoft/vscode/security/advisories/GHSA-x5cm-xmvw-73rv), [`CVE-2026-121662`](https://github.com/microsoft/vscode/security/advisories/GHSA-fp22-hgv9-mq6q), [`CVE-2026-119985`](https://github.com/microsoft/vscode/security/advisories/GHSA-g3fj-wc2g-v3j5). |
| **`github/gitignore` `macOS.gitignore`** | Reference Template | `main` | `2026-11-24` | <https://github.com/github/gitignore/blob/main/Global/macOS.gitignore> | `Icon[\r]` pattern for macOS custom folder icons. |
| **OSS Benchmarks (7 Live Repos)** | Production Configs | `2026-11-24` | `2026-11-24` | <https://github.com/astral-sh/ruff/blob/main/.pre-commit-config.yaml> | Also `jdx/mise`, `fastapi/fastapi`, `python/cpython`, `biomejs/biome`, `copier-org/copier`, `pydantic/pydantic` (URLs linked in Benchmark table above). |

### Unverified Leads

The items below were encountered in searches or inferred from repository structure, could not be opened directly at their primary source in this session, and are **not** used as factual claims anywhere in this brief:

- **`mkhl.shfmt` exact release version and date:** `https://codeberg.org/mkhl/vscode-shfmt` and the VS Code Marketplace returned `403` under sandbox egress policy (`api.github.com/repos/mkhl/vscode-shfmt` returned Not Found).
- **Exact `package.json` setting schemas for `oxc.oxc-vscode`, `rvben.rumdl`, and `exiasr.vscode-hadolint`:** The probed GitHub blob paths did not resolve to raw manifests; `oxc.configPath` and `oxc.fmt.configPath` appeared in web-search summaries only.
- **Exact Git release version that first ships default root `.git-blame-ignore-revs` lookup:** `git/git` `master` `Documentation/config/blame.adoc` describes fallback to root `.git-blame-ignore-revs`, while `Documentation/RelNotes/2.56.0.adoc` did not list that change; the target release tag remains unverified.

---

## Stage B — Current Repository Audit & Gap Analysis *(Re-Verified `2026-11-29` Post-`T01`–`T27` & CI Cleanup)*

### Audited Repository Artifacts

- **Templates (`template/`):**
  - `template/.pre-commit-config.yaml.jinja` *(restored to root from `.config/.pre-commit-config.yaml` in `T01`)*
  - `template/.editorconfig.jinja` *(`G1` & `G2` already resolved by `T27`)*
  - `template/.gitattributes.jinja`
  - `template/.gitignore.jinja`
  - `template/.git-blame-ignore-revs.jinja`
  - `template/.vscode/settings.json.jinja`, `template/.vscode/extensions.json.jinja`
  - `template/.devcontainer/devcontainer.json.jinja`
  - `template/.config/mise/config.toml.jinja`, `template/docs/DEVELOPING.md.jinja`, `template/REUSE.toml.jinja`, `template/.config/agents.toml.jinja`
  - `template/.config/mise/tasks/core/{_lib.sh,format,lint}.jinja`, `template/.config/mise/tasks/{% if 'python' in enabled_blocks %}python{% endif %}/format.jinja`, `template/.config/mise/tasks/repo/gen.jinja`
  - `template/.github/workflows/{ci,pr,weekly}.yml.jinja`, `includes/ci.jinja` *(zero-SaaS `bullfrog`, `ubuntu-slim` gates, `ci.pinned.linux = "ubuntu-26.04"`, `renovate` / `dependabot` toggle)*
- **Blocks & Generator Plumbing (`blocks/`, `extensions/`, `copier.yml`, `src/`):**
  - `blocks/*/block.toml` (all 15 blocks, especially `[editor]`, `[[swap]]`, and `system` in `core`, `docs`, `python`, `rust`, `node`, `oci`, `notebooks`, `desktop`)
  - `blocks/core/{gitignore,mise.toml,tools.toml}.jinja` *(`T27` migrated `taplo` -> `tombi`, moved `oxfmt`/`oxc` + `[jsonc]` to `core`, retired `mdformat` swap)*, `blocks/core/ci/quality.yml.jinja`
  - `extensions/blocks.py` (`editor_config`, `order_blocks`), `copier.yml` (`_skip_if_exists`, `_tasks`), `src/template_tools/selfhost.py` (`SELF_HOSTED`, `PROJECT_OWNED`)
- **Self-Hosted Root Copies & Snapshots:**
  - `.pre-commit-config.yaml`, `.editorconfig`, `.gitattributes`, `.gitignore`, `.git-blame-ignore-revs`, `.vscode/{settings,extensions}.json`, `.devcontainer/devcontainer.json`, `.config/mise/config.toml`, `.config/rumdl.toml`, `.config/agents.toml`
  - `tests/snapshots/polyglot/{.pre-commit-config.yaml,.editorconfig,.gitattributes,.gitignore,.vscode/*,.devcontainer/devcontainer.json,.config/mise/tasks/*}`
- **Tests & Finished Cross-Docs Audited (`T01`–`T26`):**
  - `tests/integration/test_root_files.py`, `tests/integration/test_render_structure.py`, `tests/renders/test_render_verbs.py`
  - `docs/concepts/files/developing.md` (`L68` `postCreateCommand`), `docs/concepts/workflows/ci-pipeline-and-pr-checks.md` (`L101` `core-quality`), `docs/concepts/architecture/repo-structure.md` (`L135,156` `.devcontainer/**` protection & `taplo`), `docs/concepts/tooling/mise-and-standard-verbs.md` (`L100` retired `mdformat` swap)

### PRD Task Row Corrections (Verified Against Live Repo `2026-11-29`)

1. **`.pre-commit-config.yaml` restored to root:** `mise.toml` -> `.config/mise/config.toml`, `.mise/tasks/**` -> `.config/mise/tasks/**`, and `renovate.yml` -> `dependencies.yml`, while `.pre-commit-config.yaml` stayed/returned to root for zero-flag `prek`/`pre-commit` invocation (`T01`, `test_render_structure.py:349-350`).
2. **`"block-merged VS Code & Dev Containers"`:** Partially landed—`template/.devcontainer/devcontainer.json.jinja:12-32` merges `rust:1` and `onCreateCommand` apt `system` packages; `docker-outside-of-docker:1` (`oci`/`db`), `updateContentCommand` (Codespaces prebuilds), and matching CI's newly pinned `ubuntu-26.04` remain for `T28`.
3. **`"mise + prek CI-matched hooks"`:** `check-fast` matches CI tools, whereas the 8 `pre-commit-hooks` run locally only until `D1.2: B` (`C1`) wires them cleanly into `core-quality`.
4. **Scope `R+B` & `T27` overlaps already landed:** `T27` already fixed `.editorconfig` (`G1`/`G2` across all 17 Python files + `shfmt` v3 keys), migrated `taplo` -> `tombi = "1.11.3"` (`tombi-toml.tombi` in `core`), moved `oxfmt`/`oxc` (`[jsonc]`) into `core`, and retired `CORE_MARKDOWN=mdformat`.

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Git hooks runner & config** | Fast single-binary runner (`prek`) invoking repo task verbs + SHA-pinned `pre-commit-hooks`; YAML kept compatible if `pre-commit` swap exists. | `blocks/core/tools.toml.jinja:7` pins `prek = "0.5.11"`; `blocks/core/mise.toml.jinja:19-36` installs `.git/hooks/pre-commit` via `mise generate git-pre-commit --write --task hooks:run` against root `.pre-commit-config.yaml`; `template/.pre-commit-config.yaml.jinja:15-49` SHA-pins `pre-commit-hooks` `v6.0.0` (`# frozen: v6.0.0`) + local `mise run format`, `check:fast`, and `gitleaks`; `template/.config/mise/tasks/repo/gen.jinja:343-347,452-454` enables Renovate's `pre-commit` manager in `toolchain`. | **Minor** (`G3`): `trailing-whitespace` has no `--markdown-linebreak-ext=md` (contradicts `.editorconfig:22-23`), and line 14 comment inaccurately states `prek` runs `pre-commit-hooks` "without cloning the repo" (fast path still clones for fallback per `prek` docs). | Adding `--markdown-linebreak-ext=md` aligns hooks with `.editorconfig` and `rumdl` without breaking `pre-commit` compatibility. |
| **`CORE_HOOKS=pre-commit` swap** | Pin fallback tools explicitly or retire un-locked `uvx` swaps. | `blocks/core/mise.toml.jinja:28-35` runs unpinned `uvx pre-commit run "$@"` (using `CORE_HOOKS_ALL=1` for `--all-files`); `template/.github/workflows/weekly.yml.jinja` tests the swap weekly. *(Note: `T27` retired `CORE_MARKDOWN=mdformat`.)* | **Minor** (`G4`): `uvx pre-commit` pulls latest unpinned release rather than a pinned version (contrast with `prek = "0.5.11"`). | Pinning (`uvx pre-commit==4.7.0 run "$@"`) + Renovate regex (`C2: A`) or retiring the swap (`C2: C`) eliminates floating `uvx` installs. |
| **Hook vs. CI parity** | Keep commits fast while matching CI quality tools; prevent silent bypasses. | `check-fast` (`CHANGED_ONLY=1`) runs `format --check ::: lint ::: types`, matching CI's tools; the 8 `pre-commit-hooks` hygiene checks run locally only (`blocks/core/ci/quality.yml.jinja:19-20`). Also, `prek` ignores `.gitattributes` `skip-checks` (`selfhost.py:203-214` adds a regex `exclude:` overlay instead). | **Gap Approved for Closure** (`G10` / `D1.2: B`): Maintainer selected mirroring the 8 hygiene hooks in `core-quality` CI (`C1` confirms concise wiring). | Scoping CI invocation via `SKIP=format,check-fast,gitleaks` avoids duplicating `format`/`lint`/`gitleaks`. |
| **EditorConfig & `shfmt`** | Accurate per-language indentation; current `shfmt` EditorConfig keys. | `template/.editorconfig.jinja:26-36` *(updated in `T27`)* now uses `language_dialect = bash`, `case_indent = true`, and covers `*.py,**/*.py` plus all 13 PEP 723 extensionless Python tasks. | **Resolved by `T27`** (`G1`, `G2`): All 17 Python files/tasks under `.config/mise/tasks/` are now `indent_style = space`, `indent_size = 4`. | Keep guarded via integration assertion (`D3.1: A`). |
| **`.gitattributes` & `skip-checks`** | Explicit `* text=auto eol=lf`, binary extensions, Linguist overrides, `export-ignore`/`export-subst`, and language `diff=` drivers. | `template/.gitattributes.jinja:7-107` sets `* text=auto eol=lf`, 12 binary extensions, `linguist-generated=true` (lockfiles, `.github/SECRETS.md`, `openapi.json`, derived agent configs), `export-subst` on `.git_archival.txt`, per-block `export-ignore`, and `docs/** linguist-documentation=true`. | **Minor** (`G9`): Omits language `diff=` drivers (`*.py diff=python`, `*.rs diff=rust`, `*.md diff=markdown`, `*.sh diff=bash`), omits `*.wasm binary` (`wasm` block) and `.config/mise/locks/** linguist-generated=true`, and marks all `*.pyi` generated globally (`template/.gitattributes.jinja:26`) even without `python-ext`. | Adding `diff=` drivers improves `git diff` hunk headers; scoping `*.pyi` and adding `*.wasm binary` sharpens Linguist stats with negligible cost. |
| **`.gitignore`** | Clean merged ignores without blank-line bloat or overly broad rules. | `template/.gitignore.jinja:8-13` includes `blocks/<name>/gitignore.jinja` above `# >>> template:repo-gen`; `blocks/core/gitignore.jinja:15-16` avoids `Icon[\r]` via `Icon?` + `!icons/`; `blocks/core/gitignore.jinja:84` has unanchored `out/`. | **Minor** (`G5`): Only `core` provides `gitignore.jinja`, so the Jinja loop emits consecutive blank lines before `# >>> template:repo-gen`; `out/` under JetBrains matches any directory named `out/`. | Using `{%- include ... ignore missing %}` trims trailing blank lines; anchoring `/out/` prevents accidental ignores of source `out/` folders. |
| **`.git-blame-ignore-revs`** | Committed ignore file read by GitHub Web UI and `blame.ignoreRevsFile`. | `template/.git-blame-ignore-revs.jinja` (`_skip_if_exists` in `copier.yml:24`) seeds comment-only file; `blocks/core/mise.toml.jinja:12` runs `git config blame.ignoreRevsFile .git-blame-ignore-revs`. | **None / Keep** (`G12`): Works on Git `2.23+` (incl. macOS Apple Git `2.39.5`) and GitHub Web UI; `:(optional)` requires Git `2.52.0+` and fails on macOS `/usr/bin/git` if unsupported. | Keeping unconditional relative path with committed `_skip_if_exists` file is strictly more portable than `:(optional)`. |
| **`.vscode/` settings & extensions** | Declarative block-merged settings/extensions; cross-OS interpreter paths; zero auto-run tasks. | `extensions/blocks.py:505-535` merges `[editor]` across blocks. `T27` already migrated `blocks/core/block.toml` to `tombi-toml.tombi` + `oxc.oxc-vscode` (`[json]`/`[jsonc]`/`[json5]`). | **Minor/Moderate** (`G8`, `G11`): `core` still puts `**/.venv`, `**/__pycache__`, `site`, `.lycheecache` in `files.exclude`/`search.exclude` and omits `"[markdown]"."files.trimTrailingWhitespace": false`; `python` hardcodes `.venv/bin/python` & redundant `python.languageServer: "None"`; `node` omits `[javascriptreact]`/`[typescriptreact]`; `notebooks` lacks `marimo-team.vscode-marimo`. | Narrowed by `T27`: move Python/Docs excludes to owning blocks, add `[markdown]` trim override, fix `python` & React formatters, and add `vscode-marimo`. |
| **`.devcontainer/devcontainer.json`** | Feature-based parity with CI/host, block-aware OS/Docker capabilities, prebuild-friendly lifecycle, digest-pinned image. | `template/.devcontainer/devcontainer.json.jinja:7-33` uses `ubuntu-24.04` (while `includes/ci.jinja:66` now pins `ubuntu-26.04`), `mise:1`, `github-cli:1`, `rust:1`, `onCreateCommand` apt packages, `postCreateCommand: "mise run setup"`. | **Minor/Moderate** (`G6`, `G7`): Base image `ubuntu-24.04` now lags CI `ubuntu-26.04` (`D2.2: B`), omits `docker-outside-of-docker:1` for `oci`/`db`, uses `postCreateCommand` instead of `updateContentCommand`, and `repo/gen.jinja:371-383` omits `"devcontainer"` from Renovate `pinDigests: True` (`C3` checks Dependabot & automerge). | Upgrading to `ubuntu-26.04`, adding `docker-outside-of-docker:1`, using `updateContentCommand`, and enabling digest updates closes all gaps. |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

In the ideal local DX setup, a single pinned toolchain (`mise`) drives CI-matched commit hooks, accurate editor formatting, explicit cross-OS Git hygiene, and block-aware, prebuild-ready Dev Containers matched to CI's Linux image—with every executable config guarded as a security boundary.

- **Bind commit hooks to repo task verbs on a fast Rust runner:** Keep root [`.pre-commit-config.yaml`](https://github.com/j178/prek/blob/master/docs/configuration.md) YAML-compatible with SHA-pinned `pre-commit-hooks` `v6.0.0` (`--markdown-linebreak-ext=md`), run staged formatting/lint/secret checks via `mise` verbs, mirror the 8 hygiene hooks cleanly in `core-quality` (`C1`), and settle `CORE_HOOKS=pre-commit` (`C2`).
- **Make `.editorconfig` and `.vscode/` agree without over-reaching:** Keep universal whitespace/EOL rules in [`.editorconfig`](https://github.com/editorconfig/specification/blob/master/index.rst) (`T27` already landed `language_dialect`/`case_indent` and `17/17` Python tasks), while keeping committed `.vscode/` files declarative, block-scoped, cross-OS (`${workspaceFolder}/.venv`), and free of auto-run tasks or Workspace Trust hazards ([`CVE-2026-121663`](https://github.com/microsoft/vscode/security/advisories/GHSA-x5cm-xmvw-73rv)).
- **Explicit Git hygiene across diffs, stats, archives, and blame:** Combine `* text=auto eol=lf` and binary markers (`*.wasm binary`) with language `diff=` drivers in [`.gitattributes`](https://github.com/git/git/blob/master/Documentation/gitattributes.adoc), scope [GitHub Linguist](https://github.com/github-linguist/linguist/blob/main/docs/overrides.md) `linguist-generated=true` cleanly (including `.config/mise/locks/**` and `python-ext` `.pyi` stubs), trim `.gitignore` blank-line/unanchored-pattern leaks, and keep `.git-blame-ignore-revs` portable to Git `2.23+`.
- **Prebuildable, block-aware, CI-matched Dev Containers:** Match CI's pinned `ubuntu-26.04` image (`includes/ci.jinja:66`), install block OS `apt` packages in `onCreateCommand`, run `mise run setup` in `updateContentCommand` (`waitFor` default) so Codespaces prebuilds cache tools, enable `docker-outside-of-docker:1` when `oci`/`db` is on, and digest-pin base images via Renovate/Dependabot (`C3`).
- **Keep every execution surface under review protection:** Guard `.pre-commit-config.yaml`, `.gitattributes`, `.config/mise/**`, `.devcontainer/**`, and `.vscode/**` via `CODEOWNERS` and agent write protections, and never introduce `initializeCommand` host-side hooks.

#### 2. Directory & File Structure: Current vs. Target

```text
Current Repo Setup (2026-11-29)                      Target Setup (Aligned)
───────────────────────────────────────────────────  ───────────────────────────────────────────────────
template/                                            template/
├── .pre-commit-config.yaml.jinja          [G3]      ├── .pre-commit-config.yaml.jinja          [change - D3.2]
├── .editorconfig.jinja                    [T27 ok]  ├── .editorconfig.jinja                    [keep + test]
├── .gitattributes.jinja                   [G9]      ├── .gitattributes.jinja                   [change - D3.4]
├── .gitignore.jinja                       [G5]      ├── .gitignore.jinja                       [change - D4.1]
├── .git-blame-ignore-revs.jinja           [keep]    ├── .git-blame-ignore-revs.jinja           [keep - S5]
├── .devcontainer/devcontainer.json.jinja  [G6]      ├── .devcontainer/devcontainer.json.jinja  [change - D2.1-2]
├── .vscode/{settings,extensions}.json.jinja         ├── .vscode/{settings,extensions}.json.jinja [keep]
└── .config/mise/tasks/repo/gen.jinja      [G7, C2]  └── .config/mise/tasks/repo/gen.jinja      [change - C2/C3]

blocks/                                              blocks/
├── core/                                            ├── core/
│   ├── block.toml (+tombi/oxfmt by T27)   [G8]      │   ├── block.toml (+[markdown] trim, clean) [change - D3.3]
│   ├── gitignore.jinja (unanchored out/)  [G5]      │   ├── gitignore.jinja (/out/ anchored)      [change - D4.1]
│   ├── mise.toml.jinja (unpinned uvx)     [G4, C2]  │   ├── mise.toml.jinja (pin/retire per C2)   [change - D1.3]
│   └── ci/quality.yml.jinja (no prek)     [G10, C1] │   └── ci/quality.yml.jinja (+hygiene per C1)[change - D1.2]
├── docs/block.toml (no editor excludes)   [G8]      ├── docs/block.toml (+site/.lycheecache)   [add - D3.3]
├── python/block.toml (POSIX venv, LS)     [G8]      ├── python/block.toml (cross-OS venv/excl) [change - D3.3]
├── node/block.toml (+jsonc in core by T27)[G8]      ├── node/block.toml (+jsx/tsx)             [change - D3.3]
└── notebooks/block.toml (no editor ext)   [G11]     └── notebooks/block.toml (+vscode-marimo)  [add - D4.2]

Rendered / Self-Hosted Root & Docs                   Rendered / Self-Hosted Root & Docs
├── .pre-commit-config.yaml (+selfhost excl)         ├── .pre-commit-config.yaml (+selfhost excl) [sync]
├── .devcontainer/devcontainer.json (ubuntu-24.04)   ├── .devcontainer/devcontainer.json (26.04+dood)[sync]
├── docs/concepts/tooling/git-hooks-*.md             ├── docs/concepts/tooling/git-hooks-*.md     [new - C4]
└── docs/concepts/{files,workflows,arch,tooling}/    └── 4 cross-doc alignments per C4            [sync - C4]
```

#### 3. Architecture & Execution Flows: Current vs. Target

**Flow 1 — Local Commit, Editor, Git Hygiene & `core-quality` CI:**

Current As-Is:

```mermaid
flowchart LR
    edit["Developer edits files"] --> edcfg["EditorConfig fixed in T27"]
    edit --> vsc["VS Code core excludes venv and trims MD"]
    edit --> stage["git commit triggers hook"]
    stage --> shim["mise hooks run shim"]
    shim --> prek["prek runs root pre-commit-config"]
    prek --> trim["trailing-whitespace strips MD breaks"]
    shim --> swap["CORE_HOOKS runs unpinned uvx"]
    shim --> tasks["mise format and check fast"]
    ci["CI core-quality"] --> cilint["core format and core lint only"]
```

Target:

```mermaid
flowchart LR
    edit2["Developer edits files"] --> edcfg2["EditorConfig guards 17 Python tasks"]
    edit2 --> vsc2["Block-scoped VS Code keeps MD breaks"]
    edit2 --> stage2["git commit triggers hook"]
    stage2 --> shim2["mise hooks run shim"]
    shim2 --> prek2["prek keeps MD breaks with flag"]
    shim2 --> swap2["CORE_HOOKS settled per C2"]
    shim2 --> tasks2["mise format and check fast"]
    ci2["CI core-quality"] --> cihy["core format, lint and 8 hygiene hooks"]
```

**Flow 2 — Block Composition into Dev Containers & Dependency Pinning:**

Current As-Is:

```mermaid
flowchart LR
    btoml["blocks block.toml metadata"] --> edmerge["editor_config merges VS Code"]
    btoml --> apt["rust and desktop system apt"]
    edmerge --> devc["devcontainer.json on ubuntu-24.04"]
    apt --> oncreate["onCreateCommand installs apt"]
    devc --> postc["postCreateCommand runs mise setup"]
    devc --> ren["repo gen Renovate and Dependabot"]
    ren --> nopd["devcontainer omits pinDigests"]
```

Target:

```mermaid
flowchart LR
    btoml2["blocks block.toml metadata"] --> edmerge2["editor_config merges VS Code"]
    btoml2 --> apt2["rust and desktop system apt"]
    btoml2 --> dood["oci or db adds docker feature"]
    edmerge2 --> devc2["devcontainer.json on ubuntu-26.04"]
    apt2 --> oncreate2["onCreateCommand installs apt"]
    dood --> devc2
    devc2 --> upd["updateContentCommand runs mise setup"]
    devc2 --> ren2["repo gen Renovate and Dependabot"]
    ren2 --> pd["devcontainer enables digest pinning"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Target Action | ID |
| :--- | :--- | :--- | :--- | :--- |
| `.pre-commit-config.yaml` *(protected)* | `Template-managed` (`template/.pre-commit-config.yaml.jinja` at root; `selfhost.py` adds `exclude:`) | `hooks:run`, `core-quality` (`D1.2: B`), `weekly.yml`, Renovate, `TestGitHooks` | Add `--markdown-linebreak-ext=md`; clarify fast-path cloning comment | `G3`, `G10`, `C1` |
| `.config/mise/config.toml` & `blocks/core/ci/quality.yml.jinja` *(protected)* | `Template-managed` + `Block-fragment` | `core:setup`, `hooks:install`, `hooks:run`, `core-quality`, `weekly.yml` | Wire 8 hygiene hooks in `core-quality` (`C1`); pin or retire `CORE_HOOKS` (`C2`) | `G4`, `G10`, `C1`, `C2` |
| `.editorconfig` | `Template-managed` (`template/.editorconfig.jinja`) | Editors, `shfmt`, `core:lint` | **Already landed in `T27`** (`17/17` Python tasks + `shfmt` v3 keys); guard with test | `G1`, `G2`, `D3.1` |
| `.gitattributes` *(protected)* | `Template-managed` (`template/.gitattributes.jinja` + `selfhost.py`) | `_lib.sh` `skip-checks`, `git diff`, `git archive`, Linguist, `TestArchiveAndBlame` | Add `diff=` drivers, `*.wasm binary`, `.config/mise/locks/** linguist-generated=true`; scope `*.pyi` | `G9`, `D3.4` |
| `.gitignore` | `Template-managed` + `Block-fragment` + `Derived` | Git ignore hygiene (`Icon?` + `!icons/`) | Trim Jinja loop whitespace (`{%- include %}`); anchor `/out/` | `G5`, `D4.1` |
| `.git-blame-ignore-revs` | `Seed-once` (`_skip_if_exists` in `copier.yml`) | `git blame`, GitHub Web UI, `TestArchiveAndBlame` | Keep seed-once comment file and unconditional `git config` | `G12`, `S5` |
| `.vscode/{settings,extensions}.json` | `Template-managed` + `Block-fragment` (`blocks/*/block.toml`) | VS Code/Cursor (`tombi-toml.tombi` & `oxc` landed by `T27`) | Move Python/Docs excludes out of `core`, `[markdown]` trim=false, `${workspaceFolder}/.venv`, JSX/TSX, `vscode-marimo` | `G8`, `G11`, `D3.3`, `D4.2` |
| `.devcontainer/devcontainer.json` *(protected)* | `Template-managed` + `Block-fragment` | Dev Containers, Codespaces prebuilds, `ubuntu-26.04` CI match | Upgrade to `ubuntu-26.04`, add `docker-outside-of-docker:1` (`oci`/`db`), move setup to `updateContentCommand` | `G6`, `D2.1`, `D2.2` |
| `.github/{renovate.json5,dependabot.yml}` *(protected)* | `Derived` (`template/.config/mise/tasks/repo/gen.jinja`) | `dependencies.yml` / Dependabot | Add `"devcontainer"` `pinDigests` (+ optional `dependabot` / `automerge` rule in `C3`; optional `custom.regex` in `C2`) | `G7`, `C2`, `C3` |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Quick wins / low-risk alignments:** `T27` already landed `.editorconfig` (`G1`, `G2`) and `tombi`/`oxfmt` (`G11` TOML + `core` JSONC). Remaining unprotected edits: stripping `.gitignore` loop blank lines + `/out/` (`D4.1`), scoping `[editor]` across `blocks/{core,docs,python,node}/block.toml` (`D3.3`), and adding `marimo-team.vscode-marimo` (`D4.2`).
- **Structural / protected changes:** Updating root `.pre-commit-config.yaml` (`D3.2`), mirroring the 8 hygiene hooks in `blocks/core/ci/quality.yml.jinja` (`C1`), settling `CORE_HOOKS` (`C2`), updating `.devcontainer/devcontainer.json.jinja` (`D2.1`–`D2.2`), enabling Renovate/Dependabot container updates in `repo/gen.jinja` (`C3`), and refining `.gitattributes` (`D3.4`) touch protected paths in `template/.config/agents.toml.jinja`. Edits land in `template/` and `blocks/` first, then propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`.
- **Stage D & cross-doc sync (`C4`):** `docs/concepts/tooling/git-hooks-editor-and-devcontainer.md` is written as a newcomer-friendly conceptual overview (focusing on general architecture, rationale, and extension guidance rather than historical gap IDs), plus syncing the 4 drifted references across `developing.md`, `ci-pipeline-and-pr-checks.md`, `repo-structure.md`, and `mise-and-standard-verbs.md` (per `C4`).

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write the final `docs/concepts/` essay until the reconciliation decisions below are approved.

### Interactive Decision Space Index & Pre-Implementation Confirmations (`2026-11-29`)

An updated offline interactive decision review package for `T28` lives at `.renders/decision-28-git-hooks-editor-and-devcontainer.html` *(gitignored; pre-populated with your `2026-11-29` `D1.1`–`D4.2` selections and surfacing the 4 `C1`–`C4` confirmation points created by `T01`–`T27` + simplified zero-SaaS CI/CD)*.

- **Settled Defaults (`S1`–`S6`, `SETTLED_OVERRIDES: none`):**
  - `S1`: Keep `prek` (`v0.5.11`) + `mise` `hooks:install`/`hooks:run` shim against root `.pre-commit-config.yaml` (`R1`, `Fact · H`).
  - `S2`: Keep `* text=auto eol=lf`, `.git_archival.txt export-subst`, and per-block `export-ignore` (`R4`, `Fact · H`).
  - `S3`: Keep `Icon?` + `!icons/` in `.gitignore` instead of literal CR `Icon[\r]` (`R4`, `Observed · H`).
  - `S4`: Keep committed `.vscode/` strictly declarative—zero auto-run `.vscode/tasks.json` or Dev Container `initializeCommand` (`R6`, `Fact · H`).
  - `S5`: Keep unconditional `git config blame.ignoreRevsFile .git-blame-ignore-revs` without `:(optional)` for macOS Apple Git `2.39.5` compatibility (`G12`, `R4`, `Observed · H`).
  - `S6`: Keep `.pre-commit-config.yaml`, `.gitattributes`, `.config/mise/**`, and `.devcontainer/**` under `CODEOWNERS` and agent write protections (`R6`, `Observed · H`).

#### Pre-Implementation Confirmation Points (`C1`–`C4`, Awaiting Sign-Off)

| ID | Overlap / Trigger | Options | Recommended |
| :--- | :--- | :--- | :--- |
| **`C1`** | `D1.2: B` × Simplified `core-quality` (`blocks/core/ci/quality.yml.jinja`) | `A` Add 1 concise step in `core-quality` running only the 8 hygiene hooks (`SKIP=format,check-fast,gitleaks prek run --all-files`, keeping `core:lint` offline) · `B` Embed inside `core:lint` (`MISE_PRE_COMMIT != 1`) · `C` Pivot `D1.2` back to `A` (local-only) | **`A`** |
| **`C2`** | `D1.3: C` × `T27` `uvx` retirement (`blocks/core/mise.toml.jinja`, `repo/gen.jinja`) | `A` Pin `==4.7.0` + enable Renovate `custom.regex` for `.config/mise/config.toml` · `B` Pin `==4.7.0` inline only (no Renovate `custom.regex`) · `C` Retire `CORE_HOOKS=pre-commit` completely (matching `T27` `mdformat` retirement) | **`A`** *(if keeping swap)* / **`C`** *(if simplifying)* |
| **`C3`** | `D2.3: A` × `T14` `dependabot` + `[protected]` `.devcontainer/**` | `A` Renovate `"devcontainer"` `pinDigests` + Dependabot `"devcontainers"` + digest automerge · `B` Renovate `pinDigests` only · `C` Renovate + Dependabot + `automerge: false` on `.devcontainer/**` | **`A`** *(or `C` for strict human review)* |
| **`C4`** | Newcomer-first Stage D essay + `T01`–`T26` cross-doc sync | `A` Newcomer-first `T28` essay + sync all 4 drifted lines (`developing.md`, `ci-pipeline-and-pr-checks.md`, `repo-structure.md`, `mise-and-standard-verbs.md`) · `B` `T28` essay + T28-only `developing.md` & `ci-pipeline-and-pr-checks.md` · `C` `T28` essay only | **`A`** |

#### Submitted Decisions (`D1.1`–`D4.2`, Re-Aligned to `2026-11-29` Tree)

| Decision | Submitted Pick | Alignment Note (`2026-11-29`) |
| :--- | :--- | :--- |
| **`D1.1`** Hook runner & config format | **`A`** (`prek` + YAML) | `.pre-commit-config.yaml` is back at repo root (`T01`). |
| **`D1.2`** Local hygiene hooks vs. CI parity **`[PROTECTED]`** | **`B`** (Mirror in `core-quality`) | Confirm concise 1-line CI invocation in **`C1`**. |
| **`D1.3`** `CORE_HOOKS=pre-commit` pinning **`[PROTECTED]`** | **`C`** (`==4.7.0` + Renovate regex) | Confirm keeping swap + `custom.regex` vs. retiring (`T27`) in **`C2`**. |
| **`D2.1`** Dev Container features & prebuilds **`[PROTECTED]`** | **`A`** (`dood:1` + `updateContentCommand`) | Updates `template/.devcontainer/devcontainer.json.jinja` + `test_render_structure.py`. |
| **`D2.2`** Dev Container Ubuntu base tag **`[PROTECTED]`** | **`B`** (`ubuntu-26.04` `resolute`) | Now matches `includes/ci.jinja:66` (`ci.pinned.linux = "ubuntu-26.04"`). |
| **`D2.3`** Renovate `pinDigests` & `mise:1` **`[PROTECTED]`** | **`A`** (`"devcontainer"` `pinDigests`) | Confirm `dependabot` parity & automerge policy in **`C3`**. |
| **`D3.1`** `.editorconfig` Python tasks & `shfmt` keys | **`A`** (`17/17` Python + `shfmt` v3) | **Already landed by `T27`** (`template/.editorconfig.jinja:29-36`); add regression guard. |
| **`D3.2`** Root `.pre-commit-config.yaml` MD & comment **`[PROTECTED]`** | **`A`** (`--markdown-linebreak-ext=md` + comment) | Apply to root `template/.pre-commit-config.yaml.jinja`. |
| **`D3.3`** `.vscode/settings.json` block scoping & OS paths | **`A`** (Block-scope + cross-OS + React) | `[jsonc]` already moved to `core` by `T27`; add `[javascriptreact]`/`[typescriptreact]` to `node`. |
| **`D3.4`** `.gitattributes` `diff=`, binaries & Linguist **`[PROTECTED]`** | **`A`** (`diff=` + `*.wasm` + `locks/**` + scope `*.pyi`) | Apply to protected `template/.gitattributes.jinja`. |
| **`D4.1`** `.gitignore` Jinja whitespace & `/out/` | **`A`** (`{%- include %}` + `/out/`) | Apply to `template/.gitignore.jinja` & `blocks/core/gitignore.jinja`. |
| **`D4.2`** TOML & Notebooks VS Code extensions | **`C`** (`tombi-toml.tombi` + `vscode-marimo`) | `tombi-toml.tombi` **already landed by `T27`**; add `marimo-team.vscode-marimo` to `notebooks`. |

**Conflict guards (`CONFLICTS`):** `C1=C` conflicts with `D1.2=B`; `C2=B` conflicts with `D1.3=C`; `C2=C` conflicts with `D1.3=A/B/C`; `D1.1=B/C` conflicts with `D1.3=A/B/C` & `D3.2=A/B`; `D2.1=D` conflicts with `D2.3=A/B`; `D2.2=C` conflicts with `D2.3=A/B`; `D3.3=D` conflicts with `D4.2=A/C`.

### Disposition per Gap

| ID | Gap | Target Artifact & Blueprint Flow | Stage A Source | Disposition | Rationale & Cost (Change vs. Leave) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`G1`** | `.editorconfig` classifies 11 of 17 Python files under `.config/mise/tasks/` (`agents/verify`, `core/coverage-baseline`, `core/readme`, `docs/gen`, `example`, `examples/{_examples.py,gen}`, `repo/_{community,metadata,readme}.py`, `test-examples`) as `indent_style = tab` bash scripts (`template/.editorconfig.jinja:18-36`). | `template/.editorconfig.jinja` (`Flow 1` · `D3.1` · `R2`) | [EditorConfig Spec](https://github.com/editorconfig/specification/blob/master/index.rst) | `Adopt (Change System)` | **Change (`D3`, `R2`):** Place `[*.{py,pyi}]` *after* `[{*.sh,*.bash,.config/mise/tasks/**}]` and list all 7 extensionless PEP 723 Python tasks explicitly. **Cost:** 1 template file + 1 integration test + 4 snapshots + root `.editorconfig`; zero downstream migration. **Leaving it:** Editors insert tabs into Python task scripts. |
| **`G2`** | `.editorconfig` uses `shfmt`'s older spellings `shell_variant` and `switch_case_indent` (`template/.editorconfig.jinja:29,31`). | `template/.editorconfig.jinja` (`Flow 1` · `D3.1` · `R2`) | [`shfmt(1)`](https://github.com/mvdan/sh/blob/master/cmd/shfmt/shfmt.1.scd) (`v3.14.1`) | `Adopt (Change System)` | **Change (`D3`, `R2`):** Switch to `language_dialect = bash` and `case_indent = true`. **Cost:** Bundled with `G1`; zero migration. **Leaving it:** Superseded `shfmt` keys remain in every generated repo. |
| **`G3`** | `.config/.pre-commit-config.yaml` `trailing-whitespace` strips Markdown two-space line breaks (contradicting `.editorconfig:22-23`), and line 14 comment inaccurately says `prek` runs `pre-commit-hooks` "without cloning the repo" (`template/.config/.pre-commit-config.yaml.jinja:14,27`). | `template/.config/.pre-commit-config.yaml.jinja` **`[PROTECTED]`** (`Flow 1` · `D3.2` · `R1`) | [`prek` `built-in-hooks.md`](https://github.com/j178/prek/blob/master/docs/built-in-hooks.md) | `Adopt (Change System)` | **Change (`D1`, `R1`)** *(Protected path: `.config/.pre-commit-config.yaml`)*: Add `args: [--markdown-linebreak-ext=md]` to `trailing-whitespace` and clarify line 14 comment (native Rust fast path; remote repo still cloned for fallback). **Cost:** 1 template file + 4 snapshots + root copy; zero migration. **Leaving it:** Valid Markdown hard breaks fail commit hooks. |
| **`G4`** | `CORE_HOOKS=pre-commit` fallback invokes unpinned `uvx pre-commit run "$@"` (`blocks/core/mise.toml.jinja:32`). | `blocks/core/mise.toml.jinja` -> `.config/mise/config.toml` **`[PROTECTED]`** (`Flow 1` · `D1.3` · `R1`) | [`pre-commit` `v4.7.0`](https://github.com/pre-commit/pre-commit/releases) | `Adopt (Change System)` | **Change (`D2`, `R1`)** *(Protected path: `.config/mise/config.toml`)*: Pin `uvx pre-commit==4.7.0 run "$@"` (or coordinate with `T27` on `mdformat` swap). **Cost:** 1 line in `blocks/core/mise.toml.jinja` + snapshots + root `.config/mise/config.toml`; needs occasional pin bump. **Leaving it:** Fallback swap pulls unpinned PyPI package on cache miss. |
| **`G5`** | `template/.gitignore.jinja:8-10` emits blank lines per block without `gitignore.jinja` before `# >>> template:repo-gen`, and `blocks/core/gitignore.jinja:84` uses unanchored `out/`. | `template/.gitignore.jinja`, `blocks/core/gitignore.jinja` (`Flow 1` · `D4.1` · `R4`) | [Git `gitignore(5)`](https://github.com/git/git/blob/master/Documentation/gitignore.adoc) | `Adopt (Change System)` | **Change (`D4`, `R4`):** Use `{%- include ... ignore missing %}` in `template/.gitignore.jinja` and anchor `/out/` in `blocks/core/gitignore.jinja:84`. **Cost:** 2 template/block files + snapshots + root `.gitignore`; zero migration. **Leaving it:** Blank-line bloat + risk of ignoring source `out/` directories. |
| **`G6`** | `.devcontainer/devcontainer.json` omits `docker-outside-of-docker:1` when `oci`/`db` is enabled, and runs `mise run setup` in `postCreateCommand` instead of `updateContentCommand` (`template/.devcontainer/devcontainer.json.jinja:8-29`). | `template/.devcontainer/devcontainer.json.jinja` **`[PROTECTED]`** (`Flow 2` · `D2.1`, `D2.2` · `R5`) | [Dev Container Reference](https://github.com/devcontainers/spec/blob/main/docs/specs/devcontainerjson-reference.md); [`docker-outside-of-docker`](https://github.com/devcontainers/features/blob/main/src/docker-outside-of-docker/devcontainer-feature.json) | `Adopt (Change System)` | **Change (`D5`, `R5`)** *(Protected path: `.devcontainer/**`)*: Add `ghcr.io/devcontainers/features/docker-outside-of-docker:1` when `'oci' in enabled_blocks or 'db' in enabled_blocks`, and move `"mise run setup"` from `postCreateCommand` to `updateContentCommand`. **Cost:** 1 template file + update `tests/integration/test_render_structure.py:450` + snapshots + root `.devcontainer/devcontainer.json`. **Leaving it:** `oci`/`db` devcontainers lack Docker CLI, and Codespaces prebuilds miss `mise run setup`. |
| **`G7`** | Renovate does not digest-pin `.devcontainer/devcontainer.json` base image (`template/.config/mise/tasks/repo/gen.jinja:356-376`); `devcontainers-extra/features/mise:1` carries single-maintainer notice [#244](https://github.com/devcontainers-extra/features/issues/244). | `template/.config/mise/tasks/repo/gen.jinja` -> `.github/renovate.json5` **`[PROTECTED]`** (`Flow 2` · `D2.3` · `R5`) | [Renovate `devcontainer` manager](https://github.com/renovatebot/renovate/blob/main/lib/modules/manager/devcontainer/readme.md); [#244](https://github.com/devcontainers-extra/features/issues/244) | `Adopt` *(pinDigests)* / `Keep` *(`mise` feature)* | **Change (`D5`, `R5`)** *(Protected paths: `.config/mise/tasks/**`, `.github/renovate.json5`)*: Include `"devcontainer"` in `images` (`repo/gen.jinja:356-357`) so `mcr.microsoft.com/devcontainers/base:ubuntu-24.04` pins to digest (line 373 already handles `mcr.microsoft.com/**`). **Keep** `devcontainers-extra/features/mise:1` (matches `mise generate devcontainer` upstream) and monitor `#244`. **Cost:** 1 line in `repo/gen.jinja` + snapshots + root `renovate.json5`. |
| **`G8`** | `.vscode/settings.json` leaks Python/Docs excludes into `core` (`**/.venv`, `**/__pycache__`, `site`, `.lycheecache`), omits `"[markdown]"."files.trimTrailingWhitespace": false`, hardcodes POSIX `.venv/bin/python` and `python.languageServer: "None"` in `python`, and omits `[javascriptreact]`/`[typescriptreact]`/`[jsonc]` in `node` (`blocks/{core,python,node}/block.toml`). | `blocks/{core,docs,python,node}/block.toml` -> `.vscode/settings.json` (`Flow 1`, `Flow 2` · `D3.3` · `R3`) | [`ty-vscode` README](https://github.com/astral-sh/ty-vscode/blob/main/README.md); `copier-org/copier` | `Adopt (Change System)` | **Change (`D4`, `R3`):** Move Python excludes to `blocks/python/block.toml` and `site`/`.lycheecache` to `blocks/docs/block.toml`; add `"[markdown]": {"files.trimTrailingWhitespace": false}` to `core`; drop `python.languageServer: "None"` (set by `astral-sh.ty` itself) and switch `python.defaultInterpreterPath` to `${workspaceFolder}/.venv`; add `[javascriptreact]`, `[typescriptreact]`, `[jsonc]` to `node`. **Cost:** 4 `block.toml` files + snapshots + root `.vscode/settings.json` & `.devcontainer/devcontainer.json`. **Leaving it:** Minimal repos carry Python/Docs clutter; VS Code strips MD hard breaks on save; Windows breaks on `.venv/bin/python`. |
| **`G9`** | `.gitattributes` omits language `diff=` drivers, `*.wasm binary`, and `.config/mise/locks/** linguist-generated=true`, and marks all `*.pyi` generated globally (`template/.gitattributes.jinja:10-55`). | `template/.gitattributes.jinja` **`[PROTECTED]`** (`Flow 1` · `D3.4` · `R4`) | [`gitattributes(5)`](https://github.com/git/git/blob/master/Documentation/gitattributes.adoc); [Linguist Overrides](https://github.com/github-linguist/linguist/blob/main/docs/overrides.md) | `Adopt (Change System)` | **Change (`D4`, `R4`)** *(Protected path: `.gitattributes`)*: Add `*.wasm binary`, `.config/mise/locks/** linguist-generated=true`, scope `*.pyi` to `crates/python-ext/python/**/*.pyi` when `python-ext` is on, and add `diff=` drivers (`*.py diff=python`, `*.rs diff=rust`, `*.md diff=markdown`, `*.sh diff=bash`). **Cost:** 1 template file + snapshots + root `.gitattributes`. **Leaving it:** Missed hunk headers and misclassified hand-written `.pyi` stubs. |
| **`G10`** | The 8 `pre-commit-hooks` hygiene checks run only locally (not in CI), and `prek` does not honor `.gitattributes` `skip-checks` (`blocks/core/ci/quality.yml.jinja`, `selfhost.py:200-211`). | `blocks/core/ci/quality.yml.jinja`, `src/template_tools/selfhost.py` (`Flow 1` · `D1.2` · `R1`) | `blocks/core/ci/quality.yml.jinja` | `Keep (Document Rationale)` | **Keep (`D1`, `R1`):** Running `prek` in CI would clone `pre-commit-hooks` in `core-quality` and duplicate `format`/`lint`/`gitleaks`. Document local-only hygiene vs CI parity and `exclude:` vs `skip-checks` in Stage D. **Cost:** 0. |
| **`G11`** | `tamasfe.even-better-toml` (`0.10.0`, May 2025) is stagnant vs `tombi-toml.tombi` (recommended by `mise-vscode`), and `blocks/notebooks/block.toml` recommends no Marimo VS Code extension (`marimo-team.vscode-marimo`). | `blocks/{core,notebooks}/block.toml` -> `.vscode/extensions.json` (`Flow 2` · `D4.2` · `R3`) | [`mise-vscode` README](https://github.com/hverlin/mise-vscode/blob/main/README.md); [`taplo` releases](https://github.com/tamasfe/taplo/releases) | `Keep` *(`even-better-toml`)* / `Adopt` *(`vscode-marimo`)* | **Keep (`D4`, `R3`)** `tamasfe.even-better-toml` while the repo's TOML CLI is `taplo` (`.config/taplo.toml`), revisiting only if `T27` migrates to `tombi`. **Adopt** adding `marimo-team.vscode-marimo` to `blocks/notebooks/block.toml` `[editor]`. **Cost:** 1 block file + polyglot snapshot. |
| **`G12`** | `core:setup` sets `git config blame.ignoreRevsFile .git-blame-ignore-revs` without `:(optional)` (`blocks/core/mise.toml.jinja:12`). | `blocks/core/mise.toml.jinja`, `template/.git-blame-ignore-revs.jinja` (`Flow 1` · `S5` · `R4`) | [`RelNotes/2.52.0.adoc`](https://github.com/git/git/blob/master/Documentation/RelNotes/2.52.0.adoc); local Apple Git `2.39.5` | `Keep (Document Rationale)` | **Keep (`D4`, `R4`):** `:(optional)` requires Git `>= 2.52.0` and fails on stock macOS Apple Git `2.39.5`; keeping `.git-blame-ignore-revs` committed (`_skip_if_exists`) avoids missing-file `git blame` exit `128` everywhere. **Cost:** 0. |

### Planned Stage C System Changes *(Pending Maintainer Approval)*

Items marked **`[PROTECTED]`** touch paths listed as maintainer-protected in `template/.config/agents.toml.jinja` / `AGENTS.md` and require explicit sign-off below:

- [ ] `template/.editorconfig.jinja` (`G1`, `G2` · `Template-managed` · `Flow 1`): Move `[*.{py,pyi}]` *after* `[{*.sh,*.bash,.config/mise/tasks/**}]`, list all 7 extensionless PEP 723 Python tasks, and update `shell_variant`/`switch_case_indent` to `language_dialect`/`case_indent`.
- [ ] **`[PROTECTED: .config/.pre-commit-config.yaml]`** `template/.config/.pre-commit-config.yaml.jinja` (`G3` · `Template-managed` · `Flow 1`): Add `args: [--markdown-linebreak-ext=md]` to `trailing-whitespace` and clarify line 14 fast-path cloning comment.
- [ ] **`[PROTECTED: .config/mise/config.toml]`** `blocks/core/mise.toml.jinja` (`G4`, `Q4` · `Block-fragment` · `Flow 1`): Pin `uvx pre-commit==4.7.0 run "$@"` (or keep unpinned per Open Question `Q4`).
- [ ] `template/.gitignore.jinja` & `blocks/core/gitignore.jinja` (`G5` · `Template-managed` + `Block-fragment` · `Flow 1`): Strip trailing newlines in block-include loop (`{%- include ... %}`) and anchor `/out/`.
- [ ] **`[PROTECTED: .devcontainer/**]`** `template/.devcontainer/devcontainer.json.jinja` (`G6`, `Q1`, `Q2` · `Template-managed` · `Flow 2`): Add `ghcr.io/devcontainers/features/docker-outside-of-docker:1` when `'oci' in enabled_blocks or 'db' in enabled_blocks`, move `"mise run setup"` from `postCreateCommand` to `updateContentCommand`, and update `tests/integration/test_render_structure.py:450` accordingly.
- [ ] **`[PROTECTED: .config/mise/tasks/**, .github/renovate.json5]`** `template/.config/mise/tasks/repo/gen.jinja` (`G7` · `Derived` generator · `Flow 2`): Add `"devcontainer"` to `images` in `renovate()` (`repo/gen.jinja:356-357`) so `.devcontainer/devcontainer.json` base image pins to digest.
- [ ] `blocks/{core,docs,python,node,notebooks}/block.toml` (`G8`, `G11` · `Block-fragment` · `Flow 1`, `Flow 2`): Move Python/Docs excludes out of `core`, add `[markdown]` `files.trimTrailingWhitespace: false`, refine `python` settings (`${workspaceFolder}/.venv`, drop `python.languageServer: "None"`), add React/JSONC formatters in `node`, and add `marimo-team.vscode-marimo` in `notebooks`.
- [ ] **`[PROTECTED: .gitattributes]`** `template/.gitattributes.jinja` (`G9` · `Template-managed` · `Flow 1`): Add `diff=` drivers, `*.wasm binary`, `.config/mise/locks/** linguist-generated=true`, and scope `*.pyi` to `python-ext`.
- [ ] Add unit/integration assertions in `tests/integration/test_root_files.py` and `tests/integration/test_render_structure.py` covering the updated `.editorconfig`, `.gitattributes`, `.config/.pre-commit-config.yaml`, and `.devcontainer/devcontainer.json`.
- [ ] Propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`.
- [ ] Pass `mise run check`, `mise run self --check`, and `mise run test-int`.

### Open Questions for Maintainer Review

1. **Q1 — Remaining Dev Container block-awareness (`G6`, `Flow 2`, protected `.devcontainer/**`):** Since `rust:1` and `onCreateCommand` apt `system` installation are now in `template/.devcontainer/devcontainer.json.jinja`, should Stage C add `ghcr.io/devcontainers/features/docker-outside-of-docker:1` for `oci`/`db` and move `"mise run setup"` from `postCreateCommand` to `updateContentCommand`, or only move to `updateContentCommand`? **Recommendation:** Apply both—`oci`/`db` compose workflows need a Docker socket inside the container, and `updateContentCommand` enables Codespaces prebuild caching.
2. **Q2 — Dev Container Ubuntu base tag (`G6`, `Flow 2`, protected `.devcontainer/**`):** Should `template/.devcontainer/devcontainer.json.jinja:23` stay on `mcr.microsoft.com/devcontainers/base:ubuntu-24.04` (`noble`) or move to `ubuntu-26.04` (`resolute`, added in `base-ubuntu` `v3.0.14`)? **Recommendation:** Keep `ubuntu-24.04` so Dev Containers match GitHub Actions `ubuntu-24.04` runners until CI upgrades.
3. **Q3 — Local hygiene hooks vs. CI (`G10`, `Flow 1`):** Should the 8 `pre-commit-hooks` file-hygiene checks in `template/.config/.pre-commit-config.yaml.jinja` remain local commit hooks only, or also run in `blocks/core/ci/quality.yml.jinja`? **Recommendation:** Keep local-only to avoid cloning `pre-commit-hooks` in `core-quality` (and duplicating `format`/`lint`/`gitleaks`), documenting the intentional boundary in Stage D.
4. **Q4 — Pinning `uvx` swap (`G4`, `Flow 1`, protected `.config/mise/config.toml`):** Should `blocks/core/mise.toml.jinja:32` pin `uvx pre-commit==4.7.0 run "$@"`, or stay unpinned like `CORE_MARKDOWN=mdformat` (`template/.config/mise/tasks/core/format.jinja`)? **Recommendation:** Pin `pre-commit==4.7.0` (and coordinate with `T27` for `mdformat`) for repeatability, or add a Renovate regex rule if kept pinned.

### Sign-Off Record

- **Decision Status:** `Approved`
- **Approved By:** Maintainer (`2026-11-29`)
- **Date:** `2026-11-29`
- **Locked Choices:** `C1: A`, `C2: C` *(supersedes `D1.3: C`)*, `C3: A`, `C4: A`, `D1.1: A`, `D1.2: B`, `D2.1: A`, `D2.2: B`, `D2.3: A`, `D3.1: A` *(adjusted per `shfmt v3.14.1` empirical check)*, `D3.2: A`, `D3.3: A`, `D3.4: A`, `D4.1: A`, `D4.2: C`
- **Notes:** Protected `**/.config/mise/**` changes (`template/.config/mise/config.toml.jinja`, `template/.config/mise/tasks/repo/gen.jinja`, and matching Renovate/Dependabot test assertions) are staged in `.renders/t28-protected-mise.patch` and verified via `git apply --check`. On `D3.1: A`, live `shfmt v3.14.1` testing showed `case_indent = true` de-indents `case` arms in 7 `.config/mise/tasks/` shell scripts, so `template/.editorconfig.jinja` retains `shell_variant = bash` and `switch_case_indent = true` until `shfmt` upgrades to v4.

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied Directly:**
  - `template/.pre-commit-config.yaml.jinja` (`--markdown-linebreak-ext=md`, fast-path cloning clarification, removed `CORE_HOOKS`)
  - `blocks/core/ci/quality.yml.jinja` (`SKIP=format,check-fast,gitleaks prek run --all-files` in `core-quality`)
  - `blocks/core/block.toml`, `blocks/core/mise.toml.jinja`, `template/.env.example.jinja`, `template/.github/workflows/weekly.yml.jinja`, `template/DEVELOPING.md.jinja`, `DEVELOPING.md` (retired `CORE_HOOKS` / `CORE_HOOKS_ALL`, scoped VS Code markdown trimming)
  - `blocks/docs/block.toml`, `blocks/python/block.toml`, `blocks/node/block.toml`, `blocks/notebooks/block.toml` (block-scoped excludes, `${workspaceFolder}/.venv`, React formatters, Marimo extension)
  - `template/.devcontainer/devcontainer.json.jinja` (`ubuntu-26.04`, `docker-outside-of-docker:1` for `oci`/`db`, `updateContentCommand`)
  - `template/.gitattributes.jinja`, `template/.gitignore.jinja`, `blocks/core/gitignore.jinja` (`diff=` drivers, `*.wasm binary`, `.config/mise/locks/** linguist-generated=true`, scoped `*.pyi`, trimmed loop whitespace, `/out/`)
  - `template/.editorconfig.jinja` (kept `shell_variant = bash` and `switch_case_indent = true` alongside T27 Python task overrides)
  - Propagated via `mise run self`, `mise run gen`, `mise run format`, and `uv run template-tools snapshots` across `general`, `minimal`, `polyglot`, and `python`
  - Updated tests in `tests/unit/test_blocks.py`, `tests/integration/test_docs_site.py`, `tests/integration/test_render_structure.py`, `tests/integration/test_root_files.py`, and `tests/integration/test_github_files.py`
- **Staged in Maintainer Patch (`.renders/t28-protected-mise.patch`):**
  - `template/.config/mise/config.toml.jinja` (gate swap hint on `python`, drop `# CORE_HOOKS = "pre-commit"`)
  - `template/.config/mise/tasks/repo/gen.jinja` (add `"devcontainer"` to Renovate `pinDigests` `images` and `("devcontainers", "/")` to Dependabot)
  - Matching assertions in `tests/integration/test_github_files.py`
  - **Apply command:** `git apply .renders/t28-protected-mise.patch && mise run self && mise run gen && mise run format && mise run snapshots && mise run check && mise run test-int`

### Stage D — Concept Doc Delivery

- **Doc Path:** [`docs/concepts/tooling/git-hooks-editor-and-devcontainer.md`](../../docs/concepts/tooling/git-hooks-editor-and-devcontainer.md) *(newcomer-first conceptual guide authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile; avoids gap-ID over-indexing)*
- **Shared Navigation & Cross-Doc Syncs:** `zensical.toml`, `docs/concepts/index.md`, [PRD](../docs-deep-dives-prd.md), `docs/concepts/files/developing.md`, `docs/concepts/workflows/ci-pipeline-and-pr-checks.md`, `docs/concepts/architecture/repo-structure.md`, `docs/concepts/tooling/mise-and-standard-verbs.md`, `docs/concepts/tooling/quality-formatting-and-linting-stack.md`, `docs/concepts/workflows/scheduled-hygiene-and-security-workflows.md`, and `docs/concepts/workflows/dependency-automation.md`
- **Verification Results:**
  - [x] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (`flowchart LR` Mermaid with quoted labels)
  - [x] `mise run format` (`exit 0`) & `mise run check` (`exit 0`, `254 passed` unit tests, `0 errors` across `core:lint`, `format --check`, `python:lint`, `python:types`, `gen --check`, `core:links`)
  - [x] `mise run docs:links` (`exit 0`, `13863 Total`, `1854 Unique`, `12387 OK`, `0 Errors`, `1476 Excluded`) & `mise run docs:prose` (`exit 0`, `0 errors, 0 warnings, 0 suggestions` across `82` files)
  - [x] `uv run template-tools self --check` (`exit 0`), `git apply --check .renders/t28-protected-mise.patch` (`exit 0`), `uv run pytest tests/integration/test_self_hosting.py tests/integration/test_root_files.py tests/integration/test_render_structure.py -k "TestSelfHost or test_local_dx_files or test_matches_snapshot or test_editor_settings_merge_blocks"` (`129 passed, 58 skipped`), `tests/integration/test_root_files.py` (`1025 passed, 34 skipped`), `tests/unit/test_blocks.py tests/integration/test_docs_site.py` (`753 passed, 156 skipped`)

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
