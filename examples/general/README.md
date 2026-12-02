<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# General Showcase

The general size with the docs block: everything a repo of the standard needs before any language code is added. It is published as [markurtz/hello-agentic-apache2.0](https://github.com/markurtz/hello-agentic-apache2.0).

## What It Renders

| Area | Contents |
| :-- | :-- |
| Community and policy | README, LICENSE, NOTICE, CHANGELOG, CITATION.cff, CODE_OF_CONDUCT, CONTRIBUTING, DEVELOPING, SECURITY, SUPPORT, ACCESSIBILITY, GOVERNANCE, MAINTAINERS, AI_POLICY |
| Tooling | `.config/mise/config.toml` and `.config/mise/tasks/` with the core verbs, tool pins in `.config/mise/conf.d/`, tool configs in `.config/` |
| Docs | A Zensical site in `docs/` published to GitHub Pages |
| Automation | The full `.github/` with core jobs, repo settings as code, and the derived files from `mise run gen` |
| Agents | The generated `AGENTS.md` and `.config/agents.toml` |

## Execution Blueprint

```bash
mise run render general
cd .renders/general && mise run setup && mise run check
```

## Expected Results

`mise run check` ends with every verb passing or reporting a skip, for example `types: skipped, no enabled block has this verb`.

## Troubleshooting

- **`copier` stops with a trust error:** run through `mise run render`, which passes `--trust`.
- **A tool download fails:** the render's `mise run setup` needs network access to the tools' release hosts.
