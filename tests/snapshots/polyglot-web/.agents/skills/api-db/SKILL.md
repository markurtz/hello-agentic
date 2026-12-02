---
name: api-db
description: Conventions for the FastAPI service in apps/api/, its async SQLAlchemy tables and Alembic migrations. Use when you change a route, a model or the database schema.
paths: ["apps/api/**"]
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-web project
Managed by markurtz/hello-agentic (version in .copier-answers.yml) — local edits are kept by copier update but may conflict
-->

# API and Database

## Routes

- Routes live in the API package under `apps/api/src/` and call the Python package under `packages/python/` for their logic; keep handlers thin and `async def`.
- Request and response bodies are Pydantic models, so the schema documents itself. The operation id is the route function's name.
- `apps/api/openapi.json` is committed. After changing a route, run `mise run api:openapi` and commit the schema; `api:lint` fails when it drifts, and the TypeScript client in packages/client regenerates from it.
- Settings live on `ApiSettings` (`API_*`, `.env.example` lists every key); never hard-code a URL or secret.

## Models and Migrations

- Tables are SQLAlchemy 2.1 `DeclarativeBase` models (`Base` in `db.py`) using `Mapped[...]` columns and `AsyncSession`. After changing one, write a migration with `mise run db:revision "Add the thing"` and read it before committing; autogenerate misses renames and data moves.
- Never edit a migration that is on `main`; add a new one.
- `mise run db:lint` fails when the models and migrations differ, and `db:test-int` runs every migration up, down and up again on SQLite. `db:test-e2e` repeats migrations plus `apps/api/tests` against Postgres.

## Verbs

`mise run api:serve` (with reload), `api:test-unit`, `api:build` (the image), `api:test-e2e` (the running image), db:upgrade, db:test-int.
