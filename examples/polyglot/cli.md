<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Render the polyglot example

Render the answers in `answers.yml` from the working tree into `.renders/polyglot/`, then look at the agent instructions the render got:

```console
$ uv run --quiet template-tools render polyglot > /dev/null && ls .renders/polyglot/AGENTS.md
.renders/polyglot/AGENTS.md
```
