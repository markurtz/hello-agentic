<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T04` — Designing `README.md`: First Contact & Managed Regions

- **Task ID:** `T04` (from [PRD Master Task Roster](../docs-deep-dives-prd.md))
- **Target Doc:** `docs/concepts/files/readme.md`
- **Priority / Scope:** `P0` · `R+O`
- **Current Stage:** `Done` *(Stages A–D complete and verified on `2026-11-25`)*
- **Implementor:** `Antigravity`
- **Reviewer / Decision Sign-Off:** `Approved (markurtz, 2026-11-25)`

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

1. **Design for rapid first-contact orientation:** Readers evaluate a repository in seconds, scanning the top viewport for what the project is, why it exists, whether it is maintained, and how to run or install it. Empirical analysis of 393 GitHub repositories ([Prana et al., 2019](https://arxiv.org/abs/1802.06997)) found that "What" and "How" sections are common, while "Why" (purpose) and project status are frequently omitted; adding explicit section labels improved information discovery for 20 surveyed software professionals.
2. **Keep badges curated, semantic, and proxy-safe:** [Shields.io](https://github.com/badges/shields/blob/master/README.md) (serving over 1.6 billion images per month) and [GitHub workflow status badges](https://docs.github.com/en/actions/how-tos/monitor-workflows/add-a-status-badge) surface build, release, license, and security posture at a glance. Best practice pins workflow badges to the default branch (`?branch=main`) so feature-branch failures do not paint the landing page red, avoids vanity counters, and relies on image proxies such as GitHub's [Camo](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/about-anonymized-urls) to prevent external badge servers from tracking visitor IPs.
3. **Separate high-signal comparison from hype:** High-performing developer tools lead with concrete differentiators, runnable examples, and explicit boundaries ("when not to use it") rather than unverified claims. Both [Standard Readme](https://github.com/RichardLitt/standard-readme/blob/main/spec.md) and [Make a README](https://github.com/dguo/make-a-readme) emphasize self-contained orientation, matching descriptions across manifests, and keeping examples linted or tested.
4. **Use `<picture>` with `prefers-color-scheme` for theme-aware media:** GitHub officially supports the HTML `<picture>` element with `media="(prefers-color-scheme: dark)"` and `light` `<source>` elements ([GitHub Basic Writing Syntax](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax#the-picture-element)) rather than deprecated URL hash hacks (`#gh-dark-mode-only`). Because downstream renderers like PyPI strip `<source>`, the fallback `<img>` `src` must remain legible on light backgrounds.
5. **Author for both GitHub and package registries (or transform explicitly at build time):** GitHub resolves relative links and embeds repo images automatically ([GitHub About READMEs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes)), whereas package registries execute strict HTML sanitizers and diverge on relative link rewriting. Keeping published READMEs publish-safe (absolute HTTPS URLs, no Mermaid or math fences) avoids 404s and broken diagrams on registry pages without duplicating files.
6. **Automate volatile metadata from a single source of truth:** Badges, package tables, install channels, support/security links, and citations drift quickly when maintained by hand. Generating citations directly from [`CITATION.cff` 1.2.0](https://github.com/citation-file-format/citation-file-format/blob/main/schema-guide.md) keeps the README BibTeX block aligned with GitHub's "Cite this repository" button, while marker-delimited managed regions prevent template updates from clobbering project-owned prose.

### Authoritative Specifications, Standards & Frameworks

- **[OpenSSF OSPS Baseline `v2026.08.28`](https://github.com/ossf/security-baseline/blob/main/baseline/OSPS-DO.yaml)** *(released `2026-08-28`, portal at [baseline.openssf.org](https://baseline.openssf.org/))* — Defines Documentation (`DO`) controls:
  - `OSPS-DO-01.01` (Maturity 1–3): When a project has made a release, documentation **MUST** include user guides for all basic functionality (installation, configuration, features, and visible warnings for dangerous actions).
  - `OSPS-DO-02.01` (Maturity 1–3): Documentation **MUST** include a guide for reporting defects (defaulting to the VCS issue tracker or linking clearly from docs and contributing guides).
  - `OSPS-DO-03.01` / `OSPS-DO-03.02` (Maturity 3): Requires release provenance and maintainer identity verification instructions.
  - `OSPS-DO-04.01` (Maturity 3): Requires documenting support scope and duration.
- **[Citation File Format (CFF) `1.2.0`](https://github.com/citation-file-format/citation-file-format/blob/main/schema-guide.md)** *(released `2021-08-09`)* and **[GitHub About CITATION files](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-citation-files)** — YAML 1.2 schema for `CITATION.cff`. GitHub parses it with `ruby-cff` to render APA and BibTeX in the "Cite this repository" modal. Defaults to `@software` for software types, emits `version` and `doi` when present, and honors `preferred-citation` (mapping `article` to `@article`, `conference-paper` to `@inproceedings`, `book` to `@book`, `data`/`database` to `@misc`, etc.).
- **[GitHub Basic Writing & Formatting Syntax](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax)** and **[About READMEs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes)** — Specifies GitHub's auto-generated heading outline, relative path resolution, `<picture>` theme support, and five alert types (`[!NOTE]`, `[!TIP]`, `[!IMPORTANT]`, `[!WARNING]`, `[!CAUTION]`), recommending at most one or two non-consecutive alerts per document.
- **[GitHub Workflow Status Badges](https://docs.github.com/en/actions/how-tos/monitor-workflows/add-a-status-badge)** — Documents `https://github.com/OWNER/REPO/actions/workflows/WORKFLOW/badge.svg` plus `?branch=BRANCH-NAME` and `?event=push` query parameters to prevent non-default branches or non-push events from skewing the badge.
- **[GitHub Anonymized URLs (Camo)](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/about-anonymized-urls)** — Proxies external `<img>` assets through `<subdomain>.githubusercontent.com` using [`atmos/camo`](https://github.com/atmos/camo) so external hosts cannot inspect reader browser headers or IPs.
- **PyPI README Pipeline ([`pypa/readme_renderer` `46.0`](https://github.com/pypa/readme_renderer/releases/tag/46.0), released `2026-08-28`, and [`pypa/twine` `7.0.0`](https://github.com/pypa/twine/releases), released `2026-07-28`):**
  - [`markdown.py`](https://github.com/pypa/readme_renderer/blob/main/readme_renderer/markdown.py) parses GFM using `comrak` (`>=0.0.13`, replacing `cmarkgfm` in `45.0` on `2026-06-09`) with `alerts = True`, `shortcodes = True`, `footnotes = True`, `table = True`, `tasklist = True`, and `header_id_prefix = "user-content-"`. It rewrites `#anchor` links to `#user-content-...` (except `fn-*`/`fnref-*`), **does not rewrite relative file or image URLs**, and does not render Mermaid or math blocks.
  - [`clean.py`](https://github.com/pypa/readme_renderer/blob/main/readme_renderer/clean.py) sanitizes HTML using `nh3` (which replaced deprecated `bleach` in `42.0` on `2023-09-07`). `ALLOWED_TAGS` includes `picture`, `img`, `h1`–`h6`, `p`, `div`, `table`, `details`, `summary`, and `align` attributes on headings/paragraphs/`div`/`img` — **but omits `source` from `ALLOWED_TAGS` and omits `srcset`/`media` from `ALLOWED_ATTRIBUTES`**, so `<source>` elements inside `<picture>` are stripped on PyPI.
- **crates.io README Pipeline ([`rust-lang/crates.io` `crates_io_markdown`](https://github.com/rust-lang/crates.io/blob/main/crates/crates_io_markdown/src/lib.rs)):**
  - Parses Markdown via `comrak` (with `alerts`, `autolink`, `description_lists`, `multiline_block_quotes`, `strikethrough`, `table`, `tasklist`, `footnotes`, `header_id_prefix_in_href`) and sanitizes via `ammonia`.
  - Explicitly allows `picture`, `source` (`media`, `srcset`), `input`, `section`, and generic `align`.
  - Rewrites relative links and images (`SanitizeUrl`) to `blob/HEAD/...` or `raw/HEAD/...` (adding `?sanitize=true` for `.svg`) only when `Cargo.toml` sets a `github.com`, `gitlab.com`, or `bitbucket.org` `repository` URL; rejects `::` rustdoc intralinks; allows `language-mermaid` class on `<code>` without rendering diagrams.
- **npm README Pipeline ([`npm/documentation` About package README files](https://github.com/npm/documentation/blob/main/content/packages-and-modules/contributing-packages-to-the-registry/about-package-readme-files.mdx)):**
  - Requires `README.md` at the package root; renders on `npmjs.com` as GitHub Flavored Markdown via GitHub's REST Markdown API; updates only when publishing a new version.
- **[Standard Readme](https://github.com/RichardLitt/standard-readme/blob/main/spec.md)** — Prescriptive library specification enforcing exact section order, a `<120`-character short description matching the package manifest and GitHub description, newline-delimited badges, and linted code examples.
- **Current State of Repository README & Docs Tooling (Verified `2026-11-24`):**
  - `rumdl`: pinned at `0.3.5`; latest release [`v0.3.6`](https://github.com/rvben/rumdl/releases) (`2026-11-24`).
  - `lychee`: pinned at `0.24.2`; latest release [`lychee-v0.24.2`](https://github.com/lycheeverse/lychee/releases) (`2026-05-01`).
  - `twine`: pinned at `7.0.0`; latest release [`7.0.0`](https://github.com/pypa/twine/releases) (`2026-07-28`).
  - `reuse`: pinned at `6.3.0`; latest on [PyPI](https://pypi.org/pypi/reuse/json) is `6.3.0` (`2026-10-30`; GitHub latest tag is `v6.2.0`, `2025-10-27`).
  - Live external badge endpoints verified returning HTTP `200` on `2026-11-24`: `https://api.reuse.software/badge/github.com/fsfe/reuse-tool`, `https://api.scorecard.dev/projects/github.com/ossf/scorecard/badge`, and `https://www.bestpractices.dev/projects/1/badge`.

### Common Production Setups & Trade-Off Patterns

| Approach / Pattern | Strengths | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **Managed comment regions (`<!-- >>> template:NAME -->` spliced by a local script)** *(used here)* | Eliminates drift in badges, install channels, links, and citations; preserves project-owned prose outside markers across `copier update`; zero runtime build plugins | Introduces HTML comment markers in raw Markdown; requires running `repo:gen` and keeping marker syntax intact | Multi-block templates and polyglot repos that need unified metadata across ecosystems |
| **Pure hand-written `README.md`** | Zero tooling or marker noise; complete editorial freedom | Badges, install commands, policy links, and BibTeX citations drift silently; `copier update` causes frequent merge conflicts | Single-purpose or static repositories that never take template updates |
| **[`hatch-fancy-pypi-readme`](https://github.com/hynek/hatch-fancy-pypi-readme)** (`25.1.0`, `2025-05-01`) | Strongest alternative for Python libraries: transforms a GitHub-centric `README.md` into a custom PyPI page at build time (rewriting relative links, slicing sections, appending `CHANGELOG.md`) | Python/Hatch-only; creates divergence between GitHub's README and PyPI's rendered package page | Python-only packages hosted on Hatch that rely heavily on relative links or custom PyPI release notes |
| **[`cargo-rdme`](https://github.com/orium/cargo-rdme)** (`v2.2.3`, `2026-09-20`) | Strongest alternative for Rust crates: generates `README.md` from `lib.rs` rustdoc (`//!`) comments via `<!-- cargo-rdme -->` markers and resolves rustdoc intralinks | Rust-only; intralink resolution requires a pinned nightly Rust toolchain; unsuitable for repo-level multi-language READMEs | Rust library crates whose primary API documentation lives in `src/lib.rs` |
| **[`cogapp` / Cog](https://pypi.org/project/cogapp/)** (`3.6.1`, `2026-11-15`) | Strongest generic region-splicing alternative: runs arbitrary embedded Python blocks inside comment markers in any text file | Mixes executable Python code into `README.md` and adds an extra build dependency | Standalone repos wanting ad-hoc generated tables or CLI `--help` output inside Markdown |
| **Root symlink to primary package README** (e.g., `biomejs/biome`) | Single file for both GitHub repo root and primary registry package; zero duplication | Breaks or confuses tools on Windows without developer symlink settings; cannot summarize multiple published packages at root | Monorepos shipping a single primary npm/crates package |
| **[`Standard Readme`](https://github.com/RichardLitt/standard-readme/blob/main/spec.md)** | Strongest organizational standardization alternative: strict section titles, ordering, and `<120`-char short descriptions | Rigid section structure does not accommodate polyglot comparison tables, managed sub-regions, or bespoke product landing sections | Large suites of small, uniform open-source libraries |

### Real-World Ecosystem Benchmark (7 Active OSS Repositories, Read Directly on `2026-11-24`)

| Repository | Lines | Header & Visuals | Badges | Navigation & Core Structure | Notable Pattern |
| :--- | :---: | :--- | :--- | :--- | :--- |
| [`astral-sh/ruff`](https://github.com/astral-sh/ruff/blob/main/README.md) | `454` | `# Ruff`, centered `<picture>` light/dark benchmark SVG | 6 badges in 1 row (endpoint, PyPI v, license, pyversions, CI, Discord) | `Docs \| Playground` bar -> bullets -> Testimonials -> TOC -> Getting Started -> Installation -> Usage -> Config -> Rules -> Contributing | Uses `<!-- Begin section: Overview -->` marker for downstream docs reuse |
| [`astral-sh/uv`](https://github.com/astral-sh/uv/blob/main/README.md) | `326` | `# uv`, centered `<picture>` light/dark benchmark SVG | 3 badges in 1 row (PyPI v, pyversions, Discord) via HTML `<a><img>` | Highlights -> Installation -> Documentation -> Features -> Contributing -> FAQ -> Acknowledgements -> License | Keeps badge count minimal (`3`) and pairs `uv` with `pip`/`pipx` install alternatives |
| [`jdx/mise`](https://github.com/jdx/mise/blob/main/README.md) | `300` | `<div align="center"><h1 align="center"><a><picture>...</picture><br>mise-en-place</a></h1>` | 4 `for-the-badge` Shields badges + 2 theme-aware `<picture>` Star History badges | Bold tagline + `•`-separated link bar -> What is mise? -> Quickstart -> Everyday commands -> Bootstrap -> Docs -> Help | Wraps `<picture>` inside `<h1 align="center">` so logo-led headers preserve an `<h1>` |
| [`pydantic/pydantic`](https://github.com/pydantic/pydantic/blob/main/README.md) | `70` | `# Pydantic Validation` | 9 badges in 1 row (incl. `?branch=main` CI badge and `llms.txt` badge) | Ultra-concise pitch -> Logfire -> V1 vs V2 -> Help -> Installation -> A Simple Example -> Contributing -> Security | Pins CI badge to `?branch=main`; uses `hatch-fancy-pypi-readme` for PyPI packaging |
| [`tokio-rs/tokio`](https://github.com/tokio-rs/tokio/blob/master/README.md) | `265` | `# Tokio` | 4 reference-style Markdown badges in 1 row (crates.io, MIT, CI, Discord) | 3-bullet value prop *above* badges + `Website \| Guides \| ...` bar -> Overview -> Example -> Getting Help -> Contributing -> Related Projects -> Changelog -> Supported Rust Versions -> Release schedule -> Bug patching policy -> License | Places "why use it" bullets before badges; explicitly documents MSRV and release schedule |
| [`biomejs/biome`](https://github.com/biomejs/biome/blob/main/packages/%40biomejs/biome/README.md) | `1` (symlink) / pkg README | Centered `<picture>` dark/light banner | 5 reference-style badges in 1 row (`badgen.net`, `npmx.dev`, GitHub Actions) | 12-language translation bar -> bold-lead paragraphs -> features & community | Root `README.md` is a symlink (`./packages/@biomejs/biome/README.md`) |
| [`fastapi/fastapi`](https://github.com/fastapi/fastapi/blob/master/README.md) | — | Centered `<p align="center">` logo + `<em>` tagline | 4 HTML badges in 1 row (incl. `?event=push&branch=master` CI badge) | Horizontal-rule fenced Docs/Source links -> key features -> Sponsors -> Installation -> Example | Pins CI badge with both `?event=push&branch=master` |

### Failure Modes, Incidents & Empirical Evidence

- **Missing purpose and status sections degrade first contact ([Prana et al., 2019](https://arxiv.org/abs/1802.06997)):** Annotating `4,226` sections across `393` GitHub repositories revealed widespread omission of purpose and status information; explicit section signaling improved discoverability for `20` surveyed developers.
- **Badges act as maintenance signals ([Trockman et al., ICSE 2018](https://doi.org/10.1145/3180155.3180209)):** Empirical study of npm repository badges formalized badges as social signals of build health, quality, and maintenance activity.
- **Sanitizer allowlist bugs and stripped `<source>` tags ([`pypa/readme_renderer` `45.0`–`46.0`](https://github.com/pypa/readme_renderer/blob/main/CHANGES.rst)):**
  - PR [`#368`](https://github.com/pypa/readme_renderer/pull/368) (`2026-06-05`, fixed in `45.0`) fixed a bug where custom `clean()` tag/attribute allowlists were silently ignored.
  - PR [`#370`](https://github.com/pypa/readme_renderer/pull/370) (`2026-06-09`, fixed in `45.0`) fixed interactive task-list `<input>` controls by enforcing `disabled=""`.
  - In [`clean.py`](https://github.com/pypa/readme_renderer/blob/main/readme_renderer/clean.py) (`46.0`), `<picture>` is allowed (PR [`#299`](https://github.com/pypa/readme_renderer/pull/299), `2024-01-22`), but `<source>` and `srcset` are not in `ALLOWED_TAGS`/`ALLOWED_ATTRIBUTES` — meaning PyPI strips `<source>` and renders only the fallback `<img>`.
- **Relative link breakage across registries:** `readme_renderer` never rewrites relative file or image URLs, causing broken links and missing images on PyPI. `crates_io_markdown` rewrites relative paths only when `Cargo.toml` specifies a GitHub, GitLab, or Bitbucket `repository` URL, and rewrites them against `HEAD` rather than the released tag — so paths moved later on `main` break historical crate pages.
- **External badge tracking and availability coupling:** Unproxied external image URLs leak visitor IP addresses and user-agent headers, which platforms mitigate via [GitHub Camo](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/about-anonymized-urls); relying on external SVG generators (`shields.io`, `api.scorecard.dev`, `api.reuse.software`, `bestpractices.dev`) ties README visual integrity to third-party uptime.

### What Changed in the Last 12 Months (Nov 2025 – Nov 2026)

- **`pypa/readme_renderer` `45.0` (`2026-06-09`) & `46.0` (`2026-08-28`):** Switched Markdown parsing from `cmarkgfm` to Rust-backed `comrak`, added footnote and inline anchor support, fixed `nh3` allowlist enforcement and disabled checkbox inputs (`45.0`), and enabled GFM alerts as semantic HTML admonitions plus GitHub emoji shortcodes (`46.0`).
- **OpenSSF OSPS Baseline `v2026.08.28` (`2026-08-28`):** Updated documentation control requirements (`OSPS-DO-01` through `OSPS-DO-04`) in Gemara YAML.
- **Ecosystem tooling updates:** `twine` `7.0.0` (`2026-07-28`), `reuse` `6.3.0` (`2026-10-30`), `lychee` `v0.24.2` (`2026-05-01`), `cargo-rdme` `v2.2.3` (`2026-09-20`), `cogapp` `3.6.1` (`2026-11-15`), and `rumdl` `v0.3.6` (`2026-11-24`).

### Verified Primary Sources & General References

| Source / Spec | Type | Version & Release Date | URL | Accessed | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| OpenSSF OSPS Baseline (`OSPS-DO.yaml`) | Spec | `v2026.08.28` (`2026-08-28`) | <https://github.com/ossf/security-baseline/blob/main/baseline/OSPS-DO.yaml> | `2026-11-24` | `OSPS-DO-01.01`–`04.01` documentation and defect-reporting requirements |
| Citation File Format Schema Guide | Spec | `1.2.0` (`2021-08-09`) | <https://github.com/citation-file-format/citation-file-format/blob/main/schema-guide.md> | `2026-11-24` | `CITATION.cff` required fields, `version`, `doi`, and `preferred-citation` semantics |
| GitHub Docs: About CITATION files | Official Docs | Rolling | <https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-citation-files> | `2026-11-24` | GitHub `ruby-cff` BibTeX mapping (`@software`, `@article`, `@inproceedings`, etc.) |
| GitHub Docs: Basic Writing & Formatting Syntax | Official Docs | Rolling | <https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax> | `2026-11-24` | `<picture>` theme support, 5 GFM alert types, and alert restraint guidance |
| GitHub Docs: About READMEs | Official Docs | Rolling | <https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes> | `2026-11-24` | Auto-generated outline TOC, section links, and relative path behavior |
| GitHub Docs: Adding a workflow status badge | Official Docs | Rolling | <https://docs.github.com/en/actions/how-tos/monitor-workflows/add-a-status-badge> | `2026-11-24` | `?branch=` and `?event=` parameters on workflow status badges |
| GitHub Docs: About anonymized URLs | Official Docs | Rolling | <https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/about-anonymized-urls> | `2026-11-24` | GitHub Camo image proxy anonymizing reader requests |
| GitHub Changelog: Theme context for images | Changelog | `2021-11-24` | <https://github.blog/changelog/2021-11-24-specify-theme-context-for-images-in-markdown/> | `2026-11-24` | Historical introduction of theme context for Markdown images |
| `pypa/readme_renderer` (`clean.py`, `markdown.py`, `CHANGES.rst`, PRs `#299`, `#368`, `#370`, `#374`) | Source & Release Notes | `46.0` (`2026-08-28`) | <https://github.com/pypa/readme_renderer/releases/tag/46.0> | `2026-11-24` | `comrak` + `nh3` pipeline, GFM alerts, `picture` without `source`, no relative URL rewriting |
| `rust-lang/crates.io` (`crates_io_markdown/src/lib.rs`) | Source | `main` (`2026-11-24`) | <https://github.com/rust-lang/crates.io/blob/main/crates/crates_io_markdown/src/lib.rs> | `2026-11-24` | `comrak` + `ammonia`, `picture`/`source` support, `SanitizeUrl` `HEAD` link rewriting |
| `npm/documentation` (`about-package-readme-files.mdx`) | Official Docs | `main` (`2026-11-24`) | <https://github.com/npm/documentation/blob/main/content/packages-and-modules/contributing-packages-to-the-registry/about-package-readme-files.mdx> | `2026-11-24` | Root `README.md` GFM rendering via GitHub API and publish-time updates |
| Standard Readme Specification | Spec | `main` (`2026-11-24`) | <https://github.com/RichardLitt/standard-readme/blob/main/spec.md> | `2026-11-24` | Prescriptive library README section order and `<120`-char description rule |
| Make a README (`dguo/make-a-readme`) | General Reference | `main` (`2026-11-24`) | <https://github.com/dguo/make-a-readme> | `2026-11-24` | Community README checklist and template conventions |
| `badges/shields` (`README.md`) | Official Docs | `master` (`2026-11-24`) | <https://github.com/badges/shields/blob/master/README.md> | `2026-11-24` | Shields.io architecture and >1.6B monthly badge volume |
| `hynek/hatch-fancy-pypi-readme` | Release & Docs | `25.1.0` (`2025-05-01`) | <https://github.com/hynek/hatch-fancy-pypi-readme/releases/tag/25.1.0> | `2026-11-24` | Build-time PyPI README assembly alternative |
| `orium/cargo-rdme` | Release & Docs | `v2.2.3` (`2026-09-20`) | <https://github.com/orium/cargo-rdme/releases/tag/v2.2.3> | `2026-11-24` | Rustdoc-to-README generation alternative |
| `cogapp` (PyPI) | Release | `3.6.1` (`2026-11-15`) | <https://pypi.org/project/cogapp/> | `2026-11-24` | Embedded-Python file region generation alternative |
| `pypa/twine` | Release | `7.0.0` (`2026-07-28`) | <https://github.com/pypa/twine/releases/tag/7.0.0> | `2026-11-24` | Local `twine check --strict` validation against `readme_renderer` |
| `rvben/rumdl` | Release | `v0.3.6` (`2026-11-24`) | <https://github.com/rvben/rumdl/releases> | `2026-11-24` | Latest `rumdl` Markdown linter/formatter version |
| `lycheeverse/lychee` | Release | `lychee-v0.24.2` (`2026-05-01`) | <https://github.com/lycheeverse/lychee/releases/tag/lychee-v0.24.2> | `2026-11-24` | Latest `lychee` link checker version |
| `reuse` (PyPI & GitHub) | Release | `6.3.0` (`2026-10-30`) | <https://pypi.org/project/reuse/6.3.0/> | `2026-11-24` | Latest REUSE compliance tool version |
| Prana et al. (2019), *Categorizing the Content of GitHub README Files* | Academic Paper | `arXiv:1802.06997` (`2018-07-30` v2) | <https://arxiv.org/abs/1802.06997> | `2026-11-24` | Empirical study of 4,226 sections across 393 repos and 20-developer study |
| Trockman et al. (2018), *Adding Sparkle to Social Coding* | Academic Paper (Crossref) | ICSE 2018 (`2018-05-27`) | <https://doi.org/10.1145/3180155.3180209> | `2026-11-24` | Bibliographic record for empirical badge study in npm |
| `astral-sh/ruff` `README.md` | OSS Repo File | `main` (`2026-11-24`) | <https://github.com/astral-sh/ruff/blob/main/README.md> | `2026-11-24` | Real-world benchmark (`454` lines, `<picture>`, 6 badges, section marker) |
| `astral-sh/uv` `README.md` | OSS Repo File | `main` (`2026-11-24`) | <https://github.com/astral-sh/uv/blob/main/README.md> | `2026-11-24` | Real-world benchmark (`326` lines, `<picture>`, 3 badges) |
| `jdx/mise` `README.md` | OSS Repo File | `main` (`2026-11-24`) | <https://github.com/jdx/mise/blob/main/README.md> | `2026-11-24` | Real-world benchmark (`<h1 align="center"><picture>...</picture></h1>`) |
| `pydantic/pydantic` `README.md` | OSS Repo File | `main` (`2026-11-24`) | <https://github.com/pydantic/pydantic/blob/main/README.md> | `2026-11-24` | Real-world benchmark (`70` lines, `?branch=main` CI badge, `llms.txt` badge) |
| `tokio-rs/tokio` `README.md` | OSS Repo File | `master` (`2026-11-24`) | <https://github.com/tokio-rs/tokio/blob/master/README.md> | `2026-11-24` | Real-world benchmark (value bullets before badges, reference badges, MSRV) |
| `biomejs/biome` `README.md` & package `README.md` | OSS Repo File | `main` (`2026-11-24`) | <https://github.com/biomejs/biome/blob/main/packages/%40biomejs/biome/README.md> | `2026-11-24` | Real-world benchmark (root symlink, `<picture>`, i18n bar) |
| `fastapi/fastapi` `README.md` | OSS Repo File | `master` (`2026-11-24`) | <https://github.com/fastapi/fastapi/blob/master/README.md> | `2026-11-24` | Real-world benchmark (`?event=push&branch=master` CI badge, centered logo) |

### Unverified Leads

- **Trockman et al. (ICSE 2018) full-text PDF:** `https://www.cs.cmu.edu/~bvasiles/pubs/icse18.pdf` returned HTTP `404`; the search-suggested arXiv ID `1803.02030` resolves to an unrelated physics paper. Only Crossref bibliographic metadata (`DOI: 10.1145/3180155.3180209`) is cited above; no internal paper statistics are claimed.
- **Art of README (`art-of-readme`):** Raw GitHub fetches for `noffle/art-of-readme` and `hackergrrl/art-of-readme` returned HTTP `404`, so no content claims are drawn from it.
- **Exact GitHub Changelog post deprecating `#gh-dark-mode-only`:** The `2022-05-19` GitHub Issues changelog page did not contain the deprecation text in the fetched snippet; `<picture>` support is verified directly from `github/docs` (`basic-writing-and-formatting-syntax.md`) instead.
- **Specific Shields.io outage postmortems and "CamoLeak" write-ups:** Appeared only in search summaries without primary advisory inspection, so no incident dates or details are cited.
- **Direct local `rumdl` execution on a synthetic `logo_light` header:** Blocked in sandbox by `mise` trust symlink permissions (`Operation not permitted`) and absent local `rumdl` binary path; `MD041` risk is inferred directly from `template/.config/rumdl.toml.jinja` (lines 30–42) and `.mise/tasks/repo/_readme.py` (lines 404–419).

---

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts

- Root files & configs: `README.md`, `.config/readme.toml`, `CITATION.cff`, `NOTICE`, `.config/mise/tasks/repo/_readme.py`, `.config/mise/tasks/core/readme`, `.config/mise/tasks/template/strip`
- Template & include sources: `template/README.md.jinja`, `template/.config/readme.toml.jinja`, `template/CITATION.cff.jinja`, `template/.config/mise/tasks/repo/_readme.py.jinja`, `template/.config/mise/tasks/core/readme.jinja`, `template/.config/mise/tasks/repo/gen.jinja`, `template/.config/mise/tasks/core/lint.jinja`, `template/.config/rumdl.toml.jinja`, `template/.config/lychee.toml.jinja`, `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/.scripts/macros.py.jinja`, `includes/package_readme.jinja`, `defaults/README.md.jinja`
- Optional & block-specific READMEs: `template/{% if 'python' in enabled_blocks %}{{ block_folders['python'] }}{% endif %}/{% if block_folders['python'] != '.' %}README.md{% endif %}.jinja`, `template/{% if 'rust' in enabled_blocks %}{{ block_folders['rust'] }}{% endif %}/{% if block_folders['rust'] != '.' %}README.md{% endif %}.jinja`, `template/{% if 'web' in enabled_blocks %}{{ block_folders['web'] }}{% endif %}/{% if block_folders['web'] != '.' %}README.md{% endif %}.jinja`, `template/{% if enabled_blocks | select('in', ['cli', 'python-ext', 'wasm']) | list %}crates{% endif %}/{% if 'cli' in enabled_blocks %}cli{% endif %}/README.md.jinja`, `template/{% if enabled_blocks | select('in', ['cli', 'python-ext', 'wasm']) | list %}crates{% endif %}/{% if 'python-ext' in enabled_blocks %}python-ext{% endif %}/README.md.jinja`, `template/{% if enabled_blocks | select('in', ['cli', 'python-ext', 'wasm']) | list %}crates{% endif %}/{% if 'wasm' in enabled_blocks %}wasm{% endif %}/README.md.jinja`, `template/{% if 'contract' in enabled_blocks %}packages{% endif %}/client/README.md.jinja`
- Block tool & build definitions: `blocks/core/tools.toml.jinja`, `blocks/core/mise.toml.jinja`, `blocks/python/tools.toml.jinja`, `blocks/python/mise.toml.jinja`, `blocks/rust/mise.toml.jinja`, `blocks/wasm/mise.toml.jinja`
- Generator & copier configuration: `copier.yml`, `src/template_tools/selfhost.py`
- Snapshots & tests: `tests/snapshots/minimal/README.md`, `tests/snapshots/python/README.md`, `tests/snapshots/polyglot/README.md`, `tests/unit/test_readme_standard.py`, `tests/integration/test_render_structure.py`, `tests/integration/test_update.py`

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Header & Logo `<h1>` Semantics (`G1`)** | Every README starts with a single `<h1>` (even when logo-led, e.g., `jdx/mise`'s `<h1 align="center"><picture>...</picture></h1>`), preserving accessibility and heading rules | When `logo_light` is empty, `header()` emits `<h1 align="center">{project.name}</h1>` (`.mise/tasks/repo/_readme.py:418`, `README.md:7`). When `logo_light` is set, `header()` emits `<p align="center"><picture>...</picture></p>` (`.mise/tasks/repo/_readme.py:404-416`) with no `<h1>` anywhere in `README.md`, while `template/.config/rumdl.toml.jinja:30-42` only exempts `docs/project/*.md`, `CLAUDE.md`, `GEMINI.md`, and `.github/**/*.md` from `MD041` | **Major** — Setting `logo_light` drops `<h1>` and can trip `MD041` | Wrapping `<picture>` in `<h1 align="center">` restores document semantics and satisfies `MD041` with zero visual regression |
| **`CITATION.cff` Parity (`G2`)** | README BibTeX matches GitHub's "Cite this repository" (`ruby-cff`): honors `preferred-citation` (with mapped BibTeX type), `version`, and `doi` | `template/CITATION.cff.jinja:30-33` writes `preferred-citation` (from `copier.yml:408-414`) and lines 28–29 note `version` and `date-released` are stamped on release; however, `_cff()` and `citation()` (`.mise/tasks/repo/_readme.py:836-871, 1011-1049`) hardcode `@software{...}`, ignore `preferred-citation`, and ignore `version` and `doi` | **Major** — README BibTeX contradicts GitHub's citation button whenever `preferred-citation`, `version`, or `doi` is set | Parsing `preferred-citation`, `version`, and `doi` in `_cff()`/`citation()` keeps both sources consistent while remaining stdlib-only |
| **Header Link Bar & `ROADMAP.md` (`G3`)** | Links route to the project's actual roadmap artifact when present, falling back to milestones | `links()` (`.mise/tasks/repo/_readme.py:539-557`, `README.md:47`) unconditionally links `Roadmap` to `{project.repo}/milestones`, ignoring `ROADMAP.md` rendered when `copier.yml:310-313` (`roadmap = true`) is enabled | **Minor** — Renders with `ROADMAP.md` still link the header `Roadmap` pill to `/milestones` | Checking `ROADMAP.md` in `_files()` and routing to `{docs}/project/roadmap/` (or `blob("ROADMAP.md")`) makes the opt-in visible from the top bar |
| **Workflow Status Badges (`G4`)** | Workflow badges include `?branch=<default>` so feature branches do not turn the README badge red | `badge_rows()` (`.mise/tasks/repo/_readme.py:464-487`, `README.md:23-31`) omits `?branch=main` on both `CI` and `Agent-ready` badge image URLs | **Minor** — Workflow badges reflect latest run across branches/events unless `?branch=main` is appended | Appending `?branch=main` pins status to the default branch; assumes `main` default branch (matching `Project.blob` at `.mise/tasks/repo/_readme.py:161`) |
| **Publish-Safe Registry Checks (`G5`)** | Validate every URL in `srcset` attributes, validate all published root manifests (including non-private `package.json`), and document PyPI's `<source>` stripping | `HTML_LINK` (`.mise/tasks/repo/_readme.py:77`) only captures the first URL inside `srcset="..."` (`target.split()[0]` at line 960); `published_readmes()` (line 887) only checks `pyproject.toml`/`Cargo.toml` at root (not non-private `package.json`); `template/.config/readme.toml.jinja:30-33` does not warn that PyPI strips `<source>` | **Minor** — Multi-URL `srcset` slips past `publish_problems()`, and root non-private `package.json` is unchecked | Splitting `srcset` by comma and checking non-private root `package.json` closes both gaps cleanly |
| **Badge Curation & Budget (`G6`)** | Curated badges (1–9 total) grouped cleanly; avoid clutter on small projects | `badge_rows()` groups into 3 semantic rows (`package`, `quality`, `community`) separated by `<br/>` (`.mise/tasks/repo/_readme.py:422-501`) with `MAX_BADGES = 9` (line 62). In `tests/snapshots/minimal/README.md:14-28`, 3 badges render as 3 separate 1-badge rows; `LICENSE_BADGE` (line 63) uses `.svg` while dynamic Shields badges omit `.svg` | **Minor** — 3 single-badge rows in `minimal` create vertical whitespace; `.svg` suffix is cosmetic | Keeping 3 semantic rows preserves layout consistency across `general`/`python`/`polyglot`; collapsing `minimal` is an open maintainer choice (`Q1`) |
| **Section Order & Starter `Example` (`G7`)** | Lead with overview/value/install/example; polyglot starters represent the chosen `primary` stack | `template/README.md.jinja:24-78` orders `Overview -> Example (python only) -> Why Use -> Comparisons -> When not to use -> Installation -> Packages -> Documentation -> Contributing -> Support & Security -> License -> Citation`. In `tests/snapshots/polyglot/README.md`, `Example` runs before `Why Use` and `Installation`, and renders only when `'python' in enabled_blocks` | **Minor** — `primary = rust` renders without `python` get no root `## Example` demo region | Putting `Example` right under `Overview` hooks evaluators early (and is wrapped in `template:demo`); adding a Rust root demo is an open maintainer choice (`Q2`) |
| **Managed Regions & Update Survival** | Keep generated metadata drift-free while protecting author prose during updates | `repo:gen` (`template/.mise/tasks/repo/gen.jinja:197-200`) splices 11 `<!-- >>> template:NAME -->` regions; `selfhost.py:79, 443-469` protects `README.md` prose; `tests/integration/test_update.py:157-209` proves user edits survive `copier update` | **None** | Preserves author freedom outside markers while eliminating badge/citation/link drift |
| **Package-Level READMEs & Checks** | Separate published crate/npm/Python-ext READMEs with absolute links, verified at build time | `includes/package_readme.jinja:1-47` + per-package templates use `links.blob`; `blocks/python/mise.toml.jinja:101` runs `twine check --strict`; `blocks/rust/mise.toml.jinja:139` checks `README.md` in `cargo package --list`; `blocks/wasm/mise.toml.jinja:78` checks `package/README.md` in tarball | **None** | Enforces registry compatibility in CI before release |
| **Tool Currency (`G8`)** | Keep pinned linters/checkers reasonably current | `blocks/core/tools.toml.jinja:8, 21, 27` pins `rumdl = "0.3.5"` (latest `v0.3.6` released `2026-11-24`), `lychee = "0.24.2"` (latest), `reuse = "6.3.0"` (latest); `blocks/python/tools.toml.jinja:11` pins `twine = "7.0.0"` (latest) | **Minor** — `rumdl` is one patch release behind (`0.3.5` vs `0.3.6`, released today) | Renovate's 3-day patch cooldown (`repo/gen.jinja:284`) intentionally delays same-day patch bumps |

### Ideal vs. As-Built Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

- **30-second structural hierarchy:** Lead with what the project is, why it exists ([Prana et al., 2019](https://arxiv.org/abs/1802.06997)), runnable examples, honest "When not to use it" boundaries, and required user/defect-reporting guides ([OpenSSF OSPS Baseline `OSPS-DO`](https://github.com/ossf/security-baseline/blob/main/baseline/OSPS-DO.yaml)).
- **Accessible headers with light-safe `<picture>` fallback:** Keep one `<h1>` at the top (wrapping `<picture>` in `<h1 align="center">` when logo-led, as in [`jdx/mise`](https://github.com/jdx/mise/blob/main/README.md)), and keep fallback `<img>` legible on light themes because [PyPI `readme_renderer` `46.0`](https://github.com/pypa/readme_renderer/releases/tag/46.0) strips `<source>` and `srcset`.
- **Curated, branch-pinned, privacy-proxied badges:** Group semantic quality/maintenance signals ([Trockman et al., 2018](https://doi.org/10.1145/3180155.3180209)) within a tight budget (`<= 9`, collapsing `<= 3` onto one row), pin workflow badges with `?branch=main` ([GitHub workflow status badges](https://docs.github.com/en/actions/how-tos/monitor-workflows/add-a-status-badge)), and proxy external SVG badges via GitHub [Camo](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/about-anonymized-urls).
- **Publish-safe subset across registries:** Require absolute HTTPS URLs (no relative links, `src`, or `srcset` entries) and forbid Mermaid or math blocks in any published README so pages render cleanly on PyPI (`comrak` + `nh3`), [`crates_io_markdown`](https://github.com/rust-lang/crates.io/blob/main/crates/crates_io_markdown/src/lib.rs), and [npm](https://github.com/npm/documentation/blob/main/content/packages-and-modules/contributing-packages-to-the-registry/about-package-readme-files.mdx).
- **Single-source citation parity:** Derive BibTeX directly from [`CITATION.cff` `1.2.0`](https://github.com/citation-file-format/citation-file-format/blob/main/schema-guide.md), honoring `version`, `doi`, and `preferred-citation` per [GitHub's `ruby-cff`](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-citation-files) entry mapping.
- **Four-tier separation with fail-loudly validation:** Isolate 11 machine-derived HTML-comment regions (`repo:gen` + balanced `_validate_markers()`) from author-owned prose so `copier update` never clobbers custom sections.

#### 2. Directory & File Structure: As-Built (Current) vs. Ideal

```text
As-Built (Current — verified 2026-11-27 after T01–T16)      Ideal Target Setup
──────────────────────────────────────────────────────────   ──────────────────────────────────────────────────────────
template/                                                    template/
├─ README.md.jinja               [implemented - G7/Q2]       ├─ README.md.jinja               [11 markers + demo per primary]
├─ CITATION.cff.jinja            [aligned - G2]              ├─ CITATION.cff.jinja            [CFF 1.2.0 + preferred-citation]
├─ .config/readme.toml.jinja     [implemented - G5]          ├─ .config/readme.toml.jinja     [inputs + PyPI <source> note]
├─ .config/rumdl.toml.jinja      [aligned]                   ├─ .config/rumdl.toml.jinja      [MD033 off, MD041 active on README]
├─ .config/mise/tasks/           [changed by T01/T07]        ├─ .config/mise/tasks/           [repo:gen + core:readme + strip]
│  ├─ repo/gen.jinja             [aligned]                   │  ├─ repo/gen.jinja             [stdlib splicer + --check]
│  ├─ repo/_readme.py.jinja      [G1–G6 + T03 _validate + F1]  │  ├─ repo/_readme.py.jinja      [all size docstrings aligned]
│  ├─ core/readme.jinja          [aligned]                   │  ├─ core/readme.jinja          [publish + tagline + budget gate]
│  ├─ core/lint.jinja            [changed by T07/T09]        │  ├─ core/lint.jinja            [rumdl, lychee, C7, core:readme]
│  └─ template/{% if size !=     [aligned]                   │  └─ template/{% if size !=
│     'general' %}strip.jinja                                │     'general' %}strip.jinja
├─ docs/.scripts/macros.py.jinja [aligned - install_tabs]    ├─ docs/.scripts/macros.py.jinja [imports _readme._channels]
└─ Conditional package/app READMEs:                          └─ Conditional package/app READMEs:
   ├─ python/rust/web README.md.jinja (non-root) [aligned]      ├─ non-root python/rust/web + crates/* READMEs
   ├─ crates/{cli,python-ext,wasm}/README.md.jinja [aligned]    ├─ published packages use package_readme.jinja
   └─ packages/client + apps/{api,desktop} + notebooks [aligned]└─ private workspace/apps omit registry badges
includes/package_readme.jinja    [implemented - Q4]          includes/package_readme.jinja    [extensionless Shields + links.blob]
blocks/core/tools.toml.jinja     [D4.1:C rumdl 0.3.5; T07]    blocks/core/tools.toml.jinja     [rumdl 0.3.5 + lychee/reuse pins]
blocks/{python,rust,wasm}/mise*  [aligned]                   blocks/{python,rust,wasm}/mise*  [twine/cargo/tarball README gates]
src/template_tools/selfhost.py   [implemented - REGION fix]  src/template_tools/selfhost.py   [comment-only marker regex]
defaults/README.md.jinja         [aligned]                   defaults/README.md.jinja         [org .github health defaults README]
Root repo & docs (self-hosted + Stage D):                    Root repo & docs:
├─ README.md & .config/readme.toml [G4/Q4 + F2 5-size]       ├─ README.md & .config/readme.toml [managed regions; 5-size copy]
├─ .config/mise/conf.d/core.toml + mise.lock [rumdl 0.3.5]   ├─ .config/mise/conf.d/core.toml + mise.lock [locked rumdl 0.3.5]
├─ .config/mise/tasks/repo/_readme.py [0 diff vs template]   ├─ .config/mise/tasks/repo/_readme.py [exact template parity]
├─ CITATION.cff                  [aligned]                   ├─ CITATION.cff                  [synced with README Citation]
├─ docs/concepts/files/readme.md [aligned - F3/F4 + rewrite] ├─ docs/concepts/files/readme.md [exact pkg list + T03 _validate]
├─ zensical.toml & docs/concepts/index.md [aligned]          ├─ zensical.toml & docs/concepts/index.md [wired outside llms-full]
└─ tests/{unit/test_readme_standard,unit/test_selfhost,      └─ tests/{unit,integration,snapshots}/ [full G1–G8 + T03 coverage]
   integration/test_{render_structure,update},snapshots}/
```

#### 3. Architecture & Execution Flows: As-Built (Current) vs. Ideal

As-Built matches Ideal end-to-end (`G1`–`G8`, `Q1`–`Q4`, and `F1`–`F5` all applied and verified).

```mermaid
flowchart LR
    cfg["readme.toml, agents.toml and settings.toml"] --> gen["repo:gen and _readme.py"]
    manifests["Manifests, CITATION.cff and ROADMAP.md"] --> gen
    gen --> validate["Validate balanced markers and render 11 regions"]
    prose["Author prose and template:demo"] --> validate
    validate --> splice["Splice template regions into README.md"]
    gen --> pkg["Package README macros and installs"]
    pkg --> macros["docs macros install_tabs"]
    splice --> lint["core:lint, core:readme, rumdl and lychee"]
    lint --> pack["twine check, cargo package and pnpm pack"]
    pack --> update["selfhost.py and copier update preservation"]
```

**What changed from pre-task baseline:**

- **Standardization (`G1`–`G8`, `Q1`–`Q4`, Turn 2 `D4.1`–`D4.4`):** `_readme.py.jinja` now wraps `logo_light` `<picture>` in `<h1>`, honors `preferred-citation` / `version` / `doi`, routes `ROADMAP.md` links, appends `?branch=main` to workflow badges, validates multi-URL `srcset` and non-private root `package.json`, collapses `<= 3` badges to 1 row, uses extensionless Shields URLs, adds `rust` and `web` `## Example` demos in `template/README.md.jinja`, expands root generator `README.md` / metadata to 5 sizes, and keeps `rumdl` `0.3.5` locked per the 7-day cooldown.
- **Cross-task hardening (`T03`, `T01`/`T07`, `T09`):** `T03` added `REGION_MARKER` and `_validate_markers()` to `_readme.py.jinja` so unbalanced region markers fail cleanly; `T01`/`T07`/`T09` relocated tasks from `.mise/tasks/` to `.config/mise/tasks/` and expanded `core:lint` with `mise lock --check`, `jactionlint`, and `gh-actions-lock`.
- **Self-hosting regex fix:** `src/template_tools/selfhost.py` now requires leading comment syntax (`#`, `//`, or `<!--`) on region markers so docstrings and regex literals in `_readme.py` survive `mise run self`.

#### 4. Files, Ownership & Flow Support Matrix (Verified on Disk)

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Live Status vs. Ideal | Gap / Task Ref |
| :--- | :--- | :--- | :--- | :--- |
| `template/README.md.jinja` -> `README.md` | Hybrid (`template/` + `repo:gen` regions + Project prose + `template:demo`) | 11 spliced regions (`header`..`citation`) + primary demo (`python`, `rust`, `web`) + 5-size generator summary | Matches Ideal | `G7`, `Q2`, `D4.4`, `T03` |
| `template/.config/readme.toml.jinja` -> `.config/readme.toml` | Project-owned seed (`template/`, self-host preserved) | Supplies `size`, `primary`, `status`, `bestpractices_id`, `logo_*`, `publish`, `extra_badges` | Matches Ideal *(PyPI `<source>` note at line 32)* | `G5`, `T03` |
| `template/.config/mise/tasks/repo/_readme.py.jinja` -> `.config/mise/tasks/repo/_readme.py` | Template-managed (`mise run self`) | Generates 11 regions; validates balanced markers; runs `core:readme` & feeds `install_tabs()` | Matches Ideal | `G1`–`G6`, `D4.2`, `T03`, `T01` |
| `template/.config/mise/tasks/repo/gen.jinja` -> `.config/mise/tasks/repo/gen` | Template-managed (`mise run self`) | Calls `_readme.render()` + `_readme.splice()`, enforces `--check` | Matches Ideal | `T03`, `T14`, `T16` |
| `template/.config/mise/tasks/core/readme.jinja` -> `.config/mise/tasks/core/readme` | Template-managed (`mise run self`) | Runs `_readme.check()`: relative links/`srcset`, Mermaid/math, taglines, line/badge budget | Matches Ideal | `G5`, `T04` |
| `template/.config/mise/tasks/core/lint.jinja` -> `.config/mise/tasks/core/lint` | Template-managed (`mise run self`) | Executes `rumdl`, `typos`, `reuse`, `C7` `<!-- TEMPLATE:` guard, `core:readme`, offline `lychee` | Matches Ideal | `T07`, `T09`, `T27` |
| `template/.config/mise/tasks/template/{% if size != 'general' %}strip{% endif %}.jinja` | Template-managed (`mise run self`) | Deletes `<!-- >>> template:demo -->` starter `## Example` blocks cleanly | Matches Ideal | `Q2` |
| `template/CITATION.cff.jinja` -> `CITATION.cff` | Project-owned seed / managed CFF 1.2.0 | Feeds `_cff()` and `citation()` (`@software` + `preferred-citation`, `version`, `doi`) | Matches Ideal | `G2`, `D4.4`, `T26` |
| `includes/package_readme.jinja` + 5 package `README.md.jinja` files | Template include + seed (`python`/`rust` non-root + `crates/{cli,python-ext,wasm}`) | Uniform registry badges (extensionless Apache-2.0) and `links.blob` back-links | Matches Ideal | `Q4`, `T02` |
| `packages/client/README.md`, `apps/{api,desktop}/README.md`, `notebooks/README.md` | Seed / Project-owned (`template/`) | Internal workspace/app docs (`packages/*/README.md` still publish-linted by `core:readme`) | Matches Ideal | `G5`, `T42`–`T45` |
| `docs/.scripts/macros.py.jinja` -> `docs/.scripts/macros.py` | Template-managed (`ALWAYS_MANAGED` in `selfhost.py`) | Imports `_readme._channels()` into `install_tabs()` for Docs/README parity | Matches Ideal | `T04`, `T32` |
| `blocks/core/tools.toml.jinja` -> `.config/mise/{conf.d/core.toml,mise.lock}` | Block fragment (`_skip_if_exists` seed) + lockfile | Pins `rumdl = "0.3.5"`, `lychee = "0.24.2"`, `pypi:reuse = "6.3.0"` across 4 platforms | Matches Ideal | `G8`, `D4.1`, `T07` |
| `blocks/{python,rust,wasm}/mise.toml.jinja` | Block fragment (`mise run self`) | Runs `twine check --strict`, `cargo package --list` (`README.md`), `tar` (`package/README.md`) | Matches Ideal | `T30`, `T36`, `T39` |
| `src/template_tools/selfhost.py` & `defaults/README.md.jinja` | Generator-only + org defaults | Keeps `README.md` prose & comment-only `REGION` intact across `self` and `.github` defaults | Matches Ideal | `T03`, `T25`, `T34` |
| `docs/concepts/files/readme.md`, `zensical.toml`, `docs/concepts/index.md` | Project-owned docs (`Stage D`) | Explains design; wired into `nav` & hub outside `llms-full.txt` (`0` Vale / `0` link errors) | Matches Ideal | `T04`, `D4.3`, `T33` |
| `tests/{unit/test_readme_standard,unit/test_selfhost,integration/test_{render_structure,update},snapshots}/` | Generator tests & committed snapshots | Enforces `G1`–`G8`, `Q1`–`Q4`, `_validate_markers()`, `REGION` safety, `copier update` survival | Matches Ideal | `T03`, `T04`, `T29` |

#### 5. Adoption Summary & Remaining Delta for `markurtz/template`

- **Adopted (`G1`–`G6`, `Q1`–`Q4`, Turn 2 `D4.1: C`, `D4.2: A`, `D4.3: A`, `D4.4: B`):** All approved design updates and Turn 2 follow-up fixes (`F1`–`F5`) are landed in `template/`, `includes/`, `blocks/`, `docs/`, and root manifests, synced via `mise install rumdl`, `mise lock`, `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`.
- **Intentional retentions:** Kept the `Overview -> Example -> Why Use -> Comparisons -> Installation -> Packages -> Documentation -> Contributing -> Support & Security -> License -> Citation` flow (`G7` order), stdlib-only execution in `_readme.py` / `repo:gen` (so regions regenerate before `mise run setup`), four-tier ownership without build-time PyPI/hatch rewrites, and zero-exclusion `_skip_if_exists` protection on `CHANGELOG.md`, `ROADMAP.md`, and `.config/mise/conf.d/*.toml`.
- **Migrations & backwards compatibility:** The repository remains unreleased (latest tag `v0.6.1`), so no `_migrations` entries or compatibility shims were needed; `copier update` updates `.config/readme.toml`/`_readme.py` and re-splices markers without disturbing user prose.
- **Remaining delta:** None — zero blockers and zero open follow-ups remain.

---

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write the final `docs/concepts/` essay until the reconciliation decisions below are approved.

### Disposition per Gap

| Gap | Proposed Path Forward | Disposition | Rationale & Cost |
| :--- | :--- | :--- | :--- |
| **`G1`: Missing `<h1>` when `logo_light` is set** | Wrap `<picture>` in `<h1 align="center">...</h1>` in `header()` (`template/.mise/tasks/repo/_readme.py.jinja`) | `Adopt (Change System)` *(Protected: `.mise/tasks/**`)* | Fixes accessibility heading hierarchy and `rumdl` `MD041` when a repo sets `logo_light`. **Cost to change:** 1 function in `_readme.py.jinja` + unit test + `mise run self`; zero snapshot churn (`logo_light` defaults to `""`). **Cost to leave:** any adopter setting `logo_light` loses the document `<h1>` and fails `MD041`. |
| **`G2`: `citation()` ignores `preferred-citation`, `version`, `doi`** | Parse `preferred-citation` (both inline JSON from `tojson` and multi-line YAML), `version`, and `doi` in `_cff()`/`citation()`, mapping CFF types to BibTeX types per GitHub's `ruby-cff` table | `Adopt (Change System)` *(Protected: `.mise/tasks/**`)* | Aligns README BibTeX with GitHub's "Cite this repository" button and `template/CITATION.cff.jinja`. **Cost to change:** ~35 lines in `_readme.py.jinja` + unit tests + `mise run self`; zero snapshot churn for default renders without `preferred-citation`/`version`/`doi`. **Cost to leave:** generated README BibTeX contradicts `CITATION.cff` after the first release or when `preferred-citation` is configured. |
| **`G3`: `links()` ignores `ROADMAP.md` when `roadmap = true`** | Detect `ROADMAP.md` in `_files()` and point the `Roadmap` link to `{docs}/project/roadmap/` (when `zensical.toml` exists) or `project.blob("ROADMAP.md")`, falling back to `{repo}/milestones` | `Adopt (Change System)` *(Protected: `.mise/tasks/**`)* | Surfaces the opt-in `ROADMAP.md` directly in the top link bar. **Cost to change:** ~6 lines in `_readme.py.jinja` + unit test + `mise run self`; zero snapshot churn (`roadmap` defaults to `false`). **Cost to leave:** opt-in `ROADMAP.md` remains hidden behind `docs/` or repo root browsing. |
| **`G4`: Workflow badges lack `?branch=main`** | Append `?branch=main` to `CI` and `Agent-ready` badge image URLs in `badge_rows()` | `Adopt (Change System)` *(Protected: `.mise/tasks/**`)* | Matches GitHub docs best practice (`add-a-status-badge`) and `pydantic/pydantic`. **Cost to change:** 2 lines in `_readme.py.jinja` + unit test + `mise run self` + root `README.md` + `tests/snapshots/*/README.md` (`?branch=main` on 2 URLs per README); no downstream migration needed (`repo:gen` refreshes on `copier update`). **Cost to leave:** badges can flicker with non-default branch status. |
| **`G5`: `srcset` multi-URL check, root `package.json`, and PyPI `<source>` note** | Check non-private root `package.json` in `published_readmes()`, split comma-separated `srcset` candidates in `publish_problems()`, and note PyPI's `<source>` stripping in `template/.config/readme.toml.jinja` | `Adopt (Change System)` *(Protected: `.mise/tasks/**`)* | Closes subtle bypasses in `core:readme` and documents PyPI `<picture>` behavior upfront. **Cost to change:** ~10 lines in `_readme.py.jinja` + 2 comment lines in `readme.toml.jinja` + unit tests + `mise run self` + `snapshots` refresh for `.config/readme.toml`. **Cost to leave:** relative URLs in multi-density `srcset` pass `core:readme` unchecked. |
| **`G6`: 3-row `<br/>` badge layout and static `.svg` suffix** | Collapse to 1 row when total badges `<= 3` (`Q1`) and drop `.svg` from `LICENSE_BADGE` and `includes/package_readme.jinja` (`Q4`), while keeping 3 semantic rows for larger badge sets | `Adopt (Change System)` *(Protected: `.config/mise/**`)* | Removes unnecessary vertical whitespace in `minimal` renders and aligns static Shields URLs with extensionless dynamic URLs. |
| **`G7`: Section ordering & `python`-only root `Example`** | Keep `Overview -> Example -> Why Use -> Comparisons -> Installation` order; expand `<!-- >>> template:demo -->` `## Example` in `template/README.md.jinja` to cover every runnable primary (`python`, `rust`, `web`) (`Q2`) | `Keep (Order) / Adopt (Q2)` | Keeps concrete runnable proof right under `Overview` for every primary language setup while preserving `template:strip` removal. |
| **`G8`: `rumdl` `0.3.5` vs `0.3.6` (`2026-11-24`)** | Bump `rumdl` to `0.3.6` in `blocks/core/tools.toml.jinja` and refresh `mise.lock` | `Adopt (Change System)` *(Protected: `.config/mise/**`)* | Repo is unreleased; avoids carrying an already-superseded pin until release. |

### Planned Stage C System Changes *(Approved)*

> [!NOTE]
> `template/.config/mise/tasks/repo/_readme.py.jinja` and `blocks/core/tools.toml.jinja` propagate to `.config/mise/**`, which falls under the maintainer-protected `.config/mise/**` path in `AGENTS.md`. Explicit approval was granted on `2026-11-25`.

- [x] **`[PROTECTED: .config/mise/**]`** Edit `template/.config/mise/tasks/repo/_readme.py.jinja`:
  - `LICENSE_BADGE`: drop `.svg` suffix (`Q4`).
  - `header()`: wrap `<picture>` in `<h1 align="center">...</h1>` when `logo_light` is set (`G1` / `Q3`).
  - `badges()`: collapse to 1 row when total badges `<= 3` (`G6` / `Q1`).
  - `_cff()` & `citation()`: parse `preferred-citation`, `version`, and `doi` from `CITATION.cff` and emit matching BibTeX entry types and fields (`G2`).
  - `_files()` & `links()`: route `Roadmap` to `{docs}/project/roadmap/` or `project.blob("ROADMAP.md")` when `ROADMAP.md` exists, else `{repo}/milestones` (`G3`).
  - `badge_rows()`: append `?branch=main` to the `CI` and `Agent-ready` workflow badge image URLs (`G4`).
  - `published_readmes()` & `publish_problems()`: include non-private root `package.json` and validate every comma-separated URL inside `srcset` (`G5`).
- [x] **`[PROTECTED: .config/mise/**]`** Edit `blocks/core/tools.toml.jinja`: bump `rumdl` from `"0.3.5"` to `"0.3.6"` (`G8`).
- [x] Edit `includes/package_readme.jinja`: drop `.svg` suffix on Apache-2.0 badge (`Q4`).
- [x] Edit `template/.config/readme.toml.jinja` (lines 30–33): note that PyPI strips `<source>` inside `<picture>` and always falls back to `logo_light` (`G5`).
- [x] Edit `template/README.md.jinja`: add `<!-- >>> template:demo -->` `## Example` branches for `rust` and `web` primaries alongside `python` (`Q2`).
- [x] Edit `tests/unit/test_readme_standard.py`: add unit coverage for `logo_light` `<h1>` output, `<= 3` badge row collapse, extensionless `LICENSE_BADGE`, `preferred-citation` + `version`/`doi` BibTeX, `ROADMAP.md` link routing, `?branch=main` workflow badges, multi-entry `srcset`, and non-private root `package.json` (plus `src/template_tools/selfhost.py` & `tests/unit/test_selfhost.py` so comment-marker prose inside `_readme.py` is not misparsed as a region).
- [x] Propagate via `mise run self`, `mise install rumdl && mise lock`, `mise run gen`, `mise run format`, and `mise run snapshots`.
- [x] Verify Stage C & integration coverage *(see Stage C–D Handoff Log below for exact passing targets and unrelated concurrent-baseline failures)*.

### Open Questions for Maintainer Review

1. **`Q1` (`G6` — `minimal` badge rows):** Collapse to 1 row when total badges `<= 3` -> **Approved** (`a`).
2. **`Q2` (`G7` — runnable primary `## Example`):** Add `<!-- >>> template:demo -->` `## Example` blocks for every runnable primary (`python`, `rust`, `web`) -> **Approved** (`a`, extended to `web` as well).
3. **`Q3` (`G1` — `logo_light` heading markup):** Wrap `<picture>` alone inside `<h1 align="center">` -> **Approved** (`a`).
4. **`Q4` (`G6` — `LICENSE_BADGE` `.svg` suffix):** Drop `.svg` for consistency across `LICENSE_BADGE` and `includes/package_readme.jinja` -> **Approved** (`a`).

### Sign-Off Record

- **Decision Status:** `Approved`
- **Approved By:** `markurtz`
- **Date:** `2026-11-25`
- **Notes:** `Approved G1–G6, G8, Q1–Q4 (keeping G7 order while adopting Q2 for every runnable primary). Repo is unreleased, so no migration/backwards-compat pathways needed. Explicit approval granted for protected path .config/mise/**. PRD T04 row to be updated to account for all block packages and registry divergences.`

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:** `2026-11-25` — Modified `template/.config/mise/tasks/repo/_readme.py.jinja`, `template/README.md.jinja`, `template/.config/readme.toml.jinja`, `includes/package_readme.jinja`, `blocks/core/tools.toml.jinja`, `src/template_tools/selfhost.py` (fixed `REGION` regex so docstring/regex literals naming `<!-- >>> template:... -->` in `_readme.py` are not treated as generated regions), `tests/unit/test_readme_standard.py`, and `tests/unit/test_selfhost.py`. Propagated to `.config/mise/tasks/repo/_readme.py`, `.config/mise/conf.d/core.toml`, `.config/mise/mise.lock` (`rumdl@0.3.6`), `README.md`, and `tests/snapshots/{general,minimal,polyglot,python}/` via `mise run self`, `mise install rumdl && mise lock`, `mise run gen`, `mise run format`, and `mise run snapshots`.
- **Checks Run:**
  - `mise run python:lint` (`pyproject` + `ruff`): `All checks passed!` (exit `0`).
  - `mise run python:test-unit`: `228 passed` (exit `0`).
  - `mise run core:readme` & `mise run gen --check`: both exited `0`.
  - `uv run pytest tests/integration/test_render_structure.py -k "TestReadme or test_funding_and_citation"`: `183 passed` (exit `0`); `uv run pytest tests/integration/test_github_files.py -k "citation"`: `1 passed` (exit `0`).
  - **Pre-existing / unrelated baseline issues observed (not modified by T04):**
    - `mise run python:types` (`ty`): fails only on pre-existing `src/template_tools/matrix.py:280` (`tuple[list[str], str | None]` vs `tuple[list[str], str]`).
    - `mise run python:test-docs`: fails at repo root because root `pyproject.toml` has no Sybil/conftest setup (`ERROR: not found: .../README.md`); Sybil README testing runs inside rendered `python` repos.
    - `mise run self --check` passed immediately after T04 propagation, then drifted on concurrent external edits made outside T04 (`.agents/hooks/format-edited.py`, `.config/mise/config.toml`, `.config/mise/tasks/agents/gen`, `.config/mise/tasks/repo/_metadata.py`, `.github/CONTRIBUTING.md`, `docs/.scripts/macros.py`, `docs/DEVELOPING.md`, `docs/getting-started/installation.md`, `docs/project/security-baseline.md`).
    - Full `mise run python:test-int`: `10939 passed, 308 failed, 2632 skipped, 72 errors` — failures/errors trace to those concurrent baseline refactors (`TestWorkflowWiring`, `TestCoreBlock`, `TestCopilotStub`, `TestSnapshots`, `TestSelfHost`, `TestCopierUpdate`); `TestReadme` had zero failures across all renders.

### Stage D — Concept Doc Delivery

- **Doc Path:** [`docs/concepts/files/readme.md`](../../docs/concepts/files/readme.md) *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile; 137 lines; 23 external links verified against Stage A table with 0 duplicates)*
- **Shared File Updates:** [`zensical.toml`](../../zensical.toml) (`Concepts` nav), [`docs/concepts/index.md`](../../docs/concepts/index.md), [`.config/vale/styles/config/vocabularies/Project/accept.txt`](../../.config/vale/styles/config/vocabularies/Project/accept.txt), and [`plans/docs-deep-dives-prd.md`](../docs-deep-dives-prd.md) (`T04` marked `Done`; Progress `1 / 44`)
- **Verification Results:**
  - [x] Zero `<!-- TEMPLATE:` markers (`! git grep -n -I -F --untracked "<!-- TEMPLATE:" -- ':(glob)docs/**/*.md'` exited `0`) and portable Markdown (no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`)
  - [x] `rumdl check --config .config/rumdl.toml docs/concepts/files/readme.md docs/concepts/index.md plans/research/04-readme.md plans/docs-deep-dives-prd.md README.md`: `No issues found in 5 files` *(full `mise run format` reports 11 pre-existing `rumdl` issues in other `plans/research/*.md` files)*
  - [x] `mise run docs:links`: `6817 Total, 812 Unique, 6287 OK, 0 Errors` (strict `zensical build --clean --strict` + offline `lychee`)
  - [x] `mise run docs:prose`: `0` Vale errors in `docs/concepts/files/readme.md` and `docs/concepts/index.md` *(12 pre-existing Vale errors remain in `docs/DEVELOPING.md`)*
  - [x] `mise run core:readme` & `mise run gen --check`: both exited `0`
  - [x] `mise exec -- reuse lint --lines`: no errors on T04 files *(exits `1` on pre-existing `CC-BY-SA-4.0` prose lines in `plans/research/23-*` and `25-*`)*

### Post-Completion Verification Audit & Issues Log *(Review Gate)*

#### 1. Gap & Decision Verification (`G#` / `Q#` vs. Live Repo)

| ID | Approved Decision | Live Disk Verification (`2026-11-27`) | Status | Notes / Cross-Task Ref |
| :--- | :--- | :--- | :--- | :--- |
| **`G1` / `Q3`** | Wrap `<picture>` inside `<h1 align="center">` when `logo_light` is set | `header()` in `.config/mise/tasks/repo/_readme.py:490-513` (identical to `.jinja`) emits `<h1 align="center">\n  <picture>...`; covered by `test_header_logo_uses_h1` | `Verified` | Preserves `MD041` (`template/.config/rumdl.toml.jinja`) |
| **`G2`** | Parse `preferred-citation`, `version`, and `doi` in `_cff()` / `citation()` | `CFF_BIBTEX_TYPES` (`_readme.py:66-89`), `citation()` (`:941-1007`), `_cff_pref_line()`, `_cff()`, `_normalize_preferred()` (`:1162-1249`); tested in `test_citation_from_cff` & `test_citation_preferred_citation` | `Verified` | Supports inline JSON (`tojson`) & multi-line YAML |
| **`G3`** | Route `Roadmap` link to `ROADMAP.md` (site page or blob) when present | `_files()` detects `"ROADMAP.md"` (`_readme.py:246`); `links()` routes to `{docs}/project/roadmap/` when `zensical.toml` exists else `project.blob("ROADMAP.md")`, falling back to `/milestones` (`:644-654`); tested in `test_roadmap_link_routing` | `Verified` | Root `README.md:47` keeps `/milestones` (no root `ROADMAP.md`) |
| **`G4`** | Append `?branch=main` to `CI` and `Agent-ready` workflow badges | `badge_rows()` appends `?branch=main` at `_readme.py:561,580`; live in `README.md:24,30` & all `tests/snapshots/*/README.md` | `Verified` | Tested in `TestSnapshots` & `test_readme_standard.py` |
| **`G5`** | Check non-private root `package.json`, validate all `srcset` URLs, note PyPI `<source>` stripping | `published_readmes()` (`_readme.py:1012-1030`), `_html_targets()` (`:1282-1292`), `publish_problems()` (`:1088-1097`), comment at `template/.config/readme.toml.jinja:32` & `tests/snapshots/*/readme.toml` | `Verified` | Root `.config/readme.toml` omits comment (`selfhost`-preserved custom file) |
| **`G6` / `Q1`** | Collapse `badges()` to 1 row when total badges `<= 3` | `badges()` (`_readme.py:522-524`) flattens `<= 3` badges to 1 row; `tests/snapshots/minimal/README.md:14-26` renders 1 row (`3` badges); tested in `test_minimal` | `Verified` | `<= 9` warning threshold preserved |
| **`G6` / `Q4`** | Drop `.svg` from `LICENSE_BADGE` and `includes/package_readme.jinja` | `LICENSE_BADGE` (`_readme.py:63-65`) and `includes/package_readme.jinja:26` omit `.svg`; live in `README.md:34` & `tests/snapshots/polyglot/{packages/python,crates/wasm}/README.md` | `Verified` | Consistent with dynamic Shields URLs |
| **`G7` / `Q2`** | Keep section order; expand `template:demo` `## Example` for `python`, `rust`, `web` | `template/README.md.jinja:11,30-84` computes `effective_primary` and gates `python`, `rust` (`include_str!` doctest + optional `cli`), and `web` under `<!-- >>> template:demo -->`; removed by `template/strip` | `Verified` | Matches approved `Q2` scope across all runnable primaries |
| **`G8`** | Bump `rumdl` to `0.3.6` *(superseded in Turn 2 by `D4.1: C` revert to `0.3.5` matching 7-day cooldown)* | `blocks/core/tools.toml.jinja:8` & `.config/mise/conf.d/core.toml:7` pin `rumdl = "0.3.5"`; `.config/mise/mise.lock` locks `v0.3.5` across `linux-arm64`, `linux-x64`, `macos-arm64`, `windows-x64` | `Verified (Superseded by D4.1: C)` | Aligns with 7-day dependency cooldown (`T14`) |

#### 2. Concept Doc Alignment Check (`docs/concepts/files/readme.md`)

Audited against live repository files on `2026-11-28`:

- **Portable Markdown & build gates:** Zero `<!-- TEMPLATE:` markers, zero legacy `!!!` / `???` / `===` / `# (N)!` syntax, single valid core `flowchart LR` Mermaid diagram (no `<br/>`, parentheses, `&`, or pipe labels), all `24` external links match Stage A's verified table with `0` duplicates, `0` Vale errors (`mise run docs:prose` across `62` files), and `0` `lychee` errors (`mise run docs:links`: `9294 OK, 0 Errors`).
- **Conceptual & path alignment:** Rewritten for newcomer readability around universal README architecture patterns and rationale, accurately listing the `5` published `includes/package_readme.jinja` consumers (`packages/python/`, non-root `rust`, `crates/cli`, `crates/python-ext`, `crates/wasm`) separately from private workspace/app folders (`packages/client`, `apps/*`, `notebooks`), documenting `T03`'s `_validate_markers()` check, and matching `T01`/`T02` primary-at-root layout.

#### 3. Cross-Task Changes, Regressions & Issues Surfaced

- **`T03` overlap (`_validate_markers` & transient `ruff` drift):** `T03` added `REGION_MARKER` and `_validate_markers()` in `template/.config/mise/tasks/repo/_readme.py.jinja` and two regression tests in `tests/unit/test_readme_standard.py`; temporary formatting drift was reconciled (`self --check` green).
- **`T01` / `T07` / `T09` pipeline & layout evolution:** Moved tasks from `.mise/tasks/` to `.config/mise/tasks/`, migrated `pipx:*` pins to `pypi:*`, added `mise lock --check`, `jactionlint`, and `gh-actions-lock` to `core:lint`, expanded `size` (`general`, `python`, `rust`, `web`, `polyglot`), and aligned `Project.size` docstring (`F1`), generator `5`-size copy (`F2`), and `T01` primary-at-root polyglot wording in `README.md`.
- **Unrelated baseline warnings remaining (outside T04):** `docs:build` logs `Macro rendering failed in reference/python/extensions/fmt.md: No filter named 'job_ids'` (non-fatal under `--strict` today); `gen` logs `gh-aw` safe-update / `agent-issue.md` concurrency warnings; `mise run python:test-docs` targets rendered `python` repos rather than generator root. Protected paths: zero blocked items remain.

#### 4. Proposed Follow-Up Fixes & Turn 2 Status

**System / Template Fixes *(Stage C — Applied & Propagated)***

1. **`F1` (`D4.2: A` — *Applied*):** Maintainer applied `t04-protected-fixes.patch` updating `template/.config/mise/tasks/repo/_readme.py.jinja:141` `Project.size` docstring to `minimal, general, python, rust, web or polyglot.`, propagated to `.config/mise/tasks/repo/_readme.py` via `mise run self` and `mise run snapshots`.
2. **`D4.1: C` (`rumdl` `0.3.5` — *Applied*):** Reverted `blocks/core/tools.toml.jinja:8` and `.config/mise/conf.d/core.toml:7` to `rumdl = "0.3.5"`, locked `v0.3.5` across all `4` platforms via `mise install rumdl && mise lock`, and refreshed `tests/snapshots/` (`mise run snapshots`).
3. **`F2` (`D4.4: B` — *Applied*):** Updated `"three sizes"` / `"general, Python and polyglot"` across `README.md`, `pyproject.toml`, `CITATION.cff`, `zensical.toml`, `docs/index.md`, and `AGENTS.md`, propagated to `codemeta.json`, `.github/security-insights.yml`, `publiccode.yml`, `llms.txt`, and `llms-full.txt`, expanded `## Template Sizes` to all `5` sizes, and aligned `README.md:112` with `T01` primary-at-root polyglot workspaces.

**Concept Doc & PRD Updates *(Stage D — Applied)***

4. **`F3` + `F4` + General Rewrite (`D4.3: A` — *Applied*):** Rewrote [`docs/concepts/files/readme.md`](../../docs/concepts/files/readme.md) around general README architecture and rationale for newcomers, corrected `includes/package_readme.jinja` to the `5` published package consumers, and documented `T03`'s `_validate_markers()`.
5. **`F5` (`D4.3: A` — *Applied*):** Updated `plans/docs-deep-dives-prd.md:164` T04 `Key Sources & Blocks` to distinguish `includes/package_readme.jinja` consumers from workspace/app READMEs.

#### 5. Verification Sign-Off Record

- **Verification Status:** `Verified & Closed`
- **Reviewer:** `Mark Kurtz (maintainer)`
- **Date:** `2026-11-28`
- **Notes:** `Locked DECISIONS: T04 (D1.1–D3.4 = A, D4.1 = C, D4.2 = A, D4.3 = A, D4.4 = B, SETTLED_OVERRIDES: none) plus general concept-doc rewrite and T01/T02 parity. Maintainer applied t04-protected-fixes.patch; mise install rumdl, mise lock, mise run self, mise run gen, mise run format, mise run snapshots, mise run check, mise run self --check, docs:links, docs:prose, and targeted integration suites verified green.`

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
