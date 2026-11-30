<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T02` — Blocks, Not Forks: Declarative Composition

- **Task ID:** `T02` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/architecture/blocks-and-composition.md`
- **Priority / Scope:** `P0` · `R+B`
- **Current Stage:** `Done` *(Stages A–D complete)*
- **Implementor:** `Antigravity`
- **Reviewer / Decision Sign-Off:** `Approved by Mark Kurtz (2026-11-25)`
- **Preflight Baseline:** Accessed `2026-11-24` on branch `main`; working tree dirty with maintainer's Phases 0–2 baseline (untouched per boundaries, and this brief is left uncommitted).

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

Modern multi-stack repository generators converge on five principles that prevent template sprawl and fork divergence:

- **Declarative capability manifests with deterministic DAG resolution:** Instead of encoding feature combinations as ad-hoc nested conditionals scattered across templates, modular systems declare capability metadata in a machine-readable manifest and resolve a deterministic Directed Acyclic Graph (DAG). The [Dev Container Features specification](https://github.com/devcontainers/spec/blob/main/docs/specs/devcontainer-features.md) standardizes this split using hard recursive dependencies (`dependsOn`), soft ordering edges (`installsAfter`), and deterministic round-based topological sorting.
- **Single-source capability identifiers across repository plumbing:** When one canonical capability name drives task namespaces (`<block>:<verb>`), path-filtered CI (`dorny/paths-filter`), PR labeling (`actions/labeler`), code ownership (`CODEOWNERS`), and Conventional Commit scopes (`action-semantic-pull-request`), teams avoid drift between build tasks, CI filters, and review gates.
- **Composition with lifecycle updates over template forks:** GitHub's "Use this template" workflow and one-shot generators like [Cookiecutter](https://github.com/cookiecutter/cookiecutter/releases/tag/v2.7.1) create disconnected copies whose CI, security scanners, and tool configs rot immediately. Modern platforms avoid per-stack template forks through parameterized single-repo templates with Git three-way merge updates ([Copier `updating.md`](https://github.com/copier-org/copier/blob/v9.19.1/docs/updating.md)), programmatic component synthesis ([Projen](https://github.com/projen/projen/releases/tag/v0.105.10)), or plugin-driven workspace generators ([Nx](https://github.com/nrwl/nx/releases/tag/24.0.7)).
- **Separating structural prerequisites from code consumption and internal infrastructure:** Build/workspace topology prerequisites (e.g., an API service requiring a container runtime or a binding requiring both Rust and Python workspaces) differ from runtime/package imports (which drive downstream test triggers and architecture diagrams) and from hidden workspace glue (such as a shared JS toolchain block turned on automatically whenever an npm-bearing feature is selected).
- **Explicit trust boundaries around template execution and CI path filters:** Because templates with custom Jinja extensions, post-render tasks, and path-filter GitHub Actions execute code inside developer machines and CI runners, supply-chain hardening requires pinned action SHAs, explicit `--trust` / `unsafe` boundaries, and up-to-date template engines patched against traversal and sandbox escapes.

### Authoritative Specifications, Standards & Current State of Repo Tools

*(All versions, release dates, and specs below verified against primary sources accessed `2026-11-24`.)*

- **[Copier `v9.19.1`](https://github.com/copier-org/copier/releases/tag/v9.19.1) (released `2026-10-13`):** Lifecycle-aware template engine using Jinja2 and `.copier-answers.yml` for three-way Git updates. Official docs ([`creating.md`](https://github.com/copier-org/copier/blob/v9.19.1/docs/creating.md), [`configuring.md`](https://github.com/copier-org/copier/blob/v9.19.1/docs/configuring.md), [`updating.md`](https://github.com/copier-org/copier/blob/v9.19.1/docs/updating.md), [`faq.md`](https://github.com/copier-org/copier/blob/v9.19.1/docs/faq.md)) cover `_subdirectory`, `_jinja_extensions`, `_skip_if_exists`, `{% yield %}` path loops, `--vcs-ref :current:` answer updates, and multi-template layering via distinct `_answers_file` plus `_external_data`. No deprecations affect the features used by `markurtz/template`.
- **[Copier Template Extensions `0.3.4`](https://github.com/copier-org/copier-template-extensions/releases/tag/0.3.4) (released `2026-10-06`):** Official loader (`copier_template_extensions.TemplateExtensionLoader` and `ContextHook`) enabling relative file-path Jinja extensions inside template repositories without publishing a separate PyPI package. Repository moved from `pawamoy/copier-templates-extensions` to `copier-org/copier-template-extensions` (singular package name).
- **[Dev Container Features Specification](https://github.com/devcontainers/spec/blob/main/docs/specs/devcontainer-features.md) (accessed `2026-11-24`):** Canonical open specification for declarative modular composition (`devcontainer-feature.json`), distinguishing hard recursive dependencies (`dependsOn`) from soft ordering (`installsAfter`), deterministic round-based topological sorting, user overrides (`overrideFeatureInstallOrder`), and additive `customizations` merging.
- **[TOML `1.1.0`](https://github.com/toml-lang/toml/releases/tag/1.1.0) (released `2025-12-24`):** Latest TOML spec adding multiline inline tables with trailing commas, `\xHH`, `\e`, and optional seconds in datetimes. Python 3.11+ stdlib `tomllib` targets TOML 1.0.0, so template manifests must avoid TOML 1.1-only syntax while `requires-python = ">=3.11"`.
- **[Jinja2 `3.1.6`](https://github.com/pallets/jinja/releases/tag/3.1.6) (released `2025-03-05`):** Current template runtime (`jinja2>=3.1` in `pyproject.toml`).
- **[mise `v2026.11.14`](https://github.com/jdx/mise/releases/tag/v2026.11.14) (released `2026-11-24`):** Task runner and tool-pin manager (`min_version = "2026.11.0"` in `template/mise.toml.jinja`).
- **[`dorny/paths-filter` `v4.0.3`](https://github.com/dorny/paths-filter/releases/tag/v4.0.3) (released `2026-08-05`):** GitHub Action driving block-scoped CI triggers (pinned by SHA to `v4.0.3` in `includes/ci.jinja`).
- **[`actions/labeler` `v7.0.0`](https://github.com/actions/labeler/releases/tag/v7.0.0) (released `2026-07-21`):** GitHub Action applying `block:<name>` labels from `.github/labeler.yml` (pinned by SHA to `v7.0.0` in `includes/ci.jinja`).
- **[`amannn/action-semantic-pull-request` `v6.1.4`](https://github.com/amannn/action-semantic-pull-request/releases/tag/v6.1.4) (released `2026-11-24`):** Conventional Commit PR title validator accepting block names as scopes (`v6.1.3` pinned by SHA in `includes/ci.jinja`; `v6.1.4` just released `2026-11-24`).

### Common Production Setups & Trade-Off Patterns

| Approach / Pattern | Strengths *(Strongest Case)* | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **Declarative block manifests + Jinja text fragments in one Copier repo** *(this repo)* | Language-agnostic across Python, Rust, JS, Docker, YAML, Markdown; human-readable files editable by hand; Git 3-way merge updates (`copier update`); single version tag for all blocks. | No compile-time AST/schema guarantee on composed YAML/TOML (requires strict indentation helpers + integration parse tests); adding a block touches multiple registration points; requires `--trust`. | Polyglot templates that produce idiomatic, human-editable repositories across ecosystems. |
| **Layered independent Copier templates** *(separate `_answers_file` + `_external_data`)* | Independent release cadences and team ownership per stack; smaller blast radius per template; natively documented in Copier. | Shared root files (`mise.toml`, `.gitignore`, `ci.yml`, `pyproject.toml`) overwrite or conflict across templates; consumers must run `N` separate `copier update` commands; cross-template dependency validation is manual. | Loosely coupled add-ons that own disjoint directories. |
| **Programmatic synthesis / object graph** *(`projen`)* | Strongest case: typed TypeScript/JSII `Component` tree (`ObjectFile`, `JsonPatch`, `deepMerge`) merges shared JSON/YAML/TOML structurally in memory with zero indentation/escaping bugs and conflict-free re-synthesis. | Synthesized files are read-only (no arbitrary hand edits outside escape hatches); pulls Node/TypeScript into Python- or Rust-only repos; steeper contributor learning curve. | Platform teams enforcing locked-down enterprise repo compliance where hand-edits to config are disallowed. |
| **Virtual filesystem `Tree` + AST codemods & plugin inference** *(`Nx`)* | Strongest case: AST-safe transformations on existing codebases, inferred task graphs, and `namedInputs` caching across large monorepos. | Heavy JS/TS devkit coupling; complex generator/migration authoring; excessive runtime footprint for small or single-language repos. | Large multi-team monorepos focused on workspace orchestration and incremental builds. |
| **Structural config templating / typed unification** *(`ytt`, `CUE`, `flake-parts`)* | Strongest case: format-aware overlays and schema unification eliminate YAML quoting/indentation errors and enforce strong types at evaluation time. | Scoped to structured configs (YAML, JSON, Nix); cannot template Markdown, Python, Rust, or shell scripts uniformly without a second engine. | Kubernetes manifests, CI/CD config libraries, or Nix flake ecosystems. |
| **Inline Jinja monolith without block manifests** *(`scientific-python/cookie`, `pawamoy/copier-uv`)* | Strongest case: zero custom extension boilerplate and straightforward onboarding for a single-language ecosystem. | Nested `if/elif` chains inside shared files (`pyproject.toml`, workflows) grow brittle past 3–4 optional stacks; no unified metadata source for derived plumbing. | Single-language library templates with mutually exclusive backend choices. |
| **One-shot scaffolds & repository forks** *(`cookiecutter`/`cruft`, GitHub template repos)* | Strongest case: zero template-engine abstraction for downstream adopters and immediate 100% file ownership. | Fork divergence: downstream repos must manually port upstream CI, workflow, and security fixes; `cruft` (`2.16.0`, `2024-12-25`) has lagged Copier's native lifecycle. | Starter demos or throwaway prototypes never expecting upstream maintenance. |
| **Internal Developer Portal Scaffolder** *(`Backstage`)* | Strongest case: central catalog registration, RBAC, and multi-step org provisioning (repos, cloud resources, teams) from one UI. | Requires operating a persistent web platform; still delegates file rendering to an underlying template engine. | Enterprises standardizing service creation across hundreds of teams. |

### How Actively Maintained Open-Source Repositories Handle Composition

*(Verified directly from each repository's files on `2026-11-24`.)*

| Repository & Release | Files Read | Composition Mechanism | Comparison to `markurtz/template` |
| :--- | :--- | :--- | :--- |
| [`scientific-python/cookie`](https://github.com/scientific-python/cookie/releases/tag/2026.08.14) (`2026.08.14`) | `copier.yml`, `{{cookiecutter.project_name}}/pyproject.toml`, repo tree | Single template with inline `if/elif` chains across 10 Python build backends and conditional filenames (`Cargo.toml`, `meson.build`, `zensical.toml`); `cog` syncs `copier.yml` from `cookiecutter.json`. | Simpler single-language scope, but relies on inline `if/elif` branching rather than declarative block manifests. |
| [`pawamoy/copier-uv`](https://github.com/pawamoy/copier-uv/releases/tag/1.15.7) (`1.15.7`) | `copier.yml`, `extensions.py` | Uses `_subdirectory: project`, `copier_template_extensions.TemplateExtensionLoader`, custom `ContextHook` + Jinja filters, `_skip_if_exists`, and `_migrations`. | Uses the exact same Copier extension pattern, but without modular multi-stack block manifests. |
| [`projen/projen`](https://github.com/projen/projen/releases/tag/v0.105.10) (`v0.105.10`) | `src/component.ts`, `src/object-file.ts` | Object-oriented `Component extends Construct` lifecycle (`preSynthesize`, `synthesize`, `postSynthesize`, `projectCreation`) and structural `ObjectFile` with `JsonPatch` + `deepMerge`. | Eliminates text-formatting bugs structurally, at the cost of making generated files non-hand-editable. |
| [`devcontainers/spec`](https://github.com/devcontainers/spec/blob/main/docs/specs/devcontainer-features.md) & [`devcontainers/features`](https://github.com/devcontainers/features/blob/main/src/python/devcontainer-feature.json) (`v1.8.1`) | `docs/specs/devcontainer-features.md`, `src/python/devcontainer-feature.json` | Declarative JSON manifests (`dependsOn` hard recursive edges, `installsAfter` soft ordering), deterministic round-based DAG solver, and `overrideFeatureInstallOrder`. | Closest conceptual peer to `block.toml`'s `requires` + deterministic topological sort (`order_blocks`). |
| [`nrwl/nx`](https://github.com/nrwl/nx/releases/tag/24.0.7) (`24.0.7`) | `nx.json`, `packages/devkit/index.ts` | Virtual filesystem `Tree` + AST config utilities in `@nx/devkit` combined with `namedInputs` (`sharedGlobals`, `production`, `native`) for inferred task graphs. | Similar concept of shared vs. module-scoped inputs (`SHARED_PATHS` + `filters.yml`), implemented via Node runtime plugins. |
| [`fastapi/full-stack-fastapi-template`](https://github.com/fastapi/full-stack-fastapi-template/blob/master/README.md) | `README.md`, repository root tree | Monolithic GitHub template repository ("Click the **Use this template** button") bundling `backend/`, `frontend/`, `compose.yml`, `.pre-commit-config.yaml` with no composition switches. | Zero template logic, but forces every consumer to adopt the full fixed stack or manually delete parts and lose upstream updates. |
| [`carvel-dev/ytt`](https://github.com/carvel-dev/ytt/releases/tag/v0.56.0) (`v0.56.0`) & [`hercules-ci/flake-parts`](https://github.com/hercules-ci/flake-parts/blob/main/README.md) | `README.md` (both repos) | `ytt` composes YAML structurally via Starlark + overlays; `flake-parts` splits Nix `flake.nix` into typed, composable module files. | Demonstrates domain-specific structural composition for YAML/Nix, whereas Copier covers arbitrary repo file types. |

### Failure Modes, Incidents & Empirical Evidence

- **Copier trust-boundary & template-composition vulnerabilities (2025–2026):** Copier's official GitHub Security Advisories document 15 vulnerabilities between August 2025 and October 2026 around template path resolution, Jinja sandboxing, and URL trust checks:
  - [`GHSA-g3fv-fhjg-54xh`](https://github.com/copier-org/copier/security/advisories/GHSA-g3fv-fhjg-54xh) (`2026-10-12`, high): Git argument injection via crafted template URL allowed arbitrary command execution without `--trust` (fixed in `v9.19.0`; `v9.19.1` restored Git `< 2.43.1` compatibility).
  - [`GHSA-v846-q23v-m9gj`](https://github.com/copier-org/copier/security/advisories/GHSA-v846-q23v-m9gj) (`2026-09-07`, high), [`GHSA-32vq-99v3-4gf7`](https://github.com/copier-org/copier/security/advisories/GHSA-32vq-99v3-4gf7) (`2026-09-01`, high), [`CVE-2026-62999` / `GHSA-34mv-rjq9-5mch`](https://github.com/copier-org/copier/security/advisories/GHSA-34mv-rjq9-5mch) (`2026-07-15`, high), and [`CVE-2026-53951` / `GHSA-9gmc-jqmh-3rvm`](https://github.com/copier-org/copier/security/advisories/GHSA-9gmc-jqmh-3rvm) (`2026-06-13`, high): encoded path-traversal and URL-confusion bypasses escaping trusted template URL prefixes.
  - [`GHSA-rg63-g45r-jc58`](https://github.com/copier-org/copier/security/advisories/GHSA-rg63-g45r-jc58) (`2026-08-19`, medium) & [`GHSA-p86q-xwwq-6c64`](https://github.com/copier-org/copier/security/advisories/GHSA-p86q-xwwq-6c64) (`2026-08-19`, medium): safe-template symlink escape during Jinja `{% include %}` and `..` traversal in `!include`.
  - [`GHSA-7537-j7hq-f8p9`](https://github.com/copier-org/copier/security/advisories/GHSA-7537-j7hq-f8p9) (`2026-08-04`, high) & [`GHSA-v9wr-3fjh-hg69`](https://github.com/copier-org/copier/security/advisories/GHSA-v9wr-3fjh-hg69) (`2026-08-04`, high): code execution in safe mode via Jinja sandbox escape and YAML tags.
  - [`CVE-2026-34726` / `GHSA-85v3-4m8g-hrh6`](https://github.com/copier-org/copier/security/advisories/GHSA-85v3-4m8g-hrh6) (`2026-03-31`, medium) & [`CVE-2026-34730` / `GHSA-hgjq-p8cr-gg4h`](https://github.com/copier-org/copier/security/advisories/GHSA-hgjq-p8cr-gg4h) (`2026-03-31`, medium): `_subdirectory` parent-directory escape and `_external_data` path traversal.
  - *Engineering implication:* Templates using `_jinja_extensions` and `_tasks` require `--trust` (`unsafe=True`), so consumers must treat template versions as executable supply-chain inputs and enforce `_min_copier_version` at or above patched releases (`9.19.1`).
- **Path-filter CI supply-chain compromise ([`CVE-2025-30066` / `GHSA-mrrh-fwg8-r2c3`](https://github.com/advisories/GHSA-mrrh-fwg8-r2c3), published `2025-03-15`, high):** Attackers compromised `tj-actions/changed-files` (through `45.0.7`) by retroactively rewriting version tags to point to a malicious commit that dumped CI/CD secrets to workflow logs, affecting over 23,000 repositories. This directly validates pinning path-filter actions by full commit SHA (`dorny/paths-filter` in `includes/ci.jinja`) and locking actions (`actions.lock`).
- **Text-templating structural fragility:** As documented in [`carvel-dev/ytt`'s `README.md`](https://github.com/carvel-dev/ytt/blob/develop/README.md), raw text composition of YAML/TOML/JSON fails on indentation alignment, trailing-whitespace rules, and string quoting. Any Jinja fragment architecture must pair strict serialization filters (`extensions/fmt.py`) with automated parse checks (`tomllib`, `yaml.safe_load_all`, `json.loads`, `actionlint`) across every rendered variant.

### What Changed in the Last 12 Months (`2025-11-24` to `2026-11-24`)

- **Copier `v9.15`–`v9.19.1` security & lifecycle wave:** Added `ask` opt-in questions (`v9.19.0`, `2026-10-12`), `--ask` flag (`v9.17.0`, `2026-07-13`), multi-pattern `_exclude` entries (`v9.18.0`, `2026-09-01`), and patched 10+ traversal, sandbox, trust-prefix, and Git argument-injection advisories culminating in `v9.19.1` (`2026-10-13`).
- **`copier-template-extensions` `0.3.4` (`2026-10-06`):** Active maintenance continued under `copier-org/copier-template-extensions`.
- **`TOML 1.1.0` (`2025-12-24`):** Formally released with multiline inline tables and new string escapes, creating a spec delta against Python 3.11–3.14 stdlib `tomllib` (TOML 1.0.0).
- **CI plumbing releases:** `dorny/paths-filter` `v4.0.3` (`2026-08-05`), `actions/labeler` `v7.0.0` (`2026-07-21`), `amannn/action-semantic-pull-request` `v6.1.4` (`2026-11-24`), and `mise` `v2026.11.14` (`2026-11-24`).
- **Cruft stagnation:** `cruft/cruft` (`2.16.0`, `2024-12-25`) had zero releases during the 12-month window, widening the maintenance gap with Copier for updatable templates.

### PRD Task Row (`T02`) Fact-Check Notes

- **`swap` in `block.toml` is dead metadata today:** The PRD lists `swap` as a core composition source, but no template, task, or workflow reads `block.swap` (`extensions/blocks.py:506` sets a `{}` default, `test_blocks.py:38` checks the default, and `weekly.yml.jinja` hard-codes swaps while omitting `node`'s `oxfmt = "prettier"`).
- **"Jinja text composition vs. fragile AST merges" is overstated:** AST/object-graph synthesis (`projen`'s `ObjectFile` + `JsonPatch`, `ytt`, `CUE`) is structurally *safer* than text templating, not more fragile. The actual trade-off favoring Jinja here is language-agnostic reach, human-editable output, and Git 3-way merge compatibility via `copier update`.
- **"Unified block naming across folders/verbs/labels/CODEOWNERS/filters" needs nuance:** One name governs `blocks/<block>/`, `.config/mise/conf.d/<block>.toml`, `.mise/tasks/<block>/`, `<block>:<verb>`, `block:<block>` labels, `.github/filters.yml` keys, `CODEOWNERS` sections, and PR title scopes—but physical directory paths differ (`core`/`.`, `oci`/`.`, `node`/`.`, `rust`/`crates/core` or `.`, `contract`/`packages/client`, `db`/`apps/api/migrations`), resolved via `block_folders`.

### Verified Primary Sources & General References

| Source / Spec | Type | Version / Date | URL | Accessed | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Copier `v9.19.1` Release | Release Notes | `v9.19.1` (`2026-10-13`) | <https://github.com/copier-org/copier/releases/tag/v9.19.1> | `2026-11-24` | Latest Copier release and Git `< 2.43.1` fix |
| Copier `CHANGELOG.md` | Release History | `v9.19.1` (`2026-10-13`) | <https://github.com/copier-org/copier/blob/v9.19.1/CHANGELOG.md> | `2026-11-24` | 2026 features (`ask`, multi-pattern `_exclude`) & security patches |
| Copier `creating.md` | Official Docs | `v9.19.1` | <https://github.com/copier-org/copier/blob/v9.19.1/docs/creating.md> | `2026-11-24` | `{% yield %}` loops and Jinja template creation |
| Copier `configuring.md` | Official Docs | `v9.19.1` | <https://github.com/copier-org/copier/blob/v9.19.1/docs/configuring.md> | `2026-11-24` | `_subdirectory`, `_answers_file`, `_external_data`, `_jinja_extensions`, `_skip_if_exists` |
| Copier `updating.md` | Official Docs | `v9.19.1` | <https://github.com/copier-org/copier/blob/v9.19.1/docs/updating.md> | `2026-11-24` | Three-way Git update lifecycle and conflict modes |
| Copier `faq.md` | Official Docs | `v9.19.1` | <https://github.com/copier-org/copier/blob/v9.19.1/docs/faq.md> | `2026-11-24` | Applying multiple templates to one subproject |
| Copier Security Advisories (`GHSA-g3fv-fhjg-54xh` et al.) | Advisories | `2025-08-18`–`2026-10-12` | <https://github.com/copier-org/copier/security/advisories/GHSA-g3fv-fhjg-54xh> | `2026-11-24` | Git injection, symlink/traversal escapes, Jinja sandbox & YAML tag CVEs/GHSAs |
| `GHSA-85v3-4m8g-hrh6` (`CVE-2026-34726`) | Advisory | `2026-03-31` | <https://github.com/copier-org/copier/security/advisories/GHSA-85v3-4m8g-hrh6> | `2026-11-24` | `_subdirectory` parent-directory traversal outside `--UNSAFE` |
| `copier-template-extensions` `0.3.4` | Release & Docs | `0.3.4` (`2026-10-06`) | <https://github.com/copier-org/copier-template-extensions/releases/tag/0.3.4> | `2026-11-24` | `TemplateExtensionLoader`, `ContextHook`, repo move to `copier-org` |
| Dev Container Features Specification | Spec | `main` | <https://github.com/devcontainers/spec/blob/main/docs/specs/devcontainer-features.md> | `2026-11-24` | `dependsOn` / `installsAfter` DAG resolution and `overrideFeatureInstallOrder` |
| `devcontainers/features` (`python`) | Repo Manifest | `1.8.1` | <https://github.com/devcontainers/features/blob/main/src/python/devcontainer-feature.json> | `2026-11-24` | Real-world `devcontainer-feature.json` manifest pattern |
| TOML `1.1.0` Release | Spec Release | `1.1.0` (`2025-12-24`) | <https://github.com/toml-lang/toml/releases/tag/1.1.0> | `2026-11-24` | TOML 1.1 syntax additions vs. Python `tomllib` (1.0.0) |
| Jinja `3.1.6` | Release Notes | `3.1.6` (`2025-03-05`) | <https://github.com/pallets/jinja/releases/tag/3.1.6> | `2026-11-24` | Latest Jinja2 release |
| mise `v2026.11.14` | Release Notes | `v2026.11.14` (`2026-11-24`) | <https://github.com/jdx/mise/releases/tag/v2026.11.14> | `2026-11-24` | Latest mise release |
| `dorny/paths-filter` `v4.0.3` | Release Notes | `v4.0.3` (`2026-08-05`) | <https://github.com/dorny/paths-filter/releases/tag/v4.0.3> | `2026-11-24` | Latest path-filter release |
| `actions/labeler` `v7.0.0` | Release Notes | `v7.0.0` (`2026-07-21`) | <https://github.com/actions/labeler/releases/tag/v7.0.0> | `2026-11-24` | Latest labeler release |
| `action-semantic-pull-request` `v6.1.4` | Release Notes | `v6.1.4` (`2026-11-24`) | <https://github.com/amannn/action-semantic-pull-request/releases/tag/v6.1.4> | `2026-11-24` | Latest PR title scope validator release |
| `GHSA-mrrh-fwg8-r2c3` (`CVE-2025-30066`) | Advisory | `2025-03-15` | <https://github.com/advisories/GHSA-mrrh-fwg8-r2c3> | `2026-11-24` | `tj-actions/changed-files` supply-chain tag compromise (>23,000 repos) |
| `projen/projen` (`component.ts`, `object-file.ts`) | Repo Source | `v0.105.10` (`2026-11-24`) | <https://github.com/projen/projen/blob/main/src/component.ts> | `2026-11-24` | Programmatic Construct composition and `ObjectFile` `JsonPatch` synthesis |
| `nrwl/nx` (`nx.json`, `devkit/index.ts`) | Repo Source | `24.0.7` (`2026-11-24`) | <https://github.com/nrwl/nx/blob/master/nx.json> | `2026-11-24` | Virtual `Tree`, AST codemods, and `namedInputs` graph caching |
| `carvel-dev/ytt` `v0.56.0` | Repo & Docs | `v0.56.0` (`2026-11-16`) | <https://github.com/carvel-dev/ytt/blob/develop/README.md> | `2026-11-24` | Structural YAML templating and text-templating failure rationale |
| `cue-lang/cue` `v0.18.0` | Release Notes | `v0.18.0` (`2026-11-24`) | <https://github.com/cue-lang/cue/releases/tag/v0.18.0> | `2026-11-24` | Typed configuration unification alternative |
| `hercules-ci/flake-parts` | Repo Docs | `main` | <https://github.com/hercules-ci/flake-parts/blob/main/README.md> | `2026-11-24` | Modular Nix flake composition pattern |
| `scientific-python/cookie` | Repo Source | `2026.08.14` (`2026-08-14`) | <https://github.com/scientific-python/cookie/blob/main/copier.yml> | `2026-11-24` | Inline Jinja `if/elif` composition across 10 Python backends |
| `pawamoy/copier-uv` | Repo Source | `1.15.7` (`2026-10-20`) | <https://github.com/pawamoy/copier-uv/blob/main/copier.yml> | `2026-11-24` | `copier-template-extensions` `ContextHook` + `_migrations` |
| `fastapi/full-stack-fastapi-template` | Repo Source | `master` | <https://github.com/fastapi/full-stack-fastapi-template/blob/master/README.md> | `2026-11-24` | GitHub "Use this template" fork-based starter pattern |
| `cookiecutter` & `cruft` | Releases | `v2.7.1` / `2.16.0` | <https://github.com/cruft/cruft/releases/tag/2.16.0> | `2026-11-24` | One-shot scaffolding and `cruft` release stagnation (`2024-12-25`) |
| `backstage/backstage` `v1.57.1` | Release Notes | `v1.57.1` (`2026-11-18`) | <https://github.com/backstage/backstage/releases/tag/v1.57.1> | `2026-11-24` | Enterprise IDP scaffolder comparison |

### Unverified Leads

- **NIST SP 800-142 (*Practical Combinatorial Testing*, Kuhn, Kacker & Lei):** Search summaries referenced 90–96% pairwise interaction fault detection, but direct fetches to `nist.gov` were not opened in this session (sandbox network policy only allowed `api.github.com` / search grounding). Omitted from Stage A claims and Stage B decisions.
- **Direct PyPI JSON metadata (`pypi.org/pypi/*/json`):** Blocked by sandbox network policy; all Python tool versions and release dates (`copier`, `copier-template-extensions`, `Jinja2`) were verified via each repository's official GitHub Releases API instead.

---

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts

- **Generator root & extensions:** `copier.yml`, `extensions/blocks.py`, `extensions/fmt.py`, `pyproject.toml`, `AGENTS.md`
- **Block manifests & fragments (`15` blocks):** All `blocks/*/block.toml` (`api`, `cli`, `contract`, `core`, `db`, `desktop`, `docs`, `node`, `notebooks`, `oci`, `python`, `python-ext`, `rust`, `wasm`, `web`), `blocks/*/mise.toml.jinja`, `blocks/core/tools.toml.jinja`, `blocks/node/env.toml.jinja`, `blocks/python/env.toml.jinja`, and all `blocks/*/ci/*.yml.jinja` (`39` `ci.when(...)` call sites)
- **Thin template shells & derived-file generators:** `includes/ci.jinja`, `template/.config/blocks.toml.jinja`, `template/mise.toml.jinja`, `template/.gitignore.jinja`, `template/.env.example.jinja`, `template/.config/mise/conf.d/*.jinja` (`15` stubs), `template/.github/workflows/{ci,pr,pr-title,weekly}.yml.jinja`, `template/.mise/tasks/repo/gen.jinja`, `template/.mise/tasks/agents/gen.jinja`, `template/.mise/tasks/template/blocks.jinja`, `template/.mise/tasks/{% if 'node' in enabled_blocks %}node{% endif %}/format.jinja`
- **Rendered self-hosted & snapshot copies:** `.config/blocks.toml`, `.github/{filters.yml,labeler.yml,CODEOWNERS}`, `tests/snapshots/polyglot/{.config/blocks.toml,DEVELOPING.md}`
- **Generator tooling, skills & docs:** `src/template_tools/{matrix.py,selfhost.py}`, `docs/.scripts/{macros.py,generator_macros.py}`, `docs/guides/{blocks.md,adding-a-block.md}`, `docs/reference/blocks.md`, `.agents/skills/add-package/SKILL.md`
- **Tests:** `tests/unit/test_blocks.py`, `tests/integration/{test_render_structure.py,test_github_files.py}`, `tests/renders/test_template_lifecycle.py`

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Declarative block manifest & schema validation** | Self-describing manifests validated strictly against an explicit schema (e.g., Dev Container Features JSON schema) catching unknown keys, bad types, and cycles early. | `blocks/<name>/block.toml` parsed in `extensions/blocks.py:470-520` checks folder name match, `KINDS`, and `requires`/`uses` existence; `order_blocks()` (`extensions/blocks.py:271-304`) detects cycles. However, `load_blocks()` does not reject unknown keys or validate `owners`/field types, and `tests/unit/test_blocks.py` has no cycle-detection test. | **Minor** (`G3`) | Strict schema validation prevents silent typos (like misspelling `requires` or `swap`) at unit-test time with zero runtime cost. |
| **Dependency graph (`requires` vs. `uses` vs. `internal`)** | Separate hard structural dependencies (`dependsOn`/build order), runtime/code edges, and implicit workspace infrastructure. | `requires` drives deterministic topological sort (`order_blocks` in `extensions/blocks.py:271-304`) and `block_errors()` (`extensions/blocks.py:394-403`). `internal = true` (`blocks/node/block.toml:10`) hides workspace plumbing from `SIZE_CHOICES` while pulling it on via `requires`. `uses` drives `agents:gen`'s Mermaid package graph (`template/.mise/tasks/agents/gen.jinja:588-606`), but `blocks/web/block.toml` leaves `uses = []` despite consuming `wasm` and `contract` in polyglot apps (`docs/guides/polyglot.md:25`). | **Minor** (`G2`) | Keeping `requires` vs. `uses` distinct keeps `core` clean and builds an accurate package graph; `web`'s missing `uses` hides real edges from `DEVELOPING.md`. |
| **Thin shells & Jinja text composition** | Compose shared config safely via typed serialization filters and validate rendered syntax in CI. | Shared files (`template/mise.toml.jinja`, `template/.gitignore.jinja`, `template/.env.example.jinja`, `template/.github/workflows/ci.yml.jinja`) iterate `enabled_blocks` and `{% include 'blocks/' ~ b ~ '/...' ignore missing %}`. `extensions/fmt.py` provides `indent_block`, `toml_value`, `json_doc`, `yaml_list`, `job_ids`. `tests/integration/test_render_structure.py:73-90` parses every TOML, YAML, and JSON file. | **None** | Preserves hand-editable files and Git 3-way merges (`copier update`) while catching formatting bugs in integration tests. |
| **Unified block identity across plumbing** | One canonical identifier drives tasks, filters, labels, ownership, and commit scopes. | `template/.config/blocks.toml.jinja` resolves enabled blocks to `.config/blocks.toml`, which `template/.mise/tasks/repo/gen.jinja:226-545` reads to generate `.github/{CODEOWNERS,renovate.json5,labeler.yml,filters.yml}`, `.github/settings.toml` labels, and `.gitignore`; `includes/ci.jinja:57` derives PR title scopes for `pr.yml`/`pr-title.yml`. | **None** | Eliminates manual list drift across 7+ GitHub/local config files. |
| **Tool-swap declarations (`swap`) & CI verification** | Single source of truth for optional tool fallbacks tested in scheduled CI. | `blocks/{core,python,node}/block.toml` declare `swap = { ... }`, and `extensions/blocks.py:506` sets a `{}` default, but **nothing** reads `swap`. `template/.github/workflows/weekly.yml.jinja:24-58` hard-codes `CORE_HOOKS=pre-commit`, `CORE_MARKDOWN=mdformat`, and `PYTHON_TYPES=mypy`, omitting `node`'s `NODE_FORMAT=prettier` (`blocks/node/env.toml.jinja:5`, `template/.mise/tasks/.../format.jinja:29`). | **Major** (`G1`) | Dead metadata misleads contributors and documentation (`T02` PRD assumed `swap` was wired); `node`'s Prettier fallback goes untested. |
| **Cross-block CI change triggers (`filters.yml` vs. `ci.when`)** | Compute transitive trigger paths in one place instead of repeating dependency lists in every job. | `template/.mise/tasks/repo/gen.jinja:396-438` already merges transitive `requires` (`_upstream()`) paths into each block's `.github/filters.yml` entry, yet `blocks/*/ci/*.yml.jinja` still pass redundant upstream blocks to `ci.when(...)` (e.g., `blocks/contract/ci/*.yml.jinja:9` passes `ci.when("contract", "api")` and `blocks/db/ci/*.yml.jinja:8` passes `ci.when("db", "api")`), while `blocks/api/ci/{functional,quality,build}.yml.jinja` omit `"db"` despite `api` having `uses = ["python", "db"]`. | **Minor** (`G6`) | Duplicated trigger logic risks drift when block edges change; `api` jobs miss `db` changes (`apps/api/src/*/db.py`). |
| **Dynamic folder resolution (`block_folders`, `paths()`, primary)** | One canonical context helper and accurate manifest defaults. | `BlocksContext` sets `block_folders` (`extensions/blocks.py:229-231`), used across templates. `BlocksExtension` also registers `paths(name)` (`extensions/blocks.py:194-204`), which **zero** templates call (though `AGENTS.md` Project Notes still tell authors to use `paths('<block>')`). Meanwhile `blocks/python/block.toml:8` declares `folder = "packages/{name}"` with root-only `paths`, causing `docs/.scripts/generator_macros.py:103` to render raw `packages/{name}` on the live docs site (alongside stale `"Dependabot ecosystems"` at line `106`). | **Minor** (`G4`, `G5`) | Dead helpers and stale `AGENTS.md` instructions confuse contributors; `blocks.md` reference page displays incorrect folder and tool names. |
| **Day-two block lifecycle (`template:blocks`) & Copier floor** | Atomic block add/remove via `copier update --vcs-ref :current:` pinned above known security/compatibility bugs. | `template/.mise/tasks/template/blocks.jinja:68-78` drives `copier update --vcs-ref :current:` and runs `mise run gen`, but ignores `mise run gen`'s return code (`check=False`). `copier.yml:7` sets `_min_copier_version: "9.19"` while `blocks/core/tools.toml.jinja:30` pins `9.19.1` (which fixed Git `< 2.43.1` breakage from `9.19.0`'s `GHSA-g3fv-fhjg-54xh` fix). | **Minor** (`G7`) | Ignoring `gen` failure can mask post-update drift; `9.19` floor allows `9.19.0` on older Git installs. |
| **Block authoring ergonomics** | Accurate checklist and minimal boilerplate per new block. | `docs/guides/adding-a-block.md:13` claims "Adding a block is a new folder plus a list entry", omitting required edits in `copier.yml`, `includes/ci.jinja`, `src/template_tools/matrix.py`, `template/REUSE.toml.jinja`, and `template/.mise/tasks/repo/gen.jinja`. Also, `template/.config/mise/conf.d/` maintains 15 identical 2-line conditional stub files wrapping `{% include 'blocks/<b >/tools.toml.jinja' -%}`. | **Minor** (`G8`) | Understated docs surprise contributors adding a block; explicit `conf.d` files are verbose but play cleanly with `_skip_if_exists`. |

### Ideal vs. As-Built Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

- **Strict, self-describing manifests at load time:** Each stack capability lives in one manifest (`blocks/<block>/block.toml`) validated strictly on load (allowed keys, field types, `[[swap]]` schema, `[root]` overrides, and dependency cycles), adapting the [Dev Container Features specification](https://github.com/devcontainers/spec/blob/main/docs/specs/devcontainer-features.md) model while keeping TOML 1.0.0 syntax compatible with Python 3.11+ `tomllib` alongside [`TOML 1.1.0`](https://github.com/toml-lang/toml/releases/tag/v1.1.0).
- **Decoupled structural vs. code graphs:** `requires` defines hard build prerequisites (topologically ordered with `internal = true` plumbing auto-enabled), whereas `uses` captures code and packaging imports without forcing structural coupling.
- **Thin Jinja text shells with typed format guards:** Shared files compose block fragments as plain text rather than locked programmatic synthesis (`projen`) or heavy JS AST transforms (`Nx`), relying on serialization helpers (`extensions/fmt.py`) and full-render syntax parsing to avoid the silent indentation pitfalls noted by [`carvel-dev/ytt`](https://github.com/carvel-dev/ytt/blob/develop/README.md).
- **One canonical block identifier across plumbing:** A single block name drives task namespaces, `.config/blocks.toml`, `CODEOWNERS`, [`actions/labeler` `v7.0.0`](https://github.com/actions/labeler/releases/tag/v7.0.0) PR labels, Conventional Commit scopes, dependency updater config, and transitive path filters ([`dorny/paths-filter` `v4.0.3`](https://github.com/dorny/paths-filter/releases/tag/v4.0.3)) without redundant `ci.when(...)` arguments, while `block_folders` decouples physical directory paths by `size`.
- **Zero dead metadata:** Every fallback tool declared in `[[swap]]` (`block.toml`) feeds directly into scheduled weekly CI runs (`weekly.yml`) via the standard `<block>:<verb>` task interface.
- **Safe, reversible day-two lifecycle:** Block add/remove uses [`copier update`](https://github.com/copier-org/copier/blob/v9.19.1/docs/updating.md) (`--vcs-ref :current:`) with exit-code-checked `mise run gen`, pinned above recent Copier advisories ([`copier v9.19.1`](https://github.com/copier-org/copier/releases/tag/v9.19.1): `GHSA-g3fv-fhjg-54xh`, `CVE-2026-34726`) and paired with full-SHA action pinning (`CVE-2025-30066`).

#### 2. Directory & File Structure: As-Built (Current) vs. Ideal

Conditional paths vary by `size` (`general`, `python`, `rust`, `web`, `polyglot`), `primary` (`polyglot` only), optional blocks (`enabled_blocks`), and `dependency_updater` (`renovate` | `dependabot` | `none`):

```text
As-Built Current Repo (Verified 2026-11-27 post T01-T16)
├── copier.yml                                  [implemented - G7] (_min_copier_version: "9.19.1")
├── blocks/<15 blocks>/
│   ├── block.toml                              [implemented - G1, G2] [changed by T01] ([[swap]]; web uses; [root] in python/rust/web)
│   ├── mise.toml.jinja                         [aligned]
│   ├── tools.toml.jinja                        [aligned]
│   ├── env.toml.jinja                          [aligned] (node, python)
│   └── ci/{quality,functional,integrity,build}.yml.jinja
│                                               [implemented - G6] [changed by T10] (4 stages; e2e merged into build)
├── extensions/
│   ├── blocks.py                               [implemented - G3, G5] [changed by T01] (strict schema, [root], block_folder by size; stale docstring line 9)
│   └── fmt.py                                  [aligned]
├── includes/ci.jinja                           [aligned] [changed by T09] (title_scopes, ci.when, $/ self-repo refs)
├── template/
│   ├── .config/blocks.toml.jinja               [aligned] [changed by T01] ([root] resolution)
│   ├── .config/mise/                           [changed by T01] (moved from mise.toml / .mise/)
│   │   ├── config.toml.jinja                   [aligned]
│   │   ├── conf.d/<15 explicit stubs>.jinja    [intentional divergence - G8/Q3]
│   │   └── tasks/
│   │       ├── template/blocks.jinja           [implemented - G7] (gen exit-code check)
│   │       ├── node/format.jinja               [implemented - G1] [changed by T07] (prettier bin fallback to pnpm dlx)
│   │       ├── repo/gen.jinja                  [aligned] [changed by T14] (_upstream filters, renovate or dependabot)
│   │       └── agents/gen.jinja                [aligned]
│   └── .github/workflows/
│       ├── ci.yml.jinja                        [aligned] [changed by T10] (4 stages)
│       ├── {pr,pr-title}.yml.jinja             [aligned]
│       └── weekly.yml.jinja                    [implemented - G1] [changed by T15] ([[swap]] loop, CORE_HOOKS_ALL)
├── .config/blocks.toml, AGENTS.md, .github/{CODEOWNERS,filters.yml,labeler.yml,renovate.json5,SECRETS.md}
│                                               [implemented - G5] (self-hosted; dependabot.yml when dependency_updater=dependabot)
├── docs/
│   ├── .scripts/generator_macros.py            [implemented - G4] [changed by T01] (Renovate label, single-package wording)
│   ├── guides/adding-a-block.md                [implemented - G8] (minor drift vs T01/T10/T14 stage & registration refs)
│   └── concepts/architecture/blocks-and-composition.md
│                                               [aligned] (minor T07/T14/T15 wording drift + duplicate updating.md URL)
└── tests/{unit/test_blocks.py,integration/test_{render_structure,github_files}.py,renders/test_template_lifecycle.py,snapshots/}
                                                [implemented - G3, G6] [aligned]
```

```text
Ideal Target Setup (Post-Follow-Up Parity)
├── Identical generator architecture, manifests, extensions, thin shells, workflows, and test suite
├── extensions/blocks.py                        (line 9 docstring updated from primary to size/layout)
├── docs/guides/adding-a-block.md               (4-stage CI list + current registration symbols aligned with T01/T10/T14)
└── docs/concepts/architecture/blocks-and-composition.md
                                                (deduplicated updating.md URL; aligned v6.1.3 tag, dependabot/none note, node:format fallback, CORE_HOOKS_ALL)
```

#### 3. Architecture & Execution Flows: As-Built (Current) vs. Ideal

The runtime, rendering, and CI architecture already matches the ideal target (only minor doc and docstring deltas remain).

**As-Built (Matches Ideal) — Render, Derived Plumbing, and Day-Two Lifecycle:**

```mermaid
flowchart LR
    manifest["blocks block.toml"] --> ext["extensions blocks.py"]
    ext --> shells["template thin shells"]
    ext --> resolved[".config blocks.toml"]
    shells --> rendered["Rendered Repository"]
    resolved --> gen["mise run gen"]
    gen --> plumbing["CODEOWNERS filters labeler updater AGENTS"]
    day2["mise run template:blocks"] --> copier["copier update --vcs-ref :current:"]
    copier --> rendered
    copier --> gen
```

**As-Built (Matches Ideal) — CI Change Filters and Weekly Swap Matrix:**

```mermaid
flowchart LR
    req["block.toml requires"] --> upstream["repo:gen upstream closure"]
    upstream --> filters[".github filters.yml"]
    filters --> changes["ci.yml changes job"]
    uses["block.toml uses edges"] --> ciwhen["ci fragment ci.when"]
    changes --> ciwhen
    ciwhen --> stages["ci.yml 4 stage gates"]
    swap["block.toml swap tables"] --> matrix["weekly.yml swaps matrix"]
    matrix --> swaprun["mise run swap task"]
```

**What changed from pre-task baseline:**

1. Removed dead `swap` placeholder objects and wired structured `[[swap]]` tables directly into `weekly.yml.jinja` plus Prettier fallback execution in `node:format` (`G1`).
2. Eliminated the dead `paths()` helper and stale `AGENTS.md` note (`G5`), fixed `generator_macros.py` labels (`G4`), and added `web -> wasm/contract` `uses` edges (`G2`).
3. Enforced strict manifest/cycle validation (`G3`), non-redundant `ci.when(...)` coverage checked by `test_github_files.py` (`G6`), `template:blocks` exit-code propagation + Copier `9.19.1` floor (`G7`), and complete authoring docs (`G8`), while later tasks (`T01`, `T07`, `T10`, `T14`, `T15`) consolidated `mise` paths, merged `e2e` into the 4-stage CI DAG, added `dependency_updater` (`renovate`/`dependabot`/`none`), and expanded `weekly.yml` swap checks.

#### 4. Files, Ownership & Flow Support Matrix (Verified on Disk)

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Live Status vs. Ideal | Gap / Task Ref |
| :--- | :--- | :--- | :--- | :--- |
| `blocks/*/block.toml` (`15` files) | Block-fragment (`blocks/<block>/`) | Manifest schema load, DAG sort, `[root]` paths, `[[swap]]`, `uses` graph; enforced by `tests/unit/test_blocks.py` | Matches Ideal | `G1`, `G2`, `T01` |
| `extensions/blocks.py` & `extensions/fmt.py` | Generator-only (`extensions/`) | `load_blocks()`, `order_blocks()`, `block_folder(name, size)`, YAML/TOML/JSON filters; enforced by `test_blocks.py`, `test_render_structure.py` | Drift Detected *(docstring line 9)* | `G3`, `G5`, `T01` |
| `template/.config/blocks.toml.jinja` & `.config/blocks.toml` | Template-managed -> Derived (`mise run self`) | Input to `repo:gen` & `agents:gen`; enforced by `mise run self --check`, `mise run gen --check` | Matches Ideal | `T01` |
| `template/.config/mise/config.toml.jinja` & `blocks/*/mise.toml.jinja` | Template-managed + Block-fragment | Root `<verb>` fan-out & `[env]` swaps; enforced by `test_render_structure.py`, `mise run check` | Matches Ideal | `T07` |
| `template/.config/mise/conf.d/*.jinja` (`15` files) & `.config/mise/conf.d/*.toml` | Seed-once (`_skip_if_exists`) | Per-block tool pins handed off to Renovate/Dependabot after render; enforced by `test_render_structure.py` | Intentional Divergence *(kept explicit)* | `G8`, `Q3`, `T01` |
| `template/.config/mise/tasks/template/blocks.jinja` | Template-managed | Day-two add/remove via `copier update` + exit-code-checked `gen`; enforced by `test_template_lifecycle.py` | Matches Ideal | `G7`, `T01` |
| `template/.config/mise/tasks/repo/gen.jinja` & `.github/{filters,labeler,CODEOWNERS,renovate,SECRETS}*` | Template-managed -> Derived (`mise run gen`) | Transitive `_upstream()` filters, labels, owners, updater config; enforced by `mise run gen --check`, `test_github_files.py` | Matches Ideal | `G6`, `T01`, `T14` |
| `template/.github/workflows/{ci,pr,pr-title,weekly}.yml.jinja`, `includes/ci.jinja`, `blocks/*/ci/*.yml.jinja` | Template-managed + Block-fragment | 4-stage CI DAG (`ci.when`), PR scopes (`title_scopes`), weekly `[[swap]]` matrix; enforced by `test_github_files.py`, `core:lint` | Matches Ideal | `G1`, `G6`, `T09`, `T10`, `T15` |
| `copier.yml` (`_min_copier_version: "9.19.1"`) & `pyproject.toml` | Generator-only / Project-owned | Safe Copier floor (`GHSA-g3fv-fhjg-54xh` + Git `< 2.43.1` fix); enforced by `test_blocks.py`, `python:lint` | Matches Ideal | `G7` |
| `docs/.scripts/generator_macros.py` & `docs/reference/blocks.md` | Generator-only / Derived (`docs:build`) | Live Block Catalog site table (`Renovate ecosystems`, `Uses`, `Internal`, single-package folders); enforced by `docs:links`, `docs:prose` | Matches Ideal | `G4`, `T01` |
| `docs/guides/adding-a-block.md` | Project-owned | Contributor onboarding checklist for new blocks; enforced by `docs:prose`, `core:lint` | Drift Detected *(5 vs 4 CI stages; symbol refs)* | `G8`, `T01`, `T10`, `T14` |
| `docs/concepts/architecture/blocks-and-composition.md` | Project-owned (`concepts/`) | Stage D architecture essay; enforced by `core:lint`, `docs:prose`, `docs:links` | Drift Detected *(duplicate URL; `T07`/`T14`/`T15` details)* | `T02`, `T07`, `T14`, `T15` |

#### 5. Adoption Summary & Remaining Delta for `markurtz/template`

- **Adopted in Stage C (`G1`–`G8`):** Wired structured `[[swap]]` tables from `block.toml` into `weekly.yml.jinja` with Prettier support in `node:format` (`G1`); added `uses = ["wasm", "contract"]` to `blocks/web/block.toml` (`G2`); enforced strict manifest allowlists/types and cycle tests in `extensions/blocks.py` and `tests/unit/test_blocks.py` (`G3`); fixed `generator_macros.py` (`Renovate ecosystems`, `Uses`/`Internal`, folder labels) (`G4`); removed dead `paths()` helper and updated `AGENTS.md` (`G5`); pruned redundant `requires` arguments from `ci.when(...)`, added `db` to `api`, and enforced parity via `test_github_files.py` (`G6`); propagated `mise run gen` failures in `template:blocks` and bumped Copier floor to `9.19.1` (`G7`); and documented cross-cutting block registration points in `docs/guides/adding-a-block.md` (`G8`).
- **Intentionally kept as-is:** Retained all `15` explicit `template/.config/mise/conf.d/*.jinja` stubs for transparent `_skip_if_exists` diffs (`Q3`); kept thin Jinja text shells + `extensions/fmt.py` + parse tests instead of locked programmatic synthesis (`projen`), JS AST transforms (`Nx`), or config-only engines (`ytt`/`CUE`) so downstream `copier update` three-way Git merges stay clean; kept TOML 1.0.0 manifest compatibility and bash 3.2 task portability.
- **Remaining delta (minor follow-ups only):** Six small documentation and docstring updates surfaced by post-`T01`–`T16` cross-task evolution and a duplicate `updating.md` link in `blocks-and-composition.md` — enumerated in the Post-Completion Verification Audit below for sign-off.

---

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write `docs/concepts/architecture/blocks-and-composition.md` until the reconciliation decisions below are approved.

### Disposition per Gap

| Gap | Summary | Proposed Path Forward | Disposition | Supporting Stage A Source | Cost to Change *(Files / Snapshots / Migration)* | Cost to Leave | Protected Paths Touched |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **G1** | `swap` in `block.toml` is unread dead metadata; `weekly.yml.jinja` hard-codes 3 swaps and omits `node` (`oxfmt`/`prettier`). | **Option A (Recommended):** Replace `swap = { ... }` with structured `[[swap]]` entries (`default`, `fallback`, `env`, `task`) read by `weekly.yml.jinja` (or **Option B:** remove `swap` from all 15 `block.toml` files and `blocks.py` if swaps stay manual in `env.toml.jinja` + `weekly.yml.jinja`). *(See Open Question 1.)* | `Adopt (Change System)` | Single-source capability principle (Stage A); `blocks/*/block.toml`, `weekly.yml.jinja` | `blocks/*/block.toml`, `extensions/blocks.py`, `template/.github/workflows/weekly.yml.jinja`, `tests/unit/test_blocks.py`; refreshes `tests/snapshots/` (`weekly.yml`); no downstream migration needed. | Dead schema field misleads readers and leaves `NODE_FORMAT=prettier` untested. | **Yes:** `template/.github/workflows/weekly.yml.jinja` (renders `.github/workflows/weekly.yml`), `blocks/*/block.toml`. |
| **G2** | `blocks/web/block.toml` omits `uses` edges to `wasm` and `contract`. | Add `uses = ["wasm", "contract"]` to `blocks/web/block.toml` so `.config/blocks.toml` and `agents:gen` Mermaid package graph reflect the real polyglot dependency edges. | `Adopt (Change System)` | Single-source capability graph (`agents:gen` / `polyglot.md`) | `blocks/web/block.toml` + `mise run snapshots` (`polyglot/.config/blocks.toml`, `polyglot/DEVELOPING.md`); no migration needed. | `DEVELOPING.md`'s package graph in polyglot repos hides `web -> wasm` and `web -> contract`. | No (only `blocks/web/block.toml` + snapshots). |
| **G3** | `load_blocks()` lacks unknown-key and field-type validation; `test_blocks.py` lacks a cycle-detection test. | Validate allowed keys and field types in `extensions/blocks.py:load_blocks()` and add cycle-detection + unknown-key tests in `tests/unit/test_blocks.py`. | `Adopt (Change System)` | Dev Container Features schema/cycle specification | 2 files (`extensions/blocks.py`, `tests/unit/test_blocks.py`); zero snapshot churn; no migration needed. | Misspelled keys in `block.toml` silently pass CI; cycle regression untested. | No. |
| **G4** | `docs/.scripts/generator_macros.py` prints stale `"Dependabot ecosystems"` and raw `packages/{name}` folder. | Update label to `"Renovate ecosystems"` in `docs/.scripts/generator_macros.py:106` and show root/polyglot folders cleanly in `block_catalog()`. | `Adopt (Change System)` | Self-hosted Renovate (`repo/gen.jinja`); `docs/reference/blocks.md` | 1 file (`docs/.scripts/generator_macros.py`); zero snapshot churn; no migration needed. | Published `Reference -> Blocks` page displays wrong tool name and broken `{name}` placeholder. | No. |
| **G5** | Unused `paths()` Jinja global (`extensions/blocks.py:194-204`), stale `AGENTS.md` Project Note, and `blocks/python/block.toml:8` `folder = "packages/{name}"` mismatch. | Remove unused `paths` global from `extensions/blocks.py`, update `AGENTS.md` Project Notes to cite `block_folders` only, and align `blocks/python/block.toml:8` to `folder = "."` (or update `block_catalog()` if non-root Python is planned). | `Adopt (Change System)` | Dead-code elimination & doc-to-code parity | 3 files (`extensions/blocks.py`, `AGENTS.md`, `blocks/python/block.toml`) + `tests/unit/test_blocks.py` / `tests/snapshots/` (`blocks.toml` if `folder` changes; currently `python` is rooted so `.config/blocks.toml` already renders `"."`). | Contributors follow stale `paths('<block>')` guidance in `AGENTS.md`. | **Yes:** `AGENTS.md` (`.config/agents.toml` keep-notes / `AGENTS.md` protected path). |
| **G6** | Duplicated cross-block triggers between `filters.yml` (`_upstream()`) and `ci.when(...)` in `blocks/*/ci/*.yml.jinja`; `api` omits `db`. | **Option A (Recommended):** Prune redundant `requires`-covered arguments from `ci.when(...)` so `filters.yml` owns `requires` propagation and `ci.when(...)` declares only non-`requires` / `uses` triggers (adding `"db"` to `api`), plus add a consistency test in `tests/integration/test_github_files.py`. *(See Open Question 2.)* | `Adopt (Change System)` | Single-source dependency graph (`filters.yml` + `ci.when`) | `blocks/*/ci/*.yml.jinja`, `tests/integration/test_github_files.py`, + `tests/snapshots/` (`ci.yml`); no migration needed. | Dual maintenance of trigger lists; `api` CI skips `db.py` changes unless `shared` changes. | **Yes:** `blocks/*/ci/*.yml.jinja` renders `.github/workflows/ci.yml`. |
| **G7** | `template:blocks` ignores `mise run gen` exit code; `copier.yml` sets `_min_copier_version: "9.19"` instead of `"9.19.1"`. | Check `mise run gen` return code in `template/.mise/tasks/template/blocks.jinja:77`; bump `_min_copier_version: "9.19.1"` in `copier.yml:7` (matching `blocks/core/tools.toml.jinja:30`). | `Adopt (Change System)` | [`copier v9.19.1`](https://github.com/copier-org/copier/releases/tag/v9.19.1) (`GHSA-g3fv-fhjg-54xh` + Git `< 2.43.1` fix) | 2 files (`copier.yml`, `template/.mise/tasks/template/blocks.jinja`) + `mise run self` + `tests/snapshots/` (`blocks` task); no migration needed. | `template:blocks` exits 0 even if `gen` fails; Copier `9.19.0` breaks on Git `< 2.43.1`. | **Yes:** `template/.mise/tasks/template/blocks.jinja` renders `.mise/tasks/template/blocks`. |
| **G8** | `docs/guides/adding-a-block.md` understates cross-cutting touchpoints; 15 `conf.d/*.toml.jinja` stubs are repetitive. | Update `docs/guides/adding-a-block.md` to document all cross-cutting registration points (`copier.yml`, `includes/ci.jinja`, `matrix.py`, `REUSE.toml.jinja`, `repo/gen.jinja`). Keep the 15 explicit `conf.d` files for `_skip_if_exists` clarity. *(See Open Question 3.)* | `Adopt (Docs)` / `Keep (conf.d stubs)` | Copier [`creating.md`](https://github.com/copier-org/copier/blob/v9.19.1/docs/creating.md) (`yield`) vs. [`configuring.md`](https://github.com/copier-org/copier/blob/v9.19.1/docs/configuring.md) (`_skip_if_exists`) | 1 file (`docs/guides/adding-a-block.md`); zero snapshot churn; no migration needed. | Contributors miss `matrix.py` / `includes/ci.jinja` / `REUSE.toml` when adding blocks. | No. |

### Planned Stage C System Changes

*(Applies only after maintainer sign-off on `G1`–`G8` and Open Questions `1`–`3`.)*

- [x] **Protected (`blocks/*/block.toml`, `template/.github/workflows/weekly.yml.jinja`):** Implement approved `G1` disposition (structured `[[swap]]` driving `weekly.yml.jinja`, `swap = {}` removed from 12 manifests, `pnpm dlx prettier` in `node:format`) and update `tests/unit/test_blocks.py`.
- [x] `blocks/web/block.toml`: Add `uses = ["wasm", "contract"]` (`G2`).
- [x] `extensions/blocks.py` & `tests/unit/test_blocks.py`: Enforce allowed-key and field-type validation in `load_blocks()`, add cycle-detection unit test (`G3`), and remove unused `paths()` global (`G5`).
- [x] `docs/.scripts/generator_macros.py`: Replace `"Dependabot ecosystems"` with `"Renovate ecosystems"`, add `Uses`/`Internal` rows, and fix `{name}` display in `block_catalog()` (`G4`).
- [x] **Protected (`AGENTS.md`)** & `blocks/python/block.toml`: Replace `paths('<block>')` reference in `AGENTS.md` Project Notes with `block_folders` (`G5`; note `T01` subsequently introduced `packages/python` + `[root]` on `blocks/python/block.toml`).
- [x] **Protected (renders `.github/workflows/ci.yml`):** Update `blocks/*/ci/*.yml.jinja` (`ci.when(...)`) per approved `G6` disposition and add integration assertion in `tests/integration/test_github_files.py`.
- [x] **Protected (`template/.config/mise/tasks/template/blocks.jinja`)** & `copier.yml` / `pyproject.toml`: Propagate `mise run gen` non-zero exit code in `template:blocks` and bump `_min_copier_version: "9.19.1"` (`G7`).
- [x] `docs/guides/adding-a-block.md`: List all cross-cutting block registration files (`G8`).
- [x] Propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`.
- [x] Pass `mise run self --check`, `mise run gen --check`, `mise run python:lint`, `mise run python:types`, `mise run python:test-unit`, and T02-scoped `tests/integration` (`test_self_hosting.py`, `test_docs_site.py`, `test_github_files.py -k "not python-agents and not test_actions_are_pinned"`).

### Open Questions for Maintainer Review

1. **Q1 (`G1` — `swap` metadata & Prettier in `weekly.yml`):** Should we promote `swap` in `block.toml` to structured `[[swap]]` tables (`default`, `fallback`, `env`, `task`) so `weekly.yml.jinja` generates its matrix from `block.toml`—and if so, should `node`'s `NODE_FORMAT=prettier` swap run in `weekly.yml` via `pnpm dlx prettier` (since `prettier` isn't in `package.json`)—or should we delete the dead `swap` field from all 15 `block.toml` files and keep swaps in `env.toml.jinja` + `weekly.yml.jinja`?
   - **Recommendation:** Delete the dead `swap` field from `block.toml` if `NODE_FORMAT=prettier` is intentionally manual (`env.toml.jinja` already documents it); otherwise convert to `[[swap]]` and run `prettier` via `pnpm dlx` in `weekly.yml` so every declared swap is actually tested.
2. **Q2 (`G6` — `ci.when(...)` vs. `filters.yml`):** Should we prune redundant `requires`-covered arguments from `ci.when(...)` in `blocks/*/ci/*.yml.jinja` (relying on `filters.yml`'s `_upstream()` for `requires` and reserving `ci.when(...)` for non-`requires` / `uses` triggers like `oci`->`python` and `api`->`db`), or keep all upstream block names repeated explicitly at every `ci.when(...)` call site and enforce parity with a test?
   - **Recommendation:** Prune redundant `requires`-covered arguments from `ci.when(...)` (keeping `uses` and cross-cutting triggers like `oci`->`python` and `api`->`db`), and add an integration test verifying `ci.when` + `filters.yml` cover every `requires` and `uses` edge.
3. **Q3 (`G8` — `template/.config/mise/conf.d/` stubs):** Should we keep the 15 explicit `template/.config/mise/conf.d/{% if '<block>' in enabled_blocks %}<block>.toml{% endif %}.jinja` files, or collapse them into one `{% yield %}` path loop?
   - **Recommendation:** Keep the 15 explicit files. Because `.config/mise/conf.d/*.toml` is in `_skip_if_exists`, explicit per-block files make template diffs transparent and avoid edge cases in `{% yield %}` during `copier update` and `template:blocks`.

### Sign-Off Record

- **Decision Status:** `Approved` *(`Pending` | `Approved` | `Changes Requested`)*
- **Approved By:** `Mark Kurtz (maintainer)`
- **Date:** `2026-11-25`
- **Notes:** `Approved G1 (Option A: structured [[swap]] driving weekly.yml.jinja + pnpm dlx prettier, zero dead metadata), G2–G8, and Q1–Q3 recommendations. Repo is unreleased, so no migration, backwards-compatibility, or breaking-change pathways are needed.`

---

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:** Uncommitted on `main` (per workspace boundary on dirty preflight tree); changes applied across `blocks/*/block.toml`, `blocks/{api,contract,db,desktop,notebooks}/ci/*.yml.jinja`, `blocks/node/env.toml.jinja`, `extensions/blocks.py`, `template/.github/workflows/weekly.yml.jinja`, `template/.config/mise/tasks/{template/blocks.jinja,{% if 'node' in enabled_blocks %}node{% endif %}/format.jinja}`, `copier.yml`, `pyproject.toml`, `AGENTS.md`, `docs/.scripts/generator_macros.py`, `docs/guides/adding-a-block.md`, `tests/unit/test_blocks.py`, `tests/integration/{test_docs_site,test_github_files}.py`, and propagated via `mise run self`, `mise run gen`, and `mise run snapshots`.
- **Checks Run:**
  - `mise run self --check` -> Passed (`self-hosted files are current`)
  - `mise run gen --check` -> Passed
  - `mise run python:lint` -> Passed (`pyproject` valid, `ruff` all checks passed)
  - `mise run python:types` -> Passed (`ty` all checks passed)
  - `mise run python:test-unit` -> Passed (`228 passed`)
  - `uv run pytest tests/integration/test_self_hosting.py tests/integration/test_docs_site.py` -> Passed (with `not python-agents and not test_actions_are_pinned`; zero failures)
  - `uv run pytest tests/integration/test_github_files.py -k "not python-agents and not test_actions_are_pinned"` -> Passed (`1683 passed`)
  - *(Unrelated pre-existing `T01` workspace issues noted during full `tests/integration`: `$/` prefix in `includes/{ci,agents}.jinja` failing `test_actions_are_pinned*`, and duplicate `template/.github/ISSUE_TEMPLATE/{agent-task.yml.jinja,{% if 'form' in agent_intake %}agent-task.yml{% endif %}.jinja}` failing `python-agents` setup.)*

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/architecture/blocks-and-composition.md` *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, [PRD](../docs-deep-dives-prd.md) (`5 / 44` progress, `T02` marked `Done`)
- **Verification Results:**
  - [x] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`)
  - [x] `mise run format` on all `T02`-touched files, `mise run python:lint`, `mise run python:types`, `mise run python:test-unit` (`228 passed`), `mise run gen --check`, `mise run self --check`
  - [x] `mise run docs:links` (`7717 Total, 7020 OK, 0 Errors`, strict Zensical build `No issues found`) and Vale on `T02` docs (`0 errors, 0 warnings, 0 suggestions in 3 files`; full `mise run docs:prose` still reports 12 pre-existing errors in `docs/DEVELOPING.md`)
  - [x] `mise run self --check` (`self-hosted files are current`)

### Post-Completion Verification Audit & Issues Log *(Review Gate)*

*(Re-verified live against disk on `2026-11-27` after `T01`–`T16` execution.)*

#### 1. Gap & Decision Verification (`G#` / `Q#` vs. Live Repo)

| ID | Approved Decision | Live Disk Verification | Status | Notes / Cross-Task Ref |
| :--- | :--- | :--- | :--- | :--- |
| **G1** | Option A: replace dead `swap = {}` with structured `[[swap]]` driving `weekly.yml.jinja` + `prettier` support in `node:format` | `blocks/core/block.toml:27-38` (`prek`/`pre-commit`, `rumdl`/`mdformat`), `blocks/python/block.toml:63-67` (`ty`/`mypy`), and `blocks/node/block.toml:26-30` (`oxfmt`/`prettier`) define all 4 `[[swap]]` tables; zero `swap = {}` remain. `template/.github/workflows/weekly.yml.jinja:34-41` renders `block(b).swap`. `node/format.jinja:32-37` runs `prettier`. | Verified *(Modified by T07, T15)* | `T07` changed `node/format.jinja` to prefer `node_modules/.bin/prettier` (`pnpm exec`) before `pnpm dlx`; `T15` added `CORE_HOOKS_ALL: "1"` in `weekly.yml.jinja:50`. |
| **G2** | Add `uses = ["wasm", "contract"]` to `blocks/web/block.toml` | `blocks/web/block.toml:10` sets `uses = ["wasm", "contract"]`. `docs/reference/blocks.md` renders `Uses` via `generator_macros.py`. | Verified | Propagated into `.config/blocks.toml` renders. |
| **G3** | Strict key/type validation in `load_blocks()` + cycle test | `extensions/blocks.py:206-231, 559-628` enforce `ALLOWED_KEYS`, `SWAP_KEYS`, `ROOT_KEYS`, and field types; `order_blocks()` (`extensions/blocks.py:358-391`) rejects cycles. `tests/unit/test_blocks.py:41-86, 151-160` cover swaps, unknown keys/types/`[root]`, and cycles. | Verified *(Modified by T01)* | `T01` extended `ALLOWED_KEYS` with `"root"` (`ROOT_KEYS`). |
| **G4** | Fix `"Dependabot ecosystems"`, `{name}` folder display, and `Uses`/`Internal` in `generator_macros.py` | `docs/.scripts/generator_macros.py:94-115` outputs `"Renovate ecosystems"`, `Uses`, `Internal`, and `block_folder(name)`. | Verified *(Modified by T01)* | `T01` updated line 96 from `when primary` to `(`.` when single-package)`. |
| **G5** | Remove unused `paths()` global, update `AGENTS.md`, align `blocks/python/block.toml` | `extensions/blocks.py:238-270` has no `paths()` global; `AGENTS.md:123` cites `block_folders` only. | Verified *(Modified by T01)* | `T01` moved `python` to `folder = "packages/python"` + `[root]` overrides (`blocks/python/block.toml:8, 45-61`); docstring at `extensions/blocks.py:9` still says `primary`. |
| **G6** | Prune redundant `requires` from `ci.when(...)`, add `"db"` to `api`, add test | `blocks/contract/ci/*.yml.jinja:9` passes `ci.when("contract")`, `blocks/db/ci/*.yml.jinja:8-9` passes `ci.when("db")`, `blocks/api/ci/*.yml.jinja:8-11` passes `ci.when("api", "python-ext", "db")`, `blocks/desktop/ci/build.yml.jinja:9` passes `ci.when("desktop", "wasm", "contract", "api")`. Enforced by `tests/integration/test_github_files.py:187-246`. | Verified *(Modified by T10)* | `T10` merged `e2e` into `build` (`ci.yml.jinja:56`, 4 stages); `blocks/*/ci/e2e.yml.jinja` removed cleanly without leaving stale `ci.when` calls. |
| **G7** | Check `mise run gen` exit code in `template:blocks`; bump Copier floor to `"9.19.1"` | `copier.yml:7` sets `_min_copier_version: "9.19.1"`, `pyproject.toml:57` sets `"copier>=9.19.1"`, and `template/.config/mise/tasks/template/blocks.jinja:77` returns `gen`'s return code. | Verified *(Moved by T01)* | Task moved from `template/.mise/` to `template/.config/mise/`. |
| **G8** | Document all block registration points in `docs/guides/adding-a-block.md` | `docs/guides/adding-a-block.md:13-27` lists `block.toml`, fragments, `template/`, `extensions/blocks.py`, `copier.yml`, `includes/ci.jinja`, `REUSE.toml.jinja`, `repo/gen.jinja`, `matrix.py`, and tests. | Drifted *(vs `T01`, `T10`, `T14`)* | Line 17 still lists `e2e` (5th stage removed in `T10`); line 20 still cites `primary` vs `size` context; line 23 only names `RENOVATE_MANAGERS`. |
| **Q1** | Structured `[[swap]]` -> `weekly.yml.jinja` + Prettier (Option A) | Same as `G1` above; zero dead metadata remains. | Verified *(Modified by T07, T15)* | Also covered by `test_weekly_swaps_match_block_metadata` (`test_github_files.py:248-267`). |
| **Q2** | Prune redundant `requires` from `ci.when(...)` + enforce via test | Same as `G6` above. | Verified *(Modified by T10)* | All 38 `ci.when(...)` sites checked on disk. |
| **Q3** | Keep 15 explicit `template/.config/mise/conf.d/*.jinja` stubs | All 15 files (`core.toml.jinja` + 14 conditional `<block>.toml.jinja` stubs) present in `template/.config/mise/conf.d/`. | Verified *(Moved by T01)* | Moved from `template/.mise/conf.d/` to `template/.config/mise/conf.d/`. |

#### 2. Concept Doc Alignment Check (`docs/concepts/architecture/blocks-and-composition.md`)

- **Portable Markdown, Nav & Lint (`Verified`):** Zero `<!-- TEMPLATE:` markers, zero `!!!`/`???`/`===`/`# (N)!` syntax, core `flowchart LR` Mermaid at lines 39–47 uses plain quoted labels and `-->` edges without `<br/>` or parentheses, wired in `zensical.toml:52` and `docs/concepts/index.md:21`, and passes `mise run format --check`, `mise run core:lint`, and `mise run docs:prose` (`0` Vale errors in 62 files on `2026-11-27`).
- **Four Live Discrepancies Found in `blocks-and-composition.md`:**
  1. **Duplicate external destination URL:** Line 85 (`[copier update](https://github.com/copier-org/copier/blob/v9.19.1/docs/updating.md)`) and line 118 (`[Copier Updating Guide](https://github.com/copier-org/copier/blob/v9.19.1/docs/updating.md)`) link to the exact same URL on the same page.
  2. **Pinned action version mismatch (line 79):** Prose links [`amannn/action-semantic-pull-request` `v6.1.4`](https://github.com/amannn/action-semantic-pull-request/releases/tag/v6.1.4), whereas `includes/ci.jinja:18` pins `v6.1.3` (`c5e23b7e584519ee15caa684cf60d056aa9f035f # v6.1.3`).
  3. **Missing `T14` `dependency_updater` selector (line 78):** Lists `.github/renovate.json5` unconditionally from `repo:gen`, omitting `dependency_updater` switching to `.github/dependabot.yml` or `"none"` (`template/.config/mise/tasks/repo/gen.jinja:228-231`).
  4. **Outdated `node:format` Prettier & `weekly.yml` swap env details (line 87):** States `prettier` runs via `pnpm dlx prettier`, whereas `T07` updated `template/.config/mise/tasks/{% if 'node' in enabled_blocks %}node{% endif %}/format.jinja:32-37` to prefer `node_modules/.bin/prettier` (`pnpm exec`) and fall back to `pnpm dlx`; `T15` also added `CORE_HOOKS_ALL: "1"` in `weekly.yml.jinja:50`.

#### 3. Cross-Task Changes, Regressions & Issues Surfaced

- **`T01` (`repo-structure`) path & layout shifts:** Moved `template/mise.toml.jinja` and `template/.mise/` into `template/.config/mise/`, replaced `primary`-based folder resolution with `size` + `IMPLEMENTED_PRIMARIES` + `[root]` tables in `blocks/{python,rust,web}/block.toml`, and left a minor stale docstring (`for the repo's primary`) at `extensions/blocks.py:9`.
- **`T10` (`ci-pipeline-and-pr-checks`) 4-stage CI consolidation:** Merged `e2e` into `build` (`template/.github/workflows/ci.yml.jinja:56`, removing `blocks/*/ci/e2e.yml.jinja`), leaving `docs/guides/adding-a-block.md:17` referencing 5 stages (`quality, functional, integrity, build, e2e`).
- **`T14` & `T15` workflow updates:** `T14` made `repo:gen` emit `.github/renovate.json5` or `.github/dependabot.yml` based on `dependency_updater`; `T15` added `CORE_HOOKS_ALL: "1"` in `weekly.yml.jinja:50`.
- **Resolution of prior `2026-11-25` Stage C notes:**
  - `$/` self-repository references (`includes/ci.jinja:179, 351`, `template/.github/workflows/pr.yml.jinja:150`) were confirmed as an intentional `T09` hardening measure and are now accepted in `tests/integration/test_github_files.py:470-472`.
  - The duplicate `template/.github/ISSUE_TEMPLATE/agent-task.yml.jinja` file is gone; only `{% if 'form' in agent_intake %}agent-task.yml{% endif %}.jinja` remains.
- **Live check run (`2026-11-27`):** `mise run self --check` passed (`self-hosted files are current`), `mise run gen --check` passed, `mise run format --check` passed on `plans/research/02-blocks-and-composition.md` and `docs/concepts/architecture/blocks-and-composition.md`, `mise run core:lint` passed (`rumdl` 138 files, offline `lychee` 668 OK / 0 Errors), `mise run docs:prose` passed (`0 errors, 0 warnings, 0 suggestions in 62 files`), `mise run python:test-unit` passed (`243 passed in 49.99s`), and `uv run pytest tests/integration/test_github_files.py -k "test_ci_when_avoids_redundant_requires_and_covers_uses or test_weekly_swaps_match_block_metadata or test_actions_are_pinned_and_allowed"` passed (`183 passed in 270.82s`). Running `mise run docs:links` hit a transient `zensical build --clean --strict` panic removing `.cache/` (`Directory not empty` from concurrent docs-build activity on this shared worktree), so live HTML link re-verification remains unconfirmed until rerun cleanly.

#### 4. Proposed Follow-Up Fixes *(Pending Verification Sign-Off)*

**Stage C — System / Code / Guide Fixes:**

1. `extensions/blocks.py:9`: Update the module docstring from `for the repo's primary` to `for the repo's size and layout` to match `block_folder(name, size)`.
2. `docs/guides/adding-a-block.md:17, 20, 23`: Remove `e2e` from the CI stage list (`quality, functional, integrity, build`), and update registration wording on lines 20–23 to reflect `SIZE_REQUIRED` and `dependabot` alongside `RENOVATE_MANAGERS`.

**Stage D — Concept Doc Updates (`docs/concepts/architecture/blocks-and-composition.md`):**

3. Deduplicate the `copier` `updating.md` destination URL across lines 85 and 118 (keep the inline link at line 85 or the See Also link at line 118, not both).
4. Line 79: Align the `amannn/action-semantic-pull-request` link tag with the live pin in `includes/ci.jinja:18` (`v6.1.3`, or update `ci.jinja` if `v6.1.4` was intended).
5. Line 78: Note that `repo:gen` renders `.github/renovate.json5` or `.github/dependabot.yml` (or skips updater config when `dependency_updater = "none"`) per `T14`.
6. Line 87: Note that `node:format` uses `node_modules/.bin/prettier` first via `pnpm exec` and falls back to `pnpm dlx prettier` (`T07`), and that `weekly.yml.jinja:50` sets `CORE_HOOKS_ALL: "1"` (`T15`).

#### 5. Verification Sign-Off Record

- **Verification Status:** `Follow-Up Completed`
- **Reviewer:** `Mark Kurtz (maintainer)`
- **Date:** `2026-11-27`
- **Notes:** `Locked D1.1–D4.4 = A, SETTLED_OVERRIDES: none, plus maintainer direction to emphasize the general architectural approach and rationale for newcomers in docs/concepts/architecture/blocks-and-composition.md. Applied approved Stage C/D edits across extensions/blocks.py, docs/guides/adding-a-block.md, and docs/concepts/architecture/blocks-and-composition.md.`

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
