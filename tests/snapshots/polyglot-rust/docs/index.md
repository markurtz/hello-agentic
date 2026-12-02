---
title: "hello-agentic-polyglot-rust"
description: "Rust-first polyglot template with a root Rust crate, a CLI, a Python package and PyO3 binding, a WebAssembly package, a Zensical docs site and a container image."
hide:
  - navigation
  - toc
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-rust project
-->

<div class="hero" markdown>

![hello-agentic-polyglot-rust](assets/logo-light.svg#only-light){ width="320" }
![hello-agentic-polyglot-rust](assets/logo-dark.svg#only-dark){ width="320" }

# hello-agentic-polyglot-rust

**Rust-first polyglot template with a root Rust crate, a CLI, a Python package and PyO3 binding, a WebAssembly package, a Zensical docs site and a container image.**

[Get started](getting-started/index.md){ .md-button .md-button--primary }
[View on GitHub](https://github.com/markurtz/hello-agentic-polyglot-rust){ .md-button }

</div>

## Install

{{ install_tabs() }}

<!-- >>> hello-agentic:demo -->
## Try It

Count the words in a text (this sample runs as a test with `mise run test-docs`):

```python
from hello_agentic_polyglot_rust import analyze

stats = analyze("the cat and the hat", top=1)
assert stats.words == 5
assert stats.top_words == [("the", 2)]
```
<!-- <<< hello-agentic:demo -->

## Features

<!-- Replace these cards with what hello-agentic-polyglot-rust does for its users. -->

<div class="grid cards" markdown>

- **Clear architecture**

    ---

    Understand how hello-agentic-polyglot-rust works and why its design choices exist.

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
- [**Concepts**](concepts/index.md): how hello-agentic-polyglot-rust works and why.
- [**Reference**](reference/index.md): settings, commands and APIs.
- [**Contributing**](project/contributing.md): report a bug or send a change.

</div>
