<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-python project
-->

# Installation

## Requirements

- [Git](https://git-scm.com/)
- [mise](https://mise.jdx.dev/getting-started.html), activated in your shell

mise installs every other tool at the version pinned in `.config/mise/conf.d/`.

## Get the Code

```bash
git clone https://github.com/markurtz/template-python.git
cd template-python
mise trust
mise run setup
```

`mise run setup` installs the pinned tools and the git hooks and never prompts, so it also works in CI and in the [dev container](https://github.com/markurtz/template-python/blob/main/.devcontainer/devcontainer.json).
