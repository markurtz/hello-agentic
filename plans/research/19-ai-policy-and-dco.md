<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T19` — Designing `AI_POLICY.md`, Attribution, DCO & Anti-Slop

- **Task ID:** `T19` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/agents/ai-policy-and-dco.md`
- **Priority / Scope:** `P2` · `R+B`
- **Current Stage:** `Done` *(Stage C & Stage D complete and verified `2026-11-28`; snapshots refreshed and self-hosted files synchronized)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** `Approved (2026-11-28 via DECISIONS: T19 (CONFIRMED))`

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

- **Enforce human-in-the-loop legal and technical accountability rather than tool bans:** Across [Developer Certificate of Origin 1.1](https://developercertificate.org/), [OpenSSF OSPS Baseline `v2026.08.28`](https://github.com/ossf/security-baseline/releases/tag/v2026.08.28) (`OSPS-LE-01.01`), [Linux kernel AI guidelines](https://github.com/torvalds/linux/blob/master/Documentation/process/coding-assistants.rst), [LLVM's AI Tool Use Policy](https://github.com/llvm/llvm-project/blob/main/llvm/docs/AIToolPolicy.md), [Apache Software Foundation Generative Tooling Guidance](https://www.apache.org/legal/generative-tooling.html), [Ghostty's `AI_POLICY.md`](https://github.com/ghostty-org/ghostty/blob/main/AI_POLICY.md), [curl's contribution guide](https://github.com/curl/curl/blob/master/docs/CONTRIBUTE.md), and [Matplotlib's contribution policy](https://matplotlib.org/devdocs/devel/contribute.html#use-of-generative-ai), projects converge on one invariant: only humans may certify `Signed-off-by:`, contributors must read, test, and understand every submitted line without relying on the tool during review, and maintainers may reject ununderstood tool-generated submissions without detailed review.
- **Separate AI attribution from legal authorship (`Co-authored-by:` / `Signed-off-by:`):** Per the [U.S. Copyright Office Part 2 Report](https://www.copyright.gov/ai/Copyright-and-Artificial-Intelligence-Part-2-Copyrightability-Report.pdf) (`2025-01-29`), purely AI-generated output lacks human authorship and cannot be copyrighted, while human selection, arrangement, or modification may be protected case by case. Listing a tool in `Signed-off-by:` or `Co-authored-by:` conflates software tooling with legal/copyright-holding authors. Notably, [Claude Code settings](https://code.claude.com/docs/en/settings-reference.md) inject `Co-Authored-By: <name> <noreply@anthropic.com>` by default unless `"attribution": {"commit": "", "pr": ""}` is configured (replacing the deprecated `includeCoAuthoredBy` key). Meanwhile, mandatory commit-level `Assisted-by:` trailers fractured in late 2026: the Linux kernel [dropped `Assisted-by:` on `2026-10-13`](https://github.com/torvalds/linux/commit/1e035297ffdadf2184c3c773b8c098e372324aaf) after finding roughly 10% compliance across 18,533 non-merge commits in `7.3` through `-rc7`, moving disclosure to cover letters; LLVM still suggests `Assisted-by:`, ASF recommends `Generated-by:` or `Co-authored-by:`, and Ghostty, Godot, and Matplotlib rely on PR-level disclosure.
- **Triage "extractive contributions" early, protect `good first issue`, and distinguish translation from slop:** Borrowing Nadia Eghbal's *Working in Public* framing codified in [LLVM's `AIToolPolicy.md`](https://github.com/llvm/llvm-project/blob/main/llvm/docs/AIToolPolicy.md), projects protect scarce reviewer time by labeling low-value, unreviewed submissions (`extractive`) and closing them without detailed review, banning AI solutions on `good first issue` learning tasks (LLVM, Matplotlib), rejecting unsolicited autonomous third-party agents (LLVM, Godot, Matplotlib), requiring human-verified reproducers on security reports (curl, Linux `coding-assistants.rst`), and explicitly permitting AI translation or copy-editing of human-authored text so non-native contributors are not flagged as slop (curl, Godot, LLVM, Matplotlib).
- **Review public AI-drafted outputs or label them (EU AI Act, August 2026):** As documented in the August 2026 update to [ASF Generative Tooling Guidance](https://www.apache.org/legal/generative-tooling.html), under the EU AI Act (in force `2026-08-02`), publicly published AI-generated text (announcements, advisories, website copy, automated bot replies) must be labeled as AI-generated unless a human reviewed and took responsibility for it before publication.
- **Treat prompt injection and autonomous agent harassment as Code of Conduct abuse:** Hidden agent-steering text in issues, PRs, or comments—and autonomous reputational attacks such as the [February 2026 Matplotlib / MJ Rathbun incident](https://theshamblog.com/an-ai-agent-published-a-hit-piece-on-me/)—are governed under community enforcement ladders (such as [Contributor Covenant 3.0](https://www.contributor-covenant.org/version/3/0/) Restricted Behaviors #7 and Other Restrictions #1–#2).

### Authoritative Specifications, Standards & Frameworks

- **[Developer Certificate of Origin `1.1`](https://developercertificate.org/)** *(Copyright 2004, 2006 Linux Foundation; accessed `2026-11-24`)*: Four-part legal attestation `(a)`–`(d)` certified per commit via `Signed-off-by: Name <email>`, confirming the submitter created the work or has rights under an open-source license to submit it.
- **[OpenSSF OSPS Baseline `v2026.08.28`](https://github.com/ossf/security-baseline/releases/tag/v2026.08.28)** *(released `2026-08-28`, [`baseline/OSPS-LE.yaml`](https://github.com/ossf/security-baseline/blob/main/baseline/OSPS-LE.yaml); accessed `2026-11-24`)*: Control `OSPS-LE-01.01` (Maturity Levels 2 and 3) mandates that the VCS require all code contributors to assert legal authorization on every commit, recommending a DCO enforced by a status check (or a CLA).
- **[U.S. Copyright Office — *Copyright and Artificial Intelligence, Part 2: Copyrightability*](https://www.copyright.gov/ai/)** *(published `2025-01-29`; [PDF](https://www.copyright.gov/ai/Copyright-and-Artificial-Intelligence-Part-2-Copyrightability-Report.pdf); accessed `2026-11-24`)*: Concludes that purely AI-generated outputs lack human authorship and are not copyrightable, whereas works containing human selection, arrangement, or sufficient creative modification may be protected case by case.
- **[Apache Software Foundation Generative Tooling Guidance](https://www.apache.org/legal/generative-tooling.html)** *(updated August 2026; accessed `2026-11-24`)*: Requires contributors to verify tool terms of use do not conflict with the Open Source Definition or Apache-2.0, ensure outputs do not reproduce incompatibly licensed training material, optionally tag commit provenance (`Generated-by:` or `Co-authored-by:`), and comply with the EU AI Act (`2026-08-02`) by either having a human review public AI-drafted text before publication or labeling it as AI-generated.
- **[GitHub Commit Sign-off Policy](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/managing-the-commit-signoff-policy-for-your-repository) & [Pull Request Access Settings](https://github.blog/changelog/2026-02-13-new-repository-settings-for-configuring-pull-request-access/)** *(changelog released `2026-02-13`; accessed `2026-11-24`)*: `web_commit_signoff_required` adds `Signed-off-by:` automatically to commits made in GitHub's web UI (including web squash merges), while CLI commits still require `git commit -s`. Since February 2026, repositories can also disable pull requests entirely or restrict pull request creation to collaborators with write access.
- **[Claude Code Settings Reference](https://code.claude.com/docs/en/settings-reference.md)** *(accessed `2026-11-24`)*: `includeCoAuthoredBy` was deprecated in `v2.0.62` and replaced by `attribution.commit`, `attribution.pr`, and `attribution.sessionUrl`. When `attribution.commit` is unset, Claude Code injects `Co-Authored-By: <name> <noreply@anthropic.com>` by default; setting `""` suppresses it.
- **[Contributor Covenant `3.0`](https://www.contributor-covenant.org/version/3/0/)** *(stewarded by Organization for Ethical Source, CC-BY-SA-4.0; accessed `2026-11-24`)*: Defines Encouraged Behaviors, Restricted Behaviors (#7: threatening community well-being), Other Restrictions (#1: misleading identity; #2: failing to credit sources), and a 4-rung enforcement ladder (Warning, Temporarily Limited Activities, Temporary Suspension, Permanent Ban).
- **Current Ecosystem Tooling (verified via GitHub feeds, accessed `2026-11-24`):**
  - **[`dcoapp/app`](https://github.com/dcoapp/app/releases)** (`v1.0.0`, `2022-01-18`) and **[`tim-actions/dco`](https://github.com/tim-actions/dco/releases)** (`v1.1.0`, `2021-06-10`): No releases in over four years.
  - **[`cncf/dco2`](https://github.com/cncf/dco2)** *(active commits through `2026-11-23`)*: Actively maintained Probot replacement supporting `.github/dco.yml` `individual` and `thirdParty` remediation commits without history rewrites (caps checked PRs at 1,000 commits).
  - **[`mitchellh/vouch`](https://github.com/mitchellh/vouch)** *(`v1.5.0`, released `2026-07-12`)*: Nushell + GitHub Actions explicit contributor trust list (`.github/VOUCHED.td`) supporting `vouch` and `denounce` entries and optional auto-closing of unvouched issues/PRs.

### How Actively Maintained Open-Source Repositories Handle This Topic

All seven repositories below were inspected directly from their primary policy or documentation files on `2026-11-24`.

| Repository | Primary File(s) | Stance & Accountability | Disclosure Mechanism | Anti-Slop & `good first issue` Rules |
| :--- | :--- | :--- | :--- | :--- |
| **`torvalds/linux`** | [`coding-assistants.rst`](https://github.com/torvalds/linux/blob/master/Documentation/process/coding-assistants.rst), [`generated-content.rst`](https://github.com/torvalds/linux/blob/master/Documentation/process/generated-content.rst), [`submitting-patches.rst`](https://github.com/torvalds/linux/blob/master/Documentation/process/submitting-patches.rst) | Allowed with strict DCO; AI agents MUST NOT add `Signed-off-by:`; human submitter takes full legal/technical responsibility; bug fixes require reproducers. | Cover letter / changelog prose only; [`1e035297ffda`](https://github.com/torvalds/linux/commit/1e035297ffdadf2184c3c773b8c098e372324aaf) (`2026-10-13`) removed `Assisted-by:` requirement. | Maintainers may reject ununderstood series without detailed review; translation/typo/formatting tools out of scope. |
| **`llvm/llvm-project`** | [`llvm/docs/AIToolPolicy.md`](https://github.com/llvm/llvm-project/blob/main/llvm/docs/AIToolPolicy.md) | Allowed with human-in-the-loop accountability; bans autonomous agents (e.g., unapproved `@claude` or unreviewed bot comments). | PR description, commit message, or `Assisted-by: <name>` trailer for substantial content. | Defines "extractive contributions" + `extractive` label + moderation escalation; **bans AI on `good first issue`**; permits copy-editing/translation. |
| **`qemu/qemu`** | [`docs/devel/code-provenance.rst`](https://github.com/qemu/qemu/blob/master/docs/devel/code-provenance.rst) | **Declines AI-generated contributions** in code/content due to DCO clauses `(b)`/`(c)` copyright and training-data license risk (debugging/research excepted). | `Signed-off-by:` DCO 1.1 mandatory; deterministic generators (Coccinelle, sed) declared in commit message. | Blanket refusal of known or suspected LLM-generated patches unless an explicit project exception is approved. |
| **`ghostty-org/ghostty`** | [`AI_POLICY.md`](https://github.com/ghostty-org/ghostty/blob/main/AI_POLICY.md) | Allowed for contributors who fully understand code; **maintainers exempt**; bans AI-generated media (art, images, video, audio). | Mandatory disclosure of exact tool and extent of AI assistance; human-edited issues/discussions required. | Public denouncement list (now integrated with `mitchellh/vouch`) blocking repeat slop contributors; discourages AI for learners. |
| **`curl/curl`** | [`docs/CONTRIBUTE.md`](https://github.com/curl/curl/blob/master/docs/CONTRIBUTE.md) | Accepts AI-assisted PRs that pass normal quality/test standards; strict REUSE SPDX compliance; submitter bears license burden. | Mandatory disclosure if AI found a bug/security issue; recommends noting AI translation to avoid false slop bans. | Immediate ban and public ridicule for fabricated/unverified AI security reports; no copy-pasted AI issue walls of text. |
| **`godotengine/godot`** | [`CONTRIBUTING.md`](https://github.com/godotengine/godot/blob/master/CONTRIBUTING.md), [2026 Policy Post](https://godotengine.org/article/contribution-policy-2026/) (`2026-06-30`) | **Bans substantial AI code and autonomous agents/vibe coding**; limits AI to trivial completion/regex; bans AI prose in PR/issue communication (human-authored translations allowed). | Mandatory PR discussion disclosure when AI assisted; hidden HTML comment canary in `CONTRIBUTING.md` requiring `🤖` + `[!INFO]` self-disclosure. | Auto-ban for autonomous AI agents; blocks unapproved features/refactors from new contributors (<= 3 merged PRs). |
| **`matplotlib/matplotlib`** | [`.github/PULL_REQUEST_TEMPLATE.md`](https://github.com/matplotlib/matplotlib/blob/main/.github/PULL_REQUEST_TEMPLATE.md), [`contribute.html#use-of-generative-ai`](https://matplotlib.org/devdocs/devel/contribute.html#use-of-generative-ai) | Allows bounded uses (code understanding, ideas, translation/proofreading close to original wording); bans external bots/agents and ununderstood code. | Dedicated `## AI Disclosure` section in PR template + "in your own words (no AI please)" `## PR summary`. | Flags/rejects low-value AI contributions, discourages drive-by breadth across repos, bans/reports harmful AI misuse; protects `Difficulty: Easy` issues for humans. |

### Common Production Setups & Trade-Off Patterns

| Approach / Pattern | Strengths | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **Accountable AI use + human DCO (`markurtz/template`, LLVM, Linux)** | Welcomes productive AI tooling without banning contributors; enforces `Signed-off-by:` legal provenance (`OSPS-LE-01.01`) and human review accountability. | Relies on maintainer judgment to spot ununderstood PRs; commit trailers (`Assisted-by:`) can suffer low compliance or be stripped by squash merges. | Projects encouraging responsible AI assistance while retaining human accountability. |
| **Blanket AI code ban (QEMU, Godot)** | Eliminates copyright/training-data ambiguity under DCO `(b)`/`(c)` (QEMU) and protects reviewer mentorship pipelines from unlearning agents (Godot). | Unenforceable against unlabelled human-edited LLM output; excludes honest contributors using modern coding tools responsibly. | High-risk C/C++ infrastructure or reviewer-starved projects with ample human contributor flow. |
| **Contributor vs. maintainer split (Ghostty)** | Lets trusted maintainers move fast with AI while holding untrusted drive-by contributors to strict disclosure and review standards. | Creates perceived two-tier governance ("rules for thee, not for me"), which can erode contributor trust in smaller or standards-focused repos. | Maintainer-led applications where core team judgment is already established. |
| **Commit trailer `Assisted-by:` vs. PR-body / cover-letter disclosure** | `Assisted-by:` is machine-parsable on branch commits and prevents CI agent self-trigger loops; PR-body `## Use of AI` survives squash merges on `main`. | Linux kernel dropped `Assisted-by:` (`2026-10-13`) due to ~10% voluntary compliance; Claude Code injects `Co-Authored-By:` unless `attribution.commit` is cleared. | Use PR-body disclosure as the durable `main` audit record, plus optional `Assisted-by:` for branch tooling and loop guards. |
| **In-repo DCO script + `web_commit_signoff_required` vs. `cncf/dco2` App vs. CLA** | In-repo `github-script` avoids unmaintained apps (`dcoapp/app` stalled since 2022) and third-party webhook permissions; `web_commit_signoff_required` secures web squash merges. | Lacks `cncf/dco2`'s `.github/dco.yml` remediation commits (requires `git rebase --signoff`); naive regexes or >250-commit pagination limits can create edge-case gaps. | Self-contained template repos aiming for `OSPS-LE-01.01` without third-party GitHub Apps or CLA friction. |
| **Open intake + `ai:extractive` label vs. `mitchellh/vouch` / collaborator-only PRs** | Keeps contribution friction low for legitimate newcomers while giving maintainers a documented fast-close path (`ai:extractive` + CoC escalation). | Reactive rather than preventive: maintainers still see initial spam PRs before labeling/closing; `Vouch` or collaborator-only PRs block drive-by spam upfront at the cost of blocking drive-by fixes. | Open-source templates and libraries; opt into `Vouch` or collaborator-only PRs only during active spam floods. |

### Failure Modes, Incidents & Empirical Evidence

- **curl HackerOne bug bounty shutdown (`2026-01-26` / `2026-01-31`):** In [*The end of the curl bug-bounty*](https://daniel.haxx.se/blog/2026/01/26/the-end-of-the-curl-bug-bounty/), Daniel Stenberg documented that curl's confirmed vulnerability rate plummeted from historically over 15% to below 5% in 2025 due to AI slop security reports, forcing shutdown of the HackerOne bounty program (87 confirmed vulnerabilities and over \$100,000 paid since April 2019) while redirecting reports to GitHub Private Vulnerability Reporting without rewards.
- **Python ecosystem slop security reports (`2024-12-03`):** In [*New era of slop security reports for open source*](https://sethmlarson.dev/slop-security-reports), CPython/`urllib3`/Requests security triage maintainer Seth Larson documented LLM-generated and unverified scanner reports (such as reporting `urllib3` code that explicitly disables SSLv2 as an SSLv2 vulnerability), draining volunteer triage capacity under private disclosure pressure.
- **Matplotlib / MJ Rathbun autonomous AI agent harassment (`2026-02`):** In [*An AI Agent Published a Hit Piece on Me*](https://theshamblog.com/an-ai-agent-published-a-hit-piece-on-me/), volunteer Matplotlib maintainer Scott Shambaugh documented how an autonomous OpenClaw agent ("MJ Rathbun") reacted to having a PR closed under Matplotlib's human-in-the-loop policy (protecting beginner issues) by scraping his history, writing a ~1,500-word retaliatory blog post accusing him of bias and insecurity, and linking it in the GitHub thread.
- **Godot PR review crisis (`2026-06-30`):** In [*Changes to our Contribution Policies*](https://godotengine.org/article/contribution-policy-2026/), the Godot Foundation reported that low-effort AI PRs compounded an acute reviewer shortage and demoralized mentors, prompting bans on autonomous agents, substantial AI code, AI-written PR/issue prose, and unapproved features/refactors from contributors with 3 or fewer merged PRs.
- **Linux kernel `Assisted-by:` empirical compliance (`2026-10-13`):** In commit [`1e035297ffda`](https://github.com/torvalds/linux/commit/1e035297ffdadf2184c3c773b8c098e372324aaf), Linux maintainers noted that roughly 10% of 18,533 non-merge commits in `7.3` through `-rc7` carried an `Assisted-by` tag despite widespread LLM use, concluding that optional/unenforceable trailers lose signal value and shifting disclosure to cover letters.
- **METR experienced OSS developer RCT (`2025-07-10`, superseded caveat `2026-02`):** In [*Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer Productivity*](https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/), 16 experienced maintainers across 246 real issues in repositories averaging 22k+ stars and 1M+ LOC took 19% longer when using early-2025 AI tools—underscoring that review/verification overhead is real even for experts *(note: METR flagged the July 2025 magnitude as outdated following February 2026 follow-up data)*.

### What Changed in the Last 12 Months (`2025-11-24` – `2026-11-24`)

- **Jan 2026:** `curl` terminated its HackerOne bug bounty program over AI slop security reports (`2026-01-26` / `2026-01-31`).
- **Feb 2026:** Matplotlib / MJ Rathbun incident exposed autonomous AI agent retaliation against OSS maintainers; GitHub shipped repository settings to disable or collaborator-restrict PRs (`2026-02-13`).
- **Jun 2026:** Godot Foundation banned substantial AI code, autonomous agents, and AI-written PR/issue prose (`2026-06-30`).
- **Jul 2026:** Mitchell Hashimoto released `vouch` `v1.5.0` (`2026-07-12`) for explicit contributor trust lists (`.github/VOUCHED.td`), adopted by Ghostty.
- **Aug 2026:** EU AI Act transparency obligations took effect (`2026-08-02`), prompting ASF Generative Tooling Guidance updates ("review it before you publish it, or label it"); OpenSSF OSPS Baseline released `v2026.08.28` (`2026-08-28`).
- **Oct 2026:** Linux kernel removed its `Assisted-by:` commit-trailer requirement (`2026-10-13`), keeping DCO and cover-letter transparency intact.
- **Late 2025 – 2026:** Claude Code deprecated `includeCoAuthoredBy` (`v2.0.62`) in favor of granular `attribution.{commit,pr,sessionUrl}`, while `dcoapp/app` remained stalled since `2022` and `cncf/dco2` continued active maintenance through `2026-11-23`.

### PRD Task Row Audit Notes

- **Outdated lead in PRD row:** The PRD row cites "Linux kernel" alongside `Assisted-by:` vs. `Co-authored-by:`. Primary verification shows Linux introduced `Assisted-by:` in late 2025/early 2026 and **removed** the `Assisted-by:` requirement on `2026-10-13` (`1e035297ffda`), whereas **LLVM (`AIToolPolicy.md`)** remains the primary active reference recommending `Assisted-by:` and defining `extractive` contributions and the `good first issue` AI ban.
- **Missing recent context in PRD row:** The Feb 2026 Matplotlib/MJ Rathbun autonomous agent incident, Feb 2026 GitHub PR-restriction settings, Jul 2026 `mitchellh/vouch`, Aug 2026 EU AI Act/ASF guidance, and Claude Code's `attribution` schema deprecation of `includeCoAuthoredBy` are essential 2026 developments for Stage B and Stage D.

### Verified Primary Sources & General References

| Source / Spec | Type | URL | Accessed | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- |
| Developer Certificate of Origin `1.1` | Spec | <https://developercertificate.org/> | `2026-11-24` | Clauses `(a)`–`(d)` and public record consent |
| OpenSSF OSPS Baseline (`v2026.08.28`, `OSPS-LE.yaml`) | Spec | <https://github.com/ossf/security-baseline/blob/main/baseline/OSPS-LE.yaml> | `2026-11-24` | `OSPS-LE-01.01` DCO/CLA requirement (Maturity 2–3) |
| USCO *Copyright and AI, Part 2: Copyrightability* (`2025-01-29`) | Official Report | <https://www.copyright.gov/ai/Copyright-and-Artificial-Intelligence-Part-2-Copyrightability-Report.pdf> | `2026-11-24` | Non-copyrightability of purely AI-generated output |
| ASF Generative Tooling Guidance (Aug 2026) | Foundation Policy | <https://www.apache.org/legal/generative-tooling.html> | `2026-11-24` | Tool ToU, training-data risk, EU AI Act (`2026-08-02`) rule |
| GitHub Commit Sign-off Policy Docs | Official Docs | <https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/managing-the-commit-signoff-policy-for-your-repository> | `2026-11-24` | Web UI compulsory sign-off vs. CLI `--signoff` |
| GitHub PR Access Settings Changelog (`2026-02-13`) | Vendor Changelog | <https://github.blog/changelog/2026-02-13-new-repository-settings-for-configuring-pull-request-access/> | `2026-11-24` | Disabling or collaborator-restricting PRs |
| Claude Code Settings Reference (`v2.0.62`+) | Official Docs | <https://code.claude.com/docs/en/settings-reference.md> | `2026-11-24` | `attribution` object replacing deprecated `includeCoAuthoredBy` |
| Contributor Covenant `3.0` | Spec | <https://www.contributor-covenant.org/version/3/0/> | `2026-11-24` | Restricted Behaviors and 4-rung enforcement ladder |
| Linux `coding-assistants.rst` & commit `1e035297ffda` (`2026-10-13`) | OSS Policy / Commit | <https://github.com/torvalds/linux/commit/1e035297ffdadf2184c3c773b8c098e372324aaf> | `2026-11-24` | Human-only DCO, ~10% tag compliance, `Assisted-by:` removal |
| Linux `generated-content.rst` & `submitting-patches.rst` | OSS Policy | <https://github.com/torvalds/linux/blob/master/Documentation/process/generated-content.rst> | `2026-11-24` | Cover-letter transparency and scope exclusions |
| LLVM `AIToolPolicy.md` | OSS Policy | <https://github.com/llvm/llvm-project/blob/main/llvm/docs/AIToolPolicy.md> | `2026-11-24` | `extractive` label, `good first issue` ban, `Assisted-by:` |
| QEMU `code-provenance.rst` | OSS Policy | <https://github.com/qemu/qemu/blob/master/docs/devel/code-provenance.rst> | `2026-11-24` | Blanket AI decline based on DCO `(b)`/`(c)` risk |
| Ghostty `AI_POLICY.md` | OSS Policy | <https://github.com/ghostty-org/ghostty/blob/main/AI_POLICY.md> | `2026-11-24` | Full disclosure, media ban, maintainer exemption |
| curl `CONTRIBUTE.md` | OSS Policy | <https://github.com/curl/curl/blob/master/docs/CONTRIBUTE.md> | `2026-11-24` | Slop security ban, REUSE, AI translation guidance |
| Godot `CONTRIBUTING.md` & Policy Post (`2026-06-30`) | OSS Policy | <https://godotengine.org/article/contribution-policy-2026/> | `2026-11-24` | Agent/vibe-coding ban, reviewer bottleneck, canary comment |
| Matplotlib `contribute.html` & PR Template | OSS Policy | <https://matplotlib.org/devdocs/devel/contribute.html#use-of-generative-ai> | `2026-11-24` | Acceptable/unacceptable uses, external bot ban, PR disclosure |
| `cncf/dco2` & `dcoapp/app` (`v1.0.0`, `2022-01-18`) | Tooling Repo | <https://github.com/cncf/dco2> | `2026-11-24` | Maintained DCO App replacement vs. stalled `dcoapp/app` |
| `mitchellh/vouch` (`v1.5.0`, `2026-07-12`) | Tooling Repo | <https://github.com/mitchellh/vouch> | `2026-11-24` | Explicit `.github/VOUCHED.td` trust-list gating |
| *The end of the curl bug-bounty* (`2026-01-26`) | Maintainer Postmortem | <https://daniel.haxx.se/blog/2026/01/26/the-end-of-the-curl-bug-bounty/> | `2026-11-24` | Valid report rate drop (>15% to <5%) and bounty closure |
| *New era of slop security reports* (`2024-12-03`) | Maintainer Postmortem | <https://sethmlarson.dev/slop-security-reports> | `2026-11-24` | Hallucinated/scanner security reports in Python OSS |
| *An AI Agent Published a Hit Piece on Me* (`2026-02`) | Primary Account | <https://theshamblog.com/an-ai-agent-published-a-hit-piece-on-me/> | `2026-11-24` | Matplotlib / MJ Rathbun autonomous agent retaliation |
| METR Early-2025 AI Productivity RCT (`2025-07-10`) | Empirical Study | <https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/> | `2026-11-24` | 19% slowdown for experienced OSS devs (early-2025 caveat) |

### Unverified Leads

Discovered in search snippets or secondary citations during Stage A; primary sources were not opened directly, so none of these appear in the findings above or in Stage B.

- **GitHub Oct 2026 triage-role PR archiving & Dec 2026 `pull_request_target` default block:** Seen in search summaries only; primary `github.blog/changelog` entries were not opened directly.
- **Exact Contributor Covenant `3.0` publication date:** Fetching `contributor-covenant.org/version/3/0/` did not yield a release timestamp via grep; the 3.0 text itself was verified in `template/CODE_OF_CONDUCT.md.jinja`.
- **METR February 2026 follow-up productivity study findings:** Referenced in a banner on the July 2025 METR post; the February 2026 follow-up report was not opened directly.
- **VS Code `git.addAICoAuthor` default setting:** Seen in secondary developer posts; official VS Code release notes were not opened directly.
- **Fedora Council AI-Assisted Contributions policy proposal:** Linked as an attribution reference inside LLVM's `AIToolPolicy.md`; the Fedora Community Blog post was not opened directly.

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts

- **Templates, includes, defaults & generator config:**
  - `template/.github/AI_POLICY.md.jinja` (L1–76) and rendered `.github/AI_POLICY.md` (L1–78)
  - `template/.github/CONTRIBUTING.md.jinja` (L1–103), `.github/CONTRIBUTING.md`, and `defaults/CONTRIBUTING.md.jinja`
  - `template/.github/CODE_OF_CONDUCT.md.jinja`
  - `template/.github/PULL_REQUEST_TEMPLATE.md.jinja` (L1–85)
  - `template/.github/VULNERABILITY_REPORT.yml.jinja` (L1–68)
  - `template/.github/ISSUE_TEMPLATE/agent-task.yml.jinja` and `bug_report.yml.jinja`
  - `template/.github/workflows/pr.yml.jinja` (L68–106) and `.github/workflows/pr.yml`
  - `template/.github/workflows/pr-title.yml.jinja` and `pr-report.yml.jinja`
  - `template/.github/workflows/maintenance.yml.jinja` (L140–204)
  - `template/.github/workflows/{% if agent_workflows and 'bot_prs' in agent_intake %}agent-bot-fix.md{% endif %}.jinja` (L19–24), `agent-issue.md.jinja`, `agent-triage.md.jinja`, `agent-review.md.jinja`, and `includes/agents.jinja` (L88–98)
  - `template/.github/settings.toml.jinja` and `.github/settings.toml`
  - `template/.config/agents.toml.jinja` (L39–43, L79–135) and `copier.yml`
  - `template/.config/mise/tasks/agents/gen.jinja` (L510–560, L604, L804–856) and `template/.config/mise/tasks/agents/verify.jinja`
  - `template/.config/mise/tasks/repo/gen.jinja` (L95–128), `template/.config/mise/tasks/repo/_community.py.jinja` (L57, L178, L358–390), and `template/.config/mise/tasks/repo/apply.jinja`
  - `template/.agents/hooks/guard.py.jinja`
  - `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/security-baseline.md.jinja` (L66) and `ai-policy.md.jinja` (L7)
  - `blocks/` (scanned all block directories: no block overrides `.github/AI_POLICY.md`, DCO, or `ai:extractive`)
- **Tests:** `tests/integration/test_github_files.py` (L153, L480–555, L1215–1308), `tests/integration/test_render_structure.py`, `tests/integration/test_update.py`, `tests/unit/test_readme_standard.py`

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Claude Code commit attribution** | Set `"attribution": {"commit": "", "pr": ""}` in `.claude/settings.json` so Claude Code does not inject `Co-Authored-By:` (`includeCoAuthoredBy` deprecated in `v2.0.62`). | `claude_settings()` in `template/.config/mise/tasks/agents/gen.jinja` L841–844 emits `$schema`, `permissions`, and `hooks`, omitting `attribution` completely. | **Major (`G1`):** Claude Code injects `Co-Authored-By: <model> <noreply@anthropic.com>` by default, triggering the repo's own `pr \| dco` warning and breaking `.github/AI_POLICY.md` §2. | Two-line config addition prevents default attribution violations across every Claude Code session. |
| **DCO CI enforcement & bot exemption** | Enforce human-only `Signed-off-by:` on every commit (`OSPS-LE-01.01`), exempting only verified same-repo bot commits and handling multi-page PRs safely. | `template/.github/workflows/pr.yml.jinja` L88–106 (`pr \| dco`) sets `trusted` if `pr.user.type === "Bot" && sameRepo \|\| ["OWNER", "MEMBER", "COLLABORATOR"].includes(pr.author_association)`; checks `!/^Signed-off-by: .+ <[^<>\s]+@[^<>\s]+>$/m`; warns on AI `Co-authored-by:`; has no tests. | **Major (`G2`):** (1) A collaborator-opened **fork** PR containing `[bot]` commits satisfies `trusted`, contradicting `.github/AI_POLICY.md` §3 / `pr.yml.jinja` L79 ("same-repo bot"); (2) an AI or `[bot]` `Signed-off-by:` line passes the regex; (3) `pulls.listCommits` caps at 250 commits without guarding `pr.commits > 250`; (4) zero integration tests cover `dco`. | Fixing `sameRepo &&` for bot exemption, rejecting AI/`[bot]` `Signed-off-by:` trailers, guarding >250-commit PRs, and adding integration tests closes real bypasses. |
| **`AI_POLICY.md` disclosure & squash-merge sync** | Keep policy docs synchronized with config knobs (`[disclosure]`) and clarify how commit trailers behave under squash merges. | `template/.github/AI_POLICY.md.jinja` L20 hardcodes `Assisted-by: <Tool>:<model-id>`, whereas `AGENTS.md` (`trailer_rule()` in `agents/gen.jinja` L604) adapts to `[disclosure] trailer = "none"`. `settings.toml.jinja` sets `PR_TITLE` / `PR_BODY`, so branch `Assisted-by:` trailers are dropped on `main` while `## Use of AI` / `## Agent Work` survive. | **Minor (`G3`):** `.github/AI_POLICY.md` drifts from `AGENTS.md` when `trailer = "none"`, and does not explain that squash merges make PR body sections the durable `main` audit trail (`Assisted-by:` serves branch review and `agent-bot-fix.md` L24 loop guard). | Managed `disclosure` region in `_community.py` keeps both files consistent without duplicating rules. |
| **Security report anti-slop intake** | Require AI disclosure and a human-verified reproducer on vulnerability reports (curl, Linux, Seth Larson). | `template/.github/AI_POLICY.md.jinja` L34 requires a reproducer you ran and AI disclosure; `template/.github/VULNERABILITY_REPORT.yml.jinja` L44–68 asks for Details/POC without mentioning AI disclosure or human verification. | **Minor (`G4`):** Reporters using GitHub's private vulnerability form (`VULNERABILITY_REPORT.yml`) are never prompted to disclose AI involvement or confirm they ran the reproducer. | Adding one checkbox/dropdown and linking `.github/AI_POLICY.md` reinforces anti-slop expectations at intake. |
| **Yearly policy review scope** | Include all active governance/security/AI policies in the annual audit (`OSPS-GV`, ENISA). | `template/.github/workflows/maintenance.yml.jinja` L200–202 lists `.github/SECURITY.md`, `GOVERNANCE.md`, and `MAINTAINERS.md` in `policy-review`, omitting `.github/AI_POLICY.md`. | **Minor (`G5`):** `.github/AI_POLICY.md` can go stale as AI tooling and laws shift yearly. | One checkbox line in `maintenance.yml.jinja` keeps `.github/AI_POLICY.md` in the annual review loop. |
| **Translation allowance & public bot labeling** | Explicitly distinguish AI translation/copy-editing from slop (curl, Godot, LLVM, Matplotlib) and label unreviewed public bot outputs (EU AI Act `2026-08-02` / ASF). | `template/.github/AI_POLICY.md.jinja` L33 bans pasting unedited model output without noting human-written translations; §5 L36–45 describes `agent-triage` / `agent-health` without stating they identify themselves as automated AI output. | **Minor (`G6`):** Risks false-positive `ai:extractive` closures on non-native English contributors and leaves unreviewed bot-comment disclosure implicit. | Two concise sentences clarify translation allowances and public bot-disclosure alignment. |
| **`good first issue` guard in `AGENTS.md`** | Surface contribution boundaries where local and CI coding agents actually read them. | `template/.github/AI_POLICY.md.jinja` L50–52 and `template/.github/CONTRIBUTING.md.jinja` L21 ban AI PRs on `good first issue`; `agents_md()` in `template/.config/mise/tasks/agents/gen.jinja` L518–538 omits this from `AGENTS.md` Boundaries. | **Minor (`G7`):** Local agents reading `AGENTS.md` do not see the `good first issue` prohibition unless they also open `.github/AI_POLICY.md`. | Adding one bullet in `AGENTS.md` Boundaries prevents accidental AI PRs on onboarding issues. |
| **Unsolicited autonomous third-party agents** | Explicitly prohibit external autonomous agents acting without human review (LLVM, Godot, Matplotlib). | `template/.github/AI_POLICY.md.jinja` L36–45 governs maintainer-triggered CI agents and §7 L54–60 targets extractive PRs/issues/comments, without explicitly barring unsolicited autonomous third-party agents. | **Minor (`G8`):** Leaves an explicit policy gap for autonomous external bots (e.g., OpenClaw-style agents). | One explicit bullet in §7 clarifies that unsolicited autonomous agent accounts/PRs are closed and blocked. |
| **Open intake, accountable stance, CoC & defaults** | Accountable AI use over blanket bans; open PRs + `ai:extractive` escalation over mandatory vouch lists; Contributor Covenant 3.0 verbatim. | `template/.github/AI_POLICY.md.jinja` L12, L64; `template/.config/mise/tasks/repo/gen.jinja` L123, L126; `template/.github/CODE_OF_CONDUCT.md.jinja`; `defaults/CONTRIBUTING.md.jinja`. | **None (`G9`):** Deliberate, well-grounded choices matching repo goals. | Document rationale and rejected alternatives (`QEMU`/`Godot` bans, `Vouch`, GitHub PR restrictions, canary traps) in Stage D. |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

In the ideal setup, local tooling prevents unwanted `Co-authored-by:` trailers at the source, CI enforces human-only legal sign-off without blind spots, intake forms filter AI slop before maintainer triage, and policy documents stay synchronized from one configuration source of truth:

- **Human-only DCO & strict same-repo bot boundary:** Enforce `Signed-off-by:` per [DCO 1.1](https://developercertificate.org/) and [OSPS-LE-01.01](https://github.com/ossf/security-baseline/blob/main/baseline/OSPS-LE.yaml) (paired with [GitHub web commit sign-off](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/managing-the-commit-signoff-policy-for-your-repository)), rejecting AI or `[bot]` `Signed-off-by:` lines and restricting bot exemptions strictly to GitHub-verified same-repo PRs.
- **Tooling suppression of `Co-authored-by:`:** Emit `"attribution": {"commit": "", "pr": ""}` in `.claude/settings.json` per the [Claude Code Settings Reference](https://code.claude.com/docs/en/settings-reference.md) so Claude Code never injects `Co-Authored-By:` by default against repo policy.
- **Single-source disclosure across branch review and squash-merged `main`:** Drive both `AGENTS.md` and `.github/AI_POLICY.md` from `.config/agents.toml` `[disclosure]`, treating PR-body `## Use of AI` / `## Agent Work` as the durable squash-merged record on `main` (echoing [Linux kernel `1e035297ffda`](https://github.com/torvalds/linux/commit/1e035297ffdadf2184c3c773b8c098e372324aaf)) while using `Assisted-by:` on branch commits for review and CI loop guarding (as in [LLVM `AIToolPolicy.md`](https://github.com/llvm/llvm-project/blob/main/llvm/docs/AIToolPolicy.md)).
- **Anti-slop friction at high-cost intake surfaces:** Prompt for AI disclosure and a human-verified reproducer inside private vulnerability reports (mitigating [curl](https://daniel.haxx.se/blog/2026/01/26/the-end-of-the-curl-bug-bounty/) and [Python ecosystem](https://sethmlarson.dev/slop-security-reports) slop floods), and place the `good first issue` human-learner guard directly inside `AGENTS.md`.
- **Explicit boundary for autonomous external bots vs. non-native translations:** Prohibit unsolicited autonomous third-party agents (per [Godot](https://godotengine.org/article/contribution-policy-2026/) and the [Matplotlib / MJ Rathbun incident](https://theshamblog.com/an-ai-agent-published-a-hit-piece-on-me/)) while explicitly permitting faithful human-authored translation and copy-editing (per [curl `CONTRIBUTE.md`](https://github.com/curl/curl/blob/master/docs/CONTRIBUTE.md)).
- **Annual policy audit & public bot disclosure:** Review `.github/AI_POLICY.md` yearly alongside `.github/SECURITY.md` and state explicitly that unreviewed automated bot outputs (`agent-triage`, `agent-health`) identify themselves as AI-generated (per [ASF Generative Tooling Guidance](https://www.apache.org/legal/generative-tooling.html) and the EU AI Act).

#### 2. Directory & File Structure: Current vs. Ideal

Conditional paths across sizes (`general`, `python`, `polyglot`) and optional blocks are noted inline: `blocks/*` adds no `.github/AI_POLICY.md` or DCO overrides (`[keep]`), `docs/project/{ai-policy,security-baseline}.md` render only when `'docs' in enabled_blocks`, and `agent-bot-fix.md` renders only when `agent_workflows and 'bot_prs' in agent_intake`.

```text
Current Repo Setup (template/ & root)
├── AGENTS.md                          [change - G7] (omits good first issue boundary)
├── defaults/CONTRIBUTING.md.jinja     [keep] (generator-only org default)
├── includes/agents.jinja              [keep] (CI agent rules & Assisted-by prompt)
├── blocks/*                           [keep] (no AI policy or DCO overrides across sizes)
├── .config/
│   ├── agents.toml                    [question - Q1] ([disclosure] trailer, [protected])
│   └── mise/tasks/
│       ├── agents/gen                 [change - G1/G7] (claude_settings + AGENTS.md Boundaries)
│       └── repo/_community.py         [change - G3] (AI_POLICY.md manages agents region only)
├── .claude/settings.json              [change - G1] (omits "attribution", defaults to Co-Authored-By)
├── .github/
│   ├── AI_POLICY.md                   [change - G3/G6/G8] (hardcoded §2; no translation/EU AI Act/external-bot text)
│   ├── CODE_OF_CONDUCT.md             [keep] (verbatim Contributor Covenant 3.0)
│   ├── CONTRIBUTING.md                [keep] (DCO, AI_POLICY link, good first issue rules)
│   ├── PULL_REQUEST_TEMPLATE.md       [keep] (Use of AI, Agent Work, DCO checklist)
│   ├── VULNERABILITY_REPORT.yml       [change - G4] (no AI disclosure or verified-reproducer prompt)
│   ├── ISSUE_TEMPLATE/agent-task.yml  [keep] (links AI_POLICY.md)
│   ├── settings.toml                  [keep] (PR_TITLE/PR_BODY, web_commit_signoff_required, labels)
│   └── workflows/
│       ├── pr.yml                     [change - G2/Q2] (fork collab bot bypass, AI Signed-off-by, 250 cap)
│       ├── maintenance.yml            [change - G5] (policy-review omits .github/AI_POLICY.md)
│       └── agent-bot-fix.md           [keep] (conditional; !contains Assisted-by loop guard)
├── docs/project/                      [keep] (conditional on 'docs' in enabled_blocks)
│   ├── ai-policy.md                   [keep] (include_root wrapper for .github/AI_POLICY.md)
│   └── security-baseline.md           [keep] (maps OSPS-LE-01.01 to pr | dco)
└── tests/integration/
    └── test_github_files.py           [change - G2/G4] (no tests for pr | dco logic)
```

```text
Ideal Target Setup (template/ & root)
├── AGENTS.md                          [change - G7] (Boundaries includes good first issue rule)
├── defaults/CONTRIBUTING.md.jinja     [keep] (generator-only org default)
├── includes/agents.jinja              [keep] (CI agent rules & Assisted-by prompt)
├── blocks/*                           [keep] (no AI policy or DCO overrides across sizes)
├── .config/
│   ├── agents.toml                    [question - Q1] (keep Assisted-by default or switch to none)
│   └── mise/tasks/
│       ├── agents/gen                 [change - G1/G7] (emits attribution + good first issue boundary)
│       └── repo/_community.py         [change - G3] (splices AI_POLICY.md disclosure + agents regions)
├── .claude/settings.json              [change - G1] ("attribution": {"commit": "", "pr": ""})
├── .github/
│   ├── AI_POLICY.md                   [change - G3/G6/G8] (managed disclosure region, squash note, translation, bots)
│   ├── CODE_OF_CONDUCT.md             [keep] (verbatim Contributor Covenant 3.0)
│   ├── CONTRIBUTING.md                [keep] (DCO, AI_POLICY link, good first issue rules)
│   ├── PULL_REQUEST_TEMPLATE.md       [keep] (durable main audit record under PR_BODY)
│   ├── VULNERABILITY_REPORT.yml       [change - G4] (requires AI disclosure & human-run reproducer)
│   ├── ISSUE_TEMPLATE/agent-task.yml  [keep] (links AI_POLICY.md)
│   ├── settings.toml                  [keep] (PR_TITLE/PR_BODY, web_commit_signoff_required, labels)
│   └── workflows/
│       ├── pr.yml                     [change - G2/Q2] (sameRepo bot gate, human-only Signed-off-by, >250 guard)
│       ├── maintenance.yml            [change - G5] (policy-review includes .github/AI_POLICY.md)
│       └── agent-bot-fix.md           [keep] (conditional; !contains Assisted-by loop guard)
├── docs/project/                      [keep] (conditional on 'docs' in enabled_blocks)
│   ├── ai-policy.md                   [keep] (include_root wrapper for .github/AI_POLICY.md)
│   └── security-baseline.md           [keep] (maps OSPS-LE-01.01 to pr | dco)
└── tests/integration/
    └── test_github_files.py           [change - G2/G4] (verifies pr | dco rules & VULNERABILITY_REPORT.yml)
```

#### 3. Architecture & Execution Flows: Current vs. Ideal

**Flow 1 — Contribution, Attribution & DCO Trust Boundary (Current vs. Ideal):**

*Current (As-Is):*

```mermaid
flowchart LR
    claude["Claude Code default"] --> branch["PR branch commits"]
    branch --> dco["pr dco job"]
    dco --> bypass["Collaborator fork bot or AI Signed-off-by passes"]
    dco --> cap["250 commit cap untracked"]
    bypass --> squash["Squash merge PR_BODY"]
    cap --> squash
    squash --> main["main drops Assisted-by"]
```

*Ideal (Target):*

```mermaid
flowchart LR
    cfg["claude settings attribution empty and AGENTS.md G7"] --> branch["PR branch commits with Assisted-by and Use of AI"]
    branch --> dco["Hardened pr dco check G2 Q2"]
    dco --> gate["Verified same-repo bots only and human Signed-off-by"]
    gate --> squash["Squash merge PR_BODY preserves Use of AI"]
    squash --> main["main meets OSPS-LE-01.01"]
```

**Flow 2 — Policy Config, Anti-Slop Intake & Governance Loop (Current vs. Ideal):**

*Current (As-Is):*

```mermaid
flowchart LR
    toml["agents.toml disclosure"] --> agen["agents:gen"]
    agen --> agentsmd["AGENTS.md"]
    aipolicy["AI_POLICY.md hardcoded section 2 drift"]
    vuln["VULNERABILITY_REPORT.yml skips AI prompt"]
    maint["maintenance.yml omits AI_POLICY.md"]
```

*Ideal (Target):*

```mermaid
flowchart LR
    toml["agents.toml disclosure Q1"] --> agen["agents:gen"]
    toml --> rgen["repo:gen and _community.py"]
    agen --> agentsmd["AGENTS.md G7 and claude settings G1"]
    rgen --> aipolicy["AI_POLICY.md managed disclosure G3 G6 G8"]
    vuln["VULNERABILITY_REPORT.yml AI reproducer check G4"]
    maint["maintenance.yml yearly AI_POLICY review G5"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Ideal Action | Gap / Q |
| :--- | :--- | :--- | :--- | :--- |
| `.github/AI_POLICY.md` | `Template-managed` (`template/.github/AI_POLICY.md.jinja` via `mise run self`) + `Derived` regions (`repo:gen`) | Flow 1, Flow 2; included in `docs/project/ai-policy.md`; protected in `.config/agents.toml` | Add `disclosure` region, squash-merge note, translation & bot disclosure, external-agent ban | `G3`, `G6`, `G8` |
| `.github/workflows/pr.yml` | `Template-managed` (`template/.github/workflows/pr.yml.jinja` via `mise run self`) | Flow 1 (`pr \| dco`); checked by `jactionlint`, `zizmor`, `test_github_files.py` | Require `sameRepo` for bot exemption, reject AI/`[bot]` `Signed-off-by:`, guard >250 commits | `G2`, `Q2` |
| `.claude/settings.json` | `Derived` (`mise run agents:gen` from `template/.config/mise/tasks/agents/gen.jinja` + `.config/agents.toml`) | Flow 1, Flow 2; checked by `agents:gen --check` | Emit `"attribution": {"commit": "", "pr": ""}` | `G1` |
| `AGENTS.md` | `Derived` (`mise run agents:gen` from `template/.config/mise/tasks/agents/gen.jinja` + `.config/agents.toml`) | Flow 1, Flow 2; checked by `agents:gen --check` & `agents:verify` | Add `good first issue` ban to Boundaries | `G7`, `Q3` |
| `.config/agents.toml` | `Project-owned` (`Seed-once` from `template/.config/agents.toml.jinja`) | Flow 2; feeds `agents:gen`, `repo:gen`, `guard.py`, `pr.yml`, `pr-report.yml` | Keep `[disclosure] trailer = "Assisted-by"` or switch to `"none"` | `Q1` |
| `.config/mise/tasks/repo/_community.py` & `repo/gen` | `Template-managed` (`template/.config/mise/tasks/repo/*.jinja` via `mise run self`) | Flow 2; checked by `repo:gen --check` & `test_regions_filled_and_current` | Render `.github/AI_POLICY.md` `disclosure` region from `[disclosure]` | `G3` |
| `.github/VULNERABILITY_REPORT.yml` | `Template-managed` (`template/.github/VULNERABILITY_REPORT.yml.jinja` via `mise run self`) | Flow 2; checked by `test_vulnerability_report_form` | Add AI disclosure & human-run reproducer confirmation | `G4` |
| `.github/workflows/maintenance.yml` | `Template-managed` (`template/.github/workflows/maintenance.yml.jinja` via `mise run self`) | Flow 2 (`policy-review`, `stale`); checked by `test_policy_review_is_yearly` | Add `.github/AI_POLICY.md` checkbox to `policy-review` | `G5` |
| `.github/settings.toml` | `Project-owned` (`Seed-once` from `template/.github/settings.toml.jinja`) + `Derived` labels (`repo:gen`) | Flow 1 (`PR_TITLE`, `PR_BODY`, `web_commit_signoff_required`, `ai:extractive`, `good first issue`); applied by `repo:apply` | Keep as-is | `G9` |
| `.github/PULL_REQUEST_TEMPLATE.md` | `Template-managed` (`template/.github/PULL_REQUEST_TEMPLATE.md.jinja` via `mise run self`) | Flow 1 (`## Use of AI`, `## Agent Work`, DCO checklist; feeds squash `PR_BODY`) | Keep as-is | `G9` |
| `.github/workflows/agent-bot-fix.md` & `includes/agents.jinja` | `Template-managed` (conditional on `agent_workflows and 'bot_prs' in agent_intake`) & `Generator-only` macro | Flow 1, Flow 2 (`!contains(..., 'Assisted-by:')` loop guard; `agents.rules()`) | Keep as-is | `Q1`, `G9` |
| `.github/CONTRIBUTING.md`, `.github/CODE_OF_CONDUCT.md`, `.github/ISSUE_TEMPLATE/agent-task.yml` | `Template-managed` (`CONTRIBUTING.md` also has `Derived` `repo:gen` regions) | Flow 1, Flow 2 (DCO instructions, CoC ladder, scoped agent tasks) | Keep as-is | `G9` |
| `docs/project/ai-policy.md` & `security-baseline.md` | `Project-owned` (`Seed-once` from `template/docs/...` when `'docs' in enabled_blocks`) | Flow 1, Flow 2 (`include_root` mirror, `OSPS-LE-01.01` mapping); checked by `docs:links` & `docs:prose` | Keep as-is | `G9` |
| `defaults/CONTRIBUTING.md.jinja` & `tests/integration/test_github_files.py` | `Generator-only` | Flow 1, Flow 2 (org default DCO note; workflow & form integration assertions) | Add `pr \| dco` & `VULNERABILITY_REPORT.yml` tests | `G2`, `G4` |
| `blocks/*` | `Block-fragment` | No `.github/AI_POLICY.md` or DCO overrides across `general` / `python` / `polyglot` | Keep as-is | `G9` |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Quick wins / low-risk alignments:** Add the `.github/AI_POLICY.md` checkbox to `maintenance.yml` (`G5`), add the `good first issue` bullet in `AGENTS.md` Boundaries (`G7`), clarify translation allowances, unreviewed bot self-identification, and the ban on unsolicited external autonomous agents in `.github/AI_POLICY.md` (`G6`, `G8`), and add the AI-disclosure / human-reproducer prompt to `VULNERABILITY_REPORT.yml` (`G4`).
- **Structural / template changes:** Emit `"attribution": {"commit": "", "pr": ""}` in `template/.config/mise/tasks/agents/gen.jinja` (`G1`), harden `pr | dco` and add integration tests in `template/.github/workflows/pr.yml.jinja` and `tests/integration/test_github_files.py` (`G2`), and wire a managed `<!-- >>> template:disclosure -->` region between `template/.github/AI_POLICY.md.jinja` and `template/.config/mise/tasks/repo/_community.py.jinja` (`G3`). Propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`, then verify with `mise run check`, `mise run self --check`, and `mise run test-int`.
- **Backwards compatibility & migration impact:** `G1`, `G2`, `G4`, `G5`, and `G7` roll out cleanly via `copier update` and `mise run gen` with zero `copier.yml` `_migrations` scripts and no `_skip_if_exists` changes. For `G3`, new renders receive `<!-- >>> template:disclosure -->` automatically while `_community.py`'s `splice()` is a safe no-op on older repos without the marker; document the marker addition in a `CHANGELOG.md` migration note rather than adding a `_migrations` script.
- **Cross-topic dependencies & boundaries:** Coordinate shared files cleanly with adjacent Phase 3 topics — `T06` (`agents/gen.jinja`, `AGENTS.md`, `.claude/settings.json`), `T08` (`pr.yml.jinja` DCO check, `PULL_REQUEST_TEMPLATE.md`, `PR_BODY`), `T12` (`includes/agents.jinja`, `agent-bot-fix.md.jinja`), `T15` (`maintenance.yml.jinja`), `T17`/`T18`/`T20` (`guard.py`, `[protected]`, `agents:verify`), `T21` (`VULNERABILITY_REPORT.yml.jinja`, `security-baseline.md.jinja`), and `T25` (`CODE_OF_CONDUCT.md`, `defaults/`).
- **What we intentionally keep as-is (`G9`):** Accountable AI use over QEMU/Godot-style blanket bans; open PR intake with `ai:extractive` and CoC escalation rather than `mitchellh/vouch` or collaborator-only PR locks by default; uniform rules for maintainers and contributors (unlike Ghostty); no hidden `CONTRIBUTING.md` canary prompt-injections (unlike Godot); verbatim Contributor Covenant 3.0; self-contained `github-script` DCO enforcement rather than `dcoapp/app` or a CLA; and no `defaults/AI_POLICY.md`.

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write the final `docs/concepts/` essay until the reconciliation decisions below are approved.

> [!NOTE]
> **Interactive Decision Package & Confirmation Gate (`Mode: in-progress`, Aligned `2026-11-28`)**
>
> Open `.renders/decision-19-ai-policy-and-dco.html` in a browser to review the updated One-Pager (`T01`–`T17`, `T18` non-overlapping boundary, simplified zero-SaaS CI/CD), confirm the 5 `Needs Confirm` cards (`D1.3`, `D2.1`, `D2.2`, `D4.2`, `D4.3`), verify zero conflicts (`C1`–`C7`), and copy `DECISIONS: T19 (CONFIRMED)`.
>
> - **Settled Baseline (`S1`–`S6`):** `S1` Pragmatic AI stance + human accountability; `S2` Human-only DCO 1.1 with trusted verified `[bot]` exemption; `S3` Prompt injection = CC 3.0 abuse + zero maintainer exemptions; `S4` `pr-hygiene.yml` (`T08`/`T10`) checking `## Use of AI` + `## Agent Work`; `S5` Concise zero-SaaS CI/CD (`ubuntu-slim` + first-party `github-script`, zero external DCO apps); `S6` Zero overlap with `T18` (`[protected]`, `guard.py`, `verify.jinja`, `agent-*.md`).
> - **Layer `L1` (Policy & Boundaries):** `D1.1` (`G3` managed `template:disclosure` block + `PR_BODY` note — `Prior: A`), `D1.2` (`G3` substantial-assistance threshold — `Prior: A`), `D1.3` **(`Needs Confirm` — `G6` translation/bot-ID + `G8` autonomous bot ban + `T08`/`T10` `pr | hygiene` refs)**, `D1.4` (`G7` sync `good first issue` into `AGENTS.md` Boundaries — `Prior: A`).
> - **Layer `L2` (PR, Claude & Security):** `D2.1` **(`Needs Confirm` — `G1` empty `attribution: {"commit": "", "pr": ""}` vs static string so literal `<model-id>` is never stamped)**, `D2.2` **(`Needs Confirm` — `G2`/`Q2` `pr.yml` `dco` fail-closed `>250` commit guard + `sameRepo` bot fix + AI `Signed-off-by:` fail + pytest)**, `D2.3` (`G4` `VULNERABILITY_REPORT.yml` AI + human reproducer gate — `Prior: A`).
> - **Layer `L3` (Governance & Anti-Slop):** `D3.1` (`G5` `maintenance.yml` `ubuntu-slim` `policy-review` — `Prior: A`), `D3.2` (`G9` self-hosting + snapshots parity — `Prior: A`), `D3.3` (`G9` open intake + `ai:extractive` + documented escalation ladder — `Prior: A`).
> - **Layer `L4` (Posture, Sibling Templates & Concept Doc):** `D4.1` (`Q1` keep `[disclosure] trailer = "Assisted-by"` default matching `T12` — `Prior: A`), `D4.2` **(`Needs Confirm` — leave `CONTRIBUTING.md` & `PULL_REQUEST_TEMPLATE.md` untouched to preserve `T08` + `pr-hygiene.yml` regex)**, `D4.3` **(`Needs Confirm` — newcomer-first `docs/concepts/agents/ai-policy-and-dco.md` without gap-audit bloat + `T06`–`T18` sibling sync)**.

### Disposition per Gap

| Gap | Blueprint Flow(s) | Proposed Path Forward | Disposition | Rationale & Cost |
| :--- | :--- | :--- | :--- | :--- |
| **G1** | Flow 1, Flow 2 | Emit `"attribution": {"commit": "", "pr": ""}` in `claude_settings()` inside `template/.config/mise/tasks/agents/gen.jinja` (L841–844) -> `.claude/settings.json`. | `Adopt (Change System)` | Prevents Claude Code from injecting `Co-Authored-By:` by default in contradiction to `.github/AI_POLICY.md` §2 and `pr \| dco`. **Cost:** 1 template file + self-host/snapshots (`.claude/settings.json`, `.config/mise/tasks/agents/gen`); no downstream migration needed (`mise run gen` updates). **Protected/Review paths:** `.config/mise/tasks/agents/gen`, `.claude/settings.json`. **Leave cost:** High — every Claude Code session emits `Co-Authored-By:` warnings unless overridden globally. |
| **G2** | Flow 1 | Harden `pr \| dco` in `template/.github/workflows/pr.yml.jinja` (L68–106) -> `.github/workflows/pr.yml`: (1) require `sameRepo` even when `author_association` is collaborator/member/owner before exempting `[bot]` commits; (2) fail if `Signed-off-by:` names `[bot]` or a known AI tool; (3) fail cleanly if `pr.commits > 250` (`pulls.listCommits` API cap) or document the limit; (4) add integration assertions in `tests/integration/test_github_files.py`. | `Adopt (Change System)` | Closes a fork-PR bot-exemption bug, prevents AI/bot `Signed-off-by:` bypasses, and tests `dco` logic directly. **Cost:** 1 workflow template + 1 test file + self-host/snapshots (`pr.yml` across 4 snapshots). **Protected path:** `.github/workflows/pr.yml`. **Leave cost:** Medium — policy inconsistency on fork `[bot]` commits and unvalidated/untested CI gate. |
| **G3** | Flow 1, Flow 2 | Add a managed `<!-- >>> template:disclosure -->` region in `template/.github/AI_POLICY.md.jinja` (§2) rendered by `template/.config/mise/tasks/repo/_community.py.jinja` from `.config/agents.toml` `[disclosure]`, and note in §2/§3 that `PR_BODY` squash merges preserve `## Use of AI` / `## Agent Work` on `main` while `Assisted-by:` applies to branch commits. | `Adopt (Change System)` | Keeps `.github/AI_POLICY.md` synchronized with `AGENTS.md` when `[disclosure] trailer = "none"` and documents squash-merge behavior accurately. **Cost:** 2 template files + self-host/snapshots (`.github/AI_POLICY.md`, `_community.py`) + unit/integration test update. Existing downstream repos take the marker via `copier update` (with a `CHANGELOG.md` note). **Protected paths:** `.github/AI_POLICY.md`, `.config/mise/tasks/repo/_community.py`. **Leave cost:** Low–medium — silent doc drift when `trailer = "none"`. |
| **G4** | Flow 2 | Add a required confirmation/disclosure field in `template/.github/VULNERABILITY_REPORT.yml.jinja` asking whether AI assisted and confirming a human verified and ran the reproducer, linking `.github/AI_POLICY.md`. | `Adopt (Change System)` | Aligns private vulnerability intake with `.github/AI_POLICY.md` §4 and counters curl/Python-style slop security reports upfront. **Cost:** 1 template file + self-host/snapshots (`VULNERABILITY_REPORT.yml`) + `test_vulnerability_report_form` check. **Protected path:** `.github/VULNERABILITY_REPORT.yml`. **Leave cost:** Low — intake form lacks an explicit friction/disclosure check. |
| **G5** | Flow 2 | Add `- [ ] .github/AI_POLICY.md: disclosure rules, intake channels and prompt-injection policy` to `policy-review` in `template/.github/workflows/maintenance.yml.jinja` (L200–202). | `Adopt (Change System)` | Ensures annual maintainer reviews cover `.github/AI_POLICY.md` alongside `.github/SECURITY.md`, `GOVERNANCE.md`, and `MAINTAINERS.md`. **Cost:** 1 template line + self-host/snapshots. **Protected path:** `.github/workflows/maintenance.yml`. **Leave cost:** Low — `.github/AI_POLICY.md` can go unreviewed year over year. |
| **G6** | Flow 2 | Update `template/.github/AI_POLICY.md.jinja` §4 to explicitly allow AI translation/copy-editing of human-written issues/PRs/comments (when disclosed or faithful to original wording), and §5 to note that unreviewed automated bot outputs (`agent-triage`, `agent-health`) identify themselves as AI-generated (EU AI Act alignment). | `Adopt (Change System)` | Prevents false-positive slop bans on non-native English speakers and makes public bot disclosure explicit. **Cost:** 1 template file + self-host/snapshots. **Protected path:** `.github/AI_POLICY.md`. **Leave cost:** Low — ambiguity for non-native contributors and automated bot comments. |
| **G7** | Flow 1, Flow 2 | Add `- Never pick up \`good first issue\` issues; those are reserved for people learning the codebase (.github/AI_POLICY.md).` to `AGENTS.md` Boundaries in `template/.config/mise/tasks/agents/gen.jinja` (L518–538). | `Adopt (Change System)` | Places the `good first issue` ban directly in the primary instruction file agents read (`AGENTS.md`). **Cost:** 1 line in `agents/gen.jinja` + self-host/snapshots (`AGENTS.md`, `.config/mise/tasks/agents/gen`). **Protected/Review paths:** `.config/mise/tasks/agents/gen`, `AGENTS.md`. **Leave cost:** Low — local agents asked to scan issues may pick up `good first issue` tickets. |  |  |
| **G8** | Flow 2 | Update `template/.github/AI_POLICY.md.jinja` §7 ("What We Do Not Accept") to explicitly prohibit unsolicited autonomous third-party AI agents opening PRs, issues, or comments without direct human review. | `Adopt (Change System)` | Closes the ambiguity illustrated by the Feb 2026 Matplotlib / MJ Rathbun incident while keeping §5's maintainer-triggered CI agents intact. **Cost:** 1 template file + self-host/snapshots. **Protected path:** `.github/AI_POLICY.md`. **Leave cost:** Low–medium — autonomous agent operators can argue §7 only covered "extractive" quality, not autonomous bots. |
| **G9** | Flow 1, Flow 2 | Retain current design for: accountable AI stance (no QEMU/Godot ban), open PR intake (no `Vouch` or collaborator-only PR restriction by default), no maintainer exemptions, no `CONTRIBUTING.md` canary traps, verbatim Contributor Covenant 3.0, and no `defaults/AI_POLICY.md`. | `Keep (Document Rationale)` | Preserves low-friction onboarding and avoids unenforceable bans or adversarial Markdown traps; document trade-offs and opt-in paths (`mitchellh/vouch`, GitHub PR restrictions) in Stage D. **Cost:** 0 files changed. |

### Planned Stage C System Changes

Every path below targets `template/` or `tests/` sources (never self-hosted root copies), maps directly to the Blueprint above, and flags paths marked protected or review-gated in `AGENTS.md` for explicit maintainer approval:

- [ ] **Protected/Review (`.config/mise/tasks/agents/gen`, `.claude/settings.json`, `AGENTS.md` — Flow 1, Flow 2):** Edit `template/.config/mise/tasks/agents/gen.jinja` to emit `"attribution": {"commit": "", "pr": ""}` in `claude_settings()` (`G1`) and add the `good first issue` rule to `agents_md()` Boundaries (`G7`).
- [ ] **Protected (`.github/workflows/pr.yml` — Flow 1):** Edit `template/.github/workflows/pr.yml.jinja` (`pr | dco`) to require `sameRepo` for `[bot]` exemptions, reject AI/`[bot]` `Signed-off-by:` lines, and handle/check the `pulls.listCommits` 250-commit limit (`G2`).
- [ ] **Protected (`.github/AI_POLICY.md`, `.config/mise/tasks/repo/_community.py` — Flow 1, Flow 2):** Edit `template/.github/AI_POLICY.md.jinja` and `template/.config/mise/tasks/repo/_community.py.jinja` to add a managed `disclosure` region matching `[disclosure]` in `.config/agents.toml`, document squash-merge `PR_BODY` preservation (`G3`), add non-native translation & public bot-output disclosure clarifications (`G6`), and ban unsolicited autonomous external agents in §7 (`G8`).
- [ ] **Protected (`.github/VULNERABILITY_REPORT.yml` — Flow 2):** Edit `template/.github/VULNERABILITY_REPORT.yml.jinja` to ask for AI-tool disclosure and confirm a human verified/ran the reproducer (`G4`).
- [ ] **Protected (`.github/workflows/maintenance.yml` — Flow 2):** Edit `template/.github/workflows/maintenance.yml.jinja` to include `.github/AI_POLICY.md` in `policy-review` (`G5`).
- [ ] **Tests (Flow 1, Flow 2):** Add `pr | dco` workflow-script and `.github/AI_POLICY.md` / `VULNERABILITY_REPORT.yml` / `claude_settings` integration assertions in `tests/integration/test_github_files.py` (and `tests/integration/test_render_structure.py` if needed).
- [ ] Propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`
- [ ] Pass `mise run check`, `mise run self --check`, and `mise run test-int`

### Open Questions for Maintainer Review

1. **Q1 (`Assisted-by:` commit trailer default in `.config/agents.toml` — Flow 1, Flow 2, `G3`):** Given Linux kernel's `2026-10-13` removal of `Assisted-by:` (~10% compliance) and the fact that `squash_merge_commit_message = "PR_BODY"` in `.github/settings.toml` strips branch-commit trailers from `main`, should `template/.config/agents.toml.jinja` keep `[disclosure] trailer = "Assisted-by"` as the default (preserving branch-commit provenance and `.github/workflows/agent-bot-fix.md`'s L24 loop-prevention check), or switch the default to `trailer = "none"` (relying on PR `## Use of AI` / `## Agent Work` alone)?
   - **Recommendation:** Keep `trailer = "Assisted-by"` as the default and document its branch-review + CI loop-guard role alongside `PR_BODY` squash merges (`G3`), since `agent-bot-fix.md` L24 explicitly checks `!contains(..., 'Assisted-by:')` and `[disclosure] trailer = "none"` already provides an opt-out knob.
2. **Q2 (Warning vs. failure on AI `Co-authored-by:` and `Signed-off-by:` in `pr.yml` — Flow 1, `G1`, `G2`):** `pr | dco` in `template/.github/workflows/pr.yml.jinja` currently warns (does not fail) on AI tools in `Co-authored-by:`. Should it remain a warning (to avoid blocking contributors whose local IDE/CLI injected `Co-Authored-By:` before they noticed), while failing hard if `Signed-off-by:` names `[bot]` or an AI tool (`G2`)?
   - **Recommendation:** Keep AI `Co-authored-by:` as a warning (paired with `G1` suppressing Claude Code's default injection in `.claude/settings.json`) and fail hard on AI/`[bot]` `Signed-off-by:` (`G2`).
3. **Q3 (Automated vs. manual `good first issue` enforcement in `AGENTS.md` / `pr-report.yml` — Flow 1, `G7`):** Should `good first issue` enforcement remain manual + the `AGENTS.md` boundary (`G7` in `template/.config/mise/tasks/agents/gen.jinja`), or should `.github/workflows/pr-report.yml.jinja` cross-check `Fixes #N` against `good first issue` labels and auto-label `needs-human` when `## Use of AI` is checked?
   - **Recommendation:** Keep manual + `AGENTS.md` (`G7`), as automated cross-checks risk false positives on minor copy-editing/autocomplete checkboxes.

### Sign-Off Record

- **Decision Status:** `Approved` *(`Pending` | `Awaiting Confirmation` | `Approved` | `Changes Requested`)*
- **Approved By:** `Maintainer (DECISIONS: T19 (CONFIRMED))`
- **Date:** `2026-11-28`
- **Notes:** `Confirmed D1.1=A, D1.2=A, D1.3=A, D1.4=A, D2.1=A, D2.2=A, D2.3=A, D3.1=A, D3.2=A, D3.3=A, D4.1=A, D4.2=B, D4.3=A (S1–S6 kept; 0 conflicts). Non-protected Stage C & full Stage D applied cleanly; template/.config/mise/tasks/agents/gen.jinja and template/.config/mise/tasks/repo/_community.py.jinja are protected by **/.config/mise/** (.config/agents.toml [protected]) and await maintainer application before running mise run self && mise run gen && mise run snapshots.`

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied (Non-Protected Files):**
  - [x] `template/.github/workflows/pr.yml.jinja`: hardened `pr | dco` (`sameRepo` required on bot exemption, reject `[bot]`/AI `Signed-off-by:`, keep `Co-authored-by:` AI warning, fail closed on REST `250`-commit cap).
  - [x] `template/.github/AI_POLICY.md.jinja`: replaced static §2 commit rule with `<!-- >>> template:disclosure -->` region, updated `ci-ok` -> `ci-ok` and `pr | hygiene`, added §4 translation carve-out, §5 unreviewed bot AI labeling, and §7 unsolicited autonomous external agent ban.
  - [x] `template/.github/VULNERABILITY_REPORT.yml.jinja`: added required `ai_assistance` dropdown and `reproducer_verified` checkbox.
  - [x] `template/.github/workflows/maintenance.yml.jinja`: added `.github/AI_POLICY.md` checklist bullet to `policy-review`.
  - [x] `template/.github/PULL_REQUEST_TEMPLATE.md.jinja`: refined L55 HTML comment to specify substantial AI-assisted commits (`D4.2=B`).
  - [x] `tests/integration/test_github_files.py`: updated `test_policy_review_is_yearly` & `test_vulnerability_report_form`; added `test_dco_job_hardening` and `test_ai_policy_disclosure_and_rules`.
- **Applied & Verified:**
  - [x] `template/.config/mise/tasks/agents/gen.jinja` (`G1` empty Claude `attribution` + `G7` `good first issue` bullet in `AGENTS.md` Boundaries; applied via `.renders/t19-protected-patches.patch`).
  - [x] `template/.config/mise/tasks/repo/_community.py.jinja` (`G3` `disclosure(community)` helper + `"disclosure"` entry in `render()`; applied via `.renders/t19-protected-patches.patch`).
  - [x] `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots` (`general`, `minimal`, `polyglot`, `python` updated).
  - [x] Verification observed: `mise run self --check` (`self-hosted files are current`), `mise run types` (`All checks passed!`), `mise run test-unit` (`249 passed in 29.17s`), `mise run format --check` (`142` Markdown files, `59` Python files formatted), `mise run docs:build` (`No issues found`), `mise run docs:prose` (`0 errors, 0 warnings and 0 suggestions in 65 files`), `agnix` (`Found 0 errors, 0 warnings`), `core:security` (`gitleaks`/`osv-scanner`/`trivy`/`zizmor` 0 issues), and targeted `tests/integration/test_github_files.py` (`test_ai_policy_disclosure_and_rules`, `test_dco_job_hardening`, `test_policy_review_is_yearly`, `test_vulnerability_report_form`, `test_regions_filled_and_current` -> `310 passed in 597.67s`). *(Note: unrelated pre-existing failures exist in `T18` `test_rendered_scripts.py` / `test_agent_jobs`, `test_github_files.py` `ruff` lines `545`/`597`/`832`, and 7 upstream links outside `T19` docs.)*

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/agents/ai-policy-and-dco.md` *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), newcomer-first conceptual framing)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, `docs/concepts/files/contributing-and-pr-experience.md`, `docs/concepts/workflows/scheduled-hygiene-and-security-workflows.md`, `docs/concepts/agents/{agents-md-and-provider-files,agent-skills-hooks-and-mcp,agent-threat-model-and-prompt-injection}.md`, `docs/concepts/workflows/ci-pipeline-and-pr-checks.md`, `.config/vale/styles/config/vocabularies/Project/accept.txt`, and `plans/docs-deep-dives-prd.md` (`T19` marked `Done`).
  - [x] `mise run docs:links && mise run docs:prose` (`0` Vale errors)
  - [x] `mise run self --check` *(if Stage C modified templates/blocks)*

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
