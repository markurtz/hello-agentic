---
title: "CI Agents with GitHub Agentic Workflows (gh-aw)"
description: "Why markurtz/hello-agentic separates LLM reasoning from repository writes and network access using compiled GitHub Agentic Workflows, deterministic pre-checks, trust filtering, and Bots App CI triggers."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# CI Agents with GitHub Agentic Workflows (gh-aw)

Running coding agents inside GitHub Actions turns an ordinary workflow trigger into remote code execution unless reasoning is strictly separated from repository secrets, outbound networking, and GitHub write permissions. A naive single-job agent action that checks out pull-request code alongside an LLM key and write token can be steered by untrusted comments, leak credentials into downloaded logs or artifacts, execute malicious workspace configs before sandboxing starts, or open automated PRs whose CI checks never run.

`markurtz/hello-agentic` avoids those failures by compiling declarative Markdown prompts with [GitHub Agentic Workflows (`gh-aw`, `v1.3.1`)](https://github.github.com/gh-aw/introduction/overview/) into multi-stage pipelines that connect cleanly to the rest of the repository's CI/CD system:

- **Privilege-separated execution:** Reasoning runs in a read-only container behind an L7 egress firewall (`network: {}` on `setup=false` untrusted triage), requested changes pass through fail-closed threat detection (`continue-on-error: false` across all 9 workflows), and an isolated downstream job applies bounded mutations (`safe-outputs`).
- **Deterministic pre-checks before AI spend:** Lightweight `ubuntu-slim` pre-jobs filter empty schedules, guard against CI trigger loops, block fork pull requests before toolchain setup runs, and capture failed CI logs before the sandbox boots.
- **Native GitHub integration without SaaS lock-in:** CI agent draft PRs and changelog commits open safely with `GITHUB_TOKEN` (entering `approval-required` / awaiting human maintainer review before triggering CI), while the repository selects between `claude`, `codex`, and keyless `copilot` engines—or omits CI agents completely when only local coding agents are enabled.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Contributors, maintainers, and platform engineers onboarding onto automated CI agents or adapting this isolation model in their own repositories.
> - **Core Files:** `.github/workflows/agent-*.{md,lock.yml}`, `.config/agents.toml`, `.github/settings.toml`, `.github/{AI_POLICY,SECRETS}.md`, and `.config/mise/tasks/agents/*`.
> - **Related Docs:** [GitHub Actions and Supply-Chain Hardening](workflow-architecture-and-security.md), [The Staged CI Pipeline and PR Gate](ci-pipeline-and-pr-checks.md), [Post-Merge Verification, Failure Issues and Previews](post-merge-and-preview-workflows.md), [Release Engineering and Trusted Publishing](release-workflows.md), [Dependency Automation, Cooldowns and Update Pipelines](dependency-automation.md), [Scheduled Hygiene, Nightly, Weekly and Security](scheduled-hygiene-and-security-workflows.md), [Settings as Code, Rulesets, Labels and Bots App](github-settings-and-bots-app.md), and [Coding Agents Guide](../../guides/agents.md).

## Why Single-Job CI Agents Break Down

Autonomous CI workflows expose one runner to untrusted text (issue reports, comments, PR bodies, dependency logs), ambient runner permissions, and model credentials. Security advisories from 2026 show how single-job harnesses fail whenever those boundaries collapse:

- **Pre-sandbox workspace configuration execution:** Advisories in [`claude-code-action` (`CVE-2026-47751`)](https://github.com/anthropics/claude-code-action/security/advisories/GHSA-8q5r-mmjf-575q) and [`run-gemini-cli` (`GHSA-wpqr-6v78-jr5g`)](https://github.com/google-github-actions/run-gemini-cli/security/advisories/GHSA-wpqr-6v78-jr5g) showed that checking out an untrusted branch when workspace settings (`.mcp.json`, `.gemini/`) or setup scripts execute in the same job as API secrets lets attackers run arbitrary code before prompt instructions apply.
- **Sidecar credential and artifact leaks:** Earlier `gh-aw` releases patched helper execution in [`.git/config` (`GHSA-4fwp-8v7m-jhhr`)](https://github.com/github/gh-aw/security/advisories/GHSA-4fwp-8v7m-jhhr), sidecar environment injection in [`cli-proxy` (`GHSA-9jxf-w4wc-5g93`)](https://github.com/github/gh-aw/security/advisories/GHSA-9jxf-w4wc-5g93), TLS SNI domain fronting in [`GHSA-x78f-wrrj-4h24`](https://github.com/github/gh-aw/security/advisories/GHSA-x78f-wrrj-4h24), and raw credential leakage into artifacts in [`GHSA-8h78-hpm7-29gg`](https://github.com/github/gh-aw/security/advisories/GHSA-8h78-hpm7-29gg)—all resolved by `v1.2.0` and reinforced in `v1.3.1` checksum validation.
- **Job-log trust filtering traps:** Under modern `gh-aw-mcpg`, workflow run logs carry baseline `none` integrity by default ([Integrity Filtering](https://github.github.com/gh-aw/reference/integrity/)). A CI-repair agent enforcing `approved` integrity can have raw logs stripped by the gateway unless failure context is staged deterministically beforehand.
- **Deadlocked `GITHUB_TOKEN` pull requests:** GitHub suppresses downstream `pull_request` workflows triggered by default `GITHUB_TOKEN` writes ([Triggering CI](https://github.github.com/gh-aw/reference/triggering-ci/)). Without a GitHub App or trigger token inside `safe_outputs`, agent draft PRs wait in limbo with no `ci-ok` check until a person pushes manually.

## Four-Layer Isolation and Execution Flow

`markurtz/hello-agentic` follows `gh-aw`'s split between [deterministic ops and agentic workflows](https://github.github.com/gh-aw/patterns/deterministic-ops/): deterministic Actions workflows run tests, security scans, dependency updates, and releases, while compiled agent workflows interpret ambiguous context and hand bounded proposals back to humans.

```mermaid
flowchart LR
    trig["Command Label Schedule or Failure"] --> chk["Deterministic check Job on ubuntu-slim"]
    chk --> role["Pre-Activation Role and Budget Gate"]
    role --> sandbox["Read-Only Agent Behind AWF Firewall"]
    sandbox --> detect["Fail-Closed Threat Detection and Redact"]
    detect --> safeout["Isolated safe_outputs Write Job"]
    safeout --> app["GITHUB_TOKEN"]
    app --> prci["Human Review Triggers pr.yml"]
```

Authoring happens in human-readable `.github/workflows/agent-*.md` prompts; running `mise run agents:compile` compiles each file via [`gh aw compile --strict`](https://github.github.com/gh-aw/reference/compilation-process/) into a SHA- and digest-pinned `*.lock.yml` workflow executed by GitHub Actions. CI verifies lockfile currency on every pull request, while `zizmor` and `jactionlint` audit both compiled lockfiles and handwritten workflows.

Inside each compiled lockfile, the [`gh-aw` security architecture](https://github.github.com/gh-aw/introduction/architecture/) enforces seven lifecycle stages that report cleanly through native GitHub Checks and `$GITHUB_STEP_SUMMARY`:

1. **Deterministic Pre-Check (`check` on `ubuntu-slim`):** Runs before any AI setup to verify low-cost conditions—such as untriaged issues within 24 hours, recent default-branch commits for docs sync, same-repo origin for PR reviews, or non-agent commits on release PRs.
2. **Pre-Activation (`pre_activation` on `ubuntu-slim`):** Starts with `permissions: {}` and verifies actor write roles (`admin`, `maintainer`, `write`) for commands and labels before secrets mount.
3. **Activation (`activation` on `ubuntu-slim`):** Checks daily [AI credit limits](https://github.github.com/gh-aw/specs/ai-credits-specification/), snapshots `.github/` and `.agents/`, verifies lockfile hashes, acknowledges commands with `:eyes:`, and prepares the prompt artifact.
4. **Sandboxed Agent (`agent` on `ubuntu-latest`):** Runs with read-only permissions inside the [Agent Workflow Firewall](https://github.github.com/gh-aw/reference/network/) (AWF) and [runtime sandbox](https://github.github.com/gh-aw/reference/sandbox/). AWF restricts outbound traffic to GitHub, Python, enabled language ecosystems, and declared hosts, keeps provider-hosted web tools disabled, and stages proposed edits under `/tmp/gh-aw/`.
5. **Threat Detection (`detection` on `ubuntu-latest`):** Runs [automated inspection](https://github.github.com/gh-aw/reference/threat-detection/) and two-pass secret redaction across staged patches and logs before writes execute—failing closed (`continue-on-error: false`) across all 9 workflows (`agent-pr`, `agent-bot-fix`, `agent-changelog`, `agent-triage`, `agent-health`, `agent-issue`, `agent-ci-fix`, `agent-docs-sync`, and `agent-review`) so `safe_outputs` never runs if inspection fails.
6. **Isolated Safe Outputs (`safe_outputs` on `ubuntu-latest`):** Executes only when `detection` succeeds, enforcing [`safe-outputs`](https://github.github.com/gh-aw/reference/safe-outputs/) ceilings (`max`, `draft: true`, `allowed-files`, [`protected-files` policies](https://github.github.com/gh-aw/reference/safe-outputs-pull-requests/), and `COMMENT`-only reviews) using `GITHUB_TOKEN` (with `BOTS_APP_*` reserved strictly for deterministic automation such as `dependencies.yml`, `release-manual.yml`, and `release-pr.yml`).
7. **Conclusion (`conclusion` on `ubuntu-slim`):** Always cleans up, updates status tracking comments, and uploads unified session and credit usage telemetry to `$GITHUB_STEP_SUMMARY`.

## Three Security Archetypes Across Nine Workflows

Rather than giving every automation identical tools, the shared workflow model pairs three security archetypes across a 9-workflow catalog—four enabled by default and five opt-in via `[intake]` and `review` settings:

| Archetype & Workflows | Activation Mode | Context & Tool Boundary | Output Contract |
| :--- | :--- | :--- | :--- |
| **Write-capable code agents** (`agent-issue`*, `agent-ci-fix`*, `agent-changelog`*, `agent-docs-sync`*, `agent-pr`, `agent-bot-fix`) | Write role command, `agent:ready`, `release/next`, failure run, or weekly schedule | `min-integrity: approved`, read-only setup cache, full repo toolchain (`setup: true`), edit enabled | One `draft: true` PR (or single PR branch push), narrow file/title caps, `GITHUB_TOKEN` safe outputs |
| **Read-only verify & digest agents** (`agent-review`, `agent-health`) | `/review`, `agent:review`, or every same-repo PR; weekly schedule | `min-integrity: approved`, toolchain available on verified same-repo runs, edit disabled | Up to 20 inline review comments + 1 `COMMENT` review (never approves); or 1 rolling issue |
| **Untrusted-input triage agents** (`agent-triage`) | Daily cron (`17 6 * * *`) gated by 24h `check` job | `min-integrity: none`, zero setup scripts (`setup: false`), read-only shell allowlist | Strict `type:*` / `block:*` / `needs-human` labels and info requests; never closes or edits |

*\*Default-enabled workflows: `agent-issue`, `agent-ci-fix`, `agent-changelog`, and `agent-docs-sync`.*

Three design decisions make these archetypes practical across real repositories:

- **Pre-fetched failed-run context keeps strict integrity intact:** Instead of dropping `agent-ci-fix` or `agent-bot-fix` to `min-integrity: none`, a pre-sandbox step runs `gh run view` on the triggering same-repo `workflow_run` and stages the final 400 failed log lines under `/tmp/gh-aw/agent/`. The agent diagnoses CI or dependency failures without exposing PR edits to untrusted issue comments.
- **Same-repo `check` gates keep `agent-review` safe with local checks (`setup: true`):** Allowing `agent-review` to run `mise run setup` lets the reviewer execute targeted verification commands alongside reading CI results, rather than guessing statically. Because maintainer `/review` comments or labels on a fork PR would otherwise run untrusted checkout code inside the `agents` environment, a lightweight `ubuntu-slim` `check` job queries the GitHub API across all review trigger modes and blocks fork pull requests before `agent` or toolchain setup starts.
- **Quiet-week skipping and automated docs previews on `agent-docs-sync`:** Scheduled weekly (`schedule: weekly on wednesday`), `agent-docs-sync` runs a read-only `check` job scanning for commits over the last 7 days so dormant repositories spend zero AI credits. When real documentation drift produces a draft PR on a Pages-enabled repository, safe outputs automatically apply the `preview` label so the preview workflow builds a live `/pr-<n>/` site for reviewers.

## Authentication, Loop Prevention, and Pipeline Wiring

Agentic workflows never operate in isolation; they connect directly to the repository's zero-SaaS CI/CD pipeline:

- **Shared zero-SaaS CI gates:** Agent draft PRs and `agent-changelog` updates trigger the same `pr.yml` (`ci-ok` across the 4-stage `quality -> functional -> build -> e2e` + `docs-build` DAG) and `pr-hygiene.yml` (`pr | hygiene`) checks that guard human PRs. Classic workflows enforce open-source [`bullfrog`](https://github.com/bullfrogsec/bullfrog) egress filtering and report straight to `$GITHUB_STEP_SUMMARY`, keeping telemetry inside GitHub Actions.
- **Nightly and dependency repair loops without cascades:** `agent-ci-fix` watches `main`, `nightly` (including >`0.5`-point coverage regressions reported via `ci-failure`), `weekly`, `security`, and `agent-ready` failures with `run_attempt == 1`. Meanwhile, `agent-bot-fix` watches failing `renovate/**` and `dependabot/**` PRs and ignores commits already carrying an `Assisted-by:` trailer, while `agent-changelog` checks `HEAD` on `synchronize` so `github-actions[bot]` or `Assisted-by:` commits never loop back into another changelog run.
- **Keyless Copilot inference and clean opt-out:** When the CI engine is `copilot`, workflows declare `permissions: copilot-requests: write` using GitHub's native token ([Engines](https://github.github.com/gh-aw/reference/engines/) and [Auth](https://github.github.com/gh-aw/reference/auth/)), eliminating static `COPILOT_GITHUB_TOKEN` PATs; `claude` and `codex` read spend-capped API keys from the unbranched `agents` environment. If a repository selects only local coding providers or turns off every CI intake and review channel, generation automatically omits `gh-aw`, agent lockfiles, and the `agents` environment cleanly.
- **Human merge authority stays absolute:** Per project AI policy, CI agents only commit with `Assisted-by: <Tool>:<model-id>`, never `Signed-off-by:`, cannot push to `main`, and cannot merge pull requests—human maintainers review every draft PR and approve changes touching protected paths.

## Trade-Offs and Open-Source Comparisons

Direct inspection of `.github/workflows/` across active open-source projects—such as `microsoft/vscode` (`check_issue` on `ubuntu-slim`), `github/github-mcp-server` (keyless `copilot-requests: write` + JS pre-checks), `pydantic/pydantic-ai` (`provider_health` + `!is_fork`), `anthropics/claude-code` (`ubuntu-24.04-firewall`), `openai/codex` (`gather-labels` / `apply-labels` split), `google-gemini/gemini-cli` (short-lived App tokens + label allowlists), and `astral-sh/uv` (`id-token: write` OIDC broker)—confirms convergence on pre-flight checks, network firewalls, and split write credentials.

| Option | Strength | Trade-Off vs. Compiled `gh-aw` Workflows |
| :--- | :--- | :--- |
| **`gh-aw` compiled pipelines *(Chosen)*** | Engine-portable (`claude`, `codex`, `copilot`), automatic `agent -> detection -> safe_outputs` split, AWF proxy, MCP `min-integrity`, central `--strict` pinning. | Generates ~2,000+ line `*.lock.yml` workflows requiring `mise run agents:compile` sync (collapsed in diffs via `.gitattributes`). |
| **Raw vendor actions (`claude-code-action` / [OpenAI `codex-action`](https://github.com/openai/codex-action/blob/main/README.md))** | Compact YAML (`20`–`50` lines) when standardizing permanently on one model provider. | Single-vendor lock-in (`gh-aw` deprecated `gemini` too); teams must hand-build two-job read/write isolation and secret redaction for every workflow. |
| **[GitHub Copilot Coding Agent](https://docs.github.com/en/copilot/concepts/agents/coding-agent/about-coding-agent)** | Turnkey cloud delegation billed through Copilot with zero repository API keys (`copilot-setup-steps.yml`). | Tied to Copilot licensing; less flexible for custom `workflow_run` failure repair, `release/next` changelog rewrites, or shared per-workflow AIC budgets across `claude`/`codex`. |
| **Cloud OIDC WIF vs. `[environments.agents]`** | Zero stored LLM keys when fronting inference behind an internal proxy. | Requires external cloud IAM federation (`aws`/`gcp`/`azure`); per-repo spend-capped environment keys plus keyless Copilot work identically on any GitHub repository from day one. |

`agent-docs-sync` uses `gh-aw`'s fuzzy weekly schedule (`weekly on wednesday`) to spread scheduled runs across the day, while `agent-health` (`23 7 * * 1`) and `agent-triage` (`17 6 * * *`) keep fixed cron minutes so newly rendered templates and forks retain deterministic schedules without remote-hash drift.

## Adopting or Extending This Architecture

### Adapting Outside `markurtz/hello-agentic`

Repositories adopting autonomous CI agents in standard GitHub Actions can reuse the four core safeguards incrementally without adopting Copier:

1. **Front every scheduled or interactive agent with an `ubuntu-slim` `check` job:** Filter empty schedules, `Assisted-by:` bot loops, and fork PRs (`head.repo.full_name == repository`) before mounting API secrets or installing project toolchains.
2. **Never combine checkout writes, untrusted text, and push credentials in one job:** Use [`gh-aw` compiled Markdown workflows](https://github.github.com/gh-aw/introduction/how-they-work/) (or strict read/write job pairs) with fail-closed artifact redaction and explicit `allowed-files` / `protected-files` rules.
3. **Wire short-lived App tokens cleanly:** Pass a GitHub App installation token (`github-app` with `ignore-if-missing: true`) on PR-producing safe outputs so automated draft PRs trigger required status checks instead of stalling silently.

### Extending Internally in `markurtz/hello-agentic`

Within repositories generated from `markurtz/hello-agentic`:

- **Toggle channels, models, or extra `agent:<engine>` labels:** Edit `[intake]` or `[ci] engines` in `.config/agents.toml`, set optional `GH_AW_MODEL_AGENT_<ENGINE>` repository variables, and run `mise run gen` to regenerate provider configs and recompile `.lock.yml` files.
- **Customize repo-wide protected-file policy or custom scheduled jobs:** Adjust `[protected]` in `.config/agents.toml` (or add `.github/workflows/aw.json`, an optional upstream `gh-aw` repository-level config file not generated by default, for custom `gh-aw` safe-output defaults), add new `.github/workflows/agent-<name>.md` schedules per [Scheduled Jobs](../../project/agents/scheduled.md), and verify with `mise run agents:verify` and `mise run check`.

## See Also and References

- **Official `gh-aw` Documentation:** [How Agentic Workflows Work](https://github.github.com/gh-aw/introduction/how-they-work/) · [Workflow Structure](https://github.github.com/gh-aw/reference/workflow-structure/) · [Command Triggers](https://github.github.com/gh-aw/reference/command-triggers/) · [Concurrency Reference](https://github.github.com/gh-aw/reference/concurrency/) · [Rate-Limiting Controls](https://github.github.com/gh-aw/reference/rate-limiting-controls/) · [Gallery](https://github.github.com/gh-aw/gallery/) · [`gh-aw` Releases](https://github.com/github/gh-aw/releases) · [`gh-aw-firewall` Releases](https://github.com/github/gh-aw-firewall/releases)
- **Companion Workflow & Agent Concepts:** [Designing `AGENTS.md` and Multi-Provider Config](../agents/agents-md-and-provider-files.md) · [Agent Skills, Lifecycle Hooks, Guardrails and MCP](../agents/agent-skills-hooks-and-mcp.md) · [Agent Threat Model: Lethal Trifecta and Trust Boundaries](../agents/agent-threat-model-and-prompt-injection.md) · [Designing `AI_POLICY.md`, Attribution, DCO, and Anti-Slop](../agents/ai-policy-and-dco.md) · [Agent Verification and Cloud Sandboxes](../agents/agent-verification-and-cloud-sandboxes.md) · [GitHub Actions and Supply-Chain Hardening](workflow-architecture-and-security.md) · [The Staged CI Pipeline and PR Gate](ci-pipeline-and-pr-checks.md) · [Post-Merge Verification, Failure Issues and Previews](post-merge-and-preview-workflows.md) · [Scheduled Hygiene, Nightly, Weekly and Security](scheduled-hygiene-and-security-workflows.md) · [Release Engineering and Trusted Publishing](release-workflows.md) · [Dependency Automation, Cooldowns and Update Pipelines](dependency-automation.md) · [Settings as Code, Rulesets, Labels and Bots App](github-settings-and-bots-app.md)
- **Repository Pages:** [Coding Agents Guide](../../guides/agents.md) · [Working with Agents](../../project/agents/index.md) · [Scheduled Jobs](../../project/agents/scheduled.md) · [AI Policy](../../project/ai-policy.md) · [Developer Manual](../../project/developing.md)
