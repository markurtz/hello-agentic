---
name: update-docs
description: Update the documentation site and its generated pages. Use when behavior, settings or commands change.
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
Managed by markurtz/template (version in .copier-answers.yml) — local edits are kept by copier update but may conflict
-->

# Update Docs

## Where Things Live

| Content | Source | Edit by hand? |
| :------ | :----- | :------------ |
| Getting started, guides, concepts, project pages | `docs/**/*.md` | Yes |
| The landing page | `docs/index.md` (install tabs come from the README's channels) | Yes |
| Project & community pages | `.github/*.md`, root files (`DEVELOPING.md`, `GOVERNANCE.md`, `MAINTAINERS.md`, `CHANGELOG.md`), included under `docs/project/` by macros | Edit the source file |
| `docs/reference/`, `docs/reference/packages/`, `docs/examples/` | `mise run docs:gen`, from `.env.example`, the code, package READMEs and `examples/` | No, edit the source |
| Python API (`reference/python/`) | Docstrings, through the api-autonav plugin at build time | Edit the docstrings |
| `AGENTS.md`, `docs/project/agents/` | `mise run agents:gen` | No, run the task |
| `llms.txt`, `llms-full.txt` (root copies) | `mise run docs:build` | No: rebuild and commit them; CI fails when they drift |
| The navigation | `nav` in `zensical.toml` | Yes: add every new page |

## Page Templates

Every page starts with frontmatter: a `title`, and a one-line `description` that feeds search, the social card and llms.txt. Then use the headings of its type:

| Type | Where | Headings |
| :--- | :---- | :------- |
| Tutorial | `getting-started/` | What you'll build, Prerequisites, Steps (numbered H2s), Next steps |
| How-to | `guides/` | Goal (one line), Before you start, Steps, Troubleshooting (optional), Related |
| Concept | `concepts/` | Overview, How it works, Trade-offs, Related (or `.config/docs/doc-template.md` when present) |
| Reference (hand-written) | `reference/` | Summary, then tables or `::: identifier` blocks |
| Example | `examples/<topic>/README.md` | What it shows, Run it (the mise command), Code, How it works; frontmatter adds `blocks` |
| Upgrade | `project/upgrade.md` | One H2 per major version: Breaking changes, Deprecations, Steps |

```markdown
---
title: Count the Words in a File
description: Get the word, character and line counts of a file or URL.
---

# Count the Words in a File

**Goal:** one sentence on what the reader gets done.

## Before You Start

## Steps

## Related
```

## Build and Check

```bash
mise run docs:serve     # docs:gen, then a live preview
mise run docs:build     # docs:gen, then a strict build: broken links and anchors fail
mise run docs:lint      # Vale prose lint (errors fail; warnings report)
mise run docs:prose     # Vale: spelling, terminology, and style (errors fail; warnings report)
mise run docs:test-e2e  # build (unless DOCS_E2E_SKIP_BUILD=1) and check local links and anchors
mise run docs:links     # build, then check every local link and anchor in the site
```

## Rules

- Document a new setting in `.env.example` with a comment line above it.
- Use relative links between pages; the strict build and `docs:links` catch broken ones.
- Write portable Markdown: avoid generator-only syntax (`!!!`, `???`, `===`, `# (N)!`), use GFM alerts (`> [!NOTE]`, `> [!WARNING]`) or blockquotes instead, and keep optional Mermaid fallbacks to core `flowchart LR` with plain quoted labels (no `<br/>`, parentheses, `&`, or quoted pipe labels).
- Strip all `<!-- TEMPLATE:* -->` comments before committing (`core:lint` rejects any left under `docs/**/*.md`).
- Add a word the spell check flags but is right to `.config/vale/styles/config/vocabularies/Project/accept.txt`.
- When a page moves after release, add the old path to `redirect_maps` in `zensical.toml`, so links keep working.
- For deep-dive concept tasks in repos that maintain `plans/worker-handoff.md` and `plans/research/TEMPLATE.md`, follow the 4-stage Research -> Reconcile -> Standardize -> Author workflow before writing the final concept doc.
