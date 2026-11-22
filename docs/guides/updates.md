<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Updating Rendered Repos

Every rendered repo receives template changes through a weekly `copier update` PR on a `copier/update` branch.

## How a change reaches your repo

1. A generator release tags `vX.Y.Z` and lists any **Migrations** in the changelog.
1. The weekly maintenance job runs `copier update --trust --defaults --conflict inline` and opens or updates the PR, copying the migrations section into the PR body.
1. Conflicts stay as inline markers and the PR is labelled for a human or an agent.

## Local edits

Vendored files carry a header line, `Managed by markurtz/template`, with no version, so updates do not rewrite every header; `.copier-answers.yml` records the version. copier keeps your edits to them, but an edit near a template change can conflict. Prefer the hand-written sections that derived files keep between `<!-- agents:keep:<id> -->` markers.

## Migrations

A release that moves files or needs manual steps is a major version. Its migrations run inside `copier update`, are idempotent, and are covered by the generator's update tests.
