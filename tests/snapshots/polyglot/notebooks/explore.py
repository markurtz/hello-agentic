# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot project

"""A starting notebook: the package and its version (mise run notebooks:serve)."""

import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo

    import hello_agentic_polyglot

    return mo, hello_agentic_polyglot


@app.cell
def _(mo, hello_agentic_polyglot):
    version = hello_agentic_polyglot.__version__
    mo.md(f"# hello_agentic_polyglot\n\nVersion {version}.")
    return


if __name__ == "__main__":
    app.run()
