<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Render the polyglot-service example

Render the answers in `answers.yml` from the working tree into `.renders/polyglot-service/` (with `--skip-tasks` so the example stays fast and offline), then check the block manifest the render got:

```console
$ uv run --quiet hello-agentic render polyglot-service --skip-tasks > /dev/null && ls .renders/polyglot-service/.config/blocks.toml
.renders/polyglot-service/.config/blocks.toml
```
