---
name: web
description: Conventions for the Next.js web app in apps/web/. Use when you change the app, its components or its tests.
paths: ["apps/web/**"]
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot project
Managed by markurtz/hello-agentic (version in .copier-answers.yml) — local edits are kept by copier update but may conflict
-->

# Web App

## Layout

| Path | Holds |
| :--- | :---- |
| `apps/web/src/app/` | Routes; the site is a static export, so no server code |
| `apps/web/src/components/` | Components, one per file |
| `apps/web/src/lib/` | Plain TypeScript modules; TypeDoc documents them in `docs/api/ts/` (`mise run web:docs`) |
| `apps/web/tests/` | Vitest and Testing Library in jsdom; MSW fails any request a test did not expect |
| `apps/web/e2e/` | Playwright on the built site, with an explicit WCAG 2.2 AA axe scan per page |

## Rules

- Dependencies come from the catalog in `pnpm-workspace.yaml`: add the version there, then `"name": "catalog:"` in `package.json`. Packages must be at least 7 days old.
- TypeScript is strict, with `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, and `erasableSyntaxOnly`. No `any`, no non-null assertions to silence an error.
- Query elements by role and accessible name in tests; a new control needs an accessible name.
- The JavaScript and CSS budgets are `size-limit` in `package.json`; `mise run web:build` fails over them.
- oxlint and oxfmt format and lint (`mise run format`, `mise run lint`); do not add ESLint or Prettier configs.

## Verbs

`mise run web:serve` (dev server), `web:types`, `web:test-unit`, `web:cov`, `web:build`, `web:test-e2e`, `web:docs`.
