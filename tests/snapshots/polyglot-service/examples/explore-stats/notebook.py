# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project
# hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file.
# /// script
# requires-python = ">=3.11"
# dependencies = ["marimo"]
# ///

"""Analyze a text cell by cell; the last cell checks the result."""

import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell
def _():
    from hello_agentic_polyglot_service import analyze

    return (analyze,)


@app.cell
def _():
    text = "The cat and the hat.\nThe end."
    return (text,)


@app.cell
def _(analyze, text):
    stats = analyze(text, top=2)
    stats
    return (stats,)


@app.cell
def _(stats):
    assert (stats.words, stats.lines) == (7, 2), stats
    assert stats.top_words == [("the", 3), ("and", 1)], stats.top_words
    return


if __name__ == "__main__":
    app.run()
