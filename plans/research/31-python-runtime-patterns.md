<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T31` — Python Runtime Patterns: Logging, Config, HTTP & CLI

- **Task ID:** `T31` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/blocks/python-runtime-patterns.md`
- **Priority / Scope:** `P3` · `R+O`
- **Current Stage:** `Done` *(Stages A–D complete — `C1: A, C2: A, C3: B, C4: B`, `D1.1`–`D4.3 = A` except `D4.1 = B`, `SETTLED_OVERRIDES: none`; zero `[PROTECTED]` paths modified)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** Approved (`DECISIONS: T31 (Round 2)`) on `2026-11-29`
- **Preflight Note:** Recorded `2026-11-24` on branch `main`. Working tree had an uncommitted Phases 0–2 baseline at preflight, so all existing files remain untouched and this brief is left uncommitted.
- **Live-Disk Refresh (`2026-11-29`):** Re-verified live repo after completed `T01`–`T28`, completed `T29` (`testing-strategy-and-examples.md`), `T30` (`docs/concepts/blocks/python.md`), and the simplified zero-SaaS 4-stage CI/CD workflows: runtime/optional `dependencies` live in `includes/python.jinja`, Python sources/tests live under `template/{% if 'python' in enabled_blocks %}{{ block_folders['python'] }}{% endif %}/`, `T30` retired the `PYTHON_TYPES=mypy` swap and added Stage 1 `python:security`, and `https://www.rfc-editor.org/rfc/rfc2119.txt` returned `HTTP/2 200` directly (`curl -sI`). Paired interactive decision package updated at `.renders/decision-31-python-runtime-patterns.html` *(gitignored)*.

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

Python packages that ship both an importable library and a CLI or service entrypoint share four runtime boundaries where defaults routinely break downstream callers: logging, typed configuration, outbound HTTP, and terminal ergonomics. Modern consensus isolates library behavior from application wiring while keeping tests deterministic and offline.

- **Separate library logging from application handlers:** The [CPython Logging HOWTO](https://github.com/python/cpython/blob/main/Doc/howto/logging.rst) instructs libraries to log through `logging.getLogger(__name__)` and attach only `logging.NullHandler()` on the package's root logger. Without `NullHandler()`, Python's `logging.lastResort` handler writes `WARNING` and higher records directly to `sys.stderr`; conversely, attaching a `StreamHandler` or `RichHandler` at import time overrides the host application's formatting and breaks test capture. Application and CLI entrypoints attach `RichHandler(console=Console(stderr=True), show_path=False)` once, and forward logs to OpenTelemetry via [`opentelemetry-instrumentation-logging`](https://github.com/open-telemetry/opentelemetry-python-contrib/blob/main/instrumentation/opentelemetry-instrumentation-logging/src/opentelemetry/instrumentation/logging/handler.py) rather than the deprecated `opentelemetry.sdk._logs.LoggingHandler`.
- **Centralize typed, prefixed settings in one `BaseSettings` model:** [`pydantic-settings`](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) binds environment variables, `.env` files, and secrets directories to validated Python types using a package-scoped `env_prefix` (for example `<PKG>_LOG_LEVEL`), `env_file_encoding="utf-8"`, and `CaseInsensitive` enums or `_missing_` hooks. When `.env` is shared across tools (such as `mise` or Docker Compose), models set `extra="ignore"` on `2.16.x` (until `dotenv_filtering="match_prefix"` ships in `2.17`), freeze configuration (`frozen=True`), and wrap sensitive credentials in `SecretStr`.
- **Use an actively maintained HTTP client with connection pooling, strict timeouts, and transport mocking:** Downstream packages should use [`pydantic/httpx2`](https://github.com/pydantic/httpx2/blob/main/README.md) (`2.16.2`) instead of stalled upstream `encode/httpx` (`0.28.1`, last released `2024-12-06`). Functions accept an optional injected `httpx2.Client` (reusing persistent pools in callers) or create a short-lived `with httpx2.Client(...) as client:` context manager, configure explicit `httpx2.Timeout` limits, keep `follow_redirects=False` by default for untrusted URLs, bound streamed response bytes to prevent memory exhaustion, and mock requests cleanly in-process via [`httpx2.MockTransport`](https://github.com/pydantic/httpx2/blob/main/docs/advanced/transports.md) or [`pytest-httpx2`](https://github.com/lundberg/pytest-httpx2/blob/master/README.md).
- **Follow `clig.dev` stream separation, exit codes, color standards, and safe crash handling:** Per [Command Line Interface Guidelines (`clig.dev`)](https://github.com/cli-guidelines/cli-guidelines/blob/master/content/_index.md), primary command output and `--json` payloads go to `stdout` while logs, progress, and errors go to `stderr`; `-h`/`--help` and eager `--version` work anywhere; file arguments accept `-` for `stdin`; [`NO_COLOR`](https://no-color.org/) and `FORCE_COLOR` are respected without letting ANSI codes corrupt `--json`; and [`typer.Typer`](https://github.com/fastapi/typer/blob/master/typer/main.py) keeps `pretty_exceptions_show_locals=False` (default since `0.23.0`) so crash tracebacks do not leak local tokens or passwords into CI logs.
- **Ship a cross-surface working demo with an idempotent strip path:** Templates ship a small, tested runtime feature (`stats` / `sources` / `settings` / CLI) so every lint, type, coverage, wheel, and example verb exercises real code from the first commit, paired with an idempotent `template:strip` mechanism whose cuts preserve surrounding structure across `copier update`.

### Authoritative Specifications, Standards & Frameworks

- **[CPython Logging HOWTO — Configuring Logging for a Library](https://github.com/python/cpython/blob/main/Doc/howto/logging.rst):** Establishes `logging.getLogger(__name__)` per module, `logging.NullHandler()` at the package root, avoidance of `lastResort` stderr surprises, and the rule that libraries never attach formatting or stream handlers themselves.
- **[OpenTelemetry Python `LoggingHandler` Deprecation (`#4919`)](https://github.com/open-telemetry/opentelemetry-python/blob/main/CHANGELOG.md) & [`opentelemetry-instrumentation-logging`](https://github.com/open-telemetry/opentelemetry-python-contrib/blob/main/instrumentation/opentelemetry-instrumentation-logging/src/opentelemetry/instrumentation/logging/handler.py):** `opentelemetry-sdk 1.40.0` (`2026-03-04`) deprecated `opentelemetry.sdk._logs.LoggingHandler` (`DeprecationWarning`) in favor of `opentelemetry.instrumentation.logging.handler.LoggingHandler` (`0.66b2`, `2026-10-29`), which translates `logging.LogRecord` objects to the global or explicit `LoggerProvider` (`NoOpLogger` when unconfigured).
- **[Pydantic Settings (`v2.16.3`)](https://docs.pydantic.dev/latest/concepts/pydantic_settings/):** Documents `SettingsConfigDict`, `env_prefix`, `env_file`, `extra="ignore"` vs. `extra="forbid"` asymmetries on `.env` files, upcoming `dotenv_filtering` (`match_prefix`, `only_existing`), and `secrets_dir` handling. Requires Python `>=3.11` since `v2.16.0` (`2026-10-14`).
- **[HTTPX2 (`v2.16.2`)](https://github.com/pydantic/httpx2/blob/main/src/httpx2/CHANGELOG.md) & [Client / Timeout / Transport Docs](https://github.com/pydantic/httpx2/blob/main/docs/advanced/clients.md):** Pydantic's maintained fork of `httpx 0.28.1` (`2.0.0` released `2026-05-12`). Enforces `Timeout(timeout=5.0)` and `follow_redirects=False` by default (`_config.py`, `_client.py`), switched default TLS verification from `certifi` to OS trust stores via `truststore` (`2.3.0`, `2026-06-01`), uses stdlib `compression.zstd` on Python 3.14+ (`2.1.0`), and ships built-in `MockTransport`, `WSGITransport`, and `ASGITransport`.
- **[Command Line Interface Guidelines (`clig.dev`)](https://github.com/cli-guidelines/cli-guidelines/blob/master/content/_index.md) & [`NO_COLOR`](https://no-color.org/):** Standardizes `stdout` vs. `stderr`, `-h`/`--help`, `--version`, `--json` machine-readable output, `-` for `stdin`, non-zero exit codes, and `NO_COLOR`/`FORCE_COLOR` handling (`rich.console.Console` checks `NO_COLOR` non-empty and `FORCE_COLOR` natively in `rich/console.py`).
- **[Typer (`0.29.2`)](https://typer.tiangolo.com/release-notes/) & [Rich (`15.0.0`)](https://github.com/Textualize/rich/blob/master/CHANGELOG.md):** Typer requires Python `>=3.11` (`0.29.2`, `2026-11-18`), defaults `pretty_exceptions_show_locals` to `False` (`0.23.0`, `2026-02-11`), vendors Click internally (`0.26.0`, `2026-05-26`), escapes terminal control characters in error messages (`0.27.3`, `2026-10-06`), and uses Pydantic for parameter validation (`0.29.0`, `2026-11-09`). Rich `15.0.0` (`2026-04-12`) dropped Python 3.8 and provides `RichHandler` and `Console`.

#### Current State of Repository Tooling (Verified `2026-11-24`)

| Tool / Package | Repo Pin | Latest Verified (`2026-11-24`) | Notes & Deprecations |
| :--- | :--- | :--- | :--- |
| **`httpx`** | `>=0.28` *(root package)* | `0.28.1` (`2024-12-06`) | **Stalled (~24 months).** Deprecated in `starlette.testclient` (`StarletteDeprecationWarning`); lacks `truststore` and `httpx2` Aug 2026 CVE fixes. |
| **`httpx2`** | `>=2.16,<3` *(`api` test group only)* | `2.16.2` (`2026-11-16`) | Pydantic's active fork (`py>=3.11`); uses `httpcore2==2.16.2` and `truststore>=0.10`; patched 5 CVEs in `2.11.0`/`2.12.0` (`2026-08-18`). |
| **`respx`** | `>=0.23` *(test group)* | `0.23.1` (`2026-04-08`) | Depends strictly on legacy `httpx>=0.25.0`; `respx/mocks.py` has no `httpx2` support. |
| **`pytest-httpx2`** *(alt)* | — | `1.0.0` (`2026-05-20`) | Pytest plugin providing `httpx2_mock` via `respx`; note `requires_dist = ['respx']`, which pulls legacy `httpx` transitively. |
| **`pytest-httpx`** *(alt)* | — | `0.36.2` (`2026-04-09`) | Dedicated `httpx_mock` plugin for legacy `httpx`. |
| **`pydantic`** | `>=2.14` | `2.14.4` (`2026-11-19`) | Current (`py>=3.10`, `pydantic-core==2.50.5`). |
| **`pydantic-settings`** | `>=2.16` | `2.16.3` (`2026-11-13`) | Current (`py>=3.11` since `2.16.0`); patched `CVE-2026-58203` in `2.14.2` (`2026-06-19`). |
| **`typer`** | `>=0.29` *(template)* / `>=0.20` *(root)* | `0.29.2` (`2026-11-18`) | Current (`py>=3.11`). Vendored Click (`0.26.0`), `pretty_exceptions_show_locals=False` (`0.23.0`), Pydantic parameter validation (`0.29.0`). |
| **`rich`** | `>=15.0` *(template)* / `>=14.0` *(root)* | `15.0.0` (`2026-04-12`) | Current (`py>=3.9`); dropped Python 3.8. |
| **`opentelemetry-api` / `-sdk`** | `>=1.45` | `1.45.2` (`2026-10-29`) | Current. SDK `LoggingHandler` deprecated in `1.40.0` (`2026-03-04`, PR `#4919`). |
| **`opentelemetry-instrumentation-logging`** | `>=0.66b2` | `0.66b2` (`2026-10-29`) | Canonical OTel `LoggingHandler`; contrib instruments remain beta-versioned (`0.66b2`). |
| **`starlette` / `fastapi`** *(`api` block)* | `fastapi>=0.165,<1` | `1.10.0` (`2026-10-24`) / `0.165.0` (`2026-11-18`) | Starlette `1.2.0` (`2026-05-28`) adopted `httpx2` and deprecated `httpx` in `TestClient`. |
| **`structlog` *(alt)*** | — | `26.1.0` (`2026-06-06`) | Active structured logging pipeline; interoperates with stdlib `logging`. |
| **`loguru` *(alt)*** | — | `0.8.0` (`2026-11-11`) | Active; singleton logger with default `stderr` sink and `diagnose` tracebacks. |
| **`cyclopts` *(alt)*** | — | `5.5.3` (`2026-11-24`) | Active pure-type-hint CLI (`py>=3.11`), used by Prefect. |
| **`click` *(alt)*** | — | `8.5.1` (`2026-11-06`) | Active decorator-based CLI engine. |
| **`niquests` / `aiohttp` / `urllib3` / `requests` *(alts)*** | — | `3.21.3` / `3.14.5` / `2.8.0` / `2.34.2` | Active HTTP alternatives; `urllib3` and `requests` are sync-only. |
| **`dynaconf` / `msgspec` *(alts)*** | — | `3.3.5` (`2026-08-05`) / `0.22.0` (`2026-09-29`) | Active alternatives for multi-source config (`dynaconf`) and high-speed serialization (`msgspec`). |

### Common Production Setups & Trade-Off Patterns

| Subsystem / Pattern | Strengths (Strongest Case For It) | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **Logging: stdlib `logging` + `NullHandler` + `RichHandler`/OTel *(adopted)*** | Zero mandatory third-party logging dependency in library code; respects any host application's handlers/formatters; native `pytest` `caplog` support; trivial OTel bridge via `opentelemetry-instrumentation-logging`. | Verbose formatting/extra configuration for structured JSON logs in large microservices; requires discipline to use lazy `%s` formatting instead of f-strings. | Reusable libraries + CLIs where caller control and zero global side effects matter most (supported by `convert_loguru` in `codemods.py` for adoption). |
| **Logging: `structlog` (`26.1.0`)** | Processor pipelines produce clean JSON in prod and colorized key-value output in TTYs; `contextvars` bind `request_id`/`user_id` cleanly in async servers; `ProcessorFormatter` bridges stdlib. | Extra runtime dependency and processor setup even for small libraries; downstream callers not using `structlog` must bridge or wrap it. | Async web services and microservice fleets standardizing on structured JSON observability. |
| **Logging: `loguru` (`0.8.0`)** | Single global `logger` import with zero boilerplate, built-in rotation, and rich tracebacks. | Attaches a default `stderr` sink on import (violating library silence rules); global singleton fights host logging and `caplog`; `diagnose=True` risks leaking secrets in tracebacks. | Standalone scripts and internal apps; poorly suited to reusable libraries. |
| **Config: `pydantic-settings` (`2.16.3`) *(adopted)*** | Shares `pydantic` already in dependencies; enforces typed validation, `env_prefix`, `.env` loading, and `SecretStr`; zero new mental model. | Under `extra="forbid"`, unrelated keys in shared `.env` files raise `ValidationError` (`extra="ignore"` suppresses it, though misspelled prefixed env vars are still silently dropped); `dotenv_filtering` is not yet in `2.16.3`. | Python apps and libraries already using Pydantic v2 models. |
| **Config: `dynaconf` (`3.3.5`) or stdlib `os.environ` + `tomllib`** | `dynaconf` supports layered TOML/YAML/Vault environments out of the box; stdlib `os.environ` adds zero runtime deps for tiny glue code. | `dynaconf` adds dynamic lookup magic with weaker static typing (`ty`/`mypy`); raw `os.environ` scatters parsing and fails late. | `dynaconf` for multi-environment enterprise apps; raw `os.environ` for minimal `apps/api` glue if centralized elsewhere. |
| **HTTP & Tests: `httpx2` (`2.16.2`) + `MockTransport` / `pytest-httpx2`** | Actively maintained by Pydantic; sync + async parity, HTTP/2, OS `truststore`, strict 5s default timeout, `follow_redirects=False`, 5 Aug 2026 CVEs patched; built-in `MockTransport` needs zero test deps. | Migrating existing code requires `import httpx` -> `import httpx2`; `pytest-httpx2` still pulls `respx` -> legacy `httpx` transitively, whereas `MockTransport` requires passing `client` or a transport hook. | Any Python project needing sync/async HTTP without stalled upstream risk. |
| **HTTP & Tests: legacy `httpx` (`0.28.1`) + `respx` *(current template)*** | Familiar `respx` route matching decorator/fixture syntax; broad legacy ecosystem support. | Upstream `encode/httpx` has had no release in ~24 months; triggers `StarletteDeprecationWarning` in FastAPI/Starlette tests; misses `httpx2` security fixes and `truststore`. | Legacy codebases pinned during migration only. |
| **HTTP: `niquests` / `aiohttp` / `requests`** | `niquests` adds HTTP/3 + async over a `requests`-like API; `aiohttp` is mature for high-concurrency async; `requests` is ubiquitous for sync-only scripts. | `requests` is sync-only, follows redirects by default, and has no default timeout (`None` hangs indefinitely); `aiohttp` is async-only; `niquests` has smaller ecosystem adoption. | `aiohttp` for heavy async services; `requests` only for legacy sync tooling. |
| **CLI: `typer` (`0.29.2`) + `rich` (`15.0.0`) *(adopted)*** | Type-hint-driven commands/options; vendored Click eliminates Click version conflicts (`0.26.0`); Pydantic param validation (`0.29.0`); `Rich` handles `NO_COLOR`/`FORCE_COLOR` and tables natively; `typer ... utils docs` generates Markdown docs. | Uses `typer.Option`/`Argument` `Annotated` proxies; `Console.print_json` still emits ANSI color when `FORCE_COLOR=1` is set; `rich_markup_mode` requires care on brackets. | Python libraries and tools wanting FastAPI-style ergonomics and generated CLI docs. |
| **CLI: `cyclopts` (`5.5.3`) / `click` (`8.5.1`) / `argparse`** | `cyclopts` supports native Python `/` & `*` semantics, `Union`, `Literal`, and Pydantic models directly without `typer.Option` proxies; `click` offers lowest-level control; `argparse` has zero deps. | `cyclopts` has a smaller ecosystem and lacks Typer's `utils docs` integration; `click` requires verbose decorators; `argparse` lacks Rich formatting and nested model ergonomics. | `cyclopts` for greenfield Python 3.11+ CLIs with complex type unions; `argparse` for zero-dep scripts. |

### Open-Source Repository Benchmarks (Read Directly from Live Files on `2026-11-24`)

| Repository | Logging & OTel | Config & Models | HTTP & Mocking | CLI & Ergonomics |
| :--- | :--- | :--- | :--- | :--- |
| **[`urllib3/urllib3`](https://github.com/urllib3/urllib3/blob/main/src/urllib3/__init__.py)** | Attaches `NullHandler()` at package root (`lines 12, 71`) and deletes the symbol from namespace (`line 95`). | Stdlib config objects (`Retry`, `Timeout`). | Core HTTP transport pool (sync). | Library only. |
| **[`psf/requests`](https://github.com/psf/requests/blob/main/src/requests/__init__.py)** | Attaches `NullHandler()` at package root (`lines 156, 216`). | Session attributes and adapters. | `urllib3` wrapper; sync-only, `allow_redirects=True` default. | Library only. |
| **[`Kludex/starlette`](https://github.com/Kludex/starlette/blob/main/starlette/testclient.py)** | Standard `logging` (`NullHandler` / ASGI server logs); `1.7.0` added experimental `OpenTelemetryMiddleware`. | Explicit app kwargs and middleware params. | Migrated `TestClient` to `httpx2` in `1.2.0` (`2026-05-28`); imports `httpx2 as httpx` first and emits `StarletteDeprecationWarning` on legacy `httpx` (`lines 26-42`). | Framework only. |
| **[`pydantic/pydantic-ai`](https://github.com/pydantic/pydantic-ai/blob/main/pydantic_ai_slim/pyproject.toml)** | Uses `opentelemetry-api>=1.28.0` and `logfire` / `opentelemetry-instrumentation-httpx`. | `pydantic>=2.12`. | Uses `httpx2>=2.7` (`truststore` TLS) (`lines 63-64`); notes `anthropic>=1` & `mistralai>=3.0` dropped legacy `httpx`, staging `httpx` removal for v3 (`line 176`). | `rich>=13` + `clai` CLI. |
| **[`PrefectHQ/prefect`](https://github.com/PrefectHQ/prefect/blob/main/pyproject.toml)** | Custom `PrefectConsoleHandler` using `rich.console.Console` (`handlers.py:400-433`); `opentelemetry-instrumentation-logging` (`pyproject.toml:100`). | `pydantic-settings>=2.9.1` with `PrefectBaseSettings`, `env_prefix`, and `SecretStr` (`root.py:16-101`). | `httpx[http2]` (`pyproject.toml:58`), explicitly silencing `StarletteDeprecationWarning` in `pyproject.toml:339` until migrating to `httpx2`. | Migrated to `cyclopts>=4.8.0` (`pyproject.toml:41`, `cli/root.py`). |
| **[`fastapi/fastapi-cli`](https://github.com/fastapi/fastapi-cli/blob/main/src/fastapi_cli/cli.py)** | `RichHandler(show_time=False, rich_tracebacks=True, markup=True, show_path=False)` with `logger.propagate = False` (`logging.py:7-20`). | CLI flags and `pyproject.toml` detection. | None (server runner). | `typer.Typer` with `rich_markup_mode="rich"`, `context_settings={"help_option_names": ["-h", "--help"]}`, and eager `version_callback` (`cli.py:29-91`). |
| **[`copier-org/copier`](https://github.com/copier-org/copier/blob/master/pyproject.toml)** | Stdlib `logging` and `plumbum` terminal prompts. | `pydantic>=2.4.2` (`pyproject.toml:29`). | Git/subprocess + `fsspec`. | `plumbum>=1.6.9` (`pyproject.toml:28`). |

### Failure Modes, Incidents & Empirical Evidence

- **Five `pydantic/httpx2` vulnerabilities patched in August 2026 (`2026-08-18`), unpatched in stalled `encode/httpx`:**
  - [`GHSA-f2fp-rgf2-35cp`](https://github.com/pydantic/httpx2/security/advisories/GHSA-f2fp-rgf2-35cp) (`CVE-2026-84378`): quadratic SSE line buffering causing CPU DoS (patched in `httpx2` via `max_event_size`).
  - [`GHSA-h4x7-gw46-3wm6`](https://github.com/pydantic/httpx2/security/advisories/GHSA-h4x7-gw46-3wm6) (`CVE-2026-84379`): multipart part header injection via unvalidated file `Content-Type` and custom headers (patched in `2.11.0`, PR `#1142`).
  - [`GHSA-pf96-p4fj-6566`](https://github.com/pydantic/httpx2/security/advisories/GHSA-pf96-p4fj-6566) (`CVE-2026-84380`): auto-generated conflicting `Content-Length` and `Transfer-Encoding` headers (patched in `2.11.0`, PR `#1137`).
  - [`GHSA-7mj9-2mp8-4m2p`](https://github.com/pydantic/httpx2/security/advisories/GHSA-7mj9-2mp8-4m2p) (`CVE-2026-84381`): secure WebSocket (`wss://`) traffic sent without TLS through SOCKS proxies.
  - [`GHSA-8xx6-hgc6-gc2m`](https://github.com/pydantic/httpx2/security/advisories/GHSA-8xx6-hgc6-gc2m) (`CVE-2026-84382`): streaming response decompression did not bound peak memory (decompression amplification; patched in `2.12.0`, PR `#1126`).
  *Implication:* Any library depending on `httpx>=0.28` stays exposed to all five flaws because `encode/httpx` has not released since `2024-12-06`.
- **HTTP redirect & decompression-chain pitfalls in sibling Python HTTP clients:** [`urllib3` `GHSA-pq67-6m6q-mj2v`](https://github.com/urllib3/urllib3/security/advisories/GHSA-pq67-6m6q-mj2v) (`CVE-2025-50181`, `2025-06-18`) showed redirects remained enabled even when retries were disabled on `PoolManager`; [`urllib3` `GHSA-gm62-xv2j-4w53`](https://github.com/urllib3/urllib3/security/advisories/GHSA-gm62-xv2j-4w53) (`CVE-2025-66418`) documented unbounded decompression chains; and [`psf/requests` `GHSA-9hjg-9r4m-mvj7`](https://github.com/psf/requests/security/advisories/GHSA-9hjg-9r4m-mvj7) (`CVE-2024-47081`) leaked `.netrc` credentials via malicious URLs. Together they underscore keeping `follow_redirects=False` by default on untrusted URL fetches and capping response byte sizes when streaming.
- **`pydantic-settings` secrets-directory symlink traversal (`CVE-2026-58203`):** [`GHSA-4xgf-cpjx-pc3j`](https://github.com/pydantic/pydantic-settings/security/advisories/GHSA-4xgf-cpjx-pc3j) (patched in `2.14.2`, `2026-06-19`) allowed `NestedSecretsSettingsSource` to follow symlinks outside `secrets_dir` and bypass `secrets_dir_max_size`, reinforcing the `>=2.16` floor.
- **Typer traceback secret leak & terminal escape fixes:** Typer `0.23.0` (`2026-02-11`, PR `#1072`) flipped `pretty_exceptions_show_locals` to `False` by default so uncaught CLI exceptions stop dumping local secrets/tokens in Rich tracebacks, and `0.27.3` (`2026-10-06`, PR `#1972`) escaped terminal control characters in error output.
- **OpenTelemetry SDK `LoggingHandler` deprecation breaks `-W error` suites:** `opentelemetry-sdk 1.40.0` (`2026-03-04`, PR `#4919`) emits `DeprecationWarning` when importing `LoggingHandler` from `opentelemetry.sdk._logs`; templates running `pytest` with `filterwarnings = ["error"]` must use `opentelemetry.instrumentation.logging.handler.LoggingHandler`.
- **`Console.print_json` under `FORCE_COLOR=1`:** Reading [`rich/console.py`](https://github.com/Textualize/rich/blob/master/rich/console.py) (`lines 958, 1811`) confirms `Console.print_json` wraps output in a `rich.json.JSON` renderable with `highlight=True` and honors `FORCE_COLOR` even when `stdout` is piped, emitting ANSI escape codes that break downstream `jq` or `json.loads` callers unless `sys.stdout.write` / plain `print` or unstyled output is used for `--json`.

### What Changed in the Last 12 Months (`Nov 2025 – Nov 2026`)

1. **`encode/httpx` stalled and `pydantic/httpx2` took over (`May–Nov 2026`):** `httpx2` launched `2.0.0` (`2026-05-12`), adopted OS `truststore` TLS (`2.3.0`, `2026-06-01`), patched 5 security advisories (`2.11.0`/`2.12.0`, `2026-08-18`), and reached `2.16.2` (`2026-11-16`). Starlette `1.2.0` (`2026-05-28`) adopted `httpx2` and deprecated `httpx` in `TestClient`, while `pytest-httpx2 1.0.0` (`2026-05-20`) shipped for `respx`-style fixtures.
2. **Typer vendored Click & migrated validation to Pydantic (`2026`):** Typer `0.23.0` (`2026-02-11`) defaulted `pretty_exceptions_show_locals=False`; `0.26.0` (`2026-05-26`) vendored Click; `0.27.3` (`2026-10-06`) escaped control chars in errors; `0.29.0` (`2026-11-09`) adopted Pydantic parameter validation; and `0.29.2` (`2026-11-18`) dropped Python 3.10.
3. **OpenTelemetry deprecated SDK `LoggingHandler` (`Mar 2026`):** `opentelemetry-sdk 1.40.0` (`2026-03-04`) deprecated its built-in handler in favor of `opentelemetry-instrumentation-logging` (`0.66b2`, `2026-10-29`).
4. **`pydantic-settings` dropped Python 3.10 & patched `secrets_dir` (`Jun–Nov 2026`):** `2.14.2` (`2026-06-19`) fixed `CVE-2026-58203`, `2.16.0` (`2026-10-14`) required Python `>=3.11`, and `2.16.3` (`2026-11-13`) hardened default secrets sources; `dotenv_filtering` (`match_prefix`/`only_existing`) is documented on `main` ahead of `2.17`.
5. **Rich `15.0.0` (`2026-04-12`):** Dropped Python 3.8 support while keeping `RichHandler` and `Console` `NO_COLOR`/`FORCE_COLOR` semantics stable.
6. **`Cyclopts` matured as a `typer` alternative (`2026`):** Reached `5.5.3` (`2026-11-24`) and was adopted by major Python frameworks such as Prefect (`cyclopts>=4.8.0`).

### PRD Task Row Corrections (Outdated / Inaccurate Leads)

- **Template path omission:** The PRD row lists `template/src/{{ package_name }}/{__init__,__main__,settings,sources,stats}.py.jinja`, omitting the conditional directory expression `template/{% if 'python' in enabled_blocks %}src{% endif %}/{{ package_name }}/...`, `pyproject.toml.jinja`, `blocks/python/env.example.jinja`, `template/.mise/tasks/template/{% if size != 'general' %}strip{% endif %}.jinja`, `tests/**`, `src/template_tools/codemods.py`, and `apps/api/`.
- **Outdated `httpx` / `respx` pillar:** The PRD row cites `injected httpx.Client for respx`. In reality, upstream `httpx` (`0.28.1`, `2024-12-06`) has stalled and is superseded by `httpx2` (`2.16.2`, already pinned in `pyproject.toml.jinja:105` for `api` tests), and injecting `client` exists for connection pooling and `MockTransport` isolation—not `respx`, which monkey-patches globally.

### Verified Primary Sources & General References

| Source / Spec | Type | Version / Date | Accessed | URL | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **CPython Logging HOWTO** | Official Docs | `main` | `2026-11-24` | <https://github.com/python/cpython/blob/main/Doc/howto/logging.rst> | Library `NullHandler()` rule, `lastResort` stderr fallback, never attach formatting handlers in libraries. |
| **OpenTelemetry Python `CHANGELOG.md`** | Release Notes | `1.45.2` (`2026-10-29`) | `2026-11-24` | <https://github.com/open-telemetry/opentelemetry-python/blob/main/CHANGELOG.md> | `1.40.0` (`2026-03-04`, `#4919`) deprecation of `opentelemetry-sdk` `LoggingHandler` in favor of contrib package. |
| **OTel SDK `_logs/_internal/__init__.py`** | Upstream Source | `main` | `2026-11-24` | <https://github.com/open-telemetry/opentelemetry-python/blob/main/opentelemetry-sdk/src/opentelemetry/sdk/_logs/_internal/__init__.py> | Confirms `DeprecationWarning` emitted by SDK `LoggingHandler` (`lines 620-637`). |
| **`opentelemetry-instrumentation-logging`** | Upstream Source | `0.66b2` (`2026-10-29`) | `2026-11-24` | <https://github.com/open-telemetry/opentelemetry-python-contrib/blob/main/instrumentation/opentelemetry-instrumentation-logging/src/opentelemetry/instrumentation/logging/handler.py> | Canonical `LoggingHandler`, `get_logger_provider()` fallback, `NoOpLogger` check (`lines 130-239`). |
| **`pydantic-settings` Settings Docs** | Official Docs | `main` / `2.16.3` (`2026-11-13`) | `2026-11-24` | <https://docs.pydantic.dev/latest/concepts/pydantic_settings/> | `env_prefix`, `extra="ignore"` vs. `forbid`, `.env` unknown-var caveats, `dotenv_filtering` (for `2.17`). |
| **`pydantic-settings` Releases & `GHSA-4xgf-cpjx-pc3j`** | Releases / Advisory | `2.16.3` / `2.14.2` (`2026-06-19`) | `2026-11-24` | <https://github.com/pydantic/pydantic-settings/security/advisories/GHSA-4xgf-cpjx-pc3j> | `CVE-2026-58203` `secrets_dir` symlink traversal; `2.16.0` Python `>=3.11` drop (`releases.atom`). |
| **`pydantic/httpx2` README & Changelog** | Official Docs | `2.16.2` (`2026-11-16`) | `2026-11-24` | <https://github.com/pydantic/httpx2/blob/main/src/httpx2/CHANGELOG.md> | `2.0.0` (`2026-05-12`) fork of `httpx 0.28.1`, `httpcore2`, `truststore` (`2.3.0`), stdlib `zstd`, `2.11.0`/`2.12.0` security fixes. |
| **`httpx2` Client, Timeout & Transport Docs** | Official Docs | `main` | `2026-11-24` | <https://github.com/pydantic/httpx2/blob/main/docs/advanced/clients.md> | Connection pooling via `Client` context manager; `Timeout(5.0)` (`advanced/timeouts.md`); `MockTransport` (`advanced/transports.md`). |
| **`httpx2` `_config.py` & `_client.py`** | Upstream Source | `main` | `2026-11-24` | <https://github.com/pydantic/httpx2/blob/main/src/httpx2/httpx2/_client.py> | Verifies `DEFAULT_TIMEOUT_CONFIG = Timeout(timeout=5.0)` (`_config.py:216`) and `follow_redirects: bool = False` (`_client.py:183`). |
| **`httpx2` Security Advisories (5 CVEs)** | Advisories | `2026-08-18` | `2026-11-24` | <https://github.com/pydantic/httpx2/security/advisories> | `CVE-2026-84378` (`GHSA-f2fp-rgf2-35cp`), `CVE-2026-84379` (`GHSA-h4x7-gw46-3wm6`), `CVE-2026-84380` (`GHSA-pf96-p4fj-6566`), `CVE-2026-84381` (`GHSA-7mj9-2mp8-4m2p`), `CVE-2026-84382` (`GHSA-8xx6-hgc6-gc2m`). |
| **`encode/httpx` Changelog & Advisories** | Upstream Repo | `0.28.1` (`2024-12-06`) | `2026-11-24` | <https://github.com/encode/httpx/blob/master/CHANGELOG.md> | Confirms `0.28.1` is the latest release (`1.0.0` unreleased) and zero advisories published post-2024. |
| **`respx` Changelog & `pytest-httpx2` README** | Upstream Repo | `0.23.1` / `1.0.0` (`2026-05-20`) | `2026-11-24` | <https://github.com/lundberg/pytest-httpx2/blob/master/README.md> | `respx` (`0.23.1`) targets `httpx>=0.25.0` only; `pytest-httpx2 1.0.0` wraps `respx` for `httpx2` (`requires_dist = ['respx']`). |
| **Typer Release Notes & `typer/main.py`** | Official Docs / Source | `0.29.2` (`2026-11-18`) | `2026-11-24` | <https://typer.tiangolo.com/release-notes/> | `0.23.0` `pretty_exceptions_show_locals=False`, `0.26.0` vendored Click, `0.27.3` control-char escaping, `0.29.0` Pydantic validation, `0.29.2` `py>=3.11`. |
| **Rich Changelog, `console.py` & `logging.py`** | Official Source | `15.0.0` (`2026-04-12`) | `2026-11-24` | <https://github.com/Textualize/rich/blob/master/rich/console.py> | Drops Python 3.8 (`CHANGELOG.md`); `NO_COLOR`/`FORCE_COLOR` checks (`console.py:722,958`); `print_json` highlights (`console.py:1811`); `RichHandler` defaults (`logging.py:24-82`). |
| **Command Line Interface Guidelines (`clig.dev`)** | Spec / Guide | `master` | `2026-11-24` | <https://github.com/cli-guidelines/cli-guidelines/blob/master/content/_index.md> | `stdout` data vs. `stderr` logs, `-h`/`--help`, `--version`, `--json`, `-` stdin, exit codes, `NO_COLOR`/`FORCE_COLOR`. |
| **`NO_COLOR` Informal Standard** | Standard | `no-color.org` | `2026-11-24` | <https://no-color.org/> | Non-empty `NO_COLOR` disables ANSI color output. |
| **Sibling HTTP Advisories (`urllib3`, `requests`)** | Advisories | `2024`–`2025` | `2026-11-24` | <https://github.com/urllib3/urllib3/security/advisories/GHSA-pq67-6m6q-mj2v> | `CVE-2025-50181` redirect control, `CVE-2025-66418` (`GHSA-gm62-xv2j-4w53`) decompression chains, `CVE-2024-47081` (`GHSA-9hjg-9r4m-mvj7`) `.netrc` leak. |
| **PyPI Package Metadata (`pypi.org/pypi/*/json`)** | Registry Metadata | `2026-11-24` | `2026-11-24` | <https://pypi.org/pypi/httpx2/json> | Verified exact versions, release dates, `requires-python`, and `requires_dist` across all 20 packages in the tooling table. |
| **OSS Benchmarks (7 Live Repos)** | Repo Files | `main` / `master` | `2026-11-24` | <https://github.com/Kludex/starlette/blob/main/starlette/testclient.py> | Live source files inspected in `urllib3`, `requests`, `starlette`, `pydantic-ai`, `prefect`, `fastapi-cli`, and `copier`. |

### Unverified Leads

- **`CVE-2021-41945` (`encode/httpx`):** Mentioned in web search results for older `httpx < 0.23.0`, but `https://github.com/encode/httpx/security/advisories` showed 0 advisories and no NVD primary record was opened; not cited in Stage B.
- **`CVE-2026-40160` (downstream `httpx` agent SSRF):** Mentioned in web search results for an LLM web-fetch tool; primary advisory URL was not opened; not cited.
- **Internal implementation of `lundberg/pytest-httpx2`:** Fetching `pytest_httpx2/plugin.py` returned HTTP 404; only `README.md` and PyPI JSON metadata (`requires_dist = ['respx']`) were verified and used.
- **`opentelemetry-specification` `bridge-api.md` & `opentelemetry-python` `docs/api/logs.rst`:** Both URLs returned HTTP 404; OTel facts were instead verified directly from `opentelemetry-python/CHANGELOG.md`, `opentelemetry-sdk/.../_logs/_internal/__init__.py`, and `opentelemetry-instrumentation-logging/.../handler.py`.

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts

- **Template Python Package & Configs:** `includes/python.jinja`, `template/{% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja`, `template/{% if 'python' in enabled_blocks %}{{ block_folders['python'] }}{% endif %}/{% if block_folders['python'] != '.' %}pyproject.toml{% endif %}.jinja`, `template/{% if 'python' in enabled_blocks %}{{ block_folders['python'] }}{% endif %}/src/{{ package_name }}/{__init__,__main__,settings,sources,stats}.py.jinja`, `template/.env.example.jinja`, `blocks/python/{block.toml,env.example.jinja,mise.toml.jinja}`.
- **Template Tests, Examples & Strip Lifecycle:** `template/{% if 'python' in enabled_blocks %}conftest.py{% endif %}.jinja`, `template/{% if 'python' in enabled_blocks %}{{ block_folders['python'] }}{% endif %}/tests/conftest.py.jinja`, `template/{% if 'python' in enabled_blocks %}{{ block_folders['python'] }}{% endif %}/tests/unit/test_{logging,package,settings,sources,stats,native}.py.jinja`, `template/{% if 'python' in enabled_blocks %}{{ block_folders['python'] }}{% endif %}/tests/integration/test_cli.py.jinja`, `template/{% if 'python' in enabled_blocks %}{{ block_folders['python'] }}{% endif %}/tests/e2e/test_installed.py.jinja`, `template/examples/{% if example_surfaces['url-stats'] %}url-stats{% endif %}/README.md.jinja`, `template/.config/mise/tasks/template/{% if size != 'general' %}strip{% endif %}.jinja`, `template/.config/mise/tasks/{% if 'python' in enabled_blocks %}python{% endif %}/docs.jinja`.
- **Sibling & Polyglot Variants:** `template/{% if enabled_blocks | select('in', ['api', 'desktop']) | list %}apps{% endif %}/{% if 'api' in enabled_blocks %}api{% endif %}/{pyproject.toml,src/{{ package_name }}_api/{__init__,__main__}.py}.jinja`, `blocks/api/env.example.jinja`, `template/{% if enabled_blocks | select('in', ['cli', 'python-ext', 'wasm']) | list %}crates{% endif %}/{% if 'cli' in enabled_blocks %}cli{% endif %}/src/main.rs.jinja`.
- **Generator Root & Tests:** `pyproject.toml`, `.config/self.yml`, `src/template_tools/{__init__,__main__,codemods,selfhost}.py`, `tests/unit/test_{main,codemods}.py`, `tests/integration/test_{root_files,rendered_scripts}.py`, `tests/renders/test_{render_verbs,template_lifecycle}.py`.

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Library `NullHandler` boundary** | Log via `logging.getLogger(__name__)`; attach *only* `logging.NullHandler()` at package root so importing never configures stderr/handlers. | `template/{% if 'python' in enabled_blocks %}{{ block_folders['python'] }}{% endif %}/src/{{ package_name }}/__init__.py.jinja:38` runs `logging.getLogger(__name__).addHandler(logging.NullHandler())`; modules call `logging.getLogger(__name__)` (`sources.py.jinja:34`, `stats.py.jinja:47`). However, `tests/unit/test_package.py.jinja:30-32` asserts `any(isinstance(handler, logging.NullHandler) ...)` instead of checking that *only* `NullHandler` is attached (unlike its docstring). | **Minor (`G4`)** | Tightening the test assertion (`len(handlers) == 1 and isinstance(handlers[0], logging.NullHandler)`) catches accidental handler leakage while remaining compatible with pytest runs. |
| **CLI `RichHandler` & OpenTelemetry bridge** | Attach `RichHandler(console=Console(stderr=True), show_path=False)` once in CLI entrypoint; bridge to OTel via `opentelemetry.instrumentation.logging.handler.LoggingHandler` when enabled. | `__main__.py.jinja:106-149` adds `RichHandler(console=Console(stderr=True), show_path=False)` idempotently on the package logger (keeping `propagate=True` so pytest `caplog` works) and attaches `opentelemetry.instrumentation.logging.handler.LoggingHandler()` when `settings.opentelemetry` is true; `includes/python.jinja:64-68` defines `[opentelemetry]` extra (`>=1.45` / `>=0.66b2`); `test_logging.py.jinja:51-77` tests both installed and missing-extra paths. | **None (`G7` Keep)** | Keeping `propagate=True` preserves `caplog` and host overrides; relies on `opentelemetry-instrument` or app code to configure the global `LoggerProvider` (explicitly documented in `_add_opentelemetry`). |
| **Typed configuration (`pydantic-settings`)** | Single `BaseSettings` model with `<PKG>_` prefix, `env_file=".env"`, `env_file_encoding="utf-8"`, `frozen=True`, `extra="ignore"` on `2.16.x` when `.env` is shared across tools. | `settings.py.jinja:32-74` defines `ENV_PREFIX = "{{ package_name | upper }}_"`, `LogLevel(StrEnum)` with case-insensitive `_missing_`, and `Settings(BaseSettings)` with `SettingsConfigDict(env_prefix=ENV_PREFIX, env_file=".env", extra="ignore")`. Missing `frozen=True` and explicit `env_file_encoding="utf-8"`. Sibling `apps/api` (`__init__.py.jinja:118`, `__main__.py.jinja:26-27`) reads `os.environ` directly for `API_HOST`, `API_PORT`, `API_CORS_ORIGINS`. | **Minor (`G5`)** | Adding `frozen=True` and `env_file_encoding="utf-8"` matches `Stats`'s immutability and Windows UTF-8 safety; keeping `extra="ignore"` avoids breaking shared `.env` keys (`CORE_HOOKS`, etc.) until `dotenv_filtering` releases in `2.17`. |
| **HTTP client & maintenance (`httpx` vs. `httpx2`)** | Use actively maintained `httpx2` (`2.16.2`) for OS `truststore` TLS and patched Aug 2026 CVEs; avoid stalled `encode/httpx` (`0.28.1`). | `includes/python.jinja:53` pins `"httpx>=0.28"` for both rooted and polyglot Python packages, while `pyproject.toml.jinja:38,41` pins `"respx>=0.23"` and `"httpx2>=2.16,<3"` for `api` tests (`httpx2` is used by Starlette `TestClient`). `sources.py.jinja:30,42,59-62` imports `httpx`. | **Major (`G1`)** | Migrating `includes/python.jinja` from stalled `httpx` to `httpx2` unifies the repo on one maintained HTTP stack, removes 5 unpatched Aug 2026 CVEs, and eliminates duplicate `httpx` + `httpx2` installs in `api`-enabled renders. |
| **HTTP security defaults, pooling & mocking** | Accept injected `client` for pooling + testability; default `follow_redirects=False` on untrusted URLs; bound response body size; mock with `MockTransport` or `pytest-httpx2`. | `sources.py.jinja:41-64` accepts `client: httpx.Client \| None = None` and `timeout: float = 10.0`, but sets `follow_redirects=True` on its owned client (`line 59`) and reads `response.text` with no size bound (unlike `apps/api` `AnalyzeRequest.text`, which caps at `1_000_000` in `__init__.py.jinja:63`). Also lacks `"-"` `stdin` support (which `crates/cli/src/main.rs.jinja:75` implements). | **Major (`G2`)** | Bounding streamed response bytes (e.g., `1_000_000` / configurable `max_bytes`), adding `"-"` `stdin` parity, and switching redirect handling (`Q2`) eliminates memory amplification and SSRF vectors. |
| **CLI ergonomics & `clig.dev` compliance** | `stdout` data vs. `stderr` logs; `-h`/`--help`; eager `--version`; plain `--json` unaffected by `FORCE_COLOR`; avoid redundant settings instantiation. | `__main__.py.jinja:41-100` sets `no_args_is_help=True`, `add_completion=False`, `RichHandler(Console(stderr=True))`, and `typer.Exit(code=1)` on `SourceError`. However: (1) `--version` lacks `is_eager=True` (`line 55`), so `--version` without a subcommand still runs `Settings()` + `configure_logging()`; (2) `-h` is not enabled in `context_settings`; (3) `stats` instantiates `Settings()` a second time (`line 89`) instead of reading `ctx.obj`; (4) `console.print_json(...)` (`line 91`) emits ANSI colors under `FORCE_COLOR=1`; (5) `src/template_tools/__main__.py:187` prints its `red` error to `stdout` instead of `Console(stderr=True)` and lacks `-h`. | **Minor (`G3`)** | Small, clean fixes across `__main__.py.jinja` and `src/template_tools/__main__.py` bring both CLIs into full `clig.dev` compliance without breaking existing options. |
| **Demo & `template:strip` lifecycle** | `template:strip` removes all demo code/tests/examples cleanly and leaves `pyproject.toml`/`uv.lock` accurate and passing `check`. | `template:strip` (`strip.jinja`) cleanly deletes `sources.py`, `stats.py`, their unit tests, `examples/*`, and `# template:demo` blocks across `__main__.py`, `settings.py`, `test_cli.py`, and `env.example.jinja` (`test_strip_then_check` + `test_strip_survives_update` verify this). However, `httpx` and `respx` stay in `pyproject.toml` after `sources.py` is stripped (`includes/python.jinja:53` and `pyproject.toml.jinja:38` have no `# template:demo` markers). | **Minor (`G6`)** | Keeping `httpx2` in `includes/python.jinja` treats an HTTP client as part of the standard runtime baseline (zero protected-path edits); marking HTTP deps `# template:demo` requires adding `uv lock` to protected `strip.jinja` (`Q4`). |
| **Generator self-hosting & `loguru` codemod** | Generator (`template_tools`) dogfoods CLI conventions without needless runtime bloat; `adopt` migrates `loguru` cleanly to stdlib `logging`. | `selfhost.py:121,174-196` skips seeding `src/**` / `tests/**` (`UNSEEDED`) and strips `TEMPLATE_TOOLS_*` keys from root `.env.example`; `codemods.py:104-325` converts `from loguru import logger` and `{}` placeholders to `%s` lazily, flagging `bind`/`opt`/`catch` for manual review. | **None (`G8` Keep)** | Keeps generator dependency footprint lean while enforcing the same library-logging boundary on adopted repos. |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

In the ideal target state, a Python repository rendered from `markurtz/template` cleanly separates **silent, importable library modules** from **one `clig.dev`-compliant CLI entrypoint**, reads **immutable UTF-8 settings once**, and shares **one actively maintained `httpx2` stack** across both the root package and any `api` block without leaving stale dependencies or ANSI leaks.

- **Library logging stays strictly silent until an entrypoint configures handlers:** Package `__init__.py` attaches *only* `logging.NullHandler()` per the [CPython Logging HOWTO](https://github.com/python/cpython/blob/main/Doc/howto/logging.rst), modules log lazily via `logging.getLogger(__name__)`, and unit tests assert `NullHandler` exclusivity rather than mere presence (`G4`, `D3.3`).
- **Entrypoint logging bridges Rich stderr and canonical OpenTelemetry cleanly:** The CLI attaches `RichHandler(console=Console(stderr=True), show_path=False)` once (`propagate=True` preserved for `caplog` and host frameworks) and attaches [`opentelemetry.instrumentation.logging.handler.LoggingHandler`](https://github.com/open-telemetry/opentelemetry-python-contrib/blob/main/instrumentation/opentelemetry-instrumentation-logging/src/opentelemetry/instrumentation/logging/handler.py) when `[opentelemetry]` is installed and enabled (`G7`, `D1.3`).
- **One frozen, UTF-8 `BaseSettings` instance drives CLI and library defaults:** `Settings` sets `frozen=True`, `env_file_encoding="utf-8"`, `<PKG>_` prefix, and `extra="ignore"` (documented until `2.17` `dotenv_filtering`), instantiated once in the Typer root callback and passed through `typer.Context.obj` (`G3`, `G5`, `D3.1`, `D3.2`, `D4.1`/`Q3`).
- **One actively maintained `httpx2` client with bounded reads and safe redirect defaults:** Both the Python package and `api` tests standardize on [`pydantic/httpx2`](https://github.com/pydantic/httpx2/blob/main/src/httpx2/CHANGELOG.md) (`2.16.2`) via `includes/python.jinja` for OS `truststore` TLS and patched Aug 2026 CVEs, streaming responses under a `max_bytes` cap with safe redirect defaults and `"-" stdin` parity (`G1`, `G2`, `D1.1`, `D2.1`–`D2.3`, `Q1`, `Q2`).
- **CLIs honor `clig.dev` streams, shortcuts, and color isolation:** `--version` runs eagerly (`is_eager=True`), `-h` joins `--help`, errors in both the rendered CLI and `template_tools` write to `stderr`, `pretty_exceptions_show_locals` stays `False`, and `--json` writes plain unhighlighted JSON on `stdout` regardless of [`FORCE_COLOR`](https://github.com/Textualize/rich/blob/master/rich/console.py) or [`NO_COLOR`](https://no-color.org/) (`G3`, `D3.1`, `D4.3`).
- **Clean demo-to-production strip without broken locks:** `template:strip` removes demo modules, tests, examples, and `# template:demo` blocks idempotently across `copier update`, with an explicit maintainer decision on whether `httpx2` remains part of the standard Python runtime stack (`G6`, `D4.2`, `Q4`).

#### 2. Directory & File Structure: Current vs. Ideal

Conditional paths apply when `python` is enabled (`size = python` or `polyglot`; `{{ block_folders['python'] }}` is `.` at root or `packages/python` when Rust/Web is primary), with `api`, `python-ext`, and `rust`/`cli` adding sibling blocks and `size != 'general'` enabling `template:strip`.

```text
Current Repo Setup (T31 Scope, Live 2026-11-29)
├── includes/
│   └── python.jinja                                      [change - G1/D1.1] (httpx>=0.28)
├── template/
│   ├── .env.example.jinja                                [keep]
│   ├── .config/mise/tasks/template/strip.jinja           [keep - D4.2=A] (0 [PROTECTED] edits)
│   └── (when python enabled)/
│       ├── pyproject.toml.jinja                          [change - G1/D2.1] (respx + api httpx2)
│       ├── {{ block_folders['python'] }}/
│       │   ├── pyproject.toml.jinja                      [keep] (if non-rooted; includes python_package)
│       │   ├── src/{{ package_name }}/
│       │   │   ├── __init__.py.jinja                     [keep] (NullHandler)
│       │   │   ├── __main__.py.jinja                     [change - G3/D3.1] (eager --version, -h, ctx.obj, plain --json)
│       │   │   ├── settings.py.jinja                     [change - G5/D3.2] (add frozen=True, env_file_encoding)
│       │   │   ├── sources.py.jinja                      [change - G1/G2/D2.2/D2.3] (httpx2, max_bytes, stdin, redirects)
│       │   │   └── stats.py.jinja                        [keep] (frozen Pydantic demo model)
│       │   └── tests/
│       │       ├── README.md.jinja                       [change - G1/D2.1/T29] (mentions respx)
│       │       ├── unit/test_package.py.jinja            [change - G4/D3.3] (any -> only NullHandler)
│       │       ├── unit/test_logging.py.jinja            [keep] (RichHandler + OTel bridge)
│       │       ├── unit/test_settings.py.jinja           [change - G5/D3.2] (verify frozen Settings)
│       │       ├── unit/test_sources.py.jinja            [change - G1/G2/D2.1/T29] (respx -> MockTransport)
│       │       └── integration/test_cli.py.jinja         [change - G1/G2/G3/C2/C3] (FORCE_COLOR --json, -h, stdin)
│       └── examples/url-stats/README.md.jinja            [change - G1/D1.1] (names httpx)
├── template/apps/api/                                    (when api enabled)
│   ├── pyproject.toml.jinja                              [confirm - C1] (explicit pydantic-settings dep?)
│   └── src/{{ package_name }}_api/{__init__,__main__,db}.py.jinja [change - D4.1=B/C1] (os.environ -> ApiSettings)
├── blocks/{python,api}/                                  [keep - T30] (ci/*.yml.jinja, env.example.jinja, mise.toml.jinja)
├── docs/concepts/tooling/testing-strategy-and-examples.md [sync - T29/C4] (L56 respx -> MockTransport)
├── src/template_tools/{__main__.py,codemods.py,selfhost.py}     [change - G3/D4.3] (CLI -h + stderr errors; G8 keep)
└── tests/{unit/test_main,integration/test_root_files,renders/test_render_verbs}.py [change - G1/G3] (L872)

Ideal Target Setup (R1 Locked + Confirmations C1–C4)
├── includes/
│   └── python.jinja                                      [R1: D1.1=A/D4.2=A] (httpx2>=2.16,<3 kept after strip)
├── template/
│   ├── .env.example.jinja                                [keep]
│   ├── .config/mise/tasks/template/strip.jinja           [R1: D4.2=A] (untouched; 0 [PROTECTED] edits)
│   └── (when python enabled)/
│       ├── pyproject.toml.jinja                          [R1: D1.1=A/D2.1=A] (single httpx2; MockTransport)
│       ├── {{ block_folders['python'] }}/
│       │   ├── pyproject.toml.jinja                      [keep] (if non-rooted)
│       │   ├── src/{{ package_name }}/
│       │   │   ├── __init__.py.jinja                     [keep] (NullHandler only)
│       │   │   ├── __main__.py.jinja                     [R1: D3.1=A] (eager --version, -h/--help, ctx.obj, raw JSON; confirm C3)
│       │   │   ├── settings.py.jinja                     [R1: D3.2=A] (frozen=True, env_file_encoding=utf-8, extra=ignore)
│       │   │   ├── sources.py.jinja                      [R1: D2.2=A/D2.3=A] (httpx2, streamed max_bytes, stdin '-', follow_redirects=False)
│       │   │   └── stats.py.jinja                        [keep]
│       │   └── tests/
│       │       ├── README.md.jinja                       [R1: D2.1=A] (MockTransport)
│       │       ├── unit/test_package.py.jinja            [R1: D3.3=A] (asserts NullHandler is sole handler)
│       │       ├── unit/test_logging.py.jinja            [keep]
│       │       ├── unit/test_settings.py.jinja           [R1: D3.2=A]
│       │       ├── unit/test_sources.py.jinja            [R1: D2.1=A] (MockTransport + T29 markers)
│       │       └── integration/test_cli.py.jinja         [confirm - C2/C3] (MockTransport patch vs stub + redirect flag)
│       └── examples/url-stats/README.md.jinja            [R1: D1.1=A] (rfc2119 verified HTTP/2 200 direct)
├── template/apps/api/                                    (when api enabled)
│   ├── pyproject.toml.jinja                              [confirm - C1] (+pydantic-settings>=2.16?)
│   └── src/{{ package_name }}_api/{settings,__init__,__main__,db}.py.jinja [confirm - D4.1=B/C1] (ApiSettings + NoDecode CORS)
├── blocks/{python,api}/                                  [keep - T30] (zero-SaaS 4-stage CI + python:security aligned)
├── docs/concepts/tooling/testing-strategy-and-examples.md [confirm - T29/C4] (respx -> httpx2.MockTransport)
├── docs/concepts/blocks/python-runtime-patterns.md       [Stage D - C4] (newcomer-first concept essay)
├── src/template_tools/{__main__.py,codemods.py,selfhost.py}     [R1: G3/G8/D4.3=A] (-h/--help + Console stderr errors)
└── tests/{unit/test_main,integration/test_root_files,renders/test_render_verbs}.py [R1: G1/G3] (L872)
```

#### 3. Architecture & Execution Flows: Current vs. Ideal

##### Flow A — Runtime CLI, Settings, Logging & HTTP Path

Current (As-Is):

```mermaid
flowchart LR
    cli["CLI Invocation"] --> rootCb["root Callback Reads Settings"]
    rootCb --> logCfg["RichHandler stderr + Optional OTel"]
    rootCb --> cmd["stats Subcommand Re-reads Settings"]
    cmd --> src["sources.read_source"]
    src --> httpOld["Legacy httpx Client follow_redirects True Unbounded Text"]
    src --> apiSplit["api Block Pulls Separate httpx2 Test Dep"]
    cmd --> outJson["Console.print_json Vulnerable to FORCE_COLOR"]
```

Ideal (Target):

```mermaid
flowchart LR
    cli["CLI Invocation -h or --help or Eager --version"] --> rootCb["root Callback Builds Frozen UTF-8 Settings"]
    rootCb --> logCfg["RichHandler stderr + Optional OTel in Context.obj"]
    rootCb --> cmd["stats Subcommand Reuses Context Settings"]
    cmd --> src["sources.read_source Supports Stdin Dash"]
    src --> httpNew["Unified httpx2 Client Streamed max_bytes Safe Redirects"]
    httpNew --> mock["Tested via Built-in httpx2.MockTransport"]
    cmd --> outJson["Plain stdout JSON Isolated from FORCE_COLOR"]
```

##### Flow B — Template Composition, Verification & Strip Lifecycle

Current (As-Is):

```mermaid
flowchart LR
    tpl["includes/python.jinja + blocks/python"] --> render["Copier Render into Project"]
    render --> lock["uv sync Installs httpx + respx + api httpx2"]
    lock --> tests["pytest Checks any NullHandler + respx Mocks"]
    tests --> strip["mise run template:strip Deletes Demo Modules"]
    strip --> leftover["Unused httpx and respx Remain in pyproject.toml"]
```

Ideal (Target):

```mermaid
flowchart LR
    tpl["includes/python.jinja + blocks/python"] --> render["Copier Render into Project"]
    render --> lock["uv sync Installs Unified httpx2 Stack"]
    lock --> tests["pytest Sole NullHandler + MockTransport + T29 Markers"]
    tests --> ci["Zero-SaaS 4-Stage CI + python:security + weekly.yml"]
    ci --> settled["D4.2=A Keep httpx2 With Zero Protected Edits"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Ideal Action | Gap / Decision |
| :--- | :--- | :--- | :--- | :--- |
| `includes/python.jinja` | `Template-managed` *(macro for rooted & polyglot `pyproject.toml`)* | Flow A, Flow B; feeds `uv sync --locked`, `python:security`, `python:build` | Replace `httpx>=0.28` -> `httpx2>=2.16,<3` (`BSD-3-Clause`, allowlisted); kept after strip | `G1`, `G6`, `D1.1=A`, `D4.2=A` |
| `template/.../pyproject.toml.jinja` | `Project-owned` *(rendered on copy; updates merge via Copier; `selfhost.py:84` keeps root independent)* | Flow B; PEP 735 groups, `uv` `exclude-newer = "7 days"`, `pytest<9.2`, `api` workspace | Drop `respx>=0.23` & duplicate `api` `httpx2` line; use `httpx2.MockTransport` | `G1`, `D1.1=A`, `D2.1=A` |
| `template/.../{{ block_folders['python'] }}/src/{{ package_name }}/__init__.py.jinja` | `Project-owned` *(unseeded in root `selfhost.py:121`)* | Flow A, Flow B; exports `__version__`, attaches `NullHandler`, checked by `test_package.py` | Keep as-is | `G4`, `D3.3=A` |
| `template/.../{{ block_folders['python'] }}/src/{{ package_name }}/__main__.py.jinja` | `Project-owned` *(unseeded in root `selfhost.py:121`)* | Flow A, Flow B; `python:build` wheel `--version`, `python:docs` (`typer ... utils docs`), `test_cli.py`, `test_installed.py` | Add `is_eager=True` on `--version`, `-h`/`--help`, pass `Settings` via `ctx.obj`, write raw `stdout` JSON (confirm `C3`) | `G3`, `D3.1=A`, `C3` |
| `template/.../{{ block_folders['python'] }}/src/{{ package_name }}/settings.py.jinja` | `Project-owned` *(unseeded in root `selfhost.py:121`)* | Flow A; loaded by CLI & tests, documented in `.env.example` | Add `frozen=True` and `env_file_encoding="utf-8"` to `SettingsConfigDict`; keep `extra="ignore"` | `G5`, `D3.2=A` |
| `template/.../{{ block_folders['python'] }}/src/{{ package_name }}/sources.py.jinja` | `Project-owned` *(demo file deleted by `template:strip`)* | Flow A, Flow B; `url-stats` example (`rfc2119` HTTP/2 200), `test_sources.py`, `test_cli.py` | Switch `httpx` -> `httpx2`, stream with `max_bytes=1_000_000`, add `"-"` `stdin`, default `follow_redirects=False` | `G1`, `G2`, `D2.2=A`, `D2.3=A` |
| `template/.../{{ block_folders['python'] }}/src/{{ package_name }}/stats.py.jinja` | `Project-owned` *(demo file deleted by `template:strip`)* | Flow A, Flow B; `test_stats.py`, `test_native.py`, `apps/api` | Keep as-is (`ConfigDict(frozen=True)`, lazy `%s` logging) | — |
| `template/.../{{ block_folders['python'] }}/tests/unit/test_package.py.jinja` | `Project-owned` | Flow B; `mise run python:test-unit` (`TEST_CADENCE` markers) | Tighten `test_library_logging_is_silent` to assert *only* `NullHandler` is attached | `G4`, `D3.3=A` |
| `template/.../{{ block_folders['python'] }}/tests/unit/test_logging.py.jinja` | `Project-owned` | Flow A, Flow B; `mise run python:test-unit` | Keep as-is (`RichHandler` + `opentelemetry-instrumentation-logging` coverage) | `G7`, `D1.3=A` |
| `template/.../{{ block_folders['python'] }}/tests/unit/test_settings.py.jinja` | `Project-owned` | Flow A, Flow B; `mise run python:test-unit` | Add frozen immutability assertion (`T29` markers) | `G5`, `D3.2=A` |
| `template/.../{{ block_folders['python'] }}/tests/unit/test_sources.py.jinja` & `integration/test_cli.py.jinja` | `Project-owned` | Flow A, Flow B; `TEST_CADENCE` unit/int (`T29` markers), `test_strip_then_check` | Migrate `respx` -> `httpx2.MockTransport` (`C2` CLI mock hook), test `max_bytes`, redirects, `stdin`, `-h`, eager `--version`, `FORCE_COLOR=1` `--json` | `G1`–`G3`, `D2.1`–`D3.1`, `C2`, `C3` |
| `template/.../{{ block_folders['python'] }}/tests/README.md.jinja` & `examples/url-stats/README.md.jinja` | `Project-owned` | Flow B; `docs:gen`, `test_examples_structure.py` | Update `httpx`/`respx` prose to `httpx2` and `MockTransport` | `G1`, `D1.1=A`, `D2.1=A` |
| `template/.../apps/api/{pyproject.toml,src/.../{settings,__init__,__main__,db}}.jinja` | `Project-owned` *(when `api` enabled)* | Flow A, Flow B; `api:lint`, `api:test-unit`, Starlette `TestClient` | Implement `ApiSettings(BaseSettings)` (`D4.1=B`); confirm layout, explicit `pydantic-settings`, `NoDecode` CORS, & `DATABASE_URL` scope (`C1`) | `G5`, `D4.1=B`, `C1` |
| `template/.config/mise/tasks/template/strip.jinja` | `Template-managed` *(propagates to `.config/mise/tasks/template/strip` **`[PROTECTED]`**)* | Flow B; `test_strip_then_check`, `test_strip_survives_update`, `test_rendered_scripts.py` | Keep untouched (`D4.2=A` — zero `[PROTECTED]` path edits) | `G6`, `D4.2=A` |
| `blocks/{python,api}/` (`block.toml`, `env.example.jinja`, `mise.toml.jinja`, `ci/*.yml.jinja`) | `Block-fragment` *(synced by `T30`)* | Flow A, Flow B; zero-SaaS 4-stage CI + `weekly.yml` | Keep as-is (`ty` default, `mypy` swap retired, `python:security` allowlists `httpx2`) | `G7`, `T29`, `T30` |
| `docs/concepts/tooling/testing-strategy-and-examples.md:56` | `Docs-only` *(`T29`)* | `docs:build`, `docs:links`, cross-doc consistency | Sync `respx` -> `httpx2.MockTransport` (`C4`) | `G1`, `T29`, `C4` |
| `docs/concepts/blocks/python-runtime-patterns.md` | `Docs-only` *(Stage D target)* | `docs:build`, `docs:links`, `docs:prose`, `zensical.toml`, `concepts/index.md` | Author newcomer-first overview + rationale + adopt/extend guide matching `T29`/`T30` (`C4`) | `Stage D`, `C4` |
| `src/template_tools/__main__.py` & `tests/unit/test_main.py` | `Generator-only` | Flow A; `template-tools` CLI & `mise run python:test-unit` | Add `-h`/`--help` and `Console(stderr=True)` for error messages; keep free of `settings.py`/`httpx2` | `G3`, `G8`, `D4.3=A` |
| `tests/integration/test_root_files.py` & `tests/renders/test_render_verbs.py` | `Generator-only` | Flow B; `mise run test-int`, `mise run test-renders` | Update `uv.lock` fixture / `NOTICE` check from `httpx` -> `httpx2` (`test_render_verbs.py:872`) | `G1`, `D1.1=A` |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Quick wins / low-risk alignments (`G3`–`G5`; `D3.1`–`D3.3`, `D4.3`):** Updating `__main__.py.jinja`, `src/template_tools/__main__.py`, `settings.py.jinja`, and `test_package.py.jinja` touches only small, localized surfaces, preserves existing CLI flags and env names (`<PKG>_LOG_LEVEL`, `<PKG>_OPENTELEMETRY`), and requires zero changes to `blocks/python/` or `copier.yml`.
- **Structural / template changes (`G1`, `G2`, `D4.1=B`; `D1.1`, `D2.1`–`D2.3`, `C1`–`C4`):** Switching `httpx` -> `httpx2` in `includes/python.jinja`, removing `respx` + duplicate `api` `httpx2` in `pyproject.toml.jinja`, hardening `sources.py.jinja`, adding `ApiSettings` in `apps/api` (`C1`), and updating tests (`C2`, `C3`) and `testing-strategy-and-examples.md:56` (`C4`); Stage C then propagates via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots` (`python` and `polyglot` snapshot trees), verified by `mise run check`, `mise run self --check`, and `mise run test-int`. Zero `[PROTECTED]` files are modified (`D4.2=A`).
- **Backwards compatibility & migration impact:** All modified Python package files (`pyproject.toml`, `src/**`, `tests/**`, `apps/api/**`) are **project-owned** (`_skip_if_exists` does not block them, and Copier merges template updates onto existing repos). Keeping comma-separated parsing (`NoDecode`) on `API_CORS_ORIGINS` preserves `.env.example` and `playwright.config.ts.jinja` compatibility. A `copier.yml` `_migrations` script is unnecessary; a concise `CHANGELOG.md` note suffices.
- **Cross-topic dependencies & boundaries:**
  - **`T29` (`tooling/testing-strategy-and-examples.md`):** Done; owns orthogonal tiers, `smoke`/`sanity`/`regression` + `TEST_CADENCE` markers, and `pytest>=9.0.3,<9.2`. New `T31` tests follow `T29` markers, and line 56 of `testing-strategy-and-examples.md` syncs `respx` -> `httpx2.MockTransport` (`C4`).
  - **`T30` (`blocks/python.md`):** Done; owns packaging, `ruff`, `ty` (single default after retiring `PYTHON_TYPES=mypy`), `python:security`, `uv` workspaces, and wheel E2E. `T31` swaps `httpx` -> `httpx2` (allowlisted `BSD-3-Clause` in `python:security`) without duplicating `T30` packaging rules or docs.
  - **`T34` (`architecture/copier-lifecycle-and-self-hosting.md`):** Pending; owns `selfhost.py`, `codemods.py` (`convert_loguru`), and `strip.jinja`. `D4.2=A` leaves `strip.jinja` untouched.
  - **`T37` (`blocks/cli.md`):** Pending; owns Rust `crates/cli/`; `D2.3=A`'s `"-"` `stdin` support aligns Python `stats` with `crates/cli/src/main.rs.jinja:75`.
  - **`T42` (`blocks/api-and-db.md`):** Pending (`plans/research/42-api-and-db.md`); owns `apps/api/` + `db`. `D1.1=A` resolves `T42`'s split `httpx` vs. `httpx2` state, and `C1` confirms how `ApiSettings` (`D4.1=B`) coordinates `DATABASE_URL` with `T42`.
- **What we intentionally keep as-is (`S1`–`S5`, `G6`–`G8`):** Keep `NullHandler()` library silence (`S1`), keep `opentelemetry-instrumentation-logging` (`S2`), keep `RichHandler` on `stderr` + `package.propagate = True` (`S3`, `D1.3=A`), keep `pretty_exceptions_show_locals=False` (`S4`), keep `extra="ignore"` on `Settings` (`S5`, preventing `.env` collisions with `mise` keys until `pydantic-settings 2.17` ships `dotenv_filtering`), keep `httpx2` in `includes/python.jinja` after `template:strip` (`D4.2=A`, zero `[PROTECTED]` edits), and keep `src/template_tools/` free of `settings.py` and `httpx2` (`G8`, `D4.3=A`).

### Live `2026-11-29` Cross-Task (`T01`–`T30`) & Simplified CI/CD Alignment

- **`T29` & `T30` live state verified:** `T30` (`docs/concepts/blocks/python.md`) retired `PYTHON_TYPES=mypy`, switched to `[tool.pytest] strict = true`, moved wheel E2E into `blocks/python/ci/e2e.yml.jinja`, kept `python:build`'s isolated wheel `--version` check (`blocks/python/mise.toml.jinja:236`, accelerated by `D3.1=A` eager `--version`), and added Stage 1 `python:security` (`pip-licenses` — `httpx2` uses allowlisted `BSD-3-Clause`). `T29` (`docs/concepts/tooling/testing-strategy-and-examples.md`) still references `respx` at line `56` (and `template/.../tests/README.md.jinja:47`), while `tests/renders/test_render_verbs.py` shifted `assert "httpx" in notices` to line `872`.
- **Simplified zero-SaaS 4-stage CI/CD workflows verified:** `ci.yml`, `pr.yml`, `main.yml`, `nightly.yml`, `weekly.yml`, and `blocks/{python,api}/ci/*.yml.jinja` run concise `quality -> functional -> build -> e2e` jobs with zero external SaaS uploaders (`diff-cover` in PR `$GITHUB_STEP_SUMMARY`, nightly `python-cov` + `.coverage-baseline.json`, `bullfrog`-isolated OIDC publishing). Live `curl -sI` on `2026-11-29` confirmed `https://www.rfc-editor.org/rfc/rfc2119.txt` returns `HTTP/2 200` directly (no redirects), so `weekly.yml` `test-examples --network` (`includes/examples/url-stats.py.jinja`) passes cleanly under `D2.2=A` (`follow_redirects=False`).
- **`D4.1: B` (`ApiSettings`) `API_CORS_ORIGINS` gotcha:** `pydantic-settings` JSON-decodes `list[str]` env vars by default, which raises a parse error on plain comma-separated `API_CORS_ORIGINS=http://127.0.0.1:3000` (`.env.example` & `playwright.config.ts.jinja`). `ApiSettings` must accept comma-separated text cleanly (e.g., `Annotated[list[str], NoDecode]` or string parsing property) without breaking `TEST_CADENCE` / `playwright` tests (`C1`).
- **Stage D newcomer-first framing directive:** Author `docs/concepts/blocks/python-runtime-patterns.md` as a newcomer-friendly high-level overview of the runtime architecture, rationale, trade-offs, and external/internal adoption (consistent with `T29` and `T30`), avoiding over-indexing on T31's gap-analysis delta (`C4`).

### Decision Space Cross-Reference (`S1`–`S5`, `C1`–`C4`, `D1.1`–`D4.3`)

Interactive preview and deterministic export live in `.renders/decision-31-python-runtime-patterns.html` *(gitignored)*.

- **Settled Defaults (`SETTLED_OVERRIDES: none`):** `S1` (`NullHandler()` library silence), `S2` (OTel contrib `LoggingHandler`), `S3` (`stderr` logs / `stdout` data), `S4` (`pretty_exceptions_show_locals=False`), `S5` (`extra="ignore"` until `pydantic-settings 2.17`).
- **Round 2 Pre-Implementation Confirmations (`L0`):** `C1` (`ApiSettings` scope, layout & explicit dep), `C2` (`test_cli.py` HTTP mock injection), `C3` (CLI `--follow-redirects` flag), `C4` (`T29`/`T30`/`T42` sync + newcomer-first Stage D essay).
- **L1 Runtime Stack & Boundaries (Round 1 Locked):** `D1.1: A` (`httpx2>=2.16,<3`), `D1.2: A` (keep `typer>=0.29` + `rich>=15.0`), `D1.3: A` (stdlib + `NullHandler` + `RichHandler` + OTel, `propagate=True`).
- **L2 HTTP Testing, Safety & Input Surfaces (Round 1 Locked):** `D2.1: A` (`httpx2.MockTransport`), `D2.2: A` (`follow_redirects: bool = False`), `D2.3: A` (`max_bytes=1_000_000` + `"-"` `stdin`).
- **L3 Configuration, CLI Ergonomics & Guards (Round 1 Locked):** `D3.1: A` (full `clig.dev` bundle), `D3.2: A` (`frozen=True` + `env_file_encoding="utf-8"`), `D3.3: A` (sole-`NullHandler` test guard).
- **L4 Optional Variants, Demo Strip & Generator (Round 1 Locked):** **`D4.1: B`** (`ApiSettings(BaseSettings)` in `apps/api`), `D4.2: A` (keep `httpx2` in `includes/python.jinja`; zero `[PROTECTED]` `strip.jinja` edits), `D4.3: A` (`-h` + `stderr` in `src/template_tools/__main__.py`; keep lean).

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write the final `docs/concepts/` essay until the reconciliation decisions below are approved.

### Disposition per Gap

| Gap | Proposed Path Forward | Disposition | Rationale & Cost |
| :--- | :--- | :--- | :--- |
| **`G1`**: Root package uses stalled `httpx` + `respx` instead of `httpx2` | Migrate `includes/python.jinja`, `template/.../pyproject.toml.jinja`, `sources.py.jinja`, `test_{sources,cli}.py.jinja`, `tests/README.md.jinja`, `examples/url-stats/README.md.jinja`, `testing-strategy-and-examples.md:56`, `test_root_files.py`, and `test_render_verbs.py:872` (`D1.1=A`, `D2.1=A`, `C2`; `Flow A`, `Flow B`) to `httpx2>=2.16,<3` + built-in `httpx2.MockTransport`, removing duplicate `api` `httpx2` pin and `respx`. | `Adopt (R1 Submitted: D1.1=A, D2.1=A)` | **Stage A source:** `pydantic/httpx2` (`2.16.2`, 5 Aug 2026 CVEs patched), `encode/httpx` stalled (`2024-12-06`), `Kludex/starlette` deprecation; `httpx2` is BSD-3-Clause (`python:security` allowlisted). **Change cost:** edits 10 template/include/test/doc files + `snapshots/` (`python`, `polyglot`). **Cost to leave:** stalled HTTP client with 5 unpatched CVEs and dual stacks. |
| **`G2`**: `sources.py` unbounded HTTP body, default `follow_redirects=True`, no `stdin` | Stream responses in `sources.py.jinja` (`D2.2=A`, `D2.3=A`, `C3`; `Flow A`) with `max_bytes: int = 1_000_000`, support `"-"` for `stdin` (matching Rust `cli`), and default `follow_redirects: bool = False`, updating `test_{sources,cli}.py.jinja`. | `Adopt (R1 Submitted: D2.2=A, D2.3=A)` | **Stage A source:** `httpx2` `GHSA-8xx6-hgc6-gc2m` (`CVE-2026-84382`), `urllib3`/`requests` redirect advisories, `clig.dev` `-` stdin rule. Live check confirmed `rfc2119.txt` returns `HTTP/2 200` directly (`weekly.yml` safe). **Change cost:** edits 3 template files + `snapshots/`. |
| **`G3`**: CLI `clig.dev` & ergonomics gaps (`--version`, `-h`, `Settings`, `--json`, `stderr`) | Update `template/.../__main__.py.jinja` and `src/template_tools/__main__.py` (`D3.1=A`, `D4.3=A`; `Flow A`) with `is_eager=True` on `--version` (accelerating `python:build`), `help_option_names=["-h", "--help"]`, `typer.Context.obj` for `Settings`, plain `stdout` JSON (`print(result.model_dump_json())`), and `Console(stderr=True)` for `template_tools` errors, plus `test_cli.py.jinja` & `test_main.py`. | `Adopt (R1 Submitted: D3.1=A, D4.3=A)` | **Stage A source:** `clig.dev` guidelines, `rich/console.py:958,1811` (`FORCE_COLOR` + `print_json`), `fastapi/fastapi-cli/cli.py:30`. **Change cost:** edits 2 source files + 2 test files + `snapshots/`. |
| **`G4`**: `test_package.py` checks `any(NullHandler)` instead of *only* `NullHandler` | Tighten `test_library_logging_is_silent` in `template/.../tests/unit/test_package.py.jinja` (`D3.3=A`; `Flow B`) to assert `[type(h) for h in handlers] == [logging.NullHandler]`. | `Adopt (R1 Submitted: D3.3=A)` | **Stage A source:** CPython Logging HOWTO ("do not add any handlers other than `NullHandler`"). **Change cost:** 1-line edit in `test_package.py.jinja` + `snapshots/`. |
| **`G5`**: `Settings` mutability/encoding (`frozen=True`, `env_file_encoding`) & `apps/api` env | Add `frozen=True` and `env_file_encoding="utf-8"` in `template/.../settings.py.jinja` + `test_settings.py.jinja` (`D3.2=A`; `Flow A`); keep `extra="ignore"` (`S5`); replace raw `os.environ` in `apps/api` with `ApiSettings(BaseSettings)` (`D4.1=B`, confirm details in `C1`). | `Adopt (R1 Submitted: D3.2=A, D4.1=B)` | **Stage A source:** `pydantic-settings` docs (`NoDecode` / comma-separated `API_CORS_ORIGINS`). **Change cost:** 2 keys in `settings.py.jinja` + `apps/api` `ApiSettings` + `snapshots/`. |
| **`G6`**: `template:strip` retains HTTP deps after removing `sources.py` | Keep `httpx2` in `includes/python.jinja` as part of the standard Python runtime stack (`D4.2=A`; `Flow B`). Zero edits to `[PROTECTED]` `strip.jinja`. | `Keep (R1 Submitted: D4.2=A)` | **Change cost:** zero (no protected-path edits; `template:strip` remains fast & offline). |
| **`G7`**: OTel `LoggingHandler` extra & `propagate=True` design | Keep `opentelemetry.instrumentation.logging.handler.LoggingHandler` (`>=0.66b2`) in `__main__.py.jinja` & `includes/python.jinja` (`S2`, `D1.3=A`; `Flow A`), optional `[opentelemetry]` extra, and `propagate=True`; document wiring in Stage D. | `Keep (R1 Submitted: D1.3=A)` | **Stage A source:** `opentelemetry-python` PR `#4919` (`1.40.0`) & `opentelemetry-instrumentation-logging`. **Change cost:** zero. |
| **`G8`**: `src/template_tools/` omits `settings.py` & HTTP client | Keep `src/template_tools/` (`D4.3=A`; `Flow A`) free of `settings.py` and `httpx2`, applying only `G3`'s `stderr` + `-h` CLI fixes to `src/template_tools/__main__.py`. | `Keep (R1 Submitted: D4.3=A)` | Minimal dependency footprint for generator tooling (`pyproject.toml:56-63`). |

### Stage C System Changes *(Applied)*

Zero **`[PROTECTED]`** paths required changes (`D4.2=A` left `.config/mise/tasks/template/strip` untouched):

- [x] `includes/python.jinja` (`G1`, `G6`, `D1.1=A`, `D4.2=A`; `Flow A`, `Flow B`): switched `"httpx>=0.28"` -> `"httpx2>=2.16,<3"` (kept after `template:strip`).
- [x] `template/{% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja` (`G1`, `D1.1=A`, `D2.1=A`; `Flow B`): removed duplicate `api`-group `"httpx2>=2.16,<3"` and `"respx>=0.23"` in favor of built-in `httpx2.MockTransport`.
- [x] `template/{% if 'python' in enabled_blocks %}{{ block_folders['python'] }}{% endif %}/src/{{ package_name }}/sources.py.jinja` (`G1`, `G2`, `D2.2=A`, `D2.3=A`; `Flow A`): switched `httpx` -> `httpx2`, extracted `_read_response()` streaming helper with `DEFAULT_MAX_BYTES = 1_000_000`, added `"-"` `stdin` support, and defaulted `follow_redirects: bool = False`.
- [x] `template/{% if 'python' in enabled_blocks %}{{ block_folders['python'] }}{% endif %}/src/{{ package_name }}/__main__.py.jinja` (`G3`, `D3.1=A`, `C3=B`; `Flow A`): added `_version_callback` with `is_eager=True` on `--version`, `context_settings={"help_option_names": ["-h", "--help"]}`, stored `Settings` in `typer.Context.obj` for `stats`, added `--follow-redirects` (`default=False`), and emitted plain `stdout` JSON (`sys.stdout.write(f"{result.model_dump_json(indent=2)}\n")`, matching `examples/cli-stats/cli.md.jinja` and immune to `FORCE_COLOR=1`) with `import sys  # template:demo`.
- [x] `template/{% if 'python' in enabled_blocks %}{{ block_folders['python'] }}{% endif %}/src/{{ package_name }}/settings.py.jinja` (`G5`, `D3.2=A`; `Flow A`): added `frozen=True` and `env_file_encoding="utf-8"` to `SettingsConfigDict`.
- [x] `template/{% if enabled_blocks | select('in', ['api', 'desktop']) | list %}apps{% endif %}/{% if 'api' in enabled_blocks %}api{% endif %}/` (`G5`, `D4.1=B`, `C1=A`; `Flow A`): added `settings.py.jinja` (`ApiSettings` with `env_prefix="API_"`, `frozen=True`, `env_file_encoding="utf-8"`, `NoDecode` + comma validator for `API_CORS_ORIGINS`), added explicit `"pydantic-settings>=2.16"` in `apps/api/pyproject.toml.jinja`, kept `DATABASE_URL` in `db.py.jinja` for `T42`, wired `__init__.py.jinja` & `__main__.py.jinja`, and added `TestApiSettings` to `apps/api/tests/test_app.py.jinja`.
- [x] `template/{% if 'python' in enabled_blocks %}{{ block_folders['python'] }}{% endif %}/tests/` (`test_package.py.jinja`, `test_sources.py.jinja`, `test_settings.py.jinja`, `integration/test_cli.py.jinja`, `tests/README.md.jinja`) (`G1`–`G5`, `T29`, `C2=A`, `C3=B`; `Flow A`, `Flow B`): asserted sole `NullHandler`, migrated to `httpx2.MockTransport` (`lambda` monkeypatch on `sources.httpx2.Client` in `test_sources.py`/`test_cli.py`), added `T29` intent markers, and covered byte caps, redirect blocking/opt-in, `"-"` `stdin`, eager `--version`, `-h`, `FORCE_COLOR=1` `--json`, and frozen `Settings`.
- [x] `template/examples/{% if example_surfaces['url-stats'] %}url-stats{% endif %}/README.md.jinja`, `docs/concepts/tooling/testing-strategy-and-examples.md:56` (`T29` `C4=B`), `docs/concepts/blocks/python.md` (`T30`), `plans/research/42-api-and-db.md` (`T42` `C4=B`), `tests/integration/test_root_files.py:67-68`, and `tests/renders/test_render_verbs.py:872` (`G1`, `D1.1=A`, `D2.1=A`; `Flow B`): updated `httpx`/`respx` references to `httpx2`/`httpx2.MockTransport` and synced cross-task links.
- [x] `src/template_tools/__main__.py` and `tests/unit/test_main.py` (`G3`, `D4.3=A`; `Flow A`): added `context_settings={"help_option_names": ["-h", "--help"]}`, `err_console = Console(stderr=True)`, and routed `adopt` refusal errors to `stderr`.
- [x] Propagated via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots` (`tests/snapshots/{python,polyglot}/**`).
- [x] Verified `mise run check`, `mise run self --check`, `LINKS_OFFLINE=1 mise run core:test-int`, `mise run test-renders -- -k "not polyglot and (TestPythonVerbs or TestPythonRelease or TestExamples)"`, and an `api + db + python` render lifecycle (`api:lint`, `api:test-unit`, `python:types`, `python:test-unit`, `python:test-int`, `template:strip`).

### Round 2 Pre-Implementation Confirmation Points (`C1`–`C4`)

Superseded by `DECISIONS: T31 (Round 2)` sign-off (`C1: A, C2: A, C3: B, C4: B`).

### Sign-Off Record

- **Round 1 Status:** `Submitted` (`2026-11-29` — `D1.1`–`D4.3 = A` except `D4.1 = B`, `SETTLED_OVERRIDES: none`)
- **Round 2 Status:** `Approved` *(`Pending` | `Approved` | `Changes Requested`)*
- **Approved By:** Maintainer (`DECISIONS: T31 (Round 2)`)
- **Date:** `2026-11-29`
- **Notes:** Approved `C1: A, C2: A, C3: B, C4: B, D1.1–D4.3 = A` except `D4.1 = B`, `SETTLED_OVERRIDES: none`. Zero `[PROTECTED]` paths modified (`D4.2=A`). Updated `T29`/`T30`/`T42` cross-task alignments and authored `docs/concepts/blocks/python-runtime-patterns.md` as a newcomer-first conceptual guide.

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied (`2026-11-29`):** Unified `httpx2>=2.16,<3` in `includes/python.jinja`; dropped `respx` + duplicate `api` pin in `pyproject.toml.jinja`; hardened `sources.py.jinja`, `settings.py.jinja`, and `__main__.py.jinja`; added `ApiSettings` (`apps/api/src/.../settings.py.jinja`) + explicit `pydantic-settings>=2.16` (`C1: A`); migrated tests to `httpx2.MockTransport` (`C2: A`) and added `--follow-redirects` (`C3: B`) + `T29` markers; updated `src/template_tools/__main__.py` (`-h`, `err_console`); synced `T29`/`T30`/`T42` docs/briefs (`C4: B`); ran `mise run self`, `gen`, `format`, and `snapshots`.
- **Checks Run:** `mise run check` (`255` unit tests, `ruff`, `ty`, `validate-pyproject`, `rumdl`, `yamllint`, `tombi`, `typos`, `workflows`, `reuse`, `agents:verify`, offline `core: links` 0 errors); `mise run self --check`; `LINKS_OFFLINE=1 mise run core:test-int`; `mise run test-renders -- -k "not polyglot and (TestPythonVerbs or TestPythonRelease or TestExamples)"` (`13 passed, 20 skipped`, covering `TestPythonVerbs`, `TestPythonRelease`, `TestExamples`); plus live `polyglot` `api+db+python` render check (`api:lint`, `api:test-unit` `9 passed`, `python:types`, `ruff check`, `template:strip`, post-strip `python:test-unit` `12 passed`, `python:test-int` `5 passed`). *(Note: prior full `mise run python:test-int` run before the final `ty`/`B010`/`indent=2` test polish passed `16,228` tests, `2,797 skipped`; post-edit checks re-verified all gates and Python renders below.)*

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/blocks/python-runtime-patterns.md` *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile — framed as a newcomer-friendly high-level overview of Python runtime design, rationale, trade-offs, and external/internal adoption matching `T29` and `T30`)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, `docs/concepts/tooling/testing-strategy-and-examples.md:56` (`C4: B`), `docs/concepts/blocks/python.md`, `plans/research/42-api-and-db.md` (`C4: B`), [PRD](../docs-deep-dives-prd.md) status (`T31` `Done`, `31 / 44`)
- **Verification Results:**
  - [x] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`)
  - [x] `mise run format --check && mise run check`
  - [x] `mise run docs:build`, `mise run docs:links`, and `mise run docs:prose` (`0` Vale errors across `85` files)
  - [x] `mise run self --check` *(after Stage C template/block updates)*

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
