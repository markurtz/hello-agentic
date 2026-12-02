---
title: "Installation"
description: "Install mise, uv, and copier with the extension loader to render and develop template repositories."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Installation

Install `mise` first: run `mise trust` inside any cloned template or rendered repository before running `mise run setup` (which installs `uv` and every pinned project tool). Working in a rendered repo needs only `mise`.

## Prerequisites

- git
- For the `rust`, `cli`, `python-ext`, `wasm` and `desktop` blocks: [rustup](https://rustup.rs), which installs the toolchain each repo pins.
- For the `desktop` block on Linux: the webview libraries (`libwebkit2gtk-4.1-dev librsvg2-dev libxdo-dev libssl-dev libayatana-appindicator3-dev`).
- For the `oci` and `db` blocks: Docker, and a free Docker account for `docker login dhi.io` (the images are Docker Hardened Images). Without the login, image builds skip with a notice.

## mise

```bash
curl https://mise.run | sh
```

See the [mise docs](https://mise.jdx.dev/getting-started.html) for shell activation and other installers. Every other tool (`uv`, `prek`, `rumdl`, `tombi`, `oxfmt`, `gitleaks`, and so on) is pinned per repo in `.config/mise/conf.d/*.toml` and installed by `mise trust && mise run setup`.

## copier

Install `uv` globally with `mise` and install `copier` with `copier-template-extensions` via `uv tool install`:

```bash
mise use --global uv
uv tool install copier --with copier-template-extensions
```

> [!NOTE]
> **Why the extension loader:** The template loads its own Jinja extensions from `extensions/` by file path. Copier does not do that on its own, so [copier-template-extensions](https://github.com/copier-org/copier-template-extensions) is installed alongside it.

## Trusting the template

The template runs code (extensions and post-render tasks), so `copier` asks for trust. Pass `--trust` on each command, or trust the template once in Copier's settings file (`~/.config/copier/settings.yml`, or `$COPIER_SETTINGS_PATH`):

```yaml
trust:
  - https://github.com/markurtz/hello-agentic
```

## Verifying

```bash
copier --version
mise --version
```
