<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# 09 Questions and Composition Reference

This document lists every copier question and every rule between answers. `copier.yml` is the source. The same facts are machine-readable in `docs/schema/copier-answers.schema.json` and `copier-data.schema.json`, which `mise run schema` writes and CI checks. Where this document and the schemas disagree, the schemas are right for the current source.

## 1. Question Rules

| Rule | Requirement |
| :-- | :-- |
| Defaults | Every question has a default, so `copier copy --trust --defaults --data project_name=x <dir>` renders a python-size repo with no prompts. `project_name` is the only answer a user must give |
| Order | Questions are asked in the order below. A later default may read an earlier answer |
| Conditions | A question whose `when` is false is not asked and not recorded in `.copier-answers.yml`. Its default still applies while rendering. A `when` must render `true` or `false`, never a list (a rendered `[]` counts as true) |
| Validators | A validator renders an empty string when the answer is valid, or a short reason. Shared validators live in `extensions/names.py` and `extensions/blocks.py` |
| Choice validators | A choice may carry its own validator that disables it, such as a registry whose block is off |
| Identity defaults | `owner`, `author_name` and the maintainers default to the generator's maintainer. Pass your own with `--data` |
| Secrets | No question asks for a secret. Secrets are set in GitHub environments after rendering (see `SECRETS.md`) |

## 2. Questions

Types: `str`, `bool`, `int` and `yaml`. "(multi)" marks a multiselect, recorded as a list. A default or choice in `{{ }}` is computed from earlier answers or extension globals.

### Identity

| Question | Type | Default | Asked when | Choices | Validation | Help |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| `project_name` | str | (empty) | always |  | `text_error` | Project name, shown in docs and the README |
| `slug` | str | `{{ project_name \| slugify }}` | always |  | `slug_error` | Repo and package slug |
| `repo_name` | str | `{{ slug }}` | always |  | `repo_name_error` | GitHub repository name (may differ from the slug, e.g. hello-agentic-apache2.0) |
| `description` | str | `{{ project_name }}` | always |  | `text_error` | One-line description |
| `owner` | str | `markurtz` | always |  | `owner_error` | GitHub owner (user or organization) |
| `maintainer` | str | `{{ owner }}` | always |  | `handle_error` | GitHub user, or org/team for an organization, that owns reviews (CODEOWNERS) and approves releases |
| `author_name` | str | `Mark Kurtz` | always |  | `text_error` | Author name for metadata and CITATION.cff |
| `author_email` | str | (empty) | always |  | `email_error` | Author email for CITATION.cff, package metadata and private reports (leave empty to omit it) |
| `license_holder` | str | `{{ author_name }}` | always |  |  | Copyright holder named in NOTICE (file headers credit the project's contributors) |
| `year` | int | `{{ current_year() }}` | always |  |  | Copyright year of first publication |

### Shape

| Question | Type | Default | Asked when | Choices | Validation | Help |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| `size` | str | `python` | always | `general`, `python`, `polyglot` | `size_error` | Repo size |
| `primary` | str | `python` | `size == 'polyglot'` | `python`, `rust`, `web` | `primary_error` | Block at the repo root (rust and web leave out the Python package and the blocks on it) |
| `blocks` | str (multi) | `{{ size_defaults(size, primary \| default('python')) \| tojson }}` | always | `{{ size_choices(size, primary \| default('python')) \| tojson }}` | `block_errors` | Blocks to turn on (core is always on) |

### Block options

| Question | Type | Default | Asked when | Choices | Validation | Help |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| `package_name` | str | `{{ slug \| package_name }}` | `'python' in blocks` |  | `package_error` | Python import name |
| `web_framework` | str | `next` | `'web' in blocks` | `next`, `astro` |  | Web framework |
| `benchmarks` | bool | `False` | `'rust' in blocks` |  |  | Add criterion benchmarks |
| `fuzzing` | bool | `False` | `'rust' in blocks or 'python' in blocks` |  |  | Add fuzz targets and hypothesis property tests |
| `db_engine` | str | `postgres` | `'db' in blocks` | `postgres` |  | Database engine (SQLite is used in unit tests) |
| `python_versions` | str (multi) | `{{ PYTHON_VERSIONS \| tojson }}` | `'python' in blocks` | `{{ PYTHON_VERSIONS \| tojson }}` | pick at least one Python version | Supported Python versions |
| `npm_scope` | str | `@{{ owner \| lower }}` | `'wasm' in blocks or 'contract' in blocks or 'web' in blocks` |  | `npm_scope_error` | npm scope for published packages |
| `node_lts` | str (multi) | `{{ NODE_LTS \| tojson }}` | `'web' in blocks or 'wasm' in blocks or 'contract' in blocks` | `{{ NODE_LTS \| tojson }}` | pick at least one Node LTS line | Node LTS lines (apps run on the first) |

### Release

| Question | Type | Default | Asked when | Choices | Validation | Help |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| `registries` | str (multi) | `[]` | `size != 'general' or 'oci' in blocks` | `pypi`, `crates`, `npm`, `ghcr` |  | Registries to publish to |
| `pypi_repository` | str | `pypi` | `'pypi' in registries` | `pypi`, `testpypi` |  | Package index for PyPI releases (showcases use TestPyPI) |
| `crates_dry_run` | bool | `False` | `'crates' in registries` |  |  | Only dry-run crates.io publishing (showcases do, so the names stay free) |
| `npm_dry_run` | bool | `False` | `'npm' in registries` |  |  | Only dry-run npm publishing (showcases do, so the names stay free) |
| `pages` | bool | `True` | `'docs' in blocks` |  |  | Publish docs to GitHub Pages |
| `docs_blog` | bool | `False` | `'docs' in blocks` |  |  | Add a blog to the docs site (docs/blog/, with an RSS feed when published to Pages) |
| `roadmap` | bool | `False` | always |  |  | Add ROADMAP.md and ADOPTERS.md (and their docs pages when docs is on) |
| `docs_errors_page` | bool | `False` | `'docs' in blocks` |  |  | Add an error reference page to the docs site (docs/reference/errors.md) |
| `docs_analytics` | bool | `False` | `'docs' in blocks` |  |  | Count page views on the docs site with Google Analytics (the only provider Zensical supports) |
| `docs_analytics_property` | str | (empty) | `'docs' in blocks and docs_analytics` |  | must be a measurement ID such as G-ABC123 | Google Analytics measurement ID for the docs site |
| `github_discussions` | bool | `False` | always |  |  | Turn on GitHub Discussions |
| `bestpractices_id` | str | (empty) | `blocks \| enabled_blocks \| reject('equalto', 'core') \| list \| length > 0` |  | must be the numeric project id from bestpractices.dev | OpenSSF Best Practices project id, after registering at bestpractices.dev (empty hides the badge) |

### Community

| Question | Type | Default | Asked when | Choices | Validation | Help |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| `maintainers` | yaml | `- name: {{ author_name \| tojson }} github: {{ maintainer \| tojson }} areas: [all] access: [admin, release, secrets]` | always |  | `maintainers_error` | Maintainers, lead first: a list of {name, github, areas, access}. areas are block names or "all"; access lists the sensitive resources each one holds (admin, release, secrets) |
| `governance_model` | str | `single` | always | `single`, `council` |  | How decisions are made |
| `response_days` | int | `7` | always |  | must be at least 1 | Days within which a new issue or pull request gets a first response |
| `security_contact` | str | (empty) | always |  | `email_error` | Fallback mailbox for vulnerability reports (private vulnerability reporting stays primary; empty for none) |
| `ack_days` | int | `7` | always |  | must be between 1 and 14 | Days within which a vulnerability report is acknowledged |
| `disclosure_days` | int | `90` | always |  | must be at least 30 | Days after a report when the advisory is published, fixed or not |
| `conduct_contact` | str | `{{ author_email }}` | always |  | `email_error` | Email address for Code of Conduct reports (empty sends reports to the maintainers privately) |
| `funding` | str | (empty) | always |  | `{% if funding %}{{ owner_error(funding) }}{% endif %}` | GitHub Sponsors account for a Sponsor button (.github/FUNDING.yml; empty for none) |
| `preferred_citation` | yaml | `{}` | always |  | must be a mapping with at least type and title | A paper to cite instead of the software, as a CITATION.cff preferred-citation mapping (type, title, authors, doi, year, ...); empty for none |

### Agents

| Question | Type | Default | Asked when | Choices | Validation | Help |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| `providers` | str (multi) | `["antigravity", "claude", "codex", "copilot", "cursor", "gemini"]` | always | `antigravity`, `claude`, `codex`, `copilot`, `cursor`, `gemini` |  | Agent providers to generate files for |
| `agent_intake` | str (multi) | `["local", "form", "label", "ci_failure"]` | always | `local`, `form`, `mention`, `label`, `ci_failure`, `bot_prs`, `triage`, `health_report` |  | Work intake channels (each CI channel renders its agent workflow) |
| `agent_review` | str | `never` | always | `on-request`, `always`, `never` |  | When agents review PRs |
| `agent_engine` | str | `{{ ((['claude', 'codex', 'copilot'] \| select('in', providers) \| list) + ['claude']) \| first }}` | `(['claude', 'codex', 'copilot'] \| select('in', providers) \| list \| length > 0) and (agent_review != 'never' or (agent_intake \| select('in', ['mention', 'label', 'ci_failure', 'bot_prs', 'triage', 'health_report']) \| list \| length > 0))` | `claude`, `codex`, `copilot` |  | Engine the CI agent jobs run |

## 3. Composition

### Sizes

| Size | Blocks offered | On by default | Must include |
| :-- | :-- | :-- | :-- |
| `general` | `docs`, `oci` | `docs` | nothing |
| `python` | `docs`, `python`, `oci`, `notebooks` | `docs`, `python`, `oci` | `python` |
| `polyglot` | `docs`, `python`, `oci`, `rust`, `cli`, `python-ext`, `wasm`, `web`, `api`, `db`, `contract`, `notebooks`, `desktop` | `docs`, `python`, `oci`, `rust`, `cli`, `python-ext`, `wasm`, `web`, `api`, `db`, `contract`, `notebooks`, `desktop` | `python` |

`core` is always on and never listed. A polyglot repo's offer depends on its primary:

### Polyglot primaries

| Primary | At the root | Blocks offered | Must include |
| :-- | :-- | :-- | :-- |
| `python` | the Python package (`pyproject.toml`, `src/`, `tests/`) | `docs`, `python`, `oci`, `rust`, `cli`, `python-ext`, `wasm`, `web`, `api`, `db`, `contract`, `notebooks`, `desktop` | `python` |
| `rust` | the core crate (`Cargo.toml`, `src/`, `tests/`) | `docs`, `rust`, `cli`, `wasm`, `web`, `desktop` | `rust` |
| `web` | the web app (`package.json`, `src/`, `tests/`, `e2e/`) | `docs`, `rust`, `cli`, `wasm`, `web`, `desktop` | `web` |

### Blocks

Folders are for a Python-first repo; the primary block moves to `.`.

| Block | Kind | Folder | Requires | Uses (when on) | Offered by |
| :-- | :-- | :-- | :-- | :-- | :-- |
| `api` | `app` | `apps/api` | `python`, `oci` | `python`, `db` | `polyglot` |
| `cli` | `crate` | `crates/cli` | `rust` | `rust` | `polyglot` |
| `contract` | `lib` | `packages/client` | `api`, `node` | `api` | `polyglot` |
| `core` | `core` | `.` | - | - | always on |
| `db` | `lib` | `apps/api/migrations` | `api` | - | `polyglot` |
| `desktop` | `app` | `apps/desktop` | `web`, `rust` | `web` | `polyglot` |
| `docs` | `site` | `docs` | `core` | - | `general`, `python`, `polyglot` |
| `node` | `root` | `.` | `core` | - | turned on by the blocks that require it |
| `notebooks` | `lib` | `notebooks` | `python` | `python` | `python`, `polyglot` |
| `oci` | `app` | `.` | `core` | `python` | `general`, `python`, `polyglot` |
| `python` | `lib` | `.` | `core` | `python-ext` | `python`, `polyglot` |
| `python-ext` | `crate` | `crates/python-ext` | `rust`, `python` | `rust` | `polyglot` |
| `rust` | `crate` | `crates/core` | `core` | - | `polyglot` |
| `wasm` | `crate` | `crates/wasm` | `rust`, `node` | `rust` | `polyglot` |
| `web` | `app` | `apps/web` | `node` | - | `polyglot` |

### Names derived from the answers

The render context adds these to the answers (`extensions/blocks.py`, `BlocksContext`):

| Name | Python or web primary | Rust primary |
| :-- | :-- | :-- |
| `enabled_blocks` | the `blocks` answer plus `core` and internal requirements, dependencies first | same |
| `block_folders` | each enabled block's folder | same, with `rust` at `.` |
| `core_crate` | `<slug>-core` | `<slug>` |
| `core_lib` | `<package_name>_core` | `<package_name>` |
| `cli_crate` | `<slug>` | `<slug>-cli` |
| `example_surfaces` | the demo examples and the surfaces (python, rust, ts, web, cli, notebook) each renders | same |

## 4. Rules Between Answers

`block_errors`, the `when` conditions and the validators enforce these rules at render time. The answers schema enforces the same rules on a recorded answers file.

| # | Rule |
| :-- | :-- |
| C1 | `size` is `general`, `python` or `polyglot`. `primary` is asked only for polyglot, and `rust` and `web` primaries drop the Python root and every block that requires python |
| C2 | `blocks` must be a subset of what the size and primary offer, and must include what they require (`python` for python size and the python primary, `rust` or `web` for those primaries) |
| C3 | Every block's `requires` must be on: api needs python and oci; cli needs rust; contract needs api (and turns on node); db needs api; desktop needs web and rust; notebooks needs python; python-ext needs rust and python; wasm needs rust (and turns on node); web turns on node |
| C4 | `core` is always on and never listed. `node` is internal: never listed, on when web, wasm, contract or desktop is on |
| C5 | `registries` is asked unless the size is general without oci. `pypi` needs python, `crates` needs rust, `npm` needs wasm (the only npm package), `ghcr` needs oci |
| C6 | `pypi_repository`, `crates_dry_run` and `npm_dry_run` are asked only when their registry is chosen |
| C7 | `pages`, `docs_blog`, `docs_errors_page` and `docs_analytics` need the docs block. `docs_analytics_property` needs `docs_analytics` and must match `^G-[A-Z0-9]+$` |
| C8 | `bestpractices_id` is asked when any block besides core is on, and must be numeric |
| C9 | `agent_engine` is asked only when a CI-capable provider (claude, codex, copilot) is chosen and at least one CI intake channel or agent review is on. An engine whose provider is off is rejected. The default is the first CI-capable provider, else `claude` |
| C10 | `python_versions` and `node_lts` need at least one value |
| C11 | `fuzzing` is asked with rust or python. The matrix treats it as illegal in the general size |

### 4.1 Answer Effects Not Visible From the Question

| Answer | Effect |
| :-- | :-- |
| `repo_name` | Repo URLs, Pages URL and badges. `slug` stays the package and crate name |
| `maintainer` | CODEOWNERS owner, the `release` environment reviewer and the protected-path owner |
| `maintainers` | MAINTAINERS.md, GOVERNANCE.md, CODEOWNERS per `areas`, and `access` lists in SECURITY and SECRETS |
| `registries` | Release jobs, environments, badges, install tabs in README and docs, Security Insights and `SECRETS.md` entries |
| `pages` | Pages settings, the `pages` environment, docs deploy jobs and the committed root `llms.txt` copies |
| `github_discussions` | `has_discussions`, the help links (`links.help_url`) and the issue template config |
| `providers` | Provider files (see [06](06-agent-layer.md)). With Copilot, `copilot-setup-steps.yml` |
| `agent_intake`, `agent_review` | Which `agent-*.md` workflows exist and `[intake]` in `.config/agents.toml` |
| `db_engine` | Recorded but unused at 0.6.x: Postgres is the only choice and the db block does not read it |

## 5. Example Answer Sets

| Example | Size | Blocks | Notes |
| :-- | :-- | :-- | :-- |
| `minimal` | general | none (core only) | Guards that core never leans on another block |
| `general` | general | docs | The `hello-agentic-apache2.0` showcase |
| `python` | python | docs, python, oci | The `hello-agentic-python` showcase. TestPyPI, GHCR |
| `polyglot` | polyglot (python primary) | every polyglot block | The `hello-agentic-polyglot` showcase. Dry-run crates and npm |

The exact answers are in `examples/<name>/answers.yml`.
