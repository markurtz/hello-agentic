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

# Quick Start

## Render a new repo

```bash
copier copy --trust gh:markurtz/template my-project
cd my-project
mise run setup
mise run check
```

copier asks for the project name, size and blocks; every question has a default (see the [question reference](../reference/questions.md)). After rendering it runs `git init` and `mise run gen`, which writes `AGENTS.md`, `CODEOWNERS`, Dependabot config and the other [derived files](../guides/blocks.md#derived-files).

### Non-interactive

```bash
copier copy --trust --defaults --data project_name="My Project" gh:markurtz/template my-project
```

## From a showcase

1. Click **Use this template** on a showcase repo, such as [template-apache2.0](https://github.com/markurtz/template-apache2.0).
1. Clone your copy and run `mise run template:init`. It asks for the name and options, re-renders through copier, and removes the demo code if you ask.

Both paths end with a `.copier-answers.yml`, so `copier update` keeps working.

## What to run next

| Command | Does |
| :-- | :-- |
| `mise tasks` | Lists every verb in the repo |
| `mise run check` | Format check, lint, types, unit tests and derived-file drift |
| `mise run template:blocks` | Turns blocks on or off through `copier update` |
