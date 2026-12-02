---
title: "Core Quality Stack: Format, Lint, Links and Prose"
description: "How pinned single-binary tools, shared formatting contracts with code generators, and offline-first CI gates keep non-code files consistent across every repository."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Core Quality Stack: Format, Lint, Links, and Prose

Most quality pipelines focus exclusively on application code while leaving documentation, workflows, manifests, configuration files, and shell helpers under-checked. Unquoted YAML octal literals silently alter permissions, forgotten dot-directories miss spell-checks, formatters contradict code generators, and live HTTP link checks break pull requests on third-party rate limits. Standardizing Markdown, YAML, TOML, JSON, shell scripts, spelling, links, and prose behind pinned native binaries and clear task contracts keeps local edits, editors, git hooks, containers, and CI completely aligned.

- **One native CLI stack routed through `mise`:** Formatters and linters run as version-pinned Rust, Go, Haskell, and isolated Python tools rather than composite GitHub Actions or ad-hoc runtimes.
- **Exact parity across editors, formatters, and generators:** Code generators and template filters emit the same layout `oxfmt` enforces, `.editorconfig` drives shell formatting without corrupting Python scripts, and formatters and linters share compatible rules.
- **Fast offline PR gates separated from cached weekly sweeps:** Pull requests validate formatting, semantics, spelling, local relative/fragment links, and prose errors with zero network dependency, while external link verification runs on a weekly schedule with isolated caches.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Newcomers, application engineers, maintainers, and platform teams adopting or adapting this repository quality model internally.
> - **Quality Layers Covered:** File formatting (`core:format`), static linting (`core:lint`), JS/TS checks (`node:format` / `node:lint`), local vs. external links (`core:lint`, `core:test-int`, `docs:links*`), and prose (`docs:prose`).
> - **Foundational Standards:** [CommonMark](https://spec.commonmark.org/current/), [GitHub Flavored Markdown](https://github.github.com/gfm/), [TOML 1.1.0](https://github.com/toml-lang/toml/releases/tag/1.1.0), and [EditorConfig](https://github.com/editorconfig/specification/releases/tag/v0.17.2).

## Why Non-Code Quality Systems Drift and Fail

Across polyglot repositories, formatting and documentation checks tend to break along four structural lines:

1. **Runner and wrapper drift between CI and laptops:** Wrapping tools inside ecosystem-specific GitHub Actions—such as incidents seen in [`lychee-action`](https://github.com/lycheeverse/lychee-action/security/advisories/GHSA-65rg-554r-9j5x) or hook distribution churn like the [`yamlfmt` pre-commit revert](https://github.com/google/yamlfmt/releases/tag/v0.19.0)—creates divergence between what runs locally and what CI enforces.
2. **Formatter vs. generator collisions:** When code generators write JSON or JSON5 files using plain defaults while a formatter wraps arrays or quotes differently, every `gen --check` contradicts `format --check`.
3. **Silent coverage gaps and permissive defaults:** Source spell checkers skip dot-directories (`.github/`, `.config/`, `.agents/`) by default, YAML linters allow ambiguous octal integers unless configured otherwise, and `.editorconfig` globs can accidentally apply shell tabs to extensionless Python task scripts.
4. **Flaky network dependencies on the critical path:** Live HTTP link checks in pull requests fail unpredictably when public hosts return `403`, `429`, or `503` to automated clients (documented in real-world configs like [`rvben/rumdl`](https://github.com/rvben/rumdl/blob/main/.lychee.toml)), stalling merges unrelated to documentation.

## Four-Layer Architecture and Mental Model

Instead of scattering tool invocations across IDE plugins, pre-commit hooks, and workflow YAML, every caller enters through the same pinned `mise` verbs configured under `.config/`, `.editorconfig`, and `.gitattributes`:

```mermaid
flowchart LR
    cfg["Shared Rules in .config and .editorconfig"] --> fmt["mise run format Rewrites Syntax"]
    cfg --> lint["mise run lint Offline Structural Checks"]
    cfg --> prose["mise run docs:prose Offline Docs and Policies"]
    fmt --> pr["Fast Offline PR Gate"]
    lint --> pr
    prose --> pr
    cfg --> sweep["Weekly Network Sweep with Isolated Caches"]
```

Separating **rewriting** (`format`) from **enforcement** (`lint` and `docs:prose`) lets developers and editor save hooks auto-fix layout deterministically while CI verifies both formatting compliance (`format --check`) and semantic/security invariants without mutating the workspace:

| Layer & Surface | Formatter (`format`) | Linter (`lint` / `docs:prose`) | Design Responsibility |
| :--- | :--- | :--- | :--- |
| **Markdown** | [`rumdl`](https://github.com/rvben/rumdl/releases/tag/v0.3.5) `fmt` | `rumdl check` (`gfm` flavor) | Formats prose/lists cleanly; validates 90 structural/GFM rules and flags unsafe HTML (`<script>`, `<iframe>`, `<form>`). |
| **YAML** | [`yamlfmt`](https://github.com/google/yamlfmt/releases/tag/v0.21.0) | [`yamllint`](https://github.com/adrienverge/yamllint/releases/tag/v1.38.0) (`--strict`) | Enforces 2-space indentation, 1-space inline comments, `on:` key compatibility, and forbids unquoted octal literals. |
| **TOML** | [`tombi`](https://github.com/tombi-toml/tombi/releases/tag/v1.11.3) `format` | `tombi lint --offline` | Auto-discovers `.config/tombi.toml`, checks conservative `v1.0.0` portability, and preserves intentional table order. |
| **JSON, JSONC, JSON5** | [`oxfmt`](https://github.com/oxc-project/oxc/releases) | `gen --check` & syntax checks | Shares one `printWidth: 100` contract across static configs and runtime Python/Jinja generators with zero Node.js required. |
| **JS & TypeScript** | `oxfmt` (`node:format`) | `oxlint --deny-warnings` | Reuses the exact standalone Rust `oxc` binaries for JS/TS without waiting on `node_modules` installation. |
| **Shell & Task Scripts** | [`shfmt`](https://github.com/mvdan/sh/releases/tag/v3.14.1) | [`ShellCheck`](https://github.com/koalaman/shellcheck/releases/tag/v0.11.0) | Reads bash dialect and tab settings from `.editorconfig`, while explicit overrides protect Python PEP 723 tasks at 4 spaces. |
| **Spelling** | — | [`typos`](https://github.com/crate-ci/typos/releases/tag/v1.52.2) | Scans source, docs, and hidden directories (`.github/`, `.config/`, `.agents/`) using a low-noise typo dictionary. |
| **Links & Anchors** | — | [`lychee`](https://github.com/lycheeverse/lychee/releases/tag/lychee-v0.24.2) | Checks local paths and heading fragments offline on PRs; checks external URLs weekly with rate-limit tolerance and split caches. |
| **Documentation Prose** | — | [`Vale`](https://github.com/vale-cli/vale/releases/tag/v3.28.1) | Runs offline against `docs/`, `README.md`, and `.github/` / root community policies; fails on `error` alerts while keeping style warnings non-blocking. |

## Core Design Principles

### 1. Agree Before Enforcing Between Formatters and Linters

Whenever two tools inspect the same file type, their layout settings must match by construction so running `format` never introduces a `lint` failure:

- **YAML spacing:** Configuring `yamlfmt` (`pad_line_comments: 1`, `indentless_arrays: false`) alongside [`yamllint`'s rule config](https://github.com/adrienverge/yamllint/blob/master/yamllint/conf/default.yaml) guarantees indentation, line length (`line-length: disable`), and inline comments never disagree while strictly forbidding ambiguous `0755`-style octal literals (`octal-values`).
- **Safe Markdown HTML:** Setting `flavor = "gfm"` per [rumdl's GFM specification](https://github.com/rvben/rumdl/blob/main/docs/flavors/gfm.md) allows safe layout markup where explicitly permitted (`README.md`, docs landing page) while still catching dangerous tags everywhere else.
- **TOML conservatism & banner preservation:** Auto-discovering [`.config/tombi.toml`](https://github.com/tombi-toml/tombi/blob/main/docs/src/routes/docs/configuration.mdx) (`toml-version = "v1.0.0"`, schema key-reordering disabled) gives consistent formatting and validation without reordering intentional config sections or emitting syntax unsupported by stdlib `tomllib` and package managers.
- **Single `.editorconfig` boundary for extensionless tasks:** `.config/mise/tasks/` mixes Bash scripts with extensionless PEP 723 Python tools. `.editorconfig` supplies `shfmt`'s dialect (`shell_variant = bash`, `switch_case_indent = true`) per [`shfmt`'s manual](https://github.com/mvdan/sh/blob/master/cmd/shfmt/shfmt.1.scd) and pins explicit 4-space space-indentation sections for `*.py` helpers and Python file tasks so format-on-save never mixes tabs into Python code.

### 2. Unify JSON and JavaScript Behind Native Binaries With Generator Parity

Promoting standalone Rust `oxfmt` into core checks gives non-Node repositories (`general`, `python`, `rust`) deterministic JSON, JSONC, and JSON5 formatting alongside `node` blocks that share `oxfmt` and `oxlint` for JavaScript and TypeScript—cutting out Node.js runtime installs and npm catalog duplication.

To prevent generators (`agents:gen`, `repo:gen`, Copier templates, and OpenAPI schema exports) from conflicting with `oxfmt`:

1. **Template-time JSON** (`extensions/fmt.py`) uses `json_doc(width=100)`, collapsing short primitive arrays onto one line exactly like `oxfmt` (`printWidth: 100`).
2. **Stdlib Python task generators** reuse matching pure-Python layout helpers (`_json_layout` for `.json`, `_json5_layout` with unquoted JS-identifier keys and trailing commas for `.json5`) so `mise run gen --check` and `mise run format --check` produce byte-for-byte identical output.

### 3. Eliminate Hidden-Directory Blind Spots

Because control-plane files live in dot-directories—workflows and policies in `.github/`, tool and task definitions in `.config/`, agent hooks in `.agents/`, and containers in `.devcontainer/`—[`typos`](https://github.com/crate-ci/typos/blob/master/docs/reference.md) explicitly sets `ignore-hidden = false` and excludes only `.git/**`, lockfiles, generated snapshots, and scratch caches. That catches misspelled workflow jobs, skill descriptions, and community policies on every lint pass without manual directory lists.

### 4. Isolate Offline PR Determinism From Networked Sweeps

Pull-request checks must remain reproducible even in offline sandboxes or during third-party outages:

- **Offline PR & build gates:** `core:lint` runs `lychee --offline` over Markdown files, `docs:lint` runs offline Vale prose lint (`docs:prose`) early in Stage 1 CI, `docs:test-e2e` (`DOCS_E2E_SKIP_BUILD=1` after `docs:build`, invoking `docs:links`) runs `lychee --offline` with `include_fragments = "anchor-only"` per [`lychee`'s configuration](https://github.com/lycheeverse/lychee/blob/master/lychee-bin/src/config/mod.rs) over the strict-built static HTML site, and `tombi` runs strictly `--offline`.
- **Weekly external sweeps:** Only scheduled `weekly.yml` runs (and explicit `mise run core:test-int` invocations) check live external URLs, honoring `LINKS_OFFLINE=1` when debugging locally, accepting rate-limit/bot-wall HTTP codes (`403`, `429`), and keeping the built-site cache at `.cache/lychee-site.cache` separate from root `.lycheecache`.
- **Zero-network blocking prose:** [`Vale`](https://github.com/vale-cli/vale/blob/v3/README.md) runs using only its embedded style and a committed project vocabulary (avoiding runtime style downloads flagged in [`Vale`'s security policy](https://github.com/vale-cli/vale/blob/v3/SECURITY.md)), checking both `docs/` and all root/`.github/` community files pulled into the site and failing on `error`-level alerts while letting style suggestions surface as warnings.

## Trade-Offs and Alternatives

| Dimension | Adopted Pattern | Alternative Approach | Trade-Off & Rationale |
| :--- | :--- | :--- | :--- |
| **Execution surface** | Version-pinned native CLIs behind `mise` verbs | Composite GitHub Actions or per-language npm/pip runners | Eliminates local-vs-CI drift and secondary Node/Python bootstrap steps; assumes contributors activate or install `mise`. |
| **Non-code stack** | Dedicated single-purpose binaries (`rumdl`, `yamlfmt`, `yamllint`, `tombi`, `oxfmt`) | Multi-format WASM plugins (`dprint`) or JS monorepo tools (`Prettier`, `markdownlint-cli2`, [`Biome`](https://github.com/biomejs/biome/releases/tag/v2.6.9)) | Avoids runtime WASM downloads, cold-start lag, and Node.js dependencies; trades managing a curated list of 6–8 small binaries cleanly locked in one lockfile. |
| **Generated JSON files** | Shared `printWidth: 100` layout helper across generators and `oxfmt` | Excluding generated JSON from `format` entirely | Lets `mise run format` check every config file without exemption drift; new JSON writers must reuse `_json_layout` / `json_doc`. |
| **Prose & spelling** | Fast code dictionary (`typos`) + embedded offline `Vale` | External word lists (`cspell`) or remote style/LLM prose packs | Minimal false positives and zero external network calls during builds; domain-specific product names require one line in `.config/typos.toml` or `accept.txt`. |

> [!WARNING]
> **When to Adapt These Defaults**
> If a repository intentionally adopts TOML `1.1.0`-only features across modern parsers or enforces an external house style guide (such as Google or Microsoft `Vale` rule packages), pin checksum-verified vendored styles locally and opt targeted configs into `toml-version = "v1.1.0"` rather than opening PR CI to live network fetches.

## Using and Extending This Pattern Internally

You can apply or extend the same quality architecture cleanly inside this repository or any external codebase:

1. **Route every file check through `CHANGED_ONLY=1` and `.gitattributes`:** Mark vendored or rendered fixtures `skip-checks` in `.gitattributes` so per-file formatters skip them automatically while changed-file filtering speeds up pre-commit hooks (`mise run check:fast`).
2. **Keep generated configs format-identical:** Whenever introducing a new JSON or TOML writer, match the repository JSON/TOML formatting rules (`json_doc` / `_json_layout` or `tombi.toml`) so automated regeneration (`gen --check`) and formatting (`format --check`) reinforce one another.
3. **Curate vocabularies instead of weakening gates:** When introducing new domain acronyms or proper nouns, add identifier terms to `.config/typos.toml` (`[default.extend-words]`) and documentation terms to `.config/vale/styles/config/vocabularies/Project/accept.txt` rather than disabling rules or passing `--no-exit`.
4. **Separate offline PR checks from external availability checks:** Keep every pull-request check 100% deterministic without outbound DNS dependencies, and run external link validation on a weekly schedule with separate cache paths.

## See Also and References

- **Related repository guides:** [Unified Interface: `mise.toml`, Tool Pinning, and Verbs](mise-and-standard-verbs.md) · [Repository Structure and `.config/` Centralization](../architecture/repo-structure.md) · [Development Guide (`DEVELOPING.md`)](../../project/developing.md) · [Configuration Reference](../../reference/configuration.md) · [Verbs Reference](../../reference/verbs.md)
- **Tool configuration references:** [`yamlfmt` Config Reference](https://github.com/google/yamlfmt/blob/main/docs/config-file.md) · [`yamllint` Changelog](https://github.com/adrienverge/yamllint/blob/master/CHANGELOG.rst) · [`rumdl` `mdformat` Benchmark](https://github.com/rvben/rumdl/blob/main/docs/mdformat-comparison.md)
