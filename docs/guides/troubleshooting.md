---
title: "Troubleshooting"
description: "Fixes for common rendering, local setup, lint/check, and GitHub automation issues."
render_macros: false
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Troubleshooting

## Rendering

| Symptom | Fix |
| :-- | :-- |
| copier stops on `extensions/...` or an unknown Jinja extension | Install copier with the loader: `uv tool install copier --with copier-template-extensions` |
| copier asks to trust the template on every run | Pass `--trust`, or add `https://github.com/markurtz/hello-agentic` under `trust:` in copier's settings file |
| A validator rejects the project name | Names are one line, without `-->` or Jinja markers (`{{`, `{%`) |
| `size` hides blocks you wanted (`primary` does not) | `size` controls which blocks are offered (`polyglot` offers all blocks, while `rust` and `web` offer only `docs` and `oci`); `primary` only chooses which block lives at `.` — see [Choosing the primary](polyglot.md#choosing-the-primary) |

## Setting up a render

| Symptom | Fix |
| :-- | :-- |
| `mise run setup` cannot find `cargo` | Install [rustup](https://rustup.rs); it installs the toolchain `rust-toolchain.toml` pins on first use |
| The desktop build fails to link on Linux | Install the webview libraries: `libwebkit2gtk-4.1-dev librsvg2-dev libxdo-dev libssl-dev libayatana-appindicator3-dev` |
| Image builds, `docker compose up` or `db:test-e2e` print "skipped (not logged in to dhi.io)" | Docker Hardened Images need a free Docker account: `docker login dhi.io` |
| `.claude/skills` is a plain file (Windows) | Turn on Developer Mode and `git config core.symlinks true`, then `git checkout -- .claude/skills`; until then `mise run setup` keeps a local copy in sync |

## Checks

| Symptom | Fix |
| :-- | :-- |
| `gen --check` says a derived file is out of date | `mise run gen`, then commit the result |
| `agents:compile --check` fails | `mise run agents:compile` after editing an `agent-*.md`, then commit the `.lock.yml` with it |
| `python-ext:lint` says the stubs are out of date | `mise run python-ext:stubs` after changing the Rust bindings |
| `api:lint` says `openapi.json` is out of date | `mise run api:openapi` after changing a route or model |
| `db:lint` fails | `mise run db:revision "<what changed>"` writes the migration for a changed table |

## On GitHub

| Symptom | Fix |
| :-- | :-- |
| The weekly `copier update` and mise bump PRs never open, and release-manual cannot tag | The bots app is missing; see [GitHub Setup](github-setup.md#2-create-the-bots-app) |
| Image and Postgres jobs pass with a "No DHI_TOKEN" notice | Add `DHI_USERNAME` and `DHI_TOKEN` to the `dhi` environment (`.github/SECRETS.md`) |
| An agent job never starts | Its channel is off (`.config/agents.toml`), the engine's key is missing from the `agents` environment, or the commenter lacks write access |
| A `settings-drift` issue opened | GitHub's settings were changed by hand: run `mise run repo:apply`, or change `.github/settings.toml` to match |
| The `copier update` PR has conflicts | Resolve the inline markers it left and merge; see [Updating Rendered Repos](updates.md) |
