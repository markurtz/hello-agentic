---
title: "Adding a Block"
description: "Checklist for adding a new block with metadata, mise tasks, tool pins, CI fragments, and snapshots."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Adding a Block

Adding a block spans its manifest, its template fragments and files, and the generator's registration points:

1. Create `blocks/<block>/block.toml` with `name`, `description`, `kind`, `folder`, `requires`, `ecosystems`, `verbs`, `paths` and `owners`. Add `uses` for the blocks whose code it imports or packages (the package graph), `internal = true` for a block that only other blocks turn on, `[[swap]]` entries (`default`, `fallback`, `env`, `task`) for optional fallback tools, and `[root]`, `[editor]`, `[[secrets]]`, `ignore`, `hosts`, `system` or `watch` as needed.
1. Add `mise.toml.jinja` defining a task for every verb the block declares, `tools.toml.jinja` with its tool pins, and optional `env.toml.jinja` / `env.example.jinja` fragments.
1. Add fragments for the shared files the block touches: CI jobs in `ci/<stage>.yml.jinja` (one file per stage: quality, functional, integrity, build; `ci.yml` gates each stage on its jobs) and `gitignore.jinja`. `filters.yml` already propagates `requires` paths transitively, so pass `ci.when(...)` only the block itself plus non-`requires` / `uses` triggers. Block-specific ignores and secrets go in `block.toml` (`ignore`, `[[secrets]]`).
1. Add the files the block owns under `template/`, each guarded by a `{% raw %}{% if '<block>' in enabled_blocks %}{% endraw %}` name, plus an explicit pin-file stub in `template/.config/mise/conf.d/`.
1. Register the block across the generator:
   - `extensions/blocks.py`: add to `SIZE_CHOICES`, `SIZE_DEFAULTS`, `SIZE_REQUIRED` (when a single-package size requires the block) and `example_surfaces()`.
   - `copier.yml`: add any block-specific questions, registry options or first-render lockfile `_tasks`.
   - `includes/ci.jinja`: update `_skip` for any new workflow actions, domain endpoint lists (`registry_endpoints`) for `bullfrog` egress allowlists, and `docs_setup` / `examples_setup` if docs or examples use the block.
   - `template/REUSE.toml.jinja` and `template/.config/mise/tasks/repo/gen.jinja`: add cache-ignore annotations or new `RENOVATE_MANAGERS` / `packageRules` or `dependabot` entries if the block brings a new ecosystem.
   - `src/hello_agentic/matrix.py`: add the block to `STACKS` and legality `_RULES`.
1. Add or extend an example in `examples/`, run `mise run snapshots`, and commit the refreshed `tests/snapshots/` with the block so the review shows every rendered file.

The unit and integration tests (`tests/unit/test_blocks.py`, `tests/integration/test_render_structure.py`, `tests/integration/test_github_files.py`) check that every manifest passes schema validation, every declared verb has a task, every file parses, CI triggers align with `requires` and `uses`, and the block's files appear only when it is on.
