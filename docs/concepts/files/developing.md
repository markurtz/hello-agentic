---
title: "Designing DEVELOPING.md: Contributor Manual"
description: "Why operational setup belongs outside CONTRIBUTING.md, how six generated regions prevent command drift, and how mise and Dev Containers deliver local-to-cloud parity."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Designing `DEVELOPING.md`: Contributor Manual

Most repositories either cram toolchain installation, environment variables, CI stages, and release runbooks into a bloated `CONTRIBUTING.md` or leave a separate developer guide to drift out of sync with reality. Separating the **social contract** (`.github/CONTRIBUTING.md`) from the **operational manual** (`DEVELOPING.md`)—and deriving volatile tables directly from repository metadata—keeps first-time onboarding effortless and every command reference truthful.

- **Root visibility paired with focused social rules:** Placing `.github/CONTRIBUTING.md` in GitHub's native community-health slot keeps PR/issue banners concise, while root `DEVELOPING.md` greets builders and compliance auditors directly without requiring a `docs/` site directory.
- **Six drift-checked marker regions:** `mise run agents:gen` splices live task, layout, environment, CI, and package metadata into HTML comment pairs inside `DEVELOPING.md` while leaving narrative sections editable.
- **Single-command environment parity with secret hygiene:** Laptops, Dev Containers, CI, and cloud agents run the identical `mise trust && mise run setup` path, protected by commented `.env.example` defaults, agent `Read` denies, and `mise` output redaction.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Maintainers, developer-experience engineers, and adopters structuring contributor documentation or extending `markurtz/hello-agentic`.
> - **Core Pattern:** Two-file social/operational split paired with generated metadata regions, uniform `mise` setup ordering, and defense-in-depth `.env` controls.
> - **Standards:** GitHub Community Health Files, OpenSSF OSPS Baseline (`v2026.08.28`, `OSPS-DO-06.01`, `OSPS-DO-07.01`), OpenSSF Security Insights `v2.2.0`, Development Containers Specification, and Twelve-Factor Factor III.

## Why Contributor Manuals Rot and Leak

Empirical onboarding studies show that unclear or broken local setup is one of the fastest ways to lose new contributors. A systematic review of newcomer barriers ([Steinmacher et al., 2015](https://doi.org/10.1016/j.infsof.2014.11.001)) identifies documentation problems and technical setup errors among the top obstacles stopping first-time contributors, while the [2017 GitHub Open Source Survey](https://opensourcesurvey.org/2017/) reports that 93% of respondents experience incomplete or outdated documentation alongside roughly 60% rarely contributing fixes. In a fine-grained taxonomy of 878 documentation artifacts across 162 defect types, [Aghajani et al. (ICSE 2019)](https://doi.org/10.1109/ICSE.2019.00122) measured that 39% of content defects involve staleness—with 21% representing direct contradictions between documented instructions and runtime behavior.

Meanwhile, developer manuals sit squarely on two compliance and security boundaries:

- **Supply-chain and build-from-source audits:** Under [OpenSSF OSPS Baseline](https://baseline.openssf.org/) Maturity Levels 2 and 3, repositories must publish both a dependency management policy (`OSPS-DO-06.01`) and explicit build-from-source instructions covering required libraries, frameworks, SDKs, and dependencies (`OSPS-DO-07.01`, introduced in `v2026.02.19`). Assessors such as CLOMonitor discover these policies automatically through [OpenSSF Security Insights](https://github.com/ossf/security-insights) (`v2.2.0`), which expects explicit URLs for `dependency-management-policy` and `release-process`.
- **`.env` convenience vs. sprawl and agent exfiltration:** Keeping local configuration out of code follows [Twelve-Factor Factor III](https://12factor.net/config), yet [GitGuardian's 2026 State of Secrets Sprawl](https://www.gitguardian.com/state-of-secrets-sprawl-report-2026) tracked 28.65 million new hardcoded secrets in public GitHub commits (+34% year-over-year) and noted ~28% of leaks occurring outside Git in logs and chat. Recent AI-assistant disclosures—including [`CVE-2025-53773`](https://nvd.nist.gov/vuln/detail/CVE-2025-53773), [`CVE-2025-54135`](https://nvd.nist.gov/vuln/detail/CVE-2025-54135), [`CVE-2025-55284`](https://nvd.nist.gov/vuln/detail/CVE-2025-55284), and [`CVE-2026-54316`](https://nvd.nist.gov/vuln/detail/CVE-2026-54316)—reinforce the [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html) warning that plaintext environment variables must be guarded against unintended reads and runner log exposure.

## How the Two-File Operational Model Works

[GitHub Community Health Files](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/setting-guidelines-for-repository-contributors) resolve `CONTRIBUTING.md` automatically in `.github/`, root, or `docs/` order and banner it on every new issue and pull request, whereas `DEVELOPING.md` has no dedicated UI slot. Putting scope rules, DCO sign-off, and review workflow in `.github/CONTRIBUTING.md` while placing `DEVELOPING.md` at `.` gives contributors an uncluttered community prompt, surfaces the developer runbook immediately on GitHub's landing view without creating a `docs/` tree in minimal repositories, and lets Zensical embed the exact same file at `docs/project/developing.md` via `include_root()` in `docs/.scripts/macros.py`.

```mermaid
flowchart LR
    cfg["Config, Tasks, .env.example, Workflows"] --> gen["agents:gen and repo:gen"]
    gen --> agents["AGENTS.md"]
    gen --> dev["Root DEVELOPING.md 6 Regions"]
    gen --> insights["security-insights.yml"]
    dev --> site["docs/project/developing.md"]
    insights --> dev
```

### 1. Six Drift-Checked Marker Regions

Human narrative in `DEVELOPING.md` (local setup, testing philosophy, dependency policy, release checklists, and troubleshooting) stays directly editable under project ownership. Around volatile operational tables, balanced HTML marker pairs (`<!-- >>> hello-agentic:NAME -->` through `<!-- <<< hello-agentic:NAME -->`) delegate maintenance to `mise run agents:gen` (`.config/mise/tasks/agents/gen`), which computes regions from the same metadata snapshot used for `AGENTS.md`:

| Region | Canonical Input | What It Guarantees |
| :--- | :--- | :--- |
| `prereqs` | Enabled blocks (`system` packages, language matrices) | Accurate Linux, macOS, Windows/WSL 2 CI coverage and bare-container `apt-get` commands. |
| `verbs` | `mise tasks --json` | Every root `mise run <verb>` entry point and all implementing `<block>:<verb>` tasks. |
| `layout` | `.config/blocks.toml` | Active blocks, directories, roles, and a package dependency graph when modules link. |
| `env` | `.env.example` keys and docstrings | Live inventory of supported environment switches parsed from the committed template blueprint. |
| `ci` | `.github/workflows/*.yml` | Exact workflow-to-job command mapping parsed from active CI definitions. |
| `packages` | `.config/blocks.toml` (`lib`, `app`, `crate`) | Root-relative pointers to each workspace package's `README.md` and `AGENTS.md`. |

Because CI executes `mise run gen --check`, any mismatch between `DEVELOPING.md` tables and actual tasks, workflows, or `.env.example` keys fails before merge. On the compliance boundary, `repo:gen` (`.config/mise/tasks/repo/_metadata.py`) links `.github/security-insights.yml` directly to `DEVELOPING.md#dependency-policy` and `DEVELOPING.md#releasing`, while the OSPS baseline page maps `OSPS-DO-06.01` and `OSPS-DO-07.01` to `#dependency-policy` and `#setup` (explicitly pairing `mise run setup` with `mise run build`).

| File / Artifact | Ownership Tier | Feeds / Consumers | Primary Guard |
| :--- | :--- | :--- | :--- |
| `DEVELOPING.md` (narrative) | Project-owned + 6 hybrid regions | Root manual, `docs/project/developing.md`, OSPS auditors | `mise run gen --check`, `rumdl`, `lychee` |
| `.github/CONTRIBUTING.md` | Seeded / Project-owned | GitHub PR/issue UI banners, links to `DEVELOPING.md` | Community-file tests, `lychee` |
| `.devcontainer/devcontainer.json` | Template-managed | VS Code, GitHub Codespaces `updateContentCommand` | `mise run self --check`, structure tests |
| `.config/mise/config.toml` & `conf.d/` | Template-managed + lockfile (`mise.lock`) | Verb fan-out, `[env] _.file`, top-level `redactions` | `mise run self --check`, `test-int` |
| `.env.example` & `.gitignore` | Template-managed + block fragments | Safe override defaults, `env` table, Python settings | `test_env_example_documents_all_fields`, `gitleaks` |

### 2. Single-Command Parity Across Local, Container, and Cloud Environments

Every execution surface converges on one bootstrap entry point—`mise trust && mise run setup`—followed by `mise run check` and (when buildable blocks exist) `mise run build`:

- **Workstations:** `core:setup` runs `mise install --locked --quiet` when `.config/mise/mise.lock` is present (installing pinned binaries), wires root `.pre-commit-config.yaml` hooks with [prek](https://github.com/j178/prek/releases) (`hooks:install`), links skill folders (`agents:links`), and configures `.git-blame-ignore-revs`. Language setup tasks such as `python:setup` and `node:setup` declare `wait_for = ["core:setup"]` so parallel execution never races ahead of tool installation.
- **Dev Containers:** Adherence to the [Development Containers Specification](https://containers.dev/implementors/json_reference/) keeps `devcontainer.json` thin over `ubuntu-26.04` via [`ghcr.io/devcontainers-extra/features/mise:1`](https://github.com/devcontainers-extra/features), sets `MISE_YES=1` and `MISE_TRUSTED_CONFIG_PATHS`, adds `ghcr.io/devcontainers/features/rust:1` only when `rust` is active and `ghcr.io/devcontainers/features/docker-outside-of-docker:1` when `oci` or `db` is active, and installs deduplicated block `system` apt packages (`build-essential`, WebKitGTK libraries) via `onCreateCommand` before running `updateContentCommand: "mise run setup"`.
- **Cloud coding agents:** `### Cloud Agents` points to `AGENTS.md` (for minimal non-`mise` container bootstraps) and `docs/project/agents/cloud.md`, which gathers required download `hosts` and setup conventions across [GitHub Copilot coding agent](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/coding-agent/customize-the-agent-environment), [Cursor Cloud Agents](https://docs.cursor.com/cloud-agents), [Claude Code on the web](https://code.claude.com/docs/en/claude-code-on-the-web), and [OpenAI Codex Cloud](https://developers.openai.com/codex/cloud).

### 3. Safe `.env.example` Blueprints and Defense-in-Depth Redaction

Composing block fragments into `.env.example` with every key commented out (`# KEY=value`) avoids silent precedence bugs: because [mise](https://mise.jdx.dev/environments/) silently skips a missing `.env` file and applies active keys on top of the shell environment, uncommented defaults would clobber exported tokens like `GH_TOKEN` or freeze stale defaults on `cp .env.example .env`. Three complementary boundaries protect any local values contributors uncomment:

1. **Git and agent read isolation:** `.gitignore` ignores `.env` and `.env.*` while keeping `!.env.example`, and `agents:gen` emits explicit `Read(./.env)` / `Read(**/.env)` deny rules into provider configs (`.claude/settings.json`, `.cursor/cli.json`).
2. **Runner output redaction:** Top-level `redactions = ["*_TOKEN", "*_SECRET", "*_KEY", "*_PASSWORD", "DATABASE_URL"]` in `.config/mise/config.toml` masks credential values in `mise run` task output while keeping benign feature flags (`CHANGED_ONLY`, `LINKS_OFFLINE`) legible.
3. **Configuration-to-blueprint parity:** Python packages enforce `test_env_example_documents_all_fields`, failing unit tests whenever a typed `Settings` field is added without a corresponding documented entry in `.env.example`.

## Trade-Offs and Rejected Alternatives

| Design Area | Chosen Pattern | Alternatives & Strongest Case | Rationale & Constraints |
| :--- | :--- | :--- | :--- |
| **Manual vs. Social Split** | `.github/CONTRIBUTING.md` + root `DEVELOPING.md` + Zensical include | **Monolithic `CONTRIBUTING.md`** ([`astral-sh/uv`](https://github.com/astral-sh/uv/blob/main/CONTRIBUTING.md)) for zero split; **multi-file folder/site** ([`grafana/grafana`](https://github.com/grafana/grafana/blob/main/contribute/developer-guide.md), [`apache/airflow`](https://github.com/apache/airflow/tree/main/contributing-docs), [`kubernetes/community`](https://github.com/kubernetes/community/blob/master/contributors/devel/README.md), [`python/cpython`](https://github.com/python/cpython/blob/main/.github/CONTRIBUTING.rst)) for massive organizations. | Keeps GitHub PR/issue notices concise while ensuring even minimal repos ship a complete, searchable root manual without a `docs/` folder. |
| **Table Maintenance** | Narrative prose + 6 stdlib `agents:gen` regions (`gen --check`) | **100% hand-maintained guide** ([`supabase/supabase`](https://github.com/supabase/supabase/blob/master/DEVELOPERS.md)) with zero marker comments; **YAML-parsed generator** requiring PyYAML before `setup`. | Hybrid markers eliminate command/CI/environment rot across optional stacks; stdlib-only regex parsing runs cleanly before `mise run setup`, accepting only that dynamic matrix environment-variable invocations require manual notes. |
| **Environment Parity** | Native `mise` + `.config/mise/mise.lock` + conditional thin `devcontainer.json` | **Custom Compose suite** (Airflow Breeze) or **Nix / Devbox** for bit-for-bit hermetic C libraries across hosts. | Avoids forcing Docker overhead on native macOS/Linux workflows while bridging Linux apt dependencies seamlessly inside Dev Containers. |
| **`.env` Workflow** | Commented `.env.example` + `.gitignore` + agent denies + pattern `redactions` | **[`dotenvx`](https://dotenvx.com/docs/)** encrypted environment files in Git; **[`varlock`](https://varlock.dev/)** `.env.schema`; **`direnv`** shell auto-loading. | Local template keys are optional toggles and development DSNs rather than shared production vaults, avoiding mandatory key-management CLIs. |

> [!WARNING]
> **When Not to Use Hybrid Marker Regions**
> For a single-stack utility whose build command is just one step (`cargo test` or `uv run pytest`) and whose dependency policy is short, keeping everything inside one concise root `CONTRIBUTING.md` eliminates marker comments and generator plumbing altogether.

## Applying and Extending This Pattern

To adopt or adapt this contributor-manual architecture in your own project or extend it internally:

1. **Keep the split crisp:** Reserve `.github/CONTRIBUTING.md` for scope, licensing/DCO, and review expectations; put local bootstrap, test tiers, environment switches, CI tables, and release steps in root `DEVELOPING.md` and link directly from `README.md`, `.github/CONTRIBUTING.md`, and `security-insights.yml` (`#dependency-policy`, `#releasing`).
2. **Enforce one entry command everywhere:** Standardize workstations, Dev Containers (`updateContentCommand`), CI setup actions, and cloud agent configs on `mise trust && mise run setup`, using `wait_for` to serialize core tool installation before language package managers run.
3. **Treat `DEVELOPING.md` tables and `.env.example` as tested interfaces:** Generate command, workflow, and environment tables from live repository manifests in CI (`--check`), keep `.env.example` entries commented so shell exports take precedence, pair gitignores with agent read blocks and runner `redactions`, and assert application settings match `.env.example`.

## See Also & References

- **Repository guides:** [`DEVELOPING.md`](../../project/developing.md) · [`.github/CONTRIBUTING.md`](../../project/contributing.md) · [Designing `CONTRIBUTING.md`, Issue Forms, and PRs](contributing-and-pr-experience.md) · [`OSPS Baseline`](../../project/security-baseline.md) · [`Cloud Agents`](../../project/agents/cloud.md) · [`Repo Structure`](../architecture/repo-structure.md) · [`Ownership Model`](../architecture/generated-and-owned-files.md)
- **Additional primary references:** [GitHub Default Community Health Files](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/creating-a-default-community-health-file) · [`jdx/mise` Releases](https://github.com/jdx/mise/releases) · [`calcom/cal.com` Contributing Guide](https://github.com/calcom/cal.com/blob/main/CONTRIBUTING.md) · [`jdx/mise` Contributing Guide](https://github.com/jdx/mise/blob/main/CONTRIBUTING.md)
