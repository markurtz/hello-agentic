---
title: "Architecture"
description: "How the markurtz/template repository is laid out and how a change flows through it."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Architecture

<!-- Keep this page current as the design changes: what the parts are, how they talk, and why. -->

This page is the concise structural map of `markurtz/template` (covering OSPS-SA-01.01). For deeper rationale, trade-offs, and external standards behind each subsystem, see [Concepts](../concepts/index.md).

## Repository Layout

```mermaid
flowchart LR
    root["template"] --> core["core - ."]
    root --> docs["docs - docs"]
    root --> python["python - ."]
```

Each block owns a folder and its `mise run <block>:<verb>` tasks. The [Development Guide](developing.md) lists every block, its folder, and the generated package graph.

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
