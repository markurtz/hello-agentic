<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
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
1. Clone your copy, then run `mise trust && mise install` (it installs copier and uv) and `mise run template:init`. It asks every question, renders the same template version fresh, replaces the showcase's files, runs `mise run gen` and, for a Python repo, writes a fresh `uv.lock`. Add `--strip` to also remove the demo code. It refuses to run on a repo with more than the one template commit unless you pass `--force`.
1. Review with `git status` and commit.

Both paths end with a `.copier-answers.yml`, so `copier update` keeps working.

## What to run next

| Command | Does |
| :-- | :-- |
| `mise tasks` | Lists every verb in the repo |
| `mise run check` | Format check, lint, types, unit tests and derived-file drift |
| `mise run template:blocks` | Turns blocks on or off through `copier update` |
