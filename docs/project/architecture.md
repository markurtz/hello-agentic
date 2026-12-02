---
title: "Architecture"
description: "How the markurtz/hello-agentic repository is laid out and how a change flows through it."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Architecture

This page is the concise structural map of `markurtz/hello-agentic` (covering OSPS-SA-01.01). For deeper rationale, trade-offs, and external standards behind each subsystem, see [Concepts](../concepts/index.md).

## Repository Layout

`markurtz/hello-agentic` is the Copier generator source and is itself a `python`-size render of its own template (`.config/self.yml`). Edit template sources rather than generated copies, then synchronize root files and snapshots.

```mermaid
flowchart LR
    cfg["copier.yml and extensions"] --> tpl["template and blocks and includes"]
    tpl --> self["mise run self"]
    tpl --> snap["mise run snapshots"]
    self --> root["Root managed files and tools"]
    tools["src/hello_agentic"] --> check["mise run check and tests"]
```

| Path | Role |
| :--- | :--- |
| `copier.yml`, `extensions/` | Prompt definitions, validators, migrations, post-render tasks, and self-contained Jinja extensions (`blocks`, `fmt`, `names`, `versions`) |
| `template/`, `blocks/`, `includes/` | Rendered tree (`template/`), block manifests/fragments (`blocks/<block>/`), and shared Jinja macros (`includes/`) |
| `defaults/` | Generator for the owner's `<owner>/.github` organization defaults repository (`mise run defaults`) |
| `src/hello_agentic/` | Generator CLI and tooling (`render`, `selfhost`, `snapshots`, `matrix`, `adopt`, `defaults`, `migrations`) |
| `examples/`, `tests/` | Showcase specs (`examples/manifest.toml`), unit/integration/e2e/render/matrix tests, and committed normalized `tests/snapshots/` |
| `docs/`, `.config/`, `.github/` | Generator documentation site (`zensical.toml`), centralized tool configs, self-hosted workflows, and community policies |

The [Development Guide](developing.md) lists every block, its folder, and the generated package graph.

## How a Change Flows

```mermaid
flowchart LR
    edit["Edit sources"] --> sync["self and snapshots"]
    sync --> check["mise run check"]
    check --> pr["Pull request"]
    pr --> ci["CI and render tests"]
    ci --> main["main and release"]
```

1. **Edit template or tool sources:** Update `template/`, `blocks/`, `includes/`, `extensions/`, `copier.yml`, `defaults/`, or `src/hello_agentic/`.
2. **Synchronize self-hosted root and snapshots:** Run `mise run self` to update managed root files, `mise run gen` for derived files, and `mise run snapshots` when rendered output changes.
3. **Verify locally and in CI:** Run `mise run check` (format check, lint, types, unit tests, and derived/self-host drift) plus `mise run test-int` / `mise run test-renders` before opening a pull request. Merging a release PR tags the release, and the release workflow builds, attests, and publishes `hello-agentic`.
