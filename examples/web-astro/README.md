<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Web (Astro) Example

The single-package Astro showcase (rendered and tested locally; not published as a separate template repository). It renders the general size with a root Astro static app (`src/`, `astro.config.mjs`) checked with strict TypeScript, oxlint, oxfmt, Vitest and Testing Library, Playwright with axe accessibility checks, a size-limit bundle budget, TypeDoc into the Zensical docs site and Lighthouse CI, without container publishing.

| Answer | Value |
| :-- | :-- |
| size | web |
| blocks | core, docs, web |
| web_framework | astro |
| pages | on |

```bash
mise run render web-astro
cd .renders/web-astro
mise run setup
mise run check
```
