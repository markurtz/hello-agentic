<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T44` — The `notebooks` Block: Reactive `marimo` Notebooks

- **Task ID:** `T44` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/blocks/notebooks.md`
- **Priority / Scope:** `P4` · `Blk`
- **Current Stage:** `Done` *(Stages A–D complete and verified 2026-11-30)*
- **Implementor:** `Antigravity`
- **Reviewer / Decision Sign-Off:** `Approved — D1.1=B, D1.2=A, D2.1=A, D3.1–D3.4=A, D4.1–D4.3=A, C1–C5=A; SETTLED_OVERRIDES: none`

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

*(Re-verified against live workspace files on `2026-11-30` after `T01`–`T40` completion and CI/CD simplifications; `mise.toml` and `.mise/tasks/` live under `.config/mise/config.toml` and `.config/mise/tasks/`, and `extensions/blocks.py:85-152` supports `general`, `python`, `rust`, `web`, and `polyglot`.)*

- **Block metadata, tasks, CI, and tools:**
  - `blocks/notebooks/block.toml` (L1–L21; `ignore = ["/notebooks/__marimo__/"]` at L18; **`[editor]` recommending `marimo-team.vscode-marimo` already live at L20–L21 from `T28`**)
  - `blocks/notebooks/mise.toml.jinja` (L1–L31; currently uses bare `uv run` without `{{ all_pkg }}` parity with `blocks/{python,api}/mise.toml.jinja`)
  - `blocks/notebooks/tools.toml.jinja` (L1–L7)
  - `blocks/notebooks/ci/functional.yml.jinja` (L1–L23; `bullfrog` egress firewall + `ci.when("notebooks", "python-ext")` at L9 + `notebooks:lint`/`test-int` at L20–L21 + `ci.report_step("functional", "notebooks-test")` at L23)
  - `blocks/python/block.toml` (L1–L76), `blocks/python/ci/quality.yml.jinja` (L1–L24; `bullfrog` + `ci.when("python", "python-ext")` at L8 + `format`/`lint`/`types`/`security` at L19–L22 + `ci.report_step("quality", "python-quality")` at L24)
  - `blocks/core/gitignore.jinja` (L246–L248), `blocks/api/env.example.jinja` (L1–L20; `T42` docs `API_HOST`/`API_PORT`/`API_CORS_ORIGINS` only — zero overlap with `API_URL`)
- **Rendered notebook & example templates:**
  - `template/{% if 'notebooks' in enabled_blocks %}notebooks{% endif %}/README.md.jinja` (L1–L17)
  - `template/{% if 'notebooks' in enabled_blocks %}notebooks{% endif %}/explore.py.jinja` (L1–L32)
  - `template/{% if 'notebooks' in enabled_blocks %}notebooks{% endif %}/stats.py.jinja` (L1–L85)
  - `template/examples/{% if example_surfaces['explore-stats'] %}explore-stats{% endif %}/README.md.jinja` (L1–L29)
  - `template/examples/{% if example_surfaces['explore-stats'] %}explore-stats{% endif %}/notebook.py.jinja` (L1–L47)
- **Shared configuration, tasks, CI, and generator plumbing:**
  - `template/.config/mise/conf.d/{% if 'notebooks' in enabled_blocks %}notebooks.toml{% endif %}.jinja` (L1–L6)
  - `template/{% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja` (L55–L60 `notebooks` group, L67 `exclude-newer = "7 days"`, L188–L198 Ruff notebook ignores, L256 stale `[tool.ty.src]` comment)
  - `template/{% if 'python' in enabled_blocks %}{{ block_folders['python'] }}{% endif %}/{% if block_folders['python'] != '.' %}pyproject.toml{% endif %}.jinja` (L1–L8)
  - `template/.config/mise/tasks/examples/_examples.py.jinja`, `template/.config/mise/tasks/python/{format,lint}.jinja`, `template/.config/mise/tasks/repo/gen.jinja`
  - `template/.env.example.jinja`, `template/.config/.pre-commit-config.yaml.jinja`, `template/.vscode/{extensions,settings}.json.jinja`
  - `template/.config/mise/config.toml.jinja`, `template/.github/workflows/ci.yml.jinja` (4 stages `quality`, `functional`, `build`, `e2e` + post-E2E `docs-build`), `includes/ci.jinja` (`bullfrog` zero-SaaS egress, `ubuntu-slim` barriers, `ci.report_step`)
  - `extensions/blocks.py` (L85–L152, L267, L418–L440), `src/template_tools/adopt.py` (L588–L590), `src/template_tools/matrix.py`, `copier.yml`
- **Tests and snapshots:**
  - `tests/integration/test_render_structure.py` (`marimo-team.vscode-marimo` check at L489–L492; `TestNotebooksBlock` at L2334–L2362)
  - `tests/renders/test_render_verbs.py`
  - `tests/snapshots/polyglot/{notebooks/{explore.py,stats.py},examples/explore-stats/notebook.py,pyproject.toml,.config/mise/config.toml,.github/workflows/ci.yml,.vscode/{extensions.json,settings.json}}`

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup (`2026-11-30`) | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Notebook format & reactive DAG** | Plain-Python `.py` files with reactive DAG (`marimo.App`, `@app.cell`, `app.run()`), zero committed `.ipynb` output blobs. | `template/{% if 'notebooks' in enabled_blocks %}notebooks{% endif %}/{explore,stats}.py.jinja` and `examples/explore-stats/notebook.py.jinja` render valid `marimo` apps; `blocks/notebooks/block.toml:18` ignores `/notebooks/__marimo__/`. | **None** (core model matches best practice; see `.gitignore` scope in `G7`). | Trades `.ipynb` ubiquity for clean Git diffs and structural DAG guarantees. |
| **Fail-fast 4-stage zero-SaaS CI gate** | Run static linters (`ruff format`, `ruff check`, `marimo check --strict`) in `stage-quality` (`bullfrog`-isolated) whenever notebook files change. | `blocks/python/ci/quality.yml.jinja:8` gates `python-quality` (`format`, `lint`, `types`, `security` + `report_step`) on `ci.when("python", "python-ext")` — **omitting `"notebooks"`** — while `blocks/notebooks/ci/functional.yml.jinja:20` runs `notebooks:lint` late in `stage-functional`. | **Major (`G1`)** | A notebook-only PR skips `python-quality` (Ruff formatting, imports, `S` rules, `ty`, `python:security`) and waits until `stage-functional` for `marimo check`. |
| **Lint & execution file scope + `all_pkg`** | Lint `notebooks/` and `examples/**/notebook.py` (`--ignore-scripts`), execute only `marimo.App` modules, and match workspace `--all-packages` parity (`blocks/{python,api}/mise.toml.jinja`). | `blocks/notebooks/mise.toml.jinja` runs bare `uv run` (no `{{ all_pkg }}`), omits `examples/**/notebook.py` and `--ignore-scripts`, and executes every `*.py` under `notebooks/`. | **Minor–Moderate (`G2`)** | Current shell loop survives an empty `notebooks/` folder after `template:strip`, but breaks on helper modules (`notebooks/helpers.py`) and diverges from workspace `uv run --all-packages`. |
| **`pyproject.toml` Ruff, `[tool.marimo.*]` & type check** | Scoped Ruff `per-file-ignores`, `[tool.marimo.*]` config (`line_length = 88`, `package_management.manager = "uv"`, `ty` LSP diagnostics), and accurate comments. | `template/{% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja:188-198` defines thorough Ruff ignores. However, there is **no `[tool.marimo.*]` table**, and line `256` still erroneously claims `except notebooks (marimo checks those)` when `marimo check` does not type-check. | **Minor–Moderate (`G3`)** | Adding `[tool.marimo.*]` aligns marimo's built-in editor formatting (`88` chars) and `uv`/`ty` integration with Ruff cleanly. |
| **IDE / Editor integration** | Recommend `marimo-team.vscode-marimo` when notebooks are enabled so `.vscode/extensions.json` surfaces marimo's UI and LSP. | **Verified `2026-11-30`:** `blocks/notebooks/block.toml:20-21` already defines `[editor] extensions = ["marimo-team.vscode-marimo"]`, tested at `test_render_structure.py:489-492` (`T28`). | **Already Applied (`G4`)** | Zero Stage C change needed; already active across `polyglot` renders. |
| **Environment documentation (`API_URL`)** | Document every env var read by block code in `.env.example` (per `AGENTS.md`). | `template/.../notebooks/stats.py.jinja:47` reads `API_URL` when `api` is enabled, `blocks/api/env.example.jinja` (`T42`) does not define it, and `blocks/notebooks/` has no `env.example.jinja`. | **Minor (`G5`)** | Documenting `API_URL` conditionally inside `blocks/notebooks/env.example.jinja` avoids cluttering `python`-size renders and keeps `api` decoupled. |
| **Test & adoption coverage** | End-to-end render tests exercise `notebooks:lint` (including `MB002` failure detection) and `notebooks:test-int`; `template:adopt` detects nested notebooks. | `tests/integration/test_render_structure.py:2334-2362` checks static structure only; `tests/renders/test_render_verbs.py` has **no `TestNotebooksVerbs`**; `src/template_tools/adopt.py:588-590` uses non-recursive `(repo / "notebooks").glob("*.py")`. | **Minor (`G6`)** | Adding `TestNotebooksVerbs` and `rglob("*.py")` brings `notebooks` to parity with `rust`, `api`, `wasm`, and `web`. |
| **`.gitignore` scope** | Keep block-specific ignores inside the block's `block.toml` (`ignore = [...]`), not leaking into unrelated renders. | `blocks/core/gitignore.jinja:246-248` still emits `marimo/_static/`, `marimo/_lsp/`, and `__marimo__/` in **every** repo, while `blocks/notebooks/block.toml:18` adds `/notebooks/__marimo__/`. | **Minor (`G7`)** | Removing marimo-internal ignores from `core` refreshes all 5 size `.gitignore` snapshots cleanly. |
| **Local read-only app verb (`D1.1=B`)** | Expose `serve`, `run` (optional read-only app mode), `lint`, and `test-int`; avoid `html-wasm` or mandatory `pytest` tasks by default. | `blocks/notebooks/mise.toml.jinja:8-31` defines `serve`, `lint`, and `test-int` only; maintainer selected `D1.1=B` to add block-local `notebooks:run`. | **Adopt `D1.1=B` (`G8`, `C1`)** | Keeps `html-wasm` and `pytest` cell patterns as Stage D documentation without breaking native `python-ext` or `API_URL` apps. |
| **Package pins & CVE posture** | Pin above `marimo >= 0.23.15` (patched for `CVE-2026-39987` and `CVE-2026-75149`) and current `altair 6.x`. | `pyproject.toml.jinja:55-60` pins `"marimo>=0.25,<0.26"` and `"altair>=6.3,<7"`; notebooks record `__generated_with = "0.25.2"`. | **None (`G9`)** | Already tracks `0.25.2` / `6.3.0` and keeps pre-1.0 minor cap on `marimo`. |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

In the ideal setup, repository notebooks are plain-Python reactive modules checked by both Ruff and `marimo check --strict` inside the 4-stage zero-SaaS `stage-quality` gate, executed selectively headless with polyglot workspace parity, wired to matching editor/LSP defaults, and cleanly isolated to repos that enable the `notebooks` block.

- **Reactive pure-Python `.py` over `.ipynb` JSON (`G8`, `D1.1=B`):** Keep notebooks as plain `marimo` Python scripts executing topologically via `app.run()` (plus block-local `notebooks:run` for read-only local viewing), avoiding the `36.35%` out-of-order and `4.03%` reproducibility collapse in [Pimentel et al. (MSR 2019)](https://doi.org/10.1109/MSR.2019.00077).
- **Fail-fast 4-stage zero-SaaS CI gate (`G1`, `C2`):** Conditionally trigger `python-quality` (`bullfrog` egress audit, Ruff, `ty`, `python:security`, `ci.report_step`) on `"notebooks"` changes and run `mise run notebooks:lint` inside `stage-quality` before `ubuntu-slim` gates `stage-functional` ([marimo Lint Rules](https://docs.marimo.io/guides/lint_rules/)).
- **Helper-safe scope & `--all-packages` parity (`G2`, `C3`):** Use `{{ all_pkg }}` (`--all-packages` in virtual workspaces, matching `blocks/{python,api}/mise.toml.jinja`), lint both `notebooks/` and `examples/**/notebook.py` with `--ignore-scripts`, and filter `notebooks:test-int` to files containing `app = marimo.App(` per [marimo's testing guide](https://docs.marimo.io/guides/testing/).
- **Aligned `[tool.marimo.*]` and editor LSP (`G3`, `G4` Done):** Pin `[tool.marimo.formatting]` (`line_length = 88`), `[tool.marimo.package_management]` (`manager = "uv"`), and [`ty` LSP diagnostics](https://docs.marimo.io/guides/editor_features/language_server/) in [`pyproject.toml`](https://docs.marimo.io/guides/configuration/) (fixing L256's stale comment), alongside the live `marimo-team.vscode-marimo` recommendation in `block.toml`.
- **Strict block scoping for `.env.example` and `.gitignore` (`G5`, `G7`, `C4`):** Document `API_URL` only when `notebooks` and `api` are enabled, and confine `__marimo__/` ignores to `blocks/notebooks/block.toml` while removing marimo-library-internal paths (`marimo/_static/`, `marimo/_lsp/`) from `blocks/core/gitignore.jinja`.
- **Patched pins, render-level proof & general-first Stage D docs (`G6`, `G9`, `C5`):** Maintain locked `marimo>=0.25,<0.26` (above [`GHSA-2679-6mx9-h9xc`](https://github.com/advisories/GHSA-2679-6mx9-h9xc) and [`CVE-2026-75149`](https://www.cve.org/CVERecord?id=CVE-2026-75149)) and [`altair>=6.3,<7`](https://github.com/vega/altair), verify `notebooks:lint` / `test-int` / `MB002` in `TestNotebooksVerbs`, detect nested notebooks recursively in `adopt.py`, and write `docs/concepts/blocks/notebooks.md` as a newcomer-friendly general guide.

#### 2. Directory & File Structure: Current vs. Ideal

Conditional variants: `notebooks` is optional in `size = python`, on by default in `size = polyglot` with `primary = python`, and omitted for `size = general` or `primary in {rust, web}`; `examples/explore-stats/` renders whenever `python` and `notebooks` are enabled; `API_URL` applies only when `api` is also enabled.

```text
Current Repo Setup (Live 2026-11-30)
├── blocks/
│   ├── core/gitignore.jinja                  # emits marimo/_static/, marimo/_lsp/, __marimo__/ [remove - G7, C4]
│   ├── api/env.example.jinja                 # clean API_HOST/PORT/CORS only; no API_URL [keep - T42]
│   ├── python/ci/quality.yml.jinja           # bullfrog+security+report_step; ci.when lacks notebooks [change - G1, C2]
│   └── notebooks/
│       ├── block.toml                        # [editor] vscode-marimo ALREADY LIVE (T28); ignore=/notebooks/__marimo__/ [G4 done, G7]
│       ├── mise.toml.jinja                   # bare uv run; lacks run/examples/--ignore-scripts [change - D1.1=B, G2, C1/C3]
│       ├── tools.toml.jinja                  # empty [tools] placeholder (deps in uv.lock) [keep]
│       └── ci/functional.yml.jinja           # bullfrog+report_step; runs BOTH lint and test-int [change - G1, C2]
├── template/
│   ├── {% if 'notebooks' in enabled_blocks %}notebooks{% endif %}/
│   │   ├── README.md.jinja                   # 3-verb docs [change for D1.1=B - C1]
│   │   ├── explore.py.jinja                  # starter marimo app (__generated_with="0.25.2") [keep - G9]
│   │   └── stats.py.jinja                    # demo Altair 6.3 chart + optional API_URL branch [keep]
│   ├── examples/{% if example_surfaces['explore-stats'] %}explore-stats{% endif %}/
│   │   ├── README.md.jinja                   # example docs [keep]
│   │   └── notebook.py.jinja                 # PEP 723 standalone marimo app [keep]
│   ├── {% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja
│   │                                         # L55-60 group, L188-198 ignores; no [tool.marimo]; L256 stale comment [change - G3]
│   └── .config/mise/conf.d/{% if 'notebooks' in enabled_blocks %}notebooks.toml{% endif %}.jinja [keep]
├── src/template_tools/adopt.py               # L588-590 _has_notebooks uses glob("*.py") [change - G6]
└── tests/
    ├── integration/test_render_structure.py  # L489 vscode-marimo + L2334 TestNotebooksBlock [keep]
    └── renders/test_render_verbs.py          # no TestNotebooksVerbs runtime/MB002 test [add - G6]
```

```text
Ideal Target Setup (Template + Generator Sources)
├── blocks/
│   ├── core/gitignore.jinja                  # marimo lines removed; clean across all 5 sizes [remove - G7, C4]
│   ├── api/env.example.jinja                 # unchanged (T42 aligned; API_URL lives in notebooks) [keep]
│   ├── python/ci/quality.yml.jinja           # conditional "notebooks" trigger + notebooks:lint in bullfrog job [change - G1, C2]
│   └── notebooks/
│       ├── block.toml                        # keeps [editor] vscode-marimo (live) + ignore=[/notebooks/__marimo__/, __marimo__/] [G4 done, G7]
│       ├── env.example.jinja                 # documents API_URL when 'api' in enabled_blocks [add - G5]
│       ├── mise.toml.jinja                   # {{ all_pkg }} + notebooks:run (C1) + helper-safe lint/examples + app-filtered test-int [change - G2, C1, C3]
│       ├── tools.toml.jinja                  # empty [tools] placeholder (deps locked in uv.lock) [keep]
│       └── ci/functional.yml.jinja           # runs notebooks:test-int only (bullfrog + report_step) [change - G1, C2]
├── template/
│   ├── {% if 'notebooks' in enabled_blocks %}notebooks{% endif %}/
│   │   ├── README.md.jinja                   # documents serve, run, lint, test-int (C1) [change - D1.1=B]
│   │   ├── explore.py.jinja                  # starter marimo app (__generated_with="0.25.2") [keep - G9]
│   │   └── stats.py.jinja                    # demo Altair 6.3 chart + optional API_URL branch [keep]
│   ├── examples/{% if example_surfaces['explore-stats'] %}explore-stats{% endif %}/
│   │   ├── README.md.jinja                   # example docs [keep]
│   │   └── notebook.py.jinja                 # PEP 723 standalone marimo app [keep]
│   ├── {% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja
│   │                                         # adds [tool.marimo.*] (88, uv, ty LSP) when notebooks on; accurate L256 comment [change - G3]
│   └── .config/mise/conf.d/{% if 'notebooks' in enabled_blocks %}notebooks.toml{% endif %}.jinja [keep]
├── src/template_tools/adopt.py               # L588-590 _has_notebooks uses recursive rglob("*.py") [change - G6]
├── docs/concepts/blocks/notebooks.md         # newcomer-first general concept guide (Stage D) [add - C5]
└── tests/
    ├── integration/test_render_structure.py  # L489 vscode-marimo + L2334 TestNotebooksBlock [keep]
    └── renders/test_render_verbs.py          # adds TestNotebooksVerbs (lint, test-int, MB002 failure check) [add - G6]
```

#### 3. Architecture & Execution Flows: Current vs. Ideal

##### Flow Pair A — 4-Stage Zero-SaaS CI Gate & Headless Verification (`G1`, `G2`, `C2`, `C3`)

**Current (2026-11-30 Live):** Notebook-only PRs skip `python-quality` (`format`, `lint`, `types`, `security` + `report_step`), `notebooks:lint` omits `examples/*/notebook.py` and `--ignore-scripts`, and `notebooks:test-int` executes every `*.py` file under `notebooks/` with bare `uv run`.

```mermaid
flowchart LR
    prA["PR touches notebooks only"] --> filterA["changes filter marks notebooks true"]
    filterA --> skipQ["stage-quality skips python-quality and Ruff"]
    skipQ --> funcA["stage-functional runs notebooks-test"]
    funcA --> lintA["notebooks:lint checks notebooks dir only"]
    lintA --> testA["notebooks:test-int runs all py files in notebooks"]
```

**Ideal (Target):** Any notebook change triggers `python-quality` (inside the `bullfrog`-isolated `stage-quality` gate, adding `mise run notebooks:lint` right alongside Ruff, `ty`, and `python:security`), gating the `ubuntu-slim` barrier into `stage-functional` where `notebooks:test-int` runs verified marimo apps with `{{ all_pkg }}`.

```mermaid
flowchart LR
    prI["PR touches notebooks or python"] --> filterI["changes filter triggers python-quality"]
    filterI --> qualI["stage-quality runs ruff security and notebooks:lint"]
    qualI --> gateI["ubuntu-slim stage-quality barrier checks report_step"]
    gateI --> funcI["stage-functional runs notebooks-test"]
    funcI --> testI["notebooks:test-int runs marimo apps with all_pkg"]
```

##### Flow Pair B — Block Composition, Local DX & Tooling Boundaries (`G3`, `G4` Done, `G5`, `G7`)

**Current (2026-11-30 Live):** `blocks/notebooks/block.toml` already defines `[editor]` (`T28`), while `blocks/core/gitignore.jinja` still leaks marimo-dev entries into non-notebook repos, `pyproject.toml.jinja` lacks `[tool.marimo.*]`, and `API_URL` is absent from `.env.example`.

```mermaid
flowchart LR
    coreC["blocks/core/gitignore.jinja"] --> allRepos["Every repo inherits marimo internal ignores"]
    nbC["blocks/notebooks/block.toml"] --> edDone["vscode-marimo extension already live in T28"]
    pyC["pyproject.toml.jinja"] --> noMarimo["No tool.marimo config or ty LSP wiring"]
    statsC["notebooks/stats.py.jinja"] --> undocApi["API_URL read without .env.example entry"]
```

**Ideal (Target):** `blocks/notebooks/` owns its `.gitignore` patterns, VS Code extension recommendation (`T28`), and conditional `API_URL` documentation (`T42`-compatible), while `pyproject.toml.jinja` aligns `[tool.marimo.*]` formatting, `uv`, and `ty` LSP diagnostics cleanly.

```mermaid
flowchart LR
    coreI["blocks/core/gitignore.jinja"] --> cleanCore["Non-notebook repos contain zero marimo ignores"]
    nbI["blocks/notebooks/block.toml"] --> edAndIg["Keeps live vscode-marimo and scopes __marimo__"]
    nbEnv["blocks/notebooks/env.example.jinja"] --> envDoc["Documents API_URL in .env.example when api enabled"]
    pyI["pyproject.toml.jinja"] --> marimoCfg["Configures tool.marimo line_length 88, uv, and ty LSP"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Ideal Action | Gap / Q |
| :--- | :--- | :--- | :--- | :--- |
| `blocks/notebooks/block.toml` | `Block-fragment` (generator source -> `.config/blocks.toml`, `.vscode/`, `.gitignore`, `CODEOWNERS`, `filters.yml`, `labeler.yml`) | Feeds `repo:gen` & `editor_config` in `extensions/blocks.py` | **`[editor]` already applied (`T28`)**; add `"__marimo__/"` in `ignore` | `G4 (Done)`, `G7`, `C4` |
| `blocks/notebooks/mise.toml.jinja` | `Block-fragment` (included in `template/.config/mise/config.toml.jinja`) | Defines `notebooks:serve`, `run` (`D1.1=B`), `lint`, `test-int`; invoked locally and by CI | Add `{{ all_pkg }}` + `notebooks:run` (`C1`); add `--ignore-scripts` + `examples/**/notebook.py` to `lint`; filter `test-int` by `app = marimo.App(` | `G2`, `D1.1=B`, `C1`, `C3` |
| `blocks/notebooks/ci/functional.yml.jinja` | `Block-fragment` (included in `.github/workflows/ci.yml.jinja`) | Runs `notebooks-test` in `stage-functional` (`bullfrog` + `report_step`) | Remove `notebooks:lint` step (moved to `stage-quality`), keep `notebooks:test-int` | `G1`, `C2` |
| `blocks/python/ci/quality.yml.jinja` | `Block-fragment` (included in `.github/workflows/ci.yml.jinja`) | Runs `python-quality` in `stage-quality` (`format` + `lint` + `types` + `security` + `notebooks:lint`) | Conditionally add `"notebooks"` to `ci.when(...)` and run `mise run notebooks:lint` when `'notebooks' in enabled_blocks` | `G1`, `C2` |
| `blocks/notebooks/env.example.jinja` | `Block-fragment` (included in `template/.env.example.jinja`) | Documents `API_URL` (complements `blocks/api/env.example.jinja`) | Create fragment documenting `API_URL` guarded on `'api' in enabled_blocks` | `G5`, `D3.4` |
| `blocks/notebooks/tools.toml.jinja` & `template/.config/mise/conf.d/{% if 'notebooks' in enabled_blocks %}notebooks.toml{% endif %}.jinja` | `Block-fragment` + `Seed-once` (`_skip_if_exists`) | Empty `[tools]` placeholder; tool pins live in `pyproject.toml` / `uv.lock` | Keep as-is | `G9` |
| `blocks/core/gitignore.jinja` | `Block-fragment` (included in `template/.gitignore.jinja`) | Git ignore baseline for every repo size | Remove `marimo/_static/`, `marimo/_lsp/`, and `__marimo__/` from core | `G7`, `C4` |
| `template/{% if 'notebooks' in enabled_blocks %}notebooks{% endif %}/{README.md,explore.py,stats.py}.jinja` | `Template-managed` (`explore.py`, `README.md`) / Demo (`stats.py` stripped by `template:strip`) | Interactive `edit`/`run`, `marimo check`, `notebooks:test-int`, `api` integration | Update `README.md.jinja` task table for `notebooks:run` (`C1`); keep `explore.py` / `stats.py` | `D1.1=B`, `G9`, `C1` |
| `template/examples/{% if example_surfaces['explore-stats'] %}explore-stats{% endif %}/{README.md,notebook.py}.jinja` | `Template-managed` Demo (`template:strip` removes) | `mise run example explore-stats` & `test-examples` via `_examples.py`, plus `notebooks:lint` | Keep template files; bring `notebook.py` under `notebooks:lint` | `G2`, `C3` |
| `template/{% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja` | `Template-managed` (project owns dependencies + `uv.lock`) | `uv sync`, `ruff`, `ty`, `marimo` editor/LSP, `TestNotebooksBlock.test_dependency_group` | Add `[tool.marimo.*]` (`line_length = 88`, `uv`, `ty` LSP) when `notebooks` enabled; fix L256 comment | `G3`, `G9` |
| `uv.lock` (per rendered repo) | `Project-owned` (written by `copier` `_tasks` / `uv lock`, updated by Renovate) | Reproducible `marimo` and `altair` installs across local and CI `python:setup` | Keep project-owned (no change) | `G9` |
| `src/template_tools/adopt.py` + `tests/unit/` | `Generator-only` (`template:adopt` CLI) | Detects `notebooks` block when adopting brownfield repos | Update `_has_notebooks` (`glob("*.py")` -> `rglob("*.py")`, L588–L590) + unit test | `G6`, `D4.2` |
| `tests/integration/test_render_structure.py` & `tests/renders/test_render_verbs.py` | `Generator-only` (`python:test-int` / `test-renders`) | Verifies rendered `notebooks/` apps, dependency group, `vscode-marimo`, `notebooks:lint`, `MB002`, and `notebooks:test-int` | Keep L489 & L2334 checks; add `TestNotebooksVerbs` in `test_render_verbs.py` | `G6`, `D4.2` |
| `docs/concepts/blocks/notebooks.md` (+ `zensical.toml`, `docs/concepts/index.md`) | `Generator-docs` (Stage D) | Newcomer-facing architecture guide covering reactive notebooks, quality gates, trade-offs, and adoption | Author general-first architecture guide (matching finished `python.md` / `web.md` style) | `Stage D`, `C5` |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Already applied on disk (`G4`):** `blocks/notebooks/block.toml:20-21` already recommends `marimo-team.vscode-marimo`, and `test_render_structure.py:489-492` verifies it (landed in `T28`).
- **Quick wins / low-risk additive alignments (`G3`, `G5`, `G6`, `D1.1=B`):** Add `[tool.marimo.*]` and fix the L256 `[tool.ty.src]` comment in `pyproject.toml.jinja`, add `blocks/notebooks/env.example.jinja` (`API_URL`, zero overlap with `T42`'s `blocks/api/env.example.jinja`), update `notebooks/README.md.jinja` for `notebooks:run`, switch `adopt.py` to `rglob("*.py")`, and add `TestNotebooksVerbs`.
- **Structural / template changes (`G1`, `G2`, `G7`):** Conditionally wire `notebooks:lint` into `python-quality` (`blocks/python/ci/quality.yml.jinja` + `blocks/notebooks/ci/functional.yml.jinja`), update `blocks/notebooks/mise.toml.jinja` (with `{{ all_pkg }}`, `notebooks:run`, `--ignore-scripts`, `examples/*/notebook.py`, and `app = marimo.App(` filtering), and clean `blocks/core/gitignore.jinja`. Propagate with `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`, then verify `mise run check`, `mise run self --check`, `mise run test-int`, and `TestNotebooksVerbs`.
- **Backwards compatibility & migration impact:**
  - **No `copier.yml` `_migrations` script needed:** Existing rendered repos using `notebooks` receive the updated `ci.yml`, `.config/mise/config.toml`, `pyproject.toml`, `.vscode/extensions.json`, `.env.example`, and `.gitignore` cleanly through standard `copier update` merges (`.config/mise/conf.d/notebooks.toml` stays untouched under `_skip_if_exists`). `T34` runs last across the program to ensure Copier metadata and adoption logic stay synchronized.
  - **Release-note caution for `G1`:** Mention in `CHANGELOG.md` that notebook-only PRs now trigger `python-quality` (Ruff/`ty`/`python:security`/`marimo check --strict`), so downstream repos with unformatted pre-existing notebooks may see Ruff findings on their next notebook PR.
- **Cross-topic dependencies & alignment (`T01`–`T42`, `T34`):**
  - **`T01`–`T40` (Finished):** Aligned with `T10` 4-stage zero-SaaS CI (`bullfrog`, `ubuntu-slim` gates, `ci.report_step`), `T28` (`block.toml [editor]` live + `.gitignore` hygiene), `T29` (`test_render_verbs.py` patterns), and `T30` (`pyproject.toml.jinja` + `python:security` + `{{ all_pkg }}` workspace tasks + newcomer-focused concept-doc format).
  - **`T41` & `T42` (In Progress):** Aligned Stage D concept-doc framing with `docs/concepts/blocks/web.md` (`T41`) and verified zero `API_URL` conflict against live `blocks/api/env.example.jinja` (`T42`).
  - **`T34` (Scheduled Last):** Coordinator/Copier pass runs last after `T41`–`T44` complete; `adopt.py` `_has_notebooks` `rglob("*.py")` update stays compatible with `T34`.
- **What we intentionally keep as-is (`G8` WASM/`pytest` omission, `G9`):**
  - Avoid adding `notebooks:export` (`html-wasm` fails on native `python-ext` or live `API_URL` calls) or `pytest` notebook tasks (document both in Stage D instead), and keep `"marimo>=0.25,<0.26"` + `"altair>=6.3,<7"` locked in `pyproject.toml.jinja` / `uv.lock`.

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write `docs/concepts/blocks/notebooks.md` until confirmation points `C1`–`C5` below are approved.

### Interactive Decision Package Cross-Reference

An offline interactive HTML decision package lives at `.renders/decision-44-notebooks.html` (gitignored). It maps `4` **Settled Defaults** (`S1`–`S4`), your `10` **Submitted Decisions** (`D1.1=B`, `D1.2=A`, `D2.1=A`, `D3.1–D3.4=A`, `D4.1–D4.3=A`, with `D3.3` already applied live in `T28`), and `5` **Confirmation Points** (`L5`: `C1`–`C5`) before Stage C/D execution:

- **`L1`–`L4` Submitted Picks:** `D1.1=B` (`notebooks:run`), `D1.2=A` (`>=0.25,<0.26`), `D2.1=A` (`python-quality` + `notebooks:lint`), `D3.1=A` (helper-safe `lint`/`test-int`), `D3.2=A` (`[tool.marimo.*]` + L256 comment), `D3.3=A` *(already live in `T28`)*, `D3.4=A` (`API_URL` in `blocks/notebooks/env.example.jinja`), `D4.1=A` (clean `core/gitignore.jinja`), `D4.2=A` (`TestNotebooksVerbs` + `rglob`), `D4.3=A` (`altair` default).
- **`L5` Confirmations Needed Before Stage C/D:** `C1` (`notebooks:run` task shape), `C2` (conditional `python-quality` 4-stage CI wiring), `C3` (`{{ all_pkg }}` + Bash 3.2 scope), `C4` (refreshing `.gitignore` snapshots now), `C5` (general-first Stage D concept essay framing).

### Submitted Initial Decisions (`2026-11-30`)

- **Picks received (`0` conflicts):** `D1.1: B`, `D1.2: A`, `D2.1: A`, `D3.1: A`, `D3.2: A`, `D3.3: A` *(already applied in `T28`)*, `D3.4: A`, `D4.1: A`, `D4.2: A`, `D4.3: A`, `SETTLED_OVERRIDES: none`.
- **Stage D reframing directive:** Author `docs/concepts/blocks/notebooks.md` around the general reactive-notebook approach, rationale, and portability for newcomers (consistent with `T30`'s `python.md` and `T41`'s `web.md`), rather than over-indexing on internal gap-analysis history.

### Disposition per Gap

| Gap | Proposed Path Forward (Target Files & Flows) | Disposition | Rationale | Cost (Adopt vs. Leave) |
| :--- | :--- | :--- | :--- | :--- |
| **G1** *(Flow Pair A; `D2.1=A`, `C2`)* | Conditionally include `"notebooks"` in `blocks/python/ci/quality.yml.jinja` (`ci.when(...)` when `'notebooks' in enabled_blocks`), run `mise run notebooks:lint` there alongside `python:security`, and remove duplicate `notebooks:lint` from `blocks/notebooks/ci/functional.yml.jinja`. | `Adopt (Change System)` | Notebook-only PRs currently skip Ruff/`ty`/`python:security` and fail late in `stage-functional` ([marimo Lint Rules](https://docs.marimo.io/guides/lint_rules/)), while keeping `ci.yml` zero-SaaS and free of extra runners. | **Adopt:** Edits 2 `Block-fragment` files; refreshes `polyglot/.github/workflows/ci.yml` snapshot (protected path). **Leave:** Unformatted/insecure notebook PRs pass `stage-quality`. |
| **G2** *(Flow Pair A; `D3.1=A`, `C3`)* | Update `blocks/notebooks/mise.toml.jinja` (`Block-fragment`) to pass `{{ all_pkg }}` (`--all-packages`), use `--ignore-scripts` and empty-safe Bash 3.2 collection over `notebooks` and `examples/*/notebook.py`, and filter `notebooks:test-int` by `app = marimo.App(`. | `Adopt (Change System)` | Matches [marimo `check` CLI](https://docs.marimo.io/guides/lint_rules/), brings workspace parity with `blocks/{python,api}/mise.toml.jinja`, and keeps helper modules safe. | **Adopt:** Edits 1 `Block-fragment`; updates `polyglot/.config/mise/config.toml` snapshot (protected path). **Leave:** Helpers break `lint`/`test-int`. |
| **G3** *(Flow Pair B; `D3.2=A`)* | Add `[tool.marimo.formatting]` (`line_length = 88`), `[tool.marimo.package_management]` (`manager = "uv"`), `[tool.marimo.diagnostics]` (`enabled = true`), and `[tool.marimo.language_servers.ty]` (`enabled = true`) to `template/{% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja` when `'notebooks' in enabled_blocks`, and fix line `256`'s comment. | `Adopt (Change System)` | Aligns editor line length (`88`) with Ruff and wires `uv` + `ty` LSP diagnostics per [marimo Configuration](https://docs.marimo.io/guides/configuration/) and [LSP Docs](https://docs.marimo.io/guides/editor_features/language_server/). | **Adopt:** Edits 1 `Template-managed` file + `polyglot/pyproject.toml` snapshot. **Leave:** `uv`/`ty` LSP stays unconfigured and L256 comment stays wrong. |
| **G4** *(Flow Pair B; `D3.3=A`)* | `blocks/notebooks/block.toml:20-21` defines `[editor]` with `extensions = ["marimo-team.vscode-marimo"]`. | `Already Applied (Verified 2026-11-30; T28)` | Live on disk in `block.toml`, `polyglot/.vscode/extensions.json:19`, and `test_render_structure.py:489-492`. | **None:** Zero Stage C work needed. |
| **G5** *(Flow Pair B; `D3.4=A`)* | Add `blocks/notebooks/env.example.jinja` (`Block-fragment`) documenting `API_URL` when `'api' in enabled_blocks` (verified zero overlap with `blocks/api/env.example.jinja` from `T42`). | `Adopt (Change System)` | Satisfies `AGENTS.md` convention without coupling `blocks/api/`. | **Adopt:** Adds 1 small `Block-fragment` + updates `polyglot/.env.example` snapshot. **Leave:** `API_URL` remains undocumented. |
| **G6** *(Verification & Adoption; `D4.2=A`)* | Add `TestNotebooksVerbs` to `tests/renders/test_render_verbs.py` (`notebooks:lint`, `notebooks:test-int`, negative `MB002` check) and update `src/template_tools/adopt.py:588-590` from `glob("*.py")` to `rglob("*.py")` (+ unit test). | `Adopt (Change System)` | Closes render-test parity gap (`T29`) and aligns `template:adopt` (`T34`) with nested notebook folders. | **Adopt:** Edits 2–3 `Generator-only` Python/test files; zero snapshot churn. **Leave:** Notebook verbs lack render tests. |
| **G7** *(Flow Pair B; `D4.1=A`, `C4`)* | Remove `marimo/_static/`, `marimo/_lsp/`, and `__marimo__/` from `blocks/core/gitignore.jinja:246-248` and add `"__marimo__/"` to `blocks/notebooks/block.toml:18` `ignore`. | `Adopt (Change System)` | Stops leaking marimo-library-internal and notebook ignores into non-notebook renders (`T28`). | **Adopt:** Edits 2 `Block-fragment` files; refreshes root `.gitignore` + 4 example snapshots. **Leave:** Extra lines remain in `core`. |
| **G8** *(Flow Pair A; `D1.1=B`, `C1`)* | Add block-local `[tasks."notebooks:run"]` (`uv run{{ all_pkg }} marimo run notebooks`) in `blocks/notebooks/mise.toml.jinja`, update `template/.../notebooks/README.md.jinja`, and keep `html-wasm` / `pytest` out of default verbs. | `Adopt D1.1=B + Document WASM/pytest` | Supports read-only local app viewing (`D1.1=B`) without polluting `ROOT_VERBS` or breaking native `python-ext` / `API_URL` polyglot renders. | **Adopt:** Adds 1 block-local task + 1 README row; documents `html-wasm` / `pytest` in Stage D. |
| **G9** *(Dependency Pins; `D1.2=A`, `D4.3=A`)* | Keep `"marimo>=0.25,<0.26"` (`__generated_with = "0.25.2"`) and `"altair>=6.3,<7"` in `pyproject.toml.jinja` (`uv.lock` `Project-owned`). | `Keep (Document Rationale)` | Already tracks latest upstream releases (`0.25.2` / `6.3.0`) well above `2026` RCE fixes (`0.23.0`, `0.23.15`). | **Keep:** Zero churn. |

### Planned Stage C System Changes

> [!WARNING]
> **Protected Paths Notice (`AGENTS.md`):** Applying `G1` and `G2` modifies `Block-fragment` templates (`blocks/python/ci/quality.yml.jinja`, `blocks/notebooks/ci/functional.yml.jinja`, `blocks/notebooks/mise.toml.jinja`) whose rendered outputs are `.github/workflows/ci.yml` and `.config/mise/config.toml` — both listed as maintainer-protected paths in `AGENTS.md`. Explicit Stage B confirmation covers these changes.

- [x] **G4 (`Flow Pair B`, `D3.3=A`):** Already applied live on disk via `T28` (`blocks/notebooks/block.toml:20-21` + `test_render_structure.py:489-492`).
- [x] **G1 (`Flow Pair A`, `D2.1=A`, `C2=A`):** Edited `blocks/python/ci/quality.yml.jinja` (`Block-fragment`) to conditionally add `"notebooks"` to `ci.when(...)` and run `mise run notebooks:lint` when `'notebooks' in enabled_blocks`, and removed duplicate `notebooks:lint` from `blocks/notebooks/ci/functional.yml.jinja` (`Block-fragment`).
- [x] **G2 & D1.1=B (`Flow Pair A`, `D3.1=A`, `C1=A`, `C3=A`):** Edited `blocks/notebooks/mise.toml.jinja` (`Block-fragment`) to add `[tasks."notebooks:run"]`, pass `{{ all_pkg }}` (`--all-packages`), run Bash 3.2 empty-safe `notebooks:lint` (`--ignore-scripts` with `${targets[@]+"${targets[@]}"}` over `notebooks/` and `examples/**/notebook.py`), and filter `notebooks:test-int` by `app = marimo.App(`. Updated `template/{% if 'notebooks' in enabled_blocks %}notebooks{% endif %}/README.md.jinja` and added `__generated_with = "0.25.2"` to `template/examples/{% if example_surfaces['explore-stats'] %}explore-stats{% endif %}/notebook.py.jinja` (uncovered by `TestNotebooksVerbs`).
- [x] **G3 (`Flow Pair B`, `D3.2=A`):** Edited `template/{% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja` (`Template-managed`) to add `[tool.marimo.{formatting,package_management,diagnostics,language_servers.ty}]` when `'notebooks' in enabled_blocks` and fix `[tool.ty.src]`'s comment.
- [x] **G5 (`Flow Pair B`, `D3.4=A`):** Created `blocks/notebooks/env.example.jinja` (`Block-fragment`) documenting `API_URL` when `'api' in enabled_blocks`.
- [x] **G6 (`Adopt & Tests`, `D4.2=A`):** Edited `src/template_tools/adopt.py` (`_has_notebooks` `rglob("*.py")`), added `TestInferPolyglot.test_nested_notebooks_detected` in `tests/integration/test_adopt.py`, expanded `TestNotebooksBlock` in `tests/integration/test_render_structure.py`, and added `TestNotebooksVerbs` in `tests/renders/test_render_verbs.py`.
- [x] **G7 (`Flow Pair B`, `D4.1=A`, `C4=A`):** Edited `blocks/core/gitignore.jinja` (removed `marimo/_static/`, `marimo/_lsp/`, `__marimo__/`) and `blocks/notebooks/block.toml` (added `"__marimo__/"` to `ignore`).
- [x] Propagated via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots` (`general`, `minimal`, `polyglot`, `python`) + added `CHANGELOG.md` migration note.
- [x] Verified via `mise run self --check`, `mise run test-renders -- -k "polyglot and TestNotebooksVerbs"` (`3 passed`), targeted `python:test-int` (`TestNotebooksBlock`, `TestShellPortability`, `TestInferPolyglot`, `test_matches_snapshot`), and docs checks.

### Confirmation Points Before Stage C/D (`C1`–`C5`)

1. **C1 (`D1.1=B` — `notebooks:run` task shape & loopback binding):**
   - *Option A (Recommended):* Keep `notebooks:run` block-local (`uv run{{ all_pkg }} marimo run notebooks`, omitted from `block.toml` `verbs` / root fan-out like `notebooks:serve` and `api:serve`) and update `template/.../notebooks/README.md.jinja` to list all four tasks (`serve`, `run`, `lint`, `test-int`).
   - *Option B:* Same as A plus explicit `--host 127.0.0.1` on both `notebooks:serve` and `notebooks:run`.
   - *Option C:* Revert `D1.1` to the 3-verb core and document `marimo run` in Stage D only.
2. **C2 (`G1` / `D2.1=A` — 4-stage zero-SaaS CI wiring inside `python-quality`):**
   - *Option A (Recommended):* Conditionally add `"notebooks"` to `ci.when(...)` and run `mise run notebooks:lint` right after `python:security` inside `blocks/python/ci/quality.yml.jinja` (`bullfrog` + `ci.report_step`), keeping `blocks/notebooks/ci/functional.yml.jinja` focused solely on `notebooks:test-int`. Leaves non-notebook `python` repos untouched with zero extra runners or external SaaS dependencies.
   - *Option B:* Create a separate `blocks/notebooks/ci/quality.yml.jinja` (`notebooks-quality` job) while adding `"notebooks"` trigger to `python-quality` (+1 runner boot and `uv sync`).
3. **C3 (`G2` / `D3.1=A` — Polyglot `--all-packages` parity & Bash 3.2 collection):**
   - *Option A (Recommended):* Add `all_pkg = ' --all-packages' if workspace else ''` (matching `blocks/{python,api}/mise.toml.jinja`) to all 4 notebook tasks, use Bash 3.2–safe file discovery for `notebooks` + `examples/*/notebook.py` (empty-safe after `template:strip`) with `--ignore-scripts`, and filter `notebooks:test-int` via `grep -q "app = marimo.App("`.
   - *Option B:* Keep bare `uv run` without `{{ all_pkg }}` while applying the same `--ignore-scripts`, examples, and `marimo.App(` filter.
4. **C4 (`G7` / `D4.1=A` — Cross-size `.gitignore` snapshot cleanup timing):**
   - *Option A (Recommended):* Remove lines 246–248 from `blocks/core/gitignore.jinja` now, add `"__marimo__/"` to `blocks/notebooks/block.toml`, and refresh root `.gitignore` plus `minimal`/`general`/`python`/`polyglot` snapshots before `T34` finalizes Copier.
   - *Option B:* Defer `blocks/core/gitignore.jinja` to keep non-notebook `.gitignore` snapshots untouched.
5. **C5 (Stage D Concept Doc Framing — General-first newcomer guide):**
   - *Option A (Recommended):* Author `docs/concepts/blocks/notebooks.md` matching finished `T30` (`python.md`) and `T41` (`web.md`): (1) Why Imperative Notebooks Drift (`Pimentel` + `2026` CVEs + JSON diffs); (2) Reactive DAG Architecture & 4-Stage Lifecycle Overview; (3) Four Core Design Pillars (Plain-Python DAGs + PEP 723, Two-Layer `ruff` + `marimo check` & Selective Execution, `uv`/CVE Pins/LSP/IDE, Altair/Narwhals/VegaFusion); (4) Trade-Offs & Alternatives + When to Adapt; (5) Adopting Externally and Extending Internally; (6) See Also — keeping internal Stage B gap history solely in `plans/research/44-notebooks.md`.
   - *Option B:* Same 6 sections plus a short appendix table mapping internal `markurtz/template` generator files (`block.toml`, `adopt.py`, `TestNotebooksVerbs`).

### Sign-Off Record

- **Decision Status:** `Approved`
- **Approved By:** `Maintainer`
- **Date:** `2026-11-30`
- **Notes:** `Approved DECISIONS: T44 — D1.1=B, D1.2=A, D2.1=A, D3.1=A, D3.2=A, D3.3=A (already live in T28), D3.4=A, D4.1=A, D4.2=A, D4.3=A, C1=A, C2=A, C3=A, C4=A, C5=A; SETTLED_OVERRIDES: none.`

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:**
  - `blocks/python/ci/quality.yml.jinja` & `blocks/notebooks/ci/functional.yml.jinja` (Stage 1 `"notebooks"` trigger + `mise run notebooks:lint` inside `python-quality`; deduplicated `notebooks-test`).
  - `blocks/notebooks/mise.toml.jinja` & `template/{% if 'notebooks' in enabled_blocks %}notebooks{% endif %}/README.md.jinja` (`notebooks:run`, `{{ all_pkg }}`, Bash 3.2 empty-safe `--ignore-scripts` linting over `notebooks/` and `examples/**/notebook.py`, `app = marimo.App(` execution filter).
  - `template/examples/{% if example_surfaces['explore-stats'] %}explore-stats{% endif %}/notebook.py.jinja` (added `__generated_with = "0.25.2"` matching `notebooks/{explore,stats}.py.jinja` so `marimo check --strict` passes on rendered examples).
  - `template/{% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja` (`[tool.marimo.{formatting,package_management,diagnostics,language_servers.ty}]` and corrected `[tool.ty.src]` comment).
  - `blocks/notebooks/env.example.jinja` (conditional `API_URL` documentation when `'api' in enabled_blocks`).
  - `blocks/core/gitignore.jinja` & `blocks/notebooks/block.toml` (removed marimo ignores from `core` and scoped `"__marimo__/"` to `notebooks` `ignore`).
  - `src/template_tools/adopt.py` (`_has_notebooks` `rglob("*.py")`), `tests/integration/test_adopt.py` (`test_nested_notebooks_detected`), `tests/integration/test_render_structure.py` (`TestNotebooksBlock`), `tests/renders/test_render_verbs.py` (`TestNotebooksVerbs`), `CHANGELOG.md`, root `.gitignore`, and all 4 snapshots (`general`, `minimal`, `polyglot`, `python`).
- **Checks Run:**
  - `mise run self && mise run format && mise run snapshots`: passed (`self-hosted files are current`; all 4 snapshots refreshed).
  - `mise run test-renders -- -k "polyglot and TestNotebooksVerbs"`: `3 passed in 145.12s` (`notebooks:lint`, `notebooks:test-int`, and `test_lint_rejects_mb002_and_ignores_helpers`).
  - `mise run python:test-int`: targeted `561`-item suite (`TestNotebooksBlock`, `TestShellPortability`, `TestInferPolyglot`, `test_matches_snapshot`) passed with `0` assertion failures (`335 passed, 223 skipped`, with sequential `-n 0` confirmation on `polyglot`, `pairwise-41`, and `pairwise-43`: `57 passed, 33 skipped`).

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/blocks/notebooks.md` *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile, general-first framing per `C5=A`)*
- **Shared File Updates:** `zensical.toml` (`nav` under `"Blocks and polyglot stacks"`), `docs/concepts/index.md` (`Blocks and polyglot stacks` list), `.config/vale/styles/config/vocabularies/Project/accept.txt` (`Chattopadhyay`, `(?i)dataframes?`, `Jupyter('s)?`, `Jupytext`, `Pimentel`, `Polars`, `Quaranta`), [PRD](../docs-deep-dives-prd.md) (`T44` -> `Done`)
- **Verification Results:**
  - `mise run docs:prose`: `0 errors, 0 warnings and 0 suggestions in 96 files`
  - `mise run docs:build`: `No issues found` (`Build finished in 157.48s`)
  - `mise run docs:links`: `18262 Total`, `2438 Unique`, `16342 OK`, `0 Errors`, `1920 Excluded`
  - `mise run self --check`: `self-hosted files are current`
  - Final post-edit `format --check` and `check` gates verified after brief/PRD sync.

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
