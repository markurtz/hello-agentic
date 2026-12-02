---
title: "template-polyglot-web"
description: "Web-first polyglot template with a root Next.js app, a FastAPI service with a database and typed client, a Python package, a Rust core, a Tauri desktop app, a Zensical docs site and container images."
hide:
  - navigation
  - toc
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot-web project
-->

<div class="hero" markdown>

![template-polyglot-web](assets/logo-light.svg#only-light){ width="320" }
![template-polyglot-web](assets/logo-dark.svg#only-dark){ width="320" }

# template-polyglot-web

**Web-first polyglot template with a root Next.js app, a FastAPI service with a database and typed client, a Python package, a Rust core, a Tauri desktop app, a Zensical docs site and container images.**

[Get started](getting-started/index.md){ .md-button .md-button--primary }
[View on GitHub](https://github.com/markurtz/template-polyglot-web){ .md-button }

</div>

## Install

{{ install_tabs() }}

<!-- >>> template:demo -->
## Try It

Count the words in a text (this sample runs as a test with `mise run test-docs`):

```python
from template_polyglot_web import analyze

stats = analyze("the cat and the hat", top=1)
assert stats.words == 5
assert stats.top_words == [("the", 2)]
```
<!-- <<< template:demo -->

## Features

<!-- Replace these cards with what template-polyglot-web does for its users. -->

<div class="grid cards" markdown>

- **Clear architecture**

    ---

    Understand how template-polyglot-web works and why its design choices exist.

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
- [**Concepts**](concepts/index.md): how template-polyglot-web works and why.
- [**Reference**](reference/index.md): settings, commands and APIs.
- [**Contributing**](project/contributing.md): report a bug or send a change.

</div>
