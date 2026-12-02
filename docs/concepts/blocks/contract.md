---
title: "The contract Block: OpenAPI and Hey API SDK"
description: "How markurtz/hello-agentic bridges a Python FastAPI service and TypeScript applications through a committed OpenAPI schema, AST-generated Hey API clients, Valibot runtime validation, and compiled workspace isolation."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# The `contract` Block: OpenAPI and Hey API SDK

Full-stack polyglot repositories break most often across the HTTP seam connecting backend APIs to frontend and desktop applications: hand-maintained TypeScript interfaces silently drift from Pydantic models, string-templated code generators turn untrusted specs into build-time script injection, undeclared HTTP error payloads erase runtime error types, and generated code pulls relaxed compiler flags into strict application builds. The `contract` block eliminates that drift with one unidirectional pipeline that every team can adopt directly.

- **One code-first source of truth:** [FastAPI](https://fastapi.tiangolo.com/advanced/generate-clients/) derives and commits a deterministic `apps/api/openapi.json` schema checked against live routes on every lint pass, avoiding hand-written duplicate types.
- **Safe AST codegen with Valibot runtime validation:** [`@hey-api/openapi-ts`](https://heyapi.dev/docs/openapi/typescript/get-started) (`0.99.0`) emits an ergonomic Fetch SDK plus [Valibot](https://valibot.dev) `1.5.0` request and response validators so type erasure never hides payload skew.
- **Clean gitignored isolation and dual-layer verification:** Generated files stay out of version control and compile behind `dist/` with `.d.ts.map` source navigation, tested hermetically via [Mock Service Worker (MSW) v3](https://mswjs.io/docs/api/setup-server/listen) and live via Playwright against the running API.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Application engineers, platform maintainers, and newcomers seeking a clear mental model of how API-to-client contracts work here and how to reuse or extend this pattern internally or externally.
> - **Reference Surface:** `blocks/contract/`, `packages/client/{package.json,openapi-ts.config.ts,tsconfig.json,tsconfig.build.json,vitest.config.ts,src/index.ts,tests/client.test.ts}`, `apps/api/{openapi.json,src/<pkg>_api/{__init__,openapi}.py}`, `apps/web/src/{lib/api.ts,components/TextStats.tsx}`, root `pnpm-workspace.yaml`, and `.github/workflows/ci.yml`.
> - **External Standards & Specifications:** [OpenAPI Specification `v3.2.1`](https://spec.openapis.org/oas/latest.html), [Hey API Fetch Client](https://heyapi.dev/docs/openapi/typescript/clients/fetch), [Hey API Valibot Plugin](https://heyapi.dev/docs/openapi/typescript/plugins/valibot), [Hey API SDK Validators](https://heyapi.dev/docs/openapi/typescript/plugins/sdk), [TypeScript `exactOptionalPropertyTypes`](https://www.typescriptlang.org/tsconfig/exactOptionalPropertyTypes.html), and [TypeScript `declarationMap`](https://www.typescriptlang.org/tsconfig/declarationMap.html).

## Why Cross-Language API Contracts Drift

Pairing a Python HTTP service with TypeScript web or desktop clients introduces four predictable failure seams when teams glue them together manually:

1. **Duplicate definitions and silent schema drift:** Copying request and response interfaces by hand into frontend code inevitably falls behind backend refactors. Conversely, committing thousands of lines of regenerated TypeScript files bloats pull requests, triggers merge conflicts, and risks stale generated code sneaking past checks whenever codegen forgets to re-run.
2. **Code injection in template-based OpenAPI generators:** Legacy generators built on unescaped string interpolation suffered critical build-time Remote Code Execution flaws when fed attacker-controlled path keys, parameter names, or server metadata—illustrated by `openapi-typescript-codegen` [`CVE-2026-108551`](https://osv.dev/vulnerability/CVE-2026-108551) (`CVSS 4.0 Critical`) and `swagger-typescript-api` [`CVE-2026-54666`](https://github.com/advisories/GHSA-w284-33mx-6g9v) (`CVSS 3.1 High`).
3. **Runtime type erasure and incomplete error contracts:** Static TypeScript types vanish completely at runtime. If a frontend talks to a skewed backend build—or if FastAPI raises `HTTPException` (`404`, `503`) without declaring [`responses={...}`](https://fastapi.tiangolo.com/advanced/additional-responses/)—callers receive `undefined` or untyped JSON bodies while `tsc` reports everything green.
4. **Compiler strictness collisions across package boundaries:** Generated SDK runtimes do not always satisfy maximum-strictness compiler flags such as `exactOptionalPropertyTypes: true` (tracked upstream in [`hey-api/hey-api#2363`](https://github.com/hey-api/hey-api/issues/2363)). Relaxing strictness across the whole web application sacrifices safety everywhere else just to appease codegen output.

## Architecture and Lifecycle Overview

The `contract` block declares `requires = ["api", "node"]` and `uses = ["api"]`: whenever enabled in a polyglot workspace, it connects FastAPI's committed schema to downstream `apps/web` and `apps/desktop` consumers through a private compiled workspace package (`packages/client`):

```mermaid
flowchart LR
    routes["Async FastAPI Routes and Pydantic Models"] --> spec["api:openapi writes apps/api/openapi.json"]
    spec --> codegen["contract:gen runs Hey API plus Valibot"]
    lock["pnpm-workspace.yaml strict catalog and lockfile"] --> codegen
    codegen --> gen["Gitignored packages/client/src/generated"]
    gen --> build["contract:build compiles dist with declarationMap"]
    build --> apps["apps/web and apps/desktop strict consumers"]
    build --> test["contract:test-unit MSW v3 and Stage 1-4 CI"]
```

Each piece separates schema emission, client code generation, compilation, and multi-layer verification cleanly:

| Stage / Artifact | Key Files & Manifests | Enforcing Verbs / CI | Responsibility |
| :--- | :--- | :--- | :--- |
| **Schema Contract** | `apps/api/openapi.json`, `__init__.py`, `openapi.py` | `api:openapi`, `api:lint` (`quality`), `test_schema_is_committed` | Derives deterministic OpenAPI JSON from async FastAPI routes with function-named `operationId`s, explicit `ErrorDetail` models, and zero-drift checks. |
| **AST Codegen & Validation** | `openapi-ts.config.ts`, `pnpm-workspace.yaml` | `contract:gen` (`contract:setup`) | Cleans stale `src/generated/` output and runs `@hey-api/openapi-ts` with `client-fetch`, `typescript`, `valibot`, and `@hey-api/sdk` (`validator: true`). |
| **Compiled Package Boundary** | `package.json`, `tsconfig.json`, `tsconfig.build.json`, `src/index.ts` | `contract:types`, `contract:build` | Re-exports SDK helpers, types, and `v*` Valibot schemas cleanly, compiles JavaScript plus `.d.ts` and `.d.ts.map` into `dist/`, and isolates compiler flags from consumers. |
| **Hermetic & Live Testing** | `vitest.config.ts`, `tests/client.test.ts`, `apps/web/playwright.config.ts` | `contract:test-unit`, `contract:cov`, `web:test-e2e` | Verifies typed payloads, HTTP error bodies, and Valibot failures against MSW v3 locally while exercising live FastAPI + SQLite/Postgres routes in Playwright. |
| **Repo Hygiene & CI** | `blocks/contract/ci/*.yml.jinja`, `REUSE.toml`, `.gitattributes`, `.config/ox*rc.json` | `node:lint`, `core:lint`, `bullfrog` 4-stage CI | Ignores generated outputs from Git/Oxc, overrides REUSE parallel-run races, collapses `openapi.json` PR diffs (`linguist-generated=true`), and runs `TEST_CADENCE` + V8 `diff-cover`. |

## Core Design Pillars

### 1. Single-Source Code-First OpenAPI and Explicit Error Contracts

Rather than authoring OpenAPI YAML by hand or regenerating code in ad-hoc developer scripts, the backend acts as the single authoritative contract source:

- **Deterministic emission and equality lint:** Running `mise run api:openapi` evaluates the live FastAPI `app` instance (`_json_layout` matching `oxfmt` `printWidth: 100` in FastAPI's native key order) and writes `apps/api/openapi.json`. Committing the schema keeps contract evolution open to review while letting `api:lint` (`api:openapi --check`) and unit tests reject uncommitted schema changes immediately—and marking `openapi.json` as `linguist-generated=true` in `.gitattributes` keeps PR diffs scannable while remaining one click away.
- **Ergonomic, collision-guarded `operationId`s:** Default FastAPI operation IDs embed HTTP methods and path segments (`create_analysis_analyses_post`). Configuring `generate_unique_id_function=_operation_id` (`route.name`) turns generated TypeScript imports into idiomatic function calls (`health()`, `createAnalysis()`, `readAnalysis()`), backed by a uniqueness assertion over `schema_json()` in `test_app.py` so adding a second router with a colliding handler name fails fast.
- **Explicit HTTP error models:** Because OpenAPI generators can only type status codes declared in the operation schema, routes that raise structured errors define shared `ErrorDetail(BaseModel)` responses (`503` on database readiness `GET /ready` and `404` on `GET /analyses/{analysis_id}`). Hey API includes `{ detail: string }` directly in the generated `error` type union instead of leaving runtime callers with only `422` validation errors.

### 2. AST-Based Hey API Codegen and Valibot Runtime Validation

Generated client code stays concise, tree-shakeable, and type-safe from end to end without pulling a JVM toolchain into contributor environments:

```ts
// 1. packages/client/openapi-ts.config.ts configures AST plugins + runtime checks
export default defineConfig({
  input: "../../apps/api/openapi.json",
  output: { path: "src/generated" },
  plugins: [
    "@hey-api/client-fetch",
    "@hey-api/typescript",
    "valibot",
    { name: "@hey-api/sdk", validator: true },
  ],
});
```

1. **AST emission over string templates:** `@hey-api/openapi-ts` constructs syntax nodes programmatically through modular plugins (`client-fetch`, `typescript`, `valibot`, `sdk`), avoiding the template-literal RCE vector seen in legacy Handlebars/EJS generators and tracking above `0.97.3` (`CVE-2026-48819` prototype substitution fix).
2. **Valibot `1.5.0` validation in both directions:** Enabling the `valibot` plugin alongside `validator: true` validates both outgoing request bounds (such as integer minimums before sending over the wire) and incoming server payloads using zero-dependency `valibot` schemas compiled cleanly inside `packages/client` (`"sideEffects": false`).
3. **Structured errors and shared form schemas:** Because [`client-fetch`](https://raw.githubusercontent.com/hey-api/hey-api/main/packages/openapi-ts/src/plugins/%40hey-api/client-fetch/bundle/client.ts) defaults to `throwOnError: false`, Valibot validation exceptions are caught cleanly and returned in the same `{ data, error, request, response }` shape application callers already expect. Re-exporting `./generated/valibot.gen` from `src/index.ts` exposes `v*` schemas cleanly to `apps/web` for form reuse while dead schemas tree-shake away cleanly.
4. **Single-catalog supply-chain hygiene:** Pinning `valibot: 1.5.0` (`MIT` license, zero runtime dependencies) in root `pnpm-workspace.yaml` under `catalogMode: strict` (`minimumReleaseAge: 10080`) and referencing `"valibot": "catalog:"` under `dependencies` ensures both `apps/web` and `node:security` license audits resolve one audited version.

### 3. Ignoring Generated Files, the `dist/` Strictness Firewall, and Hermetic Builds

How and where generated files live determines whether contributors fight constant merge conflicts, IDE errors, or cache bugs:

- **Outputs kept gitignored with zero check races:** Keeping `packages/client/src/generated/`, `dist/`, and `coverage/` gitignored (via `blocks/contract/block.toml` `ignore`) avoids giant generated diffs in PRs and guarantees a checkout can never carry out-of-sync TypeScript code. Ignoring `src/generated/` in `.config/oxlintrc.json` and `.config/oxfmtrc.json`, plus covering `src/generated/**` and `dist/**` with an `override` entry in `REUSE.toml`, ensures parallel checks never trip over freshly generated files.
- **Compiled `dist/` boundary and IDE source navigation:** `apps/web` enables `exactOptionalPropertyTypes: true` and `erasableSyntaxOnly: true`, whereas generated Hey API code requires omitting `exactOptionalPropertyTypes`. Compiling `packages/client/src/` into `dist/` (referencing `exports["."]` to `./dist/index.js` and `./dist/index.d.ts`) creates a clean TypeScript firewall: `packages/client` checks strictly inside its own `tsconfig.json`, and downstream apps type-check `.d.ts` outputs under full strictness. Enabling `"declarationMap": true` in `tsconfig.build.json` emits `.d.ts.map` files inside `dist/` so IDE "Go to Definition" jumps directly to `packages/client/src/*.ts` with zero runtime bytes added.
- **Lockfile-tracked regeneration and clean outputs:** `contract:gen` declares `sources = ["../../apps/api/openapi.json", "openapi-ts.config.ts", "../../pnpm-lock.yaml"]` and wipes `src/generated/` before running `openapi-ts`, while `contract:build` wipes `dist/` before `tsc --project tsconfig.build.json`. Whenever `pnpm-lock.yaml` bumps `@hey-api/openapi-ts` or an API route is deleted, stale outputs cannot linger across rebuilds—while timestamp caching still protects parallel check tasks from reading half-written files.

### 4. Layered Verification and 4-Stage Zero-SaaS CI

Testing happens at two complementary layers wired straight into GitHub Actions' 4-stage pipeline (`quality` -> `functional` -> `build` -> `e2e`) under `bullfrog` egress containment:

1. **Stage 1 (`contract-types`, `web-quality`, `api-quality`):** `changes` (`filters.yml`) automatically fans out upstream edits in `api` or `node` to `contract` and `web` jobs, verifying schema freshness (`api:lint`), AST lint (`node:lint`), regenerated SDK type safety (`contract:types`), and downstream app compilation (`web:types` depends on `contract:build`).
2. **Stage 2 (`contract-test`, `contract-cov`):** Vitest tests `packages/client` against MSW v3 with `server.listen({ onUnhandledFrame: "error" })` so unexpected network calls fail loudly, covering happy paths, typed HTTP `404` bodies, and Valibot request/response rejections. Pull requests post advisory changed-line V8 `diff-cover` reports (`TEST_CADENCE=pr`), while scheduled runs upload full `coverage/contract.*` artifacts.
3. **Stages 3–4 (`web:build`, `web:test-e2e`, `desktop:build`):** Static web builds bundle `packages/client/dist/` inside `apps/web`'s compressed `200 kB` `size-limit` JavaScript cap, and Playwright starts the live FastAPI server alongside the built frontend to catch CORS, serialization, and SQLite/PostgreSQL behaviors mocks cannot reach. Self-hosted `dependencies.yml` auto-merges `devDependencies` patches/minors once `ci-ok` passes, keeping runtime `valibot` bumps under normal review.

## Trade-Offs and Alternatives

| Design Area | `contract` Approach | Alternatives | Rationale and Trade-Off |
| :--- | :--- | :--- | :--- |
| **TypeScript OpenAPI generator** | `@hey-api/openapi-ts` (`0.99.0`) AST plugins + bundled `client-fetch` | `openapi-typescript` + [`openapi-fetch`](https://github.com/openapi-ts/openapi-typescript/discussions/2559) (maintenance mode), [`orval`](https://registry.npmjs.org/orval), `oazapfts`, or JVM OpenAPI Generator | Active AST maintenance without a JVM runtime or framework lock-in; `openapi-fetch` entered maintenance mode in Dec 2025. Trades `0.x` minor churn (gated by `contract-types` CI) for clean functions and plugins. |
| **Contract schema direction** | Code-first FastAPI Python models -> committed `openapi.json` | Spec-first YAML / [TypeSpec](https://github.com/microsoft/typespec) or TypeScript RPC (`tRPC`, `oRPC`, ConnectRPC) | Eliminates duplicating Python Pydantic models in another DSL while keeping REST/Swagger ergonomics; teams running standalone public APIs with multi-language SDK teams can adopt TypeSpec later. |
| **Runtime payload validation** | Hey API `valibot` `1.5.0` plugin with `validator: true` | Compile-time types only or Hey API `zod` plugin | Catches runtime API/client skew and request bounds with zero-dependency, tree-shakeable schemas while staying far below `apps/web`'s budget; teams deeply invested in `zod` forms can switch the plugin in one line. |
| **Generated file VCS policy** | Keeping `src/generated/` and `dist/` gitignored and regenerating on setup and build | Committed SDK files (`full-stack-fastapi-template`, Airflow) | Keeps generated churn out of code reviews and prevents stale committed clients (`windmill-labs/windmill` model); requires `mise run setup` or `contract:build` on fresh checkouts. |
| **Semantic breaking-change diffing** | Equality check (`api:lint`) + PR review (`linguist-generated=true` collapsible) | Automated OpenAPI diff CLI (`oasdiff` in `compat`) or consumer Pact brokers | Keeps default tooling lean with no base-ref git fetch choreography in CI; APIs serving external third-party clients can wire `oasdiff` cleanly into `contract:compat`. |

> [!WARNING]
> **When to Adapt These Defaults**
> If your API serves external third-party consumers under strict semantic versioning, wire `oasdiff` into `contract:compat` against the default branch to block unversioned breaking changes automatically. If an endpoint exchanges massive nested arrays where runtime per-response parsing affects frame budgets, narrow `validator: { response: "valibot" }` or disable validation on hot paths. Conversely, if non-`mise` contributors inspect the TypeScript SDK straight on GitHub, switch `src/generated/` to committed mode and enforce freshness via a `--check` step in CI.

## Adopting Externally and Extending Internally

### Adopting Outside `markurtz/hello-agentic`

You can apply this same drift-proof contract loop in any monorepo pairing an OpenAPI backend with TypeScript apps:

1. **Pin and verify a deterministic backend schema:** Configure custom function-based `operationId` generation with a uniqueness unit test, declare error schemas via `responses={...}`, commit `openapi.json`, and fail CI whenever app code diverges from the committed file.
2. **Isolate AST codegen behind compiled `dist/`:** Gitignore the generator output folder, run `@hey-api/openapi-ts` with the `valibot` plugin (`validator: true`), enable `"declarationMap": true` in `tsconfig.build.json`, and point workspace consumers at `dist/` so strict consumer `tsconfig` flags stay intact.
3. **Enforce two-tier contract verification:** Test SDK error handling and validation rejections with MSW v3 (`onUnhandledFrame: "error"`), and run browser E2E tests against the live backend server in CI.

### Extending Internally in `markurtz/hello-agentic`

When adding endpoints or adapting the client inside a generated repository:

- **Adding routes and error schemas:** Add async handlers, Pydantic schemas, and explicit `responses={...}` dictionaries in `apps/api/src/<pkg>_api/`, run `mise run api:openapi`, and run `mise run contract:build` (`contract:gen` regenerates `src/generated/` and compiles `dist/` automatically).
- **Wiring new consumers:** Import functions, types, and `v*` Valibot schemas directly from `<npm_scope>/<slug>-client` in `apps/web` or new workspace packages using `"workspace:*"`, keeping consumer type-check tasks dependent on `contract:build`.

## Verification and Enforcement

Generator tests validate both template structure and live polyglot execution end to end:

- **Structural & configuration checks (`tests/integration/test_render_structure.py`):** Verifies private workspace packaging, strict `catalog:` `valibot` pinning, `openapi-ts.config.ts` plugins (`valibot`, `validator: true`), `./generated/valibot.gen` export, `declarationMap: true`, `pnpm-lock.yaml` cache sources and clean `rm -rf` build steps, `REUSE.toml` and Oxc ignores, `ErrorDetail` (`503`/`404`) declarations, and `operationId` uniqueness assertions.
- **Render-verb and drift regression checks (`tests/renders/test_render_verbs.py`):** Runs `contract:types`, `contract:test-unit`, `contract:cov`, and `contract:build` on fresh polyglot renders, mutates `apps/api/openapi.json` to prove breaking schema drift fails `contract:types`, and confirms downstream `web:build` and `hello-agentic:strip` stay green.

## See Also

- [The `api` and `db` Blocks: Async FastAPI, SQLAlchemy, and Alembic](./api-and-db.md)
- [The `node` Block: Workspaces, `pnpm` Catalogs, and Oxc](./node.md)
- [The `web` Block: Static Frontends, Accessibility, and Budgets](./web.md)
- [The Four-Tier File Ownership Model](../architecture/generated-and-owned-files.md)
- [Testing Architecture, Coverage, Matrix, and Examples](../tooling/testing-strategy-and-examples.md)
- [The Staged CI Pipeline and PR Gate](../workflows/ci-pipeline-and-pr-checks.md)
- [Dependency Automation, Cooldowns, and Update Pipelines](../workflows/dependency-automation.md)
