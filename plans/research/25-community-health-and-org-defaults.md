<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T25` — Community Health Files & Organization Defaults

- **Task ID:** `T25` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/files/community-health-and-org-defaults.md`
- **Priority / Scope:** `P2` · `R+O+Gen`
- **Current Stage:** `Done (Stages A–D Verified)` *(Turn 1 `D1.1`–`D4.4`, `S1`–`S5`, and Round 2 `C1`–`C6: A` approved `2026-11-29`; all Stage C system changes including protected `.config/mise/tasks/repo/` edits applied and propagated via `self`/`gen`/`snapshots`; Stage D concept doc and sibling syncs verified)*
- **Implementor:** `Antigravity`
- **Reviewer / Decision Sign-Off:** `Maintainer (DECISIONS: T25 + DECISIONS: T25-R2 on 2026-11-29)`

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

<!-- REUSE-IgnoreStart -->
1. **Adopt an enforceable Code of Conduct with explicit private reporting and isolated licensing:** Modern projects adopt a maintained, widely understood Code of Conduct early ([Open Source Guides](https://opensource.guide/code-of-conduct/)) with a named private reporting channel rather than public issue trackers. [Contributor Covenant 3.0](https://www.contributor-covenant.org/version/3/0/code_of_conduct/) (released `2025-07-28`, CC-BY-SA-4.0) replaces punitive enforcement language with a restorative-justice *"Addressing and Repairing Harm"* ladder and removes the `[NOTE: ...]` placeholders only when communities customize reporting and enforcement. Because CC-BY-SA-4.0 is share-alike and incompatible with relicensing under Apache-2.0, REUSE-compliant repositories isolate `CODE_OF_CONDUCT.md` with its own `SPDX-License-Identifier: CC-BY-SA-4.0` header and ship `LICENSES/CC-BY-SA-4.0.txt`.
<!-- REUSE-IgnoreEnd -->
2. **Route support requests intentionally before they reach the bug tracker:** GitHub automatically surfaces `SUPPORT.md` (from `.github/`, root, or `docs/`) in the right-hand "Helpful Resources" sidebar on the new-issue page ([GitHub Support Resources Docs](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/adding-support-resources-to-your-project)). Pairing `SUPPORT.md` with `.github/ISSUE_TEMPLATE/config.yml` (`blank_issues_enabled: false` and structured `contact_links`) routes Q&A, security reports, and docs lookups away from unstructured bug issues ([GitHub Issue Template Config Docs](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/configuring-issue-templates-for-your-repository)), while satisfying [OpenSSF OSPS Baseline `v2026.08.28`](https://github.com/ossf/security-baseline/blob/main/baseline/OSPS-DO.yaml) `OSPS-DO-02.01` (defect reporting) and informing Maturity 3 `OSPS-DO-04.01`/`OSPS-DO-05.01` (support scope and security update duration).
3. **Treat `ACCESSIBILITY.md` as a first-class community health contract:** Following [W3C WAI Accessibility Statement guidance](https://www.w3.org/WAI/planning/statements/) and GitHub's `2026-11-05` [first-class `ACCESSIBILITY.md` launch](https://github.blog/open-source/maintainers/accessibility-statements-now-have-a-home-on-github/), repositories publish plain-language statements documenting priorities, supported environments, known barriers with workarounds, contributor/coding-agent expectations, and barrier-reporting paths that do not require disability disclosure, screenshots, or recordings. Crucially, statements must distinguish an aspirational [WCAG 2.2](https://www.w3.org/TR/WCAG22/) Level AA target from a verified conformance claim (which requires a scoped evaluation date, method, and evaluator), and CLI tools should document [`NO_COLOR`](https://no-color.org/) behavior alongside screen-reader-friendly output.
4. **Keep maturity-dependent files (`ROADMAP.md`, `ADOPTERS.md`, `FUNDING.yml`) opt-in and verifiable:** Empty roadmaps, empty adopter tables, and placeholder funding links signal abandonment rather than rigor. Repositories only emit `ROADMAP.md` and `ADOPTERS.md` when ready to maintain them—anchoring roadmaps to live issue trackers/milestones with a documented change process ([CNCF Graduation Criteria](https://github.com/cncf/toc/blob/main/.github/ISSUE_TEMPLATE/template-graduation-application.md)), accepting adopter additions via pull request ([CLOMonitor Checks](https://github.com/cncf/clomonitor/blob/main/docs/checks.md)), and keeping `.github/FUNDING.yml` project-owned so maintainers can use any of [GitHub's 12 supported funding platforms](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/displaying-a-sponsor-button-in-your-repository). When present, machine-readable manifests such as [OpenSSF Security Insights `v2.2.0`](https://github.com/ossf/security-insights/blob/v2.2.0/spec/schema.md) index `roadmap`, `funding`, `code-of-conduct`, and `support-policy`.
5. **Centralize baseline fallbacks in a public `<owner>/.github` repository without polluting repo clones:** GitHub's [default community health files mechanism](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/creating-a-default-community-health-file) serves fallback files from a public `<owner>/.github` repository to every repository owned by that user or organization (regardless of destination repository visibility) without appearing in downstream git histories, clones, or published packages. Effective setups enforce strict path placement (`.github/FUNDING.yml`, `.github/VULNERABILITY_REPORT.yml`, `.github/ISSUE_TEMPLATE/`, `.github/DISCUSSION_TEMPLATE/`) and avoid relying on non-default issue labels that do not exist in destination repositories.

### Authoritative Specifications, Standards & Frameworks

- **[GitHub Docs: Creating a default community health file](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/creating-a-default-community-health-file)** *(accessed `2026-11-24`)* — Defines the 9 supported default types in a **public** `<owner>/.github` repo (`ACCESSIBILITY.md`, `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `.github/DISCUSSION_TEMPLATE`, `.github/FUNDING.yml`, `.github/ISSUE_TEMPLATE` incl. PR templates and `config.yml`, `SECURITY.md`, `.github/VULNERABILITY_REPORT.yml`/`.yaml`, `SUPPORT.md`). Precedence is `.github/` -> root -> `docs/` locally, then the same order in `<owner>/.github`. Defaults apply to all owned repos regardless of destination visibility. `LICENSE` cannot be defaulted, any label referenced by default issue templates must exist in both `.github` and target repos, and defining any valid file inside a local `.github/ISSUE_TEMPLATE/` folder overrides the entire default `.github/ISSUE_TEMPLATE/` folder.
- **[GitHub Docs: Adding an accessibility page to your repository](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/adding-an-accessibility-page-to-your-repository)** & **[GitHub Blog: Accessibility statements now have a home on GitHub](https://github.blog/open-source/maintainers/accessibility-statements-now-have-a-home-on-github/)** *(published `2026-11-05`, accessed `2026-11-24`)* — Recognizes `ACCESSIBILITY.md` in `.github/`, root, or `docs/` (and via `<owner>/.github` inheritance), surfaces an **Accessibility** tab on the repo overview + link in **About**, provides a starter under **Insights > Community Standards**, and adds a default `accessibility` issue label on new repos.
- **[GitHub Docs: Displaying a sponsor button in your repository](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/displaying-a-sponsor-button-in-your-repository)** *(accessed `2026-11-24`)* — Requires `.github/FUNDING.yml` on the default branch plus **Sponsorships** enabled in repository Settings > General > Features. Supports 12 keys: `community_bridge`, `github` (1 org or up to 4 users), `issuehunt`, `ko_fi`, `liberapay`, `open_collective`, `patreon`, `tidelift`, `polar`, `buy_me_a_coffee`, `thanks_dev` (`u/gh/USERNAME`), and `custom` (up to 4 URLs; quote URLs containing `:`). Prohibits advertising, political, or non-OSS charity links.
- **[GitHub Docs: Adding support resources](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/adding-support-resources-to-your-project)**, **[About community profiles](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/about-community-profiles-for-public-repositories)**, **[Adding a code of conduct](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/adding-a-code-of-conduct-to-your-project)**, **[Configuring issue templates](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/configuring-issue-templates-for-your-repository)**, **[Discussion category forms](https://docs.github.com/en/discussions/managing-discussions-for-your-community/creating-discussion-category-forms)**, & **[Customizing your organization's profile](https://docs.github.com/en/organizations/collaborating-with-groups-in-organizations/customizing-your-organizations-profile)** *(accessed `2026-11-24`)* — Specifies sidebar placement of `SUPPORT.md`; Community Standards checklist rules (any non-empty CoC that does not disclaim having one; `.yml` issue forms need `name:` and `description:`); `blank_issues_enabled: false` (Write+ roles still see *"Maintainers only"* Blank issue); alphanumeric ordering of `.github/ISSUE_TEMPLATE/*` (YAML forms before Markdown); `.github/DISCUSSION_TEMPLATE/` (polls excluded); and org profile READMEs (`<org>/.github/profile/README.md` public vs `<org>/.github-private/profile/README.md` members-only).
- **[Contributor Covenant `3.0`](https://www.contributor-covenant.org/version/3/0/code_of_conduct/)** *(canonical Markdown [`code_of_conduct.md`](https://www.contributor-covenant.org/version/3/0/code_of_conduct/code_of_conduct.md); released `2025-07-28` per [OES Announcement](https://ethicalsource.dev/blog/contributor-covenant-3), `2026-05` [OES Retrospective](https://ethicalsource.dev/blog/power-of-consensus))* — Licensed `CC-BY-SA-4.0`. Replaces `2.1`'s punitive ladder with *"Encouraged Behaviors"*, *"Restricted Behaviors"*, *"Other Restrictions"* (including failing to credit sources), and *"Addressing and Repairing Harm"* (Warning -> Temporarily Limited Activities -> Temporary Suspension -> Permanent Ban), with two `[NOTE: ...]` customization points. Supersedes **[Contributor Covenant `2.1`](https://www.contributor-covenant.org/version/2/1/code_of_conduct/)** *(tagged `2021-08-04`)*.
- **[W3C WCAG `2.2`](https://www.w3.org/TR/WCAG22/)** *(W3C Recommendation `2024-12-12`)* & **[W3C WAI: Developing an Accessibility Statement](https://www.w3.org/WAI/planning/statements/)** *(accessed `2026-11-24`)* — Defines Level A/AA/AAA success criteria and accessibility statement essentials (commitment, standard applied, contact info) plus advisable elements (plain-language known limitations, workarounds, measures taken, tested environments, review date).
- **[`NO_COLOR` Informal Standard](https://no-color.org/)** *(proposed `2017`, last updated `2026-11-03`)* — CLI software emitting ANSI color by default should suppress ANSI color whenever `NO_COLOR` is present and non-empty (overridable by explicit user config or CLI flags).
- **[OpenSSF OSPS Baseline `v2026.08.28`](https://github.com/ossf/security-baseline/blob/main/baseline/OSPS-DO.yaml)** *(released `2026-08-28`, `OSPS-DO.yaml` and [`OSPS-GV.yaml`](https://github.com/ossf/security-baseline/blob/main/baseline/OSPS-GV.yaml))* — `OSPS-DO-02.01` (Maturity 1–3: defect reporting guide), `OSPS-DO-04.01` (Maturity 3: support scope & duration, explicitly citing `SUPPORT.md`), `OSPS-DO-05.01` (Maturity 3: when releases stop receiving security fixes), and `OSPS-GV-02.01` (Maturity 1–3: public discussion mechanisms).
- **[OpenSSF Security Insights `v2.2.0`](https://github.com/ossf/security-insights/blob/v2.2.0/spec/schema.md)** *(released `2026-01-31`)* — Standardizes `project.roadmap`, `project.funding`, `project.documentation.code-of-conduct`, and `project.documentation.support-policy`.
- **[CNCF TOC Graduation Criteria (`v1.6`)](https://github.com/cncf/toc/blob/main/.github/ISSUE_TEMPLATE/template-graduation-application.md)**, **[Incubation Criteria (`v1.6`)](https://github.com/cncf/toc/blob/main/.github/ISSUE_TEMPLATE/template-incubation-application.md)**, & **[CNCF CLOMonitor Checks](https://github.com/cncf/clomonitor/blob/main/docs/checks.md)** — Require a public roadmap + roadmap change process, verified adopters (5–7 interviews), Code of Conduct cross-linked from governance, and public communication channels; CLOMonitor scans `adopters*`/`users*`, `roadmap*`, `code*of*conduct*` (including `.github` repo fallback), and GitHub Discussions.
- **Accessibility Legal Baselines:** **[European Accessibility Act — Directive (EU) 2019/882](https://eur-lex.europa.eu/eli/dir/2019/882/oj)** *(applicable from `2025-06-28`)* and **[US DOJ ADA Title II Web Rule Fact Sheet](https://www.ada.gov/resources/2024-03-08-web-rule/)** *(published `2024-04-24` requiring WCAG 2.1 AA; Interim Final Rule published `2026-04-20` extending compliance dates to `2027-04-26` for >=50,000 population and `2028-04-26` for <50,000 / special districts)*.
- **Current State of Repository Tooling & Standards (`2026-11-24`):** `markurtz/template` adopts current upstream specs—Contributor Covenant `3.0`, WCAG `2.2` AA, `NO_COLOR`, OSPS Baseline `v2026.08.28`, Security Insights `v2.2.0`, and Jinja2 via `template-tools defaults`. No upstream standard in T25 is deprecated; however, `defaults/` has not yet added GitHub's `2026-11-05` `ACCESSIBILITY.md` default and `defaults/` docs still misstate GitHub's visibility scope.

### Common Production Setups & Trade-Off Patterns

| Domain | Approach / Pattern | Strengths | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- | :--- |
| **Code of Conduct** | **Contributor Covenant 3.0 verbatim (`CC-BY-SA-4.0`)** *(used here)* | Current restorative-justice framework; clear behavior categories; REUSE-clean via separate SPDX + `LICENSES/` | Longer than stub links; relies on maintainer GitHub profile contact when `conduct_contact` is empty | Independent and multi-repo templates wanting a complete, ready-to-enforce CoC |
| **Code of Conduct** | **Contributor Covenant 2.1** (e.g., `astral-sh/.github`) or **Mozilla CPG** | CC 2.1 is universally recognized; Mozilla CPG (`CC-BY-SA`) offers deeper scenario examples and appeals | CC 2.1 uses an older punitive ladder; Mozilla CPG requires heavier project-specific adaptation | Projects standardized on CC 2.1 or Mozilla-aligned governance |
| **Code of Conduct** | **External URL stub** (e.g., `django/.github`, `kubernetes`, `nodejs/.github`) | Single central policy across org repos and websites; zero text duplication | Breaks offline reading; shifts accountability off repo maintainers unless org team exists | Foundations with dedicated central Code of Conduct committees |
| **Support Routing** | **Conditional `SUPPORT.md` + `config.yml` + Discussions or `question.yml`** *(used here)* | Works cleanly whether Discussions are off or on; blocks blank issues while keeping `question.yml` structured | Requires regenerating files if Discussions are toggled later; `SUPPORT.md` prose varies with `minimal` vs `docs` | Templates supporting both small solo repos and larger discussion-driven communities |
| **Support Routing** | **Discussions-only `config.yml` (`blank_issues_enabled: false`)** (e.g., `fastapi/fastapi`) or **External Q&A** (e.g., `kubernetes`) | Eliminates Q&A issues entirely; routes users straight to categorized Discussions or Stack Overflow/Slack | Discussions-only requires active category curation; external chat silos lose searchable GitHub history | High-volume frameworks with dedicated community moderators |
| **Accessibility** | **Concise `ACCESSIBILITY.md` keyed to enabled UI/CLI/docs blocks** *(used here)* | Zero irrelevant boilerplate; ships in every size; surfaces in GitHub's Nov 2026 Accessibility tab | Current template lacks target-vs-conformance disclaimer, contributor checklist, and review date | Polyglot templates spanning docs, web, desktop, and CLI surfaces |
| **Accessibility** | **Detailed barrier & config guide** (e.g., `cli/cli`, [Open Source Accessibility Toolkit](https://github.com/open-source-accessibility/accessibility-toolkit/blob/main/ACCESSIBILITY.md)) | Gives assistive-tech users exact flags (`GH_ACCESSIBLE_PROMPTER`), workarounds, and contributor testing gates | High maintenance burden if hand-written per small library without a dedicated a11y team | End-user GUIs, CLIs, and design systems with active assistive-tech users |
| **Roadmap & Adopters** | **Opt-in `_skip_if_exists` `ROADMAP.md` + `ADOPTERS.md`** *(used here)* | Avoids empty boilerplate on new repos; preserves project edits across `copier update`; syncs to docs site | Couples both files to one `roadmap` toggle; new repos default to GitHub Milestones only | General templates balancing lean defaults with CNCF-style maturity files |
| **Roadmap & Adopters** | **Cadence + Milestones doc** (e.g., `argoproj/argo-cd` `docs/roadmap.md`) + `USERS.md` | Avoids stale dated promises while documenting release governance and production adopters | Harder to parse as a quick root `ROADMAP.md`; `USERS.md` requires manual PR curation | Mature CNCF or enterprise-adopted projects |
| **Org Defaults** | **Rendered `<owner>/.github` repo via `defaults/`** *(used here)* | Single source of truth for non-template repos; invisible in downstream clones/packages; shares CC 3.0 template | Must be synced manually to `<owner>/.github`; local `.github/ISSUE_TEMPLATE/` completely replaces org templates | Owners/orgs maintaining a mix of template and non-template repos |
| **Org Defaults** | **Per-repo Copier sync only** or **Ultra-minimal `.github`** (e.g., `rust-lang/.github`) | Zero hidden inheritance surprises; `rust-lang/.github` keeps only `SECURITY.md` central | Unmanaged repos lack CoC, support, and bug forms entirely | Small portfolios of homogeneous template repos or decentralized foundations |

### Real-World Ecosystem Benchmark (10 Active OSS Repositories, Read Directly on `2026-11-24`)

| Repository | Branch | Community Health & Org Defaults Observed | Notable Practice or Pitfall |
| :--- | :---: | :--- | :--- |
| [`nodejs/.github`](https://github.com/nodejs/.github) | `main` | `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `SECURITY.md`, `README.md`, `profile/`, `.github/FUNDING.yml` (`github: nodejs`, `open_collective: nodejs`) | Places `FUNDING.yml` correctly inside `.github/` and delegates CoC text to `nodejs/admin`. |
| [`kubernetes/.github`](https://github.com/kubernetes/.github) & [`kubernetes/kubernetes`](https://github.com/kubernetes/kubernetes) | `master` | Org `.github` has `SECURITY.md`, `SECURITY_CONTACTS`, `OWNERS`, `README.md`; main repo has root `SUPPORT.md` + `code-of-conduct.md` | `SUPPORT.md` explicitly declares GitHub is not for support and routes users to Stack Overflow + Slack. |
| [`astral-sh/.github`](https://github.com/astral-sh/.github) | `main` | `CODE_OF_CONDUCT.md` (Contributor Covenant 2.1), `AI_POLICY.md`, `SECURITY.md` | Minimal 3-file org default baseline paired with modern `AI_POLICY.md`. |
| [`django/.github`](https://github.com/django/.github) | `main` | `CODE_OF_CONDUCT.md` (stub), `DEI.md`, `profile/`, `README.md`, `assets/` | Pairs `profile/` org README with `DEI.md` and a 3-line CoC pointer to `djangoproject.com/conduct/`. |
| [`cli/cli`](https://github.com/cli/cli) | `trunk` | `.github/ACCESSIBILITY.md` (10.4 KB), `.github/CODE-OF-CONDUCT.md`, `.github/VULNERABILITY_REPORT.yml`, `.github/ISSUE_TEMPLATE/config.yml` | Gold-standard `ACCESSIBILITY.md` (CLI flags, screen-reader workarounds, contributor gates); `config.yml` routes Q&A to Discussions/forum and security to HackerOne/GHSA. |
| [`argoproj/argo-cd`](https://github.com/argoproj/argo-cd) & [`argoproj/.github`](https://github.com/argoproj/.github) | `master` / `main` | `USERS.md`, `docs/roadmap.md`, `SECURITY-INSIGHTS.yml`, `MAINTAINERS.md`, `CONTRIBUTING.md`, `SECURITY.md`; org `.github` has `profile/`, `README.md`, `LICENSE` | `docs/roadmap.md` rejects dated feature roadmaps in favor of quarterly cadence + milestones; `USERS.md` tracks adopters via PR; `SECURITY-INSIGHTS.yml` links roadmap. |
| [`python/.github`](https://github.com/python/.github) | `master` | `CODE_OF_CONDUCT.md`, `SECURITY.md`, `FUNDING.yml` (`custom: https://www.python.org/psf/donations/python-dev/`, `github: [python]`) | **Pitfall:** `FUNDING.yml` sits at repo root instead of `.github/FUNDING.yml` (GitHub docs require `.github/FUNDING.yml`). |
| [`fastapi/fastapi`](https://github.com/fastapi/fastapi) | `master` | `.github/ISSUE_TEMPLATE/config.yml` (`blank_issues_enabled: false`, 5 `contact_links`), `.github/DISCUSSION_TEMPLATE/` | Uses `config.yml` to redirect Questions, Feature Requests, Show & Tell, and Translations directly into Discussions categories. |
| [`rust-lang/.github`](https://github.com/rust-lang/.github) | `main` | `SECURITY.md` only | Ultra-minimal org `.github` leaving CoC, support, and issue forms to individual repositories. |
| [`open-source-accessibility/accessibility-toolkit`](https://github.com/open-source-accessibility/accessibility-toolkit/blob/main/ACCESSIBILITY.md) | `main` | `ACCESSIBILITY.md` starter template referenced by GitHub's `2026-11-05` launch post | Explicitly marks WCAG 2.2 AA as an aspirational target rather than verified conformance and asks contributors to avoid legal/jargon barriers. |

### Failure Modes, Incidents & Empirical Evidence

- **Widespread real-world accessibility regression ([WebAIM Million 2026](https://webaim.org/projects/million/), February 2026 analysis):** Automated WAVE evaluation of the top `1,000,000` home pages found **`95.9%`** had detectable WCAG 2 failures (up from **`94.8%`** in 2025, reversing 6 consecutive years of gradual improvement), averaging **`56.1` errors per page** (`+10.1%` over 51 in 2025) across `1,437` elements/page. Low-contrast text rose to **`83.9%`** (up from `79.1%`), missing image alt text affected **`53.1%`**, `33.1%` of form inputs were unlabeled, and pages using ARIA averaged **`59.1` errors** vs **`42`** without ARIA. Clear `ACCESSIBILITY.md` commitments, contributor verification rules, and frictionless barrier reporting directly counter this drift.
- **Silent misconfigurations in `<owner>/.github` default repositories ([GitHub Docs](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/creating-a-default-community-health-file)):**
  1. *Wrong directory placement:* Placing `FUNDING.yml` or `VULNERABILITY_REPORT.yml` at the root instead of `.github/` prevents GitHub from loading them (observed in `python/.github` for `FUNDING.yml`).
  2. *Missing labels on default issue forms:* Labels declared in `<owner>/.github/.github/ISSUE_TEMPLATE/*.yml` must exist in **both** `.github` and every destination repository.
  3. *Unexpected all-or-nothing override:* Any valid file in a repository's own `.github/ISSUE_TEMPLATE/` folder suppresses the entire default `.github/ISSUE_TEMPLATE/` folder rather than merging templates.
- **Unenforced or unreachable Codes of Conduct ([Tourani et al., SANER 2017](https://api.crossref.org/works/10.1109/SANER.2017.7884606); [Li et al., ACM CSCW 2021](https://api.crossref.org/works/10.1145/3449093); [Open Source Guides](https://opensource.guide/code-of-conduct/)):** Peer-reviewed empirical studies document widespread CoC standardization alongside recurring enforcement and community-backlash tensions; GitHub's guides warn against adopting a CoC maintainers are unwilling or unequipped to enforce or leaving reporting paths ambiguous.
<!-- REUSE-IgnoreStart -->
- **License contamination when vendoring CoC prose:** Contributor Covenant 3.0's `CC-BY-SA-4.0` license cannot be subsumed under `Apache-2.0`; omitting a file-level `SPDX-License-Identifier: CC-BY-SA-4.0` tag or `LICENSES/CC-BY-SA-4.0.txt` fails REUSE 3.3 verification.
<!-- REUSE-IgnoreEnd -->
- **Regulatory compliance deadlines increasing downstream scrutiny:** Both the [EU European Accessibility Act](https://eur-lex.europa.eu/eli/dir/2019/882/oj) (applicable `2025-06-28`) and the [US DOJ ADA Title II Rule](https://www.ada.gov/resources/2024-03-08-web-rule/) (final rule `2024-04-24`; compliance deadlines extended `2026-04-20` to `2027-04-26` / `2028-04-26`) cause institutional adopters to audit upstream open-source accessibility statements and barrier-reporting channels.

### What Changed in the Last 12 Months (`2025-11` – `2026-11`)

- **`2026-11-05` — GitHub launched first-class `ACCESSIBILITY.md` support:** Added the repository overview **Accessibility** tab, **About** link, **Community Standards** starter, `<owner>/.github` inheritance, and a default `accessibility` issue label on new repositories ([GitHub Blog](https://github.blog/open-source/maintainers/accessibility-statements-now-have-a-home-on-github/)).
- **`2026-11-03` — `NO_COLOR` specification updated:** Maintained active guidance on precedence between `NO_COLOR` and user config/CLI flags ([no-color.org](https://no-color.org/)).
- **`2026-08-28` — OpenSSF OSPS Baseline `v2026.08.28` released:** Codified `OSPS-DO-02.01`, `OSPS-DO-04.01`, `OSPS-DO-05.01`, and `OSPS-GV-02.01` ([OSPS-DO.yaml](https://github.com/ossf/security-baseline/blob/main/baseline/OSPS-DO.yaml)).
- **`2026-05` — OES published Contributor Covenant 3.0 consensus retrospective:** Documented the global working-group design behind CC 3.0's `2025-07-28` release ([OES Blog](https://ethicalsource.dev/blog/power-of-consensus)).
- **`2026-04-20` — DOJ ADA Title II compliance dates extended:** Interim Final Rule moved compliance deadlines to `2027-04-26` (`>=50k` population) and `2028-04-26` (`<50k` / special districts) ([ADA.gov](https://www.ada.gov/resources/2024-03-08-web-rule/)).
- **`2026-02` — WebAIM Million 2026 reported accessibility regression:** WCAG 2 failure rate rose to `95.9%` (`56.1` errors/page) ([WebAIM Million](https://webaim.org/projects/million/)).
- **`2026-01-31` — OpenSSF Security Insights `v2.2.0` released:** Standardized `roadmap`, `funding`, `code-of-conduct`, and `support-policy` schema fields ([schema.md](https://github.com/ossf/security-insights/blob/v2.2.0/spec/schema.md)).

### Verified Primary Sources & General References

| Source / Spec | Type | Version & Release Date | URL | Accessed | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| GitHub Docs: Creating a default community health file | Official Docs | Rolling | <https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/creating-a-default-community-health-file> | `2026-11-24` | 9 default file types, `.github` visibility rule, precedence, visibility inheritance, label & `ISSUE_TEMPLATE` override rules |
| GitHub Docs: Adding an accessibility page | Official Docs | Rolling | <https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/adding-an-accessibility-page-to-your-repository> | `2026-11-24` | `ACCESSIBILITY.md` paths, Overview tab, About link, org inheritance |
| GitHub Blog: Accessibility statements now have a home on GitHub | Official Announcement | `2026-11-05` | <https://github.blog/open-source/maintainers/accessibility-statements-now-have-a-home-on-github/> | `2026-11-24` | `ACCESSIBILITY.md` launch, `accessibility` label, target vs conformance, agent/contributor guidance, no disclosure requirement |
| GitHub Docs: Displaying a sponsor button (`FUNDING.yml`) | Official Docs | Rolling | <https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/displaying-a-sponsor-button-in-your-repository> | `2026-11-24` | `.github/FUNDING.yml` path, 12 supported keys, repo Sponsorships toggle, usage restrictions |
| GitHub Docs: Adding support resources (`SUPPORT.md`) | Official Docs | Rolling | <https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/adding-support-resources-to-your-project> | `2026-11-24` | `SUPPORT.md` locations and new-issue Helpful Resources sidebar link |
| GitHub Docs: About community profiles | Official Docs | Rolling | <https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/about-community-profiles-for-public-repositories> | `2026-11-24` | Community Standards checklist requirements for CoC and issue forms |
| GitHub Docs: Adding a code of conduct | Official Docs | Rolling | <https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/adding-a-code-of-conduct-to-your-project> | `2026-11-24` | CoC precedence and Community Profile detection rules |
| GitHub Docs: Configuring issue templates | Official Docs | Rolling | <https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/configuring-issue-templates-for-your-repository> | `2026-11-24` | `blank_issues_enabled: false` Write+ behavior, `contact_links`, alphanumeric template ordering |
| GitHub Docs: Creating discussion category forms | Official Docs | Rolling | <https://docs.github.com/en/discussions/managing-discussions-for-your-community/creating-discussion-category-forms> | `2026-11-24` | `.github/DISCUSSION_TEMPLATE/` YAML forms and poll exclusion |
| GitHub Docs: Customizing your organization's profile | Official Docs | Rolling | <https://docs.github.com/en/organizations/collaborating-with-groups-in-organizations/customizing-your-organizations-profile> | `2026-11-24` | `.github/profile/README.md` vs `.github-private/profile/README.md` and pinned repos |
| Contributor Covenant `3.0` (`code_of_conduct.md`) | Spec | `3.0` (`2025-07-28`) | <https://www.contributor-covenant.org/version/3/0/code_of_conduct/> | `2026-11-24` | Canonical CC 3.0 text, CC-BY-SA-4.0 license, restorative ladder, `[NOTE:]` placeholders |
| OES: Announcing Contributor Covenant 3.0 | Official Release Post | `2025-07-28` | <https://ethicalsource.dev/blog/contributor-covenant-3> | `2026-11-24` | CC 3.0 release date, non-US-centric phrasing, restorative-justice framing |
| OES: How We Built Contributor Covenant 3 | Official Retrospective | `2026-05` | <https://ethicalsource.dev/blog/power-of-consensus> | `2026-11-24` | CC 3.0 consensus working group and 10th-anniversary revision context |
| Contributor Covenant `2.1` | Spec | `2.1` (`2021-08-04`) | <https://www.contributor-covenant.org/version/2/1/code_of_conduct/> | `2026-11-24` | Prior punitive enforcement ladder baseline |
| Mozilla Community Participation Guidelines | Spec | Current | <https://www.mozilla.org/en-US/about/governance/policies/participation/> | `2026-11-24` | Alternative CoC model (CC-BY-SA) |
| GitHub Open Source Guides: Your Code of Conduct | General Reference | Rolling | <https://opensource.guide/code-of-conduct/> | `2026-11-24` | Early CoC adoption and enforcement readiness guidance |
| W3C WCAG `2.2` | Spec | Rec. (`2024-12-12`) | <https://www.w3.org/TR/WCAG22/> | `2026-11-24` | Canonical WCAG 2.2 W3C Recommendation |
| W3C WAI: Developing an Accessibility Statement | Official Guide | Rolling | <https://www.w3.org/WAI/planning/statements/> | `2026-11-24` | Minimum and advisable elements of plain-language accessibility statements |
| `NO_COLOR` Informal Standard | Spec | Updated `2026-11-03` | <https://no-color.org/> | `2026-11-24` | `NO_COLOR` environment variable contract and precedence over defaults |
| WebAIM Million 2026 Report | Empirical Study | `2026` (`2026-02`) | <https://webaim.org/projects/million/> | `2026-11-24` | 95.9% WCAG failure rate, 56.1 errors/page, contrast/alt/form/ARIA metrics |
| Directive (EU) 2019/882 (European Accessibility Act) | Regulation | Applicable `2025-06-28` | <https://eur-lex.europa.eu/eli/dir/2019/882/oj> | `2026-11-24` | EU private-sector digital accessibility applicability date |
| US DOJ ADA Title II Web Rule Fact Sheet | Regulation | `2024-04-24` / IFR `2026-04-20` | <https://www.ada.gov/resources/2024-03-08-web-rule/> | `2026-11-24` | WCAG 2.1 AA mandate and extended `2027-04-26` / `2028-04-26` deadlines |
| OpenSSF OSPS Baseline (`OSPS-DO.yaml`, `OSPS-GV.yaml`) | Spec | `v2026.08.28` (`2026-08-28`) | <https://github.com/ossf/security-baseline/blob/main/baseline/OSPS-DO.yaml> | `2026-11-24` | `OSPS-DO-02/04/05` and `OSPS-GV-02` requirements |
| OpenSSF Security Insights (`spec/schema.md`) | Spec | `v2.2.0` (`2026-01-31`) | <https://github.com/ossf/security-insights/blob/v2.2.0/spec/schema.md> | `2026-11-24` | `roadmap`, `funding`, `code-of-conduct`, `support-policy` fields |
| CNCF TOC Graduation (`v1.6`) & Incubation Templates | Spec | `v1.6` | <https://github.com/cncf/toc/blob/main/.github/ISSUE_TEMPLATE/template-graduation-application.md> | `2026-11-24` | Roadmap + change process, adopter interviews, CoC cross-links |
| CNCF CLOMonitor Checks Documentation | Official Docs | `main` | <https://github.com/cncf/clomonitor/blob/main/docs/checks.md> | `2026-11-24` | Automated checks for `adopters*`, `roadmap*`, `code*of*conduct*`, Discussions |
| Tourani, Adams & Serebrenik (2017), *SANER* | Academic Paper (Metadata) | `2017-02` | <https://api.crossref.org/works/10.1109/SANER.2017.7884606> | `2026-11-24` | Verified bibliographic record (`DOI: 10.1109/SANER.2017.7884606`) |
| Li et al. (2021), *PACM HCI* `5(CSCW1)` | Academic Paper (Metadata) | `2021-04-13` | <https://api.crossref.org/works/10.1145/3449093> | `2026-11-24` | Verified bibliographic record (`DOI: 10.1145/3449093`) |
| `cli/cli` `.github/ACCESSIBILITY.md` & `config.yml` | OSS Repo Files | `trunk` | <https://github.com/cli/cli/blob/trunk/.github/ACCESSIBILITY.md> | `2026-11-24` | Real-world CLI accessibility statement & issue chooser config |
| `open-source-accessibility/accessibility-toolkit` | OSS Repo Template | `main` | <https://github.com/open-source-accessibility/accessibility-toolkit/blob/main/ACCESSIBILITY.md> | `2026-11-24` | Target-vs-conformance disclaimer and plain-language statement model |
| `nodejs/.github`, `kubernetes`, `astral-sh/.github`, `django/.github`, `argoproj/argo-cd`, `python/.github`, `fastapi/fastapi`, `rust-lang/.github` | OSS Repo Files | `2026-11-24` | <https://github.com/nodejs/.github> | `2026-11-24` | Direct-read ecosystem benchmarks across 9 additional repositories |

### Unverified Leads

1. **October 1, 2026 GitHub Changelog entry for `ACCESSIBILITY.md`:** Mentioned in search snippets, but `https://github.blog/changelog/2026-10-01-accessibility-statements-are-now-supported-as-a-community-health-file/` returned HTTP 404 and the RSS feed did not retain entries back to `2026-10-01`. Only the verified `2026-11-05` GitHub Blog announcement is used above.
2. **Full-text empirical findings inside Tourani et al. (2017) and Li et al. (2021):** Crossref confirmed authors, titles, venues, and publication dates, while ACM Digital Library returned a JS/cookie gate (`44` chars) and IEEE Xplore was not retrieved; only bibliographic existence is cited, with no unverified quantitative claims from inside those PDFs.
3. **GitHub UI Code of Conduct template picker version:** Web search and docs confirm GitHub's UI offers starter templates (`Contributor Covenant`, `Citizen Code of Conduct`), but without signing into GitHub's live UI it is unverified whether GitHub's built-in picker currently seeds Contributor Covenant `2.1` or `3.0`.
4. **Historical deprecation dates of removed `FUNDING.yml` keys (e.g., `otechie`):** Verified current docs list 12 supported keys; exact retirement dates for formerly supported keys were not fetched from archival changelogs.

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts *(Refreshed Live on `2026-11-29`)*

- **Interactive Decision Package:** [`.renders/decision-25-community-health-and-org-defaults.html`](../../.renders/decision-25-community-health-and-org-defaults.html) *(gitignored; houses `S1`–`S5`, Turn 1 locked `D1.1`–`D4.4`, and Round 2 confirmations `C1`–`C6`)*
- **Root & `.github/` self-hosted files:** `.github/CODE_OF_CONDUCT.md`, `.github/SUPPORT.md`, `.github/ACCESSIBILITY.md`, `.config/community.toml`, `.config/defaults.yml`, `.config/mise/conf.d/generator.toml`, `.config/mise/tasks/repo/_community.py`, `docs/guides/github-setup.md`
- **Copier config, includes, extensions & templates:** `copier.yml`, `includes/links.jinja`, `extensions/names.py`, `template/.github/CODE_OF_CONDUCT.md.jinja`, `template/.github/SUPPORT.md.jinja`, `template/.github/ACCESSIBILITY.md.jinja`, `template/{% if roadmap | default(false) %}ROADMAP.md{% endif %}.jinja`, `template/{% if roadmap | default(false) %}ADOPTERS.md{% endif %}.jinja`, `template/.github/{% if funding | default('') %}FUNDING.yml{% endif %}.jinja`, `template/.github/ISSUE_TEMPLATE/{config,bug_report,agent-task}.yml.jinja`, `template/.github/ISSUE_TEMPLATE/{% if not github_discussions %}question.yml{% endif %}.jinja`, `template/.github/settings.toml.jinja`, `template/.github/workflows/maintenance.yml.jinja`, `template/.config/{community,agents}.toml.jinja`, `template/.config/mise/tasks/repo/{gen,_community.py,_metadata.py,_readme.py}.jinja`, `template/README.md.jinja`, `template/REUSE.toml.jinja`
- **Docs-site integration & sibling concept docs (`T01`–`T23` completed; `T24` active):** `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/{index,accessibility,code-of-conduct,support,security-baseline}.md.jinja`, `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/{% if roadmap | default(false) %}{roadmap,adopters}.md{% endif %}.jinja`, `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/.scripts/macros.py.jinja`, `template/{% if 'docs' in enabled_blocks %}zensical.toml{% endif %}.jinja`, `docs/concepts/{index.md,architecture/generated-and-owned-files.md,files/contributing-and-pr-experience.md,workflows/scheduled-hygiene-and-security-workflows.md,workflows/github-settings-and-bots-app.md}`, `plans/research/24-governance-and-maintainers.md`
- **Organization defaults & generator tooling (`T21` shipped `VULNERABILITY_REPORT.yml`):** `defaults/{CODE_OF_CONDUCT,CONTRIBUTING,README,SECURITY,SUPPORT}.md.jinja`, `defaults/.github/{% if funding %}FUNDING.yml{% endif %}.jinja`, `defaults/.github/VULNERABILITY_REPORT.yml.jinja`, `defaults/.github/ISSUE_TEMPLATE/{bug_report,feature_request,config}.yml.jinja`, `src/template_tools/{defaults,selfhost}.py`
- **Snapshots & integration tests:** `tests/snapshots/{minimal,general,polyglot}/ACCESSIBILITY.md`, `tests/snapshots/minimal/SUPPORT.md`, `tests/integration/test_root_files.py`, `tests/integration/test_github_files.py`

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup *(Live `2026-11-29`)* | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Code of Conduct & `[conduct]` config** | Contributor Covenant 3.0 (`CC-BY-SA-4.0`) with live private reporting contact and clean license isolation; config fields must reflect real wiring | `template/.github/CODE_OF_CONDUCT.md.jinja:1-100` (and `.github/CODE_OF_CONDUCT.md`) vendors CC 3.0 verbatim with `CC-BY-SA-4.0` SPDX, private `conduct_contact` or `[MAINTAINERS.md](../MAINTAINERS.md)` fallback, and `LICENSES/CC-BY-SA-4.0.txt`. `T24` is actively editing `community.toml.jinja` & `_community.py.jinja`, where `[conduct] contact` (`community.toml.jinja:37-39`) is documented in `_community.py.jinja:17-18` but never rendered (`51-59,161-188`); `CODE_OF_CONDUCT.md.jinja:11` has an unused `includes/links.jinja` import. | **Major (`G1`), Minor (`G8`, `G10`)** (`D1.1`–`D1.3`: `A` locked; coordinate `C4`) — Dead `[conduct] contact` config + docstring drift; profile-visibility note needed | Splicing a `<!-- >>> template:conduct -->` region preserves CC-BY-SA-4.0 prose while keeping `community.toml` single-source; coordinate alongside `T24`. |
| **Support routing (`SUPPORT.md` & Discussions)** | `SUPPORT.md` links verified channels; `config.yml` (`blank_issues_enabled: false`) routes Q&A cleanly; seed `.github/DISCUSSION_TEMPLATE/` and route Q&A when Discussions are on; `OSPS-DO-04/05` link support duration | `T08` gated `Agent Task` on `'form' in agent_intake` (`SUPPORT.md.jinja:36-38`); `settings.toml.jinja:37,79` sets `has_discussions` and blocks `discussion`/`discussion_comment` in `denied_events`; `_readme.py.jinja:231` already reads `has_discussions`. Open: `SUPPORT.md.jinja:22` claims *"Guides, tutorials, and reference pages"* in `minimal`, lines `34-37` mix `/new/choose` with `?template=question.yml`, `## Commercial Support` lacks `SECURITY.md#supported-versions`, and no `.github/DISCUSSION_TEMPLATE/` exists. | **Minor–Moderate (`G5`, `G9`)** (`D2.1: A`, `D2.2: W` locked; confirm `C1`) — Turn 1 write-in seeds `DISCUSSION_TEMPLATE` with `github_discussions = false` default | Seeding `q-and-a.yml` in `_skip_if_exists` prepares Discussion-ready repos while `denied_events` keeps CI/CD zero-surface. |
| **Accessibility (`ACCESSIBILITY.md`, `web-test-e2e`, labels)** | Plain-language `ACCESSIBILITY.md` matching enabled surfaces; distinguish WCAG 2.2 AA target from verified conformance; list contributor/agent checks, non-disclosure reporting, yearly review, and GitHub's `accessibility` label | `template/.github/ACCESSIBILITY.md.jinja:6,14-32` tailors bullets for `docs`, `web`, `desktop`, and `cli`/`python`, then lines `29-32` emit *"has no graphical interface of its own, so most of this applies to the documentation and the command line"* even when neither `docs` nor `cli`/`python` is enabled. `web-test-e2e` already runs Playwright + `axe` + static Lighthouse CI (`T10`); `policy-review` runs zero-SaaS on `ubuntu-slim` (`T15`/`T19`/`T24`). Omits target-vs-conformance note, agent checks, non-disclosure, review tie-in, and `accessibility` label (`gen.jinja:101-127`). | **Moderate (`G2`)** (`D3.1: A`, `D3.2: A` locked; confirm `C3`, `C4`) — False surface claim in `minimal`/`general`; Nov 2026 / W3C notes & label needed | Relying on existing `web-test-e2e` + `ubuntu-slim` `policy-review` avoids any new CI jobs or SaaS platforms. |
| **Opt-in `ROADMAP.md`, `ADOPTERS.md` & `FUNDING.yml`** | Opt-in behind feature flag + `_skip_if_exists`; multi-platform `FUNDING.yml` owned by project and parsed into Security Insights `v2.2.0` | `copier.yml:26-27` gates `ROADMAP`/`ADOPTERS` in `_skip_if_exists`; `T04` updated `_readme.py.jinja:646-656` (`S4`). `FUNDING.yml.jinja` still uses `managed('#')` and lacks `_skip_if_exists`, while `_metadata.py.jinja:133-141` (`T24` active) matches `^github:` only; `ROADMAP.md.jinja`/`ADOPTERS.md.jinja` need minor onboarding polish. | **Moderate (`G6`), Minor (`G7`)** (`D4.1: A`, `D4.2: A` locked; coordinate `C4`) — `FUNDING.yml` clobbered on update; `_metadata.py` drops 11 platforms | Adding `.github/FUNDING.yml` to `_skip_if_exists` + `spdx('#')` and parsing all 12 keys preserves multi-platform sponsorship cleanly. |
| **Org / Account Defaults (`defaults/` + `is_org`)** | Public `<owner>/.github` supplies fallback `ACCESSIBILITY.md`, `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `SECURITY.md`, `SUPPORT.md`, `VULNERABILITY_REPORT.yml`, `FUNDING.yml`, `ISSUE_TEMPLATE/`, `PULL_REQUEST_TEMPLATE.md` (+ org `profile/README.md` / `DISCUSSION_TEMPLATE/`) for all owned repos (public or private) using built-in labels | **`T21` already shipped `defaults/.github/VULNERABILITY_REPORT.yml.jinja` and tests (`S5`).** Still missing: `defaults/ACCESSIBILITY.md.jinja`, generic `defaults/.github/PULL_REQUEST_TEMPLATE.md.jinja` (`Use of AI` + DCO), and `is_org` org templates (`D4.3: B`). `defaults/README.md.jinja:13` & `defaults.py:8` still claim *"every public repository"*; issue forms still use `type:bug`/`type:feature`; `defaults.py:78-82` passes dummy `links` context. | **Moderate (`G3`, `G4`)**, **`T21` partial (`S5`)** (`D4.3: B`, `D4.4: A` locked; confirm `C2`) — Missing `ACCESSIBILITY.md`, PR template, `is_org` templates; wrong visibility claim; broken labels | Gating org-only files behind `is_org: false` in `.config/defaults.yml` supports organizations without breaking personal `.github` repos. |
| **Docs-site mirroring & simplified CI/CD checks** | Zero-duplication `include_root()` mirroring; zero new external SaaS or bloated workflows | `docs/.scripts/macros.py.jinja` mirrors all `.github/` & root policies (`S2`); `core` checks (`repo:gen --check`, `reuse`, `rumdl`, `typos`, `repo:apply --check`) + `ubuntu-slim` `policy-review` enforce T25 with zero new jobs/SaaS (`C3`). Completed `T03`/`T08`/`T15`/`T16` concept essays need 1–2 line sync (`C5`). | **Low cross-doc sync** (`S2`, `C3`, `C5`) — Keep CI lean & sync sibling concept docs | Zero CI bloat while keeping every completed concept essay mutually consistent. |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

An ideal setup gives every generated repository accurate, drift-free community health policies mirrored automatically into its documentation site and machine-readable manifests, while generating a complete, standard-labeled `<owner>/.github` fallback repository for every non-template repository the owner maintains. Six design invariants anchor this target:

1. **Live-wired, license-isolated Code of Conduct (`D1.1`–`D1.3`):** Keep verbatim [Contributor Covenant 3.0](https://www.contributor-covenant.org/version/3/0/code_of_conduct/) isolated under its own `CC-BY-SA-4.0` SPDX header and `LICENSES/CC-BY-SA-4.0.txt`, wire `.config/community.toml` `[conduct] contact` into `.github/CODE_OF_CONDUCT.md` via `mise run repo:gen` (`G1`, `G10`), and warn maintainers against leaving public GitHub profiles without a private contact path per [Open Source Guides](https://opensource.guide/code-of-conduct/) (`G8`).
2. **Surface-accurate `ACCESSIBILITY.md` + `accessibility` triage label (`D3.1`–`D3.2`):** Follow [W3C WAI accessibility statement guidance](https://www.w3.org/WAI/planning/statements/) and [GitHub's `2026-11-05` `ACCESSIBILITY.md` launch](https://github.blog/open-source/maintainers/accessibility-statements-now-have-a-home-on-github/)—describe only enabled product surfaces (`docs`, `web` including `web-test-e2e` Playwright/`axe`/Lighthouse, `desktop`, CLI [`NO_COLOR`](https://no-color.org/)), distinguish an aspirational [WCAG 2.2](https://www.w3.org/TR/WCAG22/) Level AA target from verified conformance, state contributor/coding-agent checks and non-intrusive barrier reporting, tie review to the `ubuntu-slim` yearly review (`C3`), and provision the `accessibility` label (`G2`, `Q4`).
3. **Accurate support routing + seeded Discussions readiness (`D2.1`–`D2.2`, `C1`):** Keep [`SUPPORT.md`](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/adding-support-resources-to-your-project) and `.github/ISSUE_TEMPLATE/config.yml` (`blank_issues_enabled: false`) synchronized with `docs`, `github_discussions` (default `false`), and `agent_intake`, link release/security support duration ([`OSPS-DO-04.01` / `OSPS-DO-05.01`](https://github.com/ossf/security-baseline/blob/main/baseline/OSPS-DO.yaml)), always seed `.github/DISCUSSION_TEMPLATE/q-and-a.yml` (`_skip_if_exists`), route Q&A to Discussions when turned on, and keep `denied_events` blocking `discussion` CI triggers (`G5`, `G9`).
4. **Seed-once opt-in maturity artifacts (`D4.1`–`D4.2`):** Gate maturity files off by default and list `ROADMAP.md`, `ADOPTERS.md`, and `.github/FUNDING.yml` in `_skip_if_exists` so multi-platform [GitHub `FUNDING.yml` keys](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/displaying-a-sponsor-button-in-your-repository) survive `copier update`, document the roadmap proposal path ([CNCF Graduation Criteria](https://github.com/cncf/toc/blob/main/.github/ISSUE_TEMPLATE/template-graduation-application.md)), and parse all 12 funding platforms into [OpenSSF Security Insights `v2.2.0`](https://github.com/ossf/security-insights/blob/v2.2.0/spec/schema.md) (`G6`, `G7`).
5. **Complete, org-capable `<owner>/.github` defaults (`D4.3: B`, `D4.4: A`, `S5`, `C2`):** Preserve `T21`'s `defaults/.github/VULNERABILITY_REPORT.yml.jinja`, add `ACCESSIBILITY.md` and `PULL_REQUEST_TEMPLATE.md` (`Use of AI` + DCO), fix public+private visibility docs, use built-in `bug` / `enhancement` labels, and gate org-only defaults (`profile/README.md` + optional `DISCUSSION_TEMPLATE/q-and-a.yml` per `C2`) behind `is_org: false` in `.config/defaults.yml` (`G3`, `G4`).
6. **Zero-duplication docs-site mirroring & simplified CI/CD (`S2`, `C3`, `C5`, `C6`):** Keep `.github/*.md` mirrored into `docs/project/*` via `include_root()`, add zero extra workflows or external SaaS dependencies, sync completed sibling concept docs (`C5`), and author `docs/concepts/files/community-health-and-org-defaults.md` as a newcomer-friendly general architecture essay (`C6`).

#### 2. Directory & File Structure: Current vs. Ideal

```text
Current Repo Setup (Verified Live 2026-11-29; T01-T23 Done, T24 Active)
├── copier.yml                                     # _skip_if_exists has ROADMAP, ADOPTERS [change - D4.1, C1]
├── template/
│   ├── {% if roadmap | default(false) %}ROADMAP.md{% endif %}.jinja   # missing proposal note [change - D4.2]
│   ├── {% if roadmap | default(false) %}ADOPTERS.md{% endif %}.jinja  # implies Contact required [change - D4.2]
│   ├── LICENSES/CC-BY-SA-4.0.txt                  # isolates CC 3.0 license for REUSE [keep - S3]
│   ├── .config/community.toml.jinja               # T24 active; [conduct] dead & brief [change - D1.2, D1.3, C4]
│   ├── .github/
│   │   ├── CODE_OF_CONDUCT.md.jinja               # CC 3.0; unused links import; no region [change - D1.2]
│   │   ├── SUPPORT.md.jinja                       # T08 gated Agent Task; minimal/links/lifecycle open [change - D2.1]
│   │   ├── ACCESSIBILITY.md.jinja                 # false CLI in minimal/general [change - D3.1, C3]
│   │   ├── {% if funding | default('') %}FUNDING.yml{% endif %}.jinja # managed('#') overwritten [change - D4.1]
│   │   ├── settings.toml.jinja                    # T24 active; no accessibility label; denied_events blocks discussion [change - D3.2]
│   │   ├── workflows/maintenance.yml.jinja        # T24/T19 ubuntu-slim zero-SaaS policy-review [question - C3, C4]
│   │   └── ISSUE_TEMPLATE/                        # config, bug, feature, agent, question(!discussions); no DISCUSSION_TEMPLATE [add - D2.2, C1]
│   ├── .config/mise/tasks/repo/
│   │   ├── gen.jinja                              # T24 active; LABELS lacks accessibility [change - D3.2, C4]
│   │   ├── _community.py.jinja                    # T24 active; ignores [conduct] contact [change - D1.2, C4]
│   │   ├── _metadata.py.jinja                     # T24 active; ^github: funding only [change - D4.1, C4]
│   │   └── _readme.py.jinja                       # T04 ROADMAP.md + dynamic has_discussions [settled - S4]
│   └── {% if 'docs' in enabled_blocks %}docs{% endif %}/project/      # include_root() mirrors + zensical nav [keep - S2]
├── .config/defaults.yml                           # owner defaults; lacks is_org; brief conduct note [change - D1.3, D4.3]
├── src/template_tools/defaults.py                 # public-only wording; dummy links ctx [change - D1.2, D4.3]
├── defaults/
│   ├── README.md.jinja                            # states "every public repository" [change - D4.3]
│   ├── CODE_OF_CONDUCT.md.jinja, CONTRIBUTING.md.jinja, SECURITY.md.jinja, SUPPORT.md.jinja  # [keep]
│   └── .github/
│       ├── VULNERABILITY_REPORT.yml.jinja         # ALREADY SHIPPED BY T21 [settled - S5]
│       ├── {% if funding %}FUNDING.yml{% endif %}.jinja  # [keep]
│       └── ISSUE_TEMPLATE/{config,bug_report,feature_request}.yml.jinja  # type:bug/type:feature broken [change - D4.4]
├── docs/concepts/                                 # T03/T08/T15/T16 need minor sync; T25 essay pending [add - C5, C6]
└── tests/integration/test_{root_files,github_files}.py  # checks defaults, CC 3.0, regions, opt-ins [change - G2, G3, G6]
```

```text
Ideal Target Setup (Aligned with T01-T24 + Simplified Zero-SaaS CI/CD)
├── copier.yml                                     # _skip_if_exists += .github/FUNDING.yml, DISCUSSION_TEMPLATE [change - D4.1, C1]
├── template/
│   ├── {% if roadmap | default(false) %}ROADMAP.md{% endif %}.jinja   # links milestones + how to propose [change - D4.2]
│   ├── {% if roadmap | default(false) %}ADOPTERS.md{% endif %}.jinja  # marks Contact optional [change - D4.2]
│   ├── LICENSES/CC-BY-SA-4.0.txt                  # isolates CC 3.0 license for REUSE [keep - S3]
│   ├── .config/community.toml.jinja               # T24 kept + live [conduct] & alias warning [change - D1.2, D1.3]
│   ├── .github/
│   │   ├── CODE_OF_CONDUCT.md.jinja               # clean imports + <!-- >>> template:conduct --> region [change - D1.2]
│   │   ├── SUPPORT.md.jinja                       # docs-aware, direct ?template=, lifecycle link [change - D2.1, C1]
│   │   ├── ACCESSIBILITY.md.jinja                 # surface-accurate, target vs conformance, web-test-e2e, agent/no-disclosure [change - D3.1, C3]
│   │   ├── {% if funding | default('') %}FUNDING.yml{% endif %}.jinja # spdx('#') seed-once; 12 keys preserved [change - D4.1]
│   │   ├── settings.toml.jinja                    # T24 kept + accessibility label; discussion events denied [change - D3.2]
│   │   ├── workflows/maintenance.yml.jinja        # ubuntu-slim zero-SaaS policy-review + CoC/A11Y/SUPPORT line [change - C3]
│   │   ├── DISCUSSION_TEMPLATE/q-and-a.yml.jinja  # always seeded in _skip_if_exists; active when Discussions on [add - D2.2, C1]
│   │   └── ISSUE_TEMPLATE/                        # config + forms (question.yml omitted when github_discussions=true) [keep - D2.2]
│   ├── .config/mise/tasks/repo/
│   │   ├── gen.jinja                              # T24 kept + LABELS adds accessibility [change - D3.2]
│   │   ├── _community.py.jinja                    # T24 kept + splices conduct region [change - D1.2]
│   │   ├── _metadata.py.jinja                     # T24 kept + extracts all 12 FUNDING keys [change - D4.1]
│   │   └── _readme.py.jinja                       # T04 ROADMAP.md + dynamic has_discussions link [settled - S4]
│   └── {% if 'docs' in enabled_blocks %}docs{% endif %}/project/      # include_root() mirrors + zensical nav [keep - S2]
├── .config/defaults.yml                           # is_org: false + clearer conduct alias note [change - D1.3, D4.3]
├── src/template_tools/defaults.py                 # public+private docs; drops dummy links ctx [change - D1.2, D4.3]
├── defaults/
│   ├── ACCESSIBILITY.md.jinja                     # generic WCAG 2.2 AA fallback statement [add - D4.3]
│   ├── README.md.jinja                            # documents public and private repo inheritance [change - D4.3]
│   ├── {% if is_org | default(false) %}profile{% endif %}/README.md.jinja # org overview profile [add - D4.3:B, C2]
│   ├── CODE_OF_CONDUCT.md.jinja, CONTRIBUTING.md.jinja, SECURITY.md.jinja, SUPPORT.md.jinja  # [keep]
│   └── .github/
│       ├── {% if funding %}FUNDING.yml{% endif %}.jinja               # [keep]
│       ├── PULL_REQUEST_TEMPLATE.md.jinja         # generic DCO + T19 Use of AI + checks PR form [add - D4.3]
│       ├── VULNERABILITY_REPORT.yml.jinja         # T21 private reporting form preserved untouched [settled - S5]
│       ├── {% if is_org | default(false) %}DISCUSSION_TEMPLATE{% endif %}/q-and-a.yml.jinja # org Q&A [question - C2]
│       └── ISSUE_TEMPLATE/{config,bug_report,feature_request}.yml.jinja  # standard bug / enhancement labels [change - D4.4]
├── docs/concepts/                                 # T25 newcomer overview + synced T03/T08/T15/T16 essays [add - C5, C6]
└── tests/integration/test_{root_files,github_files}.py  # tests conduct, a11y, funding, DISCUSSION_TEMPLATE, is_org defaults [change - G2..G6]
```

#### 3. Architecture & Execution Flows: Current vs. Ideal

##### Flow A — Per-Repository Community Health Generation, Routing & Zero-SaaS Checks

Current (As-Is):

```mermaid
flowchart LR
    answers["copier.yml answers"] --> render["Template render"]
    render --> coc[".github CODE_OF_CONDUCT static"]
    render --> sup[".github SUPPORT partial docs drift"]
    render --> a11y[".github ACCESSIBILITY stale CLI claim"]
    render --> fund[".github FUNDING template-managed"]
    comm[".config/community.toml"] --> repogen["mise run repo:gen"]
    comm --> dead["conduct contact ignored by repo:gen"]
    repogen --> si["security-insights.yml github funding only"]
    repogen --> settings["settings.toml without accessibility label"]
    coc --> docs["Zensical include_root docs/project"]
    sup --> docs
    a11y --> docs
```

Ideal (Target):

```mermaid
flowchart LR
    answers["copier.yml answers"] --> render["Template render"]
    render --> coc[".github CODE_OF_CONDUCT with conduct region"]
    render --> sup[".github SUPPORT docs-aware with lifecycle"]
    render --> disc[".github DISCUSSION_TEMPLATE q-and-a seeded"]
    render --> a11y[".github ACCESSIBILITY surface-aware WCAG target"]
    render --> seed["Seed-once ROADMAP ADOPTERS FUNDING"]
    comm[".config/community.toml"] --> repogen["mise run repo:gen"]
    seed --> repogen
    repogen --> coc
    repogen --> si["security-insights.yml all 12 funding keys"]
    repogen --> settings["settings.toml with accessibility and discussion block"]
    settings --> slim["ubuntu-slim policy-review zero-SaaS"]
    coc --> docs["Zensical include_root docs/project"]
    sup --> docs
    a11y --> docs
    seed --> docs
```

##### Flow B — Account/Organization `.github` Defaults Rendering (`mise run defaults`)

Current (As-Is):

```mermaid
flowchart LR
    defcfg[".config/defaults.yml"] --> deftool["template-tools defaults"]
    deftpl["defaults templates plus T21 Vuln form"] --> deftool
    coctpl["template .github CODE_OF_CONDUCT unused links"] --> deftool
    deftool --> out["renders/github-defaults missing a11y PR org-profile"]
    out --> badlbl["Issue forms use type:bug and type:feature"]
    out --> pubnote["README claims public repos only"]
    out --> ghdef["owner .github repo fallback"]
```

Ideal (Target):

```mermaid
flowchart LR
    defcfg[".config/defaults.yml with is_org flag"] --> deftool["template-tools defaults"]
    deftpl["defaults incl T21 Vuln a11y PR and is_org"] --> deftool
    coctpl["template .github CODE_OF_CONDUCT clean import"] --> deftool
    deftool --> out["renders/github-defaults full fallback set"]
    out --> stdlbl["Issue forms use bug and enhancement"]
    out --> visnote["README documents public and private inheritance"]
    out --> ghdef["owner .github repo fallback"]
    ghdef --> nontpl["Non-template repos inherit defaults"]
    ghdef --> tplrepo["Template repos override locally"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Ideal Action | Gap / Decision |
| :--- | :--- | :--- | :--- | :--- |
| `.github/CODE_OF_CONDUCT.md` (`template/.github/CODE_OF_CONDUCT.md.jinja`) | `Template-managed` + `Derived` `conduct` region (`_community.py`) | Flow A (`repo:gen`), Flow B (`defaults` include), `docs/project/code-of-conduct.md`, `security-insights.yml`, `reuse lint` | Remove unused `links` import; add `<!-- >>> template:conduct -->` region | `G1`, `G10` (`D1.1: A`, `D1.2: A`) |
| `LICENSES/CC-BY-SA-4.0.txt` (`template/LICENSES/`) | `Template-managed` | Flow A + Flow B (`render_defaults`), `reuse lint` | Keep verbatim | `G10` (`S3`) |
| `.config/community.toml` (`template/.config/community.toml.jinja`) | `Seed-once` / `Project-owned` (**`T24` active**) | Flow A (`repo:gen` -> `_community.py`, `_metadata.py`), `CODEOWNERS` | Keep `T24` edits + clarify `[conduct] contact` GitHub-profile privacy/alias guidance | `G1`, `G8` (`D1.2: A`, `D1.3: A`, `C4`) |
| `.github/SUPPORT.md` (`template/.github/SUPPORT.md.jinja`) | `Template-managed` (confirm optional `repo:gen` sync in `C1`) | Flow A (GitHub issue sidebar, `docs/project/support.md`, `security-insights.yml`, `README.md`) | Keep `T08` `Agent Task` guard; gate Docs on `docs` block; direct `?template=` links; link `SECURITY.md#supported-versions` / `versioning.md` | `G5` (`D2.1: A`, `C1`) |
| `.github/ACCESSIBILITY.md` (`template/.github/ACCESSIBILITY.md.jinja`) | `Template-managed` | Flow A (GitHub Overview tab, `docs/project/accessibility.md`, `web-test-e2e`) | Fix `minimal`/`general` fallback; add target-vs-conformance, `web-test-e2e` note (`C3`), contributor/agent, no-disclosure, review cadence | `G2` (`D3.1: A`, `C3`) |
| `.github/settings.toml` (`LABELS` in `template/.config/mise/tasks/repo/gen.jinja`) | `Project-owned` + `Derived` `>>> repo:gen >>>` (**`T24` active**) | Flow A (`repo:gen` -> `repo:apply` GitHub labels; `denied_events` blocks discussion CI triggers) | Add `accessibility` label beside `T24`; preserve zero-SaaS Actions policies | `G2`, `Q4` (`D3.2: A`, `C4`) |
| `.github/ISSUE_TEMPLATE/*.yml` & `.github/DISCUSSION_TEMPLATE/q-and-a.yml` | `Template-managed` (`question.yml` if `!github_discussions`) + `Seed-once` `q-and-a.yml` (`_skip_if_exists`) | Flow A (GitHub Issue/Discussion chooser, `TestIssueForms`) | Default `github_discussions = false`; seed `DISCUSSION_TEMPLATE/q-and-a.yml`; confirm routing sync (`C1`) | `G9` (`D2.2: W`, `C1`) |
| `ROADMAP.md` & `ADOPTERS.md` | `Seed-once` (`_skip_if_exists`) | Flow A (`docs/project/{roadmap,adopters}.md`, `README.md`, `security-insights.yml`) | Keep single `roadmap` flag + `T04` `_readme.py` link (`S4`); add proposal note + optional `Contact` | `G7`, `Q3` (`D4.2: A`) |
| `.github/FUNDING.yml` | `Seed-once` (`_skip_if_exists` proposed; currently `Template-managed`) | Flow A (GitHub Sponsor button, `security-insights.yml`) | Move to `_skip_if_exists` + `spdx('#')` header (`Q1`) | `G6`, `Q1` (`D4.1: A`) |
| `.config/mise/tasks/repo/{_community,_metadata,_readme}.py` | `Template-managed` (`mise run self`; **`T24` active**) | Flow A (`repo:gen` -> `CODE_OF_CONDUCT.md`, `security-insights.yml`, `README.md`) | Wire `conduct()` + parse all 12 `FUNDING.yml` keys beside `T24`; keep `T04` `_readme.py` (`S4`) | `G1`, `G6`, `C4` (`D1.2: A`, `D4.1: A`) |
| `.github/workflows/maintenance.yml` (`policy-review`) | `Template-managed` (`ubuntu-slim`, zero-SaaS; **`T24` active**) | Flow A/B (annual `policy-review` cron `19 9 2 1 *`) | Keep `T19`/`T24` items + confirm appending CoC/A11Y/SUPPORT review line (`C3`) | `D3.1: A`, `C3`, `C4` |
| `docs/project/*` & `docs/concepts/*` | `Template-managed` wrappers + `Project-owned` essays | Flow A (`include_root()` in `macros.py`, `zensical.toml`, `docs:build`) | Keep `include_root()` (`S2`); write newcomer Stage D essay (`C6`) + sync `T03`/`T08`/`T15`/`T16` docs (`C5`) | `S2`, `C5`, `C6` |
| `defaults/**`, `.config/defaults.yml`, `src/template_tools/defaults.py` | `Generator-only` (`mise run defaults`) | Flow B (`.renders/github-defaults` for `<owner>/.github`, `TestGithubDefaults`) | Preserve `T21` `VULNERABILITY_REPORT.yml` (`S5`); add `ACCESSIBILITY.md`, `PULL_REQUEST_TEMPLATE.md`, `is_org` org templates (`C2`); fix visibility docs & `bug`/`enhancement` labels | `G1`, `G3`, `G4`, `S5` (`D4.3: B`, `D4.4: A`, `C2`) |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Disjoint & quick-win alignments:** `T21` already shipped `defaults/.github/VULNERABILITY_REPORT.yml.jinja` (`S5`). Adding `defaults/ACCESSIBILITY.md.jinja`, `defaults/.github/PULL_REQUEST_TEMPLATE.md.jinja` (`Use of AI` + DCO), `is_org` org templates (`D4.3: B`, `C2`), `bug`/`enhancement` labels (`D4.4: A`), `SUPPORT.md.jinja` (`D2.1: A`), `DISCUSSION_TEMPLATE/q-and-a.yml.jinja` (`D2.2: W`, `C1`), and `ROADMAP.md`/`ADOPTERS.md` (`D4.2: A`) touches zero protected paths.
- **Coordinating `T24`-shared & `[PROTECTED]` files (`C4`):** Re-read live `_community.py.jinja`, `_metadata.py.jinja`, `community.toml.jinja`, `gen.jinja`, and `maintenance.yml.jinja` immediately before Stage C edits so every `T24` change stays intact, apply T25's disjoint hunks (`conduct()`, 12-platform `FUNDING.yml` parsing, `accessibility` label, `[conduct]` comment, optional `policy-review` bullet), and propagate once via `mise run self && mise run gen && mise run format && mise run snapshots`.
- **Simplified zero-SaaS CI/CD fit (`C3`):** Add **zero** new CI workflows, external GitHub Actions, or third-party accessibility/SaaS platforms. Existing `core` checks (`repo:gen --check`, `reuse`, `rumdl`, `typos`, `repo:apply --check`), `web-test-e2e` (Playwright + `axe` + static Lighthouse), `settings.toml` `denied_events` blocking `discussion`/`discussion_comment`, and `ubuntu-slim` `policy-review` cover all T25 invariants.
- **Cross-topic doc consistency (`T01`–`T23` completed -> `C5`) & newcomer Stage D framing (`C6`):** Register `docs/concepts/files/community-health-and-org-defaults.md` in `docs/concepts/index.md` and `zensical.toml`, apply 1–2 line consistency syncs to completed `T03` (`generated-and-owned-files.md`), `T08` (`contributing-and-pr-experience.md`), `T15` (`scheduled-hygiene-and-security-workflows.md`), and `T16` (`github-settings-and-bots-app.md`) essays, and structure Stage D as a newcomer-friendly conceptual guide focused on general architecture and rationale rather than gap-analysis history.

## Stage B — Reconciliation Decision *(Round 2 Confirmation Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, `defaults/`, `copier.yml`, `src/`, or write the final `docs/concepts/` essay until Round 2 confirmations (`C1`–`C6`) below are approved.
>
> **Interactive Decision Package:** Open [`.renders/decision-25-community-health-and-org-defaults.html`](../../.renders/decision-25-community-health-and-org-defaults.html) for pre-loaded Turn 1 decisions (`D1.1`–`D4.4`), Round 2 alignment cards (`C1`–`C6`), conflict detection, and one-click `DECISIONS: T25-R2` export.

### Turn 1 Locked Decisions (`D1.1`–`D4.4` + `S1`–`S5`, Submitted `2026-11-29`)

| ID | Topic | Submitted Choice | `2026-11-29` Live-Disk Alignment | Status |
| :--- | :--- | :--- | :--- | :--- |
| **S1–S5** | Settled Defaults (`SETTLED_OVERRIDES: none`) | `S1` (`.github/` placement), `S2` (`include_root()` mirroring), `S3` (`CC-BY-SA-4.0` isolation), `S4` (`T04`/`T08` fixes), `S5` (**`T21` already shipped `defaults/.github/VULNERABILITY_REPORT.yml.jinja`**) | Fully aligned with `T01`–`T23` | `Locked (Turn 1)` |
| **D1.1** | `L1` · Code of Conduct Format | **A:** Keep Contributor Covenant 3.0 verbatim (`CC-BY-SA-4.0`) | Clean; isolated under `LICENSES/CC-BY-SA-4.0.txt` | `Locked (Turn 1)` |
| **D1.2** | `L1` · Wire `[conduct]` Contact | **A:** Wire `<!-- >>> template:conduct -->` in `_community.py` & drop unused `links` import | Disjoint inside `T24`-active `_community.py.jinja`; confirm timing (`C4`) | `Locked (Turn 1)` |
| **D1.3** | `L1` · Empty `conduct_contact` | **A:** Keep optional `""` default + add alias-mailbox warning comments | Disjoint `[conduct]` comment inside `T24`-active `community.toml.jinja` (`C4`) | `Locked (Turn 1)` |
| **D2.1** | `L2` · `.github/SUPPORT.md` | **A:** Gate Docs on `docs` block + direct `?template=` links + `SECURITY.md#supported-versions` | Keeps `T08`'s `'form' in agent_intake` guard cleanly | `Locked (Turn 1)` |
| **D2.2** | `L2` · Discussions Default & Template | **W:** *"default to github discussions off but ensure that the discussions template is seeded and if it is turned on the questions / discussions route to that rather than issues."* | Seeds `.github/DISCUSSION_TEMPLATE/q-and-a.yml`; `denied_events` blocks CI triggers; confirm sync mode (`C1`) | `Locked (Turn 1)` |
| **D3.1** | `L3` · `.github/ACCESSIBILITY.md` | **A:** Fix `minimal`/`general` fallback + add target-vs-conformance, agent/contributor, no-disclosure & review notes | Pairs with `web-test-e2e` and zero-SaaS `policy-review`; confirm `C3` | `Locked (Turn 1)` |
| **D3.2** | `L3` · Accessibility Issue Label | **A:** Add `accessibility` label in `LABELS` (`repo/gen.jinja` -> `settings.toml`) | Matches GitHub `2026-11-05` built-in label; coordinate `gen.jinja` (`C4`) | `Locked (Turn 1)` |
| **D4.1** | `L4` · `.github/FUNDING.yml` Ownership | **A:** Keep single `funding: str` + `_skip_if_exists` + `spdx('#')` + parse 12 platforms in `_metadata.py` | Disjoint `133-141` block in `T24`-active `_metadata.py.jinja` (`C4`) | `Locked (Turn 1)` |
| **D4.2** | `L4` · `ROADMAP.md` & `ADOPTERS.md` | **A:** Keep single `roadmap: bool` toggle + add proposal & optional-Contact notes | Preserves `T04`'s `_readme.py.jinja` `ROADMAP.md` link (`S4`) | `Locked (Turn 1)` |
| **D4.3** | `L4` · `<owner>/.github` Org Defaults | **B:** Add missing defaults + fix public/private visibility docs + add `is_org: bool` for org defaults | **Updated (`S5`):** `T21` already shipped `VULNERABILITY_REPORT.yml`; T25 adds `ACCESSIBILITY.md`, `PULL_REQUEST_TEMPLATE.md`, `is_org`; confirm org scope (`C2`) | `Locked (Turn 1)` |
| **D4.4** | `L4` · Default Issue Form Labels | **A:** Switch `defaults/` issue forms from `type:bug`/`type:feature` to `bug`/`enhancement` | Clean; zero conflicts | `Locked (Turn 1)` |

### Round 2 Confirmation Points (`C1`–`C6` — Open for Sign-Off Before Stage C/D)

1. **`C1` (`D2.2: W` + `T04`/`T16` + Zero-SaaS CI — `.github/DISCUSSION_TEMPLATE/` Seeding & Routing Sync):**
   - **Option A (`★ Recommended`):** Always seed `.github/DISCUSSION_TEMPLATE/q-and-a.yml` (listed in `_skip_if_exists` so it stays dormant when `has_discussions = false`) + keep Copier-time routing (`github_discussions = true` removes `question.yml`, adds the Discussions contact link in `ISSUE_TEMPLATE/config.yml`, and switches `SUPPORT.md`; `README.md` also switches dynamically via `_readme.py` reading `settings.toml`, and `denied_events` continues blocking `discussion`/`discussion_comment` CI events).
   - **Option B:** Always seed `q-and-a.yml` AND extend `mise run repo:gen` (`_community.py`) to dynamically splice `SUPPORT.md` (`<!-- >>> template:support -->`) and `ISSUE_TEMPLATE/config.yml` from `.github/settings.toml` `has_discussions`.
   - **Option C:** Render `.github/DISCUSSION_TEMPLATE/q-and-a.yml` only when `github_discussions = true` (omits dormant template when Discussions are off — conflicts with `D2.2: W`).
2. **`C2` (`D4.3: B` + `S5` (`T21`) + `T19` — `defaults/` Org Scope when `is_org: true`):**
   - Preserve `T21`'s `defaults/.github/VULNERABILITY_REPORT.yml.jinja`, add `defaults/ACCESSIBILITY.md.jinja` and generic `defaults/.github/PULL_REQUEST_TEMPLATE.md.jinja` (`## Use of AI` + DCO checklist), fix public/private wording, and add `is_org: false` in `.config/defaults.yml`.
   - **Option A (`★ Recommended`):** When `is_org: true`, render **`profile/README.md` AND `.github/DISCUSSION_TEMPLATE/q-and-a.yml`**.
   - **Option B:** When `is_org: true`, render **`profile/README.md` only** (keep `DISCUSSION_TEMPLATE/` per-repository only).
3. **`C3` (`D3.1: A` + `T15`/`T19`/`T24` + Simplified Zero-SaaS CI/CD — `policy-review` & `web-test-e2e`):**
   - **Option A (`★ Recommended`):** Keep `maintenance.yml` `policy-review` zero-checkout / zero-SaaS on `ubuntu-slim` (`cache-mode: none`, off-`:00` cron `19 9 2 1 *`), preserve `T19`/`T24` checklist items, append 1 bullet for reviewing `.github/{ACCESSIBILITY,CODE_OF_CONDUCT,SUPPORT}.md`, and cite `web-test-e2e`'s existing Playwright + `axe` + Lighthouse CI checks in `ACCESSIBILITY.md.jinja` when `'web' in enabled_blocks`.
   - **Option B:** Leave `maintenance.yml.jinja` untouched and rely on `ACCESSIBILITY.md` prose alone.
4. **`C4` (`T24` In-Progress Coordination on Shared Files):**
   - **Option A (`★ Recommended`):** Merge cleanly alongside `T24`'s live edits (re-reading `_community.py.jinja`, `_metadata.py.jinja`, `community.toml.jinja`, `gen.jinja`, and `maintenance.yml.jinja` on disk right before Stage C edits so all `T24` work stays intact, then running one clean `mise run self && mise run gen && mise run snapshots` pass).
   - **Option B:** Defer `T24`-shared edits (`D1.2`, `D1.3`, `D3.2`, `D4.1`, `C3`) until `T24` completes; apply only disjoint files first.
5. **`C5` (`T01`–`T23` Completed Sibling Concept Docs Consistency Sync):**
   - **Option A (`★ Recommended`):** Register T25 in `docs/concepts/index.md` + `zensical.toml` **and** apply targeted 1–2 line sync updates across `docs/concepts/architecture/generated-and-owned-files.md` (`T03`), `docs/concepts/files/contributing-and-pr-experience.md` (`T08`), `docs/concepts/workflows/scheduled-hygiene-and-security-workflows.md` (`T15`), and `docs/concepts/workflows/github-settings-and-bots-app.md` (`T16`).
   - **Option B:** Register T25 in `docs/concepts/index.md` + `zensical.toml` only; defer edits to completed sibling essays.
6. **`C6` (Stage D General-Approach Framing & Explicit `[PROTECTED]` Path Authorization):**
   - **Option A (`★ Recommended`):** Approve the newcomer-first Stage D outline for `docs/concepts/files/community-health-and-org-defaults.md` (below) **and** authorize Stage C edits to `[PROTECTED]` files (`CODE_OF_CONDUCT.md.jinja`, `community.toml.jinja`, `repo/{_community.py,_metadata.py,gen}.jinja`, `maintenance.yml.jinja`) + `mise run self` / `gen` / `snapshots` propagation.
   - **Option B:** Authorize Stage C `[PROTECTED]` edits only; review the Stage D concept doc draft separately before writing it.

### Stage D Concept Doc Framing *(Newcomer-First General Approach)*

To address the maintainer's guidance against over-indexing on gap-analysis items, `docs/concepts/files/community-health-and-org-defaults.md` (`technical` profile) will teach the overarching architecture, rationale, and portability patterns so any newcomer can immediately grasp, reuse externally, or extend it internally:

1. **Why Community Health Needs Layered Defaults:** How `.github/` precedence, repository-level overrides vs. `<owner>/.github` inheritance, license heterogeneity (`CC-BY-SA-4.0` inside `Apache-2.0`), and noise-free issue/discussion routing work together.
2. **How the Architecture Works:** One end-to-end Mermaid diagram + four architectural pillars:
   - *Restorative, license-isolated Code of Conduct & live contact wiring*
   - *Honest, surface-accurate Accessibility commitments & low-ceremony triage (`accessibility` label, `NO_COLOR`, Playwright/`axe`/Lighthouse)*
   - *Intentional support routing across Issues vs. Discussions (`config.yml`, `question.yml`, seeded `DISCUSSION_TEMPLATE/q-and-a.yml`, release lifecycle pointers)*
   - *Seed-once maturity artifacts (`ROADMAP.md`, `ADOPTERS.md`, `FUNDING.yml`) & `<owner>/.github` organizational defaults (`is_org`)*
3. **Design Trade-Offs and Scope Boundaries:** Clear trade-off table (verbatim vs. stub CoC; Issues vs. Discussions defaults; target vs. verified conformance; single-prompt + `_skip_if_exists` vs. complex prompt schemas; personal vs. org defaults).
4. **Adopting Outside `markurtz/template` & Extending Internally:** Actionable patterns teams can copy into standalone repos without Copier, paired with where to customize inside `markurtz/template`.
5. **See Also and Standards References:** Links to adjacent `docs/concepts/` pages and primary external specifications.

### Disposition per Gap

| Gap | Proposed Path Forward | Disposition | Rationale | Cost (Change vs. Leave) |
| :--- | :--- | :--- | :--- | :--- |
| **`G1`: Dead `[conduct] contact` config & unused `links` import (`D1.2: A`, Flow A/B)** | Drop unused `includes/links.jinja` import from `template/.github/CODE_OF_CONDUCT.md.jinja`, add `<!-- >>> template:conduct -->` region, wire `conduct(community)` in `_community.py.jinja`, and drop dummy `links` keys in `defaults.py`. | `Locked (Turn 1 D1.2: A; confirm C4)` | Makes `.config/community.toml` `[conduct] contact` live and clean; disjoint inside `T24`-active `_community.py.jinja`. **`[PROTECTED]`** | **Change:** 3–4 files alongside `T24` + snapshots. **Leave:** Silent no-op config. |
| **`G2`: `ACCESSIBILITY.md` accuracy, Nov 2026 notes & label (`D3.1: A`, `D3.2: A`, Flow A)** | Fix `ACCESSIBILITY.md.jinja:29-32` (`minimal`/`general`), add WCAG target-vs-conformance disclaimer, contributor/agent + `web-test-e2e` note (`C3`), non-disclosure note, yearly review tie-in (`C3`), and add `accessibility` label in `repo/gen.jinja` (`Q4`). | `Locked (Turn 1 D3.1/D3.2: A; confirm C3, C4)` | Fixes false CLI claim and aligns with W3C WAI + GitHub `2026-11-05` + zero-SaaS `policy-review`. **`[PROTECTED]`** (`gen.jinja` -> `settings.toml`, `maintenance.yml.jinja`) | **Change:** 2–3 files + snapshots. **Leave:** False CLI claim + missing label. |
| **`G3`: `defaults/` completeness, `is_org` & visibility docs (`D4.3: B`, `S5`, Flow B)** | **Preserve `T21`'s `defaults/.github/VULNERABILITY_REPORT.yml.jinja` (`S5`).** Add `defaults/ACCESSIBILITY.md.jinja`, `defaults/.github/PULL_REQUEST_TEMPLATE.md.jinja`, `is_org: false` in `.config/defaults.yml`, org `profile/README.md` (+ `q-and-a.yml` per `C2`), and fix *"public or private"* docs in `defaults/README.md.jinja` + `defaults.py`. | `Locked (Turn 1 D4.3: B + S5; confirm C2)` | Honors `D4.3: B` cleanly on top of `T21`'s landed vulnerability form with zero snapshot churn. | **Change:** `defaults/` + `.config/defaults.yml` + `defaults.py` + `TestGithubDefaults`. **Leave:** Outdated visibility docs & missing defaults. |
| **`G4`: Broken issue labels in `defaults/.github/ISSUE_TEMPLATE/` (`D4.4: A`, Flow B)** | Change `type:bug` -> `bug` and `type:feature` -> `enhancement` in `defaults/.github/ISSUE_TEMPLATE/{bug_report,feature_request}.yml.jinja`. | `Locked (Turn 1 D4.4: A)` | Built-in labels work on every non-template GitHub repo. | **Change:** 2 lines. **Leave:** Broken auto-labelling. |
| **`G5`: `SUPPORT.md` size accuracy, links & lifecycle (`D2.1: A`, `T08` partial, Flow A)** | Keep `T08`'s `'form' in agent_intake` guard; gate Docs bullet on `'docs' in enabled_blocks`, standardize `?template=` links, and link `SECURITY.md#supported-versions` (+ `versioning.md` when `docs` on). | `Locked (Turn 1 D2.1: A; confirm C1)` | Eliminates broken docs advertisement in `minimal` and surfaces `OSPS-DO-04/05`. | **Change:** `SUPPORT.md.jinja` + snapshots. **Leave:** `minimal` advertises missing guides. |
| **`G6`: `FUNDING.yml` project ownership & 12-platform Insights (`D4.1: A`, Flow A)** | Add `.github/FUNDING.yml` to `_skip_if_exists` in `copier.yml`, switch header to `spdx('#')`, and parse all 12 platforms in `_metadata.py.jinja:133-141`. | `Locked (Turn 1 D4.1: A; confirm C4)` | Preserves user-added funding keys on `copier update` and exports non-GitHub URLs to Security Insights. **`[PROTECTED]`** (`_metadata.py.jinja`) | **Change:** 3 files beside `T24` + test. **Leave:** Updates clobber multi-platform keys. |
| **`G7`: `ROADMAP.md` / `ADOPTERS.md` polish (`D4.2: A`, `T04` partial, Flow A)** | Keep single `roadmap: bool` toggle and `T04`'s `_readme.py` link (`S4`); add proposal note to `ROADMAP.md.jinja` and mark `Contact` optional in `ADOPTERS.md.jinja`. | `Locked (Turn 1 D4.2: A)` | Meets CNCF roadmap-process clarity with zero `copier.yml` bloat. | **Change:** 2 template files + test. **Leave:** Missing proposal guidance. |
| **`G8`: Optional empty `conduct_contact` guidance (`D1.3: A`, Flow A/B)** | Keep `conduct_contact = ""` optional; clarify alias warning comment in `template/.config/community.toml.jinja` and `.config/defaults.yml`. | `Locked (Turn 1 D1.3: A; confirm C4)` | Protects maintainer email privacy while preventing silent reporting dead ends. **`[PROTECTED]`** (`community.toml.jinja`) | **Change:** 2 comment lines beside `T24`. **Leave:** Unclear profile-visibility risk. |
| **`G9`: Seeded Discussions readiness with `github_discussions = false` (`D2.2: W`, Flow A)** | Keep `github_discussions = false` default, always seed `.github/DISCUSSION_TEMPLATE/q-and-a.yml` (`_skip_if_exists`), route Q&A to Discussions when turned on (`question.yml` omitted, `config.yml` + `SUPPORT.md` + `README.md` switched), and keep `denied_events` blocking `discussion` CI triggers. | `Locked (Turn 1 D2.2: W; confirm C1)` | Delivers Turn 1 write-in directly while preserving zero-SaaS CI/CD event isolation. | **Change:** `DISCUSSION_TEMPLATE/q-and-a.yml.jinja`, `copier.yml`, tests/snapshots. **Leave:** Unseeded Discussions form. |
<!-- REUSE-IgnoreStart -->
| **`G10`: CC 3.0 verbatim + `CC-BY-SA-4.0` isolation (`D1.1: A`, `S3`)** | Keep verbatim CC 3.0 with `SPDX-License-Identifier: CC-BY-SA-4.0` and `LICENSES/CC-BY-SA-4.0.txt`. | `Locked (Turn 1 D1.1: A)` | Current `2025-07-28` upstream text + clean REUSE 3.3 compliance. | **Change:** None. **Leave:** Intentional design. |
<!-- REUSE-IgnoreEnd -->

### Planned Stage C System Changes *(Pending `C1`–`C6` Confirmation)*

*(Items marked `[PROTECTED]` modify files or propagate via `mise run self` to paths `AGENTS.md` reserves for maintainer review. Disjoint updates relative to in-progress `T24` are noted explicitly.)*

- [x] **Turn 1 + Round 2 Unblocked Stage C Edits Applied (`2026-11-29`):**
  - `copier.yml` (`_skip_if_exists` for `.github/FUNDING.yml` & `.github/DISCUSSION_TEMPLATE/*`, plus `[conduct]` comment).
  - `template/.github/CODE_OF_CONDUCT.md.jinja` (dropped unused `links` import; added `<!-- >>> template:conduct -->` region guarded cleanly for `defaults/`), `template/.config/community.toml.jinja` (`CODE_OF_CONDUCT.md` header + alias-mailbox privacy comment).
  - `template/.github/SUPPORT.md.jinja` (`docs`-gated docs bullet, `?template=` deep links, `SECURITY.md#supported-versions` + `versioning.md`), `template/.github/DISCUSSION_TEMPLATE/q-and-a.yml.jinja` (always-seeded dormant form).
  - `template/.github/ACCESSIBILITY.md.jinja` (accurate `minimal`/`general` fallback, WCAG 2.2 AA target-vs-conformance disclaimer, contributor/agent + `web-test-e2e` note, non-disclosure note, annual review), `template/.github/workflows/maintenance.yml.jinja` (appended 1 bullet to zero-SaaS `ubuntu-slim` `policy-review`).
  - `template/.github/{% if funding | default('') %}FUNDING.yml{% endif %}.jinja` (`spdx('#')`), `template/{% if roadmap | default(false) %}ROADMAP.md{% endif %}.jinja` & `ADOPTERS.md` (proposal & optional Contact notes).
  - `defaults/` + `.config/defaults.yml` + `src/template_tools/defaults.py` (preserved `T21` `VULNERABILITY_REPORT.yml.jinja`, added `ACCESSIBILITY.md.jinja`, `PULL_REQUEST_TEMPLATE.md.jinja`, `profile/{% if is_org %}README.md{% endif %}.jinja`, `.github/DISCUSSION_TEMPLATE/{% if is_org %}q-and-a.yml{% endif %}.jinja`, `bug`/`enhancement` labels, public/private visibility fixes, cleaned context keys).
  - `tests/integration/test_{root_files,github_files}.py` (expanded defaults, `is_org`, `ACCESSIBILITY.md`, `SUPPORT.md`, `DISCUSSION_TEMPLATE/q-and-a.yml`, `conduct` region, 12-platform `FUNDING.yml` -> `security-insights.yml`, `accessibility` label, `policy-review`).
- [x] **Protected `.config/mise/tasks/repo/` Template Edits & Propagation (`2026-11-29`):**
  - Maintainer applied `.renders/t25-protected-patches.patch` to `template/.config/mise/tasks/repo/{_community.py,_metadata.py,gen}.jinja` (`conduct()`, 12-platform `_funding_url()`, `"accessibility"` label), and propagated cleanly via `mise run self && mise run gen && mise run format && mise run snapshots`.
- [x] **Stage D Concept Doc & Sibling Syncs Applied (`2026-11-29`):**
  - Authored newcomer-first `docs/concepts/files/community-health-and-org-defaults.md`, registered in `docs/concepts/index.md` and `zensical.toml`, synced `T03`, `T08`, `T15`, `T16`, and `T24` sibling essays, added `Tourani` to `.config/vale/styles/config/vocabularies/Project/accept.txt`, and updated `plans/docs-deep-dives-prd.md` (`T25`).

### Sign-Off Record

- **Decision Status:** `Approved & Complete (Turn 1 D1.1–D4.4 + Settled Defaults S1–S5 + Round 2 C1–C6: A)`
- **Approved By:** `Maintainer (DECISIONS: T25 & DECISIONS: T25-R2)`
- **Date:** `2026-11-29`
- **Notes:** `Maintainer approved D1.1–D4.4 (with D2.2 write-in) and C1–C6: A on 2026-11-29, applied the protected repo-task patch, and approved final verification.`

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:** All template files (`copier.yml`, `template/.github/{CODE_OF_CONDUCT.md,SUPPORT.md,ACCESSIBILITY.md,DISCUSSION_TEMPLATE/q-and-a.yml,FUNDING.yml,workflows/maintenance.yml}.jinja`, `template/.config/{community.toml.jinja,mise/tasks/repo/{_community.py,_metadata.py,gen}.jinja}`, `template/{ROADMAP,ADOPTERS}.md.jinja`), `defaults/**`, `.config/defaults.yml`, `src/template_tools/defaults.py`, `tests/integration/test_{root_files,github_files}.py`, plus `mise run self && mise run gen && mise run format && mise run snapshots`.
- **Checks Run:** `mise run check`, `mise run self --check`, `mise run defaults`, `uv run pytest tests/integration/test_github_files.py`, and full `mise run python:test-int`.

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/files/community-health-and-org-defaults.md` (`technical` profile, newcomer-first general architectural overview)
- **Shared File Updates:** `zensical.toml`, `docs/concepts/index.md`, `.config/vale/styles/config/vocabularies/Project/accept.txt`, `plans/docs-deep-dives-prd.md`, plus consistency syncs in `docs/concepts/architecture/generated-and-owned-files.md` (`T03`), `docs/concepts/files/contributing-and-pr-experience.md` (`T08`), `docs/concepts/files/governance-and-maintainers.md` (`T24`), `docs/concepts/workflows/scheduled-hygiene-and-security-workflows.md` (`T15`), and `docs/concepts/workflows/github-settings-and-bots-app.md` (`T16`).
- **Verification Results:**
  - [x] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (verified by `test_docs_site.py` and `core:lint`)
  - [x] `mise run format --check && mise run check` (`exit 0`, `251` unit tests passed)
  - [x] `mise run self --check` (`self-hosted files are current`)
  - [x] `mise run docs:links && mise run docs:prose` (`11668 OK / 0 Errors`, `0` Vale errors across `71` files)
  - [x] `mise run defaults` (`exit 0`)
  - [x] `uv run pytest tests/integration/test_github_files.py` (`exit 0`) & `mise run python:test-int` (`exit 0`)

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
