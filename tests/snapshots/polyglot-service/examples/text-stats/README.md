<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project
-->
<!-- hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file. -->

# Text Statistics

Count the words, characters and lines of a text and rank its most common words.

| Level | Surfaces | Services | Env |
| :---- | :------- | :------- | :-- |
| beginner | python | - | - |

## Run

```bash
mise run example text-stats
```

## Expected Output

```text
7 words, 29 characters, 2 lines
  3  the
  1  and
```

## How It Works

1. `main.py`: calls `hello_agentic_polyglot_service.analyze` and checks the counts.

## Next

- [Top words of a file](../top-words/)
