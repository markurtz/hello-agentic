---
name: release
description: How releases work and what agents must never do during one. Use when a task mentions versions, tags, the changelog or publishing.
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-apache2.0 project
Managed by markurtz/template (version in .copier-answers.yml) — local edits are kept by copier update but may conflict
-->

# Release

Releases are automated from Conventional Commits:

1. Every merge to `main` updates one release pull request titled `release: vX.Y.Z`. It stamps the version and writes the `CHANGELOG.md` section from the commits since the last tag.
1. A maintainer merges the release pull request. That tags the release and publishes the artifacts with SBOMs and attestations.
1. The `release:rc` label on the release pull request cuts a release candidate instead; `release:skip` on a pull request leaves it out of the changelog.

## What Agents Do

- Write pull request titles as Conventional Commits with a known scope, because they become the changelog.
- Mark breaking changes with `!` (for example `feat(core)!: drop the old config`) and explain the migration in the description.

## What Agents Never Do

- Create, move or delete tags.
- Publish packages, images or GitHub releases.
- Edit released `CHANGELOG.md` sections or the release pull request by hand.
- Merge any pull request.
