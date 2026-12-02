<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Minimal Example

The core block on its own, with no docs site. It is not published; it exists so the test suite catches any core file that quietly depends on another block.

## Execution Blueprint

```bash
mise run render minimal
cd .renders/minimal && mise run setup && mise run check
```

## Expected Results

The render has no `docs/` folder and no `zensical.toml`, and `mise run check` passes.
