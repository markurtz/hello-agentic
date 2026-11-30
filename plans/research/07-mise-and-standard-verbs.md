<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T07` — Unified Interface: `mise.toml`, Tool Pinning & Verbs

- **Task ID:** `T07` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/tooling/mise-and-standard-verbs.md`
- **Priority / Scope:** `P0` · `R+O`
- **Current Stage:** `Done` *(Stages A–D complete)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** Approved — Mark Kurtz (2026-11-25)

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

Modern multi-language repositories face a two-part interface problem: contributors, CI runners, devcontainers, and AI coding agents all need the **exact same tool binaries** and a **single, predictable command vocabulary** across every language and stack. Without a unified interface, projects drift into "works on my machine" tool skew, duplicated setup logic across `README.md` and `.github/workflows/*.yml`, and fragile per-language task wrappers.

- **Unify polyglot tool versions and task orchestration in one declarative interface:** Rather than pairing separate runtime managers (`nvm`, `pyenv`, `rustup` wrappers, `asdf`) with an external task runner (`Make`, `just`, npm scripts), modern `mise`-based repositories declare pinned toolchains in `mise.toml` (or split `.config/mise/conf.d/*.toml` fragments) and expose a uniform task vocabulary (`mise run <verb>`) that local shells, CI workflows, devcontainers, and coding agents invoke identically ([mise Configuration Docs](https://github.com/jdx/mise/blob/main/docs/configuration.md), [mise File Tasks Docs](https://github.com/jdx/mise/blob/main/docs/tasks/file-tasks.md)).
- **Commit multi-platform cryptographic lockfiles and enforce `--locked` in CI:** Tool pins in `mise.toml` are resolution inputs; [`mise.lock`](https://github.com/jdx/mise/blob/main/docs/dev-tools/mise-lock.md) records the resolved versions, per-platform download URLs, SHA-256/BLAKE3 checksums, verified provenance (`github-attestations`, `cosign`, `minisign`, `slsa`), and format-v2+ native dependency sidecar digests (`uv.lock` for PyPI tools, `aube-lock.yaml` for npm tools). Teams configure `lockfile_platforms` for every contributor and CI target, check lockfile currency offline in lint/CI (`mise lock --check`), and run `mise install --locked` in CI (`jdx/mise-action` adds `--locked` automatically when a lockfile is present, per [`jdx/mise-action/src/index.ts`](https://github.com/jdx/mise-action/blob/main/src/index.ts)).
- **Treat `mise.toml`, `.mise/tasks/`, and restored caches as security boundaries:** Recent 2026 advisories across `mise` demonstrate that project-level tool configurations and task includes are executable attack surfaces. Best practice pairs `mise`'s built-in protections (`min_version` floor, configuration trust, `MISE_SAFE=1` safe mode for automated lockfile bumps, and `minimum_release_age` 24h+ cooldowns per [mise Security Docs](https://github.com/jdx/mise/blob/main/docs/security.md)) with repository controls (`CODEOWNERS` and agent write guards) and untrusted-PR cache isolation—because [`mise.lock` verifies downloads, not restored caches of already-extracted tool directories](https://github.com/jdx/mise/blob/main/docs/dev-tools/mise-lock.md).
- **Use POSIX/Bash 3.2–compatible shell or PEP 723 Python for portable file tasks:** Short wiring belongs in TOML `[tasks]` (`depends`, `wait_for`, `:::`, `sources`/`outputs`), while non-trivial scripts belong in executable file tasks (`.mise/tasks/`) for editor linting and syntax highlighting ([mise File Tasks Docs](https://github.com/jdx/mise/blob/main/docs/tasks/file-tasks.md)). Because macOS still ships GNU Bash `3.2.57` (2007) as `/bin/bash`, portable shell tasks avoid post-3.2 constructs (`mapfile`, `declare -A`, bare `"${arr[@]}"` under `set -u`), while complex logic uses [PEP 723](https://github.com/python/peps/blob/main/peps/pep-0723.rst) standalone Python scripts (`#!/usr/bin/env -S uv run --script --quiet`), with `MISE_WINDOWS_DEFAULT_INLINE_SHELL_ARGS=bash -c` aligning Windows Git Bash runners.
- **Pair a stable root verb contract with block routing, tool swaps, and changed-file scoping:** Exposing one canonical set of root verbs (`setup`, `format`, `lint`, `types`, `security`, `test-unit`, `test-int`, `test-e2e`, `test-docs`, `cov`, `build`, `docs`, `compat`, `check`, `check:fast`, `gen`) decouples callers (humans, CI jobs, agents) from underlying tools, lets pre-1.0 tools keep a tested fallback swap via env vars, and enables fast local loops (`CHANGED_ONLY=1`) without drifting from CI.

### Authoritative Specifications, Standards & Frameworks

- **[`mise` Configuration & `conf.d/*.toml`](https://github.com/jdx/mise/blob/main/docs/configuration.md) (`jdx/mise` `v2026.11.14`, released `2026-11-24`):** Loads system (`/etc/mise`), global (`~/.config/mise`), and directory-hierarchy project configs (`mise/conf.d`, `.mise/conf.d`, `.config/mise/conf.d`, then `config.toml` / `mise.toml` / `.mise.toml`), with `.local.toml` and `config.override.toml` overrides. Fragments in `conf.d/*.toml` load alphabetically before `config.toml` and share the config root's `mise.lock`. Dots in fragment filenames (e.g., `node.tools.toml`) are deprecated in favor of dashes (`node-tools.toml`).
- **[`mise.lock` & Lockfile Format Reference (`v0`–`v4`)](https://github.com/jdx/mise/blob/main/docs/dev-tools/mise-lock-reference.md) & [Lockfile Guide](https://github.com/jdx/mise/blob/main/docs/dev-tools/mise-lock.md):** `lockfile_version` has progressed through `0` (versions/URLs/checksums), `1` (`specifiers`), `2` (npm `aube-lock.yaml` and PyPI `uv.lock` transitive dependency sidecars under `.mise/locks/` or `.config/mise/locks/`), `3` (`packslip` `repository_ids`), and `4` (`npm` source `provenance` repository). Supports `lockfile_platforms` for cross-OS locking, `[tool_config] locked = true` to enforce locked mode per project root without breaking un-locked personal global tools, and offline `mise lock --check` to detect missing entries, checksums, or stale sidecars in CI.
- **[`mise` `pypi` Backend (`pipx:` compatibility)](https://github.com/jdx/mise/blob/main/docs/dev-tools/backends/pypi.md):** `pypi` is the canonical backend name (`mise backends ls` reports `pypi`, not `pipx`); `pipx:` remains a supported compatibility alias, though `pipx:tool` and `pypi:tool` are tracked as distinct tool keys and sidecar directories (`pipx-<name>/` vs `pypi-<name>/`). Crucially, `uvx_args` and `pipx_args` are **incompatible with dependency-graph locking**: `mise lock` (and `mise lock --check`) rejects any tool declaring `uvx_args` or `pipx_args`, and `mise install --locked` fails. Projects must use lockable semantic options (`with`, `expose`, `dependency_prereleases`, `indexes`, `sources`) instead.
- **[`mise` Tasks & `Usage` Specification (`jdx/usage` `v7.4.1`, `2026-11-23`)](https://github.com/jdx/usage/blob/main/docs/spec/index.md):** Both [TOML tasks](https://github.com/jdx/mise/blob/main/docs/tasks/toml-tasks.md) and [file tasks](https://github.com/jdx/mise/blob/main/docs/tasks/file-tasks.md) embed KDL-based `usage` specs (`#USAGE` comments or `usage = '...'`), generating `--help`, validation, `usage_*` env vars, and shell completions. In [running tasks](https://github.com/jdx/mise/blob/main/docs/tasks/running-tasks.md), `:::` runs multiple tasks with independent args in parallel, while `[tasks.<name>].env` applies to `run` commands and **not** to `depends`. `mise generate git-pre-commit` remains supported (and `mise` docs point to [`jdx/hk`](https://github.com/jdx/hk/releases) `v2.14.0`, `2026-11-23` as a full git-hook manager).
- **[`mise` Security Model & `mise audit`](https://github.com/jdx/mise/blob/main/docs/security.md):** Enforces configuration trust before executing `exec()`, hooks, `[env]`, `[settings]`, or tool options in project configs; supports `MISE_SAFE=1` for untrusted metadata/lockfile commands, `paranoid = true` to remove trust exemptions, 24h default `minimum_release_age` across backends, and [`mise audit`](https://github.com/jdx/mise/blob/main/docs/cli/audit.md) to query OSV.dev advisories for configured tools across `npm`, `pypi`/`pipx`, `cargo`, `gem`, `go`, `dotnet`, `github`, `aqua`, `packslip`, and core runtimes (`go`, `node`, `python`, `deno`, `bun`, `erlang`).
- **[`jdx/mise-action` (`v5.3.0`, `2026-11-21`)](https://github.com/jdx/mise-action/blob/main/action.yml):** Installs `mise` in CI (default `minimum_release_age: "24h"` when `version` is omitted), auto-detects `mise.lock` in root, `.config/`, `.config/mise/`, `.mise/`, and `mise/` to inject `--locked` on `mise install` ([`src/index.ts`](https://github.com/jdx/mise-action/blob/main/src/index.ts)), hashes `.config/mise/conf.d/*.toml` and `.config/mise/mise.lock` for cache keys ([`src/config-hash.ts`](https://github.com/jdx/mise-action/blob/main/src/config-hash.ts)), and supports `cache_save_post` and `mise_env`.
- **[Renovate `mise` Manager](https://github.com/renovatebot/renovate/blob/main/lib/modules/manager/mise/readme.md):** Natively discovers `.config/mise/conf.d/*.toml` ([`config-files.ts`](https://github.com/renovatebot/renovate/blob/main/lib/modules/manager/mise/config-files.ts)), supports `pypi:` and `pipx:` datasources, updates `mise.lock` plus `.mise/locks/` / `.config/mise/locks/` sidecars, runs `mise` in `MISE_SAFE=1` mode (requiring `allowedUnsafeExecutions: ["mise"]` when self-hosted), and supports `lockFileMaintenance` (`mise lock --bump`). Note in [`index.ts`](https://github.com/renovatebot/renovate/blob/main/lib/modules/manager/mise/index.ts): Renovate does not yet read `mise`'s own `minimum_release_age` setting.
- **[PEP 723 — Inline Script Metadata](https://github.com/python/peps/blob/main/peps/pep-0723.rst) (`Status: Final`, Created `2023-08-04`, Resolution `2024-01-08`) & [`uv` Scripts](https://github.com/astral-sh/uv/blob/main/docs/guides/scripts.md) (`astral-sh/uv` `0.13.10`, `2026-11-24`):** Standardizes `# /// script` TOML blocks (`requires-python`, `dependencies`) inside standalone Python scripts. When `# /// script` is present, `uv run --script` ignores the surrounding project's `pyproject.toml` and resolves an isolated environment; `dependencies = []` is required even when empty.
- **[GNU Coreutils `env -S`](https://github.com/coreutils/coreutils/blob/master/NEWS) (`coreutils 8.30`, `2018-07-01`) & macOS `/bin/bash` `3.2.57`:** `#!/usr/bin/env -S uv run --script --quiet` relies on `env -S` (`--split-string`, added in GNU Coreutils 8.30 and supported by macOS/BSD `env`), which is absent on minimal BusyBox/Alpine images unless GNU `coreutils` is installed. Meanwhile, macOS `/bin/bash` remains `GNU bash, version 3.2.57(1)-release` (verified locally `2026-11-24`), lacking Bash 4+ `mapfile`, `declare -A`, and empty-array `set -u` relaxation.
- **[OSV-Scanner Supported Lockfiles](https://github.com/google/osv-scanner/blob/main/docs/supported_languages_and_lockfiles.md) (`v2.7.1`, `2026-11-09`):** Scans `uv.lock`, `Cargo.lock`, `pnpm-lock.yaml`, etc., and does **not** scan `mise.lock`, leaving `mise.lock` tool vulnerability checks to `mise audit` (or Renovate `osvVulnerabilityAlerts` per package).
- **[Dev Container Specification](https://github.com/devcontainers/spec/blob/main/docs/specs/devcontainer-reference.md):** Defines `.devcontainer/devcontainer.json` for reproducible container environments, complementary to `mise` for OS/system libraries.

#### Current State of Repository Tooling (Verified `2026-11-24`)

| Tool / Standard | Repo Pin | Latest Verified (`2026-11-24`) | Notes & Deprecations |
| :--- | :--- | :--- | :--- |
| **`mise`** | `min_version = "2026.11.0"` | `v2026.11.14` (`2026-11-24`) | Active (`2026.11.14` adds experimental `cache.sandbox`). Dots in `conf.d` filenames deprecated; `uvx_args`/`pipx_args` rejected by `mise lock` & `--locked`. |
| **`jdx/mise-action`** | `v5.3.0` (SHA-pinned) | `v5.3.0` (`2026-11-21`) | Current. Auto-adds `--locked` for `.config/mise/mise.lock`; default `minimum_release_age: "24h"`. |
| **`uv`** | `0.13.9` | `0.13.10` (`2026-11-24`) | Active. Required `>= 0.12.10` for `mise.lock` v2+ `uv.lock` sidecars; executes PEP 723 scripts. |
| **`jdx/usage`** | Bundled in `mise` | `v7.4.1` (`2026-11-23`) | Active. KDL CLI/arg spec embedded via `usage = ...` and `#USAGE`. |
| **`shellcheck`** | `0.11.0` | `v0.11.0` (`2026-01-05`) | Current. Checks all `.sh`, `.bash`, and shell file tasks. |
| **`osv-scanner`** | `2.7.1` | `v2.7.1` (`2026-11-09`) | Current. Does not parse `mise.lock`; complement with `mise audit`. |
| **`asdf` *(alt)*** | — | `v0.20.2` (`2026-09-22`) | Rewritten in Go in `v0.16.0` (replaced `asdf local`/`global` with `asdf set`); still shim-only, no lockfile/tasks. |
| **`just` *(alt)*** | — | `1.59.0` (`2026-10-15`) | Active task runner; no tool pinning or lockfile. |
| **`go-task/task` *(alt)*** | — | `v3.54.0` (`2026-10-01`) | Active YAML task runner (`v3.55.0-nightly` `2026-11-24`); built-in `mvdan/sh` shell, no tool pinning. |
| **`pixi` *(alt)*** | — | `v0.84.2` (`2026-11-10`) | Active Rust/conda-forge+PyPI manager + lockfile + tasks + `exclude-newer`. |
| **`devenv` / `devbox` *(alts)*** | — | `v2.4.0` (`2026-09-24`) / `0.23.0` (`2026-11-23`) | Active Nix wrappers for hermetic system/C deps; heavy on macOS/Windows. |
| **`aqua` *(alt)*** | — | `v2.66.1` (`2026-11-05`) | Checksummed/SLSA-verified CLI installer (`v2.67.0-lock.0` `2026-11-11`); `mise` embeds `aqua`'s registry natively. |

### Common Production Setups & Trade-Off Patterns

| Approach / Pattern | Strengths (Strongest Case For It) | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **`mise` + `mise.lock` + `mise` tasks *(adopted)*** | Single Rust binary covers language runtimes, CLI tools (with `aqua`/SLSA/Cosign/checksum verification), `[env]`, multi-platform `mise.lock` v4 + `uv.lock`/`aube` sidecars, and `depends`/`:::` task orchestration; zero shim overhead on activated shells; native Renovate & `mise-action` support. | Does not manage OS/system C libraries (`libwebkit2gtk`, `libmagic`, Postgres); relies on host `/bin/bash` unless tasks specify another interpreter; `uvx_args`/`pipx_args` break lockfiles. | Polyglot repos and standardized templates needing one unified tool + task contract across macOS, Linux, Windows, CI, and agents. |
| **`asdf` (`v0.20.2`) + `just`/`Make`** | Go rewrite (`v0.16.0+`) removes Bash startup bottlenecks; mature 950+ plugin catalog; decouples tool selection from task syntax; shares `.tool-versions` convention. | Still routes every tool call through shims; shell-script plugins execute arbitrary code on install; no `mise.lock` checksums/provenance, no `[env]`, and no task runner. | Teams already standardized on `.tool-versions` and `just`/`Makefile` that need minimal migration. |
| **Nix (`devenv` `v2.4.0` / `Devbox` `0.23.0`)** | True hermetic reproducibility including C toolchains, system headers, glibc, and databases via Nix store hashes; eliminates "install apt/brew packages first" prerequisites. | Steep Nix expression learning curve; heavy disk/store GC overhead; no native Windows support outside WSL2; slower CI cold starts without binary caches. | Systems/C++ projects or teams with Nix expertise where system-library drift breaks builds. |
| **`Pixi` (`v0.84.2`)** | Combines conda-forge binary packages (Python, compilers, CUDA, C libs) with PyPI (`uv`-based), cross-platform `pixi.lock`, `[tasks]`, and `[workspace.exclude-newer]` cooldowns in one tool. | Conda-forge centric; lacks native backends for arbitrary GitHub-release Go/Rust security CLIs (`gitleaks`, `zizmor`, `actionlint`, `gh-aw`). | Data science, ML, and Python+C/C++ scientific stacks. |
| **`just` (`1.59.0`) / `Task` (`v3.54.0`) / `xtask`** | `just` offers ultra-clean recipe ergonomics and zero runtime-manager lock-in; `Task` embeds a cross-platform `mvdan/sh` shell avoiding macOS Bash 3.2 quirks; Cargo `xtask` gives compile-checked Rust automation. | Pure task runners do not install or lock tools—forcing imperative `cargo binstall` / `brew` / manual setup steps that drift across developer machines and CI. | Single-ecosystem Rust/Go repos (e.g., `oxc`, `biome`) where `rustup` + `pnpm` cover most tooling. |
| **Dev Containers (`containers.dev`)** | Full OS + Linux package parity (`apt` libs, Docker-in-Docker, Postgres) across macOS, Windows, and Linux; zero host pollution. | Requires Docker runtime; bind-mount I/O lag on macOS; does not provide a CLI task verb layer on its own (best paired with `mise` inside the container, as this repo does). | Onboarding contributors without native tool setup and isolating Linux-only builds (e.g., Tauri/WebKitGTK). |

### Open-Source Repository Benchmarks (Read Directly from Live Files on `2026-11-24`)

Seven actively maintained open-source repositories were inspected directly from their live repository configurations:

| Repository | Tooling & Task Setup | Lockfile & Config Pattern | Key Observations |
| :--- | :--- | :--- | :--- |
| **[`jdx/mise`](https://github.com/jdx/mise/blob/main/mise.toml)** | `mise.toml` (73 lines) + [`tasks.toml`](https://github.com/jdx/mise/blob/main/tasks.toml) (226 lines) + `xtasks/` | [`mise.lock`](https://github.com/jdx/mise/blob/main/mise.lock) (1,351 lines, `lockfile_version = 2`, 7 platforms incl. `-musl` & `-baseline`) | Sets `min_version = "2026.9.7"`, `lazy = true` on `cargo-deny`, per-tool `minimum_release_age = "0s"` for own release tools, and `task_config.includes = ["tasks.toml", "xtasks"]`. |
| **[`copier-org/copier`](https://github.com/copier-org/copier/blob/master/mise.toml)** | `mise.toml` (28 lines) delegating tests to `uv run --no-sync poe test` | [`mise.lock`](https://github.com/copier-org/copier/blob/master/mise.lock) (238 lines, `lockfile_version = 4`, `github-attestations`) | Sets `experimental = true`, `lockfile = true`, and `[deps.uv] auto = true` (`run = "uv sync --locked --all-groups"`), letting `mise` auto-sync `uv.lock` on env/task runs. |
| **[`tuist/tuist`](https://github.com/tuist/tuist/blob/main/mise.toml)** | `mise.toml` (147 lines), 26+ polyglot tools (Swift, Elixir, Erlang, Go, Node, K8s, `aube`) | [`mise.lock`](https://github.com/tuist/tuist/blob/main/mise.lock) (752 lines, 7 platforms, `aqua:` + `vfox:`) | Uses `[hooks] postinstall` and `[env] _.source` scripts for team-wide dev-instance setup. |
| **[`oxc-project/oxc`](https://github.com/oxc-project/oxc/blob/main/justfile)** | `justfile` (412 lines, `set shell := ["bash", "-cu"]`, `just ready` for full CI) | None for CLI tools (`just init` runs `cargo binstall ... -y`) | Clean verb aliases (`r := ready`, `f := fix`), but CLI tool installs are imperative and un-checksummed (only `cargo-shear@1.13.1` is version-pinned). |
| **[`biomejs/biome`](https://github.com/biomejs/biome/blob/main/justfile)** | `justfile` (385 lines) + Cargo `xtask_codegen` | None for CLI tools (`just install-tools` runs `cargo binstall`) | Mixes pinned (`cargo-insta@1.48.0`, `wasm-bindgen-cli --version 0.2.117`) and unpinned (`wasm-opt`, `cargo-deny`) imperative installs without lockfile checksums. |
| **[`prefix-dev/pixi`](https://github.com/prefix-dev/pixi/blob/main/pixi.toml)** | `pixi.toml` (701 lines), `requires-pixi = ">=0.84.0"`, 5 platforms | `pixi.lock` | Uses `[workspace.exclude-newer] cutoff = "7d"` supply-chain cooldown and per-target compiler variants alongside conda/PyPI tasks. |
| **[`astral-sh/uv`](https://github.com/astral-sh/uv/blob/main/CONTRIBUTING.md)** | No unified task runner (`CONTRIBUTING.md`, 389 lines) | `Cargo.lock` only | Documents manual OS package setup (`apt`/`dnf`/`winget`) and raw `cargo nextest` flags per contributor OS. |

### Failure Modes, Incidents & Empirical Evidence

- **Wave of 2026 `jdx/mise` untrusted-config & provenance advisories (`Jun`–`Oct 2026`):** Eleven advisories published on [`jdx/mise/security/advisories`](https://github.com/jdx/mise/security/advisories) demonstrate how project configs and task runners act as execution boundaries:
  - [`GHSA-29hf-rm4x-xxph`](https://github.com/jdx/mise/security/advisories/GHSA-29hf-rm4x-xxph) (`CVE-2026-55448`, `2026-06-12`, patched `2026.6.4`): untrusted project config executed local `github.credential_command`.
  - [`GHSA-77g9-363w-rccq`](https://github.com/jdx/mise/security/advisories/GHSA-77g9-363w-rccq) (`CVE-2026-55441`, `2026-06-12`, patched `2026.6.4`): arbitrary command execution via task-include files in untrusted, config-less repositories.
  - [`GHSA-9mm4-fgvc-x7rp`](https://github.com/jdx/mise/security/advisories/GHSA-9mm4-fgvc-x7rp) (`CVE-2026-71477`, `2026-07-07`, patched `2026.7.1`): incorrect file ownership when `mise` was installed as root via `install.sh`.
  - [`GHSA-g74g-rg72-j2p3`](https://github.com/jdx/mise/security/advisories/GHSA-g74g-rg72-j2p3) (`2026-07-26`, patched `2026.7.14`, linked to `CVE-2026-54557`, `CVE-2026-35533`, `CVE-2026-103929`, `CVE-2026-55448`): untrusted local `.mise.toml` `[settings]` overrode `default_inline`/`default_file` `shell_args` for arbitrary command execution.
  - [`GHSA-w8pw-h853-frw2`](https://github.com/jdx/mise/security/advisories/GHSA-w8pw-h853-frw2) (`2026-08-20`, patched `2026.8.9`): GitLab/Forgejo tokens attached to release-asset URLs on untrusted hosts.
  - [`GHSA-6986-cq7v-7cj9`](https://github.com/jdx/mise/security/advisories/GHSA-6986-cq7v-7cj9) (`2026-09-14`, patched `v2026.9.7`): implicit project trust allowed RCE via local `history.describe_command`.
  - [`GHSA-333c-h2jr-xv83`](https://github.com/jdx/mise/security/advisories/GHSA-333c-h2jr-xv83) (`2026-09-30`, patched `2026.9.18`): `GITHUB_TOKEN` exfiltration via project-controlled `github` `api_url`.
  - [`GHSA-wcqh-j26q-g44x`](https://github.com/jdx/mise/security/advisories/GHSA-wcqh-j26q-g44x) (`2026-10-02`, patched `2026.10.0`): trust bypass in `.tool-versions` inline tool options leaking `GITHUB_TOKEN`.
  - [`GHSA-r9rm-ppfv-c993`](https://github.com/jdx/mise/security/advisories/GHSA-r9rm-ppfv-c993) (`2026-10-02`, patched `2026.10.0`): unanchored substring match in GitHub-attestations signer-workflow check allowing identity spoofing.
  - [`GHSA-fh4m-2w73-96r9`](https://github.com/jdx/mise/security/advisories/GHSA-fh4m-2w73-96r9) (`2026-10-17`, patched `2026.10.0`): keyless cosign verification accepted bundles signed by any Fulcio identity (`aqua` and `vfox`).
  - [`GHSA-43hx-4j66-v486`](https://github.com/jdx/mise/security/advisories/GHSA-43hx-4j66-v486) (`2026-10-29`, patched `2026.10.14`): untrusted project config could prepend a repo directory to `PATH` via trust-exempt `path:` tool version.
  *Implication:* Enforcing `min_version = "2026.11.0"` sits above every patched version above, while `CODEOWNERS` + agent write guards prevent silent edits to `mise.toml`, `.config/mise/conf.d/**`, and `.mise/tasks/**`.
- **`uvx_args` breaks `mise.lock` v4 locked installs (observed live on `2026-11-24`):** Running `mise lock --check` in this repository failed with 3 errors because `pipx:validate-pyproject@0.27`, `pipx:reuse@6.3.0`, and `pipx:copier@9.19.1` set `uvx_args`, which `mise`'s `pypi` backend rejects in dependency-graph locking ([`docs/dev-tools/backends/pypi.md`](https://github.com/jdx/mise/blob/main/docs/dev-tools/backends/pypi.md)). On any CI cache miss, `jdx/mise-action`'s automatic `--locked` flag hits the same rejection.
- **Restored CI cache trust gap:** [`mise.lock` documentation](https://github.com/jdx/mise/blob/main/docs/dev-tools/mise-lock.md) explicitly warns that `mise.lock` verifies *downloads*, not extracted tool directories restored from a cache. Without 3-tier cache isolation (`write` on `main`, `read` on PRs, `none` on release/publish), a poisoned cache bypasses lockfile checksums.
- **macOS `/bin/bash` `3.2.57` and `env -S` constraints:** Local `/bin/bash --version` reports `GNU bash, version 3.2.57(1)-release` (`2007`); `mapfile`, `declare -A`, and unguarded `"${arr[@]}"` under `set -u` fail on stock macOS. Meanwhile, PEP 723 shebangs (`#!/usr/bin/env -S uv run --script --quiet`) require GNU Coreutils `>= 8.30` (`2018-07-01`) or BSD/macOS `env -S` and fail on bare BusyBox/Alpine containers lacking GNU `coreutils`.

### What Changed in the Last 12 Months (`Nov 2025 – Nov 2026`)

1. **`mise` security hardening & `mise audit` (`Jun`–`Nov 2026`):** Eleven advisories patched through `2026.10.14`, tightened `[settings]`/`path:`/`.tool-versions` trust boundaries, `MISE_SAFE=1` safe mode, 24h default `minimum_release_age`, and OSV.dev-backed `mise audit`.
2. **`mise.lock` format `v4` & `mise lock --check` (`2026`):** Transitive `uv.lock`/`aube-lock.yaml` sidecars (v2), `packslip` `repository_ids` (v3), `npm` `provenance` (v4), per-root `[tool_config] locked = true`, and offline `mise lock --check`.
3. **Canonical `pypi:` backend & lockable `with` option (`2026`):** `mise` renamed `pipx:` to `pypi:` (keeping `pipx:` as a compatibility alias) and required `with`/`expose` instead of `uvx_args`/`pipx_args` for locked dependency graphs.
4. **`jdx/mise-action` `v5.3.0` (`2026-11-21`) & Renovate `mise` lockfile support:** `mise-action` now auto-adds `--locked` when `.config/mise/mise.lock` exists, defaults `minimum_release_age` to `24h`, and exports `mise_env`; Renovate natively updates `.config/mise/conf.d/*.toml`, `mise.lock`, and dependency sidecars under `MISE_SAFE=1`.
5. **Alternatives matured (`2026`):** `asdf` stabilized its Go rewrite through `v0.20.2` (`2026-09-22`); `Pixi` reached `v0.84.2` (`2026-11-10`) with `[workspace.exclude-newer]`; `jdx/hk` reached `v2.14.0` (`2026-11-23`).

### Verified Primary Sources & General References

| Source / Spec | Type | Version / Date | Accessed | URL | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`jdx/mise` Releases** | Release Feed | `v2026.11.14` (`2026-11-24`) | `2026-11-24` | <https://github.com/jdx/mise/releases.atom> | Latest `mise` CalVer release and `cache.sandbox` note. |
| **`mise` Configuration Docs** | Official Docs | `main` | `2026-11-24` | <https://github.com/jdx/mise/blob/main/docs/configuration.md> | Config precedence, `conf.d/*.toml` alphabetical load, dot-name deprecation. |
| **`mise` Lockfile Guide** | Official Docs | `main` | `2026-11-24` | <https://github.com/jdx/mise/blob/main/docs/dev-tools/mise-lock.md> | `mise.lock`, `lockfile_platforms`, `mise lock --check`, `[tool_config] locked`, cache trust warning. |
| **`mise.lock` Format Reference** | Official Spec | `main` (v0–v4) | `2026-11-24` | <https://github.com/jdx/mise/blob/main/docs/dev-tools/mise-lock-reference.md> | Format versions `0`–`4`, sidecars (`.mise/locks/`), `npm` provenance, platform keys. |
| **`mise` `pypi` Backend Docs** | Official Docs | `main` | `2026-11-24` | <https://github.com/jdx/mise/blob/main/docs/dev-tools/backends/pypi.md> | `pypi:` canonical vs `pipx:` alias; `uvx_args`/`pipx_args` rejected by lockfile; `with`/`expose`. |
| **`mise` File & TOML Tasks Docs** | Official Docs | `main` | `2026-11-24` | <https://github.com/jdx/mise/blob/main/docs/tasks/file-tasks.md> | Executable bit, `#MISE`/`#USAGE`, Windows support, `toml-tasks.md`, `running-tasks.md` (`:::`). |
| **`mise` Security & `audit` Docs** | Official Docs | `main` | `2026-11-24` | <https://github.com/jdx/mise/blob/main/docs/security.md> | Trust exemptions, `MISE_SAFE=1`, `minimum_release_age` 24h default, `cli/audit.md` OSV.dev checks. |
| **`jdx/mise` Security Advisories** | Advisories | `Jun`–`Oct 2026` | `2026-11-24` | <https://github.com/jdx/mise/security/advisories> | 11 2026 GHSAs (`GHSA-29hf-rm4x-xxph` through `GHSA-43hx-4j66-v486`) and patched versions. |
| **`jdx/mise-action` (`v5.3.0`)** | Official Action | `v5.3.0` (`2026-11-21`) | `2026-11-24` | <https://github.com/jdx/mise-action/blob/main/action.yml> | `minimum_release_age`, `cache_save_post`, `src/index.ts` `--locked` detection, `src/config-hash.ts`. |
| **`jdx/usage` & `jdx/hk`** | Specs / Releases | `v7.4.1` / `v2.14.0` (`2026-11-23`) | `2026-11-24` | <https://github.com/jdx/usage/blob/main/docs/spec/index.md> | KDL `usage` spec (`#USAGE`); `hk` (`https://github.com/jdx/hk/releases`) git-hook manager. |
| **Renovate `mise` Manager** | Official Docs & Source | `main` | `2026-11-24` | <https://github.com/renovatebot/renovate/blob/main/lib/modules/manager/mise/readme.md> | `config-files.ts` `conf.d/*.toml`, `index.ts` backends, sidecars, `MISE_SAFE=1`, `allowedUnsafeExecutions`. |
| **PEP 723 & `uv` Scripts Guide** | Standard / Docs | `Final` (`2024-01-08`) / `uv 0.13.10` (`2026-11-24`) | `2026-11-24` | <https://github.com/python/peps/blob/main/peps/pep-0723.rst> | `# /// script` spec and `astral-sh/uv/blob/main/docs/guides/scripts.md` `--script` behavior. |
| **GNU Coreutils `NEWS` (`env -S`)** | Upstream Source | `8.30` (`2018-07-01`) | `2026-11-24` | <https://github.com/coreutils/coreutils/blob/master/NEWS> | `env -S/--split-string` introduction for multi-arg shebangs. |
| **macOS `/bin/bash` & `ShellCheck`** | Local Binary / Releases | `3.2.57` (`2007`) / `v0.11.0` (`2026-01-05`) | `2026-11-24` | <https://github.com/koalaman/shellcheck/releases.atom> | macOS `/bin/bash --version` `3.2.57(1)-release` and ShellCheck `v0.11.0`. |
| **OSV-Scanner Supported Lockfiles** | Official Docs | `v2.7.1` (`2026-11-09`) | `2026-11-24` | <https://github.com/google/osv-scanner/blob/main/docs/supported_languages_and_lockfiles.md> | Confirms `uv.lock`/`Cargo.lock`/`pnpm-lock.yaml` support and absence of `mise.lock`. |
| **Dev Container Specification** | Official Spec | `main` | `2026-11-24` | <https://github.com/devcontainers/spec/blob/main/docs/specs/devcontainer-reference.md> | `.devcontainer/devcontainer.json` spec and container metadata model. |
| **Alternatives (`asdf`, `just`, `Task`, `Pixi`, `devenv`, `Devbox`, `aqua`)** | Releases & Docs | `2026` releases | `2026-11-24` | <https://github.com/asdf-vm/asdf/blob/master/docs/guide/upgrading-to-v0-16.md> | `asdf` `v0.16` Go rewrite & `v0.20.2`; `just` `1.59.0`; `task` `v3.54.0`; `pixi` `v0.84.2`; `devenv` `v2.4.0`; `devbox` `0.23.0`; `aqua` `v2.66.1`. |
| **OSS Benchmarks (7 Live Repos)** | Repo Files | `main` / `master` | `2026-11-24` | <https://github.com/copier-org/copier/blob/master/mise.toml> | Live configs read in `jdx/mise`, `copier-org/copier`, `tuist/tuist`, `oxc-project/oxc`, `biomejs/biome`, `prefix-dev/pixi`, `astral-sh/uv`. |

### Unverified Leads

- **Exact GNU Bash `4.0` and `4.4` `NEWS` text for `mapfile`, `declare -A`, and empty-array `set -u`:** `tiswww.case.edu` was blocked by sandbox network policy and `https://github.com/bminor/bash/blob/master/NEWS` did not return parseable inline `rawLines` from GitHub's HTML payload. Only the locally verified macOS `/bin/bash` `3.2.57(1)-release` behavior is cited above.
- **Empirical millisecond latency benchmarks (`mise` PATH activation vs. Go-rewritten `asdf` `v0.16+` shims):** No primary benchmark dataset comparing post-0.16 Go `asdf` shims against `mise` PATH hooks was opened; only the architectural distinction (PATH mutation vs. per-invocation shim) is cited from `mise`'s `comparison-to-asdf.md`.
- **Exact `mise` release tag introducing `mise audit`, `mise lock --check`, and `lockfile_version` `2`–`4`:** `https://github.com/jdx/mise/blob/main/CHANGELOG.md` exceeded GitHub's inline `rawLines` JSON limit (`0` lines parsed). All feature semantics were verified directly against `mise` `2026.11.14` CLI output and live `docs/` files on `main`.

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts

- **Templates & Generator Sources:** `copier.yml`, `extensions/blocks.py`, `includes/ci.jinja`, `template/mise.toml.jinja`, `template/.env.example.jinja`, `template/.config/agents.toml.jinja`, `template/.config/mise/conf.d/*.jinja` (`core.toml.jinja` + 14 block pins), `template/.github/actions/setup/action.yml.jinja`, `template/.github/workflows/{ci,weekly,maintenance,renovate}.yml.jinja`, `template/.mise/tasks/**` (all core, repo, agents, docs, node, python, desktop, release, example, template tasks).
- **Blocks & Self-Hosting:** `blocks/*/block.toml`, `blocks/*/tools.toml.jinja`, `blocks/*/mise.toml.jinja`, `blocks/*/env.toml.jinja`, `blocks/*/env.example.jinja` (all 15 blocks), `src/template_tools/selfhost.py`.
- **Root Copy & Tests:** `mise.toml`, `.config/mise/conf.d/{core,python,docs,generator}.toml`, `.config/mise/mise.lock`, `.config/mise/locks/**`, `.github/renovate.json5`, `docs/reference/verbs.md`, `tests/unit/test_blocks.py`, `tests/integration/test_{render_structure,github_files,docs_site}.py`, `tests/renders/{conftest,test_render_verbs,test_template_lifecycle}.py`.

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Root `mise.toml` & `conf.d/` split** | Shared settings, `[env]`, and root verb dispatch in `mise.toml`; per-concern tool pins in `.config/mise/conf.d/*.toml`; generator-only tasks in a separate fragment (`generator.toml`). | `template/mise.toml.jinja:6-77` sets `min_version = "2026.11.0"`, `lockfile_platforms`, `.env` loading, 13 `ROOT_VERBS` fan-outs (`extensions/blocks.py:153-170`), `check`, `check:fast`, `gen`, and includes each `blocks/<b>/mise.toml.jinja`; `.config/mise/conf.d/<block>.toml` holds per-block pins; root `.config/mise/conf.d/generator.toml:1-68` adds generator tasks (`self`, `snapshots`, `test-renders`, `test-matrix`, `template:adopt`). | **None** | Keeps root `mise.toml` identical to a Python render (`selfhost.py:209-211` overlays only `--config .pre-commit-config.yaml`) while isolating generator-only tasks cleanly. |
| **Multi-platform `mise.lock` & `uvx_args` compatibility** | Commit `mise.lock` (`lockfile_version = 4`) + `.mise/locks/` sidecars; avoid `uvx_args`/`pipx_args` so `mise lock --check` and `mise install --locked` work on PyPI tools. | `copier.yml:79-84` generates `.config/mise/mise.lock` on copy for 4 platforms (`template/mise.toml.jinja:14`), and `.config/mise/locks/` holds 6 `uv.lock` sidecars. However, `blocks/core/tools.toml.jinja:26,29` (`reuse`, `copier`) and `blocks/python/tools.toml.jinja:9` (`validate-pyproject`) still use `uvx_args = "--with ..."`, causing local `mise lock --check` to **fail with 3 errors** (`2026-11-24`). | **Major (`G1`)** | Switching `uvx_args` to `with = [...]` fixes `mise lock --check` and CI `--locked` installs and locks transitive deps in `.mise/locks/`, at the cost of updating 3 lines and regenerating `mise.lock`/sidecars + snapshots. |
| **Lockfile drift & locked installs (`lint` & `setup`)** | Verify lockfile currency offline in `lint` (`mise lock --check`) and use `--locked` in `setup` when a lockfile exists so local setups match CI's `jdx/mise-action` `--locked`. | `template/.mise/tasks/core/lint.jinja:44-46` checks `actions.lock` via `gh-actions-lock` but never runs `mise lock --check`. `blocks/core/mise.toml.jinja:9` runs `mise install --quiet` without `--locked`, whereas `template/.github/actions/setup/action.yml.jinja:58-65` uses `jdx/mise-action` (`v5.3.0`), which auto-adds `--locked` when `.config/mise/mise.lock` exists. | **Minor–Major (`G2`, `G3`)** | Adding conditional `mise lock --check` and `--locked` enforces local/CI parity without breaking `TEMPLATE_OFFLINE=1` renders (which omit `mise.lock`); `[tool_config] locked = true` is a stricter alternative (Open Question 1). |
| **Tool vulnerability auditing (`mise audit`)** | Pair ecosystem lockfile scanning (`osv-scanner`) with `mise audit` because `osv-scanner` does not parse `mise.lock`. | `template/.mise/tasks/core/security.jinja:39-45` runs `osv-scanner` and `trivy` when `SECURITY_OFFLINE != 1`, and `renovate.yml` enables `osvVulnerabilityAlerts`, but `core:security` never runs `mise audit`. | **Minor (`G4`)** | Adding `mise audit` under `SECURITY_OFFLINE != 1` catches vulnerable `mise`-managed tools (like `node`, `python`, `github:`/`aqua:`/`npm:`/`pypi:` tools) locally and in CI with minimal runtime cost. |
| **Canonical `pypi:` vs `pipx:` alias** | `mise` lists `pypi` as the canonical backend; `pipx:` remains a supported compatibility alias, but `pipx:foo` and `pypi:foo` create separate install/sidecar paths. | `blocks/core/tools.toml.jinja:9,26-29`, `blocks/python/tools.toml.jinja:9-13`, `blocks/docs/tools.toml.jinja:12`, and `blocks/python-ext/tools.toml.jinja:11` all use `"pipx:*"`. | **Minor (`G6`)** | Keeping `pipx:` avoids churning existing `.config/mise/conf.d/*.toml` (`_skip_if_exists`) and sidecars; switching to `pypi:` aligns new renders with upstream terminology (Open Question 2). |
| **Universal verb contract & cross-OS execution** | Standardized verbs (`ROOT_VERBS`), tested in `test_render_structure.py` and `test_github_files.py`, with Windows Bash support and bash 3.2 + PEP 723 task hygiene. | `extensions/blocks.py:153-170` defines 13 root verbs (`setup`..`compat`); `tests/integration/test_render_structure.py:63-71,179-197` enforces executable bits and verb coverage; `tests/integration/test_github_files.py:81-92` verifies every CI `mise run` target exists; `setup/action.yml.jinja:32-35` sets `MISE_WINDOWS_DEFAULT_INLINE_SHELL_ARGS=bash -c`; `_lib.sh.jinja:23-36` is Bash 3.2 safe; all 13 Python file tasks use `#!/usr/bin/env -S uv run --script --quiet` with `dependencies = []` (stdlib only). | **None** | Zero external PyPI deps in PEP 723 tasks keep `mise run gen` fast and offline-safe; assumes `env -S` (`coreutils >= 8.30` / macOS). |
| **Tool-swap escape hatches & `weekly.yml` swap matrix** | Every pre-1.0 tool swap declared in `block.toml` (`swap`) should work through its verb and be exercised in `weekly.yml`. | `blocks/core/block.toml` swaps (`CORE_HOOKS=pre-commit`, `CORE_MARKDOWN=mdformat`) and `blocks/python/block.toml` (`PYTHON_TYPES=mypy`) are documented in `.env.example.jinja` and tested in `template/.github/workflows/weekly.yml.jinja:33-47`. However, `blocks/node/block.toml:24` declares `swap = { oxfmt = "prettier" }`, `blocks/node/env.toml.jinja:5` notes `# NODE_FORMAT = "prettier"`, and `node/format.jinja:31-32` runs `pnpm exec prettier`, which **is missing from `blocks/node/env.example.jinja` (does not exist), missing from `weekly.yml.jinja`, and fails unless the user manually adds `prettier` to `package.json`**. | **Minor (`G5`)** | Completing `NODE_FORMAT` in `weekly.yml.jinja` and `blocks/node/env.example.jinja` (plus optional `pnpm dlx` fallback) ensures the declared swap doesn't silently bit-rot. |
| **`CHANGED_ONLY=1` & `check:fast` accuracy** | `CHANGED_ONLY=1` limits per-file checks while whole-program tools remain full-repo, and docs/help text accurately state the scope. | `template/.mise/tasks/core/_lib.sh.jinja:82-99` implements `CHANGED_ONLY=1` cleanly for `core:format`, `core:lint`, `python:format`, `python:lint`, `node:format`, `node:lint`. `template/mise.toml.jinja:55` (`check:fast`) and `template/.env.example.jinja:15` say `CHANGED_ONLY=1` limits "format, lint and types" to changed files, even though `python:types` (`ty` / `mypy`), `rust:lint`, `rust:types`, `web:types` check the whole project. | **Minor (`G8`)** | Whole-project type-checking is semantically right (a changed type affects downstream callers); fixing the description avoids misleading contributors. |
| **Maintenance comments (`copier.yml`, `weekly.yml`)** | Comments match actual automation (`renovate.yml` owns mise bumps). | `copier.yml:19` and `template/.github/workflows/weekly.yml.jinja:8` still refer to weekly `mise upgrade --bump` / `maintenance.yml`, even though `template/.github/workflows/renovate.yml.jinja` + `.github/renovate.json5` replaced it. | **Minor (`G7`)** | Stale comments confuse maintainers inspecting `copier.yml` and `weekly.yml`. |

### Ideal vs. As-Built Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

- **Centralize `.config/mise/` configuration under one lockfile root:** Hyphenated `.config/mise/conf.d/*.toml` fragments load before `.config/mise/config.toml` and resolve into a single multi-platform `.config/mise/mise.lock` v4 + `.config/mise/locks/` sidecar tree, avoiding root dotfile sprawl and deprecated dotted filenames ([`mise` Configuration Docs](https://github.com/jdx/mise/blob/main/docs/configuration.md), [`mise.lock` Format Reference](https://github.com/jdx/mise/blob/main/docs/dev-tools/mise-lock-reference.md)).
- **Use lockable `pypi:` pins without `uvx_args` or `pipx_args`:** Preferring canonical `pypi:` entries with `with = [...]` rather than `pipx:` aliases or un-lockable `uvx_args` lets `mise lock` resolve full wheel-only transitive `uv.lock` sidecars and keeps `mise lock --check` and `--locked` installs working ([`mise` `pypi` Backend Docs](https://github.com/jdx/mise/blob/main/docs/dev-tools/backends/pypi.md), [`mise` Lockfile Guide](https://github.com/jdx/mise/blob/main/docs/dev-tools/mise-lock.md)).
- **Enforce local-CI `--locked` parity and isolated caches:** `core:setup` uses `--locked` when a lockfile exists to match [`jdx/mise-action`](https://github.com/jdx/mise-action/blob/main/action.yml) auto-`--locked` detection in CI, `core:lint` runs offline `mise lock --check`, and CI separates `write` (`main`), `read` (PRs), and `none` (releases) caches because `mise.lock` verifies downloads rather than restored directories ([`mise` Lockfile Guide](https://github.com/jdx/mise/blob/main/docs/dev-tools/mise-lock.md)).
- **Pair ecosystem lockfile scans with `mise audit` and automated bumps:** Because [`osv-scanner`](https://github.com/google/osv-scanner/blob/main/docs/supported_languages_and_lockfiles.md) does not parse `mise.lock`, online `core:security` invokes [`mise audit`](https://github.com/jdx/mise/blob/main/docs/security.md), complemented by Renovate's `mise` manager running under `MISE_SAFE=1` and protected `.config/mise/**` paths ([Renovate `mise` Manager](https://github.com/renovatebot/renovate/blob/main/lib/modules/manager/mise/readme.md)).
- **Standardize a cross-block verb contract with honest scoping and tested swaps:** Thirteen root verbs (`setup` through `compat`) plus `check`, `check:fast`, and `gen` give humans, CI, and coding agents one entry point; `CHANGED_ONLY=1` scopes per-file linters/formatters while keeping whole-project type-checking accurate, and every `[[swap]]` fallback runs weekly through its real verb ([TOML Tasks Docs](https://github.com/jdx/mise/blob/main/docs/tasks/toml-tasks.md), [Running Tasks](https://github.com/jdx/mise/blob/main/docs/tasks/running-tasks.md)).
- **Keep tasks portable across macOS, Linux, and Windows:** File tasks isolate shell scripts in bash `3.2.57`-compatible syntax (`_lib.sh`, no `mapfile`, safe `"${arr[@]+\"${arr[@]}\"}"` expansion), complex scripts use stdlib-only [PEP 723](https://github.com/python/peps/blob/main/peps/pep-0723.rst) shebangs via [`uv --script`](https://github.com/astral-sh/uv/blob/main/docs/guides/scripts.md), and Windows CI sets `MISE_WINDOWS_DEFAULT_INLINE_SHELL_ARGS=bash -c` ([File Tasks Docs](https://github.com/jdx/mise/blob/main/docs/tasks/file-tasks.md), [GNU Coreutils `env -S`](https://github.com/coreutils/coreutils/blob/master/NEWS)).

#### 2. Directory & File Structure: As-Built (Current) vs. Ideal

Conditional paths render by `size` / `enabled_blocks` (`docs`, `python-ext`, `node`, `rust`, `web`, `agent_workflows`) and `dependency_updater` (`renovate` | `dependabot` | `none`):

```text
# As-Built Current Repo (verified 2026-11-27, post-T01..T16)
.
├── copier.yml                                     # _migrations + post-copy mise lock; Renovate ref [implemented - G7]
├── blocks/<block>/
│   ├── block.toml                                 # verbs, [[swap]] (CORE_HOOKS, CORE_MARKDOWN, PYTHON_TYPES, NODE_FORMAT)
│   ├── tools.toml.jinja                           # pypi:* + with=[...] pins; uv 0.13.10 + gh-aw 1.3.1 [implemented - G1, G6; changed by T12]
│   ├── mise.toml.jinja                            # core:setup --locked; hooks:run CORE_HOOKS_ALL [implemented - G3; changed by T15]
│   ├── env.toml.jinja                             # commented swap env hints
│   └── env.example.jinja                          # incl. blocks/node/env.example.jinja [implemented - G5]
├── template/.config/
│   ├── .pre-commit-config.yaml.jinja              # moved from root [changed by T01/T08]; stale check:fast comment [blocked / pending - G8]
│   ├── agents.toml.jinja                          # [protected] ".config/mise/**" [changed by T06/T08]
│   └── mise/                                      # consolidated from mise.toml + .mise/tasks [changed by T01]
│       ├── config.toml.jinja                      # min_version 2026.11.0, redactions, 4 platforms, check:fast [implemented - G8]
│       ├── conf.d/core.toml.jinja + <opt-block>.toml.jinja
│       └── tasks/
│           ├── core/{_lib.sh,format,lint,security,test-int}.jinja   # mise lock --check [G2]; mise audit [G4]
│           └── {% if 'node' in enabled_blocks %}node{% endif %}/format.jinja   # Prettier dlx fallback [implemented - G5]
├── .config/mise/                                  # self-hosted python render + generator overlay
│   ├── config.toml                                # matches rendered template/.config/mise/config.toml.jinja [aligned]
│   ├── conf.d/{core,docs,python,generator}.toml   # pypi:* pins + generator-only verbs (`self`, `snapshots`, `test-renders`)
│   ├── mise.lock + locks/pypi-*/                  # lockfile_version = 4; 9 pypi-* sidecars, zero pipx-* [implemented - G1, G6]
│   └── tasks/                                     # executable bash 3.2 & PEP 723 scripts [aligned]
├── .github/
│   ├── actions/setup/action.yml                   # mise-action v5.3.0, 3-tier cache, Windows bash env [changed by T09]
│   ├── workflows/{weekly,dependencies}.yml        # dependencies.yml [changed by T14]; dynamic [[swap]] + CORE_HOOKS_ALL=1 [changed by T15]
│   └── renovate.json5                             # mise + github-actions + 7d/14d cooldowns [changed by T14]
├── .agents/skills/run-checks/SKILL.md             # stale check:fast types wording [blocked / pending - G8]
├── docs/
│   ├── reference/verbs.md                         # stale check:fast types wording [blocked / pending - G8]
│   └── concepts/tooling/mise-and-standard-verbs.md # 4 minor cross-task drifts from T14/T15/T06
└── tests/{integration/test_render_structure.py,renders/test_render_verbs.py}
```

```text
# Ideal Target Setup
.
├── template/.config/mise/                         # single config + lock + task root [aligned]
│   ├── config.toml.jinja                          # conditional --locked parity; optional [tool_config] rejected [intentional divergence - Q1]
│   └── tasks/core/{lint,security}.jinja           # offline mise lock --check [aligned]; unfixed-CVE audit policy resolved [blocked / pending - G4]
├── blocks/*/tools.toml.jinja                      # canonical pypi:* + with=[...] everywhere [aligned]
├── template/.config/.pre-commit-config.yaml.jinja # check:fast wording matches whole-project types [blocked / pending - G8]
├── .agents/skills/run-checks/SKILL.md + docs/reference/verbs.md   # check:fast wording aligned [blocked / pending - G8]
└── docs/concepts/tooling/mise-and-standard-verbs.md # updated for dependencies.yml, 7d/14d cooldowns, .config/mise/**, CORE_HOOKS_ALL=1
```

#### 3. Architecture & Execution Flows: As-Built (Current) vs. Ideal

**As-Built (Matches Ideal) — Config, Lockfile, and Verb Fan-Out:**

```mermaid
flowchart LR
    confd["Block conf.d TOML Pins"] --> cfg["config.toml Verb Registry"]
    tasks["Executable Tasks in .config/mise/tasks"] --> cfg
    lock["mise.lock and pypi Sidecars"] --> setup["core:setup Locked and mise-action"]
    cfg --> verbs["Root Verbs and check:fast"]
    setup --> verbs
    verbs --> local["Local Shell and Hooks"]
    verbs --> ci["CI Jobs and Weekly Swaps"]
    verbs --> agents["Coding Agents"]
```

**Tool Audit and Lock Enforcement — As-Built vs. Ideal Delta:**

```mermaid
flowchart LR
    pins["conf.d Tool Pins"] --> lint["core:lint Offline mise lock --check"]
    pins --> audit["core:security Online mise audit"]
    audit --> cve["Blocked by Unfixed gitleaks CVE-2026-124039"]
    pins --> dep["dependencies.yml Renovate or Dependabot"]
    dep --> lockfile["Refreshed mise.lock and Sidecars"]
```

**What changed from the pre-task baseline:**

- `.config/mise/` consolidated `mise.toml` and `.mise/tasks/` (`T01`), `.config/.pre-commit-config.yaml` moved under `.config/` (`T01`/`T08`), and `.config/agents.toml` widened agent write protection to `.config/mise/**` (`T06`/`T08`).
- Stage C (`G1`–`G8`) eliminated `uvx_args`, renamed `pipx:*` to `pypi:*` across all tool fragments and `.config/mise/locks/`, added conditional `--locked` to `core:setup`, wired `mise lock --check` into `core:lint`, added `mise audit` to `core:security`, completed `NODE_FORMAT=prettier` swap wiring, and refreshed `mise.lock`.
- Parallel workflow work bumped `uv` `0.13.9` -> `0.13.10` and `gh-aw` `1.2.2` -> `1.3.1` (`T12`), replaced `maintenance.yml`/`renovate.yml` with `dependencies.yml` (`T14`), and converted `weekly.yml` swaps to `block.toml` `[[swap]]` loops with `CORE_HOOKS_ALL=1` (`T15`).

#### 4. Files, Ownership & Flow Support Matrix (Verified on Disk)

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Live Status vs. Ideal | Gap / Task Ref |
| :--- | :--- | :--- | :--- | :--- |
| `.config/mise/config.toml` | `Template-managed` (`template/.config/mise/config.toml.jinja`, `blocks/*/mise.toml.jinja`, `extensions/blocks.py`) | Root verb dispatch (`ROOT_VERBS`), `check`, `check:fast`, `gen`, `core:setup` (`--locked`), `hooks:run`; enforced by `mise run self --check`, `test_render_structure.py` | `Matches Ideal` | `G3`, `G8` |
| `.config/mise/conf.d/{core,python,docs}.toml` | `Seed-once` (`_skip_if_exists` in `copier.yml:20`; `blocks/*/tools.toml.jinja`) | Pinned toolchains (`pypi:*` + `with`), Renovate `mise` bumps; enforced by `mise lock --check` | `Matches Ideal` | `G1`, `G6`, `T12` |
| `.config/mise/conf.d/generator.toml` | `Generator-only` (project-owned fragment) | Generator verbs (`self`, `snapshots`, `render`, `defaults`, `matrix`, `test-renders`, `test-matrix`, `template:adopt`); enforced by `taplo`, `shellcheck` | `Matches Ideal` | `T07` |
| `.config/mise/mise.lock` & `.config/mise/locks/pypi-*/` | `Derived` (`copier.yml:81-86`, `mise lock`) | 4-platform download checksums, attestations, and 9 wheel-only `uv.lock` sidecars; enforced by `core:lint` `mise lock --check`, `test_lint_rejects_stale_mise_lock` | `Matches Ideal` | `G1`, `G2`, `G6` |
| `.config/mise/tasks/core/{lint,_lib.sh,format,test-int}` | `Template-managed` (`template/.config/mise/tasks/core/*.jinja`) | Offline `mise lock --check`, `CHANGED_ONLY=1` file filtering, Bash 3.2 portability; enforced by `shellcheck`, `TestShellPortability`, `test_render_verbs.py` | `Matches Ideal` | `G2`, `G8` |
| `.config/mise/tasks/core/security` | `Template-managed` (`template/.config/mise/tasks/core/security.jinja`) | Online `mise audit` paired with `gitleaks`, `osv-scanner`, `trivy`, `zizmor` | `Blocked / Pending` | `G4 / Q3=A` *(live `mise audit` exits `1` on unfixed `gitleaks 8.30.1` `CVE-2026-124039`)* |
| `template/.config/mise/tasks/{% if 'node' in enabled_blocks %}node{% endif %}/format.jinja` & `blocks/node/env.example.jinja` | `Template-managed` & `Block-fragment` | `NODE_FORMAT=oxfmt` / `prettier` (`pnpm dlx` fallback) in `node:format` and `weekly.yml` swaps; enforced by `TestShellPortability`, `test_render_structure.py` | `Matches Ideal` | `G5 / Q4=A` |
| `.github/actions/setup/action.yml` | `Template-managed` (`template/.github/actions/setup/action.yml.jinja`) | CI `jdx/mise-action` (`v5.3.0`) `--locked`, `24h` release age, 3-tier cache, Windows `bash -c`; enforced by `jactionlint`, `zizmor`, `test_github_files.py` | `Matches Ideal` | `G3`, `T09` |
| `.github/workflows/{weekly,dependencies}.yml` | `Template-managed` (`template/.github/workflows/*.jinja`) | Dynamic `[[swap]]` verification (`CORE_HOOKS_ALL=1`) and Renovate `mise` PRs; enforced by `jactionlint`, `test_github_files.py` | `Matches Ideal` | `G5`, `G7`, `T14`, `T15` |
| `.config/agents.toml` (`[protected]`) | `Template-managed` / `Project-owned` | Blocks coding-agent edits to `.config/mise/**` (`CODEOWNERS`, `guard.py`); enforced by `agents:gen --check` | `Matches Ideal` | `T06`, `T08` |
| `.env.example` | `Template-managed` + `selfhost.py` overlay | Documents `CHANGED_ONLY`, `SECURITY_OFFLINE`, and swap env keys; enforced by `self --check`, `test_render_structure.py` | `Matches Ideal` | `G4`, `G5`, `G8` |
| `.config/.pre-commit-config.yaml`, `.agents/skills/run-checks/SKILL.md`, `docs/reference/verbs.md` | `Template-managed` / `Project-owned` | Document `check:fast` / `CHANGED_ONLY=1` scope for contributors and agents | `Drift Detected` | `G8` *(3 sites still claim `types` scopes to changed files)* |
| `docs/concepts/tooling/mise-and-standard-verbs.md` | `Project-owned` | Conceptual architecture guide for `.config/mise/`, lockfiles, and verbs; enforced by `docs:prose`, `docs:links`, `core:lint` | `Drift Detected` | `T07`, `T14`, `T15` *(4 minor cross-task drifts)* |
| `tests/renders/test_render_verbs.py` | `Generator-only` | Regression suite verifying rendered verb behavior (`test_lint_rejects_stale_mise_lock`); enforced by `ruff`, `ty`, `test-renders` | `Matches Ideal` | `G2` |

#### 5. Adoption Summary & Remaining Delta for `markurtz/template`

All eight Stage B gaps (`G1`–`G8`) and approved decisions (`Q1=A`, `Q2=A`, `Q3=A`, `Q4=A`, `Q5=none`) landed across template sources, block manifests, rendered snapshots, and `.config/mise/mise.lock`. Intentionally preserved constraints: conditional `--locked` in `core:setup` rather than `[tool_config] locked = true` (`Q1=A`, leaving ad-hoc local `mise install` ergonomics intact while CI and `setup` enforce lockfiles), strict Bash `3.2.57` + stdlib-only PEP 723 task portability, `_skip_if_exists` on `.config/mise/conf.d/*.toml` so downstream Renovate upgrades survive `copier update`, and no `_migrations` entries (`Q5=none`, pre-1.0). Remaining deltas requiring follow-up sign-off: (1) live `mise audit` failure on unfixed `gitleaks 8.30.1` `CVE-2026-124039`, (2) three lingering `check:fast` wording spots missed by `G8`, and (3) four minor cross-task drifts in `docs/concepts/tooling/mise-and-standard-verbs.md` introduced by `T14`/`T15` after Stage D published.

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write the final `docs/concepts/` essay until the reconciliation decisions below are approved.

### Disposition per Gap

| Gap | Proposed Path Forward | Disposition | Rationale & Cost |
| :--- | :--- | :--- | :--- |
| **`G1`: `uvx_args` breaks `mise lock --check` & `--locked`** | Replace `uvx_args = "--with ..."` with `with = [...]` on `reuse`, `copier` (`blocks/core/tools.toml.jinja:26,29`), and `validate-pyproject` (`blocks/python/tools.toml.jinja:9`), then refresh `.config/mise/mise.lock` and `.config/mise/locks/`. | `Adopt (Change System)` | **Stage A source:** `mise` `pypi` docs (`uvx_args` unsupported by lockfiles) & live `mise lock --check` failure (`3` errors). **Change cost:** edits `2` source files + `blocks/` tests/lockfile + `tests/snapshots/**` (protected `.config/mise/conf.d/**` in self-host); downstream repos need manual edit or migration because `conf.d/*.toml` is in `_skip_if_exists`. **Cost to leave:** `mise lock --check` fails, `jdx/mise-action` `--locked` fails on cache miss, and 3 PyPI tools lack transitive `uv.lock` sidecars. |
| **`G2`: No lockfile check in `core:lint`** | Add `mise lock --check` (when `.config/mise/mise.lock` or `mise.lock` exists) to `template/.mise/tasks/core/lint.jinja` and add a render assertion in `tests/renders/test_render_verbs.py`. *(Depends on `G1`.)* | `Adopt (Change System)` | **Stage A source:** `mise` `mise-lock.md` (`mise lock --check` offline CI check). **Change cost:** edits `1` protected task (`core/lint.jinja`), `1` test file, plus `self` + `snapshots`. **Cost to leave:** editing `conf.d/*.toml` without running `mise lock` slips past `mise run check` until CI fails on cache miss. |
| **`G3`: Local `core:setup` omits `--locked`** | In `blocks/core/mise.toml.jinja:9`, pass `--locked` to `mise install --quiet` when `.config/mise/mise.lock` (or `mise.lock`) exists. *(Depends on `G1`.)* | `Adopt (Change System)` | **Stage A source:** `mise-lock.md` & `jdx/mise-action` (`--locked` parity). **Change cost:** edits `1` block file (`blocks/core/mise.toml.jinja`) + `self` (`mise.toml`, protected) + `snapshots`. **Cost to leave:** local `mise run setup` silently resolves un-locked tools or ignores checksum mismatches on missing tools, diverging from CI. |
| **`G4`: `core:security` omits `mise audit`** | Add `core_run "tools" mise audit` in the online branch (`SECURITY_OFFLINE != 1`) of `template/.mise/tasks/core/security.jinja`. | `Adopt (Change System)` | **Stage A source:** `osv-scanner` supported lockfiles (does not scan `mise.lock`) & `mise` `cli/audit.md`. **Change cost:** edits `1` protected task (`core/security.jinja`) + `self` + `snapshots`. **Cost to leave:** vulnerable `mise`-pinned tools (`uv`, `node`, `python`, `github:`/`aqua:`/`npm:`/`pypi:` tools) go unreported by `mise run security`. |
| **`G5`: Incomplete `NODE_FORMAT=prettier` swap** | Add `blocks/node/env.example.jinja` (`NODE_FORMAT=oxfmt`), add a `node`-conditional `NODE_FORMAT=prettier` row to `template/.github/workflows/weekly.yml.jinja`, and decide execution strategy in `node/format.jinja` (Open Question 4). | `Adopt (Change System)` | **Stage A source:** repo swap symmetry (`CORE_HOOKS`, `CORE_MARKDOWN`, `PYTHON_TYPES`). **Change cost:** adds `1` file (`blocks/node/env.example.jinja`), edits `1` protected workflow (`weekly.yml.jinja`), optional `1` protected task (`node/format.jinja`), plus `self` + `snapshots` (`polyglot`). **Cost to leave:** declared `swap = { oxfmt = "prettier" }` is untested in CI and undocumented in `.env.example`. |
| **`G6`: `"pipx:*"` vs canonical `"pypi:*"`** | Keep `"pipx:*"` (explicitly supported alias) **or** rename to `"pypi:*"` in `blocks/{core,python,docs,python-ext}/tools.toml.jinja` while updating `G1`. | `Keep (Document Rationale)` *(or Adopt per Open Question 2)* | **Stage A source:** `mise` `pypi.md` (`pipx:` remains valid; switching creates separate sidecars). **Change cost if kept:** zero. **Cost to leave:** cosmetic terminology drift only (`pipx:` vs `pypi:`), unless `G1` already regenerates lockfiles for new renders. |
| **`G7`: Stale `mise upgrade --bump` comments** | Update `copier.yml:19` and `template/.github/workflows/weekly.yml.jinja:8` to reference Renovate in `renovate.yml` instead of `maintenance.yml` / weekly `mise upgrade --bump`. | `Adopt (Change System)` | **Stage A source:** `template/.github/workflows/renovate.yml.jinja` & `docs/dev-tools/mise-lock.md`. **Change cost:** comment-only edits in `copier.yml` and `weekly.yml.jinja` + `self` + `snapshots`. **Cost to leave:** misleading comments for maintainers. |
| **`G8`: `check:fast` / `CHANGED_ONLY` wording** | Keep whole-project type-checking under `CHANGED_ONLY=1` (semantically required); clarify `template/mise.toml.jinja:55` and `template/.env.example.jinja:15` to state per-file formatters/linters are scoped while type-checkers run whole-project. | `Adopt (Change System)` | **Stage A source:** `python:types` / `web:types` whole-graph semantics. **Change cost:** 2 comment/description edits + `self` + `snapshots`. **Cost to leave:** contributors expect `CHANGED_ONLY=1` to skip unchanged files during `types`. |

### Planned Stage C System Changes *(Protected Paths Marked Explicitly)*

All paths marked **`[PROTECTED]`** below are listed in `AGENTS.md` under maintainer-only paths and require explicit approval in this Stage B sign-off *(note: parallel repo updates consolidated `template/mise.toml.jinja` and `template/.mise/tasks/` into `template/.config/mise/` and converted `weekly.yml.jinja` swaps to a `[[swap]]` loop before Stage C executed)*:

- [x] `blocks/core/tools.toml.jinja` *(propagates to `.config/mise/conf.d/core.toml` **`[PROTECTED]`**)*: replaced `uvx_args` with `with = ["charset-normalizer"]` and `with = ["copier-template-extensions==0.3.4"]` (`G1`) and renamed `pipx:*` to `pypi:*` (`G6` / `Q2=A`).
- [x] `blocks/python/tools.toml.jinja` *(propagates to `.config/mise/conf.d/python.toml` **`[PROTECTED]`**)*: replaced `uvx_args = "--with packaging"` with `with = ["packaging"]` (`G1`) and renamed `pipx:*` to `pypi:*` (`G6` / `Q2=A`).
- [x] `blocks/docs/tools.toml.jinja` & `blocks/python-ext/tools.toml.jinja`: renamed `pipx:` entries (`zensical`, `abi3audit`) to `pypi:` (`G6` / `Q2=A`), plus updated `template/REUSE.toml.jinja` comment.
- [x] `template/.config/mise/tasks/core/lint.jinja` *(propagates to `.config/mise/tasks/core/lint` **`[PROTECTED]`**)*: added offline `mise lock --check` when `.config/mise/mise.lock` or `mise.lock` exists (`G2`).
- [x] `blocks/core/mise.toml.jinja` & `template/.config/mise/config.toml.jinja` *(propagates to `.config/mise/conf.d/core.toml` and `.config/mise/config.toml` **`[PROTECTED]`**)*: passed `--locked` to `mise install --quiet` conditionally when `.config/mise/mise.lock` or `mise.lock` exists (`G3` / `Q1=A`), and clarified `check:fast` description (`G8`).
- [x] `template/.config/mise/tasks/core/security.jinja` *(propagates to `.config/mise/tasks/core/security` **`[PROTECTED]`**)*: added `core_run "tools" mise audit` in the online branch (`G4` / `Q3=A`).
- [x] `blocks/node/env.example.jinja` *(new)*, `template/.github/workflows/weekly.yml.jinja` *(propagates to `.github/workflows/weekly.yml` **`[PROTECTED]`**)*, and `template/.config/mise/tasks/{% if 'node' in enabled_blocks %}node{% endif %}/format.jinja` *(propagates to `node/format` **`[PROTECTED]`**)*: completed `NODE_FORMAT=prettier` swap with local-first Prettier fallback (`G5` / `Q4=A`) and fixed `weekly.yml` Renovate comment (`G7`).
- [x] `copier.yml` & `template/.env.example.jinja`: fixed stale comment in `copier.yml` (`G7`) and clarified `CHANGED_ONLY` & `SECURITY_OFFLINE` comments in `template/.env.example.jinja` (`G4`, `G8`).
- [x] `tests/renders/test_render_verbs.py`: added `TestCoreVerbs.test_lint_rejects_stale_mise_lock` (`Q5=none`, no migration needed pre-1.0).
- [x] Refreshed `.config/mise/mise.lock` and `.config/mise/locks/` (`mise lock`), verified `mise install --locked --quiet`, and propagated via `uv run template-tools self`, `mise run gen`, `mise run format`, and `uv run template-tools snapshots`.
- [x] Verified Stage C & Stage D checks below *(clean across all T07 files; pre-existing unrelated working-tree failures noted verbatim)*.

### Open Questions for Maintainer Review

1. **Lock enforcement scope (`G3`):** Should `core:setup` pass `--locked` conditionally when `.config/mise/mise.lock` exists, or should `template/mise.toml.jinja` also set `[tool_config]\nlocked = true` so *every* `mise install` / task auto-install in the repo root enforces the lockfile (without touching personal global tools)?
   - *Options:* (A) Conditional `--locked` in `core:setup` + `mise lock --check` in `core:lint` *(Recommended — keeps ad-hoc local `mise install` flexible while protecting `setup` and CI)*; (B) Also set `[tool_config] locked = true` in `template/mise.toml.jinja` for strict local-CI parity.
2. **Canonical `pypi:` backend rename (`G6`):** Since `G1` already modifies `blocks/{core,python}/tools.toml.jinja` and refreshes `mise.lock` + `.config/mise/locks/`, should we also switch `"pipx:*"` -> `"pypi:*"` across `blocks/{core,python,docs,python-ext}/tools.toml.jinja`?
   - *Options:* (A) Rename `"pipx:*"` -> `"pypi:*"` now for clean new renders *(Recommended if `G1` lands)*; (B) Keep `"pipx:*"` alias to avoid sidecar directory renames (`pipx-*` -> `pypi-*`) on existing renders.
3. **`mise audit` failure mode in `core:security` (`G4`):** Should `mise audit` fail the `security` verb immediately on any OSV advisory (matching `osv-scanner` and `trivy`) or warn-only first?
   - *Options:* (A) Hard fail under `SECURITY_OFFLINE != 1` *(Recommended — matches `osv-scanner` and `trivy` exit behavior)*; (B) Warn-only (`|| true`) during rollout.
4. **`NODE_FORMAT=prettier` swap execution (`G5`):** How should `node:format` run Prettier when a user enables `NODE_FORMAT=prettier` without editing `package.json` first?
   - *Options:* (A) Check `node_modules/.bin/prettier`, falling back to `pnpm dlx prettier` (matching `uvx` for `mdformat` and `uv run --with mypy` for `mypy`, making `weekly.yml` swaps work out-of-the-box) *(Recommended)*; (B) Keep `pnpm exec prettier` and install `prettier --no-save` only inside the `weekly.yml` swap job to avoid unpinned `dlx` fetches locally.
5. **Downstream migration for `G1` (`uvx_args` -> `with`):** Because `.config/mise/conf.d/*.toml` is in `_skip_if_exists`, `copier update` will not overwrite existing downstream `core.toml`/`python.toml`. Should Stage C include a stdlib migration in `src/template_tools/migrations/` to rewrite those 3 `uvx_args` lines automatically, or only document the manual change?
   - *Options:* (A) Add an idempotent `src/template_tools/migrations/` step *(Recommended if existing downstream renders already run `copier update`)*; (B) Document in release notes only (no migration script needed pre-1.0).

### Sign-Off Record

- **Decision Status:** `Approved` *(`Pending` | `Approved` | `Changes Requested`)*
- **Approved By:** Mark Kurtz
- **Date:** `2026-11-25`
- **Notes:** All gaps `G1`–`G8` adopted; `Q1=A` (conditional `--locked` in `core:setup` + `mise lock --check` in `core:lint`), `Q2=A` (rename `pipx:*` -> `pypi:*`), `Q3=A` (hard-fail `mise audit` when `SECURITY_OFFLINE != 1`), `Q4=A` (prefer local prettier then `pnpm dlx prettier`), `Q5=none` (unreleased repo, no migration needed). Note: parallel repo updates consolidated `mise.toml` -> `.config/mise/config.toml`, `.mise/tasks/` -> `.config/mise/tasks/`, and dynamic `weekly.yml` `[[swap]]` loop before Stage C execution.

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:**
  - Non-protected template & block sources: `blocks/core/tools.toml.jinja`, `blocks/python/tools.toml.jinja`, `blocks/docs/tools.toml.jinja`, `blocks/python-ext/tools.toml.jinja`, `blocks/core/mise.toml.jinja`, `blocks/node/env.example.jinja` *(new)*, `copier.yml`, `template/REUSE.toml.jinja`, `template/.env.example.jinja`, `template/.github/workflows/weekly.yml.jinja`, `tests/renders/test_render_verbs.py` (`TestCoreVerbs.test_lint_rejects_stale_mise_lock`).
  - Protected template sources *(applied by maintainer via `t07-protected.patch`)*: `template/.config/mise/config.toml.jinja`, `template/.config/mise/tasks/core/lint.jinja`, `template/.config/mise/tasks/core/security.jinja`, `template/.config/mise/tasks/{% if 'node' in enabled_blocks %}node{% endif %}/format.jinja`.
  - Propagation & lockfiles: `uv run template-tools self`, `mise run gen`, `mise lock` (116 targets checked; `.config/mise/locks/` updated to `pypi-*` sidecars), `mise install --locked --quiet`, and `uv run template-tools snapshots` (`minimal`, `general`, `python`, `polyglot`).
- **Checks Run:**
  - `mise lock --check`: exit `0` (`✓ .config/mise/mise.lock is up to date (29 tool versions, 116 platform entries)`).
  - `mise install --locked --quiet`: exit `0`.
  - `mise audit`: exit `1` — reported 1 upstream advisory (`gitleaks 8.30.1`, `CVE-2026-124039`, `Severity: -`, `Fixed: -`, "Gitleaks through 8.30.1 World-Readable Report Files via `--report-path`"; note `core:security` invokes `gitleaks` with `--redact` and no `--report-path`, and leaves `core_run "tools" mise audit` unweakened as approved).
  - `uv run ruff check tests/renders/test_render_verbs.py && uv run ty check tests/renders/test_render_verbs.py`: exit `0` (`All checks passed!`).
  - `mise run test-renders -- -k "python and test_lint_rejects_stale_mise_lock"`: exit `0` (`1 passed in 84.68s`, using an initial commit + `CHANGED_ONLY="1"` in scratch copy so `core:lint` reaches `-- core: mise lockfile` past unrelated unchanged-file lint failures in `examples/README.md` `MD057` and `python` `SC2043`).
  - `mise run check`: exit `1` solely due to pre-existing unrelated Markdown lint (`rumdl`) errors (`8 issues in 7/132 files`: `plans/research/{16,17,19,38,42,44,45}-*.md`); sub-tasks `python:types` (`ty`), `python:lint` (`validate-pyproject`, `ruff`), `format` (yaml/toml/shell + all T07 `.md`), and `gen` passed cleanly, with 0 T07 failures.
  - `uv run pytest tests/unit -q`: `237 passed in 10.13s`.
  - `mise exec -- typos --config .config/typos.toml` on T07 files (`07-mise-and-standard-verbs.md`, `test_render_verbs.py`, `mise-and-standard-verbs.md`, `docs/concepts/index.md`): exit `0` *(whole-repo `typos` exited `2` only on unrelated parallel `plans/research/{02,21,22,24,29,31,38,40}-*.md`; whole-repo `reuse lint --lines` exited `1` only on 5 invalid SPDX snippets in `plans/research/{23,25}-*.md`)*.
  - `PYTHONDONTWRITEBYTECODE=1 uv run pytest tests/integration/test_render_structure.py -k "TestSnapshots or TestShellPortability or TestBlockWiring" -q`: `549 passed, 57 skipped, 4 failed` (`TestSnapshots.test_matches_snapshot[{general,minimal,polyglot,python}]` failed on concurrent working-tree drift in `.config/blocks.toml`, `.github/workflows/pr-report.yml`, `.github/workflows/weekly.yml`; zero T07 snapshot/shell-portability/wiring failures).
  - `uv run template-tools self --check`: exit `1` on concurrent parallel drift (`.config/blocks.toml`, `.config/mise/tasks/repo/_readme.py`, `.github/workflows/pr-report.yml`, `.github/workflows/weekly.yml`; untouched to avoid sweeping parallel work).

### Stage D — Concept Doc Delivery

- **Doc Path:** [`docs/concepts/tooling/mise-and-standard-verbs.md`](../../docs/concepts/tooling/mise-and-standard-verbs.md) *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile; excluded from `llms-full.txt` via `zensical.toml` `Concepts` scope)*
- **Shared File Updates:** `zensical.toml` (`Tooling, security and quality` `nav` group), `docs/concepts/index.md`, `.config/vale/styles/config/vocabularies/Project/accept.txt` (`Coreutils`, `Tera`), [PRD](../docs-deep-dives-prd.md) (`T07` marked `Done`, progress updated to `7 / 44`)
- **Verification Results:**
  - [x] Zero `<!-- TEMPLATE:` markers and portable Markdown (no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`; 0 duplicate URLs in `mise-and-standard-verbs.md`)
  - [x] `mise lock --check`, `uv run pytest tests/unit -q` (`237 passed`), `typos`, `lychee --offline`, and `mise run format --check` pass cleanly across all T07-touched files *(whole-repo `mise run check`, `reuse lint --lines`, and `typos` fail only on unrelated pre-existing issues in other `plans/research/*.md` files)*
  - [x] `mise run docs:links` (`8885 Total`, `1213 Unique`, `7998 OK`, `0 Errors`, `887 Excluded`) & `mise run docs:prose` (`0` Vale errors in `docs/concepts/tooling/mise-and-standard-verbs.md` and `docs/concepts/index.md`; `12` pre-existing errors in generated `docs/DEVELOPING.md`)
  - [x] `uv run template-tools self --check` run *(exited `1` solely due to 4 concurrently modified unrelated files: `.config/blocks.toml`, `.config/mise/tasks/repo/_readme.py`, `.github/workflows/pr-report.yml`, `.github/workflows/weekly.yml`)*

### Post-Completion Verification Audit & Issues Log *(Review Gate)*

#### 1. Gap & Decision Verification (`G#` / `Q#` vs. Live Repo)

| ID | Approved Decision | Live Disk Verification | Status | Notes / Cross-Task Ref |
| :--- | :--- | :--- | :--- | :--- |
| **`G1`** | Replace `uvx_args` with lockable `with = [...]` | `blocks/core/tools.toml.jinja:27,30` (`reuse`, `copier`), `blocks/python/tools.toml.jinja:10` (`validate-pyproject`), and `.config/mise/conf.d/{core,python}.toml` all use `with = [...]`; `mise lock --check` exits `0` (`29 tool versions, 116 platform entries`) on `2026-11-27`. | `Verified` | Lockfile + 9 `pypi-*` sidecars verified live. |
| **`G2`** | Add offline `mise lock --check` to `core:lint` + render regression test | `template/.config/mise/tasks/core/lint.jinja:49-55` and `.config/mise/tasks/core/lint` run `mise lock --check` when `.config/mise/mise.lock` or `mise.lock` exists; `tests/renders/test_render_verbs.py:130-163` defines `test_lint_rejects_stale_mise_lock`; `mise run core:lint` exits `0`. | `Verified` | Test targets `python` with `CHANGED_ONLY=1` to bypass unrelated pre-existing `examples/README.md` `MD057` bug. |
| **`G3 / Q1=A`** | Conditional `--locked` in `core:setup` *(keep `[tool_config] locked` unset)* | `blocks/core/mise.toml.jinja:9` and `.config/mise/config.toml:116` run `mise install --locked --quiet` when `.config/mise/mise.lock` or `mise.lock` exists. | `Verified` | Matches CI `jdx/mise-action` (`v5.3.0`) auto-`--locked` behavior. |
| **`G4 / Q3=A`** | Hard-failing `mise audit` in `core:security` under `SECURITY_OFFLINE != 1` | `template/.config/mise/tasks/core/security.jinja:42`, `.config/mise/tasks/core/security:42`, and `template/.env.example.jinja:21` match; live `mise audit` on `2026-11-27` exits `1` on unfixed `gitleaks 8.30.1` (`CVE-2026-124039`). | `Verified` | Implementation matches `Q3=A`, but live online `core:security` is blocked by unfixed upstream CVE. |
| **`G5 / Q4=A`** | Complete `NODE_FORMAT=prettier` swap (`blocks/node/env.example.jinja`, `node:format` fallback, `weekly.yml`) | `blocks/node/env.example.jinja:1-8` documents `# NODE_FORMAT=oxfmt`; `blocks/node/block.toml:26-30` defines `[[swap]]`; `template/.config/mise/tasks/{% if 'node' in enabled_blocks %}node{% endif %}/format.jinja:32-37` falls back to `pnpm dlx prettier`; `template/.github/workflows/weekly.yml.jinja:34-41` renders all block `[[swap]]` items. | `Verified` | Swap matrix generalized across blocks (`T15`). |
| **`G6 / Q2=A`** | Rename `"pipx:*"` to canonical `"pypi:*"` across tools & `REUSE.toml` | Zero `pipx:` matches remain across `blocks/`, `template/`, `.config/mise/`; `.config/mise/locks/` contains 9 `pypi-*` directories (`pipx-*` removed); `template/REUSE.toml.jinja:24` references PyPI and npm tools. | `Verified` | Clean across all blocks and lock sidecars. |
| **`G7`** | Update stale `mise upgrade --bump` / `maintenance.yml` comments | `copier.yml:19` reads `Renovate's mise manager owns them afterwards`; `template/.github/workflows/weekly.yml.jinja:8` now reads `Dependency, mise and copier update PRs live in dependencies.yml (or Dependabot)`. | `Superseded by T14` | `T14` renamed `renovate.yml` -> `dependencies.yml` and updated `weekly.yml.jinja:8` accordingly. |
| **`G8`** | Clarify `check:fast` / `CHANGED_ONLY=1` (`types` runs whole-project) | `template/.config/mise/config.toml.jinja:58` (`.config/mise/config.toml:95`) and `template/.env.example.jinja:15` updated cleanly; however, `template/.config/.pre-commit-config.yaml.jinja:37`, `template/.agents/skills/run-checks/SKILL.md.jinja:23`, and `docs/reference/verbs.md:20` still claim `check:fast` scopes `types` to changed files. | `Partially Applied` | Follow-up needed on those 3 secondary descriptions. |
| **`Q5=none`** | No downstream Copier migration pre-1.0 | `copier.yml:39-45` contains only prior `v0.2.0` (`raise-pins`, `move-tests-python`) entries; no migration added. | `Verified` | Matches unreleased repo decision. |

#### 2. Concept Doc Alignment Check (`docs/concepts/tooling/mise-and-standard-verbs.md`)

- **Matches live disk state:** `.config/mise/` layout, `min_version = "2026.11.0"`, credential `redactions`, 4 `lockfile_platforms`, `pypi:*` + `with`, `.config/mise/locks/pypi-*/`, `core:setup --locked`, `core:lint` `mise lock --check`, `core:security` `mise audit`, 13 `ROOT_VERBS` + `check` / `check:fast` / `gen`, `TestShellPortability`, `test_lint_rejects_stale_mise_lock`, PEP 723 `uv --script` tasks, Bash `3.2.57` portability, and all internal cross-links (`See Also`).
- **Four cross-task drifts / link issues identified on `2026-11-27`:**
  1. Line `64` cites `renovate.yml` (renamed by `T14` to `dependencies.yml` with `dependency_updater` choices `renovate | dependabot | none`) and `3d`/`7d`/`14d` cooldowns (live `.github/renovate.json5:28,59-64` uses `7 days` default + `14 days` major with `timestamp-required`).
  2. Line `55` states `[protected]` protects `.config/mise/conf.d/**` and `.config/mise/tasks/**`, which is narrower than live `template/.config/agents.toml.jinja:91` (`.config/mise/**`, covering `config.toml`, `mise.lock`, and `locks/**` too).
  3. Line `62` renders ``[`.github/actions/setup/action.yml`](https://github.com/jdx/mise-action/blob/main/action.yml)`` where the label names the repo composite action while the URL points to upstream `jdx/mise-action` (better as backticked `.github/actions/setup/action.yml` calling [`jdx/mise-action`](https://github.com/jdx/mise-action/blob/main/action.yml)).
  4. Line `82` omits `CORE_HOOKS_ALL=1` added by `T15` (`blocks/core/mise.toml.jinja:25-30`, `weekly.yml.jinja:50`) for full-repo weekly hook swaps.
- **Formatting, portability & lint verification:** Zero `!!!`, `???`, `===`, `# (N)!`, or `<!-- TEMPLATE:` markers; single `flowchart LR` Mermaid diagram (lines `39-47`) uses quoted alphanumeric labels and plain `-->` edges only; `mise run docs:prose` (`vale`) reports `0` errors across all `62` files; `mise run core:lint` exits `0`; `docs/concepts/tooling/mise-and-standard-verbs.md` produces zero warnings in `zensical build --strict`. Embedding a concise `.config/mise/` layout tree and ownership summary in the concept doc alongside fixing the 4 drifts above would align it with the `T17`–`T45` blueprint standard.

#### 3. Cross-Task Changes, Regressions & Issues Surfaced

- **Cross-task overlaps (`T01`–`T16`):**
  - `T01` / `T06` / `T08`: relocated `.pre-commit-config.yaml` into `.config/.pre-commit-config.yaml` (`blocks/core/mise.toml.jinja:25-27`, `selfhost.py:200-210`) and widened `[protected]` to `.config/mise/**` (`template/.config/agents.toml.jinja:91`).
  - `T12`: bumped `uv` `0.13.9` -> `0.13.10` and `github:github/gh-aw` `1.2.2` -> `1.3.1` in `blocks/core/tools.toml.jinja:31,35` and `.config/mise/mise.lock` (verified cleanly by `mise lock --check`).
  - `T14`: replaced `renovate.yml` with conditional `dependencies.yml`, added `dependency_updater` (`copier.yml:344-351`), updated `weekly.yml.jinja:8`, and standardized `.github/renovate.json5` cooldowns to `7d` / `14d`.
  - `T15`: added `CORE_HOOKS_ALL=1` to `blocks/core/mise.toml.jinja:25-30` and `weekly.yml.jinja:50`, plus `$GITHUB_STEP_SUMMARY` and `settings-drift` `cache-mode: none`.
- **Live check sweep on `2026-11-27`:**
  - Passing (`exit 0`): `uv run template-tools self --check`, `mise run gen --check`, `mise lock --check` (`29 tool versions, 116 platform entries`), `mise run format --check` (`138` Markdown files + `59` Python files), `mise run core:lint` (`651 OK`, `0 Errors`, `0` reuse/typos/yaml/toml/shell/workflows issues), and `mise run docs:prose` (`0 errors, 0 warnings, 0 suggestions in 62 files`).
  - Failing (`exit 1`) / open issues:
    1. `mise audit`: exits `1` on `gitleaks 8.30.1 | CVE-2026-124039 | Severity: - | Fixed: - | Gitleaks through 8.30.1 World-Readable Report Files via --report-path`. `core:security` invokes `gitleaks` with `--redact` and no `--report-path`, so the code path is not exposed locally, but online `mise run core:security` fails until upstream ships a fix or `core:security` filters unfixed advisories.
    2. `mise run docs:links`: `zensical build --strict` exits `1` on `13` missing-page warnings belonging to pending `T04`/`T16`/getting-started pages (`files/readme.md` x4, `workflows/github-settings-and-bots-app.md` x8, `getting-started/installation.md` x1); `0` issues on `mise-and-standard-verbs.md`.
    3. Pre-existing `examples/gen.jinja:71` bug remains unpatched outside `T07`: writes `[CONTRIBUTING.md](.github/CONTRIBUTING.md)` instead of `../.github/CONTRIBUTING.md` when `examples/` is empty (requiring `CHANGED_ONLY=1` on `python` inside `test_lint_rejects_stale_mise_lock`).
- **PRD roster check (`plans/docs-deep-dives-prd.md:167`):** Entry for `T07` matches live paths and decisions cleanly.

#### 4. Proposed Follow-Up Fixes *(Pending Verification Sign-Off)*

**System / Template Fixes (Stage C follow-up):**

1. **`mise audit` unfixed advisory handling (`template/.config/mise/tasks/core/security.jinja:42`, `[PROTECTED]`):** Decide whether to wait for upstream `gitleaks` > `8.30.1` (keep `mise audit` strict) or filter `mise audit --json` so advisories with empty `fixed` versions (while retaining hard failures for any advisory with a published fix or high/critical severity) do not permanently break online `core:security` and CI.
2. **Complete `G8` `check:fast` wording alignment:** Update `template/.config/.pre-commit-config.yaml.jinja:37` (`[PROTECTED]`), `template/.agents/skills/run-checks/SKILL.md.jinja:23`, and `docs/reference/verbs.md:20` (after verifying its template source) so all three clarify that `check:fast` / `CHANGED_ONLY=1` limits per-file formatters/linters while type-checking stays whole-project; then propagate via `mise run self`, `mise run gen`, and `mise run snapshots`.
3. *(Adjacent pre-existing fix, outside `T07`)* Update `template/.config/mise/tasks/examples/gen.jinja:71` (`[PROTECTED]`) from `[CONTRIBUTING.md](.github/CONTRIBUTING.md)` to `[CONTRIBUTING.md](../.github/CONTRIBUTING.md)` so un-scoped `core:lint` passes on empty-example renders (`minimal` and `general`).

**Concept Doc Updates (Stage D follow-up):**

4. Update `docs/concepts/tooling/mise-and-standard-verbs.md` lines `55`, `62`, `64`, and `82`: expand `[protected]` description to `.config/mise/**`, decouple the `.github/actions/setup/action.yml` / `jdx/mise-action` link, update `renovate.yml` and `3d`/`7d`/`14d` cooldowns to `dependencies.yml` / `dependency_updater` / `7d` + `14d` per `T14`, document `CORE_HOOKS_ALL=1` per `T15`, and add the compact `.config/mise/` tree + four-tier ownership summary from the Blueprint section.

#### 5. Verification Sign-Off Record

- **Verification Status:** `Verified & Closed` *(`Pending Review` | `Verified & Closed` | `Follow-Up Approved`)*
- **Reviewer:** Mark Kurtz
- **Date:** `2026-11-28`
- **Notes:** Submitted `DECISIONS: T07` (`D1.1=A`, `D1.2=A`, `D1.3=B`, `D2.1=A`, `D2.2=A`, `D2.3=A`, `D3.1=A`, `D3.2=A`, `D3.3=C`, `D4.1=A`, `D4.2=A`, `D4.3=A`, `SETTLED_OVERRIDES=none`). All approved non-protected changes (`migrate-pypi-pins` migration, dropping `NODE_FORMAT=prettier` swap files, `G8` `check:fast` wording, `T15` doc sync, and newcomer rewrite of `docs/concepts/tooling/mise-and-standard-verbs.md`) and maintainer-applied protected patches (`t07-followup-protected.patch` + `t07-security-stdin-fix.patch` on `core/security.jinja`, `node/format.jinja`, `examples/gen.jinja`) propagated via `template-tools self` and `template-tools snapshots`. Post-patch checks passed: `self --check` (`0`), `SECURITY_OFFLINE=0 mise run core:security` (`0`, warning on unfixed `gitleaks 8.30.1` `CVE-2026-124039`), `tests/integration/test_render_structure.py -k "TestSnapshots or TestShellPortability"` (`252 passed, 58 skipped`), `core:lint`, `python:lint`, `python:types`, `python:test-unit` (`247 passed`), `gen --check`, `docs:prose`, and `docs:links`. Remaining unrelated repo item: `python:format --check` flags `.config/mise/tasks/repo/_readme.py:856` (`T04` Jinja output vs. `ruff format`).

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
