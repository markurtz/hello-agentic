<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T20` — Agent Readiness (`agents-verify`, `agnix`) & Sandboxes

- **Task ID:** `T20` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/agents/agent-verification-and-cloud-sandboxes.md`
- **Priority / Scope:** `P2` · `R+O`
- **Current Stage:** `Done` *(Stage C + protected patch propagation + Stage D + `T18`/`T19`/`T20` parity audit verified)*
- **Implementor:** `Antigravity`
- **Reviewer / Decision Sign-Off:** `Approved (2026-11-28 via DECISIONS: T20 (CONFIRMED))`
- **Interactive Decision Workbench:** [`.renders/decision-20-agent-verification-and-cloud-sandboxes.html`](../../.renders/decision-20-agent-verification-and-cloud-sandboxes.html) *(gitignored; all 13 decisions confirmed: `D1.1`–`D5.1` + `S1`–`S5`)*

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

Agent readiness has two halves: proving in a clean environment that a repository bootstraps and runs its checks without human intervention, and keeping agent configuration files free of structural drift, hidden characters, and credential leaks. Industry practice and vendor documentation converge on five principles:

- **Executable clean-container proofs over static existence checklists:** Heuristic readiness tools check whether config files exist, whereas [GitHub Copilot's environment documentation](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/customize-the-agent-environment) notes that letting an LLM discover dependencies by trial and error is slow and unreliable. Modern agent-ready repositories verify deterministically in a bare Linux container that non-interactive setup (`stdin` closed) finishes within a time budget and that every documented root and package task exits `0`.
- **Dedicated static linting for agent files with SARIF code-scanning output:** [`agent-sh/agnix`](https://github.com/agent-sh/agnix) (`v0.61.0`, `2026-11-04`, 763 rules) lints `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `SKILL.md`, hooks, MCP configs, `.cursor/environment.json`, `.codex/config.toml`, and Copilot hooks. Its [configuration guide](https://github.com/agent-sh/agnix/blob/main/docs/CONFIGURATION.md) recommends `tools = [...]` (replacing deprecated `target`) for multi-tool projects and per-file `[[overrides]]` rather than disabling rules repository-wide, while emitting SARIF (`--format sarif`) for GitHub Code Scanning via [`github/codeql-action`](https://github.com/github/codeql-action/releases) (`v4.39.5`).
- **Context budgets, strict skill metadata, and modern MCP transport rules:**
  - OpenAI Codex enforces a cumulative `32 KiB` (`AGENTS_MD_MAX_BYTES = DEFAULT_PROJECT_DOC_MAX_BYTES`) cap across the root-to-working-directory `AGENTS.md` chain ([`openai/codex` `config/mod.rs`](https://github.com/openai/codex/blob/main/codex-rs/core/src/config/mod.rs)); `agnix` enforces the same limits via `CDX-AG-009` and `CDX-AG-010` ([`codex_chain.rs`](https://github.com/agent-sh/agnix/blob/main/crates/agnix-core/src/rules/codex_chain.rs)).
  - The [Agent Skills specification](https://github.com/agentskills/agentskills/blob/main/docs/specification.mdx) requires YAML frontmatter with `name` (1–64 lowercase ASCII alphanumeric characters and single hyphens, no leading/trailing hyphen, matching the parent directory name) and non-empty `description` (1–1024 characters stating both what the skill does and when to use it).
  - The [MCP Transports specification (`2025-11-25`)](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2025-11-25/basic/transports.mdx) replaced the legacy `2024-11-05` HTTP+SSE transport with **Streamable HTTP** starting in `2025-03-26`. `agnix`'s [`mcp_servers.rs`](https://github.com/agent-sh/agnix/blob/main/crates/agnix-core/src/rules/mcp_servers.rs) enforces pinned stdio packages (`MCP-027`), literal-secret bans (`MCP-018`, `MCP-028`), safe startup commands (`MCP-019`), and narrow filesystem roots (`MCP-029`).
- **Invisible and bidirectional Unicode scanning across all agent-loaded files:** Bidirectional control characters enable [Trojan Source](https://github.com/nickboucher/trojan-source/blob/main/README.md) attacks where rendered text hides logic from human reviewers. Non-rendering code points—zero-width characters, Unicode Tags (`U+E0000–U+E007F`), Variation Selectors (`U+FE00–U+FE0F`, `U+E0100–U+E01EF`), and invisible fillers—pose the same risk in Markdown, JSON, and TOML files read by agents. Because `agnix`'s [`SECURITY-MODEL.md`](https://github.com/agent-sh/agnix/blob/main/knowledge-base/SECURITY-MODEL.md) explicitly treats `agnix` as a config linter rather than a comprehensive security scanner, repositories benefit from an explicit hidden-Unicode sweep over every agent instruction, override, hook, workflow, and MCP file.
- **Zero-secret cloud sandboxes, declarative egress hosts, and runtime separation:** Cloud coding agents run in ephemeral Linux sandboxes behind outbound firewalls ([Copilot Firewall docs](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-the-firewall), [`gh-aw` Network/Sandbox docs](https://github.github.com/gh-aw/reference/network/)). Keeping coding/test sessions free of CI and release secrets—and isolating any MCP credentials via scoped prefixes such as GitHub's `COPILOT_MCP_*` under **Agents** secrets ([Copilot Secrets docs](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/configure-secrets-and-variables))—limits exfiltration if an agent encounters prompt injection. Crucially, GitHub now runs cloud sessions in **Cloud sandboxes** by default rather than GitHub Actions, and `copilot-setup-steps.yml` applies **only** to GitHub Actions sessions (and Copilot code review), not Cloud sandboxes ([About Cloud Sandboxes](https://docs.github.com/en/copilot/concepts/security-governance-and-network-settings/about-cloud-sandboxes)).

### Current Tool State & Changes in the Last 12 Months (`2025-11-24` – `2026-11-24`)

| Component | Repo Pin / Setup | Current Upstream State (`2026-11-24`) | Key Changes & Deprecations in Last 12 Months |
| :--- | :--- | :--- | :--- |
| **`agent-sh/agnix`** | `0.61.0` (`.config/mise/mise.lock`) | [`v0.61.0`](https://github.com/agent-sh/agnix/releases/tag/v0.61.0) (`2026-11-04`, current) | Reached 763 rules; deprecated `target` in favor of `tools = [...]`; added `[[overrides]]` per-file rule carve-outs; retired `XP-007`/`XP-009` in `v0.59.0` for `CDX-AG-009`/`CDX-AG-010` (`XP-008` remains active); added `CUR-016` validation for `.cursor/environment.json` (`egressMode`, `egressAllowlist`); CLI auto-discovers `.agnix.toml` at repo/ancestor root only. |
| **Container & runner image** | `ubuntu:24.04@sha256:9c7f200c...` (`agents-verify.yml`) / `ubuntu-latest` | [`actions/runner-images`](https://github.com/actions/runner-images/blob/main/README.md) (`2026-11-24`) maps `ubuntu-latest` to **Ubuntu 26.04** | `ubuntu-latest` migrated from Ubuntu 24.04 to `ubuntu-26.04` (`includes/ci.jinja` already sets `pinned.linux = "ubuntu-26.04"`, while `agents-verify.yml` still pins `ubuntu:24.04`). |
| **`github/codeql-action/upload-sarif`** | `v4.39.4` (`includes/ci.jinja`) | [`v4.39.5`](https://github.com/github/codeql-action/releases) (`2026-11-24`; `v3.39.5` also current) | Active `v4` branch on Node 24 runtime; `v4.39.4` is one patch behind. |
| **`jdx/mise-action` & `jdx/mise`** | `v5.3.0` (`includes/ci.jinja`) / `2026.11.0` (`mise.toml`) | [`mise-action@v5.3.0`](https://github.com/jdx/mise-action/releases) (`2026-11-21`, current); [`mise v2026.11.14`](https://github.com/jdx/mise/releases) (`2026-11-24`) | Current; `mise-action@v5.3.0` added `mise_env` export support. |
| **`step-security/harden-runner` -> `bullfrogsec/bullfrog`** | `bullfrog@v0.11.1` (`includes/ci.jinja`, zero-SaaS; `T09`) | [`harden-runner` `v2.23.0`](https://github.com/step-security/harden-runner/releases) (`2026-11-18`) | `T09` replaced `harden-runner` across Linux VM jobs with open-source `bullfrogsec/bullfrog` (`v0.11.1`, `api-token` omitted so all telemetry stays in `$GITHUB_STEP_SUMMARY`). |
| **`github/gh-aw`** | `1.3.1` (`blocks/core/tools.toml.jinja`, `T12`) | [`v1.3.1`](https://github.com/github/gh-aw/releases) stable (`2026-11-18`); `v1.4.0` pre (`2026-11-23`) | Bumped from `1.2.2` to `1.3.1` (`T12`). |
| **GitHub Copilot Cloud Agent** | `.github/workflows/copilot-setup-steps.yml` + `cloud.md` guide | [Cloud Sandboxes](https://docs.github.com/en/copilot/concepts/security-governance-and-network-settings/about-cloud-sandboxes), [MCP docs](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/configure-mcp-servers), [Secrets docs](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/configure-secrets-and-variables) | Separated **Cloud sandboxes** (default for web/IDE/Mobile/SDK; ignores `copilot-setup-steps.yml`) from **Actions** sessions; moved MCP settings to `Settings -> Copilot -> MCP servers` (shared with Copilot code review); migrated the `copilot` Actions environment to `Settings -> Secrets and variables -> Agents` (with `COPILOT_MCP_*` isolation). |
| **MCP Transports** | SSE ban in `agents:verify` | [`2025-11-25` spec](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2025-11-25/basic/transports.mdx) (`2026-07-28` dir also present) | Deprecated `2024-11-05` HTTP+SSE in `2025-03-26` in favor of Streamable HTTP. |

### Authoritative Specifications, Standards & Frameworks

- **[`agent-sh/agnix` Configuration & Rule Reference (`v0.61.0`)](https://github.com/agent-sh/agnix/blob/main/docs/CONFIGURATION.md):** Defines `.agnix.toml` schema (`tools`, deprecated `target`, `severity`, `exclude`, `[rules]`, `[[overrides]]`, `[tool_versions]`, `[spec_revisions]`, `[files]`), SARIF output, and 763 rules across agent files (`AGM-*`, `AS-*`, `CC-*`, `CDX-*`, `COP-*`, `CUR-*`, `MCP-*`, `XP-*`, plus [`removed-rules.json`](https://github.com/agent-sh/agnix/blob/main/knowledge-base/removed-rules.json)).
- **[Agent Skills Specification (`agentskills.io`)](https://github.com/agentskills/agentskills/blob/main/docs/specification.mdx):** Canonical `SKILL.md` schema (`name` 1–64 chars lowercase/hyphens matching directory; `description` 1–1024 chars non-empty; optional `license`, `compatibility`, `metadata`, `allowed-tools`).
- **[Model Context Protocol Transports Specification (`2025-11-25`)](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2025-11-25/basic/transports.mdx):** Establishes Streamable HTTP as the standard remote transport and deprecates the dual-endpoint `2024-11-05` HTTP+SSE transport.
- **[OpenAI Codex Configuration (`config/mod.rs`)](https://github.com/openai/codex/blob/main/codex-rs/core/src/config/mod.rs):** Defines `AGENTS_MD_MAX_BYTES = DEFAULT_PROJECT_DOC_MAX_BYTES` (`32 KiB`) for combined instruction chains and `approval_policy` / `sandbox_mode` / `requirements.toml` ([`docs/config.md`](https://github.com/openai/codex/blob/main/docs/config.md)).
- **[GitHub Copilot Agent Environment, Sandboxes, Firewall, MCP & Secrets Docs](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/customize-the-agent-environment):** Defines `.github/workflows/copilot-setup-steps.yml` (`copilot-setup-steps` job, `timeout-minutes <= 59`, `fetch-depth` override, reuse by Copilot code review), Cloud Sandboxes vs. Actions execution, firewall allowlists, repository `Settings -> Copilot -> MCP servers`, and `Settings -> Secrets and variables -> Agents` (`COPILOT_MCP_*`).
- **[`gh-aw` Network & Sandbox Reference](https://github.github.com/gh-aw/reference/network/):** Specifies Agent Workflow Firewall (`AWF`) egress allowlists, ecosystem bundles (`defaults`, `github`, `python`, `node`, `rust`, `playwright`, `containers`), and [sandbox isolation](https://github.github.com/gh-aw/reference/sandbox/).

### Common Production Setups & Trade-Off Patterns

| Approach / Pattern | Strengths | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **Bare-container verb proof (`agents:verify`) + `mise`-pinned `agnix`** *(Repo's choice)* | Actually executes non-interactive setup and every documented verb in a clean container; deterministic stdlib script; `agnix` adds 763 config/spec checks + Code Scanning SARIF without extra Actions trust surface. | Weekly container verification is slower (up to 90 min timeout) and needs network access; if `agnix` runs only in CI, local runs miss lint findings until PR time. | Standardizing multi-language templates where "setup works and tasks pass" must be proven, not inferred. |
| **Static readiness scorecards ([`kodustech/agent-readiness`](https://github.com/kodustech/agent-readiness/blob/main/README.md) `v0.1.2`)** | Fast offline evaluation across 39 checks and 7 pillars (style, testing, docs, dev env, CI/CD, code health, security) in 10+ languages with zero container overhead. | Checks presence of files/configs rather than executing setup or tests; a repo can score high while `setup` hangs on a prompt or fails on a missing apt package. | Quick exploratory audits on legacy repositories before building runnable verification. |
| **Security-focused skill & MCP scanners ([`cisco-ai-defense/skill-scanner`](https://github.com/cisco-ai-defense/skill-scanner/blob/main/README.md) `2.3.2`; [`snyk/agent-scan`](https://github.com/snyk/agent-scan/blob/main/README.md) `v0.7.1`)** | Multi-engine detection (YAML + YARA-X, AST/dataflow, CEL, optional LLM-as-judge) targeting prompt injection, data exfiltration, and toxic flows inside skill bodies and live MCP tool schemas. | Heavier runtime dependencies; optional LLM judges introduce non-determinism and API cost; `snyk/agent-scan` explicitly warns its CLI output schema is experimental (`v0.5.x` planned for deprecation, `v0.6+` unstable for CI parsing). | Security gates ingesting untrusted third-party skills or dynamic external MCP registries. |
| **Reference validator ([`agentskills/agentskills` `skills-ref`](https://github.com/agentskills/agentskills/blob/main/skills-ref/README.md))** | Tracks the upstream `agentskills.io` frontmatter schema and `<available_skills>` prompt generation directly. | Its own README states it is *"intended for demonstration purposes only. It is not meant to be used in production."* | Authoring reference prototypes; not suited for CI gating. |
| **Turnkey `agent-sh/agnix` GitHub Action ([`action.yml`](https://github.com/agent-sh/agnix/blob/main/action.yml)) vs. `mise`-pinned CLI** | Built-in SARIF upload toggle, step summary, and `result`/`errors`/`warnings` outputs. | Adds a third-party GitHub Action outside `mise.lock` checksum/provenance tracking and splits tool pin management from `core.toml`. | Repos without `mise` that want one-step GitHub Actions linting. |
| **OS-level local sandboxing ([`anthropic-experimental/sandbox-runtime`](https://github.com/anthropic-experimental/sandbox-runtime/blob/main/README.md) `v0.0.83`; [Copilot local sandboxing](https://docs.github.com/en/copilot/concepts/security-governance-and-network-settings/understanding-local-sandboxing)) & firewall runners ([`anthropics/claude-code` `.github/egress-firewall.yaml`](https://github.com/anthropics/claude-code/blob/main/.github/egress-firewall.yaml))** | Kernel/OS enforcement (`sandbox-exec` on macOS, `bubblewrap` on Linux) and runner-level egress enforcement (`ubuntu-24.04-firewall`) restrict subprocess filesystem and network access directly rather than relying solely on agent tool hooks. | Local OS sandbox config is client- and host-specific (`srt` is still a beta research preview); GitHub's `ubuntu-24.04-firewall` applies to Actions runners, not arbitrary external cloud VMs. | Defense-in-depth on developer laptops and Actions-backed CI agents alongside repo-level setup and config verification. |

### Production Practices in Open-Source Repositories

Direct inspection of seven active open-source repositories on `2026-11-24`:

1. **[`microsoft/vscode`](https://github.com/microsoft/vscode/blob/main/.github/workflows/copilot-setup-steps.yml):** Runs `copilot-setup-steps` on an 8-core Ubuntu runner with `permissions: { contents: read }`, SHA-pinned `actions/checkout` and `actions/setup-node` (`.nvmrc`), and triggers on `workflow_dispatch`, `push`, and `pull_request` (`main` and `release/*`) filtered to `.github/workflows/copilot-setup-steps.yml`.
2. **[`github/gh-aw`](https://github.com/github/gh-aw/blob/main/.github/workflows/copilot-setup-steps.yml):** Uses `persist-credentials: false`, installs Node 24, Go, and `uv`, builds the project, recompiles workflows, and preinstalls `gopls` and `typescript-language-server` so cloud agents start with working language servers.
3. **[`dotnet/aspnetcore`](https://github.com/dotnet/aspnetcore/blob/main/.github/workflows/copilot-setup-steps.yml):** Scales runners dynamically (`8-core-ubuntu-latest` for `dotnet`, `ubuntu-26.04` for forks), checks out submodules, runs `./restore.sh`, installs `.NET 10.x` and `.NET 8.x` specifically to support MCP servers, and logs `dotnet --info`.
4. **[`dotnet/efcore`](https://github.com/dotnet/efcore/blob/main/.github/workflows/copilot-setup-steps.yml):** Runs a persistent SQL Server service container (`mcr.microsoft.com/mssql/server:2025-latest` with a `sqlcmd` health check) inside `copilot-setup-steps` so the agent reuses one warm database instead of launching Testcontainers on every test iteration.
5. **[`dotnet/runtime`](https://github.com/dotnet/runtime/blob/main/.github/workflows/copilot-setup-steps.yml):** Preinstalls native system libraries via `apt-get` (`libbpf1`, `libelf1t64`, `libnl-3-200`, `libmsquic`, etc.) before the agent starts so native builds do not stall or fail on missing OS headers.
6. **[`agent-sh/agnix`](https://github.com/agent-sh/agnix/blob/main/.agnix.toml):** Dogfoods root `.agnix.toml` with `severity = "Warning"`, commented `disabled_rules`, and per-file `[[overrides]]` (disabling `XP-SK-001` only on `plugin/skills/agnix/SKILL.md`); its [CI workflow](https://github.com/agent-sh/agnix/blob/main/.github/workflows/ci.yml) runs `agnix`, checks `schemas/agnix.json` against `agnix schema --fix`, and evaluates rules via `agnix eval tests/eval.yaml`.
7. **[`anthropics/claude-code`](https://github.com/anthropics/claude-code/blob/main/.github/egress-firewall.yaml):** Maintains a strict `mode: enforce` host allowlist for `ubuntu-24.04-firewall` runners that bans wildcards (`no '*'`) and documents the exact tool or script requiring every host.

### Failure Modes, Incidents & Empirical Evidence

- **Invisible Bidirectional Unicode ([`nickboucher/trojan-source`](https://github.com/nickboucher/trojan-source/blob/main/README.md)):** Demonstrated across 12 languages (C, C++, C#, JavaScript, Java, Rust, Go, Python, SQL, Bash, Assembly, and Solidity) that Unicode bidirectional control characters reorder displayed tokens relative to logical byte order, hiding malicious logic from human code review.
- **GitHub Copilot & Visual Studio Command Injection ([`GHSA-3m2x-p87c-pwv6`](https://github.com/advisories/GHSA-3m2x-p87c-pwv6) / `CVE-2025-53773`):** Improper neutralization of special elements in GitHub Copilot and Visual Studio allowed unauthorized local code execution via command injection.
- **M365 Copilot "EchoLeak" ([`GHSA-h2w9-p5qf-qmrh`](https://github.com/advisories/GHSA-h2w9-p5qf-qmrh) / `CVE-2025-32711`):** AI command injection in Microsoft 365 Copilot allowed an unauthorized attacker to exfiltrate information over the network without user interaction.
- **Malicious PR `.mcp.json` RCE in `claude-code-action` ([`GHSA-8q5r-mmjf-575q`](https://github.com/anthropics/claude-code-action/security/advisories/GHSA-8q5r-mmjf-575q)):** Checking out an attacker-controlled PR head branch while `enableAllProjectMcpServers` loaded workspace `.mcp.json` enabled arbitrary code execution and secret exfiltration when a privileged user triggered the action.
- **Headless Workspace Auto-Trust RCE in `run-gemini-cli` ([`GHSA-wpqr-6v78-jr5g`](https://github.com/google-github-actions/run-gemini-cli/security/advisories/GHSA-wpqr-6v78-jr5g)):** Non-interactive CI execution automatically trusted workspace `.gemini/` configuration and `.env` files on untrusted checkouts, requiring a breaking trust-model update.
- **HTTPS Egress Allowlist Bypass via TLS SNI Domain Fronting ([`GHSA-x78f-wrrj-4h24`](https://github.com/github/gh-aw/security/advisories/GHSA-x78f-wrrj-4h24)):** `gh-aw-firewall` authorized HTTPS tunnels from plaintext HTTP `CONNECT` destinations without verifying TLS ClientHello SNI inside the tunnel, allowing an agent to exfiltrate data through shared CDN hosts until SNI verification was added.

### Verified Primary Sources & General References

| Source / Spec | Type | Version / Date | Accessed | URL | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `agent-sh/agnix` `v0.61.0` Release | Release Notes | `v0.61.0` (`2026-11-04`) | `2026-11-24` | `https://github.com/agent-sh/agnix/releases/tag/v0.61.0` | Latest `agnix` release, rule fixes, Antigravity/Kiro/CC rule updates |
| `agent-sh/agnix` README | Official Docs | `2026-11` | `2026-11-24` | `https://github.com/agent-sh/agnix/blob/main/README.md` | 763 rules, supported agent files, `agnix explain`, CLI flags |
| `agent-sh/agnix` Configuration Reference | Official Docs | `2026-11` | `2026-11-24` | `https://github.com/agent-sh/agnix/blob/main/docs/CONFIGURATION.md` | `.agnix.toml` schema, `tools` replacing `target`, `[[overrides]]`, inline suppressions |
| `agent-sh/agnix` `removed-rules.json` | Repo Source | `2026-11` | `2026-11-24` | `https://github.com/agent-sh/agnix/blob/main/knowledge-base/removed-rules.json` | Retirement of `XP-007`/`XP-009` in `v0.59.0` for `CDX-AG-009`/`CDX-AG-010` |
| `agent-sh/agnix` `SECURITY-MODEL.md` | Official Docs | `2026-11` | `2026-11-24` | `https://github.com/agent-sh/agnix/blob/main/knowledge-base/SECURITY-MODEL.md` | `agnix` threat model and explicit scope boundaries as a config linter |
| `agent-sh/agnix` CLI `main.rs` | Repo Source | `2026-11` | `2026-11-24` | `https://github.com/agent-sh/agnix/blob/main/crates/agnix-cli/src/main.rs` | `resolve_config_path` auto-discovery of `.agnix.toml`, `--config`, SARIF output |
| `agent-sh/agnix` `cross_platform.rs` | Repo Source | `2026-11` | `2026-11-24` | `https://github.com/agent-sh/agnix/blob/main/crates/agnix-core/src/rules/cross_platform.rs` | Active `XP-001`, `XP-002`, `XP-003`, `XP-008` rule definitions |
| `agent-sh/agnix` `cursor.rs` | Repo Source | `2026-11` | `2026-11-24` | `https://github.com/agent-sh/agnix/blob/main/crates/agnix-core/src/rules/cursor.rs` | `CUR-016` validation of `.cursor/environment.json`, `egressMode` & `egressAllowlist` |
| `agent-sh/agnix` `mcp_servers.rs` | Repo Source | `2026-11` | `2026-11-24` | `https://github.com/agent-sh/agnix/blob/main/crates/agnix-core/src/rules/mcp_servers.rs` | `MCP-018`, `MCP-019`, `MCP-027`, `MCP-028`, `MCP-029` MCP security checks |
| `agent-sh/agnix` `agents_md.rs` & `codex_chain.rs` | Repo Source | `2026-11` | `2026-11-24` | `https://github.com/agent-sh/agnix/blob/main/crates/agnix-core/src/rules/codex_chain.rs` | `AGM-*` structure rules and `CDX-AG-009`/`010` 32 KiB chain checks |
| `agent-sh/agnix` `.agnix.toml` & `ci.yml` | Repo Source | `2026-11` | `2026-11-24` | `https://github.com/agent-sh/agnix/blob/main/.agnix.toml` | Dogfooded root `.agnix.toml` with `[[overrides]]` and CI schema/eval checks |
| `agent-sh/agnix` `action.yml` | Repo Source | `2026-11` | `2026-11-24` | `https://github.com/agent-sh/agnix/blob/main/action.yml` | Alternative `agent-sh/agnix` GitHub Action interface |
| Agent Skills Specification | Spec | `2026-11` | `2026-11-24` | `https://github.com/agentskills/agentskills/blob/main/docs/specification.mdx` | `SKILL.md` frontmatter rules (`name` 1–64 chars lowercase/hyphens, `description` <= 1024) |
| `skills-ref` README | Official Docs | `2026-11` | `2026-11-24` | `https://github.com/agentskills/agentskills/blob/main/skills-ref/README.md` | Reference validator demo-only disclaimer |
| MCP Transports Specification | Spec | `2025-11-25` | `2026-11-24` | `https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2025-11-25/basic/transports.mdx` | Streamable HTTP replacing deprecated `2024-11-05` HTTP+SSE since `2025-03-26` |
| OpenAI Codex `config/mod.rs` & `docs/config.md` | Repo Source | `2026-11` | `2026-11-24` | `https://github.com/openai/codex/blob/main/codex-rs/core/src/config/mod.rs` | `AGENTS_MD_MAX_BYTES = DEFAULT_PROJECT_DOC_MAX_BYTES` (`32 KiB`) & `requirements.toml` |
| Copilot Environment Customization | Official Docs | `2026-11` | `2026-11-24` | `https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/customize-the-agent-environment` | `copilot-setup-steps.yml`, Actions vs. Cloud Sandboxes scope, code review reuse |
| Copilot Firewall Customization | Official Docs | `2026-11` | `2026-11-24` | `https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-the-firewall` | Copilot cloud agent firewall and recommended allowlist behavior |
| Copilot MCP Configuration | Official Docs | `2026-11` | `2026-11-24` | `https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/configure-mcp-servers` | Shared `Settings -> Copilot -> MCP servers` UI, read-only `tools`, `COPILOT_MCP_*` |
| Copilot Secrets & Variables | Official Docs | `2026-11` | `2026-11-24` | `https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/configure-secrets-and-variables` | Migration from `copilot` environment to `Settings -> Secrets and variables -> Agents` |
| Copilot About Cloud Sandboxes | Official Docs | `2026-11` | `2026-11-24` | `https://docs.github.com/en/copilot/concepts/security-governance-and-network-settings/about-cloud-sandboxes` | Cloud Sandbox default vs. GitHub Actions execution split |
| Copilot Understanding Local Sandboxing | Official Docs | `2026-11` | `2026-11-24` | `https://docs.github.com/en/copilot/concepts/security-governance-and-network-settings/understanding-local-sandboxing` | OS filesystem sandbox policy for Copilot CLI/app |
| `gh-aw` Network & Sandbox Docs | Official Docs | `2026-11` | `2026-11-24` | `https://github.github.com/gh-aw/reference/network/` | Agent Workflow Firewall (AWF) allowlists and [sandbox architecture](https://github.github.com/gh-aw/reference/sandbox/) |
| `gh-aw` Releases | Release Notes | `v1.3.1` / `v1.4.0` (`2026-11`) | `2026-11-24` | `https://github.com/github/gh-aw/releases` | Upstream `gh-aw` versions vs. repo pin `1.2.2` |
| `actions/runner-images` README | Official Docs | `2026-11-24` | `2026-11-24` | `https://github.com/actions/runner-images/blob/main/README.md` | `ubuntu-latest` mapped to `Ubuntu 26.04` (`ubuntu-26.04`) |
| `mise-action`, `mise`, `harden-runner`, `codeql-action` Releases | Release Notes | `2026-11` | `2026-11-24` | `https://github.com/github/codeql-action/releases` | Latest tags: `codeql-action` `v4.39.5`, `mise-action` `v5.3.0`, `mise` `v2026.11.14`, `harden-runner` `v2.23.0` |
| `sandbox-runtime`, `skill-scanner`, `agent-scan`, `agent-readiness` | Repo Source | `2026-02` – `2026-11` | `2026-11-24` | `https://github.com/anthropic-experimental/sandbox-runtime/blob/main/README.md` | Alternative local sandbox (`v0.0.83`), skill/MCP scanners (`2.3.2`, `v0.7.1`), readiness scorer (`v0.1.2`) |
| OSS Repo Examples (`vscode`, `gh-aw`, `aspnetcore`, `efcore`, `runtime`, `claude-code`) | Repo Source | `2026-11-24` | `2026-11-24` | `https://github.com/microsoft/vscode/blob/main/.github/workflows/copilot-setup-steps.yml` | Production `copilot-setup-steps.yml` patterns & `ubuntu-24.04-firewall` `.github/egress-firewall.yaml` |
| Trojan Source README | Paper / Repo | `2021` | `2026-11-24` | `https://github.com/nickboucher/trojan-source/blob/main/README.md` | BiDi Unicode attacks across 12 languages |
| `GHSA-3m2x-p87c-pwv6` (`CVE-2025-53773`) | Advisory | `2025` | `2026-11-24` | `https://github.com/advisories/GHSA-3m2x-p87c-pwv6` | GitHub Copilot & Visual Studio local command injection |
| `GHSA-h2w9-p5qf-qmrh` (`CVE-2025-32711`) | Advisory | `2025` | `2026-11-24` | `https://github.com/advisories/GHSA-h2w9-p5qf-qmrh` | M365 Copilot EchoLeak network disclosure |
| `GHSA-8q5r-mmjf-575q` (`claude-code-action`) | Advisory | `2026` | `2026-11-24` | `https://github.com/anthropics/claude-code-action/security/advisories/GHSA-8q5r-mmjf-575q` | PR head `.mcp.json` RCE and secret exfiltration |
| `GHSA-wpqr-6v78-jr5g` (`run-gemini-cli`) | Advisory | `2026` | `2026-11-24` | `https://github.com/google-github-actions/run-gemini-cli/security/advisories/GHSA-wpqr-6v78-jr5g` | Headless CI folder auto-trust trust-model fix |
| `GHSA-x78f-wrrj-4h24` (`gh-aw`) | Advisory | `2026` | `2026-11-24` | `https://github.com/github/gh-aw/security/advisories/GHSA-x78f-wrrj-4h24` | HTTPS egress allowlist bypass via TLS SNI domain fronting |

### Unverified Leads

The following leads surfaced during web searches could not be verified from primary sources due to outbound HTTP 403 proxy restrictions or missing primary advisory entries in this session, and are **not** used in Stage A claims, Stage B recommendations, or the source table above:

- Claude Code web/sandboxing docs (`https://code.claude.com/docs/en/claude-code-on-the-web`, `https://code.claude.com/docs/en/sandboxing`, and the "84% fewer permission prompts" figure from search summaries): returned HTTP 403.
- OpenAI Codex web docs (`https://developers.openai.com/codex/guides/agents-md`, `https://developers.openai.com/codex/cloud/internet-access`): returned HTTP 403.
- Cursor cloud agent docs & schema (`https://cursor.com/docs/cloud-agent`, `https://cursor.com/schemas/environment.schema.json`): returned HTTP 403 (schema field names were verified through `agnix`'s `cursor.rs` validator, while Cursor's default base image tools remain unverified).
- Google Jules environment docs (`https://jules.google/docs/environment`): returned HTTP 403.
- arXiv papers (`https://arxiv.org/abs/2111.00169`, `https://arxiv.org/abs/2602.11988`): blocked by sandbox proxy (Trojan Source was verified via `nickboucher/trojan-source` instead).
- Pillar Security "Rules File Backdoor" (`pillar.security`), Koi Security "GlassWorm" (`koi.security`), Legit Security "CamoLeak", `CVE-2025-54135` ("CurXecute"), `CVE-2025-54136` ("MCPoison"), `CVE-2021-42574` NVD record, and Factory.ai proprietary Agent Readiness docs (`factory.ai`): primary vendor/NVD URLs returned HTTP 403 or had no matching GitHub Advisory Database entry.
- Exact `ubuntu:26.04@sha256:...` multi-arch manifest digest on Docker Hub: not queried during Stage A (to be resolved in Stage C if `G2` is approved).

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts

- `template/.github/workflows/agents-verify.yml.jinja`, `.github/workflows/agents-verify.yml`, and `tests/snapshots/polyglot/.github/workflows/agents-verify.yml`
- `template/.github/workflows/{% if 'copilot' in providers %}copilot-setup-steps.yml{% endif %}.jinja` and `.github/workflows/copilot-setup-steps.yml`
- `template/.config/mise/tasks/agents/verify.jinja`, `.config/mise/tasks/agents/verify`, and `template/.config/mise/tasks/core/lint.jinja`
- `template/.config/mise/tasks/agents/gen.jinja`, `.config/mise/tasks/agents/gen`, `compile.jinja`, `links.jinja`, `hook.jinja`
- `template/.config/agnix.toml.jinja`, `.config/agnix.toml`, `template/.config/agents.toml.jinja`, `.config/agents.toml`, `template/.config/blocks.toml.jinja`, `.config/blocks.toml`
- `template/.devcontainer/devcontainer.json.jinja`, `template/mise.toml.jinja`, `template/.github/CONTRIBUTING.md.jinja`, `includes/ci.jinja`, `includes/agents.jinja`
- `blocks/core/{block.toml,mise.toml.jinja,tools.toml.jinja}`, `blocks/rust/{block.toml,mise.toml.jinja,tools.toml.jinja}`, `blocks/docs/block.toml`, `blocks/node/block.toml`, `blocks/oci/block.toml`, `blocks/web/block.toml`, `blocks/desktop/block.toml`, and `blocks/{api,cli,contract,db,notebooks,python,python-ext,wasm}/block.toml`
- `.config/mise/mise.lock`, `.cursor/environment.json`, `.codex/config.toml`
- `docs/project/agents/{index,cloud,scheduled}.md`, `docs/guides/agents.md`
- `tests/integration/{test_rendered_scripts,test_render_structure,test_root_files}.py`, `tests/renders/test_render_verbs.py`

### PRD Task Row Clarifications & Cross-Task Updates (`2026-11-28`)

Three clarifications in `plans/docs-deep-dives-prd.md` (`line 180`) plus cross-task updates verified on disk (`2026-11-28`) apply before Stage C/D:

1. **`project/agents/*.md` generation:** `docs/project/agents/{index,cloud,scheduled}.md` are generated by `.config/mise/tasks/agents/gen` from `.config/agents.toml`, `.config/blocks.toml`, and `.agents/skills/`, not hand-authored templates.
2. **"Cloud setup configs" scope:** Only `.cursor/environment.json` and `.github/workflows/copilot-setup-steps.yml` live in-repo; Claude Code on the web, Codex cloud, and Jules keep setup outside the repository, and `copilot-setup-steps.yml` applies only to GitHub Actions-backed Copilot sessions and code review (not Cloud Sandboxes).
3. **`T01`–`T17` landed + `T18`/`T19` in-progress state (`2026-11-28`):**
   - **Zero-SaaS CI/CD (`T09`, `T10`, `T15`):** `includes/ci.jinja:118-135` replaced `step-security/harden-runner` with open-source `bullfrogsec/bullfrog@7dee337d... # v0.11.1` (no `api-token`, `$GITHUB_STEP_SUMMARY` only); `agents-verify.yml.jinja` now schedules weekly verification off-`:00` (`cron: "37 8 * * 0"`, `line 18`), omits `bullfrog` on its `container:` job (`line 60`), adds `bullfrog` in `audit` mode on `agnix` (`line 99`) and `copilot-setup-steps.yml` (`line 28`), and appends `{{ ci.failure_notice(["verify", "agnix"]) }}` (`line 112`, making 3 jobs: `verify`, `agnix`, `ci-failure`). However, neither `agents-verify.yml` nor `copilot-setup-steps.yml` declares explicit `cache-mode:`, and `tests/integration/test_github_files.py:908` still asserts 2 jobs (`{"verify", "agnix"}`).
   - **`T17` (Completed `2026-11-28`):** Landed `check_agnix()` directly inside `verify.jinja:231, 373-381`, hardened `check_mcp()` for `-p`/`--package`/`--from`/`--with`/`-w` flags and cleartext non-local `http://` (`lines 308-370`), added `"docs/concepts/**"` to `agnix.toml.jinja:9` `exclude`, expanded `[protected] paths` to all 12 `MISE_CONFIG` globs + provider dirs in `agents.toml.jinja`, and bumped `gh-aw` to `1.3.1` (`T12`).
   - **`T18` (In Progress — `.renders/t18-protected-files.patch` unapplied; tests/docs landed):** Added `TestVerifyBudget` regressions (`test_rendered_scripts.py:1091-1234`) including `test_check_hidden_blocks_extended_unicode_and_github_surfaces` (`line 1195`) which asserts `"Emoji \u2705\ufe0f ok\n"` (`U+FE0F`) passes — directly conflicting with an initial `D3.1=A` pick. `.renders/t18-protected-files.patch` also adds `--files-only` (`verify.jinja`), invokes `agents/verify --files-only` inside `core/lint.jinja` (which runs `agnix` inside `ci-ok`, overlapping `agents-verify.yml`'s PR trigger), adds `\u061c`, `\u206a-\u206f`, `\U000e0100-\U000e01ef` plus `.github/{agents,instructions}/**/*` to `verify.jinja`, and updates `gen.jinja:1336`'s Copilot row in `cloud_page()`.
   - **`T19` (In Progress — `.renders/t19-protected-patches.patch` unapplied):** Touches `gen.jinja:520,842` and `_community.py.jinja`; zero line overlap with `T20`'s edits in `gen.jinja` (`lines 408, 500, 1306-1356`).

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup (`2026-11-28`) | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Bare-container readiness proof & zero-SaaS CI/CD** | Execute non-interactive bootstrap + documented tasks in a bare `Ubuntu 26.04` container matching `ubuntu-latest`, with explicit `cache-mode` and zero SaaS dependencies | `agents-verify.yml.jinja` runs on `cron: "37 8 * * 0"`, `.copier-answers.yml` push, PR paths, and dispatch inside `container: ubuntu:24.04@sha256:9c7f200c...` (`line 53`), omitting `bullfrog` on `container:` (`line 60`), running `bullfrog` `audit` on `agnix` (`line 99`) and `ci-failure` (`line 112`). Neither `agents-verify.yml` nor `copilot-setup-steps.yml` sets `cache-mode`, and `test_github_files.py:908` still expects 2 jobs (`{"verify", "agnix"}`). | **Minor (`G2` / `D1.2=A`, `G11` / `D1.3`):** Container is still `ubuntu:24.04`; `cache-mode` unset; `test_github_files.py:908` fails on `ci-failure`. | Updating the digest, setting `cache-mode`, and fixing `line 908` aligns `agent-ready` with zero-SaaS `pr.yml`/`maintenance.yml` conventions. |
| **Setup block & `AGENTS.md` / `rustup` parity** | `AGENTS.md` and cloud docs must state every prerequisite a bare container needs; `curl \| sh` bootstrap should fail fast over TLS | `gen.jinja:500, 1306-1312` emits `mise trust && mise run setup`, bare `curl https://mise.run \| sh`, and `apt-get install -y` from `block.system`, omitting conditional `rustup` (`blocks/rust/mise.toml.jinja:12-16`, `agents-verify.yml.jinja:79-84`) and saying `"C toolchain or these libraries"` even for `core`-only renders. | **Major (`G3` / `D4.3=A`, `G8` / `D4.4=A`):** Bare cloud sandboxes on `rust`-enabled renders fail `rust:setup`; unflagged `curl` can pipe non-200 error HTML to `sh`. | Adding conditional `rustup` instructions + `--proto '=https' --tlsv1.2 -fsSL` fixes cold-start parity cleanly. |
| **`agents:verify` checks & test coverage** | Verify setup budget, all documented tasks, derived currency, context budgets, skills, Unicode, and MCP rules—and test every helper offline | `T06`/`T17`/`T18` added 5 tests under `TestVerifyBudget` (`test_rendered_scripts.py:1091-1234`: 24KB cap, MCP flags/HTTP, `agnix`, extended Unicode, `--files-only`). Remaining gaps: `setup_commands()`, `check_skills()` (plus `agentskills.io` `<= 64`-char `[a-z0-9-]` `name` regex), `MAX_LINES`/`MAX_CHAIN`, and docstring drift (`verify.jinja:18-20`, `agents-verify.yml.jinja:8-10`). | **Minor (`G5` / `D3.2=A`):** Partial test coverage; missing skill `name` syntax check locally; docstring drift. | Completing `TestVerifyBudget` and fixing docstrings protects every helper offline without duplicating `T06`/`T17`/`T18` tests. |
| **`agnix` config, scoping & PR deduplication** | Keep `.agnix.toml` aligned with current schema, run one clear PR gate (`ci-ok`) without redundant duplicate runs, and upload SARIF on default branch | `T17` already added `check_agnix()` to `verify.jinja:231, 373-381` and excluded `docs/concepts/**` in `agnix.toml.jinja:9`. `T18`'s patch wires `agents/verify --files-only` into `core:lint`, running `agnix` on every PR inside required `ci-ok`, overlapping `agents-verify.yml`'s path-filtered `pull_request` trigger (where PR SARIF is discarded). | **Minor (`G6` / `D1.1` Confirm; `D2.1=A`, `D2.2=A`):** Once `T18` lands, keeping `pull_request:` on `agents-verify.yml` runs `agnix` twice on agent-file PRs. | Removing redundant `pull_request:` from `agents-verify.yml` makes `ci-ok` the single PR gate while keeping `agents-verify.yml` lean for scheduled proof + SARIF. |
| **Invisible Unicode & agent-file scope** | Scan every agent-loaded instruction, hook, override, and workflow file for BiDi, zero-width chars, Tags, and Variation Selectors | `T18`'s `.renders/t18-protected-files.patch` expands `HIDDEN` to `\u061c`, `\u206a-\u206f`, `\U000e0100-\U000e01ef` and adds `.github/{agents,instructions}/**/*`, while `test_rendered_scripts.py:1195` explicitly asserts `"Emoji \u2705\ufe0f ok\n"` (`U+FE0F`) passes. Omitted: `\u034f`, `\u180e`, Hangul fillers (`\u115f`, `\u1160`, `\u3164`, `\uffa0`), `\ufe00-\ufe0e`, `**/AGENTS.override.md`, and `.github/workflows/copilot-setup-steps.yml`. | **Conflict (`G4` / `D3.1` Confirm):** Initial `D3.1=A` pick blocks `U+FE0F` and breaks `T18`'s committed test/doc; exempting `U+FE0F` (`D3.1=B`) preserves `T18` parity. | Exempting `U+FE0F` closes every non-emoji selector/filler gap cleanly without reverting `T18`; overriding to `A` requires updating `T18`'s test and doc. |
| **MCP lint & transport hygiene** | Ban literal secrets, unpinned stdio packages, cleartext non-local `http://`, and deprecated `HTTP+SSE` | `verify.jinja:293-370` (`T17`) enforces `SECRET_VALUE`, `type == "sse"` / `/sse`, cleartext non-local `http://`, `@latest`, and flag-aware `npx`/`pnpx`/`bunx`/`uvx`/`pipx` pins. | **None (`Keep`):** Verified complete in `T17`. | `agnix` also validates rendered JSON/TOML MCP files. |
| **Cloud sandbox `hosts`, `system` & Copilot setup** | Separate Actions-backed setup from Cloud Sandboxes, document `Settings -> Copilot -> MCP servers` + `Agents` secrets (`COPILOT_MCP_*`), keep cloud sessions secret-free | `T18`'s patch updates `cloud_page()`'s Copilot table row (`gen.jinja:1336`), while `lines 1346, 1356` still point to retired *"Copilot, then Cloud agent"* and *"`copilot` environment"* and `copilot-setup-steps.yml.jinja` lacks an explicit Actions/code-review scope header. | **Major (`G1` / `D4.1=B`, `G10` / `D4.2=A`):** `cloud.md` still names retired GitHub Copilot UI/environment labels. | Updating `cloud_page()` (preserving `T18` L1336) and adding the `copilot-setup-steps.yml` scope header closes drift cleanly. |
| **Cursor Cloud Agent `.cursor/environment.json`** | Ensure `.cursor/environment.json` works even on a base environment without `mise` preinstalled | `gen.jinja:408` emits `{"install": "mise run --quiet setup"}` without checking/installing `mise` or running `mise trust` first. | **Minor (`G7` / `D4.5=A`):** Exits `127` on fresh Cursor Cloud VMs lacking `mise`. | Wrapping `install` in an idempotent `command -v mise \|\| ...` bootstrap fixes cold starts. |
| **Concept essay & `T01`–`T19` doc alignment** | Present newcomer-first architectural rationale & cross-task consistency without gap-ID jargon | Pending Stage D essay (`D5.1`); sibling docs (`T06`, `T10`, `T15`, `T17`, `T18`) reference `agents-verify.yml` job count ("two-job") and PR triggers. | **Open (`G11` / `D5.1` Confirm):** Confirm newcomer-first framing + surgical parity updates across sibling concept docs. | Keeps all `T01`–`T20` concept pages internally consistent. |

### Derivations & Design Rules (`D1`–`D6`, `R1`–`R6`)

| ID | Derivation / Design Rule | Evidence & Confidence |
| :--- | :--- | :--- |
| **D1 -> R1** | `actions/runner-images` maps `ubuntu-latest` to Ubuntu 26.04, `includes/ci.jinja:66` pins `ubuntu-26.04`, and `T09`/`T15` added `bullfrog` + `ci-failure` + `cache-mode` conventions -> **R1:** Pin `agents-verify.yml` container to `ubuntu:26.04@sha256` (`D1.2=A`), set `cache-mode` (`D1.3`), and fix `test_github_files.py:908` for `ci-failure`. | `Fact · H` ([runner-images](https://github.com/actions/runner-images/blob/main/README.md)) + `Observed · H` (`ci.jinja:66`, `agents-verify.yml.jinja:18,60,99,112`) |
| **D2 -> R2** | `T17` landed `check_agnix()` in `verify.jinja` and `T18` runs `agents/verify --files-only` inside `core:lint` (`ci-ok`) -> **R2:** Keep `mise`-pinned `agnix` under `.config/agnix.toml` (`D2.1=A`, `D2.2=A`) and drop duplicate `pull_request` trigger from `agents-verify.yml` (`D1.1`). | `Fact · H` ([agnix docs](https://github.com/agent-sh/agnix/blob/main/docs/CONFIGURATION.md)) + `Observed · H` (`verify.jinja:373-381`, `t18-protected-files.patch`) |
| **D3 -> R3** | `agnix` excludes security scanning (`SECURITY-MODEL.md`) and `T18` landed `test_rendered_scripts.py:1195` (`U+FE0F` allowed) -> **R3:** Expand non-emoji Unicode/globs cleanly (resolving `U+FE0F` vs. `T18` in `D3.1`), add `agentskills.io` `name` regex, and complete `TestVerifyBudget` (`D3.2=A`). | `Fact · H` ([Trojan Source](https://github.com/nickboucher/trojan-source/blob/main/README.md), [Agent Skills](https://github.com/agentskills/agentskills/blob/main/docs/specification.mdx)) + `Observed · H` (`test_rendered_scripts.py:1195`) |
| **D4 -> R4** | `rust:setup` requires `rustup` and Cursor cloud VMs may lack `mise` -> **R4:** Make every generated bootstrap (`AGENTS.md`, `cloud.md`, `.cursor/environment.json`) self-contained with TLS fail-fast `curl` and conditional `rustup` (`D4.3=A`, `D4.4=A`, `D4.5=A`). | `Observed · H` (`blocks/rust/mise.toml.jinja:12-16`, `gen.jinja:408,500,1306`) |
| **D5 -> R5** | GitHub separated Cloud Sandboxes from Actions `copilot-setup-steps.yml` and moved MCP/secrets to `Settings -> Copilot -> MCP servers` and `Agents` secrets -> **R5:** Update `cloud_page()` (keeping `T18` L1336) and add header comment in `copilot-setup-steps.yml.jinja` (`D4.1=B`, `D4.2=A`). | `Fact · H` ([Copilot Env Docs](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/customize-the-agent-environment)) + `Observed · H` (`gen.jinja:1335-1358`) |
| **D6 -> R6** | Unverified Cursor egress behavior risks breaking package fetches -> **R6:** Keep single-source `block.toml` `hosts`/`system` and defer `.cursor/environment.json` `egressAllowlist` until live-tested (`S2`, `D4.5=A`). | `Observed · H` ([`cursor.rs`](https://github.com/agent-sh/agnix/blob/main/crates/agnix-core/src/rules/cursor.rs)) + `Open` (Cursor live build) |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

In the ideal end state, every rendered repository proves non-interactive setup and documented tasks in a bare `ubuntu-26.04` container, runs non-redundant `agnix` and Unicode checks locally and in zero-SaaS CI (`bullfrog` + explicit `cache-mode`), and ships accurate zero-secret cloud-sandbox manifests.

- **Executable clean-container proof matching `ubuntu-latest`:** Weekly verification runs inside a digest-pinned `ubuntu-26.04` container ([`actions/runner-images`](https://github.com/actions/runner-images/blob/main/README.md)) proving non-interactive setup within 5 minutes and passing every documented verb ([Copilot Environment docs](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/customize-the-agent-environment)).
- **Single-pass PR gate + scheduled zero-SaaS SARIF:** `T17`'s `check_agnix()` runs inside `T18`'s `core:lint` (`agents:verify --files-only`) under required `ci-ok`, while `agents-verify.yml` stays lean for weekly container proof (`37 8 * * 0`), `cache-mode: none`, open-source `bullfrog` egress auditing, default-branch SARIF upload ([`codeql-action`](https://github.com/github/codeql-action/releases)), and `ci-failure`.
- **Complete invisible-Unicode, skill, budget, and MCP enforcement:** `agents:verify` enforces [Agent Skills](https://github.com/agentskills/agentskills/blob/main/docs/specification.mdx) `name` syntax and `description <= 1024`, [Codex `32 KiB`](https://github.com/openai/codex/blob/main/codex-rs/core/src/config/mod.rs) chain budgets, [MCP `2025-11-25`](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2025-11-25/basic/transports.mdx) Streamable HTTP / pinned packages, and full invisible-Unicode sweeps ([Trojan Source](https://github.com/nickboucher/trojan-source/blob/main/README.md), [`agnix` `SECURITY-MODEL.md`](https://github.com/agent-sh/agnix/blob/main/knowledge-base/SECURITY-MODEL.md))—guarded by offline pytest tests.
- **Self-contained bootstrap with fail-fast TLS:** `AGENTS.md`, `cloud.md`, and `.cursor/environment.json` bootstrap `mise` using `--proto '=https' --tlsv1.2 -fsSL`, run `mise trust`, install `rustup` when `rust` is enabled, and invoke `mise run setup` without prompts.
- **Zero-secret cloud sandboxes with current GitHub platform boundaries:** Dev/test cloud sessions hold zero CI/release secrets; `cloud.md` cleanly separates [Cloud Sandboxes](https://docs.github.com/en/copilot/concepts/security-governance-and-network-settings/about-cloud-sandboxes) from Actions-backed `copilot-setup-steps.yml` (also reused by Copilot code review) and documents [`Settings -> Copilot -> MCP servers`](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/configure-mcp-servers) plus [`Settings -> Secrets and variables -> Agents`](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/configure-secrets-and-variables) (`COPILOT_MCP_*`).
- **Single-source egress and system manifests per block:** `blocks/*/block.toml` (`hosts`, `system`) drives `agents-verify.yml` apt installs, `cloud.md` allowlists, and `gh-aw` [AWF `network.allowed`](https://github.github.com/gh-aw/reference/network/) rules without manual duplication.

#### 2. Directory & File Structure: Current vs. Ideal

```text
Current Repo Setup (Live + Unapplied T18/T19 Patches, 2026-11-28)
├── blocks/
│   ├── core/{block.toml,tools.toml.jinja}    # [keep] hosts/system + agnix 0.61.0 + gh-aw 1.3.1 (T12)
│   └── {docs,node,oci,rust,web,desktop}/block.toml  # [keep] conditional hosts/system
├── includes/{ci,agents}.jinja                # [keep] bullfrog v0.11.1 (T09), ubuntu-26.04 map, AWF hosts()
├── template/
│   ├── .config/
│   │   ├── agnix.toml.jinja                  # [locked - D2.1=A, D2.2=A] Generic + docs/concepts/** (T17)
│   │   ├── agents.toml.jinja                 # [keep - S3] 12 MISE_CONFIG globs + provider locks (T17)
│   │   └── mise/tasks/
│   │       ├── core/lint.jinja               # [patch - T18] calls agents/verify --files-only
│   │       └── agents/
│   │           ├── verify.jinja              # [confirm - D3.1/D3.2=A] T17 check_agnix(); T18 patch adds --files-only & U+FE0F exemption
│   │           └── gen.jinja                 # [locked - D4.1=B, D4.3-5=A] T18 patch L1336; T19 patch L520/842
│   └── .github/workflows/
│       ├── agents-verify.yml.jinja           # [confirm - D1.1/D1.2=A/D1.3] ubuntu:24.04; 37 8 * * 0; bullfrog; ci-failure; no cache-mode; PR trigger
│       └── copilot-setup-steps.yml.jinja     # [locked/confirm - D4.1=B/D4.2=A/D1.3] bullfrog audit; no cache-mode
├── docs/project/agents/{index,cloud,scheduled}.md  # [locked - D4.1/D4.3/D4.4] derived by agents:gen ('docs')
├── docs/concepts/agents/                     # [confirm - D5.1] T20 newcomer-first essay pending
├── .cursor/environment.json                  # [locked - D4.5=A] bare install ('cursor')
└── tests/
    ├── integration/test_github_files.py      # [fix - D1.3] L908 expects 2 jobs (ignores ci-failure)
    ├── integration/test_rendered_scripts.py  # [confirm - D3.1/D3.2=A] 5 tests incl. T18 U+FE0F emoji test
    └── snapshots/{minimal,general,python,polyglot}/  # [change] refreshed after Stage C
```

```text
Ideal Target Setup (Template & Rendered Paths)
├── blocks/
│   ├── core/{block.toml,tools.toml.jinja}    # [keep - S2/S4] hosts/system + agnix 0.61.0
│   └── {docs,node,oci,rust,web,desktop}/block.toml  # [keep - S2] conditional system & hosts
├── includes/{ci,agents}.jinja                # [keep - S5] bullfrog v0.11.1 + runner pins & AWF network rules
├── template/
│   ├── .config/
│   │   ├── agnix.toml.jinja                  # [locked - D2.1=A, D2.2=A] .config/agnix.toml (Generic)
│   │   ├── agents.toml.jinja                 # [keep - S3] providers, [protected], [mcp.servers]
│   │   └── mise/tasks/
│   │       ├── core/lint.jinja               # [confirm - D1.1] T18 --files-only runs check_agnix() in ci-ok
│   │       └── agents/
│   │           ├── verify.jinja              # [confirm - D3.1/D3.2=A] extended HIDDEN/AGENT_FILES, skill name regex, docstring
│   │           └── gen.jinja                 # [locked - D4.1=B, D4.3-5=A] Copilot UI, rustup, TLS curl, Cursor
│   └── .github/workflows/
│       ├── agents-verify.yml.jinja           # [confirm - D1.1/D1.2=A/D1.3] ubuntu:26.04@sha256, cache-mode, no dup PR trigger
│       └── copilot-setup-steps.yml.jinja     # [locked/confirm - D4.1=B/D4.2=A/D1.3] scope comment + cache-mode
├── docs/project/agents/{index,cloud,scheduled}.md  # [locked - D4.1=B/D4.3/D4.4] derived cloud.md ('docs')
├── docs/concepts/agents/agent-verification-and-cloud-sandboxes.md  # [confirm - D5.1] newcomer-first essay + cross-links
├── .cursor/environment.json                  # [locked - D4.5=A] derived idempotent mise bootstrap ('cursor')
└── tests/
    ├── integration/test_github_files.py      # [fix - D1.1/D1.3] verify {verify, agnix, ci-failure}
    ├── integration/test_rendered_scripts.py  # [confirm - D3.1/D3.2=A] full agents:verify suite + U+FE0F aligned
    └── snapshots/{minimal,general,python,polyglot}/  # [change] synced via mise run snapshots
```

#### 3. Architecture & Execution Flows: Current vs. Ideal

##### Flow Pair 1: Verification & Linting Flow

Current (As-Is):

```mermaid
flowchart LR
    pytest["5 verify tests and L908 2-job bug"] --> local["Local agents:verify with T17 check_agnix"]
    local --> t18["T18 patch adds --files-only and U+FE0F exemption"]
    t18 --> pr["PR runs agnix in ci-ok and agents-verify.yml"]
    pr --> weekly["Weekly verify in ubuntu:24.04 without cache-mode"]
    weekly --> sarif["Non-PR SARIF plus bullfrog audit and ci-failure"]
```

Ideal (Target):

```mermaid
flowchart LR
    pytest["Full offline agents:verify tests and 3-job check"] --> local["Local agents:verify runs checks plus agnix"]
    local --> unicode["Full HIDDEN and AGENT_FILES plus skill name regex"]
    unicode --> pr["PR runs single-pass core:lint --files-only in ci-ok"]
    pr --> weekly["Weekly verify in ubuntu:26.04 with cache-mode none"]
    weekly --> sarif["Non-PR SARIF plus bullfrog audit and ci-failure"]
```

##### Flow Pair 2: Zero-Secret Cloud Sandbox & Bootstrap Flow

Current (As-Is):

```mermaid
flowchart LR
    blocks["blocks.toml hosts and system"] --> gen["agents:gen task"]
    toml["agents.toml providers and mcp"] --> gen
    gen --> agentsmd["AGENTS.md without rustup and plain curl"]
    gen --> cloudmd["cloud.md with retired Copilot UI and copilot env"]
    gen --> cursorenv[".cursor/environment.json assumes mise installed"]
    copilotwf["copilot-setup-steps.yml with bullfrog and no cache-mode"] --> zero["Zero-secret setup"]
```

Ideal (Target):

```mermaid
flowchart LR
    blocks["blocks.toml hosts and system"] --> gen["agents:gen task"]
    toml["agents.toml providers and mcp"] --> gen
    gen --> agentsmd["AGENTS.md with TLS curl and conditional rustup"]
    gen --> cloudmd["cloud.md separates Actions vs Sandboxes and Agents secrets"]
    gen --> cursorenv[".cursor/environment.json bootstraps mise idempotently"]
    copilotwf["copilot-setup-steps.yml with scope comment and cache-mode"] --> zero["Zero-secret sessions and COPILOT_MCP_ isolation"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -&gt; Ideal Action | Gap / Decision |
| :--- | :--- | :--- | :--- | :--- |
| `.github/workflows/agents-verify.yml` | `Template-managed` (`template/.github/workflows/agents-verify.yml.jinja`) | Verification & Linting Flow (`verify` container + `agnix` SARIF + `ci-failure`) | Bump `ubuntu:24.04` digest to `ubuntu:26.04`; set `cache-mode`; remove duplicate `pull_request` trigger per `D1.1`; align comments | `G2`, `G5`, `G9`, `G11` · `D1.1`, `D1.2`, `D1.3`, `D3.2` |
| `.github/workflows/copilot-setup-steps.yml` | `Template-managed` (`template/.github/workflows/{% if 'copilot' in providers %}copilot-setup-steps.yml{% endif %}.jinja`) | Cloud Sandbox & Bootstrap Flow (Copilot Actions sessions + code review; `bullfrog` audit) | Add Actions/code-review scope comment (`D4.1=B`) and `cache-mode` (`D1.3`); keep minimal triggers/services (`D4.2=A`) | `G10`, `G11` · `D1.3`, `D4.1`, `D4.2` |
| `.config/mise/tasks/agents/verify` | `Template-managed` (`template/.config/mise/tasks/agents/verify.jinja`) | Verification & Linting Flow (setup timer, verbs, currency, budgets, skills, Unicode, MCP, local `agnix`) | `T17` landed `check_agnix()`; align `T18` `--files-only` & `U+FE0F` (`D3.1`), add skill `name` syntax regex & docstring sync (`D3.2=A`) | `G4`–`G6` · `D1.1`, `D3.1`, `D3.2` |
| `.config/mise/tasks/core/lint` | `Template-managed` (`template/.config/mise/tasks/core/lint.jinja`) | Verification & Linting Flow (`mise run check` & required `ci-ok` gate) | `T18` patch adds `agents/verify --files-only` (invokes `check_agnix()` unless decoupled per `D1.1`) | `D1.1` |
| `.config/mise/tasks/agents/gen` | `Template-managed` (`template/.config/mise/tasks/agents/gen.jinja`) | Cloud Sandbox & Bootstrap Flow (generates `AGENTS.md`, `cloud.md`, `.cursor/environment.json`) | Update Copilot UI/secret docs (preserving `T18` L1336), conditional `rustup`, TLS `curl` flags, idempotent Cursor `install` | `G1`, `G3`, `G7`, `G8` · `D4.1`, `D4.3`–`D4.5` |
| `.config/agnix.toml` | `Template-managed` (`template/.config/agnix.toml.jinja`) | Verification & Linting Flow (consumed by `agnix` in CI and local runs) | Keep `.config/agnix.toml` + `Generic` mode (plus `T17`'s `docs/concepts/**` exclude) | `G6` · `D2.1`, `D2.2` |
| `.config/agents.toml` | `Seed-once` / `Project-owned` (`template/.config/agents.toml.jinja`) | Both flows (providers, `[protected]`, `[mcp.servers]`; consumed by `agents:gen` and `agents:verify`) | Keep as-is; `T17` synced all 12 `MISE_CONFIG` globs & provider locks | `S3` |
| `.config/blocks.toml` & `blocks/*/block.toml` | `Template-managed` / `Block-fragment` (`blocks/*/block.toml`) | Cloud Sandbox & Verification flows (`hosts`, `system` consumed by `agents-verify.yml`, `agents:gen`, `includes/agents.jinja`) | Keep single-source `hosts` and `system` declarations intact | `S2` |
| `blocks/core/tools.toml.jinja` & `.config/mise/mise.lock` | `Block-fragment` / `Derived` (`mise lock`) | Verification & Linting Flow (pins `github:agent-sh/agnix = "0.61.0"`, `gh-aw = "1.3.1"`) | Keep `0.61.0` pin and `mise.lock` checksums | `S4` |
| `AGENTS.md`, `docs/project/agents/{index,cloud,scheduled}.md` | `Derived` (`mise run agents:gen`; `docs/` gated on `'docs' in enabled_blocks`) | Cloud Sandbox & Bootstrap Flow (human/agent setup & egress docs; checked by `agents:gen --check`) | Regenerated with updated `rustup`, TLS `curl`, and Copilot MCP/Agents docs | `G1`, `G3`, `G8` · `D4.1`, `D4.3`, `D4.4` |
| `docs/concepts/agents/agent-verification-and-cloud-sandboxes.md` | `Generator-only` (`zensical.toml`, `docs/concepts/index.md`, sibling links) | Stage D concept documentation | Write newcomer-first architectural essay (zero gap-ID jargon); sync `T06`/`T10`/`T15`/`T17`/`T18` links & job counts | `G11` · `D5.1` |
| `.cursor/environment.json` & `.codex/config.toml` | `Derived` (`mise run agents:gen` per enabled provider) | Cloud Sandbox & Bootstrap Flow (Cursor VM `install`, Codex `sandbox_mode = "workspace-write"`) | Update Cursor `install` to idempotent `mise` bootstrap; keep Codex TOML | `G7` · `D4.5` |
| `tests/integration/test_{github_files,rendered_scripts}.py` & `tests/snapshots/**` | `Generator-only` | Enforces `agents:verify`, workflow policies, and render parity (`mise run test-int`) | Fix `L908` `ci-failure` set bug, align `U+FE0F` test, complete remaining `agents:verify` tests, refresh `snapshots/` | `G5`, `G11` · `D1.1`, `D1.3`, `D3.1`, `D3.2` |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Locked decisions carried forward (`9` of `13`):** `D1.2=A` (`ubuntu:26.04@sha256` digest), `D2.1=A` (`.config/agnix.toml`), `D2.2=A` (`Generic` mode with `T17` exclude), `D3.2=A` (remaining `agents:verify` tests + skill `name` regex + docstring sync), `D4.1=B` (`cloud_page()` + `copilot-setup-steps.yml` scope header), `D4.2=A` (minimal triggers/services), `D4.3=A` (conditional `rustup` + wording fix), `D4.4=A` (TLS fail-fast `curl`), and `D4.5=A` (idempotent Cursor `mise` bootstrap).
- **Pending confirmations & `T18`/`T19` patch coordination (`4` decisions + `1` ordering question):** Confirm `D1.1` (deduplicate PR `agnix` trigger now that `T17`+`T18` run `check_agnix()` in `ci-ok`), `D1.3` (explicit `cache-mode` + fix `T18`'s `test_github_files.py:908` `ci-failure` assertion), `D3.1` (exempt `U+FE0F` per `T18` vs. block all Variation Selectors), and `D5.1` (newcomer-first concept doc + sibling doc parity), plus whether `.renders/t18-protected-files.patch` & `.renders/t19-protected-patches.patch` will be applied before T20 Stage C begins.
- **Cross-topic dependencies & boundaries:** Syncs with `T01` (`.config/mise/tasks/` layout & `.config/` centralization), `T06` (`AGENTS.md`, removed `CLAUDE.md`/`XP-008`, `MAX_FILE_BYTES`), `T07` (`mise` verbs), `T09`/`T10`/`T15` (zero-SaaS `bullfrog`, `cache-mode`, `37 8 * * 0`, `ci-failure`), `T12` (`gh-aw 1.3.1`), `T17` (`check_agnix()`, `check_mcp()`, `docs/concepts/**` exclude), `T18` (`--files-only`, `U+FE0F` test, `cloud_page()` L1336, threat model), and `T19` (AI policy & disclosure).
- **What we intentionally keep as-is (`S1`–`S5`):** Universal `mise run setup` across local/CI/cloud (`S1`), single-source `block.toml` `hosts`/`system` (`S2`), zero-secret cloud sessions with `COPILOT_MCP_*` isolation (`S3`), `mise`-pinned `agnix` binary over the `agent-sh/agnix` GitHub Action (`S4`), and zero-SaaS `bullfrog` `audit` + `37 8 * * 0` cron + `ci-failure` + non-PR SARIF gating (`S5`).

## Stage B — Reconciliation Decision *(Awaiting Final Confirmation)*

> [!IMPORTANT]
> **Paused Before Implementation:** Nine decisions from `DECISIONS: T20` are locked; 4 confirmation points (`D1.1`, `D1.3`, `D3.1`, `D5.1`) plus `T18`/`T19` patch ordering remain open before editing `template/`, `docs/`, or `tests/`.

### Settled Defaults (`S1`–`S5`)

- **`S1` (Universal Setup — `Rec · H · R4`):** Keep `mise run setup` as the single bootstrap across local, CI, and cloud sandboxes (no per-provider Dockerfiles).
- **`S2` (Single Manifest — `Obs · H · R6`):** Keep `blocks/*/block.toml` (`hosts`, `system`) as the sole source for container apt installs, `cloud.md`, and `gh-aw` AWF rules.
- **`S3` (Zero-Secret Cloud — `Fact · H · R5`):** Keep dev/test cloud sessions secret-free and isolate Copilot MCP secrets to `COPILOT_MCP_*`.
- **`S4` (Pinned Binary — `Rec · H · R2`):** Keep `mise`-pinned `github:agent-sh/agnix = "0.61.0"` + `codeql-action/upload-sarif` rather than adding third-party `agent-sh/agnix` Action.
- **`S5` (Zero-SaaS CI, Bullfrog & SARIF — `Obs · H · R1`):** Keep `37 8 * * 0` weekly + `.copier-answers.yml` cadence, open-source `bullfrog` in `audit` mode on `agnix`/`copilot-setup-steps` (skipped on `verify` container per `T09`), `ci-failure` non-PR issue notice (`T15`), non-PR `upload-sarif` gating, and Renovate action pins (`G9`).

### Disposition per Gap (`G1`–`G11` -> Decision IDs `D1.1`–`D5.1`)

| Gap | Decision ID | Blueprint Flow & Target Files | Proposed Path Forward | Disposition | Stage A / Repo Source | Change Cost & Protected Paths | Cost to Leave |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **G1** | `D4.1` (`Locked: B`) | Cloud Bootstrap (`gen.jinja`, `copilot-setup-steps.yml.jinja` -> `cloud.md`) | Update `cloud_page()` (`gen.jinja:1346-1356`, preserving `T18` L1336) for `Settings -> Copilot -> MCP servers` & `Agents` (`COPILOT_MCP_*`) + add Actions/code-review scope header to `copilot-setup-steps.yml.jinja`. | `Locked (Adopt B)` | [Copilot MCP](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/configure-mcp-servers), [Secrets](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/configure-secrets-and-variables) | **Protected:** `.config/mise/**`, `.github/workflows/**`. | Generated `cloud.md` points maintainers to retired UI and environment names. |
| **G2** | `D1.2` (`Locked: A`) | Verification & Linting (`agents-verify.yml.jinja`) | Bump `agents-verify.yml.jinja:53` bare container from `ubuntu:24.04@sha256:...` to digest-pinned `ubuntu:26.04@sha256:...`. | `Locked (Adopt A)` | [`actions/runner-images`](https://github.com/actions/runner-images/blob/main/README.md) | **Protected:** `.github/workflows/**`. | Weekly `agent-ready` tests an older Ubuntu LTS than `ubuntu-latest`. |
| **G3** | `D4.3` (`Locked: A`) | Cloud Bootstrap (`gen.jinja` -> `AGENTS.md`, `cloud.md`) | Emit conditional `rustup` in `AGENTS.md` and `cloud.md` (`gen.jinja:501, 1310-1312`) when `'rust' in src.blocks`, and replace `"C toolchain or these libraries"` (`line 1312`) with `"system packages"` for `core`-only renders. | `Locked (Adopt A)` | [Copilot Environment Docs](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/customize-the-agent-environment) | **Protected:** `.config/mise/**`. | Rust-enabled renders fail `rust:setup` in bare cloud sandboxes. |
| **G4** | `D3.1` (`Confirm`) | Verification & Linting (`verify.jinja`, `test_rendered_scripts.py`) | Resolve `U+FE0F` conflict with `T18` (`test_rendered_scripts.py:1195`): **Recommended (`D3.1=B`)** exempts `U+FE0F` while adding `\u034f`, `\u115f`, `\u1160`, `\u180e`, `\u3164`, `\ufe00-\ufe0e`, `\uffa0`, `**/AGENTS.override.md`, and `.github/workflows/copilot-setup-steps.yml`; or re-confirm `D3.1=A` to override `T18`'s test and doc. | `Confirm` | [Trojan Source](https://github.com/nickboucher/trojan-source/blob/main/README.md), [`test_rendered_scripts.py:1195`](../../tests/integration/test_rendered_scripts.py#L1195) | **Protected:** `.config/mise/**`. | Current `D3.1=A` pick breaks `T18`'s committed `U+FE0F` test unless harmonized. |
| **G5** | `D3.2` (`Locked: A`) | Verification & Linting (`verify.jinja`, `agents-verify.yml.jinja`, `test_rendered_scripts.py`) | Add remaining offline pytest tests (`setup_commands`, `check_skills`, `MAX_LINES`/`MAX_CHAIN`), enforce `agentskills.io` `name` syntax in `verify.jinja:253-270`, and fix docstring/comment drift (`verify.jinja:18-20`, `agents-verify.yml.jinja:8-10`). | `Locked (Adopt A)` | [Agent Skills Spec](https://github.com/agentskills/agentskills/blob/main/docs/specification.mdx) | **Protected:** `.config/mise/**`, `.github/workflows/**`. | Remaining `verify.jinja` helpers stay untested offline and omit `name` syntax validation. |
| **G6** | `D1.1` (`Confirm`), `D2.1`/`D2.2` (`Locked: A`) | Verification & Linting (`verify.jinja`, `core/lint.jinja`, `agents-verify.yml.jinja`, `agnix.toml.jinja`) | Keep `.config/agnix.toml` (`D2.1=A`) and `Generic` + `docs/concepts/**` exclude (`D2.2=A`). Confirm **D1.1=A** *(recommended)* to remove duplicate `pull_request` trigger from `agents-verify.yml.jinja` now that `T17` `check_agnix()` + `T18` `core:lint --files-only` run `agnix` inside `ci-ok`. | `Confirm D1.1` | [`agnix` Docs](https://github.com/agent-sh/agnix/blob/main/docs/CONFIGURATION.md), `T17`/`T18` | **Protected:** `.github/workflows/**`, `.config/mise/**`. | Leaving `pull_request` on `agents-verify.yml` runs `agnix` twice on agent PRs after `T18` lands. |
| **G7** | `D4.5` (`Locked: A`) | Cloud Bootstrap (`gen.jinja` -> `.cursor/environment.json`) | Update `.cursor/environment.json`'s `install` command (`gen.jinja:408`) to idempotently bootstrap and trust `mise` if absent; keep `egressMode`/`egressAllowlist` unset pending live testing. | `Locked (Adopt A)` | [`agnix` `cursor.rs`](https://github.com/agent-sh/agnix/blob/main/crates/agnix-core/src/rules/cursor.rs) | **Protected:** `.config/mise/**`. | Bare Cursor Cloud VMs without `mise` preinstalled exit `127`. |
| **G8** | `D4.4` (`Locked: A`) | Cloud Bootstrap (`gen.jinja` -> `AGENTS.md`, `cloud.md`) | Add `--proto '=https' --tlsv1.2 -fsSL` to `curl https://mise.run \| sh` in `gen.jinja:500, 1306`. | `Locked (Adopt A)` | Repo CI parity (`agents-verify.yml.jinja:82`) | **Protected:** `.config/mise/**`. | Transient curl HTTP errors pipe HTML error pages into `sh`. |
| **G9** | `S5`, `D1.2=A` | Verification & Linting (`agents-verify.yml.jinja`) | Keep `37 8 * * 0` weekly + `.copier-answers.yml` schedule, `bullfrog` `audit` on `agnix`, `ci-failure`, non-PR `upload-sarif`, and Renovate pins. | `Keep` | [`codeql-action`](https://github.com/github/codeql-action/releases), `T09`/`T15` | Zero changes. | None. |
| **G10** | `D4.2` (`Locked: A`) | Cloud Bootstrap (`copilot-setup-steps.yml.jinja`) | Keep `.github/workflows/copilot-setup-steps.yml` minimal (`workflow_dispatch` + path-filtered `pull_request`, `mise run --quiet setup`, no DB services). | `Locked (Adopt A)` | [Copilot Environment Docs](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/customize-the-agent-environment) | Zero structural changes beyond `D4.1=B` comment & `D1.3` `cache-mode`. | None. |
| **G11** | `D1.3`, `D5.1` (`Confirm`) | Zero-SaaS CI Parity & Stage D Doc (`agents-verify.yml.jinja`, `copilot-setup-steps.yml.jinja`, `test_github_files.py`, `docs/concepts/**`) | Confirm **D1.3=A** (set `cache-mode: none` on `agents-verify:verify`, `cache-mode: read` on `copilot-setup-steps.yml`, fix `test_github_files.py:908` `ci-failure` assertion) and **D5.1=A** (newcomer-first concept essay + sync `T06`/`T10`/`T15`/`T17`/`T18` links/job counts). | `Confirm` | `T06`/`T09`/`T10`/`T15`/`T17`/`T18` | **Protected:** `.github/workflows/**`. | `test_github_files.py:908` fails today and sibling docs drift from workflow reality. |

### Planned Stage C System Changes *(Awaiting Confirmation of `D1.1`, `D1.3`, `D3.1`, `D5.1`)*

> [!WARNING]
> **Protected Paths & `T18`/`T19` Coordination:** Stage C touches `.github/workflows/**` and `.config/mise/**` (`[protected]` in `AGENTS.md`). Confirm the 4 open items below plus patch ordering with `.renders/t18-protected-files.patch` and `.renders/t19-protected-patches.patch` before edits start.

- [x] **(`G1`, `G3`, `G7`, `G8` · Locked `D4.1=B`, `D4.3=A`, `D4.4=A`, `D4.5=A` · `.config/mise/**`)** Update `template/.config/mise/tasks/agents/gen.jinja`:
  - `cloud_page()` (`lines 1306-1356`, preserving `T18` `line 1336`): document `Settings -> Copilot -> MCP servers`, `Settings -> Secrets and variables -> Agents` (`COPILOT_MCP_*`), conditional `rustup` + `"system packages"` wording, and `--proto '=https' --tlsv1.2 -fsSL` on `curl`.
  - `agents_md()` (`lines 500-501`): TLS fail-fast `curl` + conditional `rustup` setup when `'rust' in src.blocks`.
  - `.cursor/environment.json` (`line 408`): idempotent `mise` bootstrap + `mise trust` + `mise run --quiet setup`.
- [x] **(`G1`, `G2`, `G5`, `G6`, `G11` · `D1.1`, `D1.2=A`, `D1.3`, `D3.2=A`, `D4.1=B` · `.github/workflows/**`)** Update `template/.github/workflows/agents-verify.yml.jinja` & `copilot-setup-steps.yml.jinja`:
  - Bump container digest (`line 53`) to verified `ubuntu:26.04@sha256:...` (`D1.2=A`), align header comment (`lines 8-10`, `D3.2=A`), apply `D1.1` PR-trigger choice and `D1.3` `cache-mode`, and add Actions/code-review scope header + `cache-mode` to `copilot-setup-steps.yml.jinja` (`D4.1=B`, `D1.3`).
- [x] **(`G4`, `G5`, `G6` · `D1.1`, `D3.1`, `D3.2=A` · `.config/mise/**`)** Update `template/.config/mise/tasks/agents/verify.jinja`:
  - Apply `D3.1` (`U+FE0F` strict blocking + remaining invisible codepoints & globs), enforce `agentskills.io` `name` syntax (`^[a-z0-9]+(?:-[a-z0-9]+)*$`, `<= 64` chars), fix docstrings (`lines 18-20`), and layer cleanly with `T18`'s `--files-only` patch.
- [x] **(`G5`, `G11` · `D1.3`, `D3.1`, `D3.2=A`)** Update `tests/integration/test_{github_files,rendered_scripts}.py`:
  - Fix `test_github_files.py:908` (`{"verify", "agnix", "ci-failure"}` + PR trigger assertion per `D1.1`/`D1.3`) and complete remaining offline `agents:verify` unit tests (`setup_commands`, `check_skills`, `MAX_LINES`/`MAX_CHAIN`, plus `U+FE0F` per `D3.1`).
- [x] **(`G11` · `D5.1` · Stage D + Parity)** Author newcomer-first `docs/concepts/agents/agent-verification-and-cloud-sandboxes.md`, update `zensical.toml`, `docs/concepts/index.md`, `plans/docs-deep-dives-prd.md` (`T20` -> `Done`), and sync sibling links/job counts across `T06`/`T10`/`T12`/`T15`/`T17`/`T18`/`T19` per `D5.1`.
- [x] **(`G1`–`G11` · Propagation & Gates)** Apply `.renders/t20-protected-patches.patch`, run `mise run self && mise run gen && mise run format && mise run snapshots`, and verify `mise run check`, `mise run self --check`, `mise run docs:links`, `mise run docs:prose`, and integration tests.

### Confirmation Points Before Implementation (`4` Decisions + Patch Ordering)

Resolved on `2026-11-28` via `DECISIONS: T20 (CONFIRMED)`: `D1.1=A`, `D1.2=A`, `D1.3=A`, `D2.1=A`, `D2.2=A`, `D3.1=A`, `D3.2=A`, `D4.1=B`, `D4.2=A`, `D4.3=A`, `D4.4=A`, `D4.5=A`, `D5.1=A` (`SETTLED_OVERRIDES: none`, `S1`–`S5` kept).

### Sign-Off Record

- **Decision Status:** `Approved` *(`Pending` | `Awaiting Confirmation` | `Approved` | `Changes Requested`)*
- **Approved By:** `Mark Kurtz (DECISIONS: T20 (CONFIRMED))`
- **Date:** `2026-11-28`
- **Notes:** `Confirmed all 13 decisions: D1.1=A, D1.2=A, D1.3=A, D2.1=A, D2.2=A, D3.1=A, D3.2=A, D4.1=B, D4.2=A, D4.3=A, D4.4=A, D4.5=A, D5.1=A; S1–S5 kept.`

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied & Propagated:**
  - `template/.github/workflows/agents-verify.yml.jinja` (`D1.1=A`, `D1.2=A`, `D1.3=A`) & `template/.github/workflows/{% if 'copilot' in providers %}copilot-setup-steps.yml{% endif %}.jinja` (`D1.3=A`, `D4.1=B`)
  - `.renders/t20-protected-patches.patch` applied by maintainer & propagated via `mise run self && mise run gen`: `template/.config/mise/tasks/agents/verify.jinja` (`D2.1`–`D4.5`, strict `U+FE0F` blocking `D3.1=A`), `template/.config/mise/tasks/agents/gen.jinja` (`D4.1`–`D4.5` cloud/Cursor/rustup bootstrap)
  - `tests/integration/test_github_files.py` (`test_agents_verify_and_core_lint_wiring`, Ruff `E501`/`PLR0915` fixes in `T09`/`T14` assertions) & `tests/integration/test_rendered_scripts.py` (`setup_commands`, `MAX_LINES`/`MAX_CHAIN`, `check_skills`, `test_cloud_bootstrap_rustup_tls_and_cursor_env`, `test_check_hidden_blocks_extended_unicode_and_github_surfaces`)
  - `mise run format` & `mise run snapshots` (`general`, `minimal`, `polyglot`, `python`)
- **Checks Run:**
  - `mise run self --check && mise run gen --check` (`self-hosted files are current`, `Compiled 4 workflows: 4 succeeded`)
  - `mise run check` (exit `0` — `format`, `core:lint` `agnix` `0` errors / `lychee` `799 OK, 0 Errors`, `python:lint` Ruff `All checks passed!`, `python:types`, `249` unit tests passed)
  - `.venv/bin/pytest -n 0 tests/integration/test_github_files.py tests/integration/test_rendered_scripts.py tests/integration/test_docs_site.py -k "not full and not pairwise"` (`2956 passed, 77 skipped, 6837 deselected`)

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/agents/agent-verification-and-cloud-sandboxes.md` *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile; newcomer-first narrative per `D5.1=A`)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, sibling links/consistency across `T06`/`T10`/`T12`/`T15`/`T17`/`T18`/`T19` (`docs/concepts/agents/{agents-md-and-provider-files,agent-skills-hooks-and-mcp,agent-threat-model-and-prompt-injection,ai-policy-and-dco}.md` and `docs/concepts/workflows/{ci-pipeline-and-pr-checks,scheduled-hygiene-and-security-workflows,agent-workflows}.md`), and [PRD](../docs-deep-dives-prd.md) (`T20` -> `Done`, `20 / 44`)
- **Verification Results:**
  - [x] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`)
  - [x] `mise run format --check && mise run check`
  - [x] `mise run docs:build && mise run docs:links && mise run docs:prose` (`0` Vale errors across `66` files, `10463 OK, 0 Errors`)
  - [x] `mise run self --check` (`self-hosted files are current`)

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
