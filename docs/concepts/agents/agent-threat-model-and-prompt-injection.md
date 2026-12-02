---
title: "Agent Threat Model: Lethal Trifecta and Trust Boundaries"
description: "Why prompt instructions cannot secure AI coding agents alone, and how markurtz/hello-agentic enforces structural trust boundaries across local sessions, PR verification, zero-SaaS CI/CD, and human merge accountability."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Agent Threat Model: Lethal Trifecta and Trust Boundaries

AI coding agents read issues, pull requests, logs, and dependency updates while invoking shell tools, editing code, and calling GitHub APIs. Once untrusted text enters the context window alongside repository write privileges or secrets, system-prompt rules alone become fragile: indirect prompt injection can steer tool calls, tamper with workspace configuration files, or exfiltrate secrets without violating any syntactic permission check.

`markurtz/hello-agentic` breaks that exploit chain structurally rather than relying on model obedience, composing four independent defense boundaries across local developer machines, pull requests, and CI/CD runners without introducing external telemetry SaaS dependencies:

- **Break the three-capability exploit chain:** Remove at least one leg—untrusted input, sensitive access/write power, or unmediated external egress—at every boundary instead of asking models to resist manipulation in prose.
- **Keep security-critical files immutable to agents:** Separate executable configs, workflows, hooks, task definitions, and MCP manifests from editable documentation so local sessions cannot rewrite their own guardrails.
- **Pair zero-SaaS CI firewalls with one-way human accountability:** Bound classic workflows with [`bullfrog`](https://github.com/bullfrogsec/bullfrog), compile CI agents into read-only containers plus staged `safe-outputs`, and keep merge approvals and DCO sign-offs strictly human.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Contributors, maintainers, security reviewers, and platform engineers learning the agent security model or adapting these boundaries in their own repositories.
> - **Core Surface:** `.config/agents.toml`, `.agents/hooks/guard.py`, `.config/mise/tasks/agents/verify`, `.config/mise/tasks/core/lint`, `.github/workflows/{pr,pr-hygiene,pr-report,agents-verify}.yml`, `.github/workflows/agent-*.{md,lock.yml}`, `.github/settings.toml`, and `.github/CODEOWNERS`.
> - **Standards:** [OWASP `LLM01:2025` Prompt Injection](https://github.com/OWASP/www-project-top-10-for-large-language-model-applications/blob/main/2_0_vulns/LLM01_PromptInjection.md), [OWASP `LLM06:2025` Excessive Agency](https://github.com/OWASP/www-project-top-10-for-large-language-model-applications/blob/main/2_0_vulns/LLM06_ExcessiveAgency.md), [OWASP `AST10`](https://github.com/OWASP/www-project-agentic-skills-top-10/blob/main/README.md), [MCP `2026-07-28` Auth Security](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/basic/authorization/security-considerations.mdx), [`gh-aw` Architecture](https://github.github.com/gh-aw/introduction/architecture/), [`agnix` Security Model](https://github.com/agent-sh/agnix/blob/main/knowledge-base/SECURITY-MODEL.md), [Trojan Source](https://github.com/nickboucher/trojan-source/blob/main/README.md), and [GitHub Commit Sign-Off Policy](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/managing-the-commit-signoff-policy-for-your-repository).

## Why Prompt Rules Fail Against Indirect Injection

Under [OWASP `LLM01:2025`](https://github.com/OWASP/www-project-top-10-for-large-language-model-applications/blob/main/2_0_vulns/LLM01_PromptInjection.md) and research architectures like [`google-research/camel-prompt-injection`](https://github.com/google-research/camel-prompt-injection/blob/main/README.md), prompt injection is an architectural data-vs.-control problem rather than a wording problem. Dangerous agent exploits follow a **three-capability chain**: an agent simultaneously reads **untrusted content**, holds **private secrets or write authority**, and can **exfiltrate data or trigger external side effects**.

Production security advisories across coding CLIs and CI runners show how real attacks exploit missing boundaries between those legs:

- **Pre-trust and writable agent configuration escapes:** Advisories in Claude Code ([`GHSA-4fgq-fpq9-mr3g`](https://github.com/advisories/GHSA-4fgq-fpq9-mr3g), [`GHSA-jh7p-qr78-84p7`](https://github.com/advisories/GHSA-jh7p-qr78-84p7), [`GHSA-ff64-7w26-62rf`](https://github.com/advisories/GHSA-ff64-7w26-62rf)) and Gemini CLI ([`GHSA-wpqr-6v78-jr5g`](https://github.com/advisories/GHSA-wpqr-6v78-jr5g)) proved that if agents or untrusted branches can load or modify hooks, environment overrides, or settings files (such as `.claude/settings.json`), attackers bypass confirmations and escape sandboxes persistently.
- **Permissive command allowlists and MCP bypasses:** Over-broad command defaults ([`GHSA-x5gv-jw7f-j6xj`](https://github.com/advisories/GHSA-x5gv-jw7f-j6xj)), symlink or flag injection inside MCP servers ([`GHSA-q66q-fx2p-7w4m`](https://github.com/advisories/GHSA-q66q-fx2p-7w4m), [`GHSA-9xwc-hfwc-8w59`](https://github.com/advisories/GHSA-9xwc-hfwc-8w59)), and PR-head `.mcp.json` loading ([`GHSA-8q5r-mmjf-575q`](https://github.com/advisories/GHSA-8q5r-mmjf-575q)) turn benign development tools into arbitrary file read/write primitives.
- **Invisible Unicode smuggling:** Following [`nickboucher/trojan-source`](https://github.com/nickboucher/trojan-source/blob/main/README.md), bidirectional controls, zero-width spaces, and Unicode tag characters hide injected instructions inside plain Markdown files so human reviewers cannot see them.
- **Container, proxy, and artifact leakage in CI:** Advisories against `github/gh-aw`—covering `.git/config` helpers in `safe-outputs` ([`GHSA-4fwp-8v7m-jhhr`](https://github.com/github/gh-aw/security/advisories/GHSA-4fwp-8v7m-jhhr)), sidecar token theft ([`GHSA-9jxf-w4wc-5g93`](https://github.com/github/gh-aw/security/advisories/GHSA-9jxf-w4wc-5g93)), SNI domain fronting ([`GHSA-x78f-wrrj-4h24`](https://github.com/github/gh-aw/security/advisories/GHSA-x78f-wrrj-4h24)), and artifact token leaks ([`GHSA-8h78-hpm7-29gg`](https://github.com/github/gh-aw/security/advisories/GHSA-8h78-hpm7-29gg))—demonstrate why network proxies, threat detection, and token isolation must assume the inner agent turn itself can be compromised.

## Four Layered Trust Boundaries

Because no single guardrail covers both interactive developer sessions and automated GitHub events, `markurtz/hello-agentic` stacks four independent trust boundaries where every boundary backs prose rules with deterministic enforcement:

```mermaid
flowchart LR
    local["Local Hooks and Protected Paths"] --> prgate["Static PR Lint and agnix Gate"]
    prgate --> ci["Zero-SaaS CI Firewalls and gh-aw Containers"]
    ci --> detect["Threat Detection and Safe Outputs Staging"]
    detect --> human["Human Review CODEOWNERS and DCO Merge"]
```

### 1. Immutable Local Configs and Opt-In OS Sandboxing

`.config/agents.toml` separates workspace files agents help maintain from executable or security-defining files they must never alter directly:

- **`[protected] paths` (local hard block + PR owner review):** Protects `.github/{workflows,actions,settings.toml,CODEOWNERS,hooks}`, `.agents/hooks/**`, `.config/agents.toml`, security scanner configs, `.gitattributes`, policy/license files, all nested `mise` task/config globs (`**/mise.toml`, `**/.config/mise/**`, `**/.tool-versions`), **and** all local provider security, hook, MCP, and container configs (`.claude/**`, `.codex/**`, `.cursor/**`, `.gemini/**`, `.agents/hooks.json`, `.agents/mcp_config.json`, `.mcp.json`, `.devcontainer/**`).
- **`[protected] review` (locally editable + maintainer PR review):** Covers instruction and skill prose (`AGENTS.md`, `**/AGENTS.md`, `.agents/skills/**`) so `agents:gen` and contributors can refine documentation locally while pull requests touching instructions or skills still require `CODEOWNERS` sign-off and carry `needs-human`.

Locally, `.agents/hooks/guard.py` enforces `[protected] paths` across edit, patch, move, and rename payloads (`destination`, `new_path`, `dest`, `old_path`, `source`), matching case-insensitively and failing closed if `.config/agents.toml` cannot be parsed. Native provider rules (Claude Code `Edit(...)` / `Read(.env*)` and bash denials on `mise exec`, `mise run *:::*`, `git diff --no-index`, and `--output`; Cursor deny rules; Codex `workspace-write`) back up hooks without breaking local `uv` or container toolchains, while OS-level sandboxing (Seatbelt, `bubblewrap`, or `.devcontainer/`) remains cleanly opt-in for untrusted repositories.

### 2. Continuous Prompt-Surface and MCP Sanitization

Untrusted text can enter a repository before CI agents ever boot—through pull-request edits to `AGENTS.md`, skills, `.github/instructions/**`, `.github/agents/**`, or `.mcp.json`. Two zero-SaaS static gates catch hidden payloads without inflating workflow job count:

- **Required PR gate inside `core:lint` (`ci-ok`):** Every pull request (and every local `mise run check`) invokes `mise run agents:verify --files-only` inside `quality | core`, checking `AGENTS.md` size caps (`200` lines / `24,000` bytes / `32 KiB`), skill metadata, invisible/bidirectional Unicode (`U+00AD`, `U+034F`, `U+061C`, `U+115F–1160`, `U+180E`, `U+200B–200F`, `U+202A–202E`, `U+2060–2064`, `U+2066–206F`, `U+3164`, `U+FE00–FE0F`, `U+FEFF`, `U+FFA0`, `U+E0000–E007F`, and `U+E0100–E01EF`), and zero-secret pinned MCP configs (rejecting SSE, non-local `http://`, `@latest`, and credential literals) plus `agnix`.
- **Dedicated scheduled verification (`agents-verify.yml`):** Weekly runs (`37 8 * * 0`), `.copier-answers.yml` pushes, and manual dispatches run bare-container readiness verification (`cache-mode: none`), `agnix` (`v0.61.0`) SARIF Code Scanning upload under [`bullfrog`](https://github.com/bullfrogsec/bullfrog) `audit` mode, and `ci-failure` issue tracking.

### 3. Zero-SaaS Network, Container, and Safe-Output Isolation in CI

Both classic GitHub Actions workflows and compiled [GitHub Agentic Workflows (`gh-aw`, `v1.3.1`)](https://github.github.com/gh-aw/introduction/architecture/) strip ambient tokens and outbound connectivity from untrusted contexts:

- **Minimal classic CI isolation:** Pull-request checks run read-only with `cache-mode: read` and no `pull_request_target` triggers; default-branch `workflow_run` workflows (`pr-report.yml`, `previews.yml`) check out only `default_branch`, resolve PR facts via the GitHub API (`pr-info` matching protected paths with the exact same case-insensitive `**/` rules as `guard.py`), and block unauthorized outbound hosts via [`bullfrog`](https://github.com/bullfrogsec/bullfrog) reporting purely to `$GITHUB_STEP_SUMMARY`.
- **Privilege-separated `gh-aw` containers:** Every agent workflow compiles with `strict: true`, explicit turn/time/credit caps, and per-job egress boundaries:
  - **Untrusted public input (`agent-triage`):** Runs `setup=false` with a minimal read-only shell allowlist, `min-integrity: none`, and empty outbound networking (`network: {}`) so untrusted issues never combine with open package-registry egress.
  - **Same-repo diagnostics & reviews (`agent-ci-fix`, `agent-bot-fix`, `agent-review`, `agent-health`):** Enforce `min-integrity: approved`, pre-fetch bounded failed logs deterministically (`fetch_failed_logs=true`) so logs never downgrade trust filters, gate `agent-review` behind an `ubuntu-slim` same-repo `check` job, and explicitly frame inputs as untrusted data across all nine prompts.
  - **Fail-closed threat detection where outputs act directly:** Workflows that push branches directly, comment/label autonomously, or summarize health (`agent-pr`, `agent-bot-fix`, `agent-changelog`, `agent-triage`, `agent-health`) run `threat-detection` with `continue-on-error: false`, while draft-PR generators (`agent-issue`, `agent-ci-fix`, `agent-docs-sync`) stay non-blocking behind `ci-ok` and human review, alongside `safe-outputs` file allowlists (`CHANGELOG.md`, docs globs) and `protected-files` policies.

### 4. One-Way Human Accountability

Under [OWASP `LLM06:2025`](https://github.com/OWASP/www-project-top-10-for-large-language-model-applications/blob/main/2_0_vulns/LLM06_ExcessiveAgency.md), automation proposes and humans decide:

- Repository settings lock `can_approve_pull_request_reviews = false` and `web_commit_signoff_required = true`, while `agent-review` restricts reviews to `COMMENT`.
- Agent commits use `Assisted-by: <Tool>:<model-id>` (never `Signed-off-by:`), `pr-hygiene.yml` enforces human disclosure checkboxes (`## Use of AI` and `## Agent Work`), and `pr.yml` exempts verified `[bot]` commits only on same-repo PRs opened by a same-repo bot or collaborator, rejects non-human `Signed-off-by:`, and fails closed past the `250`-commit REST cap so a maintainer certifies every merge.
- Cloud-hosted sessions (such as GitHub Copilot Cloud Sandboxes honoring repository firewall rules vs. Actions `copilot-setup-steps.yml` sessions) work within the same draft-PR and `CODEOWNERS` merge boundaries (`council` governance enforces `1` human + `CODEOWNERS` approval).

> [!WARNING]
> **What Trust Boundaries Do Not Guarantee**
> Local pre-tool hooks are cooperative guardrails rather than kernel sandboxes: an arbitrary shell command outside provider `Read`/`Edit` deny lists can still inspect local files unless wrapped in Seatbelt, `bubblewrap`, or a dev container. Likewise, server-side `safe-outputs` and `threat-detection` reduce automated blast radius but cannot substitute for human code review before merging into `main`.

## Trade-Offs and When to Keep It Simpler

| Boundary Choice | Adopted Design (`markurtz/hello-agentic`) | Alternative Pattern | Rationale & Trade-Off |
| :--- | :--- | :--- | :--- |
| **Provider security vs. instruction tier** | Lock provider settings, hooks, `.mcp.json`, and `.devcontainer` in `[protected] paths`; keep `AGENTS.md` and `.agents/skills/**` in `review` | Block all `AGENTS.md`/skills locally, or leave `.claude/**`/`.mcp.json` editable | Eliminates hook/MCP persistence escapes without blocking routine skill/instruction maintenance. |
| **Local OS sandboxing** | Workspace confinement (`codex`) + deny rules + documented opt-in Seatbelt/container flags | Force `bubblewrap`/Seatbelt flags onto every contributor config | Avoids breaking `uv`, localhost servers, and CI containers while leaving strict isolation one flag away. |
| **PR prompt-surface checks** | Run `agents:verify --files-only` inside `core:lint` (`ci-ok`) + 3-job `agents-verify.yml` | Add dedicated PR `verify` container jobs | Checks hidden Unicode and MCP rules on every PR without adding workflow jobs or slow setup latency. |
| **CI agent `threat-detection`** | Fail-closed (`continue-on-error: false`) on autonomous workflows and triage; warn on draft-PR generators | Warn-only globally, or fail-closed on noisy build-log draft PRs | Blocks tainted unreviewed actions immediately while avoiding brittle log false positives on draft PRs. |

## Adopting and Extending This Pattern

### Adopting Outside `markurtz/hello-agentic`

Any repository using AI coding assistants or CI bots can apply these four boundaries incrementally without Copier:

1. **Freeze security surfaces:** Put CI workflows, task definitions, pre-tool hooks, provider settings directories, and `.mcp.json` in both local pre-tool denies and `CODEOWNERS`, leaving editable instructions/skills in maintainer-reviewed PR gates.
2. **Scan prompt files on every PR:** Run `agnix` or an equivalent Unicode/MCP check on `AGENTS.md`, skills, `.github/instructions/**`, and `.mcp.json` inside your required lint check.
3. **Separate untrusted reads from credentials and writes:** Use read-only CI containers, drop network allowlists (`network: {}`) on pure-triage jobs, pre-fetch logs deterministically, and gate writes behind staged `safe-outputs` and fail-closed checks.
4. **Enforce human attribution and merge authority:** Keep bot accounts unable to approve PRs, disclose AI usage in PR checks, and require human sign-off on merge.

### Extending Internally in `markurtz/hello-agentic`

Within repositories generated from `markurtz/hello-agentic`:

- **Tune protected globs or opt-in MCP servers:** Edit `[protected]` (`paths` or `review`) or `[mcp.servers]` in `.config/agents.toml`, then run `mise run gen` and verify locally with `mise run agents:verify --files-only` and `mise run check`.
- **Adjust CI agent strictness or channels:** Update `[intake]`, `[engine]`, or workflow frontmatter in `.github/workflows/agent-*.md`, run `mise run agents:compile`, and confirm `.lock.yml` currency passes.
- **Turn on stricter local OS sandboxing:** Use `.devcontainer/devcontainer.json` for untrusted third-party branches or opt into provider Seatbelt/`bubblewrap` flags documented in your local user config without altering repo-tracked defaults.

## See Also and References

- **Companion Agent & Workflow Essays:** [Designing `AGENTS.md` and Multi-Provider Config](agents-md-and-provider-files.md) · [Agent Skills, Lifecycle Hooks, Guardrails and MCP](agent-skills-hooks-and-mcp.md) · [Designing `AI_POLICY.md`, Attribution, DCO, and Anti-Slop](ai-policy-and-dco.md) · [Agent Verification and Cloud Sandboxes](agent-verification-and-cloud-sandboxes.md) · [CI Agents with GitHub Agentic Workflows (`gh-aw`)](../workflows/agent-workflows.md) · [GitHub Actions and Supply-Chain Hardening](../workflows/workflow-architecture-and-security.md) · [The Staged CI Pipeline and PR Gate](../workflows/ci-pipeline-and-pr-checks.md) · [Settings as Code, Rulesets, Labels and Bots App](../workflows/github-settings-and-bots-app.md)
- **Operational Pages:** [Working with Agents](../../project/agents/index.md) · [Cloud Agents](../../project/agents/cloud.md) · [Coding Agents Guide](../../guides/agents.md) · [AI Policy](../../project/ai-policy.md) · [Security Policy](../../project/security.md)
- **External Benchmarks & Specs:** [`anthropics/claude-code` egress firewall](https://github.com/anthropics/claude-code/blob/main/.github/egress-firewall.yaml) · [`openai/codex` `docs/sandbox.md`](https://github.com/openai/codex/blob/main/docs/sandbox.md) · [`google-gemini/gemini-cli` `docs/cli/sandbox.md`](https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/sandbox.md) · [`microsoft/vscode` `issue-triage.md`](https://github.com/microsoft/vscode/blob/main/.github/workflows/issue-triage.md) · [Copilot Coding Agent](https://docs.github.com/en/copilot/concepts/agents/coding-agent/about-coding-agent) · [OWASP `AST10`](https://github.com/OWASP/www-project-agentic-skills-top-10/blob/main/README.md)
