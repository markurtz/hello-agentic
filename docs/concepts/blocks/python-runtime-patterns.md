---
title: "Python Runtime Patterns: Logging, Config, HTTP and CLI"
description: "How markurtz/hello-agentic structures silent library logging, OpenTelemetry bridges, immutable typed settings, safe outbound HTTP with MockTransport, clig.dev CLIs, and idempotent demo stripping."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Python Runtime Patterns: Logging, Config, HTTP and CLI

Shipping a clean wheel is only half of building a dependable Python package. Runtime bugs cluster at the boundaries between library code and the processes that run it: an imported module hijacks root logging, environment files crash across locales or collide with unrelated tools, outbound HTTP clients follow untrusted redirects into internal hosts or buffer unbounded bodies into memory, and JSON CLI pipes break when color variables leak ANSI escapes. `markurtz/hello-agentic` solves these problems consistently across libraries, CLIs, and sibling HTTP services with four coordinated runtime patterns.

- **Silent libraries paired with composable entrypoints:** Packages attach only `logging.NullHandler()` at import time so host applications stay in control, while CLIs and services attach `RichHandler` on `stderr` and bridge optionally to OpenTelemetry.
- **Immutable, prefixed `pydantic-settings` models:** Both root packages and HTTP APIs parse environment variables and UTF-8 `.env` files once into frozen models that ignore unrelated workspace keys and handle comma-separated lists safely.
- **Unified `httpx2` with safe defaults, transport mocks, and stream-clean CLIs:** Maintained `httpx2` (`>=2.16,<3`) serves both application requests and ASGI tests with injected pooling clients, `follow_redirects=False`, streamed byte caps, `MockTransport` offline tests, and `clig.dev`-compliant terminal streams.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Contributors, maintainers, and Python engineers adopting or extending `markurtz/hello-agentic`'s runtime design in rendered packages or standalone Python projects.
> - **Reference Surface:** `includes/python.jinja`, `pyproject.toml`, `src/<pkg>/{__init__,__main__,settings,sources,stats}.py`, `apps/api/src/<pkg>_api/{__init__,__main__,settings}.py`, `tests/{unit,integration}/`, `src/hello_agentic/__main__.py`, and `.config/mise/tasks/hello-agentic/strip`.
> - **Standards & Specifications:** [Python Logging HOWTO](https://github.com/python/cpython/blob/main/Doc/howto/logging.rst), [OpenTelemetry Python Logging Bridge](https://github.com/open-telemetry/opentelemetry-python-contrib/blob/main/instrumentation/opentelemetry-instrumentation-logging/src/opentelemetry/instrumentation/logging/handler.py), [Pydantic Settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/), [HTTPX2](https://github.com/pydantic/httpx2/blob/main/README.md), [Command Line Interface Guidelines (`clig.dev`)](https://github.com/cli-guidelines/cli-guidelines/blob/master/content/_index.md), and [`NO_COLOR`](https://no-color.org/).

## Why Runtime Boundaries Fail in Practice

Libraries, CLI tools, and web services fail at runtime for predictable reasons whenever boundary rules stay implicit:

1. **Import-time logging side effects break host applications and test capture:** Configuring a `StreamHandler`, `RichHandler`, or third-party singleton on module import overrides the caller's formatting and log levels. Conversely, omitting `NullHandler()` lets Python's `logging.lastResort` handler dump unexpected warnings to `stderr` whenever no root handler is active.
2. **Ad-hoc environment lookups and strict `.env` parsing collide across tools:** Reading `os.environ` inside request handlers or command functions scatters validation until a bad port or missing variable crashes mid-run. At the same time, setting strict `extra="forbid"` on `.env` readers breaks multi-tool workspaces where `.env` also holds keys for task runners or databases.
3. **Unmaintained HTTP clients and permissive defaults widen attack surfaces:** Upstream `encode/httpx` has released nothing since `0.28.1` (`2024-12-06`), missing security fixes that [`pydantic/httpx2`](https://github.com/pydantic/httpx2/blob/main/src/httpx2/CHANGELOG.md) patched in `2026-08` (`CVE-2026-84378` through `CVE-2026-84382`) alongside OS `truststore` TLS. Calling `response.text` unbounded or following redirects by default exposes callers to memory amplification and redirect-based SSRF, as documented in [`urllib3`](https://github.com/urllib3/urllib3/security/advisories/GHSA-pq67-6m6q-mj2v) and [`requests`](https://github.com/psf/requests/security/advisories/GHSA-9hjg-9r4m-mvj7) advisories.
4. **Conflated `stdout`/`stderr` streams and verbose tracebacks break automation:** Mixing logs or rich JSON syntax highlighting into `stdout` corrupts downstream pipelines (`jq`, `json.loads`), especially when `FORCE_COLOR=1` is set in CI. Leaving local variable inspection enabled in unhandled CLI exceptions can expose API keys and secrets in terminal logs.

## Architecture Overview

Every Python package rendered by `markurtz/hello-agentic` cleanly separates **reusable library modules** from **entrypoint shells** and **verification doubles**:

```mermaid
flowchart LR
    cli["CLI or ASGI Entrypoint"] --> cfg["Frozen UTF-8 BaseSettings"]
    cfg --> log["RichHandler stderr + Optional OTel Bridge"]
    cli --> lib["Silent Library Package NullHandler"]
    lib --> http["Unified httpx2 Pooled Client"]
    http --> test["MockTransport Offline Unit and CLI Tests"]
```

| Boundary | Rendered Modules | Core Runtime Rule | Enforcing Checks |
| :--- | :--- | :--- | :--- |
| **Library Logging** | `src/<pkg>/__init__.py`, library modules | `getLogger(__name__)` per module; sole `NullHandler()` at root | `test_package.py` sole-handler assertion |
| **CLI & Telemetry Bridge** | `src/<pkg>/__main__.py`, `hello_agentic/__main__.py` | One `RichHandler(stderr)` + contrib `LoggingHandler`; `propagate=True` | `test_logging.py`, `test_cli.py`, `test_main.py` |
| **Typed Configuration** | `src/<pkg>/settings.py`, `apps/api/src/.../settings.py` | Frozen UTF-8 `BaseSettings` with prefix (`<PKG>_` / `API_`), `extra="ignore"` | `test_settings.py`, `test_app.py`, `.env.example` parity |
| **Outbound HTTP** | `src/<pkg>/sources.py` | Unified `httpx2`; injected `Client`; `follow_redirects=False`; `1 MB` cap | `test_sources.py` (`MockTransport`), `weekly` `url-stats` |
| **Terminal UX & Demo** | `src/<pkg>/__main__.py`, `hello-agentic:strip` | `-h`, eager `--version`, `-` stdin, plain `stdout` JSON, safe crash tracebacks | `test_cli.py`, `python:build` wheel check, `test_strip_then_check` |

## Core Runtime Patterns

### 1. Silent Libraries Paired with `RichHandler` and OpenTelemetry Entrypoints

Library packages follow the [Python Logging HOWTO](https://github.com/python/cpython/blob/main/Doc/howto/logging.rst) strictly: every module obtains its logger with `logging.getLogger(__name__)` using lazy `%s` placeholders, and `__init__.py` attaches a single `logging.NullHandler()`. Unit tests assert that *only* `NullHandler` is attached (`[type(h) for h in handlers] == [logging.NullHandler]`) rather than checking mere presence, ensuring no submodule imports accidentally wire stream handlers.

Application entrypoints (`__main__.py`) configure output explicitly:

- **Idempotent `RichHandler` on `stderr`:** `configure_logging()` attaches `RichHandler(console=Console(stderr=True), show_path=False)` once so repeated invocations update log levels without duplicating handlers. Keeping `package.propagate = True` lets `pytest`'s `caplog` fixture and parent applications capture package records naturally.
- **Canonical OpenTelemetry contrib bridge:** In [OpenTelemetry Python `1.40.0`](https://github.com/open-telemetry/opentelemetry-python/blob/main/CHANGELOG.md) (`PR #4919`), `opentelemetry.sdk._logs.LoggingHandler` was deprecated with a `DeprecationWarning` that breaks `-W error` test suites. Enabling `[opentelemetry]` therefore uses `opentelemetry.instrumentation.logging.handler.LoggingHandler`, forwarding stdlib records to whichever `LoggerProvider` the host runtime or `opentelemetry-instrument` configures without adding hard runtime dependencies when tracing is off.

### 2. One Frozen, UTF-8 `BaseSettings` Per Process Boundary

Typed settings in [`pydantic-settings`](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) (`>=2.16`, which drops Python `3.10` and patches symlink traversal [`CVE-2026-58203`](https://github.com/pydantic/pydantic-settings/security/advisories/GHSA-4xgf-cpjx-pc3j)) give both library CLIs and sibling HTTP services validated configuration with clear defaults:

<!-- skip: next -->

```python
# 1. Immutable UTF-8 settings scoped by prefix and safe for shared .env files
class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix=ENV_PREFIX,
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
    )
```

1. **Single-pass construction in CLIs:** The root `typer` callback builds `Settings()` once and stores it in `typer.Context.obj`, preventing subcommands from re-parsing environment variables or `.env` files mid-invocation.
2. **`extra="ignore"` for multi-tool workspaces:** Shared workspace `.env` files hold variables for `mise`, Compose, and Playwright alongside Python settings. Ignoring unprefixed keys prevents spurious validation errors until [`dotenv_filtering`](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) lands in a future minor release, while prefixed fields remain strictly validated (for example via case-insensitive `LogLevel(StrEnum)`).
3. **Service-scoped `ApiSettings` (`API_`):** When the `api` block is active, `apps/api` reads `API_HOST`, `API_PORT`, and `API_CORS_ORIGINS` through a dedicated `ApiSettings(BaseSettings)` module. Annotating `cors_origins` with `NoDecode` and a comma-splitting validator avoids `pydantic-settings`'s default JSON decoding of sequence fields so human-friendly strings (`http://127.0.0.1:3000`) parse cleanly alongside `.env.example` and end-to-end test harnesses.

### 3. Unified Outbound HTTP with `httpx2` and `MockTransport`

Using stalled `encode/httpx` (`0.28.1`) creates both security debt and dependency duplication once `Starlette` (`1.2.0+`) migrated `TestClient` to [`httpx2`](https://github.com/pydantic/httpx2/blob/main/src/httpx2/CHANGELOG.md) and began emitting `StarletteDeprecationWarning` on legacy `httpx`. Standardizing on `httpx2>=2.16,<3` unifies production HTTP calls and ASGI tests behind one maintained client (`httpcore2`, OS certificate verification via `truststore`, stdlib `zstd` support on Python `3.14+`, and five patched August `2026` advisories).

Library functions expose safe-by-default boundaries in `read_source()`:

- **Caller-owned connection pooling or short-lived context:** Accepting an optional `client: httpx2.Client | None = None` lets long-running callers reuse TCP/TLS pools while closing short-lived fallback clients cleanly with `with httpx2.Client(...)`.
- **Safe redirect and memory defaults:** Matching [`httpx2._client.py`](https://github.com/pydantic/httpx2/blob/main/src/httpx2/httpx2/_client.py), `read_source()` defaults to `follow_redirects: bool = False` (exposing opt-in `--follow-redirects` on the CLI) and streams chunks via `client.stream(...)` up to `max_bytes: int = 1_000_000`, stopping decompression bombs or oversized payloads before full decoding.
- **Zero-dependency transport mocking:** Unit and CLI tests mock responses in memory using [`httpx2.MockTransport`](https://github.com/pydantic/httpx2/blob/main/docs/advanced/transports.md) (with targeted `monkeypatch` on `sources.httpx2.Client` where the CLI builds a short-lived client), avoiding third-party HTTP mocking libraries (`respx` depends strictly on legacy `httpx`, and `pytest-httpx2` pulls `respx` transitively).

### 4. `clig.dev` CLI Ergonomics, Color Isolation, and Tracebacks

Built with [`typer`](https://typer.tiangolo.com/release-notes/) (`>=0.29`, vendored Click and Pydantic parameter validation) and [`rich`](https://github.com/Textualize/rich/blob/master/rich/console.py) (`>=15.0`), CLI entrypoints enforce automation-safe defaults across both rendered packages and generator tooling (`hello-agentic`):

- **Short help and eager `--version`:** `context_settings={"help_option_names": ["-h", "--help"]}` enables `-h`, and marking `--version` with `is_eager=True` exits immediately before parsing `.env` files, initializing logging handlers, or failing on unrelated runtime configuration—keeping isolated wheel smoke checks fast during `python:build`.
- **Stream separation immune to `FORCE_COLOR`:** Errors, warnings, and logs route to `Console(stderr=True)`, `-` reads from `sys.stdin`, and machine-readable `--json` output writes raw serialized models directly to `sys.stdout.write(...)` rather than `Console.print_json(...)`—whose `FORCE_COLOR` handling inside [`rich/console.py`](https://github.com/Textualize/rich/blob/master/rich/console.py) injects ANSI color escapes even into piped `stdout`.
- **Secret-safe crash output:** Retaining `typer`'s default `pretty_exceptions_show_locals=False` ensures unexpected tracebacks do not leak in-scope tokens or environment secrets into CI logs.

### 5. Working Demo Code with an Idempotent `hello-agentic:strip` Path

Greenfield templates either ship empty placeholders (leaving lint, type, coverage, and build checks untested) or hardcode sample logic that is painful to delete cleanly. Instead, `markurtz/hello-agentic` ships a small end-to-end feature (`stats` / `sources` / `url-stats` / `/stats`) tagged with explicit `# hello-agentic:demo`, `>>> hello-agentic:demo`, and `hello-agentic:demo-file:` markers:

- Every check—including unit tests, CLI integration tests, runnable `url-stats` examples, and OpenAPI schema diffs—runs real runtime code from the first commit.
- Running `mise run hello-agentic:strip` deletes demo files, demo imports (including demo-only stdlib imports), and sample config fields cleanly across `copier update`, while retaining `httpx2` as part of the standard Python runtime dependency baseline without requiring lockfile network access or protected-task edits.

## Trade-Offs and Alternatives

| Pattern Area | Adopted Standard | Notable Alternatives | Rationale & Trade-Off |
| :--- | :--- | :--- | :--- |
| **Library & App Logging** | Stdlib `logging` (`NullHandler`) + CLI `RichHandler` + OTel contrib | **`structlog` (`26.1.0`)** or **`loguru` (`0.8.0`)** | Zero runtime dependencies in libraries and universal host/`caplog` compatibility; async high-volume JSON services can layer `structlog` without breaking library callers, while `loguru`'s import-time `stderr` sink suits scripts rather than libraries. |
| **Configuration** | `pydantic-settings` (`frozen=True`, UTF-8, `extra="ignore"`) | **`dynaconf` (`3.3.5`)** or raw **`os.environ`** | Reuses `pydantic` already in runtime dependencies with strong static types; teams needing hierarchical TOML/YAML Vault overrides prefer `dynaconf`, while `extra="ignore"` defers unknown-key warnings in shared `.env` files until `dotenv_filtering` arrives. |
| **HTTP Client & Mocks** | `httpx2` (`>=2.16,<3`) + built-in `httpx2.MockTransport` | **Legacy `httpx` + `respx`**, **`pytest-httpx2`**, or **`aiohttp` / `niquests`** | Eliminates stalled upstream risk, aligns root packages with `Starlette`'s `TestClient`, and keeps `uv.lock` free of extra test packages; callers preferring route-decorator syntax or HTTP/3 can opt into `pytest-httpx2` or `niquests` intentionally. |
| **CLI Framework** | `typer` (`>=0.29`) + `rich` + raw `stdout` JSON | **[`cyclopts`](https://pypi.org/project/cyclopts/) (`5.5.3`)**, **`click` (`8.5.1`)**, or **`argparse`** | Gives FastAPI-aligned ergonomics and generated `docs/reference/cli.md` via `typer utils docs`; `cyclopts` offers cleaner native Python `3.11+` union hints if auto-generated `typer` CLI docs are not required. |

> [!WARNING]
> **When to Adapt These Defaults**
> High-throughput async services emitting thousands of JSON log events per second should replace `RichHandler` formatting with `structlog` JSON processors while leaving library `NullHandler` boundaries intact. Standalone scripts or internal microservices with zero shared workspace tools can tighten `SettingsConfigDict` from `extra="ignore"` to `extra="forbid"`, and CLIs primarily used interactively over short URLs may choose `follow_redirects=True` paired with strict host/SSRF allowlists.

## Adopting Externally and Extending Internally

### Adopting Outside `markurtz/hello-agentic`

You can apply these same four boundaries to any Python library or service without using Copier:

1. **Enforce the `NullHandler` test contract:** Add `logging.getLogger(__name__).addHandler(logging.NullHandler())` in `__init__.py` and verify handler exclusivity in unit tests so extra handlers cannot slip in unnoticed.
2. **Adopt immutable prefixed settings and stream-safe CLIs:** Centralize environment variables in a frozen UTF-8 `BaseSettings` passed via `Context.obj`, route logs/errors to `stderr`, support `-` for `stdin`, add `-h` and eager `--version`, and print `--json` straight to `sys.stdout`.
3. **Migrate to `httpx2`, bound reads, and mock with `MockTransport`:** Replace legacy `httpx` with `httpx2`, keep `follow_redirects=False` by default, stream chunks under a byte cap, and pass `MockTransport` into tests instead of global monkey-patching.

### Extending Internally in `markurtz/hello-agentic`

Inside a repository generated from `markurtz/hello-agentic` (verified by the repository's [testing tiers](../tooling/testing-strategy-and-examples.md) and [packaging gates](python.md)):

- **Adding CLI commands and settings fields:** Add prefixed fields directly to `Settings` (documenting each key in `.env.example`, which `test_env_example_documents_all_fields` checks) and read `ctx.obj` inside new `@app.command()` functions; tag new unit and integration tests with `smoke`, `sanity`, or `regression`.
- **Adding outbound HTTP clients or service settings:** Reuse `read_source(..., client=...)` or inject a shared `httpx2.Client` inside app lifespans, and add server-only fields cleanly to `ApiSettings` (`API_` prefix) inside `apps/api` while keeping database connection URLs aligned with the `db` block.
- **Starting a clean product with `hello-agentic:strip`:** Run `mise run hello-agentic:strip` whenever you are ready to remove the text-stats demo modules, routes, tests, and example folders while keeping `NullHandler`, `Settings`, logging, and `httpx2` ready for domain code.

## See Also and References

- **Related architecture & block guides:** [The `python` Block: Packaging and Quality Gates](python.md) · [Testing Architecture, Coverage, Matrix and Examples](../tooling/testing-strategy-and-examples.md) · [Developer Manual: `DEVELOPING.md`](../files/developing.md) · [The Staged CI Pipeline and PR Gate](../workflows/ci-pipeline-and-pr-checks.md)
- **Live ecosystem benchmarks inspected (`2026-11-24`):** [`Kludex/starlette` `testclient.py`](https://github.com/Kludex/starlette/blob/main/starlette/testclient.py) · [`fastapi/fastapi-cli` `cli.py`](https://github.com/fastapi/fastapi-cli/blob/main/src/fastapi_cli/cli.py) · [`PrefectHQ/prefect`](https://github.com/PrefectHQ/prefect/blob/main/pyproject.toml) · [`pydantic/pydantic-ai`](https://github.com/pydantic/pydantic-ai/blob/main/pydantic_ai_slim/pyproject.toml) · [`urllib3` `__init__.py`](https://github.com/urllib3/urllib3/blob/main/src/urllib3/__init__.py)
- **External specifications & advisories:** [Python Logging HOWTO](https://github.com/python/cpython/blob/main/Doc/howto/logging.rst) · [OpenTelemetry SDK `LoggingHandler` Deprecation (`CHANGELOG.md`)](https://github.com/open-telemetry/opentelemetry-python/blob/main/CHANGELOG.md) · [`httpx2` Aug `2026` Advisories](https://github.com/pydantic/httpx2/security/advisories) · [`urllib3` `GHSA-pq67-6m6q-mj2v`](https://github.com/urllib3/urllib3/security/advisories/GHSA-pq67-6m6q-mj2v) · [`pydantic-settings` `GHSA-4xgf-cpjx-pc3j`](https://github.com/pydantic/pydantic-settings/security/advisories/GHSA-4xgf-cpjx-pc3j)
