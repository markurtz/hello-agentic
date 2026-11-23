---
title: "Installation"
description: "Install template-python from a package manager, or set up a working copy."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-python project
-->

# Installation

## Install a Release

{{ install_tabs() }}

## Set Up a Working Copy

To change template-python itself you need [Git](https://git-scm.com/) and [mise](https://mise.jdx.dev/getting-started.html), activated in your shell. mise installs every other tool at the version pinned in `.config/mise/conf.d/`:

```bash
git clone https://github.com/markurtz/template-python.git
cd template-python
mise trust && mise install
mise run setup
```

`mise run setup` installs the dependencies and the git hooks and never prompts, so it also works in CI and in the [dev container](https://github.com/markurtz/template-python/blob/main/.devcontainer/devcontainer.json). The [Development Guide](../community/developing.md) covers the rest.
