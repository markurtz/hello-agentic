<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T41` — The `web` Block: Next.js/Astro, a11y & Budgets

- **Task ID:** `T41` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/blocks/web.md`
- **Priority / Scope:** `P4` · `Blk`
- **Current Stage:** `Reconcile`
- **Implementor:** `Antigravity`
- **Reviewer / Decision Sign-Off:** `Pending`

> [!NOTE]
> **Preflight Record:** Executed on `2026-11-24` on branch `main`. The working tree had pre-existing uncommitted changes from Phases 0–2 and `plans/research/01`–`17`, so per workspace rules this brief is left uncommitted and no other files were modified.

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

### Audited Repository Artifacts

- `blocks/web/block.toml`, `blocks/web/mise.toml.jinja`, `blocks/web/tools.toml.jinja`, `blocks/web/ci/{build,functional,quality}.yml.jinja`
- `blocks/node/block.toml`, `blocks/node/mise.toml.jinja`, `blocks/node/tools.toml.jinja`
- `template/{% if 'web' in enabled_blocks %}{{ block_folders['web'] }}{% endif %}/package.json.jinja`, `tsconfig.json.jinja`, `lighthouserc.json.jinja`, `playwright.config.ts.jinja`, `vitest.config.ts.jinja`, `typedoc.json.jinja`, `{% if block_folders['web'] != '.' %}README.md{% endif %}.jinja`, `{% if web_framework == 'next' %}next.config.ts{% endif %}.jinja`, `{% if web_framework == 'astro' %}astro.config.mjs{% endif %}.jinja`
- `template/{% if 'web' in enabled_blocks %}{{ block_folders['web'] }}{% endif %}/src/components/TextStats.tsx.jinja`, `src/lib/{site,stats}.ts.jinja`, `src/lib/{% if 'contract' in enabled_blocks %}api.ts{% endif %}.jinja`, `src/site.json.jinja`, `src/{% if web_framework == 'next' %}app{% endif %}/{globals.css,layout.tsx,page.tsx}.jinja`, `src/{% if web_framework == 'astro' %}pages{% endif %}/{404,index}.astro.jinja`, `src/{% if web_framework == 'astro' %}styles{% endif %}/globals.css.jinja`
- `template/{% if 'web' in enabled_blocks %}{{ block_folders['web'] }}{% endif %}/tests/{TextStats.test.tsx,setup.ts,setup.test.ts,stats.test.ts}.jinja`, `e2e/{home.spec.ts,serve.mjs}.jinja`
- `template/{% if 'node' in enabled_blocks %}pnpm-workspace.yaml{% endif %}.jinja`, `template/.config/{% if 'node' in enabled_blocks %}oxlintrc.json{% endif %}.jinja`, `template/.config/mise/conf.d/{% if 'web' in enabled_blocks %}web.toml{% endif %}.jinja`
- `template/.github/workflows/{ci,main,previews,pr-report}.yml.jinja`, `template/.github/actions/pr-info/action.yml.jinja`, `includes/ci.jinja`
- `template/.agents/skills/{% if 'web' in enabled_blocks %}web{% endif %}/SKILL.md.jinja`, `template/.github/ACCESSIBILITY.md.jinja`, `template/.env.example.jinja`, `template/.config/mise/config.toml.jinja`, `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/reference/{% if 'web' in enabled_blocks %}ts.md{% endif %}.jinja`, `template/{% if 'docs' in enabled_blocks %}zensical.toml{% endif %}.jinja`, `template/.config/mise/tasks/{node/{lint,format},docs/_pages.sh,template/strip}.jinja`
- `copier.yml`, `extensions/versions.py`, `tests/integration/test_render_structure.py`, `tests/renders/test_render_verbs.py`

> [!NOTE]
> **Live-Disk Cross-Task Updates Verified `2026-11-27`:** `T01`/`T07` relocated `mise.toml.jinja` -> `.config/mise/config.toml.jinja` and `.mise/tasks/` -> `.config/mise/tasks/` (with `blocks/web/mise.toml.jinja` now calling `pages_noindex`); `T25` moved `ACCESSIBILITY.md.jinja` -> `.github/ACCESSIBILITY.md.jinja`; `T02` added `uses = ["wasm", "contract"]` and removed `swap = {}` in `blocks/web/block.toml`; and `T11` split `previews.yml.jinja` into isolated `deploy` + read-only `lighthouse` (`permissions: {}`, `cache-mode: none`) with a hard 300s `version.txt` timeout exit and `$GITHUB_STEP_SUMMARY` score table.

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Static Export & Subpath** | Static export (`output: "export"` / `"static"`), `basePath`/`base`, `trailingSlash`, `.nojekyll` | `next.config.ts.jinja:14-23` (`output: "export"`, `basePath`, `trailingSlash: true`, `images: { unoptimized: true }`); `astro.config.mjs.jinja:16-27` (`output: "static"`, `outDir: "out"`, `trailingSlash: "always"`); `typedRoutes` omitted and redundant `reactStrictMode: true` set | **Minor** (`next.config.ts` missing `typedRoutes: true`, sets now-default `reactStrictMode: true`) | `typedRoutes` catches broken `<Link>` hrefs at `web:types`; requires static href types for custom links |
| **404 Handling** | Branded static `404.html` matching `basePath` / `BASE_URL` | Astro renders `src/{% if web_framework == 'astro' %}pages{% endif %}/404.astro.jinja:1-27`; Next.js has no `not-found.tsx.jinja` (relies on Next's bare default 404); `e2e/serve.mjs.jinja:43-50` serves `out/404.html` | **Minor** (Next.js vs. Astro asymmetry) | Adding `not-found.tsx.jinja` gives both frameworks an accessible, branded 404 with home link |
| **Telemetry & Egress** | Disable framework telemetry in CI/egress-blocked environments | No `NEXT_TELEMETRY_DISABLED` or `ASTRO_TELEMETRY_DISABLED` in `template/.config/mise/config.toml.jinja:19-24` or `blocks/web/`; `main.yml.jinja:55,68-80` runs `web:deploy` -> `web:build` under `harden-runner` `egress-policy: block` | **Moderate** (unwanted blocked/audited telemetry attempts) | Two env lines in `blocks/web/env.toml.jinja` silence telemetry cleanly everywhere |
| **TypeScript Strictness** | `strict`, `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `verbatimModuleSyntax`, `erasableSyntaxOnly` | `tsconfig.json.jinja:12-22,32` enables `strict`, `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `verbatimModuleSyntax`, `isolatedModules`, `astro/tsconfigs/strictest`; omits `erasableSyntaxOnly` | **Minor** (`erasableSyntaxOnly` missing) | Enforcing erasable syntax future-proofs for Node type-stripping and TS 7 without hurting existing code |
| **TS 6 -> TS 7 Bridge** | Stay on TS 6 when downstream static-analysis tools require `<= 6.0.x` peer deps | `pnpm-workspace.yaml.jinja:69-70` intentionally pins `typescript: 6.0.3` with comment explaining `typedoc` (`0.28.20`) and `@astrojs/check` (`0.9.12`) need TS 6 | **None** | Deliberate bridge pin; easy to bump once both tools release TS 7 support |
| **Linting & Formatting** | Fast unified JS/TS linter (`react`, `jsx-a11y`, `nextjs`) + formatter | `oxlintrc.json.jinja:5-18` enables `react`, `jsx-a11y`, and `nextjs` (when Next); `node/lint.jinja:24` runs `--deny-warnings`; `node/format.jinja:20-35` runs `oxfmt` | **None** | `.astro` markup isn't linted by `oxlint`, covered by `astro check` instead |
| **Unit / Component Tests** | Vitest + Testing Library + MSW blocking unhandled network requests | `vitest.config.ts.jinja:12-20` runs `jsdom`; `tests/setup.ts.jinja:16` enforces `server.listen({ onUnhandledFrame: "error" })` (MSW 3 API); `tests/setup.test.ts.jinja:9-12` proves stray `fetch()` fails | **None** | `jsdom` skips real CSS layout; Playwright covers real rendering in `stage-build` |
| **E2E & Accessibility** | Real-browser E2E against built output + `axe-core` explicitly including WCAG 2.2 AA (`wcag22aa`) | `e2e/home.spec.ts.jinja:15` calls `new AxeBuilder({ page }).analyze()` without `.withTags(...)` (so `target-size` / `wcag22aa` is skipped), contradicting `.github/ACCESSIBILITY.md.jinja:14` (`WCAG 2.2` AA); `e2e/serve.mjs.jinja:15-25` lacks `.mjs`/`.woff2`/image MIME types | **Major** (WCAG 2.2 AA gap) + **Minor** (MIME types) | Adding `.withTags` enforces `target-size`; small test-harness update |
| **Bundle Size Budget** | Compressed artifact budget checked in build verb | `package.json.jinja:52` sets `size-limit` on `out/**/*.js` (`200 kB` Brotli via `@size-limit/file`); `blocks/web/mise.toml.jinja:59-63` skips cleanly when `out/` has 0 JS (stripped Astro); tested by `test_render_verbs.py:702-715` | **None** | Single aggregate JS glob (`200 kB`) is simple for starters; apps with many routes should split per-route |
| **Lighthouse CI Previews** | Isolated read-only preview scoring, hard timeout fail, clear skip notice | T11 already isolated `lighthouse` (`previews.yml.jinja:151-222`: `permissions: {}`, `cache-mode: none`, hard 300s `version.txt` fail, score summary); lines `68-70` still emit `"No site artifact"` on app-only PRs | **Minor** (app-only skip notice in `previews.yml.jinja:68-70`) | Preserves T11 `workflow_run` isolation while silencing false app-only notices |
| **Env Docs & `web`-only Ergonomics** | Document all app env vars; don't promise features disabled when `docs`/`pages` off | No `blocks/web/env.example.jinja` for `WEB_BASE_PATH`/`WEB_API_URL`/`WEB_E2E_API_PORT`; `README.md.jinja:20` claims Lighthouse CI previews even when `docs`/`pages` is off; `lighthouserc.json` & `@lhci/cli` still generated when `pages` is off | **Moderate** (`env.example` + conditional consistency) | Keeps docs/configs faithful to enabled blocks |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

An ideal `web` block produces a static-first Next.js or Astro application that compiles with strict, runtime-erasable TypeScript, runs fast network-isolated component tests alongside real-Chromium WCAG 2.2 Level AA E2E checks, enforces deterministic bundle and preview-performance budgets, and builds cleanly in egress-blocked CI without leaking telemetry or orphan documentation.

- **Static-first output eliminates runtime attack surface (`G5`):** Exporting static HTML/CSS/JS via [Next.js Static Exports](https://nextjs.org/docs/app/guides/static-exports) or [Astro static builds](https://astro.build/blog/astro-7/) prevents runtime exploitation of server-only CVEs (`CVE-2025-55182`, `CVE-2025-29927`), while pairing Astro's `404.astro` with a matching Next.js `not-found.tsx` (`G5`) for consistent static `404.html` handling.
- **Strict, build-decoupled TypeScript with bridge pinning (`G6`, `G7`, `G10`):** Enforcing `strict`, `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `verbatimModuleSyntax`, and [`erasableSyntaxOnly`](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-8.html) (`G6`) alongside `next typegen && tsc --noEmit` + `typedRoutes: true` (`G7`) or `astro check` catches route and type errors fast, while holding [`typescript: 6.0.3`](https://devblogs.microsoft.com/typescript/announcing-typescript-6-0/) (`G10`) preserves `typedoc` and `@astrojs/check` compatibility until TS 7 peer support lands.
- **Layered, network-isolated testing (`G8`, `G12`):** Fast `stage-functional` [Vitest](https://vitest.dev/guide/browser/) + Testing Library + `jsdom` tests fail unhandled network requests via [MSW 3 `onUnhandledFrame: "error"`](https://github.com/mswjs/msw/releases) (`G12`), while `stage-build` Playwright runs against the built `out/` directory served with complete static MIME types (`G8`).
- **Defense-in-depth WCAG 2.2 AA accessibility (`G1`):** Pairing static `oxlint` `jsx-a11y` rules, [`@axe-core/playwright`](https://playwright.dev/docs/accessibility-testing) explicitly tagged with `wcag22aa` and `best-practice` (`G1`, matching `.github/ACCESSIBILITY.md` and overriding [`axe-core`'s disabled-by-default `target-size` rule](https://raw.githubusercontent.com/dequelabs/axe-core/develop/lib/rules/target-size.json)), and Lighthouse accessibility gates (`>= 0.95`) addresses automation's [`57.38%` volume ceiling](https://www.deque.com/automated-accessibility-coverage-report/).
- **Deterministic budgets and T11-isolated preview scoring (`G4`, `G11`, `OQ3`):** [`size-limit`](https://github.com/ai/size-limit/blob/main/README.md) (`@size-limit/file` Brotli, `G11`) gates bundle growth inside `web:build`, while T11's isolated read-only [Lighthouse CI](https://github.com/GoogleChrome/lighthouse-ci/blob/main/docs/configuration.md) job fails cleanly on `version.txt` timeout — needing only an app-only skip-notice fix (`G4`, `OQ3`).
- **Egress-safe telemetry opt-out and faithful conditional wiring (`G2`, `G3`, `G9`, `OQ1`):** Setting `NEXT_TELEMETRY_DISABLED=1` / `ASTRO_TELEMETRY_DISABLED=1` via `mise` (`G2`) avoids outbound telemetry in `egress-policy: block` jobs, `blocks/web/env.example.jinja` documents every `WEB_*` variable (`G3`), and conditional guards omit Lighthouse/TypeDoc claims or artifacts when `docs` or `pages` is off (`G9`, `OQ1`).

#### 2. Directory & File Structure: Current vs. Ideal

Conditional paths: `web_app` is `apps/web/` when `primary != 'web'` or `.` (repo root) when `primary = web`; Next.js renders `next.config.ts` and `src/app/`, whereas Astro renders `astro.config.mjs`, `src/pages/`, and `src/styles/`; `src/lib/api.ts` requires `contract`; `previews.yml` requires `docs` and `pages`.

```text
Current Repo Setup (Live 2026-11-27)                 Ideal Target Setup
──────────────────────────────────────────────────  ──────────────────────────────────────────────────
blocks/web/                                         blocks/web/
├── block.toml (uses = wasm, contract)      [keep]  ├── block.toml (uses = wasm, contract)      [keep]
├── mise.toml.jinja (.config/mise/tasks)   [D1.1]   ├── mise.toml.jinja                 [question - OQ1]
├── tools.toml.jinja                        [keep]  ├── tools.toml.jinja                        [keep]
└── ci/{build,functional,quality}.yml.jinja [keep]  ├── env.toml.jinja                      [add - G2]
                                                    ├── env.example.jinja                   [add - G3]
                                                    └── ci/{build,functional,quality}.yml.jinja [keep]

blocks/node/                                        blocks/node/
└── {block,env,mise,tools,env.example}*     [keep]  └── {block,env,mise,tools,env.example}*     [keep]

template/                                           template/
├── .config/mise/config.toml.jinja        [change]  ├── .config/mise/config.toml.jinja (env.toml)  [G2]
├── .config/mise/conf.d/web.toml.jinja      [keep]  ├── .config/mise/conf.d/web.toml.jinja      [keep]
├── .config/oxlintrc.json.jinja             [keep]  ├── .config/oxlintrc.json.jinja             [keep]
├── .env.example.jinja (no WEB_* keys)    [change]  ├── .env.example.jinja (includes WEB_* keys) [G3]
├── .github/ACCESSIBILITY.md.jinja          [keep]  ├── .github/ACCESSIBILITY.md.jinja          [keep]
├── .github/workflows/                              ├── .github/workflows/
│   ├── main.yml.jinja                      [keep]  │   ├── main.yml.jinja                      [keep]
│   └── previews.yml.jinja (T11 isolated) [change]  │   └── previews.yml.jinja (fix notice) [change - G4]
├── pnpm-workspace.yaml.jinja               [keep]  ├── pnpm-workspace.yaml.jinja      [keep - G10/OQ1]
├── .agents/skills/web/SKILL.md.jinja       [keep]  ├── .agents/skills/web/SKILL.md.jinja       [keep]
├── docs/reference/ts.md.jinja              [keep]  ├── docs/reference/ts.md.jinja              [keep]
└── <web_app>/ (apps/web/ or . if primary=web)      └── <web_app>/ (apps/web/ or . if primary=web)
    ├── README.md.jinja               [change - G9]     ├── README.md.jinja               [change - G9]
    ├── package.json.jinja         [question - OQ1]     ├── package.json.jinja         [question - OQ1]
    ├── tsconfig.json.jinja           [change - G6]     ├── tsconfig.json.jinja           [change - G6]
    ├── next.config.ts.jinja       [change - G7/OQ2]    ├── next.config.ts.jinja       [change - G7/OQ2]
    ├── astro.config.mjs.jinja              [keep]      ├── astro.config.mjs.jinja              [keep]
    ├── lighthouserc.json.jinja    [question - OQ1]     ├── lighthouserc.json.jinja    [question - OQ1]
    ├── typedoc.json.jinja         [question - OQ1]     ├── typedoc.json.jinja         [question - OQ1]
    ├── vitest.config.ts.jinja              [keep]      ├── vitest.config.ts.jinja              [keep]
    ├── playwright.config.ts.jinja          [keep]      ├── playwright.config.ts.jinja          [keep]
    ├── src/app/{layout,page}.tsx.jinja     [keep]      ├── src/app/{layout,page}.tsx.jinja     [keep]
    ├── (no Next.js not-found.tsx)       [add - G5]     ├── src/app/not-found.tsx.jinja       [add - G5]
    ├── src/pages/{404,index}.astro.jinja   [keep]      ├── src/pages/{404,index}.astro.jinja   [keep]
    ├── src/lib/{site,stats,api}.ts.jinja   [keep]      ├── src/lib/{site,stats,api}.ts.jinja   [keep]
    ├── tests/{setup,stats,TextStats}*      [keep]      ├── tests/{setup,stats,TextStats}*      [keep]
    └── e2e/                                            └── e2e/
        ├── home.spec.ts.jinja        [change - G1]         ├── home.spec.ts.jinja        [change - G1]
        └── serve.mjs.jinja           [change - G8]         └── serve.mjs.jinja           [change - G8]

tests/                                              tests/
├── integration/test_render_structure.py [change]   ├── integration/test_render_structure.py [G1..G7]
├── renders/test_render_verbs.py            [keep]  ├── renders/test_render_verbs.py            [keep]
└── snapshots/polyglot/              [change - G*]  └── snapshots/polyglot/        [refresh - G1..G9]
```

#### 3. Architecture & Execution Flows: Current vs. Ideal

**Flow A:** Local & PR CI Quality, Test, Build, and E2E Pipeline

Current (As-Is):

```mermaid
flowchart LR
    src["web sources and configs"] --> qual["stage-quality: oxlint and web:types without erasableSyntaxOnly or typedRoutes"]
    qual --> func["stage-functional: Vitest jsdom and MSW 3 onUnhandledFrame error"]
    func --> bld["stage-build: web:build with telemetry enabled and size-limit"]
    bld --> srv["e2e/serve.mjs with partial MIME map and default Next 404"]
    srv --> e2e["Playwright and axe analyze without wcag22aa tags"]
```

Ideal (Target):

```mermaid
flowchart LR
    src["web sources plus env.toml and env.example G2 G3"] --> qual["stage-quality: oxlint and web:types with erasableSyntaxOnly G6 and typedRoutes G7"]
    qual --> func["stage-functional: Vitest jsdom and MSW 3 onUnhandledFrame error"]
    func --> bld["stage-build: web:build with telemetry disabled G2, not-found.tsx G5, size-limit"]
    bld --> srv["e2e/serve.mjs with full static MIME types G8"]
    srv --> e2e["Playwright and axe with explicit wcag22aa and best-practice tags G1"]
```

**Flow B:** GitHub Pages Deploy and T11-Isolated PR Preview Lighthouse Pipeline

Current (Live 2026-11-27 After T11):

```mermaid
flowchart LR
    pr["pr.yml web-build uploads app artifact"] --> prev["previews.yml deploy: prints No site artifact on app-only PR G4"]
    prev --> pub["web:preview deploys /pr-n/app/ with noindex"]
    pub --> lhci["previews.yml lighthouse: perms empty, cache none, 300s version.txt fail"]
    main["main.yml docs-dev with harden-runner egress block"] --> dep["web:deploy runs web:build with telemetry active G2"]
    dep --> pages["gh-pages /app/"]
```

Ideal (Target):

```mermaid
flowchart LR
    pr["pr.yml web-build uploads app artifact"] --> prev["previews.yml deploy: checks has-site and has-app before notice G4"]
    prev --> pub["web:preview deploys /pr-n/app/ with noindex"]
    pub --> lhci["previews.yml lighthouse: perms empty, cache none, 300s version.txt fail"]
    main["main.yml docs-dev with harden-runner egress block"] --> dep["web:deploy runs web:build with telemetry disabled G2"]
    dep --> pages["gh-pages /app/"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Ideal Action | Gap / Q |
| :--- | :--- | :--- | :--- | :--- |
| `blocks/web/{block,mise,tools}.toml.jinja` | `Block-fragment` (`blocks/web/`) | Composes `blocks.toml`, `.config/mise/config.toml`, CI verbs (Flows A & B) | Keep (`web:docs` gating open) | `OQ1` |
| `blocks/web/ci/{quality,functional,build}.yml.jinja` | `Block-fragment` (`blocks/web/ci/`) | Feeds `.github/workflows/ci.yml` stages `quality`, `functional`, `build` (Flow A) | Keep | `G12` |
| `blocks/web/env.toml.jinja` | `Block-fragment` (`blocks/web/`) | Included by `template/.config/mise/config.toml.jinja`; disables Next/Astro telemetry (Flows A & B) | Add telemetry env vars | `G2` |
| `blocks/web/env.example.jinja` | `Block-fragment` (`blocks/web/`) | Feeds `.env.example` & `Derived` `docs/reference/configuration.md` via `docs:gen` | Add `WEB_*` docs | `G3` |
| `template/.config/mise/conf.d/{% if 'web' in enabled_blocks %}web.toml{% endif %}.jinja` | `Seed-once` (`_skip_if_exists`) | Included in `.config/mise/config.toml`; pins defer to pnpm catalog for Renovate | Keep | — |
| `template/.../e2e/home.spec.ts.jinja` | `Template-managed` (`template/`) | Flow A `web:test-e2e`; enforces Playwright + axe WCAG 2.2 AA (`.github/ACCESSIBILITY.md`) | Add `wcag22aa` `withTags` | `G1` |
| `template/.../e2e/serve.mjs.jinja` | `Template-managed` (`template/`) | Flow A `web:test-e2e` Playwright `webServer` serving `out/` | Add `.mjs`/font/image MIME types | `G8` |
| `template/.../src/{% if web_framework == 'next' %}app{% endif %}/not-found.tsx.jinja` | `Template-managed` (`template/`) | Flow A `web:build` -> `out/404.html` parity with `404.astro.jinja` | Add custom Next.js 404 page | `G5` |
| `template/.../tsconfig.json.jinja` | `Template-managed` (`template/`) | Flow A `web:types` (`next typegen && tsc` / `astro check`) | Add `erasableSyntaxOnly: true` | `G6` |
| `template/.../{% if web_framework == 'next' %}next.config.ts{% endif %}.jinja` | `Template-managed` (`template/`) | Flow A `web:build` & `web:types`; sets `output: "export"`, `basePath`, `env` | Add `typedRoutes`, drop default `reactStrictMode` | `G7`, `OQ2` |
| `template/.../{% if web_framework == 'astro' %}astro.config.mjs{% endif %}.jinja` | `Template-managed` (`template/`) | Flow A `web:build` & `web:types`; sets `output: "static"`, `base`, `vite.define` | Keep | — |
| `template/.../package.json.jinja` | `Template-managed` (`template/`) | Flow A `node:setup`, `web:build` (`size-limit` `200 kB`), workspace `catalog:` | Keep (`lhci`/`typedoc` gating open) | `G11`, `OQ1` |
| `template/.../lighthouserc.json.jinja` | `Template-managed` (`template/`) | Flow B `previews.yml` `lhci autorun` (`a11y >= 0.95`, `target: filesystem`) | Keep or gate on `docs and pages` | `OQ1`, `OQ3` |
| `template/.../typedoc.json.jinja` | `Template-managed` (`template/`) | `web:docs` -> `Derived` `docs/api/ts/` (`docs/reference/ts.md`) | Keep or gate on `docs` | `OQ1` |
| `template/.../README.md.jinja` | `Template-managed` (`template/`) | Package landing docs (`apps/web/README.md` when `primary != 'web'`) | Guard Lighthouse line on `docs and pages` | `G9`, `OQ1` |
| `template/.../{vitest,playwright}.config.ts.jinja`, `tests/setup.ts.jinja` | `Template-managed` (`template/`) | Flow A `web:test-unit` (MSW 3 `onUnhandledFrame`) & `web:test-e2e` | Keep | `G12` |
| `template/.github/workflows/previews.yml.jinja` | `Template-managed` **`[PROTECTED PATH]`** | Flow B PR `/pr-<n>/app/` + T11-isolated `lighthouse` job | Fix app-only `Skip without a site artifact` notice | `G4`, `OQ3` |
| `template/.github/workflows/main.yml.jinja` | `Template-managed` **`[PROTECTED PATH]`** | Flow B `docs-dev` `web:deploy --push` under `harden-runner` block | Keep (benefits from `G2`) | `G2` |
| `template/{% if 'node' in enabled_blocks %}pnpm-workspace.yaml{% endif %}.jinja` | `Template-managed` (shared w/ `T40`) | Workspace packages, `minimumReleaseAge: 10080`, `strictDepBuilds`, TS `6.0.3` pin | Keep TS 6 bridge (`lhci`/`typedoc` open) | `G10`, `OQ1` |
| `template/.config/{% if 'node' in enabled_blocks %}oxlintrc.json{% endif %}.jinja` | `Template-managed` (shared w/ `T40`) | Flow A `node:lint` (`react`, `jsx-a11y`, `nextjs` plugins) | Keep | `G12` |
| `template/.agents/skills/.../web/SKILL.md.jinja`, `template/.github/ACCESSIBILITY.md.jinja` | `Template-managed` (`.agents/**` review-protected) | Agent rules & WCAG 2.2 AA commitment enforced by `G1` | Keep | `G1` |
| `docs/api/ts/` & `docs/reference/configuration.md` | `Derived` (`web:docs`, `docs:gen`) | Published docs site (`reference/ts.md`, `reference/configuration.md`) | Regenerated from `G3` (`OQ1` for `api/ts`) | `G3`, `OQ1` |
| `tests/integration/test_render_structure.py`, `tests/renders/test_render_verbs.py`, `tests/snapshots/polyglot/` | `Generator-only` (`tests/`) | Enforces structure, strict TS, budgets, verbs, and rendered diffs | Add `G1`–`G7` assertions; refresh `snapshots/` | `G1`–`G9` |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Quick wins / low-risk alignments:** `G1` (`home.spec.ts.jinja`), `G3` (`blocks/web/env.example.jinja`), `G5` (`not-found.tsx.jinja`), `G6` (`tsconfig.json.jinja`), `G7` (`next.config.ts.jinja`, pending `OQ2`), `G8` (`serve.mjs.jinja`), and `G9` (`README.md.jinja`) are self-contained edits inside `blocks/web/` and `template/.../{{ block_folders['web'] }}/`. None alter `markurtz/template`'s own `python`-size root copy (`web` is `Blk`).
- **Structural / template changes:** `G2` adds `blocks/web/env.toml.jinja` (included by `template/.config/mise/config.toml.jinja`, changing rendered `.config/mise/config.toml` in `web` repos), `G4` updates **`[PROTECTED PATH]`** `template/.github/workflows/{% if 'docs' in enabled_blocks and pages %}previews.yml{% endif %}.jinja`, and `OQ1` (if Option A is chosen) adds conditional gates across `package.json.jinja`, `pnpm-workspace.yaml.jinja`, `lighthouserc.json.jinja`, `typedoc.json.jinja`, and `blocks/web/mise.toml.jinja`. Stage C propagates via `mise run self` -> `mise run gen` -> `mise run format` -> `mise run snapshots` -> `mise run check` & `mise run test-int`.
- **Backwards compatibility & migration impact:** No `copier.yml` `_migrations` script is required, and `_skip_if_exists` (`copier.yml:18-29`) does not block any `G1`–`G9` file. Downstream repositories running `copier update` can hit stricter checks from `G1` (`target-size` 24px minimum), `G6` (`erasableSyntaxOnly` disallowing `enum` / parameter properties), and `G7` (`typedRoutes`), so Stage C should record concise upgrade notes under `CHANGELOG.md` `Migrations`.
- **Cross-topic dependencies & boundaries:** Coordinate shared template files before Stage C merges: `T07` (`.config/mise/config.toml.jinja` and `.config/mise/tasks/`), `T40` (`blocks/node.md` — `pnpm-workspace.yaml.jinja`, `oxlintrc.json.jinja`, `node/{lint,format}.jinja`), `T11` (`previews.yml.jinja` and `main.yml.jinja`), `T25` (`.github/ACCESSIBILITY.md.jinja`), `T32` (`blocks/docs.md` — `_pages.sh.jinja`, `zensical.toml.jinja`, `reference/ts.md.jinja`), `T43` (`blocks/contract.md` — `WEB_API_URL` and `src/lib/api.ts.jinja`), and `T45` (`blocks/desktop.md` — Tauri `frontendDist` `out/` and dev ports `3000`/`4321`).
- **What we intentionally keep as-is:** `G10` (`typescript: 6.0.3` bridge pin until `typedoc` and `@astrojs/check` add TS 7 peer support), `G11` (single `200 kB` Brotli aggregate `size-limit` rule for starters), `G12` (`jsdom` + MSW 3 in `stage-functional`, Chromium-only Playwright without Linux binary caching, `oxlint` + `astro check` split), and bash 3.2 compatibility in `blocks/web/mise.toml.jinja`.

### Derivations (`D1`–`D7`), Rules (`R1`–`R6`) & Interactive Decision Index

> [!NOTE]
> Interactive decision package generated at `.renders/decision-41-web.html` (gitignored). Settled defaults (`S1`–`S5`) lock static-first `out/` exports (`S1`), `pnpm` 7-day catalog cooldown (`S2`), MSW 3 `onUnhandledFrame: "error"` (`S3`), T11's isolated read-only `lighthouse` job (`S4`), and bash 3.2 / 4-tier ownership (`S5`).

- **Derivations & Rules:** `D1` (static exports neutralize RSC/middleware CVEs) + `D2` (`axe` 57.38% coverage skips `target-size` unless tagged) -> **`R1`** (`D2.1` / `G1`); `D5` (telemetry hits `egress-policy: block`) -> **`R2`** (`D1.2` / `G2`, `D4.1` / `G3`); `D3` (TS 6 peer cap) + `D4` (`erasableSyntaxOnly`/`typedRoutes`) -> **`R3`** (`D1.3` / `G10`, `D2.3` / `G6`, `D2.4` / `G7`); `D1` -> **`R4`** (`D2.2` / `G5`, `D4.2` / `G8`); `D6` (unconditional Lighthouse/TypeDoc mismatch) -> **`R5`** (`D1.1` / `G9`, `D3.1` / `G4`); `D7` (`jsdom` vs Playwright split) -> **`R6`** (`D3.2` / `G11`, `D3.3` / `G12`).
- **Decision Cards (`12`):** `L1` (`D1.1` -> `G9`/`OQ1`, `D1.2` -> `G2`, `D1.3` -> `G10`); `L2` (`D2.1` -> `G1`, `D2.2` -> `G5`, `D2.3` -> `G6`, `D2.4` -> `G7`/`OQ2`); `L3` (`D3.1` -> `G4`/`OQ3` **`[PROTECTED PATH]`**, `D3.2` -> `G11`, `D3.3` -> `G12`); `L4` (`D4.1` -> `G3`, `D4.2` -> `G8`).

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write `docs/concepts/blocks/web.md` until the reconciliation decisions below are approved.

### Disposition per Gap

| Gap | Proposed Path Forward (File & Flow) | Disposition | Stage A Source | Cost to Change | Cost to Leave |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **G1** *(WCAG 2.2 AA tags omitted in `axe-core`)* | Pass `.withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"])` in `e2e/home.spec.ts.jinja` (Flow A `web:test-e2e`; `D2.1`) | `Adopt (Change System)` | [`axe-core` `rule-descriptions.md`](https://raw.githubusercontent.com/dequelabs/axe-core/develop/doc/rule-descriptions.md), [`target-size.json`](https://raw.githubusercontent.com/dequelabs/axe-core/develop/lib/rules/target-size.json), [Playwright A11y](https://playwright.dev/docs/accessibility-testing) | 1 template file + `polyglot` snapshot refresh + `test_render_structure.py` assertion; note `CHANGELOG.md` `Migrations` for 24px `target-size` | `web:test-e2e` silently skips WCAG 2.2 AA (`target-size`), creating false confidence against `.github/ACCESSIBILITY.md` |
| **G2** *(Framework telemetry not disabled)* | Add `blocks/web/env.toml.jinja` setting `NEXT_TELEMETRY_DISABLED = "1"` (or `ASTRO_TELEMETRY_DISABLED = "1"`), included by `template/.config/mise/config.toml.jinja` (Flows A & B; `D1.2`) | `Adopt (Change System)` | [Next.js Telemetry](https://nextjs.org/telemetry), [Astro CLI](https://docs.astro.build/en/reference/cli-reference/) | New `blocks/web/env.toml.jinja` + `polyglot` snapshot; rendered `.config/mise/config.toml` is `[protected]` in downstream `web` repos (not root) | Builds emit outbound telemetry pings during `main.yml` `egress-policy: block` jobs and unpinned CI runs |
| **G3** *(Web env vars undocumented)* | Add `blocks/web/env.example.jinja` documenting `WEB_BASE_PATH`, `WEB_API_URL` (`contract`), and `WEB_E2E_API_PORT` (`contract` + `db`) for `.env.example` & `docs:gen` (`D4.1`) | `Adopt (Change System)` | Repo convention (`AGENTS.md` + `blocks/*/env.example.jinja` + `docs:gen`) | New `blocks/web/env.example.jinja` + `polyglot` snapshot (`docs/reference/configuration.md` & `.env.example`) | `WEB_BASE_PATH`, `WEB_API_URL`, and `WEB_E2E_API_PORT` remain invisible in `.env.example` and generated `configuration.md` |
| **G4** *(`previews.yml` app-only skip notice)* | T11 already isolated `lighthouse` (`permissions: {}`, `cache-mode: none`, 300s `version.txt` hard fail); guard `"No site artifact"` in `previews.yml.jinja:68-70` with `&& has-app != 'true'` (Flow B; `D3.1`) | `Adopt (Change System)` | [Playwright/PNPM CI](https://github.com/GoogleChrome/lighthouse-ci/blob/main/docs/configuration.md) | Edits **`[PROTECTED PATH]`** `template/.github/workflows/{% if 'docs' in enabled_blocks and pages %}previews.yml{% endif %}.jinja` + `polyglot` snapshot | App-only PRs emit confusing `"No site artifact"` notice on `deploy` job |
| **G5** *(Next.js missing `not-found.tsx`)* | Add `template/.../src/{% if web_framework == 'next' %}app{% endif %}/not-found.tsx.jinja` matching `404.astro.jinja` (Flow A `web:build` -> `out/404.html`; `D2.2`) | `Adopt (Change System)` | [Next.js `not-found.js`](https://nextjs.org/docs/app/api-reference/file-conventions/not-found) | 1 new template file + `polyglot` snapshot + `test_render_structure.py` check | Next.js static export emits Next's generic 404 without site title or home link, unlike Astro |
| **G6** *(`tsconfig.json` lacks `erasableSyntaxOnly`)* | Add `"erasableSyntaxOnly": true` to `compilerOptions` in `tsconfig.json.jinja` (Flow A `web:types`; `D2.3`) | `Adopt (Change System)` | [TypeScript 5.8](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-8.html), [`biomejs/website`](https://raw.githubusercontent.com/biomejs/website/main/tsconfig.json) | 1-line edit in `tsconfig.json.jinja` + `polyglot` snapshot; note in `CHANGELOG.md` `Migrations` | Allows non-erasable TS syntax (`enum`, parameter properties) that fails native runtime type-stripping |
| **G7** *(`next.config.ts` `typedRoutes` / `reactStrictMode`)* | Add `typedRoutes: true` and remove redundant `reactStrictMode: true` in `next.config.ts.jinja` (Flow A `web:types` & `web:build`; `D2.4`) | `Adopt (Change System)` *(see OQ2)* | [`nodejs/nodejs.org` `next.config.mjs`](https://raw.githubusercontent.com/nodejs/nodejs.org/main/apps/site/next.config.mjs), [Next.js `reactStrictMode`](https://nextjs.org/docs/app/api-reference/config/next-config-js/reactStrictMode) | 2-line edit in `next.config.ts.jinja` + `polyglot` snapshot; note in `CHANGELOG.md` `Migrations` | Misses compile-time `<Link>` route checking; keeps redundant default flag |
| **G8** *(`e2e/serve.mjs` missing common static MIME types)* | Add `.mjs`, `.woff2`, `.webp`, `.avif`, `.jpg`, `.jpeg`, `.webmanifest` to `types` in `e2e/serve.mjs.jinja` (Flow A `web:test-e2e`; `D4.2`) | `Adopt (Change System)` | Standard browser MIME enforcement for ES modules & fonts | 1-block edit in `e2e/serve.mjs.jinja` + `polyglot` snapshot | Future `.mjs` or `.woff2` assets served as `application/octet-stream` fail strict browser checks |
| **G9** *(`web` rendered without `docs`/`pages`)* | Guard Lighthouse CI sentence in `README.md.jinja:20` behind `{% if 'docs' in enabled_blocks and pages %}`; decide broader `lighthouserc.json`/`@lhci/cli`/`typedoc` gating in `OQ1` (`D1.1`) | `Adopt (Change System)` *(README fix; OQ1 for broader gating)* | Internal template consistency (`block.toml` vs `README.md.jinja`) | 1-line edit in `README.md.jinja` (plus optional `OQ1` files) + snapshot refresh | `apps/web/README.md` promises PR preview Lighthouse scores that do not exist when `docs` or `pages` is off |
| **G10** *(`typescript: 6.0.3` bridge pin vs TS `7.0.2`)* | Keep `typescript: 6.0.3` in `pnpm-workspace.yaml.jinja` until `typedoc` and `@astrojs/check` declare TS 7 support (Flow A `web:types` & `web:docs`; `D1.3`) | `Keep (Document Rationale)` | [`TypeDoc package.json`](https://raw.githubusercontent.com/TypeStrong/typedoc/master/package.json), `@astrojs/check` npm metadata | None | Upgrading to TS 7 today breaks `web:docs` (`typedoc`) and Astro `web:types` (`@astrojs/check`) |
| **G11** *(Single `out/**/*.js` `200 kB` `size-limit` budget)* | Keep single `200 kB` Brotli aggregate rule in `package.json.jinja` for the starter app (Flow A `web:build`; `D3.2`); document per-route/CSS split pattern in Stage D essay | `Keep (Document Rationale)` | [`size-limit` README](https://raw.githubusercontent.com/ai/size-limit/main/README.md), [`withastro/starlight` `package.json`](https://raw.githubusercontent.com/withastro/starlight/main/package.json) | None | Per-route budgets break generic framework-agnostic starters once users customize routes |
| **G12** *(`jsdom`, Chromium-only Playwright, `oxlint` JS/TS scope)* | Keep `jsdom` + MSW 3 in `vitest.config.ts.jinja` / `tests/setup.ts.jinja` (Flow A `web:test-unit`), Chromium-only Playwright without Linux cache (`web:test-e2e`), and `oxlint` + `astro check` split (`D3.3`) | `Keep (Document Rationale)` | [Playwright CI](https://playwright.dev/docs/ci), [Vitest Browser Mode](https://vitest.dev/guide/browser/), [Oxc Plugins](https://oxc.rs/docs/guide/usage/linter/plugins.html) | None | Switching unit tests to browser mode slows `stage-functional`; caching Linux Playwright browsers omits system libs |

### Planned Stage C System Changes

1. **`G1` / `D2.1` (`Template-managed`, Flow A):** `template/{% if 'web' in enabled_blocks %}{{ block_folders['web'] }}{% endif %}/e2e/home.spec.ts.jinja` — add `.withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"])` to `AxeBuilder`.
2. **`G2` / `D1.2` (`Block-fragment`, Flows A & B):** `blocks/web/env.toml.jinja` *(new file)* — set `NEXT_TELEMETRY_DISABLED = "1"` (or `ASTRO_TELEMETRY_DISABLED = "1"`), included by `template/.config/mise/config.toml.jinja`. *Note: changes rendered `.config/mise/config.toml` in `web`-enabled downstream repos (`[PROTECTED PATH]` in generated repos; `markurtz/template` root does not enable `web`).*
3. **`G3` / `D4.1` (`Block-fragment`, Derived docs/env):** `blocks/web/env.example.jinja` *(new file)* — document `WEB_BASE_PATH`, `WEB_API_URL`, and `WEB_E2E_API_PORT`.
4. **`G4` / `D3.1` (`Template-managed`, `[PROTECTED PATH]`, Flow B):** `template/.github/workflows/{% if 'docs' in enabled_blocks and pages %}previews.yml{% endif %}.jinja` — guard `"No site artifact"` notice (`lines 68-70`) with `&& steps.meta.outputs.has-app != 'true'` while preserving T11's `lighthouse` isolation (`permissions: {}`, `cache-mode: none`, 300s `version.txt` hard fail).
5. **`G5` / `D2.2` (`Template-managed`, Flow A):** `template/{% if 'web' in enabled_blocks %}{{ block_folders['web'] }}{% endif %}/src/{% if web_framework == 'next' %}app{% endif %}/not-found.tsx.jinja` *(new file)* — branded Next.js 404 page with `<Link href="/">`.
6. **`G6` / `D2.3` (`Template-managed`, Flow A):** `template/{% if 'web' in enabled_blocks %}{{ block_folders['web'] }}{% endif %}/tsconfig.json.jinja` — add `"erasableSyntaxOnly": true`.
7. **`G7` / `D2.4` / `OQ2` (`Template-managed`, Flow A):** `template/{% if 'web' in enabled_blocks %}{{ block_folders['web'] }}{% endif %}/{% if web_framework == 'next' %}next.config.ts{% endif %}.jinja` — add `typedRoutes: true` and remove redundant `reactStrictMode: true` (pending `OQ2`).
8. **`G8` / `D4.2` (`Template-managed`, Flow A):** `template/{% if 'web' in enabled_blocks %}{{ block_folders['web'] }}{% endif %}/e2e/serve.mjs.jinja` — add `.mjs`, `.woff2`, `.webp`, `.avif`, `.jpg`, `.jpeg`, `.webmanifest` MIME types.
9. **`G9` / `D1.1` / `OQ1` (`Template-managed`, Flow B):** `template/{% if 'web' in enabled_blocks %}{{ block_folders['web'] }}{% endif %}/{% if block_folders['web'] != '.' %}README.md{% endif %}.jinja` — guard Lighthouse preview sentence on `'docs' in enabled_blocks and pages` (plus conditional gating of `lighthouserc.json.jinja`, `typedoc.json.jinja`, `package.json.jinja`, `pnpm-workspace.yaml.jinja`, and `blocks/web/mise.toml.jinja` if `OQ1` / `D1.1` Option A is approved).
10. **`G1`, `G2`, `G5`, `G6`, `G7` (`Generator-only` tests):** `tests/integration/test_render_structure.py` — assert WCAG 2.2 tags in `home.spec.ts`, telemetry opt-out in `.config/mise/config.toml`, `not-found.tsx` in Next.js renders, and `erasableSyntaxOnly` in `tsconfig.json`.
11. **Propagation & Verification:** Run `mise run self`, `mise run gen`, `mise run format`, `mise run snapshots`, `mise run check`, `mise run self --check`, and `mise run test-int` (plus `CHANGELOG.md` `Migrations` notes for `G1`/`G6`/`G7`).

### Open Questions for Maintainer Review

- **OQ1 / `D1.1` (`G9` — `web` without `docs` or `pages: false`, Flows A & B):** Today `lighthouserc.json.jinja`, `@lhci/cli` (`pnpm-workspace.yaml.jinja` / `package.json.jinja`), `typedoc.json.jinja`, and `web:docs` (`blocks/web/mise.toml.jinja`) are rendered even when `docs` or `pages` is off, leaving `lighthouserc.json` unused and `web:docs` writing HTML into an unserved `docs/api/ts/`.
  - *Option A (Recommended):* Gate `lighthouserc.json.jinja` + `@lhci/cli` on `'docs' in enabled_blocks and pages`, and gate `typedoc.json.jinja` + `typedoc` + `web:docs` on `'docs' in enabled_blocks` (alongside the `README.md.jinja` guard in `G9`).
  - *Option B:* Add standalone GitHub Pages deployment for `web` when `docs` is off and `pages` is true.
  - *Option C:* Keep rendering all config files and only apply the 1-line `README.md.jinja` guard (`G9`).
- **OQ2 / `D2.4` (`G7` — `typedRoutes: true` & `reactStrictMode` in `next.config.ts.jinja`, Flow A):**
  - *Option A (Recommended):* Enable `typedRoutes: true` (aligning with `next typegen` in `web:types` and `nodejs/nodejs.org`) and remove explicit `reactStrictMode: true` (now default in Next.js App Router).
  - *Option B:* Leave `next.config.ts.jinja` unchanged.
- **OQ3 / `D3.1` (`G4` — Lighthouse CI execution model, Flow B):**
  - *Option A (Recommended):* Keep Lighthouse CI scoring live preview URLs in `previews.yml.jinja` (preserving T11's isolated `lighthouse` job and fixing the app-only notice in `G4`).
  - *Option B:* Switch to `lhci autorun --collect.staticDistDir=./out` inside `blocks/web/ci/build.yml.jinja` (`web-build`, covering fork/bot PRs and non-Pages repos, at the cost of losing real CDN/subpath/HTTPS verification).

### Sign-Off Record

- **Decision Status:** `Pending`
- **Approved By:** `TBD (awaiting maintainer reply)`
- **Date:** `Pending`
- **Notes:** `Awaiting maintainer decision on G1–G12 and OQ1–OQ3 (including explicit sign-off on protected workflow path previews.yml.jinja in G4 and web env.toml.jinja in G2).`

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:** `Pending Stage B sign-off`
- **Checks Run:** `Pending Stage B sign-off`

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/blocks/web.md` *(to be authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, `.config/vale/styles/config/vocabularies/Project/accept.txt`, [PRD](../docs-deep-dives-prd.md) status
- **Verification Results:**
  - [ ] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`)
  - [ ] `mise run format --check && mise run check`
  - [ ] `mise run docs:links && mise run docs:prose` (`0` Vale errors)
  - [ ] `mise run self --check` *(if Stage C modified templates/blocks)*

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
