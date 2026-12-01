<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T36` — The `rust` Block: Workspaces, `deny.toml` & Semver

- **Task ID:** `T36` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/blocks/rust.md`
- **Priority / Scope:** `P4` · `Blk` *(Block-Rendered Only — not active at root)*
- **Current Stage:** `Done (Stage C & Stage D Complete)` *(All Stage A–D work including the applied `repo/gen.jinja` patch verified)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** Approved (`2026-11-30`: Round 1 + Round 2 `D1.1`–`D4.3`, with `D2.2 = B` and live-verified `deny.toml` / `cargo-machete` / `rust:semver` refinements)
- **Preflight Record:** Accessed `2026-11-24` on branch `main`; the working tree was not clean at preflight (in-progress Phase 0–2 baseline changes left untouched, and this brief is left uncommitted per repository boundaries). Synced `2026-11-27` against `T01`–`T16` and re-audited `2026-11-30` against completed `T01`–`T32` changes (4-stage CI simplification without `integrity.yml.jinja`, zero-SaaS `bullfrogsec/bullfrog`, `T22` `unsound = "all"`, `T23` active SPDX `Unicode-DFS-2016` & `NOTICE` packaging verification, `T29` `TEST_CADENCE` / `retries = 0` / PR `diff-cover` / nightly `rust-cov`, and `T32` post-E2E `docs-build`) plus Round-1 selections before Stage C/D sign-off.

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

- **Cargo Workspaces, Edition 2024 & `resolver = "3"`:** Centralizing `[workspace.package]`, `[workspace.dependencies]`, and `[workspace.lints]` with per-crate `[lints] workspace = true` eliminates metadata drift, duplicate dependency resolution, and per-crate lint divergence ([Cargo Workspaces](https://doc.rust-lang.org/cargo/reference/workspaces.html)). Setting `edition = "2024"` activates Cargo `resolver = "3"` (stabilized in Rust `1.85.0`), which defaults to MSRV-aware dependency resolution (`resolver.incompatible-rust-versions = "fallback"`) so `cargo update` selects the newest dependency versions compatible with the workspace's declared `rust-version` ([Cargo Dependency Resolution](https://doc.rust-lang.org/cargo/reference/resolver.html)). Both virtual workspaces (multi-crate or polyglot repos) and root-package workspaces (Rust-first repos where the primary crate sits at `.`) are idiomatic.
- **Exact Toolchain Pinning vs. Explicit MSRV:** Pinning an exact stable compiler in `rust-toolchain.toml` (`channel = "1.100.0"`, `profile = "minimal"`, `components = ["rustfmt", "clippy", "llvm-tools-preview"]`) keeps local developer builds and CI `clippy` diagnostics deterministic, while declaring an older `rust-version` (MSRV) in `Cargo.toml` and verifying it independently with `cargo-hack` decouples contributor compiler ergonomics from downstream consumer compatibility ([Rustup Overrides](https://rust-lang.github.io/rustup/overrides.html), [cargo-hack](https://github.com/taiki-e/cargo-hack)).
- **Layered Supply-Chain Governance (`cargo-deny`, Trusted Publishing, Cooldowns, CodeQL):** `cargo-deny` enforces RustSec advisories, yanked crates, SPDX license allowlists (keeping active `Unicode-DFS-2016` alongside `Unicode-3.0` on SPDX License List `v3.29.0` for older crates), duplicate/wildcard bans, and registry/git source allowlists in one pass; `cargo-deny 0.22.0` (`2026-11-19`) adds `.config/deny.toml` discovery, `advisories.ignore-expiry`, and `advisories.ignore.allow`, while `0.20.0` (July 2026) adds `bans.std-replacements` ([cargo-deny Book](https://embarkstudios.github.io/cargo-deny/)). For publishing, crates.io Trusted Publishing (RFC 3691, OIDC via `rust-lang/crates-io-auth-action`) with "Trusted Publishing only" mode eliminates persistent `CARGO_REGISTRY_TOKEN` secrets ([crates.io Development Update, July 2025](https://blog.rust-lang.org/2025/07/11/crates-io-development-update-2025-07/), [crates.io Development Update, January 2026](https://blog.rust-lang.org/2026/01/21/crates-io-development-update/)). Rust `1.100.0` (`2026-11-12`) also introduces native Cargo dependency cooldowns (`min-publish-age`, RFC 3923), complementing Renovate's `minimumReleaseAge`, while GitHub CodeQL Rust analysis reached General Availability on `2025-10-14` ([Rust 1.100.0 Announcement](https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/), [GitHub Changelog: CodeQL Rust GA](https://github.blog/changelog/2025-10-14-codeql-scanning-rust-and-c-c-without-builds-is-now-generally-available/)).
- **Fast Isolated Testing, Cross-Platform Coverage & Automated SemVer:** `cargo-nextest` executes each test in an isolated process up to 3x faster than `cargo test` with structured CI retry profiles and JUnit flaky-test output, pairing with `cargo test --doc` because nextest does not execute doctests ([cargo-nextest Docs](https://nexte.st/)). `cargo-llvm-cov` wraps `rustc`'s `-C instrument-coverage` for consistent coverage across Linux, macOS, and Windows and integrates natively with `nextest`, though combined `--doctests` and `--branch` coverage still require a nightly toolchain ([cargo-llvm-cov](https://github.com/taiki-e/cargo-llvm-cov)). `cargo-semver-checks` detects subtle Rust API breaks that human review misses, and `cargo publish --workspace` (stabilized in Rust `1.90.0`, `2025-09-18`) publishes workspace crates natively in topological dependency order ([cargo-semver-checks](https://github.com/obi1kenobi/cargo-semver-checks), [Rust 1.90.0 Announcement](https://blog.rust-lang.org/2025/09/18/Rust-1.90.0/)).
- **Documentation & Feature-Matrix Hygiene:** Enforcing `RUSTDOCFLAGS="-D warnings"` (or `[workspace.lints.rustdoc]` `broken_intra_doc_links`) prevents documentation link rot ([Rustdoc Lints](https://doc.rust-lang.org/rustdoc/lints.html)), and checking feature combinations (`cargo hack --feature-powerset` / `--rust-version`) catches feature-gating and `no_std`/minimal-feature bugs early.
- **Optional Benchmarking & Fuzzing/Property Testing:** `criterion` remains the cross-platform wall-clock microbenchmarking standard with statistical HTML reports (suited to local profiling rather than noisy shared CI runners), while `cargo-fuzz` (libFuzzer on nightly) paired with `proptest` (structured input generation and shrinking under `cargo test` on stable) covers both deep coverage-guided crash hunting and fast unit-tier invariant verification ([cargo-fuzz](https://github.com/rust-fuzz/cargo-fuzz), [proptest](https://crates.io/crates/proptest)).

### Authoritative Specifications, Standards & Frameworks

- **[The Cargo Book — Workspaces & Dependency Resolution](https://doc.rust-lang.org/cargo/reference/workspaces.html):** Defines workspace member inheritance (`[workspace.package]`, `[workspace.dependencies]`, `[workspace.lints]`), virtual vs. root-package manifests, `resolver = "3"` MSRV-aware fallback ([Resolver Reference](https://doc.rust-lang.org/cargo/reference/resolver.html)), and `cargo publish --workspace` (Rust `1.90.0`).
- **[Rustdoc Book — Lints](https://doc.rust-lang.org/rustdoc/lints.html):** Defines `rustdoc::broken_intra_doc_links` and `RUSTDOCFLAGS` enforcement for documentation builds.
- **[The Rustup Book — Overrides & Toolchains](https://rust-lang.github.io/rustup/overrides.html):** Specifies `rust-toolchain.toml` (`channel`, `components`, `profile`, `targets`). Note: the `llvm-tools-preview` component has never been renamed or formally stabilized (`rust-lang/rust#85658`), so `llvm-tools-preview` remains the canonical component name.
- **[crates.io Trusted Publishing (RFC 3691)](https://blog.rust-lang.org/2025/07/11/crates-io-development-update-2025-07/):** Specifies OIDC short-lived token exchange (`rust-lang/crates-io-auth-action`), "Trusted Publishing only" crate settings, and blocked `pull_request_target` / `workflow_run` triggers ([January 2026 Update](https://blog.rust-lang.org/2026/01/21/crates-io-development-update/)).
- **[`cargo-deny` Configuration Reference](https://embarkstudios.github.io/cargo-deny/):** Specifies `[graph]`, `[advisories]`, `[licenses]`, `[bans]`, and `[sources]`. The v2 schema is now the default and `version = 2` is obsolete/inert; legacy `vulnerability`, `notice`, and `unlicensed` fields are removed; `[advisories]` defaults to `yanked = "warn"`, `unmaintained = "all"`, `unsound = "workspace"`, `maximum-db-staleness = "P90D"`; `0.22.0` adds `.config/deny.toml` lookup, `advisories.ignore-expiry`, `advisories.ignore.allow`, and deprecates `advisories.git-fetch-with-cli` ([cargo-deny CHANGELOG](https://github.com/EmbarkStudios/cargo-deny/blob/main/CHANGELOG.md)).
- **[`cargo-about` Configuration Reference](https://embarkstudios.github.io/cargo-about/):** Specifies `accepted` SPDX priority list, `ignore-dev-dependencies`, `ignore-build-dependencies`, and `private` crate handling for Handlebars notice generation.
- **[`cargo-nextest` Configuration Reference](https://nexte.st/docs/configuration/):** Specifies `.config/nextest.toml` profiles, `retries`, `slow-timeout`, JUnit XML (`flakyFailure`), and non-doctest scope.
- **[SPDX License List (`Unicode-3.0` & `Unicode-DFS-2016`)](https://spdx.org/licenses/Unicode-DFS-2016.html):** Lists both [`Unicode-3.0`](https://spdx.org/licenses/Unicode-3.0.html) and [`Unicode-DFS-2016`](https://spdx.org/licenses/Unicode-DFS-2016.html) as **active** identifiers on SPDX License List `v3.29.0` (verified `2026-11-30` on `spdx.org`, aligning with `T23`).
- **[Cargo RFC 3923 & Rust `1.100.0` Release Notes](https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/):** Specifies `min-publish-age` / `global-min-publish-age` dependency cooldowns, built-in Cargo unused-dependency reporting, worktree build-cache collision reduction, and `cargo install` default `--locked` behavior.

### Current State of Repo Tools & Platform Standards

| Tool / Standard | Latest Verified State | Repo Status (`markurtz/template`) | Source |
| :--- | :--- | :--- | :--- |
| **Rust stable / MSRV** | `1.100.0` (`2026-11-12`); MSRV `1.98.0` (`2026-08-20`) | Pinned `RUST_STABLE = "1.100.0"`, `RUST_MSRV = "1.98"` (`extensions/versions.py:65,70`) | [Rust 1.100.0](https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/) |
| **`cargo-nextest`** | `0.9.152` (`2026-11-13`) | Pinned `0.9.152` (`blocks/rust/tools.toml.jinja:9`) | [nextest Releases](https://github.com/nextest-rs/nextest/releases) |
| **`cargo-deny`** | `0.22.0` (`2026-11-19`); `version = 2` obsolete; `git-fetch-with-cli` deprecated; `.config/deny.toml` & `ignore-expiry` added | Pinned `0.22.0` (`blocks/rust/tools.toml.jinja:10`); omits `version = 2` and `git-fetch-with-cli`, sits at `.config/deny.toml`, sets `unsound = "all"` (`T22`), lacks `unmaintained = "all"`, `ignore-expiry`, and `std-replacements` | [cargo-deny CHANGELOG](https://github.com/EmbarkStudios/cargo-deny/blob/main/CHANGELOG.md) |
| **`cargo-llvm-cov`** | `0.9.2` (`2026-11-21`) | Pinned `0.9.2` (`blocks/rust/tools.toml.jinja:11`) | [cargo-llvm-cov](https://github.com/taiki-e/cargo-llvm-cov) |
| **`cargo-hack`** | `0.6.46` (early November 2026) | Pinned `0.6.46` (`blocks/rust/tools.toml.jinja:12`); runs `--rust-version` without `--feature-powerset` | [cargo-hack](https://github.com/taiki-e/cargo-hack) |
| **`cargo-machete`** | `0.10.1` (`2026-11-16`) | Pinned `0.10.1` (`blocks/rust/tools.toml.jinja:13`); runs without `--with-metadata` | [cargo-machete](https://github.com/bnjbvr/cargo-machete) |
| **`cargo-semver-checks`** | `0.51.0` (`2026-10-03`) | Pinned `0.51.0` (`blocks/rust/tools.toml.jinja:14`); `rust:semver` is not wired in CI and fails on `0.0.0` / unpublished crates | [cargo-semver-checks](https://github.com/obi1kenobi/cargo-semver-checks) |
| **`cargo-about`** | `0.9.3` (`2026-10-26`) | Pinned `0.9.3` (`blocks/rust/tools.toml.jinja:16`) | [cargo-about](https://github.com/EmbarkStudios/cargo-about) |
| **`cargo-fuzz` / `libfuzzer-sys`** | `0.13.2` (`2026-06-09`) / `0.4.13` (June 2026) | Pinned `0.13.2` (Linux only) and `0.4.13` (`blocks/rust/tools.toml.jinja:19`, `fuzz/Cargo.toml.jinja:20`) | [cargo-fuzz](https://github.com/rust-fuzz/cargo-fuzz) |
| **`criterion` / `proptest`** | `0.8.2` (`2026-02-04`) / `1.12.0` (`2026-10-10`) | Pinned `0.8.2` and `"1.12"` (`Cargo.toml.jinja:65,69`) | [proptest on crates.io](https://crates.io/crates/proptest) |
| **`Swatinem/rust-cache`** | `v2.9.3` (`2025-11-26`) | Pinned at `v2.9.3` by full SHA (`includes/ci.jinja:40`) | [Swatinem/rust-cache](https://github.com/Swatinem/rust-cache) |
| **`rust-lang/crates-io-auth-action`** | `v1.0.6` (`2026-10-21`) | Pinned at `v1.0.6` by full SHA (`includes/ci.jinja:42`) | [crates-io-auth-action](https://github.com/rust-lang/crates-io-auth-action) |
| **CodeQL Rust** | GA (`2025-10-14`) | Enabled via `languages: ...,rust` (`security.yml.jinja:46`) | [CodeQL Rust GA](https://github.blog/changelog/2025-10-14-codeql-scanning-rust-and-c-c-without-builds-is-now-generally-available/) |
| **`Unicode-DFS-2016` SPDX ID** | Active on SPDX `v3.29.0` (`2026-09-16`) alongside `Unicode-3.0` | Retained intentionally by `T23` in `.config/deny.toml.jinja:33` & `.config/about.toml.jinja:17` w/ parity test (`test_deny_and_about_allowlists_match`) | [SPDX Unicode-DFS-2016](https://spdx.org/licenses/Unicode-DFS-2016.html) |

### Common Production Setups & Trade-Off Patterns

| Approach / Pattern | Strengths | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **`cargo-deny` (chosen) vs. `cargo-audit` / Mozilla `cargo-vet`** | Enforces advisories, yanked crates, SPDX licenses, duplicate/wildcard bans, and registry/git sources in one `deny.toml` (`cargo-audit` is simpler; `cargo-vet` catches zero-day malicious updates via human diff audits and shared Mozilla/Google audit ledgers) | `cargo-deny` and `cargo-audit` are reactive to RustSec advisories and do not inspect unreviewed upstream code changes (`cargo-vet` requires ongoing human diff-review discipline or external audit feeds) | Standard OSS and polyglot repositories needing deterministic license, source, and CVE policy (`cargo-vet` adds Layer 3 defense for high-assurance apps) |
| **`cargo-machete` (chosen) vs. `cargo-udeps` / `rustc` / Cargo `1.100.0` unused deps** | `cargo-machete` runs in sub-second time on stable Rust (`cargo-udeps` is compiler-accurate via nightly; Cargo `1.100.0` built-in reporting needs zero extra binaries and is target-aware) | Text heuristic in `cargo-machete` can trigger false positives without `--with-metadata` or `[package.metadata.cargo-machete]` ignores; Cargo `1.100.0` reporting is unavailable on `1.98` MSRV | Fast stable CI lints (`cargo-machete --with-metadata`), with Cargo native reporting attractive once MSRV reaches `1.100` |
| **`cargo-nextest` + `cargo test --doc` (chosen) vs. `cargo test`** | Isolated process-per-test execution up to 3x faster than `cargo test`, CI retry profiles, and JUnit flaky reporting (`cargo test` needs no extra binary and includes doctests natively) | `nextest` cannot run doctests, requiring a separate `cargo test --doc` pass and preventing single-pass stable doctest coverage | Multi-crate workspaces and CI pipelines tracking flaky tests |
| **`cargo-llvm-cov` (chosen) vs. `cargo-tarpaulin`** | Uses `rustc -C instrument-coverage` identically across Linux, macOS, and Windows and pairs with `nextest` (`cargo-tarpaulin` offers mature Coveralls/XML defaults and optional `--engine llvm`) | Combined `--doctests` and `--branch` reports still require nightly; `tarpaulin`'s `ptrace` engine is Linux-x86_64-only | Cross-platform Rust repositories (`Linux`/`macOS`/`Windows` developers and CI matrices) |
| **`criterion` (chosen) vs. `divan` / `gungraun`** | `criterion` provides cross-platform wall-clock stats and rich HTML reports (`divan` is faster locally with ergonomic generics on stable; `gungraun`, formerly `iai-callgrind`, counts CPU instructions/cycles deterministically without CI wall-clock noise) | `criterion` is slow and noisy on shared CI runners; `gungraun` is Linux-centric (Valgrind/`perf`) and instruction counts can diverge from SIMD wall-clock speed | Local comparative microbenchmarking (`criterion` or `divan`); Linux CI regression gating (`gungraun`) |
| **`cargo-fuzz` + `proptest` (chosen) vs. `bolero` / `Miri` / `Kani`** | Pairs nightly libFuzzer byte-mutation coverage (`cargo-fuzz`) with stable structured shrinking (`proptest`), while `unsafe_code = "forbid"` limits raw-pointer UB (`bolero` unifies libFuzzer/AFL/Honggfuzz/random/Kani behind one harness; `Miri` detects UB in `unsafe`; `Kani` formally proves properties via SAT/SMT) | Two separate harness APIs (`fuzz_target!` vs. `proptest!`); `cargo-fuzz` ships Linux-only binaries; `Miri`/`Kani` add setup and proof-bound maintenance | Safe Rust libraries needing quick PR property checks plus weekly Linux fuzzing |
| **Exact `rust-toolchain.toml` + separate MSRV (chosen) vs. `channel = "stable"` or MSRV pin** | Reproducible CI/local `clippy` behavior with explicit consumer compatibility tested via `cargo-hack` (`stable` floats; pinning MSRV in `rust-toolchain.toml` catches MSRV breaks immediately on save) | Renovate must bump `rust-toolchain.toml`, and contributors only catch MSRV issues locally if they run `rust:compat` | Teams wanting modern local `clippy`/analyzer diagnostics plus verified MSRV guarantees |
| **`0.0.0` + `release:stamp` (chosen) vs. `cargo-release` / `release-plz`** | Unifies tag-as-source-of-truth across Python (`gitversioned`), Cargo, Tauri, and npm without version-bump commits (`cargo-release`/`release-plz` keep real versions in git and `release-plz` integrates `cargo-semver-checks` into release PRs) | Tools like `cargo-semver-checks` expect non-`0.0.0` published baselines unless passed `--baseline-rev` | Polyglot tag-driven release pipelines |
| **`Swatinem/rust-cache` `save-if: main` (chosen) vs. `sccache`** | Zero external storage backend, prevents PR cache poisoning of `main` and release builds (`cache=false`) (`sccache` shares object-level compilation caches across PRs and branches) | Cache misses on first PR run or when `Cargo.lock` churns; `sccache` requires configuring S3/R2/GHA-cache wrapper state | Self-contained GitHub Actions CI without external cache infrastructure |

### How Actively Maintained Open-Source Repositories Handle This

1. **`astral-sh/ruff` (`Cargo.toml`, `rust-toolchain.toml`):** Centralizes `[workspace.lints.rust]` (`unsafe_code = "warn"`, `unreachable_pub = "warn"`, `unexpected_cfgs` declaring `cfg(fuzzing)` and `cfg(codspeed)`) and `[workspace.lints.clippy]` (`pedantic` with selective allows), inherited via `lints.workspace = true`; pins the compiler in root `rust-toolchain.toml` and recommends `cargo-nextest` without committing `.config/nextest.toml` ([`astral-sh/ruff`](https://github.com/astral-sh/ruff)).
2. **`tokio-rs/tokio` (`Cargo.toml`, `.github/workflows/ci.yml`):** Centralizes `[workspace.lints.rust]` (`unexpected_cfgs` for `fuzzing`, `loom`, `tokio_unstable`, etc.) inherited by crates and examples via `[lints] workspace = true`; CI runs `cargo-nextest` across Linux, macOS, and Windows plus `cargo-hack` for feature powersets and MSRV verification ([`tokio-rs/tokio`](https://github.com/tokio-rs/tokio)).
3. **`clap-rs/clap` (`Cargo.toml`):** Defines a multi-crate workspace with `edition = "2024"`, `rust-version = "1.85"`, an explicit package `include` allowlist, and strict `[workspace.lints.rust]` (`rust_2018_idioms`, `unreachable_pub`, `unsafe_op_in_unsafe_fn`, `unused_qualifications`, `trivial_numeric_casts`, `non_ascii_idents`) alongside workspace Clippy rules ([`clap-rs/clap`](https://github.com/clap-rs/clap)).
4. **`BurntSushi/ripgrep` (`Cargo.toml`):** Uses a root crate plus `crates/*` workspace (`edition = "2024"`, `rust-version = "1.96"`), separating a debuggable `[profile.release]` (`debug = 1`) from a stripped `[profile.release-lto]` (`lto = "fat"`, `codegen-units = 1`, `strip = "symbols"`, `panic = "abort"`) ([`BurntSushi/ripgrep`](https://github.com/BurntSushi/ripgrep)).
5. **`biomejs/biome` (`Cargo.toml`, `rust-toolchain.toml`, `deny.toml`, `.github/workflows/pull_request.yml`):** Combines a root workspace (`crates/**`, `fuzz/**`, `xtask/**`) with pinned `rust-toolchain.toml`, root `deny.toml` (`cargo deny check bans advisories`), and `cargo nextest run --workspace --no-fail-fast` in PR CI ([`biomejs/biome`](https://github.com/biomejs/biome)).
6. **`jdx/mise` (`Cargo.toml`, `registry/rust.toml`):** Uses a root `Cargo.toml` workspace without a committed `rust-toolchain.toml`, while `mise`'s own registry marks `rust-toolchain.toml` as the idiomatic Rust version file and installs Cargo tools such as `cargo-nextest` via `mise.toml` ([`jdx/mise`](https://github.com/jdx/mise)).

### Failure Modes, Incidents & Empirical Evidence

- **Crates.io `faster_log` and `async_println` Typosquatting & Secret Exfiltration (September 24, 2025):** Security researchers disclosed two malicious crates on crates.io (`faster_log` and `async_println`) impersonating `fast_log`. They copied the legitimate crate's code and docs while injecting runtime code that scanned `*.rs` and log files for Ethereum (`0x` + 64 hex) and Solana Base58 private keys and posted them to a C2 endpoint before crates.io removed the crates and disabled accounts `rustguruman` and `dumbnbased` ([Rust Blog crates.io Update, September 2025](https://blog.rust-lang.org/2025/09/24/crates.io-malicious-crates-fasterlog-and-asyncprintln/)). This illustrates why reactive advisory scanners alone are insufficient and why release-age cooldowns (`minimumReleaseAge` / `min-publish-age`) matter.
- **Crates.io `rustdecimal` Typosquatting (May 2022):** The Rust Security Response Working Group documented a malicious typosquat of `rust_decimal` whose `Decimal::new` checked `GITLAB_CI` and downloaded/executed `/tmp/git-updater.bin` (~500 downloads before purge) ([Rust Security Advisory: `rustdecimal`](https://blog.rust-lang.org/2022/05/10/malicious-crate-rustdecimal/)).
- **Accidental SemVer Breakage Empirical Study (`cargo-semver-checks`):** An empirical study by Predrag Gruevski across the **top 1,000 crates.io packages** (validated by generating minimal failing downstream Rust compilation tests for each break) found that **more than 1 in 6 crates** (~16.7%) had accidentally shipped a breaking SemVer violation at least once, occurring at a rate of roughly **1 in 31 releases** (1–2 broken releases per week) even among experienced maintainers — driven by subtle hazards like auto-trait (`Send`/`Sync`) changes, non-exhaustive enum patterns, and re-exports ([Predrag Gruevski SemVer Study](https://predr.ag/blog/semver-in-rust-tooling-breakage-and-edge-cases/)). This demonstrates the cost of leaving `rust:semver` unwired in CI.
- **`cargo-nextest` Execution Benchmark (`nexte.st`):** Official `cargo-nextest` benchmarks show process-per-test concurrent scheduling runs non-doctest Rust test suites **up to 3x as fast as `cargo test`**, with the largest gains in multi-crate workspaces ([nexte.st](https://nexte.st/)).
- **Toolchain Security Patches & Cache Poisoning (`1.96.1` / `rust-cache`):** Rust point releases ship security patches for bundled Cargo libraries — such as `libssh2` in Rust `1.96.1` (`2026-06-30`) — meaning unupdated `rust-toolchain.toml` pins accumulate Cargo CVEs ([Rust 1.96.1](https://blog.rust-lang.org/2026/06/30/Rust-1.96.1/)). Conversely, allowing untrusted PRs to write `rust-cache` risks poisoning `main` or release builds, motivating `save-if: github.ref == 'refs/heads/main'` and `cache=false` on release jobs.

### What Changed in the Last 12 Months (`2025-11` to `2026-11`)

- **`2025-11-26`:** `Swatinem/rust-cache` released `v2.9.0`–`v2.9.3`.
- **`2025-12-11` – `2026-11-12`:** Rust `1.92.0` through `1.100.0` shipped on the 6-week cadence: `1.92.0` (`2025-12-11`) made never-type fallback lints deny-by-default; `1.94.0` (`2026-03-05`) added `.cargo/config.toml` `include`; `1.96.1` (`2026-06-30`) patched `libssh2` in Cargo; `1.98.0` (`2026-08-20`, current template MSRV); `1.100.0` (`2026-11-12`) stabilized the never type `!`, added Cargo `min-publish-age` (RFC 3923) cooldowns, built-in Cargo unused-dependency reporting, reduced worktree build-cache collisions, and defaulted `cargo install` to `--locked`.
- **`2026-01-21`:** crates.io Trusted Publishing added GitLab CI support, **Trusted Publishing only** enforcement, and explicit blocks on `pull_request_target` / `workflow_run`; `rust-lang/crates-io-auth-action` reached `v1.0.6` (`2026-10-21`).
- **`2026-01` – `2026-11-19`:** `cargo-deny` shipped `0.19.0` (removed `gix` and `rustsec` crate deps), `0.20.0` (July 2026: CLI cleanup and `bans.std-replacements`), `0.21.0` (November 2026: graph/workspace fixes), and `0.22.0` (`2026-11-19`: `.config/deny.toml` discovery, `advisories.ignore-expiry`, `advisories.ignore.allow`, and deprecation of `advisories.git-fetch-with-cli`).
- **`2026-02` – `2026-11`:** Ecosystem tool releases: `criterion 0.8.2` (`2026-02-04`), `cargo-fuzz 0.13.2` (`2026-06-09`), `cargo-semver-checks 0.51.0` (`2026-10-03`), `proptest 1.12.0` (`2026-10-10`), `cargo-about 0.9.3` (`2026-10-26`), `cargo-hack 0.6.46` (`2026-11`), `cargo-nextest 0.9.152` (`2026-11-13`), `cargo-machete 0.10.1` (`2026-11-16`), and `cargo-llvm-cov 0.9.2` (`2026-11-21`).
- *(Just prior to the 12-month window: Edition 2024 & `resolver = "3"` in Rust `1.85.0`; crates.io Trusted Publishing launch on `2025-07-11`; `cargo publish --workspace` stabilized in Rust `1.90.0` on `2025-09-18`; `faster_log`/`async_println` incident on `2025-09-24`; CodeQL Rust GA on `2025-10-14`.)*

### Verified Primary Sources & General References

| Source / Spec | Type | URL | Accessed | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- |
| The Cargo Book: Workspaces | Official Docs | <https://doc.rust-lang.org/cargo/reference/workspaces.html> | `2026-11-24` | Workspace inheritance, virtual vs. root packages, member globs |
| The Cargo Book: Dependency Resolution | Official Docs | <https://doc.rust-lang.org/cargo/reference/resolver.html> | `2026-11-24` | Edition 2024 `resolver = "3"`, `incompatible-rust-versions = "fallback"` |
| The Rustdoc Book: Lints | Official Docs | <https://doc.rust-lang.org/rustdoc/lints.html> | `2026-11-24` | `rustdoc::broken_intra_doc_links` and `RUSTDOCFLAGS` enforcement |
| The Rustup Book: Overrides | Official Docs | <https://rust-lang.github.io/rustup/overrides.html> | `2026-11-24` | `rust-toolchain.toml` channel, components, profile, targets |
| Announcing Rust 1.90.0 | Release Notes | <https://blog.rust-lang.org/2025/09/18/Rust-1.90.0/> | `2026-11-24` | Stabilization of `cargo publish --workspace` (`2025-09-18`) |
| Announcing Rust 1.92.0–1.99.0 (Index: 1.98.0) | Release Notes | <https://blog.rust-lang.org/2026/08/20/Rust-1.98.0/> | `2026-11-24` | Rust `1.98.0` release date (`2026-08-20`, current MSRV) and 2026 cadence |
| Announcing Rust 1.96.1 | Security Advisory | <https://blog.rust-lang.org/2026/06/30/Rust-1.96.1/> | `2026-11-24` | Bundled Cargo `libssh2` security patch (`2026-06-30`) |
| Announcing Rust 1.100.0 | Release Notes | <https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/> | `2026-11-24` | Rust `1.100.0` (`2026-11-12`): `!`, Cargo `min-publish-age`, unused deps, cache collisions, `--locked` install |
| crates.io Development Update (July 2025) | Official Blog | <https://blog.rust-lang.org/2025/07/11/crates-io-development-update-2025-07/> | `2026-11-24` | Trusted Publishing launch (RFC 3691, OIDC) |
| crates.io Development Update (January 2026) | Official Blog | <https://blog.rust-lang.org/2026/01/21/crates-io-development-update/> | `2026-11-24` | Trusted Publishing only mode, blocked `pull_request_target`/`workflow_run` triggers |
| Rust Blog: Malicious crates `faster_log` & `async_println` | Incident Report | <https://blog.rust-lang.org/2025/09/24/crates.io-malicious-crates-fasterlog-and-asyncprintln/> | `2026-11-24` | September 24, 2025 typosquatting and Ethereum/Solana private key stealer |
| Rust Blog: Malicious crate `rustdecimal` | Incident Report | <https://blog.rust-lang.org/2022/05/10/malicious-crate-rustdecimal/> | `2026-11-24` | May 2022 typosquatting incident targeting CI environments |
| GitHub Changelog: CodeQL Rust GA | Changelog | <https://github.blog/changelog/2025-10-14-codeql-scanning-rust-and-c-c-without-builds-is-now-generally-available/> | `2026-11-24` | CodeQL Rust GA on `2025-10-14` |
| `cargo-deny` Book & CHANGELOG | Official Docs / Repo | <https://embarkstudios.github.io/cargo-deny/> | `2026-11-24` | Schema v2 defaults, `0.22.0` (`2026-11-19`) `.config/deny.toml`, `ignore-expiry`, `std-replacements`, deprecations |
| `cargo-about` Book | Official Docs | <https://embarkstudios.github.io/cargo-about/> | `2026-11-24` | `accepted` priority list, `ignore-dev-dependencies`, `ignore-build-dependencies`, `0.9.3` (`2026-10-26`) |
| `cargo-nextest` Documentation & Releases | Official Docs | <https://nexte.st/docs/configuration/> | `2026-11-24` | Up to 3x speedup vs `cargo test`, CI profiles, JUnit XML, `0.9.152` (`2026-11-13`) |
| SPDX License List: `Unicode-3.0` & `Unicode-DFS-2016` | Spec | <https://spdx.org/licenses/Unicode-DFS-2016.html> | `2026-11-30` | Active status of `Unicode-DFS-2016` alongside `Unicode-3.0` on SPDX `v3.29.0` |
| `cargo-llvm-cov` | Official Repo | <https://github.com/taiki-e/cargo-llvm-cov> | `2026-11-24` | Cross-platform `-C instrument-coverage`, nextest integration, nightly doctests/branch (`0.9.2`, `2026-11-21`) |
| `cargo-hack` | Official Repo | <https://github.com/taiki-e/cargo-hack> | `2026-11-24` | `--rust-version`, `--feature-powerset`, `0.6.46` (early Nov 2026) |
| `cargo-machete` | Official Repo | <https://github.com/bnjbvr/cargo-machete> | `2026-11-24` | Text heuristic vs `cargo-udeps`, `--with-metadata`, `[package.metadata.cargo-machete]`, `0.10.1` (`2026-11-16`) |
| `cargo-semver-checks` & Predrag Gruevski Study | Official Repo / Study | <https://predr.ag/blog/semver-in-rust-tooling-breakage-and-edge-cases/> | `2026-11-24` | >1 in 6 top-1,000 crates accidentally broke SemVer (~1 in 31 releases); `0.51.0` (`2026-10-03`), `--baseline-rev` |
| `cargo-fuzz` & `proptest` | Official Repo / Crate | <https://github.com/rust-fuzz/cargo-fuzz> | `2026-11-24` | `cargo-fuzz 0.13.2` (`2026-06-09`), `libfuzzer-sys 0.4.13`, `proptest 1.12.0` (`2026-10-10`) |
| `Swatinem/rust-cache` & `crates-io-auth-action` | Official Repos | <https://github.com/Swatinem/rust-cache> | `2026-11-24` | `rust-cache v2.9.3` (`2025-11-26`) `save-if`, `crates-io-auth-action v1.0.6` (`2026-10-21`) |
| Alternative Rust Tools (`cargo-vet`, `divan`, `gungraun`, `bolero`, `Miri`, `Kani`) | Official Repos / General Reference | <https://github.com/mozilla/cargo-vet> | `2026-11-24` | Human-reviewed diff ledgers, fast/deterministic benchmarking, unified fuzz/model-checking alternatives |
| OSS Reference Repos (`ruff`, `tokio`, `clap`, `ripgrep`, `biome`, `mise`) | OSS Repos | <https://github.com/astral-sh/ruff> | `2026-11-24` | Workspace lint inheritance, `edition = "2024"`, MSRV pins, `nextest`, `cargo-hack`, `deny.toml`, `mise` |

### Unverified Leads

- **Exact day-of-month release dates:** `cargo-hack 0.6.46` was verified as early November 2026 and `libfuzzer-sys 0.4.13` as June 2026; exact day-of-month tags were not confirmed from primary tag HTML.
- **Rust `1.98` behavior on `global-min-publish-age`:** `.cargo/config.toml` already renders `[registry] global-min-publish-age = "7 days"` (`T14`), but whether `cargo` in Rust `1.98` (`RUST_MSRV`) silently ignores or emits a warning on that Rust `1.100.0` key must be verified by running `mise run rust:compat` in Stage C.

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts

- `blocks/rust/block.toml`, `blocks/rust/tools.toml.jinja`, `blocks/rust/mise.toml.jinja`, `blocks/rust/ci/{quality,functional,build}.yml.jinja` *(re-verified `2026-11-30`: `integrity.yml.jinja` was removed in the 4-stage CI simplification)*
- `blocks/docs/ci/docs.yml.jinja` *(post-E2E `docs-build` running `rust:docs`)* and `blocks/{python,node}/ci/quality.yml.jinja` *(Stage 1 consolidation parity)*
- `blocks/desktop/block.toml`, `blocks/desktop/mise.toml.jinja` *(cross-workspace `.config/deny.toml` and `.config/about.toml` interaction)*
- `includes/rust.jinja`, `includes/ci.jinja`, `extensions/blocks.py`, `extensions/versions.py`, `copier.yml`
- `template/{% if 'rust' in enabled_blocks %}.cargo{% endif %}/config.toml.jinja`
- `template/{% if 'rust' in enabled_blocks %}Cargo.toml{% endif %}.jinja`
- `template/{% if 'rust' in enabled_blocks %}rust-toolchain.toml{% endif %}.jinja`
- `template/.config/{% if 'rust' in enabled_blocks %}deny.toml{% endif %}.jinja`, `template/.config/{% if 'rust' in enabled_blocks %}nextest.toml{% endif %}.jinja`, `template/.config/{% if 'rust' in enabled_blocks %}about.toml{% endif %}.jinja`, `template/.config/{% if 'rust' in enabled_blocks %}about.hbs{% endif %}.jinja`
- `template/.config/mise/config.toml.jinja`, `template/.config/mise/conf.d/{% if 'rust' in enabled_blocks %}rust.toml{% endif %}.jinja`, `template/.config/agents.toml.jinja`
- `template/{% if 'rust' in enabled_blocks %}{{ block_folders['rust'] }}{% endif %}/{{% if block_folders['rust'] != '.' %}{Cargo.toml,README.md},src/lib.rs,tests/analyze.rs,{% if benchmarks | default(false) %}benches/analyze.rs,{% if fuzzing | default(false) %}fuzz/{Cargo.toml,fuzz_targets/analyze.rs}}`
- `template/.agents/skills/{% if 'rust' in enabled_blocks %}rust{% endif %}/SKILL.md.jinja`
- `template/.config/mise/tasks/release/{% if 'rust' in enabled_blocks %}stamp{% endif %}.jinja`, `template/.config/mise/tasks/release/{build,notices,pr,verify}.jinja`
- `template/.config/mise/tasks/repo/{gen,_metadata.py}.jinja`, `template/.config/mise/tasks/core/{% if 'python' in enabled_blocks or 'rust' in enabled_blocks %}coverage-baseline{% endif %}.jinja`, `template/.config/mise/tasks/template/{% if size != 'general' %}strip{% endif %}.jinja`
- `template/.github/workflows/{ci,pr,release,release-pr,weekly,security}.yml.jinja`
- `examples/polyglot/answers.yml`, `tests/integration/test_render_structure.py` (`TestRustBlock`, `TestRustRelease`), `tests/integration/test_github_files.py`, `tests/renders/test_render_verbs.py` (`TestRustVerbs`)
- Sibling concept docs: `docs/concepts/workflows/ci-pipeline-and-pr-checks.md`, `docs/concepts/tooling/licensing-reuse-and-notices.md`, `docs/concepts/tooling/supply-chain-defense-in-depth.md`, `docs/concepts/tooling/testing-strategy-and-examples.md`

> [!NOTE]
> **PRD Task Row (`T36`) Discrepancies Found During Audit:**
>
> 1. `plans/docs-deep-dives-prd.md:196` omits `proptest` (added to `Cargo.toml` and `src/lib.rs` when `fuzzing = true`), `.config/about.hbs`, `.cargo/config.toml` (`T14`), `includes/rust.jinja`, `release:stamp`, crates.io Trusted Publishing (`crates-io-auth-action`), and CodeQL Rust (`security.yml.jinja`). It also names root `deny.toml`, whereas `deny.toml` now renders at `.config/deny.toml`.
> 2. The listed paths `crates/core/`, `benches/`, and `fuzz/` only match `primary != rust`; when `primary = rust`, the core crate sits at `.` with root `src/`, `tests/`, `benches/`, and `fuzz/` (`extensions/blocks.py:232-239,445-455`).
> 3. Listing `semver-checks` alongside active gates implies it runs automatically, whereas `rust:semver` is unwired in CI and fails on `version = "0.0.0"` / unpublished crates (`G2`).

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup (`2026-11-30`) | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Workspace & `primary = rust` layout** | Virtual workspace for polyglot crates or root-package workspace for Rust-first repos; centralized `[workspace.package]` and `[workspace.dependencies]` | `Cargo.toml.jinja:26-107` and `includes/rust.jinja:8-72` render a virtual workspace (`crates/*`, `examples/*/rust`) when `primary != rust`, or root package `<slug>` when `primary = rust` (with `"NOTICE"` in `include` per `T23`); `src-tauri` stays isolated (`blocks/desktop/block.toml:12-14`) | None | Clean separation keeps `examples/*/rust` strip-safe (`template:demo`) and isolates WebKitGTK from core Rust CI |
| **Edition 2024 & `resolver = "3"`** | `edition = "2024"` and `resolver = "3"` for MSRV-aware dependency resolution | `Cargo.toml.jinja:27,43` sets `resolver = "3"` and `edition = "2024"` in `[workspace.package]` (`fuzz/Cargo.toml.jinja:13` also uses `edition = "2024"`) | None | Enables MSRV-aware `cargo update` automatically |
| **Toolchain Pinning & Renovate Updates** | Exact `rust-toolchain.toml` channel kept current via automated dependency updates in a clear PR group | `rust-toolchain.toml.jinja:7-16` pins `RUST_STABLE` (`"1.100.0"`) and claims Renovate's `"toolchain"` group updates it (`extensions/versions.py:69`); however, `repo/gen.jinja:345-358,455-466` enables `custom.regex` while skipping it at line 357 | Minor/Moderate (`G1`) | Grouping `custom.regex` into a dedicated `"rust toolchain"` group avoids blocking weekly Actions/mise PRs if a new Rust release triggers a new Clippy pedantic lint |
| **Stage 1 CI Consolidation** | One Stage 1 quality job per language ecosystem combining format, lint, and security/license scans | `python-quality` folds `python:security` and `node-quality` folds `node:security` (`test_python_and_node_license_checks_fold_into_quality`); `blocks/rust/ci/quality.yml.jinja` still spawns two runners (`rust-quality` + `rust-security`) | Moderate (`G11`) | Folding `rust:security` into `rust-quality` halves Stage 1 Rust runners/artifacts and matches `python-quality`/`node-quality` |
| **MSRV & Feature-Matrix Compatibility** | Declare `rust-version` in `Cargo.toml` and verify both MSRV and feature combinations with `cargo-hack` | `Cargo.toml.jinja:45` sets `rust-version = "1.98"`; `blocks/rust/mise.toml.jinja:208` runs `cargo hack check --rust-version --workspace --all-targets --locked` (`rust-compat` moved to `ci/functional.yml.jinja:82-96`) without `--feature-powerset` | Minor (`G6`) | Adding `--feature-powerset` catches feature-gating bugs with zero overhead while crates have no optional features |
| **Workspace Lints, Docs & Formatting** | Central `[workspace.lints]` with `unsafe_code`, `unreachable_pub`, Clippy pedantic, `rustdoc::broken_intra_doc_links`, and `unexpected_cfgs` declarations; `RUSTDOCFLAGS="-D warnings"` | `Cargo.toml.jinja:115-123` sets `unsafe_code = "forbid"`, `missing_docs = "warn"`, `pedantic = "warn"`, `module_name_repetitions = "allow"`; omits `unreachable_pub`, `[workspace.lints.rustdoc]`, and `cfg(fuzzing)`. `blocks/rust/mise.toml.jinja:189-200` skips `cargo doc` when `docs` is off and omits `RUSTDOCFLAGS="-D warnings"` | Minor (`G3`, `G7`) | Tightening lints and checking `cargo doc` warnings prevents silent broken intra-doc links even without the Zensical `docs` block |
| **Unused Dependency Detection** | Fast stable check (`cargo machete --with-metadata`) or Rust `1.100` native Cargo unused-dep reporting (once MSRV >= `1.100`) | `blocks/rust/mise.toml.jinja:47` runs bare `cargo machete` without `--with-metadata` | Minor (`G8`) | `--with-metadata` reduces false positives on renamed or workspace-inherited crates without requiring nightly |
| **Supply-Chain & License Governance** | `cargo-deny` v2 defaults at `.config/deny.toml`, shared SPDX allowlist (`Unicode-DFS-2016` + `Unicode-3.0`), expiry-bounded ignores, `bans.std-replacements`, Cargo `min-publish-age`, and CodeQL Rust | `T22` landed `unsound = "all"` (`deny.toml.jinja:15`) and `T23` kept active `Unicode-DFS-2016` w/ parity test (`test_deny_and_about_allowlists_match`), but `.config/deny.toml` still omits `unmaintained = "all"`, `ignore-expiry`, and `std-replacements`, and duplicates the 11-license list across `deny.toml.jinja` and `about.toml.jinja` | Moderate (`G4`, `G5`, `G9`) | Centralizing the active 11-license list in `includes/rust.jinja` prevents drift while preserving `T23`; `0.20`–`0.22` hardening completes policy |
| **Testing & Flaky Detection** | `cargo-nextest` for isolated parallel unit/integration tests + `cargo test --doc` + CI JUnit flaky summary | `blocks/rust/mise.toml.jinja:50-92`, `.config/nextest.toml.jinja:12-27` (`retries = 0`, scoped overrides), and `ci/functional.yml.jinja:6-80` run cadence-filtered (`TEST_CADENCE`) nextest + `--doc` + `ci.flaky_summary` | None | Zero blanket retries surfaces real timing flakes; weekly runs cover full `on_weekly` suites |
| **Code Coverage & Ratchet** | Cross-platform `cargo-llvm-cov` paired with `nextest`, PR diff feedback, and nightly baseline ratchet | PR Linux `rust-test` runs `cargo llvm-cov nextest` + `diff-cover` to `$GITHUB_STEP_SUMMARY`; nightly `rust-cov` runs `rust:cov` (`COVERAGE_BASE`) and updates `.coverage-baseline.json` bidirectionally (`0.5`-pt deadband) | Intentional (`G10`) | Line coverage via `nextest` stays on stable Rust; doctests/branch coverage omitted to avoid nightly CI dependency |
| **SemVer Enforcement** | Automated `cargo-semver-checks` against last published version or tag baseline | `blocks/rust/mise.toml.jinja:211-213` defines bare `cargo semver-checks --workspace`, which fails on `version = "0.0.0"` / unpublished crates and is unwired (`integrity.yml.jinja` was removed) | Major (`G2`) | Resolving the latest `v*` tag via `--baseline-rev` and folding into `rust-compat` (zero extra runners) automates SemVer before merge |
| **Release Stamping, Bundling & Trusted Publishing** | `release:stamp` + `cargo publish --workspace`, `README`/`LICENSE`/`NOTICE` checks, zero-SaaS egress, OIDC `crates-io-auth-action`, and zero build cache | `release/stamp.jinja`, `blocks/rust/mise.toml.jinja:175-186` (`README.md`, `LICENSE`, `NOTICE` check via `T23`), `release.yml.jinja:320-355` (`bullfrog`, OIDC, `cache=false`) all active | None | Matches Rust `1.90+` workspace publishing, Apache-2.0 notice compliance, and crates.io OIDC best practices |
| **Optional Benchmarks & Fuzz/PBT** | `criterion` (`benches/`) for microbenchmarks; `cargo-fuzz` + `proptest` outside main workspace for nightly fuzzing + stable PBT | `Cargo.toml.jinja:63-70`, `fuzz/Cargo.toml.jinja:10-32`, `blocks/rust/mise.toml.jinja:120-154`, and `weekly.yml.jinja:112-142` implement all three cleanly (`fuzz/corpus` cached on `main`) | None (`G10`) | Isolated `fuzz/` workspace keeps nightly `libfuzzer-sys` out of stable builds; `proptest` validates invariants in PR `nextest` runs |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

In the ideal `rust` block setup, one shared Cargo workspace (`Cargo.toml`) centralizes package metadata, dependency versions, and compiler/rustdoc lints while decoupling deterministic contributor tooling (`rust-toolchain.toml`) from consumer compatibility (`rust-version` MSRV) and enforcing every quality, supply-chain, doc, and SemVer invariant through uniform `mise` verbs and the 4-stage CI pipeline (`quality`, `functional`, `build`, `e2e`).

- **Single workspace, dual layout:** Use a virtual workspace (`crates/*`) in polyglot repos and a root-package workspace (`src/`) when `primary = rust`, with `[workspace.package]`, `[workspace.dependencies]`, `[workspace.lints]`, `edition = "2024"`, and `resolver = "3"` ([Cargo Workspaces](https://doc.rust-lang.org/cargo/reference/workspaces.html), [Resolver Reference](https://doc.rust-lang.org/cargo/reference/resolver.html)).
- **Pinned compiler, separate MSRV & feature matrix:** Pin an exact stable compiler in `rust-toolchain.toml` grouped in its own `"rust toolchain"` Renovate rule (`D3.1`), while testing `rust-version` across `--feature-powerset` via `cargo-hack` in `functional` CI ([Rustup Overrides](https://rust-lang.github.io/rustup/overrides.html), [cargo-hack](https://github.com/taiki-e/cargo-hack)).
- **Strict lint & rustdoc baseline:** Forbid `unsafe_code`, warn on `missing_docs`, `unreachable_pub`, and `rustdoc::broken_intra_doc_links`, pass `RUSTDOCFLAGS="-D warnings"` during `rust:docs` even when `docs` is disabled, run `cargo machete --with-metadata` on stable, and fold strict `rust:docs` + `rust:security` into a single Stage-1 `rust-quality` job matching Python/Node ([Rustdoc Lints](https://doc.rust-lang.org/rustdoc/lints.html), [cargo-machete](https://github.com/bnjbvr/cargo-machete)).
- **Fast isolated tests & cross-platform coverage:** Pair `TEST_CADENCE`-aware `cargo-nextest` (`retries = 0`) and `cargo test --doc` with PR `diff-cover` and nightly `cargo-llvm-cov` + an upward-only `0.5`-point ratchet ([cargo-nextest](https://nexte.st/docs/configuration/), [cargo-llvm-cov](https://github.com/taiki-e/cargo-llvm-cov)).
- **Single-source supply-chain & SPDX policy:** Centralize one verified 11-license SPDX allowlist (keeping active `Unicode-DFS-2016` per `T23`) in `includes/rust.jinja` for `.config/deny.toml` and `.config/about.toml`, pair `T22`'s `unsound = "all"` with `unmaintained = "all"`, `ignore-expiry = "P90D"`, and `std-replacements = "warn"`, retain `[registry] global-min-publish-age = "7 days"` (`T14`), and rely on zero-SaaS `bullfrogsec/bullfrog` + CodeQL Rust ([cargo-deny CHANGELOG](https://github.com/EmbarkStudios/cargo-deny/blob/main/CHANGELOG.md), [SPDX Unicode-DFS-2016](https://spdx.org/licenses/Unicode-DFS-2016.html), [Rust 1.100.0](https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/)).
- **Tag-baseline SemVer & keyless publishing:** Resolve the latest `v*` tag as `--baseline-rev` for `cargo-semver-checks` inside `functional` `rust-compat` (`fetch_depth=0`), keep `0.0.0` in git, stamp versions at tag time (`release:stamp`), check `README.md`/`LICENSE`/`NOTICE` in `rust:build`, and publish with zero build cache via OIDC `crates-io-auth-action` and `cargo publish --workspace` ([SemVer Study](https://predr.ag/blog/semver-in-rust-tooling-breakage-and-edge-cases/), [crates.io Development Update](https://blog.rust-lang.org/2026/01/21/crates-io-development-update/)).

#### 2. Directory & File Structure: Current vs. Ideal

*(Block-rendered only: rendered when `rust` is in `enabled_blocks` inside `polyglot` or `primary = rust` / `web`. When `primary = rust`, the core crate sits at `.` (`src/`, `tests/`, `benches/`, `fuzz/`) rather than `crates/core/`.)*

```text
Current Repo Setup (Post-T01–T32 As-Is)
├── blocks/rust/
│   ├── block.toml                         [keep]
│   ├── tools.toml.jinja                   [keep]
│   ├── mise.toml.jinja                    [T23/T29 landed; change - G2,G3,G6,G8]
│   └── ci/
│       ├── quality.yml.jinja              [splits rust-quality & rust-security - Q3,Q4]
│       ├── functional.yml.jinja           [holds rust-test, rust-compat, rust-cov - G2,G6]
│       └── build.yml.jinja                [keep: verifies README, LICENSE, NOTICE]
├── includes/rust.jinja                    [change - G4]
├── extensions/versions.py                 [change - G1]
├── template/
│   ├── Cargo.toml.jinja                   [change - G7]
│   ├── rust-toolchain.toml.jinja          [change - G1]
│   ├── .cargo/config.toml.jinja           [keep: T14 landed - verify 1.98]
│   ├── .config/
│   │   ├── deny.toml.jinja                [T22 unsound & T23 note landed; add G4,G5]
│   │   ├── about.toml.jinja               [T23 note landed; add G4]
│   │   ├── about.hbs.jinja                [keep]
│   │   ├── nextest.toml.jinja             [keep: T29 retries=0 landed]
│   │   └── mise/
│   │       ├── conf.d/rust.toml.jinja     [keep]
│   │       └── tasks/
│   │           ├── release/stamp.jinja    [keep]
│   │           └── repo/gen.jinja         [change - G1]
│   ├── .agents/skills/rust/SKILL.md.jinja [change - G2,G3,G11]
│   └── crates/core/ (or . if primary=rust)[keep]
├── docs/concepts/                         [author blocks/rust.md; sync sibling docs]
└── tests/
    ├── integration/test_render_structure.py [change - G1,G2,G4,G5,G7,G11]
    └── renders/test_render_verbs.py       [change - G2,G3,G6,G8]
```

```text
Ideal Target Setup (After Stage C & D)
├── blocks/rust/
│   ├── block.toml                         [keep]
│   ├── tools.toml.jinja                   [keep]
│   ├── mise.toml.jinja                    [updated - G2,G3,G6,G8: machete --with-metadata, strict rustdoc, --feature-powerset, --baseline-rev]
│   └── ci/
│       ├── quality.yml.jinja              [updated - D2.4+D2.2: single rust-quality job w/ fmt, lint, security, strict rust:docs]
│       ├── functional.yml.jinja           [updated - D2.1: rust-compat also runs rust:semver w/ fetch_depth=0]
│       └── build.yml.jinja                [keep]
├── includes/rust.jinja                    [updated - G4: shared rust_accepted_licenses incl. active Unicode-DFS-2016]
├── extensions/versions.py                 [updated - G1: aligned rust toolchain group comment]
├── template/
│   ├── Cargo.toml.jinja                   [updated - G7: unreachable_pub, rustdoc lints, cfg fuzzing]
│   ├── rust-toolchain.toml.jinja          [updated - G1: aligned rust toolchain group comment]
│   ├── .cargo/config.toml.jinja           [keep: verified on 1.98 MSRV]
│   ├── .config/
│   │   ├── deny.toml.jinja                [updated - G4,G5: consume shared list, add unmaintained/ignore-expiry/std-replacements]
│   │   ├── about.toml.jinja               [updated - G4: consume shared license list]
│   │   ├── about.hbs.jinja                [keep]
│   │   ├── nextest.toml.jinja             [keep]
│   │   └── mise/
│   │       ├── conf.d/rust.toml.jinja     [keep]
│   │       └── tasks/
│   │           ├── release/stamp.jinja    [keep]
│   │           └── repo/gen.jinja         [updated - G1,Q1: explicit rust toolchain Renovate group]
│   ├── .agents/skills/rust/SKILL.md.jinja [updated - G2,G3,G11: document consolidated CI, SemVer & strict rustdoc]
│   └── crates/core/ (or . if primary=rust)[keep]
├── docs/concepts/
│   ├── blocks/rust.md                     [added - Stage D newcomer-first concept essay]
│   └── ... sibling concept docs           [updated - D4.3 cross-doc alignment]
└── tests/
    ├── integration/test_render_structure.py [updated - G1,G2,G4,G5,G7,G11]
    └── renders/test_render_verbs.py       [updated - G2,G3,G6,G8]
```

#### 3. Architecture & Execution Flows: Current vs. Ideal

##### Flow Pair 1 — Local Verbs to Simplified 4-Stage CI and Docs Pipeline

Current (Post-T32 As-Is):

```mermaid
flowchart LR
    tmpl["Template Rust manifests"] --> mise[".config/mise/config.toml rust verbs"]
    mise --> q1["Stage 1 rust-quality with bare machete"]
    mise --> q2["Stage 1 separate rust-security runner"]
    mise --> f1["Stage 2 rust-test with TEST_CADENCE and diff-cover"]
    mise --> f2["Stage 2 rust-compat without feature-powerset"]
    mise --> b1["Stage 3 rust-build plus Stage 4 docs-build"]
    docs["rust:docs skipped without docs block"] --> noop1["No RUSTDOCFLAGS check"]
    semver["rust:semver unwired in CI"] --> noop2["Fails on 0.0.0 baseline"]
```

Ideal (Target):

```mermaid
flowchart LR
    tmpl["Template Rust manifests"] --> mise[".config/mise/config.toml rust verbs"]
    mise --> q1["Stage 1 single rust-quality job with fmt, lint, security, strict rustdoc"]
    mise --> f1["Stage 2 rust-test with diff-cover and nightly rust-cov ratchet"]
    mise --> f2["Stage 2 rust-compat with feature-powerset and rust:semver tag baseline"]
    mise --> b1["Stage 3 rust-build verifying README, LICENSE, NOTICE"]
    b1 --> docs["Post-E2E docs-build publishing rust:docs"]
```

##### Flow Pair 2 — Toolchain Updates, Single-Source SPDX Policy & Release Flow

Current (Post-T23 As-Is):

```mermaid
flowchart LR
    rt["rust-toolchain.toml"] --> gen["repo:gen custom.regex"]
    gen --> ren["Ungrouped Renovate compiler PRs"]
    deny["Duplicated allowlist in .config/deny.toml"] --> par["Parity check via T23 with active Unicode-DFS-2016"]
    about["Duplicated allowlist in .config/about.toml"] --> par
    rel["release:stamp 0.0.0 to tag"] --> pub["OIDC crates-io-auth-action and cargo publish --workspace"]
```

Ideal (Target):

```mermaid
flowchart LR
    rt["rust-toolchain.toml"] --> gen["repo:gen custom.regex"]
    gen --> ren["Dedicated rust toolchain Renovate group"]
    inc["includes/rust.jinja shared SPDX list"] --> deny[".config/deny.toml with 0.22 policy and Unicode-DFS-2016"]
    inc --> about[".config/about.toml consuming shared list"]
    cargo[".cargo/config.toml 7d cooldown"] --> rel["release:stamp 0.0.0 to tag"]
    about --> rel
    rel --> pub["OIDC crates-io-auth-action and cargo publish --workspace"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Ideal Action | Gap / Q |
| :--- | :--- | :--- | :--- | :--- |
| `Cargo.toml` | `Template-managed` (`template/.../Cargo.toml.jinja` + `includes/rust.jinja`) | Workspace layout, `resolver = "3"`, `edition = "2024"`, `rust-version`, `NOTICE` include (`T23`), lints | Add `unreachable_pub`, `[workspace.lints.rustdoc]`, `cfg(fuzzing)` | `G7` |
| `rust-toolchain.toml` | `Template-managed` (`template/.../rust-toolchain.toml.jinja` + `extensions/versions.py`) | `rust:setup`, `Swatinem/rust-cache`, `repo:gen` Renovate `custom.regex` | Update Renovate group comment to match `Q1` | `G1`, `Q1` |
| `.cargo/config.toml` | `Template-managed` (`template/.../.cargo/config.toml.jinja`) | Local `cargo update` 7d cooldown (`global-min-publish-age`); `rust:compat` | Keep (`T14`); verify `1.98` MSRV ignores key cleanly in Stage C | `G9` |
| `.config/deny.toml` | `Template-managed` (`template/.config/.../deny.toml.jinja`); `[protected]` in `agents.toml` | `rust:security`, `desktop:security`, `_metadata.py` Security Insights | Consume shared active 11-license list via `includes/rust.jinja` (`T23` compliant); add `unmaintained = "all"`, `ignore-expiry = "P90D"`, `std-replacements = "warn"` (`unsound = "all"` landed via `T22`) | `G4`, `G5` |
| `.config/about.toml` & `.config/about.hbs` | `Template-managed` (`template/.config/.../about.{toml,hbs}.jinja`) | `release:notices` -> `dist/THIRD_PARTY_LICENSES.txt` | Consume shared SPDX allowlist from `includes/rust.jinja` | `G4` |
| `.config/nextest.toml` | `Template-managed` (`template/.config/.../nextest.toml.jinja`) | `rust:test-unit`, `rust:test-int`, `rust:cov`, `rust-test` JUnit flaky summary | Keep (`T29` `retries = 0` + scoped overrides) | `G10` |
| `.config/mise/conf.d/rust.toml` | `Seed-once` (`_skip_if_exists`; `blocks/rust/tools.toml.jinja`) | Pinned `cargo-*` CLIs; Renovate `mise` manager; `mise.lock` | Keep as-is | — |
| `.config/mise/config.toml` (`rust:*` tasks) | `Block-fragment` (`blocks/rust/mise.toml.jinja`) | All `rust:*` verbs (`TEST_CADENCE` + `NOTICE` check already landed) | Update `rust:lint` (`--with-metadata`), `rust:docs` (`RUSTDOCFLAGS`), `rust:compat` (`--feature-powerset`), `rust:semver` (`--baseline-rev`) | `G2`, `G3`, `G6`, `G8` |
| `.github/workflows/ci.yml` (`rust-*` jobs) | `Block-fragment` (`blocks/rust/ci/{quality,functional,build}.yml.jinja` -> `ci.yml.jinja`) | 4-stage CI pipeline (`quality`, `functional`, `build`, `e2e`) + `docs-build` | Fold `rust-security` & strict `rust:docs` into `rust-quality` (`Q3`, `Q4`); run `rust:semver` inside `rust-compat` (`Q2`) | `G2`, `G3`, `G11` |
| `.github/workflows/{release,weekly,security,nightly}.yml` | `Template-managed` (`template/.github/workflows/*.yml.jinja`) | `bullfrog`, `release:stamp` + OIDC, weekly `rust:fuzz` + `TEST_CADENCE=weekly`, nightly `rust-cov`/`coverage-baseline`, CodeQL Rust | Keep as-is | `G10` |
| `.config/mise/tasks/release/stamp` | `Template-managed` (`template/.config/mise/tasks/release/stamp.jinja`) | `release:build` and `release.yml` `crates`/`cli`/`wheels`/`desktop` jobs | Keep as-is | `G10` |
| `.config/mise/tasks/repo/gen` & `.github/renovate.json5` | `Template-managed` + `Derived` (`repo/gen.jinja` -> `mise run repo:gen`) | Renovate `cargo` + `custom.regex` (`rust-toolchain.toml`), `filters.yml`, `CODEOWNERS` | Add `custom.regex` rule into `"rust toolchain"` (`Q1`) | `G1`, `Q1` |
| `.agents/skills/rust/SKILL.md` | `Template-managed` (`template/.agents/skills/.../SKILL.md.jinja`) | Agent path triggers & Rust workspace guidance (`agents:verify`) | Document consolidated CI jobs, tag-baseline `rust:semver`, and strict `rust:docs` | `G2`, `G3`, `G11` |
| `crates/core/` (or root `src/`, `tests/`, `benches/`, `fuzz/`) | `Project-owned` (seeded with `template:demo` markers; `template:strip`) | Unit/integration/doc tests, optional `criterion` bench, isolated nightly `cargo-fuzz` + `proptest` | Keep as-is | `G10` |
| `docs/concepts/blocks/rust.md` & sibling docs | `Repo-only Docs` | Newcomer onboarding & cross-doc consistency (`licensing`, `ci-pipeline`, `supply-chain`, PRD) | Author newcomer-first essay (no gap mechanics) + sync overlapping references (`D4.3`) | Stage D |
| `tests/{integration,renders}/` | `Generator-only` (`test_render_structure.py`, `test_github_files.py`, `test_render_verbs.py`) | Enforces workspace layout, pins, consolidated CI jobs, `release:stamp`, and `rust:*` verbs | Update `test_ci_runs_every_rust_stage` & add assertions for `G1`–`G8`, `G11` | `G1`–`G8`, `G11` |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Already landed via `T01`–`T32` (re-verified `2026-11-30`):** `.config/deny.toml` relocation & `unsound = "all"` (`T22`), `.cargo/config.toml` 7d cooldown (`T14`), active SPDX `v3.29.0` `Unicode-DFS-2016` retention + sync comments + `test_deny_and_about_allowlists_match` + `NOTICE` check in `rust:build` (`T23`), `nextest` `retries = 0` + `TEST_CADENCE` + PR `diff-cover` + nightly `rust-cov`/`coverage-baseline` (`T11`, `T29`), zero-SaaS `bullfrogsec/bullfrog` (`T09`), and 4-stage CI with post-E2E `docs-build` (`T10`, `T32`).
- **Quick wins / low-risk alignments (`G4`, `G6`, `G7`, `G8`):** Centralizing the active SPDX list in `includes/rust.jinja` (`G4`), adding `--feature-powerset` to `rust:compat` (`G6`), tightening `[workspace.lints]` in `Cargo.toml.jinja` (`G7`), and adding `--with-metadata` to `cargo machete` (`G8`).
- **Structural / CI / doc changes (`G1`, `G2`, `G3`, `G5`, `G11`, Stage D):** Update `repo/gen.jinja` (`G1`), `blocks/rust/mise.toml.jinja` + `blocks/rust/ci/{quality,functional}.yml.jinja` (`G2`, `G3`, `G11`), `.config/deny.toml.jinja` (`G5`), tests, and overlapping sibling docs (`D4.3`); propagate via `mise run self`, `gen`, `format`, and `snapshots`, then verify `mise run check`, `self --check`, `test-int`, `docs:links`, `docs:prose`, and `polyglot` Rust verbs.
- **Backwards compatibility & migration impact:** No new `_migrations` script in `copier.yml` is required because every changed file is `Template-managed`, `Block-fragment`, or `Derived`. Existing adopters running `copier update` may see new lint warnings if existing code has overly broad `pub` items (`unreachable_pub`), broken intra-doc links (`RUSTDOCFLAGS="-D warnings"`), or transitive unmaintained crates under hardened `.config/deny.toml`; note these cleanly in `CHANGELOG.md`.
- **Cross-topic dependencies & boundaries:** Coordinates with `T07` (`mise` tasks), `T10`/`T32` (4-stage CI + `docs-build`), `T13` (`release:stamp` + OIDC), `T14` (`.cargo/config.toml`; also note Dependabot `repo/gen.jinja:510-516` uses `folder` `crates/core` rather than `/` when `primary != rust`—flag for `T14`/`T02`), `T15` (`fuzz/corpus` cache & CodeQL Rust), `T22`/`T23` (`deny.toml` / SPDX parity), `T29` (`TEST_CADENCE` / coverage), and dependent blocks `T37` (`cli`), `T38` (`python-ext`), `T39` (`wasm`), and `T45` (`desktop` isolated `src-tauri` sharing `.config/deny.toml` & `.config/about.toml`).
- **What we intentionally keep as-is (`G9`, `G10`):** Omit `cargo-vet` from the baseline (`G9`), keep `rustfmt` defaults without `rustfmt.toml`, keep stable line-only `rust:cov` + `TEST_CADENCE` `nextest`, keep `criterion` (local) and `cargo-fuzz` + `proptest`, keep `llvm-tools-preview`, keep `0.0.0` + `release:stamp`, and keep `Swatinem/rust-cache` with `save-if: main` and `cache=false` on release jobs (`G10`).

## Stage B — Reconciliation Decision *(Approved Sign-Off Record)*

> [!NOTE]
> All 13 decisions were approved on `2026-11-30` (`D1.1`–`D4.3`, `SETTLED_OVERRIDES: none`, with `D2.2 = B` keeping strict `rust:docs` in post-E2E `docs-build` rather than Stage 1 `rust-quality`).

### Disposition per Gap

| Gap | Approved Path Forward | Disposition | Supporting Source & Cost / Impact |
| :--- | :--- | :--- | :--- |
| **G1: `rust-toolchain.toml` ungrouped in Renovate** | Add explicit `"rust toolchain"` `packageRule` for `custom.regex` (`rust-toolchain.toml`) in `template/.config/mise/tasks/repo/gen.jinja` and align comments in `rust-toolchain.toml.jinja` and `extensions/versions.py` *(Flow Pair 2)* | `Approved (D3.1: A)` | [Rust 1.96.1](https://blog.rust-lang.org/2026/06/30/Rust-1.96.1/) · **Change cost:** 3 source files + snapshot refresh (`.github/renovate.json5`, `rust-toolchain.toml`, `.config/mise/tasks/repo/gen`). |
| **G2: `rust:semver` unwired in 4-stage CI & broken on `0.0.0`** | Update `rust:semver` (`blocks/rust/mise.toml.jinja`) to resolve the latest `v*` tag and run `--baseline-rev "$last_tag" --release-type minor` (skipping cleanly when no tag exists), run it inside `rust-compat` in `blocks/rust/ci/functional.yml.jinja` (`fetch_depth=0`), and document in `SKILL.md.jinja` *(Flow Pair 1)* | `Approved (D2.1: A)` | [SemVer Study](https://predr.ag/blog/semver-in-rust-tooling-breakage-and-edge-cases/) · **Change cost:** 3 source files + tests/snapshots (`.config/mise/config.toml`, `.github/workflows/ci.yml`, `SKILL.md`); zero extra CI runners. |
| **G3: `rust:docs` ignores `RUSTDOCFLAGS` & skips without `docs`** | Set `RUSTDOCFLAGS="${RUSTDOCFLAGS:--D warnings}"` in `rust:docs` (`blocks/rust/mise.toml.jinja`) and always run `cargo doc --workspace --no-deps --locked --quiet` (gating only the copy to `docs/api/rust/` on `zensical.toml`), while keeping CI invocation in post-E2E `docs-build` rather than Stage 1 `rust-quality` *(Flow Pair 1)* | `Approved (D2.2: B)` | [Rustdoc Lints](https://doc.rust-lang.org/rustdoc/lints.html) · **Change cost:** 1 source file + `SKILL.md` + snapshot refresh (`.config/mise/config.toml`). |
| **G4: Active `Unicode-DFS-2016` (`T23`) & duplicated allowlist** | Preserve **active** `Unicode-DFS-2016` on SPDX `v3.29.0` (aligning with `T23`), export the shared 11-license `rust_accepted_licenses` list in `includes/rust.jinja` for `deny.toml.jinja` and `about.toml.jinja`, and sync `docs/concepts/tooling/licensing-reuse-and-notices.md` *(Flow Pair 2)* | `Approved (D1.2: A)` | [SPDX Unicode-DFS-2016](https://spdx.org/licenses/Unicode-DFS-2016.html) · **Change cost:** 4 source files + polyglot snapshot refresh. |
| **G5: `.config/deny.toml` misses `0.20`–`0.22` policy hardening (`T22` partial)** | Keep `T22`'s `.config/deny.toml` move and `unsound = "all"`, and add `unmaintained = "workspace"`, `ignore-expiry = "P90D"` under `[advisories]` and `std-replacements = { level = "warn", scope = "workspace" }` under `[bans]` in `deny.toml.jinja` *(live-verified against `cargo-deny 0.22.0`; Flow Pair 1)* | `Approved (D1.1: A)` | [cargo-deny CHANGELOG](https://github.com/EmbarkStudios/cargo-deny/blob/main/CHANGELOG.md) · **Change cost:** 1 source file + polyglot snapshot refresh. |
| **G6: `rust:compat` omits `--feature-powerset`** | Add `--feature-powerset` to `cargo hack check --rust-version --feature-powerset --workspace --all-targets --locked` in `blocks/rust/mise.toml.jinja` *(Flow Pair 1)* | `Approved (D2.3: A)` | [cargo-hack](https://github.com/taiki-e/cargo-hack) · **Change cost:** 1 line in `blocks/rust/mise.toml.jinja` + snapshot refresh. |
| **G7: `[workspace.lints]` gaps (`unreachable_pub`, `rustdoc`, `fuzzing`)** | Add `unreachable_pub = "warn"`, `[workspace.lints.rustdoc] broken_intra_doc_links = "warn"`, and conditional `unexpected_cfgs = { level = "warn", check-cfg = ["cfg(fuzzing)"] }` when `fuzzing` is enabled in `Cargo.toml.jinja` | `Approved (D3.2: A)` | [ruff Cargo.toml](https://github.com/astral-sh/ruff), [Rustdoc Lints](https://doc.rust-lang.org/rustdoc/lints.html) · **Change cost:** 1 template file + snapshot refresh. |
| **G8: `cargo machete` runs without `--with-metadata`** | Update `cargo machete` to `cargo machete --with-metadata{% if 'desktop' in enabled_blocks %} --skip apps/desktop{% endif %}` in `blocks/rust/mise.toml.jinja` (skipping isolated Tauri workspace); defer Cargo `1.100` native unused-dep reporting until `RUST_MSRV >= 1.100` *(Flow Pair 1)* | `Approved (D3.3: A)` | [cargo-machete](https://github.com/bnjbvr/cargo-machete), [Rust 1.100.0](https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/) · **Change cost:** 1 line + snapshot refresh. |
| **G9: No `cargo-vet` & `.cargo/config.toml` MSRV check** | Keep `cargo-vet` out (document rationale); keep `.cargo/config.toml` (`global-min-publish-age = "7 days"`, `T14`) — live-verified on `1.98.1` MSRV under `mise run rust:compat` *(Flow Pair 2)* | `Approved (D1.3: A)` | [cargo-vet](https://github.com/mozilla/cargo-vet), [Rust 1.100.0](https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/) · **Change cost:** verification + Stage D rationale. |
| **G10: Intentional stable-first & polyglot design choices** | Author newcomer-first `docs/concepts/blocks/rust.md` (modeled on `python.md`, no gap-analysis history) documenting `rustfmt`, stable line-only `rust:cov`, `criterion` vs. `divan`/`gungraun`, `cargo-fuzz` + `proptest`, `llvm-tools-preview`, `0.0.0` + `release:stamp`, legal checks, and `rust-cache`, plus sync overlapping docs & PRD | `Approved (D4.1/D4.2/D4.3: A)` | [cargo-llvm-cov](https://github.com/taiki-e/cargo-llvm-cov), [Rustup](https://rust-lang.github.io/rustup/overrides.html), [rust-cache](https://github.com/Swatinem/rust-cache) · **Change cost:** Stage D essay + sibling doc sync. |
| **G11: Stage 1 CI still splits `rust-quality` & `rust-security`** | Consolidate `rust:format`, `rust:lint`, and `rust:security` (`cargo-deny`) into one Stage-1 `rust-quality` job in `blocks/rust/ci/quality.yml.jinja` (without `rust:docs`, per `D2.2: B`), and sync `test_ci_runs_every_rust_stage` + `ci-pipeline-and-pr-checks.md` *(Flow Pair 1)* | `Approved (D2.4: A)` | `blocks/python/ci/quality.yml.jinja`, `blocks/node/ci/quality.yml.jinja`, [ci.yml.jinja](https://github.com/markurtz/template/blob/main/template/.github/workflows/ci.yml.jinja) · **Change cost:** 1 CI fragment + 1 test + docs sync + snapshots. |

### Stage C & D Execution Checklist

- [x] `includes/rust.jinja` & `template/.config/{% if 'rust' in enabled_blocks %}about.toml{% endif %}.jinja`: exported shared `rust_accepted_licenses` preserving active `Unicode-DFS-2016` (`T23` parity) and consumed it in `about.toml.jinja` and `deny.toml.jinja`.
- [x] `template/{% if 'rust' in enabled_blocks %}Cargo.toml{% endif %}.jinja`: added `unreachable_pub = "warn"`, `[workspace.lints.rustdoc] broken_intra_doc_links = "warn"`, and conditional `unexpected_cfgs` (`cfg(fuzzing)`).
- [x] `template/.config/{% if 'rust' in enabled_blocks %}deny.toml{% endif %}.jinja`: consumed `rust_accepted_licenses` and added `advisories.unmaintained = "workspace"`, `advisories.ignore-expiry = "P90D"`, and `bans.std-replacements = { level = "warn", scope = "workspace" }`.
- [x] `blocks/rust/mise.toml.jinja`: updated `rust:lint` (`cargo machete --with-metadata --skip apps/desktop`), `rust:docs` (`RUSTDOCFLAGS="-D warnings"`, always run `cargo doc`), `rust:compat` (`--feature-powerset`), and `rust:semver` (`--baseline-rev "$last_tag" --release-type minor`).
- [x] `blocks/rust/ci/{quality,functional}.yml.jinja`: consolidated `rust-security` into `rust-quality` (without `rust:docs` per `D2.2: B`), and added `mise run rust:semver` inside `rust-compat` (`fetch_depth=0`).
- [x] `template/.config/mise/tasks/repo/gen.jinja`: maintainer applied `.renders/t36-protected-patches.patch`, adding `"rust toolchain"` `packageRule` (`custom.regex`) and its `test_github_files.py` assertion.
- [x] `template/{% if 'rust' in enabled_blocks %}rust-toolchain.toml{% endif %}.jinja`, `extensions/versions.py`, `template/.agents/skills/{% if 'rust' in enabled_blocks %}rust{% endif %}/SKILL.md.jinja`, and `CHANGELOG.md`: aligned Renovate group comments, updated skill rules/verbs, and added Unreleased Migration notes.
- [x] `tests/integration/test_render_structure.py`, `tests/integration/test_github_files.py`, and `tests/renders/test_render_verbs.py`: updated `test_ci_runs_every_rust_stage`, added `test_workspace_lints_and_mise_tasks`, updated `deny.toml` assertions, and added `rust:docs`/`rust:semver` verb tests.
- [x] Stage D (`D4.3: A`): authored newcomer-first `docs/concepts/blocks/rust.md`, wired `zensical.toml` / `docs/concepts/index.md` / Vale `accept.txt` (`accept.txt.jinja` + root `accept.txt`), and synced `ci-pipeline-and-pr-checks.md`, `licensing-reuse-and-notices.md`, `supply-chain-defense-in-depth.md`, and PRD row `T36`.

### Open Confirmation Points for Maintainer Review (Round 2)

*(Eight Round-1 choices remain locked as `A`: `D1.1`, `D1.3`, `D2.3`, `D3.1`, `D3.2`, `D3.3`, `D4.1`, `D4.2`. Only these 5 points need confirmation before Stage C + D execution:)*

1. **`D1.2` (`G4` — SPDX `Unicode-DFS-2016` & `T23` Alignment):** Confirmed on `spdx.org` and in `T23` that `Unicode-DFS-2016` is **active** (not deprecated) on SPDX `v3.29.0`. Confirm **`A`** *(keep active `Unicode-DFS-2016` to match `T23`, centralize the 11-license list in `includes/rust.jinja`, and update `licensing-reuse-and-notices.md:123`)* vs. **`B`** *(keep `T23`'s two separate files as-is)* vs. **`C`** *(drop `Unicode-DFS-2016` anyway + update `licensing-reuse-and-notices.md:95`)*.
2. **`D2.1` (`G2` / `Q2` — `rust:semver` Without `integrity.yml.jinja`):** Because `blocks/rust/ci/integrity.yml.jinja` was deleted in the 4-stage CI simplification, confirm **`A`** *(run tag-baseline `rust:semver` inside existing `rust-compat` in `blocks/rust/ci/functional.yml.jinja` w/ `fetch_depth=0` — zero extra CI runners)* vs. **`B`** *(separate `rust-semver` job in `functional.yml.jinja`)* vs. **`C`** *(release-only)* vs. **`D`** *(keep broken/unwired)*.
3. **`D2.2` (`G3` / `Q3` — Strict `rust:docs` Timing vs. `T32` `docs-build`):** Confirm **`A`** *(enable `RUSTDOCFLAGS="-D warnings"` in `rust:docs` regardless of `zensical.toml` AND run it in Stage 1 `rust-quality` for fast failure + docs-off repos)* vs. **`B`** *(strict `rust:docs` run only in post-E2E `docs-build` when `docs` is enabled)*.
4. **`D2.4` (`G11` / `Q4` — Consolidate `rust-security` Into `rust-quality`):** `python-quality` and `node-quality` each run 1 Stage-1 job including security. Confirm **`A`** *(fold `rust:security` into `rust-quality` in `blocks/rust/ci/quality.yml.jinja` to eliminate 1 duplicate runner/artifact and sync `ci-pipeline-and-pr-checks.md` + `test_render_structure.py:1224`)* vs. **`B`** *(keep `rust-security` separate)*.
5. **`D4.3` (Stage D Framing & Cross-Doc Sync):** Confirm **`A`** *(write `docs/concepts/blocks/rust.md` for newcomers modeled on `docs/concepts/blocks/python.md` without gap-analysis history AND update overlapping mentions in `ci-pipeline-and-pr-checks.md`, `licensing-reuse-and-notices.md`, `supply-chain-defense-in-depth.md`, and PRD row `T36`)* vs. **`B`** *(author `rust.md` only and leave sibling docs untouched)*.

### Interactive Decision Space Mapping

*(Synced 1:1 with the interactive decision package at `.renders/decision-36-rust.html`.)*

- **Settled Defaults (`S1`–`S5`):** `S1` Edition 2024 + `resolver = "3"`; `S2` isolated `fuzz/` and `apps/desktop/src-tauri` Cargo workspaces; `S3` `cargo-nextest` + `cargo test --doc` + JUnit flaky summary + PR `diff-cover` + nightly `rust-cov`/`0.5`-pt ratchet; `S4` `llvm-tools-preview` + `Swatinem/rust-cache` (`save-if: main`, `cache=false` releases) + zero-SaaS `bullfrogsec/bullfrog` + `ci.report_step`; `S5` `0.0.0` in git + `release:stamp` + `README`/`LICENSE`/`NOTICE` checks + OIDC `crates-io-auth-action` + `cargo publish --workspace`.
- **Decision Cards (`D1.1`–`D4.3`):**
  - **L1 Supply-Chain Policy & License Governance:** `D1.1` *(Round 1: `A`)*, `D1.2` *(Confirm: `Unicode-DFS-2016` / `T23` alignment)*, `D1.3` *(Round 1: `A`)*.
  - **L2 CI Gates — Quality Consolidation, SemVer, Docs & Feature Matrix:** `D2.1` *(Confirm: `rust:semver` placement)*, `D2.2` *(Confirm: strict `rust:docs` in `rust-quality` vs. `docs-build`)*, `D2.3` *(Round 1: `A`)*, `D2.4` *(Confirm: fold `rust-security` into `rust-quality`)*.
  - **L3 Workspace Lints, Unused Deps & Toolchain Automation:** `D3.1` *(Round 1: `A`)*, `D3.2` *(Round 1: `A`)*, `D3.3` *(Round 1: `A`)*.
  - **L4 Stable-First Trade-Offs, Optional Tooling & Stage D Framing:** `D4.1` *(Round 1: `A`)*, `D4.2` *(Round 1: `A`)*, `D4.3` *(Confirm: newcomer-first `rust.md` + cross-doc sync)*.

### Sign-Off Record

- **Decision Status:** `Approved` *(Round 1 + Round 2 complete; zero `SETTLED_OVERRIDES`)*
- **Approved By:** Maintainer
- **Date:** `2026-11-30`
- **Notes:** Approved selections: `D1.1: A`, `D1.2: A`, `D1.3: A`, `D2.1: A`, `D2.2: B` *(strict `RUSTDOCFLAGS="-D warnings"` inside `rust:docs`, invoked from post-E2E `docs-build` rather than Stage 1 `rust-quality`)*, `D2.3: A`, `D2.4: A`, `D3.1: A`, `D3.2: A`, `D3.3: A`, `D4.1: A`, `D4.2: A`, `D4.3: A`. Runtime fixes surfaced and verified on `.renders/polyglot`: `cargo-deny 0.22.0` requires table syntax `std-replacements = { level = "warn", scope = "workspace" }` and `unmaintained = "workspace"` (`pyo3-stub-gen v0.23.3` pulls transitive unmaintained `chrono` / `unic-*` crates); `cargo machete --with-metadata` skips isolated `apps/desktop/src-tauri` via `--skip apps/desktop`; `rust:semver` passes `--release-type minor` so `0.0.0 -> 0.0.0` runs non-major compatibility checks.

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:** `includes/rust.jinja` (`rust_accepted_licenses`), `template/.config/{% if 'rust' in enabled_blocks %}deny.toml{% endif %}.jinja`, `template/.config/{% if 'rust' in enabled_blocks %}about.toml{% endif %}.jinja`, `template/{% if 'rust' in enabled_blocks %}Cargo.toml{% endif %}.jinja`, `template/.config/mise/tasks/repo/gen.jinja` *(applied via `.renders/t36-protected-patches.patch`)*, `blocks/rust/mise.toml.jinja`, `blocks/rust/ci/{quality,functional}.yml.jinja`, `template/{% if 'rust' in enabled_blocks %}rust-toolchain.toml{% endif %}.jinja`, `extensions/versions.py`, `template/.agents/skills/{% if 'rust' in enabled_blocks %}rust{% endif %}/SKILL.md.jinja`, `CHANGELOG.md`, `tests/integration/{test_render_structure,test_github_files}.py`, `tests/renders/test_render_verbs.py`, plus refreshed `tests/snapshots/{general,minimal,polyglot,python}`.
- **Checks Run:** `mise run self && mise run gen && mise run format && mise run snapshots` (exit `0`), `mise run python:test-int` (`16507 passed, 2891 skipped`), `uv run pytest tests/integration/test_github_files.py -k renovate` (passing after patch apply), live `polyglot` `rust:setup`, `rust:format --check`, `rust:lint`, `rust:security` (online & `SECURITY_OFFLINE=1`), `rust:docs`, `rust:compat` (Rust `1.98.1` `--feature-powerset` across all 6 workspace crates), untagged `rust:semver` (clean skip), and `/tmp` `v0.1.0`-tagged `rust:semver` (`202 checks: 202 pass`).

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/blocks/rust.md` *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile; newcomer-first overview modeled on `docs/concepts/blocks/python.md`)*
- **Shared File Updates:** `zensical.toml`, `docs/concepts/index.md`, `template/.config/{% if 'docs' in enabled_blocks %}vale{% endif %}/styles/config/vocabularies/Project/accept.txt.jinja`, `.config/vale/styles/config/vocabularies/Project/accept.txt`, `docs/concepts/workflows/ci-pipeline-and-pr-checks.md`, `docs/concepts/tooling/licensing-reuse-and-notices.md`, `docs/concepts/tooling/supply-chain-defense-in-depth.md`, and [PRD](../docs-deep-dives-prd.md) row `T36`.
- **Verification Results:**
  - [x] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`)
  - [x] `mise run format --check && mise run core:lint && mise run python:types && mise run python:test-unit`
  - [x] `mise run docs:build && mise run docs:links && mise run docs:prose` (`0` Vale errors)
  - [x] `mise run self --check` *(after Stage C template/block edits)*

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
