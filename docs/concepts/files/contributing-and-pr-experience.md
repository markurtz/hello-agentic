---
title: "Designing CONTRIBUTING.md, Issue Forms, and PRs"
description: "How to separate social contribution contracts from setup manuals, structure YAML issue forms, keep squash-merged PR bodies clean, and enforce Conventional Commits with human-only DCO checks."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Designing `CONTRIBUTING.md`, Issue Forms, and PRs

Most open-source contribution pipelines fail quietly at the seams: contributor guides mix legal sign-off rules with pages of toolchain setup, bug forms trap screenshots inside code fences, pull request templates copy boilerplate comments into squashed Git commits, and low-effort AI submissions exhaust volunteer reviewers. Splitting social policy from operational manuals and pairing structured intake forms with decoupled CI checks keeps onboarding fast while protecting maintainer bandwidth.

- **Separate contract from manual:** Keep `.github/CONTRIBUTING.md` focused on scope boundaries, intake routing, legal sign-off, and review expectations while delegating installation commands and task verbs to `DEVELOPING.md`.
- **Enforce usable context upfront:** Route issues through schema-validated YAML forms (`blank_issues_enabled: false`), separate shell log blocks from image uploads, and never put CI-triggering labels on public forms.
- **Keep merge history and accountability intact:** Enforce Conventional Commit PR titles and human-only DCO sign-off in separate workflows while storing template license metadata outside `PR_BODY` squash commits.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Engineers building contributor workflows, maintainers adapting `markurtz/hello-agentic`, and teams adopting structured intake and human-only DCO governance elsewhere.
> - **Core Pattern:** Scoped social guide with derived policy regions, safe YAML issue forms, `PR_BODY`-clean pull request templates, decoupled commit-title validation, and in-repo DCO checks.
> - **Standards:** OpenSSF OSPS Baseline `v2026.08.28` (`OSPS-GV-03`, `OSPS-DO-02`, `OSPS-LE-01`), OpenSSF Security Insights `v2.2.0`, Conventional Commits `1.0.0`, Developer Certificate of Origin `1.1`, and GitHub Form Schema.

## Why Contribution Pipelines Break Under Real Traffic

GitHub discovers [`CONTRIBUTING.md`](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/setting-guidelines-for-repository-contributors) automatically in `.github/`, repository root, or `docs/` precedence (falling back to an organization's `.github` repository) and banners it above new issues and pull requests. Under the [OpenSSF OSPS Baseline](https://github.com/ossf/security-baseline/blob/main/baseline/OSPS-GV.yaml), mature projects must publish clear contribution acceptance rules (`OSPS-GV-03.01` and `OSPS-GV-03.02`), document [how to report defects](https://github.com/ossf/security-baseline/blob/main/baseline/OSPS-DO.yaml) (`OSPS-DO-02.01`), and verify contributors' [right to commit](https://github.com/ossf/security-baseline/blob/main/baseline/OSPS-LE.yaml) (`OSPS-LE-01.01`), while [OpenSSF Security Insights](https://github.com/ossf/security-insights) links machine-readable `contributing-guide` and `review-policy` metadata straight back to `CONTRIBUTING.md`.

Under real contributor traffic, four structural mistakes erode those controls:

- **Mixed-purpose contributor guides:** Packing OS packages, environment variables, and build matrices into `CONTRIBUTING.md` buries acceptance boundaries beneath operational clutter. Active multi-stack repositories such as [`grafana/grafana`](https://github.com/grafana/grafana/blob/main/CONTRIBUTING.md) and [`ghostty-org/ghostty`](https://github.com/ghostty-org/ghostty/blob/main/CONTRIBUTING.md) separate the contributor contract from the developer handbook (`developer-guide.md` or `HACKING.md`).
- **Broken media fields and over-privileged auto-labels:** In [GitHub's Form Schema](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-githubs-form-schema), adding `render:` (such as `render: shell`) wraps responses in a code block and disables file attachments and Markdown rendering—turning pasted bug screenshots into plain text links. Meanwhile, top-level `labels:` on any issue form apply unconditionally regardless of caller permissions, letting outside users fire CI automation if a workflow-triggering label appears on a public form.
- **Template headers polluting Git history:** Under [GitHub repository merge settings](https://docs.github.com/en/rest/repos/repos#update-a-repository), configuring `squash_merge_commit_message = "PR_BODY"` copies the pull request description verbatim into the commit on `main`. Any license comment or empty template header inside `.github/PULL_REQUEST_TEMPLATE.md` ends up in every squashed commit message.
- **AI spam and legal ambiguity:** Between late 2025 and 2026, low-effort automated submissions forced maintainers to draw explicit lines: [`curl/curl`](https://github.com/curl/curl/blob/master/docs/BUG-BOUNTY.md) ended its bug bounty due to fabricated reports, [`matplotlib/matplotlib#31132`](https://github.com/matplotlib/matplotlib/pull/31132) exposed autonomous agent harassment after policy-based closure, [`mitchellh/vouch`](https://github.com/mitchellh/vouch) introduced explicit contributor allowlists (`.github/VOUCHED.td`), and [`jdx/mise`](https://github.com/jdx/mise/blob/main/CONTRIBUTING.md) disabled external pull requests entirely. Alongside those defenses, [Linux kernel AI guidelines](https://github.com/torvalds/linux/blob/master/Documentation/process/coding-assistants.rst) reinforced that bots never sign the [Developer Certificate of Origin `1.1`](https://github.com/torvalds/linux/blob/master/Documentation/process/submitting-patches.rst) because only humans assume legal responsibility.

## How the Contribution and PR Architecture Works

Rather than treating contributor documentation, issue templates, PR descriptions, and merge gates as disconnected files, the pipeline connects them into four coordinated layers from first read to squash merge:

```mermaid
flowchart LR
    guide["Social contract in .github/CONTRIBUTING.md"] --> forms["YAML issue forms and off-tracker routing"]
    forms --> pr["PR_BODY-clean pull request template"]
    pr --> title["Standalone pr-hygiene.yml title and body check"]
    pr --> ci["pr.yml DCO guard and CI pipeline"]
    title --> rules["main ruleset and squash merge"]
    ci --> rules
```

### 1. Separating the Social Contract from the Operational Manual

Keeping `.github/CONTRIBUTING.md` concise means dedicating it strictly to contribution scope, communication channels, commit/PR rules, legal sign-off, and merge expectations while delegating environment setup, tool installation, and task verbs to root `DEVELOPING.md`.

Opening with `## What We Accept`, the guide welcomes fixes, docs, tests, reviews, and agreed features while explicitly refusing five common sources of maintainer drag: unapproved refactors or dependencies, AI-authored PRs targeting `good first issue` tasks reserved for human learners, submissions the author cannot explain without an AI tool, sweeping formatting or typo churn, and public security reports. Contributors are also directed not to edit `CHANGELOG.md` by hand because release notes are generated from squashed pull request titles and curated at release time (while template contributors note Copier migrations in PR descriptions). For multi-step work, stacked pull requests are welcomed via GitHub's official [`github/gh-stack`](https://github.com/github/gh-stack) CLI extension without requiring third-party stacking services.

Because response SLAs, supported PR scopes, and stale thresholds change over a project's life, `.github/CONTRIBUTING.md` uses Tier 3 hybrid marker pairs (`<!-- >>> hello-agentic:NAME -->` / `<!-- <<< hello-agentic:NAME -->`) populated by `mise run repo:gen` without touching surrounding project prose:

- **First-response SLA (`response`):** Reads `response_days` from `.config/community.toml` (default `7 days`) so stated triage commitments match maintainer capacity.
- **Known commit scopes (`scopes`):** Derives active scopes directly from `.config/blocks.toml` plus standard cross-cutting tags (`deps`, `ci`, `docs`, `release`).
- **PR and stale lifecycle (`lifecycle`):** Summarizes draft -> CI -> `CODEOWNERS` review -> squash merge alongside live thresholds from `.github/workflows/maintenance.yml` (`365` days label-only with `days-before-issue-close: -1` so open issues are never auto-closed, and `60`/`14` days only for pull requests labelled `waiting-on-author`, exempting drafts, assignees, milestones, confirmed bugs, security reports, `help wanted`, and `good first issue`).

Organizations managing many repositories also receive rendered defaults under `defaults/` (`CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `SUPPORT.md`, `ACCESSIBILITY.md`, `PULL_REQUEST_TEMPLATE.md`, `VULNERABILITY_REPORT.yml`, starter issue forms using built-in `bug` and `enhancement` labels, and optional `is_org` profile/discussion files) so smaller repositories without full local scaffolding still inherit sensible contributor guardrails.

### 2. Structured Issue Intake Without Friction or Privilege Leaks

Under [GitHub's YAML issue-form syntax](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-issue-forms), `.github/ISSUE_TEMPLATE/config.yml` sets [`blank_issues_enabled: false`](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/configuring-issue-templates-for-your-repository) so external contributors choose a purpose-built form while repository maintainers still see GitHub's `"Maintainers only"` blank-issue link. Explicit `contact_links` route vulnerability disclosures to private advisories, redirect Q&A to Discussions when enabled, and surface documentation before a new ticket opens.

| Form Template | When Included | Classification & Routing | Design Rationale |
| :--- | :--- | :--- | :--- |
| `bug_report.yml` | Always | Repo label `type:bug` | Separates shell logs (`render: shell`) from an un-rendered `screenshots` field so pasted images upload and display reliably. |
| `feature_request.yml` | Always | Repo label `type:feature` | Links `GOVERNANCE.md` for larger design changes and asks for problem context, alternatives, and contribution readiness. |
| `agent-task.yml` | `'form' in agent_intake` | **No auto-labels** | Captures goal, acceptance commands, and file boundaries for CI coding agents; avoids auto-labels so untrusted callers cannot start agent workflows, and adapts prompt text to `label` vs. `mention` triggers. |
| `question.yml` | `not github_discussions` | Repo label `type:question` | Ships automatically when Discussions are turned off (`DISCUSSION_TEMPLATE/q-and-a.yml` stays seeded dormant) and matches `.github/SUPPORT.md` channel links cleanly. |

Using repository-scoped `labels: ["type:*"]` in forms rather than account-level [GitHub Issue Types](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/managing-issue-types) keeps every classification rule version-controlled inside `.github/settings.toml` via `mise run repo:apply` and immune to external account UI renames.

### 3. Clean PR Templates, Squash Merges, and Review Rulesets

Repository merge settings in `.github/settings.toml` enforce linear squash-only history (`allow_squash_merge = true`, `squash_merge_commit_title = "PR_TITLE"`, `squash_merge_commit_message = "PR_BODY"`). Retaining `PR_BODY` preserves `## Migration` upgrade notes and `Fixes #` links directly in `main`'s commit history alongside structured context (`## Description`, `## Type of Change`, `## Test Plan`, `## Screenshots / Visuals`, `## Use of AI`, `## Agent Work`, and a concise DCO `## Checklist`).

Because [GitHub PR templates](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/creating-a-pull-request-template-for-your-repository) load `.github/PULL_REQUEST_TEMPLATE.md` raw into every PR editor—and `PR_BODY` carries that text into squashed commits—the template intentionally omits inline HTML SPDX headers. Declarative aggregate coverage in `REUSE.toml` keeps `reuse lint` green under [REUSE `3.3`](https://reuse.software/spec-3.3/) without injecting license comments into `git log`.

On the review gate in `.github/settings.toml`, `governance_model` and team size scale cleanly from solo maintainers (`0` forced self-approvals) to `council` or multi-maintainer (`>= 2`) repositories requiring an approving `CODEOWNERS` review, dismissing stale approvals on new pushes, and requiring review thread resolution before squash merge.

### 4. Decoupled Title Gates and Human-Only Legal Provenance

With squash merges copying the PR title onto `main`, [Conventional Commits `1.0.0`](https://www.conventionalcommits.org/en/v1.0.0/) rules drive SemVer bumps and release notes without forcing contributors to rewrite local work-in-progress commit subjects:

1. **Single-source scopes and optional-scope ergonomics:** `includes/ci.jinja` defines `title_types` (`feat`, `fix`, `perf`, `refactor`, `docs`, `test`, `build`, `ci`, `chore`, `revert`, `deprecate`, `release`) and `title_scopes` (enabled blocks plus `deps`, `ci`, `docs`, `release`), matching `repo:gen` and `agents:gen` with no drift. Standalone `.github/workflows/pr-hygiene.yml` checks [Conventional Commits `1.0.0`](https://www.conventionalcommits.org/) with optional scope plus required PR template sections (`## Description`, `## Type of Change`, `## Use of AI`, conditional `## Agent Work`, and `## Migration` for breaking changes, exempting verified `[bot]` authors from template checkboxes).
2. **Decoupled required status checks:** Rulesets on `main` and release branches require both `ci-ok` (from `pr.yml`) and `pr | hygiene` (from `pr-hygiene.yml`). Running `pr | hygiene` on `ubuntu-slim` with `pull-requests: read` lets contributors or fork PR authors fix a title typo or missing section and turn green immediately without restarting the test pipeline.
3. **Human-only DCO enforcement:** The `pr | dco` job inside `.github/workflows/pr.yml` verifies every human commit includes a valid `Signed-off-by: Name <email@domain>` trailer, rejects `[bot]` or AI tool names in `Signed-off-by:`, and fails closed beyond the GitHub REST `250`-commit cap, paired with [`web_commit_signoff_required = true`](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/managing-the-commit-signoff-policy-for-your-repository) so GitHub web edits and squash merges carry human sign-off automatically. Only verified `[bot]` commits on same-repo PRs opened by a repo bot or collaborator skip per-commit sign-off, requiring a maintainer's squash sign-off before bot work reaches `main`. Commits crediting an AI tool in `Co-authored-by:` emit a warning directing authors to configurable `Assisted-by: <Tool>:<model-id>` trailers (`[disclosure]` in `.config/agents.toml`) so provenance stays auditable and CI loop guards stay intact.

## Trade-Offs and Rejected Alternatives

| Choice | Adopted Approach | Rejected Alternative | Rationale and Trade-Off |
| :--- | :--- | :--- | :--- |
| **Issue classification** | Repo `labels: ["type:*"]` synced in `settings.toml` | Account-level GitHub Issue Types (`type:`) | Keeps classification self-contained and testable per repository without depending on org UI settings. |
| **Bug media input** | Separate `render: shell` logs + plain screenshot `textarea` | Combined `render:` field or preview `type: upload` | Preserves drag-and-drop images and inline captions cleanly without public-preview schema lock-in. |
| **DCO enforcement** | In-repo `github-script` + `web_commit_signoff_required` | External [`cncf/dco2`](https://github.com/cncf/dco2), stagnant [`dcoapp/app`](https://github.com/dcoapp/app), or CLA | Removes third-party webhook/app trust (`dcoapp/app` last released in 2022) and CLA friction while satisfying `OSPS-LE-01.01`. |
| **Commit hygiene** | PR-title Conventional Commits + squash `PR_TITLE` / `PR_BODY` | Commit-level `commitlint` + merge commits or `BLANK` squash | Protects clean changelogs and `## Migration` history without blocking local WIP commits or re-running CI on title edits. |
| **AI attribution** | Configurable `Assisted-by:` trailer + PR checkboxes | Unstructured cover-letter prose only | Enables machine-readable audits and CI bot loop prevention while letting teams set `[disclosure] trailer = "none"`. |
| **Anti-slop stance** | Open PRs + explicit boundaries + `ai:extractive` quick-close | Mandatory `mitchellh/vouch` lists or closing external PRs | Preserves low-friction open onboarding while keeping `vouch` or external-PR closure as documented escalation paths. |

> [!WARNING]
> **When Not to Use This Full Pipeline**
> If a repository does not accept external pull requests, closes features cleanly into an internal tracker, or sustains automated PR spam faster than maintainers can label and close `ai:extractive` PRs, disable external PRs or layer explicit vouching (`mitchellh/vouch`) ahead of CI instead of relying on contributor guides alone.

## Applying and Extending This Pattern

### Adopting Outside `markurtz/hello-agentic`

Teams can lift this architecture into any GitHub repository without using Copier:

1. **Split contract from runbook:** Keep `.github/CONTRIBUTING.md` under ~100 lines focused on acceptance policy, branch/title rules, DCO, and review cadence, and link to a dedicated `DEVELOPING.md` for tool setup.
2. **Adopt safe YAML issue forms:** Turn on `blank_issues_enabled: false`, link private security advisories in `config.yml`, never combine `render:` with image prompts, and keep CI-triggering labels off public forms.
3. **Move PR template headers out of squash commits:** If merging with `PR_BODY`, remove HTML boilerplate from `.github/PULL_REQUEST_TEMPLATE.md` and cover licensing via `REUSE.toml`.
4. **Decouple PR hygiene linting from test runs:** Require both `ci-ok` and a lightweight `pr | hygiene` workflow on branch rulesets, and pair an in-repo DCO check with `web_commit_signoff_required`.

### Using and Expanding Inside `markurtz/hello-agentic`

Maintainers tailor these controls cleanly from repository configuration rather than patching generated text:

- **Customize SLAs, intake, and governance in config:** Update `response_days` in `.config/community.toml` (`mise run repo:gen`), adjust `[intake]` and `[disclosure]` in `.config/agents.toml` (`mise run agents:gen`), or switch `governance_model`, `github_discussions`, and `agent_intake` in Copier answers (`mise run repo:apply` syncs `.github/settings.toml`).
- **Keep project prose outside derived markers:** Edit contribution scope notes freely outside `<!-- >>> hello-agentic:* -->` pairs in `.github/CONTRIBUTING.md` while leaving `response`, `scopes`, and `lifecycle` managed by `repo:gen`.
- **Extend forms or CI rules in templates first:** Add or modify shared scopes in `includes/ci.jinja`, edit templates under `template/.github/` and `defaults/`, propagate via `mise run self`, refresh snapshots (`mise run snapshots`), and verify everything with `mise run check` and `tests/integration/test_github_files.py`.

## See Also and References

- **Concept deep dives:** [Concepts Hub](../index.md) · [Anatomy of the Repository Structure](../architecture/repo-structure.md) · [The Four-Tier File Ownership Model](../architecture/generated-and-owned-files.md) · [Designing `README.md`](readme.md) · [Designing `DEVELOPING.md`](developing.md) · [Governance and Maintainer Accountability](governance-and-maintainers.md) · [Community Health Files and Organization Defaults](community-health-and-org-defaults.md) · [Designing `AGENTS.md`](../agents/agents-md-and-provider-files.md) · [Designing `AI_POLICY.md`, Attribution, DCO, and Anti-Slop](../agents/ai-policy-and-dco.md) · [Staged CI Pipeline & PR Gate](../workflows/ci-pipeline-and-pr-checks.md) · [Scheduled Hygiene & Security](../workflows/scheduled-hygiene-and-security-workflows.md) · [Settings as Code & Rulesets](../workflows/github-settings-and-bots-app.md)
- **Project policies & additional repositories:** [OSPS Baseline Mapping](../../project/security-baseline.md) · [Project Contributing](../../project/contributing.md) · [AI Policy](../../project/ai-policy.md) · [`astral-sh/uv` Contributing](https://github.com/astral-sh/uv/blob/main/CONTRIBUTING.md) · [`kubernetes/kubernetes` Contributing](https://github.com/kubernetes/kubernetes/blob/master/CONTRIBUTING.md) · [`fastapi/fastapi` Issue Config](https://github.com/fastapi/fastapi/blob/master/.github/ISSUE_TEMPLATE/config.yml)
