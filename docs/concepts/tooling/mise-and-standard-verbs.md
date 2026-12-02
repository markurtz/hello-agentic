---
title: "Unified Interface: mise.toml, Tool Pinning and Verbs"
description: "Why centralizing tool pins, lockfiles, and standard task verbs under .config/mise/ keeps local shells, CI, and coding agents aligned."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Unified Interface: `mise.toml`, Tool Pinning, and Verbs

Polyglot repositories usually fracture across two axes: each language installs its own version manager (`nvm`, `pyenv`, `rustup`, `asdf`), and each ecosystem invents its own command names (`pytest`, `cargo nextest`, `pnpm test`, bespoke shell scripts). Contributors run different tool binaries than CI, workflows duplicate setup flags, and coding agents guess commands from stale prose. Centralizing runtime pins, multi-platform lockfiles, environment defaults, and a standard task contract under `.config/mise/` gives humans, containers, CI runners, and agents one deterministic interface.

- **One config tree, shared lockfile:** Per-block `.config/mise/conf.d/*.toml` fragments compose with `.config/mise/config.toml` and resolve into one multi-platform `.config/mise/mise.lock` plus wheel-only transitive sidecars.
- **Reproducible installs and layered audits:** Setup commands enforce `--locked` installs to match CI, lint verifies `.config/mise/mise.lock` offline, and security scans query OSV advisories for pinned CLI tools alongside application lockfiles.
- **Standard verbs with portable tasks:** Thirteen root verbs route uniformly across enabled blocks, changed-file scoping skips redundant per-file work without narrowing type-checking, and file tasks stay portable across macOS, Linux, and Windows.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Maintainers, developer-experience engineers, and adopters adopting or extending `markurtz/hello-agentic`.
> - **Artifacts:** `.config/mise/config.toml`, `.config/mise/conf.d/*.toml`, `.config/mise/mise.lock`, `.config/mise/locks/`, `.config/mise/tasks/**`, `extensions/blocks.py`, `blocks/*/tools.toml.jinja`, `blocks/*/mise.toml.jinja`, `.pre-commit-config.yaml`, `DEVELOPING.md`, `.github/actions/setup/action.yml`, and `.github/workflows/{dependencies,weekly}.yml`.
> - **Standards:** `mise` (`v2026.11.14`), [`mise.lock` format `v4`](https://github.com/jdx/mise/blob/main/docs/dev-tools/mise-lock-reference.md), [PEP 723](https://github.com/python/peps/blob/main/peps/pep-0723.rst), `jdx/usage`, GNU Coreutils `8.30+` `env -S`, and macOS Bash `3.2.57`.

## Why Polyglot Tooling Drifts and Breaks

Without a unified tool and command boundary, four failure modes repeat across multi-language codebases:

1. **Imperative setup drifts between machines:** Live inspection of active open-source projects such as [`oxc-project/oxc`](https://github.com/oxc-project/oxc/blob/main/justfile) and [`biomejs/biome`](https://github.com/biomejs/biome/blob/main/justfile) shows that pure task runners often run `cargo binstall` or `brew` imperatively without lockfile checksums, resolving whatever release was newest on setup day.
2. **Project tool configs and caches are execution boundaries:** Eleven security advisories published against [`jdx/mise`](https://github.com/jdx/mise/security/advisories) between June and October 2026 demonstrated how project files can run commands or expose tokens prior to review—including [`GHSA-29hf-rm4x-xxph`](https://github.com/jdx/mise/security/advisories/GHSA-29hf-rm4x-xxph) (`CVE-2026-55448`), [`GHSA-77g9-363w-rccq`](https://github.com/jdx/mise/security/advisories/GHSA-77g9-363w-rccq) (`CVE-2026-55441`), [`GHSA-g74g-rg72-j2p3`](https://github.com/jdx/mise/security/advisories/GHSA-g74g-rg72-j2p3), [`GHSA-r9rm-ppfv-c993`](https://github.com/jdx/mise/security/advisories/GHSA-r9rm-ppfv-c993), [`GHSA-fh4m-2w73-96r9`](https://github.com/jdx/mise/security/advisories/GHSA-fh4m-2w73-96r9), and [`GHSA-43hx-4j66-v486`](https://github.com/jdx/mise/security/advisories/GHSA-43hx-4j66-v486). Separately, the [`mise` lockfile guide](https://github.com/jdx/mise/blob/main/docs/dev-tools/mise-lock.md) stresses that `mise.lock` verifies *downloads*, not pre-extracted directories restored from CI caches.
3. **Un-lockable CLI flags silently break locked installs:** The [`pypi` backend docs](https://github.com/jdx/mise/blob/main/docs/dev-tools/backends/pypi.md) disallow free-form `uvx_args` and `pipx_args` under `mise lock` and `mise install --locked`, causing locked CI builds to fail on a cache miss when legacy options remain in tool declarations.
4. **Shell features vary across macOS and minimal Linux:** macOS ships GPLv2 GNU Bash `3.2.57` (2007) as `/bin/bash`, where `mapfile`, `declare -A`, and unguarded empty array expansion under `set -u` fail. Conversely, multi-argument shebangs (`#!/usr/bin/env -S uv run --script --quiet`) require BSD/macOS or [GNU Coreutils `8.30+`](https://github.com/coreutils/coreutils/blob/master/NEWS) (`env -S`) and fail on stripped BusyBox images lacking `coreutils`.

## How the Unified `.config/mise/` Architecture Works

Rather than scattering `mise.toml`, `.mise/tasks/`, and dot-prefixed tool fragments across the repository root, every generated project stores its entire tool, environment, lockfile, and task definition under `.config/mise/`. That keeps the top level clean (paired only with root `DEVELOPING.md` and `.pre-commit-config.yaml` where external tools require root lookup) while composing cleanly across enabled blocks.

```mermaid
flowchart LR
    pins["Block conf.d/*.toml Pins"] --> merge["config.toml Verb Registry"]
    lock["mise.lock and uv.lock Sidecars"] --> setup["core:setup and mise-action"]
    tasks["File Tasks in .config/mise/tasks/"] --> merge
    merge --> verbs["mise run verb"]
    setup --> verbs
    verbs --> callers["Local, CI, Container, and Agents"]
```

```text
.config/mise/
├── config.toml                  # Shared settings, secret redactions, [env], and verb fan-out
├── conf.d/                      # One hyphenated fragment per block (plus generator.toml in template repo)
│   ├── core.toml                # Core linters, scanners, uv, Python, copier
│   └── <block>.toml             # Optional block tools (python, docs, rust, ...)
├── mise.lock                    # Multi-platform v4 lockfile (checksums + GitHub/Cosign attestations)
├── locks/pypi-*/                # Wheel-only transitive uv.lock sidecars per PyPI CLI tool
└── tasks/                       # Executable Bash 3.2 and PEP 723 Python scripts per block
```

Per [mise configuration precedence](https://github.com/jdx/mise/blob/main/docs/configuration.md), `.config/mise/conf.d/*.toml` files load alphabetically before `.config/mise/config.toml` and share one `.config/mise/mise.lock` at the config root:

| Component | Ownership Tier | Responsibility & Guardrail |
| :--- | :--- | :--- |
| `.config/mise/config.toml` | Template-managed | Sets `min_version = "2026.11.0"`, credential `redactions` (`*_TOKEN`, `*_SECRET`, `*_KEY`, `*_PASSWORD`, `DATABASE_URL`), `lockfile_platforms`, `.env` loading, and root verb routing |
| `.config/mise/conf.d/*.toml` | Seed-once | Initialized on copy without dots in filenames; kept in `_skip_if_exists` so dependency bots own upgrades, with idempotent Copier `_migrations` (`migrate-pypi-pins`) handling structural upgrades |
| `.config/mise/mise.lock` & `locks/` | Derived | Generated at copy time and refreshed by maintainers or dependency PRs; checked offline by `core:lint` |
| `.config/mise/tasks/**` | Template-managed | Executable per-block scripts checked by `shfmt`, ShellCheck, `ruff`, and portability integration tests; protected via `.config/agents.toml` `[protected]` (`.config/mise/**`) |

Enforcing `min_version = "2026.11.0"` rejects any `mise` installation older than the 2026 advisory fixes, while [`mise` security settings](https://github.com/jdx/mise/blob/main/docs/security.md) enforce interactive trust locally and `MISE_SAFE=1` during automated updates. In the generator repository itself, `.config/mise/conf.d/generator.toml` layers generator-only commands (`self`, `snapshots`, `render`, `defaults`, `matrix`, `test-renders`, `test-matrix`, `hello-agentic:adopt`) onto the exact same `config.toml` structure.

## Reproducible Tool Pinning and Supply-Chain Gates

Tool reproducibility connects four gates across initial setup, local linting, security scanning, and scheduled dependency automation:

1. **Canonical `pypi:` declarations with lockable dependency graphs:** Every Python CLI tool uses the canonical `pypi:` backend rather than legacy `pipx:`, and declares helper packages through structured `with = [...]` options instead of `uvx_args`. Using `uv` (`>= 0.12.10`), `mise lock` resolves full wheel-only transitive `uv.lock` sidecars into `.config/mise/locks/pypi-*/` and records their digests alongside `aqua`, `github`, and core binary checksums for `linux-x64`, `linux-arm64`, `macos-arm64`, and `windows-x64`.
2. **Local and CI `--locked` parity with isolated caches:** `core:setup` runs `mise install --locked --quiet` whenever `.config/mise/mise.lock` (or root `mise.lock`) exists, falling back to `mise install --quiet` only on offline initial renders before a lockfile is generated. In GitHub Actions, `.github/actions/setup/action.yml` invokes [`jdx/mise-action`](https://github.com/jdx/mise-action/blob/main/action.yml) (`v5.3.0`), whose [`src/index.ts`](https://github.com/jdx/mise-action/blob/main/src/index.ts) detects `.config/mise/mise.lock` automatically, adds `--locked`, applies a 24-hour default `minimum_release_age`, and isolates tool caches across `write` (`main`), `read` (PRs), and `none` (releases) so untrusted PRs cannot poison extracted caches.
3. **Offline lockfile currency in `core:lint`:** `core:lint` executes `mise lock --check` offline whenever a lockfile exists (tested by `test_lint_rejects_stale_mise_lock`), catching manual pin edits or stale `locks/` sidecars locally before CI ever hits a cache miss.
4. **Actionable tool vulnerability auditing and automated bumps:** Because [`osv-scanner`](https://github.com/google/osv-scanner/blob/main/docs/supported_languages_and_lockfiles.md) scans application lockfiles (`uv.lock`, `Cargo.lock`, `pnpm-lock.yaml`) without parsing `mise.lock`, online `core:security` (`SECURITY_OFFLINE != 1`) runs [`mise audit`](https://github.com/jdx/mise/blob/main/docs/cli/audit.md). Rather than letting upstream low-severity advisories with no published fix block every PR, filtering `mise audit --json` fails strictly on fixable or high/critical advisories while logging unfixed low-severity notices. Automated upgrades run through `dependencies.yml` (selectable via Copier's `dependency_updater`: `renovate`, `dependabot`, or `none`); when using [Renovate's `mise` manager](https://github.com/renovatebot/renovate/blob/main/lib/modules/manager/mise/readme.md), `.github/renovate.json5` updates `conf.d/*.toml`, refreshes `mise.lock` and sidecars under `MISE_SAFE=1`, and enforces `7d`/`14d` release-age cooldowns via Renovate because Renovate does not read `mise`'s own `minimum_release_age` setting.

## The Universal Verb Contract, Scoped Checks, and Swaps

`extensions/blocks.py` (`ROOT_VERBS`) defines thirteen standard root verbs that `config.toml` fans out to whichever enabled blocks implement them in `blocks/<name>/block.toml`:

| Verb | Purpose | Fan-Out & Notes |
| :--- | :--- | :--- |
| `setup` | Install tools, dependencies, and git hooks | `core:setup` + enabled language setups (`python`, `node`, `rust`, `api`, `contract`) |
| `format` | Rewrite files (`--check` reports only) | Passes `--` and file arguments to `core:format` and block formatters |
| `lint` | Static checks without type-checking | `core:lint` (including `mise lock --check`) + language/block linters |
| `types` | Static type checks | Whole-project checks (`python`, `web`, `contract`) |
| `security` | Secret, tool, dependency, config, workflow scans | `core:security` (`gitleaks`, `mise audit`, `osv-scanner`, `trivy`, `zizmor`) + `rust`/`oci`/`desktop` |
| `test-unit`, `test-int`, `test-e2e`, `test-docs` | Tiered verification | Unit, integration, built-artifact E2E, and docs/Sybil/doctest suites; `TEST_CADENCE` filters suites (`pr`, `main`, `nightly`, `weekly`) |
| `cov`, `build`, `docs`, `compat` | Coverage, artifacts, API docs, compatibility | Coverage reports (`python`, `rust`, `web`, `contract`) with optional `COVERAGE_BASE`, package checks, `rustdoc`/`TypeDoc`, MSRV `cargo-hack` checks |

Three operational tasks sit beside `ROOT_VERBS`:

- **`check`:** Full local merge gate running `format --check`, `lint`, `types`, `test-unit`, and `gen --check`.
- **`gen`:** Regenerates derived repository files (`examples:gen`, `agents:gen`, `agents:compile`, `repo:gen`), supporting `--check` drift detection.
- **`check:fast`:** Runs `mise run --quiet format --check ::: lint ::: types` with `CHANGED_ONLY=1` via [`mise`'s parallel `:::` separator](https://github.com/jdx/mise/blob/main/docs/tasks/running-tasks.md). Setting `CHANGED_ONLY=1` intentionally limits per-file formatters and linters (`_lib.sh`'s `core_files`) to modified files while keeping whole-program linters (`typos`, `jactionlint`, `mise lock --check`, `reuse`) and type-checkers (`ty`, `tsc`, `clippy`) repository-wide because a signature edit can break callers in untouched files.

Where a team adopts an experimental tool or needs an ecosystem escape hatch, blocks can declare structured `[[swap]]` fallbacks in `block.toml` rather than maintaining separate workflows. When enabled blocks declare `[[swap]]` entries, `.github/workflows/weekly.yml` loops over them automatically—keeping documented fallbacks verified weekly while default blocks (`core`, `python`, `node`) stay single-tool (`prek`, `ty`, `oxfmt`).

## Portable Task Authoring Without Heavy Prerequisites

To keep contributor prerequisites limited to Git and `mise` (plus container basics `git`, `curl`, and `ca-certificates`), tasks follow three cross-platform rules:

- **TOML wiring vs. executable file tasks:** Short one-liners and DAG wiring live in [`config.toml` `[tasks]`](https://github.com/jdx/mise/blob/main/docs/tasks/toml-tasks.md), whereas multi-line logic lives in executable [file tasks](https://github.com/jdx/mise/blob/main/docs/tasks/file-tasks.md) under `.config/mise/tasks/` so `shfmt`, ShellCheck ([`v0.11.0`](https://github.com/koalaman/shellcheck/releases.atom)), and `ruff` check them directly. Both forms embed [`#USAGE` / `usage` KDL argument specs](https://github.com/jdx/usage/blob/main/docs/spec/index.md), and CI exports `MISE_WINDOWS_DEFAULT_INLINE_SHELL_ARGS=bash -c` so POSIX task lines execute under Git Bash on Windows.
- **macOS Bash `3.2.57` discipline:** `.config/mise/tasks/core/_lib.sh` replaces Bash `4.0` `mapfile` with a POSIX `while IFS= read -r` loop (`core_read`) and guards empty array expansions as `${arr[@]+"${arr[@]}"}` under `set -euo pipefail`. `TestShellPortability` in `tests/integration/test_render_structure.py` rejects Bash 4+ syntax across rendered scripts automatically.
- **Stdlib-only PEP 723 Python file tasks:** Complex generators (`agents:gen`, `repo:gen`, `docs:gen`, `core:readme`, `agents:verify`) use [`uv` inline script mode](https://github.com/astral-sh/uv/blob/main/docs/guides/scripts.md) (`#!/usr/bin/env -S uv run --script --quiet`) with `requires-python = ">=3.11"` and `dependencies = []`. Empty dependency lists keep generators offline-fast while `uv` isolates them from the surrounding project's `pyproject.toml`.

## Trade-Offs and Rejected Alternatives

| Approach | Strengths | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **`mise` + `mise.lock` + `.config/mise/tasks/`** *(adopted)* | Single Rust CLI manages runtimes, verified downloads, `[env]`, multi-platform `mise.lock` v4 + `uv.lock` sidecars, and task DAGs; zero shims in activated shells; native Renovate and `mise-action` support. | Does not manage OS/system C libraries (`libwebkit2gtk`, Postgres); assumes bash and Coreutils `env -S`; `uvx_args` breaks lockfiles. | Polyglot repos and templates requiring one unified local/CI/agent contract. |
| **[`asdf`](https://github.com/asdf-vm/asdf/blob/master/docs/guide/upgrading-to-v0-16.md)** (`v0.20.2`) + `just` | Go rewrite (`v0.16+`) removed Bash startup bottlenecks; mature plugin catalog; clean separation from `just` recipes. | Routes every call through shims; shell-script plugins run arbitrary install code; lacks download checksum lockfiles, `[env]`, and built-in tasks. | Teams already standardized on `.tool-versions` and `just` needing only version shims. |
| **Nix (`devenv` / `Devbox`)** | Hermetic store hashes covering C toolchains, system headers, `glibc`, and databases. | Steep learning curve; heavy disk store overhead; requires WSL2 on Windows; slower cold CI starts without binary caches. | Systems/C++ teams where host library drift frequently breaks builds. |
| **[Dev Containers](https://github.com/devcontainers/spec/blob/main/docs/specs/devcontainer-reference.md)** | Full Linux OS + `apt` dependency parity across Windows, macOS, and Linux. | Requires Docker; macOS bind-mount overhead; no CLI verb layer of its own (works best *wrapping* `mise`). | Isolating heavy system dependencies (Tauri WebKitGTK, Postgres). |
| **[`Pixi`](https://github.com/prefix-dev/pixi/blob/main/pixi.toml)** (`v0.84.2`) | Conda-forge C/binary packages paired with PyPI (`uv`), `pixi.lock`, tasks, and `[workspace.exclude-newer]`. | Conda-centric; lacks native backends for arbitrary GitHub-release Go/Rust security CLIs (`gitleaks`, `zizmor`, `gh-aw`). | Data science, ML, and Python+C/C++ scientific projects. |
| **`just` / `Task` / Cargo `xtask`** | Ergonomic recipes (`just`), embedded cross-platform `mvdan/sh` (`Task`), or compile-checked Rust (`xtask`). | Pure runners never install, checksum, or lock external CLIs—leaving setup to imperative `cargo binstall` or manual OS docs. | Single-ecosystem Rust or Go repos covered by `rustup` + `pnpm`. |

> [!WARNING]
> **When Not to Use This Pattern**
> If your project depends heavily on pinned C/C++ compilers, CUDA, or system packages across bare-metal hosts, pair `mise` with Dev Containers or choose Nix / `Pixi`. If contributors primarily use stripped BusyBox/Alpine shells without GNU `coreutils`, avoid `env -S` shebangs or install `coreutils`.

## See Also and References

- **Repository references:** [Verbs Reference](../../reference/verbs.md) · [Architecture Overview](../../project/architecture.md) · [Blocks Guide](../../guides/blocks.md) · [Testing Architecture, Coverage, Matrix and Examples](testing-strategy-and-examples.md) · [Agent Configuration Concept](../agents/agents-md-and-provider-files.md)
- **External benchmarks and specs:** [`jdx/mise` Self-Hosted `mise.toml`](https://github.com/jdx/mise/blob/main/mise.toml) · [`copier-org/copier` `mise.toml`](https://github.com/copier-org/copier/blob/master/mise.toml) · [`jdx/hk` Releases](https://github.com/jdx/hk/releases)
