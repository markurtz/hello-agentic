<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T37` — The `cli` Block: Thin Binaries & `cargo-dist`

- **Task ID:** `T37` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/blocks/cli.md`
- **Priority / Scope:** `P4` · `Blk`
- **Current Stage:** `Reconcile` *(Stages A and B complete; awaiting maintainer sign-off before Stage C/D)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** Pending

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

Modern Rust command-line engineering separates **domain logic in a library crate** from a **thin binary entry point**, enforces strict I/O and Unix pipeline etiquette, and ships prebuilt archives alongside source distribution on crates.io:

- **Thin CLI wrapper over a core library crate:** Production Rust tools (`astral-sh/uv`, `astral-sh/ruff`, `BurntSushi/ripgrep`, `casey/just`, `jdx/mise`) keep `main.rs` minimal—handling allocator selection, argument parsing, logging/color initialization, `BrokenPipe` handling, and `ExitCode` mapping—while placing business logic in a library crate so tests, Python bindings, and WebAssembly surfaces share one tested core ([`uv` `bin/uv.rs`](https://raw.githubusercontent.com/astral-sh/uv/main/crates/uv/src/bin/uv.rs); [`ruff` `main.rs`](https://raw.githubusercontent.com/astral-sh/ruff/main/crates/ruff/src/main.rs); [Command Line Interface Guidelines](https://clig.dev/)).
- **Stream separation, `NO_COLOR`, and TTY-gated ANSI output:** Machine-readable and primary command output belongs on `stdout`, while diagnostics, logs, and errors go to `stderr`; colors and formatting must automatically disable when `NO_COLOR` is non-empty or when output is not a terminal ([`no-color.org`](https://no-color.org/); [Command Line Interface Guidelines](https://clig.dev/)). In Rust, `clap` (`4.6.10`) enables `anstream` via its default `color` feature ([`clap_builder/Cargo.toml`](https://raw.githubusercontent.com/clap-rs/clap/master/clap_builder/Cargo.toml)), whereas `tracing-subscriber` (`0.3.23`) checks `NO_COLOR` by default ([`fmt_subscriber.rs`](https://raw.githubusercontent.com/tokio-rs/tracing/master/tracing-subscriber/src/fmt/fmt_subscriber.rs)) **without** checking `std::io::IsTerminal` on `stderr`, requiring callers to wire `IsTerminal` (or `anstream::AutoStream`) explicitly.
- **Graceful `BrokenPipe` (`SIGPIPE`) handling:** Because Rust's runtime ignores `SIGPIPE` by default (`rust-lang/rust#46016`, still `OPEN` as of `2026-10-24`; `#[unix_sigpipe]` tracking issue `rust-lang/rust#97889` still `OPEN` as of `2026-08-12`), `println!` panics when downstream Unix filters such as `| head -n 1` close `stdout`. Production Rust CLIs (`ripgrep`, `ruff`) write to locked `stdout` with `writeln!` and catch `std::io::ErrorKind::BrokenPipe` to exit `0` cleanly ([`ripgrep` `main.rs`](https://raw.githubusercontent.com/BurntSushi/ripgrep/master/crates/core/main.rs); [`ruff` `main.rs`](https://raw.githubusercontent.com/astral-sh/ruff/main/crates/ruff/src/main.rs)).
- **Built-binary integration testing via `CARGO_BIN_EXE_<name>`:** Cargo injects `CARGO_BIN_EXE_<name>` (keyed on the `[[bin]]` target name, not the package name) during integration tests, allowing tests to spawn the compiled executable directly and assert exit codes, `stdout`, and `stderr` without duplicating internal logic ([Cargo Environment Variables Reference](https://doc.rust-lang.org/cargo/reference/environment-variables.html)).
- **Standalone `dist-workspace.toml` and Linux ABI portability:** `cargo-dist` (`0.34.0`) deprecated `[workspace.metadata.dist]` inside `Cargo.toml` in `0.23.0` in favor of `dist-workspace.toml` ([`cargo-dist` Workspace Structure](https://raw.githubusercontent.com/axodotdev/cargo-dist/main/book/src/workspaces/structure.md)). For Linux distribution, dynamically linking against recent runner glibc (Ubuntu `26.04` ships `locales 2.43` / glibc `2.43` vs. Ubuntu `24.04` glibc `2.39` and `22.04` glibc `2.35`) breaks binaries on older distributions; active projects build against older glibc (`min-glibc-version` / `ubuntu-24.04` / `cargo-zigbuild`) and/or ship static `*-unknown-linux-musl` targets ([`runner-images` `Ubuntu2604-Readme.md`](https://raw.githubusercontent.com/actions/runner-images/main/images/ubuntu/Ubuntu2604-Readme.md); [`uv` `dist-workspace.toml`](https://raw.githubusercontent.com/astral-sh/uv/main/dist-workspace.toml)).

### Authoritative Specifications, Standards & Frameworks

- **[Command Line Interface Guidelines (`clig.dev`)](https://clig.dev/):** Canonical cross-language CLI design guide covering `stdout`/`stderr` separation, `--help`/`--version`, structured `--json` output, signal handling, TTY detection, and distribution ergonomics.
- **[`NO_COLOR` Specification (`no-color.org`, updated `2026-11-03`)](https://no-color.org/):** Defines the cross-tool convention that any non-empty `NO_COLOR` environment variable disables ANSI color output by default.
- **[XDG Base Directory Specification (`specifications.freedesktop.org/basedir/latest/`)](https://specifications.freedesktop.org/basedir/latest/):** Specifies `$HOME/.local/bin` for user-specific executable binaries on Unix (and cautions on architecture-shared `$HOME`).
- **[Cargo Reference — Environment Variables (`CARGO_BIN_EXE_<name>`)](https://doc.rust-lang.org/cargo/reference/environment-variables.html):** Defines `CARGO_BIN_EXE_<name>` for locating built binary targets in integration tests by `[[bin]]` name.
- **[Cargo Reference — Profiles](https://doc.rust-lang.org/cargo/reference/profiles.html):** Defines `[profile.release]` and custom profiles (`inherits`, `lto`, `strip`, `codegen-units`, `panic`).
- **[`cargo-dist` Configuration Reference & Workspace Guide](https://raw.githubusercontent.com/axodotdev/cargo-dist/main/book/src/reference/config.md):** Specifies `dist-workspace.toml`, `[workspace.metadata.dist]` (`0.23.0` deprecation), `cargo-dist-version` enforcement, `targets`, `installers`, `install-path`, `msvc-crt-static = true`, `min-glibc-version`, `allow-dirty`, `precise-builds`, and `install-updater` ([Workspaces Structure](https://raw.githubusercontent.com/axodotdev/cargo-dist/main/book/src/workspaces/structure.md)).
- **[`cargo-binstall` `SUPPORT.md`](https://raw.githubusercontent.com/cargo-bins/cargo-binstall/main/SUPPORT.md):** Documents `[package.metadata.binstall]` and default `GhCrateMeta` release-asset discovery (`{ name }-{ target }{ archive-suffix }` under `/releases/download/v{ version }/`).

#### Current State of Repository CLI Tooling & Dependencies (Verified `2026-11-24`)

| Crate / Tool | Repo Pin | Latest Verified (`2026-11-24`) | MSRV (`rust_version`) | Status / Notes |
| :--- | :--- | :--- | :--- | :--- |
| `cargo-dist` (`dist`) | `0.34.0` | `0.34.0` (`2026-11-01` / tag `2026-11-02`) | — | **Current.** `[workspace.metadata.dist]` deprecated since `0.23.0`; unreleased `main` adds native `aarch64-pc-windows-msvc` (`windows-11-arm`). |
| `clap` | `4.6.9` | `4.6.10` (`2026-11-24`) | `1.85` | **1 patch behind.** `4.6.0` (`2026-03-12`) raised MSRV to `1.85`; default `color` feature uses `anstream` `1.0.0`. |
| `anyhow` | `1.0.104` | `1.0.105` (`2026-11-23`) | `1.68` | **1 patch behind.** Current major `1.x`. |
| `tracing` | `0.1.44` | `0.1.44` (`2025-12-18`) | `1.65.0` | **Current.** |
| `tracing-subscriber` | `0.3.23` | `0.3.23` (`2026-03-13`) | `1.65.0` | **Current.** Fixes `RUSTSEC-2025-0055` (`>= 0.3.20`). |
| `serde_json` | `1.0.154` | `1.0.154` (`2026-10-11`) | `1.71` | **Current.** |
| *Alternatives not chosen:* | | | | |
| `lexopt` / `argh` / `bpaf` | — | `0.3.2` (`2026-02-28`) / `0.1.19` (`2026-03-16`) / `0.9.29` (`2026-11-12`) | `None` / `None` / `1.68` | Smaller/faster-compiling arg parsers (`lexopt` zero-proc-macro). |
| `eyre` / `color-eyre` / `miette` / `thiserror` | — | `0.6.14` / `0.6.5` / `7.6.0` / `2.0.21` | `1.65.0` / `1.65.0` / `1.70.0` / `1.77` | Alternative error reporting (`color-eyre`, `miette` diagnostics) and library error enums (`thiserror`). |
| `assert_cmd` / `predicates` / `snapbox` / `trycmd` | — | `2.2.2` / `3.1.4` / `1.2.2` / `1.2.1` | `1.85` / `1.74` / `1.85` / `1.85` | Ergonomic CLI subprocess assertion and transcript snapshot testing crates. |
| `clap_complete` / `clap_mangen` | — | `4.6.12` (`2026-11-16`) / `0.3.4` (`2026-11-16`) | `1.85` / `1.85` | Dynamic/static shell completions and man page generation from `clap::Command`. |
| `cargo-binstall` / `axoupdater` | — | `1.28.0` (`2026-11-21`) / `0.10.3` (`2026-10-21`) | `1.100.0` / `None` | Prebuilt binary installer via `GhCrateMeta` and self-updater powered by `cargo-dist` receipts. |

### Common Production Setups & Trade-Off Patterns

| Decision Area | `markurtz/template` Choice | Main Alternative(s) & Strongest Case For Each | Trade-Offs & Failure Modes |
| :--- | :--- | :--- | :--- |
| **CLI arg parser** | `clap` (`derive`, `4.6.9`) | **`lexopt`** (`0.3.2`, used by `ripgrep`): +37 KiB binary overhead / 329ms debug build vs. `clap_derive` +596 KiB / 4s (`argparse-rosetta-rs`); **`argh`** (`0.1.19`, +38 KiB) or **`bpaf`** (`0.9.29`, +253 KiB). | `clap` trades ~560 KiB binary size and proc-macro compile time for auto-generated `--help`/`--version`, `anstream` color/`NO_COLOR`, and derive ergonomics. |
| **Error handling** | `anyhow` (`1.0.104`) in `crates/cli` | **`eyre`/`color-eyre`** (used by `mise`, rich colored backtraces) or **`miette`** (diagnostic source spans); **`thiserror`** for structured library error variants. | `anyhow` is lightweight and standard for thin binaries, though it provides plain error chains rather than `color-eyre`/`miette` terminal formatting. |
| **Logging & color** | `tracing` + `tracing-subscriber` (`env-filter`) to `stderr` | **`anstream::AutoStream`** + `tracing-subscriber` (used by `uv`) or explicit `.with_ansi(stderr().is_terminal() && ...)` + `EnvFilter::try_new`. | Default `tracing_subscriber::fmt()` honors `NO_COLOR` (`fmt_subscriber.rs:718`) but writes ANSI codes to non-TTY pipes/logs unless gated by `IsTerminal`. |
| **Built-binary tests** | Raw `std::process::Command` + `CARGO_BIN_EXE_<slug>` | **`assert_cmd` + `predicates`** (`uv`) or **`snapbox` / `trycmd`** (`clap`): expressive assertions, timeout helpers, and golden transcript diffs. | Stdlib `Command` adds zero dev-dependencies and tests the real binary; `snapbox`/`trycmd` scale better once subcommand count grows. |
| **Packaging & installers** | `cargo-dist` (`shell`, `powershell`; `allow-dirty = ["ci"]`) in custom `release.yml` | **Custom CI matrix + `cross`/`zigbuild`** (`ripgrep`, `fd`, `just`, `mise`) or **`cargo-dist` + Homebrew tap / `cargo-binstall` / `axoupdater`**. | `cargo-dist` automates archives and `curl \| sh` / `irm \| iex` scripts out of the box, though Homebrew taps need a separate repo + `HOMEBREW_TAP_TOKEN` secret, and `installer.sh` cannot auto-detect musl (`cargo-dist#75`). |
| **Linux ABI target** | `x86_64`/`aarch64-unknown-linux-gnu` on `ubuntu-26.04` / `ubuntu-26.04-arm` | **Older LTS / `cargo-zigbuild` `[dist.min-glibc-version]`** (`uv`) or **static `*-unknown-linux-musl`** (`ripgrep`, `fd`, `just`, `mise`). | Dynamic binaries built on Ubuntu `26.04` (glibc `2.43`) fail on Ubuntu `24.04` (`2.39`), `22.04` (`2.35`), and older distros; pure `musl` solves portability but uses musl's slower default allocator unless paired with `tikv-jemallocator` (`ripgrep`, `fd`). |
| **Release profile** | `lto = "thin"`, `codegen-units = 1`, `strip = true` (`[profile.dist]`) | **`lto = "fat"` + `panic = "abort"`** (`ripgrep` `[profile.release-lto]`, `mise` `[profile.serious]`, `min-sized-rust`). | `lto = "thin"` + `strip = true` cuts size and strips symbols without slow `fat` LTO links or removing panic unwind diagnostics (`min-sized-rust`). |

### Open-Source Repository Benchmarks (Read Directly from Live Files on `2026-11-24`)

Six actively maintained Rust CLI repositories were inspected directly from their live source and workflow files:

| Repository | CLI / Arg / Error / Logging Stack | Binary Structure & Testing | Packaging, Targets & Distribution | Key Takeaways for `markurtz/template` |
| :--- | :--- | :--- | :--- | :--- |
| **[`astral-sh/uv`](https://github.com/astral-sh/uv/blob/main/dist-workspace.toml)** | `clap` (`derive`, `wrap_help`), `anyhow`, `thiserror`, `tracing` + `tracing-subscriber` + `anstream::AutoStream` | Thin [`crates/uv/src/bin/uv.rs`](https://raw.githubusercontent.com/astral-sh/uv/main/crates/uv/src/bin/uv.rs) (14 lines) -> `uv::main`; `assert_cmd` + `insta` | `dist-workspace.toml` (`cargo-dist-version = "0.32.0"`, `allow-dirty = ["ci"]`, `install-path = ["$XDG_BIN_HOME/", ...]`, `min-glibc-version` `* = "2.17"`, `aarch64 = "2.28"`, `gnu` + `musl` + `aarch64-pc-windows-msvc`) | Uses `dist-workspace.toml`, `anstream` + `EnvFilter::builder().from_env()`, and older glibc + `musl` targets; hand-maintains `release.yml`. |
| **[`astral-sh/ruff`](https://github.com/astral-sh/ruff/blob/main/.github/workflows/release.yml)** | `clap` (`derive`, `wrap_help`), `anyhow`, `thiserror`, `colored`, `tracing` | Thin [`crates/ruff/src/main.rs`](https://raw.githubusercontent.com/astral-sh/ruff/main/crates/ruff/src/main.rs) handling `ErrorKind::BrokenPipe` -> `ExitCode::from(0)` + locked `stderr` `writeln!`; `insta-cmd` | `cargo-dist` (`0.31.0`, SHA256-verified binary download in `release.yml`), `[package.metadata.dist] dist = true`, `jemalloc`/`mimalloc` | Demonstrates graceful `BrokenPipe` exit `0` and SHA256-verifying the `dist` binary itself in CI. |
| **[`BurntSushi/ripgrep`](https://github.com/BurntSushi/ripgrep/blob/master/crates/core/main.rs)** | `lexopt` (`0.3.0`), `anyhow`, `termcolor`, `log` | Thin `crates/core/main.rs` over workspace crates (`crates/cli`, `crates/grep`, etc.); catches `BrokenPipe` -> `ExitCode::from(0)` | Custom `.github/workflows/release.yml` using `cross`; ships `musl` + `gnu` + `aarch64` + `deb` man/completions; `[profile.release-lto]` (`lto = "fat"`, `panic = "abort"`, `strip = "symbols"`); `jemalloc` on 64-bit `musl` | Shows why `lexopt` + `musl` + `jemalloc` + `BrokenPipe` handling + generated man/completions are canonical for high-performance Unix CLIs. |
| **[`sharkdp/fd`](https://github.com/sharkdp/fd/blob/master/src/main.rs)** | `clap` (`derive`, `color`, `wrap_help`), `anyhow`, `clap_complete` (optional), `lscolors` | `src/main.rs` calling `fd` modules; `[profile.release]` `lto = true`, `strip = true`, `codegen-units = 1` | Custom `.github/workflows/CICD.yml` on `ubuntu-24.04` (`cross`), `macos-26` / `macos-26-intel`, `windows-2025`, `windows-11-arm`; `[package.metadata.binstall]` | Explicitly builds Linux releases via `cross` on `ubuntu-24.04` (not `26.04`) and includes `windows-11-arm` (`aarch64-pc-windows-msvc`). |
| **[`casey/just`](https://github.com/casey/just/blob/master/src/main.rs)** | `clap` (`derive`, `env`, `wrap_help`), `clap_complete`, `clap_mangen`, `snafu` | Thin 26-line `src/main.rs` over `just::run(env::args_os())` + `CompleteEnv`; `[profile.release]` `lto = true`, `codegen-units = 1` | Custom `.github/workflows/release.yaml`; ships static `*-unknown-linux-musl` (cross-compiled with `gcc-*-linux-gnu`) + `aarch64-pc-windows-msvc` + generated manpage (`--man`) | Minimal 26-line `main.rs` pattern and `musl`-only Linux release binaries for universal distro compatibility. |
| **[`jdx/mise`](https://github.com/jdx/mise/blob/master/src/main.rs)** | `usage-rs`/`usage-cli`, `eyre` + `color-eyre` | `src/main.rs` calling `mise` lib; `[profile.serious]` (`lto = true`, `panic = "abort"`), `stacker::maybe_grow` for musl small main-thread stack | Custom `.github/workflows/release.yml` using `cross` for both `gnu` and `musl` (plus PGO/BOLT) | Documents real-world `musl` edge case (`pthread_getattr_np` ~128 KiB main-thread stack limit, `mise#14449`). |

### Failure Modes, Incidents & Empirical Evidence

- **`tracing-subscriber` ANSI escape injection (`RUSTSEC-2025-0055` / `CVE-2025-58160` / `GHSA-xwfj-jgwm-7wp5`, `2025-08-29`):** Versions `< 0.3.20` emitted unescaped ANSI control sequences from logged user input, enabling terminal display/title manipulation and terminal-emulator exploits; patched in `0.3.20` (`tokio-rs/tracing#3368`). ([RustSec Advisory](https://raw.githubusercontent.com/rustsec/advisory-db/main/crates/tracing-subscriber/RUSTSEC-2025-0055.md))
- **Rust `SIGPIPE` broken-pipe panic (`rust-lang/rust#46016`, `OPEN` `2026-10-24`; `#97889`, `OPEN` `2026-08-12`):** Because Rust sets `SIGPIPE` to `SIG_IGN` and `#[unix_sigpipe]` remains unstable, `println!` panics with `Broken pipe` whenever output is piped to `head` or `less`, requiring explicit `writeln!` + `ErrorKind::BrokenPipe` handling. ([Issue #46016](https://github.com/rust-lang/rust/issues/46016))
- **Linux `glibc` forward-incompatibility (`ubuntu-26.04` vs. older LTS/enterprise distros):** GitHub's `ubuntu-26.04` runner ships `locales 2.43` (glibc `2.43`), compared to `2.39` on `ubuntu-24.04` and `2.35` on `ubuntu-22.04` ([`Ubuntu2604-Readme.md`](https://raw.githubusercontent.com/actions/runner-images/main/images/ubuntu/Ubuntu2604-Readme.md); [`Ubuntu2404-Readme.md`](https://raw.githubusercontent.com/actions/runner-images/main/images/ubuntu/Ubuntu2404-Readme.md); [`Ubuntu2204-Readme.md`](https://raw.githubusercontent.com/actions/runner-images/main/images/ubuntu/Ubuntu2204-Readme.md)). Dynamically linked Linux binaries compiled on `ubuntu-26.04` fail at dynamic link time on older distributions unless compiled against an older sysroot (`cargo-zigbuild` / `ubuntu-24.04` / `cross`) or statically linked (`musl`).
- **Snap `curl` failure in `cargo-dist` shell installer (`astral-sh/cargo-dist#28`, shipped in `0.30.0`):** On Ubuntu systems where `curl` is installed via Snap, confinement prevents `curl` from writing downloaded release tarballs to disk, causing `installer.sh` to fail unless it skips Snap `curl` and falls back to `wget`/another downloader. ([`cargo-dist` `CHANGELOG.md`](https://raw.githubusercontent.com/axodotdev/cargo-dist/main/CHANGELOG.md))
- **GitHub runner image deprecations (`macos-14` & `ubuntu-22.04`):** `macos-14` retired from GitHub Actions on `2026-11-02` (`actions/runner-images#13518`), `ubuntu-latest` moved to `ubuntu-26.04` in November 2026 (`#14748`), and `ubuntu-22.04` began deprecation on September 17 (`#14254`). ([`actions/runner-images` `README.md`](https://raw.githubusercontent.com/actions/runner-images/main/README.md))
- **Arg-parser binary-size & compile-time benchmark (`argparse-rosetta-rs`, `rustc 1.94.0`):** Release binary size overhead over a null binary measures `+596 KiB` (`4s` full debug build) for `clap_derive` (`v4.5.60`) vs. `+37 KiB` (`329ms`) for `lexopt` (`v0.3.2`) and `+38 KiB` (`4s`) for `argh` (`v0.1.14`). ([`argparse-rosetta-rs`](https://raw.githubusercontent.com/rosetta-rs/argparse-rosetta-rs/main/README.md))
- **`cargo-dist` `cargo-dist-version` preflight error & installer checksum backlog:** `cargo-dist` fails `do_generate_preflight_checks` with `MismatchedDistVersion` if `cargo-dist-version` differs from the running `dist` binary without `--allow-dirty` ([`cargo-dist/src/lib.rs`](https://raw.githubusercontent.com/axodotdev/cargo-dist/main/cargo-dist/src/lib.rs)), while fetching installers verifying downloaded archive checksums remains marked `still a work in progress` in `cargo-dist`'s docs ([`checksums.md`](https://raw.githubusercontent.com/axodotdev/cargo-dist/main/book/src/artifacts/checksums.md)).

### What Changed in the Last 12 Months (`2025-11-24` – `2026-11-24`)

1. **`cargo-dist` `0.30.3` -> `0.34.0` (`2025-12-14` – `2026-11-01`):** `0.31.0` (`2026-02-23`) added `simple` static-mirror hosting and `npm-shrinkwrap = false`; `0.32.0` (`2026-05-21`) migrated CI attestations to `actions/attest@v4` and lifted the `cargo-zigbuild` + `cargo-auditable` restriction; `0.33.0` (`2026-09-10`) added x64 Windows Azure Artifact Signing and moved flat-install `env` scripts to `~/.config/$APP_NAME`; `0.34.0` (`2026-11-01`) moved default Apple Silicon builds off retiring `macos-14` (`PR #2555` `macos-15`); unreleased `main` adds native `aarch64-pc-windows-msvc` (`windows-11-arm`).
2. **`clap` `4.6.0`–`4.6.10` (`2026-03-12` – `2026-11-24`):** `4.6.0` bumped MSRV to Rust `1.85`; `4.6.7` (`2026-09-14`) added `#[command(defer = <bool>)]` for lazy subcommand initialization; `4.6.10` (`2026-11-24`) cut per-argument parse overhead ([`clap` `CHANGELOG.md`](https://raw.githubusercontent.com/clap-rs/clap/master/CHANGELOG.md)).
3. **Ecosystem patch/minor updates (`2025-12` – `2026-11`):** `tracing 0.1.44` (`2025-12-18`), `tracing-subscriber 0.3.23` (`2026-03-13`), `anyhow 1.0.105` (`2026-11-23`), `clap_complete 4.6.12` / `clap_mangen 0.3.4` (`2026-11-16`), and `cargo-binstall 1.28.0` (`2026-11-21`).
4. **GitHub Actions runner churn (`2026-11`):** `macos-14` retired `2026-11-02`; `ubuntu-latest` transitioned to `ubuntu-26.04` (glibc `2.43`) in November 2026; `windows-11-arm` became a standard GA runner image for `aarch64-pc-windows-msvc`.

### Verified Primary Sources & General References

Every source below was opened and verified in this session on `2026-11-24`.

| Source / Spec | Type | Version / Date | Accessed On | URL | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `axodotdev/cargo-dist` Releases & `CHANGELOG.md` | Release / Changelog | `0.34.0` (`2026-11-01`) | 2026-11-24 | <https://raw.githubusercontent.com/axodotdev/cargo-dist/main/CHANGELOG.md> | `0.30.3`–`0.34.0` changes, Snap `curl` fix, `attest@v4`, `macos-15`, `windows-11-arm` (`releases.atom`) |
| `cargo-dist` Workspace Structure Docs | Official Docs | Living (`0.23.0`+) | 2026-11-24 | <https://raw.githubusercontent.com/axodotdev/cargo-dist/main/book/src/workspaces/structure.md> | `[workspace.metadata.dist]` deprecated in `0.23.0` in favor of `dist-workspace.toml` |
| `cargo-dist` Config Reference | Official Docs | Living | 2026-11-24 | <https://raw.githubusercontent.com/axodotdev/cargo-dist/main/book/src/reference/config.md> | `cargo-dist-version`, `targets`, `installers`, `install-path`, `min-glibc-version`, `msvc-crt-static`, `allow-dirty`, `precise-builds` |
| `cargo-dist` Installers, Checksums & Archives Docs | Official Docs | Living | 2026-11-24 | <https://raw.githubusercontent.com/axodotdev/cargo-dist/main/book/src/installers/homebrew.md> | Homebrew tap + `HOMEBREW_TAP_TOKEN` requirements; `shell.md`, `powershell.md`, `artifacts/archives.md`, `artifacts/checksums.md` |
| `cargo-dist` Source (`lib.rs`, `backend/installer/shell.rs`, `backend/templates.rs`) | Source Code | `main` (`0.34.0`+) | 2026-11-24 | <https://raw.githubusercontent.com/axodotdev/cargo-dist/main/cargo-dist/src/lib.rs> | `MismatchedDistVersion` preflight check (`L840-850`); `with_checksums_from_manifest` (`shell.rs:23`) |
| `axoupdater` `README.md` & crates.io | Repo Docs / Registry | `0.10.3` (`2026-10-21`) | 2026-11-24 | <https://raw.githubusercontent.com/axodotdev/axoupdater/main/README.md> | Receipt-based self-updater relying on `cargo-dist` install receipts |
| `clap` `CHANGELOG.md`, `Cargo.toml`, `clap_builder/Cargo.toml` & crates.io | Source / Changelog | `4.6.10` (`2026-11-24`) | 2026-11-24 | <https://raw.githubusercontent.com/clap-rs/clap/master/CHANGELOG.md> | `4.6.0` MSRV `1.85`, `4.6.10` release, default `color` (`anstream`) feature |
| `tokio-rs/tracing` (`fmt_subscriber.rs`, `fmt/mod.rs`, `fmt/format/mod.rs`) | Source Code | `0.3.23` (`2026-03-13`) | 2026-11-24 | <https://raw.githubusercontent.com/tokio-rs/tracing/master/tracing-subscriber/src/fmt/fmt_subscriber.rs> | `Subscriber::default()` honors `NO_COLOR` (`L718`) but lacks `IsTerminal` check on `stderr` |
| `RUSTSEC-2025-0055` (`CVE-2025-58160` / `GHSA-xwfj-jgwm-7wp5`) | Security Advisory | `2025-08-29` | 2026-11-24 | <https://raw.githubusercontent.com/rustsec/advisory-db/main/crates/tracing-subscriber/RUSTSEC-2025-0055.md> | ANSI escape sequence injection in `tracing-subscriber < 0.3.20` |
| Crates.io API (`anyhow`, `serde_json`, `tracing`, `clap_*`, `assert_cmd`, `snapbox`, `trycmd`, `lexopt`, `argh`, `bpaf`, `eyre`, `miette`, `thiserror`, `cargo-binstall`) | Registry API | Verified `2026-11-24` | 2026-11-24 | <https://crates.io/api/v1/crates/clap> | Exact latest versions, release dates, and MSRVs across evaluated CLI crates |
| `cargo-binstall` `SUPPORT.md` & `gh_crate_meta/hosting.rs` | Official Docs / Source | `1.28.0` (`2026-11-21`) | 2026-11-24 | <https://raw.githubusercontent.com/cargo-bins/cargo-binstall/main/SUPPORT.md> | Default `GhCrateMeta` filename/path templates matching `{ name }-{ target }.tar.xz` |
| Command Line Interface Guidelines (`clig.dev`) | Standard / Guide | Living | 2026-11-24 | <https://clig.dev/> | `stdout`/`stderr` discipline, `--help`/`--version`, `--json`, TTY & signal etiquette |
| `NO_COLOR` Standard | Standard | `2026-11-03` | 2026-11-24 | <https://no-color.org/> | Disabling ANSI color output when `NO_COLOR` is non-empty |
| XDG Base Directory Specification | Spec | Latest | 2026-11-24 | <https://specifications.freedesktop.org/basedir/latest/> | `$HOME/.local/bin` executable directory convention |
| Cargo Environment Variables & Profiles Reference | Official Docs | Living | 2026-11-24 | <https://doc.rust-lang.org/cargo/reference/environment-variables.html> | `CARGO_BIN_EXE_<name>` (`[[bin]]` name key) and `[profile.*]` `lto`/`strip`/`codegen-units`/`panic` |
| Rust `SIGPIPE` Issues (`#46016` & `#97889`) | Issue Tracker | `OPEN` (`2026-10-24`) | 2026-11-24 | <https://github.com/rust-lang/rust/issues/46016> | Unhandled `BrokenPipe` panic with `println!` and unstable `#[unix_sigpipe]` status |
| `actions/runner-images` (`README.md`, `Ubuntu2204`/`2404`/`2604`, `macos-26`) | Official Docs | `2026-11` | 2026-11-24 | <https://raw.githubusercontent.com/actions/runner-images/main/README.md> | Ubuntu glibc `2.35`/`2.39`/`2.43`, `macos-14` retirement (`2026-11-02`), `windows-11-arm` |
| `min-sized-rust` & `argparse-rosetta-rs` | Benchmarks / Guide | `2026-03` (`rustc 1.94.0`) | 2026-11-24 | <https://raw.githubusercontent.com/rosetta-rs/argparse-rosetta-rs/main/README.md> | Arg-parser size/compile benchmarks and `strip`/`lto`/`codegen-units`/`panic` size trade-offs |
| 6 OSS CLI Repos (`uv`, `ruff`, `ripgrep`, `fd`, `just`, `mise`) | Repo Source / CI | Live `main`/`master` | 2026-11-24 | <https://raw.githubusercontent.com/astral-sh/uv/main/dist-workspace.toml> | Real-world thin `main.rs`, `BrokenPipe`, `anstream`, `dist-workspace.toml`, `musl`, and `windows-11-arm` setups |

### Unverified Leads

The following leads were checked and could not be fully verified from a primary file in this session; none are used as settled claims above:

- **`cargo-dist`'s raw `installer.sh` Jinja template body (`404` on guessed path):** `raw.githubusercontent.com/axodotdev/cargo-dist/main/cargo-dist/templates/installer/installer.sh` returned HTTP 404 (likewise `.j2`), so we could not read the shell script template line-by-line; instead, checksum-embedding behavior (`platform_support.with_checksums_from_manifest(manifest)`) and the fetching-installer checksum backlog were verified directly from `cargo-dist/src/backend/installer/shell.rs` and `book/src/artifacts/checksums.md`.

### PRD Task Row Discrepancies (`T37`)

Inspecting the repository and primary sources surfaced two discrepancies in [`plans/docs-deep-dives-prd.md`](../docs-deep-dives-prd.md) row `T37`:

1. **Homebrew formula claim:** Row `T37` lists `cargo-dist archives, installers, Homebrew` (echoing a stale comment in `blocks/cli/tools.toml.jinja:6`), whereas `template/{% if 'rust' in enabled_blocks %}Cargo.toml{% endif %}.jinja:149` configures only `installers = ["shell", "powershell"]` with no `tap`, no `publish-jobs = ["homebrew"]`, no `HOMEBREW_TAP_TOKEN`, and no `brew install` channel in `_readme.py.jinja`.
2. **Scope of `cli` artifacts:** Row `T37` names only `blocks/cli/` and `crates/cli/{Cargo.toml,src/main.rs,tests/cli.rs}`, omitting `template/{% if 'rust' in enabled_blocks %}Cargo.toml{% endif %}.jinja` (where `[workspace.metadata.dist]` currently lives), `includes/ci.jinja` (`cli_targets`), `template/.github/workflows/release.yml.jinja` (`cli` job), `template/.config/mise/tasks/repo/_readme.py.jinja` (`_cli`), and `extensions/blocks.py` (`cli_crate`).

---

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts *(Re-verified on disk 2026-11-30)*

- **Block definition & tasks:** `blocks/cli/block.toml` (`L1-16`, `.config/mise/tasks/cli/**`), `blocks/cli/mise.toml.jinja` (`L1-31`, uses `CLI_BIN`, `CLI_BUILD`, `DIST_TARGET`), `blocks/cli/tools.toml.jinja` (`L1-8`), `blocks/cli/ci/build.yml.jinja` (`L1-29`, Stage 3 `cli-build` uploading `cli-dist`), `blocks/cli/ci/e2e.yml.jinja` (`L1-27`, restored Stage 4 `cli-test-e2e` downloading `cli-dist` and running `CLI_BIN` with zero rebuild)
- **CLI crate templates:** `template/{% if enabled_blocks | select('in', ['cli', 'python-ext', 'wasm']) | list %}crates{% endif %}/{% if 'cli' in enabled_blocks %}cli{% endif %}/Cargo.toml.jinja` (`L1-43`), `README.md.jinja` (`L1-46`), `src/main.rs.jinja` (`L1-109`), `tests/cli.rs.jinja` (`L1-66`)
- **Workspace, CI, release & generator wiring:** `template/{% if 'rust' in enabled_blocks %}Cargo.toml{% endif %}.jinja` (`L1-170`, T36 updated: `RUST_MSRV = "1.98"`, `RUST_STABLE = "1.100.0"`, `tracing-subscriber = "0.3.23"`, `[profile.release]` `lto = "thin"` + `codegen-units = 1`, `[profile.dist]` `inherits = "release"` + `strip = true`), `template/.config/mise/conf.d/{% if 'cli' in enabled_blocks %}cli.toml{% endif %}.jinja` (`L1-6`), `includes/ci.jinja` (`L1-120`, zero-SaaS `bullfrogsec/bullfrog@v0.11.1` egress firewall and `cli_targets` `L77-84`), `extensions/blocks.py` (`L291-299`), `template/.github/workflows/release.yml.jinja` (`L137-197`, `L447-503`, `cache-mode: none`, `actions/attest@v4.2.2`, `syft` asset loop at `L482`), `template/.github/workflows/ci.yml.jinja` (`L1-99`), `template/.config/mise/tasks/release/build.jinja` (`L28-30`), `template/.config/mise/tasks/release/{% if 'rust' in enabled_blocks %}stamp{% endif %}.jinja` (`L1-61`), `template/.config/mise/tasks/repo/gen.jinja` (`L398-469`, `custom.regex` currently covers `rust-toolchain.toml`), `template/.config/mise/tasks/repo/_readme.py.jinja` (`L737-760`), `template/.config/mise/tasks/repo/_metadata.py.jinja`, `template/ACCESSIBILITY.md.jinja` (`L26-28`), `template/.env.example.jinja` (`L1-29`), `template/.agents/skills/{% if 'rust' in enabled_blocks %}rust{% endif %}/SKILL.md.jinja` (`L9`, `L22-24`, `L40`), `template/examples/manifest.toml.jinja` (`L57-61`), `template/examples/{% if example_surfaces['cli-stats'] %}cli-stats{% endif %}/cli.md.jinja` (`L33-45`)
- **Cross-doc touchpoints (`T01`–`T36`):** `docs/concepts/blocks/rust.md` (structural exemplar for `cli.md`), `docs/concepts/workflows/ci-pipeline-and-pr-checks.md`, `docs/concepts/workflows/release-workflows.md` (`L97`: `"Builds 5 native CLI targets"`), `docs/concepts/workflows/dependency-automation.md` (`L44`, `L48`, `L56`: `custom.regex` summary)
- **Tests & snapshots:** `tests/integration/test_render_structure.py` (`L1450-1501` `TestCliBlock`), `tests/renders/test_render_verbs.py`, `tests/snapshots/polyglot/{Cargo.toml,crates/cli/*,.config/mise/conf.d/cli.toml,.github/workflows/release.yml,.github/renovate.json5,mise.toml}`

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup | Gap / Deviation (Decision ID) | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **`cargo-dist` config location** | Standalone `dist-workspace.toml` (`[workspace]`, `[dist]`); `[workspace.metadata.dist]` deprecated in `0.23.0`. | `template/{% if 'rust' in enabled_blocks %}Cargo.toml{% endif %}.jinja:147-164` defines `[workspace.metadata.dist]`; `_readme.py.jinja:740-751` and `test_render_structure.py:1482-1500` parse `Cargo.toml`. | **Major (`G1` · `D1.1=A`)** *(deprecated upstream)* | Deprecated since `0.23.0`; migrating aligns with `dist init` and decouples dist config from `Cargo.toml`. |
| **Linux binary ABI & `glibc` portability** | Build Linux `gnu` binaries against an older baseline (`min-glibc-version` / `cargo-zigbuild` / `ubuntu-24.04`) and/or ship static `*-unknown-linux-musl` targets. | `includes/ci.jinja:66,78-84` builds `x86_64-unknown-linux-gnu` on `ubuntu-26.04` (glibc `2.43`) and `aarch64-unknown-linux-gnu` on `ubuntu-26.04-arm`, with no `musl` targets or `zigbuild`. | **Major (`G2` · `D2.1=A` · `C1`)** | Binaries built on glibc `2.43` fail to launch on Ubuntu `24.04`/`22.04`, Debian Stable, RHEL, and Alpine hosts. |
| **`cargo-dist` pin synchronization in Renovate** | Keep `cargo-dist` CLI pin and `cargo-dist-version` synchronized in one PR (`dist` fails preflight on mismatch without `--allow-dirty`). | `blocks/cli/tools.toml.jinja:8` pins `cargo-dist = "0.34.0"` (updated by Renovate `mise` manager), while `Cargo.toml.jinja:148` pins `cargo-dist-version = "0.34.0"` with no custom regex/group rule in `template/.config/mise/tasks/repo/gen.jinja:413-466`. | **Minor (`G3` · `D1.2=A`)** | Renovate updates `cli.toml` alone, causing `cargo-dist-version` drift on every release. |
| **Broken-pipe (`SIGPIPE`) handling** | Use locked `stdout` `writeln!` and treat `std::io::ErrorKind::BrokenPipe` as exit `0`. | `template/.../crates/.../cli/src/main.rs.jinja:98-105` calls `println!` directly. | **Minor (`G4` · `D3.1=A`)** | Piping `<slug> stats ... \| head -n 1` panics with `Broken pipe` (exit `101`). |
| **CLI color, `IsTerminal`, and log-level validation** | Disable ANSI on non-TTY `stderr` as well as `NO_COLOR`, and reject invalid `--log-level` directives explicitly. | `template/ACCESSIBILITY.md.jinja:27` commits to plain-text & `NO_COLOR`; `main.rs.jinja:27-28,57-62` relies on `tracing_subscriber::fmt()` defaults (`NO_COLOR` works via `fmt_subscriber.rs:718`, **no** `IsTerminal` check) and `EnvFilter::new(&cli.log_level)` (ignores invalid directives). | **Minor (`G5` · `D3.2=A`)** | Redirected/piped `--log-level` logs emit raw ANSI escapes, and typos like `--log-level debg` fail silently. |
| **Stale comments, undocumented env vars & target coverage** | Comments match enabled features; all task env vars appear in `.env.example`; support Windows ARM64 (`windows-11-arm`) where useful. | `blocks/cli/tools.toml.jinja:6` claims Homebrew; `includes/ci.jinja:77` & `blocks/cli/mise.toml.jinja:28` claim `dist` never cross-compiles (`x86_64-apple-darwin` runs on `macos-26`); `main.rs.jinja:22` assumes crate == `slug`; `CLI_BIN`, `CLI_BUILD` & `DIST_TARGET` (`blocks/cli/mise.toml.jinja:12-30`) are absent from `.env.example.jinja`; no `aarch64-pc-windows-msvc`. | **Minor (`G6` · `S4`, `D2.2=A`, `D2.4=B`, `C4`)** | Misleading comments, undocumented env switches, and missing Windows ARM64 release target. |
| **Global installers & `dist-manifest.json` / README** | Build global installers with full target context (or keep `dist-manifest.json` for `axoupdater`/tooling); document enabled installers (`shell` + `powershell`). | `release.yml.jinja:175-185` runs `dist build --artifacts=global` on only the `x86_64-unknown-linux-gnu` matrix leg and filters out `*.json` (`dist-manifest.json`); `crates/cli/README.md.jinja:22-26` & `_readme.py.jinja:746-751` show `curl \| sh` only (no PowerShell `irm \| iex`). | **Minor (`G7` · `D2.3=A`, `C2`, `C4`)** | `installer.sh` lacks other targets' manifest context/checksums, `dist-manifest.json` is omitted from release assets, and Windows users lack an install command in README. |
| **Thin crate architecture & naming** | Keep `main.rs` thin over `crates/core`; distinct `<slug>-cli` crate name when `primary == "rust"`, plain `<slug>` binary name. | `extensions/blocks.py:293-299`, `crates/cli/Cargo.toml.jinja:10,22-24`, `crates/cli/src/main.rs.jinja` wrap `{{ core_lib }}::analyze`. | None (`S1`) | Clean crate/binary separation across single- and multi-surface repos (`test_crate_and_binary_take_the_slug`). |
| **Arg parser, error crate, tests, assets & profile** | `clap` derive + `anyhow` + `CARGO_BIN_EXE_<slug>` + `[profile.dist]` (`inherits = "release"`, `strip = true`); bundle host-generated completions/manpages where desired. | `Cargo.toml.jinja:73-74,167-169`, `tests/cli.rs.jinja:11-66`; no `clap_complete`/`clap_mangen`/`axoupdater`/`[package.metadata.binstall]` yet. | **Intentional / Adopt (`G8`–`G13` · `S2`, `S3`, `D3.3=A`, `D3.4=C`, `D4.1=A`, `D4.2=A`, `C3`)** | Keeps `clap`/`anyhow`/stdlib tests/`[profile.dist]` and adds bundled `clap_complete` + `clap_mangen` assets (`D3.4=C`, confirm `C3`). |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

In the ideal `cli` block end state, `crates/cli` stays a thin, pipe-safe, terminal-aware wrapper over `crates/core`, while `cargo-dist` configuration lives in standalone `dist-workspace.toml`, stays pin-synced with `mise` via Renovate, builds portable Linux and Windows ARM64 release binaries, and assembles complete multi-target installers and manifests under zero-secret CI defaults.

- **Thin CLI over shared core:** Keep `crates/cli/src/main.rs` focused on CLI argument parsing, logging setup, error formatting, and exit codes while domain logic lives in `crates/core` ([`uv` `bin/uv.rs`](https://raw.githubusercontent.com/astral-sh/uv/main/crates/uv/src/bin/uv.rs); [`ruff` `main.rs`](https://raw.githubusercontent.com/astral-sh/ruff/main/crates/ruff/src/main.rs); [Command Line Interface Guidelines](https://clig.dev/)), using `<slug>-cli` / `<slug>` crate vs. binary naming when `primary == "rust"`.
- **Standalone `dist-workspace.toml` with Renovate pin sync:** Move `[workspace.metadata.dist]` (deprecated in `cargo-dist 0.23.0`) out of `Cargo.toml` into `dist-workspace.toml` ([`cargo-dist` Workspace Structure](https://raw.githubusercontent.com/axodotdev/cargo-dist/main/book/src/workspaces/structure.md)), and keep `cargo-dist-version` synced with `.config/mise/conf.d/cli.toml` in one Renovate PR to prevent `MismatchedDistVersion` failures ([`cargo-dist/src/lib.rs`](https://raw.githubusercontent.com/axodotdev/cargo-dist/main/cargo-dist/src/lib.rs)).
- **Portable Linux ABI and Windows ARM64 coverage:** Avoid glibc `2.43` lock-in from `ubuntu-26.04` by targeting older glibc via `cargo-zigbuild` `[dist.min-glibc-version]` or `ubuntu-24.04` runners and/or static `*-unknown-linux-musl` builds ([`Ubuntu2604-Readme.md`](https://raw.githubusercontent.com/actions/runner-images/main/images/ubuntu/Ubuntu2604-Readme.md); [`uv` `dist-workspace.toml`](https://raw.githubusercontent.com/astral-sh/uv/main/dist-workspace.toml)), and include `aarch64-pc-windows-msvc` on `windows-11-arm` ([`runner-images` `README.md`](https://raw.githubusercontent.com/actions/runner-images/main/README.md)).
- **Unix pipeline and terminal etiquette:** Write `stdout` via locked `writeln!` and exit `0` on `std::io::ErrorKind::BrokenPipe` ([Rust `#46016`](https://github.com/rust-lang/rust/issues/46016); [`ripgrep` `main.rs`](https://raw.githubusercontent.com/BurntSushi/ripgrep/master/crates/core/main.rs)); gate `tracing-subscriber` ANSI colors on `std::io::stderr().is_terminal()` plus `NO_COLOR` ([`fmt_subscriber.rs`](https://raw.githubusercontent.com/tokio-rs/tracing/master/tracing-subscriber/src/fmt/fmt_subscriber.rs); [`no-color.org`](https://no-color.org/)); and fail on invalid `--log-level` / `RUST_LOG` directives instead of ignoring typos.
- **Complete global installers, manifest retention, and dual-OS docs:** Generate `dist build --artifacts=global` with all target archives downloaded, keep `dist-manifest.json` alongside installers ([`cargo-dist` `shell.rs`](https://raw.githubusercontent.com/axodotdev/cargo-dist/main/cargo-dist/src/backend/installer/shell.rs)), document both `curl | sh` and PowerShell `irm | iex` ([`powershell.md`](https://raw.githubusercontent.com/axodotdev/cargo-dist/main/book/src/installers/powershell.md)), and rely on zero-config `cargo-binstall` `GhCrateMeta` archive compatibility ([`cargo-binstall` `SUPPORT.md`](https://raw.githubusercontent.com/cargo-bins/cargo-binstall/main/SUPPORT.md)).
- **Minimal-dependency, zero-secret baseline:** Keep `clap` (`derive`) + `anyhow` + stdlib `CARGO_BIN_EXE_<slug>` tests + `[profile.dist]` (`thin` LTO, `strip = true`) ([`argparse-rosetta-rs`](https://raw.githubusercontent.com/rosetta-rs/argparse-rosetta-rs/main/README.md); [`min-sized-rust`](https://raw.githubusercontent.com/johnthagen/min-sized-rust/main/README.md)), and omit Homebrew taps that require `HOMEBREW_TAP_TOKEN` ([`homebrew.md`](https://raw.githubusercontent.com/axodotdev/cargo-dist/main/book/src/installers/homebrew.md)).

#### 2. Directory & File Structure: Current vs. Ideal

Conditional paths below render only when `'cli' in enabled_blocks` (`general` and `python` renders omit all `cli` files; in `polyglot`, crate name is `<slug>-cli` when `primary == "rust"` and `<slug>` otherwise, while `[[bin]] name` is always `<slug>`):

```text
Current Repo Setup (Live Disk 2026-11-30)                   Ideal Target Setup (Locked Decisions + C1-C4)
───────────────────────────────────────────────────────────  ───────────────────────────────────────────────────────────
blocks/cli/                                                  blocks/cli/
  block.toml                                       [keep]      block.toml                                       [keep]
  mise.toml.jinja (CLI_BIN/BUILD/TARGET)         [change-S4]   mise.toml.jinja (+ cli:assets hook)           [change-S4/C3]
  tools.toml.jinja                               [change-S4]   tools.toml.jinja                               [change-S4]
  (no env.example.jinja)                                       env.example.jinja (CLI_BIN/BUILD/TARGET)       [add-S4]
  ci/build.yml.jinja (Stage 3 cli-dist)          [keep-D4.2]   ci/build.yml.jinja (Stage 3 cli-dist)          [keep-D4.2]
  ci/e2e.yml.jinja (Stage 4 CLI_BIN)             [keep-D4.2]   ci/e2e.yml.jinja (Stage 4 CLI_BIN)             [keep-D4.2]
includes/ci.jinja (bullfrog + cli_targets)     [change-G2/G6] includes/ci.jinja (zigbuild+musl+win-arm64) [change-D2.1/D2.2/C1]
extensions/blocks.py (cli_crate)                   [keep-S1]   extensions/blocks.py (cli_crate)                   [keep-S1]
template/                                                    template/
  (no dist-workspace.toml.jinja)                               {% if 'cli' %}dist-workspace.toml{% endif %}.jinja [add-D1.1/D2.4/C3]
  {% if 'rust' %}Cargo.toml{% endif %}.jinja       [change-G1] {% if 'rust' %}Cargo.toml{% endif %}.jinja (dist profile) [change-D1.1/D4.2]
  {% if ['cli','python-ext','wasm'] %}crates/{% if 'cli' %}cli/ {% if ['cli','python-ext','wasm'] %}crates/{% if 'cli' %}cli/
    Cargo.toml.jinja ([package.metadata.dist])     [keep-D3.3]   Cargo.toml.jinja (+ clap_complete/mangen)  [change-S3/D3.4/C3]
    README.md.jinja (curl|sh only)               [change-G7]     README.md.jinja (curl|sh + irm|iex + XDG)    [change-D2.3/C4]
    src/main.rs.jinja (println!, no IsTerminal)  [change-G4..G6] src/{cli,main}.rs.jinja (BrokenPipe/TTY/assets) [change-D3/C3]
    tests/cli.rs.jinja (CARGO_BIN_EXE_<slug>)    [keep-D4.1]     tests/cli.rs.jinja (plus pipe/log checks)    [change-D3.1/D4.1]
  .config/mise/conf.d/{% if 'cli' %}cli.toml.jinja [keep-D1.2] .config/mise/conf.d/{% if 'cli' %}cli.toml.jinja [keep-D1.2]
  .env.example.jinja                             [change-S4]   .env.example.jinja (CLI_BIN/BUILD/TARGET)      [change-S4]
  .github/workflows/release.yml.jinja            [change-G2/G7] .github/workflows/release.yml.jinja       [change-D2.1/D2.3/C1/C2]
  .config/mise/tasks/repo/gen.jinja              [change-G3]   .config/mise/tasks/repo/gen.jinja (cargo-dist group) [change-D1.2]
  .config/mise/tasks/repo/_readme.py.jinja       [change-G1/G7] .config/mise/tasks/repo/_readme.py.jinja      [change-D1.1/C4]
docs/concepts/workflows/{release-workflows,                  docs/concepts/blocks/cli.md + synced T13/T14
  dependency-automation}.md                      [sync-StageD]   workflow concept docs                        [add/sync-StageD]
tests/                                                       tests/
  integration/test_render_structure.py           [change-G1]   integration/test_render_structure.py           [change-D1.1]
  renders/test_render_verbs.py                     [keep]      renders/test_render_verbs.py                     [keep]
  snapshots/polyglot/ (Cargo.toml, crates/cli/*,               snapshots/polyglot/ (dist-workspace.toml, Cargo.toml,
    release.yml, renovate.json5, mise.toml)      [change-G1..G7] crates/cli/*, release.yml, renovate.json5)   [change-all]
```

#### 3. Architecture & Execution Flows: Current vs. Ideal

**Flow 1:** Local Development, Runtime CLI Etiquette & Renovate Pin Sync

*Current (As-Is):*

```mermaid
flowchart LR
    cfg["Cargo.toml workspace.metadata.dist and cli.toml"] --> mise["mise cli:build and cli:test-e2e"]
    mise --> bin["crates/cli main.rs"]
    bin --> out["println stdout panics on BrokenPipe"]
    bin --> err["tracing_subscriber stderr without IsTerminal"]
    ren["Renovate mise manager"] --> cliOnly["updates cli.toml only"]
    cliOnly --> drift["cargo-dist-version drift in Cargo.toml"]
```

*Ideal (Target):*

```mermaid
flowchart LR
    dcfg["dist-workspace.toml and Cargo.toml profile.dist"] --> mise["mise cli:build, cli:test-e2e and .env.example"]
    mise --> bin["crates/cli main.rs"]
    bin --> out["locked stdout writeln catches BrokenPipe exit 0"]
    bin --> err["tracing_subscriber IsTerminal plus NO_COLOR and EnvFilter try_new"]
    ren["Renovate cargo-dist group"] --> both["updates cli.toml and dist-workspace.toml"]
    both --> sync["Synchronized dist pin"]
```

**Flow 2:** Release Packaging, Linux ABI & Multi-Target Installers

*Current (As-Is):*

```mermaid
flowchart LR
    tag["Tag vX.Y.Z + release:stamp"] --> mat["cli matrix 5 targets on ubuntu-26.04 glibc 2.43"]
    mat --> oneLeg["x86_64-unknown-linux-gnu leg only"]
    oneLeg --> glob["dist build artifacts global without sibling archives"]
    glob --> dropJson["drops *.json and sha256.sum"]
    dropJson --> att["actions/attest + github-release"]
    att --> doc["crates/cli README curl sh only"]
```

*Ideal (Target):*

```mermaid
flowchart LR
    tag["Tag vX.Y.Z + release:stamp"] --> mat["cli matrix zigbuild GNU musl C1 plus windows-11-arm"]
    mat --> dl["download all cli-* artifacts"]
    dl --> glob["post-matrix dist build global C2 keeping dist-manifest.json"]
    glob --> att["actions/attest + github-release"]
    att --> doc["README curl sh plus PowerShell irm iex C4"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Ideal Action | Gap / Q |
| :--- | :--- | :--- | :--- | :--- |
| `blocks/cli/block.toml` | `Generator-only` (`blocks/cli/`) | Declares `requires = ["rust"]`, `verbs`, `paths` (`.config/mise/tasks/cli/**`) | Keep as-is | — |
| `blocks/cli/mise.toml.jinja` | `Block-fragment` (`blocks/cli/` -> `.config/mise/tasks/cli/`) | Flow 1: `cli:test-e2e` & `cli:build`; tested by `TestBindingAndCliVerbs` | Fix stale cross-compile comment (`L28`); add `cli:assets` | `G6`, `S4`, `C3` |
| `blocks/cli/tools.toml.jinja` | `Block-fragment` -> `Seed-once` (`cli.toml`) | Flow 1: pins `cargo-dist = "0.34.0"` | Fix stale Homebrew comment (`L6`) | `G6`, `S4` |
| `blocks/cli/env.example.jinja` | `Block-fragment` -> `Template-managed` (`.env.example`) | Flow 1: documents `CLI_BIN`, `CLI_BUILD`, and `DIST_TARGET` | Create fragment included by `template/.env.example.jinja` | `G6`, `S4` |
| `blocks/cli/ci/build.yml.jinja` & `e2e.yml.jinja` | `Block-fragment` (`blocks/cli/ci/` -> `ci.yml`) | Flow 1/2: Stage 3 `cli-build` (`cli-dist`) -> Stage 4 `cli-test-e2e` (`CLI_BIN`) | Keep concise Linux-only Stage 3 -> Stage 4 handoff | `G13`, `D4.2=A` |
| `template/{% if 'cli' in enabled_blocks %}dist-workspace.toml{% endif %}.jinja` | `Template-managed` (`template/` -> `mise run self`) | Flow 1 & Flow 2: standalone `dist` workspace config, XDG `install-path`, zigbuild glibc, `include` | Create `[workspace]` + `[dist]` moved from `Cargo.toml.jinja` | `D1.1=A`, `D2.1=A`, `D2.4=B`, `C3` |
| `template/{% if 'rust' in enabled_blocks %}Cargo.toml{% endif %}.jinja` | `Template-managed` (`template/` -> `mise run self`) | Flow 1 & Flow 2: T36 workspace deps & `[profile.dist]` | Remove deprecated `[workspace.metadata.dist]`; keep `[profile.dist]` | `D1.1=A`, `D4.2=A` |
| `template/.../crates/.../cli/Cargo.toml.jinja` | `Template-managed` (`template/` -> `mise run self`) | Flow 1 & Flow 2: `<slug>-cli` vs. `<slug>`, `[[bin]]`, `[package.metadata.dist]` | Add `clap_complete` + `clap_mangen` (per `C3`); `tracing-subscriber >= 0.3.20` | `S1`, `S3`, `D3.3=A`, `D3.4=C`, `C3` |
| `template/.../crates/.../cli/src/{cli,main}.rs.jinja` | `Template-managed` (`template/` -> `mise run self`) | Flow 1: runtime CLI, `BrokenPipe`, `IsTerminal`+`NO_COLOR`, `EnvFilter`, asset gen | Add `BrokenPipe` exit `0`, `IsTerminal` `.with_ansi`, `EnvFilter::try_*`, extract `Cli` | `D3.1=A`, `D3.2=A`, `S4`, `C3` |
| `template/.../crates/.../cli/tests/cli.rs.jinja` | `Template-managed` (`template/` -> `mise run self`) | Flow 1: built-binary integration tests (`CARGO_BIN_EXE_<slug>`, `rust:test-int`) | Keep stdlib `Command` + add pipe/invalid-filter assertions | `D4.1=A` |
| `template/.../crates/.../cli/README.md.jinja` | `Template-managed` (`template/` -> `mise run self`) | Flow 2: package crates.io & installer instructions (`rust:build` checks packaging) | Add Windows PowerShell `irm \| iex` + XDG prefix note | `D2.3=A`, `C4` |
| `template/.config/mise/conf.d/{% if 'cli' %}cli.toml{% endif %}.jinja` | `Seed-once` (`_skip_if_exists` in `copier.yml:20`) | Flow 1 & Flow 2: pins `cargo-dist` CLI version; Renovate owns updates | Keep `_skip_if_exists`; sync via Renovate `cargo-dist` group | `D1.2=A` |
| `includes/ci.jinja` (`cli_targets` & `bullfrog`) | `Generator-only` (`includes/`) | Flow 2: defines target/runner matrix for `release.yml` & zero-SaaS `bullfrog@v0.11.1` allowlist | Update Linux targets/runners (`C1`), add `windows-11-arm` (`D2.2=A`), fix comment | `D2.1=A`, `D2.2=A`, `S4`, `C1` |
| `extensions/blocks.py` (`cli_crate`) | `Generator-only` (`extensions/`) | Flow 1 & Flow 2: computes `<slug>-cli` when `block_folders["rust"] == "."` | Keep (`test_crate_and_binary_take_the_slug`) | `S1` |
| `template/.github/workflows/release.yml.jinja` | `Template-managed` (`[PROTECTED]`) | Flow 2: `cli` matrix builds, post-matrix global (`C2`), `actions/attest@v4.2.2`, `github-release` | Add zigbuild setup (`C1`), post-matrix `global` (`C2`), keep `dist-manifest.json` & skip `syft` | `D2.1=A`, `D2.3=A`, `S2`, `C1`, `C2`, `C3` |
| `template/.config/mise/tasks/repo/gen.jinja` | `Template-managed` (`[PROTECTED]`) | Flow 1: generates `.github/renovate.json5` (`gen --check`) | Add `custom.regex` for `cargo-dist-version` + `groupName: "cargo-dist"` | `D1.2=A` |
| `template/.config/mise/tasks/repo/_readme.py.jinja` | `Template-managed` (`[PROTECTED]`) | Flow 2: generates root `README.md` CLI install channel (`_cli()`) | Read `dist-workspace.toml`; align Windows/XDG wording (`C4`) | `D1.1=A`, `D2.3=A`, `C4` |
| `docs/concepts/workflows/{release-workflows,dependency-automation}.md` | `Docs` (`T13` / `T14`) | Cross-doc consistency for `cli` release targets & `custom.regex` | Sync target list, `cli-global`, and `cargo-dist` Renovate rule | Cross-doc sync |
| `docs/concepts/blocks/cli.md` | `Docs` (Stage D) | Newcomer conceptual overview modeled on `docs/concepts/blocks/rust.md` | Author general architecture & rationale essay in Stage D | Stage D directive |
| `tests/integration/test_render_structure.py` & `tests/snapshots/polyglot/` | `Generator-only` (`tests/`) | Enforces `TestCliBlock` (`L1450-1501`), `cli_targets` parity, and snapshots | Update `TestCliBlock` to parse `dist-workspace.toml`; refresh snapshots | Stage C gate |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Quick wins / low-risk alignments (`G4`, `G5`, `G6`, `G7` docs):** Updating `crates/cli/src/main.rs.jinja` (`BrokenPipe` exit `0`, `IsTerminal` + `NO_COLOR`, `EnvFilter::try_*`, crate comment), fixing stale comments in `blocks/cli/{tools,mise}.toml.jinja` and `includes/ci.jinja`, adding `blocks/cli/env.example.jinja`, and adding PowerShell `irm | iex` to `crates/cli/README.md.jinja` introduce zero new crate dependencies and require no downstream migration.
- **Structural / template changes (`G1`, `G2`, `G3`, `G7` CI):** Introducing `template/{% if 'cli' in enabled_blocks %}dist-workspace.toml{% endif %}.jinja`, removing `[workspace.metadata.dist]` from `Cargo.toml.jinja`, updating `_readme.py.jinja` (`[PROTECTED]`), updating `includes/ci.jinja` + `release.yml.jinja` (`[PROTECTED]`) for Linux ABI portability (`Q1`) and post-matrix `global` assembly (`Q2`), and adding the Renovate `cargo-dist` regex/group rule in `repo/gen.jinja` (`[PROTECTED]`). Propagate in Stage C with `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`, then verify `mise run check` and `mise run test-int`.
- **Backwards compatibility & migration impact:** Existing `cli`-enabled renders running `copier update` gain `dist-workspace.toml` and drop `[workspace.metadata.dist]` from `Cargo.toml` cleanly unless locally modified (where Copier flags a standard conflict; document the move in `CHANGELOG.md` `Migrations` and consider a `_migrations` step only if older renders routinely customize `[workspace.metadata.dist]`). `.config/mise/conf.d/cli.toml` remains `_skip_if_exists`, while `mise run gen` picks up Renovate's grouped `cargo-dist` sync automatically.
- **Cross-topic dependencies & boundaries:** Coordinate shared-file touches with **`T13`** (`release.yml.jinja` `actions/attest` and `python-ext` `uv` setup in the `cli` job), **`T14`** (`repo/gen.jinja` Renovate managers/packageRules), **`T36`** (`Cargo.toml.jinja` workspace lints, MSRV, and `blocks/rust/`), **`T04`** (`_readme.py.jinja` layout outside `_cli()`), and **`T07`/`T10`** (root `mise` verb naming and `ci.yml.jinja` stage gates).
- **What we intentionally keep as-is (`G8`–`G13`):** Keep `clap` (`derive`), `anyhow` + `tracing`, stdlib `CARGO_BIN_EXE_<slug>` tests, `[profile.dist]` (`lto = "thin"`, `strip = true`, `panic = "unwind"`), Linux-only `cli-test-e2e` (cross-OS tests live in `rust-test`), zero-config `cargo-binstall` discovery, omitted `clap_complete`/`clap_mangen`/`axoupdater`, bash 3.2 task portability, and zero-secret defaults without a Homebrew tap.

---

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write the final `docs/concepts/` essay until the reconciliation decisions below are approved. An interactive decision companion mapping **`S1`–`S4`** and **`D1.1`–`D4.2`** is available at `.renders/decision-37-cli.html`.

### Disposition per Gap

| Gap (Decision ID) | Proposed Path Forward | Disposition | Supporting Stage A Source & Blueprint Flow | Cost to Adopt vs. Cost to Leave |
| :--- | :--- | :--- | :--- | :--- |
| **G1 (`D1.1`)** | Move `[workspace.metadata.dist]` from `Cargo.toml.jinja` to `template/{% if 'cli' in enabled_blocks %}dist-workspace.toml{% endif %}.jinja`; update `_readme.py.jinja` and `TestCliBlock` in `test_render_structure.py`. | `Adopt (Change System)` | [`cargo-dist` Workspaces Structure](https://raw.githubusercontent.com/axodotdev/cargo-dist/main/book/src/workspaces/structure.md) (`0.23.0` deprecation); [`uv` `dist-workspace.toml`](https://raw.githubusercontent.com/astral-sh/uv/main/dist-workspace.toml) · **Flow 1 & Flow 2** | **Adopt:** 1 new template + 3 files + `polyglot` snapshot churn; normal `copier update` (note in `CHANGELOG.md`). **Leave:** Relies on upstream-deprecated `Cargo.toml` metadata. |
| **G2 (`D2.1=A`, `C1`)** | Cross-compile `gnu` via `cargo-zigbuild` (`[dist.min-glibc-version]` `2.17`/`2.28`) + ship static `*-unknown-linux-musl` (`x86_64`, `aarch64`); confirm `C1` PyPI `cargo-zigbuild` under `bullfrog`. | `Adopt (Locked: D2.1=A)` | [`Ubuntu2604-Readme.md`](https://raw.githubusercontent.com/actions/runner-images/main/images/ubuntu/Ubuntu2604-Readme.md) (glibc `2.43`); [`uv` `dist-workspace.toml`](https://raw.githubusercontent.com/astral-sh/uv/main/dist-workspace.toml) · **Flow 2 (`C1`)** | **Adopt:** `includes/ci.jinja`, `dist-workspace.toml.jinja`, `release.yml.jinja`, `polyglot` snapshot. **Leave:** Released Linux `gnu` binaries fail on Ubuntu `24.04`/`22.04`, Debian, RHEL, and Alpine. |
| **G3 (`D1.2=A`)** | Add a Renovate `custom.regex` manager for `cargo-dist-version` in `dist-workspace.toml` and `groupName: "cargo-dist"` in `template/.config/mise/tasks/repo/gen.jinja` so `cli.toml` and `dist-workspace.toml` update in one PR. | `Adopt (Locked: D1.2=A)` | [`cargo-dist/src/lib.rs`](https://raw.githubusercontent.com/axodotdev/cargo-dist/main/cargo-dist/src/lib.rs) (`MismatchedDistVersion`) · **Flow 1** | **Adopt:** 1 generator script (`repo/gen.jinja`) + `polyglot` `renovate.json5` snapshot. **Leave:** Every Renovate `cargo-dist` bump causes version drift vs. `cargo-dist-version`. |
| **G4 (`D3.1=A`)** | Switch `stats()` in `crates/cli/src/main.rs.jinja` from `println!` to `writeln!(std::io::stdout().lock(), ...)` and handle `std::io::ErrorKind::BrokenPipe` gracefully in `main()` (exit `0`). | `Adopt (Locked: D3.1=A)` | [Rust `#46016`](https://github.com/rust-lang/rust/issues/46016); [`ripgrep` `main.rs`](https://raw.githubusercontent.com/BurntSushi/ripgrep/master/crates/core/main.rs); [`ruff` `main.rs`](https://raw.githubusercontent.com/astral-sh/ruff/main/crates/ruff/src/main.rs) · **Flow 1** | **Adopt:** `crates/cli/src/main.rs.jinja` (+ `tests/cli.rs.jinja`) + `polyglot` snapshot; zero new crates. **Leave:** `<slug> stats ... \| head -n 1` panics with `Broken pipe`. |
| **G5 (`D3.2=A`)** | Set `.with_ansi(std::io::stderr().is_terminal() && std::env::var_os("NO_COLOR").is_none_or(\|v\| v.is_empty()))` and validate `--log-level` / `RUST_LOG` with `EnvFilter::try_from_default_env()` / `try_new` in `crates/cli/src/main.rs.jinja`. | `Adopt (Locked: D3.2=A)` | [`fmt_subscriber.rs`](https://raw.githubusercontent.com/tokio-rs/tracing/master/tracing-subscriber/src/fmt/fmt_subscriber.rs); [`no-color.org`](https://no-color.org/) · **Flow 1** | **Adopt:** `crates/cli/src/main.rs.jinja` + `polyglot` snapshot; zero new crates. **Leave:** Piped `stderr` leaks ANSI escapes; invalid `--log-level` silently falls back. |
| **G6 (`S4`, `D2.2=A`, `D2.4=B`, `C4`)** | Fix stale comments in `blocks/cli/{tools,mise}.toml.jinja`, `includes/ci.jinja:77`, and `main.rs.jinja:22`; add `blocks/cli/env.example.jinja` (`CLI_BIN`/`CLI_BUILD`/`DIST_TARGET`); add `aarch64-pc-windows-msvc` (`windows-11-arm`); switch `install-path` to XDG cascade (`$XDG_BIN_HOME` / `~/.local/bin`, confirm `C4`). | `Adopt (Locked: S4, D2.2=A, D2.4=B)` | [Homebrew Installer Docs](https://raw.githubusercontent.com/axodotdev/cargo-dist/main/book/src/installers/homebrew.md); [`AGENTS.md`](../../AGENTS.md) `.env.example` rule; [`runner-images`](https://raw.githubusercontent.com/actions/runner-images/main/README.md) · **Flow 1 & Flow 2 (`C4`)** | **Adopt:** 4–5 small template/block files + `polyglot` snapshot; zero migration. **Leave:** Misleading comments, undocumented env switches, and missing Windows ARM64 target. |
| **G7 (`D2.3=A`, `C2`, `C4`)** | Move `dist build --artifacts=global` post-matrix (confirm `C2`), retain `dist-manifest.json` (`release.yml.jinja:482` skips `syft`), and add PowerShell `irm \| iex` to `crates/cli/README.md.jinja` and `_readme.py.jinja` (`C4`). | `Adopt (Locked: D2.3=A)` | [`cargo-dist` `shell.rs`](https://raw.githubusercontent.com/axodotdev/cargo-dist/main/cargo-dist/src/backend/installer/shell.rs); [`powershell.md`](https://raw.githubusercontent.com/axodotdev/cargo-dist/main/book/src/installers/powershell.md) · **Flow 2 (`C2`, `C4`)** | **Adopt:** `release.yml.jinja`, `crates/cli/README.md.jinja`, `_readme.py.jinja`, `polyglot` snapshot. **Leave:** Global installers miss sibling-target manifests, `dist-manifest.json` is excluded, and Windows users lack PowerShell docs. |
| **G8 (`D3.3=A`)** | Keep `clap` (`derive`) in `Cargo.toml.jinja` over `lexopt`/`argh`/`bpaf`. | `Keep (Locked: D3.3=A)` | [`argparse-rosetta-rs`](https://raw.githubusercontent.com/rosetta-rs/argparse-rosetta-rs/main/README.md) · **Flow 1** | **Adopt:** Rewrites `main.rs` arg parsing and removes auto `--help`/`anstream`. **Leave:** +596 KiB binary overhead in exchange for standard ergonomics. |
| **G9 (`S3`, `D3.3=A`)** | Keep `anyhow` + `tracing` (`tracing-subscriber = "0.3.23"` &gt;= `0.3.20`) in `Cargo.toml.jinja` over `color-eyre`/`miette`/`thiserror`. | `Keep (Locked: S3, D3.3=A)` | [`clig.dev`](https://clig.dev/); crates.io metadata · **Flow 1** | **Adopt:** Adds color-eyre/miette deps for little gain on a thin starter CLI. **Leave:** Clean `anyhow` context chains; document `thiserror` for core libraries in Stage D. |
| **G10 (`D4.1=A`)** | Keep `std::process::Command` + `CARGO_BIN_EXE_<slug>` in `crates/cli/tests/cli.rs.jinja` (adding pipe/`NO_COLOR` checks) over `assert_cmd`/`snapbox`/`trycmd`. | `Keep (Locked: D4.1=A)` | [Cargo `CARGO_BIN_EXE_<name>`](https://doc.rust-lang.org/cargo/reference/environment-variables.html) · **Flow 1** | **Adopt:** Adds `assert_cmd`/`predicates` or `snapbox` dev-deps. **Leave:** Zero extra dependencies; document `snapbox`/`trycmd` upgrade path in Stage D. |
| **G11 (`D2.4=B`, `D3.4=C`, `C3`)** | Bundle host-generated `clap_complete` shell completions + `clap_mangen` manpages in release archives (`D3.4=C`, confirm `C3`), while keeping `axoupdater` and `[package.metadata.binstall]` omitted (`cargo-dist` archives already match `GhCrateMeta`). | `Adopt Assets (Locked: D3.4=C)` | [`cargo-binstall` `hosting.rs`](https://raw.githubusercontent.com/cargo-bins/cargo-binstall/main/crates/binstalk-fetchers/src/gh_crate_meta/hosting.rs); [`cargo-dist` Book](https://axodotdev.github.io/cargo-dist/book/index.html) · **Flow 2 (`C3`)** | **Adopt:** Adds host asset generation + `include` bundling (cross-compile safe via `C3`). **Leave:** Downstream repos would wire completion/manpage packaging themselves. |
| **G12 (`D4.2=A`)** | Keep `[profile.dist]` (`inherits = "release"`, `strip = true`) in `Cargo.toml.jinja`. | `Keep (Locked: D4.2=A)` | [`min-sized-rust`](https://raw.githubusercontent.com/johnthagen/min-sized-rust/main/README.md); [Cargo Profiles](https://doc.rust-lang.org/cargo/reference/profiles.html) · **Flow 1 & Flow 2** | **Adopt (`fat` + `abort`):** Slower links and loses panic unwinds. **Leave:** Balanced binary size and debuggability. |
| **G13 (`D4.2=A`)** | Keep restored Stage 3 `cli-build` -> Stage 4 `cli-test-e2e` (`CLI_BIN`) Linux-only (`blocks/cli/ci/{build,e2e}.yml.jinja`). | `Keep (Locked: D4.2=A)` | `blocks/rust/ci/functional.yml.jinja` · **Flow 1** | **Adopt:** Duplicates cross-OS built-binary testing (`cli.rs` already runs on `os`/`full` matrix in `rust-test`). **Leave:** Fast zero-rebuild Linux smoke check. |

### Planned Stage C System Changes *(Completed & Propagated)*

Exact source edits reflecting locked `S1`–`S4`, `D1.1`–`D4.2`, and `C1=B, C2=A, C3=A, C4=A` (`AGENTS.md` protected or maintainer-review paths are marked `[PROTECTED]`):

- [x] **G1 / D1.1=A:** Created `template/{% if 'cli' in enabled_blocks %}dist-workspace.toml{% endif %}.jinja` (`[workspace] members = ["cargo:."]`, `[dist]` block moved from `Cargo.toml.jinja`); removed `[workspace.metadata.dist]` from `template/{% if 'rust' in enabled_blocks %}Cargo.toml{% endif %}.jinja` (keeping `[profile.dist]`); updated `template/.config/mise/tasks/repo/_readme.py.jinja` `[PROTECTED]` and `TestCliBlock` in `tests/integration/test_render_structure.py` (`L1450-1531`) plus `test_cli_install_channels` in `tests/unit/test_readme_standard.py`.
- [x] **G2 / D2.1=A `[PROTECTED PATHS]` (`C1=B`):** Updated `includes/ci.jinja` (`cli_targets` `8` targets, `windows-arm`, `cli_endpoints = ["ziglang.org"]`), `blocks/cli/tools.toml.jinja` (`cargo-dist = "0.34.0"`, `cargo-zigbuild = "0.24.1"`, `zig = "0.17.1"`), `dist-workspace.toml.jinja` (`[dist.min-glibc-version]`), and `template/.github/workflows/release.yml.jinja`.
- [x] **G3 / D1.2=A `[PROTECTED PATH]`:** Applied `template/.config/mise/tasks/repo/gen.jinja` (`cargo-dist` Renovate group + `dist-workspace.toml` `custom.regex`) via `.renders/t37-protected.patch`.
- [x] **G4 & G5 / D3.1=A, D3.2=A, D4.1=A:** Extracted `src/cli.rs.jinja`, updated `src/main.rs.jinja` (`writeln!` + `BrokenPipe` exit `0`, `IsTerminal` + `NO_COLOR`, validated `EnvFilter::try_*`), and added `invalid_log_level_fails`, `no_color_disables_ansi_in_stderr`, and `broken_pipe_exits_cleanly` in `crates/cli/tests/cli.rs.jinja`.
- [x] **G6, G11 / S4, D2.2=A, D2.4=B, D3.4=C (`C3=A`, `C4=A`):** Fixed stale comments (`tools.toml.jinja`, `mise.toml.jinja`, `ci.jinja`, `cli.rs.jinja`); created `blocks/cli/env.example.jinja` (`CLI_BIN`, `CLI_BUILD`, `DIST_TARGET`); added `aarch64-pc-windows-msvc` (`windows-11-arm`); set XDG `install-path = ["$XDG_BIN_HOME/", "$XDG_DATA_HOME/../bin", "~/.local/bin"]`; added `[dev-dependencies]` (`clap_complete`, `clap_mangen`), `examples/gen_assets.rs.jinja`, `cli:assets` task, and archive `include` entries; updated `crates/cli/README.md.jinja` and root `_readme.py.jinja` with dual `curl | sh` + PowerShell `irm | iex`.
- [x] **G7 / D2.3=A (`C2=A`):** Moved `dist build --artifacts=global` into dedicated `cli-global` job (`needs: [cli]`, before `approve`) and added `*/dist-manifest.json` skip to `github-release`'s per-file `syft` loop in `template/.github/workflows/release.yml.jinja`.
- [x] Propagated all approved changes via `mise run self && mise run gen && mise run snapshots`.

### Confirmation Points Resolution (`C1`–`C4`)

All 4 confirmation points resolved (`2026-11-30`): **`C1=B`** (native `ubuntu-26.04-arm` + `zig`/`cargo-zigbuild` via `mise`, adding `ziglang.org` to `bullfrog`), **`C2=A`** (`cli-global` before `approve` + `syft` skip on `dist-manifest.json`), **`C3=A`** (`src/cli.rs` + `examples/gen_assets.rs` host generation bundled via `dist-workspace.toml` `include`), **`C4=A`** (XDG cascade across Unix & Windows + dual sh/ps1 snippets in both READMEs).

### Sign-Off Record

- **Decision Status:** `Approved & Implemented (2026-11-30; S1-S4, D1.1-D4.2, C1=B, C2=A, C3=A, C4=A)`
- **Approved By:** Maintainer (`CONFIRMATIONS: T37`, `DECISIONS: T37`, `.renders/t37-protected.patch` applied `2026-11-30`)
- **Date:** `2026-11-30`
- **Notes:** Both Stage C and Stage D are complete and propagated through `self`, `gen`, and `snapshots`.

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:** `blocks/cli/{block.toml,tools.toml.jinja,env.example.jinja,mise.toml.jinja}`, `includes/ci.jinja`, `template/{% if 'cli' in enabled_blocks %}dist-workspace.toml{% endif %}.jinja`, `template/{% if 'rust' in enabled_blocks %}Cargo.toml{% endif %}.jinja`, `template/{% if enabled_blocks | select('in', ['cli', 'python-ext', 'wasm']) | list %}crates{% endif %}/{% if 'cli' in enabled_blocks %}cli{% endif %}/{Cargo.toml,README.md,src/cli.rs,src/main.rs,examples/gen_assets.rs,tests/cli.rs}.jinja`, `template/.github/workflows/release.yml.jinja`, `template/.config/mise/tasks/repo/{gen,_readme.py}.jinja`, `tests/integration/test_render_structure.py` (`TestCliBlock`), `tests/unit/test_readme_standard.py`, plus `self` / `gen` / `snapshots` outputs.
- **Checks Run:** Verified live `polyglot` CLI build/test/`cargo-dist` archive bundling, workflow lints (`jactionlint`, `zizmor`), `test_readme_standard.py`, `TestCliBlock`, `mise run self --check`, `mise run test-int`, and `mise run check` (recorded in Step 4 below).

### Stage D — Concept Doc Delivery

- **Doc Path:** [`docs/concepts/blocks/cli.md`](../../docs/concepts/blocks/cli.md) *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile, newcomer-focused architecture & rationale matching [`docs/concepts/blocks/rust.md`](../../docs/concepts/blocks/rust.md))*
- **Shared & Cross-Doc Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, `docs/concepts/workflows/release-workflows.md` (`L97`), `docs/concepts/workflows/dependency-automation.md` (`L48`, `L56`), [PRD](../docs-deep-dives-prd.md) (`T37` `Done`).
- **Verification Results:**
  - [x] Zero `<!-- TEMPLATE:` markers and portable Markdown/Mermaid verified
  - [x] `mise run format --check && mise run check`
  - [x] `mise run docs:links && mise run docs:prose` (`0` Vale errors)
  - [x] `mise run self --check`

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
