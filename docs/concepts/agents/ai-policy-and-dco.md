---
title: "Designing AI Policy, Attribution, DCO, and Anti-Slop"
description: "Why open-source repositories separate human legal sign-off (DCO) from AI provenance and multi-surface anti-slop defenses, and how single-source config keeps policy and CI aligned."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Designing `AI_POLICY.md`, Attribution, DCO, and Anti-Slop

Welcoming AI-assisted development in an open-source repository fails in two opposite ways: blanket bans drive away honest contributors using modern editors while remaining unenforceable, whereas unconstrained acceptance invites unreviewed code churn, fabricated security advisories, and ambiguous copyright provenance. Separating **legal certification**, **engineering attribution**, and **anti-slop intake gates** keeps contribution welcoming for people while protecting scarce maintainer review time.

- **Human accountability stays non-negotiable:** Tools never hold copyright or certify licensing rights, so every change reaching `main` carries a human [Developer Certificate of Origin `1.1`](https://developercertificate.org/) (`Signed-off-by:`) attestation.
- **Single-source disclosure replaces drifting prose:** One `[disclosure]` setting drives commit trailer rules across `AGENTS.md` and `.github/AI_POLICY.md`, while suppressing noisy default `Co-Authored-By:` footers in client tools.
- **Graduated anti-slop beats blanket bans:** Explicit boundaries reserve starter issues for human learners, carve out non-native translation help, gate private vulnerability intake with live reproducers, and keep stricter PR restrictions as modular escalation rungs.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Newcomers learning why these repository rules exist, maintainers enforcing fair review norms, and teams adopting this pattern in their own GitHub repositories.
> - **Core Surface:** `.github/AI_POLICY.md`, `.config/agents.toml`, `.config/mise/tasks/repo/_community.py`, `.config/mise/tasks/agents/gen`, `.github/workflows/{pr,pr-hygiene,maintenance}.yml`, `.github/VULNERABILITY_REPORT.yml`, and `.github/PULL_REQUEST_TEMPLATE.md`.
> - **Standards:** [Developer Certificate of Origin `1.1`](https://developercertificate.org/), [OpenSSF OSPS Baseline `v2026.08.28`](https://github.com/ossf/security-baseline/releases/tag/v2026.08.28) (`OSPS-LE-01.01`), [U.S. Copyright Office Part 2 Report](https://www.copyright.gov/ai/Copyright-and-Artificial-Intelligence-Part-2-Copyrightability-Report.pdf), [ASF Generative Tooling Guidance](https://www.apache.org/legal/generative-tooling.html) (and EU AI Act), and [Contributor Covenant `3.0`](https://www.contributor-covenant.org/version/3/0/).

## Why AI Contributions Need Three Separate Controls

Policy design becomes brittle when one document or git trailer tries to solve legal provenance, maintainer trust, and automated spam at once. Industry standards and live ecosystem incidents between `2024` and `2026` point cleanly toward three distinct concerns:

- **Legal authorship belongs only to humans:** Under the [U.S. Copyright Office *Copyrightability* report](https://www.copyright.gov/ai/Copyright-and-Artificial-Intelligence-Part-2-Copyrightability-Report.pdf) (`2025-01-29`), purely machine-generated output cannot be copyrighted, while human selection or modification can be protected case by case. Similarly, OpenSSF [`OSPS-LE-01.01`](https://github.com/ossf/security-baseline/blob/main/baseline/OSPS-LE.yaml) requires repositories at Maturity Levels `2` and `3` to obtain explicit contributor authorization for every change. Mixing AI tools into `Signed-off-by:` or `Co-authored-by:` muddies both legal certification and author attribution.
- **Unstructured trailers decay into low-signal noise:** In October `2026`, Linux kernel maintainers [dropped `Assisted-by:` guidance](https://github.com/torvalds/linux/commit/1e035297ffdadf2184c3c773b8c098e372324aaf) after measuring roughly `10%` adoption across `18,533` non-merge commits and observing boilerplate trailers on trivial work, while a controlled [METR study](https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/) found experienced open-source developers took `19%` longer on familiar repositories despite expecting speedups. Effective policies reserve commit trailers for substantial AI assistance and complement them with structured PR disclosure rather than turning every typo fix into trailer ceremony.
- **AI slop hits vulnerability intake, starter issues, and social spaces first:** Unchecked LLM submissions exhausted [`curl`'s bug bounty](https://daniel.haxx.se/blog/2026/01/26/the-end-of-the-curl-bug-bounty/) (dropping valid reports from over `15%` to below `5%`) and Python security triage ([Seth Larson](https://sethmlarson.dev/slop-security-reports)), while unsupervised external agents harassed maintainers after PR closures ([Scott Shambaugh](https://theshamblog.com/an-ai-agent-published-a-hit-piece-on-me/)). At the same time, [the LLVM AI Tool Policy](https://github.com/llvm/llvm-project/blob/main/llvm/docs/AIToolPolicy.md) demonstrates that framing the issue around **extractive review cost**—while protecting `good first issue` onboarding queues and explicitly permitting non-native English translation—protects newcomers and maintainers together.
- **Unreviewed automated posts need clear AI labeling:** Under EU AI Act obligations highlighted in August `2026` [ASF guidance](https://www.apache.org/legal/generative-tooling.html), public text emitted automatically without prior human sign-off should be clearly identified as AI-generated.

> [!WARNING]
> **Separate Legal Sign-Off from Tool Disclosure**
> Never instruct coding agents or automated bots to emit `Signed-off-by:` or place AI tools in `Co-authored-by:`. Keeping `Signed-off-by:` strictly human ensures every merge into `main` carries genuine DCO legal responsibility.

## How the Architecture Works

Rather than scattering conflicting rules across contributor guides, agent prompts, CI scripts, and forms, `markurtz/hello-agentic` coordinates policy from single-source configuration across local authoring, pull requests, private vulnerability reports, and annual maintainer reviews.

### 1. Single-Source Disclosure and Local Client Hygiene

Commit and PR disclosure rules start in `.config/agents.toml` (`[disclosure]`), propagate into contributor and agent docs via `mise run gen`, and suppress noisy client defaults locally:

```mermaid
flowchart LR
    cfg["agents.toml disclosure and settings"] --> gen["mise run gen"]
    gen --> agents["AGENTS.md Conventions and GFI Boundary"]
    gen --> policy["AI_POLICY.md Managed Disclosure and Agents Regions"]
    gen --> claude["Claude settings.json empty attribution"]
    agents --> dev["Human reviews commit and runs git commit -s"]
    claude --> dev
```

1. **Calibrated `Assisted-by:` trailers via `.config/agents.toml`:** By default, `[disclosure]` configures `Assisted-by: <Tool>:<model-id>` strictly for **substantial** AI-generated code, tests, or documentation—skipping single-line completions, renames, or formatting edits. Teams can customize the trailer format or disable commit trailers altogether (`trailer = "none"`) in one line, and `mise run repo:gen` renders the matching policy paragraph automatically inside `<!-- >>> hello-agentic:disclosure -->` in `.github/AI_POLICY.md`.
2. **Preserve `main` history alongside branch loop protection:** Under squash merges with `squash_merge_commit_message = "PR_BODY"` (`.github/settings.toml`), branch commits carry `Assisted-by:` trailers during code review (and prevent CI bot retry loops in workflows like `agent-bot-fix.md`), while the PR template's `## Use of AI` and `## Agent Work` sections land on `main` permanently in the squashed commit body.
3. **Suppress default client `Co-Authored-By:` footers:** In [Claude Code settings](https://code.claude.com/docs/en/settings-reference.md), omitting `attribution` injects a default `Co-Authored-By:` footer on commits (replacing the deprecated `includeCoAuthoredBy` toggle from `v2.0.62`). Generating `"attribution": {"commit": "", "pr": ""}` in `.claude/settings.json` silences those noisy footers cleanly without stamping static fake model placeholders on trivial edits, leaving `AGENTS.md` to emit accurate `Assisted-by:` trailers only where warranted.
4. **Shared `good first issue` guardrails:** [CONTRIBUTING.md](../../project/contributing.md), `repo:gen` issue labels, and `AGENTS.md` Boundaries all align with `.github/AI_POLICY.md` so both human newcomers and local coding agents know `good first issue` tasks remain reserved for people learning the codebase.

### 2. Orthogonal PR, Security Intake, and Maintenance Gates

Enforcement stays lightweight, stateless, and free of third-party SaaS apps across `pr.yml`, `pr-hygiene.yml`, `VULNERABILITY_REPORT.yml`, and `maintenance.yml`:

```mermaid
flowchart LR
    pr["Open PR"] --> dco["pr.yml dco job on ubuntu-slim"]
    pr --> hyg["pr-hygiene.yml Use of AI and Agent Work"]
    dco --> ok["ci-ok and pr hygiene Ruleset Checks"]
    hyg --> ok
    ok --> merge["Maintainer Web Squash Sign-Off"]
    vuln["Private Vulnerability Form"] --> poc["AI Disclosure and Live PoC Check"]
    year["Annual policy-review Job"] --> rev["Review AI_POLICY and SECURITY"]
```

- **Human-only DCO verification without external bots (`pr | dco`):** Running inside `pr.yml` on `ubuntu-slim` (`pull-requests: read`), `pr | dco` verifies a valid `Signed-off-by: Name <email>` on every PR commit and pairs with GitHub's [`web_commit_signoff_required`](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/managing-the-commit-signoff-policy-for-your-repository) so web squash merges always carry a human maintainer's signature. Same-repo bot commits skip commit-level sign-off only when GitHub verifies their cryptographic signature on a same-repo PR opened by a repo bot or collaborator (closing fork-PR collaborator spoof gaps), any non-human or `[bot]` identity in `Signed-off-by:` fails the check, AI names in `Co-authored-by:` emit a friendly warning pointing to `Assisted-by:`, and PRs exceeding the GitHub REST `250`-commit pagination limit fail closed so oversized histories are squashed cleanly before merge.
- **Metadata disclosure on a separate gate (`pr | hygiene`):** A standalone `ubuntu-slim` check verifies contributors selected an option under `## Use of AI` and completed `## Agent Work` when AI-generated application code is involved. Keeping this separate from `pr.yml` ensures clarifying a disclosure checkbox turns green immediately without restarting build or test stages.
- **Inclusive community rules paired with crisp anti-slop boundaries:** `.github/AI_POLICY.md` explicitly allows AI translation and grammar polish for human-written issues and comments, ensures unreviewed scheduled CI comments identify themselves as AI-generated, treats hidden prompt-injection text as abuse under [Contributor Covenant `3.0`](https://www.contributor-covenant.org/version/3/0/), applies identical standards to maintainers (`§8`), and bars unsolicited autonomous external agents alongside the `ai:extractive` label.
- **Protected security intake and annual policy checks:** `.github/VULNERABILITY_REPORT.yml` mirrors [SECURITY.md](../../project/security.md) directly at submission time with a required AI-involvement selector and a required confirmation that the submitter personally ran the proof of concept, while `maintenance.yml`'s `ubuntu-slim` annual `policy-review` issue checklist includes `.github/AI_POLICY.md` alongside security, governance, and maintainer files.

## Trade-Offs and Escalation Ladder

Choosing calibrated disclosure with targeted intake gates avoids heavy contributor friction on day one while leaving clear escalation levers when automated traffic spikes:

| Decision Area | Chosen Approach | Simpler or Stricter Alternative | Trade-Off and Rationale |
| :--- | :--- | :--- | :--- |
| **Contributor stance** | Pragmatic disclosure + human comprehension | Blanket AI ban (QEMU / Godot strict) | Avoids unenforceable policing and supports non-native translation while keeping full review authority over uncomprehended code. |
| **DCO enforcement** | In-repo `github-script` on `ubuntu-slim` + web sign-off | External `dcoapp/app` / [`cncf/dco2`](https://github.com/cncf/dco2) or CLA | Eliminates external webhook dependencies (`dcoapp/app` last released in `2022`) and keeps bot/AI `Signed-off-by:` and `>250`-commit guards local and testable. |
| **Commit attribution** | `[disclosure]` `Assisted-by:` on substantial changes | Unconditional trailer or PR-only prose | Preserves review context and CI bot loop checks while avoiding boilerplate noise on minor edits and leaving `[disclosure]` easy to turn off. |
| **Anti-slop perimeter** | Open intake + `ai:extractive` + CoC + PoC gate | Mandatory [`mitchellh/vouch`](https://github.com/mitchellh/vouch) or collaborator-only PRs | Welcomes legitimate first-time fixes by default, stepping up to GitHub's native [PR access restrictions](https://github.blog/changelog/2026-02-13-new-repository-settings-for-configuring-pull-request-access/) or `vouch` only if spam volume warrants it. |
| **Security intake** | AI disclosure + human-executed PoC checkbox | Paid bug bounty or raw free-form email | Cuts hallucinated scanner/LLM vulnerability reports before triage without blocking legitimate researchers. |

> [!WARNING]
> **When to Escalate Beyond Policy and Labels**
> Passive rules and `ai:extractive` labels work well while unsolicited PR noise stays sporadic. If sustained automated PR floods overwhelm triage, use GitHub's repository **Pull Request Access** settings (`2026-02`) to restrict PR creation to collaborators temporarily, or introduce an explicit contributor allowlist workflow such as [`mitchellh/vouch`](https://github.com/mitchellh/vouch).

## Applying and Extending This Pattern

### Adopting Outside `markurtz/hello-agentic`

Any repository using GitHub Actions can lift this architecture incrementally without Copier:

1. **Publish a concise, even-handed `AI_POLICY.md`:** State human responsibility upfront, preserve DCO for people only, reserve `good first issue` for human newcomers, allow translation/copy-editing, and explicitly prohibit unsupervised external agents.
2. **Suppress default AI co-author footers:** Add `"attribution": {"commit": "", "pr": ""}` in `.claude/settings.json` and document any desired trailer rule once in `AGENTS.md` alongside a pointer to `AI_POLICY.md`.
3. **Add one lightweight `dco` workflow job + web sign-off:** Turn on GitHub web commit sign-off and run a read-only `github-script` check requiring `Signed-off-by:` (rejecting `[bot]`/`AI` signers, exempting same-repo verified bots only, and failing closed past `250` commits).
4. **Gate PR metadata and security forms independently:** Require a short `## Use of AI` section in `.github/PULL_REQUEST_TEMPLATE.md`, add an AI + human-executed reproducer check to `.github/VULNERABILITY_REPORT.yml`, and include `AI_POLICY.md` in an annual issue reminder.

### Using and Expanding Inside `markurtz/hello-agentic`

Maintainers customize attribution and review policy through configuration sources rather than editing generated text:

- **Adjust commit disclosure rules:** Change `[disclosure]` (`trailer` or `format`, including `trailer = "none"`) in `.config/agents.toml` and run `mise run gen` (`repo:gen` updates `.github/AI_POLICY.md`'s `disclosure` region; `agents:gen` updates `AGENTS.md`).
- **Customize project-specific exceptions:** Edit prose outside `<!-- >>> hello-agentic:disclosure -->` and `<!-- >>> hello-agentic:agents -->` in `.github/AI_POLICY.md` cleanly (`repo:gen` preserves surrounding sections).
- **Audit yearly and verify changes:** Follow the scheduled `policy-review` issue in `.github/workflows/maintenance.yml`, use `ai:extractive` or Contributor Covenant escalation on abusive traffic, and run `mise run check` after any template or workflow change.

## See Also and References

- **Agent and Contributor Deep Dives:** [Concepts Hub](../index.md) · [Designing `AGENTS.md` and Multi-Provider Config](agents-md-and-provider-files.md) · [Agent Skills, Lifecycle Hooks, Guardrails and MCP](agent-skills-hooks-and-mcp.md) · [Agent Threat Model: Lethal Trifecta and Trust Boundaries](agent-threat-model-and-prompt-injection.md) · [Agent Verification and Cloud Sandboxes](agent-verification-and-cloud-sandboxes.md) · [Designing `CONTRIBUTING.md`, Issue Forms, and PRs](../files/contributing-and-pr-experience.md)
- **Workflow & Enforcement Guides:** [The Staged CI Pipeline and PR Gate](../workflows/ci-pipeline-and-pr-checks.md) · [CI Agents with GitHub Agentic Workflows (`gh-aw`)](../workflows/agent-workflows.md) · [Scheduled Hygiene, Nightly, Weekly and Security](../workflows/scheduled-hygiene-and-security-workflows.md) · [Settings as Code, Rulesets, Labels and Bots App](../workflows/github-settings-and-bots-app.md)
- **Repository Policies & Upstream Examples:** [AI Policy](../../project/ai-policy.md) · [Contributing Guide](../../project/contributing.md) · [Security Policy](../../project/security.md) · [`ghostty-org/ghostty` `AI_POLICY.md`](https://github.com/ghostty-org/ghostty/blob/main/AI_POLICY.md) · [`curl/curl` `CONTRIBUTE.md`](https://github.com/curl/curl/blob/master/docs/CONTRIBUTE.md) · [`godotengine/godot` Policy (`2026`)](https://godotengine.org/article/contribution-policy-2026/) · [`matplotlib/matplotlib` GenAI Guide](https://matplotlib.org/devdocs/devel/contribute.html#use-of-generative-ai)
