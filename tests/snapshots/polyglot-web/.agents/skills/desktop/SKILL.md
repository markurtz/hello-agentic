---
name: desktop
description: Conventions for the Tauri desktop app in apps/desktop/. Use when you change the desktop shell, its config or its capabilities.
paths: ["apps/desktop/**"]
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-web project
Managed by markurtz/hello-agentic (version in .copier-answers.yml) — local edits are kept by copier update but may conflict
-->

# Desktop App

## Layout

| Path | Holds |
| :--- | :---- |
| `apps/desktop/src-tauri/` | The Rust crate, a Cargo workspace of its own with its own `Cargo.lock` |
| `apps/desktop/src-tauri/tauri.conf.json` | Window, bundle and build settings; the window loads the web app's static build |
| `apps/desktop/src-tauri/capabilities/` | What the web view may call; grant the least that works |

## Rules

- The UI is the web app. Change it there; the desktop shell only adds native integration.
- A new Tauri permission goes in a capability file with a comment saying why it is needed.
- Builds are unsigned until signing secrets are set up; never commit certificates or keys.
- The Linux webview libraries are needed only by the desktop jobs; do not add them to other jobs.

## Verbs

`mise run desktop:serve` (the app with the web dev server), `desktop:lint`, `desktop:test-unit`, `desktop:build` (installers for this OS; `DESKTOP_BUNDLES` picks formats).
