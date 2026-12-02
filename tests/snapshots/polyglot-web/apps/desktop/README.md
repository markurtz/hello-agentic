<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-web project
-->

# hello-agentic-polyglot-web desktop

The web app (`.`) in a native window, built with [Tauri 2](https://tauri.app) on the system webview. `src-tauri/` is a Rust crate in its own Cargo workspace, so the rust block's jobs never build it.

| Task | What it does |
| :-- | :-- |
| `mise run desktop:serve` | Run the app against the web dev server, with live reload |
| `mise run desktop:format` | Format `src-tauri` with `rustfmt` (`--check` only reports) |
| `mise run desktop:lint` | Lint `src-tauri` with `clippy` (`pedantic`, warnings fail) |
| `mise run desktop:security` | Check `src-tauri` advisories, licenses, bans, and sources (`cargo-deny`) |
| `mise run desktop:test-unit` | `cargo test` on `src-tauri` (includes `tauri::generate_context!()` capability tests) |
| `mise run desktop:build` | Build installers for this OS into `src-tauri/target/**/release/bundle/` |

## Configuration

- `DESKTOP_BUNDLES` — Comma-separated Tauri bundle formats to build (for example: `deb`, `appimage`, `dmg`, `nsis`; unset: all OS formats).
- `DESKTOP_TARGET` — Rust target triple for `tauri build --target` (for example: `universal-apple-darwin`; unset: host default).
- `DESKTOP_BUILD` — Set to `skip` during `desktop:build` to omit installer bundling (used by `release:build`).
- `WEB_BASE_PATH` — Automatically cleared to `""` (`DESKTOP_WEB=1`) during `desktop:serve`, `desktop:web`, and `desktop:build` so GitHub Pages subpath settings in `.env` never break Tauri's `/` asset root.
- `WEB_API_URL` — When set to an `http://` or `https://` origin during `desktop:serve` or `desktop:build`, its origin is validated and appended to `app.security.csp` (`connect-src`) via `--config` so the desktop window can call the API while keeping `tauri.conf.json` locked down by default.

Linux builds need the system webview and bundler libraries: on Debian or Ubuntu, `sudo apt-get install file wget libwebkit2gtk-4.1-dev librsvg2-dev libxdo-dev libssl-dev libayatana-appindicator3-dev`. macOS and Windows have theirs.

Releases attach the installers to the GitHub release: macOS bundles are ad-hoc signed (`signingIdentity: "-"`) for Apple Silicon and require confirming first launch under **System Settings > Privacy & Security > Open Anyway**, while Windows installers trigger SmartScreen warnings. Adding full notarized signing requires Apple/Windows certificates; see the [Tauri distribution guide](https://tauri.app/distribute/).

The icons in `src-tauri/icons/` are placeholders: replace them with `pnpm exec tauri icon <your-1024px.png>` in this folder.
