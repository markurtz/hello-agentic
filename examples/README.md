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

# Template Examples

Each folder here is one complete set of copier answers plus a README that explains what it renders. The examples double as the generator's test fixtures: every one is rendered, checked and snapshotted on every PR, and the showcase examples are published as their own GitHub template repositories on each release.

## Prerequisites

1. **Install the tools:** `mise run setup` from the repository root installs copier, uv and every pinned tool.
1. **Trust the template:** renders load the generator's Jinja extensions and run post-render tasks, so `copier` is always called with `--trust`. The `render` task passes it for you.

> [!NOTE]
> Renders use the working tree, including uncommitted changes, so you can see the effect of an edit before you commit it.

## Example Index

| Example | Size | Blocks | Published as | Description |
| :-- | :-- | :-- | :-- | :-- |
| **[`general/`](general/)** | general | core, docs | [template-apache2.0](https://github.com/markurtz/template-apache2.0) | The general showcase: community and policy files, the full `.github/`, mise verbs and a Zensical docs site, with no language code. |
| **[`minimal/`](minimal/)** | general | core | Not published | The smallest legal render. Guards the core block against accidentally depending on another block. |

Later phases add `python/` (template-python) and `polyglot/` (template-polyglot).

## Rendering an Example

```bash
# Render into .renders/<example>/ (recreated on every run)
mise run render general

# Then work inside the render like any other repo
cd .renders/general
mise run setup
mise run check
```

> [!TIP]
> **Run renders from the repository root.** The `render` task resolves `examples/<name>/answers.yml` relative to it.

## Adding an Example

1. Create `examples/<name>/answers.yml` with only the answers that differ from the defaults.
1. Add a `README.md` next to it describing what the render contains and why it exists.
1. Add a row to the **Example Index** above.
1. Run `mise run test-integration` and commit the new snapshot under `tests/snapshots/<name>/`.

For more details, see the [Contributing Guide](https://github.com/markurtz/template/blob/main/CONTRIBUTING.md).
