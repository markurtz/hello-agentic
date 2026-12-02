---
title: "Upgrade Guide"
description: "What changes when you move to a new major version of markurtz/hello-agentic."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Upgrade Guide

This page covers upgrading the generator (`hello-agentic`) and migrating rendered repositories across template releases. See [Updating Rendered Repos](../guides/updates.md) for the step-by-step `copier update` workflow and the [changelog](changelog.md) for every change per release.

## Pre-1.0 Template Migrations

Before `1.0.0`, minor releases can introduce layout changes, tool pin moves, or breaking conventions. `copier.yml` runs idempotent standard-library migrations automatically during `copier update` when crossing each version boundary:

| Release | Automatic `copier.yml` migrations | Key manual checks |
| :--- | :--- | :--- |
| **`v0.7.0` (`[Unreleased]`)** | `migrate-pypi-pins`, `migrate-taplo-to-tombi`, `migrate-v07-tools` (updates pre-`0.7` pins/configs in `.config/mise/conf.d/*.toml` and replaces `taplo` with `tombi`) | Run `mise run gen` and `mise run format` (for `rumdl`-checked `CHANGELOG.md`); rename `ignoreUntil` to `effectiveUntil` in `.config/osv-scanner.toml`; strip legacy `Third-party components` from `NOTICE`; remove `llms.txt` / `llms-full.txt` if present; review `web` / `rust` / `python-ext` / `notebooks` / `oci` migration notes in the [changelog](changelog.md) |
| **`v0.6.1`** | — | Run `mise lock` and commit `.config/mise/mise.lock` (new renders generate it; `copier update` does not) |
| **`v0.2.0`** | `raise-pins`, `move-tests-python` (relocates `tests/python/<tier>` to `tests/<tier>` and updates tool pins) | Review moved test files and run `mise run check` |

### Steps

1. Run `mise run hello-agentic:update` (or `copier update --trust --conflict inline`) in a clean working tree.
2. Resolve any inline conflict markers (`<<<` / `===` / `>>>`) left in modified files.
3. Run `mise run setup`, `mise run gen`, and `mise run check` before committing the update.
