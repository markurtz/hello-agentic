---
title: "Scheduled Hygiene, Nightly, Weekly and Security"
description: "Why repositories still decay between pull requests, and how four lightweight time-driven workflows handle cleanup, full-matrix coverage, deep checks, and continuous security with zero SaaS lock-in."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Scheduled Hygiene, Nightly, Weekly and Security

Pull-request pipelines validate what contributors just edited, not what decays around the repository while it sits quiet: newly disclosed CVEs against unchanged lockfiles, rotted external URLs, LRU-thrashed Actions caches, growing preview branches, idle issue queues, and out-of-band ruleset drift. Running all of those sweeps inside every pull request would stall merges for tens of minutes; omitting them leaves security and operational hygiene to ad-hoc memory. `markurtz/hello-agentic` resolves this tension by separating time-driven automation into four concise, single-purpose workflows — `maintenance.yml`, `nightly.yml`, `weekly.yml`, and `security.yml` — built purely on native GitHub controls and open-source CLIs without external SaaS dashboards.

- **Lightweight by design:** Zero-checkout API checks run on fast `ubuntu-slim` containers with `cache-mode: none`, write jobs use open-source `bullfrogsec/bullfrog` host firewalls with zero external telemetry, and every cron runs off the top of the hour (`:00`) to dodge scheduler contention.
- **Focused cadence separation:** `maintenance.yml` bounds caches, previews, and idle queues without alienating contributors; `nightly.yml` skips unchanged branches while running full cross-OS matrices and bidirectional coverage baselines; `weekly.yml` exercises fallback tools, external links, network examples, cached fuzz corpora, and settings drift; and `security.yml` pairs PR/weekly CodeQL with daily commit-independent dependency and secret scanning.
- **Reusable anywhere:** Every pattern maps directly onto standard GitHub Actions triggers, permissions, cache isolation, and native job summaries (`$GITHUB_STEP_SUMMARY`) so teams can adopt individual workflows outside `markurtz/hello-agentic` or extend them internally.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Contributors, maintainers, and platform engineers onboarding onto scheduled CI/CD workflows or adapting time-driven security and hygiene patterns in their own repositories.
> - **Core Workflows and Configs:** `.github/workflows/{maintenance,nightly,weekly,security,agents-verify}.yml`, `includes/ci.jinja`, `.github/actions/ci-failure/action.yml`, `.github/settings.toml`, `.config/mise/tasks/{core/security,core/coverage-baseline,core/test-int,docs/prune,repo/pr}`, `docs/project/security-baseline.md`, and `tests/integration/test_github_files.py`.
> - **Reference Standards:** [OpenSSF OSPS Baseline `v2026.08.28`](https://baseline.openssf.org/versions/2026-08-28) (`OSPS-AC-04.01`, `OSPS-BR-07.01`, `OSPS-VM-05.03`, `OSPS-VM-06.02`) and [OpenSSF Scorecard (`v5.7.0`)](https://github.com/ossf/scorecard/blob/main/checks/raw/fuzzing.go).

## Why Event-Driven Repositories Still Decay Over Time

Even when pull requests and trunk merges are consistently green, five slow failures emerge purely from the passage of time:

- **Top-of-hour cron drops and 60-day pauses:** As documented in [GitHub's workflow events reference](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows), schedules firing at minute `:00` hit peak global runner queues and risk dropped runs, cron triggers always evaluate the default branch rather than feature branches, and public repositories automatically disable scheduled workflows after **60 days without repository activity**.
- **Vulnerabilities emerge without code commits:** Public advisory databases (OSV, RustSec, NVD) publish new CVEs daily regardless of trunk activity. Coupling vulnerability scans strictly to commit pushes leaves quiet repositories un-checked until the next change lands. Meanwhile, supply-chain attacks such as [`CVE-2025-30066`](https://github.com/advisories/GHSA-mrrh-fwg8-r2c3) against `tj-actions/changed-files` and [`CVE-2026-33634`](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23) against `aquasecurity/trivy-action` show why security workflows must invoke SHA-pinned CLIs (`core:security`) and enforce runtime egress controls rather than trusting mutable action tags.
- **Unbounded caches and preview history break limits:** GitHub's [Actions dependency caching reference](https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching) caps repositories at **10 GB** with LRU thrashing and 7-day unused eviction, while [`Cacheract`](https://github.com/AdnaneKhan/Cacheract) research proves untrusted branches can poison shared build keys unless privileged jobs disable cache access via [GitHub's `cache-mode`](https://github.blog/changelog/2026-09-10-control-github-actions-cache-access-with-cache-mode/). Likewise, [GitHub Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) cap sites and backing branches at **1 GB**, causing accumulated PR preview commits on `gh-pages` to hit deploy failures unless pruned and periodically compacted.
- **Aggressive stale auto-closing drives contributor churn:** An empirical study across 20 open-source projects ([Khatoonabadi et al., `arXiv:2305.18150`](https://arxiv.org/abs/2305.18150)) observed short-term backlog drops followed by measurable declines in active contributors when maintainers relied on automatic issue closing. Leaving `actions/stale` defaults (`exempt-draft-pr: false`, `operations-per-run: 30`) also sweeps in active draft PRs and throttles large issue trackers.
- **Network-bound and stateful checks stall pull requests when misplaced:** External HTTP link checks suffer third-party rate limits, live example runs pull remote package registries, and [`cargo-fuzz`](https://github.com/rust-fuzz/cargo-fuzz/releases/tag/0.13.2) loses coverage whenever weekly runs restart without an existing corpus. Keeping those checks out of pull requests keeps contributor feedback fast and deterministic.

## How the Four Scheduled Workflows Fit Together

Rather than bundling unrelated cron tasks into a single script, time-driven automation splits along cadence, runner weight, and privilege boundary, feeding into GitHub's built-in reporting channels:

```mermaid
flowchart LR
    events["Off-:00 Crons, PR Close, and Ruleset Events"] --> maint["maintenance.yml - Cache/Pages Hygiene and Label-Only Stale"]
    events --> nightly["nightly.yml - Slim Freshness, Full Matrix, Coverage Baseline, OCI"]
    events --> weekly["weekly.yml - Swaps, Links, Examples, Cached Fuzz, Settings Drift"]
    events --> sec["security.yml - CodeQL Matrix, Scorecard, Daily 5-CLI Scans"]
    nightly --> ciCall["Calls ci.yml with full true, matrix full, coverage true"]
    maint --> sinks["Step Summaries, SARIF, Issues, Skip-Guarded ci-failure"]
    nightly --> sinks
    weekly --> sinks
    sec --> sinks
    sinks --> agentFix["agent-ci-fix Bounded Remediation PR"]
```

| Workflow | Trigger Schedule & Events | Runner & Cache Boundary | Core Responsibilities |
| :--- | :--- | :--- | :--- |
| **`maintenance.yml`** | Daily `13 5 * * *`, Jan 2 `19 9 2 1 *`, `pull_request: [closed]`, `workflow_dispatch` | `ubuntu-slim` + `cache-mode: none` on `cleanup-pr` & `policy-review`; VM `bullfrog` `block` (`enable-sudo: false`) + `cache-mode: none` + `queue: max` on `cleanup-daily` & `pages-reset` | Evicts closed-PR caches, guards `gh-pages` preview cleanup without `pull_request_target`, marks stale items non-hostilely, files annual policy reviews, resets `gh-pages` safely |
| **`nightly.yml`** | Daily `23 6 * * *`, `workflow_dispatch` (`force`) | `ubuntu-slim` + `cache-mode: none` on `freshness`; calls `ci.yml` (`cache: read`); VM `bullfrog` `block` + `cache-mode: none` on `coverage-baseline` & `:nightly` OCI | Skips unchanged default branches, exercises 4-OS / full-version matrices + full coverage (`coverage: true`, `cadence: nightly`), updates `.coverage-baseline.json` bidirectionally (`python`, `rust`, `web`, `contract`), publishes signed `:nightly` OCI |
| **`weekly.yml`** | Sunday `29 7 * * 0`, `workflow_dispatch` | VM `bullfrog` `audit` on checks (`ci.main_cache` for `.cache/lychee-site.cache` & `fuzz/corpus/`); VM `bullfrog` `block` (`enable-sudo: false`) + `cache-mode: none` on `settings-drift` | Tests active `[[swap]]` fallback tools, runs `TEST_CADENCE=weekly` unit/int suites (`on_weekly` included), validates external links and `--network` examples, fuzzes Rust targets (`14d` crash artifacts), audits live repo settings drift |
| **`security.yml`** | `pull_request` (`paths-ignore`), `push: [main]`, `branch_protection_rule`, Mon `31 5 * * 1`, Daily `41 5 * * *`, `workflow_dispatch` | `permissions: {}`; fork-safe `upload: never` on CodeQL PR runs; `scorecard` sets `cache-mode: none`; `scans` runs 5-CLI `core:security` daily | Runs single-language CodeQL (`build-mode: none`), refreshes OpenSSF Scorecard on ruleset edits/schedule, runs full-history secret & CVE scans daily |

Inside those workflows, jobs follow a clean lifecycle tailored to whether they run an API check or check out code:

1. **Right-sized runner and isolation:** Pure GitHub API / `gh` CLI jobs (`cleanup-pr`, `policy-review`, `freshness`) run on lightweight `ubuntu-slim` containers with `cache-mode: none` and zero checkout. VM jobs that check out code or build toolchains start with open-source `bullfrogsec/bullfrog` (`audit` for dynamic external sweeps, or `block` + `dns-policy: allowed-domains-only` + `enable-sudo: false` + `cache-mode: none` on write/publish jobs).
2. **Explicit gating and no-credential checkouts:** Sub-jobs filter cleanly on cron/dispatch inputs (`freshness`, `branches/gh-pages` checks) and run `actions/checkout` with `persist-credentials: false` (`fetch-depth: 0` strictly where git history scanning requires it).
3. **Scoped caches vs. hermetically isolated writes:** Only weekly read-only external sweeps (`docs:links-external` `.cache/lychee-site.cache`, `rust:fuzz` `fuzz/corpus/`) write `main`-scoped caches via `ci.main_cache`; publishing, release-adjacent, and governance jobs forbid cache reads and writes (`cache-mode: none`).
4. **Local-parity task execution and unified reporting:** Jobs invoke the same `mise run <block>:<verb>` tasks developers run locally or pinned official actions, writing Markdown verdicts to [`$GITHUB_STEP_SUMMARY`](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-commands), Code Scanning SARIF, or idempotent single-issue trackers (`settings-drift`, `Yearly policy review <year>`), closing with `ci.failure_notice(..., skip_if=...)` so no-op or partial paths never silence an active `ci-failure` incident.

*(Cross-workflow parity note: sibling onboarding verification [`agents-verify.yml`](../agents/agent-verification-and-cloud-sandboxes.md) also staggers its weekly container cron off `:00` at `37 8 * * 0` for the same scheduler-reliability reason.)*

## Repository Hygiene (`maintenance.yml`)

`maintenance.yml` consolidates ephemeral storage pruning and non-hostile backlog care under top-level `permissions: {}`, scheduled off-hour at `13 5 * * *` (daily) and `19 9 2 1 *` (annual January review):

- **Safe closed-PR cleanup without `pull_request_target` (`cleanup-pr` & `cleanup-daily`):** Running on `ubuntu-slim` (`cache-mode: none`) for same-repo PR closures, `cleanup-pr` queries `gh api "repos/$GITHUB_REPOSITORY/actions/caches?ref=refs/pull/$PR_NUMBER/merge" --paginate --jq '.actions_caches[].id'` and appends `|| true` on `DELETE` calls so parallel PR closures never fail on `404` races. When Pages previews are active, it checks `contents/pr-$PR_NUMBER?ref=gh-pages` before dispatching `job=cleanup` on the default branch, avoiding spurious `cleanup-daily` runs on non-preview PRs. `cleanup-daily` holds `concurrency: { group: gh-pages, cancel-in-progress: false, queue: max }` under `bullfrog` `block` to delete closed-PR caches and prune >30-day previews (`mise run docs:prune`), while `ci.failure_notice` sets `skip_if="github.event_name == 'workflow_dispatch' && inputs.job == 'cleanup'"` so PR-close dispatches never close an unrelated failure issue from `stale` or `pages-reset`.
- **Contributor-friendly stale rules (`stale`):** Configured via [`actions/stale` `v11.0.0`](https://github.com/actions/stale/releases/tag/v11.0.0) (Node 24 runtime) with `exempt-draft-pr: true` (overriding the `false` default), `operations-per-run: 100` (preventing 30-op pagination starvation), `days-before-issue-stale: 365`, and **`days-before-issue-close: -1`** (label-only marking on issues, matching `ossf/scorecard`'s [`stale.yml`](https://github.com/ossf/scorecard/blob/main/.github/workflows/stale.yml) and `arXiv:2305.18150`). Only pull requests explicitly marked `waiting-on-author` close automatically after `60 + 14` days, while 15 workflow, dependency, priority, and agent labels remain permanently exempt: `pinned`, `type:security`, `confirmed`, `help wanted`, `good first issue`, `release:rc`, `release:skip`, `ci-failure`, `settings-drift`, `needs-human`, `deps`, `agent:ready`, `agent:review`, `agent`, and `health-report`.
- **Annual governance & `gh-pages` compaction (`policy-review` & `pages-reset`):** Each January 2, `policy-review` (`ubuntu-slim`, `cache-mode: none`) idempotently opens `Yearly policy review <year>` (`pinned`) to verify contacts, AI disclosure and prompt-injection policy (`.github/AI_POLICY.md`), governance and branch review rules, maintainers (moving inactive members after 6+ months to `[[emeritus]]`), community policies (`.github/{ACCESSIBILITY,CODE_OF_CONDUCT,SUPPORT}.md`), `OSPS-AC-01.01` 2FA/passkeys, `mise run repo:apply --check` drift, and advancing `.github/security-insights.yml` `last-reviewed`. When Pages is enabled, `pages-reset` first checks `repos/$GITHUB_REPOSITORY/branches/gh-pages` (exiting cleanly with a `::notice::` if a brand-new repository has not published docs yet), then squashes `gh-pages` to a single clean orphan commit under `bullfrog` `block` and `queue: max`.

## Nightly Full-Matrix Verification and Coverage Baselines (`nightly.yml`)

Heavy cross-platform matrices and full-suite coverage accounting run daily at `23 6 * * *` so pull requests remain fast and token-free:

1. **Lightweight default-branch freshness gate (`freshness`):** Running on `ubuntu-slim` (`cache-mode: none`), `freshness` resolves `github.event.repository.default_branch` (supporting `main`, `master`, or custom names cleanly), compares `HEAD` against the last green nightly SHA (overridable via `force: true`), and logs a structured comparison table to `$GITHUB_STEP_SUMMARY`. When unchanged, `ci.failure_notice(..., skip_if="needs.freshness.outputs.changed != 'true'")` leaves any active failure issue untouched.
2. **Full OS/version matrix & full coverage (`ci`):** Calls `ci.yml` with `full: true`, `matrix: full` (Linux x86_64/Arm, macOS, Windows across every pinned language version), `cache: read`, `coverage: true`, and `cadence: nightly`. Gating full coverage collection on `inputs.coverage` keeps PRs focused on fast diff coverage (`diff-cover`) without duplicating full coverage runs on every push.
3. **Bidirectional baseline tracking (`coverage-baseline`) & `:nightly` OCI:** When Python, Rust, Web, or Contract is enabled, `coverage-baseline` downloads `coverage-*` artifacts under `bullfrog` `block` + `cache-mode: none`, runs `mise run core:coverage-baseline --write`, opens an automated Bots App PR (`bots/coverage-baseline`, auto-merged unless coverage dropped by `> 0.5` points), and fails cleanly on regressions exceeding `0.5` points. When `oci` + `ghcr` is enabled, `image-nightly` and `api-image-nightly` publish `:nightly` manifests with `cache-mode: none`, `attestations: write`, and `artifact-metadata: write`, overwriting `:nightly` cleanly without requiring org-wide package delete permissions.

## Weekly Deep Verification and Drift Detection (`weekly.yml`)

Sunday sweeps at `29 7 * * 0` verify fallback tooling, weekly-only test suites, external network health, stateful fuzzing, and out-of-band configuration drift:

- **Active swap-tool verification (`swaps`):** Whenever enabled blocks opt into structured `[[swap]]` entries in `block.toml`, dynamically expands `block(b).swap` entries so fallback checks run across real repository code, posting per-swap status lines to `$GITHUB_STEP_SUMMARY`.
- **Weekly cadence test sweep (`tests`):** Runs unit and integration suites across enabled test blocks with `TEST_CADENCE=weekly` (`on_weekly` tests included, `LINKS_OFFLINE=1` to avoid duplicating the live link sweep) and records pass status in `$GITHUB_STEP_SUMMARY`.
- **External links & live network examples (`links` & `examples`):** `links` runs fresh uncached `mise run core:test-int` alongside `.cache/lychee-site.cache`-backed `mise run docs:links-external` (`ci.main_cache` keyed weekly), while `examples` runs `mise run test-examples --network` against real upstream registries and appends its result line to `$GITHUB_STEP_SUMMARY`.
- **Persistent Rust fuzzing (`fuzz`):** When `rust` and `fuzzing` are enabled, `fuzz` restores and updates `fuzz/corpus/` on `main` via `ci.main_cache`, matching [ClusterFuzzLite's batch corpus model](https://google.github.io/clusterfuzzlite/running-clusterfuzzlite/github-actions/) so weekly 300-second `mise run rust:fuzz` runs build cumulative coverage rather than restarting empty every week. Presence of `libfuzzer_sys` targets satisfies Scorecard's `Fuzzing` check automatically, while crash inputs upload as `fuzz-artifacts` with `retention-days: 14` matching the repository's two-tier (`1d` handoff / `14d` diagnostic) retention standard.
- **Settings drift reconciliation (`settings-drift`):** Runs under `cache-mode: none` and `bullfrog` `block` with an ephemeral Bots App token (`actions: read`, metadata reads, `issues: write`), invoking `mise run repo:apply --check --issue` to manage a single `settings-drift` issue whenever live GitHub rulesets, Actions execution policies, forbidden static secrets, or pre-Node 24 action pins diverge from `.github/settings.toml`.

## Continuous Security, SAST, and Daily Scanning (`security.yml`)

Rather than trusting one weekly run or letting quiet repositories go un-scanned when `main` sits idle, `security.yml` routes CodeQL, OpenSSF Scorecard, and local-parity `core:security` CLIs across tailored triggers:

```mermaid
flowchart LR
    prSec["PR Non-Docs Diff"] --> codeqlPr["codeql Matrix - actions plus Block Languages"]
    mainMon["Push main or Mon 31 5 Cron"] --> codeqlPr
    codeqlPr --> uploadYes["Same-Repo or Main - upload always to Code Scanning"]
    codeqlPr --> uploadNo["Fork PR - upload never Keeps Check Clean Without Token"]
    ruleEvt["branch_protection_rule, main, or Mon 31 5"] --> scoreJob["scorecard v2.6.0 - cache-mode none and OIDC SARIF"]
    dailyEvt["Daily 41 5 or Push main"] --> dailyScan["scans - fetch-depth 0 and 5-CLI core:security Summary"]
    uploadYes --> secFail["ci-failure Excluding PRs"]
    uploadNo --> secFail
    scoreJob --> secFail
    dailyScan --> secFail
```

1. **OSPS Level 3 CodeQL matrix with fork safety (`codeql`):** Following [CodeQL advanced setup](https://docs.github.com/en/code-security/how-tos/find-and-fix-code-vulnerabilities/configure-code-scanning/configuring-advanced-setup-for-code-scanning) and [compiled-language guidance](https://docs.github.com/en/code-security/how-tos/find-and-fix-code-vulnerabilities/manage-your-configuration/codeql-for-compiled-languages), [`codeql-action`](https://github.com/github/codeql-action/blob/main/CHANGELOG.md) requires single-language execution when configuring `build-mode: none` instead of comma-joined language strings. `codeql` therefore expands `strategy.matrix.language` across `actions` plus active compiled/interpreted block languages (`python`, `javascript-typescript`, `rust`) on `pull_request` (skipping docs-only changes via `paths-ignore`), `push: [main]`, and Monday `31 5 * * 1`, with PR-scoped `cancel-in-progress`. Fork PRs run analysis cleanly with `upload: 'never'` while same-repo/trunk/scheduled runs upload SARIF alerts (`OSPS-VM-06.02`).
2. **Rule-responsive OpenSSF Scorecard (`scorecard`):** Triggered on `branch_protection_rule`, `push: [main]`, and Monday `31 5 * * 1`, [`ossf/scorecard-action` `v2.6.0`](https://github.com/ossf/scorecard-action/releases/tag/v2.6.0) executes with `cache-mode: none`, `persist-credentials: false`, scoped `id-token: write`, and SARIF upload (publishing to the public Scorecard API strictly on public repositories). Declaring `branch_protection_rule` in both `security.yml` and `.github/settings.toml`'s `[actions.execution].allowed_events` updates the `Branch-Protection` score immediately on any ruleset edit.
3. **Commit-independent daily CLI scanning (`scans`):** Triggered daily at `41 5 * * *` (plus `push: [main]` and `workflow_dispatch`) with `fetch-depth: 0` and `contents: read`, `scans` runs `mise run core:security` — combining pinned **`gitleaks`** (`8.30.1`), **`mise audit`**, [`osv-scanner` (`v2.7.1`)](https://github.com/google/osv-scanner/releases/tag/v2.7.1), [`trivy` (`v0.76.2`)](https://github.com/aquasecurity/trivy/releases/tag/v0.76.2), and `zizmor` (pinned `1.32.0`; latest [`v1.33.1`](https://github.com/zizmorcore/zizmor/releases/tag/v1.33.1)) — echoing [`jdx/mise`'s commit-independent advisory model](https://github.com/jdx/mise/blob/main/.github/workflows/deny-advisories.yml) and writing a pass digest to `$GITHUB_STEP_SUMMARY`.

## Trade-Offs and Adopting or Extending This Pattern

| Design Area | `markurtz/hello-agentic` Approach | Alternative Considered | Rationale & Trade-Off |
| :--- | :--- | :--- | :--- |
| **Issue stale handling** | Label-only (`days-before-issue-close: -1`); auto-close only `waiting-on-author` PRs (`60 + 14`) | Automatic issue closure after 1–2 weeks | Avoids contributor alienation (`arXiv:2305.18150`); labeled stale issues remain visible for periodic human triage. |
| **Runner weight & egress control** | `ubuntu-slim` + `cache-mode: none` on API-only checks (`cleanup-pr`, `policy-review`, `freshness`); VM `bullfrog` `block` + `enable-sudo: false` on `cleanup-daily`, `pages-reset`, `coverage-baseline`, `settings-drift`; VM `audit` on dynamic `mise` sweeps | Full VM + SaaS egress firewall everywhere | Zero external SaaS telemetry and fast slim startup on zero-checkout steps, accepting container non-VM scope where no repo code executes. |
| **Pre-merge SAST (`codeql`)** | Single-language matrix (`build-mode: none`), `paths-ignore`, fork `upload: never` | Post-merge `main` + weekly only | Adds ~2–5 min non-required PR check runtime on code PRs in exchange for catching findings pre-merge (`OSPS-VM-06.02`). |
| **Crash & corpus persistence** | Built-in `ci.main_cache` (`fuzz/corpus/`) + `retention-days: 14` `fuzz-artifacts` | External storage repository + PAT | Zero extra repos or tokens and consistent 14-day diagnostic retention across all workflows. |
| **Nightly `:nightly` images** | Overwrite `:nightly` tag with `artifact-metadata: write` | Scheduled `packages: write` untagged digest deletion | Minimal workflow permissions; untagged historical layers wait for organization GC policies. |

> [!WARNING]
> **60-Day Public-Repository Inactivity Cutoff**
>
> GitHub pauses all scheduled workflows in public repositories after **60 days without repository activity**. Keeping repositories free of artificial keepalive commits preserves clean history, so maintainers returning to an idle repository should trigger `security.yml` and `maintenance.yml` once via `workflow_dispatch` (or the Actions UI **Enable workflow** button) to resume daily scans and cache cleanup.

### Adopting Outside `markurtz/hello-agentic`

Repositories using plain GitHub Actions without Copier can adopt this architecture piecewise:

1. **Stagger schedules and split triggers:** Move `:00` crons to non-zero minutes (`13`, `23`, `29`, `31`, `41`), decouple daily `osv-scanner` / `trivy` / `gitleaks` sweeps from `push` freshness checks, and add `branch_protection_rule:` to Scorecard triggers.
2. **Use non-SaaS defense in depth:** Put pure GitHub API cleanup/freshness jobs on `ubuntu-slim` with `cache-mode: none`, isolate checkout/publish VM jobs with open-source `bullfrog` (`egress-policy: block`), and replace third-party security wrapper actions with pinned CLIs.
3. **Protect contributors and `gh-pages`:** Use `actions/stale` with `days-before-issue-close: -1` and `exempt-draft-pr: true`, tolerate `404` races on cache deletion, check `gh-pages` existence before maintenance operations, and skip unrelated `ci-failure` resets via `skip_if`.

### Extending Internally in `markurtz/hello-agentic`

Inside repositories generated from `markurtz/hello-agentic`:

- **Exempting labels or tuning stale thresholds:** Update `exempt` labels or PR wait durations in `.github/workflows/maintenance.yml`, then run `mise run repo:gen` so `.github/CONTRIBUTING.md` stays synchronized with the live stale day counts.
- **Adjusting swap fallbacks or scheduled checks:** Add `[[swap]]` entries in a block manifest (`blocks/<block>/block.toml`) to automatically enroll tools in `weekly.yml:swaps`, or customize `.config/{lychee,gitleaks,osv-scanner,trivy,zizmor}.*` directly — local `mise` tasks and CI share identical configurations.

## Verification and Enforcement

Every safeguard above is validated continuously by `tests/integration/test_github_files.py` across `minimal`, `general`, `python`, and `polyglot` renders:

- **Schedule, hygiene, and slim-runner guarantees:** `TestWorkflowPolicy.test_scheduled_hygiene_nightly_and_weekly` verifies off-`:00` schedules across `maintenance.yml`, `nightly.yml`, `weekly.yml`, `security.yml`, and `agents-verify.yml`; checks `ubuntu-slim` + `cache-mode: none` on `cleanup-pr`, `policy-review`, and `freshness`; verifies `days-before-issue-close: -1`, `exempt-draft-pr: true`, `"deps"`, `operations-per-run: 100`, `404`-tolerant cache `DELETE`, and `gh-pages` existence checks; verifies `nightly.yml` `default_branch` freshness and `artifact-metadata: write`; and enforces conditional `swaps` expansion (without `CORE_HOOKS_ALL`), `fuzz/corpus` caching, `retention-days: 14` on `fuzz-artifacts`, and `$GITHUB_STEP_SUMMARY` digests.
- **Security matrix and ruleset parity:** `TestWorkflowPolicy.test_security_workflow_and_events_policy` confirms `pull_request` + `branch_protection_rule` + dual schedules in `security.yml`, single-language `codeql` matrix execution with `build-mode: none` and fork `upload: 'never'`, `scorecard` `cache-mode: none`, daily `scans` summaries, and `branch_protection_rule` membership in `.github/settings.toml` (`test_root_settings_parity`).
- **Egress firewall, action pinning, and self-hosting:** `test_egress_firewall_first` verifies zero `bullfrog` on `ubuntu-slim` and strict `egress-policy: block` + `dns-policy: allowed-domains-only` + `enable-sudo: false` (non-Docker jobs) on `BLOCK_JOBS` (`cleanup-daily`, `pages-reset`, `coverage-baseline`, `settings-drift`); `jactionlint` and `zizmor` audit all generated YAML; and `mise run self --check` ensures root workflows stay identical to `template/`.

## See Also and References

- **Related workflow architecture guides:** [GitHub Actions and Supply-Chain Hardening](workflow-architecture-and-security.md) · [The Staged CI Pipeline and PR Gate](ci-pipeline-and-pr-checks.md) · [Post-Merge Verification, Failure Issues and Previews](post-merge-and-preview-workflows.md) · [Testing Architecture, Coverage, Matrix and Examples](../tooling/testing-strategy-and-examples.md) · [Dependency Automation, Cooldowns and Update Pipelines](dependency-automation.md) · [CI Agents with GitHub Agentic Workflows (`gh-aw`)](agent-workflows.md) · [Designing `AI_POLICY.md`, Attribution, DCO, and Anti-Slop](../agents/ai-policy-and-dco.md) · [Release Engineering and Trusted Publishing](release-workflows.md) · [Settings as Code, Rulesets, Labels and Bots App](github-settings-and-bots-app.md)
- **Repository security & operations docs:** [Security Baseline](../../project/security-baseline.md) · [Governance and Maintainer Accountability](../files/governance-and-maintainers.md) · [Community Health Files and Organization Defaults](../files/community-health-and-org-defaults.md) · [Developer Manual](../../project/developing.md) · [Architecture Overview](../../project/architecture.md) · [GitHub Setup and Releasing](../../guides/github-setup.md)
- **Additional verified references:** [GitHub Docs: CodeQL Query Suites](https://docs.github.com/en/code-security/concepts/code-scanning/codeql/codeql-query-suites) · [GitHub Changelog: Node 20 Removal](https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/) · [`gitleaks` `v8.30.1`](https://github.com/gitleaks/gitleaks/releases/tag/v8.30.1) · [GitHub Docs: Actions Limits](https://docs.github.com/en/actions/reference/limits) · [`bullfrogsec/bullfrog`](https://github.com/bullfrogsec/bullfrog)
