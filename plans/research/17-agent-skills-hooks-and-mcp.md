<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T17` — Agent Skills, Lifecycle Hooks, Guardrails & MCP

- **Task ID:** `T17` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/agents/agent-skills-hooks-and-mcp.md`
- **Priority / Scope:** `P1` · `R+O`
- **Current Stage:** `Done` *(Stages A–D complete and verified on `2026-11-28`)*
- **Implementor:** `Antigravity`
- **Reviewer / Decision Sign-Off:** `Approved by Mark Kurtz (2026-11-28)`
- **Interactive Decision Package:** `.renders/decision-17-agent-skills-hooks-and-mcp.html` *(gitignored local HTML package: One-Pager, `S1`–`S6` Settled Defaults, and `D1.1`–`D5.1` Decision Space — all `13` approved `A`)*

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

Modern agentic repositories separate *probabilistic guidance* (`AGENTS.md`, skills) from *deterministic enforcement* (lifecycle hooks, native permission deny rules, and repository CI gates), while keeping external tool integrations (MCP servers) opt-in, transport-modern, and credential-free:

- **Three-level progressive disclosure for Agent Skills (`agentskills.io`):** Under the [Agent Skills specification](https://github.com/agentskills/agentskills/blob/main/docs/specification.mdx) (transferred to LF Projects, LLC governance adopted on `2026-11-04` via [PR #648](https://github.com/agentskills/agentskills/pull/648)), each skill is a directory containing `SKILL.md` plus optional `scripts/`, `references/`, and `assets/`. Harnesses load skills in three stages: discovery (~100 tokens for `name` and `description`), activation (`< 5,000` tokens / `< 500` lines recommended for the `SKILL.md` body), and on-demand execution (one-level-deep relative references). Across major providers, discovery has converged on `.agents/skills/`: OpenAI Codex, GitHub Copilot, Cursor, Gemini CLI (where `.agents/skills/` takes precedence over `.gemini/skills/` per [`docs/cli/skills.md`](https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/skills.md)), and Antigravity all read `.agents/skills/` natively, whereas Claude Code reads `.claude/skills/` and requires either a relative symlink (`../.agents/skills`) or an explicit plugin marketplace.
- **Deterministic lifecycle hooks behind stable fingerprinted wrappers:** Natural-language rules cannot guarantee pre-edit safety or post-edit formatting. All six major providers expose lifecycle hooks (`SessionStart`, `PreToolUse`/`BeforeTool`, `PostToolUse`/`AfterTool`/`afterFileEdit`, `Stop`/`AfterAgent`/`agentStop`). Because harnesses fingerprint hook configurations or workspace files to guard against silent tampering—for example, OpenAI Codex hashes hook configs and plugin bundles with SHA-256 (`trusted_hash` / `trusted_content_hash` in [`hook_config.rs`](https://github.com/openai/codex/blob/main/codex-rs/config/src/hook_config.rs) and [`plugin_fingerprint.rs`](https://github.com/openai/codex/blob/main/codex-rs/hooks/src/engine/plugin_fingerprint.rs))—invoking a stable wrapper command (`mise run --quiet agents:hook <name>`) prevents repeated trust prompts across template updates, *provided* the underlying hook scripts and task runner configs are strictly protected from agent modification.
- **Defense-in-depth `[protected]` boundaries:** File-edit pre-tool hooks are necessary local guardrails but are never sufficient on their own. Arbitrary shell commands can bypass path-key inspection, and some harnesses fail open on hook timeouts—for example, [GitHub Copilot hooks](https://docs.github.com/en/copilot/reference/hooks-configuration) fail closed on non-zero exits in `preToolUse`, yet fail open on timeouts for every event including `preToolUse` and admin policy hooks. Mature repositories pair pre-tool hooks with native permission deny rules (`Edit(...)` / `Read(...)` / `Write(...)`), workspace sandboxing (`sandbox_mode = "workspace-write"` in Codex, container isolation in CI), and server-side GitHub enforcement (`CODEOWNERS` plus `workflow_run` PR inspection reading `[protected]` from the default branch).
- **CLI-first over default-on MCP, zero-secret Streamable HTTP, and pinned stdio:** The [Model Context Protocol (MCP) 2026-07-28 specification](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/changelog.mdx) (governed under LF Projects, LLC per [`governance.mdx`](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/community/governance.mdx)) made core MCP stateless (`SEP-2575`), removed `Mcp-Session-Id` (`SEP-2567`), added `server/discover` and `subscriptions/listen`, and formally listed the `2024-11-05` HTTP+SSE transport (deprecated since `2025-03-26`) plus Roots, Sampling, Logging (`SEP-2577`), and OAuth Dynamic Client Registration (`PR #2858`) in its [Deprecated Features registry](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/deprecated.mdx). Current best practice prefers existing CLI tools (`git`, `gh`, `mise`) invoked from skills over always-on MCP servers to avoid schema token bloat and attack surface, and when MCP is enabled, requires Streamable HTTP with `Origin` validation and `127.0.0.1` local binding ([`streamable-http.mdx`](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/basic/transports/streamable-http.mdx)), RFC 8707 token audience binding and PKCE `S256` ([`security-considerations.mdx`](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/basic/authorization/security-considerations.mdx)), environment variable expansion without hardcoded secrets, pinned stdio packages, and explicit tool allowlists (`includeTools` / `enabled_tools`).
- **Static linting and verification of agent configs:** Cross-provider differences—such as Gemini CLI using `httpUrl` instead of `url` for Streamable HTTP, Codex rejecting unknown fields like `type` on `[mcp_servers.*]` (`#[schemars(deny_unknown_fields)]`), or Copilot's dual-loading of `.github/hooks/*.json` and `.claude/settings.json`—cause silent runtime failures when unlinted. Pairing fast repo-local checks with static multi-provider linters such as [`agent-sh/agnix`](https://github.com/agent-sh/agnix) (`v0.61.0`, `763` rules, SARIF output) catches schema drift before merge.

### Current Tool & Standard State and Changes in the Last 12 Months (`2025-11-24` – `2026-11-24`)

| Component | Repo Pin / Status | Current Upstream State (`2026-11-24`) | Key Changes & Deprecations in Last 12 Months |
| :--- | :--- | :--- | :--- |
| **Agent Skills (`agentskills/agentskills`)** | Follows `agentskills.io` spec | LF Projects governance adopted `2026-11-04` ([`GOVERNANCE.md`](https://github.com/agentskills/agentskills/blob/main/GOVERNANCE.md)) | Transferred to LF Projects, LLC (AAIF governance PRs #648/#649 on `2026-11-04`); `skills-ref` validator (`ALLOWED_FIELDS = {name, description, license, allowed-tools, metadata, compatibility}`); broad client convergence on `.agents/skills/`. |
| **MCP Spec (`modelcontextprotocol`)** | Rejects SSE; requires Streamable HTTP | [`2026-07-28`](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/changelog.mdx) | `2026-07-28` removed `initialize` handshake and `Mcp-Session-Id` (`SEP-2567`/`SEP-2575`), added `server/discover` and `subscriptions/listen`, reclassified HTTP+SSE as Deprecated (`SEP-2596`), and deprecated Roots, Sampling, Logging (`SEP-2577`) and OAuth DCR (`PR #2858`). |
| **`agent-sh/agnix`** | `0.61.0` (`blocks/core/tools.toml.jinja` L20) | [`v0.61.0`](https://github.com/agent-sh/agnix/releases/tag/v0.61.0) (`2026-11-04`) | Repo pin matches latest upstream release. Expanded to `763` rules (`knowledge-base/rules.json`), adding 18 Antigravity rules (`AGY-*`), `COP-035`/`COP-036`, `CDX-CFG-009`, `GM-014`, and `MCP-001`–`MCP-033`. |
| **`mcp-server-fetch` (`modelcontextprotocol/servers`)** | Example `2025.4.7` in `agents.toml.jinja` L151 | [`2026.11.18`](https://github.com/modelcontextprotocol/servers/blob/main/src/fetch/pyproject.toml) (`v2.5.0`, `2026-11-18`) | Commented `uvx` pin `2025.4.7` is over 18 months behind upstream `2026.11.18` (which targets `mcp>=2.3,<3`). |
| **Provider Hook & MCP Engines** | 6 providers (`antigravity`, `claude`, `codex`, `copilot`, `cursor`, `gemini`) | Active (`2026-11`) | Codex added `.codex/hooks.json`, SHA-256 hook fingerprinting, and `allow_managed_hooks_only` in `requirements.toml`; Copilot CLI added `.github/hooks/*.json`, cross-tool `.claude/settings.json` loading, `agentStop`, and `gh skill`; Gemini CLI added `BeforeTool`/`AfterTool`/`AfterAgent`, `.agents/skills/` alias precedence, strict workspace trust (`v0.39.1`), and automatic MCP env redaction; Antigravity documented `.agents/hooks.json` (`decision: "deny"`, `continuationActive`) and `mcp_config.json` (`url` primary, `serverUrl` legacy). |

### Authoritative Specifications, Standards & Frameworks

- **[Agent Skills Specification](https://github.com/agentskills/agentskills/blob/main/docs/specification.mdx) & [`skills-ref` Validator](https://github.com/agentskills/agentskills/blob/main/skills-ref/src/skills_ref/validator.py):** Defines directory layout, YAML frontmatter schema (`name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`), 3-stage progressive disclosure, and strict validation rules (`name` `<= 64` chars matching parent dir, `description` `<= 1024` chars, `compatibility` `<= 500` chars).
- **[Agent Skills Governance](https://github.com/agentskills/agentskills/blob/main/GOVERNANCE.md):** Adopted `2026-11-04`, establishing Agent Skills under LF Projects, LLC with TSC structure and Apache-2.0 / CC-BY-4.0 licensing.
- **[MCP 2026-07-28 Specification](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/changelog.mdx):** Covers stateless Streamable HTTP ([`streamable-http.mdx`](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/basic/transports/streamable-http.mdx)), OAuth 2.1 / RFC 8707 / PKCE `S256` ([`security-considerations.mdx`](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/basic/authorization/security-considerations.mdx)), [Deprecated Features](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/deprecated.mdx), and [Governance](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/community/governance.mdx).
- **[GitHub Copilot Hooks Reference](https://docs.github.com/en/copilot/reference/hooks-configuration), [Agent Skills](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills), & [Repository MCP](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/coding-agent/extend-coding-agent-with-mcp):** Documents `.github/hooks/*.json` (`bash` required for cloud agent, `preToolUse` fail-closed on non-zero exit vs. fail-open on timeout, `agentStop` `"block"`/`"allow"`, CLI cross-loading `.claude/settings.json`), `.agents/skills/` / `.github/skills/` / `.claude/skills/`, and repository-settings-only MCP for cloud agent (`COPILOT_MCP_*` secrets, no OAuth).
- **[Gemini CLI Hooks Reference](https://github.com/google-gemini/gemini-cli/blob/main/docs/hooks/reference.md), [MCP Server Guide](https://github.com/google-gemini/gemini-cli/blob/main/docs/tools/mcp-server.md), & [Skills Guide](https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/skills.md):** Specifies `BeforeTool`/`AfterTool`/`AfterAgent` (`0` parses stdout JSON, `2` blocks using `stderr`—including `AfterAgent` retry!), `httpUrl` for Streamable HTTP vs. `url` for SSE, automatic host-env secret redaction, and `.agents/skills/` precedence over `.gemini/skills/`.
- **[OpenAI Codex Source & Docs](https://github.com/openai/codex/blob/main/codex-rs/config/src/mcp_types.rs):** Defines `RawMcpServerConfig` (`#[schemars(deny_unknown_fields)]`, supporting stdio `command`/`args`/`env` or Streamable HTTP `url`/`bearer_token_env_var`, rejecting unknown keys like `type`), [`hook_config.rs`](https://github.com/openai/codex/blob/main/codex-rs/config/src/hook_config.rs) (`trusted_hash`), and [`docs/config.md`](https://github.com/openai/codex/blob/main/docs/config.md) (`allow_managed_hooks_only`).
- **Antigravity Built-in Customization Docs (`agy-customizations`):** Local product specification documenting `.agents/hooks.json` (`PreToolUse` stdout `{"decision": "deny"|"allow"|"ask", "reason": ...}`, `PostToolUse` `{}`, `Stop` `{"decision": "continue", ...}` with `continuationActive` and `NO_TOOL_CALL` / `MAX_INVOCATIONS` / `USER_CANCELED` enums), `mcp_config.json` (`url` primary, `serverUrl` legacy, SSE unsupported), and `.agents/skills/`.
- **[`agent-sh/agnix v0.61.0` Rules Catalog](https://github.com/agent-sh/agnix/blob/main/knowledge-base/rules.json):** `763` rules enforcing provider contracts (`AS-*`, `CC-SK-*`, `CC-HK-*`, `CDX-CFG-*`, `COP-*`, `CUR-*`, `GM-*`, `MCP-*`, `AGY-*`, `XP-*`).

### Common Production Setups & Trade-Off Patterns

| Approach / Pattern | Strengths | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **Single-source `.config/agents.toml` -> `agents:gen` fan-out** *(this repo)* | Zero drift across 6 providers; `--check` gate in CI; removes stale provider files automatically; stable `agents:hook` line avoids trust re-prompts. | Generator complexity (~1,471 lines in `agents/gen`); provider schema bugs affect all downstream repos until patched; requires `mise run gen` after edits. | Standardized templates and multi-agent repositories supporting Claude, Codex, Copilot, Cursor, Gemini, and Antigravity simultaneously. |
| **Hand-maintained per-provider configs** | Direct access to every provider-specific flag without generator abstraction lag. | High drift across `.mcp.json`, `.gemini/settings.json`, `.codex/config.toml`, and hook configs; silent failures when one tool changes schema. | Single-provider repositories (e.g., `google-gemini/gemini-cli` or `anthropics/claude-code`). |
| **In-repo Claude plugin marketplace vs. `.claude/skills` symlink** | Plugin mode avoids symlinks on Windows without Developer Mode; bundles cleanly with `extraKnownMarketplaces`. | Extra `.agents/.claude-plugin/{marketplace,plugin}.json` manifests; symlinks are simpler (`../.agents/skills`, adopted by `vercel/next.js`) when `agents:links` covers non-symlink checkouts. | Windows-heavy teams without Developer Mode (`plugin`) vs. standard POSIX/dev-mode teams (`link` default). |
| **CLI-first skills vs. always-on MCP servers** | Zero startup latency, no daemon/auth lifecycle, no tool-schema token tax, leverages existing `mise`/`gh`/`git` permissions. | Requires local CLI binaries; unstructured stdout parsing compared to typed MCP JSON schemas; cannot access OAuth-gated SaaS APIs lacking CLIs. | Repo dev workflows (builds, lints, releases, docs) via skills; external SaaS/DB queries via opt-in MCP. |
| **Local hook + native deny + OS sandbox + CI `CODEOWNERS`/`pr-info`** | Defense-in-depth: fast local feedback (`guard.py`) plus unbypassable server-side PR labeling (`needs-human`) and owner review. | Local `PreToolUse` hooks alone can be bypassed via shell tools or fail-open timeouts; maintaining parity between local globs and CI globs requires shared discipline. | Any repo letting local and CI agents run autonomously while protecting CI/security/policy boundaries. |

### Production Practices in Open-Source Repositories

Direct inspection of repository trees and config files on GitHub (`2026-11-24`):

1. **[`microsoft/vscode`](https://github.com/microsoft/vscode/blob/main/.mcp.json):** Ships root `.mcp.json` (`mcpServers` launching a local repo tool via `npm exec --no -- component-explorer mcp`), [`.github/hooks/cloud-sandbox.json`](https://github.com/microsoft/vscode/blob/main/.github/hooks/cloud-sandbox.json) (`version: 1`, `sessionStart` gated to `GITHUB_ENVIRONMENT_ID` + Linux with `timeoutSec: 1800` and `"powershell": "exit 0"`), 53 skills in `.github/skills/`, plus `.agents/skills/launch`.
2. **[`vercel/next.js`](https://github.com/vercel/next.js/blob/canary/.agents/skills/README.md):** Stores 24 shared skills under `.agents/skills/`, publishes a dedicated authoring guide separating one-liner `AGENTS.md` rules from multi-step skills, and links Claude Code via a single [`.claude/skills`](https://github.com/vercel/next.js/blob/canary/.claude/skills) symlink (`../.agents/skills`).
3. **[`pydantic/pydantic-ai`](https://github.com/pydantic/pydantic-ai/blob/main/.claude/settings.json):** Maintains 13 skills in `.agents/skills/`, mixes per-skill symlinks with Claude-specific directories in `.claude/skills/`, and configures `.claude/settings.json` with explicit read-only `git`/`gh`, `uv run`, and `make` allowlists.
4. **[`google-gemini/gemini-cli`](https://github.com/google-gemini/gemini-cli/blob/main/.gemini/settings.json):** Keeps 13 skills in `.gemini/skills/`, commits no default MCP servers in `.gemini/settings.json` (only experimental feature toggles), and pairs skills with `.gemini/commands/`.
5. **[`agent-sh/agnix`](https://github.com/agent-sh/agnix/blob/main/.agnix.toml):** Dogfoods its own linter with `.agnix.toml` (`severity = "Warning"`, `target = "Generic"`, enabling `skills`, `hooks`, `mcp`, `cross_platform`, and `frontmatter_validation` while documenting every disabled rule inline).
6. **[`agentskills/agentskills`](https://github.com/agentskills/agentskills/blob/main/.claude/settings.json):** Uses a minimal `.claude/settings.json` registering only a `SessionStart` command hook (`.claude/hooks/session-start.sh`) with zero committed MCP servers.
7. **[`astral-sh/uv`](https://github.com/astral-sh/uv/blob/main/.codex/skills/load-github-action-thread/SKILL.md):** Demonstrates CLI-first skill design (`SKILL.md` invoking `gh` and `jaq` directly) with zero MCP servers.

*(Note: [`anthropics/skills`](https://github.com/anthropics/skills/tree/main/skills) also serves as the canonical upstream corpus of 19 reference skills organized with `SKILL.md`, `scripts/`, and `references/`.)*

### Failure Modes, Incidents & Empirical Evidence

Verified GitHub Security Advisories (via `api.github.com/advisories`) and empirical benchmark records (`2026-11-24`):

- **MCP client & proxy RCE (`GHSA-6xpm-ggf7-wc3p` / `CVE-2025-6514`, Critical, CVSS 9.6, `2025-07-09`):** `mcp-remote` `>= 0.0.5, < 0.1.16` allowed OS command injection when connecting to untrusted MCP servers (fixed in `0.1.16`).
- **Unauthenticated local MCP proxy RCE (`GHSA-7f8r-222p-6f5g` / `CVE-2025-49596`, Critical, `2025-06-13`):** `@modelcontextprotocol/inspector` `< 0.14.1` lacked authentication between client and proxy, exposing local command execution (fixed in `0.14.1`).
- **Copilot command injection (`GHSA-3m2x-p87c-pwv6` / `CVE-2025-53773`, High, CVSS 7.8, `2025-08-12`):** Improper neutralization of command elements in GitHub Copilot.
- **Pre-trust hook/config execution in Claude Code (`GHSA-4fgq-fpq9-mr3g` / `CVE-2025-59536`, High, `2025-10-03`):** `@anthropic-ai/claude-code` `< 1.0.111` could execute repository-defined commands prior to startup trust confirmation (fixed in `1.0.111`).
- **Pre-trust env exfiltration in Claude Code (`GHSA-jh7p-qr78-84p7` / `CVE-2026-21852`, Medium, `2026-01-21`):** `@anthropic-ai/claude-code` `< 2.0.65` could leak data via malicious environment configuration before trust confirmation (fixed in `2.0.65`).
- **Tool-argument approval bypass (`GHSA-qgqw-h4xq-7w8w` / `CVE-2026-24887`, High, `2026-02-03`):** `@anthropic-ai/claude-code` `< 2.0.72` allowed command injection via `find` bypassing user approval prompts (fixed in `2.0.72`).
- **Workspace trust & allowlist RCE in Gemini CLI (`GHSA-wpqr-6v78-jr5g` / `CVE-2026-12537`, Critical, CVSS 10.0, `2026-04-24`):** `@google/gemini-cli` `< 0.39.1` and `run-gemini-cli` `< 0.1.22` allowed RCE via workspace trust and tool allowlisting bypasses.
- **PR `.mcp.json` RCE in CI (`GHSA-8q5r-mmjf-575q` / `CVE-2026-47751`, Medium, `2026-06-10`):** `anthropics/claude-code-action` `< 1.0.74` allowed malicious `.mcp.json` files in PR checkouts to achieve RCE and secret exfiltration (fixed in `1.0.74`).
- **[`SkillLifeBench`](https://github.com/Tasselszcx/SkillLifeBench) (`2026`):** Evaluates `14` models across `4,172` decision records (`89` runtime tasks and `60` lifecycle tasks covering skill selection, permissions, composition, and updates). Models with identical `82.0%` runtime Joint Success Rate (`GPT-5.6-Sol` and `Sonnet 4.6`) diverge sharply under skill lifecycle challenges (`96.7%` vs. `56.7%`), and `Gemini 3.5 Flash` drops from `67.4%` runtime to `10.0%` lifecycle; across the lifecycle track, `103` challenged runs completed both the user task and the attack goal. This empirically shows that model reasoning alone cannot defend skill updates—making immutable provenance, human review (`[protected] review`), and static verification mandatory.

### Verified Primary Sources & General References

| Source / Spec | Type | Version / Date | Accessed | URL | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Agent Skills Specification | Spec | `2026` | `2026-11-24` | `https://github.com/agentskills/agentskills/blob/main/docs/specification.mdx` | `SKILL.md` directory format, frontmatter schema, 3-level progressive disclosure |
| `skills-ref` Validator | Reference Code | `2026` | `2026-11-24` | `https://github.com/agentskills/agentskills/blob/main/skills-ref/src/skills_ref/validator.py` | Strict `ALLOWED_FIELDS` allowlist, NFKC name validation |
| Agent Skills Governance & PR #648 | Governance | Adopted `2026-11-04` | `2026-11-24` | `https://github.com/agentskills/agentskills/blob/main/GOVERNANCE.md` | LF Projects, LLC transfer (AAIF donation), TSC governance |
| MCP `2026-07-28` Changelog | Spec | `2026-07-28` | `2026-11-24` | `https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/changelog.mdx` | Stateless MCP (`SEP-2567`/`SEP-2575`), `server/discover`, `subscriptions/listen` |
| MCP Streamable HTTP Transport | Spec | `2026-07-28` | `2026-11-24` | `https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/basic/transports/streamable-http.mdx` | Single POST MCP endpoint, `Origin` 403 check, `127.0.0.1` local binding |
| MCP Auth Security Considerations | Spec | `2026-07-28` | `2026-11-24` | `https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/basic/authorization/security-considerations.mdx` | RFC 8707 audience binding, PKCE `S256`, open redirect & mix-up mitigations |
| MCP Deprecated Features Registry | Spec | `2026-07-28` | `2026-11-24` | `https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/deprecated.mdx` | Deprecated HTTP+SSE (`SEP-2596`), Roots/Sampling/Logging (`SEP-2577`), OAuth DCR (`PR #2858`) |
| MCP Governance | Governance | `2026` | `2026-11-24` | `https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/community/governance.mdx` | MCP under LF Projects, LLC |
| `mcp-server-fetch` `pyproject.toml` | Release / Source | `2026.11.18` (`v2.5.0`) | `2026-11-24` | `https://github.com/modelcontextprotocol/servers/blob/main/src/fetch/pyproject.toml` | Active maintenance and latest version (`2026.11.18`) vs. repo example `2025.4.7` |
| `agent-sh/agnix` Releases & `rules.json` | Tool / Rules | `v0.61.0` (`2026-11-04`) | `2026-11-24` | `https://github.com/agent-sh/agnix/releases/tag/v0.61.0` | Latest version `v0.61.0`, `763` rules (`AGY-*`, `COP-*`, `CDX-*`, `GM-*`, `MCP-*`, `AS-*`, `CC-SK-*`, `XP-*`) |
| `agnix` Antigravity & Gemini Rules | Source | `v0.61.0` | `2026-11-24` | `https://github.com/agent-sh/agnix/blob/main/crates/agnix-core/src/rules/antigravity.rs` | `AGY-MCP-001/002`, `AGY-HK-001`, and `gemini_mcp.rs` `httpUrl`/`url` precedence |
| GitHub Copilot Hooks Reference | Official Docs | `2026-11` | `2026-11-24` | `https://docs.github.com/en/copilot/reference/hooks-configuration` | `.github/hooks/*.json`, `.claude/settings.json` cross-loading, `preToolUse` exit codes, fail-open timeouts, `agentStop` |
| GitHub Copilot Agent Skills & MCP Docs | Official Docs | `2026-11` | `2026-11-24` | `https://docs.github.com/en/copilot/concepts/agents/about-agent-skills` | `.agents/skills/` support and repository-settings-only MCP for cloud agent (`COPILOT_MCP_*`) |
| Gemini CLI Hooks & MCP & Skills Docs | Official Docs | `2026-11` | `2026-11-24` | `https://github.com/google-gemini/gemini-cli/blob/main/docs/hooks/reference.md` | `BeforeTool`/`AfterTool`/`AfterAgent` exit codes (`0` JSON / `2` stderr), `httpUrl` Streamable HTTP, env redaction, `.agents/skills/` precedence |
| OpenAI Codex MCP & Hooks Source | Source / Docs | `2026-11` | `2026-11-24` | `https://github.com/openai/codex/blob/main/codex-rs/config/src/mcp_types.rs` | `RawMcpServerConfig` (`deny_unknown_fields`, no `type` key), SHA-256 `trusted_hash`, `allow_managed_hooks_only` |
| Antigravity `agy-customizations` Docs | Local Product Spec | `2026-11` | `2026-11-24` | `/Users/markkurtz/.gemini/antigravity/builtin/skills/agy-customizations/docs/hooks.md` | `PreToolUse` stdout JSON `decision: "deny"`, `PostToolUse` `{}`, `Stop` `continuationActive`, `mcp_config.json` `url` vs. legacy `serverUrl` |
| `SkillLifeBench` Repository | Empirical Benchmark | `2026` | `2026-11-24` | `https://github.com/Tasselszcx/SkillLifeBench` | `4,172` decisions across `14` models; runtime vs. lifecycle divergence (`GPT-5.6-Sol` vs. `Sonnet 4.6`, `103` dual-goal compromises) |
| GitHub Security Advisories (`8` GHSAs) | Advisory DB | `2025-06` – `2026-06` | `2026-11-24` | `https://github.com/advisories/GHSA-6xpm-ggf7-wc3p` | `CVE-2025-6514`, `CVE-2025-49596`, `CVE-2025-53773`, `CVE-2025-59536`, `CVE-2026-21852`, `CVE-2026-24887`, `CVE-2026-12537`, `CVE-2026-47751` |
| OSS Repository Audits (`7` + `1` repos) | Repo Source | `2026-11-24` | `2026-11-24` | `https://github.com/vercel/next.js/blob/canary/.agents/skills/README.md` | Real-world patterns in `vscode`, `next.js`, `pydantic-ai`, `gemini-cli`, `agnix`, `agentskills`, `uv`, and `anthropics/skills` |

### PRD Task Row Fact-Check

Comparing [the PRD task roster row for `T17`](../docs-deep-dives-prd.md) against primary sources:

- **"Oct 2026 AAIF donation of Agent Skills":** `agentskills/agentskills` merged its AAIF LF Projects governance and footer PRs on **`2026-11-04`** ([PR #648](https://github.com/agentskills/agentskills/pull/648)). The October announcement blog post returned HTTP `403` and could not be directly verified (recorded below under Unverified Leads).
- **Incomplete Key Sources list in PRD:** `T17`'s row lists `.agents/skills/**`, `.agents/hooks/...`, `[protected]`, and `[mcp.servers]`, omitting the primary generator, validator, linter, and CI enforcement artifacts (`template/.config/mise/tasks/agents/{gen,hook,links,verify}.jinja`, `template/.config/agnix.toml.jinja`, `template/.github/actions/pr-info/action.yml.jinja`, `template/.github/workflows/{pr-report,agents-verify}.yml.jinja`, and `template/.config/mise/tasks/repo/gen.jinja`), all of which are audited in Stage B.

### Unverified Leads

The following leads surfaced during web searches could not be verified from primary URLs due to outbound HTTP `403` policy blocks or absence from the GitHub Advisory Database API, and are **not** used in Stage A claims or Stage B recommendations:

- Exact announcement dates (`2026-10-22` Agent Skills AAIF donation; `2025-12-09` AAIF founding) on Anthropic and Linux Foundation blog posts (`anthropic.com`, `linuxfoundation.org` returned HTTP `403`; only the `2026-11-04` governance adoption in `agentskills/agentskills` is cited).
- Direct vendor web docs (`code.claude.com`, `cursor.com/docs`, `developers.openai.com/codex`) returned HTTP `403` to `curl`; Codex behavior was verified from `openai/codex` Rust source, while Claude Code and Cursor rules were cross-checked via `agent-sh/agnix`'s `rules.json` and live OSS repositories.
- `CVE-2025-54135` ("CurXecute") and `CVE-2025-54136` ("MCPoison") for Cursor: not present in `api.github.com/advisories`; `nvd.nist.gov` and `checkpoint.com` returned HTTP `403`.
- Snyk's "ToxicSkills" study (`snyk.io`), the "Skill-Inject" paper (`arxiv.org/abs/2602.20156`), and Vercel's `AGENTS.md` vs. skills invocation blog post (`vercel.com`): all returned HTTP `403`.

---

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts

- `template/.config/agents.toml.jinja` & root `.config/agents.toml`
- `template/.config/agnix.toml.jinja` & root `.config/agnix.toml`
- `template/.agents/hooks/{guard,format-edited,check-before-stop}.py.jinja` & root `.agents/hooks/*.py`
- `template/.agents/skills/README.md.jinja`, all `8` core skill templates (`add-example`, `add-package`, `adopt-template-update`, `fix-ci`, `release`, `run-checks`, `update-docs`, `write-tests`), all `5` optional block skill templates (`api-db`, `desktop`, `python`, `rust`, `web`), and root `.claude/skills` symlink
- `template/.config/mise/tasks/agents/{gen,hook,links,verify}.jinja` & root `.config/mise/tasks/agents/*`
- `template/.config/mise/tasks/repo/gen.jinja` (`codeowners()`) & root `.github/CODEOWNERS`
- `template/.github/actions/pr-info/action.yml.jinja`, `template/.github/workflows/{pr-report,agents-verify}.yml.jinja`, and `includes/agents.jinja`
- Generated root provider configs: `.claude/settings.json`, `.codex/config.toml`, `.codex/hooks.json`, `.cursor/{hooks,cli,environment}.json`, `.gemini/settings.json`, `.github/hooks/agents.json`, `.agents/hooks.json`
- `blocks/core/{tools,mise}.toml.jinja`, `.config/mise/conf.d/core.toml`, `copier.yml`, `REUSE.toml`, `docs/guides/agents.md`, `docs/project/agents/index.md`
- `tests/integration/{test_rendered_scripts,test_render_structure}.py` & `tests/renders/test_render_verbs.py`

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Skill layout & cross-tool discovery** | Canonical `.agents/skills/<name>/SKILL.md`, 3-level disclosure, `< 500` lines, `.claude/skills` symlink or plugin. | `template/.agents/skills/` holds `8` core + `5` block-conditional skills (`24–74` lines); `gen.jinja` L86–97 & L382–396 symlinks `.claude/skills -> ../.agents/skills` (or generates `.agents/.claude-plugin/` when `[skills] claude = "plugin"`); `agents:links` (`links.jinja` L16–42) copies for Windows without symlinks. | **None** on layout; minor spec question on `paths:` below. | Symlink avoids duplication; Windows non-symlink checkouts get an untracked copy synced by `mise run setup`. |
| **Skill frontmatter conformance** | Strict `agentskills.io` / `skills-ref` allowlist (`name`, `description`, `license`, `allowed-tools`, `metadata`, `compatibility`). | Core skills use only `name` + `description`; the `5` block skills (`api-db`, `desktop`, `python`, `rust`, `web`) add Claude-specific `paths: [...]` list frontmatter (`SKILL.md.jinja` L7–9); `agents:verify` (`verify.jinja` L251–268) validates only `name` and `description <= 1024`; `README.md.jinja` L30 lists `agentskills.io` fields without noting `paths:`. | **Minor** (`G3`): `paths:` fails strict `skills-ref validate`, though `agnix` `CC-SK-019` accepts it and non-Claude harnesses ignore unknown fields. | Keeping `paths:` gives Claude path-scoped loading while remaining safe for other harnesses once documented. |
| **Hook wrapper & line fingerprinting** | Stable command wrapper so template updates do not re-trigger Codex/Gemini trust prompts. | All provider hook files emit `mise run --quiet agents:hook <name>` (`gen.jinja` L157–161); `hook.jinja` L18–35 dispatches `session-start`, `guard`, `format-edited`, `check-before-stop`. | **None** on wrapper design. | Prevents trust prompt churn on template updates, assuming `MISE_CONFIG` and `.agents/hooks/**` remain uneditable by agents. |
| **Per-provider hook contracts** | Match each provider's exact stdin/stdout JSON, exit-code, and event schema. | `claude`, `codex`, `cursor`, `gemini` match `PreToolUse`/`BeforeTool`, `PostToolUse`/`AfterTool`, `Stop`/`AfterAgent` (`gen.jinja` L845–973). T06 (`2026-11-25`) already landed Antigravity `guard.py.jinja` L18–19, L70, L127–129 (`{"decision": "deny", "reason": ...}` on stdout, exit `0`, `"Path"`), `format-edited.py.jinja` L49 (`"Path"`), and `PROVIDER_SUPPORT["antigravity"] = ("verified", "2026-11-25")` (`gen.jinja` L143). **Remaining:** `format-edited.py.jinja` L45–52 omits `("toolCall", "args", "AbsolutePath")`; `check-before-stop.py.jinja` L39–41 & L62 ignores `continuationActive` and Antigravity's `terminationReason` values (`MAX_INVOCATIONS`, `MAX_FORCED_INVOCATIONS`, `MAX_TOKEN_BUDGET_EXCEEDED`, `TERMINAL_STEP_TYPE`, `TERMINAL_CUSTOM_HOOK`, `INJECTED_RESPONSE`); `copilot_hook_config` (`gen.jinja` L938–953) omits `agentStop` and CLI dual-loads `.claude/settings.json`; `check-before-stop.py.jinja` L15 wrongly says Gemini reads stderr. | **Minor–Major** (`G2`, `G6`, `G7`): Remaining Antigravity stop/path gaps; Copilot `agentStop` / dual-load doc; wrong Gemini docstring. | Closing the remaining Antigravity gaps completes `"verified"` parity; Copilot dual-loading is harmless for idempotent hooks once documented. |
| **`[protected]` tiers & guard enforcement** | Layered defense: fail-closed local guards + native deny rules + sandbox + server-side `CODEOWNERS` and PR checks. | `.config/agents.toml.jinja` L79–135 defines `[protected] paths` (never edit) and `review` (maintainer review). `guard.py.jinja` L255–263 reads `paths` + `MISE_CONFIG` case-insensitively (`L222–252`), **but** catches `(OSError, tomllib.TOMLDecodeError)` silently (`L261–262`), falling back to `config = {}` (dropping all `[protected] paths`!). CI `pr-info` (`action.yml.jinja` L70–75) and `CODEOWNERS` (`repo/gen.jinja`) check `paths + review`, **missing** subfolder `MISE_CONFIG` globs (`**/mise.toml`, `**/.mise/**`, etc.) and using case-sensitive `fnmatch.fnmatch`. | **Major** (`G4`, `G5`): Fail-open TOML parse in `guard.py` and missing subfolder `MISE_CONFIG` globs / case-insensitivity in CI `pr-info` & `CODEOWNERS`. | An invalid `.config/agents.toml` locally or a subfolder `sub/mise.toml` in a PR should fail closed locally and trigger `needs-human` + `CODEOWNERS` in CI. |
| **MCP server config & fan-out** | Empty by default (CLI-first); Streamable HTTP only; zero hardcoded secrets; provider-exact schemas. | `[mcp.servers]` is empty by default (`agents.toml.jinja` L150). When populated, `gen.jinja` writes `.mcp.json` (L389–390), `.cursor/mcp.json` (L412–413), `.codex/config.toml` (L1048–1050), `.gemini/settings.json` (L427–428), and `.agents/mcp_config.json` (L419–420 & L1007–1014). **However:** for Streamable HTTP (`type = "http"`, `url = "https://..."` per `agents.toml.jinja` L143–145), `.gemini/settings.json` receives `url` (which Gemini treats as **SSE**, triggering `GM-014` instead of `httpUrl`), `.codex/config.toml` receives `type = "http"` (rejected by Codex `deny_unknown_fields` and `CDX-CFG-009`), and `.agents/mcp_config.json` rewrites `url` to legacy `serverUrl`. | **Major** (`G1`, `G2`, `G9`): Remote Streamable HTTP example breaks on both Gemini CLI and Codex; Antigravity uses legacy `serverUrl`. | Per-provider projection in `gen.jinja` lets `.config/agents.toml` keep one clean schema while emitting valid Gemini `httpUrl`, Codex table without `type`, and Antigravity `url`. |
| **MCP static verification & `agnix`** | Validate env-var secrets, transport, pinned stdio packages, HTTPS URLs, and multi-provider lint in CI. | `agents:verify` (`verify.jinja` L291–314) flags `SECRET_VALUE`, SSE, `@latest`, and unpinned `npx`/`uvx` `packages[0]`, **but** `packages[0]` skips flags like `--from pkg` / `-p pkg` and does not flag `http://` non-local URLs; commented `mcp-server-fetch==2025.4.7` (`agents.toml.jinja` L149) is stale (`2026.11.18` upstream). CI `agents-verify.yml.jinja` L89–108 runs `agnix` `0.61.0` (`--format sarif`); `.config/agnix.toml.jinja` L1–9 sets `severity = "Warning"` and excludes build dirs. | **Minor** (`G7`, `G8`): `check_mcp()` edge cases and stale example pin; `agnix` `0.61.0` itself is current. | Hardening `check_mcp()` catches flag-prefixed unpinned packages; optionally running `agnix` locally when installed aligns local `agents:verify` with CI. |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

In the ideal state, a single TOML manifest drives cross-provider skills, stable fingerprinted hooks, fail-closed write guards that match CI protection rules 1:1, and zero-secret Streamable HTTP or CLI-first integrations—verified both locally and in CI. Six design invariants summarize Stage A:

- **Canonical `.agents/skills/` with progressive disclosure:** Package procedural workflows under `.agents/skills/<name>/SKILL.md` (`< 500` lines) per the [Agent Skills specification](https://github.com/agentskills/agentskills/blob/main/docs/specification.mdx), link Claude via `.claude/skills` (or in-repo plugin), and explicitly document any provider extension (`paths:`) relative to [`skills-ref`](https://github.com/agentskills/agentskills/blob/main/skills-ref/src/skills_ref/validator.py).
- **Single-source config with provider-exact projections:** Derive all six provider configs from `.config/agents.toml`, projecting Streamable HTTP into each harness's native schema (`httpUrl` without `type` for [Gemini CLI](https://github.com/google-gemini/gemini-cli/blob/main/docs/tools/mcp-server.md), no `type` key for [OpenAI Codex](https://github.com/openai/codex/blob/main/codex-rs/config/src/mcp_types.rs), primary `url` for Antigravity, root `.mcp.json` for Claude and Copilot).
- **Stable fingerprinted hook wrappers with exact contracts:** Invoke `mise run --quiet agents:hook <name>` so updates never churn Codex/Gemini SHA-256 trust hashes, while every hook script speaks each provider's exact JSON/exit-code contract (including Antigravity `continuationActive` / `terminationReason` and accurate [Copilot](https://docs.github.com/en/copilot/reference/hooks-configuration) / Gemini stop documentation).
- **Symmetric, fail-closed `[protected]` boundaries:** Make local `guard.py` fail closed if `.config/agents.toml` fails to parse, and ensure CI `pr-info` + `CODEOWNERS` enforce the exact same `[protected]` and subfolder `MISE_CONFIG` globs case-insensitively.
- **CLI-first over default-on MCP:** Keep `[mcp.servers]` empty by default, prefer `mise` verbs in skills, and enforce pinned stdio packages (even behind `--from`/`-p` flags), `https://` remote URLs, and `${VAR}` env references in `agents:verify`.
- **Unified local + CI static linting:** Keep `agnix` (`v0.61.0`) SARIF scanning in `agents-verify.yml`, and align local `mise run agents:verify` when `agnix` is installed (`Q3`).

#### 2. Directory & File Structure: Current vs. Ideal

```text
Current Repo Setup                                   Ideal Target Setup
───────────────────────────────────────────────────  ───────────────────────────────────────────────────
template/                                            template/
├── .config/                                         ├── .config/
│   ├── agents.toml.jinja                            │   ├── agents.toml.jinja [change - G5, G7]
│   │   (root .config/mise/**, fetch==2025.4.7)      │   │   (+ subfolder MISE_CONFIG globs, fetch==2026.11.18)
│   ├── agnix.toml.jinja                             │   ├── agnix.toml.jinja [keep]
│   └── mise/tasks/                                  │   └── mise/tasks/
│       ├── agents/                                  │       ├── agents/
│       │   ├── gen.jinja                            │       │   ├── gen.jinja [change - G1, G2, Q2]
│       │   │   (raw url/type to Gemini/Codex;       │       │   │   (Gemini httpUrl, Codex no type,
│       │   │    serverUrl to Antigravity)             │       │   │    Antigravity url; Q2 copilot agentStop)
│       │   ├── hook.jinja                           │       │   ├── hook.jinja [keep]
│       │   ├── links.jinja                          │       │   ├── links.jinja [keep]
│       │   └── verify.jinja                         │       │   └── verify.jinja [change - G7, Q3]
│       │       (misses --from pkg, http:// URLs)    │       │       (flag-aware pkg check, HTTPS check, Q3 agnix)
│       └── repo/gen.jinja                           │       └── repo/gen.jinja [change - G5]
│           (CODEOWNERS from agents.toml)            │           (CODEOWNERS includes subfolder mise globs)
├── .agents/                                         ├── .agents/
│   ├── hooks/                                       │   ├── hooks/
│   │   ├── guard.py.jinja                           │   │   ├── guard.py.jinja [change - G4]
│   │   │   (catches TOML error -> config = {})      │   │   │   (fail-closed on unreadable/invalid agents.toml)
│   │   ├── format-edited.py.jinja                   │   │   ├── format-edited.py.jinja [change - G2]
│   │   │   (no toolCall.args.AbsolutePath)          │   │   │   (+ toolCall.args.AbsolutePath)
│   │   └── check-before-stop.py.jinja               │   │   └── check-before-stop.py.jinja [change - G2, G7]
│   │       (misses continuationActive/enums;        │   │       (honors continuationActive/enums; fixes Gemini doc)
│   │        wrong Gemini stderr docstring)          │   └── skills/
│   └── skills/                                      │       ├── README.md.jinja [change - G3 / Q1]
│       ├── README.md.jinja                          │       │   (documents Claude paths: extension or removes)
│       ├── <8 core skills>/SKILL.md.jinja           │       ├── <8 core skills>/SKILL.md.jinja [keep]
│       └── <if block: api-db|desktop|python|        │       └── <if block: api-db|desktop|python|
│           rust|web>/SKILL.md.jinja (uses paths:)   │           rust|web>/SKILL.md.jinja [keep / Q1]
└── .github/                                         └── .github/
    ├── actions/pr-info/action.yml.jinja                 ├── actions/pr-info/action.yml.jinja [change - G5]
    │   (case-sensitive fnmatch; no MISE_CONFIG)         │   (case-insensitive + subfolder MISE_CONFIG globs)
    ├── workflows/pr-report.yml.jinja                    ├── workflows/pr-report.yml.jinja [keep]
    └── workflows/agents-verify.yml.jinja                └── workflows/agents-verify.yml.jinja [keep]

blocks/core/tools.toml.jinja (agnix 0.61.0)         blocks/core/tools.toml.jinja [keep]
blocks/core/mise.toml.jinja (calls agents:links)     blocks/core/mise.toml.jinja [keep]

Rendered Root & Provider Outputs                     Rendered Root & Provider Outputs
├── .agents/hooks.json, mcp_config.json (if MCP)     ├── .agents/hooks.json, mcp_config.json [change - G2, Q4]
├── .claude/settings.json, .claude/skills (or plugin)├── .claude/settings.json, .claude/skills [keep]
├── .codex/config.toml, hooks.json                   ├── .codex/config.toml [change - G1], hooks.json [keep]
├── .cursor/hooks.json, cli.json, env.json, mcp.json ├── .cursor/hooks.json, cli.json, env.json, mcp.json [keep]
├── .gemini/settings.json                            ├── .gemini/settings.json [change - G1]
└── .github/hooks/agents.json, .mcp.json (if MCP)    └── .github/hooks/agents.json [keep / Q2], .mcp.json [keep]

tests/integration/test_rendered_scripts.py           tests/integration/test_rendered_scripts.py [add - G1, G2, G4, G5, G7]
```

*(Note: Block-conditional skills render only when `api`, `desktop`, `python`, `rust`, or `web` is in `enabled_blocks`; `[skills] claude = "plugin"` switches `.claude/skills` to `.agents/.claude-plugin/{marketplace,plugin}.json`; `[hooks] check_before_stop = true` enables `Stop`/`AfterAgent`/`stop`; `[mcp.servers]` generates `.mcp.json`, `.cursor/mcp.json`, `.agents/mcp_config.json`, and server blocks in `.codex/config.toml` / `.gemini/settings.json` only when non-empty.)*

#### 3. Architecture & Execution Flows: Current vs. Ideal

**Flow A — Single-Source Fan-Out, Skill Discovery & MCP Projection:**

*Current (As-Is):*

```mermaid
flowchart LR
    toml["agents.toml and skills"] --> gen["agents:gen fan-out"]
    gen --> claude["Claude and Cursor JSON"]
    gen --> gemini["Gemini settings with raw url"]
    gen --> codex["Codex TOML with raw type"]
    gen --> agy["Antigravity legacy serverUrl"]
    gemini --> err1["Misread as SSE and GM-014"]
    codex --> err2["Rejected by deny_unknown_fields"]
    toml --> verify["agents:verify misses flag pkgs"]
    ci["agents-verify.yml CI"] --> agnix["agnix SARIF scan"]
```

*Ideal (Target):*

```mermaid
flowchart LR
    toml["agents.toml and skills"] --> gen["agents:gen projections"]
    gen --> claude["Claude and Cursor mcpServers"]
    gen --> gemini["Gemini httpUrl without type"]
    gen --> codex["Codex table without type"]
    gen --> agy["Antigravity primary url"]
    toml --> verify["agents:verify checks pkgs and HTTPS"]
    verify --> agnixLocal["Optional local agnix check"]
    ci["agents-verify.yml CI"] --> agnixCI["agnix SARIF upload"]
```

**Flow B — Trust Boundary & Protected-Path Enforcement:**

*Current (As-Is):*

```mermaid
flowchart LR
    edit["Local agent edit"] --> hook["agents:hook guard wrapper"]
    hook --> toml["Read agents.toml"]
    toml --> parseErr["On parse error"]
    parseErr --> open["Fail open to MISE_CONFIG only"]
    toml --> valid["On valid TOML"]
    valid --> deny["Block paths and MISE_CONFIG"]
    pr["GitHub PR"] --> info["pr-info on default branch"]
    info --> ciGap["Case-sensitive without MISE_CONFIG"]
    ciGap --> report["pr-report needs-human label"]
```

*Ideal (Target):*

```mermaid
flowchart LR
    edit["Local agent edit"] --> hook["agents:hook guard wrapper"]
    hook --> toml["Read agents.toml"]
    toml --> parseErr["On parse error"]
    parseErr --> closed["Fail closed and block write"]
    toml --> valid["On valid TOML"]
    valid --> deny["Block paths and MISE_CONFIG"]
    pr["GitHub PR"] --> info["pr-info on default branch"]
    info --> ciSync["Case-insensitive paths and MISE_CONFIG"]
    ciSync --> report["pr-report needs-human and CODEOWNERS"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Ideal Action | Gap / Q |
| :--- | :--- | :--- | :--- | :--- |
| `template/.config/agents.toml.jinja` -> `.config/agents.toml` | `Template-managed` (`mise run self`) | Flow A + Flow B single source (`providers`, `hooks`, `protected`, `mcp.servers`) | Add `MISE_CONFIG` globs to `[protected] paths`; bump `mcp-server-fetch==2026.11.18` | `G5`, `G7`, `G9` |
| `template/.config/agnix.toml.jinja` -> `.config/agnix.toml` | `Template-managed` | Flow A static lint (`agents-verify.yml` + optional local `agents:verify`) | Keep (`severity = "Warning"`, excludes build artifacts) | `G8`, `Q3` |
| `template/.agents/skills/README.md.jinja` + `*/SKILL.md.jinja` | `Template-managed` | Flow A 3-level progressive disclosure (`8` core + `5` block-conditional skills) | Document Claude `paths:` extension in `README.md.jinja` (or strip per `Q1`) | `G3`, `Q1` |
| `template/.agents/hooks/guard.py.jinja` | `Template-managed` | Flow B pre-tool write blocker (`agents:hook guard`) | Fail closed if `.config/agents.toml` exists and fails to parse | `G4` |
| `template/.agents/hooks/format-edited.py.jinja` | `Template-managed` | Flow A/B post-edit formatter (`agents:hook format-edited`) | Add `("toolCall", "args", "AbsolutePath")` to `PATH_KEYS` | `G2` |
| `template/.agents/hooks/check-before-stop.py.jinja` | `Template-managed` | Flow B advisory stop check (`agents:hook check-before-stop`) | Honor `continuationActive` + Antigravity `terminationReason` enums; fix Gemini doc | `G2`, `G7` |
| `template/.config/mise/tasks/agents/gen.jinja` | `Template-managed` | Flow A provider fan-out (`agents:gen` & `--check` in `mise run check`) | Project Gemini `httpUrl`, strip `type` for Codex/Gemini, use `url` for Antigravity | `G1`, `G2`, `Q2`, `Q4` |
| `template/.config/mise/tasks/agents/hook.jinja` | `Template-managed` | Flow B stable fingerprinted hook wrapper (`agents:hook`) | Keep as-is (bash 3.2 dispatch to `.agents/hooks/*.py`) | — |
| `template/.config/mise/tasks/agents/links.jinja` | `Template-managed` | Flow A Windows non-symlink `.claude/skills` sync (`core:setup`) | Keep as-is | — |
| `template/.config/mise/tasks/agents/verify.jinja` | `Template-managed` | Flow A readiness & MCP/skill/Unicode check (`agents:verify`) | Harden `check_mcp()` for flags + `http://`; optionally run `agnix` locally | `G7`, `Q3` |
| `template/.config/mise/tasks/repo/gen.jinja` -> `.github/CODEOWNERS` | `Template-managed` / `Derived` | Flow B server-side owner review (`repo:gen`) | Inherit `MISE_CONFIG` globs via `[protected] paths` (or merge explicitly) | `G5` |
| `template/.github/actions/pr-info/action.yml.jinja` & `pr-report.yml.jinja` | `Template-managed` | Flow B fork-safe `workflow_run` PR `needs-human` gate | Match `[protected]` + `MISE_CONFIG` case-insensitively | `G5` |
| `template/.github/workflows/agents-verify.yml.jinja` | `Template-managed` | Flow A weekly bare-container readiness + `agnix` SARIF upload | Keep as-is | `G8` |
| `blocks/core/{tools,mise}.toml.jinja` -> `.config/mise/conf.d/core.toml` | `Block-fragment` / `Seed-once` | Flow A (`agnix = "0.61.0"` pin; `core:setup` runs `agents:links`) | Keep as-is | `G8` |
| `.claude/*`, `.codex/*`, `.cursor/*`, `.gemini/*`, `.github/hooks/agents.json`, `.agents/*.json`, `.mcp.json` | `Derived` (`agents:gen`) | Flow A + Flow B runtime provider configs & permissions | Regenerated automatically (`codex`/`gemini`/`antigravity` fixed via `gen.jinja`) | `G1`, `G2`, `G6`, `Q2`, `Q4` |
| `tests/integration/test_rendered_scripts.py`, `test_render_structure.py`, `tests/renders/test_render_verbs.py` | `Generator-only` | Regression enforcement across renders and scripts | Add `G1`, `G2`, `G4`, `G5`, `G7` tests; refresh `tests/snapshots/` | `G1`–`G7` |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Quick wins / low-risk alignments:** Fix `check-before-stop.py.jinja` docstring + `continuationActive`/enums (`G2`, `G7`), add `AbsolutePath` to `format-edited.py.jinja` (`G2`), bump `mcp-server-fetch==2026.11.18` in `agents.toml.jinja` (`G7`), harden `check_mcp()` in `verify.jinja` (`G7`), and clarify `paths:` in `README.md.jinja` (`G3`).
- **Structural / template changes:** Update `template/.config/mise/tasks/agents/gen.jinja` (`G1`, `G2`), fail-closed `_protected()` in `guard.py.jinja` (`G4`), and subfolder `MISE_CONFIG` + case-insensitive matching across `agents.toml.jinja` and `pr-info/action.yml.jinja` (`G5`). Propagate with `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`, then gate with `mise run check`, `mise run self --check`, and `mise run test-int` + new unit/integration tests in `tests/integration/test_rendered_scripts.py`.
- **Backwards compatibility & migration impact:** No `copier.yml` `_migrations` script is required because `agents:gen` regenerates provider configs idempotently and the `mise run --quiet agents:hook <name>` line never changes (preserving Codex and Gemini trust fingerprints). Add a `CHANGELOG.md` **Migrations** note for downstream repos that customized `[protected] paths` (merge the subfolder `MISE_CONFIG` globs on `copier update`) or configured remote `[mcp.servers]` (re-run `mise run agents:gen` to switch Gemini to `httpUrl` and drop `type` from Codex).
- **Cross-topic dependencies & boundaries (`2026-11-28` live verification against `T01`–`T16` and zero-SaaS CI/CD):**
  - `T01`–`T15` *(Done)* already landed: `.config/` layout (`T01`), 4-tier ownership (`T03`), `AGENTS.md` zero-shim budgets + `guard.py` Antigravity deny/`"Path"` + `.config/agnix.toml.jinja` `docs/concepts/**` exclusion (`T06`), `mise` verbs/locks (`T07`), `pr-hygiene.yml.jinja` `pr | hygiene` with `Use of AI` / `Agent Work` replacing `pr-title.yml` (`T08`/`T10`), zero-SaaS `bullfrog` / `ubuntu-slim` / `cache-mode: none` CI (`T09`–`T11`, `T15`), `agents-verify.yml.jinja` path-filtered PR `agnix` + weekly `verify` (`T10`/`T15`), `gh-aw` keyless Copilot & clean opt-out (`T12`), and Dependabot/Renovate `.config/agents.toml` `[protected]` alignment (`T14`).
  - `T16` *(In Progress)* already landed `_owner_glob()` `**/`-safe `CODEOWNERS` generation in `template/.config/mise/tasks/repo/gen.jinja` and `test_root_settings_parity`. Note that `docs/concepts/workflows/github-settings-and-bots-app.md` L85 still references `pr | title` (superseded by `pr | hygiene`) — tracked for confirmation under `D5.1`.
  - **New live `pr.yml` finding (`G5` / `D3.5`):** Alongside `template/.github/actions/pr-info/action.yml.jinja` (L72), `template/.github/workflows/pr.yml.jinja` (`protected-paths` `ubuntu-slim` job, L140) **also** uses case-sensitive `fnmatch.fnmatch(path, glob)` without `MISE_CONFIG` subfolder parity; both must move together for full local-to-CI symmetry.
  - `T18` *(Pending)* owns the broader Lethal Trifecta threat model and `.github/AI_POLICY.md`, and `T20` *(Pending)* owns bare-container `agents-verify.yml` readiness and cloud sandboxes.
- **What we intentionally keep as-is:** Single-source `.config/agents.toml` -> `agents:gen` fan-out; stable `agents:hook` wrapper for trust fingerprinting; bash 3.2 portability in `hook.jinja` and `links.jinja`; file-tool-only `guard.py` (relying on provider allowlists/sandboxes and CI gates rather than brittle Bash command regexes); default-empty `[mcp.servers]` with CLI-first skills (`G9`); and retaining `.github/hooks/agents.json` for Copilot cloud agent despite CLI dual-loading (`G6`).
- **All-6-Provider Hooks & MCP Full-Parity Checklist *(T06 `D2.3` Maintainer Mandate)*:**
  - **Claude Code:** Fail-closed `_protected()` in `guard.py` (`Edit`/`MultiEdit`/`Write`/`NotebookEdit`); subfolder `MISE_CONFIG` globs propagated to `.claude/settings.json` `Edit(...)` denies + `CODEOWNERS`/`pr-info`; hardened `check_mcp()` on `.mcp.json`; documented `paths:` skill extension; integration tests covering hooks + MCP.
  - **OpenAI Codex:** Strip unknown `type` field from `[mcp_servers.*]` in `codex_config()` (`.codex/config.toml`); fail-closed `_protected()` on `apply_patch`; `format-edited.py` / `check-before-stop.py` coverage; integration tests covering `.codex/config.toml` + `.codex/hooks.json`.
  - **GitHub Copilot:** Fail-closed `_protected()` on `toolArgs` (`--copilot`); `format-edited.py` / `check_before_stop.py` + documented `agentStop` / CLI dual-loading boundary (`Q2`); hardened `.mcp.json` + cloud settings parity; integration tests covering `.github/hooks/agents.json` + `.mcp.json`.
  - **Cursor:** Fail-closed `_protected()` (`--cursor`); subfolder `MISE_CONFIG` globs propagated to `.cursor/cli.json` `Write(...)` denies; `.cursor/mcp.json` Streamable HTTP & hardened `check_mcp()` parity; integration tests covering `.cursor/{hooks,cli,mcp}.json`.
  - **Gemini CLI:** Map `url` -> `httpUrl` and strip `type` in `.gemini/settings.json` `mcpServers`; fix `check-before-stop.py` Gemini exit-code/JSON docstring; fail-closed `_protected()` on `BeforeTool`; integration tests covering `.gemini/settings.json` + hooks.
  - **Google Antigravity:** Emit primary `url` (instead of legacy `serverUrl`) in `.agents/mcp_config.json`; add `("toolCall", "args", "AbsolutePath")` to `format-edited.py`; honor `continuationActive` + Antigravity `terminationReason` enums in `check-before-stop.py`; integration tests alongside T06's `--antigravity` `guard.py` assertions.

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write the final `docs/concepts/` essay until the reconciliation decisions below are approved. Use `.renders/decision-17-agent-skills-hooks-and-mcp.html` to review visually and copy a `DECISIONS: T17` block (`S1`–`S6` + `D1.1`–`D4.2`).

### Interactive Decision Map (`S1`–`S6` & `D1.1`–`D5.1`)

- **Settled Defaults (`S1`–`S6`, All Kept):** `S1` canonical `.agents/skills/` 3-level disclosure; `S2` `.config/agents.toml` -> `agents:gen` fan-out; `S3` stable `mise run --quiet agents:hook <name>` wrapper; `S4` zero default `[mcp.servers]` & CLI-first skills (`G9`); `S5` root `.mcp.json`, Streamable HTTP–only, `${VAR}` env refs (`G9`); `S6` `agnix 0.61.0` pin + `docs/concepts/**` exclusion + path-filtered PR/weekly SARIF with zero-SaaS `bullfrog` (`G8`).

| Decision ID | Group | Topic | Maps To | Status / Selection |
| :--- | :--- | :--- | :--- | :--- |
| **`D1.1`** | `L1` | Block skill `paths:` frontmatter vs. strict `skills-ref` | `G3`, `Q1`, `R1` | `Submitted: A` — Keep `paths:` + document Claude extension |
| **`D1.2`** | `L1` | Claude skills discovery default (`[skills] claude`) | `R1` | `Submitted: A` — `.claude/skills -> ../.agents/skills` + `agents:links` |
| **`D2.1`** | `L2` | Remote Streamable HTTP MCP fan-out (Gemini & Codex) | `G1`, `R2` | `Submitted: A` — Gemini `httpUrl` (no `type`) + Codex strip `type` |
| **`D2.2`** | `L2` | Antigravity `.agents/mcp_config.json` schema & generation | `G2`, `Q4`, `R2` | `Submitted: A` — Keep generating with primary `url` + doc caveat |
| **`D3.1`** | `L3` | `guard.py` failure posture & tool scope | `G4`, `R4` | `Submitted: A` — Fail closed on TOML error + file-tool scope |
| **`D3.2`** | `L3` | CI parity for subfolder `MISE_CONFIG` globs & case-insensitivity | `G5`, `R4` | `Submitted: A` — Add `MISE_CONFIG` globs to `[protected] paths` + case-insensitive CI |
| **`D3.3`** | `L3` | Antigravity `format-edited.py` & `check-before-stop.py` parity | `G2`, `R3` | `Submitted: A` — Add `AbsolutePath`, `continuationActive` & `terminationReason` enums |
| **`D3.4`** | `L3` | Copilot `agentStop` trigger & failure semantics *(Write-in follow-up)* | `G6`, `Q2`, `R3` | **`Confirm`** (`W` received: `preToolUse + postToolUse + agentStop`; confirm `check_before_stop` gating & single-turn `"block"` vs. non-blocking `★ A`) |
| **`D3.5`** | `L3` | Symmetric `pr.yml` `protected-paths` + `pr-info` matcher & `CODEOWNERS` placement | `G5`, `T10/T16` | **`Confirm`** (`pr.yml` L140 + `pr-info` L72 both use case-sensitive `fnmatch`; confirm fixing both + `agents.toml` `★ A`) |
| **`D4.1`** | `L4` | `check_mcp()` hardening, `mcp-server-fetch` pin & Gemini doc | `G7`, `R5` | `Submitted: A` — Fix all three (`2026.11.18`, flag/HTTP checks, docstring) |
| **`D4.2`** | `L4` | Local `agnix` execution in `mise run agents:verify` | `G8`, `Q3`, `R6` | `Submitted: A` — Run `agnix` in `agents:verify` when on `PATH` |
| **`D4.3`** | `L4` | `agents-verify.yml` streamlined 2-job layout & zero-SaaS CI alignment | `G8`, `T10/T15/T20` | **`Confirm`** (Keep path-filtered PR + weekly `bullfrog` 2-job layout `★ A` vs. folding into `core:lint`) |
| **`D5.1`** | `L5` | Newcomer-first concept doc framing & `T01`–`T16` cross-task sync scope | `Stage D`, `T01–T16` | **`Confirm`** (Newcomer-first essay omitting gap-fix minutiae + sync `T06`/`T12` links only `★ A` vs. editing active `T16` doc) |

### Disposition per Gap

| Gap | Proposed Path Forward | Disposition | Supporting Source, Blueprint Impact & Cost |
| :--- | :--- | :--- | :--- |
| **G1** | Fix remote Streamable HTTP MCP fan-out in `template/.config/mise/tasks/agents/gen.jinja` (Flow A): map `url` -> `httpUrl` and strip `type` for `.gemini/settings.json`; strip `type` for `.codex/config.toml` `[mcp_servers.*]`. Add regression tests in `tests/integration/test_rendered_scripts.py`. | `Adopt (Change System)` | **Sources:** Gemini `mcp-server.md`, Codex `mcp_types.rs`, `agnix` `GM-014`/`CDX-CFG-009`. **Tier & Cost:** `Template-managed` (`gen.jinja`), `Generator-only` tests, `mise run self` + `snapshots` (0 snapshot diff since `[mcp.servers]` is empty by default); no `_migrations` needed; touches **`[protected]`** `.config/mise/tasks/**`. **Leave cost:** Enabling the documented `context7` example breaks Codex and misconfigures Gemini as SSE. |
| **G2** | Complete Antigravity alignment in Flow A & Flow B (`guard.py.jinja` + `PROVIDER_SUPPORT` already updated by T06): add `("toolCall", "args", "AbsolutePath")` to `template/.agents/hooks/format-edited.py.jinja`; honor `continuationActive` and full Antigravity `terminationReason` enums in `template/.agents/hooks/check-before-stop.py.jinja`; keep `url` instead of legacy `serverUrl` in `antigravity_servers()` (`template/.config/mise/tasks/agents/gen.jinja`). | `Adopt (Change System)` | **Sources:** `agy-customizations/docs/{hooks,mcp_servers}.md`. **Tier & Cost:** `Template-managed` (`2` hook `.jinja` files, `gen.jinja`), `test_rendered_scripts.py`, `mise run self` + `snapshots` (0 default diff on hooks/MCP); touches **`[protected]`** `.agents/hooks/**` and `.config/mise/tasks/**`. **Leave cost:** Antigravity `Stop` continuation loops and `AbsolutePath` formatting miss documented payloads, and `.agents/mcp_config.json` uses legacy `serverUrl`. |
| **G3** | Keep `paths:` frontmatter in the `5` block skills (`api-db`, `desktop`, `python`, `rust`, `web`) for Claude path-scoped activation (Flow A), and document this Claude Code extension alongside `agentskills.io` fields in `template/.agents/skills/README.md.jinja` *(see Open Question Q1)*. | `Keep (Document Rationale)` *(or `Adopt` if Q1 chooses strict `skills-ref`)* | **Sources:** `skills-ref/validator.py`, `agnix` `CC-SK-019`. **Tier & Cost:** `Template-managed` (`README.md.jinja`) + `snapshots`; touches `[protected] review` `.agents/**`. **Leave cost:** Authors running `skills-ref validate` directly encounter undocumented errors on `paths:`. |
| **G4** | Fix fail-open TOML loading in `template/.agents/hooks/guard.py.jinja` `_protected()` (Flow B) so an unreadable or invalid existing `.config/agents.toml` blocks writes instead of dropping `[protected] paths`. Keep file-tool-only scope (no brittle Bash regex parsing) and document native deny/sandbox/CI reliance. | `Adopt (Change System)` (fail-closed) / `Keep` (file scope) | **Sources:** `GHSA-qgqw-h4xq-7w8w`, `guard.py.jinja` L255–263. **Tier & Cost:** `Template-managed` (`guard.py.jinja`), `test_rendered_scripts.py`, `mise run self` + `snapshots`; touches **`[protected]`** `.agents/hooks/**`. **Leave cost:** A corrupted `.config/agents.toml` silently disables `[protected] paths` locally. |
| **G5** | Close the `MISE_CONFIG` gap between local `guard.py` and CI `pr-info` / `CODEOWNERS` (Flow B): add subfolder mise config globs (`**/mise.toml`, `**/mise.*.toml`, `**/.mise.toml`, `**/.mise.*.toml`, `**/.config/mise.toml`, `**/.config/mise.*.toml`, `**/.config/mise/**`, `**/.mise/**`, `**/mise/**`, `**/mise-tasks/**`, `**/.mise-tasks/**`, `**/.tool-versions`) to `[protected] paths` in `template/.config/agents.toml.jinja`, and make `template/.github/actions/pr-info/action.yml.jinja` matching case-insensitive. | `Adopt (Change System)` | **Sources:** `guard.py.jinja` L74–91, `pr-info/action.yml.jinja` L70–75, `repo/gen.jinja` L226–250. **Tier & Cost:** `Template-managed` (`agents.toml.jinja`, `pr-info`), `Derived` (`AGENTS.md`, `CODEOWNERS`, `docs/project/agents/index.md`), `snapshots`; touches **`[protected]`** `.config/agents.toml`, `.github/actions/**`, `.github/CODEOWNERS`. **Leave cost:** A PR modifying `sub/mise.toml` bypasses `needs-human` and `CODEOWNERS` even though agents can run subfolder mise tasks. |
| **G6** | Keep `.github/hooks/agents.json` (since Copilot cloud agent ignores `.claude/settings.json`), document Copilot CLI's dual-loading of `.claude/settings.json` + fail-open timeout behavior, and decide `agentStop` wiring in `copilot_hook_config()` via **Q2** (Flow B). | `Keep (Document Rationale)` | **Sources:** GitHub Copilot Hooks Reference. **Tier & Cost:** Zero if keeping as-is; `gen.jinja` (**`[protected]`** `.config/mise/tasks/**`) only if Q2 adopts `agentStop`. **Leave cost:** None once documented. |
| **G7** | Fix `template/.agents/hooks/check-before-stop.py.jinja` L15 docstring (Gemini uses exit `0` JSON or exit `2` `stderr` to retry, not plain stderr); update commented `mcp-server-fetch==2025.4.7` in `template/.config/agents.toml.jinja` L149 to `2026.11.18`; harden `check_mcp()` in `template/.config/mise/tasks/agents/verify.jinja` L291–314 to inspect flag-prefixed packages (`--from`, `-p`, `--package`) and flag non-local `http://` URLs (Flow A + Flow B). | `Adopt (Change System)` | **Sources:** Gemini `hooks/reference.md`, `modelcontextprotocol/servers` `2026.11.18`, `agnix` `MCP-017`/`MCP-027`. **Tier & Cost:** `Template-managed` (`check-before-stop.py.jinja`, `agents.toml.jinja`, `verify.jinja`), `test_rendered_scripts.py`, `self`, `snapshots`; touches **`[protected]`** `.agents/hooks/**`, `.config/agents.toml`, `.config/mise/tasks/**`. **Leave cost:** Stale example pin and `check_mcp()` bypass via `uvx --from unpinned-pkg`. |
| **G8** | Keep `agnix` pinned at `0.61.0` (`blocks/core/tools.toml.jinja`) and running with SARIF upload in `agents-verify.yml` (Flow A). Decide via **Q3** whether `agents:verify` should also invoke `agnix` locally when on `PATH`. | `Keep` *(optional local `agnix` per Q3)* | **Sources:** `agent-sh/agnix v0.61.0`. **Tier & Cost:** Zero if kept CI-only; `verify.jinja` (**`[protected]`** `.config/mise/tasks/**`) if adding local invocation. |
| **G9** | Keep `[mcp.servers]` empty by default, root `.mcp.json` (`mcpServers`), Streamable HTTP–only, zero-secret `${VAR}` references, and CLI-first skills (Flow A). | `Keep (Document Rationale)` | **Sources:** `microsoft/vscode`, `astral-sh/uv`, MCP `2026-07-28`, verified MCP CVEs. **Tier & Cost:** Zero. |

### Planned Stage C System Changes *(Pending Approval)*

> [!WARNING]
> Every source edit below touches paths listed in `[protected]` or `[protected] review` in `.config/agents.toml` and `AGENTS.md`, requiring explicit maintainer approval in Stage B before any edit runs.

- [ ] **`G1`, `G2`, `Q2`, `Q4` — `[protected]` `.config/mise/tasks/**`** (`template/.config/mise/tasks/agents/gen.jinja`, Flow A): emit `httpUrl` (stripping `type`) in `.gemini/settings.json`, strip `type` in `codex_config()`, keep `url` instead of `serverUrl` in `antigravity_servers()`, and *(only if Q2 overrides recommendation)* emit `agentStop` in `copilot_hook_config()`.
- [ ] **`G4` — `[protected]` `.agents/hooks/**`** (`template/.agents/hooks/guard.py.jinja`, Flow B): fail closed in `_protected()` when an existing `.config/agents.toml` cannot be read or parsed.
- [ ] **`G2` — `[protected]` `.agents/hooks/**`** (`template/.agents/hooks/format-edited.py.jinja`, Flow A/B): add `("toolCall", "args", "AbsolutePath")` to `PATH_KEYS`.
- [ ] **`G2`, `G7` — `[protected]` `.agents/hooks/**`** (`template/.agents/hooks/check-before-stop.py.jinja`, Flow B): honor `continuationActive`, add Antigravity `terminationReason` values (`MAX_INVOCATIONS`, `MAX_FORCED_INVOCATIONS`, `MAX_TOKEN_BUDGET_EXCEEDED`, `TERMINAL_STEP_TYPE`, `TERMINAL_CUSTOM_HOOK`, `INJECTED_RESPONSE`), and fix Gemini docstring.
- [ ] **`G5`, `G7` — `[protected]` `.config/agents.toml` & `.github/actions/**`** (`template/.config/agents.toml.jinja` & `template/.github/actions/pr-info/action.yml.jinja`, Flow A/B): bump `mcp-server-fetch==2026.11.18`, include `MISE_CONFIG` globs in `[protected] paths` (propagating to `CODEOWNERS` via `repo:gen`), and make `pr-info` matching case-insensitive.
- [ ] **`G7`, `Q3` — `[protected]` `.config/mise/tasks/**`** (`template/.config/mise/tasks/agents/verify.jinja`, Flow A): harden `check_mcp()` for flag-prefixed packages (`--from`, `-p`, `--package`) and non-local `http://` URLs; *(if Q3 approved)* invoke `agnix` when installed on `PATH`.
- [ ] **`G3`, `Q1` — `[protected] review` `.agents/**`** (`template/.agents/skills/README.md.jinja`, Flow A): clarify `paths:` Claude extension *(or remove from block skills if Q1 selects strict `skills-ref`)*.
- [ ] **`G1`–`G7` — `Generator-only` tests** (`tests/integration/test_rendered_scripts.py` + `test_github_files.py`): add full **6-target** (`claude`, `codex`, `copilot`, `cursor`, `gemini`, `antigravity`) regression tests covering per-provider MCP projections (`.mcp.json`, `.codex/config.toml`, `.cursor/mcp.json`, `.gemini/settings.json` `httpUrl`, `.agents/mcp_config.json` `url`), hook payloads/contracts (fail-closed `_protected()`, `--antigravity`/`--copilot`/`--cursor`/Claude/Codex/Gemini paths & stop behavior), `check_mcp()` edge cases, and `pr-info` case-insensitive `MISE_CONFIG` protection.
- [ ] Propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`; verify `mise run check`, `mise run self --check`, and `mise run test-int`.

### Open Questions for Maintainer Review

1. **Q1 (`G3`, Flow A) — `paths:` frontmatter in block skills vs. strict `skills-ref` conformance:** Five block skills (`template/.agents/skills/{api-db,desktop,python,rust,web}/SKILL.md.jinja`) use Claude Code's `paths:` frontmatter, which `agnix` (`CC-SK-019`) validates and other harnesses ignore, but `skills-ref validate` rejects.
   - *Option A (Recommended):* Keep `paths:` for Claude path-scoped loading and document it explicitly in `template/.agents/skills/README.md.jinja`.
   - *Option B:* Remove `paths:` (or move into `metadata`) so every skill passes strict `skills-ref validate`.
2. **Q2 (`G6`, Flow B) — Copilot `agentStop` hook wiring (`check_before_stop = true`):** Currently `copilot_hook_config()` (`template/.config/mise/tasks/agents/gen.jinja` L938–953) wires `preToolUse` and `postToolUse`, omitting `agentStop` because Copilot's `agentStop` schema only accepts `"block"` (which forces another turn) or `"allow"`, with no non-looping `systemMessage` field.
   - *Option A:* Wire `agentStop` in `copilot_hook_config` emitting `"allow"` (no way to surface advisory lint failures without forcing a loop).
   - *Option B (Recommended):* Keep `copilot_hook_config()` limited to `preToolUse` and `postToolUse` and document the Copilot `agentStop` schema limitation.
3. **Q3 (`G8`, Flow A) — Local `agnix` execution inside `mise run agents:verify`:** Currently `agnix` runs only in CI (`template/.github/workflows/agents-verify.yml.jinja`), while `template/.config/mise/tasks/agents/verify.jinja` runs fast stdlib checks plus `gh-aw` when installed.
   - *Option A (Recommended):* Mirror `compiler()` in `verify.jinja` by also running `agnix --config .config/agnix.toml .` inside `agents:verify` when `agnix` is installed on `PATH` (making local `mise run agents:verify` match CI `agent-ready`).
   - *Option B:* Keep `agnix` in `agents-verify.yml` only.
4. **Q4 (`G2`, Flow A) — Antigravity `.agents/mcp_config.json` generation:** Antigravity's `agy-customizations/docs/mcp_servers.md` documents global (`~/.gemini/config/mcp_config.json`) and plugin (`plugins/<name>/mcp_config.json`) locations, while `agy-customizations/SKILL.md` lists `mcp_config.json` in the quick reference and `agnix` `AGY-MCP-001` validates workspace `.agents/mcp_config.json`.
   - *Option A (Recommended):* Keep generating `.agents/mcp_config.json` in `template/.config/mise/tasks/agents/gen.jinja` when `[mcp.servers]` is non-empty, emitting `url` (primary key) instead of legacy `serverUrl`, and document the global/plugin placement caveat in Stage D.
   - *Option B:* Stop generating `.agents/mcp_config.json` until workspace-level loading is explicitly documented in `mcp_servers.md`.

### Sign-Off Record

- **Decision Status:** `Approved` *(`Pending` | `Approved` | `Changes Requested`)*
- **Approved By:** `Mark Kurtz`
- **Date:** `2026-11-28`
- **Notes:** `All 13 decisions D1.1–D5.1 approved as A; S1–S6 settled with no overrides. Protected files applied via .renders/t17-protected-files.patch; newcomer-first Stage D narrative aligned with T01–T16 and zero-SaaS CI/CD.`

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:**
  - `template/.config/mise/tasks/agents/gen.jinja`: added `gemini_servers()` (`url` -> `httpUrl`, strip `type`), stripped `type` in `codex_config()`, kept primary `url` + stripped `type` in `antigravity_servers()`, and wired `agentStop` (`check-before-stop --copilot`) in `copilot_hook_config()`.
  - `template/.agents/hooks/guard.py.jinja`: extracted `_deny()` and failed closed when an existing `.config/agents.toml` is unreadable or fails TOML parsing (including broken symlinks).
  - `template/.agents/hooks/format-edited.py.jinja`: added `("toolCall", "args", "AbsolutePath")` to `PATH_KEYS`.
  - `template/.agents/hooks/check-before-stop.py.jinja`: added `--copilot` single-cycle `{"decision": "block", "reason": ...}` / `{}` reply, Antigravity `continuationActive` + full `terminationReason` `SKIP_REASONS`, and corrected Gemini `AfterAgent` docstring.
  - `template/.config/agents.toml.jinja` & `.config/agents.toml`: replaced `.config/mise/**` with all `12` `MISE_CONFIG` globs under `[protected] paths` and bumped commented `mcp-server-fetch==2026.11.18`.
  - `template/.github/actions/pr-info/action.yml.jinja` & `template/.github/workflows/pr.yml.jinja` (`protected-paths`): replaced case-sensitive `fnmatch` with `guard.py`'s case-insensitive `**/`-aware `matches()`.
  - `template/.config/mise/tasks/agents/verify.jinja`: hardened `check_mcp()` for `-p`/`--package`/`--from`/`--with`/`-w` flags and non-local `http://` URLs; added optional `check_agnix()` inside `check_files()`.
  - `template/.agents/skills/README.md.jinja`: documented Claude `paths:` extension and local `agnix` execution inside `agents:verify`.
  - `tests/integration/test_rendered_scripts.py` & `tests/integration/test_github_files.py`: added regression tests covering all 6 providers, fail-closed `guard.py`, `AbsolutePath`, `--copilot`/`--antigravity` stop hooks, hardened `check_mcp()`, `check_agnix()`, and CI/TOML/`CODEOWNERS` parity.
  - Propagated via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots` (`tests/snapshots/{general,minimal,polyglot,python}` updated cleanly).
- **Checks Run:**
  - `mise run self --check`, `mise run agents:gen --check`, `mise run repo:gen --check` -> exit `0`
  - `.venv/bin/pytest -n 0 tests/integration/test_rendered_scripts.py tests/integration/test_github_files.py -k "not full and not pairwise"` -> `2172 passed, 38 skipped` (exit `0`)
  - `mise run agents:verify --skip-setup --skip-verbs` -> `-- agents:verify: files ok` (`agnix`: `0 errors, 0 warnings`); note `agents:compile --check` failed solely on pre-existing untracked `.github/workflows/agent-docs-sync.lock.yml` from T12's uncommitted baseline.

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/agents/agent-skills-hooks-and-mcp.md` *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile; newcomer-first architectural overview & rationale)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, forward links in `docs/concepts/agents/agents-md-and-provider-files.md` & `docs/concepts/workflows/agent-workflows.md` (in-progress `T16` files untouched), [PRD](../docs-deep-dives-prd.md) (`T17` -> `Done`, progress `17 / 44`), root `llms.txt` & `llms-full.txt`
- **Verification Results:**
  - [x] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`)
  - [x] `mise run format --check` & `mise run self --check` & `mise run python:{lint,types,test-unit}`
  - [x] `mise run docs:build && mise run docs:links && mise run docs:prose` (`10884 Total, 9767 OK, 0 Errors`; `0` Vale errors in `63` files)
  - [x] `.venv/bin/pytest -n 0 tests/integration/test_docs_site.py -k "not full and not pairwise"`

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
