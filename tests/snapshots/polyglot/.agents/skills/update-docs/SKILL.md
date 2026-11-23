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
| Community pages | Root files such as `CONTRIBUTING.md`, included by macros | Edit the root file |
| `docs/reference/`, `docs/packages/`, `docs/examples/` | `mise run docs:gen`, from `.env.example`, the code, package READMEs and `examples/` | No, edit the source |
| Python API (`reference/python/`) | Docstrings, through the api-autonav plugin at build time | Edit the docstrings |
| `AGENTS.md`, `docs/community/agents/` | `mise run agents:gen` | No, run the task |
| `llms.txt`, `llms-full.txt` (root copies) | `mise run docs:build` | No: rebuild and commit them; CI fails when they drift |
| The navigation | `nav` in `zensical.toml` | Yes: add every new page |

## Page Templates

Every page starts with frontmatter: a `title`, and a one-line `description` that feeds search, the social card and llms.txt. Then use the headings of its type:

| Type | Where | Headings |
| :--- | :---- | :------- |
| Tutorial | `getting-started/` | What you'll build, Prerequisites, Steps (numbered H2s), Next steps |
| How-to | `guides/` | Goal (one line), Before you start, Steps, Troubleshooting (optional), Related |
| Concept | `concepts/` | Overview, How it works (a Mermaid diagram helps), Trade-offs, Related |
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
mise run docs:links     # build, then check every local link and anchor in the site
mise run docs:prose     # Vale: spelling and repeated words (warnings only)
```

## Rules

- Document a new setting in `.env.example` with a comment line above it.
- Use relative links between pages; the strict build and `docs:links` catch broken ones.
- Add a word the spell check flags but is right to `.config/vale/styles/config/vocabularies/Project/accept.txt`.
- When a page moves, add the old path to `redirect_maps` in `zensical.toml`, so links keep working.
