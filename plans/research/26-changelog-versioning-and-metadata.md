<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T26` — Changelogs, Tag Versioning & Metadata

- **Task ID:** `T26` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/files/changelog-versioning-and-metadata.md`
- **Priority / Scope:** `P2` · `R+O`
- **Current Stage:** `Done` *(Stages A–D complete and verified)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** Approved (`2026-11-29`)

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

Modern repositories separate **human-facing upgrade narratives**, **machine-verifiable version derivation**, and **standardized project metadata** while keeping a single source of truth for each:

- **Human-curated changelogs backed by structured commit titles:** [Keep a Changelog `1.1.0`](https://keepachangelog.com/en/1.1.0/) defines `CHANGELOG.md` for humans (`Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, `Security`, ISO 8601 `YYYY-MM-DD` dates, `[YANKED]` markers, and bottom comparison link references) rather than raw `git log` dumps. Teams pair it with [Conventional Commits `1.0.0`](https://www.conventionalcommits.org/en/v1.0.0/) (`feat`, `fix`, optional scope, and `!` / `BREAKING CHANGE:` footers) on squash-merged PR titles so automation can calculate SemVer bumps and draft release sections, while [OpenSSF OSPS Baseline `v2026.08.28`](https://baseline.openssf.org/versions/2026-08-28) (`OSPS-BR-04.01`) requires every official release to ship a descriptive log of functional and security modifications.
- **Git tags as the single source of truth for package versions, with checksum-safe archive fallbacks:** Deriving build versions from Git `vX.Y.Z` tags (normalized to [PEP 440](https://peps.python.org/pep-0440/) for Python distributions and [SemVer `2.0.0`](https://semver.org/spec/v2.0.0.html) for Rust/npm/OCI) eliminates version-bump commit churn and merge conflicts. When building from a `git archive` tarball without `.git/`, `.git_archival.txt` paired with `.gitattributes` `export-subst` preserves tag/commit resolution — provided the archival template avoids `$Format:%D$` (`ref-names`), which [`setuptools-scm` archival guidance](https://raw.githubusercontent.com/pypa/setuptools-scm/main/docs/usage.md) warns can change tarball checksums as branch tips advance after a release tag is cut.
- **Explicit compatibility and runtime-drop contracts:** [SemVer `2.0.0`](https://semver.org/spec/v2.0.0.html) establishes `MAJOR.MINOR.PATCH` compatibility signaling (with projects often documenting a stricter pre-1.0 rule where `0.y.z` minor bumps carry breaking changes rather than arbitrary patch breakage) and [PEP 440](https://peps.python.org/pep-0440/) maps SemVer pre-releases (`-alpha.N`, `-beta.N`, `-rc.N` -> `aN`, `bN`, `rcN`) to valid Python wheel/sdist identifiers. [Scientific Python SPEC 0](https://scientific-python.org/specs/spec-0000/) standardizes dropping support for older Python/runtime versions on predictable minor-release boundaries.
- **Single-source citation and interoperable exchange metadata:** Maintaining `CITATION.cff` ([CFF `1.2.0`](https://raw.githubusercontent.com/citation-file-format/citation-file-format/1.2.0/schema-guide.md)) as the canonical human-edited source satisfies [GitHub's native Citation widget](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-citation-files), Zenodo, and Zotero, while deriving machine-readable exchange files (`codemeta.json` and `publiccode.yml`) automatically prevents metadata drift across formats.

### Authoritative Specifications, Standards & Frameworks

- **[Keep a Changelog `1.1.0`](https://keepachangelog.com/en/1.1.0/) ([repo `v1.1.1`](https://github.com/olivierlacan/keep-a-changelog/releases/tag/v1.1.1), `2023-03-06`):** Specifies `CHANGELOG.md`, `## [Unreleased]`, `## [X.Y.Z] - YYYY-MM-DD` (plus optional `[YANKED]`), the six ordered change types (`Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, `Security`), and reference-style comparison links (`[unreleased]: ...`, `[X.Y.Z]: ...`) at the bottom of the file.
- **[Semantic Versioning `2.0.0`](https://semver.org/spec/v2.0.0.html) ([tag `v2.0.0`](https://github.com/semver/semver/releases/tag/v2.0.0), `2013-06-18`):** Defines `MAJOR.MINOR.PATCH` plus `-pre-release` and `+build` identifiers, precedence rules, and the `0.y.z` initial-development exemption.
- **[PEP 440 — Version Identification and Dependency Specification](https://peps.python.org/pep-0440/):** Canonical Python packaging version grammar (`[N!]N(.N)*[{a|b|rc}N][.postN][.devN][+local]`) and matching operators; requires SemVer `-alpha.N` / `-beta.N` / `-rc.N` tags to normalize to `aN` / `bN` / `rcN` in wheels and sdists.
- **[Conventional Commits `1.0.0`](https://raw.githubusercontent.com/conventional-commits/conventionalcommits.org/master/content/v1.0.0/index.md) ([site](https://www.conventionalcommits.org/)):** Defines `<type>[optional scope][!]: <description>`, `feat` (`MINOR`), `fix` (`PATCH`), and `!` / `BREAKING CHANGE:` footer (`MAJOR`).
- **[Scientific Python SPEC 0](https://scientific-python.org/specs/spec-0000/):** Recommends predictable minimum-supported Python/dependency drop windows across minor releases.
- **[OpenSSF OSPS Baseline `v2026.08.28`](https://baseline.openssf.org/versions/2026-08-28) (`2026-08-28`):** Control `OSPS-BR-04.01` mandates that every official release includes a descriptive log of functional and security modifications.
- **[Citation File Format (CFF) `1.2.0`](https://github.com/citation-file-format/citation-file-format/releases/tag/1.2.0) (`2021-08-09`; [JSON Schema](https://raw.githubusercontent.com/citation-file-format/citation-file-format/1.2.0/schema.json), [Schema Guide](https://raw.githubusercontent.com/citation-file-format/citation-file-format/1.2.0/schema-guide.md), [GitHub Docs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-citation-files)):** YAML 1.2 citation standard natively parsed by GitHub's "Cite this repository" UI. Top-level required keys: `authors`, `cff-version` (`^1\.2\.0$`), `message`, `title`. When `preferred-citation` is set, the CFF `1.2.0` `reference` schema requires `authors`, `title`, and `type`.
- **[CodeMeta `4.0`](https://github.com/codemeta/codemeta/releases/tag/4.0) (`2026-09-29`; [context `codemeta.jsonld`](https://raw.githubusercontent.com/codemeta/codemeta/master/codemeta.jsonld), [README](https://raw.githubusercontent.com/codemeta/codemeta/master/README.md), [`w3id.org/codemeta/4.0`](https://w3id.org/codemeta/4.0)):** JSON-LD vocabulary extending Schema.org for research software metadata (`3.0` published 2023; `4.0` published `2026-09-29`). CodeMeta `4.0` switched terms to `https://w3id.org/codemeta/terms/`, switched `schema:` to `https://schema.org/` (v30), adopted `schema:maintainer`, and removed `relatedSoftware` (though `4.0` release notes note the crosswalk table is not yet aligned with `v4.0`).
- **[`publiccode.yml` `v0.8.0`](https://github.com/publiccodeyml/publiccode.yml/releases/tag/v0.8.0) (`2026-10-19`; [Schema Core](https://raw.githubusercontent.com/publiccodeyml/publiccode.yml/v0.8.0/docs/standard/schema.core.rst), [CHANGELOG](https://raw.githubusercontent.com/publiccodeyml/publiccode.yml/main/CHANGELOG.rst)) & [`publiccodeyml/libpubliccode` `v5.5.1`](https://github.com/publiccodeyml/libpubliccode/releases/tag/v5.5.1) (`2026-10-19`):** Public-sector open-source catalog metadata standard. Reference validation moved from the unmaintained [`italia/publiccode-parser-go`](https://raw.githubusercontent.com/italia/publiccode-parser-go/main/README.md) (`v5.4.3`, `2026-08-06`) to [`publiccodeyml/libpubliccode`](https://raw.githubusercontent.com/publiccodeyml/libpubliccode/main/README.md). In [`libpubliccode` `parser.go`](https://raw.githubusercontent.com/publiccodeyml/libpubliccode/main/parser.go), `publiccodeYmlVersion` values other than `"0"` or `"0.8*"` emit a `ValidationWarning` (`"v0.4 is not the latest version, use '0'"`). Upcoming `v1.0` (unreleased on `main`) plans `publiccodeYmlVersion: "1"` and strict YAML 1.2 typing.

#### Current State of Repository Tooling & Alternatives (Verified `2026-11-24`)

| Tool / Action | Repo Pin | Latest Verified (`2026-11-24`) | Status / Notes |
| :--- | :--- | :--- | :--- |
| `gitversioned` (`markurtz/git-versioned`) | `0.3.1` | `0.3.1` (`2026-06-12`) | **Current.** PEP 440 / SemVer 2 resolver (`hatchling` plugin + CLI); `release-pr` subcommand is not yet shipped (`release:pr` exits `1`); `init-archive` / `regex_archive` expects `commit_sha`/`ref_names`/`distance_from_head` format. |
| `hatchling` | `>=1.33` | `1.33.0` (`2026-10-28`) | **Current.** Build backend hosting `gitversioned` version source & build hook. |
| `amannn/action-semantic-pull-request` | `v6.1.3` | `v6.1.4` (`2026-11-24`) | `v6.1.4` released today (`2026-11-24`); Renovate's 3-day patch cooldown handles bump. |
| `obi1kenobi/cargo-semver-checks` | `0.51.0` | `v0.51.0` (`2026-10-03`) | **Current.** Checks Rust workspace public API against last published crate release. |
| *Python VCS alternatives:* `setuptools-scm` / `hatch-vcs` / `uv-dynamic-versioning` / `dunamai` / `bump-my-version` | — | `10.3.4` (`2026-09-23`) / `0.5.0` (`2025-05-27`) / `0.14.1` (`2026-08-18`) / `1.26.5` (`2026-11-09`) / `1.8.1` (`2026-11-01`) | Active alternatives (`setuptools-scm` & `hatch-vcs` for tag-based PEP 440; `uv-dynamic-versioning` & `dunamai` for multi-VCS/Hatch; `bump-my-version` for static file bumps). |
| *Changelog / Release PR alternatives:* `towncrier` / `git-cliff` / `release-please` / `release-plz` / `changesets` | — | `26.9.0` (`2026-09-04`) / `v2.14.2` (`2026-09-18`) / `v17.11.2` (`2026-08-24`) / `v0.4.3` (`2026-11-02`) / `5.0.2` (`2026-09-14`) | Active alternatives: fragment files (`towncrier`), commit template generator (`git-cliff`), automated release PR bots (`release-please`, `release-plz`, `changesets`). |
| *Metadata validators:* `publiccodeyml/libpubliccode` / `italia/publiccode-parser-go` / `cffconvert` | — | `v5.5.1` (`2026-10-19`) / `v5.4.3` (`2026-08-06`, unmaintained) / `2.0.0` (`2021-09-22`) | `italia/publiccode-parser-go` is **deprecated/unmaintained** (moved to `publiccodeyml/libpubliccode`). `cffconvert` has had no release since `2021-09-22`. |

### Common Production Setups & Trade-Off Patterns

| Decision Area | `markurtz/template` Choice | Main Alternative(s) & Strongest Case For Each | Trade-Offs & Failure Modes |
| :--- | :--- | :--- | :--- |
| **Version scheme** | **SemVer `2.0.0`** (`0.y.z` breaking on minor) + PEP 440 normalization in Python wheels. | **[CalVer](https://calver.org/)** (`jdx/mise` uses `YYYY.MM.DD`), **[EffVer](https://jacobtomlinson.dev/effver/)** (effort-based bumps), or **[ZeroVer](https://0ver.org/)** (perpetual `0.x`). | SemVer gives consumers clear API-breakage contracts (`cargo-semver-checks`), whereas CalVer fits fast-moving CLIs/apps without strict API stability; Perpetual `0.y` erodes upgrade confidence. |
| **Changelog workflow** | **`CHANGELOG.md` (Keep a Changelog `1.1.0` + `Migrations`)** maintained via `[Unreleased]` (manual) or dormant `release-pr` + `agent-changelog`, gated by `release:verify` and `pr-hygiene.yml`. | **News-fragment dirs** (`towncrier` — avoids merge conflicts on `[Unreleased]`), **commit-generated changelogs** (`git-cliff`, `release-please`), or **GitHub-only `HISTORY.md`** (`pydantic`). | Manual `[Unreleased]` edits can conflict across parallel PRs, while raw commit dumps read poorly for upgraders; `agent-changelog` + squash-merged PR titles bridge the gap once `release-pr` is active. |
| **Python VCS versioning** | **`hatchling` + `gitversioned`** (`source = "gitversioned"`, writes gitignored `version.py` + `VersionMetadata`). | **`hatch-vcs`** (thin `setuptools-scm` wrapper for Hatchling) or **`uv-dynamic-versioning`** (`dunamai`): battle-tested `.git_archival.txt` support (`node`/`describe-name`) and multi-ecosystem presets. | `gitversioned` adds rich `VersionMetadata`/`GitMetadata` and multi-file overrides, but its `release-pr` workflow is not yet shipped (`0.3.1`) and its default `regex_archive` expects non-standard `.git_archival.txt` fields. |
| **Polyglot non-Python versions** | **`0.0.0` in repo** (`Cargo.toml`, `package.json`, `apps/api/pyproject.toml`) stamped ephemerally in working tree by `release:stamp <tag>`. | **Committed version bumps via Release PR** (`release-please`, `release-plz`, `changesets`): workspace manifests in `main` always reflect the latest released version. | Committed bumps trigger extra PRs/CI runs and merge conflicts; `0.0.0` keeps `main` clean but leaves `Cargo.toml`/`package.json` showing `0.0.0` on branch checkouts and in source tarballs. |
| **Citation & exchange metadata** | **Human-edited `CITATION.cff` (`1.2.0`) -> generated `codemeta.json`, `publiccode.yml`, and `README.md` BibTeX** via `repo:gen` (stdlib-only). | **`cffconvert` / `hermes` / manual authoring**: validates CFF against JSON Schema and converts CFF to CodeMeta/BibTeX using official crosswalks. | Stdlib-only regex parsing keeps `repo:gen` runnable before `mise run setup`, but misses multi-line YAML scalars, omits schema validation (`libpubliccode`/`cffconvert`), and currently leaves `CITATION.cff` `version`/`date-released` unstamped under `release-manual.yml`. |

### Open-Source Repository Benchmarks (Read Directly from Live Repo Files on `2026-11-24`)

Ten actively maintained repositories were inspected directly via raw source files on `2026-11-24`:

| Repository | Versioning / Archive Setup | Changelog Convention | Citation / Exchange Metadata | Key Observations |
| :--- | :--- | :--- | :--- | :--- |
| **[`pypa/setuptools-scm`](https://raw.githubusercontent.com/pypa/setuptools-scm/main/.git_archival.txt)** | `.git_archival.txt` (`node`, `node-date`, `describe-name`) + `.gitattributes` `export-subst` | — | — | Canonical 3-line `--stable` archival file; explicitly omits `ref-names` (`$Format:%D$`) to keep tarball checksums stable. |
| **[`pytest-dev/pytest`](https://raw.githubusercontent.com/pytest-dev/pytest/main/pyproject.toml)** | `setuptools-scm[toml]>=10.1`, `dynamic = ["version"]`, `.git_archival.txt` (`node`, `node-date`, `describe-name`) | — | — | Uses exact same 3-line `.git_archival.txt` pattern alongside `setuptools-scm`. |
| **[`astral-sh/ruff`](https://raw.githubusercontent.com/astral-sh/ruff/main/CHANGELOG.md)** | Cargo + Python synchronized releases | `CHANGELOG.md` (`## 0.17.6`, `Released on YYYY-MM-DD`, thematic sections + PR links) | — | Drops Keep a Changelog's 6 fixed buckets in favor of feature/bug/rule-change themes. |
| **[`copier-org/copier`](https://raw.githubusercontent.com/copier-org/copier/master/CHANGELOG.md)** | `dunamai` / Poetry-based PEP 440 (`pyproject.toml`) | `CHANGELOG.md` (`## v9.19.1 (2026-10-13)`, `Feat`/`Fix`/`Security` buckets) | — | Explicitly references PEP 440 and Keep a Changelog in `CHANGELOG.md` header while using Conventional Commit headings (`Feat`/`Fix`/`Security`). |
| **[`jdx/mise`](https://raw.githubusercontent.com/jdx/mise/main/CHANGELOG.md)** | CalVer (`2026.11.14`) | `CHANGELOG.md` (`## [2026.11.14](...) - 2026-11-24`, emoji categories + scoped bullets) | — | Uses `release-plz` in workflows with scoped Conventional Commit summaries and PR links. |
| **[`pydantic/pydantic`](https://raw.githubusercontent.com/pydantic/pydantic/main/HISTORY.md)** | SemVer (`v2.14.4`) | `HISTORY.md` (not `CHANGELOG.md`), markdownlint disable comments at top | — | Links to GitHub Release per version and disables `no-bare-urls`/`first-line-heading` lint rules inline. |
| **[`orhun/git-cliff`](https://raw.githubusercontent.com/orhun/git-cliff/main/CHANGELOG.md)** | SemVer (`2.14.2`) | `CHANGELOG.md` (`## [2.14.2](compare-url) - 2026-09-18`, scoped Conventional Commit bullets) | — | Generates compare-URL version headings directly from Conventional Commits. |
| **[`astropy/astropy`](https://raw.githubusercontent.com/astropy/astropy/main/CITATION.cff)** | `dynamic = ["version"]` (`pyproject.toml`) | — | `CITATION.cff` (`1.2.0`) with concept DOI (`10.5281/zenodo.4670728`) and ASCL identifier | Uses `CITATION.cff` `1.2.0` with `identifiers` and institutional author (`Astropy Collaboration`). |
| **[`codemeta/codemeta`](https://raw.githubusercontent.com/codemeta/codemeta/master/codemeta.json)** | Version `4.0` | — | `CITATION.cff` (`1.2.0`) + `codemeta.json` (`"@context": "https://w3id.org/codemeta/4.0"`) | Dogfoods CodeMeta `4.0` context alongside `CITATION.cff` `1.2.0` (`orcid` links, `version: "4.0"`). |
| **[`publiccodeyml/libpubliccode`](https://raw.githubusercontent.com/publiccodeyml/libpubliccode/main/publiccode.yml)** | — | — | `publiccode.yml` with `publiccodeYmlVersion: "0"` | Uses `"0"` (recommended by `parser.go`) rather than pinning `"0.4"` or `"0.8"`. |

### Failure Modes, Incidents & Empirical Evidence

- **GitHub `git archive` checksum instability incident (`2023-01-30`–`2023-02-21`):** On `2023-01-30`, GitHub rolled out Git `2.38`, switching `git archive`'s gzip compressor and changing the SHA-256 digests of dynamic `/archive/refs/tags/` tarballs across Bazel, Nix, and Homebrew builds ([GitHub Changelog](https://github.blog/changelog/2023-01-30-git-archive-checksums-may-change/), [Community Discussion `#45830`](https://github.com/orgs/community/discussions/45830)). In its [`2023-02-21` stability postmortem](https://github.blog/open-source/git/update-on-the-future-stability-of-source-code-archives-and-hashes/), GitHub rolled back the change, committed to 6 months' notice for future format changes, and advised maintainers to upload explicit release assets for immutable digests — validating both `release:build`'s explicit `-source.tar.gz` + `SHA256SUMS` upload and omitting `$Format:%D$` (`ref-names`) from `.git_archival.txt` (`setuptools-scm` [`docs/usage.md`](https://raw.githubusercontent.com/pypa/setuptools-scm/main/docs/usage.md)).
- **`gitversioned` archive fallback incompatibility (`0.3.1`):** Reading [`markurtz/git-versioned` `sources.py`](https://raw.githubusercontent.com/markurtz/git-versioned/main/src/gitversioned/versioning/sources.py) and [`settings.py`](https://raw.githubusercontent.com/markurtz/git-versioned/main/src/gitversioned/settings.py) confirms that `resolve_sources_from_archive()` matches `.git_archival.txt` against `settings.regex_archive`, which requires `commit_sha:`, `short_sha:`, `timestamp:`, `author_name:`, `author_email:`, `ref_names:`, `distance_from_head:`, `is_head_commit:`, `total_commits:`, `is_current_branch:`, and `commit_message:`. Passing a `setuptools-scm`-style `.git_archival.txt` (`node`, `node-date`, `describe-name`) raises `VersionResolutionError` when building outside `.git/`.
- **Empirical SemVer compliance studies:** Academic studies across Maven, npm, Cargo, RubyGems, and Packagist show that SemVer adherence is frequently violated in practice — particularly breaking changes slipping into non-major releases and packages remaining indefinitely in `0.y.z` — motivating automated checks like `cargo-semver-checks` and explicit upgrade/migration sections ([Raemaekers, van Deursen & Visser, *JSS* 2017](https://doi.org/10.1016/j.jss.2016.04.008); [Decan & Mens, *IEEE TSE* 2021](https://doi.org/10.1109/tse.2019.2918315); [Ochoa et al., *Empirical Software Engineering* 2022](https://doi.org/10.1007/s10664-021-10052-y)).
- **Upstream `publiccode.yml` parser deprecation & version warnings:** `italia/publiccode-parser-go` (`v5.4.3`) is officially unmaintained ([README](https://raw.githubusercontent.com/italia/publiccode-parser-go/main/README.md)), and its successor `publiccodeyml/libpubliccode` (`v5.5.1`, [`parser.go`](https://raw.githubusercontent.com/publiccodeyml/libpubliccode/main/parser.go)) emits a `ValidationWarning` for `publiccodeYmlVersion: "0.4"` instead of `"0"` or `"0.8"`.

### What Changed in the Last 12 Months (`2025-11-24` – `2026-11-24`)

1. **`gitversioned` `v0.3.1` released (`2026-06-12`):** Current PyPI/GitHub release adopted by `markurtz/template`; `release-pr` automation remains unshipped.
2. **OpenSSF OSPS Baseline `v2026.08.28` (`2026-08-28`):** Current release-changelog control baseline (`OSPS-BR-04.01`).
3. **CodeMeta `4.0` released (`2026-09-29`):** Moved term namespace to `https://w3id.org/codemeta/terms/`, synced with Schema.org v30 (`https://`), adopted `schema:maintainer`, and removed `relatedSoftware`.
4. **`publiccode.yml` `v0.8.0` & `libpubliccode` `v5.5.1` (`2026-10-19`):** Deprecated legacy keys (`videos`, `unsupportedCountries`, `usedBy`, `dependsOn/open`, `government` scope, scalar `isBasedOn`), clarified `longDescription` as Markdown, moved the Go parser from `italia/publiccode-parser-go` to `publiccodeyml/libpubliccode`, and began `v1.0` draft work (`publiccodeYmlVersion: "1"`).
5. **Ecosystem releases across adjacent tools (`2026-08`–`2026-11`):** `uv-dynamic-versioning` `0.14.1`, `release-please` `v17.11.2`, `towncrier` `26.9.0`, `git-cliff` `v2.14.2`, `setuptools-scm` `10.3.4`, `cargo-semver-checks` `v0.51.0`, `hatchling` `1.33.0`, `bump-my-version` `1.8.1`, `release-plz` `v0.4.3`, `dunamai` `1.26.5`, and `amannn/action-semantic-pull-request` `v6.1.4` (`2026-11-24`).

### Verified Primary Sources & General References

Every source below was opened and verified in this session on `2026-11-24`.

| Source / Spec | Type | Version / Date | Accessed On | URL | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Keep a Changelog `1.1.0` & `v1.1.1` Release | Spec / Release | `1.1.0` (`v1.1.1`, `2023-03-06`) | 2026-11-24 | <https://keepachangelog.com/en/1.1.0/> | `CHANGELOG.md` headings, `[YANKED]`, comparison links, ISO dates ([release](https://github.com/olivierlacan/keep-a-changelog/releases/tag/v1.1.1)) |
| Semantic Versioning `2.0.0` | Spec / Release | `2.0.0` (`2013-06-18`) | 2026-11-24 | <https://semver.org/spec/v2.0.0.html> | `MAJOR.MINOR.PATCH`, pre-releases, `0.y.z` rules ([tag `v2.0.0`](https://github.com/semver/semver/releases/tag/v2.0.0)) |
| PEP 440 | Spec | Final | 2026-11-24 | <https://peps.python.org/pep-0440/> | Python version normalization (`aN`/`bN`/`rcN`, `.devN`, `+local`) |
| Conventional Commits `1.0.0` | Spec | `1.0.0` | 2026-11-24 | <https://raw.githubusercontent.com/conventional-commits/conventionalcommits.org/master/content/v1.0.0/index.md> | `<type>[scope][!]: <description>`, `feat`/`fix`/`BREAKING CHANGE:` rules |
| Scientific Python SPEC 0 | Spec | Living | 2026-11-24 | <https://scientific-python.org/specs/spec-0000/> | Minimum supported runtime/dependency drop windows |
| OpenSSF OSPS Baseline | Spec | `v2026.08.28` (`2026-08-28`) | 2026-11-24 | <https://baseline.openssf.org/versions/2026-08-28> | `OSPS-BR-04.01` release changelog requirement |
| Citation File Format `1.2.0` (`schema.json` & `schema-guide.md`) | Spec / Release | `1.2.0` (`2021-08-09`) | 2026-11-24 | <https://raw.githubusercontent.com/citation-file-format/citation-file-format/1.2.0/schema.json> | Required top-level & `preferred-citation` (`reference`) fields ([release](https://github.com/citation-file-format/citation-file-format/releases/tag/1.2.0)) |
| GitHub Docs: About CITATION files | Official Docs | Living | 2026-11-24 | <https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-citation-files> | GitHub "Cite this repository" widget (`1.2.0` & `preferred-citation`) |
| CodeMeta `4.0` Release & `codemeta.jsonld` | Spec / Release | `4.0` (`2026-09-29`) | 2026-11-24 | <https://github.com/codemeta/codemeta/releases/tag/4.0> | `@context` `w3id.org/codemeta/4.0`, Schema.org v30, `maintainer`, breaking changes |
| `publiccode.yml` `v0.8.0` & `CHANGELOG.rst` | Spec / Release | `v0.8.0` (`2026-10-19`) | 2026-11-24 | <https://github.com/publiccodeyml/publiccode.yml/releases/tag/v0.8.0> | `v0.8.0` schema rules, deprecations, `v1.0` draft on `main` |
| `publiccodeyml/libpubliccode` (`parser.go` & `v0.go`) | Reference Parser | `v5.5.1` (`2026-10-19`) | 2026-11-24 | <https://raw.githubusercontent.com/publiccodeyml/libpubliccode/main/parser.go> | `ValidationWarning` on `"0.4"`, recommendation for `"0"`, replacement for `italia/publiccode-parser-go` |
| `markurtz/git-versioned` (`settings.py`, `sources.py`, `__main__.py`, `hatchling_plugin.py`) | Tool Source / PyPI | `0.3.1` (`2026-06-12`) | 2026-11-24 | <https://raw.githubusercontent.com/markurtz/git-versioned/main/src/gitversioned/settings.py> | `regex_archive` fields, `init-archive` format, `VersionResolutionError`, Hatchling plugin |
| `setuptools-scm` Usage Docs | Official Docs | `10.3.4` (`2026-09-23`) | 2026-11-24 | <https://raw.githubusercontent.com/pypa/setuptools-scm/main/docs/usage.md> | `--stable` `.git_archival.txt` triad and warning against `ref-names` (`$Format:%D$`) |
| GitHub `git archive` Checksum Changelog & Blog Postmortem | Incident / Blog | `2023-01-30` / `2023-02-21` | 2026-11-24 | <https://github.blog/open-source/git/update-on-the-future-stability-of-source-code-archives-and-hashes/> | Git `2.38` tarball hash shift, 6-month notice pledge, release-asset recommendation |
| CalVer / EffVer / ZeroVer | Versioning Guides | Living | 2026-11-24 | <https://calver.org/> | Alternative versioning schemes (`calver.org`, `jacobtomlinson.dev/effver/`, `0ver.org`) |
| Raemaekers et al. (`JSS` 2017), Decan & Mens (`IEEE TSE` 2021), Ochoa et al. (`EMSE` 2022) | Empirical Studies | `2017` / `2021` / `2022` | 2026-11-24 | <https://doi.org/10.1109/tse.2019.2918315> | Crossref-verified DOIs for empirical SemVer compliance & `0.y.z` studies |
| PyPI JSON & GitHub Releases Atom Feeds | Registry / Release Feeds | Verified `2026-11-24` | 2026-11-24 | <https://pypi.org/pypi/gitversioned/json> | Latest tool versions (`hatchling`, `setuptools-scm`, `git-cliff`, `release-please`, `cffconvert`, etc.) |
| 10 OSS Benchmark Repositories | Repo Files | Live `main`/`master` | 2026-11-24 | <https://raw.githubusercontent.com/pypa/setuptools-scm/main/.git_archival.txt> | Direct file audit of archival, changelog, CFF, CodeMeta, and `publiccode.yml` setups |

### Unverified Leads

The following leads surfaced during searches or in the PRD task row, were **not** verified from primary full texts in this session, and are excluded from factual claims above:

- **Exact breaking-change compliance percentages in Raemaekers et al. (2017), Decan & Mens (2021), and Ochoa et al. (2022):** DOIs and publication years were verified via the Crossref API, while full publisher articles are paywalled and unauthenticated arXiv search endpoints returned HTTP `429`.
- **`CITATION.cff` `1.3.0` milestone/timeline:** The `citation-file-format` repository's latest release is `1.2.0` (`2021-08-09`); search summaries mentioned `1.3.0` scoping, which could not be confirmed directly due to GitHub REST API rate limiting (`403`).
- **Italian CAD Articles 68–69 & German `openCode.de` legal mandate primary texts:** Referenced in search summaries (`europa.eu`, `docs.italia.it`, `opencode.de`), not opened directly in this session.
- **Zenodo `10.5281/zenodo.5171937` landing page:** Returned HTTP `403` to automated `urllib`, though the DOI is cited in `citation-file-format` `1.2.0`'s release body.

### PRD Task Row Discrepancies (`T26`)

Inspecting the repository and primary sources surfaced four inaccuracies or gaps in [`plans/docs-deep-dives-prd.md`](../docs-deep-dives-prd.md) row `T26`:

1. **CodeMeta version lag:** The row cites `CodeMeta 3.0`, whereas `CodeMeta 4.0` shipped on `2026-09-29` (`https://w3id.org/codemeta/4.0`).
2. **`publiccode.yml` version warning:** The row lists `publiccode.yml` without noting that `repo:gen` emits `publiccodeYmlVersion: "0.4"`, which triggers a `ValidationWarning` in the current reference validator `publiccodeyml/libpubliccode` `v5.5.1` (`v0.8.0` / `"0"` is current).
3. **`.git_archival.txt` + `gitversioned` incompatibility:** The row treats `.git_archival.txt` and `gitversioned` as a working dynamic `git archive` tag-versioning pair, whereas `template/.git_archival.txt.jinja` writes `setuptools-scm` keys that `gitversioned 0.3.1` fails to parse (`VersionResolutionError`).
4. **Missing enforcing artifacts:** The row omits key files governing `T26`: `docs/project/upgrade.md`, `.github/workflows/pr-hygiene.yml` (formerly `pr-title.yml`), `.github/workflows/agent-changelog.md`, `.config/mise/tasks/release/{_lib.sh,verify,stamp,pr}`, and `.config/mise/tasks/repo/{_metadata.py,_readme.py}`.

---

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts *(Live-Verified `2026-11-29`)*

- **Root, includes & copier templates:** `copier.yml` (`lines 427–433`), `includes/ci.jinja` (simplified zero-SaaS `bullfrog` v0.11.1 + `runner.slim`), `includes/python.jinja` (`lines 19–21, 91–96`), `template/CHANGELOG.md.jinja`, `template/CITATION.cff.jinja`, `template/.git_archival.txt.jinja`, `template/.gitattributes.jinja`, `template/REUSE.toml.jinja`, `template/DEVELOPING.md.jinja` (`lines 196–207` `## Releasing`, repo root), `template/{% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja`, `template/{% if 'rust' in enabled_blocks %}Cargo.toml{% endif %}.jinja`, `template/{% if 'rust' in enabled_blocks %}crates{% endif %}/{% if 'python-ext' in enabled_blocks %}python-ext{% endif %}/pyproject.toml.jinja`, `template/{% if enabled_blocks | select('in', ['web', 'api', 'desktop']) | list %}apps{% endif %}/{% if 'api' in enabled_blocks %}api{% endif %}/pyproject.toml.jinja`
- **Docs & skills templates:** `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/versioning.md.jinja`, `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/changelog.md.jinja`, `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/upgrade.md.jinja`, `template/.agents/skills/release/SKILL.md.jinja` (`line 24`)
- **Workflows, configs & blocks:** `template/.github/PULL_REQUEST_TEMPLATE.md.jinja` (`line 9`), `template/.github/workflows/pr-hygiene.yml.jinja` (`lines 28–50`, replacing removed `pr-title.yml`), `template/.github/workflows/release-manual.yml.jinja`, `template/.github/workflows/release-pr.yml.jinja`, `template/.github/workflows/{% if agent_workflows and 'changelog' in agent_intake %}agent-changelog.md{% endif %}.jinja`, `template/.config/rumdl.toml.jinja` (`lines 10, 18–20`), `template/.config/yamllint.yaml.jinja`, `blocks/core/tools.toml.jinja` (`line 28`)
- **Mise tasks & generators (under `.config/mise/tasks/`):** `template/.config/mise/tasks/core/lint.jinja` (`line 20`), `template/.config/mise/tasks/core/_lib.sh.jinja`, `template/.config/mise/tasks/release/_lib.sh.jinja` (`line 24`), `template/.config/mise/tasks/release/verify.jinja`, `template/.config/mise/tasks/release/pr.jinja`, `template/.config/mise/tasks/release/build.jinja`, `template/.config/mise/tasks/release/publish.jinja`, `template/.config/mise/tasks/release/{% if 'rust' in enabled_blocks %}stamp{% endif %}.jinja`, `template/.config/mise/tasks/repo/gen.jinja`, `template/.config/mise/tasks/repo/_metadata.py.jinja` (`lines 58, 355, 415, 608`), `template/.config/mise/tasks/repo/_readme.py.jinja`, `template/.config/mise/tasks/repo/_community.py.jinja`
- **Self-hosted root files, companion docs & tests:** `CHANGELOG.md`, `CITATION.cff`, `codemeta.json`, `publiccode.yml`, `.git_archival.txt`, `DEVELOPING.md`, `docs/project/versioning.md`, `docs/concepts/{index.md,files/governance-and-maintainers.md:24,files/contributing-and-pr-experience.md:55,workflows/release-workflows.md:79}`, `tests/integration/test_root_files.py` (`lines 98–107, 286, 292`), `tests/unit/test_readme_standard.py`, `tests/renders/test_render_verbs.py`

> [!NOTE]
> **Live `2026-11-29` Reconciliations (`T01`–`T25` + CI Simplification):**
>
> - Simplified workflows removed `pr-title.yml` in favor of `template/.github/workflows/pr-hygiene.yml.jinja` (`pr | hygiene`, `ubuntu-slim`, `cache-mode: none`) and replaced StepSecurity Harden-Runner with zero-SaaS `bullfrogsec/bullfrog` (`v0.11.1`).
> - `DEVELOPING.md` sits at repo root (`template/DEVELOPING.md.jinja:196-207`, matching `[DEVELOPING.md](DEVELOPING.md#releasing)` in `template/CHANGELOG.md.jinja:12`).
> - Live lint dry-runs verified `mise exec -- yamllint --strict --config-file .config/yamllint.yaml CITATION.cff` exits `0`, and `mise exec -- rumdl check --config .config/rumdl.toml --no-exclude CHANGELOG.md` reports only 3 auto-fixable blank-line issues (`MD076` L152, `MD032` L365, `MD022` L366; `[MD024]` already passes).
> - Cross-task check across finished `T01`–`T24` and in-progress `T25` found two companion doc sync targets (`docs/concepts/files/governance-and-maintainers.md:24` citing `CodeMeta 3.0` and `docs/concepts/workflows/release-workflows.md:79` omitting the `release:verify` ISO date check) plus contributor vs. maintainer `CHANGELOG.md` wording (`T08`).
> - Interactive decision & confirmation workspace: [`.renders/decision-26-changelog-versioning-and-metadata.html`](../../.renders/decision-26-changelog-versioning-and-metadata.html).

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Changelog format & lint** | Keep a Changelog `1.1.0` (`Added`/`Changed`/`Deprecated`/`Removed`/`Fixed`/`Security`, comparison link definitions, ISO dates); machine-validated Markdown/links. | `template/CHANGELOG.md.jinja:9-20` uses Keep a Changelog `1.1.0` + `Migrations`; lacks `[unreleased]:` comparison links; note says *"This file is generated: do not edit it by hand"* even while `release-pr.yml` is off. `template/.config/rumdl.toml.jinja:10,18-20` excludes `CHANGELOG.md` globally even though `[MD024]` passes cleanly (`rumdl check --no-exclude CHANGELOG.md` found only 3 blank-line issues on root `CHANGELOG.md`). | **Minor** (`G5` / `D2.1`, `D2.2`, `C2`) | Comparison links aid diff browsing; un-excluding `CHANGELOG.md` activates `MD024` and enforces clean Markdown on every PR (`D2.2: B`). |
| **PR title & release tag verification** | Conventional Commits `1.0.0` PR titles; release checks enforce SemVer + ISO `YYYY-MM-DD` date matching Keep a Changelog. | `template/.github/workflows/pr-hygiene.yml.jinja:28-50` runs `amannn/action-semantic-pull-request@v6.1.3` (`v6.1.4` released `2026-11-24`) on `ubuntu-slim` (`cache-mode: none`) with `requireScope: false` and `includes/ci.jinja:58-59` (`deprecate`/`release`). `T08`/`T10` already aligned `PULL_REQUEST_TEMPLATE.md.jinja:9` and `pr-hygiene.yml.jinja:37` on `optional known scope`, leaving only `template/.agents/skills/release/SKILL.md.jinja:24` saying `"with a known scope"`. `template/.config/mise/tasks/release/_lib.sh.jinja:22-27` matches `## [$version]` without `- YYYY-MM-DD`, whereas `_metadata.py.jinja:58` requires it for `security-insights.yml`. | **Minor** (`G6`, `G7` / `D1.3`, `D2.3`) | `requireScope: false` avoids frustrating cross-cutting PRs; enforcing `- YYYY-MM-DD` in `release_notes()` prevents silent missing `last-updated` in Security Insights (and syncs `T13` docs). |
| **Release PR & `CITATION.cff` stamping** | Release automation updates `CHANGELOG.md` and stamps `CITATION.cff` `version` + `date-released` before tagging. | `template/.github/workflows/release-pr.yml.jinja:10-28` is off (`vars.RELEASE_PR_ENABLED`) until `gitversioned` ships `release-pr` (`template/.config/mise/tasks/release/pr.jinja:10-16`). Under active zero-SaaS `release-manual.yml.jinja` (`bullfrog` block mode), `CITATION.cff` (`template/CITATION.cff.jinja:28-29`) is never stamped, leaving `publiccode.yml` `developmentStatus: "development"` (`_metadata.py.jinja:423`) and omitting `codemeta.json` `version`/`datePublished` (`_metadata.py.jinja:371-374`). | **Moderate** (`G8` / `D1.2`) | Waiting on `gitversioned release-pr` keeps CI minimal without extra release bots, while documenting manual `CITATION.cff` + `repo:gen` in `template/DEVELOPING.md.jinja:196-207` and `SKILL.md` fixes release metadata. |
| **Python tag versioning & `.git_archival.txt`** | Tag-derived PEP 440 build versioning with a checksum-stable `.git_archival.txt` (`export-subst`) format parsed cleanly without `ref-names` hash churn. | `includes/python.jinja:19-21,91-96` (shared by root & polyglot Python) uses `hatchling` + `gitversioned>=0.3.1` (`blocks/core/tools.toml.jinja:28`). `template/.git_archival.txt.jinja:9-11` and `.git_archival.txt:1-3` use the standard 3-line triad (`node`, `node-date`, `describe-name`; `tests/integration/test_root_files.py:98-107`). `gitversioned 0.3.1` does not parse that triad yet (`D1.1` write-in directs updating `gitversioned` upstream). | **Major** (`G1` / `D1.1 W`, `C1`) | Keeping the checksum-stable 3-line triad in `.git_archival.txt` aligns with ecosystem norms (`setuptools-scm`, `pytest`); updating `gitversioned` upstream avoids permanent `regex_archive` boilerplate. |
| **Polyglot `0.0.0` placeholders & versioning policy** | Clear compatibility policy (`0.y.z`, deprecation window, SPEC 0 runtime drops, 1-minor security window) and clean `main` version manifests. | `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/versioning.md.jinja:14-40` (self-hosted `docs/project/versioning.md`), `upgrade.md.jinja`, and `_community.py.jinja:253-273` document SemVer, pre-1.0 rules, 1-minor deprecation/security window, and minor-release runtime drops. Rust, API, and npm packages hold `0.0.0`, stamped ephemerally by `release:stamp.jinja` and `release:build.jinja`. | **None** (`G10` / `S1`, `S2`) | Clean `main` manifests at `0.0.0` avoid version-bump commit noise while requiring `release:stamp` during tag builds. |
| **`CITATION.cff` validation & `preferred-citation`** | Validate `CITATION.cff` (`1.2.0`) YAML/schema; render `preferred-citation` cleanly in `README.md` when provided. | `copier.yml:427-433` checks only `type` and `title` on `preferred_citation` (omitting `authors` required by CFF `1.2.0` `schema.json`). `template/.config/mise/tasks/core/lint.jinja:20` lints `*.yml`/`*.yaml`, skipping `CITATION.cff` (live `yamllint --strict CITATION.cff` passes cleanly). `template/.config/mise/tasks/repo/_readme.py.jinja` already implements `preferred-citation` BibTeX (`T04` / `S3`). | **Minor** (`G4`, `G9` / `D3.3`, `D4.1`, `S3`) | Tightening `copier.yml:433` and linting `CITATION.cff` with `yamllint` costs almost nothing; keeping stdlib-only regex parsing (`D4.1: A`) preserves pre-`setup` execution. |
| **`codemeta.json` schema currency** | Use current CodeMeta `@context` (`4.0`, `https://w3id.org/codemeta/4.0`, released `2026-09-29`). | `template/.config/mise/tasks/repo/_metadata.py.jinja:17,355` and `codemeta.json:2` emit `"@context": "https://w3id.org/codemeta/3.0"`, and `tests/integration/test_root_files.py:286` asserts `3.0`. Companion doc `docs/concepts/files/governance-and-maintainers.md:24` (`T24`) also references `CodeMeta 3.0`. | **Minor** (`G3` / `D3.2`, `C3`) | All keys currently emitted by `_metadata.py` are valid in CodeMeta `4.0`; syncing `T24` avoids cross-doc drift. |
| **`publiccode.yml` schema currency** | Emit `publiccodeYmlVersion: "0"` per `publiccode.yml v0.8.0` and `publiccodeyml/libpubliccode v5.5.1`. | `template/.config/mise/tasks/repo/_metadata.py.jinja:17,415` and `publiccode.yml:5` emit `publiccodeYmlVersion: "0.4"`, and `tests/integration/test_root_files.py:292` asserts `"0.4"`. Under `libpubliccode v5.5.1`, `"0.4"` raises a `ValidationWarning`. | **Minor** (`G2` / `D3.1`) | All emitted keys remain valid under `0.8` / `"0"`. |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

In the settled target design, one lightweight, zero-SaaS lifecycle governs changelog hygiene, tag-based version derivation, and machine-readable project metadata:

- **Human changelog paired with clean PR hygiene:** [Keep a Changelog `1.1.0`](https://keepachangelog.com/en/1.1.0/) governs `CHANGELOG.md` (`Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, `Security`, plus `Migrations`, ISO `YYYY-MM-DD` dates, bottom comparison links, and `rumdl` linting via `D2.2: B`), fed by [Conventional Commits `1.0.0`](https://raw.githubusercontent.com/conventional-commits/conventionalcommits.org/master/content/v1.0.0/index.md) titles gated in lightweight `ubuntu-slim` `pr-hygiene.yml` (`OSPS-BR-04.01`).
- **Date-consistent release verification:** `release:verify` enforces both SemVer tag syntax and `## [X.Y.Z] - YYYY-MM-DD` headings so release notes, `.github/security-insights.yml` `last-updated`, and companion docs (`T13`) stay synchronized.
- **Standardized `.git_archival.txt` with upstream `gitversioned` support:** Git tags drive [PEP 440](https://peps.python.org/pep-0440/) Python wheels (`gitversioned`) and ephemeral `release:stamp` manifests (`Cargo.toml`, `package.json`), while `.git_archival.txt` keeps the checksum-stable standard triad (`node`, `node-date`, `describe-name`) avoiding `$Format:%D$` hash drift ([`setuptools-scm`](https://raw.githubusercontent.com/pypa/setuptools-scm/main/docs/usage.md), [GitHub postmortem](https://github.blog/open-source/git/update-on-the-future-stability-of-source-code-archives-and-hashes/)) and `markurtz/git-versioned` is updated upstream to support it (`D1.1` write-in, `C1`).
- **Explicit compatibility and runtime-drop policy:** `versioning.md`, `upgrade.md`, and `SECURITY.md` align on [SemVer `2.0.0`](https://semver.org/spec/v2.0.0.html), pre-1.0 minor breaking rules, a 1-minor deprecation and security window, and [Scientific Python SPEC 0](https://scientific-python.org/specs/spec-0000/) runtime drops on minor boundaries.
- **One validated `CITATION.cff` driving current exchange schemas:** Human-edited `CITATION.cff` ([CFF `1.2.0`](https://raw.githubusercontent.com/citation-file-format/citation-file-format/1.2.0/schema.json), validated via `copier.yml:433` and `yamllint` and stamped on release) feeds `README.md` BibTeX (`S3`), `codemeta.json` ([CodeMeta `4.0`](https://github.com/codemeta/codemeta/releases/tag/4.0), also synced in `T24`), and `publiccode.yml` (`publiccodeYmlVersion: "0"` per [`libpubliccode`](https://raw.githubusercontent.com/publiccodeyml/libpubliccode/main/parser.go)).
- **Newcomer-oriented Stage D documentation and simplified CI/CD:** `repo:gen` remains stdlib-only (`D4.1: A`), simplified zero-SaaS workflows (`pr-hygiene.yml`, `bullfrog`, `agent-changelog.md`) need zero new jobs or bots, and the Stage D concept essay teaches the transferable design and rationale without over-indexing on gap-analysis items (`C5`).

#### 2. Directory & File Structure: Current vs. Target

Conditional variants apply only where blocks are enabled: `pyproject.toml` (`python`), `Cargo.toml` / `crates/` / `release:stamp` (`rust`, `python-ext`, `wasm`), `apps/` (`api`, `desktop`), `docs/project/` (`docs`), and `agent-changelog.md` (`agent_workflows` + `changelog`).

```text
Current Repo Setup (Live 2026-11-29)
├── copier.yml                                      [preferred_citation:433 omits authors check - G4/D3.3]
├── blocks/core/tools.toml.jinja                    [keep: pypi:gitversioned = "0.3.1" until upstream update - C1]
├── includes/
│   ├── ci.jinja                                    [keep: title_types, scopes, bullfrog v0.11.1 - C4]
│   └── python.jinja                                [shared macro - C1: keep clean vs temporary shim]
├── template/
│   ├── CHANGELOG.md.jinja                          [no comparison links; says generated - G5/D2.1]
│   ├── CITATION.cff.jinja                          [keep]
│   ├── .git_archival.txt.jinja                     [keep standard triad node/node-date/describe-name - D1.1 W]
│   ├── .gitattributes.jinja                        [keep: export-subst & linguist-generated]
│   ├── REUSE.toml.jinja                            [keep: .git_archival.txt aggregation]
│   ├── DEVELOPING.md.jinja                         [lines 196-207 at repo root: omits CITATION.cff step - G8/D1.2]
│   ├── pyproject.toml.jinja / packages/python/pyproject.toml.jinja [uses includes/python.jinja]
│   ├── Cargo.toml.jinja / apps/api/pyproject.toml  [keep: 0.0.0 placeholder - S2]
│   ├── docs/project/{versioning,changelog,upgrade}.md.jinja (if docs) [keep - S1]
│   ├── .config/
│   │   ├── rumdl.toml.jinja                        [excludes CHANGELOG.md globally - D2.2 B / C2]
│   │   └── mise/tasks/
│   │       ├── core/lint.jinja                     [line 20: yamllint skips CITATION.cff - G4/D3.3]
│   │       ├── release/_lib.sh.jinja               [line 24: accepts ## [X.Y.Z] without date - G6/D2.3]
│   │       ├── release/{verify,pr,build,publish,stamp}.jinja [keep - S2/S4/D1.2]
│   │       └── repo/
│   │           ├── _metadata.py.jinja              [CodeMeta 3.0 L355 - D3.2; publiccode 0.4 L415 - D3.1]
│   │           ├── _readme.py.jinja                [keep: T04 already resolved preferred-citation BibTeX - S3]
│   │           └── _community.py.jinja             [keep: security versions table - S1]
│   ├── .agents/skills/release/SKILL.md.jinja       [line 24 requires scope; no CITATION step - D1.3/D1.2]
│   └── .github/
│       ├── PULL_REQUEST_TEMPLATE.md.jinja          [keep: T08 already aligned "optional known scope" - D1.3]
│       ├── CONTRIBUTING.md.jinja                   [line 75: external contributors do not edit CHANGELOG - C3]
│       └── workflows/{pr-hygiene,release-manual,release-pr,agent-changelog}.* [T09/T10/T13 simplified zero-SaaS]
├── Root derived & cross-task files
│   ├── CHANGELOG.md                                [3 blank-line fixes needed under rumdl - C2]
│   ├── codemeta.json / publiccode.yml / .github/security-insights.yml / README.md [D3.1/D3.2/S3]
│   └── docs/concepts/{index,files/governance-and-maintainers:24,workflows/release-workflows:79}.md [C3/C5]
└── tests/{integration/test_root_files.py:98,286,292,unit/,renders/} [Stage C updates]
```

```text
Target Setup (With Submitted D1.1-D4.2 + C1-C5)
├── copier.yml                                      [D3.3: require authors + type + title at line 433]
├── blocks/core/tools.toml.jinja                    [keep pin; bump when upstream gitversioned ships triad support]
├── includes/
│   ├── ci.jinja                                    [C4: keep simplified zero-SaaS CI macros]
│   └── python.jinja                                [C1 A: leave clean while updating gitversioned upstream]
├── template/
│   ├── CHANGELOG.md.jinja                          [D2.1: comparison link + maintainer/agent curation note]
│   ├── CITATION.cff.jinja                          [keep]
│   ├── .git_archival.txt.jinja                     [D1.1 W: keep standard node/node-date/describe-name triad]
│   ├── .gitattributes.jinja                        [keep: export-subst & linguist-generated]
│   ├── REUSE.toml.jinja                            [keep: .git_archival.txt aggregation]
│   ├── DEVELOPING.md.jinja                         [D1.2: stamp CITATION.cff + repo:gen note in ## Releasing]
│   ├── pyproject.toml.jinja / packages/python/pyproject.toml.jinja [inherits includes/python.jinja]
│   ├── Cargo.toml.jinja / apps/api/pyproject.toml  [keep: 0.0.0 placeholder - S2]
│   ├── docs/project/{versioning,changelog,upgrade}.md.jinja (if docs) [keep - S1]
│   ├── .config/
│   │   ├── rumdl.toml.jinja                        [D2.2 B / C2: remove CHANGELOG.md exclude; keep MD024]
│   │   └── mise/tasks/
│   │       ├── core/lint.jinja                     [D3.3 / C4: pass CITATION.cff to yamllint]
│   │       ├── release/_lib.sh.jinja               [D2.3 / C4: require - YYYY-MM-DD in release_notes]
│   │       ├── release/{verify,pr,build,publish,stamp}.jinja [keep - S2/S4/D1.2]
│   │       └── repo/
│   │           ├── _metadata.py.jinja              [D3.1/D3.2 / C4: publiccode "0" and CodeMeta 4.0]
│   │           ├── _readme.py.jinja                [keep - S3: preferred-citation BibTeX via T04]
│   │           └── _community.py.jinja             [keep: security versions table - S1]
│   ├── .agents/skills/release/SKILL.md.jinja       [D1.3/D1.2 / C4: optional scope + CITATION release note]
│   └── .github/
│       ├── PULL_REQUEST_TEMPLATE.md.jinja          [keep - D1.3: T08 "optional known scope" wording]
│       ├── CONTRIBUTING.md.jinja                   [keep - C3: external contributors rely on PR titles]
│       └── workflows/{pr-hygiene,release-manual,release-pr,agent-changelog}.* [C4: zero new workflows]
├── Root derived, cross-task sync & Stage D essay
│   ├── CHANGELOG.md                                [C2: clean under rumdl fmt]
│   ├── codemeta.json / publiccode.yml              [D3.2 CodeMeta 4.0 / D3.1 publiccode "0" via repo:gen]
│   ├── .github/security-insights.yml / README.md   [last-updated via D2.3; BibTeX via S3]
│   ├── docs/concepts/files/changelog-versioning-and-metadata.md [C5: newcomer general-approach essay]
│   └── docs/concepts/{index,files/governance-and-maintainers,workflows/release-workflows}.md [C3 sync]
└── tests/{integration/test_root_files.py,unit/test_readme_standard.py,renders/test_render_verbs.py} [D1.1-D4.1]
```

#### 3. Architecture & Execution Flows: Current vs. Target

##### Flow A — Simplified CI, Changelog Hygiene & Tag Versioning

**Current (2026-11-29 Live):**

```mermaid
flowchart LR
    pr["PR template T08 uses optional scope while SKILL requires scope"] --> prHygiene["pr-hygiene slim checks title and sections"]
    prHygiene --> rumdl["rumdl skips CHANGELOG.md"]
    rumdl --> manual["release-manual dispatches tag via bullfrog"]
    manual --> verify["release:verify accepts undated heading"]
    verify --> insights["security-insights misses last-updated"]
    manual --> citation["CITATION.cff stays unstamped"]
    tag["vX.Y.Z git tag"] --> archive["Standard .git_archival triad"]
    archive --> gitver["gitversioned 0.3.1 lacks triad parser"]
    tag --> stamp["release:stamp sets Cargo and npm"]
```

**Target (Decided + Confirmations `C1`–`C5`):**

```mermaid
flowchart LR
    pr["PR template T08 and SKILL D1.3 agree on optional scope"] --> prHygiene["pr-hygiene slim enforces type and optional scope"]
    prHygiene --> prep["Prep PR sets date CITATION.cff and repo:gen D1.2"]
    prep --> rumdl["rumdl lints CHANGELOG.md D2.2"]
    rumdl --> verify["release:verify requires YYYY-MM-DD date D2.3"]
    verify --> insights["security-insights stamps last-updated"]
    tag["vX.Y.Z tag on main via bullfrog"] --> archive["Standard .git_archival triad D1.1"]
    archive --> gitver["GitVersioned upstream parses standard triad C1"]
    tag --> stamp["release:stamp sets Cargo and npm S2"]
```

##### Flow B — Citation & Exchange Metadata Pipeline

**Current (As-Is):**

```mermaid
flowchart LR
    copier["copier.yml omits preferred_citation authors"] --> cff["CITATION.cff 1.2.0"]
    cff --> lint["core:lint skips CITATION.cff"]
    cff --> repoGen["mise run repo:gen"]
    repoGen --> bib["README BibTeX honors preferred-citation T04 S3"]
    repoGen --> cm["codemeta.json and T24 doc use 3.0"]
    repoGen --> pc["publiccode.yml uses 0.4 warning"]
```

**Target (Decided):**

```mermaid
flowchart LR
    copier["copier.yml validates authors type title D3.3"] --> cff["CITATION.cff 1.2.0"]
    cff --> lint["core:lint runs yamllint on CITATION.cff D3.3"]
    cff --> repoGen["mise run repo:gen stdlib-only D4.1"]
    repoGen --> bib["README BibTeX honors preferred-citation S3"]
    repoGen --> cm["codemeta.json and T24 doc use 4.0 D3.2"]
    repoGen --> pc["publiccode.yml uses 0 clean D3.1"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Target Action | Decision / Confirm |
| :--- | :--- | :--- | :--- | :--- |
| `copier.yml` | `Generator-only` (root) | Prompt validation into `CITATION.cff` (`lines 427–433`, Flow B) | Tighten `preferred_citation:433` validator to require `authors` | `G4` / `D3.3: A` |
| `blocks/core/tools.toml.jinja` | `Block-fragment` (`blocks/core/`) | Seeds `.config/mise/conf.d/core.toml` (`"pypi:gitversioned" = "0.3.1"`) for Flow A | Keep pin; bump once upstream supports standard archival triad | `D1.1: W` / `C1` |
| `includes/ci.jinja` | `Generator-only` (`includes/`) | Supplies `title_types`, `title_scopes`, zero-SaaS `bullfrog` v0.11.1, and `runner.slim` to simplified workflows | Keep simplified CI macros; let Renovate bump `semantic_pr` `v6.1.4` | `G7` / `D1.3: A`, `C4` |
| `includes/python.jinja` | `Generator-only` (`includes/`) | Shared `python_package()` macro for root & `packages/python/pyproject.toml` (Flow A Hatchling + `gitversioned`) | Keep clean while `gitversioned` updates upstream (`C1` A) or add temp `regex_archive` (`C1` B) | `G1` / `D1.1: W` / `C1` |
| `CHANGELOG.md` | `Seed-once` (`_skip_if_exists`, `template/CHANGELOG.md.jinja`) | Flow A release notes; `release:verify`, `release:publish`, `_metadata.py`, `rumdl`, `docs/project/changelog.md` | Add comparison links + maintainer/agent wording in template; run `rumdl fmt` on root (`C2`) | `G5` / `D2.1: A`, `D2.2: B`, `C2`, `C3` |
| `CITATION.cff` | `Project-owned` (`template/CITATION.cff.jinja`) | Flow B source of truth -> GitHub Citation sidebar, `repo:gen`, `README.md`, `codemeta.json`, `publiccode.yml` | Keep template; lint via `yamllint` and stamp during release prep | `D3.3: A`, `D1.2: A`, `D4.1: A` |
| `.git_archival.txt` | `Template-managed` (`template/.git_archival.txt.jinja`) | Flow A archive version fallback (`git archive` `export-subst` -> `gitversioned`) | Standardize on `node`, `node-date`, `describe-name` (checksum-stable) | `G1` / `D1.1: W` / `C1` |
| `.gitattributes` & `REUSE.toml` | `Template-managed` (`template/.gitattributes.jinja`, `REUSE.toml.jinja`) | Mark `export-subst` on `.git_archival.txt`, `linguist-generated` on metadata, REUSE aggregation | Keep as-is | `S1` |
| `Cargo.toml`, `crates/wasm/package.json`, `apps/api/pyproject.toml` | `Project-owned` (`template/...`, conditional blocks) | Flow A `0.0.0` manifests stamped ephemerally by `release:stamp` during `release:build` | Keep `0.0.0` placeholder pattern | `S2` |
| `docs/project/{versioning,changelog,upgrade}.md` | `Project-owned` (`template/.../docs/project/`, when `docs`) | Policy & upgrader docs (`docs:build`, `docs:links`, `include_root("CHANGELOG.md")`) | Keep as-is | `S1` |
| `.config/rumdl.toml` | `Template-managed` (`template/.config/rumdl.toml.jinja`) | Flow A Markdown lint exclusions (`core:lint` -> `rumdl`) | Remove `"CHANGELOG.md"` from `exclude`; keep `[MD024]` (`siblings-only = true`) | `G5` / `D2.2: B` / `C2` |
| `DEVELOPING.md` | `Project-owned` (`template/DEVELOPING.md.jinja`, repo root `lines 196–207`) | Flow A contributor & manual release-prep checklist (`CITATION.cff` + `repo:gen`) | Add `CITATION.cff` + `repo:gen` step to `## Releasing` | `G8` / `D1.2: A` |
| `.github/PULL_REQUEST_TEMPLATE.md` & `CONTRIBUTING.md` | `Project-owned` (`template/.github/...`) | Flow A PR title guidance & external contributor workflow (`T08`) | Keep `optional known scope` and external no-edit rule (`C3`) | `D1.3: A`, `C3` |
| `.agents/skills/release/SKILL.md` | `Template-managed` (`template/.agents/skills/release/SKILL.md.jinja`, **[maintainer-reviewed: `.agents/**`]**) | Flow A agent release rules and release-prep instructions (`line 24`) | Sync `line 24` to `optional known scope`, distinguish maintainer/agent curation (`C3`), add `CITATION.cff` prep step | `D1.3: A`, `D1.2: A`, `C3`, `C4` |
| `.github/workflows/{pr-hygiene,release-manual,release-pr,agent-changelog}.*` | `Template-managed` (`template/.github/workflows/`) | Simplified `ubuntu-slim` `pr-hygiene` gate, zero-SaaS `bullfrog` release workflows, `agent-changelog` `check` gate | Keep zero-new-workflow, zero-SaaS posture as-is | `C4` |
| `.config/mise/tasks/core/lint` | `Template-managed` (`template/.config/mise/tasks/core/lint.jinja`, **[protected: `.config/mise/**`]**) | Flow B `yamllint` check on YAML files (`line 20`) | Include `CITATION.cff` in `yamllint` run (passes live `--strict`) | `G4` / `D3.3: A` / `C4` |
| `.config/mise/tasks/release/{_lib.sh,verify,pr,build,publish,stamp}` | `Template-managed` (`template/.config/mise/tasks/release/`, **[protected: `.config/mise/**`]**) | Flow A tag/changelog validation (`release:verify`), stamping, source archive + SBOMs + publish | Require `- YYYY-MM-DD` on released heading in `_lib.sh:24` `release_notes()` | `G6` / `D2.3: A` / `S4` / `C4` |
| `.config/mise/tasks/repo/_metadata.py` | `Template-managed` (`template/.config/mise/tasks/repo/_metadata.py.jinja`, **[protected: `.config/mise/**`]**) | Flow B generator (`mise run repo:gen`, `gen --check`) -> `codemeta.json` (`L355`), `publiccode.yml` (`L415`), `.github/security-insights.yml` (`L58, L608`) | Emit `publiccodeYmlVersion: "0"` (`D3.1: A`) and CodeMeta `4.0` (`D3.2: A`); keep stdlib-only (`D4.1: A`) | `D3.1: A`, `D3.2: A`, `D4.1: A`, `C4` |
| `.config/mise/tasks/repo/_readme.py` | `Template-managed` (`template/.config/mise/tasks/repo/_readme.py.jinja`, **[protected: `.config/mise/**`]**) | Flow B generator (`mise run repo:gen`, `core:readme`) -> `README.md` `citation` region | Keep as-is: `T04` already landed `preferred-citation` BibTeX (`S3`) | `S3` |
| `docs/concepts/{files/changelog-versioning-and-metadata,index,files/governance-and-maintainers,workflows/release-workflows}.md` | `Generator-only` (`docs/concepts/`) | Stage D newcomer concept essay + cross-task consistency (`T24`, `T13`) | Publish general-approach essay (`C5`), update `T24` `CodeMeta 4.0` & `T13` date gate (`C3`) | `C3`, `C5` |
| `tests/{integration/test_root_files.py,unit/test_readme_standard.py,renders/test_render_verbs.py}` | `Generator-only` (`tests/`) | Enforce standard `.git_archival.txt` (`L98-107`), CodeMeta `4.0` (`L286`), `publiccode` `"0"` (`L292`), CFF YAML, dated `release:verify` | Update assertions and add regression cases | `D1.1–D4.1` |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Quick wins / low-risk alignments:** Tighten `preferred_citation` validation in `copier.yml:433` (`D3.3: A`), add Keep a Changelog comparison link guidance + maintainer/agent note in `template/CHANGELOG.md.jinja` (`D2.1: A`, `C3`), un-exclude `CHANGELOG.md` in `template/.config/rumdl.toml.jinja` (`D2.2: B` + run `rumdl fmt` on root `CHANGELOG.md` per `C2`), and clarify optional PR scopes + manual `CITATION.cff` release-prep steps in `template/DEVELOPING.md.jinja:196-207` and `template/.agents/skills/release/SKILL.md.jinja:24` (`D1.2: A`, `D1.3: A`).
- **Structural / protected template changes (`C4`):** Keep `template/.git_archival.txt.jinja` on the checksum-stable standard triad while updating `gitversioned` upstream (`D1.1` write-in, `C1`); update protected task templates `template/.config/mise/tasks/repo/_metadata.py.jinja` (`D3.1: A`, `D3.2: A`), `template/.config/mise/tasks/core/lint.jinja:20` (`D3.3: A`), and `template/.config/mise/tasks/release/_lib.sh.jinja:24` (`D2.3: A`); update `tests/integration/test_root_files.py` and `tests/renders/test_render_verbs.py`; then propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`.
- **Backwards compatibility & migration impact (`D4.2: A`):** No `copier.yml` `_migrations` script is needed. Existing rendered repos pick up task, `rumdl.toml`, `codemeta.json`, and `publiccode.yml` updates cleanly via `copier update` + `mise run gen` (with a `CHANGELOG.md` Migrations note to run `mise run format` if `rumdl` flags blank lines in existing `CHANGELOG.md` files). Under `C1` A, existing Python repos need no temporary `pyproject.toml` edit.
- **Cross-topic synchronization (`T01`–`T25`, `C3`):** `T04` already settled `preferred-citation` BibTeX (`S3`), `T08`/`T10` replaced `pr-title.yml` with simplified `pr-hygiene.yml`, and `C3` aligns `docs/concepts/files/governance-and-maintainers.md:24` (`T24`: CodeMeta `3.0` -> `4.0`) and `docs/concepts/workflows/release-workflows.md:79` (`T13`: `release:verify` ISO date requirement).
- **Stage D newcomer-oriented essay (`C5`):** Focus `docs/concepts/files/changelog-versioning-and-metadata.md` on the steady-state conceptual model, lifecycle flow, core design rationales, trade-offs table, and external/internal adoption guidance rather than recounting gap-analysis items.

---

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Stage B selections (`D1.1`–`D4.2` and `S1`–`S4`) were submitted on `2026-11-29`. Five pre-implementation confirmation points (`C1`–`C5`) below remain open before editing `template/`, `blocks/`, `copier.yml`, `tests/`, or `docs/concepts/`.

### Disposition per Gap *(Recorded Decisions `D1.1`–`D4.2` & `S1`–`S4`)*

> [!NOTE]
> Interactive Decision & Confirmation Workspace: [decision-26-changelog-versioning-and-metadata.html](file:///Users/markkurtz/code/github/markurtz/template/.renders/decision-26-changelog-versioning-and-metadata.html) (`11` decided `D1.1`–`D4.2` + `4` settled `S1`–`S4` + `5` confirmations `C1`–`C5`).

| Gap / Card | Area & Flow | Submitted Decision (`2026-11-29`) | Disposition & Target File(s) | Pending Confirm |
| :--- | :--- | :--- | :--- | :--- |
| **G1 (`D1.1`)** | `.git_archival.txt` & `gitversioned` (Flow A) | **Write-in (`W`):** Standardize `.git_archival.txt` on standard format (`node`, `node-date`, `describe-name`) and update `markurtz/git-versioned` upstream to parse it natively. | `Keep Standard` (`template/.git_archival.txt.jinja`, `tests/integration/test_root_files.py:98-107`) + upstream `gitversioned` update | `C1` |
| **G2 (`D3.1`)** | `publiccode.yml` schema version (Flow B) | **Option A:** Emit `publiccodeYmlVersion: "0"` (`publiccode.yml v0.8.0` / `libpubliccode v5.5.1`). | `Adopt (Change System)` — `template/.config/mise/tasks/repo/_metadata.py.jinja:415` **[protected]** + `test_root_files.py:292` | `C4` |
| **G3 (`D3.2`)** | `codemeta.json` `@context` `4.0` (Flow B) | **Option A:** Upgrade `@context` to `https://w3id.org/codemeta/4.0` (`2026-09-29`). | `Adopt (Change System)` — `template/.config/mise/tasks/repo/_metadata.py.jinja:355` **[protected]** + `test_root_files.py:286` (+ `T24` doc sync) | `C3`, `C4` |
| **G4 (`D3.3` & `S3`)** | `CITATION.cff` validation & BibTeX (Flow B) | **Option A (`D3.3`) + Settled `S3`:** Require `authors` in `copier.yml:433`; pass `CITATION.cff` to `yamllint` in `core/lint.jinja:20`. `T04` already settled `S3` (`_readme.py.jinja`). | `Adopt (Change System)` — `copier.yml:433`, `template/.config/mise/tasks/core/lint.jinja:20` **[protected]** | `C4` |
| **G5 (`D2.1` & `D2.2`)** | `CHANGELOG.md` wording, links & `rumdl` (Flow A) | **Option A (`D2.1`) + Option B (`D2.2`):** Add comparison links + accurate manual vs. `RELEASE_PR_ENABLED` wording; **remove `CHANGELOG.md` from `rumdl` `exclude`**. | `Adopt (Change System)` — `template/CHANGELOG.md.jinja`, `template/.config/rumdl.toml.jinja:10`, root `CHANGELOG.md` | `C2`, `C3` |
| **G6 (`D2.3`)** | `release:verify` ISO date gate (Flow A) | **Option A:** Require `## [X.Y.Z] - YYYY-MM-DD` (optional `[YANKED]`) in `release/_lib.sh.jinja:24`. | `Adopt (Change System)` — `template/.config/mise/tasks/release/_lib.sh.jinja:24` **[protected]** + `tests/renders/test_render_verbs.py` | `C3`, `C4` |
| **G7 (`D1.3`)** | PR title scope & `release/SKILL.md` (Flow A) | **Option A:** Keep `requireScope: false` in `pr-hygiene.yml`; sync `template/.agents/skills/release/SKILL.md.jinja:24` to `"optional known scope"`. | `Adopt (SKILL.md Sync)` — `template/.agents/skills/release/SKILL.md.jinja:24` **[maintainer-reviewed]** | `C3`, `C4` |
| **G8 (`D1.2`)** | Manual `CITATION.cff` release stamping (Flows A & B) | **Option A:** Keep waiting on `gitversioned release-pr`; document stamping `CITATION.cff` + running `mise run repo:gen` in manual release prep. | `Adopt (Change System)` — `template/DEVELOPING.md.jinja:196-207`, `template/.agents/skills/release/SKILL.md.jinja` | `C4` |
| **G9 (`D4.1`)** | Stdlib-only `repo:gen` & YAML round-trip test (Flow B) | **Option A:** Keep `repo:gen` stdlib-only and add a generator-side YAML parse check on rendered `CITATION.cff`. | `Keep (Stdlib) + Add Test` — `tests/integration/test_root_files.py` | — |
| **G10 (`S1` & `S2`)** | SemVer/SPEC 0 policy & `0.0.0` manifests (Flow A) | **Settled (`S1`, `S2`, `S4`):** `SETTLED_OVERRIDES: none`. Keep versioning policy, ephemeral `0.0.0` stamping, and Bash 3.2 portability. | `Keep (Document Rationale)` | `C5` |
| **Migration (`D4.2`)** | Existing rendered repos upgrade path | **Option A:** Rely on `copier update` + `mise run gen` + `CHANGELOG.md` **Migrations** notes where action is needed (`rumdl` on older changelogs). | `Adopt (Migrations Note)` — `CHANGELOG.md` | `C1` |

### Planned Stage C & Stage D Work *(Blocked Pending `C1`–`C5` Confirmation)*

> [!WARNING]
> Stage C edits touch paths marked as **protected** (`.config/mise/**`) and **maintainer-reviewed** (`.agents/**`) in `.config/agents.toml`. Confirming `C4` authorizes these edits.

- [ ] `copier.yml:433` *(Generator-only)*: require `authors` alongside `type` and `title` in `preferred_citation` validator (`D3.3: A`).
- [ ] `template/.config/mise/tasks/core/lint.jinja:20` *(Template-managed, **[protected: `.config/mise/**`]**)*: add `CITATION.cff` to the `yaml` file list passed to `yamllint` (`D3.3: A`, `C4`).
- [ ] `template/.config/mise/tasks/repo/_metadata.py.jinja:355,415` *(Template-managed, **[protected: `.config/mise/**`]**)*: emit `publiccodeYmlVersion: "0"` (`D3.1: A`) and CodeMeta `4.0` (`D3.2: A`, `C4`).
- [ ] `template/.config/mise/tasks/release/_lib.sh.jinja:24` *(Template-managed, **[protected: `.config/mise/**`]**)*: require `- YYYY-MM-DD` (and optional `[YANKED]`) on released headings in `release_notes()` (`D2.3: A`, `C4`).
- [ ] `template/CHANGELOG.md.jinja` *(Seed-once template)* & `template/.config/rumdl.toml.jinja:10` *(Template-managed)*: add comparison link stub and maintainer/agent note (`D2.1: A`, `C3`), remove `"CHANGELOG.md"` from `exclude` (`D2.2: B`, `C2`), and format root `CHANGELOG.md` via `rumdl fmt` (`C2`).
- [ ] `template/DEVELOPING.md.jinja:196-207` *(Project-owned)* & `template/.agents/skills/release/SKILL.md.jinja:24` *(Template-managed, **[maintainer-reviewed: `.agents/**`]**)*: sync `SKILL.md` to `"optional known scope"` (`D1.3: A`) and add `CITATION.cff` + `mise run repo:gen` step to manual release prep (`D1.2: A`, `C3`, `C4`).
- [ ] *(Confirm via `C1`:)* Keep `includes/python.jinja` clean while updating `markurtz/git-versioned` upstream (`C1: A`), or add temporary `regex_archive` (`C1: B`).
- [ ] `tests/integration/test_root_files.py`, `tests/renders/test_render_verbs.py` *(Generator-only)*: update assertions to CodeMeta `4.0` (`L286`), `publiccode` `"0"` (`L292`), add `CITATION.cff` `yaml.safe_load` check (`D4.1: A`), and test dated `release:verify` rejection of undated headings (`D2.3: A`).
- [ ] **Stage D & Cross-Task Docs (`C3`, `C5`):** Author newcomer-focused general-approach essay at `docs/concepts/files/changelog-versioning-and-metadata.md`, add entry to `docs/concepts/index.md` + `zensical.toml` (if needed), update Vale vocabulary if needed, sync `docs/concepts/files/governance-and-maintainers.md:24` (`T24`: `CodeMeta 4.0`) and `docs/concepts/workflows/release-workflows.md:79` (`T13`: ISO date gate), and mark `T26` done in `plans/docs-deep-dives-prd.md`.
- [ ] Propagate & verify: `mise run self`, `mise run gen`, `mise run format`, `mise run snapshots`, `mise run docs:links`, `mise run docs:prose`, `mise run check`, `mise run self --check`, and `mise run test-int`.

### Pre-Implementation Confirmation Points (`C1`–`C5`)

*(Replaces resolved `Q1`–`Q4`; mirrors `L0` cards `C1`–`C5` in `.renders/decision-26-changelog-versioning-and-metadata.html`.)*

1. **`C1` — Standard `.git_archival.txt` Interim Handling (`D1.1` W + `D4.2` A):** **(A, Recommended)** Leave `includes/python.jinja` clean while `markurtz/git-versioned` is updated upstream to support `node`/`node-date`/`describe-name` natively (zero temporary `pyproject.toml` boilerplate or migration note needed), OR **(B)** add a temporary `[tool.gitversioned]` `regex_archive` shim in `includes/python.jinja` and root `pyproject.toml` until upstream ships?
2. **`C2` — Un-excluding `CHANGELOG.md` in `rumdl.toml` (`D2.2` B):** Live `rumdl check --no-exclude CHANGELOG.md` passed `[MD024]` and flagged only 3 blank-line issues (`MD076` L152, `MD032` L365, `MD022` L366). **(A, Recommended)** Remove `"CHANGELOG.md"` from `exclude` in `template/.config/rumdl.toml.jinja`, keep `[MD024]`, and run `rumdl fmt` on root `CHANGELOG.md`, OR **(B)** also add `per-file-ignores` for `CHANGELOG.md`?
3. **`C3` — Cross-Task Doc Sync (`T08`, `T13`, `T24`):** **(A, Recommended)** Update `docs/concepts/files/governance-and-maintainers.md:24` (`T24`: `CodeMeta 3.0` -> `4.0`), add the `## [X.Y.Z] - YYYY-MM-DD` date check note to `docs/concepts/workflows/release-workflows.md:79` (`T13`), and distinguish external contributors (`CONTRIBUTING.md`: rely on PR titles) from maintainers/local agents curating `[Unreleased]` in `CHANGELOG.md.jinja` / `SKILL.md.jinja`, OR **(B)** leave sibling concept docs untouched?
4. **`C4` — Simplified CI/CD Posture & Protected-Path Sign-Off:** **(A, Recommended)** Approve `[protected]` edits under `template/.config/mise/tasks/{core/lint,release/_lib.sh,repo/_metadata.py}.jinja` and `[maintainer-reviewed]` `template/.agents/skills/release/SKILL.md.jinja` while keeping zero new workflows, zero SaaS tools, and letting Renovate bump `amannn/action-semantic-pull-request` `v6.1.3` -> `v6.1.4`, OR **(B)** also bump `semantic_pr` to `v6.1.4` in `includes/ci.jinja` now?
5. **`C5` — Stage D Concept Essay Rewrite Blueprint (`docs/concepts/files/changelog-versioning-and-metadata.md`):** **(A, Recommended)** Write a newcomer-friendly general-approach essay (Overview & Context -> End-to-End Lifecycle Mermaid -> Three Core Pillars & Rationale -> Trade-Offs Table -> Adapting Outside vs. Extending Internally -> See Also) that avoids over-indexing on gap-analysis history, OR **(B)** customize sections/emphasis?

### Sign-Off Record

- **Decision Status:** `Approved` *(`Pending` | `Pending Confirmation (C1–C5)` | `Approved` | `Changes Requested`)*
- **Approved By:** Maintainer (`DECISIONS: T26` submitted `2026-11-29`)
- **Date:** `2026-11-29`
- **Notes:** Approved `C1`–`C5 = A`, `D1.1: W(...)`, `D1.2: A`, `D1.3: A`, `D2.1: A`, `D2.2: B`, `D2.3: A`, `D3.1: A`, `D3.2: A`, `D3.3: A`, `D4.1: A`, `D4.2: A`, `SETTLED_OVERRIDES: none`. Pre-tool `guard.py` hook enforces `.config/agents.toml [protected]` on `template/.config/mise/tasks/**`; those 4 edits + matching test assertions are staged cleanly in `.renders/t26-protected.patch` for maintainer application.

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied (Non-Protected):**
  - `copier.yml:433`: require non-empty `authors` list alongside `type` and `title` on `preferred_citation`.
  - `template/CHANGELOG.md.jinja`: updated note separating external contributors vs. maintainer/agent curation and added bottom `[Unreleased]` compare link.
  - `template/.config/rumdl.toml.jinja:10`: un-excluded `CHANGELOG.md` so `rumdl` checks it (`[MD024]` stays active).
  - `template/DEVELOPING.md.jinja` & `DEVELOPING.md`: added `CITATION.cff` version/date stamping + `mise run repo:gen` to manual `## Releasing`.
  - `template/.agents/skills/release/SKILL.md.jinja`: aligned `optional known scope`, maintainer `[Unreleased]` curation, and `CITATION.cff` + `repo:gen`.
  - `CHANGELOG.md`: added `### Migrations` notes and auto-formatted 3 blank lines via `mise run format`.
  - `tests/integration/test_github_files.py` (`preferred_citation` `authors` + `test_preferred_citation_requires_authors`) and `tests/integration/test_root_files.py` (`test_citation_cff_valid_yaml`).
- **Applied by Maintainer via `.renders/t26-protected.patch` (Protected `.config/mise/tasks/**`) & Propagated:**
  - `template/.config/mise/tasks/core/lint.jinja:20` (added `'CITATION.cff'` to `yaml` list) -> `.config/mise/tasks/core/lint`
  - `template/.config/mise/tasks/repo/_metadata.py.jinja` (`codemeta/4.0`, `publiccodeYmlVersion: "0"`, docstrings) -> `.config/mise/tasks/repo/_metadata.py`, `codemeta.json`, `publiccode.yml`
  - `template/.config/mise/tasks/release/_lib.sh.jinja` & `verify.jinja` (require `- YYYY-MM-DD` with optional `[YANKED]` on released headings) -> `.config/mise/tasks/release/_lib.sh`, `.config/mise/tasks/release/verify`
  - Matching assertions/tests in `tests/integration/test_root_files.py:286,292` and `tests/renders/test_render_verbs.py` (`test_release_verify_needs_changelog`, `test_release_verify_requires_date`)
  - Propagated via `mise run self && mise run gen && mise run snapshots` (`general`, `minimal`, `polyglot`, `python` snapshots updated).
- **Checks Run (Maintainer post-patch):**
  - `mise run check`: `python:types` passed, `python:lint` passed, `core:lint` passed (`No issues found in 150 files`), `python:test-unit` passed (`251 passed`).
  - `mise run self --check`: `self-hosted files are current`.
  - `mise run python:test-int`: `16042 passed, 2797 skipped`.

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/files/changelog-versioning-and-metadata.md` *(newcomer-focused general-approach essay from `.config/docs/doc-template.md`, `technical` profile)*
- **Shared File Updates:** `zensical.toml`, `docs/concepts/index.md`, `docs/concepts/files/governance-and-maintainers.md:24` (`T24` CodeMeta `4.0`), `docs/concepts/workflows/release-workflows.md:79` (`T13` dated `release:verify`), [PRD](../docs-deep-dives-prd.md) row `T26` (`Done`), `.config/vale/styles/config/vocabularies/Project/accept.txt` (`Decan`, `Mens`, `Raemaekers`).
- **Verification Results:**
  - [x] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`)
  - [x] `mise run check` & `mise run self --check` passed
  - [x] `mise run docs:links` (`13323 Total`, `11908 OK`, `0 Errors`) & `mise run docs:prose` (`0 errors, 0 warnings and 0 suggestions in 72 files`)
  - [x] `mise run test-renders -k "general and test_release_verify"` (verified after final patch)

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
