---
title: "Anatomy of the Repository Structure"
description: "A scalable repository layout that centralizes tooling in .config/ and .github/, anchors the primary language at root, and isolates secondary stacks in workspaces."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Anatomy of the Repository Structure

Most growing repositories break down in two predictable ways: top-level directories fill up with dozens of tool dotfiles, and multi-language codebases invent one-off folder conventions that break editor integrations and scripts. A clean repository architecture solves both by separating human entry points, forge automation, tool configuration, and language code into clear zones that scale seamlessly from a single script to a multi-stack workspace.

- **Isolate tooling from the entry point:** Grouping linters, scanners, and `mise` inside `.config/` while placing GitHub workflows and contributor policies in `.github/` keeps root directories scannable without losing native CLI or IDE behavior.
- **Anchor the primary language at the root:** Keeping the flagship language (`python`, `rust`, or `web`) at `.` preserves standard ecosystem ergonomics everywhere, while secondary packages, crates, and apps live in clean workspace folders.
- **Turn layout into a trust boundary:** Concentrating executable task definitions, hooks, and CI policies in known dot-directories lets `CODEOWNERS` and pre-write guards protect high-risk automation with concise globs.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Engineers, maintainers, and adopters structuring new repositories or extending `markurtz/hello-agentic`.
> - **Artifacts:** `extensions/blocks.py`, `blocks/*/block.toml`, `template/.config/`, `template/.github/`, `template/.gitattributes.jinja`, `.vscode/settings.json`, and `.devcontainer/devcontainer.json`.
> - **Standards:** XDG Base Directory `v0.8`, PyPA `src/` layout, Cargo Workspaces, `uv` Workspaces, `pnpm-workspace.yaml`, OpenSSF OSPS Baseline `v2026.08.28`, and FSFE REUSE `3.3`.

## Why Root Directories Sprawl and Break Workflows

Examining actively maintained open-source repositories reveals how quickly top-level sprawl accumulates. Multi-language compiler and monorepo projects such as [`astral-sh/uv`](https://github.com/astral-sh/uv) (`42` root entries: `12` directories, `30` files), [`oxc-project/oxc`](https://github.com/oxc-project/oxc) (`43` entries), [`biomejs/biome`](https://github.com/biomejs/biome) (`41` entries), and [`vercel/turborepo`](https://github.com/vercel/turborepo) (`47` entries) organize source code into workspace folders, yet still scatter tool files like `deny.toml`, `_typos.toml`, `ruff.toml`, `.oxlintrc.json`, and `.taplo.toml` across the root.

Flagship CLI repositories face the same pressure when each tool drops its own dotfile: [`jdx/mise`](https://github.com/jdx/mise) reaches `88` top-level entries (`33` directories, `55` files), while single-runtime projects like [`pytest-dev/pytest`](https://github.com/pytest-dev/pytest) (`31` entries) and [`copier-org/copier`](https://github.com/copier-org/copier) (`30` entries) stay smaller primarily because they configure only one stack. Leaving structure ad hoc causes three recurring failures:

- **Silent IDE and CLI divergence:** As [`pi0/config-dir`](https://github.com/pi0/config-dir) highlights, relocating config files into `.config/` breaks editor extensions and hook commands whenever a tool lacks automatic `.config/` lookup unless both task runners and editor settings point to the exact config path.
- **Flat-layout import shadowing:** Placing Python modules directly at the repository root invites `sys.path[0]` shadowing, masking missing package files or broken packaging metadata until release time (as detailed in [Hynek Schlawack's packaging guide](https://hynek.me/articles/testing-packaging/)).
- **Pre-trust config execution:** Five 2025–2026 workspace-trust advisories—Cursor [`CVE-2025-54136`](https://nvd.nist.gov/vuln/detail/CVE-2025-54136), Claude Code [`CVE-2025-59536`](https://github.com/advisories/GHSA-4fgq-fpq9-mr3g), [`CVE-2026-21852`](https://github.com/advisories/GHSA-jh7p-qr78-84p7), and [`CVE-2026-33068`](https://nvd.nist.gov/vuln/detail/CVE-2026-33068), and `mise` [`CVE-2026-55448`](https://github.com/advisories/GHSA-29hf-rm4x-xxph)—demonstrate that committed config directories act as executable code paths and need explicit ownership.

## How Concern-Based Layout Organizes the Repo

Every repository rendered from `markurtz/hello-agentic` divides its top level into clear functional zones: a lean root entry point, `.config/` for local tooling and pinned environments, `.github/` for forge automation and community standards, `.agents/` for portable agent workflows, `docs/` for human and site documentation, and primary-anchored code directories.

```mermaid
flowchart LR
    root["Repository Root"] --> cfg[".config - tools, mise, agents"]
    root --> gh[".github - workflows, policies"]
    root --> agents[".agents - skills and hooks"]
    root --> docs["docs - Zensical site"]
    root --> code["Primary src or tests + workspace pkgs"]
```

As project scope expands from core scaffolding to single-language packages (`python`, `rust`, `web`) and full `polyglot` stacks, tooling density scales inside `.config/` while the root remains bounded (`24`–`47` entries in normalized snapshot renders, and `24`–`53` non-provider entries—`30`–`57` including provider dotdirs—after post-generation lockfiles and `repo:gen`):

| Snapshot Size | Total Root Entries | Root Directories / Files | Entries in `.config/` | Entries in `.github/` | Primary Code Root & Workspaces |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`minimal`** | `24` | `7` / `17` | `18` | `13` | None (`core` only) |
| **`general`** | `26` | `8` / `18` | `20` | `13` | None (`core` + `docs`) |
| **`python`** | `36` | `10` / `26` | `23` | `13` | `.` (`src/`, `tests/`) |
| **`polyglot`** | `47` | `15` / `32` | `28` | `13` | `.` (`primary`) + `packages/`, `crates/`, `apps/` |

```text
.
├── .agents/                    # Skills and local format/guard/stop hooks
├── .cargo/                     # Cargo registry/build settings (when rust enabled)
├── .config/                    # Centralized tool configs and consolidated mise/
│   ├── mise/                   # config.toml, conf.d/*.toml, locks/, mise.lock, tasks/**
│   └── ...                     # Linters, scanners, Vale, Oxc, cargo-deny, nextest
├── .devcontainer/              # Containerized IDE parity and post-create setup
├── .github/                    # Workflows, actions, ISSUE_TEMPLATE/, community health
├── .pre-commit-config.yaml     # Root hook config for zero-flag prek / pre-commit runs
├── .vscode/                    # Editor settings matching every .config/ path
├── LICENSES/                   # REUSE 3.3 full license texts
├── docs/                       # Zensical Diátaxis site (when docs block enabled)
├── examples/                   # Runnable showcase scenarios and manifest.toml
└── (src/, tests/ for primary package + optional packages/, crates/, apps/, notebooks/)
```

### Root Entry Points vs. Pragmatic Exceptions

Top-level files should earn their visibility. Legal notices, human governance, ecosystem manifests that tools must resolve from the project root, and tools whose zero-flag developer ergonomics depend on a root file remain at top level:

- **Legal, governance, and first-contact anchors:** `README.md`, `DEVELOPING.md`, `LICENSE`, `NOTICE`, `CHANGELOG.md`, `GOVERNANCE.md`, `MAINTAINERS.md`, `CITATION.cff`, [`AGENTS.md`](https://agents.md/), and [FSFE REUSE `3.3`](https://reuse.software/spec-3.3/) metadata (`REUSE.toml`, `LICENSES/`) greet contributors immediately at `.`, along with optional `ROADMAP.md` or `ADOPTERS.md`.
- **Ecosystem and zero-flag tool anchors:** `.pre-commit-config.yaml` stays at root so developers and [`prek`](https://github.com/j178/prek/blob/main/docs/configuration.md) / `pre-commit` run directly without `--config` flags; `zensical.toml` stays at root so Zensical resolves `site_dir` inside the repository; `conftest.py` anchors repo-wide Sybil doctests across `README.md` and `docs/**/*.md`; and `.git-blame-ignore-revs` enables [GitHub web blame filtering](https://docs.github.com/en/repositories/working-with-files/using-files/viewing-and-understanding-files).
- **Build, workspace, and ignore manifests:** `.copier-answers.yml`, `.editorconfig`, `.gitattributes`, `.gitignore`, `.git_archival.txt`, `.env.example`, runtime manifests (`pyproject.toml`, `Cargo.toml`, `pnpm-workspace.yaml`, `.npmrc`, `.cargo/config.toml`, `rust-toolchain.toml`, `.python-version`), and root container files (`Dockerfile`, `.dockerignore`, `compose*.yaml`) live at the build context root.

### `.config/` Centralization and IDE Parity

Project-level `.config/` builds on the [XDG Base Directory Specification](https://specifications.freedesktop.org/basedir/latest/) (`$XDG_CONFIG_HOME`) and ecosystem conventions like [`dot-config.github.io`](https://dot-config.github.io/) and [UnJS `c12`](https://github.com/unjs/c12) to move auxiliary tool configuration off the root. Because not every binary searches `.config/` automatically, configuration placement follows three discovery tiers:

| Discovery Tier | Tools in This Layout | How IDE & CLI Parity Works |
| :--- | :--- | :--- |
| **Native `.config/` lookup** | [`mise`](https://mise.jdx.dev/configuration.html), [`cargo-nextest`](https://nexte.st/docs/configuration/), [`cargo-deny`](https://github.com/EmbarkStudios/cargo-deny/blob/main/docs/src/checks/cfg.md), [`rumdl`](https://github.com/rvben/rumdl), [`tombi`](https://tombi-toml.github.io/tombi/docs/configuration/), [`Vale`](https://docs.vale.sh/topics/.vale.ini) | Discovered automatically at `.config/<tool>` with zero flags; `.config/vale.ini` also anchors its parent folder as the project root. |
| **CLI flags + IDE settings** | [`typos`](https://github.com/tekumara/typos-lsp/blob/main/README.md), [`hadolint`](https://github.com/hadolint/hadolint/blob/master/src/Hadolint/Config/Configfile.hs), `oxlint` / `oxfmt`, `shellcheck` | Task scripts pass explicit `--config` paths while editor configs wire matching extension keys so editor diagnostics never diverge from CI. |
| **Task-mediated scanners & hooks** | [`yamllint`](https://github.com/adrienverge/yamllint/blob/main/docs/configuration.rst), `yamlfmt`, [`zizmor`](https://docs.zizmor.sh/configuration/), `jactionlint`, `gitleaks`, `osv-scanner`, `trivy`, `agnix`, `lychee` | `core:lint`, `core:format`, `core:security`, and `agents:verify` always pass `.config/` paths explicitly, and `hooks:run` invokes `prek run` against root `.pre-commit-config.yaml`. |

In `markurtz/hello-agentic`, `editor_config()` inside `extensions/blocks.py` merges each active block's `[editor]` extensions and settings into `.vscode/settings.json` and `.devcontainer/devcontainer.json`—keeping editor plugins aligned with CLI tasks:

```json
{
  "oxc.fmt.configPath": ".config/oxfmtrc.json",
  "typos.config": ".config/typos.toml",
  "shellcheck.customArgs": ["--external-sources"],
  "hadolint.cliOptions": ["--no-color", "--config", ".config/hadolint.yaml"],
  "python.testing.pytestArgs": ["packages/python/tests"]
}
```

When [`"shellcheck.customArgs"`](https://github.com/vscode-shellcheck/vscode-shellcheck/blob/master/package.json) and sibling extension keys come directly from block metadata, enabling or moving a workspace stack updates both editor behavior and container defaults automatically.

### Consolidated `.config/mise/`

All `mise` configuration, per-tool lockfiles, and file tasks reside together inside `.config/mise/` (`config.toml`, `conf.d/*.toml`, `locks/`, `mise.lock`, and `tasks/**`). Keeping tasks beside `config.toml` rather than splitting root `mise.toml` and `.mise/tasks/` preserves first-class native integration across CLI, CI, editors, and dependency bots:

- **Unified lockfiles and tasks:** `mise` treats `.config/mise/config.toml` and `.config/mise/tasks/` as built-in defaults, resolves `mise.lock` beside `config.toml`, and wires git commit hooks inside `core:setup` via `hooks:install` (`mise generate git-pre-commit --write --task hooks:run`).
- **Ecosystem auto-detection:** [`jdx/mise-action`](https://github.com/jdx/mise-action/blob/main/src/index.ts) caches automatically on `.config/mise/config.toml` and `.config/mise/mise.lock`, [`hverlin/mise-vscode`](https://github.com/hverlin/mise-vscode/blob/main/package.json) matches `.config/mise/**/config.toml`, and [Renovate's `mise` manager](https://docs.renovatebot.com/modules/manager/mise/) scans `**/.config/mise/conf.d/*.toml` without custom regexes.

### Community Health and Developer Docs in `.github/` and `docs/`

GitHub resolves community health documents in strict precedence—`.github/` before repository root before `docs/` ([Creating a default community health file](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/creating-a-default-community-health-file))—and the [OpenSSF Scorecard `Security-Policy` check](https://github.com/ossf/scorecard/blob/main/checks/raw/security_policy.go) treats `.github/SECURITY.md` identically to root `SECURITY.md`. Placing `ACCESSIBILITY.md`, `AI_POLICY.md`, `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `SECURITY.md`, `SUPPORT.md`, generated `SECRETS.md`, and `security-insights.yml` ([OpenSSF Security Insights `v2.2.0`](https://github.com/ossf/security-insights-spec/blob/main/README.md)) inside `.github/` keeps top-level folders crisp while satisfying Community Profile and [OpenSSF OSPS Baseline](https://baseline.openssf.org/versions/2026-08-28) requirements (`OSPS-VM-01`, `OSPS-DO-06/07`).

Operational contributor onboarding stays at the repository root in `DEVELOPING.md` so contributors find it immediately alongside `README.md`, while minimal repositories with the `docs` block off never create an extra `docs/` directory. When the documentation site is enabled, `docs/project/developing.md` embeds `DEVELOPING.md` cleanly via `include_root()`.

### Primary-at-Root with Workspace Composition

Instead of forcing libraries under arbitrary extra nesting or inventing bespoke layouts for polyglot projects, the template applies one rule across every repository size: **the chosen `primary` language (`python`, `rust`, or `web`) always owns `.` following its native root best practices, while secondary packages, crates, and deployable apps compose cleanly in workspace folders.**

- **Primary language at `.`:** When `python` leads (either standalone `python` or Python-primary `polyglot`), it uses standard PyPA [`src/<package_name>/`](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/) + `tests/` + `pyproject.toml` at root. When `rust` leads, the core crate lives at root (`Cargo.toml`, `src/`, `tests/`, optional `benches/`, `fuzz/` per [The Cargo Book](https://doc.rust-lang.org/cargo/guide/project-layout.html)). When `web` leads, the Next.js or Astro app (`package.json`, `src/`, `tests/`, `e2e/`) anchors root directly.
- **Secondary stacks in workspaces:** Adding sibling blocks activates native workspace coordinators cleanly—`[tool.uv.workspace]` ([`uv` Workspaces](https://docs.astral.sh/uv/concepts/projects/workspaces/)) adds `packages/python/`, `crates/python-ext/`, or `apps/api/`; Cargo `[workspace]` ([Cargo Workspaces](https://doc.rust-lang.org/cargo/reference/workspaces.html)) coordinates `crates/*` with `resolver = "3"`; and [`pnpm-workspace.yaml`](https://pnpm.io/settings) manages workspace JS packages alongside a unified dependency catalog. Conditional directory rules ensure `crates/` or `apps/` never appear when no crate or app block is enabled.
- **Metadata and archive symmetry:** Each block manifest (`blocks/*/block.toml`) pairs its workspace folder (`packages/python`, `crates/core`, `apps/web`) with optional `[root]` overrides for when that block leads at `.`, `examples/manifest.toml` defaults `[defaults].surfaces` dynamically to the active primary language, and `.gitattributes` applies `export-ignore` uniformly across `tests/`, `benches/`, `fuzz/`, and `e2e/` at their resolved paths. (See [Blocks Guide](../../guides/blocks.md) and [Polyglot Guide](../../guides/polyglot.md) for composition mechanics.)

### Predictability for Agents and Trust Boundaries

Research by [Gloaguen et al. (`arXiv:2602.11988`)](https://arxiv.org/abs/2602.11988) finds that embedding verbose repository layout prose in agent instruction files increases token cost by over `20%` without improving task success. Standardizing on predictable ecosystem folder names (`src/`, `tests/`, `packages/`, `crates/`, `apps/`, `docs/`, `examples/`), concise task discovery via `mise tasks`, and modular [`.agents/skills/<name>/SKILL.md`](https://agentskills.io/specification) files lets coding agents orient by inspecting real structure rather than reading static directory essays. *(Documentation site artifacts for agents are covered separately in [Architecture Overview](../../project/architecture.md).)*

Physical grouping also turns security enforcement into readable policy. Inside `.config/agents.toml`, `[protected]` splits sensitive paths into two operational tiers backed by `.github/CODEOWNERS`:

- **Hard write blocks (`[protected].paths`):** Executable automation and gates (`.github/workflows/**`, `.config/mise/**`, `.config/agents.toml`, `.agents/hooks/**`, `.pre-commit-config.yaml`, scanner configs, `.gitattributes`, `.devcontainer/**`, and legal/security policies) are enforced locally by the `.agents/hooks/guard.py` pre-write hook and flagged for human approval on pull requests.
- **Maintainer review paths (`[protected].review`):** Agent instructions and environment definitions (`AGENTS.md`, `.agents/**`, provider dotdirs, `.github/hooks/**`, `.mcp.json`) remain writable for task regeneration workflows like `agents:gen`, while still requiring owner review (`CODEOWNERS` / `needs-human`) before merging. Editor preferences in `.vscode/**` stay outside both lists so everyday developer IDE refinements encounter no friction.

## Trade-Offs and Rejected Alternatives

| Choice | Adopted Approach | Alternative | Rationale and Trade-Off |
| :--- | :--- | :--- | :--- |
| **Linter and scanner placement** | `.config/<tool>` + CLI flags + IDE settings + root `.pre-commit-config.yaml` | All dotfiles at root, or forcing `.pre-commit-config.yaml` into `.config/` | Removes ~`20` root dotfiles while keeping direct `prek` / `pre-commit` UX intact; non-XDG tools rely on task flags or VS Code overrides. |
| **Workspace topology** | Primary language always at `.`; secondary languages/apps in workspaces | Virtual workspaces for every package everywhere | Preserves canonical root layout for whichever stack owns the repository (`uv`, `cargo`, `pnpm`) without empty wrapper directories; templates resolve block paths dynamically via `block_folders`. |
| **Polyglot vs. polyrepo** | One multi-language repository sharing lockfiles and typed contracts | Separate repositories per service, library, or app | Keeps API contracts, FFI bindings, and CI checks atomic in one PR; relies on path filters in `.github/filters.yml` to keep workflows fast. |
| **`mise` file layout** | Consolidated `.config/mise/{config.toml,conf.d/,locks/,mise.lock,tasks/}` | Root `mise.toml` + `.mise/tasks/` | Trims two top-level entries while remaining 100% native to `mise`, `mise-action`, `mise-vscode`, and Renovate; newcomers look inside `.config/mise/` to browse custom tasks. |
| **Community health docs** | `.github/` policies + root `DEVELOPING.md` and legal/governance files | Keeping all policy Markdown files at root or hiding `DEVELOPING.md` under `docs/` | Keeps the root focused immediately while keeping GitHub Community Profile, Scorecard checks, and root developer manual discovery intact without forcing a `docs/` folder; assumes GitHub as the primary forge. |

> [!WARNING]
> **When Not to Centralize Configs Under `.config/`**
> If contributors frequently execute raw CLI linters (`typos`, `hadolint`, `yamllint`, `oxlint`, `oxfmt`) directly outside a task runner or use editors that do not read `.vscode/settings.json`, leaving those config files at root avoids silent fallback to unconfigured defaults.

## Adopting This Pattern Elsewhere

You can apply these structural principles cleanly to any new or existing codebase outside `markurtz/hello-agentic`:

1. **Move native `.config/` tools first:** Relocate `mise`, `cargo-deny`, `cargo-nextest`, `rumdl`, `tombi`, and `Vale` configurations into `.config/`—every one picks them up automatically.
2. **Pair non-XDG configs with editor settings:** Whenever you move `typos`, `hadolint`, `oxfmt`, or `oxlint` into `.config/`, commit matching paths in `.vscode/settings.json` and wrapper task flags, while leaving zero-flag tools like `.pre-commit-config.yaml` at root if contributors run them directly.
3. **Keep the primary language at `.`, grow via workspaces:** Let your main package follow standard root layout (`src/`/`tests/`), and add `packages/`, `crates/`, or `apps/` workspace folders only when secondary runtimes or deployables join the repo.
4. **Align `CODEOWNERS` around blast radius:** Protect workflows, task definitions, hook scripts, and security scanner configs strictly so build and agent instructions never change without review.

## See Also and References

- **Internal documentation:** [Concepts Hub](../index.md) · [Blocks, Not Forks: Declarative Composition](blocks-and-composition.md) · [The Four-Tier File Ownership Model](generated-and-owned-files.md) · [Architecture Overview](../../project/architecture.md) · [Development Guide](../../project/developing.md) · [Blocks Guide](../../guides/blocks.md) · [Polyglot Guide](../../guides/polyglot.md) · [Task Verbs Reference](../../reference/verbs.md)
- **Additional references:** [Renovate Copier Manager](https://docs.renovatebot.com/modules/manager/copier/) · [Block Reference](../../reference/blocks.md) · [Question Reference](../../reference/questions.md) · [Adopting an Existing Repo](../../getting-started/adopting.md)
