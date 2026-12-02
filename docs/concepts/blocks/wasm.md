---
title: "The wasm Block: wasm-bindgen, wasm-opt, and npm"
description: "How Rust-to-WebAssembly libraries ship one compact multi-target ESM package for browsers, bundlers, and Node with Rust-derived types, strict export checks, size budgets, and OIDC publishing."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# The `wasm` Block: `wasm-bindgen`, `wasm-opt`, and npm

Publishing a Rust library to npm as WebAssembly connects two ecosystems whose defaults pull in opposite directions: Cargo compiles and tests Rust crates for `wasm32-unknown-unknown`, while npm expects zero-boilerplate ESM entrypoints, strict `exports` maps, accurate TypeScript declarations, and compact binaries that load cleanly across browsers, bundlers, and Node. Without explicit coordination across both toolchains, routine dependency bumps cause version skew between Rust macro crates and host CLIs, unpinned optimizers fail on Baseline Wasm instructions emitted by modern `rustc`, hand-written `.d.ts` comments drift from Rust signatures, and multi-target builds either double binary weight or break across runtimes.

- **Single binary, multi-target ESM entrypoint:** Building once with `wasm-pack --target web` (`wasm-opt` handled separately) pairs one shared `.wasm` binary with a small Node ESM wrapper under conditional `exports`, so browser apps load lazily via `await init()` while Node callers import exports directly with zero boilerplate.
- **Compiler-verified types and strict optimization:** Deriving declarations in Rust with `tsify` (`Ts<T>`), stripping dead code via `[profile.wasm-release]` and pinned `binaryen` `wasm-opt -Oz`, and enforcing `tsc --noEmit` plus `publint --strict` catches ABI, declaration, and `package.json` regressions before packing.
- **Lockstep upgrades and OIDC releases:** Exact crate-to-CLI version checks (`wasm:lint`), synchronized Renovate groups across the `wasm-bindgen` crate family, dual browser/Node verification, and direct OIDC `npm publish --provenance` keep maintenance and releases predictable end to end without static tokens.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Contributors, maintainers, and Rust/TypeScript engineers learning how production Rust-to-WebAssembly npm packaging works, adopting these patterns in external repositories, or extending the WebAssembly crate internally.
> - **Reference Surface:** `crates/wasm/{Cargo.toml,package.json,tsconfig.json,README.md,vitest.config.ts,src/lib.rs,tests/{web.rs,node.test.mjs,package.test.ts}}`, root `Cargo.toml`, `pnpm-workspace.yaml`, `rust-toolchain.toml`, `.config/mise/conf.d/wasm.toml`, `blocks/wasm/`, `.github/workflows/{ci,release}.yml`, `.github/renovate.json5`, `.github/SECRETS.md`, and `examples/text-stats/{ts,web}/`.
> - **Standards & Specifications:** [W3C WebAssembly 3.0](https://webassembly.org/news/2025-09-17-wasm-3.0/), [`rustc` `wasm32-unknown-unknown` target spec](https://raw.githubusercontent.com/rust-lang/rust/master/compiler/rustc_target/src/spec/targets/wasm32_unknown_unknown.rs), [`wasm-bindgen`](https://github.com/wasm-bindgen/wasm-bindgen/releases/tag/0.2.130) ([deployment reference](https://raw.githubusercontent.com/wasm-bindgen/wasm-bindgen/main/guide/src/reference/deployment.md)), [`wasm-pack`](https://github.com/wasm-bindgen/wasm-pack/releases/tag/v0.15.1), [`binaryen` `wasm-opt`](https://github.com/WebAssembly/binaryen/releases/tag/version_133) ([default Wasm features](https://raw.githubusercontent.com/WebAssembly/binaryen/main/src/wasm-features.h)), [`tsify`](https://crates.io/crates/tsify), [`publint`](https://raw.githubusercontent.com/publint/publint/master/README.md), [Vitest Browser Mode](https://raw.githubusercontent.com/vitest-dev/vitest/main/docs/guide/browser/index.md), and [npm Trusted Publishing](https://docs.npmjs.com/trusted-publishers).

## Why Rust-to-WebAssembly Packages Break

Teams shipping a compiled Wasm npm package from a Rust workspace routinely encounter four cross-ecosystem failure modes:

1. **Macro crate and CLI schema mismatches:** `wasm-bindgen` embeds an internal [`SCHEMA_VERSION`](https://raw.githubusercontent.com/wasm-bindgen/wasm-bindgen/main/crates/shared/src/lib.rs) shared between its procedural macro crate and host CLI ([`wit/mod.rs`](https://raw.githubusercontent.com/wasm-bindgen/wasm-bindgen/main/crates/cli-support/src/wit/mod.rs)), while companion crates such as `wasm-bindgen-test`, `wasm-bindgen-futures`, and `js-sys` pin exact `=X.Y.Z` bounds. Updating Cargo independently of the host binary breaks JS glue generation at build time.
2. **Runtime split between browsers and Node:** Browsers instantiate WebAssembly via `fetch()` against a URL, whereas Node rejects `file://` URLs inside `fetch()`. Naive `--target web` packages force Node callers to read bytes manually from disk before invoking `init({ module_or_path })`, while naive `--target bundler` packages fail in unbundled browsers or vanilla ESM Node scripts.
3. **Hidden `wasm-opt` feature errors and bloat:** Since Rust `1.82.0`, `wasm32-unknown-unknown` enables `multivalue` and `reference-types` alongside `sign-ext` and `bulk-memory` by default ([Rust `RELEASES.md`](https://raw.githubusercontent.com/rust-lang/rust/master/RELEASES.md)), whereas `binaryen`'s standalone `wasm-opt` still assumes `FeatureSet::Default = SignExt | MutableGlobals` ([`src/wasm-features.h`](https://raw.githubusercontent.com/WebAssembly/binaryen/main/src/wasm-features.h)). Relying on `wasm-pack`'s auto-downloaded optimizer breaks offline or air-gapped builds, and omitting explicit feature flags fails during optimization.
4. **Silent type and `package.json` export drift:** Duplicating TypeScript interfaces in raw string custom sections hides signature mismatches behind `unchecked_return_type` casts, while out-of-order `exports` conditions break strict TypeScript `moduleResolution` or `pnpm`/`node` ESM resolution without throwing until consumers install the published tarball.

## Architecture and Lifecycle Overview

The `wasm` block turns a workspace core crate (`crates/core`) into one multi-target ESM package under `crates/wasm/`, sitting simultaneously inside Cargo's Rust workspace and `pnpm`'s JavaScript workspace:

```mermaid
flowchart LR
    core["Cargo Workspace and crates/core"] --> crate["crates/wasm Rust Binding with tsify"]
    crate --> wasmpack["wasm-pack --target web and wasm-release"]
    wasmpack --> wasmopt["Pinned wasm-opt -Oz and Size Budget"]
    wasmopt --> pkgdir["crates/wasm/pkg plus node.js ESM Wrapper"]
    pkgdir --> verify["tsc --noEmit, Vitest Chromium, publint --strict"]
    verify --> npmrel["Packed npm Tarball and OIDC Provenance Publish"]
```

Each layer owns one cross-language boundary so contributors run uniform workspace verbs without per-tool glue:

| Layer | Key Files & Tasks | Design Responsibility |
| :--- | :--- | :--- |
| **Dual Workspace Binding** | Root `Cargo.toml`, `pnpm-workspace.yaml`, `crates/wasm/{Cargo.toml,package.json}` | Compiles a `cdylib` + `rlib` crate marked `publish = false` on Cargo alongside a scoped `"type": "module"` npm manifest joined to root lockfiles (`Cargo.lock`, `pnpm-lock.yaml`). |
| **Pinned Toolchain & Sync** | `rust-toolchain.toml`, `.config/mise/conf.d/wasm.toml`, `.github/renovate.json5` | Targets `wasm32-unknown-unknown`, pins `wasm-pack` (`0.15.1`), `wasm-bindgen` (`0.2.130`), and `binaryen` (`version_133`), verifies exact CLI/crate equality in `wasm:lint`, and groups Renovate updates across the full `wasm-bindgen` family. |
| **Single-Build Multi-Target ESM** | `src/lib.rs`, `wasm:pkg`, `crates/wasm/package.json` | Emits TypeScript types from Rust structs via `tsify` (`Ts<T>`), builds once with `wasm-pack --target web --no-opt`, runs pinned `wasm-opt -Oz`, and adds thin `pkg/node.js` + `pkg/node.d.ts` wrappers under conditional `exports["."]` (`node` + `default`). |
| **Runtime, Type & Package Verification** | `tsconfig.json`, `vitest.config.ts`, `tests/{web.rs,node.test.mjs,package.test.ts}`, `wasm:{test-unit,test-int,build}` | Tests Wasm logic on `wasm32` in Node and headless Chrome, exercises `./pkg/node.js` directly in Node (`node --test`), type-checks consumer signatures with `tsc --noEmit`, exercises the packed ESM module in Playwright Chromium via Vitest, and validates `exports`/`files` with `publint --strict`. |
| **Tarball Hygiene & OIDC Release** | `release:stamp`, `wasm:build`, `.github/workflows/release.yml`, `.github/SECRETS.md` | Verifies packed tarballs contain `README.md`, `LICENSE`, `NOTICE`, and `pkg/` only, embeds `SHA256SUMS` + SPDX SBOM attestations, and publishes with direct OIDC `npm publish --provenance` after `release` environment approval. |

## Core Design Pillars

### 1. Dual Workspace Ownership and Lockstep Version Discipline

Isolating the binding under `crates/wasm/` lets the library share pure-Rust algorithms in `crates/core/` without coupling core Rust crates to JavaScript dependencies:

- **Dual Cargo `crate-type` without crates.io leakage:** Setting `crate-type = ["cdylib", "rlib"]` paired with `publish = false` lets native workspace builds and `wasm-bindgen-test` targets link the binding as a Rust library while emitting the `.wasm` binary for npm ([the Rust block](./rust.md) manages shared lints and dependencies).
- **Exact `wasm-bindgen` lock check and grouped Renovate bumps:** Running `wasm:lint` runs `cargo clippy --target wasm32-unknown-unknown --all-targets --locked -- -D warnings` and parses `Cargo.lock` cleanly (`awk -F'"' '/^name = "wasm-bindgen"$/ { getline; print $2; exit }'`) to enforce equality with `wasm-bindgen --version`. Because `wasm-bindgen`, `wasm-bindgen-test`, `wasm-bindgen-futures`, `js-sys`, and `web-sys` are released together with strict `=X.Y.Z` pins, Renovate's `"wasm-bindgen"` rule (`automerge: false`) moves all five crates plus `github:wasm-bindgen/wasm-bindgen` in one pull request.
- **Thin core dependencies:** Excluding heavy Wasm legacy helpers (`wee_alloc`, archived under [`rustwasm`](https://blog.rust-lang.org/inside-rust/2025/07/21/sunsetting-the-rustwasm-github-org/), and unconditional panic hooks) keeps `.wasm` size small and avoids unsound allocators. Workspace examples (`examples/*/ts`, `examples/*/web`) depend on the workspace npm package via `"workspace:*"` so CI exercises the real package graph.

### 2. Single-Binary Multi-Target ESM and Rust-Derived TypeScript Types

Rather than publishing two copies of the `.wasm` binary (`--target bundler` plus `--target nodejs`) or forcing Node consumers to manually read binary files from disk, the package builds once and exposes runtime-conditional ESM entrypoints:

- **One `.wasm` binary with zero-boilerplate browser and Node entrypoints:** Calling `wasm-pack build --profile wasm-release --target web --out-dir pkg --out-name index --no-pack --no-opt` generates standard ESM bindings in `pkg/index.js`. Immediately afterward, `wasm:pkg` writes a thin `pkg/node.js` wrapper (plus `pkg/node.d.ts`) that synchronously instantiates `pkg/index_bg.wasm` via `readFileSync(new URL("./index_bg.wasm", import.meta.url))` + `initSync(...)`, re-exports every named export, and provides an async no-op default `init()` for cross-runtime caller parity.
- **Strict conditional `exports` and targeted `sideEffects`:** In `crates/wasm/package.json`, `"exports["."]` places `"node"` (`types` first, then `default: "./pkg/node.js"`) ahead of `"default"` (`types` first, then `default: "./pkg/index.js"`). Setting `"sideEffects": ["./pkg/node.js"]` preserves full tree-shaking for browser bundlers loading `pkg/index.js` while protecting `pkg/node.js`'s top-level `initSync` instantiation when bundlers target Node, and `"./index_bg.wasm"` stays exported as a subpath escape hatch.
- **Leak-free Rust-derived TypeScript declarations (`tsify`):** Instead of maintaining hand-written `typescript_custom_section` strings alongside `unchecked_return_type`, public JS structs derive `Serialize` and `Tsify` (`default-features = false, features = ["js", "wasm-bindgen"]` so `tsify` drives `serde-wasm-bindgen` cleanly without duplicate direct dependencies under `cargo machete`). Returning `Result<Ts<Stats>, JsError>` via `.into_ts()?` avoids `#[tsify(into_wasm_abi)]`—which the `tsify` maintainers deprecated because serialization errors inside `FromWasmAbi`/`IntoWasmAbi` unwind past cleanup frames and leak linear memory—while emitting identical `export interface Stats` JSDoc declarations into `pkg/index.d.ts`.

### 3. Deterministic Size Optimization and Hard Budgets

Wasm payload size directly impacts browser download and compile latency, especially when downstream consumers bundle multiple dependencies:

- **Dedicated `[profile.wasm-release]` over shared native release flags:** Root `Cargo.toml` defines `[profile.wasm-release]` inheriting from `[profile.release]` with `opt-level = "z"`, `lto = true`, and `codegen-units = 1`, keeping CLI (`[profile.dist]`) and workspace defaults untouched while shrinking dead Wasm functions before post-processing. Empirical measurement on the generated `crates/wasm` binding shows `[profile.wasm-release]` with `opt-level = "z"` followed by `wasm-opt -Oz` yields `57,535` bytes compared with `59,914` bytes under `opt-level = "s"` (a `2,379`-byte reduction).
- **Pinned `wasm-opt -Oz` with explicit Baseline feature flags:** Passing `--no-opt` (and `[package.metadata.wasm-pack.profile.release] wasm-opt = false`) ensures `wasm-pack` never downloads unpinned external binaries. `wasm:pkg` then runs `mise`'s pinned `binaryen` `wasm-opt` (`version_133`, clear of [`CVE-2025-14956`](https://github.com/WebAssembly/binaryen/releases/tag/version_133)) with `--enable-bulk-memory --enable-mutable-globals --enable-nontrapping-float-to-int --enable-sign-ext --enable-reference-types --enable-multivalue`, matching modern `rustc`'s default Baseline feature set ([Rust `1.82.0+`](https://raw.githubusercontent.com/rust-lang/rust/master/RELEASES.md)).
- **Explicit byte budget gate (`WASM_SIZE_BUDGET`):** Every `wasm:pkg` run measures `pkg/index_bg.wasm` and fails if the compressed module exceeds `131,072` bytes (`128 KiB`), preventing silent size regressions from reaching releases while remaining clean after demo stripping (`14,384` bytes stripped).

### 4. Multi-Runtime Verification and OIDC Releases

Because WebAssembly bugs often manifest only at JS glue boundaries, browser loaders, or strict TypeScript consumers, four complementary checks guard every pull request across staged [CI jobs](../workflows/ci-pipeline-and-pr-checks.md):

- **Layer 1 & 2 (`wasm:lint` and `wasm:test-unit`):** `wasm-quality` verifies `clippy` on `wasm32-unknown-unknown` and exact `wasm-bindgen` pin alignment; `wasm-test` runs `wasm-pack test --node` across the configured `node_lts` matrix.
- **Layer 3 (`wasm:test-int` — ChromeDriver + `tsc` + Vitest Chromium):** Locally and in `wasm-test-browser`, `wasm:test-int` drives `WASM_BINDGEN_USE_BROWSER=1 wasm-pack test --headless --chrome` (strictly failing in CI if `chromedriver` is missing, skipping gracefully with a clear notice on developer laptops without one), builds `pkg/`, runs strict `pnpm --dir crates/wasm exec tsc --noEmit` against `crates/wasm/tsconfig.json` (`pkg/**/*.d.ts` and `tests/**/*.ts`), installs Chromium locally when `CI != "true"` (CI installs `--with-deps chromium` once), and executes real-browser package tests in Vitest Browser Mode (`@vitest/browser-playwright`).
- **Layer 4 (`wasm:build` — `publint --strict`, tarball audit, and OIDC provenance):** Before packing into `dist/`, `wasm:build` removes stale tarballs for the package, runs `pnpm --dir crates/wasm exec publint --strict` to verify ESM fields and conditional `exports` order, packs via `pnpm pack`, and checks that `package/README.md`, `package/LICENSE`, and `package/NOTICE` exist inside the archive without leaking `src/` or `tests/`. CI dry-runs `npm publish --dry-run ./dist/*.tgz`, while [release workflows](../workflows/release-workflows.md) stamp `package.json`, attach SLSA provenance and SPDX attestations alongside immutable GitHub Releases, and publish via direct OIDC `npm publish --provenance --access public` inside an approval-gated `npm` environment (`release.yml` Trusted Publisher checklist in `.github/SECRETS.md`).

## Trade-Offs and Alternatives

| Design Area | `wasm` Block Approach | Notable Alternatives | Rationale & Trade-Off |
| :--- | :--- | :--- | :--- |
| **Build orchestrator** | Pinned `wasm-pack` (`0.15.1`, `--no-pack --no-opt --mode no-install`) | Direct `cargo build` + `wasm-bindgen` CLI scripts or `cargo-component` / `wit-bindgen` | Reuses tested `wasm-bindgen-test` Node/Chrome orchestration with minimal script code while avoiding unpinned downloads; assumes JS host environments (`wasm32-unknown-unknown`) rather than WASI Component Model runtimes (`wasm32-wasip2`/`wasip3`). |
| **Runtime targeting** | Single `--target web` build (`1x .wasm`) + thin `pkg/node.js` ESM wrapper | Dual `--target bundler` + `--target nodejs` (`2x .wasm`), CJS dual package, or [`--target module`](https://raw.githubusercontent.com/wasm-bindgen/wasm-bindgen/main/guide/src/reference/deployment.md) | Ships half the tarball bytes, gives browsers lazy async init and Node zero-boilerplate ESM imports, and stays ESM-only; assumes modern Node `>=20` ESM consumers and browsers. |
| **TypeScript & ABI conversion** | `tsify` (`0.5.8`, `Ts<T>`) with `tsc --noEmit` | Manual `typescript_custom_section` + `unchecked_return_type`, or `#[tsify(into_wasm_abi)]` | Generates JSDoc-documented `.d.ts` directly from Rust structs and prevents heap leaks on conversion errors; wraps returned structs in `Ts<Stats>` instead of raw ABI traits. |
| **Size tuning** | `[profile.wasm-release]` (`opt-level = "z"`) + pinned `wasm-opt -Oz` + `128 KiB` cap | `opt-level = "s"`, `wee_alloc`, or omitting post-link optimization | Keeps `[profile.release]` tuned for native speed while shrinking `.wasm` deterministically without unmaintained allocators (`RUSTSEC-2022-0054`); benchmark `"s"` vs. `"z"` when workloads become loop-heavy. |
| **Package & browser QA** | `wasm-bindgen-test` (Node + ChromeDriver), `tsc`, Vitest Playwright Chromium, `publint --strict` | `jsdom`-mocked unit tests or manual `npm pack` smoke checks | Exercises real Chromium WebAssembly streaming, strict consumer types, and npm export resolution rules before merge; requires Chromium binaries in CI (`wasm-test-browser`). |

> [!WARNING]
> **When to Adapt These Defaults**
> Compute-intensive bindings dominated by tight inner loops may execute faster under `opt-level = "s"` (and `binaryen` `-Os`) than `"z"`; benchmark both binary size and throughput on realistic inputs before raising `WASM_SIZE_BUDGET` or changing optimization levels. Likewise, repositories targeting server-side WASI hosts rather than JS browsers and Node should build `wasm32-wasip2`/`wasm32-wasip3` components with [`wit-bindgen`](https://github.com/bytecodealliance/wit-bindgen) instead of `wasm-bindgen`, and repositories needing CommonJS `require()` compatibility for legacy Node callers can add a thin CJS entrypoint alongside ESM and verify it with `publint --strict`.

## Adopting Externally and Extending Internally

### Adopting Outside `markurtz/hello-agentic`

You can apply this single-binary Rust-to-npm packaging pattern in any existing Cargo + JavaScript workspace:

1. **Separate the binding crate and lock the toolchain:** Give the Wasm crate `crate-type = ["cdylib", "rlib"]` and `publish = false`, define `[profile.wasm-release]` in the workspace root (`opt-level = "z"`, `lto = true`, `codegen-units = 1`), and check in a script matching your `Cargo.lock` `wasm-bindgen` pin to the installed CLI binary (`--no-opt` + pinned `wasm-opt -Oz` with explicit Baseline target flags).
2. **Expose conditional ESM exports with compiler-checked types:** Annotate exported data types with `#[derive(Serialize, Tsify)]` returning `Result<Ts<T>, JsError>`, emit a thin `pkg/node.js` wrapper around `initSync` beside `pkg/index.js`, order `exports["."]` with `"node"` (`types` -> `default`) before `"default"` (`types` -> `default`), and verify every build with `tsc --noEmit` and `publint --strict`.
3. **Publish without static tokens:** Configure an npm Trusted Publisher bound to your release workflow and approval-gated `npm` environment, check `README.md`/`LICENSE`/`NOTICE` presence inside `npm pack` archives, and publish via `npm publish --provenance`.

### Extending Internally in `markurtz/hello-agentic`

When adding new WebAssembly APIs or expanding `crates/wasm/` in a generated repository:

- **Export new Rust functions cleanly:** Keep domain logic in `crates/core/`, mirror JS input/output structs in `crates/wasm/src/lib.rs` with doc comments on every `pub` type and field (`missing_docs` and `unsafe_code = "forbid"` apply workspace-wide), return `Result<Ts<T>, JsError>`, and add parity tests in both `crates/wasm/tests/web.rs` and `crates/wasm/tests/package.test.ts` (keeping sample code fenced inside `# >>> hello-agentic:demo` markers if your repo retains template stripping).
- **Keep CI, size budgets, and licensing aligned:** Run `mise run wasm:lint`, `mise run wasm:test-unit`, `mise run wasm:test-int`, and `mise run wasm:build` after changes; adjust `WASM_SIZE_BUDGET` only intentionally when legitimate functionality grows the `.wasm` payload; and keep all workspace JS tools inside `pnpm-workspace.yaml`'s `catalog:` with matching CI `tools` lists in `blocks/wasm/ci/`.

## See Also

- [The `rust` Block: Workspaces, Policy, and Release Gates](./rust.md)
- [The `cli` Block: Thin Binaries and Cross-Platform Releases](./cli.md)
- [The `python-ext` Block: PyO3, Maturin, and `abi3`](./python-ext.md)
- [The Staged CI Pipeline and PR Gate](../workflows/ci-pipeline-and-pr-checks.md)
- [Release Engineering and Trusted Publishing](../workflows/release-workflows.md)
- [Dependency Automation, Cooldowns, and Update Pipelines](../workflows/dependency-automation.md)
- [Licensing, REUSE 3.3, SPDX, and `NOTICE`](../tooling/licensing-reuse-and-notices.md)
