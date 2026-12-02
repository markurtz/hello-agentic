<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Render the web-astro example

Render the answers in `answers.yml` from the working tree into `.renders/web-astro/` (with `--skip-tasks` so the example stays fast and offline), then check the block manifest the render got:

```console
$ uv run --quiet template-tools render web-astro --skip-tasks > /dev/null && ls .renders/web-astro/.config/blocks.toml
.renders/web-astro/.config/blocks.toml
```
