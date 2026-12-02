---
title: "The notebooks Block: Reactive marimo Notebooks"
description: "How markurtz/hello-agentic pairs plain-Python marimo reactive notebooks with fail-fast quality gates, helper-safe headless execution, federated ty LSP support, and declarative Altair visualizations."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# The `notebooks` Block: Reactive `marimo` Notebooks

Analytical notebooks in software repositories fail in predictable ways: interactive edits leave cells executed out of order with hidden global variables in memory, committed JSON `.ipynb` files embed output blobs that drown pull requests in binary noise, and separate ad-hoc Python environments drift silently from the package they import. Treating notebooks as plain-Python reactive modules governed by the same lockfile, linter, and CI pipeline as application code eliminates hidden execution state while keeping interactive visual exploration one command away.

- **Reactive DAG scripts replace `.ipynb` JSON blobs:** Notebooks written in [marimo](https://marimo.io) are valid `.py` files whose `@app.cell` functions form an explicit variable dependency graph, eliminating out-of-order state and producing clean line-by-line Git diffs.
- **Two-layer static quality and helper-safe execution:** Code style, imports, and security patterns run through Ruff alongside Python packages in Stage 1 CI, while `marimo check --strict --ignore-scripts` catches DAG cycles and duplicate bindings before Stage 2 runs real app modules top to bottom.
- **Locked environments, federated LSP, and declarative charts:** Dependencies (`marimo >= 0.25`, `altair >= 6.3`) resolve inside the repository's shared `uv.lock`, editor formatting and [`ty`](https://github.com/astral-sh/ty/releases) diagnostics align via `[tool.marimo.*]`, and reactive UI elements work cleanly over local packages or HTTP APIs.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Contributors, data scientists, and platform engineers seeking a clear overview of the reactive notebook model, the architectural trade-offs behind it, and how to adopt or extend it internally.
> - **Reference Surface:** `notebooks/{README.md,explore.py,stats.py}`, `examples/explore-stats/`, `pyproject.toml`, `.env.example`, `.vscode/extensions.json`, `.config/mise/{config.toml,conf.d/notebooks.toml}`, `blocks/notebooks/`, and `.github/workflows/ci.yml`.
> - **Standards & Specifications:** [PEP 723 Inline Script Metadata](https://peps.python.org/pep-0723/), [marimo Configuration](https://docs.marimo.io/guides/configuration/), [marimo Lint Rules](https://docs.marimo.io/guides/lint_rules/), [marimo Testing Guide](https://docs.marimo.io/guides/testing/), [marimo Language Servers](https://docs.marimo.io/guides/editor_features/language_server/), and empirical/CVE sources linked inline below.

## Why Imperative Notebooks Drift at Scale

Empirical software engineering research shows that notebook fragility is structural rather than merely disciplined teams forgetting to restart kernels:

1. **Out-of-order state destroys reproducibility:** In an empirical study of over `1.4M` GitHub Jupyter notebooks (`863,878` valid attempted executions), [Pimentel et al. (MSR 2019)](https://doi.org/10.1109/MSR.2019.00077) found that only **`24.11%`** ran top-to-bottom without errors, only **`4.03%`** reproduced their stored outputs, and **`36.35%`** of ordered notebooks had been executed out of order.
2. **Environment rot and JSON diff friction slow collaboration:** Observational studies ([Chattopadhyay et al., CHI 2020](https://doi.org/10.1145/3313831.3376729); [Wang et al., ICSE 2021](https://doi.org/10.1109/ICSE43902.2021.00144); [Quaranta et al., CSCW 2022](https://doi.org/10.1145/3512934)) highlight recurring failures from unpinned dependencies, monolithic cells, embedded base64/JSON payloads in `.ipynb` diffs, and missing automated tests.
3. **Interactive notebook servers carry real RCE exposure:** Because notebook servers evaluate Python expressions and render rich outputs, outdated pins or exposed listeners invite remote compromise. The `2026` vulnerability wave across Python notebook tooling — including unauthenticated PTY access in `marimo < 0.23.0` (`CVE-2026-39987` / [`GHSA-2679-6mx9-h9xc`](https://github.com/advisories/GHSA-2679-6mx9-h9xc), CVSS `9.8`), pre-execution MCP command injection on edit open in `marimo < 0.23.15` ([`CVE-2026-75149`](https://www.cve.org/CVERecord?id=CVE-2026-75149), CVSS `8.8`), and stored XSS / command-linker flaws in Jupyter ([`GHSA-fcw5-x6j4-ccmp`](https://github.com/advisories/GHSA-fcw5-x6j4-ccmp) and [`GHSA-mqcg-5x36-vfcg`](https://github.com/advisories/GHSA-mqcg-5x36-vfcg)) — makes minimum version floors and loopback-only binding essential defaults.

## Architecture and Lifecycle Overview

The `notebooks` block layers onto the Python workspace (`requires = ["python"]`) as a self-contained analytical surface verified across the same `mise` tasks locally and inside the zero-SaaS CI pipeline:

```mermaid
flowchart LR
    author["Author plain Python DAG apps in notebooks"] --> stage1["Stage 1 quality: Ruff, ty, security, and marimo check"]
    stage1 --> gate1["ubuntu-slim stage-quality barrier"]
    gate1 --> stage2["Stage 2 functional: headless app.run execution"]
    stage2 --> reuse["Optional API_URL data fetch or PEP 723 example runs"]
```

Every layer separates authoring convenience, static correctness, runtime safety, and repository hygiene cleanly:

| Layer | Key Files & Tasks | Architectural Responsibility |
| :--- | :--- | :--- |
| **Plain-Python Reactive Apps** | `notebooks/{explore,stats}.py`, `examples/explore-stats/notebook.py`, `notebooks:serve`, `notebooks:run` | Stores notebooks as valid Python modules (`marimo.App`), exposing edit mode (`marimo edit`), read-only app viewing (`marimo run`), and standalone PEP 723 execution. |
| **Two-Layer Static Quality** | `pyproject.toml`, `blocks/python/ci/quality.yml.jinja`, `notebooks:lint` | Triggers `python-quality` on notebook changes to run Ruff (format, lint, Bandit `S` rules), `ty`, `python:security`, and `marimo check --strict --ignore-scripts` together in Stage 1. |
| **Helper-Safe Headless Execution** | `blocks/notebooks/mise.toml.jinja`, `blocks/notebooks/ci/functional.yml.jinja`, `notebooks:test-int` | Runs `python <notebook>` in Stage 2 (`notebooks-test`) strictly on files declaring `app = marimo.App(`, letting shared helper `.py` modules live alongside notebooks safely. |
| **Environment, Editor & LSP** | `pyproject.toml` (`[dependency-groups]`, `[tool.marimo.*]`), `blocks/notebooks/block.toml`, `.gitignore` | Locks `marimo >= 0.25` and `altair >= 6.3` in `uv.lock`, sets `line_length = 88`, wires `uv` and `ty` LSP diagnostics, recommends `marimo-team.vscode-marimo`, and scopes `__marimo__/` cleanly. |
| **Charts & Service Integration** | `notebooks/stats.py`, `blocks/notebooks/env.example.jinja`, `.env.example` | Pairs bidirectional `mo.ui.altair_chart` UI specs with direct package imports or optional `API_URL` calls documented only when the `api` block is active. |

## Core Design Pillars

### 1. Reactive Pure-Python DAGs and Standalone PEP 723 Examples

Each notebook in `notebooks/` is an ordinary Python module decorated with `app = marimo.App(width="medium")` and `@app.cell` functions. Instead of recording mutable cell execution numbers inside JSON metadata, `marimo` builds a deterministic directed acyclic graph from each cell's parameters (reads) and `return` tuple (writes): editing an upstream definition automatically re-runs dependents interactively, and running `if __name__ == "__main__": app.run()` executes the entire graph in topological order from top to bottom.

Repositories distinguish between **project notebooks** and **portable examples**:

- **Project notebooks (`notebooks/`):** Depend on the repository's shared environment via the `notebooks` dependency group in `pyproject.toml`, importing first-party packages cleanly across both single-package layouts and multi-package `uv` workspaces (`--all-packages`). Interactive authoring runs via `mise run notebooks:serve` (`marimo edit`), while read-only sharing uses `mise run notebooks:run` (`marimo run`).
- **Standalone examples (`examples/explore-stats/notebook.py`):** Embed inline `# /// script` headers specifying `requires-python` and `dependencies`, allowing any contributor to run or edit a showcase in an isolated transient environment (`uv run --quiet python notebook.py` or `marimo edit --sandbox`). Both starter demos (`notebooks/stats.py` and `examples/explore-stats/notebook.py`) carry `hello-agentic:demo` markers so `mise run hello-agentic:strip` clears showcase material cleanly when initializing a new product repo.

### 2. Two-Layer Static Quality and Helper-Safe Execution

Neither general Python linters nor notebook graph checkers cover every failure mode on their own, so static verification composes two complementary tools in Stage 1 (`python-quality`):

1. **Structural DAG linting (`notebooks:lint`):** Runs `marimo check --strict --ignore-scripts` over both `notebooks/` and standalone `examples/*/notebook.py` files (using empty-safe Bash 3.2 path discovery so stripping demo notebooks never breaks lint). `--strict` promotes breaking invariants (`MB001` unparsable cells, `MB002` duplicate variable definitions across cells, `MB003` dependency cycles, `MF*` serialization format checks, and `MR*` runtime hazards) to hard CI failures, while `--ignore-scripts` allows plain utility Python modules inside `notebooks/` without false errors.
2. **Code style & security linting ([`ruff`](https://docs.astral.sh/ruff/)):** Because every `@app.cell` function is named `_`, receives dependencies via untyped cell parameters, and often yields its visual output via a trailing bare expression or empty `return`, `[tool.ruff.lint.extend-per-file-ignores]` suppresses noisy false positives (`INP001`, `ANN`, `D103`, `B018`, `F811`, `PLC0415`, `PLR1711`) on `{notebooks/**/*.py,examples/**/notebook.py}` while keeping `S` security rules and formatting (`88` chars) active. Adding `"notebooks"` directly to `python-quality`'s trigger list guarantees notebook-only pull requests fail fast inside `stage-quality` with zero duplicate runner startup or external SaaS dependencies.
3. **Selective headless integration execution (`notebooks:test-int`):** Stage 2 (`notebooks-test`) scans `notebooks/` sorted deterministically and runs `uv run` only on files matching `app = marimo.App(`. Plain helper modules imported by notebooks remain importable without requiring fake CLI entrypoints, while any assertion or runtime exception inside an executed cell fails the job cleanly.

### 3. Lockfile Pinning, Federated LSP, and Clean Block Boundaries

Environment consistency and developer experience extend directly from existing repository standards:

- **Locked, cooldown-protected dependencies:** Rather than installing floating global CLI binaries in `.config/mise/conf.d/notebooks.toml`, `marimo>=0.25,<0.26` and `altair>=6.3,<7` live inside PEP 735 `[dependency-groups]` included by `dev` and pinned in `uv.lock` under a 7-day `exclude-newer` window. Keeping a pre-1.0 upper minor bound (`<0.26`) stays well above the `0.23.0` / `0.23.15` security patches while allowing intentional minor upgrades (including [`0.25.2`](https://github.com/marimo-team/marimo/releases/tag/0.25.2)'s Python `3.15` support and decoupled sandbox startup) via scheduled lockfile updates.
- **Editor formatting and federated `ty` LSP diagnostics:** Because raw `@app.cell def _(...)` signatures omit cross-cell global context for standard CLI type-checking, `[tool.ty.src]` excludes `notebooks/` by default while `[tool.marimo.*]` tables in `pyproject.toml` configure `formatting.line_length = 88` (matching Ruff), `package_management.manager = "uv"`, `diagnostics.enabled = true`, and `[tool.marimo.language_servers.ty]` (`enabled = true`). Coupled with the `marimo-team.vscode-marimo` recommendation in `blocks/notebooks/block.toml` (merged conditionally into `.vscode/extensions.json`), authors receive live cross-cell type checking and consistent save formatting automatically.
- **Strict block scoping for `.gitignore` and `.env.example`:** Runtime notebook caches (`__marimo__/` and `/notebooks/__marimo__/`) belong strictly to the `notebooks` block's `ignore` list rather than polluting core templates across non-Python repos, and `API_URL` documentation (`blocks/notebooks/env.example.jinja`) renders into `.env.example` only when both `notebooks` and `api` are enabled.

### 4. Declarative Visualization and Local Server Hygiene

Starter visualizations use declarative Vega-Altair `6.x` (`mo.ui.altair_chart`), verified in [`vega/altair`](https://github.com/vega/altair) for Vega-Lite 6 rendering and Narwhals dataframe interoperability (supporting Polars, DuckDB, PyArrow, and pandas without forcing a heavy dataframe dependency on starter repos). When the `api` block is active, `notebooks/stats.py` reads `API_URL` cleanly and falls back to direct in-process Python calls otherwise. Local edit servers launched via `notebooks:serve` and `notebooks:run` remain strictly local developer workflows rather than internet-exposed production endpoints.

## Trade-Offs and Alternatives

No single notebook format fits every team; plain-Python reactive notebooks trade Jupyter's cloud familiarity for deterministic software engineering invariants:

| Pattern | Storage & Diffs | Execution Guarantees | Tooling & CI Fit | Weaknesses / Best Fit |
| :--- | :--- | :--- | :--- | :--- |
| **`marimo` `.py` DAGs** *(this block)* | Plain Python files; zero output payloads | Deterministic reactive DAG + topological `app.run()` | Native `ruff`, `marimo check --strict`, `ty` LSP, `uv.lock` | One definition per variable across cells; smaller Colab ecosystem; ideal for engineering repos alongside packages and APIs. |
| **Hardened JupyterLab (`.ipynb`)** | [`nbformat` `4.5`](https://pypi.org/project/nbformat/) JSON with cell IDs | Imperative cell execution order | Ruff `.ipynb` linting, [`nbstripout --verify`](https://github.com/kynan/nbstripout), [`nbdime`](https://github.com/jupyter/nbdime), `pytest-nbmake` | Hidden out-of-order interactive state and JSON merge risk unless hooks stay strictly enforced; best for ML teams sharing Colab artifacts. |
| **Jupytext Paired Notebooks** | Percent `.py` or MyST `.md` synced with `.ipynb` | Standard Jupyter imperative kernel | Standard Python linters on `.py` + [Jupytext](https://jupytext.readthedocs.io/) pre-commit hooks | Two-file drift if contributors save `.ipynb` without hooks; no structural DAG guarantees; best for migrating existing `.ipynb` corpora. |
| **Sphinx-Gallery (`.py` -> `.ipynb`)** | 100% standard `.py` scripts | Top-down execution at docs build time | Full static analysis and type checking natively | Zero interactive reactive widgets during authoring and coupled to Sphinx ([`scikit-learn`](https://github.com/scikit-learn/scikit-learn/blob/main/pyproject.toml) pattern); best for docs galleries. |
| **Quarto (`.qmd`) & `nbdev`** | Multi-language `.qmd` Markdown or `nbdev` `.ipynb` | Top-down render or `nbdev_test` | Quarto + Deno runtime or `nbdev` hooks ([`AnswerDotAI/nbdev`](https://github.com/AnswerDotAI/nbdev/blob/main/pyproject.toml)) | Separate publishing runtime (`Quarto`) or replaces `src/` + `hatchling` (`nbdev`); best for multi-language publishing or notebook-first libraries. |

For plotting inside `marimo`, **Altair** optimizes tabular statistical exploration and built-in chart-to-Python selection signals cleanly up to Altair's `5,000`-row inline JSON limit, whereas **VegaFusion** scales Altair server-side transforms cleanly over larger tables, **Plotly** (`mo.ui.plotly`) handles 3D and geospatial surfaces, and **Matplotlib** (`mo.ui.matplotlib`) fits static publication figures.

> [!WARNING]
> **When to Adapt These Defaults**
> Teams collaborating primarily via hosted Colab runtimes, multi-language R/Julia notebooks (`Quarto`), or existing `.ipynb` experiment logs should keep hardened `.ipynb` workflows (`nbstripout --verify` + `pytest-nbmake` + Ruff `.ipynb`) instead of converting cells to single-assignment reactive DAGs. Even within `marimo`, do **not** assume pure-Python notebooks export universally to WebAssembly (`marimo export html-wasm`): compiling compiled Rust bindings (`python-ext`) or calling local FastAPI endpoints (`API_URL`) violates Pyodide/WASM constraints (`MW003`).

## Adopting Externally and Extending Internally

### Adopting Outside `markurtz/hello-agentic`

You can apply this reactive notebook architecture incrementally in any existing Python project:

1. **Isolate notebook dependencies and editor settings:** Add a PEP 735 `[dependency-groups] notebooks = ["marimo>=0.25,<0.26", "altair>=6.3,<7"]` group to `pyproject.toml`, configure `[tool.marimo.formatting] line_length = 88`, `[tool.marimo.package_management] manager = "uv"`, and `[tool.marimo.language_servers.ty] enabled = true`, and add Ruff `per-file-ignores` for your notebook directory.
2. **Enforce two-layer CI checks:** Add `marimo check --strict --ignore-scripts <notebooks>` alongside `ruff format --check` and `ruff check` in your fast quality stage, and run headless `python <notebook>` over files matching `app = marimo.App(` in integration CI.
3. **Keep notebooks thin over reusable packages:** Place domain logic inside your importable `src/` package (or helper modules checked alongside notebooks) so unit tests verify core algorithms cleanly while notebooks orchestrate interactive parameters and charts.

### Extending Internally in `markurtz/hello-agentic`

When tailoring a generated repository or adding new interactive analytical workflows:

- **Scaling charts and alternative plotters:** Add `vegafusion` (when >5,000 rows exceed Altair's inline JSON limit without changing notebook code), `plotly`, or `matplotlib` to the `[dependency-groups] notebooks` list in `pyproject.toml` and refresh `uv.lock` with `uv lock`.
- **Adding `test_*` cells inside notebooks:** Keep fast smoke assertions in top-level cells so `notebooks:test-int` validates them automatically via `app.run()`, or invoke `uv run pytest notebooks/` manually on notebooks written with `test_*` functions (marimo discovers test cells and `@pytest.fixture` cells natively).
- **Enabling browser WASM exports (`html-wasm`):** For pure-Python `size = python` repos with no native C/Rust dependencies (`python-ext`) or live `API_URL` calls, check WebAssembly rules with `uv run marimo check --strict --include-wasm` and publish read-only exports via `marimo export html-wasm --mode run notebooks -o site/notebooks`.

## See Also

- [The `python` Block: Packaging and Quality Gates](python.md)
- [The `docs` Block: Zensical, Diátaxis, and Modules](docs.md)
- [The `web` Block: Static Frontends, Accessibility, and Budgets](web.md)
- [The Staged CI Pipeline and PR Gate](../workflows/ci-pipeline-and-pr-checks.md)
- [Core Quality Stack: Format, Lint, Links, and Prose](../tooling/quality-formatting-and-linting-stack.md)
- [Local DX: Git Hooks, Editor, Git Hygiene, and Dev Containers](../tooling/git-hooks-editor-and-devcontainer.md)
- [Testing Architecture, Coverage, Matrix and Examples](../tooling/testing-strategy-and-examples.md)
- [Blocks Reference](../../reference/blocks.md) · [Verbs Reference](../../reference/verbs.md)
