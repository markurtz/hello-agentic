<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# 08 Generator Engineering

This document describes the generator repository itself: its layout, the copier settings, the Jinja extensions, the `hello-agentic` CLI, the test tiers, snapshots, the render matrix, self-hosting, migrations, adoption and releases. [02 Architecture](02-architecture.md) explains how these parts fit together. This document gives the detail needed to build each one.

## 1. Repository Layout

| Path | Owner | Purpose |
| :-- | :-- | :-- |
| `copier.yml` | generator | Every question, validator and copier setting (§2) |
| `template/` | generator | The template tree (`_subdirectory`). Paths carry Jinja conditions, and files end in `.jinja` |
| `blocks/<block>/` | generator | One folder per block: `block.toml`, `tools.toml.jinja`, `mise.toml.jinja`, optional `env.toml.jinja`, `env.example.jinja`, `gitignore.jinja`, and `ci/<stage>.yml.jinja` fragments |
| `includes/` | generator | Shared Jinja macros: `agents.jinja` (agent workflow parts), `ci.jinja` (pinned `uses`, expressions, block conditions), `examples.jinja` (demo surfaces per block), `links.jinja` (shared URLs), `managed.jinja` (SPDX and managed-file headers), `package_readme.jinja` (registry README parts), `rust.jinja` (core crate manifest sections), and `examples/` (shared demo sources) |
| `extensions/` | generator | Jinja extensions loaded by copier (§3) |
| `defaults/` | generator | Templates for the owner's `.github` defaults repository |
| `src/hello_agentic/` | generator | The `hello-agentic` package and CLI (§4) |
| `tests/` | generator | Unit, integration, e2e, renders and matrix tiers, plus `tests/snapshots/` (§5) |
| `examples/` | generator | One folder per example answer set (`minimal`, `general`, `python`, `polyglot`), each with `answers.yml`, `README.md` and `cli.md`, plus `manifest.toml` |
| `docs/` | generator | The generator's own docs site, including `docs/schema/` (generated JSON Schemas and the structure manifest) and generator reference pages |
| `spec/` | generator | This specification |
| `.config/self.yml` | generator | The answers the generator renders itself with |
| `.config/defaults.yml` | generator | The answers for the defaults repository |
| `.config/mise/conf.d/generator.toml` | generator | Generator-only tasks and `HELLO_AGENTIC_OFFLINE=1` |
| `.github/workflows/generator.yml` | generator | The heavy tiers (renders and matrix) |
| Every other root file | self-hosted render | Managed by `mise run self` (§7) |
| `.renders/` | gitignored | Output of `mise run render` |

## 2. copier Settings

| Setting | Value | Reason |
| :-- | :-- | :-- |
| `_min_copier_version` | `"9.19"` | The `when` and validator behaviour the questions rely on |
| `_subdirectory` | `template` | Keeps generator files out of renders |
| `_templates_suffix` | `.jinja` | Only `.jinja` files are rendered. Others are copied as is |
| `_answers_file` | `.copier-answers.yml` | Default name, so `copier update` finds it |
| `_jinja_extensions` | `copier_template_extensions.TemplateExtensionLoader`, then `extensions/blocks.py:BlocksExtension`, `extensions/blocks.py:BlocksContext`, `extensions/names.py:NamesExtension`, `extensions/versions.py:VersionsExtension`, `extensions/fmt.py:FmtExtension` | Loaded by path, which needs `--trust` |
| `_skip_if_exists` | `.config/mise/conf.d/*.toml`, the Vale accept list, `.git-blame-ignore-revs`, `ROADMAP.md`, `ADOPTERS.md` | Files a repo owns after the first render |
| `_exclude` | `copier.yml`, `~*`, `*.py[co]`, `__pycache__`, `.DS_Store` | |
| `_migrations` | `v0.2.0`: `raise-pins`, `move-tests-python` (§8) | Run with `_copier_python`, so they need no tools |
| `_tasks` | §2.1 | Only on `copy` |
| `_message_after_copy` | Size, enabled blocks, next steps (`mise run setup`, `mise run check`) and any registry name warnings | |

Note: the comment on `_skip_if_exists` in `copier.yml` still says each repo's weekly `mise upgrade --bump` owns the pins. Renovate owns them now, so the comment is out of date.

### 2.1 Post-Copy Tasks

Each task degrades to a printed instruction when its tool is missing, so a render never fails for lack of a tool.

| Order | Command | Condition |
| :-- | :-- | :-- |
| 1 | `git init --quiet --initial-branch=main` | always |
| 2 | `mise trust`, `mise install uv`, `mise run gen` | mise present |
| 3 | `uv lock` | python block |
| 4 | `cargo generate-lockfile` | rust block |
| 5 | `cargo generate-lockfile` for `apps/desktop/src-tauri` | desktop block |
| 6 | `pnpm install --lockfile-only` | node block |
| 7 | `mise lock` (skipped with `HELLO_AGENTIC_OFFLINE=1`) | always |
| 8 | `mise run repo:gen` (NOTICE lists the lockfiles' components) | mise present |
| 9 | `git add --all` (so git and REUSE can tell generated files from new ones) | always |

## 3. Jinja Extensions

| Extension | Provides |
| :-- | :-- |
| `BlocksExtension` (`blocks.py`) | Constants `SIZE_CHOICES`, `SIZE_REQUIRED`, `SIZE_DEFAULTS`, `PRIMARY_BLOCKS`, `ALWAYS_ON`, `ROOT_VERBS`, `KINDS`, `AGENT_WORKFLOWS` (true). Filters `enabled_blocks` (adds always-on and internal blocks, orders by dependency), `block_folder`. Globals `block(name)` (the parsed `block.toml`), `all_blocks()`, `block_errors(...)`, `primary_error(...)`, `editor_config` |
| `BlocksContext` (`blocks.py`) | A context hook that adds `enabled_blocks`, `block_folders` (block to folder, which depends on the primary), `core_crate`, `core_lib`, `cli_crate` and `example_surfaces` to every template |
| `NamesExtension` (`names.py`) | Derivations `slugify`, `package_name`, `crate_name`, `npm_name`, and validators `text_error`, `slug_error`, `repo_name_error`, `package_error`, `owner_error`, `handle_error`, `email_error`, `maintainers_error`, `npm_scope_error`. `registry_names` and `name_warnings` look names up on PyPI, crates.io and npm and only ever warn (skipped offline, on error or with `HELLO_AGENTIC_OFFLINE`) |
| `VersionsExtension` (`versions.py`) | `PYTHON_VERSIONS`, `PYTHON_PRERELEASES`, `NODE_LTS`, `NODE_RELEASES`, `RUST_MSRV`, `RUST_STABLE`, `current_year`. Filters `sort_versions`, `python_min`, `python_classifiers`, `pr_matrix` (oldest and newest) |
| `FmtExtension` (`fmt.py`) | Filters that keep included fragments valid: `toml_value`, `json_doc`, `yaml_list`, `py_str`, `shell_quote`, `indent_block` and `job_ids` (the `needs:` list of a stage gate) |

Rule: every helper is a typed, documented function with unit tests. Templates never compute anything an extension could compute.

## 4. `hello-agentic` CLI

`src/hello_agentic/` is a Typer app installed as `hello-agentic` (and run as `uv run hello-agentic`). The mise tasks in `generator.toml` wrap each command.

| Command | Task | Module | Behaviour |
| :-- | :-- | :-- | :-- |
| `render <example>` | `render` | `render.py` | Renders `examples/<example>/answers.yml` from the working tree (HEAD plus uncommitted changes) into `.renders/<example>/`, recreated each time. `--skip-tasks` skips post-copy tasks |
| `snapshots [examples]` | `snapshots` | `snapshots.py` | Re-renders examples into `tests/snapshots/<example>/` with tasks skipped. The commit hash and the source path are replaced with fixed markers, so snapshots change only when output changes |
| `matrix <kind>` | `matrix` | `matrix.py` | Lists the pairwise or full cases and the factors each one changes (§6) |
| `self [--check]` | `self` | `selfhost.py` | Self-hosting (§7). The task then runs `mise run gen` |
| `schema [--check]` | `schema` | `schema.py`, `structure.py` | Writes `docs/schema/copier-answers.schema.json`, `copier-data.schema.json`, `block.schema.json` and `structure.json` from `copier.yml`, `extensions/` and `template/` |
| `validate <file>` | `validate` | `schema.py` | Checks an answers file or a `--data-file` against the schemas |
| `defaults` | `defaults` | `defaults.py` | Renders `defaults/` with `.config/defaults.yml` into `.renders/github-defaults`, ready to commit as `<owner>/.github` |
| `adopt <repo> [--apply]` | `hello-agentic:adopt` | `adopt.py`, `codemods.py` | Plans and optionally applies adopting an existing repo (§9) |
| `--version` | | `version.py` | |

## 5. Test Tiers

| Tier | Folder | Marker | Covers | Runs in |
| :-- | :-- | :-- | :-- | :-- |
| Unit | `tests/unit/` | `unit` | Extensions and `hello_agentic` in isolation: blocks, names, versions, fmt, matrix, migrations, codemods, render, snapshots, selfhost, schema, structure, the README standard, the CLI. No renders, no network | `check`, every PR |
| Integration | `tests/integration/` | `integration` | Renders every example, variant and pairwise case and checks the trees: questions, render structure, GitHub files, root files, docs site, examples structure, rendered scripts, adoption, `copier update`, self-hosting, and snapshot equality | every PR |
| End-to-end | `tests/e2e/` | `e2e` | The installed `hello-agentic` command (CI installs the built wheel through `PYTHON_WHEEL`) | every PR |
| Renders | `tests/renders/` | `renders` | Renders each example and runs the render's own verbs: `setup`, `check`, builds, hooks, `copier update` (the lifecycle). Needs network. `--dist loadgroup` keeps one example per worker | `generator.yml` |
| Matrix | `tests/matrix/` | `matrix` | Each matrix case runs its own `mise run setup` and `mise run check` (`MATRIX=pairwise`, `full` or `none`) | `generator.yml` |

Rules for every test:

| Rule | Requirement |
| :-- | :-- |
| Layout | One `Test<Name>` class per function or class under test. Each test has a one-line docstring |
| Markers | The tier marker from `pytestmark`, plus exactly one intent marker: `smoke`, `sanity` or `regression`. Markers are strict |
| Environment | Renders and subprocesses use `render_env()`, so the generator's virtual environment never leaks into a render |
| Coverage | `extensions/` and `src/hello_agentic/` with branch coverage, failing under 80% |
| Disk | Renders and the matrix fill a small disk. Run them one flavour at a time (`-k minimal`, `general`, `python`, `polyglot`, `lifecycle`) and delete temp folders between runs |

`generator.yml` runs the renders tier (one job per flavour) and the pairwise matrix on main, weekly (with the full matrix), on dispatch and on PRs labelled `ci:full`. It is listed in `[drift].local_workflows` so settings drift does not report it.

## 6. Render Matrix

`matrix.py` defines factors and legality rules. `pairwise_cases()` is a greedy search over every legal row that covers each legal pair of factor values at least once (allpairspy was rejected because its filter drops legal pairs once rules apply). `full_cases()` renders every legal block and registry combination with other answers at their defaults. Each case starts from the example of its size.

| Factor | Values (first is default) |
| :-- | :-- |
| `size` | python, general, polyglot |
| `docs` | true, false |
| `oci` | true, false |
| `stack` | none; crates (rust, cli, python-ext); wasm-astro (rust, wasm, web with Astro); all (every polyglot block, Next.js); rust-first (rust, cli, wasm, web, desktop, primary rust); web-first (web, rust, wasm, Astro, primary web) |
| `registries` | none, pypi, ghcr, both, every (each registry the row's blocks can publish to) |
| `pypi_repository` | pypi, testpypi |
| `python_versions` | all, newest, edges |
| `fuzzing` | false, true |
| `pages` | true, false |
| `github_discussions` | false, true |
| `providers` | all (engine claude), claude, copilot-gemini (engine copilot), antigravity-codex (engine codex) |
| `agent_review` | on-request, always, never |

| Rule | Legal when |
| :-- | :-- |
| stack | `none`, or the size is polyglot. The api stack needs oci. oci needs the Python root, so it is off for rust-first and web-first |
| registries | Each registry needs a block that publishes to it. `every` needs rust or wasm |
| pypi_repository | `testpypi` only when PyPI is a registry |
| python_versions | Non-default values only with the python block |
| fuzzing | Not in the general size |
| pages | Pages needs docs |

At 0.6.x the pairwise set is 36 cases.

## 7. Self-Hosting

The generator is a python-size render of its own template with the docs block, using `.config/self.yml` (project `markurtz/hello-agentic`, slug `hello-agentic`, package `hello_agentic`, no registries).

| Step | Behaviour |
| :-- | :-- |
| Render | Renders the template with `.config/self.yml` into a scratch folder and strips the demo with the render's own `hello-agentic:strip` module |
| Managed files | Every managed file in the repo must equal the render. `--check` fails on any difference |
| Project-owned files | Seeded once and then left alone: README, CHANGELOG, CONTRIBUTING, DEVELOPING, `pyproject.toml`, `zensical.toml`, `docs/**`, `src/**`, `tests/**`, `examples/**`, `.config/agents.toml`, `community.toml`, `readme.toml`, `conf.d/generator.toml`, `.github/settings.toml`, NOTICE. `src`, `tests` and `examples` are never seeded |
| Always managed | `docs/.scripts/macros.py` and `griffe_code_blocks.py`, even though they sit under `docs/` |
| Gen regions | Text between `>>> x` and `<<< x` markers is ignored in the comparison and kept on write |
| Overlays | Small, fixed differences: `.gitignore` (adds `/.renders/`), `.gitattributes` (`skip-checks` on `template/`, `blocks/`, `includes/`, `defaults/`, `tests/snapshots/`), REUSE annotations, `.env.example` without settings keys, the pre-commit exclude, `prek run --config` in `mise.toml`, and excludes for typos, rumdl and taplo |
| Modes | Executable bits and symlinks are synced too |
| Template support | `core_files` skips files with the `skip-checks` git attribute, so core checks do not lint Jinja sources |

CI runs `mise run self --check` in `core-derived`. A template change that touches managed files is committed together with the result of `mise run self`.

## 8. Migrations

`_migrations` entries run `src/hello_agentic/migrations/run.py <step> ...` with copier's own Python, standard library only. Each step is idempotent and runs once, when an update crosses its version.

| Version | Step | Effect |
| :-- | :-- | :-- |
| v0.2.0 | `raise-pins` | Raises pins in `conf.d/<block>.toml` to `PIN_FLOORS` (currently `core: uv >= 0.13.9`) and leaves newer pins alone |
| v0.2.0 | `move-tests-python` | Moves `tests/python/**` to `tests/**`, merging without overwriting |

A new migration needs a `steps.py` function, a `run.py` entry, a `_migrations` entry, unit tests and an integration test that updates from the previous release.

## 9. Adoption

`hello-agentic:adopt` brings an existing repo under the template, because copier cannot update a repo it did not create.

| Phase | Behaviour |
| :-- | :-- |
| Infer | Answers from `pyproject.toml`, `package.json`, `Cargo.toml`, the git remote and the files present: identity, size, primary, blocks, registries, Pages |
| Plan | Renders with those answers (demo stripped) and sorts each file into new, identical, differs or project-owned. Lists moves of legacy paths into block folders (`plan_moves`). Scans for loguru |
| Report | Draft answers plus a PR checklist |
| Apply (`--apply`) | On a `template/adopt` branch: writes the answers, moves files, writes new and always-written files, runs the loguru codemod, and records `_commit` at the adopted release tag |

The loguru codemod (`codemods.convert_loguru`) rewrites `from loguru import logger` to stdlib `logging` with a module logger, maps `success` to `info` and `trace` to `debug`, converts `{}` placeholders to `%s` when it is safe, and reports every call it cannot convert instead of guessing.

## 10. Showcases and the Defaults Repository

| Output | How it is kept current |
| :-- | :-- |
| `hello-agentic-apache2.0` (general), `hello-agentic-python` (python), `hello-agentic-polyglot` (polyglot) | Each is a render with the matching example answers. A release of the generator reaches them through Renovate's copier manager or `mise run hello-agentic:update`. Each showcase must pass the acceptance checks in [README](README.md) |
| `<owner>/.github` | `mise run defaults`, then commit `.renders/github-defaults` |

`hello-agentic:init` turns a repo created with GitHub's "Use this template" from a showcase into the user's own: it asks the questions, re-renders and replaces the showcase files.

## 11. Releasing the Generator

| Rule | Requirement |
| :-- | :-- |
| Versions | `vMAJOR.MINOR.PATCH` tags. Pre-1.0, a minor bump may change rendered output and needs a CHANGELOG entry and, if it moves files, a migration |
| Gates | `check`, `self --check`, `schema --check`, the integration tier, the renders tier per flavour and the pairwise matrix all pass on the tagged commit |
| CHANGELOG | Keep a Changelog sections. Each entry names what changed in rendered repos |
| Snapshots | Refreshed with `mise run snapshots` in the same commit as any change to rendered output |
| Schema | Refreshed with `mise run schema` whenever `copier.yml`, `extensions/` or `template/` paths change |

## 12. Generator Gotchas

| Gotcha | Rule |
| :-- | :-- |
| Conditional folders | A condition on a folder name hides the whole folder. When only some files are conditional, put the condition on each file name |
| `when` and validators | A `when` that renders a non-empty string such as `[]` is true. Use `\| length > 0`. `[...] \| select('in', x)` means "any listed value is in x" |
| Variadic task arguments | mise passes them shell-quoted in one string. Split with `eval "set -- ${usage_files:-}"` and pass `--` before file names |
| Task env | A task's `env` reaches its `run` commands but not its `depends`. Use sub-invocations when env must apply |
| conf.d order | conf.d files load in name order, and a later file wins. Pins that two blocks need are written by one block only |
| PyO3 | pyo3 builds against the first `python3` on PATH unless `PYO3_PYTHON` points at `.venv` |
| pnpm release age | A dependency just under 7 days old fails with `ERR_PNPM_NO_MATURE_MATCHING_VERSION` until it ages |
| Zensical | Quote front matter values with colons. Strict builds need `git-revision-date-localized` with `strict = false` |
| actionlint | Rejects `$/` local action refs, and needs `self-hosted-runner.labels` for `ubuntu-26.04(-arm)` |
