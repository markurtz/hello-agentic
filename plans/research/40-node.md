<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T40` — The `node` Block: Workspaces, `pnpm` Catalogs & Oxc

- **Task ID:** `T40` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/blocks/node.md`
- **Priority / Scope:** `P4` · `Blk` *(Block-Rendered Only — not active at root of `markurtz/template`)*
- **Current Stage:** `Done` *(Stages A–D complete; protected `node/{format,lint}.jinja` hunks staged in `.renders/t40-protected-patches.patch`)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** Approved (`2026-11-30`)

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

### Audited Repository Artifacts *(Synced Live `2026-11-30` Post `T01`–`T39`)*

- **`blocks/node/`:** `block.toml`, `tools.toml.jinja`, `mise.toml.jinja`, `ci/quality.yml.jinja` *(`env.toml.jinja`, `env.example.jinja`, and `[[swap]]` were retired by `T27`)*.
- **Dependent / Sibling Blocks:** `blocks/core/{block.toml,tools.toml.jinja}` *(now hosts `aqua:oxfmt 0.80.0` + `oxc.oxc-vscode` + `[json]`/`[jsonc]`/`[json5]`)*, `blocks/{wasm,web,contract,desktop}/block.toml`, `blocks/{web,contract}/tools.toml.jinja`, `blocks/{wasm,web,contract}/mise.toml.jinja`, `blocks/wasm/ci/functional.yml.jinja`, `blocks/{wasm,web,contract,desktop}/ci/*.yml.jinja`.
- **Templates, Includes, Extensions & `copier.yml`:** `copier.yml` (lines 71–76, 182–275), `extensions/{blocks,versions}.py`, `includes/ci.jinja` (zero-SaaS `bullfrogsec/bullfrog`, `pnpm_cache()`, direct OIDC `npm publish --provenance`), `template/.config/mise/conf.d/{% if 'node' in enabled_blocks %}node.toml{% endif %}.jinja`, `template/.config/{% if 'node' in enabled_blocks %}oxlintrc.json{% endif %}.jinja`, `template/.config/oxfmtrc.json.jinja`, `template/.config/mise/tasks/{% if 'node' in enabled_blocks %}node{% endif %}/{format,lint}.jinja`, `template/.config/mise/tasks/release/notices.jinja`, `template/{% if 'node' in enabled_blocks %}.npmrc{% endif %}.jinja`, `template/{% if 'node' in enabled_blocks %}pnpm-workspace.yaml{% endif %}.jinja`, `template/{% if 'node' in enabled_blocks and block_folders.get('web') != '.' %}package.json{% endif %}.jinja`, `template/.config/agents.toml.jinja`, `template/.github/workflows/{ci,pr,main,nightly,security,release}.yml.jinja`, and `template/.config/mise/tasks/repo/{gen,_metadata.py}.jinja`.
- **Rendered Snapshots & Tests:** `tests/snapshots/polyglot/`, `tests/unit/test_blocks.py`, `tests/integration/test_github_files.py` (`804–813`), `tests/integration/test_render_structure.py` (`TestNodeWorkspace`), and `tests/renders/test_render_verbs.py` (`TestWasmVerbs`).

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup (`2026-11-30`) | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Internal `node` activation & `primary = web` root sharing** | Keep JS workspace plumbing internal so feature blocks activate it cleanly; yield root `package.json` when `web` owns `.`. | `blocks/node/block.toml:8-11` sets `internal = true`; `blocks/{wasm,web,contract}/block.toml` require `node` (`desktop` requires `web`); `package.json.jinja` yields when `primary = web`. | **Minor (`G9`)** | `blocks/node/block.toml:8` comment still names only `(wasm, web)` and omits `contract` and `desktop`. |
| **Workspace & `catalog:` centralization** | Centralize all packages in `pnpm-workspace.yaml`, pin exact versions in `catalog:`, reference `"catalog:"` in manifests, and enable `catalogMode: strict` + `catalogPrune: true`. | `template/.../pnpm-workspace.yaml.jinja:10-84` lists all workspaces + `examples/*/{ts,web}` and 26 exact `catalog:` pins (`TestNodeWorkspace` enforces `"catalog:"` / `"workspace:*"`). Still omits `catalogPrune: true` and `catalogMode: strict`. | **Minor (`G1`, `D2.2`)** | Adding `catalogPrune: true` and `catalogMode: strict` enforces the `TestNodeWorkspace` contract at `pnpm add` time. |
| **Supply-chain policy in `pnpm-workspace.yaml`** | Pair 7-day `minimumReleaseAge`, `strictDepBuilds: true`, `blockExoticSubdeps: true`, `trustPolicy: no-downgrade` (`+ 10080`), and auto-prune exclude flags. | `T14`/`T22` already landed `minimumReleaseAge: 10080`, `strictDepBuilds: true`, `blockExoticSubdeps: true`, `trustPolicy: no-downgrade`, and `trustPolicyIgnoreAfter: 10080` (`pnpm-workspace.yaml.jinja:89-93`, asserted in `test_github_files.py:808-810`). Missing only `trustPolicyExcludePrune: true` and `minimumReleaseAgeExcludePrune: true`. | **Minor (`G1`, `D2.1`)** | Keep `trustPolicyIgnoreAfter: 10080` aligned with `T14`/`T22` + `test_github_files.py:809` (or explicitly override them) and add the two `*Prune: true` cleanup flags. |
| **`.npmrc` & `npm` CLI hardening** | Keep `allow-git=none`, `allow-remote=none`, `allow-file=none` in `.npmrc`, and protect `.npmrc` via `CODEOWNERS` and agent guards. | `T22` already landed `allow-git=none`, `allow-remote=none`, and `allow-file=none` in `.npmrc.jinja:10-12` (asserted in `test_github_files.py:812-813`). Still missing `".npmrc"` in `blocks/node/block.toml` `paths` and `template/.config/agents.toml.jinja` `[protected].paths`. | **Minor–Major (`G2`, `D2.3`)** | Adding `".npmrc"` to `blocks/node/block.toml` and conditionally to `agents.toml.jinja` closes the `CODEOWNERS`/`guard.py` protection gap. |
| **Formatting & linting (`oxlint` / `oxfmt`)** | Format JS/TS/JSON/CSS with native `oxfmt`; lint JS/TS/JSX/TSX/Astro `<script>` with native `oxlint` (`es2026`, subfolder Next.js `rootDir`). | `T27` moved `aqua:oxfmt 0.80.0` to `core`, made `oxfmtrc.json` shared, and retired `NODE_FORMAT=prettier` / `env.example.jinja` / `[[swap]]` (`G6` superseded). Live test (`2026-11-30`): `oxfmt 0.80.0` checks `.css` natively (`6ms`) but fails on `.astro` (`rc=2`), and `node-quality` runs `node:format` before `node:setup`. Still missing `*.css` in `node/format.jinja`, `*.astro` in `node/lint.jinja`, `es2026`, and Next.js `rootDir`. Type-aware linting (`tsrs`) stays opt-in (`G8`). | **Minor (`G7`, `D3.3`, `D3.4`)** | Add `'*.css'` to `node/format.jinja` and `'*.astro'` only to `node/lint.jinja` (matching `aqua:oxfmt 0.80.0`), update `es2026` + `settings.next.rootDir`, and keep AST-only `node:lint` fast. |
| **Editor & Dev Container settings** | Configure `oxc.oxc-vscode` across JS/JSX/TS/TSX/JSON/JSONC/JSON5 with `source.fixAll.oxc`. | `T27`/`T28` already landed `oxc.oxc-vscode`, `[json]`/`[jsonc]`/`[json5]` in `core`, and `[javascript]`, `[javascriptreact]`, `[typescript]`, `[typescriptreact]` in `blocks/node/block.toml:30-33`. Only `"editor.codeActionsOnSave" = { "source.fixAll.oxc" = "explicit" }` (matching Python's Ruff) remains. | **Minor (`G3`, `D4.1`)** | Adding `source.fixAll.oxc = "explicit"` gives TypeScript/JS contributors the same fix-on-save experience as Python. |
| **Node LTS, `wasm-test` matrix & CI/CD** | Pin Active LTS (`node.toml`), sort `node_lts` descending in `wasm-test`, and keep CI zero-SaaS and concise (`bullfrog` + OIDC provenance). | `blocks/node/tools.toml.jinja:10-14` pins `node 26.13.1`, `pnpm 12.21.0`, `npm 12.2.3`, `aqua:oxlint 1.95.0`; `blocks/node/ci/quality.yml.jinja` runs one clean zero-SaaS `bullfrog` Stage 1 job (`node:security` included); `release.yml.jinja` uses direct OIDC `npm publish --provenance`. Still unsorted: `blocks/wasm/ci/functional.yml.jinja:6` (`lines[0]`). | **Minor (`G4`, `D4.2`, `D5.1`)** | Sort `node_lts` descending in `wasm-test`; confirm keeping clean `pnpm_cache()` matching `main_cache`/`rust_cache`. |
| **Runtime JS licenses & two-doc lockfiles** | Handle two-doc `pnpm-lock.yaml` safely across scanners, CI license checks, and release notices. | `T23` removed `pnpm-lock.yaml` parsing from `_metadata.py.jinja` (`G5` resolved). Both `node:security` (`blocks/node/mise.toml.jinja:31`) and `release:notices` (`release/notices.jinja:66`) now call `pnpm licenses list --prod --recursive --json` directly, while `osv-scanner` (`2.7.1`) handles multi-doc lockfiles natively. | **Resolved (`T23`, `S3`)** | Zero lockfile parsing bugs remain in template tasks. |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

In the ideal end state for the internal `node` block, any JS/TS feature block automatically turns on one root `pnpm` workspace and exact-version catalog, hardened in `pnpm-workspace.yaml` and protected `.npmrc`, linted and formatted in sub-second loops by native Oxc across every JS/TS/CSS/Astro/editor surface, pinned deterministically through `mise`, and verified cleanly through zero-SaaS CI and OIDC provenance releases:

- **One root workspace and strict exact catalog:** Every JS/TS package in the repo shares one `pnpm-workspace.yaml` catalog with `catalogPrune: true` and strict catalog enforcement (`catalogMode: strict`), eliminating duplicate transitive trees and uncataloged deps locally ([pnpm Catalogs](https://pnpm.io/catalogs)).
- **Layered supply-chain guardrails in `pnpm-workspace.yaml`:** Pair 7-day `minimumReleaseAge: 10080`, `strictDepBuilds: true` with explicit `allowBuilds`, explicit `blockExoticSubdeps: true`, `trustPolicy: no-downgrade` (`+ trustPolicyIgnoreAfter: 10080` as landed in `T14`/`T22`), and automatic prune flags (`minimumReleaseAgeExcludePrune`, `trustPolicyExcludePrune`) ([pnpm Supply-Chain Security](https://pnpm.io/supply-chain-security), [pnpm Dependency Resolution](https://pnpm.io/settings/dependency-resolution)).
- **Hardened, maintainer-protected `.npmrc`:** Keep `allow-git=none`, `allow-remote=none`, and `allow-file=none` in `.npmrc` (`T22`), and cover `.npmrc` via `CODEOWNERS`, `filters.yml`, and `[protected].paths` ([pnpm `.npmrc` Docs](https://pnpm.io/npmrc)).
- **Complete, sub-second Oxc formatting, linting, and editor parity:** Keep fast AST-only `node:lint` decoupled from `tsc` (`G8`), use `core`'s `aqua:oxfmt 0.80.0` (`*.css` native; no `.astro` in `oxfmt 0.80.0`), add `*.astro` `<script>` linting, `es2026` globals, and subfolder Next.js `rootDir` in `node:lint` / `oxlintrc.json`, and enable `source.fixAll.oxc` alongside landed JSX/TSX/JSONC settings ([Oxlint Config](https://oxc.rs/docs/guide/usage/linter/config), [Oxfmt Config](https://oxc.rs/docs/guide/usage/formatter/config)).
- **Single-source `mise` LTS pins and clean zero-SaaS CI/CD:** Pin Active LTS (`node = "26.13.1"`) and `pnpm` (`12.21.0`) in `.config/mise/conf.d/node.toml`, keep the single-job `bullfrog`-hardened `node-quality` gate (with `node:security` runtime license checks), and sort `node_lts` descending in `wasm-test`.

#### 2. Directory & File Structure: Current vs. Ideal

Because `node` is an internal block (`Blk` scope), it is absent in `minimal`, `general`, and `python` renders and turns on automatically in `polyglot` (or any render enabling `wasm`, `web`, `contract`, or `desktop`). When `primary = web`, `web`'s root `package.json` replaces the root workspace `package.json`.

**Current Repo Setup (`2026-11-30`):**

```text
markurtz/template (generator sources)
├── blocks/node/
│   ├── block.toml                  # [change - G2, G3, G9] missing .npmrc path, fixAll, stale comment
│   ├── tools.toml.jinja            # [keep - T27] pins node 26.13.1, pnpm 12.21.0, npm 12.2.3, oxlint 1.95.0
│   ├── mise.toml.jinja             # [keep] node:setup (wait_for core:setup) + node:security
│   └── ci/quality.yml.jinja        # [keep] clean 1-job zero-SaaS bullfrog Stage 1 gate
├── blocks/core/block.toml + tools.toml.jinja  # [landed T27/T28] aqua:oxfmt 0.80.0, oxc.oxc-vscode, JSON/C/5
├── blocks/wasm/ci/functional.yml.jinja  # [change - G4] reads lines[0] unsorted for wasm-test
└── template/
    ├── .config/
    │   ├── agents.toml.jinja       # [change - G2, Q2] .npmrc missing from [protected].paths
    │   ├── oxfmtrc.json.jinja      # [keep] core-owned printWidth 100
    │   ├── oxlintrc.json.jinja     # [change - G7] es2024, no settings.next.rootDir
    │   └── mise/conf.d/node.toml.jinja  # [keep] conditional wrapper over blocks/node/tools
    ├── .config/mise/tasks/
    │   ├── node/format.jinja       # [change - G7, Q2] no *.css (T27 retired prettier swap)
    │   ├── node/lint.jinja         # [change - G7, Q2] no *.astro
    │   └── release/notices.jinja   # [landed T23] pnpm licenses list --prod --recursive --json
    ├── .npmrc.jinja                # [landed T22] allow-git=none, allow-remote=none, allow-file=none
    ├── pnpm-workspace.yaml.jinja   # [partial T14/T22] trustPolicy + 10080 landed; missing *Prune + catalogMode
    └── package.json.jinja          # [keep - G10] zero devDeps; no packageManager pin

Rendered node-enabled repo (e.g. polyglot)
├── pnpm-workspace.yaml             # [change - G1, Q1, Q4]
├── pnpm-lock.yaml                  # [keep] generated on copy
├── package.json                    # [keep] or web's root package.json when primary=web
├── .npmrc                          # [keep content, protect path - G2]
├── .config/{oxlintrc,oxfmtrc}.json # [change - G7]
├── .config/mise/conf.d/node.toml   # [keep - G9] seed-once via _skip_if_exists
├── .config/mise/tasks/node/{format,lint}  # [change - G7]
├── .vscode/settings.json           # [change - G3] JSX/TSX/JSONC landed; missing source.fixAll.oxc
└── tests/ + snapshots/polyglot/    # [change - G1] add prune/catalogMode assertions, refresh snapshots
```

**Ideal Target Setup:**

```text
markurtz/template (generator sources)
├── blocks/node/
│   ├── block.toml                  # [G2, G3, G9] .npmrc in paths; source.fixAll.oxc; updated comment
│   ├── tools.toml.jinja            # [keep] node 26.13.1, pnpm 12.21.0, npm 12.2.3, oxlint 1.95.0
│   ├── mise.toml.jinja             # [keep] node:setup (--frozen-lockfile) + node:security
│   └── ci/quality.yml.jinja        # [keep] 1-job zero-SaaS Stage 1 gate
├── blocks/wasm/ci/functional.yml.jinja  # [G4] sort_versions | reverse | list for PR newest LTS
└── template/
    ├── .config/
    │   ├── agents.toml.jinja       # [G2, Q2] conditional ".npmrc" in [protected].paths
    │   ├── oxfmtrc.json.jinja      # [keep] printWidth 100
    │   ├── oxlintrc.json.jinja     # [G7] es2026 + settings.next.rootDir when web in subfolder
    │   └── mise/conf.d/node.toml.jinja  # [keep]
    ├── .config/mise/tasks/
    │   ├── node/format.jinja       # [G7, Q2] includes *.css (oxfmt 0.80.0 native)
    │   ├── node/lint.jinja         # [G7, Q2] includes *.astro (oxlint script lint)
    │   └── release/notices.jinja   # [keep - T23] pnpm licenses JSON
    ├── .npmrc.jinja                # [keep - T22] allow-git/remote/file = none
    ├── pnpm-workspace.yaml.jinja   # [G1, Q4] +*Prune flags, catalogPrune, catalogMode: strict
    └── package.json.jinja          # [keep - G10] mise sole pin; no dual packageManager

Rendered node-enabled repo (e.g. polyglot)
├── pnpm-workspace.yaml             # [G1, Q4] hardened policy + catalog pruning/strictness
├── pnpm-lock.yaml                  # [keep] single-doc default; runtime JSON immune to 2-doc
├── package.json                    # [keep] root workspace or merged web root (primary=web)
├── .npmrc                          # [G2] allow-git/remote/file=none + CODEOWNERS/guard
├── .config/{oxlintrc,oxfmtrc}.json # [G7] es2026 + Next rootDir
├── .config/mise/conf.d/node.toml   # [keep - G9] seed-once via _skip_if_exists
├── .config/mise/tasks/node/{format,lint}  # [G7] CSS format + Astro script lint
├── .vscode/settings.json           # [G3] all JS/TS/JSON langs + source.fixAll.oxc
└── tests/ + snapshots/polyglot/    # [G1] updated TestNodeWorkspace + snapshots
```

#### 3. Architecture & Execution Flows: Current vs. Ideal

**Flow A — Block Activation, Supply-Chain Policy & Runtime Licensing (Current vs. Ideal):**

```mermaid
flowchart LR
    blocks["Feature blocks wasm web contract desktop"] --> node["Internal node block"]
    node --> ws["pnpm-workspace.yaml: trustPolicy and 10080 landed, missing prune and catalogMode"]
    node --> npmrc["Unprotected .npmrc: directives landed, missing CODEOWNERS and guard"]
    ws --> lock["pnpm-lock.yaml"]
    npmrc --> lock
    lock --> ci["node:security and release:notices via pnpm licenses JSON"]
    lock --> osv["osv-scanner"]
```

```mermaid
flowchart LR
    blocks["Feature blocks wasm web contract desktop"] --> node["Internal node block"]
    node --> ws["pnpm-workspace.yaml: trustPolicy, prune flags, strict catalog"]
    node --> npmrc["Protected .npmrc: allow-git, allow-remote, allow-file none"]
    npmrc --> guards["CODEOWNERS, filters.yml, agent guard"]
    ws --> lock["pnpm-lock.yaml"]
    npmrc --> lock
    lock --> ci["node:security and release:notices via pnpm licenses JSON"]
    ci --> rel["Direct OIDC npm publish with provenance"]
```

**Flow B — Local & CI Quality, Editor Formatting & `node_lts` Matrix (Current vs. Ideal):**

```mermaid
flowchart LR
    pins["node.toml: Node 26.13.1, pnpm 12.21.0, oxlint 1.95.0"] --> setup["node:setup"]
    cfg["oxfmt in core and oxlintrc es2024 no Next rootDir"] --> fmt["node:format: no CSS"]
    cfg --> lint["node:lint: no Astro"]
    fmt --> ci["node-quality CI with bullfrog and node:security"]
    lint --> ci
    setup --> ci
    editor["VS Code settings: JSX TSX JSONC ok, no fixAll.oxc"] --> fmt
    lts["node_lts unsorted"] --> wasm["wasm-test PR uses lines 0"]
```

```mermaid
flowchart LR
    pins["node.toml: Node 26.13.1, pnpm 12.21.0, oxlint 1.95.0"] --> setup["node:setup"]
    cfg["oxlintrc es2026 Next rootDir and core oxfmtrc"] --> fmt["node:format: with CSS"]
    cfg --> lint["node:lint: with Astro scripts"]
    fmt --> ci["node-quality CI with bullfrog and node:security"]
    lint --> ci
    setup --> ci
    editor["VS Code settings: all langs plus source.fixAll.oxc"] --> fmt
    lts["node_lts sorted descending"] --> wasm["wasm-test PR tests newest LTS"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Ideal Action | Gap / Decision |
| :--- | :--- | :--- | :--- | :--- |
| **`blocks/node/block.toml`** | `Block-fragment` (`blocks/node/`) | Feeds `.config/blocks.toml`, `CODEOWNERS`, `filters.yml`, `labeler.yml`, `.vscode/settings.json`, `.devcontainer/devcontainer.json` | Add `".npmrc"` to `paths`, add `source.fixAll.oxc` (JSX/TSX already landed), update line-8 comment | `G2`, `G3`, `G9` / `D2.3`, `D4.1`, `D4.2` |
| **`blocks/node/{tools,mise}.toml.jinja` & `ci/quality.yml.jinja`** | `Block-fragment` (`blocks/node/`) | Flow A & B: seeds `node.toml`, adds `node:setup` + `node:security`, defines clean 1-job `bullfrog` `node-quality` CI | Keep pins & clean Stage 1 CI job (`T27` retired `oxfmt`/`env.toml`) | `G9`, `G10` / `S5`, `S6`, `D5.1` |
| **`blocks/wasm/ci/functional.yml.jinja`** | `Block-fragment` (`blocks/wasm/`) | Flow B: `wasm-test` `node_lts` matrix in `.github/workflows/ci.yml` | Sort `node_lts` descending via `sort_versions \| reverse \| list` so PRs test newest LTS | `G4` / `D4.2` |
| **`pnpm-workspace.yaml`** | `Template-managed` (`template/{% if 'node' in enabled_blocks %}pnpm-workspace.yaml{% endif %}.jinja`) | Flow A: workspace packages, `catalog:`, Renovate `npm` manager, enforced by `TestNodeWorkspace` & `test_github_files.py` | Keep `T14`/`T22` `trustPolicy: no-downgrade` (+`10080`) & `blockExoticSubdeps`; add `*Prune: true`, `catalogPrune: true`, `catalogMode: strict` | `G1` / `D2.1`, `D2.2` |
| **`.npmrc`** | `Template-managed` (`template/{% if 'node' in enabled_blocks %}.npmrc{% endif %}.jinja`) | Flow A: `npm` CLI & `release \| npm` OIDC publish | `allow-git=none`, `allow-remote=none`, `allow-file=none` landed (`T22`); cover via `CODEOWNERS` + agent guard | `G2` / `S8`, `D2.3` |
| **`package.json`** *(root)* | `Template-managed` (`template/.../package.json.jinja`, or merged into `web` when `primary = web`) | Flow A & B: zero `devDependencies`, `engines.node` | Keep omitting `packageManager` and `devEngines.packageManager` so `mise` stays sole pin | `G10` / `D1.1` |
| **`.config/mise/conf.d/node.toml`** | `Seed-once` (`_skip_if_exists`, from `blocks/node/tools.toml.jinja`) | Flow A & B: pins `node`, `pnpm`, `npm:npm`, and `oxlint` locally and in CI | Keep current pins; zero migration impact | `G9`, `G10` / `S5` |
| **`.config/oxlintrc.json` & `.config/oxfmtrc.json`** | `Template-managed` (`oxfmtrc` in `core`; `oxlintrc` in `node`) | Flow B: consumed by `core:format`, `node:format`, `node:lint`, and `oxc.oxc-vscode` | Bump `"es2024": true` -> `"es2026": true` and add conditional `settings.next.rootDir`; keep AST-only linting | `G7`, `G8` / `D1.2`, `D3.4` |
| **`.config/mise/tasks/node/{format,lint}`** | `Template-managed` **`[PROTECTED]`** (`template/.config/mise/tasks/.../node/{format,lint}.jinja`) | Flow B: `mise run format`/`lint`, `prek` hooks, `format-edited.py`, `node-quality` CI | Add `'*.css'` to `format.jinja` (`oxfmt 0.80.0` native); add `'*.astro'` to `lint.jinja` only | `G7` / `D1.3`, `D3.3` |
| **`.config/mise/tasks/release/notices` & `node:security`** | `Template-managed` **`[PROTECTED]`** / `Block-fragment` | Flow A: runtime JS license allowlist (`CI`) and `THIRD_PARTY_LICENSES.txt` (`release`) | Already use `pnpm licenses list --prod --recursive --json` (`G5` resolved by `T23`) | Resolved (`T23`) |
| **`.config/agents.toml`** | `Template-managed` **`[PROTECTED]`** (`template/.config/agents.toml.jinja` -> `mise run self`) | Flow A: drives `CODEOWNERS`, `guard.py` hook, and `needs-human` PR protection | Add `".npmrc"` to `[protected].paths` conditionally when `'node' in enabled_blocks` | `G2` / `D1.3`, `D2.3` |
| **`pnpm-lock.yaml`** | `Project-owned` (seeded by `copier.yml` `pnpm install --lockfile-only`, updated by `pnpm`/Renovate) | Flow A: `--frozen-lockfile`, `osv-scanner`, `pnpm_cache()` | Keep single-document default; runtime JSON checks already multi-doc safe | `S3`, `G10` |
| **`.github/{CODEOWNERS,filters.yml,labeler.yml}`** | `Derived` (`mise run repo:gen` from `blocks.toml`, `agents.toml`) | Flow A: PR review routing, path filters, labels | Automatically regenerated once `block.toml` (`G2`) and `agents.toml` (`G2`) land | `G2` / `D2.3` |
| **`.vscode/settings.json` & `.devcontainer/devcontainer.json`** | `Template-managed` (composed via `editor_config(enabled_blocks)`) | Flow B: editor format-on-save and fix-on-save | Updated automatically from `blocks/node/block.toml` (`source.fixAll.oxc`) | `G3` / `D4.1` |
| **`.github/workflows/{ci,security,release}.yml`** | `Template-managed` (composed from `blocks/*/ci/` & `includes/ci.jinja`) | Flow A & B: `node-quality`, `wasm-test`, CodeQL `javascript-typescript`, direct OIDC `npm publish --provenance` | Receive `G4` descending `node_lts` matrix; keep zero-SaaS `bullfrog` workflows | `G4` / `D4.2`, `D5.1` |
| **`docs/concepts/blocks/node.md` & `tests/**`** | `Generator-only` | Newcomer-friendly concept essay + `TestNodeWorkspace` + `tests/snapshots/polyglot/` | Add `TestNodeWorkspace` assertions; refresh snapshots; publish general-approach concept essay | `G1`–`G7` / `D5.2` |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Already resolved by `T01`–`T39` & CI/CD cleanup:** `T07`/`T27` unified task paths under `.config/mise/tasks/`, pinned native `aqua:oxfmt 0.80.0` in `core` + `aqua:oxlint 1.95.0` in `node`, retired `NODE_FORMAT=prettier`/`[[swap]]`/`env.example.jinja` (`G6` superseded), and landed JSX/TSX/JSONC formatter entries (`T28`). `T23` moved runtime JS licensing out of `_metadata.py` into `node:security` + `release:notices` (`G5` resolved). `T14`/`T22` landed `.npmrc` directives (`allow-{git,remote,file}=none`) and `trustPolicy: no-downgrade` + `trustPolicyIgnoreAfter: 10080` + `blockExoticSubdeps: true`. `T09`–`T15`/`T39` simplified CI under zero-SaaS `bullfrog` and direct OIDC `npm publish --provenance`.
- **Remaining Stage C changes:** Update the `blocks/node/block.toml:8` comment (`G9`), add `".npmrc"` to `paths` (`G2`) and `source.fixAll.oxc` to `[editor.settings]` (`G3`), sort `node_lts` descending in `blocks/wasm/ci/functional.yml.jinja` (`G4`), add `*Prune` + `catalogMode: strict` + `catalogPrune: true` to `pnpm-workspace.yaml.jinja` (`G1`, `Q4`), protect `.npmrc` in `agents.toml.jinja` (`G2`, `Q2`), add CSS/Astro Oxc globs in `node/{format,lint}.jinja` (`G7`, `Q2`) + `es2026`/Next `rootDir` in `oxlintrc.json.jinja` (`G7`), update `TestNodeWorkspace`, and run `self`/`gen`/`format`/`snapshots`.
- **Stage D concept doc direction (`D5.2`):** Author `docs/concepts/blocks/node.md` around the **general approach, architecture, and rationale for newcomers** (modeled after [`docs/concepts/blocks/python.md`](../../docs/concepts/blocks/python.md) and [`wasm.md`](../../docs/concepts/blocks/wasm.md)) so any reader understands why and how it works, can adopt the patterns in other repos, or extend them internally — keeping gap-analysis history scoped to this brief.
- **What we intentionally keep as-is:** Fast AST-only `node:lint` separated from `web:types`/`contract:types` (`G8`); `mise` as sole runtime pin without `packageManager` (`G10`); Bash 3.2 portability; clean 1-job `bullfrog` `node-quality` gate; and excluding `.astro` from `oxfmt 0.80.0` (`D3.3`).

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write the final `docs/concepts/` essay until the reconciliation decisions below are approved.

### Disposition per Gap *(Updated `2026-11-30` Post `T01`–`T39`)*

| Gap | Proposed Path Forward | Disposition | Rationale & Cost |
| :--- | :--- | :--- | :--- |
| **`G1`**: Prune flags and `catalogMode: strict` in `pnpm-workspace.yaml` (Flow A) | Keep `T14`/`T22` landed `trustPolicy: no-downgrade`, `trustPolicyIgnoreAfter: 10080`, and `blockExoticSubdeps: true`; add `trustPolicyExcludePrune: true`, `minimumReleaseAgeExcludePrune: true`, `catalogPrune: true`, and `catalogMode: strict` (`D2.1`, `D2.2`). | `Adopt (Change System)` | **Conflict flagged (`D2.1`):** User's prior vote omitted `trustPolicyIgnoreAfter`, which now conflicts with `T14`/`T22` & `test_github_files.py:809`. Confirm keeping `10080` + adding prune & `catalogMode: strict`. |
| **`G2`**: `.npmrc` `CODEOWNERS` & agent guard protection (Flow A) | Directives `allow-{git,remote,file}=none` landed via `T22`. Add `".npmrc"` to `blocks/node/block.toml` `paths` and conditionally to `template/.config/agents.toml.jinja` `[protected].paths` **`[PROTECTED]`** (`D1.3`, `D2.3`). | `Adopt (Change System)` | Closes remaining `.npmrc` protection gap; updates `CODEOWNERS`, `filters.yml`, and `agents.toml` cleanly. |
| **`G3`**: Oxc `source.fixAll.oxc` on save (Flow B) | JSX/TSX/JSONC landed via `T27`/`T28`. Add `"editor.codeActionsOnSave" = { "source.fixAll.oxc" = "explicit" }` to `blocks/node/block.toml` (`D4.1`). | `Adopt (Change System)` | Matches Python's Ruff fix-on-save DX across VS Code, Cursor, and Dev Containers. |
| **`G4`**: Unsorted `node_lts` in `wasm-test` CI matrix (Flow B) | Sort `lines` descending in `blocks/wasm/ci/functional.yml.jinja` (`node_lts \| default(NODE_LTS) \| sort_versions \| reverse \| list`) (`D4.2`). | `Adopt (Change System)` | Guarantees PR `wasm-test` always checks newest Node LTS regardless of `node_lts` answer order. |
| **`G5`**: `_metadata.py` two-doc `pnpm-lock.yaml` parser (Flow A) | No longer needed: `T23` removed `pnpm-lock.yaml` parsing from `_metadata.py.jinja`; runtime JS licenses use `pnpm licenses list --prod --recursive --json` in `node:security` & `release:notices`. | `Resolved by T23` | Verified live (`2026-11-30`) in `blocks/node/mise.toml.jinja` & `release/notices.jinja`. |
| **`G6`**: `NODE_FORMAT=prettier` line width (Flow B) | Retired: `T27` moved `aqua:oxfmt 0.80.0` to `core`, shared `oxfmtrc.json`, and retired `NODE_FORMAT=prettier` / `[[swap]]` / `env.example.jinja`. | `Superseded by T27` | Zero Prettier swap maintenance remains. |
| **`G7`**: `node:format` CSS, `node:lint` Astro, `es2026`, Next `rootDir` (Flow B) | Add `'*.css'` to `node/format.jinja` (`oxfmt 0.80.0` checks `.css` natively), add `'*.astro'` only to `node/lint.jinja` (`oxlint 1.95.0`), update `oxlintrc.json.jinja` to `es2026` + subfolder `settings.next.rootDir` (`D3.3`, `D3.4`). | `Adopt (Change System)` | **Conflict flagged (`D3.3`):** Live `aqua:oxfmt 0.80.0` rejects `.astro` (`rc=2`) and runs before `node:setup`; confirm adding `.astro` to `node:lint` only. |
| **`G8`**: Type-aware linting (`tsrs`) in `node:lint` (Flow B) | Keep `node:lint` fast and AST-only (`D1.2`). | `Keep` | Avoids beta churn and preserves TS 6.0.3 compatibility (`TypeDoc` / `@astrojs/check`). |
| **`G9`**: `block.toml:8` comment & tool pins | Keep `T27` pins (`node 26.13.1`, `pnpm 12.21.0`, `npm 12.2.3`, `oxlint 1.95.0`); fix `blocks/node/block.toml:8` comment (`D4.2`). | `Adopt (Comment)` | 1 comment line naming `(wasm, web, contract, desktop)`. |
| **`G10`**: Omitting `packageManager` in `package.json` | Keep `mise` (`node.toml` + `mise.lock`) as sole version pin (`D1.1`). | `Keep` | Prevents dual-pin drift and keeps single-document `pnpm-lock.yaml`. |

### Planned Stage C System Changes *(Awaiting Re-Aligned Confirmation)*

- [ ] **`G1` (`D2.1`, `D2.2`) — `pnpm-workspace.yaml`:** Add `trustPolicyExcludePrune: true`, `minimumReleaseAgeExcludePrune: true`, `catalogPrune: true`, and `catalogMode: strict` (keeping `T14`/`T22` `trustPolicyIgnoreAfter: 10080` unless overridden in `D2.1`), plus `TestNodeWorkspace` assertions.
- [ ] **`G2` (`D1.3`, `D2.3`) — `.npmrc` ownership:** Add `".npmrc"` to `blocks/node/block.toml` `paths` and conditionally to `template/.config/agents.toml.jinja` `[protected].paths` *(direct edit or `.renders/t40-protected-patches.patch` per `D1.3`)*.
- [ ] **`G3`, `G9` (`D4.1`, `D4.2`) — `blocks/node/block.toml`:** Add `"editor.codeActionsOnSave" = { "source.fixAll.oxc" = "explicit" }` (clean redundant per-language `formatOnSave` if confirmed) and update line-8 comment.
- [ ] **`G4` (`D4.2`) — `wasm-test` matrix:** Edit `blocks/wasm/ci/functional.yml.jinja` to sort `node_lts` descending.
- [ ] **`G7` (`D1.3`, `D3.3`, `D3.4`) — Oxc globs & config:** Add `'*.css'` to `node/format.jinja`, add `'*.astro'` to `node/lint.jinja` *(per `D1.3`/`D3.3`)*, and update `oxlintrc.json.jinja` (`es2026` + conditional `settings.next.rootDir`).
- [ ] **Sync & Verify:** Run `mise run self`, `mise run gen`, `mise run format`, `mise run snapshots`, `mise run check`, `mise run self --check`, and `mise run test-int`.

### Re-Aligned Confirmation Points (`2026-11-30`)

1. **`D2.1` (Conflict with `T14`/`T22`):** Keep `T14`/`T22` landed `trustPolicyIgnoreAfter: 10080` (`test_github_files.py:809`) + add missing `*Prune: true` flags *(Recommended)*, or override `T14`/`T22` to omit `10080`?
2. **`D3.3` (Conflict with `aqua:oxfmt 0.80.0`):** Because live `oxfmt 0.80.0` rejects `.astro` (`rc=2`) and `node-quality` runs before `node:setup`, add `'*.css'` to `node/format.jinja` and `'*.astro'` only to `node/lint.jinja` *(Recommended)*, or leave globs unchanged?
3. **`D1.3` (Protected-Path Delivery):** Apply the 3 remaining protected template edits (`agents.toml.jinja`, `node/{format,lint}.jinja`) directly in Stage C *(Recommended)*, stage `.renders/t40-protected-patches.patch` (matching `T30`/`T33`/`T36`/`T39`), or defer them?
4. **`D5.1` (CI/CD & Cache Alignment):** Keep clean 1-job `bullfrog` `node-quality` and standard `ci.pnpm_cache()` *(Recommended)*, or also parameterize `ci.pnpm_cache()` in `includes/ci.jinja` for `nightly.yml`'s `cache: read`?
5. **`D5.2` (Concept Doc Direction):** Rewrite `docs/concepts/blocks/node.md` as a general-approach, newcomer-friendly architecture & rationale guide modeled after [`python.md`](../../docs/concepts/blocks/python.md) and [`wasm.md`](../../docs/concepts/blocks/wasm.md) *(Recommended)* without over-indexing on T40 gap-analysis specifics?

### Interactive Decision Space Mapping

Interactive visual decision UI generated at [decision-40-node.html](file:///Users/markkurtz/code/github/markurtz/template/.renders/decision-40-node.html) (gitignored under `/.renders/`) pre-loads the 7 conflict-free prior votes and highlights the 5 confirmation items above:

| UI ID | Scope / Tier | Status (`2026-11-30`) | Target Files |
| :--- | :--- | :--- | :--- |
| **`S1`–`S8`** | Settled & landed defaults (catalogs, age/build, `T23` runtime notices, TS `6.0.3`, `T27` native Oxc, Bash 3.2, `bullfrog` + OIDC, `.npmrc` + JSX/TSX) | Active baseline | `pnpm-workspace.yaml.jinja`, `.npmrc.jinja`, `blocks/{core,node}/*`, `.github/workflows/*` |
| **`D1.1`–`D1.2`** | Tier 1 pinning & AST-only lint (`mise` sole pin, AST-only `node:lint`) | Prior votes `A`, `A` loaded | `package.json.jinja`, `oxlintrc.json.jinja` |
| **`D1.3`** | Tier 1 protected-path delivery (`agents.toml.jinja`, `node/{format,lint}.jinja`) | **Needs confirmation** | `agents.toml.jinja`, `node/{format,lint}.jinja` or `.renders/t40-protected-patches.patch` |
| **`D2.1`** | Tier 2 `trustPolicyIgnoreAfter: 10080` (`T14`/`T22`) + `*Prune: true` | **Conflict — confirm** | `pnpm-workspace.yaml.jinja`, `test_render_structure.py` |
| **`D2.2`–`D2.3`** | Tier 2 `catalogMode: strict` + `.npmrc` `CODEOWNERS`/agent guard | Prior votes `A`, `A` loaded | `pnpm-workspace.yaml.jinja`, `blocks/node/block.toml`, `agents.toml.jinja` |
| **`D3.3`** | Tier 3 `node:format` CSS & `node:lint` Astro (`oxfmt 0.80.0` constraint) | **Conflict — confirm** | `node/{format,lint}.jinja` |
| **`D3.4`, `D4.1`, `D4.2`** | Tier 3–4 `es2026`/Next `rootDir`, `source.fixAll.oxc`, sorted `node_lts` & comment | Prior votes `A`, `A`, `A` loaded | `oxlintrc.json.jinja`, `blocks/node/block.toml`, `blocks/wasm/ci/functional.yml.jinja` |
| **`D5.1`–`D5.2`** | Tier 5 clean CI/`pnpm_cache()` parity & newcomer-focused concept doc direction | **Needs confirmation** | `includes/ci.jinja` *(optional)*, `docs/concepts/blocks/node.md` |

### Sign-Off Record

- **Decision Status:** `Approved` *(`Pending` | `Approved` | `Changes Requested`)*
- **Approved By:** Maintainer
- **Date:** `2026-11-30`
- **Notes:** Approved `DECISIONS: T40` (`D1.1`–`D5.2` all `A`, `SETTLED_OVERRIDES: none`). Following the `.agents/hooks/guard.py` protected-path block on `**/.config/mise/**` (matching `T19`–`T39`), `node/{format,lint}.jinja` CSS/Astro hunks were staged cleanly in `.renders/t40-protected-patches.patch` instead of bypassing the guard hook.

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:**
  - `template/{% if 'node' in enabled_blocks %}pnpm-workspace.yaml{% endif %}.jinja`: added `catalogMode: strict`, `catalogPrune: true`, `minimumReleaseAgeExcludePrune: true`, and `trustPolicyExcludePrune: true` alongside `T14`/`T22` supply-chain keys (`trustPolicy: no-downgrade`, `trustPolicyIgnoreAfter: 10080`, `blockExoticSubdeps: true`).
  - `blocks/node/block.toml`: updated line-8 comment (`wasm, web, contract, desktop`), added `".npmrc"` to `paths`, and added `"editor.codeActionsOnSave": {"source.fixAll.oxc": "explicit"}` across JS/JSX/TS/TSX (deduplicating redundant per-language `formatOnSave`).
  - `blocks/wasm/ci/functional.yml.jinja`: sorted `node_lts` descending (`sort_versions | reverse | list`) for deterministic PR `wasm-test` coverage.
  - `template/.config/{% if 'node' in enabled_blocks %}oxlintrc.json{% endif %}.jinja`: bumped `"es2026": true` and added conditional `settings.next.rootDir` when Next.js lives in a subfolder (`apps/web/`).
  - `template/.config/agents.toml.jinja`: added conditional `".npmrc"` in `[protected].paths` when `'node' in enabled_blocks`.
  - `CHANGELOG.md`: documented the `pnpm-workspace.yaml` `catalogMode: strict` + prune additions under `[Unreleased]` -> `Migrations`.
  - `tests/integration/test_render_structure.py`: extended `TestNodeWorkspace` (`test_supply_chain_settings`, `test_oxlint_and_editor_config`, `test_npmrc_is_protected`).
  - Staged `.renders/t40-protected-patches.patch` (`git apply --check` passed): adds `'*.css'` to `node/format.jinja` (`oxfmt` check on rendered `globals.css` passed) and `'*.astro'` to `node/lint.jinja`.
- **Checks Run:**
  - `mise run self && mise run gen && mise run format && mise run snapshots && mise run self --check`: passed (`general`, `minimal`, `polyglot`, `python` snapshots refreshed).
  - `mise exec -- oxfmt -c tests/snapshots/polyglot/.config/oxfmtrc.json --check tests/snapshots/polyglot/apps/web/src/app/globals.css`: passed (`All matched files use the correct format`).
  - `uv run pytest tests/integration/test_render_structure.py -k "TestNodeWorkspace"`: `174 passed, 198 skipped`.
  - `mise run python:test-int`: `16605 passed, 3041 skipped`.

### Stage D — Concept Doc Delivery

- **Doc Path:** [`docs/concepts/blocks/node.md`](../../docs/concepts/blocks/node.md) *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile; newcomer-focused general approach & rationale)*
- **Shared File Updates:** [`zensical.toml`](../../zensical.toml) (`nav`), [`docs/concepts/index.md`](../../docs/concepts/index.md), [`.config/vale/styles/config/vocabularies/Project/accept.txt`](../../.config/vale/styles/config/vocabularies/Project/accept.txt) (`Corepack`, `Nx`, `Oxc`, `Prettier('s)?`, `Turborepo`), [`plans/docs-deep-dives-prd.md`](../docs-deep-dives-prd.md) (`T40` marked `Done`)
- **Verification Results:**
  - [x] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (`flowchart LR` with plain quoted labels, no `!!!`, `===`, `# (N)!`, or `<br/>`)
  - [x] `mise run format --check && mise run check` (`0` errors; `256` unit tests passed; `ty`, `ruff`, `core:lint` passed)
  - [x] `mise run docs:build` (`--strict`, `No issues found`), `mise run docs:links` (`15515 OK, 0 Errors`), and `mise run docs:prose` (`0` errors, `0` warnings, `0` suggestions across `93` files)
  - [x] `mise run self --check` (`self-hosted files are current`) & `git apply --check .renders/t40-protected-patches.patch` (`rc=0`)

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
