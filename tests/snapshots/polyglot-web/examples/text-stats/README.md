<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-web project
-->
<!-- hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file. -->

# Text Statistics

Count the words, characters and lines of a text and rank its most common words, the same way from every surface.

| Level | Surfaces | Services | Env |
| :---- | :------- | :------- | :-- |
| beginner | python, rust | - | - |

## Run

```bash
mise run example text-stats
mise run example text-stats --surface python
mise run example text-stats --surface rust
```

## Expected Output

```text
7 words, 29 characters, 2 lines
  3  the
  1  and
```

## How It Works

1. `python/main.py`: calls `hello_agentic_polyglot_web.analyze` and checks the counts.
1. `rust/src/main.rs`: the same with `hello_agentic_polyglot_web_core::analyze`.

## Next

- [Top words of a file](../top-words/)
