---
title: "The desktop Block: Tauri 2 and Capabilities"
description: "How desktop applications wrap static web builds in an isolated Tauri 2 Rust shell with explicit capabilities, compile-time CSP, mock IPC testing, and portable five-target releases."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# The `desktop` Block: Tauri 2 and Capabilities

Polyglot repositories often stumble when adding a native desktop wrapper around an existing web frontend: merging a desktop GUI crate into the main Cargo workspace drags Linux `WebKitGTK` development headers into headless backend CI, permissive default IPC permissions expose internal OS commands whenever third-party links open, binaries built on bleeding-edge Linux runners fail on Ubuntu LTS and Debian releases with missing `glibc` symbols, and unsigned Apple Silicon archives trigger macOS "app is damaged" rejections on first launch. The `desktop` block avoids those pitfalls by wrapping the `web` block's static build inside an isolated [Tauri 2](https://v2.tauri.app/start/prerequisites/) workspace with explicit capability manifests, strict CSP, headless mock IPC tests, and reproducible multi-architecture installers.

- **Workspace decoupling without duplicate UI code:** `apps/desktop/src-tauri/` runs as its own standalone Cargo `[workspace]` and `Cargo.lock` wrapping the compiled static export (`out/`) from `apps/web/`, keeping Linux GUI system headers completely out of core `rust:*` checks and test matrices.
- **Explicit capability boundaries over open plugins:** Starter configs disable directory auto-discovery via `app.security.capabilities`, strip unreferenced IPC handlers with `removeUnusedCommands`, lock capabilities to local content, enforce a compile-time CSP covering `ipc: http://ipc.localhost`, and ship zero filesystem or shell plugins by default.
- **Portable five-target installers inside zero-SaaS CI:** Release pipelines cross-build Linux x64 and ARM64 packages on Ubuntu 22.04 LTS baselines, produce universal macOS bundles with ad-hoc Apple Silicon signing, target Windows x64 plus Windows ARM64 NSIS installers, and attach unified provenance attestations and SPDX SBOMs.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Newcomers, contributors, and maintainers seeking a high-level understanding of the `desktop` block, the rationale behind its isolation and security choices, and how to adapt or extend it.
> - **Reference Surface:** `blocks/desktop/`, `apps/desktop/{package.json,README.md,src-tauri/{Cargo.toml,tauri.conf.json,capabilities/default.json,src/{lib,main}.rs}}`, `pnpm-workspace.yaml`, `.config/mise/tasks/desktop/_cargo.sh`, `.env.example`, `includes/ci.jinja`, and `.github/workflows/{ci,release}.yml`.
> - **Standards and Specifications:** Tauri 2 Prerequisites, Capabilities, Permissions, CSP, App Size, Signing, and Testing Guides, plus GitHub Actions runner image policies and OSV security advisories (linked inline below).

## Why Cross-Platform Desktop Wrappers Drift

Bundling a web interface into a native desktop shell exposes four recurring failure seams when configured informally:

1. **System webview header sprawl:** On Debian and Ubuntu, Tauri compiles against `libwebkit2gtk-4.1-dev`, `librsvg2-dev`, `libxdo-dev`, `libssl-dev`, `libayatana-appindicator3-dev`, `file`, and `wget`. Putting `src-tauri/` inside the root Rust workspace forces every `--workspace` lint, test, coverage, and security job to install desktop GUI libraries or maintain exclusion filters across CI workflows.
2. **Over-broad IPC and script surfaces:** Shipping global IPC allowlists or legacy shell-opening helpers has repeatedly led to severe vulnerabilities, including `shell.open` protocol-validation bypasses (`GHSA-c9pr-q8gx-3mgp` / [`CVE-2025-31477`](https://api.osv.dev/v1/vulns/GHSA-c9pr-q8gx-3mgp), Critical), local-URL origin confusion (`GHSA-7gmj-67g7-phm9` / [`CVE-2026-42184`](https://api.osv.dev/v1/vulns/GHSA-7gmj-67g7-phm9)), and historical filesystem scope traversals.
3. **Host `glibc` lock-in and Apple Silicon Gatekeeper rejections:** Linux installers compiled on newer rolling CI images require newer GNU C library symbols that crash immediately on older LTS distributions, while unsigned macOS bundles downloaded from GitHub Releases fail Gatekeeper integrity checks on Apple Silicon unless ad-hoc signed.
4. **Disconnected lockfiles, environment overrides, and platform-only breaks:** Isolated crates quietly skip dependency scanners and `release:stamp` versioning unless wired explicitly, GitHub Pages subpath prefixes in `.env` break root-relative desktop bundles, and Linux-only pull-request CI misses macOS or Windows `cfg` compile regressions until release day.

## Architecture and Lifecycle Overview

Activated inside polyglot repositories (`requires = ["web", "rust"]`, `uses = ["web"]`), the `desktop` block separates frontend static asset compilation, Rust IPC and window packaging, cross-OS verification, and tagged release installers into clean stages:

```mermaid
flowchart LR
    webOut["web out static build with cleared base path"] --> shell["apps desktop src-tauri isolated workspace"]
    shell --> acl["Explicit default capability and compile-time CSP"]
    acl --> ciCheck["Stage 3 desktop-build pyo3 false and OS matrix"]
    acl --> relBuild["release desktop 5-target LTS and universal matrix"]
    relBuild --> ghPub["attest SPDX SBOMs SHA256SUMS and Immutable Release"]
```

Each layer owns a focused responsibility across local development, Dev Containers, pull requests, and tagged releases:

| Layer | Key Files and Tasks | Architectural Responsibility |
| :--- | :--- | :--- |
| **Isolated Crate Profile** | `apps/desktop/src-tauri/{Cargo.toml,build.rs,src/}` | Keeps `src-tauri/` in its own `[workspace]` and `Cargo.lock`, pins `tauri 2.12.7` and `tauri-build 2.7.6`, sets `panic = "abort"` with `rlib`, forbids `unsafe_code`, and enforces `clippy::pedantic`. |
| **Capabilities and CSP** | `tauri.conf.json`, `capabilities/default.json` | Restricts active manifests via `app.security.capabilities: ["default"]`, sets `removeUnusedCommands: true` and `"local": true`, enforces strict CSP, and enables ad-hoc `"signingIdentity": "-"`. |
| **Frontend and Task Glue** | `blocks/desktop/mise.toml.jinja`, `_cargo.sh`, `.env.example`, `pnpm-workspace.yaml` | Clears `WEB_BASE_PATH=` during `desktop:web`, shares `--manifest-path` + conditional `--locked` across `lint`, `test-unit`, and `security`, exposes `DESKTOP_*` switches, and pins `@tauri-apps/cli`. |
| **Testing and Diagnostics** | `src/lib.rs`, `apps/desktop/package.json` | Pairs headless `tauri::test::mock_builder()` unit tests under `[dev-dependencies]` with frontend unit and browser accessibility verification already enforced by the `web` block. |
| **CI, Containers & Releases** | `blocks/desktop/block.toml`, `blocks/desktop/ci/build.yml.jinja`, `includes/ci.jinja`, `release.yml` | Propagates Linux system packages into CI and Dev Containers, skips unused Python `pyo3` setups, runs multi-OS CI on `os`/`full`, and builds five attested installers on releases. |

## Core Design Pillars

### 1. Isolated Cargo Workspace Wrapping a Static Frontend

Rather than adding `apps/desktop/src-tauri` as a member of the root `Cargo.toml`, the desktop crate declares its own empty `[workspace]` and separate `Cargo.lock` (`copier.yml` and `hello-agentic:init` initialize its lockfile, while a shared `_cargo.sh` helper passes `--manifest-path` and conditional `--locked` flags across tasks):

- **Fast headless core Rust CI:** Core library, CLI, WebAssembly, and Python extension crates build, lint, test, and compute coverage on standard Linux runners without installing `libwebkit2gtk-4.1-dev`.
- **Single-source dependency and metadata plumbing:** Adding the explicit lockfile path to `blocks/desktop/mise.toml.jinja` (`desktop:security --locked`), `.config/mise/tasks/release/stamp`, `release:notices`, `blocks/desktop/block.toml` (`cargo@apps/desktop/src-tauri` for Dependabot beside Renovate's `cargo` manager), and `publiccode.yml` OS platform detection prevents an isolated crate from falling through repository-wide checks.
- **Root-relative static web integration:** Because [Tauri Next.js](https://v2.tauri.app/start/frontend/nextjs/) and Astro shells serve bundled `out/` files from the custom protocol root rather than a GitHub Pages `/<repo>/app` subpath, `desktop:web` and `desktop:build` explicitly clear `WEB_BASE_PATH=` so local `.env` deployment variables never break asset loading inside the desktop window.

### 2. Least-Privilege Capabilities, Command Stripping, and Strict CSP

Tauri 2 replaced v1's single global allowlist with compile-time [Capabilities](https://v2.tauri.app/security/capabilities/) and [Permissions](https://v2.tauri.app/security/permissions/). Starter applications follow three defensive boundaries by default:

1. **Explicit activation and dead-code stripping:** By default, Tauri auto-loads every JSON file inside `capabilities/`. Setting `"capabilities": ["default"]` inside `app.security` forces explicit allowlisting (as seen in production projects like `jan`), preventing experimental or stray JSON files from activating silently. Pairing that with `build.removeUnusedCommands: true` (upstream [`tauri-utils` config](https://github.com/tauri-apps/tauri/blob/dev/crates/tauri-utils/src/config.rs)) removes unreferenced IPC handlers during compilation, while `"local": true` confines starter permissions to bundled local assets.
2. **Read-only core permissions and zero risky plugins:** `capabilities/default.json` grants only `core:default`, whose window permissions (`core:window:default` per the [Core Permissions Reference](https://v2.tauri.app/reference/acl/core-permissions/)) expose read-only getters without mutating window commands. Filesystem (`plugin-fs`), subprocess (`plugin-shell`), and updater plugins stay omitted until needed; projects opening external links adopt [`tauri-plugin-opener`](https://v2.tauri.app/plugin/opener/) rather than `shell.open`.
3. **Compile-time CSP and headless mock testing:** `app.security.csp` enables Tauri's compile-time hash/nonce injection ([CSP guide](https://v2.tauri.app/security/csp/)), blocking `object-src 'none'`, restricting origins to `'self'`, and permitting `ipc: http://ipc.localhost` so IPC bridges work identically across WKWebView, WebKitGTK, and WebView2. Meanwhile, adding `tauri` with `features = ["test"]` exclusively under `[dev-dependencies]` enables headless `tauri::test::mock_builder()` IPC verification in `src/lib.rs` with zero binary size or runtime impact.

### 3. Five-Target Portable Releases and Honest Signing Defaults

Shipping installable desktop bundles from GitHub Actions balances binary compatibility, Gatekeeper ergonomics, and release integrity without bundling external updater SaaS platforms:

- **Ubuntu 22.04 LTS Linux baselines:** As documented in Tauri's [AppImage](https://v2.tauri.app/distribute/appimage/) and [Debian](https://v2.tauri.app/distribute/debian/) guides, linking Linux installers against newer runners embeds newer `glibc` symbol versions that fail on LTS desktops. Defining dedicated `linux-lts` (`ubuntu-22.04`) and `linux-lts-arm` (`ubuntu-22.04-arm`) pins in `includes/ci.jinja` alongside `ports.ubuntu.com` in zero-SaaS `bullfrog` allowlists keeps `.deb`, `.rpm`, and `.AppImage` bundles portable across Debian 12+ and Ubuntu 22.04+.
- **Universal macOS with ad-hoc Apple Silicon signing:** On Apple Silicon, unsigned bundles downloaded from browsers are rejected by Gatekeeper as "damaged." Setting `"macOS": {"signingIdentity": "-"}` in `tauri.conf.json` ([macOS Code Signing](https://v2.tauri.app/distribute/sign/macos/)) creates a clean local signature overridden automatically whenever `APPLE_SIGNING_IDENTITY` secrets are supplied, while building `--target universal-apple-darwin` covers both Apple Silicon and Intel Macs from one `macos-26` leg.
- **Native Windows x64 and ARM64 + release optimization:** Dedicated `windows-2025` (`x64`) and `windows-11-arm` (`DESKTOP_BUNDLES=nsis`, avoiding WiX x86 MSI limits on ARM64) legs complete the five-target `ci.desktop_targets` matrix. Setting `panic = "abort"` alongside `codegen-units = 1`, `lto = true`, and `strip = true` shrinks release binaries ([App Size guide](https://v2.tauri.app/concept/size/)), while `release.yml` collects installers from both `release/bundle` and `<triple>/release/bundle` directories to sign provenance attestations and SPDX SBOMs.

### 4. Matrix-Scoped Cross-OS CI and System Library Parity

Running full GUI bundling across every pull request slows feedback dramatically, yet running only Linux builds lets Windows and macOS API regressions slip into release tags:

- **Progressive matrix expansion (`desktop-build`):** Under `ci.yml`'s three-tier `matrix` input, ordinary PRs validate formatting, `clippy::pedantic`, `--locked` `cargo-deny`, unit tests, and `.deb` bundling solely on Linux x64 (passing `pyo3=false` to `ci.rust_setup()` because `src-tauri` never links Python). Labeling `ci:full-os` (`matrix = os`) or triggering nightly / `ci:full` expands that single job across Linux, macOS, and Windows to compile and test platform-specific Rust code before release tags, appending `matrix.os` suffixes to `ci.report_step`.
- **Unified apt dependencies across CI and Dev Containers:** Declaring `file`, `wget`, and the five `WebKitGTK` / tray `-dev` packages in `blocks/desktop/block.toml` (`system`) drives both CI `ci.webview_libs()` and Dev Container `.devcontainer/devcontainer.json` `onCreateCommand` installation automatically.

## Trade-Offs and Alternatives

| Design Area | Chosen Approach | Alternatives Considered | Rationale and Trade-Off |
| :--- | :--- | :--- | :--- |
| **Desktop shell vs. bundled browser** | Tauri 2 (`2.12.7`) on OS native webviews | [Electron](https://github.com/electron/electron/blob/main/docs/tutorial/security.md), Wails, or pure-Rust UI (Slint / Iced / Dioxus / GPUI) | Reuses the `web` block's static React/Astro build with 2–6 MB installers and zero Chromium CVE maintenance (`79` OSV advisories on `npm:electron`); trades away pixel-identical Chromium CSS rendering across OSes. |
| **Crate workspace topology** | Isolated `apps/desktop/src-tauri/` `[workspace]` | Member in root `Cargo.toml` (`default-members` exclusion) | Keeps headless `rust:*` CI free of `libwebkit2gtk-4.1-dev` installs; requires passing `--manifest-path` in `desktop:*` tasks and version stamping. |
| **Release orchestration** | Direct `mise run desktop:build` in `release.yml` | Third-party `tauri-apps/tauri-action` | Preserves unified `actions/attest`, per-asset SPDX 3.0 + release SPDX 2.3 SBOMs, `SHA256SUMS`, and Immutable Release drafting without extra third-party action trust. |
| **WebView prototype and IPC hardening** | Strict CSP + `capabilities: ["default"]` + `removeUnusedCommands` | Enable `freezePrototype: true` and Tauri Isolation Pattern iframe | Strong zero-friction defense when serving locally bundled `apps/web/out` assets; avoids breaking React/Next/Astro hydration polyfills unless untrusted third-party JS runs inside the window. |
| **Test pyramid and E2E scope** | Frontend Playwright/`axe` + Rust `mock_builder()` `[dev-dependencies]` | Scaffolding `@wdio/tauri-service` WebDriver + Xvfb in starter template | Covers web UI + accessibility via `web:test-e2e` and IPC command logic via `cargo test` without Xvfb/WebDriver CI maintenance. |
| **Binary optimization & crate type** | `panic = "abort"`, `lto = true`, `strip = true`, `crate-type = ["rlib"]` | `opt-level = "s"` or `cdylib`/`staticlib` mobile targets | Avoids Cargo Windows `#8519` crate-stem collisions and keeps full runtime compute speed in custom Rust commands. |

> [!WARNING]
> **When to Adapt These Defaults**
> Teams distributing apps that embed untrusted third-party scripts or external remote URLs inside the webview should add `"freezePrototype": true`, narrow `capabilities/default.json` from `"core:default"` to individual `core:{window,app,event}:default` sets, and adopt Tauri's [Isolation Pattern](https://v2.tauri.app/concept/inter-process-communication/isolation/). Commercial releases requiring warning-free macOS Gatekeeper UX, Windows SmartScreen reputation, or self-updating installers (`tauri-plugin-updater`) should wire Apple Developer notarization secrets (`APPLE_*`), Windows Trusted Signing, and `TAURI_SIGNING_PRIVATE_KEY` into `release.yml`. Conversely, teams needing full multi-window native E2E testing across WKWebView and WebView2 can opt into [`@wdio/tauri-service`](https://v2.tauri.app/develop/tests/webdriver/).

## Adopting Externally and Extending Internally

### Adopting Outside `markurtz/hello-agentic`

Any repository pairing a static web export with a desktop shell can apply these practices incrementally:

1. **Decouple `src-tauri/` and sanitize `frontendDist`:** Give `src-tauri/` its own `[workspace]`, `Cargo.lock`, and `cargo-deny` check so library/API Rust builds never depend on Linux WebKitGTK headers, and unset `WEB_BASE_PATH` before compiling the static web bundle for Tauri.
2. **Lock down `tauri.conf.json` and add mock tests:** Explicitly declare `"app": { "security": { "capabilities": ["default"], "csp": "..." } }`, enable `"removeUnusedCommands": true`, add `"local": true` inside `capabilities/default.json`, and write unit tests with `tauri::test::mock_builder()` under `[dev-dependencies]`.
3. **Standardize LTS Linux baselines and ad-hoc macOS signing:** Build Linux `.deb`/`.AppImage` artifacts on Ubuntu 22.04 LTS (updating to 24.04 before 22.04 EOL), set `"signingIdentity": "-"` under `bundle.macOS`, and pass `--bundles nsis` on Windows ARM64 runners.

### Extending Internally in `markurtz/hello-agentic`

When adding custom Rust commands, plugins, or native integrations inside a generated `polyglot` project:

- **Register custom Rust commands explicitly:** Define `#[tauri::command]` functions in `apps/desktop/src-tauri/src/`, register them in `.invoke_handler(tauri::generate_handler![...])`, exercise them cleanly inside `#[cfg(test)]` using `tauri::test::mock_builder()`, and expose scoped permissions when separating multi-window capabilities.
- **Use safe opt-in plugins and catalogs:** Add any npm `@tauri-apps/*` packages through root `pnpm-workspace.yaml`'s strict `catalog:` before referencing `"catalog:"` in `apps/desktop/package.json`, prefer `tauri-plugin-opener` for external URLs/files, and avoid broad filesystem or shell scopes.
- **Replace placeholder icons and keep tests aligned:** Generate production icons with `pnpm exec tauri icon <1024px.png>` inside `apps/desktop/` (covered under `REUSE.toml`), document any added `DESKTOP_*` build switches in `.env.example`, and maintain `tauri::test` coverage alongside `web:test-e2e`.

## See Also and References

- **Related block and tooling guides:** [The `web` Block: Static Frontends, Accessibility, and Budgets](./web.md) · [The `rust` Block: Workspaces, Policy, and Release Gates](./rust.md) · [The `cli` Block: Thin Binaries and Cross-Platform Releases](./cli.md) · [The `node` Block: Workspaces, `pnpm` Catalogs, and Oxc](./node.md) · [Licensing, REUSE 3.3, SPDX and `NOTICE`](../tooling/licensing-reuse-and-notices.md)
- **Related workflow and environment guides:** [The Staged CI Pipeline and PR Gate](../workflows/ci-pipeline-and-pr-checks.md) · [Release Engineering and Trusted Publishing](../workflows/release-workflows.md) · [Local DX: Git Hooks, Editor, Git Hygiene, and Dev Containers](../tooling/git-hooks-editor-and-devcontainer.md)
- **External references:** [Tauri v2 Documentation](https://v2.tauri.app/start/) · [Tauri Upstream Changelog](https://github.com/tauri-apps/tauri/blob/dev/crates/tauri/CHANGELOG.md) · [GitHub Runner Images](https://github.com/actions/runner-images/blob/main/README.md)
