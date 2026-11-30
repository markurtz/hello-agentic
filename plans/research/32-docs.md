<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T32` — The `docs` Block: Zensical, Diátaxis & Modules

- **Task ID:** `T32` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/blocks/docs.md`
- **Priority / Scope:** `P3` · `R+O`
- **Current Stage:** `Done`
- **Interactive Decision Package:** `.renders/decision-32-docs.html` *(gitignored; pre-loaded with `DECISIONS: T32` baseline + `C1`–`C5` confirmation cards)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** Signed off (`2026-11-29`: `C1:A`–`C5:A`, `D1.1:B`, `D2.1:A`, `D2.2:A`, `D2.3:B`, `D3.1:A`, `D3.2:A`, `D3.3:B`, `D4.1:W(...)`, `D4.2:B`, `D4.3:A`)

> [!NOTE]
> **Live-Disk Re-Verification (`2026-11-29`):** Across `2026-11-27` and `2026-11-29`, completed tasks `T01`–`T30` and the recent CI/CD simplification landed directly on disk (`T31` in progress):
> (1) `T01`/`T07` moved `mise.toml` -> `.config/mise/config.toml` and `.mise/tasks/` -> `.config/mise/tasks/`, removed `swap = {}` from `blocks/docs/block.toml`, and switched `blocks/docs/tools.toml.jinja:13` to `"pypi:zensical" = "0.1.3"`;
> (2) `T01`/`T05`/`T08` moved community files into `.github/*.md` and `docs/DEVELOPING.md` (`macros.py.jinja:51-63`, `zensical.toml.jinja:29-32`, `blocks/docs/mise.toml.jinja:27`);
> (3) `T11` already implemented `G3` (`pages_noindex()` in `template/.config/mise/tasks/{% if 'docs' in enabled_blocks %}docs{% endif %}/_pages.sh.jinja:20-40`, invoked by `preview.jinja:45`), leaving a regression test assertion in `TestDocsPreviews` (`D2.3`);
> (4) `T02`/`T14` updated `docs/.scripts/generator_macros.py:114` to `Renovate ecosystems` (`G9`) while `copier.yml:354-361` offers `dependency_updater` (`renovate` | `dependabot` | `none`);
> (5) **`T27` already implemented `D3.1` / `G5`:** `blocks/docs/mise.toml.jinja:60-70` dropped `--no-exit` from `docs:prose` and scans `docs/`, `README.md`, `.github/*.md`, `GOVERNANCE.md`, and `MAINTAINERS.md`, and `vale.ini.jinja:6` + `blocks/docs/ci/functional.yml.jinja:21` are already updated (only `template/.agents/skills/update-docs/SKILL.md.jinja:65` still says `(warnings only)`);
> (6) **`T10` & CI/CD Refactor:** `template/.github/workflows/ci.yml.jinja` now runs 4 stages (`quality`, `functional`, `build`, `e2e`) followed by a **post-E2E `docs-build`** job (`blocks/docs/ci/docs.yml.jinja`, replacing `build.yml.jinja`) that downloads Stage 1–4 `report-*` and `coverage-*` JSONs into `.reports/` and renders `docs/project/reports/index.md`. However, `blocks/docs/ci/functional.yml.jinja` (`docs-test-int`) still builds `site/` a first time in Stage 2, `includes/ci.jinja:325` still keys `.cache` by `github.run_id`, and `.cache/lychee-site.cache` now holds the weekly external link cache (`docs/concepts/{workflows/ci-pipeline-and-pr-checks,workflows/post-merge-and-preview-workflows,tooling/quality-formatting-and-linting-stack}.md` and `docs/concepts/index.md` already document this `T01`–`T30` state).

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

Modern repository documentation systems balance five requirements: **predictable information architecture** (so readers immediately know where tutorials, recipes, concepts, and lookups live), **zero-drift API and configuration generation** (so docs match the code and environment variables on every commit), **privacy and supply-chain safety** (no unconsented third-party network calls or mutable CDN scripts), **durable versioning and SEO hygiene** (canonical URLs across releases, no indexed PR previews, bounded branch history), and **automated build, link, and prose gates** in CI.

- **Structure information around reader intent with Diátaxis ([`diataxis.fr`](https://diataxis.fr/)):** Diátaxis separates documentation into four orthogonal quadrants along two axes (practical vs. theoretical, acquisition vs. application): **Tutorials** (learning by doing), **How-to Guides** (goal-oriented task recipes), **Reference** (accurate, dry machinery lookup), and **Explanation** (conceptual understanding and design rationale). Mature software repositories extend this core with a landing **Home** page, runnable **Examples**, and a **Project** section for governance, releases, and policies — producing this repository's 7-tab architecture (`Home`, `Getting started`, `Guides`, `Concepts`, `Examples`, `Reference`, `Project`).
- **Move off Material for MkDocs and MkDocs 1.x onto an actively maintained successor:** Material for MkDocs entered maintenance mode in late 2025 (with v9.7.0 releasing previously sponsorware Insiders features to all users and Read-Only Discussions, and upstream EOL extended to **2027-05-05**). Simultaneously, **MkDocs 2.0** broke backwards compatibility with classic MkDocs 1.x plugin hooks, rendering Material for MkDocs incompatible with MkDocs 2.0. The Material for MkDocs team (`squidfunk`) launched **Zensical** (`v0.1.0` on `2026-11-05`, `v0.1.3` on `2026-11-20`, MIT-licensed, Rust + ZRX differential runtime) as its long-term replacement, reading both `zensical.toml` and `mkdocs.yml` while reimplementing core plugins natively or via typed compatibility layers ([Zensical Docs](https://zensical.org/docs/setup/basics/)).
- **Generate reference pages from canonical sources instead of hand-maintaining copies:** Rather than duplicating `.env.example`, CLI options, OpenAPI schemas, package READMEs, or runnable examples by hand, modern repos derive reference pages at build time into gitignored paths (`docs:gen`) and pull API documentation directly from docstrings via static AST analysis ([`mkdocstrings` `1.0.8`](https://mkdocstrings.github.io/), [`mkdocstrings-python` `2.0.11`](https://mkdocstrings.github.io/python/), [`griffelib` `2.4.1`](https://mkdocstrings.github.io/griffe/)). Zensical natively includes `api-autonav` support (`zensical/config.py:2686-2770`), eliminating fragile `mkdocs-gen-files` + `mkdocs-literate-nav` glue scripts while keeping `include_root()` macros for root policy files.
- **Enforce privacy-by-default and consent-gated analytics:** European court and DPA rulings (`LG München I`, Case `3 O 17493/20`, `2022-01-20`; Austrian DSB, `2022-01-13`; French CNIL, `2022-02-10`) established that loading Google Fonts or Google Analytics transmits visitor IP addresses and identifiers to third parties, requiring either **local asset self-hosting** (via the `privacy` plugin) or **prior explicit opt-in consent** (`[project.extra.consent]` before firing `gtag.js`). Bundling external scripts (`mermaid`, `glightbox`, `twemoji`, fonts) at build time also neutralizes third-party CDN hijack risks exemplified by the June 2024 `polyfill.io` compromise ([Sansec](https://sansec.io/research/polyfill-supply-chain-attack)).
- **Combine multi-version publishing with SEO and preview hygiene:** Documentation deployed across `/latest/`, `/X.Y/`, and `/dev/` via [`mike`](https://github.com/jimporter/mike) should set `canonical_version = "latest"` (as `pydantic/pydantic` does) so search engines consolidate ranking signals onto `/latest/` rather than indexing duplicate `/dev/` or historical release trees. Ephemeral `/pr-<n>/` preview directories should emit `<meta name="robots" content="noindex, nofollow">` so search crawlers do not index unmerged PR drafts (GitHub Pages project sites under `/<repo>/` cannot rely on `/<repo>/robots.txt` per [RFC 9309](https://www.rfc-editor.org/rfc/rfc9309), which reads `/robots.txt` only at the origin root).
- **Gate every PR with strict builds, offline link/anchor checks, and vocabulary-backed prose checks:** Strict SSG builds (`--strict`) catch broken internal markdown links and missing navigation targets; offline HTML link checkers ([`lychee` `0.24.2`](https://github.com/lycheeverse/lychee/releases/tag/lychee-v0.24.2) with `--offline --include-fragments`) catch broken relative asset paths and anchor fragments without network flakiness; scheduled weekly runs check external URLs with caching; and deterministic prose checks ([`Vale` `3.28.1`](https://docs.vale.sh/topics/.vale.ini)) catch spelling and repeated-word mistakes when backed by a curated project vocabulary.

### Authoritative Specifications, Standards & Frameworks

- **[Diátaxis Documentation Framework](https://diataxis.fr/):** Canonical four-mode taxonomy (Tutorials, How-to guides, Reference, Explanation) separating practical vs. theoretical and acquisition vs. application needs.
- **[Zensical Documentation (`zensical.org/docs/`)](https://zensical.org/docs/setup/basics/):** Official configuration and plugin docs covering `zensical.toml`, `modern` vs. `classic` theme variants, native `privacy`, `social`, `blog`, `redirects`, `analytics`, `consent`, `mike` versioning compatibility, `api-autonav`, `macros`, `gh-admonitions`, and `git-revision-date-localized`.
- **[Material for MkDocs Announcements & Maintenance Timeline](https://squidfunk.github.io/mkdocs-material/blog/):** Official record of Material for MkDocs entering maintenance mode (EOL `2027-05-05`), releasing Insiders features in `v9.7.0`, incompatibility with MkDocs 2.0, and migrating to Zensical.
- **[`mkdocstrings`](https://mkdocstrings.github.io/), [`mkdocstrings-python`](https://mkdocstrings.github.io/python/) & [Griffe (`griffelib`)](https://mkdocstrings.github.io/griffe/):** Static Python docstring extraction, Sphinx/Google/NumPy field parsing, `signature_crossrefs`, and Griffe 2.0's split into `griffelib` (library) and `griffecli` (CLI).
- **[`mike` (`jimporter/mike` & `squidfunk/mike`)](https://github.com/jimporter/mike):** Git-branch multi-version deployment specification (`versions.json`, `alias_type = "symlink"`, `canonical_version`), with `squidfunk/mike` providing transitional Zensical support until native Zensical versioning ships.
- **[RFC 9309 — Robots Exclusion Protocol](https://www.rfc-editor.org/rfc/rfc9309):** Specifies that `robots.txt` is fetched only from the origin root (`/robots.txt`), meaning project-scoped GitHub Pages deployments (`https://<owner>.github.io/<repo>/`) must use per-page `<meta name="robots" content="noindex, nofollow">` tags to de-index preview paths like `/pr-<n>/`.
- **EU GDPR / ePrivacy Enforcement Decisions:**
  - *Landgericht München I*, Case `3 O 17493/20` (`2022-01-20`): Remote Google Fonts violated GDPR by transmitting visitor IP addresses without consent when local hosting was available.
  - Austrian *Datenschutzbehörde* (DSB, `2022-01-13`) & French CNIL (`2022-02-10`): Standard Google Analytics configurations require explicit prior consent and lawful cross-border transfer mechanisms (later reshaped by the July 2023 EU-US Data Privacy Framework).
- **[Vale Configuration (`vale.sh/docs/vale-ini`)](https://docs.vale.sh/topics/.vale.ini) & [`lychee` Releases](https://github.com/lycheeverse/lychee/releases/tag/lychee-v0.24.2):** Offline prose linting via `.config/vale.ini` + `Vocab = Project` and HTML fragment/link verification via `lychee`.
- *Boundary note:* AI-readable documentation standards (`llms.txt` `v2`, `llms-full.txt`, per-page `.md` exports, MCP doc servers) are owned by **deferred task `T33`** and are audited here only insofar as the `docs` block's `zensical.toml` and `docs:deploy` configure them today.

### Current State of Repository Tooling (Versions, Release Dates & Deprecations)

| Tool / Package | Repo Pin | Latest Verified (`2026-11-24`) | Status / Deprecations / Notes |
| :--- | :--- | :--- | :--- |
| **Zensical** | `0.1.3` (`uv.lock`, `pyproject.toml:100`, `blocks/docs/tools.toml.jinja:13`) | `0.1.3` (`2026-11-20`) | Active (MIT, Rust + ZRX, bundles `zensical-ui 0.0.43`). Added `git-revision-date-localized`, `--external-origin`, and `llms.txt` entity fixes in `0.1.3`. |
| **`mkdocstrings`** | `1.0.8` (`uv.lock`, transitive) | `1.0.8` (`2026-10-19`) | Active; `1.0.2+` added Zensical compatibility; `1.0.8` tightened Zensical cross-references and dropped Python 3.10. |
| **`mkdocstrings-python`** | `2.0.11` (`uv.lock`, `template/pyproject.toml.jinja:123`) | `2.0.11` (`2026-11-12`) | Active; `2.0.0+` migrated dependency from `griffe` meta-package to `griffelib`. |
| **`griffelib`** | `2.4.1` (`uv.lock`, transitive) | `2.4.1` (`2026-10-22`) | Active; Griffe 2.0 split `griffe` into `griffelib` + `griffecli`. Extension `from griffe import Extension, Object` still works via compatibility shim (`griffe/` dir exists), though `griffelib` is the canonical library package. |
| **`api-autonav`** | Built-in Zensical native plugin (`zensical/config.py:133, 2686-2770`) | Built-in to Zensical `0.1.3` | **Important clarification:** Repo does **not** use PyPI `mkdocs-api-autonav` (which is `0.4.0` and in maintenance mode); Zensical implements `api-autonav` natively. |
| **`mike` (`squidfunk/mike`)** | `git+https://github.com/squidfunk/mike@2d4ad799442f4592db8ad53b179bfb33db8c69ac` (`blocks/docs/mise.toml.jinja:75`) | Fork of `jimporter/mike` `2.2.0` (`2026-04-13`) | Transitional Zensical fork until Zensical native versioning ships. Pinned by commit SHA in `mise.toml`, not tracked by Renovate. |
| **Vale** | `3.28.1` (`blocks/docs/tools.toml.jinja:8`, `.config/mise/conf.d/docs.toml:7`) | `3.28.1` (`2026-11-19`) | Active single Go binary; `.config/vale.ini` auto-discovered or passed via `--config`. |
| **lychee** | `0.24.2` (`blocks/core/tools.toml.jinja:21`) | `0.24.2` (`2026-05-01`) | Active Rust link checker; supports `--offline --include-fragments` and `sitemap.xml` inputs. |
| **`mkdocs`** | `1.6.1` (`uv.lock`, transitive via `mkdocstrings`) | `1.6.1` (`2024-08-30` for 1.x; `2.0` pre-release) | Not invoked directly by `docs` block (`zensical build` is used). `mkdocs >= 2.0` breaks classic plugins; Zensical shields repos from MkDocs 2.0 churn. |
| **`mkdocs-material`** | *Not used* | `9.8.2` (`2026-11-19`) | Maintenance mode; EOL **`2027-05-05`**. `9.8.2` patched `GHSA-wxw8-4jgj-q85j` (privacy plugin path traversal). |
| **`CairoSVG` / `Pillow`** | *Not used / not in `uv.lock`* | N/A | Zensical `0.1.3` generates 1200×630 PNG social cards natively without `CairoSVG` or `Pillow`. |

### Common Production Setups & Trade-Off Patterns (Including Alternatives Not Chosen)

| Approach / Alternative | Strongest Case For It | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **Zensical (`0.1.3`) + `docs:gen` + `api-autonav` (Chosen)** | Rust + ZRX speed, native `privacy` / `social` / `blog` / `redirects` / `gh-admonitions` / `api-autonav` without 8 third-party plugins, active successor to Material for MkDocs, reads both `zensical.toml` and `mkdocs.yml`. | Early `0.1.x` beta; multi-versioning still requires transitional `squidfunk/mike` git-URL fork; `gen-files` is unsupported (requires pre-build `docs:gen`). | Python and polyglot OSS repos wanting Material-caliber UX and `mkdocstrings` without MkDocs 1.x/2.0 fragility or heavy Node buildchains. |
| **Material for MkDocs (`9.8.2`) + MkDocs `1.6.1` (or ProperDocs)** | Decade of battle-tested community plugins (`gen-files`, `literate-nav`, `awesome-nav`, `mike`), massive StackOverflow/blog coverage, immediate zero-change compatibility for legacy repos. | In maintenance mode with upstream **EOL on 2027-05-05**; incompatible with MkDocs 2.0; requires installing many separate Python plugins + `CairoSVG`/`Pillow` for social cards. | Existing legacy sites delaying migration until 2027. |
| **Sphinx (`9.2.0`) + MyST-Parser (`5.2.0`) + Furo** | Unmatched cross-project linking (`Intersphinx` across Python/NumPy/Django/pytest), first-class PDF/LaTeX/ePub exports, deeply entrenched in scientific Python and C/C++ bindings. | Slower builds, complex `conf.py` + extension ecosystem, steeper contributor learning curve even with MyST Markdown, no single-binary non-Python distribution. | Scientific libraries, multi-format manuals (PDF + HTML), or C++/Python projects heavily invested in `autodoc`/`breathe`/`Intersphinx`. |
| **Astro Starlight (`0.43.1`)** | Zero/minimal client JS by default (uses browser-native Popover API), interactive React/Svelte/Solid component islands via MDX, built-in i18n routing, fast Vite/Astro builds. | Requires Node.js toolchain even in pure-Python repos; no native `mkdocstrings`/Griffe Python AST integration without custom build scripts. | Web-first, TS/JS, or Rust+Web documentation sites needing rich interactive UI islands (`withastro/docs`). |
| **Docusaurus (`3.10.2`)** | Built-in snapshot versioning (`versioned_docs/`), React/MDX interactivity, first-class Algolia DocSearch and i18n, mature Meta-backed ecosystem. | Heavy React runtime/bundle size, snapshot duplication bloats repo size across versions, requires Node.js toolchain. | Large multi-team product docs needing interactive React playgrounds and long-lived versioned doc trees. |
| **VitePress (`1.6.4` / `2.0.0-alpha.21`)** | Instant Vite HMR, clean typography, Vue SFCs inside Markdown, tiny output bundles (used by `jdx/mise`). | Requires Node.js; no built-in versioning, social-card generation, or Python API extraction. | Developer CLI/tool docs (`jdx/mise`) where speed and minimalist Markdown + Vue customization beat batteries-included Python API docs. |
| **Fumadocs (`v16`/`v17`)** | Deep Next.js App Router integration, OpenAPI interactive playgrounds, strong LLM/MCP doc pipelines (`llms.txt`, `remark`). | Tightly coupled to Next.js/React ecosystem and rapid major-version cadence (`v16`–`v17`). | Next.js SaaS/API products embedding docs inside their web application. |
| **Read the Docs (RTD Addons) vs. Self-Hosted `mike` on `gh-pages`** | RTD Addons offload PR previews (with visual diffs), version flyout menus, search, and retention entirely to RTD without growing a `gh-pages` branch or pinning a `squidfunk/mike` fork. | Adds an external SaaS dependency/account setup outside GitHub, harder to unify with single-repo `gh-pages` + `web:preview` app previews (`/pr-<n>/app/`). | Python libraries willing to host on `readthedocs.io` (`copier-org/copier`, `pytest-dev/pytest`). |
| **Cookieless Privacy-First Analytics (Plausible/Umami via `provider = "custom"`) vs. GA4 + Consent** | Zero cookies, no personal-data transfer to Google, typically requires no cookie consent banner under GDPR/ePrivacy when self-hosted or EU-hosted. | Requires maintaining a custom HTML partial (`overrides/partials/integrations/analytics/custom.html`) and paid/self-hosted collector; less familiar to maintainers than GA4. | Privacy-conscious OSS projects that want aggregate page views without consent popups. |

### Open-Source Repository Benchmarks (Read Directly from Live Repo Files on `2026-11-24`)

Nine actively maintained, widely respected repositories were inspected directly from their live repository configurations:

| Repository | Engine & Config File | IA / Versioning / API Strategy | Notable Plugins, Features & Lessons for `markurtz/template` |
| :--- | :--- | :--- | :--- |
| **[`astral-sh/uv`](https://github.com/astral-sh/uv)** | Material for MkDocs (`mkdocs.yml`) | Guides/Concepts/Reference split; no `mike` versioning; custom theme `docs/.overrides` | Enables `navigation.top`, `navigation.instant.prefetch`, `navigation.instant.progress`, `toc.follow`, `git-revision-date-localized` (`timezone: UTC`), and `redirects.redirect_maps`. |
| **[`pydantic/pydantic`](https://github.com/pydantic/pydantic)** | Material for MkDocs (`mkdocs.yml`) | Concepts, API, Internals, Errors, Examples, Integrations; `mike` multi-versioning | Uses **`mike` with `alias_type: symlink` and `canonical_version: latest`**, `llmstxt` ordered after `mike`, `exclude` for `theme/announce.html`, and `mkdocstrings` Python handler. |
| **[`fastapi/fastapi`](https://github.com/fastapi/fastapi)** | Material for MkDocs (`docs/en/mkdocs.yml`) | Multi-language (`docs/<lang>/`); API reference via `mkdocstrings` | Configures `mkdocstrings` Python with `griffe_typingdoc`, `preload_modules`, `signature_crossrefs: true`, `show_symbol_type_heading: true`, `show_symbol_type_toc: true`, `merge_init_into_class: true`. |
| **[`copier-org/copier`](https://github.com/copier-org/copier)** | Material for MkDocs (`mkdocs.yml`) on Read the Docs | Overview, Creating/Configuring/Generating/Updating, Settings, `reference/api.md` | Uses `autorefs`, `markdown-exec`, and `mkdocstrings` with **`inventories: ["https://docs.python.org/3/objects.inv"]`** so Python stdlib types (`Path`, `dict`) link cleanly. |
| **[`mkdocstrings/mkdocstrings`](https://github.com/mkdocstrings/mkdocstrings)** | Supports `zensical.toml` & `mkdocs.yml` | Reference + Handler docs | Canonical TOML layout (`[project.plugins.mkdocstrings.handlers.python.options]`) and stdlib `objects.inv` inventory wiring. |
| **[`django/django`](https://github.com/django/django)** | Sphinx + reStructuredText (`docs/conf.py`) | **`docs/{intro,topics,howto,ref}/`** | Gold-standard Diátaxis four-folder repository layout (`intro` = tutorials, `howto` = guides, `topics` = explanation, `ref` = reference). |
| **[`pytest-dev/pytest`](https://github.com/pytest-dev/pytest)** | Sphinx + Furo (`.readthedocs.yaml`, `doc/en/conf.py`) | Read the Docs hosted | Enforces **`fail_on_warning: true`** in `.readthedocs.yaml` alongside editable package install so Sphinx imports `_pytest` cleanly. |
| **[`jdx/mise`](https://github.com/jdx/mise)** | VitePress (`docs/.vitepress/`) | `sidebar.ts` + `docs/configuration/` | Minimal JS-powered Markdown docs managed through **`mise run docs:preview`** — demonstrates task-runner parity outside Python SSGs. |
| **[`withastro/docs`](https://github.com/withastro/docs)** | Astro Starlight (`astro.config.ts`) | Sidebar-driven tutorials/guides/reference | Component overrides (`EditLink`, `Hero`, `Footer`) and Expressive Code; zero Python build dependencies. |

### Failure Modes, Incidents & Empirical Evidence

- **[`GHSA-wxw8-4jgj-q85j`](https://github.com/squidfunk/mkdocs-material/releases/tag/9.8.2) — Material for MkDocs `privacy` Plugin Path Traversal (`2026-11-19`, High):** Material for MkDocs `9.5.12` through `9.8.1` contained a path traversal / arbitrary file write vulnerability in its `privacy` plugin when processing attacker-controlled external asset responses during docs builds (patched in `9.8.2`). *Implication:* Build-time asset fetching (`privacy` plugin) is a real attack surface; CI deploy jobs must run with strict egress allowlists (`harden-runner` + `blocks/docs/block.toml:13` `hosts`) and read-only PR isolation (`docs-build` never writes to `gh-pages` directly).
- **`LG München I`, Case No. `3 O 17493/20` (`2022-01-20`):** The Munich Regional Court awarded €100 GDPR Art. 82 non-material damages and threatened a €250,000 injunction against a site loading remote Google Fonts (`fonts.googleapis.com` / `fonts.gstatic.com`), triggering widespread automated demand letters across Germany and Austria because local self-hosting was readily available. *Implication:* `[project.plugins.privacy]` self-hosting fonts and scripts locally is a concrete compliance necessity, not optional polish.
- **Austrian DSB (`2022-01-13`) & French CNIL (`2022-02-10`) Google Analytics Orders:** Regulators ruled that firing Google Analytics without prior explicit opt-in consent and lawful transfer protections breaches GDPR/ePrivacy (even with IP truncation). Even after the July 2023 EU-US Data Privacy Framework adequacy decision, ePrivacy still requires **opt-in consent before loading GA tracking cookies/scripts** (`[project.extra.consent]` in Zensical).
- **[`polyfill.io` Supply-Chain Compromise (June 2024, Sansec)](https://sansec.io/research/polyfill-supply-chain-attack):** After a third-party firm acquired the `polyfill.io` domain and GitHub repo, malicious script payloads silently redirected over 100,000 websites loading the script from the remote CDN. *Implication:* Self-hosting `unpkg.com` (`mermaid@12`, `glightbox@3`) and `cdn.jsdelivr.net` (`twemoji`) via `privacy` prevents runtime supply-chain hijacks.
- **[`CVE-2023-27586`](https://www.cve.org/CVERecord?id=CVE-2023-27586) — CairoSVG SSRF/DoS (`< 2.7.0`):** Crafting external resource references inside SVGs allowed SSRF and DoS during SVG-to-PNG conversion (`CairoSVG`, historically required by Material for MkDocs social cards). *Implication:* Zensical's native social-card renderer eliminates `CairoSVG` and `Pillow` entirely from the docs dependency tree.
- **[`CVE-2025-54880`](https://nvd.nist.gov/vuln/detail/CVE-2025-54880) & [`CVE-2025-54881`](https://nvd.nist.gov/vuln/detail/CVE-2025-54881) — Mermaid `<= 11.9.0` XSS:** Unsanitized diagram/sequence labels passed to `innerHTML` / D3 `html()` caused XSS (and escalated to RCE in Electron apps via `CVE-2025-67744`). *Implication:* Pinning/bundling `mermaid@12` (`site/assets/external/unpkg.com/mermaid@12/`) and restricting Markdown diagrams to custom static SVGs or plain quoted `flowchart LR` labels reduces client-side diagram risk.
- **MkDocs `2.0` Breaking Split & Material for MkDocs EOL (`2027-05-05`):** Choosing Zensical prevents every generated downstream repository from inheriting an EOL theme/SSG stack or breaking on unpinned `mkdocs` upgrades.

### What Changed in the Last 12 Months (`Nov 2025 – Nov 2026`)

1. **Zensical `v0.1.0` launch (`2026-11-05`) and `v0.1.3` (`2026-11-20`):** Zensical graduated into its `0.1.x` line (MIT-licensed Rust + ZRX engine, `zensical-ui 0.0.43`), adding native `git-revision-date-localized`, `--external-origin`, and `llms.txt` HTML-entity fixes in `0.1.3` ([Zensical Releases](https://github.com/zensical/zensical/releases)).
2. **Material for MkDocs EOL extended to `2027-05-05` and `9.8.2` security fix (`2026-11-19`):** Final feature release `9.7.0` opened Insiders features; `9.8.2` patched `GHSA-wxw8-4jgj-q85j` in the privacy plugin while steering projects toward Zensical.
3. **Griffe 2.0 split & `mkdocstrings-python 2.0.11` (`2026-10-22` / `2026-11-12`):** `griffe` split into `griffelib` (`2.4.1`) and `griffecli`; `mkdocstrings` `1.0.8` (`2026-10-19`) and `mkdocstrings-python` `2.0.11` (`2026-11-12`) landed native Zensical compatibility and `griffelib` alignment.
4. **Upstream `mike 2.2.0` (`2026-04-13`) & `squidfunk/mike` transitional fork:** `mike 2.2.0` added arbitrary version properties, hidden versions, and `--alias-type symlink` defaults; Zensical published the `squidfunk/mike` fork to bridge versioning until native Zensical versioning arrives.
5. **`mkdocs-api-autonav` maintenance mode & Zensical native `api-autonav`:** PyPI `mkdocs-api-autonav` (`0.4.0`) entered maintenance mode while Zensical ships `api-autonav` natively in `zensical/config.py`.
6. **Adjacent SSG shifts (`2026`):** `Sphinx 9.2.0` (`2026-10-20`), `MyST-Parser 5.2.0` (`2026-11-10`), `Astro Starlight 0.43.1` (`2026-11-13`, browser Popover API), `lychee 0.24.2` (`2026-05-01`), and `Vale 3.28.1` (`2026-11-19`).

### Verified Primary Sources & General References

Every source below was accessed and verified in this session on `2026-11-24`.

| Source / Spec | Type | Version / Date | Accessed On | URL | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Diátaxis Documentation Framework | Spec / Methodology | Living | 2026-11-24 | <https://diataxis.fr/> | Four-quadrant documentation taxonomy (Tutorials, How-to, Reference, Explanation) |
| Zensical Setup & Basics Docs | Official Docs | `0.1.3` (`2026-11-20`) | 2026-11-24 | <https://zensical.org/docs/setup/basics/> | `zensical.toml` / `mkdocs.yml` configuration, `modern` vs. `classic` variants, core plugins |
| Zensical Releases (`zensical/zensical`) | Release Notes | `v0.1.0` (`2026-11-05`), `v0.1.3` (`2026-11-20`) | 2026-11-24 | <https://github.com/zensical/zensical/releases> | `0.1.0` launch, `0.1.3` features (`git-revision-date-localized`, `--external-origin`, `llms.txt` fixes) |
| Zensical Bootstrap Template | Source Code | `master` | 2026-11-24 | <https://github.com/zensical/zensical/blob/master/python/zensical/bootstrap/zensical.toml> | Canonical upstream `zensical.toml` defaults and TOML structure |
| Zensical Privacy, Social, Blog, Analytics & Versioning Docs | Official Docs | Living (`2026-11`) | 2026-11-24 | <https://zensical.org/docs/setup/analytics/> | GA4 + `provider = "custom"`, native `consent`, `privacy`, `social`, `blog`, `redirects`, and `squidfunk/mike` versioning |
| Zensical Data Privacy Docs | Official Docs | Living (`2026-11`) | 2026-11-24 | <https://zensical.org/docs/setup/data-privacy/> | Built-in cookie consent (`[project.extra.consent]`) and privacy asset caching |
| Material for MkDocs Blog | Official Announcements | `2025–2026` (EOL `2027-05-05`) | 2026-11-24 | <https://squidfunk.github.io/mkdocs-material/blog/> | Maintenance mode, MkDocs 2.0 incompatibility, Insiders sunset (`9.7.0`), `9.8.2`, transition to Zensical |
| `mkdocstrings`, `mkdocstrings-python` & Griffe Docs | Official Docs / PyPI | `1.0.8` (`2026-10-19`), `2.0.11` (`2026-11-12`), `griffelib 2.4.1` (`2026-10-22`) | 2026-11-24 | <https://mkdocstrings.github.io/> | Griffe 2.0 `griffelib`/`griffecli` split, Zensical compatibility, Python handler options |
| `mkdocs-api-autonav` (PyPI / Repo) | Package / Docs | `0.4.0` | 2026-11-24 | <https://pypi.org/project/mkdocs-api-autonav/> | PyPI `mkdocs-api-autonav` maintenance mode vs. Zensical native `api-autonav` |
| `jimporter/mike` & `squidfunk/mike` | Official Repo / Fork | `v2.2.0` (`2026-04-13`) | 2026-11-24 | <https://github.com/jimporter/mike> | Git-branch multi-versioning, `alias_type = "symlink"`, `canonical_version`, Zensical transitional fork |
| `lychee` Releases (`lycheeverse/lychee`) | Release Notes | `v0.24.2` (`2026-05-01`) | 2026-11-24 | <https://github.com/lycheeverse/lychee/releases/tag/lychee-v0.24.2> | Offline fragment checking, diagnostics, `sitemap.xml` input |
| Vale `.vale.ini` Docs | Official Docs | `v3.28.1` (`2026-11-19`) | 2026-11-24 | <https://docs.vale.sh/topics/.vale.ini> | `.config/vale.ini` discovery and `Vocab` configuration |
| Alternative SSGs (Sphinx, MyST, Starlight, Docusaurus, VitePress, Fumadocs, RTD) | Official Docs / Releases | Sphinx `9.2.0`, MyST `5.2.0`, Starlight `0.43.1`, Docusaurus `3.10.2`, VitePress `1.6.4` | 2026-11-24 | <https://www.sphinx-doc.org/> (plus `starlight.astro.build`, `docusaurus.io`, `vitepress.dev`, `fumadocs.dev`, `docs.readthedocs.com`) | Current versions and trade-offs of unchosen documentation ecosystems |
| RFC 9309 — Robots Exclusion Protocol | IETF Standard | `2022-09` | 2026-11-24 | <https://www.rfc-editor.org/rfc/rfc9309> | `/robots.txt` origin-root rule explaining why GitHub Pages project subpaths need `<meta name="robots">` |
| `GHSA-wxw8-4jgj-q85j` (Material `privacy` plugin) | Security Advisory | `2026-11-19` (High) | 2026-11-24 | <https://github.com/squidfunk/mkdocs-material/releases/tag/9.8.2> | Path traversal / arbitrary file write in `mkdocs-material` `9.5.12`–`9.8.1` privacy plugin |
| `polyfill.io` Supply-Chain Attack | Security Research | `2024-06` | 2026-11-24 | <https://sansec.io/research/polyfill-supply-chain-attack> | >100k sites compromised via remote CDN takeover; motivates build-time `privacy` asset bundling |
| `CVE-2023-27586` (CairoSVG SSRF/DoS) | Security Advisory | `2023-03` | 2026-11-24 | <https://www.cve.org/CVERecord?id=CVE-2023-27586> | SVG external-fetch SSRF/DoS in CairoSVG `< 2.7.0` |
| `CVE-2025-54880` & `CVE-2025-54881` (Mermaid XSS) | Security Advisories (NVD) | `2025` (`<= 11.9.0`) | 2026-11-24 | <https://nvd.nist.gov/vuln/detail/CVE-2025-54881> | Mermaid diagram XSS via unsanitized labels |
| CNIL Google Analytics Guidance (archived URL) | Regulatory Guidance | `2022-02-10` | 2026-11-24 | `cnil.fr` *(prior URL HTTP 404 on `2026-11-25`)* | Consent and GDPR transfer requirements for Google Analytics |
| `LG München I` Google Fonts Ruling (`3 O 17493/20`) | General Reference (Legal Summary) | `2022-01-20` | 2026-11-24 | `eprivacy.eu` *(prior URL HTTP 404 on `2026-11-25`)* | €100 GDPR damages for remote Google Fonts when local self-hosting is possible |
| 9 OSS Repositories (`uv`, `pydantic`, `fastapi`, `copier`, `mkdocstrings`, `django`, `pytest`, `mise`, `withastro/docs`) | Live Repo Files | Live `main`/`master` | 2026-11-24 | <https://github.com/pydantic/pydantic/blob/main/mkdocs.yml> (plus `astral-sh/uv`, `fastapi/fastapi`, `copier-org/copier`, `mkdocstrings/mkdocstrings`, `django/django`, `pytest-dev/pytest`, `jdx/mise`, `withastro/docs`) | Empirical plugin, `mike` `canonical_version`, `objects.inv`, theme feature, and Diátaxis folder benchmarks |

### Unverified Leads

The following leads appeared in search summaries or ecosystem discussions during research but were **not** verified directly against a primary source or exact changelog page in this session, and are excluded from all claims above:

- **Commits in `squidfunk/mike` after `2d4ad799442f4592db8ad53b179bfb33db8c69ac`:** No direct commit log beyond confirming the fork's existence and the repo's pinned SHA was fetched from GitHub.
- **Exact day-level release dates for `Docusaurus 3.10.2`, `VitePress 1.6.4` / `2.0.0-alpha.21`, `Fumadocs v16/v17`, and `mkdocs-api-autonav 0.4.0`:** Version series were observed, but individual release timestamps were not opened on primary tag pages.
- **Whether Zensical's `compat/privacy.py` / Rust asset fetcher ever shared `GHSA-wxw8-4jgj-q85j`:** Only `mkdocs-material` `9.5.12`–`9.8.1` is verified in the advisory; Zensical's own path-sanitization behavior in its Rust core was not audited.
- **Target release date for Zensical native versioning (replacing `squidfunk/mike`):** Zensical docs describe native versioning as future work without a committed release date.

---

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts

- **Block definition, tasks, tools & CI:** `blocks/docs/block.toml`, `blocks/docs/mise.toml.jinja`, `blocks/docs/tools.toml.jinja`, `blocks/docs/ci/docs.yml.jinja`, `blocks/docs/ci/functional.yml.jinja`; cross-block docs tasks in `blocks/python/mise.toml.jinja`, `blocks/python/ci/{functional,e2e}.yml.jinja`, `blocks/rust/mise.toml.jinja`, `blocks/web/mise.toml.jinja`, `blocks/web/ci/{build,e2e}.yml.jinja`, `blocks/core/tools.toml.jinja`
- **Template config, tasks & workflows:** `copier.yml` (lines 312–368), `includes/ci.jinja` (lines 307–498), `includes/links.jinja` (lines 13–17), `template/{% if 'docs' in enabled_blocks %}zensical.toml{% endif %}.jinja`, `template/{% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja`, `template/.config/{% if 'docs' in enabled_blocks %}vale.ini{% endif %}.jinja`, `template/.config/lychee.toml.jinja`, `template/.config/mise/tasks/{% if 'docs' in enabled_blocks %}docs{% endif %}/{gen.jinja,_pages.sh.jinja,preview.jinja,prune.jinja}`, `template/.config/mise/tasks/{% if 'python' in enabled_blocks %}python{% endif %}/docs.jinja`, `template/.github/settings.toml.jinja`, `template/.github/workflows/{ci,main,release,maintenance,weekly}.yml.jinja`, `template/.github/workflows/{% if 'docs' in enabled_blocks and pages %}previews.yml{% endif %}.jinja`, `template/.agents/skills/update-docs/SKILL.md.jinja`
- **Template pages & scripts:** `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/.scripts/{macros.py.jinja,{% if 'python' in enabled_blocks %}griffe_code_blocks.py{% endif %}.jinja}`, `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/{index,concepts/index,reference/index,project/index,project/security-baseline}.md.jinja`, optional variants (`{% if docs_blog %}blog/{index,posts/introducing}.md.jinja`, `{% if docs_errors_page %}reference/errors.md.jinja`, `{% if 'api' in enabled_blocks %}guides/deploy.md.jinja`, `{% if 'web' in enabled_blocks %}reference/ts.md.jinja`, `{% if roadmap %}project/{roadmap,adopters}.md.jinja`), and root-included project pages (`project/{accessibility,ai-policy,changelog,code-of-conduct,contributing,developing,governance,maintainers,security,support}.md.jinja`)
- **Self-hosted root files & cross-task concept docs (`2026-11-29`):** `zensical.toml`, `pyproject.toml`, `uv.lock`, `.config/mise/config.toml`, `.config/mise/conf.d/docs.toml`, `.github/renovate.json5`, `docs/index.md`, `docs/concepts/{index,workflows/ci-pipeline-and-pr-checks,workflows/post-merge-and-preview-workflows,tooling/quality-formatting-and-linting-stack}.md`, `docs/.scripts/generator_macros.py`, `site/` built output, and installed `zensical 0.1.3` (`config.py`, `compat/privacy.py`) + `zensical_ui 0.0.43` (`analytics.html`, `google.html`, `consent.html`)
- **Tests:** `tests/integration/test_docs_site.py`, `tests/integration/test_render_structure.py`, `tests/renders/test_render_verbs.py`

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup (`2026-11-29`) | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Site generator & config format** | Migrate off EOL Material for MkDocs / breaking MkDocs 2.0 to Zensical (`0.1.3`) with `zensical.toml`. | `template/.../zensical.toml.jinja`, `zensical.toml`, `pyproject.toml:100` (`zensical>=0.1.3`), `blocks/docs/tools.toml.jinja:13` (`pypi:zensical`), `blocks/docs/block.toml` (`swap` omitted, checked by `test_no_mkdocs_fallback`). | None | Eliminates MkDocs 2.0 breakage and `2027-05-05` EOL risk; `0.1.x` still relies on transitional `squidfunk/mike`. |
| **Diátaxis 1:1 7-tab IA & navigation** | Clear Diátaxis separation (`Getting started`, `Guides`, `Concepts`, `Reference`) plus `Home`, `Examples`, `Project`. | `template/.../zensical.toml.jinja:36-137` and `zensical.toml:29-121` implement exact 7-tab `nav` (+ opt-in `Blog`), guarded by `TestNav` (`tests/integration/test_docs_site.py:106-178`). | None | Predictable across `template/`, `blocks/`, and root repo; opt-ins appear cleanly when enabled. |
| **API docs & zero-drift `docs:gen`** | Static AST API generation via `mkdocstrings` (`griffelib`) + native `api-autonav`; pre-build generation into gitignored paths. | `api-autonav` + `mkdocstrings`, `docs:gen` writes gitignored `configuration.md`, `api.md`, `rust.md`, `packages/`, `examples/`, `project/reports/index.md` (`gen.jinja:84-94,462-509`), `include_root()` embeds `.github/*.md` & `DEVELOPING.md`. **As-Built (`T02`/`T14`):** `generator_macros.py:114` says `Renovate ecosystems` while `copier.yml:354-361` adds `dependency_updater`. | **As-Built / Minor (`G9`)**; `===` tabs (`D4.2:B`); `objects.inv` kept offline (`G8`) | Keeping `from griffe import ...` stays compatible with both `griffe` and `griffelib`; omitting external `objects.inv` avoids build-time network dependence (`G8`); `D4.3:A` shifts to `Package ecosystems`, and `D4.2:B` replaces `===` tabs with H3 headings. |
| **Privacy, self-hosted assets & GDPR** | Bundle all third-party fonts/scripts locally (`privacy`) to comply with `LG München I 3 O 17493/20` and block CDN compromises (`polyfill.io`), with strict CI egress allowlists. | `[project.plugins.privacy]` enabled (`zensical.toml.jinja:209-218`); `site/assets/external/` bundles Google Fonts, `mermaid@12`, `glightbox@3`, `twemoji`; `blocks/docs/block.toml:13` + `includes/ci.jinja:103` allowlist exact 4 hosts in `harden-runner`. | None | Protects visitors and builds; `.cache/` caching in `includes/ci.jinja:325` should be content-hashed (`C4`). |
| **Analytics & cookie consent** | Never load Google Analytics without explicit opt-in consent (`[project.extra.consent]`, per CNIL/DSB rulings), or support cookieless `provider = "custom"`. | `template/.../zensical.toml.jinja:150-156` sets `[project.extra.analytics]` `provider = "google"` with **no `[project.extra.consent]`**; `zensical_ui/.../analytics.html:8-11` executes `__md_analytics()` (`gtag/js`) whenever `config.extra.consent` is absent. Both `copier.yml:337` and `zensical.toml.jinja:152` claim *"Google Analytics only"*. | **Major (`G1`)** -> Locked `D1.1: B` + `C1` | Adding `docs_analytics_provider` (`google` \| `custom`) + `[project.extra.consent]` + `overrides/.../custom.html` gives GDPR compliance and zero-SaaS custom analytics support. |
| **Versioning (`mike`) & `gh-pages` hygiene** | Deploy `/latest/`, `/X.Y/`, `/dev/` with **`canonical_version = "latest"`** (`pydantic/pydantic`) so crawlers consolidate SEO onto `/latest/`; prune old previews and bound branch history. | `template/.../zensical.toml.jinja:142-146` sets `[project.extra.version]` (`provider = "mike"`) without `[project.plugins.mike] canonical_version = "latest"`; `docs:deploy` (`blocks/docs/mise.toml.jinja:134-154`) removes `llms*.txt`/`.md` from old versions; `maintenance.yml.jinja` prunes PR previews >30d/closed and squashes `gh-pages` yearly. | **Minor (`G2`)** -> Locked `D2.1: A` | Consolidates SEO onto `/latest/`; interacts with `D2.3: B` (`/dev/` `noindex`), requiring confirmation `C2`. |
| **`mike` fork pinning & supply-chain** | Pin deploy tools cleanly with automated update tracking and immutable lockfiles. | `blocks/docs/mise.toml.jinja:85,115-128` installs `git+https://github.com/squidfunk/mike@2d4ad799442f4592db8ad53b179bfb33db8c69ac` via `uvx` during hardened `docs-dev` / `docs-release`. | **Transitional (`G4`)** -> Locked `D2.2: A` | Transitional fork stays SHA-pinned until Zensical ships native versioning; zero Renovate regex bloat. |
| **PR preview & `/dev/` search indexing** | Ephemeral `/pr-<n>/` previews on `gh-pages` must emit `<meta name="robots" content="noindex, nofollow">` because `/<repo>/robots.txt` is ignored per RFC 9309. | **As-Built (`T11`):** `_pages.sh.jinja:20-40` defines `pages_noindex()`, called by `preview.jinja:45`, injecting `noindex, nofollow` into `/pr-<n>/`. `TestDocsPreviews` does not assert `noindex` yet; `/dev/` is currently indexable (`T11` docs). | **As-Built / Decision (`G3`)** -> `D2.3: B` + `C2` | `C2` resolves the SEO conflict between `/dev/` `noindex` (`D2.3: B`) and `canonical_version = "latest"` (`D2.1: A`). |
| **Link, build & prose quality gates & CI E2E** | Strict SSG build + offline local HTML/anchor check once on final site + weekly cached external link check + fast Stage 1 blocking prose lint + content-hashed caching. | **As-Built (`T27`):** `docs:prose` in `blocks/docs/mise.toml.jinja:60-70` & `vale.ini.jinja:6` & `ci/functional.yml.jinja:21` already enforce Vale (only `update-docs/SKILL.md.jinja:65` retains `(warnings only)`). **CI Refactor (`T10`):** Post-E2E `docs-build` (`blocks/docs/ci/docs.yml.jinja`) rebuilds `site/` + `.reports/`, while Stage 2 `docs-test-int` (`functional.yml.jinja`) builds `site/` first; `docs_setup` keys `.cache` by `github.run_id`. | **As-Built (`G5`) + CI/Cache (`G8` / `C4`)** | Confirming `C4: A` puts `docs:prose` in Stage 1 `docs-quality`, renames `docs:test-int` -> `docs:test-e2e` (`DOCS_E2E_SKIP_BUILD=1`) right after single post-E2E `docs:build`, and content-hashes `.cache`. |
| **YAML frontmatter completeness** | Every page starts with `title` and one-line `description` (feeding search, social cards, `llms.txt`) per `update-docs/SKILL.md:31`. | `template/.../docs/project/index.md.jinja:1-5`, 12 `include_root` project pages, `docs/index.md:1-5`, and `agents:gen`-generated `docs/project/agents/{index,cloud,scheduled}.md` lack `title`/`description` frontmatter. | **Minor (`G6`)** -> Locked `D3.2: A` | Gives every page dedicated search, social card, and `llms.txt` summaries. |
| **Theme UX features & branding** | High-value navigation & search features (`navigation.top`, `navigation.instant.prefetch`, `navigation.instant.progress`, `toc.follow`, `search.highlight`) as used by `astral-sh/uv`, plus brand icons. | `template/.../zensical.toml.jinja:165-179` & `zensical.toml:139-153` omit those 5 UX features; `theme.logo` / `favicon` are unset (hero wordmarks are 320px wide). | **Minor (`G7`)** -> Locked `D3.3: B` + `C3` | `C3` confirms the square `favicon.svg` design for `theme.logo` and `theme.favicon`. |
| **Optional modules (`blog`, `errors`, `deploy`, `roadmap`)** | Clean conditional opt-in gating tested end-to-end without polluting default renders. | `docs_blog`, `docs_errors_page`, `roadmap`, and `api`-conditional `guides/deploy.md` are gated cleanly and verified by `TestOptIns` & `TestDocsVerbs`. | None | Good isolation; opt-ins keep default renders lean. |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

In the ideal `docs` block end state, every generated repository ships a Diátaxis-aligned, privacy-compliant Zensical documentation site whose reference pages are derived automatically from code and configuration, whose ephemeral PR previews stay out of search indexes while release versions consolidate onto `/latest/`, and whose build, link, and prose gates fail fast in CI without manual upkeep.

- **Diátaxis 7-tab IA on an actively maintained engine:** Organize content by reader intent ([Diátaxis](https://diataxis.fr/)) across `Home`, `Getting started`, `Guides`, `Concepts`, `Examples`, `Reference`, and `Project` (plus opt-in `Blog`), built on [Zensical `0.1.3`](https://zensical.org/docs/setup/basics/) rather than maintenance-mode [Material for MkDocs](https://squidfunk.github.io/mkdocs-material/blog/) (EOL `2027-05-05`) or breaking MkDocs `2.0`.
- **Zero-drift build-time reference & API generation:** Derive configuration, CLI, OpenAPI, Rust, package, and example pages into gitignored paths (`docs:gen`) before every build, and extract Python API docs via [`mkdocstrings` `1.0.8`](https://mkdocstrings.github.io/) (`mkdocstrings-python 2.0.11`, `griffelib 2.4.1`) with Zensical's native `api-autonav` instead of committing generated Markdown or custom `gen-files` glue.
- **Privacy-by-default asset bundling & consent-gated analytics:** Self-host all third-party fonts and scripts (`[project.plugins.privacy]`) to avoid CDN supply-chain hijacks ([`polyfill.io`](https://sansec.io/research/polyfill-supply-chain-attack)) and GDPR font-loading liability (`LG München I 3 O 17493/20`), and gate Google Analytics behind explicit prior opt-in consent (`[project.extra.consent]` per [Zensical Data Privacy Docs](https://zensical.org/docs/setup/data-privacy/) and CNIL/DSB rulings) while documenting `provider = "custom"` for cookieless alternatives (**G1**).
- **SEO-safe multi-version publishing & de-indexed PR previews:** Deploy `/latest/`, `/X.Y/`, and `/dev/` with [`mike`](https://github.com/jimporter/mike) configured with `canonical_version = "latest"` (**G2**), inject `<meta name="robots" content="noindex, nofollow">` into `/pr-<n>/` preview pages because [RFC 9309](https://www.rfc-editor.org/rfc/rfc9309) ignores subpath `robots.txt` on GitHub Pages (**G3**), and prune/squash `gh-pages` automatically.
- **Enforcing deterministic quality gates:** Pair `--strict` Zensical builds with offline local link/fragment verification ([`lychee` `0.24.2`](https://github.com/lycheeverse/lychee/releases/tag/lychee-v0.24.2)), weekly cached external link checks, and enforcing offline prose/spelling checks ([Vale `3.28.1`](https://docs.vale.sh/topics/.vale.ini)) once legacy alerts are cleared (**G5**).
- **Complete page metadata & modern reading UX:** Give every page YAML `title` and `description` frontmatter for accurate social cards, search snippets, and `llms.txt` entries (**G6**), and enable Zensical's zero-asset navigation and search enhancements (`navigation.top`, `navigation.instant.prefetch`, `navigation.instant.progress`, `toc.follow`, `search.highlight`, **G7**).

#### 2. Directory & File Structure: Current vs. Ideal

Conditional variants follow `copier.yml` answers (`docs` block omitted on `minimal`; `python`, `api`, `rust`, `web` add language reference/API hooks; `pages = false` omits `previews.yml`, `site_url`, `mike`, and `llmstxt`; `docs_analytics` and `docs_analytics_provider` toggle analytics/overrides; `docs_blog`, `docs_errors_page`, and `roadmap` toggle optional pages).

```text
Current Repo Setup (Live 2026-11-29)
├── copier.yml                                      [change - D1.1:B,C1] ("Google Analytics only")
├── blocks/docs/
│   ├── block.toml                                  [change - C4] (verbs: build, serve, deploy, test-int)
│   ├── mise.toml.jinja                             [as-built D3.1; change - D2.3:B,C4; keep - D2.2:A]
│   ├── tools.toml.jinja                            [keep] (vale 3.28.1; pypi:zensical 0.1.3)
│   └── ci/
│       ├── functional.yml.jinja                    [change - C4] (Stage 2 docs-test-int rebuilds site/)
│       └── docs.yml.jinja                          [change - C4] (Post-E2E docs-build rebuilds site/)
├── includes/ci.jinja                               [change - C4] (docs_setup keys .cache by run_id)
├── blocks/{python,rust,web}/mise.toml.jinja        [keep] (`python:docs`, `rust:docs`, `web:docs` / `web:deploy`)
├── template/
│   ├── {% if 'docs' in enabled_blocks %}zensical.toml{% endif %}.jinja
│   │                                               [change - D1.1:B,D2.1:A,D3.3:B,C1,C3,C5]
│   ├── .config/{% if 'docs' in enabled_blocks %}vale.ini{% endif %}.jinja [as-built - T27]
│   ├── .config/{% if 'docs' in enabled_blocks %}vale{% endif %}/styles/.../accept.txt.jinja [keep]
│   ├── .config/lychee.toml.jinja                   [keep]
│   ├── .config/mise/tasks/agents/gen.jinja         [change - D3.2:A] (`project/agents/*.md` lack frontmatter)
│   ├── .config/mise/tasks/{% if 'docs' in enabled_blocks %}docs{% endif %}/
│   │   ├── gen.jinja                               [change - D4.2:B] (`===` tabs; +reports_page as-built)
│   │   ├── _pages.sh.jinja                         [as-built - G3] (`pages_noindex()`)
│   │   ├── preview.jinja                           [as-built - G3] (`pages_noindex "$preview"`)
│   │   └── prune.jinja                             [keep]
│   ├── .agents/skills/update-docs/SKILL.md.jinja   [change - D3.1:A] (1 stale `warnings only` line)
│   ├── .github/workflows/{ci,main,release,maintenance,weekly}.yml.jinja [sync - C4]
│   └── {% if 'docs' in enabled_blocks %}docs{% endif %}/
│       ├── .scripts/macros.py.jinja                [change - D4.2:B] (`install_tabs()` emits `===`)
│       ├── .scripts/griffe_code_blocks.py.jinja    [keep]
│       ├── assets/logo-{light,dark}.svg.jinja      [add - D3.3:B,C3] (missing square favicon/logo)
│       ├── project/{index,12 wrappers}.md.jinja    [change - D3.2:A] (missing `title`/`description`)
│       └── project/security-baseline.md.jinja      [keep]
├── Root self-hosted, cross-task & generator-only files
│   ├── zensical.toml, docs/index.md                [change - D2.1:A,D3.2:A,D3.3:B,C3,C5]
│   ├── docs/.scripts/generator_macros.py           [change - D4.3:A] ("Renovate ecosystems")
│   ├── docs/concepts/{workflows,tooling}/*.md      [sync - C2,C4] (`T10`, `T11`, `T27` concept docs)
│   └── docs/concepts/blocks/                       [add - Stage D] (`docs.md`)
└── tests/{integration/{test_docs_site,test_render_structure}.py,renders/test_render_verbs.py} [change]
```

```text
Approved Target Setup (Pending Confirmation C1–C5)
├── copier.yml                                      [change - D1.1:B,C1] (+`docs_analytics_provider`)
├── blocks/docs/
│   ├── block.toml                                  [change - C4] (verbs: build, serve, deploy, lint, test-e2e)
│   ├── mise.toml.jinja                             [change - C4,D2.3:B] (+docs:lint, docs:test-e2e SKIP_BUILD, /dev/ SEO)
│   ├── tools.toml.jinja                            [keep]
│   └── ci/
│       ├── quality.yml.jinja                       [add - C4] (Stage 1 `docs-quality`: fast `docs:prose`)
│       └── docs.yml.jinja                          [change - C4] (Post-E2E single build + `docs:test-e2e`)
├── includes/ci.jinja                               [change - C4] (content-hashed `zensical-{{ os }}-{{ hash }}`)
├── blocks/{python,rust,web}/mise.toml.jinja        [keep]
├── template/
│   ├── {% if 'docs' in enabled_blocks %}zensical.toml{% endif %}.jinja
│   │                                               [change - D1.1:B,D2.1:A,D3.3:B,C1,C3,C5]
│   ├── .config/{% if 'docs' in enabled_blocks %}vale.ini{% endif %}.jinja [keep]
│   ├── .config/{% if 'docs' in enabled_blocks %}vale{% endif %}/styles/.../accept.txt.jinja [keep]
│   ├── .config/lychee.toml.jinja                   [keep]
│   ├── .config/mise/tasks/agents/gen.jinja         [change - D3.2:A] (+YAML `title`/`description`)
│   ├── .config/mise/tasks/{% if 'docs' in enabled_blocks %}docs{% endif %}/
│   │   ├── gen.jinja                               [change - D4.2:B] (portable `### Title` sections)
│   │   ├── _pages.sh.jinja                         [keep / C2] (`pages_noindex()` + optional /dev/ rule)
│   │   ├── preview.jinja                           [keep]
│   │   └── prune.jinja                             [keep]
│   ├── .agents/skills/update-docs/SKILL.md.jinja   [change - D3.1:A] (`errors fail; warnings report`)
│   ├── .github/workflows/{ci,main,release,maintenance,weekly}.yml.jinja [keep / sync C4]
│   └── {% if 'docs' in enabled_blocks %}docs{% endif %}/
│       ├── .scripts/macros.py.jinja                [change - D4.2:B] (portable `### Title` install sections)
│       ├── overrides/.../custom.html.jinja         [add - D1.1:B,C1] (commented stub when provider=custom)
│       ├── assets/{logo-*,favicon.svg}.jinja       [add - D3.3:B,C3] (square icon for logo/favicon)
│       └── project/{index,12 wrappers}.md.jinja    [change - D3.2:A] (+YAML `title`/`description`)
├── Root self-hosted, cross-task & generator-only files
│   ├── zensical.toml, docs/index.md                [change - D2.1:A,D3.2:A,D3.3:B,C3,C5]
│   ├── docs/.scripts/generator_macros.py           [change - D4.3:A] ("Package ecosystems")
│   ├── docs/concepts/blocks/docs.md                [add - Stage D] (general conceptual guide + index/nav)
│   └── docs/concepts/{workflows,tooling}/*.md      [sync - C2,C4] (0 contradictions across T01–T32)
└── tests/{integration/{test_docs_site,test_render_structure}.py,renders/test_render_verbs.py} [change]
```

#### 3. Architecture & Execution Flows: Current vs. Ideal

**Flow Pair 1 — CI Stages, Docs Quality, Caching & Single-Build E2E (`Authoring/PR Gate Flow`)**

Current (Live 2026-11-29):

```mermaid
flowchart LR
    S1["Stage 1 quality core and code linters"] --> S2["Stage 2 docs-test-int build 1 plus vale"]
    S2 --> S34["Stages 3 and 4 upload report artifacts"]
    S34 --> Docs["Post-E2E docs-build build 2 plus reports"]
    Docs --> Gap["No lychee check on final site plus run_id cache"]
```

Proposed Target (`C4: A` — Stage 1 Prose + Single Post-E2E Build & E2E + Hashed Cache):

```mermaid
flowchart LR
    S1["Stage 1 docs-quality runs docs:prose"] --> S24["Stages 2 to 4 emit report and coverage JSON"]
    S24 --> Build["Post-E2E docs:build once with hashed .cache"]
    Build --> E2E["docs:test-e2e with SKIP_BUILD checks final site"]
    E2E --> Gate["ci-ok PR Gate plus 14d site artifact"]
```

**Flow Pair 2 — Multi-Version Publishing, PR Previews & SEO Hygiene (`Publishing/Preview SEO Flow`)**

Current (Live 2026-11-29):

```mermaid
flowchart LR
    PR["Same-repo human PR artifact"] --> Prev["docs:preview pages_noindex"]
    Prev --> NoIndex["G3 pr-N noindex already live"]
    MainTag["Main push or v-tag release"] --> Deploy["G4 squidfunk/mike deploy"]
    Deploy --> NoCanon["G2 no canonical_version latest"]
    NoIndex --> Pages["gh-pages branch"]
    NoCanon --> Pages
    Pages --> Prune["maintenance daily prune and yearly squash"]
```

Target (Pending `C2` Confirmation for `/dev/` Canonical vs. `noindex`):

```mermaid
flowchart LR
    PR["Same-repo human PR artifact"] --> Prev["docs:preview pages_noindex"]
    Prev --> NoIndex["D2.3 pr-N noindex plus TestDocsPreviews"]
    MainTag["Main push or v-tag release"] --> Deploy["D2.2 squidfunk/mike deploy"]
    Deploy --> Canon["D2.1 canonical_version latest and C2 dev SEO rule"]
    NoIndex --> Pages["gh-pages branch"]
    Canon --> Pages
    Pages --> Prune["maintenance daily prune and yearly squash"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Approved Action | Gap / Decision |
| :--- | :--- | :--- | :--- | :--- |
| `template/{% if 'docs' in enabled_blocks %}zensical.toml{% endif %}.jinja` & root `zensical.toml` | `Template-managed` (`mise run self` seeds root; root keeps generator `nav`) | `Authoring/PR Gate`, `Publishing/Preview SEO`, `TestNav`, `TestSiteConfig` | Add `[project.extra.consent]` + provider wiring (`D1.1: B`, `C1`), `[project.plugins.mike] canonical_version = "latest"` (`D2.1: A`), 5 UX features + `logo`/`favicon` (`D3.3: B`, `C3`), and `content.tabs.link` rule (`C5`) | `D1.1: B`, `D2.1: A`, `D3.3: B`, `C1`, `C3`, `C5` |
| `copier.yml` (`docs_*` prompts, lines 312–368) | `Generator-only` | Copier schema & `reference/questions.md` | Add `docs_analytics_provider` (`google` \| `custom`) and align `docs_analytics_property` per `C1` | `D1.1: B`, `C1` |
| `template/.../docs/overrides/partials/integrations/analytics/custom.html.jinja` | `Template-managed` | Custom analytics hook | Scaffold commented zero-SaaS `custom.html` stub when `docs_analytics_provider == "custom"` (`C1`) | `D1.1: B`, `C1` |
| `template/.../docs/assets/favicon.svg.jinja` & root asset | `Template-managed` / `Project-owned` | Navbar icon & browser tab favicon | Create square `favicon.svg` and wire `theme.logo` / `favicon` per `C3` | `D3.3: B`, `C3` |
| `blocks/docs/block.toml` & `blocks/docs/mise.toml.jinja` -> `.config/mise/config.toml` | `Block-fragment` (`blocks/docs/` -> `mise run self`) | `docs:lint`, `docs:test-e2e`, `docs:deploy` | Keep `T27` blocking `docs:prose` & `D2.2: A` SHA; add `docs:lint` & rename `test-int` -> `test-e2e` with `DOCS_E2E_SKIP_BUILD=1` (`C4`); apply `/dev/` rule (`C2`) | `D2.2: A`, `D2.3: B`, `D3.1: A`, `C2`, `C4` |
| `blocks/docs/ci/{functional,docs,quality}.yml.jinja` & `includes/ci.jinja` -> `.github/workflows/ci.yml` | `Block-fragment` / `Include` -> `Template-managed` | 4-stage CI + Post-E2E + `.cache` | Eliminate duplicate `docs:build`, run `docs:test-e2e` on final `site/`, and content-hash `docs_setup` `.cache` (`C4`) | `D4.1: W`, `C4` |
| `template/.config/mise/tasks/agents/gen.jinja` & `.../docs/project/*.md.jinja` & root `docs/index.md` | `Template-managed` (protected `.config/mise/**`) | Search index, social cards, `llms.txt` | Emit YAML `title` & `description` across all 16+ project, index, and `project/agents/*.md` pages | `D3.2: A` |
| `template/.config/mise/tasks/.../docs/gen.jinja` & `docs/.scripts/macros.py.jinja` | `Template-managed` | `docs:gen`, `install_tabs()` | Replace all `===` tabs with sequential H3 headings | `D4.2: B`, `C5` |
| `template/.agents/skills/update-docs/SKILL.md.jinja` | `Template-managed` (review path `.agents/**`) | Agent doc-authoring & check guide | Update line 65 (`(warnings only)` -> enforcing errors/warnings) left over after `T27` | `D3.1: A` |
| `docs/.scripts/generator_macros.py` | `Generator-only` | Generator `reference/blocks.md` | Rename `Renovate ecosystems` -> `Package ecosystems` | `D4.3: A` |
| `docs/concepts/{blocks/docs,workflows/*,tooling/*,index}.md` | `Project-owned` | Stage D Concept Essay + Cross-Task Parity | Author general high-level `docs/concepts/blocks/docs.md`; sync `ci-pipeline-and-pr-checks.md`, `post-merge-and-preview-workflows.md`, and `quality-formatting-and-linting-stack.md` with `C2`/`C4` | `Stage D`, `C2`, `C4` |
| `tests/{integration/{test_docs_site,test_render_structure}.py,renders/test_render_verbs.py}` | `Generator-only` | `mise run test-int`, `test-renders` | Assert consent, canonicals/noindex, UX/logo, `docs:test-e2e`, H3 sections, and CI job graph | All |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Cross-task alignment (`T01`–`T30` finished, `T31` active):** `T27` already implemented `D3.1` (`docs:prose` enforcing Vale); `T10` already replaced `build.yml.jinja` with post-E2E `blocks/docs/ci/docs.yml.jinja` embedding `.reports/` + `.reports/coverage/`; `T11` already shipped `pages_noindex()` (`G3`). Overlapping concept docs (`ci-pipeline-and-pr-checks.md`, `post-merge-and-preview-workflows.md`, `quality-formatting-and-linting-stack.md`, `docs/concepts/index.md`) will be kept consistent with whichever options `C2` and `C4` confirm.
- **Zero-SaaS CI/CD simplification (`D4.1: W` + `C4`):** The `docs` block keeps 100% local open-source tooling (Zensical, Vale, `lychee`, `mike`, GitHub Pages, `bullfrog` egress allowlists, `$GITHUB_STEP_SUMMARY`) with zero external analytics/versioning/caching SaaS services.
- **Stage D editorial approach:** `docs/concepts/blocks/docs.md` will be written as a general-purpose conceptual overview for newcomers and internal/external adopters (modeled on [the `python` block concept doc](../../docs/concepts/blocks/python.md)), explaining the Diátaxis architecture, zero-drift `docs:gen` + `api-autonav` model, privacy/consent and SEO boundaries, CI/E2E gates, trade-offs, and external/internal adoption paths without over-indexing on Stage B gap IDs.

**Decision Index (1:1 with `.renders/decision-32-docs.html`):** Confirmation Points `C1`–`C5` (`L0`) · Settled Defaults `S1`–`S6` · Submitted Baseline `D1.1: B`, `D2.1: A`, `D2.2: A`, `D2.3: B`, `D3.1: A` *(As-Built T27)*, `D3.2: A`, `D3.3: B`, `D4.1: W(...)`, `D4.2: B`, `D4.3: A`.

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Stage C/D implementation is **paused** until the maintainer confirms `C1`–`C5` below (via chat or updated `DECISIONS: T32` export from `.renders/decision-32-docs.html`).

### Disposition per Gap (Submitted `DECISIONS: T32` Baseline + `C1`–`C5`)

| Gap | Submitted Pick | Disposition & Action | Supporting Stage A / Disk Source | Pending Confirmation |
| :--- | :--- | :--- | :--- | :--- |
| **G1** (`D1.1`) | **`D1.1: B`** | Add `docs_analytics_provider` (`google` \| `custom`) Copier prompt, emit `[project.extra.consent]` for GA4, fix comments in `copier.yml` & `zensical.toml.jinja`, and scaffold `docs/overrides/partials/integrations/analytics/custom.html`. | [Zensical Data Privacy Docs](https://zensical.org/docs/setup/data-privacy/); [Zensical Analytics Docs](https://zensical.org/docs/setup/analytics/); CNIL/DSB rulings | **`C1`:** Property prompt visibility & zero-SaaS stub structure |
| **G2** (`D2.1`) | **`D2.1: A`** | Add `[project.plugins.mike] canonical_version = "latest"` when `pages = true` in `zensical.toml{.jinja,}` and assert in `test_docs_site.py`. | [`pydantic/pydantic` `mkdocs.yml`](https://github.com/pydantic/pydantic/blob/main/mkdocs.yml); [`jimporter/mike`](https://github.com/jimporter/mike) | **`C2`:** SEO interaction with `/dev/` `noindex` (`D2.3: B`) |
| **G3** (`D2.3`) | **`D2.3: B`** | **As-Built (`T11`):** `pages_noindex()` handles `/pr-<n>/`. Add `TestDocsPreviews` regression test AND confirm whether `/dev/` also gets `noindex` (and how `rel="canonical"` behaves). | [RFC 9309 — Robots Exclusion Protocol](https://www.rfc-editor.org/rfc/rfc9309); `post-merge-and-preview-workflows.md:92` | **`C2`:** Resolve `/dev/` `canonical` vs. `noindex` conflict & `T11` sync |
| **G4** (`D2.2`) | **`D2.2: A`** | Keep manually commit-SHA-pinned `squidfunk/mike` in `blocks/docs/mise.toml.jinja:85` until Zensical ships native versioning; document rationale in Stage D. | [Zensical Versioning Docs](https://zensical.org/docs/setup/basics/) | None (Settled) |
| **G5** (`D3.1`) | **`D3.1: A`** | **Already As-Built via `T27`:** `blocks/docs/mise.toml.jinja:60-70` & `vale.ini.jinja` & `ci/functional.yml.jinja` already enforce Vale. Clean up remaining stale `(warnings only)` comment in `update-docs/SKILL.md.jinja:65`. | [Vale `.vale.ini` Docs](https://docs.vale.sh/topics/.vale.ini); live `blocks/docs/mise.toml.jinja:60-70` | **`C4`:** Confirm moving `docs:prose` to Stage 1 `docs-quality` + `docs:lint` |
| **G6** (`D3.2`) | **`D3.2: A`** | Add YAML `title` & `description` frontmatter to `project/index.md.jinja`, 12 `include_root` project wrappers (`roadmap`/`adopters` included), `agents/gen.jinja` (`project/agents/*.md`), and root `docs/index.md`. | `update-docs/SKILL.md:31`; [Zensical Docs](https://zensical.org/docs/setup/basics/) | None (Settled) |
| **G7** (`D3.3`) | **`D3.3: B`** | Enable the 5 UX features (`navigation.top`, `navigation.instant.prefetch`, `navigation.instant.progress`, `toc.follow`, `search.highlight`) AND create/wire square SVG asset for `theme.logo` / `favicon`. | [`astral-sh/uv` `mkdocs.yml`](https://github.com/astral-sh/uv); live `docs/assets/logo-*.svg.jinja` | **`C3`:** Square `favicon.svg` design & whether `theme.logo` also uses it |
| **G8** (`D4.1`, `D4.2`) | **`D4.1: W(...)`**, **`D4.2: B`** | **CI/E2E (`D4.1: W`):** Redesign docs CI jobs to eliminate the post-`T10` duplicate build, align docs tests cleanly with `e2e` (`DOCS_E2E_SKIP_BUILD=1`), and content-hash `.cache`. **Portable Tabs (`D4.2: B`):** Replace `===` tabs in `docs:gen` & `install_tabs()` with sequential H3 headings; keep `mkdocstrings` offline (`no objects.inv`). | Live `blocks/docs/ci/{docs,functional}.yml.jinja`, `blocks/{python,web}/ci/e2e.yml.jinja`, `includes/ci.jinja:325` | **`C4`** (exact job/cache layout) & **`C5`** (drop `"content.tabs.link"`?) |
| **G9** (`D4.3`) | **`D4.3: A`** | Rename `"Renovate ecosystems"` -> `"Package ecosystems"` in `docs/.scripts/generator_macros.py:114`. | `copier.yml:354-361` (`dependency_updater`) | None (Settled) |

### Confirmation Points Before Stage C/D (`C1`–`C5`)

1. **`C1` (`D1.1: B` Follow-Up — `custom` Analytics Prompt & Zero-SaaS Stub):**
   - `copier.yml:341-347` currently forces `docs_analytics_property` to match GA4 (`^G-[A-Z0-9]+$`). When `docs_analytics_provider == "custom"`, should `copier.yml` **(A — Recommended)** hide `docs_analytics_property` (`when: "{{ 'docs' in blocks and docs_analytics and docs_analytics_provider == 'google' }}"`), enable `custom_dir = "docs/overrides"` (with `overrides/` in `exclude_docs`), and scaffold an offline commented `location$.subscribe(...)` stub in `docs/overrides/partials/integrations/analytics/custom.html`; **(B)** accept free-text `docs_analytics_property` for custom; or **(C)** simplify back to `D1.1: A` (GA4 consent + accurate comments, zero new Copier prompt)?
2. **`C2` (Conflict Between `D2.1: A` and `D2.3: B` — `/dev/` `canonical_version = "latest"` vs. `noindex`):**
   - Pointing `/dev/`'s `<link rel="canonical">` to `/latest/` (`D2.1: A`) while adding `<meta name="robots" content="noindex, nofollow">` on `/dev/` (`D2.3: B`) emits conflicting crawler directives (and `T11`'s `docs/concepts/workflows/post-merge-and-preview-workflows.md:92` explicitly documents `/dev/` as indexable). Should we **(A — Recommended)** apply `noindex` strictly to `/pr-<n>/` and let `canonical_version = "latest"` handle `/dev/`; **(B)** keep `/dev/` `noindex` AND strip `<link rel="canonical">` from `/dev/` HTML during `docs:deploy` (updating `T11`'s doc); or **(C)** emit both tags on `/dev/` anyway (updating `T11`'s doc)?
3. **`C3` (`D3.3: B` Follow-Up — Square `theme.logo` & `theme.favicon` SVG Asset):**
   - Existing `docs/assets/logo-{light,dark}.svg` are 320px hero wordmarks. Should we **(A — Recommended)** scaffold a clean square geometric mark `docs/assets/favicon.svg.jinja` (rounded `#2563eb` badge with white uppercase project initial, readable across light/dark schemes) and wire both `theme.logo` and `theme.favicon`; **(B)** wire `favicon.svg` for browser tabs only and keep Zensical's adaptive `currentColor` navbar icon; or **(C)** simplify back to `D3.3: A` (5 UX features only)?
4. **`C4` (`D4.1: W(...)` Design — Docs E2E Job Topology, Verbs & `.cache` Strategy):**
   - Right now `ci.yml` builds `site/` **twice** (Stage 2 `docs-test-int` builds it first, then Post-E2E `docs-build` rebuilds it with `.reports/` + `.coverage-baseline.json` without running `lychee` on that final output), and `includes/ci.jinja:325` keys `.cache` by `github.run_id`. Choose the aligned target layout:
   - **(A — Recommended, 2 Clean Jobs, Single Build, Content-Hashed Cache):** Add `docs:lint` (`depends = ["docs:prose"]`) and rename `docs:test-int` -> `docs:test-e2e` (honoring `DOCS_E2E_SKIP_BUILD=1` like `WEB_E2E_SKIP_BUILD=1`). Move fast `docs:prose` to Stage 1 `quality` (`blocks/docs/ci/quality.yml.jinja`, removing `functional.yml.jinja`); have Post-E2E `docs-build` download `.reports/` + `.coverage-baseline.json`, run `docs:build` **once**, run `DOCS_E2E_SKIP_BUILD=1 mise run docs:test-e2e` against the final report-embedded `site/`, check `llms.txt`, and upload `site/`. Key `ci.docs_setup()` `.cache` on `zensical-{{ os }}-{{ hashFiles('zensical.toml', 'docs/**/*.md') }}` (`restore-keys: zensical-{{ os }}-`). Sync `ci-pipeline-and-pr-checks.md`, `quality-formatting-and-linting-stack.md`, `block.toml`, and tests.
   - **(B — 3 Jobs, Strict Artifact Split):** Same Stage 1 `docs-quality` + single Post-E2E `docs-build` + content-hashed `.cache`, but add a separate Post-E2E `docs-test-e2e` job (`needs: [docs-build]`) that downloads `site` and runs `DOCS_E2E_SKIP_BUILD=1 mise run docs:test-e2e`.
   - **(C — Standard Stage 3/4, No Embedded Reports):** Move `docs-build` into Stage 3 and `docs-test-e2e` into Stage 4, dropping Stage 3–4 report embedding from `docs/project/reports/` (requires revising `T10` architecture & tests).
   - **(D — Minimal Rename Only):** Keep two builds (rename Stage 2 `docs-test-int` -> Stage 4 `docs-test-e2e`, keep Post-E2E `docs-build`) + content-hash `.cache`.
5. **`C5` (`D4.2: B` Follow-Up — Keep or Drop `"content.tabs.link"` After Removing All `===` Tabs):**
   - With `D4.2: B` replacing `===` tabs with sequential `###` headings in `docs:gen` and `install_tabs()`, zero files shipped by the template use tabs. Should we **(A — Recommended)** drop `"content.tabs.link"` from `[project.theme].features` (and `TestSiteConfig.FEATURES`), or **(B)** keep it enabled for downstream adopters?

### Sign-Off Record

- **Decision Status:** `Approved & Verified Complete (2026-11-30)`
- **Approved By:** Maintainer (`C1:A`–`C5:A`, `D1.1:B`, `D2.1:A`, `D2.2:A`, `D2.3:B`, `D3.1:A`, `D3.2:A`, `D3.3:B`, `D4.1:W(...)`, `D4.2:B`, `D4.3:A`; applied protected `template/.config/mise/tasks/agents/gen.jinja` patch)
- **Date:** `2026-11-30`
- **Notes:** Stage C & Stage D executed in full across template, blocks, root repository, tests, and snapshots.

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied (`2026-11-29` – `2026-11-30`):**
  - `copier.yml` (`docs_analytics`, `docs_analytics_provider`, gated `docs_analytics_property`), `template/{% if 'docs' in enabled_blocks %}zensical.toml{% endif %}.jinja` (`consent`, `custom_dir`/`exclude_docs`, `mike` `canonical_version = "latest"`, `logo`/`favicon`, +5 UX features, dropped `content.tabs.link`), root `zensical.toml`, `template/.../docs/assets/favicon.svg.jinja` -> root `docs/assets/favicon.svg`, `template/.../docs/.../custom.html.jinja`.
  - `blocks/docs/block.toml` (`verbs = ["build", "serve", "deploy", "lint", "test-e2e"]`), `blocks/docs/mise.toml.jinja` (`docs:lint` + `docs:test-e2e` with `DOCS_E2E_SKIP_BUILD=1`), `blocks/docs/ci/quality.yml.jinja`, removed `blocks/docs/ci/functional.yml.jinja`, `blocks/docs/ci/docs.yml.jinja` (single-build `DOCS_E2E_SKIP_BUILD=1 mise run docs:test-e2e`), `includes/ci.jinja` (content-hashed `zensical-${{ runner.os }}-${{ hashFiles('zensical.toml', 'docs/**/*.md') }}`), `template/.agents/skills/update-docs/SKILL.md.jinja`.
  - YAML `title` & `description` frontmatter on `template/.../docs/project/{index,12 wrappers}.md.jinja`, `template/.config/mise/tasks/agents/gen.jinja` (`agents_page`, `cloud_page`, `scheduled_page` -> root `docs/project/agents/{index,cloud,scheduled}.md`), root `docs/index.md`, and 10 root `docs/project/*.md` wrappers.
  - `template/.../docs/.scripts/macros.py.jinja` (`install_tabs()` emits sequential `###` headings), `docs/.scripts/generator_macros.py` (`Package ecosystems`), `template/.../vale/.../accept.txt.jinja` (`Sigstore` + `(?i)` author words to prevent `Vale.Terms` false positives on lowercase English words).
  - Synced `tests/integration/test_docs_site.py`, `tests/renders/test_render_verbs.py`, `mise run self`, `mise run gen`, `mise run format`, `mise run snapshots`.
- **Cross-Task Docs Synced:** `docs/concepts/workflows/ci-pipeline-and-pr-checks.md` (`T10`), `docs/concepts/tooling/quality-formatting-and-linting-stack.md` (`T27`), `docs/concepts/index.md`; `docs/concepts/workflows/post-merge-and-preview-workflows.md` (`T11`) preserved unchanged (`C2:A`).

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/blocks/docs.md` *(Technical profile per [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), general high-level conceptual architecture & rationale)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, [PRD](../docs-deep-dives-prd.md) (`32 / 44`, `T32` -> `Done`)
- **Verification Results:**
  - [x] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`)
  - [x] `mise run format --check && mise run check`
  - [x] `mise run docs:lint && mise run docs:build && DOCS_E2E_SKIP_BUILD=1 mise run docs:test-e2e` (`0` Vale errors, strict build, `0` link errors)
  - [x] `mise run self --check && mise run gen --check && mise run test-int && mise run test-renders -k "minimal or general or python"`

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
