<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T43` — The `contract` Block: OpenAPI & Hey API SDK

- **Task ID:** `T43` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/blocks/contract.md`
- **Priority / Scope:** `P4` · `Blk` *(rendered when `contract` is enabled; depends on `api` and `node`)*
- **Current Stage:** `Done` *(Stages A–D complete; approved `2026-11-30`)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** Approved (`2026-11-30`)

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

Cross-language monorepos linking a Python HTTP API to TypeScript front-end or desktop consumers must prevent **schema-to-client drift** without creating merge-conflict noise or pulling generated runtime quirks into application code. Current engineering consensus converges on six practices:

- **Single authoritative schema direction (code-first or spec-first, never hand-synced):** Pick one source of truth and derive every downstream artifact from it. In FastAPI backends, [FastAPI's SDK generation guide](https://fastapi.tiangolo.com/advanced/generate-clients/) derives the OpenAPI schema directly from Python route signatures and Pydantic models, exports it deterministically to a committed `openapi.json` (or `.yaml`), and treats any divergence between app code and committed schema as a CI failure. Spec-first systems instead author an OpenAPI document or [TypeSpec](https://github.com/microsoft/typespec) schema first and generate both server stubs and client SDKs.
- **Assign clean, stable `operationId` values and explicit error models:** Default FastAPI `operationId` strings encode method and path segments (e.g., `create_analysis_analyses_post`), producing awkward TypeScript function names. Configuring `generate_unique_id_function` on `FastAPI(...)` yields clean SDK identifiers (`health()`, `createAnalysis()`), provided uniqueness is enforced across modules ([FastAPI: Custom Generate Unique ID](https://fastapi.tiangolo.com/advanced/generate-clients/#preprocess-the-openapi-specification-for-the-client-generator)). Likewise, generated clients only type HTTP error responses (such as `404` or `409`) when routes declare them in `responses={...}` ([FastAPI: Additional Responses](https://fastapi.tiangolo.com/advanced/additional-responses/)); undeclared `HTTPException` responses leave the client's `error` union incomplete (`422` validation errors only).
- **Prefer AST-based TypeScript codegen over string/Handlebars templates:** Legacy generators that interpolate OpenAPI path keys, parameter names, or server URLs into template strings (`openapi-typescript-codegen`, older `swagger-typescript-api`) have suffered critical Remote Code Execution vulnerabilities (`CVE-2026-108551`, `CVE-2026-54666`). Modern AST-based generators such as [`@hey-api/openapi-ts`](https://heyapi.dev/docs/openapi/typescript/get-started) construct syntax nodes cleanly and decouple schema parsing, TypeScript types (`@hey-api/typescript`), HTTP transport (`@hey-api/client-fetch`), and ergonomic SDK wrappers (`@hey-api/sdk`).
- **Isolate generated code behind a compiled workspace package (`dist/`):** Generated runtimes frequently fail ultra-strict TypeScript compiler flags such as [`exactOptionalPropertyTypes`](https://www.typescriptlang.org/tsconfig/exactOptionalPropertyTypes.html) (still open in [`hey-api/hey-api#2363`](https://github.com/hey-api/hey-api/issues/2363)). Compiling the client package into JavaScript + `.d.ts` declarations (`dist/`) lets the consumer app (`apps/web`) keep `exactOptionalPropertyTypes: true` enabled while isolating relaxed flags inside the client's own `tsconfig.json`. Enabling [`declarationMap: true`](https://www.typescriptlang.org/tsconfig/declarationMap.html) ensures editor "Go to Definition" jumps to the generated TypeScript source rather than opaque `.d.ts` files.
- **Enforce drift detection in CI (either gitignored build-time generation or committed-and-checked generation):** Teams split on whether to gitignore or commit the generated TypeScript files, but agree that CI must verify zero drift against the committed OpenAPI document by regenerating and type-checking consumers on every backend or schema change.
- **Verify contracts at two layers — hermetic MSW unit tests and live full-stack E2E tests:** Client wrappers should be unit-tested against [MSW v3](https://mswjs.io/docs/api/setup-server/listen) (`onUnhandledFrame: "error"`) so unhandled network calls fail loudly, paired with browser/E2E tests (e.g., Playwright) running against the real API server to catch serialization, CORS, and runtime behavior that static schemas and mocks cannot model.

### Authoritative Specifications, Standards & Current Tool State

- **[OpenAPI Specification `v3.2.1`](https://spec.openapis.org/oas/latest.html) (released 2026-04-16; `3.2.0` released 2025-09-19; `3.1.2` released 2025-01-20):** Defines the JSON/YAML HTTP contract format aligned with JSON Schema 2020-12 (`3.1+`). `3.2.0` added the `$self` base-URI field, hierarchical tag metadata (`summary`, `parent`, `kind`), streaming `itemSchema`, and additional HTTP/auth constructs ([OAI Releases](https://github.com/OAI/OpenAPI-Specification/releases)). FastAPI `0.165.0` emits OpenAPI `3.1.0` by default.
- **[Hey API (`@hey-api/openapi-ts`)](https://heyapi.dev/docs/openapi/typescript/get-started):** Plugin-driven OpenAPI-to-TypeScript generator producing `client/`, `core/`, `types.gen.ts`, `sdk.gen.ts`, and `client.gen.ts` ([Hey API Output](https://heyapi.dev/docs/openapi/typescript/output)). Version `0.99.0` (2026-06-22) bundles core parsing/codegen packages (`@hey-api/codegen-core`, `@hey-api/json-schema-ref-parser`, `@hey-api/spec-types`, `@hey-api/shared`, `@hey-api/types`) and ships `@hey-api/client-fetch` built in ([Hey API Fetch Client](https://heyapi.dev/docs/openapi/typescript/clients/fetch)); standalone `@hey-api/client-fetch` on npm (`0.13.1`, 2025-06-12) is superseded by the bundled client plugin.
- **[FastAPI Client Generation & Additional Responses](https://fastapi.tiangolo.com/advanced/generate-clients/):** Official FastAPI pattern using `generate_unique_id_function` on `FastAPI(...)` and explicit `responses={...}` declarations so generated TypeScript SDKs receive ergonomic names and complete response/error types ([Additional Responses](https://fastapi.tiangolo.com/advanced/additional-responses/)).
- **[TypeScript Compiler Options (`exactOptionalPropertyTypes`, `declarationMap`)](https://www.typescriptlang.org/tsconfig/exactOptionalPropertyTypes.html):** Distinguishes omitted keys from `undefined` values in optional properties and emits `.d.ts.map` source maps for cross-package IDE navigation ([`declarationMap`](https://www.typescriptlang.org/tsconfig/declarationMap.html)).
- **[Mock Service Worker (MSW) `v3.0.7`](https://mswjs.io/docs/api/setup-server/listen):** Intercepts `fetch` in Node/Vitest; `v3.0.0` (2026-09-28) dropped CommonJS (ESM-only), raised minimum TypeScript to `5.9`, and renamed `onUnhandledRequest` to `onUnhandledFrame` ([MSW `v3.0.0` Release Notes](https://github.com/mswjs/msw/releases/tag/v3.0.0)).

#### Current State of Repository Tooling (Verified `2026-11-24`; Synced `2026-11-30`)

| Tool | Repo Pin | Latest Verified (`2026-11-24` / `2026-11-30`) | Release Date | Deprecations / Status Notes |
| :--- | :--- | :--- | :--- | :--- |
| **`@hey-api/openapi-ts`** | `0.99.0` | `0.99.0` *(re-verified `2026-11-30`)* | `2026-06-22` | Pre-`1.0` (`0.x`); `0.99.0` added Presets API, `plugin.imports`, plugin config merging, and `getBaseUrl()` defaults; `typescript` peer range `>=5.5.3 \|\| >=6.0.0`. Supersedes standalone `@hey-api/client-fetch` (`0.13.1`, `2025-06-12`). |
| **`valibot`** *(via `D1.2: B`)* | *(adding `1.5.0`)* | `1.5.0` *(verified `2026-11-30`)* | `2026-09-09` | Zero runtime dependencies, `MIT` license (passes `node:security`), clears `minimumReleaseAge: 10080` (7-day cooldown). Supported natively by Hey API `valibot` v1 plugin. |
| **`msw`** | `3.0.5` | `3.0.7` | `2026-11-18` | `3.0.0` (`2026-09-28`) renamed `onUnhandledRequest` -> `onUnhandledFrame`, dropped CJS, requires TS `>= 5.9`. Repo already uses `onUnhandledFrame`. |
| **`vitest` / `@vitest/coverage-v8`** | `5.1.0` | `5.1.1` | `2026-11-18` | `5.1.0` (`2026-11-02`) added `--since-last-run` and `vi.when`; `T29` added `@vitest/coverage-v8` (`5.1.0`) to `pnpm-workspace.yaml` and `packages/client/package.json`. |
| **`typescript`** | `6.0.3` | `7.0.2` (`6.0.3` pinned) | `2026-07-08` (`6.0.3`: `2026-04-16`) | `6.0.x` is the final JS-API compiler line before Go-native `7.0`; `pnpm-workspace.yaml` (`T40`) pins `6.0.3` for `typedoc` and `@astrojs/check` compatibility. |
| **`fastapi`** | `>=0.165,<1` | `0.165.0` | `2026-11-18` | Active; `0.165.0` added configurable request body/form limits; `T42` upgraded `apps/api` routes to async handlers + `GET /ready`. |
| **`oxlint` / `oxfmt`** | `1.93.0` / `0.78.0` | *(managed in `T40`)* | — | Active; configured to ignore `packages/client/src/generated/**` and `**/dist/**`. |

### Common Production Setups & Trade-Off Patterns

| Approach / Pattern | Strengths (Strongest Case For It) | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **`@hey-api/openapi-ts` (AST codegen + bundled Fetch client)** | Generates clean tree-shakeable functions + TypeScript types + bundled `client-fetch` with zero JVM dependency; actively maintained (`0.99.0`); modular plugins (`zod`, `valibot`, TanStack Query); AST pipeline avoids string-template injection. | Still pre-`1.0` (`0.x` minors occasionally include breaking changes); generated runtime still fails `exactOptionalPropertyTypes: true` (`#2363`); small generated wrapper footprint (~several KB). | Polyglot monorepos with a FastAPI/OpenAPI backend needing ergonomic typed fetch functions and optional validators. |
| **`openapi-typescript` (`7.13.0`) + `openapi-fetch` (`0.17.0`)** | `openapi-typescript` emits pure compile-time `.d.ts` path/schema interfaces (`0` runtime bytes); `openapi-fetch` is a tiny typed `fetch` wrapper with minimal generated code. | **Shift in maintenance (`2025-12-29`):** Maintainer placed `openapi-fetch`, `openapi-react-query`, and `openapi-metadata` into **maintenance mode** ([Discussion #2559](https://github.com/openapi-ts/openapi-typescript/discussions/2559)) to focus solely on `openapi-typescript`. | Teams wanting pure path-indexed TypeScript types with zero generated SDK functions, willing to supply or wrap their own `fetch` layer. |
| **`orval` (`8.49.0`)** | Rich first-class integration with React Query, SWR, Angular, and auto-generated MSW mock handlers directly from OpenAPI specs (`2026-11-22`). | Heavier configuration surface; ties client generation closely to specific UI data-fetching hooks rather than a framework-agnostic workspace package. | React/Vue apps standardized on TanStack Query + generated MSW mocks. |
| **`oazapfts` (`7.5.0`)** | Very small tree-shakeable TypeScript `fetch` client (`2026-03-20`); minimal runtime (`@oazapfts/runtime`); battle-tested for public npm SDKs (used by Immich). | Smaller plugin ecosystem (no built-in Zod/Valibot/TanStack Query plugins) and less momentum than Hey API. | Publicly published TypeScript SDK packages prioritizing minimal runtime dependencies. |
| **OpenAPI Generator (`v7.27.0`)** | Supports 50+ target languages (Go, Java, Kotlin, Swift, Dart, Python, TS) from one OpenAPI file (`2026-10-08`). | Requires a Java/JVM runtime in developer setups and CI; template-heavy output is verbose and less idiomatic in TypeScript. | Multi-language SDK distribution (mobile + server + web) where one tool must emit many languages. |
| **Design-first OpenAPI or Microsoft TypeSpec (`1.18.0`)** | Models contracts in concise TypeScript-like syntax ([TypeSpec](https://github.com/microsoft/typespec), `2026-11-11`) before writing backend or frontend code; prevents accidental backend-driven breaking changes. | Adds a separate schema compilation step and toolchain; duplicates Pydantic/SQLModel definitions if Python code also validates requests. | Large organizations with separate backend/frontend teams or public multi-service APIs. |
| **Code-first TS RPC (`tRPC v11.31.3`) or `oRPC` (`1.16.5`)** | End-to-end type inference with zero codegen step (`tRPC`); `oRPC` adds first-class OpenAPI 3.1 emission and Standard Schema validation (`zod`, `valibot`). | Requires a TypeScript/Node/Bun backend; cannot infer types from a Python/FastAPI or Rust server. | Pure-TypeScript full-stack monorepos (e.g., Next.js + Node API). |
| **Protobuf / ConnectRPC (`@connectrpc/connect 2.3.0` + Buf)** | Binary/JSON wire efficiency, strict schema evolution checks (`buf breaking`), and native streaming across Go/Python/Rust/TS browsers. | Non-RESTful `.proto` authoring workflow; loses standard REST/OpenAPI ecosystem (FastAPI Swagger UI, `curl` simplicity). | High-throughput polyglot microservices and streaming RPCs. |
| **Consumer-Driven Contract Testing (`Pact`) vs. Schema Drift + `oasdiff` + `Schemathesis`** | Pact verifies exact consumer payload expectations against independent provider deployments without sharing a monorepo. | High operational complexity (Pact Broker, per-consumer contract publishing) unnecessary when producer and consumer live in one repo. Inside a monorepo, `oasdiff` (`v1.39.0`) detects breaking OpenAPI changes and `Schemathesis` (`v4.34.2`) fuzz-tests server conformance. | Pact for multi-repo microservices; committed `openapi.json` + CI drift/compat checks for monorepos. |
| **Gitignored generated SDK (`markurtz/template`, Windmill) vs. Committed generated SDK (`full-stack-fastapi-template`, Airflow, Immich, Prefect)** | **Gitignored:** Impossible for generated TypeScript to drift from `openapi.json`; zero giant generated diffs in PRs; cleaner code review. **Committed:** Works immediately on fresh checkout before running `setup`/`codegen`. | **Gitignored:** Requires `mise run setup` (or `contract:build`) before IDE type-checking works cleanly. **Committed:** Inflates PR diffs, causes merge conflicts, and requires pre-commit/CI checks to stay fresh. | Gitignored when a standard `setup` verb always builds the client; committed when external consumers or hookless editors read the raw repo. |

### Open-Source Repository Benchmarks (Read Directly from Live Files on `2026-11-24`)

Six actively maintained open-source repositories were inspected directly from their live repository files:

| Repository | Backend / Schema Source | Schema Committed? | Client Generator & Pin | Generated Client Committed? | Key Config & Drift Enforcement Pattern |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[`fastapi/full-stack-fastapi-template`](https://github.com/fastapi/full-stack-fastapi-template)** | FastAPI (`backend/app/main.py`) with `custom_generate_unique_id` (`{tag}-{name}`) | No (`frontend/.gitignore` ignores copied `openapi.json`) | `@hey-api/openapi-ts` (`0.97.3`) + `@hey-api/client-axios` | **Yes** (`frontend/src/client/index.ts` committed) | `frontend/openapi-ts.config.ts` uses `byTags` class strategy (`{{name}}Service`); `scripts/generate-client.sh` dumps schema via `uv run`, regenerates, and runs Biome lint. |
| **[`apache/airflow`](https://github.com/apache/airflow)** | FastAPI (`api_fastapi`) | **Yes** (`v2-rest-api-generated.yaml`) | `@7nohe/openapi-react-query-codegen` (`^1.6.2`, wrapping `@hey-api/openapi-ts`) in main UI; `@hey-api/openapi-ts` (`^0.99.0`) + `@hey-api/client-axios` in `simple-auth` UI | **Yes** (`openapi-gen/` committed) | `.pre-commit-config.yaml` regenerates `v2-rest-api-generated.yaml` on Python API changes and excludes `openapi-gen/` from `oxlint`, ruff, and Apache RAT license checks; `openapi-merge-cli` merges public + UI schemas. |
| **[`windmill-labs/windmill`](https://github.com/windmill-labs/windmill)** | Rust (`windmill-api`) | **Yes** (`backend/windmill-api/openapi.yaml`) | `@hey-api/openapi-ts` (`^0.43.0`) via CLI script in `frontend/package.json` | **No** (`frontend/.gitignore` excludes `/src/lib/gen`) | Generates `./src/lib/gen` on demand via `pnpm run generate-backend-client` from the committed `openapi.yaml`, keeping generated code out of git diffs. |
| **[`immich-app/immich`](https://github.com/immich-app/immich)** | NestJS | **Yes** (`open-api/immich-openapi-specs.json`) | `oazapfts` (`7.5.0`) + `openapi-generator-cli` (`2.42.2`) pinned in `mise.toml` | **Yes** (`packages/sdk/src/fetch-client.ts` committed; `packages/**/build` gitignored) | Root `mise.toml` pins `oazapfts` and orchestrates `//:open-api` task; SDK uses `@oazapfts/runtime` for tree-shakeable public npm publishing (`@immich/sdk`). |
| **[`PrefectHQ/prefect`](https://github.com/PrefectHQ/prefect)** | FastAPI | No (`ui-v2/.gitignore` ignores `oss_schema.json`) | `openapi-typescript` (`^7.13.0`) + `openapi-fetch` (`^0.17.0`) + `zod` (`^4.6.7`) | **Yes** (`ui-v2/src/api/prefect.ts` committed) | `ui-v2/package.json` runs `service-sync` (`generate_oss_openapi_schema.py` -> `openapi-typescript` -> `rm oss_schema.json`). |
| **[`langgenius/dify`](https://github.com/langgenius/dify)** | Mixed + `@orpc/openapi` | Code-defined oRPC | `@orpc/openapi-client` + `@orpc/zod` (`web/package.json`) | N/A (typed client inferred) | Uses oRPC (`@orpc/openapi`, `@orpc/zod`) inside `web/` for TS-native OpenAPI-compatible contract routes with Zod runtime validation. |

**Key empirical takeaway:** Production FastAPI + TypeScript stacks overwhelmingly converge on `@hey-api/openapi-ts` (`full-stack-fastapi-template`, `apache/airflow`, `windmill-labs/windmill`), while Windmill demonstrates the clean gitignored-generated-client model (`openapi.yaml` committed, `src/lib/gen` gitignored) that `markurtz/template` pairs with `mise` task dependencies and `dist/` isolation.

### Failure Modes, Incidents & Empirical Evidence

- **Critical code injection in template-string OpenAPI generators (`CVE-2026-108551`, `CVE-2026-54666`):**
  - **[`CVE-2026-108551` (OSV)](https://osv.dev/vulnerability/CVE-2026-108551) (published 2026-10-10, CVSS 4.0 Critical):** `openapi-typescript-codegen` through `0.31.0` interpolated unescaped OpenAPI path keys, parameter names, `servers[0].url`, and `info.version` directly into Handlebars single-quoted string literals, allowing arbitrary JavaScript execution when generating or importing clients from an untrusted OpenAPI document.
  - **[`CVE-2026-54666` / `GHSA-w284-33mx-6g9v`](https://github.com/advisories/GHSA-w284-33mx-6g9v) (published 2026-07-29, CVSS 3.1 `8.3` High):** `swagger-typescript-api` prior to `13.12.2` passed OpenAPI path keys into EJS templates without escaping `${...}` template literal interpolation, enabling RCE during client generation.
  - *Implication:* AST-based generators (`@hey-api/openapi-ts`) are structurally safer than string-interpolation templates, and OpenAPI schemas fetched from untrusted external URLs should never be compiled blindly in CI.
- **Prototype chain substitution in `@hey-api/openapi-ts < 0.97.3` (`CVE-2026-48819` / `GHSA-hhx9-57xq-r5rw`, published 2026-07-01, CVSS 3.1 Medium):** `@hey-api/openapi-ts`'s `buildClientParams` template permitted prototype chain substitution via an unknown `$<slot>___proto__` key; fixed in `0.97.3` (this repo pins `0.99.0`, already patched).
- **Prototype pollution in OpenAPI docs viewer (`CVE-2024-57083` / `GHSA-9rhg-254w-fh9x`, published 2025-03-28, CVSS 4.0 `8.7` / 3.1 `7.5`):** `redoc <= 2.2.0` had prototype pollution via `Module.mergeObjects`.
- **Silent runtime contract skew under TypeScript type erasure:** Generated TypeScript interfaces disappear at runtime. If a frontend deploys against an older or newer API (e.g., an undeclared `404` payload, renamed JSON key, or skewed container rollout), `tsc` passes while runtime code receives `undefined` or unexpected shapes unless responses are either coupled to the same release/schema or checked with runtime validators (`zod`/`valibot`).
- **Undeclared FastAPI error schemas (`HTTPException` without `responses={...}`):** When a FastAPI route raises `HTTPException(status_code=404, detail=...)` without declaring `responses={404: {"model": ErrorModel}}`, OpenAPI `3.1` omits `404` from the operation's `responses` object, so Hey API omits that status/payload from the generated `error` type.
- **Duplicate `operationId` collision under bare `route.name`:** FastAPI warns only at OpenAPI generation time or emits colliding SDK function names if two routers define functions with the same name (e.g., two `list_items` handlers) when `generate_unique_id_function` returns `route.name` verbatim without tags or uniqueness checks.
- **Stale mtime-cached generated files across tool upgrades:** Task runners that cache codegen outputs solely on schema + config timestamps miss changes when `pnpm-lock.yaml` bumps `@hey-api/openapi-ts`, and `tsc` incremental builds into a non-cleaned `dist/` leave orphaned `.js`/`.d.ts` files when API routes are removed.

### What Changed in the Last 12 Months (Nov 2025 – Nov 2026)

1. **`openapi-fetch` entered maintenance mode (Dec 2025 – Feb 2026):** On `2025-12-29`, the `openapi-typescript` maintainer moved `openapi-fetch`, `openapi-react-query`, and `openapi-metadata` into maintenance mode to focus on core `openapi-typescript` ([Discussion #2559](https://github.com/openapi-ts/openapi-typescript/discussions/2559)), with last releases on `2026-02-11` (`openapi-fetch@0.17.0`, `openapi-typescript@7.13.0`). This strengthens `@hey-api/openapi-ts` as the actively developed TypeScript OpenAPI SDK choice.
2. **OpenAPI `3.2.1` published (Apr 2026) following `3.2.0` (Sep 2025):** Added `$self`, nested tag metadata, and streaming `itemSchema` ([OpenAPI `v3.2.1`](https://spec.openapis.org/oas/latest.html)).
3. **TypeScript `6.0` (Mar 2026) and Go-native `7.0` (Jul 2026):** TypeScript `6.0.3` (`2026-04-16`) became the final JavaScript-API compiler release before `7.0.2` (`2026-07-08`).
4. **`@hey-api/openapi-ts` `0.99.0` (Jun 2026) & security fix `0.97.3` (Jul 2026):** Added Presets API, `plugin.imports`, plugin config merging, and `getBaseUrl()` defaults while staying in `0.x`.
5. **MSW `v3.0.0` (Sep 2026) & `v3.0.7` (Nov 2026):** Dropped CommonJS, required TS `>= 5.9`, and renamed `onUnhandledRequest` to `onUnhandledFrame`.
6. **Codegen injection CVEs (`CVE-2026-54666` Jul 2026, `CVE-2026-108551` Oct 2026):** Highlighted the risk of string-template OpenAPI client generators compared to AST-based codegen.

### PRD Task Row Corrections & Clarifications

- **`api:lint` vs. `contract` drift enforcement:** The PRD `T43` row mentions "`@hey-api/openapi-ts` CI drift detection". In the codebase, `api:lint` detects drift between the FastAPI app and committed `apps/api/openapi.json` ([`blocks/api/mise.toml.jinja`](../../blocks/api/mise.toml.jinja#L34-L39)), whereas `contract` prevents client drift by never committing `packages/client/src/generated/` or `dist/` and regenerating + type-checking (`contract:gen` -> `contract:types`, `web:types`) on every `api` or `contract` change ([`blocks/contract/mise.toml.jinja`](../../blocks/contract/mise.toml.jinja#L6-L18)).
- **Consumers of `contract`:** The PRD row highlights `apps/web`; note that `desktop` also depends on `contract:build` via `desktop:web` ([`blocks/desktop/mise.toml.jinja`](../../blocks/desktop/mise.toml.jinja#L58-L62)) and `desktop-build` triggers on `contract` and `api` path changes ([`blocks/desktop/ci/build.yml.jinja`](../../blocks/desktop/ci/build.yml.jinja#L9)).

### Verified Primary Sources & General References

All initial sources below were accessed and verified directly on `2026-11-24`, with Valibot and `@hey-api/openapi-ts@0.99.0` SDK validator sources verified on `2026-11-30`:

| Source / Spec | Type | URL | Claim / Concept Supported |
| :--- | :--- | :--- | :--- |
| **OpenAPI Specification `v3.2.1`** | Spec | <https://spec.openapis.org/oas/latest.html> | Canonical OAS `3.2.1` spec (`2026-04-16`); `3.2.0` (`2025-09-19`) features via [OAI Releases](https://github.com/OAI/OpenAPI-Specification/releases). |
| **FastAPI: Generating SDKs** | Docs | <https://fastapi.tiangolo.com/advanced/generate-clients/> | `generate_unique_id_function` pattern and Hey API TypeScript SDK generation. |
| **FastAPI: Additional Responses** | Docs | <https://fastapi.tiangolo.com/advanced/additional-responses/> | Declaring `responses={404: {"model": ...}}` so OpenAPI and generated clients type error bodies. |
| **Hey API: Get Started & Output** | Docs | <https://heyapi.dev/docs/openapi/typescript/output> | Generated layout (`client/`, `core/`, `client.gen.ts`, `sdk.gen.ts`, `types.gen.ts`, `index.ts`). |
| **Hey API: Fetch API Client** | Docs | <https://heyapi.dev/docs/openapi/typescript/clients/fetch> | Bundled `@hey-api/client-fetch` architecture and `createClient` configuration. |
| **Hey API: Valibot v1 Plugin** | Docs | <https://heyapi.dev/docs/openapi/typescript/plugins/valibot> | Verified `2026-11-30`: generates `valibot.gen.ts` (`v*` schemas) for requests, responses, and definitions; pairs with SDK `validator` / `transformer`. |
| **Hey API: SDK Validators** | Docs | <https://heyapi.dev/docs/openapi/typescript/plugins/sdk> | Verified `2026-11-30`: `validator: true` wires both `requestValidator` and `responseValidator` (`v.parseAsync`); `validator: { response: "valibot" }` restricts validation to responses. |
| **Hey API: `client-fetch` Source** | Source | <https://raw.githubusercontent.com/hey-api/hey-api/main/packages/openapi-ts/src/plugins/%40hey-api/client-fetch/bundle/client.ts> | Verified `2026-11-30`: `requestValidator` / `responseValidator` run inside `try` block; with default `throwOnError: false`, `ValiError` returns `{ error, request, response }`. |
| **npm: `valibot`** | Registry | <https://registry.npmjs.org/valibot> | Verified `2026-11-30`: `1.5.0` (`2026-09-09T12:58:23.503Z`), `MIT` license, zero runtime dependencies, clears 7-day `minimumReleaseAge`. |
| **Hey API: Zod v4 Plugin** | Docs | <https://heyapi.dev/docs/openapi/typescript/plugins/zod> | Optional `zod` schema generation and `validator: true` SDK runtime checking. |
| **Hey API Issue `#2363`** | Issue | <https://github.com/hey-api/hey-api/issues/2363> | Confirmed open status (`2026-11-24`): generated code does not yet compile under `exactOptionalPropertyTypes: true`. |
| **npm: `@hey-api/openapi-ts`** | Registry | <https://registry.npmjs.org/@hey-api/openapi-ts> | Verified latest `0.99.0` (`2026-06-22`), bundled `@hey-api/*` dependencies, and `0.13.1` standalone `client-fetch` (`2025-06-12`). |
| **MSW `v3.0.0` Release & `listen()` Docs** | Release / Docs | <https://github.com/mswjs/msw/releases/tag/v3.0.0> | Confirmed ESM-only, TS `>= 5.9`, and `onUnhandledRequest` -> `onUnhandledFrame` rename; latest `3.0.7` (`2026-11-18`) via [mswjs.io](https://mswjs.io/docs/api/setup-server/listen). |
| **TypeScript `exactOptionalPropertyTypes`** | Docs | <https://www.typescriptlang.org/tsconfig/exactOptionalPropertyTypes.html> | Semantics of strict optional properties vs. `undefined` assignment. |
| **TypeScript `declarationMap`** | Docs | <https://www.typescriptlang.org/tsconfig/declarationMap.html> | `.d.ts.map` source-map emission for cross-package "Go to Definition" navigation. |
| **`openapi-typescript` Discussion `#2559`** | Maintainer Note | <https://github.com/openapi-ts/openapi-typescript/discussions/2559> | Verified `2025-12-29` maintenance-mode announcement for `openapi-fetch`, `openapi-react-query`, and `openapi-metadata`. |
| **Alternative & Companion Releases** | Registry / Releases | <https://registry.npmjs.org/orval> | Verified latest versions/dates (`2026-11-24`): `orval@8.49.0`, `oazapfts@7.5.0`, `@typespec/compiler@1.18.0`, `@trpc/server@11.31.3`, `@orpc/server@1.16.5`, `@connectrpc/connect@2.3.0`, `vitest@5.1.1`, `typescript@7.0.2`/`6.0.3`, `fastapi@0.165.0`, `oasdiff@v1.39.0`, `vacuum@v0.42.3`, `schemathesis@4.34.2`, `openapi-generator@v7.27.0`. |
| **`CVE-2026-108551` (`openapi-typescript-codegen`)** | Advisory | <https://osv.dev/vulnerability/CVE-2026-108551> | Critical CVSS 4.0 Handlebars code injection through `0.31.0` (`2026-10-10`). |
| **`CVE-2026-54666` (`GHSA-w284-33mx-6g9v`)** | Advisory | <https://github.com/advisories/GHSA-w284-33mx-6g9v> | CVSS `8.3` High EJS template code injection in `swagger-typescript-api < 13.12.2` (`2026-07-29`). |
| **`CVE-2026-48819` (`GHSA-hhx9-57xq-r5rw`)** | Advisory | <https://osv.dev/vulnerability/GHSA-hhx9-57xq-r5rw> | Medium prototype chain substitution in `@hey-api/openapi-ts < 0.97.3` (`2026-07-01`); patched in `0.99.0`. |
| **`CVE-2024-57083` (`GHSA-9rhg-254w-fh9x`)** | Advisory | <https://osv.dev/vulnerability/GHSA-9rhg-254w-fh9x> | Prototype pollution in `redoc <= 2.2.0` (`2025-03-28`). |
| **OSS Repo: `full-stack-fastapi-template`** | Repo Files | <https://github.com/fastapi/full-stack-fastapi-template/blob/master/frontend/openapi-ts.config.ts> | Inspected `openapi-ts.config.ts`, `backend/app/main.py`, `scripts/generate-client.sh`, `frontend/.gitignore`. |
| **OSS Repo: `apache/airflow`** | Repo Files | <https://github.com/apache/airflow/blob/main/.pre-commit-config.yaml> | Inspected `airflow-core/src/airflow/ui/package.json`, `simple/ui/package.json` (`@hey-api/openapi-ts@^0.99.0`), `.pre-commit-config.yaml`. |
| **OSS Repo: `windmill-labs/windmill`** | Repo Files | <https://github.com/windmill-labs/windmill/blob/main/frontend/.gitignore> | Inspected `frontend/package.json` (`openapi-ts`) and gitignored `/src/lib/gen`. |
| **OSS Repo: `immich-app/immich`** | Repo Files | <https://github.com/immich-app/immich/blob/main/mise.toml> | Inspected `mise.toml` (`oazapfts@7.5.0`), `packages/sdk/package.json`, `packages/sdk/src/fetch-client.ts`. |
| **OSS Repo: `PrefectHQ/prefect`** | Repo Files | <https://github.com/PrefectHQ/prefect/blob/main/ui-v2/package.json> | Inspected `ui-v2/package.json` (`openapi-typescript` + `openapi-fetch` + `zod`), `ui-v2/.gitignore`. |
| **OSS Repo: `langgenius/dify`** | Repo Files | <https://github.com/langgenius/dify/blob/main/web/package.json> | Inspected `web/package.json` (`@orpc/openapi-client`, `@orpc/zod`). |

### Unverified Leads

- **`polar-sh/polar` client package layout:** Unauthenticated `api.github.com` directory listing returned HTTP 403 rate-limit and direct guesses of `clients/packages/sdk/package.json` returned HTTP 404 (not used anywhere in the brief; replaced by `PrefectHQ/prefect` and `langgenius/dify` whose files were read directly).
- **`@hey-api/openapi-ts` `CHANGELOG.md` raw URL:** `raw.githubusercontent.com/hey-api/hey-api/main/packages/openapi-ts/CHANGELOG.md` returned empty/unmatched datetime via regex, though `0.99.0` (`2026-06-22`) was verified directly on npm and GitHub release tags.

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts *(Synced `2026-11-30`)*

- `blocks/contract/block.toml` · `blocks/contract/mise.toml.jinja` · `blocks/contract/tools.toml.jinja` · `blocks/contract/ci/{quality,functional}.yml.jinja`
- `blocks/api/{block.toml,mise.toml.jinja,ci/*.yml.jinja}` · `blocks/node/{block.toml,mise.toml.jinja,tools.toml.jinja,ci/quality.yml.jinja}` · `blocks/web/{block.toml,mise.toml.jinja,ci/*.yml.jinja}` · `blocks/desktop/{mise.toml.jinja,ci/build.yml.jinja}`
- `template/.github/workflows/{ci.yml,{% if (dependency_updater | default('renovate')) == 'renovate' %}dependencies.yml{% endif %}}.jinja` · `includes/ci.jinja`
- `template/.config/mise/conf.d/{% if 'contract' in enabled_blocks %}contract.toml{% endif %}.jinja`
- `template/{% if 'contract' in enabled_blocks %}packages{% endif %}/client/{README.md,openapi-ts.config.ts,package.json,tsconfig.json,tsconfig.build.json,vitest.config.ts,src/index.ts,tests/client.test.ts}.jinja`
- `template/{% if enabled_blocks | select('in', ['api', 'desktop']) | list %}apps{% endif %}/{% if 'api' in enabled_blocks %}api{% endif %}/{pyproject.toml,src/{{ package_name }}_api/{__init__,openapi}.py,tests/test_app.py}.jinja`
- `template/{% if 'web' in enabled_blocks %}{{ block_folders['web'] }}{% endif %}/{package.json,tsconfig.json,src/lib/{% if 'contract' in enabled_blocks %}api.ts{% endif %},src/components/TextStats.tsx,tests/{setup,setup.test,TextStats.test}.{ts,tsx},playwright.config.ts,e2e/home.spec.ts}.jinja`
- `template/{% if 'node' in enabled_blocks %}pnpm-workspace.yaml{% endif %}.jinja` · `template/.config/{% if 'node' in enabled_blocks %}{oxlintrc,oxfmtrc}.json{% endif %}.jinja`
- `template/REUSE.toml.jinja` · `template/.gitattributes.jinja` · `template/.config/mise/tasks/repo/gen.jinja` · `template/.config/mise/tasks/template/{% if size != 'general' %}strip{% endif %}.jinja` · `template/.agents/skills/{% if 'api' in enabled_blocks %}api-db{% endif %}/SKILL.md.jinja`
- `docs/guides/polyglot.md` · `docs/concepts/blocks/{api-and-db,node,web}.md` · `tests/integration/test_render_structure.py` (`TestContractBlock`, `test_gitattributes_generated_rules`) · `tests/renders/test_render_verbs.py`

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup (`2026-11-30`) | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Schema ownership & diff visibility** | Single committed OpenAPI schema derived from backend; fail CI on code-to-schema drift. | `apps/api/openapi.json` generated by `api:openapi`, checked by `api:lint` and `TestService.test_schema_is_committed` (`httpx2.AsyncClient`). `T03` added `{{ block_folders['api'] }}/openapi.json linguist-generated=true` in `.gitattributes.jinja` + `test_gitattributes_generated_rules`. | Conflict w/ initial `D2.3: A`: schema diff is collapsed (`linguist-generated=true`) unless overridden. | Collapsing shrinks PR diffs; keeping visible highlights contract breaks in review. |
| **Operation ID naming & collision safety** | Clean `operationId`s (`generate_unique_id_function`) with uniqueness invariant across routers. | `_operation_id` returns `route.name` (`apps/api/src/.../__init__.py.jinja`); tested by `test_operations_are_named_after_their_functions`. | Minor (**G6**): No test checks for duplicate `operationId`s across routes. *(Locked `D2.2: A`)* | Bare `route.name` keeps `health()`; unit assertion prevents silent overrides. |
| **HTTP error schema declarations** | Declare expected 4xx/5xx error bodies via `responses={...}` so generated `error` types match runtime behavior. | `T42` added permanent `GET /ready` (`HTTPException(503)` when DB unavailable) alongside demo `read_analysis` (`HTTPException(404)`), neither with `responses={...}`, while `client.test.ts` tests `404` `{ detail }`. | Minor (**G1**): Generated client omits `503` and `404` `ErrorDetail` types. *(Unlocked confirmation `D2.1a`)* | Placing `ErrorDetail` outside `template:demo` under `db` types both `503` and `404`. |
| **Codegen tool & AST safety** | AST-based OpenAPI-to-TS codegen (`@hey-api/openapi-ts`); avoid string-template generators (`CVE-2026-108551`, `CVE-2026-54666`). | `@hey-api/openapi-ts` `0.99.0` pinned in `pnpm-workspace.yaml.jinja` (`catalogMode: strict`, `catalogPrune: true`, `minimumReleaseAge: 10080` per `T40`). | None (pinned above `0.97.3` fix for `CVE-2026-48819`). | AST pipeline + 7-day npm cooldown + `bullfrog` egress isolation. |
| **Generated code gitignore & cache hygiene** | Track tool upgrades alongside schema edits and wipe stale outputs before rebuilding. | `src/generated/`, `dist/`, and `coverage/` (`T29`) ignored in git, REUSE `override`, and Oxc; `contract:gen` `sources` omits `../../pnpm-lock.yaml`, and `contract:build` does not clean `dist/`. | Minor (**G2**): Lockfile upgrades or deleted endpoints can leave stale outputs. *(Locked `D3.1: A`)* | Tracking `pnpm-lock.yaml` and cleaning `src/generated` + `dist/` keeps builds hermetic. |
| **Strict TS boundary & IDE navigation** | Isolate generated code lacking `exactOptionalPropertyTypes` behind compiled `dist/`, and emit `.d.ts.map` for source navigation. | `packages/client/tsconfig.json.jinja` omits `exactOptionalPropertyTypes` while `apps/web` keeps it `true`; `tsconfig.build.json.jinja` lacks `declarationMap: true`. | Minor (**G3**): Go-to-Definition stops at `.d.ts` instead of `src/*.ts`. *(Locked `D3.2: A`)* | `declarationMap: true` improves DX inside gitignored `dist/` with zero bundle impact. |
| **Breaking-change & schema quality checks** | Semantic OpenAPI breaking-change detection (`oasdiff`) or schema fuzzing (`Schemathesis`). | `api:lint` checks schema equality only; `contract` defines `setup`, `types`, `test-unit`, `cov` (`T29`), `build`; `compat` remains empty. | Intentional (**G4**): Keep `compat` empty and document `oasdiff` opt-in. *(Locked `D1.1: A`)* | Avoids Go binary pin and base-ref CI git edge cases. |
| **Runtime payload validation** | Compile-time types for co-deployed apps, or runtime schemas (`valibot` / `zod`) for skewed deployments. | `openapi-ts.config.ts.jinja` has compile-time plugins only; maintainer chose **`D1.2: B` (Valibot)** + `valibot@1.5.0` MIT (`deps`) in strict `catalog:`. | Planned via **`D1.2: B`** *(Unlocked sub-decisions `D1.2a` scope & `D1.2b` export)*. | Response-only (`{ response: "valibot" }`) protects `apps/web` `200 kB` JS cap; `throwOnError: false` returns `ValiError` in `error`. |
| **4-stage zero-SaaS CI, coverage & render tests** | Staged CI with open-source egress firewall, V8 `diff-cover`, MSW v3 tests, and render regression gates. | `ci.yml.jinja` now runs 4 stages (`quality`, `functional`, `build`, `e2e`) + `docs`, `ubuntu-slim` gates, `bullfrogsec/bullfrog@v0.11.1`, `report_step`, `TEST_CADENCE`, `contract:cov` + `contract-cov` (`T29`); `dependencies.yml` runs self-hosted Renovate (`T14`). Still lacks `TestContractVerbs` in `tests/renders/test_render_verbs.py`. | Minor (**G7**): Missing `TestContractVerbs` (`types`, `test-unit`, `cov`, `build` + schema drift fail). *(Confirmation `D4.4` on `contract-test` CI parity)* | `TestContractVerbs` closes render regression coverage (`D4.1: A`); keeping `dependencies.yml` `ci-ok` automerge aligns `T14` (`D4.2: A`). |
| **Docs & block metadata accuracy** | Accurate block dependency prose and `[[swap]]` metadata. | `T40` already updated `blocks/node/block.toml` L8 (`wasm, web, contract, desktop`); `docs/guides/polyglot.md` L25 still omits `contract` and `desktop`. No `[[swap]]` in `blocks/contract/block.toml`. | Minor (**G8**): `docs/guides/polyglot.md` L25 needs sync. *(Locked `D4.3: A` / `D1.3: A`)* | Aligns polyglot guide with `blocks/node/block.toml` and `blocks/contract/block.toml`. |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

In the settled target design *(incorporating submitted `DECISIONS: T43` alongside live `T01`–`T42` & CI/CD upgrades)*, one unidirectional pipeline derives a committed `apps/api/openapi.json` from async FastAPI routes (`ErrorDetail` typed for `503`/`404` + unique-`operationId` checks) and compiles a gitignored, AST-generated TypeScript SDK into `packages/client/dist/` with Hey API Valibot `1.5.0` validation, lockfile-aware cache invalidation, `.d.ts.map` source navigation, 4-stage zero-SaaS CI (`bullfrog` + `TEST_CADENCE` + `contract:cov`), and `TestContractVerbs` drift regression coverage:

- **Single authoritative code-first schema:** Derive [OpenAPI `v3.2.1`](https://spec.openapis.org/oas/latest.html)-compatible JSON straight from async FastAPI via [`api:openapi`](https://fastapi.tiangolo.com/advanced/generate-clients/), committed and verified by `api:lint`, respecting `T03`'s `.gitattributes` convention (pending `D2.3` confirmation).
- **Complete, collision-safe contract surface:** Keep `_operation_id` returning `route.name`, assert unique `operationId`s in `test_app.py`, and declare `ErrorDetail` via [`responses={...}`](https://fastapi.tiangolo.com/advanced/additional-responses/) (`GET /ready` `503` + `GET /analyses/{analysis_id}` `404`, pending `D2.1a`).
- **AST codegen + cataloged Valibot `1.5.0` runtime safety:** Use [`@hey-api/openapi-ts`](https://heyapi.dev/docs/openapi/typescript/plugins/valibot) (`0.99.0`) + bundled `client-fetch` + `valibot@1.5.0` pinned in strict `pnpm-workspace.yaml` `catalog:` (`dependencies`), with scope (`D1.2a`) and export surface (`D1.2b`) confirmed against `apps/web`'s `200 kB` `size-limit` cap.
- **Strictness firewall, clean builds, and IDE source jump:** Gitignore `src/generated/`, `dist/`, and `coverage/`; compile behind `dist/` (`hey-api#2363`), add `"declarationMap": true`, track `../../pnpm-lock.yaml` in `contract:gen`, and clean `src/generated` + `dist/` before rebuilding.
- **4-stage zero-SaaS verification:** Pair MSW v3 (`onUnhandledFrame: "error"`), `TEST_CADENCE` + `contract:cov` V8 coverage, `bullfrog` egress firewall, `TestContractVerbs` drift failure tests, and live full-stack Playwright E2E, documenting `oasdiff` in `docs/concepts/blocks/contract.md`.

#### 2. Directory & File Structure: Current vs. Ideal

`contract` has `Blk` scope (`size=polyglot`, any `primary`) and pulls in `api` + `node` (`requires = ["api", "node"]`). Optional `db` adds `GET /ready` (`503`), `AnalysisRead`, `/analyses` `404` routes, demo client tests, and Playwright live API E2E; `web` and `desktop` consume `packages/client/dist/`.

**Current Repo Setup (Live `2026-11-30`):**

```text
blocks/
├── contract/{block.toml, tools.toml.jinja}    # T29 added cov + coverage/ ignore; empty [tools]
├── contract/ci/{quality,functional}.yml.jinja # 4-stage bullfrog CI + PR diff-cover + contract-cov
├── contract/mise.toml.jinja                   # T29 TEST_CADENCE + contract:cov; misses pnpm-lock & rm -rf
└── node/block.toml                            # T40 fixed L8 (wasm, web, contract, desktop) [keep]

template/
├── .github/workflows/{ci,dependencies}.yml.jinja # 4-stage pipeline + self-hosted Renovate (T14)
├── .config/mise/conf.d/{% if contract %}contract.toml{% endif %}.jinja
├── .gitattributes.jinja                       # T03 sets openapi.json linguist-generated=true
├── REUSE.toml.jinja                           # override covers generated/ + dist/
├── {% if node %}pnpm-workspace.yaml{% endif %}.jinja # T40 strict catalog (no valibot yet)
├── apps/api/src/*_api/__init__.py.jinja       # T42 GET /ready 503 + demo 404 (neither typed)
├── apps/api/tests/test_app.py.jinja           # async httpx2; schema eq ok, no operationId dup check
└── packages/client/
    ├── openapi-ts.config.ts.jinja             # client-fetch + typescript + sdk only
    ├── package.json.jinja                     # devDependencies only; @vitest/coverage-v8 (T29)
    ├── tsconfig.json.jinja                    # omits exactOptionalPropertyTypes (hey-api#2363)
    ├── tsconfig.build.json.jinja              # declaration + sourceMap (no declarationMap)
    ├── src/index.ts.jinja                     # exports Client, sdk.gen, types.gen
    └── tests/client.test.ts.jinja             # MSW v3; checks 404 detail (no Valibot guard test)

rendered, docs & tests:
├── apps/api/openapi.json                      # committed; collapsed in PRs by .gitattributes
├── packages/client/{src/generated,dist,coverage}/ # gitignored runtime outputs
├── docs/guides/polyglot.md                    # L25 still omits contract, desktop as node triggers
└── tests/renders/test_render_verbs.py         # no TestContractVerbs yet
```

**Ideal Target Setup (Aligned `2026-11-30`):**

```text
blocks/
├── contract/{block.toml, mise.toml.jinja}     [change - G2/D3.1] # track pnpm-lock.yaml; rm -rf gen/dist
├── contract/tools.toml.jinja                  [change - D1.2]    # clarify valibot in pnpm catalog
├── contract/ci/{quality,functional}.yml.jinja [keep/confirm - D4.4] # T29/T41 parity vs trimmed diff-cover
└── node/block.toml                            [keep - T40 done]  # already synced

template/
├── .gitattributes.jinja                       [confirm - D2.3]   # keep T03 linguist-generated or revert
├── {% if node %}pnpm-workspace.yaml{% endif %}.jinja [change - D1.2] # add valibot: 1.5.0 to catalog
├── apps/api/src/*_api/__init__.py.jinja       [change - G1/D2.1a] # ErrorDetail on 503 (/ready) & 404
├── apps/api/tests/test_app.py.jinja           [change - G6/D2.2]  # assert unique operationIds
└── packages/client/
    ├── openapi-ts.config.ts.jinja             [change - D1.2/a]  # add valibot plugin + validator cfg
    ├── package.json.jinja                     [change - D1.2]    # dependencies: {"valibot": "catalog:"}
    ├── tsconfig.build.json.jinja              [change - G3/D3.2] # add "declarationMap": true
    ├── src/index.ts.jinja                     [confirm - D1.2b]  # optionally export valibot.gen
    └── tests/client.test.ts.jinja             [change - G1/D1.2] # verify typed 404 + ValiError path

rendered, docs & tests:
├── docs/guides/polyglot.md                    [change - G8/D4.3] # list wasm, web, contract, desktop
├── docs/concepts/blocks/contract.md           [Stage D]          # newcomer-friendly general concept doc
└── tests/renders/test_render_verbs.py         [change - G7/D4.1] # add TestContractVerbs + drift fail test
```

#### 3. Architecture & Execution Flows: Current vs. Ideal

**Flow 1 — Local Codegen & Build Loop (As-Is vs. Ideal):**

Current (As-Is):

```mermaid
flowchart LR
    routes["FastAPI routes without ErrorDetail or operationId guard"] --> schemaCmd["mise run api:openapi"]
    schemaCmd --> openapi["Committed apps/api/openapi.json"]
    openapi --> genCmd["contract:gen skips pnpm-lock.yaml"]
    genCmd --> genSrc["Gitignored packages/client/src/generated compile-time only"]
    genSrc --> buildCmd["contract:build uncleaned dist without declarationMap"]
    buildCmd --> distOut["Gitignored packages/client/dist"]
    distOut --> consumers["apps/web and apps/desktop consumers"]
```

Ideal (Target):

```mermaid
flowchart LR
    routes["FastAPI routes with ErrorDetail and unique operationId check"] --> schemaCmd["mise run api:openapi"]
    schemaCmd --> openapi["Committed apps/api/openapi.json"]
    openapi --> genCmd["contract:gen tracks schema config and pnpm-lock.yaml"]
    lockfile["pnpm-lock.yaml strict catalog with valibot 1.5.0"] --> genCmd
    genCmd --> genSrc["Gitignored clean packages/client/src/generated with valibot.gen"]
    genSrc --> buildCmd["contract:build cleans dist and emits declarationMap"]
    buildCmd --> distOut["Gitignored packages/client/dist with .d.ts.map"]
    distOut --> consumers["apps/web and apps/desktop strict types plus runtime validation"]
```

**Flow 2 — 4-Stage Zero-SaaS CI & Verification Loop (As-Is vs. Ideal):**

Current (As-Is):

```mermaid
flowchart LR
    changes["changes job paths-filter contract or api or node"] --> qGate["Stage 1 quality: bullfrog api:lint node:lint contract:types web:types"]
    qGate --> fGate["Stage 2 functional: TEST_CADENCE contract:test-unit diff-cover and contract:cov"]
    fGate --> bGate["Stage 3 build: web:build size-limit and desktop:build"]
    bGate --> eGate["Stage 4 e2e: Playwright live API and static lhci"]
    eGate --> missing["Gap: no TestContractVerbs render test for contract"]
```

Ideal (Target):

```mermaid
flowchart LR
    changes["changes job paths-filter contract or api or node"] --> qGate["Stage 1 quality: bullfrog api:lint node:lint contract:types web:types"]
    qGate --> fGate["Stage 2 functional: TEST_CADENCE contract:test-unit diff-cover and contract:cov"]
    fGate --> bGate["Stage 3 build: web:build size-limit with valibot within 200 kB"]
    bGate --> eGate["Stage 4 e2e: Playwright live API and static lhci"]
    qGate --> renderGate["Generator tests: TestContractVerbs proves drift fails contract:types"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Ideal Action | Gap / Decision |
| :--- | :--- | :--- | :--- | :--- |
| `blocks/contract/block.toml` | `Generator-only` (`blocks/contract/`) | Declares `requires`, `uses`, `verbs` (`setup`, `types`, `test-unit`, `cov`, `build`), `ignore` | Keep (`compat` remains empty per `D1.1: A`) | `D1.1: A` |
| `blocks/contract/mise.toml.jinja` | `Block-fragment` -> `Template-managed` (`mise.toml`, **protected**) | Flow 1 (`contract:gen`, `setup`, `types`, `test-unit`, `cov`, `build`) | Add `"../../pnpm-lock.yaml"` to `sources`; clean `src/generated` & `dist/` before running | `G2` (`D3.1: A`) |
| `blocks/contract/tools.toml.jinja` -> `.config/mise/conf.d/contract.toml` | `Block-fragment` -> `Seed-once` (`_skip_if_exists`) | Tool pins comment for `contract` | Update comment to mention Hey API, Valibot, and TypeScript in `pnpm` catalog | `D1.2: B` |
| `blocks/contract/ci/{quality,functional}.yml.jinja` | `Block-fragment` -> `Template-managed` (`.github/workflows/ci.yml`, **protected**) | Flow 2 (`contract-types`, `contract-test` w/ PR `diff-cover`, `contract-cov` via `bullfrog`) | Confirm keeping exact `T29`/`T41` parity with `web` or trimming inline script | `D4.4` |
| `template/{% if 'node' %}pnpm-workspace.yaml{% endif %}.jinja` | `Template-managed` (`T40` strict catalog) | Flow 1 & Flow 2 (`catalogMode: strict`, `minimumReleaseAge: 10080`) | Add `valibot: 1.5.0` inside `{% if 'contract' in enabled_blocks %}` catalog | `D1.2: B` |
| `template/.../packages/client/package.json.jinja` | `Template-managed` (`template/` -> `copier`) | Flow 1 (`dependencies` + `devDependencies` + `workspace:*` consumer link) | Add `"dependencies": {"valibot": "catalog:"}` | `D1.2: B` |
| `template/.../packages/client/openapi-ts.config.ts.jinja` | `Template-managed` (`template/` -> `copier`) | Flow 1 (`contract:gen` reads `../../apps/api/openapi.json`) | Add `"valibot"` plugin + confirm SDK `validator` scope (`response` vs `true`) | `D1.2: B`, `D1.2a` |
| `template/.../packages/client/src/index.ts.jinja` | `Template-managed` (`template/` -> `copier`) | Flow 1 (`createApiClient` + generated exports) | Confirm whether to `export * from "./generated/valibot.gen"` | `D1.2b` |
| `template/.../packages/client/tsconfig.json.jinja` | `Template-managed` (`template/` -> `copier`) | Flow 1 (`contract:types` strict check without `exactOptionalPropertyTypes`) | Keep (`hey-api#2363` open) | `S4` |
| `template/.../packages/client/tsconfig.build.json.jinja` | `Template-managed` (`template/` -> `copier`) | Flow 1 (`contract:build` compiles `src/` -> `dist/`) | Add `"declarationMap": true` | `G3` (`D3.2: A`) |
| `template/.../packages/client/tests/client.test.ts.jinja` | `Template-managed` (`template/` -> `copier`) | Flow 2 (`contract:test-unit` via Vitest + MSW `v3.0.5`) | Assert typed `404` `ErrorDetail` + Valibot validation failure behavior | `G1`, `D1.2: B` |
| `template/.../apps/api/src/*_api/__init__.py.jinja` | `Template-managed` (`template/` -> `copier`) | Flow 1 (`_operation_id`, `Health`, `ErrorDetail`, `GET /ready`, demo routes) | Confirm placing `ErrorDetail` outside demo under `db` for `503` `/ready` + `404` `read_analysis` | `G1`, `D2.1a` |
| `template/.../apps/api/tests/test_app.py.jinja` | `Template-managed` (`template/` -> `copier`) | Flow 2 (`api:test-unit` schema equality + uniqueness) | Assert all `operationId` values in `schema_json()` are unique | `G6` (`D2.2: A`) |
| `template/.gitattributes.jinja` & `tests/integration/test_render_structure.py` | `Template-managed` / `Generator-only` (`T03`) | Flow 1 & PR diff rendering | Confirm keeping `T03` `openapi.json linguist-generated=true` vs overriding it | `D2.3` |
| `template/.config/mise/tasks/repo/gen.jinja` | `Template-managed` -> `Derived` (`mise run gen`) | Flow 2 (`dependencies.yml` / `.github/renovate.json5`, `filters.yml`, `.gitignore`) | Keep `ci-ok`-gated `devDependencies` automerge (`T14` aligned) | `D4.2: A` |
| `blocks/node/block.toml` & `docs/guides/polyglot.md` | `Generator-only` | Block metadata & user guide | `blocks/node/block.toml` L8 done by `T40`; update `docs/guides/polyglot.md` L25 | `G8` (`D4.3: A`) |
| `tests/renders/test_render_verbs.py` | `Generator-only` | Generator CI (`TestContractVerbs`) | Add `TestContractVerbs` (`types`, `test-unit`, `cov`, `build` + drift fail) | `G7` (`D4.1: A`) |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Submitted Decisions (`DECISIONS: T43`):**
  - Locked picks ready to execute after the 5 confirmations: `D1.1: A` *(keep `compat` empty)*, `D1.2: B` *(enable Hey API Valibot `1.5.0`)*, `D1.3: A` *(no `[[swap]]`)*, `D2.1: A` *(typed `ErrorDetail`)*, `D2.2: A` *(unique-`operationId` assertion)*, `D3.1: A` *(track `pnpm-lock.yaml` + clean `src/generated` & `dist/`)*, `D3.2: A` *(`declarationMap: true`)*, `D4.1: A` *(`TestContractVerbs`)*, `D4.2: A` *(keep `ci-ok` automerge)*, `D4.3: A` *(fix `docs/guides/polyglot.md`; `blocks/node/block.toml` already done by `T40`)*.
- **5 Confirmation Points Before Stage C/D Starts:**
  1. **`D2.3` (`T03` Conflict):** `T03` already added `{{ block_folders['api'] }}/openapi.json linguist-generated=true` in `template/.gitattributes.jinja` + `test_gitattributes_generated_rules`. Keep `T03` as-is (Recommended) or override `T03`?
  2. **`D1.2a` (Valibot Scope):** Configure `@hey-api/sdk` with `validator: { response: "valibot" }` (Recommended: server responses validated, FastAPI stays sole request validator, lighter bundle) or `validator: true` (both request and response validated)?
  3. **`D1.2b` (Schema Export):** Re-export `export * from "./generated/valibot.gen";` from `packages/client/src/index.ts.jinja` (Recommended: lets `apps/web` reuse `v*` form schemas; tree-shaken by `sideEffects: false`) or keep `valibot.gen.ts` internal to `sdk.gen.ts`?
  4. **`D2.1a` (`T42` Alignment on `ErrorDetail`):** Define `ErrorDetail(BaseModel)` outside `template:demo` (under `{% if 'db' in enabled_blocks %}` beside `Health`) so BOTH `T42`'s permanent `GET /ready` (`503`) AND demo `GET /analyses/{analysis_id}` (`404`) are typed (Recommended), vs. demo-only `404` on `read_analysis`?
  5. **`D4.4` (CI Cleanliness vs. `web` Parity):** Keep `blocks/contract/ci/{quality,functional}.yml.jinja` aligned verbatim with `blocks/web/ci/{quality,functional}.yml.jinja` (`T29`/`T41` parity) (Recommended), or simplify/trim the 28-line inline PR `diff-cover` script in `blocks/contract/ci/functional.yml.jinja`?
- **Stage D Concept Doc Framing Directive:**
  - `docs/concepts/blocks/contract.md` must teach newcomers the **general OpenAPI-contract / Hey API SDK architecture and design rationale** (modeled cleanly after `docs/concepts/blocks/{api-and-db,node,web}.md` so teams can adopt it externally or expand it internally) rather than centering on gap-analysis tweaks.

### Decision Space Index (Interactive Companion: `.renders/decision-43-contract.html`)

- **Settled Defaults (`S1`–`S6`):** `S1` code-first schema (`FastAPI -> openapi.json`); `S2` AST `@hey-api/openapi-ts` (`0.99.0`); `S3` gitignored `src/generated/`, `dist/`, `coverage/` + REUSE override; `S4` compiled `dist/` `exactOptionalPropertyTypes` firewall; `S5` MSW v3 + live Playwright E2E + `TEST_CADENCE`; `S6` Bash 3.2 + 4-tier ownership.
- **Pre-Loaded Submitted Picks (`10`):** `D1.1: A`, `D1.2: B`, `D1.3: A`, `D2.1: A`, `D2.2: A`, `D3.1: A`, `D3.2: A`, `D4.1: A`, `D4.2: A`, `D4.3: A`.
- **Open Confirmation Cards (`5`):** `D1.2a` *(Valibot scope)*, `D1.2b` *(Valibot export)*, `D2.1a` *(`ErrorDetail` on `GET /ready` `503` + `404`)*, `D2.3` *(`T03` `.gitattributes` conflict)*, `D4.4` *(`contract-test` CI parity vs. inline script cleanup)*.

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!NOTE]
> All 15 reconciliation decisions (`D1.1`–`D4.4`, `SETTLED_OVERRIDES: none`) were approved on `2026-11-30`; Stage C template updates and Stage D concept documentation are complete.

### Disposition per Gap

| Gap | Proposed Path Forward | Disposition | Rationale |
| :--- | :--- | :--- | :--- |
| **G1 — Undeclared HTTP error schemas (`503` `/ready`, `404` `/analyses/{id}`)** *(Flow 1, `D2.1: A`, `D2.1a: A`)* | Add `ErrorDetail(BaseModel)` and typed `responses={...}` in `apps/api/src/{{ package_name }}_api/__init__.py.jinja` and assert typed `404` `error` in `packages/client/tests/client.test.ts.jinja`. | `Adopt (Change System)` | `T42` added permanent `GET /ready` (`503`); placing `ErrorDetail` under `{% if 'db' in enabled_blocks %}` fixes both `503` and `404` and survives `template:strip`. |
| **G2 — Stale `contract:gen` mtime cache & uncleaned `dist/`** *(Flow 1, `D3.1: A`)* | Add `"../../pnpm-lock.yaml"` to `contract:gen` `sources` in `blocks/contract/mise.toml.jinja` L15, and clean `src/generated` / `dist` before regeneration and `tsc --project tsconfig.build.json`. | `Adopt (Change System)` | Prevents stale generated code after `@hey-api/openapi-ts` or `valibot` lockfile upgrades and deleted routes. |
| **G3 — Missing `declarationMap: true` in `tsconfig.build.json`** *(Flow 1, `D3.2: A`)* | Add `"declarationMap": true` to `template/{% if 'contract' in enabled_blocks %}packages{% endif %}/client/tsconfig.build.json.jinja`. | `Adopt (Change System)` | Lets IDE "Go to Definition" from `apps/web` jump straight to `packages/client/src/*.ts` with zero bundle cost. |
| **G4 — OpenAPI breaking-change detection (`oasdiff`)** *(Flow 2, `D1.1: A`)* | Keep `compat` empty (`blocks/contract/block.toml`) and document `oasdiff` as an optional extension in `docs/concepts/blocks/contract.md`. | `Keep (Document Rationale)` | Locked by `D1.1: A`; avoids extra Go binary pin and base-ref CI git edge cases. |
| **G5 — Runtime payload validation via Hey API Valibot** *(Flow 1, `D1.2: B`, `D1.2a: B`, `D1.2b: A`)* | Add `valibot: 1.5.0` (`MIT`, `0` deps) to `pnpm-workspace.yaml.jinja` `catalog:` and `"dependencies"` of `packages/client/package.json.jinja`, enable `"valibot"` plugin + `validator: true` in `openapi-ts.config.ts.jinja`, re-export `./generated/valibot.gen`, and verify `apps/web` stays well below `200 kB` `size-limit`. | `Adopt (Change System)` | Maintainer selected `D1.2: B`, `D1.2a: B`, `D1.2b: A` to catch runtime API/client contract skew in both directions with tree-shakeable Valibot v1 schemas. |
| **G6 — Bare `route.name` `operationId` collision guard** *(Flow 1 & Flow 2, `D2.2: A`)* | Keep `_operation_id` returning `route.name`, and add a uniqueness assertion over `schema_json()` in `apps/api/tests/test_app.py.jinja`. | `Adopt (Change System)` | Locked by `D2.2: A`; keeps `health()` ergonomics while catching collisions in `api:test-unit`. |
| **G7 — Missing `TestContractVerbs` render test** *(Flow 2, `D4.1: A`, `D4.4: A`)* | Add `TestContractVerbs` in `tests/renders/test_render_verbs.py` covering `contract:types`, `contract:test-unit`, `contract:cov`, `contract:build`, plus breaking `openapi.json` drift regression; keep `contract-test`/`contract-cov` parity with `web`. | `Adopt (Change System)` | Closes render regression coverage across `contract` verbs including `T29`'s `contract:cov` and proves drift fails `contract:types`. |
| **G8 — Internal `node` docs, `openapi.json` diff rule, automerge & swap** *(Flow 1 & Flow 2, `D1.3: A`, `D2.3: A`, `D4.2: A`, `D4.3: A`)* | Update `docs/guides/polyglot.md` L25 (`blocks/node/block.toml` L8 already fixed by `T40`), keep `T03`'s `linguist-generated=true` + `dist/` strictness isolation (`hey-api#2363`), no `[[swap]]`, and `dependencies.yml` `ci-ok` automerge. | `Adopt / Keep` | Resolves doc mismatch with `T40` while preserving `T03` `.gitattributes` and `T14` automerge rules. |

### Planned Stage C System Changes

- [x] `template/{% if 'node' in enabled_blocks %}pnpm-workspace.yaml{% endif %}.jinja`: added `valibot: 1.5.0` to `catalog:` under `{% if 'contract' in enabled_blocks %}` (`D1.2: B`, `T40` `catalogMode: strict`).
- [x] `template/{% if 'contract' in enabled_blocks %}packages{% endif %}/client/package.json.jinja`: added `"dependencies": {"valibot": "catalog:"}` (`D1.2: B`).
- [x] `template/{% if 'contract' in enabled_blocks %}packages{% endif %}/client/openapi-ts.config.ts.jinja`: added `"valibot"` plugin and `{ name: "@hey-api/sdk", validator: true }` (`D1.2: B`, `D1.2a: B`).
- [x] `template/{% if 'contract' in enabled_blocks %}packages{% endif %}/client/src/index.ts.jinja`: added `export * from "./generated/valibot.gen";` (`D1.2b: A`).
- [x] `template/{% if 'contract' in enabled_blocks %}packages{% endif %}/client/README.md.jinja` and `blocks/contract/tools.toml.jinja`: updated docs and catalog comments for Valibot and `contract:cov`.
- [x] `template/{% if enabled_blocks | select('in', ['api', 'desktop']) | list %}apps{% endif %}/{% if 'api' in enabled_blocks %}api{% endif %}/src/{{ package_name }}_api/__init__.py.jinja`: added `ErrorDetail(BaseModel)` (under `db`, exported in `__all__`) and `responses={503: ...}` / `responses={404: ...}` (`G1`, `D2.1: A`, `D2.1a: A`).
- [x] `template/{% if 'contract' in enabled_blocks %}packages{% endif %}/client/tests/client.test.ts.jinja`: added `data?.status` check, malformed-response Valibot rejection test, and invalid request (`top: -1`) rejection test (`G1`, `D1.2: B`, Flow 2).
- [x] `blocks/contract/mise.toml.jinja`: added `"../../pnpm-lock.yaml"` to `contract:gen` `sources`, `"src/generated/valibot.gen.ts"` to `outputs`, `rm -rf src/generated` before `openapi-ts`, and `rm -rf dist` before `tsc --project tsconfig.build.json` (`G2`, `D3.1: A`, Flow 1).
- [x] `template/{% if 'contract' in enabled_blocks %}packages{% endif %}/client/tsconfig.build.json.jinja`: added `"declarationMap": true` (`G3`, `D3.2: A`, Flow 1).
- [x] `template/{% if enabled_blocks | select('in', ['api', 'desktop']) | list %}apps{% endif %}/{% if 'api' in enabled_blocks %}api{% endif %}/tests/test_app.py.jinja`: added unique-`operationId` assertion in `TestService.test_schema_is_committed` (`G6`, `D2.2: A`, Flow 2).
- [x] Kept `T03`'s `{{ block_folders['api'] }}/openapi.json linguist-generated=true` in `template/.gitattributes.jinja` (`D2.3: A`) and `blocks/contract/ci/{quality,functional}.yml.jinja` parity with `web` (`D4.4: A`).
- [x] `tests/integration/test_render_structure.py` (`TestContractBlock`) and `tests/renders/test_render_verbs.py` (`TestContractVerbs`): added structural assertions plus `contract:types`, `contract:test-unit`, `contract:cov`, `contract:build`, and breaking `openapi.json` drift regression checks (`G7`, `D4.1: A`, Flow 2).
- [x] `docs/guides/polyglot.md` L25: updated `node` triggers to `wasm`, `web`, `contract` or `desktop` (`G8`, `D4.3: A`).
- [x] Propagated via `mise run self`, `mise run gen`, and `mise run snapshots` (`general`, `minimal`, `polyglot`, `python`) and verified via `mise run self --check`, `mise run python:test-int`, `mise run python:test-unit`, `mise run python:types`, and `TestContractVerbs`.

### Open Questions for Maintainer Review *(Resolved `2026-11-30`)*

1. **`D2.3` (`D2.3: A`):** Keep `T03`'s `{{ block_folders['api'] }}/openapi.json linguist-generated=true` in `template/.gitattributes.jinja` + FastAPI native key order.
2. **`D1.2a` (`D1.2a: B`):** Configure `@hey-api/sdk` with `validator: true` to validate both outgoing request params/bodies and incoming responses.
3. **`D1.2b` (`D1.2b: A`):** Re-export `export * from "./generated/valibot.gen";` from `packages/client/src/index.ts.jinja`.
4. **`D2.1a` (`D2.1a: A`):** Place `ErrorDetail(BaseModel)` outside `template:demo` under `{% if 'db' in enabled_blocks %}` and declare `responses={503: ...}` on `GET /ready` and `responses={404: ...}` on `GET /analyses/{analysis_id}`.
5. **`D4.4` (`D4.4: A`):** Keep `blocks/contract/ci/{quality,functional}.yml.jinja` aligned verbatim with `blocks/web/ci/{quality,functional}.yml.jinja`.

### Sign-Off Record

- **Decision Status:** `Approved`
- **Approved By:** Maintainer
- **Date:** `2026-11-30`
- **Notes:** Finalized picks: `D1.1: A`, `D1.2: B`, `D1.2a: B`, `D1.2b: A`, `D1.3: A`, `D2.1: A`, `D2.1a: A`, `D2.2: A`, `D2.3: A`, `D3.1: A`, `D3.2: A`, `D4.1: A`, `D4.2: A`, `D4.3: A`, `D4.4: A`; `SETTLED_OVERRIDES: none`. Maintainer directed Stage D essay to frame the general approach and rationale for newcomers rather than indexing on gap-analysis mechanics.

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:**
  - Templates & blocks: `template/{% if 'node' in enabled_blocks %}pnpm-workspace.yaml{% endif %}.jinja`, `template/{% if 'contract' in enabled_blocks %}packages{% endif %}/client/{package.json,openapi-ts.config.ts,src/index.ts,tsconfig.build.json,README.md,tests/client.test.ts}.jinja`, `blocks/contract/{mise,tools}.toml.jinja`, `template/{% if enabled_blocks | select('in', ['api', 'desktop']) | list %}apps{% endif %}/{% if 'api' in enabled_blocks %}api{% endif %}/{src/{{ package_name }}_api/__init__.py,tests/test_app.py}.jinja`.
  - Docs & tests: `docs/guides/polyglot.md`, `tests/integration/test_render_structure.py`, `tests/renders/test_render_verbs.py`, `tests/snapshots/{general,minimal,polyglot,python}/**`.
- **Checks Run:**
  - `mise run self && mise run gen && mise run snapshots` -> exit `0`
  - `mise run self --check` -> exit `0` (`self-hosted files are current`)
  - `mise run python:test-int` -> `16710 passed, 3185 skipped` (exit `0`)
  - `mise run python:test-unit` -> `256 passed` (exit `0`); `mise run python:types` -> `All checks passed!`; `uv run ruff check` & `uv run ruff format --check` on modified test files -> passed.
  - `pytest tests/renders/test_render_verbs.py -n 0 -k "polyglot and (TestContractVerbs or TestApiVerbs)" -v` -> `9 passed` (`TestApiVerbs` 4/4 + `TestContractVerbs` 5/5 incl. `test_types_catches_breaking_schema_drift`).
  - Polyglot `web:build` verified in `task-523` (`size-limit`: `160.07 kB / 200 kB` brotlied JS) alongside `web:types`, `web:test-unit`, `web:docs`, and all 4 Chromium Playwright live-API E2E tests. *(Unrelated environment/pre-existing notes: `TestTemplateStrip[polyglot]` failed in `python-ext:stubs` attempting live HTTPS to `pypi.org` behind the active `southwestwifi.com` captive portal; Firefox/WebKit timeouts occurred under 16-worker parallel saturation.)*

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/blocks/contract.md` (155 lines, authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile; newcomer-focused architecture & trade-off essay)
- **Shared File Updates:** `zensical.toml` (`"concepts/blocks/contract.md"` nav entry), `docs/concepts/index.md` (`contract` block summary entry), `.config/vale/styles/config/vocabularies/Project/accept.txt` (`Valibot`), `docs/guides/polyglot.md` (node trigger fix), [`plans/docs-deep-dives-prd.md`](../docs-deep-dives-prd.md) (`T43` marked `Done`).
- **Verification Results:**
  - [x] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (no `!!!`, `===`, `# (N)!`, duplicate links, or Mermaid `<br/>`)
  - [x] `vale`, `rumdl check`, `typos`, `lychee --offline`, `reuse lint-file`, and `tombi format --check zensical.toml` passed with `0` errors on all T43 files
  - [x] `mise run self --check` passed (`self-hosted files are current`)
  - [x] Note on `mise run docs:build --strict`: rendered `site/concepts/blocks/contract/index.md`, then failed on a pre-existing unrelated docstring Jinja snippet in `extensions/fmt.py:14` (`No filter named 'job_ids'`) plus captive-portal network timeouts for external fonts/assets.

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
