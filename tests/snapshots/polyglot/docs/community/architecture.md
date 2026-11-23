---
title: "Architecture"
description: "How the template-polyglot repository is laid out and how a change flows through it."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
-->

# Architecture

<!-- Keep this page current as the design changes: what the parts are, how they talk, and why. -->

## Repository Layout

```mermaid
flowchart TB
    root["template-polyglot"]
    core["core<br/>."]
    root --> core
    oci["oci<br/>."]
    root --> oci
    python["python<br/>."]
    root --> python
    api["api<br/>apps/api"]
    root --> api
    rust["rust<br/>crates/core"]
    root --> rust
    cli["cli<br/>crates/cli"]
    root --> cli
    node["node<br/>."]
    root --> node
    contract["contract<br/>packages/client"]
    root --> contract
    db["db<br/>apps/api/migrations"]
    root --> db
    web["web<br/>apps/web"]
    root --> web
    desktop["desktop<br/>apps/desktop"]
    root --> desktop
    docs["docs<br/>docs"]
    root --> docs
    notebooks["notebooks<br/>notebooks"]
    root --> notebooks
    python_ext["python-ext<br/>crates/python-ext"]
    root --> python_ext
    wasm["wasm<br/>crates/wasm"]
    root --> wasm
```

Each block owns a folder and its `mise run <block>:<verb>` tasks. The [Development Guide](developing.md) lists every block and the package graph.

## How a Change Flows

```mermaid
flowchart LR
    edit["Edit"] --> check["mise run check"]
    check --> pr["Pull request"]
    pr --> ci["CI: the same verbs"]
    ci --> review["Review"]
    review --> main["main"]
    main --> release["Release PR"]
    release --> tag["Tag and publish"]
```

Every step runs the same `mise run` verbs, so a change that passes locally passes in CI. Merging the release PR tags the release, and the release workflow builds, signs and publishes it.
