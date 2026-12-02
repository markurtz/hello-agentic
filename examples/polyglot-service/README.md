<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Python-First Service Polyglot Example

The Python-first service polyglot showcase (rendered and tested locally; not published as a separate template repository). It pairs a root Python package (`src/hello_agentic_polyglot_service/`) with a FastAPI service, Postgres database migrations, marimo notebooks and container images, without Rust or Node workspaces:

- `src/hello_agentic_polyglot_service/` holds the root Python package (`uv`, ruff, ty, pytest, Sybil, coverage, TestPyPI).
- `apps/api/` is the FastAPI service (`hello-agentic-polyglot-service-api`, not published to PyPI) with SQLAlchemy 2.1 models, Alembic migrations (`apps/api/migrations/`), Postgres Compose services and its own `-api` GHCR image.
- `notebooks/` holds marimo notebooks checked headless in CI.
- `docs/` holds the Zensical docs site, and `Dockerfile` / Compose ship the GHCR container images.

| Answer | Value |
| :-- | :-- |
| size | polyglot |
| primary | python |
| blocks | core, docs, python, api, db, notebooks, oci |
| registries | pypi (TestPyPI), ghcr |
| pages | on |

```bash
mise run render polyglot-service
cd .renders/polyglot-service
mise run setup
mise run check
```
