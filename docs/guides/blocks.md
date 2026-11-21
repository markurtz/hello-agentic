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

# How Blocks Compose

A **block** is a unit a render can turn on: core, docs, python, rust, web, oci and so on. One name is used everywhere for a block: its folder, its verb prefix (`docs:build`), its label (`block:docs`), its commit scope and its CODEOWNERS entry.

## Where a block's pieces live

| Piece | Location | Mechanism |
| :-- | :-- | :-- |
| Metadata | `blocks/<block>/block.toml` | Read by `extensions/blocks.py` |
| Fragments for shared files | `blocks/<block>/*.jinja` | Included by the thin shells in `template/` |
| Files the block owns | `template/` under a conditional name | `{% raw %}{% if 'docs' in enabled_blocks %}docs{% endif %}{% endraw %}` renders only when the block is on |
| Tool pins | `blocks/<block>/tools.toml.jinja` | Rendered once to `.config/mise/conf.d/<block>.toml` |

!!! note "Why owned files sit in `template/`"
    copier renders only its `_subdirectory`, so files a block owns live in `template/` under conditional names. `blocks/<block>/` keeps the metadata and the fragments that shared files include.

## Shared files

Shared files such as `mise.toml`, `.gitignore` and the workflows are thin shells that loop over the enabled blocks and include each block's fragment:

```jinja
{% raw %}{% for name in enabled_blocks %}
{% include 'blocks/' ~ name ~ '/mise.toml.jinja' ignore missing %}
{% endfor %}{% endraw %}
```

Composition happens on text, with no merge step after rendering. Workflow shells collect the job ids the fragments produced, so the required `ci-ok` job always needs every job.

## Verbs

`mise run <verb>` at the root runs `<block>:<verb>` in every enabled block that declares the verb in its `block.toml`. A root verb that no enabled block implements prints a skip line and exits 0, so the same commands work in every size. See the [verb reference](../reference/verbs.md).

## Tool pins

Each block's pins render once into `.config/mise/conf.d/<block>.toml`. copier never overwrites them on update; each repo's weekly `mise upgrade --bump` PR owns them from then on.

## Derived files

`mise run gen` regenerates files that follow from the enabled blocks: `AGENTS.md`, `CODEOWNERS`, `.github/dependabot.yml`, the labeler and change filters, `SECRETS.md` and the generated section of `.gitignore`. `mise run check` fails when any of them is out of date.
