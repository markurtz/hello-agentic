<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Web-First Polyglot Example

The web-first polyglot showcase (rendered and tested locally; not published as a separate template repository). It places the Next.js static-export app at the repository root (`src/`, `next.config.ts`) and adds backend, client, desktop and container packages:

- `packages/python/` holds the `hello-agentic-polyglot-web` Python workspace package (`uv`), required by `api`.
- `crates/core/` holds the `hello-agentic-polyglot-web-core` Rust crate in the Cargo workspace, required by `desktop`.
- `apps/api/` is the FastAPI service (`hello-agentic-polyglot-web-api`, not published to PyPI) with SQLAlchemy 2.1 models, Alembic migrations (`apps/api/migrations/`), Postgres Compose services and its own `-api` GHCR image.
- `packages/client/` is the typed TypeScript client generated from `apps/api/openapi.json` via Hey API.
- `apps/desktop/` wraps the root Next.js build in a Tauri desktop app.
- `docs/` holds the Zensical docs site, and `Dockerfile` / Compose ship the GHCR container images.

| Answer | Value |
| :-- | :-- |
| size | polyglot |
| primary | web |
| blocks | core, docs, web, python, rust, api, db, contract, desktop, oci |
| web_framework | next |
| registries | pypi (TestPyPI), crates (dry run), ghcr |
| pages | on |

```bash
mise run render polyglot-web
cd .renders/polyglot-web
mise run setup
mise run check
```
