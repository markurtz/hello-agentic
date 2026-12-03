<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Structure

What a rendered repo contains: the tree of each example, the purpose of every folder, every file the template can render with the answers that turn it on, and the files the gen tasks derive afterwards.

The same data is machine-readable in [`structure.json`](../schema/structure.json) (schema: [`structure.schema.json`](../schema/structure.schema.json)), which `mise run schema` writes from `template/`. The unit tests check it predicts each example's render file for file.

{{ structure_reference() }}
