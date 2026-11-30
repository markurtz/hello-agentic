---
title: "Writing Clear, Engaging Documents"
description: "A concise, adaptable 6-beat template for technical explainers, general guides, and blog posts."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

<!-- TEMPLATE:meta
profiles: [technical, general, blog]
flexibility_principle: "All beats, sections, visuals, linking rules, and word-count ranges are guidelines, not rigid rules. Fold, omit, or break any guideline whenever a clear rationale serves the reader (applies across all profiles)."
word_count_guidelines:
  technical:
    focused_topic_doc: "No fixed target (often ~300-1,000 words per topic)"
    deep_dive_or_tutorial: "~1,400-1,800 words (code, diagrams, and visuals carry explanation)"
    whitepaper_or_report: "~1,250-3,000 words"
  general:
    core_web_or_product_page: "~200-600 words (~300+ avoids thin content)"
    guide_or_handbook: "~600-1,500 words"
  blog:
    news_or_announcement: "~400-1,000 words"
    thought_leadership_or_opinion: "~1,000-1,500 words"
    standard_post_or_howto: "~1,400-2,500 words"
    pillar_or_ultimate_guide: "~3,000-5,000+ words"
rules:
  - "Headings: descriptive, front-loaded, <=65 chars, strict H1 -> H2 -> H3."
  - "Pacing: 2-4 sentence paragraphs; visual break every ~200 words; bold list lead-ins; active voice."
  - "Linking & citations: verify every CVE, incident, benchmark, or spec from primary sources (never memory). Put descriptive inline links first; link selectively (no duplicate targets per page; note downloads); close with a brief 'See also' or References list; reserve APA/MLA/Chicago for academic/whitepaper audiences."
  - "Visuals & portable markup: prefer custom exported diagrams (SVG/PNG), illustrations, screenshots, or tables (`![Alt text](...)`); keep simple `flowchart LR` Mermaid strictly as an optional fallback. Prefer portable standard Markdown over generator-only syntax (`!!!`, `===`, `# (N)!`), while allowing GFM alerts (`> [!NOTE]`/`> [!WARNING]`), plain blockquotes, custom callouts, or custom images without requiring any single style."
  - "Publishing cleanup: delete all `TEMPLATE:*` comments and replace sample text; strip or adapt lines 1-9 (frontmatter and SPDX) outside REUSE-checked repos."
-->

# Writing Clear, Engaging Documents

<!-- TEMPLATE:hook
prompts: [What real tension justifies reading further?, What 3 takeaways should skimmers keep?]
-->

Most long-form writing loses readers before the second paragraph: dense prose buries the point, manuals hide *why* decisions exist, and rigid formats force teams to rewrite technical explainers from scratch to produce a team guide or blog post. A **6-Beat Narrative Pyramid** pairs [front-loaded clarity](https://www.nngroup.com/articles/inverted-pyramid/) at the top with story-driven explanation below.

- **One flexible spine across formats:** Technical explainers, general guides, and blog posts share one cognitive flow while adapting depth, tone, and structure — folding or omitting any beat when simpler serves the reader.
- **Scannable first, deep on demand:** Opening takeaways deliver the core thesis upfront, while [layered headings](https://www.nngroup.com/articles/layer-cake-pattern-scanning/) and [progressive disclosure](https://www.nngroup.com/articles/progressive-disclosure/) unpack detail below.
- **Selective inline evidence, custom visuals first:** Claims use descriptive inline links backed by verified primary sources, paired with custom exported diagrams, screenshots, or portable Markdown where needed.

<!-- TEMPLATE:context
prompts: [Pick fields matching profile — technical: Audience/Scope/Artifacts/Standards; general: Audience/Owner/Applies-to; blog: Topic/Reader/Prerequisites.]
optional_repo_fields: [Blocks, Presence, In-this-repo, Template-sources]
-->

> [!NOTE]
> **Context & Scope**
>
> - **Profile:** Universal template (`technical` | `general` | `blog`) shown in self-referencing guide mode
> - **Audience:** Engineers, technical writers, maintainers, content teams, and coding agents
> - **Grounding:** NN/g Scanning Research, Google & Microsoft Style Guides, GOV.UK & U.S. Plain Language, Diátaxis, MADR, and technical blogging practice

## Why Long-Form Writing Loses Readers

<!-- TEMPLATE:why
prompts: [What breaks in practice?, Why do readers care?, Which verified primary sources support each claim inline?]
-->

Eye-tracking studies show readers scan headlines and bold lead-ins in a Layer-Cake Pattern rather than reading top to bottom, dropping into wasteful [F-shaped scanning](https://www.nngroup.com/articles/f-shaped-pattern-reading-web-content/) when pages lack clear visual anchors. Research and industry style guides converge on four habits across every writing mode:

- **Front-load conclusions:** Lead with core takeaways backed by [short paragraphs](https://developers.google.com/style/highlights), [active voice](https://developers.google.com/style/voice), and [descriptive front-loaded headings](https://developers.google.com/style/headings) rather than burying the point at the end.
- **Link selectively and describe the target:** Follow [cross-reference best practices](https://developers.google.com/style/cross-references) by placing descriptive inline hyperlinks directly on key terms once per page — avoiding raw URLs, `"click here"`, and duplicate links — and closing with a brief reference list instead of heavy academic formatting.
- **Write around reader outcomes (`general`):** [GOV.UK Content Design](https://www.gov.uk/guidance/content-design/what-is-content-design) and the [U.S. Plain Language Guide](https://digital.gov/guides/plain-language/) favor plain `"you"` language, concrete scenarios, and putting conditions before instructions.
- **Separate explanation, trade-offs, and story:** [Diátaxis Explanation](https://diataxis.fr/explanation) isolates conceptual understanding from step-by-step recipes, [MADR](https://adr.github.io/madr/) surfaces rejected alternatives and downsides, and [narrative technical blogging](https://jvns.ca/blog/2016/05/22/how-do-you-write-blog-posts/) hooks readers with real failures and crisp mental models.

## How the Six-Beat Template Works

<!-- TEMPLATE:how
prompts: [Add one visual (custom exported SVG/PNG diagram, illustration, screenshot, or table — or simple core `flowchart LR` Mermaid as lightweight fallback), then explain mechanics, rules, or story.]
visuals_guidance: "Prefer custom-authored diagrams, illustrations, screenshots, or comparison tables. When falling back to Mermaid, stick to core `flowchart LR` with plain quoted labels (`id[\"Plain Text\"]`) and simple `-->` arrows (no HTML line-break tags, parentheses, `&`, or quoted pipe labels)."
-->

One shared narrative flow lets an architecture explainer adapt smoothly into a team handbook or public blog post (shown here with a lightweight Mermaid fallback — prefer custom exported diagrams or illustrations in finished publications):

```mermaid
flowchart LR
    base["Six-Beat Spine"] --> tech["Technical Profile"]
    base --> gen["General Profile"]
    base --> blog["Blog Profile"]
    tech --> docs["Architecture and Repo Docs"]
    tech --> blog
    gen --> guides["Team Guides and Policies"]
    blog --> posts["Public Blog Posts"]
```

1. **Hook & Context (Beat 1):** Open with real tension, three scannable takeaways, and an optional context strip (GFM alert, plain blockquote, or custom callout).
2. **Why It Matters (Beat 2):** Show what breaks in practice and verify every primary claim inline before introducing mechanics.
3. **How It Works (Beat 3):** Lead with a custom visual or mental model, then walk through concrete structure, scenarios, or numbered code snippets.
4. **Trade-Offs & Boundaries (Beat 4):** Surface rejected alternatives and limits, or fold and omit this beat in any profile when unnecessary.
5. **Adapting & References (Beats 5–6):** Apply profile-specific guidance and close with a brief "See also" or References list.

### Portable Visual and Snippet Patterns

Embed custom-authored graphics with descriptive alt text (`![Alt text](path.svg)`), and explain non-obvious code lines using standard comments (`# 1.`, `// 1.`) paired with a regular numbered list so documents render reliably outside specialized site generators:

```markdown
<!-- 1. Prefer custom exported SVG/PNG diagrams or illustrations where visuals add clarity -->
![Six-beat flow from core spine to technical docs, guides, and blogs](assets/six-beat-flow.svg)
```

```yaml
# 1. Keep metadata title aligned with the single H1 heading
title: "Writing Clear, Engaging Documents"

# 2. Treat profile ranges and structure as flexible guidelines: technical | general | blog
profile: technical
```

1. Standard Markdown images work uniformly across static sites, GitHub, and blog editors while allowing full typographic control in dedicated design tools.
2. Keeping inline snippet numbers inside normal language comments avoids breaking local previews that reject generator-only extensions.

## Trade-Offs and Scope Boundaries

<!-- TEMPLATE:tradeoffs
prompts: [Contrast rejected options, downsides, and when to skip. Treat this beat as optional across all profiles when a topic has no genuine alternatives.]
-->

| Choice | Adopted Approach | Alternative | Rationale & Trade-Off |
| :--- | :--- | :--- | :--- |
| **Universal flexibility** | Six adaptable beats, breakable with rationale | Rigid per-format quotas | Balances consistent reader flow with freedom to trim, reorder, or omit sections that add fluff. |
| **Visuals & callouts** | Custom images/visuals + optional portable GFM | Custom generator tabs (`===`), `!!!`, `# (N)!` | Works identically across editors, blogs, and static sites, while letting teams use GFM alerts, custom callouts, or custom graphics freely. |
| **Selective citations** | Descriptive inline links first + brief Beat 6 list | Duplicate links or dense academic footnotes | Minimizes cognitive friction while keeping primary specs and studies one click away. |

> [!WARNING]
> **When Not to Use This Template**
> Use this narrative pyramid for conceptual explainers, guides, and narrative posts — keep step-by-step installation procedures, beginner tutorials, and exhaustive API/CLI lookup tables in dedicated task or reference pages instead.

## Adapting by Content Type

<!-- TEMPLATE:apply
prompts: [Use word-count ranges as directional guidelines only; adapt or omit sections whenever rationale warrants it, strip/adapt lines 1-9 for non-repo publishing, and remove `TEMPLATE:*` comments.]
-->

### Technical Profile

- **Scope & linking:** Prefer inline descriptive hyperlinks to primary specs, RFCs, benchmarks, and incidents (verified, never from memory), avoiding duplicate destination links per page and noting unexpected targets such as downloads; close with a brief "See also" section.
- **Directional lengths:** Focused topics work well with no fixed quota (often ~300–1,000 words when diagrams and code carry explanation); deep-dive tutorials typically land around ~1,400–1,800 words, and whitepapers ~1,250–3,000 words.

### General Profile

- **Scope & tone:** Write in direct second-person ("you") plain language organized around concrete scenarios, exceptions, and checklists; omit code snippets and trade-off tables whenever plain rules communicate faster.
- **Directional lengths:** Core web or product pages typically run ~200–600 words (~300+ avoids thin-content flags), while fuller team guides or handbooks often span ~600–1,500 words.

### Blog Profile

- **Scope & citations:** Lead with a real bug, surprising failure, or question, walk through the investigative path and custom visuals cleanly, and finish with portable takeaways. Anchor web sources inline on descriptive names or terms, include a clean end-of-post references list for deeper verification, and save formal citation styles (APA, MLA, Chicago) for academic or whitepaper essays.
- **Directional lengths:** Announcements often fit in ~400–1,000 words, opinion pieces ~1,000–1,500, standard posts or how-tos ~1,400–2,500, and exhaustive pillar guides ~3,000–5,000+ words — break any range when the story dictates.
- **External publishing cleanup:** When copying to Substack, Medium, Ghost, Notion, or a wiki, **strip or adapt lines 1–9 (YAML frontmatter and SPDX comments)** alongside all `TEMPLATE:*` blocks before publishing.

<!-- TEMPLATE:repo_publishing
optional: true
applies_when: "Target file lives inside a software repo or docs site; omit for standalone blogs or wikis."
-->

### Publishing in a Docs-as-Code Repository

- **Repository conventions:** Keep matching YAML `title` and SPDX headers per [REUSE 3.3](https://reuse.software/spec-3.3/), link variant/block/snapshot paths where behavior differs across options, run [Zensical strict builds](https://zensical.org/docs/), guard illustrative Python snippets with `<!-- skip: next -->`, and keep conceptual essays out of operational `llms-full.txt` feeds.

<!-- TEMPLATE:checklist
checks:
  - "All `TEMPLATE:*` comments deleted and placeholder text replaced."
  - "Outside REUSE-checked repos: lines 1-9 (frontmatter + SPDX) stripped or adapted."
  - "Every factual, incident, or benchmark claim links inline to a verified primary source (no memory citations, no duplicate targets per page)."
  - "Markdown uses portable syntax and custom visuals where helpful (Mermaid kept strictly optional)."
-->

## See Also & References

<!-- TEMPLATE:references
note: Keep closing links concise — related docs, foundational guides, or deeper sources not cluttering inline prose.
-->

- **Related documentation:** [PRD: Deep-Dive Documentation](../../plans/docs-deep-dives-prd.md) · [Concepts Hub](../../docs/concepts/index.md) · [Guides](../../docs/guides/index.md) · [Reference](../../docs/reference/index.md)
- **Additional editorial references:** [Microsoft Writing Style Guide Top 10 Tips](https://learn.microsoft.com/en-us/style-guide/top-10-tips-style-voice) · [GOV.UK Service Manual: Content Design](https://www.gov.uk/guidance/content-design)
