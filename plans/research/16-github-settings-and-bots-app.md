<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T16` — Settings as Code, Rulesets, Labels & Bots App

- **Task ID:** `T16` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/workflows/github-settings-and-bots-app.md`
- **Priority / Scope:** `P1` · `R+O`
- **Current Stage:** `Done` *(Stages A–D complete on `2026-11-25`; Turn 2 alignment, self-host overlay, and concept rewrite complete on `2026-11-28`)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** Approved by Mark Kurtz (`2026-11-25`; Turn 2 `C1`–`C4` confirmed `2026-11-28`)
- **Preflight Record:** Accessed `2026-11-24` (re-verified live `2026-11-28`) on branch `main`; the working tree was not clean at preflight (in-progress baseline changes left untouched, and this brief is left uncommitted per repository boundaries).

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

- **Repository Rulesets over Classic Branch and Tag Protections:** GitHub sunset classic tag protections between May 30, 2024 and August 30, 2024 in favor of [Repository Rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository), which support rule layering, `evaluate` shadow mode, `fnmatch` targeting, organization inheritance, and per-actor bypass granularity (`always`, `pull_request`, and `exempt`).
- **Pin `integration_id` on Required Status Checks:** Without an explicit `integration_id` (such as `15368` for GitHub Actions), any user, PAT, or app with commit-status write permissions can post a passing status under the required check's context string and satisfy the merge gate ([Rulesets REST API](https://docs.github.com/en/rest/repos/rules)).
- **Settings as Code with Scheduled Drift Detection:** Keeping merge rules (`allow_squash_merge`, `squash_merge_commit_title = "PR_TITLE"`, `web_commit_signoff_required = true`), security switches, Actions policies, environments, rulesets, and labels in a versioned configuration applied idempotently via REST API and checked on a schedule eliminates UI click-ops drift ([Repositories REST API](https://docs.github.com/en/rest/repos/repos)).
- **Least-Privilege Actions Policy and 2026 Platform Controls:** Default `GITHUB_TOKEN` to `read` with `can_approve_pull_request_reviews = false`, require full-SHA pinning (`sha_pinning_required = true`), restrict third-party actions to a selected allowlist, bound log/artifact retention, enable [Immutable Releases](https://docs.github.com/en/rest/repos/repos#enable-immutable-releases) (GA October 2025), adopt [Workflow Execution Protections](https://github.blog/changelog/2026-09-17-workflow-execution-protections-in-github-actions-generally-available/) (GA September 17, 2026 via `/actions/policies`), pair SHA pins with `.github/workflows/actions.lock` ([Workflow Lockfiles](https://github.blog/changelog/2026-10-28-github-actions-workflow-lockfiles-are-generally-available/), GA October 28, 2026), run actions on Node 24 (Node 20 removed September 23, 2026), and avoid `pull_request_target` (blocked by default in public repositories December 2, 2026 per [GitHub Changelog](https://github.blog/changelog/2026-11-02-pull_request_target-blocked-by-default-december-2/)).
- **Environment-Scoped Secrets and Ephemeral GitHub App Tokens:** Store credentials inside deployment environments rather than repository-level secrets so branch/tag deployment policies and human reviewers gate access ([Deployment Environments REST API](https://docs.github.com/en/rest/repos/repos)). Replace static PATs with short-lived, per-job down-scoped installation tokens minted via `actions/create-github-app-token` (`v3.4.0`, November 18, 2026) using `client-id` (replacing deprecated `app-id`), `permission-*` inputs, and automatic post-job revocation. App tokens also solve GitHub's recursion guard: events triggered by `GITHUB_TOKEN` (except `workflow_dispatch` and `repository_dispatch`) do not start downstream CI workflows, whereas GitHub App installation tokens do.
- **Validated `CODEOWNERS` and Safe PR Path Labeling:** Because GitHub silently skips `CODEOWNERS` lines with invalid syntax or non-existent/unprivileged handles (and drops files over 3 MB), teams validate against `GET /repos/{owner}/{repo}/codeowners/errors`, place sensitive paths last ("last matching pattern wins"), avoid malformed `/**/` root combinations, and enforce `require_code_owner_review` where multiple reviewers exist ([About code owners](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners#codeowners-syntax)). For PR path labeling, running `actions/labeler` (`v7.0.0`, September 4, 2025, with `sync-labels: true`) inside a `workflow_run` job on the default branch avoids `pull_request_target` secret exposure.

### Authoritative Specifications, Standards & Frameworks

- **[Creating rulesets for a repository](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository):** Defines branch and tag ruleset targets, `evaluate`/`active` enforcement, `bypass_actors` (`always` vs. `pull_request` vs. `exempt`), and merge/status rules.
- **[GitHub Rulesets REST API (`repos/rules` & `orgs/rules`)](https://docs.github.com/en/rest/repos/rules):** Defines `/repos/{owner}/{repo}/rulesets` (`includes_parents=false`), `pull_request` parameters (`allowed_merge_methods`, `require_code_owner_review`, `required_approving_review_count`, `dismiss_stale_reviews_on_push`, `required_review_thread_resolution`), and `required_status_checks` (`context`, `integration_id`).
- **[GitHub REST API Versions & Breaking Changes](https://docs.github.com/en/rest/about-the-rest-api/api-versions):** Defines calendar-based `X-GitHub-Api-Version` headers (`2026-03-10` current; `2022-11-28` default and guaranteed supported for at least 24 months after a new release).
- **[GitHub Repositories REST API](https://docs.github.com/en/rest/repos/repos):** Covers `PATCH /repos/{owner}/{repo}` (`squash_merge_commit_title`, `web_commit_signoff_required`), security toggles (`PUT`/`GET`/`DELETE` on `immutable-releases`, `private-vulnerability-reporting`, `automated-security-fixes`, `vulnerability-alerts`), deployment environments (`GET`/`PUT /environments/{environment_name}` including `wait_timer` and `prevent_self_review`), environment variables (`/environments/{environment_name}/variables`), and `GET /repos/{owner}/{repo}/codeowners/errors`.
- **[GitHub Actions Policies REST API](https://docs.github.com/en/rest/actions/policies):** Covers `/repos/{owner}/{repo}/actions/policies`, `/orgs/{org}/actions/policies`, and `/enterprises/{enterprise}/actions/policies` (`active` vs. `evaluate`, workflow path conditions, event restrictions, and lockfile enforcement).
- **[About code owners (CODEOWNERS syntax)](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners#codeowners-syntax):** Specifies gitignore-like pattern matching, "last matching pattern" precedence, unsupported `!`/`[]`/`\#` syntax, single-`*` vs. `**`, and the 3 MB size cap.
- **[Secure use reference (`pull_request_target`)](https://docs.github.com/en/actions/reference/security/secure-use) & [GitHub Security Lab: Preventing pwn requests](https://securitylab.github.com/research/github-actions-preventing-pwn-requests/):** Explains why checking out PR head code under `pull_request_target` exposes secrets and write tokens.
- **[OpenSSF OSPS Baseline](https://baseline.openssf.org/) & OpenSSF Scorecard:** Defines `OSPS-AC-03.01` (prevent direct commits to primary branch), `OSPS-AC-03.02` (prevent branch deletion), `OSPS-AC-04.01` (least-privilege CI permissions), `OSPS-BR-01.03` (untrusted code isolated from credentials), `OSPS-BR-02.01` (protected release tags), and `OSPS-QA-03.01` (checks required before merge); Scorecard's `Branch-Protection` check evaluates review counts and admin enforcement.

### Current State of Repo Tools & Platform Standards

| Tool / Standard | Latest Verified State | Repo Status (`markurtz/template`) | Source |
| :--- | :--- | :--- | :--- |
| **`actions/create-github-app-token`** | `v3.4.0` (released `2026-11-18`; `v3.4.0-beta` on `2026-11-17` added OIDC support; `app-id` deprecated in favor of `client-id`) | Pinned at `v3.4.0` (`includes/ci.jinja:21`); uses `client-id` + `permission-*` | [actions/create-github-app-token](https://github.com/actions/create-github-app-token) |
| **`actions/labeler`** | `v7.0.0` (released `2025-09-04`, Node 24 + ESM; supports `sync-labels: true`) | Pinned at `v7.0.0` (`includes/ci.jinja:19`); `sync-labels` not enabled | [actions/labeler](https://github.com/actions/labeler) |
| **GitHub REST API version** | `2026-03-10` released; `2022-11-28` default & supported >= 24 months | Uses `2022-11-28` (`apply.jinja:109`) | [GitHub API Versions](https://docs.github.com/en/rest/about-the-rest-api/api-versions) |
| **Classic tag protections** | Deprecated `2024-05-30`, removed `2024-08-30` | Already migrated to `[rulesets.release-tags]` | [Sunset Notice – Tag Protections](https://github.blog/changelog/2024-05-29-sunset-notice-tag-protections/) |
| **Actions Node runtime** | Node 20 EOL `2026-04`; Node 24 default `2026-06-16`; Node 20 removed `2026-09-23` | `OLDEST_NODE = 24` enforced by `repo:apply --check` (`apply.jinja:445`) | [GitHub Node 24 Changelog](https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/) |
| **Immutable Releases** | Preview `2025-08`; GA `2025-10` (`PUT /repos/{owner}/{repo}/immutable-releases`) | Enabled (`immutable_releases = true` in `settings.toml.jinja:51`) | [GitHub Repositories REST API](https://docs.github.com/en/rest/repos/repos) |
| **Workflow Execution Protections** | Preview `2026-06-18`; GA `2026-09-17` with `/repos/{owner}/{repo}/actions/policies` REST API | Still documented as `(no API yet)` manual UI step (`settings.toml.jinja:70`) | [Workflow Execution Protections GA](https://github.blog/changelog/2026-09-17-workflow-execution-protections-in-github-actions-generally-available/) |
| **Workflow Lockfiles (`actions.lock`)** | Preview `2026-10-14`; GA `2026-10-28` (`gh actions-lock` + Require lockfile policy) | Ships `repo:lock-actions` + manual UI reminder (`apply.jinja:315-316`) | [Workflow Lockfiles GA](https://github.blog/changelog/2026-10-28-github-actions-workflow-lockfiles-are-generally-available/) |
| **`pull_request_target` default block** | Announced `2026-11-02`; brownouts `2026-11-09`/`16`; permanent `2026-12-02` in public repos | Already banned across all workflows (`settings.toml.jinja:76`, `test_github_files.py:261`) | [`pull_request_target` Default Block](https://github.blog/changelog/2026-11-02-pull_request_target-blocked-by-default-december-2/) |

### Common Production Setups & Trade-Off Patterns

| Approach / Pattern | Strengths | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **In-repo TOML + stdlib CLI (`settings.toml` + `repo:apply`, used here)** | Zero external state/backend; runs locally via `gh` with `--dry-run` and `--check`; works for personal accounts and orgs; combines API sync with supply-chain hygiene checks | Single-repo scope; requires `gh` admin session for initial `apply` and Bots App setup for weekly drift; omits `/actions/policies` API until updated | Copier-generated standalone repositories needing portable, self-contained settings as code |
| **Terraform / OpenTofu (`integrations/terraform-provider-github` `v6.13.0`, released `2026-07-08`)** | Mature plan/apply state graph; manages orgs, teams, custom properties, rulesets, and environments uniformly | Requires HCL toolchain and remote state backend; heavy bootstrap burden for template-generated single repos | Platform engineering teams managing fleets of org repositories centrally |
| **Probot Settings (`repository-settings/app` `v5.0.16`) & `safe-settings` (`v3.0.0`, released `2025-10-05`)** | Push-driven `.github/settings.yml` sync; `safe-settings` adds org-level policy inheritance and overrides | Requires hosting or installing an `Administration: write` GitHub App across repos; push-only reconciliation unless scheduled | Organizations wanting automatic PR/push-triggered YAML settings sync |
| **GitHub Org Rulesets + Custom Properties** | Enforces non-overridable org floor dynamically (`PATCH /orgs/{org}/properties/values`); zero per-repo drift | Org-only (unavailable on user-owned repos); requires Team/Enterprise plans for private repos and full targeting | Multi-repo GitHub Organizations standardizing baseline compliance |
| **Centralized Org Governance Repo (`rust-lang/team`, Kubernetes `Peribolos`)** | Single PR review and audit trail for team membership, permissions, and repo rulesets across an entire ecosystem | Custom central daemon/CLI infrastructure; overkill for independent projects | Large multi-repo foundations (Rust, Kubernetes) |
| **GitHub App Token (`BOTS_APP_*`) vs. Fine-Grained PAT** | Short-lived per-job token; down-scoped per job via `permission-*`; auto-revoked post-job; can bypass `Integration` rulesets; triggers downstream CI | Extra one-time App creation and `bots` environment secret (`BOTS_APP_PRIVATE_KEY`) setup | Automated PRs (Renovate, coverage baseline), tag pushes, and drift issues |
| **`workflow_run` Labeling (`pr-report.yml`) vs. `pull_request_target` Labeling** | Never exposes secrets or write tokens to untrusted PR branches; unaffected by GitHub's `2026-12-02` `pull_request_target` default block | Labels arrive after CI finishes rather than instantaneously on PR open | Any public repository accepting fork PRs securely |

### How Actively Maintained Open-Source Repositories Handle This

1. **`rust-lang/team` (`repos/*.toml` + `rust-lang/sync-team`):** Stores declarative TOML per repository under `repos/` (such as `repos/rust-lang/rust-forge.toml` and `repos/rust-lang/measureme.toml`), migrated from `[[branch-protections]]` to `[[rulesets]]` and synced via `sync-team` ([`rust-lang/team`](https://github.com/rust-lang/team)).
2. **`open-telemetry/opentelemetry-collector` & `opentelemetry-collector-contrib`:** Generates `.github/CODEOWNERS` from component `metadata.yaml` manifests (`make gencodeowners`) alongside derived PR path labels (`genlabels`), and uses `actions/create-github-app-token` with a dedicated `otelbot` GitHub App (`client-id` + private key) for bot PRs ([`open-telemetry/opentelemetry-collector`](https://github.com/open-telemetry/opentelemetry-collector)).
3. **`pydantic/pydantic` (`.github/workflows/ci.yml`):** Pins `actions/create-github-app-token` by full SHA with `client-id: ${{ vars.DOCS_APP_CLIENT_ID }}` and `private-key: ${{ secrets.DOCS_APP_PRIVATE_KEY }}` scoped to target repos; retired `CODEOWNERS` in favor of rulesets and PR guard workflows ([`pydantic/pydantic`](https://github.com/pydantic/pydantic)).
4. **`kubernetes/org` & `kubernetes/test-infra`:** Separates organization/team/repo membership (`config/kubernetes/org.yaml` managed by Peribolos) from branch protection and merge rules (managed by Prow `branchprotector`) ([`kubernetes/org`](https://github.com/kubernetes/org)).
5. **`nodejs/node`:** Validates `.github/CODEOWNERS` syntax and collaborator handles in CI (`lint-codeowners`) and drives PR labeling via a custom `nodejs/node-pr-labeler` and `.github/label-pr-config.yml` on `pull_request_target` — illustrating the legacy pattern now impacted by GitHub's December 2, 2026 default block ([`nodejs/node`](https://github.com/nodejs/node)).
6. **`python/cpython` (`.github/CODEOWNERS`):** Maps stdlib modules, docs, and subsystems to core developer handles for automatic review assignment ([`.github/CODEOWNERS`](https://github.com/python/cpython/blob/main/.github/CODEOWNERS)).
7. **`Homebrew/brew`:** Uses `.github/CODEOWNERS` for path review routing and tracked migrating CI workflows from PATs to ephemeral `actions/create-github-app-token` credentials ([`Homebrew/brew`](https://github.com/Homebrew/brew)).

### Failure Modes, Incidents & Empirical Evidence

- **GhostAction Supply-Chain Campaign (September 2025, GitGuardian):** Compromised developer credentials allowed attackers to push malicious workflows disguised as `"GitHub Actions Security"` into **817 repositories** across **327 users**, dynamically harvesting secret names referenced by existing workflows and exfiltrating **3,325 CI/CD secrets** (PyPI, npm, DockerHub tokens, and cloud keys), with expanded waves continuing into 2026 ([GitGuardian GhostAction report](https://blog.gitguardian.com/ghostaction-campaign-3-325-secrets-stolen/)). This directly validates `repo:apply --check`'s detection of unrecognized workflow files, forbidden static registry tokens (`NPM_TOKEN`, `PYPI_*`, `CARGO_REGISTRY_TOKEN`), and environment-isolated secrets.
- **`pull_request_target` "Pwn Requests" (GitHub Security Lab):** Workflows triggered by `pull_request_target` execute from the base branch with full access to repository secrets and a write `GITHUB_TOKEN`; checking out or executing fork PR code leaks credentials ([GitHub Security Lab](https://securitylab.github.com/research/github-actions-preventing-pwn-requests/)). Recurring incidents led GitHub to announce on November 2, 2026 that `pull_request_target` will be blocked by default in public repositories starting December 2, 2026.
- **Required Status Check Spoofing Without `integration_id`:** When a branch ruleset specifies only `context` in `required_status_checks` without `integration_id`, any write-capable user, PAT, or third-party app can post a passing status under that exact string and bypass the real CI pipeline ([GitHub Rulesets API](https://docs.github.com/en/rest/repos/rules)).
- **Silent `CODEOWNERS` Line-Skipping & 3 MB Limit:** GitHub silently skips any `CODEOWNERS` line with invalid pattern syntax (`!`, `[]`, `\#`, malformed globs) or non-existent/read-only owners, and ignores the entire file above 3 MB ([About code owners](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners#codeowners-syntax)). Without calling `GET /repos/{owner}/{repo}/codeowners/errors`, broken protection rules go unnoticed.
- **OpenSSF Scorecard `Branch-Protection` & OSPS Baseline (`OSPS-AC-03`):** Setting `required_approving_review_count = 0` and allowing `bypass_mode = "always"` for admins leaves multi-maintainer repos vulnerable to unreviewed merges and caps Scorecard's `Branch-Protection` heuristic ([OpenSSF OSPS Baseline](https://baseline.openssf.org/)).

### What Changed in the Last 12 Months (`2025-11` to `2026-11`)

- **`2026-03-10`:** GitHub released REST API version `2026-03-10` (with `2022-11-28` remaining supported for at least 24 months).
- **`2026-04` – `2026-09-23`:** Node 20 reached upstream EOL (April 2026), GitHub Actions shifted runners to Node 24 by default (`2026-06-16`), and Node 20 was removed permanently (`2026-09-23`).
- **`2026-06-18` – `2026-09-17`:** Workflow Execution Protections entered public preview (`2026-06-18`) and reached GA (`2026-09-17`) with the `/repos/{owner}/{repo}/actions/policies` REST API and `evaluate` mode.
- **`2026-07-08`:** `integrations/terraform-provider-github` shipped `v6.13.0`.
- **`2026-10-14` – `2026-10-28`:** GitHub Actions Workflow Lockfiles (`actions.lock` via `gh actions-lock`) entered public preview (`2026-10-14`) and reached GA (`2026-10-28`) with the `Require lockfile` enforcement policy.
- **`2026-11-02`:** GitHub announced `pull_request_target` will be blocked by default in public repositories on `2026-12-02` (after November 9 and November 16 brownouts).
- **`2026-11-17` – `2026-11-18`:** `actions/create-github-app-token` tagged `v3.4.0-beta` (OIDC auth support) and `v3.4.0`.
- *(Just prior to the 12-month window: `actions/labeler` `v7.0.0` on `2025-09-04`, GhostAction disclosure in `2025-09`, `safe-settings` `v3.0.0` on `2025-10-05`, and Immutable Releases GA in `2025-10`.)*

### Verified Primary Sources & General References

| Source / Spec | Type | URL | Accessed | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- |
| Creating rulesets for a repository | Official Docs | <https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository> | `2026-11-24` | Ruleset targets, bypass modes (`always`, `pull_request`, `exempt`), rule layering |
| REST API: Rulesets (`repos/rules` & `orgs/rules`) | Official Docs | <https://docs.github.com/en/rest/repos/rules> | `2026-11-24` | `pull_request` parameters, `required_status_checks.integration_id`, `includes_parents` |
| REST API: Repositories | Official Docs | <https://docs.github.com/en/rest/repos/repos> | `2026-11-24` | `PATCH /repos/{repo}`, `immutable-releases`, `private-vulnerability-reporting`, `environments`, `codeowners/errors` |
| REST API: GitHub Actions Policies | Official Docs | <https://docs.github.com/en/rest/actions/policies> | `2026-11-24` | `/actions/policies` CRUD, `evaluate`/`active`, event/lockfile enforcement |
| REST API: Versions & Breaking Changes | Official Docs | <https://docs.github.com/en/rest/about-the-rest-api/api-versions> | `2026-11-24` | `2026-03-10` release, `2022-11-28` default & >= 24-month support window |
| About code owners (`CODEOWNERS` syntax) | Official Docs | <https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners#codeowners-syntax> | `2026-11-24` | Last-match-wins, unsupported `!`/`[]`/`\#`, 3 MB cap, skipped error lines |
| Secure use reference (`pull_request_target`) | Official Docs | <https://docs.github.com/en/actions/reference/security/secure-use> | `2026-11-24` | Why `pull_request_target` leaks secrets/write access on untrusted checkouts |
| GitHub Security Lab: Pwn Requests | Security Research | <https://securitylab.github.com/research/github-actions-preventing-pwn-requests/> | `2026-11-24` | Pwn request exploitation mechanics and workflow isolation |
| Workflow execution protections GA | Changelog | <https://github.blog/changelog/2026-09-17-workflow-execution-protections-in-github-actions-generally-available/> | `2026-11-24` | GA on `2026-09-17`, workflow path targeting, `evaluate` mode, REST API |
| Workflow lockfiles GA (`actions.lock`) | Changelog | <https://github.blog/changelog/2026-10-28-github-actions-workflow-lockfiles-are-generally-available/> | `2026-11-24` | GA on `2026-10-28`, `gh actions-lock`, transitive pinning, `Require lockfile` |
| `pull_request_target` blocked by default | Changelog | <https://github.blog/changelog/2026-11-02-pull_request_target-blocked-by-default-december-2/> | `2026-11-24` | `2026-12-02` public-repo default block and November brownouts |
| Sunset Notice – Tag Protections | Changelog | <https://github.blog/changelog/2024-05-29-sunset-notice-tag-protections/> | `2026-11-24` | `2024-08-30` sunset of classic tag protections in favor of rulesets |
| Node 20 deprecation on Actions runners | Changelog | <https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/> | `2026-11-24` | Node 20 EOL `2026-04`, Node 24 default `2026-06-16`, removal `2026-09-23` |
| OpenSSF OSPS Baseline | Spec | <https://baseline.openssf.org/> | `2026-11-24` | `OSPS-AC-03.01`/`03.02`, `OSPS-AC-04.01`, `OSPS-BR-01.03`/`02.01`, `OSPS-QA-03.01` |
| GitGuardian GhostAction Campaign | Incident Report | <https://blog.gitguardian.com/ghostaction-campaign-3-325-secrets-stolen/> | `2026-11-24` | `2025-09` attack: 817 repos, 327 users, 3,325 stolen CI/CD secrets |
| `actions/create-github-app-token` | Official Repo | <https://github.com/actions/create-github-app-token> | `2026-11-24` | `v3.4.0` (`2026-11-18`), `client-id`, `permission-*`, post-job revocation |
| `actions/labeler` | Official Repo | <https://github.com/actions/labeler> | `2026-11-24` | `v7.0.0` (`2025-09-04`), Node 24 + ESM, `sync-labels` input |
| `integrations/terraform-provider-github` | Official Repo | <https://github.com/integrations/terraform-provider-github> | `2026-11-24` | Alternative IaC approach (`v6.13.0`, `2026-07-08`) |
| `github-community-projects/safe-settings` | Official Repo | <https://github.com/github-community-projects/safe-settings> | `2026-11-24` | Alternative Probot/org-inheritance settings app (`v3.0.0`, `2025-10-05`) |
| `repository-settings/app` | Official Repo | <https://github.com/repository-settings/app> | `2026-11-24` | Original Probot settings app (`v5.0.16`) |
| `rust-lang/team` | OSS Repo | <https://github.com/rust-lang/team> | `2026-11-24` | Declarative `repos/*.toml` `[[rulesets]]` synced by `sync-team` |
| `open-telemetry/opentelemetry-collector` | OSS Repo | <https://github.com/open-telemetry/opentelemetry-collector> | `2026-11-24` | Generated `CODEOWNERS` / labels + `otelbot` App token pattern |
| `pydantic/pydantic` | OSS Repo | <https://github.com/pydantic/pydantic> | `2026-11-24` | `create-github-app-token` with `client-id`; retired `CODEOWNERS` |
| `kubernetes/org` | OSS Repo | <https://github.com/kubernetes/org> | `2026-11-24` | Separation of Peribolos org/team config from branch protection |
| `nodejs/node` | OSS Repo | <https://github.com/nodejs/node> | `2026-11-24` | CI `lint-codeowners` check and custom PR labeler |
| `python/cpython` `.github/CODEOWNERS` | OSS Repo File | <https://github.com/python/cpython/blob/main/.github/CODEOWNERS> | `2026-11-24` | Subsystem-level CODEOWNERS mapping |
| `Homebrew/brew` | OSS Repo | <https://github.com/Homebrew/brew> | `2026-11-24` | `.github/CODEOWNERS` + migration from PATs to App tokens (#17294) |

### Unverified Leads

1. **Exact `/repos/{owner}/{repo}/actions/policies` JSON rule schemas for `workflow_dispatch: "admins"` and `Require lockfile`:** Confirmed the `/repos/{owner}/{repo}/actions/policies` endpoint, `enforcement` (`active`/`evaluate`/`disabled`), and `restrict_action_events`, but did not verify the exact JSON rule `type`/`parameters` payloads for `workflow_dispatch` actor restriction or `Require lockfile`, nor the exact `permission-*` input key for `actions/create-github-app-token` to read `actions/policies` in `weekly.yml`.
2. **Live GitHub validation of `/**/AGENTS.md` in `.github/CODEOWNERS`:** GitHub documentation and syntax rules indicate a leading `/` combined with `**/` (`/**/AGENTS.md`) is an invalid anchor combination, but `GET /repos/{owner}/{repo}/codeowners/errors` was not run against a live GitHub remote in this sandboxed audit.
3. **Exact release date of `repository-settings/app` `v5.0.16`:** Search confirmed `v5.0.16` as the latest release and `v5.0.7` around March 2026, without surfacing the exact release date of `v5.0.16`.
4. **Exact OIDC implementation scope in `actions/create-github-app-token` `v3.4.0` vs. `v3.4.0-beta`:** Search confirmed `v3.4.0-beta` (`2026-11-17`) added OIDC auth support and `v3.4.0` was tagged `2026-11-18`, but did not inspect the full `v3.4.0` release notes/diff to verify whether OIDC graduated into `v3.4.0` or stayed behind a separate flag.

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts

- `template/.github/settings.toml.jinja` (and root self-hosted `.github/settings.toml`)
- `template/.config/mise/tasks/repo/apply.jinja` (updated in `T09` with `2026-03-10` `/actions/policies` support, then updated in `T16` Stage C)
- `template/.config/mise/tasks/repo/gen.jinja`
- `template/.config/mise/tasks/repo/pr.jinja`
- `template/.config/mise/tasks/repo/lock-actions.jinja`
- `template/.config/mise/tasks/repo/_community.py.jinja`
- `template/.config/agents.toml.jinja` (and root `.config/agents.toml`)
- `template/.config/community.toml.jinja` (and root `.config/community.toml`)
- `includes/ci.jinja`
- `includes/agents.jinja`
- `template/.github/workflows/weekly.yml.jinja`
- `template/.github/workflows/pr.yml.jinja`
- `template/.github/workflows/pr-title.yml.jinja`
- `template/.github/workflows/pr-report.yml.jinja`
- `template/.github/workflows/main.yml.jinja`
- `template/.github/workflows/maintenance.yml.jinja`
- `template/.github/workflows/{% if (dependency_updater | default('renovate')) == 'renovate' %}dependencies.yml{% endif %}.jinja` *(renamed from `renovate.yml.jinja` under `T14`)*
- `template/.github/workflows/release-manual.yml.jinja`
- `template/.github/workflows/release-pr.yml.jinja`
- `template/.github/actions/pr-info/action.yml.jinja`
- `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/security-baseline.md.jinja`
- `blocks/core/block.toml` & `blocks/oci/block.toml`
- `.config/blocks.toml`, `.config/self.yml`, `copier.yml`, `src/template_tools/selfhost.py`
- `.github/CODEOWNERS`, `.github/labeler.yml`, `.github/SECRETS.md`, `docs/guides/github-setup.md`
- `tests/integration/test_github_files.py` & `tests/integration/test_rendered_scripts.py`

> **T09–T15 Cross-Document Alignment (`2026-11-25`):** Re-audited across `T09`–`T15` (`T09`, `T10`, `T11`, `T12`, `T13`, **`T14`**, **`T15`**, and `T16` are all `Done`). `T09` shipped `/repos/{repo}/actions/policies` (`2026-03-10`) in `repo/apply.jinja` and `actions.lock` hygiene allowance; `T10` updated `required_status_checks = ["ci-ok", "pr | title"]` in `template/.github/settings.toml.jinja` (plus `ci.runner.slim`, `dependency-review@v5.0.1`, 4-stage `ci.yml`, and Stage-1 `core-derived`), and `T16` Stage C picked up `T10`'s leftover `pr | title` comment in `template/.config/mise/tasks/repo/gen.jinja`. `T11` landed `AUTHOR_IS_BOT` in `pr-report.yml.jinja`, `previews.yml.jinja` job-level `gh-pages` `queue: max` + `noindex` + unprivileged `lighthouse`, `main.yml.jinja` `docs-dev` `environment.url` + summaries, upward-only `0.5`-deadband `coverage-baseline` ratchet, `maintenance.yml.jinja` `skip_if`, `release.yml.jinja` `docs-release` `environment.url`, and HEAD-SHA-guarded `ci-failure`. **`T12` landed (`2026-11-25`):** bumped `gh-aw` to `1.3.1`, replaced static `AGENT_WORKFLOWS = True` with computed `has_agent_workflows()` (gating `[environments.agents]` cleanly and enabling keyless `copilot-requests: write` for `copilot`), expanded `agent_intake` with `changelog` & opt-in `docs-sync` (9-workflow catalog), wired optional `BOTS_APP_PRIVATE_KEY` (`safe-outputs.github-app` w/ `ignore-if-missing: true`) so agent draft PRs trigger `pr.yml`, and recorded exact `guard.py`-protected maintainer patches. **`T13` landed (`2026-11-25`):** built directly on `T16 G7` (`prevent_self_review = true` on `[environments.release]` for `council`), split `includes/ci.jinja` registry allowlists (`pipx`/`pypi`/`maturin`/`rust`/`npm`/`oci`/`desktop`/`docs`/`setup`/`sigstore`), added `artifact-metadata: write` across `release.yml`/`main.yml`/`nightly.yml`, fixed `cli`/`crates` `uv` setup, narrowed `github-release` attestations to `dist/SHA256SUMS`, added `$GITHUB_STEP_SUMMARY` ledger + GHCR `environment.url` + `release-pr` `ci-failure`, bumped `uv = "0.13.10"`, and retained permanent break-glass `release-manual.yml`. **`T14` landed (`2026-11-25`):** added `dependency_updater` (`renovate | dependabot | none`) in `copier.yml`, renamed `renovate.yml` to `dependencies.yml` (`v46.3.15`, `RENOVATE_CONFIG_VALIDATION_ERROR`, valid `["mise"]` unsafe executions, `$GITHUB_STEP_SUMMARY`), added `dependabot()` generation in `repo/gen.jinja` and conditional `[security] automated_security_fixes` in `settings.toml.jinja`, unified 7d/14d cooldowns + `timestamp-required` carve-outs + native `pyproject.toml`/`cargo` 7d floors, and published [`dependency-automation.md`](../../docs/concepts/workflows/dependency-automation.md). **`T15` landed (`2026-11-25`):** staggered crons off `:00`, added `branch_protection_rule` to `includes/ci.jinja` `workflow_events` (and `template/.github/settings.toml.jinja`, with root `.github/settings.toml` queued for maintainer patch) + `security.yml`, converted CodeQL to PR+main+weekly single-language matrix (`build-mode: none`, fork `upload: never`, `OSPS-VM-06.02`), added `cache-mode: none` on `scorecard` & `policy-review` (+ `disable_sudo`), moved daily `scans` (`core:security`) to `security.yml` & dropped `nightly` `history`, set `days-before-issue-close: -1` + `exempt-draft-pr` + `"deps"` + `100` ops in `maintenance.yml` (queuing `_community.py.jinja` `-1` doc update for maintainer patch), enabled `CORE_HOOKS_ALL=1` swaps & `fuzz/corpus` caching in `weekly.yml`, and added `$GITHUB_STEP_SUMMARY` digests across scheduled workflows. Landed `T16 G9` (closing `T15 G2`'s `repo/pr.jinja` comment -> `main.yml`).

### PRD Task Row Corrections (`T16`)

The pre-research PRD row for `T16` ([the PRD Master Task Roster](../docs-deep-dives-prd.md)) had four gaps or inaccuracies:

1. **Incomplete artifact list:** Omits `repo:gen` (which generates `SECRETS.md`, `.github/CODEOWNERS`, `.github/labeler.yml`, and the `[[labels]]` block in `.github/settings.toml`), `repo:pr`, `weekly.yml`, `pr-report.yml`, `includes/ci.jinja` (`bots_token`), and `blocks/{core,oci}/block.toml`.
2. **"`CODEOWNERS`" enforcement overstatement:** The PRD calls it "self-protecting `CODEOWNERS`", but `rulesets.main` and `rulesets.release-branches` currently set `require_code_owner_review = false` via `PULL_REQUEST_DEFAULTS` (`apply.jinja:63`), so `CODEOWNERS` currently only requests reviews and does not block merges.
3. **"`BOTS_APP_*`" structure:** The two credentials are `BOTS_APP_CLIENT_ID` (a **repository variable**, intentionally repo-scoped because `jobs.<job>.if` evaluates before environment binding, using modern `client-id`) and `BOTS_APP_PRIVATE_KEY` (a **`bots`-environment secret**).
4. **Missing 2026 platform shifts:** Workflow Execution Protections GA (`2026-09-17`, `/actions/policies` REST API), Workflow Lockfiles GA (`2026-10-28`), `pull_request_target` default block (`2026-12-02`), and Node 20 removal (`2026-09-23`) landed after the static template comments were written.

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Rulesets & Status Check Pinning** | Use repository rulesets instead of classic branch/tag protections, and bind `required_status_checks` with `integration_id` (`15368` for GitHub Actions) to prevent spoofing | Uses `[rulesets.main]`, `[rulesets.release-branches]`, `[rulesets.release-tags]` (`settings.toml.jinja:164-192`); `ruleset_call()` sends `{"context": context}` without `integration_id` (`apply.jinja:387`) | **Minor/Moderate (`G1`)** — missing `integration_id` leaves `ci-ok` check spoofable by any write-access actor | Pinning `15368` closes spoofing; requires optional override only if a downstream repo renames/moves `ci-ok` to an external check app |
| **Admin Bypass Mode** | Prefer `bypass_mode = "pull_request"` on branch rulesets so emergency bypasses retain a PR audit trail; keep `"always"` only for tag creation rulesets | `ruleset_call()` hard-codes `"bypass_mode": "always"` for all rulesets (`apply.jinja:394,400`) | **Minor (`G8`)** — admin bypasses on `main` and `release-branches` allow direct un-PR'd pushes | `"pull_request"` preserves audit trail while still letting admins merge emergencies without checks |
| **Merge Strategy & History** | Enforce squash merges with `PR_TITLE` + `PR_BODY`, linear history, branch auto-delete, auto-merge, and web commit sign-off | Configures `allow_squash_merge = true`, `allow_merge_commit = false`, `allow_rebase_merge = false`, `squash_merge_commit_title = "PR_TITLE"`, `web_commit_signoff_required = true` (`settings.toml.jinja:24-33`) | **None** — matches modern best practice | Assumes squash-only history aligns with Conventional Commit PR titles |
| **Settings Drift & Supply-Chain Hygiene** | Reconcile declaratively and fail on drift, unapproved workflows, static registry tokens, self-hosted runners, and deprecated Node runtimes | `repo:apply --check --issue` diffs GET responses (`exact` on `bypass_actors` & `rules`), checks `FORBIDDEN_SECRETS`, self-hosted runners, non-template workflows, and `OLDEST_NODE = 24` (`apply.jinja:208-215,441-481`, `weekly.yml.jinja:129-148`) | **None** on core drift loop; **Minor (`G7`)** — environment `prevent_self_review` and `wait_timer` are not verified during `--check` (`apply.jinja:354-356,374-377`) | Adding `prevent_self_review` and `wait_timer` to `want` catches silent UI weakening of release approvals |
| **Workflow Execution Protections & `actions.lock`** | Manage execution protections via `/repos/{owner}/{repo}/actions/policies` (GA `2026-09-17`) and enforce `.github/workflows/actions.lock` (`2026-10-28`) | `settings.toml.jinja:69-76` & `apply.jinja:257,297-317` mark execution protections `(no API yet)` and print manual UI steps for both execution protections and `Require workflow lockfile`; `repo:lock-actions` wraps `gh-actions-lock` (`lock-actions.jinja:17-20`) | **Moderate (`G2`)** — comments/architecture assume no REST API exists after `2026-09-17` GA | Automating `/actions/policies` removes manual drift risk, but exact `2026-03-10` payload schemas and Bots App token scope must be verified live first |
| **`CODEOWNERS` Generation, Validation & Enforcement** | Generate from ownership metadata, keep valid `.gitignore` globs (no leading `/**/`), validate via `/codeowners/errors`, and enforce `require_code_owner_review` for multi-maintainer teams | `repo:gen` emits `*`, per-block paths, and `[protected]` paths+review (`gen.jinja:226-250`), producing `/**/AGENTS.md` from `**/AGENTS.md` (`.github/CODEOWNERS:78`, `gen.jinja:249`); `apply.jinja` never calls `/codeowners/errors`; `require_code_owner_review` is `false` (`apply.jinja:63`) | **Major (`G3`, `G4`)** — `/**/AGENTS.md` risks GitHub syntax skipping; no `/codeowners/errors` check; `council` governance leaves `require_code_owner_review = false` and `required_approving_review_count = 0` | Solo (`single`) maintainers cannot approve their own PRs, so `0`/`false` is necessary for `single`, whereas `council` repos benefit from `1`/`true` |
| **PR Path Labeling** | Run `actions/labeler@v7` inside `workflow_run` (not `pull_request_target`) with `sync-labels: true` so reverted files drop stale labels | `repo:gen` generates `.github/labeler.yml` (`gen.jinja:381-393`); `pr-report.yml` runs `actions/labeler@v7.0.0` via `workflow_run` (`pr-report.yml.jinja:16,44-48`) without `sync-labels: true` | **Minor (`G6`)** — stale `block:*` labels persist if a PR removes changes to a block | Adding `sync-labels: true` keeps `block:*` labels accurate without touching manual labels |
| **Environments, Reviewers & Scoped Secrets** | Isolate secrets in deployment environments with branch/tag policies and human reviewers; reject org logins as reviewers; ban static registry tokens | `settings.toml.jinja:101-157` defines `release`, `pypi`, `crates`, `npm`, `pages`, `dhi`, `ghcr`, `bots`, `agents`; `apply.jinja:160-178,341-346` aborts if reviewers fail to resolve; `blocks/core/block.toml:35-51` & `blocks/oci/block.toml:20-66` declare secrets/vars for `SECRETS.md` | **Minor (`G7`, `G9`)** — `release` env uses single `maintainer` with `prevent_self_review = false` even in `council` repos; `BOTS_APP_CLIENT_ID` `used_by` (`blocks/core/block.toml:41`) omits `coverage-baseline` | Multi-maintainer `council` repos should list release maintainers and prevent self-approval when `len(reviewers) >= 2` |
| **Bots App vs. `GITHUB_TOKEN`** | Use short-lived, per-job down-scoped GitHub App tokens for automated PRs/tags so CI triggers without static PATs | `includes/ci.jinja:21,303-313` pins `create-github-app-token@v3.4.0` with `client-id`, `private-key`, and per-job `permission-*`; `repo:pr` sets `${slug}[bot]` author + `--signoff` (`pr.jinja:27-35`) | **Minor (`G9`, `G11`)** — `pr.jinja:14` still cites `maintenance.yml` instead of `main.yml`; static PEM `BOTS_APP_PRIVATE_KEY` used (OIDC only in `v3.4.0-beta`) | Clean least-privilege architecture; revisit OIDC key elimination once `create-github-app-token` OIDC support is verified stable |
| **Root Self-Hosted `.github/settings.toml` Parity** | Keep root self-hosted configuration aligned with rendered template defaults (aside from repo-specific fields) | `selfhost.py:98` puts `.github/settings.toml` in `PROJECT_OWNED`; root `.github/settings.toml:116-117,133-140` still has `branches = ["main"]` on `[environments.agents]` and omits `exclude = ["refs/heads/release/next"]` on `release-branches`, plus stale `W1`/`W11`/`W12`/`W31` comments | **Moderate (`G5`)** — root `settings.toml` diverged from `template/.github/settings.toml.jinja:156,178` | Syncing root `.github/settings.toml` prevents `agent-review` / `agent-changelog` merge-ref blocking and `release/next` ruleset conflict |
| **Label Lifecycle & API Versioning** | Manage declarative label sets non-destructively; target a supported `X-GitHub-Api-Version` | `repo:gen` writes `LABELS` + `block:*` + `agent*` (`gen.jinja:517-545`); `apply.jinja:285-294` creates/updates labels additively and sends `2022-11-28` (`apply.jinja:109`) | **None / Informational (`G10`, `G11`)** — additive labels preserve custom repo labels; `2022-11-28` remains supported >= 24 months | Keep non-destructive defaults (`G10`) and current API version (`G11`) until `/actions/policies` (`G2`) requires `2026-03-10` |

### Ideal vs. As-Built Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

- **Rulesets over sunset classic protections:** Replace retired classic tag protections ([Sunset Notice](https://github.blog/changelog/2024-05-29-sunset-notice-tag-protections/)) with [Repository Rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository) that pin `integration_id = 15368` (GitHub Actions) on `required_status_checks` ([REST API](https://docs.github.com/en/rest/repos/rules)) and confine admin branch bypasses to `pull_request` mode while keeping `always` on tag rulesets.
- **Declarative settings as code + scheduled hygiene audit:** Reconcile merge rules, security switches, environments, rulesets, and labels from one versioned file via REST APIs ([Repositories REST API](https://docs.github.com/en/rest/repos/repos)), paired with scheduled drift checks for GhostAction-style unauthorized workflows ([GhostAction Report](https://blog.gitguardian.com/ghostaction-campaign-3-325-secrets-stolen/)), banned static registry secrets, self-hosted runners, Node `< 24` actions ([Node 20 Deprecation](https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/)), and `/codeowners/errors`.
- **`2026-03-10` Actions policies & lockfiles without `pull_request_target`:** Enforce allowed workflow events and lockfiles via `/repos/{owner}/{repo}/actions/policies?has_parents=false` (`2026-03-10`, `evaluate` -> `active` per [Actions Policies API](https://docs.github.com/en/rest/actions/policies)), lock transitive composite actions in `.github/workflows/actions.lock` ([Workflow Lockfiles GA](https://github.blog/changelog/2026-10-28-github-actions-workflow-lockfiles-are-generally-available/)), and ban `pull_request_target` ([Default Block Changelog](https://github.blog/changelog/2026-11-02-pull_request_target-blocked-by-default-december-2/)).
- **Validated, last-match-wins `CODEOWNERS` scaled by governance:** Generate valid gitignore patterns without `/**/` root prefixes ([About Code Owners](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners#codeowners-syntax)), place protected paths last, validate live via `/codeowners/errors`, and enable `required_approving_review_count = 1` + `require_code_owner_review = true` on `council` repos ([OpenSSF OSPS Baseline](https://baseline.openssf.org/)).
- **Fork-safe path labeling & non-destructive labels:** Run [`actions/labeler`](https://github.com/actions/labeler) (`v7.0.0`) with `sync-labels: true` inside a default-branch `workflow_run` job instead of `pull_request_target`, while keeping custom/default repository label management strictly additive.
- **Scoped environments & ephemeral App identity (`BOTS_APP_*`):** Keep secrets inside branch-gated or tag-gated deployment environments (verifying `wait_timer`, `reviewers`, and `prevent_self_review` on `--check`), omit branch filters where PR merge refs must run (`agents`), and mint per-job down-scoped tokens with [`actions/create-github-app-token`](https://github.com/actions/create-github-app-token) (`v3.4.0`, `client-id`) so bot PRs and tags trigger downstream CI without static PATs.

#### 2. Directory & File Structure: As-Built (Current) vs. Ideal

Verified live on disk on `2026-11-27` (across `template/`, `blocks/`, `includes/`, `src/template_tools/`, `.config/`, `.github/`, `docs/`, and `tests/`, noting conditional Copier paths inline):

```text
As-Built Current Repo (Verified 2026-11-27)
├── blocks/core/block.toml                         [implemented - G9; changed by T14: dependencies.yml]
├── includes/ci.jinja                              [aligned; changed by T15: branch_protection_rule]
├── src/template_tools/selfhost.py                 [aligned: PROJECT_OWNED keeps .github/settings.toml]
├── template/
│   ├── .config/mise/tasks/repo/
│   │   ├── apply.jinja                            [implemented - G1,G2,G3,G7,G8; blocked-by-guard -> patched; drift: T12 copilot ENGINE_SECRETS]
│   │   ├── gen.jinja                              [implemented - G3,T10; changed by T14 dependabot(); drift: T12 copilot ENGINE_SECRETS]
│   │   └── pr.jinja                               [implemented - G9,T15: main.yml coverage-baseline comment]
│   └── .github/
│       ├── settings.toml.jinja                    [implemented - G2,G4,G7,G8,T13,T14,T15]
│       └── workflows/
│           ├── pr-report.yml.jinja                [implemented - G6 sync-labels; changed by T11 AUTHOR_IS_BOT]
│           ├── weekly.yml.jinja                   [implemented - G2,G9 actions:read; changed by T15 cron/fuzz/hooks/summary]
│           └── {% if dependency_updater == 'renovate' %}dependencies.yml{% endif %}.jinja  [changed by T14]
├── .config/
│   ├── blocks.toml                                [aligned: derived by mise run self]
│   └── mise/tasks/repo/{apply,gen,pr}             [implemented: rendered self-hosted copies]
├── .github/
│   ├── settings.toml                              [implemented - G5; stale (renovate.yml) comment at L42 from T14]
│   ├── CODEOWNERS                                 [implemented - G3: **/AGENTS.md; pending live /codeowners/errors probe]
│   ├── labeler.yml                                [aligned: derived by repo:gen]
│   ├── SECRETS.md                                 [implemented - G9 + T14: BOTS_APP_* & actions read]
│   └── workflows/{pr-report,weekly,dependencies}.yml  [implemented - G6,G9 + T11,T14,T15]
├── docs/concepts/workflows/github-settings-and-bots-app.md  [implemented - Stage D; minor text follow-ups]
├── zensical.toml & docs/concepts/index.md         [aligned: wired in nav & Concepts hub]
└── tests/integration/test_{rendered_scripts,github_files}.py  [implemented - G1,G3,G4,G5/Q4,G6,G7,G8,G9]

Ideal Target Setup (Target Blueprint)
├── blocks/core/block.toml                         [matches As-Built]
├── includes/ci.jinja                              [matches As-Built]
├── template/.config/mise/tasks/repo/
│   ├── apply.jinja                                [live-probed 2026-03-10 rules + remove stale T12 copilot secret]
│   ├── gen.jinja                                  [matches As-Built minus stale T12 copilot ENGINE_SECRETS entry]
│   └── pr.jinja                                   [matches As-Built]
├── template/.github/settings.toml.jinja           [matches As-Built]
├── .github/settings.toml                          [sync L42 comment (dependencies.yml); add test parity]
├── .github/CODEOWNERS                             [live GET /codeowners/errors verified zero errors]
├── .github/workflows/weekly.yml                   [live-probed Bots App actions:read on /actions/policies & /variables]
└── docs/concepts/workflows/github-settings-and-bots-app.md  [fix apply.py/3-vs-4 wording + link T14 dependency-automation.md]
```

*(Conditional variants on `settings.toml.jinja` and workflows follow Copier answers: `[pages]` and `[environments.pages]` render only when `'docs' in enabled_blocks and pages`; `[environments.{pypi,crates,npm,dhi,ghcr}]` follow registry and block selections; `[environments.agents]` renders only when `has_agent_workflows()` is true per `T12`; `[security].automated_security_fixes` toggles true when `dependency_updater == 'dependabot'` per `T14`.)*

#### 3. Architecture & Execution Flows: As-Built (Current) vs. Ideal

How configuration generation, GitHub REST reconciliation, weekly drift/hygiene verification, Bots App tokens, and fork-safe PR labeling flow today (`As-Built`) vs. after live-probe & minor cross-task cleanups (`Ideal`):

```mermaid
flowchart LR
    cfg["blocks.toml and agents.toml"] --> gen["mise run repo:gen"]
    gen --> files["CODEOWNERS labeler.yml SECRETS.md labels"]
    files --> toml[".github/settings.toml"]
    toml --> apply["mise run repo:apply"]
    apply --> rest["REST 2022-11-28 repos rulesets envs"]
    apply --> pol["REST 2026-03-10 actions/policies"]
    apply --> man["Manual steps pending live probe"]
    wk["weekly.yml settings-drift"] --> bots["BOTS_APP token with actions read"]
    bots --> chk["repo:apply --check --issue"]
    rest --> chk
    pol --> chk
    chk --> co["GET codeowners/errors and hygiene"]
    chk --> iss["settings-drift issue"]
    pr["pr.yml completed"] --> rep["pr-report.yml workflow_run"]
    rep --> lbl["actions/labeler sync-labels"]
```

Target flow after completing the three live GitHub API probes (`Q1`/`G2`/`G3`) and removing the stale `T12` Copilot entry:

```mermaid
flowchart LR
    toml2[".github/settings.toml"] --> apply2["mise run repo:apply"]
    apply2 --> rest2["REST 2022-11-28 repos rulesets envs"]
    apply2 --> pol2["REST 2026-03-10 full rules incl lockfile and dispatch"]
    wk2["weekly.yml settings-drift"] --> bots2["Live-verified BOTS_APP actions read"]
    bots2 --> chk2["repo:apply --check --issue and clean codeowners/errors"]
```

What changed from the pre-task baseline:

- `T16` (`G1`–`G9`, `Q1`–`Q4`) added `integration_id = 15368` check pinning, `"pull_request"` branch bypasses, `council` review/`CODEOWNERS` enforcement and `release` `prevent_self_review`, `wait_timer`/`prevent_self_review` drift checks, `**/AGENTS.md` glob preservation + `/codeowners/errors`, `sync-labels: true`, `actions: read` in `weekly.yml`, and root `settings.toml` parity enforcement.
- `T09` and `T10` shipped `2026-03-10` `/actions/policies` event allowlist enforcement, `actions.lock` hygiene allowance, and split `["ci-ok", "pr | title"]` required status checks.
- `T11`–`T15` subsequently landed `AUTHOR_IS_BOT` in `pr-report.yml`, computed `has_agent_workflows()` + keyless `copilot-requests: write` (`T12`), conditional `automated_security_fixes` + `dependencies.yml` rename (`T14`), and `branch_protection_rule` + off-`:00` weekly crons (`T15`).

#### 4. Files, Ownership & Flow Support Matrix (Verified on Disk)

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Live Status vs. Ideal | Gap / Task Ref |
| :--- | :--- | :--- | :--- | :--- |
| `template/.config/mise/tasks/repo/apply.jinja` & `.config/mise/tasks/repo/apply` | Template-managed (`template/` -> `mise run self`) | Applies `.github/settings.toml`; runs `--dry-run`, `--check`, `--issue`, `--enforce` hygiene | `Blocked / Pending` *(3 live probes + stale `T12` `copilot` secret)* | `G1`, `G2`/`Q1`, `G3`, `G7`, `G8`/`Q2`, `T09`, `T12` |
| `template/.config/mise/tasks/repo/gen.jinja` & `.config/mise/tasks/repo/gen` | Template-managed (`template/` -> `mise run self`) | Derives `CODEOWNERS`, `labeler.yml`, `SECRETS.md`, `[[labels]]`, updater configs | `Drift Detected` *(stale `T12` `ENGINE_SECRETS["copilot"]` entry)* | `G3`, `T10`, `T12`, `T14` |
| `template/.config/mise/tasks/repo/pr.jinja` & `.config/mise/tasks/repo/pr` | Template-managed (`template/` -> `mise run self`) | Bot commit/PR helper with `GH_TOKEN` (`BOTS_SLUG[bot]`) & auto-merge | `Matches Ideal` | `G9`, `T15 G2` |
| `template/.github/settings.toml.jinja` | Template-managed (seed source for rendered repos) | Renders per-repo `.github/settings.toml` (`single` vs. `council`, conditional envs) | `Matches Ideal` | `G2`, `G4`, `G7`, `G8`, `T13 G4`, `T14`, `T15` |
| `.github/settings.toml` | Project-owned (`selfhost.py:98`, parity-tested) | Live configuration for `markurtz/template` reconciled by `repo:apply` | `Drift Detected` *(functional parity clean; stale `(renovate.yml)` comment at L42 from `T14`)* | `G5`/`Q4`, `T14`, `T15` |
| `template/.github/workflows/pr-report.yml.jinja` & `.github/workflows/pr-report.yml` | Template-managed (`template/` -> `mise run self`) | `workflow_run` PR path labeling (`sync-labels: true`), `needs-human`, sticky comment | `Matches Ideal` | `G6`, `T09`, `T10`, `T11` |
| `template/.github/workflows/weekly.yml.jinja` & `.github/workflows/weekly.yml` | Template-managed (`template/` -> `mise run self`) | Weekly `settings-drift` job minting `BOTS_APP` token with `actions: read` | `Blocked / Pending` *(live `actions: read` probe on `/actions/policies` pending)* | `G2`/`Q1`, `G9`, `T09`, `T15` |
| `blocks/core/block.toml` & `.config/blocks.toml` | Block-fragment (`blocks/core/`) -> `.config/blocks.toml` | Declares `BOTS_APP_CLIENT_ID` & `BOTS_APP_PRIVATE_KEY` metadata for `SECRETS.md` | `Matches Ideal` | `G9`, `T14` |
| `includes/ci.jinja` | Generator include (`template/` & workflows) | Computes `allowed_actions`, `workflow_events`, `bots_token(...)` macro | `Matches Ideal` | `G2`, `T09`, `T15` |
| `.github/CODEOWNERS` | Derived (`mise run repo:gen`, `gen --check`) | Last-match-wins block & protected-path ownership (`**/AGENTS.md` unprefixed) | `Blocked / Pending` *(renders clean; live `GET /codeowners/errors` unprobed)* | `G3` |
| `.github/labeler.yml` | Derived (`mise run repo:gen`, `gen --check`) | Block path globs consumed by `actions/labeler@v7` in `pr-report.yml` | `Matches Ideal` | `G6` |
| `.github/SECRETS.md` | Derived (`mise run repo:gen`, `gen --check`) | Documents `BOTS_APP_*`, `agents` secrets, and OIDC bootstrap checklist | `Matches Ideal` *(mirrors `block.toml` & `gen.jinja`; `copilot` note in Stage C delta)* | `G9`, `T12`, `T14` |
| `docs/concepts/workflows/github-settings-and-bots-app.md` | Project-owned concept essay (`docs/concepts/`) | Explains settings-as-code, rulesets, policies, `CODEOWNERS`, labels & `BOTS_APP` | `Drift Detected` *(3 minor editorial/T14–T15 cross-link cleanups needed)* | Stage D |
| `tests/integration/test_{rendered_scripts,github_files}.py` | Generator integration test suite | Enforces `G1`, `G3`, `G4`, `G5`/`Q4`, `G6`, `G7`, `G8`, `G9`, offline `hygiene()` | `Matches Ideal` | `G1`–`G9`, `Q4` |

#### 5. Adoption Summary & Remaining Delta for `markurtz/template`

- **Adopted in Stage C (`G1`–`G9`, `Q1`–`Q4`):** Hardened ruleset status checks (`integration_id = 15368`), branch `pull_request` bypasses, `council` review + `CODEOWNERS` + `release` `prevent_self_review`, `protection_rules` drift checks (`wait_timer`, `reviewers`, `prevent_self_review`), `**/AGENTS.md` `CODEOWNERS` glob fix + `/codeowners/errors`, `sync-labels: true`, `actions: read` in `weekly.yml`, `BOTS_APP_CLIENT_ID` / `repo:pr` comment syncs, root `.github/settings.toml` sync, and regression tests covering all invariants.
- **Intentionally kept (`G10`, `G11`, template invariants):** Strictly additive `[[labels]]` management (`G10`); `X-GitHub-Api-Version: 2022-11-28` baseline + PEM-based `BOTS_APP_PRIVATE_KEY` (`G11`); `PROJECT_OWNED` `.github/settings.toml` guarded by `test_root_settings_parity` (`Q4`); stdlib-only PEP 723 `repo:apply`/`repo:gen`; and bash 3.2 compatibility in `repo:pr`. No `_migrations` or backwards-compatibility shims were added because the template is pre-release, and `_skip_if_exists` / `PROJECT_OWNED` boundaries stayed intact.
- **Remaining Delta:** (1) Three live GitHub API probes against a real repo (`Q1`/`G2`/`G3`); (2) two small cross-task drifts introduced by parallel work in `T12` (stale `ENGINE_SECRETS["copilot"]` in `repo/{apply,gen}.jinja`) and `T14` (stale `(renovate.yml)` comment in `.github/settings.toml:42`); and (3) minor text/cross-link polish in `docs/concepts/workflows/github-settings-and-bots-app.md`.

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write the final `docs/concepts/` essay until the reconciliation decisions below are approved.

### Disposition per Gap

| Gap | Proposed Path Forward | Disposition | Supporting Source | Cost to Change | Cost to Leave |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **G1** *(Unsourced `required_status_checks`)* | Pin `integration_id = 15368` (GitHub Actions) on `required_status_checks` in `ruleset_call()` (with optional override in `settings.toml`) | `Adopt (Change System)` | [GitHub Rulesets REST API](https://docs.github.com/en/rest/repos/rules) | Edit `apply.jinja` (`[PROTECTED]`), test in `test_rendered_scripts.py`, `mise run self` + `snapshots` | Any write-capable token or third-party app can spoof `ci-ok` status |
| **G2** *(Stale `(no API yet)` execution protections & lockfile notes)* | Update `settings.toml.jinja`, `apply.jinja`, and docs to reflect the `2026-09-17` GA `/actions/policies` REST API, `2026-10-28` `actions.lock` GA, and `2026-12-02` `pull_request_target` default block *(see Open Question Q1 on live API automation vs. docs/comments first)* | `Adopt (Change System)` | [Workflow Execution Protections GA](https://github.blog/changelog/2026-09-17-workflow-execution-protections-in-github-actions-generally-available/), [Workflow Lockfiles GA](https://github.blog/changelog/2026-10-28-github-actions-workflow-lockfiles-are-generally-available/) | Edit `settings.toml.jinja` & `apply.jinja` (`[PROTECTED]`), `.github/settings.toml` (`[PROTECTED]`), `mise run self` + `snapshots` | Template tells adopters no API exists when GitHub shipped `/actions/policies` in Sept 2026 |
| **G3** *(`/**/AGENTS.md` CODEOWNERS glob & missing `/codeowners/errors` check)* | Fix `_owner_glob()` in `repo:gen` so `**/AGENTS.md` renders as `**/AGENTS.md` (not `/**/AGENTS.md`), and call `GET /repos/{owner}/{repo}/codeowners/errors` in `repo:apply --check` (`hygiene()`) | `Adopt (Change System)` | [About code owners](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners#codeowners-syntax), [Repositories REST API](https://docs.github.com/en/rest/repos/repos) | Edit `gen.jinja` & `apply.jinja` (`[PROTECTED]`), `.github/CODEOWNERS` (`[PROTECTED]`), `test_rendered_scripts.py`, `mise run self` + `gen` + `snapshots` | `/**/AGENTS.md` is an invalid pattern risking silent skip; future `CODEOWNERS` errors go undetected |
| **G4** *(`council` governance lacks PR & CODEOWNERS review enforcement)* | Keep `required_approving_review_count = 0` and `require_code_owner_review = false` for `governance_model == 'single'`, and set `required_approving_review_count = 1`, `dismiss_stale_reviews_on_push = true`, `require_code_owner_review = true`, `required_review_thread_resolution = true` when `governance_model == 'council'` | `Adopt (Change System)` | [GitHub Rulesets REST API](https://docs.github.com/en/rest/repos/rules), [OpenSSF OSPS Baseline](https://baseline.openssf.org/) | Edit `settings.toml.jinja` (`[PROTECTED]`), update `test_github_files.py`, `mise run self` + `snapshots` *(no breaking migration for `single` repos)* | `council` repos allow unreviewed self-merges and leave `CODEOWNERS` purely advisory |
| **G5** *(Root `.github/settings.toml` drift from template)* | Sync root `.github/settings.toml` with `template/.github/settings.toml.jinja` (drop `branches = ["main"]` on `[environments.agents]`, add `exclude = ["refs/heads/release/next"]` on `[rulesets.release-branches]`, remove stale `W1`/`W11`/`W12`/`W31` labels) *(see Open Question Q4)* | `Adopt (Change System)` | `template/.github/settings.toml.jinja:156,178` | Edit `.github/settings.toml` (`[PROTECTED]`) *(zero snapshot churn)* | Root `.github/settings.toml` blocks `release/next` and `agent-review`/`agent-changelog` merge refs if applied |
| **G6** *(Missing `sync-labels: true` on `actions/labeler`)* | Add `sync-labels: true` to `actions/labeler` in `template/.github/workflows/pr-report.yml.jinja` | `Adopt (Change System)` | [actions/labeler](https://github.com/actions/labeler) | Edit `pr-report.yml.jinja` (`[PROTECTED]`), `mise run self` + `snapshots` | Reverted files leave stale `block:*` labels on PRs |
| **G7** *(`prevent_self_review` / `wait_timer` unchecked & single `release` reviewer in `council` repos)* | Check `prevent_self_review` and `wait_timer` in `environment_call()` `--check`; in `settings.toml.jinja`, list all `release`-access maintainers (when `maintainers` has multiple `release` holders) and set `prevent_self_review = true` when `len >= 2` | `Adopt (Change System)` | [Repositories REST API (`environments`)](https://docs.github.com/en/rest/repos/repos) | Edit `apply.jinja` & `settings.toml.jinja` (`[PROTECTED]`), `test_rendered_scripts.py`, `mise run self` + `snapshots` | Release approval rules can drift silently in UI; `council` repos miss two-person release checks |
| **G8** *(Admin `bypass_mode = "always"` on branch rulesets)* | Use `bypass_mode = "pull_request"` on branch rulesets (`main`, `release-branches`) and keep `"always"` on tag rulesets (`release-tags`) *(see Open Question Q2)* | `Adopt (Change System)` | [Creating rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository) | Edit `apply.jinja` (`[PROTECTED]`), update `test_rendered_scripts.py`, `mise run self` + `snapshots` | Admins can bypass `main` with direct pushes without a PR audit trail |
| **G9** *(Stale `BOTS_APP_*` / `repo:pr` documentation comments)* | Add `coverage-baseline` to `BOTS_APP_CLIENT_ID` `used_by` in `blocks/core/block.toml:41` (and `apply.jinja` / `SECRETS.md`), and fix `repo:pr` comment (`maintenance.yml` -> `main.yml`) in `template/.mise/tasks/repo/pr.jinja:14` | `Adopt (Change System)` | `main.yml.jinja:124-152` | Edit `blocks/core/block.toml` (`[PROTECTED]` indirectly via `SECRETS.md`) & `pr.jinja` (`[PROTECTED]`), `mise run self` + `gen` + `snapshots` | Misleads maintainers debugging `coverage-baseline` or `repo:pr` |
| **G10** *(Additive-only label application)* | Keep `repo:apply` additive by default (never delete custom or GitHub-default labels without explicit opt-in) *(see Open Question Q3)* | `Keep (Document Rationale)` | `template/.mise/tasks/repo/apply.jinja:285-294` | None *(optional `--prune-labels` if desired)* | Keeps existing user-created labels safe across repos |
| **G11** *(`2022-11-28` API version & static `BOTS_APP_PRIVATE_KEY`)* | Keep `X-GitHub-Api-Version: 2022-11-28` and PEM-based `create-github-app-token@v3.4.0`; revisit `2026-03-10` with `/actions/policies` (Q1) and OIDC App auth once `v3.4.0` OIDC support is verified | `Keep (Document Rationale)` | [GitHub API Versions](https://docs.github.com/en/rest/about-the-rest-api/api-versions), [actions/create-github-app-token](https://github.com/actions/create-github-app-token) | None | `2022-11-28` remains supported >= 24 months; avoids adopting unverified beta OIDC mechanics |

### Planned Stage C System Changes *(Pending Approval)*

Paths marked `[PROTECTED per AGENTS.md]` require explicit maintainer approval under `AGENTS.md` boundaries:

- [x] `template/.config/mise/tasks/repo/apply.jinja` *(protected; applied via maintainer patch)*: pin `integration_id = 15368` on `required_status_checks` (`G1`); use `bypass_mode = "pull_request"` on branch targets (`G8`); add `prevent_self_review` and `wait_timer` to environment `--check` (`G7`); validate `GET /repos/{owner}/{repo}/codeowners/errors` in `hygiene()` (`G3`); query `/actions/policies?has_parents=false` and document remaining live-probe manual steps (`G2`/`Q1`).
- [x] `template/.config/mise/tasks/repo/gen.jinja` *(protected; applied via maintainer patch)*: fix `_owner_glob()` so `**/AGENTS.md` is not emitted with a leading `/` as `/**/AGENTS.md` (`G3`), and update stale `pr / title` comment (`T10` sync).
- [x] `template/.github/settings.toml.jinja`: enable `require_code_owner_review`, `required_approving_review_count = 1`, `dismiss_stale_reviews_on_push = true`, and `required_review_thread_resolution = true` when `governance_model == 'council'` (`G4`); populate `release` environment reviewers from `release`-access maintainers with `prevent_self_review = true` on `council` or 2+ reviewers (`G7`, `T13 G4`); update `[actions.execution]` & `[rulesets]` comments (`G2`, `G8`).
- [x] `template/.github/workflows/pr-report.yml.jinja`: add `sync-labels: true` under `actions/labeler` (`G6`).
- [x] `template/.github/workflows/weekly.yml.jinja`: add `'actions': 'read'` to `ci.bots_token(...)` in `settings-drift` (`G2`/`G9`).
- [x] `template/.config/mise/tasks/repo/pr.jinja` *(protected; applied via maintainer patch)*: update header comment from `maintenance.yml` to `main.yml (coverage-baseline)` (`G9`, `T15 G2`).
- [x] `blocks/core/block.toml`: update `BOTS_APP_CLIENT_ID` `used_by` and `how` for `coverage-baseline` and `actions` read permission (`G9`).
- [x] `.github/settings.toml` *(protected; applied via maintainer patch)*: sync `[environments.agents]`, `[rulesets.release-branches]` (`exclude`), `required_status_checks`, and stale comments with `template/.github/settings.toml.jinja` (`G5`, `G2`).
- [x] `tests/integration/test_rendered_scripts.py` & `tests/integration/test_github_files.py`: add assertions for `integration_id`, branch vs. tag `bypass_mode`, `CODEOWNERS` glob output, `council` review rules, `environment` drift checks, `sync-labels`, `permission-actions: read`, and `test_root_settings_parity` (`Q4`).
- [x] Propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots` (updating `.github/CODEOWNERS`, `.github/SECRETS.md`, `.github/workflows/{pr-report,weekly}.yml`, `.config/mise/tasks/repo/{apply,gen,pr}`, and `tests/snapshots/{general,minimal,polyglot,python}`).
- [x] Pass `mise run self --check`, unit tests, and integration tests.

### Open Questions for Maintainer Review

1. **Q1 (`G2` — `/actions/policies` REST API):** Should Stage C implement live `GET`/`POST`/`PUT /repos/{owner}/{repo}/actions/policies` calls in `repo:apply` now (which requires verifying exact `2026-03-10` actor/lockfile rule schemas and checking Bots App permissions for `weekly.yml`), or update the stale `(no API yet)` comments and docs now while deferring live API automation until tested against a real repo on `2026-03-10`?
   - *Recommendation:* Update the stale comments and document `/actions/policies` + the December 2, 2026 `pull_request_target` default block in Stage C now, and defer live `/actions/policies` payload automation until verified with a live `gh api` probe.
2. **Q2 (`G8` — Admin `bypass_mode` on branch rulesets):** Should branch rulesets (`main`, `release-branches`) switch admin `bypass_mode` from `"always"` to `"pull_request"` (requiring a PR audit trail even in emergencies, while keeping `"always"` on `release-tags`), or keep `"always"` everywhere?
   - *Recommendation:* Use `"pull_request"` for branch rulesets and `"always"` for tag rulesets, with an optional `bypass_mode` override in `settings.toml`.
3. **Q3 (`G10` — Extra and default GitHub labels):** Should `repo:apply` remain strictly additive for labels, or also add an opt-in `--prune-labels` flag to clean up GitHub's default overlapping labels (`bug`, `documentation`, `enhancement`, `wontfix`, etc.) on newly created repos?
   - *Recommendation:* Keep the default strictly additive; add `--prune-labels` only if you want one-command cleanup on fresh repositories.
4. **Q4 (`G5` — Guarding root `.github/settings.toml` drift):** Beyond syncing root `.github/settings.toml` in Stage C, do you want an integration test verifying key structural parity between root `.github/settings.toml` and `template/.github/settings.toml.jinja` (such as `release-branches` `exclude`) while keeping `.github/settings.toml` in `PROJECT_OWNED`?
   - *Recommendation:* Sync root `.github/settings.toml` and add a lightweight parity check for critical ruleset/environment keys so future template edits cannot silently miss the self-hosted copy.

### Sign-Off Record

- **Decision Status:** `Approved`
- **Approved By:** Mark Kurtz
- **Date:** `2026-11-25`
- **Notes:** Pre-release repo: no migration or backwards-compatibility pathways required. Gaps: `G1`–`G9` = **Adopt**; `G10` = **Keep** (strictly additive per `Q3`); `G11` = **Keep**. Open Questions: `Q1` = proceed with implementing/updating all states and explicitly document remaining live-probe items; `Q2` = Yes (`pull_request` on branch rulesets, `always` on tag rulesets, with override); `Q3` = Yes (strictly additive labels); `Q4` = Yes (sync root `.github/settings.toml` + add parity test). Maintainer temporarily authorized protected-path edits and applied the four `guard`-blocked protected files via `git apply`. Cross-checked `T09`–`T15` briefs after `T10` landed.

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:**
  - `template/.config/mise/tasks/repo/apply.jinja` *(protected; applied via maintainer patch)*: added `GITHUB_ACTIONS_INTEGRATION_ID = 15368` pinning on `required_status_checks` (supporting dict overrides), branch `"pull_request"` vs. tag `"always"` `bypass_mode` defaulting (with override), `/actions/policies?has_parents=false` query, `protection_rules` `--check` (`wait_timer`, `reviewers`, `prevent_self_review`), `GET /repos/{repo}/codeowners/errors` in `hygiene()`, and live-probe docstrings (`G1`, `G2`/`Q1`, `G3`, `G7`, `G8`/`Q2`).
  - `template/.config/mise/tasks/repo/gen.jinja` *(protected; applied via maintainer patch)*: fixed `_owner_glob()` / `codeowners()` so `**/AGENTS.md` renders without a leading slash (`G3`), and updated stale `pr / title` comment (`T10` sync).
  - `template/.config/mise/tasks/repo/pr.jinja` *(protected; applied via maintainer patch)*: updated header comment from `maintenance.yml` to `main.yml (coverage-baseline)` (`G9`, `T15 G2`).
  - `template/.github/settings.toml.jinja`: derived `[environments.release]` `reviewers` from `release`-access `maintainers` with `prevent_self_review = true` on `council` or 2+ reviewers (`G7`, `T13 G4`); enabled `required_approving_review_count = 1`, `dismiss_stale_reviews_on_push = true`, `require_code_owner_review = true`, and `required_review_thread_resolution = true` for `council` rulesets (`G4`); updated `[actions.execution]` and `[rulesets]` comments (`G2`, `G8`).
  - `.github/settings.toml` *(protected; applied via maintainer patch)*: removed `branches = ["main"]` on `[environments.agents]`, added `exclude = ["refs/heads/release/next"]` on `[rulesets.release-branches]`, updated `required_status_checks = ["ci-ok", "pr | title"]`, fixed `.github/SECRETS.md`, and removed stale `W1`/`W11`/`W12`/`W31` comments (`G5`, `G2`).
  - `template/.github/workflows/pr-report.yml.jinja`: added `sync-labels: true` to `actions/labeler` (`G6`).
  - `template/.github/workflows/weekly.yml.jinja`: added `'actions': 'read'` to `ci.bots_token(...)` in `settings-drift` (`G2`/`G9`).
  - `blocks/core/block.toml`: added `coverage-baseline (main.yml)` and `actions (for variables, runners and policies)` to `BOTS_APP_CLIENT_ID` (`G9`).
  - `tests/integration/test_{rendered_scripts,github_files}.py`: added assertions covering `integration_id = 15368`, branch/tag/override `bypass_mode`, `actions/policies?has_parents=false`, `protection_rules` drift checking, `/codeowners/errors`, `**/AGENTS.md` glob rendering, `sync-labels: true`, `permission-actions: read`, `council` review + release environment rendering, and `test_root_settings_parity` (`Q4`).
- **Propagated & Checked:**
  - `mise run self`, `mise run gen`, `mise run snapshots` -> exit `0` (updated `.config/blocks.toml`, `.config/mise/tasks/repo/{_readme.py,apply,gen,pr}`, `.github/workflows/{pr-report,weekly}.yml`, `.github/CODEOWNERS`, `.github/SECRETS.md`, and `tests/snapshots/{general,minimal,polyglot,python}`).
  - `mise run self --check` & `mise run gen --check` -> exit `0` (`self-hosted files are current`).
  - `mise run python:lint` (`ruff`), `mise run python:types` (`ty`), `mise run python:test-unit` (`237 passed in 3.08s`) -> exit `0`.
  - `.venv/bin/pytest -n 0 tests/integration/test_rendered_scripts.py tests/integration/test_github_files.py -k "((test_ruleset_status_check_pinning or test_environment_protection_rules or test_codeowners_preserves or test_labeler_sync or test_root_settings_parity) and python and not full and not pairwise) or test_council_rulesets"` -> `30 passed, 1 skipped` (`python` parity assertion passed; `minimal`/`general` skipped).
  - Direct tool checks on T16 targets (`yamllint`, `taplo lint`, `jactionlint`, `zizmor`) -> exit `0` (`No findings to report`). Note: full `mise run check` halted inside `core:lint` on pre-existing untracked issues in unrelated `plans/research/` briefs (7 `rumdl` issues in `17`/`19`/`38`/`42`/`44`/`45` and 5 `reuse lint` errors in `23`/`25`); full matrix `mise run test-int` across all `6,043` items was not run serially in full (targeted T16 + docs suites passed).
- **Pending Live GitHub API Probe (`Q1`):**
  1. Confirm exact `2026-03-10` `/repos/{owner}/{repo}/actions/policies` JSON rule `type`/`parameters` schemas for `workflow_dispatch: "admins"` actor restriction and `Require workflow lockfile`.
  2. Confirm `weekly.yml`'s Bots App token (`actions: read` + `administration: read`) reads `/actions/policies?has_parents=false` and `/actions/variables` without `403`.
  3. Confirm `GET /repos/{owner}/{repo}/codeowners/errors` returns zero errors after pushing `.github/CODEOWNERS` with `**/AGENTS.md`.

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/workflows/github-settings-and-bots-app.md` *(authored from [the universal doc template](../../.config/docs/doc-template.md), `technical` profile; `27` unique verified external URLs, zero duplicate URLs)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, `.config/vale/styles/config/vocabularies/Project/accept.txt` (`Peribolos`, `Probot`), [the PRD](../docs-deep-dives-prd.md) (`T16` -> `Done`, progress `11 / 44`)
- **Verification Results:**
  - [x] Zero `<!-- TEMPLATE:` markers (`test_hand_authored_docs_use_portable_markdown` + `test_docs_site.py`: `44 passed, 10 skipped` non-polyglot cases) and portable Markdown (`0` `!!!`, `===`, `# (N)!`, or `<br/>`)
  - [x] `rumdl check` on `docs/concepts/workflows/github-settings-and-bots-app.md`, `docs/concepts/index.md`, `plans/research/16-github-settings-and-bots-app.md`, `plans/docs-deep-dives-prd.md` -> `0` issues
  - [x] `lychee --offline` on T16 docs (`0` errors) and `mise run docs:links` (`zensical build --strict` 0 issues; `9139 Total, 8218 OK, 0 Errors`)
  - [x] `vale --config .config/vale.ini docs/concepts/workflows/github-settings-and-bots-app.md docs/concepts/index.md` -> `0 errors, 0 warnings, 0 suggestions` *(pre-existing `docs:prose` shows `12` errors solely in `docs/DEVELOPING.md`)*
  - [x] `mise run self --check` -> `self-hosted files are current` (`exit 0`)

### Post-Completion Verification Audit & Issues Log *(Review Gate)*

#### 1. Gap & Decision Verification (`G#` / `Q#` vs. Live Repo)

| ID | Approved Decision | Live Disk Verification | Status | Notes / Cross-Task Ref |
| :--- | :--- | :--- | :--- | :--- |
| **G1** | Pin `integration_id = 15368` on `required_status_checks` with dict override support | Verified `GITHUB_ACTIONS_INTEGRATION_ID = 15368` and dict passthrough in `template/.config/mise/tasks/repo/apply.jinja` + `.config/mise/tasks/repo/apply`, tested in `test_ruleset_status_check_pinning_and_bypass_modes` | `Verified` | — |
| **G2 / Q1** | Implement offline `/actions/policies?has_parents=false` (`2026-03-10`), update comments/docs, document live-probe items | Verified `/actions/policies?has_parents=false`, `2026-03-10` header, updated `manual_steps()` docstring in `apply.jinja`, updated comments in `settings.toml.jinja` & `.github/settings.toml`, `'actions': 'read'` in `weekly.yml{.jinja,}`, and `> [!IMPORTANT]` live-probe block in essay | `Partially Applied` | 3 live GitHub API probes still pending execution against a live remote repo |
| **G3** | Preserve `**/AGENTS.md` in `_owner_glob()` / `codeowners()`; check `/codeowners/errors` in `hygiene()` | Verified `_owner_glob()` in `gen.jinja`/`gen`, `**/AGENTS.md` at `.github/CODEOWNERS:72`, `repos/{repo}/codeowners/errors` in `apply.jinja`/`apply`, tested in `test_codeowners_preserves_double_star_glob` & stub test | `Verified` | Offline verified cleanly; live GitHub `/codeowners/errors` probe still pending (`Q1`) |
| **G4** | Enforce `1` approval, stale dismissal, `CODEOWNERS` review, and thread resolution on `council` branch rulesets (`0` on `single`) | Verified conditional `pull_request` block in `template/.github/settings.toml.jinja:187-191,203-207`, tested by `test_council_rulesets_and_release_environment` | `Verified` | — |
| **G5 / Q4** | Sync root `.github/settings.toml` with `python` render and add structural parity test | Verified `agents` omitted `branches`, `release-branches` `exclude = ["refs/heads/release/next"]`, `required_status_checks = ["ci-ok", "pr | title"]`, stale `W*` codes removed, `branch_protection_rule` synced, and `test_root_settings_parity` | `Verified` | Minor stale `(renovate.yml)` comment at `.github/settings.toml:42` left behind by `T14` |
| **G6** | Add `sync-labels: true` on `actions/labeler` in `pr-report.yml` | Verified `sync-labels: true` in `template/.github/workflows/pr-report.yml.jinja` & `.github/workflows/pr-report.yml`, tested by `test_labeler_sync_and_drift_actions_read` | `Verified` | Compatible with `T11`'s `AUTHOR_IS_BOT` addition |
| **G7** | Check `wait_timer`, `reviewers`, `prevent_self_review` in `--check`; derive multi-reviewer `release` env + `prevent_self_review` | Verified `_release_reviewers` + `prevent_self_review` in `settings.toml.jinja:110-120` and `protection_rules` check in `apply.jinja`/`apply`, tested in `test_council_rulesets_and_release_environment` & `StubGh` test | `Verified` | Absorbs `T13 G4` cleanly |
| **G8 / Q2** | Default `bypass_mode` to `"pull_request"` on branch rulesets and `"always"` on tags (with override) | Verified `"always" if target == "tag" else "pull_request"` in `apply.jinja`/`apply`, tested in `test_ruleset_status_check_pinning_and_bypass_modes` | `Verified` | — |
| **G9** | Update `BOTS_APP_CLIENT_ID` `used_by`/`how` in `block.toml` & fix `repo:pr` comment (`main.yml`) | Verified `blocks/core/block.toml:46-47`, `.github/SECRETS.md:13`, and `repo/pr{.jinja,}:14` | `Verified` | Absorbed `T15 G2` (`pr.jinja`) and adapted by `T14` (`dependencies.yml`) |
| **G10 / Q3** | Keep `[[labels]]` management strictly additive | Verified `plan()` in `apply.jinja` only emits `POST`/`PATCH` (zero label `DELETE` calls) | `Verified` | — |
| **G11** | Keep `2022-11-28` base API version and static PEM `BOTS_APP_PRIVATE_KEY` | Verified `DEFAULT_API_VERSION = "2022-11-28"` in `apply.jinja` and `secrets.BOTS_APP_PRIVATE_KEY` in `includes/ci.jinja` | `Verified` | — |

#### 2. Concept Doc Alignment Check (`docs/concepts/workflows/github-settings-and-bots-app.md`)

Re-read all 174 lines on disk (`2026-11-27`):

- **Formatting, Mermaid & Links:** Zero non-portable Markdown constructs (no non-GFM admonitions, tabs, code annotations, HTML line breaks, or unstripped template markers), single core `flowchart LR` Mermaid block with plain quoted labels and `-->` edges only, `27` unique external URLs (zero duplicates, every external URL verified in Stage A's table), all 11 relative cross-links resolve on disk, `0` `rumdl` issues, `0` `lychee` link errors (`docs:links`: `10416 Total, 9266 OK, 0 Errors`), and `0` Vale errors (`docs:prose`: `0 errors, 0 warnings, 0 suggestions in 62 files`).
- **Four minor accuracy / cross-task alignment discrepancies found:**
  1. Line 137 refers to `` `apply.py`'s `environment_call()` `` instead of `` `repo:apply`'s `environment_call()` `` (rendered task `.config/mise/tasks/repo/apply` has no `.py` suffix).
  2. Line 89 introduces *"Three design rules govern `ruleset_call()`"* followed by four bullets (`integration_id` pinning, `pull_request` bypasses, `strict = false`, and `single` vs. `council` reviews).
  3. Line 173 (`See Also`) links `T09`, `T10`, `T11`, `T12`, `T13`, `T15`, and `T08`, omitting `T14`'s published [`dependency-automation.md`](../../docs/concepts/workflows/dependency-automation.md) even though lines 60 and 148 already reference `dependency_updater` and `dependencies.yml`.
  4. Line 101 omits `branch_protection_rule` (added to `ci.workflow_events` by `T15`), and line 140 documents keyless `copilot-requests: write` ahead of `repo/{apply,gen}.jinja` dropping `COPILOT_GITHUB_TOKEN` from `ENGINE_SECRETS`.
- **Blueprint Coverage:** Existing diagram (`Control-Plane Architecture`) and tables cleanly capture control flows and rulesets; adding the full 14-row ownership matrix is unnecessary in the essay beyond noting any minor accuracy cleanups in Follow-Up Fixes.

#### 3. Cross-Task Changes, Regressions & Issues Surfaced

1. **Cross-Task Drift (`T12` -> `T16`, Secret Hygiene):** `template/.config/mise/tasks/repo/apply.jinja:76` (`.config/mise/tasks/repo/apply:74`) and `template/.config/mise/tasks/repo/gen.jinja:134` (`.config/mise/tasks/repo/gen:132`) still include `"copilot": "COPILOT_GITHUB_TOKEN"` in `ENGINE_SECRETS`, even though `T12` switched `copilot` CI jobs to keyless `copilot-requests: write`. On renders with `agent_engine = "copilot"`, `repo:gen` writes a stale PAT requirement into `.github/SECRETS.md` and `repo:apply --check` falsely flags missing `COPILOT_GITHUB_TOKEN` in `agents`. *(Protected `.config/mise/tasks/repo/` paths under `guard.py`.)*
2. **Cross-Task Stale Comment (`T14` -> `T16`, Self-Hosted Settings):** Root `.github/settings.toml:42` still reads `Renovate opens the security PRs (renovate.yml)` after `T14` renamed the workflow to `dependencies.yml` (`template/.github/settings.toml.jinja:46` already says `(dependencies.yml)`). *(Protected `.github/settings.toml` path under `guard.py`.)*
3. **Cross-Task Updates Verified Clean (`T09`–`T15`):** `pr-report.yml` (`T11` `AUTHOR_IS_BOT` guard), `template/.github/settings.toml.jinja` (`T12` `has_agent_workflows()`, `T13 G4` `council` `prevent_self_review`, `T14` conditional `automated_security_fixes`, `T15` `branch_protection_rule`), `blocks/core/block.toml` (`T14` `dependencies.yml`), `weekly.yml` (`T15` `29 7 * * 0` cron, `CORE_HOOKS_ALL`, `fuzz` cache, job summaries), and `repo/gen.jinja` (`T14` `dependabot()`) all coexist cleanly with `T16` changes.
4. **Live Verification Suite Status (`2026-11-27`):** `mise run format --check`, `mise run core:lint`, `mise run self --check`, `mise run gen --check`, `mise run docs:links`, and `mise run docs:prose` all exited `0` with `0` errors (`docs:prose`: `0 errors in 62 files`; `core:lint` `rumdl`: `0 issues in 138 files`; `lychee` offline `0` errors; `docs:links` `0` errors across `10416` links). All earlier unrelated `plans/research/` `rumdl`/`reuse` and `docs/DEVELOPING.md` Vale errors noted during Stage C–D are now resolved. One non-fatal pre-existing Zensical build log message remains (`Macro rendering failed in reference/python/extensions/fmt.md: No filter named 'job_ids'`), outside `T16`.
5. **Minor Stage A Link Inaccuracy:** Line 23 of this brief links `[Immutable Releases]` to the Workflow Lockfiles changelog URL instead of the Repositories REST API URL (kept verbatim per Stage A preservation rule; queued as an optional brief fix).
6. **Live GitHub API Probes Remaining (`Q1`/`G2`/`G3`):** Live schema for `workflow_dispatch: "admins"` / `Require workflow lockfile`, live Bots App `actions: read` on `/actions/policies?has_parents=false` and `/actions/variables`, and live `GET /codeowners/errors` remain unprobed offline.

#### 4. Proposed Follow-Up Fixes & Turn 2 Resolution (`2026-11-28`)

- **Resolved in Turn 2 (`C1 = Option 1`, `C2 = A`, `C3 = A`, `C4 = A`):**
  1. **Done (`T12` Round 2 / `D4.1` & `D4.2` verified resolved):** Dropped stale `"copilot"` / `"COPILOT_GITHUB_TOKEN"` from `ENGINE_SECRETS` in `template/.config/mise/tasks/repo/{apply,gen}.jinja`, and `.github/settings.toml:43` already reads `(dependencies.yml)`.
  2. **Done (`C2 = A` / `D1.3 = B`):** Moved `.github/settings.toml` out of `PROJECT_OWNED` into `SELF_HOSTED` in `src/template_tools/selfhost.py` with `Overlay(extend={"local_workflows": ("generator.yml",)})` + added `TestManaged.test_settings_overlay` in `tests/unit/test_selfhost.py` + verified `template-tools self --check` (`0` diffs).
  3. **Confirmed (`C1 = Option 1`):** Verified live upstream `actions/create-github-app-token` `v3.4.0` (`f418cff`, `private-key: required: true`, no OIDC) vs. prerelease `v3.4.0-beta` (`305e4ae` / PR `#411` `8240f10`, native dual-mode OIDC restricted to private apps owned by the workflow repository's organization). Kept stable `v3.4.0` + `BOTS_APP_PRIVATE_KEY` across classic workflows and `gh-aw` (`includes/agents.jinja`) so both personal accounts and orgs work uniformly, and documented the upcoming org-only OIDC path cleanly.
  4. **Done (`C3 = A` & `C4 = A`):** Rewrote `docs/concepts/workflows/github-settings-and-bots-app.md` in the newcomer-first 7-part general-approach format (aligned with `bullfrogsec/bullfrog@v0.11.1`, `pr | hygiene`, simplified `pr-report.yml`, `nightly.yml:coverage-baseline`, and `branch_protection_rule`, omitting internal gap IDs/test names), updated `docs/concepts/index.md:56`, fixed stale `pr-report.yml` coverage lines at `docs/concepts/workflows/workflow-architecture-and-security.md:69-73`, and fixed the Stage A line 23 Immutable Releases URL in this brief.
- **Pending Live GitHub API Probe Runbook (`Q1`/`G2`/`G3` — requires live repo with admin rights + installed Bots App):**
  - Run after first remote push and Bots App setup:
    1. **Probe `2026-03-10` rule schemas (`Q1`):** Inspect `GET /repos/{owner}/{repo}/actions/policies?has_parents=false` (`X-GitHub-Api-Version: 2026-03-10`) after configuring `workflow_dispatch = "admins"` and **Require workflow lockfile** in GitHub Settings UI to capture the exact rule `type` and `parameters` fields before automating them in `execution_policy_call()`.
    2. **Probe weekly Bots App `actions: read` scope (`G2`):** Trigger `weekly.yml` (`settings-drift`) and verify the Bots App token reads `GET /repos/{owner}/{repo}/actions/policies?has_parents=false` and `/actions/variables` without returning HTTP `403`.
    3. **Probe `CODEOWNERS` syntax (`G3`):** Run `gh api repos/{owner}/{repo}/codeowners/errors` on `main` and verify `{"errors": []}` with `**/AGENTS.md` present.

#### 5. Verification Sign-Off Record

- **Verification Status:** `Verified (Local Complete — 3 Live GitHub API Probes Documented)`
- **Reviewer:** Mark Kurtz
- **Date:** `2026-11-28`
- **Notes:** Turn 1 (`D1.1`–`D4.4`) and Turn 2 (`C1 = Option 1`, `C2 = A`, `C3 = A`, `C4 = A`) signed off and implemented on `2026-11-28`; `.github/settings.toml` now syncs via `SELF_HOSTED` overlay on `mise run self`, and all local checks (`selfhost` unit suite, `self --check`, `gen --check`, `format --check`, `core:lint`, `python:lint`, `python:types`, `docs:links`, `docs:prose`) pass after the final edit.

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
