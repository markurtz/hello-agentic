# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
# template:demo-file: `mise run template:strip` removes this file.

"""The most common words of a text, as a chart, from the API when API_URL is set."""

import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import json
    import os
    import urllib.request

    import altair as alt
    import marimo as mo

    from template_polyglot.stats import analyze

    return alt, analyze, json, mo, os, urllib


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
def _(analyze, json, os, text, urllib):
    # With API_URL (such as http://127.0.0.1:8000, from mise run api:serve) the
    # counts come from the API's POST /stats; otherwise from the package itself.
    api = os.environ.get("API_URL", "")
    if api:
        request = urllib.request.Request(
            f"{api}/stats",
            data=json.dumps({"text": text.value, "top": 10}).encode(),
            headers={"content-type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=10) as response:
            top_words = [tuple(pair) for pair in json.load(response)["top_words"]]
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
