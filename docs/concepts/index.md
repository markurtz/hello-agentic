---
title: "Concepts"
description: "Why markurtz/hello-agentic is built the way it is: architecture, workflows, agents, security, and block design."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Concepts

Concept pages explain **why** `markurtz/hello-agentic` is designed the way it is — the engineering trade-offs, security boundaries, and external standards behind each subsystem. For step-by-step setup or procedures, use [Getting Started](../getting-started/index.md) or [Guides](../guides/index.md); for a concise repository map and change flow, start with [Architecture](../project/architecture.md).

## Architecture and Composition

How repositories are laid out across sizes and primaries, how declarative blocks compose without forks, how the four-tier file ownership model avoids update conflicts, and how Copier self-hosting works.

- [Architecture overview](../project/architecture.md): high-level block layout and change flow.
- [Anatomy of the repository structure](architecture/repo-structure.md): why configs move under `.config/` and `.github/`, when packages sit at root vs. virtual workspaces, and how executable dotdirs stay protected.
- [Blocks, Not Forks: Declarative Composition](architecture/blocks-and-composition.md): why multi-stack templates use declarative block manifests, thin Jinja shells, and derived plumbing instead of template forks.
- [The Four-Tier File Ownership Model](architecture/generated-and-owned-files.md): how separating template-managed, project-owned, hybrid-region, and derived files ends update conflicts and silent drift.
- [Generator Lifecycle, Migrations, and Self-Hosting](architecture/copier-lifecycle-and-self-hosting.md): how three-way template updates, standard-library migrations, non-destructive brownfield adoption, and overlay self-hosting keep templates maintainable over time.

## Repository and Community Files

Design rationale behind `README.md`, `DEVELOPING.md`, `CONTRIBUTING.md`, issue and pull-request templates, governance and maintainer accountability, community health files, changelogs, and citation metadata (`files/*`).

- [Designing `README.md`: First Contact and Managed Regions](files/readme.md): 30-second orientation, multi-registry rendering rules, and marker-spliced metadata regions.
- [Designing `DEVELOPING.md`: Contributor Manual](files/developing.md): operational contributor manuals separate from `CONTRIBUTING.md`, `agents:gen` marker regions, and `.env` hygiene.
- [Designing `CONTRIBUTING.md`, Issue Forms, and PRs](files/contributing-and-pr-experience.md): social contracts separate from `DEVELOPING.md`, YAML issue forms, `PR_BODY`-clean PR templates, and DCO/title gates.
- [Governance and Maintainer Accountability](files/governance-and-maintainers.md): single `.config/community.toml` control plane driving `GOVERNANCE.md`, `MAINTAINERS.md`, `CODEOWNERS`, release approvals, and Security Insights.
- [Community Health Files and Organization Defaults](files/community-health-and-org-defaults.md): Code of Conduct contact sync, accessibility commitments, dormant Discussions/funding/roadmap seeding, and `<owner>/.github` org defaults.
- [Changelogs, Tag Versioning, and Project Metadata](files/changelog-versioning-and-metadata.md): Keep a Changelog `1.1.0`, SemVer tag derivation with `.git_archival.txt`, and `CITATION.cff` driving BibTeX, CodeMeta, and `publiccode.yml`.

## AI Agents and Guardrails

How `AGENTS.md` and six-provider configuration stay in sync without context bloat, how skills, hooks, and MCP servers enforce boundaries, the agent threat model against prompt injection, `AI_POLICY.md` and DCO attribution, and automated agent readiness checks (`agents/*`).

- [Designing `AGENTS.md` and Multi-Provider Config](agents/agents-md-and-provider-files.md): universal `AGENTS.md`, single-source six-provider fan-out, and concise context budgets.
- [Agent Skills, Lifecycle Hooks, Guardrails and MCP](agents/agent-skills-hooks-and-mcp.md): `.agents/skills/` discovery, fingerprinted hook wrappers across harnesses, fail-closed `[protected]` guards, and `agnix` linting.
- [Designing `AI_POLICY.md`, Attribution, DCO, and Anti-Slop](agents/ai-policy-and-dco.md): human-only DCO sign-off, `Assisted-by:` trailers, `[disclosure]` sync, and graduated anti-slop rules.
- [Agent Threat Model: Lethal Trifecta and Trust Boundaries](agents/agent-threat-model-and-prompt-injection.md): breaking private access, untrusted input, and egress chains across immutable configs, Unicode checks, and human merge gates.
- [Agent Verification and Cloud Sandboxes](agents/agent-verification-and-cloud-sandboxes.md): bare-container `agents:verify` proofs, `agnix` + invisible-Unicode PR checks, and zero-secret cloud sandboxes.
- [AI-Native Documentation: `llms.txt` and Machine-Readable Sites](agents/ai-native-docs-and-llms-txt.md): index-first `llms.txt` and per-page Markdown exports retained across deployed versions.

## Tooling, Security and Quality

Why `mise` unifies every tool and verb across macOS and Linux, how OpenSSF OSPS Baseline L2 and supply-chain controls layer together, REUSE 3.3 licensing and minimal `NOTICE` attributions, formatting and linting choices, local hooks and Dev Containers, and the multi-tier testing strategy (`tooling/*`).

- [Unified Interface: `mise.toml`, Tool Pinning and Verbs](tooling/mise-and-standard-verbs.md): centralized `.config/mise/` tool pinning, multi-platform `mise.lock` checksums, portable tasks, and the universal verb contract.
- [Core Quality Stack: Format, Lint, Links and Prose](tooling/quality-formatting-and-linting-stack.md): native single-binary formatters and linters with generator parity, hidden-directory `typos`, offline `lychee`, and blocking `Vale` prose checks.
- [Local DX: Git Hooks, Editor, Git Hygiene, and Dev Containers](tooling/git-hooks-editor-and-devcontainer.md): `prek` hook delegation, `.editorconfig` and block-merged `.vscode/` parity, `.gitattributes` hygiene, and feature-based Dev Containers.
- [Security Policy, Security Insights, and OSPS Baseline](tooling/security-and-osps-baseline.md): coordinated disclosure SLAs, Security Insights `v2.2.0`, OSPS Baseline `v2026.08.28`, and zero-SaaS scanners.
- [End-to-End Supply-Chain Defense and SLSA](tooling/supply-chain-defense-in-depth.md): 7-day ingest cooldowns, lockfiles, `bullfrog` CI egress isolation, OIDC publishing with SLSA `v1.2` provenance, and verified releases.
- [Licensing, REUSE 3.3, SPDX and NOTICE](tooling/licensing-reuse-and-notices.md): REUSE 3.3 attribution, separation of minimal `NOTICE` from `THIRD_PARTY_LICENSES.txt` and SPDX SBOMs, and synchronized license allowlists.
- [Testing Architecture, Coverage, Matrix and Examples](tooling/testing-strategy-and-examples.md): orthogonal tier × pathway testing with `TEST_CADENCE`, advisory `diff-cover`, nightly coverage ratchets, `Sybil`, and pairwise render matrices.

## GitHub Workflows and Automation

Supply-chain hardening for GitHub Actions, the staged CI pipeline, post-merge verification and previews, GitHub Agentic Workflows (`gh-aw`), OIDC release engineering with SLSA attestations, tool-agnostic dependency automation and cooldowns, scheduled hygiene, and repository settings as code (`workflows/*`).

- [GitHub Actions and Supply-Chain Hardening](workflows/workflow-architecture-and-security.md): empty permissions, full-SHA pinning, `cache-mode` trust tiers, fork-safe `workflow_run`, `bullfrog` egress blocking, and `jactionlint`/`zizmor` checks.
- [The Staged CI Pipeline and PR Gate](workflows/ci-pipeline-and-pr-checks.md): four-stage fail-fast `ci.yml` DAG with artifact handoff, post-E2E `docs-build`, and orthogonal `ci-ok` and `pr | hygiene` checks.
- [Post-Merge Verification, Failure Issues and Previews](workflows/post-merge-and-preview-workflows.md): `main.yml` verification, deduplicated `ci-failure` issues, bidirectional `0.5`-deadband coverage ratchets, and `noindex` PR docs previews.
- [CI Agents with GitHub Agentic Workflows (gh-aw)](workflows/agent-workflows.md): compiled `agent-*.lock.yml` pipelines with AWF firewalls, pre-checks, fail-closed `detection`, and bounded `safe_outputs`.
- [Release Engineering and Trusted Publishing](workflows/release-workflows.md): zero-cache tag builds, SLSA `v1.2` and SPDX attestations, human `release` approval, OIDC registry publishing, and Immutable Releases.
- [Scheduled Hygiene, Nightly, Weekly and Security](workflows/scheduled-hygiene-and-security-workflows.md): nightly `:nightly` builds, weekly maintenance and `settings-drift` sweeps, CodeQL, Scorecard, and daily `core:security` scans.
- [Dependency Automation, Cooldowns and Update Pipelines](workflows/dependency-automation.md): `renovate`, `dependabot`, or `none` selection, dual-layer 7-day cooldowns, `timestamp-optional` rules, and read-only `dependencies.yml` isolation.
- [Settings as Code, Rulesets, Labels and Bots App](workflows/github-settings-and-bots-app.md): `.github/settings.toml` + `repo:apply`, rulesets, `CODEOWNERS`, fork-safe `sync-labels`, and scoped `BOTS_APP_*` tokens.

## Blocks and Polyglot Stacks

Deep dives into each language, runtime, container, and application block: `python`, `docs`, `oci`, `rust`, `cli`, `python-ext`, `wasm`, `node`, `web`, `api` and `db`, `contract`, `notebooks`, and `desktop` (`blocks/*`).

- [The `docs` Block: Zensical, Diátaxis, and Modules](blocks/docs.md): seven-tab Diátaxis site, `docs:gen` and `api-autonav`, privacy-first asset bundling, `mike` versioning, and offline prose/link checks.
- [The `python` Block: Packaging and Quality Gates](blocks/python.md): `src/` and `uv` workspace layouts, PEP 639/735 metadata, 7-day `exclude-newer` `uv.lock`, `gitversioned`, `ruff`/`ty`, and PEP 740 releases.
- [Python Runtime Patterns: Logging, Config, HTTP and CLI](blocks/python-runtime-patterns.md): `NullHandler`/`RichHandler` logging, frozen `pydantic-settings`, unified `httpx2`, `clig.dev` CLI streams, and `hello-agentic:strip` demos.
- [The `rust` Block: Workspaces, Policy, and Release Gates](blocks/rust.md): single-workspace `Cargo.toml` (`edition = "2024"`, `resolver = "3"`), pinned `rust-toolchain.toml` vs. MSRV/SemVer checks, `cargo-deny`, and `cargo-nextest`.
- [The `oci` Block: Hardened Images and Compose](blocks/oci.md): non-root Docker Hardened Images (`dhi.io`), three-file CIS Compose hardening, `hadolint`/`dclint`/`trivy`/`cst.yaml`, and attested GHCR publishing.
- [The `cli` Block: Thin Binaries and Cross-Platform Releases](blocks/cli.md): thin `crates/cli/` over `crates/core/`, `BrokenPipe`/`NO_COLOR` conventions, shell completions, `cargo-dist` multi-target builds, and XDG installers.
- [The `python-ext` Block: PyO3, Maturin, and `abi3`](blocks/python-ext.md): split `<slug>-core` + `NATIVE` fallback, `abi3`/`abi3t-py315` extensions, `pyo3-stub-gen` `.pyi` checks, and `maturin` wheel builds.
- [The `wasm` Block: `wasm-bindgen`, `wasm-opt`, and npm](blocks/wasm.md): single `--target web` `.wasm` plus Node ESM wrapper, `tsify` types, pinned `wasm-opt -Oz` size budgets, multi-runtime tests, and `publint --strict`.
- [The `node` Block: Workspaces, `pnpm` Catalogs, and Oxc](blocks/node.md): `pnpm` workspace and strict catalogs, 7-day npm cooldowns, standalone `oxfmt`/`oxlint`, `node_lts` matrices, and runtime license checks.
- [The `web` Block: Static Frontends, Accessibility, and Budgets](blocks/web.md): static Next.js/Astro `out/` exports, `erasableSyntaxOnly` TS, Vitest/MSW, Playwright `wcag22aa` + `size-limit` budgets, and Lighthouse CI.
- [The `api` and `db` Blocks: Async FastAPI, SQLAlchemy, and Alembic](blocks/api-and-db.md): private `uv` workspace FastAPI service with `ApiSettings`, async SQLAlchemy `2.1`, out-of-band Alembic migrations, and SQLite/Postgres parity.
- [The `contract` Block: OpenAPI and Hey API SDK](blocks/contract.md): FastAPI `openapi.json` to `@hey-api/openapi-ts` + Valibot SDK generation, isolated `src/generated/`, and MSW/Playwright contract tests.
- [The `notebooks` Block: Reactive `marimo` Notebooks](blocks/notebooks.md): plain-Python `@app.cell` reactive DAGs, `marimo check --strict`, headless `app.run()` tests, and Vega-Altair charts.
- [The `desktop` Block: Tauri 2 and Capabilities](blocks/desktop.md): isolated `apps/desktop/src-tauri/` workspace over static web exports, capability allowlists, `mock_builder()` tests, and five-target bundles.
