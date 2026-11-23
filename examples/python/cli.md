<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Render the python example

Render the answers in `answers.yml` from the working tree into `.renders/python/`, then look at the agent instructions the render got:

```console
$ uv run --quiet template-tools render python > /dev/null && ls .renders/python/AGENTS.md
.renders/python/AGENTS.md
```
