# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

"""A starting notebook: the package and its version (mise run notebooks:serve)."""

import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo

    import template_polyglot

    return mo, template_polyglot


@app.cell
def _(mo, template_polyglot):
    version = template_polyglot.__version__
    mo.md(f"# template_polyglot\n\nVersion {version}.")
    return


if __name__ == "__main__":
    app.run()
