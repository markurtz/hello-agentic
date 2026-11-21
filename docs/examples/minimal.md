---
title: "Smallest render"
description: "The core block alone, so nothing in core leans on another block."
---

# Smallest render

The core block on its own, with no docs site. It is not published; it exists so the test suite catches any core file that quietly depends on another block.

## Execution Blueprint

```bash
mise run render minimal
cd .renders/minimal && mise run setup && mise run check
```

## Expected Results

The render has no `docs/` folder and no `zensical.toml`, and `mise run check` passes.

## Code

=== "Command line"

    Render the answers in `answers.yml` from the working tree into `.renders/minimal/`, then look at the agent instructions the render got:

    ```console
    $ uv run --quiet template-tools render minimal > /dev/null && ls .renders/minimal/AGENTS.md
    .renders/minimal/AGENTS.md
    ```


[The example on GitHub](https://github.com/markurtz/template/tree/v0.6.1/examples/minimal)
