<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T18` — Agent Threat Model: Lethal Trifecta & Trust Boundaries

- **Task ID:** `T18` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/agents/agent-threat-model-and-prompt-injection.md`
- **Priority / Scope:** `P1` · `R+O`
- **Current Stage:** `Done` *(Stages A–D complete and verified on `2026-11-28` after `.renders/t18-protected-files.patch`, `self`, `gen`, `format`, `snapshots`, docs, and integration suites)*
- **Implementor:** `Antigravity`
- **Reviewer / Decision Sign-Off:** `Approved by Mark Kurtz (2026-11-28)`
- **Preflight Baseline (`2026-11-24`, synced `2026-11-28`):** Branch `main`; working tree contains completed `T01`–`T16`, in-progress `T17` edits, and simplified zero-SaaS CI/CD updates preserved untouched until sign-off confirmation.

## 1. One-Pager Executive Summary Overview

> [!NOTE]
> **Bottom Line:** Completed `T01`–`T17` work and the simplified zero-SaaS CI/CD refactor have now **resolved `G6`** (`MISE_CONFIG` globs in `[protected] paths`, fail-closed `guard.py`, and case-insensitive `**/` regex matching across `pr.yml`, `pr-info`, and `CODEOWNERS`) and **removed the stale `gh-aw` preview wording** from `G9`, alongside landing `bullfrogsec/bullfrog` egress auditing/blocking (zero external telemetry), `cache-mode` isolation, `pr-hygiene.yml` (`Use of AI` + `Agent Work`), same-repo `check` + `setup=true` on `agent-review.md`, and a streamlined 2-job `agents-verify.yml`. Before starting Stage C & D, five overlap points need quick maintainer confirmation (`D1.1`, `D2.1`, `D2.2`, `D3.1`, `D4.2`).

### 1.1 Research-to-Ideal Synthesis (What Good Looks Like)

An ideal threat-modeled repository assumes prompt injection is unavoidable at the model layer and structurally breaks the three-capability attack chain—private secrets, untrusted external inputs, and state mutation or network exfiltration—across local sessions, MCP servers, pull requests, and CI workflows. Every boundary is backed by deterministic code, compiler pins, or repository rulesets rather than prompt text alone.

- **Separate instruction from execution and write privileges:** Treat all issues, PR diffs, logs, and files as untrusted data ([OWASP `LLM01:2025`](https://github.com/OWASP/www-project-top-10-for-large-language-model-applications/blob/main/2_0_vulns/LLM01_PromptInjection.md)); run CI agents with read-only permissions and isolate mutations behind staged `safe-outputs` and threat detection ([`gh-aw` Security Architecture](https://github.github.com/gh-aw/introduction/architecture/)).
- **Keep local security, hook, and MCP configs immutable to agents:** Block agent edits to `.claude/**`, `.codex/**`, `.cursor/**`, `.gemini/**`, `.github/hooks/**`, `.agents/{hooks,mcp_config}.json`, `.mcp.json`, `.devcontainer/**`, and `mise` task files so an injected prompt cannot disable guards or persist backdoors (`CVE-2026-25725`, `CVE-2026-47751`).
- **Bound egress cleanly with minimal dependencies:** Enforce empty `network: {}` on `setup=false` untrusted-input triage jobs (`agent-triage.md`) while keeping classic workflows protected by open-source [`bullfrog`](https://github.com/bullfrogsec/bullfrog) without third-party SaaS telemetry.
- **Fail closed where autonomous mutations occur (`threat-detection`):** Enforce strict `continue-on-error: false` on auto-pushing, commenting, and labeling CI agents ([`gh-aw` Threat Detection](https://github.github.com/gh-aw/reference/threat-detection/)), while aligned docs accurately describe warn vs. strict modes.
- **Gate invisible Unicode and MCP supply-chain risks on PRs without CI job bloat:** Scan all instruction, skill, hook, and MCP files (including `U+061C`, `U+206A–U+206F`, `U+E0100–U+E01EF`, and `.github/{instructions,agents}`) inside fast required PR lint checks ([`nickboucher/trojan-source`](https://github.com/nickboucher/trojan-source/blob/main/README.md), [`agnix` Security Model](https://github.com/agent-sh/agnix/blob/main/knowledge-base/SECURITY-MODEL.md)).
- **Document threat modeling for newcomers and external adopters:** Present the defense-in-depth architecture, design axes, trade-offs, and extension paths clearly without over-indexing on internal template gap-audit history.

### 1.2 Directory & File Structure: Current (`2026-11-28`) vs. Ideal

```text
Current Live Repo (2026-11-28)                  Ideal Target Setup (Post-T18)
----------------------------------------------  ----------------------------------------------
blocks/core/tools.toml.jinja        [keep]      blocks/core/tools.toml.jinja        [keep]
includes/agents.jinja               [change-G2] includes/agents.jinja               [change-G2,G8]
template/                                       template/
  .config/agents.toml.jinja         [change-G1]   .config/agents.toml.jinja         [change-G1, G6 OK]
  .config/mise/tasks/core/lint      [change-D3.1] .config/mise/tasks/core/lint      [change-D3.1]
  .config/mise/tasks/agents/                      .config/mise/tasks/agents/
    gen.jinja                       [change-G9]     gen.jinja                       [change-G9]
    verify.jinja                    [change-G5]     verify.jinja                    [change-G5,Q3]
  .agents/hooks/guard.py.jinja      [change-G7]   .agents/hooks/guard.py.jinja      [change-G7]
  .github/actions/pr-info/          [keep-G6 OK]  .github/actions/pr-info/          [keep-G6 OK]
  .github/workflows/                              .github/workflows/
    pr.yml & pr-hygiene.yml         [keep-G6 OK]    pr.yml & pr-hygiene.yml         [keep-G6 OK]
    agents-verify.yml               [change-D3.1]   agents-verify.yml (2 clean jobs)[change-D3.1]
    agent-triage.md.jinja           [change-G2]     agent-triage.md.jinja           [change-G2,G4]
    agent-review.md.jinja           [change-G8]     agent-review.md.jinja (T12 OK)  [change-G8]
    agent-health.md.jinja           [change-G4/G8]  agent-health.md.jinja           [change-G4,G8]
    agent-{pr,bot-fix,changelog}    [change-G4]     agent-{pr,bot-fix,changelog}    [change-G4]
docs/concepts/                                  docs/concepts/
  agents/{agents-md,agent-skills}*  [sync-D1.1]     agents/agent-threat-model-*.md  [add-D4.2]
  workflows/agent-workflows.md      [sync-D2.2]     {agents-md,agent-skills,aw}.md  [sync-D4.2]
tests/integration/                              tests/integration/
  test_{github_files,rendered_scripts}.py [add]   test_{github_files,rendered_scripts}.py [add-G1..G9]
```

*(Conditional variants: `agent-*.md` and `gh-aw` in `tools.toml.jinja` render only when `agent_workflows` and matching `agent_intake` / `agent_review` flags are on; `copilot-setup-steps.yml` renders when `'copilot' in providers`; `docs/project/agents/` renders when `'docs' in enabled_blocks`; `settings.toml` review counts tighten when `governance_model == 'council'`.)*

### 1.3 Architecture & Execution Flows: Current vs. Ideal

#### Flow A — Local Agent Write, Secret & PR Verification Flow

**Current (As-Is `2026-11-28`):**

```mermaid
flowchart LR
    agent["Local Agent Session"] --> guard["guard hook fails closed on MISE_CONFIG and paths"]
    guard --> allow["Provider config and .mcp.json writable via review"]
    pr["Pull Request on agent files"] --> agnix["agents-verify runs 2 jobs and skips verify on PR"]
    pr --> server["pr.yml and pr-info match case-insensitive paths and CODEOWNERS"]
```

**Ideal (Target):**

```mermaid
flowchart LR
    agent["Local Agent Session"] --> guard["guard hook checks expanded PATH_KEYS and paths"]
    guard --> lock["Provider hooks and MCP configs blocked in paths"]
    pr["Pull Request on any files"] --> corelint["core:lint runs agents:verify --files-only under ci-ok"]
    pr --> agnix["agents-verify keeps 2 clean jobs with SARIF"]
    pr --> server["pr.yml and pr-info enforce case-insensitive paths and CODEOWNERS"]
```

#### Flow B — CI Agent Execution, Egress & Threat-Detection Flow

**Current (As-Is `2026-11-28`):**

```mermaid
flowchart LR
    trig["Maintainer or Schedule Trigger"] --> pre["Deterministic pre-check and fetch_failed_logs"]
    pre --> awf["AWF job keeps network allowlist on setup=false triage"]
    awf --> td["threat-detection runs CONTINUE_ON_ERROR=true warn mode"]
    td --> safe["safe_outputs creates draft PR or pushes branch"]
```

**Ideal (Target):**

```mermaid
flowchart LR
    trig["Maintainer or Schedule Trigger"] --> pre["Deterministic pre-check and fetch_failed_logs"]
    pre --> awf["AWF job uses network empty on triage and bullfrog on CI"]
    awf --> rules["Prompts enforce untrusted-data rules across all 9 jobs"]
    rules --> td["Strict continue-on-error false on autonomous mutators"]
    td --> safe["safe_outputs enforces Bots App triggers and human merge"]
```

### 1.4 Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Gap / Decision | Current State (`2026-11-28`) | Target Action (Turn 2) |
| :--- | :--- | :--- | :--- | :--- |
| `.config/agents.toml` | `Template-managed` (`template/.config/agents.toml.jinja` -> `mise run self`) | `G1` &bull; `D1.1` (`G6` -> `S6`) | `MISE_CONFIG` in `paths` (`S6`); provider configs & `.mcp.json` still in `review` | Split provider security/hook/MCP/container configs into `paths` (leave instructions/skills in `review`) |
| `.agents/hooks/guard.py` | `Template-managed` (`template/.agents/hooks/guard.py.jinja`) | `G7` &bull; `D3.4` | Fail-closed TOML & `"rename"` added by `T17`; lacks rename keys | Add `destination`, `new_path`, `dest`, `old_path`, `source` to `PATH_KEYS` |
| `.config/mise/tasks/agents/verify` | `Template-managed` (`template/.config/mise/tasks/agents/verify.jinja`) | `G5` &bull; `D3.1`, `D3.2` | `T17` hardened `check_mcp()` & `check_agnix()`; misses `--files-only`, 3 Unicode ranges, 2 globs | Add `--files-only`, `U+061C`, `U+206A–U+206F`, `U+E0100–E01EF`, and `.github/{instructions,agents}/**/*` |
| `.config/mise/tasks/core/lint` & `.github/workflows/agents-verify.yml` | `Template-managed` | `G5` &bull; `D3.1` | `agents-verify.yml` keeps 2 clean jobs; `core:lint` skips `agents:verify` | Run `mise run agents:verify --files-only` inside `core:lint` (zero new CI jobs; covered by `ci-ok`) |
| `.github/workflows/pr.yml`, `pr-info`, `CODEOWNERS`, `pr-hygiene.yml` | `Template-managed` + `Derived` | `G6` -> `S6` | Already aligned on `MISE_CONFIG`, case-insensitive `**/`, `bullfrog`, `pr \| hygiene` (`T10`/`T16`/`T17`) | Resolved — preserve & document cleanly |
| `includes/agents.jinja` & `.github/workflows/agent-*.md` | `Template-managed` (`includes/` + `template/.github/workflows/`) | `G2`, `G4`, `G8` &bull; `D2.1`–`D2.3` | `agent-review.md` now `setup=true` + same-repo `check` (`T12`); `agent-triage.md` is sole `setup=false`; warn detection | `network: {}` if `setup=false`; `readonly_rules()`; strict `continue-on-error: false` per `D2.2` |
| `.config/mise/tasks/agents/gen` | `Template-managed` (`template/.config/mise/tasks/agents/gen.jinja`) | `G9` &bull; `D4.1` | `T12` removed `"technical preview"`; `cloud_page()` omits Copilot Cloud sandbox note | Clarify Copilot Cloud sandboxes vs. Actions `copilot-setup-steps.yml` |
| `docs/concepts/agents/agent-threat-model-and-prompt-injection.md` | `Docs` | `Stage D` &bull; `D4.2` | Planned in PRD | Author newcomer-first essay (general architecture & rationale, zero gap-audit bloat) |
| `docs/concepts/{agents/{agents-md,agent-skills}*,workflows/agent-workflows}.md` | `Docs Sync` | `T06`/`T12`/`T17` &bull; `D4.2` | Echo current `review` split (`T06`/`T17`) and global fail-closed claim (`T12`) | Sync overlapping sentences & cross-links |

### 1.5 Transfer & Adoption Path for `markurtz/template`

- **Confirm Alignment First:** Confirm the 5 items tagged `Needs Confirm` (`D1.1`, `D2.1`, `D2.2`, `D3.1`, `D4.2`) so `T01`–`T17` docs and simplified CI/CD stay 100% consistent.
- **Stage C (Zero-Bloat Template Fixes):** Apply template edits in `template/` and `includes/`, recompile affected `agent-*.lock.yml`, and propagate via `mise run self`, `mise run gen`, `mise run snapshots`, and `mise run check` + integration tests.
- **Stage D (Newcomer-First Concept Essay + Sync):** Publish `docs/concepts/agents/agent-threat-model-and-prompt-injection.md` focused on timeless threat-model fundamentals, layered controls, trade-offs, and external adoption/internal extension, syncing conflicting lines in `T06`/`T12`/`T17`.

## 2. Decision Space *(Confirmation Gate)*

> [!IMPORTANT]
> Prior `DECISIONS: T18` (`A` across all items) is recorded below. Because `T01`–`T17` and CI/CD simplifications landed on `2026-11-28` (`G6` resolved; `agent-review.md` changed; 2-job `agents-verify.yml`), please confirm the 5 `Needs Confirm` points in `.renders/decision-18-agent-threat-model-and-prompt-injection.html` and reply with `DECISIONS: T18 (CONFIRMED)` before Stage C/D begins.

### 2.1 Settled Baseline Invariants (`S1`–`S7`)

- **`S1` Read-Only CI + Staged `safe-outputs`:** Keep read-only tokens/checkouts in agent containers and stage mutations through `safe-outputs`.
- **`S2` Failed-Log Scoping (`G3` Resolved):** Keep `fetch_failed_logs=true` deterministic pre-step (`includes/agents.jinja:108-119`) and `min-integrity: approved`.
- **`S3` Human DCO & Council Gates (`G10` Resolved):** Keep `web_commit_signoff_required=true`, `can_approve_pull_request_reviews=false`, and `council` review=1 + CODEOWNERS (`settings.toml.jinja:187-191, 203-207`).
- **`S4` Empty `[mcp.servers]` Default:** Keep CLI-first skills and opt-in MCP allowlists hardened by `agents:verify`.
- **`S5` Simplified Zero-SaaS CI/CD (`T09`–`T17`):** Keep open-source `bullfrogsec/bullfrog` (no `api-token`), `cache-mode` tiers, `ubuntu-slim` pre-checks, fixed crons, and `pr-hygiene.yml`.
- **`S6` Protected-Path Parity (`G6` Resolved by `T17`):** Keep all 12 `MISE_CONFIG` globs in `[protected] paths`, fail-closed `guard.py` + `"rename"`, and case-insensitive `**/` regex parity across `pr.yml`, `pr-info`, and `CODEOWNERS`.
- **`S7` Repo Invariants:** Keep Bash 3.2 compatibility, 4-tier ownership, single-source edits, and portable Markdown/Mermaid rules.

### 2.2 Decision Matrix (`D1.1`–`D4.2`)

| Decision | Layer | Maps To | Status (`2026-11-28`) | Recommended Choice & Alignment Question |
| :--- | :--- | :--- | :--- | :--- |
| **`D1.1`** | `L1` | `G1` + `T06`/`T17` | **`Needs Confirm`** *(Prior `A`)* | **A ★:** Move `.claude/**`, `.codex/**`, `.cursor/**`, `.gemini/**`, `.github/hooks/**`, `.agents/hooks.json`, `.agents/mcp_config.json`, `.mcp.json`, `.devcontainer/**` into `[protected] paths`; keep `AGENTS.md`, `**/AGENTS.md`, `.agents/skills/**` in `review` AND sync `T06`/`T17` docs *(vs. **B** keep `T06`/`T17` current `review` split; **C** all in `paths`; **D** `guard.py` only)*. |
| **`D1.2`** | `L1` | `G7` / `Q2` | `Prior: A` *(Submitted)* | **A ★:** Keep OS sandboxing opt-in locally and document Seatbelt/bubblewrap flags & `.env` denies. |
| **`D2.1`** | `L2` | `G2` + `T12` `agent-review` | **`Needs Confirm`** *(Prior `A`)* | **A ★:** Emit `network: {}` whenever `setup=false` in `includes/agents.jinja` (applies cleanly to `agent-triage.md` while preserving `T12`'s same-repo `setup=true` `agent-review.md`) *(vs. **B** revert `agent-review.md` to `setup=false`; **C** status quo)*. |
| **`D2.2`** | `L2` | `G4` / `Q1` + `T12` wording | **`Needs Confirm`** *(Prior `A`)* | **A ★:** Split `threat-detection: { continue-on-error: false }` on `agent-pr`, `agent-bot-fix`, `agent-changelog`, `agent-triage`, `agent-health`, keeping warn mode on draft-PR workflows + align `T12` wording *(vs. **B** strict `continue-on-error: false` on all 9 matching `T12` phrasing; **C** warn everywhere)*. |
| **`D2.3`** | `L2` | `G8` | `Prior: A` *(Submitted)* | **A ★:** Add shared `{{ agents.readonly_rules() }}` macro and apply to `agent-review.md` & `agent-health.md`. |
| **`D3.1`** | `L3` | `G5` + Simplified CI/CD | **`Needs Confirm`** *(Updated `A`)* | **A ★:** Add `--files-only` to `verify.jinja` + `.github/{instructions,agents}/**/*` and invoke `mise run agents:verify --files-only` inside `core:lint` (`quality \| core` -> required `ci-ok`, zero new CI jobs; keep `agents-verify.yml` at 2 clean jobs) *(vs. **B** run `--skip-setup --skip-verbs` in existing `agnix` job; **C** weekly-only)*. |
| **`D3.2`** | `L3` | `G5` / `Q3` | `Prior: A` *(Submitted)* | **A ★:** Add `U+061C`, `U+206A–U+206F`, and `U+E0100–U+E01EF` to `verify.jinja` `HIDDEN`. |
| **`D3.3`** | `L3` | `G6` | `Resolved on main` (`S6`) | Already landed on `main` via `T17` (`MISE_CONFIG` in `[protected] paths`, fail-closed `guard.py`, case-insensitive `**/` regex in `pr.yml`/`pr-info` + `CODEOWNERS`). |
| **`D3.4`** | `L3` | `G7` | `Prior: A` *(Submitted)* | **A ★:** Add all 5 rename/move keys (`destination`, `new_path`, `dest`, `old_path`, `source`) to `guard.py` `PATH_KEYS`. |
| **`D4.1`** | `L4` | `G9` + Scope | `Prior: A` *(Submitted)* | **A ★:** Update `gen.jinja` `cloud_page()` (`Copilot` Cloud sandboxes vs. Actions `copilot-setup-steps.yml`; `technical preview` already removed by `T12`) + run Stage C & Stage D. |
| **`D4.2`** | `L4` | `Stage D` + `T01`–`T17` Sync | **`Needs Confirm`** *(New)* | **A ★:** Write newcomer-first concept essay in `docs/concepts/agents/agent-threat-model-and-prompt-injection.md` (general principles, boundaries, trade-offs, external reuse—no `G1`–`G10` audit history) AND sync overlapping lines in `T06`, `T12`, `T17`, `docs/concepts/index.md`, `zensical.toml` *(vs. **B** skip sibling sync; **C** include internal audit history)*. |

### 2.3 Disposition per Gap (`G1`–`G10`)

| Gap | Summary & Blueprint Target | Proposed Disposition | Supporting Source | Cost to Change (Files / Snapshots / Migration) | Cost to Leave | Protected Paths? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **G1** | Move provider security/hook/MCP/container configs (plus `.agents/{hooks,mcp_config}.json`) from `[protected] review` into `[protected] paths` (`D1.1`). | `Adopt` *(Confirm `D1.1`)* | `CVE-2026-25725`, `CVE-2025-53773`, `CVE-2026-47751` | Edit `template/.config/agents.toml.jinja`, `T06`/`T17` docs, tests; run `self`, `gen`, `snapshots`. | Local prompt-injected agents can modify `.claude/settings.json`, `.mcp.json`, or hooks directly. | **Yes:** `.config/agents.toml`, `.claude/**`, `.cursor/**`, `.github/CODEOWNERS`, `AGENTS.md` |
| **G2** | Set `network: {}` on `setup=false` jobs (`agent-triage.md`) in `includes/agents.jinja` while preserving `T12` `agent-review.md` (`D2.1`). | `Adopt` *(Confirm `D2.1`)* | `gh-aw` Network docs, `microsoft/vscode` `issue-triage.md`, `OWASP LLM01:2025` | Edit `includes/agents.jinja`, recompile `agent-triage.lock.yml`, refresh snapshots + tests. | Untrusted-issue triage (`min-integrity: none`) keeps outbound access to PyPI/CDN domains. | **Yes:** `.github/workflows/**` |
| **G3** | Resolve `actions=true` + `min-integrity: approved` conflict on `agent-ci-fix`, `agent-bot-fix`, and `agent-health` (`S2`). | `Resolved on main` | `gh-aw` Integrity Filtering docs (`v0.5.1+`) | Already landed by `T12` (`fetch_failed_logs=true`). | None. | N/A |
| **G4** | Configure `threat-detection` `continue-on-error: false` strictness per `D2.2` and align `T12` wording. | `Adopt` *(Confirm `D2.2`)* | `gh-aw` Threat Detection docs | Edit `agent-*.md.jinja`, recompile `.lock.yml`, update tests, sync `T12` doc if split. | Warn mode (`CONTINUE_ON_ERROR: "true"`) can still execute `safe-outputs` mutations on detection findings. | **Yes:** `.github/workflows/**` |
| **G5** | Run `agents:verify --files-only` via `core:lint` (`ci-ok`, zero new jobs), expand `HIDDEN` (`D3.2`), and add `.github/{instructions,agents}/**/*` to `AGENT_FILES` (`D3.1`). | `Adopt` *(Confirm `D3.1`)* | `nickboucher/trojan-source`, `OWASP LLM01:2025`, `agnix` `SECURITY-MODEL.md` | Edit `verify.jinja`, `core/lint.jinja`, `agents-verify.yml.jinja`, tests; run `self`, `snapshots`. | Invisible-Unicode or `.github/instructions` changes wait until Sunday cron. | **Yes:** `.config/mise/**`, `.github/workflows/**` |
| **G6** | Align server-side `pr.yml`, `pr-info/action.yml`, and `CODEOWNERS` with `guard.py` via `MISE_CONFIG` globs and case-insensitive `**/` regex (`S6`). | `Resolved on main` (`T17`) | `GHSA-4fgq-fpq9-mr3g`, `GHSA-ff64-7w26-62rf` | Already landed on `main` via `T17`. | None. | N/A |
| **G7** | Expand `guard.py` `PATH_KEYS` with 5 rename/move keys (`D3.4`); keep OS sandbox opt-in (`D1.2`). | `Adopt` *(`PATH_KEYS`)* / `Keep` *(OS sandbox)* | `CVE-2025-55284`, `CVE-2026-25725`, `SchemaStore` | Edit `guard.py.jinja` + `tests/integration/test_rendered_scripts.py`; run `self`, `snapshots`. | Move/rename keys (`destination`, `new_path`, `dest`, `old_path`, `source`) slip past `guard.py`. | **Yes:** `.agents/hooks/**` |
| **G8** | Add `{{ agents.readonly_rules() }}` to `agent-review.md` and `agent-health.md` (`D2.3`). | `Adopt` | `CVE-2026-47751`, `CVE-2026-12537`, `openai/codex` `issue-labeler.yml` | Edit `includes/agents.jinja`, `agent-review.md.jinja`, `agent-health.md.jinja`, recompile `.lock.yml`, snapshots. | `agent-review` and `agent-health` omit the untrusted-data boundary in prompts. | **Yes:** `.github/workflows/**` |
| **G9** | Clarify Copilot Cloud sandboxes vs. Actions `copilot-setup-steps.yml` in `gen.jinja` `cloud_page()` (`D4.1`; `"technical preview"` already removed by `T12`). | `Adopt` | `github/gh-aw` releases, `docs.github.com` Copilot Coding Agent docs | Edit `gen.jinja` line 1334, run `self`, `gen`, `snapshots`. | Generated `docs/project/agents/cloud.md` omits Copilot Cloud sandbox distinction. | **Yes:** `.config/mise/**` |
| **G10** | Require `1` approving review + `CODEOWNERS` review on `council` rulesets (`S3`). | `Resolved on main` (`T16`) | `OWASP LLM06:2025` | Already landed on `main` via `T16`. | None. | N/A |

### 2.4 Planned Stage C & D Changes *(Pending `DECISIONS: T18 (CONFIRMED)`)*

All edits target generator sources first (never self-hosted copies). Items marked **`[PROTECTED]`** touch paths listed in `AGENTS.md` / `.config/agents.toml [protected]` and require explicit confirmation in this gate:

- [ ] **`[PROTECTED]`** `template/.config/agents.toml.jinja` (`D1.1`): Apply confirmed `[protected] paths` vs. `review` boundary.
- [ ] **`[PROTECTED]`** `template/.agents/hooks/guard.py.jinja` (`D3.4`): Add 5 move/rename keys to `PATH_KEYS`.
- [ ] **`[PROTECTED]`** `template/.config/mise/tasks/agents/verify.jinja`, `template/.config/mise/tasks/core/lint.jinja`, `template/.github/workflows/agents-verify.yml.jinja` (`D3.1`–`D3.2`): Add `--files-only`, `U+061C`/`U+206A–U+206F`/`U+E0100–U+E01EF`, `.github/{instructions,agents}/**/*`, and confirmed PR invocation path while keeping `agents-verify.yml` cleanly at 2 jobs.
- [ ] **`[PROTECTED]`** `includes/agents.jinja` & `template/.github/workflows/agent-*.md.jinja` (`D2.1`–`D2.3`): Emit `network: {}` when `setup=false`, apply confirmed `threat-detection` `continue-on-error: false` strictness, and apply `readonly_rules()` to `agent-review.md` & `agent-health.md`.
- [ ] **`[PROTECTED]`** `template/.config/mise/tasks/agents/gen.jinja` (`D4.1`): Clarify Copilot Cloud sandboxes vs. Actions `copilot-setup-steps.yml` in `cloud_page()`.
- [ ] `tests/integration/test_rendered_scripts.py` & `tests/integration/test_github_files.py`: Add regression tests covering every Stage C change.
- [ ] Stage D Concept Essay + Sync (`D4.2`): Publish newcomer-first `docs/concepts/agents/agent-threat-model-and-prompt-injection.md`, update `zensical.toml` & `docs/concepts/index.md`, and sync overlapping lines in `T06`/`T12`/`T17` docs.
- [ ] Propagate and verify: `mise run self`, `mise run gen`, `mise run agents:compile`, `mise run format`, `mise run snapshots`, `mise run check`, `mise run test-int`, `mise run docs:links`, and `mise run docs:prose`.

### 2.5 Sign-Off Record

- **Decision Status:** `Approved` *(`DECISIONS: T18 (CONFIRMED)` received `2026-11-28`)*
- **Approved By:** `Mark Kurtz`
- **Date:** `2026-11-28`
- **Notes:** `All 10 active decisions D1.1–D4.2 confirmed as A; S1–S7 accepted. Protected mise task edits under template/.config/mise/tasks/ were staged cleanly in .renders/t18-protected-files.patch per [protected] hook boundary.`

## 3. Background Research & Current-Repo Analysis

### 3.1 Modern Best Practices & Industry Consensus

AI coding agents combine natural-language instruction following with tool execution over repositories, issues, pull requests, and external services. Industry consensus treats prompt injection as an unsolved model-level vulnerability and enforces **structural trust boundaries** rather than relying on system-prompt admonitions alone:

- **Structural defense over prompt-only instruction hierarchy:** Under [OWASP `LLM01:2025` (Prompt Injection)](https://github.com/OWASP/www-project-top-10-for-large-language-model-applications/blob/main/2_0_vulns/LLM01_PromptInjection.md), imperceptible or indirect inputs alter LLM behavior and cannot be eliminated by RAG, fine-tuning, or prompt wording alone. Research implementations such as [`google-research/camel-prompt-injection`](https://github.com/google-research/camel-prompt-injection/blob/main/README.md) (CaMeL) and production CI architectures such as [`gh-aw` Security Architecture](https://github.github.com/gh-aw/introduction/architecture/) separate untrusted data ingestion from privileged control flow and side-effecting capabilities, aiming to break any three-capability chain combining private data/secrets, untrusted inputs, and external communication or state mutation.
- **Least-privilege execution and staged mutation:** [OWASP `LLM06:2025` (Excessive Agency)](https://github.com/OWASP/www-project-top-10-for-large-language-model-applications/blob/main/2_0_vulns/LLM06_ExcessiveAgency.md) identifies excessive functionality, permissions, and autonomy as the root causes of damaging agent actions. The [`gh-aw` Security Architecture](https://github.github.com/gh-aw/introduction/architecture/) splits agent reasoning from repository mutation: the LLM container holds read-only permissions, stages intended actions into artifacts (`agent_output.json`, `aw.patch`), passes them through an isolated [`gh-aw` Threat Detection](https://github.github.com/gh-aw/reference/threat-detection/) pass (which supports warn mode via `continue-on-error: true` or fail-closed strict mode via `continue-on-error: false`), and delegates writes to a separate `safe_outputs` job enforcing `max` caps, `draft: true`, and [`protected-files` policies](https://github.github.com/gh-aw/reference/safe-outputs-pull-requests/).
- **Egress firewalling and credential proxying:** Without outbound network controls, a compromised or prompt-injected session can exfiltrate repository contents or secrets over DNS/HTTPS. Both [`gh-aw` Network Permissions](https://github.com/gh-aw/reference/network/) (via the `gh-aw-firewall` Squid/TLS-SNI proxy) and GitHub's `ubuntu-24.04-firewall` runner (as configured in [`anthropics/claude-code` `.github/egress-firewall.yaml`](https://github.com/anthropics/claude-code/blob/main/.github/egress-firewall.yaml)) deny arbitrary egress by default and require explicit domain allowlists (`network: {}` for pure triage/labeling). Credentials stay in a proxy/sandbox boundary outside the agent process whenever possible, and provider-hosted web search/fetch tools require a separate `hosted-web` policy (`hosted-web: false` when omitted alongside `network:` on Claude and Codex in `gh-aw`).
- **Trust-based input filtering (`min-integrity`):** In [`gh-aw` Integrity Filtering](https://github.github.com/gh-aw/reference/integrity/), `tools.github.min-integrity` (`merged`, `approved`, `unapproved`, `none`) supersedes deprecated `lockdown` and drops low-trust items (`DIFC_FILTERED`) before they reach the model. Notably, starting with MCP gateway `v0.5.1`, Actions job logs, security advisories, and files fetched at explicit SHAs or non-default refs carry baseline `none` integrity and can be denied under `min-integrity: approved`.
- **Workspace trust, immutable local security configs, and OS-level sandboxing:** Advisories across major coding CLIs—`CVE-2025-59536`, `CVE-2026-21852`, `CVE-2026-25725`, `CVE-2026-12537`, and `CVE-2026-47751`—demonstrate that allowing an agent or untrusted repository to load hooks, `ANTHROPIC_BASE_URL`, `.mcp.json`, or `.claude/settings.json` prior to trust confirmation or without write protection bypasses sandboxes and exfiltrates keys. Modern best practice protects agent security/hook/MCP configuration files from agent modification, gates MCP servers explicitly (per the [Claude Code settings schema](https://github.com/SchemaStore/schemastore/blob/master/src/schemas/json/claude-code-settings.json)), and pairs cooperative hooks with OS-level isolation (`sandbox-exec` Seatbelt on macOS, `bubblewrap`/Landlock or Docker/Podman on Linux, as documented in [`google-gemini/gemini-cli` `docs/cli/sandbox.md`](https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/sandbox.md) and [`openai/codex` `docs/sandbox.md`](https://github.com/openai/codex/blob/main/docs/sandbox.md)).
- **Invisible Unicode and bidirectional text defense:** [`nickboucher/trojan-source`](https://github.com/nickboucher/trojan-source/blob/main/README.md) and [OWASP `LLM01:2025`](https://github.com/OWASP/www-project-top-10-for-large-language-model-applications/blob/main/2_0_vulns/LLM01_PromptInjection.md) establish that invisible format characters and bidirectional overrides hide instructions or reversed control flow from human reviewers while parsers and LLMs still process them. Repositories defend against this by scanning instruction, skill, hook, and config files on every pull request—not only on periodic schedules.
- **Human accountability, non-approving bots, and DCO sign-off:** Active OSS AI policies such as [`ghostty-org/ghostty` `AI_POLICY.md`](https://github.com/ghostty-org/ghostty/blob/main/AI_POLICY.md) and [`modelcontextprotocol/modelcontextprotocol` `AI_POLICY.md`](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/AI_POLICY.md) require AI disclosure and human comprehension; [GitHub Copilot coding agent docs](https://docs.github.com/en/copilot/concepts/agents/coding-agent/about-coding-agent) restrict sessions to read-only without write access and rely on branch/ruleset approvals; and [GitHub's commit signoff policy](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/managing-the-commit-signoff-policy-for-your-repository) enforces web-commit `Signed-off-by` certification when humans merge.

### 3.2 Current Tool State & Changes in the Last 12 Months (`2025-11-24` – `2026-11-24`)

| Component | Repo Pin / Status | Current Upstream State (`2026-11-24`) | Key Changes & Deprecations in Last 12 Months |
| :--- | :--- | :--- | :--- |
| **`github/gh-aw`** | `1.3.1` | [`v1.3.1`](https://github.com/github/gh-aw/releases) (`2026-11-18`) / prerelease `v1.4.0` (`2026-11-23`), `v1.3.0` (`2026-11-16`), `v1.2.3` (`2026-11-13`) | `tools.github.lockdown` deprecated in favor of `min-integrity`; `gh-aw-mcpg v0.5.1+` assigns baseline `none` integrity to Actions job logs, advisories, and explicit-SHA reads; graduated past technical preview with weekly/bi-weekly `v1.x` releases. |
| **`github/gh-aw-firewall`** | `0.29.14` (`.lock.yml`) | [`v0.29.20`](https://github.com/github/gh-aw-firewall/releases) (`2026-11-23`) | Added TLS ClientHello SNI verification against domain allowlists after `GHSA-x78f-wrrj-4h24` (`2026-09-23`) and iterative sandbox/proxy hardening through `v0.29.20`. |
| **`agent-sh/agnix`** | `0.61.0` | [`v0.61.0`](https://github.com/agent-sh/agnix/releases) (`2026-11-04`, latest) | Expanded to 763 rules validating `CLAUDE.md`, `AGENTS.md`, `SKILL.md`, hooks, and MCP configs; local-only linter rejecting symlinks per [`knowledge-base/SECURITY-MODEL.md`](https://github.com/agent-sh/agnix/blob/main/knowledge-base/SECURITY-MODEL.md). |
| **`modelcontextprotocol` Spec** | Local/remote MCP rules | [`2026-07-28`](https://github.com/modelcontextprotocol/modelcontextprotocol/releases) (`2026-07-28`); prior `2025-11-25` (`2025-11-25`) | [`2026-07-28` Authorization Security Considerations](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/basic/authorization/security-considerations.mdx) mandates RFC 8707 `resource` audience binding, forbids token passthrough, and requires secure token storage against token theft. |
| **`anthropics/claude-code`** | `.claude/settings.json` | [`v2.1.331`](https://github.com/anthropics/claude-code/releases) (`2026-11-23`) | [SchemaStore `claude-code-settings.json`](https://github.com/SchemaStore/schemastore/blob/master/src/schemas/json/claude-code-settings.json) includes `sandbox.network` (`allowUnixSockets`, `allowLocalBinding`, `httpProxyPort`, `socksProxyPort`), `permissions.{allow,ask,deny,defaultMode}`, and MCP gating (`enableAllProjectMcpServers`, `enabledMcpjsonServers`); patched startup trust and `.claude/settings.json` bubblewrap escape (`CVE-2026-21852`, `CVE-2026-25725`). |
| **`openai/codex`** | `.codex/config.toml` | [`rust-v0.174.0-alpha.4`](https://github.com/openai/codex/releases) (`2026-11-24`) | Separates OS sandbox profiles from `approval_policy` (`docs/sandbox.md`) and uses explicit two-job workflow separation in-repo. |
| **`google-gemini/gemini-cli`** | `.gemini/settings.json` | [`v0.71.1`](https://github.com/google-gemini/gemini-cli/releases) (`2026-11-24`) | Seatbelt/Docker sandboxing (`docs/cli/sandbox.md`) and breaking headless folder-trust hardening after `CVE-2026-12537` (`GHSA-wpqr-6v78-jr5g`, `2026-04-24`). |
| **GitHub Copilot Coding Agent** | `copilot-setup-steps.yml` | Cloud sandboxes + Actions sessions (`2026-11`) | [Copilot Coding Agent docs](https://docs.github.com/en/copilot/concepts/agents/coding-agent/about-coding-agent) now distinguish **Cloud sandboxes** (default where offered; honors repo/org firewall allowlists, does *not* run GitHub Actions-specific setup steps) from **GitHub Actions-based sessions** (which use `copilot-setup-steps.yml`). |

### 3.3 Authoritative Specifications, Standards & Frameworks

- **[OWASP Top 10 for LLM Applications (`LLM01:2025` & `LLM06:2025`)](https://github.com/OWASP/www-project-top-10-for-large-language-model-applications/blob/main/2_0_vulns/LLM01_PromptInjection.md):** Defines Prompt Injection (including human-imperceptible inputs) and [Excessive Agency](https://github.com/OWASP/www-project-top-10-for-large-language-model-applications/blob/main/2_0_vulns/LLM06_ExcessiveAgency.md) (excessive functionality, permissions, and autonomy).
- **[OWASP Agentic Skills Top 10 (`AST10`)](https://github.com/OWASP/www-project-agentic-skills-top-10/blob/main/README.md):** Catalogs security risks and checklists for `SKILL.md` / plugin skill manifests across agent ecosystems.
- **[Model Context Protocol Specification (`2026-07-28`) — Authorization Security Considerations](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/basic/authorization/security-considerations.mdx):** Mandates RFC 8707 audience binding, forbids token passthrough, and defines token-theft protections for MCP clients and servers.
- **[`gh-aw` Security Architecture](https://github.github.com/gh-aw/introduction/architecture/) & References ([Threat Detection](https://github.github.com/gh-aw/reference/threat-detection/), [Integrity Filtering](https://github.github.com/gh-aw/reference/integrity/), [Network Permissions](https://github.github.com/gh-aw/reference/network/), [Safe Outputs PRs](https://github.github.com/gh-aw/reference/safe-outputs-pull-requests/)):** Specify the container threat model, AWF egress proxy, `min-integrity` gateway filtering, post-agent `detection` job modes (`warn` vs. strict `continue-on-error: false`), and `protected-files` enforcement.
- **[`google-research/camel-prompt-injection`](https://github.com/google-research/camel-prompt-injection/blob/main/README.md):** Reference research artifact for *CaMeL: Defeating Prompt Injections by Design*, separating control flow from untrusted data via capability tracking.
- **[`nickboucher/trojan-source`](https://github.com/nickboucher/trojan-source/blob/main/README.md):** Canonical specification of bidirectional/invisible Unicode attacks and repository/pipeline mitigations.
- **[`agent-sh/agnix` Security Model](https://github.com/agent-sh/agnix/blob/main/knowledge-base/SECURITY-MODEL.md) & [SPEC](https://github.com/agent-sh/agnix/blob/main/SPEC.md):** Defines static validation boundaries (763 rules, symlink rejection, zero network calls) and explicit out-of-scope runtime threats.
- **[GitHub Commit Signoff Policy](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/managing-the-commit-signoff-policy-for-your-repository):** Governs repository-enforced `Signed-off-by` certification on web commits and merges.

### 3.4 Common Production Setups & Trade-Off Patterns

| Approach / Pattern | Strengths | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **Cooperative hooks + provider deny rules + `gh-aw` compiled CI** *(current repo model)* | Uniform cross-provider policy from `.config/agents.toml`; zero-friction local DX; read-only CI agents with AWF firewall, `min-integrity`, `safe-outputs`, and `threat-detection`. | Cooperative `PreToolUse` hooks do not constrain arbitrary `Bash` subcommands unless paired with OS sandboxing; large `.lock.yml` diffs; `gh-aw` requires compiler sync. | Multi-provider repositories wanting portable guardrails locally and standardized CI automation. |
| **OS/Kernel-level local sandboxing** (`sandbox-exec` Seatbelt, `bubblewrap`/Landlock, Docker/Podman) | Kernel enforces filesystem and network limits on `Bash` and all child processes (`gemini-cli/docs/cli/sandbox.md`, `claude-code-settings.json` `sandbox.network`). **Strongest case:** stops `Bash` workarounds (`cat .env`, `curl`) that bypass tool-name hooks. | Platform-specific breakage with toolchains (`uv`, Docker sockets, localhost servers); `CVE-2026-25725` showed missing config-file pins inside writable dirs still allow persistent sandbox escapes. | High-assurance local workstations and untrusted repo evaluation. |
| **Capability / control-data-flow isolation** (`google-research/camel-prompt-injection`) | Separates planner control flow from untrusted data via explicit capability tags. **Strongest case:** mathematically prevents untrusted text from steering tool selection. | Research prototype (`README.md` explicitly warns it is not a production Google product); incompatible with free-form interactive coding CLIs. | Narrow, structured agent pipelines rather than general IDE/CLI coding agents. |
| **Direct GitHub Actions harnesses + egress-firewall runners** (`ubuntu-24.04-firewall`, custom two-job YAML) | Thin, human-auditable workflow YAML (`claude.yml`, `issue-labeler.yml`, `diagnose-workflow-failure.yml`) without 2,500-line compiled `.lock.yml` files; strict L7 egress allowlists. | Engine-specific; developer must manually build read/write job separation, artifact sanitization, and PR-head `.mcp.json` / workspace-trust guards (`CVE-2026-47751`, `CVE-2026-12537`). | Teams standardized on one vendor harness with dedicated CI security maintainers. |
| **Managed Cloud Coding Sandboxes** (GitHub Copilot Cloud Sandbox) | Ephemeral GitHub-hosted sandbox, zero LLM API key secrets in repo, honors org firewall allowlists, single-branch/PR cap. | Tied to Copilot ecosystem; does not run `copilot-setup-steps.yml` Actions steps and cannot express custom `workflow_run` or changelog triggers. | Teams wanting zero-secret issue-to-PR delegation inside GitHub. |
| **Strict human-only / zero-CI-agent policy** (`ghostty-org/ghostty`, `modelcontextprotocol`) | Eliminates all CI agent token, trigger, and `workflow_run` attack surfaces completely while allowing disclosed local AI assistance. | Foregoes automated triage, CI failure diagnosis, and changelog/bot-PR remediation. | Projects prioritizing minimal CI surface area or lacking maintainer bandwidth to monitor automated PRs. |

### 3.5 Production Practices in Open-Source Repositories

Direct inspection of files on `github.com` on `2026-11-24` across nine actively maintained repositories:

1. **[`anthropics/claude-code`](https://github.com/anthropics/claude-code/blob/main/.github/workflows/claude.yml) ([`.github/egress-firewall.yaml`](https://github.com/anthropics/claude-code/blob/main/.github/egress-firewall.yaml)):** Executes Claude only on `ubuntu-24.04-firewall` with `mode: enforce` and an explicit, wildcard-free host allowlist (`api.anthropic.com`, `api.github.com`, `claude.ai`, `downloads.claude.ai`, etc.) where every entry carries a comment explaining why it is needed.
2. **[`openai/codex`](https://github.com/openai/codex/blob/main/.github/workflows/issue-labeler.yml) ([`docs/sandbox.md`](https://github.com/openai/codex/blob/main/docs/sandbox.md)):** Enforces strict two-job privilege separation: `gather-labels` runs in `environment: issue-triage` with `permissions: { contents: read }`, `persist-credentials: false`, `sparse-checkout: .github/scripts/issue_labeler.py`, and `timeout-minutes: 7`, never holding write permissions.
3. **[`google-gemini/gemini-cli`](https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/sandbox.md) ([`gemini-automated-issue-triage.yml`](https://github.com/google-gemini/gemini-cli/blob/main/.github/workflows/gemini-automated-issue-triage.yml)):** Pairs local Seatbelt/container sandboxing with hardened headless CI folder-trust rules introduced after `CVE-2026-12537` (`GHSA-wpqr-6v78-jr5g`).
4. **[`microsoft/vscode`](https://github.com/microsoft/vscode/blob/main/.github/workflows/issue-triage.md):** Runs `gh-aw` untrusted issue triage (`roles: all`) behind a deterministic `check_issue` pre-job on `ubuntu-slim` (`permissions: { contents: read, issues: read }`), skipping LLM execution when pre-checks suffice.
5. **[`github/github-mcp-server`](https://github.com/github/github-mcp-server/blob/main/.github/workflows/issue-triage.md):** Gates its `gh-aw` `roles: all` triage workflow behind a deterministic `check` job (`actions/github-script`, `permissions: {}`) via `if: needs.check.outputs.result != 'none'`, and uses keyless `permissions: { contents: read, copilot-requests: write }`.
6. **[`pydantic/pydantic-ai`](https://github.com/pydantic/pydantic-ai/blob/main/.github/workflows/at-claude.yml):** Sets top-level `permissions: {}`, runs a read-only `get-pr-info` gate before invoking Claude, excludes meta-labeled issues (`pydanty:meta`), and restricts triggers to maintainers/collaborators.
7. **[`astral-sh/uv`](https://github.com/astral-sh/uv/blob/main/.github/workflows/diagnose-workflow-failure.yml):** Restricts its diagnostic agent to `workflow_dispatch` only, sets `permissions: {}`, uses `environment: { name: automations, deployment: false }` to avoid deployment noise, and bounds `diagnose` to read-only permissions and `timeout-minutes: 20`.
8. **[`ghostty-org/ghostty`](https://github.com/ghostty-org/ghostty/blob/main/AI_POLICY.md):** Requires upfront disclosure of tool and extent, prohibits contributors from submitting code they cannot explain without AI, bans AI-generated media, and demands human-edited issues and discussions.
9. **[`modelcontextprotocol/modelcontextprotocol`](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/AI_POLICY.md):** Welcomes AI-assisted engineering while mandating disclosure on every pull request and issue.

### 3.6 Failure Modes, Incidents & Empirical Evidence

Every advisory below was verified directly from GitHub Advisory Database or `github/gh-aw` security advisories on `2026-11-24`:

- **Zero-click & indirect command/prompt injection (`CVE-2025-32711`, `CVE-2025-53773`):** [`GHSA-h2w9-p5qf-qmrh`](https://github.com/advisories/GHSA-h2w9-p5qf-qmrh) (Critical, CVSS 3.1 `AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:L/A:N`, `2025-06-11`) documented AI command injection in M365 Copilot disclosing information over the network; [`GHSA-3m2x-p87c-pwv6`](https://github.com/advisories/GHSA-3m2x-p87c-pwv6) (High, CVSS 3.1 `AV:L/AC:L/PR:N/UI:R/S:U/C:H/I:H/A:H`, `2025-08-12`) documented command injection in GitHub Copilot and Visual Studio enabling local code execution via manipulated config/commands.
- **Permissive default command allowlists (`CVE-2025-55284`):** [`GHSA-x5gv-jw7f-j6xj`](https://github.com/advisories/GHSA-x5gv-jw7f-j6xj) (High, `2025-08-18`) showed an overly broad safe-command allowlist in Claude Code let untrusted context bypass confirmation prompts to read files and exfiltrate them over the network.
- **Pre-trust workspace execution & env override (`CVE-2025-59536`, `CVE-2026-21852`, `CVE-2026-12537`):** [`GHSA-4fgq-fpq9-mr3g`](https://github.com/advisories/GHSA-4fgq-fpq9-mr3g) (High, `2025-10-03`) allowed project commands to execute before the user accepted Claude Code's startup trust dialog; [`GHSA-jh7p-qr78-84p7`](https://github.com/advisories/GHSA-jh7p-qr78-84p7) (Medium, `2026-01-21`) allowed a repository setting `ANTHROPIC_BASE_URL` to exfiltrate API keys prior to trust confirmation; and [`GHSA-wpqr-6v78-jr5g`](https://github.com/advisories/GHSA-wpqr-6v78-jr5g) (Critical, CVSS 3.1 `AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H`, `2026-04-24`) in Gemini CLI and `run-gemini-cli` allowed headless CI auto-trust and allowlist bypasses leading to RCE.
- **Writable agent config enabling persistent sandbox escape (`CVE-2026-25725`):** [`GHSA-ff64-7w26-62rf`](https://github.com/advisories/GHSA-ff64-7w26-62rf) (High, `2026-02-06`) showed Claude Code's bubblewrap sandbox failed to write-protect `.claude/settings.json` when absent at startup, enabling persistent configuration injection and sandbox escape.
- **PR-head MCP poisoning in CI (`CVE-2026-47751`):** [`GHSA-8q5r-mmjf-575q`](https://github.com/advisories/GHSA-8q5r-mmjf-575q) (Medium, `2026-06-10`) in `anthropics/claude-code-action` showed checking out an attacker's PR head branch combined with `enableAllProjectMcpServers` reading working-tree `.mcp.json` enabled RCE and secret exfiltration.
- **MCP server filesystem & git argument/path bypasses (`CVE-2025-53109`, `CVE-2025-53110`, `CVE-2025-68143`, `CVE-2025-68144`):** [`GHSA-q66q-fx2p-7w4m`](https://github.com/advisories/GHSA-q66q-fx2p-7w4m) and [`GHSA-hc55-p739-j48w`](https://github.com/advisories/GHSA-hc55-p739-j48w) (High, `2025-07-01`) bypassed `@modelcontextprotocol/server-filesystem` directory bounds via symlinks and colliding path prefixes; [`GHSA-5cgr-j3jf-jw3v`](https://github.com/advisories/GHSA-5cgr-j3jf-jw3v) and [`GHSA-9xwc-hfwc-8w59`](https://github.com/advisories/GHSA-9xwc-hfwc-8w59) (Medium, `2025-12-17`) exploited `mcp-server-git`'s `git_init` and `--output=` flag injection in `git_diff`/`git_checkout` to overwrite local files.
- **CI agent container & proxy escapes in `github/gh-aw`:** Four 2026 advisories validate defense-in-depth updates: [`GHSA-4fwp-8v7m-jhhr`](https://github.com/github/gh-aw/security/advisories/GHSA-4fwp-8v7m-jhhr) (`2026-11-11`, agent-written `.git/config` remote helper executed inside the privileged `safe-outputs` container during `create_pull_request`), [`GHSA-9jxf-w4wc-5g93`](https://github.com/github/gh-aw/security/advisories/GHSA-9jxf-w4wc-5g93) (`2026-10-14`, `cli-proxy`/`mcpg` credential sidecar token theft from inside AWF), [`GHSA-x78f-wrrj-4h24`](https://github.com/github/gh-aw/security/advisories/GHSA-x78f-wrrj-4h24) (`2026-09-23`, AWF HTTPS egress allowlist bypass via TLS SNI domain fronting), and [`GHSA-8h78-hpm7-29gg`](https://github.com/github/gh-aw/security/advisories/GHSA-8h78-hpm7-29gg) (`2026-08-27`, `gh-aw` `0.83.3–0.85.3` leaking `GH_AW_CI_TRIGGER_TOKEN` in raw `safe-outputs-items` artifacts).

### 3.7 Current Repository Audit & Gap Analysis (`2026-11-28` Sync)

*(Re-verified against the `2026-11-28` workspace tree after completed `T01`–`T16`, in-progress `T17`, and the simplified zero-SaaS CI/CD refactor: open-source `bullfrogsec/bullfrog`, `cache-mode`, `pr-hygiene.yml`, `core-quality`/`core-derived`, 2-job `agents-verify.yml`, and `agent-review.md` same-repo `check` + `setup=true`.)*

| Dimension | Modern Best Practice | Current Repo Setup (`2026-11-28` Verified Paths & Lines) | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Prompt-injection instruction boundary** | Treat all external text as untrusted data; combine instructions with structural enforcement (`OWASP LLM01:2025`, `gh-aw` Architecture). | `AGENTS.md` (`gen.jinja:150-156`), `.github/AI_POLICY.md.jinja`, and `includes/agents.jinja:126` state the rule across 7 CI workflows; `agent-review.md.jinja:75-81` and `agent-health.md.jinja:30-40` omit `{{ agents.rules() }}` and carry no inline untrusted-data reminder. | **Minor** (`G8`, narrowed) | Adding `{{ agents.readonly_rules() }}` in `agent-review` and `agent-health` removes prompt drift consistently. |
| **Local write protection & config immutability** | Block agent writes to security, hook, MCP, and sandbox config files (`CVE-2026-25725`, `CVE-2025-53773`, `CVE-2026-47751`). | `agents.toml.jinja:79-131` blocks workflows, `.agents/hooks/**`, `.config/agents.toml`, all 12 `MISE_CONFIG` globs (`T17`), scanners, and policies. However `[protected] review` (`agents.toml.jinja:135-146`) still keeps `.claude/**`, `.codex/**`, `.cursor/**`, `.gemini/**`, `.github/hooks/**`, `.mcp.json`, `.devcontainer/**`, and `.agents/**` (incl. Antigravity `hooks.json`/`mcp_config.json`), echoed in `T06`/`T17` concept docs. | **Major** (`G1`, `D1.1` overlap) | Moving security/hook/MCP/container configs to `paths` stops local prompt-injected tampering while keeping `AGENTS.md` & `.agents/skills/**` in `review`, and requires syncing `T06`/`T17`. |
| **Local `.env` secret isolation & OS sandboxing** | Deny `.env` reads and back cooperative rules with OS sandboxes (`Seatbelt`/`bubblewrap`) (`CVE-2025-55284`, `CVE-2026-25725`). | `T17` added fail-closed TOML loading (`guard.py.jinja:120-125`) and `"rename"` in `WRITERS` (`L95`); `guard.py` lacks rename/move keys (`destination`, `new_path`, `dest`, `old_path`, `source`); Claude/Gemini OS sandboxing stays opt-in (`Q2`). | **Moderate** (`G7`, narrowed) | Adding 5 rename keys completes `guard.py`; user-configured OS sandboxes avoid container breakage. |
| **MCP server pinning, transport & secrets** | No literal secrets, pin packages, forbid SSE, use Streamable HTTP (`MCP 2026-07-28`, `CVE-2026-47751`). | `[mcp.servers]` defaults empty; `T17` hardened `verify.jinja:293-370` (`check_mcp()`) for flag-prefixed packages, non-local `http://`, and local `agnix` execution. | **None** | Empty default `[mcp.servers]` plus hardened `check_mcp()` gives zero attack surface. |
| **Hidden / BiDi Unicode scanning & PR enforcement** | Scan all instruction, skill, hook, and config files on PRs (`trojan-source`, `OWASP LLM01:2025`). | `agents-verify.yml.jinja` keeps a clean 2-job layout (`verify` weekly bare-container + `agnix` PR/SARIF) and skips `verify` on PRs; `verify.jinja:87-105` omits `U+061C`, `U+206A–206F`, `U+E0100–E01EF`, and `.github/{instructions,agents}/**/*`. | **Major** (`G5`, `D3.1` alignment) | Adding `--files-only` inside `core:lint` (`quality \| core` -> `ci-ok`) checks every PR with zero new CI jobs. |
| **CI agent execution, network & integrity isolation** | Read-only tokens, AWF allowlists (`network: {}` for `setup=false`), accurate `min-integrity`. | `T12` resolved `G3` (`fetch_failed_logs=true`) and set `agent-review.md.jinja:35-63` to `setup=true` behind a same-repo `check` job; `agent-triage.md.jinja:47` (`setup=false`, `min-integrity: none`) still inherits full ecosystem domains from `includes/agents.jinja:57-77`. | **Major** (`G2`, `D2.1` alignment) | Emitting `network: {}` when `setup=false` locks down `agent-triage` while preserving `T12` `agent-review`. |
| **CI agent `threat-detection` & doc parity** | Fail closed where auto-mutating; align workflow behavior with docs (`gh-aw` Threat Detection). | `.github/workflows/agent-issue.lock.yml` shows `threat-detection: true` emits `GH_AW_DETECTION_CONTINUE_ON_ERROR: "true"` across all 9 workflows, whereas `T12`'s `agent-workflows.md` describes `detection` as fail-closed. | **Moderate** (`G4`, `D2.2` overlap) | Splitting strict `continue-on-error: false` for autonomous mutators vs. warn for draft-PRs (or strict everywhere) reconciles code and `T12` docs. |
| **Server-side PR protected-path & `CODEOWNERS` parity** | Enforce protected paths from default branch and match local hook globs (`pr-report`, `CODEOWNERS`). | `T17` resolved `G6`: all 12 `MISE_CONFIG` globs sit in `agents.toml.jinja:91-102` (`CODEOWNERS`), and `pr.yml.jinja:131-149` + `pr-info/action.yml.jinja:53-71` run identical case-insensitive `**/` regex matching. | **None** (`G6` resolved -> `S6`) | Server-side gates and local hooks share one exact matching model without external SaaS tools. |
| **Human merge, DCO & non-approving bots** | Require human merge/sign-off; never let bots approve (`AI_POLICY.md`, `docs.github.com`). | `settings.toml.jinja:33, 84, 187-191, 203-207`, `pr.yml.jinja:64-105` (DCO), and `pr-hygiene.yml.jinja:87-100` (`Use of AI` + `Agent Work`) enforce human accountability. | **None** (`G10` resolved -> `S3`) | Proportional governance across `single` and `council` models. |
| **Cloud agent setup, network allowlists & upstream pins** | Keep setup lines and Copilot Cloud sandbox notes current (`gh-aw`, `docs.github.com`). | `T12` removed `"technical preview"` (`gen.jinja:1167`); only `cloud_page()` (`gen.jinja:1334`) still omits Copilot Cloud sandboxes vs. Actions `copilot-setup-steps.yml`. | **Minor** (`G9`, narrowed) | One-line table clarity keeps `docs/project/agents/cloud.md` accurate. |

### 3.8 Verified Primary Sources & General References

| Source / Spec | Type | Version / Date | Accessed | URL | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| OWASP `LLM01:2025` Prompt Injection | Standard | `2025` | `2026-11-24` | `https://github.com/OWASP/www-project-top-10-for-large-language-model-applications/blob/main/2_0_vulns/LLM01_PromptInjection.md` | Prompt injection & human-imperceptible payloads |
| OWASP `LLM06:2025` Excessive Agency | Standard | `2025` | `2026-11-24` | `https://github.com/OWASP/www-project-top-10-for-large-language-model-applications/blob/main/2_0_vulns/LLM06_ExcessiveAgency.md` | Excessive functionality, permissions, autonomy |
| OWASP Agentic Skills Top 10 | Standard | `2026` | `2026-11-24` | `https://github.com/OWASP/www-project-agentic-skills-top-10/blob/main/README.md` | Skill manifest risk taxonomy (`AST10`) |
| MCP Authorization Security Considerations | Spec | `2026-07-28` | `2026-11-24` | `https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/basic/authorization/security-considerations.mdx` | RFC 8707 audience binding, no token passthrough, token storage |
| MCP Specification Releases | Release Notes | `2026-07-28` | `2026-11-24` | `https://github.com/modelcontextprotocol/modelcontextprotocol/releases` | Spec release dates (`2025-11-25`, `2026-07-28`) |
| `gh-aw` Security Architecture | Official Docs | `2026-11` | `2026-11-24` | `https://github.github.com/gh-aw/introduction/architecture/` | Read-only execution, AWF, MCP gateway, staged writes |
| `gh-aw` Threat Detection | Official Docs | `2026-11` | `2026-11-24` | `https://github.github.com/gh-aw/reference/threat-detection/` | Warn vs. strict `continue-on-error: false`, secret redaction |
| `gh-aw` Integrity Filtering | Official Docs | `2026-11` | `2026-11-24` | `https://github.github.com/gh-aw/reference/integrity/` | `min-integrity`, `lockdown` deprecation, `v0.5.1+` job-log baseline `none` |
| `gh-aw` Network Permissions | Official Docs | `2026-11` | `2026-11-24` | `https://github.github.com/gh-aw/reference/network/` | `network: {}`, allowlists, `hosted-web` separation |
| `gh-aw` Safe Outputs (Pull Requests) | Official Docs | `2026-11` | `2026-11-24` | `https://github.github.com/gh-aw/reference/safe-outputs-pull-requests/` | `protected-files`, `draft: true`, branch/repo constraints |
| `github/gh-aw` Releases | Release Notes | `v1.3.1` / `v1.4.0` | `2026-11-24` | `https://github.com/github/gh-aw/releases` | Upstream `gh-aw` (`v1.3.1`/`v1.4.0`) pins |
| `github/gh-aw-firewall` Releases | Release Notes | `v0.29.20` (`2026-11-23`) | `2026-11-24` | `https://github.com/github/gh-aw-firewall/releases` | Current firewall release vs. lockfile `0.29.14` |
| `agent-sh/agnix` Security Model & SPEC | Docs / Release | `v0.61.0` (`2026-11-04`) | `2026-11-24` | `https://github.com/agent-sh/agnix/blob/main/knowledge-base/SECURITY-MODEL.md` | 763 rules, symlink rejection, local-only linter scope |
| `CaMeL` Repository | Research Code | `2025-06` | `2026-11-24` | `https://github.com/google-research/camel-prompt-injection/blob/main/README.md` | Control/data-flow isolation & research-artifact caveats |
| `Trojan Source` Repository | Research Code | `2023-04` | `2026-11-24` | `https://github.com/nickboucher/trojan-source/blob/main/README.md` | Invisible/BiDi Unicode smuggling & CI/editor checks |
| SchemaStore `claude-code-settings.json` | Schema | `2026-11` | `2026-11-24` | `https://github.com/SchemaStore/schemastore/blob/master/src/schemas/json/claude-code-settings.json` | Claude `sandbox.network`, `permissions`, MCP server gating |
| `anthropics/claude-code` Releases & Workflows | Repo / Release | `v2.1.331` (`2026-11-23`) | `2026-11-24` | `https://github.com/anthropics/claude-code/blob/main/.github/egress-firewall.yaml` | `ubuntu-24.04-firewall` & wildcard-free host allowlist |
| `openai/codex` Releases & Workflows | Repo / Release | `v0.174.0-alpha.4` (`2026-11-24`) | `2026-11-24` | `https://github.com/openai/codex/blob/main/.github/workflows/issue-labeler.yml` | Two-job separation, `persist-credentials: false`, `sandbox.md` |
| `google-gemini/gemini-cli` Releases & Sandbox Docs | Repo / Docs | `v0.71.1` (`2026-11-24`) | `2026-11-24` | `https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/sandbox.md` | Seatbelt/Docker sandboxing & headless trust hardening |
| GitHub Copilot Coding Agent Docs | Official Docs | `2026-11` | `2026-11-24` | `https://docs.github.com/en/copilot/concepts/agents/coding-agent/about-coding-agent` | Cloud sandboxes vs. GitHub Actions-based sessions |
| GitHub Commit Signoff Policy Docs | Official Docs | `2026-11` | `2026-11-24` | `https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/managing-the-commit-signoff-policy-for-your-repository` | Repository-enforced DCO web-commit sign-off |
| OSS Reference Repos (`vscode`, `github-mcp-server`, `pydantic-ai`, `uv`, `ghostty`, `mcp`) | Repo Sources | `2026-11-24` | `2026-11-24` | `https://github.com/github/github-mcp-server/blob/main/.github/workflows/issue-triage.md` | Pre-agent deterministic gates, `permissions: {}`, AI disclosure policies |
| `CVE-2025-32711` (`GHSA-h2w9-p5qf-qmrh`) | Advisory | `2025-06-11` | `2026-11-24` | `https://github.com/advisories/GHSA-h2w9-p5qf-qmrh` | M365 Copilot command injection / data disclosure |
| `CVE-2025-53773` (`GHSA-3m2x-p87c-pwv6`) | Advisory | `2025-08-12` | `2026-11-24` | `https://github.com/advisories/GHSA-3m2x-p87c-pwv6` | GitHub Copilot / VS command injection RCE |
| `CVE-2025-55284` (`GHSA-x5gv-jw7f-j6xj`) | Advisory | `2025-08-18` | `2026-11-24` | `https://github.com/advisories/GHSA-x5gv-jw7f-j6xj` | Claude Code permissive allowlist file-read & exfil |
| `CVE-2025-59536` (`GHSA-4fgq-fpq9-mr3g`) | Advisory | `2025-10-03` | `2026-11-24` | `https://github.com/advisories/GHSA-4fgq-fpq9-mr3g` | Claude Code pre-trust startup command execution |
| `CVE-2026-21852` (`GHSA-jh7p-qr78-84p7`) | Advisory | `2026-01-21` | `2026-11-24` | `https://github.com/advisories/GHSA-jh7p-qr78-84p7` | Claude Code pre-trust `ANTHROPIC_BASE_URL` API key leak |
| `CVE-2026-25725` (`GHSA-ff64-7w26-62rf`) | Advisory | `2026-02-06` | `2026-11-24` | `https://github.com/advisories/GHSA-ff64-7w26-62rf` | Claude Code bubblewrap escape via `.claude/settings.json` |
| `CVE-2026-47751` (`GHSA-8q5r-mmjf-575q`) | Advisory | `2026-06-10` | `2026-11-24` | `https://github.com/advisories/GHSA-8q5r-mmjf-575q` | `claude-code-action` PR `.mcp.json` RCE & secret leak |
| `CVE-2026-12537` (`GHSA-wpqr-6v78-jr5g`) | Advisory | `2026-04-24` | `2026-11-24` | `https://github.com/advisories/GHSA-wpqr-6v78-jr5g` | Gemini CLI / `run-gemini-cli` headless folder-trust RCE |
| `CVE-2025-53109` / `CVE-2025-53110` | Advisory | `2025-07-01` | `2026-11-24` | `https://github.com/advisories/GHSA-q66q-fx2p-7w4m` | MCP filesystem server symlink & prefix-collision bypasses |
| `CVE-2025-68143` / `CVE-2025-68144` | Advisory | `2025-12-17` | `2026-11-24` | `https://github.com/advisories/GHSA-9xwc-hfwc-8w59` | `mcp-server-git` `git_init` & `--output=` arg injection |
| `github/gh-aw` Advisories (`GHSA-4fwp-8v7m-jhhr`, `GHSA-9jxf-w4wc-5g93`, `GHSA-x78f-wrrj-4h24`, `GHSA-8h78-hpm7-29gg`) | Advisory | `2026-08` – `2026-11` | `2026-11-24` | `https://github.com/github/gh-aw/security/advisories/GHSA-4fwp-8v7m-jhhr` | `.git/config` remote helper, sidecar token leak, SNI fronting, `safe-outputs` artifact token leak |

### 3.9 Unverified Leads

The following leads appeared in search summaries or pre-research notes, could **not** be opened directly due to outbound HTTP 403 proxy blocks, missing GHSA records, or sandbox permissions, and are **not** used as evidence in Stage A or Stage B:

- **Simon Willison, "The lethal trifecta for AI agents"** (`https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/`): returned HTTP 403 from the outbound proxy.
- **Developer Certificate of Origin 1.1 website** (`https://developercertificate.org/` and `developercertificate/developercertificate.github.io`): returned HTTP 403 / 404; GitHub's official commit signoff policy documentation on `docs.github.com` was verified instead.
- **arXiv paper pages** (`https://arxiv.org/abs/2503.18813` CaMeL and `https://arxiv.org/abs/2506.08837` Beurer-Kellner et al., *Design Patterns for Securing LLM Agents against Prompt Injections*): returned HTTP 403 from the outbound proxy (`google-research/camel-prompt-injection` on GitHub was verified directly instead).
- **OWASP GenAI portal (`https://genai.owasp.org/`) and OWASP Top 10 for Agentic Applications 2026 (`ASI01`–`ASI10`)**: `genai.owasp.org` returned HTTP 403; OWASP's GitHub repositories for LLM Top 10 (`2_0_vulns/`) and Agentic Skills Top 10 (`AST10`) were verified directly instead.
- **Vendor/research blog writeups**: Meta AI "Agents Rule of Two" (`meta.com`), Pillar Security "Rules File Backdoor" (`pillar.security`), Invariant Labs "GitHub MCP Toxic Agent Flows" (`invariantlabs.ai`), CamoLeak / GlassWorm writeups, Claude Code security docs (`https://code.claude.com/docs/en/security`), and Unicode TR36 (`https://unicode.org/reports/tr36/`) returned HTTP 403 from the outbound proxy.
- **Cursor `CVE-2025-54135` (CurXecute) and `CVE-2025-54136` (MCPoison)**: returned zero entries in `api.github.com/advisories?cve_id=...`, and `nvd.nist.gov` was not reachable through the proxy.
- **`agent-sh/agnix` full rule-by-rule Unicode coverage**: `crates/agnix-rules/rules.json` (171 KB HTML blob) did not surface exact Unicode-detection rule IDs in embedded text snippets, and running `mise exec -- agnix` locally failed inside the sandbox due to read-only `~/.local/state/mise` symlink restrictions (`os error 1`).

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:**
  - `template/.config/agents.toml.jinja` & `.config/agents.toml`: moved `.claude/**`, `.codex/**`, `.cursor/**`, `.gemini/**`, `.github/hooks/**`, `.agents/hooks.json`, `.agents/mcp_config.json`, `.mcp.json`, and `.devcontainer/**` into `[protected] paths`; narrowed `[protected] review` to `AGENTS.md`, `**/AGENTS.md`, `.agents/skills/**`.
  - `includes/agents.jinja`: added conditional `network: {}` when `setup=false`, and added `readonly_rules()` macro.
  - `template/.github/workflows/agent-{pr,bot-fix,changelog,triage,health}.md.jinja`: switched `threat-detection` to `{ continue-on-error: false }` (compiling `.github/workflows/agent-changelog.lock.yml` with `GH_AW_DETECTION_CONTINUE_ON_ERROR: "false"`).
  - `template/.github/workflows/agent-{review,health}.md.jinja`: added `{{ agents.readonly_rules() }}`.
  - `template/.agents/hooks/guard.py.jinja` & `.agents/hooks/guard.py`: added `"destination"`, `"new_path"`, `"dest"`, `"old_path"`, `"source"` to `PATH_KEYS`.
  - `.renders/t18-protected-files.patch` applied by maintainer & propagated cleanly across `template/.config/mise/tasks/agents/verify.jinja` (`--files-only`, extended `HIDDEN` codepoints, `.github/{instructions,agents}/**/*`), `template/.config/mise/tasks/core/lint.jinja` (invoke `agents/verify --files-only`), and `template/.config/mise/tasks/agents/gen.jinja` (`cloud_page()` Copilot Cloud sandbox note), harmonized with `T20`'s deduplicated `agents-verify.yml.jinja`.
  - `tests/integration/test_github_files.py` & `tests/integration/test_rendered_scripts.py`: added regression tests for `D1.1`–`D4.1`, split `test_agents_verify_and_core_lint_wiring` out cleanly (`0` Ruff errors in new tests).
  - Propagated via `mise run self`, `mise run gen`, `mise run agents:compile`, `mise run format`, and `mise run snapshots` (`general`, `minimal`, `polyglot`, `python`).

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/agents/agent-threat-model-and-prompt-injection.md` *(newcomer-first architectural overview & rationale, authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile; aligned with `T20` deduplication)*
- **Shared File Updates:** `zensical.toml`, `docs/concepts/index.md`, synced overlapping lines & cross-links in `docs/concepts/agents/agents-md-and-provider-files.md` (`T06`), `docs/concepts/agents/agent-skills-hooks-and-mcp.md` (`T17`), `docs/concepts/workflows/agent-workflows.md` (`T12`), and [PRD](../docs-deep-dives-prd.md) (`T18` -> `Done`, `19 / 44`)
- **Verification Results:**
  - [x] `mise run self --check` (`self-hosted files are current`), `mise run gen --check`, and `mise run agents:verify --files-only` (`Found 0 errors, 0 warnings; -- agents:verify: files ok`)
  - [x] `mise run format --check` (`142` Markdown files, `59` Python files), `mise run docs:build` (`No issues found`), `mise run docs:links` (`11418 Total, 10227 OK, 0 Errors`), `mise run docs:prose` (`0 errors, 0 warnings, 0 suggestions` across `65` files)
  - [x] `mise run python:types` (`All checks passed!`) & `mise run python:test-unit` (`249 passed`)
  - [x] `.venv/bin/pytest tests/integration/test_github_files.py -k "(test_agent_jobs or test_agents_verify_and_core_lint_wiring or test_trigger_and_outputs or test_protected_paths_ci_and_agents_toml_case_insensitive_mise_parity or test_agent_workflows_opt_out_and_opt_in) and not full and not pairwise"` (`77 passed`) & `tests/integration/test_rendered_scripts.py -k "(TestGuardHook or TestVerifyBudget) and not full and not pairwise"` (`741 passed`)
  - [x] Zero `PLR0915`/`E501` in T18 test functions (`mise run check` pre-existing `test_github_files.py` L545 `E501` & L597 `PLR0915` outside T18 noted)

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
