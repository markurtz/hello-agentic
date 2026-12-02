---
title: "Quickstart"
description: "Use hello-agentic-web-astro for the first time, in five minutes."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-web-astro project
-->

# Quickstart

## What You'll Do

Get a working copy, start the Astro dev server, and run the checks.

## Prerequisites

[Git](https://git-scm.com/), [mise](https://mise.jdx.dev/getting-started.html) activated in your shell, and Node.js 26 LTS (installed by `mise run setup`).

## Get the Code

```bash
git clone https://github.com/markurtz/hello-agentic-web-astro.git
cd hello-agentic-web-astro
mise trust && mise run setup
```

## Run the Web App

```bash
mise run web:serve  # start the local dev server
mise run check      # format check, lint, types, unit tests, derived files
```

## Next Steps

- Pick a [guide](../guides/index.md) for your next task.
- Run `mise tasks` to list every task; the [Development Guide](../project/developing.md) explains each verb, the test tiers and the git hooks.
