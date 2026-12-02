---
title: "GitHub Actions and Supply-Chain Hardening"
description: "A layered model for hardening GitHub Actions: least-privilege identity, SHA pinning with workflow lockfiles, fork-safe trigger splits, cache trust tiers, open-source runtime egress filtering, and layered static analysis."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# GitHub Actions and Supply-Chain Hardening

Most CI/CD compromises do not start with a leaked maintainer password; they chain small gaps across permissive tokens, mutable third-party actions, shared build caches, and unrestricted outbound runner networking. Relying on a single safeguard such as OIDC trusted publishing or action SHA pinning breaks down whenever untrusted pull-request code poisons a build cache or a hijacked composite dependency steals secrets from runner memory. Instead of trusting any single check, `markurtz/hello-agentic` composes six independent boundaries from trigger entry through release attestation—built strictly on native GitHub controls and open-source tooling with zero third-party SaaS dependencies.

- **Default-deny identity and immutable pins:** Every workflow starts with empty `permissions: {}` and read-only repository defaults, pins third-party actions to full 40-character commit SHAs under an explicit allowlist, resolves local actions via self-repository `$/` syntax, and supports `.github/workflows/actions.lock` for transitive composite dependencies.
- **Trigger, cache, and runner isolation:** Read-only `pull_request` workflows stay separated from default-branch `workflow_run` writers via live API checks, GitHub's `cache-mode` isolates untrusted caches at the service layer, and Linux VM jobs enforce outbound allowlists with [`bullfrogsec/bullfrog`](https://github.com/bullfrogsec/bullfrog) reporting straight to `$GITHUB_STEP_SUMMARY`.
- **Automated linting and policy parity:** `jdx/jactionlint`, `zizmor`, and CodeQL audit workflows locally and in CI, while `mise run repo:apply` keeps repository rulesets and GitHub Actions execution protections aligned with code.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Maintainers, security engineers, and downstream adopters looking to understand, reuse, or extend hardened CI/CD patterns inside generated projects or external repositories.
> - **Core Files:** `includes/ci.jinja`, `.github/workflows/*.yml`, `.github/actions/{setup,pr-info,ci-failure}/action.yml`, `.github/settings.toml`, `.config/{jactionlint.yaml,zizmor.yml}`, `.config/mise/tasks/{core/lint,core/security,repo/lock-actions,repo/apply,repo/gen}`, `.github/SECURITY.md`, and `tests/integration/test_{github_files,rendered_scripts}.py`.
> - **Standards:** [OpenSSF OSPS Baseline `v2026.08.28`](https://baseline.openssf.org/versions/2026-08-28) (`OSPS-AC-04.01`, `OSPS-BR-01.01`, `OSPS-BR-01.03`), [OWASP Top 10 CI/CD Security Risks](https://owasp.org/www-project-top-10-ci-cd-security-risks/) (`CICD-SEC-4`, `CICD-SEC-8`, `CICD-SEC-9`), [SLSA `v1.1`](https://slsa.dev/spec/v1.1/levels), and [OpenSSF Scorecard](https://github.com/ossf/scorecard).

## Why Single-Layer Workflow Hardening Fails

Real-world GitHub Actions incidents show why isolated controls leave exploitable seams between build stages:

- **Mutable tags defeat caller isolation:** Compromised maintainer tokens have repeatedly been used to force-push malicious code onto existing version tags—seen in [`tj-actions/changed-files` (`CVE-2025-30066`)](https://github.com/advisories/GHSA-mrrh-fwg8-r2c3), [`reviewdog/action-setup` (`CVE-2025-30154`)](https://github.com/advisories/GHSA-qmg3-hpqr-gqvc), and [`aquasecurity/trivy-action` (`CVE-2026-33634`)](https://github.com/advisories/GHSA-69fq-xp46-6x23)—turning passing lint or scan steps into silent memory-dumping credential harvesters unless pins are immutable and egress is blocked.
- **Poisoned caches bypass OIDC and provenance:** Research like [`Cacheract`](https://github.com/AdnaneKhan/Cacheract) demonstrated that branch-level caches persist exploits across runs. In May 2026, a supply-chain attack on TanStack Router chained a `pull_request_target` checkout with poisoned npm caches to extract short-lived OIDC tokens from `/proc/<pid>/mem` on `main` and publish malicious packages carrying valid build provenance. Separating triggers and locking caches with platform [`cache-mode`](https://github.blog/changelog/2026-09-10-control-github-actions-cache-access-with-cache-mode/) and [Workflow Execution Protections](https://github.blog/changelog/2026-09-17-workflow-execution-protections-in-github-actions-generally-available/) closes that cross-run bridge.
- **Direct action SHAs alone miss transitive dependencies:** Even when workflow YAML pins a composite action to a full SHA, unpinned nested `uses:` calls inside that action can drift unless pinned in a [Workflow Dependency Lockfile (`.github/workflows/actions.lock`)](https://github.blog/changelog/2026-10-28-github-actions-workflow-lockfiles-are-generally-available/). On hosted runners, removing Node 20 in favor of [Node 24 runtimes](https://docs.github.com/en/actions/using-github-hosted-runners/about-github-hosted-runners) likewise makes runtime tracking part of routine action hygiene.

Benchmarking active open-source projects—including [`zizmorcore/zizmor`](https://github.com/zizmorcore/zizmor), [`astral-sh/uv`](https://github.com/astral-sh/uv), [`jdx/mise`](https://github.com/jdx/mise), and `ossf/scorecard`—shows wide adoption of `permissions: {}`, `persist-credentials: false`, SHA pinning, and `zizmor`, while runtime egress firewalls, lockfile verification, and automated policy checks are less uniform. Combining all six layers creates repeatable baseline protection across repositories.

## How the Six Layers Work Together

Every workflow separates untrusted pull-request validation from credentialed `main` and release automation, enforcing boundaries at identity, trigger, cache, network, and static-analysis seams:

```mermaid
flowchart LR
    pr["Pull request event"] --> checks["pr.yml read-only checks"]
    checks --> mode["cache-mode read"]
    checks --> info["pr-info API check"]
    info --> wr["workflow_run default branch"]
    wr --> nocache["cache-mode none + egress block"]
    push["Push or v tag"] --> rel["release.yml + OIDC"]
    rel --> nocache
```

### 1. Default-Deny Permissions and Ephemeral Identity

Following [GitHub's Actions security hardening guide](https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions), every classic workflow declares `permissions: {}` at top level and grants narrow per-job scopes (`contents: read` for checks, `id-token: write` only on OIDC publishing and attestation jobs, and `contents: write` only on release or GitHub Pages publish steps). Repository defaults in `.github/settings.toml` keep `default_workflow_permissions = "read"` and `can_approve_pull_request_reviews = false`.

Shared checkout helpers set `persist-credentials: false` across jobs; only explicit `gh-pages` push steps configure `gh auth setup-git` at the moment of push. Pairing this with [`actions/checkout` `v7`](https://github.com/actions/checkout/releases) prevents accidental credential reuse, while integration checks forbid static long-lived publishing tokens (`NPM_TOKEN`, `PYPI_*`, `CARGO_REGISTRY_TOKEN`) in favor of OIDC trusted publishing and short-lived GitHub App tokens.

### 2. Full-SHA Pinning, `$/` Syntax, and `.github/workflows/actions.lock`

All third-party actions live in a centralized `uses` table inside `includes/ci.jinja` formatted as `<owner>/<repo>@<40-hex-sha> # vX.Y.Z`. From active blocks, the template computes `[actions.selected]` in `.github/settings.toml` (`allowed_actions = "selected"`, `sha_pinning_required = true`), and CI rejects any mutable tag or unlisted owner.

Three practices keep direct and transitive pins maintainable:

1. **Self-repository `$/` references:** Local composite actions (`.github/actions/setup`, `.github/actions/pr-info`, `.github/actions/ci-failure`) and internal workflow calls (`$/.github/workflows/ci.yml`) use `$/` rather than `./`, resolving deterministically to the running workflow commit and passing `zizmor`'s `self-repository` check.
2. **Opt-in transitive lockfiles:** Running `mise run repo:lock-actions` invokes [`github/gh-actions-lock`](https://github.com/github/gh-actions-lock/releases) across both workflows and `.github/actions/*` to write `.github/workflows/actions.lock`.
3. **Offline/online verification and bot sync:** When `actions.lock` is present, local `mise run lint` runs `--verify-local` offline, CI runs `mise run repo:lock-actions --verify` online, and [Renovate's `github-actions` manager](https://docs.renovatebot.com/modules/manager/github-actions/) keeps it synchronized alongside `constraints.ghActionsLock` in `.github/renovate.json5`.

### 3. Fork-Safe Triggers and API Execution Protections

No generated workflow uses `pull_request_target` (which GitHub also blocks by default in public repositories starting late 2026). Pull-request checks stay read-only under `pull_request` with zero fork secrets, while privileged operations that label pull requests and maintain sticky CI status comments (`pr-report.yml`) or deploy previews (`previews.yml`) run asynchronously on the default branch via `workflow_run`:

- **Default-branch checkout only:** `workflow_run` jobs check out `github.event.repository.default_branch` and never execute PR head commits.
- **API-verified metadata:** `.github/actions/pr-info` resolves PR numbers, same-repo origin, `preview` label opt-in, and bot authorship directly against the GitHub API rather than trusting workflow artifacts.
- **Minimal untrusted artifact handling:** `pr-report.yml` operates exclusively on API-verified metadata without downloading or parsing pull-request build outputs, while `previews.yml` restores only the built docs/web bundle for same-repository previews.
- **Execution protections as code:** `.github/settings.toml` declares `[actions.execution]` (`allowed_events` including `branch_protection_rule`, `denied_events`, and `workflow_dispatch = "admins"`). `.config/mise/tasks/repo/apply` reconciles the `restrict_action_events` rule against `repos/{repo}/actions/policies?has_parents=false` (`X-GitHub-Api-Version: 2026-03-10`) in `evaluate` or `--enforce` (`active`) mode.

### 4. Three-Tier Platform Cache Trust (`read`, `write`, `none`)

Step-level `if:` conditions on cache steps cannot stop a compromised build step or third-party action from calling the cache API directly. Platform-level `cache-mode` enforces boundaries at the GitHub Cache Service across the job and any nested reusable workflow calls:

| Trust Tier | Workflows / Jobs | Behavior & Rationale |
| :--- | :--- | :--- |
| **`read`** | `pr.yml` (cascades to `ci.yml`), `generator.yml` (`ci:full` PRs), `dependencies.yml` (`$/setup` step) | Warms read-only dependencies and locked `mise`/`uv` tools from `main` without allowing branches or bots to write shared keys. (`pr-hygiene.yml` uses `none`.) |
| **`write`** | `main.yml` and `weekly.yml` build/check jobs | Saves refreshed caches only when running trusted `refs/heads/main` commits. |
| **`none`** | Releases (`release*.yml`), `pr-report.yml`, `previews.yml`, `main.yml` publish, `nightly.yml` `freshness`/publish/`coverage-baseline`, `weekly.yml:settings-drift`, `security.yml:scorecard`, `maintenance.yml` `cleanup-pr`/`policy-review`/write jobs | Strips cache access entirely at both GitHub platform (`cache-mode: none`) and action inputs (`setup(cache="none")`, `rust_setup(cache=false)`), stopping poisoned cache artifacts from reaching releases or tokens. |

### 5. Open-Source, Zero-SaaS Runtime Egress Control (`bullfrogsec/bullfrog`)

To enforce outbound network boundaries without embedding any third-party SaaS telemetry platform, every Linux VM job begins with open-source [`bullfrogsec/bullfrog`](https://github.com/bullfrogsec/bullfrog) (`v0.11.1`, Node 24 runtime):

- **Zero external telemetry:** Leaving `api-token` unset keeps all connection audit and block reports inside the repository's native `$GITHUB_STEP_SUMMARY` tab—zero runner metadata leaves GitHub Actions to external dashboards.
- **Role-scoped domain allowlists in `block` mode:** Release, publishing, `dependencies.yml`, `bots`, `pages`, and `workflow_run` jobs set `egress-policy: block` and `dns-policy: allowed-domains-only`. Rather than passing a single broad registry list everywhere, `includes/ci.jinja` composes minimal bare host lists (`setup_endpoints`, `pipx_endpoints`, `pypi_endpoints`, `maturin_endpoints`, `rust_endpoints`, `npm_endpoints`, `oci_endpoints`, `desktop_endpoints`, `docs_endpoints`, `sigstore_endpoints`, and `dependency_endpoints`), isolating plaintext port-80 Ubuntu mirrors cleanly to `desktop` and preventing DNS tunneling.
- **Privilege restriction (`enable-sudo: false`):** Non-Docker, non-`apt` blocking jobs set `enable-sudo: false`, closing raw-IP firewall bypasses while leaving Docker/manylinux/Buildx and `apt-get` installer jobs cleanly enabled.
- **Scope matched to runner capabilities:** Lightweight `ubuntu-slim` gate and API-only jobs (`pr.yml:{labels,dco,protected-paths,ci-ok}`, `pr-hygiene.yml`, `ci.yml:stage-*`, `nightly.yml:freshness`, `maintenance.yml:{cleanup-pr,policy-review}`) and container jobs (`agents-verify.yml:verify`) omit `bullfrog` cleanly because they hold no secrets or untrusted checkouts and `bullfrog` targets host-VM Linux runners (`if: runner.os == 'Linux'`), keeping macOS and Windows release matrix runners simple.

### 6. Layered Static Analysis and Adaptive Composition

Rather than suppressing parser errors from unmaintained linters, CI combines three complementary analyzers plus automated runtime checks:

| Analyzer | Config & Scope | What It Catches |
| :--- | :--- | :--- |
| **[`jdx/jactionlint`](https://github.com/jdx/jactionlint/releases)** | `.config/jactionlint.yaml` (local `mise run lint` + CI) | Schema validation (native `cache-mode`, `$/`, `actions.lock`), embedded `shellcheck`, and strict `pipefail` checks, with four explicit `reason:` ignores (`cache-poisoning` on `setup`, `concurrency-limits` on `maintenance.yml`, and `adhoc-packages` / `dangerous-triggers` on generated `gh-aw` lockfiles). |
| **[`zizmor`](https://docs.zizmor.sh/)** | `.config/zizmor.yml` (local `mise run security` + daily CI) | Semantic flaws including template injection, `self-repository` (`$/`), `cache-poisoning`, and unpinned actions, enforcing justification comments on `# zizmor: ignore[...]`. |
| **CodeQL (`actions` + languages)** | `.github/workflows/security.yml` (`build-mode: none`) | Taint flows from untrusted `github.event.*` inputs into `run:` scripts and composite actions on PRs and `main`, with `upload: never` on fork PRs. |

At the runner layer, release/build jobs pin exact runner images (`ubuntu-26.04`, `macos-26`, `windows-2025`), while `repo:apply --check` flags any pinned action still declaring a runtime older than `OLDEST_NODE = 24`. Across optional project features, the model adapts cleanly: enabling `oci`/`api`/`db` forwards `secrets: inherit` (`zizmor: ignore[secrets-inherit]`) into `$/ci.yml` so `DHI_*` tokens remain isolated inside `environment: dhi`; toggling `dependency_updater` switches cleanly between hardened `dependencies.yml` and GitHub Dependabot; and `agent_workflows` (`gh-aw`) isolate AI jobs with `cache-mode: read` and firewall-guarded `safe_outputs`.

## Trade-Offs and Rejected Alternatives

| Choice | Adopted Approach | Alternative Considered | Rationale and Trade-Off |
| :--- | :--- | :--- | :--- |
| **Runtime egress firewall** | Open-source [`bullfrogsec/bullfrog`](https://github.com/bullfrogsec/bullfrog) on Linux VM jobs (no `api-token`) | SaaS telemetry firewalls (`harden-runner`) or preview `ubuntu-24.04-firewall` runners | Eliminates third-party SaaS telemetry accounts completely and renders connection reports inside `$GITHUB_STEP_SUMMARY`; trades Linux-only VM coverage for zero external dependencies and clean macOS/Windows builds. |
| **Workflow syntax linter** | [`jdx/jactionlint`](https://github.com/jdx/jactionlint/releases) | Upstream [`rhysd/actionlint`](https://github.com/rhysd/actionlint/releases) | Supports `cache-mode`, `$/`, and `actions.lock` natively without forcing `zizmor` rule suppressions; tracks `jdx/mise`'s active fork. |
| **Static security scanner** | `zizmor` + CodeQL (`actions`) | [`boostsecurityio/poutine`](https://github.com/boostsecurityio/poutine) | Deep single-repo workflow audits and native `actions.lock` checks fit generated repositories directly without duplicating org-fleet tooling. |
| **PR-to-write split** | Separate `pull_request` + `workflow_run` workflows | Guarded `pull_request_target` | Eliminates accidental fork checkouts with write tokens and stays immune to GitHub's `pull_request_target` default restrictions, at the cost of `.github/actions/pr-info` correlation. |
| **Lockfile activation** | Opt-in `mise run repo:lock-actions` + auto-enabled CI `--verify` | Requiring `actions.lock` during `copier copy` | Keeps template rendering completely offline and dependency-free while enforcing lockfile verification automatically once committed. |

> [!WARNING]
> **What Workflow Hardening Cannot Guarantee**
>
> SHA pinning, `cache-mode: none`, and egress allowlists do not inspect the logic of changes reviewed and merged into `main`, nor protect a repository if maintainer accounts lack phishing-resistant MFA or disable branch rulesets. Pair automated CI boundaries with passkey/hardware-key 2FA, `CODEOWNERS` enforcement on `.github/**` and `.config/mise/**`, and downstream artifact checks (`gh attestation verify`).

## See Also and References

- **Internal documentation:** [Concepts Hub](../index.md) · [The Staged CI Pipeline and PR Gate](ci-pipeline-and-pr-checks.md) · [Post-Merge Verification, Failure Issues and Previews](post-merge-and-preview-workflows.md) · [Scheduled Hygiene, Nightly, Weekly and Security](scheduled-hygiene-and-security-workflows.md) · [CI Agents with GitHub Agentic Workflows (`gh-aw`)](agent-workflows.md) · [Release Engineering and Trusted Publishing](release-workflows.md) · [Dependency Automation, Cooldowns and Update Pipelines](dependency-automation.md) · [Settings as Code, Rulesets, Labels and Bots App](github-settings-and-bots-app.md) · [GitHub Setup and Releasing](../../guides/github-setup.md) · [OSPS Baseline Mapping](../../project/security-baseline.md) · [Security Policy](../../project/security.md)
- **Additional upstream references:** [`jdx/mise-action` Releases](https://github.com/jdx/mise-action/releases) · [`bullfrogsec/bullfrog` Releases](https://github.com/bullfrogsec/bullfrog/releases)
