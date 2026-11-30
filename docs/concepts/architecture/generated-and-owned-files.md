---
title: "The Four-Tier File Ownership Model"
description: "Why markurtz/template separates files into template-managed, project-owned, hybrid-region, and derived tiers to end update conflicts and silent drift."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# The Four-Tier File Ownership Model

Repository templates rarely fail on day one—they fail six months later when downstream projects pull an upstream improvement and collide with three-way merge conflicts across `CHANGELOG.md`, `README.md`, tool configs, and generated automation. Rather than treating every generated path identically, `markurtz/template` routes every file by **who writes it next**, dividing the repository into four explicit ownership tiers plus gitignored build outputs.

- **Separate change mechanisms by writer:** Template-vendored automation merges via Copier, write-once files stay untouched after creation, hybrid community docs isolate machine-owned slices from human prose, and derived configs regenerate deterministically from canonical sources.
- **Keep managed banners free of volatile metadata:** Storing template provenance once in `.copier-answers.yml` instead of stamping versions or dates into per-file headers eliminates adjacent-line conflicts across dozens of files on every release.
- **Verify derived plumbing and guard `.gitattributes`:** Mandatory CI `--check` gates catch drift in committed automation while keeping high-risk configs (`CODEOWNERS`, dependency update rules, `AGENTS.md`) visible in PR diffs and protecting `.gitattributes` from unreviewed edits.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Engineers designing reusable project templates, platform teams standardizing multi-repo governance, and newcomers working inside or extending `markurtz/template`.
> - **Core Pattern:** Explicit four-tier ownership across template-vendored, write-once, hybrid-region, and CI-gated derived files.
> - **Standards and Tooling:** [Copier `v9.19.1`](https://github.com/copier-org/copier/releases), [`copier-template-extensions` `0.3.4`](https://pypi.org/project/copier-template-extensions/), [FSFE REUSE `3.3`](https://reuse.software/spec-3.3/), [Git `gitattributes(5)`](https://git-scm.com/docs/gitattributes), [GitHub Linguist Overrides](https://github.com/github-linguist/linguist/blob/main/docs/overrides.md), and the [Generation Gap Pattern](https://martinfowler.com/dslCatalog/generationGap.html).

## Why Uniform File Ownership Breaks Down

Scaffolding tools that treat every rendered file as either one-shot boilerplate or permanently template-owned run into four predictable failure modes as repositories mature:

- **Adjacent-line three-way merge fatigue:** Because [Copier's update engine](https://copier.readthedocs.io/en/stable/updating/) computes Git three-way diffs against the commit recorded in `.copier-answers.yml`, embedding a release version or date at the top of every file guarantees merge conflicts near line 1 whenever a downstream project customizes a file.
- **Silent drift in committed derived configs:** Active open-source repositories avoid hand-maintaining generated plumbing by validating committed outputs deterministically—such as `hack/verify-codegen.sh` in [`kubernetes/kubernetes`](https://github.com/kubernetes/kubernetes/blob/master/.gitattributes), `cargo xtask codegen` (`ensure_file_contents`) in [`rust-lang/rust-analyzer`](https://github.com/rust-lang/rust-analyzer/blob/master/xtask/src/codegen.rs), and `cargo dev generate-all` in [`astral-sh/ruff`](https://github.com/astral-sh/ruff/blob/main/.gitattributes), alongside collapsed schemas like `uv.schema.json` in [`astral-sh/uv`](https://github.com/astral-sh/uv/blob/main/.gitattributes). Without strict validation, missing or half-deleted region markers silently freeze stale documentation while CI stays green.
- **Template engines and `.gitattributes` are security boundaries:** Four 2026 Copier advisories—[`CVE-2026-23968`](https://github.com/copier-org/copier/security/advisories/GHSA-xjhm-gp88-8pfx) (`9.11.2`), [`CVE-2026-23986`](https://nvd.nist.gov/vuln/detail/CVE-2026-23986) (`9.11.2`), [`CVE-2026-34726`](https://nvd.nist.gov/vuln/detail/CVE-2026-34726) (`9.14.1`), and [`CVE-2026-34730`](https://nvd.nist.gov/vuln/detail/CVE-2026-34730) (`9.14.1`)—plus Git argument injection resolved in [`v9.19.0`](https://copier.readthedocs.io/en/stable/changelog/) show that template paths and hooks need pinned versions and explicit trust boundaries. Likewise, `linguist-generated=true` collapses matching files behind PR accordions on GitHub, so unprotected edits to `.gitattributes` or security configs risk hiding impactful diffs from reviewers.
- **Automated update bots amplify weak boundaries:** When projects wire up the [Renovate `copier` manager](https://docs.renovatebot.com/modules/manager/copier/) with post-upgrade regeneration tasks, imprecise skip rules overwrite release histories or trip over operational quirks such as missing templated updates ([`renovate#34891`](https://github.com/renovatebot/renovate/issues/34891)).

Projects such as [`scientific-python/cookie`](https://github.com/scientific-python/cookie) demonstrate how `.copier-answers.yml` pairs cleanly with repository conformance checks. `markurtz/template` extends that baseline by combining mergeable template files with deterministic in-repo generators across four clear tiers.

## How the Four-Tier Ownership Model Works

When deciding where any new or existing file belongs, the model asks a single question: **who should write this file next—the upstream template, project maintainers, an in-file splice, or a deterministic generator?**

```mermaid
flowchart LR
    tpl["Template Release"] --> t1["Tier 1 Copier Merge"]
    tpl --> t2["Tier 2 Write Once"]
    tpl --> t3["Tier 3 Hybrid Docs"]
    gen["mise run gen"] --> t3
    gen --> t4["Tier 4 Derived Configs"]
    t3 --> chk["CI core-derived gen --check"]
    t4 --> chk
    build["Local Builds"] --> ephem["Gitignored Outputs"]
```

| Tier | Representative Files | Primary Writer | Update & Conflict Strategy | Drift / Integrity Guard |
| :--- | :--- | :--- | :--- | :--- |
| **Tier 1: Template-managed** | Workflows, actions, `.config/mise/tasks/`, linters, skills | Upstream `copier update` or `mise run self` | Git 3-way merge (`--conflict inline`) | `mise run self --check`, pinned workflows |
| **Tier 2: Project-owned** | `CHANGELOG.md`, `ROADMAP.md`, `.config/mise/conf.d/*.toml`, source code | Project maintainers & developers | `_skip_if_exists` or `mise run template:strip` | Never overwritten once created |
| **Tier 3: Hybrid regions** | `README.md`, `DEVELOPING.md`, policies, `GOVERNANCE.md`, `MAINTAINERS.md`, `.gitignore`, `.github/settings.toml`, `AGENTS.md`, `NOTICE` | Human prose + `mise run gen` markers | Empty/seeded markers at copy; fail-loudly splices | Balanced marker parser + `mise run gen --check` |
| **Tier 4: Fully derived** | `.github/CODEOWNERS`, `renovate.json5` / `dependabot.yml`, `filters.yml`, `labeler.yml`, `SECRETS.md`, provider JSON, `openapi.json`, `*.pyi` | Deterministic generators & schema exporters | 100% overwritten from `.config/*.toml` and code | CI `core-derived` (`gen --check`) + block checks |
| **Ephemeral (`gitignored`)** | `site/`, `dist/`, `.coverage`, generated client build artifacts | Build tools at test, build, or deploy time | Excluded from Git history | `REUSE.toml` `override` annotations for caches |

### 1. Tier 1: Template-Managed Files and Version-Free Headers

Tier 1 delivers shared CI workflows, actions, scanner configurations, task runners, and modular `.agents/skills/`. Comment-capable Tier 1 files start with a version-free ownership banner generated from shared Jinja macros:

```text
# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the <project> project
# Managed by markurtz/template (version in .copier-answers.yml) — local edits are kept by copier update but may conflict
```

- **Zero volatile metadata in headers:** Neither single-line (`#`, `//`) banners nor HTML banners (used by `.agents/skills/**/SKILL.md`) embed release versions or generation timestamps, and integration checks fail any template change that reintroduces them. `.copier-answers.yml` remains the single source of truth for template provenance, so upgrades never touch lines solely to bump a version comment.
- **Files without inline headers covered declaratively:** Files whose comments leak directly into user UI or break tool parsers—such as `.github/PULL_REQUEST_TEMPLATE.md`, copied verbatim by GitHub into pull request descriptions—omit inline headers and receive license and copyright attribution through `REUSE.toml` instead.
- **Patched engine and self-hosting parity:** The template pins Copier `9.19.1` with `copier-template-extensions` `0.3.4` and uses Copier's current `command:` migration format. Because `markurtz/template` is itself rendered from its own template (`.config/self.yml`), `mise run self` keeps root Tier 1 files synchronized with the render—including rewriting HTML `<!-- Managed by ... -->` banners to reference `mise run self`—and `mise run self --check` fails CI if root managed files drift.

### 2. Tier 2: Project-Owned Files and Write-Once Seeding

Files that diverge as soon as a repository begins shipping releases, adding code, or customizing environments receive standard `SPDX` headers and stay untouched after initial creation through three [Copier configuration](https://copier.readthedocs.io/en/stable/configuring/) and lifecycle controls:

- **Write-once skip lists (`_skip_if_exists`):** `copier.yml` lists per-block tool pin files (`.config/mise/conf.d/*.toml`, subsequently updated by dependency bots), the Vale project vocabulary (`.config/vale/styles/config/vocabularies/Project/accept.txt`), `.git-blame-ignore-revs`, `.github/FUNDING.yml`, `.github/DISCUSSION_TEMPLATE/*`, `ROADMAP.md`, `ADOPTERS.md`, and `CHANGELOG.md` so `copier update` never clobbers downstream history or provokes conflicts near `[Unreleased]`.
- **Bootstrap-once lockfiles (`_tasks`):** Language and tool lockfiles (`uv.lock`, `Cargo.lock`, desktop crate lockfiles, `pnpm-lock.yaml`, and `.config/mise/mise.lock`) generate during initial `copier copy` rather than living inside `template/`, keeping dependency resolution owned by each repository.
- **One-command showcase cleanup (`template:strip`):** Starter example code lets new renders pass CI out of the box; running `mise run template:strip` removes files tagged with `template:demo-file` and deletes demo regions cleanly with balanced-marker validation.

### 3. Tier 3: Hybrid Documents and Fail-Loudly Region Splices

Following Vlissides' Generation Gap principle, `markurtz/template` generates standalone derived files whenever ecosystem tooling permits. In-file protected regions are reserved strictly for single-file community and Git conventions (`README.md`, `DEVELOPING.md`, `.github/` policies including `.github/CODE_OF_CONDUCT.md`'s `conduct` contact block, `GOVERNANCE.md`, `MAINTAINERS.md`, `examples/README.md`, `.gitignore`, `.github/settings.toml`, `AGENTS.md`, and `NOTICE`) where splitting files would break forge presentation or parser discovery.

All comment-capable hybrid files use uniform `template:<name>` delimiters matching their file syntax:

```markdown
<!-- Write project prose freely outside markers; `mise run gen` owns only the interior. -->
<!-- >>> template:badges -->
<!-- <<< template:badges -->
```

```toml
# In .gitignore and .github/settings.toml where `#` is the comment token:
# >>> template:repo-gen
# <<< template:repo-gen
```

Three design choices keep hybrid regions predictable over a repository's lifetime:

1. **Fail loudly on corrupted markers:** Silent regex fallbacks mask merge mistakes, freezing stale tables while `mise run gen --check` exits `0`. All region splicers ignore fenced code blocks and fail non-zero on unclosed, unexpected closing, mismatched, nested, or duplicate markers. Optional documentation sections in `README.md` or community policies (plus optional `# >>> template:release-reviewers` blocks in legacy `.github/settings.toml` files) can degrade cleanly or be removed intentionally by deleting an entire start/end pair, whereas `.gitignore`, mandatory `# >>> template:repo-gen` blocks in `.github/settings.toml`, and rendered `examples/README.md` require their markers to remain present.
2. **Inverted ownership in `AGENTS.md`:** Because almost all of `AGENTS.md` derives from `mise` task metadata, `.config/agents.toml`, and `.agents/skills/`, `agents:gen` regenerates the file around explicit opt-in human blocks delimited by `<!-- agents:keep:<id> -->` / `<!-- /agents:keep:<id> -->`.
3. **Heading split in `NOTICE`:** Because Apache 2.0 `NOTICE` files cannot carry comment markers safely, dependency attribution updates splice below a `Third-party components` heading divider while keeping top-level copyright statements intact.

### 4. Tier 4: Derived Plumbing, CI Gates, and Diff Hygiene

Tier 4 files contain zero manual edits and regenerate deterministically from `.config/blocks.toml`, `.config/agents.toml`, `.config/community.toml`, `CITATION.cff`, `.env.example`, lockfiles, and application source:

- **Committed vs. gitignored derived outputs:** Files consumed directly by GitHub, dependency bots, coding agents, or tools without running a build (`.github/CODEOWNERS`, `.github/renovate.json5` or `.github/dependabot.yml`, `.github/filters.yml`, `.github/labeler.yml`, `.github/SECRETS.md`, `.github/security-insights.yml`, `codemeta.json`, `publiccode.yml`, `AGENTS.md`, provider JSON/TOML configs, compiled `agent-*.lock.yml`, conditional OpenAPI schemas, and `.pyi` stubs) stay committed and are gated on every pull request by the `core-derived` job (`mise run gen --check` in `blocks/core/ci/quality.yml.jinja`) alongside block-specific schema checks (`api:openapi --check`, `python-ext:stubs --check`, docs build verification). Pure build outputs (`site/`, `site/llms.txt`, `/packages/client/src/generated/`, `/packages/client/dist/`) live in `.gitignore`.
- **Protected diff and guard boundary:** Security-sensitive generated configs—`.github/CODEOWNERS`, `.github/renovate.json5` or `.github/dependabot.yml`, and `AGENTS.md`—stay writable on disk and are deliberately omitted from `.gitattributes` `linguist-generated=true` so reviewers always inspect permission, ownership, and bot-rule changes in pull requests. Because `.gitattributes` controls both GitHub PR collapsing and `skip-checks` lint exemptions, `.config/agents.toml` places `".gitattributes"` under `[protected].paths` alongside workflows, task scripts, and scanner configs, blocking agent writes locally via `.agents/hooks/guard.py` and requiring maintainer review via `CODEOWNERS`.

```mermaid
flowchart LR
    cfg[".config/agents.toml protected.paths"] --> guard["guard.py and CODEOWNERS"]
    guard --> attrs["Protects .gitattributes from unreviewed edits"]
    attrs --> collapse["Collapsed in PRs: lockfiles, openapi.json, .pyi, provider JSON"]
    attrs --> visible["Always expanded in PRs: CODEOWNERS, updater configs, AGENTS.md"]
```

- **Declarative REUSE 3.3 and tarball hygiene:** Files without comment syntax (`LICENSE`, `NOTICE`, lockfiles, JSON, `.pyi`, `.python-version`, `.github/PULL_REQUEST_TEMPLATE.md`) receive aggregate annotations in `REUSE.toml`, while gitignored cache directories get `precedence = "override"` so parallel `reuse lint` runs never race test caches. `.gitattributes` also deduplicates `*.lock`, collapses conditional `<api>/openapi.json` (when the `api` block is active), injects `export-subst` into `.git_archival.txt`, and marks CI, agent, editor, and test directories `export-ignore` for clean `git archive` source tarballs.

## Trade-Offs and Scope Boundaries

Choosing a four-tier Copier architecture over stricter synthesis locks or looser scaffolding optimizes for human-editable files and long-lived multi-stack upgrades:

| Design Choice | Strongest Advantage Here | Alternative Considered | Rationale and Trade-Off |
| :--- | :--- | :--- | :--- |
| **Copier + CI `gen --check` vs. full synthesis** | Keeps repositories standard and hand-editable while upgrading cleanly via three-way merges. | [`projen`](https://github.com/projen/projen) full `.projenrc.ts` synthesis + `chmod` locks | Full synthesis eliminates 3-way conflicts by banning direct file edits, but pulls a Node/TS runtime into pure-Python or Rust repositories. |
| **Writable Tier 4 + visible security diffs** | Zero cross-OS `chmod 444` churn; `CODEOWNERS`, updater configs, and `AGENTS.md` stay expanded in PRs. | [Go `DO NOT EDIT`](https://go.dev/s/generatedcode) banner + universal `linguist-generated` | Auto-collapsing every derived artifact hides high-risk permission or dependency-bot diffs without adding enforcement beyond CI `--check`. |
| **Native Copier lifecycle** | Schema-validated prompts, versioned `command:` migrations, and Renovate `copier` manager parity. | [`Cruft`](https://cruft.github.io/cruft/) (`2.16.0`) or [`actions-template-sync`](https://github.com/AndreasAugustin/actions-template-sync) | Cruft lacks native `_migrations` and has had no recent release; PR sync bots lack per-repo answers awareness and require broad tokens. |
| **Generation Gap + fail-loudly markers** | Keeps single-file community standards (`README.md`, `CONTRIBUTING.md`, `AGENTS.md`) cohesive without silent drift. | Separate files everywhere or custom `git merge` drivers | Splitting `README.md` breaks GitHub presentation; custom Git merge drivers fail silently unless configured in every local `.git/config`. |

> [!WARNING]
> **When Not to Use This Model**
>
> Skip four-tier machinery for small, single-purpose templates whose files never receive upstream updates after creation, or inside organizations standardized on a central synthesis runtime like `projen` where disallowing hand edits to configuration files is an explicit policy.

## Applying and Extending Four-Tier Ownership

### Adopting This Pattern Elsewhere

You can apply the four-tier model cleanly in any internal platform template or multi-team repository:

1. **Assign one next writer to every file:** Separate upstream-managed files, write-once seeded files (`_skip_if_exists`), hybrid community docs, and deterministically regenerated configs before adding automation.
2. **Keep managed banners version-free:** Record template versions in one answers or manifest file rather than per-file headers so template upgrades never trigger mass adjacent-line conflicts.
3. **Separate first, validate markers strictly:** Prefer standalone derived files whenever tooling permits; where single-file conventions require in-file regions, fail non-zero on unpaired or mismatched markers.
4. **Gate every committed derived file in CI:** Add deterministic `--check` commands on pull requests so generated configs read directly from Git never drift silently from their canonical sources.
5. **Pair diff collapsing with `.gitattributes` protection:** Collapse lockfiles and large generated schemas with `linguist-generated=true`, keep security-critical automation expanded, and protect `.gitattributes` in `CODEOWNERS` and agent guards.

### Extending Ownership Tiers Inside `markurtz/template`

Contributors and adopters working inside a rendered repository or adding new template capabilities follow clear day-two paths:

- **Working safely in a rendered repo:** Edit project prose freely outside `<!-- >>> template:... -->` regions, add repository-specific agent notes inside `<!-- agents:keep:<id> -->` blocks in `AGENTS.md`, remove complete optional `README.md` marker pairs when unwanted, run `mise run template:strip` to drop starter showcase code, or run `mise run template:blocks` and `mise run template:update` when changing enabled blocks or pulling template releases. Whenever derived configs change, run `mise run gen` (`mise run gen --check` verifies parity).
- **Classifying new template files:** Use `managed()` or `managed_html()` for upstream-owned tooling and skills, `spdx()` or `spdx_html()` plus `_skip_if_exists` for project-owned files seeded once, balanced `template:<name>` regions only for unavoidable single-file hybrid docs, and `REUSE.toml` + `.gitattributes` entries for schema-sized derived files or files without comment syntax (omitting security-sensitive configs from `linguist-generated=true`).

## See Also and References

- **Related documentation:** [Concepts Hub](../index.md) · [Anatomy of the Repository Structure](repo-structure.md) · [Blocks, Not Forks: Declarative Composition](blocks-and-composition.md) · [Designing `README.md`](../files/readme.md) · [Designing `DEVELOPING.md`](../files/developing.md) · [Governance and Maintainer Accountability](../files/governance-and-maintainers.md) · [Community Health Files and Organization Defaults](../files/community-health-and-org-defaults.md) · [Designing `AGENTS.md` and Multi-Provider Config](../agents/agents-md-and-provider-files.md) · [Updating Rendered Repos](../../guides/updates.md) · [Architecture Overview](../../project/architecture.md)
