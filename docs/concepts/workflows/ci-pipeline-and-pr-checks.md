---
title: "The Staged CI Pipeline and PR Gate"
description: "Why markurtz/hello-agentic separates unprivileged PR validation from privileged reporting, chains four fail-fast stages in ci.yml, hands built artifacts to E2E tests, and embeds stage reports in docs."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# The Staged CI Pipeline and PR Gate

Pull-request pipelines break in predictable ways as repositories grow across languages, containers, and release targets: workflow-level path filters leave required status checks stuck pending forever, cross-OS test matrices start before a fast linter finishes, end-to-end jobs rebuild wheels or web bundles from scratch, fork pull requests trade away either security isolation or basic feedback, and fixing a typo in a PR title or description restarts the entire build.

`markurtz/hello-agentic` avoids those failure modes with four structural boundaries:

- **Trusted Task Execution Through `ci.yml`:** Pull requests, `main` pushes, and nightly builds all invoke one reusable four-stage `ci.yml` DAG (`quality` -> `functional` -> `build` -> `e2e`, followed by post-E2E `docs-build`) backed by pinned `mise` verbs so CI matches local `mise run check`.
- **No-Rebuild Artifact Handoff Across Stages:** Stage 3 (`build`) produces wheels, release binaries, static bundles, and verified container images once, then hands built artifacts directly to Stage 4 (`e2e`) and embeds Stage 1–4 JSON summaries and coverage reports into the generated documentation site (`docs/project/reports/`).
- **Two Orthogonal Required Checks (`ci-ok` and `pr | hygiene`):** `ci-ok` (`re-actors/alls-green` in `pr.yml`) aggregates live PR intake labels, DCO sign-off, API-based protected-path notices, read-only dependency review, and every `ci.yml` job, while standalone `pr-hygiene.yml` (`pr | hygiene` on `ubuntu-slim`) validates Conventional Commit titles and pull-request body sections independently so metadata edits never restart CI.
- **Fork-Safe Read/Write Isolation (`pr-report.yml`):** Untrusted `pull_request` workflows execute with top-level `permissions: {}` and zero fork secrets, while `workflow_run` reads sanitized numeric artifacts on the default branch to apply labels and update a single sticky PR comment.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Maintainers, platform engineers, and newcomers adopting or extending the CI architecture across `minimal`, `general`, `python`, and polyglot repositories.
> - **Core Files:** `.github/workflows/{pr,ci,pr-hygiene,pr-report}.yml`, `.github/filters.yml`, `.github/settings.toml`, `.github/actions/{setup,pr-info}/`, `includes/ci.jinja`, and `blocks/*/ci/{quality,functional,build,e2e,docs}.yml.jinja`.
> - **External Standards:** [OpenSSF OSPS Baseline](https://baseline.openssf.org/) (`OSPS-AC-03.01`, `OSPS-QA-03.01`, `OSPS-QA-06.01`, `OSPS-LE-01.01`, `OSPS-VM-05.03`), [Conventional Commits `1.0.0`](https://www.conventionalcommits.org/), [Developer Certificate of Origin `1.1`](https://developercertificate.org/), and SHA-pinned GitHub Actions.

## Why Naive PR Pipelines Stall or Waste Compute

Copying ad-hoc YAML into `.github/workflows/` works for a single package until four platform constraints collide:

- **Workflow-level path filters deadlock required checks:** When a workflow sets `on.pull_request.paths` and a change touches only Markdown, GitHub skips the entire workflow—leaving any required check declared inside it permanently Pending / Expected, as documented in [GitHub Docs on troubleshooting required status checks](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks).
- **Inline CI scripts drift from local developer runs:** Empirical study of open-source CI pipelines ([Hilton et al., ASE 2016](https://dl.acm.org/doi/10.1145/2970276.2970358)) shows environment and configuration drift is a top source of CI friction. Delegating every CI step to `mise` tasks eliminates "green locally, broken in CI" surprises.
- **Unordered execution and duplicate builds burn runner time:** Empirical test failure data ([Memon et al., ICSE 2017](https://research.google/pubs/taming-google-scale-continuous-testing/)) shows regressions cluster tightly around touched modules, yet unordered workflows launch multi-OS test matrices and container builds before cheap linters finish—or rebuild release artifacts a second time just to test them.
- **Unsafe triggers and frozen payloads break security and re-runs:** Running untrusted PR code with write permissions risks secret exfiltration, prompting [GitHub's default `pull_request_target` restriction](https://github.blog/changelog/2026-11-02-pull_request_target-blocked-by-default-december-2/). Meanwhile, [GitHub Docs on workflow re-runs](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs) note that re-runs replay the stale event payload from push time rather than newly added PR labels.

## End-to-End Workflow Topology and Triggers

Every GitHub Actions workflow in this layout separates cleanly along three axes: **trust boundary** (untrusted read-only PR code vs. default-branch writers), **trigger cadence** (metadata edit vs. code push/PR vs. merge queue vs. schedule), and **required-check contract** (required checks never use workflow-level `paths:` filters).

```mermaid
flowchart LR
    prEv["PR or Merge Group"] --> prYml["pr.yml - Intake, Dep Review, ci-ok"]
    prEv --> prHyg["pr-hygiene.yml - pr hygiene Check"]
    prYml --> ciYml["ci.yml - 4-Stage Pipeline and Docs"]
    prYml --> wfRep["workflow_run Not Cancelled"] --> prRep["pr-report.yml - Labels and Comment"]
    prYml --> wfPrev["workflow_run Success Same-Repo Human"] --> prev["previews.yml - Pages Previews"]
    mainEv["Push main or Nightly"] --> mainNight["main.yml and nightly.yml"] --> ciYml
    prEv --> secYml["security.yml - CodeQL, Scorecard, Daily Scans"]
    mainEv --> secYml
    genEv["Manual Re-Run ci:full or Weekly"] --> genYml["generator.yml - Render Matrix"]
```

| Workflow | Trigger Contract | Token and Cache Posture | Required Check | Role |
| :--- | :--- | :--- | :--- | :--- |
| **`pr.yml`** | `pull_request` (`opened`, `synchronize`, `reopened`) + `merge_group` | Top-level `permissions: {}`; `cache-mode: read`; zero fork secrets | **`ci-ok`** | Live intake checks, dependency review, `ci.yml` orchestration, and `ci-ok` gate |
| **`ci.yml`** | `workflow_call` (`full`, `matrix`, `cache`, `coverage`, `cadence`) | Inherits caller token and cache mode; `environment:` only on called jobs | Via caller | Path-filtered 4-stage verification pipeline, `TEST_CADENCE` test filtering, and post-E2E `docs-build` |
| **`pr-hygiene.yml`** | `pull_request` (`opened`, `edited`, `reopened`, `synchronize`) + `merge_group` | `pull-requests: read`; `cache-mode: none`; no checkout | **`pr \| hygiene`** | Validates Conventional Commit title plus required PR template sections independently |
| **`pr-report.yml`** | `workflow_run` (`workflows: [pr]`, `completed`, not `cancelled`) | Default-branch checkout; `issues: write`, `pull-requests: write` | No | Applies `block:*` and `needs-human` labels and updates `<!-- pr-report -->` comment |
| **`agents-verify.yml`** | Weekly (`37 8 * * 0`), `.copier-answers.yml` push, `workflow_dispatch` | `verify` uses `cache-mode: none`; `agnix` uses `bullfrog` `audit` + default-branch SARIF | No | Weekly bare-container readiness proof and Code Scanning SARIF upload |
| **`main.yml` / `nightly.yml` / `security.yml`** | `push: [main]`, `pull_request` (`security`), `branch_protection_rule`, crons | `main` writes caches; `nightly` publish and Scorecard use `cache-mode: none` | N/A | Full `ci.yml` verification, dev/nightly deploys, coverage ratchets, CodeQL, Scorecard, scans |

Pull-request checks for agent instructions, Unicode, skills, MCP, and `agnix` run once inside `pr.yml`'s `quality | core` (`core:lint`) job (`ci-ok`), keeping [`agents-verify.yml`](../agents/agent-verification-and-cloud-sandboxes.md) dedicated to weekly bare-container readiness proofs and default-branch Code Scanning SARIF uploads. Meanwhile, both `main.yml` and `nightly.yml` reuse `ci.yml` with `inputs.full: true` within [GitHub's reusable workflow nesting limits](https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows) so `main` and PRs never diverge.

## Inside the Four-Stage Pipeline (`ci.yml`)

Keeping every block check behind `ci.yml` guarantees pull requests run the exact same `mise` tasks contributors run locally via `$/.github/actions/setup`. Each stage collects lightweight `report-<stage>-<job>.json` summaries under `if: always()` and passes built artifacts forward to downstream consumers.

```mermaid
flowchart LR
    in["pr.yml Stage 0 - live labels, dco, api protected-paths, dep-review"] --> chg["ci.yml changes - dorny paths-filter"]
    chg --> s1["Stage 1 quality - core and block linters, types, security"]
    s1 --> g1["stage-quality - ubuntu-slim gate"]
    g1 --> s2["Stage 2 functional - tests, rust-compat and semver, cov, JUnit on fail"]
    s2 --> g2["stage-functional - ubuntu-slim gate"]
    g2 --> s3["Stage 3 build - dist artifacts, size-limit, image self-checks"]
    s3 --> g3["stage-build - ubuntu-slim gate"]
    g3 --> s4["Stage 4 e2e - python cli web dist tests, db, full examples"]
    s4 --> g4["stage-e2e - ubuntu-slim gate"]
    g4 --> docs["docs-build - embeds Stage 1-4 reports into site"]
    in --> ok["ci-ok aggregator - Required Check"]
    g4 --> ok
    docs --> ok
    hyg["pr-hygiene.yml - Required Check pr hygiene"] --> rs["Main and Release Rulesets"]
    ok --> rs
```

### In-Workflow Path Filtering and Dependency Expansion (`changes`)

The `changes` planner runs [`dorny/paths-filter`](https://github.com/dorny/paths-filter/releases) (`v4.0.3`, pinned by full commit SHA) against `.github/filters.yml` whenever `!inputs.full`:

1. **Transitive block dependencies:** `mise run repo:gen` computes `.github/filters.yml` from `.config/blocks.toml` (`requires`), pairing `SHARED_PATHS` and `CORE_WATCH` with upstream dependencies so changing a shared library automatically re-tests downstream packages, bindings, and container images.
2. **Shallow checkout boundary:** With `fetch-depth: 1`, `dorny/paths-filter` calls the GitHub Pull Requests API (`listFiles`, capped at `3,000` files per PR) instead of fetching full git history. Maintainers can apply the `ci:full` label (or touch shared config files) to set `inputs.full = true` whenever a large refactor needs full coverage.
3. **Uniform job gating (`ci.when(...)`):** Core repo-wide jobs run on every PR; package jobs gate on `ci.when("<block>", ...)` so untouched blocks report `skipped` cleanly without blocking `ci-ok`.

### Stage Breakdown and Build-to-E2E Artifact Handoff

`template/.github/workflows/ci.yml.jinja` renders only the stages (`["quality", "functional", "build", "e2e"]`) that contain enabled jobs, followed optionally by `docs-build`:

- **Stage 1 (`quality`):** Fast static analysis, formatting, license/derived checks, and source/dependency security scans run first: `core-quality` (`core:format --check`, `core:lint`, `SKIP=format,check-fast,gitleaks prek run -c .pre-commit-config.yaml --all-files`), `core-security` (`core:security`, `repo:lock-actions --verify`), `core-derived` (`mise run gen --check`), `docs-quality` (`mise run docs:lint`), and per-block format, lint, type, and security/license jobs (`python-quality` includes `python:security`, `rust-quality` includes `rust:security` via `cargo-deny`, and `node-quality` includes `node:security`).
- **Stage 2 (`functional`):** Cadence-filtered unit, integration, documentation snippet (`python:test-docs`), and MSRV + `--feature-powerset` compatibility plus tag-baseline SemVer (`rust-compat`, running `rust:compat` and `rust:semver`) checks via `TEST_CADENCE`, plus PR changed-line unit coverage (`diff-cover` on `python-test`, `api-test`, `python-ext-test`, `rust-test`, `web-test`, and `contract-test`) and nightly full-suite coverage (`python-cov`, `rust-cov`, `web-cov`, `contract-cov` gated on `inputs.coverage`). Failed test matrices upload JUnit XML artifacts (`junit-*`, `retention-days: 14`) while `ci.flaky_summary` surfaces retried tests in `$GITHUB_STEP_SUMMARY`.
- **Stage 3 (`build`):** Produces release artifacts once on pinned runners (`ubuntu-26.04`) and validates built assets in place where checks verify the artifact itself rather than standalone behavioral flows:
  - `python-build` uploads `python-dist` (`retention-days: 1`); `cli-build` builds release archives and stages the binary as `cli-dist` (`retention-days: 1`); `web-build` verifies `size-limit` budgets and uploads `web-out` (`retention-days: 1`, including local-API E2E config when `contract` + `db` are active).
  - `rust-build`, `python-ext-build` (plus full-matrix `python-ext-wheels`), `wasm-build` (`npm publish --dry-run`), and `desktop-build` (`pyo3=false`, expanding across macOS/Windows on `os`/`full` matrices with `.deb` bundling on Linux x64) verify native artifacts.
  - `oci-build` and `api-build` run build-self verification (`oci:test-e2e`, `api:test-e2e`, and `oci:security`) inside Stage 3 directly against the locally loaded container daemon so multi-hundred-MB images stay in-memory instead of crossing artifact storage.
- **Stage 4 (`e2e`):** Behavioral E2E tests download Stage 3 build artifacts without compiling application code again:
  - `python-test-e2e` downloads `python-dist` and runs `python:test-e2e` against the built wheel; `examples` (when `inputs.full`) consumes the same wheel cleanly.
  - `cli-test-e2e` downloads `cli-dist` and exercises the release binary directly via `CLI_BIN`.
  - `web-test-e2e` downloads `web-out`, runs Playwright + `axe` accessibility tests with `WEB_E2E_SKIP_BUILD=1`, runs Lighthouse CI (`lhci autorun --collect.staticDistDir=./out`) against the static bundle, and archives `playwright-report` (on failure) and `lighthouse` (`14d`).
  - `db-test-e2e` executes forward/rollback migration checks and `apps/api/tests` against ephemeral Postgres when `DHI_TOKEN` is configured.
- **Post-E2E Documentation & Embedded Reports (`docs-build`):** Runs after `stage-e2e` whenever docs or API/library inputs changed, restores the content-hashed `.cache` (keyed on `zensical.toml` and `docs/**/*.md`), downloads every compact `report-*` summary JSON (`1d` handoff) and optional `coverage-*` payload into `.reports/` (falling back cleanly to `.coverage-baseline.json` when full coverage ran nightly), renders the live summary into `docs/project/reports/` once via `mise run docs:build`, verifies local links and heading anchors against that final `site/` (`DOCS_E2E_SKIP_BUILD=1 mise run docs:test-e2e`), and uploads the `site` artifact (`14d`) for `previews.yml`, `main.yml` (`docs-dev`), and `release.yml`.

### Fail-Fast Barriers and Empty-Stage Skipping

Each boundary inserts a tiny `stage-<stage>` barrier running `exit 1` on `ubuntu-slim` (`1 vCPU / 5 GB RAM / 14 GB SSD`, no checkout or egress overhead):

- In [GitHub Actions expressions](https://docs.github.com/en/actions/reference/workflows-and-actions/expressions), an unguarded `if:` implies `success()`—which unexpectedly **skips** downstream jobs whenever any `needs:` job was path-filtered. Conversely, `if: always()` forces later barriers to fail loudly after Stage 1 already aborted.
- Every `stage-<stage>` gate instead combines three guards: `!cancelled()`, inductive prior-stage health (`needs.changes.result == 'success'` and every prior `stage-*` is `success` or `skipped`), and at least one executed member (`needs.<job>.result != 'skipped' || ...`). Downstream block jobs and `docs-build` share the exact same inductive guard via `ci.guard_expr()` inside `ci.when(...)`: when an entire stage is out of scope for a PR, its `stage-*` barrier skips cleanly and downstream docs or later stages still proceed, while any real failure in an earlier stage halts every remaining job immediately.

## The PR Gate (`pr.yml`) and Holistic PR Hygiene Gate (`pr-hygiene.yml`)

Repository settings in `.github/settings.toml` enforce linear squash merges (`squash_merge_commit_title = "PR_TITLE"`, `squash_merge_commit_message = "PR_BODY"`), set `strict = false` (paired with full post-merge `main.yml` runs), and require just two checks on `main` and `release/*` rulesets: `["ci-ok", "pr | hygiene"]`.

### Why `pr | hygiene` Runs Independently of `ci-ok`

Because squash merges copy both `PR_TITLE` and `PR_BODY` onto `main`, changelog quality and auditability depend on pull-request metadata as much as commit titles. Running `pr-hygiene.yml` on `ubuntu-slim` with `pull-requests: read` and `cache-mode: none` validates two rules outside `ci.yml`:

1. **Conventional Commit title (all PRs):** Checks [Conventional Commits `1.0.0`](https://www.conventionalcommits.org/) syntax using single-source `ci.title_types` and `ci.title_scopes` (always accepting scopes matching enabled blocks, `deps`, `ci`, `docs`, and `release`).
2. **Pull-request body hygiene & test-companion notice (human PRs):** Verifies non-empty `## Description`, checked boxes in `## Type of Change` and `## Use of AI`, completed `## Agent Work` verification fields when AI disclosure is checked, and `## Migration` details on breaking (`!:` / `BREAKING CHANGE`) pull requests, while exempting verified `[bot]` authors from interactive template prompts and emitting a non-blocking notice if production source files changed without accompanying test updates.

Decoupling `pr | hygiene` from `pr.yml` ensures fixing a title typo or filling out a missing PR section turns green in seconds without cancelling or re-running test matrices. On `merge_group`, `pr-hygiene` skips cleanly (`if: github.event_name == 'pull_request'`), which GitHub rulesets treat as passing since the PR was checked before queueing.

### Intake Jobs, Runner Isolation, and `ci-ok`

Inside `pr.yml`, four parallel intake jobs run alongside `ci.yml` before `ci-ok` evaluates `if: always()`:

1. **`labels` (`ubuntu-slim`):** Queries `gh api` live for `ci:full` and `ci:full-os` labels (routing `cadence=nightly` on `ci:full` and `cadence=main` on `merge_group`) so adding a label and clicking re-run takes effect immediately instead of replaying stale push-time webhook JSON.
2. **`dco` (`ubuntu-slim`):** Verifies human commits carry a valid [DCO `1.1`](https://developercertificate.org/) `Signed-off-by:` trailer (allowing cryptographically verified collaborator/bot commits to pass until squash merge sign-off) and emits an annotation pointing `Co-authored-by:` AI trailers toward `Assisted-by:`.
3. **`protected-paths` (`ubuntu-slim`):** Calls GitHub's PR files endpoint (`--paginate`) and reads `.config/agents.toml` directly from the default branch via API—requiring neither git checkout nor VM boot—and emits `::notice file=...` warnings when a PR touches `[protected] paths` or `[protected] review`.
4. **`dependency-review` (`ubuntu-latest`):** Executes SHA-pinned `actions/dependency-review-action` with `contents: read` (enabled on public repos or when `vars.DEPENDENCY_REVIEW_ENABLED == 'true'`), writing license/vulnerability summaries into `$GITHUB_STEP_SUMMARY` so fork PRs get identical feedback without `pull-requests: write`.
5. **`ci-ok` (`ubuntu-slim`):** Evaluates [`re-actors/alls-green`](https://github.com/re-actors/alls-green/releases/tag/v1.3.0) (`v1.3.0`), failing on any error or cancellation and allowing skips only for `dco, protected-paths, dependency-review` (covering `merge_group` events and private repos without Advanced Security).

Linux VM jobs that check out code (`changes`, block checks, `dependency-review`) initialize open-source [`bullfrogsec/bullfrog`](https://github.com/bullfrogsec/bullfrog) (`v0.11.1`, `egress-policy: audit`) with zero external SaaS tokens, while pure metadata/barrier jobs (`ubuntu-slim`) omit it for sub-minute startup. `pr.yml` also uses attempt-aware concurrency (`run_attempt == 1` vs `run_attempt > 1`) and runs on Draft pull requests so automated agent and bot PRs prove green before requesting review.

## Fork-Safe PR Reporting (`pr-report.yml`) and Native Feedback Channels

Because `pr.yml` holds no write permissions, mutating PR labels (`block:<name>`, `needs-human`) and updating one sticky `<!-- pr-report -->` comment happen separately inside `pr-report.yml` (`workflow_run`, skipping `conclusion == 'cancelled'` so force-pushes never clobber prior feedback with fake failures). `pr-report.yml` checks out the default branch, inspects PR metadata via `$/.github/actions/pr-info`, and advertises `/pr-<n>/` preview URLs only for same-repo human PRs or bot PRs carrying the `preview` label (directing forks and unlabeled bots to the `site` artifact).

Across workflows, feedback flows through GitHub's built-in channels plus the docs report page:

| Channel | Emitted By | Purpose |
| :--- | :--- | :--- |
| **Required Checks** | `pr.yml` (`ci-ok`), `pr-hygiene.yml` (`pr \| hygiene`) | Binary merge readiness plus `<stage> \| <block>` drill-downs |
| **`$GITHUB_STEP_SUMMARY`** | Unit diff coverage, nightly coverage, `ci.flaky_summary`, `dependency-review`, `lighthouse` | Changed-line and nightly coverage tables, flaky retries, Lighthouse scores, and dependency diffs |
| **Inline Annotations** | `dco`, `protected-paths`, `pr-hygiene` test reminder, missing `dhi` notices, `flaky_summary` | Exact file/commit policy diagnostics inside the PR diff |
| **Bounded Artifacts & Reports** | Stages 1–4 (`report-*`, `*-dist`, `web-out` at `1d`; JUnit, `lighthouse`, `site`, nightly `coverage-*` at `14d`) | Fast intra-run handoffs (`1d`), docs report embedding, and 14-day failure/audit archives |
| **Sticky PR Comment & Labels** | `pr-report.yml` | Consolidated status, preview link or artifact guidance, and `block:*` triage labels |
| **Environment URLs & Security** | `previews.yml`, `main.yml`, `release.yml`, `security.yml` | Live preview/registry links, CodeQL SARIF alerts, and `ci-failure` issues |

## Design Trade-Offs and Adopting or Extending This Pattern

Comparing peer workflows ([`astral-sh/uv`](https://github.com/astral-sh/uv/blob/main/.github/workflows/ci.yml), [`tokio-rs/tokio`](https://github.com/tokio-rs/tokio/blob/master/.github/workflows/ci.yml), [`biomejs/biome`](https://github.com/biomejs/biome/blob/main/.github/workflows/pull_request.yml), and [`jdx/mise`](https://github.com/jdx/mise/tree/main/.github/workflows)) highlights the core trade-offs behind this setup:

| Design Choice | Adopted Pattern | Alternative | Trade-Off Rationale |
| :--- | :--- | :--- | :--- |
| **Global stage barriers** | Four sequential `stage-*` gates + post-E2E `docs-build` | Independent per-block pipelines or 100+ individual job rules | Halts expensive multi-OS matrices whenever *any* fast linter fails (`tokio` style); empty stages skip transitively without deadlocking. |
| **Build vs. E2E split** | Stage 3 `build` hands `*-dist` and `web-out` to Stage 4 `e2e`; container `oci`/`api` verify self-loaded images in `build` | Compiling twice or exporting huge OCI tarballs across jobs | Eliminates duplicate wheel/binary/Next.js builds while keeping Docker daemon checks local to the build runner. |
| **Decoupled `pr \| hygiene`** | Two checks (`ci-ok` + `pr \| hygiene` on `ubuntu-slim`) | Single `ci-ok` requiring `actions: write` re-runs | Lets PR authors fix titles, `## Description`, or `## Agent Work` fields in seconds without fork token limitations. |
| **API-only slim metadata jobs** | `labels`, `dco`, `protected-paths`, `pr-hygiene` run on `ubuntu-slim` without checkout | Full VM boot + `actions/checkout` on every metadata job | Saves runner startup latency and keeps untrusted PR branches completely off disk for metadata checks. |

> [!TIP]
> **When to Relax Global Barriers**
>
> Large monorepos where unrelated stacks rarely share releases can drop `stage-*` dependencies on non-overlapping blocks (such as letting `docs-build` depend only on `changes` + `stage-quality`) while keeping `ci-ok` (`alls-green`) as the single branch-protection aggregator.

### Adopting Outside `markurtz/hello-agentic`

You can lift this pattern into any GitHub Actions repository without Copier:

1. **Wrap every CI step in one local task runner** (`mise`, `just`, or `make`) so PR jobs test the exact commands developers run locally.
2. **Place `changes` (`dorny/paths-filter`) inside a single workflow behind an `alls-green` aggregator (`ci-ok`)**, never in `on.pull_request.paths` on required checks, and pair an inductive `stage-*` skip guard (`success` or `skipped`) so untouched stages never break downstream checks.
3. **Move title and PR template validation into a standalone `pull_request` + `merge_group` workflow (`pull-requests: read`)** so metadata edits never restart builds.
4. **Separate build-self checks (`size-limit`, container smoke/security scans) from artifact-consuming E2E jobs (`wheels`, release binaries, static sites)** using compact `upload-artifact` / `download-artifact` handoffs, and isolate PR side effects (labels, sticky comments) in a default-branch `workflow_run`.

### Extending Internally in `markurtz/hello-agentic`

Inside generated repositories or template forks, extensions snap directly onto existing extension points:

- **Adding a job to Stage 1–4:** Drop `<block>/ci/{quality,functional,build,e2e}.yml.jinja`, gate on `ci.when("<block>", ...)`, end with `ci.report_step("<stage>", "<job-name>")`, and pass required artifacts (`upload-artifact` / `download-artifact`) between `build` and `e2e`. `ci.yml.jinja` discovers the stage file and wires `stage-*` barriers automatically.
- **Adjusting PR hygiene rules:** Tune `ci.title_types` / `ci.title_scopes` in `includes/ci.jinja` or extend section rules in `template/.github/workflows/pr-hygiene.yml.jinja` (matching headings in `.github/PULL_REQUEST_TEMPLATE.md`) and run `mise run self` + `mise run gen`.
- **Enabling private repo Dependency Review:** Set repository variable `DEPENDENCY_REVIEW_ENABLED = 'true'` after enabling GitHub Advanced Security so `pr | dependency review` activates automatically.

## Verification and Enforcement

Generator tests in `tests/integration/` and `tests/unit/` verify these workflow contracts across `minimal`, `general`, `python`, and `polyglot` renders:

- **Gate & Ruleset Parity (`tests/integration/test_github_files.py`, `test_render_structure.py`):** Confirms `ci-ok` covers every `pr.yml` job (`labels`, `dco`, `protected-paths`, `dependency-review`, `ci`), `pr-hygiene.yml` runs read-only with `cache-mode: none` on `ubuntu-slim`, `protected-paths` requires no checkout, `stage-quality` -> `stage-functional` -> `stage-build` -> `stage-e2e` chain transitively ahead of `docs-build`, and `.github/settings.toml` requires `["ci-ok", "pr | hygiene"]` with `strict = false`.
- **Supply-Chain & Static Analysis (`mise run check`):** Enforces `jactionlint`, `zizmor`, full-SHA pinning, `bullfrog` egress firewalls on Linux checkout jobs, `permissions: {}` defaults, and zero drift via `mise run self --check`.

## See Also and References

- **Repository architecture and workflow guides:** [GitHub Actions and Supply-Chain Hardening](workflow-architecture-and-security.md) · [Post-Merge Verification, Failure Issues and Previews](post-merge-and-preview-workflows.md) · [Scheduled Hygiene, Nightly, Weekly and Security](scheduled-hygiene-and-security-workflows.md) · [Testing Architecture, Coverage, Matrix and Examples](../tooling/testing-strategy-and-examples.md) · [CI Agents with GitHub Agentic Workflows (`gh-aw`)](agent-workflows.md) · [Designing `AI_POLICY.md`, Attribution, DCO, and Anti-Slop](../agents/ai-policy-and-dco.md) · [Release Engineering and Trusted Publishing](release-workflows.md) · [Settings as Code, Rulesets, Labels and Bots App](github-settings-and-bots-app.md) · [Designing `CONTRIBUTING.md`, Issue Forms, and PRs](../files/contributing-and-pr-experience.md) · [Security Baseline](../../project/security-baseline.md) · [Architecture Overview](../../project/architecture.md)
- **External specifications:** [GitHub Docs: Troubleshooting Required Status Checks](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks) · [GitHub Security Lab: Preventing Pwn Requests](https://securitylab.github.com/resources/github-actions-preventing-pwn-requests) · [OpenSSF OSPS Baseline](https://baseline.openssf.org/) · [Conventional Commits `1.0.0`](https://www.conventionalcommits.org/) · [`re-actors/alls-green`](https://github.com/re-actors/alls-green/releases/tag/v1.3.0)
