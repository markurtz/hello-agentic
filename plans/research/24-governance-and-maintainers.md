<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T24` — Governance & Maintainer Accountability

- **Task ID:** `T24` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/files/governance-and-maintainers.md`
- **Priority / Scope:** `P2` · `R+O`
- **Current Stage:** `Done` *(Stage C & D applied and verified `2026-11-29`; `.renders/t24-protected-patches.patch` staged for `[PROTECTED]` `**/.config/mise/**` repo tasks and companion region/test edits)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** `Approved (DECISIONS: T24-R2 — Mark Kurtz, 2026-11-29)`

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

- **Scale governance proportionally to project maturity:** [GitHub Open Source Guides](https://opensource.guide/leadership-and-governance/) and the [CNCF Project Template](https://github.com/cncf/project-template) agree that governance should match a project's actual contributor base rather than copying foundation bylaws onto a one-person library. Solo or small repositories start with a single lead maintainer (or small maintainer group using lazy consensus), grow into a voting maintainer council (`GOVERNANCE-maintainer.md`), and only adopt elected steering committees (`GOVERNANCE-elections.md`) or federated subprojects (`GOVERNANCE-subprojects.md`) once community scale justifies the procedural overhead.
- **Separate decision authority from operational permissions and make one config the source of truth:** Rather than duplicating maintainer names across prose `MAINTAINERS.md`, `.github/CODEOWNERS`, release environment reviewers, and metadata manifests, modern engineering ecosystems treat a structured configuration file as canonical (for example, [`rust-lang/team`](https://github.com/rust-lang/team)'s `people/` and `teams/*.toml` generating GitHub permissions and bots, or Kubernetes's [`OWNERS`](https://github.com/kubernetes/community/blob/master/community-membership.md) files paired with org automation). Every maintainer entry should record scope (`areas`) and sensitive-resource grants (`admin`, `release`, `secrets`) per [`OSPS-GV-01.01`](https://baseline.openssf.org/).
- **Publish a clear contributor ladder, vetting gate, and emeritus lifecycle:** [OpenSSF OSPS Baseline](https://baseline.openssf.org/) (`OSPS-GV-01.02`, `OSPS-GV-04.01`) and [`kubernetes/community`](https://github.com/kubernetes/community/blob/master/community-membership.md) separate passive contributors, scoped reviewers, and maintainers with merge/release privileges. Following the XZ Utils (`CVE-2024-3094`) and OpenJS social-engineering advisories, projects require documented prior vetting before granting elevated permissions (`OSPS-GV-04.01`), explicit inactivity transitions to emeritus status (commonly 6–12 months, as in [`nodejs/node`](https://github.com/nodejs/node/blob/main/GOVERNANCE.md) and CNCF templates), immediate revocation of sensitive access upon departure, and a lightweight reinstatement path for returning emeritus maintainers.
- **Align documented rules with GitHub's actual permission mechanics:** Written governance promises fail when they contradict platform enforcement. On GitHub, repository [`Triage` roles](https://docs.github.com/en/organizations/managing-user-access-to-your-organizations-repositories/managing-repository-roles/repository-roles-for-an-organization) cannot submit approvals that satisfy `required_approving_review_count` (at least `Write` access is required); deployment environments support up to 6 required reviewers with optional [`prevent_self_review`](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments); and ruleset [`require_code_owner_review`](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets) only enforces `.github/CODEOWNERS` when enabled alongside required reviews.
- **Enforce continuity ("Contributor Absence Factor" >= 2) and periodic access attestation:** Both the [OpenSSF Best Practices Badge](https://www.bestpractices.dev/) (Silver SHOULD, Gold MUST) and [CHAOSS Contributor Absence Factor](https://chaoss.community/) (renamed from "Bus Factor" in mid-2024) treat single-person operational bottlenecks as structural supply-chain risks. Projects pair hardware MFA/passkeys (`OSPS-AC-01.01`) with scheduled annual or semi-annual reviews of maintainer rosters, sensitive access grants, and policy dates (`header.last-reviewed` in [`.github/security-insights.yml`](https://github.com/ossf/security-insights)).

### Authoritative Specifications, Standards & Frameworks

- **[OpenSSF OSPS Baseline](https://baseline.openssf.org/) ([`ossf/security-baseline`](https://github.com/ossf/security-baseline), `v2026.08.28`, released `2026-08-28`; prior `v2026.02.19`; accessed `2026-11-24`):**
  - **`OSPS-GV-01.01` (Levels 2–3):** Project documentation MUST include a list of project members with access to sensitive resources (e.g., `MAINTAINERS.md` or `GOVERNANCE.md`).
  - **`OSPS-GV-01.02` (Levels 2–3):** Project documentation MUST describe the roles and responsibilities for members of the project.
  - **`OSPS-GV-02.01` (Levels 1–3):** Project MUST maintain public discussion mechanisms for proposed changes, development topics, and usage obstacles.
  - **`OSPS-GV-03.01` / `OSPS-GV-03.02` (Levels 1–3 / 2–3):** Project documentation MUST explain the contribution process and requirements for acceptable contributions.
  - **`OSPS-GV-04.01` (Level 3 — *Require Formal Review of Permission Grants*):** Project documentation MUST have a policy that code collaborators are reviewed prior to granting escalated permissions to sensitive resources (note: `v2026.08.28` removed the leading `"While active,"` qualifier across control texts).
  - **`OSPS-AC-01.01` & `OSPS-AC-02.01` (Access Control):** Require MFA/passkeys for sensitive actions and least-privilege defaults for new collaborators.
- **[OpenSSF Security Insights](https://github.com/ossf/security-insights) (`v2.2.0`, released `2026-01-31` / `2026-02-01` UTC; accessed `2026-11-24`):** Defines machine-readable YAML fields `header.last-reviewed` (date maintainers last reviewed the file), `project.administrators` (list of `Contact` entries with `name`, `primary`, and optional `affiliation`, `email`, `social`), `repository.core-team`, and `repository.documentation.governance`.
- **[OpenSSF Best Practices Badge](https://www.bestpractices.dev/) ([`ossf/best-practices-badge`](https://github.com/ossf/best-practices-badge); accessed `2026-11-24`):** Silver criteria require documented governance, public role/responsibility mapping, continuity if a single person leaves or is incapacitated, and SHOULD have a bus factor >= 2; Gold criteria require (MUST) a bus factor >= 2 and at least two unassociated significant contributors.
- **[CNCF Project Template](https://github.com/cncf/project-template) (CNCF SIG Contributor Strategy; accessed `2026-11-24`):** Provides `GOVERNANCE-maintainer.md`, `GOVERNANCE-elections.md`, `GOVERNANCE-subprojects.md`, `MAINTAINERS.md` (listing organizational affiliations and emeritus transitions, commonly after 12 months of inactivity), and `CONTRIBUTOR_LADDER.md`.
- **[Apache Software Foundation Voting & Lazy Consensus](https://www.apache.org/foundation/voting.html) (accessed `2026-11-24`):** Distinguishes procedural votes (simple majority), code modifications (consensus approval: at least three binding `+1` votes and zero technical `-1` vetoes with justification), release votes (majority with at least three binding `+1` votes), and lazy consensus ("silence is consent" over a waiting window such as 72 hours, halted by a valid objection).
- **[GitHub Platform Governance Docs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners) (accessed `2026-11-24`):**
  - **`CODEOWNERS` & Rulesets ([`available-rules-for-rulesets`](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets)):** Maps file paths to `@user` or `@org/team`; enforced only when `require_code_owner_review` and `required_approving_review_count >= 1` are enabled in rulesets.
  - **Repository Roles ([`repository-roles-for-an-organization`](https://docs.github.com/en/organizations/managing-user-access-to-your-organizations-repositories/managing-repository-roles/repository-roles-for-an-organization)):** Only `Write`, `Maintain`, and `Admin` reviews satisfy required-review merge checks; `Read` and `Triage` approvals are non-blocking.
  - **Deployment Environments ([`manage-environments`](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments)):** Up to 6 required reviewers (users or teams with at least read access), with `prevent_self_review` blocking the workflow initiator from approving their own deployment.
- **[CodeMeta `3.0`](https://codemeta.github.io/terms/) (accessed `2026-11-24`):** Maps `maintainer` directly to Schema.org `Person` or `Organization` entities.
- **[CHAOSS Contributor Absence Factor](https://chaoss.community/) (renamed from "Bus Factor" in mid-2024; accessed `2026-11-24`):** Measures the smallest number of contributors responsible for 50% of contributions as a project continuity and risk metric.
- **[EU Cyber Resilience Act (`Regulation (EU) 2024/2847`)](https://eur-lex.europa.eu/eli/reg/2024/2847/oj) (entered into force `2024-12-10`; accessed `2026-11-24`):** Exempts non-commercial FOSS maintainers from manufacturer penalties, sets commercial manufacturer Article 14 vulnerability reporting from `2026-09-11`, and applies lighter Article 24 duties (documented cybersecurity policy, vulnerability handling, authority cooperation) to "open-source software stewards" starting `2027-12-11`.

### Common Production Setups & Trade-Off Patterns

#### 1. Governance Decision Models

| Approach / Pattern | Strengths | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **Single lead + lazy consensus when >= 2 maintainers** *(this repo's `single`)* | Fast deadlock resolution; minimal ceremony for 1–2 person tools; scales smoothly once a second maintainer joins. | Single point of failure and burnout risk if no deputy or succession rule exists; can deter external contributors who fear arbitrary overrides. | Solo-founded libraries, templates, and young OSS tools. |
| **Maintainer Council (lazy consensus + simple/supermajority vote)** *(this repo's `council`, `cncf/project-template` `GOVERNANCE-maintainer.md`)* | Shared ownership and bus factor >= 2; formal removal checks (`2/3` supermajority) protect against unilateral capture. | Stalls if inactive maintainers retain voting quorum without an enforced emeritus rule; tie-breaking needs an explicit rule. | Multi-maintainer OSS projects (3–15 maintainers) across teams or companies. |
| **Elected Steering Committee** *(e.g., `python/peps` PEP 13, `prometheus/governance`, `cncf/project-template` `GOVERNANCE-elections.md`)* | Broad community legitimacy; employer-diversity caps prevent single-vendor capture; formal no-confidence accountability. | High administrative overhead (voter rolls, nominations, annual elections); overkill below ~15 active contributors. | Large ecosystems and foundation-hosted infrastructure projects. |
| **Federated Subprojects / SIGs** *(e.g., `kubernetes/community`, `rust-lang/team`)* | Delegates technical autonomy to domain teams (`OWNERS` / `.toml` teams) while reserving cross-cutting policy for a top-level council. | Complex permission and liaison machinery; requires dedicated org automation. | Multi-repo foundations, compilers, and container orchestration platforms. |
| **Pure BDFL** *(e.g., `curl/curl`)* | Honest about real-world authority; zero committee bureaucracy; area maintainers handle routine decisions. | Requires exceptional personal trust and succession clarity if the founder steps back. | Long-lived founder-led utilities with a strong historical maintainer. |

#### 2. Maintainer Inventory & Access Synchronization

| Approach / Pattern | Strengths | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **Structured TOML -> generated docs + CODEOWNERS + metadata** *(this repo's `.config/community.toml` + `repo:gen`)* | Single source of truth keeps `MAINTAINERS.md`, `.github/CODEOWNERS`, `security-insights.yml`, `codemeta.json`, and `publiccode.yml` in sync with drift checks (`gen --check`). | Does not directly invite/remove GitHub collaborators or org team members; environment reviewers in `settings.toml` can still drift if uncoupled. | Self-contained repositories without external GitHub org infrastructure bots. |
| **Prose-only `MAINTAINERS.md` + manual `CODEOWNERS`** | Zero generator tooling needed; familiar to any contributor. | Rapidly drifts from actual GitHub admin/release permissions and `security-insights.yml`, failing `OSPS-GV-01.01` audits. | Small projects unwilling to run code-generation checks. |
| **Declarative GitHub team sync** *(e.g., `rust-lang/team` TOML + Terraform/Peribolos)* | Reconciles GitHub org teams, repository permissions, and bots directly from PR-reviewed files. | Requires an org-level admin token and dedicated sync runner; unusable on personal GitHub user accounts (no GitHub Teams). | Multi-repo GitHub organizations (Rust, Kubernetes, CNCF). |

#### 3. Review & Release Gate Enforcement

| Approach / Pattern | Strengths | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **Solo-compatible (`required_approving_review_count = 0`, `prevent_self_review = false`)** *(this repo's default)* | Solo maintainers never hit self-deadlock on `main` or `release` environment approvals; prose in `GOVERNANCE.md` still asks for peer review when >= 2 maintainers exist. | Multi-maintainer repos can accidentally merge or publish without peer review because the platform does not enforce the `GOVERNANCE.md` rule. | Single-maintainer repos (must tighten when a second maintainer is added). |
| **Enforced two-person rule (`required_approving_review_count >= 1`, `require_code_owner_review = true`, `prevent_self_review = true`)** | Defends technically against single-account compromise or rogue maintainer commits/releases (`CVE-2024-3094` / `colors.js`). | Blocks solo maintainers completely; `prevent_self_review` locks out a 1-person `release` environment. | Any project with >= 2 active maintainers (especially with `council` governance). |

### Open-Source Ecosystem Comparison (7 Repositories Verified Directly)

| Repository | Decision Model & Governance Doc | Maintainer Roster & Access Source | Lifecycle, Emeritus & Removal Rules |
| :--- | :--- | :--- | :--- |
| **[`kubernetes/community`](https://github.com/kubernetes/community/blob/master/community-membership.md)** | Federated SIGs + Steering Committee; formal contributor ladder (`member` -> `reviewer` -> `approver` -> `subproject owner`). | Per-folder `OWNERS` (`reviewers`, `approvers`) + `sigs.yaml` + `kubernetes/org` team definitions. | Requires 2FA and sponsorship from 2 reviewers/approvers across different companies; documented stepping-down and inactivity removal. |
| **[`rust-lang/team`](https://github.com/rust-lang/team) + [RFC 3392](https://github.com/rust-lang/rfcs/blob/master/text/3392-leadership-council.md)** | Top-level Leadership Council (delegates from teams, replaced Core Team via RFC 3392). | `people/*.toml` + `teams/*.toml` declaratively map GitHub teams, `bors`, `crater`, and repo permissions. | Membership and permission grants occur via PRs to `rust-lang/team`; alumni archived cleanly in repo history/metadata. |
| **[`python/peps` (PEP 13)](https://peps.python.org/pep-0013/)** | 5-seat Steering Council elected by Python core team after each feature release. | Core team roster + Steering Council records; max 2 council seats from the same employer. | Core team member ejection by 2/3 Steering Council vote (4/5); core team can trigger 2/3 no-confidence recall of any/all council seats. |
| **[`nodejs/node`](https://github.com/nodejs/node/blob/main/GOVERNANCE.md)** | Technical Steering Committee (TSC) + Collaborators; consensus-seeking first. | `README.md` Collaborators / TSC lists; nominations pass on 1-week lazy consensus unless objected. | Automatic transition to Emeritus after 12 months without authoring/approving a landed commit; 1-week TSC lazy consensus to restore. |
| **[`cncf/project-template`](https://github.com/cncf/project-template)** | Choice of 3 templates (`GOVERNANCE-maintainer.md`, `GOVERNANCE-elections.md`, `GOVERNANCE-subprojects.md`). | `MAINTAINERS.md` (with corporate affiliation) + `CONTRIBUTOR_LADDER.md`. | Commonly 12-month inactivity transition to Emeritus; supermajority (`2/3`) vote for involuntary removal; CNCF TOC diversity checks. |
| **[`prometheus/governance`](https://github.com/prometheus/governance/blob/main/GOVERNANCE.md)** | Prometheus Team + Steering Committee; consensus first, >50% Steering Committee vote on policy/deadlocks. | `GOVERNANCE.md` + `ROLES.md` defining maintainer/team responsibilities. | Voluntary transition or involuntary demotion to Emeritus for sustained inactivity; explicit policy-amendment vote rules. |
| **[`curl/curl`](https://curl.se/docs/governance.html)** | Documented BDFL (Daniel Stenberg) with rough consensus first and area-maintainer executive decisions on deadlocks. | `docs/GOVERNANCE.md` + maintainer/contributor docs; independent (no foundation/legal entity). | Practical, low-ceremony governance explicitly framed as historical convenience rather than ideology. |

### Failure Modes, Incidents & Empirical Evidence

- **Multi-year social engineering of a burned-out solo maintainer — XZ Utils (`CVE-2024-3094`, `2024-03-29`):** As documented in [Andres Freund's `oss-security` disclosure](https://www.openwall.com/lists/oss-security/2024/03/29/4) and [Lasse Collin's Tukaani statement](https://tukaani.org/xz-backdoor/), the persona "Jia Tan" built trust via benign patches from late 2021 while apparent sockpuppet accounts pressured an overwhelmed sole maintainer to share commit and release tarball authority, culminating in obfuscated backdoor payloads shipped in `5.6.0` and `5.6.1` release tarballs.
- **Coordinated social engineering targeting JavaScript projects (`2024-04-15`):** The [OpenSSF and OpenJS Foundation joint security alert](https://openssf.org/blog/2024/04/15/open-source-security-openssf-and-openjs-foundations-issue-alert-for-social-engineering-takeovers-of-open-source-projects/) disclosed a six-month email campaign using varying names and overlapping GitHub accounts to demand maintainer access on an OpenJS-hosted project (plus similar patterns on two non-OpenJS projects), blocked and reported to CISA.
- **Unvetted solo-maintainer handover — `event-stream` / `flatmap-stream` ([`dominictarr/event-stream#116`](https://github.com/dominictarr/event-stream/issues/116), `2018-11-20`):** An exhausted solo maintainer transferred npm publish rights for `event-stream` (1.5–2M weekly downloads) to contributor `right9ctrl`, who published `event-stream@3.3.6` depending on `flatmap-stream@0.1.1` containing an encrypted payload targeting Copay Bitcoin wallets.
- **Solo-maintainer burnout and insider sabotage — `colors.js` / `faker.js` (`Jan 2022`):** Sole maintainer Marak Squires used legitimate maintainer credentials to wipe `faker.js` (`v6.6.6`) and push an infinite loop in `colors.js` (`v1.4.1`, `v1.4.44-liberty-2`), disrupting downstream builds and demonstrating that single-person push/publish authority defeats external-attacker threat models *(summary via secondary security reports; see General References)*.
- **Empirical concentration risk — Avelino et al. ([`arXiv:1604.06766`](https://arxiv.org/abs/1604.06766), ICPC 2016):** Automated Degree-of-Authorship analysis across 133 popular GitHub repositories found **65% had a Truck Factor <= 2** (with a large share at 1).
- **Maintainer unpaid burden and security gap *(General Reference — Tidelift Survey)*:** Industry surveys by Tidelift consistently report roughly **60% of open-source maintainers are unpaid**, around **60% have quit or considered quitting**, and paid maintainers are over **55% more likely** to implement security and maintenance practices than unpaid volunteers.

### What Changed in the Last 12 Months (`Nov 2025 – Nov 2026`)

- **OpenSSF OSPS Baseline `v2026.02.19` and `v2026.08.28` (`Feb` & `Aug 2026`):** Stabilized governance controls `OSPS-GV-01` through `OSPS-GV-04`, removed the `"While active,"` qualifier across control texts in `v2026.08.28`, and refined crosswalks to NIST SSDF and the EU Cyber Resilience Act.
- **OpenSSF Security Insights `v2.2.0` (`2026-01-31` / `2026-02-01` UTC):** Shipped schema `2.2.0`, adding `project.documentation.design` (`OSPS-SA-01`) and formalizing `project.administrators`, `repository.core-team`, `repository.documentation.governance`, and `header.last-reviewed`.
- **EU Cyber Resilience Act Article 14 live (`2026-09-11`):** Mandatory 24-hour commercial vulnerability reporting began `2026-09-11`, driving enterprise consumers to audit upstream `MAINTAINERS.md`, `GOVERNANCE.md`, and `security-insights.yml` ahead of Article 24 open-source steward duties (`2027-12-11`).
- **AI-era PR floods replacing implicit trust-by-volume:** Automated low-effort PRs broke historical "several merged PRs = trustworthy" heuristics, reinforcing explicit vetting policies (`OSPS-GV-04.01`) and explicit contributor trust lists (`mitchellh/vouch`).

### PRD Task Row Corrections & Scope Notes

- **Files missing from the PRD `T24` "Key Sources & Blocks" column:** Beyond `GOVERNANCE.md`, `MAINTAINERS.md`, `.config/community.toml`, and `repo/_community.py`, maintainer and governance behavior spans `template/.config/mise/tasks/repo/gen.jinja` (`codeowners`), `template/.config/mise/tasks/repo/_metadata.py.jinja` (`security-insights.yml`, `codemeta.json`, `publiccode.yml`), `template/.github/settings.toml.jinja` (`[environments.release]`, `[rulesets.main]`), `template/.config/mise/tasks/repo/apply.jinja` (`reviewer()`, `environment_call()`, `ruleset_call()`), `template/.github/workflows/maintenance.yml.jinja` (`policy-review`), `extensions/names.py` (`handle_error`, `maintainers_error`), `copier.yml` (`maintainers`, `governance_model`), and `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/security-baseline.md.jinja`.
- **Controls missing from the PRD `T24` "Primary Pillars & Standards" column:** Only `OSPS-GV-01.01` is named in the row, whereas `security-baseline.md` and `GOVERNANCE.md` also implement `OSPS-GV-01.02` (roles & responsibilities) and `OSPS-GV-04.01` (Level 3 vetting policy prior to elevated permissions).

### Verified Primary Sources & General References

| Source / Spec | Type | Version / Date | Accessed | URL | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **OpenSSF OSPS Baseline** | Spec (`ossf/security-baseline`) | `v2026.08.28` (`2026-08-28`; prior `v2026.02.19`) | `2026-11-24` | <https://baseline.openssf.org/> | `OSPS-GV-01.01`, `OSPS-GV-01.02`, `OSPS-GV-04.01` (L3), `OSPS-AC-01.01`/`02.01`; removal of `"While active,"` in `v2026.08.28`. |
| **OpenSSF OSPS Baseline Releases** | Release Notes | `v2026.08.28` (`2026-08-28`) | `2026-11-24` | <https://github.com/ossf/security-baseline/releases> | Version history and release dates for `v2026.02.19` and `v2026.08.28`. |
| **OpenSSF Security Insights** | Spec (`ossf/security-insights`) | `v2.2.0` (`2026-01-31` / `2026-02-01` UTC) | `2026-11-24` | <https://github.com/ossf/security-insights/releases> | Schema `2.2.0` (`last-reviewed`, `administrators`, `core-team`, `Contact.affiliation`, `documentation.governance`). |
| **OpenSSF Best Practices Badge** | Criteria (`bestpractices.dev`) | Living spec | `2026-11-24` | <https://www.bestpractices.dev/> | Silver/Gold governance documentation, continuity on departure, and bus factor >= 2 criteria. |
| **CNCF Project Template** | Templates (`cncf/project-template`) | Living repo | `2026-11-24` | <https://github.com/cncf/project-template> | `GOVERNANCE-{maintainer,elections,subprojects}.md`, `MAINTAINERS.md` affiliations/emeritus, `CONTRIBUTOR_LADDER.md`. |
| **ASF Voting Guidelines** | Spec (`apache.org`) | Living policy | `2026-11-24` | <https://www.apache.org/foundation/voting.html> | Procedural simple majority, code modification consensus (`3 +1`, no `-1` veto), and lazy consensus. |
| **GitHub CODEOWNERS Docs** | Platform Docs | Living docs | `2026-11-24` | <https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners> | `CODEOWNERS` syntax (`@user`, `@org/team`) and path-precedence behavior. |
| **GitHub Rulesets Docs** | Platform Docs | Living docs | `2026-11-24` | <https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets> | `required_approving_review_count` and `require_code_owner_review` ruleset enforcement. |
| **GitHub Repository Roles** | Platform Docs | Living docs | `2026-11-24` | <https://docs.github.com/en/organizations/managing-user-access-to-your-organizations-repositories/managing-repository-roles/repository-roles-for-an-organization> | `Triage` role cannot approve required-review PRs; `Write`/`Maintain`/`Admin` required. |
| **GitHub Environments Docs** | Platform Docs | Living docs | `2026-11-24` | <https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments> | Max 6 required reviewers (users/teams) and `prevent_self_review` deployment protection rule. |
| **CodeMeta `3.0` Terms** | Spec (`codemeta.github.io`) | `3.0` | `2026-11-24` | <https://codemeta.github.io/terms/> | `maintainer` property expecting Schema.org `Person` or `Organization`. |
| **CHAOSS Contributor Absence Factor** | Metric (`chaoss.community`) | Renamed mid-2024 | `2026-11-24` | <https://chaoss.community/> | Renaming of "Bus Factor" to Contributor Absence Factor (50% contribution threshold). |
| **Open Source Guides: Leadership & Governance** | Guide (`opensource.guide`) | Living guide | `2026-11-24` | <https://opensource.guide/leadership-and-governance/> | BDFL, Meritocracy, Liberal Contribution Model, and `GOVERNANCE.md` scope. |
| **EU Cyber Resilience Act (`2024/2847`)** | Regulation (`EUR-Lex`) | `2024/2847` (`2024-12-10` in force; `2026-09-11` Art. 14; `2027-12-11` Art. 24) | `2026-11-24` | <https://eur-lex.europa.eu/eli/reg/2024/2847/oj> | Open-source software steward exemption from manufacturer fines and Art. 24 policy duties. |
| **Kubernetes Community Membership** | OSS Repo (`kubernetes/community`) | Living repo | `2026-11-24` | <https://github.com/kubernetes/community/blob/master/community-membership.md> | 4-tier ladder (`member` -> `reviewer` -> `approver` -> `subproject owner`), 2FA, dual-company sponsorship, `OWNERS`. |
| **Rust Teams & RFC 3392** | OSS Repo (`rust-lang/team`, `rust-lang/rfcs`) | RFC 3392 (`Leadership-Council`) | `2026-11-24` | <https://github.com/rust-lang/team> | TOML-driven team definitions (`people/`, `teams/`) syncing GitHub permissions; Leadership Council ([RFC 3392](https://github.com/rust-lang/rfcs/blob/master/text/3392-leadership-council.md)). |
| **Python PEP 13** | Governance Spec (`peps.python.org`) | PEP 13 | `2026-11-24` | <https://peps.python.org/pep-0013/> | 5-seat Steering Council, max-2-per-employer cap, 2/3 ejection & no-confidence recall. |
| **Node.js `GOVERNANCE.md`** | OSS Repo (`nodejs/node`) | Living repo | `2026-11-24` | <https://github.com/nodejs/node/blob/main/GOVERNANCE.md> | TSC + Collaborators, 1-week lazy consensus nominations, 12-month auto-emeritus, 1-week reinstatement. |
| **Prometheus `GOVERNANCE.md`** | OSS Repo (`prometheus/governance`) | Living repo | `2026-11-24` | <https://github.com/prometheus/governance/blob/main/GOVERNANCE.md> | Consensus-first, >50% Steering Committee vote, emeritus demotion (`ROLES.md`). |
| **`curl` Governance** | OSS Repo (`curl/curl`) | Living doc | `2026-11-24` | <https://curl.se/docs/governance.html> | BDFL with rough consensus first and area-maintainer executive decisions. |
| **XZ Utils Disclosure (`CVE-2024-3094`)** | Primary Advisory (`oss-security`) | `2024-03-29` | `2026-11-24` | <https://www.openwall.com/lists/oss-security/2024/03/29/4> | Technical disclosure of `liblzma` release-tarball backdoor (`5.6.0`/`5.6.1`). |
| **XZ Utils Maintainer Statement** | Primary Statement (`tukaani.org`) | `2024` | `2026-11-24` | <https://tukaani.org/xz-backdoor/> | Lasse Collin's account of burnout, off-list coordination, and GitHub/tarball delegation to Jia Tan. |
| **OpenSSF & OpenJS Social-Engineering Alert** | Primary Advisory (`openssf.org`) | `2024-04-15` | `2026-11-24` | <https://openssf.org/blog/2024/04/15/open-source-security-openssf-and-openjs-foundations-issue-alert-for-social-engineering-takeovers-of-open-source-projects/> | Intercepted 6-month multi-alias maintainer-takeover campaign against OpenJS and two other JS projects. |
| **`event-stream` Incident Thread** | Primary Issue (`dominictarr/event-stream#116`) | `2018-11-20` | `2026-11-24` | <https://github.com/dominictarr/event-stream/issues/116> | Unvetted maintainer handover leading to `flatmap-stream@0.1.1` Copay payload. |
| **Avelino et al. Truck Factor Paper** | Academic Paper (`arXiv:1604.06766`) | ICPC 2016 | `2026-11-24` | <https://arxiv.org/abs/1604.06766> | Empirical finding that 65% of 133 popular GitHub repos had Truck Factor <= 2. |
| **Tidelift Maintainer Survey *(General Reference)*** | Industry Survey Summary | 2024–2026 coverage | `2026-11-24` | `businesswire.com` *(via search summary; exact PDF unverified)* | ~60% unpaid maintainers, ~60% quit/considered quitting, >55% security practice gap. |
| **`colors.js` / `faker.js` Sabotage *(General Reference)*** | Incident Summary | `Jan 2022` | `2026-11-24` | <https://snyk.io/> *(via search summary; primary commits removed)* | Solo maintainer Marak Squires pushing infinite loop in `colors.js` (`1.4.1`) and wiping `faker.js` (`6.6.6`). |

### Unverified Leads

- **Exact YAML line-by-line diff of `baseline/OSPS-GV.yaml` at `v2026.08.28`:** Search confirmed the control IDs (`OSPS-GV-01.01`, `OSPS-GV-01.02`, `OSPS-GV-04.01`), maturity-level applicability, and removal of `"While active,"` in `v2026.08.28`, but raw `baseline/OSPS-GV.yaml` inside `ossf/security-baseline` was not fetched verbatim in this session.
- **Exact edition URL/PDF for Tidelift's latest "State of the Open Source Maintainer" report:** Secondary summaries confirmed the `~60% unpaid`, `~60% quit/considered quitting`, and `>55% security gap` statistics, but the primary Tidelift landing/PDF URL was not opened directly; listed as `General Reference` above.
- **Original GitHub commit/issue URLs for `colors.js` / `faker.js` (`Jan 2022`):** Secondary security advisories confirmed versions (`colors@1.4.1`, `1.4.44-liberty-2`, `faker@6.6.6`), but original GitHub repository commits were removed/force-pushed during remediation; listed as `General Reference`.
- **Exact commit SHA of `cncf/project-template`:** Governance templates (`GOVERNANCE-maintainer.md`, `GOVERNANCE-elections.md`, `GOVERNANCE-subprojects.md`, `MAINTAINERS.md`, `CONTRIBUTOR_LADDER.md`) were verified via web search without pinning a specific git commit SHA.

## Stage B — Current Repository Audit & Gap Analysis

> [!NOTE]
> **Live-Disk Sync (`2026-11-29` — `T01`–`T21` Complete, `T22`–`T23` In Progress, Simplified CI/CD):** Re-verified against the working tree after `T01`–`T21` finished and CI/CD workflows were simplified:
>
> - **Confirmed file layout & ownership (`T01`, `T03`, `T04`, `T07`, `T16`):** `.mise/tasks/repo/*` lives at `.config/mise/tasks/repo/*`; community policy files (`CONTRIBUTING.md`, `SECURITY.md`, `AI_POLICY.md`, `CODE_OF_CONDUCT.md`, `SECRETS.md`, `SUPPORT.md`) live in `.github/`; `DEVELOPING.md` is confirmed at **repo root** (`selfhost.py:83`, `GOVERNANCE.md.jinja:49`, `_metadata.py.jinja:174,235`), not `docs/DEVELOPING.md`; `GOVERNANCE.md` and `MAINTAINERS.md` remain at repo root. `.github/settings.toml` is `SELF_HOSTED` in `src/template_tools/selfhost.py:312-314` (preserving `# >>> <name>` regions automatically via `REGION` at `:125-134`), and `docs/project/security-baseline.md` is `ALWAYS_MANAGED` (`selfhost.py:119`).
> - **`T21` (`security-baseline.md` & Security Insights) landed `L1`–`L3` natively:** `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/security-baseline.md.jinja` is now pinned to **`OSPS Baseline v2026.08.28`** with an explicit `Level` column (`L1` / `L2` / `L3`) — so Turn 1 **`D4.2: B`** (adding `OSPS-GV-04.01 | L3`) fits `T21`'s exact table format seamlessly. `_metadata.py.jinja:124,259,375` still ignores `[security] reviewed` and hardcodes `github.com/<handle>` / `"Person"`.
> - **`T15` / `T16` / `T19` / simplified CI/CD:** `pr-title.yml` was replaced by `pr-hygiene.yml` (`required_status_checks = ["ci-ok", "pr | hygiene"]`, while `GOVERNANCE.md.jinja:14` still mentions only `ci-ok`); `maintenance.yml.jinja:176-209` runs `policy-review` zero-checkout / zero-SaaS on `{{ ci.runner.slim }}` (`ubuntu-slim`, `cache-mode: none`, off-`:00` cron `19 9 2 1 *`) and ALREADY includes `T19`'s 4th `.github/AI_POLICY.md` checklist item, while still omitting 2FA, 6-month inactivity, `repo:apply --check`, and `last-reviewed` sync. `repo/apply.jinja` already validates `CODEOWNERS` errors (`:545-552`) and environment `protection_rules` (`:676-695`).
> - **`T22` & `T23` (in progress):** Touch `NOTICE` / `lock_components()` in `_metadata.py.jinja:486-556` and `OSPS-QA-02.01` in `security-baseline.md.jinja:79` — completely disjoint from `T24`'s `security_insights()`/`_contacts()`/`codemeta()` and `## Governance` slices.

### Audited Repository Artifacts

- `copier.yml` (`lines 141–146, 365–385`)
- `extensions/names.py` (`lines 77–85, 253–296`)
- `template/GOVERNANCE.md.jinja` (`lines 1–53`)
- `template/MAINTAINERS.md.jinja` (`lines 1–25`)
- `template/.config/community.toml.jinja` (`lines 1–53`)
- `template/.config/agents.toml.jinja` (`lines 75–150`)
- `template/.github/SECURITY.md.jinja` (`lines 80–112`)
- `template/.github/CODE_OF_CONDUCT.md.jinja` (`lines 1–16, 63`)
- `template/.config/mise/tasks/repo/_community.py.jinja` (`lines 1–522`)
- `template/.config/mise/tasks/repo/_metadata.py.jinja` (`lines 1–674`)
- `template/.config/mise/tasks/repo/gen.jinja` (`lines 171–301, 704–756`)
- `template/.config/mise/tasks/repo/apply.jinja` (`lines 170–196, 381–437, 545–552, 676–695`)
- `template/.github/settings.toml.jinja` (`lines 100–220`)
- `template/.github/workflows/maintenance.yml.jinja` (`lines 28–40, 176–209`)
- `template/.github/workflows/weekly.yml.jinja` & `template/.github/workflows/pr-hygiene.yml.jinja`
- `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/governance.md.jinja` (`lines 1–7`)
- `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/maintainers.md.jinja` (`lines 1–7`)
- `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/security-baseline.md.jinja` (`lines 5–26, 50–61, 101–103`)
- `src/template_tools/selfhost.py` (`lines 74–140, 309–315`) and `.config/self.yml`
- `defaults/` (`CODE_OF_CONDUCT.md.jinja`, `CONTRIBUTING.md.jinja`, `README.md.jinja`, `SECURITY.md.jinja`, `SUPPORT.md.jinja`)
- Root self-hosted & project-owned copies: `GOVERNANCE.md`, `MAINTAINERS.md`, `.config/community.toml`, `.github/CODEOWNERS`, `.github/settings.toml`, `.github/security-insights.yml`, `docs/project/security-baseline.md`
- Completed sibling concept docs checked for overlap: `docs/concepts/workflows/github-settings-and-bots-app.md`, `docs/concepts/workflows/scheduled-hygiene-and-security-workflows.md`, `docs/concepts/tooling/security-and-osps-baseline.md`, `docs/concepts/files/contributing-and-pr-experience.md`, `docs/concepts/architecture/generated-and-owned-files.md`
- Tests: `tests/integration/test_github_files.py` (`lines 159–174, 1320–1340, 1488–1735`), `tests/integration/test_render_structure.py` (`lines 300–315`), `tests/integration/test_root_files.py` (`lines 180–265`), `tests/integration/test_update.py` (`lines 58–68`), `tests/unit/test_names.py` (`lines 97–108`)

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Proportional governance model** | Start lightweight (`single` lead + lazy consensus) and switch to a `council` as maintainers grow, with one canonical config driving generated text (`cncf/project-template`, `opensource.guide`). | `copier.yml:378–385` asks `governance_model` (`single` \| `council`); `template/GOVERNANCE.md.jinja:6,14–18` renders prose once (line 14 also still cites only `ci-ok`, missing `pr | hygiene`). `.config/community.toml.jinja` writes `governance = ...`, which `template/.config/mise/tasks/repo/_community.py.jinja:161–188` never reads and `GOVERNANCE.md` has no managed region for. | **Minor/Major (`G1`):** `governance` in `.config/community.toml` is dead config; editing it never updates `GOVERNANCE.md` and `repo:gen --check` passes silently. | Putting a `<!-- >>> template:model -->` region in `GOVERNANCE.md` makes `community.toml` truly canonical while leaving prose outside markers clean (`Turn 1 D1.1: A`). |
| **Org/team maintainer handles in metadata** | Support both individual GitHub users (`@user`) and org teams (`@org/team`) cleanly across `CODEOWNERS`, environments, and metadata (`CodeMeta 3.0` `Person` \| `Organization`, `Security Insights`). | `extensions/names.py:77–80,253–266` explicitly accepts `org/team` for `maintainer`, and `repo/apply.jinja:170–189` resolves teams via `orgs/{org}/teams/{team}`. However, `_community.py.jinja:351` builds `https://github.com/{community.lead}`, `_metadata.py.jinja:259` builds `https://github.com/{person['github']}`, and `_metadata.py.jinja:374–375` hardcodes `"@type": "Person"` and `https://github.com/{person['github']}` (only `_community.py:498–503`'s `_profile()` handles `/`). | **Major (`G2`):** Passing an `org/team` lead maintainer generates broken 404 GitHub URLs in `.github/SECURITY.md`, `.github/security-insights.yml`, and `codemeta.json` (plus wrong Schema.org `@type`). | Reusing `_community._profile()` and emitting `"@type": "Organization"` when `/` appears in a handle fixes org-team repos with zero impact on personal handles (`S1`). |
| **Release environment reviewers & `access` sync** | Keep documented sensitive access (`OSPS-GV-01.01`) equal to enforced GitHub `release` environment reviewers (up to 6 per GitHub Docs). | `T16` updated `template/.github/settings.toml.jinja:101–108` to derive initial `reviewers` and `prevent_self_review` from `maintainers` at Copier render time, and `repo/apply.jinja:676–695` audits live environment `protection_rules`. However, `repo:gen` (`repo/gen.jinja:236–240`) only splices labels (`# >>> template:repo-gen`) in `.github/settings.toml` and never updates or checks `[environments.release]` post-copy against `.config/community.toml`. | **Major (`G3`, partial via `T16`):** Adding or removing a `release` maintainer in `.config/community.toml` post-copy updates `MAINTAINERS.md` while silently leaving stale `release` approvers in `.github/settings.toml` (violating `GOVERNANCE.md:35` same-day removal). | Managing a named `# >>> template:release-reviewers` splice in `settings.toml` (which `selfhost.py` `REGION` already preserves) keeps post-copy enforcement and documentation identical and enforces GitHub's 6-reviewer limit (`D2.1: A`, `C1`). |
| **Multi-maintainer protected paths & peer review** | Defend against single-actor compromise/error (`CVE-2024-3094`, `colors.js`) by routing protected paths to admins/owners and enabling 2-person checks (`require_code_owner_review`, `required_approving_review_count >= 1`, `prevent_self_review`) once >= 2 maintainers exist. | `repo/gen.jinja:295–299` assigns all `# Protected paths` solely to `default` (`@{community.lead}`), even in `council` or multi-`admin` repos. `T16` enabled branch peer-review rules (`settings.toml.jinja:186–206`) when `governance_model == 'council'`, leaving `single`-model repos with `maintainers | length > 1` at `required_approving_review_count = 0`. | **Major (`G4`, partial via `T16`):** Multi-maintainer `single`-model repos still lack branch peer-review enforcement, and `council` / multi-`admin` repos lack `admin` co-ownership on `# Protected paths`. | Solo-maintainer defaults (`0` / `false`) prevent self-lockout; activating peer-review rules at `maintainers | length > 1` or `council` (`D2.2: A`, `C2`) and routing protected paths to `lead` + `admin`s (`D2.3: A`) protects teams without breaking solo repos. |
| **Contributor ladder, GitHub role alignment & succession** | Define clear vetting (`OSPS-GV-04.01`), realistic GitHub role permissions, inactivity/emeritus reinstatement (`nodejs/node`), and lead succession/model-transition paths. | `GOVERNANCE.md.jinja` states a **Reviewer**'s "approval counts toward merging", which on GitHub requires `Write`+ (not `Triage`); `GOVERNANCE.md.jinja` omits lead succession, `single`-to-`council` transition, and emeritus reinstatement (no `reviewers` list exists in `community.toml`). | **Minor (`G5`):** `GOVERNANCE.md` overstates `Triage` review power on GitHub and leaves succession/reinstatement undefined. | Clarifying `Write`+ approval scope vs. advisory `Triage` (`D3.1: A`) and adding short succession & 1-week emeritus-return clauses (`D3.2: A`) prevents ambiguity without adding boilerplate. |
| **Annual access, 2FA & Security Insights review** | Perform periodic access, 2FA (`OSPS-AC-01.01`), and policy reviews and update `header.last-reviewed` in `.github/security-insights.yml` (`v2.2.0`). | `maintenance.yml.jinja:176–209` (`T15`/`T19`) runs `policy-review` zero-checkout on `ubuntu-slim` (`cache-mode: none`, cron `19 9 2 1 *`) checking `.github/SECURITY.md`, `.github/AI_POLICY.md`, `GOVERNANCE.md`, and `MAINTAINERS.md`, and asking to bump `[security] reviewed` in `community.toml`. `_metadata.py.jinja:124` ignores `[security] reviewed` (`last-reviewed` sticks at initial date forever), and the issue still omits `OSPS-AC-01.01` 2FA/passkeys, `repo:apply --check`, and 6-month inactivity check. | **Minor (`G6`):** `last-reviewed` in `.github/security-insights.yml` stalls indefinitely, and the annual `ubuntu-slim` checklist skips the promised 2FA, `repo:apply --check`, and inactivity audits. | Keeping `policy-review` zero-checkout on `ubuntu-slim`, appending the missing checklist lines, and syncing `last-reviewed` from `[security] reviewed` closes the audit loop cleanly (`D3.3: A`, `C3`). |
| **Config & schema validation** | Validate governance enums, access keywords, block areas, and duplicate handles early (`copier` + `repo:gen`). | `extensions/names.py:269–295` checks only that `areas`/`access` are `list[str]`; `repo:gen` accepts typos like `access = ["release-typo"]`, unknown block names in `areas`, duplicate GitHub handles, `> 6` release reviewers, or invalid `governance` strings silently. | **Minor (`G7`):** Typos in `.config/community.toml` silently drop `CODEOWNERS` ownership or grant zero `release` access without warning. | Strict validation against `{admin, release, secrets}`, known blocks + `"all"`, unique handles, `<= 6` release reviewers, and `{"single", "council"}` catches mistakes at `copier` and `repo:gen` time (`S4`). |
| **Optional affiliation & `OSPS-GV-04.01` visibility** | CNCF `MAINTAINERS.md` and Security Insights `v2.2.0` (`Contact.affiliation`) record organizational affiliation to assess diversity; `OSPS-GV-04.01` (Level 3) covers formal vetting before sensitive access. | `community.toml` / `_community.py` has no `affiliation` field (`_metadata.py` omits `affiliation`). `T21` upgraded `security-baseline.md.jinja:13,52–61,101–103` to `OSPS v2026.08.28` with a `Level` column (`L1`/`L2`/`L3`), but `## Governance` still lists only `OSPS-GV-01`–`03` and omits `OSPS-GV-04.01` (`L3`) that `GOVERNANCE.md:26` already implements. | **Minor (`G8`):** Missing optional `affiliation` metadata and `OSPS-GV-04.01 | L3` row in `T21`'s `L1`–`L3` baseline table. | Keep `affiliation` optional/hidden unless populated (`D4.1: A`), and add `OSPS-GV-04.01 | L3` to `security-baseline.md.jinja` (`D4.2: B`, `C4`). |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

In the ideal target state, `.config/community.toml` acts as the single validated control plane from which `mise run repo:gen` deterministically derives human governance prose, maintainer rosters, `CODEOWNERS`, release environment approvers, and machine-readable security metadata, while GitHub rulesets and lightweight annual `ubuntu-slim` attestation close the enforcement loop without breaking single-maintainer ergonomics.

- **Proportional, config-driven governance (`G1`, `D1.1`):** Governance scales cleanly from a single lead to a voting maintainer council (`single` to `council` per [Open Source Guides](https://opensource.guide/leadership-and-governance/) and the [CNCF Project Template](https://github.com/cncf/project-template)) from one canonical switch in `.config/community.toml` that drives a managed region in `GOVERNANCE.md`.
- **One validated inventory feeding every downstream artifact (`G3`, `G7`, `D2.1`, `S4`):** Like [`rust-lang/team`](https://github.com/rust-lang/team), a strictly validated maintainer roster is the sole source of truth for `MAINTAINERS.md` ([`OSPS-GV-01.01`](https://baseline.openssf.org/)), `.github/CODEOWNERS`, `[environments.release]` in `.github/settings.toml` (capped at GitHub's [6-reviewer limit](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments)), [OpenSSF Security Insights `v2.2.0`](https://github.com/ossf/security-insights/releases), `codemeta.json`, and `publiccode.yml`.
- **First-class `@user` and `@org/team` identity resolution (`G2`, `S1`):** Organization-owned repositories naming `org/team` resolve to valid GitHub team URLs across `SECURITY.md`, `.github/security-insights.yml`, and [CodeMeta `3.0`](https://codemeta.github.io/terms/) (`"@type": "Organization"`), matching [GitHub `CODEOWNERS`](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners) syntax.
- **Two-person protection triggered automatically at `>= 2` maintainers (`G4`, `D2.2`, `D2.3`, `S2`):** Solo repositories keep `0` required reviews and `prevent_self_review = false` to avoid self-deadlock, while multi-maintainer repositories route protected paths to `lead` plus `admin` maintainers and enable `required_approving_review_count = 1`, [`require_code_owner_review = true`](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets), and `prevent_self_review = true` to mitigate single-actor compromise ([`CVE-2024-3094`](https://www.openwall.com/lists/oss-security/2024/03/29/4)).
- **Platform-accurate contributor ladder, vetting, and continuity (`G5`, `D3.1`, `D3.2`):** `GOVERNANCE.md` aligns reviewer claims with [GitHub repository roles](https://docs.github.com/en/organizations/managing-user-access-to-your-organizations-repositories/managing-repository-roles/repository-roles-for-an-organization) (`Write`+ required for merge-counting approvals), cites both `ci-ok` and `pr | hygiene` (`T05`), codifies pre-escalation vetting (`OSPS-GV-04.01`), specifies lead succession/handoff vetting, and provides a 1-week lazy-consensus emeritus return path ([`nodejs/node`](https://github.com/nodejs/node/blob/main/GOVERNANCE.md), [CHAOSS Contributor Absence Factor](https://chaoss.community/)).
- **Lightweight `ubuntu-slim` annual attestation, `OSPS-GV-04.01` `L3` visibility, and optional affiliation (`G6`, `G8`, `D3.3`, `D4.1`, `D4.2`):** The zero-checkout `ubuntu-slim` `policy-review` job audits `AI_POLICY.md`, 2FA/passkeys (`OSPS-AC-01.01`), 6-month inactivity, and `repo:apply --check` drift (`19 9 2 1 *`), advancing `header.last-reviewed` from `.config/community.toml`; `security-baseline.md` documents `OSPS-GV-04.01` (`L3`) in `T21`'s table; and optional `affiliation` stays invisible unless populated.

#### 2. Directory & File Structure: Current vs. Ideal

```text
Current Repo Setup (T24 Scope, Live 2026-11-29 after T01-T21)
├── copier.yml                                      # asks governance_model, maintainers (name/github/areas/access)
├── extensions/names.py                             # handle_error, maintainers_error (no access/dup checks)
├── template/
│   ├── .config/community.toml.jinja                # governance (unused by repo:gen), [security] reviewed, [[maintainers]]
│   ├── GOVERNANCE.md.jinja                         # static single/council prose; ci-ok only; Triage/Review claim; no succession/return
│   ├── MAINTAINERS.md.jinja                        # <!-- >>> template:maintainers/emeritus --> regions
│   ├── .github/
│   │   ├── SECURITY.md.jinja                       # <!-- >>> template:owner --> region
│   │   ├── settings.toml.jinja                     # SELF_HOSTED; T16 release reviewers + council gates; single >=2 stays 0
│   │   └── workflows/maintenance.yml.jinja         # ubuntu-slim 19 9 2 1 *; T19 AI_POLICY item; skips 2FA, 6mo, apply --check
│   ├── .config/mise/tasks/repo/
│   │   ├── gen.jinja                               # strict # >>> template:repo-gen; CODEOWNERS protected=lead; no release splice
│   │   ├── _community.py.jinja                     # ignores governance; owner() skips _profile()
│   │   ├── _metadata.py.jinja                      # hardcodes github.com/<handle> + Person; ignores [security] reviewed
│   │   └── apply.jinja                             # checks environment protection_rules + CODEOWNERS errors + settings drift
│   └── {% if 'docs' in enabled_blocks %}docs{% endif %}/project/
│       ├── governance.md.jinja                     # include_root("GOVERNANCE.md")
│       ├── maintainers.md.jinja                    # include_root("MAINTAINERS.md")
│       └── security-baseline.md.jinja              # ALWAYS_MANAGED; T21 OSPS v2026.08.28 L1-L3 table (omits GV-04.01 L3)
├── defaults/                                       # org .github defaults (no GOVERNANCE/MAINTAINERS — intentionally omitted)
└── tests/{unit/test_names.py,integration/test_{github_files,render_structure,root_files}.py}

Ideal Target Setup (T24 Scope, Aligned with T01-T23 + Simplified CI/CD)
├── copier.yml                                      # [keep] questions intact (+ optional affiliation documented in YAML help)
├── extensions/names.py                             # [change - G7, S4] validate access keys, non-empty areas, unique handles
├── template/
│   ├── .config/community.toml.jinja                # [change - G6, G8, D3.3, D4.1] document optional affiliation; reviewed year or YYYY-MM-DD
│   ├── GOVERNANCE.md.jinja                         # [change - G1, G5, D1.1, D3.1, D3.2] <!-- >>> template:model -->; ci-ok + pr | hygiene; Write+ note; succession; return
│   ├── MAINTAINERS.md.jinja                        # [keep] regions (+ conditional Affiliation column when populated - G8, D4.1)
│   ├── .github/
│   │   ├── SECURITY.md.jinja                       # [keep] <!-- >>> template:owner --> (receives _profile() URL fix via _community.py - G2, S1)
│   │   ├── settings.toml.jinja                     # [change - G3, G4, D2.1, D2.2, C1, C2] release-reviewers splice; >=2 maintainer review gates
│   │   └── workflows/maintenance.yml.jinja         # [change - G6, D3.3, C3] keep ubuntu-slim 19 9 2 1 *; keep AI_POLICY; + 2FA, 6mo, apply --check, SI date
│   ├── .config/mise/tasks/repo/
│   │   ├── gen.jinja                               # [change - G3, G4, G7] protected paths -> lead+admins; sync settings.toml release splice (<=6)
│   │   ├── _community.py.jinja                     # [change - G1, G2, G7, G8] render GOVERNANCE model, validate enums/keys, _profile() in owner()
│   │   ├── _metadata.py.jinja                      # [change - G2, G6, G8] _profile() + Organization in codemeta/SI; sync last-reviewed; emit affiliation
│   │   └── apply.jinja                             # [keep] already enforces rulesets + <=6 environment reviewers + CODEOWNERS checks
│   └── {% if 'docs' in enabled_blocks %}docs{% endif %}/project/
│       ├── governance.md.jinja                     # [keep] include_root("GOVERNANCE.md") propagates model & prose edits
│       ├── maintainers.md.jinja                    # [keep] include_root("MAINTAINERS.md")
│       └── security-baseline.md.jinja              # [change - G8, D4.2:B, C4] add OSPS-GV-04.01 | L3 row in T21's L1-L3 table
├── defaults/                                       # [keep - S3] org defaults leave per-repo GOVERNANCE/MAINTAINERS out
├── docs/concepts/                                  # [change - D4.2:B, C4] Stage D essay + minor sync across 5 sibling T03/T05/T15/T16/T21 docs
└── tests/{unit/test_names.py,integration/test_{github_files,render_structure,root_files}.py}  # [change - G1..G8]
```

*(Variant note: `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/*` renders only when the `docs` block is active, which excludes `minimal`; `[[maintainers]]` `areas` accept block names from `.config/blocks.toml`, expanding from `core`/`docs` in `general`/`python` to `rust`/`cli`/`node`/`web`/`api`/`db` in `polyglot`.)*

#### 3. Architecture & Execution Flows: Current vs. Ideal

**Flow A — Governance & Maintainer Derivation (`community.toml` to Docs, `CODEOWNERS`, Settings, and Metadata)**

Current (As-Is):

```mermaid
flowchart LR
    copier["copier copy answers"] --> govStatic["GOVERNANCE.md static prose"]
    copier --> settingsStatic["settings.toml static single reviewer and zero review gates"]
    comm["community.toml"] --> gen["repo:gen"]
    gen --> maint["MAINTAINERS.md"]
    gen --> co["CODEOWNERS lead only on protected paths"]
    gen --> sec["SECURITY.md broken org-team URL"]
    gen --> meta["security-insights.yml and codemeta.json"]
    settingsStatic --> apply["repo:apply"]
```

Ideal (Target):

```mermaid
flowchart LR
    comm["community.toml"] --> validate["Validate enums keys areas unique handles"]
    validate --> gen["repo:gen"]
    gen --> gov["GOVERNANCE.md managed model region"]
    gen --> maint["MAINTAINERS.md with optional affiliation"]
    gen --> co["CODEOWNERS lead plus admins on protected paths"]
    gen --> settings["settings.toml release reviewers and team gates"]
    gen --> sec["SECURITY.md via profile helper"]
    gen --> meta["security-insights.yml and codemeta.json synced"]
    settings --> apply["repo:apply enforces rulesets and environments"]
```

**Flow B — Annual Policy, Access & Inactivity Review Loop (`maintenance.yml` to Attestation to GitHub)**

Current (As-Is):

```mermaid
flowchart LR
    cron["Yearly policy-review cron"] --> issue["Issue omits 2FA inactivity and apply check"]
    issue --> edit["Maintainer bumps community.toml reviewed year"]
    edit --> gen["repo:gen updates SECURITY.md only"]
    gen --> stale["security-insights last-reviewed and GitHub reviewers stay stale"]
```

Ideal (Target):

```mermaid
flowchart LR
    cron["Yearly policy-review cron"] --> issue["Issue checks 2FA inactivity apply drift and dates"]
    issue --> edit["Maintainer updates community.toml roster and reviewed date"]
    edit --> gen["repo:gen syncs GOVERNANCE MAINTAINERS CODEOWNERS settings and security-insights"]
    gen --> apply["repo:apply verifies GitHub environments and rulesets"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Ideal Action | Gap / Decision |
| :--- | :--- | :--- | :--- | :--- |
| `copier.yml` (`141–146, 365–385`) | `Generator-only` (`copier.yml`) | Flow A: seeds `.config/community.toml`, `GOVERNANCE.md`, `.github/settings.toml` | Keep questions; document optional `affiliation` in help text (`D4.1: A`) | `G8`, `D4.1` |
| `extensions/names.py` (`77–85, 253–296`) | `Generator-only` (`extensions/names.py`) | Flow A: `copier` question validation (`maintainers_error`, `handle_error`) | Validate `access` keys, non-empty `areas`, unique handles; enforced by `test_names.py` | `G7`, `S4` |
| `.config/community.toml` | `Project-owned` (seeded by `template/.config/community.toml.jinja`, `selfhost.py:94`) | Flow A & B: canonical source for `governance`, `[security] reviewed`, `[[maintainers]]`, `[[emeritus]]` | Document optional `affiliation` and ISO `reviewed` date; consumed by `repo:gen` | `G1`, `G6`, `G8`, `D3.3`, `D4.1` |
| `GOVERNANCE.md` | `Template-managed` (`template/GOVERNANCE.md.jinja` -> `mise run self`) | Flow A & B: decision model (`<!-- >>> template:model -->`), ladder, vetting, succession, emeritus return; included at `docs/project/governance.md` | Add managed model region; cite `ci-ok` + `pr \| hygiene`; clarify `Write`+ approvals; add succession & emeritus return; checked by `self --check` & `gen --check` | `G1`, `G5`, `D1.1`, `D1.2`, `D3.1`, `D3.2` |
| `MAINTAINERS.md` | `Template-managed` shell (`template/MAINTAINERS.md.jinja`) + `Derived` regions (`repo:gen`) | Flow A & B: `OSPS-GV-01.01` table of sensitive access (`admin`, `release`, `secrets`) + emeritus list; included at `docs/project/maintainers.md` | Add conditional `Affiliation` column when any maintainer sets `affiliation`; checked by `gen --check` & `test_github_files.py` | `G8`, `D1.2`, `D4.1` |
| `.github/SECURITY.md` | `Template-managed` shell + `Derived` regions (`repo:gen`) | Flow A & B: `<!-- >>> template:owner -->` links lead & annual review year | Fix `owner()` via `_profile()`; keep `.github/` placement (`T01`) | `G2`, `S1` |
| `.config/mise/tasks/repo/_community.py` | `Template-managed` (`template/.config/mise/tasks/repo/_community.py.jinja`) | Flow A & B: `repo:gen` & `gen --check` community renderer (stdlib-only) | Validate enums/keys/handles; render `GOVERNANCE.md` region; expose `release_reviewers()`; fix `owner()` | `G1`, `G2`, `G3`, `G7`, `G8`, `S1`, `S4` |
| `.config/mise/tasks/repo/_metadata.py` | `Template-managed` (`template/.config/mise/tasks/repo/_metadata.py.jinja`) | Flow A & B: generates `.github/security-insights.yml`, `codemeta.json`, `publiccode.yml` | Use `_profile()` & `Organization` for `org/team`; sync `last-reviewed`; emit `affiliation` (disjoint from `T22`/`T23` `notice`/`lock_components`) | `G2`, `G6`, `G8`, `S1`, `D3.3`, `D4.1` |
| `.config/mise/tasks/repo/gen` | `Template-managed` (`template/.config/mise/tasks/repo/gen.jinja`) | Flow A & B: `mise run repo:gen` / `gen --check` orchestrator | Route protected paths to `lead` + `admin`s; sync `[environments.release]` splice (`<= 6`, warn if absent) | `G3`, `G4`, `G7`, `D2.1`, `D2.3`, `C1` |
| `.config/mise/tasks/repo/apply` | `Template-managed` (`template/.config/mise/tasks/repo/apply.jinja`) | Flow A & B: `mise run repo:apply` / `--check` against GitHub API | Keep as-is; already enforces teams, `<= 6` reviewers, `prevent_self_review`, `CODEOWNERS` errors, and rulesets | `G3`, `G4`, `S2` |
| `.github/CODEOWNERS` | `Derived` (`repo:gen` from `.config/blocks.toml`, `.config/agents.toml`, `.config/community.toml`) | Flow A: PR review routing for blocks & protected paths | Expand `# Protected paths` from `lead` only to `lead` + `admin` maintainers; checked by `gen --check` | `G4`, `D2.3` |
| `.github/settings.toml` | `Template-managed` (`SELF_HOSTED` overlay `selfhost.py:312`) + `Derived` splices | Flow A & B: GitHub environments, reviewers, and `main`/`release-*` rulesets | Add `# >>> template:release-reviewers` splice (preserved by `selfhost.py` `REGION`); scale multi-maintainer gates at `>= 2` | `G3`, `G4`, `D2.1`, `D2.2`, `C1`, `C2` |
| `.github/security-insights.yml`, `codemeta.json`, `publiccode.yml` | `Derived` (`repo:gen` -> `_metadata.py`) | Flow A & B: machine-readable `OSPS` / `Security Insights 2.2.0` / `CodeMeta 3.0` metadata | Receive `org/team` URL & `@type` fixes, synced `last-reviewed`, and optional `affiliation` | `G2`, `G6`, `G8`, `S1`, `D3.3`, `D4.1` |
| `.github/workflows/maintenance.yml` | `Template-managed` (`template/.github/workflows/maintenance.yml.jinja`) | Flow B: annual `19 9 2 1 *` `policy-review` cron (`ubuntu-slim`, `cache-mode: none`) & `workflow_dispatch` | Keep `ubuntu-slim` + `AI_POLICY.md`; append 2FA (`OSPS-AC-01.01`), 6-month inactivity, `repo:apply --check`, and `security-insights.yml` items | `G6`, `D3.3`, `C3` |
| `docs/project/{governance,maintainers,security-baseline}.md` | `ALWAYS_MANAGED` / `Template-managed` (`docs` block) | Flow A: Zensical docs site (`include_root` & `T21` OSPS v2026.08.28 L1–L3 table) | Keep `governance.md`/`maintainers.md`; add `OSPS-GV-04.01 | L3` row to `## Governance` (`D4.2: B`, `C4`) | `G8`, `D4.2: B`, `C4` |
| `defaults/*` | `Generator-only` (`defaults/*.jinja`) | Org `.github` repository defaults (`mise run defaults`) | Keep as-is (`GOVERNANCE.md`/`MAINTAINERS.md` are per-repo, not org defaults) | `S3` |
| `docs/concepts/*` *(5 completed sibling docs + Stage D doc)* | `Project-owned` docs (`docs/concepts/`) | Architecture, workflow, contributor & security concept essays | Author Stage D general-approach overview (`C5`); apply minor consistency sync to `T03`, `T05`, `T15`, `T16`, `T21` docs (`C4`) | `C4`, `C5` |
| `tests/` & `tests/snapshots/` | `Generator-only` (`tests/{unit,integration}/`, `tests/snapshots/*`) | Enforces `mise run check`, `self --check`, `test-int`, `snapshots` | Add unit/integration assertions for `G1`–`G8` and refresh all 4 snapshots | `G1`–`G8` |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Quick wins / low-risk alignments:** `G2` (`_profile()` and Schema.org `@type` fix for `org/team`), `G5` (`GOVERNANCE.md` `Write`+ review accuracy, `ci-ok` + `pr | hygiene` alignment, succession, and emeritus return prose), `G7` (`access`/`areas`/duplicate validation in `names.py` and `_community.py`), and `G8` (optional `affiliation` hidden unless set, plus `OSPS-GV-04.01 | L3` in `T21`'s `L1`–`L3` table) have zero breaking impact on existing solo-maintainer showcases.
- **Structural / template changes:** `G1` (`GOVERNANCE.md` `<!-- >>> template:model -->` region), `G3` (`settings.toml` `# >>> template:release-reviewers` splice in `repo:gen` — preserved natively by `selfhost.py` `REGION`), `G4` (protected paths to `lead` + `admin`s and `>= 2` maintainer review/self-review scaling), and `G6` (`ubuntu-slim` `policy-review` checklist + `last-reviewed` sync) touch `[PROTECTED]` template sources and require propagating via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`, followed by `mise run check`, `mise run self --check`, and `mise run test-int`.
- **Backwards compatibility & migration impact:** Existing downstream repos keep their `.github/settings.toml` and `.config/community.toml` content during `copier update` (`_splice()` in `gen.jinja:704–713` raises `ValueError` on missing `# >>> template:repo-gen`). The new named `# >>> template:release-reviewers` splice in `repo/gen.jinja` must degrade cleanly when absent in older `.github/settings.toml` files (warn rather than crash), and `_metadata.py` must accept both integer `[security] reviewed = 2026` and `"2026-01-15"` strings. No `copier.yml` `_migrations` script is required; document the optional `settings.toml` marker adoption in `CHANGELOG.md` under `Migrations`.
- **Cross-topic alignment (`T01`–`T23` completed / in progress) & simplified CI/CD:**
  - *Disjoint with in-progress `T22`/`T23`:* `T24` touches `security_insights()`/`_contacts()`/`codemeta()` in `_metadata.py.jinja:122–269,371–380` and `## Governance` in `security-baseline.md.jinja:52–60`; `T22`/`T23` touch `NOTICE`/`lock_components()` and `OSPS-QA-02.01`.
  - *Simplified zero-SaaS CI/CD fit:* `policy-review` stays zero-checkout on `ubuntu-slim` with `cache-mode: none`, off-`:00` schedule (`19 9 2 1 *`), and zero external SaaS/Actions dependencies (`C3`), while `GOVERNANCE.md` aligns with `pr-hygiene.yml` (`ci-ok` and `pr | hygiene`).
  - *Completed sibling concept docs needing targeted 1–2 line sync (`C4`):* `docs/concepts/workflows/github-settings-and-bots-app.md` (`:16,81,90,94,104`), `docs/concepts/files/contributing-and-pr-experience.md` (`:84`), `docs/concepts/architecture/generated-and-owned-files.md` (`:57,85,103`), `docs/concepts/workflows/scheduled-hygiene-and-security-workflows.md` (`:76`), and `docs/concepts/tooling/security-and-osps-baseline.md` (`:64`).
- **What we intentionally keep as-is:** Solo-maintainer repos keep `required_approving_review_count = 0` and `prevent_self_review = false` to prevent self-lockout; `repo:*` scripts remain stdlib-only so `repo:gen` and `repo:apply` run before `mise run setup`; live GitHub org team-membership provisioning stays out of `repo:apply` so personal GitHub user accounts work identically; and `defaults/` omits `GOVERNANCE.md` and `MAINTAINERS.md` because accountability is repository-specific.

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write the final `docs/concepts/` essay until Round 2 confirmations (`C1`–`C5`) are approved.
>
> **Interactive Decision Package:** Open [`.renders/decision-24-governance-and-maintainers.html`](../../.renders/decision-24-governance-and-maintainers.html) for Turn 1 pre-loaded selections (`D1.1`–`D4.2`), live Round 2 alignment cards (`C1`–`C5`), conflict detection, and one-click `DECISIONS: T24-R2` export.

### Turn 1 Locked Decisions (`D1.1`–`D4.2` + `S1`–`S4`, Submitted `2026-11-29`)

| ID | Topic | Submitted Choice | `2026-11-29` Live-Disk Alignment | Status |
| :--- | :--- | :--- | :--- | :--- |
| **S1–S4** | Settled Defaults (`SETTLED_OVERRIDES: none`) | `S1` (`org/team` `_profile()` + `Organization`), `S2` (solo `0`/`false`), `S3` (stdlib `repo:*` & per-repo `defaults/`), `S4` (`names.py` + `_community.py` checks) | Fully aligned with `T01`–`T23` | `Locked (Turn 1)` |
| **D1.1** | `L1` · Model Sync & Ownership | **A:** `Template-managed` `GOVERNANCE.md` + `<!-- >>> template:model -->` | Also updates `GOVERNANCE.md:14` `ci-ok` -> `ci-ok` & `pr \| hygiene` (`T05`) | `Locked (Turn 1)` |
| **D1.2** | `L1` · File Placement | **A:** Keep `GOVERNANCE.md` & `MAINTAINERS.md` at repo root | Confirmed on live disk (`T01`, root `DEVELOPING.md`) | `Locked (Turn 1)` |
| **D2.1** | `L2` · Release Reviewers Sync | **A:** Named `# >>> template:release-reviewers` splice (`<= 6`, warn if absent) | Confirmed `selfhost.py` `REGION` preserves named markers; confirm scope (`C1`) | `Locked (Turn 1)` |
| **D2.2** | `L2` · Branch Review Gates | **A:** Enable 2-person branch rules at `maintainers >= 2` OR `council` | Confirm Copier render-time vs. post-copy `repo:gen` splice (`C2`) | `Locked (Turn 1)` |
| **D2.3** | `L2` · Protected Paths Owners | **A:** Route `# Protected paths` in `CODEOWNERS` to `lead` + `admin`s | Clean; `repo:apply --check` already checks `/codeowners/errors` (`T16`) | `Locked (Turn 1)` |
| **D3.1** | `L3` · Contributor Ladder | **A:** Clarify `Write`+ approval requirement vs. advisory `Triage` | Clean; aligns with GitHub role model | `Locked (Turn 1)` |
| **D3.2** | `L3` · Continuity & Vetting | **A:** Add `## Succession`, public handoff vetting, and 1-wk emeritus return | Clean; pairs with `OSPS-GV-04.01` | `Locked (Turn 1)` |
| **D3.3** | `L3` · Annual Review & SI Sync | **A:** Annual cron + 2FA/6mo/`apply --check` checklist + year/ISO `last-reviewed` | Confirm keeping `ubuntu-slim` / zero-SaaS + preserving `T19` `AI_POLICY.md` item (`C3`) | `Locked (Turn 1)` |
| **D4.1** | `L4` · Maintainer `affiliation` | **A:** Optional `affiliation` in SI `2.2.0` + conditional `MAINTAINERS.md` column | Clean; zero clutter when unset | `Locked (Turn 1)` |
| **D4.2** | `L4` · OSPS Baseline Scope | **B:** Add `OSPS-GV-04.01 (Level 3)` row to `security-baseline.md` | **Upgraded fit!** `T21` added a `Level` (`L1`–`L3`) column to `v2026.08.28` `security-baseline.md` (`ALWAYS_MANAGED`) | `Locked (Turn 1)` |

### Round 2 Confirmation Points (`C1`–`C5` — Open for Sign-Off Before Stage C/D)

1. **`C1` (`D2.1: A` + `T16` — `[environments.release]` splice scope in `.github/settings.toml`):**
   - **Option A (`★ Recommended`):** Manage **both `reviewers` and `prevent_self_review`** inside `# >>> template:release-reviewers` (`prevent_self_review = true` whenever `governance == "council"` or `len(reviewers) >= 2`, `false` for solo `single`; warn cleanly if marker absent in older repos). *Why:* Keeps `prevent_self_review` accurate automatically when a second `release` maintainer is added or removed, matching `settings.toml.jinja:103–106`.
   - **Option B:** Manage **`reviewers` only** inside `# >>> template:release-reviewers` and leave `prevent_self_review` manual outside the marker.
2. **`C2` (`D2.2: A` + `T16` — Render-time vs. post-copy enforcement for `>= 2` branch rulesets):**
   - **Option A (`★ Recommended`):** Apply `maintainers | length > 1 or governance_model == 'council'` at **Copier render time** in `template/.github/settings.toml.jinja` (matching `T16` and keeping `[rulesets.*]` human-editable without adding a 3rd splice region; `GOVERNANCE.md` + `policy-review` remind growing teams to review branch rules).
   - **Option B:** Also splice `[rulesets.{main,release-branches}.pull_request]` post-copy via `repo:gen` (prevents manual ruleset overrides inside that block).
3. **`C3` (`D3.3: A` + `T15`/`T19`/simplified CI — Lightweight `ubuntu-slim` `policy-review` & `GOVERNANCE.md` `pr | hygiene` sync):**
   - **Option A (`★ Recommended`):** Keep `policy-review` zero-checkout / zero-SaaS on `ubuntu-slim` (`cache-mode: none`, `permissions: { issues: write }`, off-`:00` cron `19 9 2 1 *`), preserve `T19`'s `.github/AI_POLICY.md` bullet, append 2FA (`OSPS-AC-01.01`), 6-month inactivity, `repo:apply --check`, and `security-insights.yml` `last-reviewed` items to the issue body, and update `GOVERNANCE.md` (`ci-ok` and `pr | hygiene`).
   - **Option B:** Convert `policy-review` into a checkout / live-API audit job (adds token/complexity contrary to the simplified CI/CD goal).
4. **`C4` (`D4.2: B` + `T03`/`T05`/`T15`/`T16`/`T21` — Sibling concept doc alignment + `OSPS-GV-04.01 | L3`):**
   - **Option A (`★ Recommended`):** Add `OSPS-GV-04.01 | L3` to `security-baseline.md.jinja` (`ALWAYS_MANAGED`, matching `T21`'s `v2026.08.28` `Level` column) **and** apply targeted 1–2 line consistency updates across the 5 completed sibling concept docs (`github-settings-and-bots-app.md`, `contributing-and-pr-experience.md`, `generated-and-owned-files.md`, `scheduled-hygiene-and-security-workflows.md`, `security-and-osps-baseline.md`) so zero cross-doc drift exists.
   - **Option B:** Update `security-baseline.md.jinja` and `T24` artifacts only; defer sibling concept doc updates.
5. **`C5` (Stage D General-Approach Framing & Explicit `[PROTECTED]` Path Sign-Off):**
   - **Option A (`★ Recommended`):** Approve the **newcomer-first, general-approach outline** for `docs/concepts/files/governance-and-maintainers.md` (teaching scaling models, role separation, two-person controls, takeover defenses, annual attestation, external adaptation without Copier, and internal extension without over-indexing on repo-specific gap-analysis IDs) **and** explicitly authorize Stage C edits to `[PROTECTED]` template/config/workflow paths plus `mise run self` / `mise run gen` / `mise run snapshots` propagation (staging a patch only if any local guard hook restricts writes).
   - **Option B:** Authorize `[PROTECTED]` Stage C edits only; review the Stage D concept doc outline separately before writing it.

### Disposition per Gap

| Gap | Proposed Path Forward | Disposition | Rationale |
| :--- | :--- | :--- | :--- |
| **G1** *(Flow A · `D1.1: A`)* | Add a `<!-- >>> template:model -->` managed region to `template/GOVERNANCE.md.jinja` (`Template-managed`) rendered by `template/.config/mise/tasks/repo/_community.py.jinja` from `[.config/community.toml] governance` (`"single"` \| `"council"`), driving both `## Model` and approval rules across `GOVERNANCE.md` (and `docs/project/governance.md`), and update `ci-ok` -> `ci-ok` and `pr \| hygiene`. | `Locked (Turn 1 D1.1: A)` | Eliminates dead config in `.config/community.toml`, lets repos switch `single` to `council` via `community.toml` + `mise run repo:gen`, and enforces sync via `repo:gen --check`. |
| **G2** *(Flow A · `S1`)* | Route `.github/SECURITY.md` `owner()` (`_community.py.jinja:351`) and `.github/security-insights.yml` `_contacts()` (`_metadata.py.jinja:259`) through `_community._profile()`, and in `codemeta()` (`_metadata.py.jinja:371–380`) emit `"@type": "Organization"` with `_profile()` `@id` when `/` is in `person['github']`. | `Locked (Turn 1 S1)` | Fixes 404 GitHub URLs and invalid Schema.org types whenever an organization uses `org/team` as maintainer; zero snapshot churn on personal-handle renders. |
| **G3** *(Flow A & B · `D2.1: A`)* | Have `template/.config/mise/tasks/repo/gen.jinja` manage `[environments.release]` in `.github/settings.toml` (`SELF_HOSTED` + named `# >>> template:release-reviewers` splice, graceful if absent, preserved by `selfhost.py` `REGION`) from `.config/community.toml` `[[maintainers]]` holding `"release"` in `access` (falling back to `lead`, capping at GitHub's 6-reviewer limit). | `Locked (D2.1: A; confirm C1)` | Closes the post-copy sync gap left after `T16`'s initial render update, enforcing `GOVERNANCE.md:35`'s same-day access revocation promise (confirm `C1` for `prevent_self_review` scope). |
| **G4** *(Flow A · `D2.2: A`, `D2.3: A`)* | In `template/.config/mise/tasks/repo/gen.jinja:295–299`, assign `# Protected paths` in `.github/CODEOWNERS` (`Derived`) to `lead` plus all `"admin"` maintainers. In `template/.github/settings.toml.jinja:186–206`, extend `T16`'s `council` peer-review rules to activate whenever `maintainers | length > 1` OR `governance_model == 'council'` (keeping `0`/`false` for solo repos). | `Locked (D2.2/D2.3: A; confirm C2)` | Enforces the two-person rule (`GOVERNANCE.md:14`, `.github/SECURITY.md:104`) across all multi-maintainer repos while keeping solo-maintainer workflows deadlock-free (confirm `C2` render-time vs. post-copy splice). |
| **G5** *(Flow A · `D3.1: A`, `D3.2: A`)* | Update `template/GOVERNANCE.md.jinja` (`Template-managed`): (1) clarify in `## Contributor Ladder` that a **Reviewer**'s approval counts once granted `Write`+ repository access (noting `Triage` reviews are advisory), (2) add a `## Succession` / lead-handoff vetting clause (`CVE-2024-3094` / `event-stream` defense), and (3) add a lightweight 1-week lazy-consensus emeritus reinstatement path. | `Locked (Turn 1 D3.1/D3.2: A)` | Aligns documented privileges with GitHub's actual permission model (`Write`+ required for approvals) and closes continuity/takeover gaps in `GOVERNANCE.md`. |
| **G6** *(Flow B · `D3.3: A`)* | Update `template/.github/workflows/maintenance.yml.jinja` (`ubuntu-slim`, `cache-mode: none`, `19 9 2 1 *`) `policy-review` checklist — keeping `T19`'s `AI_POLICY.md` item — to audit 2FA/passkeys (`OSPS-AC-01.01`), 6-month inactivity, `mise run repo:apply --check`, and `security-insights.yml`; update `template/.config/mise/tasks/repo/_metadata.py.jinja` to derive `header.last-reviewed` from `[.config/community.toml] [security] reviewed` (year or `YYYY-MM-DD`). | `Locked (D3.3: A; confirm C3)` | Ensures `.github/security-insights.yml` `last-reviewed` advances on annual review and keeps `policy-review` lightweight on `ubuntu-slim` with zero extra SaaS/checkout complexity (`C3`). |
| **G7** *(Flow A · `S4`)* | Validate `maintainers` `access` values (`{"admin", "release", "secrets"}`), unique `github` handles, non-empty `areas`, and valid `governance` (`"single"` \| `"council"`) in `extensions/names.py` (`maintainers_error`) and `template/.config/mise/tasks/repo/_community.py.jinja` (failing loudly on invalid keys or `> 6` release reviewers). | `Locked (Turn 1 S4)` | Prevents silent `CODEOWNERS` omissions and misconfigured release approvers from typos in `copier` answers or `.config/community.toml`. |
| **G8** *(Flow A & B · `D4.1: A`, `D4.2: B`)* | Support optional `affiliation` in `template/.config/community.toml.jinja` (`[[maintainers]]`), emitted to `.github/security-insights.yml` (`Contact.affiliation`) and shown as an `Affiliation` column in `MAINTAINERS.md` only when populated (`D4.1: A`); add `\| OSPS-GV-04.01 Collaborator permission vetting \| L3 \| ... \|` to `template/.../security-baseline.md.jinja` `## Governance` (`D4.2: B`). | `Locked (D4.1: A, D4.2: B; confirm C4)` | Captures optional affiliation with zero solo-repo clutter and surfaces `OSPS-GV-04.01` (`L3`) cleanly in `T21`'s `v2026.08.28` `L1`–`L3` baseline table. |

### Planned Stage C System Changes *(Protected Paths Marked Explicitly)*

All template/config/task paths below that map to self-hosted protected paths in `AGENTS.md` are marked **`[PROTECTED]`** and require explicit Round 2 sign-off (`C5`) before Stage C runs:

- [ ] `template/.config/community.toml.jinja` **`[PROTECTED]`** *(Seed-once / `Project-owned`)* — document optional `affiliation` on `[[maintainers]]` and ISO `YYYY-MM-DD` / year format for `[security] reviewed` (`G6`, `G8`, `D3.3`, `D4.1`).
- [ ] `template/GOVERNANCE.md.jinja` **`[PROTECTED]`** *(`Template-managed`)* — add `<!-- >>> template:model -->` managed region (`G1`, `D1.1`), cite `ci-ok` + `pr \| hygiene` (`T05`), clarify `Write`+ approval scope (`D3.1`), add lead succession/handoff vetting, and add emeritus reinstatement (`G5`, `D3.2`).
- [ ] `template/.config/mise/tasks/repo/_community.py.jinja` **`[PROTECTED]`** *(`Template-managed`)* — validate `governance`, `access`, `areas`, and duplicate handles (`G7`, `S4`), render `GOVERNANCE.md` managed model region (`G1`, `D1.1`), route `owner()` via `_profile()` (`G2`, `S1`), and expose `release_reviewers()` + optional `affiliation` (`G3`, `G8`, `D2.1`, `D4.1`).
- [ ] `template/.config/mise/tasks/repo/_metadata.py.jinja` **`[PROTECTED]`** *(`Template-managed`)* — route `_contacts()` and `codemeta()` through `_community._profile()` with conditional `Person`/`Organization` (`G2`, `S1`), sync `header.last-reviewed` from `[security] reviewed` (`G6`, `D3.3`), and emit `Contact.affiliation` when set (`G8`, `D4.1`; disjoint from `T22`/`T23` `notice`/`lock_components`).
- [ ] `template/.config/mise/tasks/repo/gen.jinja` **`[PROTECTED]`** *(`Template-managed`)* — assign `# Protected paths` in `.github/CODEOWNERS` to `lead` + `admin` maintainers (`G4`, `D2.3`), splice `[environments.release]` in `.github/settings.toml` (`G3`, `D2.1`, `C1`), and fail on `> 6` release reviewers (`G7`, `S4`).
- [ ] `template/.github/settings.toml.jinja` **`[PROTECTED]`** *(`SELF_HOSTED` + `Derived` splices)* — add `# >>> template:release-reviewers` splice (`G3`, `D2.1`, `C1`) and scale `prevent_self_review`, `required_approving_review_count`, and `require_code_owner_review` when `maintainers | length > 1` OR `governance_model == 'council'` (`G4`, `D2.2`, `C2`).
- [ ] `template/.github/workflows/maintenance.yml.jinja` **`[PROTECTED]`** *(`Template-managed`)* — keep `ubuntu-slim` (`cache-mode: none`, `19 9 2 1 *`) and `T19`'s `AI_POLICY.md` item, and add 2FA (`OSPS-AC-01.01`), 6-month inactivity, `mise run repo:apply --check`, and `security-insights.yml` date verification to `policy-review` (`G6`, `D3.3`, `C3`).
- [ ] `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/security-baseline.md.jinja` *(`ALWAYS_MANAGED`)* — add `\| OSPS-GV-04.01 Collaborator permission vetting \| L3 \| ... \|` row to `## Governance` (`G8`, `D4.2: B`, `C4`; disjoint from `T23` `OSPS-QA-02.01`).
- [ ] `extensions/names.py` *(`Generator-only`)* — tighten `maintainers_error()` for valid `access` keys, non-empty `areas`, and duplicate `github` handles (`G7`, `S4`).
- [ ] `CHANGELOG.md` *(`Project-owned`)* — document the optional `# >>> template:release-reviewers` marker in `.github/settings.toml` under `Migrations` (`G3`, `D2.1`).
- [ ] Completed sibling concept docs *(when `C4: A` approved)* — apply targeted 1–2 line sync edits in `docs/concepts/workflows/github-settings-and-bots-app.md`, `docs/concepts/files/contributing-and-pr-experience.md`, `docs/concepts/architecture/generated-and-owned-files.md`, `docs/concepts/workflows/scheduled-hygiene-and-security-workflows.md`, and `docs/concepts/tooling/security-and-osps-baseline.md`.
- [ ] `tests/unit/test_names.py`, `tests/integration/test_github_files.py`, `tests/integration/test_render_structure.py`, `tests/integration/test_root_files.py` *(`Generator-only`)* — add coverage for `G1`–`G8` across Flows A & B.
- [ ] Propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots` and pass `mise run check`, `mise run self --check`, and `mise run test-int`.

### Sign-Off Record

- **Decision Status:** `Approved (DECISIONS: T24-R2)`
- **Approved By:** `Mark Kurtz`
- **Date:** `2026-11-29`
- **Notes:** Confirmed `C1`–`C5: A`, `D1.1`–`D4.1: A`, `D4.2: B`, `SETTLED_OVERRIDES: none`; Stage C & D aligned with `T01`–`T23` and simplified zero-SaaS CI/CD workflows. Maintainer applied all protected patches and synced the live tree with `mise run self && mise run snapshots && mise run check`.

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied (Live Tree):**
  - `extensions/names.py` and `copier.yml`: added `ACCESS_KEYS`, `MAX_RELEASE_REVIEWERS`, tighter `maintainers_error()` checks (`access`, `areas`, duplicates, `affiliation`, release approver cap `6`), and help text.
  - `template/.config/community.toml.jinja`, `template/GOVERNANCE.md.jinja`, `template/.github/settings.toml.jinja`, `template/.github/workflows/maintenance.yml.jinja`, `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/security-baseline.md.jinja`: converted `GOVERNANCE.md.jinja` to `<!-- >>> template:* -->` regions rendered from `.config/community.toml`, documented optional `affiliation` and ISO `reviewed`, updated `GOVERNANCE.md` prose (`ci-ok` and `pr | hygiene`, `Write`+, succession, reinstatement, `AI_POLICY.md` annual review), added `# >>> template:release-reviewers` markers and `maintainers | length > 1` branch review rulesets, updated `policy-review` checklist (`2FA`/`OSPS-AC-01.01`, 6-month inactivity, `repo:apply --check`, `security-insights.yml`), and added `OSPS-GV-04.01` (`L3`) to `security-baseline.md`.
  - `template/.config/mise/tasks/repo/{_community.py,_metadata.py,gen}.jinja` (applied to live tree and synced into `.config/mise/tasks/repo/`, `GOVERNANCE.md`, `.github/CODEOWNERS`, and all four snapshot sets via `mise run self && mise run snapshots`): renders `GOVERNANCE.md` regions, `admin_owners()`, `release_reviewers()`, `reviewed_date()`, `profile_url()`, validation, `header.last-reviewed` from `[security] reviewed`, and optional `affiliation`; migration note recorded in `CHANGELOG.md`; unit and integration tests added to `tests/unit/test_names.py`, `tests/integration/test_github_files.py`, and `tests/integration/test_root_files.py`.
- **Checks Run (Post-Apply Live Tree):**
  - `mise run self && mise run snapshots && mise run check`: passed (`59 files already formatted`, `147` Markdown files clean, `core:lint` `0` errors / `0` warnings, `core:links` `869 OK` / `0` errors, `python:lint` passed, `python:types` passed, `python:test-unit` `251 passed`).
  - `mise run self --check`: passed (`self-hosted files are current`).
  - Non-pairwise live integration suite: `1109 passed, 24 skipped` on `test_github_files.py` + `test_root_files.py` + `test_self_hosting.py` (`TestGithubDefaults`: `3 passed` under `mise exec --`).

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/files/governance-and-maintainers.md` *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile)*
- **Editorial Mandate *(Maintainer Directive `2026-11-29`)*:** Focus on the **general approach, architecture, and rationale** so a newcomer gets an immediate high-level overview they can apply elsewhere or expand internally — do **not** over-index on gap-analysis mechanics (`G1`–`G8`) or repo-specific churn.
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, `.config/vale/styles/config/vocabularies/Project/accept.txt`, targeted sync across 5 completed sibling concept docs (`C4`), and [PRD](../docs-deep-dives-prd.md) status
- **Verification Results (Post-Apply Live Tree):**
  - [x] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`)
  - [x] `mise run format --check && mise run check` (`59 files already formatted`, `core:lint` `0` errors / `0` warnings, `python:types`, `python:lint`, `python:test-unit` `251 passed`)
  - [x] `mise run docs:build && mise run docs:links && mise run docs:prose` (`11416 OK`, `0` link errors, `0` Vale errors across `70` files)
  - [x] `mise run self --check` (`self-hosted files are current`) and live non-pairwise integration tests (`1109 passed, 24 skipped` + `TestGithubDefaults` `3 passed`)
  - [x] Brief verification: `rumdl check`, `typos`, `reuse lint-file`, and `lychee --offline` all exited `0` (`0` errors)

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
