---
title: "hello-agentic-web-next"
description: "Next.js static web app template with strict TypeScript, Vitest, Playwright, Lighthouse CI, a Zensical docs site and a container image."
hide:
  - navigation
  - toc
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-web-next project
-->

<div class="hero" markdown>

![hello-agentic-web-next](assets/logo-light.svg#only-light){ width="320" }
![hello-agentic-web-next](assets/logo-dark.svg#only-dark){ width="320" }

# hello-agentic-web-next

**Next.js static web app template with strict TypeScript, Vitest, Playwright, Lighthouse CI, a Zensical docs site and a container image.**

[Get started](getting-started/index.md){ .md-button .md-button--primary }
[View on GitHub](https://github.com/markurtz/hello-agentic-web-next){ .md-button }

</div>

## Install

{{ install_tabs() }}

## Try It

Every job is one mise verb, the same on a laptop, in the dev container and in CI:

```bash
mise run check      # format check, lint, types, unit tests, derived files
mise run security   # secret, dependency, config and workflow scans
mise run docs:serve # preview this site with live reload
```

## Features

<!-- Replace these cards with what hello-agentic-web-next does for its users. -->

<div class="grid cards" markdown>

- **Clear architecture**

    ---

    Understand how hello-agentic-web-next works and why its design choices exist.

    [Concepts](concepts/index.md)

- **One command per job**

    ---

    Pinned tools and `mise run` verbs, identical locally and in CI.

    [Quickstart](getting-started/quickstart.md)

- **Verifiable releases**

    ---

    Signed build provenance and checksums for every release asset.

    [Verify a release](guides/verifying-releases.md)

</div>

## Where Next

<div class="grid cards" markdown>

- [**Guides**](guides/index.md): how to do one task, start to finish.
- [**Concepts**](concepts/index.md): how hello-agentic-web-next works and why.
- [**Reference**](reference/index.md): settings, commands and APIs.
- [**Contributing**](project/contributing.md): report a bug or send a change.

</div>
