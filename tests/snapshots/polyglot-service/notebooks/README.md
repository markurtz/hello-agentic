<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project
-->

# Notebooks

[marimo](https://marimo.io) notebooks over `hello_agentic_polyglot_service`. Each is a plain Python file: `mise run notebooks:serve` opens them in the editor, and each one runs as a script.

| Task | What it does |
| :-- | :-- |
| `mise run notebooks:serve` | Open the notebooks in marimo's editor |
| `mise run notebooks:run` | Serve the notebooks in read-only app mode |
| `mise run notebooks:lint` | `marimo check --strict` on every notebook |
| `mise run notebooks:test-int` | Run every notebook headless; a cell that raises fails |

marimo and its plotting library come from the `notebooks` dependency group in `pyproject.toml`.
