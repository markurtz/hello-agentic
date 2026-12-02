---
title: "Architecture"
description: "How the hello-agentic-polyglot repository is laid out and how a change flows through it."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot project
-->

# Architecture

<!-- Keep this page current as the design changes: what the parts are, how they talk, and why. -->

## Repository Layout

```mermaid
flowchart LR
    root["hello-agentic-polyglot"]
    core["core - ."]
    root --> core
    oci["oci - ."]
    root --> oci
    python["python - ."]
    root --> python
    api["api - apps/api"]
    root --> api
    rust["rust - crates/core"]
    root --> rust
    cli["cli - crates/cli"]
    root --> cli
    node["node - ."]
    root --> node
    contract["contract - packages/client"]
    root --> contract
    db["db - apps/api/migrations"]
    root --> db
    web["web - apps/web"]
    root --> web
    desktop["desktop - apps/desktop"]
    root --> desktop
    docs["docs - docs"]
    root --> docs
    notebooks["notebooks - notebooks"]
    root --> notebooks
    python_ext["python-ext - crates/python-ext"]
    root --> python_ext
    wasm["wasm - crates/wasm"]
    root --> wasm
```

Each block owns a folder and its `mise run <block>:<verb>` tasks. The [Development Guide](developing.md) lists every block and the package graph. See [Concepts](../concepts/index.md) for background on how the project works.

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

Every step runs the same `mise run` verbs, so a change that passes locally passes in CI. Merging the release PR tags the release, and the release workflow builds, signs, and publishes it.
