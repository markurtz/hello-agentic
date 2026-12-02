---
title: "Local DX: Git Hooks, Editor, Git Hygiene, and Dev Containers"
description: "How delegated Git hooks, layered EditorConfig and IDE hints, explicit Git attributes, and feature-based Dev Containers align every laptop, editor, container, and CI runner."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Local DX: Git Hooks, Editor, Git Hygiene, and Dev Containers

Developer workstations break away from CI along quiet boundaries: a pre-commit hook runs an unpinned linter from a global Python install, an IDE reformats YAML differently from the terminal task runner, Windows checkouts flip line endings in lockfiles, and containerized cloud prebuilds stall waiting for interactive installs. Keeping Git hooks, editor configuration, Git repository metadata, and Dev Containers anchored to one shared task interface eliminates "works on my laptop" drift while preserving personal workflow freedom.

- **One execution surface from commit hook to CI:** Git hooks invoke fast built-in file checks alongside the repository's unified `mise` verbs so staged commits run the same tools, flags, and pins enforced in pull requests.
- **Universal syntax defaults separated from declarative IDE hints:** [EditorConfig](https://github.com/editorconfig/specification/blob/master/index.rst) holds editor-agnostic whitespace rules read by both IDEs and CLI formatters like [`shfmt`](https://github.com/mvdan/sh/blob/master/cmd/shfmt/shfmt.1.scd), while committed VS Code files stay purely declarative across enabled language blocks.
- **Explicit Git metadata and prebuild-ready containers:** `.gitattributes`, `.gitignore`, `.git-blame-ignore-revs`, and a zero-Dockerfile `.devcontainer/devcontainer.json` treat cross-OS line endings, Linguist signals, archive exports, blame history, and container lifecycles as versioned architecture—and trust boundaries.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Engineers, technical leads, and platform teams onboarding into this repository layout or adapting the same local-DX patterns internally.
> - **Surfaces Covered:** `.pre-commit-config.yaml`, `.editorconfig`, `.vscode/`, `.gitattributes`, `.gitignore`, `.git-blame-ignore-revs`, and `.devcontainer/devcontainer.json`.
> - **Foundational Standards:** [Development Containers Specification](https://github.com/devcontainers/spec/blob/main/docs/specs/devcontainer-reference.md), [`gitattributes(5)`](https://github.com/git/git/blob/master/Documentation/gitattributes.adoc), [GitHub Linguist Overrides](https://github.com/github-linguist/linguist/blob/main/docs/overrides.md), and [`prek`](https://github.com/j178/prek/blob/master/docs/configuration.md).

## Why Local Environments Drift From CI

Across polyglot repositories, local developer tooling degrades along four recurring failure modes:

1. **Duplicate toolchains between hooks, editors, and workflows:** Maintaining separate tool versions in `.pre-commit-config.yaml`, editor extensions, container Dockerfiles, and GitHub Actions creates subtle formatting disagreements where every surface fights the previous commit.
2. **Hidden security exposure in repository configs:** Git hooks (`.git/hooks/`), editor configs (`.vscode/settings.json`), and container bootstrap hooks live inside cloned trees; recent advisories such as [`CVE-2024-32002`](https://github.com/git/git/security/advisories/GHSA-8h77-4q3w-gfgv), [`CVE-2026-111760`](https://github.com/git/git/security/advisories/GHSA-vp2w-7xxj-jvxr), and VS Code Workspace Trust bypasses like [`CVE-2026-121663`](https://github.com/microsoft/vscode/security/advisories/GHSA-x5cm-xmvw-73rv) underline why automation configs must stay declarative, trust-aware, and review-gated.
3. **Cross-platform filesystem and archive hazards:** Uncontrolled CRLF conversions corrupt lockfiles and shell scripts on Windows, case-insensitive filesystems (macOS APFS) collide with naive glob ignores, release tarballs ship `.github/` scaffolding unless filtered, and bulk formatting commits obscure history when `.git-blame-ignore-revs` is ignored or missing.
4. **Cloud container cold starts and parallel OS drift:** Custom `.devcontainer/Dockerfile` setups duplicate installation guides and fall behind host dependencies, while heavy installs placed in `postCreateCommand` miss cloud prebuild caching window triggers.

## Four-Layer Architecture and Mental Model

Rather than forcing contributors onto one IDE or container runtime, each local DX layer delegates to the next lowest common denominator—converging on the repository's single `mise` task graph:

```mermaid
flowchart LR
    editor["EditorConfig and IDE Hints"] --> verbs["mise Tasks Format and Check Fast"]
    hooks["prek Staged Git Hooks"] --> verbs
    hygiene["Git Attributes Ignores and Blame"] --> repo["Consistent Clean Working Tree"]
    container["Feature Dev Container"] --> verbs
    verbs --> ci["Exact Parity With PR Workflows"]
```

Each layer owns a strict concern without leaking into unrelated workflows:

| DX Layer | Primary Artifacts | Responsibility | Parity Mechanism |
| :--- | :--- | :--- | :--- |
| **Git Hooks** | `.pre-commit-config.yaml` | Fast staged file hygiene, secret scanning, and local repo checks before commit | Delegates lint/format to `mise run` verbs; remaining file hygiene runs in CI `core-quality` |
| **Editor Defaults** | `.editorconfig`, `.vscode/settings.json`, `.vscode/extensions.json` | Charset, line endings, indent rules, format-on-save, and recommended plugins | CLI tools (`shfmt`) read `.editorconfig`; VS Code maps formatters per enabled block |
| **Git Hygiene** | `.gitattributes`, `.gitignore`, `.git-blame-ignore-revs` | LF normalization, binary diffs, Linguist stats, clean tarballs, and ignore patterns | Checked into root so Git, GitHub Linguist, tar archives, and CLI tools share one view |
| **Dev Containers** | `.devcontainer/devcontainer.json` | Zero-Dockerfile Linux workspace with pinned runtime tools and optional Docker socket | Reuses `mise` feature in `onCreateCommand` / `updateContentCommand` + digest pinning |

## Core Design Principles

### 1. Delegate Git Hooks to Fast Native Hygiene and Task Verbs

Two architectural choices keep commit hooks fast without creating parallel dependency catalogs:

- **Single-binary Rust runner with standard YAML config:** [`prek`](https://github.com/j178/prek/blob/master/docs/benchmark.md) executes 22 common [`pre-commit-hooks`](https://github.com/pre-commit/pre-commit-hooks/releases) directly in Rust (~105 ms vs. ~1,942 ms across typical benchmarks) while preserving standard `.pre-commit-config.yaml` syntax, SHA-pinned `# frozen:` tags for [Renovate's `pre-commit` manager](https://github.com/renovatebot/renovate/blob/main/lib/modules/manager/pre-commit/readme.md), and explicit Markdown line-break preservation (`--markdown-linebreak-ext=md`).
- **Task delegation plus CI mirror:** Repository-specific checks run via `language: system` hooks invoking `mise run format`, `mise run check:fast`, and staged `gitleaks` scans (`CHANGED_ONLY=1`). So file-hygiene rules never pass on laptops and break unexpectedly in clean clones—or vice versa—CI executes `SKIP=format,check-fast,gitleaks prek run -c .pre-commit-config.yaml --all-files` cleanly inside `core-quality` without duplicating the checks already covered by dedicated workflow steps.

> [!NOTE]
> Local hooks opt out of pre-rendered fixture and vendor paths through `.pre-commit-config.yaml`'s top-level `exclude`, while `mise` file tasks honor `.gitattributes` `skip-checks` attributes directly via `git check-attr`.

### 2. Separate `.editorconfig` Syntax From Block-Scoped IDE Settings

Keeping editor defaults layered stops IDE preferences from polluting contributor machines or contradicting terminal tools:

- **`.editorconfig` as the shared baseline:** Sets `root = true`, `charset = utf-8`, `end_of_line = lf`, and language indentation rules across `.yml`, `.json`, `.toml`, `.py`, `.rs`, and extensionless shell tasks. Configuring `shfmt`'s bash dialect and case-arm indentation (`shell_variant = bash`, `switch_case_indent = true`) aligns terminal and editor formatting, while explicit `[*.{py,pyi}]` and task overrides guarantee Python scripts keep 4-space indentation instead of inheriting shell tabs.
- **Declarative, block-merged `.vscode/` configs:** Each enabled domain block contributes only the extensions and formatter bindings its stack uses—`oxc.oxc-vscode` for JSON/JS/TS/React, `tombi-toml.tombi` for TOML (`even-better-toml` stays absent once superseded), `marimo-team.vscode-marimo` when notebooks are active, and cross-platform `${workspaceFolder}/.venv` interpreter paths instead of Unix-only `.venv/bin/python`. Markdown disables trailing-whitespace trimming (`"files.trimTrailingWhitespace": false`) to protect intentional two-space line breaks, search/file excludes scope to blocks that emit `site/` or `.venv/`, and no `.vscode/tasks.json` is committed so VS Code Workspace Trust boundaries remain clean.

### 3. Make Git Line Endings, Diffs, Blame, and Tarballs Explicit

Treating Git control files as first-class documentation and build configuration eliminates quiet repository erosion:

- **Cross-OS normalization and Linguist accuracy:** `.gitattributes` enforces `* text=auto eol=lf` alongside explicit binary markers (`*.wasm binary`), language-aware hunk headers (`diff=python`, `diff=rust`, `diff=markdown`, `diff=bash`), and `linguist-generated=true` on lockfiles (`.config/mise/locks/**`) and scoped generated stubs so pull requests collapse noise cleanly and language bars reflect maintained source code.
- **Clean release archives and safe blame history:** `.gitattributes` marks `.github/`, `.config/`, `.vscode/`, `.devcontainer/`, and agent files `export-ignore` so `git archive` source tarballs hold only shippable artifacts with `$Format:...$` tag metadata in release markers (`export-subst`). Committing `.git-blame-ignore-revs` unconditionally prevents `git blame` exit-`128` failures on older Git clients (such as stock macOS Git prior to Git `2.52.0`'s `:(optional)` prefix support).
- **Composable ignores with filesystem edge cases handled:** Block fragments merge cleanly into root `.gitignore`, anchoring paths like `/out/` rather than matching deep `out/` subdirectories accidentally, and protecting `icons/` folders from macOS APFS case-insensitive globs (`Icon?` paired with `!icons/`).

### 4. Reuse Host Tooling Inside Prebuild-Aligned Dev Containers

Dev Containers avoid maintaining two unrelated environments by composing official features over a maintained base image matching CI (`ubuntu-26.04`):

- **Zero-Dockerfile parity:** [`ghcr.io/devcontainers-extra/features/mise:1`](https://github.com/devcontainers-extra/features/blob/main/src/mise/devcontainer-feature.json) installs `mise`, trusts workspace configs (`MISE_YES=1`), installs deduplicated block OS `apt` packages during `onCreateCommand`, and executes `mise run setup` during **`updateContentCommand`**. Placing dependency setup in `updateContentCommand` lets cloud environments such as GitHub Codespaces cache the full workspace before assigning a container to a developer.
- **Conditional capabilities and digest hygiene:** Repositories with container or database blocks layer [`docker-outside-of-docker:1`](https://github.com/devcontainers/features/blob/main/src/docker-outside-of-docker/devcontainer-feature.json) automatically without adding socket privileges to minimal or Python-only renders. [Dev Container automation](../workflows/dependency-automation.md) spans both Renovate (`"devcontainer"` manager with `pinDigests` and digest auto-merge) and Dependabot (`"devcontainers"`), while `.devcontainer/**`, `.pre-commit-config.yaml`, and `.gitattributes` remain maintainer-protected trust boundaries.

## Trade-Offs and Alternatives

| Dimension | Adopted Pattern | Alternative Approach | Trade-Off and Rationale |
| :--- | :--- | :--- | :--- |
| **Hook manager** | `prek` reading standard `.pre-commit-config.yaml` + `mise` local hooks | `jdx/hk` (`Pkl`), `lefthook`, `husky`, or Python `pre-commit` alone | Delivers Rust fast-path execution without dropping YAML ecosystem compatibility or Renovate SHA pinning; uses `mise` verbs instead of maintaining duplicate hook environments. |
| **Container bootstrap** | Feature-based base Ubuntu image + `mise run setup` in `updateContentCommand` | Custom `.devcontainer/Dockerfile` installing each tool via `apt`/curl | Eliminates parallel installation logic between laptops, CI, and containers; assumes tools install cleanly via `mise` and trusted third-party Dev Container Features. |
| **IDE configuration** | Block-merged `.vscode/{settings,extensions}.json` + `.editorconfig` | Ignoring `.vscode/` entirely in `.gitignore` | Gives contributors instant formatter and interpreter parity out of the box without forcing non-VS Code users; avoids `.vscode/tasks.json` auto-execution surfaces. |
| **Git blame ignore** | Empty committed `.git-blame-ignore-revs` + repo config key | Git `2.52+` `:(optional)` syntax only | Prevents `git blame` crashes on older developer Git versions in exchange for keeping a two-line placeholder file in root. |

> [!WARNING]
> **When to Adapt This Architecture**
> Teams standardizing exclusively on `mise` + `Pkl` (`jdx/hk`), running custom C/C++ toolchains requiring heavy multi-stage system builds, or keeping `.vscode/` strictly personal should override `.devcontainer/Dockerfile` or swap hook manifests at the block/template layer while keeping `mise run setup`, `.editorconfig`, `.gitattributes`, and CI workflow contracts aligned.

## Using and Extending This Pattern Internally

Follow these rules when adding languages, formatters, or local DX tweaks inside this repository or external templates built on the same layout:

1. **Expose new checks as `mise` verbs first:** Wire formatters (`<block>:format`) and fast checks (`<block>:lint` / `check:fast`) into `mise.toml`, then reference them from `.pre-commit-config.yaml` and CI instead of writing hook-only scripts.
2. **Contribute IDE rules at the block boundary:** Add extension IDs, language formatter associations, and generated-folder excludes inside each block's `[editor]` metadata so unrelated minimal renders remain clean and untrusted-workspace safe.
3. **Keep Git attributes symmetric with generators and archives:** Mark newly introduced binary artifacts (`binary`), generated manifests (`linguist-generated=true`), and non-release metadata directories (`export-ignore`) in `.gitattributes`.
4. **Update protected DX configs intentionally:** Because `.pre-commit-config.yaml`, `.gitattributes`, `.config/mise/**`, and `.devcontainer/**` sit behind maintainer review and agent guards, review dependency updates and feature digest bumps alongside CI workflow changes.

## See Also and References

- **Related repository guides:** [Unified Interface: `mise.toml`, Tool Pinning, and Verbs](mise-and-standard-verbs.md) · [Core Quality Stack: Format, Lint, Links, and Prose](quality-formatting-and-linting-stack.md) · [Repository Structure and `.config/` Centralization](../architecture/repo-structure.md) · [Development Guide (`DEVELOPING.md`)](../files/developing.md) · [CI Pipeline and PR Checks](../workflows/ci-pipeline-and-pr-checks.md) · [Dependency Automation](../workflows/dependency-automation.md)
- **Generated references:** [Development Guide](../../project/developing.md) · [Configuration Reference](../../reference/configuration.md)
- **External specifications & advisories:** [`prek` Compatibility Docs](https://github.com/j178/prek/blob/master/docs/compatibility.md) · [Dev Container JSON Reference](https://github.com/devcontainers/spec/blob/main/docs/specs/devcontainerjson-reference.md) · [`git-blame(1)` Documentation](https://github.com/git/git/blob/master/Documentation/git-blame.adoc) · [Ubuntu Base Dev Container Manifest](https://github.com/devcontainers/images/blob/main/src/base-ubuntu/manifest.json)
