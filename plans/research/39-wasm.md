<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T39` — The `wasm` Block: `wasm-bindgen`, `wasm-opt` & npm

- **Task ID:** `T39` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/blocks/wasm.md`
- **Priority / Scope:** `P4` · `Blk` *(Block-Rendered Only — not active at root)*
- **Current Stage:** `Done` *(Stages A–D complete on `2026-11-30`)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** `Approved (2026-11-30)` (`DECISIONS: T39` Round 2 finalized)

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

Publishing a Rust library to npm as WebAssembly involves two distinct ecosystems with incompatible tooling assumptions: Rust's `cargo` workspace manages compilation to `wasm32-unknown-unknown`, while JavaScript's `pnpm`/npm workspace manages TypeScript declarations, browser tests, and registry distribution. Mature Rust-to-Wasm repositories converge on five core practices:

- **Dual workspace ownership with explicit build boundaries:** The Rust crate sets `crate-type = ["cdylib", "rlib"]` (building both a `.wasm` binary and a linkable `rlib` for native/workspace tests and `clippy`) and `publish = false` so it never publishes to crates.io, while a co-located `package.json` exposes a scoped ESM npm package (`"type": "module"`, `"sideEffects": false`, explicit `"exports"` and `"files"` allowlists, and committed `LICENSE`/`NOTICE` copies for redistribution).
- **Strict lockstep between `wasm-bindgen` crate, companion crates, and CLI:** `wasm-bindgen`'s [`SCHEMA_VERSION`](https://raw.githubusercontent.com/wasm-bindgen/wasm-bindgen/main/crates/shared/src/lib.rs) requires an exact version match between the `wasm-bindgen` macro crate in `Cargo.lock` and the `wasm-bindgen` CLI binary; furthermore, companion monorepo crates (`wasm-bindgen-test`, `js-sys`, `wasm-bindgen-futures`, `web-sys`) pin `wasm-bindgen = "=X.Y.Z"` in their own manifests. All of them must be pinned and upgraded together in one pull request.
- **Deterministic, pinned `wasm-opt` post-processing with explicit Baseline target features:** Because Binaryen's `wasm-opt` defaults to `FeatureSet::Default = SignExt | MutableGlobals` ([`src/wasm-features.h`](https://raw.githubusercontent.com/WebAssembly/binaryen/main/src/wasm-features.h)) while modern `rustc` (`1.82.0+`) emits `multivalue`, `reference-types`, and `bulk-memory` instructions by default ([Rust `1.82.0` Release Notes](https://raw.githubusercontent.com/rust-lang/rust/master/RELEASES.md)), teams disable `wasm-pack`'s unpinned auto-download (`wasm-opt = false`) and run a pinned `wasm-opt` binary with explicit `--enable-*` flags, Wasm-focused Cargo size settings (`opt-level = "s"`/`"z"`, LTO), and CI size budgets ([Rust/Wasm Code Size Guide](https://raw.githubusercontent.com/rustwasm/book/master/src/reference/code-size.md)).
- **Multi-runtime verification across Node, headless Chrome, TypeScript declarations, and `package.json` `exports`:** Unit tests run fast in Node via `wasm-bindgen-test`, real browser behavior is verified both at the Rust-Wasm boundary (`WASM_BINDGEN_USE_BROWSER=1` / headless Chrome) and at the built npm package boundary via [Vitest Browser Mode](https://raw.githubusercontent.com/vitest-dev/vitest/main/docs/guide/browser/index.md) (`@vitest/browser-playwright`), and generated `.d.ts` declarations + `package.json` `exports` are checked with `tsc --noEmit` and [`publint`](https://raw.githubusercontent.com/publint/publint/master/README.md) (`0.3.25 --strict`).
- **Tokenless OIDC Trusted Publishing:** Following the permanent revocation of npm classic tokens in late 2025 and the *Shai-Hulud* npm supply-chain compromises, npm best practice replaces long-lived `NPM_TOKEN` secrets with [npm Trusted Publishing](https://docs.npmjs.com/trusted-publishers) (OIDC with automatic provenance via `npm publish --provenance`), `allow-git=none`, and strict install-script blocking. *(This repo [`T13`](../../docs/concepts/workflows/release-workflows.md) centralizes maintainer approval in GitHub `environment: release` with direct OIDC `npm publish --provenance` rather than queued [`npm stage publish`](https://raw.githubusercontent.com/npm/cli/latest/docs/lib/content/commands/npm-stage.md).)*

### Authoritative Specifications, Standards & Frameworks

- **[W3C WebAssembly 3.0 & Evergreen Spec](https://webassembly.org/news/2025-09-17-wasm-3.0/) (2025-09-17):** Ratified Wasm 3.0 as the live evergreen standard (adding Memory64, multiple memories, WasmGC, and exception handling) atop the Wasm 2.0 baseline (SIMD, bulk memory, multiple return values, and reference types), all widely shipped in Baseline browsers.
- **[Rust `wasm32-unknown-unknown` Target Spec](https://raw.githubusercontent.com/rust-lang/rust/master/compiler/rustc_target/src/spec/targets/wasm32_unknown_unknown.rs) & [`base/wasm.rs`](https://raw.githubusercontent.com/rust-lang/rust/master/compiler/rustc_target/src/spec/base/wasm.rs) (`rustc 1.100.0`, 2026-11-12; MSRV `1.98.0`, 2026-08-20):** Tier-2 `std` target using `rust-lld` with `--no-entry`, `--stack-first`, a 1 MB default stack (`-z stack-size=1048576`), and `panic = "abort"` by default. Rust `1.82.0` (2024-10-17) enabled `multivalue` and `reference-types` by default; Rust `1.87.0` (2025-05-15) updated LLVM to 20; Rust `1.89.0` (2025-08-07) switched `extern "C"` on `wasm32-unknown-unknown` to the standards-compliant C ABI.
- **[`wasm-bindgen` (`v0.2.130`, 2026-10-30)](https://github.com/wasm-bindgen/wasm-bindgen/releases/tag/0.2.130):** Maintained under the dedicated `wasm-bindgen` GitHub organization after the `rustwasm` org archival announced on [2025-07-21](https://blog.rust-lang.org/inside-rust/2025/07/21/sunsetting-the-rustwasm-github-org/) and completed in September 2025. Defines seven `--target` outputs (`bundler`, `web`, `nodejs`, `deno`, `no-modules`, `experimental-nodejs-module`, and `module` for [TC39 source-phase imports](https://raw.githubusercontent.com/wasm-bindgen/wasm-bindgen/main/guide/src/reference/deployment.md)), enforces exact `SCHEMA_VERSION` equality between crate and CLI ([`wit/mod.rs`](https://raw.githubusercontent.com/wasm-bindgen/wasm-bindgen/main/crates/cli-support/src/wit/mod.rs)), deprecates passing `InitInput` directly to `init()` in favor of `init({ module_or_path })` ([`js/mod.rs`](https://raw.githubusercontent.com/wasm-bindgen/wasm-bindgen/main/crates/cli-support/src/js/mod.rs)), and ships `wasm-bindgen-test` (`WASM_BINDGEN_USE_BROWSER=1` for headless browser tests, [browsers guide](https://raw.githubusercontent.com/wasm-bindgen/wasm-bindgen/main/guide/src/wasm-bindgen-test/browsers.md)).
- **[`wasm-pack` (`v0.15.1`, 2026-10-30)](https://github.com/wasm-bindgen/wasm-pack/releases/tag/v0.15.1):** Maintained alongside `wasm-bindgen` under `wasm-bindgen/wasm-pack`. Orchestrates `cargo build` + `wasm-bindgen` + `wasm-opt` + packaging, with `--no-pack`, `--mode no-install`, `--profile`, `--no-gitignore`, `--panic-unwind`, `wasm64-unknown-unknown` support, and `[package.metadata.wasm-pack.profile.<name>] wasm-opt = false` ([`manifest/mod.rs`](https://raw.githubusercontent.com/wasm-bindgen/wasm-pack/master/src/manifest/mod.rs), [`command/build.rs`](https://raw.githubusercontent.com/wasm-bindgen/wasm-pack/master/src/command/build.rs)).
- **[Binaryen `wasm-opt` (`version_133`, 2026-09-21)](https://github.com/WebAssembly/binaryen/releases/tag/version_133):** Optimizes `.wasm` bytecode (`-Oz` for size, `-Os` for balanced size/speed, plus `--constraint-analysis` in `-O3`/`-Os`+ as of `version_133`). Defaults to `FeatureSet::Default = SignExt | MutableGlobals` ([`src/wasm-features.h`](https://raw.githubusercontent.com/WebAssembly/binaryen/main/src/wasm-features.h)), requiring explicit `--enable-*` flags for `bulk-memory`, `nontrapping-float-to-int`, `reference-types`, and `multivalue`.
- **[npm Trusted Publishing & Staged Publishing (`npm 12.2.3`, 2026-11-11)](https://raw.githubusercontent.com/npm/cli/latest/CHANGELOG.md):** `npm@11.5.1` (2025-07-24) introduced OIDC Trusted Publishing with automatic provenance; `npm@11.15.0+` added `npm stage publish` and `npm trust --allow-stage-publish` ([`npm-stage.md`](https://raw.githubusercontent.com/npm/cli/latest/docs/lib/content/commands/npm-stage.md), [`npm-trust.md`](https://raw.githubusercontent.com/npm/cli/latest/docs/lib/content/commands/npm-trust.md)) so CI can stage tarballs tokenlessly while human 2FA approval gates publication; `npm@12.0.0+` made `allow-git=none` and default-deny install scripts the CLI defaults.
- **[Vitest Browser Mode (`5.1.1`, 2026-11-18)](https://github.com/vitest-dev/vitest/releases/tag/v5.1.1) & [Playwright (`1.65.1`, 2026-11-13)](https://github.com/microsoft/playwright/releases/tag/v1.65.1):** Runs JavaScript/TypeScript package tests in real headless Chromium via CDP rather than `jsdom` mocks ([Vitest Browser Mode Guide](https://raw.githubusercontent.com/vitest-dev/vitest/main/docs/guide/browser/index.md)).
- **[Renovate `mise` Manager (`lib/modules/manager/mise`)](https://raw.githubusercontent.com/renovatebot/renovate/main/lib/modules/manager/mise/extract.ts):** Parses `mise` tool pins (`depName = "github:<owner>/<repo>"` for `github:` backends in [`backends.ts`](https://raw.githubusercontent.com/renovatebot/renovate/main/lib/modules/manager/mise/backends.ts)) against `github-releases`.

#### Current State of `wasm` Block Tooling (`2026-11-24`; Re-Checked `2026-11-30`)

| Tool / Crate / Package | Repo Pin | Latest Verified (`2026-11-30`) | Release Date | Deprecations / Alignment Notes |
| :--- | :--- | :--- | :--- | :--- |
| **`wasm-pack`** | `0.15.1` | `v0.15.1` | `2026-10-30` | Active under `wasm-bindgen/wasm-pack` (`rustwasm` org archived Sep 2025). |
| **`wasm-bindgen` (CLI & crate)** | `0.2.130` / `=0.2.130` | `0.2.130` | `2026-10-30` | Current. Exact `SCHEMA_VERSION` coupling between CLI and crate. |
| **`wasm-bindgen-test`** | `0.3.80` | `0.3.80` | `2026-10-30` | Current. Upstream `Cargo.toml` pins `wasm-bindgen = "=0.2.130"`. |
| **`js-sys`** | `0.3.107` | `0.3.107` | `2026-10-30` | Current. Upstream `Cargo.toml` pins `wasm-bindgen = "=0.2.130"`. |
| **`serde-wasm-bindgen`** | `0.6.5` | `0.6.5` | `2024-02-27` | Current. Officially preferred over deprecated JSON `serde-serialize` feature. |
| **`tsify`** | `0.5.8` (`Ts<T>`, `js` + `wasm-bindgen`) | `0.5.8` | `2026-08-23` | `MIT OR Apache-2.0`; uses leak-free `Result<Ts<Stats>, JsError>` (avoiding deprecated `#[tsify(into_wasm_abi)]`, `madonoharu/tsify#65`) so `serde-wasm-bindgen` is driven without direct `cargo machete` bloat. |
| **`WebAssembly/binaryen` (`wasm-opt`)** | `version_133` | `version_133` | `2026-09-21` | Current. Fixes `CVE-2025-14956` (affected `<= 125`); adds `--constraint-analysis`. |
| **`vitest` & `@vitest/browser-playwright`** | `5.1.0` | `5.1.1` | `2026-11-18` | 1 patch behind (managed by Renovate cooldown). |
| **`playwright`** | `1.65.1` | `1.65.1` | `2026-11-13` | Current. |
| **`publint`** | `0.3.25` | `0.3.25` | `2026-10-01` | MIT. Validates `package.json` conditional `exports`, `.cjs` vs ESM, `types` order, and packed files (`--strict`). |
| **`npm` (`npm:npm`)** | `12.2.3` | `12.2.3` | `2026-11-11` *(registry `2026-11-18`)* | Current. Supports OIDC `npm publish --provenance` (`11.5.1+`) and `allow-git=none` default (`12.0.0+`). |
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
| **crates.io Metadata (`serde-wasm-bindgen`, `tsify`, `wasm-opt`)** | Registry API *(re-checked `2026-11-30`)* | `https://crates.io/api/v1/crates/tsify` | `serde-wasm-bindgen` `0.6.5` (`2024-02-27`), `tsify` `0.5.8` (`2026-08-23`, `MIT OR Apache-2.0`, `default-features = false`, `features = ["js", "wasm-bindgen"]`), `wasm-opt` `0.133.0` (`2026-11-21`). |
| **`publint` Releases (`v0.3.25`) & Docs** | Official Release / Docs *(accessed `2026-11-30`)* | `https://github.com/publint/publint/releases` | `publint 0.3.25` (`2026-10-01`, MIT) conditional `exports` order (`types` before `default`), `.cjs` vs `"type": "module"`, and `--strict` tarball validation. |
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

### Audited Repository Artifacts *(Re-Verified Live `2026-11-30` on `implementation`)*

- **Block definition & tasks:** `blocks/wasm/block.toml` (L1–18), `blocks/wasm/tools.toml.jinja` (L1–12), `blocks/wasm/env.toml.jinja` (L1–5), `blocks/wasm/mise.toml.jinja` (L1–86), `blocks/wasm/ci/{quality,functional,build}.yml.jinja`
- **Sibling block plumbing:** `blocks/node/{tools,mise}.toml.jinja`, `blocks/node/ci/quality.yml.jinja`, `blocks/rust/{tools,mise}.toml.jinja`, `blocks/rust/ci/{quality,functional,build}.yml.jinja`, `blocks/web/{mise.toml,ci/build.yml}.jinja`
- **Template crate & npm package:** `template/{% if enabled_blocks | select('in', ['cli', 'python-ext', 'wasm']) | list %}crates{% endif %}/{% if 'wasm' in enabled_blocks %}wasm{% endif %}/{Cargo.toml,package.json,README.md,vitest.config.ts,src/lib.rs,tests/web.rs,tests/package.test.ts}.jinja`
- **Template workspace, config & skills:** `template/.config/mise/conf.d/{% if 'wasm' in enabled_blocks %}wasm.toml{% endif %}.jinja`, `template/{% if 'rust' in enabled_blocks %}Cargo.toml{% endif %}.jinja`, `template/{% if 'rust' in enabled_blocks %}rust-toolchain.toml{% endif %}.jinja`, `template/{% if 'rust' in enabled_blocks %}deny.toml{% endif %}.jinja`, `template/{% if 'node' in enabled_blocks %}pnpm-workspace.yaml{% endif %}.jinja`, `template/{% if 'node' in enabled_blocks %}.npmrc{% endif %}.jinja`, `template/.config/{% if 'node' in enabled_blocks %}oxlintrc.json{% endif %}.jinja`, `template/.config/mise/tasks/{% if 'node' in enabled_blocks %}node{% endif %}/{lint,format}.jinja`, `template/.agents/skills/{% if 'rust' in enabled_blocks %}rust{% endif %}/SKILL.md.jinja`
- **Workflows, release, repo generation & examples:** `template/.github/workflows/{ci,release,main}.yml.jinja`, `template/.github/settings.toml.jinja`, `includes/ci.jinja`, `template/.config/mise/tasks/release/{build.jinja,{% if 'rust' in enabled_blocks %}stamp{% endif %}.jinja}`, `template/.config/mise/tasks/repo/gen.jinja`, `template/.config/mise/tasks/examples/_examples.py.jinja`, `template/examples/manifest.toml.jinja`, `template/examples/{% if example_surfaces['text-stats'] %}text-stats{% endif %}/{% if 'ts' in example_surfaces['text-stats'] %}ts{% endif %}/{main.ts,package.json}.jinja`, `copier.yml` (L239–297), `extensions/versions.py`
- **Tests & rendered snapshots:** `tests/integration/test_render_structure.py` (`TestWasmBlock`, L1687–1757), `tests/integration/test_github_files.py` (L1363), `tests/renders/test_render_verbs.py` (`TestWasmVerbs`, L706–753), `tests/snapshots/polyglot/{Cargo.toml,.config/mise/config.toml,pnpm-workspace.yaml,rust-toolchain.toml,.config/mise/conf.d/wasm.toml,.github/workflows/ci.yml,.github/renovate.json5,.github/SECRETS.md,crates/wasm/*}`

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A + `T01`–`T38`) | Current Repo Setup | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Dual workspace & manifest boundary (`S1`)** | `cdylib` + `rlib`, `publish = false` in Cargo; scoped ESM `package.json` with `files`, `exports`, `sideEffects: false`, `LICENSE` + `NOTICE` verified in pack. | `crates/wasm/Cargo.toml.jinja:13,24` sets `publish = false`, `crate-type = ["cdylib", "rlib"]`; `package.json.jinja:14-22` sets `type: "module"`, `sideEffects: false`, explicit `files` + `exports`, `repo/gen.jinja` copies `LICENSE` + `NOTICE`, and `T23` added `package/README.md`, `package/LICENSE`, `package/NOTICE` checks in `blocks/wasm/mise.toml.jinja:79`. | **None** | Clean separation; `TestWasmVerbs.test_tarball_holds_only_the_package` (`test_render_verbs.py:734-752`) verifies zero `src/`/`tests/` leakage. |
| **Example runner build-cache check** | Skip rebuilding `.wasm` only when the actual built artifacts exist on disk. | `_examples.py.jinja:305` checks `(root / "crates/wasm/pkg/package.json").is_file()` before running `wasm:pkg`; however `wasm:pkg` passes `--no-pack` (`blocks/wasm/mise.toml.jinja:57`), so `pkg/package.json` is never created. | **Major (`G1`)** — cache check always misses | Fixing the path avoids redundant full release Wasm builds on every `mise run example text-stats` / `test-examples`. |
| **`wasm-bindgen` lockstep & Renovate grouping** | Pin `wasm-bindgen` crate = CLI and group `wasm-bindgen`, `wasm-bindgen-test`, `js-sys`, `wasm-bindgen-futures`, `web-sys`, and `github:wasm-bindgen/wasm-bindgen` in one PR (never auto-merged as dev-deps). | `Cargo.toml.jinja:92` pins `wasm-bindgen = "=0.2.130"`; `wasm:lint` (`blocks/wasm/mise.toml.jinja:14-19`) verifies CLI == `Cargo.lock` crate; **however** `wasm:lint` strips non-digits (`gsub(/[^0-9.]/, "")`), breaking pre-release tags (`G5`), and `repo/gen.jinja:422-430` Renovate `"wasm-bindgen"` group only lists `["wasm-bindgen", "github:wasm-bindgen/wasm-bindgen"]`, leaving `wasm-bindgen-test` (`0.3.80`) and `js-sys` (`0.3.107`) in the auto-merging `cargo development dependencies` group. | **Major (`G2`)**, **Minor (`G5`)** | Grouping all 5 monorepo crates + CLI with `automerge: false` stops broken Renovate dev-dep PRs on every `wasm-bindgen` release. |
| **TypeScript declaration & `package.json` checks** | Validate generated `.d.ts` + hand-written TS tests with `tsc --noEmit` and validate `exports`/`types`/`files` with `publint --strict` (`D3.2:B`). | `oxlint` lints `crates/wasm/**/*.ts` (`blocks/node/ci/quality.yml.jinja:8`), ignoring `pkg/`. Neither `blocks/wasm/mise.toml.jinja` nor `crates/wasm/` has `tsconfig.json`, `tsc --noEmit`, or `publint`, and `pnpm-workspace.yaml.jinja:68-70` omits `typescript` (and `publint`) when `wasm` is enabled without `web`/`contract`. | **Moderate (`G3`)** | Adding `tsc --noEmit` + `publint 0.3.25 --strict` validates both `tsify` `.d.ts` declarations and multi-target conditional `exports` (`D1.2:B`). |
| **`wasm-opt` & Wasm size optimization** | Disable unpinned `wasm-pack` auto-downloads; run pinned `wasm-opt` with explicit Wasm 2.0/Baseline `--enable-*` flags, Wasm size Cargo profile (`opt-level = "s"`/`"z"`, `lto = true`), and size budgets. | `crates/wasm/Cargo.toml.jinja:41-42` sets `[package.metadata.wasm-pack.profile.release] wasm-opt = false`; `blocks/wasm/tools.toml.jinja:12` pins `binaryen = "version_133"`; `blocks/wasm/mise.toml.jinja:59-66` runs `wasm-opt -Oz` with all 6 Baseline `--enable-*` flags and enforces `WASM_SIZE_BUDGET` (`131072` bytes). However, `wasm:pkg` uses `[profile.release]` (`Cargo.toml.jinja:137-139`: default `opt-level = 3`, `lto = "thin"`) rather than a Wasm-specific size profile. | **Moderate (`G4`)** | A dedicated `[profile.wasm-release]` (`opt-level = "s"`/`"z"`, `lto = true`) shrinks `.wasm` size without slowing down `cli` or `python-ext` native builds. |
| **`wasm:build` tarball hygiene** | Clean `dist/*.tgz` before packing so glob checks only inspect the fresh tarball. | `blocks/wasm/mise.toml.jinja:74-86` runs `mkdir -p dist`, `pnpm --dir crates/wasm pack`, checks `README.md`/`LICENSE`/`NOTICE` (`T23`), and loops `for tarball in dist/*.tgz` without removing old `.tgz` files first (unlike `python:build` in `.config/mise/config.toml`). | **Minor (`G5`)** | Removing stale `crates/wasm` `.tgz` globs before `pnpm pack` prevents false assertions locally. |
| **Deployment target & Node usage (`D1.2:B`)** | Single ESM `--target web` (`init({ module_or_path })`) vs multi-target conditional `exports` (`D1.2:B` selected in Round 1) vs per-target packages vs `--target module`. | `blocks/wasm/mise.toml.jinja:57` uses `--target web --out-dir pkg --out-name index --no-pack --mode no-install`; `crates/wasm/README.md.jinja:41` and `examples/text-stats/ts/main.ts.jinja:15-16` use explicit `readFile` + `init({ module_or_path })`. | **Pending Layout Confirmation (`G6` / `D1.4`)** | `--target nodejs` emits CJS (not ESM), so implementing `D1.2:B` with `"type": "module"` and `publint --strict` requires confirming `D1.4:A` vs `B`/`C`. |
| **Serialization, `tsify`, allocator & `T36` lints** | Use `tsify` (`D1.3:B` selected in Round 1) or manual `.d.ts`; never `wee_alloc` (`RUSTSEC-2022-0054`); satisfy `T36` (`missing_docs`, `unreachable_pub`, `cargo machete`). | `Cargo.toml.jinja:97,117-120` uses `serde-wasm-bindgen = "0.6.5"`, enforces `unsafe_code = "forbid"`, `missing_docs`, `unreachable_pub`; `src/lib.rs.jinja:19-60` uses manual `typescript_custom_section` without `wee_alloc` or panic hook. | **Adopting `tsify` (`G8` / `D1.3:B`)** | `tsify 0.5.8` (`features = ["js", "wasm-bindgen"]`) requires documenting `pub struct Stats` (`missing_docs`) and dropping direct `serde-wasm-bindgen` (`cargo machete`). |
| **Runtime testing & lean CI jobs (`T09/T10/T15`)** | Dual Node LTS + ChromeDriver + Vitest Chromium inside zero-SaaS `bullfrog` + `ubuntu-slim` `stage-*` workflows with scoped `ci.ci_setup(tools=...)`. | `blocks/wasm/ci/{quality,functional,build}.yml.jinja` already use `ci.harden()` (`bullfrog`), `ci.report_step(...)`, and Node `test` + `test-browser`; **however**, `wasm-test-browser` (`functional.yml.jinja:44`) and `wasm-build` (`build.yml.jinja:17`) still call bare `ci.ci_setup()`, and `wasm:test-int` runs `playwright install chromium` under `CI=true` after `functional.yml.jinja:49` already ran `--with-deps chromium`. | **Intentional (`G9`)**, **Minor (`G12`)** | Scoping `ci.ci_setup(tools=...)` and guarding CI `playwright install` matches sibling blocks (`node-quality`, `rust-quality`) and cuts redundant CI tool setup. |
| **Release stamping, OIDC publishing & `.github/SECRETS.md` (`T13`)** | Direct OIDC `npm publish --provenance` (`release.yml.jinja:460`) behind human `environment: release`, with matching instructions in `.github/SECRETS.md`. | `T13` updated `release.yml.jinja:418-461` from `npm stage publish` to direct `npm publish ./dist/*.tgz --provenance --access public --tag "$dist_tag"` (verified by `test_github_files.py:1363`), with `bullfrog` `block` allowlists + `environment: release`. **However**, `template/.config/mise/tasks/repo/gen.jinja:706` still writes obsolete `--allow-stage-publish only` instructions into `.github/SECRETS.md`. | **Major (`G11` — Doc/Code Contradiction)** | Updating `repo/gen.jinja:706` eliminates a stale `T13` bootstrap instruction that breaks OIDC `npm publish --provenance` (leaves `T38` L708 untouched). |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

In an ideal Rust-to-npm WebAssembly setup, a single Cargo+pnpm binding crate (`crates/wasm/`) compiles under `[profile.wasm-release]` and pinned Baseline `wasm-opt -Oz` into a size-budgeted multi-target ESM package with `tsify`-derived `.d.ts` declarations, passes `cargo machete`/`missing_docs`, Node LTS, Chromium, `tsc --noEmit`, and `publint --strict` inside lean `bullfrog`-hardened CI jobs, and publishes via direct OIDC `npm publish --provenance` gated by `environment: release`.

- **Dual-workspace package boundary:** Use `crate-type = ["cdylib", "rlib"]` and `publish = false` in Cargo alongside a scoped ESM `package.json` (`"type": "module"`, `"sideEffects": false`, explicit `"files"`/conditional `"exports"`, and committed `LICENSE`/`NOTICE` verified inside `wasm:build` per `T23`).
- **Monorepo-wide `wasm-bindgen` lockstep:** Enforce exact crate/CLI equality ([`SCHEMA_VERSION`](https://raw.githubusercontent.com/wasm-bindgen/wasm-bindgen/main/crates/shared/src/lib.rs)) with quoted SemVer parsing in `wasm:lint` and group `wasm-bindgen`, `github:wasm-bindgen/wasm-bindgen`, and all companion crates (`wasm-bindgen-test`, `js-sys`, `wasm-bindgen-futures`, `web-sys`, [`crates/test/Cargo.toml`](https://raw.githubusercontent.com/wasm-bindgen/wasm-bindgen/main/crates/test/Cargo.toml)) in Renovate with `automerge: false`.
- **Dedicated Wasm size profile plus pinned Baseline `wasm-opt`:** Compile Wasm with `[profile.wasm-release]` (`opt-level = "s"`/`"z"`, `lto = true`, `codegen-units = 1`, [Rust/Wasm Code Size Guide](https://raw.githubusercontent.com/rustwasm/book/master/src/reference/code-size.md)), then run pinned Binaryen `wasm-opt -Oz` with explicit Baseline `--enable-*` flags ([Binaryen `FeatureSet::Default`](https://raw.githubusercontent.com/WebAssembly/binaryen/main/src/wasm-features.h)) and a CI byte budget.
- **Schema-derived types verified by `tsc`, `publint`, and `T36` lints:** Derive `.d.ts` with `tsify 0.5.8` (`features = ["js", "wasm-bindgen"]`, dropping unused `serde-wasm-bindgen` for `cargo machete` and documenting `pub struct Stats` for `missing_docs`), then verify built artifacts via `tsc --noEmit` and [`publint 0.3.25 --strict`](https://github.com/publint/publint/releases).
- **Deterministic builds, lean CI jobs, and accurate example caching:** Disable `wasm-pack` auto-downloads, clean stale `dist/*.tgz` before packing, check built `index_bg.wasm` in `_examples.py`, and scope `ci.ci_setup(tools=...)` inside zero-SaaS `bullfrog` + `ubuntu-slim` `stage-*` workflows.
- **Direct OIDC `npm publish --provenance` (`T13`):** Publish attested tarballs directly via OIDC [`npm publish --provenance`](https://docs.npmjs.com/trusted-publishers) gated once in GitHub `environment: release` (`prevent_self_review`), keeping `repo/gen.jinja:706` (`.github/SECRETS.md`) aligned without stale `--allow-stage-publish` flags.

#### 2. Directory & File Structure: Current vs. Ideal

*(Scope note: `wasm` is `Blk` — inactive at the generator root and rendered only when `'wasm' in enabled_blocks`, which requires `rust` and `node`, as in `size = polyglot`. `[environments.npm]` and the `release.yml` `npm` job render only when `'npm' in registries` and `npm_dry_run` is false.)*

**Current Repo Setup (Live `2026-11-30`):**

```text
blocks/wasm/
├── block.toml                                    # requires=[rust,node], verbs=[lint,test-unit,test-int,build]
├── tools.toml.jinja                              # wasm-pack 0.15.1, wasm-bindgen 0.2.130, binaryen version_133
├── env.toml.jinja                                # WASM_SIZE_BUDGET="131072" (.config/mise/config.toml)
├── mise.toml.jinja                               # digits-only awk, --release, checks README/LICENSE/NOTICE (T23), no tsc/publint/clean
└── ci/{quality,functional,build}.yml.jinja       # bullfrog+report_step; wasm-test-browser & wasm-build use bare ci_setup()
template/
├── .config/mise/conf.d/{% if 'wasm' %}wasm.toml{% endif %}.jinja
├── {% if 'rust' %}Cargo.toml{% endif %}.jinja    # [profile.release] only; wasm-bindgen = "=0.2.130"; T36 lints
├── {% if 'rust' %}rust-toolchain.toml{% endif %}.jinja
├── {% if 'node' %}pnpm-workspace.yaml{% endif %}.jinja   # omits typescript & publint when web/contract off
├── {% if 'node' %}.npmrc{% endif %}.jinja        # allow-git=none
├── {% if enabled_blocks | select('in', ['cli', 'python-ext', 'wasm']) | list %}crates/{% if 'wasm' %}wasm/{% endif %}{% endif %}
│   ├── Cargo.toml.jinja                          # cdylib+rlib, publish=false, serde-wasm-bindgen, profile.release wasm-opt=false
│   ├── package.json.jinja                        # @scope/slug, ESM, single --target web exports
│   ├── README.md.jinja                           # browser + Node import.meta.resolve loader docs
│   ├── vitest.config.ts.jinja                    # @vitest/browser-playwright Chromium
│   ├── src/lib.rs.jinja                          # serde-wasm-bindgen + manual typescript_custom_section
│   └── tests/{web.rs,package.test.ts}.jinja      # (no tsconfig.json.jinja)
├── .config/mise/tasks/examples/_examples.py.jinja # checks missing crates/wasm/pkg/package.json (L305)
├── .config/mise/tasks/repo/gen.jinja             # L422-430 partial group; L706 stale --allow-stage-publish
├── .config/mise/tasks/release/{build,stamp}.jinja # stamps crates/wasm/package.json; syft SBOM + SHA256SUMS
├── .github/{workflows/release.yml,settings.toml}.jinja   # direct OIDC npm publish --provenance (T13)
└── examples/text-stats/ts/{main.ts,package.json}.jinja
tests/
├── integration/test_render_structure.py          # TestWasmBlock (L1687+)
├── renders/test_render_verbs.py                  # TestWasmVerbs (L706+)
└── snapshots/polyglot/                           # committed render outputs
```

**Ideal Target Setup:**

```text
blocks/wasm/
├── block.toml                                    # [keep] (D3.1:A keeps 4 verbs)
├── tools.toml.jinja                              # [keep] (seed-once pins: wasm-pack, wasm-bindgen, binaryen)
├── env.toml.jinja                                # [keep]
├── mise.toml.jinja                               # [change - G3, G4, G5, D3.2:B] ([question - D1.4, D3.4])
└── ci/{quality,functional,build}.yml.jinja       # [question - G12 / D3.4] (scope bare ci.ci_setup()?)
template/
├── .config/mise/conf.d/{% if 'wasm' %}wasm.toml{% endif %}.jinja   # [keep]
├── {% if 'rust' %}Cargo.toml{% endif %}.jinja    # [change - G4, D1.3:B] (+[profile.wasm-release], +tsify 0.5.8)
├── {% if 'rust' %}rust-toolchain.toml{% endif %}.jinja             # [keep]
├── {% if 'node' %}pnpm-workspace.yaml{% endif %}.jinja             # [change - G3, D3.2:B] (+typescript 6.0.3, +publint 0.3.25)
├── {% if 'node' %}.npmrc{% endif %}.jinja        # [keep]
├── {% if enabled_blocks | select('in', ['cli', 'python-ext', 'wasm']) | list %}crates/{% if 'wasm' %}wasm/{% endif %}{% endif %}
│   ├── Cargo.toml.jinja                          # [change - G4, D1.3:B] (+profile.wasm-release wasm-opt=false, tsify, drop unused serde-wasm-bindgen)
│   ├── tsconfig.json.jinja                       # [add - G3 / D3.1:A] (strict: true, noEmit: true over pkg/ + tests/*.ts)
│   ├── package.json.jinja                        # [change - D1.2:B, D3.2:B] ([question - D1.4] multi-target layout)
│   ├── README.md.jinja                           # [change - D1.2:B] ([question - D1.4] Node usage)
│   ├── vitest.config.ts.jinja                    # [keep]
│   ├── src/lib.rs.jinja                          # [change - D1.3:B] (#[derive(Tsify)], pub struct Stats docs for T36)
│   └── tests/{web.rs,package.test.ts}.jinja      # [keep]
├── .config/mise/tasks/examples/_examples.py.jinja # [change - G1] (check built index_bg.wasm matching D1.4)
├── .config/mise/tasks/repo/gen.jinja             # [change - G2] ([question - G11 / D4.3] L422-430 group + L706 SECRETS.md)
├── .config/mise/tasks/release/{build,stamp}.jinja # [keep]
├── .github/{workflows/release.yml,settings.toml}.jinja             # [keep] (synced by T13)
└── examples/text-stats/ts/{main.ts,package.json}.jinja             # [change - D1.2:B] ([question - D1.4])
tests/
├── integration/test_render_structure.py          # [change - G2, G3, G4, G11, D1.2, D1.3, D3.2]
├── renders/test_render_verbs.py                  # [change - G3, G5, D3.2]
└── snapshots/polyglot/                           # [change - plus _examples.py & repo/gen in minimal/general/python]
```

#### 3. Architecture & Execution Flows: Current vs. Ideal

**Flow A — Local & CI Build, Typecheck, Test, and Example Loop:**

*Current (As-Is):*

```mermaid
flowchart LR
    src["crates/wasm Rust and manual TS"] --> lint["wasm:lint clippy and digits-only lock G5"]
    src --> unit["wasm:test-unit Node wasm-bindgen-test"]
    src --> pkg["wasm:pkg release profile and wasm-opt -Oz G4"]
    pkg --> chrome["wasm:test-int bare ci_setup no tsc G3 G12"]
    pkg --> build["wasm:build pack without clean or publint G5 G12"]
    src --> ex["examples ts checks missing pkg/package.json G1"]
    ex --> pkg
```

*Ideal (Target with `D1.2:B` + `D1.3:B` + `D3.2:B`):*

```mermaid
flowchart LR
    src["crates/wasm tsify and T36 docs"] --> lint["wasm:lint clippy and quoted semver lock G5"]
    src --> unit["wasm:test-unit Node LTS wasm-bindgen-test"]
    src --> pkg["wasm:pkg wasm-release -Oz and multi-target D1.4"]
    pkg --> tsc["wasm:test-int tsc --noEmit on tsify d.ts and tests G3"]
    tsc --> browser["wasm:test-int ChromeDriver and Vitest bullfrog scoped G12"]
    pkg --> build["wasm:build clean publint --strict and pnpm pack G5"]
    pkg --> ex["examples ts reuses built pkg index_bg.wasm G1"]
```

**Flow B — Dependency Lockstep, Secrets Checklist & Direct OIDC npm Release Flow:**

*Current (As-Is):*

```mermaid
flowchart LR
    cargo["Cargo.toml exact wasm-bindgen pin"] --> ren1["Renovate wasm-bindgen crate and CLI only G2"]
    devdeps["Cargo.toml wasm-bindgen-test and js-sys"] --> ren2["Renovate auto-merge dev-deps breaks lock G2"]
    sec["repo:gen SECRETS.md still states --allow-stage-publish G11"] --> ren1
    tag["Release tag v*"] --> stamp["release:stamp writes Cargo.toml and package.json"]
    stamp --> rbuild["release:build runs wasm:build SBOM and attest"]
    rbuild --> gate["GitHub environment: release human approval T13"]
    gate --> pub["release.yml bullfrog and OIDC npm publish --provenance T13"]
```

*Ideal (Target — Synced with `T13`):*

```mermaid
flowchart LR
    family["Cargo.toml all 5 wasm-bindgen crates and mise CLI"] --> ren["Renovate single group automerge off plus T13 SECRETS.md G2 G11"]
    tag["Release tag v*"] --> stamp["release:stamp writes Cargo.toml and package.json"]
    stamp --> rbuild["release:build runs wasm:build SBOM and attest"]
    rbuild --> gate["GitHub environment: release human approval T13"]
    gate --> pub["release.yml bullfrog and OIDC npm publish --provenance T13"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Ideal Action | Gap / Q |
| :--- | :--- | :--- | :--- | :--- |
| `blocks/wasm/block.toml` | `Block-fragment` (`blocks/wasm/`) | Drives `repo:gen` filters/CODEOWNERS/labels/ignores, `mise` verb fan-out, and `requires = ["rust", "node"]` | Keep *(`D3.1:A` keeps 4 verbs)* | `D3.1:A` |
| `blocks/wasm/tools.toml.jinja` -> `.config/mise/conf.d/wasm.toml` | `Block-fragment` -> `Seed-once` (`_skip_if_exists` in `copier.yml:20`) | **Flow B:** pins `wasm-pack 0.15.1`, `wasm-bindgen 0.2.130`, `binaryen version_133`; Renovate `mise` manager & `TestWasmBlock.test_bindgen_crate_and_cli_agree` | Keep | `G7`, `D1.1:A` |
| `blocks/wasm/env.toml.jinja` -> `.config/mise/config.toml` (`[env]`) | `Block-fragment` -> `Template-managed` | **Flow A:** documents `WASM_SIZE_BUDGET` (`131072` B); enforced by `TestWasmVerbs.test_build_fails_over_the_size_budget` | Keep | `—` |
| `blocks/wasm/mise.toml.jinja` -> `.config/mise/config.toml` (tasks) | `Block-fragment` -> `Template-managed` *(protected)* | **Flow A:** runs `wasm:{lint,test-unit,test-int,pkg,build}` locally & in CI; checks `README.md`/`LICENSE`/`NOTICE` (`T23`) | Change: `--profile wasm-release`, `tsc --noEmit` in `wasm:test-int`, `publint --strict` in `wasm:build`, clean `dist/*.tgz`, `awk -F'"'`, confirm `D1.4` build & `D3.4` CI install guard | `G3–G5`, `G12`, `D1.4`, `D3.2:B` |
| `blocks/wasm/ci/{quality,functional,build}.yml.jinja` -> `.github/workflows/ci.yml` | `Block-fragment` -> `Template-managed` *(protected)* | **Flow A:** `wasm-quality`, `wasm-test` (`node_lts` matrix), `wasm-test-browser`, `wasm-build` (`bullfrog` + `ci.report_step`) | Confirm: scope bare `ci.ci_setup()` in `wasm-test-browser` & `wasm-build` | `G12` (`D3.3:A`, `D3.4`) |
| `Cargo.toml` (`template/.../Cargo.toml.jinja`) | `Template-managed` | **Flows A & B:** workspace `wasm-bindgen = "=0.2.130"`, `[workspace.lints]` (`T36`), release profiles | Change: add `[profile.wasm-release]`, add `tsify 0.5.8` (`features = ["js", "wasm-bindgen"]`), drop unused demo `serde-wasm-bindgen` (`T36` `cargo machete`) | `G4`, `D1.3:B`, `D2.1:A` |
| `rust-toolchain.toml` (`template/.../rust-toolchain.toml.jinja`) | `Template-managed` | **Flow A:** pins `RUST_STABLE` + `targets = ["wasm32-unknown-unknown"]`; checked by `TestWasmBlock` | Keep | `—` |
| `crates/wasm/Cargo.toml` (`template/.../wasm/Cargo.toml.jinja`) | `Template-managed` | **Flow A:** `cdylib`+`rlib`, `publish = false`, `wasm-opt = false` | Change: add `[package.metadata.wasm-pack.profile.wasm-release] wasm-opt = false`, use `tsify.workspace = true`, drop unused `serde-wasm-bindgen` (`T36`) | `G4`, `D1.3:B`, `D2.1:A` |
| `crates/wasm/tsconfig.json` (`template/.../wasm/tsconfig.json.jinja`) | `Template-managed` | **Flow A:** strict TS config checking `pkg/` `.d.ts` + `tests/package.test.ts` | Add new file | `G3` (`D3.1:A`) |
| `pnpm-workspace.yaml` (`template/.../pnpm-workspace.yaml.jinja`) | `Template-managed` | **Flows A & B:** workspace packages (`crates/wasm`, `examples/*/ts`), `vitest`/`playwright` catalog, 7d `minimumReleaseAge`, `strictDepBuilds: true` | Change: include `typescript: 6.0.3` & `publint: 0.3.25` in catalog whenever `'wasm' in enabled_blocks` | `G3`, `G10` (`D3.1:A`, `D3.2:B`, `D4.2:A`) |
| `crates/wasm/{package.json,README.md,vitest.config.ts,src/lib.rs,tests/{web.rs,package.test.ts}}` | `Template-managed` | **Flow A:** scoped ESM package, `#[derive(Tsify)]` `pub struct Stats` (`T36` documented), conditional `exports`, Node/Chrome & Vitest tests | Change: `src/lib.rs` -> `tsify` + `pub` docs; `package.json` + `README` per `D1.4` & `D3.2:B` | `G6`, `G8` (`D1.2:B`, `D1.3:B`, `D1.4`) |
| `.npmrc` (`template/.../.npmrc.jinja`) | `Template-managed` | **Flow B:** enforces `allow-git=none` registry-only installs | Keep | `G10` (`S4`) |
| `.config/mise/tasks/examples/_examples.py` (`template/.config/mise/tasks/examples/_examples.py.jinja`) | `Template-managed` *(protected)* | **Flow A:** runs `examples/text-stats/ts` and skips `wasm:pkg` when already built | Change: check built `index_bg.wasm` matching `D1.4` layout instead of `pkg/package.json` | `G1` (`D2.3:A`, `D1.4`) |
| `.config/mise/tasks/repo/gen` -> `.github/renovate.json5`, `.github/SECRETS.md`, `crates/wasm/{LICENSE,NOTICE}` | `Template-managed` *(protected)* -> `Derived` (`repo:gen --check`) | **Flow B:** Renovate grouping, Trusted Publishing checklist, & license redistribution copies | Change: expand `"wasm-bindgen"` Renovate group (`L422–430`) & confirm updating L706 to drop stale `--allow-stage-publish` | `G2`, `G11` (`D4.1:A`, `D4.3`) |
| `.config/mise/tasks/release/{stamp,build}` & `.github/{workflows/release.yml,settings.toml}` | `Template-managed` *(protected)* | **Flow B:** stamps `crates/wasm/package.json`, packs/attests `dist/*.tgz`, publishes via direct OIDC `npm publish --provenance` (`T13`) behind `environment: release` | Keep *(aligned by `T13`)* | `G10` (`S4`) |
| `Cargo.lock`, `pnpm-lock.yaml`, `.config/mise/mise.lock` | `Project-owned` (seeded once by `copier.yml` `_tasks`, then Renovate) | **Flows A & B:** locked dependency & binary checksum resolution (`--locked`, `--frozen-lockfile`) | Keep | `G2`, `G5` |
| `crates/wasm/pkg/*` & `dist/*.tgz` | `Derived` (gitignored build outputs from `wasm:pkg` / `wasm:build`) | **Flows A & B:** ESM module + `.d.ts` + `.wasm` binary + npm tarball | Keep *(`G5` cleans stale `.tgz` before pack)* | `G1`, `G4`, `G5` |
| `copier.yml`, `extensions/{blocks,names,versions}.py`, `tests/{integration/test_render_structure.py,renders/test_render_verbs.py,snapshots/**}` | `Generator-only` | Enforces `npm_scope`, `node_lts`, `TestWasmBlock` (L1687+), `TestWasmVerbs` (L706+), snapshot parity | Change: add `G1`–`G5`, `G11`, `D1.2`–`D1.4`, `D3.2` assertions & refresh snapshots | `G1`–`G5`, `G11`, `D1.4` |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Quick wins / low-risk alignments:** `G1` (`template/.config/mise/tasks/examples/_examples.py.jinja:305`) and `G5` (`blocks/wasm/mise.toml.jinja` stale `dist/*.tgz` cleanup and `awk -F'"'` lock parsing) fix broken caching and local/pre-release edge cases cleanly.
- **Locked structural / template changes:** `G2` (`template/.config/mise/tasks/repo/gen.jinja:422-430`), `G3` (`pnpm-workspace.yaml.jinja` `typescript` + `publint 0.3.25`, new `crates/wasm/tsconfig.json.jinja`, `blocks/wasm/mise.toml.jinja`), `G4` (`[profile.wasm-release]` benchmarked `"s"` vs `"z"` in Stage C), `D1.2:B` (conditional `exports`), and `D1.3:B` (`tsify 0.5.8` + `T36` `cargo machete`/`missing_docs` alignment), plus pending confirmations `D1.4`, `G12` (`D3.4`), and `G11` (`D4.3`). Following `T36`–`T38`, protected edits apply directly if hooks permit or stage in `.renders/t39-protected-patches.patch` (never altering `.renders/t38-protected-patches.patch`).
- **Backwards compatibility & migration impact:** Existing rendered repositories adopt changes cleanly via `copier update` + `mise run repo:gen` + `pnpm install` (for newly cataloged `typescript` and `publint`), with **no** `_migrations` script required in `copier.yml` and `.config/mise/conf.d/wasm.toml` preserved via `_skip_if_exists`.
- **Cross-topic boundaries (`T01`–`T38` synced):** `T09/T10/T15` own workflow hardening (`bullfrog`, `ubuntu-slim` `stage-*`, `ci.report_step`); `T13` owns `release.yml.jinja` direct OIDC `npm publish --provenance` (`D4.3` fixes the stale checklist left in `repo/gen.jinja:706`); `T23` already landed tarball `LICENSE`/`NOTICE` checks in `wasm:build`; `T36` owns root `Cargo.toml.jinja` lints (`missing_docs`, `unreachable_pub`, `clippy::pedantic`, `cargo machete`); `T40`/`T41` (upcoming) share `pnpm-workspace.yaml` and `apps/web/` integration.

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write the final `docs/concepts/` essay until the reconciliation decisions below are approved.

> [!NOTE]
> **Interactive Decision Package Mapping (`.renders/decision-39-wasm.html`):** All `G1`–`G12` gaps, Round 1 locked `DECISIONS: T39` picks, `S1`–`S7` settled invariants, and the `3` remaining confirmation points map 1:1 to `14` interactive cards (`STORAGE_KEY = "t39-wasm-decisions-v2"`): `D1.1` (`G7`, Locked `A`), `D1.2` (`G6`, Locked `B`), **`D1.4`** (Multi-target layout follow-up — **Confirm**), `D1.3` (`G8` + `T36`, Locked `B`), `D2.1` (`G4`, Locked `A`), `D2.2` (`G5`, Locked `A`), `D2.3` (`G1`, Locked `A`), `D3.1` (`G3`, Locked `A`), `D3.2` (`publint --strict`, Locked `B`), `D3.3` (`G9`, Locked `A`), **`D3.4`** (`G12` lean CI setup — **Confirm**), `D4.1` (`G2`, Locked `A`), `D4.2` (`G10`, Locked `A`), and **`D4.3`** (`G11` `T13` `SECRETS.md` fix — **Confirm**).

### Disposition per Gap

| Gap | Proposed Path Forward | Disposition | Supporting Stage A Source & Cost Analysis |
| :--- | :--- | :--- | :--- |
| **G1: Broken example runner `wasm:pkg` cache check (Flow A · `D2.3:A`)** | Update `_examples.py.jinja:305` from `crates/wasm/pkg/package.json` to check built `index_bg.wasm` (+ JS entrypoint) matching the confirmed `D1.4` layout. | `Adopt (Locked D2.3: A)` | **Source:** `wasm-pack` `--no-pack` (`command/build.rs:381`) never writes `pkg/package.json`. **Cost:** 1 protected task template + snapshots. |
| **G2: Incomplete Renovate `"wasm-bindgen"` group (Flow B · `D4.1:A`)** | In `template/.config/mise/tasks/repo/gen.jinja:422-430`, expand `matchDepNames` to `["wasm-bindgen", "wasm-bindgen-test", "wasm-bindgen-futures", "js-sys", "web-sys", "github:wasm-bindgen/wasm-bindgen"]` with `"automerge": False`. | `Adopt (Locked D4.1: A)` | **Source:** Companion crate manifests all pin `wasm-bindgen = "=0.2.130"`. **Cost:** 1 protected task template + snapshots. |
| **G3: `tsc --noEmit` + `publint 0.3.25 --strict` (Flow A · `D3.1:A`, `D3.2:B`)** | Add `typescript: 6.0.3` & `publint: 0.3.25` to `pnpm-workspace.yaml.jinja` catalog when `'wasm' in enabled_blocks`; add `crates/wasm/tsconfig.json.jinja`; run `tsc --noEmit` in `wasm:test-int` after `wasm:pkg` (`D3.1:A`) and `publint --strict` in `wasm:build` (`D3.2:B`). | `Adopt (Locked D3.1: A, D3.2: B)` | **Source:** `automerge` (`tsc --noEmit`) & `oxc` (`publint`); `publint 0.3.25` validates conditional `exports` (`D1.2:B`). |
| **G4: Shared `[profile.release]` instead of Wasm size profile (Flow A · `D2.1:A`)** | Add `[profile.wasm-release]` (`opt-level = "s"` vs `"z"` benchmarked in Stage C, `lto = true`, `codegen-units = 1`) in root `Cargo.toml.jinja`, `wasm-opt = false` in `crates/wasm/Cargo.toml.jinja`, and `--profile wasm-release` in `blocks/wasm/mise.toml.jinja:57`. | `Adopt (Locked D2.1: A)` | **Source:** Rust/Wasm Code Size Guide (`code-size.md`) & `ruff` (`[profile.minimal-size]`). |
| **G5: `wasm:build` stale tarball glob & `wasm:lint` pre-release parsing (Flow A · `D2.2:A`)** | Clean stale `crates/wasm` `dist/*.tgz` before `pnpm pack` (preserving `T23`'s `README.md`/`LICENSE`/`NOTICE` checks), and parse `Cargo.lock` with `awk -F'"' '/^name = "wasm-bindgen"$/ { getline; print $2; exit }'`. | `Adopt (Locked D2.2: A)` | **Source:** `python:build` parity + clean SemVer pre-release handling. |
| **G6: Multi-target conditional `exports` layout (Flow A · `D1.2:B` -> `D1.4`)** | Replace single `--target web` + 2-line Node loader (`D1.2:B`), subject to confirming exact layout in **`D1.4`** (`A`: single `--target web` + thin Node ESM wrapper, vs `B`/`C`: multi-build `.cjs`/`.wasm`). | `Adopt (Locked D1.2: B; Confirm D1.4)` | **Source:** `wasm-bindgen` `--target nodejs` emits CommonJS, so `"type": "module"` + `publint --strict` require `D1.4` layout precision. |
| **G7: `wasm-pack 0.15.1` wrapper (Flows A & B · `D1.1:A`)** | Keep `wasm-pack 0.15.1` (`--no-pack --mode no-install`, `wasm-opt = false`). | `Keep (Locked D1.1: A)` | **Source:** Active under `wasm-bindgen/wasm-pack` (`v0.15.1`). |
| **G8: Adopt `tsify 0.5.8` + `T36` alignment (Flow A · `D1.3:B`)** | Replace manual `typescript_custom_section` with `tsify = { version = "0.5.8", default-features = false, features = ["js", "wasm-bindgen"] }`, drop unused direct `serde-wasm-bindgen` (`T36` `cargo machete`), and add `missing_docs` comments to `pub struct Stats`. Keep no `wee_alloc`/panic hook. | `Adopt (Locked D1.3: B)` | **Source:** `tsify 0.5.8` (`MIT OR Apache-2.0`, `crates.io`) + `T36` `cargo machete`/`missing_docs`. |
| **G9: ChromeDriver (CI-strict/local-skip) + Vitest Chromium (Flow A · `D3.3:A`)** | Keep dual browser testing flow (`blocks/wasm/mise.toml.jinja:34-48`). | `Keep (Locked D3.3: A)` | **Source:** Dual Rust Web API + consumer ESM verification. |
| **G10: Patch cooldown, direct OIDC `npm publish --provenance` & protected Stage C (Flow B · `D4.2:A`)** | Leave routine JS patch bumps to Renovate (`T14`), align on `T13`'s direct OIDC `npm publish --provenance` (`release.yml.jinja:460`), and authorize Stage C protected edits (or `.renders/t39-protected-patches.patch` if hook-gated, leaving `T38` patch untouched). | `Keep / Sign-Off (Locked D4.2: A)` | **Source:** `T13` (`release-workflows.md`) & `T36`–`T38` workflow. |
| **G11: Stale `--allow-stage-publish` in `repo/gen.jinja:706` (Flow B · `D4.3`)** | Update `template/.config/mise/tasks/repo/gen.jinja:706` `.github/SECRETS.md` npm checklist to direct OIDC Trusted Publisher for `release.yml` + `npm` environment, removing `--allow-stage-publish` (leaving `T38` L708 untouched). | `Confirm (D4.3)` | **Source:** `T13` switched `release.yml.jinja:460` to direct `npm publish --provenance`; `test_github_files.py:1363`. |
| **G12: Bare `ci.ci_setup()` & redundant CI Chromium install (Flow A · `D3.4`)** | Scope `ci.ci_setup(tools=...)` in `wasm-test-browser` (`functional.yml.jinja:44`) and `wasm-build` (`build.yml.jinja:17`), and skip `playwright install chromium` in `wasm:test-int` when `CI=true`. | `Confirm (D3.4)` | **Source:** Parity with `wasm-quality`, `wasm-test`, `node-quality`, and `rust-quality` under `T09/T10/T15` lean CI. |

### Planned Stage C System Changes *(11 Locked + 3 Confirmations Pending)*

> [!WARNING]
> **Protected Paths (`.config/agents.toml`):** Stage C touches templates rendering protected paths (`.config/mise/**`, `.github/renovate.json5`, `.github/SECRETS.md`, `.github/workflows/ci.yml`). Following `T36`–`T38`, if pre-edit hooks gate direct writes to `.config/mise/**` or CI templates, stage those hunks cleanly in `.renders/t39-protected-patches.patch` without modifying `.renders/t38-protected-patches.patch` (`repo/gen.jinja:708`).

- [ ] **D1.2:B + D1.4 (Multi-target `exports` layout — pending `D1.4` confirmation):** Update `crates/wasm/package.json.jinja`, `blocks/wasm/mise.toml.jinja`, `crates/wasm/README.md.jinja`, `examples/text-stats/ts/main.ts.jinja`, and tests for the confirmed multi-target ESM/`exports` topology.
- [ ] **D1.3:B (`tsify 0.5.8` + `T36` clean):** Add `tsify = { version = "0.5.8", default-features = false, features = ["js", "wasm-bindgen"] }` in root `Cargo.toml.jinja` + `crates/wasm/Cargo.toml.jinja`, replace manual `typescript_custom_section` in `src/lib.rs.jinja` with `#[derive(Serialize, Tsify)]` + `missing_docs` comments on `pub struct Stats`, and remove unused `serde-wasm-bindgen` (`T36` `cargo machete`).
- [ ] **G1 (`D2.3:A`):** Update `template/.config/mise/tasks/examples/_examples.py.jinja:305` to check the built `index_bg.wasm` path matching `D1.4`.
- [ ] **G2 (`D4.1:A`):** Expand `template/.config/mise/tasks/repo/gen.jinja:422-430` `"wasm-bindgen"` Renovate group to all 5 monorepo crates + mise CLI with `"automerge": False`.
- [ ] **G3 (`D3.1:A`, `D3.2:B`):** Add `typescript: 6.0.3` and `publint: 0.3.25` to `pnpm-workspace.yaml.jinja` when `'wasm' in enabled_blocks`; add `crates/wasm/tsconfig.json.jinja`; run `tsc --noEmit` in `wasm:test-int` and `publint --strict` in `wasm:build`.
- [ ] **G4 (`D2.1:A`):** Add `[profile.wasm-release]` (`opt-level = "s"` vs `"z"` benchmarked empirically in Stage C) + `crates/wasm/Cargo.toml.jinja` `wasm-opt = false` + `--profile wasm-release` in `wasm:pkg`.
- [ ] **G5 (`D2.2:A`):** Clean scoped `dist/*.tgz` before `pnpm pack` (preserving `T23` license checks) and parse `Cargo.lock` with `awk -F'"'`.
- [ ] **G11 (`D4.3` — pending confirmation):** Fix stale `--allow-stage-publish` in `template/.config/mise/tasks/repo/gen.jinja:706` to match `T13` direct OIDC `npm publish --provenance` + assert in `TestWasmBlock`.
- [ ] **G12 (`D3.4` — pending confirmation):** Scope `ci.ci_setup(tools=...)` in `blocks/wasm/ci/{functional,build}.yml.jinja` and guard CI `playwright install chromium` in `blocks/wasm/mise.toml.jinja`.
- [ ] Propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`, then verify `mise run check`, `mise run self --check`, `mise run test-int`, and `mise run test-renders`.

### Confirmation Points Before Stage C/D Execution (`D1.4`, `D3.4`, `D4.3`)

1. **Confirmation `D1.4` (`D1.2: B` + `D3.2: B` compatibility — exact multi-target package layout):** `wasm-pack --target nodejs` emits CommonJS (`require()`, synchronous, no `init()`), whereas `crates/wasm/package.json.jinja` sets `"type": "module"` and `D3.2: B` enables `publint --strict`:
   - *Option A (`★ Recommended`):* Single `--target web` build (`1× .wasm`) + thin `pkg/node.js` ESM wrapper (`readFileSync` + `initSync`, keeping `init()` as a no-op and auto-initializing exports so Node callers use zero boilerplate `import { analyze }` cleanly in ESM and pass `publint --strict`).
   - *Option B:* Dual `wasm-pack` output (`pkg/web/` ESM + `pkg/nodejs/` renamed `.cjs` + `.d.cts`, `2× .wasm` bytes, synchronous Node API).
   - *Option C:* Triple `wasm-pack` output (`pkg/{web,bundler,nodejs}`, `3× .wasm` bytes; bundler target needs `vite-plugin-wasm`/webpack Wasm loader).
   - *Option D:* Revert `D1.2` back to single `--target web` + documented 2-line Node loader.
2. **Confirmation `D3.4` (`G12` — lean CI job alignment matching `T09`/`T10`/`T15`):**
   - *Option A (`★ Recommended`):* Pass explicit `tools=` to `ci.ci_setup(...)` in `wasm-test-browser` (`node pnpm github:wasm-bindgen/wasm-pack github:wasm-bindgen/wasm-bindgen github:WebAssembly/binaryen`) and `wasm-build` (same + `npm:npm`), plus skip `playwright install chromium` in `wasm:test-int` when `CI=true` (since `functional.yml.jinja:49` runs `--with-deps chromium`).
   - *Option B:* Scope `ci.ci_setup(tools=...)` only; keep unconditional `playwright install`.
   - *Option C:* Keep bare `ci.ci_setup()` and unconditional install.
3. **Confirmation `D4.3` (`G11` — fix stale `--allow-stage-publish` in `repo/gen.jinja:706` left by `T13`):**
   - *Option A (`★ Recommended`):* Update line 706 to instruct configuring npm Trusted Publishing for `release.yml` and the `npm` environment (`npm publish --provenance`, no `--allow-stage-publish`), add a `TestWasmBlock` assertion, and leave `T38`'s L708 patch untouched.
   - *Option B:* Leave line 706 untouched and defer to `T34`.
4. **Informational Alignment Note (`D1.3: B` + `T36` Rust lints):** Adopting `tsify 0.5.8` (`default-features = false, features = ["js", "wasm-bindgen"]`) will drop direct `serde-wasm-bindgen` from `crates/wasm/Cargo.toml` so `cargo machete` passes (`T36`), and document `pub struct Stats` fields for `missing_docs`.

### Sign-Off Record

- **Decision Status:** `Approved (2026-11-30)`
- **Approved By:** Maintainer (`DECISIONS: T39`)
- **Date:** `2026-11-30`
- **Notes:** All 14 choices confirmed with `SETTLED_OVERRIDES: none` and `NOTES: none`: `D1.1: A`, `D1.2: B`, `D1.3: B`, `D1.4: A`, `D2.1: A`, `D2.2: A`, `D2.3: A`, `D3.1: A`, `D3.2: B`, `D3.3: A`, `D3.4: A`, `D4.1: A`, `D4.2: A`, `D4.3: A`, plus `S7` Stage D conceptual guide directive.

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied Directly (`template/`, `blocks/`, `tests/`, regenerated `tests/snapshots/`):**
  - `template/{% if 'rust' in enabled_blocks %}Cargo.toml{% endif %}.jinja`: switched `wasm` demo deps to `serde` (`derive`) + `tsify = { version = "0.5.8", default-features = false, features = ["js", "wasm-bindgen"] }`, removed unused `serde-wasm-bindgen`/`js-sys`, and added `[profile.wasm-release]` (`inherits = "release"`, `opt-level = "z"`, `lto = true`, `codegen-units = 1`).
  - `template/{% if 'node' in enabled_blocks %}pnpm-workspace.yaml{% endif %}.jinja`: added `publint: 0.3.25` (`wasm`) and included `typescript: 6.0.3` whenever `wasm`, `web`, or `contract` is enabled.
  - `template/{% if enabled_blocks | select('in', ['cli', 'python-ext', 'wasm']) | list %}crates{% endif %}/{% if 'wasm' in enabled_blocks %}wasm{% endif %}/`:
    - `Cargo.toml.jinja`: switched demo dep to `tsify.workspace = true`, kept `[package.metadata.wasm-pack.profile.release] wasm-opt = false` (relying on `--no-opt` for `wasm-release` without unknown-key warnings).
    - `src/lib.rs.jinja`: replaced manual `typescript_custom_section` + `unchecked_return_type` with documented `pub struct Stats` deriving `Serialize, Deserialize, Tsify` and leak-free `Result<Ts<Stats>, JsError>` return (`tsify 0.5.8` deprecated `#[tsify(into_wasm_abi)]` due to `madonoharu/tsify#65`).
    - `tests/web.rs.jinja` & `tests/package.test.ts.jinja`: updated unit assertions for `Ts<Stats>` round-tripping and annotated `const stats: wasm.Stats`.
    - `package.json.jinja`, `tsconfig.json.jinja`, `README.md.jinja`, and `template/examples/.../text-stats/ts/main.ts.jinja`: configured conditional multi-target ESM (`"node": {"types": "./pkg/node.d.ts", "default": "./pkg/node.js"}` + `"default"`), `"sideEffects": ["./pkg/node.js"]`, `publint`/`typescript` devDependencies, strict `tsconfig.json`, and zero-boilerplate Node ESM examples.
  - `blocks/wasm/{mise.toml,ci/functional.yml,ci/build.yml}.jinja`: tightened `wasm:lint` `Cargo.lock` parsing (`awk -F'"'`), switched `wasm:pkg` to `--profile wasm-release --no-opt` + `pkg/node.{js,d.ts}` emission, added `tsc --noEmit` and `CI != "true"` Playwright guard in `wasm:test-int`, added `publint --strict` and scoped `rm -f dist/...*.tgz` in `wasm:build`, and scoped `ci.ci_setup(tools=...)` in `wasm-test-browser` and `wasm-build`.
  - `tests/integration/test_render_structure.py` (`TestWasmBlock`) & `tests/renders/test_render_verbs.py` (`TestWasmVerbs`): updated structural and tarball checks; refreshed `tests/snapshots/` (`mise run self`, `gen`, `format`, `snapshots`).
- **Applied via Maintainer Patch (`.renders/t39-protected-patches.patch` — applied & synced via `mise run self && mise run snapshots`):**
  - `template/.config/mise/tasks/examples/_examples.py.jinja`: fixed stale `pkg/package.json` cache check to verify `index_bg.wasm`, `index.js`, and `node.js`.
  - `template/.config/mise/tasks/repo/gen.jinja`: expanded `"wasm-bindgen"` Renovate group across all 5 companion crates + CLI with `"automerge": False` (`L422–439`), and fixed stale `--allow-stage-publish` npm `.github/SECRETS.md` guidance (`L712–718`, leaving PyPI lines untouched for `T38`).
  - Dependent assertions in `tests/integration/test_{github_files,render_structure}.py` applied cleanly alongside the protected task hunks.
- **Empirical Findings & Benchmarks (`.renders/polyglot`):**
  - `opt-level = "z"` vs. `"s"` post-`wasm-opt -Oz`: **`57,535` bytes (`"z"`) vs. `59,914` bytes (`"s"`)** (`-2,379` bytes; `14,384` bytes after `template:strip`) within the `131,072`-byte budget.
  - All rendered `crates/wasm` checks passed (`wasm:lint`, `wasm:test-unit` 2/2, `tsc --noEmit`, `wasm:build` `publint v0.3.25` clean tarball, Node `examples/text-stats/ts`, `wasm:test-int` Vitest Playwright Chromium 2/2, `cargo machete --with-metadata crates/wasm` 0 unused, and clean `template:strip` build).
- **Checks Run:** `mise run render polyglot` verbs, `mise run self --check`, `mise run check`, `uv run pytest tests/integration/test_render_structure.py -k wasm`, and post-patch `tests/integration/test_github_files.py -k "renovate or secrets or npm"`.

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/blocks/wasm.md` *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile; aligned with `S7` general/newcomer guidance, `tsify::Ts<T>`, `wasm-pack --no-opt`, and empirical `opt-level = "z"` results)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, [PRD](../docs-deep-dives-prd.md) (`T39` -> `Done`, `35 / 44`)
- **Verification Results:**
  - [x] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`)
  - [x] `mise run format --check && mise run check`
  - [x] `mise run docs:build`, `mise run docs:links`, and `mise run docs:prose` (`0` Vale errors)
  - [x] `mise run self --check` and `.renders/t39-protected-patches.patch` applied + propagated via `mise run self && mise run snapshots`

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
