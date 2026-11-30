<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T45` — The `desktop` Block: Tauri 2 & Capabilities

- **Task ID:** `T45` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/blocks/desktop.md`
- **Priority / Scope:** `P4` · `Blk`
- **Current Stage:** `Reconcile` *(Stage A complete; paused at Stage B sign-off gate)*
- **Implementor:** `Antigravity`
- **Reviewer / Decision Sign-Off:** `Pending`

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

*(Initial audit `2026-11-24`; live-disk re-verified `2026-11-27` after `.config/mise/`, `.config/deny.toml`, `apps/`, and Dev Container updates.)*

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
- `copier.yml`, `extensions/{blocks,versions}.py`, `src/template_tools/{adopt,matrix}.py`
- `tests/integration/test_render_structure.py`, `tests/renders/test_render_verbs.py`, and `tests/snapshots/polyglot/**`

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup (`2026-11-27`) | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Cargo workspace isolation** | Isolate `src-tauri/` when core Rust crates have non-GUI CI jobs that should not install WebKitGTK (`v2.tauri.app/start/prerequisites/`). | `blocks/desktop/block.toml` L12–L14 (`ecosystems = ["cargo@src-tauri"]`); `Cargo.toml.jinja` L37 (`[workspace]`); `desktop/_cargo.sh.jinja` L13–L16 passes `--manifest-path` + `--locked` if `Cargo.lock` exists; `release/stamp` & `release/notices` cover `src-tauri`. | `desktop:security` (`blocks/desktop/mise.toml.jinja` L68–L80) omits `--locked`; `repo/_metadata.py.jinja` L504–L546 omits `apps/desktop/src-tauri/Cargo.lock` from `NOTICE`; `cargo@src-tauri` causes `gen.jinja` L481 Dependabot config to emit `/src-tauri` instead of `/apps/desktop/src-tauri`. | Keeps core Rust CI fast and Linux-headless, at the cost of explicitly plumbing `src-tauri` into lock/audit/notice/dependabot scripts (`G3`, `G5`, `D3.1`). |
| **Capabilities & ACL hardening** | Deny-by-default `capabilities/` with explicit `app.security.capabilities` allowlist (`jan`), `build.removeUnusedCommands: true` (`clash-verge-rev`, `tauri/examples/api`), `local: true`, and zero `shell.open`. | `capabilities/default.json.jinja` L5–L11 grants `["core:default"]` to `["main"]`; `tauri.conf.json.jinja` L10–L25 leaves `app.security.capabilities` unset (directory auto-discovery) and omits `removeUnusedCommands`; no `shell`/`fs`/`updater` plugins enabled. | Implicit capability auto-discovery and unused core commands remain compiled in; no `"local": true` marker. | Adding explicit `"capabilities": ["default"]`, `"local": true`, and `"removeUnusedCommands": true` tightens the attack surface (`G4`, `D2.1`, `D2.2`). |
| **WebView CSP & prototype hardening** | Strict compile-time CSP covering `ipc: http://ipc.localhost` (`v2.tauri.app/security/csp/`); optional `freezePrototype` / Isolation Pattern for untrusted third-party JS. | `tauri.conf.json.jinja` L18 sets `"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self' ipc: http://ipc.localhost; object-src 'none'; base-uri 'self'; form-action 'self'"`; `freezePrototype` and Isolation Pattern are off. | None on CSP (clean and strict); intentional omission of Isolation Pattern & `freezePrototype` (`G9`, `Q2`, `D2.2`). | Starter shell loads only local `apps/web/out` static assets; `'unsafe-inline'` style-src matches Next.js/Astro and Tauri's own API example. |
| **Web frontend integration** | Static export (`output: "export"` in Next.js, static in Astro) pointed at `frontendDist`, clearing base path overrides (`v2.tauri.app/start/frontend/nextjs/`). | `tauri.conf.json.jinja` L11–L14 points `frontendDist` at `(block_folders['web'] ~ '/out') \| relpath("apps/desktop/src-tauri")`, `beforeBuildCommand: "mise run --quiet --skip-deps desktop:web"`, `beforeDevCommand: "mise run web:serve"`; `blocks/desktop/mise.toml.jinja` L65–L66 waits for `web:types` and runs `web:build` if `out/index.html` is missing. | `desktop:web` (`L66`) does not clear `WEB_BASE_PATH=` (if set in `.env`, Next/Astro prefixes assets with `/<repo>/app` and breaks Tauri's `/` root). | Clearing `WEB_BASE_PATH=` inside `desktop:web` prevents local `.env` state from breaking desktop builds (`G5`, `D3.2`). |
| **Linux `glibc` release compatibility** | Build Linux `.deb`/`.AppImage` on the oldest supported base OS with `libwebkit2gtk-4.1-dev` (`ubuntu-22.04` or `ubuntu-24.04`, per `v2.tauri.app/distribute/appimage/` & `debian/`). | `includes/ci.jinja` L64 & `release.yml.jinja` L215 build `release | desktop` on `ubuntu-26.04` (cutting-edge `glibc`). | Major: Linux release `.AppImage`/`.deb`/`.rpm` risk `GLIBC_X.XX not found` on Ubuntu 24.04/22.04 and Debian 12/13. | Pinning `ubuntu-22.04` (or `ubuntu-24.04`, `Q1`, `D1.1`) restores LTS Linux portability (`G1`). |
| **macOS & Windows unsigned UX** | Ad-hoc `"signingIdentity": "-"` for unsigned Apple Silicon bundles (`v2.tauri.app/distribute/sign/macos/`, `Handy`); accurate Gatekeeper/SmartScreen notes. | `tauri.conf.json.jinja` L20–L25 omits `bundle.macOS.signingIdentity`; `apps/desktop/README.md.jinja` L20 tells macOS users to "right-click, Open" (removed in macOS Sequoia/26). | Moderate: Apple Silicon `.dmg` downloads can fail Gatekeeper as "damaged", and README gives stale macOS guidance. | Adding `"macOS": {"signingIdentity": "-"}` and updating README L20 fixes unsigned Apple Silicon launches at zero cost (`G2`, `D1.2`). |
| **Release packaging, licensing & metadata** | `[profile.release]` optimization (`v2.tauri.app/concept/size/`), SBOM/provenance/SHA256SUMS, `REUSE.toml`, and accurate `publiccode.yml` + `NOTICE`. | `Cargo.toml.jinja` L39–L42 has `codegen-units = 1`, `lto = true`, `strip = true` (omits `panic = "abort"`); `REUSE.toml.jinja` covers `icons/**`; `release.yml.jinja` L230–L244 creates SPDX 3.0 SBOMs, `SHA256SUMS`, and attestations; `repo/_metadata.py.jinja` L446 sets `standalone/desktop` but L405 sets `platforms: ["web"]`. | Missing `panic = "abort"`, `publiccode.yml` `platforms` mismatch, and missing `src-tauri/Cargo.lock` in `NOTICE`. | Fixing `repo/_metadata.py.jinja` and adding `panic = "abort"` makes licensing, metadata, and release binaries consistent (`G3`, `G7`, `D3.1`, `D3.3`). |
| **Tauri & CLI version currency** | Track latest `2.12.x` patch fixes (`CVE-2026-42184` patched since `2.11.1`; `2.12.7` fixes MIME sniffing and accessibility). | `Cargo.toml.jinja` L25, L28 pins `tauri-build = "2.7.4"`, `tauri = "2.12.5"`; `pnpm-workspace.yaml.jinja` L80 pins `@tauri-apps/cli: 2.12.4`; Renovate `cargo` + `npm` managers handle ongoing bumps. | 2 patch releases behind `2.12.7`/`2.7.6`/`2.12.6` (`2.12.6` released `2026-11-18`, now 9 days old on `2026-11-27`, clearing the 7-day `minimumReleaseAge: 10080` cooldown on `2026-11-25`). | Bumping now picks up MIME, deadlock, and Windows a11y fixes while respecting the 7-day supply-chain policy (`G6`, `D3.4`). |
| **CI, Dev Container & DX** | Linux `apt` prereqs (`file`, `wget`, `libwebkit2gtk-4.1-dev`, ...), cross-OS CI matrix on full runs, accurate task docs & `.env.example`. | `desktop-build` (`blocks/desktop/ci/build.yml.jinja` L9 triggers on `desktop`, `wasm`, `contract`, `api`—plus `web` via `filters.yml` upstream) runs Linux `.deb` on PRs; `rust_setup` builds an unused `pyo3` `.venv`; **Dev Container (`devcontainer.json.jinja` L15–L32) now installs `block(b).system` on disk (`Q3a` resolved `2026-11-27`)**; `block.toml` omits `file`/`wget`; `README.md.jinja` L14 misdescribes `desktop:lint`; no `env.example.jinja`. | Minor/Moderate across DX, CI efficiency, and `matrix == 'full'` cross-OS compile coverage. | Fixing `block.toml`, `README.md`, `env.example.jinja`, `rust_setup(pyo3=false)`, and `matrix == 'full'` closes all remaining DX/CI gaps (`G5`, `G8`, `D3.2`, `D4.1`). |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

The ideal `desktop` block wraps the `web` block's static `out/` export inside an isolated Tauri 2 Cargo workspace (`apps/desktop/src-tauri/`) with explicit compile-time capabilities, strict CSP, complete lockfile/license/metadata/Dependabot plumbing, and portable cross-OS release installers—all without introducing Linux WebKitGTK headers into core Rust CI.

- **Isolated Cargo workspace with end-to-end lockfile parity:** Keep `apps/desktop/src-tauri/` as its own `[workspace]` and `Cargo.lock` so headless `rust:*` jobs never install Linux webview libraries ([Tauri Prerequisites](https://v2.tauri.app/start/prerequisites/)), while wiring `src-tauri/Cargo.lock` into every consumer (`desktop:security --locked`, `release:stamp`, `release:notices`, `repo:gen` `NOTICE`, `cargo@apps/desktop/src-tauri` for Dependabot, `copier.yml`, and `template:init`).
- **Explicit deny-by-default capabilities and dead-command stripping:** List `"capabilities": ["default"]` under `app.security` to disable implicit `capabilities/` auto-discovery ([Capabilities](https://v2.tauri.app/security/capabilities/)), set `"removeUnusedCommands": true` ([`config.rs`](https://github.com/tauri-apps/tauri/blob/dev/crates/tauri-utils/src/config.rs)), declare `"local": true`, and ship zero filesystem/shell plugins by default (guiding opt-in URL opening to [`tauri-plugin-opener`](https://v2.tauri.app/plugin/opener/)).
- **Strict compile-time CSP and root-relative static web builds:** Retain the strict `ipc: http://ipc.localhost` + `object-src 'none'` CSP ([CSP](https://v2.tauri.app/security/csp/)) and force `WEB_BASE_PATH=` when `desktop:web` triggers `web:build` ([Next.js Guide](https://v2.tauri.app/start/frontend/nextjs/)) so GitHub Pages subpaths in `.env` never break Tauri's `/` asset root.
- **Portable LTS Linux `glibc` builds and Apple Silicon ad-hoc signing:** Build Linux `.deb`/`.rpm`/`.AppImage` release bundles on an LTS Ubuntu baseline (`ubuntu-22.04` or `ubuntu-24.04`) instead of bleeding-edge Ubuntu to avoid `GLIBC_X.XX not found` ([AppImage](https://v2.tauri.app/distribute/appimage/), [Debian](https://v2.tauri.app/distribute/debian/)), set `"macOS": {"signingIdentity": "-"}` so unsigned Apple Silicon `.dmg` releases do not trigger "damaged" errors ([macOS Signing](https://v2.tauri.app/distribute/sign/macos/)), and document macOS Privacy & Security whitelisting accurately.
- **Lean release profile and patched `2.12.x` pins:** Add `panic = "abort"` to `[profile.release]` ([App Size](https://v2.tauri.app/concept/size/)) while keeping desktop-only `crate-type = ["rlib"]`, and pin `tauri 2.12.7`, `tauri-build 2.7.6`, and `@tauri-apps/cli 2.12.6` ([`CHANGELOG.md`](https://github.com/tauri-apps/tauri/blob/dev/crates/tauri/CHANGELOG.md), 9 days old on `2026-11-27`).
- **Clean CI, Dev Container parity, and honest contributor docs:** Skip unused `pyo3` `.venv` creation in desktop CI jobs, include `file` and `wget` in Linux `system` packages (automatically inherited by `.devcontainer/devcontainer.json`), document `DESKTOP_BUNDLES`/`DESKTOP_BUILD` in `.env.example`, align `apps/desktop/README.md` with actual verbs, and decide `matrix == 'full'` cross-OS checks (`Q3` / `D4.1`).

#### 2. Directory & File Structure: Current vs. Ideal

Conditional scope: `desktop` is a `Blk` (`polyglot`-only) block requiring `web` and `rust` (`size == 'polyglot'`, supported under `primary = python`, `rust`, or `web`; when `primary == 'web'`, `block_folders['web']` resolves to `.` and `frontendDist` resolves to `../../../out`).

**Current Repo Setup (`2026-11-27`):**

```text
markurtz/template/
├── blocks/desktop/
│   ├── block.toml                         # system omits file, wget; ecosystems="cargo@src-tauri" [change - G5, D3.1]
│   ├── mise.toml.jinja                    # desktop:security lacks --locked; desktop:web keeps WEB_BASE_PATH [change - G5]
│   ├── tools.toml.jinja                   # [keep] empty [tools]; CLI via pnpm catalog
│   └── ci/build.yml.jinja                 # rust_setup creates unused pyo3 venv; Linux-only even on matrix=full [change - G8, D4.1]
├── includes/ci.jinja                      # pinned.linux=ubuntu-26.04; rust_setup always creates pyo3 venv [change - G1, G8]
├── template/
│   ├── .agents/skills/.../desktop/SKILL.md.jinja          # [keep]
│   ├── .config/mise/conf.d/.../desktop.toml.jinja         # [keep] seed-once
│   ├── .devcontainer/devcontainer.json.jinja              # [resolved 2026-11-27] already installs block(b).system via onCreateCommand
│   ├── .github/workflows/release.yml.jinja                # desktop uses ubuntu-26.04 + unused pyo3 venv [change - G1, G8, D1.1, D1.3]
│   ├── .config/mise/tasks/.../desktop/_cargo.sh.jinja     # [keep] --manifest-path + conditional --locked
│   ├── .config/mise/tasks/release/{build,notices,stamp}.jinja    # [keep] skips DESKTOP_BUILD, stamps & lists licenses
│   ├── .config/mise/tasks/repo/_metadata.py.jinja         # misses src-tauri/Cargo.lock in NOTICE; platforms=["web"] [change - G3, D3.1]
│   ├── .config/mise/tasks/template/init.jinja             # [keep] generates src-tauri/Cargo.lock
│   ├── pnpm-workspace.yaml.jinja                          # @tauri-apps/cli: 2.12.4 [change - G6, D3.4]
│   ├── REUSE.toml.jinja                                   # [keep] covers apps/desktop/src-tauri/icons/**
│   └── apps/desktop/                                      # (conditional on 'api' or 'desktop' in enabled_blocks / 'desktop')
│       ├── README.md.jinja                                # stale desktop:lint, apt list, macOS right-click note [change - G2, G5]
│       ├── package.json.jinja                             # [keep] @tauri-apps/cli via catalog:
│       └── src-tauri/
│           ├── Cargo.toml.jinja                           # tauri 2.12.5, tauri-build 2.7.4, no panic=abort [change - G6, G7]
│           ├── build.rs.jinja                             # [keep]
│           ├── tauri.conf.json.jinja                      # implicit capabilities, no removeUnusedCommands, no macOS signingIdentity [change - G2, G4, D2.1]
│           ├── capabilities/default.json.jinja            # core:default, omits local: true [change - G4, D2.2]
│           ├── src/{lib.rs,main.rs}.jinja                 # [keep]
│           └── icons/*.{png,icns,ico}                     # [keep] placeholder icons
├── copier.yml                                             # [keep] generates apps/desktop/src-tauri/Cargo.lock on copy
└── tests/{integration/test_render_structure.py,snapshots/polyglot/**}  # asserts ubuntu-26.04 [change - G1-G8]
```

**Ideal Target Setup:**

```text
markurtz/template/
├── blocks/desktop/
│   ├── block.toml                         # [change - G5, D3.1] system adds file, wget; ecosystems=["cargo@apps/desktop/src-tauri"]
│   ├── env.example.jinja                  # [add - G5] documents DESKTOP_BUNDLES and DESKTOP_BUILD
│   ├── mise.toml.jinja                    # [change - G5] desktop:security uses --locked; desktop:web clears WEB_BASE_PATH=
│   ├── tools.toml.jinja                   # [keep]
│   └── ci/build.yml.jinja                 # [change - G8, D4.1] pyo3=false; matrix=full macOS/Windows check
├── includes/ci.jinja                      # [change - G1, G8, D1.1] LTS Linux runner key + rust_setup(pyo3=false)
├── template/
│   ├── .agents/skills/.../desktop/SKILL.md.jinja          # [keep]
│   ├── .config/mise/conf.d/.../desktop.toml.jinja         # [keep] seed-once
│   ├── .devcontainer/devcontainer.json.jinja              # [resolved] auto-installs file/wget once added to block.toml system
│   ├── .github/workflows/release.yml.jinja                # [change - G1, G8, D1.1, D1.3] ubuntu-22.04 or 24.04, pyo3=false, arch matrix
│   ├── .config/mise/tasks/.../desktop/_cargo.sh.jinja     # [keep]
│   ├── .config/mise/tasks/release/{build,notices,stamp}.jinja    # [keep]
│   ├── .config/mise/tasks/repo/_metadata.py.jinja         # [change - G3, D3.1] NOTICE reads src-tauri/Cargo.lock; publiccode platforms adds linux/mac/windows
│   ├── .config/mise/tasks/template/init.jinja             # [keep]
│   ├── pnpm-workspace.yaml.jinja                          # [change - G6, D3.4] @tauri-apps/cli: 2.12.6
│   ├── REUSE.toml.jinja                                   # [keep]
│   └── apps/desktop/                                      # (conditional on 'desktop' in enabled_blocks)
│       ├── README.md.jinja                                # [change - G2, G5, D1.2] accurate verbs, apt list, Privacy & Security guidance
│       ├── package.json.jinja                             # [keep]
│       └── src-tauri/
│           ├── Cargo.toml.jinja                           # [change - G6, G7, D3.3] tauri 2.12.7, tauri-build 2.7.6, panic = "abort", keep rlib
│           ├── build.rs.jinja                             # [keep]
│           ├── tauri.conf.json.jinja                      # [change - G2, G4, D2.1] removeUnusedCommands, capabilities:["default"], macOS signingIdentity:"-"
│           ├── capabilities/default.json.jinja            # [change - G4, D2.2] adds local: true; keep core:default
│           ├── src/{lib.rs,main.rs}.jinja                 # [keep]
│           └── icons/*.{png,icns,ico}                     # [keep]
├── copier.yml                                             # [keep]
└── tests/{integration/test_render_structure.py,snapshots/polyglot/**}  # [change - G1-G8] updated assertions + refreshed snapshots
```

#### 3. Architecture & Execution Flows: Current vs. Ideal

**Flow 1 — Local Dev, CI Quality/Build & Lockfile Metadata Flow (`F1`):**

*Current (As-Is):*

```mermaid
flowchart LR
    webSrc["apps web source"] --> webBuild["desktop web runs web build inheriting env"]
    webBuild --> tauriChecks["desktop format lint test-unit and unlocked security"]
    tauriChecks --> ciJob["CI desktop-build Linux only with unused pyo3 venv"]
    srcLock["src-tauri Cargo.lock"] --> relNotices["release notices THIRD_PARTY_LICENSES"]
    rootLocks["uv Cargo pnpm lockfiles"] --> repoGen["repo gen NOTICE and publiccode web only"]
```

*Ideal (Target):*

```mermaid
flowchart LR
    webSrc["apps web source"] --> webBuild["desktop web resets WEB_BASE_PATH and builds out"]
    webBuild --> tauriChecks["desktop format lint test-unit and locked security"]
    tauriChecks --> ciJob["CI desktop-build without pyo3 venv plus Q3 full matrix"]
    srcLock["src-tauri Cargo.lock"] --> relNotices["release notices THIRD_PARTY_LICENSES"]
    srcLock --> repoGen["repo gen NOTICE plus desktop OS platforms in publiccode"]
    rootLocks["uv Cargo pnpm lockfiles"] --> repoGen
```

**Flow 2 — Capability Trust Boundary & Cross-OS Release Flow (`F2`):**

*Current (As-Is):*

```mermaid
flowchart LR
    staticOut["apps web out static assets"] --> tauriCfg["tauri conf implicit capabilities and all commands"]
    tauriCfg --> relStamp["release stamp writes tag version into src-tauri"]
    relStamp --> relMatrix["release desktop ubuntu-26.04 macos-26 windows-2025"]
    relMatrix --> riskOut["New glibc Linux bundles and unsigned Apple Silicon dmg"]
    riskOut --> ghRel["actions attest SBOM SHA256SUMS and GitHub Release"]
```

*Ideal (Target):*

```mermaid
flowchart LR
    staticOut["apps web out static assets"] --> tauriCfg["tauri conf explicit default capability removeUnusedCommands ad-hoc macOS sign"]
    tauriCfg --> relStamp["release stamp writes tag version into src-tauri"]
    relStamp --> relMatrix["release desktop LTS Ubuntu Q1 macos-26 windows-2025"]
    relMatrix --> portOut["LTS-portable Linux bundles and ad-hoc signed macOS dmg"]
    portOut --> ghRel["actions attest SBOM SHA256SUMS and GitHub Release"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Ideal Action | Gap / Decision |
| :--- | :--- | :--- | :--- | :--- |
| `blocks/desktop/block.toml` | `Block-fragment` (`blocks/desktop/`) | `F1`: drives `blocks.toml`, `filters.yml`, `CODEOWNERS`, `renovate.json5`, `dependabot.yml`, `agents-verify.yml`, `devcontainer.json`, and `ci.webview_libs()` | Add `file` and `wget` to `system`; fix `cargo@src-tauri` -> `cargo@apps/desktop/src-tauri` | `G3`, `G5`, `D3.1`, `D3.2` |
| `blocks/desktop/mise.toml.jinja` | `Block-fragment` (`blocks/desktop/`) | `F1`/`F2`: renders `desktop:{serve,format,lint,test-unit,web,security,build}` into `.config/mise/config.toml`; enforced by `TestShellPortability` | Pass `--locked` in `desktop:security` when `Cargo.lock` exists; prefix `WEB_BASE_PATH=` in `desktop:web` | `G5`, `D3.2` |
| `blocks/desktop/env.example.jinja` | `Block-fragment` (`blocks/desktop/`) | `F1`/`F2`: feeds `.env.example` and `DEVELOPING.md` Environment table via `agents:gen` | Add file documenting `DESKTOP_BUNDLES` and `DESKTOP_BUILD` | `G5`, `D3.2` |
| `blocks/desktop/tools.toml.jinja` | `Block-fragment` (`blocks/desktop/`) | `F1`: renders seed-once `.config/mise/conf.d/desktop.toml` | Keep as-is (`@tauri-apps/cli` lives in pnpm catalog) | — |
| `blocks/desktop/ci/build.yml.jinja` | `Block-fragment` (`blocks/desktop/`, protected) | `F1`: renders `desktop-build` job in `.github/workflows/ci.yml` | Pass `pyo3=false` to `ci.rust_setup()`; optional `matrix == 'full'` macOS/Windows check | `G8`, `Q3`, `D4.1` |
| `includes/ci.jinja` | `Template-managed` (`includes/`, protected) | `F1`/`F2`: supplies `pinned` runner map, `rust_setup()`, `webview_libs()`, and apt `registry_endpoints` | Add LTS Linux runner entry for `desktop` release; add `pyo3=true` flag to `rust_setup()` | `G1`, `G8`, `Q1`, `D1.1`, `D4.1` |
| `template/.github/workflows/release.yml.jinja` | `Template-managed` (`template/`, protected) | `F2`: builds cross-OS installers, runs `actions/attest`, SPDX 3.0 SBOMs, `SHA256SUMS`, and publishes draft release | Switch Linux runner to LTS Ubuntu (`Q1`), pass `pyo3=false`, optional multi-arch (`Q4`) | `G1`, `G8`, `Q1`, `Q4`, `D1.1`, `D1.3`, `D4.1` |
| `template/.config/mise/tasks/repo/_metadata.py.jinja` | `Template-managed` (`template/`, protected; synced by `mise run self`) | `F1`: `repo:gen` writes `Derived` `NOTICE`, `publiccode.yml`, `codemeta.json`, and `security-insights.yml` | Include `apps/desktop/src-tauri/Cargo.lock` in `NOTICE`; include desktop OS `platforms` in `publiccode.yml` | `G3`, `D3.1` |
| `template/.devcontainer/devcontainer.json.jinja` | `Template-managed` (`template/`, protected) | `F1`: Codespaces / VS Code Dev Container bootstrap (`onCreateCommand` + `postCreateCommand`) | **Already resolved on disk (`2026-11-27`):** `onCreateCommand` installs `block(b).system` (auto-picks up `file`/`wget` from `block.toml`) | `Q3a` (Resolved) |
| `template/.../apps/desktop/src-tauri/tauri.conf.json.jinja` | `Template-managed` (`template/`, becomes `Project-owned` app config) | `F1`/`F2`: configures `frontendDist`, CSP, capabilities, and cross-OS bundles; checked by `TestDesktopBlock::test_tauri_config` | Add `build.removeUnusedCommands: true`, `app.security.capabilities: ["default"]`, `bundle.macOS.signingIdentity: "-"`; optional `freezePrototype` (`Q2`) | `G2`, `G4`, `Q2`, `D1.2`, `D2.1`, `D2.2` |
| `template/.../apps/desktop/src-tauri/capabilities/default.json.jinja` | `Template-managed` (`template/`, becomes `Project-owned` ACL) | `F2`: compiled by `tauri-build` into runtime IPC ACL | Add `"local": true`; decide `"core:default"` vs narrowed core permissions (`Q2`) | `G4`, `Q2`, `D2.1`, `D2.2` |
| `template/.../apps/desktop/src-tauri/Cargo.toml.jinja` | `Template-managed` (`template/`, becomes `Project-owned` manifest) | `F1`/`F2`: isolated `[workspace]`, lints, release profile; checked by `TestDesktopBlock::test_own_cargo_workspace` & `desktop:security` | Add `panic = "abort"` in `[profile.release]`; bump `tauri` to `2.12.7` and `tauri-build` to `2.7.6`; keep `crate-type = ["rlib"]` | `G6`, `G7`, `D3.3`, `D3.4` |
| `template/.../apps/desktop/README.md.jinja` | `Template-managed` (`template/`) | `F1`/`F2`: developer & user instructions; feeds `docs:gen` package reference | Separate `desktop:format --check`, `desktop:lint`, and `desktop:security`; add `file`/`wget`; update macOS Privacy & Security note | `G2`, `G5`, `D1.2`, `D3.2` |
| `template/pnpm-workspace.yaml.jinja` | `Template-managed` (`template/`) | `F1`: root pnpm workspace & catalog (`apps/desktop`, `@tauri-apps/cli`, 7-day `minimumReleaseAge`) | Bump `@tauri-apps/cli` to `2.12.6` (9 days old on `2026-11-27`, cleared 7-day cooldown on `2026-11-25`) | `G6`, `D3.4` |
| `template/.config/mise/tasks/.../desktop/_cargo.sh.jinja` | `Template-managed` (`template/`) | `F1`: sourced helper passing `--manifest-path` + conditional `--locked`; checked by `TestShellPortability` | Keep as-is (and source from `desktop:security`) | `G5`, `D3.2` |
| `template/.agents/skills/.../desktop/SKILL.md.jinja` | `Template-managed` (`template/`) | `F1`: agent instructions for `apps/desktop/**` | Keep as-is | — |
| `template/.config/mise/conf.d/.../desktop.toml.jinja` | `Seed-once` (`_skip_if_exists`) | `F1`: per-block pin slot checked by `TestBlockWiring::test_blocks_toml_and_pins` | Keep as-is | — |
| `template/.config/mise/tasks/release/{build,notices,stamp}.jinja` & `template/init.jinja` | `Template-managed` (`template/`, protected) | `F2`: skips desktop in `release:build`, stamps `src-tauri/Cargo.toml`, writes `THIRD_PARTY_LICENSES.txt`, initializes `Cargo.lock` | Keep as-is | — |
| `apps/desktop/src-tauri/Cargo.lock` & `icons/*` | `Project-owned` (written by `copier.yml` `_tasks` / replaced via `tauri icon`) | `F1`/`F2`: locked crate graph (Renovate `cargo` manager, `osv-scanner`, `cargo-deny`, `NOTICE`) and bundle icons (`REUSE.toml`) | Keep ownership; `NOTICE` now reads `Cargo.lock` (`G3`) | `G3`, `D3.1` |
| `NOTICE`, `publiccode.yml`, `.github/{renovate.json5,dependabot.yml,filters.yml,CODEOWNERS}`, `README.md`, `DEVELOPING.md` | `Derived` (`mise run gen` -> `repo:gen` & `agents:gen`) | `F1`/`F2`: drift-checked by `gen --check` in `mise run check` | Automatically refreshed once `G3` and `G5` land | `G3`, `G5`, `D3.1`, `D3.2` |
| `copier.yml`, `extensions/blocks.py`, `src/template_tools/{adopt,matrix}.py`, `tests/integration/test_render_structure.py`, `tests/snapshots/polyglot/**` | `Generator-only` | `F1`/`F2`: template copy tasks, block composition, brownfield adoption, pairwise matrix, structural tests & snapshot diff gate | Update `TestDesktopBlock` assertions and refresh `tests/snapshots/polyglot/**` via `mise run snapshots` | `G1`–`G8` |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Quick wins / low-risk alignments (non-protected files):** Land `G2` (`signingIdentity: "-"` + README Gatekeeper note, `D1.2`), `G4` (`removeUnusedCommands`, explicit `capabilities: ["default"]`, `"local": true`, `D2.1`/`D2.2`), `G5` (`block.toml` `file`/`wget`, `env.example.jinja`, `desktop:security --locked`, `WEB_BASE_PATH=`, README task table, `D3.2`), `G6` (`tauri 2.12.7`, `tauri-build 2.7.6`, `@tauri-apps/cli 2.12.6` — all 9 days old on `2026-11-27`, `D3.4`), `G7` (`panic = "abort"`, `D3.3`), and the `blocks/desktop/block.toml` `cargo@apps/desktop/src-tauri` fix (`D3.1`). None of these alter root self-hosted workflows or affect `general`/`python` renders.
- **Structural / protected template changes (require maintainer approval):** Land `G1` (`includes/ci.jinja` + `release.yml.jinja` Linux LTS runner per `Q1`/`D1.1` & arch matrix `Q4`/`D1.3`), `G3` (`template/.config/mise/tasks/repo/_metadata.py.jinja` `NOTICE` + `publiccode.yml`, `D3.1`), and `G8` (`rust_setup(pyo3=false)` plus `Q3b` `matrix == 'full'` macOS/Windows compile check, `D4.1`). Note: `Q3a` (Dev Container `apt` setup) is **already implemented on disk (`2026-11-27`)** in `template/.devcontainer/devcontainer.json.jinja`. Propagate in order: `mise run self` (syncs root `.config/mise/tasks/repo/_metadata.py` and `.github/`), `mise run gen`, `mise run format`, and `mise run snapshots`, then verify `mise run check`, `mise run self --check`, and `mise run test-int -k polyglot`.
- **Backwards compatibility & migration impact:** No `copier.yml` `_migrations` step is needed—no paths move and no `_skip_if_exists` seed file changes shape. Existing downstream `polyglot` repos adopt every change through a normal `copier update` followed by `mise run gen` (repos that customized `tauri.conf.json` or `apps/desktop/src-tauri/Cargo.toml` may resolve standard 3-way merge markers; add a `CHANGELOG.md` note reminding `desktop` adopters to run `mise run gen` after updating so `NOTICE` picks up `apps/desktop/src-tauri/Cargo.lock`).
- **Cross-topic dependencies & boundaries:**
  - `T03` (four-tier ownership), `T23` (REUSE/`NOTICE`), and `T26` (`publiccode.yml`/metadata) own the overall `_metadata.py` design; `T45` (`G3` / `D3.1`) adds only the `apps/desktop/src-tauri/Cargo.lock` and desktop-platform branches.
  - `T10` (CI pipeline) and `T13` (release workflows) own `includes/ci.jinja`, `ci.yml`, and `release.yml`; `T45` (`G1`, `G8`) touches only the `desktop` runner pin and `rust_setup(pyo3=false)`.
  - `T28` (Dev Containers) owns `.devcontainer/devcontainer.json.jinja` (where `Q3a` `block(b).system` installation landed on disk).
  - `T36` (`rust`), `T40` (`node`), and `T41` (`web`) own root `Cargo.toml`/`.config/deny.toml`/`about.toml`, `pnpm-workspace.yaml` (`G6` touches only `@tauri-apps/cli`), and `apps/web` configs.
- **What we intentionally keep as-is:** Isolated `apps/desktop/src-tauri/` Cargo workspace (`[workspace]` + own `Cargo.lock`) to keep WebKitGTK out of core Rust CI; direct `mise run desktop:build` + `release:publish` instead of `tauri-apps/tauri-action` to preserve unified `actions/attest`, SPDX 3.0 SBOMs, `SHA256SUMS`, and immutable-release drafting; Bash 3.2-safe inline tasks in `blocks/desktop/mise.toml.jinja`; desktop-only `crate-type = ["rlib"]` (`G7`); and a zero-plugin starter shell without WebDriver E2E, `tauri-plugin-updater`, or the Isolation Pattern (`G9` / `D4.2`).

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write the final `docs/concepts/` essay until the reconciliation decisions below are approved. For interactive option cards, previews, and conflict checks, open [the T45 interactive decision package](../../.renders/decision-45-desktop.html).

### Disposition per Gap

| Gap | Decision Card | Proposed Path Forward | Disposition | Rationale & Cost |
| :--- | :--- | :--- | :--- | :--- |
| **G1: Linux release `glibc` baseline** | `D1.1` | Pin `ubuntu-22.04` (or `ubuntu-24.04` per `Q1`) for the `desktop` job's Linux leg in `template/.github/workflows/release.yml.jinja` L215 (`F2`, via `includes/ci.jinja`), and update `tests/integration/test_render_structure.py` L1970–L1974. | `Adopt (Change System)` | **Stage A:** [Tauri AppImage](https://v2.tauri.app/distribute/appimage/) & [Debian](https://v2.tauri.app/distribute/debian/) warn that building on newer Ubuntu breaks `GLIBC_X.XX` on older LTS distros. **Cost to change:** 2 protected files (`includes/ci.jinja`, `template/.github/workflows/release.yml.jinja`), 1 test, `polyglot` snapshot. **Cost to leave:** Released `.AppImage`/`.deb` crash on Ubuntu 24.04/22.04 and Debian 12/13. |
| **G2: Unsigned macOS ad-hoc signing & README** | `D1.2` | Add `"macOS": {"signingIdentity": "-"}` under `bundle` in `template/.../apps/desktop/src-tauri/tauri.conf.json.jinja` L20–L25 (`F2`), and update `template/.../apps/desktop/README.md.jinja` L20 from "right-click, Open" to macOS Privacy & Security ("Open Anyway") guidance. | `Adopt (Change System)` | **Stage A:** [Tauri macOS Signing](https://v2.tauri.app/distribute/sign/macos/) & [GitHub Pipelines](https://v2.tauri.app/distribute/pipelines/github/) state unsigned Apple Silicon apps fail as "damaged" without `"signingIdentity": "-"`. **Cost to change:** 2 non-protected template files + `polyglot` snapshot. **Cost to leave:** Apple Silicon users cannot launch downloaded `.dmg` releases. |
| **G3: `repo:gen` `NOTICE`, `publiccode.yml` & Dependabot** | `D3.1` | Update `template/.config/mise/tasks/repo/_metadata.py.jinja` (`F1`): include `apps/desktop/src-tauri/Cargo.lock` in `lock_components()` (L504–L546) and return `["web", "linux", "mac", "windows"]` in `publiccode()` (L405–L407) when `apps/desktop` exists; fix `blocks/desktop/block.toml` L14 `ecosystems` to `["cargo@apps/desktop/src-tauri"]` so Dependabot targets `/apps/desktop/src-tauri` rather than `/src-tauri` (`gen.jinja` L481). | `Adopt (Change System)` | **Stage A & Repo Audit:** Apache 2.0 `NOTICE` consistency with `release:notices`, accurate `publiccode.yml` platforms, and valid Dependabot Cargo directory. **Cost to change:** 1 protected file (`_metadata.py.jinja`), `block.toml`, tests, `mise run self`, and `polyglot` snapshot. |
| **G4: Explicit capabilities & `removeUnusedCommands`** | `D2.1`, `D2.2` | In `template/.../apps/desktop/src-tauri/tauri.conf.json.jinja` (`F2`), add `"removeUnusedCommands": true` under `build` and `"capabilities": ["default"]` under `app.security`; add `"local": true` in `capabilities/default.json.jinja`. | `Adopt (Change System)` | **Stage A:** [Capabilities](https://v2.tauri.app/security/capabilities/), [`config.rs`](https://github.com/tauri-apps/tauri/blob/dev/crates/tauri-utils/src/config.rs), `jan`, `clash-verge-rev`, and `tauri/examples/api` strip dead IPC commands and prevent accidental activation of stray files in `capabilities/`. **Cost to change:** 2 non-protected files + `polyglot` snapshot. |
| **G5: Task hygiene, `apt` prereqs, README & `.env.example`** | `D3.2` | In `F1`/`F2`: (1) fix `apps/desktop/README.md.jinja` L11–L16 to separate `desktop:format --check`, `desktop:lint`, and `desktop:security`; (2) add `file` and `wget` to `blocks/desktop/block.toml` `system` (automatically picked up by CI and `.devcontainer/devcontainer.json`) and `README.md.jinja` L18; (3) add `blocks/desktop/env.example.jinja` documenting `DESKTOP_BUNDLES` and `DESKTOP_BUILD`; (4) pass `--locked` (when `Cargo.lock` exists) in `desktop:security`; (5) prefix `WEB_BASE_PATH=` in `desktop:web`. | `Adopt (Change System)` | **Stage A & Repo Conventions:** [Tauri Prerequisites](https://v2.tauri.app/start/prerequisites/) includes `file` and `wget`; `AGENTS.md` requires every env setting documented in `.env.example`; clearing `WEB_BASE_PATH` prevents broken desktop asset paths if `.env` sets a Pages subpath. |
| **G6: Tauri `2.12.7` / `2.7.6` / `@tauri-apps/cli 2.12.6` bumps** | `D3.4` | Bump `tauri-build` -> `2.7.6`, `tauri` -> `2.12.7` (`Cargo.toml.jinja` L25, L28) and `@tauri-apps/cli` -> `2.12.6` (`pnpm-workspace.yaml.jinja` L80) across `F1`/`F2` (`2.12.6` is 9 days old on `2026-11-27`, clearing its 7-day cooldown on `2026-11-25`). | `Adopt (Change System)` | **Stage A:** [`CHANGELOG.md`](https://github.com/tauri-apps/tauri/blob/dev/crates/tauri/CHANGELOG.md) fixes MIME sniffing (`tauri-utils 2.10.4`), `tracing` deadlock, Linux touch-drag crash, macOS restart focus theft, and Windows screen-reader hit-testing. |
| **G7: `[profile.release]` `panic = "abort"` vs `rlib` crate-type** | `D3.3` | Add `panic = "abort"` to `[profile.release]` in `template/.../apps/desktop/src-tauri/Cargo.toml.jinja` L39–L42 (`F2`); keep `[lib] crate-type = ["rlib"]` (L20–L22) and `opt-level` default documented as intentional. | `Adopt` (`panic = "abort"`) / `Keep` (`rlib`) | **Stage A:** [Tauri App Size](https://v2.tauri.app/concept/size/) recommends `panic = "abort"`; keeping `rlib` avoids Windows Cargo `#8519` stem collisions (documented in `hoppscotch`). |
| **G8: `desktop` CI `pyo3` skip & `matrix == 'full'` OS check** | `D4.1` (`S4`) | Skip creating the unused `pyo3` `.venv` in `includes/ci.jinja` `rust_setup()` (`L217–L239`) via `pyo3=false` in `desktop-build` (`F1`) and `release \| desktop` (`F2`); decide `matrix == 'full'` macOS/Windows `desktop` compile checks in `Q3b` (`Q3a` Dev Container `apt` install is already live on disk as of `2026-11-27`). | `Adopt` (`pyo3` skip) / `Open Question` (`Q3b`) | **Stage A & Repo Audit:** `src-tauri` is an isolated non-`pyo3` crate; skipping `.venv` saves CI setup time while `matrix == 'full'` avoids release-tag-only macOS/Windows surprises. |
| **G9: Omitted optional features (WebDriver E2E, `tauri-plugin-updater`, Isolation Pattern, multi-arch, `mock_builder`)** | `D1.3`, `D4.2` | Keep the minimal zero-plugin starter shell without WebDriver E2E, `tauri-plugin-updater`, or the Isolation Pattern across `F1`/`F2` (document rationale + opt-in guidance in Stage D; decide multi-arch release bundles in `Q4` / `D1.3`). | `Keep (Document Rationale)` | **Stage A:** Web UI is already Playwright + `axe` tested via `web:test-e2e`; updater requires signing keys and manifest endpoints; Isolation Pattern targets untrusted third-party JS frontends. |

### Planned Stage C System Changes *(Pending Approval)*

Paths marked **[PROTECTED]** fall under `AGENTS.md`'s protected-paths rule and require explicit approval here before editing in Stage C:

- [ ] **[PROTECTED]** `includes/ci.jinja` and `template/.github/workflows/release.yml.jinja` (`F1`, `F2`, `D1.1`, `D1.3`, `D4.1`): pin the `release | desktop` Linux runner to the approved LTS image (`ubuntu-22.04` or `ubuntu-24.04` per `Q1`), add a `pyo3=true` flag to `rust_setup()` (passing `pyo3=false` from `desktop-build` and `release | desktop`), and apply any approved multi-arch release matrix (`Q4`).
- [ ] **[PROTECTED]** `blocks/desktop/ci/build.yml.jinja` *(renders `.github/workflows/ci.yml`)* (`F1`, `D4.1`): pass `pyo3=false` to `ci.rust_setup()`, and if `Q3b` is approved, run `desktop:lint` + `desktop:test-unit` on macOS/Windows when `inputs.matrix == 'full'`.
- [ ] **[RESOLVED `2026-11-27`]** `template/.devcontainer/devcontainer.json.jinja` (`F1`, `S4`): already installs `block(b).system` for non-`core` enabled blocks via `onCreateCommand`; no extra Dev Container change needed once `file` and `wget` are added to `blocks/desktop/block.toml`.
- [ ] **[PROTECTED]** `template/.config/mise/tasks/repo/_metadata.py.jinja` *(renders `.config/mise/tasks/repo/_metadata.py`)* (`F1`, `D3.1`): read `apps/desktop/src-tauri/Cargo.lock` in `lock_components()` for `NOTICE`, and include desktop OS platforms in `publiccode()` when `apps/desktop` exists (`G3`).
- [ ] `template/{% if enabled_blocks | select('in', ['api', 'desktop']) | list %}apps{% endif %}/{% if 'desktop' in enabled_blocks %}desktop{% endif %}/src-tauri/tauri.conf.json.jinja` (`F2`, `D1.2`, `D2.1`): add `"removeUnusedCommands": true` under `build`, `"capabilities": ["default"]` under `app.security`, and `"macOS": {"signingIdentity": "-"}` under `bundle` (`G2`, `G4`).
- [ ] `template/{% if enabled_blocks | select('in', ['api', 'desktop']) | list %}apps{% endif %}/{% if 'desktop' in enabled_blocks %}desktop{% endif %}/src-tauri/capabilities/default.json.jinja` (`F2`, `D2.1`, `D2.2`): add `"local": true` (`G4`).
- [ ] `template/{% if enabled_blocks | select('in', ['api', 'desktop']) | list %}apps{% endif %}/{% if 'desktop' in enabled_blocks %}desktop{% endif %}/src-tauri/Cargo.toml.jinja` (`F1`, `F2`, `D3.3`, `D3.4`): add `panic = "abort"` to `[profile.release]`, and bump `tauri` to `2.12.7` and `tauri-build` to `2.7.6` (`G6`, `G7`).
- [ ] `template/{% if 'node' in enabled_blocks %}pnpm-workspace.yaml{% endif %}.jinja` (`F1`, `D3.4`): bump `@tauri-apps/cli` to `2.12.6` (`G6`).
- [ ] `template/{% if enabled_blocks | select('in', ['api', 'desktop']) | list %}apps{% endif %}/{% if 'desktop' in enabled_blocks %}desktop{% endif %}/README.md.jinja` (`F1`, `F2`, `D1.2`, `D3.2`): fix `desktop:lint` vs `desktop:format --check` + `desktop:security` rows, add `file` and `wget` to `apt-get install`, and replace "right-click, Open" with Privacy & Security guidance (`G2`, `G5`).
- [ ] `blocks/desktop/block.toml`, `blocks/desktop/mise.toml.jinja`, and new `blocks/desktop/env.example.jinja` (`F1`, `F2`, `D3.1`, `D3.2`): add `file` and `wget` to `system`, change `cargo@src-tauri` to `cargo@apps/desktop/src-tauri`, add `--locked` (when `Cargo.lock` exists) in `desktop:security`, prefix `WEB_BASE_PATH=` in `desktop:web`, and document `DESKTOP_BUNDLES` and `DESKTOP_BUILD` in `env.example.jinja`.
- [ ] `tests/unit/` and `tests/integration/test_render_structure.py` (`F1`, `F2`): update `TestDesktopBlock::test_ci_and_release_jobs` (`L1961–L1975`) for the Linux LTS release runner and add assertions for `G2`, `G3`, `G4`, and `G5`.
- [ ] Propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`, then verify `mise run check`, `mise run self --check`, and `mise run test-int -k polyglot`.

### Open Questions for Maintainer Review

- **Q1 (`D1.1` / `G1` — Linux release runner baseline in `includes/ci.jinja` & `release.yml.jinja`, `F2`):** Should `release | desktop` build Linux installers on `ubuntu-22.04` (broadest `glibc` compatibility covering Ubuntu 22.04+ and Debian 12+, per Tauri's own AppImage/Debian guides; standard support ends April 2027) or `ubuntu-24.04` (runner supported through 2029, covers Ubuntu 24.04+ and Debian 13+ while dropping Ubuntu 22.04 / Debian 12)?
  - *Recommendation (`D1.1=A`):* `ubuntu-22.04` today for maximum LTS/Debian 12 compatibility, with a comment noting migration to `ubuntu-24.04` before Ubuntu 22.04 EOL in April 2027.
- **Q2 (`D2.2` / `G4` — `freezePrototype` & `core:default` scope in `tauri.conf.json.jinja` & `capabilities/default.json.jinja`, `F2`):** Should `tauri.conf.json` also enable `"freezePrototype": true`, and should `capabilities/default.json` narrow `"core:default"` to explicit `core:{window,app,event}:default`?
  - *Recommendation (`D2.2=A`):* Keep `"core:default"` (read-only for window APIs) and leave `freezePrototype` unset by default until tested against both Next.js 16 and Astro 7 hydration bundles.
- **Q3 (`D4.1` / `G8` — `matrix == 'full'` cross-OS CI in `blocks/desktop/ci/build.yml.jinja`, `F1`):** *(Note: `Q3a` Dev Container `apt` installation landed on disk in `template/.devcontainer/devcontainer.json.jinja` L15–L32 as of `2026-11-27`.)* For `Q3b`, should `blocks/desktop/ci/build.yml.jinja` run `desktop:lint` and `desktop:test-unit` on macOS and Windows when `inputs.matrix == 'full'` (nightly / `ci:full-os`)?
  - *Recommendation (`D4.1=A`):* Yes—without cross-OS `matrix == 'full'` coverage, platform-specific macOS/Windows `cfg()` Rust/Tauri breaks are only caught on a release tag.
- **Q4 (`D1.3` / `G9` — Multi-arch release installers in `release.yml.jinja`, `F2`):** Should `release.yml`'s `desktop` job build universal macOS binaries (`--target universal-apple-darwin` on `macos-26`) and/or add `ubuntu-22.04-arm` (or `ubuntu-24.04-arm`) for Linux ARM64?
  - *Recommendation (`D1.3=A`):* Keep single-arch (`macos-26` arm64, Linux x86_64, Windows x64) for the template default to limit release runner minutes, unless Intel Mac or Linux ARM64 desktop users are a stated target.

### Sign-Off Record

- **Decision Status:** `Pending` *(`Pending` | `Approved` | `Changes Requested`)*
- **Approved By:** Pending maintainer review
- **Date:** Pending
- **Notes:** Stage A & B complete (`2026-11-24`); live-disk re-verified (`2026-11-27`, noting `.config/mise/`, `.config/deny.toml`, resolved Dev Container apt setup `Q3a`, and `cargo@src-tauri` Dependabot path finding). Interactive decision package generated at `.renders/decision-45-desktop.html` (gitignored). Awaiting maintainer decisions on `D1.1`–`D4.2`.

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:** Pending Stage B sign-off
- **Checks Run:** Pending Stage B sign-off

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/blocks/desktop.md` *(to be authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile, after Stage B/C)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, `.config/vale/styles/config/vocabularies/Project/accept.txt`, [PRD](../docs-deep-dives-prd.md) status
- **Verification Results:**
  - Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (pending Stage D)
  - `mise run format --check && mise run check` (pending Stage D)
  - `mise run docs:links && mise run docs:prose` (pending Stage D)
  - `mise run self --check` (pending Stage C/D)

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
