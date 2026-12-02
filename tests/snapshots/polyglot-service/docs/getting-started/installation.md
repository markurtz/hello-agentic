---
title: "Installation"
description: "Install template-polyglot-service from a package manager, or set up a working copy."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot-service project
-->

# Installation

## Install a Release

{{ install_tabs() }}

## Set Up a Working Copy

To change template-polyglot-service itself you need [Git](https://git-scm.com/) and [mise](https://mise.jdx.dev/getting-started.html), activated in your shell. mise installs every other tool at the version pinned in `.config/mise/conf.d/`:

```bash
git clone https://github.com/markurtz/template-polyglot-service.git
cd template-polyglot-service
mise trust && mise run setup
```

`mise run setup` installs the dependencies and the git hooks and never prompts, so it also works in CI and in the [dev container](https://github.com/markurtz/template-polyglot-service/blob/main/.devcontainer/devcontainer.json). The [Development Guide](../project/developing.md) covers the rest.
