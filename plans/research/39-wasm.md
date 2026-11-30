<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T39` — The `wasm` Block: `wasm-bindgen`, `wasm-opt` & npm

- **Task ID:** `T39` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/blocks/wasm.md`
- **Priority / Scope:** `P4` · `Blk` *(Block-Rendered Only — not active at root)*
- **Current Stage:** `Reconcile` *(Stages A and B complete; awaiting maintainer sign-off before Stage C/D)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** Pending

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

Publishing a Rust library to npm as WebAssembly involves two distinct ecosystems with incompatible tooling assumptions: Rust's `cargo` workspace manages compilation to `wasm32-unknown-unknown`, while JavaScript's `pnpm`/npm workspace manages TypeScript declarations, browser tests, and registry distribution. Mature Rust-to-Wasm repositories converge on five core practices:

- **Dual workspace ownership with explicit build boundaries:** The Rust crate sets `crate-type = ["cdylib", "rlib"]` (building both a `.wasm` binary and a linkable `rlib` for native/workspace tests and `clippy`) and `publish = false` so it never publishes to crates.io, while a co-located `package.json` exposes a scoped ESM npm package (`"type": "module"`, `"sideEffects": false`, explicit `"exports"` and `"files"` allowlists, and committed `LICENSE`/`NOTICE` copies for redistribution).
- **Strict lockstep between `wasm-bindgen` crate, companion crates, and CLI:** `wasm-bindgen`'s [`SCHEMA_VERSION`](https://raw.githubusercontent.com/wasm-bindgen/wasm-bindgen/main/crates/shared/src/lib.rs) requires an exact version match between the `wasm-bindgen` macro crate in `Cargo.lock` and the `wasm-bindgen` CLI binary; furthermore, companion monorepo crates (`wasm-bindgen-test`, `js-sys`, `wasm-bindgen-futures`, `web-sys`) pin `wasm-bindgen = "=X.Y.Z"` in their own manifests. All of them must be pinned and upgraded together in one pull request.
- **Deterministic, pinned `wasm-opt` post-processing with explicit Baseline target features:** Because Binaryen's `wasm-opt` defaults to `FeatureSet::Default = SignExt | MutableGlobals` ([`src/wasm-features.h`](https://raw.githubusercontent.com/WebAssembly/binaryen/main/src/wasm-features.h)) while modern `rustc` (`1.82.0+`) emits `multivalue`, `reference-types`, and `bulk-memory` instructions by default ([Rust `1.82.0` Release Notes](https://raw.githubusercontent.com/rust-lang/rust/master/RELEASES.md)), teams disable `wasm-pack`'s unpinned auto-download (`wasm-opt = false`) and run a pinned `wasm-opt` binary with explicit `--enable-*` flags, Wasm-focused Cargo size settings (`opt-level = "s"`/`"z"`, LTO), and CI size budgets ([Rust/Wasm Code Size Guide](https://raw.githubusercontent.com/rustwasm/book/master/src/reference/code-size.md)).
- **Multi-runtime verification across Node, headless Chrome, and TypeScript declarations:** Unit tests run fast in Node via `wasm-bindgen-test`, real browser behavior is verified both at the Rust-Wasm boundary (`WASM_BINDGEN_USE_BROWSER=1` / headless Chrome) and at the built npm package boundary via [Vitest Browser Mode](https://raw.githubusercontent.com/vitest-dev/vitest/main/docs/guide/browser/index.md) (`@vitest/browser-playwright`), and generated `.d.ts` declarations + `package.json` `exports` are checked with `tsc --noEmit` (and optionally [`publint`](https://raw.githubusercontent.com/publint/publint/master/README.md)).
- **Tokenless OIDC Trusted Publishing paired with Staged Publishing:** Following the permanent revocation of npm classic tokens in late 2025 and the *Shai-Hulud* npm supply-chain compromises, npm best practice replaces long-lived `NPM_TOKEN` secrets with [npm Trusted Publishing](https://docs.npmjs.com/trusted-publishers) (OIDC, automatic provenance) restricted to `--allow-stage-publish` (`npm trust` / [`npm stage publish`](https://raw.githubusercontent.com/npm/cli/latest/docs/lib/content/commands/npm-stage.md)), requiring explicit human 2FA approval before any staged tarball goes public, alongside `allow-git=none` and strict install-script blocking.

### Authoritative Specifications, Standards & Frameworks

- **[W3C WebAssembly 3.0 & Evergreen Spec](https://webassembly.org/news/2025-09-17-wasm-3.0/) (2025-09-17):** Ratified Wasm 3.0 as the live evergreen standard (adding Memory64, multiple memories, WasmGC, and exception handling) atop the Wasm 2.0 baseline (SIMD, bulk memory, multiple return values, and reference types), all widely shipped in Baseline browsers.
- **[Rust `wasm32-unknown-unknown` Target Spec](https://raw.githubusercontent.com/rust-lang/rust/master/compiler/rustc_target/src/spec/targets/wasm32_unknown_unknown.rs) & [`base/wasm.rs`](https://raw.githubusercontent.com/rust-lang/rust/master/compiler/rustc_target/src/spec/base/wasm.rs) (`rustc 1.100.0`, 2026-11-12; MSRV `1.98.0`, 2026-08-20):** Tier-2 `std` target using `rust-lld` with `--no-entry`, `--stack-first`, a 1 MB default stack (`-z stack-size=1048576`), and `panic = "abort"` by default. Rust `1.82.0` (2024-10-17) enabled `multivalue` and `reference-types` by default; Rust `1.87.0` (2025-05-15) updated LLVM to 20; Rust `1.89.0` (2025-08-07) switched `extern "C"` on `wasm32-unknown-unknown` to the standards-compliant C ABI.
- **[`wasm-bindgen` (`v0.2.130`, 2026-10-30)](https://github.com/wasm-bindgen/wasm-bindgen/releases/tag/0.2.130):** Maintained under the dedicated `wasm-bindgen` GitHub organization after the `rustwasm` org archival announced on [2025-07-21](https://blog.rust-lang.org/inside-rust/2025/07/21/sunsetting-the-rustwasm-github-org/) and completed in September 2025. Defines seven `--target` outputs (`bundler`, `web`, `nodejs`, `deno`, `no-modules`, `experimental-nodejs-module`, and `module` for [TC39 source-phase imports](https://raw.githubusercontent.com/wasm-bindgen/wasm-bindgen/main/guide/src/reference/deployment.md)), enforces exact `SCHEMA_VERSION` equality between crate and CLI ([`wit/mod.rs`](https://raw.githubusercontent.com/wasm-bindgen/wasm-bindgen/main/crates/cli-support/src/wit/mod.rs)), deprecates passing `InitInput` directly to `init()` in favor of `init({ module_or_path })` ([`js/mod.rs`](https://raw.githubusercontent.com/wasm-bindgen/wasm-bindgen/main/crates/cli-support/src/js/mod.rs)), and ships `wasm-bindgen-test` (`WASM_BINDGEN_USE_BROWSER=1` for headless browser tests, [browsers guide](https://raw.githubusercontent.com/wasm-bindgen/wasm-bindgen/main/guide/src/wasm-bindgen-test/browsers.md)).
- **[`wasm-pack` (`v0.15.1`, 2026-10-30)](https://github.com/wasm-bindgen/wasm-pack/releases/tag/v0.15.1):** Maintained alongside `wasm-bindgen` under `wasm-bindgen/wasm-pack`. Orchestrates `cargo build` + `wasm-bindgen` + `wasm-opt` + packaging, with `--no-pack`, `--mode no-install`, `--profile`, `--no-gitignore`, `--panic-unwind`, `wasm64-unknown-unknown` support, and `[package.metadata.wasm-pack.profile.<name>] wasm-opt = false` ([`manifest/mod.rs`](https://raw.githubusercontent.com/wasm-bindgen/wasm-pack/master/src/manifest/mod.rs), [`command/build.rs`](https://raw.githubusercontent.com/wasm-bindgen/wasm-pack/master/src/command/build.rs)).
- **[Binaryen `wasm-opt` (`version_133`, 2026-09-21)](https://github.com/WebAssembly/binaryen/releases/tag/version_133):** Optimizes `.wasm` bytecode (`-Oz` for size, `-Os` for balanced size/speed, plus `--constraint-analysis` in `-O3`/`-Os`+ as of `version_133`). Defaults to `FeatureSet::Default = SignExt | MutableGlobals` ([`src/wasm-features.h`](https://raw.githubusercontent.com/WebAssembly/binaryen/main/src/wasm-features.h)), requiring explicit `--enable-*` flags for `bulk-memory`, `nontrapping-float-to-int`, `reference-types`, and `multivalue`.
- **[npm Trusted Publishing & Staged Publishing (`npm 12.2.3`, 2026-11-11)](https://raw.githubusercontent.com/npm/cli/latest/CHANGELOG.md):** `npm@11.5.1` (2025-07-24) introduced OIDC Trusted Publishing with automatic provenance; `npm@11.15.0+` added `npm stage publish` and `npm trust --allow-stage-publish` ([`npm-stage.md`](https://raw.githubusercontent.com/npm/cli/latest/docs/lib/content/commands/npm-stage.md), [`npm-trust.md`](https://raw.githubusercontent.com/npm/cli/latest/docs/lib/content/commands/npm-trust.md)) so CI can stage tarballs tokenlessly while human 2FA approval gates publication; `npm@12.0.0+` made `allow-git=none` and default-deny install scripts the CLI defaults.
- **[Vitest Browser Mode (`5.1.1`, 2026-11-18)](https://github.com/vitest-dev/vitest/releases/tag/v5.1.1) & [Playwright (`1.65.1`, 2026-11-13)](https://github.com/microsoft/playwright/releases/tag/v1.65.1):** Runs JavaScript/TypeScript package tests in real headless Chromium via CDP rather than `jsdom` mocks ([Vitest Browser Mode Guide](https://raw.githubusercontent.com/vitest-dev/vitest/main/docs/guide/browser/index.md)).
- **[Renovate `mise` Manager (`lib/modules/manager/mise`)](https://raw.githubusercontent.com/renovatebot/renovate/main/lib/modules/manager/mise/extract.ts):** Parses `mise` tool pins (`depName = "github:<owner>/<repo>"` for `github:` backends in [`backends.ts`](https://raw.githubusercontent.com/renovatebot/renovate/main/lib/modules/manager/mise/backends.ts)) against `github-releases`.

#### Current State of `wasm` Block Tooling (`2026-11-24`)

| Tool / Crate / Package | Repo Pin | Latest Verified (`2026-11-24`) | Release Date | Deprecations / Alignment Notes |
| :--- | :--- | :--- | :--- | :--- |
| **`wasm-pack`** | `0.15.1` | `v0.15.1` | `2026-10-30` | Active under `wasm-bindgen/wasm-pack` (`rustwasm` org archived Sep 2025). |
| **`wasm-bindgen` (CLI & crate)** | `0.2.130` / `=0.2.130` | `0.2.130` | `2026-10-30` | Current. Exact `SCHEMA_VERSION` coupling between CLI and crate. |
| **`wasm-bindgen-test`** | `0.3.80` | `0.3.80` | `2026-10-30` | Current. Upstream `Cargo.toml` pins `wasm-bindgen = "=0.2.130"`. |
| **`js-sys`** | `0.3.107` | `0.3.107` | `2026-10-30` | Current. Upstream `Cargo.toml` pins `wasm-bindgen = "=0.2.130"`. |
| **`serde-wasm-bindgen`** | `0.6.5` | `0.6.5` | `2024-02-27` | Current. Officially preferred over deprecated JSON `serde-serialize` feature. |
| **`WebAssembly/binaryen` (`wasm-opt`)** | `version_133` | `version_133` | `2026-09-21` | Current. Fixes `CVE-2025-14956` (affected `<= 125`); adds `--constraint-analysis`. |
| **`vitest` & `@vitest/browser-playwright`** | `5.1.0` | `5.1.1` | `2026-11-18` | 1 patch behind (within Renovate's 3-day patch cooldown). |
| **`playwright`** | `1.65.1` | `1.65.1` | `2026-11-13` | Current. |
| **`npm` (`npm:npm`)** | `12.2.3` | `12.2.3` | `2026-11-11` *(registry `2026-11-18`)* | Current. Supports `npm stage publish` (`11.15.0+`) and `allow-git=none` default (`12.0.0+`). |
| **`pnpm`** | `12.21.0` | `12.23.0` | `2026-11-22` | 2 patches behind (within cooldown; shared with `node` block / `T40`). |
| **Rust (`RUST_STABLE` / `RUST_MSRV`)** | `1.100.0` / `1.98` | `1.100.0` | `2026-11-12` *(MSRV `2026-08-20`)* | Current. `wasm32-wasip3` promoted to Tier 2 in `1.100.0`. |

**Deprecated or superseded ecosystem patterns avoided:** `rustwasm` GitHub organization (archived Sep 2025), `wee_alloc` (`0.4.5`, `RUSTSEC-2022-0054`), `tsify-next` (`0.5.6`, superseded by revived [`tsify` `0.5.8`](https://crates.io/crates/tsify) on `2026-08-23`), positional `init(input)` calls (deprecated in generated `.d.ts` in favor of `init({ module_or_path })`), and npm classic tokens (revoked Dec 2025).

### Common Production Setups & Trade-Off Patterns

| Approach / Pattern | Strengths (Strongest Case For It) | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **`wasm-pack` (`--no-pack --mode no-install`) vs. raw `cargo` + `wasm-bindgen` + `wasm-opt`** | `wasm-pack` unifies `cargo` target invocation, `wasm-bindgen`, and `wasm-bindgen-test` WebDriver/Node orchestration behind one CLI; `--no-pack --mode no-install` + `wasm-opt = false` eliminates unpinned downloads and manifest overwrites. | Adds one extra CLI binary to pin; custom Cargo profiles or multi-target builds require explicit `--profile` or wrapping loops (why `biome` and `automerge` dropped it). | Single-target repos that value unified `wasm-pack test` + build ergonomics without hidden network downloads. |
| **Single `--target web` npm package vs. multi-target or per-target packages vs. `--target module`** | `--target web` outputs clean standard ESM (`index.js` + `index_bg.wasm`) that works natively in browsers and modern bundlers without bundler-specific plugins, and runs in Node via a 2-line `readFile(import.meta.resolve(...))` loader. | Requires Node callers to pass `.wasm` bytes to `init({ module_or_path })` instead of a bare `import` (unlike multi-target `automerge` or 3-package `ruff`/`biome`); `--target module` (source-phase imports) is still limited to Node 24+ and esbuild. | Libraries prioritizing one clean, minimal ESM artifact over multi-package publishing complexity. |
| **`wasm-bindgen` vs. WebAssembly Component Model (`wit-bindgen` + [`@bytecodealliance/jco` `1.42.0`](https://github.com/bytecodealliance/jco))** | Component Model + WIT provides a language-agnostic ABI across Rust, JS, Python, and Go and native WASI Preview 2/3 composability for server/edge runtimes (`wasmtime`). | Browsers do not execute components natively; `jco transpile` adds generated runtime/WASI shim weight and lacks direct `web-sys`/`js-sys` DOM ergonomics. | Edge/plugin/WASI-server components; `wasm-bindgen` remains superior for browser/npm Rust libraries. |
| **`wasm-bindgen` vs. `napi-rs` + `wasm32-wasip1` / `emnapi` (`oxc-project/oxc`)** | One N-API Rust codebase yields native C-speed Node addons *plus* a Wasm browser fallback via `@emnapi/runtime` and `@napi-rs/wasm-runtime`. | Ships WASI/POSIX shims and multi-platform native binaries; overkill when Node performance already comes from a native Python/CLI surface or pure Wasm is desired. | JS toolchain parsers/linters (`oxc`, `lightningcss`) needing native Node speed with browser fallback. |
| **Manual `typescript_custom_section` + `serde-wasm-bindgen` vs. [`tsify` `0.5.8`](https://raw.githubusercontent.com/madonoharu/tsify/main/README.md)** | `tsify` auto-derives `.d.ts` interfaces from Rust structs via `#[derive(Tsify)]`, preventing Rust/TS schema drift without hand-written `const` strings. | Adds proc-macro dependency weight and macro compile time; `tsify` defaults to `serde_json` unless the `js` feature is enabled. | Wasm bindings with many exported structs; manual `typescript_custom_section` fits tiny starter surfaces if validated by `tsc`. |
| **Pinned Binaryen `wasm-opt` CLI vs. [`wasm-opt` crate `0.133.0`](https://crates.io/crates/wasm-opt) (`brson/wasm-opt-rs`)** | Prebuilt `WebAssembly/binaryen` release downloads in seconds via `mise` without compiling C++ Binaryen from source via `cc`/`cmake`. | Requires passing explicit `--enable-*` feature flags matching `rustc`'s output. | Any CI/local setup without C++ build toolchains in Rust builds. |

#### Open-Source Repository Benchmarks (Read Directly from Live Files on `2026-11-24`)

Six actively maintained Rust/Wasm projects were inspected directly from their live manifests and CI/build files:

| Repository | Crate & Workspace Setup | Build / Opt Pipeline | Targets & npm Packaging | Testing & Validation |
| :--- | :--- | :--- | :--- | :--- |
| **[`astral-sh/ruff`](https://github.com/astral-sh/ruff)** (`crates/ruff_wasm/Cargo.toml`, `.github/workflows/build-wasm.yml`, `Cargo.toml`) | `crate-type = ["cdylib", "rlib"]`; `serde-wasm-bindgen` (`0.6.4`), optional `console_error_panic_hook` (default on), `wasm-bindgen` (`0.2.92`), `wasm-bindgen-test`. | Matrix runs `wasm-pack build --target <t>`, copies root `LICENSE` into `pkg/`, rewrites `package.json` name with `jaq`; defines `[profile.minimal-size]` (`opt-level = "z"`, `codegen-units = 1`). | 3 separate npm packages (`@astral-sh/ruff-wasm-{web,bundler,nodejs}`). | `wasm-bindgen-test` in `dev-dependencies`; `doctest = false`, `test = false` on lib. |
| **[`biomejs/biome`](https://github.com/biomejs/biome)** (`crates/biome_wasm/Cargo.toml`, `justfile`, `packages/@biomejs/wasm-web/package.json`) | `crate-type = ["cdylib", "rlib"]`, `publish = false`; `serde-wasm-bindgen` + `console_error_panic_hook` (default on, comment notes size cost). | Dropped `wasm-pack` for builds: `cargo build --release` -> `wasm-bindgen --no-demangle --typescript` -> `wasm-opt -Os -g`; comment warns to sync CLI & crate (`0.2.117`). | 3 npm packages (`@biomejs/wasm-{web,bundler,nodejs}`); `publishConfig.provenance = true`; `sideEffects: ["./snippets/*"]`. | Workspace Rust tests + JS package tests. |
| **[`automerge/automerge`](https://github.com/automerge/automerge)** (`rust/automerge-wasm/Cargo.toml`, `rust/automerge-wasm/package.json`) | `crate-type = ["cdylib", "rlib"]`; exact `wasm-bindgen = "= 0.2.127"`; `serde-wasm-bindgen`; commented-out `wee_alloc`. | Dropped `wasm-pack`: `wasm-bindgen --omit-default-module-path --weak-refs --typescript` across 4 targets; `wasm-opt -O4` step. | 1 npm package (`@automerge/automerge-wasm`) shipping 4 subdirs (`nodejs`, `bundler`, `deno`, `web`) under conditional `exports`. | `tsc --noEmit && mocha` in `package.json` `test` script + `wasm-bindgen-test`. |
| **[`swc-project/swc`](https://github.com/swc-project/swc)** (`bindings/binding_core_wasm/Cargo.toml`, `packages/wasm/package.json`) | `crate-type = ["cdylib"]` only (notes host-vs-wasm signature conflict on `rlib`); `serde-wasm-bindgen` + `wasm-bindgen` (`enable-interning`). | Sets `[package.metadata.wasm-pack.profile.release] wasm-opt = false`. | Monorepo npm package wrapping Wasm bindings. | `@rstest/core` JS test runner. |
| **[`oxc-project/oxc`](https://github.com/oxc-project/oxc)** (`napi/parser/package.json`, `napi/parser/vitest.config.browser.ts`) | Uses `napi-rs` instead of `wasm-bindgen`, targeting `wasm32-wasip1` and `wasm32-wasip1-threads` via `@emnapi/runtime`. | `napi build` + `rolldown` browser bundle + `postbuild: publint` package check. | Native N-API packages + browser/WASI Wasm fallback. | Vitest Node + **Vitest Browser Mode** (`@vitest/browser-playwright`, Chromium, COOP/COEP headers). |
| **[`y-crdt/y-crdt`](https://github.com/y-crdt/y-crdt)** (`ywasm/Cargo.toml`) | `crate-type = ["cdylib", "rlib"]`; `serde-wasm-bindgen`, optional `console_error_panic_hook` (default on with size warning), optional `wee_alloc` (`0.4.5`). | Standard Cargo + `wasm-bindgen` binding layout. | Single `ywasm` crate wrapping `yrs`. | Unit/integration tests on `yrs` + `ywasm`. |

### Failure Modes, Incidents & Empirical Evidence

- **Abandoned Wasm size allocator (`RUSTSEC-2022-0054` / `GHSA-rc23-xxgq-x27g`, reported `2022-05-11`):** [`wee_alloc`](https://raw.githubusercontent.com/rustsec/advisory-db/main/crates/wee_alloc/RUSTSEC-2022-0054.md) (`0.4.5`), once recommended by legacy Rust/Wasm tutorials to shave ~10 KB, is officially flagged unmaintained with unresolved memory leaks; RustSec advises using Rust's standard `wasm32` allocator (`dlmalloc`).
- **`rustwasm` governance collapse & maintenance limbo (`2025-07-21`):** The Rust project formally announced [sunsetting the `rustwasm` GitHub organization](https://blog.rust-lang.org/inside-rust/2025/07/21/sunsetting-the-rustwasm-github-org/) in July 2025 (archived Sep 2025) after ~5 years of working-group inactivity, migrating `wasm-bindgen` and `wasm-pack` to the `wasm-bindgen` organization so maintenance and prebuilt binaries (Apple Silicon, Windows ARM64) could resume.
- **`wasm-bindgen` `SCHEMA_VERSION` skew & companion crate coupling:** `wasm-bindgen` checks `their_schema_version == SCHEMA_VERSION` ([`wit/mod.rs`](https://raw.githubusercontent.com/wasm-bindgen/wasm-bindgen/main/crates/cli-support/src/wit/mod.rs)) and rejects any mismatch between the Rust crate and CLI; additionally, [`crates/test/Cargo.toml`](https://raw.githubusercontent.com/wasm-bindgen/wasm-bindgen/main/crates/test/Cargo.toml), [`crates/js-sys/Cargo.toml`](https://raw.githubusercontent.com/wasm-bindgen/wasm-bindgen/main/crates/js-sys/Cargo.toml), [`crates/futures/Cargo.toml`](https://raw.githubusercontent.com/wasm-bindgen/wasm-bindgen/main/crates/futures/Cargo.toml), and [`crates/web-sys/Cargo.toml`](https://raw.githubusercontent.com/wasm-bindgen/wasm-bindgen/main/crates/web-sys/Cargo.toml) all pin `wasm-bindgen = "=0.2.130"`. Updating any of them independently breaks Cargo resolution or fails `wasm-pack build`.
- **Rust `1.82.0+` target features vs. `wasm-opt` defaults:** When Rust `1.82.0` (`2024-10-17`) enabled `multivalue` and `reference-types` by default on `wasm32-unknown-unknown` ([Rust `RELEASES.md`](https://raw.githubusercontent.com/rust-lang/rust/master/RELEASES.md)), downstream `wasm-opt` invocations that did not pass `--enable-reference-types` / `--enable-multivalue` / `--enable-bulk-memory` / `--enable-nontrapping-float-to-int` failed to validate or optimize `rustc` output because Binaryen's [`FeatureSet::Default`](https://raw.githubusercontent.com/WebAssembly/binaryen/main/src/wasm-features.h) only enables `SignExt | MutableGlobals`.
- **Binaryen parser memory-safety bug (`CVE-2025-14956`, published `2025-12-19`):** [Binaryen `<= 125`](https://raw.githubusercontent.com/CVEProject/cvelistV5/main/cves/2025/14xxx/CVE-2025-14956.json) contained a heap-based buffer overflow in `WasmBinaryReader::readExport` (`src/wasm/wasm-binary.cpp`), reinforcing why `wasm-opt` must be pinned in `mise.lock` and patched via Renovate rather than left as an unversioned `wasm-pack` cache binary.
- **Browser Wasm vs. server-side Wasm runtime CVEs (`RUSTSEC-2026-0380` / `CVE-2026-115889`, `2026-10-19`):** Server-side Wasm hosts run untrusted bytecode directly inside custom JITs (e.g., Wasmtime's CVSS 9.9 Cranelift SSA overflow sandbox escape in [`RUSTSEC-2026-0380`](https://raw.githubusercontent.com/rustsec/advisory-db/main/crates/wasmtime/RUSTSEC-2026-0380.md)); by contrast, browser-targeted `wasm-bindgen` modules execute inside the host browser/Node V8 Wasm sandbox and carry supply-chain risk primarily through the npm publishing pipeline.
- **npm publishing compromises & credential elimination (2025–2026):** Supply-chain worms targeting maintainer npm tokens led npm to revoke all classic tokens (Dec 2025), standardize OIDC Trusted Publishing (`npm 11.5.1+`), ship **Staged Publishing** (`npm stage publish`, `npm 11.15.0+`), and make `allow-git=none` and default-deny install scripts the default in `npm 12.0.0` ([`npm/cli` CHANGELOG](https://raw.githubusercontent.com/npm/cli/latest/CHANGELOG.md)).
- **`chromedriver` / Chrome version drift in `wasm-bindgen-test`:** `wasm-pack test --headless --chrome` depends on a `chromedriver` binary matching the host Chrome major version; mismatches break local developer machines, motivating explicit `CHROMEDRIVER` overrides locally while failing hard when `CI=true` lacks WebDriver.

### What Changed in the Last 12 Months (Nov 2025 – Nov 2026)

1. **npm Staged Publishing & `npm 12` supply-chain hardening:** Classic tokens were permanently revoked in December 2025, `npm stage publish` + `npm trust --allow-stage-publish` launched to gate OIDC publishes behind human 2FA approval, and `npm 12.0.0` (2026) made `allow-git=none` and blocked dependency install scripts the defaults.
2. **Active post-`rustwasm` stewardship (`wasm-bindgen 0.2.130` & `wasm-pack 0.15.1`, `2026-10-30`):** After the September 2025 `rustwasm` archival, `wasm-bindgen` shipped `--target module` (source-phase imports), stabilized `Temporal` bindings, `SafeInteger<u64/i64>`, and Emscripten/JSPI exception handling; `wasm-pack 0.15.1` shipped prebuilt `wasm-bindgen` / `wasm-opt` support for Apple Silicon and Windows ARM64, `wasm64-unknown-unknown`, `--panic-unwind`, `--no-gitignore`, and `wasm-bindgen 0.2.94+` snippet `package.json` compatibility.
3. **Binaryen `version_133` (`2026-09-21`) & post-125 security fixes:** Added `--constraint-analysis` (auto in `-Os`/`-O3`), `--tail-call`, and patched `CVE-2025-14956`.
4. **`tsify` revival (`0.5.8`, `2026-08-23`):** Upstream `tsify` resumed maintenance and superseded the temporary `tsify-next` fork.
5. **Vitest `5.1.x` Browser Mode & Wasm 3.0 / `jco 1.42`:** `@vitest/browser-playwright` matured as a mainstream real-browser test harness for Wasm npm packages (used by `oxc-project/oxc`), while Wasm 3.0 (`2025-09-17`), Rust `wasm32-wasip3` Tier 2 (`1.100.0`, `2026-11-12`), and `@bytecodealliance/jco` `1.42.0` (`2026-11-13`) advanced Component Model JS tooling.

### Verified Primary Sources & General References

| Source / Spec | Type | Verified URL (Accessed `2026-11-24`) | Claim / Concept Supported |
| :--- | :--- | :--- | :--- |
| **W3C WebAssembly 3.0 Announcement** | Spec News | `https://webassembly.org/news/2025-09-17-wasm-3.0/` | Wasm 3.0 (`2025-09-17`) features & Wasm 2.0 baseline (`2022`). |
| **Rust `base/wasm.rs` Target Spec** | Compiler Source | `https://raw.githubusercontent.com/rust-lang/rust/master/compiler/rustc_target/src/spec/base/wasm.rs` | `rust-lld`, `--stack-first`, 1 MB stack, `panic=abort`, `--no-demangle`. |
| **Rust `wasm32_unknown_unknown.rs` Spec** | Compiler Source | `https://raw.githubusercontent.com/rust-lang/rust/master/compiler/rustc_target/src/spec/targets/wasm32_unknown_unknown.rs` | Tier-2 `std` target, `--no-entry`, 32-bit pointer layout. |
| **Rust `RELEASES.md` (`1.82.0`–`1.100.0`)** | Official Release Notes | `https://raw.githubusercontent.com/rust-lang/rust/master/RELEASES.md` | Rust `1.82.0` (`2024-10-17` `multivalue` + `reference-types`), `1.87.0` (`2025-05-15` LLVM 20), `1.89.0` (`2025-08-07` C ABI), `1.98.0` (`2026-08-20`), `1.100.0` (`2026-11-12`). |
| **Sunsetting the `rustwasm` GitHub Org** | Official Rust Blog | `https://blog.rust-lang.org/inside-rust/2025/07/21/sunsetting-the-rustwasm-github-org/` | `rustwasm` archival timeline (announced `2025-07-21`, Sep 2025) & `wasm-bindgen` transfer. |
| **`wasm-bindgen` `v0.2.130` Release & Changelog** | Official Release / Source | `https://github.com/wasm-bindgen/wasm-bindgen/releases/tag/0.2.130` | `0.2.130` (`2026-10-30`) features, `SCHEMA_VERSION` (`crates/shared/src/lib.rs`), `wit/mod.rs` check, `js/mod.rs` `init({ module_or_path })` deprecation. |
| **`wasm-bindgen` Companion Crate Manifests** | Upstream Cargo Manifests | `https://raw.githubusercontent.com/wasm-bindgen/wasm-bindgen/main/crates/test/Cargo.toml` | `wasm-bindgen-test` (`0.3.80`), `js-sys` (`0.3.107`), `wasm-bindgen-futures` (`0.4.80`), `web-sys` (`0.3.107`) all pin `wasm-bindgen = "=0.2.130"`. |
| **`wasm-bindgen` Deployment & Browser Test Docs** | Official Docs | `https://raw.githubusercontent.com/wasm-bindgen/wasm-bindgen/main/guide/src/reference/deployment.md` | Target modes (`web`, `bundler`, `nodejs`, `module`) & `WASM_BINDGEN_USE_BROWSER` (`browsers.md`, `optimize-size.md`). |
| **`wasm-pack` `v0.15.1` Release & Source** | Official Release / Source | `https://github.com/wasm-bindgen/wasm-pack/releases/tag/v0.15.1` | `0.15.1` (`2026-10-30`) features, `CHANGELOG.md`, `manifest/mod.rs`, `command/build.rs`, `wasm_opt.rs`. |
| **Binaryen `version_133` Release & `wasm-features.h`** | Official Release / Source | `https://github.com/WebAssembly/binaryen/releases/tag/version_133` | `version_133` (`2026-09-21`) `--constraint-analysis` & `--tail-call`; `FeatureSet::Default = SignExt \| MutableGlobals` (`src/wasm-features.h`). |
| **Rust/Wasm Book — Shrinking `.wasm` Code Size** | Official Reference | `https://raw.githubusercontent.com/rustwasm/book/master/src/reference/code-size.md` | `opt-level = "s"` vs `"z"`, `lto = true`, and `wasm-opt` 15–20% savings. |
| **npm CLI Docs (`npm-stage`, `npm-trust`, `CHANGELOG`)** | Official CLI Docs | `https://raw.githubusercontent.com/npm/cli/latest/CHANGELOG.md` | `11.5.1` OIDC (`2025-07-24`), `npm-stage.md`, `npm-trust.md` (`--allow-stage-publish`), `12.0.0` `allow-git=none`, `12.2.3` (`2026-11-11`). |
| **npm Trusted Publishers Docs & Registry Metadata** | Official Docs / Registry | `https://docs.npmjs.com/trusted-publishers` | OIDC Trusted Publishing requirements & registry timestamps (`npm 12.2.3`, `pnpm 12.23.0`, `vitest 5.1.1`, `playwright 1.65.1`, `jco 1.42.0`). |
| **Vitest Browser Mode Guide & `v5.1.1` Release** | Official Docs / Release | `https://raw.githubusercontent.com/vitest-dev/vitest/main/docs/guide/browser/index.md` | Playwright provider recommendation vs `preview`/`jsdom`; `v5.1.1` (`2026-11-18`), Playwright `v1.65.1` (`2026-11-13`). |
| **crates.io Metadata (`serde-wasm-bindgen`, `tsify`, `wasm-opt`)** | Registry API | `https://crates.io/api/v1/crates/tsify` | `serde-wasm-bindgen` `0.6.5` (`2024-02-27`), `tsify` `0.5.8` (`2026-08-23`), `tsify-next` `0.5.6`, `wasm-opt` `0.133.0` (`2026-11-21`). |
| **`RUSTSEC-2022-0054` (`wee_alloc`)** | Security Advisory | `https://raw.githubusercontent.com/rustsec/advisory-db/main/crates/wee_alloc/RUSTSEC-2022-0054.md` | `wee_alloc` unmaintained with memory leaks; use Rust default `wasm32` allocator. |
| **`CVE-2025-14956` (Binaryen `<= 125`)** | CVE Record (`cvelistV5`) | `https://raw.githubusercontent.com/CVEProject/cvelistV5/main/cves/2025/14xxx/CVE-2025-14956.json` | Published `2025-12-19`; heap-based buffer overflow in `WasmBinaryReader::readExport`. |
| **`RUSTSEC-2026-0380` (`wasmtime` / Cranelift)** | Security Advisory | `https://raw.githubusercontent.com/rustsec/advisory-db/main/crates/wasmtime/RUSTSEC-2026-0380.md` | `CVE-2026-115889` (`2026-10-19`) server-side JIT sandbox escape contrast. |
| **Renovate `mise` Manager Source** | Upstream Source | `https://raw.githubusercontent.com/renovatebot/renovate/main/lib/modules/manager/mise/extract.ts` | `github:` backend emits `depName = "github:<owner>/<repo>"` (`backends.ts`) for `matchDepNames`. |
| **OSS Benchmarks (`ruff`, `biome`, `automerge`, `swc`, `oxc`, `y-crdt`)** | Live Repository Files | `https://github.com/astral-sh/ruff` (`crates/ruff_wasm`, `.github/workflows/build-wasm.yml`), `https://github.com/biomejs/biome` (`crates/biome_wasm`, `justfile`), `https://github.com/automerge/automerge` (`rust/automerge-wasm`), `https://github.com/swc-project/swc` (`bindings/binding_core_wasm`), `https://github.com/oxc-project/oxc` (`napi/parser`), `https://github.com/y-crdt/y-crdt` (`ywasm`) | Live manifests, build pipelines, package targets, `publint`, and Vitest Browser Mode setups inspected `2026-11-24`. |

### Unverified Leads

- **GitHub REST API (`api.github.com/repos/.../releases/latest`) & NVD (`nvd.nist.gov/vuln/detail/CVE-2025-14956`):** Returned HTTP 403 from unauthenticated `curl`; exact tags, release dates, and CVE details were instead verified directly via `github.com/.../releases/latest` HTML, upstream `CHANGELOG.md` files, and the official `CVEProject/cvelistV5` JSON record. `CVE-2026-8257` and `CVE-2025-14957` appeared in search results for Binaryen but were not individually fetched from `cvelistV5`, so they are excluded from Stage A claims.
- **Client-side docs (`docs.npmjs.com/staged-publishing`) & GitHub Blog postmortems:** `docs.npmjs.com/staged-publishing` rendered client-side UI over `curl` without full body text, and the exact GitHub Blog URLs for the staged publishing GA announcement and *Shai-Hulud* incident postmortems were not directly fetched; staged publishing mechanics and npm 12 defaults were verified instead via official `npm/cli` documentation (`npm-stage.md`, `npm-trust.md`, `CHANGELOG.md`).
- **Exact `.wasm` byte delta for `[profile.wasm-release]` (`opt-level = "s"` vs. `"z"`):** Not benchmarked empirically in this read-only audit turn; left for Stage C verification if `G4` is approved.

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts

- **Block definition & tasks:** `blocks/wasm/block.toml` (L1–18), `blocks/wasm/tools.toml.jinja` (L1–12), `blocks/wasm/env.toml.jinja` (L1–5), `blocks/wasm/mise.toml.jinja` (L1–83), `blocks/wasm/ci/{quality,functional,build}.yml.jinja`
- **Sibling block plumbing:** `blocks/node/{tools,mise}.toml.jinja`, `blocks/rust/{tools,mise}.toml.jinja`, `blocks/web/{mise.toml,ci/build.yml}.jinja`
- **Template crate & npm package:** `template/{% if enabled_blocks | select('in', ['cli', 'python-ext', 'wasm']) | list %}crates{% endif %}/{% if 'wasm' in enabled_blocks %}wasm{% endif %}/{Cargo.toml,package.json,README.md,vitest.config.ts,src/lib.rs,tests/web.rs,tests/package.test.ts}.jinja`
- **Template workspace, config & skills:** `template/.config/mise/conf.d/{% if 'wasm' in enabled_blocks %}wasm.toml{% endif %}.jinja`, `template/{% if 'rust' in enabled_blocks %}Cargo.toml{% endif %}.jinja`, `template/{% if 'rust' in enabled_blocks %}rust-toolchain.toml{% endif %}.jinja`, `template/{% if 'rust' in enabled_blocks %}deny.toml{% endif %}.jinja`, `template/{% if 'node' in enabled_blocks %}pnpm-workspace.yaml{% endif %}.jinja`, `template/{% if 'node' in enabled_blocks %}.npmrc{% endif %}.jinja`, `template/.config/{% if 'node' in enabled_blocks %}oxlintrc.json{% endif %}.jinja`, `template/.config/mise/tasks/{% if 'node' in enabled_blocks %}node{% endif %}/{lint,format}.jinja`, `template/.agents/skills/{% if 'rust' in enabled_blocks %}rust{% endif %}/SKILL.md.jinja`
- **Workflows, release, repo generation & examples:** `template/.github/workflows/{release,main}.yml.jinja`, `template/.github/settings.toml.jinja`, `includes/ci.jinja`, `template/.config/mise/tasks/release/{build.jinja,{% if 'rust' in enabled_blocks %}stamp{% endif %}.jinja}`, `template/.config/mise/tasks/repo/gen.jinja`, `template/.config/mise/tasks/examples/_examples.py.jinja`, `template/examples/manifest.toml.jinja`, `template/examples/{% if example_surfaces['text-stats'] %}text-stats{% endif %}/{% if 'ts' in example_surfaces['text-stats'] %}ts{% endif %}/{main.ts,package.json}.jinja`, `copier.yml` (L239–297), `extensions/versions.py`
- **Tests & rendered snapshots:** `tests/integration/test_render_structure.py` (`TestWasmBlock`, L1426–1496), `tests/renders/test_render_verbs.py` (`TestWasmVerbs`, L656–703), `tests/snapshots/polyglot/{Cargo.toml,.config/mise/config.toml,pnpm-workspace.yaml,rust-toolchain.toml,.config/mise/conf.d/wasm.toml,.github/workflows/ci.yml,.github/renovate.json5,crates/wasm/*}`

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Dual workspace & manifest boundary** | `cdylib` + `rlib`, `publish = false` in Cargo; scoped ESM `package.json` with `files`, `exports`, `sideEffects: false`, `LICENSE` + `NOTICE`. | `crates/wasm/Cargo.toml.jinja:13,24` sets `publish = false`, `crate-type = ["cdylib", "rlib"]`; `package.json.jinja:14-22` sets `type: "module"`, `sideEffects: false`, explicit `files` + `exports`, and `repo:gen.jinja:207-223` copies root `LICENSE` + `NOTICE` into `crates/wasm/`. | **None** | Clean separation; `TestWasmVerbs.test_tarball_holds_only_the_package` (`test_render_verbs.py:684-702`) verifies zero `src/`/`tests/` leakage. |
| **Example runner build-cache check** | Skip rebuilding `.wasm` only when the actual built artifacts exist on disk. | `_examples.py.jinja:305` checks `(root / "crates/wasm/pkg/package.json").is_file()` before running `wasm:pkg`; however `wasm:pkg` passes `--no-pack` (`blocks/wasm/mise.toml.jinja:57`), so `pkg/package.json` is never created. | **Major (`G1`)** — cache check always misses | Fixing the path avoids redundant full release Wasm builds on every `mise run example text-stats` / `test-examples`. |
| **`wasm-bindgen` lockstep & Renovate grouping** | Pin `wasm-bindgen` crate = CLI and group `wasm-bindgen`, `wasm-bindgen-test`, `js-sys`, `wasm-bindgen-futures`, `web-sys`, and `github:wasm-bindgen/wasm-bindgen` in one PR (never auto-merged as dev-deps). | `Cargo.toml.jinja:90` pins `wasm-bindgen = "=0.2.130"`; `wasm:lint` (`blocks/wasm/mise.toml.jinja:14-19`) verifies CLI == `Cargo.lock` crate; **however** `wasm:lint` strips non-digits (`gsub(/[^0-9.]/, "")`), breaking pre-release tags (`G5`), and `repo/gen.jinja:406-414` Renovate `"wasm-bindgen"` group only lists `["wasm-bindgen", "github:wasm-bindgen/wasm-bindgen"]`, leaving `wasm-bindgen-test` (`0.3.80`) and `js-sys` (`0.3.107`) in the auto-merging `cargo development dependencies` group (`repo/gen.jinja:292-298`). | **Major (`G2`)**, **Minor (`G5`)** | Grouping all 5 monorepo crates + CLI with `automerge: false` stops broken Renovate dev-dep PRs on every `wasm-bindgen` release. |
| **TypeScript declaration & `package.json` checks** | Validate generated `.d.ts` + hand-written TS tests with `tsc --noEmit` (and optionally `publint` for npm `exports`/`types`/`files`). | `oxlint` lints `crates/wasm/**/*.ts` (`blocks/node/ci/quality.yml.jinja:8`), ignoring `pkg/` (`.config/oxlintrc.json.jinja:17`). Neither `blocks/wasm/mise.toml.jinja` nor `crates/wasm/` has a `tsconfig.json` or `tsc --noEmit` check, and `pnpm-workspace.yaml.jinja:68-70` omits `typescript` from the catalog when `wasm` is enabled without `web`/`contract`. | **Moderate (`G3`)** | Adding `tsc --noEmit` catches drift between `src/lib.rs.jinja`'s hand-written `typescript_custom_section` (`L19-32`) + `unchecked_return_type = "Stats"` (`L50`) and `tests/package.test.ts.jinja`. |
| **`wasm-opt` & Wasm size optimization** | Disable unpinned `wasm-pack` auto-downloads; run pinned `wasm-opt` with explicit Wasm 2.0/Baseline `--enable-*` flags, Wasm size Cargo profile (`opt-level = "s"`/`"z"`, `lto = true`), and size budgets. | `crates/wasm/Cargo.toml.jinja:41-42` sets `[package.metadata.wasm-pack.profile.release] wasm-opt = false`; `blocks/wasm/tools.toml.jinja:12` pins `binaryen = "version_133"`; `blocks/wasm/mise.toml.jinja:59-66` runs `wasm-opt -Oz` with all 6 Baseline `--enable-*` flags and enforces `WASM_SIZE_BUDGET` (`131072` bytes). However, `wasm:pkg` uses `[profile.release]` (`Cargo.toml.jinja:128-130`: default `opt-level = 3`, `lto = "thin"`) rather than a Wasm-specific size profile. | **Moderate (`G4`)** | A dedicated `[profile.wasm-release]` (`opt-level = "s"`/`"z"`, `lto = true`) shrinks `.wasm` size without slowing down `cli` or `python-ext` native builds. |
| **`wasm:build` tarball hygiene** | Clean `dist/*.tgz` before packing so glob checks only inspect the fresh tarball. | `blocks/wasm/mise.toml.jinja:74-82` runs `mkdir -p dist`, `pnpm --dir crates/wasm pack`, and loops `for tarball in dist/*.tgz` without removing old `.tgz` files first (unlike `python:build` in `.config/mise/config.toml`). | **Minor (`G5`)** | Removing stale `crates/wasm` `.tgz` globs before `pnpm pack` prevents false assertions locally. |
| **Deployment target & Node usage** | `--target web` single ESM package + `init({ module_or_path })` vs multi-target (`automerge`), 3-package (`ruff`/`biome`), or `--target module`. | `blocks/wasm/mise.toml.jinja:57` uses `--target web --out-dir pkg --out-name index --no-pack --mode no-install`; `crates/wasm/README.md.jinja:41` and `examples/text-stats/ts/main.ts.jinja:15-16` use the non-deprecated `init({ module_or_path: ... })` object form. | **Intentional (`G6`)** | Keeps package footprint 3–4× smaller than multi-target bundles; easy to revisit when `--target module` reaches browser Baseline. |
| **Serialization, allocator & panic defaults** | Use `serde-wasm-bindgen` (never `wee_alloc` `RUSTSEC-2022-0054`); keep panic formatting optional/off in size-constrained release binaries. | `Cargo.toml.jinja:95` uses `serde-wasm-bindgen = "0.6.5"`; `src/lib.rs.jinja:59` uses `serde_wasm_bindgen::to_value`; omits `wee_alloc` and `console_error_panic_hook`; `Cargo.toml.jinja:116` enforces `unsafe_code = "forbid"`. | **None / Intentional (`G8`)** | Zero-unsafe, minimal `.wasm` footprint; `console_error_panic_hook` can be added as an optional feature by downstream repos if needed. |
| **Runtime testing (Node + Browser)** | `wasm-bindgen-test` in Node LTS + real browser verification (`chromedriver` + Vitest Browser Mode with Playwright). | `blocks/wasm/ci/functional.yml.jinja:9-28` runs `wasm:test-unit` (`wasm-pack test --node --mode no-install`) across `node_lts`; `wasm-test-browser` (`L32-49`) runs `wasm:test-int` (`WASM_BINDGEN_USE_BROWSER=1 wasm-pack test --headless --chrome`, failing if `CI=true` lacks `chromedriver`, then `playwright install chromium` + `vitest run` via `@vitest/browser-playwright`). | **Intentional (`G9`)** | Dual coverage verifies both Rust-side Web API bindings and consumer-facing npm ESM loading in Chromium. |
| **Release stamping & npm OIDC Staged Publishing** | Tokenless OIDC Trusted Publishing with `--allow-stage-publish` (`npm stage publish`), `allow-git=none`, pre-release `next` dist-tag, SBOM + attestations. | `.npmrc.jinja:9` sets `allow-git=none`; `release/stamp.jinja:51-61` stamps `crates/wasm/package.json`; `release/build.jinja:22` adds `crates/wasm/package.json` to `GITVERSIONED__DIRTY_IGNORE`; `release.yml.jinja:356-403` runs `npm stage publish ./dist/*.tgz --access public --tag "$dist_tag"` using `[environments.npm]` (`settings.toml.jinja:121-127`, `id-token: write`, no `NPM_TOKEN`), `main` `latest` / `next` dist-tag, and `release:build` attests `./dist/*` + `SHA256SUMS` + SPDX 3.0 SBOMs. | **None (`G10`)** | Matches state-of-the-art 2026 npm supply-chain security; `provenance` is automatic on npm OIDC publishes. |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

In an ideal Rust-to-npm WebAssembly setup, a single Cargo+pnpm binding crate (`crates/wasm/`) compiles the core Rust library into a size-optimized, Baseline-compatible ESM `.wasm` package with strict CLI/crate/companion lockstep, passes Node LTS, headless Chromium, and `tsc --noEmit` verification, and ships via tokenless OIDC staged publishing (`npm stage publish`) gated by human 2FA approval.

- **Dual-workspace package boundary:** Use `crate-type = ["cdylib", "rlib"]` and `publish = false` in Cargo alongside a scoped ESM `package.json` (`"type": "module"`, `"sideEffects": false`, explicit `"files"`/`"exports"` allowlists, and committed `LICENSE`/`NOTICE` copies).
- **Monorepo-wide `wasm-bindgen` lockstep:** Enforce exact crate/CLI equality ([`SCHEMA_VERSION`](https://raw.githubusercontent.com/wasm-bindgen/wasm-bindgen/main/crates/shared/src/lib.rs)) in lint and group `wasm-bindgen` + `github:wasm-bindgen/wasm-bindgen` with all companion crates (`wasm-bindgen-test`, `js-sys`, `wasm-bindgen-futures`, `web-sys`, which pin `=X.Y.Z` per [`crates/test/Cargo.toml`](https://raw.githubusercontent.com/wasm-bindgen/wasm-bindgen/main/crates/test/Cargo.toml)) in Renovate with `automerge: false`.
- **Dedicated Wasm size profile plus pinned Baseline `wasm-opt`:** Compile Wasm with a dedicated `[profile.wasm-release]` (`opt-level = "s"`/`"z"`, `lto = true`, `codegen-units = 1`, per the [Rust/Wasm Code Size Guide](https://raw.githubusercontent.com/rustwasm/book/master/src/reference/code-size.md)), then run pinned Binaryen `wasm-opt -Oz` with explicit Baseline `--enable-*` flags (compensating for Binaryen's [`FeatureSet::Default = SignExt | MutableGlobals`](https://raw.githubusercontent.com/WebAssembly/binaryen/main/src/wasm-features.h)) and enforce a CI byte budget.
- **Deterministic, cache-accurate builds and tarballs:** Disable `wasm-pack` auto-downloads (`--mode no-install`, `wasm-opt = false`, `--no-pack`), clean stale `dist/*.tgz` before packing, and check the actual built artifact (`crates/wasm/pkg/index_bg.wasm`) before triggering example rebuilds.
- **Full consumer verification (Node, Chromium, and TypeScript types):** Run `wasm-bindgen-test` across supported Node LTS lines and headless Chrome ([browsers guide](https://raw.githubusercontent.com/wasm-bindgen/wasm-bindgen/main/guide/src/wasm-bindgen-test/browsers.md)), verify the built ESM package in Chromium with [Vitest Browser Mode](https://raw.githubusercontent.com/vitest-dev/vitest/main/docs/guide/browser/index.md), and validate generated `.d.ts` + TS tests via `tsc --noEmit` (as `automerge` does).
- **Tokenless staged npm publishing:** Stage the attested `dist/*.tgz` via OIDC [`npm stage publish`](https://raw.githubusercontent.com/npm/cli/latest/docs/lib/content/commands/npm-stage.md) (`--allow-stage-publish` only) with `allow-git=none` and human 2FA approval before public promotion.

#### 2. Directory & File Structure: Current vs. Ideal

*(Scope note: `wasm` is `Blk` — inactive at the generator root and rendered only when `'wasm' in enabled_blocks`, which requires `rust` and `node`, as in `size = polyglot`. `[environments.npm]` and the `release.yml` `npm` job render only when `'npm' in registries` and `npm_dry_run` is false.)*

**Current Repo Setup:**

```text
blocks/wasm/
├── block.toml                                    # requires=[rust,node], verbs=[lint,test-unit,test-int,build]
├── tools.toml.jinja                              # wasm-pack 0.15.1, wasm-bindgen 0.2.130, binaryen version_133
├── env.toml.jinja                                # WASM_SIZE_BUDGET="131072" comment (.config/mise/config.toml)
├── mise.toml.jinja                               # wasm:lint (digits-only awk), wasm:pkg ([profile.release]), wasm:build (no dist/*.tgz clean), wasm:test-int (no tsc)
└── ci/{quality,functional,build}.yml.jinja       # wasm-quality, wasm-test (Node LTS), wasm-test-browser, wasm-build
template/
├── .config/mise/conf.d/{% if 'wasm' %}wasm.toml{% endif %}.jinja
├── {% if 'rust' %}Cargo.toml{% endif %}.jinja    # [profile.release] only; wasm-bindgen = "=0.2.130"
├── {% if 'rust' %}rust-toolchain.toml{% endif %}.jinja
├── {% if 'node' %}pnpm-workspace.yaml{% endif %}.jinja   # typescript omitted when wasm lacks web/contract
├── {% if 'node' %}.npmrc{% endif %}.jinja        # allow-git=none
├── {% if enabled_blocks | select('in', ['cli', 'python-ext', 'wasm']) | list %}crates/{% if 'wasm' %}wasm/{% endif %}{% endif %}
│   ├── Cargo.toml.jinja                          # cdylib+rlib, publish=false, profile.release wasm-opt=false
│   ├── package.json.jinja                        # @scope/slug, ESM, files/exports allowlist
│   ├── README.md.jinja                           # browser + Node import.meta.resolve loader docs
│   ├── vitest.config.ts.jinja                    # @vitest/browser-playwright Chromium
│   ├── src/lib.rs.jinja                          # serde-wasm-bindgen + manual typescript_custom_section
│   └── tests/{web.rs,package.test.ts}.jinja      # (no tsconfig.json.jinja)
├── .config/mise/tasks/examples/_examples.py.jinja # checks missing crates/wasm/pkg/package.json
├── .config/mise/tasks/repo/gen.jinja             # Renovate "wasm-bindgen" group lists crate + CLI only
├── .config/mise/tasks/release/{build,stamp}.jinja # stamps crates/wasm/package.json; syft SBOM + SHA256SUMS
├── .github/{workflows/release.yml,settings.toml}.jinja   # OIDC npm stage publish + [environments.npm]
└── examples/text-stats/ts/{main.ts,package.json}.jinja
tests/
├── integration/test_render_structure.py          # TestWasmBlock (L1426+)
├── renders/test_render_verbs.py                  # TestWasmVerbs (L656+)
└── snapshots/polyglot/                           # committed render outputs
```

**Ideal Target Setup:**

```text
blocks/wasm/
├── block.toml                                    # [keep] ([question - Q1] if adding types verb)
├── tools.toml.jinja                              # [keep] (seed-once pins: wasm-pack, wasm-bindgen, binaryen)
├── env.toml.jinja                                # [keep]
├── mise.toml.jinja                               # [change - G3, G4, G5] (--profile wasm-release, tsc --noEmit in wasm:test-int, clean dist/*.tgz, awk -F'"'; [question - Q2] optional publint)
└── ci/{quality,functional,build}.yml.jinja       # [keep] ([question - Q1] only if adding standalone wasm:types job)
template/
├── .config/mise/conf.d/{% if 'wasm' %}wasm.toml{% endif %}.jinja   # [keep]
├── {% if 'rust' %}Cargo.toml{% endif %}.jinja    # [change - G4] (add [profile.wasm-release]; [question - Q3] opt-level "s" vs "z")
├── {% if 'rust' %}rust-toolchain.toml{% endif %}.jinja             # [keep]
├── {% if 'node' %}pnpm-workspace.yaml{% endif %}.jinja             # [change - G3] (include typescript in catalog when 'wasm' enabled; [question - Q2] optional publint)
├── {% if 'node' %}.npmrc{% endif %}.jinja        # [keep]
├── {% if enabled_blocks | select('in', ['cli', 'python-ext', 'wasm']) | list %}crates/{% if 'wasm' %}wasm/{% endif %}{% endif %}
│   ├── Cargo.toml.jinja                          # [change - G4] (add [package.metadata.wasm-pack.profile.wasm-release] wasm-opt = false)
│   ├── tsconfig.json.jinja                       # [add - G3] (strict: true, noEmit: true over pkg/index.d.ts + tests/*.ts)
│   ├── package.json.jinja                        # [keep] ([question - Q2] optional publint; [question - Q4] single --target web)
│   ├── README.md.jinja                           # [keep]
│   ├── vitest.config.ts.jinja                    # [keep]
│   ├── src/lib.rs.jinja                          # [keep] ([question - Q4] keep manual typescript_custom_section vs tsify)
│   └── tests/{web.rs,package.test.ts}.jinja      # [keep]
├── .config/mise/tasks/examples/_examples.py.jinja # [change - G1] (check crates/wasm/pkg/index_bg.wasm)
├── .config/mise/tasks/repo/gen.jinja             # [change - G2] (group all 5 wasm-bindgen crates + mise CLI, automerge: false)
├── .config/mise/tasks/release/{build,stamp}.jinja # [keep]
├── .github/{workflows/release.yml,settings.toml}.jinja             # [keep]
└── examples/text-stats/ts/{main.ts,package.json}.jinja             # [keep]
tests/
├── integration/test_render_structure.py          # [change - G2, G3, G4] (assert Renovate group, tsconfig, wasm-release profile)
├── renders/test_render_verbs.py                  # [change - G3, G5] (verify tsc check and stale dist cleanup)
└── snapshots/polyglot/                           # [change - G1, G2, G3, G4, G5] (plus _examples.py & repo/gen in minimal/general/python)
```

#### 3. Architecture & Execution Flows: Current vs. Ideal

**Flow A — Local & CI Build, Typecheck, Test, and Example Loop:**

*Current (As-Is):*

```mermaid
flowchart LR
    src["crates/wasm Rust and TS source"] --> lint["wasm:lint clippy and digits-only lock check G5"]
    src --> unit["wasm:test-unit Node wasm-bindgen-test"]
    src --> pkg["wasm:pkg release profile and wasm-opt -Oz G4"]
    pkg --> chrome["wasm:test-int ChromeDriver and Vitest without tsc G3"]
    pkg --> build["wasm:build pnpm pack without cleaning dist tgz G5"]
    src --> ex["examples ts runner checks missing pkg/package.json G1"]
    ex --> pkg
```

*Ideal (Target):*

```mermaid
flowchart LR
    src["crates/wasm Rust and TS source"] --> lint["wasm:lint clippy and quoted semver lock check G5"]
    src --> unit["wasm:test-unit Node LTS wasm-bindgen-test"]
    src --> pkg["wasm:pkg wasm-release profile and wasm-opt -Oz G4"]
    pkg --> tsc["wasm:test-int tsc --noEmit on pkg d.ts and tests G3"]
    tsc --> browser["wasm:test-int ChromeDriver and Vitest Chromium"]
    pkg --> build["wasm:build clean dist tgz then pnpm pack G5"]
    pkg --> ex["examples ts runner reuses pkg/index_bg.wasm G1"]
```

**Flow B — Dependency Lockstep & Staged npm Release Flow:**

*Current (As-Is):*

```mermaid
flowchart LR
    cargo["Cargo.toml exact wasm-bindgen pin"] --> ren1["Renovate wasm-bindgen group crate and CLI only G2"]
    devdeps["Cargo.toml wasm-bindgen-test and js-sys"] --> ren2["Renovate auto-merge dev-deps group breaks lock G2"]
    tag["Release tag v*"] --> stamp["release:stamp writes Cargo.toml and package.json"]
    stamp --> rbuild["release:build runs wasm:build SBOM and attest"]
    rbuild --> stage["release.yml OIDC npm stage publish"]
    stage --> approve["Maintainer 2FA approval on npmjs.com"]
```

*Ideal (Target):*

```mermaid
flowchart LR
    family["Cargo.toml all 5 wasm-bindgen crates and mise CLI"] --> ren["Renovate single wasm-bindgen group automerge off G2"]
    tag["Release tag v*"] --> stamp["release:stamp writes Cargo.toml and package.json"]
    stamp --> rbuild["release:build runs wasm:build SBOM and attest"]
    rbuild --> stage["release.yml OIDC npm stage publish"]
    stage --> approve["Maintainer 2FA approval on npmjs.com"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Ideal Action | Gap / Q |
| :--- | :--- | :--- | :--- | :--- |
| `blocks/wasm/block.toml` | `Block-fragment` (`blocks/wasm/`) | Drives `repo:gen` filters/CODEOWNERS/labels/ignores, `mise` verb fan-out, and `requires = ["rust", "node"]` | Keep *(add `"types"` to `verbs` only if `Q1` adds `wasm:types`)* | `Q1` (`D3.1`) |
| `blocks/wasm/tools.toml.jinja` -> `.config/mise/conf.d/wasm.toml` | `Block-fragment` -> `Seed-once` (`_skip_if_exists` in `copier.yml:20`) | **Flow B:** pins `wasm-pack 0.15.1`, `wasm-bindgen 0.2.130`, `binaryen version_133`; Renovate `mise` manager & `TestWasmBlock.test_bindgen_crate_and_cli_agree` | Keep | `G7`, `G10` (`D1.1`) |
| `blocks/wasm/env.toml.jinja` -> `.config/mise/config.toml` (`[env]`) | `Block-fragment` -> `Template-managed` | **Flow A:** documents `WASM_SIZE_BUDGET` (`131072` B); enforced by `TestWasmVerbs.test_build_fails_over_the_size_budget` | Keep | `—` |
| `blocks/wasm/mise.toml.jinja` -> `.config/mise/config.toml` (tasks) | `Block-fragment` -> `Template-managed` *(protected)* | **Flow A:** runs `wasm:{lint,test-unit,test-int,pkg,build}` locally & in CI | Change: `--profile wasm-release`, `tsc --noEmit` in `wasm:test-int`, clean `dist/*.tgz`, `awk -F'"'` lock parser *(optional `publint`)* | `G3`, `G4`, `G5`, `Q1`, `Q2` |
| `blocks/wasm/ci/{quality,functional,build}.yml.jinja` -> `.github/workflows/ci.yml` | `Block-fragment` -> `Template-managed` *(protected)* | **Flow A:** `wasm-quality`, `wasm-test` (`node_lts` matrix), `wasm-test-browser`, `wasm-build` (`npm publish --dry-run`) | Keep *(update only if `Q1` splits out `wasm:types`)* | `G9`, `Q1` (`D3.1`, `D3.3`) |
| `Cargo.toml` (`template/.../Cargo.toml.jinja`) | `Template-managed` | **Flows A & B:** workspace `wasm-bindgen = "=0.2.130"`, companion crates, release profiles | Change: add `[profile.wasm-release]` (`opt-level = "s"`/`"z"`, `lto = true`, `codegen-units = 1`) | `G4`, `Q3` (`D2.1`) |
| `rust-toolchain.toml` (`template/.../rust-toolchain.toml.jinja`) | `Template-managed` | **Flow A:** pins `RUST_STABLE` + `targets = ["wasm32-unknown-unknown"]`; checked by `TestWasmBlock` | Keep | `—` |
| `crates/wasm/Cargo.toml` (`template/.../wasm/Cargo.toml.jinja`) | `Template-managed` | **Flow A:** `cdylib`+`rlib`, `publish = false`, `wasm-opt = false` | Change: add `[package.metadata.wasm-pack.profile.wasm-release] wasm-opt = false` | `G4` (`D2.1`) |
| `crates/wasm/tsconfig.json` (`template/.../wasm/tsconfig.json.jinja`) | `Template-managed` | **Flow A:** strict TS config checking `pkg/index.d.ts` + `tests/package.test.ts` | Add new file | `G3`, `Q1` (`D3.1`) |
| `pnpm-workspace.yaml` (`template/.../pnpm-workspace.yaml.jinja`) | `Template-managed` | **Flows A & B:** workspace packages (`crates/wasm`, `examples/*/ts`), `vitest`/`playwright` catalog, 7d `minimumReleaseAge`, `strictDepBuilds: true` | Change: include `typescript` in catalog whenever `'wasm' in enabled_blocks` *(optional `publint`)* | `G3`, `Q2`, `G10` (`D3.1`, `D3.2`, `D4.2`) |
| `crates/wasm/{package.json,README.md,vitest.config.ts,src/lib.rs,tests/{web.rs,package.test.ts}}` | `Template-managed` | **Flow A:** scoped ESM package (`--target web`), `serde-wasm-bindgen` + `Stats` `.d.ts`, Node/Chrome & Vitest tests | Keep *(validated by `G3` `tsc --noEmit`)* | `G6`, `G8`, `Q4` (`D1.2`, `D1.3`) |
| `.npmrc` (`template/.../.npmrc.jinja`) | `Template-managed` | **Flow B:** enforces `allow-git=none` registry-only installs | Keep | `G10` (`S4`) |
| `.config/mise/tasks/examples/_examples.py` (`template/.config/mise/tasks/examples/_examples.py.jinja`) | `Template-managed` *(protected)* | **Flow A:** runs `examples/text-stats/ts` and skips `wasm:pkg` when already built | Change: check `crates/wasm/pkg/index_bg.wasm` instead of `pkg/package.json` | `G1` (`D2.3`) |
| `.config/mise/tasks/repo/gen` -> `.github/renovate.json5`, `crates/wasm/{LICENSE,NOTICE}`, `.github/{filters,labeler}.yml`, `CODEOWNERS`, `SECRETS.md`, `.gitignore` | `Template-managed` *(protected)* -> `Derived` (`repo:gen --check`) | **Flow B:** Renovate grouping & license redistribution copies | Change: expand `"wasm-bindgen"` Renovate group to all 5 crates + CLI with `automerge: false` | `G2` (`D4.1`) |
| `.config/mise/tasks/release/{stamp,build}` & `.github/{workflows/release.yml,settings.toml}` | `Template-managed` *(protected)* | **Flow B:** stamps `crates/wasm/package.json`, packs/attests `dist/*.tgz`, stages via OIDC `npm stage publish` in `[environments.npm]` | Keep | `G10` (`S4`) |
| `Cargo.lock`, `pnpm-lock.yaml`, `.config/mise/mise.lock` | `Project-owned` (seeded once by `copier.yml` `_tasks`, then Renovate) | **Flows A & B:** locked dependency & binary checksum resolution (`--locked`, `--frozen-lockfile`) | Keep | `G2`, `G5` |
| `crates/wasm/pkg/*` & `dist/*.tgz` | `Derived` (gitignored build outputs from `wasm:pkg` / `wasm:build`) | **Flows A & B:** ESM module + `.d.ts` + `.wasm` binary + npm tarball | Keep *(`G5` cleans stale `.tgz` before pack)* | `G1`, `G4`, `G5` |
| `copier.yml`, `extensions/{blocks,names,versions}.py`, `tests/{integration/test_render_structure.py,renders/test_render_verbs.py,snapshots/**}` | `Generator-only` | Enforces `npm_scope`, `node_lts`, `TestWasmBlock`, `TestWasmVerbs`, snapshot parity | Change: add `G1`–`G5` assertions & refresh snapshots | `G1`–`G5` |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Quick wins / low-risk alignments:** `G1` (`template/.config/mise/tasks/examples/_examples.py.jinja:305`) and `G5` (`blocks/wasm/mise.toml.jinja` stale `dist/*.tgz` cleanup and `awk -F'"'` lock parsing) are one-to-three-line fixes that eliminate wasted example rebuilds and local/pre-release edge failures with zero downstream disruption.
- **Structural / template changes:** `G2` (`template/.config/mise/tasks/repo/gen.jinja`), `G3` (`pnpm-workspace.yaml.jinja`, new `crates/wasm/tsconfig.json.jinja`, `blocks/wasm/mise.toml.jinja`), and `G4` (`Cargo.toml.jinja`, `crates/wasm/Cargo.toml.jinja`, `blocks/wasm/mise.toml.jinja`) edit template/block sources first, propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`, and add regression checks in `TestWasmBlock` and `TestWasmVerbs`.
- **Backwards compatibility & migration impact:** Existing rendered repositories adopt `G1`–`G5` cleanly on `copier update` + `mise run repo:gen` (plus `pnpm install` if `typescript` is newly added to a `wasm`-only repo without `web`/`contract`), with **no** `_migrations` script required in `copier.yml`. Because `.config/mise/conf.d/wasm.toml` is `_skip_if_exists` (`copier.yml:20`), existing repos keep their Renovate-managed tool pins intact. Document `[profile.wasm-release]` (`G4`) and `crates/wasm/tsconfig.json` (`G3`) in `CHANGELOG.md`.
- **Cross-topic dependencies & boundaries:** `T13` (`release-workflows.md`) owns `release.yml.jinja` and OIDC `npm stage publish`; `T14` (`renovate-and-dependency-automation.md`) owns `repo:gen`'s `.github/renovate.json5` rules (coordinate `G2`); `T29` (`testing-strategy-and-examples.md`) owns `_examples.py.jinja` (coordinate `G1`); `T36` (`rust.md`) owns root `Cargo.toml.jinja` and `[profile.release]` (coordinate `G4`'s `[profile.wasm-release]`); `T40` (`node.md`) owns `pnpm-workspace.yaml.jinja`, `.npmrc.jinja`, and `oxlint`/`oxfmt` (coordinate `G3`'s `typescript` catalog condition and optional `Q2` `publint`); `T41` (`web.md`) owns `apps/web/` and `e2e/serve.mjs` `.wasm` MIME handling.
- **What we intentionally keep as-is:** Single `--target web` ESM package (`G6`), `wasm-pack 0.15.1` with `--no-pack --mode no-install` and `wasm-opt = false` (`G7`), manual `typescript_custom_section` without `tsify`, `wee_alloc`, or `console_error_panic_hook` (`G8`), `wasm:test-int` Playwright install + local `chromedriver` skip (`G9`), bash 3.2 portability in `blocks/wasm/mise.toml.jinja`, and 4-tier ownership leaving `.config/mise/conf.d/wasm.toml` seed-once (`G10`).

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write the final `docs/concepts/` essay until the reconciliation decisions below are approved.

> [!NOTE]
> **Interactive Decision Package Mapping (`.renders/decision-39-wasm.html`):** All `G1`–`G10` gaps, `Q1`–`Q4` questions, and `S1`–`S6` settled invariants map 1:1 to interactive cards `D1.1` (`G7`), `D1.2` (`G6`), `D1.3` (`G8`), `D2.1` (`G4` / `Q3`), `D2.2` (`G5`), `D2.3` (`G1`), `D3.1` (`G3` / `Q1`), `D3.2` (`Q2`), `D3.3` (`G9`), `D4.1` (`G2`), and `D4.2` (`G10` + protected-path sign-off).

### Disposition per Gap

| Gap | Proposed Path Forward | Disposition | Supporting Stage A Source & Cost Analysis |
| :--- | :--- | :--- | :--- |
| **G1: Broken example runner `wasm:pkg` cache check (Flow A · `D2.3`)** | Change `(root / "crates/wasm/pkg/package.json").is_file()` in `template/.config/mise/tasks/examples/_examples.py.jinja:305` to check `(root / "crates/wasm/pkg/index_bg.wasm").is_file()` (and `index.js`). | `Adopt (Change System)` | **Source:** `wasm-pack` `--no-pack` (`command/build.rs:381`) never writes `pkg/package.json`. **Change cost:** 1 template file *(protected `.config/mise/**`)* + snapshot refresh across `general`, `minimal`, `python`, `polyglot` (`_examples.py`); no user migration. **Cost to leave:** Every `mise run example text-stats` / `test-examples` needlessly rebuilds the Wasm crate. |
| **G2: Incomplete Renovate `"wasm-bindgen"` group (Flow B · `D4.1`)** | In `template/.config/mise/tasks/repo/gen.jinja:406-414`, expand `matchDepNames` to `["wasm-bindgen", "wasm-bindgen-test", "wasm-bindgen-futures", "js-sys", "web-sys", "github:wasm-bindgen/wasm-bindgen"]` and set `"automerge": False`. | `Adopt (Change System)` | **Source:** `crates/shared/src/lib.rs` `SCHEMA_VERSION` + `crates/{test,js-sys,futures,web-sys}/Cargo.toml` all pin `wasm-bindgen = "=0.2.130"`. **Change cost:** 1 template file *(protected `.config/mise/**` -> `.github/renovate.json5`)* + unit/snapshot refresh; downstream repos pick up on `copier update` + `mise run repo:gen`. **Cost to leave:** Renovate's auto-merging `cargo development dependencies` PR breaks Cargo resolution on every `wasm-bindgen` release. |
| **G3: Missing `tsc --noEmit` check on `crates/wasm` `.d.ts` & TS tests (Flow A · `D3.1`, `D3.2`)** | Add `typescript` to `pnpm-workspace.yaml.jinja` catalog whenever `'wasm' in enabled_blocks`, add `crates/wasm/tsconfig.json.jinja` (`strict: true`, `noEmit: true`), and run `pnpm --dir crates/wasm exec tsc --noEmit` in `wasm:test-int` right after `mise run --quiet wasm:pkg` (see **Q1**; optional `publint` in **Q2**). | `Adopt (Change System)` | **Source:** `automerge-wasm/package.json` runs `tsc --noEmit` in `test`; `src/lib.rs.jinja:19-50` relies on unchecked `typescript_custom_section` + `unchecked_return_type`. **Change cost:** 3–4 template/block files *(protected `.config/mise/config.toml` via `blocks/wasm/mise.toml.jinja`)* + polyglot snapshot refresh; downstream repos add `tsconfig.json` on `copier update`. **Cost to leave:** Invalid `.d.ts` definitions or Rust/TS `Stats` mismatches can ship to npm undetected. |
| **G4: Shared speed `[profile.release]` instead of Wasm size profile (Flow A · `D2.1`)** | Add `[profile.wasm-release]` (`inherits = "release"`, `opt-level = "s"`, `lto = true`, `codegen-units = 1`) under `{% if 'wasm' in enabled_blocks %}` in `template/Cargo.toml.jinja`, `[package.metadata.wasm-pack.profile.wasm-release] wasm-opt = false` in `crates/wasm/Cargo.toml.jinja`, and `--profile wasm-release` to `wasm-pack build` in `blocks/wasm/mise.toml.jinja:57` (see **Q3**). | `Adopt (Change System)` | **Source:** Rust/Wasm Code Size Guide (`code-size.md`) & `astral-sh/ruff` (`[profile.minimal-size]`); `wasm-pack 0.15.1` supports `--profile` (`command/build.rs:175`). **Change cost:** 3 template/block files *(protected `.config/mise/config.toml` via `blocks/wasm/mise.toml.jinja`)* + polyglot snapshot refresh; zero breaking migration. **Cost to leave:** Ships larger `.wasm` binaries than necessary (`opt-level = 3`, `lto = "thin"`). |
| **G5: `wasm:build` stale tarball glob & `wasm:lint` pre-release parsing (Flow A · `D2.2`)** | In `blocks/wasm/mise.toml.jinja`, clean stale `dist/*.tgz` (scoped to `crates/wasm` tarball) before `pnpm pack` at L74, and parse `Cargo.lock` with `awk -F'"' '/^name = "wasm-bindgen"$/ { getline; print $2; exit }'` at L14. | `Adopt (Change System)` | **Source:** Matches `python:build` (`.config/mise/config.toml`) hygiene and avoids mangling SemVer pre-releases (`0.2.130-rc.1`). **Change cost:** 1 block file *(protected `.config/mise/config.toml`)* + polyglot snapshot refresh. **Cost to leave:** Stale local `.tgz` files break `wasm:build` / tarball test assertions; pre-release `wasm-bindgen` versions false-fail `wasm:lint`. |
| **G6: Single `--target web` package vs. multi-target / per-target / `--target module` (Flow A · `D1.2`)** | Keep `--target web` + documented `import.meta.resolve` Node loader; document trade-offs vs `ruff`/`biome`/`automerge` and `--target module` (see **Q4**). | `Keep (Document Rationale)` | **Source:** `wasm-bindgen` deployment guide (`deployment.md`). **Cost to leave:** Node consumers need 2 lines to load `index_bg.wasm`; avoids 3× npm packages or 4× duplicated `.wasm` payloads until TC39 Source Phase Imports hits browser Baseline. |
| **G7: `wasm-pack 0.15.1` wrapper vs. raw `cargo` + `wasm-bindgen` CLI (Flows A & B · `D1.1`)** | Keep `wasm-pack 0.15.1` (`--no-pack --mode no-install`, `wasm-opt = false`). | `Keep (Document Rationale)` | **Source:** `wasm-pack v0.15.1` active maintenance under `wasm-bindgen/wasm-pack` and unified `wasm-pack test` orchestration. **Cost to leave:** One extra pinned tool (`wasm-pack`), offset by simpler `mise` tasks. |
| **G8: Manual `typescript_custom_section` + minimal starter deps (no `tsify`, `wee_alloc`, or `console_error_panic_hook`) (Flow A · `D1.3`)** | Keep current starter dependency set; `G3` (`tsc --noEmit`) guards the demo `.d.ts` (see **Q4**). | `Keep (Document Rationale)` | **Source:** `RUSTSEC-2022-0054` (`wee_alloc`), `biome`/`y-crdt` size warnings on `console_error_panic_hook`. **Cost to leave:** Larger multi-struct bindings will want `tsify` (`0.5.8`) added manually; keeps starter Wasm binary tiny and audit-clean. |
| **G9: `wasm:test-int` `playwright install` call & `chromedriver` CI-strict / local-skip (Flow A · `D3.3`)** | Keep current `wasm:test-int` flow (`blocks/wasm/mise.toml.jinja:34-48`). | `Keep (Document Rationale)` | **Source:** Matches `web:test-e2e` (`blocks/web/mise.toml.jinja:78,85`); `wasm-pack` `browsers.md` WebDriver skew caveats. **Cost to leave:** ~1s cached check in CI; preserves out-of-the-box local DX. |
| **G10: Minor JS/pnpm patch lag (`vitest` `5.1.0` -> `5.1.1`) & implicit npm OIDC provenance (Flow B · `D4.2`)** | Keep as-is; let Renovate bump routine patches after cooldown and rely on npm OIDC automatic provenance. | `Keep (Document Rationale)` | **Source:** `npm/cli` `11.5.1+` automatic OIDC provenance + `pnpm-workspace.yaml` 7-day `minimumReleaseAge`. **Cost to leave:** None. |

### Planned Stage C System Changes *(Pending Maintainer Sign-Off)*

> [!WARNING]
> **Protected Paths (`.config/agents.toml`):** Implementing `G1`–`G5` touches templates that render maintainer-protected paths (`.config/mise/**`, `.github/renovate.json5`) and updates `tests/snapshots/**`. Maintainer sign-off below explicitly authorizes these source edits and the resulting `mise run self`, `mise run gen`, and `mise run snapshots` propagation.

- [ ] **G1 *(Flow A · `D2.3` · protected `.config/mise/**`)*:** Update `template/.config/mise/tasks/examples/_examples.py.jinja` L305 from `crates/wasm/pkg/package.json` to `crates/wasm/pkg/index_bg.wasm` (and `index.js`).
- [ ] **G2 *(Flow B · `D4.1` · protected `.config/mise/**` -> `.github/renovate.json5`)*:** Update `template/.config/mise/tasks/repo/gen.jinja` L406–414 `"wasm-bindgen"` packageRule to match `["wasm-bindgen", "wasm-bindgen-test", "wasm-bindgen-futures", "js-sys", "web-sys", "github:wasm-bindgen/wasm-bindgen"]` with `"automerge": False`, and add a regression assertion in `tests/unit/` or `tests/integration/test_render_structure.py`.
- [ ] **G3 *(Flow A · `D3.1`, `D3.2` · protected `.config/mise/config.toml` via `blocks/wasm/mise.toml.jinja` · Q1, Q2)*:** Include `typescript` in `template/{% if 'node' in enabled_blocks %}pnpm-workspace.yaml{% endif %}.jinja` catalog when `'wasm' in enabled_blocks`; add `template/{% if enabled_blocks | select('in', ['cli', 'python-ext', 'wasm']) | list %}crates{% endif %}/{% if 'wasm' in enabled_blocks %}wasm{% endif %}/tsconfig.json.jinja` (`strict: true`, `noEmit: true`); run `pnpm --dir crates/wasm exec tsc --noEmit` in `blocks/wasm/mise.toml.jinja` (`wasm:test-int`, or `wasm:types` per **Q1**); update `tests/integration/test_render_structure.py` (`TestWasmBlock`) and `tests/renders/test_render_verbs.py` (`TestWasmVerbs`).
- [ ] **G4 *(Flow A · `D2.1` · protected `.config/mise/config.toml` via `blocks/wasm/mise.toml.jinja` · Q3)*:** Add `[profile.wasm-release]` (`inherits = "release"`, `opt-level = "s"`, `lto = true`, `codegen-units = 1`) under `{% if 'wasm' in enabled_blocks %}` in `template/{% if 'rust' in enabled_blocks %}Cargo.toml{% endif %}.jinja`; add `[package.metadata.wasm-pack.profile.wasm-release] wasm-opt = false` in `template/{% if enabled_blocks | select('in', ['cli', 'python-ext', 'wasm']) | list %}crates{% endif %}/{% if 'wasm' in enabled_blocks %}wasm{% endif %}/Cargo.toml.jinja`; pass `--profile wasm-release` in `blocks/wasm/mise.toml.jinja` (`wasm:pkg`).
- [ ] **G5 *(Flow A · `D2.2` · protected `.config/mise/config.toml` via `blocks/wasm/mise.toml.jinja`)*:** Clear stale `dist/*.tgz` (scoped to `crates/wasm` tarball) before `pnpm pack` and use `awk -F'"'` for `Cargo.lock` `wasm-bindgen` version extraction in `blocks/wasm/mise.toml.jinja`.
- [ ] Propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`.
- [ ] Pass `mise run check`, `mise run self --check`, `mise run test-int`, and `mise run test-renders` (as applicable on macOS).

### Open Questions for Maintainer Review

1. **Q1 (`G3` placement · `D3.1` — `wasm:test-int` vs. `wasm:types` verb · Flow A · `blocks/wasm/mise.toml.jinja`, `blocks/wasm/block.toml`, `blocks/wasm/ci/`):** Should `tsc --noEmit` on `crates/wasm` run inside `wasm:test-int` right after `mise run --quiet wasm:pkg` (just as `automerge` runs `tsc --noEmit` inside `npm test`), or as a new `wasm:types` verb wired into `mise run types` and `mise run check`?
   - *Trade-off:* A `wasm:types` verb runs in `mise run check` / `types`, which would either force every `mise run check` to build a full release `.wasm` binary via `wasm:pkg` first or add a separate `wasm-quality` setup step in CI. Running `tsc --noEmit` inside `wasm:test-int` right after `wasm:pkg` keeps `mise run check` fast while still gating `wasm:test-int` and `wasm-test-browser` in CI.
   - *Recommendation:* Run `tsc --noEmit` inside `wasm:test-int` right after `mise run --quiet wasm:pkg` (`D3.1:A`).
2. **Q2 (`publint` in `wasm:build` · `D3.2` · Flow A · `blocks/wasm/mise.toml.jinja`, `pnpm-workspace.yaml.jinja`, `crates/wasm/package.json.jinja`):** Should `wasm:build` also run [`publint`](https://raw.githubusercontent.com/publint/publint/master/README.md) (as `oxc-project/oxc` does in `postbuild`) to validate `crates/wasm/package.json` `exports`/`types`/`files` against the built `pkg/`?
   - *Recommendation:* Optional — skip for now to keep the `pnpm` catalog lean (since `npm publish --dry-run` + `TestWasmVerbs.test_tarball_holds_only_the_package` already test the packed tarball), or approve adding `publint` to the catalog if you want cross-runtime `exports` validation (`D3.2:A`).
3. **Q3 (`G4` Cargo size `opt-level` · `D2.1` · Flow A · `template/.../Cargo.toml.jinja`):** Should `[profile.wasm-release]` use `opt-level = "s"` or `opt-level = "z"` (both with `lto = true`, `codegen-units = 1`, followed by `wasm-opt -Oz`)?
   - *Recommendation:* Approve `[profile.wasm-release]` with `opt-level = "s"` (or allow choosing the smaller of `"s"` vs. `"z"` measured empirically during Stage C on the rendered polyglot crate, per the Rust/Wasm Book) (`D2.1:A`).
4. **Q4 (`tsify` / multi-target exports · `D1.2`, `D1.3` · Flow A · `crates/wasm/{src/lib.rs,package.json}.jinja`):** Confirm keeping manual `typescript_custom_section` + `serde-wasm-bindgen` (`G8`) and single `--target web` output (`G6`) for the starter template rather than adding `tsify` or Node conditional exports.
   - *Recommendation:* Keep as-is; document `tsify` (`0.5.8`), multi-target `exports`, and `--target module` (source-phase imports) as upgrade paths in Stage D (`docs/concepts/blocks/wasm.md`) (`D1.2:A`, `D1.3:A`).

### Sign-Off Record

- **Decision Status:** `Pending`
- **Approved By:** Pending
- **Date:** Pending
- **Notes:** Pending maintainer review of `G1`–`G10`, `Q1`–`Q4`, and `D1.1`–`D4.2` (including explicit approval for protected-path edits under `.config/mise/**` and `.github/renovate.json5`).

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:** Pending Stage B approval
- **Checks Run:** Pending Stage B approval

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/blocks/wasm.md` *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, `.config/vale/styles/config/vocabularies/Project/accept.txt`, [PRD](../docs-deep-dives-prd.md) status
- **Verification Results:**
  - [ ] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`)
  - [ ] `mise run format --check && mise run check`
  - [ ] `mise run docs:links && mise run docs:prose` (`0` Vale errors)
  - [ ] `mise run self --check` *(if Stage C modified templates/blocks)*

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
