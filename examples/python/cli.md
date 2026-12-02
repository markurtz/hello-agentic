<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Render the python example

Render the answers in `answers.yml` from the working tree into `.renders/python/` (with `--skip-tasks` so the example stays fast and offline), then check the block manifest the render got:

```console
$ uv run --quiet hello-agentic render python --skip-tasks > /dev/null && ls .renders/python/.config/blocks.toml
.renders/python/.config/blocks.toml
```
