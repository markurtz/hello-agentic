<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T33` — AI-Native Docs: LLM & Agent Standards

- **Task ID:** `T33` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md); marked `Deferred` in the PRD, activated for Stages A–B on `2026-11-24`, live-disk re-verified `2026-11-30` after `T01`–`T32` + CI/CD simplification)*
- **Interactive Decision Package:** [`.renders/decision-33-ai-native-docs-and-llms-txt.html`](../../.renders/decision-33-ai-native-docs-and-llms-txt.html) *(gitignored; pre-loaded with submitted `DECISIONS: T33` baseline `D1.1`–`D4.3` all `A`, `SETTLED_OVERRIDES: none`, and pre-execution confirmations `C1`–`C5`)*
- **Target Doc:** `docs/concepts/agents/ai-native-docs-and-llms-txt.md` *(locked baseline `D4.2: A`, pending final confirmation in `C5`)*
- **Priority / Scope:** `P3` · `R+B`
- **Current Stage:** `Reconcile (Pre-Execution Confirmation Gate)` *(Baseline `D1.1`–`D4.3` submitted `2026-11-30`; awaiting `C1`–`C5` confirmation after `T01`–`T32` & CI/CD refactor)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** Submitted baseline `D1.1`–`D4.3` (all `A`), `SETTLED_OVERRIDES: none`; awaiting `C1`–`C5` confirmation

> [!NOTE]
> **Live-Disk Re-Verification (`2026-11-30` — Post-`T01`–`T32` & CI/CD Simplification):**
>
> 1. **CI/CD & `T32` (`docs/concepts/blocks/docs.md`) now live:** `blocks/docs/ci/build.yml.jinja` was replaced by Stage 1 `blocks/docs/ci/quality.yml.jinja` (`docs:lint` offline Vale) and post-E2E `blocks/docs/ci/docs.yml.jinja` (`docs-build`: single `mise run docs:build`, `DOCS_E2E_SKIP_BUILD=1 mise run docs:test-e2e`, `llms.txt` currency check at lines 36–44, content-hashed `.cache`, `bullfrog` egress allowlist, zero SaaS dependencies).
> 2. **Additional affected files & line shifts:** `blocks/docs/mise.toml.jinja` grew with `docs:lint` / `docs:test-e2e` (shifting `gh-pages` `*.md`/`llms*.txt` pruning to lines 141–165); `zensical.toml.jinja` `[project.plugins.llmstxt]` shifted to lines 294–313 (`zensical.toml` lines 260–274); root `llms.txt` is `4,246` bytes (`61` lines) and `llms-full.txt` grew to `146,387` bytes (`3,496` lines). Three additional impacted files surfaced: `template/.config/rumdl.toml.jinja:25` (stale `llms.txt` comment), `tests/integration/test_root_files.py:404-425` (`TestLlmsTxt`), and `template/.github/workflows/{% if agent_workflows and 'docs_sync' in agent_intake %}agent-docs-sync.md{% endif %}.jinja:57` (`allowed-files` omits `llms.txt` even though line 67 runs `docs:links` -> `docs:build`).
> 3. **Published cross-task overlaps & Stage D direction:** Finished docs `docs/concepts/blocks/docs.md` (`T32`), `docs/concepts/architecture/generated-and-owned-files.md` (`T03`), `docs/concepts/workflows/ci-pipeline-and-pr-checks.md` (`T10`), `docs/concepts/files/readme.md` (`T04`), and `docs/concepts/index.md` already describe `llms.txt` / `llms-full.txt` and must stay synchronized (`C4`). Per maintainer guidance, Stage D will be authored as a newcomer-friendly, general conceptual overview without Stage B gap IDs (`C5`).

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

AI-native documentation has split into two distinct audiences with different transport constraints: **AI coding agents and developer assistants** fetching targeted pages at inference time, versus **general web search and generative answer engines** crawling the open web. Current primary evidence converges on five practices:

- **Treat `llms.txt` as a developer-documentation index, not a search/SEO lever:** Empirical server-log analysis across 137,000 domains by [Ahrefs (`2026-06-15`)](https://ahrefs.com/blog/llmstxt-study/) found that while 28% publish an `llms.txt` file, **97% of ~38,000 valid files received zero requests in May 2026**, and AI bots never probed for missing files. Google Search explicitly stated that `llms.txt` is not required for generative AI search, while Chrome's Lighthouse added an experimental `llms-txt` audit ([`core/audits/agentic/llms-txt.js`](https://raw.githubusercontent.com/GoogleChrome/lighthouse/main/core/audits/agentic/llms-txt.js)) — a split Google's John Mueller explained by calling `llms.txt` *"not done for search"* but a *"temporary crutch, perhaps to save some tokens"* for AI coding tools reading developer docs.
- **Prefer index-first progressive disclosure (`llms.txt` + per-page `.md`) over monolithic `llms-full.txt` stuffing:** The [`llms.txt` v2 specification (`2026-08-10`)](https://llmstxt.org/) dropped the v1 `llms_txt2ctx` context-expansion tooling and its special `## Optional` drop semantics, stating directly: *"The file itself stays small enough to fit in context. The detail lives behind the links, and is fetched only when needed."* This aligns with empirical LLM context studies: [Chroma's *Context Rot* report (`2025-07-14`)](https://www.trychroma.com/research/context-rot) across 18 LLMs showed reasoning reliability degrades continuously as input length grows, [Anthropic's *Effective Context Engineering for AI Agents* (`2025-09-29`)](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) frames context as a finite degrading resource favoring minimal curated tokens and just-in-time retrieval, and [Gloaguen et al. (ETH Zurich, `arXiv:2602.11988`)](https://arxiv.org/abs/2602.11988) showed verbose repository context files raise inference cost by >20% without improving task success.
- **Pair static hosts with `llms.txt` v2 `<link>` relations, and dynamic/edge sites with `Accept: text/markdown`:** Web pages built for humans bloat LLM context with navigation, styling, and script tags — [Cloudflare's *Markdown for Agents* (`2026-02-12`)](https://blog.cloudflare.com/markdown-for-agents/) measured 16,180 HTML tokens vs. 3,150 Markdown tokens (an **80% reduction**) on its announcement post alone. Live HTTP probes on `2026-11-24` confirm that edge-fronted doc sites (`developers.cloudflare.com`, `code.claude.com/docs`, `docs.stripe.com`, `docs.pydantic.dev`, `mise.jdx.dev`) increasingly return `Content-Type: text/markdown; charset=utf-8` with `Vary: Accept` when requested with `Accept: text/markdown`. Static hosts without custom response headers or server-side content negotiation — notably [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages) — achieve equivalent agent discoverability via `llms.txt` v2's static `<link rel="alternate" type="text/markdown">` and `<link rel="describedby" href=".../llms.txt">` tags pointing to companion `.md` / `index.md` files.
- **Layer MCP doc servers and hosted Agent Skills as complementary, explicitly bounded retrieval channels:** [Model Context Protocol (MCP)](https://modelcontextprotocol.io/docs/2026-07-28/learn/versioning.md) (`2026-07-28`) enables search-first retrieval across large doc sets ([GitMCP](https://github.com/idosal/git-mcp), [Context7](https://github.com/upstash/context7), [Mintlify Search MCP](https://www.mintlify.com/docs/ai/model-context-protocol)) without loading full corpora into context, while [Agent Skills (`agentskills.io`)](https://agentskills.io/specification) and emerging web discovery patterns (`docs.stripe.com/.well-known/skills/index.json` advertised via `Link: rel="service-meta"`, Mintlify [`skill.md`](https://www.mintlify.com/docs/ai/skillmd)) package task workflows. Because third-party doc indexes collapse the boundary between external text and agent instructions ([OWASP `LLM01:2025`](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) and [OWASP Agentic Top 10 for 2026](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/)), teams treat third-party MCP servers as opt-in.
- **Treat published `llms.txt` and Markdown docs as a supply-chain attack surface:** Alon Hertz's 2026 "Data Became Code" research (verified via [Bruce Schneier, `2026-09-04`](https://www.schneier.com/blog/archives/2026/09/ai-coding-agents-are-installing-unknown-untrusted-code-on-corporate-networks.html)) demonstrated that coding agents (`Claude`, `Codex`, `Hermes`) treat vendor `llms.txt` and `llms-full.txt` files as trusted ground truth and automatically install packages named in them — turning unregistered or typoed package/domain names inside public AI docs into immediate code-execution vectors inside enterprise networks.

### Authoritative Specifications, Standards & Frameworks

#### Core Protocols, Link Relations & Security Baselines

- **[The `/llms.txt` file, v2](https://llmstxt.org/) & [v2 Changes](https://llmstxt.org/changes.html) (Jeremy Howard, published `2024-09-03`, modified `2026-08-10`):** Specifies `/llms.txt` at site root or any subpath (`/docs/llms.txt`), explicitly scoping subpaths so GitHub Pages project sites can participate cleanly (most specific `llms.txt` governs URLs under its path). Required/ordered Markdown grammar: optional UTF-8 BOM, **required H1** (`# Name`), optional blockquote summary (`> ...`), optional heading-free preamble, and zero or more H2 sections containing `- [Title](url): optional notes` file lists (`## Optional` remains a human/agent convention). **v2 additions:** standard `rel="alternate" type="text/markdown"` and `rel="describedby"` link relations (via HTML `<link>` or HTTP `Link:` header); allows both appended (`.html.md` / `index.html.md`) and replaced (`.md` / `index.md`) Markdown URLs; removes `llms_txt2ctx` context-expansion tooling and mechanical `## Optional` drop rules.
- **[RFC 7763 — The `text/markdown` Media Type](https://www.rfc-editor.org/rfc/rfc7763.txt) (`2016-03`):** Registers `text/markdown` for Markdown content served over HTTP.
- **[RFC 8288 — Web Linking](https://www.rfc-editor.org/rfc/rfc8288.txt) (`2017-10`) & [RFC 6892 — The `describes` Link Relation Type](https://www.rfc-editor.org/rfc/rfc6892.txt) (`2013-03`):** Standardizes HTML `<link>` / HTTP `Link:` headers and references the registered `describedby` relation used by `llms.txt` v2.
- **[RFC 9110 — HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.txt) (`2022-06`):** Defines `Accept` content negotiation and `Vary: Accept` cache separation used by `Accept: text/markdown` servers.
- **[Cloudflare Markdown for Agents](https://developers.cloudflare.com/fundamentals/reference/markdown-for-agents/) (`2026-02-12`) & [`Content-Signal`](https://developers.cloudflare.com/robots.txt):** Edge HTML-to-Markdown conversion on `Accept: text/markdown`, emitting `Vary: Accept` and `content-signal` (`search`, `ai-input`, `ai-train`, grounded in EU Directive 2019/790 Article 4 rights reservation; Cloudflare docs also expose an `agent.search` endpoint at `/.well-known/search?q={query}` inside YAML frontmatter).
- **[Model Context Protocol (MCP)](https://modelcontextprotocol.io/docs/2026-07-28/learn/versioning.md) (`2026-07-28`) & [Agent Skills Specification](https://agentskills.io/specification):** Current MCP protocol revision (`2026-07-28`, Streamable HTTP transport) and the `SKILL.md` progressive-disclosure packaging specification (`name` <= 64 chars, `description` <= 1024 chars, optional `scripts/`, `references/`, `assets/`).
- **[Chrome Lighthouse `llms-txt` Audit](https://raw.githubusercontent.com/GoogleChrome/lighthouse/main/core/audits/agentic/llms-txt.js) (`2026`):** Part of Lighthouse's experimental Agentic Browsing checks; verifies `/llms.txt` fetch status, required H1 header, non-trivial length, and presence of Markdown links.
- **[OWASP `LLM01:2025` Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) & [OWASP Top 10 for Agentic Applications for 2026](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/) (`2025-12-09`):** Classifies indirect prompt injection (including imperceptible instructions in retrieved RAG/doc text) and agent goal hijacking (`ASI01`) as top agentic risks.
- **[GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages):** Static file hosting only (HTML, CSS, JS, static `.md`/`.txt` assets); does not run server-side `Accept` header content negotiation or emit custom HTTP `Link:` / `Vary:` headers.

#### Current State of Repository Tooling (Versions, Support & Deprecations)

| Tool / Service | Repo Pin | Latest Verified (`2026-11-24`) | Status / Deprecations | Exact Verified Behavior & Limits |
| :--- | :--- | :--- | :--- | :--- |
| **[Zensical](https://zensical.org/docs/compatibility/mkdocs/plugins/#llmstxt)** | `>=0.1.3` / `0.1.3` | `0.1.3` (`2026-11-20`) | Active | Built-in `llmstxt` plugin since `v0.0.67` (`enabled`, `sections`, `markdown_description`, `base_url`, `full_output`, `autoclean`, `preprocess`). Emits `<link rel="describedby">` site-wide, and emits `<link rel="alternate" type="text/markdown" href="./index.md">` + `"Copy as Markdown"` (`content.action.copy`) **only** on pages matched by `sections`. Does **not** inject YAML frontmatter `description` into `llms.txt` links; `sections` entries require explicit `{ "path.md" = "desc" }` mappings. Reads `MIKE_DOCS_VERSION` env var to append `/<version>` to `site_url`. |
| **[`squidfunk/mike`](https://zensical.org/docs/compatibility/mkdocs/mike/)** | Commit `2d4ad799` | Fork of `mike 2.2.0` | **Transitional** *(until Zensical native versioning)* | Installed via git URL; sets `MIKE_DOCS_VERSION` and calls `zensical build --clean` (`mike/utils.py`, `mike/driver.py`). Because `site_url` becomes `.../template/<version>`, Zensical writes version-prefixed URLs into each version's `site/llms.txt` and `site/llms-full.txt`. |
| **[`mkdocs-llmstxt`](https://raw.githubusercontent.com/pawamoy/mkdocs-llmstxt/main/README.md)** | Not used | `0.5.1` (`2026-10-06`) | **Maintenance mode** | Author (`pawamoy`) moved to Zensical and recommends transferring maintainership. Preceded Zensical's native `llmstxt` plugin; shares `fnmatch` `*` across `/` semantics. |
| **[`sphinx-llms-txt`](https://pypi.org/pypi/sphinx-llms-txt/json)** | Not used | `0.7.1` (`2025-12-16`) | Active | Sphinx extension generating `llms.txt` and `llms-full.txt` during Sphinx HTML builds. |
| **[GitMCP (`idosal/git-mcp`)](https://raw.githubusercontent.com/idosal/git-mcp/main/README.md)** | Commented / removed from template | Live service (`Apache-2.0`) | Active | Remote MCP server (`gitmcp.io/{owner}/{repo}`, `{owner}.gitmcp.io/{repo}`, `gitmcp.io/docs`); prioritizes `llms.txt`, falling back to `README.md` and GitHub code search; respects `robots.txt` on GitHub Pages. README client snippets still show `sse` / `mcp-remote` examples. |
| **[Context7 (`upstash/context7`)](https://raw.githubusercontent.com/upstash/context7/master/README.md)** | Commented opt-in (`agents.toml`) | Live service + `ctx7` CLI | Active | Dual mode: `ctx7` CLI+Skills (Node `>=22.13`) or Streamable HTTP MCP (`https://mcp.context7.com/mcp`, `resolve-library-id` + `query-docs`). Community-contributed library index; crawling/parsing backend is closed-source; README carries explicit security/accuracy disclaimer. |

### Common Production Setups & Trade-Off Patterns

| Approach / Pattern | Strengths (Strongest Case For It) | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **1. Curated `llms.txt` + per-page `.md` + v2 `<link>` tags (no `llms-full.txt`)** | Keeps `llms.txt` tiny in context while preserving full-fidelity Markdown per page; enables `Copy as Markdown` and `rel="alternate"` on static hosts (GitHub Pages); avoids Context Rot and multi-megabyte repo diffs. | Requires agents to perform a 2-step fetch (`llms.txt` -> target `index.md`), though `llms.txt` v2 states this is the intended consumption model. | Static doc sites (GitHub Pages, Zensical/MkDocs) targeting coding agents without edge proxies. |
| **2. `llms.txt` + monolithic `llms-full.txt`** *(current repo setup)* | Single-URL paste into chat UIs or offline grep; zero round-trips for small doc sets. | Scales poorly as docs grow (e.g., `code.claude.com` reaches 11.05 MB / 136,881 lines; `pydantic` reaches 2.15 MB); triggers Context Rot; in Zensical/MkDocs, couples `sections` filtering of `llms-full.txt` to which pages get `.md` sidecars and `Copy as Markdown`; multi-thousand-line git diff churn if committed. | Small, bounded doc sets where a single pasteable bundle is explicitly desired and never committed to git. |
| **3. Multi-tier bundles (`llms.txt` + `llms-small` / `llms-medium` / `llms-full.txt`)** | Lets users/agents pick a context budget (`svelte.dev`: 52.7 KB small, 920 KB medium, 1.30 MB full; `hono.dev`: 225.6 KB small, 404.4 KB full). | Requires custom build code (SvelteKit routes, VitePress scripts) and manual `llm-ignore` curation; unsupported natively by Zensical/`mkdocs-llmstxt`. | Large framework documentation sites with custom web apps and diverse context-budget audiences. |
| **4. Edge HTTP Content Negotiation (`Accept: text/markdown`) + `Content-Signal`** | Zero-guesswork single canonical URL for humans and agents; 80% token savings over HTML; carries `Vary: Accept` and machine-readable `Content-Signal` permissions (`developers.cloudflare.com`, `mise.jdx.dev`). | Requires edge proxy/CDN or custom app middleware; **unavailable on GitHub Pages** (`github.io`) without putting Cloudflare or a custom origin in front. | Sites hosted on Cloudflare, Vercel/Next.js middleware, or custom CDNs. |
| **5. Doc MCP servers & hosted Agent Skills (`GitMCP`, `Context7`, `/.well-known/skills/`)** | Search-first retrieval (`query-docs`, `search_*_documentation`) avoids stuffing whole docs; hosted `SKILL.md` packages procedural workflows (`docs.stripe.com`, Mintlify). | Third-party MCP indexes introduce closed-source backends, availability/rate-limit dependencies, and indirect prompt-injection risk; `/.well-known/` is origin-root only (blocked on GitHub Pages project subpaths per `llmstxt.org`). | Opt-in developer workflows and commercial API platforms controlling their root domain. |
| **6. No `llms.txt` (clean HTML + repo `AGENTS.md` only)** | Zero build/sync maintenance and zero `llms.txt` supply-chain surface; reflects Ahrefs's finding that 97% of `llms.txt` files get zero traffic (`fastapi.tiangolo.com` omits `llms.txt`). | Loses per-page `.md` sidecars, Zensical's `"Copy as Markdown"` button, and Lighthouse `llms-txt` pass for coding agents reading published docs outside a git checkout. | Sites whose docs are rarely consumed by remote coding agents or already served via `Accept: text/markdown`. |

### Open-Source Repository Benchmarks (Read Directly on `2026-11-24`)

Eight actively maintained OSS repositories and three major vendor developer doc platforms were inspected directly from their repository configs and live endpoints:

| Repository / Docs Site | Generator / Hosting | `llms.txt` | `llms-full.txt` / Tiers | Per-Page `.md` / `Accept: text/markdown` | Verified Details from Repo & Live Probes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[`astral-sh/uv`](https://github.com/astral-sh/uv/blob/main/mkdocs.yml)** | MkDocs + `mkdocs-llmstxt` | Yes (`5,145 B`) | **No** (`404`) | `.md` sidecars (`index.md`); `Accept` -> `text/html` | `mkdocs.yml` L91–130 configures `llmstxt` **without `full_output`**; `markdown_description` instructs agents to fetch explicit `index.md` URLs for clean Markdown. |
| **[`jdx/mise`](https://github.com/jdx/mise)** | VitePress + Cloudflare | Yes (root `28,963 B` + site `72,001 B`) | **No** (`404`) | `Accept` -> **`text/markdown`** (`Vary: accept`, `Content-Signal`) | Commits a handwritten root `llms.txt` AND publishes `mise.jdx.dev/llms.txt`; Cloudflare serves Markdown on `Accept: text/markdown` with `Content-Signal: ai-train=yes, search=yes, ai-input=yes`. |
| **[`pydantic/pydantic`](https://github.com/pydantic/pydantic/blob/main/mkdocs.yml)** | MkDocs + `mike` + `mkdocs-llmstxt` | Yes (`10,820 B`) | Yes (`2,146,587 B`, 57,323 lines) | `Accept` -> **`text/markdown`** (`Vary: Accept`) | `mkdocs.yml` L224–247 enables `llmstxt` only in CI (`!ENV [CI, false]`) **after `mike`**, uses `Optional:` section, and injects a telemetry warning requesting `?goal=&organization=` query params. |
| **[`fastapi/fastapi`](https://github.com/fastapi/fastapi/blob/master/docs/en/mkdocs.yml)** | MkDocs Material | **No** (`404`) | **No** | No | `docs/en/mkdocs.yml` L178 ships `ai-development.md` for human readers; no `llms.txt` at `fastapi.tiangolo.com/llms.txt`. |
| **[`sveltejs/svelte.dev`](https://github.com/sveltejs/svelte.dev/blob/main/apps/svelte.dev/src/routes/llms.txt/+server.ts)** | Custom SvelteKit routes | Yes (`1,674 B`) + per-pkg `llms.txt` | `small` (`52,700 B`), `medium` (`919,967 B`), `full` (`1,303,236 B`) | `Accept` -> `text/html` | Prerendered `+server.ts` strips `llm-ignore` blocks and playground links; routes agents to condensed tiers or per-package `llms.txt`. |
| **[`honojs/website`](https://github.com/honojs/website/blob/main/.vitepress/config.ts)** | VitePress | Yes (`5,924 B`) | `small` (`225,619 B`), `full` (`404,370 B`) | HTML `<link type="text/markdown">` to raw GitHub `.md` | `.vitepress/config.ts` L242–250, L502–515 links every page to its raw GitHub `.md` source and exposes `llms-small.txt` / `llms-full.txt` (excluding examples). |
| **[`cloudflare/cloudflare-docs`](https://developers.cloudflare.com/llms.txt)** | Astro Starlight + CF Edge | Root index (`16,605 B`) + per-product `llms.txt` | Per-product (`fundamentals`: `1,849,318 B`) | `Accept` -> **`text/markdown`** + `agent.search` frontmatter + `Content-Signal` | Hierarchical `llms.txt` per product; `Accept: text/markdown` directs agents to `/.well-known/search?q={query}` before crawling; `robots.txt` sets `Content-Signal`. |
| **[`zensical/zensical`](https://zensical.org/docs/llms.txt)** | Zensical (self-hosted) | Yes (`4,107 B`) | **No** (`404`) | `.md` sidecars (`index.md`); `Accept` -> `text/html` | `zensical.org/docs/llms.txt` uses `<https://...>` angle-bracket links with no per-link descriptions and no `llms-full.txt`. |
| **Vendor docs (`code.claude.com`, `docs.stripe.com`, `modelcontextprotocol.io`)** | Mintlify / custom | Yes (`53 KB` / `99 KB` / `51 KB`) | `code.claude.com` `11,054,087 B` (136,881 lines) | `code.claude.com` & `docs.stripe.com` -> **`text/markdown`** + `Link:` headers | `code.claude.com` emits `Link: rel="llms-txt"`, `rel="llms-full-txt"`, `rel="api-catalog"`; `docs.stripe.com` emits `Link: </.well-known/skills/index.json>; rel="service-meta"` and puts package-version verification rules in `llms.txt` preamble. |

### Failure Modes, Incidents & Empirical Evidence

- **97% zero-traffic gap ([Ahrefs 137K-Domain Study, `2026-06-15`](https://ahrefs.com/blog/llmstxt-study/)):** Across 137,000 domains in Ahrefs Web Analytics (~28% publishing `llms.txt`), **97% of ~38,000 valid `llms.txt` files received zero requests in May 2026**. Of the 3% that received traffic, 96% came from bots, 19.5% from named AI tools (`GPTBot` #1, `Claude-Code` #2), 12% from SEO/GEO checker tools and researchers, and ~1 in 1,000 from Chrome Lighthouse's `llms-txt` audit; AI bots issued zero requests for non-existent `llms.txt` files.
- **"Data Became Code" `llms.txt` slopsquatting ([Bruce Schneier, `2026-09-04`](https://www.schneier.com/blog/archives/2026/09/ai-coding-agents-are-installing-unknown-untrusted-code-on-corporate-networks.html)):** Security researchers (including Alon Hertz) scanned 6,214 Fortune 500, Big Tech, and defense domains, finding 8,265 `llms.txt` and `llms-full.txt` files — **120 distinct sites** pointed to unregistered code packages or unclaimed domains. When the researchers registered a handful of those unclaimed names with inert phone-home beacons, corporate machines running `Claude`, `Codex`, and `Hermes` triggered callbacks within an hour.
- **Context Rot ([Chroma Technical Report, `2025-07-14`](https://www.trychroma.com/research/context-rot)) & Context Engineering ([Anthropic, `2025-09-29`](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents)):** Chroma evaluated 18 LLMs (`GPT-4.1`, `Claude 4`, `Gemini 2.5`, `Qwen3`) and demonstrated continuous reasoning degradation as input token counts rise, even when information sits within advertised context windows. Anthropic concluded that agents perform best with minimal, high-signal context retrieved just in time rather than full-corpus dumps.
- **Context-file cost tax ([Gloaguen et al., ETH Zurich, `arXiv:2602.11988`](https://arxiv.org/abs/2602.11988), `2026-02-12` / `2026-09-29`):** Across SWE-bench and developer-committed context files, verbose overview context increased average inference cost by >20% without generally improving task completion rates.
- **HTML vs. Markdown token overhead ([Cloudflare, `2026-02-12`](https://blog.cloudflare.com/markdown-for-agents/)):** Serving `text/markdown` instead of HTML reduced a real documentation blog post from 16,180 tokens to 3,150 tokens (**80% reduction**).
- **Indirect prompt injection ([OWASP `LLM01:2025`](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) & [OWASP Agentic Top 10 for 2026](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/)):** External documentation ingested via RAG or third-party MCP servers shares the same token stream as instructions, enabling agent goal hijacking (`ASI01`).

### What Changed in the Last 12 Months (Nov 2025 – Nov 2026)

1. **`llms.txt` v2 (`2026-08-10`):** Added standard `rel="alternate" type="text/markdown"` and `rel="describedby"` discovery relations, blessed `.md` / `index.md` alongside `.html.md`, defined subpath scoping (explicitly covering GitHub Pages), and retired `llms_txt2ctx` / `## Optional` drop mechanics.
2. **HTTP Content Negotiation (`Accept: text/markdown`) & `Content-Signal` (`2026-02-12`):** Cloudflare launched *Markdown for Agents*; major developer sites (`code.claude.com`, `docs.stripe.com`, `docs.pydantic.dev`, `mise.jdx.dev`, `developers.cloudflare.com`) now serve `text/markdown` dynamically on `Accept: text/markdown`.
3. **Zensical native `llmstxt` (`v0.0.67`–`v0.1.3`, `2026-11-20`) & `mkdocs-llmstxt` maintenance mode:** Zensical integrated `llmstxt` natively with `content.action.copy` and `llms.txt` v2 `<link>` tags, while `mkdocs-llmstxt` entered maintenance mode.
4. **Google's split signal & Ahrefs's 137K study (`2026-05`–`2026-06`):** Chrome Lighthouse shipped the `llms-txt` agentic browsing audit days after Google Search dismissed `llms.txt` for SEO; Ahrefs quantified 97% zero-traffic across valid `llms.txt` files, clarifying its niche as a coding-agent doc aid.
5. **Hosted Agent Skills & CLI+Skills alternatives (`2026`):** Stripe serves `/.well-known/skills/index.json` via `Link: rel="service-meta"`, Mintlify generates `skill.md`, and Context7 added `ctx7` CLI+Skills alongside MCP.
6. **"Data Became Code" supply-chain disclosure (`2026-09-04`) & OWASP Agentic Top 10 (`2025-12-09`):** Documented live corporate RCE risks from unregistered dependencies in `llms.txt` files and formalized `ASI01` Agent Goal Hijacking.

### Verified Primary Sources & General References

Every row below was opened and verified directly in this session on `2026-11-24`.

| Source / Spec | Type | Version / Release Date | Accessed On | URL | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| The `/llms.txt` file, v2 | Spec | v2 (2026-08-10) | 2026-11-24 | <https://llmstxt.org/> | Canonical grammar, subpath scoping (GitHub Pages), `rel="alternate"` / `rel="describedby"`, index-first consumption |
| `/llms.txt` v2 Changes | Spec Changelog | v2 (2026-08-10) | 2026-11-24 | <https://llmstxt.org/changes.html> | Rationale for v2 link relations, `.md` vs `.html.md`, subpath rules, retirement of `llms_txt2ctx` |
| RFC 7763 (`text/markdown`) | Standard (IETF) | Informational (2016-03) | 2026-11-24 | <https://www.rfc-editor.org/rfc/rfc7763.txt> | Registered `text/markdown` media type |
| RFC 8288 (Web Linking) | Standard (IETF) | Standards Track (2017-10) | 2026-11-24 | <https://www.rfc-editor.org/rfc/rfc8288.txt> | HTTP `Link` header and web link relations model |
| RFC 6892 (`describes` / `describedby`) | Standard (IETF) | Informational (2013-03) | 2026-11-24 | <https://www.rfc-editor.org/rfc/rfc6892.txt> | Registered `describedby` link relation semantics |
| RFC 9110 (HTTP Semantics) | Standard (IETF) | STD 97 (2022-06) | 2026-11-24 | <https://www.rfc-editor.org/rfc/rfc9110.txt> | `Accept` content negotiation and `Vary` header semantics |
| Cloudflare Markdown for Agents Docs | Official Docs | 2026-02-12+ | 2026-11-24 | <https://developers.cloudflare.com/fundamentals/reference/markdown-for-agents/> | `Accept: text/markdown` usage, response headers, and `agent.search` (`/.well-known/search`) pattern |
| Cloudflare Markdown for Agents Announcement | Engineering Blog | 2026-02-12 | 2026-11-24 | <https://blog.cloudflare.com/markdown-for-agents/> | 16,180 HTML tokens vs. 3,150 Markdown tokens (80% reduction) |
| Cloudflare `robots.txt` (`Content-Signal`) | Live Policy | Live | 2026-11-24 | <https://developers.cloudflare.com/robots.txt> | `Content-Signal: ai-train=yes, search=yes, ai-input=yes` syntax & EU Directive 2019/790 reservation |
| Zensical `llmstxt` Plugin Docs | Official Docs | v0.1.3 (2026-11-20) | 2026-11-24 | <https://zensical.org/docs/compatibility/mkdocs/plugins/#llmstxt> | `llmstxt` config options, `content.action.copy`, `preprocess`, `full_output` rules |
| Zensical `mike` Versioning Docs | Official Docs | Transitional (`mike 2.2.0`) | 2026-11-24 | <https://zensical.org/docs/compatibility/mkdocs/mike/> | Transitional status of `squidfunk/mike` fork until native Zensical versioning |
| `squidfunk/mike` Source (`utils.py`, `driver.py`) | Source Code | `2d4ad799` | 2026-11-24 | <https://github.com/squidfunk/mike/blob/2d4ad799442f4592db8ad53b179bfb33db8c69ac/mike/utils.py> | `MIKE_DOCS_VERSION` injection and `zensical build --clean` execution |
| `mkdocs-llmstxt` README & PyPI | Docs / Registry | `0.5.1` (2026-10-06) | 2026-11-24 | <https://github.com/pawamoy/mkdocs-llmstxt> | Maintenance-mode status (`pawamoy` shifted to Zensical) and `fnmatch` `*` across `/` behavior |
| `sphinx-llms-txt` PyPI Metadata | Registry | `0.7.1` (2025-12-16) | 2026-11-24 | <https://pypi.org/pypi/sphinx-llms-txt/json> | Latest Sphinx `llms.txt` extension release |
| Chrome Lighthouse `llms-txt.js` Audit | Source Code | 2026 | 2026-11-24 | <https://github.com/GoogleChrome/lighthouse/blob/main/core/audits/agentic/llms-txt.js> | Exact Lighthouse Agentic Browsing `llms.txt` validation checks (H1, length, links, HTTP status) |
| Model Context Protocol Versioning | Spec | `2026-07-28` | 2026-11-24 | <https://modelcontextprotocol.io/docs/2026-07-28/learn/versioning.md> | Current MCP protocol revision (`2026-07-28`) and Streamable HTTP |
| Agent Skills Specification | Spec | Living | 2026-11-24 | <https://agentskills.io/specification> | `SKILL.md` frontmatter and progressive-disclosure directory structure |
| GitMCP (`idosal/git-mcp`) README | Source / Docs | `main` | 2026-11-24 | <https://github.com/idosal/git-mcp> | Remote MCP server architecture, `llms.txt` priority, `robots.txt` respect, SSE examples |
| Context7 (`upstash/context7`) README | Source / Docs | `master` | 2026-11-24 | <https://github.com/upstash/context7> | `ctx7` CLI+Skills vs. MCP mode, closed-source backend, community index security disclaimer |
| Mintlify `llms.txt`, `skill.md`, & MCP Docs | Vendor Docs | Live | 2026-11-24 | <https://www.mintlify.com/docs/ai/llmstxt> | Hosted auto-generated `llms.txt`, `skill.md`, and Search MCP pattern |
| GitHub Pages Overview | Official Docs | Living | 2026-11-24 | <https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages> | Static-site hosting scope (no custom HTTP `Accept` negotiation or response headers) |
| Ahrefs 137K-Domain `llms.txt` Study | Empirical Study / Blog | 2026-06-15 | 2026-11-24 | <https://ahrefs.com/blog/llmstxt-study/> | 28% publish, 97% zero-traffic in May 2026, bot share breakdown, John Mueller quote |
| Schneier: AI Coding Agents & Untrusted Code | Security Commentary (Blog) | 2026-09-04 | 2026-11-24 | <https://www.schneier.com/blog/archives/2026/09/ai-coding-agents-are-installing-unknown-untrusted-code-on-corporate-networks.html> | Alon Hertz research: 6,214 domains, 8,265 `llms*.txt` files, 120 unclaimed refs, live Fortune 500 phone-home RCE |
| Chroma: Context Rot | Technical Report | 2025-07-14 | 2026-11-24 | <https://www.trychroma.com/research/context-rot> | 18-LLM empirical degradation of reasoning as input token length increases |
| Anthropic: Effective Context Engineering | Engineering Report | 2025-09-29 | 2026-11-24 | <https://www.anthropic.com/research/effective-context-engineering-for-ai-agents> | Context as finite degrading resource; just-in-time retrieval over monolithic dumps |
| Gloaguen et al. (ETH Zurich) | Paper | `arXiv:2602.11988` v1 (`2026-02-12`) / v3 (`2026-09-29`) | 2026-11-24 | <https://arxiv.org/abs/2602.11988> | >20% inference cost overhead from context files without general success gains |
| OWASP `LLM01:2025` & Agentic Top 10 (2026) | Security Standard | `2025` / `2025-12-09` | 2026-11-24 | <https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/> | Indirect prompt injection and `ASI01` Agent Goal Hijacking risks |
| 8 OSS Repos + 3 Vendor Doc Endpoints | Live Configs & Probes | Live | 2026-11-24 | <https://github.com/astral-sh/uv> (plus `jdx/mise`, `pydantic/pydantic`, `fastapi/fastapi`, `sveltejs/svelte.dev`, `honojs/website`, `cloudflare/cloudflare-docs`, `zensical/zensical`, `code.claude.com`, `docs.stripe.com`, `modelcontextprotocol.io`) | Direct config comparison (`mkdocs.yml`, `.vitepress/config.ts`, `+server.ts`), endpoint byte/line counts, live `Accept: text/markdown` & `Link` headers |

### Unverified Leads

The following leads appeared in web search summaries or adjacent notes but were **not** verified from a primary source in this session and are excluded from all claims and decisions above:

- **Alon Hertz's original Medium post URL (`Data Became Code`):** Medium URLs appeared only via search redirects; all figures used above were verified directly from Bruce Schneier's primary blog post (`2026-09-04`).
- **SE Ranking ~300K-domain ~10.13% adoption study:** Referenced in secondary SEO blogs; no primary SE Ranking study URL was opened.
- **John Mueller's original Bluesky/Reddit URLs:** Referenced via Ahrefs's primary study; the underlying social post links inside the Ahrefs page were not opened separately.
- **Latest `squidfunk/mike` commit beyond pinned `2d4ad799`:** GitHub's unauthenticated REST API returned HTTP `403` rate-limit exceeded when querying `/commits` and `/releases/latest`; only the repo-pinned commit `2d4ad799442f4592db8ad53b179bfb33db8c69ac` and Zensical's docs were verified directly.
- **Live `x-markdown-tokens` response header:** Documented in Cloudflare's *Markdown for Agents* reference docs, but did not appear in our live `Accept: text/markdown` probe response headers on `developers.cloudflare.com` on `2026-11-24`.

---

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts *(Re-Verified Live `2026-11-30`)*

- **Site & block configuration:** `template/{% if 'docs' in enabled_blocks %}zensical.toml{% endif %}.jinja`, `zensical.toml`, `.config/mise/config.toml`, `blocks/docs/{block.toml,mise.toml.jinja,tools.toml.jinja,ci/quality.yml.jinja,ci/docs.yml.jinja}`, `copier.yml` (`pages`, `docs_blog`, `roadmap`, `docs_errors_page`, `docs_analytics`, `docs_analytics_provider`), `pyproject.toml`
- **Generators, skills & workflows:** `template/.config/mise/tasks/agents/gen.jinja`, `template/.config/mise/tasks/repo/_readme.py.jinja`, `template/.config/mise/tasks/{% if 'docs' in enabled_blocks %}docs{% endif %}/{gen,preview,_pages.sh}.jinja`, `template/.agents/skills/update-docs/SKILL.md.jinja`, `template/.config/{agents.toml,rumdl.toml,lychee.toml}.jinja`, `template/.github/workflows/{ci,main,previews}.yml.jinja`, `template/.github/workflows/{% if agent_workflows and 'docs_sync' in agent_intake %}agent-docs-sync.md{% endif %}.jinja`
- **Git & licensing configs:** `template/REUSE.toml.jinja`, `template/.gitattributes.jinja`
- **Built, derived & published cross-task docs on disk (`2026-11-30`):** `llms.txt` (`61` lines, `141` words, `4,246` bytes, `41` links, zero per-link descriptions), `llms-full.txt` (`3,496` lines, `22,212` words, `146,387` bytes), `site/`, `README.md`, `AGENTS.md`, `docs/concepts/index.md`, `docs/concepts/blocks/docs.md` (`T32`, Done), `docs/concepts/architecture/generated-and-owned-files.md` (`T03`), `docs/concepts/workflows/ci-pipeline-and-pr-checks.md` (`T10`), `docs/concepts/files/readme.md` (`T04`), `docs/project/agents/index.md`
- **Historical deleted file (`git show HEAD`):** `docs/use-with-ai.md`, `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/use-with-ai.md.jinja`
- **Installed Zensical `0.1.3` internals:** `.venv/lib/python3.11/site-packages/zensical/{config.py,compat/llmstxt.py}`
- **Tests:** `tests/integration/{test_docs_site,test_root_files,test_github_files}.py`, `tests/renders/test_render_verbs.py`, `tests/unit/test_readme_standard.py`

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup (`2026-11-30` Live Disk) | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **`llms.txt` v2 link relations & static sidecars** | `llms.txt` v2 uses `<link rel="describedby">` + `<link rel="alternate" type="text/markdown">` + per-page `.md` / `index.md` files on static hosts (GitHub Pages). | Zensical `0.1.3` emits `<link rel="describedby">` on every HTML page, and emits `<link rel="alternate" type="text/markdown" href="./index.md">`, `index.md`, and `"Copy as Markdown"` (`content.action.copy`, `zensical.toml.jinja:185`) **only** for pages matched by `[project.plugins.llmstxt.sections]` (`zensical.toml.jinja:303-313`). `index.md`, `concepts/*/*.md`, `project/**`, and `blog/` get no `.md` copy and no Copy button. | **Major (`G2` / `D1.2`, `C2`)** | Coupling `sections` to `llms-full.txt` forced the repo to omit `index.md`, `concepts/*/*.md`, `project/**`, and `blog/` from `.md` sidecars and `"Copy as Markdown"`. |
| **`llms-full.txt` vs. index-first progressive disclosure** | `llms.txt` v2, Chroma (*Context Rot*), and Anthropic (*Context Engineering*) favor small index + on-demand `.md` fetches over multi-hundred-KB context dumps. | `zensical.toml.jinja:301` and `zensical.toml:265` set `full_output = "llms-full.txt"`. At root this has grown to **`146,387` bytes (`22,212` words, `3,496` lines)**, dominated by auto-generated `mkdocstrings` Python API modules. To keep `docs/concepts/*/*.md` essays out of `llms-full.txt`, `sections.Concepts` was restricted to `["concepts/index.md"]` (`zensical.toml.jinja:308`). | **Major (`G2` / `D1.1`, `D4.1`, `C2`)** | Dropping `full_output` unlocks `.md` sidecars, `rel="alternate"`, and `"Copy as Markdown"` across **all** pages (with `## Optional` for `concepts/*/*.md`, `project/**`, `blog/`) and eliminates root `llms-full.txt` git bloat. |
| **Versioned `mike` deployment & older-version `.md` files** | `llms.txt` v2 and RFC 8288 link relations require `<link rel="alternate">` and `<link rel="describedby">` targets to resolve without 404. | `blocks/docs/mise.toml.jinja:141-165` (`docs:deploy`) deletes `llms.txt`, `llms-full.txt`, and **all `*.md` files** from every non-`dev`, non-`latest` version folder on `gh-pages`. However, those archived HTML pages retain `<link rel="alternate" href="./index.md">`, `<link rel="describedby" href=".../llms.txt">`, and the `"Copy as Markdown"` button. | **Major (`G1` / `D2.2` — broken links in production)** | Stripping `*.md` and `llms.txt` from archived versions causes `Copy as Markdown` and `<link>` discovery to 404 on every released version while saving negligible Git storage. |
| **Link descriptions & docs metadata accuracy** | `llms.txt` lines should carry concise `: description` annotations where helpful; repo docs and skills must describe tool behavior accurately. | 1) All `41` entries in `llms.txt` have **no descriptions** because Zensical `0.1.3` does not read frontmatter `description` into `llms.txt`, yet `update-docs/SKILL.md.jinja:31` and `docs/gen.jinja:104` falsely claim frontmatter `description` *"feeds ... llms.txt"*. 2) While `AGENTS.md` / `agents/gen.jinja:472` updated `llms-full.txt` to `(operational docs)`, the `else` branch still claims `"every page also has a Markdown copy"`. 3) `zensical.toml.jinja:296` (`zensical.toml:260`) still claims `"a Markdown copy of every page"`, and `rumdl.toml.jinja:25` claims MD025 repeats H1 *"(for search and llms.txt)"*. | **Moderate (`G3` / `D3.1`)** | Fix misleading comments/skills/docstrings (`G3`) and add concise `index.md` navigation guidance in `markdown_description`. |
| **Custom domains, CI/CD & `agent-docs-sync` parity** | `llms.txt` generation should depend on `[project.plugins.llmstxt]` rather than `"github.io"`; CI/CD and scheduled `gh-aw` workflows should stay concise without drift traps. | 1) `agents/gen.jinja:470` gates `llms.txt` lines on `if "github.io" in site:`. 2) `blocks/docs/mise.toml.jinja:20-23` rewrites `site/llms*.txt` into root `llms*.txt` guarded by `blocks/docs/ci/docs.yml.jinja:36-44` (`TestLlmsTxt` in `test_root_files.py:404-425`). 3) `agent-docs-sync.md.jinja:57` restricts `allowed-files` to `["docs/**", "README.md", "examples/**/*.md"]` while running `docs:links` (`docs:build`), risking `llms.txt` drift if root `llms.txt` stays committed (`C1`). 4) `README.md` links GitHub `blob/main/llms.txt` (`_readme.py.jinja:821-825`) vs. `AGENTS.md` linking Pages `/latest/llms.txt` (`C3`). | **Moderate (`G4` / `D2.1`, `D2.3`, `C1`, `C3`)** | Confirm in `C1` whether to keep lightweight root `llms.txt` (+ add `"llms.txt"` to `agent-docs-sync`) or move to cleaner GitHub Pages site-only `llms.txt`, and align `README.md` (`C3`). |
| **User-facing AI docs guide & `T01`–`T32` cross-doc parity** | Provide clear, non-stale human instructions for pointing agents at docs, and keep completed deep-dive concept docs synchronized. | `docs/use-with-ai.md` was deleted in Phase 0, leaving `docs/project/agents/index.md` (`agents/gen.jinja:1114-1218`) without `llms.txt` / `.md` / Copy help. Meanwhile completed `T32` (`blocks/docs.md:55,83,90`), `T03` (`generated-and-owned-files.md:111,122`), `T10` (`ci-pipeline-and-pr-checks.md:112`), `T04` (`readme.md:70`), and `docs/concepts/index.md:79-80` reference `llms-full.txt` / root `llms.txt` / deferred T33. | **Minor–Mod (`G5` / `D3.2`, `D3.3`, `C4`, `C5`)** | Add generated `"Reading these docs with AI"` section to `docs/project/agents/index.md`, sync overlapping `T01`–`T32` docs (`C4`), and write a general newcomer-focused Stage D essay (`C5`). |
| **Supply-chain hygiene in `llms.txt` (`Data Became Code`)** | Avoid unverified/unregistered package or domain names in `llms.txt` preambles and examples. | `zensical.toml.jinja:300` sets `markdown_description` to the project description; `llms.txt` links only to built site pages. No automated registry check exists for prose, and PR CI runs offline. | **Settled (`G6` / `S3`)** | Document the risk in Stage D and keep `markdown_description` free of unverified package snippets rather than adding brittle network checks. |
| **HTTP `Accept: text/markdown` & `Content-Signal`** | Serve `text/markdown` on `Accept: text/markdown` when backed by Cloudflare/edge middleware; declare `Content-Signal` where desired. | `blocks/docs/` deploys strictly to GitHub Pages (`gh-pages`), which cannot inspect `Accept` headers or set `Vary: Accept` / `Link:` / `Content-Signal` response headers (`pages` doc confirmed). | **Settled (`G7` / `S1`)** | Keep static `.md` sidecars + `<link>` tags as the GitHub Pages baseline; document Cloudflare *Markdown for Agents* as an optional custom-domain upgrade. |
| **MCP doc servers & hosted `/.well-known/skills/`** | Keep third-party doc MCP indexes opt-in (`OWASP LLM01`, closed backends); `/.well-known/` requires origin-root ownership. | `agents.toml.jinja:151-164` keeps `context7` commented out (opt-in, Streamable HTTP, no OAuth); `agents:verify` rejects secrets, `@latest`, and SSE; skills live in `.agents/skills/`. GitHub Pages project sites share `<owner>.github.io` and cannot write origin `/.well-known/`. | **Settled (`G8` / `S2`)** | Retain opt-in MCP policy and in-repo `.agents/skills/` rather than hosting external search MCPs or `/.well-known/` indices. |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

The ideal end state for a static GitHub Pages–hosted Zensical repository is a compact, index-only `llms.txt` v2 file paired with complete per-page `.md` sidecars and valid `<link>` relations across both live and archived versions, wired cleanly into the zero-SaaS single-build CI/CD pipeline (`docs-quality` + post-E2E `docs-build`), driven by `[project.plugins.llmstxt]` config rather than hardcoded hostnames, with opt-in third-party MCP tooling.

- **Index-first progressive disclosure:** Serve a small `llms.txt` directory and let agents fetch individual `.md` pages on demand, eliminating monolithic `llms-full.txt` dumps per [`llms.txt` v2](https://llmstxt.org/changes.html), [Chroma's *Context Rot*](https://www.trychroma.com/research/context-rot), [Anthropic's *Context Engineering*](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents), and [Gloaguen et al. (`arXiv:2602.11988`)](https://arxiv.org/abs/2602.11988).
- **Complete per-page `.md` coverage & `"Copy as Markdown"`:** Uncouple `sections` from `full_output` so `index.md`, `concepts/*/*.md`, `project/**`, and opt-in `blog/` all receive `.md` sidecars, `<link rel="alternate" type="text/markdown">`, and working Copy buttons, placing secondary essays/policies under `## Optional` (`C2`; [`llms.txt` v2](https://llmstxt.org/), [Zensical `llmstxt`](https://zensical.org/docs/compatibility/mkdocs/plugins/#llmstxt)).
- **Clean zero-SaaS CI/CD & durable archived versions:** Retain `*.md` and `llms.txt` across older `mike` version folders on `gh-pages` so `<link>` tags and Copy buttons never 404 ([`llms.txt` v2 subpath scoping](https://llmstxt.org/), [RFC 8288](https://www.rfc-editor.org/rfc/rfc8288.txt)), and align root vs. site-only `llms.txt` cleanly with `blocks/docs/ci/docs.yml.jinja` and `agent-docs-sync` (`C1`).
- **Config-driven, factually accurate guidance:** Detect `[project.plugins.llmstxt]` directly instead of `"github.io"` (supporting custom domains), align `update-docs` skill / docstrings / `rumdl.toml` / `AGENTS.md` / `README.md` (`C3`) with Zensical `0.1.3`, and add concise `index.md` navigation guidance in `markdown_description` ([Zensical `llmstxt`](https://zensical.org/docs/compatibility/mkdocs/plugins/#llmstxt), [`astral-sh/uv`](https://github.com/astral-sh/uv/blob/main/mkdocs.yml)).
- **In-repo user guide & synced conceptual docs:** Document `llms.txt`, `.md` page URLs, and `"Copy as Markdown"` in a generated section of `docs/project/agents/index.md`, keep completed `T01`–`T32` docs synchronized (`C4`), and publish a newcomer-friendly conceptual explainer (`C5`).
- **Bounded trust & static-host realism:** Keep third-party doc MCP servers opt-in and skills in `.agents/skills/` ([OWASP Agentic Top 10](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/)), keep `markdown_description` free of unverified package names ([Schneier `2026-09-04`](https://www.schneier.com/blog/archives/2026/09/ai-coding-agents-are-installing-unknown-untrusted-code-on-corporate-networks.html)), and document Cloudflare *Markdown for Agents* (`Accept: text/markdown`) as an optional custom-domain CDN upgrade ([GitHub Pages docs](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages)).

#### 2. Directory & File Structure: Current vs. Ideal

Conditional variants inline: when `pages = false`, `[project.plugins.llmstxt]` and `llms*.txt` are omitted everywhere; when `docs_blog = true`, `blog/index.md` enters `Optional`; language blocks (`python`, `rust`, `web`, `api`) add `reference/` globs in `zensical.toml`.

```text
Current Repo Setup (Live 2026-11-30)                 Ideal Target Setup (Baseline A + C1-C5)
--------------------------------------------------   --------------------------------------------------
blocks/docs/                                         blocks/docs/
  block.toml                              [keep]       block.toml                              [keep]
  tools.toml.jinja                        [keep]       tools.toml.jinja                        [keep]
  mise.toml.jinja  (sed L22, *.md rm                   mise.toml.jinja  (keep/drop sed per C1,
                    L141-165)             [change]                      keep *.md on gh-pages) [change - D2.2, C1]
  ci/quality.yml.jinja (docs:lint)        [keep]       ci/quality.yml.jinja (docs:lint)        [keep]
  ci/docs.yml.jinja (llms*.txt L36-44)    [change]     ci/docs.yml.jinja (drop full/step C1)   [change - D1.1, C1]

template/                                            template/
  {% if 'docs' %}zensical.toml{% endif %}.jinja        {% if 'docs' %}zensical.toml{% endif %}.jinja
    (full_output L301, partial sections)  [change]       (no full_output, full sections + Opt) [change - D1.1, C2]
  REUSE.toml.jinja  (llms.txt, llms-full) [change]     REUSE.toml.jinja  (per C1)              [change - D1.1, C1]
  .gitattributes.jinja (llms*.txt L40-41) [change]     .gitattributes.jinja (per C1)           [change - D1.1, C1]
  .config/rumdl.toml.jinja (L25 comment)  [change]     .config/rumdl.toml.jinja (fix L25 cmt)  [change - D3.1]
  .config/agents.toml.jinja (opt-in MCP)  [keep]       .config/agents.toml.jinja (opt-in MCP)  [keep - S2, D3.3]
  .config/mise/tasks/agents/gen.jinja                  .config/mise/tasks/agents/gen.jinja
    ("github.io" L470, "every page",                     (check [llmstxt] table, accurate copy,
     no AI-docs help in agents/index.md)  [change]        "Reading these docs with AI" sect.)  [change - D2.3, D3.2]
  .config/mise/tasks/repo/_readme.py.jinja             .config/mise/tasks/repo/_readme.py.jinja
    (links llms.txt + llms-full L821-825) [change]       (links llms.txt + .md copies per C3)  [change - D1.1, C3]
  .config/mise/tasks/{% if 'docs' %}docs{% endif %}/   .config/mise/tasks/{% if 'docs' %}docs{% endif %}/
    gen.jinja (stale docstring L104)      [change]       gen.jinja (accurate docstring)        [change - D3.1]
  .agents/skills/update-docs/SKILL.md.jinja            .agents/skills/update-docs/SKILL.md.jinja
    (stale frontmatter + llms-full note)  [change]       (accurate Zensical llms.txt rules)   [change - D1.1, D3.1]
  .github/workflows/agent-docs-sync.md.jinja           .github/workflows/agent-docs-sync.md.jinja
    (allowed-files omits llms.txt L57)    [question]     (add llms.txt if C1=A, keep if C1=B)  [question - C1]

Root, Derived & Cross-Task Docs                      Root, Derived & Cross-Task Docs
  zensical.toml / .config/mise/config.toml [change]    zensical.toml / .config/mise/config.toml [change - D1.1, D2.2]
  .github/workflows/{ci,agent-docs-sync*}.yml [chg]    .github/workflows/{ci,agent-docs-sync*}.yml [change - C1]
  AGENTS.md / README.md                   [change]     AGENTS.md / README.md                   [change - C3, D2.3]
  docs/project/agents/index.md            [change]     docs/project/agents/index.md            [change - D3.2]
  llms.txt (4,246 B, 41 links, 0 desc)    [question]   llms.txt (kept or site-only per C1)     [question - C1]
  llms-full.txt (146,387 B, 3,496 lines)  [remove]     (removed + CHANGELOG note per D4.1)     [remove - D1.1, D4.1]
  docs/concepts/{index,blocks/docs,                    docs/concepts/&lt;group&gt;/ai-native-docs-and-llms-txt.md
    architecture,workflows,files}         [change]       + synced T01-T32 concept docs         [add - C4, C5]

Built site/ & gh-pages                               Built site/ & gh-pages
  site/llms.txt + site/llms-full.txt                   site/llms.txt + complete site/**/*.md
  site/**/*.md (missing home/project/deep)             working Copy button & rel=alternate everywhere
  gh-pages/<old>/ (404 on *.md, llms.txt) [change]     gh-pages/<old>/ (retains *.md + llms.txt) [change - D2.2]

tests/{unit,integration/test_root_files,renders}/      tests/{unit,integration/test_root_files,renders}/
  (asserts full_output & sed llms-full)   [change]       (updated assertions for C1-C4)         [change - C4]
```

#### 3. Architecture & Execution Flows: Current vs. Ideal

**Flow A — Build, Post-E2E CI & Index Discovery (`docs:build` -> `site/` -> `ci/docs.yml.jinja` & `agent-docs-sync`)**

*Current (As-Is):*

```mermaid
flowchart LR
    cfg["zensical.toml with full_output"] --> sec["Restricted sections omit home, project, concepts"]
    sec --> build["docs:build runs Zensical"]
    build --> out["site/llms.txt, 146 KB llms-full.txt, 41 .md files"]
    out --> miss["No .md or Copy button on omitted pages"]
    out --> sed["sed rewrites links into root llms.txt and llms-full.txt"]
    sed --> ci["Post-E2E docs-build checks root llms*.txt drift"]
```

*Ideal (Target — `D1.1`, `D1.2`, `C1`, `C2`):*

```mermaid
flowchart LR
    cfg["zensical.toml index-only without full_output"] --> sec["Full sections plus Optional cover every page"]
    sec --> build["docs:build runs Zensical"]
    build --> out["site/llms.txt plus .md, rel=alternate, Copy button everywhere"]
    out --> root["Root llms.txt kept or dropped cleanly per C1"]
    root --> ci["Post-E2E docs-build runs single build, offline links, and C1 check"]
```

**Flow B — Versioned Deploy & Agent Guidance (`docs:deploy` -> `gh-pages` and `agents:gen` -> Docs)**

*Current (As-Is):*

```mermaid
flowchart LR
    mike["mike sets MIKE_DOCS_VERSION"] --> zbuild["Zensical builds versioned site"]
    zbuild --> prune["docs:deploy deletes *.md and llms*.txt from old versions"]
    prune --> broken["Old versions 404 on Copy button and rel=alternate"]
    agen["agents:gen checks github.io in site_url"] --> omit["Skips custom domains and claims every page has .md"]
    agen --> nohelp["docs/project/agents/index.md omits AI-docs usage"]
```

*Ideal (Target — `D2.2`, `D2.3`, `D3.1`, `D3.2`, `C3`):*

```mermaid
flowchart LR
    mike["mike sets MIKE_DOCS_VERSION"] --> zbuild["Zensical builds versioned site"]
    zbuild --> keep["docs:deploy keeps *.md and llms.txt on every version"]
    keep --> valid["All versions serve valid llms.txt v2 links and Copy button"]
    agen["agents:gen detects llmstxt table in zensical.toml"] --> agentsmd["AGENTS.md and README list aligned llms.txt and .md copies"]
    agen --> help["docs/project/agents/index.md adds Reading these docs with AI"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Ideal Action | Gap / Decision |
| :--- | :--- | :--- | :--- | :--- |
| `blocks/docs/mise.toml.jinja` -> `.config/mise/config.toml` | `Block-fragment` -> `Template-managed` (`mise run self`; `[protected]`) | Flow A (`docs:build` `sed`) & Flow B (`docs:deploy` L141–165); checked by `test_render_verbs.py` | Remove `*.md`/`llms*.txt` deletion on old versions; drop `llms-full.txt` from `sed` loop (or remove loop per `C1`) | `G1`, `G2` (`D2.2`, `C1`) |
| `blocks/docs/ci/docs.yml.jinja` (+ `quality.yml.jinja`) -> `.github/workflows/ci.yml` | `Block-fragment` -> `Template-managed` (`mise run self`; `[protected]`) | Flow A Stage 1 `docs-quality` + post-E2E single-build `docs-build` (`DOCS_E2E_SKIP_BUILD=1`); validated by `jactionlint`/`zizmor` | Remove `llms-full.txt` from L36–44 drift check (or drop check per `C1`) | `G2` (`D1.1`, `C1`) |
| `template/.github/workflows/{% if ... %}agent-docs-sync.md{% endif %}.jinja` | `Template-managed` (`mise run self`; `[protected]`) | Weekly zero-SaaS `gh-aw` docs sync (`agent-docs-sync.lock.yml`) running `docs:links` (`docs:build`) | Add `"llms.txt"` to L57 `allowed-files` + `agents:compile` if `C1=A`; untouched if `C1=B` | `G4` (`C1`) |
| `blocks/docs/tools.toml.jinja` -> `.config/mise/conf.d/docs.toml` | `Block-fragment` -> `Seed-once` (`_skip_if_exists`) | Pins `vale` (`3.28.1`) and `pypi:zensical` (`0.1.3`) | Keep pinned versions as-is | None |
| `template/{% if 'docs' %}zensical.toml{% endif %}.jinja` & `zensical.toml` | `Template-managed` downstream / `Project-owned` in root (`selfhost.py:86`) | Flow A (`[project.plugins.llmstxt]` L294–313, `content.action.copy`) & Flow B (`[project.extra.version]`); checked by `test_docs_site.py` | Remove `full_output`, expand `sections` + `Optional` (`C2`), add `markdown_description` guidance, update comment | `G2`, `G3` (`D1.1`, `C2`, `D3.1`) |
| `template/.config/mise/tasks/agents/gen.jinja` -> `.config/mise/tasks/agents/gen` | `Template-managed` (`mise run self`; `[protected]`) | Flow B (`_docs_lines` L454–474 -> `AGENTS.md`, `agents_page()` L1114+ -> `docs/project/agents/index.md`); checked by `gen --check` | Detect `[project.plugins.llmstxt]` instead of `"github.io"`, fix stale prose, add `"Reading these docs with AI"` section | `G3`, `G4`, `G5` (`D2.3`, `D3.1`, `D3.2`) |
| `template/.config/mise/tasks/repo/_readme.py.jinja` -> `.config/mise/tasks/repo/_readme.py` | `Template-managed` (`mise run self`; `[protected]`) | Flow A (`docs()` L821–825 -> `README.md`); checked by `test_readme_standard.py` | Replace `llms-full.txt` phrasing and align target URL (`{site}/latest/llms.txt` vs `blob/main`) per `C3` | `G2`, `G4` (`D1.1`, `C3`) |
| `template/.config/mise/tasks/{% if 'docs' %}docs{% endif %}/gen.jinja` | `Template-managed` (`mise run self`; `[protected]`) | Flow A (`docs:gen` pre-build reference/example pages) | Fix `page()` docstring false claim that frontmatter `description` feeds `llms.txt` (L104) | `G3` (`D3.1`) |
| `template/.agents/skills/update-docs/SKILL.md.jinja` | `Template-managed` (`mise run self`; `[review]`) | Authoring loop guidance for agents editing docs | Fix frontmatter `llms.txt` claim (L31) and `llms-full.txt` row (L26) | `G2`, `G3` (`D1.1`, `D3.1`) |
| `template/REUSE.toml.jinja`, `.gitattributes.jinja`, `.config/rumdl.toml.jinja` | `Template-managed` (`mise run self`; `[protected]`) | Flow A REUSE 3.3, `linguist-generated=true`, and `rumdl`; checked by `core:lint` | Drop `"llms-full.txt"` entries (and `"llms.txt"` if `C1=B`); fix `rumdl.toml.jinja:25` comment | `G2`, `G3` (`C1`, `D3.1`) |
| `template/.config/agents.toml.jinja` -> `.config/agents.toml` | `Project-owned` after seed (`selfhost.py:93`; `[protected]`) | Opt-in `[mcp.servers]` (`context7`, `fetch`) validated by `agents:verify` | Keep third-party doc MCP servers commented opt-in (`S2`, `D3.3=A`) | `G8` (`S2`, `D3.3`) |
| `llms.txt` & `llms-full.txt` (root) | `Derived` (`mise run docs:build`) | Root `llms.txt` (`4,246` B) & `llms-full.txt` (`146,387` B) | Delete `llms-full.txt` (`D1.1: A` + `D4.1: A`); keep or drop root `llms.txt` per `C1` | `G2`, `G4` (`C1`, `D1.1`, `D4.1`) |
| `site/llms.txt` & `site/**/*.md` | `Derived` (gitignored `site/`, deployed by `docs:deploy`) | Flow A (`rel="alternate"`, `"Copy as Markdown"`) & Flow B (`gh-pages` versions) | Expand `.md` coverage to every page (`C2`); retain `*.md` and `llms.txt` on archived versions | `G1`, `G2` (`C2`, `D2.2`) |
| `AGENTS.md`, `README.md` & `docs/project/agents/index.md` | `Derived` / `Project-owned` regions | Flow A & Flow B discovery (`gen --check`, `test_readme_standard.py`) | Accurate `llms.txt` + `.md` lines aligned across `AGENTS.md`/`README.md` (`C3`); `"Reading these docs with AI"` section | `G3`, `G4`, `G5` (`C3`, `D2.3`, `D3.2`) |
| `docs/concepts/{index,blocks/docs,architecture/...,workflows/...,files/...}.md` | `Generator-only` (Completed `T01`–`T32`) | Published Concepts hub and cross-task documentation | Sync `llms-full.txt` / root `llms.txt` mentions across finished `T01`–`T32` docs & update Concepts hub note (`C4`) | `C4` |
| `tests/{unit,integration,renders}/test_*` | `Generator-only` (`pytest`) | `test_root_files.py` (`TestLlmsTxt` L404–425), `test_docs_site.py`, `test_readme_standard.py`, `test_render_verbs.py` | Update assertions for index-only `llms.txt`, full `.md` coverage, custom-domain `agents:gen`, and `docs:deploy` retention | `G1`–`G4` (`C1`–`C4`) |
| `docs/concepts/<group>/ai-native-docs-and-llms-txt.md` | `Generator-only` (Stage D) | `docs/concepts/index.md`, `zensical.toml` `nav`, `docs:links`, `docs:lint` | Author general newcomer-friendly conceptual explainer without Stage B gap IDs (`C5`) | `C5` (`D4.2`) |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Aligned Stage C execution (`D1.1`–`D4.3` all `A`, pending `C1`–`C4`):** Remove `blocks/docs/mise.toml.jinja:141-165` (`G1`); drop `full_output = "llms-full.txt"` and expand `sections` + `## Optional` (`C2`); align `blocks/docs/mise.toml.jinja`, `blocks/docs/ci/docs.yml.jinja`, `REUSE.toml.jinja`, `.gitattributes.jinja`, and optionally `agent-docs-sync.md.jinja` with `C1`; fix stale claims (`SKILL.md.jinja`, `docs/gen.jinja`, `rumdl.toml.jinja:25`, `agents/gen.jinja`, `zensical.toml.jinja`); switch `"github.io"` detection to `[project.plugins.llmstxt]`; align `README.md` (`C3`); add `"Reading these docs with AI"` to `docs/project/agents/index.md`; update all 4 test files (`test_root_files.py`, `test_docs_site.py`, `test_readme_standard.py`, `test_render_verbs.py`); and propagate via `mise run self`, `mise run gen`, `mise run docs:build`, `mise run format`, and `mise run snapshots` (`D4.3: A`).
- **Backwards compatibility & migration impact (`D4.1: A`):** Because `llms-full.txt` is a `Derived` artifact written by `docs:build` rather than a Copier-rendered template file, `copier update` updates configs cleanly **but leaves any previously committed `llms-full.txt` behind**; per approved `D4.1: A`, publish a `CHANGELOG.md` migration note (`git rm -f llms-full.txt`). Previously deployed `gh-pages` version folders stay as-is; future `docs:deploy` runs preserve `.md` and `llms.txt` automatically (`G1`).
- **Cross-task sync across finished `T01`–`T32` (`C4`):** Coordinate directly with finished `T32` (`docs/concepts/blocks/docs.md:55,83,90`), `T03` (`architecture/generated-and-owned-files.md:111,122`), `T10` (`workflows/ci-pipeline-and-pr-checks.md:112`), `T04` (`files/readme.md:70`), and `docs/concepts/index.md:79-80` so zero published pages contradict `T33`'s settled behavior.
- **Newcomer-focused Stage D essay (`C5`):** Rewrite the Stage D plan into a clean, general conceptual overview + rationale modeled on `docs/concepts/blocks/docs.md` and `docs/concepts/blocks/python.md` — explaining why traditional HTML docs strain agent context, how `llms.txt` v2, per-page `.md` sidecars, edge `Accept: text/markdown`, MCP/Skills, and durable versioning fit together, trade-offs/alternatives, and external vs. internal adoption without referencing Stage B gap IDs (`G1`–`G8`).
- **What we intentionally keep as-is (`S1`–`S4`):** Static `llms.txt` v2 `<link>` tags + `.md` sidecars on GitHub Pages rather than requiring a Cloudflare proxy (`G7`), opt-in third-party MCP servers and in-repo `.agents/skills/` (`G8`), offline PR CI without online package-registry prose checks (`G6`), zero-SaaS `bullfrog` / `$GITHUB_STEP_SUMMARY` CI reporting, Bash 3.2 compatibility, and four-tier ownership.

## Stage B — Reconciliation Decision *(Paused Pending `C1`–`C5` Confirmation)*

> [!IMPORTANT]
> Submitted `DECISIONS: T33` (`D1.1`–`D4.3` all `A`, `SETTLED_OVERRIDES: none`) is recorded below. Stage C and Stage D implementation remain **paused** until you confirm `C1`–`C5` below (via [`.renders/decision-33-ai-native-docs-and-llms-txt.html`](../../.renders/decision-33-ai-native-docs-and-llms-txt.html) or an inline reply).

### Disposition per Gap *(Submitted Baseline `D1.1`–`D4.3: A` + Confirmations `C1`–`C5`)*

| Gap | Submitted Pick | Disposition & Action | Supporting Stage A Source | Pending Confirmation |
| :--- | :--- | :--- | :--- | :--- |
| **G1** | **`D2.2: A`** | Remove the `mike` post-deploy pruning block in `blocks/docs/mise.toml.jinja:141-165` (**Flow B**), so archived `gh-pages` version folders retain `*.md` and `llms.txt` for working `"Copy as Markdown"` buttons and valid `<link>` targets. | [`llms.txt` v2](https://llmstxt.org/); [Zensical `llmstxt`](https://zensical.org/docs/compatibility/mkdocs/plugins/#llmstxt) | None (Settled) |
| **G2** | **`D1.1: A`**, **`D1.2: A`**, **`D4.1: A`** | Drop `full_output = "llms-full.txt"` (`zensical.toml.jinja:301`, `zensical.toml:265`), delete root `llms-full.txt` (`146,387` B), add `CHANGELOG.md` `git rm` migration note (`D4.1: A`), and expand `[project.plugins.llmstxt.sections]` so **every** page gets `.md`, `rel="alternate"`, and `"Copy as Markdown"`. | [`llms.txt` v2](https://llmstxt.org/changes.html); [Chroma Context Rot](https://www.trychroma.com/research/context-rot); [`astral-sh/uv`](https://github.com/astral-sh/uv/blob/main/mkdocs.yml) | **`C2`:** Place `concepts/*/*.md` under `## Optional` vs. `## Concepts` |
| **G3** | **`D3.1: A`** | Fix stale `llms.txt` / frontmatter / `"every page"` claims across `update-docs/SKILL.md.jinja:26,31`, `docs/gen.jinja:104`, `rumdl.toml.jinja:25`, `agents/gen.jinja:472`, and `zensical.toml.jinja:296`; add concise `index.md` navigation guidance in `markdown_description`. | [Zensical `llmstxt`](https://zensical.org/docs/compatibility/mkdocs/plugins/#llmstxt); [`astral-sh/uv`](https://github.com/astral-sh/uv/blob/main/mkdocs.yml) | None (Settled) |
| **G4** | **`D2.1: A`** *(re-check `C1`)*, **`D2.3: A`** | Fix `agents/gen.jinja:470` (**Flow B**) to detect `[project.plugins.llmstxt]` instead of `"github.io"` (supporting custom domains); narrow or remove root `llms.txt` drift plumbing (`C1`) and align `README.md` / `AGENTS.md` links (`C3`). | [`llms.txt` v2](https://llmstxt.org/); `blocks/docs/ci/docs.yml.jinja`; `agent-docs-sync.md.jinja:57` | **`C1`:** Root `llms.txt` + `agent-docs-sync` vs. cleaner site-only; **`C3`:** `README.md` link target |
| **G5** | **`D3.2: A`**, **`D3.3: A`** | Add a generated **"Reading these docs with AI"** subsection to `docs/project/agents/index.md` (`agents/gen.jinja`, `agents_page()`), gated on `'docs' in src.blocks`, covering `llms.txt`, `.md` / `"Copy as Markdown"`, `.agents/skills/`, and neutral opt-in MCP guidance with prompt-injection caveat. | [`llms.txt` v2](https://llmstxt.org/); [OWASP Agentic Top 10](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/) | None (Settled) |
| **G6** | **`S3`** | Keep `markdown_description` free of unverified package/domain snippets and document the 2026 "Data Became Code" `llms.txt` slopsquatting vector in Stage D without adding flaky online package checks to PR CI. | [Schneier (`2026-09-04`)](https://www.schneier.com/blog/archives/2026/09/ai-coding-agents-are-installing-unknown-untrusted-code-on-corporate-networks.html) | **`C5`:** Stage D outline & placement |
| **G7** | **`S1`** | Retain static `.md` sidecars + `llms.txt` v2 `<link>` tags on GitHub Pages; document Cloudflare *Markdown for Agents* (`Accept: text/markdown`, `Content-Signal`) as a custom-domain CDN option in Stage D. | [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages); [Cloudflare Markdown for Agents](https://developers.cloudflare.com/fundamentals/reference/markdown-for-agents/) | None (Settled) |
| **G8** | **`S2`**, **`D3.3: A`** | Keep third-party doc MCP servers (`context7`, `gitmcp`) opt-in in `.config/agents.toml` and skills inside `.agents/skills/`; do not generate `/.well-known/skills/index.json` or hosted Search MCP servers. | [`llms.txt` v2](https://llmstxt.org/); [OWASP Agentic Top 10](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/); [Context7 README](https://github.com/upstash/context7) | None (Settled) |

### Planned Stage C System Changes *(Pending `C1`–`C5` Confirmation)*

Exact source edits once `C1`–`C5` are confirmed (all edits target `template/`, `blocks/`, root `zensical.toml`, `docs/`, and `tests/` — never self-hosted generated copies; items propagating to `AGENTS.md` protected or maintainer-review paths via `mise run self` / `mise run gen` are tagged under `D4.3: A`):

- [ ] **G1 / `D2.2: A` `[PROTECTED PATH via self: .config/mise/config.toml]`:** Remove the post-deploy `llms*.txt` / `*.md` deletion block in `blocks/docs/mise.toml.jinja` (lines 141–165); add test coverage in `tests/renders/test_render_verbs.py` verifying `docs:deploy` retains `*.md` and `llms.txt` across older version folders.
- [ ] **G2 / `D1.1: A`, `C1`, `C2`, `D4.1: A` `[PROTECTED / REVIEW PATHS via self & gen: .config/mise/config.toml, .github/workflows/ci.yml, agent-docs-sync*, REUSE.toml, .gitattributes]`:** Remove `full_output = "llms-full.txt"` from `template/{% if 'docs' in enabled_blocks %}zensical.toml{% endif %}.jinja` (line 301) and root `zensical.toml` (line 265); expand `[project.plugins.llmstxt.sections]` per `C2`; update `blocks/docs/mise.toml.jinja` (lines 17–23), `blocks/docs/ci/docs.yml.jinja` (lines 36–44), `template/REUSE.toml.jinja` (lines 38–41), `template/.gitattributes.jinja` (lines 40–41), `template/.config/mise/tasks/repo/_readme.py.jinja` (lines 821–825, per `C3`), `template/.agents/skills/update-docs/SKILL.md.jinja` (line 26), and `agent-docs-sync.md.jinja:57` (if `C1=A`), plus all 4 test files (`tests/integration/test_root_files.py:404-425`, `tests/integration/test_docs_site.py:232-248`, `tests/unit/test_readme_standard.py:247-252`, `tests/renders/test_render_verbs.py:344-392`); delete root `llms-full.txt` (and root `llms.txt` if `C1=B`) and document `git rm -f llms-full.txt` per `D4.1: A`.
- [ ] **G3 / `D3.1: A` `[PROTECTED / REVIEW PATHS via self & gen: .config/mise/tasks/**, .config/rumdl.toml, .agents/**, AGENTS.md]`:** Update inaccurate `llms.txt` / frontmatter / `"every page"` statements in `template/.agents/skills/update-docs/SKILL.md.jinja` (line 31), `template/.config/mise/tasks/{% if 'docs' in enabled_blocks %}docs{% endif %}/gen.jinja` (line 104), `template/.config/rumdl.toml.jinja` (line 25), `template/.config/mise/tasks/agents/gen.jinja` (lines 470–473), and `template/{% if 'docs' in enabled_blocks %}zensical.toml{% endif %}.jinja` (lines 296–309), and add concise `index.md` navigation guidance in `markdown_description`.
- [ ] **G4 / `D2.3: A`, `C3` `[PROTECTED / REVIEW PATHS via self & gen: .config/mise/tasks/**, AGENTS.md]`:** Update `template/.config/mise/tasks/agents/gen.jinja` (`_docs_lines`, lines 470–473) to check `[project.plugins.llmstxt]` in `zensical.toml` instead of `"github.io" in site`, align `README.md` / `AGENTS.md` `llms.txt` links per `C3`, and add custom-domain `site_url` + `llmstxt` test coverage in `tests/integration/test_docs_site.py`.
- [ ] **G5 / `D3.2: A`, `D3.3: A` `[PROTECTED / REVIEW PATH via self & gen: .config/mise/tasks/**]`:** Add a concise `"Reading these docs with AI"` section inside `agents_page()` in `template/.config/mise/tasks/agents/gen.jinja` (lines 1114–1218) gated on `'docs' in src.blocks`.
- [ ] **Cross-Task Sync (`C4`):** Align completed `T01`–`T32` docs (`docs/concepts/blocks/docs.md`, `docs/concepts/architecture/generated-and-owned-files.md`, `docs/concepts/workflows/ci-pipeline-and-pr-checks.md`, `docs/concepts/files/readme.md`, `docs/concepts/index.md`) and [PRD](../docs-deep-dives-prd.md).
- [ ] Propagate approved changes per `D4.3: A` via `mise run self`, `mise run gen`, `mise run agents:compile` (if `C1=A`), `mise run docs:build`, `mise run format`, and `mise run snapshots`.
- [ ] Verify `mise run check`, `mise run self --check`, `mise run gen --check`, `mise run test-int`, `mise run docs:lint`, and `DOCS_E2E_SKIP_BUILD=1 mise run docs:test-e2e` pass before/after Stage D.

### Confirmation Points Before Stage C/D (`C1`–`C5`)

1. **`C1` — CI/CD Cleanliness & `agent-docs-sync` vs. Root-Committed `llms.txt` (`D2.1: A` Re-Check):**
   - `blocks/docs/ci/docs.yml.jinja:36-44` fails CI whenever root `llms.txt` drifts from `site/llms.txt`, while `agent-docs-sync.md.jinja:57` restricts weekly docs PRs to `allowed-files: ["docs/**", "README.md", "examples/**/*.md"]` even though line 67 runs `docs:links` (`docs:build`). Should we:
   - **(A) *(Keep `D2.1: A` + fix `agent-docs-sync`)*:** Keep lightweight root `llms.txt` (~4–6 KB), narrow `docs:build` `sed`, `ci/docs.yml.jinja`, `REUSE.toml`, and `.gitattributes` to `llms.txt` only, AND add `"llms.txt"` to `agent-docs-sync.md.jinja:57` + recompile `agent-docs-sync.lock.yml`; OR
   - **(B) *(Recommended for cleanest zero-churn CI/CD — switch `D2.1` to `B`)*:** Publish `llms.txt` on GitHub Pages only (`site/llms.txt` -> `gh-pages`), remove root `llms.txt` & `llms-full.txt`, drop the `sed` loop (`blocks/docs/mise.toml.jinja:22`), drop the `llms.txt is current` CI step (`blocks/docs/ci/docs.yml.jinja:36-44`), remove `llms*.txt` from `REUSE.toml`/`.gitattributes`, and leave `agent-docs-sync.md.jinja` untouched (matching `astral-sh/uv`, `pydantic/pydantic`, and `zensical/zensical`).
2. **`C2` — Exact `[project.plugins.llmstxt.sections]` Ordering for Deep `concepts/*/*.md` Essays (`D1.2: A` Follow-Up):**
   - Because Zensical `0.1.3` generates `.md` sidecars and `"Copy as Markdown"` for every page matched in `sections` (including `## Optional`), should we:
   - **(A) *(Recommended)*:** Keep core sections concise/operational (`Home = ["index.md"]`, `"Getting started"`, `Guides`, `Concepts = ["concepts/index.md"]`, `Reference`, `Examples`) and put `Optional = ["concepts/*/*.md", "project/**/*.md", ...]` (plus `"blog/index.md"` when `docs_blog`) so every page gets `.md` + Copy button while keeping the top of `llms.txt` compact; OR
   - **(B):** Put `Concepts = ["concepts/**/*.md"]` inside `## Concepts` (listing 35–44 deep essays before `Reference` & `Examples`), placing only `project/**/*.md` (+ `blog/index.md`) in `## Optional`.
3. **`C3` — `README.md` `llms.txt` Link Target Parity (`D2.3: A` Follow-Up):**
   - `_readme.py.jinja:821-825` currently links `README.md` to GitHub `blob/main/llms.txt` while `AGENTS.md` links to `{site}/latest/llms.txt`. Should `README.md`:
   - **(A) *(Recommended — works with both `C1=A` and `C1=B`)*:** Link directly to `{site}/latest/llms.txt` (matching `AGENTS.md` with copy `- [llms.txt]({site}/latest/llms.txt): the docs index for AI agents (every page also has a Markdown copy)`); OR
   - **(B) *(Requires `C1=A`)*:** Keep GitHub `blob/main/llms.txt` and drop only the `llms-full.txt` phrase.
4. **`C4` — Cross-Task Sync Scope Across Finished `T01`–`T32` Concept Docs & Tests:**
   - Completed `T32` (`blocks/docs.md`), `T03` (`generated-and-owned-files.md`), `T10` (`ci-pipeline-and-pr-checks.md`), `T04` (`readme.md`), and `docs/concepts/index.md` currently reference `llms-full.txt` / root `llms.txt` / deferred `T33`. Should we:
   - **(A) *(Recommended)*:** Update all affected published concept docs (`blocks/docs.md`, `generated-and-owned-files.md`, `docs/concepts/index.md`, plus `ci-pipeline-and-pr-checks.md` & `readme.md` if `C1=B`), `plans/docs-deep-dives-prd.md`, and all 4 test files (`test_root_files.py`, `test_docs_site.py`, `test_readme_standard.py`, `test_render_verbs.py`) in Stage C/D; OR
   - **(B):** Update only `docs/concepts/blocks/docs.md`, `docs/concepts/index.md`, PRD, and tests.
5. **`C5` — Stage D Concept Doc General-Purpose Editorial Outline & Placement:**
   - Re-anchoring Stage D away from gap analysis onto a timeless, newcomer-friendly conceptual explainer modeled on `docs/concepts/blocks/docs.md` and `docs/concepts/blocks/python.md` (zero `G1`–`G8` gap IDs):
   - **(A) *(Recommended)*:** Author `docs/concepts/agents/ai-native-docs-and-llms-txt.md` (`D4.2: A`) with 6 cohesive sections: (1) *Why Traditional HTML Docs Fail AI Agents*, (2) *Architecture & Discovery Pipeline* (Mermaid + 4-layer table), (3) *Core Design Pillars* (index-first `llms.txt` v2 + `.md`, static `<link>` vs. edge `Accept: text/markdown`, durable multi-versioning & single-source metadata, security boundaries & opt-in MCP/Skills), (4) *Trade-Offs & Alternatives* (+ *When to Adapt These Defaults*), (5) *Adopting Externally & Extending Internally*, (6) *See Also & References*; OR
   - **(B):** Use the exact same newcomer-friendly outline placed at `docs/concepts/blocks/ai-native-docs-and-llms-txt.md` (directly alongside `blocks/docs.md`).

### Sign-Off Record

- **Decision Status:** `Paused — Awaiting C1–C5 Confirmation` *(`Pending` | `Paused — Awaiting C1–C5 Confirmation` | `Approved`)*
- **Approved By:** Maintainer baseline (`D1.1`–`D4.3` all `A`, `SETTLED_OVERRIDES: none`, `2026-11-30`); awaiting `C1`–`C5`
- **Date:** Pending final `C1`–`C5` confirmation
- **Notes:** Pre-loaded submitted baseline + `C1`–`C5` in [`.renders/decision-33-ai-native-docs-and-llms-txt.html`](../../.renders/decision-33-ai-native-docs-and-llms-txt.html).

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:** Paused pending `C1`–`C5` confirmation
- **Checks Run:** Paused pending `C1`–`C5` confirmation

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/agents/ai-native-docs-and-llms-txt.md` *(baseline `D4.2: A`, subject to `C5`; authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile, newcomer-focused overview + rationale)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, cross-task `docs/concepts/*` (`C4`), `.config/vale/styles/config/vocabularies/Project/accept.txt`, [PRD](../docs-deep-dives-prd.md) status
- **Verification Results:**
  - [ ] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`)
  - [ ] `mise run format --check && mise run check`
  - [ ] `mise run docs:lint && mise run docs:build && DOCS_E2E_SKIP_BUILD=1 mise run docs:test-e2e` (`0` Vale errors, strict build, `0` link errors)
  - [ ] `mise run self --check && mise run gen --check && mise run test-int`

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
