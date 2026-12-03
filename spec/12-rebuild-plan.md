<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# 12 Rebuild Plan

This document gives the order to build the generator in, from an empty repository to release 0.6.x. Each milestone names what to build, the documents that specify it and the check that proves it is done. The milestones follow the order of the original build (M0 to M30), with the later research rounds folded into the milestone that owns each area, so nothing has to be built twice.

## 1. Ground Rules

| Rule | Requirement |
| :-- | :-- |
| Order | Build milestones in order. A milestone may start only when the previous milestone's check passes |
| Tests first | Each milestone adds its unit and integration tests. The integration tier renders every example built so far |
| Snapshots | From M7 on, every change to rendered output refreshes `tests/snapshots/` in the same commit |
| Renders outside | Test renders outside the generator folder, because mise inherits config from parent folders |
| Disk | Run render and matrix tiers one flavour at a time, and delete temp folders between runs |
| Standards | Every file follows [10 Engineering Standards](10-engineering-standards.md) from the first commit |
| Tags | Tag `v0.1.0`, `v0.2.0`, `v0.3.0`, `v0.4.0`, `v0.5.0` and `v0.6.0` at the end of the matching phase, so the update test (§3) has real releases to cross |

## 2. Milestones

### Phase 1: Core and General Size (v0.1.0)

| # | Build | Specs | Done when |
| :-- | :-- | :-- | :-- |
| M0 | Generator repo bootstrap: `pyproject.toml`, `hello_agentic` package, `extensions/`, uv, mise, test tiers, SPDX headers | [08](08-generator-engineering.md) §1, §5 | `uv run pytest tests/unit` passes and `reuse lint` is clean |
| M1 | `copier.yml` identity, shape and community questions with validators. `NamesExtension`, `VersionsExtension`, `FmtExtension` | [09](09-questions-and-composition.md), [08](08-generator-engineering.md) §3 | `copier copy --trust --defaults --data project_name=x` renders an empty tree with every answer recorded. Unit tests cover every validator |
| M2 | Block system: `block.toml` schema, `BlocksExtension`, `BlocksContext`, `enabled_blocks`, shared shells that include fragments | [02](02-architecture.md) §4, [09](09-questions-and-composition.md) §3 | A render with any legal `blocks` answer includes exactly the enabled blocks' fragments, and an illegal answer fails with `block_errors` |
| M3 | Core block: root files, `.config/` tool configs, `mise.toml` verb registry, core tasks, pre-commit hooks, `.editorconfig`, `.gitignore`, REUSE | [03](03-rendered-repo.md), [04](04-stack.md) §3, §10 | The `minimal` render passes `mise run setup` and `mise run check` |
| M4 | Docs block, general form: Zensical with a mise-pinned binary, community pages through `include_root` | [07](07-docs-site.md) | The `general` render passes `check` and `docs:build` |
| M5 | Derived files: `agents:gen` (AGENTS.md and provider pointers), `repo:gen` (CODEOWNERS, labels, Renovate, filters, SECRETS, NOTICE, metadata, managed regions), `examples:gen`, `gen --check` | [02](02-architecture.md) §6, [06](06-agent-layer.md) §3 | `gen --check` passes on a fresh render, and fails after editing a managed region |
| M6 | Workflows and settings: `ci.yml` stage pipeline, pr, main, nightly, weekly, security, maintenance, renovate, release-manual, release-pr (gated), release, the composite actions, `settings.toml` and `repo:apply` | [05](05-ci-cd-release.md) | actionlint and zizmor pass on every render, and `repo:apply --dry-run` prints a plan |
| M7 | Snapshots, the `copier update` test, the generator's own CI, tag v0.1.0 | [08](08-generator-engineering.md) §5 | Integration tier passes, including an update with a local edit |

### Phase 2: Python Size (v0.2.0)

| # | Build | Specs | Done when |
| :-- | :-- | :-- | :-- |
| M8 | Python block: root package, uv groups, ruff, ty, pytest tiers, Sybil, coverage, the docs API reference | [04](04-stack.md) §5, [03](03-rendered-repo.md) | The `python` render passes `check`, `test-int`, `test-docs` and `cov` |
| M9 | The text-statistics demo and `hello-agentic:strip` | [03](03-rendered-repo.md) §8 | `hello-agentic:strip` leaves a render that still passes `check`, with no demo markers left |
| M10 | Build and release tasks: `python:build`, `release:verify`, `release:build`, `release:notices`, `release:publish`, SBOMs, attestations, trusted publishing jobs | [05](05-ci-cd-release.md) §5 | `release:build` produces every asset, and `release:verify` accepts a valid tag and rejects a bad one |
| M11 | Docs block, full form: generated pages, API reference, versioning with mike, previews, prune, llms.txt | [07](07-docs-site.md) | `docs:build` strict passes, and `docs:deploy dev` works against a local bare repo |
| M12 | oci block: Docker Hardened Images Dockerfile, hadolint, dclint, container-structure-test, trivy, compose files | [04](04-stack.md) §6 | `oci:build` and `oci:test-e2e` pass |
| M13 | Render matrix: factors, rules, pairwise and full cases, the matrix tier | [08](08-generator-engineering.md) §6 | Every pairwise case passes its own `setup` and `check` |
| M14 | `hello-agentic:adopt`, the loguru codemod and migrations | [08](08-generator-engineering.md) §8, §9 | Adoption dry runs on sample repos produce a plan, and the migration test updates from v0.1.0 |
| M15 | The python showcase answers, tag v0.2.0 | [09](09-questions-and-composition.md) §5 | The python showcase passes on Python 3.11 to 3.15 |

### Phase 3: Polyglot Size (v0.3.0)

| # | Build | Specs | Done when |
| :-- | :-- | :-- | :-- |
| M16 | Polyglot structure: the `primary` question, `block_folders`, no hard-coded root paths, per-block path filters | [02](02-architecture.md), [03](03-rendered-repo.md) | Folders move with the primary in every test render |
| M17 | rust block (`crates/core`) | [04](04-stack.md) §7.1 | `rust:*` verbs pass |
| M18 | cli and python-ext blocks | [04](04-stack.md) §7.2 | `cli:build`, `cli:test-e2e`, `python-ext:build` and the abi3 audit pass |
| M19 | The internal node block and the wasm block | [04](04-stack.md) §7.2, §8.1 | `wasm:build` stays within the size budget, and the Node and browser tests pass |
| M20 | web block (Next.js by default, Astro in the matrix) | [04](04-stack.md) §8.2 | `web:build`, `web:test-unit` and `web:test-e2e` with axe pass |
| M21 | The demo on every surface, and strip | [03](03-rendered-repo.md) | Every example runs on every surface it declares |
| M22 | Matrix, adopt and docs updated for polyglot | [08](08-generator-engineering.md) | Pairwise matrix passes |
| M23 | The polyglot showcase answers | [09](09-questions-and-composition.md) §5 | The polyglot render passes `check` and `build` |
| M24 | api block (FastAPI, OpenAPI drift check, image) | [04](04-stack.md) §9 | `api:*` verbs pass |
| M25 | db block (SQLModel, Alembic, Postgres) | [04](04-stack.md) §9 | `db:test-int` and `db:test-e2e` pass |
| M26 | contract block (Hey API client) and the web save path | [04](04-stack.md) §8.2 | The client builds from `openapi.json`, and web e2e runs against a live API |
| M27 | desktop (Tauri 2) and notebooks (marimo) blocks | [04](04-stack.md) §8.2, §9 | `desktop:build` makes an unsigned bundle, and `notebooks:test-int` passes |
| M28 | Rust-first and web-first primaries | [09](09-questions-and-composition.md) §3 | Both primaries render and pass `check` |
| M29 | Agent layer: `agents.toml`, every provider file, skills, hooks, gh-aw workflows, `agents:verify` | [06](06-agent-layer.md) | `agents:verify` passes in a bare Ubuntu container, and `agents:compile --check` passes |
| M30 | Tag v0.3.0 | | Full matrix and every render tier pass |

### Phase 4: Research Standards (v0.4.0 and v0.5.0)

| # | Build | Specs | Done when |
| :-- | :-- | :-- | :-- |
| M31 | The README standard and `core:readme` | [03](03-rendered-repo.md), [10](10-engineering-standards.md) §7.1 | Every README in every render passes `core:readme` |
| M32 | Root developer docs (CONTRIBUTING, DEVELOPING, managed tables) | [03](03-rendered-repo.md) | `gen --check` covers the DEVELOPING tables |
| M33 | The docs site information architecture and generated pages | [07](07-docs-site.md) | Strict build with every generated page |
| M34 | Other root files (archival, blame ignore, Security Insights, CodeMeta, publiccode, roadmap, defaults repo) | [03](03-rendered-repo.md) | `repo:gen --check` covers each |
| M35 | Examples structure (`manifest.toml`, runner, surfaces, docs pages) | [03](03-rendered-repo.md) | `test-examples` passes in each render |
| M36 | Workflow standards (Renovate, coverage baseline, previews, pr-report, settings drift, cache trust, failure issues), tag v0.4.0 | [05](05-ci-cd-release.md) | actionlint, zizmor and the integration tier pass |
| M37 | Agentic standards (guard hook, disclosure, protected review list, copilot-setup-steps, agnix, MCP rules), tag v0.5.0 | [06](06-agent-layer.md) | `agents:verify` and agnix pass in every render |

### Phase 5: Self-Hosting and Schemas (v0.6.0)

| # | Build | Specs | Done when |
| :-- | :-- | :-- | :-- |
| M38 | Self-hosting: `.config/self.yml`, `mise run self`, overlays, `generator.toml`, `generator.yml`, tag v0.6.0 | [08](08-generator-engineering.md) §7 | `mise run self --check` and the generator's own `mise run check` pass |
| M39 | JSON Schemas, the structure manifest, reference pages, `validate` | [08](08-generator-engineering.md) §4 | `mise run schema --check` passes, and `validate` accepts each example's answers |

## 3. Final Acceptance

The rebuild is complete when the seven checks in the [README](README.md) acceptance test pass. In order:

| # | Check | Command or method |
| :-- | :-- | :-- |
| 1 | Default render works | `copier copy --trust --defaults --data project_name=x`, then `mise run setup` and `mise run check` in a fresh clone |
| 2 | Example trees match | Integration tier, including snapshot equality and `docs/schema/structure.json` |
| 3 | Pairwise matrix | `mise run test-matrix` (36 cases at 0.6.x) |
| 4 | Showcases pass | `mise run test-renders -k <flavour>` for minimal, general, python and polyglot |
| 5 | Updates apply | `mise run test-renders -k lifecycle`: update from the previous release with a local edit in a user-owned region |
| 6 | Agent-ready | `mise run agents:verify` in a bare Ubuntu container for each showcase |
| 7 | Generator self-check | `mise run self --check`, `mise run schema --check`, `mise run check` |
