<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Web (Next.js) Example

The single-package Next.js showcase (rendered and tested locally; not published as a separate template repository). It renders the general size with a root Next.js static-export app (`src/`, `next.config.ts`) checked with strict TypeScript, oxlint, oxfmt, Vitest and Testing Library, Playwright with axe accessibility checks, a size-limit bundle budget, TypeDoc into the Zensical docs site, Lighthouse CI, and a hardened `Dockerfile`, Compose setup and GHCR image.

| Answer | Value |
| :-- | :-- |
| size | web |
| blocks | core, docs, web, oci |
| web_framework | next |
| registries | ghcr |
| pages | on |

```bash
mise run render web-next
cd .renders/web-next
mise run setup
mise run check
```
