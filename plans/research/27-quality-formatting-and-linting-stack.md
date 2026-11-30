<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T27` — Core Quality Stack: Format, Lint, Links & Prose

- **Task ID:** `T27` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/tooling/quality-formatting-and-linting-stack.md`
- **Interactive Decision Package:** `.renders/decision-27-quality-formatting-and-linting-stack.html` *(gitignored; standalone Turn 1 view)*
- **Priority / Scope:** `P2` · `R+B` · **Mode:** `Completed` *(Live-verified `2026-11-29`)*
- **Current Stage:** `Done` *(Stages A–D complete and verified across full `check`, `self --check`, `docs:prose`, `docs:links`, and `test-int`)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** Approved (`2026-11-29`)
- **Preflight & Live Refresh Record:** Stage A sources accessed `2026-11-24`; live repository state re-verified `2026-11-27` on `main` (uncommitted pre-existing workspace changes preserved; only this brief and the gitignored `.renders/` HTML package were written).

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

Repositories that span Markdown docs, YAML workflows, TOML manifests, shell tasks, and prose cannot rely on language-specific linters alone. Across well-maintained open-source templates and polyglot monorepos, six practices define the current baseline:

- **Invoke pinned native tools through a single task contract instead of drifting CI wrapper actions:** Running deterministic Rust, Go, Python, or Haskell CLIs via one tool-pinned task runner (`mise run format` / `mise run lint`) guarantees identical behavior locally, in git hooks, in CI, and in agent sandboxes, avoiding Node.js runtime sprawl and composite-action injection surfaces ([`lychee-action` GHSA-65rg-554r-9j5x](https://github.com/lycheeverse/lychee-action/security/advisories/GHSA-65rg-554r-9j5x), [`yamlfmt` v0.19.0 pre-commit revert](https://github.com/google/yamlfmt/releases/tag/v0.19.0)) `[Fact · H]`.
- **Separate formatting from linting and align their rule sets:** Formatters rewrite syntax deterministically (`format` / `format --check`), while linters enforce semantic, structural, or security rules (`lint`). Where two tools touch the same file format (`yamlfmt` + `yamllint`, `shfmt` + `shellcheck`, `rumdl fmt` + `rumdl check`), their configurations must agree on indentation, comments, line length, and trailing newlines so CI checks never contradict local auto-formatting ([`yamlfmt` Basic Formatter Config](https://github.com/google/yamlfmt/blob/main/docs/config-file.md), [`yamllint` Configuration](https://github.com/adrienverge/yamllint/blob/master/docs/configuration.rst)) `[Fact · H]`.
- **Centralize configs in `.config/` and keep dot-directories in lint and spell-check scope:** Moving tool configurations under `.config/` declutters the repository root, while explicit `--config` flags ensure tools do not lose discovery. Crucially, source-code spell checkers such as `typos` ignore hidden directories by default (`ignore-hidden = true`), so repositories that keep workflows, hooks, configs, and agent files in `.github/`, `.config/`, `.mise/`, and `.agents/` must explicitly opt hidden directories back in ([`typos` Reference](https://github.com/crate-ci/typos/blob/master/docs/reference.md)) `[Fact · H]`.
- **Split link checking into offline PR gates and cached, status-tolerant scheduled sweeps:** Live external HTTP checks fail unpredictably in pull requests because major developer hosts (`npmjs.com`, Stack Overflow, GitHub `/stargazers`, VS Code Marketplace) return `403`, `404`, or `503` to automated clients ([`rvben/rumdl/.lychee.toml`](https://github.com/rvben/rumdl/blob/main/.lychee.toml)). Modern docs pipelines run local path and anchor-fragment checks offline on every PR and isolate network checks to cached weekly jobs that accept rate-limit and bot-wall statuses `[Fact · H]`.
- **Keep prose linting offline, graduated by severity, and aligned with included sources:** Tools such as Vale separate non-blocking `suggestion`/`warning` feedback from CI-failing `error` rules ([`vale-cli/vale` CLI Flags](https://github.com/vale-cli/vale/blob/v3/cmd/vale/flag.go)) and support committed project vocabularies without downloading unpinned external style packages (`vale sync` is explicitly in Vale's security boundary per [`vale-cli/vale` `SECURITY.md`](https://github.com/vale-cli/vale/blob/v3/SECURITY.md)). Every hand-authored Markdown source rendered into the docs site—including root and `.github/` community files pulled in via site macros—needs prose coverage `[Fact · H]`.
- **Track upstream parser maintenance and specification revisions:** Tool selection is not static. Following the release of [TOML `1.1.0`](https://github.com/toml-lang/toml/releases/tag/1.1.0) on `2025-12-24`, projects are actively migrating from the largely stagnant `tamasfe/taplo` (`0.10.0`, `2025-05-23`) to `tombi-toml/tombi` (`v1.11.3`, `2026-11-16`), while `EditorConfig`-driven `shfmt` standardized on `language_dialect` and `case_indent` ([`shfmt` Manual](https://github.com/mvdan/sh/blob/master/cmd/shfmt/shfmt.1.scd)) `[Fact · H]`.

### Authoritative Specifications, Standards & Frameworks

- **[CommonMark](https://spec.commonmark.org/current/), [GFM](https://github.github.com/gfm/), and [`rvben/rumdl`](https://github.com/rvben/rumdl/releases/tag/v0.3.6) (`v0.3.6`, `2026-11-24`):** Rust-native Markdown linter (90 rules) and formatter. Supports 12+ built-in Markdown flavors (`standard`, `gfm`, `mkdocs`, `mdx`, `quarto`, `pandoc`, `obsidian`, `kramdown`, `azure_devops`, `myst`, `hugo`, `mdg`, plus experimental `gh-aw` per [`docs/stability.md`](https://github.com/rvben/rumdl/blob/main/docs/stability.md)). Under `flavor = "gfm"`, `MD033` permits benign inline HTML while still flagging security-sensitive tags such as `<script>`, `<iframe>`, and `<form>`, and `MD034` supports extended GFM autolinks ([`docs/flavors/gfm.md`](https://github.com/rvben/rumdl/blob/main/docs/flavors/gfm.md)). Both `[global] disable` and per-rule `enabled = false` are valid in [`rumdl.schema.json`](https://github.com/rvben/rumdl/blob/main/rumdl.schema.json); `force_exclude` / `--force-exclude` has been deprecated since `v0.0.156` (`docs/stability.md`) `[Fact · H]`.
- **[`executablebooks/mdformat`](https://github.com/executablebooks/mdformat/releases/tag/1.0.0) (`1.0.0`, `2025-10-16`):** CommonMark-compliant Python formatter (`mdformat`) extended with plugins (`mdformat-gfm`, `mdformat-frontmatter`); formatting only, no lint rules ([`README.md`](https://github.com/executablebooks/mdformat/blob/master/README.md), [`rumdl` `mdformat` Comparison](https://github.com/rvben/rumdl/blob/main/docs/mdformat-comparison.md)) `[Fact · H]`.
- **[`google/yamlfmt`](https://github.com/google/yamlfmt/releases/tag/v0.21.0) (`v0.21.0`, `2026-01-05`) & [`adrienverge/yamllint`](https://github.com/adrienverge/yamllint/releases/tag/v1.38.0) (`v1.38.0`, `2026-01-13`):** `yamlfmt` is a Go AST-preserving YAML formatter configured via `.yamlfmt` or `-conf` ([`docs/config-file.md`](https://github.com/google/yamlfmt/blob/main/docs/config-file.md)). `yamllint` is a Python YAML linter whose `default.yaml` enables structural/indentation/truthy/key-duplicate rules while disabling `empty-values`, `octal-values`, `float-values`, and `key-ordering` ([`yamllint/conf/default.yaml`](https://github.com/adrienverge/yamllint/blob/master/yamllint/conf/default.yaml)); `v1.38.0` adds Python 3.14 support, `pathspec >= 1.0.0` gitignore-semantics for `ignore`/`yaml-files`, and `quoted-strings` `quote-type: consistent` ([`CHANGELOG.rst`](https://github.com/adrienverge/yamllint/blob/master/CHANGELOG.rst)) `[Fact · H]`.
- **[TOML `1.1.0`](https://github.com/toml-lang/toml/releases/tag/1.1.0) (`2025-12-24`), [`tamasfe/taplo`](https://github.com/tamasfe/taplo/releases/tag/release-taplo-cli-0.10.0) (`0.10.0`, `2025-05-23`), & [`tombi-toml/tombi`](https://github.com/tombi-toml/tombi/releases/tag/v1.11.3) (`v1.11.3`, `2026-11-16`):** `taplo` targets TOML `1.0.0` ([`README.md`](https://github.com/tamasfe/taplo/blob/master/README.md)) and its CLI `LintCommand` defaults `default_schema_catalogs` to `false` ([`crates/taplo-cli/src/args.rs`](https://github.com/tamasfe/taplo/blob/master/crates/taplo-cli/src/args.rs) L170–172)—so `taplo lint` without `--default-schema-catalogs` or explicit `[[rule]]` schema paths only validates syntax. Moreover, `taplo` `0.10.0` still references `json.schemastore.org`; the fix to `www.schemastore.org` ([commit `08f343be`](https://github.com/tamasfe/taplo/commit/08f343be02ce1b20296470396a42f0fa47820449), `2026-07-28`) remains unreleased. `tombi` actively supports TOML `1.1.0`, SchemaStore catalogs (`tombi://www.schemastore.org/...`), and per-file `toml-version = "v1.0.0"` overrides ([`tombi-toml/tombi`](https://github.com/tombi-toml/tombi/blob/main/README.md)) `[Fact · H]`.
- **[EditorConfig Specification `v0.17.2`](https://github.com/editorconfig/specification/releases/tag/v0.17.2) (`2024-09-23`), [`mvdan/sh` (`shfmt`)](https://github.com/mvdan/sh/releases/tag/v3.14.1) (`v3.14.1`, `2026-09-06`), & [`koalaman/shellcheck`](https://github.com/koalaman/shellcheck/releases/tag/v0.11.0) (`v0.11.0`, `2026-01-05`):** `shfmt` reads `.editorconfig` directly (unless parser/printer CLI flags are passed) and documents `language_dialect` and `case_indent` as the current keys, noting that `shell_variant` and `switch_case_indent` are older spellings ([`cmd/shfmt/shfmt.1.scd`](https://github.com/mvdan/sh/blob/master/cmd/shfmt/shfmt.1.scd) L172–191). `shfmt v3.13.1` (`2026-04-06`) added `[[zsh]]` EditorConfig sections and `v3.14.0` (`2026-08-28`) added `--detect`; `ShellCheck v0.11.0` added `SC2327`–`SC2335` and Bash 5.3 support while disabling `SC2002` by default `[Fact · H]`.
- **[`crate-ci/typos`](https://github.com/crate-ci/typos/releases/tag/v1.52.2) (`v1.52.2`, `2026-11-11`):** Rust source-code spell checker using a curated typo correction dictionary rather than an allowlist dictionary. By default in [`docs/reference.md`](https://github.com/crate-ci/typos/blob/master/docs/reference.md) (L22–26, L74–94), `files.ignore-hidden = true` and `files.ignore-dot = true` skip dot-directories (`.github/`, `.config/`, `.mise/`, `.agents/`) `[Fact · H]`.
- **[`lycheeverse/lychee`](https://github.com/lycheeverse/lychee/releases/tag/lychee-v0.24.2) (`v0.24.2`, `2026-10-12`):** Async Rust link checker. [`lychee-bin/src/config/mod.rs`](https://github.com/lycheeverse/lychee/blob/master/lychee-bin/src/config/mod.rs) (L83–105, L489–566) confirms `include_fragments` accepts `none`, `anchor-only`, `text-only`, or `full` (default `none`) and `index_files` accepts a list of directory index candidates; [`lychee.example.toml`](https://github.com/lycheeverse/lychee/blob/master/lychee.example.toml) documents `cache`, `max_cache_age`, `accept`, and `exclude_all_private` `[Fact · H]`.
- **[`vale-cli/vale`](https://github.com/vale-cli/vale/releases/tag/v3.28.1) (`v3.28.1`, `2026-11-19`):** Go syntax-aware prose linter. By default, Vale exits `0` on `suggestion` and `warning` alerts and `1` only on `error` alerts; `--no-exit` suppresses nonzero exit even on errors ([`cmd/vale/flag.go`](https://github.com/vale-cli/vale/blob/v3/cmd/vale/flag.go) L36). `v3.27.0` (`2026-11-12`) added NLP-backed French, German, and Spanish support; `v3.28.0` (`2026-11-19`) added Markdoc support and slimmed container images; [`README.md`](https://github.com/vale-cli/vale/blob/v3/README.md) points to `https://docs.vale.sh` `[Fact · H]`.

#### Current State of Repository Tooling (Verified `2026-11-24`, Repo Pins Re-Verified `2026-11-27`)

| Tool / Standard | Role | Repo Pin (Live `2026-11-27`) | Latest Verified (`2026-11-24`) | Notes & Deprecations |
| :--- | :--- | :--- | :--- | :--- |
| **`rumdl`** | Markdown format + lint | `0.3.6` | `v0.3.6` (`2026-11-24`) | Current Rust binary; 90 rules, 12+ flavors (`gfm`, `mkdocs`, etc.); `force_exclude` deprecated. |
| **`mdformat`** *(swap)* | Markdown format (fallback) | unpinned (`uvx`) | `1.0.0` (`2025-10-16`) | Stable `1.0` Python formatter; no lint rules; swaps formatting only via `CORE_MARKDOWN=mdformat`. |
| **`yamlfmt`** | YAML formatter | `0.21.0` | `v0.21.0` (`2026-01-05`) | Current Go binary; `v0.19.0` reverted pre-commit hook changes after CI breakage. |
| **`yamllint`** | YAML linter | `pypi:yamllint` `1.38.0` | `v1.38.0` (`2026-01-13`) | Current Python linter (migrated from `pipx:` to `pypi:`); `v1.38.0` added gitignore `ignore` semantics. |
| **`taplo`** | TOML format + lint | `0.10.0` | `0.10.0` (`2025-05-23`) | Stale (18 mo since release); TOML `1.0.0` only; `SchemaStore` URL fix unreleased (`2026-07-28`). |
| **`shfmt`** | Shell formatter | `3.14.1` | `v3.14.1` (`2026-09-06`) | Current Go binary; `shell_variant`/`switch_case_indent` superseded by `language_dialect`/`case_indent`. |
| **`shellcheck`** | Shell linter | `0.11.0` | `v0.11.0` (`2026-01-05`) | Current compiled Haskell binary; adds `SC2327`–`SC2335` and Bash 5.3 support. |
| **`typos`** | Source spell checker | `1.52.2` | `v1.52.2` (`2026-11-11`) | Current Rust binary; skips dot-directories unless `ignore-hidden = false` is configured. |
| **`lychee`** | Local & external links | `0.24.2` | `v0.24.2` (`2026-10-12`) | Current Rust binary; supports `include_fragments = "anchor-only"` and `index_files`. |
| **`vale`** | Prose style & spelling | `3.28.1` | `v3.28.1` (`2026-11-19`) | Current Go binary; `v3.27.0` added `fr`/`de`/`es`; `v3.28.0` added Markdoc. |
| **`tombi`** *(alt)* | TOML format + lint + LSP | — | `v1.11.3` (`2026-11-16`) | Active Rust successor to `taplo`; supports TOML `1.1.0` and `tombi://` SchemaStore. |
| **`markdownlint-cli2`** *(alt)* | Markdown linter | — | `v0.24.2` (`2026-11-20`) | Active Node.js linter; ~10.2x slower cold start than `rumdl` in Rust Book benchmark. |
| **`dprint`** *(alt)* | Multi-format formatter | — | `0.65.0` (`2026-11-16`) | Rust WASM-plugin formatter covering Markdown, TOML, YAML, JSON, and code blocks. |
| **`Prettier`** *(alt)* | Multi-format formatter | — | `3.10.1` (`2026-11-12`) | Node.js formatter for Markdown, YAML, JSON, JS/TS; ~22.3x slower than `rumdl` cold start. |
| **`oxfmt` / `Biome`** *(alts)* | Web / multi-format tools | — | `oxfmt v0.80.0` / `Biome v2.6.9` | Rust formatters (`oxfmt` covers JS/TS/JSON/YAML/MD/TOML via Prettier parity; `Biome` covers JS/TS/JSON/CSS/HTML). |
| **`codespell` / `cspell`** *(alts)* | Spell checkers | — | `v2.4.3` / `v10.5.2` | `codespell` (Python correction list) and `cspell` (Node dictionary allowlist requiring tuning). |
| **`Harper` / `textlint`** *(alts)* | Prose & grammar linters | — | `v3.3.0` / `v16.1.3` | `Harper` (Rust editor-first grammar LSP); `textlint` (Node AST-based prose linter). |
| **`mlc` / `markdown-link-check`** *(alts)* | Link checkers | — | `v2.0.0` / `v3.15.0` | `mlc` (Rust Markdown-only); `markdown-link-check` (Node Markdown-only; neither checks built HTML). |

### Common Production Setups & Trade-Off Patterns

| Approach / Pattern | Strengths (Strongest Case For It) | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **Dedicated native binaries per domain (`rumdl`, `yamlfmt`+`yamllint`, `shfmt`+`shellcheck`, `typos`, `lychee`, `vale`) *(adopted)* | Best-in-class rule depth per format (90 Markdown rules + flavors, shell AST analysis, built HTML + anchor fragment checks, zero-tuning code spell checks, offline prose vocab); fast native cold starts; zero Node.js dependency in core repos. | More config files under `.config/` (`.rumdl.toml`, `.yamlfmt.yaml`, `.yamllint.yaml`, `.taplo.toml`, `.typos.toml`, `.lychee.toml`, `.vale.ini`); `yamllint` still pulls a Python `pypi:` env and `taplo` has stagnated relative to `tombi`. | Polyglot templates and `mise`-orchestrated repos without Node.js in `minimal` or `python` tiers. |
| **Universal multi-format formatter (`dprint` `0.65.0` or `oxfmt` `v0.80.0`)** | One config (`.dprint.jsonc` or `.oxfmtrc.json`) formats Markdown, YAML, TOML, JSON, and even fenced code blocks inside Markdown; Rust-speed execution. | Formatting-only—still requires separate linters (`yamllint`/`rumdl`/`shellcheck`) for semantic and structural rules; `dprint` plugins rely on external Wasm URLs and `oxfmt` targets JS/Node ecosystems. | Repos already running `node` or `pnpm` (`jdx/mise`) or teams prioritizing minimal formatter config over Markdown lint depth. |
| **Node.js docs & prose stack (`markdownlint-cli2` + `Prettier` + `cspell` + `textlint`)** | Ubiquitous editor parity (`Prettier` + VS Code Spell Checker) and rich AST-based custom prose plugins (`textlint`). | ~10x–22x slower cold-start than `rumdl` on large doc trees (`docs/benchmarks.md`); `cspell` produces high false-positive rates on code identifiers until tuned; pulls Node.js into non-JS repositories. | Frontend-heavy monorepos (`oxc`, `zed`, Docusaurus sites) where Node.js is already mandatory. |
| **`tombi` (`v1.11.3`) vs. `taplo` (`0.10.0`) for TOML** | `tombi` actively tracks TOML `1.1.0` (`2025-12-24`), ships live SchemaStore integrations (`tombi://www.schemastore.org/...`), and lets projects pin `toml-version = "v1.0.0"` on `Cargo.toml` or `pyproject.toml`. | `tombi` is more opinionated about key/table sorting and defaults; migrating from `taplo` swaps VS Code's `even-better-toml` formatting rules and re-formats existing TOML files. | New TOML `1.1.0` projects or repos needing live schema validation (`pixi`, `biome`); `taplo` stays low-churn only while syntax-only TOML `1.0` suffices. |
| **Editor grammar LSP (`Harper` `v3.3.0`) vs. `Vale` (`v3.28.1`)** | `Harper` runs fast offline English grammar checks directly in VS Code, Neovim, and Zed without YAML style packages. | Lacks Vale's graduated `suggestion`/`warning`/`error` CI severity matrix, project vocabulary regex files (`accept.txt`), and multi-language (`fr`/`de`/`es`) or Markdoc/reST/HTML scoping. | Individual author editor ergonomics paired with Vale in CI for house terminology and consistent style. |
| **GitHub composite actions (`lychee-action`) vs. task-invoked binaries** | Zero setup boilerplate in simple single-workflow repositories. | Forks local vs. CI behavior, prevents offline PR parity, and exposes composite-action input injection risks (`CVE-2024-48908` in `lychee-action <2.0.2`). | Small single-purpose repos without a unified task runner (`mise`). |

### Open-Source Repository Benchmarks (Read Directly from Live Files on `2026-11-24`)

Eight actively maintained open-source repositories were inspected directly from their live repository files:

| Repository | Quality Stack & Config Layout | Notable Choices Read from Live Files |
| :--- | :--- | :--- |
| **[`astral-sh/uv`](https://github.com/astral-sh/uv)** | [`_typos.toml`](https://github.com/astral-sh/uv/blob/main/_typos.toml), [`check-fmt.yml`](https://github.com/astral-sh/uv/blob/main/.github/workflows/check-fmt.yml), [`check-lint.yml`](https://github.com/astral-sh/uv/blob/main/.github/workflows/check-lint.yml) | Sets `ignore-hidden = false` in `_typos.toml` so `.github/` and hidden configs are spell-checked; runs `prettier@3.9.0 --check .`, `shellcheck --shell bash --severity style`, `validate-pyproject`, and `typos` in CI. |
| **[`astral-sh/ruff`](https://github.com/astral-sh/ruff)** | [`.pre-commit-config.yaml`](https://github.com/astral-sh/ruff/blob/main/.pre-commit-config.yaml), [`.markdownlint.yaml`](https://github.com/astral-sh/ruff/blob/main/.markdownlint.yaml), `_typos.toml` | Pairs `mdformat` + `markdownlint-cli` + `prettier` + `typos` + `validate-pyproject` + `check-github-workflows` in `.pre-commit-config.yaml`; disables `MD013`, `MD033`, `MD041` globally for MkDocs Material compatibility. |
| **[`jdx/mise`](https://github.com/jdx/mise)** | [`hk.pkl`](https://github.com/jdx/mise/blob/main/hk.pkl), [`.oxfmtrc.json`](https://github.com/jdx/mise/blob/main/.oxfmtrc.json), [`.taplo.toml`](https://github.com/jdx/mise/blob/main/.taplo.toml), [`.yamllint.yml`](https://github.com/jdx/mise/blob/main/.yamllint.yml), [`.markdownlint.json`](https://github.com/jdx/mise/blob/main/.markdownlint.json), `.markdown-link-check.json` | Runs `mise x oxfmt -- oxfmt` and `shellcheck -x` inside `hk.pkl`; binds local repo JSON schemas (`./schema/mise-settings.json`, `./schema/mise-registry-tool.json`) inside `.taplo.toml` instead of relying on remote SchemaStore fetches. |
| **[`prefix-dev/pixi`](https://github.com/prefix-dev/pixi)** | [`tombi.toml`](https://github.com/prefix-dev/pixi/blob/main/tombi.toml), [`.dprint.jsonc`](https://github.com/prefix-dev/pixi/blob/main/.dprint.jsonc), [`typos.toml`](https://github.com/prefix-dev/pixi/blob/main/typos.toml), [`docs.yml`](https://github.com/prefix-dev/pixi/blob/main/.github/workflows/docs.yml) | Uses `tombi.toml` (`toml-version = "v1.1.0"`, pinning TOML `1.0.0` via `#:tombi` directives where needed), `dprint` (`pretty_yaml-v0.5.1.wasm`) for YAML, `typos` with `ignore-hidden = false`, and Zensical (`zensical.toml`) + `mike` for docs. |
| **[`biomejs/biome`](https://github.com/biomejs/biome)** | [`tombi.toml`](https://github.com/biomejs/biome/blob/main/tombi.toml), `.markdownlint.json`, `.biome.json` | Uses `tombi.toml` and explicitly overrides `Cargo.toml` to `toml-version = "v1.0.0"` with `tombi://www.schemastore.org/cargo.json` because downstream Cargo tools (`cargo-codspeed`) still parse TOML `1.0`. |
| **[`rvben/rumdl`](https://github.com/rvben/rumdl)** | [`.rumdl.toml`](https://github.com/rvben/rumdl/blob/main/.rumdl.toml), [`.lychee.toml`](https://github.com/rvben/rumdl/blob/main/.lychee.toml), [`.yamllint.yml`](https://github.com/rvben/rumdl/blob/main/.yamllint.yml) | Uses `disable = ["MD033"]` and `MD013` `tables = false, reflow = true` in `.rumdl.toml`; documents concrete HTTP bot-wall exclusions in `.lychee.toml` (`npmjs.com` 403, GitHub `/stargazers` 404, Stack Overflow 403, VS Code Marketplace 404/503). |
| **[`rust-lang/cargo`](https://github.com/rust-lang/cargo)** | [`typos.toml`](https://github.com/rust-lang/cargo/blob/master/typos.toml) | Uses `extend-ignore-identifiers-re` for 8–9 char git SHA-1 prefixes and `extend-ignore-words-re = ["^[a-zA-Z]{1,4}$"]` to eliminate short-token false positives. |
| **[`grafana/grafana`](https://github.com/grafana/grafana/blob/main/.vale.ini) & [`cockroachdb/docs`](https://github.com/cockroachdb/docs/blob/main/.vale.ini)** | `.vale.ini` | Demonstrates two production Vale patterns: `MinAlertLevel = warning` with `TokenIgnores` for shortcodes (`grafana`), and `MinAlertLevel = suggestion` with committed `Vocab` + `BlockIgnores` for custom Markdown containers (`cockroachdb/docs`). |

### Failure Modes, Incidents & Empirical Evidence

- **Composite-action command injection (`GHSA-65rg-554r-9j5x` / `CVE-2024-48908`, `CWE-94`, Low, affected `lycheeverse/lychee-action <2.0.2`, patched `2.0.2`):** The `lycheeVersion` input in `lycheeverse/lychee-action`'s composite `lychee-setup` step allowed arbitrary shell code injection ([advisory](https://github.com/lycheeverse/lychee-action/security/advisories/GHSA-65rg-554r-9j5x)). Invoking a `mise`-locked `lychee` binary directly eliminates third-party wrapper action attack surfaces `[Fact · H]`.
- **Pre-commit hook packaging regression (`google/yamlfmt` `v0.19.0`, `2025-10-17`):** `yamlfmt` `v0.18.0` modified its upstream `.pre-commit-hooks.yaml` definition and broke downstream CI pipelines, forcing `v0.19.0` to revert all pre-commit hook changes ([release notes](https://github.com/google/yamlfmt/releases/tag/v0.19.0)). Calling `mise run format` / `mise run check:fast` from `language: system` local hooks isolates repositories from upstream hook-manifest churn `[Fact · H]`.
- **IDE linter binary hijacking (`vscode-shellcheck` `v0.13.4`, `2021-03-14`):** `vscode-shellcheck` had to restrict `shellcheck.executablePath` to machine scope ([`CHANGELOG.md` commit `3d68e17`](https://github.com/vscode-shellcheck/vscode-shellcheck/blob/master/CHANGELOG.md)) so untrusted repository `.vscode/settings.json` files could not redirect the editor extension to an arbitrary binary `[Fact · H]`.
- **`taplo` `0.10.0` SchemaStore URL breakage (`2026-07-28`, unreleased):** `taplo` `0.10.0` (`2025-05-23`) still hardcodes `https://json.schemastore.org/api/json/catalog.json` in `DEFAULT_CATALOGS`; the upstream fix updating it to `www.schemastore.org` ([commit `08f343be`](https://github.com/tamasfe/taplo/commit/08f343be02ce1b20296470396a42f0fa47820449)) has not shipped in any release `[Fact · H]`.
- **Markdown cold-start latency benchmark (`rvben/rumdl` `docs/benchmarks.md`, Feb 2026 run across 478 Rust Book Markdown files, reviewed Aug 2026):** Measured process startup + full-corpus check: `mado` 77 ms (`0.4x`), `rumdl` 217 ms (`1.0x`), `pymarkdown` 240 ms (`1.1x`), `remark-lint` 671 ms (`3.1x`), `markdownlint-cli2` 2.2 s (`10.2x`), `markdownlint-cli` 2.7 s (`12.5x`), `mdformat` 4.0 s (`18.5x`), and `Prettier` 4.8 s (`22.3x`) ([`docs/benchmarks.md`](https://github.com/rvben/rumdl/blob/main/docs/benchmarks.md)) `[Fact · H]`.
- **Silent dot-directory blind spot in `typos`:** Because `files.ignore-hidden` defaults to `true` (`docs/reference.md` L22–23, L74–77), running `typos` without `ignore-hidden = false` silently skips `.github/`, `.config/`, `.mise/`, `.agents/`, and `.devcontainer/`—the exact directories holding workflow names, community policies, task scripts, and skill prose `[Fact · H]`.
- **Third-party bot-protection false positives in external link checking:** As documented in [`rvben/rumdl/.lychee.toml`](https://github.com/rvben/rumdl/blob/main/.lychee.toml), `npmjs.com`, Stack Overflow, GitHub `/stargazers`, and the VS Code Marketplace reject automated link checkers with `403`, `404`, or `503` even when live in browsers—making online link checks unsuitable as synchronous PR gates `[Fact · H]`.

### What Changed in the Last 12 Months (`Nov 2025 – Nov 2026`)

1. **TOML `1.1.0` ratified (`2025-12-24`) & `tombi` `v1.11.3` emerged as the active Rust TOML toolkit:** While `taplo` shipped no release after `0.10.0` (`2025-05-23`), `tombi` shipped active releases through `v1.11.3` (`2026-11-16`) with TOML `1.1.0` support and SchemaStore integration.
2. **`rumdl` matured into a full multi-flavor formatter + linter (`v0.3.6`, `2026-11-24`):** Expanded to 90 rules, 12+ built-in flavors (including `gfm` and `mkdocs`), stable opt-in `code-block-tools` (`v0.3.0+`), and HTML-comment `MD057` checking (`v0.3.6`).
3. **`ShellCheck` `v0.11.0` (`2026-01-05`) & `shfmt` `v3.13.1`–`v3.14.1` (`Apr`–`Sep 2026`):** `ShellCheck` added `SC2327`–`SC2335` and Bash 5.3 support; `shfmt` added `[[zsh]]` EditorConfig matching (`v3.13.1`), `--detect` (`v3.14.0`), and nested heredoc fixes (`v3.14.1`).
4. **`yamlfmt` `v0.21.0` (`2026-01-05`) & `yamllint` `v1.38.0` (`2026-01-13`):** `yamllint` moved to `pathspec >= 1.0.0` gitignore-compliant `ignore`/`yaml-files` matching and Python 3.14 support.
5. **`Vale` `v3.27.0`–`v3.28.1` (`Nov 2026`):** Added `vale fix --apply`, Markdoc syntax support (`v3.28.0`), and native NLP models for French, German, and Spanish (`v3.27.0`).
6. **Multi-format Rust formatters expanded (`oxfmt` `v0.80.0`, `dprint` `0.65.0`, `Biome` `v2.6.9`) & `mdformat` reached `1.0.0` (`2025-10-16`).**

### Corrections to PRD Task Row (`T27`)

Review against primary sources found two inaccuracies in `plans/docs-deep-dives-prd.md` (line 187):

1. **"Single-binary Rust/Go tools" overstates the stack:** `yamllint` is a Python package (`"pypi:yamllint" = "1.38.0"`, installed via `uv`/venv sidecar), and `shellcheck` (`0.11.0`) is a single native binary compiled from Haskell, not Rust or Go.
2. **Missing/relocated key source files in the PRD's "Key Sources & Blocks" list:** The core quality stack depends directly on `template/.editorconfig.jinja`, `template/.config/mise/tasks/core/_lib.sh.jinja`, `blocks/core/tools.toml.jinja`, `blocks/docs/tools.toml.jinja`, `blocks/docs/mise.toml.jinja`, `blocks/core/ci/quality.yml.jinja`, `blocks/docs/ci/functional.yml.jinja`, and `template/.github/workflows/weekly.yml.jinja`.

### Derivations (`D1`–`D9`) & Design Rules (`R1`–`R9`)

| Rule | Derived From | Design Rule | Evidence |
| :--- | :--- | :--- | :--- |
| **R1** | `D1` (`GHSA-65rg-554r-9j5x` + `yamlfmt` `v0.19.0`) | Invoke all quality tools via `mise`-locked binaries and `language: system` hooks, never composite wrapper actions. | `Fact · H` |
| **R2** | `D2` (`rumdl` 217 ms vs `Prettier` 4.8 s + GFM `MD033`) | Use `rumdl` with `flavor = "gfm"` and `MD033` active; pin any `mdformat` fallback swap. | `Fact · H` |
| **R3** | `D3` (`yamlfmt` + `yamllint` `default.yaml`) | Align `yamlfmt` and `yamllint` and explicitly enable `octal-values`. | `Fact · H` |
| **R4** | `D4` (`shfmt.1.scd` + `.config/mise/tasks/`) | Use `language_dialect` and `case_indent` in `.editorconfig` and keep all Python PEP 723 tasks at 4 spaces. | `Fact · H` |
| **R5** | `D5` (`rumdl` `.lychee.toml` + `weekly.yml`) | Run `lychee --offline` on PRs; isolate `docs:links-external`'s cache in `.cache/lychee-site.cache`; point `docs/DEVELOPING.md` at `core:test-int`. | `Fact · H` |
| **R6** | `D6` (`vale` `flag.go` + `SECURITY.md` + `include_root`) | Run offline `Vale` across `docs/` plus all `include_root` community docs without `--no-exit`. | `Fact · H` |
| **R7** | `D7` (`taplo` `args.rs` + `tombi` `v1.11.3`) | Fix misleading schema claims on `taplo`; defer `tombi` migration unless TOML `1.1.0` + `_migrations` are desired now. | `Fact · H` |
| **R8** | `D8` (`blocks/node/` `oxfmt` + `core` scope) | Keep `core` JSON-free when `blocks/node/` is off; rely on `gen --check` and `agents:verify`. | `Recommendation · H` |
| **R9** | `D9` (`typos` `reference.md` + `astral-sh/uv`) | Set `ignore-hidden = false` (excluding `.git/**`) so `.github/` and `.config/` are spell-checked. | `Fact · H` |

### Verified Primary Sources & General References

| Source / Spec | Type | Version / Date | Accessed | URL | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`rvben/rumdl` Releases** | Release Feed | `v0.3.6` (`2026-11-24`) | `2026-11-24` | <https://github.com/rvben/rumdl/releases/tag/v0.3.6> | Latest `rumdl` version, `MD057` HTML comments, and active cadence. |
| **`rumdl` Benchmarks** | Benchmark | Feb 2026 (rev. Aug 2026) | `2026-11-24` | <https://github.com/rvben/rumdl/blob/main/docs/benchmarks.md> | 478-file Rust Book cold-start timings (`rumdl` 217 ms vs `markdownlint-cli2` 2.2 s / `mdformat` 4.0 s / `Prettier` 4.8 s). |
| **`rumdl` GFM Flavor & Schema** | Official Docs / Schema | `main` (`v0.3.6`) | `2026-11-24` | <https://github.com/rvben/rumdl/blob/main/docs/flavors/gfm.md> | `flavor = "gfm"` `MD033` security-sensitive tag checking and extended autolinks; [`rumdl.schema.json`](https://github.com/rvben/rumdl/blob/main/rumdl.schema.json) `RuleConfig`. |
| **`rumdl` Stability & `mdformat` Comparison** | Official Docs | `main` (`v0.3.6`) | `2026-11-24` | <https://github.com/rvben/rumdl/blob/main/docs/stability.md> | `force_exclude` deprecation (`v0.0.156`), 90 rules, `code-block-tools` stability, [`mdformat-comparison.md`](https://github.com/rvben/rumdl/blob/main/docs/mdformat-comparison.md). |
| **`executablebooks/mdformat`** | Release / Docs | `1.0.0` (`2025-10-16`) | `2026-11-24` | <https://github.com/executablebooks/mdformat/releases/tag/1.0.0> | Latest `mdformat` release and formatting-only CommonMark scope ([`README.md`](https://github.com/executablebooks/mdformat/blob/master/README.md)). |
| **`google/yamlfmt` Releases & Config** | Release / Docs | `v0.21.0` (`2026-01-05`) | `2026-11-24` | <https://github.com/google/yamlfmt/blob/main/docs/config-file.md> | `yamlfmt` config discovery/`-conf` and [`v0.19.0`](https://github.com/google/yamlfmt/releases/tag/v0.19.0) pre-commit hook revert. |
| **`adrienverge/yamllint` Changelog & Defaults** | Release / Config | `v1.38.0` (`2026-01-13`) | `2026-11-24` | <https://github.com/adrienverge/yamllint/blob/master/CHANGELOG.rst> | `v1.38.0` gitignore `ignore`, Python 3.14; [`default.yaml`](https://github.com/adrienverge/yamllint/blob/master/yamllint/conf/default.yaml) disabled rules (`octal-values`). |
| **TOML `1.1.0` Specification** | Spec Release | `1.1.0` (`2025-12-24`) | `2026-11-24` | <https://github.com/toml-lang/toml/releases/tag/1.1.0> | TOML `1.1.0` release date and spec boundary vs TOML `1.0.0`. |
| **`tamasfe/taplo` Source & Commits** | Release / Source | `0.10.0` (`2025-05-23`) | `2026-11-24` | <https://github.com/tamasfe/taplo/blob/master/crates/taplo-cli/src/args.rs> | `default_schema_catalogs` defaults to `false`; [`commit 08f343be`](https://github.com/tamasfe/taplo/commit/08f343be02ce1b20296470396a42f0fa47820449) unreleased `www.schemastore.org` fix. |
| **`tombi-toml/tombi` Releases & Docs** | Release / Docs | `v1.11.3` (`2026-11-16`) | `2026-11-24` | <https://github.com/tombi-toml/tombi/releases/tag/v1.11.3> | Active TOML `1.1.0` toolkit, SchemaStore support, and per-file `toml-version` overrides. |
| **`mvdan/sh` (`shfmt`) Manual & Releases** | Spec / Man Page | `v3.14.1` (`2026-09-06`) | `2026-11-24` | <https://github.com/mvdan/sh/blob/master/cmd/shfmt/shfmt.1.scd> | `language_dialect`/`case_indent` vs older `shell_variant`/`switch_case_indent`; `[[zsh]]`; `--detect`. |
| **`koalaman/shellcheck` Releases** | Release Notes | `v0.11.0` (`2026-01-05`) | `2026-11-24` | <https://github.com/koalaman/shellcheck/releases/tag/v0.11.0> | `SC2327`–`SC2335`, `SC2002` disabled by default, Bash 5.3 support. |
| **`vscode-shellcheck` Changelog** | Changelog | `v0.13.4` (`2021-03-14`) | `2026-11-24` | <https://github.com/vscode-shellcheck/vscode-shellcheck/blob/master/CHANGELOG.md> | `shellcheck.executablePath` restricted to machine scope (`3d68e17`). |
| **EditorConfig Specification** | Spec Release | `v0.17.2` (`2024-09-23`) | `2026-11-24` | <https://github.com/editorconfig/specification/releases/tag/v0.17.2> | Canonical `.editorconfig` semantics (`v0.17.0` UTF-8 requirement). |
| **`crate-ci/typos` Reference & Releases** | Official Docs | `v1.52.2` (`2026-11-11`) | `2026-11-24` | <https://github.com/crate-ci/typos/blob/master/docs/reference.md> | `files.ignore-hidden = true` default (L22–23, L74–77) and regex ignores. |
| **`lycheeverse/lychee` Config & Source** | Official Source | `v0.24.2` (`2026-10-12`) | `2026-11-24` | <https://github.com/lycheeverse/lychee/blob/master/lychee-bin/src/config/mod.rs> | `include_fragments = "anchor-only"`, `index_files`, and [`lychee.example.toml`](https://github.com/lycheeverse/lychee/blob/master/lychee.example.toml). |
| **`lychee-action` Advisory `GHSA-65rg-554r-9j5x`** | Security Advisory | `CVE-2024-48908` (`<2.0.2`) | `2026-11-24` | <https://github.com/lycheeverse/lychee-action/security/advisories/GHSA-65rg-554r-9j5x> | Composite-action code injection via `lycheeVersion` input (CWE-94). |
| **`vale-cli/vale` Source, Docs & Security** | Official Source | `v3.28.1` (`2026-11-19`) | `2026-11-24` | <https://github.com/vale-cli/vale/blob/v3/cmd/vale/flag.go> | `--no-exit` behavior (L36), [`SECURITY.md`](https://github.com/vale-cli/vale/blob/v3/SECURITY.md) (`vale sync` scope), `https://docs.vale.sh` in [`README.md`](https://github.com/vale-cli/vale/blob/v3/README.md). |
| **OSS Benchmarks (8 Live Repos)** | Repo Files | `main` / `master` | `2026-11-24` | <https://github.com/astral-sh/uv/blob/main/_typos.toml> | `uv`, [`ruff`](https://github.com/astral-sh/ruff/blob/main/.pre-commit-config.yaml), [`mise`](https://github.com/jdx/mise/blob/main/hk.pkl), [`pixi`](https://github.com/prefix-dev/pixi/blob/main/tombi.toml), [`biome`](https://github.com/biomejs/biome/blob/main/tombi.toml), [`rumdl`](https://github.com/rvben/rumdl/blob/main/.lychee.toml), [`cargo`](https://github.com/rust-lang/cargo/blob/master/typos.toml), [`grafana`](https://github.com/grafana/grafana/blob/main/.vale.ini), [`cockroachdb/docs`](https://github.com/cockroachdb/docs/blob/main/.vale.ini). |
| **Alternative Tools Release Feeds** | Release Feeds | `Nov 2026` | `2026-11-24` | <https://github.com/dprint/dprint/releases/tag/0.65.0> | `dprint 0.65.0`, [`markdownlint-cli2 v0.24.2`](https://github.com/DavidAnson/markdownlint-cli2/releases/tag/v0.24.2), [`Prettier 3.10.1`](https://github.com/prettier/prettier/releases/tag/3.10.1), [`Biome v2.6.9`](https://github.com/biomejs/biome/releases/tag/@biomejs/biome@2.6.9), [`oxfmt v0.80.0`](https://github.com/oxc-project/oxc/releases/tag/oxfmt_v0.80.0), [`codespell v2.4.3`](https://github.com/codespell-project/codespell/releases/tag/v2.4.3), [`cspell v10.5.2`](https://github.com/streetsidesoftware/cspell/releases/tag/v10.5.2), [`Harper v3.3.0`](https://github.com/Automattic/harper/releases/tag/v3.3.0), [`textlint v16.1.3`](https://github.com/textlint/textlint/releases/tag/v16.1.3), [`mlc v2.0.0`](https://github.com/becheran/mlc/releases/tag/v2.0.0), [`markdown-link-check v3.15.0`](https://github.com/tcort/markdown-link-check/releases/tag/v3.15.0). |

### Unverified Leads *(Tagged `Open`, Not Used in Recommendations)*

- **`ryl` and `yamllint-rs` (Rust YAML linters/formatters):** Surfaced in web search summaries; their primary GitHub repositories and release versions were not fetched in this session `[Open]`.
- **`CVE-2021-28794` (CVSS 9.8) for `vscode-shellcheck`:** Mentioned in search summaries alongside `v0.13.4`; the NVD detail page returned HTTP `403` through the sandbox network boundary, so only the verified `v0.13.4` `CHANGELOG.md` entry (`3d68e17`) is used above `[Open]`.
- **External non-GitHub documentation sites (`rumdl.dev`, `lychee.cli.rs`, `vale.sh/docs/vale-ini`, `docs.vale.sh`, `taplo.tamasfe.dev`, `tombi-toml.github.io`):** Blocked by `curl` HTTP `403` from the local sandbox environment; all technical claims were verified directly from the projects' official GitHub repositories instead `[Open]`.

---

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts (Re-Verified Live `2026-11-27`)

- **Tool pins & block metadata:** `blocks/core/block.toml`, `blocks/core/tools.toml.jinja`, `blocks/core/mise.toml.jinja`, `blocks/core/gitignore.jinja`, `blocks/core/ci/quality.yml.jinja`, `blocks/docs/block.toml`, `blocks/docs/tools.toml.jinja`, `blocks/docs/mise.toml.jinja`, `blocks/docs/ci/functional.yml.jinja`, `blocks/docs/ci/build.yml.jinja`.
- **Template tasks, configs, hooks & workflows:** `template/.config/mise/config.toml.jinja`, `template/.env.example.jinja`, `template/.editorconfig.jinja`, `template/.gitattributes.jinja`, `template/.config/.pre-commit-config.yaml.jinja`, `template/docs/DEVELOPING.md.jinja`, `template/REUSE.toml.jinja`, `template/.config/mise/tasks/core/{_lib.sh,format,lint,test-int}.jinja`, `template/.config/{rumdl.toml,yamlfmt.yaml,yamllint.yaml,taplo.toml,typos.toml,lychee.toml}.jinja`, `template/.config/{% if 'docs' in enabled_blocks %}vale.ini{% endif %}.jinja`, `template/.config/{% if 'docs' in enabled_blocks %}vale{% endif %}/styles/config/vocabularies/Project/accept.txt.jinja`, `template/.agents/hooks/format-edited.py.jinja`, `template/.github/workflows/{ci,weekly}.yml.jinja`.
- **Self-hosted root copies, generator & tests:** `.config/{rumdl.toml,yamlfmt.yaml,yamllint.yaml,taplo.toml,typos.toml,lychee.toml,vale.ini,.pre-commit-config.yaml}`, `.config/vale/styles/config/vocabularies/Project/accept.txt`, `.config/mise/config.toml`, `.config/mise/conf.d/{core,docs}.toml`, `.config/mise/tasks/core/*`, `.config/mise/mise.lock`, `docs/DEVELOPING.md`, `docs/project/*.md`, `.github/*.md`, `src/template_tools/selfhost.py`, `tests/renders/test_render_verbs.py`.

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup (`Observed · H` on `2026-11-27`) | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Markdown format & lint** | Fast native linter+formatter (`rumdl` `v0.3.6`) with `flavor = "gfm"` so benign HTML passes while `<script>`/`<iframe>`/`<form>` still trigger `MD033`; explicit swap pins if a fallback formatter is kept. | `rumdl = "0.3.6"` in `blocks/core/tools.toml.jinja:8`; `template/.config/rumdl.toml.jinja:27-28` sets `[MD033] enabled = false`; `template/.config/mise/tasks/core/format.jinja:33-34` runs unpinned `uvx --with mdformat-gfm --with mdformat-frontmatter mdformat` on `CORE_MARKDOWN=mdformat`; `core/lint.jinja:25` does not swap. | Minor (`G7`, `G9`) | Using `flavor = "gfm"` restores `MD033` XSS tag protection without blocking README badges/hero HTML; keeping `mdformat` swap with pinned versions gives a safe fallback while `rumdl` is `0.3.x`. |
| **YAML format & lint** | Coordinated AST formatter + strict structural linter (`yamlfmt` + `yamllint`), forbidding implicit YAML 1.1 octals (`0755`) and aligning comment/indentation rules. | `yamlfmt = "0.21.0"` + `"pypi:yamllint" = "1.38.0"` (`blocks/core/tools.toml.jinja:9-10`); `yamlfmt.yaml.jinja:20-30` aligns `indent: 2`, `pad_line_comments: 1` with `yamllint.yaml.jinja:28-35`; `octal-values` left disabled by `default.yaml`; `.config/yaml{fmt,lint}.yaml` lack `SELF_HOSTED` exclusions. | Minor (`G8`) | Enabling `octal-values` stops silent YAML 1.1 octal misinterpretation (`0755` -> decimal `493`) with minimal risk; generator excludes keep standalone tool runs consistent with `core_files`. |
| **TOML format & lint** | Actively maintained TOML `1.1.0`-ready toolkit (`tombi` `v1.11.3`) or accurate documentation of syntax-only checks when using `taplo` `0.10.0`. | `taplo = "0.10.0"` (`blocks/core/tools.toml.jinja:11`), `taplo.toml.jinja:6`, `core/lint.jinja:9,31` run `taplo lint --config .config/taplo.toml` (syntax-only, `default_schema_catalogs` off) while comments say "schema linter" / `taplo (schemas)`. | Major / Decision (`G6`) | Migrating to `tombi` restores active upstream maintenance, TOML `1.1.0`, and real schema checks, at the cost of TOML reformatting churn and VS Code extension change; fixing comments first is zero-churn. |
| **Shell format & lint + `.editorconfig`** | `shfmt` (`v3.14.1`) + `ShellCheck` (`v0.11.0`) configured via modern `.editorconfig` keys (`language_dialect`, `case_indent`), keeping Python PEP 723 extensionless tasks at 4 spaces. | `template/.editorconfig.jinja:26-36` sets `shell_variant = bash`, `switch_case_indent = true`, and forces `indent_style = tab` on `.config/mise/tasks/**`, overriding only 6 files (missing 7 PEP 723 tasks: `agents/verify`, `core/readme`, `core/coverage-baseline`, `example`, `examples/gen`, `test-examples`, `docs/gen`, plus 4 `_*.py` helpers). | Minor (`G1`) | Modern keys remove legacy spellings and fixing the `.config/mise/tasks/**` glob stops `shfmt`/editors from fighting Python 4-space indentation in 7 PEP 723 tasks and 4 `_*.py` helpers. |
| **Spell checking (`typos`)** | Opt dot-directories back in (`ignore-hidden = false`) so `.github/`, `.config/`, `.mise/`, and `.agents/` are checked alongside `src/` and `docs/`. | `template/.config/typos.toml.jinja:10-22` omits `ignore-hidden = false`, even though L16/L20/L31 mention `.config/mise/locks/**`, `.lycheecache`, and `alls` (used in `.github/workflows/`); L27 ignores hex + `GHSA-...`. After recent relocations, `.github/*.md` (6 community docs) and `.config/mise/tasks/` are also skipped. | Major (`G2`) | `ignore-hidden = false` closes a complete blind spot across CI workflows, community policies in `.github/`, tasks, configs, and agent skills; requires fixing any pre-existing typos surfaced in those dirs. |
| **Link checking (`lychee`)** | Offline local + anchor checks on every PR (`--offline`), cached weekly external checks in isolated cache path, accurate contributor docs. | `core/lint.jinja:75` runs `lychee --offline`; `core/test-int.jinja:26` reads `LINKS_OFFLINE`; `docs/mise.toml.jinja:42-56` checks `site/**/*.html` (`include_fragments = "anchor-only"`); **bug:** `weekly.yml.jinja:70-87` writes `.lycheecache` in `core:test-int` before restoring `ci.main_cache` for `docs:links-external`; `docs/DEVELOPING.md(.jinja)` (`L85,210` / `L159,306`) falsely claims `LINKS_OFFLINE` controls `mise run lint`. | Moderate (`G3`, `G4`) | Giving `docs:links-external` `.cache/lychee-site.cache` aligns with `blocks/docs/block.toml:17` and stops `weekly.yml` cache cross-contamination; fixing `docs/DEVELOPING.md` removes false troubleshooting steps. |
| **Prose linting (`vale`)** | Offline `Vale` (`v3.28.1`) with committed vocabulary covering all hand-authored docs (including `include_root` community docs), using `warning` vs `error` severities cleanly instead of `--no-exit`. | `blocks/docs/mise.toml.jinja:60` runs `vale --config .config/vale.ini --no-exit docs/ README.md`. Now covers `docs/DEVELOPING.md` (inside `docs/`), but skips 8 `include_root` community docs (`.github/{ACCESSIBILITY,AI_POLICY,CODE_OF_CONDUCT,CONTRIBUTING,SECURITY,SUPPORT}.md`, `GOVERNANCE.md`, `MAINTAINERS.md`), suppresses exit codes with `--no-exit`, and `vale.ini.jinja:7` links `https://vale.sh/docs/vale-ini`. | Moderate (`G5`) | Removing `--no-exit` and checking hand-authored `.github/*.md` + root community docs enforces `0 errors` consistently across all prose on the site without making warnings fail CI. |
| **JSON / JSONC checking** | Validate JSON syntax and formatting uniformly when a JS/JSON formatter is present, or document intentional exclusion in minimal cores. | `node` block (`oxfmt`/`oxlint`) covers JSON when enabled; `core` has no JSON formatter/linter for `.vscode/*.json`, `.devcontainer/devcontainer.json`, `codemeta.json`, `.mcp.json`. | Keep / Optional (`G10`) | Avoids adding another tool binary to `minimal`; generated JSONs are already covered by `gen --check` and `agents:verify`. |
| **File discovery & hooks** | Single `git ls-files` candidate pipeline honoring `CHANGED_ONLY`, explicit file args, `skip-checks`, and `language: system` hooks calling the same verbs. | `template/.config/mise/tasks/core/_lib.sh.jinja` handles `usage_files`, `CHANGED_ONLY`, `skip-checks`, shebang shell detection, and Bash 3.2 portability; `.config/.pre-commit-config.yaml.jinja` wraps `mise run format`, `check:fast`, and `gitleaks`. | None | Already aligns with modern best practices and `selfhost.py` overrides. |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

In the ideal target state, `markurtz/template` exposes a single `mise` task contract backed by centralized `.config/` files and locked native binaries that behave identically across local shells, git hooks, CI workflows, and agent sandboxes—with zero blind spots across hidden dot-directories, `include_root` community docs, YAML octals, Python PEP 723 tasks, or weekly external link caches.

- **One pinned task contract for every caller (`S1`):** Run locked CLIs through `mise` verbs (`core:format`, `core:lint`, `core:test-int`, `docs:links`, `docs:links-external`, `docs:prose`) rather than composite GitHub Actions or remote hook repos ([`lychee-action` GHSA-65rg-554r-9j5x](https://github.com/lycheeverse/lychee-action/security/advisories/GHSA-65rg-554r-9j5x), [`yamlfmt` v0.19.0](https://github.com/google/yamlfmt/releases/tag/v0.19.0)) `[Fact · H]`.
- **Aligned formatter/linter pairs with safe defaults (`D2.2`, `D2.3`, `D4.1`):** Enable `flavor = "gfm"` in `rumdl` so benign README/hero HTML passes while `<script>`, `<iframe>`, and `<form>` still trigger `MD033` ([`rumdl` GFM Flavor](https://github.com/rvben/rumdl/blob/main/docs/flavors/gfm.md)); forbid implicit YAML 1.1 octals via `yamllint` `octal-values` ([`yamllint` `default.yaml`](https://github.com/adrienverge/yamllint/blob/master/yamllint/conf/default.yaml)); pin any pre-1.0 fallback swap (`CORE_MARKDOWN=mdformat`) `[Fact · H]`.
- **Spec-current EditorConfig with clean shell vs. Python separation (`D3.1`):** Use `language_dialect` and `case_indent` instead of older `shfmt` keys ([`shfmt.1.scd`](https://github.com/mvdan/sh/blob/master/cmd/shfmt/shfmt.1.scd)) and keep all 13 Python PEP 723 tasks and 4 `_*.py` helpers under `.config/mise/tasks/` at 4 spaces rather than tabs `[Fact · H]`.
- **Zero hidden-directory spell-check blind spots (`D2.1`):** Set `ignore-hidden = false` (excluding `.git/**`) in `typos.toml` so `.github/`, `.config/`, `.agents/`, and `.devcontainer/` are checked alongside `src/` and `docs/` ([`typos` Reference](https://github.com/crate-ci/typos/blob/master/docs/reference.md), [`astral-sh/uv`](https://github.com/astral-sh/uv/blob/main/_typos.toml)) `[Fact · H]`.
- **Offline PR link checks paired with isolated weekly external caches (`D3.3`, `D4.2`):** Keep PR checks offline (`core:lint`, `docs:links`) to eliminate bot-wall flakes ([`rvben/rumdl/.lychee.toml`](https://github.com/rvben/rumdl/blob/main/.lychee.toml)), isolate `docs:links-external`'s 7-day cache at `.cache/lychee-site.cache` from `core:test-int`'s root `.lycheecache`, and document `core:test-int` / `LINKS_OFFLINE` accurately in `docs/DEVELOPING.md` `[Fact · H]`.
- **Complete, severity-graduated offline prose linting (`D3.2`):** Run `Vale` offline with committed `Project` vocabulary across `docs/`, `README.md`, and all 8 `include_root` community docs (`.github/*.md`, `GOVERNANCE.md`, `MAINTAINERS.md`), relying on Vale's built-in `warning` (exit `0`) vs. `error` (exit `1`) severities rather than `--no-exit` ([`vale` `flag.go`](https://github.com/vale-cli/vale/blob/v3/cmd/vale/flag.go), [`vale` `SECURITY.md`](https://github.com/vale-cli/vale/blob/v3/SECURITY.md)) `[Fact · H]`.
- **Accurate TOML scope and explicit `taplo` vs. `tombi` decision (`D1.1`):** Describe `taplo` `0.10.0` honestly as TOML `1.0.0` syntax-only while `default_schema_catalogs` is `false` ([`taplo` `args.rs`](https://github.com/tamasfe/taplo/blob/master/crates/taplo-cli/src/args.rs)), or migrate deliberately to `tombi` `v1.11.3` for [TOML `1.1.0`](https://github.com/toml-lang/toml/releases/tag/1.1.0) and SchemaStore validation ([`biomejs/biome`](https://github.com/biomejs/biome/blob/main/tombi.toml), [`prefix-dev/pixi`](https://github.com/prefix-dev/pixi/blob/main/tombi.toml)) `[Fact · H]`.

#### 2. Directory & File Structure: Current vs. Ideal

Conditional variants follow block composition: `blocks/docs/` and `vale*` exist only when `docs` is enabled (`general`, `python`, `polyglot`; excluded from `minimal`), while `blocks/node/` (`oxfmt`/`oxlint` covering JSON/JSONC) exists only when `node` is enabled (`polyglot`, `web`, `wasm`, `contract`).

```text
Current Repo Setup (Live 2026-11-27)
├── blocks/
│   ├── core/
│   │   ├── block.toml                         [keep]
│   │   ├── tools.toml.jinja                   [question - D1.1: taplo 0.10.0 vs tombi]
│   │   ├── mise.toml.jinja                    [keep]
│   │   ├── gitignore.jinja                    [keep: ignores .lycheecache, .rumdl_cache/, .cache/]
│   │   └── ci/quality.yml.jinja               [keep]
│   ├── docs/                                  (when 'docs' in enabled_blocks)
│   │   ├── block.toml                         [keep: documents .cache/ link cache]
│   │   ├── tools.toml.jinja                   [keep: vale 3.28.1]
│   │   ├── mise.toml.jinja                    [change - G3/D3.3, G5/D3.2: shared .lycheecache, vale --no-exit]
│   │   └── ci/functional.yml.jinja            [change - G5/D3.2: comment assumes --no-exit]
│   └── node/                                  (when 'node' in enabled_blocks: oxfmt/oxlint cover JSON)
├── template/
│   ├── .editorconfig.jinja                    [change - G1/D3.1: shell_variant/switch_case_indent + Python tabs]
│   ├── .gitattributes.jinja                   [keep: skip-checks]
│   ├── .env.example.jinja                     [change - G9/D4.1: CORE_MARKDOWN scope unclear]
│   ├── docs/DEVELOPING.md.jinja               [change - G4/D4.2: LINKS_OFFLINE points to mise run lint]
│   ├── .config/
│   │   ├── .pre-commit-config.yaml.jinja      [keep: system hooks -> mise verbs]
│   │   ├── rumdl.toml.jinja                   [change - G7/D2.2: MD033 disabled globally, no flavor = "gfm"]
│   │   ├── yamlfmt.yaml.jinja                 [keep]
│   │   ├── yamllint.yaml.jinja                [change - G8/D2.3: octal-values left disabled]
│   │   ├── taplo.toml.jinja                   [change - G6/D1.1: claims schema linting]
│   │   ├── typos.toml.jinja                   [change - G2/D2.1: ignore-hidden omitted (skips dot-dirs)]
│   │   ├── lychee.toml.jinja                  [keep]
│   │   ├── {% if 'docs' in enabled_blocks %}vale.ini{% endif %}.jinja      [change - G5/D3.2: old vale.sh URL]
│   │   ├── {% if 'docs' in enabled_blocks %}vale{% endif %}/.../accept.txt.jinja [keep: Seed-once]
│   │   └── mise/
│   │       ├── config.toml.jinja              [keep]
│   │       └── tasks/core/
│   │           ├── _lib.sh.jinja              [keep]
│   │           ├── format.jinja               [change - G9/D4.1: unpinned uvx mdformat]
│   │           ├── lint.jinja                 [change - G6/D1.1, G10/D1.2: "taplo (schemas)" comment]
│   │           └── test-int.jinja             [keep]
│   ├── .agents/hooks/format-edited.py.jinja   [keep]
│   └── .github/workflows/weekly.yml.jinja     [change - G3/D3.3: core:test-int collides on .lycheecache]
└── root & generator-only
    ├── docs/DEVELOPING.md                     [change - G4/D4.2: Project-owned copy]
    ├── .lycheecache                           [change - G3/D3.3: shared by core:test-int and docs:links-external]
    ├── src/template_tools/selfhost.py         [change - G8/D2.3, D1.1: YAML/TOML SELF_HOSTED overlays]
    ├── tests/renders/test_render_verbs.py     [keep]
    └── tests/snapshots/{minimal,general,python,polyglot}/ [change - G1..G9: refreshed snapshots]
```

```text
Ideal Target Setup
├── blocks/
│   ├── core/
│   │   ├── block.toml                         [keep]
│   │   ├── tools.toml.jinja                   [question - D1.1: taplo 0.10.0 or tombi v1.11.3]
│   │   ├── mise.toml.jinja                    [keep]
│   │   ├── gitignore.jinja                    [keep]
│   │   └── ci/quality.yml.jinja               [keep]
│   ├── docs/                                  (when 'docs' in enabled_blocks)
│   │   ├── block.toml                         [keep]
│   │   ├── tools.toml.jinja                   [keep]
│   │   ├── mise.toml.jinja                    [change - G3/D3.3, G5/D3.2: --cache-file .cache/lychee-site.cache; full vale]
│   │   └── ci/functional.yml.jinja            [change - G5/D3.2: updated Vale enforcement comment]
│   └── node/                                  (when 'node' in enabled_blocks: oxfmt/oxlint cover JSON; D1.2 keeps core JSON-free)
├── template/
│   ├── .editorconfig.jinja                    [change - G1/D3.1: language_dialect/case_indent + 4-space Python tasks]
│   ├── .gitattributes.jinja                   [keep]
│   ├── .env.example.jinja                     [change - G9/D4.1: documents CORE_MARKDOWN as format-only swap]
│   ├── docs/DEVELOPING.md.jinja               [change - G4/D4.2: LINKS_OFFLINE points to core:test-int]
│   ├── .config/
│   │   ├── .pre-commit-config.yaml.jinja      [keep]
│   │   ├── rumdl.toml.jinja                   [change - G7/D2.2: flavor = "gfm", MD033 enabled]
│   │   ├── yamlfmt.yaml.jinja                 [keep]
│   │   ├── yamllint.yaml.jinja                [change - G8/D2.3: octal-values enabled]
│   │   ├── taplo.toml.jinja                   [change - G6/D1.1: syntax-only comment or tombi.toml]
│   │   ├── typos.toml.jinja                   [change - G2/D2.1: ignore-hidden = false + .git/** excluded]
│   │   ├── lychee.toml.jinja                  [keep]
│   │   ├── {% if 'docs' in enabled_blocks %}vale.ini{% endif %}.jinja      [change - G5/D3.2: docs.vale.sh URL]
│   │   ├── {% if 'docs' in enabled_blocks %}vale{% endif %}/.../accept.txt.jinja [change - G5/D3.2: synced for root/.github terms]
│   │   └── mise/
│   │       ├── config.toml.jinja              [keep]
│   │       └── tasks/core/
│   │           ├── _lib.sh.jinja              [keep]
│   │           ├── format.jinja               [change - G9/D4.1: pinned mdformat==1.0.0 + plugins]
│   │           ├── lint.jinja                 [change - G6/D1.1, G10/D1.2: accurate taplo/tombi comment]
│   │           └── test-int.jinja             [keep]
│   ├── .agents/hooks/format-edited.py.jinja   [keep]
│   └── .github/workflows/weekly.yml.jinja     [change - G3/D3.3: caches .cache/lychee-site.cache separately]
└── root & generator-only
    ├── docs/DEVELOPING.md                     [change - G4/D4.2]
    ├── .lycheecache                           [keep: dedicated to core:test-int]
    ├── .cache/lychee-site.cache               [add - G3/D3.3: isolated 7-day site cache for docs:links-external]
    ├── src/template_tools/selfhost.py         [change - G8/D2.3, D1.1: optional YAML/TOML overlays]
    ├── tests/renders/test_render_verbs.py     [keep: enforces core:lint, core:test-int, docs:test-int, docs:prose]
    └── tests/snapshots/{minimal,general,python,polyglot}/ [change - G1..G9: refreshed snapshots]
```

#### 3. Architecture & Execution Flows: Current vs. Ideal

##### Flow Pair A — Local, Hook, and PR Quality Execution (`format`, `lint`, `prose`)

Current (As-Is):

```mermaid
flowchart LR
    callers["Local, prek Hook, Agent Hook, and PR CI"] --> fmt["mise run core:format"]
    callers --> lint["mise run core:lint"]
    callers --> prose["mise run docs:prose"]
    fmt --> ec["editorconfig legacy keys and tab-indented Python tasks G1"]
    fmt --> mdswap["unpinned uvx mdformat swap G9"]
    lint --> rumdl0["rumdl MD033 disabled globally G7"]
    lint --> taplo0["taplo syntax-only labeled schema G6"]
    lint --> yaml0["yamllint allows YAML octals G8"]
    lint --> typos0["typos skips hidden dot-dirs G2"]
    prose --> vale0["vale --no-exit skips 8 include_root community docs G5"]
```

Ideal (Target):

```mermaid
flowchart LR
    callers["Local, prek Hook, Agent Hook, and PR CI"] --> fmt["mise run core:format"]
    callers --> lint["mise run core:lint"]
    callers --> prose["mise run docs:prose"]
    fmt --> ec["editorconfig modern keys and 4-space Python tasks D3.1"]
    fmt --> mdswap["pinned mdformat swap format-only D4.1"]
    lint --> rumdl1["rumdl flavor gfm with MD033 XSS check D2.2"]
    lint --> taplo1["accurate taplo syntax-only or tombi schema D1.1"]
    lint --> yaml1["yamllint forbids YAML octals D2.3"]
    lint --> typos1["typos checks dot-dirs with ignore-hidden false D2.1"]
    prose --> vale1["vale error gate across docs, README, and 8 community docs D3.2"]
```

##### Flow Pair B — Offline PR Links vs. Cached Weekly External Links (`lychee`)

Current (As-Is):

```mermaid
flowchart LR
    pr["PR CI"] --> prlint["core:lint runs lychee --offline on Markdown"]
    pr --> prdocs["docs:links runs lychee --offline on site HTML"]
    wk["Weekly CI"] --> wkcore["core:test-int writes root .lycheecache"]
    wkcore --> wkrestore["actions/cache restores .lycheecache G3"]
    wkrestore --> wksite["docs:links-external reuses shared .lycheecache G3"]
    docs["docs/DEVELOPING.md"] --> misdoc["points LINKS_OFFLINE to mise run lint G4"]
```

Ideal (Target):

```mermaid
flowchart LR
    pr["PR CI"] --> prlint["core:lint runs lychee --offline on Markdown"]
    pr --> prdocs["docs:links runs lychee --offline on site HTML"]
    wk["Weekly CI"] --> wkcore["core:test-int checks root Markdown uncached"]
    wk --> wkrestore["actions/cache restores .cache/lychee-site.cache D3.3"]
    wkrestore --> wksite["docs:links-external uses isolated site cache D3.3"]
    docs["docs/DEVELOPING.md"] --> fixdoc["points LINKS_OFFLINE to core:test-int D4.2"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -&gt; Ideal Action | Decision / Gap |
| :--- | :--- | :--- | :--- | :--- |
| `blocks/core/tools.toml.jinja` -&gt; `.config/mise/conf.d/core.toml` | `Block-fragment` -&gt; `Seed-once` (`_skip_if_exists`) | Pins core format/lint/link/spell binaries in `mise.lock`; `core:lint` runs `mise lock --check` | Keep `taplo` `0.10.0` short-term or swap to `tombi` `v1.11.3` | `D1.1` (`G6`, `Q1`) |
| `blocks/docs/tools.toml.jinja` -&gt; `.config/mise/conf.d/docs.toml` | `Block-fragment` -&gt; `Seed-once` (`_skip_if_exists`) | Pins `vale` `3.28.1` for `docs:prose` when `docs` enabled | Keep | `S6` |
| `template/.editorconfig.jinja` -&gt; `.editorconfig` | `Template-managed` (`mise run self`) | Flow A: `shfmt`, editor indentation, `.config/mise/tasks/` Python 4-space rules | Update `shfmt` keys (`language_dialect`, `case_indent`) + exclude all 13 Python tasks &amp; 4 helpers from tabs | `D3.1` (`G1`) |
| `template/.config/rumdl.toml.jinja` -&gt; `.config/rumdl.toml` | `Template-managed` (`mise run self`) | Flow A: `core:format`, `core:lint`, `core-quality` CI, `TestCoreVerbs` | Set `flavor = "gfm"`, remove `[MD033] enabled = false` | `D2.2` (`G7`) |
| `template/.config/yamlfmt.yaml.jinja` -&gt; `.config/yamlfmt.yaml` | `Template-managed` (`mise run self`) | Flow A: `core:format`, `core-quality` CI | Keep (`yamlfmt` config); optionally add `SELF_HOSTED` excludes in `selfhost.py` | `D2.3` (`G8`) |
| `template/.config/yamllint.yaml.jinja` -&gt; `.config/yamllint.yaml` | `Template-managed` (`mise run self`) | Flow A: `core:lint`, `core-quality` CI | Enable `octal-values` (`forbid-implicit-octal`, `forbid-explicit-octal`); optional `SELF_HOSTED` excludes | `D2.3` (`G8`) |
| `template/.config/taplo.toml.jinja` -&gt; `.config/taplo.toml` | `Template-managed` (`mise run self`) | Flow A: `core:format`, `core:lint`, `core-quality` CI | Fix misleading "schema" comment (or replace with `tombi.toml` if `D1.1:B` chosen) | `D1.1` (`G6`, `Q1`) |
| `template/.config/typos.toml.jinja` -&gt; `.config/typos.toml` | `Template-managed` (`mise run self`) | Flow A: `core:lint`, `core-quality` CI | Add `ignore-hidden = false` + `".git/**"` exclude; fix surfaced hidden-dir typos | `D2.1` (`G2`) |
| `template/.config/lychee.toml.jinja` -&gt; `.config/lychee.toml` | `Template-managed` (`mise run self`) | Flow B: `core:lint`, `core:test-int`, `docs:links`, `docs:links-external` | Keep | `S5` |
| `template/.config/{docs}vale.ini.jinja` -&gt; `.config/vale.ini` | `Template-managed` (`mise run self`, `docs` only) | Flow A: `docs:prose`, `docs-test-int` CI, `TestDocsVerbs.test_build_and_links` | Update docs URL comment to `https://docs.vale.sh` | `D3.2` (`G5`) |
| `template/.config/{docs}vale/.../accept.txt.jinja` -&gt; `.config/vale/.../accept.txt` | `Seed-once` (`_skip_if_exists`, `docs` only) | Flow A: `docs:prose` `Vocab = Project` allowlist | Keep seed model; sync any new terms from `.github/*.md` &amp; root community docs | `D3.2` (`G5`) |
| `template/.config/mise/tasks/core/_lib.sh.jinja` | `Template-managed` (`mise run self`) | Flows A &amp; B: `git ls-files`, `CHANGED_ONLY`, `skip-checks`, shell discovery | Keep | `S4` |
| `template/.config/mise/tasks/core/format.jinja` | `Template-managed` (`mise run self`, protected) | Flow A: `format`, `check:fast`, `prek` hook, `format-edited.py` | Pin `mdformat==1.0.0` + plugins in `CORE_MARKDOWN=mdformat` branch | `D4.1` (`G9`, `Q4`) |
| `template/.config/mise/tasks/core/lint.jinja` | `Template-managed` (`mise run self`, protected) | Flows A &amp; B: `lint`, `check:fast`, `core-quality` CI, `C7` marker check, `TestCoreVerbs` | Fix `taplo (schemas)` comment; confirm core JSON exclusion | `D1.1`, `D1.2` |
| `template/.config/mise/tasks/core/test-int.jinja` | `Template-managed` (`mise run self`) | Flow B: `weekly.yml` `links` job, `LINKS_OFFLINE=1` local/test runs | Keep | `S5` |
| `blocks/docs/mise.toml.jinja` -&gt; `.config/mise/config.toml` | `Block-fragment` -&gt; `Template-managed` (`mise run self`, protected) | Flows A &amp; B: `docs:links`, `docs:links-external`, `docs:prose`, `docs-test-int`, `weekly.yml` | Add `--cache-file .cache/lychee-site.cache`; drop `--no-exit` and cover 8 `include_root` community docs | `D3.2`, `D3.3` |
| `blocks/docs/ci/functional.yml.jinja` -&gt; `.github/workflows/ci.yml` | `Block-fragment` -&gt; `Template-managed` (`mise run self`, protected) | Flows A &amp; B: PR/main `docs-test-int` CI job (`docs:links`, `docs:prose`) | Update comment on Vale error enforcement | `D3.2` (`G5`, `Q2`) |
| `template/.github/workflows/weekly.yml.jinja` -&gt; `.github/workflows/weekly.yml` | `Template-managed` (`mise run self`, protected) | Flows A &amp; B: weekly `swaps` (`mdformat`), `core:test-int`, `docs:links-external` | Cache `.cache/lychee-site.cache` instead of `.lycheecache` | `D3.3` (`G3`) |
| `template/.env.example.jinja` -&gt; `.env.example` | `Template-managed` (`mise run self`) | Flows A &amp; B: `CORE_MARKDOWN`, `LINKS_OFFLINE`, `CHANGED_ONLY` | Clarify `CORE_MARKDOWN` swaps formatting only | `D4.1` (`G9`) |
| `template/docs/DEVELOPING.md.jinja` &amp; `docs/DEVELOPING.md` | `Template-managed` / `Project-owned` | Flow B: contributor documentation for link checking | Point `LINKS_OFFLINE` instructions to `core:test-int` instead of `lint` | `D4.2` (`G4`) |
| `template/.config/.pre-commit-config.yaml.jinja` &amp; `.agents/hooks/format-edited.py.jinja` | `Template-managed` (`mise run self`, protected) | Flow A: commit-time `format` / `check:fast` + agent post-edit formatting | Keep | `S1` |
| `src/template_tools/selfhost.py`, `tests/renders/test_render_verbs.py`, `tests/snapshots/**` | `Generator-only` | Generator self-hosting overlays, render verb E2E checks, golden snapshots | Optional `SELF_HOSTED` YAML excludes (`D2.3`); refresh snapshots after Stage C | `G1`–`G9`, `D1.1` |

#### 5. Transfer &amp; Adoption Path for `markurtz/template`

- **Quick wins and low-risk alignments:** `D3.1` (`.editorconfig.jinja`), `D4.2` (`docs/DEVELOPING.md`), `D2.2` (`rumdl.toml.jinja` `flavor = "gfm"`), `D2.3` (`yamllint.yaml.jinja` `octal-values`), and `D1.1:A` (comment cleanup) modify only isolated config rules or prose comments with minimal blast radius.
- **Structural and template changes:** `D2.1` (`typos.toml.jinja` `ignore-hidden = false`, plus fixing any real typos uncovered across `.github/`, `.config/`, `.agents/`), `D3.3` (splitting `.cache/lychee-site.cache` in `blocks/docs/mise.toml.jinja` and `weekly.yml.jinja`), `D3.2` (dropping `--no-exit` and adding the 8 `include_root` community docs to `docs:prose`, syncing `accept.txt` if needed), and `D4.1` (pinning `mdformat` in `format.jinja`) alter task or CI behavior across `template/` and `blocks/`. Every approved change lands in `template/` or `blocks/` first, propagates via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`, and is verified with `mise run check`, `mise run self --check`, `mise run docs:links`, `mise run docs:prose`, and `mise run test-int`.
- **Backwards compatibility and migration impact:** Recommended picks (`D1.1:A`..`D4.2:A`) require **no `_migrations` entry** in `copier.yml` because `Template-managed` files update cleanly via `copier update`; downstream repos need only a short `CHANGELOG.md` note if `D3.2` surfaces prose errors in existing `Project-owned` community files or if their `Seed-once` `accept.txt` needs new words, plus a manual edit to `Project-owned` `docs/DEVELOPING.md` (`D4.2`). By contrast, migrating `taplo` to `tombi` (`D1.1:B`) **would** require a `_migrations` helper or explicit `CHANGELOG.md` migration step because `.config/mise/conf.d/core.toml` is `_skip_if_exists` (`Seed-once`), `.config/taplo.toml` changes to `.config/tombi.toml`, and downstream TOML files reformat.
- **Cross-topic dependencies and boundaries:**
  - **T05 (`docs/DEVELOPING.md`):** owns contributor documentation structure; coordinate `D4.2` edits there.
  - **T07 (`.config/mise/config.toml` &amp; `mise.lock`):** owns `mise` task wiring, `CHANGED_ONLY`, and `pypi:` backend policy.
  - **T15 (`weekly.yml`):** owns the weekly workflow topology (`swaps` and `links` jobs modified by `D3.3`).
  - **T28 (`git-hooks-editor-and-devcontainer`):** owns `.editorconfig`, `.config/.pre-commit-config.yaml`, `.gitattributes`, and `.vscode/` extensions (affected by `D3.1` and any `D1.1:B` `tombi` VS Code switch).
  - **T32 (`docs` block) &amp; T40 (`node` block):** `T32` owns `blocks/docs/` and `include_root` site macros (`D3.2`, `D3.3`), while `T40` owns `oxfmt`/`oxlint` JSON coverage when `node` is enabled (`D1.2`).
- **What we intentionally keep as-is (`S1`–`S6`, `D1.2:A`):** Dedicated native binaries over universal Node/Wasm formatters in `core` (avoiding Node.js in `minimal`/`python`); `yamllint` via `pypi:`/`uv.lock` sidecar; offline `Vale` with built-in style and committed `accept.txt` (zero `vale sync` network packages); Bash 3.2-safe `_lib.sh` and `language: system` hooks; and keeping `core` free of a dedicated JSON linter/formatter when `node` is disabled.

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write the final `docs/concepts/` essay until the reconciliation decisions below are approved. Submit selections using the Decision IDs (`S1`–`S6`, `D1.1`–`D4.2`) or via `.renders/decision-27-quality-formatting-and-linting-stack.html`.

### Settled Defaults (`S1`–`S6`)

- **`S1`:** Unified `mise` verb contract (`core:format`, `core:lint`, `core:test-int`, `docs:links*`, `docs:prose`) over composite CI actions (`D1`, `R1`, `Fact · H`).
- **`S2`:** `rumdl` (`0.3.6`) as primary Markdown formatter and linter (`D2`, `R2`, `Fact · H`).
- **`S3`:** `yamlfmt` (`0.21.0`) + `pypi:yamllint` (`1.38.0`) aligned on 2-space indent and `pad_line_comments: 1` (`D3`, `R3`, `Fact · H`).
- **`S4`:** `shfmt` (`3.14.1`) + `ShellCheck` (`0.11.0`) with Bash 3.2-safe `_lib.sh` (`D4`, `R4`, `Observed · H`).
- **`S5`:** Offline `lychee` on PRs and scheduled external checks in `weekly.yml` (`D5`, `R5`, `Fact · H`).
- **`S6`:** Offline `Vale` (`3.28.1`) with built-in `Vale` style and committed `Project` vocabulary (`accept.txt`) (`D6`, `R6`, `Fact · H`).

### Disposition per Gap

| Gap | Decision ID | Summary, Target File(s) &amp; Flow | Stage A Source | Proposed Disposition | Cost of Change | Cost to Leave |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **G1** | **`D3.1`** | **Flow A:** `template/.editorconfig.jinja:26-36` uses older `shell_variant`/`switch_case_indent` and applies `indent_style = tab` to `.config/mise/tasks/**`, missing 7 PEP 723 Python tasks (`agents/verify`, `core/readme`, `core/coverage-baseline`, `example`, `examples/gen`, `test-examples`, `docs/gen`) and 4 `_*.py` helpers. | [`shfmt.1.scd`](https://github.com/mvdan/sh/blob/master/cmd/shfmt/shfmt.1.scd) L172–191 | **Adopt (`D3.1:A`)** | 1 `Template-managed` file + `mise run self` + 4 snapshots; no `_migrations`. | Editors and `shfmt` risk tab-indenting Python PEP 723 tasks and emit legacy EditorConfig keys. |
| **G2** | **`D2.1`** | **Flow A:** `template/.config/typos.toml.jinja` omits `ignore-hidden = false`, so `typos` silently skips `.github/` (incl. 6 moved community docs), `.config/` (incl. `.config/mise/tasks/`), `.agents/`, and `.devcontainer/`. | [`typos` Reference](https://github.com/crate-ci/typos/blob/master/docs/reference.md) L22–23, L74–77; `astral-sh/uv`, `prefix-dev/pixi` | **Adopt (`D2.1:A`)** | 1 `Template-managed` file + `mise run self` + 4 snapshots + fix any typos revealed in hidden dirs. | Typos in workflows, `.github/*.md` community policies, tasks, configs, and agent skills go undetected. |
| **G3** | **`D3.3`** | **Flow B:** `template/.github/workflows/weekly.yml.jinja:70-87` runs `core:test-int` (writing root `.lycheecache`) before restoring `ci.main_cache` into `.lycheecache` for `docs:links-external` (`blocks/docs/mise.toml.jinja:54`); contradicts `blocks/docs/block.toml:17` (`.cache/`). | [`lychee.example.toml`](https://github.com/lycheeverse/lychee/blob/master/lychee.example.toml) | **Adopt (`D3.3:A`)** *(Protected: `.config/mise/config.toml`, `.github/workflows/weekly.yml`)* | 2 files (`Block-fragment` + `Template-managed`) + `self` + snapshots. | Weekly workflow mixes root Markdown and built-site caches and leaves `.lycheecache` dirty before cache restore. |
| **G4** | **`D4.2`** | **Flow B:** `template/docs/DEVELOPING.md.jinja:85,210` (and `Project-owned` `docs/DEVELOPING.md:159,306`) state `LINKS_OFFLINE=1 mise run lint` / `LINKS_OFFLINE=0`, but `core:lint` hardcodes `--offline` and only `core:test-int` reads `LINKS_OFFLINE`. | Repo audit (`core/lint.jinja:75`, `core/test-int.jinja:25`) | **Adopt (`D4.2:A`)** | 2 files (`Template-managed` + `Project-owned`) + 4 snapshots. | Contributors following `docs/DEVELOPING.md` run the wrong task when debugging external links. |
| **G5** | **`D3.2`** | **Flow A:** `blocks/docs/mise.toml.jinja:60` runs `vale --no-exit docs/ README.md`, skipping 8 `include_root` community docs (`.github/{ACCESSIBILITY,AI_POLICY,CODE_OF_CONDUCT,CONTRIBUTING,SECURITY,SUPPORT}.md`, `GOVERNANCE.md`, `MAINTAINERS.md`) and suppressing exit-on-error; `vale.ini.jinja:7` cites legacy `vale.sh/docs/vale-ini`; `blocks/docs/ci/functional.yml.jinja:21` reflects `--no-exit`. | [`vale` `flag.go`](https://github.com/vale-cli/vale/blob/v3/cmd/vale/flag.go) L36; [`vale` `README.md`](https://github.com/vale-cli/vale/blob/v3/README.md) | **Adopt (`D3.2:A`)** *(Protected: `.config/mise/config.toml`, `.github/workflows/ci.yml`)* | 3 files (`Block-fragment` + `Template-managed`) + `self` + snapshots + `Seed-once` `accept.txt` updates if needed. | Root/`.github/` community pages published on the site bypass prose lint; Vale errors pass CI silently despite PRD `0 errors` gate. |
| **G6** | **`D1.1`** | **Flow A:** `taplo` `0.10.0` (`2025-05-23`) in `blocks/core/tools.toml.jinja:11` is TOML `1.0.0`-only with an unreleased SchemaStore URL fix (`2026-07-28`), and `core/lint.jinja:9` + `taplo.toml.jinja:6` inaccurately claim schema linting when `default_schema_catalogs` is `false`. | [`taplo` `args.rs`](https://github.com/tamasfe/taplo/blob/master/crates/taplo-cli/src/args.rs) L170–172; [`tombi` `v1.11.3`](https://github.com/tombi-toml/tombi/releases/tag/v1.11.3) | **Adopt comment fix (`D1.1:A`)** *(Protected: `.config/mise/tasks/core/lint`)*; **Q1** on `tombi` (`D1.1:B`) | Comment fix: 2 `Template-managed` files + `self` + snapshots. Full `tombi` migration: `tools.toml`, `block.toml`, `selfhost.py`, `mise.lock`, `_migrations`, TOML snapshots. | Misleading docs claim schema validation that does not run; staying on `taplo` leaves TOML `1.1.0` unsupported. |
| **G7** | **`D2.2`** | **Flow A:** `template/.config/rumdl.toml.jinja:27-28` disables `MD033` globally (`enabled = false`) instead of using `flavor = "gfm"`, which permits benign HTML while flagging `<script>`/`<iframe>`/`<form>`. | [`rumdl` `gfm.md`](https://github.com/rvben/rumdl/blob/main/docs/flavors/gfm.md) | **Adopt (`D2.2:A`)** | 1 `Template-managed` file + `self` + 4 snapshots (verify `README.md` &amp; `docs/index.md` pass under `gfm`). | Disables XSS-tag safety checks across all Markdown files. |
| **G8** | **`D2.3`** | **Flow A:** `template/.config/yamllint.yaml.jinja` leaves `octal-values` disabled (default in `yamllint`), and `.config/yamlfmt.yaml` / `.config/yamllint.yaml` lack `SELF_HOSTED` exclusions for `GENERATOR_FOLDERS` in `src/template_tools/selfhost.py`. | [`yamllint/conf/default.yaml`](https://github.com/adrienverge/yamllint/blob/master/yamllint/conf/default.yaml) | **Adopt (`D2.3:A`)** | 1–2 files (`Template-managed`, optionally `Generator-only`) + `self` + snapshots. | Unquoted `0755`/`010` YAML octals pass `yamllint` silently; standalone `yamlfmt`/`yamllint` scans snapshots. |
| **G9** | **`D4.1`** | **Flow A:** `template/.config/mise/tasks/core/format.jinja:34` invokes unpinned `uvx --with mdformat-gfm --with mdformat-frontmatter mdformat` on `CORE_MARKDOWN=mdformat`, bypassing `mise.lock` and cooldowns; `.env.example.jinja:14` does not state `CORE_MARKDOWN` swaps formatting only. | [`mdformat` `1.0.0`](https://github.com/executablebooks/mdformat/releases/tag/1.0.0) | **Adopt pin/docs (`D4.1:A`)** *(Protected: `.config/mise/tasks/core/format`)*; **Keep** swap (**Q4**) | 2 `Template-managed` files + `self` + snapshots. | Unpinned `uvx` pulls fresh PyPI releases on weekly swap runs without cooldown or lock protection. |
| **G10** | **`D1.2`** | **Flow A:** Core (`minimal`/`general`/`python`) has no JSON/JSONC linter or formatter for `.vscode/*.json`, `.devcontainer/devcontainer.json`, `codemeta.json`, `.mcp.json` (JSON checks live in `blocks/node/`). | `oxfmt` / `Biome` / `Prettier` | **Keep (`D1.2:A`)** *(**Q3**)* | `None` (document rationale in Stage D). | Minimal risk: generated JSON files are validated by `gen --check` and `agents:verify`. |

### Planned Stage C System Changes *(Pending Maintainer Sign-Off)*

> [!WARNING]
> Items tagged **[PROTECTED PATH]** modify paths listed as maintainer-protected in `AGENTS.md` and require explicit approval in the Sign-Off Record below.

- [ ] **D3.1 (`G1`) — Flow A (`template/.editorconfig.jinja`, `Template-managed`):** Replace `shell_variant = bash` and `switch_case_indent = true` with `language_dialect = bash` and `case_indent = true`; expand the Python 4-space override under `.config/mise/tasks/` to cover all 13 Python PEP 723 tasks and 4 `_*.py` helpers.
- [ ] **D2.1 (`G2`) — Flow A (`template/.config/typos.toml.jinja`, `Template-managed`):** Add `ignore-hidden = false` and `".git/**"` in `[files]` `extend-exclude`; inspect and fix any real typos surfaced across `.github/`, `.config/`, `.agents/`, and `.devcontainer/`.
- [ ] **D3.3 (`G3`) — Flow B (`blocks/docs/mise.toml.jinja` `Block-fragment` [PROTECTED PATH: `.config/mise/config.toml`], `template/.github/workflows/weekly.yml.jinja` `Template-managed` [PROTECTED PATH: `.github/workflows/weekly.yml`]):** Pass `--cache-file .cache/lychee-site.cache` in `docs:links-external` and update `weekly.yml.jinja`'s `ci.main_cache` path from `.lycheecache` to `.cache/lychee-site.cache`.
- [ ] **D4.2 (`G4`) — Flow B (`template/docs/DEVELOPING.md.jinja` `Template-managed`, `docs/DEVELOPING.md` `Project-owned`):** Update `L85,210` / `L159,306` to reference `mise run core:test-int` and `LINKS_OFFLINE=1 mise run core:test-int` instead of `mise run lint`.
- [ ] **D3.2 (`G5`) — Flow A (`blocks/docs/mise.toml.jinja` `Block-fragment` [PROTECTED PATH: `.config/mise/config.toml`], `blocks/docs/ci/functional.yml.jinja` `Block-fragment` [PROTECTED PATH: `.github/workflows/ci.yml`], `template/.config/{% if 'docs' in enabled_blocks %}vale.ini{% endif %}.jinja` `Template-managed`):** Remove `--no-exit` from `docs:prose` (subject to **Q2**), extend `docs:prose` targets to cover the 8 `include_root` community docs (`.github/{ACCESSIBILITY,AI_POLICY,CODE_OF_CONDUCT,CONTRIBUTING,SECURITY,SUPPORT}.md`, `GOVERNANCE.md`, `MAINTAINERS.md`), update the `vale.ini` docs URL comment to `https://docs.vale.sh`, and sync `accept.txt` if needed.
- [ ] **D1.1 (`G6`) — Flow A (`template/.config/mise/tasks/core/lint.jinja` `Template-managed` [PROTECTED PATH: `.config/mise/tasks/core/lint`], `template/.config/taplo.toml.jinja` `Template-managed`):** Update misleading "schema linter" / `taplo (schemas)` comments to accurately describe TOML syntax formatting/linting—or, if **D1.1:B** (**Q1**) is selected, migrate `taplo` to `tombi` across `blocks/core/tools.toml.jinja`, `blocks/core/block.toml`, `src/template_tools/selfhost.py`, `template/.config/`, `.config/mise/mise.lock`, and `copier.yml` `_migrations`.
- [ ] **D2.2 (`G7`) — Flow A (`template/.config/rumdl.toml.jinja`, `Template-managed`):** Add `flavor = "gfm"` under `[global]` and remove `[MD033] enabled = false` (confirming `README.md` and `docs/index.md` pass cleanly in `mise run check`).
- [ ] **D2.3 (`G8`) — Flow A (`template/.config/yamllint.yaml.jinja` `Template-managed`, `src/template_tools/selfhost.py` `Generator-only`):** Enable `octal-values: { forbid-implicit-octal: true, forbid-explicit-octal: true }` under `rules:`; add `SELF_HOSTED` `GENERATOR_FOLDERS` excludes for `.config/yamlfmt.yaml` and `.config/yamllint.yaml` (if `D2.3:A` chosen).
- [ ] **D4.1 (`G9`) — Flow A (`template/.config/mise/tasks/core/format.jinja` `Template-managed` [PROTECTED PATH: `.config/mise/tasks/core/format`], `template/.env.example.jinja` `Template-managed`):** Pin `mdformat==1.0.0`, `mdformat-gfm`, and `mdformat-frontmatter` (or pass `--exclude-newer`) in the `CORE_MARKDOWN=mdformat` command, and clarify in `.env.example.jinja` that `CORE_MARKDOWN` swaps Markdown formatting only (unless **D4.1:B** / **Q4** retires the swap).
- [ ] Propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`.
- [ ] Pass `mise run check`, `mise run self --check`, `mise run docs:links`, `mise run docs:prose`, and `mise run test-int`.

### Open Questions for Maintainer Review

1. **Q1 (`D1.1` / `G6` / Flow A — `blocks/core/tools.toml.jinja`, `template/.config/taplo.toml.jinja`, `.config/mise/mise.lock`):** Keep `taplo` `0.10.0` short-term for `T27` (`A`, fixing only the misleading schema comments now) and defer a `tombi` migration to its own change, OR migrate core TOML formatting/linting and VS Code recommendations to `tombi` `v1.11.3` now (`B`)? *Recommendation: `D1.1:A` (keep `taplo` `0.10.0` for `T27` and fix the comments now).*
2. **Q2 (`D3.2` / `G5` / Flow A — `blocks/docs/mise.toml.jinja`, `blocks/docs/ci/functional.yml.jinja`, `.config/vale.ini`):** Drop `--no-exit` in `docs:prose` so `error`-level alerts fail CI and expand scope to the 8 `include_root` community docs (`A`), OR keep advisory-only (`B`)? *Recommendation: `D3.2:A` (drop `--no-exit`, keep `MinAlertLevel = warning`, include `.github/*.md` &amp; root community docs).*
3. **Q3 (`D1.2` / `G10` / Flow A — `template/.config/mise/tasks/core/lint.jinja`, `blocks/node/`):** Keep `core` without a JSON/JSONC linter or formatter (`A`), OR add a zero-dependency Python stdlib `json.loads` syntax check for strict `*.json` files inside `core:lint` (`B`)? *Recommendation: `D1.2:A` (keep as-is and document the boundary in Stage D).*
4. **Q4 (`D4.1` / `G9` / Flow A — `template/.config/mise/tasks/core/format.jinja`, `template/.env.example.jinja`):** Keep the `CORE_MARKDOWN=mdformat` fallback swap with pinned `mdformat==1.0.0` + plugin versions while `rumdl` is pre-`1.0` (`A`), OR retire the swap (`B`)? *Recommendation: `D4.1:A` (keep with pinned versions until `rumdl` reaches `1.0`).*

### Sign-Off Record

- **Decision Status:** `Approved` *(`Pending` | `Approved` | `Changes Requested`)*
- **Approved By:** Maintainer (`markurtz`)
- **Date:** `2026-11-29` *(Updated post-apply re-alignment confirmation: `2026-11-29`)*
- **Notes:** Approved choices: `S1`–`S6` settled (`SETTLED_OVERRIDES: none`); `D1.1: B` + `R-D1.1: 1`; `D1.2: C` + unified `oxfmt`/`oxlint`; `D2.1: A`–`D3.3: A`; `D4.1: B`; `D4.2: A`. Re-alignment pass `2026-11-29` approved `D5.1: A`–`D5.6: A`: fix 4 live post-apply regressions (`shfmt` `shell_variant`/`switch_case_indent`, `tombi` `line-width` & `# Tombi:`, `typos` bash/sh alternation token, `_metadata.py` 88-char wrap), reword `<br/>` in `.config/docs/doc-template.md:76`, pass `-qq` on `tombi` `--offline`, update `blocks/node/ci/quality.yml.jinja` `tools=` to include `oxfmt`/`oxlint`, sync 6 completed `T01–T26` docs, and rewrite the Stage D essay for newcomers.

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied (Non-Protected Files):** Updated `blocks/{core,node,docs}/`, `template/.config/{tombi.toml,oxfmtrc.json,oxlintrc.json,typos.toml,rumdl.toml,yamllint.yaml,vale.ini}.jinja`, `template/.editorconfig.jinja`, `template/REUSE.toml.jinja`, `template/.env.example.jinja`, `template/{pnpm-workspace.yaml,package.json,DEVELOPING.md}.jinja`, `template/{apps/api/.../openapi.py,apps/web/package.json}.jinja`, `template/.vscode/*`, `template/.devcontainer/*`, `template/.github/workflows/weekly.yml.jinja`, `template/.agents/skills/run-checks/SKILL.md.jinja`, `template/.config/.../accept.txt.jinja`, `DEVELOPING.md`, `.config/vale/.../accept.txt`, `src/template_tools/{selfhost.py,adopt.py,migrations/steps.py,migrations/run.py}`, `copier.yml`, and tests (`test_blocks.py`, `test_migrations.py`, `test_render_structure.py`); removed `template/.config/taplo.toml.jinja` and `template/.config/{% if 'node' in enabled_blocks %}oxfmtrc.json{% endif %}.jinja`.
- **Blocked by Repository Guard Hook (`**/.config/mise/**`):** Generated and verified a unified patch at `.renders/t27-protected-mise.patch` covering the 8 protected files (`template/.config/mise/config.toml.jinja`, `core/{format,lint}.jinja`, `node/{format,lint}.jinja`, `agents/gen.jinja`, `repo/{_metadata.py,gen}.jinja`). Awaiting maintainer application + `mise run self && mise install && mise lock && mise run gen && mise run format && mise run snapshots && mise run check`.
- **Applied (Maintainer Follow-Up `2026-11-29`):** Applied `.renders/t27-protected-mise.patch`, ran `mise run self && mise install && mise lock && mise run gen && mise run format && mise run snapshots`.
- **Checks Passed (`2026-11-29`):** `oxfmt` (`14/14` JSON/JSON5 files in `0ms`), `mise run gen --check` (`0` drift), `mise lock` (30 tools across 4 platforms), `mise run docs:prose` (`0` errors / `0` warnings in 81 files), `uv run pytest tests/unit/` (`254` passed).

### Post-Apply Re-Alignment Audit (`2026-11-29`, Confirmation Gate Open)

Running `mise run check` and `mise run self --check` plus auditing CI/CD workflows and completed `T01`–`T26` docs surfaced the following items for confirmation (`D5.1`–`D5.6` in `.renders/decision-27-quality-formatting-and-linting-stack.html`):

1. **Live Check & Self-Host Regressions (`D5.1`, `D5.2`, `D5.3`):**
   - `shfmt v3.14.1` reads `shell_variant = bash` and `switch_case_indent = true` in `.editorconfig` (verified live: `case_indent` and `language_dialect` were ignored, unindenting 7 shell tasks in `self --check`).
   - `.config/tombi.toml` `line-width = 100` wrapped single-line generated arrays across 5 TOML files (`self --check`), and `# tombi:` triggered 6 parser warnings (`Warning: invalid token at .config/tombi.toml:4`); `tombi --offline` also prints schema-not-found warnings unless `-qq` is passed.
   - `typos` (`ignore-hidden = false`) flagged the bash/sh alternation token inside `_lib.sh:103` and `_lib.sh.jinja:105`.
   - `.config/docs/doc-template.md:76` holds literal `` `<br/>` `` inside a `<!-- TEMPLATE:how ... -->` comment (only failure across `151` files under `rumdl` `flavor = "gfm"`).
   - Two lines >88 chars in `_metadata.py.jinja` `_json_layout` were wrapped by `ruff format` on `.config/mise/tasks/repo/_metadata.py` (`self --check` drift).
2. **CI/CD Alignment (`D5.4`):** All workflows stay zero-SaaS (`bullfrog` + `$/setup` + `mise`), except `blocks/node/ci/quality.yml.jinja:17` sets `ci.ci_setup(tools="node pnpm")`, omitting `aqua:oxc-project/oxc/oxfmt` and `aqua:oxc-project/oxc/oxlint` after moving them out of `pnpm`.
3. **Completed `T01`–`T26` Doc Overlaps (`D5.5`):** Six existing docs still cite pre-T27 tooling (`docs/concepts/architecture/repo-structure.md`, `docs/concepts/tooling/mise-and-standard-verbs.md`, `docs/concepts/workflows/post-merge-and-preview-workflows.md`, `docs/concepts/workflows/scheduled-hygiene-and-security-workflows.md`, `docs/getting-started/installation.md`, `docs/guides/polyglot.md`).
4. **Concept Essay Framing (`D5.6`):** Refocus `docs/concepts/tooling/quality-formatting-and-linting-stack.md` on the general newcomer mental model, architecture, and reusable rationale rather than gap-analysis mechanics.

### Re-Alignment Implementation & Final Handoff (`2026-11-29`)

- **Applied (Non-Protected):** Restored `shell_variant = bash` and `switch_case_indent = true` in `template/.editorconfig.jinja`; removed `line-width = 100` and fixed `# Tombi:` comment in `template/.config/tombi.toml.jinja`; added bash/sh alternation ignore regex in `template/.config/typos.toml.jinja`; reworded `.config/docs/doc-template.md:76` comment; fixed `blocks/node/ci/quality.yml.jinja` (`tools="node pnpm aqua:oxc-project/oxc/oxfmt aqua:oxc-project/oxc/oxlint"`, format/lint before `node:setup`); synced 6 `T01–T26` docs; rewrote `docs/concepts/tooling/quality-formatting-and-linting-stack.md` for newcomers.
- **Follow-Up Protected Patch:** `.renders/t27-followup-mise.patch` adds `-qq` to `tombi format --offline` / `tombi lint --offline` (`core/{format,lint}.jinja`) and wraps `_json_layout` lines (`<=88` chars in `repo/_metadata.py.jinja`). Apply + propagate to resolve remaining `self --check` and `core:lint` items cleanly.

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/tooling/quality-formatting-and-linting-stack.md` *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile; rewritten `2026-11-29` for newcomer architecture & rationale clarity, plus 6 synced `T01–T26` docs)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, `.config/vale/styles/config/vocabularies/Project/accept.txt`, [PRD](../docs-deep-dives-prd.md) (`T27` marked `Done`)
- **Verification Results:**
  - [x] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (no generator-only admonitions, tabs, code annotations, or Mermaid `<br/>`)
  - [x] `mise run format --check && mise run check` (`0` errors across `151` Markdown files, YAML, `tombi`, `oxfmt`, shell, `typos`, `agnix`, `reuse`, `ruff`, `ty`, `254` unit tests, and `gen --check`)
  - [x] `mise run docs:links && mise run docs:prose` (`0` errors / `0` warnings across `81` files)
  - [x] `mise run self --check` (`self-hosted files are current`)
  - [x] `LINKS_OFFLINE=1 mise run test-int` (`core:test-int` `0` errors, `docs:test-int` `0` errors, `tests/integration/` `16042 passed, 2797 skipped`)

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
