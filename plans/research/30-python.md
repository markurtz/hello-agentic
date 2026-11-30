<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T30` — The `python` Block: Packaging & Quality Gates

- **Task ID:** `T30` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/blocks/python.md`
- **Priority / Scope:** `P3` · `R+O`
- **Current Stage:** `Done` *(Stages A–D complete — `C1: B`, `C2: A`, `C3: C`, `C4: A`, `D1.1`–`D4.2 = A`; protected `.config/mise/` template diffs staged in `.renders/t30-protected-patches.patch`)*
- **Interactive Decision Package:** `.renders/decision-30-python.html` *(gitignored standalone HTML)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** Approved (`DECISIONS: T30 (Round 2)`) on `2026-11-29`

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

Modern Python package engineering converges on declarative metadata in `pyproject.toml`, strict isolation between source code and installed distributions, single-binary Rust tooling for linting/formatting/resolution, and multi-layered artifact and provenance gates before publishing.

- **Use `pyproject.toml` with a `src/` layout and PEP 561 `py.typed` marker:** The [PyPA `src` layout vs. flat layout guide](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/) recommends nesting importable packages under `src/<pkg>/` rather than the repository root so test runners (`pytest`) cannot accidentally import uninstalled working-tree files instead of the built or editable package. Libraries expose inline type annotations via a `py.typed` marker file ([PEP 561](https://peps.python.org/pep-0561/)) and the `"Typing :: Typed"` classifier.
- **Standardize licensing with PEP 639 and dev tools with PEP 735 `[dependency-groups]`:** [PEP 639](https://peps.python.org/pep-0639/) (`Final`, Core Metadata 2.4) replaces legacy `[project].license` tables and `License ::` trove classifiers with a single SPDX expression (`license = "Apache-2.0"`) and explicit `license-files` globs. [PEP 735](https://peps.python.org/pep-0735/) (`Final`) moves test, lint, and docs dependencies into `[dependency-groups]` rather than abusing `[project.optional-dependencies]` or tool-specific tables like `tool.uv.dev-dependencies` (which `uv` has deprecated).
- **Commit `uv.lock`, pair it with `exclude-newer` cooldowns, and verify `--locked`:** `uv.lock` provides deterministic, cross-platform, hash-verified resolution across dependency groups and workspaces ([`uv` Lockfile Docs](https://docs.astral.sh/uv/concepts/projects/sync/)), while [PEP 751](https://peps.python.org/pep-0751/) (`pylock.toml`) serves as an export/install interchange format. To defend against "Golden Hour" malicious PyPI releases, teams pair [`[tool.uv] exclude-newer`](https://docs.astral.sh/uv/reference/settings/#exclude-newer) cooldowns (for example `"3 days"` or `"7 days"`, aligned with Renovate's `minimumReleaseAge` per [Renovate `pep621` Docs](https://docs.renovatebot.com/modules/manager/pep621/)) with `--locked` / `uv lock --check` enforcement in CI and local lint gates.
- **Derive dynamic versions from Git tags with `.git_archival.txt` fallback:** `uv`'s native [`uv_build`](https://docs.astral.sh/uv/concepts/build-backend/) backend became `uv init`'s default in `uv 0.12.0` (mid-2026), but requires a static `version` in `pyproject.toml` and does not support Git-tag dynamic versioning. Projects deriving versions from Git tags therefore use extensible backends such as `hatchling` (paired with `hatch-vcs` or `gitversioned`) or `setuptools` (`setuptools-scm`), alongside `.git_archival.txt` (`export-subst` in `.gitattributes`) so `git archive` source tarballs still resolve their version.
- **Consolidate linting/formatting in `ruff` and pair fast Rust type checking with conformance backstops:** [`ruff`](https://docs.astral.sh/ruff/rules/) (`v0.17.6`) replaces Flake8, Black, isort, pyupgrade, and Bandit in a single binary; teams disable formatter-conflicting rules (`COM812`, `ISC001`) and curate explicit rule prefixes. In late 2026, Rust type checkers—Astral's [`ty`](https://github.com/astral-sh/ty/releases) (`0.0.x` beta) and Meta's [`pyrefly`](https://github.com/facebook/pyrefly/releases) (`v1.5.0`)—deliver order-of-magnitude speedups alongside [`basedpyright`](https://github.com/DetachHead/basedpyright/releases) (`v1.40.2`) and [`mypy`](https://github.com/python/mypy) (`2.4.1`, multi-core `--num-workers`).
- **Gate releases with pre-build, artifact-inspection, wheel E2E, OIDC, and PEP 740 attestations:** Packaging pipelines validate `pyproject.toml` (`validate-pyproject`) before building, inspect wheels and sdists (`twine check --strict`, `check-wheel-contents`, `pydistcheck`), test the built wheel in an isolated environment (`--no-sync` / `--isolated`), and publish via `pypa/gh-action-pypi-publish` with `id-token: write` OIDC Trusted Publishing—which automatically emits [PEP 740](https://peps.python.org/pep-0740/) Sigstore digital attestations.
- **Adopt pytest 9 native TOML, branch coverage (`sysmon`), Sybil doc tests, and profiled Hypothesis:** [`pytest` `9.0+`](https://docs.pytest.org/en/stable/reference/customize.html) introduces native `[tool.pytest]` TOML configuration and `strict = true`. [`coverage.py`](https://coverage.readthedocs.io/en/latest/cmd.html) defaults to Python's `sys.monitoring` (`sysmon`) core on Python `3.14+` including branch coverage. [`Sybil`](https://sybil.readthedocs.io/en/latest/) tests Markdown fenced code blocks with shared per-file namespaces, and `Hypothesis` separates fast local `dev` profiles from deeper `ci` profiles.

### Authoritative Specifications, Standards & Frameworks

- **[Python Release Cycle (`devguide.python.org`)](https://devguide.python.org/versions/):** Tracks active support phases as of `2026-11-24`: Python `3.10` reached End-of-Life (`2026-10-01`, released `2021-10-04`); `3.11`, `3.12`, and `3.13` are in security-only phase (EOL `2027-10`, `2028-10`, `2029-10`); `3.14` (`2025-10-07`, EOL `2030-10`) and `3.15` (`2026-10-09`, EOL `2031-10`) are in bugfix phase.
- **[PEP 639 — Improving License Clarity with Better Package Metadata](https://peps.python.org/pep-0639/) (`Final`, accepted `Aug 2024`, Core Metadata `2.4`):** Standardizes SPDX expressions in `[project].license` and glob lists in `[project].license-files`, deprecating `License ::` classifiers.
- **[PEP 735 — Dependency Groups in `pyproject.toml`](https://peps.python.org/pep-0735/) (`Final`, accepted `2024-10-10`):** Standardizes `[dependency-groups]` and `{ include-group = "..." }` for non-distributed test, lint, and docs tools; supersedes `uv`'s deprecated `[tool.uv] dev-dependencies`.
- **[PEP 751 — A File Format to Record Python Dependencies (`pylock.toml`)](https://peps.python.org/pep-0751/) (`Accepted`, `2025-03-31`):** Standardizes cross-tool lockfile interchange (`pylock.toml`). `uv` supports exporting (`uv export --format pylock.toml`) and installing from `pylock.toml` while retaining `uv.lock` natively for multi-package workspaces and dependency groups ([`uv` Docs](https://docs.astral.sh/uv/)).
- **[PEP 740 — Index Support for Digital Attestations](https://peps.python.org/pep-0740/) (`Final`):** Defines Sigstore/in-toto digital attestations on PyPI binding wheels and sdists to their source repository, workflow, and commit. [`pypa/gh-action-pypi-publish`](https://github.com/pypa/gh-action-pypi-publish/releases) (`v1.11.0+` / `v1.14.x`) emits PEP 740 attestations automatically when using OIDC Trusted Publishing (`id-token: write`).
- **[PyPA `src/` Layout Guide](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/) & [PEP 561](https://peps.python.org/pep-0561/):** Recommends `src/` layout to prevent local import shadowing and specifies `py.typed` markers for typed distributions.
- **[Python Typing Specification Conformance Suite (`python/typing`)](https://github.com/python/typing):** Shared suite (~146 conformance tests) benchmarking type checkers across generics, protocols, overloads, and narrowing (`pyrefly v1.5.0` at 100%, `pyright` ~97%, `mypy` ~58–75%, `ty` beta iterating weekly).
- **[Hatchling Build Configuration (`hatch.pypa.io`)](https://hatch.pypa.io/latest/config/build/):** Documents that Hatchling respects `.gitignore` by default for sdists and **always** includes `/pyproject.toml`, `/hatch.toml`, `/hatch_build.py`, `/.gitignore` (or `/.hgignore`), the `readme`, and `license-files` even when matched by `exclude`.
- **[Renovate `pep621` Manager (`docs.renovatebot.com`)](https://docs.renovatebot.com/modules/manager/pep621/):** Parses `project.dependencies`, `optional-dependencies`, and PEP 735 `dependency-groups`, updates `uv.lock`, and explicitly recommends aligning `minimumReleaseAge` with `uv`'s `exclude-newer` so lockfile maintenance does not conflict with age thresholds.

#### Current State of Repository Tooling (Verified `2026-11-24`)

| Tool / Standard | Repo Pin | Latest Verified (`2026-11-24`) | Notes & Deprecations |
| :--- | :--- | :--- | :--- |
| **`uv`** | `0.13.10` (`core.toml:31`; `0.13.9` on `2026-11-24`) | `0.13.8` (`2026-11-12`) / `0.13.10` (`2026-11-24`, per T07) | `0.13.0` made Python 3.15 default; `tool.uv.dev-dependencies` deprecated; `uv audit` & `malware-check` are preview; `GHSA-hq85-5cpj-mr62` patched in `>=0.13.4`. |
| **`hatchling`** | `>=1.33` (template) / `>=1.27` (root) | `1.33.0` | Current. Always ships `.gitignore` in sdists even if excluded. |
| **`gitversioned`** | `0.3.1` / `>=0.3.1` | `0.3.1` | Author's own PEP 440 + multi-file versioning tool (`markurtz/git-versioned`). |
| **`ruff`** | `>=0.17,<1` (`0.17.6` locked) | `v0.17.6` (`2026-11-19`) | Current. `"C"` selects `C4`+`C90`; `convention = "pep257"` disables `D203` & `D213`. |
| **`ty`** | `>=0.0.107` (`0.0.107` locked) | `0.0.107` (`2026-11-18`) | Beta (`0.0.x`); checks unannotated bodies by default; fast incremental LSP. |
| **`mypy` *(swap)*** | Comment `>=2.4,<3` (task unpinned) | `2.4.1` (`Oct 2026`) | `2.0.0` (`May 2026`) added multi-core `--num-workers`. |
| **`pytest`** | `>=9.0.3,<9.2` (`T29` cap in both root & template `pyproject.toml`, `2026-11-29`) | `9.2.0` (`2026-10-27`) | `9.0+` adds native `[tool.pytest]` TOML and `strict = true`; `<9.2` preserves `pytest-xdist#1388` `loadgroup`. |
| **`pytest-cov` / `coverage`** | `pytest-cov>=7.1,<8` (`7.1.0` / `7.17.4` locked) | `7.1.0` / `7.17.5` | `sysmon` (`sys.monitoring`) is default on Python `3.14+` including branches. |
| **`diff-cover`** | `>=11.0,<12` (`11.0.4` locked) | `11.0.4` (locked) / `11.0.1+` | `10.4.0` (`2026-07-21`) added `--branch-coverage`; `10.6.0` (`2026-09-21`) added `--minimum-change`. |
| **`pytest-xdist`** | `>=3.8,<4` (`3.8.0` locked) | `3.8.0` | Current. |
| **`pytest-asyncio`** | `>=1.5,<2` | `1.5.0` (`2.0.0a1` `2026-11-13`) | `2.0.0a1` removes `scope` kwarg, errors on `@pytest.fixture` async, drops Python `<=3.10`. |
| **`pytest-rerunfailures`** | `>=16.7,<17` | `16.7` | `16.6.1` (`2026-09-03`) fixed pytest 9 subtests/teardown. |
| **`pytest-mock` / `respx`** | `>=3.17,<4` / `>=0.23` | `3.17.0` / `0.23.1` | Current. |
| **`sybil`** | `>=10.1,<11` | `10.2.0` (`2026-11-22`) | Current. Executes Markdown fenced Python blocks with shared per-file namespace. |
| **`hypothesis`** | `>=6.170,<7` (opt-in `fuzzing`) | `6.170.15` (`Nov 2026`) | Current. |
| **`validate-pyproject`** | `0.27` (`uvx_args = "--with packaging"`) | `0.27` (`2026-10-22`) | Current, but `uvx_args` breaks `mise lock --check` / `--locked` (per `mise` `pypi` backend docs). |
| **`twine`** | `7.0.0` | `7.0.0` (`2026-07-27`) | Current. `7.0.0` removed legacy MD5 upload digests. |
| **`check-wheel-contents` / `pydistcheck` / `pip-licenses`** | `0.6.3` / `0.11.3` / `5.5.5` | `0.6.3` / `0.11.3` / `5.5.5` (`Mar 2026` LTS) | Current (`pip-licenses 5.5.x` is stable LTS before `6.x` pre-releases). |
| **`gh-action-pypi-publish`** | `v1.14.3` (SHA-pinned) | `v1.14.x` | Active. Auto-generates PEP 740 attestations under OIDC. |
| **`pyrefly` *(alt)*** | — | `v1.5.0` (`2026-11-18`) | Meta Rust type checker; 100% typing conformance suite score (146/146). |
| **`basedpyright` *(alt)*** | — | `v1.40.2` (`Oct 2026`) | Tracks Pyright `1.1.414`; dropped Python 3.8–3.9. |
| **`Poetry` / `PDM` / `Hatch` / `Flit` *(alts)*** | — | `2.5.0` (`Sep 2026`) / `2.22–2.23` / `v1.18.2` (`Oct 2026`) / `4.2.0` (`Oct 2026`) | Active alternatives (`hatch-vcs 0.5.0`, `setuptools-scm 10.3.x` `Sep 2026`). |

### Common Production Setups & Trade-Off Patterns

| Decision Area | Adopted Pattern | Major Alternatives & Strongest Case For Each | Failure Modes / Trade-Offs |
| :--- | :--- | :--- | :--- |
| **Environment & Lockfile** | `uv` + `uv.lock` + PEP 735 `[dependency-groups]` | **Poetry `2.5.0`**: integrated build + lock + publish CLI for pure-Python repos. **PDM `2.23`**: PEP 582/621 pioneer with native `uv` mode. **Hatch `v1.18.2`**: matrix environment automation. **Pixi**: conda-forge + PyPI C-extension reproducibility. | `uv.lock` is tool-specific (mitigated by `uv export --format pylock.toml`); `uv` integrates cleanly with Cargo/pnpm polyglot repos via `mise`. |
| **Build Backend & Versioning** | `hatchling` + `gitversioned` + `.git_archival.txt` | **`uv_build`**: zero-dependency Rust speed inside `uv`, default in `uv init` (`0.12+`). **`hatch-vcs` (`0.5.0`)** / **`setuptools-scm` (`10.3.x`)**: PyPA-standard Git-tag versioning without custom tooling. **`flit_core` (`4.2.0`)**: minimal pure-Python backend. | `uv_build` cannot derive dynamic versions from Git tags; `gitversioned` requires trusting a smaller author-maintained tool instead of `hatch-vcs`, though it unifies polyglot tag stamping. |
| **Type Checker** | `ty` (`0.0.107` beta) + `PYTHON_TYPES=mypy` swap | **`pyrefly` (`v1.5.0`)**: Rust speed *and* 100% typing spec conformance + framework inference. **`basedpyright` (`v1.40.2`)**: strict Pyright defaults + IDE parity. **`mypy` (`2.4.1`)**: mature plugin API (`pydantic.mypy`, SQLAlchemy) + `--num-workers`. | `ty` is pre-1.0 (`0.0.x`) and has no plugin system for third-party metaclasses; keeping `mypy` as the tested CI swap prevents ecosystem lock-in. |
| **Linter & Formatter** | `ruff` (`0.17.6`) + `validate-pyproject` | **Flake8 + Black + isort + Bandit + Pylint**: richer plugin ecosystem (`flake8-*` niche plugins, deep Pylint AST checks) and mature stability guarantees. | Consolidating in `ruff` eliminates multi-tool drift and runs ~10–100x faster, while `validate-pyproject` covers PEP 517/518/621 schema errors `ruff` ignores. |
| **Packaging & Release Gates** | 4-tool check (`validate-pyproject`, `twine`, `check-wheel-contents`, `pydistcheck`) + isolated wheel CLI + wheel E2E + OIDC PEP 740 | **Minimal `uv build` + `twine check`**: fewer dependencies in `mise.lock` and faster CI. | Minimal checks miss stray root files, bloated wheels, missing `py.typed`, or sdist portability issues until users install from PyPI. |
| **Docs Code Testing** | `Sybil` (`10.2.0`) | **Built-in `pytest --doctest-modules`** (zero extra dependency for `>>>` docstrings) or **`pytest-markdown-docs` / `mktestdocs`**. | Built-in `doctest` struggles with ordinary fenced script blocks and cross-block state in Markdown; `Sybil` shares per-file namespaces and supports `<!-- skip: next -->`. |

### Open-Source Repository Benchmarks (Read via GitHub / Grounded Repo Metadata on `2026-11-24`)

| Repository | Build & Layout | Dependency & Lock Pattern | Lint / Type / Docs Gates | Key Observations |
| :--- | :--- | :--- | :--- | :--- |
| **[`pydantic/pydantic`](https://github.com/pydantic/pydantic/blob/main/pyproject.toml)** | `hatchling` + `hatch-fancy-pypi-readme` | `uv` + PEP 735 `[dependency-groups]` | `ruff` (lint + format) + **dual** `mypy` (`pydantic.mypy` plugin) & `pyright` | Pairs `hatchling` with dual type checking (`mypy` + `pyright`) because downstream users rely on both. |
| **[`fastapi/fastapi`](https://github.com/fastapi/fastapi/blob/master/pyproject.toml)** | `pdm-backend` | PEP 735 `[dependency-groups]` (`dev`, `tests`, `docs`, `docs-tests`) | `ruff` + `mypy` | Splits `tests` and `docs-tests` groups while keeping `ruff` bounded carefully during upgrades. |
| **[`pytest-dev/pytest`](https://github.com/pytest-dev/pytest/blob/main/pyproject.toml)** | `setuptools` + `setuptools_scm` (`write_to_source = true`), `src/` layout | Standard `pyproject.toml` extras/groups | `ruff` (`docstring-code-format = true`) + `mypy` (`src`, `testing`, `scripts`) | Exemplifies strict `src/` layout isolation and built-time `_version.py` generation. |
| **[`pallets/flask`](https://github.com/pallets/flask/blob/main/pyproject.toml)** | `flit_core`, `src/flask/` layout | Minimal pure-Python metadata | `ruff` + `mypy` + `pyright` | Shows minimal `flit_core` viability when no custom build hooks or polyglot bindings exist. |
| **[`hynek/structlog`](https://github.com/hynek/structlog/blob/main/pyproject.toml)** | `hatchling` + `hatch-vcs` + `hatch-fancy-pypi-readme`, `src/` layout | PEP 639 `license` + PEP 735 `[dependency-groups]` (`tests`, `docs`) | `ruff` + `mypy` + `sybil` | Closest structural peer to this block: `hatchling` + VCS versioning + PEP 639 + PEP 735 + `Sybil`. |
| **[`copier-org/copier`](https://github.com/copier-org/copier/blob/master/pyproject.toml)** | `dynamic = ["version"]` | `uv` + `uv.lock` + `[dependency-groups]` `dev` (exact pins) | `ruff` (`0.17.1`) + `mypy` (`2.4.0`) + `pytest` (`9.1.1`) + `pytest-cov` (`7.1.0`) + `poethepoet` | Uses `poethepoet` inside `uv` instead of `mise`, and exact `==` pins in `dev` managed by Renovate. |

### Failure Modes, Incidents & Empirical Evidence

- **LiteLLM PyPI & container supply-chain compromises (`Mar 2026` & `Oct 2026`):** In March 2026 (`v1.82.7`–`v1.82.8`), attackers linked to the "TeamPCP" campaign compromised a third-party `Trivy` CI dependency, exfiltrating PyPI publishing credentials and injecting `litellm_init.pth` into `site-packages` ([Snyk](https://snyk.io/), [Trend Micro](https://www.trendmicro.com/)). Because Python executes `.pth` lines on interpreter startup, credential theft ran even without `import litellm`. A second release compromise hit `v1.107.0` in October 2026 across PyPI and container images ([Kodem Security](https://www.kodemsecurity.com/)). *Implication:* Eliminating static PyPI tokens via OIDC Trusted Publishing, emitting PEP 740 attestations, enforcing `exclude-newer` cooldowns, and pinning `uv.lock` hashes directly address both attack vectors.
- **Ultralytics PyPI compromise (`Late 2024`):** Malicious versions `8.3.41`, `8.3.42`, `8.3.45`, and `8.3.46` were pushed to PyPI via compromised GitHub Actions workflows and hijacked API tokens ([PyPI Blog](https://blog.pypi.org/)).
- **`astral-sh/uv` parser and certificate advisories (`2025`–`2026`, [`astral-sh/uv/security/advisories`](https://github.com/astral-sh/uv/security/advisories)):**
  - `GHSA-pqhf-p39g-3x64` / `CVE-2025-13327` (`2025-10-29`, Moderate): ZIP parsing differentials allowing payload obfuscation.
  - `GHSA-8qf3-x8v5-2pj8` / `CVE-2025-54368` (`2025-08-07`, Moderate): Stacked ZIP local file headers bypassing Python security scanners.
  - `GHSA-w476-p2h3-79g9` (`2025-10-21`, Low): PAX header tar extraction differential in `astral-tokio-tar`.
  - `GHSA-7j9j-68r2-f35q` (`2025-09-23`, Low): Tar extraction path traversal; `GHSA-pjjw-68hj-v9mw` (`2025-04-09`, Low): arbitrary file deletion via wheel `RECORD` entries; `GHSA-4gg8-gxpx-9rph` (Moderate): arbitrary file write via entry-point names; `GHSA-2cv4-cqwr-gwf7` (Moderate): Windows wheel path traversal.
  - `GHSA-hq85-5cpj-mr62` (High, fixed in `>=0.13.4`): Removal of vendored `emSign` root CA certificate.
  *Implication:* Pinning `uv` in `mise.lock` (`0.13.9` > `0.13.4`) and auditing with Renovate keeps the installer patched without unpinned drift.
- **Flat-layout import shadowing:** [PyPA's `src/` layout discussion](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/) documents how flat layouts let `pytest` pass against local source files while built wheels omit data files, modules, or console entry points—making both `src/` layout and post-build wheel E2E tests necessary.
- **Hatchling non-excludable `.gitignore` and `mise` `uvx_args` lockfile break:** [Hatchling build docs](https://hatch.pypa.io/latest/config/build/) specify that `/.gitignore` cannot be excluded from sdists (forcing `pydistcheck --ignore unexpected-files` on sdists), while [`mise` `pypi` backend docs](https://github.com/jdx/mise/blob/main/docs/dev-tools/backends/pypi.md) document that `uvx_args` breaks `mise lock --check` and `mise install --locked`.

### What Changed in the Last 12 Months (`Nov 2025 – Nov 2026`)

1. **Python 3.10 reached EOL (`2026-10-01`) and Python 3.15 shipped (`2026-10-09`):** Templates targeting active Python lines now span `3.11`–`3.15`.
2. **`uv` `0.12`–`0.13` matured:** Made `uv_build` default in `uv init` (static versions only), stabilized `tar-codec`, added relative `exclude-newer` spans persisted in `uv.lock`, introduced preview `uv audit` and `malware-check`, and patched `GHSA-hq85-5cpj-mr62` (`>=0.13.4`).
3. **Type-checker competition accelerated:** `mypy 2.0.0` (`May 2026`)–`2.4.1` (`Oct 2026`) added multi-core `--num-workers`; Meta's `pyrefly` hit `v1.5.0` (`2026-11-18`) with 100% typing conformance; `basedpyright` reached `v1.40.2` (`Oct 2026`); Astral's `ty` iterated weekly in `0.0.x` beta (`0.0.107`).
4. **`pytest 9.0`–`9.2.0` (`2026-10-27`):** Added native `[tool.pytest]` TOML tables and unified `strict = true` configuration.
5. **Packaging & testing ecosystem updates:** `twine 7.0.0` (`2026-07-27`) dropped MD5 upload digests; `pytest-asyncio 2.0.0a1` (`2026-11-13`) dropped legacy fixture/scope APIs and Python `<=3.10`; `diff-cover` added `--branch-coverage` (`10.4.0`) and `--minimum-change` (`10.6.0`) in `11.x`; `coverage.py` made `sysmon` default on Python `3.14+`.
6. **PyPI `.pth` supply-chain attacks (`Mar` & `Oct 2026`):** LiteLLM incidents reinforced OIDC Trusted Publishing + PEP 740 attestations + registry cooldowns.

### Verified Primary Sources & General References

| Source / Spec | Type | Version / Date | Accessed | URL | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Python Developer's Guide** | Official Docs | `3.10`–`3.15` (`2026-10-09`) | `2026-11-24` | <https://devguide.python.org/versions/> | Python 3.10 EOL (`2026-10-01`) and 3.11–3.15 support phases. |
| **PEP 639** | Standard | `Final` (`Aug 2024`) | `2026-11-24` | <https://peps.python.org/pep-0639/> | SPDX `license` expression and `license-files` globs. |
| **PEP 735** | Standard | `Final` (`2024-10-10`) | `2026-11-24` | <https://peps.python.org/pep-0735/> | Standardized `[dependency-groups]` in `pyproject.toml`. |
| **PEP 751** | Standard | `Accepted` (`2025-03-31`) | `2026-11-24` | <https://peps.python.org/pep-0751/> | `pylock.toml` standard lockfile format. |
| **PEP 740** | Standard | `Final` | `2026-11-24` | <https://peps.python.org/pep-0740/> | Index support for Sigstore/in-toto digital attestations on PyPI. |
| **PEP 561 & PyPA `src/` Guide** | Standard / Guide | Current | `2026-11-24` | <https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/> | `src/` layout vs. flat layout import-shadowing rationale; `py.typed` ([PEP 561](https://peps.python.org/pep-0561/)). |
| **`astral-sh/uv` Docs & Releases** | Official Docs / Releases | `0.13.x` (`Nov 2026`) | `2026-11-24` | <https://docs.astral.sh/uv/> | `uv.lock`, `pylock.toml` export, `uv_build`, `exclude-newer`, `uv audit` preview, `dev-dependencies` deprecation, and [releases](https://github.com/astral-sh/uv/releases). |
| **`astral-sh/uv` Advisories** | Advisories | `2025`–`2026` | `2026-11-24` | <https://github.com/astral-sh/uv/security/advisories> | `CVE-2025-13327`, `CVE-2025-54368`, `GHSA-hq85-5cpj-mr62` (`>=0.13.4`), and tar/wheel GHSAs. |
| **`astral-sh/ruff` Docs & Releases** | Official Docs / Releases | `v0.17.6` (`2026-11-19`) | `2026-11-24` | <https://docs.astral.sh/ruff/rules/> | Rule prefixes (`C`/`C4`/`C90`, `D`, `TC`), formatter conflict ignores (`COM812`, `ISC001`), and [releases](https://github.com/astral-sh/ruff/releases). |
| **`astral-sh/ty` Releases** | Official Releases | `0.0.107` (`2026-11-18`) | `2026-11-24` | <https://github.com/astral-sh/ty/releases> | Beta status (`0.0.x`), incremental type checking, unannotated body checks. |
| **Python Typing Conformance & Type Checkers** | Spec / Releases | `2026` | `2026-11-24` | <https://github.com/python/typing> | Conformance suite; [`mypy` `2.4.1`](https://github.com/python/mypy), [`pyrefly` `v1.5.0`](https://github.com/facebook/pyrefly/releases), [`basedpyright` `v1.40.2`](https://github.com/DetachHead/basedpyright/releases). |
| **Hatchling & `gitversioned`** | Official Docs / Repo | `1.33.0` / `0.3.1` | `2026-11-24` | <https://hatch.pypa.io/latest/config/build/> | Non-excludable `.gitignore` in Hatchling sdists; [`markurtz/git-versioned`](https://github.com/markurtz/git-versioned); [`hatch-vcs` `0.5.0`](https://pypi.org/project/hatch-vcs/). |
| **Pytest `9.2.0` Docs** | Official Docs | `9.2.0` (`2026-10-27`) | `2026-11-24` | <https://docs.pytest.org/en/stable/reference/customize.html> | Native `[tool.pytest]` TOML configuration and `strict = true`. |
| **Coverage.py, `diff-cover`, `Sybil`, `Hypothesis`** | Official Docs / Releases | `2026` | `2026-11-24` | <https://coverage.readthedocs.io/en/latest/cmd.html> | `sysmon` default on 3.14+; [`diff-cover`](https://github.com/Bachmann1234/diff_cover/releases); [`Sybil` `10.2.0`](https://sybil.readthedocs.io/en/latest/); [`Hypothesis` `6.170.15`](https://github.com/HypothesisWorks/hypothesis/releases). |
| **Packaging Validation & Publishing Tools** | Official Docs / Releases | `2026` | `2026-11-24` | <https://pydistcheck.readthedocs.io/en/latest/> | [`validate-pyproject` `0.27`](https://pypi.org/project/validate-pyproject/), [`twine` `7.0.0`](https://github.com/pypa/twine/releases), `check-wheel-contents` `0.6.3`, [`pip-licenses` `5.5.5`](https://github.com/raimon49/pip-licenses/releases), [`gh-action-pypi-publish` `v1.14.x`](https://github.com/pypa/gh-action-pypi-publish/releases). |
| **Pytest Plugin Releases** | Official Releases | `2026` | `2026-11-24` | <https://github.com/pytest-dev/pytest-asyncio/releases> | `pytest-asyncio` `1.5.0` / `2.0.0a1` (`2026-11-13`) and [`pytest-rerunfailures` `16.7`](https://github.com/pytest-dev/pytest-rerunfailures/releases). |
| **Renovate `pep621` & `mise` `pypi` Docs** | Official Docs | Current | `2026-11-24` | <https://docs.renovatebot.com/modules/manager/pep621/> | `uv.lock` + `minimumReleaseAge` vs. `exclude-newer`; [`mise` `pypi` backend](https://github.com/jdx/mise/blob/main/docs/dev-tools/backends/pypi.md) (`uvx_args` breaks locking). |
| **OSS Benchmarks (6 Repos)** | Repo Files | `2026` | `2026-11-24` | <https://github.com/hynek/structlog/blob/main/pyproject.toml> | `structlog`, [`pydantic`](https://github.com/pydantic/pydantic/blob/main/pyproject.toml), [`fastapi`](https://github.com/fastapi/fastapi/blob/master/pyproject.toml), [`pytest`](https://github.com/pytest-dev/pytest/blob/main/pyproject.toml), [`flask`](https://github.com/pallets/flask/blob/main/pyproject.toml), [`copier`](https://github.com/copier-org/copier/blob/master/pyproject.toml). |
| **Supply-Chain Incident Reports *(general refs)*** | Advisories / Blogs | `2024`–`2026` | `2026-11-24` | <https://blog.pypi.org/> | Ultralytics (`2024`) and LiteLLM (`Mar` & `Oct 2026` `.pth`) incidents ([Snyk](https://snyk.io/), [Trend Micro](https://www.trendmicro.com/), [Kodem](https://www.kodemsecurity.com/)). |

### Unverified Leads

1. **Full raw `pyproject.toml` files for 5 of the 6 OSS benchmarks (`pydantic`, `fastapi`, `pytest`, `flask`, `structlog`):** Direct `curl` requests failed TLS verification inside the sandbox (`[SSL: CERTIFICATE_VERIFY_FAILED]`), so grounded GitHub search snippets were used for those 5 repositories while `copier-org/copier/blob/master/pyproject.toml` returned verbatim TOML lines.
2. **Exact PyPI calendar release dates for `check-wheel-contents` (`0.6.3`), `pydistcheck` (`0.11.3`), `pytest-cov` (`7.1.0`), `pytest-xdist` (`3.8.0`), `pytest-mock` (`3.17.0`), `respx` (`0.23.1`), and `gitversioned` (`0.3.1`):** Version strings were confirmed via PyPI/search metadata and local `uv.lock`, but release dates were not retrieved and are omitted.
3. **Exact `ty 0.0.107` percentage on the live `python/typing` conformance dashboard as of `2026-11-24`:** Qualitative status (beta, actively closing gaps) is cited rather than an unverified percentage.
4. **Exact release notes for `uv 0.13.9` and `0.13.10`:** `0.13.0`, `0.13.7`, `0.13.8`, and `GHSA-hq85-5cpj-mr62` (`>=0.13.4`) were directly verified via search summaries; `0.13.9` is confirmed via the repo pin.
5. **Exact per-advisory fixed patch version bounds for the 2025 `uv` advisories (`GHSA-4gg8-gxpx-9rph`, `GHSA-2cv4-cqwr-gwf7`, `GHSA-pjjw-68hj-v9mw`, `GHSA-7j9j-68r2-f35q`):** Beyond `GHSA-hq85-5cpj-mr62` (`>=0.13.4`), individual fix versions were not verified.

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts

- **Block definition & CI (`blocks/python/`):** `block.toml` (includes `security` verb), `tools.toml.jinja`, `mise.toml.jinja` (`TEST_CADENCE`, `python:security`, `PYTHON_TYPES=mypy`), `env.toml.jinja`, `env.example.jinja`, `ci/{quality,functional,build,e2e}.yml.jinja`.
- **Includes & Template sources (`includes/`, `template/`):** `includes/python.jinja`, `template/{% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja`, `template/{% if 'python' in enabled_blocks %}{{ block_folders['python'] }}{% endif %}/{% if block_folders['python'] != '.' %}pyproject.toml{% endif %}.jinja`, `.python-version.jinja`, `conftest.py.jinja`, `.git_archival.txt.jinja`, `.gitattributes.jinja`, `.config/.pre-commit-config.yaml.jinja`, `.config/mise/config.toml.jinja`, `src/{{ package_name }}/{__init__.py.jinja,py.typed}`, `tests/{conftest.py.jinja,unit/test_stats.py.jinja,e2e/test_installed.py.jinja}`, `.config/mise/tasks/{% if 'python' in enabled_blocks %}python{% endif %}/{format,lint,docs}.jinja`, `.config/mise/tasks/release/{build,notices}.jinja`, `.config/mise/tasks/repo/gen.jinja`, `.github/actions/setup/action.yml.jinja`, `.github/workflows/{ci,dependencies,weekly,release}.yml.jinja`, `template/.agents/skills/{% if 'python' in enabled_blocks %}python{% endif %}/SKILL.md.jinja`, workspace members `crates/python-ext/pyproject.toml.jinja` and `apps/api/pyproject.toml.jinja`.
- **Generator & root copies:** `copier.yml`, `extensions/versions.py`, `includes/ci.jinja`, `src/template_tools/selfhost.py`, root `pyproject.toml`, `.python-version`, `uv.lock`, `.config/mise/{config.toml,conf.d/{core,python}.toml,tasks/python/lint}`, `.github/{renovate.json5,workflows/{ci,dependencies,weekly,release}.yml}`, `.agents/skills/python/SKILL.md`, `docs/concepts/**`, `zensical.toml`, `examples/{python,polyglot}/answers.yml`, `tests/renders/test_render_verbs.py`, `tests/integration/test_{github_files,render_structure,root_files}.py`.

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup (`2026-11-29`) | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Supported Python range & `src/` layout** | Active 3.11–3.15 range, `src/` layout, PEP 561 `py.typed`, `"Typing :: Typed"`. | `extensions/versions.py:42-50` offers `("3.11", "3.12", "3.13", "3.14", "3.15")`; `includes/python.jinja:33,46-49,98` sets `requires-python`, classifiers, and `packages = ["src/{{ package_name }}"]` (for both root and `packages/python/` virtual workspace); `src/{{ package_name }}/py.typed` exists. | **None** | Cleanly drops EOL 3.10 and avoids flat-layout import shadowing across single-package and polyglot layouts. |
| **PEP 639 licensing & PEP 735 groups** | SPDX `license`, `license-files`, and `[dependency-groups]` with `default-groups`. | `includes/python.jinja:34-36` sets `license = "Apache-2.0"` and `license-files = ["LICENSE", "NOTICE"]`; `pyproject.toml.jinja:26-72` defines `[dependency-groups]` (`test`, `lint`, optional `docs`/`notebooks`, `dev`) with `default-groups = ["dev"]`. | **None** | Fully standards-compliant; keeps `LICENSES/` separate to avoid duplicate license shipping. |
| **Build backend & Git versioning** | `hatchling` + `hatch-vcs` (or `gitversioned`) + `.git_archival.txt` (`uv_build` lacks Git-tag dynamic versioning). | `includes/python.jinja:19-21,91-113` uses `hatchling>=1.33` + `gitversioned>=0.3.1` with root-anchored sdist `include`; root `pyproject.toml:10-12` pins `hatchling>=1.27`. `template/.git_archival.txt.jinja` + `.gitattributes.jinja` preserve tarball metadata. `includes/python.jinja:113` still declares `exclude = ["/.gitignore"]`, which Hatchling ignores (`blocks/python/mise.toml.jinja:241` passes `--ignore unexpected-files` to `pydistcheck`). | **Minor (`G7`, `G11`)** | Removing dead `exclude = ["/.gitignore"]` clarifies why `pydistcheck` needs `--ignore unexpected-files` on sdists. |
| **`uv.lock`, workspaces & cooldowns** | `uv.lock` + `--locked` CI & offline local checks + `[tool.uv] exclude-newer` aligned with Renovate. | `copier.yml` generates `uv.lock`; `blocks/python/mise.toml.jinja:12,20` runs `uv sync --locked --all-extras` (plus `--all-packages` for workspaces); `pyproject.toml.jinja:75` and root `pyproject.toml:110` set `exclude-newer = "7 days"` aligned with `.github/renovate.json5` + `dependencies.yml` (`G3` resolved). `python:lint` (`lint.jinja:18-27`) still omits offline `uv lock --check --offline` (`T27`). | **Minor (`G4` / `C2`; `G3` resolved)** | Adding `[ -f uv.lock ] && core_run "uv.lock" uv lock --check --offline` (`18ms` verified) catches stale `uv.lock` with zero network traffic. |
| **`validate-pyproject` & workspace manifests** | Lockable `mise` backend (`with = [...]`, no `uvx_args`) and validation of all workspace `pyproject.toml` files. | `blocks/python/tools.toml.jinja:10` and `.config/mise/conf.d/python.toml:9` use `"pypi:validate-pyproject" = { version = "0.27", with = ["packaging"] }`, and `.config/mise/tasks/core/lint:47-53` runs `mise lock --check` (`G1` resolved). `python/lint.jinja:18-20` validates root `pyproject.toml` and `{{ py_dir }}/pyproject.toml`, skipping `apps/api/pyproject.toml` and `crates/python-ext/pyproject.toml`. | **Minor (`G8`; `G1` resolved)** | Extending `python:lint` to check `apps/api/pyproject.toml` and `crates/python-ext/pyproject.toml` catches workspace metadata bugs. |
| **Ruff curation** | Curated rules without redundant prefixes or formatter conflicts. | `pyproject.toml.jinja:99-260` and root `pyproject.toml:147-282` configure `ruff` (`0.17.6`), `COM812`/`ISC001` ignores, and `TC001`–`TC003` ignores (for Pydantic/Typer runtime hints), but redundantly select `"C"` (`119` / `173`, already covered by `"C4"`+`"C90"`) and redundantly ignore `"D203"`/`"D213"` (`167-168` / `221-222`, already off under `convention = "pep257"`). | **Minor (`G6`)** | Verified via `ruff check --show-settings`; trimming redundant selectors keeps config crisp with zero behavior change. |
| **Type checking (`ty` + `mypy` swap)** | Fast primary checker + tested fallback swap configured in `pyproject.toml` and `weekly.yml`. | `ty` (`0.0.107` beta) is default (`pyproject.toml.jinja:53,272-276`). `pyproject.toml.jinja:278-281` defines `[tool.mypy]`, while root `pyproject.toml:285-295` still lacks `[tool.mypy]` even though `.github/workflows/weekly.yml:32-56` runs `PYTHON_TYPES=mypy python:types`, and `blocks/python/mise.toml.jinja:26` still runs unpinned `uv run --quiet --with mypy mypy`. | **Minor–Major (`G2` / `C3`, `G10`)** | Confirm via `C3` whether to lock `mypy` in a non-default group + add root `[tool.mypy]` or retire the `mypy` swap completely. |
| **Pytest 9, coverage, Sybil & Hypothesis** | Native `[tool.pytest]`, branch coverage + zero-SaaS `diff-cover`, Sybil doc tests, Hypothesis profiles. | **`T29` already landed `G5`:** `pyproject.toml.jinja:292-312` and root `pyproject.toml:306-341` now use native `[tool.pytest]` (`minversion = "9.0"`, explicit strict flags, `pytest>=9.0.3,<9.2` per `pytest-xdist#1388`). `blocks/python/mise.toml.jinja` + `functional.yml.jinja` run `TEST_CADENCE`, `Sybil` (`python:test-docs`), PR `diff-cover` in `$GITHUB_STEP_SUMMARY`, and nightly `python-cov`. `blocks/python/ci/e2e.yml.jinja:30` still uses `wheel=$(ls dist/*.whl)`. | **Minor (`G9`; `G5` resolved by `T29`)** | `C1` confirms keeping `T29`'s explicit strict flags untouched; fixing `e2e.yml.jinja:30` eliminates unquoted `ls` globbing. |
| **Artifact checks, security, OIDC & PEP 740** | Pre-build + post-build checks + wheel E2E + runtime license check + OIDC PEP 740 attestations inside zero-SaaS firewalls. | `quality.yml.jinja:22` runs new `python:security` (`T23`, runtime license allowlist via `pip-licenses`); `build.yml.jinja` + `python:build` run `uv build`, `twine`, `check-wheel-contents`, `pydistcheck`, isolated wheel CLI; `release.yml.jinja` uses `bullfrog` egress allowlists + `pypa/gh-action-pypi-publish@v1.14.3` with `id-token: write`. Preview `uv audit` stays off (`osv-scanner` scans `uv.lock`). | **None (`G13` Keep)** | Clean 4-stage zero-SaaS CI and OIDC PEP 740 pipeline (`python:security` added by `T23` needs sync in `T10` doc under `C4`). |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

In the ideal `python` block setup, a single `pyproject.toml` (or virtual workspace root + package manifests) and `src/` layout drive local offline `mise` verbs and zero-SaaS 4-stage CI/release workflows through lockfile-verified tools, rolling registry cooldowns, noise-free static analysis, and multi-stage wheel/attestation gates.

- **Standards-first `pyproject.toml`, `src/` layout, and active Python support:** Nest importable code under `src/<pkg>/` with a `py.typed` marker ([PyPA `src/` guide](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/), [PEP 561](https://peps.python.org/pep-0561/)), declare SPDX licensing ([PEP 639](https://peps.python.org/pep-0639/)), isolate non-runtime tools in `[dependency-groups]` ([PEP 735](https://peps.python.org/pep-0735/)), and support the active `3.11`–`3.15` Python lines ([Python Developer's Guide](https://devguide.python.org/versions/)).
- **End-to-end lockfile and cooldown integrity:** Commit `uv.lock` (using [PEP 751](https://peps.python.org/pep-0751/) `pylock.toml` via `uv export` for interchange), enforce [`[tool.uv] exclude-newer = "7 days"`](https://docs.astral.sh/uv/reference/settings/#exclude-newer) aligned with self-hosted Renovate in `dependencies.yml` ([Renovate `pep621`](https://docs.renovatebot.com/modules/manager/pep621/)), check `uv.lock` offline in `python:lint` (`uv lock --check --offline`, matching `T27`), and keep `mise` PyPI tools lockable with `with = [...]` ([`mise` `pypi` docs](https://github.com/jdx/mise/blob/main/docs/dev-tools/backends/pypi.md)).
- **Clean build backend with Git-tag dynamic versioning:** Retain `hatchling` + `gitversioned` + `.git_archival.txt` (`uv_build` requires static versions), use a root-anchored sdist `include` allowlist, and remove Hatchling's no-op `exclude = ["/.gitignore"]` ([Hatchling build docs](https://hatch.pypa.io/latest/config/build/)).
- **Noise-free Rust lint/format and explicit type-checker strategy:** Curate [`ruff`](https://docs.astral.sh/ruff/rules/) without redundant prefixes (`C`, `D203`, `D213`), run fast [`ty`](https://github.com/astral-sh/ty/releases) by default, and settle via `C3` whether to lock the [`mypy`](https://github.com/python/mypy) swap (`[tool.mypy]` + `--locked --group mypy`) or simplify to `ty`-only.
- **Pytest 9 native TOML, cadence testing, zero-SaaS coverage & executable docs:** Keep `T29`'s native `[tool.pytest]` (`pytest>=9.0.3,<9.2` for `pytest-xdist#1388`), `TEST_CADENCE`, advisory PR `diff-cover` in `$GITHUB_STEP_SUMMARY`, nightly `python-cov` (`sysmon` on `3.14+`), [`Sybil`](https://sybil.readthedocs.io/en/latest/) `python:test-docs`, and `Hypothesis` profiles.
- **Pre-build, post-build, wheel E2E, and OIDC PEP 740 release gates:** Validate all workspace `pyproject.toml` files pre-build, run `python:security` license checks + 4 post-build checks (`twine`, `check-wheel-contents`, `pydistcheck`, isolated wheel CLI), select the built wheel safely in `e2e.yml.jinja:30`, and publish via OIDC + [PEP 740](https://peps.python.org/pep-0740/) attestations inside `bullfrog`-isolated runners.

#### 2. Directory & File Structure: Current vs. Ideal

```text
Current Repo Setup (2026-11-29 baseline after T01-T28 & T29 pytest/CI edits)
├── blocks/python/
│   ├── block.toml                                 [keep - includes security verb]
│   ├── tools.toml.jinja                           [keep - G1 resolved: with = ["packaging"]]
│   ├── mise.toml.jinja                            [change - G2/C3: unpinned --with mypy]
│   ├── env.toml.jinja / env.example.jinja         [keep]
│   └── ci/
│       ├── quality.yml.jinja                      [keep - includes python:security]
│       ├── functional.yml.jinja                   [keep - TEST_CADENCE, PR diff-cover, cov]
│       ├── build.yml.jinja                        [keep - Stage 3 wheel build only]
│       └── e2e.yml.jinja                          [change - G9/D4.2: ls dist/*.whl at :30]
├── includes/
│   └── python.jinja                               [change - G7/D4.1: dead .gitignore exclude]
├── template/
│   ├── {% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja
│   │   ├── [tool.uv] exclude-newer = "7 days"     [keep - G3 resolved]
│   │   ├── [tool.ruff.lint]                       [change - G6/D3.3: C, D203, D213]
│   │   ├── [tool.mypy]                            [question - C3]
│   │   └── [tool.pytest] (T29 native TOML)        [keep - G5 resolved by T29; confirm C1]
│   ├── .python-version / conftest / .git_archival [keep]
│   ├── {{ block_folders['python'] }}/src,tests    [keep]
│   └── .config/mise/tasks/python/
│       ├── lint.jinja                             [change - G4/C2 offline, G8/D3.4]
│       └── format.jinja / docs.jinja              [keep]
└── Root self-hosted copies, workflows & docs
    ├── .config/mise/conf.d/{core,python}.toml     [keep - uv=0.13.10, with=["packaging"]]
    ├── .config/mise/config.toml                   [change - D3.1/C3 via self, PROTECTED]
    ├── .config/mise/tasks/python/lint             [change - G4/C2, G8 via self, PROTECTED]
    ├── .github/workflows/{ci,dependencies}.yml    [change - e2e :30 D4.2 via self, bullfrog]
    ├── pyproject.toml                             [change - +tool.mypy C3, G6, opt G11; T29 pytest OK]
    ├── uv.lock                                    [change - C3=A if mypy group added]
    └── docs/concepts/ & .agents/skills/python     [question - C4 cross-doc + newcomer python.md]
```

```text
Ideal Target Setup (Round 2 Aligned Target)
├── blocks/python/
│   ├── block.toml                                 [keep]
│   ├── tools.toml.jinja                           [keep - G1 resolved]
│   ├── mise.toml.jinja                            [change - C3: --locked --group mypy]
│   ├── env.toml.jinja / env.example.jinja         [keep]
│   └── ci/
│       ├── quality.yml.jinja                      [keep - format, lint, types, security]
│       ├── functional.yml.jinja                   [keep - TEST_CADENCE, PR diff-cover, cov]
│       ├── build.yml.jinja                        [keep - upload python-dist 1d]
│       └── e2e.yml.jinja                          [change - G9/D4.2: safe Bash glob at :30]
├── includes/
│   └── python.jinja                               [change - G7/D4.1: clean sdist allowlist]
├── template/
│   ├── {% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja
│   │   ├── [dependency-groups] mypy (if C3=A)     [question - C3]
│   │   ├── [tool.uv] exclude-newer = "7 days"     [keep - S4]
│   │   ├── [tool.ruff.lint]                       [change - G6/D3.3: drop C, D203, D213]
│   │   ├── [tool.mypy]                            [keep - if C3=A/B]
│   │   └── [tool.pytest] (T29 native TOML)        [keep - C1 confirms T29 explicit flags]
│   ├── .python-version / conftest / .git_archival [keep]
│   ├── {{ block_folders['python'] }}/src,tests    [keep]
│   └── .config/mise/tasks/python/
│       ├── lint.jinja                             [add - C2 uv lock --check --offline, G8 all TOMLs]
│       └── format.jinja / docs.jinja              [keep]
└── Root self-hosted copies, workflows & docs
    ├── .config/mise/conf.d/{core,python}.toml     [keep - PROTECTED]
    ├── .config/mise/config.toml                   [change - C3 via self, PROTECTED]
    ├── .config/mise/tasks/python/lint             [change - C2, D3.4 via self, PROTECTED]
    ├── .github/workflows/ci.yml                   [change - D4.2 via self, PROTECTED]
    ├── pyproject.toml                             [change - +tool.mypy C3, G6, hatchling>=1.33]
    ├── uv.lock                                    [change - sync if C3=A]
    └── docs/concepts/blocks/python.md + C4 sync   [add - Stage D newcomer guide + C4]
```

- **Size & primary variants:** `size = general` and `size = polyglot` with `primary = rust` or `primary = web` omit the `python` block (unless `python` is explicitly added in polyglot, where `block_folders['python']` places the package under `packages/python/pyproject.toml` via `includes/python.jinja` while root `pyproject.toml` acts as the virtual `uv` workspace root).
- **Optional block & question variants:** `fuzzing = true` adds `hypothesis` and `dev`/`ci` profiles in `tests/conftest.py.jinja`; `docs` and `notebooks` add `[dependency-groups]` entries in `pyproject.toml.jinja`; `python-ext` and `api` add `[tool.uv.workspace]` members (`crates/python-ext/pyproject.toml`, `apps/api/pyproject.toml`) that `G8` adds to `validate-pyproject`.

#### 3. Architecture & Execution Flows: Current vs. Ideal

**Flow A — Local Dev, Offline Lint & Type-Check Loop (`Current` vs. `Ideal`):**

```mermaid
flowchart LR
    tools["tools.toml uv 0.13.10 and core:lint mise lock --check"] --> pyproj["pyproject.toml 7d OK T29 native pytest missing root mypy and C D203"]
    pyproj --> lint["python:lint checks root and packages/python pyproject plus ruff"]
    lint --> types["python:types ty or unpinned mypy plus security and TEST_CADENCE"]
```

```mermaid
flowchart LR
    tools["tools.toml uv 0.13.10 and core:lint mise lock --check"] --> pyproj["pyproject.toml 7d OK T29 pytest C1 root mypy C3 clean ruff D3.3"]
    pyproj --> lint["python:lint offline uv lock check C2 all workspace TOMLs G8 ruff"]
    lint --> types["python:types ty or locked group mypy C3 security and TEST_CADENCE"]
```

**Flow B — Zero-SaaS 4-Stage CI Build, Wheel E2E & OIDC Release (`Current` vs. `Ideal`):**

```mermaid
flowchart LR
    src["includes/python.jinja src gitversioned dead .gitignore exclude"] --> ci["Stage 1-3 quality security test diff-cover cov build"]
    ci --> e2e["Stage 4 e2e.yml.jinja:30 unquoted ls dist/*.whl"]
    e2e --> rel["release.yml bullfrog OIDC PEP 740 SBOMs and notices"]
```

```mermaid
flowchart LR
    src["includes/python.jinja src gitversioned clean allowlist D4.1"] --> ci["Stage 1-3 quality security test diff-cover cov build"]
    ci --> e2e["Stage 4 e2e.yml.jinja:30 safe Bash glob array D4.2"]
    e2e --> rel["release.yml bullfrog OIDC PEP 740 SBOMs and notices"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Ideal Action | Gap / Q |
| :--- | :--- | :--- | :--- | :--- |
| `blocks/python/block.toml` | `Block-fragment` (`blocks/python/`) | Verb registry (now incl. `security`), `packages/python` vs `[root]` paths, `CODEOWNERS`, `filters.yml`, `[[swap]]` | Keep (or remove `[[swap]]` if `C3=C`) | `C3` |
| `blocks/python/tools.toml.jinja` -> `.config/mise/conf.d/python.toml` | `Block-fragment` -> `Seed-once` (`_skip_if_exists`, `[PROTECTED]`) | Flow A/B tool pins (`mise.lock`, `validate-pyproject`, `twine`, `check-wheel-contents`, `pydistcheck`, `pip-licenses`) | Keep (`G1` resolved: uses `pypi:` and `with = ["packaging"]`) | `G1` *(resolved)* |
| `blocks/python/mise.toml.jinja` -> `.config/mise/config.toml` | `Block-fragment` -> `Template-managed` (`[PROTECTED]`) | Flow A/B verbs (`python:setup`..`build`, incl. `TEST_CADENCE` & `python:security`); enforced by `test_render_structure.py` & `test_render_verbs.py` | Lock/pin `--locked --group mypy` or retire (`C3`) | `G2`, `D3.1`, `C3` |
| `blocks/python/ci/{quality,functional,build,e2e}.yml.jinja` -> `.github/workflows/ci.yml` | `Block-fragment` -> `Template-managed` (`[PROTECTED]`) | 4-stage zero-SaaS CI (`python:security`, PR `diff-cover`, nightly `python-cov`, `build`, `e2e`) | Replace `wheel=$(ls dist/*.whl)` in `e2e.yml.jinja:30` with Bash glob array | `G9`, `D4.2` |
| `includes/python.jinja` & `template/.../{{ block_folders['python'] }}/pyproject.toml.jinja` | `Block-fragment` / `Project-owned` | Flow A/B `[build-system]`, `[project]`, `hatchling`+`gitversioned` shared across root and `packages/python/` | Drop dead `exclude = ["/.gitignore"]` in `includes/python.jinja:113` | `G7`, `D4.1`, `G11` |
| `template/.../pyproject.toml.jinja` & root `pyproject.toml` | `Project-owned` (seeded by template; root maintained manually) | Flow A/B dependency groups, `exclude-newer`, `ruff`, `ty`/`mypy`, `T29` `[tool.pytest]`, `coverage` | Add root `[tool.mypy]`, trim Ruff `C`/`D203`/`D213`, align `hatchling>=1.33`, confirm `C1` | `C1`, `C3`, `D3.3`, `D1.2` |
| `uv.lock` | `Project-owned` (initialized by `copier.yml` task; updated by `uv`/Renovate) | Flow A/B `uv sync --locked`, `osv-scanner`, `python:security`, `repo:gen` (`NOTICE`), `release:notices` | Re-lock if `C3=A`; check offline in `python:lint` (`C2`) | `C2`, `C3`, `D1.1` |
| `template/.config/mise/tasks/.../python/{format,lint,docs}.jinja` -> `.config/mise/tasks/python/*` | `Template-managed` (`[PROTECTED]`) | Flow A (`python:format`, `python:lint`, pre-commit `check:fast`) & `docs:gen` (`python:docs`) | Add `[ -f uv.lock ] && core_run "uv.lock" uv lock --check --offline` (`C2`) & all workspace TOMLs (`G8`) | `C2`, `G8`, `D3.4` |
| `template/.../.python-version.jinja` -> `.python-version` | `Template-managed` | Flow A/B floor (`3.11`) & `Sybil` `python:test-docs` | Keep as-is | `S1`, `S6` |
| `template/.../src/{{ package_name }}/{__init__.py.jinja,py.typed}` & `tests/conftest.py.jinja` | `Project-owned` (seeded by template) | Flow A/B `src/` layout isolation, PEP 561 typed marker, `Hypothesis` profiles | Keep as-is | `S1`, `S6` |
| `template/.git_archival.txt.jinja` & `.gitattributes.jinja` | `Template-managed` | Flow B `git archive` tag metadata (`export-subst`) & `linguist-generated` for `uv.lock` | Keep as-is | `D1.2` |
| `template/.../crates/python-ext/pyproject.toml.jinja` & `apps/api/pyproject.toml.jinja` | `Project-owned` (polyglot workspace members) | Flow A/B `uv` workspace & maturin/FastAPI builds | Validate in `python:lint` via `validate-pyproject` | `G8`, `D3.4` |
| `.github/renovate.json5`, `dependencies.yml` & `.github/workflows/weekly.yml` | `Derived` (`repo:gen`) & `Template-managed` (`[PROTECTED]`) | Zero-SaaS Renovate in `dependencies.yml` (7d age) & weekly `PYTHON_TYPES=mypy` check | Keep 7d alignment; confirm strict root `mypy` vs. swap retirement (`C3`) | `S4`, `C3` |
| `.github/workflows/release.yml` & `.config/mise/tasks/release/{build,notices}` | `Template-managed` (`[PROTECTED]`) | Flow B zero-cache `bullfrog` tag builds, SPDX 3.0 SBOMs, `pip-licenses`, PyPI OIDC + PEP 740 | Keep as-is | `S5` |
| `docs/concepts/blocks/python.md`, `ci-pipeline-and-pr-checks.md`, `python/SKILL.md.jinja` | Stage D / Cross-doc sync | Newcomer-first architectural guide & accurate cross-doc CI/skill inventory | Author newcomer essay + wire `zensical.toml`/`concepts/index.md` + sync `C4` | `C4` |
| `tests/renders/test_render_verbs.py` & `tests/snapshots/{python,polyglot}/**` | `Generator-only` | Enforces every Python verb, `S602` lint failure, release wheel build, and rendered snapshots | Refresh snapshots after Stage C | `C1`–`C4`, `D2.1`–`D4.2` |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Already landed in `2026-11-29` baseline:** `G1` (`validate-pyproject` `with = ["packaging"]` + `mise lock --check`), `G3`/`Q2` (`exclude-newer = "7 days"` aligned with Renovate in `dependencies.yml`), **and `G5` (`T29` already migrated both `pyproject.toml` files to native `[tool.pytest]` with `pytest>=9.0.3,<9.2` per `pytest-xdist#1388`)**.
- **Remaining quick wins & structural Stage C changes (pending `C1`–`C4`):** Remove redundant Ruff selectors `"C"`, `"D203"`, `"D213"` (`D3.3`), drop dead `exclude = ["/.gitignore"]` in `includes/python.jinja:113` (`D4.1`), replace `wheel=$(ls dist/*.whl)` in `blocks/python/ci/e2e.yml.jinja:30` (`D4.2`), align root `pyproject.toml` `hatchling>=1.33` (`D1.2`), add `uv lock --check --offline` (`C2`) + remaining workspace manifest checks (`apps/api`, `crates/python-ext`, `D3.4`) to `python/lint.jinja`, and apply `C3` (`mypy` swap lock vs. retire). Propagate with `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`, then verify with `mise run check`, `mise run self --check`, `mise run test-int`, and `mise run test-renders -- -k python`.
- **Stage D newcomer-first framing & `T01`–`T29` cross-doc alignment:** `docs/concepts/blocks/python.md` (creating `{ "Blocks and polyglot stacks" = ["concepts/blocks/python.md"] }` in `zensical.toml` and linking from `docs/concepts/index.md`) will explain the general Python packaging architecture, design trade-offs, external adoption, and internal extension cleanly for newcomers rather than recounting gap fixes. Under `C4`, Stage D also syncs `docs/concepts/workflows/ci-pipeline-and-pr-checks.md:101` (`T10` missing `python:security`/`node:security` inside Stage 1 quality jobs, while `T23` already includes them) and expands `template/.agents/skills/{% if 'python' in enabled_blocks %}python{% endif %}/SKILL.md.jinja:41` (`Verbs` line). *(Coordination note for `T29`: `blocks/python/ci/functional.yml.jinja:43,59` omits `--` before `--junitxml=...` unlike line `41`; left to `T29` unless requested here.)*
- **Cross-topic dependencies & boundaries (`T01`–`T29`):**
  - `T07` (`mise` & standard verbs): `mise lock --check` and `[[swap]]` documentation (note: `C3=C` would also update `T07`/`T15` docs if `mypy` swap is retired).
  - `T10`, `T11`, `T13`, `T14`, `T15`: 4-stage zero-SaaS `ci.yml` with `bullfrog`, `dependencies.yml`, `$GITHUB_STEP_SUMMARY` `diff-cover`, nightly `python-cov`, and OIDC PEP 740 `release.yml`. `T30` scopes CI YAML edits to `blocks/python/ci/e2e.yml.jinja:30` (`D4.2`).
  - `T22` & `T23`: `osv-scanner`, 7d cooldowns, PEP 639 packaging, and `python:security` runtime license allowlist checks.
  - `T26`, `T27`, `T28`, `T29`: `gitversioned` + `.git_archival.txt` (`T26`), zero-network PR `lint` invariant (`T27`), local hooks (`T28`), and `TEST_CADENCE` + native `[tool.pytest]` + `pytest<9.2` (`T29`).
- **What we intentionally keep as-is:** `hatchling` + `gitversioned` (`D1.2`), native `uv.lock` over PEP 751 `pylock.toml` (`D1.1`), deferring preview `uv audit`/`malware-check` (`D2.2`), Ruff `TC001`–`TC003` ignores (for Pydantic/Typer runtime hint inspection), and Bash 3.2 portability across `.config/mise/tasks/python/*` and `blocks/python/ci/*.yml.jinja`.

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, `T07`/`T10`/`T15` docs, or write `docs/concepts/blocks/python.md` until the Round 2 confirmation items (`C1`–`C4`) below are signed off. For one-pass interactive selection across all choices, open `.renders/decision-30-python.html`.

### Pre-Implementation Confirmation Points (`C1`–`C4`, Awaiting Sign-Off)

| ID | Trigger / Overlap | Options | Recommended |
| :--- | :--- | :--- | :--- |
| **`C1`** | `D3.2: A` x `T29` already-landed `[tool.pytest]` + `pytest>=9.0.3,<9.2` (`pytest-xdist#1388`) | **`A`** Keep `T29`'s already-landed `[tool.pytest]` (`--strict-markers`, `--strict-config`, `xfail_strict = true`, `pytest>=9.0.3,<9.2`) untouched · **`B`** Consolidate into Pytest 9 umbrella `strict = true` (also enables `strict_parametrization_ids = true`, keeps `<9.2` cap) | **`A`** |
| **`C2`** | `D2.1: A` (`uv lock --check`) x `T27` offline PR `lint` invariant & fresh renders | **`A`** Add `uv lock --check --offline` guarded by `[ -f uv.lock ]` in `python/lint.jinja` (`18ms` offline, zero network) · **`B`** Plain `uv lock --check` without `--offline` · **`C`** Skip `uv lock --check` in `python:lint` | **`A`** |
| **`C3`** | `D3.1: A` (`PYTHON_TYPES=mypy`) x Simplified CI/CD (`weekly.yml` `swaps`) | **`A`** Keep swap: non-default `mypy = ["mypy>=2.4,<3"]` group + `--locked --group mypy` + root `[tool.mypy]` · **`B`** Keep swap inline outside `uv.lock`: `--with 'mypy>=2.4,<3'` + root `[tool.mypy]` · **`C`** Retire `PYTHON_TYPES=mypy` swap completely (`ty`-only; updates `weekly.yml`, `block.toml`, and `T07`/`T15` docs) | **`A`** *(or **`C`** if dropping swap)* |
| **`C4`** | Newcomer-first Stage D essay (`docs/concepts/blocks/python.md`) + `T01`–`T29` cross-doc sync | **`A`** Newcomer-first `python.md` + sync `ci-pipeline-and-pr-checks.md:101` (`python:security`/`node:security`) & `python/SKILL.md.jinja` verbs · **`B`** Newcomer-first `python.md` + `ci-pipeline-and-pr-checks.md:101` only · **`C`** Newcomer-first `python.md` only | **`A`** |

### Submitted Decisions (`D1.1`–`D4.2`, Re-Aligned to `2026-11-29` Tree)

| Decision | Submitted Pick | Alignment Note (`2026-11-29`) |
| :--- | :--- | :--- |
| **`D1.1`** Lockfile format | **`A`** (Keep `uv.lock`; export `pylock.toml` on demand) | Aligned; zero conflict. |
| **`D1.2`** Build backend & versioning | **`A`** (Keep `hatchling`+`gitversioned`; align root `>=1.33`) | Aligned; updates root `pyproject.toml:11`. |
| **`D1.3`** Type-checker strategy | **`A`** (Keep `ty` default + `PYTHON_TYPES=mypy`) | Re-confirmed via `C3` (pivot only if `C3=C`). |
| **`D2.1`** Local `uv.lock` gate `[PROTECTED]` | **`A`** (Add `uv lock --check` to `python:lint`) | Confirmed offline (`--offline`, `[ -f uv.lock ]`) via `C2`. |
| **`D2.2`** Preview `uv audit` | **`A`** (Defer until stable; rely on `osv-scanner` + 7d age) | Aligned with `T22` supply-chain docs. |
| **`D3.1`** Root `[tool.mypy]` & pin `[PROTECTED]` | **`A`** (Add root `[tool.mypy]` + non-default `mypy` group) | Re-confirmed via `C3` (`--locked --group mypy`). |
| **`D3.2`** Pytest 9 native `[tool.pytest]` | **`A`** (Migrate to `[tool.pytest]`) | **Already landed by `T29`** (`pytest>=9.0.3,<9.2`); confirm flags via `C1`. |
| **`D3.3`** Ruff rule curation | **`A`** (Drop `C`/`D203`/`D213`; keep `TC001`–`TC003`) | Aligned; ready for Stage C. |
| **`D3.4`** Workspace manifest check `[PROTECTED]` | **`A`** (Validate root, `packages/python`, `api`, `python-ext`) | Aligned; ready for Stage C. |
| **`D4.1`** Hatchling `.gitignore` exclude | **`A`** (Drop dead `exclude = ["/.gitignore"]`) | Aligned; ready for Stage C. |
| **`D4.2`** Wheel E2E glob safety `[PROTECTED]` | **`A`** (Bash glob array + single-wheel guard) | Target moved to **`blocks/python/ci/e2e.yml.jinja:30`**. |

### Settled Defaults (`S1`–`S6`) & Design Rules (`R1`–`R6`)

- **Settled Defaults (`SETTLED_OVERRIDES: none`):**
  - `S1` (`Fact · H`): Active Python `3.11`–`3.15` range + `src/` layout + PEP 561 `py.typed`.
  - `S2` (`Fact · H`): PEP 639 SPDX licensing (`license = "Apache-2.0"`, `license-files`) + PEP 735 `[dependency-groups]`.
  - `S3` (`Observed · H`, `G1` resolved): Lockable `mise` `pypi:` pins (`with = ["packaging"]`) + `mise lock --check` in `core:lint`.
  - `S4` (`Observed · H`, `G3`/`Q2` resolved): Rolling `7 days` `[tool.uv] exclude-newer` aligned with Renovate `7d`/`14d` cooldowns in `dependencies.yml`.
  - `S5` (`Fact · H`): Zero-SaaS 4-stage CI (`python:security` in `quality.yml`) + 4-layer post-build checks + `bullfrog`-isolated OIDC PEP 740 publishing.
  - `S6` (`Observed · H`): `TEST_CADENCE` tiers + `Sybil` executable Markdown docs + advisory PR `diff-cover` + nightly `python-cov` + optional `Hypothesis` profiles.
- **Design Rules (`R1`–`R6`):**
  - `R1` *(Lockfile integrity)*: Keep `uv.lock` primary (`D1.1=A`), add `uv lock --check --offline` in `python:lint` (`D2.1=A`, `C2=A`), and defer preview `uv audit` while relying on `osv-scanner` + 7d cooldown + `python:security` (`D2.2=A`).
  - `R2` *(Tag versioning)*: Retain `hatchling` + `gitversioned` + `.git_archival.txt` and align root `hatchling>=1.33` (`D1.2=A`).
  - `R3` *(Type-checker parity)*: Keep `ty` default; settle `PYTHON_TYPES=mypy` locking vs. retirement via `C3` (`D1.3=A`, `D3.1=A`).
  - `R4` *(Pytest 9 & Ruff)*: Keep `T29`'s native `[tool.pytest]` + `pytest>=9.0.3,<9.2` (`C1`), and drop redundant `C`/`D203`/`D213` while keeping `TC001`–`TC003` ignores (`D3.3=A`).
  - `R5` *(Workspace & sdist hygiene)*: Validate all workspace `pyproject.toml` files in `python:lint` (`D3.4=A`) and drop dead `exclude = ["/.gitignore"]` in `includes/python.jinja` (`D4.1=A`).
  - `R6` *(Bash 3.2 wheel safety)*: Replace `wheel=$(ls dist/*.whl)` in `blocks/python/ci/e2e.yml.jinja:30` with a safe Bash glob array + single-wheel guard (`D4.2=A`).

### Disposition per Gap

| Gap | Decision ID & Blueprint Flow | Proposed Path Forward | Disposition | Stage A Source | Cost to Change / Cost to Leave |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **G1** | **`S3` · Flow A & B:** `blocks/python/tools.toml.jinja`, `.config/mise/conf.d/python.toml` `[PROTECTED]` | Replaced `uvx_args = "--with packaging"` with `with = ["packaging"]`; `core:lint` runs `mise lock --check`. | `Resolved in baseline` (`Observed · H`) | [`mise` `pypi` Backend Docs](https://github.com/jdx/mise/blob/main/docs/dev-tools/backends/pypi.md) | **Change:** none remaining; **Leave:** already resolved. |
| **G2** | **`D3.1` / `C3` · Flow A:** `blocks/python/mise.toml.jinja`, `.config/mise/config.toml` `[PROTECTED]`, `pyproject.toml(.jinja)`, `uv.lock`, `weekly.yml` | Add `[tool.mypy]` to root `pyproject.toml:285-295` and lock `mypy` via non-default `mypy` group + `--locked --group mypy` (or retire swap if `C3=C`). | `Confirm C3` (`Recommendation · H`) | [`python/mypy`](https://github.com/python/mypy) | **Change:** `mise.toml.jinja`, `config.toml`, `pyproject.toml(.jinja)`, `uv.lock`, snapshots; **Leave:** weekly `mypy` runs unconfigured on root and unpinned everywhere. |
| **G3** | **`S4` · Flow A:** `template/.../pyproject.toml.jinja`, root `pyproject.toml`, `.github/renovate.json5`, `dependencies.yml` | Added `[tool.uv] exclude-newer = "7 days"` in `pyproject.toml.jinja:75` and `pyproject.toml:110`, aligned with Renovate `7d`/`14d`. | `Resolved in baseline` (`Observed · H`) | [`uv` `exclude-newer` Docs](https://docs.astral.sh/uv/reference/settings/#exclude-newer), [Renovate `pep621`](https://docs.renovatebot.com/modules/manager/pep621/) | **Change:** none remaining; **Leave:** already resolved. |
| **G4** | **`D2.1` / `C2` · Flow A:** `template/.config/mise/tasks/.../python/lint.jinja` `[PROTECTED]`, `.config/mise/tasks/python/lint` `[PROTECTED]` | Add `if [ -f uv.lock ]; then core_run "uv.lock" uv lock --check --offline; fi` (`18ms` verified offline, matching `T27`). | `Confirm C2` (`Recommendation · H`) | [`uv` Sync/Lock Docs](https://docs.astral.sh/uv/concepts/projects/sync/) | **Change:** 1 task template + `.config/mise/tasks/python/lint` `[PROTECTED]` + snapshots; **Leave:** stale `uv.lock` goes unnoticed locally until `uv sync --locked`. |
| **G5** | **`D3.2` / `C1` · Flow A:** `template/.../pyproject.toml.jinja:292-312`, root `pyproject.toml:306-341` | `T29` already migrated both files to native `[tool.pytest]` (`minversion = "9.0"`, `pytest>=9.0.3,<9.2` per `pytest-xdist#1388`, explicit strict flags). Confirm `C1=A` to leave intact. | `Resolved by T29 (Confirm C1)` (`Observed · H`) | [Pytest `9.2` Docs](https://docs.pytest.org/en/stable/reference/customize.html) | **Change (`C1=A`):** none; **Leave:** explicit flags stay untouched with zero `T29` churn. |
| **G6** | **`D3.3` · Flow A:** `template/.../pyproject.toml.jinja`, root `pyproject.toml` | Remove redundant `"C"`, `"D203"`, and `"D213"` from `[tool.ruff.lint]` in `pyproject.toml.jinja:119,167-168` and `pyproject.toml:173,221-222`; **keep** `TC001`–`TC003`. | `Adopt (R1 Submitted: A)` (`Recommendation · H`) | [Ruff Rules](https://docs.astral.sh/ruff/rules/) | **Change:** 2 `pyproject.toml` files + snapshots (zero lint behavior change); **Leave:** minor config redundancy. |
| **G7** | **`D4.1` · Flow B:** `includes/python.jinja` | Remove dead `exclude = ["/.gitignore"]` in `includes/python.jinja:113` and document Hatchling's non-excludable `.gitignore` behavior. | `Adopt (R1 Submitted: A)` (`Recommendation · H`) | [Hatchling Build Docs](https://hatch.pypa.io/latest/config/build/) | **Change:** 1 include line + snapshots; **Leave:** misleading `exclude` line implies `.gitignore` is excluded when Hatchling still packs it. |
| **G8** | **`D3.4` · Flow A:** `template/.config/mise/tasks/.../python/lint.jinja` `[PROTECTED]`, `.config/mise/tasks/python/lint` `[PROTECTED]`, `apps/api/pyproject.toml`, `crates/python-ext/pyproject.toml` | Extend `lint.jinja:18-20` (already checks `pyproject.toml` and `{{ py_dir }}/pyproject.toml`) to validate `apps/api/pyproject.toml` and `crates/python-ext/pyproject.toml` when present. | `Adopt (R1 Submitted: A)` (`Recommendation · H`) | [`validate-pyproject`](https://pypi.org/project/validate-pyproject/) | **Change:** 1 task template + `.config/mise/tasks/python/lint` `[PROTECTED]` + snapshots; **Leave:** `api`/`python-ext` metadata bugs slip past `python:lint`. |
| **G9** | **`D4.2` · Flow B:** `blocks/python/ci/e2e.yml.jinja:30`, `.github/workflows/ci.yml` `[PROTECTED]` | Replace unquoted `wheel=$(ls dist/*.whl)` in `blocks/python/ci/e2e.yml.jinja:30` (moved from `build.yml.jinja`) with a safe Bash glob array and single-wheel assertion. | `Adopt (R1 Submitted: A)` (`Recommendation · H`) | Local shell hygiene (`blocks/python/ci/e2e.yml.jinja:30`) | **Change:** 1 CI fragment + `.github/workflows/ci.yml` `[PROTECTED]` + snapshots; **Leave:** fragile `ls` parsing breaks on whitespace or multiple wheels. |
| **G10** | **`D1.3` / `C3` · Flow A:** `pyproject.toml.jinja`, `blocks/python/{block.toml,mise.toml.jinja}` | Keep `ty` (`0.0.107` beta) as default type checker with `PYTHON_TYPES=mypy` fallback (or retire fallback if `C3=C`), documenting `pyrefly`/`basedpyright` in Stage D. | `Confirm C3` (`Recommendation · H`) | [`ty`](https://github.com/astral-sh/ty/releases), [`pyrefly`](https://github.com/facebook/pyrefly/releases) | **Change:** none (unless `C3=C`); **Leave:** Astral toolchain consistency + fast IDE LSP. |
| **G11** | **`D1.2` · Flow B:** `includes/python.jinja`, root `pyproject.toml`, `template/.git_archival.txt.jinja` | Keep `hatchling` + `gitversioned` + `.git_archival.txt` and align root `hatchling>=1.33` in `pyproject.toml:11` (`D1.2=A`). | `Keep + Align (R1 Submitted: A)` (`Recommendation · H`) | [`uv_build`](https://docs.astral.sh/uv/concepts/build-backend/), [`git-versioned`](https://github.com/markurtz/git-versioned) | **Change:** 1-line lower bound alignment in root `pyproject.toml:11`; **Leave:** preserves polyglot tag versioning. |
| **G12** | **`D1.1` · Flow A & B:** `copier.yml`, `pyproject.toml.jinja`, `uv.lock` | Keep native `uv.lock` as committed lockfile and rely on `uv export --format pylock.toml` if PEP 751 interchange is needed (`D1.1=A`). | `Keep (R1 Submitted: A)` (`Recommendation · H`) | [PEP 751](https://peps.python.org/pep-0751/), [`uv`](https://docs.astral.sh/uv/) | **Change:** none; **Leave:** PEP 751 lacks native `uv` workspace/group ergonomics. |
| **G13** | **`D2.2` · Flow A:** `pyproject.toml.jinja`, `.config/mise/tasks/core/security.jinja` | Defer `[tool.uv.audit] malware-check = true` / `uv audit` while Astral marks them preview/unstable; continue using `osv-scanner` on `uv.lock`. | `Keep (R1 Submitted: A)` (`Recommendation · H`) | [`uv audit` Docs](https://docs.astral.sh/uv/) | **Change:** none; **Leave:** avoids unstable preview flags while `osv-scanner` + `exclude-newer` + `python:security` cover `uv.lock`. |

### Planned Stage C System Changes *(Pending `C1`–`C4` Confirmation)*

- [ ] **Flow A (`G2` per `C3`, `G6`, `G11`, optional `C1=B`):** Update `blocks/python/mise.toml.jinja:26`, `template/{% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja`, and root `pyproject.toml` (apply `C3` for `mypy`, trim redundant Ruff selectors `"C"`, `"D203"`, `"D213"`, align root `hatchling>=1.33`, leave `T29` `[tool.pytest]` intact if `C1=A`), then run `uv lock` if `C3=A`.
- [ ] **Flow B (`G7`):** Remove dead `exclude = ["/.gitignore"]` in `includes/python.jinja:113`.
- [ ] **Flow A (`G4` per `C2`, `G8`):** Update `template/.config/mise/tasks/{% if 'python' in enabled_blocks %}python{% endif %}/lint.jinja` `[PROTECTED]` (propagated to `.config/mise/tasks/python/lint` `[PROTECTED]`) to run `[ -f uv.lock ] && core_run "uv.lock" uv lock --check --offline` (`C2=A`) and validate `apps/api/pyproject.toml` and `crates/python-ext/pyproject.toml` when present.
- [ ] **Flow B (`G9`):** Update `blocks/python/ci/e2e.yml.jinja:30` (propagated to `.github/workflows/ci.yml` `[PROTECTED]`) to select the wheel via a safe Bash glob array + single-file guard.
- [ ] **Cross-doc skill (`C4=A`):** Expand `Verbs` in `template/.agents/skills/{% if 'python' in enabled_blocks %}python{% endif %}/SKILL.md.jinja:41` (and root `.agents/skills/python/SKILL.md` via `mise run self`) to include `python:format`, `python:lint`, `python:types`, `python:security`, and `python:test-docs`.
- [ ] **Propagation & verification:** Run `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots` (updating `.config/mise/config.toml` `[PROTECTED]`, `.github/workflows/ci.yml` `[PROTECTED]`, and `tests/snapshots/{python,polyglot}/**`), then pass `mise run check`, `mise run self --check`, `mise run test-int`, and `mise run test-renders -- -k python`. *(If a hook or permission check blocks any `[PROTECTED]` path, stop and hand back to the maintainer.)*

### Open Questions for Maintainer Review

Superseded by the Round 2 Pre-Implementation Confirmation Points `C1`–`C4` above (`Q2` already resolved at `7 days` in baseline; `Q1` and `Q3` folded into `C3`; `Q4` submitted as `D2.2=A`).

### Sign-Off Record

- **Decision Status:** `Approved` *(`DECISIONS: T30 (Round 2)` — `C1: B, C2: A, C3: C, C4: A`, `D1.1`–`D4.2 = A`, `SETTLED_OVERRIDES: none`)*
- **Approved By:** Maintainer (`2026-11-29`)
- **Date:** `2026-11-29`
- **Notes:** Confirmed Pytest 9 `strict = true` (`C1: B`, clearing `tombi`'s `xfail_strict` deprecation warning), offline `uv lock --check --offline` (`C2: A`), complete retirement of `PYTHON_TYPES=mypy` swap in favor of single `ty` default (`C3: C`, superseding `D1.3: A` / `D3.1: A`), and newcomer-first `docs/concepts/blocks/python.md` + `T01`–`T29` cross-doc/skill sync (`C4: A`). Protected template edits to `template/.config/mise/config.toml.jinja` and `template/.config/mise/tasks/{% if 'python' in enabled_blocks %}python{% endif %}/lint.jinja` were staged in `.renders/t30-protected-patches.patch`, applied by the maintainer, propagated via `mise run self && mise run snapshots`, and verified via `mise run check`; the temporary patch file was removed.

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied (`2026-11-29`):**
  - **Retire `PYTHON_TYPES=mypy` (`C3: C`):** Removed `[[swap]]` from `blocks/python/block.toml`, simplified `blocks/python/mise.toml.jinja` `[tasks."python:types"]` to `uv run{{ all_pkg }} --quiet ty check`, removed `PYTHON_TYPES` from `blocks/python/env.example.jinja` and deleted `blocks/python/env.toml.jinja`, removed `mypy` comments and `[tool.mypy]` from `template/.../pyproject.toml.jinja` and root `pyproject.toml`, and updated `tests/unit/test_blocks.py::TestLoadBlocks::test_loads_structured_swaps` to test `[[swap]]` parsing via `tmp_path`.
  - **Pytest 9 `strict = true` (`C1: B`), Ruff (`D3.3: A`), `hatchling` (`D1.2: A`), sdist (`D4.1: A`), Skill (`C4: A`):** Replaced `--strict-markers`, `--strict-config`, and deprecated `xfail_strict = true` with `strict = true` under `[tool.pytest]` (keeping `pytest>=9.0.3,<9.2`), trimmed redundant Ruff `"C"`, `"D203"`, `"D213"` (keeping `TC001`–`TC003`), aligned root `hatchling>=1.33` in `pyproject.toml:11`, removed dead `exclude = ["/.gitignore"]` in `includes/python.jinja:113`, and expanded `Verbs` in `template/.agents/skills/{% if 'python' in enabled_blocks %}python{% endif %}/SKILL.md.jinja:41`.
  - **Bash 3.2 Wheel Glob Safety (`D4.2: A`):** Replaced `wheel=$(ls dist/*.whl)` with `{% raw %}`-escaped Bash 3.2 `wheels=(dist/*.whl)` array + single-wheel guard in `blocks/python/ci/e2e.yml.jinja` and `blocks/core/ci/e2e.yml.jinja`.
  - **Protected `.config/mise/` template edits (`C2: A`, `D3.4: A`, `C3: C`):** Applied by the maintainer (`template/.config/mise/config.toml.jinja` dynamic swap comment guard; `template/.config/mise/tasks/.../python/lint.jinja` `uv lock --check --offline` + `apps/api`/`crates/python-ext` `validate-pyproject` checks), propagated to `.config/mise/config.toml` and `.config/mise/tasks/python/lint` via `mise run self`, and temporary `.renders/t30-protected-patches.patch` removed.
  - **Propagation:** Ran `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots` (`general`, `minimal`, `polyglot`, `python` snapshots updated).
- **Checks Run:**
  - `git apply .renders/t30-protected-patches.patch && mise run self && mise run snapshots && mise run check` -> exit `0` (`wrote .config/mise/config.toml`, `wrote .config/mise/tasks/python/lint`, `[python:lint] -- core: uv.lock` resolved 67 packages in 42ms, `254 passed` unit tests, `core:lint` `Found 0 errors, 0 warnings`)
  - `mise run self && mise run snapshots && mise run docs:prose` -> exit `0` (`0 errors, 0 warnings and 0 suggestions in 84 files`)
  - `mise run python:test-int` -> `16082 passed, 2797 skipped` (concurrent `T28`/`T29` workspace snapshot writes at `21:20:30` caused 1 stale `test_matches_snapshot[polyglot]` diff and 83 `pairwise-01` setup stat errors mid-run; re-running `pytest tests/integration/test_render_structure.py -k test_matches_snapshot` -> `4 passed, 58 skipped` and `pytest tests/integration/ -k pairwise-01` -> all `306` items passed)
  - `mise run test-renders -- -k python` -> `25 passed, 60 skipped, 8 failed, 12 errors` (all `[python]` `TestPythonVerbs` & `TestPythonRelease` tests passed; the `8` failures are pre-existing/concurrent `core:format`/`core:lint`/`core:test-int` checks in `DEVELOPING.md`, `tests/README.md`, and `docs/project/index.md`, and the `12` setup errors are `[polyglot]` `crates/python-ext` failing on the local `1.100.0-aarch64-apple-darwin` `rustup` toolchain)

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/blocks/python.md` *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile — framed as a newcomer-first overview of the general Python packaging, workspace, quality, and OIDC release model, rationale/trade-offs, and external adoption / internal extension guide rather than gap-fix history)*
- **Shared File Updates (`C4`):**
  - `zensical.toml` (`{ "Blocks and polyglot stacks" = ["concepts/blocks/python.md"] }`), `docs/concepts/index.md` (`Blocks and Polyglot Stacks` list), `.config/vale/styles/config/vocabularies/Project/accept.txt` + `template/.config/{% if 'docs' in enabled_blocks %}vale{% endif %}/styles/config/vocabularies/Project/accept.txt.jinja` (`Astral('s)?`, `isort`, `metaclass(es)?`, `Pylint('s)?`, `pyupgrade`, `sdists?`, `xfail`), [PRD](../docs-deep-dives-prd.md) status
  - `C4=A/B`: sync `docs/concepts/workflows/ci-pipeline-and-pr-checks.md:101` (`T10`) to include `python:security` / `node:security` inside Stage 1 quality jobs
  - `C4=A`: sync `template/.agents/skills/{% if 'python' in enabled_blocks %}python{% endif %}/SKILL.md.jinja:41` (`Verbs` line) + root `.agents/skills/python/SKILL.md`
- **Verification Results:**
  - [x] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`)
  - [x] `mise run format --check && mise run check`
  - [x] `mise run docs:links && mise run docs:prose` (`0` Vale errors)
  - [x] `mise run self --check` *(after protected patches and Stage C template/block updates)*

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
