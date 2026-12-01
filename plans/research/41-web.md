<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T41` — The `web` Block: Next.js/Astro, a11y & Budgets

- **Task ID:** `T41` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/blocks/web.md`
- **Priority / Scope:** `P4` · `Blk`
- **Current Stage:** `Done`
- **Implementor:** `Antigravity`
- **Reviewer / Decision Sign-Off:** `Approved (2026-11-30 — DECISIONS: T41 CONFIRMED)`

> [!NOTE]
> **Preflight & Sync Record:** Initial Stage A–B audit executed on `2026-11-24` (refinement pass `2026-11-27`). Re-audited on `2026-11-30` on branch `implementation` after completed edits from `T01`–`T40` (with `T34` scheduled last), incorporating the staged CI overhaul, docs-only `previews.yml`, Stage 4 `web-test-e2e` static Lighthouse CI, `web:cov` + `TEST_CADENCE`, `bullfrogsec/bullfrog` egress firewall, and `T40` `node` catalog/Oxc updates. Pre-existing uncommitted changes on disk belong to `T33`–`T40` and are left untouched while awaiting maintainer confirmation on `D1.1`–`D4.2`.

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

Modern companion web apps and static documentation/product frontends converge on six core practices:

- **Static-first output eliminates runtime attack surface:** Generating pure HTML/CSS/JS via [Next.js Static Exports](https://nextjs.org/docs/app/guides/static-exports) (`output: "export"`) or [Astro static builds](https://astro.build/blog/astro-7/) (`output: "static"` with interactive islands) removes the Node.js server runtime, middleware execution, and live React Server Component (RSC) endpoints from production, eliminating entire classes of server-side vulnerabilities while remaining deployable to GitHub Pages with subpath `basePath`/`base`, `trailingSlash`, and `.nojekyll`.
- **Decoupled strict TypeScript checking with runtime-erasable syntax:** Teams configure `strict: true` alongside `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `verbatimModuleSyntax`, `isolatedModules`, and increasingly [`erasableSyntaxOnly`](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-8.html) (supported since TypeScript 5.8, Mar 2025, for native runtime type-stripping parity), and run type-checking independently of full production builds (`next typegen && tsc --noEmit` per [Next.js CLI docs](https://nextjs.org/docs/app/api-reference/cli/next), or `astro check` per [Astro CLI docs](https://docs.astro.build/en/reference/cli-reference/)).
- **Layered test pyramid with strict network isolation:** Fast JS unit/component tests run in [Vitest](https://vitest.dev/guide/browser/) + Testing Library + `jsdom` with [Mock Service Worker (MSW) v3](https://github.com/mswjs/msw/releases) failing any unhandled request (`onUnhandledFrame: "error"`), while real-browser E2E tests run against the *built static output* (not the dev server) using [Playwright](https://playwright.dev/docs/ci) with `forbidOnly: !!process.env.CI` and traces retained on failure.
- **Defense-in-depth accessibility targeting WCAG 2.2 AA:** Legal enforcement under the [European Accessibility Act (Directive 2019/882)](https://eur-lex.europa.eu/eli/dir/2019/882/oj) (effective `2025-06-28`) and the [US DOJ ADA Title II web rule](https://www.ada.gov/resources/2024-03-08-web-rule/) (requiring WCAG 2.1 AA with compliance deadlines extended on `2026-04-20` to `2027-04-26` / `2028-04-26`) makes [WCAG 2.2 Level AA](https://www.w3.org/TR/WCAG22/) the industry baseline. Because automated scans only catch `57.38%` of issues by volume ([Deque Automated Accessibility Coverage Report](https://www.deque.com/automated-accessibility-coverage-report/)), production teams pair static JSX linting ([Oxlint `jsx-a11y`](https://oxc.rs/docs/guide/usage/linter/plugins.html)), real-DOM [`@axe-core/playwright`](https://playwright.dev/docs/accessibility-testing) scans *explicitly tagged for `wcag22aa`*, [Lighthouse CI](https://github.com/GoogleChrome/lighthouse-ci/blob/main/docs/configuration.md) accessibility gates, and manual keyboard/screen-reader review.
- **Deterministic bundle budgets paired with Core Web Vitals gates:** Keeping client payloads bounded protects [Core Web Vitals](https://web.dev/articles/vitals) ([LCP](https://web.dev/articles/vitals) `<= 2.5s`, [INP](https://web.dev/articles/inp) `<= 200ms`, CLS `<= 0.1`). Teams enforce compressed byte limits on built artifacts in CI via [`size-limit`](https://github.com/ai/size-limit/blob/main/README.md) (`@size-limit/file` measures Brotli by default) and run multi-run [Lighthouse CI](https://github.com/GoogleChrome/lighthouse-ci/blob/main/docs/configuration.md) (`numberOfRuns` defaults to `3`) against preview deployments or static dist dirs.
- **Automated TypeScript API docs & deterministic CI telemetry opt-out:** [TypeDoc](https://typedoc.org/documents/Tags._packageDocumentation.html) generates HTML API documentation from `@packageDocumentation` / `@module` TSDoc comments on library modules, while disabling framework telemetry (`NEXT_TELEMETRY_DISABLED=1` per [Next.js Telemetry](https://nextjs.org/telemetry), `ASTRO_TELEMETRY_DISABLED=1` per [Astro CLI Reference](https://docs.astro.build/en/reference/cli-reference/)) prevents unexpected outbound connections in egress-restricted CI jobs.

### Current State of Repository Tools & Standards

All npm package versions, release dates, and deprecation statuses below were checked against the npm registry on `2026-11-24` (`https://registry.npmjs.org/<pkg>`). None of the pinned or latest versions carry an npm deprecation notice. Because `pnpm-workspace.yaml` enforces a 7-day supply-chain cooldown (`minimumReleaseAge: 10080`), packages released within 7 days of `2026-11-24` (after `2026-11-17`) are intentionally held back in pins until they clear the window.

| Tool / Package | Pinned Version (Release Date) | Latest Version (Release Date) | Deprecated? | Current Status & Replacement Notes |
| :--- | :--- | :--- | :--- | :--- |
| `next` | `16.4.6` (`2026-11-09`) | `16.4.6` (`2026-11-09`) | No | Current 16.4 line ([Next.js 16.4](https://nextjs.org/blog/next-16-4)); Turbopack default, React 19.3, `ensureStatic`. |
| `astro` | `7.4.12` (`2026-11-13`) | `7.4.13` (`2026-11-18`) | No | Current Astro 7 line ([Astro 7.0](https://astro.build/blog/astro-7/)); `7.4.13` inside 7-day cooldown. |
| `@astrojs/react` | `7.1.9` (`2026-11-13`) | `7.1.9` (`2026-11-13`) | No | Current React island integration for Astro 7. |
| `@astrojs/check` | `0.9.12` (`2026-10-21`) | `0.9.12` (`2026-10-21`) | No | Peer dep `typescript: "^5.0.0 \|\| ^6.0.0"` (blocks TS 7). |
| `react` / `react-dom` | `19.3.1` (`2026-10-14`) | `19.3.1` (`2026-10-14`) | No | Current React 19.3 release. |
| `@types/react` / `@types/react-dom` | `19.3.0` (`2026-09-09`) | `19.3.1` (`2026-11-24`) / `19.3.0` | No | `@types/react` `19.3.1` released today (`2026-11-24`). |
| `@types/node` | `26.6.6` (`2026-10-28`) | `26.6.7` (`2026-11-24`) | No | Current Node 26 LTS types. |
| `@vitejs/plugin-react` | `6.3.0` (`2026-11-09`) | `6.3.0` (`2026-11-09`) | No | Current Vitest/Vite React plugin. |
| `typescript` | `6.0.3` (`2026-04-16`) | `7.0.2` (`2026-07-08`) | No | [TS 6.0](https://devblogs.microsoft.com/typescript/announcing-typescript-6-0/) is the JS bridge release; [TS 7.0](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/) is the native Go port (~10x faster), blocked by `typedoc` & `@astrojs/check` peer deps. |
| `vitest` | `5.1.0` (`2026-11-02`) | `5.1.1` (`2026-11-18`) | No | Current Vitest 5 line; `5.1.1` inside 7-day cooldown. |
| `jsdom` | `31.0.1` (`2026-11-13`) | `31.0.1` (`2026-11-13`) | No | Current `jsdom` release. |
| `@testing-library/react` | `16.3.3` (`2026-08-27`) | `16.3.3` (`2026-08-27`) | No | Current React Testing Library release. |
| `@testing-library/dom` | `10.4.2` (`2026-09-13`) | `10.4.2` (`2026-09-13`) | No | Current DOM Testing Library release. |
| `@testing-library/jest-dom` | `7.0.1` (`2026-08-09`) | `8.0.0` (`2026-11-19`) | No | `8.0.0` released `2026-11-19` (<7-day cooldown). |
| `@testing-library/user-event` | `14.6.10` (`2026-11-12`) | `14.6.13` (`2026-11-18`) | No | `14.6.13` inside 7-day cooldown. |
| `msw` | `3.0.5` (`2026-11-11`) | `3.0.7` (`2026-11-18`) | No | MSW 3 (`3.0.0` on `2026-09-28`) replaced `onUnhandledRequest` with `onUnhandledFrame`. |
| `playwright` / `@playwright/test` | `1.65.1` (`2026-11-13`) | `1.65.1` (`2026-11-13`) | No | Current Playwright release. |
| `@axe-core/playwright` | `4.14.0` (`2026-10-15`) | `4.14.1` (`2026-11-24`) | No | Tracks `axe-core` `4.14.x` (`4.14.1` on `2026-11-16`); `target-size` (`wcag22aa`) disabled by default. |
| `size-limit` / `@size-limit/file` | `14.3.0` (`2026-10-22`) | `14.3.0` (`2026-10-22`) | No | Actively maintained by Evil Martians; Brotli by default. |
| `@lhci/cli` | `0.16.1` (`2026-11-11`) | `0.16.1` (`2026-11-11`) | No | Bundles `lighthouse` `13.6.0` (`2026-10-27`); requires `node >= 22.19.0`. |
| `typedoc` | `0.28.20` (`2026-07-05`) | `0.28.20` (`2026-07-05`) | No | Peer dep `typescript: 5.0.x .. 6.0.x` (does not yet support TS 7). |
| `oxlint` / `oxfmt` | `1.93.0` / `0.78.0` (`2026-11-09`) | `1.95.0` / `0.80.0` (`2026-11-23`) | No | Built-in `react`, `jsx-a11y`, `nextjs`, `vitest` plugins; latest inside 7-day cooldown. |

### Authoritative Specifications, Standards & Frameworks

- **[W3C WCAG 2.2 Recommendation](https://www.w3.org/TR/WCAG22/):** Published `2024-12-12`; backward-compatible with WCAG 2.0/2.1 and adds AA criteria including `2.4.11 Focus Not Obscured (Minimum)` and `2.5.8 Target Size (Minimum)`.
- **[European Accessibility Act — Directive (EU) 2019/882](https://eur-lex.europa.eu/eli/dir/2019/882/oj):** Enforced across EU member states from `2025-06-28` for covered consumer digital products and services.
- **[US DOJ ADA Title II Web Accessibility Rule](https://www.ada.gov/resources/2024-03-08-web-rule/):** Mandates WCAG 2.1 Level AA for state and local governments; an Interim Final Rule published `2026-04-20` extended compliance dates to `2027-04-26` (entities `>= 50,000` population) and `2028-04-26` (smaller entities).
- **[Core Web Vitals (`web.dev`)](https://web.dev/articles/vitals) & [Interaction to Next Paint (INP)](https://web.dev/articles/inp):** Defines "Good" field thresholds as `LCP <= 2.5s`, `INP <= 200ms`, and `CLS <= 0.1`.
- **[Next.js Static Exports](https://nextjs.org/docs/app/guides/static-exports), [`next typegen`](https://nextjs.org/docs/app/api-reference/cli/next), [`not-found.js`](https://nextjs.org/docs/app/api-reference/file-conventions/not-found), [`reactStrictMode`](https://nextjs.org/docs/app/api-reference/config/next-config-js/reactStrictMode) & [Telemetry](https://nextjs.org/telemetry):** Specifies `output: "export"`, `images: { unoptimized: true }` for static hosts, standalone route typegen via `next typegen && tsc --noEmit`, static `404.html` generation via `not-found.tsx`, App Router defaulting `reactStrictMode` to `true`, and `NEXT_TELEMETRY_DISABLED=1`.
- **[Astro 6.0](https://astro.build/blog/astro-6/), [Astro 7.0](https://astro.build/blog/astro-7/), [GitHub Pages Deploy](https://docs.astro.build/en/guides/deploy/github/) & [CLI Reference](https://docs.astro.build/en/reference/cli-reference/):** Documents `output: "static"`, `base` / `trailingSlash` for subpath hosting, `astro check`, `ASTRO_TELEMETRY_DISABLED=1`, Astro 6's built-in CSP and Fonts APIs (`2026-03-10`), and Astro 7's Rust compiler and Vite 8 / Rolldown bundler (`2026-06-22`).
- **[TypeScript 6.0](https://devblogs.microsoft.com/typescript/announcing-typescript-6-0/), [TypeScript 7.0](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/) & [TypeScript 5.8 (`erasableSyntaxOnly`)](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-8.html):** Establishes TS 6.0 (`2026-03-23`) as the final JS-based bridge release and TS 7.0 (`2026-07-08`) as the ~10x faster native Go compiler, alongside `erasableSyntaxOnly` for erasable-only syntax.
- **[Deque `axe-core` API](https://raw.githubusercontent.com/dequelabs/axe-core/develop/doc/API.md), [Rule Descriptions](https://raw.githubusercontent.com/dequelabs/axe-core/develop/doc/rule-descriptions.md) & [`target-size.json`](https://raw.githubusercontent.com/dequelabs/axe-core/develop/lib/rules/target-size.json):** Confirms `wcag22aa` rules (`target-size`) carry `"enabled": false` by default and must be explicitly requested via `withTags`.
- **[Playwright CI](https://playwright.dev/docs/ci) & [Accessibility Testing](https://playwright.dev/docs/accessibility-testing):** Recommends explicit `.withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', ...])` with `AxeBuilder`, `forbidOnly`, and notes that caching Playwright browser binaries on Linux often offers little net gain over fresh downloads because OS dependencies are not cached.
- **[Vitest Browser Mode](https://vitest.dev/guide/browser/), [`size-limit`](https://github.com/ai/size-limit/blob/main/README.md), [Lighthouse CI Configuration](https://github.com/GoogleChrome/lighthouse-ci/blob/main/docs/configuration.md), [TypeDoc `@packageDocumentation`](https://typedoc.org/documents/Tags._packageDocumentation.html) & [Oxc Docs](https://oxc.rs/docs/guide/usage/linter/plugins.html):** Govern component test environments, Brotli/Gzip file budgets, multi-run LHCI assertions, TSDoc file tags, and Rust-native linting/formatting.

### Common Production Setups & Alternatives Not Chosen

| Area | Template Choice | Main Alternatives (Verified Latest) | Strongest Case for the Alternative | When Template Choice Wins |
| :--- | :--- | :--- | :--- | :--- |
| **App Framework** | **Next.js (`16.4.6`)** or **Astro (`7.4.12`)**, static export to `out/` | **React Router** (`8.5.3`, `2026-11-24`), **TanStack Start** (`1.169.7`, `2026-11-19`), **SvelteKit `adapter-static`** (`4.0.1`, `2026-10-29`), **Nuxt** (`4.7.0`, `2026-11-23`) | TanStack Start provides full-stack type-safe routing + static crawling; SvelteKit produces smaller compiled bundles; React Router v7/v8 avoids Next.js RSC complexity. | Next.js and Astro have the broadest ecosystem adoption and dual coverage (React SPA/RSC-build ergonomics vs. zero-JS islands), plus native Tauri static-bundle compatibility. |
| **Unit / Component Runtime** | **Vitest + Testing Library + `jsdom` (`31.0.1`) + MSW (`3.0.5`)** | **Vitest Browser Mode** (`@vitest/browser` `5.1.1` + `vitest-browser-react` `2.3.0`, `2026-09-04`) or **`happy-dom`** (`21.0.4`, `2026-10-20`) | Vitest Browser Mode executes real CSS layout, visibility, and CDP user events rather than simulated `jsdom` nodes; `happy-dom` is faster in Node than `jsdom`. | `jsdom` runs in seconds inside `stage-functional` without browser binaries, while Playwright + `axe-core` already tests real Chromium layout and styles in `stage-build`. |
| **E2E & A11y Runner** | **Playwright (`1.65.1`) + `@axe-core/playwright` (`4.14.0`)** | **Cypress** (`16.3.0`, `2026-11-10`), **WebdriverIO** (`10.2.0`, `2026-11-06`), **Pa11y** (`10.0.0`, `2026-08-28`) | Cypress offers interactive time-travel debugging; WebdriverIO targets cross-vendor WebDriver BiDi and mobile; Pa11y focuses on single-CLI HTML_CodeSniffer + axe URL audits. | Playwright shares the Chromium toolchain already used by `wasm` Vitest browser tests, runs natively against static HTML, and embeds `axe-core` directly in functional E2E specs. |
| **Performance & Size Gates** | **`size-limit` (`14.3.0`) + `@lhci/cli` (`0.16.1`)** | **Unlighthouse** (`0.20.0`, `2026-11-20`), or **LHCI `staticDistDir`** in PR CI instead of `previews.yml` | Unlighthouse crawls and scores an entire site's routes in one pass; `lhci --collect.staticDistDir` scores *every* PR (including forks/bots) without waiting on GitHub Pages propagation. | `size-limit` gives immediate local/CI pass-fail feedback on `web:build`, while live-URL LHCI tests the real GitHub Pages CDN/subpath deployment. |
| **TypeScript API Docs** | **TypeDoc (`0.28.20`)** HTML to `docs/api/ts/` | **Microsoft API Extractor** (`7.60.1`, `2026-10-30`) or **`typedoc-plugin-markdown`** (`4.14.1`, `2026-10-19`) | API Extractor produces `.api.md` diffable public-API reports and enforces release tags; `typedoc-plugin-markdown` renders into Zensical Markdown with unified search/theme. | Standalone TypeDoc HTML avoids Markdown generator friction and cross-tool AST breakage while linking cleanly from `docs/reference/ts.md`. |
| **Lint & Format** | **Oxlint (`1.93.0`) + Oxfmt (`0.78.0`)** | **ESLint (`eslint-plugin-astro` / `typescript-eslint`) + Prettier** or **Biome** (`2.6.8`) | ESLint + `eslint-plugin-astro` lints `.astro` template markup; Biome adds CSS linting and formatting in one binary. | Oxc matches Rust-speed CI checks across `wasm`, `web`, and `contract` with native `react`, `jsx-a11y`, and `nextjs` plugins, letting `astro check` handle `.astro` templates. |

### Open-Source Benchmarks (Read Directly from Repository Files)

Seven active open-source repositories were inspected directly from their raw configuration files on `2026-11-24`:

1. **[`withastro/starlight`](https://github.com/withastro/starlight)** ([`tsconfig.json`](https://raw.githubusercontent.com/withastro/starlight/main/tsconfig.json), [`package.json`](https://raw.githubusercontent.com/withastro/starlight/main/package.json)): Extends `astro/tsconfigs/strictest`, runs `astro check --minimumSeverity warning --noSync`, pins `typescript: ^6.0.3`, and enforces granular `size-limit` + `@size-limit/file` budgets with `gzip: true` per asset class (`/index.html` `7 kB`, `/_astro/*.js` `27 kB`, `/_astro/*.css` `16.75 kB`).
2. **[`withastro/docs`](https://github.com/withastro/docs)** ([`astro.config.ts`](https://raw.githubusercontent.com/withastro/docs/main/astro.config.ts), [`tsconfig.json`](https://raw.githubusercontent.com/withastro/docs/main/tsconfig.json), [`package.json`](https://raw.githubusercontent.com/withastro/docs/main/package.json)): Runs Astro 7 (`^7.4.2`) with `@astrojs/check: ^0.9.12`, `typescript: 6.0.3`, PR preview URL resolution from `GITHUB_HEAD_REF`, and `astro check` as a dedicated script.
3. **[`biomejs/website`](https://github.com/biomejs/website)** ([`astro.config.ts`](https://raw.githubusercontent.com/biomejs/website/main/astro.config.ts), [`tsconfig.json`](https://raw.githubusercontent.com/biomejs/website/main/tsconfig.json), [`package.json`](https://raw.githubusercontent.com/biomejs/website/main/package.json), [`playwright.config.ts`](https://raw.githubusercontent.com/biomejs/website/main/playwright.config.ts)): Pairs Astro 7 + `@astrojs/react` (`7.1.9`) + `@astrojs/check` (`0.9.12`) with `astro/tsconfigs/strictest` plus `"erasableSyntaxOnly": true`, and runs Playwright (`forbidOnly`, `retries: process.env.CI ? 2 : 0`) with `@axe-core/playwright`.
4. **[`primer/react`](https://github.com/primer/react)** ([`package.json`](https://raw.githubusercontent.com/primer/react/main/package.json), [`playwright.config.ts`](https://raw.githubusercontent.com/primer/react/main/playwright.config.ts), [`e2e/matchers/toHaveNoViolations.ts`](https://raw.githubusercontent.com/primer/react/main/e2e/matchers/toHaveNoViolations.ts), [`e2e/test-helpers/themes.ts`](https://raw.githubusercontent.com/primer/react/main/e2e/test-helpers/themes.ts)): Combines Vitest, `size-limit`, and Playwright (`reducedMotion: 'reduce'`, `forbidOnly`) with a custom `axe-core` matcher tested across 9 light, dark, high-contrast, and colorblind themes.
5. **[`nodejs/nodejs.org`](https://github.com/nodejs/nodejs.org)** ([`apps/site/next.config.mjs`](https://raw.githubusercontent.com/nodejs/nodejs.org/main/apps/site/next.config.mjs), [`apps/site/tsconfig.json`](https://raw.githubusercontent.com/nodejs/nodejs.org/main/apps/site/tsconfig.json), [`apps/site/package.json`](https://raw.githubusercontent.com/nodejs/nodejs.org/main/apps/site/package.json)): Uses `pnpm` `catalog:`, conditional static export (`ENABLE_STATIC_EXPORT`), `basePath`, `images: { unoptimized: ENABLE_STATIC_EXPORT }`, `typedRoutes: true`, `reactCompiler: true`, and `lint:types: "next typegen && tsc --noEmit"`.
6. **[`shadcn-ui/ui`](https://github.com/shadcn-ui/ui)** ([`apps/v4/next.config.mjs`](https://raw.githubusercontent.com/shadcn-ui/ui/main/apps/v4/next.config.mjs), [`apps/v4/tsconfig.json`](https://raw.githubusercontent.com/shadcn-ui/ui/main/apps/v4/tsconfig.json), [`apps/v4/package.json`](https://raw.githubusercontent.com/shadcn-ui/ui/main/apps/v4/package.json)): Runs Next.js App Router with `strict: true`, `.next/types/**/*.ts` and `.next/dev/types/**/*.ts` in `tsconfig.json` `include`, and `optimizePackageImports` to keep client bundles lean.
7. **[`tailwindlabs/tailwindcss.com`](https://github.com/tailwindlabs/tailwindcss.com)** ([`next.config.ts`](https://raw.githubusercontent.com/tailwindlabs/tailwindcss.com/main/next.config.ts), [`tsconfig.json`](https://raw.githubusercontent.com/tailwindlabs/tailwindcss.com/main/tsconfig.json), [`package.json`](https://raw.githubusercontent.com/tailwindlabs/tailwindcss.com/main/package.json)): Uses Next.js 16 with TypeScript `next.config.ts`, `strict: true`, React 19, and `.next/types` + `.next/dev/types` includes.

### Failure Modes, Incidents & Empirical Evidence

- **[`CVE-2025-55182` / `GHSA-fv66-9v8q-g76r` ("React2Shell", `2025-12-03`, CVSS 10.0, CISA KEV)](https://react.dev/blog/2025/12/03/critical-security-vulnerability-in-react-server-components):** Pre-authentication remote code execution in React Server Components Flight protocol (`react-server-dom-{webpack,parcel,turbopack}` `19.0`–`19.2.0`; [OSV entry](https://api.osv.dev/v1/vulns/CVE-2025-55182)). Pure static exports (`output: "export"`) have no running Node.js server or RSC payload endpoint in production and are structurally immune to runtime exploitation.
- **[`CVE-2025-29927` / `GHSA-f82v-jwr5-mffw` (`2025-03-21`, CVSS 9.1)](https://api.osv.dev/v1/vulns/GHSA-f82v-jwr5-mffw):** Authorization bypass in self-hosted Next.js middleware via `x-middleware-subrequest` header spoofing. Static exports disallow middleware/proxy execution at build time, eliminating the exposure class.
- **[WebAIM Million 2026 Report](https://webaim.org/projects/million/):** Across the top 1,000,000 home pages, `95.9%` exhibited detectable WCAG 2 failures (regressing from `94.8%` in 2025), averaging `56.1` errors per page.
- **[Deque Automated Accessibility Coverage Report](https://www.deque.com/automated-accessibility-coverage-report/):** Across `2,000` audits totaling `~300,000` issues, automated `axe` rules detected `57.38%` of real-world issues by volume — proving automation catches over half of user friction, while leaving ~`43%` (keyboard flows, semantic order, screen-reader behavior) to manual/AT verification.
- **Compiler & Bundler Benchmarks:** [Astro 7.0](https://astro.build/blog/astro-7/) (`2026-06-22`) measured `15–61%` faster builds after moving to Vite 8 / Rolldown and a Rust compiler/Markdown pipeline; [TypeScript 7.0](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/) (`2026-07-08`) delivered ~`10x` faster type-checking via its native Go compiler.

### What Changed in the Last 12 Months (`2025-11-24` to `2026-11-24`)

- **Dec 2025:** `CVE-2025-55182` (CVSS 10.0) hit React Server Components, reinforcing the security value of pure static exports when apps do not need SSR.
- **Mar 2026:** [Astro 6.0](https://astro.build/blog/astro-6/) (`2026-03-10`) shipped a Vite Environment API dev server, built-in Fonts API, and stable Content Security Policy API; [TypeScript 6.0](https://devblogs.microsoft.com/typescript/announcing-typescript-6-0/) (`2026-03-23`) shipped as the final JS-compiler bridge release.
- **Apr 2026:** US DOJ [ADA Title II IFR](https://www.ada.gov/resources/2024-03-08-web-rule/) (`2026-04-20`) extended public-entity WCAG 2.1 AA compliance deadlines to `2027-04-26` / `2028-04-26`.
- **Jun–Jul 2026:** [Astro 7.0](https://astro.build/blog/astro-7/) (`2026-06-22`) introduced its Rust compiler and Vite 8 / Rolldown; [TypeScript 7.0](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/) (`2026-07-08`) shipped the native Go compiler (~10x faster), while `typedoc` (`0.28.20`) and `@astrojs/check` (`0.9.12`) remained on `typescript` `<= 6.0.x` peer dependencies.
- **Sep–Nov 2026:** Vitest `5.0` (`2026-09-03`) and `5.1`, `size-limit` `14.0` (`2026-09-15`), and MSW `3.0` (`2026-09-28`, renaming `onUnhandledRequest` to `onUnhandledFrame`) landed; [Next.js 16.4](https://nextjs.org/blog/next-16-4) (`2026-10-06`) added `ensureStatic` and React 19.3 support; `@lhci/cli` `0.16.0` (`2026-11-02`) / `0.16.1` (`2026-11-11`) adopted Lighthouse `13.6.0` and `node >= 22.19.0`; WebAIM Million 2026 documented an error-rate uptick to `95.9%`.

### PRD Task Row Audit (`plans/docs-deep-dives-prd.md`)

Comparing row `T41` (`plans/docs-deep-dives-prd.md:201`) against the verified sources and repository files revealed four inaccuracies/omissions:

1. **Path assumption (`apps/web/`):** The row lists `apps/web/`, which is true only when `primary != 'web'`; when `primary = web`, `block_folders['web']` is `.` (repo root).
2. **Conditional Pages & Lighthouse scope:** The row states "Pages `/app/`" and "Lighthouse a11y `>= 0.95`" unconditionally, but both exist **only** when `'docs' in enabled_blocks and pages` (and `TypeDoc` links into `docs/`).
3. **WCAG claim vs. `axe-core` default:** The row lists "Playwright + `axe` WCAG", while `e2e/home.spec.ts.jinja` calls `.analyze()` with no `withTags(...)`, omitting WCAG 2.2 AA (`target-size`) despite `ACCESSIBILITY.md` committing to WCAG 2.2 AA.
4. **Omitted core tools:** The row omits `MSW 3` (`onUnhandledFrame`), `jsdom`, and `oxlint` (`react`, `jsx-a11y`, `nextjs` plugins), which are central to `web`'s quality/test gates.

### Verified Primary Sources & General References

| Source / Spec | Type | URL | Accessed | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- |
| W3C WCAG 2.2 Recommendation | Spec | `https://www.w3.org/TR/WCAG22/` | `2026-11-24` | WCAG 2.2 (`2024-12-12`) AA criteria (`2.4.11`, `2.5.8`) |
| EU Directive 2019/882 (EAA) | Law | `https://eur-lex.europa.eu/eli/dir/2019/882/oj` | `2026-11-24` | European Accessibility Act enforcement date `2025-06-28` |
| US DOJ ADA Title II Web Rule | Gov | `https://www.ada.gov/resources/2024-03-08-web-rule/` | `2026-11-24` | WCAG 2.1 AA mandate; `2026-04-20` IFR deadlines `2027-04-26` / `2028-04-26` |
| WebAIM Million 2026 | Study | `https://webaim.org/projects/million/` | `2026-11-24` | `95.9%` home pages with WCAG 2 errors (`56.1` avg/page in 2026; `94.8%` in 2025) |
| Deque Coverage Report | Study | `https://www.deque.com/automated-accessibility-coverage-report/` | `2026-11-24` | `57.38%` of issues detected by volume across `2,000` audits / `300,000` issues |
| `axe-core` API & Rules & `target-size.json` | Docs/Code | `https://raw.githubusercontent.com/dequelabs/axe-core/develop/doc/API.md` | `2026-11-24` | `runOnly`/`withTags` filtering; `wcag22aa` `target-size` disabled by default (`rule-descriptions.md`, `lib/rules/target-size.json`) |
| `@axe-core/playwright` README | Docs | `https://raw.githubusercontent.com/dequelabs/axe-core-npm/develop/packages/playwright/README.md` | `2026-11-24` | `AxeBuilder` chainable API and SemVer alignment with `axe-core` |
| Playwright Accessibility & CI Docs | Docs | `https://playwright.dev/docs/accessibility-testing` | `2026-11-24` | Explicit `withTags()` WCAG guidance; CI browser caching caveats (`https://playwright.dev/docs/ci`) |
| Core Web Vitals & INP (`web.dev`) | Docs | `https://web.dev/articles/vitals` | `2026-11-24` | Thresholds `LCP <= 2.5s`, `INP <= 200ms` (`https://web.dev/articles/inp`), `CLS <= 0.1` |
| Next.js Static Exports | Docs | `https://nextjs.org/docs/app/guides/static-exports` | `2026-11-24` | `output: "export"`, `trailingSlash`, `images.unoptimized`, unsupported server features |
| Next.js 16 & 16.4 Blogs | Release | `https://nextjs.org/blog/next-16` | `2026-11-24` | Next 16 Turbopack/React Compiler/`proxy.ts`; Next 16.4 (`https://nextjs.org/blog/next-16-4`) `ensureStatic` & React 19.3 |
| Next.js CLI, `not-found`, `reactStrictMode`, Telemetry | Docs | `https://nextjs.org/docs/app/api-reference/cli/next` | `2026-11-24` | `next typegen`, `not-found.js` (`404.html`), `reactStrictMode` default `true`, `NEXT_TELEMETRY_DISABLED=1` (`https://nextjs.org/telemetry`) |
| Astro 6.0 & 7.0 Blogs | Release | `https://astro.build/blog/astro-7/` | `2026-11-24` | Astro 6 (`2026-03-10`, `https://astro.build/blog/astro-6/`) CSP/Fonts; Astro 7 (`2026-06-22`) Rust compiler + Vite 8/Rolldown (`15–61%` faster) |
| Astro GitHub Pages & CLI Docs | Docs | `https://docs.astro.build/en/guides/deploy/github/` | `2026-11-24` | `base`/`site` static deploy; `astro check` & `ASTRO_TELEMETRY_DISABLED` (`https://docs.astro.build/en/reference/cli-reference/`) |
| TypeScript 6.0 & 7.0 Announcements | Release | `https://devblogs.microsoft.com/typescript/announcing-typescript-6-0/` | `2026-11-24` | TS 6.0 (`2026-03-23`) JS bridge; TS 7.0 (`2026-07-08`, `https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/`) native Go ~10x speedup |
| Vitest Browser Mode Docs | Docs | `https://vitest.dev/guide/browser/` | `2026-11-24` | Real-browser component tests vs. simulated `jsdom` |
| MSW Releases | Release | `https://github.com/mswjs/msw/releases` | `2026-11-24` | MSW `3.0.0`–`3.0.7` (`onUnhandledFrame` replacement) |
| `size-limit` README | Docs | `https://raw.githubusercontent.com/ai/size-limit/main/README.md` | `2026-11-24` | `@size-limit/file` defaults to Brotli, supports `gzip: true` |
| Lighthouse CI Docs & `package.json` | Docs/Code | `https://raw.githubusercontent.com/GoogleChrome/lighthouse-ci/main/docs/configuration.md` | `2026-11-24` | `numberOfRuns` (`3`), `target: "filesystem"`, `staticDistDir`, `node >= 22.19.0` & Lighthouse `13.6.0` |
| TypeDoc Docs, `CHANGELOG.md`, `package.json` | Docs/Code | `https://typedoc.org/documents/Tags._packageDocumentation.html` | `2026-11-24` | `@packageDocumentation` / `@module` rules; TS `<= 6.0.x` peer dep in `0.28.20` |
| Oxc Linter & Formatter Docs | Docs | `https://oxc.rs/docs/guide/usage/linter/plugins.html` | `2026-11-24` | Native `react`, `jsx-a11y`, `nextjs` plugins; JS/TS/JSON scope |
| React Security Advisory (`CVE-2025-55182`) & OSV | Advisory | `https://react.dev/blog/2025/12/03/critical-security-vulnerability-in-react-server-components` | `2026-11-24` | `CVE-2025-55182` (`2025-12-03`, CVSS 10.0) & `GHSA-f82v-jwr5-mffw` / `CVE-2025-29927` (`https://api.osv.dev/v1/vulns/GHSA-f82v-jwr5-mffw`) |
| npm Registry Metadata API | Registry | `https://registry.npmjs.org/` | `2026-11-24` | Exact release dates, latest versions, peer deps, deprecation status for all listed packages |
| OSS Reference Configs (7 Repos) | Code | `https://github.com/withastro/starlight` (plus `withastro/docs`, `biomejs/website`, `primer/react`, `nodejs/nodejs.org`, `shadcn-ui/ui`, `tailwindlabs/tailwindcss.com`) | `2026-11-24` | Direct inspection of raw `package.json`, `tsconfig.json`, `next.config.*`, `astro.config.ts`, `playwright.config.ts`, and axe matchers |

### Unverified Leads

1. **`CVE-2025-66478`:** Mentioned in secondary search summaries as Next.js's downstream CVE tracking ID for `CVE-2025-55182`; `https://api.osv.dev/v1/vulns/CVE-2025-66478` returned HTTP 404 and the unauthenticated GitHub Advisories API returned HTTP 403 rate limit. Not cited elsewhere in this brief.
2. **HTTP Archive Web Almanac 2025/2026 JavaScript chapter:** `https://almanac.httparchive.org/en/2025/javascript` returned HTTP 404, and exact 2024 median mobile/desktop JavaScript KB figures were not retrieved verbatim from the 2024 chapter HTML. Not cited elsewhere in this brief.
3. **`TypeStrong/typedoc#3098` live discussion status:** `https://api.github.com/repos/TypeStrong/typedoc/issues/3098` returned HTTP 403 rate limit; TypeDoc's TypeScript 6.0.x ceiling was verified directly from `TypeStrong/typedoc/master/package.json` instead.

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts (`2026-11-30` Post-T40 Sync)

- `blocks/web/block.toml`, `blocks/web/mise.toml.jinja`, `blocks/web/tools.toml.jinja`, `blocks/web/ci/{quality,functional,build,e2e}.yml.jinja`
- `blocks/node/block.toml`, `blocks/node/mise.toml.jinja`, `blocks/node/tools.toml.jinja`
- `template/{% if 'web' in enabled_blocks %}{{ block_folders['web'] }}{% endif %}/package.json.jinja`, `tsconfig.json.jinja`, `lighthouserc.json.jinja`, `playwright.config.ts.jinja`, `vitest.config.ts.jinja`, `typedoc.json.jinja`, `{% if block_folders['web'] != '.' %}README.md{% endif %}.jinja`, `{% if web_framework == 'next' %}next.config.ts{% endif %}.jinja`, `{% if web_framework == 'astro' %}astro.config.mjs{% endif %}.jinja`
- `template/{% if 'web' in enabled_blocks %}{{ block_folders['web'] }}{% endif %}/src/components/TextStats.tsx.jinja`, `src/lib/{site,stats}.ts.jinja`, `src/lib/{% if 'contract' in enabled_blocks %}api.ts{% endif %}.jinja`, `src/site.json.jinja`, `src/{% if web_framework == 'next' %}app{% endif %}/{globals.css,layout.tsx,page.tsx}.jinja`, `src/{% if web_framework == 'astro' %}pages{% endif %}/{404,index}.astro.jinja`, `src/{% if web_framework == 'astro' %}styles{% endif %}/globals.css.jinja`
- `template/{% if 'web' in enabled_blocks %}{{ block_folders['web'] }}{% endif %}/tests/{TextStats.test.tsx,setup.ts,setup.test.ts,stats.test.ts}.jinja`, `e2e/{home.spec.ts,serve.mjs}.jinja`
- `template/{% if 'node' in enabled_blocks %}pnpm-workspace.yaml{% endif %}.jinja`, `template/.config/{% if 'node' in enabled_blocks %}oxlintrc.json{% endif %}.jinja`, `template/.config/mise/conf.d/{% if 'web' in enabled_blocks %}web.toml{% endif %}.jinja`
- `template/.github/workflows/{ci,pr,main,nightly,weekly,previews,pr-report}.yml.jinja`, `includes/ci.jinja`
- `template/.agents/skills/{% if 'web' in enabled_blocks %}web{% endif %}/SKILL.md.jinja`, `template/.github/ACCESSIBILITY.md.jinja`, `template/.env.example.jinja`, `template/.config/mise/config.toml.jinja`, `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/reference/{% if 'web' in enabled_blocks %}ts.md{% endif %}.jinja`, `template/.config/mise/tasks/{node/{lint,format},docs/_pages.sh}.jinja`, `docs/concepts/blocks/node.md`, `docs/concepts/workflows/post-merge-and-preview-workflows.md`, `docs/concepts/index.md`
- `extensions/blocks.py`, `tests/integration/test_render_structure.py`, `tests/renders/test_render_verbs.py`

> [!NOTE]
> **Live-Disk Cross-Task Updates Verified `2026-11-30` (Post-T01–T40):**
>
> 1. **Stage 4 `web-test-e2e` Split & Static Lighthouse CI Live (`T10`/`T11`/`T29`):** `blocks/web/ci/build.yml.jinja` now builds `out/`, enforces `size-limit`, and uploads `web-out` (`retention-days: 1`). New `blocks/web/ci/e2e.yml.jinja` downloads `web-out`, installs Chromium, runs `WEB_E2E_SKIP_BUILD=1 mise run web:test-e2e`, runs `lhci autorun --collect.staticDistDir=./out` (`lighthouserc.json.jinja` already sets `"upload": {"target": "filesystem", "outputDir": ".lighthouseci"}`), posts scores to `$GITHUB_STEP_SUMMARY`, and uploads `playwright-report` (on failure) and `lighthouse` (14 days).
> 2. **`previews.yml` Now Docs-Only (`G4` Superseded / Resolved):** `template/.github/workflows/{% if 'docs' in enabled_blocks and pages %}previews.yml{% endif %}.jinja` no longer previews `web` apps or runs a `lighthouse` job; `web:preview` was removed from `blocks/web/mise.toml.jinja` (keeping `web:deploy --push` in `main.yml`); `README.md.jinja:20` already states `web-test-e2e` runs Lighthouse CI. Only one stale summary clause in `docs/concepts/index.md:65` still mentions unprivileged Lighthouse CI on `previews.yml`.
> 3. **Zero-SaaS Egress Firewall (`bullfrogsec/bullfrog`):** `includes/ci.jinja` replaced StepSecurity Harden-Runner with open-source [`bullfrogsec/bullfrog`](https://github.com/bullfrogsec/bullfrog) (`egress-policy: audit` in CI stages; `egress-policy: block` + granular allowlists + `disable_sudo=true` in `main.yml`).
> 4. **Coverage (`web:cov` + PR `diff-cover`) & `TEST_CADENCE`:** `blocks/web/mise.toml.jinja`, `vitest.config.ts.jinja` (`@vitest/coverage-v8`), `e2e/home.spec.ts.jinja` (`@smoke` / `@sanity`), `blocks/web/ci/functional.yml.jinja`, `nightly.yml.jinja`, and `weekly.yml.jinja` filter suites by `TEST_CADENCE` (`pr`/`main`/`nightly`/`weekly`) and feed `.coverage-baseline.json` (`0.5`-point deadband).
> 5. **`T40` `node` Block Upgrades:** `pnpm-workspace.yaml.jinja` enforces `catalogMode: strict`, `catalogPrune: true`, `minimumReleaseAge: 10080`, `strictDepBuilds: true`, `blockExoticSubdeps: true`, and `trustPolicy: no-downgrade` (`trustPolicyIgnoreAfter: 10080`); `oxlint 1.95.0` moved to `mise` (`blocks/node/tools.toml.jinja`); `oxlintrc.json.jinja` sets `es2026: true` and `settings.next.rootDir`.

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup (`2026-11-30`) | Gap / Status | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Static Export & Subpath** | Static export (`output: "export"` / `"static"`), `basePath`/`base`, `trailingSlash`, `.nojekyll` | `next.config.ts.jinja:14-23` (`output: "export"`, `basePath`, `trailingSlash: true`, `images: { unoptimized: true }`); `astro.config.mjs.jinja:16-27` (`output: "static"`, `outDir: "out"`, `trailingSlash: "always"`); `typedRoutes` omitted and redundant `reactStrictMode: true` set | **Minor (`G7` — Aligned `D2.4: A`)** | `typedRoutes` catches broken `<Link>` hrefs at `web:types` (`next typegen && tsc`) |
| **404 Handling** | Branded static `404.html` matching `basePath` / `BASE_URL`, verified in E2E | Astro renders `404.astro.jinja`; Next.js has no `not-found.tsx.jinja` and emits Next's default 404; no E2E 404 route test | **Minor (`G5` — Confirm `D2.2: B1`/`B2`)** | Adding `not-found.tsx` + shared 404 E2E verifies `404.html` serving and accessibility on both frameworks |
| **Telemetry & Egress** | Disable framework telemetry in CI/egress-blocked environments | No `NEXT_TELEMETRY_DISABLED` or `ASTRO_TELEMETRY_DISABLED` in `blocks/web/`; `main.yml.jinja:56,86` runs `web:deploy` under `bullfrog` `egress-policy: block` | **Moderate (`G2` — Aligned `D1.2: A`)** | Two lines in `blocks/web/env.toml.jinja` silence telemetry across all local and CI runs |
| **TypeScript Strictness** | `strict`, `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `verbatimModuleSyntax`, `erasableSyntaxOnly` | `tsconfig.json.jinja:12-24` enables `strict`, `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `verbatimModuleSyntax`, `isolatedModules`, `astro/tsconfigs/strictest`; omits `erasableSyntaxOnly` | **Minor (`G6` — Aligned `D2.3: A`)** | Future-proofs TypeScript for Node native type-stripping and TS 7 without hurting existing files |
| **TS 6 -> TS 7 Bridge** | Hold TS 6 when downstream static-analysis tools require `<= 6.0.x` peer deps | `pnpm-workspace.yaml.jinja:70-71` intentionally pins `typescript: 6.0.3` for `typedoc` (`0.28.20`) & `@astrojs/check` (`0.9.12`) | **Aligned (`G10` / `D1.3: A`, synced w/ `T40`)** | Consistent with `docs/concepts/blocks/node.md` until TS 7 peer support lands |
| **Linting & Formatting** | Fast unified JS/TS linter (`react`, `jsx-a11y`, `nextjs`) + formatter | `T40` moved `oxlint 1.95.0` to `mise`; `oxlintrc.json.jinja` enables `es2026`, `react`, `jsx-a11y`, `nextjs`, and `settings.next.rootDir`; `node:format` runs `oxfmt` | **Aligned** | `.astro` markup covered by `astro check`; JS/TS/CSS/JSON covered in sub-second native Rust tools |
| **Unit Tests & Coverage** | Vitest + Testing Library + MSW blocking unhandled network requests + V8 coverage | `vitest.config.ts.jinja` configures `jsdom` + V8 (`lcov`, `json-summary`); `tests/setup.ts.jinja:16` uses MSW 3 `onUnhandledFrame: "error"`; `functional.yml.jinja` runs PR `diff-cover` + nightly `web-cov` | **Aligned** | Complete post-T29 coverage and network-isolation alignment |
| **E2E & Accessibility** | Real-browser E2E against `out/` + `axe-core` explicitly including WCAG 2.2 AA (`wcag22aa`) | `e2e/home.spec.ts.jinja:18` calls `new AxeBuilder({ page }).analyze()` without `.withTags(...)` (skipping `target-size`); `e2e/serve.mjs.jinja:15-25` lacks `.mjs`/`.woff2`/image MIME types; Playwright runs Chromium-only (`@smoke`/`@sanity` cadence) | **Major (`G1` — `D2.1: A`) + Confirm `D3.3` & `D4.2`** | Explicit `wcag22aa` closes `.github/ACCESSIBILITY.md` gap; confirm browser cadence (`D3.3`) and zero-dep `serve.mjs` vs external CLI (`D4.2`) |
| **Bundle Size Budget** | Compressed artifact budget checked in build verb without empty-glob failures | `package.json.jinja:52` budgets `out/**/*.js` (`200 kB` Brotli); `blocks/web/mise.toml.jinja:125` skips `size-limit` when 0 JS exists | **Confirm `D3.2: B` (CSS `50 kB` + zero-CSS guard)** | Adding CSS budget needs bash 3.2 guard so stripped/zero-CSS builds never fail `size-limit` |
| **Static Lighthouse CI** | Self-contained filesystem LHCI against built bundle (zero SaaS) | `blocks/web/ci/e2e.yml.jinja:39-80` already runs `lhci autorun --collect.staticDistDir=./out` (`upload.target: filesystem`) on `web-out` and `previews.yml` is docs-only (`G4` resolved); `docs/concepts/index.md:65` still carries one stale preview LHCI clause | **Already Live (`D3.1: B`); 1 stale line in `index.md:65`** | Zero protected workflow edits needed |
| **Env Docs & TypeDoc Gate** | Document every `WEB_*` key; keep configs/verbs honest when `docs` is off | No `blocks/web/env.example.jinja` (4 live keys: `WEB_BASE_PATH`, `WEB_E2E_SKIP_BUILD`, `WEB_API_URL`, `WEB_E2E_API_PORT`); `typedoc` / `web:docs` still rendered when `docs` is off (`extensions/blocks.py` reads static `block.toml` `verbs`) | **Moderate (`G3` — Confirm `D4.1`; Refine `D1.1: A` for TypeDoc only)** | Keeps `lighthouserc.json` always on for Stage 4 `web-test-e2e` while cleanly skipping TypeDoc when `docs` is off |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

An ideal `web` block produces a static-first Next.js or Astro application compiled with strict, runtime-erasable TypeScript, verified across a four-stage zero-SaaS CI pipeline (fast `jsdom` + MSW 3 + V8 `diff-cover` in Stage 2, Brotli bundle budgets in Stage 3, and Stage 4 browser Playwright + WCAG 2.2 AA `axe-core` + static Lighthouse CI consuming `web-out`), without leaking telemetry, orphan dependencies, or stale cross-doc claims.

- **Static-first output eliminates runtime attack surface (`G5` / `D2.2`):** Exporting static HTML/CSS/JS via [Next.js Static Exports](https://nextjs.org/docs/app/guides/static-exports) or [Astro static builds](https://astro.build/blog/astro-7/) neutralizes runtime RSC/middleware CVEs (`CVE-2025-55182`, `CVE-2025-29927`), while pairing `404.astro` with Next.js `not-found.tsx` and Playwright 404 E2E coverage verifies `404.html` delivery.
- **Strict, build-decoupled TypeScript with TS 6 bridge (`G6`, `G7`, `G10` / `D1.3`, `D2.3`, `D2.4`):** Enforcing [`erasableSyntaxOnly`](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-8.html) and Next.js `typedRoutes: true` alongside `next typegen && tsc --noEmit` or `astro check` catches route and portability errors fast, while [`typescript: 6.0.3`](https://devblogs.microsoft.com/typescript/announcing-typescript-6-0/) preserves `typedoc` and `@astrojs/check` peer compatibility (aligned with `T40`).
- **Four-stage zero-SaaS CI pipeline (`T10`/`T11`/`T29`/`T40` + `D3.1`):** Stage 1 (`web-quality` + Oxc), Stage 2 (`web-test` + `diff-cover` + nightly `web-cov`), Stage 3 (`web-build` + `size-limit` -> `web-out`), and Stage 4 (`web-test-e2e` + static [`@lhci/cli`](https://github.com/GoogleChrome/lighthouse-ci/blob/main/docs/configuration.md) `target: filesystem`) eliminate external SaaS dependencies under `bullfrogsec/bullfrog` while keeping `previews.yml` docs-only.
- **Explicit WCAG 2.2 AA enforcement (`G1` / `D2.1`):** Pairing `oxlint` `jsx-a11y`, [`@axe-core/playwright`](https://playwright.dev/docs/accessibility-testing) explicitly tagged with `wcag22aa` and `best-practice` (overriding [`axe-core`'s disabled-by-default `target-size`](https://raw.githubusercontent.com/dequelabs/axe-core/develop/lib/rules/target-size.json)), and Lighthouse accessibility `>= 0.95` addresses automation's [`57.38%` volume ceiling](https://www.deque.com/automated-accessibility-coverage-report/).
- **Egress-safe telemetry, complete env docs & minimal external deps (`G2`, `G3`, `G8`, `G9` / `D1.1`, `D1.2`, `D4.1`, `D4.2`):** Setting `NEXT_TELEMETRY_DISABLED=1` / `ASTRO_TELEMETRY_DISABLED=1` via `mise` protects `bullfrog` `egress-policy: block` deploys, `blocks/web/env.example.jinja` documents all 4 live `WEB_*` variables, and Stage D `docs/concepts/blocks/web.md` presents the high-level architecture and rationale for newcomers.

#### 2. Directory & File Structure: Current vs. Ideal

Conditional paths: `<web_app>` is `apps/web/` when `primary != 'web'` or `.` when `primary = web`; Next.js renders `next.config.ts` + `src/app/`, whereas Astro renders `astro.config.mjs` + `src/pages/` + `src/styles/`.

```text
Current Repo Setup (Live 2026-11-30 Post-T40)       Ideal Target Setup (Pending Confirmations)
──────────────────────────────────────────────────  ──────────────────────────────────────────────────
blocks/web/                                         blocks/web/
├── block.toml (verbs include cov, docs)    [keep]  ├── block.toml (verbs include cov, docs)    [keep]
├── mise.toml.jinja (+cov, TEST_CADENCE) [confirm]  ├── mise.toml.jinja (+skip guard, CSS, cad) [D1.1/3.2/3.3]
├── tools.toml.jinja                        [keep]  ├── tools.toml.jinja                        [keep]
└── ci/{quality,functional,build,e2e}*      [keep]  ├── env.toml.jinja (telemetry off)       [add - D1.2]
                                                    ├── env.example.jinja (4 WEB_* keys) [confirm - D4.1]
                                                    └── ci/{quality,functional,build,e2e}* [align - D3.3]

template/                                           template/
├── .config/mise/config.toml.jinja        [change]  ├── .config/mise/config.toml.jinja (env.toml) [D1.2]
├── .config/oxlintrc.json.jinja (T40)       [keep]  ├── .config/oxlintrc.json.jinja             [keep]
├── .env.example.jinja (no WEB_* keys)    [change]  ├── .env.example.jinja (4 WEB_* keys)       [D4.1]
├── .github/workflows/                              ├── .github/workflows/
│   ├── main.yml.jinja (bullfrog block)     [keep]  │   ├── main.yml.jinja (bullfrog block)     [keep]
│   └── previews.yml.jinja (docs-only)      [keep]  │   └── previews.yml.jinja (docs-only)  [untouched!]
├── pnpm-workspace.yaml.jinja (T40 strict)[confirm] ├── pnpm-workspace.yaml.jinja      [D1.1/D1.3/D4.2]
├── .agents/skills/web/SKILL.md.jinja      [check]  ├── .agents/skills/web/SKILL.md.jinja   [sync docs/CSS]
└── <web_app>/                                      └── <web_app>/
    ├── README.md.jinja (notes e2e LHCI)    [keep]      ├── README.md.jinja                     [D1.1]
    ├── package.json.jinja               [confirm]      ├── package.json.jinja         [D1.1 / D3.2 / D4.2]
    ├── tsconfig.json.jinja               [change]      ├── tsconfig.json.jinja (+erasableSyntaxOnly) [D2.3]
    ├── next.config.ts.jinja              [change]      ├── next.config.ts.jinja (+typedRoutes) [D2.4]
    ├── astro.config.mjs.jinja              [keep]      ├── astro.config.mjs.jinja              [keep]
    ├── lighthouserc.json.jinja (fs)        [keep]      ├── lighthouserc.json.jinja (always)    [D3.1]
    ├── typedoc.json.jinja               [confirm]      ├── typedoc.json.jinja [if 'docs' in blocks] [D1.1]
    ├── vitest.config.ts.jinja (+v8 cov)    [keep]      ├── vitest.config.ts.jinja              [keep]
    ├── playwright.config.ts.jinja       [confirm]      ├── playwright.config.ts.jinja       [confirm D3.3]
    ├── (no Next.js not-found.tsx)           [add]      ├── src/app/not-found.tsx.jinja         [D2.2]
    ├── tests/setup.ts.jinja (MSW 3)        [keep]      ├── tests/setup.ts.jinja                [keep]
    └── e2e/                                            └── e2e/
        ├── home.spec.ts.jinja            [change]          ├── home.spec.ts.jinja (+wcag22aa + 404) [D2.1/2.2]
        └── serve.mjs.jinja              [confirm]          └── serve.mjs.jinja [MIME map vs CLI - D4.2]

docs/concepts/                                      docs/concepts/
├── index.md:65 (stale preview LHCI)      [change]  ├── index.md:65 (remove stale LHCI note) [D3.1]
└── (no blocks/web.md)                      [add]   └── blocks/web.md (high-level concept doc) [Stage D]
```

#### 3. Architecture & Execution Flows: Post-T40 Staged Pipeline

**Flow A:** Four-stage web CI pipeline across Stages 1 to 4, consuming `web-out` in Stage 4 with static Lighthouse CI already active.

Current Live State (`2026-11-30`):

```mermaid
flowchart LR
    s1["Stage 1 quality: oxlint oxfmt web:types"] --> s2["Stage 2 functional: Vitest MSW3 diff-cover web-cov"]
    s2 --> s3["Stage 3 build: web:build size-limit telemetry-on web-out"]
    s3 --> srv["e2e/serve.mjs: partial MIME default Next 404"]
    srv --> s4["Stage 4 e2e: Chromium axe no-wcag22aa static lhci"]
```

Target Aligned State (After Stage C):

```mermaid
flowchart LR
    s1["Stage 1 quality: oxlint oxfmt erasableSyntaxOnly typedRoutes"] --> s2["Stage 2 functional: Vitest MSW3 diff-cover web-cov"]
    s2 --> s3["Stage 3 build: telemetry-off not-found budgets web-out"]
    s3 --> srv["Static E2E server and TEST_CADENCE browser projects"]
    srv --> s4["Stage 4 e2e: Playwright wcag22aa 404-test static lhci"]
```

**Flow B:** Docs-only previews and `bullfrog`-blocked `gh-pages` deployment after `T11` and `T29` retired `web:preview`.

```mermaid
flowchart LR
    pr["PR Stage 4 web-test-e2e: lhci staticDistDir on web-out"] --> prev["previews.yml: docs-only preview site"]
    main["main.yml docs-dev: bullfrog egress block"] --> dep["web:deploy --push telemetry-off D1.2"]
    dep --> pages["GitHub Pages /app/"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported | Current -> Target Action | Decision / Status |
| :--- | :--- | :--- | :--- | :--- |
| `blocks/web/{block,mise,tools}.toml.jinja` | `Block-fragment` (`blocks/web/`) | `web:*` verbs, `TEST_CADENCE`, `web:cov` | Add `web:docs` skip guard (`D1.1`), CSS guard (`D3.2`), cadence browser filter (`D3.3`) | `D1.1`, `D3.2`, `D3.3` |
| `blocks/web/ci/{quality,functional,build,e2e}.yml.jinja` | `Block-fragment` (`blocks/web/ci/`) | `ci.yml` Stages 1–4, `bullfrog` audit, `web-out`, static `lhci`, `diff-cover` | Already implements static LHCI (`D3.1: B`); update Playwright install if `D3.3: B1/B2` | `D3.1` *(Live)*, `D3.3` |
| `blocks/web/env.toml.jinja` | `Block-fragment` -> `.config/mise/config.toml.jinja` | Telemetry opt-out in `bullfrog` block deploys & local builds | Add `NEXT_TELEMETRY_DISABLED` / `ASTRO_TELEMETRY_DISABLED = "1"` | `D1.2: A` *(Aligned)* |
| `blocks/web/env.example.jinja` | `Block-fragment` -> `.env.example.jinja` | `docs:gen` -> `docs/reference/configuration.md` | Document all 4 live keys (`WEB_BASE_PATH`, `WEB_E2E_SKIP_BUILD`, `WEB_API_URL`, `WEB_E2E_API_PORT`) | `D4.1: A` *(Confirm 4th key)* |
| `template/.../e2e/home.spec.ts.jinja` | `Template-managed` (`template/`) | Stage 4 `web-test-e2e` & local Playwright | Add explicit `wcag22aa` + `best-practice` tags & shared 404 + axe test | `D2.1: A`, `D2.2` |
| `template/.../e2e/serve.mjs.jinja` | `Template-managed` (`template/`) | Stage 4 & local Playwright `webServer` | Keep zero-dep + 7 MIME types (`A`) OR swap to external npm CLI (`B`) | `D4.2` *(Tension w/ zero-dep)* |
| `template/.../src/app/not-found.tsx.jinja` | `Template-managed` (`template/`) | Stage 3 `web:build` -> `out/404.html` | Add custom Next.js 404 page matching `404.astro` | `D2.2` |
| `template/.../tsconfig.json.jinja` | `Template-managed` (`template/`) | Stage 1 `web:types` | Add `"erasableSyntaxOnly": true` | `D2.3: A` *(Aligned)* |
| `template/.../next.config.ts.jinja` | `Template-managed` (`template/`) | Stage 1 `web:types` & Stage 3 `web:build` | Add `typedRoutes: true`, drop redundant `reactStrictMode: true` | `D2.4: A` *(Aligned)* |
| `template/.../package.json.jinja` & `pnpm-workspace.yaml.jinja` | `Template-managed` (shared w/ `T40`) | Strict catalog, 7-day cooldown, `no-downgrade`, TS `6.0.3`, budgets | Keep `@lhci/cli` & TS `6.0.3`; gate `typedoc` on `docs`; confirm CSS / `D4.2` | `D1.1`, `D1.3`, `D3.2`, `D4.2` |
| `template/.../{lighthouserc.json,typedoc.json,README.md}.jinja` | `Template-managed` (`template/`) | Stage 4 LHCI & TypeDoc `docs/api/ts/` | Keep `lighthouserc.json`; gate `typedoc.json` on `docs` | `D1.1`, `D3.1` |
| `template/.github/workflows/{previews,main}.yml.jinja` | `Template-managed` **`[PROTECTED PATH]`** | Docs-only PR previews & `bullfrog` `web:deploy --push` | **Leave untouched** (`previews.yml` no longer runs `web` or `lighthouse`) | `D3.1: B` *(Live)* |
| `docs/concepts/index.md` & `docs/concepts/blocks/web.md` | `Repo docs` (`docs:links`, `docs:prose`) | High-level conceptual guide | Fix stale LHCI summary on line 65; author standalone `web.md` | Stage D Directive |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Protected workflow burden eliminated:** Moving static Lighthouse CI to Stage 4 (`blocks/web/ci/e2e.yml.jinja`) and retiring `web:preview` means `T41` no longer edits **`[PROTECTED PATH]`** `previews.yml.jinja`. Only `blocks/web/env.toml.jinja` affects rendered `.config/mise/config.toml` in downstream `web` repos (`[protected]` there, not root).
- **Coordination with completed `T01`–`T40` (`T34` runs last):** `T40` (`node`) owns `pnpm-workspace.yaml.jinja` and `.config/oxlintrc.json.jinja`, `T11`/`T29` own `blocks/web/ci/e2e.yml.jinja` and `post-merge-and-preview-workflows.md`, and `T36` (`rust:docs`) sets the sibling convention for skipping `*:docs` safely while keeping static `block.toml` `verbs` intact.
- **Propagation sequence (when Stage C runs after confirmation):** Edit `blocks/web/` + `template/` + `tests/` -> `mise run self` -> `mise run gen` -> `mise run format` -> `mise run snapshots` -> Stage D (`docs/concepts/blocks/web.md` + `docs/concepts/index.md:65` + `zensical.toml` + `accept.txt` + PRD) -> `mise run check`, `mise run self --check`, `mise run test-int`, `mise run docs:links`, `mise run docs:prose`.

## Stage B — Reconciliation Decision *(Awaiting Maintainer Confirmation)*

> [!IMPORTANT]
> Stage C and Stage D are paused until the 6 confirmation points below (`D1.1`, `D2.2`, `D3.2`, `D3.3`, `D4.1`, `D4.2`) are confirmed alongside the post-T40 live state.

### Submitted Decisions Reconciliation (`2026-11-30`)

#### Already Aligned & Locked Picks (`6` Decisions)

| Decision | Submitted Pick | Post-T40 Status | Planned Action |
| :--- | :--- | :--- | :--- |
| **`D1.2`** *(Telemetry opt-out)* | `A` | **Aligned** (`bullfrog` `egress-policy: block`) | Add `blocks/web/env.toml.jinja` (`NEXT_TELEMETRY_DISABLED` / `ASTRO_TELEMETRY_DISABLED = "1"`) |
| **`D1.3`** *(TS 6.0.3 bridge)* | `A` | **Aligned** w/ `T40` (`node.md`) | Keep `typescript: 6.0.3` in `pnpm-workspace.yaml.jinja`; explain rationale in Stage D |
| **`D2.1`** *(WCAG 2.2 AA tags)* | `A` | **Aligned** (closes `.github/ACCESSIBILITY.md` gap) | Add `.withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"])` in `e2e/home.spec.ts.jinja` |
| **`D2.3`** *(`erasableSyntaxOnly`)* | `A` | **Aligned** | Add `"erasableSyntaxOnly": true` to `tsconfig.json.jinja` |
| **`D2.4`** *(`typedRoutes` / strict mode)* | `A` | **Aligned** | Enable `typedRoutes: true` and remove redundant `reactStrictMode: true` in `next.config.ts.jinja` |
| **`D3.1`** *(Static Lighthouse CI)* | `B` | **Already Live** in Stage 4 `web-test-e2e` | Keep `blocks/web/ci/e2e.yml.jinja` & `previews.yml` untouched; fix 1 stale summary line in `docs/concepts/index.md:65` |

#### Confirmation Points Before Stage C & Stage D (`6` Decisions)

| Decision | Submitted Pick | Conflict / Tension Found on Live `2026-11-30` Disk | Options to Confirm |
| :--- | :--- | :--- | :--- |
| **`D1.1`** *(Docs/Pages gating)* | `A` | **Direct Conflict w/ `D3.1: B`:** Stage 4 `web-test-e2e` now runs `lhci autorun --collect.staticDistDir=./out` on all `web` repos regardless of `docs`/`pages`. Also `extensions/blocks.py:493` (`verb_blocks`) reads static `block.toml` `verbs`, so `web:docs` must still exist cleanly when `docs` is off. | **Recommended refined `A`:** Keep `lighthouserc.json` + `@lhci/cli` always on; gate `typedoc.json` + `typedoc` dep on `'docs' in enabled_blocks` with a clean skip notice in `web:docs` (matching `rust:docs`). Alternatively **`B`**: keep `typedoc` installed too and skip docs copy only. |
| **`D4.2`** *(Static E2E server)* | `B` | **Tension w/ Minimal External Dependencies + `T40` Policy:** Picking `B` adds an external npm server CLI + transitive deps under `catalogMode: strict`, `minimumReleaseAge: 10080`, `strictDepBuilds: true`, `trustPolicy: no-downgrade` and requires verifying GitHub Pages `404.html` non-SPA behavior, vs. keeping zero-dep 55-line Node stdlib `e2e/serve.mjs` + 7 MIME types. | Confirm keeping **`A` (Recommended zero-dep)**: `e2e/serve.mjs.jinja` + 7 MIME lines (0 external packages) — OR confirm **`B`** (external npm CLI such as `sirv-cli`, specifying preferred package). |
| **`D3.3`** *(Playwright browsers)* | `B` | **CI Simplicity & Runtime Check:** Installing + running Firefox & WebKit on *every* PR triples Stage 4 E2E runtime and Linux system lib downloads. Post-T29 `TEST_CADENCE` already separates fast PR (`@smoke`) from deeper `main`/`nightly`/`weekly` runs. | Confirm **`B1` (Recommended)**: `chromium`, `firefox`, `webkit` in `playwright.config.ts.jinja`, running Chromium on `TEST_CADENCE=pr` and all 3 browsers on `main`/`nightly`/`weekly` (or `ci:full`) — OR **`B2`** (all 3 on every PR) — OR **`A`** (Chromium only). |
| **`D3.2`** *(Bundle budgets)* | `B` | **Empty-CSS Guard Check:** `web:build` skips `size-limit` when `out/` has 0 `.js` files; adding `CSS` (`50 kB` Brotli) will crash `size-limit` on stripped/zero-CSS builds unless guarded. | Confirm **`B` (with bash 3.2 zero-JS/zero-CSS guard)** at `50 kB` Brotli — OR revert to **`A`** (JS `200 kB` only). |
| **`D2.2`** *(Next 404 + E2E test)* | `B` | **Cadence Tag & Dual Framework Check:** `e2e/home.spec.ts.jinja` tags tests `@smoke` (PR) vs `@sanity` (main/nightly/weekly). Also `404.astro` + Next `not-found.tsx` both benefit from one shared 404 E2E + axe test. | Confirm **`B1` (Recommended)**: Next `not-found.tsx` + shared 404 E2E & axe check tagged **`@smoke`** (runs on PR) — OR **`B2`** tagged **`@sanity`** (`main`/nightly/weekly only). |
| **`D4.1`** *(`env.example.jinja`)* | `A` | **New Live Variable (`WEB_E2E_SKIP_BUILD`):** Post-T40 `blocks/web/mise.toml.jinja` and `e2e.yml.jinja` added `WEB_E2E_SKIP_BUILD=1`. | Confirm **`A` (Recommended)**: document all 4 live keys (`WEB_BASE_PATH`, `WEB_E2E_SKIP_BUILD`, `WEB_API_URL`, `WEB_E2E_API_PORT`) in `blocks/web/env.example.jinja`. |

### Stage D Concept Doc Framing Directive (`docs/concepts/blocks/web.md`)

- **Style & Structure:** Author `docs/concepts/blocks/web.md` following [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md) (`technical` profile) and matching [`node.md`](../../docs/concepts/blocks/node.md) — focusing on the high-level architecture, dual layout/framework parity, testing pyramid, accessibility/budget rationale, and external/internal adoption guidance rather than over-indexing on Stage B gap-analysis tweaks.
- **Cross-Doc Sync:** Remove the stale *"with unprivileged Lighthouse CI"* phrase from [`docs/concepts/index.md:65`](../../docs/concepts/index.md) so the index accurately reflects Stage 4 static Lighthouse CI documented in [`post-merge-and-preview-workflows.md`](../../docs/concepts/workflows/post-merge-and-preview-workflows.md).

### Planned Stage C System Changes *(Pending Confirmation)*

1. `blocks/web/env.toml.jinja` *(new)* — set `NEXT_TELEMETRY_DISABLED = "1"` or `ASTRO_TELEMETRY_DISABLED = "1"` (`D1.2: A`).
2. `blocks/web/env.example.jinja` *(new)* — document `WEB_BASE_PATH`, `WEB_E2E_SKIP_BUILD`, `WEB_API_URL`, `WEB_E2E_API_PORT` (`D4.1: A`).
3. `template/.../e2e/home.spec.ts.jinja` — add explicit WCAG 2.0/2.1/2.2 AA + `best-practice` `AxeBuilder.withTags(...)` (`D2.1: A`) and shared 404 + axe E2E test (`D2.2: B1`/`B2`).
4. `template/.../src/{% if web_framework == 'next' %}app{% endif %}/not-found.tsx.jinja` *(new)* — branded static 404 parity with `404.astro.jinja` (`D2.2`).
5. `template/.../tsconfig.json.jinja` — add `"erasableSyntaxOnly": true` (`D2.3: A`).
6. `template/.../{% if web_framework == 'next' %}next.config.ts{% endif %}.jinja` — add `typedRoutes: true` and remove redundant `reactStrictMode: true` (`D2.4: A`).
7. `template/.../typedoc.json.jinja`, `package.json.jinja`, `pnpm-workspace.yaml.jinja`, `blocks/web/mise.toml.jinja`, `SKILL.md.jinja`, `README.md.jinja` — finalize TypeDoc conditional gating (`D1.1`), CSS budget + skip guard (`D3.2`), browser cadence (`D3.3`), and static server choice (`D4.2`) per maintainer confirmation.
8. `blocks/web/ci/e2e.yml.jinja` & `template/.../playwright.config.ts.jinja` — align browser matrix / CI installs if `D3.3: B1`/`B2` is confirmed.
9. `docs/concepts/index.md` — fix stale preview Lighthouse phrase on line 65 (`D3.1: B`).
10. `tests/integration/test_render_structure.py` & `tests/snapshots/polyglot/**` — add structural checks and refresh snapshots (`mise run self`, `mise run gen`, `mise run format`, `mise run snapshots`).

### Sign-Off Record

- **Decision Status:** `Approved (All 12 Decisions Confirmed 2026-11-30)`
- **Approved By:** `Maintainer (DECISIONS: T41 (CONFIRMED))`
- **Date:** `2026-11-30`
- **Notes:** `Confirmed choices: D1.1=A, D1.2=A, D1.3=A, D2.1=A, D2.2=B1, D2.3=A, D2.4=A, D3.1=B, D3.2=B, D3.3=B1, D4.1=A, D4.2=B; SETTLED_OVERRIDES: none.`

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:** `blocks/web/env.toml.jinja`, `blocks/web/env.example.jinja`, `blocks/web/mise.toml.jinja` (`--ignore-missing` JS/CSS guard, `TEST_CADENCE` `chromium` vs `chromium firefox webkit` projects, `web:docs` skip guard when `docs` is off), `blocks/web/ci/e2e.yml.jinja` (cadence browser install), `template/{...}/pnpm-workspace.yaml.jinja` (`serve: 14.2.8`, `docs`-gated `typedoc`), `template/.../package.json.jinja` (`serve`, `docs`-gated `typedoc`, JS `200 kB` + CSS `50 kB` `size-limit`), `template/.../tsconfig.json.jinja` (`erasableSyntaxOnly: true`), `template/.../next.config.ts.jinja` (`typedRoutes: true`, dropped redundant `reactStrictMode`), `template/.../src/{% if web_framework == 'next' %}app{% endif %}/not-found.tsx.jinja`, `template/.../e2e/home.spec.ts.jinja` (`WCAG_TAGS` incl. `wcag22aa` + `@smoke` 404 test), `template/.../playwright.config.ts.jinja` (`chromium`/`firefox`/`webkit` projects + `pnpm exec serve out` w/ `NO_UPDATE_CHECK=1`, removed `e2e/serve.mjs.jinja`), `template/.../{% if 'docs' in enabled_blocks %}typedoc.json{% endif %}.jinja` (replaced unconditional `typedoc.json.jinja`), `template/.agents/skills/{...}/web/SKILL.md.jinja`, `template/.../README.md.jinja`, `template/.config/{% if 'docs' in enabled_blocks %}vale{% endif %}/.../accept.txt.jinja` (`Brotli`, `Deque`), `docs/concepts/index.md:65` (removed stale preview LHCI clause), `CHANGELOG.md` (`Migrations`), and `tests/integration/test_render_structure.py` (`TestWeb`). Propagated via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`.
- **Checks Run:** `mise run self` (`self-hosted files are current`), `mise run self --check`, `mise run gen`, `mise run format --check` on all `T41` files, `mise run snapshots` (`general`, `minimal`, `polyglot`, `python`), `mise run python:lint` (`All checks passed!`), `mise run python:types` (`All checks passed!`), `mise exec -- uv run pytest tests/integration/test_render_structure.py -k TestWeb` (`140 passed, 170 skipped`, `0` failures), and full `mise run python:test-int` (`16,629 passed, 3,075 skipped, 4 pre-existing TestOciBlock/TestDbBlock failures on pairwise-40/41` unrelated to `T41`).

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/blocks/web.md` *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile — high-level architectural overview, trade-offs, and external/internal adoption guide)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md` (added `web.md` entry + removed stale preview Lighthouse phrase on line 65), `.config/vale/styles/config/vocabularies/Project/accept.txt` (+ `template/.../accept.txt.jinja` with `Brotli`, `Deque`), `CHANGELOG.md` (`Migrations`), [PRD](../docs-deep-dives-prd.md) (`T41` marked `Done`)
- **Verification Results:**
  - [x] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard), `24` unique external URLs with `0` duplicates, and portable Markdown (no `!!!`, `===`, `# (N)!`, or non-portable Mermaid tags)
  - [x] `mise run format --check` (on `T41` files), `rumdl check`, `typos`, `reuse lint-file`, `mise run python:lint`, `mise run python:types`, and `TestWeb` (`140 passed, 0 failed`) — *(full `mise run core:lint` had 1 pre-existing `MD051` error in `plans/research/42-api-and-db.md`)*
  - [x] `mise run docs:links` (`15788 OK, 0 Errors`) and `mise run docs:prose` (`0 errors, 0 warnings, 0 suggestions in 94 files`)
  - [x] `mise run self --check` (`self-hosted files are current`)

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
