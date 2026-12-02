<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Render the general example

Render the answers in `answers.yml` from the working tree into `.renders/general/` (with `--skip-tasks` so the example stays fast and offline), then check the block manifest the render got:

```console
$ uv run --quiet hello-agentic render general --skip-tasks > /dev/null && ls .renders/general/.config/blocks.toml
.renders/general/.config/blocks.toml
```
