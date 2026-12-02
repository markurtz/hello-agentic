---
title: "Verbs"
description: "The standard mise root verbs and which enabled blocks implement each one."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Verbs

## Block Verbs

Every rendered repo has these root verbs. Each one runs `<block>:<verb>` in the enabled blocks that implement it.

{{ verb_reference() }}

## Composite Verbs

| Verb | Does |
| :-- | :-- |
| `mise run check` | format check, lint, types, unit tests, and derived files up to date |
| `mise run check:fast` | format check and per-file lint on changed files, plus full-project types |
| `mise run gen` | Regenerate derived files (`--check` fails on drift instead) |
