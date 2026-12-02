---
title: "The CLI Block: Thin Binaries and Cross-Platform Releases"
description: "How markurtz/hello-agentic keeps CLI binaries thin over crates/core, enforces Unix pipe and terminal etiquette, generates host-safe completions and man pages, and ships portable XDG installers across eight targets with cargo-dist."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# The `cli` Block: Thin Binaries and Cross-Platform Releases

Command-line tools fail in subtle ways between local testing and end-user installation: business logic tangles inside argument parsing, `println!` panics with exit code `101` whenever output is piped into `head`, redirected stderr logs emit raw ANSI escapes, binaries built on modern CI runners fail on older Linux distributions because of newer `glibc` symbol versions, and multi-target installers race or miss shell completions. The `cli` block addresses those seams by keeping `crates/cli/` a thin Unix-aware wrapper over the shared core crate and pairing host-safe asset generation with portable `cargo-dist` packaging.

- **Thin CLI wrapper over a shared core:** `crates/cli/` isolates flag parsing, logging, exit behavior, and output streams from library logic in `crates/core/`, letting single-crate Rust tools keep plain binary names while coexisting with Python or WebAssembly bindings.
- **Pipeline and terminal etiquette without extra bloat:** Standard-library locked `stdout` `writeln!`, `BrokenPipe` handling, `IsTerminal` + `NO_COLOR` stderr gating, and validated `EnvFilter` initialization honor `clig.dev` conventions without extra runtime dependencies.
- **Portable multi-platform releases with zero SaaS dependencies:** `dist-workspace.toml`, `cargo-zigbuild` GNU `glibc` baselines plus static `musl`, native `windows-11-arm`, host-generated completions and man pages, XDG install prefixes, and a dedicated post-matrix `cli-global` job assemble complete attested releases with `GITHUB_TOKEN` alone.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Contributors, maintainers, and platform engineers looking to understand, adopt externally, or extend this template's CLI architecture and release pipeline.
> - **Reference Surface:** `dist-workspace.toml`, `Cargo.toml` (`[profile.dist]`), `crates/cli/{Cargo.toml,README.md,src/cli.rs,src/main.rs,examples/gen_assets.rs,tests/cli.rs}`, `blocks/cli/{block.toml,mise.toml.jinja,tools.toml.jinja,env.example.jinja,ci/*.yml.jinja}`, `includes/ci.jinja`, `.github/workflows/release.yml`, and `.config/mise/tasks/repo/{gen, _readme.py}`.
> - **Standards and Specifications:** [Command Line Interface Guidelines](https://clig.dev/), [`NO_COLOR` Specification](https://no-color.org/), [`cargo-dist` Book](https://axodotdev.github.io/cargo-dist/book/index.html), [`cargo-zigbuild`](https://github.com/rust-cross/cargo-zigbuild), [`RUSTSEC-2025-0055`](https://rustsec.org/advisories/RUSTSEC-2025-0055.html), and [Cargo Profiles Reference](https://doc.rust-lang.org/cargo/reference/profiles.html).

## Why CLI Packaging and Runtime UX Drift

Ad-hoc Rust CLIs commonly break along four seams once real users install them outside a developer's laptop:

1. **Tightly coupled binaries and brittle workspace layout:** Putting core logic inside `src/main.rs` blocks reuse from Python, WebAssembly, or integration libraries and forces ugly package renames whenever a single-purpose CLI grows additional surfaces.
2. **Broken Unix stream contracts:** Rust resets `SIGPIPE` to `SIG_IGN` to protect child subprocesses ([Rust issue `#46016`](https://github.com/rust-lang/rust/issues/46016)), so standard `println!` panics with an uncaught error whenever downstream filters such as `head` or `jq -e` close stdout early. Meanwhile, unguarded color logging leaks ANSI escapes into CI files and ignores `NO_COLOR`.
3. **Host `glibc` lock-in and cross-compilation traps:** Dynamically linked GNU binaries built directly on current CI images inherit that runner's newest `glibc` symbols, failing to start on older Debian, Ubuntu LTS, or enterprise Linux hosts. At the same time, running a build script that executes the compiled binary fails whenever CI cross-compiles to `aarch64` or `musl`.
4. **Raced installers and version drift:** Building global shell and PowerShell installers inside one matrix leg before sibling platforms finish produces incomplete checksums and manifests, while letting the CI `cargo-dist` tool pin drift ahead of `dist-workspace.toml` breaks release jobs on mismatch.

## Architecture and Lifecycle Overview

The `cli` block links local development tasks (`cli:assets`, `cli:build`, `cli:test-e2e`), staged pull-request checks, and multi-target GitHub release jobs through one shared configuration surface:

```mermaid
flowchart LR
    def["crates/cli src/cli.rs and main.rs"] --> pr3["Stage 3 cli-build dist and assets"]
    pr3 --> pr4["Stage 4 cli-test-e2e CLI_BIN smoke"]
    tag["Release tag stamp"] --> assets["Host cli:assets completions and man"]
    assets --> mat["release cli 8-target matrix"]
    mat --> glob["release cli-global sh ps1 manifest"]
    glob --> pub["approve attest and GitHub Release"]
```

Each layer separates concerns so contributors run the same runtime and packaging checks locally that release automation enforces on tags:

| Layer | Key Files and Tasks | Architectural Responsibility |
| :--- | :--- | :--- |
| **Crate Architecture** | `crates/cli/src/{cli,main}.rs`, `extensions/blocks.py` | Isolates `clap` structs in `cli.rs` and terminal I/O in `main.rs` over workspace `crates/core`; names the package `<slug>-cli` under root Rust workspaces while keeping binary name `<slug>`. |
| **Runtime Etiquette** | `crates/cli/src/main.rs`, `tests/cli.rs` | Locks `stdout` with explicit `BrokenPipe` exit `0`, gates stderr ANSI on `IsTerminal` plus `NO_COLOR`, rejects invalid `--log-level`/`RUST_LOG` filters, and keeps `tracing-subscriber >= 0.3.20`. |
| **Host Asset Generation** | `crates/cli/examples/gen_assets.rs`, `mise run cli:assets` | Generates `bash`, `zsh`, `fish`, and PowerShell completions (`clap_complete`) plus man pages (`clap_mangen`) natively on the build host without executing cross-compiled binaries. |
| **Dist & Pin Sync** | `dist-workspace.toml`, `Cargo.toml`, `repo/gen` | Centralizes `cargo-dist` settings (XDG `install-path`, `min-glibc-version`, `include`), keeps `[profile.dist]` stripped, and syncs `cargo-dist-version` with `.config/mise/conf.d/cli.toml` via Renovate. |
| **CI & Release Matrix** | `blocks/cli/ci/*`, `includes/ci.jinja`, `release.yml` | Reuses Stage 3 `cli-dist` artifacts in Stage 4 `cli-test-e2e` with zero rebuild, cross-links Linux `gnu` via `cargo-zigbuild` plus static `musl` and `windows-11-arm`, and assembles installers in `cli-global`. |

## Core Design Pillars

### 1. Thin Binary Crate Over a Shared Core

Keeping domain computation in `crates/core` and interface glue in `crates/cli` works identically whether Rust owns the repository root or shares a polyglot workspace ([`rust.md`](./rust.md)):

- **Separate package vs. command identity:** When the core Rust crate sits at the repository root and holds the plain project slug on crates.io, `extensions/blocks.py` names the CLI package `<slug>-cli` while `[[bin]] name` stays `<slug>`. Users still type `<slug>` on the command line, `cargo install <slug>-cli` avoids crate-name collisions, and `tests/cli.rs` finds the binary cleanly through Cargo's compile-time [`CARGO_BIN_EXE_<name>`](https://doc.rust-lang.org/cargo/reference/environment-variables.html) variable.
- **Shared parser definition:** Placing `Cli` and `Command` structs in `crates/cli/src/cli.rs` lets `main.rs` handle execution and logging while `examples/gen_assets.rs` builds [`clap`](https://docs.rs/clap/latest/clap/) command metadata independently. Putting [`clap_complete`](https://docs.rs/clap_complete/latest/clap_complete/) and [`clap_mangen`](https://docs.rs/clap_mangen/latest/clap_mangen/) under `[dev-dependencies]` keeps the shipped binary free of asset-generation code.
- **Clean demo stripping:** Guarding starter subcommands such as `stats` cleanly with `hello-agentic:demo` markers ensures downstream projects stripping the sample leave a compiling, `clippy::pedantic`-clean skeleton ready for real subcommands.

### 2. Unix Pipeline and Terminal Etiquette

Every starter binary enforces predictable standard-stream semantics directly with the Rust standard library:

- **Graceful broken-pipe exits:** Instead of calling `println!`, command output locks `std::io::stdout().lock()` and writes with `writeln!`, while `main()` inspects any error chain for `std::io::ErrorKind::BrokenPipe` and exits with status `0`. Piping output into `head` or closing a pager mid-stream terminates cleanly without Rust panic traces.
- **TTY-aware logging and `NO_COLOR`:** Logging initializes [`tracing-subscriber`](https://docs.rs/tracing-subscriber/latest/tracing_subscriber/) on `stderr` with `.with_ansi(std::io::stderr().is_terminal() && std::env::var_os("NO_COLOR").is_none_or(|v| v.is_empty()))`. Interactive terminals show readable styling; CI logs, redirected files, and [`NO_COLOR`](https://no-color.org/) sessions emit clean plain text.
- **Validated filter directives and patched diagnostics:** `EnvFilter::try_from_default_env()` and `EnvFilter::try_new(&cli.log_level)` fail loudly with a clear context message whenever `RUST_LOG` or `--log-level` contains a typo, while requiring `tracing-subscriber >= 0.3.20` protects against terminal ANSI escape injection ([`RUSTSEC-2025-0055`](https://rustsec.org/advisories/RUSTSEC-2025-0055.html)).

### 3. Portable Releases with `cargo-dist` and `cargo-zigbuild`

Standalone [`dist-workspace.toml`](https://axodotdev.github.io/cargo-dist/book/index.html) separates distribution settings from `Cargo.toml` while preserving zero-secret GitHub Releases:

- **Older Linux `glibc` floors plus static `musl`:** Using `[dist.min-glibc-version]` (`"*" = "2.17"`, `aarch64-unknown-linux-gnu = "2.28"`) paired with [`cargo-zigbuild`](https://github.com/rust-cross/cargo-zigbuild) and pinned `zig` prevents binaries compiled on current Ubuntu runners from tying themselves to bleeding-edge host symbols, while `x86_64-unknown-linux-musl` and `aarch64-unknown-linux-musl` provide zero-dependency static executables for minimal containers.
- **Native macOS and Windows ARM64 coverage:** The release matrix pairs Linux targets with Apple Silicon (`aarch64-apple-darwin`), Intel macOS (`x86_64-apple-darwin`), Windows x64 (`x86_64-pc-windows-msvc`), and native Windows ARM64 (`aarch64-pc-windows-msvc` on `windows-11-arm`). Under zero-SaaS [`bullfrog`](../workflows/workflow-architecture-and-security.md) egress rules, Linux release jobs allowlist only the additional `ziglang.org` download host alongside crates.io, PyPI, GitHub, and Sigstore endpoints.
- **XDG installers and post-matrix `cli-global`:** Setting `install-path = ["$XDG_BIN_HOME/", "$XDG_DATA_HOME/../bin", "~/.local/bin"]` installs binaries cleanly for non-Rust users across Unix and Windows (`%USERPROFILE%\.local\bin`), while both root and crate READMEs show `curl | sh` and PowerShell `irm | iex` snippets. Running `dist build --artifacts=global` in a dedicated `cli-global` job after all eight matrix legs finish guarantees shell/PowerShell installers and `dist-manifest.json` carry complete cross-target metadata and provenance attestations before human release approval (while `github-release` skips per-file `syft` scanning on `dist-manifest.json` so [`cargo-binstall`](https://github.com/cargo-bins/cargo-binstall) and [`axoupdater`](https://github.com/axodotdev/axoupdater) tooling find the manifest intact).

### 4. Host-Generated Assets, Stage Handoff, and Pin Sync

Packaging and continuous integration avoid slow rebuilds and version skew:

- **Host-side asset bundling:** `mise run cli:assets` runs the host `gen_assets` example immediately before `dist build --artifacts=local` so `target/cli-assets/{completions,man}` exist cleanly even when `dist` compiles a foreign target triple. Adding those paths alongside `NOTICE` in `dist-workspace.toml`'s `include` list bundles completions and `<slug>.1` into every platform archive.
- **Zero-rebuild PR Stage 3 to Stage 4 handoff:** Pull-request CI runs `cli:build` once on Linux in Stage 3 (`cli-build`), staging `target/release/<slug>` as artifact `cli-dist`. Stage 4 (`cli-test-e2e`) downloads that binary and sets `CLI_BIN` to test the exact release executable without recompiling ([`ci-pipeline-and-pr-checks.md`](../workflows/ci-pipeline-and-pr-checks.md)).
- **Atomic `cargo-dist` version bumps:** `allow-dirty = ["ci"]` keeps unified, hardened `.github/workflows/release.yml` intact instead of generating a separate `dist.yml`, while a Renovate `custom.regex` rule keeps `cargo-dist-version` in `dist-workspace.toml` aligned with `.config/mise/conf.d/cli.toml` in a single pull request ([`dependency-automation.md`](../workflows/dependency-automation.md)).

## Trade-Offs and Alternatives

| Decision Area | `cli` Block Approach | Alternatives Considered | Rationale and Trade-Off |
| :--- | :--- | :--- | :--- |
| **Dist config location** | Standalone `dist-workspace.toml` | `[workspace.metadata.dist]` inside `Cargo.toml` | Eliminates `cargo-dist` deprecation warnings and keeps Cargo workspace files focused on compilation and lints. |
| **Linux portability** | `cargo-zigbuild` GNU (`2.17`/`2.28`) + `musl` | Host-native `gnu` or pinning older Ubuntu VMs | Reaches broad Linux distributions from pinned current CI runners; requires pinning `zig` and `cargo-zigbuild` on release runners. |
| **Install location** | XDG cascade (`~/.local/bin`) + sh/PowerShell | `CARGO_HOME` or Homebrew taps (`HOMEBREW_TAP_TOKEN`) | Welcomes non-Rust users with zero stored registry secrets; teams with an existing Homebrew tap can add opt-in tap config later. |
| **Completions & man pages** | Host-generated into archive `include` | Runtime `completions` subcommand or `build.rs` exec | Cross-compile safe and keeps `src/main.rs` minimal; `cargo install` source builds skip archive-bundled assets unless exported directly. |
| **Parser & diagnostics** | `clap` derive + `anyhow` + `tracing-subscriber` | `lexopt`/`argh` + `miette`/`color-eyre` | Standard Rust ergonomics, `clap`'s `env` fallback, and automatic help/man/completion support in exchange for moderate compile size over zero-dependency parsers. |
| **CLI integration tests** | `std::process::Command` + `CARGO_BIN_EXE_<slug>` | `assert_cmd` + `predicates` or `snapbox`/`trycmd` | Zero extra dev-dependencies and fast clean compiles while directly testing exit codes, `NO_COLOR`, invalid filters, and `BrokenPipe`. |

> [!WARNING]
> **When to Adapt These Defaults**
> Repositories distributing C-heavy system libraries or macOS notarized bundles should add native SDK steps or Apple signing secrets rather than relying solely on defaults. Conversely, pure `cargo install` developer plugins distributed strictly through crates.io can omit `cargo-dist` release matrices while retaining the `BrokenPipe`, `IsTerminal`, and workspace crate patterns.

## Adopting Externally and Extending Internally

### Adopting Outside `markurtz/hello-agentic`

You can bring the same CLI ergonomics and release workflow to any Rust project:

1. **Separate CLI glue from core logic:** Move shared domain functions into a library crate and reserve `src/main.rs` for `clap` parsing, `IsTerminal` + `NO_COLOR` logging setup, locked `stdout` `writeln!`, and `ErrorKind::BrokenPipe` exit `0`.
2. **Generate completions cleanly in a host example:** Share `src/cli.rs` with an `examples/gen_assets.rs` helper backed by `[dev-dependencies]` (`clap_complete`, `clap_mangen`) so cross-compilation never attempts to run target executables.
3. **Configure `dist-workspace.toml` for portability:** Set `[dist.min-glibc-version]` with `cargo-zigbuild` plus static `musl`, add an XDG `install-path` cascade, and assemble global installers in a dedicated post-matrix job after all platform archives upload.

### Extending Internally in `markurtz/hello-agentic`

When adding flags, subcommands, or extra distribution targets inside generated repositories:

- **Adding commands cleanly:** Keep new subcommand definitions in `crates/cli/src/cli.rs` and command handlers in `crates/cli/src/main.rs`; `mise run cli:assets` automatically picks up new flags and subcommands in generated shell completions and `<slug>.1`.
- **Expanding or trimming dist targets:** Update `targets` in `dist-workspace.toml` alongside `cli_targets` in `includes/ci.jinja` when customizing the generator so `TestCliBlock` parity checks pass across renders.
- **Layering extra channels (`binstall`, Homebrew, `axoupdater`):** Retain `dist-manifest.json` in `cli-global` and GitHub Releases so zero-config [`cargo-binstall`](https://github.com/cargo-bins/cargo-binstall) `GhCrateMeta` and self-updating tooling work seamlessly without breaking default checksums.

## See Also and References

- **Related block and tooling guides:** [The `rust` Block: Workspaces, Policy, and Release Gates](./rust.md) · [Unified Interface: `mise.toml`, Tool Pinning and Verbs](../tooling/mise-and-standard-verbs.md) · [End-to-End Supply-Chain Defense and SLSA](../tooling/supply-chain-defense-in-depth.md)
- **Related workflow guides:** [The Staged CI Pipeline and PR Gate](../workflows/ci-pipeline-and-pr-checks.md) · [Release Engineering and Trusted Publishing](../workflows/release-workflows.md) · [Dependency Automation, Cooldowns and Update Pipelines](../workflows/dependency-automation.md)
- **Reference:** [Blocks Reference](../../reference/blocks.md) · [Verbs Reference](../../reference/verbs.md) · [Configuration Reference](../../reference/configuration.md)
