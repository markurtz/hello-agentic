<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Block Manifest

Each block declares itself in `blocks/<name>/block.toml`. The fields below are the contract `extensions/blocks.py` reads; [`block.schema.json`](../schema/block.schema.json) states it as a JSON Schema, and the unit tests check every block against it. The values of each block are in the [Block Catalog](blocks.md); adding a block is in [Adding a Block](../guides/adding-a-block.md).

A block folder holds the manifest and the fragments that the template's files include, one per contribution:

| File | Included into | Holds |
| :-- | :-- | :-- |
| `block.toml` | read by `extensions/blocks.py`; copied into `.config/blocks.toml` | The manifest below |
| `tools.toml.jinja` | `.config/mise/conf.d/<block>.toml` | Tool pins (written once, then Renovate's) |
| `mise.toml.jinja` | `mise.toml` | The block's tasks in the verb registry |
| `env.toml.jinja` | `mise.toml` `[env]` | Environment the block's tasks read |
| `env.example.jinja` | `.env.example` | The block's documented variables |
| `gitignore.jinja` | `.gitignore` | Ignore entries beyond the manifest's `ignore` |
| `ci/<stage>.yml.jinja` | `.github/workflows/ci.yml` | The block's jobs in each CI stage (quality, functional, integrity, build, e2e) |

## Fields

{{ block_manifest_reference() }}
