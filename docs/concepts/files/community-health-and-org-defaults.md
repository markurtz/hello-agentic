---
title: "Community Health Files and Organization Defaults"
description: "How layered community health policies, honest accessibility commitments, intentional Q&A routing, and <owner>/.github defaults scale cleanly across single repositories and multi-repo organizations."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Community Health Files and Organization Defaults

Most repositories treat community health files—their Code of Conduct, support routing, accessibility commitment, sponsorship, roadmap, and organization defaults—as static boilerplate copied once and forgotten. Months later, reporting addresses break, public issue trackers drown in support questions, organization default templates apply nonexistent labels, and repositories advertise accessibility or documentation surfaces they do not actually ship. Treating community health as a layered system with clear ownership boundaries solves both day-one friction and long-term maintenance:

- **Inherit safely, override specifically:** Account-wide `<owner>/.github` defaults give every repository baseline policies and intake forms out of the box, while repository-level files inside `.github/` override them cleanly when a project grows its own stack or governance.
- **Route help and reports without dead ends:** Intent-based support links, direct form queries, dormant pre-seeded Q&A discussion forms, and live `.config/community.toml` contact synchronization make sure contributors and barrier reporters always reach an active private or public channel.
- **Publish only claims backed by code and cadence:** Surface-scoped accessibility commitments, clean license isolation for third-party community texts, seed-once maturity files (`_skip_if_exists`), and a lightweight annual `ubuntu-slim` review keep documented promises true without adding SaaS dependencies.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Contributors learning how community spaces work, maintainers configuring support, conduct, or sponsorship channels, and platform teams designing organization-wide `<owner>/.github` repositories and templates.
> - **Core Surface:** `.github/CODE_OF_CONDUCT.md`, `.github/SUPPORT.md`, `.github/ACCESSIBILITY.md`, `.github/DISCUSSION_TEMPLATE/q-and-a.yml`, `.github/FUNDING.yml`, `.github/settings.toml`, optional `ROADMAP.md` and `ADOPTERS.md`, `.config/{community.toml,defaults.yml}`, `.github/workflows/maintenance.yml`, `defaults/`, and `src/hello_agentic/defaults.py`.
> - **Standards:** [Contributor Covenant `3.0`](https://www.contributor-covenant.org/version/3/0/code_of_conduct/), [W3C WCAG `2.2` Level AA](https://www.w3.org/TR/WCAG22/), [`NO_COLOR` Standard](https://no-color.org/), [OpenSSF OSPS Baseline `v2026.08.28`](https://github.com/ossf/security-baseline/blob/main/baseline/OSPS-DO.yaml), [OpenSSF Security Insights `v2.2.0`](https://github.com/ossf/security-insights/blob/v2.2.0/spec/schema.md), and [GitHub Community Health Defaults](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/creating-a-default-community-health-file).

## Why Community Boilerplate Breaks Over Time

Community documentation rarely fails loudly in CI; it decays silently until an external user or maintainer hits a broken workflow across four common failure modes:

- **Unreachable Code of Conduct channels and license conflicts:** Research across open-source projects ([Tourani et al., SANER 2017](https://api.crossref.org/works/10.1109/SANER.2017.7884606); [Li et al., ACM CSCW 2021](https://api.crossref.org/works/10.1145/3449093)) and the [Open Source Guides](https://opensource.guide/code-of-conduct/) show that adopting a Code of Conduct without working private reporting channels erodes trust rather than resolving conflict. Worse, copying [Contributor Covenant `3.0`](https://ethicalsource.dev/blog/contributor-covenant-3) (`CC-BY-SA-4.0`) under an `Apache-2.0` project banner without file-level license isolation triggers [REUSE 3.3](https://reuse.software/spec-3.3/) compliance failures.
- **Inaccurate accessibility statements and missing triage labels:** The [WebAIM Million 2026 report](https://webaim.org/projects/million/) measured WCAG 2 failures across `95.9%` of top home pages (`56.1` errors per page), reversing six years of gradual improvement while public-sector accessibility rules such as the [EU European Accessibility Act](https://eur-lex.europa.eu/eli/dir/2019/882/oj) and the [US DOJ ADA Title II Rule](https://www.ada.gov/resources/2024-03-08-web-rule/) raise downstream scrutiny. Repositories often copy generic `ACCESSIBILITY.md` files claiming CLI or UI checks they do not ship, omit target-vs-conformance clarity highlighted in GitHub's [first-class `ACCESSIBILITY.md` rollout](https://github.blog/open-source/maintainers/accessibility-statements-now-have-a-home-on-github/), or lack a dedicated `accessibility` issue label.
- **Noisy issue routing and dormant discussion tabs:** Leaving blank issues open or pointing users to generic `/new/choose` URLs pushes Q&A onto issue trackers—yet turning GitHub Discussions on unconditionally in every small repository leaves empty discussion boards, whereas leaving `discussion` events enabled in Actions Policies widens the external trigger surface unnecessarily.
- **Misconfigured `<owner>/.github` organization defaults:** Placing `FUNDING.yml` or `VULNERABILITY_REPORT.yml` at the root instead of `.github/` (a pitfall observed even in large ecosystems), relying on custom repository labels (`type:bug`) that destination repos lack, or forgetting that any single file inside a repository's `.github/ISSUE_TEMPLATE/` folder suppresses the entire default issue-form directory breaks inheritance silently across every non-template repository.

## Layered Community Health Architecture

To keep individual repositories accurate while giving an account's un-templated projects strong baseline policies, `markurtz/hello-agentic` separates per-repository health files from owner-wide `<owner>/.github` defaults and drives living metadata from one control plane:

```mermaid
flowchart LR
    cfg["community.toml Single Source"] --> gen["repo:gen Live Region and Metadata Sync"]
    tpl["Template Answers and Enabled Blocks"] --> repo["Repo .github Health and Maturity Files"]
    gen --> repo
    repo --> site["docs/project Mirrors via include_root"]
    cron["Yearly ubuntu-slim Policy Review"] --> cfg
    defCfg["defaults.yml Owner Config"] --> defCmd["hello-agentic defaults"]
    defCmd --> orgRepo["Owner .github Repo Public and Private Fallback"]
```

GitHub evaluates repository files ahead of `<owner>/.github` organization defaults (and publishes every file mirrored through `docs/.scripts/macros.py`'s `include_root()` macro straight onto the repository's documentation site with relative links rewritten automatically). Placing `CODE_OF_CONDUCT.md`, `SUPPORT.md`, and `ACCESSIBILITY.md` inside `.github/` keeps the root directory uncluttered while keeping `ROADMAP.md` and `ADOPTERS.md` at root when enabled.

### 1. Restorative Conduct Policies With Live Contact Wiring

Repositories ship Contributor Covenant `3.0` (`2025-07-28`) verbatim inside `.github/CODE_OF_CONDUCT.md`, pairing a restorative enforcement ladder with file-level `CC-BY-SA-4.0` SPDX metadata and `LICENSES/CC-BY-SA-4.0.txt` so upstream text stays intact and `reuse lint` stays clean inside `Apache-2.0` repositories.

- **Single-source reporting channel:** Wrapping the reporting sentence in `<!-- >>> hello-agentic:conduct -->` / `<!-- <<< hello-agentic:conduct -->` lets `.config/community.toml` (`[conduct] contact`) update `.github/CODE_OF_CONDUCT.md` deterministically on `mise run repo:gen` without duplicating text or risking drift.
- **Privacy-conscious fallback:** Rather than publishing a maintainer's personal address by default, `conduct_contact` recommends a shared project alias mailbox and falls back gracefully to asking reporters to contact any listed maintainer via their GitHub profile for a private channel—explicitly warning maintainers to keep at least one profile contact option visible when leaving `contact` empty.

### 2. Honest Accessibility Commitments and Low-Ceremony Triage

Following GitHub's native [accessibility page conventions](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/adding-an-accessibility-page-to-your-repository) and [W3C WAI accessibility statement guidance](https://www.w3.org/WAI/planning/statements/), `.github/ACCESSIBILITY.md` ships in every repository size while tailoring every claim strictly to the stack enabled in that repository:

| Enabled Stack Surface | Stated Commitments & Verification Signals | Surface Accuracy Rule |
| :--- | :--- | :--- |
| **Core repository** | Plain-labeled YAML forms, accessible Markdown structure, image alt text | Never claims a documentation site or CLI when neither block is enabled |
| **`docs` block** | Semantic headings, text alternatives, keyboard navigation, contrast-safe light/dark themes | Mirrors into `docs/project/accessibility.md` automatically via `include_root()` |
| **`cli` / `python` blocks** | Screen-reader-friendly plain-text output, [`NO_COLOR`](https://no-color.org/) support, zero color-only state | Mentions command-line output strictly when a CLI or Python block exists |
| **`web` / `desktop` blocks** | Keyboard access, focus visibility, form labels, platform accessibility APIs, `web-test-e2e` (Playwright, `axe`, Lighthouse) | Surfaces real automated browser/accessibility CI gates where active |

Every statement pairs a candid target-vs-conformance disclaimer (*"WCAG 2.2 level AA is our design target, not a third-party conformance certification"*, matching community starter patterns like [`accessibility-toolkit`](https://github.com/open-source-accessibility/accessibility-toolkit/blob/main/ACCESSIBILITY.md)), contributor and coding-agent expectations, a non-disclosure assurance so barrier reporters never have to share personal medical details, an `accessibility` label (`0075ca`) synced via `.github/settings.toml`, and an annual accuracy prompt inside `maintenance.yml`'s zero-checkout `ubuntu-slim` `policy-review` job.

### 3. Intentional Support Routing Across Issues and Discussions

Support routing coordinates four files—`.github/SUPPORT.md`, `.github/ISSUE_TEMPLATE/config.yml`, `.github/ISSUE_TEMPLATE/question.yml`, and `.github/DISCUSSION_TEMPLATE/q-and-a.yml`—so every project size directs questions cleanly without forcing premature community infrastructure:

- **Default Discussions-off posture with ready-to-use seeding:** New repositories start with `github_discussions = false` and provide `.github/ISSUE_TEMPLATE/question.yml` (`type:question`) so small or early tools avoid empty discussion tabs. At the same time, Copier always seeds a write-once `.github/DISCUSSION_TEMPLATE/q-and-a.yml` ([GitHub Discussion category form](https://docs.github.com/en/discussions/managing-discussions-for-your-community/creating-discussion-category-forms) syntax with `title` and structured `body` fields) inside `_skip_if_exists`, so maintainers enabling Discussions later get a structured Q&A form immediately without losing `discussion` / `discussion_comment` trigger blocks in `.github/settings.toml`.
- **Clean Q&A flip and direct form deep links:** Turning `github_discussions = true` omits `question.yml`, enables GitHub's `has_discussions` setting, adds a Discussions link in `ISSUE_TEMPLATE/config.yml`, updates `README.md` dynamically from `.github/settings.toml`, and switches `SUPPORT.md` to `/discussions/new?category=q-and-a`. Across all sizes, `SUPPORT.md` gates documentation links on whether a `docs` block exists (falling back to `README.md`), uses direct `?template=` URLs on each intake row, and points lifecycle questions straight to `SECURITY.md#supported-versions` (satisfies OpenSSF OSPS `OSPS-DO-04.01` and `OSPS-DO-05.01`).

### 4. Seed-Once Maturity Signals and `<owner>/.github` Org Defaults

Opt-in maturity files and multi-repo defaults follow the same principle: **stay absent or generic until earned, then hand ownership cleanly to the project.**

- **Maturity and sponsorship (`ROADMAP.md`, `ADOPTERS.md`, `.github/FUNDING.yml`):** `ROADMAP.md` (with a clear feature-request / governance proposal link for CNCF alignment) and `ADOPTERS.md` (with an optional `Contact` column) sit behind a single `roadmap` boolean and `_skip_if_exists` so template updates never overwrite downstream plans. Likewise, `.github/FUNDING.yml` sits in `_skip_if_exists` with project-owned SPDX headers once seeded from `funding`; maintainers can freely expand any of GitHub's [12 documented sponsorship platforms](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/displaying-a-sponsor-button-in-your-repository) (`github`, `open_collective`, `polar`, `thanks_dev`, `ko_fi`, `liberapay`, `patreon`, `buy_me_a_coffee`, `tidelift`, `issuehunt`, `community_bridge`, `custom`), and `mise run repo:gen` resolves all 12 into OpenSSF Security Insights `v2.2.0` (`project.funding`).
- **Owner-wide `<owner>/.github` defaults (`defaults/`):** Running `mise run defaults` renders a standalone `<owner>/.github` directory from `.config/defaults.yml` covering every **public or private** repository of that account that lacks its own copy: generic `CONTRIBUTING.md`, `SECURITY.md`, `SUPPORT.md`, `ACCESSIBILITY.md`, verbatim Contributor Covenant `3.0`, `.github/PULL_REQUEST_TEMPLATE.md` (with AI disclosure and DCO checkboxes), `.github/VULNERABILITY_REPORT.yml`, optional `.github/FUNDING.yml`, and starter `.github/ISSUE_TEMPLATE/` forms using GitHub's built-in `bug` and `enhancement` labels so un-templated repos auto-label reliably. Setting `is_org: true` additionally renders the [organization `profile/README.md`](https://docs.github.com/en/organizations/collaborating-with-groups-in-organizations/customizing-your-organizations-profile) and `.github/DISCUSSION_TEMPLATE/q-and-a.yml` while keeping personal `.github` renders clean.

## Trade-Offs and Scope Boundaries

| Design Choice | Adopted Approach | Rejected Alternative | Rationale and Trade-Off |
| :--- | :--- | :--- | :--- |
| **Code of Conduct adoption** | Full Contributor Covenant `3.0` text (`CC-BY-SA-4.0`) + `hello-agentic:conduct` sync | 3-line external org URL stub (e.g. `django/.github`) | Works offline and enforces per-repo accountability cleanly; organizations running a central Conduct Committee can swap in an org stub post-copy outside the region. |
| **Discussions lifecycle** | `github_discussions = false` default + always-seeded dormant `q-and-a.yml` | Always enabling Discussions or omitting form templates until enabled | Keeps small repos free of ghost boards while giving maintainers an instant form if Discussions turn on later; static `SUPPORT.md` and `question.yml` require re-running Copier or removing `question.yml` if toggled later. |
| **Accessibility baseline** | Stack-scoped target statement + contributor rules + `web-test-e2e` (`axe`/Lighthouse) | Formal VPAT / third-party ACR per template repo | Keeps commitments honest across docs, CLI, and web blocks without false legal claims; regulated deployments adding formal WCAG audits still author a standalone VPAT externally. |
| **Maturity & funding prompts** | Single `funding` handle + `_skip_if_exists` on `FUNDING.yml`, `ROADMAP.md`, `ADOPTERS.md` | 12-platform prompt wizard or template-managed overwrite | Keeps initial `copier copy` crisp while letting projects expand platforms in YAML with full Security Insights `v2.2.0` extraction; multi-repo organizations should maintain [`profile/README.md`](https://github.com/nodejs/.github) directly in `<owner>/.github`. |
| **Default issue labels** | GitHub built-in `["bug"]` & `["enhancement"]` in `defaults/` vs `type:*` in template repos | Custom `type:*` labels inside `defaults/.github/ISSUE_TEMPLATE/` | Guarantees auto-labeling works on plain non-template repositories where `.github/settings.toml` has never synced custom `type:*` labels. |

> [!WARNING]
> **When to Override Organization Defaults**
>
> GitHub applies `<owner>/.github/.github/ISSUE_TEMPLATE/` atomically: adding even one issue template inside a repository suppresses the entire org default form directory rather than merging individual forms. Repositories that need custom issue forms must copy or generate a complete set (`config.yml`, `bug_report.yml`, `feature_request.yml`). Similarly, enterprise organizations hosting separate public and internal profiles should publish organization-level `.github-private/profile/README.md` alongside public `.github/` defaults.

## Adopting and Extending This Pattern

### Adopting Outside `markurtz/hello-agentic`

Teams maintaining ordinary GitHub repositories without Copier can adopt this layout directly in four steps:

1. **Centralize `.github/` health files and isolate CoC licensing:** Keep `.github/CODE_OF_CONDUCT.md` (with `LICENSES/CC-BY-SA-4.0.txt` if using Contributor Covenant), `.github/SUPPORT.md`, and `.github/ACCESSIBILITY.md` under `.github/`, linking `.github/SUPPORT.md` directly to `?template=` forms and `SECURITY.md#supported-versions`.
2. **Scope accessibility claims honestly and enable triage:** List only the UI, docs, or CLI surfaces your repository actually ships, clarify WCAG `2.2` AA as a design target rather than certification, add an `accessibility` label, and check accuracy once a year alongside security policy reviews.
3. **Pre-seed `DISCUSSION_TEMPLATE/q-and-a.yml` before opening Discussions:** Keep Q&A inside structured issue forms on small repositories, keep `discussion` triggers out of Actions workflow policies, and seed `q-and-a.yml` so turning Discussions on later works without blank-form spam.
4. **Publish a clean `<owner>/.github` repository:** Include `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `SECURITY.md`, `SUPPORT.md`, `ACCESSIBILITY.md`, `.github/PULL_REQUEST_TEMPLATE.md`, `.github/VULNERABILITY_REPORT.yml`, and starter forms using built-in `bug` and `enhancement` labels (adding `profile/README.md` and `DISCUSSION_TEMPLATE/` for GitHub organizations).

### Expanding Internally in `markurtz/hello-agentic`

Inside repositories rendered from `markurtz/hello-agentic` or the template itself:

- **Update Conduct contacts without losing prose edits:** Set `[conduct] contact` (preferably a project alias mailbox) in `.config/community.toml` and run `mise run repo:gen`; `repo:gen --check` verifies parity.
- **Expand funding, roadmap, adopters, or Discussions post-copy:** Edit `.github/FUNDING.yml` freely (any of the 12 GitHub platforms automatically updates `project.funding` in `.github/security-insights.yml`), curate `ROADMAP.md`, `ADOPTERS.md`, or `.github/DISCUSSION_TEMPLATE/q-and-a.yml` (all skipped by `copier update`), or flip `github_discussions: true` when ready.
- **Maintain `<owner>/.github` defaults from one config:** Adjust `.config/defaults.yml` (`is_org: true` for GitHub organizations, plus `conduct_contact`, `security_contact`, and `funding`), run `mise run defaults`, and commit `.renders/github-defaults` to `<owner>/.github`.

## See Also and References

- **Companion concept essays:** [Concepts Hub](../index.md) · [The Four-Tier File Ownership Model](../architecture/generated-and-owned-files.md) · [Designing `CONTRIBUTING.md`, Issue Forms, and PRs](contributing-and-pr-experience.md) · [Governance and Maintainer Accountability](governance-and-maintainers.md) · [Designing `README.md`](readme.md) · [Designing `AI_POLICY.md`, Attribution, DCO, and Anti-Slop](../agents/ai-policy-and-dco.md) · [Security Policy, Security Insights, and OSPS Baseline](../tooling/security-and-osps-baseline.md) · [Licensing, REUSE 3.3, SPDX and `NOTICE`](../tooling/licensing-reuse-and-notices.md) · [Scheduled Hygiene, Nightly, Weekly and Security](../workflows/scheduled-hygiene-and-security-workflows.md) · [Settings as Code, Rulesets, Labels and Bots App](../workflows/github-settings-and-bots-app.md)
- **Live project policies:** [Code of Conduct](../../project/code-of-conduct.md) · [Support Guide](../../project/support.md) · [Accessibility Statement](../../project/accessibility.md) · [Contributing Guide](../../project/contributing.md) · [Security Policy](../../project/security.md) · [Versioning Policy](../../project/versioning.md)
- **External references:** [CNCF CLOMonitor Checks](https://github.com/cncf/clomonitor/blob/main/docs/checks.md) · [CNCF Graduation Template](https://github.com/cncf/toc/blob/main/.github/ISSUE_TEMPLATE/template-graduation-application.md) · [`cli/cli` Accessibility Statement](https://github.com/cli/cli/blob/trunk/.github/ACCESSIBILITY.md) · [Mozilla Community Participation Guidelines](https://www.mozilla.org/en-US/about/governance/policies/participation/)
