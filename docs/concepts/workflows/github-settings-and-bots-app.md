---
title: "Settings as Code, Rulesets, Labels and Bots App"
description: "Why repository governance drifts in web UIs, and how declarative settings, hardened rulesets, fork-safe labeling, and ephemeral GitHub App tokens keep repositories secure and reproducible."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Settings as Code, Rulesets, Labels and Bots App

Repository security erodes whenever branch protections, merge rules, Actions policies, and reviewer teams live only in a web browser. Manual edits drift silently between repositories, unpinned required status checks can be forged by any write-capable token, syntax mistakes in `CODEOWNERS` are ignored without error, built-in `GITHUB_TOKEN` automation stalls without starting CI checks, and static personal access tokens (PATs) turn into high-value breach targets. Treating repository configuration as versioned code in `.github/settings.toml` and reconciling it against GitHub's REST APIs turns governance into a repeatable, auditable workflow rather than tribal memory:

- **Declarative settings and drift reconciliation (`.github/settings.toml` + `repo:apply`):** One readable TOML file defines merge history, security toggles, Actions allowlists and execution policies, deployment environments, rulesets, and additive labels, applied idempotently via `mise run repo:apply` and audited weekly under open-source [`bullfrogsec/bullfrog`](https://github.com/bullfrogsec/bullfrog) egress isolation.
- **Anti-spoofing rulesets and proportional governance:** Branch and tag rulesets bind required checks (`ci-ok` and `pr | hygiene`) to GitHub Actions (`integration_id = 15368`), restrict admin bypasses on branches to `"pull_request"` mode, scale review gates cleanly between solo maintainers (`0` approvals) and multi-maintainer or `council` teams (`1` approval plus `CODEOWNERS`), and keep derived `.github/CODEOWNERS` validated.
- **Scoped environments and ephemeral bot identity (`BOTS_APP_*`):** Secrets stay isolated inside branch-gated and tag-gated environments instead of repository-wide variables, while `actions/create-github-app-token` mints per-job down-scoped installation tokens so dependency updates, coverage ratchets, releases, and drift checks start downstream CI safely without static PATs.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Contributors, maintainers, and platform adopters wanting to understand, reuse in external repositories, or extend `markurtz/hello-agentic`'s repository settings, ruleset, labeling, and Bots App design.
> - **Core Files:** `.github/settings.toml`, `.config/mise/tasks/repo/{apply,gen,pr,lock-actions}`, `.github/{CODEOWNERS,labeler.yml,SECRETS.md}`, `.github/workflows/{pr-hygiene,pr-report,weekly,nightly,dependencies,release-pr,release-manual}.yml`, `includes/{ci,agents}.jinja`, and `src/hello_agentic/selfhost.py`.
> - **Reference Standards:** [OpenSSF OSPS Baseline](https://baseline.openssf.org/) (`OSPS-AC-03.01`, `OSPS-AC-03.02`, `OSPS-AC-04.01`, `OSPS-BR-01.03`, `OSPS-BR-02.01`, `OSPS-QA-03.01`), [GitHub REST API Versions](https://docs.github.com/en/rest/about-the-rest-api/api-versions) (`2022-11-28` and `2026-03-10`), and [Creating Repository Rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository).

## Why UI-Managed GitHub Configuration Breaks Down

Relying on point-and-click repository settings or ad-hoc setup scripts creates five recurring operational failures:

- **Unpinned status checks and retired tag protections:** GitHub retired classic tag protections between May and August 2024 in favor of [Repository Rulesets](https://github.blog/changelog/2024-05-29-sunset-notice-tag-protections/). Even inside rulesets, listing a required check name without an `integration_id` lets any user, PAT, or third-party integration with commit-status write permissions post a fake green check under that context string and satisfy merge gates ([GitHub Rulesets REST API](https://docs.github.com/en/rest/repos/rules)).
- **Silent `CODEOWNERS` failures:** GitHub ignores `CODEOWNERS` files larger than 3 MB and silently skips individual lines containing invalid syntax (such as negation `!`, character ranges `[]`, escaped `\#`, or malformed anchored `/**/` globs) or unresolvable handles ([About code owners](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners#codeowners-syntax)). Misconfigured rules appear healthy until unreviewed edits reach `main`.
- **Credential exposure via `pull_request_target` and GhostAction:** Running `pull_request_target` with pull-request checkouts leaks repository secrets and write tokens to untrusted forks ([GitHub Security Lab: Preventing pwn requests](https://securitylab.github.com/research/github-actions-preventing-pwn-requests/), [Actions secure use guide](https://docs.github.com/en/actions/reference/security/secure-use))—leading GitHub to block [`pull_request_target` by default](https://github.blog/changelog/2026-11-02-pull_request_target-blocked-by-default-december-2/) in public repositories starting December 2, 2026. Likewise, the September 2025 [GitGuardian GhostAction campaign](https://blog.gitguardian.com/ghostaction-campaign-3-325-secrets-stolen/) exfiltrated 3,325 static registry and CI secrets across 817 repositories via injected workflow files, showing why repositories must reject both static publishing tokens and unrecognized workflows.
- **Runtime and policy drift across 2026 Actions changes:** GitHub removed Node 20 from hosted runners on September 23, 2026 ([Node 20 deprecation changelog](https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/)), shipped [Workflow Execution Protections GA](https://github.blog/changelog/2026-09-17-workflow-execution-protections-in-github-actions-generally-available/) (`evaluate` mode and `/actions/policies`) on September 17, 2026, and released [Workflow Dependency Lockfiles GA](https://github.blog/changelog/2026-10-28-github-actions-workflow-lockfiles-are-generally-available/) (`actions.lock`) on October 28, 2026. Without continuous auditing, action pins and workflow event allowances rot quietly.
- **`GITHUB_TOKEN` trigger deadlocks and PAT blast radius:** To prevent infinite recursion loops, pushes, tags, and pull requests created with the built-in `GITHUB_TOKEN` (except dispatch events) do not start downstream CI workflows. Solving that with a static fine-grained PAT leaves a long-lived credential in secrets whose permissions cannot narrow per job.

## Split Control-Plane Architecture

Repository governance separates **offline local derivation** from **online GitHub reconciliation**, feeding both into a weekly zero-SaaS audit loop:

```mermaid
flowchart LR
    cfg["blocks.toml and agents.toml"] --> rgen["mise run repo:gen"]
    rgen --> derived["CODEOWNERS, labeler.yml, SECRETS.md, labels"]
    derived --> settings[".github/settings.toml"]
    settings --> apply["mise run repo:apply"]
    apply --> api["GitHub REST APIs: 2022-11-28 and 2026-03-10"]
    weekly["weekly.yml settings-drift with bullfrog"] --> token["BOTS_APP ephemeral token"]
    token --> check["repo:apply --check --issue"]
    api --> check
    check --> issue["settings-drift issue tracker"]
```

Separating `mise run repo:gen` (pure standard-library file generation with zero network calls) from `mise run repo:apply` (idempotent `gh api` calls) keeps local contributor checks deterministic while giving maintainers one explicit, dry-runnable command for live repository state:

- **Offline checks stay fast and self-contained:** Every derived section in `.github/CODEOWNERS`, `.github/labeler.yml`, `.github/SECRETS.md`, and the `# >>> hello-agentic:repo-gen` label block of `.github/settings.toml` is verified by `mise run gen --check` during ordinary CI without tokens or API calls.
- **Self-hosted template synchronization:** In `markurtz/hello-agentic`, root `.github/settings.toml` is managed through `SELF_HOSTED` overlays in `src/hello_agentic/selfhost.py` (extending `[drift].local_workflows` with `"generator.yml"` while keeping the `# >>> hello-agentic:repo-gen` labels region spliced), so `mise run self` keeps template policy improvements synchronized automatically without duplicating hand-maintained config.

## Declarative Settings, Rulesets, and Ownership

### Config Reconciliation and Weekly Supply-Chain Hygiene (`repo:apply`)

`.config/mise/tasks/repo/apply` wraps GitHub's CLI (`gh api`) in standard-library Python, converting `.github/settings.toml` into ordered API operations paired with `--dry-run` planning, `--check` read-only drift verification, `--issue` lifecycle management, and `--enforce` policy activation:

1. **Merge and repository hygiene (`PATCH /repos/{repo}`):** Enforces squash-only history (`allow_squash_merge = true`, `squash_merge_commit_title = "PR_TITLE"` with `PR_BODY`), auto-branch deletion, `allow_auto_merge`, `allow_update_branch`, `web_commit_signoff_required = true`, and secret scanning with push protection (`repository.security_and_analysis`).
2. **Security toggles (`[security]`):** Synchronizes individual switches documented in the [GitHub Repositories REST API](https://docs.github.com/en/rest/repos/repos): `vulnerability_alerts = true`, `automated_security_fixes` (`true` only when `dependency_updater == "dependabot"` so Dependabot never duplicates self-hosted Renovate), `private_vulnerability_reporting = true`, and `immutable_releases = true`.
3. **Actions allowlist and `2026-03-10` execution policies (`[actions]`):** Enforces `allowed_actions = "selected"`, `sha_pinning_required = true`, `github_owned_allowed = true`, `verified_allowed = true`, and `patterns_allowed` derived from the repository's SHA-pinned `uses` map (such as `bullfrogsec/bullfrog@*`, `amannn/action-semantic-pull-request@*`, `renovatebot/github-action@*`); keeps `GITHUB_TOKEN` read-only by default (`can_approve_pull_request_reviews = false`); sets 14-day artifact/log retention; and reconciles `[actions.execution]` (`restrict_action_events` across allowed triggers including `branch_protection_rule`, while denying `pull_request_target` and discussion triggers) against `/repos/{repo}/actions/policies?has_parents=false` using header `X-GitHub-Api-Version: 2026-03-10` in `evaluate` or `--enforce` (`active`) mode. Remaining repository UI controls not yet mapped cleanly to stable `2026-03-10` schema rules (such as `workflow_dispatch = "admins"` and **Require workflow lockfile** where `.github/workflows/actions.lock` exists) are printed clearly as operator guidance at the end of `repo:apply`.
4. **Environments, rulesets, Pages, and labels:** Reconciles deployment environments and branch/tag rules, repository rulesets (`includes_parents=false` to avoid collisions with organization-inherited rulesets), GitHub Pages branch configuration once docs deploy, and repository labels.

Beyond static config diffs, `repo:apply --check` audits live repository state each Sunday in `weekly.yml` (`settings-drift`, wrapped in `bullfrogsec/bullfrog` egress blocking with `disable_sudo: true`, zero third-party SaaS tokens, and `cache-mode: none`):

- **Forbidden static registry secrets:** Fails if `NPM_TOKEN`, `PYPI_*`, or `CARGO_REGISTRY_TOKEN` appears at repository or environment scope, enforcing OpenID Connect (OIDC) trusted publishing instead.
- **Runners, rogue workflows, and Node runtime floors:** Fails if persistent self-hosted runners appear under `/actions/runners`, if `.github/workflows/` contains unrecognized workflows outside `[drift].local_workflows` (while permitting template/Renovate/lockfile/`gh-aw` files), or if any third-party action still targets `node20` or older instead of Node 24.
- **Live `CODEOWNERS` syntax validation:** Queries `GET /repos/{owner}/{repo}/codeowners/errors` whenever `.github/CODEOWNERS` exists so broken syntax or invalid reviewer handles raise drift alerts immediately.

### Anti-Spoofing Rulesets and Proportional Governance

`.github/settings.toml` defines three repository rulesets tailored to how code flows from pull requests to releases:

| Ruleset | Target & Scope | Bypass Policy | Protection & Merge Rules |
| :--- | :--- | :--- | :--- |
| **`main`** | `~DEFAULT_BRANCH` (`branch`) | `admin` (`bypass_mode = "pull_request"`) | Blocks deletion, force-pushes, and non-linear history; requires `ci-ok` + `pr \| hygiene` (`integration_id = 15368`, `strict = false`); squash-only merges; scales from `0` approvals (solo `single`) to `1` + stale dismissal + `CODEOWNERS` + thread resolution (`council` or `>= 2` maintainers). |
| **`release-branches`** | `refs/heads/release/*`, excluding `refs/heads/release/next` (`branch`) | `admin` (`bypass_mode = "pull_request"`) | Mirrors `main` protections while excluding `release/next` so `release-pr.yml` can force-update the release pull-request branch and `agent-changelog` can append release notes cleanly. |
| **`release-tags`** | `refs/tags/v*` (`tag`) | `bots` App + `admin` (`bypass_mode = "always"`) | Blocks tag creation, edits, and deletions for everyone else so only automated releases (plus emergency admin fallback) can mint `v*` tags. |

Four design principles govern these rulesets:

- **Pin `integration_id = 15368` by default:** Plain string contexts in `required_status_checks` expand automatically to GitHub Actions' official integration ID (`15368`), closing status-spoofing gaps while still allowing explicit `{ context = "...", integration_id = <id> }` entries for external apps.
- **Audit-trail admin bypasses on branches (`pull_request` vs. `always`):** Branch rulesets default `bypass_mode` to `"pull_request"` so even emergency check overrides produce a reviewable pull request rather than direct pushes, whereas tag rulesets keep `"always"` because Git tags have no pull request flow.
- **Non-blocking check freshness with full post-merge CI (`strict = false`):** Keeping `strict = false` avoids forcing every open pull request to rebase after unrelated merges; instead, `main.yml` re-runs the full test matrix on every push to `main` and opens a `ci-failure` issue if semantic conflicts emerge (see [The Staged CI Pipeline and PR Gate](ci-pipeline-and-pr-checks.md)).
- **Governance scaling (`single` vs. `council` and multi-maintainer teams):** GitHub prevents pull-request authors from approving their own changes, so solo (`single`, 1 maintainer) repositories set `required_approving_review_count = 0` to avoid deadlocking merges. Whenever `governance_model` is `"council"` or two or more maintainers are present, rulesets turn on `1` approving review, stale-review dismissal, `CODEOWNERS` review, and thread resolution, aligning directly with OpenSSF OSPS Baseline (`OSPS-AC-03.01`).

### Last-Match-Wins `CODEOWNERS`, Safe Path Labeling, and Additive Labels

- **Ordering and recursive globs in `.github/CODEOWNERS`:** `repo:gen` assigns `* @<lead>` first, block paths per owner second, and `[protected].paths` plus `[protected].review` **last** (owned by `lead` and every `"admin"` maintainer) so GitHub's last-matching-pattern precedence guarantees admin review on `.github/**`, `.config/mise/**`, and agent instruction files even inside another block's directory. Leading `**/` patterns (such as `**/AGENTS.md`) remain unanchored rather than prepending `/` into invalid `/**/AGENTS.md` lines.
- **Fork-safe path labeling (`workflow_run` + `sync-labels: true`):** Rather than running `pull_request_target` on pull-request open, `pr-report.yml` runs after `pr.yml` finishes using a read-only `default_branch` checkout and [`actions/labeler`](https://github.com/actions/labeler) (`v7.0.0`) with `sync-labels: true`, automatically adding and removing `block:*` path labels without disturbing manual labels like `ci:full` or `release:rc`.
- **Non-destructive additive labels:** `repo:apply` compares `[[labels]]` case-insensitively and issues only `POST` (missing) or `PATCH` (color/description drift), never deleting custom triage labels or GitHub defaults created outside `.github/settings.toml`. Fixed triage labels include `accessibility` alongside standard type, priority, and workflow tags.

## Scoped Environments and Ephemeral Bot Identity

### Deployment Environment Isolation

Repository credentials (aside from non-secret repository variables) live inside named deployment environments rather than repository-level secrets:

- **`release` approval gate (`[environments.release]`):** `settings.toml.jinja` populates reviewers from maintainers carrying `release` access (falling back to the lead maintainer), wraps them in `# >>> hello-agentic:release-reviewers` so `mise run repo:gen` keeps `reviewers` and `prevent_self_review` synced from `.config/community.toml` post-copy (warning cleanly when absent in older repos), and enables `prevent_self_review = true` for `council` governance or teams of two or more reviewers. During `--check`, `repo:apply` inspects resolved user logins/team slugs, `wait_timer`, and `prevent_self_review` inside `protection_rules`, aborting if any lookup resolves empty or points to an organization login.
- **Tag-only registry environments (`pypi`, `crates`, `npm`):** Bind exclusively to `tags = ["v*"]` so branches can never access publishing steps or OIDC claims.
- **Branch-restricted and delivery environments (`pages`, `ghcr`, `bots`, `dhi`):** `bots` restricts its credential strictly to `branches = ["main"]`, while `dhi` stores read-only container pull credentials.
- **Unbranched agent execution (`[environments.agents]`):** Omits `branches = ["main"]` intentionally because pull-request agent workflows (`agent-review` on open pull requests, `agent-changelog` on `release/next`) run on `refs/pull/<n>/merge`, relying instead on strict `min-integrity` and same-repository filters while using keyless `copilot-requests: write` when `agent_engine == 'copilot'` (see [CI Agents with GitHub Agentic Workflows (`gh-aw`)](agent-workflows.md)).

### Solving `GITHUB_TOKEN` Deadlocks With `BOTS_APP_*`

Multiple automated workflows create branches, commits, pull requests, or tags whose downstream CI workflows must trigger automatically:

- **`dependencies.yml` and `nightly.yml` (`coverage-baseline` via `repo:pr`):** Push bot-authored commits (using `gh auth setup-git` without writing tokens into `.git/config`) so `pr.yml`, `pr-hygiene.yml`, and `gh pr merge --auto --squash` run immediately.
- **`release-pr.yml` and `release-manual.yml`:** Mint `v*` release tags using `Integration` ruleset bypasses so `release.yml` fires reliably on tag push.
- **`weekly.yml` (`settings-drift`):** Reads repository settings, Actions policies, and `CODEOWNERS` errors while managing a single `settings-drift` issue.

All of those callers share `ci.bots_token(permissions)` in `includes/ci.jinja`, invoking [`actions/create-github-app-token`](https://github.com/actions/create-github-app-token) (pinned by full SHA at `v3.4.0`) with two placements:

1. **`BOTS_APP_CLIENT_ID` as a repository variable:** Jobs evaluate `if: vars.BOTS_APP_CLIENT_ID != ''` *before* binding `environment: bots`, letting repositories without a Bots App skip gracefully rather than failing at setup, while preferring `client-id` over deprecated numeric `app-id` inputs.
2. **`BOTS_APP_PRIVATE_KEY` inside the `bots` environment:** Stored in the `main`-protected environment (and optionally mirrored into `agents` for `gh-aw` `safe-outputs.github-app` with `ignore-if-missing: true`), exchanged at runtime for a single-repository installation token scoped via explicit `permission-*` inputs (`contents`, `pull-requests`, `issues`, `workflows`, or `actions: read` for drift checks), and automatically revoked in the action's `post` step.

Upstream `actions/create-github-app-token` also introduced experimental OIDC authentication (`id-token: write`, eliminating `private-key`) in prerelease `v3.4.0-beta`, scoped specifically to private GitHub Apps owned by the workflow repository's organization. Keeping stable `v3.4.0` with `BOTS_APP_PRIVATE_KEY` ensures uniform behavior across personal accounts, organization repositories, and `gh-aw` `safe-outputs` until key-free App OIDC stabilizes across account types.

## Trade-Offs and Rejected Alternatives

| Decision Area | Adopted Approach | Alternative Rejected | Trade-Off Accepted |
| :--- | :--- | :--- | :--- |
| **Settings-as-code engine** | In-repo `.github/settings.toml` + stdlib Python `repo:apply` via `gh` | [`integrations/terraform-provider-github`](https://github.com/integrations/terraform-provider-github) or [`github-community-projects/safe-settings`](https://github.com/github-community-projects/safe-settings) / [`repository-settings/app`](https://github.com/repository-settings/app) | Zero Terraform state backends, HCL toolchains, or hosted Probot apps with org-wide `Administration: write`; large organizations managing dozens of uniform repositories should layer Organization Rulesets + Custom Properties on top. |
| **Bot automation credential** | Owner GitHub App (`BOTS_APP_*`) with per-job `permission-*` via `actions/create-github-app-token@v3.4.0` | Fine-grained static PAT or external KMS token brokers | Short-lived, job-scoped installation tokens trigger CI cleanly and supply a ruleset `Integration` bypass actor without third-party cloud dependencies; requires one-time App setup and PEM storage in `environment: bots` across both org and personal accounts. |
| **PR path labeling** | `actions/labeler@v7` inside `workflow_run` (`pr-report.yml`) with `sync-labels: true` | `pull_request_target` labeler trigger | Preserves strict fork isolation and avoids GitHub's `pull_request_target` public-repo default block, trading ~2–5 minutes of post-CI delay for safer read-only PR handling. |
| **Label deletion policy** | Additive-only `POST` / `PATCH` sync | Full mirroring (`DELETE` unlisted labels) | Prevents accidentally wiping ad-hoc triage labels or GitHub defaults; retired labels are removed manually if no longer wanted. |

> [!WARNING]
> **When to Override These Defaults**
>
> Teams whose repositories integrate external merge-queue checks outside GitHub Actions can declare explicit `{ context = "...", integration_id = <app_id> }` tables inside `required_status_checks`. Once `evaluate` telemetry confirms every active workflow trigger matches `[actions.execution].allowed_events`, maintainers with security sign-off can promote execution protections to `active` via `mise run repo:apply --enforce`.

## Adopting or Extending This Architecture

### Adapting Outside `markurtz/hello-agentic`

Repositories built outside Copier can adopt these controls incrementally in three steps:

1. **Declare settings and pin status checks:** Move merge rules, rulesets (`integration_id = 15368`, branch `"pull_request"` admin bypass), and environment definitions into one tracked file (such as `.github/settings.toml`) reconciled via an idempotent `gh api` script plus a weekly cron check wrapped in `bullfrogsec/bullfrog`.
2. **Isolate triggers and `CODEOWNERS`:** Keep pull-request validation read-only, move `actions/labeler` (`sync-labels: true`) into a default-branch `workflow_run` workflow, put sensitive infrastructure globs last in `.github/CODEOWNERS`, and query `GET /repos/{owner}/{repo}/codeowners/errors` during drift checks.
3. **Replace static PATs with a down-scoped Bots App:** Store the App's `client-id` in a repository variable for clean `if:` gating, isolate its PEM private key inside a branch-protected environment, and request only minimal `permission-*` scopes per job.

### Extending Internally in `markurtz/hello-agentic`

Inside generated repositories and the template itself:

- **Customize repository rules, labels, or workflows:** Edit `.github/settings.toml` (adding repository-specific workflows to `[drift].local_workflows`, extending `[[labels]]`, or tuning rulesets), add secrets/variables via `blocks/<block>/block.toml` (`[[secrets]]`), update protected globs in `.config/agents.toml`, regenerate derived files with `mise run repo:gen`, and push changes with `mise run repo:apply`.
- **Self-hosted generator overrides:** When adapting root-only overrides inside `markurtz/hello-agentic` itself (such as `[drift].local_workflows` or a future `[bots].app_slug`), register an `Overlay` for `".github/settings.toml"` in `src/hello_agentic/selfhost.py` so `mise run self` keeps all shared template rules synced automatically.

## See Also and References

- **Companion workflow concepts:** [GitHub Actions and Supply-Chain Hardening](workflow-architecture-and-security.md) · [The Staged CI Pipeline and PR Gate](ci-pipeline-and-pr-checks.md) · [Post-Merge Verification, Failure Issues and Previews](post-merge-and-preview-workflows.md) · [Scheduled Hygiene, Nightly, Weekly and Security](scheduled-hygiene-and-security-workflows.md) · [CI Agents with GitHub Agentic Workflows (`gh-aw`)](agent-workflows.md) · [Release Engineering and Trusted Publishing](release-workflows.md) · [Dependency Automation, Cooldowns and Update Pipelines](dependency-automation.md)
- **Operational setup, files, and security docs:** [Governance and Maintainer Accountability](../files/governance-and-maintainers.md) · [Designing `CONTRIBUTING.md`, Issue Forms, and PRs](../files/contributing-and-pr-experience.md) · [Community Health Files and Organization Defaults](../files/community-health-and-org-defaults.md) · [GitHub Setup and Releasing](../../guides/github-setup.md) · [Security Baseline](../../project/security-baseline.md)
- **External OSS benchmarks referenced in this pattern:** [`rust-lang/team`](https://github.com/rust-lang/team) · [`open-telemetry/opentelemetry-collector`](https://github.com/open-telemetry/opentelemetry-collector) · [`pydantic/pydantic`](https://github.com/pydantic/pydantic) · [`kubernetes/org`](https://github.com/kubernetes/org) · [`nodejs/node`](https://github.com/nodejs/node) · [`python/cpython` `CODEOWNERS`](https://github.com/python/cpython/blob/main/.github/CODEOWNERS) · [`Homebrew/brew`](https://github.com/Homebrew/brew)
