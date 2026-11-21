---
title: "Python showcase"
description: "A root package built with hatchling and gitversioned, uv groups, ruff, ty, pytest tiers, Sybil, coverage and the docs site."
---

# Python showcase

The python showcase, published as [template-python](https://github.com/markurtz/template-python). It renders the general size plus the python block: a root package in `src/template_python/` built with hatchling and gitversioned, uv dependency groups, ruff, ty, pytest with unit, integration and end-to-end tiers, Sybil for the docs samples, and coverage.

| Answer | Value |
| :-- | :-- |
| size | python |
| blocks | core, docs, python, oci |
| registries | pypi (TestPyPI), ghcr |
| pages | on |

```bash
mise run render python
cd .renders/python
mise run setup
mise run check
```

## Code

=== "Command line"

    Render the answers in `answers.yml` from the working tree into `.renders/python/`, then look at the agent instructions the render got:

    ```console
    $ uv run --quiet template-tools render python > /dev/null && ls .renders/python/AGENTS.md
    .renders/python/AGENTS.md
    ```


[The example on GitHub](https://github.com/markurtz/template/tree/v0.6.1/examples/python)
