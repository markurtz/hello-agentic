---
title: "Post-Merge Verification, Failure Issues and Previews"
description: "How markurtz/hello-agentic handles post-merge trunk verification, nightly coverage baselines, deduplicated failure tracking, and fork-safe documentation previews."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Post-Merge Verification, Failure Issues and Previews

Once a pull request passes pre-merge validation, a repository still needs three downstream guarantees: trunk stays green after independent changes merge concurrently, long-running health signals such as full-suite coverage and external links stay fresh without bogging down every pull request, and contributors can review rendered documentation safely. `markurtz/hello-agentic` coordinates these responsibilities across `main.yml`, `nightly.yml`, `previews.yml`, `maintenance.yml`, `weekly.yml`, and `.github/actions/ci-failure`.

- **Fast pull requests paired with unconditional trunk checks (`main.yml`):** Branch rulesets allow non-blocking merge currency (`strict = false`) while `main.yml` runs the full four-stage pipeline (`ci.yml` with `full: true`) on every merge to `main`, deploys `/dev/` documentation and `/app/` web previews, and publishes `:dev` container images.
- **Targeted pull-request checks plus nightly full-suite coverage (`nightly.yml`):** Pull requests focus on changed-line unit coverage (`diff-cover`) and missing-test advisories (`pr-hygiene.yml`), while `nightly.yml` runs full-suite coverage, alerts on drops exceeding `0.5` points, and keeps `.coverage-baseline.json` current through a bidirectional update pull request.
- **Isolated documentation previews and guarded failure tracking:** `previews.yml` publishes `noindex` documentation sites under `/pr-<n>/` on `gh-pages` for same-repo human pull requests (and bot pull requests tagged `preview`), while static Lighthouse CI audits run directly on built bundles inside Stage 4 CI and every non-PR workflow shares one HEAD-SHA-guarded `ci-failure` issue tracker.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Contributors, maintainers, and platform engineers onboarding onto `markurtz/hello-agentic` or adapting its post-merge, coverage, preview, and incident-tracking architecture in their own repositories.
> - **Core Workflows and Tasks:** `.github/workflows/{main,nightly,previews,pr-report,maintenance,weekly,release}.yml`, `.github/actions/{ci-failure,pr-info}/action.yml`, `.config/mise/tasks/core/coverage-baseline`, `.config/mise/tasks/docs/{_pages.sh,preview,prune}`, `blocks/{python,rust,web}/ci/`, and `lighthouserc.json`.
> - **Reference Standards:** [OpenSSF OSPS Baseline](https://baseline.openssf.org/) (`OSPS-QA-06.01`–`06.03`, `OSPS-BR-01.01`, `OSPS-BR-01.03`), [GitHub Secure Use reference](https://docs.github.com/en/actions/reference/security/secure-use), and [Google Search Central `noindex` guidance](https://developers.google.com/search/docs/crawling-indexing/block-indexing).

## How the Post-Merge and Preview Lifecycle Fits Together

Every workflow in this layer answers a distinct lifecycle event without overlapping triggers or duplicating builds:

```mermaid
flowchart LR
    pr["PR passes ci-ok and pr hygiene"] --> report["pr-report.yml labels and comment"]
    pr --> previews["previews.yml docs-only on job queue max"]
    pr --> merge["Squash merge to main strict false"]
    merge --> mainci["main.yml calls ci.yml full true"]
    mainci --> devpages["docs-dev deploys dev and app to gh-pages"]
    mainci --> devoci["image-dev publishes signed :dev OCI"]
    night["Daily nightly.yml cron or dispatch"] --> nightci["ci.yml full matrix and coverage true"]
    nightci --> covbot["coverage-baseline checks regression and opens update PR"]
    mainci --> cifail["ci-failure checks default-branch HEAD SHA"]
    nightci --> cifail
    prclose["PR closed or scheduled sweep"] --> maint["maintenance.yml evicts caches and prunes previews"]
    week["Weekly cron"] --> linkchk["weekly.yml validates external links"]
```

Separating unprivileged pull-request checks, post-merge delivery, nightly baselines, and scheduled housekeeping keeps permissions minimal on every job:

| Component | Trigger | Permission & Cache Boundary | Primary Responsibility |
| :--- | :--- | :--- | :--- |
| **`main.yml`** | `push` to `main` | Calls `ci.yml` (`full: true`, `cadence: main`); publish jobs set `cache-mode: none` + strict egress blocking | Verifies cross-block trunk integration, deploys `/dev/` and `/app/`, publishes signed `:dev` OCI images |
| **`nightly.yml`** | Daily cron + `workflow_dispatch` | Calls `ci.yml` (`full: true`, `matrix: full`, `coverage: true`, `cadence: nightly`, `cache: read`); `coverage-baseline` uses `bots` environment + `cache-mode: none` | Runs full OS/version matrices, computes Python/Rust/Web/Contract coverage, checks >`0.5` drops, and opens bidirectional `.coverage-baseline.json` update PRs |
| **`previews.yml`** *(when `docs` + `pages`)* | `workflow_run` (`pr` completed, `success`, same-repo) | Default-branch checkout; `cache-mode: none`; `contents: write` scoped strictly to `gh-pages` via `queue: max` | Publishes `<meta name="robots" content="noindex, nofollow">` `/pr-<n>/` docs previews for humans and `preview`-labeled bots; writes clear failure summaries |
| **`pr-report.yml`** | `workflow_run` (`pr` completed, not `cancelled`) | Default-branch checkout; `issues: write`, `pull-requests: write` | Applies `block:*` and `needs-human` labels and maintains one sticky status comment per pull request |
| **`maintenance.yml`** | `pull_request: [closed]`, daily/yearly crons, dispatch | Evicts caches on closed same-repo PRs; `cleanup-daily`, `policy-review`, and `pages-reset` enforce `cache-mode: none` + `queue: max` | Dispatches guarded preview cleanup without `pull_request_target`, prunes >30-day `/pr-<n>/` folders, handles stale items non-hostilely, and resets `gh-pages` yearly |
| **`weekly.yml`** | Sunday cron + dispatch | Isolated read-only checks (`cache: .cache/lychee-site.cache` for external docs links) | Runs fallback tool swaps, network examples, Rust fuzzing, settings drift checks, and full external link validation (`lychee`) |
| **`ci-failure` action** | Non-PR workflow completion (`always()`) | Caller's `GITHUB_TOKEN` (`issues: write`) | Opens or updates one deduplicated tracking issue per failing workflow and auto-closes only after verifying default-branch `HEAD` |

## Trunk Verification Without Merge Queue Lock-In (`main.yml`)

Requiring every open pull request to rebase onto `main` after any unrelated merge serializes collaboration and forces contributors through repeated CI rebuilds. Conversely, while [GitHub Merge Queues](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue) automate speculative testing, GitHub limits them to organization-owned repositories. `markurtz/hello-agentic` works smoothly everywhere by combining two safeguards:

- **Non-strict branch rulesets plus `merge_group` readiness:** `.github/settings.toml` keeps `strict = false` alongside linear squash history, while `pr.yml` still listens on `merge_group` so organization repositories can turn on GitHub Merge Queues later with zero workflow edits.
- **Unconditional post-merge integration (`full: true`, `cadence: main`):** Every push to `main` invokes `ci.yml` with `full: true` and `cadence: main` under per-commit concurrency (`main-<sha>`, `cancel-in-progress: false`). Even when a pull request ran only filtered block checks before merge, `main.yml` validates every enabled language, container build, and end-to-end suite immediately on trunk.
- **Zero-cache publishing and environment tracking:** Downstream of `ci`, `docs-dev` enters `environment: { name: pages, url: <docs>/dev/ }` with `cache-mode: none`, role-scoped `bullfrog` egress blocking (`disable_sudo=true`), and `concurrency: { group: gh-pages, cancel-in-progress: false, queue: max }`. It pushes documentation to `/dev/` (`mise run docs:deploy dev --push`) and, when the web block is enabled, deploys the static frontend showcase to `/app/` (`mise run web:deploy --push`), recording clickable links in `$GITHUB_STEP_SUMMARY`.

## Deduplicated Failure Alerts and Race-Safe Recovery (`ci-failure`)

Unlike pull requests that display red status checks directly on a merge button, failures on `main`, nightly matrices, maintenance sweeps, or weekly checks go unnoticed unless workflows actively surface them. Every non-PR workflow concludes with `ci.failure_notice(...)`, backed by `.github/actions/ci-failure/action.yml`:

1. **Single active issue per workflow:** When any tracked job finishes with `failure`, `cancelled`, or `timed_out`, the action searches open issues labeled `ci-failure` for title `ci-failure: <workflow>`. It creates the tracking issue on the first failure (linking failing job URLs and commit SHA) or appends a status update comment on subsequent failures rather than flooding trackers with duplicate issues.
2. **Default-branch `HEAD` guard against out-of-order passes:** Because `main.yml` queues commits under `main-<sha>`, commit `A` can finish passing *after* commit `B` has already merged and broken trunk. Before closing an active issue on a `push` run, `ci-failure` queries `repos.get` and `repos.getBranch` for `default_branch` and skips closing whenever `context.sha !== branch.commit.sha`.
3. **Partial-dispatch `skip_if` protection:** Workflows such as `maintenance.yml` and `nightly.yml` sometimes exit cleanly on narrow paths (for instance, `maintenance.yml` dispatching `job=cleanup` when a pull request closes, or `nightly.yml` skipping an unchanged branch). Passing `skip_if` ensures those partial or no-op runs never close an unrelated failure issue opened by `stale`, `pages-reset`, or an earlier nightly matrix.
4. **Loop closure via `workflow_run`:** GitHub suppresses downstream workflows triggered by `GITHUB_TOKEN`-created issues per [GitHub's workflow triggering rules](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow), so autonomous remediation (`agent-ci-fix`) watches `workflow_run` completions rather than `issues: [opened]`.

## Targeted PR Coverage + Nightly Full-Suite Baselines

Collecting full multi-package branch and line coverage on every pull request adds heavy test instrumentation latency to minor edits, while uploading reports to third-party coverage SaaS endpoints requires external tokens and widens runner secret exposure. `markurtz/hello-agentic` splits fast pull-request feedback from full nightly accounting:

1. **Lightweight pull-request signal (`diff-cover` and `pr-hygiene`):** During pull requests, Linux unit test jobs across Python (`python`, `api`, `python-ext`), Rust, Web, and Contract capture unit coverage, compare against `HEAD^1` using `diff-cover`, and post changed-line coverage tables in `$GITHUB_STEP_SUMMARY`. In parallel, `pr-hygiene.yml` inspects changed files via API (zero checkout) and emits a non-blocking notice whenever production source directories change without accompanying test updates or inline `#[cfg(test)]` additions.
2. **Nightly full-suite collection (`nightly.yml` with `coverage: true`):** Full cross-suite coverage jobs (`python-cov`, `rust-cov`, `web-cov`, and `contract-cov`) run inside `ci.yml` only when `inputs.coverage` is `true`, set exclusively by `nightly.yml` when the default branch has moved since the last passing run. Generated reports stay self-contained inside GitHub Actions artifacts (`retention-days: 14`).
3. **Bidirectional `0.5`-point baseline tracking (`core:coverage-baseline`):** `.config/mise/tasks/core/coverage-baseline` compares `coverage/<block>.json` against committed `.coverage-baseline.json` allowing up to `TOLERANCE = 0.5` percentage points. On `nightly.yml`:
   - Missing entries initialize immediately, and `--write` updates existing baselines in **either direction** whenever coverage shifts by at least `0.5` points—keeping `.coverage-baseline.json` accurate after legitimate feature removals while ignoring `< 0.5`-point noise (`--force` overrides smaller edits when desired).
   - If a nightly run drops more than `0.5` points below baseline (`regressed=true`), `coverage-baseline` opens the baseline update pull request *without* `--auto-merge` (requiring maintainer review) and fails the job so `ci-failure: nightly` alerts the team. Gains or noise stay frictionless (`--auto-merge` via short-lived `bots` App tokens).
   - Downstream documentation generation (`docs:gen`) reads `.reports/coverage/*.json` when present (on nightly builds) and automatically falls back to `.coverage-baseline.json` during pull requests and `main` builds so `docs/project/reports/` always shows up-to-date nightly coverage totals.

## Fork-Safe Documentation Previews and Static Web Audits

Because GitHub Pages serves every directory under one `<owner>.github.io` origin (listed on the [Public Suffix List](https://raw.githubusercontent.com/publicsuffix/list/main/public_suffix_list.dat)), pull-request previews share cookies and browser storage with production docs. Hosting previews safely therefore rests on strict workflow separation:

- **Default-branch `workflow_run` without untrusted code execution:** `previews.yml` listens to completed `pr` runs and checks out `default_branch` with `cache-mode: none` and `setup(cache="none")`. It never checks out pull-request code or runs scripts from the pull request, downloading only the static `site` artifact verified by `$/.github/actions/pr-info` against the GitHub API.
- **Human same-repo default with opt-in `preview` label for bots:** `pr-info` checks both repository ownership (`same-repo == 'true'`) and PR authorship (`author-is-bot`), plus whether the pull request carries the `preview` label. Human same-repo pull requests preview automatically under `/pr-<n>/`; fork pull requests and unlabeled bot pull requests keep the built site downloadable as a workflow artifact and are guided there by `pr-report.yml` (maintainers can apply `preview` on a trusted same-repo bot PR to render `/pr-<n>/`).
- **`noindex` injection and deployment failure visibility:** Because static GitHub Pages does not support per-folder `X-Robots-Tag` headers (and disallowing `/pr-*` in `robots.txt` would hide `<meta name="robots" content="noindex, nofollow">` from crawlers), `docs:preview` injects `noindex, nofollow` directly into copied preview HTML while leaving `/dev/` and `/latest/` indexable. If publishing fails, `previews.yml` omits the Pages `environment.url` output and writes a structured failure summary pointing to the `pr` workflow artifact.
- **Job-level `gh-pages` `queue: max` concurrency:** Declaring `concurrency: { group: gh-pages, cancel-in-progress: false, queue: max }` strictly on publishing jobs (`previews.yml:deploy`, `main.yml:docs-dev`, `release.yml:docs-release`, and `maintenance.yml`'s `cleanup-daily`/`pages-reset`) prevents skipped runs from waiting in the queue and allows up to 100 queued deployments instead of evicting pending pushes.
- **Bounded preview storage and safe PR cleanup:** Rather than opening risky `pull_request_target` workflows (explicitly denied in `.github/settings.toml`), `maintenance.yml:cleanup-pr` runs on `pull_request: [closed]`, evicts pull-request caches idempotently (`|| true`), probes GitHub's API for `/pr-<n>/` on `gh-pages`, and dispatches `job=cleanup` on `main` only when a preview folder exists. Daily `docs:prune` removes closed and >30-day previews, while yearly `pages-reset` squashes `gh-pages` history to keep repository storage well under GitHub Pages' 1 GB limit.
- **Static Lighthouse CI inside Stage 4 (`web-test-e2e`):** Rather than deploying a second live PR web app under `/pr-<n>/app/` and polling GitHub Pages CDN URLs after deploy, `blocks/web/ci/e2e.yml.jinja` runs `lhci autorun --collect.staticDistDir=./out` directly against the Stage 3 `web-out` artifact alongside Playwright and `axe`. This eliminates duplicate `web:build` runs, removes CDN propagation polling timeouts, and gives external fork pull requests identical performance and accessibility feedback (`error` on accessibility `< 0.95`, `warn` on performance/SEO/best practices, with reports archived as 14-day workflow artifacts).

## Artifact Retention Tiers and Link Hygiene

To minimize runner storage waste and align cleanly with `.github/settings.toml`'s `[actions.retention] days = 14` ceiling, CI artifacts follow two explicit retention tiers:

- **`retention-days: 1` (intra-run stage handoffs):** Stage 1–4 JSON execution summaries (`report-*`), Python wheel builds (`python-dist`), CLI binaries (`cli-dist`), and static frontend bundles (`web-out`) exist purely to feed Stage 4 or post-merge `docs-dev` within the same workflow run.
- **`retention-days: 14` (human diagnostics and historical reports):** Built documentation sites (`site`), Playwright failure reports (`playwright-report`), JUnit XML (`junit-*`), Lighthouse CI archives (`lighthouse`), nightly coverage artifacts (`coverage-*`), weekly Rust fuzzing crash inputs (`fuzz-artifacts`), and signed release staging archives remain downloadable for two weeks for triage and inspection.

External documentation links follow the same latency-isolation principle: pull requests validate all local paths and anchors offline (`docs:links`), while `weekly.yml:links` executes live external URL verification (`core:test-int` and `docs:links-external` cached across `.cache/lychee-site.cache`) once a week so transient third-party rate limits never block merges.

## Design Trade-Offs and Adopting or Extending This Pattern

| Design Area | Chosen Approach | Alternative Considered | Rationale & Operational Trade-Off |
| :--- | :--- | :--- | :--- |
| **Post-merge currency** | `strict = false` rulesets + unconditional `main.yml` (`full: true`) | Mandatory PR rebases (`strict = true`) or organization-only merge queues | Eliminates rebase thrash for small teams and personal repos while keeping `merge_group` wired; broken cross-PR interactions are surfaced post-merge by `ci-failure` instead of pre-merge. |
| **Coverage cadence** | Targeted PR diff (`diff-cover` + source/test notice) + nightly `coverage: true` + bidirectional `0.5` tolerance | Full coverage suite on every PR or third-party coverage SaaS | Keeps PR feedback fast and token-free without stale upward-only deadlocks on refactors; full-repo coverage regressions >`0.5` points trigger review within 24 hours instead of at PR time. |
| **Pages hosting & previews** | Docs-only `noindex` `/pr-<n>/` on `gh-pages` (`queue: max`); static LHCI in Stage 4 `e2e`; human + `preview`-labeled bots | Per-PR `/pr-<n>/app/` live deploys, external preview SaaS, or `pull_request_target` cleanup | Avoids external accounts, removes double `web:build` + CDN polling races, and protects `<owner>.github.io` from unreviewed bot/fork scripts; fork PRs download the `site` artifact instead of a live URL. |
| **Artifact retention** | Two tiers: `1d` handoffs vs. `14d` diagnostics & archives | Uniform `7d` or `30d` across every artifact | Respects GitHub's repository-level `days = 14` retention cap cleanly while cutting redundant handoff storage. |

> [!WARNING]
> **GitHub Pages Soft Build Quota**
>
> Branch-based GitHub Pages publishing shares a platform soft limit of roughly **10 builds per hour** per repository. Serving documentation previews without a separate `/pr-<n>/app/` web push halves `gh-pages` deployments per pull request, and gating automated bot PRs behind the `preview` label prevents dependency update waves from exhausting the quota.

### Adopting Outside `markurtz/hello-agentic`

Repositories using standard GitHub Actions without Copier can adopt these patterns incrementally:

1. **Decouple currency from trunk protection:** Keep `strict = false` on main branch rulesets while adding `merge_group:` triggers so switching to a Merge Queue later requires zero YAML edits, and attach one `ci-failure`-style issue tracker to post-merge/scheduled workflows.
2. **Split PR diff feedback from nightly accounting:** Run fast changed-line unit coverage (`diff-cover`) and non-blocking test-file heuristics on PRs, and schedule full coverage + baseline updates nightly via a single commit-independent job.
3. **Keep PR previews read-only and single-purpose:** Publish only built static artifacts via default-branch `workflow_run` + `cache-mode: none`, inject `noindex, nofollow` into preview HTML, run `lhci autorun --collect.staticDistDir` directly inside PR E2E jobs, and route PR-close cleanup through a non-privileged dispatch instead of `pull_request_target`.

### Extending Internally in `markurtz/hello-agentic`

Within repositories generated from `markurtz/hello-agentic`:

- **Opting an automated bot PR into a docs preview:** Add the `preview` label to a trusted same-repo bot pull request and re-run `pr.yml` so `pr-info` sets `has-preview-label=true` for both `previews.yml` and `pr-report.yml`.
- **Resetting or tuning coverage tolerances:** Edit `TOLERANCE` in `.config/mise/tasks/core/coverage-baseline` (synced through template sources) or pass `--write --force` locally to record an intentional `< 0.5`-point adjustment.
- **Customizing Lighthouse budgets or external link exclusions:** Adjust `categories:*` thresholds in `lighthouserc.json` or ignore patterns in `.config/lychee.toml`, then propagate template changes with `mise run self`.

## Verification and Enforcement

Automated checks across all three test tiers validate these guarantees across `minimal`, `general`, `python`, and `polyglot` renders:

- **Coverage baseline unit tests (`tests/unit/test_coverage_baseline.py`):** Verify exact `0.5`-point regression failure thresholds, missing-entry warnings, bidirectional `--write` updates across `>= 0.5` increases and decreases without touching files on `< 0.5` jitter, and `--force` overrides.
- **Workflow and structure policy checks (`tests/integration/test_github_files.py`, `test_render_structure.py`):** Enforce nightly-only `coverage: true` and `coverage-baseline` placement, absence of `pull_request_target`, `AUTHOR_IS_BOT` + `HAS_PREVIEW_LABEL` preview rules, static Lighthouse execution in Stage 4 `web-test-e2e`, `main.yml` `web:deploy --push` parity, job-level `gh-pages` `queue: max` concurrency, `environment.url` tracking, `skip_if` cleanup exclusions, and `getBranch` `HEAD` checks in `ci-failure`.
- **Preview rendering & repository checks (`tests/renders/test_render_verbs.py`, `mise run check`):** Confirm `<meta name="robots" content="noindex, nofollow">` appears in deployed preview HTML while `site/index.html` stays clean, alongside `jactionlint`, `zizmor`, `lychee`, `vale`, and `mise run self --check`.

## See Also and References

- **Related workflow architecture guides:** [GitHub Actions and Supply-Chain Hardening](workflow-architecture-and-security.md) · [The Staged CI Pipeline and PR Gate](ci-pipeline-and-pr-checks.md) · [Scheduled Hygiene, Nightly, Weekly and Security](scheduled-hygiene-and-security-workflows.md) · [Testing Architecture, Coverage, Matrix and Examples](../tooling/testing-strategy-and-examples.md) · [CI Agents with GitHub Agentic Workflows (`gh-aw`)](agent-workflows.md) · [Release Engineering and Trusted Publishing](release-workflows.md) · [Settings as Code, Rulesets, Labels and Bots App](github-settings-and-bots-app.md)
- **External specifications:** [GitHub Docs: Workflow Syntax (`concurrency`, `environment`)](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax) · [GitHub Security Lab: Preventing Pwn Requests](https://securitylab.github.com/resources/github-actions-preventing-pwn-requests/) · [GitHub Changelog: `cache-mode`](https://github.blog/changelog/2026-09-10-control-github-actions-cache-access-with-cache-mode/) · [Google Search Central: Block Search Indexing](https://developers.google.com/search/docs/crawling-indexing/block-indexing) · [GoogleChrome Lighthouse CI](https://github.com/GoogleChrome/lighthouse-ci/releases/tag/v0.16.1)
