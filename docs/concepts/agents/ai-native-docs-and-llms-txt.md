---
title: "AI-Native Documentation: llms.txt and Machine-Readable Sites"
description: "Why AI coding agents struggle with HTML documentation, how index-first llms.txt v2 and per-page Markdown exports work on static hosts, and how version durability and trust boundaries fit together."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# AI-Native Documentation: `llms.txt` and Machine-Readable Sites

Publishing documentation for humans no longer covers the primary way software libraries and tools are discovered during implementation: AI coding agents fetch pages directly into a finite reasoning window. Serving raw HTML wastes tokens on navigation chrome and scripts, while dumping an entire manual into one giant text file degrades model accuracy and pollutes version control. Combining a compact, index-first [`llms.txt`](https://llmstxt.org/) directory with clean Markdown exports for every page gives agents fast, selective retrieval across static and edge-hosted documentation sites.

- **Index-first progressive disclosure over full-corpus dumps:** Keep `llms.txt` as a small curated directory linking to companion `.md` pages fetched on demand, avoiding context-window overload and multi-megabyte generated bundles.
- **Transport matched to your hosting layer:** Static hosts such as GitHub Pages expose Markdown via HTML `<link>` relations and companion `index.md` files retained across every deployed version, whereas edge proxies add `Accept: text/markdown` content negotiation over a single URL.
- **Bounded trust and supply-chain hygiene:** Keep third-party documentation MCP servers opt-in, treat remote documentation strictly as untrusted data, and never embed unverified package names inside machine-facing preambles.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Newcomers, technical writers, maintainers, and platform engineers learning how machine-readable documentation works and how to adopt or extend it inside `markurtz/hello-agentic` or standalone sites.
> - **Reference Surface:** `zensical.toml` (`[project.plugins.llmstxt]`), `docs/project/agents/index.md`, `AGENTS.md`, `README.md`, `.agents/skills/update-docs/SKILL.md`, and `.config/agents.toml`.
> - **Standards & Evidence:** [`llms.txt` v2](https://llmstxt.org/changes.html), [RFC 7763 (`text/markdown`)](https://www.rfc-editor.org/rfc/rfc7763.txt), [RFC 8288 (Web Linking)](https://www.rfc-editor.org/rfc/rfc8288.txt), [RFC 9110 (HTTP Semantics)](https://www.rfc-editor.org/rfc/rfc9110.txt), and the [OWASP Top 10 for Agentic Applications](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/).

## Why Traditional HTML Docs Fail AI Agents

Documentation websites built for browsers and search crawlers break along four predictable seams when an AI assistant tries to read them at inference time:

1. **HTML navigation noise bloats finite reasoning budgets:** Styled web pages wrap core technical prose inside headers, sidebars, search scripts, and CSS classes. On its announcement of *Markdown for Agents*, [Cloudflare](https://blog.cloudflare.com/markdown-for-agents/) measured `16,180` HTML tokens versus `3,150` Markdown tokens for the exact same article—an `80%` token reduction simply by stripping markup noise.
2. **Monolithic bundles trigger context degradation and diff churn:** Concatenating an entire documentation tree into one `llms-full.txt` file scales poorly as API references grow (reaching `2.15 MB` on Pydantic and `11.05 MB` on Claude Code docs). Empirical evaluations show why smaller targeted reads win: [Chroma's *Context Rot* report](https://www.trychroma.com/research/context-rot) across 18 frontier models found reasoning accuracy drops steadily as input token length increases, [Anthropic's *Context Engineering*](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) favors just-in-time retrieval over upfront dumps, and [Gloaguen et al. (`arXiv:2602.11988`)](https://arxiv.org/abs/2602.11988) measured over `20%` inference cost overhead from bloated context files without general success gains. Committing regenerated `llms-full.txt` files into Git also floods pull requests with thousand-line diffs whenever a docstring changes.
3. **Confusing developer-doc indexes with SEO and broken archived links:** An empirical analysis of `137,000` domains by [Ahrefs](https://ahrefs.com/blog/llmstxt-study/) found that `97%` of `~38,000` valid `llms.txt` files received zero requests from search crawlers or answer engines in May 2026, while top traffic came from coding assistants such as `Claude-Code` and Chrome's experimental [Lighthouse `llms-txt` audit](https://github.com/GoogleChrome/lighthouse/blob/main/core/audits/agentic/llms-txt.js). Even when teams publish `llms.txt` and per-page `.md` exports, stripping `.md` assets from older release folders on `gh-pages` silently turns `<link rel="alternate">` tags and **Copy as Markdown** buttons into `404` dead ends.
4. **Public agent docs expand the software supply-chain attack surface:** Research highlighted by [Bruce Schneier](https://www.schneier.com/blog/archives/2026/09/ai-coding-agents-are-installing-unknown-untrusted-code-on-corporate-networks.html) found `120` high-profile domains whose published `llms.txt` or `llms-full.txt` files referenced unregistered package names or unclaimed domains, enabling immediate callbacks inside corporate developer environments when agents automatically installed those names from documentation examples.

## Architecture and Discovery Pipeline

An AI-native static documentation pipeline connects human-authored Markdown and generated references to clean site-only exports (`site/llms.txt` and per-page `index.md` sidecars), standard HTML link relations, durable multi-version deploys, and opt-in retrieval helpers:

```mermaid
flowchart LR
    src["Authored and generated docs Markdown"] --> build["Zensical llmstxt builds site index"]
    build --> md["Companion index.md and Copy button per page"]
    build --> links["HTML describedby and alternate link tags"]
    md --> deploy["mike retains Markdown across deployed versions"]
    links --> deploy
    deploy --> guide["AGENTS.md README and agents page point to latest"]
```

Four complementary layers separate author ergonomics from delivery mechanics and trust boundaries:

| Layer | Responsibility | Key Mechanism | Why It Matters |
| :--- | :--- | :--- | :--- |
| **Index & Markdown Exports** | Expose a concise sitemap plus clean Markdown per page | `[project.plugins.llmstxt]` without `full_output`, grouping secondary pages under `Optional` | Eliminates `llms-full.txt` context bloat while giving **every** page an `index.md` copy and **Copy as Markdown** button |
| **Static Link Discovery** | Let browsers and agents find Markdown automatically | HTML `<link rel="describedby">` (`llms.txt`) and `<link rel="alternate" type="text/markdown">` | Meets `llms.txt` v2 without custom CDN proxies on [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages) |
| **Version & Navigation Parity** | Keep links intact across releases and custom domains | Versioned `gh-pages` deploys keeping `*.md` + `[project.plugins.llmstxt]` config checks | Prevents `404` exports on archived releases and supports both `github.io` and custom domains cleanly |
| **Human & Agent Guidance** | Point readers cleanly without trust overreach | Derived links in `AGENTS.md`, `README.md`, and `docs/project/agents/index.md` plus opt-in MCP | Gives coding tools one canonical entry URL while isolating third-party doc indexes as untrusted data |

## Core Design Pillars

### 1. Index-First `llms.txt` v2 and Complete Per-Page Markdown Exports

The `llms.txt` v2 revision explicitly shifted away from monolithic text-expansion bundles toward a tiny curated table of contents backed by on-demand `.md` page fetches. Instead of repeating documentation across root Git commits, the build writes `site/llms.txt` and per-page `index.md` companions strictly into build artifacts published on GitHub Pages—matching major Zensical and MkDocs benchmarks such as [`astral-sh/uv`](https://github.com/astral-sh/uv/blob/main/mkdocs.yml) and `zensical/zensical`.

Inside [Zensical's `llmstxt` configuration](https://zensical.org/docs/compatibility/mkdocs/plugins/#llmstxt), leaving `full_output` unset uncouples the `sections` table from bundle size limits. Core task-oriented sections (`Home`, `Getting started`, `Guides`, `Concepts` index, `Reference`, `Examples`) stay scannable at the top of `llms.txt`, while deep architectural essays (`concepts/*/*.md`), governance policies (`project/**/*.md`), and optional blog posts live under `Optional`. Every page on the site therefore receives its own `index.md` export, `<link rel="alternate" type="text/markdown">`, and working **Copy as Markdown** header button without bloating the top of the index or generating root repository diffs.

### 2. Static `<link>` Discovery vs. Edge `Accept: text/markdown` Negotiation

Teams publish machine-readable Markdown through two complementary transport tiers depending on their hosting stack:

- **Static hosts (`github.io` GitHub Pages default):** Because GitHub Pages serves static assets without evaluating HTTP `Accept` request headers or emitting custom `Link:` or `Vary: Accept` headers, static `<link rel="describedby" href=".../llms.txt">` and `<link rel="alternate" type="text/markdown" href="./index.md">` HTML tags provide RFC-compliant discovery. Setting Zensical's `markdown_description` to instruct agents how to append `index.md` (or click **Copy as Markdown**) gives any LLM agent zero-guesswork navigation.
- **Custom domains with an edge CDN proxy:** Sites fronted by [Cloudflare *Markdown for Agents*](https://developers.cloudflare.com/fundamentals/reference/markdown-for-agents/) or custom middleware can serve `Content-Type: text/markdown` on the canonical human URL whenever an agent sends `Accept: text/markdown`, emitting `Vary: Accept` for cache safety and optional [`Content-Signal`](https://developers.cloudflare.com/robots.txt) crawl directives (`search`, `ai-input`, `ai-train`). Retaining static `.md` sidecars and `llms.txt` works cleanly beneath either setup.

### 3. Durable Multi-Version Publishing and Single-Source Metadata

Versioned documentation deployed under `/latest/`, `/dev/`, and `/X.Y/` embed relative `<link rel="alternate" href="./index.md">`, `<link rel="describedby">`, and `data-md-copy-url="./index.md"` attributes inside every rendered HTML page. Retaining `*.md` sidecars and `llms.txt` across older version folders during `docs:deploy` guarantees archived releases never break **Copy as Markdown** or HTML link discovery with `404` responses, while `[project.plugins.mike] canonical_version = "latest"` preserves search-engine canonical links onto `/latest/`.

Equally important, generated repository metadata reads `[project.plugins.llmstxt]` from `zensical.toml` directly rather than hardcoding `"github.io"` hostname checks. Whenever a project switches `site_url` to a custom domain, `AGENTS.md`, `README.md`, and `docs/project/agents/index.md` (`## Reading These Docs with AI`) automatically stay aligned around `<docs-url>/latest/llms.txt` and per-page Markdown exports without hand-maintained duplicate guides (`use-with-ai.md`).

### 4. Trust Boundaries: Supply-Chain Hygiene, Opt-In MCP, and In-Repo Skills

Published AI documentation sits in an untrusted boundary between external web text and coding-agent tool execution:

- **Prose supply-chain hygiene:** Keep `llms.txt` preambles (`markdown_description`) and public examples free of unverified or speculative package identifiers so automated coding agents can never be tricked into resolving squatted names.
- **Query-time MCP vs. local skills:** Search-oriented [Model Context Protocol (`MCP`)](https://modelcontextprotocol.io/docs/2026-07-28/learn/versioning.md) doc servers (such as remote [GitMCP](https://github.com/idosal/git-mcp) or [Context7](https://github.com/upstash/context7)) let IDE agents search documentation without pre-loading full pages, yet remote community indexes introduce indirect prompt-injection risk (`OWASP ASI01`) and closed-source backends. Keeping external doc MCP presets disabled by default in `.config/agents.toml`—while packaging repository workflows inside local [Agent Skills](https://agentskills.io/specification) under `.agents/skills/`—preserves offline reproducibility and clear trust boundaries. Note also that origin-root `/.well-known/skills/index.json` manifests cannot live inside `<owner>.github.io/<repo>/` project subpaths unless hosted on a dedicated root domain.

## Trade-Offs and Alternatives

| Design Choice | Strongest Case For It | Alternatives Considered | Rationale & Trade-Off |
| :--- | :--- | :--- | :--- |
| **Index-only `llms.txt` + full `.md` sidecars** | Keeps index small (~5 KB), stops context rot, and enables Copy buttons site-wide | **Monolithic `llms-full.txt`** or **Multi-tier bundles** (`svelte.dev` small/medium/full) | Eliminates `146 KB+` root diffs and section exclusion hacks; agents make a two-step fetch (`llms.txt` -> target `index.md`), and custom bundle tiers stay outside native Zensical plugins. |
| **Site-only `llms.txt` (Pages, no root commit)** | Zero root Git diff churn, zero drift-check steps in CI, cleanly supports weekly `agent-docs-sync` PRs | **Committed root `llms.txt`** synced with `/latest/` | Matches upstream Zensical, `uv`, and Pydantic practice with simpler CI; raw Git clones without built Pages fall back to `AGENTS.md`, `README.md`, and `docs/**/*.md` directly. |
| **Static `<link>` + `.md` files baseline** | Works identically on free GitHub Pages with zero external proxies | **Edge `Accept: text/markdown`** via Cloudflare or custom origin server | Requires zero external CDN infrastructure on default `github.io` deploys; teams using custom domains can layer Cloudflare *Markdown for Agents* seamlessly later. |
| **Retained `.md` across all `mike` versions** | Guarantees **Copy as Markdown** and `<link>` discovery never 404 on older releases | **Post-deploy `*.md` pruning** on superseded release folders | Avoids subtle production breakages and removes fragile git-worktree cleanup scripts for negligible per-release storage cost. |
| **Opt-in MCP + in-repo `.agents/skills/`** | Offline determinism, reviewable skills in Git, and minimal indirect prompt-injection surface | **Default-on Context7 / GitMCP** or hosted **Search MCP** | Respects strict no-surprise trust boundaries while leaving opt-in Streamable HTTP presets documented for teams that want cross-library lookup. |

> [!WARNING]
> **When to Adapt These Defaults**
> If your project hosts documentation on a custom domain behind Cloudflare or Next.js middleware, enable HTTP `Accept: text/markdown` content negotiation (with `Vary: Accept` and explicit `Content-Signal` policy in `robots.txt`) alongside static `.md` exports so agents querying plain doc URLs receive Markdown directly on the first request. If your audience frequently pastes your entire small manual into a web chat UI without tool-calling capabilities, add a build script generating a bounded `site/llms-small.txt` curated bundle rather than indexing raw API reference modules into a committed `llms-full.txt`.

## Adopting Externally and Extending Internally

### Adopting Outside `markurtz/hello-agentic`

You can apply the same AI-native documentation architecture to any static documentation repository in four steps:

1. **Publish an index-first `llms.txt` plus per-page `.md` exports:** Configure your static site generator (`zensical`, VitePress, Starlight, or Sphinx via `sphinx-llms-txt`) to emit `/llms.txt` and per-page Markdown companions linked via HTML `<link rel="describedby">` and `<link rel="alternate" type="text/markdown">`. Leave `full_output` disabled unless your corpus is intentionally tiny.
2. **Use `## Optional` for archival and secondary material:** Keep getting-started guides, task how-tos, and core API indexes at the top of `llms.txt`, and route deep essays, governance policies, and blog posts into `## Optional` so agents prioritize operational pages without losing per-page Markdown exports.
3. **Never strip `.md` files from deployed release versions:** Keep companion Markdown files paired with every versioned HTML deployment so historical links and **Copy as Markdown** buttons always resolve.
4. **Harden agent entry points and prose:** Put a concise navigation hint in your `llms.txt` preamble (`Append index.md to any page URL for clean Markdown`), keep `llms.txt` preambles free of unverified package names, point `AGENTS.md` and `README.md` directly to the live `llms.txt` URL, and verify generated HTML links offline in CI.

### Extending Internally in `markurtz/hello-agentic`

Inside `markurtz/hello-agentic` or repositories generated from it, extend AI-native doc publishing along declarative seams:

- **Tuning section priority in `zensical.toml`:** Adjust `[project.plugins.llmstxt.sections]` cleanly to promote or demote folders between operational top sections and `Optional` while preserving `.md` generation and **Copy as Markdown** across all routes.
- **Custom domain migration:** Update `docs` / `site_url` to your custom domain and re-run `mise run gen` and `mise run docs:build`; `agents:gen` and `repo:gen` detect `[project.plugins.llmstxt]` automatically and update `AGENTS.md`, `README.md`, and `docs/project/agents/index.md` (`Reading These Docs with AI`).
- **Enabling optional doc search MCP:** Uncomment `[mcp.servers.context7]` (or another pinned Streamable HTTP server passing `mise run agents:verify`) in `.config/agents.toml` and run `mise run agents:gen` to propagate client configuration consistently.

## See Also and References

- **Related concepts in this repository:** [The `docs` Block: Zensical, Diátaxis, and Modules](../blocks/docs.md) · [Designing `AGENTS.md` and Multi-Provider Config](agents-md-and-provider-files.md) · [Agent Skills, Lifecycle Hooks, Guardrails and MCP](agent-skills-hooks-and-mcp.md) · [Agent Threat Model: Lethal Trifecta and Trust Boundaries](agent-threat-model-and-prompt-injection.md) · [The Staged CI Pipeline and PR Gate](../workflows/ci-pipeline-and-pr-checks.md)
- **Repository agent docs guide:** [Working with Agents (`Reading These Docs with AI`)](../../project/agents/index.md)
- **External specifications & studies:** [The `/llms.txt` File Specification](https://llmstxt.org/) · [`squidfunk/mike` Zensical Versioning Docs](https://zensical.org/docs/compatibility/mkdocs/mike/) · [Mintlify AI Docs & Skills](https://www.mintlify.com/docs/ai/llmstxt)
