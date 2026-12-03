---
title: "Reference"
description: "Generated catalogs for copier questions, blocks, verbs, configuration keys, CLI commands, and the Python API."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Reference

| Page | Built from |
| :-- | :-- |
| [Questions](questions.md) | `copier.yml` and the answers schema |
| [Composition](composition.md) | `extensions/blocks.py` and `blocks/*/block.toml`: sizes, primaries, folders and every rule between answers |
| [Structure](structure.md) | `template/` and `docs/schema/structure.json`: every folder and file a render can hold, and what turns each on |
| [Schemas](schemas.md) | `docs/schema/`: the JSON Schemas for answers files, block manifests and the structure manifest |
| [Block Catalog](blocks.md) | `blocks/*/block.toml` |
| [Block Manifest](block-manifest.md) | `docs/schema/block.schema.json`: the fields of `block.toml` |
| [Verbs](verbs.md) | The root verb registry and each block's verbs |
| [Configuration](configuration.md) | `.env.example` |
| [Command Line](cli.md) | The `hello-agentic` command and its options |
| [Python API](python/hello_agentic/index.md) | Docstrings in `src/hello_agentic/` and `extensions/`, written by api-autonav at build time |

These pages are rendered from the sources at build time, so they always match the release they belong to.
