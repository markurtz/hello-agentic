<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T45` — The `desktop` Block: Tauri 2 & Capabilities

- **Task ID:** `T45` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/blocks/desktop.md`
- **Priority / Scope:** `P4` · `Blk`
- **Current Stage:** `Complete` *(Stages A–D complete, including maintainer-applied `C3` protected patch)*
- **Implementor:** `Antigravity`
- **Reviewer / Decision Sign-Off:** `Approved (2026-12-01)`

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

Modern cross-platform desktop tooling converges on wrapping a standard static web UI in an OS-native webview shell rather than shipping a private Chromium + Node.js runtime, isolating the desktop Rust crate from general-purpose workspace builds, and enforcing deny-by-default IPC capability boundaries:

- **OS-native webview shell over bundled Chromium/Node.js:** [Tauri 2](https://v2.tauri.app/start/prerequisites/) pairs a Rust backend with the host operating system's webview—WebView2 on Windows, WKWebView on macOS, and WebKitGTK 4.1 (`libsoup3`) on Linux—via `wry` (`0.57.3`) and `tao` (`0.38.0`). Because the browser engine ships with the OS rather than inside the installer, native platform bundles (`.deb`, `.dmg`, `.msi`) stay small (whereas [AppImages](https://v2.tauri.app/distribute/appimage/) grow from the 2–6 MB range to 70+ MB because they bundle shared libraries), and webview security patching shifts to the OS vendor. The trade-off is webview rendering and CSS differences across WebKitGTK, WKWebView, and Chromium-based WebView2.
- **Deny-by-default Capabilities & Scoped Permissions ACL:** Tauri 2 replaced v1's global `allowlist` in `tauri.conf.json` with granular capability manifests in `src-tauri/capabilities/` ([Capabilities](https://v2.tauri.app/security/capabilities/), [Permissions](https://v2.tauri.app/security/permissions/)). Capabilities map named permissions (or scoped permission objects) to specific `windows` and `webviews`; windows matching multiple capabilities inherit their union. All files under `src-tauri/capabilities/` are auto-enabled *unless* `app.security.capabilities` explicitly lists active capability identifiers in `tauri.conf.json`. The core default set (`core:default`, verified in [`crates/tauri/build.rs`](https://github.com/tauri-apps/tauri/blob/dev/crates/tauri/build.rs) and the [Core Permissions Reference](https://v2.tauri.app/reference/acl/core-permissions/)) enables `core:app:default`, `core:event:default`, `core:image:default`, `core:menu:default`, `core:path:default`, `core:resources:default`, `core:tray:default`, `core:webview:default`, and `core:window:default`—where `core:window:default` grants read-only getters (`inner_size`, `title`, `is_maximized`) while denying mutating setters (`set_title`, `close`, `create`) unless explicitly granted. Production hardening pairs capability manifests with `build.removeUnusedCommands: true` (strips unused core/plugin commands at compile time per [`tauri-utils/src/config.rs`](https://github.com/tauri-apps/tauri/blob/dev/crates/tauri-utils/src/config.rs)), `AppManifest::commands` in `build.rs` for custom Rust command ACLs, `"local": true` / `platforms` bounds, and [`tauri-plugin-opener`](https://v2.tauri.app/plugin/opener/) instead of the superseded `shell.open` API.
- **Defense-in-depth WebView Hardening (CSP, `freezePrototype`, Isolation Pattern):** [Tauri's CSP protection](https://v2.tauri.app/security/csp/) is disabled unless `app.security.csp` is set in `tauri.conf.json`. When configured, Tauri injects compile-time cryptographic hashes for bundled local scripts and nonces for styles and external scripts. Across platforms, `connect-src` requires `ipc: http://ipc.localhost` because macOS/Linux use `ipc:` while Windows/Android map custom protocols through `http://ipc.localhost` (and WebAssembly frontends require `'wasm-unsafe-eval'` in `script-src`). High-risk frontends loading complex third-party JS dependencies can add `app.security.freezePrototype: true` (must be tested with framework polyfills) and the [Isolation Pattern](https://v2.tauri.app/concept/inter-process-communication/isolation/), which routes IPC payloads through a sandboxed iframe with runtime AES-GCM encryption before reaching Rust.
- **Isolated vs. Unified Cargo Workspaces (Linux WebKitGTK Decoupling):** On Debian and Ubuntu, Tauri links against `libwebkit2gtk-4.1-dev`, `build-essential`, `curl`, `wget`, `file`, `libxdo-dev`, `libssl-dev`, `libayatana-appindicator3-dev`, and `librsvg2-dev` ([Prerequisites](https://v2.tauri.app/start/prerequisites/)). Placing `src-tauri/` inside a root Cargo workspace forces every `--workspace` check (`cargo clippy`, `cargo test`, `cargo hack`, `cargo llvm-cov`) to either install WebKitGTK across unrelated Rust CI jobs or exclude the desktop crate via `default-members` and explicit `-p` filters (as `spacedriveapp/spacedrive` does). Isolating `src-tauri/` as its own `[workspace]` with its own `Cargo.lock` keeps core Rust CI free of system webview headers, at the cost of running `rustfmt`, `clippy`, `cargo test`, `cargo deny`, `cargo about`, version stamping, and `NOTICE` generation explicitly with `--manifest-path apps/desktop/src-tauri/Cargo.toml`.
- **Cross-OS Installer Compatibility & Code Signing:**
  - **Linux `glibc` baseline:** Both [AppImage](https://v2.tauri.app/distribute/appimage/) and [Debian](https://v2.tauri.app/distribute/debian/) distribution guides state that building on a newer Linux OS raises the minimum required `glibc` symbol version and breaks binaries on older LTS distros (`GLIBC_X.XX not found`). Tauri explicitly recommends building Linux release bundles on the oldest supported distribution that packages `libwebkit2gtk-4.1-dev` (citing Ubuntu 22.04 and Debian 12). Native ARM64 GitHub-hosted runners (`ubuntu-22.04-arm`, `ubuntu-24.04-arm`) reached general availability in August 2025, avoiding QEMU emulation for ARM AppImages.
  - **macOS signing:** Public macOS distribution requires an Apple Developer ID Application certificate and notarization (`APPLE_CERTIFICATE`, `APPLE_CERTIFICATE_PASSWORD`, `APPLE_SIGNING_IDENTITY`, and App Store Connect API keys per [macOS Code Signing](https://v2.tauri.app/distribute/sign/macos/)). When shipping unsigned community builds, Tauri's [GitHub Pipeline](https://v2.tauri.app/distribute/pipelines/github/) and macOS signing docs explicitly recommend setting an ad-hoc signing identity (`"bundle": { "macOS": { "signingIdentity": "-" } }`) so Apple Silicon devices do not reject downloaded bundles as "damaged" (users still approve launch in macOS Privacy & Security settings).
  - **Windows signing:** Unsigned `.msi` and NSIS `-setup.exe` installers trigger Microsoft SmartScreen warnings and are blocked by Windows 11 Smart App Control ([Windows Code Signing](https://v2.tauri.app/distribute/sign/windows/)). Microsoft removed immediate SmartScreen reputation for EV certificates in 2024, so EV and OV certificates now build SmartScreen reputation identically; Tauri documents Azure Key Vault / Trusted Signing (`artifact-signing-cli`) for automated CI signing.
- **Testing Pyramid for Tauri 2:** Frontend unit tests mock IPC via `@tauri-apps/api/mocks` (`mockIPC`, `clearMocks`, per [Mock Tauri APIs](https://v2.tauri.app/develop/tests/mocking/)); Rust backend unit tests can use `tauri::test::{mock_builder, mock_context, noop_assets}` without launching a window; cross-platform E2E tests use WebdriverIO with `@wdio/tauri-service` (`1.5.1`) and its embedded `tauri-plugin-wdio-webdriver` server (which also supports macOS, where standalone `tauri-driver` lacks a native WKWebView WebDriver, per [WebDriver](https://v2.tauri.app/develop/tests/webdriver/)).

### Current Tool & Standard State and Changes in the Last 12 Months (`2025-11-24` – `2026-11-24`)

| Component | Repo Pin / Status | Current Upstream State (`2026-11-24`) | Key Changes & Deprecations in Last 12 Months |
| :--- | :--- | :--- | :--- |
| **`tauri` crate** | `2.12.5` (`2026-10-21`, `Cargo.toml.jinja` L28) | `2.12.7` (`2026-11-18`, MSRV `1.90`) | Progressed `2.9.4` (`2025-11-30`) -> `2.10.0` (`2026-02-02`) -> `2.11.0` (`2026-04-30`) -> `2.11.1` (`2026-05-06`, fixing `CVE-2026-42184`) -> `2.12.0` (`2026-09-26`, raising MSRV from `1.77.2` to `1.90`, adding `limitNavigationsToAppBoundDomains`, `appDirectoriesOverride`, `core:app:allow-exit`, `Webview::convert_file_src`, `noRedirectionBitmap`) -> `2.12.6`/`2.12.7` (`2026-11-16`/`18`, fixing MIME sniffing in `tauri-utils 2.10.4`, non-main-thread `tracing` deadlock, Linux border touch-drag crash, macOS restart focus theft, Windows multi-drive resources, and Windows frameless screen-reader hit-testing). |
| **`tauri-build` crate** | `2.7.4` (`Cargo.toml.jinja` L25) | `2.7.6` (`2026-11-18`, MSRV `1.90`) | Tracks `tauri 2.12.x` codegen/ACL build schema (`2.7.4` -> `2.7.6`). |
| **`@tauri-apps/cli`** | `2.12.4` (`pnpm-workspace.yaml.jinja` L80) | `2.12.6` (`2026-11-18`) | 6 days old as of `2026-11-24` (1 day short of the repo's 7-day `minimumReleaseAge: 10080` cooldown in `pnpm-workspace.yaml`). |
| **`wry` & `tao`** | Transitive via `Cargo.lock` | `wry 0.57.3` (`2026-11-18`), `tao 0.38.0` (`2026-11-24`) | Underlying WebView (`WebKitGTK 4.1`/`WKWebView`/`WebView2`) and windowing crates; `tao 0.38.0` raised MSRV to `1.92`. |
| **`tauri-plugin-shell` vs `tauri-plugin-opener`** | Neither enabled in starter shell | `shell 2.6.0` (`2026-10-28`); `opener 2.7.3` (`2026-11-10`) | [Shell docs](https://v2.tauri.app/plugin/shell/) now direct `shell.open` users to [`tauri-plugin-opener`](https://v2.tauri.app/plugin/opener/) after Critical `CVE-2025-31477`. |
| **`tauri-driver` & `@wdio/tauri-service`** | Not included in starter shell | `tauri-driver 2.1.0` (`2026-09-26`); `@wdio/tauri-service 1.5.1` (`2026-10-24`) | [Tauri WebDriver docs](https://v2.tauri.app/develop/tests/webdriver/) recommend WebdriverIO's embedded `tauri-plugin-wdio-webdriver` server so E2E tests work across Windows, Linux, and macOS. |
| **GitHub Actions Runner Images** | `ubuntu-26.04`, `macos-26`, `windows-2025` (`includes/ci.jinja` L64) | `ubuntu-22.04`/`24.04`/`26.04` (+ `-arm`), `macos-15`/`26`/`26-intel`, `windows-2025`/`11-arm` | `macos-14` retired on `2026-11-02` ([`runner-images` README](https://github.com/actions/runner-images/blob/main/README.md)); `ubuntu-22.04-arm` and `ubuntu-24.04-arm` became GA in Aug 2025. |

### Authoritative Specifications, Standards & Frameworks

- **[Tauri v2 Prerequisites](https://v2.tauri.app/start/prerequisites/):** Lists exact Linux (`libwebkit2gtk-4.1-dev`, `build-essential`, `curl`, `wget`, `file`, `libxdo-dev`, `libssl-dev`, `libayatana-appindicator3-dev`, `librsvg2-dev`), macOS, and Windows build dependencies.
- **[Tauri v2 Capabilities](https://v2.tauri.app/security/capabilities/) & [Permissions](https://v2.tauri.app/security/permissions/):** Defines `src-tauri/capabilities/` auto-discovery vs. `app.security.capabilities` explicit allowlisting, window/webview capability merging, `platforms` and `remote` scoping, and `AppManifest::commands` in `build.rs`.
- **[Tauri v2 Core Permissions Reference](https://v2.tauri.app/reference/acl/core-permissions/) & [`crates/tauri/build.rs`](https://github.com/tauri-apps/tauri/blob/dev/crates/tauri/build.rs):** Specifies the exact permissions bundled in `core:default` (`core:app:default`, `core:event:default`, `core:image:default`, `core:menu:default`, `core:path:default`, `core:resources:default`, `core:tray:default`, `core:webview:default`, `core:window:default`).
- **[Tauri v2 CSP](https://v2.tauri.app/security/csp/), [Isolation Pattern](https://v2.tauri.app/concept/inter-process-communication/isolation/), & [App Size](https://v2.tauri.app/concept/size/):** Covers compile-time hash/nonce injection, `ipc:` / `http://ipc.localhost` / `'wasm-unsafe-eval'` rules, sandboxed iframe AES-GCM IPC mediation, and `[profile.release]` optimization flags (`codegen-units = 1`, `lto = true`, `opt-level = "s"`, `panic = "abort"`, `strip = true`).
- **[Tauri v2 Distribution & Signing](https://v2.tauri.app/distribute/appimage/) ([Debian](https://v2.tauri.app/distribute/debian/), [macOS](https://v2.tauri.app/distribute/sign/macos/), [Windows](https://v2.tauri.app/distribute/sign/windows/), [GitHub Pipelines](https://v2.tauri.app/distribute/pipelines/github/)):** Mandates Ubuntu 22.04 / Debian 12-era `glibc` baselines for Linux bundles, documents `signingIdentity: "-"` ad-hoc signing for Apple Silicon, and explains EV/OV SmartScreen parity and Windows 11 Smart App Control blocking of unsigned installers.
- **[Tauri v2 Next.js Guide](https://v2.tauri.app/start/frontend/nextjs/), [Mocking](https://v2.tauri.app/develop/tests/mocking/), & [WebDriver](https://v2.tauri.app/develop/tests/webdriver/):** Specifies `output: "export"`, `images: { unoptimized: true }`, `out` as `frontendDist`, `@tauri-apps/api/mocks`, and `@wdio/tauri-service`.
- **[Electron Security Checklist](https://github.com/electron/electron/blob/main/docs/tutorial/security.md) & [Electron Fuses](https://github.com/electron/electron/blob/main/docs/tutorial/fuses.md):** Canonical 20-item hardening guide (`contextIsolation`, `sandbox`, `nodeIntegration: false`, custom protocols, sender validation) and package-time binary fuses (`runAsNode`, etc.).

### Common Production Setups & Trade-Off Patterns

| Approach / Pattern | Strengths | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **Tauri 2 (`2.12.7`) with isolated `src-tauri/` Cargo workspace** *(this repo)* | Reuses the repo's Next.js/Astro static export (`apps/web/out`) with tiny installers; keeps WebKitGTK headers out of core Rust CI/PRs; enforces deny-by-default `capabilities/` + CSP. | Requires separate `--manifest-path` flags in `desktop:*` tasks, separate `Cargo.lock`, separate `cargo-deny`/`cargo-about` checks, and `release:stamp` wiring; OS webviews vary subtly across platforms. | Polyglot repositories with an existing `web` block (`apps/web`) that want a native shell without turning core Rust CI into a Linux GUI build. |
| **Tauri 2 inside a unified root Cargo workspace** | Single `Cargo.lock` and one `cargo-deny`/`cargo-about` pass; trivial `path =` sharing with root Rust crates. | Forces `--workspace` builds on Linux to install `libwebkit2gtk-4.1-dev` everywhere or exclude `src-tauri` via `default-members` (`spacedriveapp/spacedrive`). | Rust-heavy desktop-primary products (`gitbutler`, `clash-verge-rev`, `yaak`) where most workspace crates feed the Tauri binary directly. |
| **Electron (`45.5.0`, `2026-11-24`)** | Bundled Chromium + Node.js eliminates cross-OS webview rendering drift; mature Playwright/DevTools E2E; full Node native module ecosystem; lockable via 20-item checklist + Fuses. | Large installer/runtime footprint and continuous Chromium/V8 CVE response burden (`79` OSV advisories on `npm:electron`). | JS/TS-first desktop apps requiring pixel-identical Chromium rendering and deep Node.js ecosystem access. |
| **Wails (`v2.17.1`, `2026-11-01`)** | Uses OS webview like Tauri with a Go backend; auto-generates TypeScript bindings for Go structs; fast compile times. | Go runtime/GC rather than Rust; smaller plugin and capability ACL ecosystem than Tauri 2. | Teams standardized on Go backends wrapping web frontends. |
| **Pure-Rust UI toolkits: Slint (`1.19.1`), Dioxus (`0.7.10`), Iced (`0.14.0`), GPUI (`0.2.2`)** | No DOM, JS GC, or Linux WebKitGTK dependency; lowest idle memory and deterministic native GPU rendering. | Cannot reuse a Next.js or Astro `apps/web` static build; smaller widget/a11y ecosystems (`GPUI` has custom fork/MSRV demands as in `spacedrive`). | Native-only Rust applications and embedded/GPU tools that do not share a web frontend. |
| **`tauri-apps/tauri-action` vs. direct `tauri build` + repo release pipeline** | Built-in updater JSON manifest generation and automatic GitHub Release uploads. | Splits SLSA build-provenance attestations (`actions/attest`), SPDX 3.0 SBOMs, `SHA256SUMS`, and immutable-release drafting; adds another third-party GitHub Action to pin and trust. | Standalone Tauri repos using `tauri-plugin-updater` without an overarching multi-registry release workflow. |

### Production Practices in Open-Source Repositories

Direct inspection of repository files on GitHub (`2026-11-24`):

1. **[`mountain-loop/yaak`](https://github.com/mountain-loop/yaak/blob/main/Cargo.toml):** Organizes 40+ crates in a unified `edition = "2024"` Cargo workspace while isolating Tauri-free core logic (`crates/*`) from Tauri shell crates (`crates-tauri/*`).
2. **[`gitbutlerapp/gitbutler`](https://github.com/gitbutlerapp/gitbutler/blob/master/crates/gitbutler-tauri/tauri.conf.json):** Uses `version = "0.0.0"` stamped at release in [`crates/gitbutler-tauri/Cargo.toml`](https://github.com/gitbutlerapp/gitbutler/blob/master/crates/gitbutler-tauri/Cargo.toml), pins `tauri = "^2.11.1"`, sets explicit Linux `.deb`/`.rpm` `depends` + AppStream `metainfo.xml`, configures `createUpdaterArtifacts: "v1Compatible"`, and sets `"local": true` in [`capabilities/main.json`](https://github.com/gitbutlerapp/gitbutler/blob/master/crates/gitbutler-tauri/capabilities/main.json).
3. **[`clash-verge-rev/clash-verge-rev`](https://github.com/clash-verge-rev/clash-verge-rev/blob/dev/src-tauri/tauri.conf.json):** Enables `"removeUnusedCommands": true` in `build`, uses `edition = "2024"` with `tauri-build = "2.7.6"` in [`src-tauri/Cargo.toml`](https://github.com/clash-verge-rev/clash-verge-rev/blob/dev/src-tauri/Cargo.toml), adds an optional `perf-harness` feature for `tauri-plugin-wdio-webdriver`, and scopes [`capabilities/desktop.json`](https://github.com/clash-verge-rev/clash-verge-rev/blob/dev/src-tauri/capabilities/desktop.json) to `"platforms": ["macOS", "windows", "linux"]`.
4. **[`hoppscotch/hoppscotch`](https://github.com/hoppscotch/hoppscotch/blob/main/packages/hoppscotch-desktop/src-tauri/Cargo.toml):** Keeps `src-tauri/` isolated inside a `pnpm` monorepo (`packages/hoppscotch-desktop/src-tauri`), documents the `_lib` library-name suffix for Windows Cargo issue `#8519` when mixing `cdylib`/`staticlib`/`rlib` with `[[bin]]`, and pairs explicit `remote.urls` with `$APPCONFIG`/`$APPDATA` `fs:scope` rules in [`capabilities/default.json`](https://github.com/hoppscotch/hoppscotch/blob/main/packages/hoppscotch-desktop/src-tauri/capabilities/default.json).
5. **[`menloresearch/jan`](https://github.com/menloresearch/jan/blob/dev/src-tauri/tauri.conf.json):** Uses an isolated `src-tauri/` manifest, explicitly lists active capability IDs under `app.security.capabilities` (`["default", "log-app-window", "logs-window", "system-monitor-window", "mlx"]`) to disable implicit directory loading, and sets a structured object CSP.
6. **[`cjpais/Handy`](https://github.com/cjpais/Handy/blob/main/src-tauri/tauri.conf.json):** Keeps `src-tauri/` isolated, configures `"signingIdentity": "-"` + `"hardenedRuntime": true` under `bundle.macOS` for Apple Silicon ad-hoc signing, uses `opener:default` rather than `shell:allow-open` in [`capabilities/default.json`](https://github.com/cjpais/Handy/blob/main/src-tauri/capabilities/default.json), and restricts `fs:scope` to `$APPDATA`.
7. **[`spacedriveapp/spacedrive`](https://github.com/spacedriveapp/spacedrive/blob/main/Cargo.toml):** Keeps `apps/tauri/src-tauri` in its root workspace but explicitly excludes it from `default-members` (`# Exclude Tauri from default builds - it requires frontend to be built first`)—demonstrating the exact build-coupling pressure that motivates isolating `src-tauri` in `markurtz/template`.

*(Upstream reference: [`tauri-apps/tauri/examples/api/src-tauri/tauri.conf.json`](https://github.com/tauri-apps/tauri/blob/dev/examples/api/src-tauri/tauri.conf.json) combines `"removeUnusedCommands": true`, `"freezePrototype": true`, the Isolation Pattern, scoped `$APPDATA`/`$RESOURCE` `assetProtocol`, and an off-by-default `automation` feature for `tauri-plugin-automation`.)*

### Failure Modes, Incidents & Empirical Evidence

Verified directly against OSV (`api.osv.dev/v1/vulns/*`, accessed `2026-11-24`):

- **Origin confusion & local-only IPC bypass (`GHSA-7gmj-67g7-phm9` / `CVE-2026-42184`, Moderate, CWE-918, `2026-05-06`):** Affects `tauri` `>= 2.0.0, < 2.11.1`. On Windows and Android, Tauri maps custom schemes (`app://localhost/`) to `http://<scheme>.localhost/`, and `is_local_url()` checked only the first subdomain label—allowing a remote page at `http://app.attacker.com/` to pass the local-origin check and invoke local-only IPC commands. Fixed in `tauri 2.11.1`.
- **Shell `open` protocol-allowlist bypass (`GHSA-c9pr-q8gx-3mgp` / `CVE-2025-31477`, Critical, CVSS 4.0 `AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H`, CWE-20, `2025-04-02`):** Affects `tauri-plugin-shell` and `@tauri-apps/plugin-shell` `< 2.2.1`. Broken validation of default URL protocol restrictions allowed `file://`, `smb://`, or `nfs://` handlers to be invoked for remote code execution. Drove Tauri's migration from `shell.open` to [`tauri-plugin-opener`](https://v2.tauri.app/plugin/opener/).
- **Iframe IPC origin-check bypass (`GHSA-57fm-592m-34r7` / `CVE-2024-35222`, Moderate, CWE-284, `2024-05-23`):** Affects `tauri` `< 1.6.7` and `< 2.0.0-beta.20`. Script execution inside a remote-origin `<iframe>` bypassed parent origin checks to reach IPC endpoints; mitigated in `wry`/Tauri via runtime invoke-key gating.
- **Open-redirect IPC exposure (`GHSA-4wm2-cwcf-wwvp` / `CVE-2023-31134`, Moderate, CWE-601, `2023-05-03`):** Affects `tauri` `< 1.2.5`. Redirecting a window to an external URL exposed Tauri IPC commands to the external origin.
- **Historical filesystem scope bypasses (`GHSA-wmff-grcw-jcfm` / `CVE-2023-34460`, `GHSA-6mv3-wm7j-h4w5` / `CVE-2022-46171`, `GHSA-q9wv-22m9-vhqh` / `CVE-2022-41874`, `GHSA-28m8-9j7v-x499` / `CVE-2022-39215`):** Dotfile, glob, partial-prefix, and symlink traversal bypasses in Tauri v1 filesystem scopes underscore why starter templates should ship zero filesystem/shell plugins and enforce narrow explicit scopes when plugins are added.
- **Electron ongoing browser-CVE surface (`api.osv.dev` query for `npm:electron`, `2026-11-24`):** `79` recorded advisories including `10` published in Sept–Oct 2026 (`CVE-2026-115570`, `CVE-2026-102673`, `CVE-2026-102672`, `CVE-2026-114121`, `CVE-2026-113800`), illustrating the ongoing dependency-update burden when bundling Chromium.

### Verified Primary Sources & General References

| Source / Spec | Type | Version / Date | Accessed | URL | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Tauri v2 Prerequisites | Official Docs | Tauri v2 | `2026-11-24` | `https://v2.tauri.app/start/prerequisites/` | Linux (`libwebkit2gtk-4.1-dev`, `file`, `wget`, etc.), macOS, Windows system dependencies |
| Tauri v2 Capabilities | Official Docs | Tauri v2 | `2026-11-24` | `https://v2.tauri.app/security/capabilities/` | `capabilities/` auto-discovery vs explicit `app.security.capabilities`, window merge semantics, `platforms`, `AppManifest::commands` |
| Tauri v2 Permissions & Core Reference | Official Docs | Tauri v2 | `2026-11-24` | `https://v2.tauri.app/reference/acl/core-permissions/` | Exact breakdown of the 9 permission sets inside `core:default` |
| `tauri` `build.rs` & `CHANGELOG.md` | Upstream Source | `2.12.7` (`2026-11-18`) | `2026-11-24` | `https://github.com/tauri-apps/tauri/blob/dev/crates/tauri/CHANGELOG.md` | 12-month Tauri releases (`2.10`–`2.12.7`), `core:window:default` read-only commands (`build.rs`), `removeUnusedCommands` / `freezePrototype` (`config.rs`) |
| Tauri v2 CSP & Isolation Pattern | Official Docs | Tauri v2 | `2026-11-24` | `https://v2.tauri.app/security/csp/` | Opt-in CSP hash/nonce injection, `ipc: http://ipc.localhost`, `'wasm-unsafe-eval'`, and [Isolation Pattern](https://v2.tauri.app/concept/inter-process-communication/isolation/) |
| Tauri v2 App Size Guide | Official Docs | Tauri v2 | `2026-11-24` | `https://v2.tauri.app/concept/size/` | `[profile.release]` (`codegen-units = 1`, `lto = true`, `opt-level = "s"`, `panic = "abort"`, `strip = true`) |
| Tauri v2 Linux Distribution (`appimage`, `debian`) | Official Docs | Tauri v2 | `2026-11-24` | `https://v2.tauri.app/distribute/appimage/` | Ubuntu 22.04 / Debian 12 `glibc` baseline requirement, 2–6 MB vs 70+ MB AppImage sizing, Aug 2025 `ubuntu-22.04-arm` GA |
| Tauri v2 Code Signing (`macos`, `windows`, `github`) | Official Docs | Updated `2026-05-17` | `2026-11-24` | `https://v2.tauri.app/distribute/sign/macos/` | Apple Developer ID + notarization secrets, `"signingIdentity": "-"` ad-hoc ARM64 rule, EV/OV SmartScreen parity (`windows`), `tauri-action` |
| Tauri v2 Testing (`mocking`, `webdriver`) & `nextjs` | Official Docs | Tauri v2 | `2026-11-24` | `https://v2.tauri.app/develop/tests/webdriver/` | `@wdio/tauri-service` embedded WebDriver, `@tauri-apps/api/mocks`, `output: "export"` Next.js config |
| Tauri v2 Opener & Shell Plugins | Official Docs | Tauri v2 | `2026-11-24` | `https://v2.tauri.app/plugin/opener/` | Replacement of `shell.open` with `tauri-plugin-opener` |
| crates.io & npm Registry Metadata | Package Registries | `2026-11-24` | `2026-11-24` | `https://crates.io/api/v1/crates/tauri` | Exact versions/dates/MSRVs for `tauri`, `tauri-build`, `wry`, `tao`, `slint`, `dioxus`, `iced`, `gpui`, `@tauri-apps/cli`, `electron`, `wails` |
| OSV Advisories (`GHSA-7gmj-67g7-phm9`, `GHSA-c9pr-q8gx-3mgp`, etc.) | Advisory DB | `2022-08` – `2026-10` | `2026-11-24` | `https://api.osv.dev/v1/vulns/GHSA-7gmj-67g7-phm9` | `CVE-2026-42184`, `CVE-2025-31477`, `CVE-2024-35222`, `CVE-2023-31134`, FS scope CVEs, and `npm:electron` (`79` advisories) |
| Electron Security Checklist & Fuses | Official Docs | `electron@45.5.0` | `2026-11-24` | `https://github.com/electron/electron/blob/main/docs/tutorial/security.md` | 20-item Electron hardening checklist and package-time fuses (`fuses.md`) |
| GitHub Actions `runner-images` | Official Spec | `2026-11-24` | `2026-11-24` | `https://github.com/actions/runner-images/blob/main/README.md` | Available Ubuntu (`22.04`/`24.04`/`26.04`), macOS (`15`/`26`, `macos-14` retired `2026-11-02`), and Windows (`2022`/`2025`/`11-arm`) labels |
| OSS Tauri v2 Repo Audits (7 repos + Tauri `examples/api`) | Repo Source | `2026-11-24` | `2026-11-24` | `https://github.com/gitbutlerapp/gitbutler/blob/master/crates/gitbutler-tauri/tauri.conf.json` | Real-world patterns in `yaak`, `gitbutler`, `clash-verge-rev`, `hoppscotch`, `jan`, `Handy`, `spacedrive`, and `tauri/examples/api` |

### PRD Task Row Fact-Check

Comparing [the PRD task roster row for `T45`](../docs-deep-dives-prd.md) against the audited codebase and primary sources:

- **Primary Pillars & Standards:** Accurate—the isolated `src-tauri/` Cargo workspace (avoiding WebKitGTK in core Rust CI), least-privilege `capabilities/`, and cross-OS installers all match the implementation and primary evidence.
- **Key Sources & Blocks omission:** `T45`'s row lists only `blocks/desktop/`, `apps/desktop/{package.json,src-tauri/{Cargo.toml,tauri.conf.json,capabilities/,src/}}`, and `.mise/tasks/desktop/`. It omits `.mise/tasks/desktop/_cargo.sh` (note that `.mise/tasks/desktop/` holds *only* that sourced helper while all `desktop:*` tasks live inline in `blocks/desktop/mise.toml.jinja`), `blocks/desktop/ci/build.yml.jinja`, `includes/ci.jinja`, `template/.github/workflows/release.yml.jinja`, `template/.mise/tasks/release/{stamp,notices,build}.jinja`, `template/.mise/tasks/repo/{gen,_metadata,_readme}.py.jinja`, `template/.mise/tasks/template/init.jinja`, `template/.agents/skills/.../desktop/SKILL.md.jinja`, `template/{pnpm-workspace.yaml,REUSE.toml,ACCESSIBILITY.md}.jinja`, `src/template_tools/{adopt,matrix}.py`, and `tests/integration/test_render_structure.py`.

### Unverified Leads

The following leads could not be verified from primary sources in this session and are **not** used in Stage A claims or Stage B recommendations:

- `https://api.github.com/repos/tauri-apps/tauri/releases?per_page=3` returned HTTP `403` (unauthenticated GitHub REST API rate limit); release versions and dates were verified directly from `crates.io/api/v1/crates/tauri`, `registry.npmjs.org/@tauri-apps/cli`, and `crates/tauri/CHANGELOG.md` instead.
- Secondary web comparison articles (`desishub.com`, `medium.com`, `dev.to`, `soarstarter.com`, `dawloom.com`, `rustify.rs`) reported generic idle RAM (`30–100 MB` vs `100–180 MB`) and cold-start timings without reproducible primary benchmark harnesses; numeric RAM/startup figures from those articles are omitted.
- `CVE-2026-95626` appeared in a search snippet referencing `sentinelone.com`, but returned no record in `api.osv.dev` for `tauri`, `wry`, or official Tauri plugins and could not be traced to a primary advisory; excluded.

---

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts

*(Initial audit `2026-11-24`; live-disk re-verified `2026-11-27` and `2026-11-30` after `T01`–`T42` completed and CI/CD workflows were simplified.)*

- `blocks/desktop/{block.toml,mise.toml.jinja,tools.toml.jinja,ci/build.yml.jinja}`
- `template/{% if enabled_blocks | select('in', ['api', 'desktop']) | list %}apps{% endif %}/{% if 'desktop' in enabled_blocks %}desktop{% endif %}/{README.md.jinja,package.json.jinja,src-tauri/{Cargo.toml.jinja,build.rs.jinja,tauri.conf.json.jinja,capabilities/default.json.jinja,src/{lib.rs,main.rs}.jinja,icons/*.{png,icns,ico}}}`
- `template/.agents/skills/{% if 'desktop' in enabled_blocks %}desktop{% endif %}/SKILL.md.jinja`
- `template/.config/mise/conf.d/{% if 'desktop' in enabled_blocks %}desktop.toml{% endif %}.jinja`
- `template/.config/mise/tasks/{% if 'desktop' in enabled_blocks %}desktop{% endif %}/_cargo.sh.jinja`
- `includes/ci.jinja` and `template/.github/workflows/{ci,release,security,weekly,agents-verify}.yml.jinja`
- `template/.config/mise/tasks/release/{build,notices,stamp}.jinja`, `template/.config/mise/tasks/repo/{gen,_metadata,_readme}.py.jinja`, and `template/.config/mise/tasks/template/init.jinja`
- `template/{Cargo.toml,pnpm-workspace.yaml,REUSE.toml,rust-toolchain.toml,ACCESSIBILITY.md,DEVELOPING.md,.env.example}.jinja`, `template/.config/{deny.toml,mise/config.toml}.jinja`, and `template/.devcontainer/devcontainer.json.jinja`
- `template/{% if 'web' in enabled_blocks %}{{ block_folders['web'] }}{% endif %}/{next.config.ts,astro.config.mjs}.jinja`
- `blocks/{core/gitignore,rust/mise.toml,rust/tools.toml,node/mise.toml,node/ci/quality.yml,web/mise.toml}.jinja`
- `docs/concepts/blocks/{web,cli}.md` and `docs/concepts/workflows/{release-workflows,ci-pipeline-and-pr-checks}.md`
- `copier.yml`, `extensions/{blocks,versions}.py`, `src/template_tools/{adopt,matrix}.py`
- `tests/integration/test_render_structure.py` (`TestDesktopBlock` L2446–L2510), `tests/renders/test_render_verbs.py`, and `tests/snapshots/polyglot/**`

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup (`2026-11-30`) | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Cargo workspace isolation & licensing (`T23` aligned)** | Isolate `src-tauri/` when core Rust crates have non-GUI CI jobs that should not install WebKitGTK (`v2.tauri.app/start/prerequisites/`); cover `src-tauri` in third-party license notices and Dependabot. | `blocks/desktop/block.toml` L12–L14 (`ecosystems = ["cargo@src-tauri"]`); `Cargo.toml.jinja` L37 (`[workspace]`); `desktop/_cargo.sh.jinja` L13–L16 passes `--manifest-path` + `--locked` if `Cargo.lock` exists; `release/stamp` L36–L50 & `release/notices` L49–L56 cover `src-tauri` (`## Rust (desktop app)`); **`T23` removed `notice()`/`lock_components()` from `_metadata.py.jinja`**. | `desktop:security` (`blocks/desktop/mise.toml.jinja` L68–L80) omits `--locked`; `cargo@src-tauri` causes `gen.jinja` L557 Dependabot config to emit `/src-tauri` instead of `/apps/desktop/src-tauri` (`C3`); `_metadata.py.jinja` L419–L421 still emits `publiccode` `platforms: ["web"]`. | `NOTICE` stays minimal per `T23`, while fixing `block.toml` + `publiccode()` aligns Dependabot and metadata (`G3`, `G5`, `C3`). |
| **Capabilities & ACL hardening** | Deny-by-default `capabilities/` with explicit `app.security.capabilities` allowlist (`jan`), `build.removeUnusedCommands: true` (`clash-verge-rev`, `tauri/examples/api`), `local: true`, and zero `shell.open`. | `capabilities/default.json.jinja` L5–L11 grants `["core:default"]` to `["main"]`; `tauri.conf.json.jinja` L10–L25 leaves `app.security.capabilities` unset (directory auto-discovery) and omits `removeUnusedCommands`; no `shell`/`fs`/`updater` plugins enabled. | Implicit capability auto-discovery and unused core commands remain compiled in; no `"local": true` marker. | Adding explicit `"capabilities": ["default"]`, `"local": true`, and `"removeUnusedCommands": true` tightens the attack surface (`G4`, `D2.1`, `D2.2`). |
| **WebView CSP & prototype hardening** | Strict compile-time CSP covering `ipc: http://ipc.localhost` (`v2.tauri.app/security/csp/`); optional `freezePrototype` / Isolation Pattern for untrusted third-party JS. | `tauri.conf.json.jinja` L18 sets `"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self' ipc: http://ipc.localhost; object-src 'none'; base-uri 'self'; form-action 'self'"`; `freezePrototype` and Isolation Pattern are off. | None on CSP (clean and strict); intentional omission of Isolation Pattern & `freezePrototype` (`G9`, `D2.2`). | Starter shell loads only local `apps/web/out` static assets; `'unsafe-inline'` style-src matches Next.js/Astro and Tauri's own API example. |
| **Web frontend integration** | Static export (`output: "export"` in Next.js, static in Astro) pointed at `frontendDist`, clearing base path overrides (`v2.tauri.app/start/frontend/nextjs/`). | `tauri.conf.json.jinja` L11–L14 points `frontendDist` at `(block_folders['web'] ~ '/out') \| relpath("apps/desktop/src-tauri")`, `beforeBuildCommand: "mise run --quiet --skip-deps desktop:web"`, `beforeDevCommand: "mise run web:serve"`; `blocks/desktop/mise.toml.jinja` L65–L66 waits for `web:types` and runs `web:build` if `out/index.html` is missing. | `desktop:web` (`L66`) does not clear `WEB_BASE_PATH=` (if set in `.env`, Next/Astro prefixes assets with `/<repo>/app` and breaks Tauri's `/` root). | Clearing `WEB_BASE_PATH=` inside `desktop:web` prevents local `.env` state from breaking desktop builds (`G5`, `D3.2`). |
| **Linux `glibc` release compatibility & 5-target matrix (`CI/CD` refactor)** | Build Linux `.deb`/`.AppImage` on LTS Ubuntu (`22.04` for Debian 12+ portability); keep `release.yml` concise using `includes/ci.jinja` target tables and `bullfrog` egress allowlists. | `includes/ci.jinja` L66 & `release.yml.jinja` L277 build `release | desktop` on `ubuntu-26.04`, `macos-26`, `windows-2025` (with `pinned["windows-arm"]` already defined for CLI/wheels); `desktop_endpoints` L111 omits `"ports.ubuntu.com"` needed by `ubuntu-22.04-arm`; `release.yml` L295 scans `target/release/bundle` only (missing `--target` paths). | `ubuntu-26.04` risks `GLIBC` errors (`G1`, `D1.1=A`); expanding to the chosen 5-target matrix (`D1.3=D`) needs `ci.desktop_targets`, `ports.ubuntu.com`, NSIS-only `windows-11-arm`, and `target/*/release/bundle/*` collection (`C1`). | Keeps `release.yml` concise like `wheel_targets`/`cli_targets` while eliminating hidden ARM Ubuntu / ARM Windows / `--target` release failures (`G1`, `G9`, `C1`). |
| **macOS & Windows unsigned UX** | Ad-hoc `"signingIdentity": "-"` for unsigned Apple Silicon bundles (`v2.tauri.app/distribute/sign/macos/`, `Handy`); accurate Gatekeeper/SmartScreen notes. | `tauri.conf.json.jinja` L20–L25 omits `bundle.macOS.signingIdentity`; `apps/desktop/README.md.jinja` L20 tells macOS users to "right-click, Open" (removed in macOS Sequoia/26). | Moderate: Apple Silicon `.dmg` downloads can fail Gatekeeper as "damaged", and README gives stale macOS guidance. | Adding `"macOS": {"signingIdentity": "-"}` and updating README L20 fixes unsigned Apple Silicon launches at zero cost (`G2`, `D1.2=A`). |
| **Release packaging, profile & metadata** | `[profile.release]` optimization (`v2.tauri.app/concept/size/`), SBOM/provenance/SHA256SUMS, `REUSE.toml`, and accurate `publiccode.yml`. | `Cargo.toml.jinja` L39–L42 has `codegen-units = 1`, `lto = true`, `strip = true` (omits `panic = "abort"`); `REUSE.toml.jinja` covers `icons/**`; `release.yml.jinja` emits SPDX 3.0/2.3 SBOMs & attestations; `repo/_metadata.py.jinja` L460 sets `standalone/desktop` but L419 sets `platforms: ["web"]`. | Missing `panic = "abort"` and `publiccode.yml` `platforms` mismatch (no `NOTICE` gap remains after `T23`). | Fixing `publiccode()` and adding `panic = "abort"` keeps metadata and release binaries aligned (`G3`, `G7`, `C3`, `D3.3=A`). |
| **Tauri & CLI version currency** | Track latest `2.12.x` patch fixes (`CVE-2026-42184` patched since `2.11.1`; `2.12.7` fixes MIME sniffing and accessibility). | `Cargo.toml.jinja` L25, L28 pins `tauri-build = "2.7.4"`, `tauri = "2.12.5"`; `pnpm-workspace.yaml.jinja` L87 pins `@tauri-apps/cli: 2.12.4`; strict catalog + 7-day cooldown enforced in `pnpm-workspace.yaml.jinja` L94–L102. | 2 patch releases behind `2.12.7`/`2.7.6`/`2.12.6` (`2.12.6` released `2026-11-18`, now 12 days old on `2026-11-30`). | Bumping now picks up MIME, deadlock, and Windows a11y fixes while staying inside strict 7-day supply-chain rules (`G6`, `D3.4=A`). |
| **CI, Dev Container, IPC tests & DX** | Concise CI aligned with `ci.yml`'s `matrix: pr \| os \| full` and `ci.report_step`, Dev Container parity, headless IPC test example, accurate docs & `.env.example`. | `desktop-build` (`blocks/desktop/ci/build.yml.jinja`) runs Linux-only, builds an unused `pyo3` `.venv`, and calls `ci.report_step("build", "desktop-build")` without matrix suffix; Dev Container (`ubuntu-26.04`) already installs `block(b).system` (`S4`); `block.toml` omits `file`/`wget`; `README.md.jinja` L14 misdescribes `desktop:lint`; no `env.example.jinja`; `src/lib.rs.jinja` lacks `mock_builder()` test. | Multi-OS CI matrix expansion must pass `matrix.os` to `report_step` (`C2`); `mock_builder()` belongs in `[dev-dependencies]` (`C4`); `block.toml`/`mise.toml`/`README`/`env.example` hygiene (`G5`). | Aligns cleanly with zero-SaaS `bullfrog` + staged CI summaries while giving starters a working headless IPC test (`G5`, `G8`, `G9`, `C2`, `C4`). |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

The ideal `desktop` block wraps the `web` block's static `out/` export inside an isolated Tauri 2 Cargo workspace (`apps/desktop/src-tauri/`) with explicit compile-time capabilities, strict CSP, `T23`/`T26`-aligned metadata and Dependabot wiring, and a concise declarative 5-target release matrix running under zero-SaaS `bullfrog` isolation—all without introducing Linux WebKitGTK headers into core Rust CI.

- **Isolated Cargo workspace with `T23`/`T26`/Dependabot parity:** Keep `apps/desktop/src-tauri/` as its own `[workspace]` and `Cargo.lock` so headless `rust:*` jobs never install Linux webview libraries ([Tauri Prerequisites](https://v2.tauri.app/start/prerequisites/)). Honor `T23` by keeping `NOTICE` minimal and relying on `release:notices` for `THIRD_PARTY_LICENSES.txt`, while fixing `publiccode()` OS `platforms` (`_metadata.py.jinja`) and `ecosystems = ["cargo@apps/desktop/src-tauri"]` (`block.toml`) for Dependabot (`C3`).
- **Explicit deny-by-default capabilities and dead-command stripping:** List `"capabilities": ["default"]` under `app.security` to disable implicit `capabilities/` auto-discovery ([Capabilities](https://v2.tauri.app/security/capabilities/)), set `"removeUnusedCommands": true` ([`config.rs`](https://github.com/tauri-apps/tauri/blob/dev/crates/tauri-utils/src/config.rs)), declare `"local": true`, and ship zero filesystem/shell plugins by default (`D2.1=A`, `D2.2=A`).
- **Strict compile-time CSP and root-relative static web builds:** Retain the strict `ipc: http://ipc.localhost` + `object-src 'none'` CSP ([CSP](https://v2.tauri.app/security/csp/)) and force `WEB_BASE_PATH=` when `desktop:web` triggers `web:build` ([Next.js Guide](https://v2.tauri.app/start/frontend/nextjs/)) so GitHub Pages subpaths in `.env` never break Tauri's `/` asset root (`D3.2=A`).
- **Portable 5-target release matrix compatible with `bullfrog` & `--target`:** Declare `ci.desktop_targets` in `includes/ci.jinja` covering Ubuntu `22.04` x64, `22.04-arm` ARM64 (adding `"ports.ubuntu.com"` to `desktop_endpoints` for `bullfrog`), `macos-26` (`--target universal-apple-darwin` + `"signingIdentity": "-"`), `windows-2025`, and `windows-11-arm` (`DESKTOP_BUNDLES=nsis`), collecting bundles from `target` regardless of `<triple>/` nesting (`D1.1=A`, `D1.2=A`, `D1.3=D`, `C1`).
- **Lean release profile, `mock_builder()` `[dev-dependencies]`, and `2.12.7` pins:** Add `panic = "abort"` to `[profile.release]` ([App Size](https://v2.tauri.app/concept/size/)) keeping `rlib`, add `tauri` `features = ["test"]` in `[dev-dependencies]` with a `tauri::test::mock_builder()` unit test in `src/lib.rs` (`D4.2=B`, `C4`), and bump to `tauri 2.12.7` / `tauri-build 2.7.6` / `@tauri-apps/cli 2.12.6` (12 days old on `2026-11-30`, `D3.3=A`, `D3.4=A`).
- **Concise staged CI aligned with `matrix: pr | os | full` and newcomer Stage D framing:** Use one clean `desktop-build` job (`pyo3=false`, matrix expanding on `os`/`full`, `report_step` suffixed with `matrix.os`, `.deb` built on Linux x64, `C2`), inherit `+file +wget` into Dev Containers automatically via `block.toml`, sync workflow concept docs (`release-workflows.md`, `ci-pipeline-and-pr-checks.md`), and write `docs/concepts/blocks/desktop.md` as a newcomer-friendly architectural overview and rationale (`C4`).

#### 2. Directory & File Structure: Current vs. Ideal

Conditional scope: `desktop` is a `Blk` (`polyglot`-only) block requiring `web` and `rust` (`size == 'polyglot'`, supported under `primary = python`, `rust`, or `web`; when `primary == 'web'`, `block_folders['web']` resolves to `.` and `frontendDist` resolves to `../../../out`).

**Current Repo Setup (`2026-11-30`):**

```text
markurtz/template/
├── blocks/desktop/
│   ├── block.toml                         # system omits file, wget; ecosystems="cargo@src-tauri" [change - G5, C3]
│   ├── mise.toml.jinja                    # desktop:security lacks --locked; desktop:web keeps WEB_BASE_PATH; no --target [change - G5, C1]
│   ├── tools.toml.jinja                   # [keep] empty [tools]; CLI via pnpm catalog
│   └── ci/build.yml.jinja                 # rust_setup creates pyo3 venv; Linux-only; un-suffixed report_step [change - G8, C2]
├── includes/ci.jinja                      # ubuntu-26.04 pinned; missing ports.ubuntu.com; no desktop_targets; pyo3 on [change - G1, C1, C2]
├── template/
│   ├── .agents/skills/.../desktop/SKILL.md.jinja          # [keep]
│   ├── .config/mise/conf.d/.../desktop.toml.jinja         # [keep] seed-once
│   ├── .devcontainer/devcontainer.json.jinja              # [resolved] ubuntu-26.04 + installs block(b).system via onCreateCommand
│   ├── .github/workflows/release.yml.jinja                # 3-OS matrix; target/release/bundle fixed path [change - G1, C1, C2]
│   ├── .config/mise/tasks/.../desktop/_cargo.sh.jinja     # [keep] --manifest-path + conditional --locked
│   ├── .config/mise/tasks/release/{build,notices,stamp}.jinja    # [keep] release:notices covers src-tauri; release:stamp versions it
│   ├── .config/mise/tasks/repo/_metadata.py.jinja         # T23 dropped NOTICE; publiccode platforms=["web"] [change - G3, C3]
│   ├── .config/mise/tasks/repo/gen.jinja                  # L469 has stale NOTICE comment; L557 exposes cargo@src-tauri bug [check - C3]
│   ├── pnpm-workspace.yaml.jinja                          # @tauri-apps/cli: 2.12.4 [change - G6, D3.4]
│   ├── REUSE.toml.jinja                                   # [keep] covers apps/desktop/src-tauri/icons/**
│   └── apps/desktop/                                      # (conditional on 'api' or 'desktop' in enabled_blocks / 'desktop')
│       ├── README.md.jinja                                # stale desktop:lint, apt list, macOS right-click note [change - G2, G5]
│       ├── package.json.jinja                             # [keep] @tauri-apps/cli via catalog:
│       └── src-tauri/
│           ├── Cargo.toml.jinja                           # 2.12.5/2.7.4, no panic=abort, no dev-dep tauri test [change - G6, G7, C4]
│           ├── build.rs.jinja                             # [keep]
│           ├── tauri.conf.json.jinja                      # auto-caps, no removeUnusedCommands, no "-" signing [change - G2, G4]
│           ├── capabilities/default.json.jinja            # core:default, omits local: true [change - G4, D2.1]
│           ├── src/{lib.rs,main.rs}.jinja                 # title() test only; add mock_builder() [change - C4]
│           └── icons/*.{png,icns,ico}                     # [keep]
├── docs/concepts/workflows/{release-workflows,ci-pipeline-and-pr-checks}.md  # brief desktop mentions [sync - C4]
└── tests/{integration/test_render_structure.py,snapshots/polyglot/**}       # TestDesktopBlock L2446-2510 [change - C1-C4]
```

**Ideal Target Setup (`2026-11-30` Aligned):**

```text
markurtz/template/
├── blocks/desktop/
│   ├── block.toml                         # [change - G5, C3] +file, +wget; ecosystems=["cargo@apps/desktop/src-tauri"]
│   ├── env.example.jinja                  # [add - G5] documents DESKTOP_BUNDLES, DESKTOP_BUILD (+DESKTOP_TARGET if C1)
│   ├── mise.toml.jinja                    # [change - G5, C1] security --locked; WEB_BASE_PATH=; --target support
│   ├── tools.toml.jinja                   # [keep]
│   └── ci/build.yml.jinja                 # [change - C2] pyo3=false; matrix on os/full; report_step with matrix.os suffix
├── includes/ci.jinja                      # [change - C1, C2] linux-lts, +ports.ubuntu.com, desktop_targets, pyo3 flag
├── template/
│   ├── .agents/skills/.../desktop/SKILL.md.jinja          # [keep]
│   ├── .config/mise/conf.d/.../desktop.toml.jinja         # [keep] seed-once
│   ├── .devcontainer/devcontainer.json.jinja              # [resolved] auto-installs file/wget once added to block.toml system
│   ├── .github/workflows/release.yml.jinja                # [change - C1, C2] ci.desktop_targets loop + target/*/bundle collect + pyo3=false
│   ├── .config/mise/tasks/.../desktop/_cargo.sh.jinja     # [keep]
│   ├── .config/mise/tasks/release/{build,notices,stamp}.jinja    # [keep]
│   ├── .config/mise/tasks/repo/_metadata.py.jinja         # [change - C3] publiccode platforms adds linux/mac/windows (keep T23 NOTICE)
│   ├── .config/mise/tasks/repo/gen.jinja                  # [change - C3] update stale NOTICE comment
│   ├── pnpm-workspace.yaml.jinja                          # [change - G6] @tauri-apps/cli: 2.12.6
│   ├── REUSE.toml.jinja                                   # [keep]
│   └── apps/desktop/
│       ├── README.md.jinja                                # [change - G2, G5] accurate verbs, apt list, Privacy & Security guidance
│       ├── package.json.jinja                             # [keep]
│       └── src-tauri/
│           ├── Cargo.toml.jinja                           # [change - G6, G7, C4] 2.12.7/2.7.6, panic="abort", dev-dep tauri test feature
│           ├── build.rs.jinja                             # [keep]
│           ├── tauri.conf.json.jinja                      # [change - G2, G4] removeUnusedCommands, capabilities:["default"], macOS signingIdentity:"-"
│           ├── capabilities/default.json.jinja            # [change - G4] adds local: true; keep core:default
│           ├── src/{lib.rs,main.rs}.jinja                 # [change - C4] add mock_builder() unit test
│           └── icons/*.{png,icns,ico}                     # [keep]
├── docs/concepts/
│   ├── blocks/desktop.md                                  # [add - C4] high-level newcomer overview & rationale (matching web.md/cli.md)
│   └── workflows/{release-workflows,ci-pipeline-and-pr-checks}.md  # [sync - C4] align desktop runner & target descriptions
└── tests/{integration/test_render_structure.py,snapshots/polyglot/**}  # [change - C1-C4] updated assertions + refreshed snapshots
```

#### 3. Architecture & Execution Flows: Current vs. Ideal

**Flow 1 — Local Dev, Single-Matrix CI Checks, Metadata & Dependabot (`F1`):**

*Current (As-Is `2026-11-30`):*

```mermaid
flowchart LR
    webSrc["apps web source"] --> webBuild["desktop web inherits WEB_BASE_PATH"]
    webBuild --> tauriChecks["desktop lint test and unlocked security"]
    tauriChecks --> ciJob["CI desktop-build Linux only with pyo3 venv"]
    srcLock["src-tauri Cargo.lock"] --> relNotices["T23 release notices THIRD_PARTY_LICENSES"]
    repoSrc["repo gen and _metadata"] --> metaGap["publiccode web only and Dependabot /src-tauri"]
```

*Ideal (Target `2026-11-30`):*

```mermaid
flowchart LR
    webSrc["apps web source"] --> webBuild["desktop web clears WEB_BASE_PATH and builds out"]
    webBuild --> tauriChecks["desktop lint mock_builder test and locked security"]
    tauriChecks --> ciJob["CI desktop-build pyo3 false and os full matrix with report suffix"]
    srcLock["src-tauri Cargo.lock"] --> relNotices["T23 release notices THIRD_PARTY_LICENSES"]
    repoSrc["repo gen and _metadata"] --> metaOk["publiccode OS platforms and Dependabot apps desktop src-tauri"]
```

**Flow 2 — Security Boundary, `bullfrog` Egress & 5-Target Release Flow (`F2`):**

*Current (As-Is `2026-11-30`):*

```mermaid
flowchart LR
    staticOut["apps web out static assets"] --> tauriCfg["tauri conf auto capabilities all cmds unsigned macOS"]
    tauriCfg --> relStamp["release stamp writes tag version into src-tauri"]
    relStamp --> relMatrix["release desktop 3 OSes ubuntu-26.04 target release bundle"]
    relMatrix --> riskOut["New glibc Linux bundles and unsigned ARM64 dmg"]
    riskOut --> ghRel["approve attest SPDX SBOMs SHA256SUMS and Immutable Release"]
```

*Ideal (Target `2026-11-30` Aligned per `D1.3=D` + `C1`):*

```mermaid
flowchart LR
    staticOut["apps web out static assets"] --> tauriCfg["tauri conf explicit default removeUnusedCommands ad-hoc macOS sign"]
    tauriCfg --> relStamp["release stamp writes tag version into src-tauri"]
    relStamp --> relMatrix["ci desktop_targets 5 legs ubuntu-22.04 plus arm univ mac win plus arm"]
    relMatrix --> bullFix["bullfrog plus ports ubuntu com and find target bundle path"]
    bullFix --> ghRel["approve attest SPDX SBOMs SHA256SUMS and Immutable Release"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Ideal Action | Gap / Decision |
| :--- | :--- | :--- | :--- | :--- |
| `blocks/desktop/block.toml` | `Block-fragment` (`blocks/desktop/`) | `F1`: drives `blocks.toml`, `filters.yml`, `CODEOWNERS`, `renovate.json5`, `dependabot.yml`, `agents-verify.yml`, `devcontainer.json`, and `ci.webview_libs()` | Add `file` and `wget` to `system`; fix `cargo@src-tauri` -> `cargo@apps/desktop/src-tauri` | `G3`, `G5`, `C3`, `D3.2` |
| `blocks/desktop/mise.toml.jinja` | `Block-fragment` (`blocks/desktop/`) | `F1`/`F2`: renders `desktop:{serve,format,lint,test-unit,web,security,build}` into `.config/mise/config.toml`; enforced by `TestShellPortability` | Pass `--locked` in `desktop:security` when `Cargo.lock` exists; prefix `WEB_BASE_PATH=` in `desktop:web`; add `--target` support for `DESKTOP_TARGET` | `G5`, `D3.2`, `C1` |
| `blocks/desktop/env.example.jinja` | `Block-fragment` (`blocks/desktop/`) | `F1`/`F2`: feeds `.env.example` and `DEVELOPING.md` Environment table via `agents:gen` | Add file documenting `DESKTOP_BUNDLES`, `DESKTOP_BUILD`, and `DESKTOP_TARGET` | `G5`, `D3.2`, `C1` |
| `blocks/desktop/tools.toml.jinja` | `Block-fragment` (`blocks/desktop/`) | `F1`: renders seed-once `.config/mise/conf.d/desktop.toml` | Keep as-is (`@tauri-apps/cli` lives in pnpm catalog) | — |
| `blocks/desktop/ci/build.yml.jinja` | `Block-fragment` (`blocks/desktop/`, protected) | `F1`: renders `desktop-build` job in `.github/workflows/ci.yml` | Pass `pyo3=false` to `ci.rust_setup()`, expand to macOS/Windows on `matrix != 'pr'`, and pass `ci.gh("matrix.os")` to `ci.report_step()` | `G8`, `D4.1`, `C2` |
| `includes/ci.jinja` | `Template-managed` (`includes/`, protected) | `F1`/`F2`: supplies `pinned` runner map, `rust_setup()`, `webview_libs()`, `desktop_targets`, and `bullfrog` `desktop_endpoints` | Add `linux-lts` / `linux-lts-arm`, `"ports.ubuntu.com"` in `desktop_endpoints`, declarative `desktop_targets` (`5` legs), and `pyo3=true` flag on `rust_setup()` | `G1`, `G8`, `D1.1`, `C1`, `C2` |
| `template/.github/workflows/release.yml.jinja` | `Template-managed` (`template/`, protected) | `F2`: builds cross-OS installers, runs `actions/attest`, SPDX 3.0/2.3 SBOMs, `SHA256SUMS`, and publishes draft release | Loop over `ci.desktop_targets`, pass `pyo3=false`, install `x86_64-apple-darwin` target when universal, collect `target` `*/release/bundle/*`, upload `desktop-{{ matrix.name }}` | `G1`, `G8`, `G9`, `C1`, `C2` |
| `template/.config/mise/tasks/repo/{_metadata.py,gen}.jinja` | `Template-managed` (`template/`, protected; synced by `mise run self`) | `F1`: `repo:gen` writes `Derived` `publiccode.yml`, `codemeta.json`, `security-insights.yml`, and `dependabot.yml` | Honor `T23` (minimal `NOTICE`); add desktop OS `platforms` in `publiccode()`, clean stale `NOTICE` comment in `gen.jinja` L469 | `G3`, `C3` |
| `template/.devcontainer/devcontainer.json.jinja` | `Template-managed` (`template/`, protected) | `F1`: Codespaces / VS Code Dev Container bootstrap (`ubuntu-26.04`, `onCreateCommand` + `updateContentCommand`) | **Resolved on disk (`T28`):** `onCreateCommand` installs `block(b).system` (auto-picks up `file`/`wget` from `block.toml`) | `S4` (Resolved) |
| `template/.../apps/desktop/src-tauri/tauri.conf.json.jinja` | `Template-managed` (`template/`, becomes `Project-owned` app config) | `F1`/`F2`: configures `frontendDist`, CSP, capabilities, and cross-OS bundles; checked by `TestDesktopBlock::test_tauri_config` | Add `build.removeUnusedCommands: true`, `app.security.capabilities: ["default"]`, `bundle.macOS.signingIdentity: "-"` | `G2`, `G4`, `D1.2`, `D2.1` |
| `template/.../apps/desktop/src-tauri/capabilities/default.json.jinja` | `Template-managed` (`template/`, becomes `Project-owned` ACL) | `F2`: compiled by `tauri-build` into runtime IPC ACL | Add `"local": true`; keep `"core:default"` | `G4`, `D2.1`, `D2.2` |
| `template/.../apps/desktop/src-tauri/Cargo.toml.jinja` & `src/lib.rs.jinja` | `Template-managed` (`template/`, becomes `Project-owned` crate) | `F1`/`F2`: isolated `[workspace]`, lints, release profile, unit tests; checked by `TestDesktopBlock::test_own_cargo_workspace` | Add `panic = "abort"`, bump `tauri` `2.12.7` / `tauri-build` `2.7.6`, keep `rlib`, add `[dev-dependencies]` `tauri` `features = ["test"]` + `mock_builder()` unit test | `G6`, `G7`, `G9`, `D3.3`, `D3.4`, `C4` |
| `template/.../apps/desktop/README.md.jinja` | `Template-managed` (`template/`) | `F1`/`F2`: developer & user instructions; feeds `docs:gen` package reference | Separate `desktop:format --check`, `desktop:lint`, and `desktop:security`; add `file`/`wget`; update macOS Privacy & Security note | `G2`, `G5`, `D1.2`, `D3.2` |
| `template/pnpm-workspace.yaml.jinja` | `Template-managed` (`template/`) | `F1`: root pnpm workspace & strict catalog (`apps/desktop`, `@tauri-apps/cli`, 7-day cooldown) | Bump `@tauri-apps/cli` to `2.12.6` (12 days old on `2026-11-30`) | `G6`, `D3.4` |
| `template/.config/mise/tasks/.../desktop/_cargo.sh.jinja` | `Template-managed` (`template/`) | `F1`: sourced helper passing `--manifest-path` + conditional `--locked`; checked by `TestShellPortability` | Keep as-is and source from `desktop:security` | `G5`, `D3.2` |
| `template/.agents/skills/.../desktop/SKILL.md.jinja` & `conf.d/desktop.toml.jinja` | `Template-managed` / `Seed-once` | `F1`: agent instructions and pin slot | Keep as-is | — |
| `template/.config/mise/tasks/release/{build,notices,stamp}.jinja` & `template/init.jinja` | `Template-managed` (`template/`, protected) | `F2`: skips desktop in `release:build`, stamps `src-tauri/Cargo.toml`, writes `THIRD_PARTY_LICENSES.txt` (`## Rust (desktop app)`), initializes `Cargo.lock` | Keep as-is (`T23` aligned) | `S6` |
| `apps/desktop/src-tauri/Cargo.lock` & `icons/*` | `Project-owned` | `F1`/`F2`: locked crate graph (Renovate/Dependabot, `cargo-deny`, `release:notices`) and bundle icons | Dependabot directory fixed via `block.toml` (`C3`) | `G3`, `C3` |
| `publiccode.yml`, `.github/{renovate.json5,dependabot.yml,filters.yml,CODEOWNERS}`, `README.md`, `DEVELOPING.md` | `Derived` (`mise run gen` -> `repo:gen` & `agents:gen`) | `F1`/`F2`: drift-checked by `gen --check` in `mise run check` | Automatically refreshed once Stage C changes land | `G3`, `G5`, `C3` |
| `docs/concepts/blocks/desktop.md` & `docs/concepts/workflows/{release-workflows,ci-pipeline-and-pr-checks}.md` | Stage D documentation | Concept docs site (`Zensical`) | Author newcomer-focused high-level overview & rationale in `desktop.md`; sync brief desktop mentions in finished workflow docs | `C4` |
| `copier.yml`, `extensions/blocks.py`, `src/template_tools/{adopt,matrix}.py`, `tests/integration/test_render_structure.py`, `tests/snapshots/polyglot/**` | `Generator-only` | `F1`/`F2`: template copy tasks, composition, tests & snapshot gate | Update `TestDesktopBlock` (`L2446–L2510`) and refresh `tests/snapshots/polyglot/**` via `mise run snapshots` | `G1`–`G9`, `C1`–`C4` |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Quick wins / low-risk alignments (non-protected files):** Land `D1.2=A` (`signingIdentity: "-"` + README Gatekeeper note), `D2.1=A` (`removeUnusedCommands`, explicit `capabilities: ["default"]`, `"local": true`), `D3.2=A` (`block.toml` `file`/`wget`, `env.example.jinja`, `desktop:security --locked`, `WEB_BASE_PATH=`, README task table), `D3.4=A` (`tauri 2.12.7`, `tauri-build 2.7.6`, `@tauri-apps/cli 2.12.6`), `D3.3=A` (`panic = "abort"`), `block.toml` `cargo@apps/desktop/src-tauri` (`C3`), and `[dev-dependencies]` `mock_builder()` (`C4`). None alter root self-hosted workflows or affect `general`/`python` renders.
- **Structural / protected template changes (require confirmation of `C1`–`C3`):** Land `D1.1=A` + `C1` (`includes/ci.jinja` + `release.yml.jinja` 5-target `ci.desktop_targets` + `ports.ubuntu.com` + nested bundle collection + `DESKTOP_TARGET`), `C2` (`rust_setup(pyo3=false)` + concise `desktop-build` matrix on `os`/`full` + `report_step` suffix), and `C3` (`_metadata.py.jinja` `publiccode()` OS platforms + optional `gen.jinja` comment cleanup, respecting `T23` minimal `NOTICE`). Propagate in order: `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`, then verify `mise run check`, `mise run self --check`, and `mise run test-int -k polyglot`.
- **Backwards compatibility & migration impact:** No `copier.yml` `_migrations` step is needed—no paths move and no `_skip_if_exists` seed file changes shape. Downstream `polyglot` repos adopt every change via `copier update` + `mise run gen`.
- **Cross-topic dependencies & boundaries (`T01`–`T42` completed):**
  - `T23` (`licensing-reuse-and-notices.md`) settled minimal `NOTICE` and delegated third-party license attribution to `release:notices` (`THIRD_PARTY_LICENSES.txt`); `T26` (`publiccode.yml`) + `T03` own `_metadata.py.jinja` shape.
  - `T10`–`T13` (`ci-pipeline-and-pr-checks.md`, `release-workflows.md`) established `bullfrog`, `ubuntu-slim` stage gates, `ci.report_step`, and `wheel_targets` / `cli_targets` patterns; Stage C syncs the brief desktop references in those two docs (`C4`).
  - `T28` (`git-hooks-editor-and-devcontainer.md`) landed Dev Container `block(b).system` installation on `ubuntu-26.04` (`S4`).
  - `T36` (`rust`), `T40` (`node`), and `T41` (`web`) settled Cargo lints/tests, strict pnpm catalogs, and static `out/` budgets.

## Stage B — Reconciliation Decision *(Confirmation Checkpoint `2026-11-30`)*

> [!IMPORTANT]
> Maintainer submitted `DECISIONS: T45` covering `D1.1`–`D4.2`. Four alignment confirmations (`C1`–`C4`) arising from `T01`–`T42` completion and the CI/CD refactor are awaiting sign-off in [the updated T45 decision package](../../.renders/decision-45-desktop.html) before Stage C/D execution begins.

### Submitted Decisions (`D1.1`–`D4.2`) & Alignment Confirmations (`C1`–`C4`)

| ID | Gap / Topic | Submitted Choice / Proposed Alignment | Status | Notes & Impact |
| :--- | :--- | :--- | :--- | :--- |
| **`D1.1`** | `G1` Linux `glibc` baseline | `A` (`ubuntu-22.04` LTS baseline) | `Locked` | Pins `linux-lts` in `includes/ci.jinja` for Ubuntu 22.04+ / Debian 12+ portability. |
| **`D1.2`** | `G2` macOS ad-hoc signing & README | `A` (`"signingIdentity": "-"` + Privacy & Security README) | `Locked` | Unblocks Apple Silicon unsigned `.dmg` launches; updates Sequoia+ README. |
| **`D1.3` / `C1`** | `G9` 5-target release matrix + CI/CD refactor | Submitted `D` (5 targets including `windows-11-arm`) -> **Confirm `C1`** | `Confirm C1` | Recommended `C1=A`: declarative `ci.desktop_targets` in `includes/ci.jinja`, `"ports.ubuntu.com"` in `desktop_endpoints` for `ubuntu-22.04-arm`, `DESKTOP_TARGET=universal-apple-darwin`, `DESKTOP_BUNDLES=nsis` on `windows-11-arm`, and `find target -path '*/release/bundle/*'`. |
| **`D2.1` / `D2.2`** | `G4` Capabilities & CSP hardening | `D2.1=A` (`capabilities: ["default"]`, `removeUnusedCommands: true`, `"local": true`), `D2.2=A` (`core:default`, no `freezePrototype`) | `Locked` | Disables directory auto-discovery and strips dead IPC handlers with zero hydration risk. |
| **`D3.1` / `C3`** | `G3` Metadata & Dependabot (`T23` aligned) | Submitted `A` (`NOTICE` + `publiccode` + `block.toml`) -> **Confirm `C3`** | `Confirm C3` | `T23` removed `NOTICE` scraping from `_metadata.py.jinja` (`release:notices` owns `THIRD_PARTY_LICENSES.txt`). Recommended `C3=A`: skip `NOTICE`, keep `publiccode()` OS `platforms` + `block.toml` `cargo@apps/desktop/src-tauri` + `gen.jinja` L469 comment cleanup. |
| **`D3.2`** | `G5` Hygiene bundle | `A` (`file`/`wget`, `env.example.jinja`, `--locked` security, `WEB_BASE_PATH=`, README fix) | `Locked` | Closes all DX, container apt, env-doc, and subpath regressions. |
| **`D3.3`** | `G7` Release profile | `A` (`panic = "abort"`, keep `rlib` & `opt-level = 3`) | `Locked` | Drops unwind tables without Cargo `#8519` stem collisions. |
| **`D3.4`** | `G6` Version bumps | `A` (`tauri 2.12.7`, `tauri-build 2.7.6`, `@tauri-apps/cli 2.12.6`) | `Locked` | 12 days old as of `2026-11-30`; clears 7-day supply-chain cooldown. |
| **`D4.1` / `C2`** | `G8` CI `pyo3` skip & cross-OS compile | Submitted `A` -> **Confirm `C2`** | `Confirm C2` | Recommended `C2=A`: `pyo3=false` + one concise `desktop-build` matrix expanding to macOS/Windows on `matrix != 'pr'` (`os` & `full`), running `.deb` only on `linux-x64` and passing `matrix.os` to `ci.report_step()`. |
| **`D4.2` / `C4`** | `G9` `mock_builder()` & Stage D doc scope | Submitted `B` (`mock_builder()` test) + high-level newcomer Stage D directive -> **Confirm `C4`** | `Confirm C4` | Recommended `C4=A`: add `tauri` `features = ["test"]` in `[dev-dependencies]` (zero release bloat), sync brief desktop mentions in `release-workflows.md` & `ci-pipeline-and-pr-checks.md`, and author high-level `docs/concepts/blocks/desktop.md` matching `web.md`/`cli.md`. |

### Sign-Off Record

- **Decision Status:** `Approved` *(`Pending` | `Pending Confirmation (C1–C4)` | `Approved` | `Changes Requested`)*
- **Approved By:** Maintainer (`C1=A`, `C2=A`, `C3=A`, `C4=A`, `D1.1=A`, `D1.2=A`, `D1.3=D`, `D2.1=A`, `D2.2=A`, `D3.1=A`, `D3.2=A`, `D3.3=A`, `D3.4=A`, `D4.1=A`, `D4.2=B`)
- **Date:** `2026-12-01`
- **Notes:** Approved choices applied across `includes/ci.jinja`, `template/.github/workflows/release.yml.jinja`, `blocks/desktop/`, `template/.../apps/desktop/`, `template/.../pnpm-workspace.yaml.jinja`, `template/.config/mise/tasks/repo/{_metadata.py,gen}.jinja` (applied by maintainer from the `C3` patch and removed afterward), `tests/integration/test_{render_structure,root_files}.py`, and `docs/concepts/`.

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:**
  - `includes/ci.jinja`: added `linux-lts` (`ubuntu-22.04`), `linux-lts-arm` (`ubuntu-22.04-arm`), declarative 5-target `desktop_targets` matrix, `"ports.ubuntu.com"` in `desktop_endpoints`, and `pyo3=true` parameter on `rust_setup()`.
  - `template/.github/workflows/release.yml.jinja`: `desktop` job iterates over `ci.desktop_targets` (`pyo3=false`), adds Apple universal targets when needed, passes `DESKTOP_TARGET`/`DESKTOP_BUNDLES`, collects `target` `*/release/bundle/*`, and uploads `desktop-{{ matrix.name }}`.
  - `blocks/desktop/ci/build.yml.jinja`: single matrix `desktop-build` job expanding across `pr` | `os` | `full` (`pyo3=false`, `.deb` gated on `pinned.linux`, `ci.report_step("build", "desktop-build", ci.gh("matrix.os"))`).
  - `blocks/desktop/{block.toml,mise.toml.jinja}` & `blocks/desktop/env.example.jinja`: set `ecosystems = ["cargo@apps/desktop/src-tauri"]`, added `"file"`/`"wget"` system packages, documented `DESKTOP_BUNDLES`/`DESKTOP_TARGET`/`DESKTOP_BUILD`, reset `WEB_BASE_PATH=`, added Bash 3.2-safe `--locked` array to `desktop:security` and `--target` support to `desktop:build`.
  - `template/{% if enabled_blocks | select('in', ['api', 'desktop']) | list %}apps{% endif %}/{% if 'desktop' in enabled_blocks %}desktop{% endif %}/` & `template/{% if 'node' in enabled_blocks %}pnpm-workspace.yaml{% endif %}.jinja`: updated pins (`tauri` `2.12.7`, `tauri-build` `2.7.6`, `@tauri-apps/cli` `2.12.6`), set `removeUnusedCommands: true`, explicit `capabilities: ["default"]`, `macOS.signingIdentity: "-"`, `build.capabilities` `local: true`, `panic = "abort"`, `[dev-dependencies]` `tauri` `test` feature, `configure()` + `mock_builder()` IPC/window unit test in `src/lib.rs.jinja`, and updated Privacy & Security / packaging documentation in `README.md.jinja`.
  - `template/.config/mise/tasks/repo/{_metadata.py,gen}.jinja` & `tests/integration/test_root_files.py` (`C3`): applied by maintainer (`publiccode()` OS platforms + stale `NOTICE` comment cleanup + assertion update), propagated to `.config/mise/tasks/repo/{_metadata.py,gen}` and snapshots, then `.renders/t45-protected-patches.patch` removed.
  - `tests/integration/test_render_structure.py`: updated `TestDesktopBlock` assertions to cover Stage C configuration, CI matrix, release bundle targets, `env.example`, and `block.toml`.
- **Checks Run:**
  - `mise run self && mise run gen && mise run snapshots && mise run check` *(maintainer post-patch propagation)* -> exit `0` (`256 passed` in `python:test-unit`, `self-hosted files` and all 4 snapshots updated)
  - `mise exec rust -- cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`, `cargo test` on rendered `.renders/polyglot/apps/desktop/src-tauri/Cargo.toml` -> exit `0` (`2 passed; 0 failed` in `src/lib.rs`)
  - Final verification checks recorded under Verification Results below.

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/blocks/desktop.md` *(high-level newcomer architectural overview and rationale matching [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md) and `web.md` / `cli.md`)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, `docs/concepts/workflows/{release-workflows,ci-pipeline-and-pr-checks}.md` (`C4`), `.config/vale/styles/config/vocabularies/Project/accept.txt`, [PRD](../docs-deep-dives-prd.md) status (`Done`)
- **Verification Results:**
  - Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown
  - `mise run format --check && mise run check && mise run self --check` -> exit `0` (`256 passed` in `python:test-unit`, `0` ruff/ty/agnix/link errors, `0 errors, 0 warnings, 0 suggestions in 98 files` in `docs:prose`, `self-hosted files are current`)
  - `mise run docs:build && mise run docs:prose && mise run docs:links` -> exit `0` (`zensical build --clean --strict`: `No issues found`; `docs:links`: `16904 OK, 0 Errors`)
  - `mise run python:test-int -- -k "TestDesktopBlock or TestSnapshots or TestShellPortability or TestWorkflows"` -> `722 passed, 208 skipped in 910.45s` (`208` expected skips where `desktop` is disabled or variant examples have no snapshot)
  - `mise run python:test-int -- -k test_codemeta_and_publiccode` -> `60 passed, 2 errors in 284.41s` (concurrent git-index setup race on `tests/unit/test_codemods.py`); sequential re-run `-n 0 -k "test_codemeta_and_publiccode and (python-one-word or minimal or polyglot)"` -> `10 passed in 80.15s` (`core:test-int` external `lychee` check exited `2` on 5 pre-existing non-`T45` URLs)

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
