<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-rust project
-->
<!-- template:demo-file: `mise run template:strip` removes this file. -->

# Text Statistics

Count the words, characters and lines of a text and rank its most common words.

| Level | Surfaces | Services | Env |
| :---- | :------- | :------- | :-- |
| beginner | rust | - | - |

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

1. `main.rs`: the same with `template_rust::analyze`.

## Next

- [Top words of a file](../top-words/)
