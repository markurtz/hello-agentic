---
title: "Quickstart"
description: "Use hello-agentic-rust for the first time, in five minutes."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-rust project
-->

# Quickstart

## Prerequisites

hello-agentic-rust [installed](installation.md), and Rust 1.98 or newer (`rust-toolchain.toml` pins 1.100.0).

<!-- >>> hello-agentic:demo -->
## What You'll Build

Count the words, characters and lines of a text with `hello_agentic_rust::analyze`.

## Analyze a Text

```rust
let stats = hello_agentic_rust::analyze("one fish two fish red fish blue fish", 2);
assert_eq!(stats.words, 8);
assert_eq!(stats.top_words, [("fish".into(), 4), ("blue".into(), 1)]);
```
<!-- <<< hello-agentic:demo -->
<!-- Add your quickstart example here: a short walkthrough showing the main crate API in five minutes. -->

## Next Steps

- Pick a [guide](../guides/index.md) for your next task.
- Run `mise tasks` to list every task; the [Development Guide](../project/developing.md) explains each verb, the test tiers and the git hooks.
