# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project

"""A starting notebook: the package and its version (mise run notebooks:serve)."""

import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo

    import hello_agentic_polyglot_service

    return mo, hello_agentic_polyglot_service


@app.cell
def _(mo, hello_agentic_polyglot_service):
    version = hello_agentic_polyglot_service.__version__
    mo.md(f"# hello_agentic_polyglot_service\n\nVersion {version}.")
    return


if __name__ == "__main__":
    app.run()
