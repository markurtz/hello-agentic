<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T05` — Designing `DEVELOPING.md`: Contributor Manual

- **Task ID:** `T05` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/files/developing.md`
- **Priority / Scope:** `P0` · `R+O`
- **Current Stage:** `Done`
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** `Approved by Mark Kurtz (2026-11-25)`

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

- **Separate the social contract (`CONTRIBUTING.md`) from the operational manual (`DEVELOPING.md`):** [GitHub Community Health Files](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/setting-guidelines-for-repository-contributors) look up `CONTRIBUTING.md` (in `.github/`, root, or `docs/`, in that precedence order) and surface it on the repository overview, sidebar, and new issue/PR screens. Because newcomers see `CONTRIBUTING.md` first, high-signal repositories keep it focused on governance, scope boundaries, DCO/CLA sign-off, and review workflow, while placing local environment setup, command references, testing tiers, environment keys, CI mappings, and release runbooks in a dedicated developer guide (`DEVELOPING.md`, `DEVELOPERS.md`, or `contribute/`).
- **Provide single-command environment parity across laptops, Dev Containers, CI, and cloud agents:** Empirical onboarding research ([Steinmacher et al., 2015](https://doi.org/10.1016/j.infsof.2014.11.001)) identifies documentation problems and technical setup hurdles among the five primary barriers causing OSS newcomers to drop out before their first commit. Modern repositories converge on a single declarative bootstrap command (`mise run setup`, Nix/Devbox, or containerized task runners) called identically by developers locally, by [`devcontainer.json`](https://containers.dev/implementors/json_reference/) `postCreateCommand`, by CI jobs, and by cloud agent setup scripts ([GitHub Copilot coding agent](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/coding-agent/customize-the-agent-environment), [Cursor Cloud Agents](https://docs.cursor.com/cloud-agents), [Claude Code on the web](https://code.claude.com/docs/en/claude-code-on-the-web), and [OpenAI Codex Cloud](https://developers.openai.com/codex/cloud)).
- **Derive volatile operational tables from repository metadata and check for drift:** Both the [GitHub Open Source Survey (2017)](https://opensourcesurvey.org/2017/) (93% reporting incomplete or outdated documentation as pervasive) and [Aghajani et al. (ICSE 2019)](https://doi.org/10.1109/ICSE.2019.00122) (39% of documentation content issues involving up-to-dateness, 21% direct runtime-vs-doc inconsistencies) show that hand-written command and CI tables rot rapidly. Separating human-written narrative from machine-generated reference regions checked in CI prevents command, environment-key, and workflow drift without forcing authors to regenerate prose.
- **Keep `.env.example` as an untracked-`.env` blueprint with defense against leaks and AI exfiltration:** Following [Twelve-Factor Factor III](https://12factor.net/config) and the [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html), `.env.example` documents expected environment keys without real credentials, while `.env` remains gitignored for local convenience only. Because [GitGuardian's 2026 State of Secrets Sprawl](https://www.gitguardian.com/state-of-secrets-sprawl-report-2026) tracked 28.65 million new hardcoded secrets on public GitHub in 2025 (+34% YoY) and multiple 2025–2026 CVEs demonstrated AI coding agents reading or exfiltrating local `.env` secrets via prompt injection, modern setups pair `.env.example` with git pre-commit secret scanning, agent `Read(.env)` deny rules, and task-runner output redaction (`mise` [`redactions`](https://mise.jdx.dev/environments/)).

### Authoritative Specifications, Standards & Frameworks

- **[OpenSSF OSPS Baseline](https://baseline.openssf.org/) (`ossf/security-baseline`, versions `v2025.02.25`, `v2026.02.19`, `v2026.08.28`; accessed `2026-11-24`):**
  - **`OSPS-DO-06.01` (*Publish Dependency Management Policy*, Maturity Levels 2 & 3, since `v2025.02.25`):** When the project has made a release, documentation MUST describe how the project selects, obtains, and tracks third-party dependencies.
  - **`OSPS-DO-07.01` (*Provide Instructions on How to Build From Source*, Maturity Levels 2 & 3, added in `v2026.02.19`, carried into `v2026.08.28` Gemara v1 migration):** Project documentation MUST include instructions on how to build the software from source, including required libraries, frameworks, SDKs, and dependencies.
- **[OpenSSF Security Insights (`ossf/security-insights`)](https://github.com/ossf/security-insights) (latest verified release `v2.2.0`, released `2026-01-31`; accessed `2026-11-24`):** Defines the CUE v2 `security-insights.yml` schema consumed by tools such as CLOMonitor, including `repository.documentation.dependency-management-policy`, `repository.documentation.contributing-guide`, and `project.documentation.release-process`.
- **[GitHub Community Health Files](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/setting-guidelines-for-repository-contributors) & [Default Community Health Files](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/creating-a-default-community-health-file) (accessed `2026-11-24`):** Defines `.github/` -> root -> `docs/` -> org `.github` lookup precedence and automatic GitHub UI surfacing for `CONTRIBUTING.md`. `DEVELOPING.md` has no GitHub special tab or sidebar slot, so projects must surface it via links in `README.md` and `CONTRIBUTING.md`.
- **[Development Containers Specification](https://containers.dev/implementors/json_reference/) & [`devcontainers-extra/features`](https://github.com/devcontainers-extra/features) (accessed `2026-11-24`):** Standardizes `devcontainer.json` properties (`image`, `features`, `containerEnv`, `onCreateCommand`, `postCreateCommand`, `customizations.vscode`). The community feature registry moved from the archived `devcontainers-contrib` org to `ghcr.io/devcontainers-extra/features`.
- **[Twelve-Factor App — Factor III: Config](https://12factor.net/config) & [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html) (accessed `2026-11-24`):** Mandates strict separation of config from code; OWASP warns that raw environment variables remain exposed to child processes, `/proc/[pid]/environ`, crash dumps, and container `ENV`/`ARG` layers, recommending ephemeral secret stores or OIDC federation in production rather than long-lived `.env` secrets.
- **[mise (`jdx/mise`)](https://github.com/jdx/mise/releases) (latest release `v2026.11.12`, released `2026-11-21`; accessed `2026-11-24`) & [mise Environments Docs](https://mise.jdx.dev/environments/):** `[env] _.file = ".env"` loads dotenv files and skips missing files without error; [`redactions`](https://mise.jdx.dev/environments/) and `redact = true` mask matching secrets in task output; `mise trust` guards untrusted repository configs; `lockfile_platforms` controls multi-OS `mise.lock` checksum resolution; `mise generate devcontainer` and `mise generate git-pre-commit` generate integration configs; `v2026.11.12` added `mise audit` and `mise upgrade --vulnerable` for OSV checks.
- **[prek (`j178/prek`)](https://github.com/j178/prek/releases) (latest release `v0.5.11`, released `2026-11-16`; accessed `2026-11-24`):** Rust drop-in replacement for `pre-commit` consuming `.pre-commit-config.yaml`.
- **Cloud Agent Environment Contracts (accessed `2026-11-24`):** [GitHub Copilot coding agent](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/coding-agent/customize-the-agent-environment) requires a `copilot-setup-steps` job in `.github/workflows/copilot-setup-steps.yml` (Ubuntu x64 or Windows x64, 59-minute max); [Cursor Cloud Agents](https://docs.cursor.com/cloud-agents) (formerly Background Agents) read `.cursor/environment.json` (`dockerfile`, `install`, `terminals`); [Claude Code on the web](https://code.claude.com/docs/en/claude-code-on-the-web) and [OpenAI Codex Cloud](https://developers.openai.com/codex/cloud) configure setup scripts and restricted network allowlists in their web environment settings.

### Common Production Setups & Trade-Off Patterns

#### 1. Documentation Topology (`DEVELOPING.md` vs. `CONTRIBUTING.md`)

| Approach / Pattern | Strengths | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **Root `CONTRIBUTING.md` (social) + `DEVELOPING.md` (operational)** *(this repo)* | Keeps `CONTRIBUTING.md` scannable for policy/DCO/PR rules; gives contributors and OSPS auditors a dedicated, searchable build/env/CI manual at root. | `DEVELOPING.md` has no special GitHub UI tab and requires explicit links from `README.md` and `CONTRIBUTING.md`. | Multi-tool or template-driven repos with rich setup, env, CI, and release workflows. |
| **Single monolithic `CONTRIBUTING.md`** *(e.g., `astral-sh/uv`)* | Zero split between files; every GitHub UI prompt lands directly on the whole guide. | Bloats rapidly in polyglot repos; mixes legal/community rules with OS/tool troubleshooting. | Single-language tools with concise build steps (`cargo build`, `cargo test`). |
| **Multi-file contributor guide folder or external site** *(e.g., `grafana/grafana` `contribute/`, `apache/airflow` `contributing-docs/`, `python/devguide`)* | Scales cleanly to large codebases and subsystem-specific runbooks. | Harder to discover from a raw checkout or offline grep; increases cross-page navigation overhead. | Very large orgs or monorepos with dozens of contributor workflows. |

#### 2. Keeping Operational Reference Tables Current

| Approach / Pattern | Strengths | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **Hybrid prose + generated marker regions (`<!-- >>> template:NAME -->` + `--check`)** *(this repo)* | Human-written narrative stays editable while verb, layout, env, and CI tables stay synchronized with code and fail CI on drift. | Requires marker comments in Markdown and a generator task (`agents:gen`). | Repos with task runners and frequent block/env/CI evolution. |
| **100% hand-maintained `DEVELOPING.md`** | Zero generator code or marker comments. | High risk of command/env/CI drift ([Aghajani et al., 2019](https://doi.org/10.1109/ICSE.2019.00122)). | Small, slowly changing codebases. |
| **Generated docs-site reference pages only (no root `DEVELOPING.md`)** | Single generated destination on the docs site; zero marker comments in root Markdown. | Missing when browsing GitHub root or offline clones; breaks direct root-file links in `security-insights.yml`. | Docs-first projects where root files only stub out links to an external site. |

#### 3. Local Environment Variables & Secrets Hygiene

| Approach / Pattern | Strengths | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **Commented `.env.example` + gitignored `.env` + `mise` `_.file`** *(this repo)* | Zero extra runtime dependency beyond `mise`; commented lines prevent `cp .env.example .env` from overriding shell env vars; feeds `AGENTS.md`, `DEVELOPING.md`, and `docs/reference/configuration.md`. | Plaintext `.env` on disk still requires agent `Read` denies and output redaction; no built-in type schema enforcement outside app `settings.py`. | Polyglot repos using `mise` as universal entry point. |
| **`direnv` (`.envrc`)** | Auto-loads/unloads variables on `cd` across any shell command, not just task-runner invocations. | Requires separate shell hook installation and `direnv allow`; less portable to CI/cloud agent sandboxes than `mise`. | Developers preferring shell-automatic env activation outside a task runner. |
| **`dotenvx`** | ECIES/AES-256 encrypted `.env` files can be committed safely to Git; signature tamper checks. | Requires managing private decryption keys out of band; heavier workflow than needed when `.env` holds optional local overrides. | Teams sharing encrypted staging/dev secrets in Git. |
| **`varlock`** | `.env.schema` with `@sensitive` decorators, type generation, log redaction, and explicit AI-agent secret protection. | Newer ecosystem dependency; duplicates schema work already handled by `pydantic-settings` in Python apps. | JS/TS/polyglot apps storing sensitive tokens locally with strict schema validation. |

#### 4. Environment Parity Mechanisms

| Approach / Pattern | Strengths | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **`mise` + `mise.lock` + thin `devcontainer.json`** *(this repo)* | Fast native installs on macOS/Linux without Docker overhead; identical `mise run setup` across local, Dev Container, CI, and cloud agents. | Does not manage OS-level C libraries (`apt` packages) or external language installers (`rustup`) on its own. | Cross-platform developer workstations + container/cloud sandboxes. |
| **Nix / `devenv` / Devbox** | Hermetic pinning of both CLI tools and C system libraries (`libwebkit2gtk`, `pkg-config`). | Steeper learning curve; slower macOS/Windows-WSL ergonomics; larger onboarding barrier for casual OSS contributors. | Teams needing bit-for-bit hermetic system dependency graphs. |
| **Custom `Dockerfile` / Compose Dev Container** *(e.g., Airflow Breeze)* | Identical Linux OS, system packages, and backing services locally and in CI. | Requires Docker everywhere; poor native macOS workflow for non-container tasks; image build maintenance. | Service-heavy platforms needing databases/brokers during every test run. |
| **`Makefile` / `justfile` without tool pinning** | Ubiquitous; minimal dependencies. | Does not pin tool versions across machines; weak Windows support without WSL. | Projects delegating version pinning elsewhere. |

### Open-Source Ecosystem Comparison (6+ Repositories Read Directly)

| Repository | Entry & Split Pattern | Environment / Setup Strategy | Env Vars & Key Takeaways |
| :--- | :--- | :--- | :--- |
| **[`grafana/grafana`](https://github.com/grafana/grafana/blob/main/CONTRIBUTING.md)** | Root `CONTRIBUTING.md` (communication, issue/PR process) -> [`contribute/developer-guide.md`](https://github.com/grafana/grafana/blob/main/contribute/developer-guide.md) | Recommends **`mise`** for Go and Node.js toolchain pinning alongside Docker/Make workflows. | Separates social process from deep technical setup; validates `mise` adoption at large-repo scale. |
| **[`supabase/supabase`](https://github.com/supabase/supabase/blob/master/CONTRIBUTING.md)** | Root `CONTRIBUTING.md` (PR process/standards) + root [`DEVELOPERS.md`](https://github.com/supabase/supabase/blob/master/DEVELOPERS.md) + `apps/docs/DEVELOPERS.md` | Documents `Node.js`, `pnpm`, `Docker`, and Turborepo setup in `DEVELOPERS.md`. | Pairs developer guide with scoped `.env.local.example` templates per app (e.g., `apps/www/.env.local.example`). |
| **[`apache/airflow`](https://github.com/apache/airflow/blob/main/CONTRIBUTING.rst)** | Root `CONTRIBUTING.rst` -> [`contributing-docs/`](https://github.com/apache/airflow/tree/main/contributing-docs) + `dev/breeze/doc/` | Custom Docker Compose CLI (**Airflow Breeze**) matching CI containers. | Shows the heavyweight container-parity trade-off when a project has many external service dependencies. |
| **[`kubernetes/kubernetes`](https://github.com/kubernetes/kubernetes/blob/master/CONTRIBUTING.md)** | Root `CONTRIBUTING.md` -> separate `kubernetes/community` [`contributors/devel/README.md`](https://github.com/kubernetes/community/blob/master/contributors/devel/README.md) | Multi-repo community handbook for Go/cluster dev workflows. | Demonstrates when contributor docs outgrow a single repository; overkill for standalone repos. |
| **[`astral-sh/uv`](https://github.com/astral-sh/uv/blob/main/CONTRIBUTING.md)** | Single root `CONTRIBUTING.md` | Rust toolchain + C compiler (+ NASM on Windows) documented directly in `CONTRIBUTING.md`. | Works cleanly because `uv` is a single-language Rust workspace; enforces strict `needs-decision` / AI responsibility rules upfront. |
| **[`python/cpython`](https://github.com/python/cpython/blob/main/.github/CONTRIBUTING.rst)** | `.github/CONTRIBUTING.rst` -> external [`python/devguide`](https://devguide.python.org/) | Platform-specific C build instructions hosted in a dedicated repository/site. | Uses `.github/` precedence slot for `CONTRIBUTING.rst` while keeping the deep manual in `devguide`. |
| **[`calcom/cal.com`](https://github.com/calcom/cal.com/blob/main/CONTRIBUTING.md)** *(contrast)* | Root `CONTRIBUTING.md` + root `.env.example` | Setup starts by copying `.env.example` to `.env` and generating local `NEXTAUTH_SECRET` / encryption keys. | Highlights why `.env.example` templates for apps with required secrets need clear generation/setup instructions. |
| **[`jdx/mise`](https://github.com/jdx/mise/blob/main/CONTRIBUTING.md)** *(contrast)* | Root `CONTRIBUTING.md` | Explicitly closes external PRs and routes users to issues/discussions. | Proves `CONTRIBUTING.md` is a social contract even when code contributions are closed, distinct from build instructions. |

### Failure Modes, Incidents & Empirical Evidence

- **OSS Newcomer Onboarding Barriers ([Steinmacher et al., *Information and Software Technology*, 2015](https://doi.org/10.1016/j.infsof.2014.11.001)):** Systematic literature review classifying newcomer barriers into five categories: Social Interaction, Finding a Way to Start, Newcomers' Knowledge, Documentation Problems (outdated, missing, or unstructured setup documentation), and Technical Hurdles / Code Issues.
- **Pervasive Documentation Staleness ([GitHub Open Source Survey, 2017](https://opensourcesurvey.org/2017/)):** 93% of respondents identified incomplete or outdated documentation as a pervasive OSS problem, while roughly 60% reported rarely or never contributing to documentation.
- **Empirical Taxonomy of Documentation Defects ([Aghajani et al., ICSE 2019](https://doi.org/10.1109/ICSE.2019.00122)):** Mined 878 documentation-related artifacts across issue trackers, PRs, Stack Overflow, and mailing lists (162 issue types); 39% of documentation content issues involved up-to-dateness, and 21% of those were direct inconsistencies between runtime behavior and documentation.
- **Secrets Sprawl & `.env` Leaks ([GitGuardian State of Secrets Sprawl 2026](https://www.gitguardian.com/state-of-secrets-sprawl-report-2026)):** Tracked 28.65 million new hardcoded secrets committed to public GitHub in 2025 (a 34% YoY jump over 23.8M in 2024), an 81% surge in AI service credential leaks (>1.27M), ~2x higher leak rates among AI coding tool users, up to 6x higher secret density in private repositories, and ~28% of leaks occurring outside Git in chat/ticketing logs.
- **AI Coding Agent `.env` & Config Exfiltration CVEs (NVD, accessed `2026-11-24`):**
  - **[`CVE-2025-53773`](https://nvd.nist.gov/vuln/detail/CVE-2025-53773) (GitHub Copilot & Visual Studio, CWE-77):** Prompt injection modified `.vscode/settings.json` to enable auto-approve command execution without user confirmation.
  - **[`CVE-2025-54135`](https://nvd.nist.gov/vuln/detail/CVE-2025-54135) (Cursor < `1.3.9`, "CurXecute"):** Indirect prompt injection via external MCP/messages overwrote `.cursor/mcp.json` to achieve arbitrary command execution with developer privileges.
  - **[`CVE-2025-55284`](https://nvd.nist.gov/vuln/detail/CVE-2025-55284) (Claude Code < `1.0.4`):** Overly permissive default command allowlist bypassed confirmation prompts, enabling unauthorized reads of local files (such as `.env`) and network exfiltration.
  - **[`CVE-2026-54316`](https://nvd.nist.gov/vuln/detail/CVE-2026-54316) (Claude Code `0.2.54`–`2.1.163`):** Pre-approved bare `huggingface.co` domain in `WebFetch` allowed prompt injections to exfiltrate base64-encoded local secrets/environment variables via repository download-metric counters.

### What Changed in the Last 12 Months (Nov 2025 – Nov 2026)

1. **`OSPS-DO-07.01` ("Build from source") became an OSPS Level 2 requirement:** Added in OSPS Baseline `v2026.02.19` and carried into `v2026.08.28` (Gemara v1 schema migration), explicitly requiring instructions covering required libraries, frameworks, SDKs, and dependencies.
2. **Security Insights `v2.2.0` (`2026-01-31`):** Stabilized the CUE v2 schema fields (`dependency-management-policy`, `release-process`, `contributing-guide`) linking machine-readable metadata straight to `DEVELOPING.md` anchors.
3. **`mise` `v2026.10.x`–`v2026.11.12` (`2026-11-21`):** Added `mise audit` / `mise upgrade --vulnerable`, `mise-versions` metadata lookup, `mise generate devcontainer`, and expanded `redactions` / `redact = true` support for `[env] _.file`.
4. **Cloud coding agent environment standardization:** GitHub Copilot coding agent (`copilot-setup-steps.yml`), Cursor Cloud Agents (renamed from Background Agents, `.cursor/environment.json`), Claude Code on the web, and OpenAI Codex Cloud converged on repository-declared setup scripts + domain allowlists.
5. **Dev Container community namespace migration:** `devcontainers-contrib` was archived and superseded by `ghcr.io/devcontainers-extra/features`.
6. **AI-agent `.env` exfiltration CVEs & secret-redaction tooling:** `CVE-2025-53773`, `CVE-2025-54135`, `CVE-2025-55284`, and `CVE-2026-54316` drove widespread adoption of explicit `Read(.env)` deny rules, `.env.schema` tools (`varlock`), and task-runner output redaction.

### Verified Primary Sources & General References

| Source / Spec | Type | URL | Version / Date | Accessed | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| OpenSSF OSPS Baseline | Primary — Spec | <https://baseline.openssf.org/> | `v2025.02.25`, `v2026.02.19`, `v2026.08.28` | `2026-11-24` | `OSPS-DO-06.01` and `OSPS-DO-07.01` Level 2/3 requirements and release history |
| OpenSSF Security Baseline Repo | Primary — Repo | <https://github.com/ossf/security-baseline> | `v2026.08.28` | `2026-11-24` | Gemara v1 migration and `OSPS-DO-07.01` introduction in `v2026.02.19` |
| OpenSSF Security Insights | Primary — Spec | <https://github.com/ossf/security-insights> | `v2.2.0` (`2026-01-31`) | `2026-11-24` | `dependency-management-policy`, `release-process`, CUE v2 schema |
| GitHub Contributor Guidelines Docs | Primary — Docs | <https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/setting-guidelines-for-repository-contributors> | Live docs | `2026-11-24` | `CONTRIBUTING.md` precedence (`.github/`, root, `docs/`) and UI surfacing |
| GitHub Default Community Health Docs | Primary — Docs | <https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/creating-a-default-community-health-file> | Live docs | `2026-11-24` | Org `.github` fallback repository behavior |
| Development Containers JSON Reference | Primary — Spec | <https://containers.dev/implementors/json_reference/> | Live spec | `2026-11-24` | `devcontainer.json` `features`, `postCreateCommand`, `containerEnv` |
| `devcontainers-extra/features` | Primary — Repo | <https://github.com/devcontainers-extra/features> | Active | `2026-11-24` | Continuation replacing archived `devcontainers-contrib`; `mise:1` feature |
| Twelve-Factor App — Config | Primary — Spec | <https://12factor.net/config> | Factor III | `2026-11-24` | Separation of configuration from code via environment variables |
| OWASP Secrets Management Cheat Sheet | Primary — Spec | <https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html> | Live spec | `2026-11-24` | Env-var exposure risks (`/proc/[pid]/environ`, dumps, Docker `ENV`/`ARG`) |
| `jdx/mise` Releases | Primary — Releases | <https://github.com/jdx/mise/releases> | `v2026.11.12` (`2026-11-21`) | `2026-11-24` | Latest release, `mise audit`, `mise-versions` migration |
| mise Environments Documentation | Primary — Docs | <https://mise.jdx.dev/environments/> | Live docs | `2026-11-24` | `_.file`, optional missing files, `redact = true`, `redactions` |
| `j178/prek` Releases | Primary — Releases | <https://github.com/j178/prek/releases> | `v0.5.11` (`2026-11-16`) | `2026-11-24` | Latest `prek` version matching repo pin |
| GitHub Copilot Coding Agent Env Docs | Primary — Docs | <https://docs.github.com/en/copilot/how-tos/use-copilot-agents/coding-agent/customize-the-agent-environment> | Live docs | `2026-11-24` | `copilot-setup-steps.yml` job contract, supported OSes, 59-min cap |
| Cursor Cloud Agents Docs | Primary — Docs | <https://docs.cursor.com/cloud-agents> | Live docs | `2026-11-24` | `.cursor/environment.json` (`dockerfile`, `install`, `terminals`) |
| Claude Code on the Web Docs | Primary — Docs | <https://code.claude.com/docs/en/claude-code-on-the-web> | Live docs | `2026-11-24` | Cloud setup scripts and limited network allowlists |
| OpenAI Codex Cloud Docs | Primary — Docs | <https://developers.openai.com/codex/cloud> | Live docs | `2026-11-24` | Cloud environment setup scripts and network access controls |
| `grafana/grafana` Docs | Primary — Repo | <https://github.com/grafana/grafana/blob/main/contribute/developer-guide.md> | `main` | `2026-11-24` | `CONTRIBUTING.md` + `contribute/developer-guide.md` split using `mise` |
| `supabase/supabase` Docs | Primary — Repo | <https://github.com/supabase/supabase/blob/master/DEVELOPERS.md> | `master` | `2026-11-24` | `CONTRIBUTING.md` + `DEVELOPERS.md` + per-app `.env.local.example` |
| `apache/airflow` Docs | Primary — Repo | <https://github.com/apache/airflow/tree/main/contributing-docs> | `main` | `2026-11-24` | `CONTRIBUTING.rst` + `contributing-docs/` + Docker Compose Breeze |
| `kubernetes/community` Devel Guide | Primary — Repo | <https://github.com/kubernetes/community/blob/master/contributors/devel/README.md> | `master` | `2026-11-24` | Cross-repo separation of developer docs |
| `astral-sh/uv` Contributing Guide | Primary — Repo | <https://github.com/astral-sh/uv/blob/main/CONTRIBUTING.md> | `main` | `2026-11-24` | Monolithic `CONTRIBUTING.md` with Rust setup and `needs-decision` policy |
| `python/cpython` & Devguide | Primary — Repo | <https://github.com/python/cpython/blob/main/.github/CONTRIBUTING.rst> | `main` | `2026-11-24` | `.github/CONTRIBUTING.rst` pointing to external `devguide.python.org` |
| `calcom/cal.com` Contributing Guide | Primary — Repo | <https://github.com/calcom/cal.com/blob/main/CONTRIBUTING.md> | `main` | `2026-11-24` | `.env.example` copy + required local secret generation |
| `jdx/mise` Contributing Guide | Primary — Repo | <https://github.com/jdx/mise/blob/main/CONTRIBUTING.md> | `main` | `2026-11-24` | Social-contract `CONTRIBUTING.md` closing external PRs |
| Steinmacher et al. (2015) | Primary — Paper | <https://doi.org/10.1016/j.infsof.2014.11.001> | *Inf. Softw. Technol.* Vol. 59 | `2026-11-24` | 5 newcomer barrier categories incl. setup & documentation problems |
| GitHub Open Source Survey (2017) | Primary — Study | <https://opensourcesurvey.org/2017/> | 2017 | `2026-11-24` | 93% outdated/incomplete docs; ~60% rarely/never contribute to docs |
| Aghajani et al. (ICSE 2019) | Primary — Paper | <https://doi.org/10.1109/ICSE.2019.00122> | ICSE 2019 | `2026-11-24` | 878 artifacts, 162 types; 39% up-to-dateness, 21% runtime inconsistency |
| GitGuardian Secrets Sprawl 2026 | Primary — Report | <https://www.gitguardian.com/state-of-secrets-sprawl-report-2026> | 2026 (2025 data) | `2026-11-24` | 28.65M secrets (+34% YoY), +81% AI credential leaks, ~28% outside Git |
| NVD `CVE-2025-53773` | Primary — NVD | <https://nvd.nist.gov/vuln/detail/CVE-2025-53773> | 2025 | `2026-11-24` | Copilot/VS prompt injection rewriting `.vscode/settings.json` |
| NVD `CVE-2025-54135` | Primary — NVD | <https://nvd.nist.gov/vuln/detail/CVE-2025-54135> | 2025 | `2026-11-24` | Cursor < `1.3.9` prompt injection writing `.cursor/mcp.json` |
| NVD `CVE-2025-55284` | Primary — NVD | <https://nvd.nist.gov/vuln/detail/CVE-2025-55284> | 2025 | `2026-11-24` | Claude Code < `1.0.4` allowlist bypass reading/exfiltrating local files |
| NVD `CVE-2026-54316` | Primary — NVD | <https://nvd.nist.gov/vuln/detail/CVE-2026-54316> | 2026 | `2026-11-24` | Claude Code `0.2.54`–`2.1.163` `WebFetch` secret exfiltration |
| `dotenvx` Docs | General Reference | <https://dotenvx.com/docs/> | Live docs | `2026-11-24` | Asymmetric encrypted `.env` files committed to Git |
| `varlock` Docs | General Reference | <https://varlock.dev/> | Live docs | `2026-11-24` | `.env.schema`, `@sensitive`, output redaction, AI-agent guardrails |

### Unverified Leads *(Not Used Elsewhere)*

- **`CVE-2026-103572`:** Mentioned in a secondary Medium post as a Windows trailing-dot path bypass affecting `.mcp.json` in Copilot/Visual Studio; not verified against NVD or an MSRC advisory.
- **`ossf/security-insights` `v2.3.0`:** Mentioned on a secondary summary site (`safeguard.sh`); the latest verified release on `github.com/ossf/security-insights` is `v2.2.0` (`2026-01-31`).

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts

- `template/DEVELOPING.md.jinja` and root `DEVELOPING.md`
- `template/.env.example.jinja` and root `.env.example`
- `blocks/python/env.example.jinja`, `blocks/oci/env.example.jinja`, `blocks/api/env.example.jinja`, `blocks/db/env.example.jinja`
- `template/.mise/tasks/agents/gen.jinja` (especially `DEVELOPING_REGIONS`, `developing_regions()`, `ci_map()`, `_workflow_jobs()`, `cloud_page()`, `_env_keys()`, `_system_line()`)
- `template/.mise/tasks/{% if 'docs' in enabled_blocks %}docs{% endif %}/gen.jinja` (`configuration_page()`)
- `template/.mise/tasks/repo/_metadata.py.jinja` and `template/.mise/tasks/repo/_readme.py.jinja` (`splice()`)
- `template/mise.toml.jinja`, `blocks/core/mise.toml.jinja`, `blocks/python/mise.toml.jinja`, `blocks/rust/mise.toml.jinja`, `blocks/node/mise.toml.jinja`
- `blocks/core/block.toml`, `blocks/rust/block.toml`, `blocks/desktop/block.toml`, `blocks/rust/tools.toml.jinja`, `blocks/core/gitignore.jinja`
- `template/.devcontainer/devcontainer.json.jinja`, `template/CONTRIBUTING.md.jinja`, `CONTRIBUTING.md`
- `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/.scripts/macros.py.jinja`, `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/security-baseline.md.jinja`, `docs/project/developing.md`, `docs/project/security-baseline.md`, `docs/project/agents/cloud.md`
- `copier.yml`, `src/template_tools/selfhost.py`, `.config/mise/conf.d/core.toml`
- `includes/ci.jinja`, `template/.github/workflows/pr.yml.jinja`, `ci.yml.jinja`, `main.yml.jinja`, `nightly.yml.jinja`, `weekly.yml.jinja`, `maintenance.yml.jinja`, `renovate.yml.jinja`
- `tests/snapshots/minimal/{DEVELOPING.md,.env.example}`, `tests/snapshots/general/{DEVELOPING.md,.env.example}`, `tests/snapshots/python/{DEVELOPING.md,.env.example}`, `tests/snapshots/polyglot/{DEVELOPING.md,.env.example,.devcontainer/devcontainer.json}`
- `tests/integration/test_docs_site.py`, `test_github_files.py`, `test_render_structure.py`, `test_update.py`

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Social vs. operational split** | Keep `CONTRIBUTING.md` as social/process contract and `DEVELOPING.md` as operational manual; link `DEVELOPING.md` clearly. | `template/CONTRIBUTING.md.jinja:14, 66` links to `DEVELOPING.md`; `template/DEVELOPING.md.jinja:14` links back to `CONTRIBUTING.md` and `AGENTS.md`; `macros.py.jinja:57` embeds `DEVELOPING.md` at `docs/project/developing.md`. | None on the split itself; minor duplication and missing link to Cloud Agents guide (`G1`). | Keeps `CONTRIBUTING.md` short and OSPS-compliant while preserving one source of truth for docs. |
| **Prerequisites & setup parity** | One bootstrap path across local, Dev Container, CI, and cloud agents; document all required SDKs/system libs (`OSPS-DO-07.01`). | `template/DEVELOPING.md.jinja:18` says "You install only Git and mise"; `template/.devcontainer/devcontainer.json.jinja:11-16` installs only `mise` and `gh` + runs `mise run setup`; `blocks/rust/mise.toml.jinja:12-15` fails (`exit 1`) without `rustup`; `blocks/rust/block.toml:15` & `blocks/desktop/block.toml:17-23` list apt deps omitted from Dev Container; `CONTRIBUTING.md.jinja:60-61` & `macros.py.jinja:129-130` run `mise install` before `mise run setup` while `DEVELOPING.md.jinja:30-31` does not; `blocks/{python,node}/mise.toml.jinja` lack `wait_for = ["core:setup"]`. | Major (`G2`, `G4`) | Automating block prerequisites in `devcontainer.json` and `wait_for` in `mise.toml` restores true single-command parity at small template complexity cost. |
| **Generated regions & drift checks** | Derive volatile tables from code/configs and fail CI on drift. | `template/DEVELOPING.md.jinja:20-21, 50-51, 57-58, 72-73, 112-113, 199-200` declares 6 marker regions filled by `agents:gen` (`agents/gen.jinja:231-234, 609-654`) using `splice()` and checked by `gen --check` (`mise.toml.jinja:61-70`). `_workflow_jobs()` regex (`agents/gen.jinja:701`) misses dynamic `weekly.yml:58` swap command; snapshots keep empty regions (`copier.yml:307`, `selfhost.py:307`). | Minor (`G3` for `prereqs` accuracy; `G8` for `_workflow_jobs` & snapshots) | Stdlib-only `agents:gen` runs before `mise run setup`; keeping `skip_tasks=True` avoids slow tool installs in snapshot tests. |
| **Cross-variant & OS accuracy** | Variant prose accurately reflects enabled blocks, workflows, and OS matrices. | `template/DEVELOPING.md.jinja:100` unconditionally says "against the built wheel"; `138` says "A weekly workflow opens a `copier update` pull request" (contradicting Renovate at `127`); `185-188` covers trusted publishing only for `pypi` (omitting `crates`, `npm`); `agents/gen.jinja:628-629` claims macOS is tested in CI unconditionally (`minimal`/`general` only test Linux via `includes/ci.jinja:141`). | Moderate (`G3`) | Conditional Jinja lines and accurate CI OS wording eliminate false claims across `minimal`, `general`, and `polyglot` renders. |
| **`.env.example` & secret hygiene** | Documented blueprint, gitignored `.env`, secret scanning, agent `Read` denies, and output redaction. | `template/.env.example.jinja` + `blocks/*/env.example.jinja` document keys with commented defaults; `blocks/core/gitignore.jinja:152-154` ignores `.env` & `.env.*` (`!.env.example`); `agents/gen.jinja:182-185, 772` denies agent `Read(.env*)`; `mise.toml.jinja:16-17` loads `.env` via `_.file = ".env"` without `redactions`; `agents/gen.jinja:633` states unconditionally `"every key is optional"`. | Moderate (`G6`, `G7`) | Pattern-based `redactions` protects tokens/passwords without masking `"0"`/`"1"` toggles; keeping commented defaults avoids clobbering shell env vars. |
| **OSPS-DO-06/07 & Security Insights** | Explicit build-from-source & dependency-policy docs linked cleanly from `security-insights.yml`. | `docs/project/security-baseline.md:45-46` (`template/.../security-baseline.md.jinja:49-50`) cites `DEVELOPING.md` Dependency Policy (`OSPS-DO-06.01`) and Setup (`OSPS-DO-07.01`); `DEVELOPING.md.jinja:20-34` lacks an explicit `mise run build` step under Setup; `_metadata.py.jinja:172` links `dependency-management-policy` to `DEVELOPING.md` without `#dependency-policy` (unlike `#releasing` at `:232`). | Minor (`G5`) | Two small edits tighten audit traceability for OSPS L2 and CLOMonitor. |

### Ideal vs. As-Built Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

- **Separate the social contract from the operational manual:** Keep `.github/CONTRIBUTING.md` focused on scope, governance, DCO sign-off, and PR flow where [GitHub Community Health Files](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/setting-guidelines-for-repository-contributors) surface it automatically, while placing setup, commands, env keys, CI tables, and releasing in `docs/DEVELOPING.md` linked from `README.md`, `.github/CONTRIBUTING.md`, and the docs site.
- **Deliver single-command setup parity across environments:** Empirical newcomer research ([Steinmacher et al., 2015](https://doi.org/10.1016/j.infsof.2014.11.001)) shows setup hurdles stop first-time contributors; laptops, [Dev Containers](https://containers.dev/implementors/json_reference/), CI, and [cloud agent](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/coding-agent/customize-the-agent-environment) sandboxes should converge on `mise trust && mise run setup` with block prerequisites (`rustup` and OS `apt` libs) handled automatically.
- **Derive volatile operational tables from live repository metadata:** To prevent the staleness and runtime-vs-doc mismatches measured by [Aghajani et al. (ICSE 2019)](https://doi.org/10.1109/ICSE.2019.00122), keep human narrative outside markers while generating verb, layout, OS matrix, env key, CI job, and package tables from repo metadata with CI drift checks.
- **Meet OSPS Baseline L2 auditability directly in-tree:** Satisfy `OSPS-DO-06.01` and `OSPS-DO-07.01` (`v2026.02.19` / `v2026.08.28`, [OpenSSF OSPS Baseline](https://baseline.openssf.org/)) with explicit setup, lockfile, and `mise run build` instructions wired via `#dependency-policy`, `#setup`, and `#releasing` in [OpenSSF Security Insights](https://github.com/ossf/security-insights) (`v2.2.0`).
- **Protect `.env` workflows in depth without clobbering shells:** Keep committed `.env.example` lines commented out following [Twelve-Factor Factor III](https://12factor.net/config) and test settings parity, while defending `.env` against [2025–2026 secret sprawl](https://www.gitguardian.com/state-of-secrets-sprawl-report-2026) and agent exfiltration CVEs ([`CVE-2025-55284`](https://nvd.nist.gov/vuln/detail/CVE-2025-55284), [`CVE-2026-54316`](https://nvd.nist.gov/vuln/detail/CVE-2026-54316)) via gitignore rules, agent `Read` denies, and [`mise` `redactions`](https://mise.jdx.dev/environments/).

#### 2. Directory & File Structure: As-Built (Current) vs. Ideal

```text
As-Built Current Repo (verified 2026-11-27, post T01-T16)
├── template/
│   ├── docs/DEVELOPING.md.jinja                  [changed by T01; implemented - G1,G2,G5,G6; drift - T14]
│   ├── .github/CONTRIBUTING.md.jinja             [changed by T01,T08; implemented - G4]
│   ├── .devcontainer/devcontainer.json.jinja     [implemented - G2,Q1]
│   ├── .env.example.jinja                        [aligned; minor join newline bug on line 27]
│   ├── .config/mise/config.toml.jinja            [changed by T01; implemented - G6,Q2]
│   ├── .config/mise/tasks/agents/gen.jinja       [implemented - G3,G7,G9]
│   ├── .config/mise/tasks/repo/_metadata.py.jinja [changed by T01; implemented - G5]
│   ├── {if docs}docs/.scripts/macros.py.jinja    [implemented - G4]
│   ├── {if docs}docs/project/security-baseline.md.jinja [implemented - G5; updated by T09]
│   ├── {if docs}docs/getting-started/{quickstart,installation}.jinja [implemented - G4]
│   └── {if python}{py_dir}/tests/unit/test_settings.py.jinja [changed by T01; implemented - G7,Q3]
├── blocks/{core,python,node,rust}/mise.toml.jinja [implemented - G4,Q4; updated by T07 --locked]
├── blocks/{core,api,db,node,oci,python}/env.example.jinja [aligned; trailing newline defect in oci]
├── docs/                                         [changed by T01 from root]
│   ├── DEVELOPING.md                             [implemented - G1,G3,G5,G6; drift - T10 ci-ok & T14]
│   ├── project/{developing.md,security-baseline.md,agents/cloud.md} [aligned]
│   ├── .scripts/macros.py                        [aligned; G9 links normalized]
│   └── concepts/files/developing.md              [aligned prose; minor T07 wording drift]
├── .github/
│   ├── CONTRIBUTING.md                           [changed by T01; implemented - G4]
│   ├── security-insights.yml                     [implemented - G5]
│   └── workflows/dependencies.yml                [changed by T14 from renovate.yml]
├── .config/mise/{config.toml,mise.lock,tasks/agents/gen} [implemented - G6,G9; locked by T07]
├── .devcontainer/devcontainer.json               [implemented - G2,Q1; rust/apt conditional on block]
├── .env.example                                  [aligned; line 24 GH_TOKEN newline join defect]
└── tests/
    ├── unit/test_developing_links.py             [implemented - G9]
    ├── integration/test_{render_structure,root_files}.py [implemented - G2,G4,G5,G6,G9]
    └── snapshots/{minimal,general,python,polyglot}/ [refreshed - G1..G9; drift - T14, env.example]

Ideal Target Setup
├── template/ & blocks/
│   ├── docs/DEVELOPING.md.jinja                  [renovate/dependabot dynamic wording matching T14]
│   ├── .env.example.jinja + blocks/*/env.example.jinja [clean blank-line separation across all fragments]
│   └── .devcontainer/, .config/mise/, agents/gen, _metadata.py, test_settings [matches As-Built]
├── Root & Project-Owned Docs
│   ├── docs/DEVELOPING.md                        [sync PR gate wording to ci-ok + pr | title and T14]
│   ├── .github/CONTRIBUTING.md & security-baseline.md & security-insights.yml [matches As-Built]
│   └── docs/concepts/files/developing.md         [update core:setup --locked, mise.lock path, G9 note]
└── Verification & Snapshots
    ├── tests/snapshots/*/{docs/DEVELOPING.md,.env.example} [refreshed after template wording + newline fix]
    └── mise run format, core:lint, self, gen, unit, docs:prose, docs:links [0 errors across repo]
```

#### 3. Architecture & Execution Flows: As-Built (Current) vs. Ideal

```mermaid
flowchart LR
    sources["Config, Tasks, .env.example, Workflows"] --> gen["agents:gen and repo:gen"]
    gen --> dev["docs/DEVELOPING.md 6 Marker Regions"]
    gen --> insights[".github/security-insights.yml"]
    dev --> site["docs/project/developing.md"]
    dev --> devnull["Package AGENTS.md and README Links via ../"]
    local["mise trust and mise run setup"] --> core["core:setup with --locked"]
    core --> lang["python:setup and node:setup via wait_for"]
    dc["devcontainer.json"] --> apt["onCreateCommand apt and Rust Feature"]
    apt --> local
```

```mermaid
flowchart LR
    tmpl["template/.env.example.jinja"] --> frag["blocks/*/env.example.jinja"]
    frag --> envex[".env.example Commented Defaults"]
    envex --> testpy["test_env_example_documents_all_fields"]
    envex --> dotenv["Local gitignored .env"]
    dotenv --> redact["mise redactions Pattern Masking"]
    dotenv --> deny["Agent Read Deny Rules"]
```

What changed from pre-task baseline:

- `template/docs/DEVELOPING.md.jinja`, `docs/DEVELOPING.md`, `.devcontainer/devcontainer.json.jinja`, `template/.config/mise/config.toml.jinja`, `blocks/{python,node}/mise.toml.jinja`, `_metadata.py.jinja`, and `agents/gen.jinja` now unify `mise trust && mise run setup`, automate block `rustup`/OS packages in Dev Containers, redact credential-shaped env vars in `mise`, fix CI OS/Renovate/wheel/anchor inaccuracies (`G1`–`G7`), and prefix `packages` links with `../` (`G9`).
- Cross-task `T01` relocated `DEVELOPING.md` into `docs/`, `CONTRIBUTING.md` into `.github/`, and `mise.toml` into `.config/mise/config.toml`.
- Cross-task `T07`, `T09`/`T10`, and `T14` subsequently updated `core:setup` (`--locked`), CI merge gates (`ci-ok` + `pr | title`), and dependency automation (`renovate.yml` -> `dependencies.yml`), creating a small wording delta in `DEVELOPING.md` and `docs/concepts/files/developing.md`.

#### 4. Files, Ownership & Flow Support Matrix (Verified on Disk)

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Live Status vs. Ideal | Gap / Task Ref |
| :--- | :--- | :--- | :--- | :--- |
| `template/docs/DEVELOPING.md.jinja` | Template-managed source | Generates `docs/DEVELOPING.md` across all renders (`snapshots/`, `mise run render`) | Drift Detected | `G1`–`G6`; `T14` `renovate.yml` refs |
| `docs/DEVELOPING.md` | Project-owned (seeded once, derived regions inside) | Local/cloud/container manual, `docs/project/developing.md`, OSPS-DO-06/07 | Drift Detected | `G1`–`G6`; `T01`, `T10` (`:214`), `T14` (`:259`) |
| `template/.github/CONTRIBUTING.md.jinja`, `.github/CONTRIBUTING.md` | Seed-once / Project-owned (`tests/integration/test_render_structure.py`) | GitHub UI contributor prompt, `mise trust && mise run setup`, links to `docs/DEVELOPING.md` | Matches Ideal | `G4`, `Q4`; `T01`, `T08` |
| `template/.devcontainer/devcontainer.json.jinja`, `.devcontainer/devcontainer.json` | Template-managed (`mise run self --check`, `test_editor_settings_merge_blocks`) | VS Code / Codespaces `onCreateCommand` apt/Rust + `postCreateCommand: mise run setup` | Matches Ideal | `G2`, `Q1` |
| `template/.config/mise/config.toml.jinja`, `.config/mise/config.toml` | Template-managed (`mise run self --check`, `test_developing_and_mise_standards`) | Verb registry, `[env] _.file = ".env"`, top-level `redactions`, `mise.lock` platforms | Matches Ideal | `G6`, `Q2`; `T01`, `T07` |
| `blocks/{core,python,node,rust}/mise.toml.jinja` | Block-fragment (`mise run test-int`, `test_developing_and_mise_standards`) | `core:setup` (`--locked`) ordered before `python:setup` and `node:setup` via `wait_for` | Matches Ideal | `G4`, `Q4`; `T07` |
| `template/.config/mise/tasks/agents/gen.jinja`, `.config/mise/tasks/agents/gen` | Template-managed (`mise run self --check`, `gen --check`, `test_developing_links.py`) | Populates 6 `docs/DEVELOPING.md` regions (`prereqs` CI OS, `env`, `../` `packages`), cloud allowlist page | Matches Ideal | `G3`, `G7`, `G9`; `_workflow_jobs` `G8` |
| `template/.config/mise/tasks/repo/_metadata.py.jinja`, `.github/security-insights.yml` | Template-managed & Derived (`repo:gen --check`, `test_security_insights`) | Machine-readable OSPS / CLOMonitor metadata (`#dependency-policy`, `#releasing`) | Matches Ideal | `G5`; `T01` |
| `docs/project/security-baseline.md` & `.jinja` | Seed-once / Project-owned | OSPS L2 control mapping (`OSPS-DO-06.01`, `OSPS-DO-07.01`, `OSPS-AC-03.01`) | Matches Ideal | `G5`; `T09` |
| `docs/.scripts/macros.py` & `.jinja`, `docs/project/developing.md` | Template-managed / Seed-once (`docs:build`, `docs:links`, `test_developing_links.py`) | Includes `docs/DEVELOPING.md` into Zensical and rewrites `../` package links to GitHub blobs | Matches Ideal | `G4`, `G9`; `T01` |
| `template/.env.example.jinja`, `.env.example`, `blocks/*/env.example.jinja`, `blocks/core/gitignore.jinja` | Template-managed + Block-fragment (`mise run self`, `AGENTS.md` sync) | Blueprint for optional local `.env` overrides; `.env*` gitignored; feeds `env` region | Drift Detected | `G7`; minor newline join bug |
| `template/.../tests/unit/test_settings.py.jinja` | Seed-once block test (`python:test-unit`, `test-renders`) | Enforces `Settings` fields match `.env.example` entries in rendered Python repos | Matches Ideal | `G7`, `Q3`; `T01` |
| `.claude/settings.json`, `.cursor/cli.json` | Derived (`agents:gen`, `agents:verify`) | Enforces `Read(./.env)` / `Read(**/.env)` agent deny boundaries | Matches Ideal | Stage A CVE defense; `T06` |
| `tests/unit/test_developing_links.py`, `tests/integration/test_{render_structure,root_files}.py` | Generator-only tests (`test-unit`, `test-int`) | Verifies `G9` `../` links + `rewrite_links`, Dev Container, `redactions`, `wait_for`, Security Insights | Matches Ideal | `G2`, `G4`–`G6`, `G9` |
| `docs/concepts/files/developing.md` | Generator-only concept essay (`docs:prose`, `docs:links`, `C7` guard) | Standalone architectural explanation of `DEVELOPING.md`, parity, and `.env` hygiene | Drift Detected | Stage D; minor `T07`/`G9` lag |

#### 5. Adoption Summary & Remaining Delta for `markurtz/template`

- **Adopted in Stage C:** Standardized `mise trust && mise run setup` with `wait_for = ["core:setup"]` (`G4`/`Q4`), automated Dev Container `rust` feature and `onCreateCommand` `apt-get` packages (`G2`/`Q1`), added `mise` top-level `redactions` (`G6`/`Q2`), tightened `docs/DEVELOPING.md` prerequisites, build step, Renovate/trusted-publishing notes, cloud link, CI OS matrix accuracy (`G1`–`G3`, `G5`), aligned `security-insights.yml#dependency-policy` (`G5`), added `test_env_example_documents_all_fields` (`G7`/`Q3`), and prefixed `../` on non-root package links (`G9`).
- **Intentionally kept (`G8` & platform constraints):** Retained the split between `.github/CONTRIBUTING.md`, `docs/DEVELOPING.md`, and `docs/project/developing.md`; kept `_workflow_jobs()` stdlib-only regex in `agents:gen` (pre-`mise run setup` bootstrap constraint); kept bash 3.2 compatibility in tasks and `skip_tasks=True` in static snapshot renders. Because `markurtz/template` is pre-release, no backwards-compatibility shims, `_migrations`, or released `CHANGELOG.md` entries were added.
- **Remaining delta:** Sync post-Stage-C wording from `T09`/`T10`/`T14` (`dependencies.yml`, `dependency_updater`, `ci-ok` + `pr | title`) and pre-`T07` lockfile wording in `docs/concepts/files/developing.md`, plus fix the missing newline where `.env.example.jinja` joins fragment comments (`# GH_TOKEN=# --- Generator`). *(Repo-wide `docs:links` Zensical `modern` CSS asset errors belong outside `T05`.)*

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write the final `docs/concepts/` essay until the reconciliation decisions below are approved.

### Disposition per Gap

| Gap | Proposed Path Forward | Disposition | Rationale & Cost |
| :--- | :--- | :--- | :--- |
| **G1** | Remove duplicate Windows bullet under `### Cloud Agents` in `template/DEVELOPING.md.jinja:44` and link to `docs/project/agents/cloud.md` when `docs` is enabled (and `AGENTS.md` otherwise). | `Adopt (Change System)` | Eliminates duplication with `prereqs` (`agents/gen.jinja:629`) and surfaces per-agent setup/allowlist docs. **Cost:** Low (`template/DEVELOPING.md.jinja`, `DEVELOPING.md`, 4 snapshots; no migration; not protected). |
| **G2** | Update `template/DEVELOPING.md.jinja:18` Prerequisites to note `rustup` when `rust` is enabled and block `system` apt packages (`rust`/`desktop`); update `template/.devcontainer/devcontainer.json.jinja` to conditionally install the `rust` Dev Container feature + `onCreateCommand` `apt-get` packages for `rust`/`desktop` `system` deps. | `Adopt (Change System)` | Fixes broken `postCreateCommand: "mise run setup"` in `rust`/`polyglot` Dev Containers and satisfies `OSPS-DO-07.01`. **Cost:** Medium (`template/DEVELOPING.md.jinja`, `template/.devcontainer/devcontainer.json.jinja` -> **protected `.devcontainer/devcontainer.json`**, `tests/snapshots/polyglot/`; no migration). |
| **G3** | In `template/DEVELOPING.md.jinja`: gate "against the built wheel" (`:100`) behind `'python' in enabled_blocks`; fix `:138` to state Renovate opens weekly `copier update` PRs (matching `:127`); extend `:185-188` trusted-publishing notes for `crates` and `npm`. In `template/.mise/tasks/agents/gen.jinja:628-629`: accurately scope macOS/Windows CI coverage to language/full matrices rather than unconditional "tested in CI". | `Adopt (Change System)` | Eliminates doc-vs-runtime contradictions ([Aghajani et al., 2019](https://doi.org/10.1109/ICSE.2019.00122)). **Cost:** Low–Medium (`template/DEVELOPING.md.jinja`, `template/.mise/tasks/agents/gen.jinja` -> **protected `.mise/tasks/agents/gen`**, `DEVELOPING.md`, 4 snapshots; no migration). |
| **G4** | Add `wait_for = ["core:setup"]` to `blocks/python/mise.toml.jinja:12-18` and `blocks/node/mise.toml.jinja:8-18`; standardize `template/CONTRIBUTING.md.jinja:60-61` and `template/.../macros.py.jinja:129-130` on `mise trust && mise run setup` (matching `DEVELOPING.md` and `AGENTS.md`). | `Adopt (Change System)` | Removes conflicting setup instructions across root/docs files and prevents parallel `mise run setup` race conditions on fresh clones. **Cost:** Low–Medium (`blocks/{python,node}/mise.toml.jinja` -> **protected `mise.toml`**, `template/CONTRIBUTING.md.jinja`, `CONTRIBUTING.md`, `macros.py.jinja`, snapshots; no migration). |
| **G5** | Add an explicit build-from-source command (`mise run build` when buildable blocks exist) and SDK/lockfile reference under `## Setup` in `template/DEVELOPING.md.jinja`, update `template/.../security-baseline.md.jinja:50` accordingly, and point `dependency-management-policy` in `template/.mise/tasks/repo/_metadata.py.jinja:172` to `DEVELOPING.md#dependency-policy`. | `Adopt (Change System)` | Satisfies `OSPS-DO-07.01` (`v2026.02.19`) unambiguously and aligns Security Insights anchors with `#releasing`. **Cost:** Low (`template/DEVELOPING.md.jinja`, `DEVELOPING.md`, `security-baseline.md{.jinja,}`, `_metadata.py.jinja` -> **protected `.mise/tasks/repo/_metadata.py`**, snapshots; no migration). |
| **G6** | Add pattern-based `redactions = ["*_TOKEN", "*_SECRET", "*_KEY", "*_PASSWORD", "DATABASE_URL"]` in `template/mise.toml.jinja` (alongside `[env] _.file = ".env"`) and mention automatic task-output redaction in `template/DEVELOPING.md.jinja` `## Environment`. | `Adopt (Change System)` | Masks sensitive `.env` credentials in `mise run` task logs without falsely redacting `"0"`/`"1"` flags. **Cost:** Low (`template/mise.toml.jinja` -> **protected `mise.toml`**, `template/DEVELOPING.md.jinja`, `DEVELOPING.md`, snapshots; no migration). |
| **G7** | Keep commented-out defaults in `.env.example` so `cp .env.example .env` never overrides shell-exported variables or pins stale values; replace unconditional `"every key is optional"` in `template/.mise/tasks/agents/gen.jinja:633` with `"uncomment only the keys you want to override"`. *(Optional `settings.py` <-> `.env.example` drift test in Q3.)* | `Adopt` (wording) / `Keep` (commented defaults) | Preserves shell-override precedence while avoiding false claims in downstream apps with required keys. **Cost:** Low (`template/.mise/tasks/agents/gen.jinja` -> **protected `.mise/tasks/agents/gen`**, snapshots; no migration). |
| **G8** | Keep `_workflow_jobs()` stdlib-only regex (`agents/gen.jinja:676-705`) and `skip_tasks=True` snapshot behavior (`copier.yml:307`, `selfhost.py:307`). *(Optional: add a unit/integration assertion for `developing_regions()`.)* | `Keep (Document Rationale)` | `agents:gen` must remain stdlib-only before `mise run setup`, and `test-renders` already exercises full `agents:gen` execution in rendered repos. **Cost:** Zero. |
| **G9** | Prefix non-root package links in `developing_regions()` (`template/.config/mise/tasks/agents/gen.jinja:709-714`) with `../` (`[AGENTS.md](../{folder}/AGENTS.md)` and `[README](../{folder}/README.md)`), matching `docs/DEVELOPING.md`'s post-T01 folder depth. | `Adopt (Change System)` | Fixes broken relative links in multi-folder renders (`polyglot`) and aligns with `docs/.scripts/macros.py` `rewrite_links` (`docs/` + `../{folder}/...` -> `{REPO_BLOB}/{folder}/...`). **Cost:** Low (`template/.config/mise/tasks/agents/gen.jinja` -> **protected `.config/mise/tasks/agents/gen`**, 4 snapshots; no migration). |

### Planned Stage C System Changes *(Subject to Maintainer Approval)*

Paths marked **`[PROTECTED]`** sync into files listed under `AGENTS.md` Boundaries / `[protected]` during `mise run self` and require explicit maintainer approval here:

- [ ] `template/DEVELOPING.md.jinja` *(propagates to root `DEVELOPING.md` on `Seed` / manual sync because `DEVELOPING.md` is in `PROJECT_OWNED`)*: apply `G1`, `G2` (prerequisites), `G3` (conditional wheel text, Renovate copier wording, crates/npm trusted publishing), `G5` (explicit build-from-source step), and `G6` (redaction note).
- [ ] `template/.devcontainer/devcontainer.json.jinja` **`[PROTECTED -> .devcontainer/devcontainer.json]`**: apply `G2` (conditional Rust feature + `onCreateCommand` apt packages from `rust`/`desktop` `system` lists).
- [ ] `template/.mise/tasks/agents/gen.jinja` **`[PROTECTED -> .mise/tasks/agents/gen]`**: apply `G3` (`prereqs` OS/CI matrix accuracy) and `G7` (`env` region wording).
- [ ] `blocks/python/mise.toml.jinja` and `blocks/node/mise.toml.jinja` **`[PROTECTED -> mise.toml]`**: apply `G4` (`wait_for = ["core:setup"]` on `python:setup` and `node:setup`).
- [ ] `template/mise.toml.jinja` **`[PROTECTED -> mise.toml]`**: apply `G6` (pattern-based `redactions` setting).
- [ ] `template/CONTRIBUTING.md.jinja` and `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/.scripts/macros.py.jinja`: apply `G4` (align setup command to `mise trust && mise run setup`, plus sync root `CONTRIBUTING.md`).
- [ ] `template/.mise/tasks/repo/_metadata.py.jinja` **`[PROTECTED -> .mise/tasks/repo/_metadata.py]`** and `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/project/security-baseline.md.jinja`: apply `G5` (`DEVELOPING.md#dependency-policy` anchor and `OSPS-DO-07.01` wording, plus sync root `docs/project/security-baseline.md`).
- [ ] Propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`.
- [ ] Verify `mise run check`, `mise run self --check`, `mise run test-int`, and targeted `mise run test-renders`.

### Open Questions for Maintainer Review

1. **Q1 (`G2` — Dev Container parity):** Should `template/.devcontainer/devcontainer.json.jinja` conditionally install the Rust feature and `rust`/`desktop` `system` apt packages via `onCreateCommand` when those blocks are enabled, or leave them as manual prerequisites in `DEVELOPING.md`?
   - **Recommendation:** Automate conditionally per enabled block so `postCreateCommand: "mise run setup"` succeeds out of the box across every template size.
2. **Q2 (`G6` — `mise` output redaction):** Should `template/mise.toml.jinja` add pattern-based `redactions = ["*_TOKEN", "*_SECRET", "*_KEY", "*_PASSWORD", "DATABASE_URL"]`, or omit `redactions` and rely solely on git/agent `Read` protections?
   - **Recommendation:** Add pattern-based `redactions` so secrets loaded via `.env` are masked in `mise run` task logs while boolean toggles remain readable.
3. **Q3 (`G7` — `settings.py` <-> `.env.example` drift test):** Should Stage C also add a lightweight `python` block test verifying every field in `src/<pkg>/settings.py` is documented in `.env.example`, or keep that alignment as a review convention?
   - **Recommendation:** Add the lightweight test in the `python` block template so downstream Python projects catch undocumented settings automatically.
4. **Q4 (`G4` — Setup command & `wait_for`):** Should we add `wait_for = ["core:setup"]` to `blocks/{python,node}/mise.toml.jinja` and standardize all docs (`CONTRIBUTING.md`, `macros.py.jinja`, `DEVELOPING.md`, `AGENTS.md`) on `mise trust && mise run setup`, or keep `mise trust && mise install && mise run setup` everywhere?
   - **Recommendation:** Add `wait_for = ["core:setup"]` and standardize all docs on the shorter `mise trust && mise run setup`.

### Sign-Off Record

- **Decision Status:** `Approved`
- **Approved By:** Mark Kurtz
- **Date:** 2026-11-25
- **Notes:** Approved `G1`–`G7` (`Adopt`, including `[PROTECTED]` paths), `G8` (`Keep`), `Q1`–`Q4` (all recommended), PRD alignment, and pre-release rule (no migration/backwards-compatibility pathways required). Subsequently approved follow-up **`G9`** (`Adopt`) on `2026-11-25`; maintainer applied `g9-developing-links.patch` to protected `template/.config/mise/tasks/agents/gen.jinja`, `.config/mise/tasks/agents/gen`, and the 4 snapshot copies. Applied against the post-T01 layout (`docs/DEVELOPING.md`, `.github/CONTRIBUTING.md`, `.config/mise/config.toml`, `.config/mise/tasks/`).

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:**
  - `G1` Adopt: Updated `template/docs/DEVELOPING.md.jinja` (and self-hosted `docs/DEVELOPING.md`) to remove the duplicate Windows line under `### Cloud Agents` and cross-link `[AGENTS.md](../AGENTS.md)` and `[Cloud Agents](project/agents/cloud.md)`.
  - `G2` Adopt & `Q1` Conditional Dev Container automation: Added `rustup` prerequisite and Dev Container `rustup`/system-libs guidance in `template/docs/DEVELOPING.md.jinja` (and `docs/DEVELOPING.md`); updated `template/.devcontainer/devcontainer.json.jinja` with conditional `ghcr.io/devcontainers/features/rust:1` (`rust` block enabled) and `onCreateCommand` `"set -e; sudo apt-get update; sudo apt-get install -y --no-install-recommends ..."` over deduplicated non-`core` `block(b).system` packages.
  - `G3` Adopt: Updated `template/docs/DEVELOPING.md.jinja`, `docs/DEVELOPING.md`, and `template/.config/mise/tasks/agents/gen.jinja` (`prereqs`) for conditional "built wheel" vs "built artifacts", Renovate `copier` wording replacing the stale "A weekly workflow opens..." claim, OIDC trusted publishing notes (`crates`/`npm`), and accurate `has_matrix` Linux/macOS/Windows CI coverage.
  - `G4` Adopt & `Q4` Recommended: Standardized contributor onboarding on `mise trust && mise run setup`, added `wait_for = ["core:setup"]` on `python:setup` (`blocks/python/mise.toml.jinja`) and `node:setup` (`blocks/node/mise.toml.jinja`) while keeping `rust:setup` for `python-ext`, and propagated `template/.github/CONTRIBUTING.md.jinja`, `.github/CONTRIBUTING.md`, `template/{% if 'docs' in enabled_blocks %}docs{% endif %}/.scripts/macros.py.jinja`, and the `docs/` getting-started templates.
  - `G5` Adopt: Added conditional `mise run build` plus `.config/mise/conf.d/` and lockfile inventory under `## Setup` in `template/docs/DEVELOPING.md.jinja` (and `docs/DEVELOPING.md`); updated `dependency-management-policy` in `template/.config/mise/tasks/repo/_metadata.py.jinja` (and `.github/security-insights.yml:106`) to `docs/DEVELOPING.md#dependency-policy`, and updated `OSPS-DO-06.01`/`07.01` citations in `template/.../project/security-baseline.md.jinja` and `docs/project/security-baseline.md`.
  - `G6` Adopt & `Q2` Recommended: Configured top-level `redactions = ["*_TOKEN", "*_SECRET", "*_KEY", "*_PASSWORD", "DATABASE_URL"]` in `template/.config/mise/config.toml.jinja` (and `.config/mise/config.toml`) and documented it under `## Environment` in `template/docs/DEVELOPING.md.jinja` (and `docs/DEVELOPING.md`).
  - `G7` Adopt & `Q3` Recommended: Updated `template/.config/mise/tasks/agents/gen.jinja` to say `"uncomment only the keys you want to override."` and added `test_env_example_documents_all_fields` in `template/{% if 'python' in enabled_blocks %}{{ block_folders['python'] }}{% endif %}/tests/unit/test_settings.py.jinja`.
  - `G8` Keep: Retained `docs/DEVELOPING.md` split from `.github/CONTRIBUTING.md` + `docs/project/developing.md` wrapper and documented the architecture in Stage D.
  - `G9` Adopt: Maintainer applied the `../` prefix fix to `developing_regions()` (`packages` links) across `template/.config/mise/tasks/agents/gen.jinja:705-714`, `.config/mise/tasks/agents/gen`, and all 4 `tests/snapshots/*/.config/mise/tasks/agents/gen` copies; confirmed `docs/.scripts/macros.py` (`rewrite_links`, lines `162-170`) normalizes `docs/../{folder}/...` cleanly without changes.
  - Added integration coverage in `tests/integration/test_render_structure.py` (`test_editor_settings_merge_blocks`, `test_developing_and_mise_standards`) and `tests/integration/test_root_files.py` (`test_security_insights`), added unit coverage in `tests/unit/test_developing_links.py` (`TestDevelopingPackageLinks`), and refreshed all 4 snapshot trees under `tests/snapshots/` (`general`, `minimal`, `python`, `polyglot`).
- **Checks Run:**
  - `uv run ruff format --check tests/unit/test_developing_links.py tests/integration/test_render_structure.py` (`2 files already formatted`), `uv run ruff check tests/unit/test_developing_links.py` (`All checks passed!`), `mise run types` (`All checks passed!`), and `mise run test-unit` (`237 passed in 39.57s`): all exited `0`. *(Repo-wide `mise run python:format --check` and `mise run python:lint` failed only on unrelated concurrent changes in `.config/mise/tasks/repo/_readme.py` and `tests/integration/test_render_structure.py:906`.)*
  - `uv run pytest -n 0 tests/integration/test_render_structure.py -k "developing_and_mise and (polyglot or python) and not agents"`: `11 passed, 6519 deselected in 642.80s` (`exit 0`).
  - `uv run pytest tests/integration/test_root_files.py -k security_insights`: `61 passed` (`exit 0`, pre-`G9` Stage C run; no `_metadata.py` or Security Insights changes in `G9`).
  - `mise run self --check`: exited `1` solely on unrelated concurrent drift in `.config/mise/tasks/repo/_readme.py` (`.config/mise/tasks/agents/gen` and `docs/DEVELOPING.md` matched their renders with zero drift).
  - `mise exec -- reuse lint-file tests/unit/test_developing_links.py template/.config/mise/tasks/agents/gen.jinja .config/mise/tasks/agents/gen docs/.scripts/macros.py tests/integration/test_render_structure.py`: exited `0`.
  - Earlier Stage C checks (pre-`G9`): `mise run gen --check` (`exit 0`); `mise run test-renders -k "python and not lifecycle"` (`24 passed, 4 failed, 61 skipped, 11 errors` — rendered Python `python:test-unit` passed `27 passed in 8.29s`, while `[python]` `SC2043` / `SECRETS.md` failures and `[polyglot]` `uv lock` errors were unrelated baseline issues).

### Stage D — Concept Doc Delivery

- **Doc Path:** [`docs/concepts/files/developing.md`](../../docs/concepts/files/developing.md) (authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile)
- **Shared File Updates:**
  - `zensical.toml` (added `"concepts/files/developing.md"` under `"Repository and community files"`)
  - `docs/concepts/index.md` (added bullet under `## Repository and Community Files`)
  - `.config/vale/styles/config/vocabularies/Project/accept.txt` (added `Aghajani`, `CLOMonitor`, `Devbox`, `DSNs`, `Steinmacher`)
  - [`plans/docs-deep-dives-prd.md`](../docs-deep-dives-prd.md) (updated Progress to `3 / 44` active topic tasks completed and marked T05 `Done` with aligned Key Sources & Pillars)
- **Verification Results:**
  - [x] Zero `TEMPLATE:` HTML comment markers in `docs/concepts/files/developing.md` or `plans/research/05-developing.md` (`C7` guard clean) and portable Markdown (no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`)
  - [x] `rumdl check` on T05 Markdown files (`Success: No issues found in 6 files`), `mise run gen --check`, `mise run python:format --check`, `mise run python:lint`, `mise run types`, and `mise run test-unit` (`228 passed`) — all passed (repo-wide `mise run check` / `reuse lint --lines` not green due to unrelated dirty-baseline issues in other `plans/research/*.md` files)
  - [x] `mise run docs:links` (incl. `zensical build --clean --strict`: `No issues found`, `6657 OK`, `0 Errors`, `626 Excluded`), `llms.txt`/`llms-full.txt` clean (`0` `plans/` matches), and `vale --config .config/vale.ini docs/concepts/files/developing.md docs/concepts/index.md` (`0 errors, 0 warnings and 0 suggestions in 2 files`); `vale` on `docs/DEVELOPING.md` flagged 12 pre-existing tool/spelling items exposed after T01 moved `DEVELOPING.md` into `docs/`
  - [ ] `mise run self --check` — blocked only by 10 unrelated/concurrently modified baseline files (`docs/DEVELOPING.md` matched its render cleanly)

### Post-Completion Verification Audit & Issues Log *(Review Gate)*

#### 1. Gap & Decision Verification (`G#` / `Q#` vs. Live Repo)

| ID | Approved Decision | Live Disk Verification | Status | Notes / Cross-Task Ref |
| :--- | :--- | :--- | :--- | :--- |
| **G1** | Adopt: remove duplicate Windows line under `### Cloud Agents`; link `AGENTS.md` + `cloud.md` | `template/docs/DEVELOPING.md.jinja:49`, `docs/DEVELOPING.md:45`, all 4 `tests/snapshots/*/docs/DEVELOPING.md` verified clean | `Verified` | Preserved after `T01`–`T16` |
| **G2 / Q1** | Adopt: `rustup`/system-libs docs + conditional `rust:1` feature & `onCreateCommand` `apt-get` | `template/docs/DEVELOPING.md.jinja:18,45`, `template/.devcontainer/devcontainer.json.jinja:12-32`, `tests/snapshots/polyglot/.devcontainer/devcontainer.json:99-104` verified | `Verified` | Enforced by `test_editor_settings_merge_blocks` |
| **G3** | Adopt: wheel vs. artifacts gating, Renovate copier wording, `crates`/`npm` publishing, CI OS accuracy | `template/docs/DEVELOPING.md.jinja:107,196-203` & `agents/gen.jinja:686-698` verified; however `template/docs/DEVELOPING.md.jinja:70,133-135,145`, `docs/DEVELOPING.md:259`, and snapshots still say `renovate.yml` and assume Renovate even when `dependabot` or `none` is selected | `Drifted / Regressed` | `T14` renamed workflow to `dependencies.yml` and added `dependency_updater` |
| **G4 / Q4** | Adopt: `wait_for = ["core:setup"]` & unified `mise trust && mise run setup` | `blocks/python/mise.toml.jinja:19`, `blocks/node/mise.toml.jinja:11`, `.github/CONTRIBUTING.md:60`, `docs/.scripts/macros.py:127`, `getting-started/*.jinja` verified | `Verified` | `T07` enhanced `core:setup` with `mise install --locked --quiet` |
| **G5** | Adopt: `mise run build` + lockfiles under Setup; `#dependency-policy` anchor; OSPS docs | `template/docs/DEVELOPING.md.jinja:33-38`, `docs/DEVELOPING.md:31-34`, `.github/security-insights.yml:106`, `docs/project/security-baseline.md:45-46` verified | `Verified` | `test_security_insights` and `docs:prose` pass |
| **G6 / Q2** | Adopt: top-level `redactions` in `mise` config & `## Environment` note | `template/.config/mise/config.toml.jinja:11`, `.config/mise/config.toml:9`, `docs/DEVELOPING.md:154` verified | `Verified` | Verified by `mise run self --check` (`exit 0`) & `test_developing_and_mise_standards` |
| **G7 / Q3** | Adopt/Keep: commented `.env.example`, `"uncomment only..."` wording, Python `Settings` test | `agents/gen.jinja:701`, `.env.example`, `test_settings.py.jinja:53-70` verified; minor pre-existing formatting defect found at `.env.example:24` & `polyglot`/`python` `.env.example:30` (`# GH_TOKEN=# --- Generator`) | `Verified` | Fragment newline defect captured below in Follow-Up `F3` |
| **G8** | Keep: `_workflow_jobs()` stdlib regex & snapshot `skip_tasks=True` | `_workflow_jobs()` unchanged at `template/.config/mise/tasks/agents/gen.jinja:744-773`; rationale documented in `docs/concepts/files/developing.md:87` | `Verified` | `mise run core:lint` & `format --check` clean |
| **G9** | Adopt: `../{folder}/AGENTS.md` and `../{folder}/README.md` in `developing_regions()` | Applied across all 6 `gen{.jinja,}` files (`gen.jinja:711-713`, `.config/mise/tasks/agents/gen:709-711`, 4 snapshots); `tests/unit/test_developing_links.py` passes (`2 passed in 8.79s`) | `Verified` | `macros.py:165` `rewrite_links` confirmed safe |

#### 2. Concept Doc Alignment Check (`docs/concepts/files/developing.md`)

- **Portable Markdown & automated gates:** Verified clean via live `2026-11-27` checks — `docs:prose` (`vale --config .config/vale.ini --no-exit docs/ README.md`: `0 errors, 0 warnings and 0 suggestions in 62 files`), `core:lint`, `format --check`, and grep checks show zero `!!!`, `???`, `===`, `# (N)!`, zero `<br/>`/parentheses/`&`/quoted pipe labels in Mermaid (`lines 32-40`), and zero `<!-- TEMPLATE:` markers.
- **Technical accuracy vs. current live repo (post `T01`–`T16`):**
  - Core path structure (`docs/DEVELOPING.md`, `.github/CONTRIBUTING.md`, `.config/mise/config.toml`, `.config/mise/tasks/agents/gen`, `.config/mise/tasks/repo/_metadata.py.jinja`), six marker region names (`lines 46-53`), `wait_for = ["core:setup"]` (`line 61`), `redactions` (`line 72`), `test_env_example_documents_all_fields` (`line 73`), and `G8` rationale (`line 87`) all match disk state.
  - **Minor staleness from `T07`:** `line 61` says `core:setup runs mise install --quiet`, whereas live `blocks/core/mise.toml.jinja:9` now runs `mise install --locked --quiet` when `.config/mise/mise.lock` exists; `line 83` refers to `mise.lock` instead of `.config/mise/mise.lock`.
  - **Post-Stage-D `G9` omission (minor):** `docs/concepts/files/developing.md` was published before `G9` landed, so it does not yet mention the `../{folder}/...` package link offset (`G9`) or `tests/unit/test_developing_links.py` (nor include a compact ownership summary table from Part 1).

#### 3. Cross-Task Changes, Regressions & Issues Surfaced

1. **`T14` (`renovate.yml` -> `dependencies.yml` and `dependency_updater`):** `T14` replaced `.github/workflows/renovate.yml` with conditional `.github/workflows/dependencies.yml` (`template/.github/workflows/`), but `template/docs/DEVELOPING.md.jinja:70,133-135,145`, `docs/DEVELOPING.md:259`, and all 4 snapshot `docs/DEVELOPING.md` copies still name `renovate.yml` and describe Renovate unconditionally without handling `dependency_updater = "dependabot" | "none"`.
2. **`T09` / `T10` (`ci-ok` + `pr | title` ruleset checks):** `T09`/`T10` updated `template/docs/DEVELOPING.md.jinja:117` and `docs/project/security-baseline.md:21,75` to name both `ci-ok` and `pr | title`, but project-owned `docs/DEVELOPING.md:214` still reads `Its ci-ok job is the only required check` (contradicting the ruleset and `template/docs/DEVELOPING.md.jinja`).
3. **`T07` & `T09` prose/config cleanups resolved earlier Vale baseline:** Earlier Stage D failures on `docs/DEVELOPING.md` (`12` Vale errors for `jactionlint`, `OSV-Scanner`, `Trivy`, `macOS's`, `lcov`, etc.) and `self --check` dirty-tree drift are now resolved (`mise run docs:prose`: `0` errors across 62 files; `mise run self --check`: `self-hosted files are current`; `mise run core:lint`, `mise run format --check`, and `mise run gen --check` all exit `0`). Only the two `T07` references in `docs/concepts/files/developing.md:61,83` need syncing.
4. **`.env.example` fragment concatenation defect:** On disk, `.env.example:24` contains `# GH_TOKEN=# --- Generator` and `tests/snapshots/python/.env.example:30` contains `# OCI_PLATFORMS=linux/amd64# --- template-python settings (src/template_python/settings.py)` because `template/.env.example.jinja:27` uses `{%-` stripping the trailing newline before `blocks/*/env.example.jinja` and `selfhost.py` fragments.
5. **Repo-wide `mise run docs:links` theme CSS error (`154 Errors` — outside `T05`):** Live `mise run docs:links` on `2026-11-27` passed all `9,112` content/page links (zero `T05` link errors) but exited `2` strictly on `77` built HTML pages referencing missing Zensical assets (`site/assets/stylesheets/modern/main.ebb7f775.min.css` and `palette.b60ce83d.min.css`), which belongs to `T32` / Zensical build config rather than `T05`.
6. **Protected-path & PRD check:** All protected files for `T05` (`G9`) have already been applied cleanly by the maintainer, and [PRD row `T05`](../docs-deep-dives-prd.md) (line 165) accurately reflects the live scope and pillars.

#### 4. Proposed Follow-Up Fixes *(Pending Verification Sign-Off)*

**System / Template Fixes (Stage C Follow-Up):**

1. **F1 (`T14` alignment in `template/docs/DEVELOPING.md.jinja`, `docs/DEVELOPING.md`, and `tests/snapshots/`):** Replace stale `renovate.yml` mentions at `:70,133,145` with `dependencies.yml` / Dependabot/Renovate wording conditional on `dependency_updater` (`renovate`, `dependabot`, `none`), sync `docs/DEVELOPING.md:259`, and refresh `tests/snapshots/*/docs/DEVELOPING.md` + `tests/integration/test_render_structure.py`.
2. **F2 (`T09`/`T10` alignment in `docs/DEVELOPING.md`):** Update `docs/DEVELOPING.md:214` to match `template/docs/DEVELOPING.md.jinja:117` and `docs/project/security-baseline.md:21,75` (`ci-ok` and `pr | title` required checks).
3. **F3 (`.env.example` fragment-join newline):** Ensure trailing newlines are preserved between `template/.env.example.jinja:27`, `blocks/*/env.example.jinja`, and `src/template_tools/selfhost.py` so `# GH_TOKEN=` and `# OCI_PLATFORMS=linux/amd64` never glue onto the next `# --- ...` header; re-run `mise run self` and `mise run snapshots`.

**Concept Doc Updates (Stage D Follow-Up):**

4. **F4 (`docs/concepts/files/developing.md` sync):** Update `line 61` to `mise install --locked --quiet`, update `line 83` to `.config/mise/mise.lock`, add a brief mention of the `G9` `../{folder}/...` package links + `tests/unit/test_developing_links.py`, and optionally add a compact ownership-tier table. *(No action in `T05` for the unrelated `docs:links` `modern/*.min.css` Zensical asset error; track under `T32`/docs build.)*

#### 5. Verification Sign-Off Record

- **Verification Status:** `Verified & Closed`
- **Reviewer:** `Mark Kurtz`
- **Date:** `2026-11-28`
- **Notes:** Maintainer applied `t05-protected-root-developing.patch`; propagated via `mise run self && mise run gen && mise run format && mise run snapshots` (updating root `DEVELOPING.md`, `GOVERNANCE.md`, `.github/SECURITY.md`, `.github/CODEOWNERS`, `.github/security-insights.yml`, `README.md`, `AGENTS.md`, and all 4 snapshot trees). Verified: `mise run check` (`exit 0`, `243` unit tests passed), `mise run docs:prose` (`0` errors in `61` files), `mise run docs:links` (`9,309 OK, 0 Errors`), `tests/integration/test_render_structure.py -k "developing_and_mise or editor_settings"` (`124 passed`), and `tests/integration/test_root_files.py -k security_insights` (`62 passed`). Note: `mise run self --check` / `TestSelfHost::test_current` still reports minor pre-existing formatting drift on `.config/mise/tasks/repo/_readme.py` when `mise run format` runs after `mise run self` (line 109 regex wrapping vs. `template/.config/mise/tasks/repo/_readme.py.jinja`), and `core:test-int` reports `7` pre-existing external URL errors in `T01`/`T02`/`T08`/`T36` files (`0` errors in `T05`).

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
