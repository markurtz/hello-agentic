---
title: "Agent Verification and Cloud Sandboxes"
description: "How markurtz/hello-agentic proves non-interactive agent setup in bare Linux containers, lints agent configs with zero duplicate PR checks, and isolates zero-secret cloud coding sandboxes from a single block manifest."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Agent Verification and Cloud Sandboxes

Shipping `AGENTS.md` files, skills, and hook configs makes a repository look agent-ready on paper, yet a coding agent dropped into a fresh cloud sandbox fails immediately if setup hangs on a prompt, lacks an undocumented system package, or reads corrupted configuration files. At the same time, pulling release credentials into cloud dev containers or scanning untrusted pull-request markdown with weak checks turns onboarding speed into a supply-chain liability.

`markurtz/hello-agentic` pairs **executable container proofs** with **static configuration linting** and **zero-secret cloud manifests** built from one declarative source:

- **Prove setup works by running it in an empty container:** Weekly automated runs follow the same bootstrap instructions humans use in a bare Ubuntu container under a strict time budget rather than inferring readiness from file presence.
- **Run fast config and security linting once per pull request:** Every pull request validates budgets, skill metadata, invisible Unicode, pinned MCP rules, and `agnix` lint inside the required core lint gate while default-branch schedules publish Code Scanning SARIF without external SaaS telemetry.
- **Keep cloud coding sessions secret-free and self-bootstrapping:** Dev and test cloud agents inherit single-source host allowlists, fail-fast TLS bootstrap commands, and zero release or CI secrets.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Contributors, maintainers, platform engineers, and teams looking to adopt repeatable agent verification and cloud-sandbox isolation inside `markurtz/hello-agentic` or in an external repository.
> - **Core Surface:** `.config/mise/tasks/agents/verify`, `.config/mise/tasks/core/lint`, `.config/mise/tasks/agents/gen`, `.config/agnix.toml`, `.github/workflows/{agents-verify,copilot-setup-steps,pr}.yml`, `.cursor/environment.json`, `blocks/*/block.toml`, and `docs/project/agents/cloud.md`.
> - **Standards:** [`agent-sh/agnix`](https://github.com/agent-sh/agnix) (`v0.61.0`), [Agent Skills Specification](https://github.com/agentskills/agentskills/blob/main/docs/specification.mdx), [OpenAI Codex Chain Limit](https://github.com/openai/codex/blob/main/codex-rs/core/src/config/mod.rs), [MCP Transports (`2025-11-25`)](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2025-11-25/basic/transports.mdx), [Trojan Source](https://github.com/nickboucher/trojan-source/blob/main/README.md), and [OpenSSF `bullfrog`](https://github.com/bullfrogsec/bullfrog).

## Why Static Checklists and Implicit Setup Fail

Heuristic readiness scorecards—such as checking whether `AGENTS.md`, tests, and CI workflows exist—are fast to compute, yet they miss the four failure modes that break autonomous coding sessions in production:

- **Trial-and-error dependency probing stalls agents:** As [GitHub Copilot's environment documentation](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/customize-the-agent-environment) notes, expecting an agent to infer missing system libraries, toolchains, or interactive prompt flags by failing repeatedly wastes time and burns token budgets cleanly avoided by one deterministic setup contract.
- **Prompt injection and invisible Unicode evade config linters:** [Trojan Source](https://github.com/nickboucher/trojan-source/blob/main/README.md) showed how bidirectional Unicode reorders visible code against logical bytes, and non-rendering code points—zero-width spaces, Unicode Tags, Variation Selectors, and invisible fillers—hide instructions inside plain Markdown files read by agents. Even comprehensive linters like `agnix` explicitly frame themselves in [`SECURITY-MODEL.md`](https://github.com/agent-sh/agnix/blob/main/knowledge-base/SECURITY-MODEL.md) as config linters rather than security scanners, requiring explicit Unicode sweeps alongside lint rules.
- **Workspace configs are executable security boundaries:** Real-world advisories—including PR `.mcp.json` code execution ([`GHSA-8q5r-mmjf-575q`](https://github.com/anthropics/claude-code-action/security/advisories/GHSA-8q5r-mmjf-575q)) and headless CLI workspace auto-trust ([`GHSA-wpqr-6v78-jr5g`](https://github.com/google-github-actions/run-gemini-cli/security/advisories/GHSA-wpqr-6v78-jr5g))—demonstrate that agent instructions, hooks, and MCP servers read untrusted pull-request state unless blocked statically on pull requests.
- **Cloud sandboxes diverge from CI Actions environments:** Hosting vendors have split lightweight **Cloud Sandboxes** from GitHub Actions–backed runners while shifting MCP and secret menus out of legacy deployment environments. Meanwhile, TLS SNI domain-fronting advisories ([`GHSA-x78f-wrrj-4h24`](https://github.com/github/gh-aw/security/advisories/GHSA-x78f-wrrj-4h24)) show that cloud egress controls must pair allowlists with strict credential separation.

## Four-Layer Verification and Zero-Secret Sandbox Model

Instead of splitting checks across ad-hoc shell scripts and SaaS dashboards, `markurtz/hello-agentic` composes four layers driven by `.config/agents.toml` and block manifests (`blocks/*/block.toml`):

```mermaid
flowchart LR
    cfg["agents.toml and block manifests"] --> gen["agents:gen derives docs and Cursor bootstrap"]
    gen --> pr["pr.yml core:lint runs verify --files-only and agnix"]
    pr --> weekly["agents-verify.yml runs bare ubuntu:26.04 verify"]
    weekly --> sarif["Default-branch SARIF upload with bullfrog audit"]
    cfg --> sandbox["Zero-secret cloud sandboxes with TLS bootstrap"]
```

### 1. Executable Clean-Container Readiness (`agents:verify` and `agents-verify.yml`)

Readiness means proving the onboarding contract in an environment with nothing preinstalled. Locally and in CI, `mise run agents:verify` runs four deterministic checks built with Python's standard library (zero external dependencies):

1. **Timed non-interactive setup (`check_setup`):** Reads the `# Get Set Up` commands in `.github/CONTRIBUTING.md`, verifies every command invokes `mise`, closes `stdin`, and enforces a `300`-second ceiling (skipping `mise run check` cleanly to the verb step).
2. **Documented task execution (`check_verbs`):** Executes every root verb listed in `AGENTS.md` (passing `--check` to mutating verbs like `format` and `gen`, skipping only `setup`, `check`, and Docker-heavy `test-e2e`) and confirms every package `<block>:<task>` table row resolves to a real `mise` task.
3. **Derived-file and workflow currency (`check_currency`):** Confirms `agents:gen --check` passes, skill symlinks (`.claude/skills`) resolve cleanly, and every `.github/workflows/agent-*.md` workflow matches its compiled `.lock.yml`.
4. **Prompt-surface and config hygiene (`check_files`):** Runs budget, skill-frontmatter, invisible-Unicode, MCP, and `agnix` checks (also callable on its own via `--files-only`).

In GitHub Actions, `.github/workflows/agents-verify.yml` runs the full bare-container proof on an off-`:00` weekly schedule (`37 8 * * 0`), on `.copier-answers.yml` pushes, and via manual dispatch inside a digest-pinned Ubuntu `26.04` container matching [`actions/runner-images`](https://github.com/actions/runner-images/blob/main/README.md). Setting `cache-mode: none` on the `verify` job guarantees cold installs test real upstream fetches, `container:` omits host-VM `bullfrog` cleanly, and `ci.failure_notice` opens at most one tracking issue if weekly onboarding regresses.

### 2. Single-Pass PR Hygiene and Static Linting (`core:lint` and `agnix`)

Pull requests should never wait for a slow container build to catch broken frontmatter, nor run duplicate CI jobs for the same linter. On every pull request and local `mise run check`, `core:lint` runs `mise run agents:verify --files-only` inside the required `quality | core` job (`ci-ok` gate):

- **Three-tier context budgets:** Keeps every `AGENTS.md` within `200` lines and `24,000` bytes individually while bounding root-plus-package chains under OpenAI Codex's [`32 KiB` default cap](https://github.com/openai/codex/blob/main/codex-rs/core/src/config/mod.rs).
- **Agent Skills frontmatter validation:** Requires `name` (`1–64` lowercase ASCII alphanumeric characters and single hyphens, matching its parent folder) and non-empty `description` (`<= 1024` characters) matching the [Agent Skills specification](https://github.com/agentskills/agentskills/blob/main/docs/specification.mdx).
- **Full invisible-Unicode sweep:** Scans every agent-loaded file (`**/AGENTS.md`, `**/AGENTS.override.md`, `.agents/**/*`, `.claude/**/*`, `.codex/**/*`, `.cursor/**/*`, `.gemini/**/*`, `.github/{agents,instructions}/**/*`, `.github/hooks/*.json`, `.github/workflows/agent-*.md`, `.github/workflows/copilot-setup-steps.yml`, `.mcp.json`, and `.config/agents.toml`) for bidirectional overrides, zero-width characters, invisible Arabic/Hangul fillers, Unicode Tags (`U+E0000–E007F`), and Variation Selectors (`U+FE00–FE0F`, `U+E0100–E01EF`).
- **Zero-secret pinned MCP checks and unified `agnix` linting:** Rejects literal tokens, `@latest` tags, unpinned `npx`/`uvx` flags, cleartext non-local `http://` endpoints, and deprecated HTTP+SSE transports (`2025-11-25` Streamable HTTP). When `agnix` is installed, `agents:verify` runs `agnix --config .config/agnix.toml .` directly, keeping configuration centralized under `.config/agnix.toml` without redundant PR triggers; default-branch runs of `agents-verify.yml` execute the `agnix` job under [`bullfrog`](https://github.com/bullfrogsec/bullfrog) `audit` mode and upload SARIF to Code Scanning via [`github/codeql-action`](https://github.com/github/codeql-action/releases).

### 3. Zero-Secret Cloud Sandboxes and Self-Contained Bootstrap

Whether a developer runs `mise run setup` on a laptop, GitHub launches an ephemeral VM, or Cursor spins up a background container, every environment relies on one self-contained setup path:

- **Fail-fast TLS bootstrap and conditional toolchains:** Generated instructions in `AGENTS.md`, `docs/project/agents/cloud.md`, and `.cursor/environment.json` install `mise` with `curl --proto '=https' --tlsv1.2 -fsSL https://mise.run | sh`, trust the config, and call `mise run --quiet setup`. When Rust is enabled, templates emit the minimal `rustup` command alongside apt packages so bare sandboxes never fail mid-build; Cursor's `.cursor/environment.json` runs an idempotent `command -v mise` check so fresh VMs succeed even without `mise` preinstalled.
- **Copilot Cloud Sandboxes vs. Actions-backed `copilot-setup-steps.yml`:** Following [GitHub's Cloud Sandbox architecture](https://docs.github.com/en/copilot/concepts/security-governance-and-network-settings/about-cloud-sandboxes), Copilot Cloud Sandboxes run independently and honor repository/organization firewall policies, whereas `.github/workflows/copilot-setup-steps.yml` (`cache-mode: read`, `bullfrog` `audit`) warms Actions-backed Copilot sessions and is automatically reused by Copilot code review. Keeping that workflow minimal without database service containers preserves fast startup across template sizes.
- **Zero CI secrets in dev sessions and scoped `COPILOT_MCP_*`:** Coding and test sandboxes hold no release, PyPI, npm, or OIDC keys (which belong strictly to CI environments listed in `.github/SECRETS.md`). When opting into remote Copilot MCP tools via [repository `Settings -> Copilot -> MCP servers`](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/configure-mcp-servers), any server credentials stay isolated to `COPILOT_MCP_*` variables under [repository `Settings -> Secrets and variables -> Agents`](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/configure-secrets-and-variables) with explicit read-only `tools` lists.

### 4. Single-Source Egress and System Manifests

Every enabled block declares its OS prerequisites (`system`) and outbound registries (`hosts`) once inside `blocks/<block>/block.toml`:

- **Container readiness (`agents-verify.yml`):** Aggregates every enabled block's `system` list into `apt-get install -y` before invoking `mise run agents:verify`.
- **Cloud sandbox guides (`docs/project/agents/cloud.md`):** Renders exact firewall allowlists and package lists (`agents:gen`) so Copilot, Claude on the web, Codex cloud, and Jules setups stay synchronized whenever a stack changes.
- **Agentic CI firewalls (`gh-aw`):** Reuses the same `hosts` lists inside [Agent Workflow Firewall](https://github.github.com/gh-aw/reference/network/) rules, keeping local containers, cloud VMs, and automated workflows aligned.

## Trade-Offs and When to Keep It Simpler

| Layer | Adopted Design (`markurtz/hello-agentic`) | Simpler Alternative | Rationale & Trade-Off |
| :--- | :--- | :--- | :--- |
| **Readiness verification** | Timed bare-container execution (`agents:verify` in `ubuntu:26.04`) + `agnix` | Static checklist tools such as [`kodustech/agent-readiness`](https://github.com/kodustech/agent-readiness/blob/main/README.md) | Proves onboarding scripts and verbs actually work end-to-end without prompts; requires weekly container execution instead of instant offline scoring. |
| **Config linting (`agnix`)** | `mise`-pinned `agnix` in `.config/mise/` + `core:lint` (`ci-ok`) + default-branch SARIF | Third-party [`agent-sh/agnix` GitHub Action](https://github.com/agent-sh/agnix/blob/main/action.yml) + separate PR workflow | Preserves single `mise.lock` provenance, runs identically locally and in CI, and avoids duplicate PR runs; SARIF uploads only on default-branch/weekly schedules. |
| **Invisible-Unicode scanning** | Stdlib `HIDDEN` regex across all agent files blocking all Variation Selectors | Relying on config linters alone or adding YARA/LLM scanners ([`skill-scanner`](https://github.com/cisco-ai-defense/skill-scanner/blob/main/README.md)) | Zero external dependencies and deterministic execution inside every PR lint check; strict Variation Selector blocking disallows emoji selector `U+FE0F` inside `AGENTS.md`. |
| **Cloud bootstrap** | Universal `mise run setup` + idempotent `.cursor/environment.json` + minimal `copilot-setup-steps.yml` | Custom per-agent Dockerfiles or always-on DB service containers | Works across five cloud harnesses from one source (`blocks/*/block.toml`); Cursor network allowlists remain workspace-managed until verified live. |

> [!WARNING]
> **When a Lightweight Setup Is Enough**
> Single-language libraries maintained by one team without polyglot system packages or multi-provider automation rarely need weekly container jobs or custom Python readiness scripts. Start with a short `AGENTS.md`, `agnix` in pull-request CI, and zero-secret dev environments, then add bare-container verification once contributor setup involves multiple toolchains.

## Adopting and Extending This Pattern

### Adopting Outside `markurtz/hello-agentic`

1. **Make setup non-interactive and timed:** Put one idempotent setup command (`stdin` closed) in your contributor guide and run it weekly inside a clean container matching your CI OS image.
2. **Gate prompt files in existing PR lint:** Run `agnix` plus a small Unicode/MCP check on `AGENTS.md`, skills, hooks, and `.mcp.json` inside your required lint job so contributors catch errors locally before pushing.
3. **Keep dev sandboxes secret-free:** Separate coding sessions from release tokens, pass TLS fail-fast flags (`curl --proto '=https' --tlsv1.2 -fsSL`) in bootstrap one-liners, and document minimal outbound host allowlists.

### Extending Internally in `markurtz/hello-agentic`

- **Add system packages or egress hosts for a stack:** Declare `system = [...]` or `hosts = [...]` inside `blocks/<block>/block.toml`, then run `mise run gen` so `agents-verify.yml`, `docs/project/agents/cloud.md`, and `gh-aw` firewalls update together.
- **Adjust `agnix` excludes or CI agent checks:** Edit `.config/agnix.toml` (keeping rules scoped rather than silently weakening security checks) and test locally with `mise run agents:verify --files-only` and `mise run check`.
- **Add new onboarding checks:** Extend `.config/mise/tasks/agents/verify` with stdlib-only checks (`dependencies = []`) and add offline integration coverage in `tests/integration/test_rendered_scripts.py`.

## See Also and References

- **Companion Agent Essays:** [Designing `AGENTS.md` and Multi-Provider Config](agents-md-and-provider-files.md) · [Agent Skills, Lifecycle Hooks, Guardrails and MCP](agent-skills-hooks-and-mcp.md) · [Agent Threat Model: Lethal Trifecta and Trust Boundaries](agent-threat-model-and-prompt-injection.md) · [Designing `AI_POLICY.md`, Attribution, DCO, and Anti-Slop](ai-policy-and-dco.md)
- **Workflow & Tooling Deep Dives:** [GitHub Actions and Supply-Chain Hardening](../workflows/workflow-architecture-and-security.md) · [The Staged CI Pipeline and PR Gate](../workflows/ci-pipeline-and-pr-checks.md) · [Scheduled Hygiene, Nightly, Weekly and Security](../workflows/scheduled-hygiene-and-security-workflows.md) · [CI Agents with GitHub Agentic Workflows (`gh-aw`)](../workflows/agent-workflows.md)
- **Operational Pages & References:** [Cloud Agents](../../project/agents/cloud.md) · [Working with Agents](../../project/agents/index.md) · [`agnix` Configuration Reference](https://github.com/agent-sh/agnix/blob/main/docs/CONFIGURATION.md) · [Copilot Cloud Agent Firewall](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-the-firewall) · [OpenAI Codex `docs/config.md`](https://github.com/openai/codex/blob/main/docs/config.md)
