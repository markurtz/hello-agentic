---
title: "General showcase"
description: "Community and policy files, the full .github/, mise verbs and a Zensical docs site, with no language code."
---

# General showcase

The general size with the docs block: everything a repo of the standard needs before any language code is added. It is published as [markurtz/template-apache2.0](https://github.com/markurtz/template-apache2.0).

## What It Renders

| Area | Contents |
| :-- | :-- |
| Community and policy | README, LICENSE, NOTICE, CHANGELOG, CITATION.cff, CODE_OF_CONDUCT, CONTRIBUTING, DEVELOPING, SECURITY, SUPPORT, GOVERNANCE, MAINTAINERS, AI_POLICY |
| Tooling | `mise.toml` with the core verbs, tool pins in `.config/mise/conf.d/`, tool configs in `.config/` |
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

## Code

=== "Command line"

    Render the answers in `answers.yml` from the working tree into `.renders/general/`, then look at the agent instructions the render got:

    ```console
    $ uv run --quiet template-tools render general > /dev/null && ls .renders/general/AGENTS.md
    .renders/general/AGENTS.md
    ```


[The example on GitHub](https://github.com/markurtz/template/tree/v0.6.1/examples/general)
