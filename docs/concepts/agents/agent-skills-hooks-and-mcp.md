---
title: "Agent Skills, Lifecycle Hooks, Guardrails and MCP"
description: "How markurtz/hello-agentic packages on-demand agent skills, runs fingerprinted lifecycle hooks across six coding tools, layers local and CI write boundaries, and keeps external MCP servers opt-in."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Agent Skills, Lifecycle Hooks, Guardrails and MCP

A root `AGENTS.md` file tells coding agents *what* conventions a repository expects, but prose alone breaks down as soon as workflows grow complex or security matters. Stuffing multi-step playbooks into startup instructions wastes tokens on every turn, asking an agent politely not to edit workflows or leak `.env` secrets fails under prompt injection, and wiring always-on third-party servers expands both context cost and attack surface.

`markurtz/hello-agentic` pairs lean root instructions with three complementary layers managed from `.config/agents.toml`:

- **On-demand skills instead of bloated prompts:** Task runbooks live once under `.agents/skills/` with progressive three-level disclosure so agents read step-by-step procedures only when needed.
- **Deterministic hooks behind stable commands:** Lifecycle scripts handle pre-write blocking, post-edit formatting, and optional stop checks across six harnesses without changing the command string tools fingerprint for trust.
- **CLI-first tooling with opt-in, zero-secret MCP:** Existing repository CLIs cover day-to-day workflows cleanly, while external MCP integrations remain opt-in, Streamable HTTP–first, pinned, and statically linted.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Newcomers, contributors, platform engineers, and teams looking to understand the architecture, reuse parts of it in another repository, or extend skills, hooks, and MCP locally.
> - **Core Surface:** `.agents/skills/`, `.agents/hooks/`, `.config/agents.toml`, `.config/agnix.toml`, `.config/mise/tasks/agents/*`, `.github/workflows/{pr,pr-report,agents-verify}.yml`, and `.github/CODEOWNERS`.
> - **Standards:** [Agent Skills Specification](https://github.com/agentskills/agentskills/blob/main/docs/specification.mdx) (under [LF Projects governance](https://github.com/agentskills/agentskills/blob/main/GOVERNANCE.md)), [MCP `2026-07-28` Specification](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/changelog.mdx), and [`agent-sh/agnix`](https://github.com/agent-sh/agnix) (`v0.61.0`).

## Why Prose Rules and Always-On Integrations Fail

Four recurring failure modes motivate separating procedural playbooks, enforcement hooks, protected boundaries, and external tool servers:

- **Context bloat and instruction drift:** Every line loaded at session start competes with actual code for reasoning budget. Moving task procedures into lazy-loaded `.agents/skills/` mirrors modern open-source practice—used across [`vercel/next.js`](https://github.com/vercel/next.js/blob/canary/.agents/skills/README.md) and [`astral-sh/uv`](https://github.com/astral-sh/uv/blob/main/.codex/skills/load-github-action-thread/SKILL.md)—so agents see short descriptions first and load full guides only when a task matches.
- **Model judgment alone cannot guard lifecycle changes:** Across 4,172 evaluation records in [`SkillLifeBench`](https://github.com/Tasselszcx/SkillLifeBench), models scoring identically (`82.0%`) on normal runtime tasks diverged sharply (`96.7%` vs. `56.7%`) under skill lifecycle challenges, with 103 challenged runs executing attacker goals alongside user tasks. Security-sensitive paths need deterministic enforcement rather than advisory guidance.
- **Unprotected workspace configs invite pre-trust execution:** Recent advisories—including pre-trust command execution in Claude Code ([`GHSA-4fgq-fpq9-mr3g`](https://github.com/advisories/GHSA-4fgq-fpq9-mr3g)), workspace trust and allowlist bypasses in Gemini CLI ([`GHSA-wpqr-6v78-jr5g`](https://github.com/advisories/GHSA-wpqr-6v78-jr5g)), and pull-request `.mcp.json` RCE in CI ([`GHSA-8q5r-mmjf-575q`](https://github.com/advisories/GHSA-8q5r-mmjf-575q))—demonstrate that agent config files, hooks, and MCP manifests are executable security boundaries.
- **Harnesses speak incompatible config and hook schemas:** Providers diverge on skill discovery folders, hook stdin/stdout contracts, trust hashing (such as OpenAI Codex's SHA-256 [`hook_config.rs`](https://github.com/openai/codex/blob/main/codex-rs/config/src/hook_config.rs)), and MCP transport fields. Hand-maintaining six config trees invites silent runtime breakage whenever one client tightens validation.

> [!WARNING]
> **Local Hooks Are Guardrails, Not the Whole Security Boundary**
> File-edit pre-tool hooks catch accidental or injected edits early on a developer workstation, yet arbitrary shell commands and fail-open hook timeouts (documented in [GitHub Copilot hooks](https://docs.github.com/en/copilot/reference/hooks-configuration)) can bypass a single local check. Every protected boundary must pair local hooks and native permission rules with server-side pull-request checks and `CODEOWNERS` enforcement.

## How the Four Layers Fit Together

One declarative manifest (`.config/agents.toml`) drives skill discovery, provider hook wrappers, protected-path globs, and opt-in MCP projections via `mise run agents:gen`, while `mise run agents:verify` and CI validate every generated file:

```mermaid
flowchart LR
    cfg["agents.toml and skills"] --> gen["agents:gen fan-out"]
    gen --> skills["Shared .agents/skills"]
    gen --> hooks["Stable agents:hook wrappers"]
    gen --> deny["Provider denies and MCP configs"]
    hooks --> guard["guard.py fails closed on edits"]
    guard --> ci["Symmetric CI pr.yml and CODEOWNERS"]
    deny --> verify["agents:verify and CI agnix lint"]
```

### 1. On-Demand Agent Skills (`.agents/skills/`)

Every repeatable workflow—running repository checks, writing tests, updating docs, adding a package, or diagnosing CI—lives in `.agents/skills/<name>/SKILL.md` using three-level progressive disclosure:

1. **Discovery (`name` + `description`):** Agents scan brief metadata upfront (`description <= 1024` characters describing when the skill applies).
2. **Activation (`SKILL.md` body under `500` lines):** Loaded only when triggered, pointing agents to stable `mise run <verb>` commands rather than brittle tool flags or provider-specific slash syntax.
3. **Reference (`references/` or sibling Markdown):** Optional deep material fetched on demand without cluttering initial context.

Because Codex, Copilot, Cursor, [Gemini CLI](https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/skills.md), and Antigravity all discover `.agents/skills/` natively, only Claude Code needs a bridge. By default `[skills] claude = "link"` maintains a relative `.claude/skills -> ../.agents/skills` symlink (with `mise run agents:links` copying files during setup on Windows hosts without symlink support), while `[skills] claude = "plugin"` switches cleanly to an in-repo plugin marketplace under `.agents/.claude-plugin/`. Block-specific skills (`python`, `rust`, `web`, `api-db`, `desktop`) also use Claude Code's `paths:` frontmatter extension for automatic file scoping; `agnix` validates it cleanly and non-Claude harnesses ignore unknown fields (while upstream [`skills-ref`](https://github.com/agentskills/agentskills/blob/main/skills-ref/src/skills_ref/validator.py) flags keys outside its core six-field schema).

### 2. Deterministic Lifecycle Hooks Behind Stable Wrappers

Repositories that wire script bodies directly into provider hook configs trigger constant workspace trust prompts whenever a template update tweaks a Python helper. Instead, `agents:gen` points every enabled provider to one unchanging command string:

```text
mise run --quiet agents:hook <name>
```

Because `hook.jinja` runs portably under macOS Bash 3.2 and dispatches straight to `.agents/hooks/`, maintainers can evolve hook logic without churning Codex or Gemini SHA-256 trust fingerprints. Four hook roles span local and cloud sessions:

- **`session-start` (`setup_on_start`):** Ensures pinned developer tools are ready cleanly when local sessions begin.
- **`guard.py` (`guard`):** Inspects file-writing tool payloads (`Edit`, `Write`, `apply_patch`, `toolArgs`, `Path` / `TargetFile` / `AbsolutePath`) and denies writes to protected files before disk mutation.
- **`format-edited.py` (`format_on_edit`):** Formats only the files an agent actually wrote via `mise run format` without failing the turn.
- **`check-before-stop.py` (`check_before_stop`, opt-in):** Runs `mise run check:fast` when an agent finishes a normal turn, returning each harness's native stop contract—`systemMessage` for Claude, Codex, and [Gemini CLI `AfterAgent`](https://github.com/google-gemini/gemini-cli/blob/main/docs/hooks/reference.md); stderr for Cursor; `{"decision": "stop", "reason": ...}` (respecting `continuationActive` and termination enums) for Antigravity; and single-cycle `{"decision": "block", "reason": ...}` (respecting `stop_hook_active`) for GitHub Copilot's `agentStop` alongside `preToolUse` and `postToolUse` in `.github/hooks/agents.json`.

*(Because Copilot's local CLI also reads `.claude/settings.json` while its cloud agent reads only `.github/hooks/*.json`, emitting idempotent wrapper hooks in `.github/hooks/agents.json` protects cloud sessions without harming local CLI runs.)*

### 3. Defense-in-Depth Protected Boundaries (`[protected]`)

`.config/agents.toml` splits sensitive repository files into two tiers rather than blocking agents from touching their own documentation:

- **`[protected] paths` (local block + human review):** Covers workflows, actions, repository settings, hooks, provider settings/hooks/MCP/container configs (`.claude/**`, `.codex/**`, `.cursor/**`, `.gemini/**`, `.github/hooks/**`, `.agents/hooks.json`, `.agents/mcp_config.json`, `.mcp.json`, `.devcontainer/**`), `.config/agents.toml`, security scanners, `.gitattributes`, policy/license files, and `MISE_CONFIG` globs at any subfolder depth (`**/mise.toml`, `**/.mise/**`, `**/.tool-versions`, and siblings) so an agent permitted to run `mise` tasks cannot edit what those tasks or harnesses execute. Locally, `guard.py` matches case-insensitively across edit, move, and rename payloads and fails closed if an existing `.config/agents.toml` is unreadable or malformed, backed by native `Edit(...)` / `Read(...)` deny rules in Claude Code and Cursor plus `.codex/config.toml` workspace sandboxing.
- **`[protected] review` (maintainer gate on PRs):** Covers `AGENTS.md`, `**/AGENTS.md`, and `.agents/skills/**` so generators and contributors can maintain instructions and skills locally while pull requests touching them still require owner review.

Server-side enforcement mirrors those rules symmetrically without external SaaS services: `.github/CODEOWNERS` lists `[protected]` last so GitHub's last-match-wins evaluation guarantees lead maintainer review even inside package directories, while both `pr.yml`'s `ubuntu-slim` `protected-paths` check and the fork-safe `workflow_run` `pr-info` helper apply the same case-insensitive `**/` matcher before labeling `needs-human` (`pr-report.yml`) alongside `pr-hygiene.yml`'s `Use of AI` and `Agent Work` checks.

### 4. CLI-First Tooling, Opt-In Streamable HTTP MCP, and Continuous Linting

Following observed open-source patterns and MCP proxy advisories such as [`GHSA-6xpm-ggf7-wc3p`](https://github.com/advisories/GHSA-6xpm-ggf7-wc3p) (`CVE-2025-6514`), `[mcp.servers]` ships empty by default. Repositories prefer local CLI binaries (`mise`, `gh`, `git`, `pytest`, `cargo`) invoked inside `.agents/skills/`—avoiding startup daemons, credential forwarding, and schema token overhead—while supporting structured opt-in MCP when external APIs genuinely require it:

- **Modern transport and zero-secret defaults:** Under the [MCP Streamable HTTP](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/basic/transports/streamable-http.mdx) and [Auth Security](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/basic/authorization/security-considerations.mdx) standards, [HTTP+SSE is deprecated](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/deprecated.mdx). `agents:verify` blocks SSE transports, cleartext non-local `http://` URLs, credential literals (requiring `${VAR}` expansion), `@latest` tags, and unpinned `npx`/`uvx` packages—even behind `--from` or `-p` flags.
- **Single-input, per-provider projection:** Maintainers declare `[mcp.servers.<name>]` once in `.config/agents.toml`, and `agents:gen` translates schema differences automatically: root `.mcp.json` and `.cursor/mcp.json` keep `type` + `url`, [Gemini CLI](https://github.com/google-gemini/gemini-cli/blob/main/docs/tools/mcp-server.md) maps remote `url` -> `httpUrl` and strips `type`, [OpenAI Codex](https://github.com/openai/codex/blob/main/codex-rs/config/src/mcp_types.rs) strips unknown `type` fields in `.codex/config.toml`, and Antigravity keeps primary `url` in `.agents/mcp_config.json` (while noting that some builds read `~/.gemini/config/mcp_config.json` or plugin configs directly).
- **Unified local and zero-SaaS CI linting:** When `agnix` is on `PATH`, `mise run agents:verify` runs `agnix --config .config/agnix.toml .` locally alongside budget, skill, hidden-Unicode, and MCP checks, and `core:lint` runs fast `mise run agents:verify --files-only` once per pull request inside `pr.yml` (`ci-ok`). On weekly schedules (`37 8 * * 0`), `.copier-answers.yml` pushes, and manual dispatch, `agents-verify.yml` runs bare-container readiness verification (`cache-mode: none`), `agnix` SARIF upload under [`bullfrog`](https://github.com/bullfrogsec/bullfrog) `audit` mode, and `ci-failure` issue tracking.

## Trade-Offs and When to Keep It Simpler

| Area | Adopted Design (`markurtz/hello-agentic`) | Simpler Alternative | Rationale & Trade-Off |
| :--- | :--- | :--- | :--- |
| **Skill discovery** | Canonical `.agents/skills/` + `.claude/skills` symlink (or plugin toggle) | Separate `.claude/skills/` and `.codex/skills/` copies | Zero duplicated instructions; requires one-time `agents:links` copy on Windows hosts lacking symlink privileges. |
| **Hook invocation** | Static `mise run --quiet agents:hook <name>` dispatcher | Direct Python script paths in each provider JSON | Prevents harness trust re-prompts across template updates; assumes `[protected]` prevents edits to `.agents/hooks/` and mise configs. |
| **Pre-tool blocking** | File-writing tool paths + fail-closed `guard.py` + native denies + CI | Regex-parsing arbitrary Bash shell commands in `guard.py` | Avoids brittle false positives on `grep`/`python` while closing real bypasses through sandboxes, `Bash` denies, and `pr.yml`/`CODEOWNERS`. |
| **External integrations** | CLI-first skills + empty `[mcp.servers]` by default | Bundling default search/fetch/GitHub MCP servers | Zero startup latency, token bloat, or third-party secret prompts until a team explicitly opts in via `.config/agents.toml`. |

> [!WARNING]
> **When a Single-File Setup Is Better**
> Small, single-language libraries standardized on one coding assistant and free of CI/CD or release automation rarely need six-provider fan-out or custom lifecycle hooks. Start with `.agents/skills/`, repository-level branch protection, and static `agnix` linting before adding custom hook dispatchers.

## Adopting and Extending This Pattern

### Adopting Outside `markurtz/hello-agentic`

Any multi-agent project can adopt these boundaries incrementally without using Copier:

1. **Centralize runbooks in `.agents/skills/`:** Move multi-step contributor procedures into `< 500`-line `SKILL.md` guides invoking your build/test tasks, and symlink `.claude/skills -> ../.agents/skills` for Claude Code.
2. **Wrap hooks behind one stable runner command:** Route pre-edit, post-edit, and stop checks through a single CLI entrypoint so hook edits never churn user trust fingerprints.
3. **Layer local denies with server-side PR gates:** Protect CI workflows, task definitions, hooks, and scanner configs both locally (pre-tool hook + harness deny rules, failing closed on config errors) and on GitHub (`CODEOWNERS` + PR file checks).
4. **Keep MCP opt-in and lint agent files:** Prefer local CLIs inside skills, restrict any enabled MCP servers to pinned stdio packages or `${VAR}`-authenticated Streamable HTTP, and gate agent directories with `agnix`.

### Extending Internally in `markurtz/hello-agentic`

Inside repositories generated from `markurtz/hello-agentic`:

- **Add a reusable workflow:** Create `.agents/skills/<name>/SKILL.md` with clear `name` and `description` frontmatter, reference `mise run <verb>` steps, and run `mise run agents:gen` so `AGENTS.md` indexes it automatically.
- **Toggle hooks or Claude plugin mode:** Edit `[hooks]` (`setup_on_start`, `format_on_edit`, `guard`, `check_before_stop`) or set `[skills] claude = "plugin"` in `.config/agents.toml`, then run `mise run agents:gen`.
- **Add protected paths or opt-in MCP servers:** Append globs under `[protected]` (`paths` for hard local+CI locks, `review` for PR-only review) or add Streamable HTTP / pinned stdio entries under `[mcp.servers]` in `.config/agents.toml`, regenerate with `mise run agents:gen`, sync `CODEOWNERS` with `mise run repo:gen` (`mise run gen` runs both), and verify locally with `mise run agents:verify` and `mise run check`.

## See Also and References

- **Agent Architecture Deep Dives:** [Designing `AGENTS.md` and Multi-Provider Config](agents-md-and-provider-files.md) · [Agent Threat Model: Lethal Trifecta and Trust Boundaries](agent-threat-model-and-prompt-injection.md) · [Designing `AI_POLICY.md`, Attribution, DCO, and Anti-Slop](ai-policy-and-dco.md) · [Agent Verification and Cloud Sandboxes](agent-verification-and-cloud-sandboxes.md) · [CI Agents with GitHub Agentic Workflows (`gh-aw`)](../workflows/agent-workflows.md)
- **Workflow & Governance Boundaries:** [GitHub Actions and Supply-Chain Hardening](../workflows/workflow-architecture-and-security.md) · [The Staged CI Pipeline and PR Gate](../workflows/ci-pipeline-and-pr-checks.md) · [Settings as Code, Rulesets, Labels and Bots App](../workflows/github-settings-and-bots-app.md)
- **Operational Usage:** [Coding Agents Guide](../../guides/agents.md) · [Working with Agents](../../project/agents/index.md) · [AI Policy](../../project/ai-policy.md)
