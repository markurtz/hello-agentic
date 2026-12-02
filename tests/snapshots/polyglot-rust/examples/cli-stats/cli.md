<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot-rust project
-->
<!-- template:demo-file: `mise run template:strip` removes this file. -->

# Transcript

The Python command line, as JSON:

```console
$ uv run --quiet --all-packages template-polyglot-rust stats examples/cli-stats/sample.txt --top 2 --json
{
  "words": 7,
  "chars": 30,
  "lines": 2,
  "top_words": [
    [
      "the",
      3
    ],
    [
      "and",
      1
    ]
  ]
}
```

The Rust command line:

```console
$ cargo run --quiet --locked -p template-polyglot-rust-cli -- stats examples/cli-stats/sample.txt --top 2
words  7
chars  30
lines  2
     3  the
     1  and
```
