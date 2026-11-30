<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T43` — The `contract` Block: OpenAPI & Hey API SDK

- **Task ID:** `T43` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/blocks/contract.md`
- **Priority / Scope:** `P4` · `Blk` *(rendered when `contract` is enabled; depends on `api` and `node`)*
- **Current Stage:** `Reconcile` *(Stages A and B complete; awaiting maintainer sign-off before Stage C/D)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** Pending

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

#### Current State of Repository Tooling (Verified `2026-11-24`)

| Tool | Repo Pin | Latest Verified (`2026-11-24`) | Release Date | Deprecations / Status Notes |
| :--- | :--- | :--- | :--- | :--- |
| **`@hey-api/openapi-ts`** | `0.99.0` | `0.99.0` | `2026-06-22` | Pre-`1.0` (`0.x`); `0.99.0` added Presets API, `plugin.imports`, plugin config merging, and `getBaseUrl()` defaults. Supersedes standalone `@hey-api/client-fetch` (`0.13.1`, `2025-06-12`). |
| **`msw`** | `3.0.5` | `3.0.7` | `2026-11-18` | `3.0.0` (`2026-09-28`) renamed `onUnhandledRequest` -> `onUnhandledFrame`, dropped CJS, requires TS `>= 5.9`. Repo already uses `onUnhandledFrame`. |
| **`vitest`** | `5.1.0` | `5.1.1` | `2026-11-18` | `5.1.0` (`2026-11-02`) added `--since-last-run` and `vi.when`; active. |
| **`typescript`** | `6.0.3` | `7.0.2` (`6.0.3` pinned) | `2026-07-08` (`6.0.3`: `2026-04-16`) | `6.0.x` is the final JS-API compiler line before Go-native `7.0`; `pnpm-workspace.yaml` intentionally pins `6.0.3` for `typedoc` and `@astrojs/check` compatibility. |
| **`fastapi`** | `>=0.165,<1` | `0.165.0` | `2026-11-18` | Active; `0.165.0` added configurable request body/form limits. |
| **`oxlint` / `oxfmt`** | `1.93.0` / `0.78.0` | *(checked in `T40`)* | — | Active; configured to ignore `packages/client/src/generated/**`. |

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

All sources below were accessed and verified directly on `2026-11-24`:

| Source / Spec | Type | URL | Claim / Concept Supported |
| :--- | :--- | :--- | :--- |
| **OpenAPI Specification `v3.2.1`** | Spec | <https://spec.openapis.org/oas/latest.html> | Canonical OAS `3.2.1` spec (`2026-04-16`); `3.2.0` (`2025-09-19`) features via [OAI Releases](https://github.com/OAI/OpenAPI-Specification/releases). |
| **FastAPI: Generating SDKs** | Docs | <https://fastapi.tiangolo.com/advanced/generate-clients/> | `generate_unique_id_function` pattern and Hey API TypeScript SDK generation. |
| **FastAPI: Additional Responses** | Docs | <https://fastapi.tiangolo.com/advanced/additional-responses/> | Declaring `responses={404: {"model": ...}}` so OpenAPI and generated clients type error bodies. |
| **Hey API: Get Started & Output** | Docs | <https://heyapi.dev/docs/openapi/typescript/output> | Generated layout (`client/`, `core/`, `client.gen.ts`, `sdk.gen.ts`, `types.gen.ts`, `index.ts`). |
| **Hey API: Fetch API Client** | Docs | <https://heyapi.dev/docs/openapi/typescript/clients/fetch> | Bundled `@hey-api/client-fetch` architecture and `createClient` configuration. |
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

### Audited Repository Artifacts

- `blocks/contract/block.toml`
- `blocks/contract/mise.toml.jinja`
- `blocks/contract/tools.toml.jinja`
- `blocks/contract/ci/quality.yml.jinja`
- `blocks/contract/ci/functional.yml.jinja`
- `blocks/api/block.toml` · `blocks/api/mise.toml.jinja` · `blocks/api/ci/quality.yml.jinja`
- `blocks/node/block.toml` · `blocks/node/mise.toml.jinja` · `blocks/node/tools.toml.jinja` · `blocks/node/ci/quality.yml.jinja`
- `blocks/web/block.toml` · `blocks/web/mise.toml.jinja` · `blocks/web/ci/quality.yml.jinja` · `blocks/web/ci/functional.yml.jinja` · `blocks/web/ci/build.yml.jinja`
- `blocks/desktop/mise.toml.jinja` · `blocks/desktop/ci/build.yml.jinja`
- `template/.config/mise/conf.d/{% if 'contract' in enabled_blocks %}contract.toml{% endif %}.jinja`
- `template/{% if 'contract' in enabled_blocks %}packages{% endif %}/client/README.md.jinja`
- `template/{% if 'contract' in enabled_blocks %}packages{% endif %}/client/openapi-ts.config.ts.jinja`
- `template/{% if 'contract' in enabled_blocks %}packages{% endif %}/client/package.json.jinja`
- `template/{% if 'contract' in enabled_blocks %}packages{% endif %}/client/tsconfig.json.jinja`
- `template/{% if 'contract' in enabled_blocks %}packages{% endif %}/client/tsconfig.build.json.jinja`
- `template/{% if 'contract' in enabled_blocks %}packages{% endif %}/client/vitest.config.ts.jinja`
- `template/{% if 'contract' in enabled_blocks %}packages{% endif %}/client/src/index.ts.jinja`
- `template/{% if 'contract' in enabled_blocks %}packages{% endif %}/client/tests/client.test.ts.jinja`
- `template/{% if enabled_blocks | select('in', ['api', 'desktop']) | list %}apps{% endif %}/{% if 'api' in enabled_blocks %}api{% endif %}/pyproject.toml.jinja`
- `template/{% if enabled_blocks | select('in', ['api', 'desktop']) | list %}apps{% endif %}/{% if 'api' in enabled_blocks %}api{% endif %}/src/{{ package_name }}_api/__init__.py.jinja`
- `template/{% if enabled_blocks | select('in', ['api', 'desktop']) | list %}apps{% endif %}/{% if 'api' in enabled_blocks %}api{% endif %}/src/{{ package_name }}_api/openapi.py.jinja`
- `template/{% if enabled_blocks | select('in', ['api', 'desktop']) | list %}apps{% endif %}/{% if 'api' in enabled_blocks %}api{% endif %}/tests/test_app.py.jinja`
- `template/{% if 'web' in enabled_blocks %}{{ block_folders['web'] }}{% endif %}/package.json.jinja`
- `template/{% if 'web' in enabled_blocks %}{{ block_folders['web'] }}{% endif %}/tsconfig.json.jinja`
- `template/{% if 'web' in enabled_blocks %}{{ block_folders['web'] }}{% endif %}/src/lib/{% if 'contract' in enabled_blocks %}api.ts{% endif %}.jinja`
- `template/{% if 'web' in enabled_blocks %}{{ block_folders['web'] }}{% endif %}/src/components/TextStats.tsx.jinja`
- `template/{% if 'web' in enabled_blocks %}{{ block_folders['web'] }}{% endif %}/tests/{setup.ts,setup.test.ts,TextStats.test.tsx}.jinja`
- `template/{% if 'web' in enabled_blocks %}{{ block_folders['web'] }}{% endif %}/playwright.config.ts.jinja`
- `template/{% if 'web' in enabled_blocks %}{{ block_folders['web'] }}{% endif %}/e2e/home.spec.ts.jinja`
- `template/{% if 'node' in enabled_blocks %}pnpm-workspace.yaml{% endif %}.jinja`
- `template/.config/{% if 'node' in enabled_blocks %}oxlintrc.json{% endif %}.jinja` · `template/.config/{% if 'node' in enabled_blocks %}oxfmtrc.json{% endif %}.jinja`
- `template/REUSE.toml.jinja` · `template/.gitattributes.jinja` · `template/.config/mise/tasks/repo/gen.jinja` *(generates `.github/renovate.json5`, `.github/filters.yml`, `.gitignore`, `CODEOWNERS`, `labeler.yml`)*
- `template/.mise/tasks/template/{% if size != 'general' %}strip{% endif %}.jinja` · `template/.mise/tasks/{% if 'docs' in enabled_blocks %}docs{% endif %}/gen.jinja` · `template/.agents/skills/{% if 'api' in enabled_blocks %}api-db{% endif %}/SKILL.md.jinja`
- `copier.yml` · `extensions/blocks.py` · `src/template_tools/matrix.py` · `examples/polyglot/answers.yml` · `docs/guides/polyglot.md`
- `tests/integration/test_render_structure.py` (`TestContractBlock` L1803) · `tests/renders/test_render_verbs.py` · `tests/snapshots/polyglot/packages/client/*`

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Schema ownership & drift check** | Single committed OpenAPI schema derived from backend, fail CI on code-to-schema drift. | `apps/api/openapi.json` is generated by `api:openapi` (`apps/api/src/.../openapi.py.jinja` L19–L30), committed, and checked by `api:lint` (`blocks/api/mise.toml.jinja` L34–L39) and `TestService.test_schema_is_committed` (`apps/api/tests/test_app.py.jinja` L70–L75). | None | Keeps `openapi.json` visible in PR diffs while guaranteeing schema matches FastAPI. |
| **Operation ID naming & collision safety** | Clean `operationId`s (`generate_unique_id_function`) with uniqueness invariant across routers. | `_operation_id` returns `route.name` (`apps/api/src/.../__init__.py.jinja` L122–L130, L151); tested by `test_operations_are_named_after_their_functions` (`tests/integration/test_render_structure.py`). | Minor (**G6**): No test checks for duplicate `operationId`s across routes if a user adds a second router with a colliding function name. | Keeping bare `route.name` gives `health()` instead of `serviceHealth()`; adding a unit test catches accidental collisions immediately. |
| **HTTP error schema declarations** | Declare expected 4xx/5xx error bodies via `responses={...}` so generated `error` types match runtime behavior. | `read_analysis` raises `HTTPException(status_code=404, detail="analysis not found")` (`apps/api/src/.../__init__.py.jinja` L193–L199) **without** `responses={404: ...}`, even though `client.test.ts.jinja` L57–L67 tests `404` `{ detail: ... }`. | Minor (**G1**): Generated `ReadAnalysisErrors` only models `422` `HTTPValidationError`, not `404` `{ detail: string }`. | Adding `ErrorDetail` + `responses={404: ...}` makes `error` accurately typed in TypeScript and documents `404` in `openapi.json` and `/docs`. |
| **Codegen tool & AST safety** | AST-based OpenAPI-to-TS codegen (`@hey-api/openapi-ts`); avoid string-template generators (`CVE-2026-108551`, `CVE-2026-54666`). | `@hey-api/openapi-ts` `0.99.0` pinned in `pnpm-workspace.yaml.jinja` L76, configured with `["@hey-api/client-fetch", "@hey-api/typescript", "@hey-api/sdk"]` (`openapi-ts.config.ts.jinja` L11–L15). | None (pinned above `0.97.3` fix for `CVE-2026-48819`). | Modern plugin architecture, zero JVM, bundled Fetch client. |
| **Generated code gitignore vs. commit** | Either gitignore generated SDK and regenerate on setup/build, or commit and verify freshness in CI. | `packages/client/src/generated/` and `packages/client/dist/` are gitignored (`blocks/contract/block.toml` L18), ignored by `oxlint`/`oxfmt` (`oxlintrc.json.jinja` L17, `oxfmtrc.json.jinja` L8), and covered by `REUSE.toml.jinja` L55–L67 (`override`). | Minor (**G2**): `contract:gen` `sources` (`blocks/contract/mise.toml.jinja` L15) omits `../../pnpm-lock.yaml`, and `contract:build` (L37–L42) does not clean stale `dist/` before `tsc`, so lockfile upgrades or deleted endpoints can leave stale outputs. | Gitignoring prevents generated PR noise and drift; adding `pnpm-lock.yaml` to `sources` and cleaning `dist/` closes the mtime cache hole. |
| **Strict TS boundary & IDE navigation** | Isolate generated code lacking `exactOptionalPropertyTypes` behind compiled `dist/`, and emit `.d.ts.map` for source navigation. | `packages/client/tsconfig.json.jinja` L5–L22 omits `exactOptionalPropertyTypes` while `apps/web/tsconfig.json.jinja` L14 keeps it `true`. `tsconfig.build.json.jinja` L5 emits `declaration` + `sourceMap` without `declarationMap`. | Minor (**G3**): Missing `"declarationMap": true` in `packages/client/tsconfig.build.json.jinja` L5 sends IDE "Go to Definition" to `.d.ts` instead of `src/`. | `dist/` isolation works around `hey-api/hey-api#2363`; `declarationMap: true` fixes cross-package DX with zero bundle impact. |
| **Breaking-change & schema quality checks** | Semantic OpenAPI breaking-change detection (`oasdiff`), spec linting (`vacuum`), or API fuzzing (`Schemathesis`). | `api:lint` checks schema equality only; `contract` defines `verbs = ["setup", "types", "test-unit", "build"]` (`blocks/contract/block.toml` L14); `compat` root verb (`extensions/blocks.py`) is unimplemented. | Moderate (**G4**): No automated check flags when a PR introduces a breaking OpenAPI change without bumping `API_VERSION` major (`apps/api/README.md.jinja` L19). | `oasdiff` catches silent breaking changes automatically, at the cost of a new tool pin and CI check. |
| **Runtime payload validation** | Compile-time types for tight monorepo releases; runtime schemas (`zod`/`valibot`) when client/server versions skew. | `openapi-ts.config.ts.jinja` L14 generates compile-time types and fetch SDK only; `apps/web` enforces a `200 kB` JS bundle cap (`apps/web/package.json.jinja` L52). | Intentional (**G5**): No runtime Zod/Valibot validation by default. | Preserves minimal bundle size; skewed deployments would need opt-in runtime validation. |
| **Hermetic & live testing + CI triggers** | MSW `v3` (`onUnhandledFrame: "error"`) unit tests + live full-stack Playwright E2E + CI fan-out on schema/API edits. | `client.test.ts.jinja` L17 uses `msw@3.0.5` (`onUnhandledFrame: "error"`); `web:test-e2e` runs live FastAPI + Alembic + Playwright (`playwright.config.ts.jinja` L32–L50); CI triggers `contract-*` (`ci.when("contract")` with `filters.yml` expanding upstream `api`/`node`), `web-*`, and `desktop-build`. | Minor (**G7**): `tests/renders/test_render_verbs.py` tests `api:lint` drift (`TestApiVerbs`, L672–L685) and `web` verbs (`TestWebVerbs`, L687–L715), but has no `TestContractVerbs` proving `contract:types` fails when `openapi.json` breaks the client. | Adding `TestContractVerbs` closes render-level regression coverage for `contract`. |
| **Docs & block metadata accuracy** | Accurate block dependency prose and `[[swap]]` metadata. | `docs/guides/polyglot.md` L25 says "`node` ... turns on by itself when `wasm` or `web` is on" (omitting `contract` and `desktop`); `blocks/node/block.toml` L8 makes the same omission. `blocks/contract/block.toml` defines no `[[swap]]` fallback. | Minor (**G8**): Two doc/comment lines omit `contract` and `desktop` as triggers of internal `node` block. | Fixing the two lines aligns docs with `requires = ["api", "node"]` in `blocks/contract/block.toml` L9. |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

In the ideal end state, one unidirectional pipeline derives a committed `apps/api/openapi.json` directly from FastAPI routes and compiles a gitignored, AST-generated TypeScript SDK into `packages/client/dist/`, with explicit error schemas, collision-guarded `operationId`s, lockfile-aware mtime invalidation, `.d.ts.map` source navigation, and CI drift gates proving every schema edit breaks consumers loudly at compile time. Six design invariants from Stage A govern this shape:

- **Single authoritative code-first schema:** Derive [OpenAPI `v3.2.1`](https://spec.openapis.org/oas/latest.html)-compatible JSON straight from FastAPI via [`api:openapi`](https://fastapi.tiangolo.com/advanced/generate-clients/), keep it committed and visible in PR diffs, and fail CI on any code-to-schema mismatch.
- **Complete, collision-safe contract surface:** Name operations cleanly with `generate_unique_id_function`, guard uniqueness in unit tests, and declare `4xx`/`5xx` error models via [`responses={...}`](https://fastapi.tiangolo.com/advanced/additional-responses/) so generated TypeScript `error` unions match runtime payloads.
- **AST-based codegen with bundled Fetch transport:** Generate `src/generated/` with [`@hey-api/openapi-ts`](https://heyapi.dev/docs/openapi/typescript/clients/fetch) (avoiding template-string injection seen in [`CVE-2026-108551`](https://osv.dev/vulnerability/CVE-2026-108551) and [`CVE-2026-54666`](https://github.com/advisories/GHSA-w284-33mx-6g9v), and avoiding `openapi-fetch`'s maintenance-mode freeze per [Discussion #2559](https://github.com/openapi-ts/openapi-typescript/discussions/2559)).
- **Strictness firewall and source navigation:** Gitignore `src/generated/` and `dist/`, compile behind `dist/` so `apps/web` keeps `exactOptionalPropertyTypes: true` isolated from [`hey-api#2363`](https://github.com/hey-api/hey-api/issues/2363), and emit [`declarationMap: true`](https://www.typescriptlang.org/tsconfig/declarationMap.html) so IDEs jump to `src/*.ts`.
- **Deterministic cache invalidation and clean builds:** Track `apps/api/openapi.json`, `openapi-ts.config.ts`, and `pnpm-lock.yaml` in `contract:gen`, and wipe stale `dist/` artifacts before `tsc` builds.
- **Layered hermetic, drift, and E2E verification:** Test the client against [MSW v3](https://mswjs.io/docs/api/setup-server/listen) (`onUnhandledFrame: "error"`), prove breaking schema drift fails `contract:types`, verify live FastAPI + browser behavior in Playwright, and document opt-in [Zod v4](https://heyapi.dev/docs/openapi/typescript/plugins/zod) validation or `oasdiff` compatibility checks for skewed deployments.

#### 2. Directory & File Structure: Current vs. Ideal

`contract` has `Blk` scope (`size=polyglot` under any `primary`: `python`, `rust`, or `web` per `extensions/blocks.py` L93–L115) and turns on `api` and `node` (`requires = ["api", "node"]`). Optional `db` adds `AnalysisRead`, `/analyses` `404` routes, demo client tests, and Playwright live API E2E; `web` and `desktop` are optional downstream consumers (without `web`, `contract-test` runs `contract:build`).

**Current Repo Setup:**

```text
blocks/
├── contract/{block.toml, tools.toml.jinja, ci/{quality,functional}.yml.jinja}  [keep]
├── contract/mise.toml.jinja               # sources miss pnpm-lock.yaml; uncleaned dist/
└── node/block.toml                        # internal=true comment omits contract, desktop

template/
├── .config/mise/conf.d/{% if contract %}contract.toml{% endif %}.jinja          [keep]
├── .config/{% if node %}{oxlintrc,oxfmtrc}.json{% endif %}.jinja                 [keep]
├── .config/mise/tasks/repo/gen.jinja      # generates renovate.json5, filters.yml, .gitignore
├── REUSE.toml.jinja                       # override annotation covers generated/ + dist/
├── {% if node %}pnpm-workspace.yaml{% endif %}.jinja                            [keep]
├── apps/api/src/*_api/__init__.py.jinja   # read_analysis raises 404 without responses=
├── apps/api/tests/test_app.py.jinja       # schema equality check; no operationId dup check
├── packages/client/
│   ├── openapi-ts.config.ts.jinja         # client-fetch + typescript + sdk (compile-time only)
│   ├── package.json.jinja                 # exports ./dist/index.{js,d.ts}; private=true
│   ├── tsconfig.json.jinja                # omits exactOptionalPropertyTypes (hey-api#2363)
│   ├── tsconfig.build.json.jinja          # declaration + sourceMap (no declarationMap)
│   ├── vitest.config.ts.jinja             # node env, MSW globals
│   ├── src/index.ts.jinja                 # createApiClient + re-exports from ./generated/
│   └── tests/client.test.ts.jinja         # MSW v3 onUnhandledFrame:error; tests 404 error
└── apps/web/src/lib/api.ts.jinja          # optional consumer wrapper (when web is on)

rendered runtime (gitignored except openapi.json):
├── apps/api/openapi.json                  # committed contract; checked by api:lint
├── packages/client/src/generated/         # gitignored; Hey API output
└── packages/client/dist/                  # gitignored; tsc output imported by apps

generator docs & tests:
├── docs/guides/polyglot.md                # L25 omits contract, desktop as node triggers
├── tests/integration/test_render_structure.py  # TestContractBlock (L1803)
└── tests/renders/test_render_verbs.py     # TestApiVerbs, TestWebVerbs (no TestContractVerbs)
```

**Ideal Target Setup:**

```text
blocks/
├── contract/{block.toml, tools.toml.jinja, ci/{quality,functional}.yml.jinja}  [keep] [question - Q1]
├── contract/mise.toml.jinja               [change - G2]  # add ../../pnpm-lock.yaml to sources; clean dist/
└── node/block.toml                        [change - G8]  # note contract, desktop trigger internal node

template/
├── .config/mise/conf.d/{% if contract %}contract.toml{% endif %}.jinja          [keep] [question - Q1]
├── .config/{% if node %}{oxlintrc,oxfmtrc}.json{% endif %}.jinja                 [keep]
├── .config/mise/tasks/repo/gen.jinja      [keep] [question - Q2]
├── REUSE.toml.jinja                       [keep]
├── {% if node %}pnpm-workspace.yaml{% endif %}.jinja                            [keep]
├── apps/api/src/*_api/__init__.py.jinja   [change - G1]  # ErrorDetail + responses={404: ...}
├── apps/api/tests/test_app.py.jinja       [change - G6]  # assert unique operationId across routes
├── packages/client/
│   ├── openapi-ts.config.ts.jinja         [keep] [question - Q3]
│   ├── package.json.jinja                 [keep]
│   ├── tsconfig.json.jinja                [keep]
│   ├── tsconfig.build.json.jinja          [change - G3]  # add "declarationMap": true
│   ├── vitest.config.ts.jinja             [keep]
│   ├── src/index.ts.jinja                 [keep]
│   └── tests/client.test.ts.jinja         [change - G1]  # assert typed 404 ErrorDetail payload
└── apps/web/src/lib/api.ts.jinja          [keep]

rendered runtime (gitignored except openapi.json):
├── apps/api/openapi.json                  [keep]
├── packages/client/src/generated/         [keep]
└── packages/client/dist/                  [keep]

generator docs & tests:
├── docs/guides/polyglot.md                [change - G8]  # list wasm, web, contract, desktop
├── tests/integration/test_render_structure.py  [keep]
└── tests/renders/test_render_verbs.py     [change - G7]  # add TestContractVerbs + drift failure test
```

#### 3. Architecture & Execution Flows: Current vs. Ideal

**Flow 1 — Local Codegen & Build Loop (As-Is vs. Ideal):**

Current (As-Is):

```mermaid
flowchart LR
    routes["FastAPI routes without 404 model or operationId guard"] --> schemaCmd["mise run api:openapi"]
    schemaCmd --> openapi["Committed apps/api/openapi.json"]
    openapi --> genCmd["contract:gen skips pnpm-lock.yaml"]
    genCmd --> genSrc["Gitignored packages/client/src/generated"]
    genSrc --> buildCmd["contract:build uncleaned dist without declarationMap"]
    buildCmd --> distOut["Gitignored packages/client/dist"]
    distOut --> consumers["apps/web and apps/desktop consumers"]
```

Ideal (Target):

```mermaid
flowchart LR
    routes["FastAPI routes with ErrorDetail 404 and unique operationId check G1 G6"] --> schemaCmd["mise run api:openapi"]
    schemaCmd --> openapi["Committed apps/api/openapi.json"]
    openapi --> genCmd["contract:gen tracks schema config and pnpm-lock.yaml G2"]
    lockfile["pnpm-lock.yaml"] --> genCmd
    genCmd --> genSrc["Gitignored clean packages/client/src/generated"]
    genSrc --> buildCmd["contract:build cleans dist and emits declarationMap G2 G3"]
    buildCmd --> distOut["Gitignored packages/client/dist with .d.ts.map"]
    distOut --> consumers["apps/web and apps/desktop strict types plus source jump"]
```

**Flow 2 — CI Verification & Drift Gates (As-Is vs. Ideal):**

Current (As-Is):

```mermaid
flowchart LR
    changes["paths-filter detects api or contract change"] --> quality["stage-quality: api:lint, node:lint, contract:types, web:types"]
    quality --> functional["stage-functional: contract:test-unit MSW v3 and web:test-unit"]
    functional --> build["stage-build: web:build, web:test-e2e live API, desktop:build"]
    build --> missing["Gap: no TestContractVerbs drift test and unused compat verb"]
```

Ideal (Target):

```mermaid
flowchart LR
    changes["paths-filter detects api or contract change"] --> quality["stage-quality: api:lint, node:lint, contract:types, web:types"]
    quality --> functional["stage-functional: contract:test-unit MSW v3 and web:test-unit"]
    functional --> build["stage-build: web:build, web:test-e2e live API, desktop:build"]
    quality --> renderGate["Generator tests: TestContractVerbs proves drift fails contract:types G7"]
    openapi["apps/api/openapi.json"] --> compatGate["Optional compat gate with oasdiff Q1"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Ideal Action | Gap / Q |
| :--- | :--- | :--- | :--- | :--- |
| `blocks/contract/block.toml` | `Generator-only` (`blocks/contract/`) | Declares `requires`, `uses`, `verbs`, `paths`, `ignore` -> `repo:gen` | Keep (`verbs` gains `compat` only if Q1 Option B chosen) | `Q1` |
| `blocks/contract/mise.toml.jinja` | `Block-fragment` -> `Template-managed` (`mise.toml`, **protected**) | Flow 1 (`contract:gen`, `contract:setup`, `contract:types`, `contract:test-unit`, `contract:build`) | Add `"../../pnpm-lock.yaml"` to `sources`; clean `dist/` before `tsc` | `G2`, `Q1` |
| `blocks/contract/tools.toml.jinja` -> `.config/mise/conf.d/contract.toml` | `Block-fragment` -> `Seed-once` (`_skip_if_exists`) | Tool pins for `contract` (empty unless `oasdiff` pinned) | Keep empty unless Q1 Option B pins `oasdiff` | `Q1` |
| `blocks/contract/ci/{quality,functional}.yml.jinja` | `Block-fragment` -> `Template-managed` (`.github/workflows/ci.yml`, **protected**) | Flow 2 (`contract-types`, `contract-test` via `ci.when("contract")` + `filters.yml` expansion) | Keep (`ci-ok` gate enforces via `pr.yml`) | — |
| `template/.../packages/client/openapi-ts.config.ts.jinja` | `Template-managed` (`template/` -> `copier`) | Flow 1 (`contract:gen` reads `../../apps/api/openapi.json`) | Keep `@hey-api/client-fetch`, `typescript`, `sdk` | `Q3` |
| `template/.../packages/client/package.json.jinja` | `Template-managed` (`template/` -> `copier`) | Flow 1 (`workspace:*` dependency for `apps/web`, `catalog:` pins) | Keep | — |
| `template/.../packages/client/tsconfig.json.jinja` | `Template-managed` (`template/` -> `copier`) | Flow 1 (`contract:types` strict check without `exactOptionalPropertyTypes`) | Keep (`hey-api#2363` open) | `G8` |
| `template/.../packages/client/tsconfig.build.json.jinja` | `Template-managed` (`template/` -> `copier`) | Flow 1 (`contract:build` compiles `src/` -> `dist/`) | Add `"declarationMap": true` | `G3` |
| `template/.../packages/client/tests/client.test.ts.jinja` | `Template-managed` (`template/` -> `copier`; `template:demo` region) | Flow 2 (`contract:test-unit` via Vitest + MSW `v3.0.5`) | Assert typed `404` `ErrorDetail` response | `G1` |
| `template/.../apps/api/src/*_api/__init__.py.jinja` | `Template-managed` (`template/` -> `copier`) | Flow 1 (`_operation_id`, `ErrorDetail`, `responses={404: ...}`) | Add `ErrorDetail` + `responses={404: ...}` on `read_analysis` | `G1`, `G6` |
| `template/.../apps/api/tests/test_app.py.jinja` | `Template-managed` (`template/` -> `copier`) | Flow 2 (`api:test-unit` schema equality + uniqueness) | Assert all `operationId` values in `schema_json()` are unique | `G6` |
| `apps/api/openapi.json` *(rendered)* | `Project-owned` (regenerated by `api:openapi`, checked by `api:lint`) | Flow 1 & Flow 2 (single contract source of truth) | Keep committed and diff-visible | `G8`, `Q1` |
| `packages/client/{src/generated,dist}/` *(rendered)* | `Derived` at setup/build (`gitignored`, `REUSE.toml` `override`) | Flow 1 (`contract:gen` -> `contract:build` -> `apps/web`, `apps/desktop`) | Keep gitignored; prevent stale artifacts via `G2` | `G2` |
| `template/.config/mise/tasks/repo/gen.jinja` -> `.github/renovate.json5`, `.gitignore`, `.github/filters.yml` | `Template-managed` -> `Derived` (`mise run gen`) | Flow 2 (`paths-filter`, gitignore patterns, Renovate `devDependencies` automerge) | Keep (unless Q2 exempts pre-`1.0` `@hey-api/openapi-ts`) | `Q2` |
| `blocks/node/block.toml` & `docs/guides/polyglot.md` | `Generator-only` | Block documentation and dependency clarity | Add `contract` and `desktop` as triggers of internal `node` | `G8` |
| `tests/integration/test_render_structure.py` & `tests/renders/test_render_verbs.py` | `Generator-only` | Generator CI (`TestContractBlock`, new `TestContractVerbs`) | Add `TestContractVerbs` + breaking-schema drift failure test | `G7` |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Quick wins (low-risk, zero structural churn):**
  - `G3`: Add `"declarationMap": true` in `packages/client/tsconfig.build.json.jinja` (1 line + `polyglot` snapshot).
  - `G6`: Add a 4-line duplicate-`operationId` assertion in `apps/api/tests/test_app.py.jinja` (`api:test-unit` enforces uniqueness).
  - `G7`: Add `TestContractVerbs` in `tests/renders/test_render_verbs.py` (verifies `contract:types`, `contract:test-unit`, `contract:build`, and breaking `openapi.json` failure).
  - `G8`: Update `docs/guides/polyglot.md` L25 and `blocks/node/block.toml` L8 to name `contract` and `desktop` alongside `wasm` and `web` as `node` triggers.
- **Structural / template changes:**
  - `G1`: Add `ErrorDetail(BaseModel)` and `responses={404: {"model": ErrorDetail, "description": "Analysis not found"}}` inside the `template:demo` section of `apps/api/src/{{ package_name }}_api/__init__.py.jinja`, and assert the typed `404` `error` in `packages/client/tests/client.test.ts.jinja`.
  - `G2`: Update `blocks/contract/mise.toml.jinja` *(renders into protected `mise.toml` in downstream polyglot repos)* to add `"../../pnpm-lock.yaml"` to `contract:gen` `sources` and remove stale `src/generated/` / `dist/` directories before regeneration/compilation.
  - Propagate in Stage C via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots` (`tests/snapshots/polyglot/**`), then verify with `mise run check`, `mise run self --check`, `mise run test-int`, and `mise run test-renders -k polyglot`.
- **Backwards compatibility & migration impact:**
  - `G1`–`G8` require **no** `_migrations` entry in `copier.yml`: `G1` is scoped to `template:demo` (repos that ran `template:strip` keep their stripped routes untouched), `G2`/`G3`/`G6` propagate via `copier update` (`mise.toml` touches a protected path for maintainer review in downstream repos), and `G7`/`G8` live purely in generator tests/docs.
  - Only **Q1 Option B** (`oasdiff` in `compat`) would touch `_skip_if_exists` (`.config/mise/conf.d/contract.toml`), which would require either a `CHANGELOG.md` migration note or a `_migrations` step for existing polyglot renders.
- **Cross-topic dependencies & boundaries:**
  - **`T42` (`api` & `db` blocks):** Owns `apps/api/src/*_api/__init__.py.jinja`, `apps/api/tests/test_app.py.jinja`, `blocks/api/mise.toml.jinja`, and any `api:compat` verb. `T43` changes (`G1`, `G6`) stay minimal inside `read_analysis` and `TestService` so `T42` and `T43` do not conflict.
  - **`T40` (`node` block):** Owns `blocks/node/block.toml`, `pnpm-workspace.yaml.jinja` (`typescript: 6.0.3` pin, `oxlint`/`oxfmt`), and `.config/ox*rc.json.jinja`. `T43`'s `G8` touches only the comment on `blocks/node/block.toml` L8.
  - **`T41` (`web` block) & `T45` (`desktop` block):** Downstream consumers of `packages/client/dist/`; `T41` owns the `200 kB` JS `size-limit` budget (`Q3`), and `T45` wires `desktop:web` -> `contract:build`.
  - **`T14` (Renovate) & `T07`/`T29` (`mise` / testing):** `T14` owns `.github/renovate.json5` rules (`Q2`); `T07` owns root `mise` verb fan-out (`compat`); `T29` owns `tests/renders/test_render_verbs.py` conventions.
- **Intentional divergences kept as-is:**
  - Keep `src/generated/` and `dist/` gitignored with `REUSE.toml` `override` (prevents PR bloat, drift, and parallel `mise run check` license-scanner races).
  - Keep `exactOptionalPropertyTypes` disabled in `packages/client/tsconfig.json.jinja` behind `dist/` while keeping it enabled in `apps/web/tsconfig.json.jinja` (`hey-api#2363` remains open).
  - Keep `typescript: 6.0.3` pin (`T40`, for `typedoc`/`@astrojs/check`), Bash 3.2 task portability in `blocks/contract/mise.toml.jinja`, no `[[swap]]` fallback (validated by `openapi-fetch` entering maintenance mode), compile-time-only types (`Q3`), and diff-visible `apps/api/openapi.json`.

### Decision Space Index (Interactive Companion: `.renders/decision-43-contract.html`)

Derivations (`DR1`–`DR6`) and Rules (`R1`–`R6`) map 1:1 to the interactive decision cards (`D1.1`–`D4.3`) and settled defaults (`S1`–`S6`):

- **Settled Defaults (`S1`–`S6`):** `S1` code-first schema (`FastAPI -> openapi.json`); `S2` AST `@hey-api/openapi-ts` (`0.99.0`); `S3` gitignored `src/generated/` & `dist/` + `REUSE.toml` override; `S4` compiled `dist/` `exactOptionalPropertyTypes` firewall; `S5` MSW v3 + Playwright E2E; `S6` Bash 3.2 + 4-tier ownership.
- **Interactive Cards (`D1.1`–`D4.3`):** `D1.1` (`G4`, `Q1`, `R4`) `compat`/oasdiff; `D1.2` (`G5`, `Q3`, `R5`) runtime validation vs. `200 kB` budget; `D1.3` (`G8`, `R2`) `[[swap]]` fallback policy; `D2.1` (`G1`, `R1`) `ErrorDetail` `404`; `D2.2` (`G6`, `R1`) `operationId` uniqueness; `D2.3` (`G8`, `R1`) `openapi.json` diff visibility; `D3.1` (`G2`, `R3`) `pnpm-lock.yaml` cache + clean `dist/`; `D3.2` (`G3`, `R3`) `declarationMap`; `D4.1` (`G7`, `R6`) `TestContractVerbs`; `D4.2` (`G8`, `Q2`, `R2`) pre-`1.0` Renovate automerge; `D4.3` (`G8`) internal `node` trigger docs.

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write the final `docs/concepts/` essay until the reconciliation decisions below are approved.

### Disposition per Gap

| Gap | Proposed Path Forward | Disposition | Rationale |
| :--- | :--- | :--- | :--- |
| **G1 — Undeclared `404` error schema in FastAPI** *(Flow 1, `D2.1`)* | Add `ErrorDetail(BaseModel)` and `responses={404: {"model": ErrorDetail, "description": "Analysis not found"}}` on `read_analysis` in `apps/api/src/{{ package_name }}_api/__init__.py.jinja` (`template:demo` block), and assert the typed `404` `error` in `packages/client/tests/client.test.ts.jinja`. | `Adopt (Change System)` | Aligns with FastAPI best practice so Hey API generates accurate `error` unions instead of omitting `404`. Low cost: 2 template files + `polyglot` `openapi.json` snapshot; no migration needed. |
| **G2 — Stale `contract:gen` mtime cache & uncleaned `dist/`** *(Flow 1, `D3.1`)* | Add `"../../pnpm-lock.yaml"` to `contract:gen` `sources` in `blocks/contract/mise.toml.jinja` L15, and clean `src/generated` / `dist` before regeneration and `tsc --project tsconfig.build.json` (`contract:gen`, `contract:build`). | `Adopt (Change System)` | Prevents stale generated code after `@hey-api/openapi-ts` lockfile upgrades or route deletions (`template:strip`). Touches `blocks/contract/mise.toml.jinja` *(renders into protected `mise.toml` in downstream polyglot repos)* + `polyglot` snapshot; no migration needed. |
| **G3 — Missing `declarationMap: true` in `tsconfig.build.json`** *(Flow 1, `D3.2`)* | Add `"declarationMap": true` to `template/{% if 'contract' in enabled_blocks %}packages{% endif %}/client/tsconfig.build.json.jinja` L5. | `Adopt (Change System)` | Lets IDE "Go to Definition" from `apps/web` jump straight to `packages/client/src/*.ts` instead of `.d.ts` files, with zero production bundle impact. Cost: 1 line + `polyglot` snapshot. |
| **G4 — OpenAPI breaking-change detection (`oasdiff`) & spec fuzzing (`vacuum` / `Schemathesis`)** *(Flow 2, `D1.1`)* | Keep `vacuum` and `Schemathesis` out of default CI (`Keep`), and decide in **Q1** whether to wire `oasdiff` into the `compat` verb (`blocks/contract/` or `blocks/api/`). | `Keep (Document Rationale)` *(pending Q1 on `oasdiff`)* | FastAPI emits valid OpenAPI 3.1 directly from Pydantic models, so `vacuum` adds ruleset noise; `Schemathesis` belongs in opt-in/service suites. `oasdiff` directly enforces `API_VERSION` major bumps — surfaced in **Q1**. |
| **G5 — Compile-time types only (no runtime `zod`/`valibot`)** *(Flow 1, `D1.2`)* | Keep `@hey-api/client-fetch`, `typescript`, `sdk` only in `packages/client/openapi-ts.config.ts.jinja` L14, and document Hey API's `valibot`/`zod` plugins as an opt-in pattern in `docs/concepts/blocks/contract.md`. | `Keep (Document Rationale)` *(confirm in Q3)* | API and web live in one versioned monorepo sharing Pydantic schemas and `apps/web`'s `200 kB` `size-limit` budget (`apps/web/package.json.jinja` L52). |
| **G6 — Bare `route.name` `operationId` collision guard** *(Flow 1 & Flow 2, `D2.2`)* | Keep `_operation_id` returning `route.name` in `apps/api/src/{{ package_name }}_api/__init__.py.jinja` L122–L130, and add a uniqueness assertion over `schema_json()` in `apps/api/tests/test_app.py.jinja`. | `Adopt (Change System)` | Retains clean SDK names (`health()`, `createAnalysis()`) while catching cross-router function-name collisions in `api:test-unit`. Cost: ~4 lines + `polyglot` snapshot. |
| **G7 — Missing `TestContractVerbs` render test** *(Flow 2, `D4.1`)* | Add `TestContractVerbs` in `tests/renders/test_render_verbs.py` covering `contract:types`, `contract:test-unit`, `contract:build`, plus a regression test mutating `apps/api/openapi.json` to prove `contract:types` fails on breaking drift. | `Adopt (Change System)` | `TestApiVerbs` tests `api:lint` drift (`test_render_verbs.py` L672–L685), but nothing proves `contract:types` catches breaking `openapi.json` drift end-to-end. Cost: `tests/renders/test_render_verbs.py` only; zero snapshot churn. |
| **G8 — Internal `node` docs accuracy, `exactOptionalPropertyTypes` isolation, & `[[swap]]` policy** *(Flow 1 & Flow 2, `D1.3`/`D2.3`/`D4.2`/`D4.3`)* | Update `docs/guides/polyglot.md` L25 and `blocks/node/block.toml` L8 to name `wasm`, `web`, `contract`, and `desktop` (`Adopt`); keep `dist/` strictness isolation (`hey-api#2363`), no `[[swap]]` (`openapi-fetch` maintenance mode), and diff-visible `apps/api/openapi.json` (`Keep`). | `Adopt (Change System)` *(docs/comment)* / `Keep (Document Rationale)` *(TS/swap/diff)* | Fixes inaccurate `node` trigger docs (2 lines; zero snapshot churn because `.config/blocks.toml` copies metadata fields only, not comments); records Stage A evidence for keeping `dist/` isolation and no fallback swap. |

### Planned Stage C System Changes

- [ ] `template/{% if enabled_blocks | select('in', ['api', 'desktop']) | list %}apps{% endif %}/{% if 'api' in enabled_blocks %}api{% endif %}/src/{{ package_name }}_api/__init__.py.jinja`: add `ErrorDetail(BaseModel)` and `responses={404: {"model": ErrorDetail, "description": "Analysis not found"}}` on `read_analysis` (`G1`, `D2.1`, Flow 1).
- [ ] `template/{% if 'contract' in enabled_blocks %}packages{% endif %}/client/tests/client.test.ts.jinja`: verify typed `404` `error` response against the declared `ErrorDetail` schema (`G1`, `D2.1`, Flow 2).
- [ ] `blocks/contract/mise.toml.jinja` *(renders into `mise.toml`, which is listed as protected in `AGENTS.md`)*: add `"../../pnpm-lock.yaml"` to `contract:gen` `sources` and clean `src/generated` / `dist` before regeneration and `tsc --project tsconfig.build.json` (`G2`, `D3.1`, Flow 1).
- [ ] `template/{% if 'contract' in enabled_blocks %}packages{% endif %}/client/tsconfig.build.json.jinja`: add `"declarationMap": true` (`G3`, `D3.2`, Flow 1).
- [ ] `template/{% if enabled_blocks | select('in', ['api', 'desktop']) | list %}apps{% endif %}/{% if 'api' in enabled_blocks %}api{% endif %}/tests/test_app.py.jinja`: add a unique-`operationId` assertion in `TestService` (`G6`, `D2.2`, Flow 2).
- [ ] `tests/renders/test_render_verbs.py`: add `TestContractVerbs` (smoke verbs + breaking-schema drift regression test) (`G7`, `D4.1`, Flow 2).
- [ ] `docs/guides/polyglot.md` and `blocks/node/block.toml`: list `contract` and `desktop` alongside `wasm` and `web` as triggers of the internal `node` block (`G8`, `D4.3`).
- [ ] *(Conditional on Q1 / `D1.1`)* If `oasdiff` is approved for `compat`, update `blocks/contract/block.toml`, `blocks/contract/tools.toml.jinja` *(renders into protected `.config/mise/conf.d/contract.toml`)*, and `blocks/contract/mise.toml.jinja` *(renders into protected `mise.toml`)* (Flow 2).
- [ ] Propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`.
- [ ] Pass `mise run check`, `mise run self --check`, and `mise run test-int` (plus `mise run test-renders -k polyglot` where Node/pnpm run).

### Open Questions for Maintainer Review

1. **Q1 (`G4` / `D1.1` — `oasdiff` in the `compat` verb, Flow 2):** `extensions/blocks.py` defines a `compat` root verb ("API and minimum-version compatibility") that no block currently implements (`AGENTS.md` Verbs table). Should Stage C wire `oasdiff` (`v1.39.0`) into `contract:compat` (or `api:compat`) to check `apps/api/openapi.json` against the base ref for breaking changes, or leave `compat` unimplemented for now and document `oasdiff` in the essay as an optional extension?
   - *Option A:* Keep `compat` unimplemented for now; document `oasdiff` as the recommended opt-in pattern in `docs/concepts/blocks/contract.md`. *(Recommended — avoids adding another external Go binary pin, base-ref git edge cases, and `_skip_if_exists` migration handling for `.config/mise/conf.d/contract.toml`, while keeping `T43` decoupled from `T42`/`api` block ownership.)*
   - *Option B:* Pin `oasdiff` in `blocks/api/tools.toml.jinja` or `blocks/contract/tools.toml.jinja` and implement `compat` against `origin/main` when `API_VERSION` major did not bump.
2. **Q2 (`G8` / `D4.2` — Renovate automerge on pre-`1.0` `@hey-api/openapi-ts`, Flow 2):** `@hey-api/openapi-ts` is still `0.x` (`0.99.0`), where minor releases (`0.98.0`, `0.99.0`) introduce breaking changes (`plugin.imports`, Presets API, `getBaseUrl()`). Right now `.github/renovate.json5` (generated by `template/.config/mise/tasks/repo/gen.jinja` L347–L353) auto-merges `devDependencies` minor/patch bumps once `ci-ok` passes. Since `ci-ok` runs `contract-types`, `contract-test`, `web-quality`, and `web-build`, any breaking `@hey-api/openapi-ts` upgrade already fails CI before automerge. Should we keep `ci-ok`-gated automerge as-is, or add a `packageRules` exception disabling `automerge` for `@hey-api/openapi-ts` until `1.0.0`?
   - *Recommendation:* Keep `ci-ok`-gated automerge as-is — `contract-types`, `contract-test`, and `web-build` provide an immediate mechanical gate, and a failed PR requires human intervention anyway.
3. **Q3 (`G5` / `D1.2` — Runtime validation default, Flow 1):** Confirm keeping compile-time-only TypeScript types + Fetch SDK as the default (no Zod/Valibot plugin enabled) to protect `apps/web`'s `200 kB` `size-limit` budget, documenting Hey API's `zod` / `valibot` plugins in the essay for skewed-deployment cases.
   - *Recommendation:* Keep compile-time-only default.

### Sign-Off Record

- **Decision Status:** `Pending` *(`Pending` | `Approved` | `Changes Requested`)*
- **Approved By:** Pending
- **Date:** Pending
- **Notes:** Awaiting maintainer decision on `G1`–`G8` and `Q1`–`Q3` before Stage C or Stage D.

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:** Pending Stage B sign-off
- **Checks Run:** Pending Stage B sign-off

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/blocks/contract.md` *(to be authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile)*
- **Shared File Updates:** Pending (`zensical.toml` `nav`, `docs/concepts/index.md`, `.config/vale/styles/config/vocabularies/Project/accept.txt`, [PRD](../docs-deep-dives-prd.md) status)
- **Verification Results:**
  - [ ] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`)
  - [ ] `mise run format --check && mise run check`
  - [ ] `mise run docs:links && mise run docs:prose` (`0` Vale errors)
  - [ ] `mise run self --check` *(if Stage C modified templates/blocks)*

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
