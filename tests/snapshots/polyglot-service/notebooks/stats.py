# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project
# hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file.

"""The most common words of a text, as a chart, from the API when API_URL is set."""

import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import os

    import altair as alt
    import httpx2
    import marimo as mo

    from hello_agentic_polyglot_service.stats import analyze

    return alt, analyze, httpx2, mo, os


@app.cell
def _(mo):
    text = mo.ui.text_area(
        value="The cat and the hat sat on the mat, and the cat sat on the hat.",
        label="Text to analyze",
        full_width=True,
    )
    text
    return (text,)


@app.cell
def _(analyze, httpx2, os, text):
    # With API_URL (such as http://127.0.0.1:8000, from mise run api:serve) the
    # counts come from the API's POST /stats; otherwise from the package itself.
    api = os.environ.get("API_URL", "")
    if api:
        response = httpx2.post(
            f"{api.rstrip('/')}/stats",
            json={"text": text.value, "top": 10},
            timeout=10.0,
        )
        response.raise_for_status()
        top_words = [tuple(pair) for pair in response.json()["top_words"]]
        source = f"the API at {api}"
    else:
        top_words = list(analyze(text.value, 10).top_words)
        source = "the package"
    return source, top_words


@app.cell
def _(alt, mo, source, top_words):
    rows = [{"word": word, "count": count} for word, count in top_words]
    chart = (
        alt.Chart(alt.Data(values=rows))
        .mark_bar()
        .encode(
            x=alt.X("count:Q", title="Count"),
            y=alt.Y("word:N", sort="-x", title="Word"),
        )
    )
    mo.vstack([mo.md(f"Most common words, from {source}."), mo.ui.altair_chart(chart)])
    return


if __name__ == "__main__":
    app.run()
