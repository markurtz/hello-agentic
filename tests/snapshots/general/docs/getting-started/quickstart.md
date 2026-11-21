<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-apache2.0 project
-->

# Quickstart

Once [installed](installation.md), every job is a mise verb:

```bash
mise run format     # rewrite files in place
mise run check      # format check, lint, types, unit tests, derived files
mise run security   # secret, dependency, config and workflow scans
mise run docs:serve # preview this site with live reload
```

Run `mise tasks` to list every task. The [Development Guide](../community/developing.md) explains each verb, the test pathways and the git hooks.
