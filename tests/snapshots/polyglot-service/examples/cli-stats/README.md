<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project
-->
<!-- hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file. -->

# Statistics from the Command Line

The `stats` command on a sample file. [`cli.md`](cli.md) is a console transcript: the runner runs each `$` line and fails when the output differs from the lines below it.

| Level | Surfaces | Services | Env |
| :---- | :------- | :------- | :-- |
| beginner | cli | - | - |

## Run

```bash
mise run example cli-stats
```

## How It Works

1. `sample.txt`: the text.
1. `cli.md`: the commands and their exact output. A line of `...` matches any output lines.

## Next

- [Text statistics](../text-stats/), the same counts from the library.
