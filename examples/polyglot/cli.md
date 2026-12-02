<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Render the polyglot example

Render the answers in `answers.yml` from the working tree into `.renders/polyglot/` (with `--skip-tasks` so the example stays fast and offline), then check the block manifest the render got:

```console
$ uv run --quiet template-tools render polyglot --skip-tasks > /dev/null && ls .renders/polyglot/.config/blocks.toml
.renders/polyglot/.config/blocks.toml
```
