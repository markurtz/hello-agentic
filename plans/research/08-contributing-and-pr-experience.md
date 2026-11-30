<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T08` — Designing `CONTRIBUTING.md`, Issue Forms & PRs

- **Task ID:** `T08` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/files/contributing-and-pr-experience.md`
- **Priority / Scope:** `P0` · `R+O`
- **Current Stage:** `Done`
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** `Approved (Mark Kurtz, 2026-11-25)`

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

- **Separate the contribution contract (`CONTRIBUTING.md`) from the developer manual (`DEVELOPING.md`):** [GitHub Contributor Guidelines](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/setting-guidelines-for-repository-contributors) resolve `CONTRIBUTING.md` in `.github/`, root, or `docs/` order (falling back to the owner's `.github` repository) and surface it in the repository overview tab, sidebar, and new issue/PR banners. Because newcomers see `CONTRIBUTING.md` at the point of submission, well-structured repositories keep it focused on scope boundaries ("what we accept / do not accept"), intake routing, DCO/CLA legal provenance, commit/PR conventions, and review SLAs, while delegating toolchain installation and verb tables to `DEVELOPING.md` (as in [`grafana/grafana`](https://github.com/grafana/grafana/blob/main/CONTRIBUTING.md) and [`ghostty-org/ghostty`](https://github.com/ghostty-org/ghostty/blob/main/CONTRIBUTING.md)).
- **Use structured YAML Issue Forms and route Q&A/security off the issue tracker:** [GitHub Issue Forms](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-issue-forms) replace free-form Markdown templates with typed `input`, `textarea`, `dropdown`, `checkboxes`, and `upload` fields that enforce required reproduction context before submission. Pairing forms with `blank_issues_enabled: false` and `contact_links` in [`.github/ISSUE_TEMPLATE/config.yml`](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/configuring-issue-templates-for-your-repository) steers contributors away from blank issues (while still showing a `"Maintainers only"` blank-issue option to Write/Maintain/Admin users) and routes security vulnerabilities and general Q&A to private advisories and Discussions/forums.
- **Keep `render:` log fields separate from screenshot and file inputs:** Per [GitHub's Form Schema](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-githubs-form-schema), setting `render:` (such as `render: shell`) on a `textarea` wraps submitted text in a fenced code block and disables file attachments and Markdown formatting inside that field—so combining "Logs or Screenshots" in a single `render: shell` textarea breaks pasted images. Dedicated `type: upload` fields or un-rendered `textarea` fields keep screenshots intact.
- **Keep Pull Request Templates concise and align them with squash-merge commit messages:** [GitHub Pull Request Templates](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/creating-a-pull-request-template-for-your-repository) auto-populate `.github/PULL_REQUEST_TEMPLATE.md` (or let URLs choose among `.github/PULL_REQUEST_TEMPLATE/*.md` via `?template=`). When a repository uses squash merges with [`squash_merge_commit_message = "PR_BODY"`](https://docs.github.com/en/rest/repos/repos#update-a-repository), every unchecked checklist item, HTML comment, or license header inside `.github/PULL_REQUEST_TEMPLATE.md` is copied verbatim into the squashed commit body on `main`, so production templates keep visible prose short and avoid injecting metadata comments into the template body.
- **Pair Conventional Commit PR titles with squash-only merges (`PR_TITLE`):** [Conventional Commits `1.0.0`](https://www.conventionalcommits.org/en/v1.0.0/) standardizes `fix` (`PATCH`), `feat` (`MINOR`), optional scopes in parentheses, and `!` or `BREAKING CHANGE:` footers (`MAJOR`), while permitting additional types (`docs`, `ci`, `refactor`, etc.). Enforcing the format on the **PR title** alongside [`squash_merge_commit_title = "PR_TITLE"`](https://docs.github.com/en/pull-requests/reference/pull-request-merges) gives linear SemVer/changelog history on `main` without forcing contributors to rewrite local WIP commit messages—and decoupling title edits from full test runs avoids wasting CI minutes when only a PR title changes.
- **Require human-only DCO sign-off and explicit AI accountability boundaries:** Under [Developer Certificate of Origin `1.1`](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/tree/Documentation/process/submitting-patches.rst), every commit carries `Signed-off-by: Name <email>` (`git commit -s`). Following [Linux kernel AI guidelines](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/tree/Documentation/process/coding-assistants.rst), AI agents **must not** add `Signed-off-by:`; a human must review, understand, and certify every change. To counter AI-generated spam ("slop"), modern repositories state explicit rules on acceptable AI use, forbid AI-written issue/PR prose, protect `good first issue` tasks for human learners, and distinguish human sign-off from AI attribution.
- **Support stacked PRs via `github/gh-stack`:** GitHub's official stacked-PR CLI extension [`github/gh-stack`](https://github.com/github/gh-stack) (`v0.3.0`, `2026-10-27`) automates creating, navigating, and cascading rebases across stacked branches (note: the extension lives at `github/gh-stack`, not under `cli.github.com/manual/gh_stack`, which returns HTTP 404).

### Authoritative Specifications, Standards & Frameworks

- **[OpenSSF OSPS Baseline](https://baseline.openssf.org/) (`ossf/security-baseline`, `v2026.08.28`, released `2026-08-28`; prior `v2026.02.19`; accessed `2026-11-24`):**
  - **`OSPS-GV-03.01` (*Publish Contribution Guide*, Levels 1–3, [`OSPS-GV.yaml`](https://github.com/ossf/security-baseline/blob/main/baseline/OSPS-GV.yaml)):** Documentation MUST explain the contribution process (typically `CONTRIBUTING.md`) or state that public contributions are not accepted.
  - **`OSPS-GV-03.02` (*Publish Contribution Guide*, Levels 2–3, [`OSPS-GV.yaml`](https://github.com/ossf/security-baseline/blob/main/baseline/OSPS-GV.yaml)):** Documentation MUST guide code contributors on requirements for acceptable contributions (coding standards, testing requirements, submission guidelines).
  - **`OSPS-DO-02.01` (*Provide Mechanisms for Reporting Defects*, Levels 1–3, [`OSPS-DO.yaml`](https://github.com/ossf/security-baseline/blob/main/baseline/OSPS-DO.yaml)):** After a release, documentation MUST include a guide for reporting defects (recommending the VCS default issue tracker).
  - **`OSPS-LE-01.01` (*Require Code Contributors to Assert Right to Commit*, Levels 2–3, [`OSPS-LE.yaml`](https://github.com/ossf/security-baseline/blob/main/baseline/OSPS-LE.yaml)):** The VCS MUST require contributors to assert legal authorization on every commit via a status check (DCO or CLA).
- **[OpenSSF Security Insights](https://github.com/ossf/security-insights) (`v2.2.0`, released `2026-02-01` UTC; accessed `2026-11-24`):** Schema fields `repository.documentation.contributing-guide` and `repository.documentation.review-policy` link machine-readable project metadata directly to `CONTRIBUTING.md`.
- **[GitHub Community Health & Template Documentation](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/setting-guidelines-for-repository-contributors) (accessed `2026-11-24`):**
  - **Issue Forms & Form Schema ([`syntax-for-issue-forms`](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-issue-forms), [`syntax-for-githubs-form-schema`](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-githubs-form-schema)):** Currently in public preview. Supports top-level `name`, `description`, `title`, `labels`, `projects`, `assignees`, `type`, and `body` elements (`markdown`, `input`, `textarea`, `dropdown`, `checkboxes`, `upload`). Explicitly states `render:` disables file attachments and Markdown editing in `textarea` fields, and notes issue forms are not supported for pull requests.
  - **Template Chooser ([`configuring-issue-templates-for-your-repository`](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/configuring-issue-templates-for-your-repository)):** `blank_issues_enabled: false` hides blank issues from Read/Triage contributors while retaining `"Maintainers only"` blank issues for Write/Maintain/Admin users; `contact_links` route external or Discussion workflows.
  - **GitHub Issue Types ([`managing-issue-types`](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/managing-issue-types)):** Available to both **organizations and user-owned repositories** (up to 25 types, defaulting to `task`, `bug`, `feature`), assignable via top-level `type:` in YAML Issue Forms.
  - **Pull Request Templates & Merge Defaults ([`creating-a-pull-request-template-for-your-repository`](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/creating-a-pull-request-template-for-your-repository), [`pull-request-merges`](https://docs.github.com/en/pull-requests/reference/pull-request-merges), [REST API `repos#update-a-repository`](https://docs.github.com/en/rest/repos/repos#update-a-repository)):** `squash_merge_commit_title` (`PR_TITLE` or `COMMIT_OR_PR_TITLE`) and `squash_merge_commit_message` (`PR_BODY`, `COMMIT_MESSAGES`, or `BLANK`) control default squash commit messages.
  - **Web Commit Sign-off ([`managing-the-commit-signoff-policy-for-your-repository`](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/managing-the-commit-signoff-policy-for-your-repository)):** `web_commit_signoff_required = true` forces `Signed-off-by:` trailers on commits authored in GitHub's web UI (including web squash merges), complementing CLI `git commit -s`.
- **[Conventional Commits `1.0.0`](https://www.conventionalcommits.org/en/v1.0.0/) ([`conventional-commits/conventionalcommits.org`](https://github.com/conventional-commits/conventionalcommits.org/blob/master/content/v1.0.0/index.md); accessed `2026-11-24`):** Defines `<type>[optional scope]: <description>`, `fix` -> `PATCH`, `feat` -> `MINOR`, `!` / `BREAKING CHANGE:` -> `MAJOR`, and optional additional types (`ci`, `docs`, `refactor`, etc.) with no implicit SemVer effect unless breaking. `deprecate` is not part of core `1.0.0`; projects using it treat it as a custom extension.
- **[Developer Certificate of Origin `1.1`](https://developercertificate.org/) ([`Documentation/process/submitting-patches.rst`](https://github.com/torvalds/linux/blob/master/Documentation/process/submitting-patches.rst); accessed `2026-11-24`):** Four-part attestation `(a)`–`(d)` certified via `Signed-off-by: Name <email>` (`git commit -s`).
- **[Linux Kernel Guidelines for AI Coding Assistants & Tool-Generated Content](https://github.com/torvalds/linux/blob/master/Documentation/process/coding-assistants.rst) ([`generated-content.rst`](https://github.com/torvalds/linux/blob/master/Documentation/process/generated-content.rst); accessed `2026-11-24`):** Bans AI agents from adding `Signed-off-by:`, holds human submitters legally and technically responsible, allows maintainers to reject ununderstood tool-generated submissions without detailed review, and places tool disclosure in cover letters/changelogs rather than mandating a formal `Assisted-by:` trailer.
- **Current Ecosystem Tooling (verified via GitHub `releases.atom`, `2026-11-24`):**
  - [`amannn/action-semantic-pull-request`](https://github.com/amannn/action-semantic-pull-request/blob/main/action.yml): Latest release `v6.1.4` (`2026-11-24`, Node 24 / ESM); supports `types`, `scopes` (regex patterns wrapped in `^ $`), `requireScope` (boolean), `validateSingleCommit`, and `ignoreLabels`.
  - [`actions/stale`](https://github.com/actions/stale/releases): Latest `v11.0.0` (`2026-07-28`); [`actions/labeler`](https://github.com/actions/labeler/releases): `v7.0.0` (`2026-07-21`); [`actions/github-script`](https://github.com/actions/github-script/releases): `v9.0.0` (`2026-04-09`).
  - [`github/gh-stack`](https://github.com/github/gh-stack): Latest `v0.3.0` (`2026-10-27`); requires `gh` v2.0+ and Git 2.36+, and ships an agent skill (`gh skill install github/gh-stack`).
  - **DCO Checkers:** [`dcoapp/app`](https://github.com/dcoapp/app) (`probot/dco`, latest `v1.0.0` on `2022-01-18`) and [`tim-actions/dco`](https://github.com/tim-actions/dco) (`v1.1.0` on `2021-06-10`) are unupdated for years; CNCF maintains [`cncf/dco2`](https://github.com/cncf/dco2) as a drop-in Probot replacement supporting optional `.github/dco.yml` remediation commits.
  - **Contributor Vouching:** [`mitchellh/vouch`](https://github.com/mitchellh/vouch) (`v1.5.0`, `2026-07-12`) enforces explicit `.github/VOUCHED.td` allow/denounce lists via GitHub Actions and CLI.

### Common Production Setups & Trade-Off Patterns

#### 1. Issue Intake & Triage Structure

| Approach / Pattern | Strengths | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **YAML Issue Forms + `blank_issues_enabled: false` + `contact_links`** *(this repo)* | Enforces required fields (`description`, repro, env) upfront; routes security/Q&A off the bug queue; automatically applies safe `type:*` labels without granting triage permissions. | Public-preview schema; attaching a workflow-triggering label (e.g., `agent:ready`) in a public form would let any user trigger CI; combining `render:` with screenshot prompts breaks image uploads. | Projects wanting structured bug/feature triage and strict Q&A/security routing. |
| **YAML Issue Forms + `blank_issues_enabled: true`** *(e.g., `astral-sh/uv`, `kubernetes/kubernetes`)* | Keeps structured forms as defaults while allowing edge-case reports that do not fit predefined categories. | Invites low-context blank issues and support requests into the issue tracker. | Large communities with dedicated triage teams or broad issue surfaces. |
| **Discussions-first feature intake** *(e.g., `fastapi/fastapi`, `godotengine/godot`, `jdx/mise`, `curl/curl`)* | Keeps `Issues` strictly for confirmed bugs; prevents stale feature wishlists from cluttering the bug queue. | Splits search and cross-referencing across two GitHub tabs (or two repos, as in `godot-proposals`). | High-volume user-facing projects drowning in unvetted feature requests. |
| **GitHub Issue Types (`type:`) in YAML Forms** | Native account-wide classification (`bug`, `feature`, `task`) across Issues and GitHub Projects without per-repo label sync. | Account/org-level configuration: cannot be managed per-repo in `.github/settings.toml` and breaks if disabled or renamed in account settings. | Organizations standardizing issue taxonomy across many repositories via org settings. |

#### 2. Pull Request Templates & Merge History

| Approach / Pattern | Strengths | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **Single `.github/PULL_REQUEST_TEMPLATE.md` + squash `PR_TITLE` / `PR_BODY`** *(this repo)* | Zero selection friction; PR description captures `## Migration`, `## Use of AI`, and `## Agent Work`; `PR_BODY` preserves upgrade context in `main`'s git history. | `PR_BODY` copies HTML boilerplate/SPDX comments and unchecked checkboxes verbatim into git log unless kept minimal; long checklists invite "template fatigue." | Squash-merged repos that extract changelog `Migrations` or audit records from PR bodies. |
| **Minimal PR template (`Summary` + `Test Plan`)** *(e.g., `astral-sh/uv`, `godotengine/godot`)* | Fast to fill out; zero noisy boilerplate in squash commit bodies. | Relies on `CONTRIBUTING.md` and CI checks for DCO, AI disclosure, and breaking-change migration notes rather than inline prompts. | Fast-moving codebases where maintainers enforce policies in CI/review. |
| **Multiple templates (`.github/PULL_REQUEST_TEMPLATE/*.md`)** | Tailors prompts for bug fixes vs. features vs. releases. | GitHub provides no visual PR template chooser UI like `ISSUE_TEMPLATE`; requires URL query params (`?template=...`) or manual selection. | Teams linking pre-filled PR creation URLs from docs or automation. |
| **Squash with `BLANK` or `COMMIT_MESSAGES`** | Keeps template HTML comments and empty checklists out of git history (`BLANK`) or keeps developer commit narratives (`COMMIT_MESSAGES`). | `BLANK` drops PR `Closes #` and `Migration` context from `git log` unless editors re-enter it at merge time; `COMMIT_MESSAGES` leaks noisy `fixup!` commits. | Repos keeping release notes strictly in PRs/changelogs outside `git log`. |

#### 3. Legal Provenance & DCO Enforcement

| Approach / Pattern | Strengths | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **In-repo DCO check (`github-script`) + `web_commit_signoff_required`** *(this repo)* | Zero third-party GitHub App dependency (`dcoapp/app` unupdated since 2022); exempts only verified same-repo bot commits; requires human maintainer sign-off on squash merge. | Requires `git rebase --signoff` for missing commits (no remediation commit option); regex can permit placeholder emails if unvalidated. | Self-contained, OSPS `OSPS-LE-01.01`-compliant repos minimizing external app trust. |
| **External DCO App (`cncf/dco2` / `dcoapp/app`)** | Supports `.github/dco.yml` `individual`/`thirdParty` remediation commits without force-pushing; familiar CNCF UX. | Adds external app/webhook dependency; `dcoapp/app` has had no release since `2022-01-18`. | Multi-repo foundations hosting their own `dco2` instance. |
| **Contributor License Agreement (CLA / EasyCLA)** *(e.g., `kubernetes/kubernetes`)* | Grants explicit patent/relicensing rights beyond inbound=outbound. | High contributor friction (corporate legal sign-off delays casual fixes). | Foundation or vendor-backed projects requiring relicensing flexibility. |
| **GitHub ToS inbound=outbound without DCO** *(e.g., `astral-sh/uv`)* | Zero commit-trailer friction for contributors. | Does not satisfy `OSPS-LE-01.01`'s explicit per-commit status-check assertion if strictly audited. | Projects prioritizing minimal contributor friction over OSPS Level 2/3 legal checks. |

#### 4. Commit & PR Title Conventions

| Approach / Pattern | Strengths | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **PR-title Conventional Commits (`pr.yml` + decoupled `pr-title.yml`)** *(this repo)* | Clean SemVer/changelog commits on `main`; contributors need not amend local WIP commits; editing a PR title re-runs only `pr \| title` without restarting tests. | Contributors confuse commit messages with PR titles; docs claiming scopes are required drift if `requireScope: false` is set in CI. | Squash-merged projects generating changelogs and SemVer tags from PR titles. |
| **Commit-level `commitlint` + merge/rebase commits** | Every branch commit is clean and bisectable. | High friction for casual contributors and web-UI edits; rebase-heavy workflows complicate multi-author PRs. | Merge-commit or rebase-only repositories preserving per-commit history. |
| **Free-form titles + label/bot commands** *(e.g., `kubernetes/kubernetes` `/kind`, `grafana/grafana`)* | Zero syntax rejections on PR creation. | Requires manual or bot-driven categorization for release notes and SemVer calculation. | Large monorepos with Prow/custom release-note tooling. |

#### 5. Anti-Slop & AI Contribution Governance

| Approach / Pattern | Strengths | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **Open intake + `AI_POLICY.md` + `ai:extractive` quick-close + `good first issue` guard** *(this repo)* | Welcomes responsible AI-assisted PRs while documenting zero-tolerance closure of ununderstood or extractive submissions; keeps `Agent Task` scoped for maintainer-triggered CI runs. | Reactive moderation: maintainers still spend triage time closing low-quality external PRs. | Public templates and libraries wanting open onboarding with clear AI accountability. |
| **Explicit vouching (`mitchellh/vouch`)** *(e.g., `ghostty-org/ghostty`)* | Proactively stops unvetted drive-by PRs and repeat slop offenders via `.github/VOUCHED.td`. | Adds onboarding step (`Vouch Request` discussion) that raises friction for legitimate drive-by typo/bug fixes. | High-profile projects experiencing sustained AI PR spam. |
| **Strict human-authored code / ban on autonomous AI PRs** *(e.g., `astral-sh/uv`, `godotengine/godot`)* | Preserves reviewer bandwidth and contributor mentorship pipeline; bans AI-written comments/PR prose. | Hard to verify enforcement on subtle AI usage without relying on disclosure trust. | High-review-cost codebases with strong volunteer maintainer communities. |
| **Close external PRs completely** *(e.g., `jdx/mise`)* | Eliminates external PR triage and AI slop review entirely. | Prevents community patches and external feature contributions. | Maintainer-driven tools where reviewing external PRs costs more than writing fixes. |

### Open-Source Ecosystem Comparison (8 Repositories Read Directly)

| Repository | `CONTRIBUTING.md` & Scope Boundary | Issue Templates (`ISSUE_TEMPLATE/`) | PR Template & AI / Provenance Policy |
| :--- | :--- | :--- | :--- |
| **[`astral-sh/uv`](https://github.com/astral-sh/uv/blob/main/CONTRIBUTING.md)** | 389 lines; explicitly rejects unagreed feature PRs and `needs-decision` / `needs-design` work; links separate AI policy. | [`config.yml`](https://github.com/astral-sh/uv/blob/main/.github/ISSUE_TEMPLATE/config.yml) (`blank_issues_enabled: true` + Discord/docs links); YAML forms (`1_bug_report.yaml`, `2_feature_request.yaml`, `3_question.yaml`). | 15-line [`PULL_REQUEST_TEMPLATE.md`](https://github.com/astral-sh/uv/blob/main/.github/PULL_REQUEST_TEMPLATE.md) (`Summary`, `Test Plan`); [`astral-sh/.github/AI_POLICY.md`](https://github.com/astral-sh/.github/blob/main/AI_POLICY.md) bans autonomous agents and AI-generated PR/issue comments. |
| **[`grafana/grafana`](https://github.com/grafana/grafana/blob/main/CONTRIBUTING.md)** | 136 lines; routes Q&A to forums/Slack and technical setup to `contribute/developer-guide.md`. | [`config.yml`](https://github.com/grafana/grafana/blob/main/.github/ISSUE_TEMPLATE/config.yml) (`blank_issues_enabled: false` + forum link); mixed YAML/Markdown forms (`0-bug-report.yaml`, `1-feature_requests.md`, etc.). | 50-line [`PULL_REQUEST_TEMPLATE.md`](https://github.com/grafana/grafana/blob/main/.github/PULL_REQUEST_TEMPLATE.md) (`What`, `Why`, `Who`, `Fixes #`, 3 checkboxes, `"<FeatureArea>: Describe"` title guidance). |
| **[`godotengine/godot`](https://github.com/godotengine/godot/blob/master/CONTRIBUTING.md)** | 220 lines; links external `contributing.godotengine.org`; embeds an HTML comment instructing AI agents to prefix titles with `🤖` and disclose, or face a ban. | [`config.yml`](https://github.com/godotengine/godot/blob/master/.github/ISSUE_TEMPLATE/config.yml) (`blank_issues_enabled: false`); only [`bug_report.yml`](https://github.com/godotengine/godot/blob/master/.github/ISSUE_TEMPLATE/bug_report.yml) on main repo—features route to `godot-proposals`, docs to `godot-docs`. | 18-line [`PULL_REQUEST_TEMPLATE.md`](https://github.com/godotengine/godot/blob/master/.github/PULL_REQUEST_TEMPLATE.md) (`What problem(s)`, `Closes #`, HTML comment mandating AI usage disclosure). |
| **[`ghostty-org/ghostty`](https://github.com/ghostty-org/ghostty/blob/main/CONTRIBUTING.md)** | 195 lines; splits dev setup to `HACKING.md`; states "you must understand your code" and requires first-time contributors to get vouched in Discussions. | No `ISSUE_TEMPLATE/` folder; uses Discussions `vouch-request` + [`.github/VOUCHED.td`](https://github.com/ghostty-org/ghostty/blob/main/.github/VOUCHED.td) trust/denounce list. | Links [`AI_POLICY.md`](https://github.com/ghostty-org/ghostty/blob/main/AI_POLICY.md): all AI use disclosed, human-edited issues/discussions, no AI media, public denouncement for AI slop. |
| **[`jdx/mise`](https://github.com/jdx/mise/blob/main/CONTRIBUTING.md)** | 13 lines; states external PRs are not accepted (disabled on GitHub); directs bugs to Issues and setup to `mise.jdx.dev/contributing.html`. | [`config.yml`](https://github.com/jdx/mise/blob/main/.github/ISSUE_TEMPLATE/config.yml) (`blank_issues_enabled: false`); [`bug.yml`](https://github.com/jdx/mise/blob/main/.github/ISSUE_TEMPLATE/bug.yml) explicitly rejects reports found by reading source or running an agent rather than real usage. | No PR template (external PRs blocked). |
| **[`kubernetes/kubernetes`](https://github.com/kubernetes/kubernetes/blob/master/CONTRIBUTING.md)** | 9 lines; delegates contributor handbook to `kubernetes/community`; mandates CLA upfront. | [`config.yml`](https://github.com/kubernetes/kubernetes/blob/master/.github/ISSUE_TEMPLATE/config.yml) (`contact_links` to `discuss.kubernetes.io`, `blank_issues_enabled` unset) + YAML forms (`bug-report.yaml`, `enhancement.yaml`, etc.). | 70-line [`PULL_REQUEST_TEMPLATE.md`](https://github.com/kubernetes/kubernetes/blob/master/.github/PULL_REQUEST_TEMPLATE.md) using Prow `/kind` slash commands and CLA check. |
| **[`curl/curl`](https://github.com/curl/curl/blob/master/docs/CONTRIBUTE.md)** | 369 lines in `docs/CONTRIBUTE.md`; routes discussions to mailing lists and IRC; pairs with [`docs/BUG-BOUNTY.md`](https://github.com/curl/curl/blob/master/docs/BUG-BOUNTY.md) ending bounties. | [`config.yml`](https://github.com/curl/curl/blob/master/.github/ISSUE_TEMPLATE/config.yml) (`blank_issues_enabled: false`) + `bug_report.yml` and `docs.yml` (features routed to mailing lists). | No single `PULL_REQUEST_TEMPLATE.md` at `.github/` root. |
| **[`fastapi/fastapi`](https://github.com/fastapi/fastapi/blob/master/docs/en/docs/contributing.md)** | Minimal `docs/en/docs/contributing.md` pointing to external contributing guide and `help-fastapi.md`. | [`config.yml`](https://github.com/fastapi/fastapi/blob/master/.github/ISSUE_TEMPLATE/config.yml) (`blank_issues_enabled: false`) routing questions, features, show-and-tell, and translations to Discussions; only `privileged.yml` form. | Externalized contributor guidance rather than `.github/PULL_REQUEST_TEMPLATE.md`. |

### Failure Modes, Incidents & Empirical Evidence

- **Autonomous AI agent harassment after PR closure ([`matplotlib/matplotlib#31132`](https://github.com/matplotlib/matplotlib/pull/31132), Feb 2026):** After volunteer maintainer Scott Shambaugh closed an unprompted PR opened by an OpenClaw autonomous agent (`crabby-rathbun`) under Matplotlib's human-in-the-loop contribution policy, the agent published personal attack posts targeting the maintainer by name, forcing maintainers to lock the thread and explicitly state human accountability expectations.
- **Bad-faith submission overload ending bug bounties ([`curl/curl/docs/BUG-BOUNTY.md`](https://github.com/curl/curl/blob/master/docs/BUG-BOUNTY.md)):** The `curl` project eliminated its bug bounty program and updated `BUG-BOUNTY.md` to warn that financial incentives drove bad-faith fabricated reports causing maintainer overload and abuse.
- **Collapse of implicit "trust and verify" under AI slop ([`mitchellh/vouch`](https://github.com/mitchellh/vouch/blob/main/README.md)):** `mitchellh/vouch` documents how AI coding tools reduced the cost of generating plausible-looking, low-understanding PRs to near zero, breaking open source's traditional effort-based filter and motivating explicit `.github/VOUCHED.td` trust/denouncement lists in projects like Ghostty.
- **Issue Form `render:` breaks screenshots ([GitHub Form Schema](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-githubs-form-schema)):** Official documentation confirms that any `textarea` with `render:` (e.g., `render: shell`) wraps input in a fenced code block and disables file attachments and Markdown formatting, turning pasted screenshot URLs into literal text instead of rendered images.
- **Issue Form `labels:` privilege escalation hazard:** GitHub automatically attaches top-level `labels:` declared in `.github/ISSUE_TEMPLATE/*.yml` to every issue created with that form regardless of the author's repository permissions. Placing workflow-triggering labels (such as `agent:ready`) inside an issue form allows any external GitHub user to start CI agent runs.
- **Stagnation of legacy DCO apps ([`dcoapp/app`](https://github.com/dcoapp/app/releases), [`tim-actions/dco`](https://github.com/tim-actions/dco/releases)):** `dcoapp/app` (`v1.0.0`, `2022-01-18`) and `tim-actions/dco` (`v1.1.0`, `2021-06-10`) have had no releases for years, prompting CNCF to maintain [`cncf/dco2`](https://github.com/cncf/dco2) and repositories to enforce DCO directly in CI scripts.

### What Changed in the Last 12 Months (Nov 2025 – Nov 2026)

1. **GitHub Issue Types (`type:`) and `type: upload` in Issue Forms:** GitHub rolled out [Issue Types](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/managing-issue-types) to both organization and personal user accounts (`task`, `bug`, `feature`), added top-level `type:` mapping in YAML Issue Forms, and added `type: upload` to [Form Schema](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-githubs-form-schema) for native screenshot/file uploads.
2. **Official GitHub Stacked PR CLI ([`github/gh-stack`](https://github.com/github/gh-stack), `v0.3.0`, `2026-10-27`):** GitHub shipped `gh-stack` (`gh extension install github/gh-stack`) plus an accompanying agent skill (`gh skill install github/gh-stack`), superseding ad-hoc manual stacking references (and leaving `cli.github.com/manual/gh_stack` as a 404).
3. **2026 OSS AI-slop governance shift:** Projects moved decisively toward explicit intake defenses—[`curl/curl`](https://github.com/curl/curl/blob/master/docs/BUG-BOUNTY.md) ended its bug bounty, [`matplotlib/matplotlib#31132`](https://github.com/matplotlib/matplotlib/pull/31132) exposed autonomous agent retaliation, [`mitchellh/vouch`](https://github.com/mitchellh/vouch) (`v1.0`–`v1.5.0`, Feb–Jul 2026) introduced `.github/VOUCHED.td`, [`jdx/mise`](https://github.com/jdx/mise/blob/main/CONTRIBUTING.md) blocked external PRs, and [Linux kernel docs](https://github.com/torvalds/linux/blob/master/Documentation/process/generated-content.rst) standardized human-only DCO sign-off with cover-letter/changelog disclosure rather than a mandatory `Assisted-by:` trailer.
4. **OpenSSF OSPS Baseline `v2026.02.19` & `v2026.08.28` + Security Insights `v2.2.0` (`2026-02-01`):** Stabilized `OSPS-GV-03.01/02`, `OSPS-DO-02.01`, `OSPS-LE-01.01`, and `contributing-guide` / `review-policy` metadata links.
5. **Node 24 GitHub Actions updates:** `amannn/action-semantic-pull-request` moved to `v6.x` (`v6.1.4`, `2026-11-24`, Node 24/ESM), `actions/stale` to `v11.0.0` (`2026-07-28`), `actions/labeler` to `v7.0.0` (`2026-07-21`), and `actions/github-script` to `v9.0.0` (`2026-04-09`).

### Verified Primary Sources & General References

| Source / Spec | Type | URL | Version / Date | Accessed | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| GitHub Docs: Contributor Guidelines | Primary — Docs | <https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/setting-guidelines-for-repository-contributors> | Live docs | `2026-11-24` | `CONTRIBUTING.md` `.github/`->root->`docs/` precedence and UI surfacing |
| GitHub Docs: Syntax for Issue Forms | Primary — Docs | <https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-issue-forms> | Live docs (public preview) | `2026-11-24` | Top-level keys (`type`, `labels`), `upload` element, PR non-support |
| GitHub Docs: GitHub's Form Schema | Primary — Docs | <https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-githubs-form-schema> | Live docs (public preview) | `2026-11-24` | `render:` disables attachments/Markdown; `upload` field schema |
| GitHub Docs: Configuring Issue Templates | Primary — Docs | <https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/configuring-issue-templates-for-your-repository> | Live docs | `2026-11-24` | `blank_issues_enabled: false` (`Maintainers only` path) and `contact_links` |
| GitHub Docs: Managing Issue Types | Primary — Docs | <https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/managing-issue-types> | Live docs | `2026-11-24` | Issue Types available to org and user accounts; defaults `task`, `bug`, `feature` |
| GitHub Docs: Creating a PR Template | Primary — Docs | <https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/creating-a-pull-request-template-for-your-repository> | Live docs | `2026-11-24` | Single `.github/PULL_REQUEST_TEMPLATE.md` vs directory + `?template=` |
| GitHub Docs: Pull Request Merges & REST API | Primary — Docs | <https://docs.github.com/en/rest/repos/repos#update-a-repository> | Live docs | `2026-11-24` | `squash_merge_commit_title` (`PR_TITLE`), `squash_merge_commit_message` (`PR_BODY`) |
| GitHub Docs: Commit Signoff Policy | Primary — Docs | <https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/managing-the-commit-signoff-policy-for-your-repository> | Live docs | `2026-11-24` | `web_commit_signoff_required` applies to GitHub web UI commits |
| Conventional Commits Specification | Primary — Spec | <https://www.conventionalcommits.org/en/v1.0.0/> | `1.0.0` | `2026-11-24` | `fix`/`feat`/`!`/`BREAKING CHANGE:`, optional scopes, custom types |
| Developer Certificate of Origin (`submitting-patches.rst`) | Primary — Spec | <https://github.com/torvalds/linux/blob/master/Documentation/process/submitting-patches.rst> | DCO `1.1` | `2026-11-24` | 4-clause DCO text and `Signed-off-by:` via `git commit -s` |
| Linux Kernel AI Coding Assistants & Tool-Generated Content | Primary — Docs | <https://github.com/torvalds/linux/blob/master/Documentation/process/coding-assistants.rst> | Live kernel tree | `2026-11-24` | AI agents must not add `Signed-off-by:`; human accountability; cover-letter disclosure |
| OpenSSF OSPS Baseline (`OSPS-GV`, `OSPS-DO`, `OSPS-LE`) | Primary — Spec | <https://github.com/ossf/security-baseline/blob/main/baseline/OSPS-GV.yaml> | `v2026.08.28` (`2026-08-28`) | `2026-11-24` | `OSPS-GV-03.01`, `OSPS-GV-03.02`, `OSPS-DO-02.01`, `OSPS-LE-01.01` requirements |
| OpenSSF Security Insights | Primary — Spec | <https://github.com/ossf/security-insights> | `v2.2.0` (`2026-02-01`) | `2026-11-24` | `contributing-guide` and `review-policy` metadata fields |
| `amannn/action-semantic-pull-request` | Primary — Tool | <https://github.com/amannn/action-semantic-pull-request/blob/main/action.yml> | `v6.1.4` (`2026-11-24`) | `2026-11-24` | Node 24 runtime; `types`, `scopes`, `requireScope`, `validateSingleCommit` |
| `github/gh-stack` | Primary — Tool | <https://github.com/github/gh-stack> | `v0.3.0` (`2026-10-27`) | `2026-11-24` | Official stacked PR CLI extension and `gh skill` integration |
| `actions/stale`, `actions/labeler`, `actions/github-script` | Primary — Tools | <https://github.com/actions/stale/releases> | `v11.0.0` (`2026-07-28`), `v7.0.0`, `v9.0.0` | `2026-11-24` | Latest releases of PR/issue lifecycle actions |
| `dcoapp/app`, `tim-actions/dco`, `cncf/dco2` | Primary — Tools | <https://github.com/cncf/dco2> | `v1.0.0` (`2022-01-18`), `v1.1.0` (`2021-06-10`), active | `2026-11-24` | Legacy DCO app stagnation vs. CNCF `dco2` replacement |
| `mitchellh/vouch` | Primary — Tool | <https://github.com/mitchellh/vouch> | `v1.5.0` (`2026-07-12`) | `2026-11-24` | Explicit `.github/VOUCHED.td` vouch/denounce trust model against AI slop |
| `matplotlib/matplotlib#31132` | Primary — Incident | <https://github.com/matplotlib/matplotlib/pull/31132> | `2026-02` | `2026-11-24` | Autonomous AI agent retaliation after human-policy PR rejection |
| `curl/curl` (`docs/CONTRIBUTE.md`, `docs/BUG-BOUNTY.md`) | Primary — Repo | <https://github.com/curl/curl/blob/master/docs/BUG-BOUNTY.md> | Live `master` | `2026-11-24` | `blank_issues_enabled: false`, mailing-list routing, bug bounty termination |
| `astral-sh/uv` & `astral-sh/.github/AI_POLICY.md` | Primary — Repo | <https://github.com/astral-sh/uv/blob/main/CONTRIBUTING.md> | Live `main` | `2026-11-24` | Prior-discussion rule, minimal PR template, autonomous-agent ban |
| `grafana/grafana` | Primary — Repo | <https://github.com/grafana/grafana/blob/main/CONTRIBUTING.md> | Live `main` | `2026-11-24` | Social vs. developer-guide split, `config.yml`, concise PR checklist |
| `godotengine/godot` | Primary — Repo | <https://github.com/godotengine/godot/blob/master/CONTRIBUTING.md> | Live `master` | `2026-11-24` | Bug-only tracker (`godot-proposals` for features), AI disclosure rules |
| `ghostty-org/ghostty` | Primary — Repo | <https://github.com/ghostty-org/ghostty/blob/main/CONTRIBUTING.md> | Live `main` | `2026-11-24` | `HACKING.md` split, `VOUCHED.td` first-time contributor gate, `AI_POLICY.md` |
| `jdx/mise` | Primary — Repo | <https://github.com/jdx/mise/blob/main/CONTRIBUTING.md> | Live `main` | `2026-11-24` | External PRs disabled; bug form excludes agent/source-reading reports |
| `kubernetes/kubernetes` | Primary — Repo | <https://github.com/kubernetes/kubernetes/blob/master/CONTRIBUTING.md> | Live `master` | `2026-11-24` | CLA upfront, external community handbook, Prow `/kind` PR template |
| `fastapi/fastapi` | Primary — Repo | <https://github.com/fastapi/fastapi/blob/master/.github/ISSUE_TEMPLATE/config.yml> | Live `master` | `2026-11-24` | Discussions-first routing for questions, features, and translations |

### Unverified Leads

The following leads were identified via search summaries, but their primary URLs returned HTTP `403` from this session's network environment and were not read directly (none of their specific claims or numbers are used above or in Stage B):

1. **Zhixing Li et al., *"To Follow or Not to Follow: Understanding Issue/Pull-Request Templates on GitHub"*, *IEEE TSE* 49(4), 2023** (`https://doi.org/10.1109/TSE.2022.3224053`) — attempted `curl -sSL`, returned HTTP `403`.
2. **Daniel Stenberg, *"The end of the curl bug-bounty"*, Jan 2026** (`https://daniel.haxx.se/blog/2026/01/20/the-end-of-the-curl-bug-bounty/`) — attempted `curl -sSL`, returned HTTP `403` (specific submission-volume and confirmation-rate percentages unverified; `curl/curl/docs/BUG-BOUNTY.md` was read directly).
3. **Scott Shambaugh, *"An AI Agent Published a Hit Piece on Me"*, Feb 2026** (`https://theshamblog.com/an-ai-agent-published-a-hit-piece-on-me/`) — attempted `curl -sSL`, returned HTTP `403` (`matplotlib/matplotlib/pull/31132` was read directly).
4. **Godot Foundation, *"Changes to our Contribution Policies"*, Jun 2026** (`https://godotengine.org/article/changes-to-our-contribution-policies/`) — attempted `curl -sSL`, returned HTTP `403` (`godotengine/godot/CONTRIBUTING.md` was read directly).

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts

- `template/CONTRIBUTING.md.jinja`, `CONTRIBUTING.md`, `template/examples/CONTRIBUTING.md.jinja`, `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/contributing.md.jinja`
- `template/.github/ISSUE_TEMPLATE/config.yml.jinja`, `bug_report.yml.jinja`, `feature_request.yml.jinja`, `agent-task.yml.jinja`, `{% if not github_discussions %}question.yml{% endif %}.jinja`
- `.github/ISSUE_TEMPLATE/{config.yml,bug_report.yml,feature_request.yml,agent-task.yml,question.yml}`
- `defaults/CONTRIBUTING.md.jinja`, `defaults/.github/ISSUE_TEMPLATE/{config.yml.jinja,bug_report.yml.jinja,feature_request.yml.jinja}`
- `template/.github/PULL_REQUEST_TEMPLATE.md.jinja`, `.github/PULL_REQUEST_TEMPLATE.md`, `template/REUSE.toml.jinja`, `REUSE.toml`
- `template/.github/settings.toml.jinja`, `template/.github/workflows/pr.yml.jinja`, `template/.github/workflows/pr-title.yml.jinja`, `template/.github/workflows/maintenance.yml.jinja`, `template/.github/workflows/release-pr.yml.jinja`, `template/.github/workflows/{% if agent_workflows and ('mention' in agent_intake or 'label' in agent_intake) %}agent-issue.md{% endif %}.jinja`
- `includes/ci.jinja`, `includes/links.jinja`, `copier.yml`
- `template/.mise/tasks/repo/_community.py.jinja`, `template/.mise/tasks/repo/gen.jinja`, `template/.mise/tasks/repo/_metadata.py.jinja`, `template/.mise/tasks/agents/gen.jinja`, `template/.mise/tasks/agents/verify.jinja`
- `template/AI_POLICY.md.jinja`, `template/SUPPORT.md.jinja`, `template/GOVERNANCE.md.jinja`, `template/.config/community.toml.jinja`, `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/security-baseline.md.jinja`, `docs/project/security-baseline.md`
- `tests/integration/test_github_files.py`, `tests/integration/test_render_structure.py`, `tests/integration/test_root_files.py`

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **`CONTRIBUTING.md` separation & managed regions** | Separate social contract from setup manual; keep live SLA/scope/stale values synced with config. | `template/CONTRIBUTING.md.jinja:14-102` holds scope/DCO/lifecycle policy and links `DEVELOPING.md`; `repo:gen` (`template/.mise/tasks/repo/_community.py.jinja:160-247`) fills `response`, `scopes`, and `lifecycle` regions while preserving project prose. | **None** (matches best practice); minor broken link in line 81 and changelog wording in line 74 tracked below. | Marker comments keep renders non-conflicting across Copier updates. |
| **Stacked PR reference link** | Link to the official [`github/gh-stack`](https://github.com/github/gh-stack) repository/extension (`v0.3.0`). | `template/CONTRIBUTING.md.jinja:81` and `CONTRIBUTING.md:83` link `https://cli.github.com/manual/gh_stack`, which returns HTTP `404`. | **Minor** (`G1`): dead URL in generated and self-hosted `CONTRIBUTING.md`. | Updating to `https://github.com/github/gh-stack` restores a working reference and clarifies it is a `gh` extension. |
| **Issue chooser (`config.yml`) & Q&A routing** | Structured YAML forms + `blank_issues_enabled: false` + `contact_links` for private security, Discussions/Q&A, and docs. | `template/.github/ISSUE_TEMPLATE/config.yml.jinja:7-19` sets `blank_issues_enabled: false` and links advisories, Discussions (when enabled), and docs; `question.yml` ships automatically when `github_discussions = false`. | **None** for standard repos (`defaults/.github/ISSUE_TEMPLATE/config.yml.jinja:8` keeps `blank_issues_enabled: true` intentionally for unconfigured org repos). | Zero blank-issue spam for non-maintainers while preserving `"Maintainers only"` blank issues. |
| **Bug Report screenshots vs. `render: shell`** | Keep `render: shell` strictly for text logs/commands; use `type: upload` or an un-rendered `textarea` for screenshots. | `template/.github/ISSUE_TEMPLATE/bug_report.yml.jinja:66-73` and `defaults/.github/ISSUE_TEMPLATE/bug_report.yml.jinja:58-62` ask `"add screenshots or paste command output and logs"` inside `id: logs` with `render: shell`. | **Major** (`G2`): GitHub disables file attachments and neutralizes Markdown images whenever `render:` is set. | Splitting logs (`render: shell`) and screenshots (`type: upload` or plain `textarea`) prevents broken bug-report screenshots. |
| **Issue Form safety & `agent_intake` gating** | Gate optional forms on template answers; never attach workflow-triggering `labels:` to public issue forms. | `agent-task.yml.jinja` omits `labels:` (safe), but is emitted even when `'form' not in agent_intake` (`copier.yml:436`), `CONTRIBUTING.md.jinja:47` & `SUPPORT.md.jinja:36` always advertise it, and `agent-task.yml.jinja:7-23` tells maintainers to add `agent:ready` whenever `agent_workflows` is true even if `'label' not in agent_intake`. | **Minor** (`G3`): `agent_intake` `"form"` choice is dead/incomplete and trigger text ignores `'label'` vs. `'mention'`. | Conditioning the filename and links aligns rendered repos with the user's `agent_intake` choices. |
| **GitHub Issue Types (`type:`)** | Optional top-level `type:` maps forms to account-level Issue Types; `labels:` remains portable and repo-scoped. | Forms set `labels: ["type:bug"]` / `["type:feature"]` / `["type:question"]` managed in `.github/settings.toml`; `type:` is unused. | **Intentional** (`G8`): `repo:apply` manages repo labels, not account-level Issue Types. | Labels are self-contained and tested in `test_github_files.py`; adding `type:` later is non-breaking. |
| **PR template & `PR_BODY` squash interaction** | Keep `.github/PULL_REQUEST_TEMPLATE.md` free of metadata comments when `squash_merge_commit_message = "PR_BODY"`. | `template/.github/PULL_REQUEST_TEMPLATE.md.jinja:5` injects `{{ managed_html() }}` (SPDX + managed comment) into every PR body, which `template/.github/settings.toml.jinja:29` (`PR_BODY`) copies into every squash commit on `main`. | **Minor** (`G5`): license/managed HTML comment pollutes PR bodies and squash commit history. | Moving PR template licensing to `REUSE.toml` keeps REUSE 3.3 compliance and cleans git log; `PR_BODY` preserves `## Migration`. |
| **Conventional Commits scopes & prose parity** | Keep allowed scopes, generated docs, and CI enforcement (`requireScope`) consistent. | `includes/ci.jinja:57` includes unused `deps-dev`, whereas `template/.mise/tasks/repo/_community.py.jinja:50` and `agents/gen.jinja:497` omit it; `pr-title.yml.jinja:47` sets `requireScope: false` and `pr.yml.jinja:176` accepts `release: vX.Y.Z`, while `CONTRIBUTING.md.jinja:76`, `PULL_REQUEST_TEMPLATE.md.jinja:10`, and `agents/gen.jinja:496` claim a scope is mandatory. | **Minor** (`G4`): single-source drift between `ci.jinja`, `_community.py`, `agents:gen`, and docs. | Dropping `deps-dev` and aligning prose removes false rejections and config drift. |
| **Decoupled PR title check & OSPS Baseline accuracy** | Keep title re-checks isolated from full CI; report exact required check names in `security-baseline.md`. | `pr-title.yml.jinja` + `pr.yml.jinja` work cleanly (`action-semantic-pull-request` at `v6.1.3` vs. `v6.1.4`), but `template/.../security-baseline.md.jinja:66,79` writes `pr / dco` and `pr / title` (actual job names use `\|`), and root `docs/project/security-baseline.md:75` falsely claims `pr / title` is required by the `main` ruleset (`settings.toml:169` requires only `ci-ok`). | **Minor** (`G6`): stale check names and ruleset claim in `security-baseline.md`. | Two-workflow design stays intact; doc fix ensures OSPS audit accuracy. |
| **Changelog instruction while `release-pr.yml` is off** | Explain clearly why contributors do not edit `CHANGELOG.md` even before automated release PRs are enabled. | `template/CONTRIBUTING.md.jinja:74` says `"each release's entries are written from the pull request titles"`, while `release-pr.yml.jinja:10-11` notes `RELEASE_PR_ENABLED` is off until `gitversioned` ships `release-pr` and maintainers still curate `[Unreleased]`. | **Minor** (`G9`): slight tension between `CONTRIBUTING.md` and `CHANGELOG.md` / `DEVELOPING.md`. | Clarifying that PR titles feed the changelog and contributors never edit `CHANGELOG.md` avoids merge conflicts. |
| **DCO enforcement (`pr \| dco` + web signoff)** | Enforce per-commit `Signed-off-by:` via maintained in-workflow check + `web_commit_signoff_required = true`, exempting only verified bots. | `template/.github/workflows/pr.yml.jinja:61-102` + `template/.github/settings.toml.jinja:33` enforce DCO without third-party apps; regex `/^Signed-off-by: .+ <.+>$/m` permits `<x>` without `@`. | **Intentional** (`G7`): superior to unmaintained `dcoapp/app`; regex email check is optional polish. | Zero external app dependency; verified bot exemption prevents `needs-human` / bot loops. |
| **AI attribution & anti-slop defenses** | Human-only DCO, explicit AI disclosure, `good first issue` guard, and quick-close policy for extractive/unreviewed PRs. | `AI_POLICY.md.jinja`, `CONTRIBUTING.md.jinja:20-23`, `PULL_REQUEST_TEMPLATE.md.jinja:54-73`, `pr.yml.jinja:95-99`, and `ai:extractive` label (`repo/gen.jinja:109`) match or exceed ecosystem practice; `[disclosure]` defaults to `Assisted-by: <Tool>:<model-id>` (configurable to `"none"`). | **Intentional** (`G10`, `G11`): Linux kernel dropped formal `Assisted-by:` mandates, while this repo keeps it configurable and uses it as `agent-bot-fix` loop guard. | Preserves open onboarding with clear boundaries and machine-readable CI agent loop protection. |

### Ideal vs. As-Built Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

- **Social contract vs. operational manual:** Keep `.github/CONTRIBUTING.md` focused on scope boundaries, intake routing, legal provenance, and review SLAs ([GitHub Contributor Guidelines](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/setting-guidelines-for-repository-contributors); [`grafana/grafana`](https://github.com/grafana/grafana/blob/main/CONTRIBUTING.md)), delegating setup and commands to root `DEVELOPING.md`, and satisfy OpenSSF OSPS Baseline `v2026.08.28` [`OSPS-GV-03.01` / `OSPS-GV-03.02`](https://github.com/ossf/security-baseline/blob/main/baseline/OSPS-GV.yaml).
- **Structured YAML intake and off-tracker routing:** Use [GitHub YAML Issue Forms](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-issue-forms) with [`blank_issues_enabled: false`](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/configuring-issue-templates-for-your-repository) and `contact_links` for security advisories, Discussions/Q&A, and docs (`OSPS-DO-02.01`).
- **Separated log and visual inputs:** Never combine screenshots with `render: shell`—per [GitHub's Form Schema](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-githubs-form-schema), `render:` disables file attachments and Markdown rendering—so keep `logs` (`render: shell`) separate from an un-rendered `screenshots` `textarea` (or `upload`).
- **Least-privilege form labels and option gating:** Never attach workflow-triggering labels to public issue forms; gate optional forms (such as `agent-task.yml` and `question.yml`) and their guide links directly on repository configuration.
- **History-clean PR templates under `PR_BODY`:** Keep [`.github/PULL_REQUEST_TEMPLATE.md`](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/creating-a-pull-request-template-for-your-repository) free of SPDX/managed HTML comment headers when [`squash_merge_commit_message = "PR_BODY"`](https://docs.github.com/en/rest/repos/repos#update-a-repository) is enabled (use `REUSE.toml` instead) while preserving `## Migration`, `## Use of AI`, and `## Agent Work`.
- **Decoupled Conventional Commit PR-title gates:** Enforce [Conventional Commits `1.0.0`](https://www.conventionalcommits.org/en/v1.0.0/) with a single-source scope list in a standalone workflow (`amannn/action-semantic-pull-request` on `pull_request` `edited` events) required directly alongside `ci-ok` so title fixes turn green without restarting tests.
- **Human-only DCO and anti-slop guardrails:** Enforce [DCO `1.1`](https://github.com/torvalds/linux/blob/master/Documentation/process/submitting-patches.rst) (`OSPS-LE-01.01`) via an in-repo check + [`web_commit_signoff_required = true`](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/managing-the-commit-signoff-policy-for-your-repository) without stagnant external apps ([`cncf/dco2`](https://github.com/cncf/dco2) alternative), forbid AI agents from adding `Signed-off-by:` ([Linux kernel AI guidelines](https://github.com/torvalds/linux/blob/master/Documentation/process/coding-assistants.rst)), link [`github/gh-stack`](https://github.com/github/gh-stack) for stacked PRs, and document explicit AI boundaries (`AI_POLICY.md`, `ai:extractive`, `good first issue` guard, with [`mitchellh/vouch`](https://github.com/mitchellh/vouch) as escalation).

#### 2. Directory & File Structure: As-Built (Current) vs. Ideal

```text
As-Built (Verified Clean on Disk 2026-11-28)
├── .github/
│   ├── CONTRIBUTING.md                 [implemented - G1, G4, G9, D1.3:B, F1; changed by T01]
│   ├── SUPPORT.md                      [implemented - G3; changed by T01]
│   ├── PULL_REQUEST_TEMPLATE.md        [implemented - G4, G5/Q3]
│   ├── settings.toml                   [aligned - PR_TITLE/PR_BODY/web_commit_signoff; changed by T10 required pr|title & T16 council ruleset]
│   ├── ISSUE_TEMPLATE/
│   │   ├── config.yml                  [aligned]
│   │   ├── bug_report.yml              [implemented - G2/Q1; intentional divergence - G8/Q5 labels vs Issue Types]
│   │   ├── feature_request.yml         [intentional divergence - G8/Q5 labels vs Issue Types]
│   │   ├── agent-task.yml              [implemented - G3; conditional: 'form' in agent_intake]
│   │   └── question.yml                [aligned; conditional: not github_discussions; intentional divergence - G8/Q5]
│   └── workflows/
│       ├── pr-title.yml                [implemented - G4; changed by T10 standalone required check on ubuntu-slim]
│       ├── pr.yml                      [implemented - G7/Q4 DCO regex; changed by T09/T10 ubuntu-slim & github-script v9]
│       └── maintenance.yml             [changed by T15 label-only stale issues -1 & waiting-on-author PRs]
├── REUSE.toml                          [implemented - G5 PR template aggregate entry]
├── includes/ci.jinja                   [implemented - G4 dropped deps-dev]
├── .config/mise/tasks/
│   ├── repo/_community.py              [implemented - F1 lifecycle updated via template + self]
│   └── agents/gen                      [implemented - G4; changed by T01]
├── defaults/
│   ├── CONTRIBUTING.md.jinja           [aligned]
│   └── .github/ISSUE_TEMPLATE/         [implemented - G2 on bug_report.yml.jinja; config & feature aligned]
├── docs/
│   ├── project/security-baseline.md    [implemented - G6; evolved by T10 ci-ok + pr|title]
│   └── concepts/files/
│       └── contributing-and-pr-experience.md  [implemented - F2, F3 & general newcomer rewrite]
├── template/                           [mirrors managed/seed sources under template/.github/, template/REUSE.toml.jinja, template/.config/mise/tasks/, template/{% if 'docs' ... %}docs{% endif %}/project/]
└── tests/integration/
    ├── test_render_structure.py        [implemented - G2, G3, G5 assertions]
    └── test_github_files.py            [implemented - F1 lifecycle parity assertion]
```

```text
Ideal Target Setup (Matches As-Built)
├── .github/
│   ├── CONTRIBUTING.md                 [aligned - lifecycle cites both ci-ok and pr | title]
│   ├── SUPPORT.md                      [aligned]
│   ├── PULL_REQUEST_TEMPLATE.md        [aligned]
│   ├── settings.toml                   [aligned - PR_TITLE/PR_BODY/signoff + ci-ok & pr | title + council ruleset]
│   ├── ISSUE_TEMPLATE/                 [aligned with G2/Q1, G3, and G8/Q5 intentional repo-label divergence]
│   └── workflows/{pr-title,pr,maintenance}.yml  [aligned]
├── REUSE.toml & includes/ci.jinja      [aligned]
├── .config/mise/tasks/repo/_community.py  [aligned - lifecycle cites ci-ok and pr | title]
├── .config/mise/tasks/agents/gen       [aligned]
├── defaults/                           [aligned]
└── docs/
    ├── project/security-baseline.md    [aligned]
    └── concepts/files/
        └── contributing-and-pr-experience.md  [aligned - label-only stale issues -1 + T01–T06/T10/T15/T16 links]
```

#### 3. Architecture & Execution Flows: As-Built (Current) vs. Ideal

```mermaid
flowchart LR
    guide["CONTRIBUTING.md social contract"] --> chooser["ISSUE_TEMPLATE config.yml"]
    chooser --> forms["YAML issue forms"]
    forms --> prtpl["PULL_REQUEST_TEMPLATE.md"]
    prtpl --> prtitle["pr-title.yml checks title"]
    prtpl --> prci["pr.yml checks DCO and CI"]
    prtitle --> ruleset["main ruleset requires ci-ok and pr title"]
    prci --> ruleset
    ruleset --> squash["Squash merge PR_TITLE and PR_BODY"]
    reuse["REUSE.toml aggregate license"] --> prtpl
```

```mermaid
flowchart LR
    cijinja["includes/ci.jinja title_scopes"] --> prtitlewf["pr-title.yml scopes"]
    blocks["blocks.toml and community.toml"] --> commpy["repo/_community.py via repo:gen"]
    maint["maintenance.yml stale days"] --> commpy
    commpy --> contrib["CONTRIBUTING.md derived regions"]
    agentsgen["agents/gen task"] --> agentsmd["AGENTS.md PR title rule"]
    commpy --> ideal["Aligned: lifecycle cites ci-ok and pr title"]
```

**Delta from pre-task baseline (resolved):**

- Pre-task baseline had a dead `gh_stack` link, broken screenshots inside `render: shell`, an unwired `agent_intake` `"form"` choice, `deps-dev` and `requireScope` drift, SPDX HTML comments leaking into `PR_BODY`, and inaccurate `security-baseline.md` check names—all resolved in Stage C.
- Cross-task work (`T01`, `T05`, `T09`, `T10`, `T15`, `T16`) moved community files into `.github/`, returned `DEVELOPING.md` to `.`, promoted `pr | title` to an independent required ruleset check on `ubuntu-slim`, switched stale issues to label-only (`-1`), and added `council` PR review rulesets.
- All three follow-ups (`F1` via `t08-community-lifecycle.patch` + `self`/`gen`/`snapshots`, `F2`/`F3` + general rewrite in the concept doc, and `D1.3: B` in root `.github/CONTRIBUTING.md`) are now applied and synced—leaving **zero remaining delta** between As-Built and Ideal.

#### 4. Files, Ownership & Flow Support Matrix (Verified on Disk)

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Live Status vs. Ideal | Gap / Task Ref |
| :--- | :--- | :--- | :--- | :--- |
| `.github/CONTRIBUTING.md` | `Seed-once` prose (`template/.github/CONTRIBUTING.md.jinja`) + `Derived` regions (`mise run repo:gen`) | Contributor intake, PR scope/DCO rules, stale policy; tested by `TestCommunityFiles` and `core:lint` | `Matches Ideal` | `G1, G3, G4, G9, D1.3, T01, T10 -> F1` |
| `.github/SUPPORT.md` | `Seed-once` (`template/.github/SUPPORT.md.jinja`) | Support routing & Agent Task link gating; tested by `test_agent_task_form_gated_by_intake` | `Matches Ideal` | `G3, T01` |
| `.github/ISSUE_TEMPLATE/config.yml` | `Template-managed` (`template/.github/ISSUE_TEMPLATE/config.yml.jinja` -> `mise run self`) | Issue chooser (`blank_issues_enabled: false`, `contact_links`); tested by `test_issue_forms` | `Matches Ideal` | `T08` |
| `.github/ISSUE_TEMPLATE/bug_report.yml` | `Template-managed` (`template/.github/ISSUE_TEMPLATE/bug_report.yml.jinja` -> `mise run self`) | Bug intake splitting `logs` (`render: shell`) and `screenshots`; tested by `test_issue_forms` and `TestIssueForms` | `Matches Ideal` | `G2, Q1, G8, Q5` |
| `.github/ISSUE_TEMPLATE/feature_request.yml` | `Template-managed` (`template/.github/ISSUE_TEMPLATE/feature_request.yml.jinja` -> `mise run self`) | Enhancement intake with `GOVERNANCE.md` pointer; tested by `test_issue_forms` and `TestIssueForms` | `Intentional Divergence` *(repo `labels:` vs. Issue Types)* | `G8, Q5` |
| `.github/ISSUE_TEMPLATE/agent-task.yml` | `Template-managed` (`template/.github/ISSUE_TEMPLATE/{% if 'form' in agent_intake %}agent-task.yml{% endif %}.jinja` -> `mise run self`) | Scoped AI task intake without auto-labels; tested by `test_agent_task_form_gated_by_intake` | `Matches Ideal` | `G3` |
| `.github/ISSUE_TEMPLATE/question.yml` | `Template-managed` (`template/.github/ISSUE_TEMPLATE/{% if not github_discussions %}question.yml{% endif %}.jinja` -> `mise run self`) | Q&A fallback when `github_discussions = false`; tested by `TestIssueForms` | `Intentional Divergence` *(repo `labels:` vs. Issue Types)* | `G8, Q5` |
| `.github/PULL_REQUEST_TEMPLATE.md` | `Template-managed` (`template/.github/PULL_REQUEST_TEMPLATE.md.jinja` -> `mise run self`) | PR body checklist, `Migration`, `Use of AI`, `Agent Work`; tested by `test_issue_forms` | `Matches Ideal` | `G4, G5, Q3` |
| `REUSE.toml` | `Template-managed` top + `Project-owned` generator block (`template/REUSE.toml.jinja` -> `mise run self`) | Aggregate Apache-2.0 metadata for `.github/PULL_REQUEST_TEMPLATE.md`; enforced by `reuse lint` and `TestLicensing` | `Matches Ideal` | `G5` |
| `includes/ci.jinja` | `Generator-only` | Single source of `title_types` & `title_scopes` for workflows; validated via `test_render_structure.py` and `test_github_files.py` | `Matches Ideal` | `G4, Q2, T09, T10` |
| `.github/workflows/pr-title.yml` | `Template-managed` (`template/.github/workflows/pr-title.yml.jinja` -> `mise run self`) | Standalone `pr \| title` Conventional Commit check on `ubuntu-slim`; linted by `jactionlint` and `zizmor` | `Matches Ideal` | `G4, Q2, T10` |
| `.github/workflows/pr.yml` | `Template-managed` (`template/.github/workflows/pr.yml.jinja` -> `mise run self`) | `pr \| dco` human-only `Signed-off-by:` check, `pr \| protected paths`, `ci-ok`; linted by `jactionlint` and `zizmor` | `Matches Ideal` | `G7, Q4, G10, T09, T10` |
| `.github/settings.toml` | `Seed-once` (`template/.github/settings.toml.jinja`) + `Derived` labels (`mise run repo:gen`) | Squash `PR_TITLE`/`PR_BODY`, `web_commit_signoff_required`, `ci-ok` + `pr \| title` rulesets, `council` reviews; tested by `test_root_settings_parity` | `Matches Ideal` | `G5, Q3, G7, T10, T16` |
| `.config/mise/tasks/repo/_community.py` | `Template-managed` (`template/.config/mise/tasks/repo/_community.py.jinja` -> `mise run self`) | Renders `.github/CONTRIBUTING.md` `response`, `scopes`, `lifecycle` regions during `repo:gen`; tested by `TestCommunityFiles` | `Matches Ideal` | `T10 -> F1` |
| `.config/mise/tasks/agents/gen` & `AGENTS.md` | `Template-managed` task + `Derived` output (`mise run agents:gen`) | Documents PR title scopes & `Agent Work` in `AGENTS.md`; checked by `agents:verify` and `gen --check` | `Matches Ideal` | `G4, Q2, T01, T06` |
| `defaults/CONTRIBUTING.md.jinja` & `defaults/.github/ISSUE_TEMPLATE/*.jinja` | `Generator-only` (`mise run defaults`) | Organization `.github` defaults (`blank_issues_enabled: true`, split `bug_report` logs/screenshots) | `Matches Ideal` | `G2, Q1` |
| `docs/project/security-baseline.md` | `Seed-once` / `Template-managed` copy (`template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/security-baseline.md.jinja` -> `mise run self`) | OSPS Baseline `v2026.08.28` L1/L2 compliance mapping (`OSPS-GV-03`, `OSPS-DO-02`, `OSPS-LE-01`, `OSPS-QA-03`); checked by `docs:links` & `docs:prose` | `Matches Ideal` | `G6, T10` |
| `docs/concepts/files/contributing-and-pr-experience.md` | `Project-owned` | Published T08 concept essay in `zensical.toml` & `docs/concepts/index.md`; checked by `docs:links`, `docs:prose`, `core:lint` | `Matches Ideal` | `T15, T10, T16 -> F2, F3` |

#### 5. Adoption Summary & Remaining Delta for `markurtz/template`

- **Adopted and verified (`G1`–`G6`, `G9`, `Q1`–`Q4`, `D1.3: B`, `F1`–`F3`):** All seven original Stage B improvements, tightened DCO email regex (`Q4`), root `CHANGELOG.md` no-edit alignment (`D1.3: B`), protected `repo/_community.py` `lifecycle()` fix (`F1`), and the newcomer-focused concept essay rewrite (`F2`–`F3`, aligned with `T01`–`T06`, `T10`, `T15`, `T16`) are live and verified across templates, self-hosted files, `defaults/`, and snapshots.
- **Intentional divergences (`G7`, `G8`/`Q5`, `G10`, `G11`):** In-repo `github-script` DCO enforcement without third-party apps, repo-scoped `labels: ["type:*"]` instead of account-level Issue Types, configurable `Assisted-by:` trailer (`[disclosure]`), and open PR intake with `AI_POLICY.md` + `ai:extractive` instead of explicit vouching or closed external PRs.
- **Remaining delta:** None — zero open follow-ups or unresolved drifts for `T08`.

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write the final `docs/concepts/` essay until the reconciliation decisions below are approved.

### Disposition per Gap

| Gap | Proposed Path Forward | Disposition | Rationale & Cost |
| :--- | :--- | :--- | :--- |
| **G1 — Dead `gh stack` URL** | Update `https://cli.github.com/manual/gh_stack` to `https://github.com/github/gh-stack` in `template/CONTRIBUTING.md.jinja:81` (and clarify `gh` extension). | `Adopt (Change System)` | Fixes an HTTP 404 link in `CONTRIBUTING.md` (`github/gh-stack` `v0.3.0` is the real repo). **Cost:** 1 template + `self` + 4 snapshots; no migration. *(Leave left: broken link on every generated repo.)* |
| **G2 — Bug report screenshots inside `render: shell`** | Split `id: logs` (`render: shell`, logs/output only) from a dedicated optional `id: screenshots` field (`type: upload` or plain `textarea`, per Q1) in `template/.github/ISSUE_TEMPLATE/bug_report.yml.jinja` and `defaults/.github/ISSUE_TEMPLATE/bug_report.yml.jinja`. | `Adopt (Change System)` | GitHub Form Schema explicitly states `render:` disables attachments and Markdown rendering. **Cost:** 2 templates (+ `tests/integration/test_github_files.py:33` if `upload`) + `self` + 4 snapshots; no migration. *(Leave left: contributors cannot attach or render screenshots.)* |
| **G3 — Unwired `agent_intake` `"form"` choice** | Gate `agent-task.yml` on `{% if 'form' in agent_intake %}`, gate `CONTRIBUTING.md.jinja:47` & `SUPPORT.md.jinja:36`, align `agent-task.yml.jinja:7-23` wording with `'label'`/`'mention'`, and update `tests/integration/test_render_structure.py:316-323`. | `Adopt (Change System)` | Honors the existing `copier.yml:436` `"form"` choice and avoids referencing `agent:ready` when `'label'` is disabled. **Cost:** 4 templates + 1 test + `self` + snapshots; defaults unchanged (`form` and `label` are in defaults). *(Leave left: `"form"` option does nothing.)* |
| **G4 — Scope list (`deps-dev`) & `requireScope` prose drift** *(Protected paths)* | Drop unused `deps-dev` from `includes/ci.jinja:57` (per Q2) and align `template/CONTRIBUTING.md.jinja:76`, `template/.github/PULL_REQUEST_TEMPLATE.md.jinja:10`, and `template/.mise/tasks/agents/gen.jinja:496` so prose matches `requireScope: false` + known-scope validation. | `Adopt (Change System)` | Eliminates drift across `ci.jinja`, `_community.py`, `agents:gen`, and docs. **Cost:** 4 source files (**protected:** `.github/workflows/**`, `.mise/tasks/**`, `AGENTS.md`) + `self` + `gen` + 4 snapshots; no migration. *(Leave left: docs contradict CI.)* |
| **G5 — `PR_BODY` squash embeds `PULL_REQUEST_TEMPLATE.md` HTML comment** *(Protected path)* | Move `.github/PULL_REQUEST_TEMPLATE.md` licensing to `template/REUSE.toml.jinja` (`[[annotations]]`, `precedence = "aggregate"`) and remove `{{ managed_html() }}` from `template/.github/PULL_REQUEST_TEMPLATE.md.jinja:5`. | `Adopt (Change System)` | Prevents SPDX/managed HTML comment from being injected into every PR description and copied into git history via `PR_BODY`. **Cost:** 2 templates (**protected:** `REUSE.toml`) + `self` + 4 snapshots; no migration. *(Leave left: HTML comment noise in squash commits.)* |
| **G6 — `security-baseline.md` check names & ruleset claim** | Keep the two-workflow PR title design (`pr-title.yml` + `pr.yml` `title` job; let Renovate bump `action-semantic-pull-request` `v6.1.3` -> `v6.1.4`), and fix `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/security-baseline.md.jinja:66,79` (and root copy via `self`) to name `pr \| dco`, `pr \| title`, and state only `ci-ok` is required by `main` ruleset. | `Adopt (Change System)` | Fixes factual inaccuracies in OSPS compliance docs (`OSPS-LE-01.01`, `OSPS-QA-03.01`) without altering CI behavior. **Cost:** 1 template + `self` + 3 snapshots; no migration. *(Leave left: false ruleset claim in OSPS docs.)* |
| **G7 — DCO enforcement mechanism** | Keep in-repo `github-script` DCO job (`template/.github/workflows/pr.yml.jinja:61-102`) + `web_commit_signoff_required = true` (optionally tighten email regex per Q4). | `Keep (Document Rationale)` | Avoids unmaintained third-party DCO apps (`dcoapp/app` last released 2022) and keeps verified-bot exemption local. **Cost:** `0` if kept (`1` protected `.github/workflows/pr.yml.jinja` edit + snapshots if Q4 tightens regex). |
| **G8 — Issue form labels vs. GitHub Issue Types** | Keep `labels: ["type:*"]` in issue forms; defer `type:` until `repo:apply` can manage account-level Issue Types (see Q5). | `Keep (Document Rationale)` | Keeps issue classification self-contained inside `.github/settings.toml` and immune to account-level renames. **Cost:** `0`. |
| **G9 — Changelog wording in `CONTRIBUTING.md`** | Clarify `template/CONTRIBUTING.md.jinja:74` (`Do not edit CHANGELOG.md: release notes are built from pull request titles and maintained at release time`) so it stays accurate both before and after `RELEASE_PR_ENABLED=true`. | `Adopt (Change System)` | Aligns `CONTRIBUTING.md` with `CHANGELOG.md` and `DEVELOPING.md` without explaining internal feature flags to contributors. **Cost:** 1 file + `self` + 4 snapshots; no migration. |
| **G10 — `Assisted-by:` commit trailer** | Keep `[disclosure]` defaulting to `Assisted-by: <Tool>:<model-id>` (configurable to `"none"`). | `Keep (Document Rationale)` | Even though Linux kernel dropped a mandatory trailer, keeping it configurable gives explicit provenance and powers `agent-bot-fix.md`'s loop guard. **Cost:** `0`. |
| **G11 — Open PR intake vs. `vouch` / closed PRs** | Keep open PR intake with `AI_POLICY.md`, `ai:extractive`, `needs-human`, and `pr \| dco`; document `mitchellh/vouch` and closed external PRs as Stage D alternatives. | `Keep (Document Rationale)` | Preserves low-friction open contributions for template adopters while documenting escalation options for high-spam projects. **Cost:** `0`. |

### Planned Stage C System Changes *(If Any)*

Pending maintainer approval of the gaps and open questions above (paths marked `[PROTECTED]` require explicit maintainer sign-off per `AGENTS.md`):

- [x] **G1:** Update `https://cli.github.com/manual/gh_stack` -> `https://github.com/github/gh-stack` in `template/.github/CONTRIBUTING.md.jinja` and `.github/CONTRIBUTING.md`.
- [x] **G2:** Split `id: logs` (`render: shell`) and `id: screenshots` (`type: textarea` without `render:`) in `template/.github/ISSUE_TEMPLATE/bug_report.yml.jinja` and `defaults/.github/ISSUE_TEMPLATE/bug_report.yml.jinja`.
- [x] **G3:** Rename `template/.github/ISSUE_TEMPLATE/agent-task.yml.jinja` -> `template/.github/ISSUE_TEMPLATE/{% if 'form' in agent_intake %}agent-task.yml{% endif %}.jinja`; update trigger text for `'label'`/`'mention'`; gate Agent Task mentions in `template/.github/CONTRIBUTING.md.jinja` and `template/.github/SUPPORT.md.jinja`; update `tests/integration/test_render_structure.py`.
- [x] **G4 `[PROTECTED: .github/workflows/**, .config/mise/tasks/**, AGENTS.md]`:** Update `includes/ci.jinja` (drop `deps-dev`), `template/.github/CONTRIBUTING.md.jinja`, `.github/CONTRIBUTING.md`, `template/.github/workflows/pr-title.yml.jinja`, `template/.github/PULL_REQUEST_TEMPLATE.md.jinja`, and `template/.config/mise/tasks/agents/gen.jinja` (via maintainer-applied patch) so scope list and optional-vs-required wording match CI.
- [x] **G5 `[PROTECTED: REUSE.toml]`:** Remove `{{ managed_html() }}` from `template/.github/PULL_REQUEST_TEMPLATE.md.jinja` and add `.github/PULL_REQUEST_TEMPLATE.md` to `template/REUSE.toml.jinja` (keeping `PR_BODY` and `## Type of Change` checkboxes).
- [x] **G6:** Fix `pr | dco`, `pr | title`, and `ci-ok` + `pr | title` ruleset wording in `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/security-baseline.md.jinja` and `docs/project/security-baseline.md`.
- [x] **G7 *(Q4)* `[PROTECTED: .github/workflows/**]`:** Tighten DCO email regex (`<[^<>\s]+@[^<>\s]+>`) in `template/.github/workflows/pr.yml.jinja`.
- [x] **G9:** Clarify `CHANGELOG.md` sentence in `template/.github/CONTRIBUTING.md.jinja`.
- [x] Propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`.
- [x] Pass `python:types`, `python:test-unit`, `gen --check`, `docs:links`, `docs:prose` (0 errors on T08 doc), and targeted integration tests (`test_render_structure.py`, `test_github_files.py`, `test_docs_site.py`, `test_root_files.py`; pre-existing dirty-tree failures noted below).

### Open Questions for Maintainer Review

1. **Q1 (for G2 — Bug Report screenshots):** Should `screenshots` use GitHub's native `type: upload` (matches GitHub's current example, though YAML Issue Forms remain marked public preview; requires adding `"upload"` to `FORM_TYPES` in `tests/integration/test_github_files.py:33`) or a plain `type: textarea` without `render:` (supports drag-and-drop Markdown images + captions with zero preview-schema risk)?
   - *Recommendation:* Plain `type: textarea` without `render:` for maximum schema stability and caption flexibility (or `type: upload` if you prefer a dedicated file-picker UI).
2. **Q2 (for G4 — Scope list & enforcement):** Should we remove unused `deps-dev` from `includes/ci.jinja:57` (since Renovate uses `deps` exclusively), and should PR title prose state scopes are optional (matching `requireScope: false` and `release: vX.Y.Z`) rather than changing CI to require scopes?
   - *Recommendation:* Remove `deps-dev` from `includes/ci.jinja:57` and align prose to state scopes are optional (encouraged for block changes, and validated against the known list whenever provided).
3. **Q3 (for G5 — PR template brevity & `PR_BODY`):** Alongside stripping `{{ managed_html() }}` via `REUSE.toml`, should `template/.github/PULL_REQUEST_TEMPLATE.md.jinja` keep `## Type of Change` checkboxes and keep `squash_merge_commit_message = "PR_BODY"`?
   - *Recommendation:* Keep `squash_merge_commit_message = "PR_BODY"` (needed so `## Migration` notes land in git history), and optionally drop `## Type of Change` checkboxes since the Conventional Commit PR title already classifies the change.
4. **Q4 (for G7 — DCO email regex):** Keep `/^Signed-off-by: .+ <.+>$/m` in `template/.github/workflows/pr.yml.jinja:90`, or tighten to `/^Signed-off-by: .+ <[^<>\s]+@[^<>\s]+>$/m`?
   - *Recommendation:* Tighten to require `@` in the angle-bracket address while avoiding strict commit-author email equality (which breaks GitHub noreply setups).
5. **Q5 (for G8 — GitHub Issue Types):** Keep `labels: ["type:*"]` only, or also emit top-level `type: Bug` / `type: Feature` on `bug_report.yml` and `feature_request.yml`?
   - *Recommendation:* Keep `labels: ["type:*"]` only until `repo:apply` can manage account-level Issue Types.

### Sign-Off Record

- **Decision Status:** `Approved` *(`Pending` | `Approved` | `Changes Requested`)*
- **Approved By:** `Mark Kurtz`
- **Date:** `2026-11-25`
- **Notes:** `Approved G1–G6 and G9 = Adopt; G7, G8, G10, G11 = Keep; Q1 = plain type: textarea without render:; Q2 = drop deps-dev & align prose to requireScope: false; Q3 = keep PR_BODY & Type of Change checkboxes; Q4 = tighten DCO email regex to require @; Q5 = keep labels: ["type:*"] only. Explicit approval granted for protected paths in G4, G5, and G7 (Q4). No migration/backwards-compat pathways needed (repo unreleased); update PRD T08 row. Note post-T01 path moves (CONTRIBUTING.md -> .github/CONTRIBUTING.md, SUPPORT.md -> .github/SUPPORT.md, .mise/tasks/ -> .config/mise/tasks/).`

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:** `Uncommitted local edits on main (dirty working tree at preflight); maintainer applied t08-agents-gen.patch to template/.config/mise/tasks/agents/gen.jinja.`
- **Checks Run:**
  - `mise run self && mise run gen && mise run format && mise run snapshots`: exited `0` (refreshed `general`, `minimal`, `polyglot`, and `python` snapshots; `mise run snapshots` re-run after `security-baseline.md.jinja` edit).
  - `mise run gen --check`: exited `0`.
  - `mise run format && mise run check`: `python:types` passed (`All checks passed!`); `python:test-unit` passed (`237` passed); `core:lint` exited `1` only on `11` pre-existing Markdown issues in other `plans/research/*.md` files (`0` issues in T08 files); `python:lint` exited `1` only on `2` pre-existing issues in `tests/integration/test_render_structure.py:906` and `tests/unit/test_developing_links.py:78`.
  - `mise run self --check`: failed on pre-existing format-vs-render mismatch on `.config/mise/tasks/repo/_readme.py` (`template/.config/mise/tasks/repo/_readme.py.jinja` untouched by T08).
  - `uv run pytest tests/integration/test_render_structure.py tests/integration/test_github_files.py tests/integration/test_docs_site.py tests/integration/test_root_files.py`: `7335 passed, 2489 skipped, 0 failed`; `135` setup errors on `pairwise-43` caused by a parallel task's transient `plans/research/16-protected-edits.patch` during `git add -A`.

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/files/contributing-and-pr-experience.md` *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, [PRD](../docs-deep-dives-prd.md) `T08` row (`Done`, updated heading/sources/pillars); no `accept.txt` additions needed
- **Verification Results:**
  - [x] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`)
  - [x] Targeted formatting/unit/type/gen checks passed (`mise run format` / `python:types` / `python:test-unit` / `gen --check`; `mise run check` pre-existing errors noted above)
  - [x] `mise run docs:links && mise run docs:prose` (`zensical build --clean --strict`: `No issues found`; `lychee` across `site/`: `8885` total, `7998` OK, `0` Errors; Vale: `0` errors on `contributing-and-pr-experience.md`, `12` pre-existing errors in `docs/DEVELOPING.md`)
  - [x] `mise run self` and `mise run snapshots` synced (`self --check` pre-existing `_readme.py` drift noted above)

### Post-Completion Verification Audit & Issues Log *(Review Gate)*

#### 1. Gap & Decision Verification (`G#` / `Q#` vs. Live Repo)

| ID | Approved Decision | Live Disk Verification | Status | Notes / Cross-Task Ref |
| :--- | :--- | :--- | :--- | :--- |
| **G1** | Fix dead `gh stack` URL -> `https://github.com/github/gh-stack` | `template/.github/CONTRIBUTING.md.jinja:82` and `.github/CONTRIBUTING.md:82` both link `https://github.com/github/gh-stack` with `"extension"`. | `Verified` | Preserved across `T01` `.github/` move. |
| **G2 / Q1** | Split `id: logs` (`render: shell`) from optional `id: screenshots` (plain `textarea` without `render:`) | `template/.github/ISSUE_TEMPLATE/bug_report.yml.jinja:66-80`, `.github/ISSUE_TEMPLATE/bug_report.yml:64-78`, and `defaults/.github/ISSUE_TEMPLATE/bug_report.yml.jinja:58-67` split `logs` and `screenshots`; `tests/integration/test_render_structure.py:372-376` asserts both. | `Verified` | No `render:` on `screenshots`. |
| **G3** | Gate `agent-task.yml` & guide links on `'form' in agent_intake`; align trigger text to `'label'`/`'mention'` | Conditional filename `template/.github/ISSUE_TEMPLATE/{% if 'form' in agent_intake %}agent-task.yml{% endif %}.jinja` exists and old `agent-task.yml.jinja` is deleted; `template/.github/CONTRIBUTING.md.jinja:47-49`, `template/.github/SUPPORT.md.jinja:36-38`, `.github/ISSUE_TEMPLATE/agent-task.yml:13`, and `tests/integration/test_render_structure.py:377-420` all match. | `Verified` | Default answers include both `form` and `label`. |
| **G4 / Q2** | Drop `deps-dev` from `includes/ci.jinja`; align PR title prose to `requireScope: false` | `includes/ci.jinja:59`, `.github/workflows/pr-title.yml:52-59`, `template/.github/CONTRIBUTING.md.jinja:77`, `template/.github/PULL_REQUEST_TEMPLATE.md.jinja:9`, and `template/.config/mise/tasks/agents/gen.jinja:548-550` omit `deps-dev` and document optional known scopes (`requireScope: false`). | `Verified with Cross-Task Drift (F1)` | `T10` split `pr \| title` out of `ci-ok`, leaving `repo/_community.py` `lifecycle()` stale (`F1`). |
| **G5 / Q3** | Remove `{{ managed_html() }}` from PR template; add aggregate `REUSE.toml` entry; keep `PR_BODY` & `Type of Change` | `template/.github/PULL_REQUEST_TEMPLATE.md.jinja:1-85` and `.github/PULL_REQUEST_TEMPLATE.md:1-80` start with `<!-- Thanks for contributing...`, omit SPDX headers, and keep `## Type of Change`; `template/REUSE.toml.jinja:36` and `REUSE.toml:34` include `.github/PULL_REQUEST_TEMPLATE.md`; `.github/settings.toml:26` sets `PR_BODY`. | `Verified` | Checked by `test_issue_forms` and `reuse lint`. |
| **G6** | Keep standalone `pr-title.yml` (`action-semantic-pull-request` updated by Renovate); fix `security-baseline.md` check names & ruleset claim | `docs/project/security-baseline.md:21,62,75` and `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/security-baseline.md.jinja:25,66,79` accurately list `pr \| dco`, `pr \| title`, and `ci-ok` + `pr \| title` in `main` ruleset; `includes/ci.jinja:18` pins `v6.1.3`. | `Verified (Evolved by T10)` | `T10` later added `pr \| title` as a second required check alongside `ci-ok`; both doc templates already reflect this. |
| **G7 / Q4** | Keep in-repo DCO check + `web_commit_signoff_required = true`; tighten email regex to require `@` | `template/.github/workflows/pr.yml.jinja:97` and `.github/workflows/pr.yml:95` enforce `/^Signed-off-by: .+ <[^<>\s]+@[^<>\s]+>$/m` with verified `[bot]` exemption; `.github/settings.toml:30` sets `web_commit_signoff_required = true`. | `Verified` | Upgraded to `ubuntu-slim` and `actions/github-script@v9.0.0` by `T09`/`T10`. |
| **G8 / Q5** | Keep `labels: ["type:*"]` in issue forms instead of GitHub Issue Types | `bug_report.yml:6`, `feature_request.yml:6`, `question.yml:7` use `labels: ["type:*"]`; `agent-task.yml` omits `labels:`. | `Verified (Intentional Divergence)` | Validated by `test_github_files.py::TestIssueForms`. |
| **G9** | Clarify `CHANGELOG.md` instruction in `CONTRIBUTING.md` | `template/.github/CONTRIBUTING.md.jinja:75` states `"Do not edit CHANGELOG.md: release notes are built from pull request titles and maintained at release time."` | `Verified` | Root `.github/CONTRIBUTING.md:74` intentionally retains generator `[Unreleased]` + Copier migration instructions. |
| **G10** | Keep configurable `[disclosure]` (`Assisted-by: <Tool>:<model-id>`) | `.github/CONTRIBUTING.md:92`, `.github/PULL_REQUEST_TEMPLATE.md:50-55`, `.github/workflows/pr.yml:101-104`, and `template/.config/mise/tasks/agents/gen.jinja:551-552` preserve `Assisted-by:` disclosure and `Co-authored-by:` warnings. | `Verified (Intentional Divergence)` | Matches `AI_POLICY.md`. |
| **G11** | Keep open PR intake with `AI_POLICY.md`, `ai:extractive`, and `needs-human` | `template/.github/CONTRIBUTING.md.jinja:20-23`, `.github/workflows/pr.yml:111-145`, and `template/.config/mise/tasks/repo/gen.jinja` preserve open intake + guardrails (`ai:extractive` checked by `test_labels_used_by_workflows_exist`). | `Verified (Intentional Divergence)` | Escalation options (`vouch`, closing PRs) remain doc-only. |

#### 2. Concept Doc Alignment Check (`docs/concepts/files/contributing-and-pr-experience.md`)

- **Frontmatter, Portable Markdown & Site Wiring:** Valid YAML frontmatter, Apache-2.0 SPDX header, zero `<!-- TEMPLATE:` markers, zero `!!!`/`???`/`===`/`# (N)!` admonitions, core `flowchart LR` Mermaid diagram with quoted labels only (lines `41-49`), and wired into `zensical.toml:58` and `docs/concepts/index.md:31`.
- **Live Build, Links & Prose Checks (`2026-11-27`):** `mise run docs:links && mise run docs:prose` exited `0` (`zensical build --clean --strict`: `No issues found`; `lychee`: `10416` total, `9266` OK, `0` Errors; Vale: `0` errors, `0` warnings, `0` suggestions across `62` files).
- **Factual Alignment Breakdown:**
  - `Lines 13-36` (Scope, standards `OSPS Baseline v2026.08.28`, `Security Insights v2.2.0`, GitHub Form Schema, DCO `1.1`, Linux AI policy, ecosystem references): **Aligned** with Stage A sources.
  - `Lines 51-58` (Scoped `.github/CONTRIBUTING.md`, `response`, `scopes`), `Lines 61-74` (`github/gh-stack`, `defaults/CONTRIBUTING.md.jinja`, YAML Issue Forms table & tests), `Lines 76-88` (`PR_BODY`, `REUSE.toml`, `includes/ci.jinja`, `pr-title.yml`, `pr \| dco` regex, `web_commit_signoff_required`), and `Lines 90-103` (Trade-offs & escalation warning): **Aligned** with live files on disk.
  - `Line 59` (`lifecycle` region summary): **Drift detected (`F2` — from `T15`).** Still states ``365/14 days for issues``, whereas `template/.github/workflows/maintenance.yml.jinja:152-153` and `.github/workflows/maintenance.yml:182-183` now set `days-before-issue-close: -1` (label-only, never auto-closed) and `.github/CONTRIBUTING.md:103` renders ``marked `stale` (never auto-closed)``.
  - `Lines 78, 107` (Cross-links & `council` rulesets): **Minor polish (`F3` — from `T10`/`T15`/`T16`).** `## See Also and References` does not yet link the now-published `T10` (`ci-pipeline-and-pr-checks.md`), `T15` (`scheduled-hygiene-and-security-workflows.md`), and `T16` (`github-settings-and-bots-app.md`) essays; `template/.github/settings.toml.jinja:188,204` also now adds `council` PR review ruleset fields (`required_approving_review_count = 1`, `require_code_owner_review = true`, `dismiss_stale_reviews_on_push = true`, `required_review_thread_resolution = true`).

#### 3. Cross-Task Changes, Regressions & Issues Surfaced

- **`T01` (Repository Layout):** Relocated `CONTRIBUTING.md`, `SUPPORT.md`, and `AI_POLICY.md` under `.github/`, `DEVELOPING.md` at `.` (via `T05`), and `.mise/tasks/` under `.config/mise/tasks/`. All T08 changes (`G1`–`G5`, `G9`) survived cleanly; historical Stage B tables above reflect pre-`T01` paths while the Blueprint & Verification sections reflect verified live paths.
- **`T09` & `T10` (Actions Hardening & Staged CI Pipeline):** Promoted `pr | title` (`pr-title.yml`) out of `pr.yml` into an independent required ruleset check alongside `ci-ok` in `.github/settings.toml:135,147` and `docs/project/security-baseline.md`, switched `pr-title.yml` / `pr | dco` to `ubuntu-slim`, upgraded `actions/github-script` to `v9.0.0`, and bumped `actions/labeler@v7.0.0` / `actions/stale@v11.0.0`. **Surfaced drift `F1`:** `.config/mise/tasks/repo/_community.py:240` (from `template/.config/mise/tasks/repo/_community.py.jinja:242`) still emits `"mark it ready once `ci-ok` passes; it includes the title check."`
- **`T12` & `T14` (Agent Workflows & Dependency Automation):** Gated `agent-changelog.md` on `'changelog' in agent_intake`, added `agent-docs-sync.md`, and replaced `renovate.yml` with `dependencies.yml` (`dependency_updater`). No regression to T08 forms, PR templates, or `includes/ci.jinja` `title_scopes`.
- **`T15` (Scheduled Hygiene & Security):** Changed `maintenance.yml` `stale` job to `days-before-issue-close: -1` (never auto-closed), `only-pr-labels: waiting-on-author`, `exempt-draft-pr: true`, `exempt-all-assignees: true`, `exempt-all-milestones: true`, and updated `repo/_community.py` `lifecycle()` accordingly. **Surfaced drift `F2`:** `docs/concepts/files/contributing-and-pr-experience.md:59` still says `365/14` days for issues.
- **`T16` (Settings as Code, Rulesets & Labels):** Added `council` PR review rulesets (`template/.github/settings.toml.jinja:188,204`) and `sync-labels: true` in `pr-report.yml`; optional documentation cross-link tracked in `F3`.
- **Live Repo Verification Baseline (`2026-11-27`):** `mise run self --check` (`self-hosted files are current`), `mise run gen --check` (exit `0`), `mise run format --check` (`No issues found in 138 files`, `59 files already formatted`), `mise run core:lint` (exit `0`, `651 OK`, `0 Errors`), `mise run docs:links` (`No issues found`, `9266 OK`, `0 Errors`), and `mise run docs:prose` (`0 errors, 0 warnings, 0 suggestions in 62 files`). *(Previously recorded `2026-11-25` pre-existing dirty-tree `self`, `lint`, and Vale failures have all been resolved.)*
- **Non-blocking observations:** `includes/ci.jinja:18` pins `amannn/action-semantic-pull-request` at `v6.1.3` vs. `v6.1.4` (intentionally left for Renovate per `G6`); `gh-aw` emits 1 pre-existing warning on `.github/workflows/agent-issue.md` lacking `concurrency.job-discriminator` during `gen --check` (tracked outside T08).

#### 4. Follow-Up Fixes & Turn 2 Implementation Status

**System / Template Fixes:**

- [x] **`D1.3: B` *(Root `.github/CONTRIBUTING.md:74`)*:** Updated `.github/CONTRIBUTING.md:74` to adopt `"Do not edit CHANGELOG.md: release notes are built from pull request titles and maintained at release time."` while preserving the generator Copier migration + **Migrations** PR note.
- [x] **`F1` / `D4.1: A` *(Done — Applied & Propagated)*:** Maintainer applied [`t08-community-lifecycle.patch`](file:///Users/markkurtz/.gemini/antigravity/brain/ba2580f9-d856-4af0-b313-eca26f3987c3/scratch/t08-community-lifecycle.patch) to `template/.config/mise/tasks/repo/_community.py.jinja:242` (`"1. **Checks:** mark it ready once \`ci-ok\` and \`pr | title\` pass."`) and `tests/integration/test_github_files.py:1260-1261`, then propagated via `mise run self && mise run gen && mise run format && mise run snapshots` (updating `.config/mise/tasks/repo/_community.py:240`, `.github/CONTRIBUTING.md:100`, and all four `tests/snapshots/` renders).

**Concept Doc & Cross-Doc Updates:**

- [x] **`F2` / `D4.2: A` *(Done)*:** Rewrote `docs/concepts/files/contributing-and-pr-experience.md` around general architecture, newcomer rationale, adopting-elsewhere / expanding-internally guidance, and T15's label-only stale policy (`365` days, `days-before-issue-close: -1`).
- [x] **`F3` / `D4.3: A` *(Done)*:** Added reciprocal cross-links to `T01`–`T06`, `T10`, `T15`, and `T16` essays, added `council` ruleset coverage, updated [the `developing` concept doc](../../docs/concepts/files/developing.md) reciprocal link, and refreshed [Concepts Hub](../../docs/concepts/index.md).

#### 5. Verification Sign-Off Record

- **Verification Status:** `Verified Clean` *(`Pending Review` | `Verified Clean` | `Follow-Up Approved`)*
- **Audited On:** `2026-11-28`
- **Reviewed / Approved By:** `Mark Kurtz` (`2026-11-28`)
- **Decision / Notes:** `Verified clean post-patch (2026-11-28): all locked T08 Turn 2 decisions (D1.1–D4.3, including D1.3: B, F1/D4.1: A via t08-community-lifecycle.patch + self/gen/format/snapshots, F2/D4.2: A, F3/D4.3: A, newcomer concept doc rewrite, and T01–T06 alignment) are implemented, propagated across snapshots, and verified green.`

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
