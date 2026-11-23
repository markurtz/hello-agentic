<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Render the minimal example

Render the answers in `answers.yml` from the working tree into `.renders/minimal/`, then look at the agent instructions the render got:

```console
$ uv run --quiet template-tools render minimal > /dev/null && ls .renders/minimal/AGENTS.md
.renders/minimal/AGENTS.md
```
