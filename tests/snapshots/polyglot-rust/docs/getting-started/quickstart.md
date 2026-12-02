---
title: "Quickstart"
description: "Use hello-agentic-polyglot-rust for the first time, in five minutes."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-rust project
-->

# Quickstart

## Prerequisites

hello-agentic-polyglot-rust [installed](installation.md), and Python 3.11 or newer.

<!-- >>> hello-agentic:demo -->
## What You'll Build

A short script that reads a text and prints its statistics. Every code sample on this page runs as a test with `mise run test-docs`, so it stays correct.

## Analyze a Text

`analyze` counts the words, characters and lines of a text and ranks its most common words:

```python
from hello_agentic_polyglot_rust import analyze

stats = analyze("one fish two fish red fish blue fish", top=2)
assert stats.words == 8
assert stats.top_words == [("fish", 4), ("blue", 1)]
```

## Read the Counts

The result is a frozen model, so you can pass it around or dump it as JSON:

```python
print(stats.model_dump_json())
```

## Use the Command Line

The same feature is a command:

```bash
uv run --all-packages hello-agentic-polyglot-rust stats README.md --top 5
```
<!-- <<< hello-agentic:demo -->
<!-- Add your quickstart example here: a short walkthrough showing the main API or command in five minutes. -->

## Next Steps

- Pick a [guide](../guides/index.md) for your next task.
- Run `mise tasks` to list every task; the [Development Guide](../project/developing.md) explains each verb, the test tiers and the git hooks.
