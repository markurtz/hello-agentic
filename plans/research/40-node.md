<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T40` — The `node` Block: Workspaces, `pnpm` Catalogs & Oxc

- **Task ID:** `T40` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/blocks/node.md`
- **Priority / Scope:** `P4` · `Blk` *(Block-Rendered Only — not active at root of `markurtz/template`)*
- **Current Stage:** `Reconcile` *(Stages A and B complete; awaiting maintainer sign-off before Stage C/D)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** Pending

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

Polyglot repositories that host multiple JavaScript/TypeScript surfaces (a WebAssembly npm package, a static web app, a generated API client, a desktop shell, and runnable examples) converge on **one workspace, one lockfile, one dependency catalog, and native Rust tooling** rather than per-package `node_modules` trees or Node-hosted linter/formatter plugins:

- **Unify every JS/TS package under one root `pnpm` workspace and catalog:** Keeping one `pnpm-workspace.yaml` and one `pnpm-lock.yaml` at the repository root avoids duplicate transitive trees, eliminates phantom dependencies via pnpm's non-flat `node_modules` layout, and centralizes version pins in `catalog:` so package manifests declare `"catalog:"` instead of repeating semver strings ([pnpm Catalogs](https://pnpm.io/catalogs)). Enabling `catalogPrune: true` automatically strips orphaned catalog entries on install ([pnpm Settings: `catalogPrune`](https://pnpm.io/settings/other#catalogprune)).
- **Enforce defense-in-depth supply-chain policies in `pnpm-workspace.yaml` (not `.npmrc`):** In pnpm 12, `.npmrc` is restricted to auth, registry, TLS, proxy, and `local-address` settings, while all workspace and supply-chain controls live in `pnpm-workspace.yaml` ([pnpm Settings](https://pnpm.io/settings), [pnpm `.npmrc` Docs](https://pnpm.io/npmrc)). Modern high-security workspaces combine:
  - `minimumReleaseAge` cooldowns (default `1440` min / 24 hours; strict resolution `minimumReleaseAgeStrict: true` when configured explicitly) to outlast the "golden hour" before malicious npm releases are detected and unpublished ([pnpm Supply-Chain Security](https://pnpm.io/supply-chain-security), [pnpm Dependency Resolution](https://pnpm.io/settings/dependency-resolution));
  - `strictDepBuilds: true` with an explicit `allowBuilds` map (replacing deprecated `onlyBuiltDependencies` / `ignoredBuiltDependencies`) so dependency lifecycle scripts cannot run silently ([pnpm Build Settings](https://pnpm.io/settings/build));
  - `blockExoticSubdeps: true` (default `true` in pnpm 11+/12) so transitive dependencies cannot resolve git URLs, arbitrary tarball URLs, or external `file:` paths ([pnpm Dependency Resolution](https://pnpm.io/settings/dependency-resolution));
  - `trustPolicy: no-downgrade` (off by default) to reject new package releases that drop trusted-publisher or provenance evidence compared to earlier releases ([pnpm Dependency Resolution](https://pnpm.io/settings/dependency-resolution));
  - `allow-git=none` and `allow-remote=none` in `.npmrc` plus `npm stage publish` + OIDC Trusted Publishing for `npm` CLI invocations ([GitHub Blog: Staged Publishing & npm 12 Security Defaults](https://github.blog/changelog/2026-05-22-staged-publishing-and-new-install-time-controls-for-npm/)).
- **Adopt native Rust JS/TS linting and formatting (`Oxc` — `oxlint` and `oxfmt`):** Moving from Node-hosted ESLint + Prettier to Rust-native `oxlint` (50×–100× faster than ESLint, [Oxlint Docs](https://oxc.rs/docs/guide/usage/linter)) and Prettier-compatible `oxfmt` (~30× faster than Prettier, [Oxfmt Docs](https://oxc.rs/docs/guide/usage/formatter)) keeps `format` and `lint` sub-second for local hooks, CI quality gates, and coding agents. Fast AST-only linting stays separated from slower type-checking (`tsc` / `astro check`) unless teams opt into Oxlint's `tsgolint` or Rust `tsrs` type-aware backend ([Oxlint Type-Aware Linting](https://oxc.rs/docs/guide/usage/linter/type-aware)).
- **Align Node LTS pins with the official `nodejs/Release` lifecycle and stop assuming Corepack:** Applications run on the newest Active LTS line, while published npm libraries test across every supported LTS line in CI; starting with Node 25, Corepack is no longer bundled with Node.js, making external version managers (`mise`) or explicit `devEngines` / `pmOnFail` handling cleaner than relying on Corepack ([`nodejs/Release` Schedule](https://github.com/nodejs/Release/blob/main/README.md)).
- **Treat `pnpm-lock.yaml` as a multi-document YAML stream in tooling:** When `packageManager`, `devEngines.packageManager`, or `configDependencies` is present, pnpm 12 writes a two-document `pnpm-lock.yaml` (a small boot/env document followed by the project dependency graph). Scanners and metadata parsers that read only the first YAML document silently see zero project dependencies ([Reading `pnpm-lock.yaml`](https://pnpm.io/lockfile)).

### Authoritative Specifications, Standards & Frameworks

- **[Node.js Release Schedule (`nodejs/Release`)](https://github.com/nodejs/Release/blob/main/schedule.json):** Defines the active and maintenance LTS windows. As of `2026-11-24`, **Node 26 "Lithium"** is Active LTS (`2026-05-05` initial, `2026-10-28` Active LTS, `2027-10-20` Maintenance, `2029-04-30` EOL); **Node 24 "Krypton"** is Maintenance LTS (`2025-05-06` initial, `2025-10-28` Active LTS, `2026-10-20` Maintenance, `2028-04-30` EOL); **Node 22 "Jod"** is Maintenance LTS until `2027-04-30`; **Node 20 "Iron"** reached EOL on `2026-04-30`. Starting with **Node 27** (`alpha` `2026-10-28`, GA `2027-04-22`, LTS `2027-10-20`, EOL `2030-04-30`), every annual release enters Alpha then stays in Active LTS for 30 months with no Maintenance phase.
- **[pnpm `pnpm-workspace.yaml` Settings & Catalogs Spec](https://pnpm.io/settings):** Centralizes workspace resolution, `catalog:` / `catalogs:` (`catalogMode`, `catalogPrune`), `allowBuilds`, `strictDepBuilds`, `minimumReleaseAge`, `minimumReleaseAgeStrict`, `minimumReleaseAgeExcludePrune`, `blockExoticSubdeps`, `trustPolicy`, `trustPolicyExcludePrune`, `trustPolicyIgnoreAfter`, and `pmOnFail` (replacing removed `managePackageManagerVersions`, `packageManagerStrict`, `packageManagerStrictVersion`, and `COREPACK_ENABLE_STRICT`).
- **[pnpm Two-Document Lockfile Spec](https://pnpm.io/lockfile):** Documents the optional boot/env YAML document preceding the project graph document when `configDependencies` or enforced `packageManager` / `devEngines.packageManager` pins are active, plus `revision` metadata (`v12.0.0+`) and `lockfile.integrityTarget: tar`.
- **[pnpm `.npmrc` Authentication Spec](https://pnpm.io/npmrc):** Restricts project `.npmrc` to auth, registry, TLS, proxy, and `local-address`, and blocks `${ENV_VAR}` expansion in project `.npmrc` registry/proxy/credential keys (`GHSA-3qhv-2rgh-x77r`) in favor of `pnpm_config__auth` or user-level `auth.ini`.
- **[npm 12 Security Defaults & Staged Publishing (`npm/cli`)](https://github.blog/changelog/2026-05-22-staged-publishing-and-new-install-time-controls-for-npm/):** `npm 11.15.0` (`2026-05-20`) introduced `npm stage publish` / `npm stage approve` (pairing OIDC Trusted Publishing with mandatory human 2FA approval) and `--allow-remote`; `npm 12.0.0` (`2026-07-08`) disabled dependency install scripts by default (`allowScripts`) and flipped `--allow-git` and `--allow-remote` defaults to `none`.
- **[Oxlint & Oxfmt Configuration Specs (`oxc.rs`)](https://oxc.rs/docs/guide/usage/linter/config):** Oxlint supports `.oxlintrc.json`/`.jsonc` and `oxlint.config.ts`/`.mts`, `es2026` env globals, native plugins (`typescript`, `unicorn`, `oxc`, `import`, `promise`, `vitest`, `react`, `jsx-a11y`, `nextjs`), `<script>` extraction in `.astro`/`.vue`/`.svelte`, and type-aware backends `tsgolint` (Go/TS 7.0) and `tsrs` (Rust/TS 7.1). [Oxfmt](https://oxc.rs/docs/guide/usage/formatter/config) supports `.oxfmtrc.json`/`.jsonc` and `oxfmt.config.ts`/`.mts`, defaults to `printWidth: 100`, `sortPackageJson: true`, and `insertFinalNewline: true`, reads `.editorconfig` as fallback, and formats JS/TS/JSON/JSONC/CSS/SCSS/HTML/Markdown/YAML/TOML natively (`.astro` requires `@astrojs/compiler-rs`).
- **[OSV-Scanner Supported Lockfiles](https://github.com/google/osv-scanner/blob/main/docs/supported_languages_and_lockfiles.md):** Lists `pnpm-lock.yaml` as a supported JS lockfile via `osv-scalibr` (two-document `pnpm-lock.yaml` extraction fixed in [`google/osv-scalibr#2351`](https://github.com/google/osv-scalibr/issues/2351)).

#### Current State of Repository Tooling (Verified `2026-11-24`)

| Tool / Standard | Repo Pin | Latest Verified (`2026-11-24`) | Notes & Deprecations |
| :--- | :--- | :--- | :--- |
| **Node.js (Active LTS)** | `26.13.1` (`NODE_LTS` `"26"`) | `v26.13.1` (`2026-11-10`, npm `11.20.0`) | Current. Active LTS until `2027-10-20`, EOL `2029-04-30`. Corepack removed since Node 25. |
| **Node.js (Maint. LTS)** | `24.22.3` (`NODE_LTS` `"24"`) | `v24.22.3` (`2026-11-10`, npm `11.19.1`) | Current. Maintenance LTS until `2028-04-30`. |
| **`pnpm`** | `12.21.0` (`2026-11-13`) | `12.23.0` (`2026-11-22`) | Rust CLI (`12.0.0` `2026-08-26`); `12.23.0` is 2 days old (inside 7d cooldown). `onlyBuiltDependencies`, `managePackageManagerVersions` removed; `cleanupUnusedCatalogs` deprecated (`catalogPrune`). |
| **`npm` (`npm:npm`)** | `12.2.3` (`2026-11-18`) | `12.2.3` (`2026-11-18`) | Current (`12.0.0` `2026-07-08`; `11.21.3` `2026-11-18`). `allowScripts` off, `allow-git=none`, `allow-remote=none` by default in v12. |
| **`oxlint`** | `1.93.0` (`2026-11-09`) | `1.95.0` (`2026-11-23`) | `1.95.0` is 1 day old (inside 7d cooldown). Added `tsrs` Rust type-aware backend (`2026-11-17`). |
| **`oxfmt`** | `0.78.0` (`2026-11-09`) | `0.80.0` (`2026-11-23`) | `0.80.0` is 1 day old (inside 7d cooldown). Natively formats JS/TS/JSON/CSS/HTML/MD/YAML/TOML. |
| **`typescript`** | `6.0.3` (`2026-04-16`) | `7.0.2` (`2026-07-08`), `7.1.0-beta` (`2026-10-20`) | TS 6.0.x is intentionally pinned as the final JS-API line for TypeDoc and `@astrojs/check`. |
| **`prettier` *(swap)*** | — | `3.10.1` (`2026-11-12`) | `4.0.0-alpha.13` (`2025-11-18`) on `next`. Defaults to `printWidth: 80` vs `oxfmt` `100`. |
| **`biome` *(alt)*** | — | `v2.6.9` (`2026-11-24`) | Active Rust linter + formatter with built-in type inference. |
| **`eslint` *(alt)*** | — | `v10.15.0` (`2026-11-13`) | Active (`v9` EOL in 2026). |
| **`yarn` Berry *(alt)*** | — | `4.19.0` (`2026-11-21`) | Active v4 Berry release stream. |
| **`bun` *(alt)*** | — | `v1.4.5` (`2026-11-19`) | Active JS runtime + package manager. |
| **`turbo` *(alt)*** | — | `v2.11.13` (`2026-11-18`) | Active JS/TS monorepo task runner. |

### Common Production Setups & Trade-Off Patterns

| Approach / Pattern | Strengths (Strongest Case For It) | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **`pnpm` 12 + Catalogs + `mise` + Oxc *(adopted)*** | Single root lockfile (`pnpm-lock.yaml`), strict isolated `node_modules`, centralized `catalog:` pins, rich `pnpm-workspace.yaml` supply-chain controls (`minimumReleaseAge`, `strictDepBuilds`, `allowBuilds`, `trustPolicy`, `blockExoticSubdeps`), sub-second `oxlint` + `oxfmt`, and unified `mise` runtime/task orchestration across all languages. | Requires `mise` + `pnpm` outside Node's built-in tools; `.astro` formatting in `oxfmt` needs `@astrojs/compiler-rs`; Oxlint type-aware linting (`tsrs`) is still new relative to `tsc`. | Polyglot repositories with multiple JS/TS surfaces (`wasm`, `web`, `contract`, `desktop`) governed under one task and security contract. |
| **`npm` Workspaces + `npm` 12 CLI** | Zero extra package manager to install (`npm` ships with Node); `npm 12.0.0` closes historical security gaps (`allowScripts` off, `allow-git=none`, `allow-remote=none`). | No workspace `catalog:` protocol, no `minimumReleaseAge` cooldown or `trustPolicy: no-downgrade`, and flat hoisted `node_modules` leaks undeclared transitive ("phantom") dependencies. | Small single-package Node repos prioritizing zero external tooling. |
| **`Yarn` v4.19.0 Berry (Plug'n'Play)** | Strict PnP resolution eliminates `node_modules` I/O and supports zero-installs, workspace constraints, and `yarn dlx`. | PnP virtual filesystem breaks or requires `nodeLinker: node-modules` workarounds for tools expecting physical `node_modules` (Next.js, Tauri sidecars, Playwright, TypeDoc). | Pure JS/TS monorepos designed around PnP from day one. |
| **`Bun` v1.4.5 (Runtime + Package Manager)** | One fast native binary combining runtime, bundler, test runner, package manager, and `catalog:` support with native TypeScript execution. | Non-Node runtime/API edge cases affect Playwright/Next.js/Node-targeted tests, and adds a separate runtime beside Node LTS for published npm compatibility testing. | Greenfield TypeScript apps/CLIs targeting Bun rather than Node LTS compatibility. |
| **`Corepack` / `packageManager` vs. `mise`** | Self-bootstrapping JS-only onboarding (`devEngines.packageManager` / `packageManager`) where pnpm 12 auto-downloads the exact version. | Corepack was removed from Node 25+; dual-pinning in both `package.json` and `.config/mise/conf.d/node.toml` risks drift and switches `pnpm-lock.yaml` to the two-document boot format. | JS-only repos without a polyglot runtime manager like `mise`. |
| **`Biome` v2.6.9 vs. Oxc (`oxlint` + `oxfmt`)** | Single binary and single `biome.json` for linting + formatting, plus built-in type inference without installing a separate TS compiler backend. | Slower than `oxfmt` (~2×) and `oxlint`, non-TS-compiler inference has narrower type-rule coverage, and output diverges more from Prettier defaults than `oxfmt`. | Teams wanting one config file and one binary across JS/TS/CSS/JSON. |
| **`ESLint` v10.15.0 + `Prettier` v3.10.1** | Full ecosystem plugin maturity (including `prettier-plugin-astro` and niche framework plugins) and battle-tested AST stability. | 30×–100× slower than Oxc on CI and editor saves, pulling dozens of transitive JS dependencies into `node_modules`. | Legacy repos bound to custom JS ESLint plugins not yet ported to Oxlint. |
| **`Turborepo` v2.11.13 vs. `pnpm` + `mise`** | Remote build artifact caching and workspace dependency-graph task scheduling for large JS/TS monorepos. | Orchestrates only JS/TS packages, splitting command UX from Python/Rust/OCI/Docs tasks unless wrapped behind `mise`. | Large JS-only monorepos needing shared remote build caches. |

### Open-Source Repository Benchmarks (Read Directly from Live Files on `2026-11-24`)

Seven actively maintained open-source repositories were inspected directly from their live repository configurations:

| Repository | Package Manager & Catalogs | Supply-Chain Settings (`pnpm-workspace.yaml`) | Linter / Formatter / TypeScript |
| :--- | :--- | :--- | :--- |
| **[`vitejs/vite`](https://github.com/vitejs/vite/blob/main/pnpm-workspace.yaml)** | `packageManager: pnpm@12.23.0` (`package.json`) | `allowBuilds` map; `minimumReleaseAgeStrict: true`; `minimumReleaseAgeExcludePrune: true`; `trustPolicy: no-downgrade`; `trustPolicyExcludePrune: true` | `oxlint ^1.94.0` (`oxlint.config.ts` with `options.typeAware: true` + `tsrs 7.1.0-beta.tsrs4` + `jsPlugins`) + `oxfmt ^0.79.0`; `typescript ~7.0.2` (overriding `@volar/*` to `~6.0.3`) |
| **[`vitest-dev/vitest`](https://github.com/vitest-dev/vitest/blob/main/pnpm-workspace.yaml)** | `pnpm@11.28.6`; `catalog:` + `catalogMode: prefer` + `catalogPrune: true` | `blockExoticSubdeps: true`; `minimumReleaseAge: 10080`; `minimumReleaseAgeExcludePrune: true`; `trustPolicy: no-downgrade`; `trustPolicyExcludePrune: true`; `allowBuilds` (`msw: true`, `esbuild: true`, etc.) | `oxlint ^1.90.0` + `oxfmt ^0.75.0`; `typescript ^5.9.3` |
| **[`vuejs/core`](https://github.com/vuejs/core/blob/main/pnpm-workspace.yaml)** | `pnpm@12.21.0`; default `catalog:` | `allowBuilds` map; `minimumReleaseAge: 1440`; `trustPolicy: no-downgrade` + `minimumReleaseAgeExclude` for Renovate security patches | `eslint ^10.15.0` + `prettier ^3.10.1`; `typescript ~6.0.3` |
| **[`nuxt/nuxt`](https://github.com/nuxt/nuxt/blob/main/pnpm-workspace.yaml)** | `pnpm@12.21.0`; 7 named `catalogs:` + `catalogPrune: true` | `allowBuilds` map; `minimumReleaseAge: 1440`; `minimumReleaseAgeExcludePrune: true`; `verifyDepsBeforeRun: install` | `eslint 10.15.0` + `prettier 3.10.1`; `typescript 6.0.3` |
| **[`withastro/astro`](https://github.com/withastro/astro/blob/main/pnpm-workspace.yaml)** | `pnpm@11.28.11`; `turbo ^2.11.11` | `allowBuilds` (all 10 entries `false`); `minimumReleaseAge: 4320` (3 days); `trustPolicy: no-downgrade` with documented `trustPolicyExclude` list | `@biomejs/biome 2.5.3` + `prettier 3.10.1` (`prettier-plugin-astro`) + `eslint 10.14.0`; `typescript ~6.0.3` |
| **[`rolldown/rolldown`](https://github.com/rolldown/rolldown/blob/main/pnpm-workspace.yaml)** | `pnpm@12.4.2`; default `catalog:` + `catalogs.rollup-tests` | `allowBuilds`; `trustPolicy: no-downgrade` + `trustPolicyExcludePrune: true`; `minimumReleaseAgeExcludePrune: true`; `extendNodePath: false`; `verifyDepsBeforeRun: install` | `vite-plus ^1.8.0` (bundling Oxc); `typescript ^6.0.0` |
| **[`pnpm/pnpm`](https://github.com/pnpm/pnpm/blob/main/pnpm-workspace.yaml)** | `pnpm@12.23.0` + `devEngines` (`pnpm 12.23.0`, `node 26.13.1`); modular `include:` files; `lockfile.format: v13` | `allowBuilds`; `minimumReleaseAge: 1440`; `minimumReleaseAgeExcludePrune: true`; `trustPolicy: no-downgrade`; `trustPolicyExcludePrune: true`; `trustPolicyIgnoreAfter: 10080`; `enablePrePostScripts: false` | `eslint` + `cspell` + `typescript` |

### Failure Modes, Incidents & Empirical Evidence

- **August–September 2025 npm supply-chain compromise wave (`s1ngularity` / Nx, `chalk`/`debug`, and `Shai-Hulud`):**
  - **`s1ngularity` / Nx (`2025-08-26`):** Attackers abused a GitHub Actions workflow injection to steal an npm publish token and ship malicious package versions running a `postinstall` payload (`telemetry.js`) that harvested secrets and AI CLI files into public GitHub repositories for ~4–5 hours ([Socket Nx Analysis](https://socket.dev/blog/nx-packages-compromised), cited directly in [pnpm Supply-Chain Docs](https://pnpm.io/supply-chain-security)).
  - **`chalk` & `debug` phishing (`2025-09-08`):** Maintainer phishing (`npmjs[.]help`) compromised ~18 high-download packages (`debug@4.4.2`, `chalk@5.6.1`, etc.) for ~2 hours before unpublishing.
  - **`Shai-Hulud` self-replicating worm (`2025-09-16` & Nov 2025 V2):** `preinstall`/`postinstall` malware harvested GitHub PATs and cloud keys across 180–500+ packages and auto-replicated via stolen npm tokens ([CISA Alert](https://www.cisa.gov/news-events/alerts/2025/09/23/widespread-supply-chain-compromise-impacting-npm-ecosystem)).
  - *Implication:* Validates combining `minimumReleaseAge` (cooldown), `strictDepBuilds: true` + `allowBuilds` (script blocking), `trustPolicy: no-downgrade` (provenance regression protection), and `npm stage publish` + OIDC Trusted Publishing.
- **`pnpm` security advisories (`2025–2026`):**
  - [`GHSA-3qhv-2rgh-x77r`](https://github.com/pnpm/pnpm/security/advisories/GHSA-3qhv-2rgh-x77r) *(cited directly in [`pnpm/pnpm.io/docs/npmrc.md`](https://github.com/pnpm/pnpm.io/blob/main/docs/npmrc.md))*: Repository `.npmrc` files expanding `${ENV_VAR}` in registry/proxy/credential keys could exfiltrate CI secrets to attacker-controlled registries; pnpm now blocks env-var expansion there.
  - `GHSA-379q-355j-w6rj` (`CVE-2025-69264`, fixed in `10.26.0`), `GHSA-m733-5w8f-5ggw` (`CVE-2026-24056`, fixed in `10.28.2`), and `GHSA-54hh-g5mx-jqcp` (`CVE-2026-50573`, fixed in `10.34.0`/`11.4.0`): Demonstrate why `blockExoticSubdeps`, `pnpm-workspace.yaml` hardening, and `--frozen-lockfile` in CI are essential. *(See Unverified Leads for advisory-API fetch details.)*
- **Two-document `pnpm-lock.yaml` silent-miss failure ([`google/osv-scalibr#2351`](https://github.com/google/osv-scalibr/issues/2351)):** Single-document YAML parsers read only pnpm 12's boot document (`---` ... `---`) and silently report zero project dependencies without failing ([Reading `pnpm-lock.yaml`](https://pnpm.io/lockfile)). `google/osv-scalibr#2351` (fixed in `#2385`) hit this exact bug; our repo's own `_metadata.py.jinja` has an analogous `split("\npackages:\n", 1)[-1]` bug (`G5`).
- **Oxc empirical performance benchmarks (official Oxc documentation):**
  - `oxlint` runs **50×–100× faster than ESLint** ([Oxlint Docs](https://oxc.rs/docs/guide/usage/linter)).
  - `oxfmt` runs **~30× faster than Prettier and ~2× faster than Biome** ([Oxfmt Docs](https://oxc.rs/docs/guide/usage/formatter), [`oxc-project/bench-formatter`](https://github.com/oxc-project/bench-formatter)).
  - `tsrs` (`2026-11-17` announcement) delivers **up to 5× the speed of `tsgolint v7.0.2007`** (~70% less memory), **up to 98× faster than `typescript-eslint`** (up to 82% less memory), and **up to 122× faster** for combined typecheck + lint vs `typescript-eslint` + `tsc` ([Oxc `tsrs` Blog](https://oxc.rs/blog/2026-11-17-faster-type-aware-linting-with-tsrs)).

### What Changed in the Last 12 Months (`Nov 2025 – Nov 2026`)

1. **Node.js lifecycle & Corepack removal:** Node 20 reached EOL (`2026-04-30`), Node 24 moved to Maintenance LTS (`2026-10-20`), Node 26 "Lithium" entered Active LTS (`2026-10-28`), Node 27 began the new annual LTS model (`2026-10-28` alpha), and Node 25+ dropped bundled Corepack.
2. **pnpm 12 Rust rewrite & workspace hardening (`Aug`–`Nov 2026`):** `pnpm 12.0.0` (`2026-08-26`) shipped the Rust CLI rewrite, two-document lockfile layout, `catalogPrune`, `allowBuilds`/`strictDepBuilds` default-on, `blockExoticSubdeps` default-on, `trustPolicy: no-downgrade` + `trustPolicyExcludePrune`/`trustPolicyIgnoreAfter`, `minimumReleaseAgeExcludePrune`, and `pmOnFail` replacing `managePackageManagerVersions` (`v12.23.0` adds `ERR_PNPM_CONFIG_UNRESOLVED_ENV_VAR`).
3. **`npm` 11.15 staged publishing & `npm` 12 secure-by-default (`May`–`Jul 2026`):** `npm 11.15.0` added `npm stage publish` and `--allow-remote`; `npm 12.0.0` (`2026-07-08`) disabled install scripts by default and flipped `--allow-git` and `--allow-remote` to `none`.
4. **Oxc `oxlint` `1.95.0`, `oxfmt` `0.80.0` & `tsrs` (`Nov 2026`):** `oxlint` and `oxfmt` matured to `v1.95.0` / `v0.80.0` (`2026-11-23`), adding `oxlint.config.ts`/`oxfmt.config.ts` support, `.astro` `<script>` linting, `es2026` globals, and the Rust `tsrs` type-aware backend (`2026-11-17`).
5. **TypeScript 6.0 final JS-API & TypeScript 7.0/7.1 Go native port:** `TypeScript 6.0.3` (`2026-04-16`) became the final JS-API line while `TypeScript 7.0.2` (`2026-07-08`) and `7.1.0-beta` (`2026-10-20`) rolled out the native Go compiler.
6. **Alternatives matured (`Nov 2026`):** `ESLint v10.15.0` (`v9` EOL), `Prettier 3.10.1`, `Biome v2.6.9`, `Yarn 4.19.0`, `Bun v1.4.5`, and `Turborepo v2.11.13`.

### PRD Task Row (`T40`) Verification Notes

Checking `plans/docs-deep-dives-prd.md` line 200 against the codebase and primary sources surfaced four nuances to keep accurate in Stage D:

- **`package.json` ownership:** `node` only renders root `package.json` when `block_folders.get('web') != '.'` (`template/{% if 'node' in enabled_blocks and block_folders.get('web') != '.' %}package.json{% endif %}.jinja`). When `primary = web`, the `web` block's root `package.json` serves as the workspace root.
- **Activating blocks:** `desktop` also turns on `node` transitively via `requires = ["web", "rust"]`, in addition to `wasm`, `web`, and `contract`.
- **`.npmrc` `allow-git=none` scope:** `allow-git=none` in `.npmrc` governs **`npm`**, not `pnpm` (pnpm 12 ignores non-auth `.npmrc` keys and enforces `blockExoticSubdeps: true` in `pnpm-workspace.yaml` by default). Moreover, `npm` 12 now defaults `allow-git=none` and `allow-remote=none`, so `.npmrc` mainly hardens contributors running Node 24/26's bundled `npm` 11.x.
- **`node_lts` matrix scope:** The `node_lts` CI matrix runs in `blocks/wasm/ci/functional.yml.jinja` (`wasm-test`) for the published npm package; `node-quality`, `web`, and `contract` jobs run on the single pinned `node` release in `node.toml`.

### Verified Primary Sources & General References

| Source / Spec | Type | Version / Date | Accessed | URL | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`nodejs/Release` Schedule & README** | Official Spec | `main` (`2026-11-24`) | `2026-11-24` | <https://github.com/nodejs/Release/blob/main/schedule.json> | Node 20/22/24/26/27 LTS dates, EOLs, and 30-month Node 27 cadence (`README.md`). |
| **Node.js `dist/index.json`** | Official Release Index | `v26.13.1` / `v24.22.3` (`2026-11-10`) | `2026-11-24` | <https://nodejs.org/dist/index.json> | Exact Node LTS patch versions and bundled `npm` versions (`11.20.0`, `11.19.1`, `12.2.2` on `v27`). |
| **pnpm Releases & npm Packument** | Release Feed / Registry | `v12.23.0` (`2026-11-22`) | `2026-11-24` | <https://github.com/pnpm/pnpm/releases.atom> | `pnpm` `v12.0.0` (`2026-08-26`), `v12.21.0` (`2026-11-13`), `v12.23.0` (`2026-11-22`), `v11.29.0` (`2026-11-22`). |
| **pnpm `pnpm-workspace.yaml` Settings** | Official Docs | `main` (`pnpm.io`) | `2026-11-24` | <https://pnpm.io/settings> | Workspace root scope, `.npmrc` split, `ERR_PNPM_CONFIG_UNRESOLVED_ENV_VAR` (`v12.23.0`). |
| **pnpm Catalogs Docs** | Official Docs | `main` (`pnpm.io`) | `2026-11-24` | <https://pnpm.io/catalogs> | `catalog:` / `catalogs:`, `catalogMode`, `catalogPrune` (`cleanupUnusedCatalogs` deprecated). |
| **pnpm Supply-Chain Security Docs** | Official Docs | `main` (`pnpm.io`) | `2026-11-24` | <https://pnpm.io/supply-chain-security> | `allowBuilds`, `strictDepBuilds`, `blockExoticSubdeps`, `minimumReleaseAge`, `trustPolicy`, Nx link. |
| **pnpm Dependency Resolution & Build Docs** | Official Docs | `main` (`pnpm.io`) | `2026-11-24` | <https://pnpm.io/settings/dependency-resolution> | Exact defaults/semantics for `minimumReleaseAgeStrict`, `trustPolicy*`, `blockExoticSubdeps`, and `build.md` `allowBuilds`. |
| **pnpm Lockfile & CLI Settings Docs** | Official Docs | `main` (`pnpm.io`) | `2026-11-24` | <https://pnpm.io/lockfile> | Two-document boot/project `pnpm-lock.yaml` layout, scanner warning, and `cli.md` `pmOnFail` migration. |
| **pnpm `.npmrc` Authentication Docs** | Official Docs | `main` (`pnpm.io`) | `2026-11-24` | <https://pnpm.io/npmrc> | Env-var blocking in project `.npmrc` and direct citation of `GHSA-3qhv-2rgh-x77r`. |
| **npm 12 & Staged Publishing Blog** | Vendor Announcement | `npm 12.0.0` (`2026-07-08`) | `2026-11-24` | <https://github.blog/changelog/2026-05-22-staged-publishing-and-new-install-time-controls-for-npm/> | `npm 12.0.0` `allowScripts` default-off, `allow-git=none`, `allow-remote=none`, `npm stage publish`. |
| **npm CLI Releases & Registry** | Release Feed / Registry | `v12.2.3` (`2026-11-18`) | `2026-11-24` | <https://github.com/npm/cli/releases.atom> | `npm 12.2.3` (`2026-11-18`), `11.15.0` (`2026-05-20`), `11.21.3` (`2026-11-18`) via `registry.npmjs.org/npm`. |
| **Oxc Linter & Formatter Docs** | Official Docs | `oxlint 1.95.0` / `oxfmt 0.80.0` | `2026-11-24` | <https://oxc.rs/docs/guide/usage/linter/config> | Config formats, `es2026`, `type-aware.md`, `editors.md`, `formatter/config.md`, `50x-100x` / `30x` benchmarks. |
| **Oxc `tsrs` Announcement** | Official Blog | `2026-11-17` | `2026-11-24` | <https://oxc.rs/blog/2026-11-17-faster-type-aware-linting-with-tsrs> | `tsrs` Rust backend benchmarks (`5x` vs `tsgolint`, `98x` vs `typescript-eslint`, `122x` combined). |
| **Oxc, TypeScript, Biome, ESLint, Prettier, Yarn, Bun, Turbo Feeds** | Release Feeds / Registry | `Nov 2026` | `2026-11-24` | <https://github.com/oxc-project/oxc/releases.atom> | `oxlint 1.95.0`, `oxfmt 0.80.0`, `TS 6.0.3`/`7.0.2`/`7.1-beta`, `Biome 2.6.9`, `ESLint 10.15.0`, `Prettier 3.10.1`, `Yarn 4.19.0`, `Bun 1.4.5`, `Turbo 2.11.13`. |
| **CISA Alert: npm Supply Chain (`Shai-Hulud`)** | Gov Advisory | `2025-09-23` | `2026-11-24` | <https://www.cisa.gov/news-events/alerts/2025/09/23/widespread-supply-chain-compromise-impacting-npm-ecosystem> | `Shai-Hulud` npm worm timeline, self-replication, and MFA/lockfile guidance. |
| **OSV-Scanner Lockfiles & `osv-scalibr#2351`** | Official Docs / Issue | `main` (`2026`) | `2026-11-24` | <https://github.com/google/osv-scalibr/issues/2351> | Two-document `pnpm-lock.yaml` parser bug fixed in `#2385`; `osv-scanner` `pnpm-lock.yaml` support. |
| **OSS Benchmarks (7 Live Repos)** | Repo Files | `main` (`2026-11-24`) | `2026-11-24` | <https://github.com/vitejs/vite/blob/main/pnpm-workspace.yaml> | Live configs read in `vitejs/vite`, `vitest-dev/vitest`, `vuejs/core`, `nuxt/nuxt`, `withastro/astro`, `rolldown/rolldown`, `pnpm/pnpm`. |

### Unverified Leads

- **`pnpm` advisory raw JSON feed (`api.github.com/repos/pnpm/pnpm/security-advisories`):** Returned HTTP 403 (unauthenticated API rate limit). `GHSA-3qhv-2rgh-x77r` was verified directly from `pnpm/pnpm.io/main/docs/npmrc.md`, whereas `GHSA-379q-355j-w6rj` (`CVE-2025-69264`), `GHSA-m733-5w8f-5ggw` (`CVE-2026-24056`), and `GHSA-54hh-g5mx-jqcp` (`CVE-2026-50573`) were corroborated only through search grounding summaries; `CVE-2026-55180` appeared only in a secondary summary and is excluded from the brief body.
- **`oxc-project/oxc/main/editors/vscode/package.json`:** Returned HTTP 404 because the VS Code extension lives in its own repository (`oxc-project/oxc-vscode`). Editor settings were verified directly from `oxc-project/website` `editors.md` docs and search grounding.
- **Live `pnpm install --lockfile-only` with `trustPolicy: no-downgrade` on a rendered `polyglot` workspace:** Not run during Stages A/B (read-only boundary); must be tested in Stage C if `G1` is approved.

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts

- **`blocks/node/`:** `block.toml`, `tools.toml.jinja`, `mise.toml.jinja`, `env.toml.jinja`, `env.example.jinja`, `ci/quality.yml.jinja`.
- **Dependent / Sibling Blocks:** `blocks/{wasm,web,contract,desktop}/block.toml`, `blocks/{web,contract}/tools.toml.jinja`, `blocks/{wasm,web,contract}/mise.toml.jinja`, `blocks/{wasm,web,contract,desktop}/ci/*.yml.jinja`.
- **Templates, Includes, Extensions & `copier.yml`:** `copier.yml` (lines 71–76, 182–275), `extensions/{blocks,versions}.py`, `includes/ci.jinja` (lines 100, 253–289, 423–426), `template/.config/mise/conf.d/{% if 'node' in enabled_blocks %}node.toml{% endif %}.jinja`, `template/.config/{% if 'node' in enabled_blocks %}oxlintrc.json{% endif %}.jinja`, `template/.config/{% if 'node' in enabled_blocks %}oxfmtrc.json{% endif %}.jinja`, `template/.config/mise/tasks/{% if 'node' in enabled_blocks %}node{% endif %}/{format,lint}.jinja`, `template/{% if 'node' in enabled_blocks %}.npmrc{% endif %}.jinja`, `template/{% if 'node' in enabled_blocks %}pnpm-workspace.yaml{% endif %}.jinja`, `template/{% if 'node' in enabled_blocks and block_folders.get('web') != '.' %}package.json{% endif %}.jinja`, `template/.../web/package.json.jinja`, `template/.../crates/wasm/package.json.jinja`, `template/.../packages/client/package.json.jinja`, `template/.../apps/desktop/package.json.jinja`, `template/examples/text-stats/{ts,web}/package.json.jinja`, `template/.config/agents.toml.jinja`, `template/.editorconfig.jinja`, `template/.gitattributes.jinja`, `template/REUSE.toml.jinja`, `template/.pre-commit-config.yaml.jinja`, `template/.devcontainer/devcontainer.json.jinja`, `template/.github/actions/setup/action.yml.jinja`, `template/.github/workflows/{weekly,release,security}.yml.jinja`, `template/.config/mise/tasks/core/{_lib.sh,security}.jinja`, and `template/.config/mise/tasks/repo/{gen,_metadata.py,_readme.py,apply}.jinja`.
- **Rendered Snapshots & Tests:** `tests/snapshots/polyglot/{pnpm-workspace.yaml,package.json,.npmrc,.config/oxlintrc.json,.config/oxfmtrc.json,.config/mise/conf.d/node.toml,.config/blocks.toml,.vscode/settings.json,.github/workflows/ci.yml}`, `tests/unit/test_blocks.py`, `tests/integration/test_render_structure.py` (`TestNodeWorkspace`), and `tests/renders/test_render_verbs.py` (`TestWasmVerbs`).

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Internal `node` activation & `primary = web` root sharing** | Keep the JS workspace plumbing internal so users choose feature blocks (`wasm`, `web`, `contract`, `desktop`) without wiring Node manually; share the root `package.json` when the web app owns `.`. | `blocks/node/block.toml:8-11` sets `internal = true`; `blocks/{wasm,web,contract}/block.toml` require `node` (and `desktop` requires `web`); `template/{% if 'node' in enabled_blocks and block_folders.get('web') != '.' %}package.json{% endif %}.jinja` yields to `web`'s root `package.json.jinja:24-25,54` when `primary = web`. | **Minor (`G9`)** | `blocks/node/block.toml:8` comment only names `(wasm, web)` and omits `contract` and `desktop`; trivial comment fix. |
| **Workspace & `catalog:` centralization** | Declare all packages in `pnpm-workspace.yaml`, pin exact or tightly bounded versions in `catalog:`, reference `"catalog:"` in every `package.json`, and enable `catalogPrune: true`. | `template/.../pnpm-workspace.yaml.jinja:10-81` lists all 4 workspaces + `examples/*/{ts,web}` and 26 exact `catalog:` pins; `tests/integration/test_render_structure.py:1176-1198` asserts every dep uses `catalog:` or `workspace:*` and exact `X.Y.Z`. Missing `catalogPrune: true` and `catalogMode`. | **Minor (`G1`)** | Adding `catalogPrune: true` and optionally `catalogMode: strict` enforces the test invariant at `pnpm add` time with zero runtime overhead. |
| **Supply-chain policy in `pnpm-workspace.yaml`** | Pair `minimumReleaseAge` (with `minimumReleaseAgeStrict` and `minimumReleaseAgeExcludePrune`), `strictDepBuilds: true` + `allowBuilds`, `blockExoticSubdeps: true`, and `trustPolicy: no-downgrade` (+ `trustPolicyExcludePrune`). | `template/.../pnpm-workspace.yaml.jinja:83-86` sets `minimumReleaseAge: 10080` (7 days) and `strictDepBuilds: true` (verified by `test_render_structure.py:1201-1207`), relying on pnpm 12's implicit `blockExoticSubdeps: true`, and omits `trustPolicy: no-downgrade`, `trustPolicyExcludePrune: true`, `minimumReleaseAgeExcludePrune: true`. | **Major (`G1`)** | Enabling `trustPolicy: no-downgrade` blocks provenance-stripping account takeovers; must be tested against a live `polyglot` `pnpm install --lockfile-only` to see if legacy transitive packages need `trustPolicyIgnoreAfter: 10080`. |
| **`.npmrc` & `npm` CLI hardening** | Keep `allow-git=none` and `allow-remote=none` in `.npmrc` for contributors/CI on Node's bundled `npm 11.x` (while `npm 12.2.3` defaults both to `none`), and protect `.npmrc` via `CODEOWNERS` and agent guards. | `template/.../.npmrc.jinja:9` sets `allow-git=none` only; `blocks/node/block.toml:15-22` omits `".npmrc"` from `paths` (so `CODEOWNERS` gives it only default ownership and `filters.yml` lacks explicit `node` trigger); `template/.config/agents.toml.jinja:80-120` (already updated to `".config/mise/**"`) still omits `".npmrc"` from `[protected].paths`. | **Minor–Major (`G2`)** | Adding `allow-remote=none`, adding `".npmrc"` to `blocks/node/block.toml` `paths`, and protecting `".npmrc"` in `agents.toml.jinja` closes the `CODEOWNERS`/agent gap cleanly. |
| **Formatting & linting (`oxlint` / `oxfmt` / `prettier` swap)** | Format JS/TS/JSON/CSS with `oxfmt`; lint JS/TS/JSX/TSX/Astro `<script>` with `oxlint` using current `es2026` env and Next.js `rootDir` when in a subfolder; align swap fallback formatting width. | `blocks/node/block.toml:26-30` (`[[swap]]`), `blocks/node/env.example.jinja` (`# NODE_FORMAT=oxfmt`), `weekly.yml.jinja`, and `node/format.jinja:32-37` (`pnpm dlx prettier`) already landed via `T07`/`T15`, but `node/format.jinja:21-22` still omits `'*.css'`, `node/format.jinja:34,36` calls `prettier` without `--print-width 100` (Prettier defaults to `80` vs `oxfmtrc.json:7` `100`), `node/lint.jinja:16` omits `'*.astro'`, and `oxlintrc.json.jinja:15` sets `"es2024": true` without `settings.next.rootDir` when `web` lives in `apps/web/`. Type-aware linting (`tsrs`) is not wired (`G8`). | **Minor (`G6`, `G7`, `G8`)** | Updating globs, `--print-width 100`, `es2026`, and `settings.next.rootDir` fixes real gaps while keeping fast AST-only `node:lint` separated from `web:types` / `contract:types`. |
| **Editor & Dev Container settings** | Configure `oxc.oxc-vscode` for JS, JSX, TS, TSX, JSON, and JSONC (`defaultFormatter`, `formatOnSave`, optional `source.fixAll.oxc`). | `blocks/node/block.toml:32-40` sets `oxc.fmt.configPath`, `oxc.configPath`, and `[javascript]`, `[typescript]`, `[json]` only—omitting `[javascriptreact]`, `[typescriptreact]`, and `[jsonc]` (`.vscode/settings.json`, `.oxlintrc.json` comments), and omits `source.fixAll.oxc`. | **Minor (`G3`)** | Adding the 3 missing language IDs prevents unformatted `.tsx`/`.jsx` saves in React/Next.js apps. |
| **Node LTS pinning & `wasm` LTS matrix** | Pin Active LTS for apps (`node.toml`), test published npm packages across `node_lts`, and ensure PR matrix selects the newest LTS regardless of answer order. | `extensions/versions.py:51-60` pins `NODE_LTS = ("26", "24")` and `NODE_RELEASES = {"26": "26.13.1", "24": "24.22.3"}`; `blocks/node/tools.toml.jinja:10` picks `sort_versions \| last` (`26.13.1`); `blocks/node/mise.toml.jinja:11` now sets `wait_for = ["core:setup"]`; `package.json.jinja:11` sets `engines.node` to `>=24`. However, `blocks/wasm/ci/functional.yml.jinja:6,20` reads `node_lts` unsorted, so a custom `["24", "26"]` answer tests Node 24 on PRs instead of Node 26. | **Minor (`G4`)** | Sorting `node_lts \| default(NODE_LTS) \| sort_versions \| reverse \| list` guarantees PRs always test the newest LTS line. |
| **Two-document `pnpm-lock.yaml` & security scans** | Parse all YAML documents in `pnpm-lock.yaml` when extracting dependencies (`Reading pnpm-lock.yaml`); use `osv-scanner` (`osv-scalibr#2351` fixed), CodeQL, and 3-tier cache trust (`main` writes, PRs read, release `none`). | `includes/ci.jinja:253-273` enforces 3-tier `pnpm_cache()`; `security.yml.jinja:38` enables CodeQL `javascript-typescript`; `core:security` runs `osv-scanner`. However, `template/.config/mise/tasks/repo/_metadata.py.jinja:533-545` parses only the first `packages:` block via `split("\npackages:\n", 1)[-1]`, which misses project dependencies if a downstream repo triggers pnpm 12's two-document lockfile. | **Major (`G5`)** | Updating `_metadata.py.jinja` (stdlib-only) to iterate over all YAML documents / all `packages:` sections prevents silent empty `NOTICE` dependency lists. |
| **Tool pin freshness & `packageManager` field** | Keep pins current outside the 7-day cooldown window; avoid dual-pinning `packageManager` alongside `mise` unless needed. | `pnpm 12.21.0` (`2026-11-13`), `oxlint 1.93.0` (`2026-11-09`), `oxfmt 0.78.0` (`2026-11-09`), `npm 12.2.3` (`2026-11-18`), `node 26.13.1`/`24.22.3` (`2026-11-10`). Newer `pnpm 12.23.0` (`2d`), `oxlint 1.95.0` (`1d`), and `oxfmt 0.80.0` (`1d`) are inside the 7-day `minimumReleaseAge`. Root `package.json` omits `packageManager` (`G10`). | **None (`G9`, `G10`)** | Respecting the 7-day window keeps renders aligned with Renovate's `minimumReleaseAge`; `mise` avoids Corepack and two-document lockfiles. |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

In the ideal end state for the internal `node` block, any JS/TS feature block automatically turns on one root `pnpm` workspace and exact-version catalog, hardened in `pnpm-workspace.yaml` and protected `.npmrc`, linted and formatted in sub-second loops by Oxc across every JS/TS/CSS/Astro/editor surface, pinned deterministically through `mise`, and parsed safely across multi-document lockfiles:

- **One root workspace and strict exact catalog:** Every JS/TS package in the repo shares one `pnpm-workspace.yaml` catalog with `catalogPrune: true` and strict catalog enforcement (`catalogMode: strict` in `Q4`), eliminating duplicate transitive trees and version drift ([pnpm Catalogs](https://pnpm.io/catalogs)).
- **Layered supply-chain guardrails in `pnpm-workspace.yaml`:** Combine a 7-day `minimumReleaseAge: 10080`, `strictDepBuilds: true` with an explicit `allowBuilds` map, explicit `blockExoticSubdeps: true`, `trustPolicy: no-downgrade` (`Q1`), and automatic prune flags (`minimumReleaseAgeExcludePrune`, `trustPolicyExcludePrune`) ([pnpm Supply-Chain Security](https://pnpm.io/supply-chain-security), [pnpm Dependency Resolution](https://pnpm.io/settings/dependency-resolution)).
- **Hardened, maintainer-protected `.npmrc`:** Pair `allow-git=none` with `allow-remote=none` to protect Node 24/26's bundled `npm 11.x` CLI alongside `npm 12` defaults ([GitHub Blog: Staged Publishing & npm 12 Defaults](https://github.blog/changelog/2026-05-22-staged-publishing-and-new-install-time-controls-for-npm/)), and bring `.npmrc` under `CODEOWNERS`, `filters.yml`, and `[protected].paths` while keeping auth tokens out of repo files ([pnpm `.npmrc` Docs](https://pnpm.io/npmrc)).
- **Complete, sub-second Oxc formatting, linting, and editor parity:** Keep fast AST-only `oxlint` and `oxfmt` decoupled from `tsc` (`G8`), cover CSS formatting, Astro `<script>` linting, `es2026` globals, subfolder Next.js `rootDir`, and `--print-width 100` Prettier swap parity, and map `oxc.oxc-vscode` across `javascriptreact`, `typescriptreact`, and `jsonc` ([Oxlint Config](https://oxc.rs/docs/guide/usage/linter/config), [Oxfmt Config](https://oxc.rs/docs/guide/usage/formatter/config)).
- **Single-source `mise` LTS pins without Corepack assumptions:** Pin Active LTS (`node = "26.13.1"`) and `pnpm` (`12.21.0`) in `.config/mise/conf.d/node.toml` aligned with the [`nodejs/Release` Schedule](https://github.com/nodejs/Release/blob/main/schedule.json) (Node 25+ unbundled Corepack), avoid dual `packageManager` pins, and sort `node_lts` descending in `wasm-test` so PRs always test the newest LTS line.
- **Multi-document `pnpm-lock.yaml` resilience:** Metadata and security parsers iterate over every YAML document and `packages:` section rather than splitting once on `\npackages:\n` ([Reading `pnpm-lock.yaml`](https://pnpm.io/lockfile), [`google/osv-scalibr#2351`](https://github.com/google/osv-scalibr/issues/2351)).

#### 2. Directory & File Structure: Current vs. Ideal

Because `node` is an internal block (`Blk` scope), it is absent in `minimal`, `general`, and `python` renders and turns on automatically in `polyglot` (or any render enabling `wasm`, `web`, `contract`, or `desktop`). When `primary = web`, `web`'s root `package.json` replaces the root workspace `package.json`.

**Current Repo Setup:**

```text
markurtz/template (generator sources)
├── blocks/node/
│   ├── block.toml                  # [change - G2, G3, G9, Q3] missing .npmrc path, JSX/TSX/JSONC, stale comment
│   ├── tools.toml.jinja            # [keep - G9] pins node 26.13.1, pnpm 12.21.0, npm 12.2.3
│   ├── mise.toml.jinja             # [keep] defines node:setup
│   ├── env.toml.jinja              # [keep] documents NODE_FORMAT=prettier comment
│   └── ci/quality.yml.jinja        # [keep] defines node-quality CI job
├── blocks/wasm/ci/functional.yml.jinja  # [change - G4] reads lines[0] unsorted for wasm-test
└── template/
    ├── .config/
    │   ├── agents.toml.jinja       # [change - G2, Q2] .npmrc missing from [protected].paths
    │   ├── oxfmtrc.json.jinja      # [keep] printWidth 100
    │   ├── oxlintrc.json.jinja     # [change - G7] es2024, no settings.next.rootDir
    │   └── mise/conf.d/node.toml.jinja  # [keep] conditional wrapper over blocks/node/tools
    ├── .config/mise/tasks/
    │   ├── node/format.jinja       # [change - G6, G7, Q2] T07/T15 prettier added; no *.css, no --print-width 100
    │   ├── node/lint.jinja         # [change - G7, Q2] no *.astro
    │   └── repo/_metadata.py.jinja # [change - G5, Q2] single split("\npackages:\n", 1)
    ├── .npmrc.jinja                # [change - G2] allow-git=none only
    ├── pnpm-workspace.yaml.jinja   # [change - G1, Q1, Q4] missing trustPolicy, prune flags, catalogMode
    └── package.json.jinja          # [keep - G10] omitted when primary=web; no packageManager pin

Rendered node-enabled repo (e.g. polyglot)
├── pnpm-workspace.yaml             # [change - G1, Q1, Q4]
├── pnpm-lock.yaml                  # [keep] generated on copy; single-doc unless packageManager added
├── package.json                    # [keep] or web's root package.json when primary=web
├── .npmrc                          # [change - G2]
├── .config/{oxlintrc,oxfmtrc}.json # [change - G7]
├── .config/mise/conf.d/node.toml   # [keep - G9] seed-once via _skip_if_exists
├── .config/mise/tasks/node/{format,lint}  # [change - G6, G7]
├── .vscode/settings.json           # [change - G3, Q3] missing JSX/TSX/JSONC formatters
└── tests/ (repo) + snapshots/polyglot/  # [change - G1, G5] add G1/G5 tests, refresh snapshots
```

**Ideal Target Setup:**

```text
markurtz/template (generator sources)
├── blocks/node/
│   ├── block.toml                  # [G2, G3, G9, Q3] .npmrc in paths; JSX/TSX/JSONC + fixAll; [[swap]] (T07)
│   ├── tools.toml.jinja            # [keep - G9] pins stay >7d cooldown (26.13.1, 12.21.0, 12.2.3)
│   ├── mise.toml.jinja             # [keep] node:setup (--frozen-lockfile), wait_for = ["core:setup"] (T07)
│   ├── env.toml.jinja              # [keep] NODE_FORMAT comment (swap tracked under T07/T15)
│   ├── env.example.jinja           # [keep] # NODE_FORMAT=oxfmt (landed via T07)
│   └── ci/quality.yml.jinja        # [keep] node-quality CI job
├── blocks/wasm/ci/functional.yml.jinja  # [G4] sort_versions | reverse | list for PR newest LTS
└── template/
    ├── .config/
    │   ├── agents.toml.jinja       # [G2, Q2] conditional ".npmrc" in [protected].paths
    │   ├── oxfmtrc.json.jinja      # [keep] printWidth 100
    │   ├── oxlintrc.json.jinja     # [G7] es2026 + settings.next.rootDir when web in subfolder
    │   └── mise/conf.d/node.toml.jinja  # [keep]
    ├── .config/mise/tasks/
    │   ├── node/format.jinja       # [G6, G7, Q2] includes *.css; prettier --print-width 100
    │   ├── node/lint.jinja         # [G7, Q2] includes *.astro
    │   └── repo/_metadata.py.jinja # [G5, Q2] multi-document packages: parser for pnpm-lock.yaml
    ├── .npmrc.jinja                # [G2] allow-git=none + allow-remote=none
    ├── pnpm-workspace.yaml.jinja   # [G1, Q1, Q4] trustPolicy, prune flags, blockExoticSubdeps, catalogMode
    └── package.json.jinja          # [keep - G10] mise sole pin; no dual packageManager

Rendered node-enabled repo (e.g. polyglot)
├── pnpm-workspace.yaml             # [G1, Q1, Q4] hardened policy + catalog pruning/strictness
├── pnpm-lock.yaml                  # [keep] single-doc default; multi-doc safe in _metadata.py
├── package.json                    # [keep] root workspace or merged web root (primary=web)
├── .npmrc                          # [G2] allow-git=none + allow-remote=none + CODEOWNERS/guard
├── .config/{oxlintrc,oxfmtrc}.json # [G7] es2026 + Next rootDir
├── .config/mise/conf.d/node.toml   # [keep - G9] seed-once via _skip_if_exists
├── .config/mise/tasks/node/{format,lint}  # [G6, G7] CSS + Astro + Prettier 100-col parity
├── .vscode/settings.json           # [G3, Q3] JS/JSX/TS/TSX/JSON/JSONC + optional fixAll.oxc
└── tests/ (repo) + snapshots/polyglot/  # [G1, G5] updated TestNodeWorkspace, unit test, snapshots
```

#### 3. Architecture & Execution Flows: Current vs. Ideal

**Flow A — Block Activation, Supply-Chain Policy & Lockfile Consumption (Current vs. Ideal):**

```mermaid
flowchart LR
    blocks["Feature blocks wasm web contract desktop"] --> node["Internal node block"]
    node --> ws["pnpm-workspace.yaml: 7d age and strictDepBuilds, no trustPolicy"]
    node --> npmrc["Unprotected .npmrc: allow-git only"]
    ws --> lock["pnpm-lock.yaml"]
    npmrc --> lock
    lock --> meta["_metadata.py: single split misses 2nd YAML doc"]
    lock --> osv["osv-scanner: multi-doc fixed"]
    meta --> notice["NOTICE components"]
```

```mermaid
flowchart LR
    blocks["Feature blocks wasm web contract desktop"] --> node["Internal node block"]
    node --> ws["pnpm-workspace.yaml: trustPolicy no-downgrade, prune, catalogMode via G1 Q1 Q4"]
    node --> npmrc["Protected .npmrc: allow-git and allow-remote via G2 Q2"]
    npmrc --> guards["CODEOWNERS, filters.yml, agent guard"]
    ws --> lock["pnpm-lock.yaml"]
    npmrc --> lock
    lock --> meta["_metadata.py: multi-doc packages parser via G5 Q2"]
    lock --> osv["osv-scanner: multi-doc fixed"]
    meta --> notice["NOTICE components"]
```

**Flow B — Local & CI Quality, Editor Formatting & `node_lts` Matrix (Current vs. Ideal):**

```mermaid
flowchart LR
    pins["node.toml: Node 26.13.1 and pnpm 12.21.0"] --> setup["node:setup"]
    cfg["oxlintrc es2024 no Next rootDir and oxfmtrc"] --> fmt["node:format: no CSS, Prettier 80-col"]
    cfg --> lint["node:lint: no Astro"]
    setup --> fmt
    setup --> lint
    fmt --> ci["node-quality CI"]
    lint --> ci
    editor["VS Code settings: JS TS JSON only"] --> fmt
    lts["node_lts unsorted"] --> wasm["wasm-test PR uses lines 0"]
```

```mermaid
flowchart LR
    pins["node.toml: Node 26.13.1 and pnpm 12.21.0 via G9 G10"] --> setup["node:setup"]
    cfg["oxlintrc es2026 Next rootDir and oxfmtrc via G7 G8"] --> fmt["node:format: with CSS and Prettier 100-col via G6 G7 Q2"]
    cfg --> lint["node:lint: with Astro via G7 Q2"]
    setup --> fmt
    setup --> lint
    fmt --> ci["node-quality CI"]
    lint --> ci
    editor["VS Code settings: JS JSX TS TSX JSON JSONC via G3 Q3"] --> fmt
    lts["node_lts sorted descending via G4"] --> wasm["wasm-test PR tests newest LTS"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Ideal Action | Gap / Q |
| :--- | :--- | :--- | :--- | :--- |
| **`blocks/node/block.toml`** | `Block-fragment` (`blocks/node/`) | Feeds `.config/blocks.toml`, `CODEOWNERS`, `filters.yml`, `labeler.yml`, `.vscode/settings.json`, `.devcontainer/devcontainer.json` | Add `".npmrc"` to `paths`, add `[javascriptreact]`/`[typescriptreact]`/`[jsonc]` (+ optional `source.fixAll.oxc`), update line-8 comment | `G2`, `G3`, `G9`, `Q3` |
| **`blocks/node/{tools,mise,env}.toml.jinja` & `ci/quality.yml.jinja`** | `Block-fragment` (`blocks/node/`) | Flow A & B: seeds `node.toml`, adds `node:setup` to `mise.toml`, defines `node-quality` CI job | Keep pins outside 7d cooldown (`pnpm 12.21.0`, `oxlint 1.93.0`, `oxfmt 0.78.0`, `npm 12.2.3`) | `G9`, `G10` |
| **`blocks/wasm/ci/functional.yml.jinja`** | `Block-fragment` (`blocks/wasm/`) | Flow B: `wasm-test` `node_lts` matrix in `.github/workflows/ci.yml` | Sort `node_lts` descending via `sort_versions \| reverse \| list` so PRs test newest LTS | `G4` |
| **`pnpm-workspace.yaml`** | `Template-managed` (`template/{% if 'node' in enabled_blocks %}pnpm-workspace.yaml{% endif %}.jinja`) | Flow A: workspace packages, `catalog:`, Renovate `npm` manager, enforced by `TestNodeWorkspace` | Add `trustPolicy: no-downgrade`, `trustPolicyExcludePrune: true`, `minimumReleaseAgeExcludePrune: true`, `catalogPrune: true`, `blockExoticSubdeps: true`, plus `Q1`/`Q4` options | `G1`, `Q1`, `Q4` |
| **`.npmrc`** | `Template-managed` (`template/{% if 'node' in enabled_blocks %}.npmrc{% endif %}.jinja`) | Flow A: `npm` CLI installs & `release.yml` `npm stage publish` | Add `allow-remote=none` alongside `allow-git=none` and cover via `CODEOWNERS` + agent guard | `G2`, `Q2` |
| **`package.json`** *(root)* | `Template-managed` (`template/.../package.json.jinja`, or merged into `web` root `package.json` when `primary = web`) | Flow A & B: root `devDependencies` (`oxlint`, `oxfmt`), `engines.node` | Keep omitting `packageManager` and `devEngines.packageManager` so `mise` stays the sole pin | `G10` |
| **`.config/mise/conf.d/node.toml`** | `Seed-once` (`_skip_if_exists`, seeded from `blocks/node/tools.toml.jinja`, bumped by Renovate) | Flow A & B: provides `node`, `pnpm`, and `npm:npm` binaries locally and in CI | Keep current pins; no migration impact on existing renders | `G9`, `G10` |
| **`.config/oxlintrc.json` & `.config/oxfmtrc.json`** | `Template-managed` (`template/.config/{oxlintrc,oxfmtrc}.json.jinja`) | Flow B: consumed by `node:lint`, `node:format`, and `oxc.oxc-vscode` | Bump `"es2024": true` -> `"es2026": true` and add conditional `settings.next.rootDir`; keep AST-only linting | `G7`, `G8` |
| **`.config/mise/tasks/node/{format,lint}`** | `Template-managed` **`[PROTECTED]`** (`template/.config/mise/tasks/.../node/{format,lint}.jinja`) | Flow B: `mise run format`/`lint`, `prek` hooks, `format-edited.py` agent hook, `node-quality` CI | Add `'*.css'` & Prettier `--print-width 100` to `format.jinja`; add `'*.astro'` to `lint.jinja` | `G6`, `G7`, `Q2` |
| **`.config/mise/tasks/repo/_metadata.py`** | `Template-managed` **`[PROTECTED]`** (`template/.config/mise/tasks/repo/_metadata.py.jinja` -> `mise run self`) | Flow A: `mise run repo:gen` reads `pnpm-lock.yaml` to populate `NOTICE` | Parse all `packages:` sections across multi-document `pnpm-lock.yaml` files | `G5`, `Q2` |
| **`.config/agents.toml`** | `Template-managed` **`[PROTECTED]`** (`template/.config/agents.toml.jinja` -> `mise run self`) | Flow A: drives `CODEOWNERS`, `guard.py` hook, and `needs-human` PR protection | Add `".npmrc"` to `[protected].paths` conditionally when `'node' in enabled_blocks` | `G2`, `Q2` |
| **`pnpm-lock.yaml`** | `Project-owned` (seeded by `copier.yml` `pnpm install --lockfile-only`, updated by `pnpm`/Renovate) | Flow A: `--frozen-lockfile`, `osv-scanner`, `repo:gen` `NOTICE`, `pnpm_cache()` | Keep single-document default while making `_metadata.py` multi-doc safe | `G5`, `G10` |
| **`.github/{CODEOWNERS,filters.yml,labeler.yml}` & `NOTICE`** | `Derived` (`mise run repo:gen` from `blocks.toml`, `agents.toml`, lockfiles) | Flow A: PR review routing, path filters, labels, third-party attribution | Automatically regenerated once `block.toml` (`G2`), `agents.toml` (`G2`), and `_metadata.py` (`G5`) land | `G2`, `G5` |
| **`.vscode/settings.json` & `.devcontainer/devcontainer.json`** | `Template-managed` (composed via `editor_config(enabled_blocks)`) | Flow B: editor format-on-save and devcontainer provisioning | Automatically updated from `blocks/node/block.toml` `[editor.settings]` | `G3`, `Q3` |
| **`.github/workflows/{ci,security,release}.yml`** | `Template-managed` (composed from `blocks/*/ci/` & `includes/ci.jinja`) | Flow A & B: `node-quality`, `wasm-test`, CodeQL `javascript-typescript`, `pnpm_cache()`, `npm stage publish` | Receive `G4` descending `node_lts` matrix; keep 3-tier cache & staged publishing | `G4` |
| **`tests/**` & `tests/snapshots/polyglot/**`** | `Generator-only` (`tests/{unit,integration,renders}/`, `tests/snapshots/`) | Enforces `TestNodeWorkspace`, `TestWasmVerbs`, `_metadata.py`, and snapshot parity | Add assertions for `G1` workspace settings and `G5` multi-doc parser; refresh via `mise run snapshots` | `G1`–`G7` |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Quick wins / low-risk alignments:** Update the stale comment in `blocks/node/block.toml:8` (`G9`), add `[javascriptreact]`, `[typescriptreact]`, and `[jsonc]` (+ optional `source.fixAll.oxc`) in `blocks/node/block.toml` (`G3`, `Q3`), sort `node_lts` descending in `blocks/wasm/ci/functional.yml.jinja` (`G4`), and pass `--print-width 100` to Prettier in `node/format.jinja` (`G6`).
- **Structural / template changes:** Harden `pnpm-workspace.yaml.jinja` (`G1`, `Q1`, `Q4`) and verify via a live `pnpm install --lockfile-only` render check; harden and protect `.npmrc` across `.npmrc.jinja`, `blocks/node/block.toml`, and `agents.toml.jinja` (`G2`, `Q2`); fix multi-document `pnpm-lock.yaml` parsing in `_metadata.py.jinja` (`G5`, `Q2`); update `node:format`/`node:lint` globs and `oxlintrc.json.jinja` (`G7`); add `G1`/`G5` test coverage; then run `mise run self`, `mise run gen`, `mise run format`, `mise run snapshots`, `mise run check`, and `mise run test-int`.
- **Backwards compatibility & migration impact:** No `_migrations` script in `copier.yml` is required because none of the modified `node` templates live in `_skip_if_exists` (only `.config/mise/conf.d/node.toml` is `Seed-once`, and `G9` leaves its pins unchanged). Downstream repositories receive `G1`–`G7` cleanly via `copier update`; add a brief `CHANGELOG.md` note explaining that `trustPolicy: no-downgrade` and `catalogMode: strict` (`G1`, `Q1`, `Q4`) may require `trustPolicyIgnoreAfter` or catalog entries if downstream repos added uncataloged or pre-provenance dependencies.
- **Cross-topic dependencies & boundaries:**
  - `T02` / `T03`: own `extensions/blocks.py` (`internal = true`) and `_skip_if_exists` four-tier ownership semantics.
  - `T07`: owns `mise.toml`, `mise.lock`, and `weekly.yml` swap matrix completeness (tracking whether `NODE_FORMAT=prettier` gets a `weekly.yml` row and `blocks/node/env.example.jinja`), while `T40` `G6` aligns Prettier's `--print-width 100`.
  - `T13` / `T14`: own `release.yml` (`npm stage publish`) and `renovate.json5` release-age schedules.
  - `T17` / `T18`: share `template/.config/agents.toml.jinja` `[protected].paths` (`G2`).
  - `T22` / `T23`: share supply-chain policies and `_metadata.py` `NOTICE` attribution (`G5`).
  - `T39` (`wasm`), `T41` (`web`), `T43` (`contract`), `T45` (`desktop`): own workspace-member manifests and test verbs (`G4` updates 1 line in `blocks/wasm/ci/functional.yml.jinja` shared with `T39`; `G7` aligns Next.js `rootDir` and Astro linting with `T41`).
- **What we intentionally keep as-is:** Fast AST-only `node:lint` separated from `web:types`/`contract:types` until `tsrs` leaves beta and TS 6 tooling migrates (`G8`); current `pnpm`/`oxlint`/`oxfmt` pins outside the 7-day `minimumReleaseAge` window (`G9`); `mise` as sole Node/pnpm version pin without `packageManager`/`devEngines` dual-pinning (`G10`); Bash 3.2 portability in `node/{format,lint}.jinja`; and excluding `.astro` from `oxfmt` (`G7`) to avoid pulling `@astrojs/compiler-rs`.

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write the final `docs/concepts/` essay until the reconciliation decisions below are approved.

### Disposition per Gap

| Gap | Proposed Path Forward | Disposition | Rationale & Cost |
| :--- | :--- | :--- | :--- |
| **`G1`**: Missing `trustPolicy` and catalog pruning in `pnpm-workspace.yaml` (Flow A) | Add `trustPolicy: no-downgrade`, `trustPolicyExcludePrune: true`, `minimumReleaseAgeExcludePrune: true`, `catalogPrune: true`, and explicit `blockExoticSubdeps: true` (plus `Q1`/`Q4` choices) to `template/{% if 'node' in enabled_blocks %}pnpm-workspace.yaml{% endif %}.jinja`, and assert them in `TestNodeWorkspace.test_supply_chain_settings`. | `Adopt (Change System)` | **Stage A source:** [pnpm Supply-Chain Docs](https://pnpm.io/supply-chain-security), [pnpm Catalogs](https://pnpm.io/catalogs), `vitejs/vite`, `vitest-dev/vitest`, `pnpm/pnpm`. **Cost to change:** 1 template + 1 integration test + `polyglot` snapshot (`pnpm-workspace.yaml`); clean `copier update`; Stage C must run a live `pnpm install --lockfile-only` check on a rendered `polyglot` repo. **Cost to leave:** No protection against provenance-downgrade account takeovers (`trustPolicy`) and stale catalog entries accumulate. |
| **`G2`**: `.npmrc` missing `allow-remote=none`, `block.toml` path, and `[protected]` coverage (Flow A) | Add `allow-remote=none` to `template/.../.npmrc.jinja`, add `".npmrc"` to `blocks/node/block.toml` `paths`, and add `".npmrc"` conditionally (when `'node' in enabled_blocks`) to `template/.config/agents.toml.jinja` `[protected].paths` **`[PROTECTED PATH]`** (`Q2`). | `Adopt (Change System)` | **Stage A source:** [GitHub Blog: npm 12 Defaults](https://github.blog/changelog/2026-05-22-staged-publishing-and-new-install-time-controls-for-npm/) (`--allow-remote` added in `11.15.0`). **Cost to change:** 3 source files + `polyglot` snapshots (`.npmrc`, `CODEOWNERS`, `filters.yml`, `labeler.yml`, `agents.toml`); clean `copier update`. **Cost to leave:** `.npmrc` lacks `CODEOWNERS`/agent-guard protection and Node 24/26's bundled `npm 11.x` lacks `allow-remote=none`. |
| **`G3`**: Incomplete Oxc editor language settings (Flow B) | Add `[javascriptreact]`, `[typescriptreact]`, and `[jsonc]` entries (plus `editor.codeActionsOnSave` `source.fixAll.oxc: "explicit"` per `Q3`) to `blocks/node/block.toml` `[editor.settings]`. | `Adopt (Change System)` | **Stage A source:** [Oxfmt Setup Editors](https://oxc.rs/docs/guide/usage/formatter/editors), [Oxlint Setup Editors](https://oxc.rs/docs/guide/usage/linter/editors). **Cost to change:** 1 block file (`blocks/node/block.toml`) + `polyglot` `.vscode/settings.json` & `.devcontainer/devcontainer.json` snapshots; zero migration. **Cost to leave:** `.tsx`/`.jsx`/`.jsonc` files skip format-on-save in VS Code/Cursor. |
| **`G4`**: Unsorted `node_lts` in `wasm-test` CI matrix (Flow B) | Sort `lines` descending in `blocks/wasm/ci/functional.yml.jinja` (`node_lts \| default(NODE_LTS) \| sort_versions \| reverse \| list`) so PRs always test the newest LTS line. | `Adopt (Change System)` | **Stage A source:** `extensions/versions.py:51-55` (`newest first`), `blocks/node/tools.toml.jinja:10`. **Cost to change:** 1 line in `blocks/wasm/ci/functional.yml.jinja` + `polyglot` `ci.yml` snapshot (if ordering changes); zero migration. **Cost to leave:** Custom `node_lts = ["24", "26"]` answers silently test Maintenance LTS on PRs instead of Active LTS. |
| **`G5`**: `_metadata.py` fails on two-document `pnpm-lock.yaml` (Flow A) | Update `template/.config/mise/tasks/repo/_metadata.py.jinja:533-545` **`[PROTECTED PATH: .config/mise/**]`** (`Q2`, stdlib-only) to split documents on `\n---` and collect `packages:` across every document, plus a unit test. | `Adopt (Change System)` | **Stage A source:** [Reading `pnpm-lock.yaml`](https://pnpm.io/lockfile) & [`google/osv-scalibr#2351`](https://github.com/google/osv-scalibr/issues/2351). **Cost to change:** 1 protected task template + `mise run self` + all 4 snapshot flavours + 1 unit test; zero migration. **Cost to leave:** Any downstream repo enabling `packageManager` or `configDependencies` gets an empty `JavaScript (pnpm-lock.yaml)` section in `NOTICE`. |
| **`G6`**: `NODE_FORMAT=prettier` line-width mismatch (Flow B) | Pass `--print-width 100` to `prettier` in `template/.config/mise/tasks/{% if 'node' in enabled_blocks %}node{% endif %}/format.jinja:34,36` **`[PROTECTED PATH: .config/mise/**]`** (`Q2`); keep `prettier` out of default `devDependencies` (`[[swap]]` and `weekly.yml` already landed via `T07`/`T15`). | `Adopt (Change System)` / `Keep` | **Stage A source:** [Oxfmt Config](https://oxc.rs/docs/guide/usage/formatter/config) (`printWidth: 100` vs Prettier `80`). **Cost to change:** 2 lines in `node/format.jinja` + `polyglot` snapshot; zero migration. **Cost to leave:** Swapping to Prettier reformats lines between 80–100 chars against `.config/oxfmtrc.json`. |
| **`G7`**: `node:format` CSS, `node:lint` Astro, `es2026`, Next.js `rootDir` (Flow B) | Add `'*.css'` to `node/format.jinja:21`, add `'*.astro'` to `node/lint.jinja:16` **`[PROTECTED PATH: .config/mise/**]`** (`Q2`), update `oxlintrc.json.jinja` `"es2024": true` -> `"es2026": true`, and set `settings.next.rootDir` when `web_framework == 'next'` and `block_folders['web'] != '.'`. Keep `.astro` out of `oxfmt` to avoid adding `@astrojs/compiler-rs`. | `Adopt (Change System)` | **Stage A source:** [Oxlint Docs](https://oxc.rs/docs/guide/usage/linter) (`.astro` `<script>` linting), [Oxlint Config](https://oxc.rs/docs/guide/usage/linter/config) (`settings.next.rootDir`, `es2026`), [Oxfmt Docs](https://oxc.rs/docs/guide/usage/formatter). **Cost to change:** 3 template files + `polyglot` snapshots; zero migration. **Cost to leave:** `apps/web` CSS files go unformatted by `node:format`, Astro `<script>` blocks skip `node:lint`, and Next.js rules may miss `apps/web/` root. |
| **`G8`**: Type-aware linting (`tsrs` / `tsgolint`) not enabled in `node:lint` (Flow B) | Keep `node:lint` fast and AST-only (type-checking remains in `web:types` and `contract:types`), and document `tsrs` opt-in in `docs/concepts/blocks/node.md`. | `Keep (Document Rationale)` | **Stage A source:** [Oxlint Type-Aware Docs](https://oxc.rs/docs/guide/usage/linter/type-aware), `vitejs/vite` (`tsrs 7.1.0-beta.tsrs4`). **Cost if kept:** Zero; avoids beta-package churn and `contract:gen`/`next typegen` build coupling in `lint`. |
| **`G9`**: Current tool pins inside 7-day cooldown & stale `block.toml` comment (Flow A & B) | Keep `pnpm 12.21.0`, `oxlint 1.93.0`, `oxfmt 0.78.0` until `>= 7` days old; update comment in `blocks/node/block.toml:8` to name `(wasm, web, contract, desktop)`. | `Keep` / `Adopt (Comment)` | **Stage A source:** npm registry publish dates (`12.23.0` `2026-11-22`, `1.95.0`/`0.80.0` `2026-11-23`) vs `minimumReleaseAge: 10080`. **Cost to change:** 1 comment line; zero snapshot churn. |
| **`G10`**: Omitting `packageManager` / `devEngines` in `package.json` (Flow A & B) | Keep `mise` (`node.toml` + `mise.lock`) as sole version pin; document `pmOnFail: ignore` if downstream repos add `packageManager`. | `Keep (Document Rationale)` | **Stage A source:** `nodejs/Release` (Corepack removed in Node 25+), [Reading `pnpm-lock.yaml`](https://pnpm.io/lockfile), [pnpm `pmOnFail`](https://pnpm.io/settings/cli#pmonfail). **Cost if kept:** Zero; prevents dual-pin drift and keeps single-document `pnpm-lock.yaml`. |

### Planned Stage C System Changes *(Protected Paths Marked Explicitly)*

All paths marked **`[PROTECTED]`** below are listed in `AGENTS.md` as maintainer-only paths and require explicit approval in this Stage B sign-off (`Q2`):

- [ ] **`G1` (`Q1`, `Q4`) — Flow A (`pnpm-workspace.yaml`):** Edit `template/{% if 'node' in enabled_blocks %}pnpm-workspace.yaml{% endif %}.jinja` to add `trustPolicy: no-downgrade`, `trustPolicyExcludePrune: true`, `minimumReleaseAgeExcludePrune: true`, `catalogPrune: true`, `blockExoticSubdeps: true`, plus `trustPolicyIgnoreAfter` (`Q1`) and `catalogMode` (`Q4`).
- [ ] **`G2` (`Q2`) — Flow A (`.npmrc` hardening & ownership):** Edit `template/{% if 'node' in enabled_blocks %}.npmrc{% endif %}.jinja` (`allow-remote=none`), `blocks/node/block.toml` (add `".npmrc"` to `paths`), and `template/.config/agents.toml.jinja` *(propagates to `.config/agents.toml` **`[PROTECTED]`**)* to protect `".npmrc"` conditionally.
- [ ] **`G3` (`Q3`), `G9` — Flow B (`blocks/node/block.toml`):** Edit `blocks/node/block.toml` `[editor.settings]` to add `[javascriptreact]`, `[typescriptreact]`, `[jsonc]` (plus `source.fixAll.oxc: "explicit"` per `Q3`), and update the line-8 comment (`G9`).
- [ ] **`G4` — Flow B (`wasm-test` matrix):** Edit `blocks/wasm/ci/functional.yml.jinja` to sort `node_lts` descending via `sort_versions | reverse | list`.
- [ ] **`G5` (`Q2`) — Flow A (`_metadata.py` -> `NOTICE`):** Edit `template/.config/mise/tasks/repo/_metadata.py.jinja` *(propagates to `.config/mise/tasks/repo/_metadata.py` **`[PROTECTED]`**)* to parse all `packages:` sections across multi-document `pnpm-lock.yaml`.
- [ ] **`G6`, `G7` (`Q2`) — Flow B (`node:format`, `node:lint`, `oxlintrc.json`):** Edit `template/.config/mise/tasks/{% if 'node' in enabled_blocks %}node{% endif %}/format.jinja` & `lint.jinja` *(propagate to `.config/mise/tasks/node/{format,lint}` **`[PROTECTED]`**)* and `template/.config/{% if 'node' in enabled_blocks %}oxlintrc.json{% endif %}.jinja` to pass `--print-width 100` to Prettier (`G6`), add `'*.css'` to `node:format`, add `'*.astro'` to `node:lint`, set `"es2026": true`, and set `settings.next.rootDir` when `web` is Next.js in a subfolder (`G7`).
- [ ] **`G1`, `G5` — Tests & snapshots:** Update `tests/integration/test_render_structure.py` (`TestNodeWorkspace`), add a unit test for `_metadata.py` multi-document `pnpm-lock.yaml`, propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`, and verify `mise run check`, `mise run self --check`, `mise run test-int`, and a live `pnpm install --lockfile-only` render check for `G1`.

### Open Questions for Maintainer Review

- **`Q1` (`G1` — Flow A, `template/.../pnpm-workspace.yaml.jinja`):** Should `trustPolicy: no-downgrade` omit `trustPolicyIgnoreAfter` initially (strictest), or set `trustPolicyIgnoreAfter: 10080` (1 week, as `pnpm/pnpm` does) to tolerate older pre-provenance transitive dependencies without maintaining a `trustPolicyExclude` list?
  - *Options:* (A) Test `trustPolicy: no-downgrade` without `trustPolicyIgnoreAfter` on a live `polyglot` render in Stage C; keep it omitted if `pnpm install --lockfile-only` succeeds cleanly, and only add `trustPolicyIgnoreAfter: 10080` if legacy transitive packages fail *(Recommended)*; (B) Set `trustPolicyIgnoreAfter: 10080` unconditionally.
- **`Q2` (`G2`, `G5`, `G6`, `G7` — Flow A & Flow B, protected paths):** Do you approve modifying the maintainer-protected template sources `template/.config/agents.toml.jinja` (propagating to `.config/agents.toml`), `template/.config/mise/tasks/repo/_metadata.py.jinja`, and `template/.config/mise/tasks/{% if 'node' in enabled_blocks %}node{% endif %}/{format,lint}.jinja`?
  - *Options:* (A) Approve all four targeted fixes *(Recommended)*; (B) Defer specific protected-path edits and document as known gaps.
- **`Q3` (`G3` — Flow B, `blocks/node/block.toml` -> `.vscode/settings.json` / `.devcontainer/devcontainer.json`):** Should `blocks/node/block.toml` `[editor.settings]` also enable `"editor.codeActionsOnSave": { "source.fixAll.oxc": "explicit" }` for JS/TS/JSX/TSX (matching Python's Ruff `source.fixAll: "explicit"`), or only add the `[javascriptreact]`, `[typescriptreact]`, and `[jsonc]` formatter blocks?
  - *Options:* (A) Add both the missing language formatter blocks and `source.fixAll.oxc: "explicit"` *(Recommended — matches Python editor parity)*; (B) Add only the three language formatter blocks.
- **`Q4` (`G1` — Flow A, `template/.../pnpm-workspace.yaml.jinja`):** Should `pnpm-workspace.yaml` also set `catalogMode: strict` (matching `TestNodeWorkspace.test_every_dependency_comes_from_the_catalog`) or `catalogMode: prefer` (like `vitest`), or leave pnpm's default `manual`?
  - *Options:* (A) Set `catalogMode: strict` so `pnpm add` enforces the catalog contract *(Recommended)*; (B) Set `catalogMode: prefer` or keep `manual`.

### Interactive Decision Space Mapping

Interactive visual decision UI generated at [decision-40-node.html](file:///Users/markkurtz/code/github/markurtz/template/.renders/decision-40-node.html) (gitignored under `/.renders/`) groups the settled defaults (`S1`–`S6`) and open choices (`D1.1`–`D4.2`) into four dependency tiers with cross-decision conflict checks (`CONFLICTS`):

| UI ID | Scope / Tier | Brief Reference | Target Files |
| :--- | :--- | :--- | :--- |
| **`S1`–`S6`** | Settled defaults (workspace, age/build, CI cache, TS 6.0.3, tool pins, Bash 3.2/`T07`) | `G9`, `R1`–`R6` | `pnpm-workspace.yaml.jinja`, `tools.toml.jinja`, `mise.toml.jinja`, `env.example.jinja` |
| **`D1.1`–`D1.3`** | Tier 1 architecture (`mise` vs `packageManager`, type-aware lint, `[protected]` sign-off) | `G8`, `G10`, `Q2` | `package.json.jinja`, `oxlintrc.json.jinja`, `.config/agents.toml.jinja`, `.config/mise/tasks/**` |
| **`D2.1`–`D2.3`** | Tier 2 supply chain (`trustPolicy`, `catalogMode`/prune, `.npmrc` + `CODEOWNERS`) | `G1`, `G2`, `Q1`, `Q4` | `pnpm-workspace.yaml.jinja`, `.npmrc.jinja`, `blocks/node/block.toml`, `agents.toml.jinja` |
| **`D3.1`–`D3.4`** | Tier 3 tasks & lint (`_metadata.py` multi-doc, Prettier width, CSS/Astro globs, `es2026`/Next) | `G5`, `G6`, `G7`, `Q2` | `.config/mise/tasks/repo/_metadata.py.jinja`, `node/{format,lint}.jinja`, `oxlintrc.json.jinja` |
| **`D4.1`–`D4.2`** | Tier 4 IDE & CI polish (`[javascriptreact]`/`[typescriptreact]`/`[jsonc]`/`fixAll`, `wasm-test` order & comment) | `G3`, `G4`, `G9`, `Q3` | `blocks/node/block.toml`, `blocks/wasm/ci/functional.yml.jinja` |

### Sign-Off Record

- **Decision Status:** `Pending` *(`Pending` | `Approved` | `Changes Requested`)*
- **Approved By:** Pending
- **Date:** Pending
- **Notes:** Awaiting maintainer decisions on `G1`–`G10`, protected-path approvals, and Open Questions 1–4.

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:** Pending Stage B sign-off
- **Checks Run:** Pending Stage B sign-off

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/blocks/node.md` *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, `.config/vale/styles/config/vocabularies/Project/accept.txt`, [PRD](../docs-deep-dives-prd.md) status
- **Verification Results:**
  - [ ] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`)
  - [ ] `mise run format --check && mise run check`
  - [ ] `mise run docs:links && mise run docs:prose` (`0` Vale errors)
  - [ ] `mise run self --check` *(if Stage C modified templates/blocks)*

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
