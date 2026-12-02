---
title: "Security Policy, Security Insights, and OSPS Baseline"
description: "How coordinated disclosure, anti-slop reporting forms, machine-readable OpenSSF metadata, and layered local-to-CI scanners reinforce one another."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Security Policy, Security Insights, and OSPS Baseline

Most open-source repositories treat security as disconnected checklists: a hand-written `SECURITY.md` that drifts out of date, an unstructured inbox flooded with unverified scanner output, and CI security tools that differ from what developers run locally. Coupling human disclosure policies, machine-readable security posture, and local-to-CI scanning into one drift-checked system turns passive promises into verifiable controls.

- **Structured disclosure blocks low-effort slop:** Pairing `.github/SECURITY.md` timelines with a structured `.github/VULNERABILITY_REPORT.yml` intake form (enforcing a `150`-character proof-of-concept minimum and human-verified AI checks) filters noise before triage begins.
- **Machine-readable metadata backs OSPS claims:** Generating `.github/security-insights.yml` (`v2.2.0`) alongside a version-pinned [OSPS Baseline `v2026.08.28`](https://baseline.openssf.org/versions/2026-08-28) mapping keeps contacts, controls, and active scanners verifiable by automated evaluators.
- **Zero-SaaS local-to-CI scanning isolates untrusted forks:** Running pinned `mise` CLIs (`gitleaks`, `mise audit`, `osv-scanner`, `trivy`, `zizmor`) under a single `core:security` command gives identical results locally, on `contents: read` fork PRs, and in daily scheduled sweeps backed by open-source [`bullfrog`](https://github.com/bullfrogsec/bullfrog) egress firewalls.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Newcomers learning the repository's security posture, maintainers reviewing security reports, and teams adopting or extending these patterns in external or internal projects.
> - **Reference Surface:** `.github/SECURITY.md`, `.github/VULNERABILITY_REPORT.yml`, `defaults/.github/`, `.github/security-insights.yml`, `.config/community.toml`, `docs/project/security-baseline.md`, `.config/{gitleaks,osv-scanner,trivy,zizmor}.*`, `.config/mise/tasks/{core/security,repo/_metadata.py}`, and `.github/workflows/security.yml`.
> - **Standards:** OpenSSF OSPS Baseline `v2026.08.28`, [OpenSSF Security Insights `v2.2.0`](https://github.com/ossf/security-insights/releases), [GitHub Security Policies](https://docs.github.com/en/code-security/getting-started/adding-a-security-policy-to-your-repository), [OpenSSF Vulnerability Disclosure Guide](https://github.com/ossf/oss-vulnerability-guide), and [`disclose/policymaker`](https://github.com/disclose/policymaker).

## Why Repository Security Needs Three Linked Layers

Treating security policy, posture metadata, and CI scanning as separate afterthoughts fails reliably under real-world pressure across four fronts:

1. **AI-generated report spam exhausts unstructured intake:** Across late `2025` and early `2026`, automated LLM vulnerability submissions pushed valid report rates on `curl` from roughly `15%` down below `5%`, forcing [termination of `curl`'s bug bounty](https://daniel.haxx.se/blog/2026/01/26/the-end-of-the-curl-bug-bounty/) on `2026-01-31`. Maintainers on projects like [`fastapi/fastapi`](https://github.com/fastapi/fastapi/security) responded by treating unverified AI reports as denial of service against reviewer attention, while GitHub introduced [structured private vulnerability reporting forms](https://github.blog/changelog/2026-10-01-structured-forms-for-private-vulnerability-reports/) (`2026-10-01`) with field-level `min_length` validation enforced even over the REST API.
2. **Prose policies drift and defy automation:** A static Markdown policy cannot be reliably parsed by ecosystem dashboards, rarely names every active block or dependency updater accurately, and silently goes stale once release workflows, scanner tooling, or maintainer access change.
3. **Secrets sprawl outpaces server-side detection alone:** GitGuardian's [State of Secrets Sprawl 2026](https://www.gitguardian.com/state-of-secrets-sprawl-report-2026) measured `28.65` million secrets leaked in public GitHub commits across `2025` (`+34%` year over year, `+81%` in AI-service credentials), with private repositories roughly six times more exposed. Catching leaks requires local pre-commit hooks, PR diff checks, and commit-independent history scans working together.
4. **Third-party CI actions and long-lived tokens expand blast radius:** In March `2026`, compromised credentials in [`CVE-2026-33634`](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23) pushed malicious `trivy` tags and hijacked third-party scanner Actions to harvest CI secrets. Earlier, token-stealing worms led npm to [revoke all classic tokens](https://github.blog/changelog/2025-12-09-npm-classic-tokens-revoked-session-based-auth-and-cli-token-management-now-available/) on `2025-12-09`, shifting publishing toward WebAuthn hardware 2FA and short-lived OIDC Trusted Publishing across npm, [PyPI](https://docs.pypi.org/trusted-publishers/), and [`crates.io`](https://blog.rust-lang.org/2026/01/21/crates-io-development-update/).

## How the Security Posture Layers Fit Together

A maintainable repository connects all three security layers to single sources of truth rather than repeating configuration across prose, YAML, and scripts:

```mermaid
flowchart LR
    cfg["community.toml and settings.toml"] --> gen["repo:gen and repo:apply"]
    gen --> cvd["SECURITY.md and VULNERABILITY_REPORT.yml"]
    gen --> insights["security-insights.yml v2.2.0"]
    base["security-baseline.md OSPS v2026.08.28"] --> insights
    hooks["prek gitleaks Hook"] --> localci["core:security CLI Parity"]
    localci --> workflows["security.yml CodeQL Scorecard Daily Scans"]
    bull["bullfrog Zero-SaaS Egress Firewall"] --> workflows
```

### 1. Coordinated Disclosure and Anti-Slop Intake

Every repository defines clear coordinated vulnerability disclosure (CVD) rules in `.github/SECURITY.md`, paired with a high-signal private intake gate in `.github/VULNERABILITY_REPORT.yml` and an account-wide fallback under `defaults/.github/`:

- **Single-source SLA regions (`repo:gen`):** Managed marker blocks (`<!-- >>> hello-agentic:... -->`) inject supported release lines, private reporting URLs, optional fallback email, acknowledgment/triage/disclosure targets (`7` / `14` / `90` days by default, with a `30`-day Critical/High fix target), and the policy owner review year directly from `.config/community.toml` while preserving project-specific prose outside the markers.
- **Structured private intake (`VULNERABILITY_REPORT.yml`):** Enabling GitHub Private Vulnerability Reporting in `.github/settings.toml` and shipping `.github/VULNERABILITY_REPORT.yml` converts reports straight into draft GitHub Security Advisories (`OSPS-VM-03.01`, `OSPS-VM-04.01`). Requiring a `150`-character minimum proof of concept (`min_length: 150`), explicit impact, AI-tool disclosure, and a live human-run verification checkbox blocks empty submissions upfront without creating a barrier for legitimate researchers.
- **Good-faith Safe Harbor and annual review:** Prose aligns with standard Safe Harbor protections (`dioterms`), states explicit in-scope vs. out-of-scope boundaries (including scanner-only reports lacking demonstrated impact), and links `.github/workflows/maintenance.yml`, which opens a pinned annual `Yearly policy review` issue every January to re-verify contacts, policies, and maintainer access.
- **Account-level org fallbacks (`defaults/`):** Repositories within an owner's GitHub account that lack their own security policy or intake form automatically inherit rendered `SECURITY.md` and `VULNERABILITY_REPORT.yml` defaults via `mise run defaults`.

### 2. Machine-Readable Posture and OSPS Baseline Mapping

Two companion artifacts expose repository security posture to automated evaluators and human auditors alike:

1. **OpenSSF Security Insights (`v2.2.0`):** `mise run repo:gen` regenerates `.github/security-insights.yml` directly from `.config/community.toml`, `CHANGELOG.md` release dates, `.config/mise/tasks/core/security`, workflow manifests, and optional block configs. Emitting `project.documentation.design` satisfies `OSPS-SA-01` explicitly, while the active tool inventory reflects `gitleaks`, `mise audit`, `osv-scanner`, `trivy`, `zizmor`, CodeQL, OpenSSF Scorecard, and optional `cargo-deny`, `trivy-container`, or `cargo-fuzz` scanners. Integration tests validate the emitted `v2.2.0` schema and tool types using standard-library Python assertions so downstream repositories do not need an external `cue` binary installed.
2. **Version-pinned OSPS Baseline (`v2026.08.28`):** [The OSPS Baseline page](../../project/security-baseline.md) maps every control across the eight OSPS families (`AC`, `BR`, `DO`, `GV`, `LE`, `QA`, `SA`, `VM`) to exact files, checks (`ci-ok` and `pr | hygiene`), and `.github/settings.toml` rulesets. Pinning the `v2026.08.28` standard date, stating Level `2`'s `>= 2 maintainers` threshold, labeling every row by maturity level (`L1`, `L2`, `L3`), and keeping the root copy in `ALWAYS_MANAGED` prevents silent doc drift—while distinguishing Level `2` compliance from Level `3` additions such as pre-grant permission vetting (`OSPS-GV-04.01`), automated SAST (`OSPS-VM-06.02`), and dependency review (`OSPS-VM-05.03`).

### 3. Layered Local-to-CI Scanning and Zero-SaaS Trust Boundaries

Static checks enforce the same rules on a developer laptop, inside container sandboxes, and inside hardened GitHub Actions runners:

- **Five-scanner local-to-CI parity (`core:security`):** Every developer and PR workflow runs `mise run core:security` covering git-tracked history plus staged/uncommitted changes (`gitleaks git` and `gitleaks dir` via `.config/gitleaks.toml`), mise-managed CLI advisories (`mise_audit_check` wrapping `mise audit --json` to fail on fixable or high/critical flaws), polyglot lockfile vulnerabilities (`osv-scanner`), container/IaC misconfigurations (`trivy config`), and Actions workflow hardening (`zizmor --config .config/zizmor.yml`).
- **Truthful tool boundaries and expiry-dated ignores:** In `osv-scanner` `v2.7.1+`, temporary suppressions in `.config/osv-scanner.toml` use [`effectiveUntil`](https://github.com/google/osv-scanner/releases/tag/v2.7.1) (`ignoreUntil` is deprecated and blocked on active lines by `core:lint`). `.config/gitleaks.toml` documents that global `[[allowlists]]` `paths` skip whole files during `gitleaks dir` scans (`shouldSkipPath` in [`gitleaks` `v8.30.1`](https://github.com/gitleaks/gitleaks/releases)), favoring `targetRules` for narrower exemptions. Meanwhile, `trivy` configs stay scoped strictly to Dockerfiles, Kubernetes, Terraform, and Helm (`trivy config` lacks a native Compose scanner per [`trivy#6179`](https://github.com/aquasecurity/trivy/issues/6179)), leaving Docker Compose linting and validation to `dclint` and `docker compose config` when container tooling is enabled.
- **Fork isolation and daily CVE sweeps (`security.yml`):** Because `core:security` writes to terminal summaries using only `contents: read`, fork PRs get full scan coverage with zero secrets and zero dependency on GitHub Advanced Security (GHAS) for private repositories. Dedicated `security.yml` jobs add `build-mode: none` CodeQL matrices (uploading SARIF on same-repo/trunk/Monday runs with `upload: 'never'` on forks), event-driven `ossf/scorecard-action` checks (`cache-mode: none`), and **daily** full-history `core:security` runs so idle repositories catch new CVEs without waiting for code pushes.
- **Zero-SaaS egress control and phishing-resistant auth:** Linux VM CI jobs enforce outbound allowlists with open-source `bullfrog` (`enable-sudo: false` on write jobs, reporting straight to `$GITHUB_STEP_SUMMARY` with zero external SaaS accounts). [The rendered `SECURITY.md`](../../project/security.md) aligns with actual authentication too: maintainers protect GitHub accounts (which `crates.io` uses via GitHub OAuth) and enabled registries (PyPI, npm) with passkeys or hardware security keys alongside OIDC Trusted Publishing, and dependency-updater claims match `renovate`, `dependabot`, or `none`.

## Trade-Offs and Scope Boundaries

| Design Choice | Adopted Pattern | Rejected Alternative | When to Choose the Alternative |
| :--- | :--- | :--- | :--- |
| **Vulnerability Intake** | GitHub PVR + `.github/VULNERABILITY_REPORT.yml` (`min_length: 150`) | Managed bug bounty (HackerOne / Bugcrowd) or unstructured email | Choose managed VDP triage if handling dozens of high-volume reports per week or running an independent CNA outside GitHub |
| **Disclosure SLA** | Configurable `90`-day default + `30`-day Critical/High fix target | Strict `60`d / `30`d universal countdown ([Project Zero Full X](https://googleprojectzero.blogspot.com/)) | Adopt `30`–`60`d defaults only for dedicated, funded security-response teams; `community.toml` lets adopters lower `disclosure_days` anytime |
| **Scanner Output Mode** | Terminal `core:security` output (`contents: read` everywhere) | Converting all scanners to SARIF + `upload-sarif` | Upload scanner SARIF if all repos are public or have GHAS and central Security-tab triage outweighs fork/local symmetry |
| **Scanner Delivery** | Pinned binaries in `.config/mise/` + `mise.lock` | Third-party GitHub Actions per scanner | Actions require less setup if you accept tag-compromise exposure (`CVE-2026-33634`) and lose local CLI parity |
| **Web Discovery** | `.github/SECURITY.md` + `.github/security-insights.yml` | Root [RFC 9116 `/.well-known/security.txt`](https://www.rfc-editor.org/info/rfc9116) | Add `security.txt` only when deploying a service or docs site on a custom apex domain you control (with automated yearly `Expires:` bumps) |

## Adopting or Extending This Pattern

1. **Configure identity, timelines, and channels first:** Set maintainers, sensitive access roles (`admin`, `release`, `secrets`), `disclosure_days`, and optional fallback contacts in one configuration source so policy files, `CODEOWNERS`, rulesets, and `security-insights.yml` never diverge.
2. **Harden private intake before traffic arrives:** Enable GitHub Private Vulnerability Reporting, add `.github/VULNERABILITY_REPORT.yml` with `min_length: 150` on reproduction details and AI verification prompts, and ship matching defaults in `<owner>/.github`.
3. **Run identical offline-capable scanners locally and in CI:** Pair pre-commit `gitleaks` hooks with a unified security script combining `gitleaks`, `mise audit`, `osv-scanner` (`effectiveUntil` suppresses only), `trivy config`, and `zizmor`, keeping fork PRs strictly read-only.
4. **Add commit-independent daily checks and egress firewalls:** Schedule daily full-history `osv-scanner` + `gitleaks` sweeps alongside CodeQL (`upload: never` on forks) and `bullfrog` allowlists rather than tying vulnerability detection to PR cadence or external SaaS agents.
5. **Pin assessments and guard derived artifacts in CI:** Pin your OSPS Baseline version (`v2026.08.28`) with explicit `L1`/`L2`/`L3` labels, publish `.github/security-insights.yml`, and verify generated metadata freshness on every pull request.

## See Also

- **Repository Security Controls & Guides:** [OSPS Baseline Mapping](../../project/security-baseline.md) · [Security Policy](../../project/security.md) · [Verifying Releases](../../guides/verifying-releases.md)
- **Related Architecture & Workflow Concepts:** [Governance and Maintainer Accountability](../files/governance-and-maintainers.md) · [Designing `AI_POLICY.md`, Attribution, DCO, and Anti-Slop](../agents/ai-policy-and-dco.md) · [Agent Threat Model: Lethal Trifecta and Trust Boundaries](../agents/agent-threat-model-and-prompt-injection.md) · [Agent Verification and Cloud Sandboxes](../agents/agent-verification-and-cloud-sandboxes.md) · [GitHub Actions and Supply-Chain Hardening](../workflows/workflow-architecture-and-security.md) · [Scheduled Hygiene, Nightly, Weekly and Security](../workflows/scheduled-hygiene-and-security-workflows.md) · [Dependency Automation, Cooldowns and Update Pipelines](../workflows/dependency-automation.md) · [Settings as Code, Rulesets, Labels and Bots App](../workflows/github-settings-and-bots-app.md) · [Unified Interface: `mise.toml`, Tool Pinning and Verbs](mise-and-standard-verbs.md) · [The Four-Tier File Ownership Model](../architecture/generated-and-owned-files.md) · [Designing `CONTRIBUTING.md`, Issue Forms, and PRs](../files/contributing-and-pr-experience.md)
