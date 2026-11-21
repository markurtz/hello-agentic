<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Verbs

Every rendered repo has these root verbs. Each one runs `<block>:<verb>` in the enabled blocks that implement it.

{{ verb_reference() }}

| Verb | Does |
| :-- | :-- |
| `mise run check` | format check, lint, types, unit tests, and derived files up to date |
| `mise run check:fast` | format check, lint and types on changed files only |
| `mise run gen` | Regenerate derived files (`--check` fails on drift instead) |
