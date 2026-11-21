<<<<<<< HEAD
---
title: "Examples"
description: "Runnable examples, one per task."
---

# Examples

Runnable examples, one folder per task under `examples/`. Each one checks its own results and runs in `mise run test-examples`, so the code shown here keeps working.

<div class="grid cards" markdown>

-   **[General showcase](general.md)**

    ---

    Community and policy files, the full .github/, mise verbs and a Zensical docs site, with no language code.

    Beginner · cli

-   **[Smallest render](minimal.md)**

    ---

    The core block alone, so nothing in core leans on another block.

    Beginner · cli

-   **[Python showcase](python.md)**

    ---

    A root package built with hatchling and gitversioned, uv groups, ruff, ty, pytest tiers, Sybil, coverage and the docs site.

    Intermediate · cli

-   **[Polyglot showcase](polyglot.md)**

    ---

    The python showcase plus Rust crates, a Python binding, WebAssembly, a Next.js app, a FastAPI service, notebooks and a desktop app.

    Advanced · cli

</div>
=======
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

# Examples

Each example is a set of copier answers in [`examples/`](https://github.com/markurtz/template/tree/main/examples). They double as test fixtures: every one is rendered, checked and snapshotted on every PR.

| Example | Size | Blocks | Published as |
| :-- | :-- | :-- | :-- |
| [`general`](https://github.com/markurtz/template/tree/main/examples/general) | general | core, docs | [template-apache2.0](https://github.com/markurtz/template-apache2.0) |
| [`minimal`](https://github.com/markurtz/template/tree/main/examples/minimal) | general | core | Not published |

```bash
mise run render general
```
>>>>>>> 1bf5673f (refactor(core): align the generator with the disdantic standards)
