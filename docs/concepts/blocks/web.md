---
title: "The web Block: Static Frontends, Accessibility, and Budgets"
description: "How companion web applications combine static-first Next.js or Astro exports, strict erasable TypeScript, isolated unit and cross-browser E2E testing, WCAG 2.2 AA enforcement, and compressed size budgets inside a zero-SaaS CI pipeline."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# The `web` Block: Static Frontends, Accessibility, and Budgets

Web frontends inside engineering repositories face an asymmetric failure mode: they must ship fast interactive interfaces cleanly whether deployed beside a Python API, packaged inside a desktop shell, or published solo to static hosting, yet live server runtimes, unguarded client bundles, and skipped accessibility checks introduce fragile security and quality regressions long before production. Treating the frontend as a deterministic, statically exported TypeScript artifact checked across fast offline tests, real browsers, compressed byte caps, and self-contained Lighthouse runs eliminates runtime server exposure without sacrificing developer ergonomics.

- **Static-first output across two frameworks and layouts:** Both [Next.js static exports](https://nextjs.org/docs/app/guides/static-exports) (`output: "export"`) and [Astro static builds](https://astro.build/blog/astro-7/) (`output: "static"`) compile into `out/` without a Node runtime server, supporting subpath deployments (`/app/`), custom `404.html` pages, and either `apps/web/` or root-repo layouts seamlessly.
- **Strict TypeScript decoupled from full builds:** Compiler settings pair `strict`, `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, and [`erasableSyntaxOnly`](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-8.html) with standalone type-checking (`next typegen && tsc` or `astro check`) while holding the TypeScript `6.0.3` bridge release for downstream AST tools.
- **Layered verification, accessibility depth, and zero-SaaS CI:** Fast `jsdom` + MSW 3 unit tests with V8 coverage pair with multi-browser Playwright (`@axe-core/playwright` tagged for [WCAG 2.2 AA](https://www.w3.org/TR/WCAG22/)), compressed [`size-limit`](https://github.com/ai/size-limit/blob/main/README.md) JavaScript and CSS budgets, and artifact-backed [Lighthouse CI](https://github.com/GoogleChrome/lighthouse-ci/blob/main/docs/configuration.md) inside Stage 4 CI.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Contributors, maintainers, and platform engineers seeking a high-level architectural overview of the `web` block, the design rationale behind its choices, and how to adopt it externally or extend it internally.
> - **Reference Surface:** `blocks/web/`, `apps/web/` (or `.` when `primary = web`), `package.json`, `tsconfig.json`, `next.config.ts` / `astro.config.mjs`, `vitest.config.ts`, `playwright.config.ts`, `lighthouserc.json`, `typedoc.json`, `.config/mise/config.toml`, `.env.example`, and `.github/workflows/{ci,main}.yml`.
> - **Standards & Specifications:** [European Accessibility Act (Directive 2019/882)](https://eur-lex.europa.eu/eli/dir/2019/882/oj), [US DOJ ADA Title II Rule](https://www.ada.gov/resources/2024-03-08-web-rule/), [Core Web Vitals](https://web.dev/articles/vitals), [Interaction to Next Paint (INP)](https://web.dev/articles/inp), [TypeScript 6.0](https://devblogs.microsoft.com/typescript/announcing-typescript-6-0/), [Playwright CI](https://playwright.dev/docs/ci), [MSW 3 Releases](https://github.com/mswjs/msw/releases), W3C WCAG 2.2 AA, Deque Coverage Report, and WebAIM Million 2026 (linked inline below).

## Why Companion Web Apps Drift

Companion web interfaces break along four predictable seams when configured casually inside multi-language repositories:

1. **Unnecessary runtime server exposure:** Deploying dynamic Node servers or live React Server Component (RSC) endpoints for documentation UIs, dashboards, or interactive tools keeps live request parsers in production — leaving apps vulnerable to critical protocol and middleware flaws such as [`CVE-2025-55182`](https://react.dev/blog/2025/12/03/critical-security-vulnerability-in-react-server-components) (`CVSS 10.0`) and [`CVE-2025-29927`](https://api.osv.dev/v1/vulns/GHSA-f82v-jwr5-mffw) (`CVSS 9.1`).
2. **Silent accessibility compliance gaps:** Public digital accessibility laws (the EU EAA enforced since June 2025 and the US DOJ Title II web rule) establish WCAG AA as a baseline, yet automated scans detect only `57.38%` of real-world issues by volume ([Deque Coverage Report](https://www.deque.com/automated-accessibility-coverage-report/)) while [`axe-core`](https://raw.githubusercontent.com/dequelabs/axe-core/develop/doc/rule-descriptions.md) ships newer WCAG 2.2 AA rules such as `target-size` disabled by default. Meanwhile, `95.9%` of top home pages still fail detectable WCAG 2 checks ([WebAIM Million 2026](https://webaim.org/projects/million/)).
3. **Unbounded client payload bloat:** Without hard compressed byte caps and real-browser scoring, oversized icon barrels, stylesheet frameworks, and third-party scripts erode Core Web Vitals (`LCP <= 2.5s`, `INP <= 200ms`, `CLS <= 0.1`) unnoticed across pull requests.
4. **Slow monolithic CI and leaky external preview dependencies:** Running every browser engine on every PR, leaking framework telemetry inside egress-restricted runners, or coupling Lighthouse checks to external SaaS servers and CDN polling introduces flakiness and delays contributor feedback.

## Architecture and Lifecycle Overview

Built on top of the shared `node` workspace (`blocks/web/block.toml` declares `requires = ["node"]` and optional `uses = ["contract"]`), the `web` block separates fast static analysis, network-isolated component tests, compressed build artifacts, and Stage 4 browser verification into four deterministic stages:

```mermaid
flowchart LR
    s1["Stage 1 quality: Oxc lint and web:types"] --> s2["Stage 2 functional: Vitest MSW3 and V8 diff-cover"]
    s2 --> s3["Stage 3 build: Static out/ and size-limit budgets"]
    s3 --> s4["Stage 4 e2e: Playwright wcag22aa and static lhci"]
    s4 --> pages["main.yml deploy: bullfrog egress block to gh-pages /app/"]
```

Each layer owns a single responsibility across both Next.js and Astro starter variants:

| Layer | Key Files & Tasks | Architectural Responsibility |
| :--- | :--- | :--- |
| **Dual Layout & Static Parity** | `blocks/web/block.toml`, `next.config.ts`, `astro.config.mjs`, `not-found.tsx` / `404.astro`, `.config/mise/config.toml` | Places the app in `apps/web/` (or `.` when primary), compiles static assets into `out/`, honors `WEB_BASE_PATH` and `WEB_API_URL`, emits custom `404.html`, and disables CLI telemetry. |
| **Strict TypeScript & TS 6 Bridge** | `tsconfig.json`, `pnpm-workspace.yaml`, `web:types`, `typedoc.json` | Enforces `strict`, `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `erasableSyntaxOnly`, and Next.js `typedRoutes`, holding TS `6.0.3` for `typedoc` and `@astrojs/check`. |
| **Layered Testing & `TEST_CADENCE`** | `vitest.config.ts`, `tests/setup.ts`, `playwright.config.ts`, `e2e/home.spec.ts`, `web:test-unit`, `web:cov`, `web:test-e2e` | Isolates unit tests in `jsdom` with MSW 3 `onUnhandledFrame: "error"`, computes PR `diff-cover` and nightly V8 coverage, and serves `out/` via `serve` across progressive browser matrices. |
| **Accessibility, Budgets & TypeDoc** | `e2e/home.spec.ts`, `package.json`, `lighthouserc.json`, `web:build`, `web:docs` | Runs explicit WCAG 2.2 AA + `best-practice` `axe` scans, caps Brotli JS (`200 kB`) and CSS (`50 kB`) with `--ignore-missing`, runs filesystem Lighthouse assertions (`>= 0.95` a11y), and gates TypeDoc HTML on `docs`. |
| **Zero-SaaS CI & Pages Deploy** | `blocks/web/ci/*.yml.jinja`, `main.yml`, `.env.example`, `web:deploy` | Hands Stage 3's `web-out` artifact cleanly into Stage 4 E2E + static LHCI, documents every `WEB_*` key, and pushes `/app/` to `gh-pages` under `bullfrog` egress blocking. |

## Core Design Pillars

### 1. Static-First Output, Dual Layouts, and Framework Parity

Every generated web application compiles strictly to static files (`output: "export"` in Next.js 16.4, `output: "static"` in Astro 7.4) with zero runtime server processes:

- **Consistent `out/` build target (`dist/` stays free):** Both Next.js (`out/` default) and Astro (`outDir: "out"`) write built HTML, JS, CSS, and static assets into `out/` rather than `dist/`. Even when `web` sits at the repository root (`primary = web`), root `dist/` remains reserved for release archives or sibling packages without build-step collisions.
- **Framework choice matched to interactivity density:** Next.js fits client-rich React applications reusing App Router conventions and static route type generation; Astro compiles content-first pages with zero client JavaScript by default and hydrates React islands (`client:load`) only where interactive UI lives ([Astro static deploy docs](https://docs.astro.build/en/guides/deploy/github/)). Both integrate identically with `packages/client` (`contract`) via build-time `WEB_API_URL` and with Tauri (`desktop`) via `out/`.
- **GitHub Pages subpath, `404.html`, and telemetry hygiene:** Trailing slashes (`trailingSlash: true` / `"always"`), static image export (`images: { unoptimized: true }`), configurable `WEB_BASE_PATH` (`/repo/app` in `web:deploy`), and custom static 404 routes (`src/app/not-found.tsx` and `src/pages/404.astro`) guarantee identical subpath behavior between local static serving and GitHub Pages. Setting `NEXT_TELEMETRY_DISABLED=1` or `ASTRO_TELEMETRY_DISABLED=1` via `mise` keeps egress-blocked release/deploy runners ([Next.js Telemetry](https://nextjs.org/telemetry), [Astro CLI](https://docs.astro.build/en/reference/cli-reference/)) deterministic and quiet.

### 2. Strict, Runtime-Erasable TypeScript and the TS 6 Bridge

Type safety runs separately from formatting/linting (`oxfmt`/`oxlint` in Stage 1 `node-quality`) and full bundling:

- **Runtime-erasable strictness:** Alongside `strict`, `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, and `verbatimModuleSyntax`, enabling `erasableSyntaxOnly: true` forbids TypeScript constructs with runtime code generation (`enum`, parameter properties, runtime namespaces), keeping source code portable to Node native type stripping and native compilers. Next.js configurations add `typedRoutes: true` (matching `next typegen && tsc --noEmit` in `web:types`), while Astro runs `astro check --minimumSeverity warning` over `astro/tsconfigs/strictest`.
- **Intentional TypeScript `6.0.3` bridge pin:** Although [TypeScript 7.0](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/) ships a ~10x faster native Go compiler, ecosystem AST tools that consume the TypeScript compiler API — specifically `typedoc` and `@astrojs/check` — still declare `<= 6.0.x` peer ranges. Keeping `typescript: 6.0.3` in the root `pnpm-workspace.yaml` catalog preserves working `web:docs` and Astro type checks across both frameworks until upstream packages migrate.

### 3. Layered Testing, Progressive Cadence, and Network Isolation

Rather than running slow headless browsers for every logic assertion or skipping real rendering altogether, tests split into two complementary tiers governed by `TEST_CADENCE`:

1. **Fast unit and component tests in `jsdom` + MSW 3 (`web:test-unit`, `web:cov`):** Vitest executes component tests (`Testing Library`, `@testing-library/user-event`) in `jsdom` inside Stage 2 (`web-test`), while `setupServer().listen({ onUnhandledFrame: "error" })` fails any test making an unexpected HTTP or WebSocket call. Pull requests capture V8 coverage (`@vitest/coverage-v8`) to post advisory `diff-cover` tables in `$GITHUB_STEP_SUMMARY`, and nightly runs upload full `coverage/web.lcov` data toward `.coverage-baseline.json`.
2. **Real-browser E2E against the built `out/` artifact (`web:test-e2e`):** Playwright tests launch the compiled static output (plus a throwaway SQLite-backed FastAPI server when both `contract` and `db` are enabled) via `serve` with `NO_UPDATE_CHECK=1`, verifying exact static `404.html` routing and hydrated browser behavior. Under `TEST_CADENCE`, pull requests run `@smoke` specs (including home and 404 accessibility scans) on Chromium for fast turnaround, while `main`, `nightly`, and `weekly` runs expand Playwright across Chromium, Firefox, and WebKit (`playwright.config.ts`) and execute `@sanity` suites.

```text
Stage 2: web-test (jsdom + MSW 3) ──▶ PR diff-cover + nightly web-cov (.coverage-baseline.json)
Stage 3: web-build (out/ + size-limit) ──▶ artifact web-out (1 day)
Stage 4: web-test-e2e (WEB_E2E_SKIP_BUILD=1)
   ├── pr cadence      ──▶ Chromium only + @smoke specs + static lhci
   └── main / nightly  ──▶ Chromium + Firefox + WebKit + full specs + static lhci
```

### 4. Defense-in-Depth Accessibility, Bundle Budgets, and Zero-SaaS CI

Automated checks reinforce `.github/ACCESSIBILITY.md`'s WCAG 2.2 Level AA commitment without relying on external SaaS dashboards:

- **Static + DOM accessibility layers:** Pre-install `oxlint` `jsx-a11y` rules catch missing labels and semantic errors immediately; [`@axe-core/playwright`](https://playwright.dev/docs/accessibility-testing) passes `.withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"])` on every visited route (activating `axe-core`'s disabled-by-default [`target-size.json`](https://raw.githubusercontent.com/dequelabs/axe-core/develop/lib/rules/target-size.json) check); and Stage 4 Lighthouse CI enforces `categories:accessibility >= 0.95` (`error`) alongside `0.9` (`warn`) thresholds for Performance, Best Practices, and SEO. Human keyboard and screen-reader review fills the ~43% of issues automation cannot detect.
- **Compressed JS and CSS budgets with empty-asset safety:** `package.json` configures `@size-limit/file` Brotli caps of `200 kB` for JavaScript (`out/**/*.js`) and `50 kB` for CSS (`out/**/*.css`). In `web:build`, if an Astro site contains neither `.js` nor `.css` files (for instance after `hello-agentic:strip`), `size-limit` is skipped cleanly; otherwise `pnpm exec size-limit --ignore-missing` enforces present asset classes without crashing when only one extension exists.
- **Zero-SaaS Stage 4 Lighthouse & clean TypeDoc gating:** Instead of deploying a separate PR app preview or uploading reports to a public LHCI server, `web-test-e2e` downloads Stage 3's `web-out` artifact (`WEB_E2E_SKIP_BUILD=1`), runs `lhci autorun --collect.staticDistDir=./out` (`upload.target: "filesystem"`), prints a Markdown score summary, and uploads `.lighthouseci/` as a 14-day artifact. When the `docs` block is disabled, `typedoc.json` and the `typedoc` dev dependency are omitted cleanly while `[tasks."web:docs"]` prints a non-failing skip message so root `mise run docs` stays intact. All four runtime configuration switches (`WEB_BASE_PATH`, `WEB_E2E_SKIP_BUILD`, plus `WEB_API_URL` and `WEB_E2E_API_PORT` when applicable) live in `.env.example`.

## Trade-Offs and Alternatives

| Design Area | Chosen Approach | Alternatives | Rationale & Trade-Off |
| :--- | :--- | :--- | :--- |
| **Rendering target** | Static export (`output: "export"` / `"static"`) into `out/` | Dynamic SSR Node runtime, React Router 8, SvelteKit `adapter-static` | Eliminates runtime server CVE surface and integrates cleanly with GitHub Pages and Tauri; requires client-side fetches or build-time `WEB_API_URL` instead of SSR middleware. |
| **Component test runtime** | Vitest + `jsdom` + MSW 3 (`onUnhandledFrame: "error"`) | Vitest Browser Mode or `happy-dom` | Keeps Stage 2 tests sub-minute without launching browsers while reserving real layout/font/404 verification for Stage 4 Playwright; `jsdom` does not evaluate CSS layout rules. |
| **Browser test matrix** | Chromium on `pr`; Chromium + Firefox + WebKit on `main`/`nightly` | Chromium-only everywhere, or all 3 browsers on every PR | Cuts PR CI wall-clock time and system-library installs by ~3x while ensuring WebKit and Gecko regressions fail before release; Safari-specific bugs surface post-PR unless labeled `ci:full`. |
| **E2E static server & Lighthouse** | `serve` (`14.2.8`) + Stage 4 `lhci --collect.staticDistDir=./out` (`filesystem`) | Custom `node:http` script or PR preview URL Lighthouse | Reuses `serve-handler` `404.html` / directory semantics without maintaining custom MIME tables, and scores fork PRs identically without CDN propagation races; adds one small dev dependency and skips live CDN header testing. |
| **Bundle budget granularity** | Aggregate `out/**/*.js` (`200 kB`) and `out/**/*.css` (`50 kB`) Brotli caps | Per-route chunk globs (Starlight style) or gzip limits | Remains framework-agnostic and resilient across Next.js and Astro starter edits; applications growing many distinct routes should add per-route checks. |
| **TypeScript bridge pin** | `typescript: 6.0.3` in workspace catalog | Immediate upgrade to `typescript: 7.0.2` | Keeps `typedoc` and `@astrojs/check` functional today; defers native Go compiler speedups until peer dependencies update. |

> [!WARNING]
> **When to Adapt These Defaults**
> Applications requiring authenticated SSR cookies, per-request server middleware, or dynamic edge ISR should leave static export mode behind (`next.config.ts` / Astro adapters) and provision dedicated server-side threat controls. Conversely, multi-route starter apps that quickly outgrow aggregate budgets should add route-specific `size-limit` globs per entry chunk, and component-heavy design systems needing CSS computed-style checks during unit tests can switch `vitest.config.ts` to Vitest Browser Mode.

## Adopting Externally and Extending Internally

### Adopting Outside `markurtz/hello-agentic`

Any Next.js or Astro repository can adopt this architecture incrementally:

1. **Lock down static builds and strict TypeScript:** Configure `output: "export"` / `"static"` into `out/`, add a branded `404` page (`not-found.tsx` / `404.astro`), enable `erasableSyntaxOnly` (plus Next.js `typedRoutes`) in `tsconfig.json`, and disable framework telemetry in CI and `mise` environment settings.
2. **Enforce network-isolated unit tests and WCAG 2.2 E2E:** Add `server.listen({ onUnhandledFrame: "error" })` in Vitest `setupFiles`, configure Playwright against built `out/` (`serve` with `NO_UPDATE_CHECK=1`), and include `.withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"])` in `@axe-core/playwright`.
3. **Add byte budgets and zero-SaaS Lighthouse assertions:** Configure Brotli `size-limit` budgets (`--ignore-missing`) on your build step and run `lhci autorun --collect.staticDistDir=./out` with `upload.target: "filesystem"` in CI after E2E build artifacts pass.

### Extending Internally in `markurtz/hello-agentic`

When expanding the `web` block inside a generated repository:

- **Respect catalog and directory conventions:** Add third-party npm packages to root `pnpm-workspace.yaml` (`catalog:`) before referencing `"catalog:"` in `package.json`, place components under `src/components/`, reusable TypeScript modules under `src/lib/` (documented for TypeDoc when `docs` is on), and preserve `// >>> hello-agentic:demo` markers cleanly when customizing or stripping starter UI.
- **Keep tests, cadence tags, and configuration docs aligned:** Query UI elements by ARIA role and accessible name, tag lightweight smoke checks with `@smoke` (and slower or multi-browser regression coverage appropriately for `TEST_CADENCE`), adjust `size-limit` thresholds in `package.json` as needed, and document any new `WEB_*` build or runtime variable in `.env.example`.

## See Also

- [The `node` Block: Workspaces, `pnpm` Catalogs, and Oxc](./node.md)
- [The `wasm` Block: `wasm-bindgen`, `wasm-opt`, and npm](./wasm.md)
- [The `docs` Block: Zensical, Diátaxis, and Modules](./docs.md)
- [Testing Architecture, Coverage, Matrix, and Examples](../tooling/testing-strategy-and-examples.md)
- [Core Quality Stack: Format, Lint, Links, and Prose](../tooling/quality-formatting-and-linting-stack.md)
- [The Staged CI Pipeline and PR Gate](../workflows/ci-pipeline-and-pr-checks.md)
- [Post-Merge Verification, Failure Issues, and Previews](../workflows/post-merge-and-preview-workflows.md)
- [Community Health Files and Organization Defaults](../files/community-health-and-org-defaults.md)
