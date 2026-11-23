<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Updating Rendered Repos

Every rendered repo receives template changes through a Renovate pull request: the repo's `renovate.yml` workflow runs Renovate's copier manager, which notices each new generator tag in `.copier-answers.yml` and opens a `copier update` PR.

## How a change reaches your repo

1. A generator release tags `vX.Y.Z` and lists any **Migrations** in the changelog.
1. Renovate runs `copier update` with the template's tasks allowed (they regenerate the derived files) and opens or updates the PR; it waits for a person to merge. Migrations run during the update; read the release's **Migrations** notes in the generator's changelog while reviewing it. `mise run template:update` does the same by hand.
1. Conflicts stay as inline markers and the PR is labelled for a human or an agent.

## Local edits

Vendored files carry a header line, `Managed by markurtz/template`, with no version, so updates do not rewrite every header; `.copier-answers.yml` records the version. copier keeps your edits to them, but an edit near a template change can conflict. Prefer the hand-written sections that derived files keep between `<!-- agents:keep:<id> -->` markers.

## Migrations

A release that moves files or needs manual steps is a major version. Its migrations run inside `copier update`, are idempotent, and are covered by the generator's update tests.

Migrations live in `src/template_tools/migrations/` and are listed under `_migrations` in `copier.yml`. copier runs them with its own Python when an update crosses their version, so they use only the standard library. The current steps:

| Step | Since | What it does |
| :-- | :-- | :-- |
| `raise-pins` | v0.2.0 | Raises a tool pin in `.config/mise/conf.d/` to the minimum the template needs (uv 0.13.9), and only when the repo's pin is an older plain version |
| `move-tests-python` | v0.2.0 | Moves `tests/python/<tier>` to `tests/<tier>`, keeping any file that would overwrite one and reporting it |
