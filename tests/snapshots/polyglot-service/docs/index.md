---
title: "hello-agentic-polyglot-service"
description: "Python-first service polyglot template with a root Python package, a FastAPI service with a database, marimo notebooks, a Zensical docs site and container images."
hide:
  - navigation
  - toc
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project
-->

<div class="hero" markdown>

![hello-agentic-polyglot-service](assets/logo-light.svg#only-light){ width="320" }
![hello-agentic-polyglot-service](assets/logo-dark.svg#only-dark){ width="320" }

# hello-agentic-polyglot-service

**Python-first service polyglot template with a root Python package, a FastAPI service with a database, marimo notebooks, a Zensical docs site and container images.**

[Get started](getting-started/index.md){ .md-button .md-button--primary }
[View on GitHub](https://github.com/markurtz/hello-agentic-polyglot-service){ .md-button }

</div>

## Install

{{ install_tabs() }}

<!-- >>> hello-agentic:demo -->
## Try It

Count the words in a text (this sample runs as a test with `mise run test-docs`):

```python
from hello_agentic_polyglot_service import analyze

stats = analyze("the cat and the hat", top=1)
assert stats.words == 5
assert stats.top_words == [("the", 2)]
```
<!-- <<< hello-agentic:demo -->

## Features

<!-- Replace these cards with what hello-agentic-polyglot-service does for its users. -->

<div class="grid cards" markdown>

- **Clear architecture**

    ---

    Understand how hello-agentic-polyglot-service works and why its design choices exist.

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
- [**Concepts**](concepts/index.md): how hello-agentic-polyglot-service works and why.
- [**Reference**](reference/index.md): settings, commands and APIs.
- [**Contributing**](project/contributing.md): report a bug or send a change.

</div>
