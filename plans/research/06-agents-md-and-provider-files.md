<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T06` — Designing `AGENTS.md` and Multi-Provider Config

- **Task ID:** `T06` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/agents/agents-md-and-provider-files.md`
- **Priority / Scope:** `P0 (Pilot)` · `R+O`
- **Current Stage:** `Done` *(Stages A–D complete and verified)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** Mark Kurtz (`2026-11-25`) — Approved

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

Multi-provider agent configuration balances three tensions: **cross-tool interoperability** (avoiding duplicated, drifting markdown instructions across tools), **minimal upfront context** (keeping always-loaded tokens low so agents neither waste budget nor over-explore), and **deterministic enforcement** (never relying on Markdown prose to enforce security boundaries).

- **Use `AGENTS.md` as the single plain-Markdown root instruction file — keep it strictly minimal and non-obvious:** Under the [Agentic AI Foundation (`AAIF`)](https://www.linuxfoundation.org/press/linux-foundation-announces-the-formation-of-the-agentic-ai-foundation), [`AGENTS.md`](https://raw.githubusercontent.com/agentsmd/agents.md/main/README.md) has converged as the vendor-neutral "README for agents" read natively at root (and in nested package folders) by Codex CLI, Cursor, GitHub Copilot (Coding Agent and Code Review), Google Antigravity, and Claude Code (`>= v2.1.277`), and via `context.fileName` in Gemini CLI. Empirical evaluation in [Gloaguen et al. (`arXiv:2602.11988v3`)](https://arxiv.org/abs/2602.11988) shows that context files consistently raise inference cost by >20% without statistically significant task-success gains, and that repository overviews fail to help agents locate files faster. Consensus across [Anthropic's memory guide](https://code.claude.com/docs/en/memory.md) (`< 200` lines; `/doctor` strips derivable layouts/overviews) and [Cursor's rules guide](https://cursor.com/docs/rules.md) is to include only non-obvious build/check commands, boundaries, and conventions an agent cannot infer from the tree.
- **Avoid bloat, lint leakage, and doc drift:**
  - *Bloat:* Exceeding provider budgets silently truncates or degrades adherence — Codex caps the combined root-to-CWD `AGENTS.md` chain at `project_doc_max_bytes = 32 KiB` ([Codex `AGENTS.md` guide](https://learn.chatgpt.com/docs/agent-configuration/agents-md.md)), Antigravity caps each rule file at `24,000` bytes and demotes rules past an aggregate `20,000`-token rules budget ([Antigravity Rules](https://antigravity.google/docs/rules.md)), and Claude Code warns past `200` lines ([Claude Code Memory](https://code.claude.com/docs/en/memory.md)).
  - *Lint leakage:* Copying formatting, style, and compiler rules into `AGENTS.md` wastes always-loaded tokens and creates drift against CI linters ([Cursor Rules](https://cursor.com/docs/rules.md) and [Codex Code Review guidance](https://learn.chatgpt.com/docs/agent-configuration/agents-md.md) explicitly advise leaving style and lint checks to linters/CI and referencing commands instead).
  - *Drift:* Maintaining separate hand-written `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`, and `AGENTS.md` files inevitably drifts; teams converge on either native `AGENTS.md` discovery alone, lightweight imports (`@AGENTS.md` / `context.fileName`), or deterministic generation from one source of truth plus CI drift checks.
- **Offload multi-step procedures to [Agent Skills](https://agentskills.io/specification) (`.agents/skills/<name>/SKILL.md`) for progressive disclosure:** Every inspected provider supports `SKILL.md` progressive disclosure (injecting only `name` and `description` at startup and loading full steps on demand). Five of the six major providers (Antigravity, Codex, Copilot, Cursor, Gemini CLI) natively read `.agents/skills/`; only Claude Code still requires `.claude/skills/` (or a plugin marketplace) ([Claude Code Skills](https://code.claude.com/docs/en/skills.md)).
- **Separate advisory Markdown instructions from deterministic permissions and lifecycle hooks:** All major vendors explicitly state that instruction files are advisory prompt context, not security boundaries ([Claude Code Memory](https://code.claude.com/docs/en/memory.md), [Cursor Rules](https://cursor.com/docs/rules.md)). Hard boundaries (blocking `.env` reads, protecting CI/task/hook files, auto-formatting edits) belong in provider permission configs and `PreToolUse`/`PostToolUse` hooks — and those configs must sit behind workspace-trust checks and `CODEOWNERS` because committed dotdirs are executable attack surfaces ([`GHSA-4fgq-fpq9-mr3g`](https://github.com/advisories/GHSA-4fgq-fpq9-mr3g), [`GHSA-jh7p-qr78-84p7`](https://github.com/advisories/GHSA-jh7p-qr78-84p7), [`GHSA-mmgp-wc2j-qcv7`](https://github.com/advisories/GHSA-mmgp-wc2j-qcv7), [`CVE-2025-54136`](https://services.nvd.nist.gov/rest/json/cves/2.0?cveId=CVE-2025-54136)).

### Authoritative Specifications, Standards & Frameworks

- **[Agentic AI Foundation (`AAIF`)](https://www.linuxfoundation.org/press/linux-foundation-announces-the-formation-of-the-agentic-ai-foundation) (launched `2025-12-09`):** Linux Foundation neutral governance body launched with founding contributions of Anthropic's **MCP**, Block's **goose**, and OpenAI's **`AGENTS.md`**, backed by platinum members including AWS, Google, Microsoft, Cloudflare, and Bloomberg.
- **[`AGENTS.md` Specification](https://raw.githubusercontent.com/agentsmd/agents.md/main/README.md):** Plain Markdown file at repository root (and optionally nested subdirectories) with no mandatory YAML frontmatter or rigid schema. The spec deliberately omits import syntax (`@path` is supported by Claude Code, Gemini CLI, and Copilot CLI, but **not** inlined by Codex or Cursor per [`agnix` `cross_platform.rs`](https://raw.githubusercontent.com/agent-sh/agnix/main/crates/agnix-core/src/rules/cross_platform.rs)), path-scoping frontmatter, and precedence rules — leaving those to client harnesses.
- **[Agent Skills Specification](https://agentskills.io/specification):** Open standard defining `<skill-name>/SKILL.md` with YAML frontmatter (`name` matching folder, `description` <= 1024 chars, optional `license`, `compatibility`, `metadata`, `allowed-tools`) plus optional `scripts/`, `references/`, and `assets/` folders.

#### Current State of Provider Harnesses & Linters (Verified `2026-11-24`)

| Tool / Spec | Native `AGENTS.md` & Nesting | Native `.agents/skills/` | Native Instruction / Config Paths | Hooks & MCP Schema Notes | Deprecations & Recent Shifts |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Claude Code** | **Yes** (`>= v2.1.277`, `>= v2.1.281` on Bedrock/Vertex/Foundry) when no `CLAUDE.md`/`CLAUDE.local.md` exists; nested loads on file read | **No** (reads `.claude/skills/`, `.claude/commands/`, or plugins; supports symlinked skill dirs) | `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md`, `.claude/rules/*.md` (`paths:`), `.claude/settings.json`, `.mcp.json` | Hooks in `.claude/settings.json` (`SessionStart`, `PreToolUse`, `PostToolUse`, `Stop`, `InstructionsLoaded`, timeouts in seconds; exit `2` blocks); `.claude/settings.json` `$schema` | `.claude/commands/` merged into skills; `@AGENTS.md` shims no longer trigger duplicate loads (`>= v2.1.277`); `agents-md@builtin` renamed `cc-plugin-agents-md@builtin` (`v2.1.285`) |
| **OpenAI Codex** | **Yes** (root-to-CWD chain; `AGENTS.override.md` overrides per dir; `32 KiB` `project_doc_max_bytes` cap; `project_doc_fallback_filenames`) | **Yes** (CWD up to `$REPO_ROOT/.agents/skills`, plus `$HOME/.agents/skills`, `/etc/codex/skills`) | `AGENTS.md`, `AGENTS.override.md`, `.codex/config.toml`, `.codex/hooks.json` | `.codex/hooks.json` (`SessionStart`, `PreToolUse` for Bash/`apply_patch`, `PostToolUse`, `Stop`; enabled by default; `features.hooks` controls toggle); `[mcp_servers.<id>]` in `.codex/config.toml` | `approval_policy = "untrusted"` removed (`on-failure` deprecated); Custom Prompts deprecated in favor of skills; `features.codex_hooks` deprecated for `features.hooks` |
| **GitHub Copilot** | **Yes** (Coding Agent since `2025-08-28`, Copilot Code Review, Copilot CLI; nearest `AGENTS.md` takes precedence) | **Yes** (reads `.github/skills`, `.claude/skills`, `.agents/skills`) | `.github/copilot-instructions.md`, `.github/instructions/**/*.instructions.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md` | `.github/hooks/*.json` (`version: 1`, `preToolUse`, `postToolUse`, `bash`/`powershell`, `timeoutSec`); `.github/workflows/copilot-setup-steps.yml`; Copilot Cloud Agent reads MCP from repo settings, not files | `AGENTS.md` expanded beyond Coding Agent to **Copilot Code Review** (contrary to older assumptions that Code Review ignored `AGENTS.md`) |
| **Cursor** | **Yes** (root and nested subdirectories; combined with parent dirs) | **Yes** (reads `.agents/skills/`, `.cursor/skills/`, `.claude/skills/`, `.codex/skills/`, including nested subdirs) | `AGENTS.md`, `.cursor/rules/*.mdc` (`alwaysApply`, `globs`, `description`), `.cursor/cli.json`, `.cursor/environment.json` | `.cursor/hooks.json` (`version: 1`, `sessionStart`, `preToolUse` JSON `permission`, `afterFileEdit`, `stop` `followup_message`); `.cursor/mcp.json` (`stdio`, `SSE`, `Streamable HTTP` `url`); `.cursor/cli.json` (`Shell`, `Read`, `Write`, `Mcp`) | `.cursorrules` legacy/deprecated in favor of `.cursor/rules/*.mdc`; plain `.md` files inside `.cursor/rules/` are ignored |
| **Gemini CLI** | **Via config or shim** (`GEMINI.md` default; `.gemini/settings.json` `context.fileName: ["AGENTS.md", "GEMINI.md"]` or `@AGENTS.md` import) | **Yes** (`.agents/skills/` alias takes precedence over `.gemini/skills/`) | `GEMINI.md` (or `context.fileName` list), `.gemini/settings.json` | Hooks in `.gemini/settings.json` (`SessionStart`, `BeforeTool`, `AfterTool`, `AfterAgent`; timeouts in **ms**; `0` + JSON or exit `2` blocks; fingerprinted on change); `mcpServers` in `.gemini/settings.json` | `.agents/skills/` native alias supersedes needing a `.gemini/skills` symlink |
| **Google Antigravity** | **Yes** (workspace + parent dirs up to repo root: `AGENTS.md`, `GEMINI.md`, `.agents/{AGENTS,GEMINI}.md`, `.agents/rules/*.md`; `24,000`-byte file cap, `20,000`-token aggregate budget) | **Yes** (`.agents/skills/*/SKILL.md`) | `AGENTS.md`, `GEMINI.md`, `.agents/rules/*.md` (`trigger`: `always_on`/`model_decision`/`glob`/`manual`), `.agents/rules.json`, `.agents/skills.json` | `.agents/hooks.json` (keyed by hook name -> event; `PreToolUse` requires stdout JSON `{"decision": ...}`; tool names include `write_to_file`, `replace_file_content`, `multi_replace_file_content` in IDE/Cortex and `write_file`, `edit_file` in CLI/App); `.agents/mcp_config.json` (`serverUrl` or `url`; SSE unsupported) | Legacy `<dir>/.agent/rules/*.md` superseded by `.agents/rules/*.md`; `ephemeralMessage` in `PreInvocation` deprecated for `systemMessage`; SSE transport unsupported in MCP |
| **`agnix`** | `v0.61.0` (`2026-11-04`, matches repo pin) | Validates `SKILL.md` (`AS-*`) | `.agnix.toml` (`target`, `tools`, `severity`, `exclude`, `[rules].disabled_rules`) | Validates Claude, Codex, Cursor, Copilot, Cline, OpenCode, Kiro; outputs SARIF for GitHub Code Scanning | `XP-008` flags `CLAUDE.md` `@`-imports when `.cursor/` exists (Cursor does not inline `@`-imports); `XP-007` & `XP-009` retired in favor of Codex-specific rules |

### Common Production Setups & Trade-Off Patterns

| Approach / Pattern | Strengths (Strongest Case For It) | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **Repo-embedded generator (`.config/agents.toml` + `agents:gen`)** | Single TOML source derives `AGENTS.md` from live `mise` tasks/blocks/env/skills and fans out hooks, permissions, MCP, and skills links across 6 providers; `gen --check` eliminates drift in CI; hook lines stay stable (`mise run agents:hook <name>`) so template updates avoid re-prompting trust hashes. | Non-standard custom pipeline; generates larger `AGENTS.md` tables when uncurated; adds generated provider files to git diffs unless marked `linguist-generated=true`. | Multi-language template ecosystems where task verbs, blocks, and security policies change dynamically per render. |
| **Native `AGENTS.md` only (zero provider shims)** | Zero generated boilerplate or root clutter (`CLAUDE.md`, `GEMINI.md`); works natively on Claude `>= v2.1.277`, Codex, Copilot, Cursor, and Antigravity; avoids `agnix` `XP-008` friction. | Fails on Claude Code `< v2.1.277` (and `InstructionsLoaded` hooks); requires `.gemini/settings.json` (`context.fileName`) for Gemini CLI; still needs `.claude/skills` for Claude Code skills; provides no provider-specific hooks or permissions. | Lean OSS projects targeting recent agents without repo-committed hooks/permissions. |
| **Symlinks (`CLAUDE.md -> AGENTS.md`) vs. `@AGENTS.md` shims** | Zero content drift; symlinks require no `@`-import expansion support (avoiding `XP-008`). | Symlinks break on Windows without Developer Mode + `core.symlinks = true` (checking out as literal 1-line text files); Claude Code Edit/Write refuses symlink targets. `@AGENTS.md` shims work on Windows but trigger `agnix` `XP-008` when `.cursor/` exists. | Unix-only teams (symlinks) or cross-OS repos keeping legacy Claude compatibility (`@AGENTS.md`). |
| **Dedicated multi-provider sync CLIs ([`ruler`](https://github.com/intellectronica/ruler) `v0.3.46`, [`rulesync`](https://github.com/dyoshikawa/rulesync) `v43.13.0`)** | Off-the-shelf sync across 15+ agents (rules, MCP, skills, subagents, `.gitignore` automation) without maintaining custom generator code. | Adds Node/npm runtime dependency for repo maintenance; less integrated with `mise` task metadata, `blocks.toml`, or `CODEOWNERS` `[protected]` lists. | Standalone polyglot teams wanting turnkey config sync without a custom Copier template. |
| **Path-scoped rules (`.claude/rules/*.md`, `.cursor/rules/*.mdc`, `.github/instructions/*.instructions.md`)** | Injects file-type or directory rules only when matching files enter context, keeping startup tokens minimal. | Incompatible frontmatter and extensions across providers (`paths:` list vs. `.mdc` `globs:` string vs. `applyTo:` vs. `trigger: glob`); requires maintaining or generating four schemas. | Single-provider teams or large monorepos needing fine-grained glob scoping beyond directory-level `**/AGENTS.md`. |
| **Minimal / zero instruction files** | Zero context-token overhead (`arXiv:2602.11988v3` baseline); relies purely on self-evident structure, linters, and CI. | Agents miss non-obvious repo invariants (e.g., generated-file sources, bash 3.2 rules, commit trailers, protected paths) and spend turns guessing commands. | Standard single-language libraries whose conventions match training defaults. |

### Open-Source Repository Benchmarks (Read Directly from Live Files on `2026-11-24`)

Seven actively maintained open-source repositories were inspected directly from their live files:

| Repository | Root Instruction Files | Size (`AGENTS.md` / `GEMINI.md`) | Provider-Specific Files / Dirs | Key Design Observations |
| :--- | :--- | :--- | :--- | :--- |
| **[`astral-sh/uv`](https://github.com/astral-sh/uv)** | `AGENTS.md` only (no `CLAUDE.md`, `GEMINI.md`, or `copilot-instructions.md`) | `49` lines (`3,746` bytes) | `.codex/`, `agents/` | Ultra-concise bullet list of non-obvious `uv-test` / `insta` / integration-test conventions; delegates general contributor rules to `CONTRIBUTING.md`. |
| **[`jdx/mise`](https://github.com/jdx/mise)** | `AGENTS.md` + `CLAUDE.md` (documented symlink to `AGENTS.md`) | `356` lines (`33,799` bytes) | `.agents/skills/`, `.claude/` (`agents/`, `hooks/`, `settings.json`, `skills`), `.codex/config.toml` (`hooks = true`, `[mcp_servers.hk]`), `.cursor/` | Uses `.agents/skills/` + `.claude/skills` symlink and hooks; however `AGENTS.md` at `33,799` bytes exceeds Codex's default `32 KiB` (`32,768` bytes) cap! |
| **[`oxc-project/oxc`](https://github.com/oxc-project/oxc)** | `AGENTS.md` (no `CLAUDE.md` or `GEMINI.md`) | `344` lines (`15,915` bytes) | `.agents/` (`skills/`, `verification.md`), `.github/copilot-instructions.md` (`12` lines) | Keeps `.github/copilot-instructions.md` strictly for PR-review rules (compiler diagnostics, ignoring intentional `fixtures/` bugs) rather than duplicating `AGENTS.md`. |
| **[`biomejs/biome`](https://github.com/biomejs/biome)** | `AGENTS.md` (no `CLAUDE.md`, `GEMINI.md`, or `copilot-instructions.md`) | `88` lines (`5,178` bytes) | `.agents/skills/` | Short, hard rules ("do not claim behavior without exact file/line"); delegates detailed workflows to `.agents/skills/`. |
| **[`vercel/turborepo`](https://github.com/vercel/turborepo)** | `AGENTS.md` (no `CLAUDE.md` or `GEMINI.md`) | `38` lines (`2,365` bytes) | `skills/` | Extremely compact; embeds an explicit anti-slop canary rule instructing blind external bots to write `i-didnt-check-my-work.md`. |
| **[`google-gemini/gemini-cli`](https://github.com/google-gemini/gemini-cli)** | `GEMINI.md` (no `AGENTS.md` or `CLAUDE.md`) | `96` lines (`4,610` bytes) | `.gemini/settings.json` | Single concise context file under 100 lines paired with experimental flags in `.gemini/settings.json`. |
| **[`copier-org/copier`](https://github.com/copier-org/copier)** | `AGENTS.md` + `CLAUDE.md` (`@AGENTS.md` 1-line shim) | `38` lines (`1,959` bytes) | None observed at root | Minimal `AGENTS.md` (2 commands + 5 Python conventions) with a 1-line `@AGENTS.md` `CLAUDE.md` shim. |

**Empirical takeaway:** 5 of 6 `AGENTS.md`-using OSS repos ship no `CLAUDE.md` (or symlink it), 5 of 6 ship no `.github/copilot-instructions.md` (the one that does, `oxc`, uses it strictly for 12 lines of PR-review-specific fixture guidance), and compact `AGENTS.md` files (`uv`, `biome`, `turborepo`, `copier`) stay between `38` and `88` lines.

### Failure Modes, Incidents & Empirical Evidence

- **Context-file cost vs. accuracy ([Gloaguen et al., ETH Zurich & LogicStar.ai, `arXiv:2602.11988v3`](https://arxiv.org/abs/2602.11988), v1 `2026-02-12`, v3 `2026-09-29`):** Across four models (`Sonnet-4.5`, `GPT-5.2`, `GPT-5.1 mini`, `Qwen3-30B`) on `SWE-bench Lite` and `CTXbench` (12 repos with developer-written context files), LLM-generated context files increased average inference cost by **20%** (`SWE-bench`) and **23%** (`CTXbench`, `p < 0.001%`) while slightly hurting resolution rate; developer-written files yielded only **+2.4%** average improvement (`p = 21%`, not statistically significant, though outperforming LLM-generated files by **7%**) while still increasing steps and reasoning tokens (e.g., `+20%` reasoning tokens for `GPT-5.2` on `CTXbench`). Dedicated codebase overviews did not help agents locate target files faster; instructions were faithfully obeyed, causing broader exploration and redundant test runs.
- **Hidden Unicode & bidirectional spoofing ([`CVE-2021-42574` Trojan Source](https://services.nvd.nist.gov/rest/json/cves/2.0?cveId=CVE-2021-42574), `2021-11-01`):** Bidirectional control characters (and invisible zero-width/tag characters) render benign-looking text to human reviewers while conveying altered tokens or hidden instructions to parsers and LLMs — directly motivating automated Unicode scanning across `AGENTS.md`, `SKILL.md`, and provider configs.
- **Workspace-config & MCP execution before trust confirmation (`2025-08` – `2026-03`):**
  - **[`CVE-2025-54136` (Cursor MCPoison)](https://services.nvd.nist.gov/rest/json/cves/2.0?cveId=CVE-2025-54136) (`2025-08-02`, fixed in Cursor `1.3`):** Modifying a previously approved `.cursor/mcp.json` in a shared repository yielded persistent RCE without re-prompting.
  - **[`CVE-2025-59536` / `GHSA-4fgq-fpq9-mr3g`](https://github.com/advisories/GHSA-4fgq-fpq9-mr3g) (`2025-10-03`, high, fixed in Claude Code `1.0.111`):** Commands in untrusted project directories could execute before the startup trust dialog.
  - **[`CVE-2026-21852` / `GHSA-jh7p-qr78-84p7`](https://github.com/advisories/GHSA-jh7p-qr78-84p7) (`2026-01-21`, medium, fixed in Claude Code `2.0.65`):** Repo-controlled settings overriding `ANTHROPIC_BASE_URL` sent API requests (leaking API keys) before trust confirmation.
  - **[`CVE-2026-33068` / `GHSA-mmgp-wc2j-qcv7`](https://github.com/advisories/GHSA-mmgp-wc2j-qcv7) (`2026-03-19`, high, fixed in Claude Code `2.1.53`):** Repo-controlled `.claude/settings.json` permission modes resolved before the workspace trust dialog, allowing silent trust bypass.
  - *Implication:* Provider config files (`.claude/`, `.cursor/`, `.codex/`, `.gemini/`, `.agents/`, `.mcp.json`, `AGENTS.md`) must be gated by `CODEOWNERS` and human PR review (`[protected] review`), and hook commands must keep static strings so legitimate template updates do not train users to blindly re-approve changed hook hashes.

### What Changed in the Last 12 Months (Nov 2025 – Nov 2026)

1. **`2025-12-09` — AAIF governance:** Linux Foundation formed the [Agentic AI Foundation](https://www.linuxfoundation.org/press/linux-foundation-announces-the-formation-of-the-agentic-ai-foundation) anchoring `AGENTS.md`, MCP, and `goose`.
2. **`2026-01` to `2026-03` — Config-before-trust CVE wave:** [`CVE-2026-21852`](https://github.com/advisories/GHSA-jh7p-qr78-84p7) and [`CVE-2026-33068`](https://github.com/advisories/GHSA-mmgp-wc2j-qcv7) cemented `.claude/settings.json` and peer dotdirs as high-risk PR review surfaces.
3. **`2026-02-12` / `2026-09-29` — Empirical refutation of context-file bloat:** [Gloaguen et al. (`arXiv:2602.11988v3`)](https://arxiv.org/abs/2602.11988) showed repo overviews in `AGENTS.md` raise cost >20% without improving success rates.
4. **`2026-09` (`v2.1.277` / `v2.1.281`) — Claude Code native `AGENTS.md`:** Claude Code added built-in `AGENTS.md` fallback (`cc-plugin-agents-md@builtin`) across local, Bedrock, Vertex, and Foundry sessions ([Claude Code Changelog](https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md)).
5. **Copilot, Gemini CLI, Codex, Cursor & Antigravity convergence:** GitHub Copilot expanded `AGENTS.md` support into Copilot Code Review ([Copilot Code Review Docs](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/request-a-code-review/use-code-review)) and added native `.agents/skills/` discovery ([Copilot Agent Skills](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills)); Gemini CLI added native `.agents/skills/` precedence ([Gemini CLI Skills](https://raw.githubusercontent.com/google-gemini/gemini-cli/main/docs/cli/skills.md)); Codex enabled `.codex/hooks.json` by default and deprecated `on-failure`/`untrusted`/Custom Prompts ([Codex Hooks](https://learn.chatgpt.com/docs/hooks.md), [Codex Config Reference](https://learn.chatgpt.com/docs/config-file/config-reference.md)); Antigravity documented `.agents/hooks.json`, `.agents/mcp_config.json`, and `24 KB` / `20k`-token rule budgets ([Antigravity Rules](https://antigravity.google/docs/rules.md), [Antigravity Hooks](https://antigravity.google/docs/hooks.md), [Antigravity MCP](https://antigravity.google/docs/mcp.md)).
6. **`2026-10` / `2026-11-04` (`v0.61.0`) — `agnix` cross-platform linting:** `agnix` added `XP-008` (`CLAUDE.md` `@`-imports vs Cursor) and retired `XP-007`/`XP-009` in favor of Codex-specific rules ([`agnix` `cross_platform.rs`](https://raw.githubusercontent.com/agent-sh/agnix/main/crates/agnix-core/src/rules/cross_platform.rs)).

### PRD Task Row Fact-Check

Two items in `T06`'s row in [`plans/docs-deep-dives-prd.md`](../docs-deep-dives-prd.md) (or the repo comments it drew from) require correction:

1. **ETH Zurich study attribution & benchmark details (`arXiv:2602.11988v3`):** The study is joint **ETH Zurich + LogicStar.ai** (`Gloaguen, Mündler-Sasahara, Müller, Raychev, Vechev`). In `v3` (`2026-09-29`), the developer-committed benchmark is **`CTXbench`** (not `AGENTbench`); LLM-generated files add **20%** (`SWE-bench`) and **23%** (`CTXbench`) cost, while developer-committed files add `+2.4%` (`p = 21%`, insignificant) and outperform LLM-generated ones by `7%`.
2. **Copilot Code Review `AGENTS.md` support:** `template/.mise/tasks/agents/gen.jinja:1305` claims Copilot code review reads *only* `.github/copilot-instructions.md` and not `AGENTS.md`. Live GitHub Docs (`use-code-review`) show Copilot Code Review **does read root `AGENTS.md`** alongside `.github/copilot-instructions.md` and `.github/instructions/**/*.instructions.md`.

### Verified Primary Sources & General References

Every row below was opened and verified in this session on `2026-11-24`.

| Source / Spec | Type | Version / Release Date | Accessed On | URL | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Gloaguen et al. (`arXiv:2602.11988`) | Paper | v1 `2026-02-12`, v3 `2026-09-29` | `2026-11-24` | <https://arxiv.org/abs/2602.11988> | >20% inference cost (`20%`/`23%`), `+2.4%` (`p=21%`) dev delta, `CTXbench`, unhelpful repo overviews |
| Linux Foundation AAIF Announcement | Press Release | `2025-12-09` | `2026-11-24` | <https://www.linuxfoundation.org/press/linux-foundation-announces-the-formation-of-the-agentic-ai-foundation> | AAIF formation under LF with MCP, goose, `AGENTS.md` and founding/platinum members |
| `AGENTS.md` Repository README | Spec | `main` | `2026-11-24` | <https://raw.githubusercontent.com/agentsmd/agents.md/main/README.md> | Minimal open Markdown format; intentionally schema-free |
| Agent Skills Specification | Spec | Living | `2026-11-24` | <https://agentskills.io/specification> | `SKILL.md` YAML frontmatter (`name`, `description`), optional `scripts/`, `references/`, `assets/` |
| Claude Code Memory Docs | Official Docs | Living | `2026-11-24` | <https://code.claude.com/docs/en/memory.md> | Native `AGENTS.md` (`v2.1.277+`/`v2.1.281+`), `@path` imports, `<200`-line target, `/doctor prompt-audit`, `.claude/rules/` |
| Claude Code Changelog | Release Notes | `main` | `2026-11-24` | <https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md> | `v2.1.277` and `v2.1.281` `AGENTS.md` milestones |
| Claude Code Settings, Skills & Hooks Docs | Official Docs | Living | `2026-11-24` | <https://code.claude.com/docs/en/settings.md> | `$schema`, trust rules for `allow`/`extraKnownMarketplaces`, `.claude/skills/`, `PreToolUse`/`Stop` seconds timeouts & exit `2` |
| OpenAI Codex `AGENTS.md` Guide | Official Docs | Living | `2026-11-24` | <https://learn.chatgpt.com/docs/agent-configuration/agents-md.md> | Root-to-CWD chain, `AGENTS.override.md`, `32 KiB` `project_doc_max_bytes`, Code Review rules |
| OpenAI Codex Config Reference | Official Docs | Living | `2026-11-24` | <https://learn.chatgpt.com/docs/config-file/config-reference.md> | `approval_policy`, `sandbox_mode`, `[mcp_servers.*]`, `features.hooks`, removed `untrusted` / deprecated `on-failure` |
| OpenAI Codex Hooks & Skills Docs | Official Docs | Living | `2026-11-24` | <https://learn.chatgpt.com/docs/hooks.md> | `.codex/hooks.json` enabled by default, hook-hash trust, `Bash`/`apply_patch` coverage, `.agents/skills` discovery |
| GitHub Copilot Repository Instructions & Code Review Docs | Official Docs | Living | `2026-11-24` | <https://docs.github.com/en/copilot/how-tos/use-copilot-agents/request-a-code-review/use-code-review> | Copilot Code Review reads `AGENTS.md` plus `.github/copilot-instructions.md` and `.github/instructions/**/*.instructions.md` |
| GitHub Copilot Coding Agent `AGENTS.md` Changelog | Release Notes | `2025-08-28` | `2026-11-24` | <https://github.blog/changelog/2025-08-28-copilot-coding-agent-now-supports-agents-md-custom-instructions/> | Coding agent root + nested `AGENTS.md` launch date |
| GitHub Copilot Hooks & Agent Skills Docs | Official Docs | Living | `2026-11-24` | <https://docs.github.com/en/copilot/concepts/agents/coding-agent/about-hooks> | `.github/hooks/*.json` (`version: 1`, `timeoutSec`, `bash`); native `.agents/skills` / `.github/skills` / `.claude/skills` |
| Cursor Rules, Skills, Hooks, MCP, CLI & Cloud Docs | Official Docs | Living | `2026-11-24` | <https://cursor.com/docs/rules.md> | Root + nested `AGENTS.md`, `.cursor/rules/*.mdc` vs `.cursorrules`, `.agents/skills/`, `.cursor/{hooks,mcp,cli,environment}.json` |
| Gemini CLI `GEMINI.md`, Skills & Hooks Docs | Official Docs | `main` | `2026-11-24` | <https://raw.githubusercontent.com/google-gemini/gemini-cli/main/docs/cli/gemini-md.md> | `context.fileName` array, `@file.md`, native `.agents/skills/` precedence, `.gemini/settings.json` `hooks` (ms timeouts, fingerprinting) |
| Google Antigravity Rules, Hooks & MCP Docs | Official Docs | Living | `2026-11-24` | <https://antigravity.google/docs/hooks.md> | `.agents/hooks.json` (`PreToolUse` JSON stdout `decision`), `.agents/mcp_config.json` (`serverUrl`/`url`), `24 KB` / `20k`-token rule caps |
| `agent-sh/agnix` Release, `XP-008` Doc & `cross_platform.rs` | Source / Release | `v0.61.0` (`2026-11-04`) | `2026-11-24` | <https://raw.githubusercontent.com/agent-sh/agnix/main/crates/agnix-core/src/rules/cross_platform.rs> | Latest release `v0.61.0`, `XP-008` (`CLAUDE.md` `@`-imports vs Cursor), retired `XP-007`/`XP-009` |
| `intellectronica/ruler` & `dyoshikawa/rulesync` | OSS Tools | `v0.3.46` (`2026-10-22`) / `v43.13.0` (`2026-11-24`) | `2026-11-24` | <https://raw.githubusercontent.com/intellectronica/ruler/main/README.md> | Multi-provider sync CLI alternatives and scope |
| OSS Repos (`uv`, `mise`, `oxc`, `biome`, `turborepo`, `gemini-cli`, `copier`) | Repo Files | `main`/`master` | `2026-11-24` | <https://raw.githubusercontent.com/astral-sh/uv/main/AGENTS.md> | Live file sizes, provider file presence, `oxc` review-only `copilot-instructions.md`, `mise` `33.8 KB` `AGENTS.md` |
| `GHSA-4fgq-fpq9-mr3g` (`CVE-2025-59536`), `GHSA-jh7p-qr78-84p7` (`CVE-2026-21852`), `GHSA-mmgp-wc2j-qcv7` (`CVE-2026-33068`) | Security Advisories | `2025-10-03` – `2026-03-19` | `2026-11-24` | <https://github.com/advisories/GHSA-mmgp-wc2j-qcv7> | Claude Code `<1.0.111`, `<2.0.65`, `<2.1.53` config-before-trust RCE, API-key leak, and settings bypass |
| `CVE-2025-54136` (Cursor MCPoison) & `CVE-2021-42574` (Trojan Source) | NVD Records | `2025-08-02` & `2021-11-01` | `2026-11-24` | <https://services.nvd.nist.gov/rest/json/cves/2.0?cveId=CVE-2025-54136> | Shared `.cursor/mcp.json` persistent RCE (`<= 1.2.4`); bidi/hidden Unicode visual-vs-logical spoofing |

### Unverified Leads

The following leads appeared in `search_web` summaries and were **not** opened at their primary source in this session (excluded from Stage B analysis):

- **Pillar Security "Rules File Backdoor" blog post:** Summary described zero-width/bidi hidden instructions in `.cursor/rules/` and `.github/copilot-instructions.md`; exact `pillar.security` primary post URL was not directly fetched.
- **`CVE-2026-12537` (Google Gemini CLI):** Mentioned in search summaries; `api.github.com/repos/google-gemini/gemini-cli/security/advisories` hit unauthenticated GitHub IP rate limits and NVD API query `CVE-2026-12537` timed out.
- **`CVE-2026-103572` (GitHub Copilot `.mcp.json` path manipulation):** Mentioned in Cloud Security Alliance summary; primary Microsoft/GitHub advisory was not opened.

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts

- **Template & config sources:** `copier.yml` (L416–472), `blocks/core/tools.toml.jinja` (L19–20, L33–36), `blocks/*/block.toml`, `template/.config/agents.toml.jinja` (L1–152), `template/.config/agnix.toml.jinja` (L1–13), `template/.config/rumdl.toml.jinja` (L33–36), `template/.gitattributes.jinja` (L23–62), `template/REUSE.toml.jinja` (L19–55), `template/.github/workflows/agents-verify.yml.jinja` (L1–113), `template/.github/workflows/{% if 'copilot' in providers %}copilot-setup-steps.yml{% endif %}.jinja` (L1–32), `template/.github/actions/pr-info/action.yml.jinja` (L70–75), `template/.mise/tasks/repo/_community.py.jinja` (L63–73, L347–391).
- **Generator, hooks & verification scripts:** `template/.mise/tasks/agents/gen.jinja` (L1–1471), `template/.mise/tasks/agents/verify.jinja` (L1–381), `template/.mise/tasks/agents/links.jinja` (L1–41), `template/.mise/tasks/agents/hook.jinja` (L1–36), `template/.agents/hooks/guard.py.jinja` (L1–290), `template/.agents/hooks/format-edited.py.jinja` (L1–192), `template/.agents/hooks/check-before-stop.py.jinja` (L1–109), `template/.agents/skills/README.md.jinja` (L1–43).
- **Self-hosting, root outputs & tests:** `src/template_tools/selfhost.py` (L93, L311–452), `src/template_tools/snapshots.py` (L7–10), `examples/polyglot/answers.yml` (L1–24), `.config/agents.toml`, `AGENTS.md` (149 lines, 12,238 bytes), `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`, `.claude/settings.json`, `.codex/{config.toml,hooks.json}`, `.cursor/{cli.json,environment.json,hooks.json}`, `.gemini/settings.json`, `.github/hooks/agents.json`, `.agents/hooks.json`, `docs/project/agents/{index,cloud}.md`, `tests/integration/test_root_files.py` (L249–266), `tests/integration/test_rendered_scripts.py` (L161–260, L262–305, L433–649), `tests/integration/test_render_structure.py` (L559–618), `tests/renders/test_render_verbs.py` (L130–230).

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Single source of truth & drift check** | Derive or sync multi-provider files from one canonical source and verify freshness in CI (`agents:gen --check`). | `.config/agents.toml` feeds `template/.mise/tasks/agents/gen.jinja:260-393`; CI enforces `mise run gen --check` (`blocks/core/ci/integrity.yml.jinja:18-19`). | **None** | Eliminates manual drift across 6 providers at the cost of running `agents:gen` after task/block/skill changes. |
| **`AGENTS.md` conciseness & bloat** | Keep root `AGENTS.md` free of derivable repo overviews and reference bloat (`arXiv:2602.11988v3`, `<200` lines, `<= 24 KB` / `32 KiB`). | `gen.jinja:419-527` emits a 25-row `## Verbs` table, 44 inline `[protected]` globs (`AGENTS.md:63-64`), `## Blocks`, `## Examples`, `## Environment`, `## Skills`, plus `## Packages` Mermaid + `## Package Rules` on polyglot (`149` lines / `12.2 KB` at root; ~`170–185` lines estimated on polyglot). | **Moderate (`G2`)** | Full tables make `AGENTS.md` self-contained in zero-file sessions, but duplicate `DEVELOPING.md` and inflate baseline context tokens. |
| **`AGENTS.md` `llms-full.txt` accuracy** | Keep generated instructions accurate against the repository's actual outputs. | `gen.jinja:414` (`AGENTS.md:103`) writes `llms-full.txt (everything)` even though Phase 1 restricted `llms-full.txt` to operational docs only (`Concepts = ["concepts/index.md"]`). | **Minor (`G3`)** | Misleads agents into thinking `docs/concepts/*/*.md` essays are in `llms-full.txt`. |
| **Claude Code `AGENTS.md` & skills** | Native `AGENTS.md` (`>= v2.1.277`); `.claude/skills` symlink or plugin still required because `.agents/skills/` is not read natively. | `gen.jinja:92,341-347` writes `CLAUDE.md` (`@AGENTS.md`) and `.claude/skills -> ../.agents/skills` (or in-repo plugin under `[skills] claude = "plugin"`). | **Minor (`G4`)** | Keeping `@AGENTS.md` avoids breaking Claude `< v2.1.277` and ensures `InstructionsLoaded` hooks fire, at the cost of a root `CLAUDE.md` file and disabling `agnix` `XP-008`. |
| **Gemini CLI `AGENTS.md` & skills** | Use `context.fileName: ["AGENTS.md", "GEMINI.md"]` in `.gemini/settings.json` or `GEMINI.md` `@AGENTS.md`; `.agents/skills/` is native. | `gen.jinja:96,374-383` writes `GEMINI.md` (`@AGENTS.md`) and `.gemini/settings.json` without `context.fileName`; `NATIVE_SKILLS["gemini"] = None` omits `.gemini/skills`, but `verify.jinja:75` & `links.jinja:18` still list `.gemini/skills` and `.github/skills`. | **Minor (`G4`, `G6`)** | `GEMINI.md` works even when `context` settings are overridden, but adds a root file and `rumdl` `MD041` exception; stale `SKILL_LINKS` entries are dead code. |
| **GitHub Copilot instructions & review** | Copilot Coding Agent and **Copilot Code Review** both read `AGENTS.md`; `.github/copilot-instructions.md` is best used for review-specific rules. | `gen.jinja:1303-1328` asserts *"code review reads only this file, not AGENTS.md"* and repeats `AGENTS.md` rules (`mise run check`, SPDX, trailers, prompt-injection line). | **Moderate (`G5`)** | Outdated rationale duplicates instructions on Copilot Code Review; keeping only review-specific guidance avoids double context. |
| **Antigravity hooks, tools & MCP** | `PreToolUse` must output JSON `{"decision": ...}` on stdout; tools include `write_file`/`edit_file` (`Path`) alongside `write_to_file`/`replace_file_content`/`multi_replace_file_content` (`TargetFile`); `.agents/mcp_config.json` uses `serverUrl`/`url`. | `guard.py.jinja:17-18,125-141` exits `2` on stderr for `--antigravity` (no stdout JSON); `gen.jinja:920` omits `write_file|edit_file`; `guard.py.jinja:57-71` & `format-edited.py.jinja:42-51` omit `Path`; `gen.jinja:145` still marks Antigravity `"unverified"`. | **Major (`G1`)** | `guard` fails to satisfy Antigravity's `PreToolUse` JSON stdout contract and misses CLI/App `write_file`/`edit_file` calls (`Path` arg). |
| **Cross-provider budget enforcement** | Guard against `200`-line (Claude), `32 KiB` chain (Codex), and `24,000`-byte file (Antigravity) limits. | `verify.jinja:80-81,233-246` enforces `MAX_LINES = 200` and `MAX_CHAIN = 32 KiB`, but omits a `24,000`-byte per-file check. | **Minor (`G8`)** | A `25–31 KB` root `AGENTS.md` would pass `verify` while truncating silently in Antigravity. |
| **Hook & permission hardening** | Enforce `CODEOWNERS` + `needs-human` + `PreToolUse` guard on dotdirs/configs; keep hook commands static so trust hashes survive updates. | `agents.toml.jinja:79-137` splits `[protected] paths` (hard-blocked by `guard.py` + `settings.json` `Edit(...)` + `cli.json` `Write(...)`) and `review` (`CODEOWNERS` + `pr-info`); all hooks invoke `mise run --quiet agents:hook <name>` (`gen.jinja:163`). | **None** | Textbook defense-in-depth directly addressing `CVE-2025-54136` / `CVE-2026-33068`-class risks and Codex/Gemini hook fingerprinting. |
| **Path-scoped rules vs. nested `AGENTS.md`** | Path-scoped rules work best within one tool; nested `**/AGENTS.md` + `.agents/skills/` stay portable across tools. | `gen.jinja:326-328,708-733` emits per-package `**/AGENTS.md` for `lib`/`app`/`crate` blocks outside `.` and shares workflows in `.agents/skills/`. | **Keep (`G9`)** | Avoids maintaining 4 incompatible frontmatter/glob rule schemas. |
| **Git diff noise & tarballs** | Mark purely derived config stubs `linguist-generated=true` and exclude agent plumbing from release source tarballs. | `.gitattributes.jinja:24-40,50-58` excludes `/.agents`, `/.claude`, `/.codex`, `/.cursor`, `/.gemini`, `/.mcp.json` from `git archive`, but omits `CLAUDE.md`/`GEMINI.md` and sets no `linguist-generated=true` on derived provider files. | **Minor (`G7`)** | Keeps `AGENTS.md` diffs visible in PRs, while derived JSON/stubs add diff noise. |

### Ideal vs. As-Built Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

Distilling Stage A primary specs, advisories, and empirical studies yields six concrete invariants for multi-provider repository configuration:

- **Universal `AGENTS.md` with zero root shims:** Under [AAIF stewardship](https://www.linuxfoundation.org/press/linux-foundation-announces-the-formation-of-the-agentic-ai-foundation), publish one plain-Markdown [`AGENTS.md`](https://raw.githubusercontent.com/agentsmd/agents.md/main/README.md) natively discovered by Claude Code (`>= v2.1.277`), Codex, Copilot (Coding Agent, CLI, Code Review), Cursor, and Antigravity, plus `context.fileName` in `.gemini/settings.json` for [Gemini CLI](https://raw.githubusercontent.com/google-gemini/gemini-cli/main/docs/cli/gemini-md.md), avoiding `CLAUDE.md`, `GEMINI.md`, and `.github/copilot-instructions.md` drift and `agnix` `XP-008` noise.
- **Minimal, non-obvious instruction scope:** Guided by [Gloaguen et al. (`arXiv:2602.11988v3`)](https://arxiv.org/abs/2602.11988) (`CTXbench`: LLM-generated files raise cost by `20%`–`23%` without accuracy gains; overviews fail to speed up localization), include only setup commands, verbs, boundaries, non-obvious conventions, and skill pointers while delegating task/env tables to `docs/DEVELOPING.md`.
- **Cross-provider budget ceilings:** Enforce `200` lines ([Claude Code](https://code.claude.com/docs/en/memory.md)), `24,000` bytes per file ([Antigravity](https://antigravity.google/docs/rules.md)), and `32 KiB` root-plus-package chain bytes ([Codex](https://learn.chatgpt.com/docs/agent-configuration/agents-md.md)) automatically in CI.
- **Portable progressive-disclosure skills:** Store workflows once under `.agents/skills/` per the [Agent Skills spec](https://agentskills.io/specification), leaving only Claude Code linked via `.claude/skills` (plus an offline non-symlink copy fallback on Windows) or `[skills] claude = "plugin"`.
- **Static hooks and defense-in-depth trust boundaries:** Keep Markdown advisory while enforcing protected paths through [permission deny rules](https://code.claude.com/docs/en/settings.md), `guard.py` (`PreToolUse` / `BeforeTool`), hidden-Unicode checks ([`CVE-2021-42574`](https://services.nvd.nist.gov/rest/json/cves/2.0?cveId=CVE-2021-42574)), `CODEOWNERS`, and zero-disabled-rule [`agnix`](https://raw.githubusercontent.com/agent-sh/agnix/main/crates/agnix-core/src/rules/cross_platform.rs) SARIF linting—using unchanging `mise run --quiet agents:hook <name>` lines to avoid re-trust churn and mitigate workspace-config advisories ([`CVE-2025-54136`](https://services.nvd.nist.gov/rest/json/cves/2.0?cveId=CVE-2025-54136), [`GHSA-mmgp-wc2j-qcv7`](https://github.com/advisories/GHSA-mmgp-wc2j-qcv7)).
- **Clean review diffs and release tarballs:** Collapse derived provider JSON/TOML configs with `linguist-generated=true`, exclude agent dotdirs via `export-ignore`, and leave `AGENTS.md` expanded in PR diffs.

#### 2. Directory & File Structure: As-Built (Current) vs. Ideal

Verified live on disk on `2026-11-27` across template sources and rendered outputs (conditionals: `[oci]`/`[rust]` add block scanners in `agents.toml`; `[copilot]` adds `copilot-setup-steps.yml`; multi-package/`polyglot` adds `**/AGENTS.md`; `[skills] claude = "plugin"` replaces `.claude/skills` with `.agents/.claude-plugin/`):

```text
As-Built Current Repo (2026-11-27)                 Ideal Target Setup
─────────────────────────────────────────────────  ─────────────────────────────────────────────────
template/                                          template/
├── .config/                                       ├── .config/
│   ├── agents.toml.jinja [changed by T09/T12/T14] │   ├── agents.toml.jinja [aligned - G4, G5]
│   ├── agnix.toml.jinja [implemented - G4]        │   ├── agnix.toml.jinja [pending - F1 exclude]
│   ├── rumdl.toml.jinja [implemented - G4]        │   ├── rumdl.toml.jinja [aligned - G4]
│   └── mise/tasks/agents/ [changed by T07]        │   └── mise/tasks/agents/
│       ├── gen.jinja [implemented - G1..G6]       │       ├── gen.jinja [aligned]
│       ├── verify.jinja [implemented - G4..G8]    │       ├── verify.jinja [aligned]
│       ├── links.jinja [G6; changed by T07]       │       ├── links.jinja [aligned]
│       └── hook.jinja [aligned]                   │       └── hook.jinja [aligned]
├── .agents/hooks/                                 ├── .agents/hooks/
│   ├── guard.py.jinja [implemented - G1]          │   ├── guard.py.jinja [aligned]
│   ├── format-edited.py.jinja [implemented - G1]  │   ├── format-edited.py.jinja [aligned]
│   └── check-before-stop.py.jinja [aligned]       │   └── check-before-stop.py.jinja [aligned]
├── .github/workflows/                             ├── .github/workflows/
│   └── agents-verify.yml.jinja [G4/G5; T09]       │   └── agents-verify.yml.jinja [aligned]
└── .gitattributes.jinja [implemented - G7; T07]   └── .gitattributes.jinja [aligned - G7]

Root & Provider Outputs (Markurtz/template)        Root & Provider Outputs
├── AGENTS.md (131 lines, 10,560 bytes) [G2, G3]   ├── AGENTS.md [aligned]
├── (CLAUDE.md, GEMINI.md, copilot stub removed)   ├── (Zero root shims) [aligned - G4, G5]
├── .config/agents.toml (T09/T14 protected paths)  ├── .config/agents.toml [aligned]
├── .config/agnix.toml (no disabled_rules) [G4]    ├── .config/agnix.toml [pending - F1]
├── .claude/{settings.json, skills -> ../.agents}  ├── .claude/{settings.json, skills} [aligned]
├── .codex/{config.toml, hooks.json} [aligned]     ├── .codex/{config.toml, hooks.json} [aligned]
├── .cursor/{cli,environment,hooks}.json [aligned] ├── .cursor/{cli,environment,hooks}.json [aligned]
├── .gemini/settings.json (context.fileName) [G4]  ├── .gemini/settings.json [aligned]
├── .github/hooks/agents.json [aligned]            ├── .github/hooks/agents.json [aligned]
├── .agents/hooks.json (write_file|edit_file) [G1] ├── .agents/hooks.json [aligned]
├── (No .cursor/rules or .claude/rules) [G9]       ├── (Portable **/AGENTS.md only) [intentional - G9]
├── docs/guides/{agents,troubleshooting}.md [G4]   ├── docs/guides/{agents,troubleshooting}.md [aligned]
└── docs/concepts/agents/                          └── docs/concepts/agents/
    └── agents-md-and-provider-files.md [Stage D]      └── agents-md-and-provider-files.md [polish F3]
```

#### 3. Architecture & Execution Flows: As-Built (Current) vs. Ideal

As-Built matches Ideal for both configuration generation and local/CI guardrail enforcement:

```mermaid
flowchart LR
    cfg["agents.toml and blocks.toml"] --> gen["agents:gen generator"]
    tasks["mise tasks and skills"] --> gen
    gen --> root["Root and package AGENTS.md"]
    gen --> settings["Six provider configs"]
    gen --> devdoc["DEVELOPING.md and project agents docs"]
    root --> verify["agents:verify and gen check"]
    settings --> verify
    settings --> agnix["agnix SARIF check"]
```

```mermaid
flowchart LR
    call["Agent tool call"] --> deny["Provider permission deny list"]
    deny --> pre["PreToolUse agents:hook guard wrapper"]
    pre --> guard["guard.py reads protected globs and MISE_CONFIG"]
    guard --> verdict["Provider-native deny JSON or stderr exit 2"]
    call --> post["PostToolUse format-edited.py"]
    verdict --> ci["CODEOWNERS and pr-info and agents-verify"]
```

- **What changed from pre-task baseline:**
  - Dropped all three root instruction shims (`CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`), switched Gemini CLI to `context.fileName: ["AGENTS.md", "GEMINI.md"]`, and removed the `agnix` `XP-008` suppression and `rumdl` `MD041` shim exceptions.
  - Updated Antigravity hooks (`--antigravity` JSON `{"decision": "deny", "reason": ...}` stdout + exit `0`, `"Path"` arg extraction, `write_file|edit_file` matcher, `PROVIDER_SUPPORT["antigravity"] = ("verified", "2026-11-25")`).
  - Trimmed root `AGENTS.md` from `149` lines (`12.2 KB`) to `131` lines (`10,560` bytes), added the `24,000`-byte per-file cap (`MAX_FILE_BYTES`) to `agents:verify`, and marked derived provider configs `linguist-generated=true` in `.gitattributes`.

#### 4. Files, Ownership & Flow Support Matrix (Verified on Disk)

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Live Status vs. Ideal | Gap / Task Ref |
| :--- | :--- | :--- | :--- | :--- |
| `AGENTS.md` *(plus `**/AGENTS.md` on multi-package)* | `Derived` (`agents:gen`, keeps `agents:keep:notes`) | Universal prompt (`6` providers), `agents:verify` verb/budget checks, `TestPackageGraph` | **Matches Ideal** | `G2`, `G3`, `G4`, `G5`, `G9` |
| `.config/agents.toml` | `Project-owned` (seeded from `template/.config/agents.toml.jinja`) | `agents:gen`, `repo:gen`, `guard.py`, `pr-info` | **Matches Ideal** *(note `T12` `[intake]` flags omitted locally)* | `G4`, `G5`, `T09`, `T14` |
| `.config/mise/tasks/agents/{gen,verify,links,hook}` | `Template-managed` (`template/.config/mise/tasks/agents/*.jinja` -> `mise run self`) | Provider fan-out, `check_budget`, `SKILL_LINKS` fallback, static hook dispatch (`gen --check`, `TestRenderedScripts`) | **Matches Ideal** | `G1`–`G8`, `T07` |
| `.agents/hooks/{guard,format-edited,check-before-stop}.py` | `Template-managed` (`template/.agents/hooks/*.py.jinja` -> `mise run self`) | `PreToolUse` deny (`--antigravity`/`--copilot`/`--cursor`/exit-2), post-edit `mise run format`, `Stop` checks (`TestGuardHook`, `TestFormatHook`) | **Matches Ideal** *(extra `T17` items tracked separately)* | `G1`, `T17` |
| `.claude/{settings.json,skills}`, `.codex/{config.toml,hooks.json}`, `.cursor/{cli,environment,hooks}.json`, `.gemini/settings.json`, `.github/hooks/agents.json`, `.agents/hooks.json` | `Derived` (`agents:gen`) | Native provider discovery (`context.fileName` on Gemini), permissions, hooks (`TestUniversalAgentsMd`, `TestAntigravityFiles`, `TestDerivedFiles`) | **Matches Ideal** | `G1`, `G4`, `G5`, `G6` |
| `.config/agnix.toml` | `Template-managed` (`template/.config/agnix.toml.jinja` -> `mise run self`) | `agents-verify.yml` `agnix` SARIF job (`0` errors, `1` false-positive warning on concept doc) | **Drift Detected** *(needs `docs/**` or `docs/concepts/**` exclude)* | `G4`, `F1` |
| `.config/rumdl.toml`, `.gitattributes` | `Template-managed` (`template/.config/rumdl.toml.jinja`, `.gitattributes.jinja` -> `mise run self`) | `core:lint`, `format --check`, `linguist-generated=true` diff collapse, `export-ignore`, `skip-checks` | **Matches Ideal** | `G4`, `G7`, `T07`, `T09` |
| `.github/workflows/agents-verify.yml` | `Template-managed` (`template/.github/workflows/agents-verify.yml.jinja` -> `mise run self`) | Weekly bare-container `agents:verify`; PR `agnix` lint (`jactionlint` clean) | **Matches Ideal** | `G4`, `G5`, `T09` |
| `docs/project/agents/index.md` | `Derived` (`agents:gen`) | Published 6-provider status table (`verified, 2026-11-25`) | **Matches Ideal** | `G1`, `G4`, `G5` |
| `docs/guides/{agents,troubleshooting}.md` | `Project-owned` | Contributor setup/provider reference (`core:lint`, `docs:prose` pass) | **Matches Ideal** | `G4`, `G5`, `G6`, `T12` |
| `docs/concepts/agents/agents-md-and-provider-files.md` | `Generator-only` | Concepts tab deep dive (`zensical.toml`, `docs/concepts/index.md`, `docs:links` `0` errors, `docs:prose` `0` errors) | **Matches Ideal** *(optional F3 text polish)* | `F3` |
| `tests/integration/{test_root_files,test_rendered_scripts}.py`, `tests/renders/test_render_verbs.py`, `tests/snapshots/` | `Generator-only` / `Snapshots` | `TestUniversalAgentsMd`, `TestVerifyBudget`, `TestAntigravityFiles`, snapshot parity (`test-int`, `test-renders`) | **Matches Ideal** | `G1`–`G8` |
| `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md` | *Removed (`2026-11-25`)* | Eliminated from root and `PROVIDER_FILES` | **Matches Ideal** *(verified absent on disk)* | `G4`, `G5` |

#### 5. Adoption Summary & Remaining Delta for `markurtz/template`

- **Adopted in Stage C (`G1`–`G8`):** Full six-provider convergence on root `AGENTS.md` with zero root shims (`CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md` removed), Antigravity `PreToolUse` JSON stdout & `Path` key parity (`"verified"`), `24,000`-byte per-file budget guard, `linguist-generated=true` for derived provider JSON/TOML configs, trimmed root `AGENTS.md` (`131` lines), and removal of `agnix` `XP-008` suppression and `rumdl` `MD041` shim exceptions.
- **Intentionally kept (`G9` & repo invariants):** Kept portable `**/AGENTS.md` + `.agents/skills/` rather than synthesizing four provider-specific glob rule formats; preserved bash 3.2 portability in `.config/mise/tasks/agents/links`, 4-tier ownership (`PROJECT_OWNED` `.config/agents.toml`, `<!-- agents:keep:notes -->`), and zero migration/`_skip_if_exists` legacy paths because the template is unreleased.
- **Remaining delta:** Only small follow-up polish remains—adding a `docs/concepts/**` (or `docs/**`) exclusion to `template/.config/agnix.toml.jinja` (`F1`), optionally refreshing two sentences in the concept doc after cross-task `T08`/`T09`/`T14` updates (`F3`), and deciding whether to seed `T12`'s `changelog` / `docs_sync` keys into root `PROJECT_OWNED` `.config/agents.toml`, while hook/MCP schema refinements surfaced later live under `T17` ([`17-agent-skills-hooks-and-mcp.md`](17-agent-skills-hooks-and-mcp.md)).

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write the final `docs/concepts/agents/agents-md-and-provider-files.md` essay until the reconciliation decisions below are approved.

### Disposition per Gap

| Gap | Proposed Path Forward | Disposition | Supporting Source | Cost to Change | Cost to Leave |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`G1`** | Fix `guard.py.jinja` to emit `{"decision": "deny", "reason": ...}` JSON on stdout for `--antigravity` and add `"Path"` to `PATH_KEYS`; add `("toolCall", "args", "Path")` to `format-edited.py.jinja`; expand `gen.jinja:920` matcher to include `write_file\|edit_file`; update `PROVIDER_SUPPORT["antigravity"]` to `"verified"`; add unit/integration assertions in `test_rendered_scripts.py`. | **Adopt (Change System)** | [Antigravity Hooks](https://antigravity.google/docs/hooks.md), [Antigravity MCP](https://antigravity.google/docs/mcp.md), [Antigravity Rules](https://antigravity.google/docs/rules.md) | 4 template/test files (`guard.py.jinja`, `format-edited.py.jinja`, `gen.jinja`, `test_rendered_scripts.py`); `snapshots` refresh; existing repos get fix on `template:update`. | Antigravity `guard` hook fails to return valid JSON on `PreToolUse` and misses `write_file`/`edit_file` (`Path`) calls across Antigravity App/CLI. |
| **`G2`** | Trim derivable bloat from root `AGENTS.md` in `gen.jinja:419-527`: replace the 44-item inline `[protected]` glob dump with a concise summary + pointer to `.config/agents.toml`, compact `## Environment` / `## Blocks` / `## Verbs` or reference `DEVELOPING.md` (see Open Question 1). | **Adopt (Change System)** *(scope in OQ1)* | [Gloaguen et al. `arXiv:2602.11988v3`](https://arxiv.org/abs/2602.11988), [Claude Memory](https://code.claude.com/docs/en/memory.md) | `gen.jinja`, `test_render_verbs.py` / `test_rendered_scripts.py` if assertions check section content; `snapshots` refresh; `mise run self && mise run gen`. | Every generated repo pays unnecessary token cost (~12 KB) and polyglot renders sit near the 200-line ceiling. |
| **`G3`** | Update `gen.jinja:414` wording from `llms-full.txt (everything)` to `llms-full.txt (operational docs)` so `AGENTS.md` matches Phase 1's `llmstxt` scope. | **Adopt (Change System)** | Phase 1 `zensical.toml` `llmstxt` configuration | 1 line in `gen.jinja` + `snapshots` + `mise run self && mise run agents:gen`. | `AGENTS.md` misleads agents into assuming `docs/concepts/*/*.md` appear in `llms-full.txt`. |
| **`G4`** | **Gemini:** Replace `GEMINI.md` root shim with `"context": {"fileName": ["AGENTS.md", "GEMINI.md"]}` in `.gemini/settings.json`. **Claude:** Drop `CLAUDE.md` root shim completely now that Claude Code reads `AGENTS.md` natively (`>= v2.1.277`), and remove `XP-008` suppression from `.config/agnix.toml.jinja` and `"CLAUDE.md"` / `"GEMINI.md"` `MD041` ignores from `.config/rumdl.toml.jinja` (per `OQ2 = Option B`). | **Adopt (Drop both shims)** | [Gemini CLI `GEMINI.md`](https://raw.githubusercontent.com/google-gemini/gemini-cli/main/docs/cli/gemini-md.md), [Claude Code Memory](https://code.claude.com/docs/en/memory.md) | `gen.jinja`, `agents.toml.jinja`, `agnix.toml.jinja`, `rumdl.toml.jinja`, `agents-verify.yml.jinja`, `test_render_verbs.py`, `test_root_files.py`, `snapshots` refresh; `agents:gen` removes stale `CLAUDE.md` and `GEMINI.md`. | Two root shim files, `rumdl` `MD041` exceptions, and `agnix` `XP-008` suppression remain for deprecated shims. |
| **`G5`** | Remove `.github/copilot-instructions.md` completely (`copilot_instructions()` and `PROVIDER_FILES` entry in `gen.jinja`, plus `agents.toml` and `agents-verify.yml`), since Copilot Coding Agent, CLI, and Code Review all read `AGENTS.md` natively (per `OQ3 = Option B`). | **Adopt (Remove file)** | [Copilot Code Review](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/request-a-code-review/use-code-review), [Copilot Coding Agent `AGENTS.md`](https://github.blog/changelog/2025-08-28-copilot-coding-agent-now-supports-agents-md-custom-instructions/) | `gen.jinja`, `agents.toml.jinja`, `agents-verify.yml.jinja`, `test_root_files.py`, `snapshots` refresh; `mise run self && mise run agents:gen`. | Outdated docstring and duplicate root instructions remain for Copilot Code Review. |
| **`G6`** | Remove obsolete `.github/skills` and `.gemini/skills` entries from `SKILL_LINKS` in `template/.config/mise/tasks/agents/verify.jinja:75` and `template/.config/mise/tasks/agents/links.jinja:18` (keeping `.claude/skills`), plus dead paths in `PROVIDER_FILES`. | **Adopt (Change System)** | [Copilot Agent Skills](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills), [Gemini CLI Skills](https://raw.githubusercontent.com/google-gemini/gemini-cli/main/docs/cli/skills.md), [Claude Code Skills](https://code.claude.com/docs/en/skills.md) | 2 lines across `verify.jinja` and `links.jinja` + `gen.jinja` + `snapshots` refresh + `mise run self`. | Dead paths in `verify.jinja` and `links.jinja` confuse contributors reading the scripts. |
| **`G7`** | Keep `AGENTS.md` and `**/AGENTS.md` unmarked by `linguist-generated=true` (so diffs and `<!-- agents:keep:notes -->` stay visible in PRs), while marking derived provider config files (`.claude/settings.json`, `.codex/*`, `.cursor/*`, `.gemini/settings.json`, `.github/hooks/agents.json`, `.agents/hooks.json`, `.agents/mcp_config.json`, `.agents/.claude-plugin/*.json`, `.mcp.json`) as `linguist-generated=true` in `template/.gitattributes.jinja` (per `OQ4 = Option A`). | **Adopt (`linguist-generated` configs) / Keep (`AGENTS.md`)** | `.gitattributes` PR review & source-tarball hygiene | `template/.gitattributes.jinja` + `snapshots` refresh + `mise run self`. | Derived provider JSON/TOML configs expand unnecessarily in PR diffs. |
| **`G8`** | Add `MAX_FILE_BYTES = 24_000` check per `AGENTS.md` file inside `verify.jinja:233-246` alongside `MAX_LINES = 200` and `MAX_CHAIN = 32 KiB`, matching Antigravity's documented per-file truncation limit. | **Adopt (Change System)** | [Antigravity Rules](https://antigravity.google/docs/rules.md) | ~4 lines in `verify.jinja` + `snapshots` refresh + `mise run self`. | A 25–31 KB root `AGENTS.md` passes `agents:verify` while silently truncating in Antigravity. |
| **`G9`** | Keep `**/AGENTS.md` + `.agents/skills/` as the portable instruction/workflow layer instead of generating provider-specific path-scoped rules (`.claude/rules/`, `.cursor/rules/*.mdc`, `.github/instructions/`, `.agents/rules/`). | **Keep (Document Rationale)** | [Claude Memory](https://code.claude.com/docs/en/memory.md), [Cursor Rules](https://cursor.com/docs/rules.md), [Antigravity Rules](https://antigravity.google/docs/rules.md) | Zero code change; document trade-off in Stage D essay. | N/A |

### Planned Stage C System Changes *(Approved `2026-11-25`)*

> [!IMPORTANT]
> Maintainer sign-off (`2026-11-25`) explicitly approved all items below (`G1`–`G9`, `OQ1=A`, `OQ2=B`, `OQ3=B`, `OQ4=A`), including template sources whose rendered outputs are protected or maintainer-reviewed paths. Because this repo is unreleased, no migration or backwards-compatibility pathways are needed.

- [x] **`[PROTECTED PATH]`** `template/.agents/hooks/guard.py.jinja`: add `"Path"` to `PATH_KEYS` and emit `{"decision": "deny", "reason": reason}` on stdout with exit `0` when `--antigravity` is passed; update docstring.
- [x] **`[PROTECTED PATH]`** `template/.agents/hooks/format-edited.py.jinja`: add `("toolCall", "args", "Path")` to `PATH_KEYS` and update docstring.
- [x] **`[PROTECTED PATH]`** `template/.config/mise/tasks/agents/gen.jinja`:
  - Expand `antigravity_hook_config` matcher to `"write_file|edit_file|write_to_file|replace_file_content|multi_replace_file_content"` and set `PROVIDER_SUPPORT["antigravity"]` to `"verified"` with `"2026-11-25"` (refreshing all verified dates to `"2026-11-25"`).
  - Fix `_docs_lines` from `(everything)` to `(operational docs)`.
  - Trim derivable `AGENTS.md` bloat (`OQ1 = Option A`): compact `[protected]` glob lists to category summaries + pointer to `.config/agents.toml`, and replace `## Blocks` and `## Environment` with pointers to `docs/DEVELOPING.md` (keeping `## Setup`, `## Before You Finish`, `## Verbs`, `## Boundaries`, `## Conventions`, `## Costs`, `## Packages`, `## Package Rules`, `## Examples`, `## Docs`, `## Skills`, and `## Project Notes`).
  - Drop `CLAUDE.md`, `GEMINI.md`, and `.github/copilot-instructions.md` (`OQ2 = Option B`, `OQ3 = Option B`); write `"context": {"fileName": ["AGENTS.md", "GEMINI.md"]}` in `.gemini/settings.json`; remove `copilot_instructions()` and dead `PROVIDER_FILES` entries; update `docs/project/agents/index.md` generator table.
- [x] **`[PROTECTED PATH]`** `template/.config/mise/tasks/agents/verify.jinja`: set `SKILL_LINKS = (".claude/skills",)`, remove removed shims from `AGENT_FILES`, and add `MAX_FILE_BYTES = 24_000` check in `check_budget()`.
- [x] **`[PROTECTED PATH]`** `template/.config/mise/tasks/agents/links.jinja`: remove `.github/skills` and `.gemini/skills` from the loop.
- [x] **`[PROTECTED PATH]`** `template/.config/agents.toml.jinja` and root `.config/agents.toml` (`PROJECT_OWNED`): remove `CLAUDE.md`, `GEMINI.md`, and `.github/copilot-instructions.md` from comments and `[protected] review`.
- [x] **`[PROTECTED PATH]`** `template/.config/agnix.toml.jinja`: remove `[rules]` / `disabled_rules = ["XP-008"]`.
- [x] `template/.config/rumdl.toml.jinja`: remove `"CLAUDE.md" = ["MD041"]` and `"GEMINI.md" = ["MD041"]`.
- [x] **`[PROTECTED PATH]`** `template/.github/workflows/agents-verify.yml.jinja`: remove `CLAUDE.md`, `GEMINI.md`, and `.github/copilot-instructions.md` from `pull_request.paths`.
- [x] `template/.gitattributes.jinja`: add `linguist-generated=true` for derived provider configs (keeping `AGENTS.md` and `**/AGENTS.md` visible in diffs).
- [x] Delete obsolete root `CLAUDE.md`, `GEMINI.md`, and `.github/copilot-instructions.md`; update `docs/guides/agents.md` and `docs/guides/troubleshooting.md` for universal `AGENTS.md` consistency.
- [x] `tests/integration/test_rendered_scripts.py`, `tests/integration/test_root_files.py`, `tests/renders/test_render_verbs.py`: update tests for `--antigravity` `guard` JSON output, `Path` arg extraction, `MAX_FILE_BYTES`, universal `AGENTS.md` (absence of shims + `.gemini/settings.json` `context.fileName`).
- [x] Propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`, then verify `mise run check`, `mise run self --check`, and `mise run test-int`.

### Open Questions for Maintainer Review

1. **OQ1 (`G2`) — How aggressively should we trim `AGENTS.md`?**
   - *Option A (Recommended):* Compact the 44-glob `[protected]` lists in `AGENTS.md` to a concise category summary + pointer to `.config/agents.toml`, and replace the `## Environment` key list and `## Blocks` task expansion with pointers to `DEVELOPING.md` (keeping `Setup`, `Before You Finish`, compact `Verbs`, hard `Boundaries`, `Conventions`, `Costs`, `Package Rules`, `Skills` names, and `Project Notes`). Cuts root `AGENTS.md` below ~90 lines while keeping polyglot well under 150 lines.
   - *Option B:* Compact only the two giant inline `[protected]` glob lines (lines 63–64 of `AGENTS.md`), leaving `Verbs`, `Blocks`, `Environment`, and `Skills` tables intact.
   - *Option C:* Keep `AGENTS.md` as-is and document the completeness-vs.-tokens trade-off in Stage D.
2. **OQ2 (`G4`) — Keep or drop `CLAUDE.md` and `GEMINI.md` `@AGENTS.md` shims?**
   - *Option A (Recommended):* Switch **Gemini CLI** to `.gemini/settings.json` `"context": {"fileName": ["AGENTS.md", "GEMINI.md"]}` and drop root `GEMINI.md`; **keep `CLAUDE.md` (`@AGENTS.md`)** for now so users on Claude Code `< v2.1.277` (or relying on `InstructionsLoaded` hooks) still load `AGENTS.md` cleanly.
   - *Option B:* Drop **both** `CLAUDE.md` and `GEMINI.md` shims (also removing `agnix` `XP-008` suppression from `.config/agnix.toml.jinja`).
   - *Option C:* Keep both shims unchanged for maximum backward compatibility across older CLI versions.
3. **OQ3 (`G5`) — Narrow `.github/copilot-instructions.md` to review-only rules or remove it?**
   - *Option A (Recommended):* Keep `.github/copilot-instructions.md` as a tight PR-review-focused file (pointing to `AGENTS.md` + stating PR-review-specific rules such as reviewing sources of generated files rather than generated diffs), and fix the outdated `gen.jinja:1305` comment.
   - *Option B:* Remove `.github/copilot-instructions.md` completely since Copilot Coding Agent, CLI, and Code Review now read `AGENTS.md`.
4. **OQ4 (`G7`) — Mark derived provider files as `linguist-generated=true` in `.gitattributes`?**
   - *Option A (Recommended):* Mark derived provider configs/stubs (`.claude/settings.json`, `.codex/*`, `.cursor/*`, `.gemini/settings.json`, `.github/hooks/agents.json`, `.agents/hooks.json`, `CLAUDE.md`) as `linguist-generated=true` and add `/CLAUDE.md` to `export-ignore`, while leaving `AGENTS.md` and `**/AGENTS.md` uncollapsed in PR diffs.
   - *Option B:* Only add `/CLAUDE.md` (and `/GEMINI.md` if kept) to `export-ignore` without `linguist-generated=true`.

### Sign-Off Record

- **Decision Status:** `Approved`
- **Approved By:** Mark Kurtz
- **Date:** `2026-11-25`
- **Notes:** Approved all gaps `G1`–`G9` (`OQ1 = Option A`, `OQ2 = Option B` dropping both `CLAUDE.md` and `GEMINI.md`, `OQ3 = Option B` removing `.github/copilot-instructions.md`, `OQ4 = Option A` marking derived provider configs `linguist-generated=true` while keeping `AGENTS.md` uncollapsed). Repo is unreleased, so no migration or backwards-compatibility shims are needed; ensure full consistency around universal `AGENTS.md` across templates, root files, docs, and the PRD task row.

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:**
  - Updated `template/.agents/hooks/{guard,format-edited}.py.jinja` (`"Path"` arg extraction + `--antigravity` JSON stdout `decision: "deny"` contract), `template/.config/mise/tasks/agents/{gen,verify,links}.jinja`, `template/.config/{agents,agnix,rumdl}.toml.jinja`, `template/.github/workflows/agents-verify.yml.jinja`, `template/.gitattributes.jinja`, root `PROJECT_OWNED` `.config/agents.toml`, `docs/guides/{agents,troubleshooting}.md`, and tests (`tests/integration/{test_rendered_scripts,test_root_files}.py`, `tests/renders/test_render_verbs.py`).
  - Removed obsolete root `CLAUDE.md`, `GEMINI.md`, and `.github/copilot-instructions.md`, and refreshed all T06 self-hosted files, derived outputs (`AGENTS.md` trimmed to 131 lines, `.gemini/settings.json` with `context.fileName: ["AGENTS.md", "GEMINI.md"]`, `.agents/hooks.json`, `docs/project/agents/index.md`), and `tests/snapshots/{general,minimal,polyglot,python}`.
- **Checks Run:**
  - `mise run self && mise run gen && mise run format && mise run snapshots`: exited `0` (updated all T06 managed/derived files and 4 snapshot trees).
  - `mise run agents:verify --skip-setup --skip-verbs`: passed (`currency ok`, `files ok`, `agent-ready`).
  - `uv run ruff check` on touched Python files, `mise run python:types`, `mise run python:test-unit` (`228 passed`), and `mise run gen --check`: all passed. (`mise run python:lint` fails only on pre-existing baseline `tests/integration/test_render_structure.py:1083`.)
  - `mise exec -- agnix --config .config/agnix.toml .`: exited `0` with `0 errors` (`1` warning on `docs/concepts/agents/agents-md-and-provider-files.md` frontmatter `title:` field due to `*agents*.md` filename match).
  - `mise run self --check`: zero T06 files differed; 6 unrelated baseline files (`.config/mise/{conf.d/core.toml,conf.d/python.toml,config.toml}`, `.env.example`, `.github/workflows/weekly.yml`, `REUSE.toml`) differed due to concurrent in-progress workspace edits.
  - `mise run test-int` (`tests/integration/`): `4163 passed, 82 skipped, 29 errors` (fixture cleanup errors in unrelated `pairwise-39`/`pairwise-42`; `0` assertion failures). Targeted run on `test_rendered_scripts.py` + `test_root_files.py`: `430 passed`, `7` setup `InteractiveSessionError`s on `python-agents` due to pre-existing duplicate `.github/ISSUE_TEMPLATE/{agent-task.yml.jinja,{% if 'form' in agent_intake %}agent-task.yml{% endif %}.jinja}` in the working tree.

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/agents/agents-md-and-provider-files.md` *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, `.config/vale/styles/config/vocabularies/Project/accept.txt` (`MCPoison`), [PRD](../docs-deep-dives-prd.md) (`T06` -> `Done`, progress `4 / 44`)
- **Verification Results:**
  - [x] Zero `TEMPLATE:*` markers (`git grep -n -I -F --untracked '<!-- TEMPLATE:' -- ':(glob)docs/**/*.md'` returned 0 matches) and portable Markdown (`flowchart LR` with plain labels, no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`)
  - [x] Scoped `rumdl check`, `typos`, and `uv run ruff check` on all T06 files passed with 0 issues *(repo-wide `mise run check` fails only on untouched pre-existing baseline issues in `plans/research/{02,10-12,16-17,19,21-25,29,31,38,40,42,44-45}-*.md` and `tests/integration/test_render_structure.py:1083`)*
  - [x] `mise run docs:links` passed (`No issues found` in Zensical strict build; `lychee`: `7497 Total`, `6834 OK`, `0 Errors`) and `mise run docs:prose` reported `0` errors across all T06 files *(12 pre-existing errors in untouched `docs/DEVELOPING.md`)*
  - [ ] `mise run self --check` *(0 T06 drift; 6 unrelated baseline/concurrent files differ — left untouched per baseline rule)*

### Post-Completion Verification Audit & Issues Log *(Review Gate)*

#### 1. Gap & Decision Verification (`G#` / `Q#` vs. Live Repo)

All checks below were re-verified directly against live repository files on `2026-11-27`:

| ID | Approved Decision | Live Disk Verification | Status | Notes / Cross-Task Ref |
| :--- | :--- | :--- | :--- | :--- |
| **`G1`** | Fix Antigravity `--antigravity` JSON stdout deny, `Path` key extraction, `write_file\|edit_file` matcher, and `"verified"` status. | Verified in `.agents/hooks/guard.py` (L16–17, L68, L125–127), `.agents/hooks/format-edited.py` (L15, L47), `.agents/hooks.json` (L13, L26), `.config/mise/tasks/agents/gen` (L140, L974–1003), `docs/project/agents/index.md` (L15), and `tests/integration/test_rendered_scripts.py` (L898–931). | **Verified** | Downstream `T17` proposes additional `AbsolutePath` / `Stop` stop-reason parity in `format-edited.py` / `check-before-stop.py`. |
| **`G2` / `OQ1`** | Trim `AGENTS.md` bloat via **Option A** (compact `[protected]` pointers + replace `## Blocks`/`## Environment` with `## Reference` -> `docs/DEVELOPING.md`). | Verified in `AGENTS.md` (`131` lines, `10,560` bytes) and `gen.jinja` (L528–580). `.config/agents.toml` holds protected globs; `docs/DEVELOPING.md` holds block/env tables. | **Verified** | Minor wording in `AGENTS.md` L39 (`T14`) and L73 (`T08`/`T10`) evolved cleanly via later tasks without re-introducing bloat. |
| **`G3`** | Change `llms-full.txt (everything)` to `llms-full.txt (operational docs)`. | Verified in `AGENTS.md:95` and `.config/mise/tasks/agents/gen:462`. | **Verified** | Exact match across template and root copy. |
| **`G4` / `OQ2`** | Drop both `CLAUDE.md` and `GEMINI.md` (**Option B**); set `.gemini/settings.json` `context.fileName`; remove `XP-008` suppression and `MD041` ignores. | Verified `CLAUDE.md` and `GEMINI.md` absent (`No such file`); `.gemini/settings.json:2-7` sets `["AGENTS.md", "GEMINI.md"]`; `.config/agnix.toml` has `0` `disabled_rules`; `.config/rumdl.toml` has `0` shim ignores; `TestUniversalAgentsMd` in `tests/integration/test_root_files.py:265-285`. | **Verified** | Zero `XP-008` findings in live `agnix` run; `1` false-positive `title:` warning on the new concept doc (`F1`). |
| **`G5` / `OQ3`** | Remove `.github/copilot-instructions.md` completely (**Option B**). | Verified `.github/copilot-instructions.md` absent; `copilot_instructions()` deleted from `gen.jinja`; removed from `.config/agents.toml` `[protected] review` and `.github/workflows/agents-verify.yml` `pull_request.paths`. | **Verified** | Confirmed across `tests/integration/test_root_files.py:280`. |
| **`G6`** | Remove obsolete `.github/skills` and `.gemini/skills` from `verify.jinja`, `links.jinja`, and `PROVIDER_FILES`. | Verified `verify:71-74` (`SKILL_LINKS = (".claude/skills",)`), `links.jinja:42` (`sync_link .claude/skills`), `gen:113-131`, and `.github/skills` / `.gemini/skills` absent on disk. | **Verified** | `T07` refactored `links.jinja`'s loop into `sync_link .claude/skills`. |
| **`G7` / `OQ4`** | Mark derived provider configs `linguist-generated=true`; keep `AGENTS.md` / `**/AGENTS.md` expanded (**Option A**). | Verified `.gitattributes:33-46` marks all 13 derived provider JSON/TOML globs `linguist-generated=true`, keeps `AGENTS.md` unmarked, and keeps `.export-ignore` for agent dotdirs. | **Verified** | `T07` removed redundant `uv.lock`/`Cargo.lock` lines elsewhere in `.gitattributes`; `T09` protected `.gitattributes` in `.config/agents.toml`. |
| **`G8`** | Add `MAX_FILE_BYTES = 24_000` per-file budget enforcement in `verify.jinja`. | Verified `.config/mise/tasks/agents/verify:80,240-242` and `TestVerifyBudget` in `tests/integration/test_rendered_scripts.py:956-972`. | **Verified** | `mise run agents:verify --skip-setup --skip-verbs` passes live on disk. |
| **`G9`** | Keep portable `**/AGENTS.md` + `.agents/skills/` over provider-specific path-scoped rules. | Verified no `.cursor/rules/`, `.claude/rules/`, `.github/instructions/`, or `.agents/rules/` exist; rationale documented in Stage D essay. | **Verified** | Unchanged and aligned across `T17`. |

#### 2. Concept Doc Alignment Check (`docs/concepts/agents/agents-md-and-provider-files.md`)

Audited against live repository files on `2026-11-27` (`117` lines, `16,980` bytes):

- **File paths, symbols, commands & budgets:** Every T06 file path (`.config/agents.toml`, `.config/mise/tasks/agents/{gen,verify,links}`, `.agents/hooks/{guard,format-edited,check-before-stop}.py`, `.config/agnix.toml`, `.gitattributes`, `.github/workflows/agents-verify.yml`), generated `AGENTS.md` line count (`131` lines), and budget constants (`MAX_LINES = 200`, `MAX_FILE_BYTES = 24,000`, `MAX_CHAIN = 32 KiB`) match current disk state.
- **Portability & hygiene:** Passes `rumdl` (`core:lint` `RC=0`), `typos` (`RC=0`), `docs:links` (`RC=0`: `No issues found`, `10416 Total`, `9266 OK`, `0 Errors`), `docs:prose` (`0` Vale errors across all `62` files), `C7` guard (`0` `<!-- TEMPLATE:` markers), and contains zero generator-only syntax (`!!!`, `???`, `===`, `# (N)!`) and zero duplicate URLs. Its Mermaid diagram strictly uses `flowchart LR` with plain quoted labels and `-->` arrows. *(Lines 85–93 use a portable ASCII `text` flow diagram; converting it to a second `flowchart LR` Mermaid diagram is optional polish.)*
- **Detected minor prose drift (`F3`):**
  1. Line 59 describes `"inlining all 40+ protected globs"` and Conventional Commit scopes (`T08`/`T10` made scopes optional in `AGENTS.md:73`; root `.config/agents.toml` currently holds `30` `paths` + `10` `review` globs = `40`, or `42` with `oci`+`rust`).
  2. Line 99 describes `template/.gitattributes.jinja` without noting that `T09`/concurrent work protected `.gitattributes` itself inside `[protected] paths` (`.config/agents.toml:105`).

#### 3. Cross-Task Changes, Regressions & Issues Surfaced

- **Live verification suite snapshot (`2026-11-27`):**
  - `mise run format --check`: **Passed** (`RC=0`, `138` Markdown files clean, `59` Python files formatted).
  - `mise run core:lint`: **Passed** (`RC=0`, `138` Markdown clean, `yaml`, `toml`, `shell`, `spelling`, `workflows`, `mise lockfile`, `licensing`, `readme`, offline `lychee`: `5602 Total`, `675 OK`, `0 Errors`).
  - `mise run self --check`: **Passed** (`RC=0`, `self-hosted files are current`).
  - `mise run gen --check`: **Passed** (`RC=0`).
  - `mise run agents:verify --skip-setup --skip-verbs`: **Passed** (`RC=0`, `currency ok`, `files ok`, `agent-ready`).
  - `mise run docs:links`: **Passed** (`RC=0`, `zensical build --clean --strict`: `No issues found`; `lychee`: `10416 Total`, `1490 Unique`, `9266 OK`, `0 Errors`, `1150 Excluded`; earlier `F2` `files/readme.md` strict-build error resolved cleanly on disk).
  - `mise run docs:prose`: **Passed** (`RC=0`, `0 errors, 0 warnings, 0 suggestions in 62 files`).
- **Issue 1 — `agnix` false-positive frontmatter warning (`F1`):** `mise exec -- agnix --config .config/agnix.toml .` exits `0` (`Found 0 errors, 1 warning, 9 info`), emitting `Unknown agent frontmatter field 'title'` on `docs/concepts/agents/agents-md-and-provider-files.md:2` because `.config/agnix.toml` excludes only `node_modules/**`, `.git/**`, `target/**`, `.venv/**`, and `site/**`, causing `agnix` to scan `*agents*.md` under `docs/concepts/agents/`.
- **Resolved — `F2` (`docs:links` `files/readme.md` strict-build error):** Previously failed under `zensical 0.1.2` when `docs/concepts/files/readme.md` build state was stale; live `mise run docs:links` now passes with `0` errors (`2026-11-27 16:12`).
- **Cross-task modifications to T06 files from `T01`–`T16`:**
  - `T07`: Relocated `template/.mise/tasks/` -> `template/.config/mise/tasks/` (earlier Stage A/B text at L141–142/149 records pre-T07 `.mise/tasks/` paths historically), refactored `links.jinja` into `sync_link .claude/skills`, and removed redundant `uv.lock`/`Cargo.lock` lines from `.gitattributes`.
  - `T08` / `T10`: Changed `AGENTS.md:73` Conventional Commit scope rule from required scopes to `optional known scope; encouraged for block changes`.
  - `T09`: Added `.gitattributes` and renamed `.config/actionlint.yaml` -> `.config/jactionlint.yaml` in `[protected] paths`, and updated `agents-verify.yml.jinja` (`container:` job skips `harden-runner`, `$/` local action refs).
  - `T12`: Added `changelog` and `docs_sync` channels to `[intake]` in `template/.config/agents.toml.jinja` and `docs/guides/agents.md` (`PROJECT_OWNED` root `.config/agents.toml` `[intake]` was not re-seeded with those two keys).
  - `T14`: Added `.github/dependabot.yml` to `[protected] paths` (`template/.config/agents.toml.jinja` and root `.config/agents.toml`) and updated `AGENTS.md:39` `gen` summary (`Renovate` -> `dependency config`).
  - `T17` *(pending Stage B review)*: Tracks additional hook/MCP parity items outside T06's scope in [`17-agent-skills-hooks-and-mcp.md`](17-agent-skills-hooks-and-mcp.md).
- **PRD roster consistency:** [PRD row `T06`](../docs-deep-dives-prd.md) accurately reflects universal `AGENTS.md`, `CTXbench`, zero root shims, and 3-tier budgets (`Done`).

#### 4. All-6-Target Hooks & MCP Handoff Matrix (`T06` -> `T17`)

Per Turn 2 maintainer direction (`D2.3: A` note), hook and MCP hardening across **all six targets** is tracked jointly between `T06` (provider discovery & budget parity, completed here) and `T17` ([`17-agent-skills-hooks-and-mcp.md`](17-agent-skills-hooks-and-mcp.md)):

| Provider | Verified in `T06` (Live on Disk) | Tracked Across All 6 Targets in `T17` |
| :--- | :--- | :--- |
| **Claude Code** | Native `AGENTS.md`, `.claude/skills` link, `.claude/settings.json` deny/hook wrapper (`Edit(...)` / `Read(.env*)` / `mise` bypass guards) | Fail-closed `guard.py` on `.config/agents.toml` errors; subfolder `MISE_CONFIG` globs in `Edit(...)`/`CODEOWNERS`/`pr-info`; hardened `check_mcp()` for `.mcp.json`; `paths:` skill extension docs; 6-target tests |
| **OpenAI Codex** | Native root-to-CWD `AGENTS.md` (`32 KiB` chain budget), `.codex/{config.toml,hooks.json}` | Strip unknown `type` key from `[mcp_servers.*]` in `codex_config()`; fail-closed `guard.py` on `apply_patch`; `format-edited.py` / `check-before-stop.py` coverage; 6-target tests |
| **GitHub Copilot** | Native `AGENTS.md` + zero `.github/copilot-instructions.md`, `.github/hooks/agents.json` (`--copilot`), `.github/workflows/copilot-setup-steps.yml` | Fail-closed `guard.py` (`toolArgs`); document CLI dual-loading of `.claude/settings.json` and `agentStop` schema decision; `.mcp.json` & repository settings parity; 6-target tests |
| **Cursor** | Native `AGENTS.md`, `.cursor/{hooks,cli,environment}.json` (`--cursor`, `Write(...)`/`Read(...)` denies) | Fail-closed `guard.py`; subfolder `MISE_CONFIG` globs in `Write(...)`; `.cursor/mcp.json` Streamable HTTP & hardened `check_mcp()` parity; 6-target tests |
| **Gemini CLI** | `.gemini/settings.json` `context.fileName: ["AGENTS.md", "GEMINI.md"]`, zero `GEMINI.md`, `BeforeTool`/`AfterTool`/`AfterAgent` | Project Streamable HTTP `url` -> `httpUrl` (stripping `type` to prevent `GM-014`/SSE misparse); fix `check-before-stop.py` Gemini docstring; fail-closed `guard.py`; 6-target tests |
| **Google Antigravity** | `--antigravity` `guard.py` JSON stdout deny, `Path` key extraction, `write_file\|edit_file` matcher, `24,000`-byte cap, `"verified"` status | Add `AbsolutePath` to `format-edited.py`; honor `continuationActive` + Antigravity `terminationReason` enums in `check-before-stop.py`; emit primary `url` (vs. legacy `serverUrl`) in `.agents/mcp_config.json`; 6-target tests |

#### 5. Follow-Up Fixes & Turn 2 Execution Record (`2026-11-28`)

Maintainer Turn 2 decisions (`D1.1: A`, `D1.2: A`, `D2.1: A`, `D2.2: A`, `D2.3: A` with all-6-target T06+T17 scope note, `D3.1: A`, `D3.2: A`, `D3.3: A`, `D4.1: B`, `D4.2: B`) applied as follows:

- **System & Snapshot Updates (Applied):**
  1. **`F1` (`D3.3: A`) — [`template/.config/agnix.toml.jinja`](../../template/.config/agnix.toml.jinja) & snapshots:** Added `"docs/concepts/**"` to `exclude` in `template/.config/agnix.toml.jinja` and all `4` `tests/snapshots/{general,minimal,polyglot,python}/.config/agnix.toml` copies, and added regression assertion `test_agnix_excludes_concepts_without_disabled_rules` in [`tests/integration/test_root_files.py`](../../tests/integration/test_root_files.py). *(Did not run `mise run self` or `mise run snapshots` mid-`T05` so `T05`'s in-progress `DEVELOPING.md` template changes remain un-clobbered.)*
  2. **`D2.3: A` All-6-Target Hook/MCP Parity:** Updated both this brief and [`17-agent-skills-hooks-and-mcp.md`](17-agent-skills-hooks-and-mcp.md) (plus PRD row `T17`) with an explicit 6-provider hook & MCP parity checklist (`claude`, `codex`, `copilot`, `cursor`, `gemini`, `antigravity`).
- **Concept Doc Rewrite (Applied — `D4.1: B` + General Rewrite + `T01`–`T05` Parity):**
  3. Rewrote [`docs/concepts/agents/agents-md-and-provider-files.md`](../../docs/concepts/agents/agents-md-and-provider-files.md) around newcomer-friendly architecture, rationale, and day-two adaptation/internal extension rather than gap-analysis choices; converted the ASCII guardrail flow diagram to `flowchart LR` Mermaid; and aligned root `.pre-commit-config.yaml` (`T01`), 4-tier ownership & `.gitattributes` (`T03`), optional commit scopes (`T08`/`T10`), and root `DEVELOPING.md` (`T05`).
- **Protected Root Configs Applied & Synced (`2026-11-28`):**
  4. Applied `.config/agnix.toml` (`exclude` includes `"docs/concepts/**"`, landed via `T05`'s `mise run self`) and `.config/agents.toml` (`D4.2: B` `changelog = false` / `docs_sync = false` under `[intake]`, removed `(W5)` comment, and `T01` `".pre-commit-config.yaml"` glob via maintainer `git apply t06-protected-fixes.patch && mise run gen`), regenerating `.claude/settings.json`, `.cursor/cli.json`, `docs/project/agents/index.md`, and `.github/CODEOWNERS`.
  5. *Cross-task coordination (`T05` synced):* Live `AGENTS.md` and `GOVERNANCE.md` now link root `DEVELOPING.md` cleanly.

#### 6. Verification Sign-Off Record

- **Verification Status:** `Verified & Closed` *(`Pending Review` | `Verified & Closed` | `Follow-Up Approved`)*
- **Reviewer:** `Mark Kurtz`
- **Date:** `2026-11-28`
- **Notes:** Completed and closed after Turn 2 `DECISIONS: T06` (`D1.1`–`D3.3 = A`, `D4.1 = B`, `D4.2 = B`), general newcomer-focused rewrite of `docs/concepts/agents/agents-md-and-provider-files.md`, `T01`–`T05` alignment, all-6-target `T06`/`T17` hook & MCP parity updates, `template/.config/agnix.toml.jinja` + snapshot/integration-test updates, and maintainer application of `.config/agents.toml` updates + `mise run gen`.

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
