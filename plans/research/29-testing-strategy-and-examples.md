<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T29` — Testing Architecture, Coverage, Matrix & Examples

- **Task ID:** `T29` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/tooling/testing-strategy-and-examples.md`
- **Priority / Scope:** `P2` · `R+O+Gen`
- **Current Stage:** `Done` *(Stages A–D complete; protected `.config/mise/tasks/**` + coupled `nightly.yml.jinja` hunks staged cleanly in `.renders/t29-protected-patches.patch`)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** Approved (`DECISIONS: T29`, `2026-11-29` — `D1.1a=A`, `D1.1b=W` strict monotonic superset `PR ⊂ main ⊂ nightly ⊂ weekly`, `D1.1c=A`, `D2.3=A`, `D1.2=A`, `D1.3=A`, `D3.1=A`, `D2.1=A`, `D2.2=A`, `D3.2=A`, `D3.3=A`, `D3.4=A`, `D4.1=A`, `D4.2=A`, `D5.1=A`, `SETTLED_OVERRIDES: none`)
- **Preflight Record:** Executed `2026-11-24` on branch `main` (re-verified live on disk `2026-11-27` and `2026-11-29` after `T01`–`T28` completed); working tree was **dirty** at preflight (in-progress Phases 0–3 baseline + `plans/`), so work is left uncommitted and interactive decision HTML v2 is saved to gitignored `.renders/decision-29-testing-strategy-and-examples.html`.

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

Modern polyglot repositories and project generators cannot rely on a single flat `tests/` folder or a single raw coverage threshold. As suites grow across multiple runtimes, CI needs clear isolation boundaries, fast feedback loops on pull requests, deterministic handling of flakiness, and runnable documentation that stays synced with public APIs.

- **Classify tests orthogonally by scope (what they verify) and size/resources (how fast and isolated they are):** [Software Engineering at Google, Chapter 11 ("Testing Overview")](https://abseil.io/resources/swe-book/html/ch11.html) separates *scope* (unit, integration, end-to-end) from *size* (Small: single-process, no network/disk; Medium: localhost services/containers; Large: multi-machine/browser E2E) so fast, deterministic tests gate every change while heavier suites run on slower cadences. [Martin Fowler's Practical Test Pyramid](https://martinfowler.com/articles/practical-test-pyramid.html) and [Kent C. Dodds's Testing Trophy](https://kentcdodds.com/blog/the-testing-trophy-and-testing-classifications) highlight the trade-off between backend/library suites (wide isolated unit base, fewer E2E tests) and UI/frontend apps (heavier investment in integration/component tests with real DOM and mocked HTTP). The [OpenSSF OSPS Baseline (`2025-10-10`)](https://baseline.openssf.org/versions/2025-10-10) codifies automated pre-merge execution (`OSPS-QA-06.01`), documented test execution (`OSPS-QA-06.02`), and a clear testing policy for major changes (`OSPS-QA-06.03`).
- **Pair a non-regressing project baseline with per-change diff coverage rather than chasing 100% total coverage:** Empirical analysis in [Code Coverage at Google (Ivanković et al., ESEC/FSE 2019)](https://research.google/pubs/code-coverage-at-google/) and [Google's Code Coverage Best Practices (`2020-08`)](https://testing.googleblog.com/2020/08/code-coverage-best-practices.html) shows that absolute project-wide thresholds (`60%` acceptable, `75%` commendable, `90%` exemplary) serve best as macro health indicators, whereas **changelist (diff) coverage** (`90%` lower threshold, `99%` aspirational per commit) is actionable in code review. In Python, [`coverage.py`](https://github.com/nedbat/coveragepy/blob/master/doc/config.rst) supports branch coverage (`branch = true`) and defaults to the low-overhead `sys.monitoring` (`sysmon`) tracer on Python 3.14+ (note: on Python 3.12 and 3.13, `sysmon` does not support branch coverage, requiring the C tracer). In Rust, [`cargo-llvm-cov`](https://github.com/taiki-e/cargo-llvm-cov/blob/main/README.md) provides stable line and region coverage (branch coverage still requires nightly) and exports `lcov` for [`diff-cover`](https://github.com/Bachmann1234/diff_cover/blob/main/README.rst). Following the 2021 Codecov supply-chain breach, security-conscious teams avoid piping third-party coverage uploaders (`curl | bash`) in CI with access to secrets, preferring self-hosted baselines and untrusted-artifact extraction.
- **Quarantine or eliminate flaky tests; never hide them behind silent blanket retries:** Google's empirical analyses ([Flaky Tests at Google, `2016-05`](https://testing.googleblog.com/2016/05/flaky-tests-at-google-and-how-we.html); [Where Do Our Flaky Tests Come From?, `2017-04`](https://testing.googleblog.com/2017/04/where-do-our-flaky-tests-come-from.html)) report `~1.5%` of test runs flaky, `~16%` of tests exhibiting some flakiness, and `~84%` of pass-to-fail transitions caused by flaky tests, with weekly flakiness scaling sharply by test size (`0.5%` Small, `1.6%` Medium, `14%` Large) and browser drivers (`10.45%` Java WebDriver, `18.72%` Python WebDriver vs. `1.65%` overall). Best practice restricts retries to explicitly marked or scoped slow/browser tests (as [`nextest-rs/nextest`](https://github.com/nextest-rs/nextest/blob/main/.config/nextest.toml) does via `[[profile.ci.overrides]]` on integration binaries) and parses JUnit `<flakyFailure>` / `<rerun>` elements ([`cargo-nextest` JUnit](https://nexte.st/docs/machine-readable/junit/), [`pytest-rerunfailures`](https://github.com/pytest-dev/pytest-rerunfailures/blob/master/README.rst)) so retried tests trigger warnings and bug issues instead of disappearing.
- **Use constraint-aware combinatorial (pairwise) testing for template configuration matrices:** [NIST SP 800-142](https://csrc.nist.gov/pubs/sp/800/142/final), [Kuhn, Wallace & Gallo (`2004`)](https://csrc.nist.gov/pubs/journal/2004/06/software-fault-interactions-and-implications-for-s/final), and the [NIST Combinatorial Testing FAQs](https://csrc.nist.gov/projects/automated-combinatorial-testing-for-software/faqs) establish the *interaction rule*: most software faults are triggered by single parameters or 2-way interactions, while 4-to-6-way arrays catch nearly all interaction faults when constraints are modeled accurately. Naive pairwise generators (such as [`allpairspy`](https://github.com/thombashi/allpairspy/blob/master/README.rst) with post-hoc `filter_func`) can silently drop valid pairs when cross-factor constraints exist, making constraint-aware covering arrays (such as greedy selection over legal rows or NIST ACTS) essential for template generators.
- **Verify template generators through committed golden snapshots, lifecycle `copier update` tests, and live execution:** Comparing rendered output trees against normalized snapshots catches unintended template diffs in code review, complementing snapshot libraries like [`insta`](https://github.com/mitsuhiko/insta/releases) (`1.49.0`) or [`syrupy`](https://pypi.org/pypi/syrupy/json) (`7.0.3`). Pairing snapshot diffs with end-to-end `copier update` lifecycle tests proves that local user edits survive template upgrades without merge conflicts.
- **Treat macOS `/bin/bash 3.2` and runnable examples/docs as first-class test targets:** Because macOS ships `GNU bash, version 3.2.57(1)-release` (verified locally `2026-11-24`) and [`koalaman/shellcheck#2850`](https://github.com/koalaman/shellcheck/issues/2850) tracks that ShellCheck (`v0.11.0`) lacks a Bash 3.2 target mode, portable shell tasks must be verified both statically and on live `macos-latest` runners. Meanwhile, executable documentation via [`Sybil`](https://sybil.readthedocs.io/en/latest/) (`10.2.0`), runnable `examples/` verified against built wheels/binaries, and checked CLI transcripts prevent tutorial rot.

### Authoritative Specifications, Standards & Frameworks

- **[OpenSSF OSPS Baseline (`2025-10-10`)](https://baseline.openssf.org/versions/2025-10-10):** `OSPS-QA-06.01` requires automated pre-merge CI tests; `OSPS-QA-06.02` requires documented test execution; `OSPS-QA-06.03` requires a documented testing policy for major changes.
- **[Software Engineering at Google, Ch. 11](https://abseil.io/resources/swe-book/html/ch11.html):** Defines test *Size* (Small, Medium, Large) orthogonal to *Scope* (Unit, Integration, E2E) and explains why deterministic Small tests maximize CI velocity.
- **[NIST SP 800-142](https://csrc.nist.gov/pubs/sp/800/142/final) & [NIST Combinatorial Testing](https://csrc.nist.gov/projects/automated-combinatorial-testing-for-software):** Standardizes *t*-way combinatorial testing, covering arrays, and constraint handling based on [Kuhn, Wallace & Gallo (2004)](https://csrc.nist.gov/pubs/journal/2004/06/software-fault-interactions-and-implications-for-s/final).
- **[pytest Configuration Reference (`pytest 9.2.0`)](https://docs.pytest.org/en/stable/reference/customize.html):** Introduced native TOML `[tool.pytest]` and `pytest.toml` in `9.0`, superseding INI-mode `[tool.pytest.ini_options]`.
- **[`cargo-nextest` Retries & JUnit Specs](https://nexte.st/docs/features/retries/) / [JUnit](https://nexte.st/docs/machine-readable/junit/):** Defines `[profile.ci]` retries, `[[profile.ci.overrides]]` scoping, and `<flakyFailure>` JUnit XML reporting.
- **[`coverage.py` Config Docs (`7.17.5`)](https://github.com/nedbat/coveragepy/blob/master/doc/config.rst):** Documents `branch = true`, `parallel = true`, and `sysmon` (`sys.monitoring`) behavior on Python 3.12–3.14+.

#### Current State of Repository Tooling (Verified `2026-11-24`)

| Tool / Standard | Repo Pin (Root / Template / Block) | Latest Verified (`2026-11-24`) | Notes & Deprecations |
| :--- | :--- | :--- | :--- |
| **`pytest`** | Root `>=9.0.3,<10` (resolved `9.2.0`); Template `>=9.2,<10` | `9.2.0` (`2026-10-27`) | Native `[tool.pytest]` TOML since `9.0`. **Breaking interaction:** `9.2.0` `Node._id` breaks `pytest-xdist 3.8.0` `--dist loadgroup`. |
| **`pytest-xdist`** | `>=3.8,<4` (Root & Template) | `3.8.0` (`2025-07-01`) | `--dist loadgroup` broken on `pytest >= 9.2.0` ([`pytest-xdist#1388`](https://github.com/pytest-dev/pytest-xdist/pull/1388) open). |
| **`pytest-cov`** | `>=7.1.0,<8` (Root) / `>=7.1,<8` (Template) | `7.1.0` (`2026-03-21`) | Consistent total reporting across formats (`#641`). |
| **`coverage`** | Transitive via `pytest-cov` | `7.17.5` (`2026-11-23`) | `sysmon` default on Python 3.14+ with branch support; Python 3.12–3.13 `sysmon` lacks branch coverage. |
| **`diff-cover`** | `>=11.0,<12` (Root & Template) | `11.0.4` (`2026-11-19`) | Supports Cobertura XML and LCOV; JSON/Markdown output, optional `--fail-under`. |
| **`pytest-asyncio`** | `>=1.5,<2` (Template) | `1.5.0` (`2026-11-12`) | `asyncio_mode = "auto"`, `asyncio_default_fixture_loop_scope = "function"`. |
| **`pytest-rerunfailures`** | `>=16.7,<17` (Template) | `16.7` (`2026-09-17`) | Opt-in `@pytest.mark.flaky`; records `<rerun>` in JUnit XML. |
| **`pytest-mock`** | Root `>=3.15.1,<4`; Template `>=3.17,<4` | `3.17.0` (`2026-10-17`) | Minor floor skew between root and template. |
| **`sybil`** | `>=10.1,<11` (Template) | `10.2.0` (`2026-11-22`) | Evaluates Markdown `python` code blocks with `<!-- skip: next -->`. |
| **`hypothesis`** | `>=6.170,<7` (Template `fuzzing` opt-in) | `6.170.17` (`2026-11-20`) | `dev` (`50`) and `ci` (`300`, `deadline=None`) profiles in `conftest.py`. |
| **`respx` / `httpx2`** | `>=0.23` / `>=2.16,<3` (`api`) | `0.23.1` (`2026-04-08`) / `2.16.2` (`2026-11-16`) | Offline HTTP mocking & ASGI `TestClient` transport. |
| **`copier`** | `>=9.19` (Root `pyproject.toml`) | `9.19.1` (`2026-10-13`) | Drives `render`, `update`, and snapshot/matrix integration tests. |
| **`cargo-nextest`** | `0.9.152` (`blocks/rust/tools.toml.jinja`) | `0.9.152` (`2026-11-13`) | Process-per-test Rust runner; `[profile.ci]` JUnit XML & retries. |
| **`cargo-llvm-cov`** | `0.9.2` (`blocks/rust/tools.toml.jinja`) | `0.9.2` (`2026-11-20`) | Integrates with `nextest`; emits LCOV and JSON line totals. |
| **`cargo-fuzz`** | `0.13.2` (Linux only, `fuzzing` opt-in) | `0.13.2` (`2026-06-09`) | LibFuzzer runner on nightly in `weekly.yml`. |
| **`container-structure-test`** | `1.22.1` (`blocks/oci/tools.toml.jinja`) | `v1.22.1` (`2025-12-16`) | Verifies built OCI image binaries, users, and files (`oci:test-e2e`). |
| **`vitest` / `@vitest/browser-playwright`** | `5.1.0` (`pnpm-workspace.yaml.jinja`) | `5.1.1` (`2026-11-18`) | Unit/DOM (`jsdom` + `msw`) and real-browser (`wasm`) testing. |
| **`@playwright/test` / `msw` / `@axe-core/playwright`** | `1.65.1` / `3.0.5` / `4.14.0` | `1.65.1` (`2026-11-13`) / `3.0.7` (`2026-11-18`) / `4.14.1` (`2026-11-24`) | Static site E2E + WCAG accessibility scans. |
| **`shellcheck`** | `0.11.0` (`blocks/core/tools.toml.jinja`) | `v0.11.0` (`2026-01-05`) | Lints shell tasks; no Bash 3.2 target mode ([`shellcheck#2850`](https://github.com/koalaman/shellcheck/issues/2850)). |
| **`@vitest/coverage-v8`** *(alt)* | Not configured | `5.1.1` (`2026-11-18`) | Native V8 coverage provider for Vitest (`web` / `contract`). |
| **`allpairspy`** *(alt)* | Not used (`matrix.py` greedy solver) | `2.5.1` (`2023-07-08`) | Post-hoc `filter_func` can miss valid pairs under constraints. |
| **`syrupy` / `insta` / `pytest-copie`** *(alts)* | Not used (`snapshots.py`) | `7.0.3` / `1.49.0` / `0.3.1` | Value/tree snapshot plugins and Copier pytest fixture plugin. |
| **`pytest-examples` / `trycmd`** *(alts)* | Not used (`Sybil` + `_examples.py`) | `0.0.18` / `v1.2.1` (`2026-07-21`) | Markdown code-block & CLI transcript runners. |
| **`mutmut` / `cargo-mutants` / Stryker** *(alts)* | Not configured | `3.8.1` / `v27.1.0` / `10.1.1` | Mutation testing engines for fault-detection verification. |
| **`bats-core` / `criterion.rs`** *(alt / opt-in)* | Not used / `rust` `benchmarks` opt-in | `v1.14.0` (`2026-07-21`) / `0.7.0` (`2025-07-25`) | Shell TAP test framework; Rust micro-benchmark harness. |

### Common Production Setups & Trade-Off Patterns

| Approach / Pattern | Strengths (Strongest Case For It) | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **Tier-by-folder (`unit/`, `integration/`, `e2e/`) + pathway markers *(adopted)*** | Gives every block and tool a predictable filesystem contract (`mise run test-unit` vs. `test-int` vs. `test-e2e`) aligned with Google Size/Scope separation and `OSPS-QA-06`. | Can mislead contributors if documented pathway markers (`smoke`/`sanity`/`regression`) are not actually filtered in CI. | Multi-language templates needing uniform mise verbs across Python, Rust, Node, Web, API, and OCI. |
| **Single `tests/` tree with marker-only filtering *(alt)*** | Minimal directory nesting; avoids deciding whether a borderline test is unit or integration upfront. | Hard to enforce fast, offline unit isolation (`check` running `test-unit` only) or run built-wheel E2E tests separately without custom selection flags. | Small single-language libraries without built-artifact E2E tiers. |
| **Self-hosted `.coverage-baseline.json` + `diff-cover` *(adopted)*** | Zero third-party SaaS tokens or uploaders (eliminating Codecov-style CI secret exposure); PR reports stay fork-safe by reading only sanitized numeric JSON; `0.5`-point tolerance catches regressions without hardcoding arbitrary global floors. | Baseline PRs require `BOTS_APP_CLIENT_ID`; `diff-cover` without `--fail-under` is purely advisory; non-Python/Rust blocks (`web`, `api`, `python-ext`) lack coverage metrics. | Security-hardened OSS templates running fork PRs with `permissions: {}`. |
| **Third-party coverage SaaS (Codecov / Coveralls) *(alt)*** | Rich line-by-line PR annotations, multi-language report merging, and historical trend dashboards without maintaining custom bot PRs. | Requires uploaders/tokens or external apps; historical supply-chain target (Codecov 2021 breach); extra workflow egress allowlisting. | Org repos already standardized on hosted coverage dashboards. |
| **Mutation testing (`mutmut`, `cargo-mutants`, Stryker) *(alt)*** | Directly measures whether tests catch injected bugs instead of merely executing lines. | Order-of-magnitude slower than unit/coverage runs; noisy equivalent mutants; high CI compute cost on large matrices. | Critical core parsers/crypto modules or nightly deep-verification jobs. |
| **Committed full-tree normalized snapshots (`tests/snapshots/`) *(adopted)*** | Makes every change to generated files visible directly in `git diff` during PR review across `general`, `minimal`, `python`, and `polyglot`. | High diff churn on template-wide refactors; requires sequential `mise run snapshots` integration across parallel PRs. | Copier/Cookiecutter generators where reviewing exact rendered output is critical. |
| **Assertion-only template tests (`pytest-copie` / `syrupy`) *(alts)*** | Zero committed snapshot directories; `pytest-copie` provides turnkey Copier tempdir fixtures; `syrupy` handles per-expression snapshots. | Harder for reviewers to audit unintended whole-file or whitespace/header regressions across all 4 showcase trees. | Templates with fast-changing scaffolding where full-tree diffs cause excessive merge churn. |
| **Custom greedy constrained pairwise solver (`matrix.py`) *(adopted)*** | Deterministic `36`-case array guaranteed to cover every legal factor pair across `23,256` valid rows without dropping pairs to post-hoc filtering. | Custom ~390-line module to maintain; only covers `2`-way factor pairs (`FACTORS` omits boolean opt-ins like `docs_blog`, `roadmap`). | Heavily constrained template option spaces where `allpairspy`'s `filter_func` drops valid pairs. |
| **`allpairspy` / NIST ACTS *(alts)*** | Off-the-shelf generators; NIST ACTS natively handles constraints and *t*-way (`t > 2`) arrays. | `allpairspy` post-hoc filtering breaks pair coverage under tight constraints; ACTS requires a JVM runtime. | Unconstrained parameter tables (`allpairspy`) or safety-critical systems needing 3-to-6-way arrays (ACTS). |
| **Manifest-driven multi-surface `examples/` + `Sybil` *(adopted)*** | Single `examples/manifest.toml` drives runner, `README.md` index, Zensical docs, and `weekly.yml`; `Sybil` executes real Markdown snippets with shared per-file state. | `Sybil` covers Python blocks only; `cli.md` transcript checks require exact output matching (with `...` wildcards) and fail on unchecked timeouts/exit codes unless guarded. | Polyglot SDKs/CLIs teaching the same task across Python, Rust, TypeScript, Web, CLI, and notebooks. |
| **`trycmd` / `pytest-examples` / FastAPI `docs_src/` *(alts)*** | `trycmd` gives Rust-native CLI transcript testing with exit-code assertions; `pytest-examples` lints + runs Markdown snippets; `docs_src/` keeps typed IDE-checked sample modules. | `trycmd` is Rust/CLI-only; `pytest-examples` lacks Sybil's cross-block shared namespace; `docs_src/` duplicates files outside Markdown. | Rust CLIs (`trycmd`) or single-language Python docs (`docs_src/` / `pytest-examples`). |

### Open-Source Repository Benchmarks (Read Directly from Live Files on `2026-11-24`)

| Repository | Test & Coverage Setup | Snapshot / Matrix / Example Pattern | Key Observations |
| :--- | :--- | :--- | :--- |
| **[`copier-org/copier`](https://github.com/copier-org/copier/blob/master/pyproject.toml)** + [CI](https://github.com/copier-org/copier/blob/master/.github/workflows/ci.yml) | `[tool.pytest]` (`pytest==9.1.1`), `pytest-cov==7.1.0`, `pytest-xdist==3.8.0` (`-n auto -ra`), `impure` marker | Multi-OS/Python CI matrix (`mise` setup); uploads `coverage.xml` to Codecov | Pins `pytest==9.1.1` (below `9.2.0`), uses native `[tool.pytest]` TOML table, and detects `CTracer` in `conftest.py` to avoid timeout kills during coverage runs. |
| **[`fastapi/fastapi`](https://github.com/fastapi/fastapi/blob/master/pyproject.toml)** + [`scripts/test.sh`](https://github.com/fastapi/fastapi/blob/master/scripts/test.sh) | `[tool.pytest]`, `--strict-markers`, `pytest-xdist`, `pytest-cov`, `coverage[toml] >=7.13` | `PYTHONPATH=./docs_src` runnable docs samples tested via `pytest -n auto --dist loadgroup` | Explicitly caps `"pytest >=9.0.0,<9.2"` with inline comment citing `pytest-dev/pytest-xdist/pull/1388` (`loadgroup` breakage on `pytest >= 9.2`). |
| **[`pydantic/pydantic`](https://github.com/pydantic/pydantic/blob/master/pyproject.toml)** + [CI](https://github.com/pydantic/pydantic/blob/master/.github/workflows/ci.yml) | `[tool.pytest]`, `coverage[toml]` (`branch = true`), `hypothesis`, `pytest-mock`, `pytest-run-parallel` | `pytest-examples` for Markdown code samples; Linux/macOS/Windows CI matrix | Combines branch coverage, Hypothesis property testing, thread-safety checks, and `pytest-examples` directly in `pyproject.toml`. |
| **[`pola-rs/polars`](https://github.com/pola-rs/polars/blob/master/py-polars/pyproject.toml)** | `[tool.pytest.ini_options]`, `--strict-markers`, `branch = true`, `fail_under = 85`, Ruff `PT` lint rules | Default `addopts` excludes `-m "not slow and not write_disk and not release and not docs and not hypothesis and not benchmark and not ci_only"` | Uses strict marker taxonomy to keep local developer runs fast while gating full marker sets in CI. |
| **[`astral-sh/uv`](https://github.com/astral-sh/uv/blob/master/.config/nextest.toml)** + [CI](https://github.com/astral-sh/uv/blob/master/.github/workflows/ci.yml) | `cargo-nextest` with `[test-groups]` (`serial`, `io-bound`), `[profile.ci.junit]`, setup hooks | Dedicated `test-macos` CI job; uploads coverage outside reusable workflows | Uses nextest concurrency groups and setup hooks rather than blanket retries to stabilize filesystem/network-sensitive tests. |
| **[`jdx/mise`](https://github.com/jdx/mise/blob/main/tasks.toml)** + [`test.yml`](https://github.com/jdx/mise/blob/main/.github/workflows/test.yml) | `cargo nextest` (`ci` / `ci-shared` profiles, `--no-fail-fast`) | `cargo insta test` snapshots; split `test:unit` + `test:e2e` tasks | Separates fast unit runs from full E2E runs (`mise tasks run test:unit` / `test:e2e --all`) and uses `insta` for CLI output snapshots. |
| **[`nextest-rs/nextest`](https://github.com/nextest-rs/nextest/blob/main/.config/nextest.toml)** | Self-hosted `.config/nextest.toml` with JUnit `store-success-output = true` | Scoped `[[profile.ci.overrides]]` with `retries = { count = 3, backoff = "fixed", delay = "1s" }` on integration packages only | Does **not** set global `retries` in `[profile.ci]`; scopes retries strictly to resource-constrained macOS/integration binaries with an explanatory comment. |

### Failure Modes, Incidents & Empirical Evidence

- **Live `pytest 9.2.0` + `pytest-xdist 3.8.0` `--dist loadgroup` breakage (reproduced locally `2026-11-24`):** Inspecting `.venv`'s installed `xdist.remote` (`3.8.0`) alongside `_pytest.nodes.Node.nodeid` (`9.2.0`) confirms `xdist.remote` mutates `item._nodeid = f"{item.nodeid}@{'_'.join(sorted(gnames))}"`, whereas pytest `9.2.0` returns `str(self._id)` from `Node.nodeid`. As documented in [`fastapi/fastapi/pyproject.toml`](https://github.com/fastapi/fastapi/blob/master/pyproject.toml) and [`pytest-dev/pytest-xdist#1388`](https://github.com/pytest-dev/pytest-xdist/pull/1388), `--dist loadgroup` silently loses `@pytest.mark.xdist_group` grouping under `pytest >= 9.2`, risking redundant session fixture setups and worker races in `mise run test-renders`.
- **Codecov Bash Uploader supply-chain compromise (`Jan 31 – Apr 1, 2021`, disclosed `Apr 15, 2021`):** According to [Codecov's security postmortem](https://about.codecov.io/security-update/), an attacker extracted a Google Cloud Storage HMAC key from Codecov's Docker image creation process and modified `codecov.sh` (affecting the Bash Uploader, GitHub Action, CircleCI Orb, and Bitrise Step) to exfiltrate CI environment variables and git remotes. This directly justifies keeping coverage computation and `.coverage-baseline.json` ratcheting self-hosted inside CI without external uploader scripts or secret-bearing PR steps.
- **Empirical flaky test rates by test size (`Google Testing Blog`, `2016-05` & `2017-04`):** Google measured `~1.5%` of all test runs as flaky, `~16%` of tests exhibiting flakiness, and `~84%` of pass-to-fail transitions attributable to flakes ([`2016-05`](https://testing.googleblog.com/2016/05/flaky-tests-at-google-and-how-we.html)); weekly flake rates jumped from `0.5%` (Small) and `1.6%` (Medium) to `14%` (Large), with WebDriver UI tests reaching `10.45%`–`18.72%` ([`2017-04`](https://testing.googleblog.com/2017/04/where-do-our-flaky-tests-come-from.html)). Keeping fast unit/integration tiers deterministic while isolating browser/E2E checks and logging every retry in job summaries limits flake drag without hiding real bugs.
- **Project-wide coverage vanity vs. per-commit diff coverage (`ESEC/FSE 2019` & `Google Testing Blog`, `2020-08`):** [Ivanković et al. (2019)](https://research.google/pubs/code-coverage-at-google/) and [Google's coverage guidelines](https://testing.googleblog.com/2020/08/code-coverage-best-practices.html) show that rigid 100% repo-wide mandates encourage superficial tests, whereas reviewing **delta (diff) coverage** (`90%` floor) keeps new code well-tested.
- **macOS `/bin/bash 3.2.57` portability & ShellCheck gap:** Local `/bin/bash --version` reports `GNU bash, version 3.2.57(1)-release` (`2007`); Bash 4+ constructs (`mapfile`, `declare -A`, unguarded `"${arr[@]}"` under `set -u`) fail on stock macOS even when ShellCheck `v0.11.0` reports zero warnings ([`koalaman/shellcheck#2850`](https://github.com/koalaman/shellcheck/issues/2850)).

### What Changed in the Last 12 Months (`Nov 2025 – Nov 2026`)

1. **`pytest 9.0–9.2` (`Nov 2025 – Oct 2026`):** Added native TOML `[tool.pytest]` and `pytest.toml` (`9.0.1` `2025-11-12`), subtests, stricter marker enforcement, and `9.2.0` (`2026-10-27`) `Node._id` refactor that broke `pytest-xdist 3.8.0` `--dist loadgroup`.
2. **`coverage.py 7.17.5` (`Nov 2026`) & `pytest-cov 7.1.0` (`Mar 2026`):** Made `sysmon` the default tracer on Python 3.14+ with branch coverage support (Python 3.12–3.13 `sysmon` still lacks branch coverage) and unified total-coverage calculation across report formats (`pytest-cov #641`).
3. **`Sybil 10.0–10.2` (`Mar–Nov 2026`), `diff-cover 11.0.4` (`Nov 2026`), `Hypothesis 6.170.17` (`Nov 2026`):** Sybil moved to a `uv`/`pyproject.toml` layout, ignored trailing doctest whitespace by default, and added PEP 420 namespace-package support in `10.2.0` (`2026-11-22`).
4. **JS/Rust/Container testing updates (`2025–2026`):** `Vitest 5.1.1` & `@vitest/browser-playwright 5.1.1` (`2026-11-18`), `Playwright 1.65.1` (`2026-11-13`), `@axe-core/playwright 4.14.1` (`2026-11-24`), `cargo-nextest 0.9.152` (`2026-11-13`), `cargo-llvm-cov 0.9.2` (`2026-11-20`), `cargo-mutants v27.1.0` (`2026-06-02`), and `container-structure-test v1.22.1` (`2025-12-16`).

### Verified Primary Sources & General References

| Source / Spec | Type | Version / Date | Accessed | URL | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Software Engineering at Google, Ch. 11** | Official Book | `2020` (online) | `2026-11-24` | <https://abseil.io/resources/swe-book/html/ch11.html> | Orthogonal Size (Small/Medium/Large) vs. Scope (Unit/Integration/E2E) taxonomy. |
| **OpenSSF OSPS Baseline** | Standard | `v2025-10-10` | `2026-11-24` | <https://baseline.openssf.org/versions/2025-10-10> | `OSPS-QA-06.01`, `OSPS-QA-06.02`, and `OSPS-QA-06.03` testing controls. |
| **Code Coverage at Google (ESEC/FSE)** | Paper Landing | `2019` | `2026-11-24` | <https://research.google/pubs/code-coverage-at-google/> | Industrial motivation for changelist (diff) coverage over static repo-wide targets. |
| **Google Code Coverage Best Practices** | Vendor Engineering Blog | `2020-08` | `2026-11-24` | <https://testing.googleblog.com/2020/08/code-coverage-best-practices.html> | `60%`/`75%`/`90%` global heuristics vs. `90%`–`99%` per-commit diff coverage. |
| **Flaky Tests at Google (2016)** | Vendor Engineering Blog | `2016-05` | `2026-11-24` | <https://testing.googleblog.com/2016/05/flaky-tests-at-google-and-how-we.html> | `1.5%` runs flaky, `16%` tests flaky, `84%` pass-to-fail transitions flaky. |
| **Where Do Our Flaky Tests Come From? (2017)** | Vendor Engineering Blog | `2017-04` | `2026-11-24` | <https://testing.googleblog.com/2017/04/where-do-our-flaky-tests-come-from.html> | Weekly flakiness by size (`0.5%`/`1.6%`/`14%`) and browser WebDriver (`10.45%`–`18.72%`). |
| **Codecov Security Update (2021)** | Incident Postmortem | `2021-04-15` | `2026-11-24` | <https://about.codecov.io/security-update/> | `Jan 31–Apr 1, 2021` Bash Uploader tampering via leaked Docker GCS HMAC key. |
| **NIST SP 800-142 & Combinatorial Testing** | Standard / Project | `2010` / `2026` | `2026-11-24` | <https://csrc.nist.gov/pubs/sp/800/142/final> | *t*-way combinatorial testing and covering arrays; [FAQs](https://csrc.nist.gov/projects/automated-combinatorial-testing-for-software/faqs) and [Kuhn et al. 2004](https://csrc.nist.gov/pubs/journal/2004/06/software-fault-interactions-and-implications-for-s/final). |
| **The Practical Test Pyramid** | General Reference | `2018-02-26` | `2026-11-24` | <https://martinfowler.com/articles/practical-test-pyramid.html> | Classic unit/integration/E2E granularity trade-offs. |
| **The Testing Trophy** | General Reference | `2021-06-03` | `2026-11-24` | <https://kentcdodds.com/blog/the-testing-trophy-and-testing-classifications> | Frontend integration-first ROI vs. backend test pyramid. |
| **pytest Configuration & Changelog** | Official Docs | `9.2.0` (`2026-10-27`) | `2026-11-24` | <https://docs.pytest.org/en/stable/reference/customize.html> | Native `[tool.pytest]` TOML (`9.0+`) and [`changelog.rst`](https://raw.githubusercontent.com/pytest-dev/pytest/main/doc/en/changelog.rst) `9.0`–`9.2` releases. |
| **`pytest-xdist` PR `#1388` & FastAPI pin** | Upstream PR / Repo | `2026` | `2026-11-24` | <https://github.com/pytest-dev/pytest-xdist/pull/1388> | `--dist loadgroup` breakage under `pytest >= 9.2` (corroborated in [`fastapi/fastapi`](https://github.com/fastapi/fastapi/blob/master/pyproject.toml)). |
| **`coverage.py` Config & Changelog** | Official Docs | `7.17.5` (`2026-11-23`) | `2026-11-24` | <https://github.com/nedbat/coveragepy/blob/master/doc/config.rst> | `sysmon` default on Python 3.14+, branch limitations on 3.12–3.13, [`CHANGES.rst`](https://raw.githubusercontent.com/nedbat/coveragepy/master/CHANGES.rst). |
| **`pytest-cov` Changelog & Docs** | Official Docs | `7.1.0` (`2026-03-21`) | `2026-11-24` | <https://raw.githubusercontent.com/pytest-dev/pytest-cov/master/CHANGELOG.rst> | Total coverage consistency fix (`#641`) and [`pytest-cov.readthedocs.io`](https://pytest-cov.readthedocs.io/en/latest/). |
| **`diff-cover` README** | Official Docs | `11.0.4` (`2026-11-19`) | `2026-11-24` | <https://raw.githubusercontent.com/Bachmann1234/diff_cover/main/README.rst> | Cobertura XML & LCOV support, `--compare-branch`, `--fail-under`, JSON/Markdown reports. |
| **Sybil Docs & Changelog** | Official Docs | `10.2.0` (`2026-11-22`) | `2026-11-24` | <https://sybil.readthedocs.io/en/latest/> | Markdown Python block execution & [`CHANGELOG.rst`](https://raw.githubusercontent.com/simplistix/sybil/master/CHANGELOG.rst). |
| **Hypothesis API Docs** | Official Docs | `6.170.17` (`2026-11-20`) | `2026-11-24` | <https://hypothesis.readthedocs.io/en/latest/reference/api.html> | `settings.register_profile` / `load_profile` API. |
| **`cargo-nextest` Retries & JUnit** | Official Docs | `0.9.152` (`2026-11-13`) | `2026-11-24` | <https://nexte.st/docs/features/retries/> | Retries, overrides, and [JUnit XML `<flakyFailure>`](https://nexte.st/docs/machine-readable/junit/). |
| **`cargo-llvm-cov` README** | Official Docs | `0.9.2` (`2026-11-20`) | `2026-11-24` | <https://raw.githubusercontent.com/taiki-e/cargo-llvm-cov/main/README.md> | Nextest integration, LCOV export, nightly-only branch coverage. |
| **ShellCheck Issue `#2850`** | Upstream Tracker | `v0.11.0` (`2026-01-05`) | `2026-11-24` | <https://github.com/koalaman/shellcheck/issues/2850> | Confirms ShellCheck does not enforce Bash 3.2 version-specific syntax limits. |
| **`allpairspy` README** | Upstream Docs | `2.5.1` (`2023-07-08`) | `2026-11-24` | <https://raw.githubusercontent.com/thombashi/allpairspy/master/README.rst> | Demonstrates post-hoc `filter_func` constraint filtering. |
| **PyPI / npm / GitHub Release Feeds** | Package Registries | `2026-11-24` | `2026-11-24` | <https://pypi.org/pypi/pytest/json> | Latest verified versions/dates for all PyPI, npm (`registry.npmjs.org`), and GitHub release tools. |
| **OSS Repo Benchmarks (7 Repos)** | Live Source Files | `2026-11-24` | `2026-11-24` | <https://github.com/copier-org/copier/blob/master/pyproject.toml> | Also inspected [`fastapi`](https://github.com/fastapi/fastapi/blob/master/pyproject.toml), [`pydantic`](https://github.com/pydantic/pydantic/blob/master/pyproject.toml), [`polars`](https://github.com/pola-rs/polars/blob/main/py-polars/pyproject.toml), [`uv`](https://github.com/astral-sh/uv/blob/main/.config/nextest.toml), [`mise`](https://github.com/jdx/mise/blob/main/tasks.toml), [`nextest`](https://github.com/nextest-rs/nextest/blob/main/.config/nextest.toml). |

### Unverified Leads

1. **Luo et al. (FSE 2014), *"An Empirical Analysis of Flaky Tests"*:** Original UIUC PDF (`mir.cs.illinois.edu/.../LuoETAL14FlakyTests.pdf`) returned `HTTP 404`, and ACM Digital Library (`dl.acm.org/doi/10.1145/2635868.2635920`) returned `HTTP 403`. Not cited in the verified claims above; Google Testing Blog's primary empirical studies (`2016-05`, `2017-04`) were opened directly instead.
2. **Per-domain fault-detection percentage tables in Kuhn, Wallace & Gallo (`2004`, IEEE TSE):** The NIST landing page (`csrc.nist.gov/pubs/journal/2004/...`) loaded, while the IEEE full-text PDF is paywalled. Exact per-domain percentage numbers were omitted; only qualitative conclusions directly verified on the NIST project/FAQ pages are cited.
3. **GitHub REST API merge/status metadata for `pytest-dev/pytest-xdist#1388`:** `api.github.com` returned `HTTP 403: rate limit exceeded` during unauthenticated lookup. Status was verified instead via the HTML PR page (`github.com/pytest-dev/pytest-xdist/pull/1388`), FastAPI's live pin (`<9.2`), and direct local inspection of `.venv`'s `xdist.remote` vs. `pytest 9.2.0` `Node.nodeid`.

---

## Stage B — Current Repository Audit & Gap Analysis

### Audited Repository Artifacts

- **Generator & Root Config:** `pyproject.toml`, `.config/mise/conf.d/generator.toml`, `.github/workflows/generator.yml`, `tests/README.md`, `tests/conftest.py`
- **Generator Tooling (`src/template_tools/`):** `matrix.py`, `snapshots.py`, `render.py`
- **Generator Test Suites (`tests/`):**
  - `tests/unit/test_matrix.py`, `tests/unit/test_snapshots.py`
  - `tests/integration/conftest.py`, `tests/integration/test_render_structure.py`, `tests/integration/test_examples_structure.py`, `tests/integration/test_rendered_scripts.py`, `tests/integration/test_self_hosting.py`, `tests/integration/test_update.py`, `tests/integration/test_adopt.py`
  - `tests/e2e/test_installed.py`
  - `tests/renders/conftest.py`, `tests/renders/test_render_verbs.py`, `tests/renders/test_template_lifecycle.py`
- **Template Sources (`template/` & `includes/`):**
  - `template/.config/mise/config.toml.jinja`, `template/.gitattributes.jinja`, `includes/ci.jinja`, `includes/examples.jinja`
  - `template/{% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja`, `template/{% if 'python' in enabled_blocks %}conftest.py{% endif %}.jinja`
  - `template/{% if 'python' in enabled_blocks %}tests{% endif %}/README.md.jinja`, `conftest.py.jinja`, `unit/test_stats.py.jinja`
  - `template/.config/{% if 'rust' in enabled_blocks %}nextest.toml{% endif %}.jinja`
  - `template/{% if 'web' in enabled_blocks %}{{ block_folders['web'] }}{% endif %}/{vitest.config.ts,playwright.config.ts,package.json}.jinja`
  - `template/{% if 'node' in enabled_blocks %}pnpm-workspace.yaml{% endif %}.jinja`
  - `template/.config/mise/tasks/core/{lint,_lib.sh,{% if 'python' in enabled_blocks or 'rust' in enabled_blocks %}coverage-baseline{% endif %}}.jinja`
  - `template/.config/mise/tasks/{example,test-examples,examples/gen,examples/_examples.py}.jinja`
  - `template/.config/mise/tasks/{% if 'docs' in enabled_blocks %}docs{% endif %}/gen.jinja`
  - `template/examples/{README.md,CONTRIBUTING.md,manifest.toml}.jinja` and `examples/{manifest.toml,{general,python}/cli.md}`
  - `template/.agents/skills/{write-tests,add-example}/SKILL.md.jinja`
  - `template/.github/workflows/{ci,pr,pr-hygiene,pr-report,main,nightly,weekly}.yml.jinja`
- **Block Definitions, Tasks & CI (`blocks/`):**
  - `blocks/core/{mise.toml,ci/build.yml}.jinja`
  - `blocks/python/{mise.toml,ci/functional.yml,ci/build.yml,ci/e2e.yml}.jinja`
  - `blocks/rust/{mise.toml,tools.toml,ci/functional.yml}.jinja`
  - `blocks/oci/{mise.toml,tools.toml}.jinja`
  - `blocks/{api,db,web,wasm,cli,python-ext,contract,notebooks,desktop}/{mise.toml,ci/*.yml}.jinja`

### Discrepancies Found in the PRD's Task Row (`T29`) & Live `2026-11-29` `T01`–`T28` Changes

Inspection of the live codebase (`2026-11-24`, re-verified `2026-11-29` post-`T01`–`T28`) revealed three nuances in the pre-research `T29` row (`plans/docs-deep-dives-prd.md:189`) plus major CI/CD simplifications landed by `T09`–`T15`:

1. **"Orthogonal tier × pathway taxonomy":** Tier folders (`unit/`, `integration/`, `e2e/`) exist, and Python tests enforce pathway markers (`smoke`, `sanity`, `regression`) via `TestPythonBlock.test_tiers_carry_their_markers` (`tests/integration/test_render_structure.py:709-723`). However, CI **does not yet filter by pathway or cadence** (`blocks/python/ci/functional.yml.jinja:40-42,58` runs all unit and integration tests on every event), `on_*` cadence override tags do not exist yet, and non-Python blocks (`rust`, `web`, `contract`) have no pathway/cadence filtering (`blocks/*/mise.toml.jinja`).
2. **"branch coverage + `diff-cover` ratchet" *(updated by `T10`/`T11`/`T15`)*:** PR workflows were simplified to zero-SaaS `bullfrog` (`v0.11.1`) and `ubuntu-slim` metadata jobs, `coverage_skip` and `pr-report` `pr-coverage` were removed, PR `python-test` (`blocks/python/ci/functional.yml.jinja:38-57`) runs advisory unit `diff-cover` directly into `$GITHUB_STEP_SUMMARY`, `main.yml` runs with `coverage: false` (no `coverage-baseline` job), and **all full-suite coverage + bidirectional `0.5`-pt `core:coverage-baseline --write` Bots App PR tracking now live exclusively in `nightly.yml` (`coverage: true`)** (guarded by `tests/integration/test_github_files.py::_assert_cov_nightly_only` and `tests/unit/test_coverage_baseline.py`), with `docs-build` rendering `.reports/coverage/*.json` into `docs/project/reports/`. Meanwhile, `rust:cov` lacks PR `diff-cover`, and `web`, `api`, `python-ext`, and `contract` still emit no coverage.
3. **"macOS bash 3.2 testing":** Live `macos-latest` testing of rendered tasks runs only for `flavour: python` in `.github/workflows/generator.yml:43-44`; polyglot shell tasks (`rust`, `web`, `oci`, `desktop`) are checked for Bash 3.2 compatibility only by the static regex in `TestShellPortability` (`tests/integration/test_render_structure.py:1732`).

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup (`2026-11-29` Live) | Gap / Deviation | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Test tiers, pathways & cadence** | Orthogonal Tier × Pathway intent with deterministic cadence routing (`PR`, `main`, `nightly`, `weekly`) and explicit schedule overrides (`OSPS-QA-06`, SWE at Google Ch. 11). | Tiers by folder (`unit`, `integration`, `e2e`, plus generator `renders`, `matrix`) and Python intent markers (`smoke`, `sanity`, `regression`); CI runs all unit/int on PR without cadence filtering (`examples` only on `full`), while `tests/README.md.jinja:24-28` and `write-tests/SKILL.md.jinja:26-30` claim PR/main/nightly filtering. No `on_*` tags exist. | **Major (`G3` / `D1.1a`–`D1.1c`):** Docs/skills contradict CI, pathway terms need crisp definitions, and CI lacks Tier × Cadence + `on_*` override support. | Implementing a single `cadence` input + `TEST_CADENCE` env var + `on_pr`/`on_main`/`on_nightly`/`on_weekly` overrides across blocks achieves fast PRs and explicit promotions cleanly. |
| **Parallel worker grouping (`pytest-xdist`)** | Keep `pytest` + `pytest-xdist` versions mutually compatible so `--dist loadgroup` groups session-expensive renders cleanly. | Root `pyproject.toml:84` (`>=9.0.3,<10`) resolved `pytest 9.2.0` alongside `pytest-xdist 3.8.0`; `template/.../pyproject.toml.jinja:28` pins `>=9.2,<10`. `.config/mise/conf.d/generator.toml` and `tests/renders/conftest.py` use `--dist loadgroup`, which `pytest 9.2.0` silently breaks (`xdist#1388`). | **Major (`G1` / `D2.1` — *Locked A*):** Silent grouping failure causes duplicate example setups and worker contention. | Capping `pytest>=9.0.3,<9.2` until `xdist` releases `#1388` restores `loadgroup` immediately with zero test refactoring. |
| **`pytest` TOML config** | Use native `[tool.pytest]` TOML table (`pytest >= 9.0`) for strict type validation (`customize.html`). | `pyproject.toml:304` and `template/.../pyproject.toml.jinja:290` use legacy `[tool.pytest.ini_options]`. | **Minor (`G7` / `D3.3` — *Locked A*):** Legacy INI-mode section despite requiring `pytest >= 9.0`. | Clean table rename (`[tool.pytest]`) with typed values (`addopts` list) and `minversion = "9.0"`. |
| **Coverage & nightly baseline ratchet** | Zero-SaaS PR diff visibility + self-hosted nightly full coverage with bidirectional drift tolerance across active code targets. | `T10`/`T11`/`T15` moved full `python-cov`/`rust-cov` and bidirectional `0.5`-pt `core:coverage-baseline --write` Bots PR exclusively to `nightly.yml` (`coverage: true`), leaving PRs with fast advisory `diff-cover` on `python-test` (`$GITHUB_STEP_SUMMARY`). | **Superseded (`Old G2` -> `D2.3`):** Deadlock is gone. **Open (`G6` -> `D1.2`, `D1.3`, `D3.1`):** Rust, `web`, `contract`, `api`, and `python-ext` lack PR advisory `diff-cover` and/or nightly coverage baselines. | Keeping `T10`/`T11`/`T15`'s nightly-only design while adding PR advisory `diff-cover` + nightly baselines across Python workspace, Rust, Web, and Contract completes polyglot parity. |
| **Flaky test governance** | No silent blanket retries; retry only explicitly annotated/scoped tests and surface every flake in summaries (`nextest` overrides, Google Testing Blog). | `write-tests/SKILL.md.jinja:36` forbids retry loops; Python uses opt-in `@pytest.mark.flaky` + JUnit `<rerun>` summary (`includes/ci.jinja:221-231`). **Contradiction:** `nextest.toml.jinja:18` sets blanket `retries = 2` on `[profile.ci]`; `playwright.config.ts.jinja:27` sets `retries: 1` without documenting the E2E exception. | **Major (`G5` / `D2.2` — *Locked A*):** Policy and implementation contradict across languages. | Setting `nextest` `[profile.ci] retries = 0` + commented `[[profile.ci.overrides]]` and documenting Playwright E2E `retries: 1` aligns all stacks. |
| **Matrix & snapshot testing** | Constraint-aware covering arrays (`NIST SP 800-142`) + golden tree snapshots (`snapshots.py`). | Custom greedy solver (`matrix.py`) covers all `36` pairwise combinations across `23,256` legal rows + `80` `full` cases; `snapshots.py` compares 4 showcase trees with normalized `_commit`/`_src_path`. | **Minor (`G8b` / `D4.1`, `G9` / `D4.2` — *Locked A*):** Opt-ins stay in `test_render_verbs.py`; `snapshots.py:12-13` falsely claims `_commit` is in headers; root `pyproject.toml:86` pins `pytest-mock>=3.15.1`. | Keeping `matrix.py` lean bounds CI runtime; fixing `snapshots.py` + `pytest-mock>=3.17` removes drift. |
| **Examples & CLI transcripts** | Self-verifying examples with timeouts, exit-code checks, and block-accurate docs. | `examples/manifest.toml` + `_examples.py.jinja` + `Sybil 10.2.0`. **Bugs:** `check_transcript` (`_examples.py.jinja:322-350`) has no `timeout` and ignores `result.returncode`; line `374` requires `uv` for `cli`; `add-example/SKILL.md.jinja:38-41` hides `cli` when `python` is off. | **Minor (`G4` / `D3.2` — *Locked A*):** Transcript commands can hang or silently ignore failures, and `rust-first` repos lack `cli` surface support. | Enforcing `timeout` + `returncode != 0`, switching `cli` to `"sh"`, and unguarding `add-example` fixes all blocks. |
| **macOS Bash 3.2 portability** | Static guards + live `/bin/bash 3.2` execution across shell tasks. | `generator.yml:43-44` runs `python` render on `macos-latest` with `/bin:/usr/bin` first; `TestShellPortability` (`test_render_structure.py:1732`) uses `BASH4_ONLY`. | **Minor (`G8a` / `D3.4` — *Locked A*):** `BASH4_ONLY` misses `declare -[glun]`, `${arr[-1]}`, `${var@}`, `wait -n`, `shopt -s globstar`, `EPOCHSECONDS`. | Expanding `BASH4_ONLY` gives zero-CI-cost static protection across polyglot scripts. |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

In the ideal state, `markurtz/template` and every repository rendered from it expose one clean, zero-SaaS, newcomer-understandable testing architecture: tests classify cleanly by **Tier** (`unit/`, `integration/`, `e2e/`), **Pathway** (`smoke`, `sanity`, `regression`), and **Cadence** (`pr`, `main`, `nightly`, `weekly`, overridable via `on_*` tags); PRs run fast diff-focused checks and advisory `diff-cover` across active languages while `nightly.yml` runs full cross-OS matrices, full coverage, and bidirectional `0.5`-pt `.coverage-baseline.json` Bots PRs; flaky retries are strictly opt-in or E2E-scoped; combinatorial template matrices and golden snapshots guard cross-block regressions; and runnable examples verify every surface—including hardened `cli.md` transcripts and macOS Bash 3.2 scripts.

- **Orthogonal Tier × Pathway × Cadence routing with `on_*` overrides:** Separate isolation boundary (`unit`/`integration`/`e2e`, [SWE Ch. 11](https://abseil.io/resources/swe-book/html/ch11.html), [OSPS-QA-06](https://baseline.openssf.org/versions/2025-10-10)) from intent (`smoke`/`sanity`/`regression`), drive CI cadence via one `cadence` input + `TEST_CADENCE` env var, and support cumulative `on_pr`/`on_main`/`on_nightly`/`on_weekly` overrides (`D1.1a`–`D1.1c`).
- **Zero-SaaS PR diff + nightly full coverage & bidirectional baseline:** Preserve `T10`/`T11`/`T15`'s clean nightly-only baseline design ([Codecov 2021](https://about.codecov.io/security-update/), [Code Coverage at Google](https://research.google/pubs/code-coverage-at-google/)) and extend PR advisory `diff-cover` + nightly baselines across Python workspace (`python`+`api`+`python-ext`), `rust`, `web`, and `contract` (`D2.3`, `D1.2`, `D1.3`, `D3.1`).
- **Compatible parallel grouping & native TOML config:** Pair `pytest 9.0+` typed `[tool.pytest]` ([pytest Docs](https://docs.pytest.org/en/stable/reference/customize.html)) with `pytest>=9.0.3,<9.2` until [`xdist#1388`](https://github.com/pytest-dev/pytest-xdist/pull/1388) lands (`D2.1`, `D3.3`).
- **Opt-in / scoped flaky-test governance across every language:** Set `nextest` `[profile.ci] retries = 0` + commented `[[profile.ci.overrides]]` matching Python and [`nextest` Retries](https://nexte.st/docs/features/retries/), while documenting Playwright E2E's `retries: 1` exception ([Google Flaky Tests 2017](https://testing.googleblog.com/2017/04/where-do-our-flaky-tests-come-from.html), `D2.2`).
- **Constraint-aware pairwise matrix, hardened CLI examples & Bash 3.2 parity:** Preserve 12-factor `matrix.py` ([NIST SP 800-142](https://csrc.nist.gov/pubs/sp/800/142/final)), fix `snapshots.py` docstring, enforce `timeout` + `returncode` + `sh` on `cli.md`, keep `Sybil`, and expand `TestShellPortability.BASH4_ONLY` ([`shellcheck#2850`](https://github.com/koalaman/shellcheck/issues/2850), `D3.2`, `D3.4`, `D4.1`, `D4.2`).
- **Newcomer-first concept essay & `T01`–`T28` cross-doc alignment:** Center `docs/concepts/tooling/testing-strategy-and-examples.md` on general principles, clear rationale, and external/internal adoption rather than Stage B gap history, while keeping `T07`, `T10`, `T11`, and `T15` docs synchronized (`D5.1`).

#### 2. Directory & File Structure: Current vs. Ideal

Conditional paths render according to `size`, `primary`, `blocks`, and opt-in flags (`python`, `rust`, `web`, `node`, `oci`, `api`, `db`, `contract`, `fuzzing`); `markurtz/template` itself is a `python`-size self-hosted render plus generator-only tooling.

```text
Current Repo Setup (Generator + Template/Blocks — Live 2026-11-29 Post T01-T28)
├── pyproject.toml                       # [D2.1, D3.3, D4.2] >=9.0.3,<10; ini_options; mock>=3.15.1; no on_*
├── tests/README.md                      # [D1.1] out-of-date vs. live CI
├── src/template_tools/{matrix,snapshots}.py  # [D4.1 keep] 36/80; [D4.2] stale docstring
├── tests/
│   ├── integration/test_render_structure.py  # [D3.4] narrow BASH4_ONLY at L1732
│   └── integration/test_examples_structure.py # [D3.2] missing cli.md timeout/exit test
├── .config/mise/conf.d/generator.toml   # [keep] test-renders --dist loadgroup, test-matrix
├── .github/workflows/generator.yml      # [keep - D3.4] macOS python runner
├── template/
│   ├── {% if 'python' %}pyproject.toml{% endif %}.jinja  # [D1.1b, D2.1, D3.3] >=9.2; ini_options; cov=pkg only
│   ├── {% if 'python' %}tests{% endif %}/README.md.jinja  # [D1.1] old PR=smoke / main=sanity claims
│   ├── {% if 'python' %}conftest.py{% endif %}.jinja      # [keep - S4] Sybil Markdown test collector
│   ├── .config/{% if 'rust' %}nextest.toml{% endif %}.jinja  # [D2.2] blanket retries = 2
│   ├── {% if 'node' %}pnpm-workspace.yaml{% endif %}.jinja   # [D1.3] lacks @vitest/coverage-v8
│   ├── {web,client}/vitest.config.ts.jinja                # [D1.2, D1.3] lacks V8 lcov/json coverage
│   ├── .config/mise/tasks/core/coverage-baseline*.jinja   # [keep - T10/T11] bidirectional >= 0.5pt ratchet
│   ├── .config/mise/tasks/examples/_examples.py.jinja     # [D3.2] no timeout/rc; cli=uv
│   ├── .github/workflows/{ci,pr,main,nightly,weekly}.yml.jinja # [D1.1c, D1.3] no cadence; py+rust cov only
│   └── .agents/skills/{write-tests,add-example}/SKILL.md.jinja # [D1.1, D2.2, D3.2]
└── blocks/
    ├── python/{mise.toml,ci/functional.yml}.jinja # [D1.1c, D1.3] runs all unit+int; cov omits api/ext
    ├── rust/{mise.toml,tools.toml,ci/functional.yml}.jinja # [D1.1c, D1.2] no TEST_CADENCE; no PR diff-cover
    └── {web,contract,api,python-ext}/{mise.toml,ci/*.yml}.jinja # [D1.1c, D1.2, D1.3] no cadence or coverage
```

```text
Ideal Target Setup (Generator + Template/Blocks — Aligned v2)
├── pyproject.toml                       # [D2.1, D3.3, D4.2] >=9.0.3,<9.2; [tool.pytest]; on_* markers; mock>=3.17
├── tests/README.md                      # [D1.1] Tier x Pathway x Cadence + on_* overrides
├── src/template_tools/{matrix,snapshots}.py  # [D4.1 keep] 36/80; [D4.2] accurate docstring
├── tests/
│   ├── integration/test_render_structure.py  # [D3.4] expanded BASH4_ONLY; [D1.1] marker checks
│   ├── integration/test_examples_structure.py # [D3.2] cli.md timeout, exit code & non-uv tests
│   └── snapshots/{general,minimal,python,polyglot}/  # [refreshed via snapshots after Stage C]
├── .config/mise/conf.d/generator.toml   # [keep - D2.1] loadgroup restored via pytest <9.2
├── .github/workflows/generator.yml      # [keep - D3.4] macOS python runner + static guards
├── template/
│   ├── {% if 'python' %}pyproject.toml{% endif %}.jinja  # [D1.1b, D1.3, D2.1, D3.3] <9.2; [tool.pytest]; on_*; cov
│   ├── {% if 'python' %}tests{% endif %}/README.md.jinja  # [D1.1] Tier x Pathway x Cadence guide
│   ├── {% if 'python' %}conftest.py{% endif %}.jinja      # [keep - S4] Sybil Markdown collector
│   ├── .config/{% if 'rust' %}nextest.toml{% endif %}.jinja  # [D2.2] retries = 0 + commented overrides
│   ├── {% if 'node' %}pnpm-workspace.yaml{% endif %}.jinja   # [D1.3] @vitest/coverage-v8: 5.1.0
│   ├── {web,client}/{vitest,playwright}.config.ts.jinja   # [D1.1c, D1.2, D1.3, D2.2] lcov/json cov + PW retry doc
│   ├── .config/mise/tasks/core/coverage-baseline*.jinja   # [keep - T10/T11/T15] nightly bidirectional 0.5pt ratchet
│   ├── .config/mise/tasks/examples/_examples.py.jinja     # [D3.2] timeout + returncode + cli=sh
│   ├── .github/workflows/{ci,pr,main,nightly,weekly}.yml.jinja # [D1.1c, D1.3, D2.3] cadence + 4 cov keys + weekly-tests
│   └── .agents/skills/{write-tests,add-example}/SKILL.md.jinja # [D1.1, D2.2, D3.2] synced skills
└── blocks/
    ├── python/{mise.toml,ci/functional.yml}.jinja # [D1.1c, D1.2, D1.3] TEST_CADENCE + full workspace cov
    ├── rust/{tools,mise,ci/functional}.jinja      # [D1.1c, D1.2, D3.1] TEST_CADENCE + optional PR diff-cover
    └── {web,contract,api,python-ext}/{mise.toml,ci/*.yml}.jinja # [D1.1c, D1.2, D1.3, D3.1] TEST_CADENCE + cov
```

#### 3. Architecture & Execution Flows: Current vs. Ideal

##### Flow 1 — Cadence Routing, Flaky Governance & Zero-SaaS Coverage (`pr.yml` / `main.yml` / `nightly.yml` / `weekly.yml`)

Live (As-Is `2026-11-29` Post-`T10`/`T11`/`T15`):

```mermaid
flowchart LR
    PR["pr.yml to ci.yml"] --> AllRun["D1.1 runs all unit and int on PR"]
    PR --> PyDiff["python-test diff-cover step summary"]
    Main["main.yml full true cov false"] --> Stage2["Stage 2 runs"]
    Night["nightly.yml full matrix cov true"] --> NightCov["python-cov and rust-cov only"]
    NightCov --> BaseBot["coverage-baseline bidirectional Bots PR"]
    BaseBot --> Reports["docs-build embeds .reports coverage"]
    AllRun --> RustFlake["D2.2 nextest retries 2 conflicts with skill"]
    NightCov --> NoWebCov["D1.2 D1.3 rust web contract lack PR diff or cov"]
```

Ideal (Target Aligned v2):

```mermaid
flowchart LR
    PR["pr.yml cadence pr or ci:full nightly"] --> Cadence["ci.yml TEST_CADENCE plus on_* tags D1.1"]
    Main["main.yml cadence main cov false"] --> Cadence
    Night["nightly.yml cadence nightly cov true"] --> Cadence
    Week["weekly.yml weekly-tests on_weekly"] --> Cadence
    Cadence --> FlakeOk["D2.2 nextest retries 0 plus E2E doc"]
    Cadence --> PRDiff["D1.2 PR advisory diff-cover Py Rust Web Client"]
    Night --> PolyCov["D1.3 nightly cov Py+api+ext Rust Web Client"]
    PolyCov --> BaseBot["D2.3 T10 T11 T15 bidirectional Bots PR"]
    PRDiff --> Summary["GITHUB_STEP_SUMMARY zero SaaS"]
    BaseBot --> Reports["docs project reports auto table"]
```

##### Flow 2 — Generator Matrix, Snapshots, Bash 3.2 & Examples Verification

Current (As-Is `2026-11-29`):

```mermaid
flowchart LR
    Sources["template and blocks"] --> GenData["matrix.py and snapshots.py stale doc G9"]
    GenData --> IntSuite["mise run test-int"]
    IntSuite --> BashGap["G8a BASH4_ONLY misses declare or array forms"]
    Sources --> Renders["mise run test-renders"]
    Renders --> XdistBug["G1 pytest 9.2 breaks dist loadgroup"]
    Sources --> Examples["mise run test-examples"]
    Examples --> CliBug["G4 cli.md skips timeout exit check and requires uv"]
```

Ideal (Target):

```mermaid
flowchart LR
    Sources["template and blocks"] --> GenData["matrix.py and snapshots.py accurate doc G9"]
    GenData --> IntSuite["mise run test-int"]
    IntSuite --> BashGuard["G8a expanded BASH4_ONLY plus macOS python CI"]
    Sources --> Renders["mise run test-renders"]
    Renders --> XdistOk["G1 pytest lt 9.2 restores dist loadgroup"]
    Sources --> Examples["mise run test-examples"]
    Examples --> CliSafe["G4 cli.md enforces timeout exit code and sh"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Ideal Action | Gap / Decision ID |
| :--- | :--- | :--- | :--- | :--- |
| **`template/.github/workflows/{ci,pr,main,nightly,weekly}.yml.jinja`** | `Template-managed` -> `.github/workflows/` | Flow 1: `cadence` dispatch, nightly `coverage: true`, `coverage-baseline`, weekly tests | Add `cadence` input, `ci:full` -> `nightly`, nightly `web`/`contract` baseline keys, concise `weekly-tests` job | `G3`, `G6`, `D1.1c`, `D1.3`, `D2.3` *(Protected)* |
| **`blocks/{python,rust,web,contract}/ci/{functional,e2e}.yml.jinja`** | `Block-fragment` -> `.github/workflows/ci.yml` | Flow 1: `TEST_CADENCE` env var, PR advisory `diff-cover`, nightly `:cov` | Pass `TEST_CADENCE`, run advisory PR `diff-cover` on Linux PR leg, add nightly `web-cov`/`contract-cov` | `G3`, `G6`, `D1.1c`, `D1.2`, `D1.3` *(Protected)* |
| **`blocks/{python,rust,web,contract,api,python-ext}/mise.toml.jinja`** | `Block-fragment` -> `.config/mise/config.toml` | Flow 1: `*:test-unit`, `*:test-int`, `*:test-e2e`, `*:cov` | Honor `TEST_CADENCE` cleanly; fold `api`/`python-ext` into `python:cov`; add `web:cov`, `contract:cov`, `rust` `diff-cover` | `G3`, `G6`, `D1.1c`, `D1.2`, `D1.3`, `D3.1` |
| **`template/.../pnpm-workspace.yaml.jinja` & `{web,client}/{package,vitest,playwright}.jinja`** | `Template-managed` (node/web/contract) | Flow 1: Vitest V8 coverage (`json-summary` + `lcov`) & Playwright `--grep` | Add `@vitest/coverage-v8: 5.1.0`; emit `coverage/{web,contract}.json` + LCOV; document E2E `retries: 1` | `G5`, `G6`, `D1.1c`, `D1.2`, `D1.3`, `D2.2` |
| **`blocks/*/tools.toml.jinja`** | `Block-fragment` -> `.config/mise/conf.d/` | Flow 1: pinned CLI tooling for PR `diff-cover` | Conditionally pin `pipx:diff-cover` when `rust`/`web`/`contract` enabled without `python` | `G6`, `D3.1` |
| **`pyproject.toml` & `template/.../pyproject.toml.jinja`** | `Project-owned` / `Template-managed` | Flow 1 & 2: `pytest`, `xdist`, `coverage`, `ruff` `PT`, markers | Cap `pytest>=9.0.3,<9.2`; migrate `[tool.pytest]`; register `on_*` markers; `pytest-mock>=3.17`; workspace cov source | `G1`, `G3`, `G6`, `G7`, `G9` / **D1.1b, D1.3, D2.1, D3.3, D4.2** |
| **`template/.config/{% if 'rust' %}nextest.toml{% endif %}.jinja`** | `Template-managed` -> `.config/nextest.toml` | Flow 1: `[profile.ci]` JUnit XML -> `ci.flaky_summary` | Set `retries = 0` + commented `[[profile.ci.overrides]]` | `G5` / **D2.2** *(Locked A)* |
| **`template/.agents/skills/{write-tests,add-example}/SKILL.md.jinja` & `tests/README.md(.jinja)`** | `Template-managed` / `Project-owned` | Flow 1 & 2: contributor & AI test/example authoring rules | Document Tier × Pathway × Cadence, `on_*` overrides, Playwright E2E exception, and non-Python `cli` surface | `G3`, `G4`, `G5` / **D1.1, D2.2, D3.2** *(Protected review)* |
| **`template/.config/mise/tasks/examples/_examples.py.jinja`** | `Template-managed` -> `.config/mise/tasks/examples/_examples.py` | Flow 2: `example`, `test-examples`, `examples:gen` | Enforce `timeout` and non-zero `returncode` in `check_transcript`; use `"sh"` for `cli` | `G4` / **D3.2** *(Locked A · Protected)* |
| **`template/.config/mise/tasks/core/coverage-baseline*.jinja` & `docs/gen.jinja`** | `Template-managed` | Flow 1: nightly `0.5`-pt bidirectional baseline + `docs/project/reports/` | Keep `T10`/`T11`/`T15` implementation; auto-reads `python`/`rust`/`web`/`contract` keys | `S1`, `D1.3`, `D2.3` |
| **`src/template_tools/{matrix,snapshots}.py` & `tests/{integration,renders}/`** | `Generator-only` | Flow 2: `pairwise_cases` (`36`), `full_cases` (`80`), `TestShellPortability`, `TestExamples` | Fix `snapshots.py` docstring; keep `matrix.py`; expand `BASH4_ONLY`; add cadence & `cli.md` tests | `G1`, `G4`, `G8`, `G9` / **D3.2, D3.4, D4.1, D4.2** |
| **`tests/snapshots/{general,minimal,python,polyglot}/`** | `Derived` (`mise run snapshots`, `skip-checks` in `.gitattributes`) | Flow 2: golden trees checked by `TestSnapshots.test_matches_snapshot` | Refresh after approved Stage C edits | `G1`–`G7` / **S3** |
| **`docs/concepts/{tooling,workflows}/*.md`** | `Stage D Doc & Cross-Task Sync` | Newcomer onboarding & consistency across `T07`, `T10`, `T11`, `T15`, `T29` | Write newcomer-first `testing-strategy-and-examples.md`; surgically sync `T07`/`T10`/`T11`/`T15` overlapping tables | **D5.1** |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Locked Round 1 Quick Wins & Fixes (`D2.1`, `D2.2`, `D3.2`, `D3.3`, `D3.4`, `D4.1`, `D4.2` = `A`):** Already decided in Round 1—ready to execute once the 8 Round 2 alignment/confirmation cards settle.
- **Structural / Template Changes (Stage C):** Apply Tier × Pathway × Cadence (`D1.1a`–`D1.1c`) and polyglot coverage/diff-cover (`D1.2`, `D1.3`, `D3.1`) plus Locked Round 1 fixes in `template/` and `blocks/`, then propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`. Protected paths requiring explicit sign-off: `.github/workflows/{ci,pr,main,nightly,weekly}.yml` (`[protected] paths`), `.agents/skills/{write-tests,add-example}/SKILL.md` (`[protected] review`), and `.config/mise/tasks/examples/_examples.py` (guarded via `guard.py` / `[protected] paths`).
- **Backwards Compatibility & Migrations:** No `_migrations` script or `_skip_if_exists` overwrite is required; downstream repositories receive updated workflows, tasks, Vite/Vitest configs, and skills on `copier update`, with clean 3-way merges on `pyproject.toml` and `pnpm-workspace.yaml`.
- **Cross-Task Alignment (`T01`–`T28`):**
  - `T01` & `T07`: relocated task tree `.config/mise/tasks/`, `mise.toml` -> `.config/mise/config.toml`, unified test verbs (`T07` updated if `TEST_CADENCE` is added to standard verb docs).
  - `T10`, `T11` & `T15`: simplified zero-SaaS `bullfrog` / `ubuntu-slim` workflows, removed `coverage:skip` / `pr-coverage` / `main.yml` `coverage-baseline`, added nightly-only `coverage: true` + bidirectional `0.5`-pt Bots PR + `docs/project/reports/` table. Surgical cross-doc updates in `T10`/`T11`/`T15` + `test_github_files.py` keep all docs aligned if `D1.1` + `D1.3` + `D5.1` are approved.
  - `T17`, `T27`, `T28`: hooks, `prek`, `guard.py`, and `.agents/skills/` framing respected; Playwright E2E and `axe`/Lighthouse parity aligned with `T25`/`T41`.
- **Intentional Retentions (`S1`–`S6`):** Zero-SaaS PR `diff-cover` + nightly `.coverage-baseline.json` (`S1`); custom greedy `matrix.py` (`S2`); committed `tests/snapshots/` (`S3`); `Sybil` (`S4`); manifest `examples/` (`S5`); and no default mutation testing (`S6`).

#### 6. Decision Mapping (v2 Package)

- **Interactive Decision Package (v2):** `.renders/decision-29-testing-strategy-and-examples.html` (gitignored) pre-loads the **7 Locked Round 1 picks** (`D2.1`, `D2.2`, `D3.2`, `D3.3`, `D3.4`, `D4.1`, `D4.2` = `A`) and highlights **8 Round 2 Confirmation Points** (`D1.1a`, `D1.1b`, `D1.1c`, `D2.3`, `D1.2`, `D1.3`, `D3.1`, `D5.1`).

---

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, `T07`/`T10`/`T11`/`T15` docs, or write `docs/concepts/tooling/testing-strategy-and-examples.md` until the Round 2 confirmation items below are signed off.

### Disposition per Gap & Decision Card

| Gap / Card | Flow(s) & Target Files | Proposed Path Forward | Disposition / Status | Rationale |
| :--- | :--- | :--- | :--- | :--- |
| **`G1` (`D2.1`)** | **Flow 1 & 2:** `pyproject.toml:84`, `template/.../pyproject.toml.jinja:28` | Cap `pytest>=9.0.3,<9.2` citing `pytest-xdist#1388` | **Locked Round 1 (`A`)** | Restores `--dist loadgroup` in `test-renders`. |
| **`G2` (`D2.3`)** | **Flow 1:** `ci.yml.jinja`, `nightly.yml.jinja`, `blocks/{python,rust}/ci/functional.yml.jinja` | Keep `T10`/`T11`/`T15` nightly-only full coverage + bidirectional `0.5`-pt Bots PR | **Confirm (`A` Rec)** *(Superseded old `G2`)* | Matches `test_github_files.py::_assert_cov_nightly_only` and zero-SaaS CI goals. |
| **`G3` (`D1.1a`–`D1.1c`)** | **Flow 1:** `ci.yml`, `{pr,main,nightly,weekly}.yml`, `blocks/*/mise.toml`, `pyproject.toml`, skills, `tests/README.md` | Define `smoke`/`sanity`/`regression`; Progressive Tier × Cadence funnel (`A`); cumulative `on_pr`/`on_main`/`on_nightly`/`on_weekly` (`A`); `cadence` + `TEST_CADENCE` + 1 `weekly-tests` job (`A`) | **Needs Decision (`D1.1a`–`D1.1c`)** | Implements Round 1 write-in cleanly across Python/Rust/JS without SaaS or redundant jobs. |
| **`G4` (`D3.2`)** | **Flow 2:** `_examples.py.jinja`, `add-example/SKILL.md.jinja`, `test_examples_structure.py` | Enforce `timeout` + `returncode != 0`; `cli` uses `"sh"`; expose `cli` outside `python` guard | **Locked Round 1 (`A`)** | Fixes silent transcript hangs/failures and unlocks `rust-first` CLIs. |
| **`G5` (`D2.2`)** | **Flow 1:** `nextest.toml.jinja:18`, `write-tests/SKILL.md.jinja`, `playwright.config.ts.jinja` | Set `nextest` `retries = 0` + commented `[[profile.ci.overrides]]`; doc Playwright `retries: 1` E2E exception | **Locked Round 1 (`A`)** | Eliminates policy contradiction across Rust, Python, and Web. |
| **`G6` (`D1.2`, `D1.3`, `D3.1`)** | **Flow 1:** `blocks/{python,rust,web,contract,api,python-ext}`, `pnpm-workspace.yaml.jinja`, `tools.toml.jinja` | Advisory PR `diff-cover` on Linux PR leg for Python(+`api`/`ext`), Rust, Web, Client (`D1.2=A`); nightly coverage for all 4 keys (`D1.3=A`); conditional `pipx:diff-cover` (`D3.1=A`) | **Confirm (`D1.2`, `D1.3`, `D3.1`)** | Aligns Round 1's `D1.2=W` and `D1.3=C` cleanly with `T10`/`T11`/`T15` nightly tracking and non-Python repos. |
| **`G7` (`D3.3`)** | **Flow 1 & 2:** `pyproject.toml`, `template/.../pyproject.toml.jinja` | Migrate `[tool.pytest.ini_options]` -> native `[tool.pytest]` | **Locked Round 1 (`A`)** | Uses strict TOML types supported in `pytest 9.0+`. |
| **`G8a` (`D3.4`)** | **Flow 2:** `tests/integration/test_render_structure.py:1732`, `generator.yml` | Expand `BASH4_ONLY` regex; keep macOS `python` CI | **Locked Round 1 (`A`)** | Closes Bash 3.2 static blind spots at zero CI cost. |
| **`G8b`/`G9` (`D4.1`, `D4.2`)** | **Flow 2:** `matrix.py`, `snapshots.py:12-13`, `pyproject.toml:86` | Keep 12-factor `matrix.py`; fix `snapshots.py` docstring; align `pytest-mock>=3.17,<4` | **Locked Round 1 (`A`)** | Cleans internal docs and pin skew with zero matrix bloat. |
| **Concept Doc & Sync (`D5.1`)** | **Stage D:** `docs/concepts/tooling/testing-strategy-and-examples.md` + `T07`/`T10`/`T11`/`T15` docs | Author newcomer-first general essay (no gap-history over-indexing) + surgically sync `T07`/`T10`/`T11`/`T15` & `test_github_files.py` | **Confirm (`D5.1`)** | Matches maintainer direction for clarity and full `T01`–`T29` coherence. |

### Planned Stage C System Changes *(Pending Round 2 Confirmation)*

> [!WARNING]
> Items modifying `.github/workflows/**`, `.agents/skills/**`, or `.config/mise/tasks/**` (via `mise run self`) touch `[protected]` paths in `.config/agents.toml` and require maintainer approval.

- [ ] **Locked Round 1 (`D2.1`, `D2.2`, `D3.2`, `D3.3`, `D3.4`, `D4.1`, `D4.2`):** Cap `pytest>=9.0.3,<9.2`, align `pytest-mock>=3.17,<4`, migrate to `[tool.pytest]`, set `nextest.toml.jinja` `retries = 0` + overrides comment + doc Playwright E2E exception, harden `check_transcript()` + `cli` `"sh"` + unguard `add-example`, expand `BASH4_ONLY`, and fix `snapshots.py` docstring. **[PROTECTED: `.agents/skills/{write-tests,add-example}/SKILL.md`, `.config/mise/tasks/examples/_examples.py`]**
- [ ] **Round 2 Confirmation (`D1.1a`–`D1.1c`):** Define `smoke`/`sanity`/`regression`, register `on_pr`/`on_main`/`on_nightly`/`on_weekly` markers, add `cadence` input to `ci.yml.jinja` (`ci:full` -> `nightly` in `pr.yml.jinja`), wire `TEST_CADENCE` across Python/Rust/Web/Client `mise` tasks, and add concise `weekly-tests` job to `weekly.yml.jinja`. **[PROTECTED: `.github/workflows/{ci,pr,main,nightly,weekly}.yml`]**
- [ ] **Round 2 Confirmation (`D2.3`, `D1.2`, `D1.3`, `D3.1`):** Retain `T10`/`T11`/`T15` nightly-only baseline, roll out PR advisory `diff-cover` across Python(+`api`/`ext`), Rust, Web, and Contract, add `@vitest/coverage-v8: 5.1.0` + nightly `web:cov` / `contract:cov`, and conditionally pin `pipx:diff-cover` for non-Python renders. **[PROTECTED: `.github/workflows/{ci,nightly}.yml`]**
- [ ] **Propagate & Verify:** Run `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`, then verify `mise run check`, `mise run self --check`, `mise run test-int`, and `D5.1` doc sync (`docs:links`, `docs:prose`).

### Open Questions / Confirmation Points for Maintainer Review (8 Items in HTML v2)

- **D1.1a (Cadence Matrix):** Progressive Tier × Pathway funnel (**Recommended**: PR=`unit`/`int` `smoke+sanity`, `e2e` `smoke`; `main`=full `unit`/`int`, `e2e` `smoke+sanity` + `examples`; `nightly`=all; `weekly`=`on_weekly`), vs. strict 1:1 pathway funnel (PR=`smoke` only), vs. SWE Ch. 11 small-always (`unit`=all on PR, `int`=`smoke`)?
- **D1.1b (`on_*` Override Tag Semantics):** Note Python requires underscore `@pytest.mark.on_pr` (`on-pr` is invalid syntax). Use cumulative minimum cadence (**Recommended**: `on_pr` -> PR+main+nightly, `on_main` -> main+nightly, `on_nightly`, `on_weekly` -> weekly-only), vs. strict exact cadence, vs. additive promotion only?
- **D1.1c (Cross-Language Cadence Wiring):** Single `cadence` input in `ci.yml` + `TEST_CADENCE` env var in `mise` across Python/Rust/Vitest/Playwright + 1 `weekly-tests` job in `weekly.yml` (**Recommended**), vs. Python-only marker filtering, vs. calling full `ci.yml` from `weekly.yml`?
- **D2.3 (`T10`/`T11`/`T15` Coverage Alignment):** Confirm retaining `T10`/`T11`/`T15`'s nightly-only full coverage + bidirectional `0.5`-pt Bots PR + PR advisory `diff-cover` (**Recommended** — supersedes old `G2`), vs. reverting to PR-time baseline gating + `coverage:skip`?
- **D1.2 (Polyglot PR `diff-cover` Scope):** Run advisory `diff-cover` on Linux PR leg across ALL covered targets including Rust (`cargo llvm-cov nextest --lcov` adds ~15–30% compile overhead on Linux PR leg only) (**Recommended**), vs. Python+Web+Client on PR and Rust `diff-cover` on nightly only?
- **D1.3 (Workspace & Frontend Coverage Boundaries):** Fold `api` and `python-ext` Python into unified `python:cov` + add dedicated `web:cov` and `contract:cov` (`@vitest/coverage-v8: 5.1.0`, excluding generated client) (**Recommended** — 4 keys total, 0 extra Python jobs), vs. separate `api:cov` / `python-ext:cov` jobs?
- **D3.1 (`diff-cover` in Non-Python Repos):** Conditionally pin `pipx:diff-cover` in `tools.toml` when `rust`/`web`/`contract` are enabled without `python` (**Recommended** — zero-SaaS `mise.lock` parity), vs. skipping `diff-cover` when Python/`uv` is absent?
- **D5.1 (Concept Doc & Cross-Doc Sync):** Rewrite `docs/concepts/tooling/testing-strategy-and-examples.md` in newcomer-first general style (free of gap-history bloat) **and** surgically sync overlapping tables in `T07`, `T10`, `T11`, `T15` docs + `test_github_files.py` (**Recommended**), vs. updating T29 doc only?

### Sign-Off Record

- **Decision Status:** `Approved (Round 1 + Round 2 Complete)`
- **Approved By:** Maintainer (`DECISIONS: T29` + interactive HTML v2 review)
- **Date:** `2026-11-29`
- **Notes:** Approved `D1.1a=A`, `D1.1b=W` (strict monotonic superset `PR ⊂ main ⊂ nightly ⊂ weekly` with `on_pr`/`on_main`/`on_nightly`/`on_weekly`), `D1.1c=A`, `D2.3=A`, `D1.2=A`, `D1.3=A`, `D3.1=A`, `D2.1=A`, `D2.2=A`, `D3.2=A`, `D3.3=A`, `D3.4=A`, `D4.1=A`, `D4.2=A`, and `D5.1=A` (`SETTLED_OVERRIDES: none`). `.renders/decision-29-testing-strategy-and-examples.html` stays gitignored under `.renders/`.

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied Directly:**
  - `pyproject.toml`, `uv.lock`, and `template/{% if 'python' in enabled_blocks %}pyproject.toml{% endif %}.jinja`: constrained `pytest>=9.0.3,<9.2` (citing `pytest-xdist#1388`), aligned root `pytest-mock>=3.17,<4`, migrated `[tool.pytest.ini_options]` to native `[tool.pytest]` (`minversion = "9.0"`), clarified `smoke`/`sanity`/`regression`, registered `on_pr`/`on_main`/`on_nightly`/`on_weekly`, and expanded `[tool.coverage.run]` to cover `api` and `python-ext` workspace packages.
  - `template/.config/{% if 'rust' in enabled_blocks %}nextest.toml{% endif %}.jinja`: set `[profile.ci]` `retries = 0` with commented `[[profile.ci.overrides]]` example.
  - `src/template_tools/snapshots.py`: updated `normalize` docstring (removed stale `_commit` header claim).
  - `template/.agents/skills/{add-example,write-tests}/SKILL.md.jinja`, `template/.../tests/README.md.jinja`, and `tests/README.md`: exposed `cli` surface outside Python guard; aligned pathway definitions, monotonic `on_*` cadence rules, zero-global-retry policy, Playwright E2E `retries: 1` exception, and polyglot coverage docs.
  - `blocks/core/tools.toml.jinja`, `blocks/{web,contract}/block.toml`, `template/.../pnpm-workspace.yaml.jinja`, `template/.../{web,contract}/package.json.jinja`, `template/.../{web,contract}/vitest.config.ts.jinja`, and `template/.../web/e2e/home.spec.ts.jinja`: conditional `"pypi:diff-cover" = "11.0.4"`, `"@vitest/coverage-v8": 5.1.0` + V8 reporters (`exclude: ["src/generated/**", "dist/**", "tests/**"]` in `contract`), `web`/`contract` `:cov` verbs and coverage ignores, and `@smoke`/`@sanity` Playwright tags.
  - `blocks/{python,api,python-ext,rust,web,contract}/mise.toml.jinja`: pure POSIX `sh` `TEST_CADENCE` routing (`pr`/`main`/`nightly`/`weekly`/`all`), pytest exit code `5` pass handling, unified Python workspace `python:cov`, optional `COVERAGE_BASE` `diff-cover` in `rust:cov`, and new `web:cov` / `contract:cov` tasks.
  - `template/.github/workflows/{ci,pr,main,nightly,weekly}.yml.jinja` and `blocks/{python,api,python-ext,rust,web,contract}/ci/*.yml.jinja`: wired `cadence` input (`ci:full` -> `nightly`, `merge_group` -> `main`), `TEST_CADENCE` env vars, Linux PR advisory `diff-cover` summaries (`fetch-depth: 2`), nightly `web-cov`/`contract-cov` jobs, and `weekly.yml` `tests` job (`TEST_CADENCE: weekly`).
  - `tests/integration/{test_render_structure,test_github_files}.py`: expanded `BASH4_ONLY`, verified `[tool.pytest]` / `pytest<9.2` / `nextest` `retries = 0`, added `contract` coverage ignore assertion, extended `_assert_cov_nightly_only`, and verified `cadence` + `weekly.yml` `tests` wiring.
  - Propagated root managed files and snapshots via `mise run self && mise run gen && mise run format && mise run snapshots`.
- **Protected `.config/mise/tasks/**` Patch Applied (`2026-11-29`):**
  - Maintainer ran `git apply .renders/t29-protected-patches.patch && mise run self && mise run snapshots`, applying:
    - `template/.config/mise/tasks/examples/_examples.py.jinja` (`timeout` and `returncode != 0` checks in `check_transcript()`, `cli` tool switched `"uv"` -> `"sh"`).
    - Renamed + updated `template/.config/mise/tasks/core/{% if enabled_blocks | select('in', ['python', 'rust', 'web', 'contract']) | list %}coverage-baseline{% endif %}.jinja`.
    - Coupled `template/.github/workflows/nightly.yml.jinja` `cov` expansion (`['python', 'rust']` -> `['python', 'rust', 'web', 'contract']`), `tests/integration/test_examples_structure.py` (`test_nonzero_exit_and_timeout_fail`, formatted `tests/integration/test_examples_structure.py`), and `tests/integration/test_github_files.py`.

### Stage D — Concept Doc Delivery

- **Doc Path:** [`docs/concepts/tooling/testing-strategy-and-examples.md`](../../docs/concepts/tooling/testing-strategy-and-examples.md) *(newcomer-first `technical` explainer authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md))*
- **Shared File Updates & Cross-Doc Sync:** `zensical.toml` (`nav`), `docs/concepts/index.md`, `docs/concepts/tooling/mise-and-standard-verbs.md` (`T07`), `docs/concepts/workflows/{ci-pipeline-and-pr-checks,post-merge-and-preview-workflows,scheduled-hygiene-and-security-workflows}.md` (`T10`/`T11`/`T15`), and [PRD](../docs-deep-dives-prd.md) (`T29` marked `Done`).
- **Verification Results (Post-Patch):**
  - [x] Zero `<!-- TEMPLATE:` markers, zero duplicate URLs, and portable Markdown + core `flowchart LR` Mermaid
  - [x] `mise run format --check && mise run check && mise run self --check` (`254` unit tests passed, `ty`, `ruff`, `core:lint`, `gen --check`, `self-hosted files are current`)
  - [x] `mise run docs:build && mise run docs:links && mise run docs:prose` (`No issues found`; `14430` links checked, `0` errors; `0` Vale errors across `84` files)
  - [x] `TEST_CADENCE=pr mise run python:test-unit` (`184 passed`) & `TEST_CADENCE=weekly mise run python:test-unit` (`254 passed`)
  - [x] `LINKS_OFFLINE=1 mise run test-int` (`15911 passed`, `0` assertion failures) & targeted `pairwise-30 or pairwise-35 or TestTranscripts` (`656 passed, 76 skipped`, including `TestTranscripts.test_nonzero_exit_and_timeout_fail`)

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
