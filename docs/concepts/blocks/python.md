---
title: "The python Block: Packaging and Quality Gates"
description: "How markurtz/hello-agentic structures Python packages, virtual workspaces, uv lockfiles, Rust static analysis, strict test gates, and attested wheel releases behind one pyproject.toml."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# The `python` Block: Packaging and Quality Gates

Python repositories rarely fail on application logic alone. They break at the packaging and verification seams: tests pass locally against an uninstalled folder while the shipped wheel omits data files, outdated config keys split test and dependency tools across half a dozen files, static tools disagree between laptops and CI, and compromised transitive releases slip straight into unpinned environments. The `python` block closes those seams with one declarative `pyproject.toml`-centered lifecycle executed identically through `mise` verbs locally and inside GitHub Actions.

- **Isolation from source tree to shipped artifact:** A `src/` layout, PEP 561 `py.typed` marker, four-layer wheel/sdist validation, and Stage 4 wheel-installed end-to-end tests ensure what contributors test matches what users install from PyPI.
- **Locked, cooldown-protected dependencies with zero external SaaS:** Committed `uv.lock` manifests pair with rolling 7-day `exclude-newer` cooldowns, offline `uv lock --check --offline` gates, PEP 735 `[dependency-groups]`, and keyless OIDC PEP 740 release attestations.
- **Single-binary Rust quality gates:** Formatting, linting, security rules (`ruff`), and type checking (`ty`) run through fast native binaries alongside `validate-pyproject`, Pytest 9 native strict checks, `Sybil` executable documentation snippets, and runtime license verification.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Contributors, maintainers, and platform engineers seeking a clear overview of the Python packaging model, design rationale, and how to adopt or extend it internally.
> - **Reference Surface:** `pyproject.toml`, `includes/python.jinja`, `blocks/python/{block.toml,mise.toml.jinja,tools.toml.jinja,ci/*.yml.jinja}`, `.python-version`, `uv.lock`, `.git_archival.txt`, `src/`, `tests/`, `.config/mise/tasks/python/`, and `.agents/skills/python/SKILL.md`.
> - **Standards & Specifications:** [PyPA `src/` Layout Guide](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/), [PEP 561](https://peps.python.org/pep-0561/), [PEP 639](https://peps.python.org/pep-0639/), [PEP 735](https://peps.python.org/pep-0735/), [PEP 740](https://peps.python.org/pep-0740/), [PEP 751](https://peps.python.org/pep-0751/), and the [Python Developer's Guide Release Cycle](https://devguide.python.org/versions/).

## Why Python Packaging and Quality Drift

Even clean Python codebases develop four recurring failure modes as they grow from single scripts to distributed libraries and polyglot monorepos:

1. **Flat layouts hide packaging bugs until users install:** As the PyPA `src/` layout guide documents, running `pytest` at the repository root puts the working directory on `sys.path`. Missing modules, broken console entry points, and excluded `py.typed` files pass unit tests in place and fail only after uploading to PyPI.
2. **Legacy metadata and config files fragment contributor workflows:** Scattering tool switches across `setup.py`, `setup.cfg`, `requirements-dev.txt`, `.flake8`, `.isort.cfg`, and `[tool.pytest.ini_options]` forces contributors to learn five formats and keeps deprecated license trove classifiers out of sync with legal notices.
3. **Unpinned resolution windows invite supply-chain compromises:** Incidents such as the late-2024 Ultralytics compromise ([PyPI Blog](https://blog.pypi.org/)) and the March and October 2026 LiteLLM compromises—where hijacked release automation injected `litellm_init.pth` to execute credential-stealing payloads whenever Python started—demonstrate why both package installation (`exclude-newer`, committed lockfile hashes) and publishing (`OIDC` without stored tokens) must be locked end to end.
4. **Separate CI scripts and slow Python linters erode local discipline:** When CI invokes tools differently from local developer environments or takes minutes to lint and type-check, engineers skip local verification and treat CI as a slow retry queue.

## Architecture and Lifecycle Overview

The `python` block anchors both single-package Python repositories (`size = python`) and polyglot virtual workspaces (`size = polyglot`) around shared manifests, local `mise` tasks, and a four-stage zero-SaaS CI pipeline:

```mermaid
flowchart LR
    cfg["pyproject.toml and uv.lock with 7-day cooldown"] --> qual["Stage 1 python-quality format lint ty security"]
    qual --> func["Stage 2 python-test TEST_CADENCE Sybil diff-cover"]
    func --> bld["Stage 3 python-build 4-layer artifact checks"]
    bld --> e2e["Stage 4 python-test-e2e installs exact wheel"]
    e2e --> rel["Release OIDC PEP 740 attestations and notices"]
```

Every layer executes the exact same `mise` tasks on developer laptops and inside GitHub Actions:

| Layer | Enforcing Task / Workflow | Design Responsibility |
| :--- | :--- | :--- |
| **Layout & Metadata** | `includes/python.jinja`, `validate-pyproject` | Places code under `src/<pkg>/` with `py.typed`, active `3.11`–`3.15` classifiers (post-3.10 EOL on `2026-10-01`), and PEP 639 `license` / `license-files`. |
| **Resolution & Locking** | `python:setup`, `python:lint`, Renovate | Commits `uv.lock`, isolates tools in PEP 735 `[dependency-groups]`, enforces `exclude-newer = "7 days"`, and runs offline `uv lock --check --offline`. |
| **Static Quality & Security** | `python:format`, `python:lint`, `python:types`, `python:security` | Unifies formatting and security linting in `ruff`, fast type checking in `ty`, workspace manifest checks in `validate-pyproject`, and runtime license allowlisting in `pip-licenses`. |
| **Verification & Coverage** | `python:test-*`, `python:test-docs`, `python:cov` | Runs Pytest 9 native `[tool.pytest]` (`strict = true`), `TEST_CADENCE` tiers, `Sybil` code-block tests, advisory PR `diff-cover` summaries, and opt-in `Hypothesis` profiles. |
| **Build & Release** | `python:build`, `python-test-e2e`, `release.yml` | Builds via `hatchling` + `gitversioned`, runs `twine`, `check-wheel-contents`, `pydistcheck`, isolated wheel CLI checks, Stage 4 wheel tests, and OIDC PEP 740 publishing. |

## Core Design Pillars

### 1. Declarative Layouts That Scale From Single Packages to Workspaces

A shared Jinja macro (`includes/python.jinja`) defines `[build-system]`, `[project]`, scripts, URLs, and packaging targets once, regardless of repository shape:

- **Rooted vs. polyglot workspaces:** Single-package Python projects keep source, tests, and `[project]` metadata in the root `pyproject.toml`. When combined with Rust extensions (`crates/python-ext`) or an HTTP API (`apps/api`), root `pyproject.toml` becomes a virtual `[tool.uv.workspace]` root anchoring one shared `uv.lock` and `.venv`, while `packages/python/pyproject.toml` holds the core library's distribution metadata.
- **Build backend + tag versioning:** `hatchling` pairs with `gitversioned` (`markurtz/git-versioned`) to derive PEP 440 versions dynamically from `v*` Git tags at build time—supported offline in source tarballs via `.git_archival.txt` (`export-subst` in `.gitattributes`) without bumping version strings in Git history.
- **Explicit sdist boundaries:** `[tool.hatch.build.targets.sdist]` uses a root-anchored `include` allowlist (`/src/`, `/tests/`, legal files) so example folders never leak into source archives. Because [Hatchling build rules](https://hatch.pypa.io/latest/config/build/) always pack `/.gitignore` even when excluded, `python:build` passes `--ignore unexpected-files` explicitly on sdists rather than pretending to exclude `.gitignore`.

### 2. Lockfile Integrity, 7-Day Cooldowns, and Runtime Notices

Dependency hygiene works continuously across authoring, code review, and release engineering without sending telemetry to external SaaS platforms:

- **One lockfile, structured groups:** Non-distributed tooling (`ruff`, `ty`, `pytest`, `zensical`, `marimo`) lives in standard PEP 735 `[dependency-groups]` rather than `[project.optional-dependencies]` or deprecated `uv.dev-dependencies`. Developers get a consistent toolchain through `default-groups = ["dev"]` synced with `uv sync --locked --all-extras`.
- **Aligned cooldowns and offline PR checks:** Both `[tool.uv] exclude-newer = "7 days"` in `pyproject.toml` and self-hosted Renovate's `minimumReleaseAge` in `.github/renovate.json5` (`7 days` for patches/minors, `14 days` for majors per [Renovate `pep621` docs](https://docs.renovatebot.com/modules/manager/pep621/)) buffer freshly compromised PyPI uploads, paired with resolved advisories in `uv` `0.13.4+` ([`astral-sh/uv` advisories](https://github.com/astral-sh/uv/security/advisories)). Locally and in PR CI, `python:lint` runs `uv lock --check --offline` so stale lockfiles fail in milliseconds with zero network access.
- **Minimal source `NOTICE` vs. generated runtime notices:** `license-files = ["LICENSE", "NOTICE"]` ships only legally required repository notices under PEP 639. Inside Stage 1 quality CI, `python:security` exports frozen runtime dependencies (`uv export --no-dev --all-extras`) and flags non-allowlisted licenses via `pip-licenses` without stalling builds on upstream metadata quirks; at release time, `release:notices` writes complete dependency texts to `THIRD_PARTY_LICENSES.txt`.

### 3. Single-Binary Rust Quality Gates and Explicit Exemptions

Consolidating formatting, linting, and type checking in [`ruff`](https://docs.astral.sh/ruff/rules/) and [`ty`](https://github.com/astral-sh/ty/releases) eliminates multi-tool config contradictions while preserving escape hatches for runtime frameworks and polyglot tooling:

1. **Formatting and lint harmony:** `ruff` replaces Flake8, Black, isort, pyupgrade, and Bandit (`S` security rules) with formatter-conflicting lint rules (`COM812`, `ISC001`) disabled, `docstring-code-format = true`, and `convention = "pep257"` without redundant `C`, `D203`, or `D213` selectors.
2. **Intentional runtime type-annotation retention:** `TC001`–`TC003` stay ignored globally because `pydantic` models and `typer` CLI commands inspect annotations at runtime; moving imports under `if TYPE_CHECKING:` would break model validation and CLI help generation.
3. **Whole-repo type checking + schema validation:** `python:types` checks source, tests, `conftest.py`, docs scripts, and workspace apps in one pass via `ty`, while `python:lint` validates root and all workspace `pyproject.toml` files through [`validate-pyproject`](https://pypi.org/project/validate-pyproject/) (`pypi:validate-pyproject` with `with = ["packaging"]` in `.config/mise/conf.d/python.toml` so `mise lock --check` remains lockable per [`mise`'s PyPI backend docs](https://github.com/jdx/mise/blob/main/docs/dev-tools/backends/pypi.md)).

### 4. Strict Test Gates, Multi-Layer Wheel Checks, and OIDC Attestations

Verification bridges source tests, documentation examples, and final built artifacts using `pytest` 9 native configuration and isolated CI stages:

- **Pytest 9 `strict = true` & docs-as-tests:** `[tool.pytest]` adopts [Pytest 9 native TOML](https://docs.pytest.org/en/stable/reference/customize.html) with `strict = true` (enabling strict markers, config, xfail, and parametrization IDs) and keeps `pytest>=9.0.3,<9.2` while `pytest-xdist` addresses its `loadgroup` regression. `python:test-docs` runs [`Sybil`](https://sybil.readthedocs.io/en/latest/) against README and `docs/` Python blocks with shared per-file state, and `fuzzing = true` wires `dev` vs. `ci` `Hypothesis` profiles.
- **Branch coverage without external uploaders:** [Coverage.py](https://coverage.readthedocs.io/en/latest/cmd.html) uses Python `3.14+`'s fast `sysmon` core with `branch = true`, posting advisory PR `diff-cover` Markdown tables directly to `$GITHUB_STEP_SUMMARY` while nightly trunk builds track `.coverage-baseline.json`.
- **Four post-build checks + Stage 4 wheel E2E:** Before publishing via `pypa/gh-action-pypi-publish` inside [`bullfrogsec/bullfrog`](https://github.com/bullfrogsec/bullfrog)-isolated workflows with `id-token: write` and automatic PEP 740 Sigstore attestations, `python:build` validates built archives with `twine check --strict`, `check-wheel-contents`, `pydistcheck`, and an isolated `--with dist/*.whl` CLI smoke run, then hands the exact artifact to `python-test-e2e` using safe Bash 3.2 glob arrays.

## Trade-Offs and Alternatives

| Choice Area | `python` Block Model | Notable Alternatives | Rationale & Trade-Off |
| :--- | :--- | :--- | :--- |
| **Environment & Lockfile** | [`uv`](https://docs.astral.sh/uv/) + `uv.lock` + PEP 735 | **Poetry `2.5`**, **PDM `2.23`**, or **PEP 751 `pylock.toml`** | Native `uv.lock` handles multi-package virtual workspaces cleanly; teams needing standard interchange can run `uv export --format pylock.toml` on demand. |
| **Build Backend** | `hatchling` + `gitversioned` + `.git_archival.txt` | **`uv_build`**, **`hatch-vcs`**, or **`flit_core`** | `uv_build` currently requires static `version` strings in `pyproject.toml`, whereas `hatchling` + `gitversioned` enables zero-commit tag releases shared with Cargo and npm workspaces; trades PyPA `hatch-vcs` familiarity for polyglot tag parity. |
| **Type Checker** | `ty` (single default) | **[`pyrefly`](https://github.com/facebook/pyrefly/releases)**, **[`basedpyright`](https://github.com/DetachHead/basedpyright/releases)**, or **[`mypy`](https://github.com/python/mypy)** | Unifies IDE, lint, and type checks under Astral's Rust toolchain (`uv`/`ruff`/`ty`) with zero fallback maintenance overhead; `ty` remains pre-1.0 beta (`0.0.x`) without third-party metaclass plugins. |
| **Linter & Validator** | `ruff` + `validate-pyproject` | **Flake8 + Black + isort + Bandit + Pylint** | Replaces five slower configs and runtime hooks with one Rust binary (`ruff`) plus schema checks (`validate-pyproject`); sacrifices Pylint's niche plugins in favor of consistency and speed. |
| **Docs & Packaging Gates** | `Sybil` + 4 artifact checks + Stage 4 wheel E2E | **`doctest`** + bare `uv build && twine check` | `Sybil` validates realistic multi-block Markdown snippets; `check-wheel-contents` and `pydistcheck` catch missing `py.typed` markers, bloated wheels, and broken sdists before release tags cut. |

> [!WARNING]
> **When to Adapt These Defaults**
> Projects that rely heavily on SQLAlchemy 2 or Pydantic [`mypy` plugins](https://github.com/pydantic/pydantic/blob/main/pyproject.toml), require 100% conformance on complex TypeVarTuple patterns (`pyrefly`), or prefer static committed version bumps (`uv_build`) should adjust `pyproject.toml` and `python:types` rather than working around `ty` with blanket `# type: ignore` comments. Preview `uv audit` and `malware-check` features remain intentionally deferred until Astral stabilizes them, with `osv-scanner` and `exclude-newer` covering `uv.lock` in the meantime.

## Adopting Externally and Extending Internally

### Adopting Outside `markurtz/hello-agentic`

You can apply the same Python packaging and quality discipline in any standalone project:

1. **Adopt `src/` layout + single `pyproject.toml`:** Move importable packages into `src/<pkg>/`, commit a `py.typed` marker, declare PEP 639 SPDX `license` / `license-files`, and move test/lint dependencies into PEP 735 `[dependency-groups]`.
2. **Harden dependency updates and CI installs:** Add `[tool.uv] exclude-newer = "7 days"` aligned with your update bot's cooldown, gate CI with `uv sync --locked` and local checks with `uv lock --check --offline`, and validate `pyproject.toml` with `validate-pyproject`.
3. **Gate releases on artifact checks and OIDC:** Run `twine check --strict`, `check-wheel-contents`, `pydistcheck`, and an isolated wheel import/CLI test before publishing via PyPI OIDC Trusted Publishing (`id-token: write`).

### Extending Internally in `markurtz/hello-agentic`

When tailoring a generated repository or adding new Python capabilities inside this template:

- **Adding workspace packages:** Add new member directories to `[tool.uv.workspace].members` in root `pyproject.toml`, keep `[project]` metadata valid via `python:lint`'s `validate-pyproject` loop, and propagate shared `LICENSE`/`NOTICE` copies through `repo:gen`.
- **Enabling fuzzing or compiled cores:** Set `fuzzing = true` at Copier init (or update answers) to enable `Hypothesis` `dev`/`ci` profiles, or enable `python-ext` / `api` to wire `maturin` and `FastAPI` members directly into the shared `uv.lock` and CI matrix.
- **Re-introducing a type-checker swap:** If a project needs `mypy` alongside `ty`, declare a `[[swap]]` entry in `blocks/python/block.toml` with a pinned `[dependency-groups]` group; `.github/workflows/weekly.yml` automatically picks up `[[swap]]` metadata and verifies it weekly.

## See Also and References

- **Related architecture & tooling guides:** [Python Runtime Patterns: Logging, Config, HTTP and CLI](python-runtime-patterns.md) · [Unified Interface: `mise.toml`, Tool Pinning, and Verbs](../tooling/mise-and-standard-verbs.md) · [Core Quality Stack: Format, Lint, Links, and Prose](../tooling/quality-formatting-and-linting-stack.md) · [Testing Architecture, Coverage, Matrix and Examples](../tooling/testing-strategy-and-examples.md) · [Licensing, REUSE 3.3, SPDX and `NOTICE`](../tooling/licensing-reuse-and-notices.md) · [End-to-End Supply-Chain Defense and SLSA](../tooling/supply-chain-defense-in-depth.md)
- **Related workflow & metadata guides:** [The Staged CI Pipeline and PR Gate](../workflows/ci-pipeline-and-pr-checks.md) · [Release Engineering and Trusted Publishing](../workflows/release-workflows.md) · [Dependency Automation, Cooldowns and Update Pipelines](../workflows/dependency-automation.md) · [Changelogs, Tag Versioning, and Project Metadata](../files/changelog-versioning-and-metadata.md)
- **Reference:** [Blocks Reference](../../reference/blocks.md) · [Verbs Reference](../../reference/verbs.md) · [Configuration Reference](../../reference/configuration.md)
