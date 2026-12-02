---
title: "Governance and Maintainer Accountability"
description: "How to scale repository governance proportionally from one lead to a council, derive docs, code owners, release approvers, and security metadata from one roster, and close the loop against maintainer burnout and silent permission drift."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Governance and Maintainer Accountability

Open-source governance usually fails at one of two extremes: copying heavyweight foundation bylaws onto a small tool until nobody reads them, or leaving authority undocumented in prose while actual GitHub admin, release, and branch permissions drift out of sight. Treating maintainer identity and decision rules as structured configuration that drives both human policy and platform enforcement keeps governance lightweight on day one and resilient as a project grows:

- **One validated roster drives every surface:** Defining maintainers, area scopes, sensitive access (`admin`, `release`, `secrets`), and decision model in `.config/community.toml` keeps `GOVERNANCE.md`, `MAINTAINERS.md`, `.github/CODE_OF_CONDUCT.md`, `.github/CODEOWNERS`, deployment approvers, and machine-readable metadata synchronized with zero copy-paste drift.
- **Accountability scales proportionally without solo deadlocks:** Repositories start cleanly with a single lead and zero self-blocking gates, then automatically activate two-person branch reviews, co-owned protected paths, self-review blocks on releases, and majority council votes once multiple maintainers share stewardship.
- **Explicit vetting, succession, and annual attestation prevent silent takeovers:** Clear GitHub role boundaries, public handoff vetting, six-month inactivity emeritus transitions, and a lightweight yearly `ubuntu-slim` audit keep security promises verifiable over time.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Newcomers learning how project decisions and permissions work, maintainers onboarding teammates or shifting governance models, and platform teams adapting single-source maintainer governance in external or internal repositories.
> - **Core Surface:** `GOVERNANCE.md`, `MAINTAINERS.md`, `.config/community.toml`, `.github/CODEOWNERS`, `.github/settings.toml`, `.github/security-insights.yml`, `codemeta.json`, `publiccode.yml`, `.config/mise/tasks/repo/{_community.py,_metadata.py,gen,apply}`, and `.github/workflows/maintenance.yml`.
> - **Standards:** [OpenSSF OSPS Baseline `v2026.08.28`](https://baseline.openssf.org/versions/2026-08-28) (`OSPS-GV-01.01`, `OSPS-GV-01.02`, `OSPS-GV-04.01`, `OSPS-AC-01.01`), [OpenSSF Security Insights `v2.2.0`](https://github.com/ossf/security-insights/releases), [OpenSSF Best Practices Badge](https://www.bestpractices.dev/), [CHAOSS Contributor Absence Factor](https://chaoss.community/), [CodeMeta `4.0`](https://github.com/codemeta/codemeta/releases/tag/4.0), and the [EU Cyber Resilience Act](https://eur-lex.europa.eu/eli/reg/2024/2847/oj).

## Why Repository Governance Breaks at Both Extremes

Empirical research across open-source ecosystems shows how thin human redundancy really is: [Avelino et al. (`arXiv:1604.06766`)](https://arxiv.org/abs/1604.06766) measured that `65%` of popular GitHub repositories depended on a Truck Factor of two or fewer developers. Against that backdrop, four recurring failure modes show why informal governance breaks down under growth or stress:

- **Burnout and unreviewed maintainer handovers:** High-profile supply-chain compromises repeatedly exploit exhausted solo maintainers rather than technical bugs. In [`event-stream` (`#116`)](https://github.com/dominictarr/event-stream/issues/116), an unreviewed npm publish handover introduced wallet-stealing malware (`flatmap-stream`), while in XZ Utils ([`CVE-2024-3094`](https://www.openwall.com/lists/oss-security/2024/03/29/4); [Tukaani statement](https://tukaani.org/xz-backdoor/)) multi-year social engineering and off-list coordination pushed an overwhelmed solo author into delegating release authority to an attacker — a pattern targeted again across JavaScript foundations in the [OpenSSF and OpenJS social-engineering alert](https://openssf.org/blog/2024/04/15/open-source-security-openssf-and-openjs-foundations-issue-alert-for-social-engineering-takeovers-of-open-source-projects/).
- **Divergence between prose rosters and real platform access:** Hand-edited `MAINTAINERS.md` tables rot quickly while leaving former contributors as repository admins, `.github/CODEOWNERS` leads, or `release` environment approvers — breaking [OSPS Baseline](https://baseline.openssf.org/) expectations around inventoried sensitive access (`OSPS-GV-01.01`) and pre-grant vetting (`OSPS-GV-04.01`), as well as enterprise compliance audits ahead of EU Cyber Resilience Act open-source steward duties.
- **Misleading contributor-ladder promises on GitHub:** Written contributor ladders often tell `Triage` reviewers that their approvals count toward merging. On GitHub's [repository permission model](https://docs.github.com/en/organizations/managing-user-access-to-your-organizations-repositories/managing-repository-roles/repository-roles-for-an-organization), only `Write`, `Maintain`, and `Admin` reviews satisfy required-review merge gates (`Triage` approvals are advisory).
- **Single-point-of-failure locks or self-deadlocks:** Requiring one peer approval in a solo repository blocks the author from merging their own pull requests, yet leaving two-person protections off once a second maintainer joins exposes `main` and package registries to a single compromised or exhausted account.

## Single-Source Governance Architecture

Instead of maintaining identical names, decision rules, and access lists across six separate files, `markurtz/hello-agentic` treats `.config/community.toml` as the single canonical source of truth feeding documentation, code ownership, release gates, and machine-readable compliance files:

```mermaid
flowchart LR
    cfg["community.toml Single Source"] --> val["Schema and Cap Checks"]
    val --> gen["repo:gen Deterministic Sync"]
    gen --> docs["GOVERNANCE.md and MAINTAINERS.md"]
    gen --> owners["CODEOWNERS Block and Admin Paths"]
    gen --> env["settings.toml Release Approvers"]
    gen --> meta["security-insights CodeMeta publiccode"]
    env --> apply["repo:apply and GitHub Rulesets"]
    cron["Yearly ubuntu-slim Policy Audit"] --> cfg
```

Keeping `GOVERNANCE.md` and `MAINTAINERS.md` at the repository root (while GitHub-auto-surfaced policies like `.github/CONTRIBUTING.md` and `.github/SECURITY.md` live under `.github/`) ensures human contributors and automated OSPS auditors find governance charter and accountability tables immediately, and Zensical includes both pages seamlessly in the published docs site. Meanwhile, organization-wide defaults in `defaults/` intentionally omit repository governance files because accountability and sensitive access are always specific to each repository.

## Core Design Pillars

### 1. Proportional Governance Models and an Accurate Ladder

Following [GitHub Open Source Guides](https://opensource.guide/leadership-and-governance/) and the [CNCF Project Template](https://github.com/cncf/project-template), governance starts simple and adds formal voting only when contributor scale warrants it:

- **`single` vs. `council` driven from one key:** Setting `governance = "single"` gives day-to-day changes lazy consensus once two or more maintainers exist (proposals stand if no one objects within a week, borrowing the [ASF voting model](https://www.apache.org/foundation/voting.html)) with the lead breaking deadlocks. Flipping `governance = "council"` and running `mise run repo:gen` rewrites the managed `model`, `ladder`, `lifecycle`, and `amendments` regions of `GOVERNANCE.md` so maintainer additions, pre-access vetting, and removals require majority or two-thirds council consensus without editing boilerplate prose.
- **Three-rung contributor ladder matching GitHub mechanics:** `GOVERNANCE.md` defines three clear rungs (`OSPS-GV-01.02`) — **Contributor**, **Reviewer**, and **Maintainer** — explicitly noting that a Reviewer's approval counts toward merge gates once granted repository `Write` access (`Triage` reviews remain advisory). Every grant of `admin`, `release`, or `secrets` access requires prior public vetting of the candidate's history (`OSPS-GV-04.01`) recorded in `MAINTAINERS.md` via pull request.
- **First-class `@user` and `@org/team` resolution:** Organizations that assign ownership to a GitHub team (`org/team`) pass answer validation seamlessly, emit valid team URLs across `.github/SECURITY.md` and `.github/security-insights.yml`, and emit Schema.org `"Organization"` entries in `codemeta.json` rather than broken user links.

### 2. Two-Person Access Controls and Synchronized Enforcement

Documented authority stays trustworthy only when repository settings enforce the same boundaries technically:

| Team Size / Mode | Branch Pull Request Gate | Protected Paths (`CODEOWNERS`) | Release Approval Gate (`environments.release`) |
| :--- | :--- | :--- | :--- |
| **Solo maintainer (`single`, 1 person)** | `required_approving_review_count = 0`, squash-only, `ci-ok` + `pr \| hygiene` required | `@lead` owns all blocks and `[protected]` paths | `reviewers = [lead]`, `prevent_self_review = false` |
| **Multi-maintainer `single` or `council` (`>= 2`)** | `required_approving_review_count = 1`, `require_code_owner_review = true`, dismiss stale reviews, resolve threads | `lead` plus every maintainer holding `"admin"` co-owns `[protected]` paths | `reviewers` synced post-copy from `"release"` access (`<= 6` cap), `prevent_self_review = true` |

Three safeguards keep those rules reliable over a repository's lifetime:

1. **Early validation in `copier` and `repo:gen`:** Both setup prompts and `.config/mise/tasks/repo/_community.py` reject duplicate GitHub handles, empty `areas`, unknown blocks, invalid `access` grants outside `admin`, `release`, and `secrets`, invalid `governance` values, and more than `6` release approvers (GitHub's [deployment environment reviewer ceiling](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments)).
2. **Scoped protected-path co-ownership:** In multi-admin repositories, assigning `[protected]` paths (workflows, tasks, configs, policies) in `.github/CODEOWNERS` to the lead plus all `"admin"` maintainers ensures any co-admin can review security-sensitive changes under [GitHub rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets) rather than creating a single-lead bottleneck.
3. **Zero-clutter diversity metadata:** Adding an optional `affiliation` string to any maintainer entry emits `Contact.affiliation` in OpenSSF Security Insights `v2.2.0` and displays an `Affiliation` column in `MAINTAINERS.md` only when at least one maintainer sets it, keeping solo and hobby repositories clean while supporting multi-vendor transparency for [OpenSSF Best Practices Gold](https://www.bestpractices.dev/) checks.

### 3. Succession, Inactivity, and Closed-Loop Annual Attestation

Continuity rules protect repositories both when contributors step back and when accounts turn over:

- **Open succession and emeritus return:** `GOVERNANCE.md` prohibits off-list credential handoffs: stepping back as lead or transferring maintainer control runs through a public pull request and candidate vetting window. Maintainers inactive for six months transition cleanly to `[[emeritus]]` (with same-day removal of sensitive `admin`, `release`, and `secrets` grants) and can return via a one-week lazy-consensus issue or pull request modeled on [`nodejs/node`](https://github.com/nodejs/node/blob/main/GOVERNANCE.md).
- **Zero-checkout `ubuntu-slim` annual review:** Every January 2 (`19 9 2 1 *`), `.github/workflows/maintenance.yml` runs `policy-review` on a lightweight `ubuntu-slim` container (`cache-mode: none`, `issues: write`, zero external SaaS dependencies) to open one pinned checklist issue covering `.github/SECURITY.md`, `.github/AI_POLICY.md`, `GOVERNANCE.md`, `MAINTAINERS.md` (six-month inactivity audit), `.github/{ACCESSIBILITY,CODE_OF_CONDUCT,SUPPORT}.md`, `OSPS-AC-01.01` hardware 2FA/passkeys, and `mise run repo:apply --check`.
- **Automated `last-reviewed` advancement:** When maintainers bump `[security] reviewed` (accepting either a year or an ISO `YYYY-MM-DD` date) and run `mise run repo:gen`, `.github/SECURITY.md` and `header.last-reviewed` in `.github/security-insights.yml` advance together so machine-readable attestation never stalls at repository creation.

## Trade-Offs and Rejected Alternatives

Production open-source projects pick different points along the governance-complexity spectrum (`curl` documents a candid [`BDFL` governance page](https://curl.se/docs/governance.html), [`prometheus/governance`](https://github.com/prometheus/governance/blob/main/GOVERNANCE.md) pairs team ownership with Steering Committee votes, [`python/peps` PEP 13](https://peps.python.org/pep-0013/) adds employer-diversity seat caps and recall elections, and [`kubernetes/community`](https://github.com/kubernetes/community/blob/master/community-membership.md) plus [`rust-lang/team`](https://github.com/rust-lang/team) run org-level permission automation):

| Design Choice | Adopted Approach | Rejected Alternative | Rationale and Trade-Off |
| :--- | :--- | :--- | :--- |
| **Governance & roster store** | Single `.config/community.toml` + stdlib Python `repo:gen` | Separate hand-edited Markdown + manual `CODEOWNERS` / `settings.toml` | Eliminates drift and runs pre-setup on personal or org repos, though repos still invite/remove GitHub collaborators explicitly via UI or org teams. |
| **Scale of ladder & voting** | Two models (`single` \| `council`) + three rungs (`Contributor`, `Reviewer`, `Maintainer`) | Elected Steering Council (`PEP 13`) or extra `[[reviewers]]` TOML tables | Avoids election voter rolls and schema weight for 1–15 maintainer repos until community scale demands formal elections. |
| **Rulesets at growth** | Multi-maintainer `single` & `council` get 2-person branch defaults; post-copy `release` splice | Locking branch rulesets behind post-copy codegen or leaving solo `0` forever | Protects multi-maintainer teams automatically without blocking custom branch approval tuning (such as raising required reviews to two). |
| **Annual attestation weight** | Lightweight `ubuntu-slim` reminder issue + weekly `repo:apply --check` | Org-wide Terraform/Peribolos bot syncing every team/user continuously | Works cleanly without org-wide admin PATs or third-party SaaS bots; assumes maintainers respond to annual review and weekly drift issues. |

> [!WARNING]
> **When to Outgrow This Model**
>
> Once a project spans multiple independent teams, over ~15 active maintainers, or multi-repo GitHub organizations requiring automated org-team membership provisioning and employer-diversity caps, adopt an elected Steering Committee model (`CNCF` elections template or `PEP 13`) paired with org-level declarative team automation like `rust-lang/team`.

## Adopting and Extending This Pattern

### Adopting Outside `markurtz/hello-agentic`

Teams using plain GitHub repositories without Copier can lift this accountability model incrementally in four steps:

1. **Publish a lean root charter and roster:** Keep `GOVERNANCE.md` focused on decision authority, a realistic GitHub contributor ladder (`Write`+ for merge-counting reviews), public pre-grant vetting, succession rules, and six-month emeritus transitions paired with same-day permission revocation.
2. **Drive ownership and metadata from one manifest:** Store maintainer handles, block areas, and sensitive grants (`admin`, `release`, `secrets`) in one structured file generating `MAINTAINERS.md`, `.github/CODEOWNERS`, deployment approvers, and `.github/security-insights.yml`, validated in CI against invalid roles or reviewer caps.
3. **Enforce two-person controls as soon as a second maintainer joins:** Require at least one approving `CODEOWNERS` review on branches, co-own `.github/**` across admins rather than one person, and enable `prevent_self_review` on release environments (`<= 6` reviewers).
4. **Close the loop once a year:** Schedule a lightweight read/issue-only annual workflow to verify 2FA/passkeys, inactivity transitions, live settings drift, and `header.last-reviewed`.

### Expanding Internally in `markurtz/hello-agentic`

Inside repositories generated from `markurtz/hello-agentic`:

- **Rotate maintainers, toggle governance, or add affiliations:** Edit `.config/community.toml` (reorder `lead`, move inactive members to `[[emeritus]]`, add optional `affiliation`, switch `governance = "single"` to `"council"`, or update `[security] reviewed`), run `mise run repo:gen` (`repo:gen --check` verifies parity), and run `mise run repo:apply` whenever `[environments.release]` reviewers change.
- **Customize governance prose safely:** Edit project-specific rules outside `<!-- >>> hello-agentic:* -->` markers in `GOVERNANCE.md` (`docs/project/governance.md` and `docs/project/maintainers.md` reflect root updates automatically), or adjust `template/GOVERNANCE.md.jinja`, `_community.py.jinja`, and `template/.github/settings.toml.jinja` in the template and propagate via `mise run self`, `mise run gen`, and `mise run snapshots`.

## See Also and References

- **Related architecture & workflow concepts:** [Concepts Hub](../index.md) · [Anatomy of the Repository Structure](../architecture/repo-structure.md) · [The Four-Tier File Ownership Model](../architecture/generated-and-owned-files.md) · [Designing `CONTRIBUTING.md`, Issue Forms, and PRs](contributing-and-pr-experience.md) · [Community Health Files and Organization Defaults](community-health-and-org-defaults.md) · [Designing `AI_POLICY.md`, Attribution, DCO, and Anti-Slop](../agents/ai-policy-and-dco.md) · [Security Policy, Security Insights, and OSPS Baseline](../tooling/security-and-osps-baseline.md) · [Settings as Code, Rulesets, Labels and Bots App](../workflows/github-settings-and-bots-app.md) · [Release Engineering and Trusted Publishing](../workflows/release-workflows.md) · [Scheduled Hygiene, Nightly, Weekly and Security](../workflows/scheduled-hygiene-and-security-workflows.md)
- **Repository policies & compliance:** [Project Governance](../../project/governance.md) · [Project Maintainers](../../project/maintainers.md) · [OSPS Baseline Mapping](../../project/security-baseline.md) · [GitHub Setup and Releasing](../../guides/github-setup.md)
- **External references:** [CNCF `GOVERNANCE-maintainer.md`](https://github.com/cncf/project-template/blob/main/GOVERNANCE-maintainer.md) · [Rust RFC 3392 Leadership Council](https://github.com/rust-lang/rfcs/blob/master/text/3392-leadership-council.md)
