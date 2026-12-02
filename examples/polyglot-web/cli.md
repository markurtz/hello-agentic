<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Render the polyglot-web example

Render the answers in `answers.yml` from the working tree into `.renders/polyglot-web/` (with `--skip-tasks` so the example stays fast and offline), then check the block manifest the render got:

```console
$ uv run --quiet hello-agentic render polyglot-web --skip-tasks > /dev/null && ls .renders/polyglot-web/.config/blocks.toml
.renders/polyglot-web/.config/blocks.toml
```
