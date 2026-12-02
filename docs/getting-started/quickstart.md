---
title: "Quick Start"
description: "Render a new repository with copier or initialize from a showcase repo and run the first checks."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Quick Start

## Render a new repo

```bash
copier copy --trust https://github.com/markurtz/hello-agentic my-project
cd my-project
mise run setup
mise run check
```

copier asks for the project name, size and blocks; every question has a default (see the [question reference](../reference/questions.md)). After rendering it runs `git init` and `mise run gen`, which writes `AGENTS.md`, `CODEOWNERS`, the Renovate config and the other [derived files](../guides/blocks.md#derived-files).

### Non-interactive

```bash
copier copy --trust --defaults https://github.com/markurtz/hello-agentic my-project \
  --data project_name="My Project" --data owner=my-org --data maintainer=my-org/maintainers \
  --data author_name="My Team" --data author_email=team@example.com
```

Set `owner`, `maintainer`, `author_name` and `license_holder` (it defaults to `author_name`) for your project: their defaults name the generator's author. For an organization, `maintainer` is one of its teams (`org/team`), since an organization login cannot own code or approve releases.

## From a showcase

1. Click **Use this template** on a showcase repo, such as [hello-agentic-apache2.0](https://github.com/markurtz/hello-agentic-apache2.0).
1. Clone your copy, then run `mise trust && mise install` (it installs copier and uv) and `mise run hello-agentic:init`. It asks every question, renders the same template version fresh, replaces the showcase's files, runs `mise run gen` and, for a Python repo, writes a fresh `uv.lock`. Add `--strip` to also remove the demo code. It refuses to run on a repo with more than the one template commit unless you pass `--force`.
1. Review with `git status` and commit.

Both paths end with a `.copier-answers.yml`, so `copier update` keeps working.

## Customization boundaries

| What you want to change | Where to edit | How it stays in sync |
| :-- | :-- | :-- |
| Project code, docs prose, `CHANGELOG.md`, `ROADMAP.md`, tool pins in `.config/mise/conf.d/*.toml` | Edit freely in place | Owned by your repo; `copier update` skips or three-way merges |
| `CODEOWNERS`, `AGENTS.md`, `SECRETS.md`, `.github/{renovate.json5,dependabot.yml,settings.toml}` regions, `README.md` marker blocks | Edit `.config/{community,agents,blocks}.toml`, `CITATION.cff`, or `.env.example` | Run `mise run gen` (and `mise run gen --check` in CI) |
| Workflows, actions, `.config/mise/tasks/`, linters, skills | Upstream `markurtz/hello-agentic` releases | Updated via `mise run hello-agentic:update` (`copier update --trust`) |

## What to run next

| Command | Does |
| :-- | :-- |
| `mise tasks` | Lists every verb in the repo |
| `mise run check` | Format check, lint, types, unit tests and derived-file drift |
| `mise run hello-agentic:blocks` | Turns blocks on or off through `copier update` |

## Set up GitHub

Push the repo, then follow [GitHub Setup and Releasing](../guides/github-setup.md): `mise run repo:apply` applies the settings, and the bots app and the secrets in `.github/SECRETS.md` turn on publishing, the weekly update PRs and the CI agent jobs. Until then those jobs skip with a notice. [Troubleshooting](../guides/troubleshooting.md) covers the common snags.
