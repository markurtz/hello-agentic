<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-service project
-->

# hello-agentic-polyglot-service API

The HTTP API of hello-agentic-polyglot-service: a FastAPI app over the `hello_agentic_polyglot_service` package, shipped as the `ghcr.io/markurtz/hello-agentic-polyglot-service-api` image.

| Task | What it does |
| :-- | :-- |
| `mise run api:serve` | Serve with reload on <http://127.0.0.1:8000> (interactive docs at `/docs`) |
| `mise run api:test-unit` | Test the routes in process |
| `mise run api:openapi` | Write `openapi.json` after a route or model changes |
| `mise run api:build` | Build the wheel and the image |
| `mise run api:test-e2e` | Start the image and check `/health` and the schema it serves |
| `mise run db:revision "<msg>"` | Autogenerate an Alembic migration for model changes |
| `mise run db:upgrade` | Apply all migrations to `DATABASE_URL` |
| `mise run db:lint` | Verify models match migrations (`alembic check`) |
| `mise run db:test-int` | Test migration roundtrip (`upgrade` / `downgrade` / `upgrade`) |
| `mise run db:test-e2e` | Run migrations and API tests against a throwaway Postgres container |

`openapi.json` is committed, and `mise run check` fails when it no longer matches the app. `API_VERSION` in `src/hello_agentic_polyglot_service_api/__init__.py` is the contract's version: bump its major for a breaking change.

## Configuration

Settings read `API_*` environment variables (and `.env`):

- `API_HOST` / `API_PORT` — Bind address and port (default `127.0.0.1:8000`).
- `API_CORS_ORIGINS` — Comma-separated allowed browser origins (unset: none; `'null'` is rejected).
- `API_MAX_BODY_SIZE` — Maximum request body size in bytes (default `2097152`).
- `API_DOCS_ENABLED` — Serve `/docs`, `/redoc`, and `/openapi.json` (default `true`; set `false` in locked-down deployments).
- `API_WORKERS` / `WEB_CONCURRENCY` — Uvicorn worker count (default `1`).
- `FORWARDED_ALLOW_IPS` — Trusted reverse-proxy IPs for `X-Forwarded-*` headers (default `127.0.0.1,::1`).
- `API_IMAGE` / `API_BUILD` — Container image tag for `api:build` / `api:test-e2e`, and `skip` to omit building.
- `DATABASE_URL` — SQLAlchemy URL (reads env or `.env`; defaults to SQLite in `apps/api/`).
- `DB_IMAGE` — Postgres container image used by `db:test-e2e`.

## Security: Authentication and Rate Limiting

This starter API ships **without built-in authentication or rate limiting**. Before exposing it beyond localhost or a trusted internal network:

- Place an authenticating and rate-limiting reverse proxy in front of the service (and restrict `FORWARDED_ALLOW_IPS` to the proxy's address), or add FastAPI authentication dependencies and rate-limiting middleware directly.
- Set `API_DOCS_ENABLED=false` in production environments where interactive OpenAPI documentation should not be exposed.
