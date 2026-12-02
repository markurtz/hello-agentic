---
title: "Designing AGENTS.md and Multi-Provider Config"
description: "Why one universal AGENTS.md replaces duplicated shim files, how single-source metadata fans out across six coding agents, and why budgets and hooks stay deterministic."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Designing `AGENTS.md` and Multi-Provider Config

Repository-level AI agent configuration fails in two opposite ways: bloated instruction manuals inflate token cost and push agents into unfocused exploration, while separate per-tool shim files (`CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`) drift apart and create hidden security surfaces. Publishing one concise universal `AGENTS.md` and deriving six provider-native configs from live repository metadata keeps every coding agent aligned without duplicating instructions or turning Markdown prose into security theater.

- **Universal `AGENTS.md`, zero root shims:** All six supported coding agents discover root `AGENTS.md` natively or through settings, eliminating `CLAUDE.md`, `GEMINI.md`, and `.github/copilot-instructions.md`.
- **Lean by empirical design:** Context files carry only setup commands, hard boundaries, non-obvious conventions, and skill pointers while enforcing line and byte ceilings across harnesses.
- **Advisory prose vs. enforced guardrails:** Markdown guides agent judgment, whereas permission deny rules, fingerprinted hook wrappers, `CODEOWNERS`, and hidden-character checks enforce trust boundaries deterministically.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Maintainers, developer-experience engineers, and adopters designing multi-agent repositories or working inside `markurtz/hello-agentic`.
> - **Core Pattern:** One generated `AGENTS.md` plus six provider settings trees derived from `.config/agents.toml`, paired with progressive skills and static hook guardrails.
> - **Standards:** [AAIF `AGENTS.md`](https://www.linuxfoundation.org/press/linux-foundation-announces-the-formation-of-the-agentic-ai-foundation) governance, [Agent Skills Specification](https://agentskills.io/specification), and `agnix` `v0.61.0`.

## Why Multi-Provider Agent Configs Break Down

Shipping one Markdown prompt at the repository root looks simple until empirical benchmarks, client size caps, cross-tool lint conflicts, and security advisories collide.

- **Context bloat raises cost without reliable accuracy gains:** In an evaluation across `SWE-bench Lite` and developer-written context files (`CTXbench`), [Gloaguen et al. (`arXiv:2602.11988v3`)](https://arxiv.org/abs/2602.11988) observed LLM-generated context files raising inference cost by 20% (`SWE-bench`) and 23% (`CTXbench`) while slightly lowering task success. Human-written context files yielded only `+2.4%` (`p = 21%`) average improvement while increasing steps and reasoning tokens (`+20%` on `GPT-5.2`); repository overviews failed to help agents locate files faster because models obediently ran broader searches and redundant tests.
- **Silent truncation across harnesses:** Client loaders enforce different hard ceilings—[Claude Code memory](https://code.claude.com/docs/en/memory.md) targets under `200` lines, [OpenAI Codex `AGENTS.md`](https://learn.chatgpt.com/docs/agent-configuration/agents-md.md) caps the combined root-to-working-directory chain at `32 KiB` (`project_doc_max_bytes`), and [Google Antigravity rules](https://antigravity.google/docs/rules.md) truncate single rule files past `24,000` bytes inside a `20,000`-token aggregate budget.
- **Lint leakage and cross-tool shim drift:** Copying style rules into Markdown quickly drifts from automated formatters; [Cursor rules guidance](https://cursor.com/docs/rules.md) explicitly leaves style enforcement to linters and CI. Keeping separate shims causes tool collisions too—[`agnix` cross-platform rule `XP-008`](https://raw.githubusercontent.com/agent-sh/agnix/main/crates/agnix-core/src/rules/cross_platform.rs) warns when `CLAUDE.md` uses `@`-imports alongside `.cursor/` because Cursor does not inline `@`-referenced files.
- **Workspace config files are executable trust boundaries:** Checked-in agent configurations can execute shell commands or redirect traffic before trust confirmation, demonstrated by [`CVE-2025-54136`](https://services.nvd.nist.gov/rest/json/cves/2.0?cveId=CVE-2025-54136) (Cursor persistent `.cursor/mcp.json` RCE), [`GHSA-4fgq-fpq9-mr3g`](https://github.com/advisories/GHSA-4fgq-fpq9-mr3g) (`CVE-2025-59536`), [`GHSA-jh7p-qr78-84p7`](https://github.com/advisories/GHSA-jh7p-qr78-84p7) (`CVE-2026-21852`), [`GHSA-mmgp-wc2j-qcv7`](https://github.com/advisories/GHSA-mmgp-wc2j-qcv7) (`CVE-2026-33068`), and hidden bidirectional Unicode spoofing ([`CVE-2021-42574`](https://services.nvd.nist.gov/rest/json/cves/2.0?cveId=CVE-2021-42574)).

> [!WARNING]
> **Markdown Is Advisory, Not Access Control**
> Natural-language rules in `AGENTS.md` cannot stop prompt-injected tool calls from editing CI workflows, mutating task runners, or reading `.env` secrets. Access control belongs in permission deny lists, pre-tool guard hooks, `CODEOWNERS`, and pull-request checks.

## How Single-Source Multi-Provider Configuration Works

Under the Linux Foundation's `AAIF` stewardship, the [`AGENTS.md` specification](https://raw.githubusercontent.com/agentsmd/agents.md/main/README.md) keeps instructions schema-free Markdown while leaving hooks, permissions, sandboxes, and MCP server schemas to each harness. Rather than maintaining six diverging configurations by hand, `markurtz/hello-agentic` drives everything from canonical repository sources via `mise run agents:gen`:

```mermaid
flowchart LR
    cfg["agents.toml and blocks.toml"] --> gen["agents:gen generator"]
    tasks["mise tasks and skills"] --> gen
    gen --> root["Root and package AGENTS.md"]
    gen --> providers["Six provider configs"]
    gen --> docs["DEVELOPING.md and agent docs"]
    root --> verify["agents:verify and agnix"]
    providers --> verify
```

### 1. Curating Universal `AGENTS.md` Without Bloat

To stay helpful without wasting upfront context tokens, `AGENTS.md` includes only what an agent cannot infer from the directory tree and moves heavy reference data elsewhere:

- **Bootstrap and live task verbs:** `## Setup`, `## Before You Finish`, and `## Verbs` emit exact non-interactive `mise` bootstrap lines and active root verbs read directly from `mise tasks --json`.
- **Boundaries and non-obvious conventions:** `## Boundaries` summarizes untrusted-input rules, starter `good first issue` human reservations, unsafe tasks requiring human confirmation (`release:`, `repo:apply`, `repo:pr`, deploys), and points to `.config/agents.toml` for protected paths rather than duplicating raw glob arrays. `## Conventions` lists repository-specific rules such as SPDX headers, optional Conventional Commit scopes, `Assisted-by:` trailers (paired with empty `.claude/settings.json` `attribution` suppression), and example stability markers.
- **Progressive workflows in `.agents/skills/`:** Instead of stuffing multi-step playbooks into root context, `## Skills` indexes only each skill's `name` and short `description` summary from `.agents/skills/*/SKILL.md` so detailed steps load on demand.
- **Hybrid human notes and delegated tables:** Consistent with Tier 3 hybrid file ownership, `<!-- agents:keep:notes -->` preserves repository-specific notes inside `AGENTS.md` across regenerations, while per-block task matrices and `.env.example` documentation live in [the contributor manual](../files/developing.md) (`DEVELOPING.md`). Multi-package repositories also render minimal per-folder `**/AGENTS.md` files listing package-local verbs instead of emitting four provider-specific glob rule formats.

### 2. One Root Instruction File Across Six Providers

Because modern coding agents have converged on `AGENTS.md`, one root instruction file feeds all six supported harnesses without maintaining redundant root shims:

| Provider | Instruction Loading | Skills Discovery | Generated Config Files | Verification Basis |
| :--- | :--- | :--- | :--- | :--- |
| **Claude Code** | Native root and nested `AGENTS.md` (`>= v2.1.277`) | `.claude/skills` link or in-repo plugin | `.claude/settings.json`, `.mcp.json` | [Claude Code changelog](https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md) |
| **OpenAI Codex** | Native root-to-CWD `AGENTS.md` chain | Native `.agents/skills/` | `.codex/config.toml`, `.codex/hooks.json` | [Codex config reference](https://learn.chatgpt.com/docs/config-file/config-reference.md) |
| **GitHub Copilot** | Native `AGENTS.md` (agent, CLI, code review) | Native `.agents/skills/` | `.github/hooks/agents.json`, `.mcp.json` | [Copilot Coding Agent](https://github.blog/changelog/2025-08-28-copilot-coding-agent-now-supports-agents-md-custom-instructions/) and [Code Review](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/request-a-code-review/use-code-review) |
| **Cursor** | Native root and nested `AGENTS.md` | Native `.agents/skills/` | `.cursor/hooks.json`, `.cursor/cli.json`, `.cursor/environment.json`, `.cursor/mcp.json` | Cursor rules docs (linked above) |
| **Gemini CLI** | `.gemini/settings.json` `context.fileName` array | Native `.agents/skills/` precedence | `.gemini/settings.json` | [Gemini CLI context docs](https://raw.githubusercontent.com/google-gemini/gemini-cli/main/docs/cli/gemini-md.md) |
| **Google Antigravity** | Native root and nested `AGENTS.md` | Native `.agents/skills/` | `.agents/hooks.json`, `.agents/mcp_config.json` | [Antigravity hooks](https://antigravity.google/docs/hooks.md) and [MCP](https://antigravity.google/docs/mcp.md) |

Two small harness bridges handle the remaining ecosystem differences cleanly:

1. **Claude Code skills link or plugin:** Five harnesses discover `.agents/skills/` directly—including [Copilot Agent Skills](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills) and [Gemini CLI Skills](https://raw.githubusercontent.com/google-gemini/gemini-cli/main/docs/cli/skills.md)—whereas [Claude Code Skills](https://code.claude.com/docs/en/skills.md) expects `.claude/skills/`. Setting `[skills] claude = "link"` maintains `.claude/skills -> ../.agents/skills` (paired with `mise run agents:links` to copy for Windows checkouts without symlink support), while `"plugin"` generates an in-repo marketplace manifest under `.agents/.claude-plugin/`.
2. **Gemini CLI `context.fileName`:** Setting `{"context": {"fileName": ["AGENTS.md", "GEMINI.md"]}}` in `.gemini/settings.json` makes Gemini CLI load root `AGENTS.md` automatically with zero root `GEMINI.md` or `CLAUDE.md` shim files—allowing `.config/agnix.toml` to run with zero disabled rules (`XP-008` never triggers) while excluding `docs/concepts/**` so conceptual essay frontmatter is never mistaken for an agent profile.

### 3. Guardrails, Static Hooks, and Drift Verification

Keeping instructions lightweight only works when enforcement, formatting, budget checks, and review hygiene run outside Markdown prose:

```mermaid
flowchart LR
    call["Agent tool call"] --> deny["Provider permission deny list"]
    deny --> wrap["Static agents:hook guard wrapper"]
    wrap --> guard["guard.py reads agents.toml and MISE_CONFIG"]
    guard --> reply["Provider deny JSON or exit 2"]
    call --> post["PostToolUse format-edited.py"]
    reply --> ci["agents:verify agnix and CODEOWNERS"]
```

- **Static hook commands survive trust checks:** Harnesses such as [Codex hooks](https://learn.chatgpt.com/docs/hooks.md) and Gemini CLI fingerprint hook command strings and re-prompt if commands change. Routing every provider event through `mise run --quiet agents:hook <name>` lets template upgrades evolve `.agents/hooks/` Python scripts without changing the command string stored in `.claude/settings.json`, `.codex/hooks.json`, [Copilot hooks](https://docs.github.com/en/copilot/concepts/agents/coding-agent/about-hooks), `.cursor/hooks.json`, `.gemini/settings.json`, or `.agents/hooks.json`.
- **Two-tier protection plus task-bypass hardening:** `.config/agents.toml` separates `[protected] paths` (blocked locally by `.agents/hooks/guard.py`, denied in [Claude Code settings](https://code.claude.com/docs/en/settings.md) and `.cursor/cli.json`, and enforced on PRs via `CODEOWNERS` and `needs-human`—covering workflows, task runners, hooks, provider settings/hooks/MCP/container configs, scanner configs, root `.pre-commit-config.yaml`, and `.gitattributes`) from `[protected] review` (`AGENTS.md`, `**/AGENTS.md`, and `.agents/skills/**`, which generators or contributors can update locally while still requiring maintainer PR review). Explicit bash deny patterns block `mise exec`, `mise run *:::*` task chaining, and `git diff --output`/`--no-index`, alongside `Read` denies on `.env*`.
- **Continuous CI budgets, Unicode scans, and diff clarity:** Every pull request runs `agents:verify --files-only` (including `agnix --config .config/agnix.toml .`) inside `core:lint`, while `.github/workflows/agents-verify.yml` runs the full bare-container `mise run agents:verify` check weekly and uploads `agnix` SARIF to Code Scanning. `agents:verify` enforces **200 lines**, **24,000 bytes per file**, and **32 KiB** root-plus-package chain budgets, checks `agents:gen --check` zero drift, validates `SKILL.md` metadata, blocks invisible/bidirectional Unicode characters, and validates non-SSE `${VAR}` MCP server definitions. Meanwhile, `.gitattributes` marks purely derived JSON/TOML provider files `linguist-generated=true` and excludes agent plumbing from release tarballs (`export-ignore`) while leaving `AGENTS.md` expanded in pull-request diffs.

## Trade-Offs and Scope Boundaries

Comparing active open-source conventions—such as concise [`uv` rules](https://raw.githubusercontent.com/astral-sh/uv/main/AGENTS.md) (`49` lines) versus larger single-file manuals that approach or exceed Codex's `32 KiB` default cap—highlights the engineering trade-offs behind generated multi-provider configuration:

| Alternative | Strongest Case For It | Why Not Used as Default |
| :--- | :--- | :--- |
| **Hand-maintained `AGENTS.md`** | Zero generator scripts and total wording freedom in stable single-stack repositories. | Polyglot templates toggle up to 15 stacks, verbs, and workflows; manual edits quickly drift from `mise` tasks and `.config/agents.toml`. |
| **`@AGENTS.md` shims or symlinks** | Supports legacy clients predating native `AGENTS.md` discovery (`Claude Code < v2.1.277`). | Symlinks fail on Windows without Developer Mode; `@`-import shims clutter root directories and trigger cross-tool `agnix` warnings alongside Cursor. |
| **External sync CLIs ([`ruler`](https://raw.githubusercontent.com/intellectronica/ruler/main/README.md) or `rulesync`)** | Turnkey syncing across 15+ agents without maintaining custom Python generation logic. | Pulls a Node runtime dependency into minimal or pure-Python repos and cannot read `mise tasks --json`, `.config/blocks.toml`, or `CODEOWNERS` lists natively. |
| **Provider path-scoped rule files (`.cursor/rules/*.mdc`, `.claude/rules/*.md`)** | Injects file-extension rules strictly when matching globs open in context. | Requires generating or syncing incompatible frontmatter schemas across harnesses; per-package `**/AGENTS.md` plus lazy `.agents/skills/` stays portable. |
| **Zero instruction files** | Avoids all upfront context-file token overhead when conventions match training defaults. | Agents miss non-obvious invariants (generated-file sources, macOS bash 3.2 rules, commit trailers, protected paths) and waste turns probing tasks. |

> [!WARNING]
> **When Not to Use a Multi-Provider Config Generator**
> For a compact single-language library whose build and test commands are self-evident (`cargo test` or `uv run pytest`) and whose team standardizes on one AI harness without repo-committed hooks, a short hand-written `AGENTS.md` under 80 lines is simpler and avoids generator plumbing altogether.

## Applying and Extending This Pattern

### Adopting Outside `markurtz/hello-agentic`

Any multi-tool team can lift the underlying design without adopting a full Copier generator:

1. **Publish one lean root `AGENTS.md`:** Document only non-obvious setup commands, test/lint entry points, and hard repo invariants; link to existing developer docs instead of duplicating repository layouts or style guides.
2. **Bridge tools in config, not duplicate Markdown:** Use native `AGENTS.md` discovery everywhere supported, configure `context.fileName` in `.gemini/settings.json` for Gemini CLI, and keep shared skills under `.agents/skills/` (linking `.claude/skills` if needed).
3. **Separate advisory prose from hard guards:** Protect workflows, task runners, and `.env` files with provider permission denies, pre-tool hooks, hidden-Unicode checks, and `CODEOWNERS` rather than relying on prompt rules.
4. **Automate size and drift gates in CI:** Cap `AGENTS.md` beneath your strictest tool limit (`200` lines / `24,000` bytes / `32 KiB`) and collapse derived JSON configs in PR diffs with `linguist-generated=true`.

### Using and Extending Inside `markurtz/hello-agentic`

Maintainers and contributors customize agent behavior cleanly through `.config/agents.toml` without editing generated files:

- **Toggle providers, hooks, skills mode, and MCP:** Adjust `[providers]`, `[hooks]`, `[skills] claude` (`"link"` vs. `"plugin"`), `[disclosure]`, `[protected]`, or `[mcp.servers]` in `.config/agents.toml`, then run `mise run agents:gen` (`mise run gen` at root) to regenerate all six provider trees and prune disabled files automatically.
- **Keep project-specific agent guidance:** Place repository-specific gotchas and architecture notes inside `<!-- agents:keep:notes -->` in `AGENTS.md` so future `agents:gen` runs preserve them intact, or add modular procedures as new `.agents/skills/<name>/SKILL.md` directories.
- **Verify locally before committing:** Run `mise run agents:verify` (or `mise run check`) to verify zero generator drift, context budgets, skill frontmatter, clean Unicode, and MCP safety.

## See Also and References

- **Concept deep dives:** [Concepts Hub](../index.md) · [Agent Skills, Lifecycle Hooks, Guardrails and MCP](agent-skills-hooks-and-mcp.md) · [Agent Threat Model: Lethal Trifecta and Trust Boundaries](agent-threat-model-and-prompt-injection.md) · [Designing `AI_POLICY.md`, Attribution, DCO, and Anti-Slop](ai-policy-and-dco.md) · [Agent Verification and Cloud Sandboxes](agent-verification-and-cloud-sandboxes.md) · [Anatomy of the Repository Structure](../architecture/repo-structure.md) · [The Four-Tier File Ownership Model](../architecture/generated-and-owned-files.md) · [Designing `DEVELOPING.md`](../files/developing.md) · [Designing `README.md`](../files/readme.md)
- **Repository agent docs:** [Coding Agents Guide](../../guides/agents.md) · [Working with Agents](../../project/agents/index.md)
