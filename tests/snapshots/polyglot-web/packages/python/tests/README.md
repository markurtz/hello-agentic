<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-web project
-->

# Tests

The tests for `hello_agentic_polyglot_web` are split into tiers by folder. Each tier has its own verb, and every test also carries one intent marker that sets how often CI runs it.

## Tiers

| Folder | Verb | Marker | Covers |
| :-- | :-- | :-- | :-- |
| `unit/` | `mise run test-unit` | `unit` | One module or function in isolation; no network, no files outside `tmp_path` |
| `integration/` | `mise run test-int` | `integration` | Modules working together, such as the CLI calling the library |
| `e2e/` | `mise run test-e2e` | `e2e` | The installed package, run the way users run it |
| `README.md`, `docs/` | `mise run test-docs` | | The Python code samples in the docs, collected by Sybil from the root `conftest.py` |

`mise run cov` runs unit and integration suites with coverage and writes reports to `coverage/`. Pull requests show advisory changed-line coverage (`diff-cover`) in the job summary on Linux; nightly builds check full coverage against `.coverage-baseline.json` (0.5-point tolerance across python, contract, rust, web blocks).

## Intent markers and cadence

| Marker | Meaning | Runs automatically |
| :-- | :-- | :-- |
| `smoke` | Critical-path sanity checks on essential flows | Every PR (`unit`, `int`, `e2e`) and up |
| `sanity` | Core behavior, contracts, and expected edge cases (default if untagged) | `unit`/`int` on PR and up; `e2e` on `main` and up |
| `regression` | Deep edge cases and guards for fixed bugs | `main` and up (`unit`/`int`); `nightly` (`e2e`) |

Optional override markers follow strict monotonic promotion (`pr ⊂ main ⊂ nightly ⊂ weekly`):

- `on_pr`: runs on `pr`, `main`, `nightly`, and `weekly`.
- `on_main`: runs on `main`, `nightly`, and `weekly`.
- `on_nightly`: runs on `nightly` and `weekly`.
- `on_weekly`: runs on `weekly` only.

Select a cadence with `TEST_CADENCE=pr|main|nightly|weekly`, or a specific marker locally with `-m`, for example `mise run test-unit -- -m smoke`. Leaving `TEST_CADENCE` unset runs all pathways.

## Writing tests

- One `Test<Name>` class per function or class under test, named after it.
- A one-line docstring on every test saying what it proves.
- Exactly one intent marker per test (`smoke`, `sanity`, or `regression`), optional `on_*` cadence override if needed, and the tier marker set once per module with `pytestmark`.
- Shared fixtures live in `tests/conftest.py`; tier-specific ones in that tier's `conftest.py`.
- Keep global retries disabled (`nextest` `retries = 0`, `pytest` per-test opt-in `@pytest.mark.flaky(reruns=2)` only; Playwright E2E retains `retries: 1` on CI).
- HTTP calls are mocked with `httpx2.MockTransport`; tests never reach the network.
