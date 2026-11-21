<!--
Copyright 2026 markurtz

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
-->

# General Showcase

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
