---
title: "The docs Block: Zensical, Diátaxis, and Modules"
description: "How markurtz/template structures Diátaxis documentation with Zensical, generates zero-drift reference pages, enforces privacy and version SEO, and gates builds through offline prose and E2E link checks."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# The `docs` Block: Zensical, Diátaxis, and Modules

Software documentation rarely degrades from lack of effort; it breaks at structural and operational boundaries. Tutorials tangle together with API lookups until readers cannot find either, duplicated CLI flags and environment variables drift silently from implementation, remote font CDNs and tracking tags loaded without consent expose projects to privacy liability and supply-chain attacks, stale release versions outrank current docs in search results, and duplicate CI builds waste minutes without checking the final published output. The `docs` block solves these problems through a single-source Zensical pipeline unified behind `mise` verbs.

- **Intent-driven seven-tab Diátaxis structure backed by single-source generation:** Separating tutorials, task guides, concepts, and reference lookups keeps every audience oriented while `docs:gen`, `api-autonav`, and `include_root()` derive reference and policy pages directly from code, manifests, and root repository files.
- **Privacy by default with explicit-consent or zero-SaaS analytics:** Built-in asset bundling isolates fonts, icons, and client scripts onto the static site, social cards generate without `CairoSVG`, and optional telemetry gates Google Analytics behind explicit cookie consent or provides a cookie-free custom hook.
- **Versioned SEO hygiene and single-build CI verification:** Multi-version deployments point search crawlers canonically to `/latest/` while isolating ephemeral PR previews with `noindex`, fast Stage 1 prose lint catches wording mistakes immediately, and post-E2E `docs:build` builds the final report-embedded site once before offline link verification.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Newcomers, technical writers, maintainers, and platform engineers wanting to understand the documentation system's rationale, apply it externally, or extend it internally.
> - **Reference Surface:** `blocks/docs/`, `zensical.toml`, `docs/`, `docs/.scripts/`, `copier.yml` (`docs_*`, `pages`, `roadmap`), and `.config/vale.ini`.
> - **Standards & Specifications:** [Diátaxis](https://diataxis.fr/), [Zensical Documentation](https://zensical.org/docs/setup/basics/), [Zensical Data Privacy](https://zensical.org/docs/setup/data-privacy/), [`mkdocstrings`](https://mkdocstrings.github.io/), [RFC 9309 — Robots Exclusion Protocol](https://www.rfc-editor.org/rfc/rfc9309), [`mike`](https://github.com/jimporter/mike), [`Vale`](https://docs.vale.sh/topics/.vale.ini), and [`lychee`](https://github.com/lycheeverse/lychee/releases/tag/lychee-v0.24.2).

## Why Repository Documentation Breaks at Scale

Across growing single-language and polyglot codebases, documentation setups fail along four predictable seams:

1. **Tooling churn and plugin sprawl:** Material for MkDocs entered maintenance mode ahead of its May 5, 2027 end of life ([Material for MkDocs blog](https://squidfunk.github.io/mkdocs-material/blog/)), while MkDocs 2.0 broke compatibility with classic plugin hooks. Sticking on legacy plugin stacks leaves every generated repo carrying unmaintained glue packages for navigation, API trees, alerts, and social cards.
2. **Third-party runtime dependencies create legal and supply-chain risk:** Loading fonts from remote servers triggers GDPR exposure when local bundling is available, firing analytics scripts without opt-in consent violates European privacy rules ([Zensical Analytics](https://zensical.org/docs/setup/analytics/)), and fetching unpinned runtime scripts exposes sites to domain takeovers like the June 2024 [`polyfill.io` compromise](https://sansec.io/research/polyfill-supply-chain-attack). Meanwhile, build-time asset fetchers require strict egress hygiene following path-traversal bugs such as [`GHSA-wxw8-4jgj-q85j`](https://github.com/squidfunk/mkdocs-material/releases/tag/9.8.2), and SVG converters like `CairoSVG` carried SSRF exposure ([`CVE-2023-27586`](https://www.cve.org/CVERecord?id=CVE-2023-27586)).
3. **Unstructured layouts hide answers and duplicate root policies:** Copying `CONTRIBUTING.md`, `SECURITY.md`, or `.env.example` keys into `docs/` guarantees stale copies within weeks, while mixing installation recipes, architecture rationale, and CLI flags onto one page forces both beginners and experienced maintainers to wade through noise.
4. **Unmanaged versions and expensive CI feedback pollute search and slow merges:** Publishing versioned folders under a shared domain without canonical links lets `/dev/` snapshots compete with stable docs in search engines, project-path `/robots.txt` files are ignored under [RFC 9309](https://www.rfc-editor.org/rfc/rfc9309) unless pages emit explicit `robots` meta tags, and rebuilding the full documentation site twice in CI slows feedback without checking report-embedded output.

## Architecture and Publishing Pipeline

The `docs` block connects canonical repository files (`README.md`, `.env.example`, `.github/*.md`, source docstrings, and CI stage reports) to one static build, one offline verification gate, and isolated release or preview targets on `gh-pages`:

```mermaid
flowchart LR
    src["Source docstrings .env.example root policies and CI reports"] --> lint["Stage 1 docs-quality runs docs:lint offline Vale"]
    src --> gen["docs:gen writes gitignored reference and report pages"]
    gen --> build["Post-E2E docs:build builds strict site once with hashed cache"]
    build --> e2e["DOCS_E2E_SKIP_BUILD=1 docs:test-e2e checks local links and anchors"]
    e2e --> out["Versioned mike deploy on gh-pages and noindex PR previews"]
```

Five coordinated layers separate authoring simplicity from strict machine enforcement:

| Layer | Enforcing Task / Config | Design Responsibility |
| :--- | :--- | :--- |
| **Information Architecture** | `zensical.toml`, `docs/`, `TestNav` | Organizes every site into 7 consistent top-level tabs (`Home`, `Getting started`, `Guides`, `Concepts`, `Examples`, `Reference`, `Project`) plus opt-in `Blog`. |
| **Zero-Drift Generation** | `docs:gen`, `docs/.scripts/macros.py`, `api-autonav` | Generates gitignored config/API/package/example/report pages before build, rewrites root policy links via `include_root()`, and extracts Python docstrings natively. |
| **Privacy & Telemetry** | `privacy`, `social`, `[project.extra.consent]`, `overrides/` | Bundles fonts, icons, and scripts locally during build, renders native PNG social cards, and gates GA4 on opt-in consent or uses a custom zero-SaaS hook. |
| **Versioning & Agent Surface** | `docs:deploy`, `docs:preview`, `[project.plugins.mike]`, `llmstxt` | Publishes `/latest/`, `/X.Y/`, and `/dev/` with `canonical_version = "latest"`, marks `/pr-<n>/` `noindex, nofollow`, and emits index-only `site/llms.txt` plus per-page `.md` sidecars retained across versions. |
| **Quality & Single-Build E2E** | `docs:lint`, `docs:build`, `docs:test-e2e`, `docs:links-external` | Fails PRs fast in Stage 1 on Vale prose errors, builds once post-E2E, validates all local links/anchors offline on the final `site/`, and sweeps external URLs weekly. |

## Core Design Pillars

### 1. Seven-Tab Diátaxis Architecture and Single-Source Generation

Organizing pages around [Diátaxis](https://diataxis.fr/) matches navigation directly to why someone opened the site: newcomers follow linear **Getting started** tutorials, operators follow task-focused **Guides**, evaluators read architectural **Concepts**, contributors inspect runnable **Examples**, engineers look up exact contracts in **Reference**, and governance lives cleanly under **Project** (alongside optional **Blog** posts when `docs_blog` is enabled).

To keep `Markdown` files portable across Zensical, GitHub's native renderer, AI agents, and downstream wikis without copy-paste drift:

- **Live inclusion over duplicated policies:** Macros in `docs/.scripts/macros.py` expose `include_root()` and `install_tabs()`. Policy pages embed root files (`DEVELOPING.md`, `.github/CONTRIBUTING.md`, `.github/SECURITY.md`) directly at build time while rewriting relative links cleanly between site pages and repository blobs, and `install_tabs()` emits sequential `###` headings rather than generator-specific `===` tabs.
- **Pre-build generation cleanly gitignored:** Rather than shipping custom `mkdocs-gen-files` scripts unsupported by Zensical, `docs:gen` runs before `docs:build` to aggregate `.env.example` settings, runnable examples (`examples/manifest.toml`), workspace package READMEs, Rust/API references (`rust:docs`, `web:docs`), and CI stage JSON summaries (`.reports/`) into gitignored directories.
- **Native AST API navigation & GitHub Alerts:** Python repositories use Zensical's built-in `api-autonav` and [`mkdocstrings-python`](https://mkdocstrings.github.io/python/) (`griffelib` AST analysis, `signature_crossrefs = true`, `merge_init_into_class = true`) alongside `[project.plugins.gh-admonitions]`, keeping docstrings and standard GFM alerts (`> [!NOTE]`, `> [!WARNING]`) portable across platforms.

### 2. Privacy by Default and Explicit-Consent Analytics

Documentation sites frequently introduce unexpected external network calls through fonts, client libraries, social cards, and analytics tags. The `docs` block removes passive tracking and external runtime script execution by default:

- **Local build-time asset bundling:** `[project.plugins.privacy]` downloads theme fonts, emoji assets, image gallery scripts, and Mermaid bundles during build inside `bullfrog`-audited CI jobs (caching `.cache/` by OS and content hash of `zensical.toml` and `docs/**/*.md`) so end users load assets exclusively from your origin rather than third-party CDNs. Native social-card generation avoids pulling `CairoSVG` or `Pillow` into the lockfile.
- **Consent-gated GA4 vs. custom zero-SaaS hooks:** Analytics stay disabled unless opted in (`docs_analytics = true`). Choosing `docs_analytics_provider = "google"` emits `[project.extra.consent]` (`actions = ["accept", "reject", "manage"]`) alongside the `G-*` measurement property so Zensical never initializes Google Analytics before explicit visitor consent. Choosing `docs_analytics_provider = "custom"` hides the GA4 property prompt, omits the cookie banner, sets `custom_dir = "docs/overrides"` (with `overrides/` excluded from page routing), and scaffolds a clean zero-SaaS `location$.subscribe(...)` HTML partial stub at `docs/overrides/partials/integrations/analytics/custom.html` for self-hosted Plausible, `Umami`, or first-party collectors.

### 3. Multi-Version Publishing, Canonical SEO, and Preview Hygiene

Multi-version static sites hosted on GitHub Pages under `/<repo>/` must coordinate search indexing, asset retention, and branch size cleanly:

- **Canonical release signals (`canonical_version = "latest"`):** Release builds and main pushes deploy `/latest/`, `/X.Y/`, and `/dev/` via [`mike`](https://github.com/squidfunk/mike) (using `squidfunk/mike`'s transitional Zensical fork pinned by immutable commit SHA until Zensical native versioning ships). Setting `[project.plugins.mike] canonical_version = "latest"` emits canonical link tags pointing `/dev/` and older release versions to `/latest/`, consolidating search equity without hiding `/dev/` docs from direct linkers.
- **Per-page preview `noindex` for RFC 9309 compliance:** Because crawlers ignore `robots.txt` inside project subpaths (`/my-repo/robots.txt`), `docs:preview` injects `<meta name="robots" content="noindex, nofollow">` into every HTML file under `/pr-<n>/` automatically so unmerged pull-request previews never enter search indexes, while `maintenance.yml` prunes expired previews and squashes `gh-pages` history annually.
- **Index-first agent surfaces (`llms.txt`):** Strict builds emit an index-only `site/llms.txt` plus per-page `.md` exports and `<link rel="alternate" type="text/markdown">` tags across every page (routing secondary policies and deep essays under `## Optional`) while retaining `*.md` and `llms.txt` across deployed release versions; see [AI-Native Documentation](../agents/ai-native-docs-and-llms-txt.md).

### 4. Fast Prose Linting and Single-Build E2E Verification

Splitting cheap prose checks from full HTML verification keeps local feedback fast and removes duplicate CI builds:

1. **Stage 1 fast prose lint (`docs-quality` -> `mise run docs:lint`):** Runs offline [Vale](https://docs.vale.sh/topics/.vale.ini) (`docs:prose`) in seconds across `docs/`, `README.md`, and `.github/` / root community files without booting Zensical or downloading assets, failing on errors (spelling against `.config/vale/.../accept.txt` and repeated words) while reporting style warnings cleanly.
2. **Post-E2E single build (`docs-build` -> `docs:build` -> `DOCS_E2E_SKIP_BUILD=1 mise run docs:test-e2e`):** After Stages 1–4 upload compact `report-*.json` and `coverage-*.json` summaries, `docs-build` renders `site/` **once** with `zensical build --clean --strict`, immediately runs `DOCS_E2E_SKIP_BUILD=1 mise run docs:test-e2e` (calling `lychee --offline --include-fragments` over every generated HTML page and anchor without rebuilding), and uploads the verified `site` artifact (`14d`) for preview or release jobs.
3. **Weekly external link sweep (`docs:links-external`):** Live HTTP checks run only on schedule with a dedicated `.cache/lychee-site.cache` file (`--max-cache-age 7d`), treating transient bot-wall codes (`403`, `429`) safely so upstream outages never block pull requests.

## Trade-Offs and Alternatives

| Choice Area | `docs` Block Model | Notable Alternatives | Rationale & Trade-Off |
| :--- | :--- | :--- | :--- |
| **Static Site Engine** | **Zensical (`0.1.x`)** | **Material for MkDocs (`9.8.x`)**, **Sphinx (`Furo`)**, **Astro Starlight**, **Docusaurus**, **VitePress** | Eliminates Material for MkDocs `2027-05-05` EOL risk and MkDocs 2.0 plugin breakage while retaining Material-caliber UX and Python AST integration; relies on transitional `squidfunk/mike` until native versioning lands. |
| **Generated Content** | **Explicit `docs:gen` pre-build + native `api-autonav`** | **`mkdocs-gen-files` + `literate-nav`** | Works natively inside Zensical without dynamic Python file-system plugins and keeps generation straightforward to inspect through a standard CLI command (`mise run docs:gen`). |
| **Hosting & Versioning** | **GitHub Pages + SHA-pinned `squidfunk/mike`** | **Read the Docs Addons** or unversioned `gh-pages` | Keeps previews (`/pr-<n>/`, plus `/pr-<n>/app/` for web blocks) and releases inside GitHub with zero external SaaS accounts; requires maintaining the SHA pin and annual `gh-pages` squash. |
| **Analytics Integration** | **Opt-in GA4 + consent banner, or `custom` hook** | **Always-on GA4** or unguarded third-party CDN tags | Respects European consent rules by default and supports zero-SaaS self-hosted trackers without editing templates after Copier initialization. |
| **CI Build & E2E Flow** | **Stage 1 `docs-quality` + single post-E2E `docs-build` with `SKIP_BUILD`** | **Two full builds** (Stage 2 `docs-test-int` + Post-E2E `docs-build`) | Cuts CI runner time and cache churn in half while guaranteeing offline `lychee` verifies the exact final report-embedded `site/` uploaded to GitHub Pages previews. |

> [!WARNING]
> **When to Adapt These Defaults**
> Scientific Python or C/C++ bindings heavily invested in `Intersphinx` cross-project inventories, `breathe`, or PDF/LaTeX manual exports will serve users better with **Sphinx + MyST-Parser (`Furo`)**, while pure frontend teams embedding interactive React or Svelte sandboxes should prefer **Astro Starlight** or **`Fumadocs`**. Likewise, organizations that require automatic cross-reference links to Python stdlib symbols (`Path`, `dict`) should opt `[project.plugins.mkdocstrings.handlers.python.options]` into `inventories` deliberately while updating `blocks/docs/block.toml` CI egress allowlists.

## Adopting Externally and Extending Internally

### Adopting Outside `markurtz/template`

You can adopt the same documentation hygiene cleanly in any standalone project:

1. **Organize directories around reader intent:** Create top-level sections matching [Diátaxis](https://diataxis.fr/) (`getting-started/`, `guides/`, `concepts/`, `reference/`) plus `project/` governance wrappers, giving every Markdown page YAML `title` and `description` frontmatter for search, previews, and feeds.
2. **Automate asset privacy and canonical versioning:** Enable `privacy` asset bundling, require `[project.extra.consent]` whenever external analytics run, set `canonical_version = "latest"` on multi-version deploys, and add `<meta name="robots" content="noindex, nofollow">` to ephemeral preview builds.
3. **Separate offline prose lint from single-build HTML checks:** Run Vale offline on every commit or PR, build cleanly with `--strict`, verify generated internal HTML anchors offline (`lychee --offline --include-fragments`), and keep live external URL checks on a cached weekly schedule.

### Extending Internally in `markurtz/template`

Inside generated repositories or customizations of this template, extensions plug into declarative seams:

- **Enabling optional site modules:** Set `docs_blog = true`, `docs_errors_page = true`, `roadmap = true`, or `docs_analytics = true` (`google` with consent or `custom` override stub) in Copier answers (`copier.yml`), or enable `api` / `web` / `rust` to activate deployment guides and API/TypeDoc/rustdoc generators automatically.
- **Adding curated domain terms cleanly:** Register project-specific identifiers or proper nouns in `.config/vale/styles/config/vocabularies/Project/accept.txt` (or `.jinja` in template sources) rather than disabling `docs:lint` or ignoring errors.
- **Redirecting moved published pages:** Once a site is published externally, add `old/path.md = "new/path.md"` entries to `[project.plugins.redirects] redirect_maps` in `zensical.toml` so inbound bookmarks and search links never break.

## See Also and References

- **Related architecture & tooling guides:** [Blocks, Not Forks: Declarative Composition](../architecture/blocks-and-composition.md) · [Core Quality Stack: Format, Lint, Links, and Prose](../tooling/quality-formatting-and-linting-stack.md) · [The Staged CI Pipeline and PR Gate](../workflows/ci-pipeline-and-pr-checks.md) · [Post-Merge Verification, Failure Issues and Previews](../workflows/post-merge-and-preview-workflows.md) · [The `python` Block: Packaging and Quality Gates](python.md)
- **Site references:** [Documentation Authoring Guide (`docs/guides/`)](../../guides/index.md) · [Architecture Overview](../../project/architecture.md) · [Configuration Reference](../../reference/configuration.md) · [Verbs Reference](../../reference/verbs.md)
- **External specifications & advisories:** [Zensical Releases](https://github.com/zensical/zensical/releases) · [Zensical Setup & Basics](https://zensical.org/docs/setup/basics/) · [Diátaxis Framework](https://diataxis.fr/) · [`mkdocstrings-python` Documentation](https://mkdocstrings.github.io/python/) · [`squidfunk/mike`](https://github.com/squidfunk/mike) · [`GHSA-wxw8-4jgj-q85j` Security Advisory](https://github.com/squidfunk/mkdocs-material/releases/tag/9.8.2) · [`CVE-2023-27586` (`CairoSVG`)](https://www.cve.org/CVERecord?id=CVE-2023-27586)
