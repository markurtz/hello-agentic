---
title: "Updating Rendered Repos"
description: "How automated copier updates (dependencies.yml), local edits, and versioned migrations keep rendered repositories current."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Updating Rendered Repos

When `dependency_updater` is set to `renovate` (default), a rendered repo receives template changes automatically through `.github/workflows/dependencies.yml`, which runs Renovate's `copier` manager against new generator tags in `.copier-answers.yml` and opens a `copier update` PR. Repos configured with `dependabot` or `none` apply template updates via `mise run template:update`.

## How a change reaches your repo

1. A generator release tags `vX.Y.Z` and lists any **Migrations** in the changelog.
1. When self-hosted Renovate is active (`dependencies.yml`), it runs `copier update` with template tasks allowed (so derived files regenerate cleanly) and opens or updates the PR for a person to merge; otherwise run `mise run template:update` manually. Read the release's **Migrations** notes in the generator's changelog while reviewing it.
1. Conflicts stay as inline markers and the PR is labelled for a human or an agent.

## Local edits

Vendored files carry a header line, `Managed by markurtz/template`, with no version, so updates do not rewrite every header; `.copier-answers.yml` records the version. Copier keeps your edits to them, though an edit near a template change can conflict. In hybrid docs (`README.md`, `DEVELOPING.md`, community policies), keep handwritten prose outside `<!-- >>> template:<name> -->` regions (and `# >>> template:repo-gen` in `.gitignore` and `.github/settings.toml`), while `AGENTS.md` preserves hand-written notes inside `<!-- agents:keep:<id> -->` markers. See [The Four-Tier File Ownership Model](../concepts/architecture/generated-and-owned-files.md) for the full ownership model.

## Migrations

A release that moves files or needs manual steps is a major version. Its migrations run inside `copier update`, are idempotent, and are covered by the generator's update tests.

Migrations live in `src/template_tools/migrations/` and are listed under `_migrations` in `copier.yml`. copier runs them with its own Python when an update crosses their version, so they use only the standard library. The current steps:

| Step | Since | What it does |
| :-- | :-- | :-- |
| `raise-pins` | v0.2.0 | Raises a tool pin in `.config/mise/conf.d/` to the minimum the template needs (uv 0.13.9), and only when the repo's pin is an older plain version |
| `move-tests-python` | v0.2.0 | Moves `tests/python/<tier>` to `tests/<tier>`, keeping any file that would overwrite one and reporting it |
