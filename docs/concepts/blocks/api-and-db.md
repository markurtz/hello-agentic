---
title: "The API and DB Blocks: Async FastAPI, SQLAlchemy, and Alembic"
description: "How markurtz/hello-agentic structures async HTTP APIs, SQLAlchemy 2.1 models, out-of-band Alembic migrations, fail-closed Compose deployments, and dual-database verification."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# The `api` and `db` Blocks: Async FastAPI, SQLAlchemy, and Alembic

HTTP APIs and their databases fail less often in business logic than at the boundaries connecting them to networks, migrations, and containers: clients buffer unbounded request payloads before schema validation runs, async handlers deadlock on blocking database drivers, schema migrations run inside application startup and race across replicas, and local SQLite unit suites pass while production PostgreSQL rejects real queries. The `api` and `db` blocks solve those seams as one cohesive architecture.

- **Clear boundary between HTTP contracts and persistence:** Async [FastAPI](https://github.com/fastapi/fastapi/releases) routes pair with Pydantic wire schemas and a committed `openapi.json` contract, while pure [SQLAlchemy `2.1`](https://github.com/sqlalchemy/sqlalchemy/blob/main/doc/build/changelog/changelog_21.rst) (`DeclarativeBase` + `Mapped[]`) owns relational tables and `AsyncSession` transactions.
- **Defense in depth from socket to database pool:** ASGI `max_body_size` guards reject oversized bodies before JSON parsing, immutable `ApiSettings` separate `/health` liveness from DB-backed `/ready`, configurable worker pools drain gracefully on shutdown, and production Compose deploys fail closed when secrets are unset.
- **Dual-database fidelity without heavy local loops:** Automatic URL driver normalization lets sub-second in-memory `aiosqlite` tests and ephemeral PostgreSQL migration and route suites share the exact same database engine factory and Alembic metadata.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Application engineers, platform maintainers, and newcomers looking for a high-level mental model of the service and database architecture—and how to reuse or extend it internally or externally.
> - **Reference Surface:** `apps/api/{pyproject.toml,Dockerfile,alembic.ini,openapi.json}`, `apps/api/src/<pkg>_api/{__init__,__main__,settings,db,migrate,openapi}.py`, `apps/api/migrations/`, `apps/api/tests/test_app.py`, `compose.{yaml,override,deploy}.yaml`, `docs/guides/deploy.md`, `blocks/{api,db}/`, and `.agents/skills/api-db/SKILL.md`.
> - **External Standards & Releases:** [OpenAPI `3.2.0`](https://spec.openapis.org/oas/v3.2.0.html), [FastAPI Request Body Limits](https://fastapi.tiangolo.com/advanced/request-body-limits/), [FastAPI Strict Content-Type](https://fastapi.tiangolo.com/advanced/strict-content-type/), [Alembic Autogenerate & Naming Conventions](https://alembic.sqlalchemy.org/en/latest/naming.html), [PostgreSQL Versioning Policy](https://www.postgresql.org/support/versioning/), and [`uv` Docker Integration](https://docs.astral.sh/uv/guides/integration/docker/).

## Why Python API and Database Stacks Drift

Even well-factored web services run into four recurring operational failures as they move from a prototype script to containerized production:

1. **Application-level validation runs too late:** Checking `Field(max_length=...)` in Pydantic executes only *after* Starlette or FastAPI buffers the request body into memory. Request-smuggling and form-parsing advisories such as `h11` [`CVE-2025-43859`](https://api.osv.dev/v1/vulns/GHSA-vqfr-h8mv-ghfj) and Starlette multipart memory/CPU DoS advisories (`CVE-2024-47874`, `CVE-2025-54121`, `CVE-2026-54283`) show why transport framing and ASGI payload limits must enforce caps before decoding begins.
2. **Database drivers and routes mismatch:** Mixing synchronous database calls inside `async def` endpoints stalls the asyncio event loop, whereas naive async setups either leak unclosed connection pools or fail whenever local scripts pass plain `sqlite:///` or `postgresql://` connection strings.
3. **In-app migrations corrupt multi-replica startups:** Calling `alembic upgrade head` inside application lifespan causes concurrent workers or containers to race on Alembic's shared global state—a failure mode documented in [`PrefectHQ/prefect`](https://github.com/PrefectHQ/prefect/blob/main/src/prefect/server/database/alembic_commands.py) (`KeyError: 'config'`)—while unnamed SQLite constraints break `ALTER TABLE` batch downgrades.
4. **Unit mocks and Compose defaults hide production failures:** Raw test-only SQLite engines leave foreign keys disabled (`PRAGMA foreign_keys=OFF`), fallback database passwords risk leaking weak credentials into production Compose overrides, and testing migrations without executing real API queries misses PostgreSQL timezone, JSON, and driver edge cases.

## Architecture and Lifecycle Overview

The `api` and `db` blocks split HTTP delivery, schema evolution, and multi-tier verification into clean, independently checkable layers inside a shared `uv` workspace:

```mermaid
flowchart LR
    cli["HTTP Client"] --> asgi["Uvicorn and FastAPI ASGI Boundary"]
    asgi --> app["Async Routes and Pydantic Contracts"]
    app --> orm["SQLAlchemy 2.1 AsyncSession and db Engine"]
    orm --> sqlite["SQLite and aiosqlite in Dev and Unit"]
    orm --> pg["PostgreSQL in Compose and Stage 4 E2E"]
    mig["One-Shot migrate Job via Alembic"] --> pg
    app --> spec["Committed openapi.json Schema"]
    spec --> sdk["Docs API Reference and Client SDK"]
```

Each layer is driven through standard `mise` verbs so contributors run the same checks locally that execute in GitHub Actions:

| Layer | Core Modules & Manifests | Enforcing Verbs / CI | Responsibility |
| :--- | :--- | :--- | :--- |
| **Workspace & Contract** | `apps/api/pyproject.toml`, `openapi.py`, `openapi.json` | `python:lint`, `api:lint`, `api:openapi --check` | Keeps the API a private `uv` workspace member sharing root `uv.lock`, inheriting `httpx2`, and committing deterministic OpenAPI JSON for docs and TypeScript clients. |
| **ASGI & Settings** | `settings.py`, `__init__.py`, `__main__.py` | `api:test-unit`, `api:serve`, `api:test-e2e` | Parses `API_*` and `WEB_CONCURRENCY` into frozen `ApiSettings`, enforces ASGI `max_body_size`, exposes `/health` plus DB-backed `/ready`, toggles docs exposure, and bounds Uvicorn shutdown. |
| **Async Persistence** | `db.py`, `aiosqlite`, `psycopg[binary]` | `api:test-unit`, `db:test-e2e` | Declares `DeclarativeBase` + `MetaData(naming_convention=...)`, normalizes sync URLs onto async drivers, configures pool health (`pool_recycle`) and SQLite `PRAGMA` settings, and disposes engines cleanly. |
| **Out-of-Band Migrations** | `alembic.ini`, `migrations/env.py`, `migrate.py` | `db:lint`, `db:test-int`, `db:revision`, `db:upgrade` | Runs async `alembic check` (`compare_type` + `compare_server_default`), validates upgrade/downgrade roundtrips, and migrates Postgres via a dedicated shell-less entrypoint. |
| **Containers & Compose** | `apps/api/Dockerfile`, `compose*.yaml`, `guides/deploy.md` | `oci:lint`, `api:build`, `api:test-e2e`, `db:test-e2e` | Ships non-root `65532:65532` distroless images, orders Compose startup via `service_completed_successfully`, fails closed on prod DB secrets, and tests real routes against Postgres. |

## Core Design Pillars

### 1. Workspace Packaging, Frozen `ApiSettings`, and ASGI Guardrails

In a polyglot or service-backed repository, keeping the HTTP layer as a separate **private** `uv` workspace member (`"Private :: Do Not Upload"`, `version = "0.0.0"`) decouples library distribution from service deployment: the core Python package publishes cleanly to PyPI with zero web framework bloat, while `apps/api` imports it directly via `{ workspace = true }` and inherits shared tooling (`uv.lock`, `ty`, `ruff`, unified `python:cov` branch coverage, and `validate-pyproject` manifest checks).

Configuration and request safety live at the ASGI boundary rather than inside endpoint handlers:

- **One frozen settings model (`ApiSettings`):** All runtime knobs read prefixed `API_*` environment variables (ignoring unrelated workspace keys in `.env`): `API_HOST`, `API_PORT`, `API_CORS_ORIGINS`, `API_MAX_BODY_SIZE`, `API_DOCS_ENABLED`, and `API_WORKERS` (also accepting container-standard `WEB_CONCURRENCY`).
- **Pre-parse request limits (`max_body_size`):** `FastAPI(..., max_body_size=cfg.max_body_size)` sets a `2 MiB` default right at the ASGI receive boundary so multi-megabyte payloads return HTTP `413` before JSON decoding allocates memory, complementing FastAPI's default `strict_content_type=True` CORS preflight protection.
- **Liveness vs. readiness and lock-down toggles:** Shallow `GET /health` always reports process liveness without touching Postgres—preventing cascading container restarts on transient DB blips—while `GET /ready` executes `SELECT 1` (`200` / `503`) so orchestrators gate traffic accurately. Setting `API_DOCS_ENABLED=false` disables `/docs`, `/redoc`, and `/openapi.json` together in locked-down production environments.
- **Explicit server lifecycle:** `uvicorn.run(...)` sets `timeout_graceful_shutdown=30`, respects `FORWARDED_ALLOW_IPS` (Uvicorn's [`config.py`](https://github.com/Kludex/uvicorn/blob/main/uvicorn/config.py) safely defaults trusted proxy IPs to `"127.0.0.1,::1"`), and scales `workers` cleanly when deploying on single-host Compose stacks.

### 2. Async SQLAlchemy 2.1, Driver Normalization, and Connection Lifecycle

Separating relational tables (`Base(DeclarativeBase)` with `Mapped[...]` in `db.py`) from HTTP request and response schemas (`BaseModel` in `__init__.py`) keeps wire contracts stable even as storage columns evolve:

<!-- skip: next -->

```python
# 1. URL normalization keeps CLI/env/test configs driver-agnostic
def async_database_url(url: str | None = None) -> str:
    parsed = make_url(url or database_url())
    if parsed.drivername == "sqlite":
        parsed = parsed.set(drivername="sqlite+aiosqlite")
    elif parsed.drivername in {"postgresql", "postgres"}:
        parsed = parsed.set(drivername="postgresql+psycopg")
    return parsed.render_as_string(hide_password=False)
```

1. **Driver-agnostic URLs:** External callers, `.env.example`, and browser end-to-end harnesses often provide plain `sqlite:///...` or `postgresql://...` strings; normalizing at engine construction lets [`aiosqlite`](https://pypi.org/project/aiosqlite/) (`0.22.1`) and [Psycopg 3](https://www.psycopg.org/psycopg3/docs/basic/install.html) async (`psycopg[binary]`) work without requiring callers to rewrite connection URLs.
2. **Engine pooling & SQLite defaults:** All engines enable `pool_pre_ping=True`, non-SQLite pools set `pool_recycle=1800` so NAT gateways and firewalls never leave stale sockets in the pool, and SQLite connections attach `PRAGMA foreign_keys=ON`, `PRAGMA busy_timeout=5000`, and `PRAGMA journal_mode=WAL` (for file-backed databases) onto `engine.sync_engine`.
3. **Clean pool disposal:** Application shutdown awaits `await db.dispose_engine()` inside FastAPI's `lifespan` context manager, using a thread-locked lazy singleton factory (`get_engine()`) and `async_sessionmaker(expire_on_commit=False)`.

### 3. Out-of-Band Alembic Migrations and Schema Parity

Database migrations are explicit, version-controlled artifacts never executed inside API worker startup:

- **Deterministic constraint naming:** `Base.metadata` configures Alembic's five-key `MetaData.naming_convention` (`ix`, `uq`, `ck`, `fk`, `pk`) *before* any model class is evaluated, and even initial revisions name constraints with `op.f("pk_...")` so SQLite batch rebuilds and PostgreSQL drops agree identically.
- **Full autogenerate drift checks:** Async `migrations/env.py` configures both `compare_type=True` and `compare_server_default=True` (paired with `render_as_batch=True` so SQLite safely emulates column alterations), enabling `db:lint` (`alembic upgrade head && alembic check`) to catch forgotten revisions locally and in Stage 1 CI.
- **One-shot init migration container:** Because production containers ship without `pyproject.toml`, `alembic.ini` stays beside the `migrations/` folder, and Compose runs `<slug>-api-migrate` (`alembic upgrade head`) once ahead of `api` via `depends_on: migrate: condition: service_completed_successfully`.

### 4. Hardened Containers, Fail-Closed Compose, and Dual-Database Verification

Runtime images, production overrides, and automated tests reinforce the same security and correctness boundaries:

- **Multi-stage distroless builds:** Built with `uv sync --frozen --package <slug>-api --no-install-workspace --no-default-groups --no-editable` and copied into a shell-less numeric `65532:65532` Docker Hardened Image with `psycopg[binary]` (including the [`psycopg` `3.3.8`](https://github.com/psycopg/psycopg/releases) FIPS OpenSSL fix) so zero C toolchains or package managers ship at runtime.
- **Layered, fail-closed Compose:** Shared `compose.yaml` pairs `dhi.io/postgres:19` (mounted at PostgreSQL 18+'s required [`/var/lib/postgresql`](https://github.com/docker-library/docs/blob/master/postgres/content.md) path) with `local-only` developer defaults, while `compose.deploy.yaml` overrides `POSTGRES_PASSWORD` with `:?` syntax so missing production secrets abort deployment immediately.
- **Code-first contracts & Postgres parity tests:** Deterministic `openapi.json` generation uses function-name operation IDs (`_operation_id`) to keep [Hey API generated SDKs](https://fastapi.tiangolo.com/advanced/generate-clients/) readable without drift. Unit tests exercise async routes in memory via `httpx2.AsyncClient(ASGITransport)` over `create_db_engine(...)` (keeping unit runs Docker-free), while `db:test-e2e` reads the Postgres image directly from `compose.yaml`, runs `alembic upgrade/check/downgrade`, and executes the entire `apps/api/tests` suite (`TEST_DATABASE_URL`) against real PostgreSQL.

## Trade-Offs and Alternatives

| Choice Area | `api` & `db` Model | Notable Alternatives | Rationale & Trade-Off |
| :--- | :--- | :--- | :--- |
| **Web & ORM Pairing** | Async FastAPI + SQLAlchemy `2.1` (`DeclarativeBase`) + Pydantic v2 | **SQLModel** (`0.0.50`), **Sync FastAPI `def`**, or **[`Litestar`](https://pypi.org/project/litestar/) (`2.25.0`)** | Pure SQLAlchemy `2.1` cleanly decouples table persistence from API response models without SQLModel's sync `Session` and `sa_column` indirection, while keeping FastAPI's ecosystem and Hey API integration; trades extra model fields for explicit domain boundaries. |
| **ASGI Server** | Uvicorn (`>=0.54,<1`) w/ `API_WORKERS` + `WEB_CONCURRENCY` | **[`Granian`](https://github.com/emmett-framework/granian) (`2.8.9`)** Rust ASGI server | Keeps Python tooling, hot-reload dev workflows, and browser E2E harnesses uniform with zero proxy surprises; teams chasing maximum raw HTTP/2 throughput can swap `__main__.py` to Granian cleanly (`1` pool per worker still applies). |
| **PostgreSQL Driver** | `psycopg[binary]` (sync/async wheel) | **`psycopg[c]`** (OS `libpq`) or **`asyncpg`** | Bundles `libpq` for shell-less `dhi.io` images while supporting both sync Alembic helper checks and async SQLAlchemy; OS-packaged VM hosts can switch to `[c]` to track distro `apt`/`apk` `libpq` updates. |
| **Contract & Error Shape** | Code-first `openapi.json` + FastAPI `{"detail": ...}` | **[RFC 9457](https://www.rfc-editor.org/rfc/rfc9457.txt) Problem Details** or design-first YAML | Guarantees code, `/docs`, and TypeScript clients never diverge with minimal boilerplate; public APIs serving diverse external consumers can layer RFC 9457 exception handlers onto `create_app()`. |
| **Database Testing Tier** | `aiosqlite` unit tests + Postgres Stage 4 `db:test-e2e` | **[`testcontainers`](https://pypi.org/project/testcontainers/) (`4.15.0`)** in unit tests | Keeps local edit-test loops sub-second without requiring Docker in sandboxes, while validating dialects, timezones, `JSON`, and DDL roundtrips against real PostgreSQL in CI (`TEST_DATABASE_URL`). |

> [!WARNING]
> **When to Adapt These Defaults**
> Applications handling large multipart file uploads (> `2 MiB`) should raise `API_MAX_BODY_SIZE` and configure FastAPI's `form_limits`; multi-tenant services sharing one Postgres schema alongside external extensions should add `include_name`/`include_object` filters in `migrations/env.py` (following [`langflow`](https://github.com/langflow-ai/langflow/blob/main/src/backend/base/langflow/alembic/env.py)); and multi-worker deployments should scale `max_connections` in Postgres to match `workers × replicas × pool_size`.

## Adopting Externally and Extending Internally

### Adopting Outside `markurtz/hello-agentic`

You can extract this architecture cleanly into any standalone Python repository without Copier:

1. **Separate settings, app factory, and persistence:** Parse prefixed environment variables once into a frozen `ApiSettings`, wire `max_body_size`, `/health`, and DB `/ready` inside `create_app()`, and normalize plain `sqlite://` / `postgresql://` URLs onto `aiosqlite` / `psycopg` async inside a thread-locked engine factory with shutdown disposal.
2. **Isolate migrations from app startup:** Declare a five-key `MetaData.naming_convention` before defining ORM models, enable `compare_type` and `compare_server_default` with async `env.py`, gate CI with `alembic check`, and run `alembic upgrade head` in a one-shot init job before launching API containers.
3. **Verify contracts and real PostgreSQL parity:** Commit `openapi.json` with a CI drift check, run `httpx2.AsyncClient(ASGITransport)` unit tests locally over shared engine helpers, and execute the exact test suite against ephemeral PostgreSQL via `TEST_DATABASE_URL`.

### Extending Internally in `markurtz/hello-agentic`

Inside generated repositories (following `.agents/skills/api-db/SKILL.md` and `docs/guides/deploy.md`):

- **Adding routes and models:** Define new SQLAlchemy `Base` subclasses in `apps/api/src/<pkg>_api/db.py`, add thin `async def` handlers and Pydantic schemas in `__init__.py` (or submodules), run `mise run db:revision "<message>"`, inspect the generated migration for [Alembic autogenerate blind spots](https://alembic.sqlalchemy.org/en/latest/autogenerate.html) (renames, data backfills, Postgres indexes), and refresh committed schemas with `mise run api:openapi` (and `mise run contract:gen` when enabled).
- **Deploying and stripping demo code:** Run `docker compose -f compose.yaml -f compose.deploy.yaml up -d` with `POSTGRES_PASSWORD` set in the environment, and run `mise run hello-agentic:strip` whenever ready to remove sample `/stats` and `Analysis` demo routes while keeping `/health`, `/ready`, `ApiSettings`, and async Alembic infrastructure intact.

## Verification and Enforcement

Generator integration and render-verb tests enforce every invariant above end to end:

- **Structure & manifest parity (`tests/integration/test_render_structure.py`):** Verifies workspace membership (`uv` + `Private :: Do Not Upload`), `ApiSettings` defaults and guardrails, `AsyncSession`/`alembic` dependencies, `op.f("pk_analyses")`, `compare_server_default=True`, two-file `deploy.md` commands, and fail-closed `POSTGRES_PASSWORD:?` in `compose.deploy.yaml`.
- **Live verb checks (`tests/renders/test_render_verbs.py`):** Exercises `api:lint` (including committed `openapi.json` drift detection), `api:test-unit`, `api:build`, `db:lint` (including negative un-migrated model drift detection), `db:test-int` (SQLite upgrade/downgrade/upgrade roundtrip), and hardened `oci:lint` across rendered `polyglot` repositories.

## See Also and References

- **Sibling architecture & workflow guides:** [The `python` Block: Packaging and Quality Gates](python.md) · [Python Runtime Patterns: Logging, Config, HTTP and CLI](python-runtime-patterns.md) · [The `oci` Block: Hardened Images and Compose](oci.md) · [The `web` Block: Static Frontends, Accessibility, and Budgets](web.md) · [The Staged CI Pipeline and PR Gate](../workflows/ci-pipeline-and-pr-checks.md) · [Testing Architecture, Coverage, Matrix and Examples](../tooling/testing-strategy-and-examples.md)
- **External specifications & primary docs:** [Starlette Releases (`1.10.0`)](https://github.com/Kludex/starlette/releases) · [Alembic Changelog (`1.20.1`)](https://alembic.sqlalchemy.org/en/latest/changelog.html) · [Alembic Batch Operations](https://alembic.sqlalchemy.org/en/latest/batch.html) · [`fastapi/full-stack-fastapi-template`](https://github.com/fastapi/full-stack-fastapi-template/blob/master/backend/pyproject.toml) · [`mealie-recipes/mealie` `db_setup.py`](https://github.com/mealie-recipes/mealie/blob/mealie-next/mealie/db/db_setup.py) · [`apache/airflow` Migrations `env.py`](https://github.com/apache/airflow/blob/main/airflow-core/src/airflow/migrations/env.py)
