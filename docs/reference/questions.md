---
title: "Questions"
description: "Every copier prompt in markurtz/hello-agentic with its type, default, condition, and validation."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Questions

Every question copier asks, in the order it asks them. Each has a default, so `copier copy --trust --defaults --data project_name=demo <dir>` renders a repo. A question whose condition is false is not asked and not recorded, and its default still applies while rendering.

The same facts are machine-readable in the [answers schema](schemas.md): `copier-answers.schema.json` for a rendered repo's `.copier-answers.yml`, and `copier-data.schema.json` for a file passed to `--data-file`. Check a file with `mise run validate <file>`.

How the `size`, `primary` and `blocks` answers combine is on [Composition](composition.md); which files each answer turns on is on [Structure](structure.md).

{{ answers_reference() }}
