---
title: "Testing Architecture, Coverage, Matrix and Examples"
description: "How markurtz/hello-agentic organizes orthogonal test tiers and intent pathways across cadences, measures polyglot coverage without external SaaS, governs flaky retries, and verifies runnable examples and template renders."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Testing Architecture, Coverage, Matrix and Examples

Every multi-language repository eventually hits the same friction: contributors hesitate to expand tests because one slow browser or container suite blocks every pull request, teams chase vanity total-coverage numbers with third-party uploaders that expose CI secrets, blanket test retries bury real nondeterminism, and code examples in documentation quietly rot. `markurtz/hello-agentic` answers these pressures with one unified testing architecture that separates what a test proves from how often it runs.

- **Orthogonal tiers paired with progressive cadences:** Folder-based execution tiers (`unit`, `integration`, `e2e`) align with standard `mise` verbs, while intent pathways (`smoke`, `sanity`, `regression`) and monotonic cadence overrides (`on_pr`, `on_main`, `on_nightly`, `on_weekly`) keep pull-request checks fast without skipping coverage over time.
- **Self-hosted polyglot coverage without SaaS tokens:** Pull requests post advisory changed-line `diff-cover` summaries directly into GitHub Actions job summaries, while nightly trunk builds collect full-suite coverage across Python, Rust, Web, and API client blocks and ratchet `.coverage-baseline.json` bidirectionally within a `0.5`-point tolerance.
- **Executable examples, documentation, and generator proofs:** Manifest-driven multi-surface `examples/`, `Sybil` doc checks, committed full-tree snapshots, and constraint-aware pairwise render matrices keep every generated template variant verifiable from end to end.

> [!NOTE]
> **Context and Scope**
>
> - **Audience:** Contributors, maintainers, and platform engineers onboarding onto `markurtz/hello-agentic` or adopting its testing, coverage, and example patterns in their own repositories.
> - **Core Configs and Workflows:** `pyproject.toml`, `.config/nextest.toml`, `vitest.config.ts`, `playwright.config.ts`, `blocks/*/mise.toml.jinja`, `examples/manifest.toml`, `src/hello_agentic/{matrix,snapshots}.py`, `.coverage-baseline.json`, and `.github/workflows/{ci,pr,main,nightly,weekly}.yml`.
> - **External Standards:** OpenSSF OSPS Baseline `OSPS-QA-06.01`–`06.03`, Google SWE Book Chapter 11, NIST SP 800-142, and [`pytest` 9 TOML configuration](https://docs.pytest.org/en/stable/reference/customize.html).

## Why Flat Test Suites Break Down

Putting every test into one directory with a single pass/fail gate works only while the codebase stays tiny and single-language. Across growing polyglot services, four structural failures emerge quickly:

- **Mixing test scope with execution cost slows merges:** [Software Engineering at Google](https://abseil.io/resources/swe-book/html/ch11.html) separates *scope* (what components a test exercises) from *size* (runtime, network, and isolation budget), while [the Practical Test Pyramid](https://martinfowler.com/articles/practical-test-pyramid.html) and [the Testing Trophy](https://kentcdodds.com/blog/the-testing-trophy-and-testing-classifications) show that library cores rely heavily on isolated unit tests whereas frontend applications gain higher confidence from DOM-integrated tests over mocked HTTP boundaries. Running full regression suites and headless browsers on every minor edit forces contributors into slow feedback loops.
- **Global coverage floors invite vanity metrics and security risk:** Empirical research in [Code Coverage at Google](https://research.google/pubs/code-coverage-at-google/) and [Google's coverage guidelines](https://testing.googleblog.com/2020/08/code-coverage-best-practices.html) demonstrates that rigid 100% project-wide floors encourage shallow assertions, whereas **changed-line coverage** (`90%` lower bar) catches missing tests where code actually changes. Meanwhile, the [2021 Codecov Bash Uploader breach](https://about.codecov.io/security-update/) showed how piping third-party coverage scripts inside secret-bearing CI jobs creates supply-chain exposure.
- **Blanket retries mask real instability:** Google's empirical analyses ([Flaky Tests at Google](https://testing.googleblog.com/2016/05/flaky-tests-at-google-and-how-we.html) and [Where Do Our Flaky Tests Come From?](https://testing.googleblog.com/2017/04/where-do-our-flaky-tests-come-from.html)) found roughly `1.5%` of test runs flaky and `84%` of pass-to-fail transitions driven by flakes, jumping sharply from `0.5%` weekly flakiness on small isolated tests to `14%` on large end-to-end suites and `10.45%`–`18.72%` on browser drivers. Enabling silent global retries across unit tests normalizes race conditions rather than fixing them.
- **Unchecked shell and template permutations leak regressions:** macOS ships Bash `3.2.57` (`/bin/bash`), where modern constructs such as `mapfile` and associative arrays fail even when [ShellCheck passes without warning](https://github.com/koalaman/shellcheck/issues/2850). At the template layer, naive random option sampling drops constrained combinations that [NIST combinatorial testing research](https://csrc.nist.gov/pubs/journal/2004/06/software-fault-interactions-and-implications-for-s/final) shows are essential for catching cross-feature bugs.

## The Shape of the Testing System

`markurtz/hello-agentic` organizes verification around two independent axes—**execution tier** (folder and `mise` verb) and **intent pathway** (semantic importance plus execution cadence)—surrounded by self-hosted coverage, example transcripts, and generator self-checks.

```mermaid
flowchart LR
    tests["Tests by Tier and Pathway"] --> verbs["Standard mise Test Verbs"]
    cadence["Workflow Event Sets cadence Input"] --> verbs
    verbs --> prChecks["PR Funnel and diff-cover Summary"]
    verbs --> mainTrunk["Main Trunk and E2E"]
    verbs --> nightCov["Nightly Matrix and Coverage Baseline"]
    verbs --> weekDeep["Weekly on_weekly and Links and Examples"]
    gen["Generator Suites and Snapshots"] --> ciGate["Uniform Local and CI Verification"]
```

### Three Tiers and Three Intent Pathways

Folders enforce execution boundaries so fast offline suites stay separate from containers, built wheels, and browsers, and conform to `OSPS-QA-06.01`–`06.03`:

| Tier | Folder / Target | Standard Verb | Isolation & Verification Contract |
| :--- | :--- | :--- | :--- |
| **Unit** | `tests/unit/`, `apps/api/tests/`, `crates/*/src/`, `apps/web/tests/`, `packages/client/tests/` | `mise run test-unit` | Isolated module logic; zero network access (`httpx2.MockTransport` / `MSW`); runs in local `mise run check` |
| **Integration** | `tests/integration/`, `crates/*/tests/` | `mise run test-int` | Multi-module composition, real temporary directories, local services, and link checks |
| **End-to-End** | `tests/e2e/`, `apps/web/e2e/`, OCI image tests | `mise run test-e2e` | Installed wheels (`PYTHON_WHEEL`), release binaries, static sites with Playwright and `axe` |
| **Docs & Examples** | `README.md`, `docs/`, `examples/` | `mise run test-docs`, `test-examples` | Executed Markdown snippets via `Sybil` and self-verifying polyglot example legs |

Orthogonal to those folders, every test carries an **intent pathway** describing what kind of guarantee it provides:

- **`smoke` (Critical-path sanity):** Fast checks verifying essential flows work at all (a primary CLI entry point runs, a home page loads with zero accessibility violations, or a core API returns `200`).
- **`sanity` (Core behavior and contracts):** Default classification for tests covering normal functional behavior, input validation, and expected edge cases. Any untagged test in Python, Rust, Vitest, or Playwright behaves at `sanity` cadence.
- **`regression` (Exhaustive checks and bug guards):** Deep matrix permutations, rare failure modes, and permanent tests written alongside bug fixes so fixed bugs cannot silently return.

### Progressive Cadence Funnel and Monotonic `on_*` Overrides

Rather than running every test on every pull request or locking pathways rigidly 1:1 with CI triggers, workflows pass a single `cadence` string (`pr`, `main`, `nightly`, or `weekly`) into `ci.yml`, which exports `TEST_CADENCE` to each language runner (`pytest -m`, `cargo nextest -E`, `vitest -t`, Playwright `--grep`, and `weekly.yml`'s `tests` job). Running `mise run test-unit` locally leaves `TEST_CADENCE` unset so developers can run the full suite—or pass an explicit filter such as `TEST_CADENCE=pr` or `-m smoke`.

Each higher cadence forms a strict monotonic superset (**`PR ⊂ main ⊂ nightly ⊂ weekly`**):

| Execution Tier | Pull Request (`cadence=pr`) | Main & Merge Queue (`main`) | Nightly (`nightly` / `ci:full`) | Weekly Schedule (`weekly`) |
| :--- | :--- | :--- | :--- | :--- |
| **Unit (`test-unit`)** | `smoke` + `sanity` + `on_pr` | `smoke` + `sanity` + `regression` + `on_main` | All above + `on_nightly` | Complete superset including `on_weekly` |
| **Integration (`test-int`)** | `smoke` + `sanity` + `on_pr` | `smoke` + `sanity` + `regression` + `on_main` | All above + `on_nightly` | Complete superset + uncached live links |
| **End-to-End (`test-e2e`)** | `smoke` + `on_pr` | `smoke` + `sanity` + `on_main` | All above + `regression` + `on_nightly` + full matrix | Same + `--network` examples + Rust fuzz |

When a specific test's cost or criticality differs from its semantic pathway—for example, a fast `regression` test that catches an easy-to-reintroduce parser bug, or an expensive `sanity` check best saved for Sunday sweeps—authors add one optional cadence override tag (`on_pr`, `on_main`, `on_nightly`, or `on_weekly`):

- **`on_pr`:** Promotes the test onto `pr`, `main`, `nightly`, and `weekly` runs.
- **`on_main`:** Defers the test until `main`, `nightly`, and `weekly` runs.
- **`on_nightly`:** Defers the test until `nightly` (or PRs labeled `ci:full`) and `weekly` runs.
- **`on_weekly`:** Reserves the test exclusively for `weekly.yml`'s `tests` job (`TEST_CADENCE=weekly`).

<!-- skip: next -->

```python
@pytest.mark.regression
@pytest.mark.on_pr
def test_parser_rejects_empty_header() -> None:
    """Critical regression guard promoted to run on every pull request."""
    assert parse_header("") is None
```

Exit code `5` in `pytest`, `--no-tests=pass` in `nextest`, `--passWithNoTests` in Vitest, and `--pass-with-no-tests` in Playwright guarantee that if a block currently has zero tests matching a narrower filter (such as `pr` or an empty `e2e` subset), the suite still passes cleanly instead of failing on empty selection.

### Polyglot Coverage Without External SaaS

Full-suite branch and line coverage instrumentation slows iterative commits and creates noisy gate failures on unrelated modules. Conversely, sending reports to hosted SaaS dashboards requires repository tokens and third-party scripts in CI. `markurtz/hello-agentic` keeps every byte of coverage computation inside GitHub Actions using two complementary loops:

1. **Advisory changed-line `diff-cover` on pull requests:** On the Linux pull-request leg, `python-test`, `api-test`, `python-ext-test`, `rust-test`, `web-test`, and `contract-test` capture lightweight unit coverage (`--cov` XML or `lcov` via [`cargo-llvm-cov`](https://github.com/taiki-e/cargo-llvm-cov/blob/main/README.md) and `@vitest/coverage-v8`), compare against `HEAD^1` (`fetch-depth: 2`) using [`diff-cover`](https://github.com/Bachmann1234/diff_cover/blob/main/README.rst), and append changed-line Markdown tables directly to `$GITHUB_STEP_SUMMARY`. Because PR reports are advisory, minor refactoring never stalls merges while reviewers see untested new branches immediately.
2. **Nightly full-suite baselines (`coverage: true`):** Only `nightly.yml` triggers full cross-tier coverage jobs (`python-cov` covering the root Python package plus `api` and `python-ext`, `rust-cov`, `web-cov`, and `contract-cov` excluding generated OpenAPI clients), uploads 14-day artifacts, and runs `core:coverage-baseline --write` against committed `.coverage-baseline.json`. The baseline moves bidirectionally whenever measured total coverage shifts by at least `0.5` points—auto-merging improvements via short-lived Bots App pull requests while failing the nightly build and opening an unmerged review pull request if any block drops by more than `0.5` points.

### Deterministic Suites and Flake Hygiene

Flaky retries in fast deterministic unit or integration code hide concurrency bugs until they strike production. `markurtz/hello-agentic` keeps retry policy uniform across languages while isolating true browser nondeterminism:

- **Zero global retries for unit and integration suites:** Both Python (`pytest` via native `[tool.pytest]` with `minversion = "9.0"`) and Rust ([`cargo-nextest`](https://nexte.st/docs/features/retries/) `[profile.ci]` with `retries = 0`) forbid blanket retries across unit and integration tests. Authors who need temporary quarantine while diagnosing an external race must mark that specific test explicitly (`@pytest.mark.flaky(reruns=2)` in Python, or a scoped `[[profile.ci.overrides]]` entry in `.config/nextest.toml`) paired with an issue link.
- **Explicit browser E2E retry exception:** Full Chromium UI tests in `playwright.config.ts` set `retries: process.env.CI ? 1 : 0` to absorb transient CI compositor scheduling spikes while collecting Playwright traces cleanly (`trace: "retain-on-failure"`).
- **Automated flake visibility:** CI parses JUnit XML (`<flakyFailure>` from `nextest` and `<rerun>` from `pytest-rerunfailures`) after every run (`if: always()`) and emits warnings plus a list of retried test names in `$GITHUB_STEP_SUMMARY` so quarantined tests never stay forgotten.
- **Parallel worker compatibility:** Both the generator and rendered Python projects constrain `pytest>=9.0.3,<9.2` while [`pytest-xdist#1388`](https://github.com/pytest-dev/pytest-xdist/pull/1388) remains unresolved, preserving `--dist loadgroup` session grouping across parallel Copier renders instead of duplicating work across workers.

### Executable Examples and Documentation Validation

Documentation examples decay fastest when they live only as static prose. `examples/manifest.toml` acts as the single manifest driving six runnable surfaces (`python`, `rust`, `ts`, `web`, `cli`, and `notebook`):

- **Self-verifying surfaces and built artifacts:** Python, Rust, TypeScript, Web (Playwright), and marimo notebook examples exit zero only when their own assertions hold. During Stage 4 `e2e` verification (`PYTHON_WHEEL`), CI installs the release wheel before running examples so users see examples tested against shipped packages rather than editable source paths.
- **Enforced CLI transcripts (`cli.md`):** Console blocks in `examples/<topic>/cli.md` execute each `$ command` with `sh`, match stdout line by line (`...` matching arbitrary blocks), and fail on non-zero exit codes or exceeded per-example timeouts (`timeout` defaults to `60` seconds).
- **Network and container isolation:** Multi-service examples declare `services = [...]` against `examples/compose.yaml` (skipping gracefully without Docker or missing local images), while `network = true` examples run only on demand (`mise run example <topic>`) or weekly (`mise run test-examples --network`).
- **Inline documentation snippets:** Root READMEs, package READMEs, and `docs/` pages run under [`Sybil`](https://sybil.readthedocs.io/en/latest/) (`mise run python:test-docs`), executing Python snippets sequentially in shared per-file namespaces while using explicit `<!-- skip: next -->` markers for illustrative fragments that require external fixtures.

### How the Generator Tests Itself

Because `markurtz/hello-agentic` generates repositories across five primary sizes (`general`, `python`, `rust`, `web`, `polyglot`, plus the `minimal` `core`-only showcase), its own test suite mirrors the exact structure it teaches, adding template-specific verification tiers:

- **Unit (`tests/unit/`):** Exercises block dependency resolution, snapshot normalization, constraint-aware combinatorial matrix generation, and bidirectional coverage baseline arithmetic with zero subprocess renders.
- **Integration renders and shell portability (`tests/integration/`):** Renders all showcase examples and edge-case variants via Copier, validates TOML/YAML/JSON syntax, checks GitHub Actions supply-chain invariants, and runs static Bash `3.2` checks (`TestShellPortability`) catching Bash `4+` constructs (`mapfile`, `declare -A`, `shopt -s globstar`, unguarded empty array expansion) across inline and file tasks alongside `macos-latest` execution of the `python` render in CI.
- **Committed normalized snapshots (`tests/snapshots/`):** Compares every showcase render against normalized snapshots committed in git so every template change shows exact downstream file diffs in pull requests.
- **Constrained pairwise render matrix (`src/hello_agentic/matrix.py`):** Applies greedy 2-way covering-array construction grounded in [NIST SP 800-142](https://csrc.nist.gov/pubs/sp/800/142/final) to shrink `100,440` valid cross-factor option combinations to `51` deterministic cases, catching block interactions (`mise run test-renders` and `test-matrix`) without combinatorial explosion.

## Trade-Offs and Adopting or Extending This Pattern

| Design Area | Adopted Approach | Alternative Considered | Rationale & Operational Trade-Off |
| :--- | :--- | :--- | :--- |
| **Pathway vs. Cadence separation** | Progressive `pr` -> `main` -> `nightly` -> `weekly` funnel + monotonic `on_*` markers (`TEST_CADENCE`) | Rigid 1:1 mapping per marker or running full suites on every PR | Gives fast PR feedback without forcing authors to downgrade `sanity` semantics or maintain duplicated workflow YAML; `on_weekly` checks wait up to 7 days on quiet branches. |
| **Coverage reporting** | Self-hosted advisory PR `diff-cover` + nightly `coverage: true` + `0.5`-pt `.coverage-baseline.json` ratchet | Third-party coverage SaaS or hard PR total-floor failures | Eliminates third-party uploader secrets and cross-team refactor churn; PR changed-line coverage relies on reviewer discipline unless `--fail-under` is opted in locally. |
| **Test flake retries** | Zero global retries (`nextest` `0`, `pytest` per-test opt-in) + Playwright E2E `retries: 1` | Uniform `retries = 2` everywhere or strict zero retries even on browsers | Prevents unit/integration concurrency bugs from hiding while keeping Chromium browser E2E checks practical in shared CI VMs. |
| **Matrix & template diffs** | Committed golden trees (`tests/snapshots/`) + greedy 2-way constrained solver | Pure assertion tests + random sampling or `allpairspy` post-filtering | Makes rendered file regressions effortless to inspect in PR diffs and guarantees full pair coverage; broad template changes require regenerating snapshots before merge. |

> [!WARNING]
> **When Not to Use This Architecture**
>
> Single-package libraries that ship one artifact with a sub-30-second suite rarely benefit from splitting `smoke`, `sanity`, and `regression` cadences—running the entire suite on every pull request is simpler when total CI runtime stays trivial. Similarly, repositories backed by dedicated enterprise coverage servers with existing OIDC ingestion may prefer centralized analytics dashboards over per-repository JSON baselines.

### Adopting Outside `markurtz/hello-agentic`

Teams using standard GitHub Actions, Python, Rust, or TypeScript without Copier can lift the core mechanics piecemeal:

1. **Separate folders cleanly and standardize commands:** Put offline unit tests, service/filesystem integration tests, and built-artifact browser/binary E2E suites behind uniform task names (`test-unit`, `test-int`, `test-e2e`) wired through `mise` or your existing task runner.
2. **Adopt a monotonic `TEST_CADENCE` environment contract:** Map `pr`, `main`, `nightly`, and `weekly` onto your test runner's native filter syntax (`-m`, `-E`, `-t`, `--grep`), treat empty selection (`exit 5`, `--no-tests=pass`, `--passWithNoTests`) as green, and introduce `on_pr`/`on_weekly` tags only for exceptions.
3. **Add zero-SaaS `diff-cover` before considering hosted SaaS:** Use shallow depth `2` on Linux PR jobs to compute `lcov` or coverage XML for changed lines via `diff-cover --compare-branch HEAD^1 --diff-range-notation ..`, printing Markdown into `$GITHUB_STEP_SUMMARY`, and move full baseline ratcheting to a scheduled nightly workflow.

### Extending Internally in `markurtz/hello-agentic`

Repositories created from `markurtz/hello-agentic` extend these patterns without rewriting core plumbing:

- **Tagging new tests and promoting overrides:** Add one tier marker per module (`unit`, `integration`, `e2e`) and one intent marker per test (`smoke`, `sanity`, `regression`); add `@pytest.mark.on_pr` / `@on_pr` (or `on_main`, `on_nightly`, `on_weekly`) only when a test's execution frequency needs to differ from its tier and pathway default.
- **Adjusting coverage scope or tolerances:** Tune excluded paths in `[tool.coverage.run]` (`pyproject.toml`) or `vitest.config.ts`, or reset `.coverage-baseline.json` intentionally with `mise run core:coverage-baseline --write --force`.
- **Adding runnable examples:** Follow the `add-example` skill to register `[example.<topic>]` in `examples/manifest.toml` across any of the six supported surfaces (`python`, `rust`, `ts`, `web`, `cli`, `notebook`), then run `mise run examples:gen` and `mise run example <topic>`.

## See Also and References

- **Repository architecture and workflow guides:** [Unified Interface: `mise.toml`, Tool Pinning, and Verbs](mise-and-standard-verbs.md) · [Core Quality Stack: Format, Lint, Links, and Prose](quality-formatting-and-linting-stack.md) · [The Staged CI Pipeline and PR Gate](../workflows/ci-pipeline-and-pr-checks.md) · [Post-Merge Verification, Failure Issues and Previews](../workflows/post-merge-and-preview-workflows.md) · [Scheduled Hygiene, Nightly, Weekly and Security](../workflows/scheduled-hygiene-and-security-workflows.md) · [End-to-End Supply-Chain Defense and SLSA](supply-chain-defense-in-depth.md)
- **Testing & reference docs:** [Developer Manual](../../project/developing.md) · [Verbs Reference](../../reference/verbs.md) · [Examples Hub](../../examples/index.md) · [Configuration Reference](../../reference/configuration.md)
- **External specifications:** [OpenSSF OSPS Baseline (`v2026.08.28`)](https://baseline.openssf.org/versions/2026-08-28) · [`cargo-nextest` JUnit Spec](https://nexte.st/docs/machine-readable/junit/) · [`coverage.py` Configuration](https://github.com/nedbat/coveragepy/blob/master/doc/config.rst) · [`pytest-rerunfailures`](https://github.com/pytest-dev/pytest-rerunfailures/blob/master/README.rst)
