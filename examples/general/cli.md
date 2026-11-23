<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Render the general example

Render the answers in `answers.yml` from the working tree into `.renders/general/`, then look at the agent instructions the render got:

```console
$ uv run --quiet template-tools render general > /dev/null && ls .renders/general/AGENTS.md
.renders/general/AGENTS.md
```
