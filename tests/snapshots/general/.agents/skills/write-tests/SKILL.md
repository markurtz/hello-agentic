---
name: write-tests
description: Add or change tests in the right tier, folder and pathway. Use whenever you change behavior.
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-apache2.0 project
Managed by markurtz/template (version in .copier-answers.yml) — local edits are kept by copier update but may conflict
-->

# Write Tests

## Tiers

| Tier | Verb | What belongs there |
| :--- | :--- | :----------------- |
| Unit | `mise run test-unit` | One module or function in isolation; no network, no services, fast |
| Integration | `mise run test-int` | Several modules together, real files, local services; link checks |
| End-to-end | `mise run test-e2e` | Built artifacts, the CLI, runnable examples |

Each block keeps its tests where its community expects them; `.config/blocks.toml` lists the enabled blocks and their folders.

## Pathways

Tag every test with one pathway, which sets how often CI runs it:

- `smoke`: fast critical-path checks, run on every pull request.
- `sanity`: core behavior and edge cases, run on pushes to `main`.
- `regression`: deep tests and past bugs, run nightly and before releases.

## Rules

- A bug fix comes with a test that fails before the fix and passes after it, tagged `regression`.
- Prefer one test class per unit under test, with a one-line docstring per test.
- Never delete or skip a failing test to get green. A flaky test gets an issue and a fix, not a retry loop.
