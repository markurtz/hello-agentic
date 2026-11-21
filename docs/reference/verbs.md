<!--
Copyright 2026 markurtz

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
-->

# Verbs

Every rendered repo has these root verbs. Each one runs `<block>:<verb>` in the enabled blocks that implement it.

{{ verb_reference() }}

| Verb | Does |
| :-- | :-- |
| `mise run check` | format check, lint, types, unit tests, and derived files up to date |
| `mise run check:fast` | format check, lint and types on changed files only |
| `mise run gen` | Regenerate derived files (`--check` fails on drift instead) |
