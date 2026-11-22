<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Adding a Block

Adding a block is a new folder plus a list entry.

1. Create `blocks/<block>/block.toml` with `name`, `description`, `kind`, `folder`, `requires`, `ecosystems`, `verbs`, `paths` and `owners`. Add `uses` for the blocks whose code it imports or packages (the package graph), and `internal = true` for a block that only other blocks turn on.
1. Add `mise.toml.jinja` defining a task for every verb the block declares, and `tools.toml.jinja` with its tool pins.
1. Add fragments for the shared files the block touches: CI jobs in `ci/<stage>.yml.jinja` (one file per stage: quality, functional, integrity, build, e2e; `ci.yml` gates each stage on its jobs), `gitignore.jinja`, `env.toml.jinja` and so on. Block-specific ignores and secrets go in `block.toml` (`ignore`, `[[secrets]]`).
1. Add the files the block owns under `template/`, each guarded by a `{% raw %}{% if '<block>' in enabled_blocks %}{% endraw %}` name.
1. Offer the block in `SIZE_CHOICES` in `extensions/blocks.py` and add a pin-file stub in `template/.config/mise/conf.d/`.
1. Add or extend an example in `examples/`, run `mise run snapshots`, and commit the refreshed `tests/snapshots/` with the block so the review shows every rendered file.

The integration tests check that every declared verb has a task, that every file parses, and that the block's files appear only when it is on.
