<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Composition

A render is one **size** (general, python or polyglot), for polyglot one **primary** block at the repo root, and a set of **blocks**. The `core` block is always on. This page lists what each size offers, where each block lives and every rule the answers must follow. The rules come from `extensions/blocks.py` and each block's [`block.toml`](block-manifest.md); the [answers schema](schemas.md) encodes all of them, and the tests check it agrees with copier's own validator on every block combination.

{{ composition_reference() }}
