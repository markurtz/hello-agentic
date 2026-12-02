<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot project
-->
<!-- hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file. -->

# Transcript

The Python command line, as JSON:

```console
$ uv run --quiet hello-agentic-polyglot stats examples/cli-stats/sample.txt --top 2 --json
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
$ cargo run --quiet --locked -p hello-agentic-polyglot -- stats examples/cli-stats/sample.txt --top 2
words  7
chars  30
lines  2
     3  the
     1  and
```
