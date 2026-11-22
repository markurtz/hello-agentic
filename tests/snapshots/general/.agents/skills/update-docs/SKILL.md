---
name: update-docs
description: Update the documentation site and its generated pages. Use when behavior, settings or commands change.
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-apache2.0 project
Managed by markurtz/template (version in .copier-answers.yml) — local edits are kept by copier update but may conflict
-->

# Update Docs

## Where Things Live

| Content | Source | Edit by hand? |
| :------ | :----- | :------------ |
| Guides, getting started, examples | `docs/**/*.md` | Yes |
| Community pages | Root files such as `CONTRIBUTING.md`, included by macros | Edit the root file |
| Configuration reference | `.env.example`, rendered at build time | Edit `.env.example` |
| `AGENTS.md`, `docs/agents/` | `mise run agents:gen` | No, run the task |
| `llms.txt`, `llms-full.txt` | The docs build | No, never committed |

## Build and Check

```bash
mise run docs:serve     # live preview
mise run docs:build     # strict build: any warning fails
mise run docs:test-int  # build, then check every link in the site
```

## Rules

- Document a new setting in `.env.example` with a comment line above it.
- Use relative links between pages; `rumdl` and the link check catch broken ones.
