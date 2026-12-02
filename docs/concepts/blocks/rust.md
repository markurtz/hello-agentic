---
title: "The rust Block: Workspaces, Policy, and Release Gates"
description: "How markurtz/hello-agentic organizes single-crate and polyglot Rust workspaces with pinned toolchains, cargo-deny policy enforcement, fast nextest verification, MSRV compatibility, and OIDC publishing."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# The `rust` Block: Workspaces, Policy, and Release Gates

Rust workspaces become brittle as repositories grow across binary utilities, Python or WebAssembly bindings, and desktop shells: crate manifests duplicate dependency pins and lint levels, local stable compilers drift away from supported consumer versions, license allowlists diverge between dependency scanners and third-party notices, and breaking API changes reach crates.io unnoticed. The `rust` block closes those gaps behind one shared Cargo workspace (`Cargo.toml`), deterministic tool pins, and uniform `mise` verbs run identically locally and inside GitHub Actions.

- **One workspace manifest across repository shapes:** A shared root `Cargo.toml` centralizes `[workspace.package]`, `[workspace.dependencies]`, `edition = "2024"`, `resolver = "3"`, and `[workspace.lints]` across both Rust-first root packages and polyglot `crates/` layouts.
- **Separate contributor and consumer guarantees:** An exact stable pin in `rust-toolchain.toml` keeps developer tooling deterministic while `rust-version` enforces consumer MSRV across `--feature-powerset` alongside tag-baseline SemVer checks in CI.
- **Defense-in-depth supply-chain and quality gates:** Seven-day publish cooldowns, hardened `.config/deny.toml` policy rules from one shared SPDX list, process-isolated `cargo-nextest` execution, strict `rustdoc` builds, and zero-cache OIDC publishing cover development through release without third-party SaaS tokens.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Contributors, maintainers, and platform engineers looking to understand, apply externally, or extend this template's Rust workspace and CI design.
> - **Reference Surface:** `Cargo.toml`, `includes/rust.jinja`, `rust-toolchain.toml`, `.cargo/config.toml`, `.config/{deny,about,nextest}.toml`, `blocks/rust/{block.toml,mise.toml.jinja,tools.toml.jinja,ci/*.yml.jinja}`, `crates/core/` (or `src/`), and `.agents/skills/rust/SKILL.md`.
> - **Standards and Specifications:** [Cargo Workspaces Reference](https://doc.rust-lang.org/cargo/reference/workspaces.html), [Cargo Dependency Resolver `3`](https://doc.rust-lang.org/cargo/reference/resolver.html), [rustup Toolchain Overrides](https://rust-lang.github.io/rustup/overrides.html), [rustdoc Lints](https://doc.rust-lang.org/rustdoc/lints.html), [`cargo-deny` Configuration](https://embarkstudios.github.io/cargo-deny/), and [crates.io Trusted Publishing](https://blog.rust-lang.org/2026/01/21/crates-io-development-update/).

## Why Rust Workspaces and Policies Drift

Multi-crate Rust repositories commonly fail along four seams when configuration grows ad hoc:

1. **Divergent crate settings and unpinned contributor compilers:** Without workspace inheritance, member crates accumulate mismatched editions, dependency versions, and Clippy rules, while floating `channel = "stable"` toolchains let bundled Cargo security fixes such as the [Rust `1.96.1` `libssh2` patch](https://blog.rust-lang.org/2026/06/30/Rust-1.96.1/) or new Clippy lints vary unpredictably across laptops and CI runners.
2. **Permissive dependency ingestion and reactive-only checks:** Incidents such as the September `2025` [`faster_log` and `async_println` typosquatting attack](https://blog.rust-lang.org/2025/09/24/crates.io-malicious-crates-fasterlog-and-asyncprintln/)—where malicious crates impersonated popular libraries to exfiltrate private keys before advisories existed—show why repositories need proactive publish-age cooldowns in addition to RustSec scanners.
3. **Accidental public API breaks across workspace releases:** An empirical study of the top `1,000` crates.io packages by [Predrag Gruevski](https://predr.ag/blog/semver-in-rust-tooling-breakage-and-edge-cases/) found that more than `1` in `6` crates accidentally broke SemVer at least once (roughly `1` in `31` releases), often through subtle auto-trait or re-export changes human review misses.
4. **Disconnected license lists and slow or inconsistent test runners:** Maintaining separate SPDX allowlists for CI enforcement and release notices guarantees drift, while default `cargo test` lacks process isolation and consistent CI flaky-test reporting.

## Architecture and Lifecycle Overview

The `rust` block connects workspace configuration, local `mise` tasks, and the four-stage CI pipeline so developers run the exact checks enforced on pull requests and release tags:

```mermaid
flowchart LR
    cfg["Cargo.toml, rust-toolchain.toml, .cargo/config.toml"] --> qual["Stage 1 rust-quality format lint security"]
    qual --> func["Stage 2 rust-test and rust-compat MSRV powerset semver"]
    func --> bld["Stage 3 rust-build release check and packaging"]
    bld --> doc["Post-E2E docs-build strict rust:docs"]
    doc --> rel["Release tag stamp, cargo-about, OIDC crates.io"]
```

Each stage enforces a specific invariant cleanly across single-package Rust repositories and polyglot workspaces:

| Layer | Enforcing File / Task | Design Responsibility |
| :--- | :--- | :--- |
| **Workspace and Lints** | `Cargo.toml`, `includes/rust.jinja` | Centralizes `[workspace.package]`, `[workspace.dependencies]`, `edition = "2024"`, `resolver = "3"`, and strict workspace Rust, rustdoc, and Clippy lints. |
| **Toolchain and MSRV** | `rust-toolchain.toml`, `rust:compat`, `rust:semver` | Pins exact stable tools (`rustfmt`, `clippy`, `llvm-tools-preview`) separately from consumer `rust-version` MSRV checks across feature combinations and `v*` tag SemVer baselines. |
| **Supply Chain and Notices** | `.cargo/config.toml`, `.config/{deny,about}.toml` | Enforces 7-day Cargo cooldowns, RustSec/unmaintained/unsound/std-replacement policies, and one shared 11-license SPDX allowlist verified identically in `rust-quality` and `release:notices`. |
| **Verification and Docs** | `rust:test-unit`, `rust:test-int`, `rust:cov`, `rust:docs` | Runs cadence-filtered `cargo-nextest` suites, doctests, PR `diff-cover` and nightly `cargo-llvm-cov` ratchets, strict `RUSTDOCFLAGS="-D warnings"` builds, and optional fuzzing/benchmarks. |
| **Packaging and Release** | `rust:build`, `release:stamp`, `release.yml` | Builds release targets, verifies `cargo publish --dry-run` plus `README.md`/`LICENSE`/`NOTICE` packaging, stamps git tags at release time, and publishes cache-free via OIDC. |

## Core Design Pillars

### 1. Single Workspace Across Dual Layouts

A shared macro (`includes/rust.jinja`) keeps crate conventions uniform whether Rust owns the repository root (`primary = rust`) or powers a polyglot stack alongside Python, Node, or web apps:

- **Root package vs. virtual workspace:** When `primary = rust`, the root `Cargo.toml` defines `[workspace]` alongside `[package]` (`src/`, `tests/`, `benches/`, `fuzz/`), keeping crate paths short. In polyglot repositories, root `Cargo.toml` acts as a virtual workspace (`crates/*` plus demo `examples/*/rust` legs) anchored around `crates/core/`, preventing root clutter while sharing one `Cargo.lock` and `target/` directory.
- **Edition `2024` and MSRV-aware `resolver = "3"`:** Declaring `edition = "2024"` activates Cargo `resolver = "3"`, which falls back automatically during dependency resolution to package versions compatible with `[workspace.package].rust-version` without extra per-repo resolver settings.
- **Inherited compiler and documentation lints:** Every member opts in via `[lints] workspace = true` while root `Cargo.toml` sets `unsafe_code = "forbid"`, `missing_docs = "warn"`, `unreachable_pub = "warn"`, `rustdoc::broken_intra_doc_links = "warn"`, conditional `unexpected_cfgs` for `cfg(fuzzing)` when fuzzing is enabled, and `clippy.pedantic` (`module_name_repetitions = "allow"`), enforced strictly with `-D warnings` and paired with `cargo machete --with-metadata` (skipping isolated `apps/desktop` Tauri crates when enabled).

### 2. Pinned Contributor Toolchain vs. Consumer MSRV

Contributors get predictable modern compiler behavior without breaking users on slightly older Rust toolchains:

- **Exact toolchain pinning in `rust-toolchain.toml`:** Pinning an exact stable compiler version (with `profile = "minimal"` and components `rustfmt`, `clippy`, `llvm-tools-preview`, plus `wasm32-unknown-unknown` when `wasm` is enabled) eliminates "works on my compiler" `clippy` drift and feeds Renovate's `"rust toolchain"` rule directly via `custom.regex`.
- **Two-release MSRV compatibility across feature combinations:** Root `[workspace.package].rust-version` targets two minor releases behind pinned stable (`RUST_STABLE` minus two). In Stage 2 `functional` CI, the `rust-compat` job installs `rust-version` and runs `cargo hack check --rust-version --feature-powerset --workspace --all-targets --locked` so optional features and default-feature toggles never break MSRV consumers ([`cargo-hack`](https://github.com/taiki-e/cargo-hack)).
- **Tag-baseline SemVer checking with `0.0.0` manifests:** Because template manifests hold `version = "0.0.0"` in Git and stamp versions only during tagged releases (`release:stamp`), running bare `cargo semver-checks` fails on unreleased manifests. Instead, `mise run rust:semver` resolves the latest `v*` Git tag locally or inside `rust-compat` (`fetch-depth: 0`), skips cleanly before the first release, and checks `--baseline-rev "$last_tag" --release-type minor` once released tags exist.

### 3. Supply-Chain Cooldowns, Policy Checks, and Single-Source Licenses

Security and license rules apply continuously across dependency updates, local development, PR quality gates, and release builds:

- **Seven-day publish cooldowns:** `[registry] global-min-publish-age = "7 days"` in `.cargo/config.toml` leverages Cargo's native cooldown support in [Rust `1.100.0`](https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/) alongside Renovate's 7-day/14-day release-age buffers so newly compromised crates age before entering `Cargo.lock`.
- **Hardened `.config/deny.toml` inside Stage 1 `rust-quality`:** Consolidating `rust:format --check`, `rust:lint`, and `rust:security` into a single `rust-quality` job avoids an extra CI VM boot while checking RustSec advisories, `yanked = "deny"`, `unsound = "all"`, direct `unmaintained = "workspace"` checks, 90-day `ignore-expiry = "P90D"`, `[bans]` `std-replacements` (`level = "warn"`, `scope = "workspace"`), wildcard bans, and registry-only sources.
- **Single-source SPDX list across CI and legal notices:** `includes/rust.jinja` exports `rust_accepted_licenses` (11 permissive + `MPL-2.0` identifiers compatible with Apache-2.0, keeping active [`Unicode-DFS-2016`](https://spdx.org/licenses/Unicode-DFS-2016.html) alongside `Unicode-3.0` on SPDX `3.29.0` for Unicode ecosystem crates). Both `.config/deny.toml` and `.config/about.toml` render from that single source, enforced by integration parity tests and `cargo-about` during `release:notices` ([`cargo-about` Book](https://embarkstudios.github.io/cargo-about/)).
- **Mandatory release-archive legal checks:** `rust:build` pairs `cargo publish --workspace --dry-run` with explicit `cargo package --list` assertions ensuring every publishable crate includes `README.md`, `LICENSE`, and `NOTICE`.

### 4. Fast Isolated Tests, Coverage, Strict Docs, and Keyless Publishing

Verification scales from fast developer edits through cross-OS functional runs and attested crate releases:

- **Process-isolated `nextest` and `README` doctests:** [cargo-nextest](https://nexte.st/) runs unit and integration binaries per process up to 3x faster than `cargo test` with `.config/nextest.toml` configured for zero global retries (`retries = 0`), progressive `TEST_CADENCE` filters (`pr`, `main`, `nightly`, `weekly`), JUnit flaky telemetry, and `#[doc = include_str!("../README.md")]` doctests via `cargo test --workspace --doc` so examples in crate READMEs never rot.
- **Cross-platform line coverage and diff feedback:** [cargo-llvm-cov](https://github.com/taiki-e/cargo-llvm-cov) pairs LLVM instrumentation (`llvm-tools-preview`) with `nextest` consistently across Linux, macOS, and Windows, emitting PR `diff-cover` summaries into `$GITHUB_STEP_SUMMARY` and nightly lcov/JSON baselines governed by a bidirectional `0.5`-point ratchet.
- **Strict rustdoc builds integrated with docs output:** `mise run rust:docs` runs `cargo doc --workspace --no-deps --locked --quiet` under `RUSTDOCFLAGS="-D warnings"` regardless of whether documentation publishing is enabled, copying generated HTML into `docs/api/rust/` whenever `zensical.toml` is present (invoked cleanly in CI during post-E2E `docs-build` when `docs` is enabled).
- **Cache-safe builds, opt-in deep testing, and OIDC publishing:** CI uses [`Swatinem/rust-cache`](https://github.com/Swatinem/rust-cache) with `save-if: github.ref == 'refs/heads/main'` so PRs cannot poison trunk caches, while release builds disable caches (`cache=false`), publish workspace crates cleanly ([Rust `1.90.0`](https://blog.rust-lang.org/2025/09/18/Rust-1.90.0/)), and exchange OIDC tokens via `rust-lang/crates-io-auth-action`. Optional flags add [`criterion`](https://crates.io/crates/criterion) benchmarks (`rust:bench`) and Linux nightly [`cargo-fuzz`](https://github.com/rust-fuzz/cargo-fuzz) targets paired with stable [`proptest`](https://crates.io/crates/proptest) properties.

## Trade-Offs and Alternatives

| Decision Area | `rust` Block Approach | Alternatives Considered | Rationale and Trade-Off |
| :--- | :--- | :--- | :--- |
| **Supply-chain auditing** | `cargo-deny` + 7-day Cargo cooldowns + CodeQL Rust | [`cargo-vet`](https://github.com/mozilla/cargo-vet) or bare `cargo-audit` | `cargo-deny` automates CVEs, yanks, unmaintained crates, licenses, bans, and sources without requiring continuous human diff ledgers across transitive trees; high-assurance crates can layer `cargo-vet` later. |
| **Unused-dep detection** | `cargo machete --with-metadata` on stable | Nightly `cargo-udeps` or Cargo `1.100` built-in lint | Sub-second checks on stable with metadata awareness; Cargo `1.100`'s built-in unused-dependency diagnostic cannot run cleanly under MSRV `1.98`, making it a clean future simplification once MSRV advances. |
| **Coverage engine & scope** | Stable line-only `cargo-llvm-cov` (`nextest`) | Nightly `--doctests --branch` or Linux-only `cargo-tarpaulin` | Works uniformly across macOS, Windows, and Linux on stable Rust; sacrifices branch coverage and combined doctest instrumentation until Rust stabilizes those flags. |
| **Formatting configuration** | `rustfmt` defaults (no root `rustfmt.toml`) | Custom `rustfmt.toml` unstable options | Keeps IDE auto-formatting and CI stable without nightly format flags; leaves default 100-column layout in place. |
| **CI compilation cache** | `Swatinem/rust-cache` (`save-if: main`, `cache=false` release) | Shared `sccache` bucket | Needs zero external bucket credentials or maintenance overhead; trades cross-branch object sharing for simple self-contained GitHub Actions isolation. |
| **Benchmarks & fuzzing** | Opt-in local `criterion`; `cargo-fuzz` + `proptest` | `divan` / `gungraun`; `bolero` / `Miri` / `Kani` | Avoids noisy wall-clock CI benchmark failures (`criterion`) and heavy formal-proof bounds while catching parser panics cleanly; hardware-counter CI regression gates (`gungraun`) or formal proofs (`Kani`) remain easy workspace additions. |

> [!WARNING]
> **When to Adapt These Defaults**
> Repositories shipping regulated cryptography, handling untrusted `unsafe` FFI in core code, or maintaining strict SLSA human-audit trails should layer Mozilla [`cargo-vet`](https://github.com/mozilla/cargo-vet) audits and nightly [`Miri`](https://github.com/rust-lang/miri) runs alongside `cargo-deny`. Conversely, repositories keeping traditional bumped versions in `Cargo.toml` rather than `0.0.0` tag stamping can invoke `cargo semver-checks` directly without resolving `v*` tags.

## Adopting Externally and Extending Internally

### Adopting Outside `markurtz/hello-agentic`

You can apply the same workspace discipline cleanly in any existing Rust repository:

1. **Centralize the workspace:** Move shared version, edition (`2024`), `rust-version`, and `[workspace.lints]` (`unsafe_code = "forbid"`, `missing_docs`, `unreachable_pub`, `rustdoc::broken_intra_doc_links`, and `clippy.pedantic`) into the root `Cargo.toml`, and add `[lints] workspace = true` to every crate.
2. **Enforce cooldowns and policy gates:** Commit `.cargo/config.toml` with `[registry] global-min-publish-age = "7 days"`, configure `.config/deny.toml` (`yanked = "deny"`, `unsound = "all"`, `unmaintained = "workspace"`, `ignore-expiry = "P90D"`, and `std-replacements` `{ level = "warn", scope = "workspace" }`), and keep one SPDX allowlist shared with `.config/about.toml`.
3. **Separate stable tooling from MSRV and SemVer gates:** Pin `rust-toolchain.toml` to a concrete stable release updated independently from library bumps, test `rust-version` across `--feature-powerset` with `cargo hack`, verify API changes via `cargo semver-checks`, and require Trusted Publishing (OIDC) without stored `CARGO_REGISTRY_TOKEN` secrets.

### Extending Internally in `markurtz/hello-agentic`

When adding crates or extending Rust automation inside generated projects:

- **Adding workspace crates or wrappers:** Place new crates under `crates/<name>/` (inherited automatically by `crates/*`), use workspace dependency declarations (`foo.workspace = true`), copy `LICENSE` and `NOTICE` via `mise run repo:gen`, and avoid mixing Tauri desktop builds (`apps/desktop/src-tauri/` intentionally stays an isolated workspace so WebKitGTK system dependencies never enter core CI).
- **Adjusting SPDX license policy:** Edit `rust_accepted_licenses` in `includes/rust.jinja` once rather than editing `.config/deny.toml` and `.config/about.toml` separately, then regenerate (`mise run gen` / `mise run self`) so integration tests stay synchronized.
- **Changing CI cadence or strict docs behavior:** Repositories with `docs` disabled can run `mise run rust:docs` anytime locally or add `- run: mise run rust:docs` directly to `blocks/rust/ci/quality.yml.jinja` if every PR should enforce `RUSTDOCFLAGS="-D warnings"` before post-E2E `docs-build`.

## See Also and References

- **Related block and tooling guides:** [Unified Interface: `mise.toml`, Tool Pinning and Verbs](../tooling/mise-and-standard-verbs.md) · [Core Quality Stack: Format, Lint, Links and Prose](../tooling/quality-formatting-and-linting-stack.md) · [Testing Architecture, Coverage, Matrix and Examples](../tooling/testing-strategy-and-examples.md) · [Licensing, REUSE 3.3, SPDX and NOTICE](../tooling/licensing-reuse-and-notices.md) · [End-to-End Supply-Chain Defense and SLSA](../tooling/supply-chain-defense-in-depth.md)
- **Related workflow and metadata guides:** [The Staged CI Pipeline and PR Gate](../workflows/ci-pipeline-and-pr-checks.md) · [Release Engineering and Trusted Publishing](../workflows/release-workflows.md) · [Dependency Automation, Cooldowns and Update Pipelines](../workflows/dependency-automation.md) · [Changelogs, Tag Versioning, and Project Metadata](../files/changelog-versioning-and-metadata.md)
- **Reference:** [Blocks Reference](../../reference/blocks.md) · [Verbs Reference](../../reference/verbs.md) · [Configuration Reference](../../reference/configuration.md)
