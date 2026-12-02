---
# hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file.
title: "Count the Words in a File"
description: "Get the word, character and line counts of a file or URL, and its most common words."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-rust project
-->

# Count the Words in a File

**Goal:** get the statistics of a file or a web page, from the command line or from Python.

## Before You Start

[Install hello-agentic-polyglot-rust](../getting-started/installation.md).

## Steps

1. Run the `stats` command on a file or an `http(s)` URL. `--top` sets how many common words to list:

    ```bash
    uv run --all-packages hello-agentic-polyglot-rust stats README.md --top 5
    ```

2. Add `--json` for output another program can read:

    ```bash
    uv run --all-packages hello-agentic-polyglot-rust stats README.md --json
    ```

3. From Python, read the text yourself and call `analyze`:

    ```python
    from hello_agentic_polyglot_rust import analyze

    stats = analyze("the rose is a rose is a rose", top=1)
    assert stats.top_words == [("rose", 3)]
    ```

## Troubleshooting

- **`top must be zero or more, got N` / `Invalid value for '--top'`:** `analyze(..., top=...)` raises `ValueError: top must be zero or more, got N` for negative values, while `stats --top` rejects negative integers with `Invalid value for '--top': Input should be greater than or equal to 0`. Both take zero or a positive number.
- **A URL fails:** the command reads `http` and `https` URLs only, and follows the proxy settings of your environment.

## Related

- [Text statistics](../concepts/text-statistics.md): what counts as a word, and how ties are ordered.
- [Command line reference](../reference/cli.md): every option of `hello-agentic-polyglot-rust`.
