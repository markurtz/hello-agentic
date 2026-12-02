<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-web project
-->
<!-- hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file. -->

# Top Words of a File

Read a file and list its most common words, ties in alphabetical order.

| Level | Surfaces | Services | Env |
| :---- | :------- | :------- | :-- |
| intermediate | python, rust | - | - |

## Run

```bash
mise run example top-words
```

## Expected Output

```text
  3  the
  2  dog
  1  brown
```

## How It Works

1. `sample.txt`: the text.
1. `python/main.py`: `read_source` loads the file and `analyze` ranks its words.
1. `rust/src/main.rs`: the same in Rust, with the file built in by `include_str!`.

## Next

- [Compare two texts](../compare-texts/)
