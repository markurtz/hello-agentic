---
title: "Updating Rendered Repos"
description: "How automated copier updates (dependencies.yml), local edits, and versioned migrations keep rendered repositories current."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Updating Rendered Repos

When `dependency_updater` is set to `renovate` (default), a rendered repo receives template changes automatically through `.github/workflows/dependencies.yml`, which runs Renovate's `copier` manager against new generator tags in `.copier-answers.yml` and opens a `copier update` PR. Repos configured with `dependabot` or `none` apply template updates via `mise run hello-agentic:update`.

## How a change reaches your repo

1. A generator release tags `vX.Y.Z` and lists any **Migrations** in the changelog.
1. When self-hosted Renovate is active (`dependencies.yml`), it runs `copier update` (which evaluates template extensions and versioned `_migrations`; copy-only `_tasks` do not run on updates) using the repo's pinned global `mise` tools, then runs `postUpgradeTasks` (`mise run --quiet gen`) so derived files regenerate cleanly before opening a PR for a person to merge. Repos using Dependabot or no updater run `mise run hello-agentic:update` manually. Read the release's **Migrations** notes in the generator's changelog while reviewing it.
1. Conflicts stay as inline markers and the PR is labelled for a human or an agent.

## Local edits

Vendored files carry a header line, `Managed by markurtz/hello-agentic`, with no version, so updates do not rewrite every header; `.copier-answers.yml` records the version. Copier keeps your edits to them, though an edit near a template change can conflict. In hybrid docs (`README.md`, `DEVELOPING.md`, community policies), keep handwritten prose outside `<!-- >>> hello-agentic:<name> -->` regions (and `# >>> hello-agentic:repo-gen` in `.gitignore` and `.github/settings.toml`), while `AGENTS.md` preserves hand-written notes inside `<!-- agents:keep:<id> -->` markers. See [The Four-Tier File Ownership Model](../concepts/architecture/generated-and-owned-files.md) for the full ownership model.

## Migrations

A release that moves files or needs manual steps is a major version. Its migrations run inside `copier update`, are idempotent, and are covered by the generator's update tests.

Migrations live in `src/hello_agentic/migrations/` and are listed under `_migrations` in `copier.yml`. copier runs them with its own Python when an update crosses their version, so they use only the standard library. The current steps:

| Step | Since | What it does |
| :-- | :-- | :-- |
| `raise-pins` | v0.2.0 | Raises tool pins in `.config/mise/conf.d/` to the minimum the template needs (`uv`, `gh-aw`) when older plain versions |
| `move-tests-python` | v0.2.0 | Moves `tests/python/<tier>` to `tests/<tier>`, keeping any file that would overwrite one and reporting it |
| `migrate-pypi-pins` | v0.7.0 | Upgrades `pipx:` keys and `--with` `uvx_args` in `.config/mise/conf.d/*.toml` to lockable `pypi:` + `with = [...]` |
| `migrate-taplo-to-tombi` | v0.7.0 | Replaces `taplo` pins in `core.toml` with `tombi` and removes obsolete `.config/taplo.toml` |
| `migrate-v07-tools` | v0.7.0 | Replaces `actionlint` with `jactionlint`, removes `.config/actionlint.yaml`, adds `oxfmt` when missing, and lifts `uv`/`gh-aw` floors |
