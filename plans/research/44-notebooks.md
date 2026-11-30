<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T44` — The `notebooks` Block: Reactive `marimo` Notebooks

- **Task ID:** `T44` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/blocks/notebooks.md`
- **Priority / Scope:** `P4` · `Blk`
- **Current Stage:** `Reconcile` *(Stages A and B complete; awaiting maintainer sign-off before Stage C/D)*
- **Implementor:** `Antigravity`
- **Reviewer / Decision Sign-Off:** `Pending`

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

Software and data-science teams using notebooks inside version-controlled repositories converge on five practices to eliminate hidden execution state, noisy diffs, and environment drift:

- **Reactive DAG execution and plain-Python storage over `.ipynb` JSON blobs:** Large-scale empirical studies ([Pimentel et al., MSR 2019](https://doi.org/10.1109/MSR.2019.00077); [Chattopadhyay et al., CHI 2020](https://doi.org/10.1145/3313831.3376729)) established that traditional imperative notebooks fail to reproduce at scale because cells can be edited or run out of order and output payloads pollute diffs. Reactive Python notebooks ([marimo](https://marimo.io)) enforce a directed acyclic graph (DAG) over `@app.cell` functions, store notebooks as plain `.py` scripts, and execute cells in deterministic topological order without storing serialized output blobs in Git.
- **Two-layer static quality gating (`marimo check` + `ruff`):** Standard Python linters check syntax, formatting, imports, and security patterns (`S` rules), whereas [`marimo check`](https://docs.marimo.io/guides/lint_rules/) checks notebook-specific structural invariants: breaking graph errors (`MB001`–`MB005`), runtime pitfalls (`MR001`–`MR004`), formatting/serialization conventions (`MF001`–`MF006`), and optional WebAssembly compatibility (`MW001`–`MW003`). Because `@app.cell` functions are named `_`, use arguments as cell dependencies, and end with expression outputs or bare `return`, Ruff needs scoped `per-file-ignores` (`F811`, `B018`, `D103`, `ANN`, `PLC0415`, `PLR1711`) on notebook paths so both linters reinforce each other without false positives.
- **Headless CI execution and `pytest` verification:** [marimo's testing guide](https://docs.marimo.io/guides/testing/) supports two complementary verification patterns: running `python <notebook>.py` (via `if __name__ == "__main__": app.run()`) to execute the DAG topologically and fail on raised exceptions/assertions, and running `pytest <notebook>.py` to discover and run `test_*` functions, `Test*` classes, and `@pytest.fixture` cells directly.
- **Project lockfiles for repo notebooks vs. PEP 723 inline metadata for standalone examples:** Repo-scoped analytical notebooks belong in a dedicated dependency group inside `pyproject.toml` locked by `uv.lock` so CI and local editors run identical versions, whereas standalone shareable notebooks and tutorials embed `# /// script` PEP 723 metadata for `uv run` / `marimo edit --sandbox` portability. Project-level editor, formatting (`line_length`), package-manager, and LSP diagnostics settings belong under `[tool.marimo.*]` in [`pyproject.toml`](https://docs.marimo.io/guides/configuration/).
- **Declarative, dataframe-agnostic reactive visualization and server security:** Pairing `marimo` (`mo.ui.altair_chart`) with declarative Vega-Altair `6.x` (and Narwhals for dataframe interoperability without forcing pandas) enables bidirectional chart selection without bespoke frontend callbacks, scaling to larger tables via VegaFusion when needed. Because notebook servers execute local Python code and expose interactive endpoints, teams must keep pins above critical 2026 RCE releases (`marimo >= 0.23.15`), bind edit servers locally, and never commit untrusted third-party notebooks or rendered HTML outputs without sanitization.

### Authoritative Specifications, Standards & Current Tool State (`2026-11-24`)

#### Current State of Repository Tooling (Versions, Defaults & Deprecations)

| Tool / Spec | Repo Pin / Usage | Latest Verified (`2026-11-24`) | Status / Deprecations / Key Notes |
| :--- | :--- | :--- | :--- |
| **`marimo`** | `marimo>=0.25,<0.26` (`__generated_with = "0.25.2"`) | [`v0.25.2`](https://github.com/marimo-team/marimo/releases/tag/0.25.2) (`2026-10-19`) | Active; pre-1.0. `0.25.x` added Python 3.15 support, reworked sandbox lifecycle decoupling editor boot from `uv`/Pixi kernel setup, Pixi sandbox backend, GeoJSON/GeoParquet downloads, and persistent expanded outputs. No deprecations affecting repo usage. |
| **`altair` (Vega-Altair)** | `altair>=6.3,<7` | `v6.3.0` (`2026-09-14`) | Active. Compiles against Vega-Lite 6, uses Narwhals for dataframe-agnostic input, provides thread-safe chart specs, and dropped Python 3.10 (matching repo's `>=3.11` floor). No deprecations affecting repo usage. |
| **`ruff`** | `ruff>=0.17,<1` | Active (`0.17.x`) | Formats and lints `.py` marimo files (with per-file ignores) and natively supports `.ipynb` files directly without `nbQA`. |
| **`ty` & `marimo-team.vscode-marimo`** | `ty>=0.0.107` (excludes `notebooks/` in `[tool.ty.src]`) | Active (`2026-11`) | [marimo LSP docs](https://docs.marimo.io/guides/editor_features/language_server/) natively support `[tool.marimo.language_servers.ty]` and `basedpyright`/`pylsp`; `marimo-team.vscode-marimo` is the official VS Code/Cursor extension. Naive CLI `ty` on raw `@app.cell def _(...)` cells still faces cross-cell type-propagation gaps without LSP middleware. |
| **PEP 723 (Inline Script Metadata)** | Used in `examples/explore-stats/notebook.py` | Accepted Python Packaging Standard | `# /// script` header declares `requires-python` and `dependencies` for `uv run` and `marimo` `--sandbox` execution. |

#### Adjacent Notebook & Publishing Standards

- **`nbformat` 4.5 (Jupyter `.ipynb` schema):** Canonical JSON notebook schema adding unique per-cell IDs (`1`–`64` alphanumeric/`-`/`_` characters) for reliable cell tracking across JupyterLab, VS Code, and Colab; the `nbformat` Python package sits at `5.10.x` (`5.10.0` March 2024 / `5.10.4` April 2024).
- **JupyterLab `4.6.6` (`2026-11-06`), Jupytext `1.19.x` (`2026`), `nbstripout 0.9.1` (`2026-02-21`), `nbdime 4.0.4` (`2026-02-10`), `pytest-nbmake 1.5.5`:** Modernized `.ipynb` ecosystem. `nbstripout 0.9.1` moved config to `pyproject.toml` and added `--verify` for CI output-stripping checks; `pytest-nbmake` (`pytest --nbmake -n=auto`) supersedes legacy `nbval` for headless CI execution of `.ipynb` files.
- **Quarto `1.11.x` (`2026-11`):** Multi-language literate publishing (`.qmd` and `.ipynb`) bundling Deno `2.9.8` for security, with Posit announcing early roadmap plans for a Rust-based Quarto 2 rewrite.

### Common Production Setups & Trade-Off Patterns

| Approach / Pattern | Strengths (Strongest Case For It) | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **Reactive pure-Python `marimo` notebooks + `uv` group** *(this repo)* | Plain `.py` files produce clean Git diffs and work with Ruff; reactive DAG eliminates out-of-order hidden state (`MB002`/`MB003`); runs headless via `app.run()` or `pytest`. | One-variable-per-notebook uniqueness rule breaks copy-pasted Jupyter habits (`temp = ...` across cells); smaller third-party cloud/Colab ecosystem than `.ipynb`; anonymous `def _(...)` cells require LSP middleware for type checking. | Engineering and data-science repos treating notebooks as tested, versioned code alongside packages and services. |
| **JupyterLab (`.ipynb`) + `nbstripout` + `nbdime` + `pytest-nbmake` + Ruff `.ipynb`** | Universal ecosystem support (Colab, SageMaker, VS Code, multi-language kernels); Ruff now lints/formats `.ipynb` natively; `nbstripout --verify` and `pytest-nbmake` enforce clean commits and execution in CI. | Imperative cell execution still permits hidden state (`madforhooks` execution-order checks only catch non-monotonic numbers, not edited cells); JSON structure causes merge conflicts without `nbdime` drivers. | ML research, multi-kernel teams, or workflows sharing notebooks with Colab/cloud Jupyter platforms. |
| **Jupytext paired notebooks (`.py` percent / MyST `.md` + `.ipynb`)** | Keeps clean `.py`/`.md` diffs in Git while allowing authors to open and run `.ipynb` natively in JupyterLab or VS Code with zero reactive-DAG rewrite. | Dual-file sync drift if contributors edit `.ipynb` without running Jupytext hooks; no structural DAG enforcement against out-of-order state. | Teams migrating existing `.ipynb` corpora who want readable Git diffs without changing notebook runtime semantics. |
| **Sphinx-Gallery (`.py` scripts -> HTML + generated `.ipynb`)** | Committed source is 100% standard Python checked by every linter and type checker; generates downloadable executed `.ipynb` and Binder links at docs build time (`scikit-learn`). | No interactive reactive UI widgets during authoring; tightly coupled to Sphinx documentation builds. | Library documentation galleries and API tutorials rather than exploratory data apps. |
| **Quarto (`.qmd`) & `nbdev` (literate `.ipynb`)** | Quarto excels at multi-language (Python/R/Julia) books, PDFs, Typst, and websites; `nbdev` turns notebooks into packages, docs, and tests (`nbdev_clean`, `nbdev_test`). | Extra runtime/CLI stack (`quarto` + Deno; `nbdev` conventions overtake standard `src/` layout and `hatchling` packaging). | Scientific publishing (`Quarto`) or teams committed to notebook-first library authoring (`nbdev`). |
| **Plotting in `marimo`: `altair` (`mo.ui.altair_chart`) vs. `plotly` / `matplotlib`** | Altair compiles to declarative Vega-Lite JSON with zero pandas requirement (via Narwhals) and automatic point/interval selections back to Python; VegaFusion pushes transforms to Rust when >5,000 rows. | Altair's default 5,000-row inline data cap requires VegaFusion for large datasets; Plotly (`mo.ui.plotly`) handles 3D/geo maps more natively; Matplotlib (`mo.ui.matplotlib`) suits custom scientific plots. | Interactive tabular/statistical exploration (`Altair`); 3D/scientific figures (`Plotly` / `Matplotlib`). |

Historical note: Reactive notebook design in Python builds on prior reactive environments such as Pluto.jl in Julia, which constructs cell dependency graphs and manages per-notebook package reproducibility natively.

### Open-Source Repository Benchmarks (Verified `2026-11-24`)

Seven actively maintained open-source repositories were examined across their live configuration, hook, and CI workflow files:

1. **[`marimo-team/marimo`](https://github.com/marimo-team/marimo):** Root `pyproject.toml` configures Ruff with explicit `per-file-ignores` for test/script paths (`T201`, `D`, `ANN201`/`ANN202`); `marimo/_config/config.py` defines `FormattingConfig` (`line_length: int`, default `88`); `.gitignore` ignores `marimo/_static/` because `marimo` builds its own frontend assets there; CI workflows run `pytest`, UI playbooks, and `marimo` checks.
2. **[`marimo-team/marimo-gh-pages-template`](https://github.com/marimo-team/marimo-gh-pages-template):** Separates editable notebooks (`notebooks/` exported with `marimo export html-wasm --mode edit`) from read-only apps (`apps/` exported with `--mode run`), builds `_site/` via a `uv`-run `.github/scripts/build.py` and Jinja2 template, and deploys via `.github/workflows/deploy.yml`.
3. **[`marimo-team/examples`](https://github.com/marimo-team/examples):** Organizes self-contained PEP 723 `--sandbox` notebooks with `[tool.pytest.ini_options]` (`pythonpath = ["."]`) in `pyproject.toml` and automated smoke-test and workflow-lint CI checks under `.github/workflows/`.
4. **[`pymc-devs/pymc-examples`](https://github.com/pymc-devs/pymc-examples):** Uses `.pre-commit-config.yaml` with `black-jupyter`, `nbQA` (`nbqa-isort`, `nbqa-pyupgrade`), `jupytext` (`--from ipynb --to .myst.md:myst`), and `madforhooks` (`check-execution-order --strict`) to govern `.ipynb` notebooks built into Sphinx + `myst-nb`.
5. **[`scikit-learn/scikit-learn`](https://github.com/scikit-learn/scikit-learn/blob/main/pyproject.toml):** Commits all examples as plain `.py` scripts (`examples/`) and configures `sphinx_gallery_conf` in `doc/conf.py` to execute scripts during docs builds and emit `.ipynb` downloads as build artifacts rather than committed sources.
6. **[`AnswerDotAI/nbdev`](https://github.com/AnswerDotAI/nbdev/blob/main/pyproject.toml):** Configures `[tool.nbdev]` in `pyproject.toml` and enforces `.ipynb` hygiene via `nbdev_clean`, `nbdev_test`, and `nbdev-install-hooks` (or pre-commit `nbdev-clean`/`nbdev-export` hooks).
7. **[`vega/altair`](https://github.com/vega/altair):** Configures `pyproject.toml` around lightweight dataframe interoperability (`narwhals`) and optional server-side scaling (`vegafusion`), paired with Sphinx gallery builds and notebook examples.

### Failure Modes, Incidents & Empirical Evidence

- **Empirical reproducibility collapse in imperative notebooks ([Pimentel et al., MSR 2019](https://doi.org/10.1109/MSR.2019.00077)):** Out of `863,878` valid attempted executions from over `1.4M` GitHub Jupyter notebooks, only **`24.11%`** ran top-to-bottom without errors, only **`4.03%`** reproduced the exact stored outputs, and **`36.35%`** of notebooks with an unambiguous linear order had been executed out-of-order.
- **Notebook engineering pain points & environment rot ([Chattopadhyay et al., CHI 2020](https://doi.org/10.1145/3313831.3376729); [Wang et al., ICSE 2021](https://doi.org/10.1109/ICSE43902.2021.00144); [Quaranta et al., CSCW 2022](https://doi.org/10.1145/3512934)):** Empirical studies document recurring failures in dependency restoration, hidden global state, unreadable JSON diffs, lack of modular testing, and collaboration friction unless notebooks live in locked environments with automated CI execution.
- **`marimo` 2025–2026 security advisories:**
  - **`CVE-2026-39987` / `GHSA-2679-6mx9-h9xc` (Published `2026-04-08`, Critical — CVSS v4.0 `9.3` / v3.1 `9.8`):** `marimo < 0.23.0` failed to call authentication validation on `/terminal/ws`, granting unauthenticated attackers an interactive PTY shell; exploited in the wild within hours of disclosure (fixed in `0.23.0`).
  - **`CVE-2026-75149` (Published `2026-08-19`, High — CVSS v4.0 `8.7` / v3.1 `8.8`):** `marimo < 0.23.15` executed attacker-controlled MCP server `command` entries embedded in notebook metadata immediately when opened in edit mode, before any cell ran (fixed in `0.23.15`).
  - **`GHSA-xjv7-6w92-42r7` (Published `2025-10-01`, Moderate):** `marimo` proxy abuse via `/mpl/{port}/` request handling.
- **Jupyter 2026 security advisories:**
  - **`CVE-2026-44727` / `GHSA-fcw5-x6j4-ccmp` (GHSA `2026-06-18` / CVE `2026-06-22`, Critical — CVSS `9.3`):** Jupyter Server `< 2.20.0` lacked a `sandbox` Content-Security-Policy directive in `NbconvertFileHandler` / `NbconvertPostHandler`, allowing stored XSS via notebook `display_data` HTML payloads.
  - **`CVE-2026-42557` / `GHSA-mqcg-5x36-vfcg` (GHSA `2026-05-06` / CVE `2026-05-13`):** JupyterLab HTML sanitizer interaction with `CommandLinker` allowed untrusted HTML buttons inside notebook cells to invoke privileged internal commands on click.

### What Changed in the Last 12 Months (`2025-11-24` – `2026-11-24`)

1. **`marimo` `0.23.x` -> `0.25.2` (`2026-10-19`):** Added Python 3.15 support, reworked sandbox architecture decoupling editor startup from `uv`/Pixi kernel provisioning, Pixi sandbox backend, GeoJSON/GeoParquet exports, persistent expanded outputs, `marimo check` rule categories (`MB`/`MR`/`MF`/`MW`), and federated `ty` LSP integration.
2. **Notebook runtime & metadata RCE wave (`2026-04` – `2026-08`):** `CVE-2026-39987` (unauthenticated terminal WebSocket) and `CVE-2026-75149` (pre-execution MCP subprocess injection on edit open) in `marimo`, alongside `CVE-2026-44727` and `CVE-2026-42557` in Jupyter, reinforced strict minimum version floors (`marimo >= 0.23.15`) and local-only edit exposure.
3. **Ecosystem upgrades (`2026`):** `altair 6.3.0` (`2026-09-14`) dropped Python 3.10 and refined Vega-Lite 6 + Narwhals support; `JupyterLab 4.6.6` (`2026-11-06`), `nbstripout 0.9.1` (`2026-02-21`, `pyproject.toml` + `--verify`), `nbdime 4.0.4` (`2026-02-10`), `Jupytext 1.19.x` (`2026`), and `Quarto 1.11.x` (`2026-11` + Quarto 2 Rust roadmap) modernized the `.ipynb` and literate-publishing alternatives.

### Verified Primary Sources & General References

| Source / Spec | Type | Version / Date | Accessed | URL | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `marimo-team/marimo` Release `0.25.2` | Release Notes | `0.25.2` (`2026-10-19`) | `2026-11-24` | `https://github.com/marimo-team/marimo/releases/tag/0.25.2` | Python 3.15, revamped sandbox & Pixi, GeoJSON/GeoParquet exports, expanded outputs |
| `marimo` Official Site & Docs | Official Docs | `2026` | `2026-11-24` | `https://marimo.io` | Plain-Python reactive notebook model |
| `marimo` Lint Rules Guide | Official Docs | `2026` | `2026-11-24` | `https://docs.marimo.io/guides/lint_rules/` | `marimo check` rules (`MB001`–`MB005`, `MR001`–`MR004`, `MF001`–`MF006`), `--strict`, `--fix`, `--unsafe-fixes`, `--ignore-scripts` |
| `marimo` Testing Guide | Official Docs | `2026` | `2026-11-24` | `https://docs.marimo.io/guides/testing/` | Headless script execution (`app.run()`), `pytest` test-cell discovery, `doctest` |
| `marimo` Configuration & `pyproject.toml` Guides | Official Docs | `2026` | `2026-11-24` | `https://docs.marimo.io/guides/configuration/` | `[tool.marimo.*]` tables (`formatting.line_length = 88`, `runtime`, `save`, `package_management`, `diagnostics`) |
| `marimo` Language Servers Guide | Official Docs | `2026` | `2026-11-24` | `https://docs.marimo.io/guides/editor_features/language_server/` | Federated LSP architecture supporting `ty`, `basedpyright`, and `pylsp` |
| Ruff Documentation | Official Docs | `2026` | `2026-11-24` | `https://docs.astral.sh/ruff/` | Default line length `88`, `per-file-ignores`, native `.ipynb` formatting/linting |
| `vega/altair` GitHub Repository | Source / Releases | `6.3.0` (`2026-09-14`) | `2026-11-24` | `https://github.com/vega/altair` | Altair 6 Vega-Lite 6 compilation, Narwhals, VegaFusion scaling, Python `>=3.11` |
| Pimentel et al. (MSR 2019) | Empirical Study | `2019` | `2026-11-24` | `https://doi.org/10.1109/MSR.2019.00077` | `863,878` executions: `24.11%` ran cleanly, `4.03%` reproduced outputs, `36.35%` out-of-order |
| Chattopadhyay et al. (CHI 2020) | Empirical Study | `2020` | `2026-11-24` | `https://doi.org/10.1145/3313831.3376729` | Computational notebook pain points (hidden state, versioning, testing, refactoring) |
| Wang et al. (ICSE 2021) | Empirical Study | `2021` | `2026-11-24` | `https://doi.org/10.1109/ICSE43902.2021.00144` | Dependency/environment restoration failures in Jupyter notebooks |
| Quaranta et al. (CSCW 2022) | Empirical Study | `2022` | `2026-11-24` | `https://doi.org/10.1145/3512934` | Collaborative notebook engineering best practices |
| `CVE-2026-39987` / `GHSA-2679-6mx9-h9xc` (NVD/OSV) | Security Advisory | `2026-04-08` | `2026-11-24` | `https://github.com/advisories/GHSA-2679-6mx9-h9xc` | `marimo < 0.23.0` pre-auth `/terminal/ws` RCE (CVSS v4.0 `9.3` / v3.1 `9.8`) |
| `CVE-2026-75149` (NVD / CVE Record) | Security Advisory | `2026-08-19` | `2026-11-24` | `https://www.cve.org/CVERecord?id=CVE-2026-75149` | `marimo < 0.23.15` pre-execution MCP command injection on edit open (CVSS v4.0 `8.7` / v3.1 `8.8`) |
| `GHSA-xjv7-6w92-42r7` (GitHub Advisory) | Security Advisory | `2025-10-01` | `2026-11-24` | `https://github.com/advisories/GHSA-xjv7-6w92-42r7` | `marimo` `/mpl/{port}/` proxy abuse (Moderate) |
| `CVE-2026-44727` / `GHSA-fcw5-x6j4-ccmp` | Security Advisory | `2026-06-18` | `2026-11-24` | `https://github.com/advisories/GHSA-fcw5-x6j4-ccmp` | Jupyter Server `< 2.20.0` `NbconvertFileHandler` stored XSS (CVSS `9.3`) |
| `CVE-2026-42557` / `GHSA-mqcg-5x36-vfcg` | Security Advisory | `2026-05-06` | `2026-11-24` | `https://github.com/advisories/GHSA-mqcg-5x36-vfcg` | JupyterLab HTML sanitizer / `CommandLinker` RCE |
| `pymc-devs/pymc-examples` | OSS Repo Source | `2026` | `2026-11-24` | `https://github.com/pymc-devs/pymc-examples` | `black-jupyter`, `nbQA`, `jupytext` MyST pairing, `madforhooks` execution-order check |
| `scikit-learn/scikit-learn` `pyproject.toml` | OSS Repo Source | `2026` | `2026-11-24` | `https://github.com/scikit-learn/scikit-learn/blob/main/pyproject.toml` | Plain `.py` examples compiled to `.ipynb` via Sphinx-Gallery |
| `AnswerDotAI/nbdev` `pyproject.toml` | OSS Repo Source | `2026` | `2026-11-24` | `https://github.com/AnswerDotAI/nbdev/blob/main/pyproject.toml` | `[tool.nbdev]`, `nbdev_clean`, `nbdev_test`, and clean/export hooks |

### PRD Task Row Fact-Check

Comparing [the PRD task roster row for `T44`](../docs-deep-dives-prd.md) against the actual repository:

- **Verified claims:** The row accurately names `blocks/notebooks/`, `notebooks/{README.md,explore.py,stats.py}`, pure-Python reactive DAG vs. `.ipynb` JSON diffs/hidden state, `marimo check`, headless CI execution, and Altair charts in the `uv` `notebooks` group.
- **Omissions in Key Sources & Blocks:** The PRD row omits `template/examples/{% if example_surfaces['explore-stats'] %}explore-stats{% endif %}/notebook.py.jinja` (which uses PEP 723 metadata and a different execution path via `examples/_examples.py.jinja`), `template/.config/mise/conf.d/{% if 'notebooks' in enabled_blocks %}notebooks.toml{% endif %}.jinja`, `template/{% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja` (dependency group + Ruff per-file ignores + `[tool.ty.src]`), `src/template_tools/adopt.py` (`_has_notebooks`), `blocks/core/gitignore.jinja` (marimo entries), the fact that `notebooks` is also offered in the `python` size (`extensions/blocks.py:101`), and `notebooks/stats.py.jinja`'s conditional `API_URL` branch when `api` is enabled.

### Unverified Leads

The following leads appeared in search summaries but could not be verified directly from primary raw files (sandbox outbound TLS/curl returned HTTP `403` to `pypi.org`, `api.osv.dev`, and `raw.githubusercontent.com`) and are **not** used in Stage A claims or Stage B recommendations:

1. Exact `GHSA-` identifier (if any) paired with `CVE-2026-75149`.
2. Exact calendar release date (day) for `Jupytext 1.19.7` and `Quarto 1.11.9` beyond January 2026 / November 2026.
3. Whether `marimo check --strict notebooks` exits `0` or non-zero when `notebooks/` exists after `template:strip` or contains only non-notebook helper `.py` modules without `--ignore-scripts`.
4. Exact current version number of `marimo-team.vscode-marimo` on the Visual Studio Marketplace.
5. Exact hook list in `pydata/xarray`'s `.pre-commit-config.yaml` (file URL verified; full hook contents not fetched).
6. Exact `GHSA-` IDs and publication dates for `nbconvert` `CVE-2026-114140` and `CVE-2026-6658`.

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts

*(Re-verified against live workspace files on `2026-11-27`; note that `mise.toml` and `.mise/tasks/` live under `.config/mise/config.toml` and `.config/mise/tasks/` in the current layout, and `extensions/blocks.py:85-152` supports `general`, `python`, `rust`, `web`, and `polyglot`.)*

- **Block metadata, tasks, CI, and tools:**
  - `blocks/notebooks/block.toml` (L1–L18; `ignore = ["/notebooks/__marimo__/"]` at L18)
  - `blocks/notebooks/mise.toml.jinja` (L1–L31)
  - `blocks/notebooks/tools.toml.jinja` (L1–L7)
  - `blocks/notebooks/ci/functional.yml.jinja` (L1–L22; `ci.when("notebooks", "python-ext")` at L9)
  - `blocks/python/block.toml` (L1–L58), `blocks/python/ci/quality.yml.jinja` (L1–L22; `ci.when("python", "python-ext")` at L8)
  - `blocks/core/gitignore.jinja` (L245–L249), `blocks/api/env.example.jinja` (L1–L12)
- **Rendered notebook & example templates:**
  - `template/{% if 'notebooks' in enabled_blocks %}notebooks{% endif %}/README.md.jinja` (L1–L17)
  - `template/{% if 'notebooks' in enabled_blocks %}notebooks{% endif %}/explore.py.jinja` (L1–L32)
  - `template/{% if 'notebooks' in enabled_blocks %}notebooks{% endif %}/stats.py.jinja` (L1–L85)
  - `template/examples/{% if example_surfaces['explore-stats'] %}explore-stats{% endif %}/README.md.jinja` (L1–L29)
  - `template/examples/{% if example_surfaces['explore-stats'] %}explore-stats{% endif %}/notebook.py.jinja` (L1–L47)
- **Shared configuration, tasks, CI, and generator plumbing:**
  - `template/.config/mise/conf.d/{% if 'notebooks' in enabled_blocks %}notebooks.toml{% endif %}.jinja` (L1–L6)
  - `template/{% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja` (L62–L74, L198–L208, L267–L272)
  - `template/{% if 'python' in enabled_blocks %}{{ block_folders['python'] }}{% endif %}/{% if block_folders['python'] != '.' %}pyproject.toml{% endif %}.jinja` (L1–L8)
  - `template/.config/mise/tasks/examples/_examples.py.jinja`, `template/.config/mise/tasks/python/{format,lint}.jinja`, `template/.config/mise/tasks/repo/gen.jinja`
  - `template/.env.example.jinja`, `template/.config/.pre-commit-config.yaml.jinja`, `template/.vscode/{extensions,settings}.json.jinja`
  - `template/.config/mise/config.toml.jinja`, `template/.github/workflows/ci.yml.jinja`, `includes/ci.jinja`
  - `extensions/blocks.py` (L85–L152, L267, L418–L440), `src/template_tools/adopt.py` (L450, L585–L587), `src/template_tools/matrix.py`, `copier.yml`
- **Tests and snapshots:**
  - `tests/integration/test_render_structure.py` (`TestNotebooksBlock`, L1654–L1683)
  - `tests/renders/test_render_verbs.py`
  - `tests/snapshots/polyglot/{notebooks/{explore.py,stats.py},examples/explore-stats/notebook.py,pyproject.toml,.config/mise/config.toml,.github/workflows/ci.yml,.vscode/{extensions.json,settings.json}}`

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Notebook format & reactive DAG** | Plain-Python `.py` files with reactive DAG (`marimo.App`, `@app.cell`, `app.run()`), zero committed `.ipynb` output blobs. | `template/{% if 'notebooks' in enabled_blocks %}notebooks{% endif %}/{explore,stats}.py.jinja` and `examples/explore-stats/notebook.py.jinja` render valid `marimo` apps; `blocks/notebooks/block.toml:18` ignores `/notebooks/__marimo__/`. | **None** (core model matches best practice; see `.gitignore` scope in `G7`). | Trades `.ipynb` ubiquity for clean Git diffs and structural DAG guarantees. |
| **Fail-fast CI quality gate** | Run static linters (`ruff format`, `ruff check`, `marimo check --strict`) in `stage-quality` whenever notebook files change. | `blocks/python/ci/quality.yml.jinja:8` gates `python-quality` on `ci.when("python", "python-ext")` — **omitting `"notebooks"`** — while `blocks/notebooks/ci/functional.yml.jinja:20` runs `notebooks:lint` in `stage-functional` after `stage-quality`. | **Major (`G1`)** | A notebook-only PR skips `python-quality` (Ruff formatting, imports, and `S` security rules) entirely and waits until `stage-functional` for `marimo check`. |
| **Lint & execution file scope** | Lint both `notebooks/` and `examples/**/notebook.py`, ignoring non-notebook helper modules with `--ignore-scripts`; execute only actual marimo notebooks. | `blocks/notebooks/mise.toml.jinja:14` runs `uv run marimo check --strict notebooks` (misses `examples/explore-stats/notebook.py`, lacks `--ignore-scripts`); `blocks/notebooks/mise.toml.jinja:27` runs `uv run --quiet python` on every `*.py` under `notebooks/`, even helper modules without `app.run()`. | **Minor–Moderate (`G2`)** | Current shell loop avoids failing on an empty `notebooks/` folder after `template:strip`, but will fail if someone adds a helper module `notebooks/helpers.py`. |
| **`pyproject.toml` Ruff, `[tool.marimo.*]` & type check** | Scoped Ruff `per-file-ignores`, `[tool.marimo.*]` config (`line_length = 88`, `package_management.manager = "uv"`, `ty` LSP diagnostics), and accurate comments. | `template/{% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja:198-208` defines thorough Ruff ignores for `{notebooks/**/*.py,examples/**/notebook.py}`. However, there is **no `[tool.marimo.*]` table**, and line `267` erroneously claims `except notebooks (marimo checks those)` when `marimo check` does not type-check. | **Minor–Moderate (`G3`)** | Adding `[tool.marimo.*]` aligns marimo's built-in editor formatting (`88` chars) and `uv`/`ty` integration with Ruff without breaking existing CLI checks. |
| **IDE / Editor integration** | Recommend `marimo-team.vscode-marimo` when notebooks are enabled so `.vscode/extensions.json` surfaces marimo's notebook UI and LSP. | `blocks/notebooks/block.toml` has **no `[editor]` section** (`tests/snapshots/polyglot/.vscode/extensions.json:1-20` lacks `marimo-team.vscode-marimo`). | **Minor (`G4`)** | Adding `[editor]` in `blocks/notebooks/block.toml` merges cleanly via `extensions/blocks.py:418-440` only when `notebooks` is enabled. |
| **Environment documentation (`API_URL`)** | Document every env var read by block code in `.env.example` (per `AGENTS.md`). | `template/.../notebooks/stats.py.jinja:47` reads `API_URL` when `api` is enabled, but `blocks/notebooks/` has no `env.example.jinja` and `template/.env.example.jinja` never mentions `API_URL`. | **Minor (`G5`)** | Documenting `API_URL` conditionally when `api` is enabled prevents silent confusion without cluttering `python`-size renders. |
| **Test & adoption coverage** | End-to-end render tests exercise `notebooks:lint` (including `MB002` failure detection) and `notebooks:test-int`; `template:adopt` detects nested notebooks. | `tests/integration/test_render_structure.py:1654-1683` checks static structure only; `tests/renders/test_render_verbs.py` has **no `TestNotebooksVerbs`**; `src/template_tools/adopt.py:587` uses non-recursive `(repo / "notebooks").glob("*.py")`. | **Minor (`G6`)** | Adding `TestNotebooksVerbs` and `rglob("*.py")` brings `notebooks` to parity with `rust`, `api`, `wasm`, and `web`. |
| **`.gitignore` scope** | Keep block-specific ignores inside the block's `block.toml` (`ignore = [...]`), not leaking into unrelated renders. | `blocks/core/gitignore.jinja:246-248` emits `marimo/_static/`, `marimo/_lsp/`, and `__marimo__/` in **every** repo (even `minimal` C/Rust/general repos!), while `blocks/notebooks/block.toml:18` also adds `/notebooks/__marimo__/`. | **Minor (`G7`)** | `marimo/_static/` and `marimo/_lsp/` are marimo-library build outputs (`marimo-team/marimo/.gitignore`), not consumer artifacts; moving `__marimo__/` into `blocks/notebooks/block.toml` keeps `core` clean. |
| **Optional `run` / `export` / `pytest` verbs** | Expose `serve`, `lint`, and `test-int`; offer WASM export or `pytest` only where dependencies fit. | `blocks/notebooks/mise.toml.jinja:8-31` defines `notebooks:serve`, `notebooks:lint`, `notebooks:test-int` only; `examples/explore-stats` runs via `uv run --quiet python` (`_examples.py.jinja`). | **None — Intentional (`G8`)** | `html-wasm` breaks whenever notebooks import native `python-ext` or call `API_URL`; keeping the 3-verb contract minimizes maintenance. |
| **Package pins & CVE posture** | Pin above `marimo >= 0.23.15` (patched for `CVE-2026-39987` and `CVE-2026-75149`) and current `altair 6.x`. | `pyproject.toml.jinja:63-66` pins `"marimo>=0.25,<0.26"` and `"altair>=6.3,<7"`; notebooks record `__generated_with = "0.25.2"`. | **None (`G9`)** | Already tracks `0.25.2` / `6.3.0` and keeps pre-1.0 minor cap on `marimo`. |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

In the ideal setup, repository notebooks are plain-Python reactive modules checked by both Ruff and `marimo check --strict` in the fail-fast quality gate, executed selectively as DAG apps in integration tests, wired to matching editor/LSP defaults, and cleanly isolated to repos that enable the `notebooks` block.

- **Reactive pure-Python modules over `.ipynb` JSON:** Keep all notebooks as plain `.py` [marimo](https://marimo.io) apps rather than imperative `.ipynb` files whose out-of-order state drove a `4.03%` reproducibility rate in [Pimentel et al. (MSR 2019)](https://doi.org/10.1109/MSR.2019.00077), keeping `notebooks/` interactive (`marimo edit`) and script-executable (`app.run()`).
- **Fail-fast two-layer quality gate (`G1`, `Q1`):** Trigger `python-quality` ([Ruff](https://docs.astral.sh/ruff/) formatting, imports, and `S` security rules) on notebook changes too, and run [`marimo check --strict`](https://docs.marimo.io/guides/lint_rules/) in `stage-quality` rather than waiting for `stage-functional`.
- **Clean notebook vs. helper scope (`G2`):** Lint both `notebooks/` and standalone PEP 723 example notebooks (`examples/**/notebook.py`) with `--ignore-scripts` so shared helper `.py` modules pass `notebooks:lint`, and filter `notebooks:test-int` to files containing `app = marimo.App(` per [marimo's testing guide](https://docs.marimo.io/guides/testing/).
- **Aligned `[tool.marimo.*]` and editor LSP (`G3`, `G4`):** Pin `[tool.marimo.formatting]` (`line_length = 88` matching Ruff), `[tool.marimo.package_management]` (`manager = "uv"`), and [`ty` LSP diagnostics](https://docs.marimo.io/guides/editor_features/language_server/) in [`pyproject.toml`](https://docs.marimo.io/guides/configuration/), and recommend `marimo-team.vscode-marimo` in block editor metadata.
- **Strict block scoping for `.env.example` and `.gitignore` (`G5`, `G7`, `Q2`):** Document `API_URL` only when `notebooks` and `api` are enabled, and confine `__marimo__/` ignores to `blocks/notebooks/block.toml` while removing marimo-library-internal paths (`marimo/_static/`, `marimo/_lsp/`) from `blocks/core/gitignore.jinja`.
- **Patched lockfile pins, declarative charts, and render-level proof (`G6`, `G8`, `G9`, `Q3`):** Maintain locked `marimo>=0.25,<0.26` (above [`GHSA-2679-6mx9-h9xc`](https://github.com/advisories/GHSA-2679-6mx9-h9xc) and [`CVE-2026-75149`](https://www.cve.org/CVERecord?id=CVE-2026-75149)) and [`altair>=6.3,<7`](https://github.com/vega/altair) in `uv.lock`, keep the lean 3-verb task surface (`serve`, `lint`, `test-int`), verify both positive and `MB002` failure paths in `TestNotebooksVerbs`, and discover nested notebooks recursively in `template:adopt`.

#### 2. Directory & File Structure: Current vs. Ideal

Conditional variants: `notebooks` is optional in `size = python`, on by default in `size = polyglot` with `primary = python`, and omitted for `size = general` or `primary in {rust, web}`; `examples/explore-stats/` renders whenever `python` and `notebooks` are enabled; `API_URL` applies only when `api` is also enabled.

```text
Current Repo Setup (Template + Generator Sources)
├── blocks/
│   ├── core/gitignore.jinja                  # emits marimo/_static/, marimo/_lsp/, __marimo__/ [remove - G7, Q2]
│   ├── python/ci/quality.yml.jinja           # ci.when("python", "python-ext"); omits notebooks [change - G1, Q1]
│   └── notebooks/
│       ├── block.toml                        # requires=[python], ignore=[/notebooks/__marimo__/]; no [editor] [change - G4, G7]
│       ├── mise.toml.jinja                   # notebooks:serve, lint (no --ignore-scripts/examples), test-int (all *.py) [change - G2]
│       ├── tools.toml.jinja                  # empty [tools] placeholder (deps live in uv.lock) [keep]
│       └── ci/functional.yml.jinja           # runs BOTH notebooks:lint and notebooks:test-int [change - G1, Q1]
├── template/
│   ├── {% if 'notebooks' in enabled_blocks %}notebooks{% endif %}/
│   │   ├── README.md.jinja                   # 3-verb docs [keep]
│   │   ├── explore.py.jinja                  # starter marimo app (__generated_with="0.25.2") [keep - G9]
│   │   └── stats.py.jinja                    # demo Altair chart + optional API_URL branch [keep]
│   ├── examples/{% if example_surfaces['explore-stats'] %}explore-stats{% endif %}/
│   │   ├── README.md.jinja                   # example docs [keep]
│   │   └── notebook.py.jinja                 # PEP 723 standalone marimo app [keep]
│   ├── {% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja
│   │                                         # notebooks group + Ruff ignores; no [tool.marimo]; bad ty comment [change - G3]
│   └── .config/mise/conf.d/{% if 'notebooks' in enabled_blocks %}notebooks.toml{% endif %}.jinja [keep]
├── src/template_tools/adopt.py               # _has_notebooks uses non-recursive glob("*.py") [change - G6]
└── tests/
    ├── integration/test_render_structure.py  # TestNotebooksBlock static checks [keep]
    └── renders/test_render_verbs.py          # no TestNotebooksVerbs runtime/MB002 test [add - G6]
```

```text
Ideal Target Setup (Template + Generator Sources)
├── blocks/
│   ├── core/gitignore.jinja                  # marimo lines removed; clean across all sizes [remove - G7, Q2]
│   ├── python/ci/quality.yml.jinja           # ci.when("python", "python-ext", "notebooks") + notebooks:lint [change - G1, Q1]
│   └── notebooks/
│       ├── block.toml                        # adds [editor] vscode-marimo + ignore=[/notebooks/__marimo__/, __marimo__/] [change - G4, G7]
│       ├── env.example.jinja                 # documents API_URL when 'api' in enabled_blocks [add - G5]
│       ├── mise.toml.jinja                   # serve/lint (--ignore-scripts + examples) + test-int (app=marimo.App filter) [change - G2, Q3]
│       ├── tools.toml.jinja                  # empty [tools] placeholder (deps locked in uv.lock) [keep]
│       └── ci/functional.yml.jinja           # runs notebooks:test-int only (lint moved to stage-quality) [change - G1, Q1]
├── template/
│   ├── {% if 'notebooks' in enabled_blocks %}notebooks{% endif %}/
│   │   ├── README.md.jinja                   # 3-verb docs [keep]
│   │   ├── explore.py.jinja                  # starter marimo app (__generated_with="0.25.2") [keep - G9]
│   │   └── stats.py.jinja                    # demo Altair chart + optional API_URL branch [keep]
│   ├── examples/{% if example_surfaces['explore-stats'] %}explore-stats{% endif %}/
│   │   ├── README.md.jinja                   # example docs [keep]
│   │   └── notebook.py.jinja                 # PEP 723 standalone marimo app [keep]
│   ├── {% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja
│   │                                         # adds [tool.marimo.*] (88, uv, ty LSP) when notebooks on; accurate ty comment [change - G3]
│   └── .config/mise/conf.d/{% if 'notebooks' in enabled_blocks %}notebooks.toml{% endif %}.jinja [keep]
├── src/template_tools/adopt.py               # _has_notebooks uses recursive rglob("*.py") [change - G6]
└── tests/
    ├── integration/test_render_structure.py  # TestNotebooksBlock static checks [keep]
    └── renders/test_render_verbs.py          # adds TestNotebooksVerbs (lint, test-int, MB002 failure check) [add - G6]
```

#### 3. Architecture & Execution Flows: Current vs. Ideal

##### Flow Pair A — PR Change Detection, Quality Gate & Headless Verification (`G1`, `G2`, `Q1`)

**Current (As-Is):** Notebook-only PRs skip `python-quality` entirely, `notebooks:lint` omits `examples/**/notebook.py` and helper-safe `--ignore-scripts`, and `notebooks:test-int` executes every `*.py` file under `notebooks/` regardless of whether it is a marimo app.

```mermaid
flowchart LR
    prA["PR touches notebooks only"] --> filterA["changes filter marks notebooks true"]
    filterA --> skipQ["stage-quality skips python-quality and Ruff"]
    skipQ --> funcA["stage-functional runs notebooks-test"]
    funcA --> lintA["notebooks:lint checks notebooks dir only"]
    lintA --> testA["notebooks:test-int runs all py files in notebooks"]
```

**Ideal (Target):** Any notebook change triggers `python-quality` (Ruff + `marimo check --strict --ignore-scripts` across `notebooks/` and `examples/**/notebook.py`) inside `stage-quality`, gating `stage-functional` where `notebooks:test-int` executes only verified marimo apps.

```mermaid
flowchart LR
    prI["PR touches notebooks or python"] --> filterI["changes filter triggers python-quality"]
    filterI --> qualI["stage-quality runs ruff and notebooks:lint"]
    qualI --> lintScope["lint checks notebooks and example notebooks with ignore-scripts"]
    lintScope --> funcI["stage-functional runs notebooks-test"]
    funcI --> testI["notebooks:test-int runs files containing app = marimo.App"]
```

##### Flow Pair B — Block Composition, Local DX & Tooling Boundaries (`G3`, `G4`, `G5`, `G7`, `Q2`)

**Current (As-Is):** `blocks/core/gitignore.jinja` leaks marimo-dev entries into non-notebook repos, while `blocks/notebooks/` omits `[editor]` and `.env.example` documentation and `pyproject.toml.jinja` leaves `[tool.marimo.*]` unconfigured.

```mermaid
flowchart LR
    coreC["blocks/core/gitignore.jinja"] --> allRepos["Every repo inherits marimo internal ignores"]
    nbC["blocks/notebooks/block.toml"] --> noEd["No vscode-marimo recommendation in .vscode"]
    pyC["pyproject.toml.jinja"] --> noMarimo["No tool.marimo config or ty LSP wiring"]
    statsC["notebooks/stats.py.jinja"] --> undocApi["API_URL read without .env.example entry"]
```

**Ideal (Target):** `blocks/notebooks/` owns its `.gitignore` patterns, VS Code extension recommendation, and conditional `API_URL` documentation, while `pyproject.toml.jinja` aligns `[tool.marimo.*]` formatting, `uv`, and `ty` LSP diagnostics cleanly.

```mermaid
flowchart LR
    coreI["blocks/core/gitignore.jinja"] --> cleanCore["Non-notebook repos contain zero marimo ignores"]
    nbI["blocks/notebooks/block.toml"] --> edAndIg["Merges vscode-marimo into .vscode and __marimo__ into .gitignore"]
    nbEnv["blocks/notebooks/env.example.jinja"] --> envDoc["Documents API_URL in .env.example when api enabled"]
    pyI["pyproject.toml.jinja"] --> marimoCfg["Configures tool.marimo line_length 88, uv, and ty LSP"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Ideal Action | Gap / Q |
| :--- | :--- | :--- | :--- | :--- |
| `blocks/notebooks/block.toml` | `Block-fragment` (generator source -> `.config/blocks.toml`, `.vscode/`, `.gitignore`, `CODEOWNERS`, `filters.yml`, `labeler.yml`) | Feeds `repo:gen` & `editor_config` in `extensions/blocks.py` | Add `[editor]` `marimo-team.vscode-marimo` and `"__marimo__/"` in `ignore` | `G4`, `G7`, `Q2` |
| `blocks/notebooks/mise.toml.jinja` | `Block-fragment` (included in `template/.config/mise/config.toml.jinja`) | Defines `notebooks:serve`, `notebooks:lint`, `notebooks:test-int`; invoked locally, by hooks, and by CI | Add `--ignore-scripts` + `examples/**/notebook.py` to `lint`; filter `test-int` by `app = marimo.App(` | `G2`, `G8`, `Q3` |
| `blocks/notebooks/ci/functional.yml.jinja` | `Block-fragment` (included in `.github/workflows/ci.yml.jinja`) | Runs `notebooks-test` in `stage-functional` (`ci.when("notebooks", "python-ext")`) | Remove `notebooks:lint` step (moved to `stage-quality`), keep `notebooks:test-int` | `G1`, `Q1` |
| `blocks/python/ci/quality.yml.jinja` | `Block-fragment` (included in `.github/workflows/ci.yml.jinja`) | Runs `python-quality` in `stage-quality` (Ruff format/lint + `ty` + `notebooks:lint`) | Add `"notebooks"` to `ci.when(...)` and conditionally run `mise run notebooks:lint` | `G1`, `Q1` |
| `blocks/notebooks/env.example.jinja` | `Block-fragment` (included in `template/.env.example.jinja`) | Documents `API_URL` for `notebooks/stats.py` and `mise` `_.file = ".env"` | Create fragment documenting `API_URL` guarded on `'api' in enabled_blocks` | `G5` |
| `blocks/notebooks/tools.toml.jinja` & `template/.config/mise/conf.d/{% if 'notebooks' in enabled_blocks %}notebooks.toml{% endif %}.jinja` | `Block-fragment` + `Seed-once` (`_skip_if_exists`) | Empty `[tools]` placeholder; tool pins live in `pyproject.toml` / `uv.lock` | Keep as-is | `G9` |
| `blocks/core/gitignore.jinja` | `Block-fragment` (included in `template/.gitignore.jinja`) | Git ignore baseline for every repo size | Remove `marimo/_static/`, `marimo/_lsp/`, and `__marimo__/` from core | `G7`, `Q2` |
| `template/{% if 'notebooks' in enabled_blocks %}notebooks{% endif %}/{README.md,explore.py,stats.py}.jinja` | `Template-managed` (`explore.py`, `README.md`) / Demo (`stats.py` stripped by `template:strip`) | Interactive editing (`notebooks:serve`), `marimo check`, `notebooks:test-int`, `api` integration | Keep as-is (`__generated_with = "0.25.2"`, `altair 6.3` chart) | `G8`, `G9` |
| `template/examples/{% if example_surfaces['explore-stats'] %}explore-stats{% endif %}/{README.md,notebook.py}.jinja` | `Template-managed` Demo (`template:strip` removes) | `mise run example explore-stats` & `test-examples` via `_examples.py`, plus `notebooks:lint` | Keep template files; bring `notebook.py` under `notebooks:lint` | `G2` |
| `template/{% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja` | `Template-managed` (project owns dependencies + `uv.lock`) | `uv sync`, `ruff`, `ty`, `marimo` editor/LSP, `TestNotebooksBlock.test_dependency_group` | Add `[tool.marimo.*]` (`line_length = 88`, `uv`, `ty` LSP) when `notebooks` enabled; fix `[tool.ty.src]` comment | `G3`, `G9` |
| `uv.lock` (per rendered repo) | `Project-owned` (written by `copier` `_tasks` / `uv lock`, updated by Renovate) | Reproducible `marimo` and `altair` installs across local and CI `python:setup` | Keep project-owned (no change) | `G9` |
| `src/template_tools/adopt.py` + `tests/unit/` | `Generator-only` (`template:adopt` CLI) | Detects `notebooks` block when adopting brownfield repos | Update `_has_notebooks` (`glob("*.py")` -> `rglob("*.py")`) + unit test | `G6` |
| `tests/integration/test_render_structure.py` & `tests/renders/test_render_verbs.py` | `Generator-only` (`python:test-int` / `test-renders`) | Verifies rendered `notebooks/` apps, dependency group, `notebooks:lint`, `MB002`, and `notebooks:test-int` | Keep `TestNotebooksBlock`; add `TestNotebooksVerbs` in `test_render_verbs.py` | `G6` |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Quick wins / low-risk alignments (`G3`, `G4`, `G5`, `G6`):** Adding `[tool.marimo.*]` and fixing the `[tool.ty.src]` comment in `pyproject.toml.jinja`, adding `[editor]` to `blocks/notebooks/block.toml`, adding `blocks/notebooks/env.example.jinja`, switching `adopt.py` to `rglob("*.py")`, and adding `TestNotebooksVerbs` only affect `notebooks`-enabled renders (and generator tooling) with additive config.
- **Structural / template changes (`G1`, `G2`, `G7`):** Moving `notebooks:lint` into `python-quality` (`blocks/python/ci/quality.yml.jinja` + `blocks/notebooks/ci/functional.yml.jinja`), updating `notebooks:lint` and `notebooks:test-int` in `blocks/notebooks/mise.toml.jinja`, and cleaning `blocks/core/gitignore.jinja` modify shared workflow/task/ignore fragments. After editing `blocks/` and `template/`, propagate with `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`, then verify `mise run check`, `mise run self --check`, `mise run test-int`, and `TestNotebooksVerbs`.
- **Backwards compatibility & migration impact:**
  - **No `copier.yml` `_migrations` script needed:** Existing rendered repos using `notebooks` receive the updated `ci.yml`, `.config/mise/config.toml`, `pyproject.toml`, `.vscode/extensions.json`, `.env.example`, and `.gitignore` cleanly through standard `copier update` merges (`.config/mise/conf.d/notebooks.toml` stays untouched under `_skip_if_exists`).
  - **Release-note caution for `G1`:** Mention in `CHANGELOG.md` that notebook-only PRs now trigger `python-quality` (Ruff formatting/lint), so downstream repos with unformatted pre-existing notebooks may see Ruff findings on their next notebook PR.
- **Cross-topic dependencies & boundaries:**
  - **`T10` (CI pipeline):** Owns overall `stage-quality` / `stage-functional` gating in `ci.yml.jinja`; coordinate `G1` (`Q1`) so `python-quality` vs. `notebooks-quality` stays consistent with `T10`.
  - **`T28` (Git hygiene & editor):** Owns `blocks/core/gitignore.jinja` and `.vscode/` conventions (`G4`, `G7`, `Q2`).
  - **`T30` (`python` block):** Owns `template/{% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja` (`G3`).
  - **`T42` (`api` & `db` blocks):** Owns `blocks/api/env.example.jinja` (`API_HOST`/`API_PORT` — `G5` complements this with `API_URL` for `notebooks`).
  - **`T29` & `T34` (testing & generator internals):** Own `tests/renders/test_render_verbs.py` patterns (`G6`) and `src/template_tools/adopt.py` (`G6`).
- **What we intentionally keep as-is (`G8`, `G9`):**
  - Keep the 3-verb bash 3.2–compatible interface (`serve`, `lint`, `test-int`) rather than adding `notebooks:export` (`html-wasm` fails on native `python-ext` or live `API_URL` calls) or `pytest` notebook tasks.
  - Keep `"marimo>=0.25,<0.26"` and `"altair>=6.3,<7"` in `pyproject.toml.jinja` and leave exact version resolution in `uv.lock` (`Project-owned`, managed by `uv` and Renovate).

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write `docs/concepts/blocks/notebooks.md` until the reconciliation decisions below are approved.

### Interactive Decision Package Cross-Reference

An offline interactive HTML decision package lives at `.renders/decision-44-notebooks.html` (gitignored). It maps `4` **Settled Defaults** (`S1` plain-Python reactive `marimo`, `S2` patched `marimo>=0.25,<0.26` CVE floor in `uv.lock`, `S3` Ruff notebook `per-file-ignores`, `S4` Bash 3.2 & local-only edit server) and `10` **Decision Cards** across `L1`–`L4` to the gaps and open questions below:

- **`L1` Principles & Scope:** `D1.1` Notebook Verb Surface (`G8`, `Q3`) · `D1.2` Pre-1.0 `marimo` Dependency Bound (`G9`).
- **`L2` CI Pipeline & Quality Gate:** `D2.1` Notebook PR Quality Gate & `notebooks:lint` Placement (`G1`, `Q1`; protected `.github/workflows/ci.yml`).
- **`L3` Scope, Config & Editor DX:** `D3.1` `notebooks:lint` & `notebooks:test-int` File Scope (`G2`; protected `.config/mise/config.toml`) · `D3.2` `[tool.marimo.*]` & `[tool.ty.src]` Comment (`G3`) · `D3.3` VS Code Extension (`G4`) · `D3.4` Documenting `API_URL` in `.env.example` (`G5`).
- **`L4` Hygiene, Testing & Charting:** `D4.1` Scoping Marimo `.gitignore` Entries (`G7`, `Q2`) · `D4.2` Render-Verb Tests & Recursive `adopt.py` (`G6`) · `D4.3` Default Charting Dependency (`G8`, `G9`).

### Disposition per Gap

| Gap | Proposed Path Forward (Target Files & Flows) | Disposition | Rationale | Cost (Adopt vs. Leave) |
| :--- | :--- | :--- | :--- | :--- |
| **G1** *(Flow Pair A; `Q1`, `D2.1`)* | Include `"notebooks"` in `blocks/python/ci/quality.yml.jinja:8` (`ci.when("python", "python-ext", "notebooks")`), run `mise run notebooks:lint` in `python-quality`, and keep `notebooks:test-int` in `blocks/notebooks/ci/functional.yml.jinja`. | `Adopt (Change System)` | Notebook-only PRs currently skip Ruff formatting/lint/Bandit `S` rules and fail late in `stage-functional` ([marimo Lint Rules](https://docs.marimo.io/guides/lint_rules/)). | **Adopt:** Edits 2 `Block-fragment` files; refreshes `polyglot/.github/workflows/ci.yml` snapshot (propagates to `.github/workflows/ci.yml`, an `AGENTS.md` protected path). **Leave:** Unformatted or insecure notebook PRs pass `stage-quality`. |
| **G2** *(Flow Pair A; `D3.1`)* | Update `blocks/notebooks/mise.toml.jinja` (`Block-fragment`) so `notebooks:lint` passes `--ignore-scripts` and checks `examples/**/notebook.py`, and `notebooks:test-int` executes only files matching `app = marimo.App(`. | `Adopt (Change System)` | Matches [marimo `check` CLI](https://docs.marimo.io/guides/lint_rules/) and prevents `notebooks:test-int` from misrunning helper modules or skipping example notebooks in lint. | **Adopt:** Edits 1 `Block-fragment`; updates `polyglot/.config/mise/config.toml` snapshot (propagates to `.config/mise/config.toml`, protected path). **Leave:** Adding a helper module `notebooks/utils.py` breaks both `lint` and `test-int`. |
| **G3** *(Flow Pair B; `D3.2`)* | Add `[tool.marimo.formatting]` (`line_length = 88`), `[tool.marimo.package_management]` (`manager = "uv"`), `[tool.marimo.diagnostics]` (`enabled = true`), and `[tool.marimo.language_servers.ty]` (`enabled = true`) to `template/{% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja` (`Template-managed`) when `'notebooks' in enabled_blocks`, and fix line `267`'s comment. | `Adopt (Change System)` | Aligns editor line length (`88`) with Ruff and wires `uv` + `ty` LSP diagnostics per [marimo Configuration](https://docs.marimo.io/guides/configuration/) and [LSP Docs](https://docs.marimo.io/guides/editor_features/language_server/). | **Adopt:** Edits 1 `Template-managed` file + `polyglot/pyproject.toml` snapshot; zero migration needed (additive TOML tables). **Leave:** `uv`/`ty` LSP stays unconfigured and `[tool.ty.src]` comment stays inaccurate. |
| **G4** *(Flow Pair B; `D3.3`)* | Add `[editor]` with `extensions = ["marimo-team.vscode-marimo"]` to `blocks/notebooks/block.toml` (`Block-fragment`). | `Adopt (Change System)` | Surfaces the official VS Code/Cursor marimo extension whenever `notebooks` is enabled (`extensions/blocks.py:418-440`). | **Adopt:** Edits 1 `Block-fragment` + `polyglot/.vscode/extensions.json` snapshot. **Leave:** Contributors lack recommended marimo IDE extension. |
| **G5** *(Flow Pair B; `D3.4`)* | Add `blocks/notebooks/env.example.jinja` (`Block-fragment`) documenting `API_URL` when `'api' in enabled_blocks` (matching `notebooks/stats.py.jinja:47`). | `Adopt (Change System)` | Satisfies `AGENTS.md` convention to document every env key in `.env.example`. | **Adopt:** Adds 1 small `Block-fragment` + updates `polyglot/.env.example` snapshot. **Leave:** `API_URL` in `stats.py` remains undocumented. |
| **G6** *(Verification & Adoption; `D4.2`)* | Add `TestNotebooksVerbs` to `tests/renders/test_render_verbs.py` (`notebooks:lint`, `notebooks:test-int`, negative `MB002` test) and update `src/template_tools/adopt.py:587` (`Generator-only`) from `glob("*.py")` to `rglob("*.py")` (+ unit test). | `Adopt (Change System)` | Closes render-test parity gap with other blocks and aligns `template:adopt` with `notebooks:test-int`'s recursive `find` (`CHANGELOG.md:181`). | **Adopt:** Edits 2–3 `Generator-only` Python/test files; zero snapshot churn. **Leave:** `notebooks:lint`/`test-int` remain untested at render level and nested notebooks miss `adopt`. |
| **G7** *(Flow Pair B; `Q2`, `D4.1`)* | Remove `marimo/_static/`, `marimo/_lsp/`, and `__marimo__/` from `blocks/core/gitignore.jinja:246-248` and add `"__marimo__/"` to `blocks/notebooks/block.toml:18` `ignore` (`Block-fragment`). | `Adopt (Change System)` | Stops leaking marimo-library-internal and notebook ignores into `minimal`/`general`/non-notebook `python` repos. | **Adopt:** Edits 2 `Block-fragment` files; refreshes root `.gitignore` and all snapshots (`minimal`, `general`, `python`, `polyglot`). **Leave:** Harmless extra `.gitignore` lines in every repo. |
| **G8** *(Flow Pair A; `Q3`, `D1.1`, `D4.3`)* | Keep the minimal 3-verb task set (`notebooks:serve`, `notebooks:lint`, `notebooks:test-int`) in `blocks/notebooks/mise.toml.jinja` without `notebooks:export` or `pytest` tasks. | `Keep (Document Rationale)` | `html-wasm` fails when notebooks import native `python-ext` or call `API_URL`; Stage D will document `marimo export` and `pytest` cell testing as optional downstream patterns. | **Keep:** Zero maintenance overhead. |
| **G9** *(Dependency Pins; `D1.2`, `D4.3`)* | Keep `"marimo>=0.25,<0.26"` (`__generated_with = "0.25.2"`) and `"altair>=6.3,<7"` in `pyproject.toml.jinja` (`uv.lock` `Project-owned`). | `Keep (Document Rationale)` | Already pinned to the latest upstream releases (`0.25.2` / `6.3.0`) and well above the `2026` RCE fixes (`0.23.0`, `0.23.15`). | **Keep:** Zero churn. |

### Planned Stage C System Changes *(Pending Approval)*

> [!WARNING]
> **Protected Paths Notice (`AGENTS.md`):** Applying `G1` and `G2` modifies `Block-fragment` templates (`blocks/python/ci/quality.yml.jinja`, `blocks/notebooks/ci/functional.yml.jinja`, `blocks/notebooks/mise.toml.jinja`) whose rendered outputs in downstream and self-hosted repos are `.github/workflows/ci.yml` and `.config/mise/config.toml` — both listed as maintainer-protected paths in `AGENTS.md`. Explicit Stage B approval covers these changes.

- [ ] **G1 (`Flow Pair A`, `Q1`, `D2.1`):** Edit `blocks/python/ci/quality.yml.jinja` (`Block-fragment`) to trigger `python-quality` on `"notebooks"` and conditionally run `mise run notebooks:lint`, and remove `notebooks:lint` from `blocks/notebooks/ci/functional.yml.jinja` (`Block-fragment`). *(Propagates to rendered `.github/workflows/ci.yml`, protected path.)*
- [ ] **G2 (`Flow Pair A`, `D3.1`):** Edit `blocks/notebooks/mise.toml.jinja` (`Block-fragment`) so `notebooks:lint` uses `--ignore-scripts` and also checks `examples/**/notebook.py` when present, and `notebooks:test-int` executes only files matching `app = marimo.App(`. *(Propagates to rendered `.config/mise/config.toml`, protected path.)*
- [ ] **G3 (`Flow Pair B`, `D3.2`):** Edit `template/{% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja` (`Template-managed`) to add `[tool.marimo.{formatting,package_management,diagnostics,language_servers.ty}]` when `'notebooks' in enabled_blocks` and fix the misleading line `267` comment.
- [ ] **G4 (`Flow Pair B`, `D3.3`):** Edit `blocks/notebooks/block.toml` (`Block-fragment`) to add `[editor]` recommending `"marimo-team.vscode-marimo"`.
- [ ] **G5 (`Flow Pair B`, `D3.4`):** Create `blocks/notebooks/env.example.jinja` (`Block-fragment`) documenting `API_URL` when `'api' in enabled_blocks`.
- [ ] **G6 (`Adopt & Tests`, `D4.2`):** Edit `src/template_tools/adopt.py` (`Generator-only`, `_has_notebooks` `rglob("*.py")` + unit test in `tests/unit/test_adopt.py`) and add `TestNotebooksVerbs` to `tests/renders/test_render_verbs.py`.
- [ ] **G7 (`Flow Pair B`, `Q2`, `D4.1`):** Edit `blocks/core/gitignore.jinja` (remove lines 246–248) and `blocks/notebooks/block.toml` (add `"__marimo__/"` to `ignore`), if approved in `Q2`.
- [ ] Propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`.
- [ ] Pass `mise run check`, `mise run self --check`, `mise run test-int`, and `mise run test-renders -- -k polyglot -m smoke` (plus `TestNotebooksVerbs`).

### Open Questions for Maintainer Review

1. **Q1 (`G1` / `Flow Pair A` / `D2.1` — CI job placement):** Should `notebooks:lint` run inside the existing `python-quality` job (`blocks/python/ci/quality.yml.jinja` when `'notebooks' in enabled_blocks` and `ci.when("notebooks", "python-ext", "python")`), or in a separate `notebooks-quality` job (`blocks/notebooks/ci/quality.yml.jinja`)?
   - *Option A (Recommended):* Run `mise run notebooks:lint` inside `python-quality` and add `"notebooks"` to `blocks/python/ci/quality.yml.jinja:8`. **Rationale:** Reuses the exact same `uv sync` `.venv` already built in `python-quality`, avoiding an extra Linux runner boot while gating both Ruff and `marimo check` in `stage-quality`.
   - *Option B:* Create `blocks/notebooks/ci/quality.yml.jinja` with a separate `notebooks-quality` job (cleaner block isolation, +1 runner setup per PR).
2. **Q2 (`G7` / `Flow Pair B` / `D4.1` — `.gitignore` cleanup scope):** Should Stage C remove `marimo/_static/`, `marimo/_lsp/`, and `__marimo__/` from `blocks/core/gitignore.jinja:246-248` and move `__marimo__/` into `blocks/notebooks/block.toml`?
   - *Option A (Recommended):* Clean `blocks/core/gitignore.jinja` and scope `__marimo__/` to `blocks/notebooks/block.toml` (`ignore = ["/notebooks/__marimo__/", "__marimo__/"]`). **Rationale:** Eliminates unrelated marimo-repo-internal ignores from non-notebook repos; note that touching `core/gitignore.jinja` refreshes root `.gitignore` and `tests/snapshots/*/.gitignore`.
   - *Option B:* Leave `blocks/core/gitignore.jinja` as-is to avoid touching non-notebook snapshots.
3. **Q3 (`G8` / `Flow Pair A` / `D1.1` — `notebooks:export` & `pytest` verbs):** Confirm keeping the minimal 3-verb surface (`notebooks:serve`, `notebooks:lint`, `notebooks:test-int` in `blocks/notebooks/mise.toml.jinja`) rather than adding `notebooks:export` (`html-wasm`) or `notebooks:run` tasks?
   - *Recommendation:* Keep the 3-verb surface (`serve`, `lint`, `test-int`) and document `marimo export html-wasm`, `marimo run`, and `pytest` test cells as downstream extensions in Stage D.

### Sign-Off Record

- **Decision Status:** `Pending`
- **Approved By:** `Pending`
- **Date:** `Pending`
- **Notes:** `Pending maintainer review of G1–G9 and Q1–Q3.`

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:** `Pending Stage B sign-off`
- **Checks Run:** `Pending Stage B sign-off`

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/blocks/notebooks.md` *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, `.config/vale/styles/config/vocabularies/Project/accept.txt`, [PRD](../docs-deep-dives-prd.md) status
- **Verification Results:**
  - Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (pending Stage D)
  - `mise run format --check && mise run check` (pending Stage D)
  - `mise run docs:links && mise run docs:prose` (`0` Vale errors) (pending Stage D)
  - `mise run self --check` *(if Stage C modified templates/blocks)* (pending Stage D)

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
