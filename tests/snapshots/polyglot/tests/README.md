<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
-->

# Tests

The tests for `template_polyglot` are split into tiers by folder. Each tier has its own verb, and every test also carries one intent marker that sets how often CI runs it.

## Tiers

| Folder | Verb | Marker | Covers |
| :-- | :-- | :-- | :-- |
| `unit/` | `mise run test-unit` | `unit` | One module or function in isolation; no network, no files outside `tmp_path` |
| `integration/` | `mise run test-int` | `integration` | Modules working together, such as the CLI calling the library |
| `e2e/` | `mise run test-e2e` | `e2e` | The installed package, run the way users run it |
| `README.md`, `docs/` | `mise run test-docs` | | The Python code samples in the docs, collected by Sybil from the root `conftest.py` |

`mise run cov` runs the unit and integration tiers with branch coverage and writes lcov and Markdown reports to `coverage/`.

## Intent markers

| Marker | Runs | Use for |
| :-- | :-- | :-- |
| `smoke` | Every pull request | The critical path: fast checks that the feature works at all |
| `sanity` | Every push to `main` | Core behavior and edge cases |
| `regression` | Nightly and before releases | Deep checks and tests for bugs that were fixed |

Select a pathway with `-m`, for example `mise run test-unit -- -m smoke`. Running a tier without a filter runs every pathway.

## Writing tests

- One `Test<Name>` class per function or class under test, named after it.
- A one-line docstring on every test saying what it proves.
- Exactly one intent marker per test, and the tier marker set once per module with `pytestmark`.
- Shared fixtures live in `tests/conftest.py`; tier-specific ones in that tier's `conftest.py`.
- HTTP calls are mocked with [respx](https://lundberg.github.io/respx/); tests never reach the network.
