<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project
-->
<!-- hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file. -->

# Explore Statistics in a Notebook

A marimo notebook that analyzes a text cell by cell; its last cell checks the result, so running the notebook as a script is its test.

| Level | Surfaces | Services | Env |
| :---- | :------- | :------- | :-- |
| beginner | notebook | - | - |

## Run

```bash
mise run example explore-stats                # as a script, the way CI runs it
uv run marimo edit examples/explore-stats/notebook.py   # interactively
```

## How It Works

1. `notebook.py`: a PEP 723 header names `marimo` (install `hello-agentic-polyglot-service` from TestPyPI when running outside the repo); the cells read the text, analyze it and check the counts.

## Next

- [Text statistics](../text-stats/)
