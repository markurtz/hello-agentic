<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Render the minimal example

Render the answers in `answers.yml` from the working tree into `.renders/minimal/` (with `--skip-tasks` so the example stays fast and offline), then check the block manifest the render got:

```console
$ uv run --quiet hello-agentic render minimal --skip-tasks > /dev/null && ls .renders/minimal/.config/blocks.toml
.renders/minimal/.config/blocks.toml
```
