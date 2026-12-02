---
title: "Quickstart"
description: "Use hello-agentic-apache2.0 for the first time, in five minutes."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-apache2.0 project
-->

# Quickstart

## What You'll Do

Get a working copy, run the standard checks and preview these docs.

## Prerequisites

[Git](https://git-scm.com/) and [mise](https://mise.jdx.dev/getting-started.html), activated in your shell.

## Get the Code

```bash
git clone https://github.com/markurtz/hello-agentic-apache2.0.git
cd hello-agentic-apache2.0
mise trust && mise run setup
```

## Run the Checks

```bash
mise run check      # format check, lint, types, unit tests, derived files
mise run security   # secret, dependency, config and workflow scans
```

## Preview the Docs

```bash
mise run docs:serve # serve this site with live reload
```

## Next Steps

- Pick a [guide](../guides/index.md) for your next task.
- Run `mise tasks` to list every task; the [Development Guide](../project/developing.md) explains each verb, the test tiers and the git hooks.
