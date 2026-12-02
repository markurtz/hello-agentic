<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project
-->
<!-- hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file. -->

# Compare Two Texts

Find the words two texts share, and save their statistics as JSON that loads back unchanged.

| Level | Surfaces | Services | Env |
| :---- | :------- | :------- | :-- |
| advanced | python | - | - |

## Run

```bash
mise run example compare-texts
```

## Expected Output

```text
shared: cat, the
round trip: ok
```

## How It Works

1. `main.py`: analyzes both texts with every word kept (`top` set to the word count), intersects the vocabularies, then writes each `Stats` to JSON with `model_dump_json` and reads it back with `Stats.model_validate_json`.

## Next

- [Statistics from the command line](../cli-stats/)
