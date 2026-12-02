<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Python Example

The python showcase, published as [hello-agentic-python](https://github.com/markurtz/hello-agentic-python). It renders the general size plus the python and oci blocks: a root package in `src/hello_agentic_python/` built with hatchling and gitversioned, uv dependency groups, ruff, ty, pytest with unit, integration and end-to-end tiers, Sybil for the docs samples, coverage, and a hardened `Dockerfile`, Compose setup and container image on ghcr.io.

| Answer | Value |
| :-- | :-- |
| size | python |
| blocks | core, docs, python, oci |
| registries | pypi (TestPyPI), ghcr |
| pages | on |

```bash
mise run render python
cd .renders/python
mise run setup
mise run check
```
