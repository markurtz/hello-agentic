---
title: "Changelogs, Tag Versioning, and Project Metadata"
description: "How markurtz/hello-agentic connects Conventional Commit PRs, Keep a Changelog narratives, tag-derived package versions, and single-source CITATION.cff metadata across polyglot repositories."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Changelogs, Tag Versioning, and Project Metadata

Release metadata breaks down whenever humans and build tools maintain parallel truths: package manifests carry stale hardcoded numbers, changelogs turn into unfiltered commit dumps, source tarballs fail to resolve their version outside Git, and citation files drift away from package catalogs. Rather than treating release notes, version calculation, and machine-readable metadata as unrelated chores, treating them as one connected pipeline keeps every release consistent across languages and discovery platforms:

- **One Git tag drives every package version:** Deriving Python versions with `gitversioned` and stamping workspace manifests (`Cargo.toml`, `package.json`) ephemerally at build time removes version-bump commit noise on `main`, while a standard three-line `.git_archival.txt` preserves version resolution in source tarballs without mutating archive checksums.
- **Human-written changelogs sit downstream of structured PR titles:** Squash-merged pull requests carry [Conventional Commits `1.0.0`](https://www.conventionalcommits.org/en/v1.0.0/) metadata into a [Keep a Changelog `1.1.0`](https://keepachangelog.com/en/1.1.0/) narrative checked by both `rumdl` Markdown linting and pre-tag ISO date verification.
- **One validated `CITATION.cff` feeds every downstream metadata format:** Maintaining [Citation File Format `1.2.0`](https://citation-file-format.github.io/) as the canonical source lets a zero-dependency generator emit synchronized `README.md` BibTeX citations, `codemeta.json`, `publiccode.yml`, and OpenSSF Security Insights records.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Contributors learning how versions and release notes flow from pull requests to tags, maintainers preparing or automating releases, and engineering teams adapting or extending this lifecycle internally.
> - **Core Surface:** `CHANGELOG.md`, `CITATION.cff`, `.git_archival.txt`, `DEVELOPING.md`, `.config/rumdl.toml`, `.config/yamllint.yaml`, `.github/workflows/{pr-hygiene,release-manual,release-pr,agent-changelog}.*`, `.config/mise/tasks/release/*`, and `.config/mise/tasks/repo/_metadata.py`.
> - **Standards & Specifications:** [Keep a Changelog `1.1.0`](https://keepachangelog.com/en/1.1.0/), [Semantic Versioning `2.0.0`](https://semver.org/spec/v2.0.0.html), [PEP 440](https://peps.python.org/pep-0440/), [Conventional Commits `1.0.0`](https://raw.githubusercontent.com/conventional-commits/conventionalcommits.org/master/content/v1.0.0/index.md), [Scientific Python SPEC 0](https://scientific-python.org/specs/spec-0000/), [OpenSSF OSPS Baseline `v2026.08.28`](https://baseline.openssf.org/versions/2026-08-28) (`OSPS-BR-04.01`), [Citation File Format `1.2.0`](https://raw.githubusercontent.com/citation-file-format/citation-file-format/1.2.0/schema-guide.md), [CodeMeta `4.0`](https://github.com/codemeta/codemeta/releases/tag/4.0), and [`publiccode.yml` `v0.8.0`](https://github.com/publiccodeyml/publiccode.yml/releases/tag/v0.8.0).

## Why Changelogs, Tags, and Metadata Belong in One Lifecycle

Teams often bolt changelog scripts, version bumpers, and citation files onto a repository months apart. Empirical evidence and ecosystem incidents show four recurring failure modes when those pieces evolve independently:

- **Silent compatibility breakage in version numbers:** Longitudinal studies across npm, Cargo, Maven, and RubyGems find that breaking changes routinely ship in non-major releases while projects stay in `0.y.z` indefinitely ([Raemaekers et al., *JSS* 2017](https://doi.org/10.1016/j.jss.2016.04.008); [Decan & Mens, *IEEE TSE* 2021](https://doi.org/10.1109/tse.2019.2918315); [Ochoa et al., *EMSE* 2022](https://doi.org/10.1007/s10664-021-10052-y)). Pairing explicit upgrade rules in `docs/project/versioning.md` with workspace checks like `cargo-semver-checks` and mandatory `Migrations` notes turns version numbers into reliable contracts.
- **Archive checksum instability outside `.git`:** During GitHub's January 2023 Git `2.38` upgrade, dynamic `/archive/refs/tags/` tarballs shifted SHA-256 digests across downstream build systems until [GitHub's source-archive postmortem](https://github.blog/open-source/git/update-on-the-future-stability-of-source-code-archives-and-hashes/) advised uploading immutable release tarballs alongside explicit digests. Equally important, [`setuptools-scm` archival guidance](https://raw.githubusercontent.com/pypa/setuptools-scm/main/docs/usage.md) warns against embedding `$Format:%D$` (`ref-names`) inside `.git_archival.txt` because advancing branch tips mutate previously tagged archive contents over time.
- **Release notes detached from user upgrades and security audits:** Raw commit logs bury breaking changes under refactors and dependency churn, failing [OSPS Baseline `OSPS-BR-04.01`](https://baseline.openssf.org/versions/2026-08-28) expectations for clear functional and security release logs.
- **Metadata drift across academic and public catalogs:** Hand-editing `codemeta.json`, `publiccode.yml`, `README.md` BibTeX, and `CITATION.cff` separately causes software versions, authors, and `preferred-citation` entries to diverge from GitHub's native citation panel.

## How the Lifecycle Works

Pull requests, release tags, changelog validation, and exchange-metadata generation connect in one linear flow with clear ownership at every boundary:

```mermaid
flowchart LR
    pr["PR opens with Conventional Commit title"] --> hygiene["pr-hygiene gate checks title and Migration section"]
    hygiene --> prep["Maintainer or release-pr curates dated CHANGELOG heading"]
    prep --> cff["Release prep stamps CITATION.cff and runs repo:gen"]
    cff --> verify["release:verify validates SemVer and YYYY-MM-DD date"]
    verify --> tag["Protected vX.Y.Z tag on main starts release pipeline"]
    tag --> build["gitversioned and release:stamp resolve package versions"]
    tag --> meta["repo:gen syncs CodeMeta 4.0 publiccode 0 and Insights"]
```

### Tag-Derived Versioning and Compatibility Contracts

At rest on `main`, repositories store zero static release numbers in Python or polyglot workspace manifests so branch commits never create merge conflicts or rebase churn:

- **SemVer contract and pre-release Python mapping:** Tags follow strict `vX.Y.Z` (and `-alpha.N`, `-beta.N`, `-rc.N` pre-releases) under [SemVer `2.0.0`](https://semver.org/spec/v2.0.0.html), while Python wheels and source distributions normalize pre-releases automatically to `aN`, `bN`, and `rcN` for [PEP 440](https://peps.python.org/pep-0440/) compliance. Repositories also publish clear compatibility promises upfront: pre-`1.0` `0.y.z` minor bumps may introduce breaking changes (with documented migrations), `1.0+` deprecations and security fixes support one minor line, and older language runtimes retire along predictable minor boundaries modeled on [Scientific Python SPEC 0](https://scientific-python.org/specs/spec-0000/).
- **Hatchling + `gitversioned` with standard `.git_archival.txt`:** Shared Python configuration in `includes/python.jinja` wires Hatchling to `gitversioned` (`dynamic = ["version"]`), writing a gitignored `version.py` at build time. When source tarballs build without `.git/`, `.git_archival.txt` paired with `.gitattributes` `export-subst` supplies the checksum-stable three-line standard (`node`, `node-date`, `describe-name`), omitting branch `ref-names` (`$Format:%D$`) so archive digests remain reproducible (pinned at `gitversioned` `0.3.1` until an upstream `> 0.3.1` release adds native parser support for that three-line triad).
- **Ephemeral `0.0.0` stamping for compiled workspaces:** Cargo crates (`Cargo.toml`), npm/WebAssembly packages, and service manifests hold `0.0.0` on `main`. During tagged release builds, `release:stamp` injects the verified release version into working-tree copies purely for packaging without creating extra release commits.

### Human Changelogs, PR Hygiene, and Release Preparation

Clean release notes depend on lightweight capture at pull-request time paired with intentional editing before a tag is created:

- **PR title gate on minimal runners:** `.github/workflows/pr-hygiene.yml` runs on `ubuntu-slim` with read-only permissions and `cache-mode: none`. It validates Conventional Commit titles (`feat`, `fix`, `perf`, `refactor`, `docs`, `test`, `build`, `ci`, `chore`, `revert`, `deprecate`, `release`) with `requireScope: false` — encouraging block scopes when helpful while never blocking cross-cutting pull requests — and checks `## Description`, `## Type of Change`, `## Use of AI`, and `## Migration` (for `!` breaking titles) without restarting code build jobs on title edits.
- **Separation of contributor and maintainer roles:** External contributors never touch `CHANGELOG.md` directly in pull requests, avoiding parallel-PR merge conflicts in `[Unreleased]`; instead, their PR titles and `## Migration` descriptions supply the raw record. Before automated `release-pr.yml` (`RELEASE_PR_ENABLED=true`) is turned on, maintainers (and local agents working on their behalf) curate `[Unreleased]` and promote it into a dated section for review.
- **Strict Keep a Changelog `1.1.0`, `rumdl` checks, and ISO date enforcement:** `CHANGELOG.md` uses scoped `### <scope>` headings and Keep a Changelog's six ordered buckets (`Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, `Security`) plus `Migrations`, bottom comparison links (`[Unreleased]: .../compare/...`), and `rumdl` Markdown linting (with `[MD024] siblings-only = true` allowing repeated subheadings across releases). Before any tag is created or published, `release:verify` runs a POSIX-portable check rejecting undated headings or `[YANKED]` release sections unless they match `## [X.Y.Z] - YYYY-MM-DD` with non-empty notes.
- **Two release triggers built for incremental maturity:** Permanent break-glass `release-manual.yml` verifies the dated `CHANGELOG.md` section and mints a short-lived GitHub App token (`Bots App`) to tag `main`, while `release-pr.yml` plus opt-in `agent-changelog.md` provide automated `release/next` pull request curation behind `RELEASE_PR_ENABLED=true`.

### Single-Source Citation and Exchange Metadata

Human contributors maintain only [`CITATION.cff`](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-citation-files) (`1.2.0`); every machine-readable exchange artifact derives from it:

- **Prompt and lint validation with zero extra heavy tools:** When generating a repository, `copier.yml` validates any optional `preferred_citation` paper mapping for required CFF `1.2.0` keys (`type`, `title`, and non-empty `authors`), and `core:lint` includes `CITATION.cff` in its strict `yamllint` pass alongside `*.yml` and `*.yaml`.
- **Standard-library `repo:gen` fan-out (`pre-setup` safe):** `.config/mise/tasks/repo/_metadata.py` and `_readme.py` run using Python's standard library alone — requiring no installed virtual environment or third-party YAML binaries — so drift checks and regeneration work immediately in fresh checkouts and containers:
  - **`README.md` Citation region:** Emits a fenced BibTeX entry honoring `preferred-citation` (`@article`, `@inproceedings`, `@book`, `@misc`) when set and `@software` otherwise, staying consistent with GitHub's native citation widget.
  - **`codemeta.json` (`CodeMeta 4.0`):** Emits JSON-LD using `https://w3id.org/codemeta/4.0` (`2026-09-29`, Schema.org `https://schema.org/` terms and `schema:maintainer`), software version, license, languages, and release date.
  - **`publiccode.yml` (`publiccodeYmlVersion: "0"`):** Targets [publiccode.yml `v0.8.0`](https://github.com/publiccodeyml/publiccode.yml/releases/tag/v0.8.0) using `"0"` as recommended by [`publiccodeyml/libpubliccode`](https://raw.githubusercontent.com/publiccodeyml/libpubliccode/main/parser.go) to track `0.x` releases without minor-pin deprecation warnings, flipping `developmentStatus` to `"stable"` once `CITATION.cff` carries a released version.
  - **`.github/security-insights.yml` (`2.2.0`):** Reads the newest dated `## [X.Y.Z] - YYYY-MM-DD` heading from `CHANGELOG.md` to stamp `header.last-updated` automatically alongside release distribution endpoints.

## Design Trade-Offs and Alternatives

| Choice | Adopted Approach | Main Alternative | Rationale & Trade-Off |
| :--- | :--- | :--- | :--- |
| **Versioning scheme** | SemVer `2.0.0` + PEP 440 + SPEC 0 runtime windows | [CalVer](https://calver.org/) (`YYYY.MM.DD`) or EffVer | Gives library and API consumers an explicit compatibility contract checked by `cargo-semver-checks`, at the cost of deliberate `MAJOR`/`MINOR` classification. |
| **Manifests at rest** | Tag derivation (`gitversioned`) + ephemeral `0.0.0` `release:stamp` | Committed bump PRs (`release-please`, `release-plz`) | Keeps `main` free of bump commits and merge conflicts while requiring release builds to run through tagged packaging tasks (and showing `0.0.0` in raw branch checkouts). |
| **Changelog workflow** | Keep a Changelog `1.1.0` + `Migrations`, `rumdl`, optional PR scope | News-fragment directories (`towncrier`) or auto-dumped `git-cliff` logs | Avoids fragment-file boilerplate and noisy commit dumps while relying on PR titles and maintainer release curation before tags. |
| **Metadata generation** | Stdlib `repo:gen` from `CITATION.cff` + strict `yamllint` | External schema CLIs (`cffconvert`, Go `libpubliccode`) | Keeps pre-`setup` bootstrap fast with zero extra lockfile binaries, assuming single-line YAML scalars in `CITATION.cff` (tested on generated output). |

> [!WARNING]
> **Operational Boundaries to Remember**
>
> - **Pre-`setup` scalar assumption:** Because `_metadata.py` and `_readme.py` parse `CITATION.cff` using standard-library Python before `mise run setup` installs dependencies, keep `CITATION.cff` scalars on single lines rather than multi-line YAML folded blocks (`>-`).
> - **Manual release checklist:** Until `RELEASE_PR_ENABLED=true` is active for automated release pull requests, release-prep PRs must update both `## [X.Y.Z] - YYYY-MM-DD` in `CHANGELOG.md` and `version` / `date-released` in `CITATION.cff`, then run `mise run repo:gen` so published `codemeta.json`, `publiccode.yml`, and `.github/security-insights.yml` reflect the new release.

## Adopting or Extending This Pattern

### Adapting Outside `markurtz/hello-agentic`

Any GitHub repository can adopt this lifecycle incrementally without Copier:

1. **Gate PR metadata cheaply:** Enforce Conventional Commit PR titles (allowing optional scopes and requiring migration notes on `!` breaking changes) in a standalone lightweight job (`pr-hygiene.yml`) so metadata fixes do not re-trigger expensive test matrices.
2. **Tie release tags to dated Keep a Changelog sections:** Run a pre-tag check requiring `## [X.Y.Z] - YYYY-MM-DD` with non-empty entries, and derive package versions from those tags plus a three-line checksum-stable `.git_archival.txt` (`node`, `node-date`, `describe-name` with `export-subst`).
3. **Treat `CITATION.cff` as your single metadata source:** Keep `CITATION.cff` `1.2.0` human-edited, lint it with `yamllint`, and generate `codemeta.json` (`4.0`), `publiccode.yml` (`"0"`), BibTeX snippets, and security metadata in one idempotent drift-checked script.

### Extending Internally in `markurtz/hello-agentic`

Within repositories generated from `markurtz/hello-agentic`:

- **Customize scopes, preferred citations, and compatibility docs:** Extend `includes/ci.jinja` `title_scopes` when adding new blocks, set `preferred_citation` (with `type`, `title`, and non-empty `authors`) via `copier update --data ...` (or edit `preferred-citation` directly in `CITATION.cff`, never editing `.copier-answers.yml` by hand), and tailor project support windows in `docs/project/versioning.md` and `docs/project/upgrade.md`.
- **Switch between manual and automated release PRs:** Set the repository variable `RELEASE_PR_ENABLED=true` (and opt into `agent_intake` `changelog`) once `gitversioned` supports `release-pr`, while keeping `.github/workflows/release-manual.yml` available for emergency tags.

## See Also and References

- **Companion concepts:** [Concepts Hub](../index.md) · [Four-Tier File Ownership](../architecture/generated-and-owned-files.md) · [`README.md` Design](readme.md) · [`DEVELOPING.md` Manual](developing.md) · [Contributing and PR Experience](contributing-and-pr-experience.md) · [Governance and Maintainers](governance-and-maintainers.md) · [Staged CI Pipeline](../workflows/ci-pipeline-and-pr-checks.md) · [Release Engineering and Trusted Publishing](../workflows/release-workflows.md) · [Security and OSPS Baseline](../tooling/security-and-osps-baseline.md)
- **Repository policy and operational guides:** [Versioning Policy](../../project/versioning.md) · [Upgrade Guide](../../project/upgrade.md) · [Changelog](../../project/changelog.md)
- **Primary upstream references:** [GitHub Citation Files Documentation](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-citation-files) · [`publiccodeyml/libpubliccode` `parser.go`](https://raw.githubusercontent.com/publiccodeyml/libpubliccode/main/parser.go) · [`markurtz/git-versioned`](https://raw.githubusercontent.com/markurtz/git-versioned/main/README.md) · [`CodeMeta 4.0` JSON-LD Context](https://github.com/codemeta/codemeta/blob/master/codemeta.jsonld)
