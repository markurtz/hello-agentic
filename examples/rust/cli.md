<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Render the rust example

Render the answers in `answers.yml` from the working tree into `.renders/rust/` (with `--skip-tasks` so the example stays fast and offline), then check the block manifest the render got:

```console
$ uv run --quiet hello-agentic render rust --skip-tasks > /dev/null && ls .renders/rust/.config/blocks.toml
.renders/rust/.config/blocks.toml
```
