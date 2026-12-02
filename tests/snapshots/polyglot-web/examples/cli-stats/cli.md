<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-web project
-->
<!-- hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file. -->

# Transcript

The Python command line, as JSON:

```console
$ uv run --quiet --all-packages hello-agentic-polyglot-web stats examples/cli-stats/sample.txt --top 2 --json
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
