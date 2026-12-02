---
title: "How Blocks Compose"
description: "How markurtz/hello-agentic blocks combine metadata, thin template shells, verbs, tool pins, and derived files."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# How Blocks Compose

A **block** is a unit a render can turn on: core, docs, python, rust, web, oci and so on. One name is used everywhere for a block: its folder, its verb prefix (`docs:build`), its label (`block:docs`), its commit scope and its CODEOWNERS entry.

## Where a block's pieces live

| Piece | Location | Mechanism |
| :-- | :-- | :-- |
| Metadata | `blocks/<block>/block.toml` | Read by `extensions/blocks.py` |
| Fragments for shared files | `blocks/<block>/*.jinja` | Included by the thin shells in `template/` |
| Files the block owns | `template/` under a conditional name | `{% raw %}{% if 'docs' in enabled_blocks %}docs{% endif %}{% endraw %}` renders only when the block is on |
| Tool pins | `blocks/<block>/tools.toml.jinja` | Rendered once to `.config/mise/conf.d/<block>.toml` |

> [!NOTE]
> **Why owned files sit in `template/`:** Copier renders only its `_subdirectory`, so files a block owns live in `template/` under conditional names. `blocks/<block>/` keeps the metadata and the fragments that shared files include.

## Shared files

Shared files such as `.config/mise/config.toml`, `.gitignore` and the workflows are thin shells that loop over the enabled blocks and include each block's fragment:

```jinja
{% raw %}{% for name in enabled_blocks %}
{% include 'blocks/' ~ name ~ '/mise.toml.jinja' ignore missing %}
{% endfor %}{% endraw %}
```

Composition happens on text, with no merge step after rendering. Workflow shells collect the job ids the fragments produced, so the required `ci-ok` job always needs every job.

## Verbs

`mise run <verb>` at the root runs `<block>:<verb>` in every enabled block that declares the verb in its `block.toml`. A root verb that no enabled block implements prints a skip line and exits 0, so the same commands work in every size. See the [verb reference](../reference/verbs.md).

## Tool pins

Each block's pins render once into `.config/mise/conf.d/<block>.toml`. copier never overwrites them on update; Renovate's mise manager owns them from then on, with a weekly `toolchain` pull request.

## Derived files

`mise run gen` regenerates files that follow from the enabled blocks: `AGENTS.md`, `CODEOWNERS`, `.github/renovate.json5` (or `.github/dependabot.yml` when `dependency_updater = "dependabot"`), the labeler and change filters, `.github/SECRETS.md` and the generated section of `.gitignore`. `mise run check` fails when any of them is out of date.
