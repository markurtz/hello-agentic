---
title: "The node Block: Workspaces, pnpm Catalogs, and Oxc"
description: "How polyglot repositories unify JavaScript and TypeScript packages under one root pnpm workspace, strict catalogs, supply-chain guardrails, native Rust Oxc checks, and single-source mise LTS pins."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# The `node` Block: Workspaces, `pnpm` Catalogs, and Oxc

JavaScript and TypeScript surfaces inside a polyglot repository rarely run in isolation. One repository often pairs a compiled WebAssembly npm library with a documentation web app, an OpenAPI client SDK, a desktop shell, and runnable examples. When each folder manages its own runtime pin, lockfile, script runner, and Node-hosted linter plugins, dependency versions drift apart, install scripts weaken supply-chain boundaries, and local quality hooks slow to a crawl. Centralizing all JavaScript plumbing in an internal root workspace layer solves those seams once without forcing contributors to maintain per-package configuration boilerplate.

- **One root workspace and strict exact catalog:** Every package shares a single `pnpm-workspace.yaml` and `pnpm-lock.yaml` at the repository root, reading exact versions from one `catalog:` with strict enforcement and automatic stale-entry pruning.
- **Layered supply-chain containment and runtime license checks:** Seven-day release cooldowns, blocked build scripts, non-downgrade provenance verification, and locked `.npmrc` transport flags pair with isolated runtime license auditing in CI and releases.
- **Native Rust Oxc quality gates and single-source LTS pins:** Sub-second `oxfmt` and `oxlint` binaries keep formatting and AST linting fast across local hooks and CI without Node plugin bloat, while `mise` pins Node LTS, `pnpm`, and `npm` without Corepack drift.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Contributors, maintainers, and platform engineers seeking a clear conceptual overview of the shared JavaScript workspace architecture, design rationale, and how to adopt it externally or extend it internally.
> - **Reference Surface:** `pnpm-workspace.yaml`, `pnpm-lock.yaml`, `package.json`, `.npmrc`, `.config/oxlintrc.json`, `.config/oxfmtrc.json`, `.config/mise/conf.d/node.toml`, `.config/mise/tasks/node/`, `.config/agents.toml`, `blocks/node/`, `blocks/wasm/ci/functional.yml.jinja`, and `.github/workflows/{ci,release}.yml`.
> - **Standards & Specifications:** [pnpm Workspaces & Settings](https://pnpm.io/settings), [pnpm Catalogs](https://pnpm.io/catalogs), [pnpm Supply-Chain Security](https://pnpm.io/supply-chain-security), [pnpm Lockfile Format](https://pnpm.io/lockfile), [npm 12 Security Defaults](https://github.blog/changelog/2026-05-22-staged-publishing-and-new-install-time-controls-for-npm/), [Node.js Release Schedule](https://github.com/nodejs/Release/blob/main/schedule.json), [`oxlint` Configuration](https://oxc.rs/docs/guide/usage/linter/config), [`oxfmt` Configuration](https://oxc.rs/docs/guide/usage/formatter/config), and [OSV-Scanner Lockfiles](https://github.com/google/osv-scanner/blob/main/docs/supported_languages_and_lockfiles.md).

## Why Polyglot JavaScript Workspaces Drift

Repositories with multiple TypeScript or browser packages break along four predictable seams when JavaScript infrastructure grows package by package:

1. **Duplicate transitive trees and version skew:** Allowing independent `package.json` version ranges in a web app, client SDK, desktop wrapper, and example apps produces conflicting React, Vitest, or TypeScript copies across folders, along with hoisted phantom dependencies that resolve only by accident.
2. **Short-window install compromises and unrestricted transport:** Public registry attacks such as the August 2025 [`s1ngularity` / Nx](https://socket.dev/blog/nx-packages-compromised) compromise and September 2025 [`Shai-Hulud`](https://www.cisa.gov/news-events/alerts/2025/09/23/widespread-supply-chain-compromise-impacting-npm-ecosystem) worm weaponized lifecycle install scripts within hours of publication. Without cooldowns, disabled install scripts, provenance downgrade checks, and transport locks on git and remote tarballs, a routine install runs untrusted code immediately.
3. **Slow JavaScript-hosted tooling and fragmented editor setup:** Installing ESLint, Prettier, and framework plugin trees into every workspace bloats lockfiles, turns pre-commit formatting hooks into multi-second bottlenecks, and leaves IDE save behavior inconsistent across `.js`, `.jsx`, `.ts`, `.tsx`, `.css`, and `.jsonc`.
4. **Dual runtime pinning and two-document lockfile surprises:** With Corepack unbundled starting in Node 25 ([`nodejs/Release` README](https://github.com/nodejs/Release/blob/main/README.md)), duplicating package manager pins across `package.json` and system tool managers invites version skew and pushes `pnpm` 12 into its multi-document lockfile layout unnecessarily.

## Architecture and Lifecycle Overview

The `node` block is modeled as an **internal foundation block** (`internal = true`): contributors never select it directly, and it stays absent from pure core, Python, or Rust repositories. Whenever any feature block that ships JavaScript or TypeScript code turns on — `wasm`, `web`, `contract`, or `desktop` — composition activates one shared workspace root automatically:

```mermaid
flowchart LR
    feats["Feature Blocks wasm web contract desktop"] --> ws["Root pnpm-workspace.yaml and Catalog"]
    pins["mise node.toml Active LTS and pnpm"] --> setup["node:setup Frozen Lockfile Install"]
    ws --> setup
    cfg["oxlintrc.json and Core oxfmtrc.json"] --> checks["node:lint and node:format AST Checks"]
    pins --> checks
    checks --> gate["Stage 1 bullfrog node-quality CI"]
    setup --> gate
    gate --> rel["OIDC npm publish with Provenance"]
```

Each layer separates concerns cleanly between package management, static analysis, supply-chain containment, and release automation:

| Layer | Key Files & Tasks | Design Responsibility |
| :--- | :--- | :--- |
| **Internal Root Composition** | `blocks/node/block.toml`, `pnpm-workspace.yaml`, root `package.json` | Activates automatically behind JavaScript feature blocks and yields the root manifest to the web block whenever the web app owns the repository root. |
| **Centralized `catalog:` & Pruning** | `pnpm-workspace.yaml`, member `package.json` manifests | Pins exact package versions once under `catalog:`, requires `"catalog:"` or `"workspace:*"` in members, rejects non-catalog adds (`catalogMode: strict`), and prunes unused keys (`catalogPrune: true`). |
| **Supply Chain & Access Guardrails** | `pnpm-workspace.yaml`, `.npmrc`, `.config/agents.toml`, `.github/CODEOWNERS` | Enforces 7-day release age cooldowns, blocked build scripts, non-downgrade provenance verification, disabled git/remote/file `npm` installs, and maintainer-protected ownership over manifest files. |
| **Native Rust Oxc Quality** | `.config/oxlintrc.json`, `.config/oxfmtrc.json`, `node:format`, `node:lint`, `.vscode/` | Runs standalone `oxfmt` (`core` pin) and `oxlint` (`node` pin) with sub-second execution before `node_modules` exists, aligned with VS Code and Dev Container save actions. |
| **Runtime Pinning & CI / Release** | `.config/mise/conf.d/node.toml`, `node:setup`, `node:security`, `node-quality`, `release.yml` | Uses `mise` as sole runtime pin, sorts `node_lts` descending for WebAssembly compatibility matrices, checks runtime licenses via JSON output, and publishes packages via keyless OIDC provenance. |

## Core Design Pillars

### 1. Internal Root Workspace and Strict Catalogs

Treating the workspace root as an internal dependency block eliminates two common monorepo failure modes: configuring Node twice and fracturing `node_modules`. Because the root stays inactive until a feature block declares `requires = ["node"]`, Python or Rust repositories incur zero JavaScript files, workflows, or lockfile noise.

- **Single root ownership rule:** When an API, Rust workspace, or polyglot stack sits at the root, the `node` block generates a private root `package.json` (`"private": true`, `"type": "module"`, `"engines": {"node": ">=<oldest_lts>"}`) solely to anchor `pnpm-workspace.yaml` and `pnpm-lock.yaml`. When the web application sits directly at the repository root, the root `package.json` yields cleanly to the web package's own manifest so two owners never collide on one path.
- **Exact `catalog:` pins enforced at install time:** Rather than allowing `"^1.2.3"` ranges inside individual `crates/wasm`, `apps/web`, `packages/client`, `apps/desktop`, or `examples/*` manifests, every third-party package resolves through `"catalog:"` against exact `X.Y.Z` versions in `pnpm-workspace.yaml` (internal packages link via `"workspace:*"`). Setting `catalogMode: strict` and `catalogPrune: true` turns repository tests into local guardrails: `pnpm add` refuses to write uncataloged semver strings into subpackages and cleans up retired entries automatically.
- **Zero root JavaScript dev-tooling bloat:** Because formatting and linting run from native binaries managed by `mise`, the root workspace carries zero `eslint` or `prettier` plugins in `package.json`. Test runners (`vitest`, `playwright`), compilers (`typescript`), and framework toolkits remain scoped inside `catalog:` for the workspaces that execute them.

### 2. Defense-in-Depth Supply Chain and Runtime Licensing

Modern JavaScript attacks exploit both package-manager defaults and configuration files that bypass lockfiles. Setting controls in the right file for each tool keeps protection effective across both [`pnpm` `.npmrc` restrictions](https://pnpm.io/npmrc) and fallback `npm` invocations:

- **Workspace-level `pnpm` 12 containment:** Five complementary settings in `pnpm-workspace.yaml` form the outer containment ring, paired with [the dependency automation pipeline](../workflows/dependency-automation.md) so Renovate waits identically before proposing bumps:
  - `minimumReleaseAge: 10080` (7 days, paired with `minimumReleaseAgeExcludePrune: true`) outlasts the initial compromise detection window on npm before compromised tarballs are unpublished.
  - `strictDepBuilds: true` blocks every third-party `preinstall`/`install`/`postinstall` script unless explicitly listed in an allowlist.
  - `blockExoticSubdeps: true` forbids transitive dependencies from pulling git repositories, raw HTTP tarballs, or external filesystem paths.
  - `trustPolicy: no-downgrade` (paired with `trustPolicyIgnoreAfter: 10080` and `trustPolicyExcludePrune: true`) rejects updates whose registry trusted-publisher or provenance metadata regresses compared to prior releases, while tolerating older pre-provenance ecosystem packages.
- **Hardened `.npmrc` behind code-owner and agent guards:** `pnpm` 12 scopes project `.npmrc` to registry, auth, and TLS fields and blocks `${ENV_VAR}` expansion there following [`GHSA-3qhv-2rgh-x77r`](https://github.com/pnpm/pnpm/security/advisories/GHSA-3qhv-2rgh-x77r). Even so, contributors running Node 24 or Node 26 still invoke bundled `npm 11.x` CLI commands manually. Explicitly locking `allow-git=none`, `allow-remote=none`, and `allow-file=none` inside `.npmrc`, listing `.npmrc` in both `CODEOWNERS` and agent write-protection rules, and keeping auth tokens strictly outside repository config protects every contributor and automated PR.
- **Native multi-document safety in CI and release licensing:** Using `pnpm licenses list --prod --recursive --json` inside both CI (`node:security`, checking against an Apache-2.0 allowlist) and release assembly (`release:notices`, writing `THIRD_PARTY_LICENSES.txt`) avoids brittle custom YAML parsing of `pnpm-lock.yaml`, which breaks on [`pnpm` 12's two-document format](https://github.com/google/osv-scalibr/issues/2351).

### 3. Native Rust Oxc Gates and Editor Parity

Splitting JavaScript formatting and linting from `node_modules` gives local commits, coding agents, and CI jobs identical behavior in tens of milliseconds:

- **Shared `oxfmt` in core plus CSS coverage in `node:format`:** Because JSON, JSONC, and JSON5 files appear in every repository regardless of language, `aqua:oxc-project/oxc/oxfmt` and `.config/oxfmtrc.json` (`printWidth: 100`) live in the core stack. The `node:format` task extends the same binary and config across `.js`, `.mjs`, `.cjs`, `.jsx`, `.ts`, `.mts`, `.cts`, `.tsx`, and `.css` files (`--check` in CI and check loops, `--write` in editors and `prek` hooks) using Bash 3.2-safe file arrays.
- **Fast AST-only `oxlint` separated from TypeScript type-checking:** `node:lint` executes standalone `aqua:oxc-project/oxc/oxlint` against `.config/oxlintrc.json` with `--deny-warnings`, enabling `es2026` globals, core rule categories (`correctness`, `suspicious`, `perf`), plugins (`typescript`, `unicorn`, `oxc`, `import`, `promise`, `vitest`, plus React, JSX accessibility, and Next.js when `web` is enabled), Astro `<script>` inspection, and `settings.next.rootDir` when a Next.js app lives in a subfolder such as `apps/web/`. Keeping AST linting separate from `tsc --noEmit` and `astro check` leaves pre-commit hooks independent of OpenAPI codegen or Next type generation, while retaining TypeScript `6.0.3` in `catalog:` for tools that still require its JavaScript compiler API (`typedoc`, `@astrojs/check`).
- **Editor parity across local IDEs and Dev Containers:** Sharing `.config/oxfmtrc.json` and `.config/oxlintrc.json` with the `oxc.oxc-vscode` extension configures format-on-save across JavaScript, JSX, TypeScript, TSX, JSON, JSONC, and JSON5 alongside `"source.fixAll.oxc": "explicit"` code actions on save, matching the ergonomics of Ruff in Python repositories.
- **Known boundary on Astro template markup:** Testing `oxfmt 0.80.0` confirms native Rust CSS formatting works out of the box without installing packages, whereas formatting `.astro` component templates in `oxfmt` requires an external `@astrojs/compiler-rs` npm dependency and an existing `node_modules` tree. Keeping `.astro` scripts inside `node:lint` while keeping `.astro` out of `node:format` keeps quality checks pre-install and dependency-free.

### 4. Single-Source LTS Pinning, Zero-SaaS CI, and OIDC Releases

Toolchain resolution, pull-request matrices, and publishing follow one linear contract across laptops and GitHub Actions:

```text
.config/mise/conf.d/node.toml (Active LTS 26 + pnpm + npm + oxlint)
   │
   ├──▶ node:format --check  (runs pre-setup via aqua:oxfmt)
   ├──▶ node:lint            (runs pre-setup via aqua:oxlint)
   └──▶ pnpm_cache() ──▶ node:setup (--frozen-lockfile) ──▶ node:security (licenses JSON)
```

1. **One runtime pin authority in `mise`:** Pinning the Active LTS Node line (`26.x`), `pnpm`, `npm:npm`, and `oxlint` inside `.config/mise/conf.d/node.toml` (seed-once so Renovate updates it directly via `mise.lock` checksums) avoids dual-pin drift with `packageManager` or `devEngines` fields in `package.json`, skips Corepack entirely, and prevents unnecessary two-document lockfile churn.
2. **Order-independent `node_lts` matrices for published packages:** Applications run on the newest pinned LTS release, while publishable packages such as WebAssembly bindings support every configured line in `node_lts` (`"engines": {"node": ">=24"}`). Sorting `node_lts` descending guarantees pull requests always verify the newest Active LTS line even if configuration lists older lines first, while nightly and release-gate runs test the full LTS matrix.
3. **Minimal zero-SaaS CI and direct OIDC publishing:** Inside Stage 1 CI, `node-quality` runs under the open-source [`bullfrogsec/bullfrog`](https://github.com/bullfrogsec/bullfrog) egress firewall, completes `node:format --check` and `node:lint` immediately after `mise` installs four native tools, restores the read-only `pnpm` store on pull requests (saving only from `main` via `pnpm_cache()`), installs dependencies with `--frozen-lockfile`, and runs `node:security`. At release time, cache-free builds stamp tags, pack verified tarballs, generate SPDX attestations, and publish with keyless OIDC `npm publish --provenance` after environment approval.

## Trade-Offs and Alternatives

| Design Area | Chosen Approach | Alternatives | Rationale & Trade-Off |
| :--- | :--- | :--- | :--- |
| **Package manager & isolation** | `pnpm 12` + `catalogMode: strict` + `pnpm-workspace.yaml` policy | `npm 12` workspaces, `Yarn 4` Plug and Play, or `Bun` | `pnpm` combines isolated `node_modules`, exact `catalog:`, 7-day cooldowns, `strictDepBuilds`, and `trustPolicy: no-downgrade`; `npm` lacks catalogs and cooldowns, Plug and Play conflicts with Next.js/Playwright/TypeDoc without `nodeLinker`, and Bun introduces a second JS runtime alongside Node LTS. |
| **Formatting & linting** | `Oxc` (`aqua:oxfmt` + `aqua:oxlint`) via `mise` | `Biome 2.6` or `ESLint 10 + Prettier 3` | Oxc runs 50×–100× faster than ESLint ([`oxlint` docs](https://oxc.rs/docs/guide/usage/linter)) and ~30× faster than Prettier ([`oxfmt` docs](https://oxc.rs/docs/guide/usage/formatter)) with Prettier-compatible `printWidth: 100` and rich React/a11y/Next/Vitest plugins; sacrifices Prettier's Astro markup formatter to avoid JS/npm dependencies in pre-setup quality jobs. |
| **Type-aware lint timing** | Fast AST-only `node:lint`; types checked in `tsc` / `astro check` | `oxlint --type-aware` with Rust [`tsrs`](https://oxc.rs/blog/2026-11-17-faster-type-aware-linting-with-tsrs) or `tsgolint` | Keeps pre-commit hooks sub-second and avoids coupling lint to `next typegen`, `contract:gen`, and beta TS 7 APIs while `typedoc` and `@astrojs/check` rely on TS 6.0.3. |
| **Runtime version authority** | `mise` (`node.toml` + `mise.lock`) sole pin | `packageManager` or `devEngines.packageManager` + `pmOnFail` | Shares one cryptographic lockfile across Node, Python, Rust, and CLIs without Corepack; assumes contributors use `mise` rather than bare Node auto-downloading `pnpm`. |
| **Workspace task orchestration** | Unified root `mise` verbs (`node:*`, block verbs) | `Turborepo` or `pnpm -r` scripts | Gives human contributors and coding agents one command vocabulary across Rust, Python, OCI, Docs, and JS; projects with large multi-app JS build graphs can layer Turborepo caching beneath the same `mise` verbs. |

> [!WARNING]
> **When to Adapt These Defaults**
> Repositories shipping Astro apps that require automated `.astro` HTML template formatting, monorepos with dozens of TypeScript packages needing remote build caching (`Turborepo`), or projects ready to drop TypeDoc/Astro's TS 6 compiler dependency can opt into Prettier/Biome for templates, `oxlint --type-aware` with `tsrs`, or `catalogMode: prefer`. Likewise, if external contributors run without `mise` and expect `pnpm` to self-bootstrap cleanly, add `packageManager` to `package.json` alongside `pmOnFail: ignore` (or switch downstream lockfile parsers to multi-document YAML handling).

## Adopting Externally and Extending Internally

### Adopting Outside `markurtz/hello-agentic`

Any multi-package JavaScript or polyglot repository can adopt this workspace and security posture cleanly in three steps:

1. **Centralize dependencies and lock down `pnpm-workspace.yaml`:** Move shared versions into `catalog:`, switch member manifests to `"catalog:"` and `"workspace:*"`, and set `catalogMode: strict`, `catalogPrune: true`, `minimumReleaseAge: 10080`, `strictDepBuilds: true`, `blockExoticSubdeps: true`, and `trustPolicy: no-downgrade` (pairing `allow-git=none`, `allow-remote=none`, `allow-file=none` in a code-owner-protected `.npmrc`).
2. **Run standalone Oxc binaries before package installation:** Pin `oxfmt` and `oxlint` alongside Node and `pnpm` in `.config/mise/conf.d/`, share `.config/oxfmtrc.json` and `.config/oxlintrc.json` with your editor config (`source.fixAll.oxc`), and run format/lint checks in CI before restoring caches or running `pnpm install --frozen-lockfile`.
3. **Audit runtime licenses and publish with OIDC:** Replace static npm tokens with [npm Trusted Publishing](https://docs.npmjs.com/trusted-publishers) (`--provenance`), derive runtime license inventories from `pnpm licenses list --prod --recursive --json`, and key CI cache writes strictly to the default branch.

### Extending Internally in `markurtz/hello-agentic`

When adding a new JavaScript package or customizing the `node` workspace inside a generated repository:

- **Register new workspace members cleanly:** Add the package path to `packages:` in `pnpm-workspace.yaml`, place every external dependency version in `catalog:` (referenced as `"catalog:"`), and keep `minimumReleaseAgeExclude` / `allowBuilds` entries minimal and temporary when an exception is unavoidable.
- **Keep Oxc configuration and CI aligned:** Add framework plugins or path ignores in `.config/oxlintrc.json` / `.config/oxfmtrc.json`, verify `mise run node:format --check`, `mise run node:lint`, and `mise run node:security`, and test WebAssembly or multi-LTS packages against every configured line in `node_lts`.

## See Also

- [The `wasm` Block: `wasm-bindgen`, `wasm-opt`, and npm](./wasm.md)
- [The `python` Block: Packaging and Quality Gates](./python.md)
- [The `rust` Block: Workspaces, Policy, and Release Gates](./rust.md)
- [Blocks, Not Forks: Declarative Composition](../architecture/blocks-and-composition.md)
- [Core Quality Stack: Format, Lint, Links, and Prose](../tooling/quality-formatting-and-linting-stack.md)
- [End-to-End Supply-Chain Defense and SLSA](../tooling/supply-chain-defense-in-depth.md)
- [Licensing, REUSE 3.3, SPDX, and `NOTICE`](../tooling/licensing-reuse-and-notices.md)
- [The Staged CI Pipeline and PR Gate](../workflows/ci-pipeline-and-pr-checks.md)
- [Dependency Automation, Cooldowns, and Update Pipelines](../workflows/dependency-automation.md)
- [Release Engineering and Trusted Publishing](../workflows/release-workflows.md)
