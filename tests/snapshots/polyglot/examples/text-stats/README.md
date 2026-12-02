<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot project
-->
<!-- hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file. -->

# Text Statistics

Count the words, characters and lines of a text and rank its most common words, the same way from every surface.

| Level | Surfaces | Services | Env |
| :---- | :------- | :------- | :-- |
| beginner | python, rust, ts, web | - | - |

## Run

```bash
mise run example text-stats
mise run example text-stats --surface python
mise run example text-stats --surface rust
mise run example text-stats --surface ts
mise run example text-stats --surface web
```

## Expected Output

```text
7 words, 29 characters, 2 lines
  3  the
  1  and
```

## How It Works

1. `python/main.py`: calls `hello_agentic_polyglot.analyze` and checks the counts.
1. `rust/src/main.rs`: the same with `hello_agentic_polyglot_core::analyze`.
1. `ts/main.ts`: the WebAssembly package in Node, which returns the same numbers.
1. `web/main.ts` and `web/main.test.ts`: the WebAssembly package in a browser page; Playwright checks what the page shows.

## Next

- [Top words of a file](../top-words/)
