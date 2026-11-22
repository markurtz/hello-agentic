<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
-->

# template-polyglot desktop

The web app (`apps/web`) in a native window, built with [Tauri 2](https://tauri.app) on the system webview. `src-tauri/` is a Rust crate in its own Cargo workspace, so the rust block's jobs never build it.

| Task | What it does |
| :-- | :-- |
| `mise run desktop:serve` | Run the app against the web dev server, with live reload |
| `mise run desktop:lint` | rustfmt check and clippy on `src-tauri` |
| `mise run desktop:test-unit` | `cargo test` on `src-tauri` |
| `mise run desktop:build` | Unsigned installers for this OS in `src-tauri/target/release/bundle/` |

Linux builds need the system webview libraries: on Debian or Ubuntu, `sudo apt-get install libwebkit2gtk-4.1-dev librsvg2-dev libxdo-dev libssl-dev libayatana-appindicator3-dev`. macOS and Windows have theirs.

Releases attach the installers to the GitHub release, unsigned: macOS asks to confirm the first launch (right-click, Open) and Windows SmartScreen shows a warning. Signing needs certificates; see the [Tauri distribution guide](https://tauri.app/distribute/).

The icons in `src-tauri/icons/` are placeholders: replace them with `pnpm exec tauri icon <your-1024px.png>` in this folder.
