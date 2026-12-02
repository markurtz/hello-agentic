---
title: "Versioning"
description: "How hello-agentic-polyglot-rust numbers its releases, how long each is supported, and what it runs on."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-rust project
-->

# Versioning

## Release Numbers

hello-agentic-polyglot-rust follows [Semantic Versioning](https://semver.org): a major release (`2.0.0`) can break compatibility, a minor release (`1.3.0`) adds features, and a patch release (`1.3.1`) only fixes bugs. Before 1.0, a minor release can break compatibility. Every release is built from a tag by CI; the [changelog](changelog.md) lists what changed.

A deprecated feature keeps working, with a warning, for at least one minor release before a major release removes it.

## Support Window

The latest minor release gets every fix. From 1.0 on, the previous minor release also gets security fixes until the next minor release after it ships. The [security policy](security.md) has the details.

## Supported Platforms

| Runtime | Versions | Tested in CI |
| :------ | :------- | :----------- |
| Python | 3.11, 3.12, 3.13, 3.14, 3.15 | Oldest and newest final versions on pull requests; every version nightly and on release |
| Node.js (LTS) | 26, 24 | Pinned LTS line on pull requests; every line nightly and on release |
| Rust | `rust-version` in `Cargo.toml` and newer | The oldest and the pinned toolchain |

Dropping a version from this table is a minor release, announced in the changelog.
