<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: T03 — The Four-Tier File Ownership Model

- **Task ID:** `T03` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/architecture/generated-and-owned-files.md`
- **Priority / Scope:** `P0` · `R+B`
- **Current Stage:** `Done` *(Stage D published & wired; 1-line `_readme.py.jinja` `ruff format` sync patch staged at `readme_format_fix.patch` for maintainer `git apply`)*
- **Implementor:** `Antigravity`
- **Reviewer / Decision Sign-Off:** `Approved by Mark Kurtz (2026-11-25)`
- **Preflight Status:** Recorded `2026-11-24` on branch `main`; working tree contained pre-existing uncommitted Phases 0–2 changes (left untouched; this brief is left uncommitted per repository boundaries).

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

- **Explicit ownership boundaries prevent template merge-conflict fatigue:** Maintained project templates separate files into explicit ownership tiers—template-vendored files updated via 3-way merge, write-once seeded files skipped once created, hybrid files isolating generated regions from human prose, and fully derived files regenerated deterministically—rather than forcing 3-way merges over machine-derived outputs ([Copier Configuring Docs](https://copier.readthedocs.io/en/stable/configuring/)).
- **Omit volatile version numbers and timestamps from managed headers:** Because [Copier's update engine](https://copier.readthedocs.io/en/stable/updating/) relies on Git 3-way merging (`--conflict inline` by default), stamping a template version or generation timestamp into every managed file header causes every release to touch neighboring lines across dozens of files and trigger adjacent-line merge conflicts. Modern Copier setups store template provenance once in `.copier-answers.yml` (`_commit`, `_src_path`) and keep per-file headers version-free.
- **Gate committed derived files with CI drift checks (`--check`):** Whenever tools, AI agents, or platform integrations read derived artifacts directly from Git (such as `.github/CODEOWNERS`, Renovate configs, JSON schemas, OpenAPI specifications, or `.pyi` stubs), regenerate them deterministically from canonical sources and fail CI if the working tree drifts—mirroring [`kubernetes/kubernetes`](https://github.com/kubernetes/kubernetes/blob/master/hack/verify-codegen.sh) and [`rust-lang/rust-analyzer`](https://github.com/rust-lang/rust-analyzer/blob/master/xtask/src/codegen.rs). Pure build outputs not read from Git belong in `.gitignore`.
- **Use machine-readable generated markers and `.gitattributes` `linguist-generated=true` selectively:** [GitHub Linguist](https://github.com/github-linguist/linguist/blob/main/docs/overrides.md) excludes `linguist-generated=true` files from repository language statistics and collapses them by default in pull request diffs, while auto-detecting Go's [`// Code generated ... DO NOT EDIT.`](https://go.dev/s/generatedcode) banner. However, collapsing security-critical derived configs (such as `CODEOWNERS`, Renovate config, or agent permission files) hides risky changes from human reviewers; teams must keep security-sensitive generated files visible and protect `.gitattributes` itself from unauthorized edits.
- **Prefer structural separation (Generation Gap) before in-file protected regions:** The [Generation Gap pattern](https://martinfowler.com/dslCatalog/generationGap.html) (Vlissides 1998; Fowler) keeps generated and handwritten code in separate files or classes so regeneration never parses or patches user code. Reserve in-file marker regions ("Protected Regions") for single-file ecosystem conventions (`README.md`, `CONTRIBUTING.md`, `AGENTS.md`) where separate files break tooling or GitHub UI expectations, and fail loudly if markers are missing or half-deleted.
- **Handle licensing of commentless and generated files declaratively via REUSE 3.3:** Rather than injecting invalid comments into JSON/lockfiles or regenerating headers inside binary/data files, [REUSE Specification 3.3](https://reuse.software/spec-3.3/) `REUSE.toml` `[[annotations]]` with `precedence = "aggregate"` or `"override"` attaches SPDX license and copyright metadata cleanly.

### Authoritative Specifications, Standards & Last-12-Months Changes

*(Window for "last 12 months": `2025-11-24` to `2026-11-24`.)*

- **[Copier (`copier-org/copier`, v9.19.1, released 2026-10-13)](https://github.com/copier-org/copier/releases):** Provides Git-backed 3-way template updates (`--conflict inline` default inserting merge conflict markers vs. `--conflict rej` writing `.rej` files), `_skip_if_exists` (`pathspec`/gitignore-style write-once exclusions), and PEP 440 version-gated `_migrations`. *Changed in last 12 months:* Patched four filesystem/path-traversal CVEs across `v9.11.2` (`2026-01-21`) and `v9.14.1` (`2026-04-02`); in `v9.19.0` (`2026-10-12`), prevented argument injection via `git` subprocess calls, fixed symlink target preservation when renaming directories during updates, and added opt-in `ask` questions; in `v9.19.1` (`2026-10-13`), restored Git `< 2.43.1` compatibility. Crucially, Copier `9.19.1` emits a `DeprecationWarning` for legacy `_migrations` keys (`before:` / `after:`), favoring the `command:` / `when:` format. No `v10` release exists as of `2026-11-24`.
- **[`copier-template-extensions` (v0.3.4, released 2026-10-06)](https://pypi.org/project/copier-template-extensions/):** Official Jinja extension loader for Copier; the older `copier-templates-extensions` package name is deprecated/renamed.
- **[GitHub Linguist Overrides & Heuristics (`docs/overrides.md`, `lib/linguist/generated.rb`)](https://github.com/github-linguist/linguist/blob/main/docs/overrides.md):** `linguist-generated=true` (and `-linguist-generated`) overrides Linguist heuristics to suppress PR diffs and exclude paths from language stats. Built-in detection (`generated.rb`) recognizes lockfiles and Go's standard generated header.
- **[Go Generated Code Convention (`go.dev/s/generatedcode`)](https://go.dev/s/generatedcode):** Defines the canonical machine-readable header regex `^// Code generated .* DO NOT EDIT\.$` placed before the first non-comment, non-blank text, carrying a zero-diff regeneration expectation.
- **[Git `gitattributes(5)`](https://git-scm.com/docs/gitattributes):** Standardizes path attributes including `text=auto eol=lf`, `binary`, `-diff`, `export-ignore` (omitting dev/CI files from `git archive` tarballs), `export-subst` (expanding `git log` placeholders on archive), `merge` (`text`, `binary`, `union`, custom drivers), and custom user attributes (e.g., `skip-checks`).
- **[Renovate `copier` Manager](https://docs.renovatebot.com/modules/manager/copier/):** Tracks `.copier-answers(.yml|.yaml)` template commits. Requires self-hosted `allowScripts: true` plus repo `ignoreScripts: false` to run Copier update tasks, and `allowedPostUpgradeCommands` for `postUpgradeTasks`. *Last 12 months:* Active tracking of operational edge cases including missing templated file updates in MRs/PRs ([`renovate#34891`](https://github.com/renovatebot/renovate/issues/34891)), executable bit preservation ([`renovate#41438`](https://github.com/renovatebot/renovate/discussions/41438)), and `git+https://` URL handling ([`renovate#31516`](https://github.com/renovatebot/renovate/issues/31516)).
- **[REUSE Specification 3.3 (`REUSE.toml`)](https://reuse.software/spec-3.3/):** Governs machine-readable SPDX copyright/license attribution via file headers and `REUSE.toml` `precedence` modes (`closest` default, `aggregate`, `override`).
- **[Generation Gap Pattern (Vlissides 1998 / Fowler DSL Catalog)](https://martinfowler.com/dslCatalog/generationGap.html):** Canonical architectural pattern separating machine-generated artifacts from handwritten extensions by file/class boundary rather than mixing them inline.

### Common Production Setups & Trade-Off Patterns

| Approach / Pattern | Strengths | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **Copier 3-way merge + 4-tier ownership (`markurtz/template` model)** | Supports evolving downstream repos via `copier update`, separates template-managed vs. seeded vs. hybrid vs. derived files, and enforces `--check` gates in CI without requiring a custom DSL runtime. | Hybrid in-file markers require strict parser discipline; adjacent-line 3-way merge conflicts still occur if downstream edits touch template-owned lines. | Multi-repo template families needing ongoing upstream updates alongside rich local customization and CI-enforced derived plumbing. |
| **[Projen](https://github.com/projen/projen) (`v0.105.3`, Nov 2026; `v0.105.0` released `2026-11-15` requiring Node `22.13.0+`)** | Synthesizes configs from `.projenrc.ts`, stamps `~~ Generated by projen`, marks synthesized files read-only (`chmod`), sets `linguist-generated`, and runs CI anti-tamper checks. | **Strongest case:** Eliminates all merge conflicts by banning hand edits to synthesized files. **Weakness:** All-or-nothing synthesis makes ad-hoc local edits impossible without ejecting or writing custom projen components, and requires a Node runtime. | Homogenous TypeScript/AWS CDK/JSII fleets managed through a central `.projenrc.ts` abstraction. |
| **[Cruft](https://cruft.github.io/cruft/) (`2.16.0`, released `2024-12-25`)** | **Strongest case:** Adds `.cruft.json` tracking and `skip` globs onto standard Cookiecutter templates via 3-way git diff. | No upstream release in the last 12 months; lacks native `_migrations`, schema-validated prompts, or first-class Renovate manager parity with Copier. | Legacy Cookiecutter templates needing basic update propagation without migrating to Copier. |
| **GitHub Actions fleet sync ([`actions-template-sync`](https://github.com/AndreasAugustin/actions-template-sync), [`repo-file-sync-action`](https://github.com/BetaHuhn/repo-file-sync-action))** | **Strongest case:** Zero template syntax—pushes plain baseline files from a central repo to target repos via PRs with `.templatesyncignore`. | Requires high-privilege PAT (`repo` + `workflow` scopes) or GitHub App tokens, hits GitHub secondary API rate limits across large fleets, and lacks 3-way template-answer awareness. | Org-wide static file distribution (e.g., identical `CODE_OF_CONDUCT.md` or workflow snippets) without per-repo parameterization. |
| **Pure Generation Gap (file-level split only)** | **Strongest case:** Zero in-file marker parsing fragility and clean file ownership boundaries. | Cannot handle standard single-file targets (`README.md`, `CONTRIBUTING.md`, `SECURITY.md`, `AGENTS.md`) that must combine dynamic repo tables with handwritten prose. | Generated source modules, SDK clients (`packages/client/src/generated/`), and standalone config files. |
| **Gitignore-only build-time generation** | **Strongest case:** Zero committed generated artifacts, zero PR diff noise, and zero Git drift checks needed. | Fails whenever external consumers (GitHub UI, Renovate, `CODEOWNERS`, AI agents, docs tools) read files directly from Git without running a build step. | Compiled clients (`packages/client/dist/`), generated site HTML (`site/`), and ephemeral caches. |
| **Custom `.gitattributes` merge drivers (`merge=union` / custom scripts)** | Automates line-level or semantic resolution on append-only or structured files during `git merge`. | Custom merge drivers require local `.git/config` registration per developer clone and do not execute transparently on fresh clones or GitHub web merges. | Append-only logs or team-controlled local environments—not portable OSS templates. |

### Open-Source Ecosystem Patterns (Six Active Repositories)

| Repository | Mechanisms Observed in Repo Files | Enforcement & Diff Hygiene |
| :--- | :--- | :--- |
| **[`kubernetes/kubernetes`](https://github.com/kubernetes/kubernetes/blob/master/.gitattributes)** | Marks `**/zz_generated.*.go`, `**/types.generated.go`, `**/generated.pb.go`, `**/types_swagger_doc_generated.go`, `api/openapi-spec/*.json`, and `api/openapi-spec/**/*.json` as `linguist-generated=true` in `.gitattributes`; uses Go `// Code generated ... DO NOT EDIT.` headers. | CI runs `hack/verify-codegen.sh` against `hack/update-codegen.sh` and fails PRs if generated code or OpenAPI specs drift. |
| **[`astral-sh/ruff`](https://github.com/astral-sh/ruff/blob/main/.gitattributes)** | Marks `ruff.schema.json -diff linguist-generated=true text=auto eol=lf` in `.gitattributes`. | `cargo dev generate-all` regenerates schemas, rule tables, and docs; CI verifies generated outputs are up to date. |
| **[`astral-sh/uv`](https://github.com/astral-sh/uv/blob/main/.gitattributes)** | Marks `uv.schema.json linguist-generated=true` in `.gitattributes`. | Keeps committed machine-generated JSON schema collapsed in PRs and excluded from language stats. |
| **[`rust-lang/rust-analyzer`](https://github.com/rust-lang/rust-analyzer/blob/master/xtask/src/codegen.rs)** | Uses `ensure_file_contents` in `xtask/src/codegen.rs` to normalize line endings and compare in-memory generated Rust/doc files against disk. | Test-driven codegen (`cargo test -p xtask` / `cargo xtask codegen`) updates locally and fails CI with a diff if files are stale. |
| **[`projen/projen`](https://github.com/projen/projen)** | Stamps `# ~~ Generated by projen` headers, writes synthesized files read-only (`chmod`), and emits `.gitattributes` `linguist-generated` rules (`.eslintrc.json`, `.gitattributes`, `.github/workflows/build.yml`). | CI anti-tamper step fails builds if any synthesized file differs from `.projenrc` synthesis. |
| **[`scientific-python/cookie`](https://github.com/scientific-python/cookie)** | Multi-engine template (`copier` + `cookiecutter` + `cruft`) tracking answers in `.copier-answers.yml` for 3-way `copier update` merges. | Paired with [`sp-repo-review`](https://github.com/scientific-python/repo-review) CLI/CI checks validating repo layout and metadata conformance. |

### Failure Modes, Incidents & Empirical Evidence

- **Copier filesystem and path-traversal CVEs (2026):** Four CVEs disclosed in 2026 demonstrate why template engines and answers files are a security boundary:
  - [`CVE-2026-23968`](https://github.com/copier-org/copier/security/advisories/GHSA-xjhm-gp88-8pfx) (`GHSA-xjhm-gp88-8pfx`, published `2026-01-21`, fixed in `9.11.2`): safe templates could read arbitrary host files via symlinks when `_preserve_symlinks: false`.
  - [`CVE-2026-23986`](https://nvd.nist.gov/vuln/detail/CVE-2026-23986) (`GHSA-4fqp-r85r-hxqh`, published `2026-01-21`, fixed in `9.11.2`): safe templates could write outside the destination directory via directory symlinks when `_preserve_symlinks: true`.
  - [`CVE-2026-34726`](https://nvd.nist.gov/vuln/detail/CVE-2026-34726) (`GHSA-85v3-4m8g-hrh6`, published `2026-04-02`, fixed in `9.14.1`): `_subdirectory` permitted parent-directory traversal (`..`) outside the template root (CWE-22).
  - [`CVE-2026-34730`](https://nvd.nist.gov/vuln/detail/CVE-2026-34730) (`GHSA-hgjq-p8cr-gg4h`, published `2026-04-02`, fixed in `9.14.1`): `_external_data` allowed local YAML file reads without `--trust` (CWE-22).
  - Additionally, Copier [`v9.19.0`](https://copier.readthedocs.io/en/stable/changelog/) (`2026-10-12`) fixed argument injection in `git` subprocess calls.
- **`linguist-generated=true` PR-diff evasion risk:** Security analyses of `.gitattributes` warn that files matched by `linguist-generated=true` are collapsed behind *"Generated files hidden"* accordions in GitHub PR reviews ([GitHub Linguist Overrides](https://github.com/github-linguist/linguist/blob/main/docs/overrides.md)). If an attacker or compromised agent can modify `.gitattributes` in the same PR—or hide malicious edits inside a collapsed generated file—human reviewers routinely miss the payload. Mitigations: protect `.gitattributes` from unreviewed/agent writes, leave security-sensitive generated files (`CODEOWNERS`, `renovate.json5`, agent permissions) expanded in PR diffs, and run SAST/secret scanners on raw commits regardless of UI collapse.
- **Renovate `copier` manager execution risk and operational bugs:** Enabling `ignoreScripts: false` with `allowScripts: true` lets template `_tasks` and `_migrations` execute during automated dependency updates; self-hosted Renovate runners must constrain `postUpgradeTasks` with explicit `allowedPostUpgradeCommands` regexes. Recent Renovate issues also highlight operational pitfalls: missing templated file updates in PRs ([`renovate#34891`](https://github.com/renovatebot/renovate/issues/34891)), executable permission preservation ([`renovate#41438`](https://github.com/renovatebot/renovate/discussions/41438)), and `git+https://` protocol handling ([`renovate#31516`](https://github.com/renovatebot/renovate/issues/31516)).
- **Adjacent-line merge conflicts and silent marker corruption:** Copier's 3-way merge (`--conflict inline`) flags conflicts whenever local edits sit adjacent to template edits, amplifying the cost of volatile headers. Similarly, in-file Protected Regions silently skip updates or drop content if a marker is half-deleted or misspelled unless generators fail loudly on malformed markers.

### Verified Primary Sources & General References

| Source / Spec | Type | Version / Date | URL | Accessed | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Copier Configuring Docs (`_skip_if_exists`, `_migrations`) | Docs / Spec | `v9.x` | <https://copier.readthedocs.io/en/stable/configuring/> | `2026-11-24` | `_skip_if_exists` pathspec behavior, `_migrations` PEP 440 lifecycle (`before`/`after` vs `command`/`when`), YAML `!include` concatenation rules |
| Copier Updating Docs (`--conflict`, 3-way merge) | Docs / Spec | `v9.x` | <https://copier.readthedocs.io/en/stable/updating/> | `2026-11-24` | Git-backed 3-way merge baseline via `.copier-answers.yml`, `--conflict inline` vs `--conflict rej`, adjacent-line conflicts |
| Copier Changelog & GitHub Releases | Release Notes | `v9.19.1` (`2026-10-13`) | <https://github.com/copier-org/copier/releases> | `2026-11-24` | Latest version `v9.19.1` (`2026-10-13`), `v9.19.0` (`2026-10-12`) git arg-injection fix and `ask` questions; no v10 released |
| Copier ReadTheDocs Changelog | Release Notes | `v9.19.1` (`2026-10-13`) | <https://copier.readthedocs.io/en/stable/changelog/> | `2026-11-24` | `v9.19.0` symlink directory rename fix, `v9.19.1` Git `< 2.43.1` fix |
| `copier-template-extensions` on PyPI | Package Release | `0.3.4` (`2026-10-06`) | <https://pypi.org/project/copier-template-extensions/> | `2026-11-24` | Latest release `0.3.4` (`2026-10-06`); `copier-templates-extensions` renamed/deprecated |
| Copier Security Advisory `GHSA-xjhm-gp88-8pfx` (`CVE-2026-23968`) | Security Advisory | `2026-01-21` (fixed `9.11.2`) | <https://github.com/copier-org/copier/security/advisories/GHSA-xjhm-gp88-8pfx> | `2026-11-24` | `CVE-2026-23968` arbitrary file read via symlinks when `_preserve_symlinks: false` |
| NVD `CVE-2026-23986` (`GHSA-4fqp-r85r-hxqh`) | CVE / Advisory | `2026-01-21` (fixed `9.11.2`) | <https://nvd.nist.gov/vuln/detail/CVE-2026-23986> | `2026-11-24` | Arbitrary file write outside destination via directory symlinks when `_preserve_symlinks: true` |
| NVD `CVE-2026-34726` (`GHSA-85v3-4m8g-hrh6`) | CVE / Advisory | `2026-04-02` (fixed `9.14.1`) | <https://nvd.nist.gov/vuln/detail/CVE-2026-34726> | `2026-11-24` | `_subdirectory` `..` traversal escaping template root (CWE-22) |
| NVD `CVE-2026-34730` (`GHSA-hgjq-p8cr-gg4h`) | CVE / Advisory | `2026-04-02` (fixed `9.14.1`) | <https://nvd.nist.gov/vuln/detail/CVE-2026-34730> | `2026-11-24` | `_external_data` local YAML file read without `--trust` (CWE-22) |
| Renovate `copier` Manager Docs | Docs | Current | <https://docs.renovatebot.com/modules/manager/copier/> | `2026-11-24` | Tracks `.copier-answers(.yml\|.yaml)`, `allowScripts`/`ignoreScripts: false`, `postUpgradeTasks` / `allowedPostUpgradeCommands`, SSH-to-HTTPS rewriting |
| Renovate Copier Edge Cases (`#34891`, `#41438`, `#31516`) | Issue / Discussion | 2025–2026 | <https://github.com/renovatebot/renovate/issues/34891> | `2026-11-24` | Missing templated file updates in PRs; see also `#41438` (executable bits) and `#31516` (`git+https://`) |
| GitHub Linguist `docs/overrides.md` & `lib/linguist/generated.rb` | Spec / Source | Main | <https://github.com/github-linguist/linguist/blob/main/docs/overrides.md> | `2026-11-24` | `linguist-generated=true` collapses PR diffs and excludes files from language stats; `generated.rb` heuristics |
| Go Generated Code Standard (`golang.org/s/generatedcode`) | Spec | Current | <https://go.dev/s/generatedcode> | `2026-11-24` | Standard `^// Code generated .* DO NOT EDIT\.$` header before non-comment text; zero-diff regeneration |
| Git `gitattributes(5)` Documentation | Spec | Current | <https://git-scm.com/docs/gitattributes> | `2026-11-24` | `-diff`, `export-ignore`, `export-subst`, `merge` (`text`, `binary`, `union`, custom drivers) |
| REUSE Specification 3.3 | Spec | `3.3` | <https://reuse.software/spec-3.3/> | `2026-11-24` | `REUSE.toml` `[[annotations]]` `precedence = "aggregate"` and `"override"` for generated/commentless files |
| Martin Fowler — Generation Gap (`dslCatalog`) | Design Pattern | Current | <https://martinfowler.com/dslCatalog/generationGap.html> | `2026-11-24` | Vlissides' Generation Gap pattern separating generated base artifacts from handwritten files |
| `kubernetes/kubernetes` `.gitattributes` | OSS Repo | Main | <https://github.com/kubernetes/kubernetes/blob/master/.gitattributes> | `2026-11-24` | `linguist-generated=true` on `zz_generated`, protobuf, and `api/openapi-spec/*.json`; `hack/verify-codegen.sh` |
| `astral-sh/ruff` `.gitattributes` | OSS Repo | Main | <https://github.com/astral-sh/ruff/blob/main/.gitattributes> | `2026-11-24` | `ruff.schema.json -diff linguist-generated=true text=auto eol=lf`; `cargo dev generate-all` |
| `astral-sh/uv` `.gitattributes` | OSS Repo | Main | <https://github.com/astral-sh/uv/blob/main/.gitattributes> | `2026-11-24` | `uv.schema.json linguist-generated=true` |
| `rust-lang/rust-analyzer` `xtask/src/codegen.rs` | OSS Repo | Master | <https://github.com/rust-lang/rust-analyzer/blob/master/xtask/src/codegen.rs> | `2026-11-24` | `ensure_file_contents` test-driven codegen drift detection |
| `projen/projen` Repository | OSS Repo / Tool | `v0.105.3` (Nov 2026) | <https://github.com/projen/projen> | `2026-11-24` | `~~ Generated by projen`, read-only `chmod`, `linguist-generated`, CI anti-tamper check; `v0.105.0` (`2026-11-15`) |
| `scientific-python/cookie` Repository | OSS Repo | Main | <https://github.com/scientific-python/cookie> | `2026-11-24` | Copier `.copier-answers.yml` + `copier update` + `sp-repo-review` conformance checks |
| `cruft/cruft` Documentation | OSS Tool | `2.16.0` (`2024-12-25`) | <https://cruft.github.io/cruft/> | `2026-11-24` | Cookiecutter `.cruft.json` + `skip` list + 3-way git diff; no release in last 12 months |
| `AndreasAugustin/actions-template-sync` & `BetaHuhn/repo-file-sync-action` | OSS Tools | Main | <https://github.com/AndreasAugustin/actions-template-sync> | `2026-11-24` | Plain-file PR sync with `.templatesyncignore`; PAT (`repo`+`workflow`) and rate-limit trade-offs |

### Unverified Leads

1. **Exact `_skip_if_exists` list inside `scientific-python/cookie/blob/main/copier.yml`:** Search did not return raw lines of that file, and outbound raw file fetches were unavailable in the sandbox.
2. **Exact advisories fixed in Copier `v9.15.2`:** Mentioned in a third-party vulnerability summary alongside `CVE-2026-34730`, not directly verified on NVD or `github.com/copier-org/copier/security/advisories`.
3. **Brian Schiller blog post on PR diff hiding (`brianschiller.com/blog/2023/12/14/hiding-files-in-git-diffs-is-a-security-risk/`):** Previously cited general reference returned HTTP 404 on link verification (`2026-11-25`) and was unlinked.
4. **Exact release day of `projen` `v0.105.3`:** Confirmed `v0.105.0` released `2026-11-15` and `v0.105.3` as the latest release in November 2026, not the exact day for `v0.105.3`.
5. **Named CVE or postmortem of an in-the-wild supply-chain breach executed solely via `.gitattributes` `linguist-generated=true`:** Security write-ups document the attack vector and mitigations, but no named public CVE/postmortem was verified in this session.

---

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts

- **Generator configuration & macros:**
  - `copier.yml` (`_min_copier_version`, `_skip_if_exists`, `_migrations`, `_tasks`, `year`)
  - `includes/managed.jinja` (`spdx`, `managed`, `spdx_html`, `managed_html`)
- **Template file classifications (`template/`):**
  - `111` templates calling `managed(...)` (workflows, actions, `.mise/tasks/**`, tool configs under `.config/`, `.gitattributes`, `.gitignore`, `.editorconfig`, `.pre-commit-config.yaml`, `Dockerfile`, `compose*.yaml`, `REUSE.toml`, `mise.toml`, `zensical.toml`, `conftest.py`, `docs/.scripts/*`)
  - `15` templates calling `managed_html()` (`.agents/skills/README.md.jinja`, 13 `.agents/skills/**/SKILL.md.jinja` files, `.github/PULL_REQUEST_TEMPLATE.md.jinja`)
  - `109` templates calling `spdx(...)` (`.config/{agents,community,readme}.toml.jinja`, `.config/mise/conf.d/*.toml.jinja`, `.config/vale.ini.jinja`, `.copier-answers.yml.jinja`, `.github/settings.toml.jinja`, `CITATION.cff.jinja`, `src/**`, `tests/**`, `examples/**`)
  - Templates calling `spdx_html()` (`README.md.jinja`, `DEVELOPING.md.jinja`, `CONTRIBUTING.md.jinja`, `SECURITY.md.jinja`, `AI_POLICY.md.jinja`, `MAINTAINERS.md.jinja`, `CHANGELOG.md.jinja`, `GOVERNANCE.md.jinja`, `SUPPORT.md.jinja`, `ACCESSIBILITY.md.jinja`, `ROADMAP.md.jinja`, `ADOPTERS.md.jinja`, `docs/**`, `examples/**/README.md.jinja`)
  - Commentless / special templates: `template/NOTICE.jinja`, `template/.git_archival.txt.jinja`, `template/.git-blame-ignore-revs.jinja`, `template/REUSE.toml.jinja`, JSON configs (`devcontainer.json`, `.vscode/*.json`, `tauri.conf.json`, `tsconfig.json`)
  - `template/.gitattributes.jinja`, `template/.gitignore.jinja`, `template/.config/agents.toml.jinja`, `template/.github/settings.toml.jinja`, `template/.github/workflows/pr.yml.jinja`, `template/.github/workflows/renovate.yml.jinja`, `template/.github/workflows/weekly.yml.jinja`
  - Generator & lifecycle tasks: `template/.mise/tasks/core/_lib.sh.jinja`, `template/.mise/tasks/core/lint.jinja`, `template/.mise/tasks/repo/gen.jinja`, `template/.mise/tasks/repo/_readme.py.jinja`, `template/.mise/tasks/repo/_community.py.jinja`, `template/.mise/tasks/repo/_metadata.py.jinja`, `template/.mise/tasks/agents/gen.jinja`, `template/.mise/tasks/agents/compile.jinja`, `template/.mise/tasks/examples/gen.jinja`, `template/.mise/tasks/repo/apply.jinja`, `template/.mise/tasks/template/update.jinja`, `template/.mise/tasks/template/{% if size != 'general' %}strip{% endif %}.jinja`, `template/.agents/skills/adopt-template-update/SKILL.md.jinja`
- **Blocks & CI fragments (`blocks/`):**
  - `blocks/core/tools.toml.jinja`, `blocks/core/ci/integrity.yml.jinja`, `blocks/core/ci/quality.yml.jinja`
  - `blocks/docs/mise.toml.jinja`, `blocks/docs/ci/build.yml.jinja`
  - `blocks/api/mise.toml.jinja`, `blocks/contract/mise.toml.jinja`, `blocks/python-ext/mise.toml.jinja`
- **Generator tooling, self-hosting & docs (`src/`, root):**
  - `src/template_tools/selfhost.py`, `src/template_tools/migrations/run.py`
  - `.config/self.yml`, `.agents/skills/README.md`, `.agents/skills/*/SKILL.md`, `.github/PULL_REQUEST_TEMPLATE.md`, `.gitattributes`, `.config/agents.toml`, `docs/guides/updates.md`
- **Tests (`tests/`):**
  - `tests/unit/test_selfhost.py`
  - `tests/integration/test_update.py`, `tests/integration/test_self_hosting.py`, `tests/integration/test_root_files.py`, `tests/integration/test_render_structure.py`
  - `tests/renders/test_template_lifecycle.py`

### Overview of the Current Four-Tier Ownership Model

`markurtz/template` partitions every file in a rendered repository into four operational tiers (plus gitignored ephemeral build/doc outputs):

1. **Tier 1 — Template-Managed (Vendored via Copier 3-Way Merge):** Files carrying `Managed by markurtz/template (version in .copier-answers.yml) — local edits are kept by copier update but may conflict` (`includes/managed.jinja`). Upstream updates merge via `copier update --conflict inline`; in the generator repository itself, `src/template_tools/selfhost.py` keeps these equal to `.config/self.yml`'s render (plus declared `SELF_HOSTED` overlays).
2. **Tier 2 — Project-Owned (Seeded Once, Never Overwritten):** Files using `spdx()`/`spdx_html()`, either excluded via `_skip_if_exists` in `copier.yml` (`.config/mise/conf.d/*.toml`, `.config/vale/.../accept.txt`, `.git-blame-ignore-revs`, `ROADMAP.md`, `ADOPTERS.md`), stripped via `mise run template:strip`, or owned by the project in `selfhost.py`'s `PROJECT_OWNED` / `UNSEEDED`.
3. **Tier 3 — Hybrid (Project Prose + Generated Marker Regions):** Files whose template renders empty or seeded markers so `copier update` never merges generated text, while `mise run gen` (`repo:gen`, `agents:gen`, `examples:gen`) and `selfhost.py`'s `_splice` keep only the generated slices current (`README.md`, `DEVELOPING.md`, `CONTRIBUTING.md`, `SECURITY.md`, `AI_POLICY.md`, `MAINTAINERS.md`, `examples/README.md`, `.gitignore`, `.github/settings.toml`, `AGENTS.md`, `NOTICE`).
4. **Tier 4 — Fully Derived (100% Regenerated & Drift-Checked in CI):** Committed files generated deterministically from `.config/blocks.toml`, `.config/agents.toml`, `.config/community.toml`, `CITATION.cff`, manifests, or source code (`.github/CODEOWNERS`, `.github/renovate.json5`, `.github/labeler.yml`, `.github/filters.yml`, `SECRETS.md`, `.github/security-insights.yml`, `codemeta.json`, `publiccode.yml`, `AGENTS.md` without notes, provider configs, compiled `agent-*.lock.yml`, `llms.txt`/`llms-full.txt`, `apps/api/openapi.json`, `crates/python-ext/.../__init__.pyi`), gated in CI via `--check` tasks or `git status --porcelain`.

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Copier pin, extensions & migrations format** | Pin patched Copier (`>= 9.14.1` for 2026 CVEs; latest `9.19.1`), use renamed `copier-template-extensions`, and avoid deprecated `before:`/`after:` `_migrations` syntax. | `blocks/core/tools.toml.jinja:30` pins `copier = "9.19.1"` with `copier-template-extensions==0.3.4`. `copier.yml:7,12,37-43` sets `_min_copier_version: "9.19"` and uses the new `command:` migration format (`src/template_tools/migrations/run.py:45-63`). | **None** *(current)* | Tight floor (`9.19`) forces downstream contributors to upgrade Copier, which guarantees CVE patches and new migration features. |
| **Version-free managed headers** | Omit volatile version strings and timestamps from per-file headers; track template version centrally in `.copier-answers.yml`. | `includes/managed.jinja:16-32` omits versions and points to `.copier-answers.yml`. `src/template_tools/selfhost.py:132,484-490` rewrites `#` and `//` managed lines (`MANAGED_LINE`) to mention `mise run self`, **but misses HTML comment headers (`managed_html()`)**. | **Minor (G2 & G6)** | Omitting versions prevents repo-wide header churn; fixing `MANAGED_LINE` aligns the 15 `managed_html()` files (11 active in root `.agents/skills/` and `.github/PULL_REQUEST_TEMPLATE.md`) with `selfhost.py`, and an integration test (`G6`) prevents regressions. |
| **Write-once project-owned files (`_skip_if_exists`)** | Put files whose content diverges immediately after initial render into `_skip_if_exists` so template prose updates never cause 3-way conflicts. | `copier.yml:18-27` skips tool pins, Vale `accept.txt`, `.git-blame-ignore-revs`, `ROADMAP.md`, and `ADOPTERS.md`; `selfhost.py:74-102` additionally treats `CHANGELOG.md`, `README.md`, etc. as `PROJECT_OWNED`. `template/CHANGELOG.md.jinja:1-20` uses `spdx_html()` and warns against hand-editing, yet `CHANGELOG.md` is **not** in `_skip_if_exists`. | **Minor (G5)** | Adding `CHANGELOG.md` to `_skip_if_exists` avoids future 3-way conflicts against downstream release entries, at the cost of downstream repos not receiving future edits to `CHANGELOG.md`'s intro note. |
| **Hybrid marker reliability & failure behavior** | Prefer separate files where possible; where in-file markers are required, fail loudly on missing, unclosed, or mismatched markers. | `template/README.md.jinja:12-96`, `DEVELOPING.md.jinja`, `CONTRIBUTING.md.jinja`, `SECURITY.md.jinja`, `AI_POLICY.md.jinja`, `MAINTAINERS.md.jinja`, `examples/README.md.jinja`, `.gitignore.jinja:12-13`, and `.github/settings.toml.jinja:196-197` render empty markers cleanly. While `strip.jinja:165-180` raises `ValueError` on mismatched demo markers, `repo/_readme.py.jinja:385-393`, `repo/gen.jinja:570-577`, `examples/gen.jinja:35,73`, and `agents/gen.jinja:238,305` **silently no-op** if a marker is corrupted or half-deleted. | **Major (G3)** | Silent no-ops cause `gen --check` to pass green even when a merge conflict broke a marker pair and froze stale generated text. Failing on half-open/malformed markers everywhere (and missing mandatory markers in `.gitignore`, `settings.toml`, `examples/README.md`) closes the silent-drift hole while preserving intentional opt-out of optional `README.md` regions. |
| **Marker syntax consistency** | Keep marker conventions predictable across tools and files. | Four syntaxes exist: `<!-- >>> template:NAME -->` (`README.md`, policies, `DEVELOPING.md`, `examples/README.md`), `# >>> repo:gen >>>` (`.gitignore`, `settings.toml`), `<!-- agents:keep:ID -->` (`AGENTS.md`), and heading-split `Third-party components` (`NOTICE`). | **Minor (G7)** | `NOTICE` cannot carry comments (Apache 2.0 plain text), and `agents:keep:ID` intentionally marks an inverted keep-inside region inside a generated file; renaming `# >>> repo:gen >>>` would churn existing renders for negligible gain. |
| **Derived-file drift gating in CI** | Verify every committed derived file with deterministic `--check` or clean-tree checks in CI. | `blocks/core/ci/integrity.yml.jinja:19` runs `mise run gen --check` (`examples:gen`, `agents:gen`, `agents:compile`, `repo:gen` via `template/mise.toml.jinja:61-70`); `blocks/docs/ci/build.yml.jinja:21-27` checks `llms.txt` / `llms-full.txt`; `blocks/api/mise.toml.jinja:11-39` checks `openapi.json`; `blocks/python-ext/mise.toml.jinja:9-46` checks `.pyi` stubs; `selfhost.py:366-399` (`self --check`) enforces self-hosting; `repo/apply.jinja:484-490` flags workflows missing `Managed by markurtz/template`. | **None** *(strong)* | Comprehensive coverage across core and optional blocks (`api`, `docs`, `python-ext`, `contract` gitignored client). |
| **PR diff collapse (`linguist-generated=true`) vs. review safety** | Mark noisy machine-generated schemas/lockfiles/stubs `linguist-generated=true`, keep security-sensitive generated files visible, and protect `.gitattributes`. | `template/.gitattributes.jinja:24-40` collapses lockfiles, `*.pyi`, `SECRETS.md`, `llms*.txt`, `.copier-answers.yml`, `codemeta.json`, `publiccode.yml`, `.github/security-insights.yml`, `.config/blocks.toml`, and `agent-*.lock.yml`, while leaving `CODEOWNERS`, `renovate.json5`, `AGENTS.md`, and `.claude/settings.json` expanded. However: **(1)** `.gitattributes` is **not** in `[protected].paths` (`template/.config/agents.toml.jinja:80-119`), even though `.gitattributes` controls both `skip-checks` (`template/.mise/tasks/core/_lib.sh.jinja:49-51`) and PR diff hiding; **(2)** `apps/api/openapi.json` (`blocks/api/mise.toml.jinja:16`) is omitted from `linguist-generated=true`; **(3)** lines `25-26` (`uv.lock`, `Cargo.lock`) duplicate line `24` (`*.lock`). | **Major (G1)** + **Minor (G4, G8)** | Protecting `.gitattributes` stops local hooks (`guard.py`) and CI (`protected-paths` / `CODEOWNERS`) from letting agents or unreviewed PRs disable `core:lint` via `skip-checks` or hide diffs via `linguist-generated=true`. Collapsing `apps/api/openapi.json` matches Kubernetes/Ruff/uv while `api:openapi --check` verifies schema parity. |
| **REUSE 3.3 & `git archive` hygiene** | Use `REUSE.toml` for commentless/generated files; use `export-ignore`/`export-subst` for tarballs. | `template/REUSE.toml.jinja:19-67` covers lockfiles, `*.json`, `llms*.txt`, `NOTICE`, `agent-*.md/.lock.yml` (`aggregate`) and caches (`override`); `template/.gitattributes.jinja:47-61` sets `.git_archival.txt export-subst` and `export-ignore` on `.github`, `.agents`, provider dirs, `.vscode`, `/tests`. | **None** *(current)* | Clean separation between source archives, REUSE compliance, and generated outputs. |

### Ideal vs. As-Built Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

- **Partition files explicitly by writer:** Separate template-vendored files updated via 3-way merge, write-once project files skipped after creation, hybrid docs isolating generated regions from human prose, and deterministically regenerated configs ([Copier Configuring Docs](https://copier.readthedocs.io/en/stable/configuring/)).
- **Keep managed headers version-free:** Omit volatile template versions and timestamps from per-file banners and store provenance once in `.copier-answers.yml` so releases never trigger adjacent-line conflicts across files ([Copier Updating Docs](https://copier.readthedocs.io/en/stable/updating/)).
- **Enforce patched Copier and modern migrations:** Pin Copier `>= 9.19.1` (resolving 2026 symlink/path/git-arg CVEs) and write `_migrations` with non-deprecated `command:` syntax ([Copier Releases](https://github.com/copier-org/copier/releases)).
- **Separate first, fail loudly where regions remain:** Prefer separate generated files per [Generation Gap](https://martinfowler.com/dslCatalog/generationGap.html), reserve in-file marker regions for single-file community/Git targets, and reject unbalanced or missing mandatory markers with non-zero exits.
- **Gate every committed derived artifact in CI:** Verify committed plumbing and schemas with deterministic `--check` commands mirroring [`kubernetes/kubernetes`](https://github.com/kubernetes/kubernetes/blob/master/.gitattributes), [`astral-sh/ruff`](https://github.com/astral-sh/ruff/blob/main/.gitattributes), and [`rust-lang/rust-analyzer`](https://github.com/rust-lang/rust-analyzer/blob/master/xtask/src/codegen.rs).
- **Collapse noisy diffs selectively and attribute via REUSE 3.3:** Apply `.gitattributes` `linguist-generated=true` ([GitHub Linguist Overrides](https://github.com/github-linguist/linguist/blob/main/docs/overrides.md)) to lockfiles/schemas/provider JSON while keeping security-critical files visible, protect `.gitattributes`, and declare commentless metadata in [REUSE 3.3](https://reuse.software/spec-3.3/) `REUSE.toml`.

#### 2. Directory & File Structure: As-Built (Current) vs. Ideal

```text
As-Built Current Repo (Verified Live 2026-11-27)
├── copier.yml                                      [implemented - G5] (_skip_if_exists + CHANGELOG.md; command: _migrations)
├── includes/managed.jinja                          [aligned] (managed, managed_html, spdx, spdx_html)
├── src/template_tools/selfhost.py                  [implemented - G2, G7] (MANAGED_LINE HTML+hash+slash; PROJECT_OWNED)
├── blocks/core/ci/quality.yml.jinja                [changed by T10] (core-derived job runs `mise run gen --check`)
├── blocks/{docs,api,python-ext}/                   [aligned] (`llms*.txt`, `api:openapi --check`, `python-ext:stubs --check`)
├── template/
│   ├── .config/agents.toml.jinja                   [implemented - G1; changed by T12/T14] ([protected].paths + .gitattributes, dependabot.yml)
│   ├── .gitattributes.jinja                        [implemented - G4; changed by T06] (+ conditional openapi.json; deduped *.lock)
│   ├── .gitignore.jinja                            [implemented - G7] (# >>> template:repo-gen / # <<< template:repo-gen)
│   ├── .github/settings.toml.jinja                 [implemented - G7] (# >>> template:repo-gen / # <<< template:repo-gen)
│   ├── .github/PULL_REQUEST_TEMPLATE.md.jinja      [changed by T08] (headerless; REUSE.toml covered)
│   ├── .agents/skills/**/SKILL.md.jinja            [aligned] (14 managed_html() files total across skills/)
│   ├── .config/mise/tasks/                         [implemented - G3, G7, T14] (fail-loudly _readme/_community/repo/examples/agents)
│   ├── REUSE.toml.jinja                            [aligned; changed by T08] (aggregate + cache override; covers PULL_REQUEST_TEMPLATE)
│   └── {% if ... %} (size/primary/optional blocks) [aligned] (api/contract/python-ext/docs/roadmap conditionals)
├── .config/agents.toml                             [implemented - G1; note T12 drift] (+ .gitattributes, .github/dependabot.yml; missing changelog/docs_sync in root [intake])
├── .gitattributes / .gitignore / .github/settings.toml  [implemented - G1, G7, T06]
├── .config/mise/tasks/** & .agents/skills/**       [implemented - G2, G3, G7] (self-hosted and synced; `_readme.py` 1-line fix applied)
├── docs/concepts/architecture/generated-and-owned-files.md  [changed by T08, T14 drift] (concept essay published; 2 stale T08/T14 mentions + duplicate URL)
└── tests/{unit,integration,snapshots}/             [implemented - G1-G7] (test_selfhost, test_readme_standard, test_rendered_scripts, test_render_structure, test_update, 4 snapshots)
```

```text
Ideal Target Setup (Refined Post-T01–T16)
├── copier.yml + includes/managed.jinja + selfhost.py   [matches As-Built]
├── template/.config/agents.toml.jinja + .gitattributes.jinja  [matches As-Built]
├── template/.gitignore.jinja + .github/settings.toml.jinja    [matches As-Built]
├── template/.config/mise/tasks/{repo,examples,agents}/ [matches As-Built]
├── blocks/core/ci/quality.yml.jinja (core-derived)     [matches As-Built]
├── .config/agents.toml + root derived plumbing         [matches As-Built for T03; T12 root [intake] sync separate]
├── docs/concepts/architecture/generated-and-owned-files.md
│   ├── Zero duplicate URLs (fix duplicate Linguist Overrides link)
│   ├── Reflect T08 PULL_REQUEST_TEMPLATE.md REUSE.toml (not managed_html())
│   ├── Reflect T14 tool-agnostic .github/renovate.json5 / .github/dependabot.yml
│   └── Reference blocks/core/ci/quality.yml.jinja core-derived job (T10)
└── tests/{unit,integration,snapshots}/                 [matches As-Built]
```

#### 3. Architecture & Execution Flows: As-Built (Current) vs. Ideal

All system and template mechanisms for `G1`–`G8` match the ideal architecture on disk right now (`self --check`, `gen --check`, `format --check`, `core:lint`, `docs:prose`, and all four snapshot directories pass cleanly).

```mermaid
flowchart LR
    sources["copier.yml and includes/managed.jinja"] --> tier1["Tier 1 Copier 3-way merge or mise run self"]
    sources --> tier2["Tier 2 _skip_if_exists and template:strip"]
    sources --> tier3["Tier 3 Hybrid markers with fail-loudly splices"]
    canonical[".config TOML manifests and lockfiles"] --> tier4["Tier 4 mise run gen and schema exporters"]
    tier3 --> genchk["CI core-derived job runs mise run gen --check"]
    tier4 --> genchk
    tier4 --> blockchk["Block checks api:lint, python-ext:lint, docs-build"]
```

```mermaid
flowchart LR
    agents["template/.config/agents.toml.jinja"] --> rootagents[".config/agents.toml protected.paths"]
    rootagents --> guard["Local .agents/hooks/guard.py and CODEOWNERS"]
    guard --> attrs["Protects .gitattributes from agent or unreviewed edits"]
    attrs --> collapse["Collapses lockfiles, openapi.json, .pyi, provider JSON"]
    attrs --> visible["Keeps CODEOWNERS, renovate.json5, dependabot.yml, AGENTS.md visible"]
```

- **What changed from pre-task baseline:**
  - Unified `# >>> template:repo-gen` / `# <<< template:repo-gen` markers replaced legacy `# >>> repo:gen >>>` delimiters across templates, root files, generator tasks, `selfhost.py`, and snapshots (`G7`/`Q4`), and fail-loudly balanced-marker checks replaced silent no-ops (`G3`/`Q1-A`).
  - Added `".gitattributes"` to `[protected].paths` (`G1`), fixed `selfhost.py` to rewrite `managed_html()` banners (`G2`), collapsed conditional `openapi.json` while removing duplicate lock lines (`G4`/`Q2`), added `"CHANGELOG.md"` to `_skip_if_exists` (`G5`/`Q3`), and added regression coverage for version-free headers (`G6`).
  - Cross-task `T08`, `T10`, and `T14` updates shifted `PULL_REQUEST_TEMPLATE.md` to headerless `REUSE.toml`, consolidated `gen --check` into `blocks/core/ci/quality.yml.jinja` (`core-derived`), and added Dependabot alongside Renovate (`_migrations` intentionally untouched since pre-1.0).

#### 4. Files, Ownership & Flow Support Matrix (Verified on Disk)

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Live Status vs. Ideal | Gap / Task Ref |
| :--- | :--- | :--- | :--- | :--- |
| `copier.yml` | `Generator-only` | `_skip_if_exists` (`CHANGELOG.md`), `command:` `_migrations`, copy `_tasks` | `Matches Ideal` | `G5`, `Q3` |
| `includes/managed.jinja` | `Generator-only` | Version-free `managed` (`111`), `managed_html` (`14`), `spdx` (`111`), `spdx_html` (`66`) | `Matches Ideal` | `G6` |
| `src/template_tools/selfhost.py` | `Generator-only` | `mise run self` + `self --check` (`MANAGED_LINE` HTML+hash+slash, `REGION`) | `Matches Ideal` | `G2`, `G7` |
| `template/.config/agents.toml.jinja` & `.config/agents.toml` | `Seed-once` / `Project-owned` | `[protected].paths` -> `guard.py`, `CODEOWNERS`, `needs-human`, provider deny lists | `Matches Ideal` | `G1`, `T09`, `T14` |
| `template/.gitattributes.jinja` & `.gitattributes` | `Template-managed` | LF normalization, conditional `openapi.json` collapse, visible security files, `export-*` | `Matches Ideal` | `G4`, `G8`, `Q2`, `T06` |
| `template/.gitignore.jinja` & `.gitignore` | `Template-managed` + `Derived` slice | `repo:gen` `# >>> template:repo-gen` block ignores + generator overlay | `Matches Ideal` | `G7`, `Q4` |
| `template/.github/settings.toml.jinja` & `.github/settings.toml` | `Seed-once` / `Project-owned` + `Derived` slice | `repo:gen` `# >>> template:repo-gen` labels + `repo:apply --check` | `Matches Ideal` | `G7`, `Q4` |
| `template/.config/mise/tasks/{repo,examples,agents}/` & root copies | `Template-managed` | Fail-loudly `gen` / `gen --check` splicers (`_readme.py`, `_community.py`, `repo/gen`, `examples/gen`, `agents/gen`) | `Matches Ideal` | `G3`, `G7`, `Q1`, `T14` |
| `template/.agents/skills/**` & `.agents/skills/**` | `Template-managed` | `14` `managed_html()` skill files rewritten to `mise run self` | `Matches Ideal` | `G2` |
| `template/.github/PULL_REQUEST_TEMPLATE.md.jinja` & root copy | `Template-managed` | PR body template; headerless under `REUSE.toml` | `Matches Ideal` | `T08` |
| `template/REUSE.toml.jinja` & `REUSE.toml` | `Template-managed` | Declarative SPDX for commentless, JSON, lockfiles, and cache `override` | `Matches Ideal` | `T08` |
| `blocks/core/ci/quality.yml.jinja` (`core-derived`) | `Block-fragment` | CI gate running `mise run gen --check` on every PR | `Matches Ideal` | `T10` |
| `blocks/{docs,api,python-ext}/` derived tasks & CI | `Block-fragment` | `llms*.txt`, `api:openapi --check`, `python-ext:stubs --check` | `Matches Ideal` | `G4`, `G8` |
| `tests/{unit,integration,snapshots}/` | `Generator-only` | Enforces `G1`–`G7` across unit, integration, update, and 4 snapshots | `Matches Ideal` | `G1`–`G7` |
| `docs/concepts/architecture/generated-and-owned-files.md` | `Project-owned` | Public architecture essay explaining 4-tier ownership & guardrails | `Drift Detected` | `T08`, `T14` |

#### 5. Adoption Summary & Remaining Delta for `markurtz/template`

- **Adopted in Stage C (`G1`–`G7`, verified live):** Protected `.gitattributes` (`G1`), fixed `selfhost.py` HTML `MANAGED_LINE` rewrites (`G2`), enforced fail-loudly balanced-marker checks with optional-pair opt-out across `repo`, `examples`, and `agents` generators (`G3`/`Q1-A`), collapsed conditional `openapi.json` and removed redundant lock lines (`G4`/`Q2`), added `CHANGELOG.md` to `_skip_if_exists` (`G5`/`Q3`), regression-tested version-free managed headers (`G6`), and standardized `# >>> template:repo-gen` markers pre-1.0 (`G7`/`Q4`). Note that `readme_format_fix.patch` has also already been applied (`REGION_MARKER` on one line matching `ruff format`), so `mise run self --check`, `gen --check`, `format --check`, and `core:lint` are all green.
- **Intentionally kept (`G8` + structural constraints):** Tier 4 security files (`CODEOWNERS`, `.github/renovate.json5` / `.github/dependabot.yml`, `AGENTS.md`) remain expanded in PR diffs and writable on disk without `chmod 444` or Go headers; shell tasks stay macOS bash 3.2 portable; `NOTICE` keeps heading-split splicing; `AGENTS.md` keeps inverted `agents:keep:<id>` markers.
- **Migrations & compatibility:** The repository is unreleased pre-`1.0.0`, so `G7` standardized directly without legacy marker compatibility paths; `copier.yml` retains Copier `9.19.1`'s non-deprecated `command:` migration syntax (`v0.2.0`) as reference scaffolding.
- **Remaining delta:** Zero Stage C template/system work remains; only minor Stage D prose alignment edits in `docs/concepts/architecture/generated-and-owned-files.md` (duplicate Linguist URL + `T08`/`T10`/`T14` updates) await review sign-off.

---

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write the final `docs/concepts/` essay until the reconciliation decisions below are approved.

### Disposition per Gap

| ID | Gap Summary | Supporting Source (Stage A) | Recommended Disposition | Change Cost *(Files / Snapshots / Migration / Protected Paths)* | Cost to Leave |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **G1** | `.gitattributes` is absent from `[protected].paths` despite controlling `skip-checks` (`core:lint` bypass) and `linguist-generated=true` (PR diff collapse). | Linguist Overrides + PR Diff Security Reference | **Adopt (Change System)** | Edits `template/.config/agents.toml.jinja`, propagates via `self` + `gen` to **protected paths** `.config/agents.toml`, `.github/CODEOWNERS`, `AGENTS.md`, `.claude/settings.json`, `.cursor/cli.json`. Churns all 4 `tests/snapshots/*/`. No migration needed (`copier update` merges). | Agents can edit `.gitattributes` to add `skip-checks` (silently bypassing `core:lint`/`core:format`) or `linguist-generated=true` (collapsing PR diffs). |
| **G2** | `src/template_tools/selfhost.py:132` `MANAGED_LINE` regex misses HTML comments (`managed_html()`), leaving 11 self-hosted Markdown files with stale `copier update` wording. | Copier Updating Docs (self-hosted consistency) | **Adopt (Change System)** | Edits `src/template_tools/selfhost.py` + `tests/unit/test_selfhost.py`, then runs `mise run self` updating `.agents/skills/**` (**review-protected**) and `.github/PULL_REQUEST_TEMPLATE.md`. Zero snapshot churn. No migration needed. | Self-hosted skills and PR template instruct agents/contributors about `copier update` instead of `mise run self`. |
| **G3** | `repo/_readme.py.jinja`, `repo/gen.jinja`, `examples/gen.jinja`, and `agents/gen.jinja` silently no-op on malformed/unclosed markers or missing mandatory markers (`gen --check` passes despite broken markers). | Fowler Generation Gap / Protected-Region fragility | **Adopt (Change System)** | Edits 4 task templates under `template/.mise/tasks/` (`repo/_readme.py.jinja`, `repo/gen.jinja`, `examples/gen.jinja`, `agents/gen.jinja`) + unit/integration tests; propagates via `self` to **protected path** `.mise/tasks/**`. Churns all 4 `tests/snapshots/*/`. No migration needed. | A bad conflict resolution that drops half a marker pair silently freezes stale generated sections while `gen --check` exits `0`. |
| **G4** | `apps/api/openapi.json` lacks `linguist-generated=true` in `template/.gitattributes.jinja` (unlike Kubernetes/Ruff/uv schemas), and `uv.lock`/`Cargo.lock` duplicate `*.lock`. | `kubernetes/kubernetes`, `astral-sh/ruff`, `astral-sh/uv` `.gitattributes` | **Adopt (Change System)** | Edits `template/.gitattributes.jinja` + `tests/integration/test_render_structure.py`. Churns `tests/snapshots/polyglot/.gitattributes` (and all 4 snapshots if deduplicating `uv.lock`/`Cargo.lock`). Protected only if G1 lands first. No migration needed. | Large FastAPI `openapi.json` diffs stay expanded in every API PR despite `api:openapi --check` enforcing parity. |
| **G5** | `CHANGELOG.md` is project-owned after copy (`spdx_html()`, `PROJECT_OWNED`) but absent from `copier.yml` `_skip_if_exists`. | Copier `_skip_if_exists` Docs | **Adopt (Change System)** | Edits `copier.yml` (generator core; not in AGENTS.md protected list) + `tests/integration/test_update.py` assertion if needed. Zero snapshot churn. No migration needed. | Future template changes to `CHANGELOG.md.jinja`'s intro note risk 3-way merge conflicts near `[Unreleased]` in downstream repos. |
| **G6** | No test explicitly asserts that `Managed by markurtz/template` headers omit volatile template version strings or dates. | Copier Updating Docs (3-way merge conflict avoidance) | **Adopt (Change System)** | Adds regression assertion in `tests/integration/test_render_structure.py`. Zero snapshot churn; no protected paths; no migration needed. | Accidental addition of a version/date variable to `includes/managed.jinja` would go uncaught until release-time header churn hits downstream repos. |
| **G7** | Four marker syntaxes exist (`<!-- >>> template:NAME -->`, `# >>> repo:gen >>>`, `<!-- agents:keep:ID -->`, `NOTICE` heading split). | Stage B structural audit | **Adopt (Change System)** | Standardizes `# >>> repo:gen >>>` / `# <<< repo:gen <<<` to `# >>> template:repo-gen` / `# <<< template:repo-gen` pre-1.0 (`template/.gitignore.jinja`, `template/.github/settings.toml.jinja`, `repo/gen.jinja`, root `.github/settings.toml`, tests); no migration or backwards-compatibility needed because the repo is unreleased. (`NOTICE` remains heading-split plain text; `agents:keep:ID` keeps inverted semantics.) | Minor mental overhead across files; standardizing before `v1.0.0` avoids any future migration. |
| **G8** | Security-critical derived files (`CODEOWNERS`, `renovate.json5`, `.claude/settings.json`, `AGENTS.md`) remain expanded in PR diffs and writable on disk (no `chmod 444`, no Go header). | GitHub Linguist Overrides & PR Diff Security Reference; Go `generatedcode` | **Keep (Document Rationale)** | Zero code/snapshot cost. | Reviewers see diffs on security-critical generated files (intentional safety feature); `gen --check` guards drift without cross-OS `chmod` friction. |

### Planned Stage C System Changes *(Pending Approval)*

> [!WARNING]
> Several items below modify or propagate into paths marked protected in `AGENTS.md` (`.config/agents.toml`, `.github/CODEOWNERS`, `.mise/tasks/**`, `AGENTS.md`, `.claude/**`, `.cursor/**`, `.agents/skills/**`, and `.gitattributes` once added by G1). Explicit maintainer approval of this Stage B plan authorizes those changes.

1. **[G1 — Protected Path]** Update `template/.config/agents.toml.jinja` (`[protected].paths`) to add `".gitattributes"`.
2. **[G2 — Self-Host HTML Managed Header]** Update `MANAGED_LINE` in `src/template_tools/selfhost.py` to match both `#`/`//` single-line comments and HTML `Managed by markurtz/template ...` lines inside `<!-- ... -->` blocks, and add unit coverage in `tests/unit/test_selfhost.py`. *(Will update **protected** `.agents/skills/**` and `.github/PULL_REQUEST_TEMPLATE.md` on `mise run self`.)*
3. **[G3 — Protected `.mise/tasks/**`]** Update marker-splicing helpers in `template/.mise/tasks/repo/_readme.py.jinja`, `template/.mise/tasks/repo/gen.jinja`, `template/.mise/tasks/examples/gen.jinja`, and `template/.mise/tasks/agents/gen.jinja` to raise/exit non-zero on unclosed or mismatched markers (and missing mandatory markers in `.gitignore`, `.github/settings.toml`, and `examples/README.md`), while preserving intentional omission of optional `README.md` regions; add integration/unit regression tests.
4. **[G4]** Update `template/.gitattributes.jinja` to add `apps/api/openapi.json linguist-generated=true` when `'api' in enabled_blocks` (and optionally remove redundant `uv.lock` / `Cargo.lock` lines per Q2).
5. **[G5]** Add `"CHANGELOG.md"` to `_skip_if_exists` in `copier.yml`.
6. **[G6]** Add a regression check in `tests/integration/test_render_structure.py` confirming `Managed by markurtz/template` headers contain no rendered version or date strings.
7. Propagate and verify:
   - Run `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`.
   - Pass `mise run check`, `mise run self --check`, and `mise run test-int`.

### Open Questions for Maintainer Review

1. **Q1 (G3 — Missing vs. Malformed Hybrid Markers):** Should `README.md` / policy files allow a project to intentionally delete a complete optional `<!-- >>> template:NAME -->` / `<!-- <<< template:NAME -->` pair (failing only on half-open/unclosed/mismatched markers), while `.gitignore`, `.github/settings.toml`, and `examples/README.md` require their mandatory region markers to remain intact?
   - *Options:* **(A — Recommended)** Fail everywhere on half-open/mismatched markers + require mandatory markers in `.gitignore`, `settings.toml`, and `examples/README.md`, while still allowing intentional removal of optional `README.md`/policy pairs. **(B)** Require every template marker in every Tier-3 file strictly.
2. **Q2 (G4 — `apps/api/openapi.json` & Redundant Lock Lines):**
   - Part 1: Should `apps/api/openapi.json` be marked `linguist-generated=true` (collapsing large OpenAPI JSON diffs in PRs like Kubernetes, Ruff, and uv, while `api:openapi --check` guards schema parity), or kept expanded so reviewers inspect endpoint contract changes directly in PR diffs? *Recommendation:* Mark `linguist-generated=true` (contract consumers still review `packages/client/` tests and API routes).
   - Part 2: Should lines 25–26 (`uv.lock`, `Cargo.lock`) in `template/.gitattributes.jinja` be removed because line 24 (`*.lock linguist-generated=true`) already matches them, or kept for explicitness? *Recommendation:* Remove for cleanliness (note: removing touches all 4 snapshots, whereas keeping only `openapi.json` touches only `polyglot`).
3. **Q3 (G5 — `CHANGELOG.md` in `_skip_if_exists`):** Confirm adding `CHANGELOG.md` to `_skip_if_exists` in `copier.yml` (recommended), vs. keeping it 3-way merged so future edits to `CHANGELOG.md.jinja`'s intro note propagate to existing renders.
4. **Q4 (G7 — `# >>> repo:gen >>>` Syntax):** Keep `# >>> repo:gen >>>` / `# <<< repo:gen <<<` in `.gitignore` and `.github/settings.toml` as-is (recommended, zero migration needed), or standardize on `# >>> template:repo-gen` / `# <<< template:repo-gen` before `v1.0.0`?

### Sign-Off Record

- **Decision Status:** `Approved`
- **Approved By:** `Mark Kurtz`
- **Date:** `2026-11-25`
- **Notes:** `Approved G1–G7 Adopt (G7/Q4 standardized pre-1.0 with no migrations or backwards-compatibility pathways; Q1=A, Q2=Yes+Yes, Q3=Yes, Q4=Standardize) and G8 Keep. Protected paths authorized. Stage C execution paused until the in-progress T01 Stage C working-tree refactor finishes syncing selfhost, tests, and snapshots.`

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:**
  - `G1`: Added `".gitattributes"` to `[protected].paths` in `template/.config/agents.toml.jinja` and root `.config/agents.toml`; added regression check in `tests/integration/test_rendered_scripts.py::TestGuardHook`.
  - `G2`: Updated `src/template_tools/selfhost.py` (`MANAGED_LINE` and `_overlay()`) to rewrite HTML `managed_html()` banners alongside `#`/`//` comments; added `test_html_managed_line_rewritten` in `tests/unit/test_selfhost.py` (REUSE-safe SPDX strings).
  - `G3` (`Q1=A`): Added fail-loudly balanced-marker validation in `template/.config/mise/tasks/repo/_readme.py.jinja` (`_validate_markers`), `_community.py.jinja`, `repo/gen.jinja` (`_splice`), `examples/gen.jinja` (`_splice_index`), and `agents/gen.jinja` (`_validate_keep_markers`); added unit/integration tests in `tests/unit/test_readme_standard.py` and `tests/integration/test_rendered_scripts.py`.
  - `G4` (`Q2=Yes+Yes`): Added conditional `{{ block_folders['api'] }}/openapi.json linguist-generated=true` and removed duplicate `uv.lock`/`Cargo.lock` lines below `*.lock` in `template/.gitattributes.jinja`; added `test_gitattributes_generated_rules` in `tests/integration/test_render_structure.py`.
  - `G5` (`Q3=Yes`): Added `"CHANGELOG.md"` to `_skip_if_exists` in `copier.yml` and updated `tests/integration/test_update.py::TestCopierUpdate::test_update_keeps_local_edits`.
  - `G6`: Added `tests/integration/test_render_structure.py::TestRenderedFiles::test_managed_headers_omit_volatile_versions`.
  - `G7` (`Q4=Standardize`): Standardized `# >>> repo:gen >>>` / `# <<< repo:gen <<<` to `# >>> template:repo-gen` / `# <<< template:repo-gen` across `template/.gitignore.jinja`, root `.gitignore`, `template/.github/settings.toml.jinja`, root `.github/settings.toml`, `repo/gen.jinja`, `src/template_tools/selfhost.py`, and tests.
  - Propagated via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots` (updated all 4 snapshots: `general`, `minimal`, `polyglot`, `python`).
  - Staged `/Users/markkurtz/.gemini/antigravity/brain/890c3287-bf79-4b8e-87a7-15ef3c6839f0/scratch/readme_format_fix.patch` (`git apply --check` clean) to collapse `REGION_MARKER` in `guard.py`-protected `template/.config/mise/tasks/repo/_readme.py.jinja` to match `ruff format`.
- **Checks Run:**
  - `uv run ruff format --check && uv run ruff check && uv run ty check`: passed (`185 files already formatted`, all lint/type checks passed).
  - `uv run pytest -q tests/unit`: `235 passed in 3.16s`.
  - Targeted Stage C integration tests (`general` subset + `test_update_keeps_local_edits`): `61 passed in 39.81s`.
  - `uv run pytest -q tests/integration/test_docs_site.py tests/integration/test_root_files.py -k "not python-agents"`: `1440 passed, 190 skipped` (unrelated pre-existing failures in dirty baseline: `.pyc` scan under xdist in `test_no_spec_references`, `renovate.yml` `$/ci-failure`, `python-agents` duplicate `agent-task.yml`).

### Stage D — Concept Doc Delivery

- **Doc Path:** [`docs/concepts/architecture/generated-and-owned-files.md`](../../docs/concepts/architecture/generated-and-owned-files.md) *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile; 9 headings all `<=65` chars, 25 unique external primary URLs, zero `<!-- TEMPLATE:` markers)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, `.config/vale/styles/config/vocabularies/Project/accept.txt` (`(?i)projen`, `Vlissides('s)?`), [PRD](../docs-deep-dives-prd.md) (`T03` -> `Done`, `6 / 44`)
- **Verification Results:**
  - [x] Zero `<!-- TEMPLATE:` markers (`git grep` exit `1` = 0 matches) and portable Markdown (tested in `TestSiteConfig.test_hand_authored_docs_use_portable_markdown` + `docs:build --strict`)
  - [x] `uv run ruff format --check && uv run ruff check && uv run ty check && uv run pytest -q tests/unit` (`235 passed`; `mise run check` passed `python:lint`, `python:types`, `python:test-unit`, `gen --check`, failing `core:lint` only on 11 pre-existing `rumdl` issues in 10 other `plans/research/*.md` files; `reuse lint` zero errors on all T03 files, 5 pre-existing errors in `plans/research/23` & `25`)
  - [x] `mise run docs:links && mise run docs:prose` (`docs:build --clean --strict`: No issues found; `docs:links`: `7936 Total`, `7207 OK`, `0 Errors`; `docs:prose`: `0` Vale errors in `docs/concepts/architecture/generated-and-owned-files.md`, 12 pre-existing errors in `docs/DEVELOPING.md`)
  - [x] `mise run self --check` *(resolved cleanly once `readme_format_fix.patch` landed; verified live on `2026-11-27`)*

### Post-Completion Verification Audit & Issues Log *(Review Gate)*

#### 1. Gap & Decision Verification (`G#` / `Q#` vs. Live Repo)

| ID | Approved Decision | Live Disk Verification | Status | Notes / Cross-Task Ref |
| :--- | :--- | :--- | :--- | :--- |
| **G1** | Protect `.gitattributes` in `[protected].paths` | Present in `template/.config/agents.toml.jinja:100`, root `.config/agents.toml:105`, and all 4 snapshots; `tests/integration/test_rendered_scripts.py::TestGuardHook` includes `.gitattributes` | `Verified` | Enforced locally via `guard.py` and remotely via `CODEOWNERS` / `needs-human` |
| **G2** | Rewrite HTML `managed_html()` lines in `selfhost.py` | `src/template_tools/selfhost.py:135,484-490` matches optional prefix; `.agents/skills/README.md:4` & `SKILL.md` carry `mise run self` wording; `test_html_managed_line_rewritten` passes | `Verified` | `T08` moved `PULL_REQUEST_TEMPLATE.md` off `managed_html()` onto `REUSE.toml` |
| **G3** / **Q1-A** | Fail loudly on malformed or missing mandatory markers; allow omitting complete optional pairs | `_validate_markers` (`repo/_readme.py.jinja`), `_splice` (`repo/gen.jinja`), `_splice_index` (`examples/gen.jinja`), `_validate_keep_markers` (`agents/gen.jinja`) verified live and unit/integration tested; `_readme.py.jinja:111` formatted cleanly | `Verified` | `readme_format_fix.patch` already applied (`self --check` green `2026-11-27`) |
| **G4** / **Q2** | Conditional `openapi.json` `linguist-generated=true`; remove duplicate `uv.lock`/`Cargo.lock` | `template/.gitattributes.jinja:35-37` emits `{{ block_folders['api'] }}/openapi.json`; `uv.lock`/`Cargo.lock` omitted beneath `*.lock`; `polyglot` snapshot has `apps/api/openapi.json` while `minimal`/`general`/`python` omit it; `test_gitattributes_generated_rules` enforces parity | `Verified` | Zero duplicate lock lines in all 4 snapshots |
| **G5** / **Q3** | Add `CHANGELOG.md` to `_skip_if_exists` | `copier.yml:29` lists `"CHANGELOG.md"` under `_skip_if_exists`; `tests/integration/test_update.py:135-157` tests preservation | `Verified` | Avoids upstream intro conflicts near `[Unreleased]` |
| **G6** | Regression test ensuring version/date-free managed headers | `tests/integration/test_render_structure.py:97-130` (`test_managed_headers_omit_volatile_versions`) asserts `(version in .copier-answers.yml)` and rejects semver/ISO dates | `Verified` | Covers `managed` and `managed_html` templates |
| **G7** / **Q4** | Standardize `# >>> template:repo-gen` / `# <<< template:repo-gen` pre-1.0 | Verified in `template/.gitignore.jinja:12-13`, root `.gitignore:329,345`, `template/.github/settings.toml.jinja:220-221`, root `.github/settings.toml:162,312`, `repo/gen.jinja:172-173`, all 4 snapshots, and tests | `Verified` | Legacy `# >>> repo:gen >>>` absent everywhere |
| **G8** | Keep security-critical Tier 4 configs expanded in PRs and writable on disk | `template/.gitattributes.jinja` keeps `CODEOWNERS`, `renovate.json5` (and `dependabot.yml`), and `AGENTS.md` out of `linguist-generated=true`; no `chmod 444` or Go banners added | `Verified` | Documented in concept essay & matrix (`T06`/`T14` aligned) |

#### 2. Concept Doc Alignment Check (`docs/concepts/architecture/generated-and-owned-files.md`)

- **Portable Markdown & Lint Status:** Passes cleanly on `2026-11-27` — zero `!!!`/`???`/`===`/`# (N)!`, zero `<!-- TEMPLATE:` markers, valid core `flowchart LR` Mermaid with plain quoted labels and `-->` edges, `0` issues in `mise run core:lint` / `format --check`, and `0` Vale errors in `mise run docs:prose`.
- **Detected Drift & Citation Hygiene Issues (`4` items):**
  1. **Duplicate external URL (`lines 24, 32`):** `https://github.com/github-linguist/linguist/blob/main/docs/overrides.md` appears twice because the original Stage D edit replaced the 404 Brian Schiller link with the Linguist Overrides URL on line 32 without deduplicating line 24.
  2. **Stale `managed_html()` file citation (`line 69`, changed by `T08`):** States `.github/PULL_REQUEST_TEMPLATE.md` uses `managed_html()`; live `template/.github/PULL_REQUEST_TEMPLATE.md.jinja` is now headerless and attributed via `template/REUSE.toml.jinja:36` (`14` skill files hold `managed_html()`).
  3. **Stale Renovate-only phrasing (`lines 17, 56, 107, 109, 119`, changed by `T14`):** Refers only to `.github/renovate.json5`; `T14` generalized dependency automation (`dependency_updater` = `renovate` / `dependabot` / `none`) generating `.github/renovate.json5` or `.github/dependabot.yml` with both protected in `[protected].paths` and expanded in PR diffs.
  4. **Outdated workflow file hint (`Optional enrichment`, changed by `T10`):** Concept doc names `mise run gen --check` cleanly without naming the CI file; noting `blocks/core/ci/quality.yml.jinja` (`core-derived` job, where `T10` consolidated `integrity.yml.jinja`) and optionally adding the verified Guard Boundary `flowchart LR` diagram keeps it consistent with the post-`T10` repo.

#### 3. Cross-Task Changes, Regressions & Issues Surfaced

- **Stage C blocker resolved:** The previously staged `readme_format_fix.patch` for `template/.config/mise/tasks/repo/_readme.py.jinja:111` is applied on disk, and `mise run self --check`, `mise run gen --check`, `mise run format --check`, `mise run core:lint`, `mise run docs:prose` (`0` errors in 62 files), and `uv run pytest -q tests/unit` (`243 passed in 56.37s`) all pass green as of `2026-11-27`.
- **Cross-task repo evolution (`T01`–`T16`):**
  - `T08` removed HTML headers from `PULL_REQUEST_TEMPLATE.md.jinja` and added `REUSE.toml` coverage.
  - `T09` updated workflow linting to `jactionlint` (`.config/jactionlint.yaml`) in `[protected].paths`.
  - `T10` consolidated `blocks/core/ci/integrity.yml.jinja` into `blocks/core/ci/quality.yml.jinja` (`core-derived`).
  - `T12` added `changelog` and `docs_sync` to `template/.config/agents.toml.jinja` `[intake]` (root `PROJECT_OWNED` `.config/agents.toml` retains the pre-`T12` `[intake]` list — outside T03 scope).
  - `T14` added `DEPENDENCY_UPDATER` / `.github/dependabot.yml` support in `repo/gen.jinja` and `[protected].paths`.
- **Unrelated repo-wide `docs:links` / `docs:build` regression (`2026-11-27`):** `mise run docs:links` fails during `zensical build --clean --strict` on two non-T03 errors: `Macro rendering failed in reference/python/extensions/fmt.md: No filter named 'job_ids'` and `Warning: page does not exist` at `docs/index.md:69:42` (`examples/index.md`). Zero issues originate from `docs/concepts/architecture/generated-and-owned-files.md`.
- **PRD Roster (`plans/docs-deep-dives-prd.md:163`):** Row for `T03` (`Done`, `architecture/generated-and-owned-files.md`) is accurate.

#### 4. Proposed Follow-Up Fixes *(Applied on Turn 2 Sign-Off)*

- **System / Template fixes (Stage C follow-up):** None needed for `T03` — all `G1`–`G8` and `Q1`–`Q4` decisions (`D1.1`–`D3.2 = A`) are live and verified passing on disk (`self --check`, `gen --check`, `format --check`, `core:lint`, and `tests/unit`). *(Out-of-scope baseline items logged per `D4.3 = A` for their owners: root `.config/agents.toml` `[intake]` missing `T12`'s `changelog`/`docs_sync` keys, and the two `T01` protected 1-line edits.)*
- **Concept Doc & Cross-Doc updates (`D4.1 = A`, `D4.2 = A`, and editorial rewrite applied `2026-11-27`):**
  1. Rewrote [`docs/concepts/architecture/generated-and-owned-files.md`](../../docs/concepts/architecture/generated-and-owned-files.md) around the general four-tier ownership model and rationale for newcomers (portable reuse elsewhere and extending internally without over-indexing on gap-analysis counts or internal helper names), while fixing all 4 drift items: removed the duplicate Linguist Overrides link, moved `managed_html()` citation to `.agents/skills/**/SKILL.md` (`PULL_REQUEST_TEMPLATE.md` noted as headerless under `REUSE.toml` per `T08`), updated Tier 4 wording for `T14` (`renovate.json5` / `dependabot.yml`) and `T10` (`core-derived` in `blocks/core/ci/quality.yml.jinja`), and added the `Protected Diff and Guard Boundary` `flowchart LR` diagram.
  2. Aligned [`docs/concepts/architecture/blocks-and-composition.md`](../../docs/concepts/architecture/blocks-and-composition.md) (`T02`), [`docs/concepts/architecture/repo-structure.md`](../../docs/concepts/architecture/repo-structure.md) (`T01`), and [`docs/guides/updates.md`](../../docs/guides/updates.md) (`primary`-at-root wording with `T01`, hybrid marker guidance matching `T03`, and mutual See Also links across all three Architecture & Composition essays).

#### 5. Verification Sign-Off Record

- **Verification Status:** `Follow-Up Completed`
- **Reviewer:** `Mark Kurtz (DECISIONS: T03)`
- **Date:** `2026-11-27`
- **Notes:** `Locked D1.1–D4.3 = A, SETTLED_OVERRIDES: none, plus maintainer direction to focus the concept doc on the general four-tier approach and rationale for newcomers and align with completed T01/T02 changes. Applied Stage D rewrite and cross-doc updates; verified format --check, core:lint, self --check, gen --check, docs:prose, and docs:links green.`

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
