---
title: "Concepts"
description: "Why markurtz/template is built the way it is: architecture, workflows, agents, security, and block design."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Concepts

Concept pages explain **why** `markurtz/template` is designed the way it is — the engineering trade-offs, security boundaries, and external standards behind each subsystem. For step-by-step setup or procedures, use [Getting Started](../getting-started/index.md) or [Guides](../guides/index.md); for a concise repository map and change flow, start with [Architecture](../project/architecture.md).

## Architecture and Composition

How repositories are laid out across sizes and primaries, how declarative blocks compose without forks, how the four-tier file ownership model avoids update conflicts, and how Copier self-hosting works.

- [Architecture overview](../project/architecture.md): high-level block layout and change flow.
- [Anatomy of the repository structure](architecture/repo-structure.md): why configs move under `.config/` and `.github/`, when packages sit at root vs. virtual workspaces, and how executable dotdirs stay protected.
- [Blocks, Not Forks: Declarative Composition](architecture/blocks-and-composition.md): why multi-stack templates use declarative block manifests, thin Jinja shells, and derived plumbing instead of template forks.
- [The Four-Tier File Ownership Model](architecture/generated-and-owned-files.md): how separating template-managed, project-owned, hybrid-region, and derived files ends update conflicts and silent drift.
- Deep-dive essays on Copier internals (`architecture/copier-lifecycle-and-self-hosting.md`) land here when ready.

## Repository and Community Files

Design rationale behind `README.md`, `DEVELOPING.md`, `CONTRIBUTING.md`, issue and pull-request templates, governance and maintainer accountability, community health files, changelogs, and citation metadata (`files/*`).

- [Designing `DEVELOPING.md`: Contributor Manual](files/developing.md): separating operational manuals from `CONTRIBUTING.md`, six `agents:gen` marker regions, local-to-cloud parity, `.env` hygiene, and OSPS-DO-06.01/07.01 compliance.
- [Designing `README.md`: First Contact and Managed Regions](files/readme.md): 30-second orientation, multi-registry rendering rules, and marker-spliced metadata regions.
- [Designing `CONTRIBUTING.md`, Issue Forms, and PRs](files/contributing-and-pr-experience.md): separating the social contract from `DEVELOPING.md`, safe YAML issue forms, `PR_BODY`-clean PR templates, decoupled Conventional Commit gates, and human-only DCO checks.
- [Governance and Maintainer Accountability](files/governance-and-maintainers.md): single `.config/community.toml` control plane for `GOVERNANCE.md`, `MAINTAINERS.md`, `CODEOWNERS`, `[environments.release]`, and Security Insights `v2.2.0`; proportional `single` vs. `council` and `>= 2` two-person scaling; `Write`+ ladder clarity; public succession and lazy-consensus emeritus return; and lightweight `ubuntu-slim` yearly review.
- [Community Health Files and Organization Defaults](files/community-health-and-org-defaults.md): `CC-BY-SA-4.0` CoC license isolation with live `[conduct]` contact sync; stack-scoped `ACCESSIBILITY.md` commitments and `accessibility` triage; Discussions-off default with dormant seeded `DISCUSSION_TEMPLATE/q-and-a.yml`; seed-once `FUNDING.yml` (12-platform Insights extraction), `ROADMAP.md`, and `ADOPTERS.md`; and `<owner>/.github` inheritance with `is_org` org gating.
- [Changelogs, Tag Versioning, and Project Metadata](files/changelog-versioning-and-metadata.md): single-source lifecycle connecting Keep a Changelog `1.1.0`, Conventional Commits `1.0.0`, `rumdl`-checked changelogs, SemVer `2.0.0` / PEP 440 / SPEC 0 compatibility contracts, Git tag derivation with checksum-stable `.git_archival.txt` and ephemeral `0.0.0` manifests, and validated `CITATION.cff` `1.2.0` feeding `README.md` BibTeX, CodeMeta `4.0`, `publiccode.yml` `"0"`, and Security Insights.

## AI Agents and Guardrails

How `AGENTS.md` and six-provider configuration stay in sync without context bloat, how skills, hooks, and MCP servers enforce boundaries, the agent threat model against prompt injection, `AI_POLICY.md` and DCO attribution, and automated agent readiness checks (`agents/*`).

- [Designing `AGENTS.md` and Multi-Provider Config](agents/agents-md-and-provider-files.md): universal `AGENTS.md`, single-source six-provider fan-out, empirical context budgets, and static hook trust boundaries.
- [Agent Skills, Lifecycle Hooks, Guardrails and MCP](agents/agent-skills-hooks-and-mcp.md): three-level `.agents/skills/` discovery, fingerprinted hook wrappers across six harnesses, fail-closed `[protected]` local and CI boundaries, CLI-first tooling over opt-in Streamable HTTP MCP, and static `agnix` linting.
- [Designing `AI_POLICY.md`, Attribution, DCO, and Anti-Slop](agents/ai-policy-and-dco.md): human-only DCO sign-off with verified bot exemptions, single-source `[disclosure]` sync, empty client `attribution` defaults, translation carve-outs, private security PoC gates, and graduated anti-slop escalation.
- [Agent Threat Model: Lethal Trifecta and Trust Boundaries](agents/agent-threat-model-and-prompt-injection.md): breaking private access + untrusted input + egress chains structurally across immutable local provider/hook/MCP configs, PR Unicode/MCP checks in `core:lint`, zero-SaaS `bullfrog` and `gh-aw` containers, and human-only DCO merge gates.
- [Agent Verification and Cloud Sandboxes](agents/agent-verification-and-cloud-sandboxes.md): executable `ubuntu:26.04` bare-container proofs (`agents:verify`), single-pass `agnix` + invisible-Unicode PR checks inside `core:lint`, TLS fail-fast cloud bootstrap, and zero-secret sandboxes fed by single-source block manifests.
- [AI-Native Documentation: `llms.txt` and Machine-Readable Sites](agents/ai-native-docs-and-llms-txt.md): index-first `llms.txt` v2 and full per-page Markdown exports without context-rot dumps, static `<link>` discovery vs. edge `Accept: text/markdown` negotiation, durable multi-version `.md` retention, and bounded trust for opt-in MCP doc servers.

## Tooling, Security and Quality

Why `mise` unifies every tool and verb across macOS and Linux, how OpenSSF OSPS Baseline L2 and supply-chain controls layer together, REUSE 3.3 licensing and minimal `NOTICE` attributions, formatting and linting choices, local hooks and Dev Containers, and the multi-tier testing strategy (`tooling/*`).

- [Unified Interface: `mise.toml`, Tool Pinning and Verbs](tooling/mise-and-standard-verbs.md): centralized `.config/mise/` tool pinning, multi-platform `mise.lock` v4 sidecars, offline lock and online `mise audit` gates, portable Bash 3.2 and PEP 723 tasks, and the universal verb contract.
- [Core Quality Stack: Format, Lint, Links and Prose](tooling/quality-formatting-and-linting-stack.md): single-binary native formatting and linting (`rumdl`, `yamlfmt` + `yamllint`, `tombi`, unified `oxfmt`/`oxlint`, `shfmt` + `ShellCheck`), `.editorconfig` and generator byte parity, hidden-directory `typos`, offline vs. weekly cached `lychee`, and blocking `Vale` prose checks across docs and community files.
- [Local DX: Git Hooks, Editor, Git Hygiene, and Dev Containers](tooling/git-hooks-editor-and-devcontainer.md): `prek` task delegation mirrored in CI `core-quality`, layered `.editorconfig` and declarative block-merged `.vscode/` hints, explicit `.gitattributes` / `.gitignore` / `.git-blame-ignore-revs` hygiene, and prebuild-ready `ubuntu-26.04` Dev Containers.
- [Security Policy, Security Insights, and OSPS Baseline](tooling/security-and-osps-baseline.md): coordinated disclosure SLAs and Safe Harbor, anti-slop private vulnerability intake (`min_length: 150`) with org defaults, Security Insights `v2.2.0` (`OSPS-SA-01`), version-pinned OSPS Baseline `v2026.08.28` (`L1`–`L3`), layered zero-SaaS scanners, and WebAuthn/OIDC auth hygiene.
- [End-to-End Supply-Chain Defense and SLSA](tooling/supply-chain-defense-in-depth.md): five linked containment boundaries from 7-day ingest cooldowns and script/source locks through checksum-locked `mise` and code lockfiles, zero-SaaS `bullfrog` egress and `cache-mode` CI tiers, OIDC publishing with SLSA `v1.2` Build L2 and SPDX 3.0/2.3 attestations onto Immutable Releases, and policy-pinned `gh attestation verify` checks.
- [Licensing, REUSE 3.3, SPDX and NOTICE](tooling/licensing-reuse-and-notices.md): three-layer licensing across REUSE 3.3 (`closest` precedence) with collective year-free headers, minimal Apache-2.0 Section 4(d) `NOTICE` separation from `THIRD_PARTY_LICENSES.txt` and SPDX SBOMs, polyglot artifact bundling (`PEP 639`, Cargo, npm, OCI, Tauri), and synchronized allowlist checks (`deny.toml` parity + non-blocking Python/JS warnings).
- [Testing Architecture, Coverage, Matrix and Examples](tooling/testing-strategy-and-examples.md): orthogonal tier × pathway separation with progressive `TEST_CADENCE` funnels (`pr` -> `main` -> `nightly` -> `weekly`) and monotonic `on_*` overrides, self-hosted advisory `diff-cover` + nightly baselines across Python/Rust/Web/Contract, zero-global-retry determinism, runnable multi-surface examples with `Sybil`, and NIST pairwise render matrices.

## GitHub Workflows and Automation

Supply-chain hardening for GitHub Actions, the staged CI pipeline, post-merge verification and previews, GitHub Agentic Workflows (`gh-aw`), OIDC release engineering with SLSA attestations, tool-agnostic dependency automation and cooldowns, scheduled hygiene, and repository settings as code (`workflows/*`).

- [GitHub Actions and Supply-Chain Hardening](workflows/workflow-architecture-and-security.md): empty top-level permissions, full-SHA pinning with `.github/workflows/actions.lock`, `$/` self-repository references, three-tier `cache-mode` trust, fork-safe `workflow_run`, open-source `bullfrog` egress blocking, and `jactionlint` / `zizmor` / API policy enforcement.
- [The Staged CI Pipeline and PR Gate](workflows/ci-pipeline-and-pr-checks.md): four-stage fail-fast `ci.yml` DAG (`quality`, `functional`, `build`, `e2e`) with artifact handoff, post-E2E `docs-build` embedded reports, `ubuntu-slim` barriers and API intake, two required checks (`ci-ok` and `pr | hygiene`), and fork-safe `workflow_run` reporting.
- [Post-Merge Verification, Failure Issues and Previews](workflows/post-merge-and-preview-workflows.md): loose rulesets paired with full `main.yml` runs, HEAD-SHA-guarded `ci-failure` issues, upward-only `0.5`-deadband coverage ratchets, and `noindex` human-only `gh-pages` previews (`queue: max`) with unprivileged Lighthouse CI.
- [Scheduled Hygiene, Nightly, Weekly and Security](workflows/scheduled-hygiene-and-security-workflows.md): off-`:00` schedules, non-hostile label-only `actions/stale`, idempotent cache/`gh-pages` pruning, `default_branch` nightly builds with `:nightly` `artifact-metadata: write`, weekly swap/link/corpus-cached fuzzing/`settings-drift`, and `security.yml` PR+weekly CodeQL matrix with fork-safe SARIF, `branch_protection_rule` Scorecard, and daily `core:security` scans.
- [CI Agents with GitHub Agentic Workflows (gh-aw)](workflows/agent-workflows.md): compiled `agent-*.lock.yml` isolation across AWF egress firewalls, `min-integrity` filtering with bounded pre-fetched logs, fail-closed `detection`, `safe_outputs` with Bots App CI triggers, default-on `agent-docs-sync` with 7-day pre-checks and `preview` labels, same-repo `agent-review` checks with toolchain setup, keyless `copilot-requests: write`, and clean `agent_workflows` opt-out.
- [Release Engineering and Trusted Publishing](workflows/release-workflows.md): tag-only zero-cache builds, role-scoped `bullfrog` egress allowlists and `enable-sudo: false`, SLSA v1.2 provenance, per-asset SPDX 3.0 sidecars and release-wide SPDX 2.3 SBOM attestations, human `release` approval (`prevent_self_review` for `council` or multi-reviewer teams), direct OIDC publishing with provenance across PyPI, crates.io, npm, and GHCR, Immutable Releases, `environment.url` and `$GITHUB_STEP_SUMMARY` reporting, and permanent break-glass `release-manual.yml`.
- [Dependency Automation, Cooldowns and Update Pipelines](workflows/dependency-automation.md): Copier `dependency_updater` selection (`renovate` | `dependabot` | `none`), dual-layer 7-day cooldowns across bots and `pnpm`/`uv`/`cargo`/`mise` with `minimumReleaseAgePackageManagerSync`, `timestamp-optional` rules with `pinDigest`/`copier` exemptions, read-only `$/setup` + `bullfrog` (`enable-sudo: false`) isolation in `dependencies.yml`, and `maintenance.yml` `"deps"` stale exemption.
- [Settings as Code, Rulesets, Labels and Bots App](workflows/github-settings-and-bots-app.md): `.github/settings.toml` + `repo:apply`, `integration_id = 15368` rulesets (`ci-ok` and `pr | hygiene`) with `pull_request` admin bypasses, `2026-03-10` Actions policies, zero-SaaS `bullfrog` weekly drift and supply-chain checks, `**/AGENTS.md` `CODEOWNERS` + `/codeowners/errors`, fork-safe `sync-labels` `workflow_run` labeling, and scoped `BOTS_APP_*` tokens.

## Blocks and Polyglot Stacks

Deep dives into each language, runtime, container, and application block: `python`, `docs`, `oci`, `rust`, `cli`, `python-ext`, `wasm`, `node`, `web`, `api` and `db`, `contract`, `notebooks`, and `desktop` (`blocks/*`).

- [The `docs` Block: Zensical, Diátaxis, and Modules](blocks/docs.md): seven-tab Diátaxis layout, single-source `docs:gen` and `api-autonav` generation, privacy-first asset bundling with consent-gated or zero-SaaS analytics, `mike` canonical versioning with `noindex` PR previews, and Stage 1 prose lint paired with single-build offline E2E checks.
- [The `python` Block: Packaging and Quality Gates](blocks/python.md): `src/` layout and virtual `uv` workspaces, PEP 639 SPDX licensing and PEP 735 dependency groups, committed `uv.lock` with 7-day `exclude-newer` cooldowns and offline drift checks, `hatchling` + `gitversioned` tag versioning, curated `ruff` rules and `ty` type checking, native Pytest 9 strictness with `Sybil` doc tests, and multi-stage wheel/OIDC PEP 740 release gates.
- [Python Runtime Patterns: Logging, Config, HTTP and CLI](blocks/python-runtime-patterns.md): silent `NullHandler` library boundaries paired with `RichHandler` and OpenTelemetry contrib bridges, frozen UTF-8 `pydantic-settings` models (`Settings` and `ApiSettings`), unified `httpx2` with safe redirect and byte-cap defaults plus `MockTransport` testing, pipe-safe `clig.dev` terminal streams, and idempotent `template:strip` demos.
