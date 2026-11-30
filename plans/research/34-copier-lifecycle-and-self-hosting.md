<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T34` — Generator Internals: Extensions, Migrations & Self-Hosting

- **Task ID:** `T34` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/architecture/copier-lifecycle-and-self-hosting.md`
- **Priority / Scope:** `P3` · `Gen`
- **Current Stage:** `Reconcile` *(Stages A and B complete; awaiting maintainer sign-off before Stage C/D)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** Pending

## Stage A — Exhaustive Background Research

### Modern Best Practices & Industry Consensus

Modern repository generators have shifted from one-shot file scaffolders toward **code lifecycle management** tools that render initial projects, track recorded inputs, reconcile upstream template updates via three-way diffs, and execute version-gated structural migrations ([Copier Updating Docs](https://copier.readthedocs.io/en/stable/updating/)). Across Python, polyglot, and infrastructure-as-code templates, engineering consensus centers on six practices:

- **Use three-way template updates over one-shot scaffolding or blind overwrites:** One-shot generators (such as [Cookiecutter](https://github.com/cookiecutter/cookiecutter)) leave repositories to drift permanently once copied, while pure synthesis tools (such as [Projen](https://github.com/projen/projen)) keep generated files read-only and overwrite them on every run. [Copier's update algorithm](https://raw.githubusercontent.com/copier-org/copier/master/docs/updating.md) computes the diff between a fresh render of the old template tag and the current repository, applies the new template tag (running `before`/`after` migrations), and reapplies local edits cleanly via Git three-way merge—keeping user-deleted template files deleted unless matched by `_skip_if_exists`.
- **Keep Jinja extensions self-contained and phase-aware, or avoid them where built-ins suffice:** [Copier Template-Extensions (`copier-template-extensions`)](https://raw.githubusercontent.com/copier-org/copier-template-extensions/main/README.md) enables relative-path Jinja extensions (`extensions/mod.py:Class`) and `ContextHook` subclasses inside the template repository so authors avoid publishing separate PyPI extension packages. However, `ContextHook.hook()` runs on every Copier phase (`"prompt"`, `"render"`, `"tasks"`, `"migrate"` via `_copier_phase`, Copier `9.6+`) and per file, so hooks should be fast/cached and mutate `context` in place (`update = False` is recommended since `0.3.1` deprecated returning a new dict). Templates without custom Python extensions remain "safe" under Copier's `--trust` model; templates that use extensions, tasks, or migrations must treat them as an explicit trust boundary ([Copier Configuring Docs](https://raw.githubusercontent.com/copier-org/copier/master/docs/configuring.md)).
- **Write idempotent, stdlib-only migrations on the modern `command:` schema:** Copier `9.3.0+` deprecated the legacy `before:`/`after:` dictionary migration syntax (emitting `DeprecationWarning`) in favor of `command:`, optional PEP 440 `version:` (running iff `new_version >= declared_version > old_version`), `when:` (defaulting to `{{ _stage == "after" }}`), and `working_directory:` ([Copier Configuring Docs](https://raw.githubusercontent.com/copier-org/copier/master/docs/configuring.md)). Invoking scripts with `{{ _copier_python }}` and relying strictly on Python's standard library ensures migrations run inside Copier's isolated environment (`pipx`/`uvx`/Renovate) without requiring the generator package itself to be installed.
- **Name the answers template `{{ _copier_conf.answers_file }}.jinja` at template root and never edit answers by hand:** [Copier's configuration docs](https://raw.githubusercontent.com/copier-org/copier/master/docs/configuring.md) mandate `{{ _copier_conf.answers_file }}.jinja` at the template root (Copier `9.15.2` deprecated non-root placement) so users can customize `--answers-file` or compose multiple templates in one repo. Editing `.copier-answers.yml` manually corrupts the three-way baseline; answers should only change via `copier update --defaults --data ...` or `--vcs-ref=:current:` ([Copier Updating Docs](https://raw.githubusercontent.com/copier-org/copier/master/docs/updating.md)).
- **Pair inline merge conflicts with `--assume-in-merge` conflict guards and Renovate automation:** Because `copier update` writes Git-style `<<<<<<<` conflict markers without creating `.git/MERGE_HEAD`, [Copier's updating docs](https://raw.githubusercontent.com/copier-org/copier/master/docs/updating.md) explicitly recommend configuring `check-merge-conflict` with `args: [--assume-in-merge]`. For automated template updates via [Renovate's `copier` manager](https://raw.githubusercontent.com/renovatebot/renovate/main/lib/modules/manager/copier/readme.md), repositories need a self-hosted runner with `allowScripts: true` + `ignoreScripts: false` (hosted free Renovate apps block `--trust`), and `_src_path` must be a valid URL or Git SSH address (`gh:` shortcuts fail Renovate's schema validator in [`schema.ts`](https://raw.githubusercontent.com/renovatebot/renovate/main/lib/modules/manager/copier/schema.ts)).
- **Snapshot-test and lifecycle-test the generator continuously:** [Copier's FAQ](https://raw.githubusercontent.com/copier-org/copier/master/docs/faq.md) recommends snapshot testing committed renders across option combinations (either custom tooling or `copier-template-tester`), plus end-to-end upgrade tests across real historical release tags (`fetch-depth: 0` so tags exist locally, avoiding shallow clones).

### Authoritative Specifications, Standards & Frameworks

#### Tooling Specifications, Versions & Deprecations (Verified `2026-11-24`)

| Tool / Spec | Repo Pin / Usage | Latest Verified (`2026-11-24`) | Release Date | Deprecations / Key Spec Details |
| :--- | :--- | :--- | :--- | :--- |
| **[Copier (`copier`)](https://pypi.org/pypi/copier/json)** | `9.19.1` (`core.toml:30`, `uv.lock`), `>=9.19` (`pyproject.toml:57`), `_min_copier_version: "9.19"` (`copier.yml:7`) | **`9.19.1`** | `2026-10-13` | `9.3.0+` deprecates `before:`/`after:` `_migrations` syntax; `9.13.0` adds `copier check-update`; `9.15.0` adds `jinja2.StrictUndefined`; `9.15.2` deprecates non-root answers template; `9.17.0` adds `--ask`; `9.18.2` restricts `trust:` prefix chars to RFC 3986 §2.3 unreserved + `/`; `9.19.0` adds `ask: false`. |
| **[`copier-template-extensions`](https://pypi.org/pypi/copier-template-extensions/json)** | `0.3.4` (`core.toml:30`, `uv.lock`), `>=0.3.4` (`pyproject.toml:58`) | **`0.3.4`** | `2026-10-06` | Renamed from `copier-templates-extensions` in `0.3.2` (`2025-07-15`); `0.3.1` (`2025-03-10`) deprecated returning dicts from `ContextHook.hook()` (`update = False` in-place is preferred); `0.3.4` dropped Python 3.10 (`requires-python >=3.11`). |
| **[Jinja2 (`jinja2`)](https://pypi.org/pypi/jinja2/json)** | `>=3.1` (`pyproject.toml:59`), locked `3.1.6` (`uv.lock`) | **`3.1.6`** | `2025-03-05` | Template engine used by Copier (`StrictUndefined` supported via `_envops` in Copier `9.15.0+`). |
| **[Renovate `copier` manager](https://raw.githubusercontent.com/renovatebot/renovate/main/lib/modules/manager/copier/index.ts)** | `renovatebot/github-action` `v46.3.14` (`includes/ci.jinja:29`) | **`44.261.2`** (`renovate` npm) | `2026-11-24` | Matches `/(^|/)\.copier-answers(\..+)?\.ya?ml/`; uses `git-tags` datasource + `pep440` versioning; runs `copier update --skip-answered --defaults [--trust] --answers-file <basename> --vcs-ref <tag>` (`--trust` only when `allowScripts && !ignoreScripts`). |
| **[PEP 440](https://peps.python.org/pep-0440/)** | Template tags (`v0.1.0`..`v0.6.1`) & `_migrations` | Active Python Packaging Standard | — | Governs Copier's Git tag sorting, `_min_copier_version`, `_migrations` version thresholds, and Renovate's `pep440` versioning for `copier`. |
| **[Cookiecutter (`cookiecutter`)](https://pypi.org/pypi/cookiecutter/json)** | Alternative (not used) | **`2.7.1`** | `2026-03-04` | One-shot Jinja scaffolding from `cookiecutter.json`; no native update or migration engine. |
| **[Cruft (`cruft`)](https://pypi.org/pypi/cruft/json)** | Alternative (not used) | **`2.16.0`** | `2024-12-25` | Wraps Cookiecutter with `.cruft.json` and `git diff`/`patch` updates; no release since Dec 2024 (nearly 2 years as of Nov 2026). |
| **[`sp-repo-review`](https://pypi.org/pypi/sp-repo-review/json)** / **[`repo-review`](https://pypi.org/pypi/repo-review/json)** | Alternative / complement (not used) | **`2026.8.14`** / **`1.3.0`** | `2026-08-14` / `2026-10-23` | Declarative config-file linter (`pyproject.toml`, workflows, etc.) runnable via CLI, pre-commit, Actions, and Pyodide WebAssembly; does not render or merge files. |
| **[Projen (`projen`)](https://registry.npmjs.org/projen)** | Alternative (not used) | **`0.105.10`** | `2026-11-24` | JSII/TypeScript synthesis engine; requires Node.js `>=22.13.0`; overwrites read-only synthesized files rather than three-way merging. |
| **[`cargo-generate`](https://crates.io/api/v1/crates/cargo-generate)** | Alternative (not used) | **`0.26.0`** | `2026-10-30` | Rust-native Liquid template scaffolder; one-shot generation without Copier-style lifecycle updates or migrations. |
| **[`libcst`](https://pypi.org/pypi/libcst/json)** | Alternative for codemods (not used) | **`1.9.0`** | `2026-07-29` | Lossless Concrete Syntax Tree parser/codemod framework (heavier alternative to stdlib `ast` + byte-offset splicing in `codemods.py`). |

### Common Production Setups & Trade-Off Patterns

| Approach / Pattern | Strengths (Strongest Case For It) | Weaknesses / Failure Modes | Best Fit |
| :--- | :--- | :--- | :--- |
| **Copier + `copier-template-extensions` + `_migrations` (`markurtz/template`)** | First-class three-way merges on `copier update`, PEP 440 version-gated migrations, self-contained local extensions without extra PyPI packages, native Renovate `copier` manager integration. | Requires `--trust` (`unsafe=True`), needs `copier-template-extensions` injected alongside `copier` in user/CI/Renovate environments, shallow clones or manual `.copier-answers.yml` edits break updates. | Multi-stack living repository standards that evolve continuously after `copier copy`. |
| **Pure "safe" Copier template (no extensions, tasks, or migrations)** | Runs without `--trust` (`unsafe=False`), avoiding arbitrary code execution prompts and `--with` extension injection (`pyos-package-template`, `substrate`). | Cannot express complex cross-block graph logic, registry availability checks, or automated post-copy lockfile/bootstrap tasks or structural migrations. | Lightweight single-language templates where Jinja built-ins suffice. |
| **Cookiecutter + Cruft** | Massive Cookiecutter ecosystem; `.cruft.json` adds `cruft check` / `cruft update` over Cookiecutter templates. | `cruft` has seen no release since Dec 2024 (`2.16.0`); updates apply patches via `git diff`/`apply` (often leaving `.rej` files) rather than Copier's old-vs-new fresh render three-way merge; no native `_migrations`. | Legacy Cookiecutter ecosystems migrating slowly or unable to rewrite `cookiecutter.json`. |
| **`repo-review` / `sp-repo-review` (lint-only standard)** | Zero merge conflicts; audits existing/brownfield repos remotely (`gh:org/repo`) or in-browser (Pyodide Wasm) without modifying files. | Only reports missing/non-compliant config—does not scaffold, update, or migrate workflows, tasks, or boilerplate automatically. | Ecosystem-wide compliance auditing (often paired *with* a generator, as Scientific Python does). |
| **Projen (`.projenrc.ts` synthesis)** | Zero merge conflicts because synthesized files are read-only and overwritten deterministically from TypeScript/JSII classes. | Locks repositories into Node.js `>=22.13.0` + Projen DSL; custom edits to synthesized files are forbidden or overwritten unless modeled in Projen escapes. | AWS CDK / TypeScript-centric teams comfortable treating config files as compiled build artifacts. |
| **Self-hosting via `selfhost.py` overlay vs. `copier update` on self** | Deterministic single-commit check (`mise run self --check`) keeps the generator's own files in lockstep with uncommitted `HEAD` template edits without releasing a tag first. | Custom overlay code (`SELF_HOSTED`, `PROJECT_OWNED`, `MANAGED_LINE`) must stay aligned with `template/` changes; manual overlays can silently rot if replacements fail (caught by `ValueError`). | Generators that dogfood their own template in the same repository (`markurtz/template`). |
| **Brownfield `template:adopt` + `.rej` vs. manual re-scaffolding** | Infers answers from existing manifests, runs scripted path moves and mechanical AST codemods (`loguru` -> stdlib `logging`), writes `.copier-answers.yml` + `.rej` diffs in one branch. | Heuristic inference can miss newer block dependencies (e.g., `@hey-api/openapi-ts`), and `.rej` diffs still require human review before commit. | Existing repositories onboarding onto a Copier standard without losing git history. |

#### Open-Source Repository Benchmarks (Read Directly from Live Files on `2026-11-24`)

Six actively maintained open-source Copier template repositories were inspected directly from their live repository manifests, extensions, and migrations:

1. **[`pawamoy/copier-uv`](https://github.com/pawamoy/copier-uv)** (`copier.yml`, `extensions.py`, `migrations/docs_versioning.py`): Uses `_min_copier_version: "9.3"`, `_subdirectory: project`, `_templates_suffix: .jinja`, `_preserve_symlinks: true`, and `_skip_if_exists: [CHANGELOG.md]`. Loads `copier-template-extensions` (`FiltersAndGlobals` + `GitHubIDsforGiscusExtension(ContextHook)` with `update = False` and class-level caching of `gh api` lookups) and defines a modern `command:` stdlib migration (`{{ _copier_python }} {{ _copier_conf.src_path }}/migrations/docs_versioning.py`) without legacy `before:`/`after:` keys.
2. **[`scientific-python/cookie`](https://github.com/scientific-python/cookie)** (`copier.yml`, `helpers/extensions.py`, `pyproject.toml`) + **[`scientific-python/repo-review`](https://github.com/scientific-python/repo-review)** (`README.md`): Dual-supports Cookiecutter and Copier from one template tree using `_templates_suffix: ""`, `_subdirectory: "{{cookiecutter.project_name}}"`, `cog` to sync `copier.yml` from `cookiecutter.json`, and a `ContextHook` (`CookiecutterNamespace`) wrapping computed keys in a `SmartDict`. Paired with `sp-repo-review` for declarative compliance checks.
3. **[`Tecnativa/doodba-copier-template`](https://github.com/Tecnativa/doodba-copier-template)** (`copier.yml`, maintained by Copier's origin organization): Uses `_min_copier_version: "9"`, `_subdirectory: template`, `_templates_suffix: .jinja`, `_skip_if_exists` for project-owned add-on/dependency files, `_tasks: [invoke after-update, invoke develop]`, computed `when: False` lookup tables (`pg_per_odoo`), `secret: true` password prompts, `_copier_operation == 'update'` defaults, and 10 PEP 440 versioned `_migrations` (`v1.0.0` through `v9.6.0`, still on legacy `before:`/`after:` syntax invoking `invoke`).
4. **[`DiamondLightSource/python-copier-template`](https://github.com/DiamondLightSource/python-copier-template)** (`copier.yml`, `README.md`, `.github/workflows/ci.yml`): Uses `_subdirectory: "template"` with zero external Jinja extensions (relying strictly on Copier's built-in `regex_search` and `replace` filters), `when: false` derived variables (`repo_url`, `docs_url`, `sphinx`), and a versioned `_migrations` entry (`version: 2.0.0`) emitting interactive notices for PyPI trusted publishing transitions.
5. **[`pyOpenSci/pyos-package-template`](https://github.com/pyOpenSci/pyos-package-template)** (`copier.yml`, `README.md`): Uses `_subdirectory: "template"` and a progressive-disclosure `template_mode` (`minimal` / `full` / `custom`) gating follow-up questions with `when:`. Omits `_jinja_extensions`, `_tasks`, and `_migrations` completely so the template stays "safe" (no `--trust` needed), using Copier's built-in `strftime` filter for `year`.
6. **[`superlinear-ai/substrate`](https://github.com/superlinear-ai/substrate)** (`copier.yml`, `template/{{_copier_conf.answers_file}}.jinja`, `README.md`): Uses `_subdirectory: template` and Copier's exact `template/{{_copier_conf.answers_file}}.jinja` filename convention, keeping zero external Jinja extensions or tasks (remaining safe without `--trust`) and computing derived names via `when: false` questions.

### Failure Modes, Incidents & Empirical Evidence

- **Copier safe-template sandbox escapes, path traversals & trust bypasses (2025–2026 OSV advisories & Copier `CHANGELOG.md`):** Because templates can be run from untrusted repositories without `--trust` when they omit `_jinja_extensions`/`_tasks`/`_migrations`, Copier's "safe template" boundary has suffered seven CVEs across 2025–2026 (all patched by `9.15.2`, followed by further hardening in `9.17.1`–`9.19.0`):
  - **[`CVE-2025-55201` / `GHSA-3xw7-v6cj-5q8h`](https://osv.dev/vulnerability/GHSA-3xw7-v6cj-5q8h)** & **[`CVE-2025-55214` / `GHSA-p7q8-grrj-3m8w`](https://osv.dev/vulnerability/GHSA-p7q8-grrj-3m8w)** (fixed in `9.9.1`): Safe templates could read/write arbitrary filesystem paths outside the destination directory (including via `pathjoin` / `_copier_conf.sep`).
  - **[`CVE-2026-23968` / `GHSA-xjhm-gp88-8pfx`](https://osv.dev/vulnerability/GHSA-xjhm-gp88-8pfx)** & **[`CVE-2026-23986` / `GHSA-4fqp-r85r-hxqh`](https://osv.dev/vulnerability/GHSA-4fqp-r85r-hxqh)** (fixed in `9.11.2`): Symlink handling allowed safe templates to read arbitrary files outside the template root (`_preserve_symlinks: false`) or write outside the destination (`_preserve_symlinks: true`).
  - **[`CVE-2026-34726` / `GHSA-85v3-4m8g-hrh6`](https://osv.dev/vulnerability/GHSA-85v3-4m8g-hrh6)** & **[`CVE-2026-34730` / `GHSA-hgjq-p8cr-gg4h`](https://osv.dev/vulnerability/GHSA-hgjq-p8cr-gg4h)** (`2026-04-01`, fixed in `9.14.1`): `_subdirectory` parent traversal escaped the template root and `_external_data` allowed reading arbitrary local files without `--trust`.
  - **[`CVE-2026-53951` / `GHSA-9gmc-jqmh-3rvm`](https://osv.dev/vulnerability/GHSA-9gmc-jqmh-3rvm)** (`2026-08-19`, introduced `9.5.0`, fixed in `9.15.2`): Trust-prefix path traversal allowed untrusted templates to bypass `trust:` settings and execute `_tasks` unprompted; subsequent releases hardened Jinja finalizer YAML tags and path/settings object access (`9.17.1`), symlink `{% include %}` and config `!include` (`9.17.2`), encoded/ambiguous URL trust matching (`9.18.0` / `9.18.2`), and `git` argument injection (`9.19.0`).
- **Jinja2 sandbox breakouts (`CVE-2024-56201`, `CVE-2024-56326`, `CVE-2025-27516`):** Three Jinja2 CVEs (`GHSA-gmj6-6f8f-6699`, `GHSA-q2x7-8rv6-6q7h`, `GHSA-cpwx-vrp4-4pq7`, patched in `3.1.5` and `3.1.6` on `2025-03-05`) allowed escaping Jinja's sandbox via malicious filenames or indirect/attribute access to `str.format`.
- **Cookiecutter command injection (`CVE-2022-24065` / `GHSA-f4q6-9qm4-h8j4`):** Published `2022-06-09` (fixed in `2.1.1`), allowing OS command injection via crafted Mercurial `checkout` parameters.
- **Renovate runner environment leakage & `copier` manager constraints (`CVE-2026-76227` / `GHSA-8wc6-vgrq-x6cf` & manager source):** Published `2026-02-13` (fixed in `42.96.3` / `43.4.4`), Renovate child processes inherited full runner environment variables (reinforcing isolated `environment: bots` + minimal permissions in `renovate.yml`). In Renovate's live `copier` manager source:
  - [`schema.ts`](https://raw.githubusercontent.com/renovatebot/renovate/main/lib/modules/manager/copier/schema.ts) validates `_src_path` with `z.string().url().or(GitSshUrl)`, which **rejects `gh:owner/repo` shorthand** (`extract.spec.ts` confirms `notaurl` returns `null`).
  - [`containerbase/base` `src/cli/tools/index.ts`](https://raw.githubusercontent.com/containerbase/base/main/src/cli/tools/index.ts) registers `copier: 'pip'`, installing plain `copier` from PyPI without `copier-template-extensions`, causing templates using `copier_template_extensions` to fail during `RENOVATE_BINARY_SOURCE=install` unless pre-installed or injected.
- **Inline conflict commits & shallow-clone failures:** As documented in [Copier's updating docs](https://raw.githubusercontent.com/copier-org/copier/master/docs/updating.md) and [FAQ](https://raw.githubusercontent.com/copier-org/copier/master/docs/faq.md), Git's standard `check-merge-conflict` pre-commit hook only checks `.git/MERGE_HEAD` unless `--assume-in-merge` is set, and shallow clones omit release tags needed for `copier update` / upgrade testing.

### What Changed in the Last 12 Months (Nov 2025 – Nov 2026)

1. **Rapid Copier 9.11–9.19 hardening & ergonomics wave:** Between Jan 2026 and Oct 2026, Copier shipped `9.11.2` through `9.19.1`, patching six CVEs (`CVE-2026-23968`, `CVE-2026-23986`, `CVE-2026-34726`, `CVE-2026-34730`, `CVE-2026-53951`, plus `9.17.1`–`9.19.0` sandbox/trust/git fixes) and adding `copier check-update` (`9.13.0`), `jinja2.StrictUndefined` (`9.15.0`), worktree-based remote git caching (`9.16.0`), `--ask` (`9.17.0`), `ask: false` (`9.19.0`), and deprecating non-root answers templates (`9.15.2`).
2. **`copier-template-extensions` `0.3.4` (`2026-10-06`):** Dropped Python 3.10 (`>=3.11`), matching the generator's own `requires-python = ">=3.11"` floor and `copier-template-extensions>=0.3.4` constraint.
3. **Renovate `copier` manager & MRA interactions (`42.x`–`44.x`, 2026):** Renovate `42+` defaulted `minimumReleaseAgeBehaviour` to `timestamp-required` (stalling `git-tags` datasources like `copier` unless exempted—tracked in [T14](14-renovate-and-dependency-automation.md)) and patched child-process env leakage (`CVE-2026-76227`).

### Unverified Leads

- **Exact GitHub repository star counts and GitHub API `pushed_at` / release-tag timestamps for the 6 benchmark templates and `copier-org/copier`:** Unauthenticated requests to `api.github.com` returned HTTP `403` (rate limit) and `gh` CLI was not installed on `PATH`. Star counts are omitted; all versions, release dates, code, and CVEs in this brief were verified directly via PyPI JSON, npm registry, crates.io API, `api.osv.dev`, and `raw.githubusercontent.com`.
- **Live runtime test of `renovatebot/github-action` (`RENOVATE_BINARY_SOURCE=install`) against `gh:` vs `https://` `_src_path` and `copier-template-extensions`:** Not executed in CI during Stage A; behavior is established statically from Renovate's live `lib/modules/manager/copier/{extract,schema,artifacts}.ts` and `containerbase/base`'s `src/cli/tools/index.ts`.

### Verified Primary Sources & General References

All URLs below were fetched and verified on `2026-11-24`.

| Source / Spec | Type | URL | Accessed | Claim / Concept Supported |
| :--- | :--- | :--- | :--- | :--- |
| **Copier Configuring Docs** | Official Docs | <https://raw.githubusercontent.com/copier-org/copier/master/docs/configuring.md> | `2026-11-24` | `_migrations` format/deprecation, `StrictUndefined`, `{{ _copier_conf.answers_file }}.jinja`, `_skip_if_exists`, `_tasks`, `--trust`. |
| **Copier Updating Docs** | Official Docs | <https://raw.githubusercontent.com/copier-org/copier/master/docs/updating.md> | `2026-11-24` | 3-way merge algorithm, `--conflict inline`/`rej`, `check-merge-conflict --assume-in-merge`, `copier check-update`, never hand-edit answers. |
| **Copier Creating & Generating Docs** | Official Docs | <https://raw.githubusercontent.com/copier-org/copier/master/docs/creating.md> | `2026-11-24` | `_copier_answers`, `_copier_conf`, `_copier_python`, `_copier_phase`, `yield` loops, `jinja2-ansible-filters`. |
| **Copier Comparisons & FAQ Docs** | Official Docs | <https://raw.githubusercontent.com/copier-org/copier/master/docs/faq.md> | `2026-11-24` | `ask: false` locked values, shallow clone warning, snapshot testing (`copier-template-tester`), Copier vs Cookiecutter/Cruft. |
| **Copier Settings Docs** | Official Docs | <https://raw.githubusercontent.com/copier-org/copier/master/docs/settings.md> | `2026-11-24` | `settings.yml` `trust:` prefixes and RFC 3986 §2.3 URL confusion restrictions. |
| **Copier `CHANGELOG.md`** | Release Notes | <https://raw.githubusercontent.com/copier-org/copier/master/CHANGELOG.md> | `2026-11-24` | `v9.11.0`–`v9.19.1` release dates, features (`StrictUndefined`, `check-update`, `--ask`, `ask`), deprecations, and security fixes. |
| **`copier` PyPI Metadata** | Package Index | <https://pypi.org/pypi/copier/json> | `2026-11-24` | Latest `9.19.1` (`2026-10-13`), `requires_python >=3.10`. |
| **`copier-template-extensions` README & CHANGELOG** | Official Docs | <https://raw.githubusercontent.com/copier-org/copier-template-extensions/main/README.md> | `2026-11-24` | Relative-path loader, `ContextHook`, `_copier_phase`, `0.3.4` (`2026-10-06`), `0.3.1` deprecation of `update` return pattern. |
| **`copier-template-extensions` PyPI Metadata** | Package Index | <https://pypi.org/pypi/copier-template-extensions/json> | `2026-11-24` | Latest `0.3.4` (`2026-10-06`), `requires_python >=3.11`. |
| **`jinja2` PyPI Metadata** | Package Index | <https://pypi.org/pypi/jinja2/json> | `2026-11-24` | Latest `3.1.6` (`2025-03-05`). |
| **Renovate `copier` Manager Source & Docs** | Official Source | <https://raw.githubusercontent.com/renovatebot/renovate/main/lib/modules/manager/copier/artifacts.ts> | `2026-11-24` | `copier update --skip-answered --defaults [--trust]`, `allowScripts && !ignoreScripts`, `schema.ts` URL/SSH validation rejecting `gh:`. |
| **`containerbase/base` Tools Index** | Official Source | <https://raw.githubusercontent.com/containerbase/base/main/src/cli/tools/index.ts> | `2026-11-24` | `copier: 'pip'` installs plain `copier` from PyPI without `copier-template-extensions`. |
| **Alternative Tools Metadata (PyPI / npm / crates.io)** | Package Index | <https://pypi.org/pypi/cookiecutter/json> | `2026-11-24` | `cookiecutter` `2.7.1` (`2026-03-04`), `cruft` `2.16.0` (`2024-12-25`), `sp-repo-review` `2026.8.14`, `repo-review` `1.3.0`, `libcst` `1.9.0`, `projen` `0.105.10`, `cargo-generate` `0.26.0`, `renovate` `44.261.2`. |
| **OSV Vulnerability Database (`api.osv.dev`)** | Security Advisory | <https://osv.dev/vulnerability/GHSA-9gmc-jqmh-3rvm> | `2026-11-24` | Verified CVEs/GHSAs for `copier` (`CVE-2025-55201`, `CVE-2025-55214`, `CVE-2026-23968`, `CVE-2026-23986`, `CVE-2026-34726`, `CVE-2026-34730`, `CVE-2026-53951`), `jinja2`, `cookiecutter`, and `renovate` (`CVE-2026-76227`). |
| **PEP 440 — Version Identification** | Standard | <https://peps.python.org/pep-0440/> | `2026-11-24` | Canonical version ordering used by Copier tags and `_migrations`. |
| **Benchmark: `pawamoy/copier-uv`** | OSS Repo | <https://raw.githubusercontent.com/pawamoy/copier-uv/main/copier.yml> | `2026-11-24` | `extensions.py` (`FiltersAndGlobals`, `ContextHook`), modern `command:` stdlib migration (`migrations/docs_versioning.py`). |
| **Benchmark: `scientific-python/cookie` & `repo-review`** | OSS Repo | <https://raw.githubusercontent.com/scientific-python/cookie/main/copier.yml> | `2026-11-24` | Dual Cookiecutter/Copier `ContextHook` adapter + `sp-repo-review` declarative linting. |
| **Benchmark: `Tecnativa/doodba-copier-template`** | OSS Repo | <https://raw.githubusercontent.com/Tecnativa/doodba-copier-template/master/copier.yml> | `2026-11-24` | 10 PEP 440 versioned `_migrations`, `_skip_if_exists`, `_copier_operation == 'update'`, computed `when: False` tables. |
| **Benchmark: `DiamondLightSource/python-copier-template`** | OSS Repo | <https://raw.githubusercontent.com/DiamondLightSource/python-copier-template/main/copier.yml> | `2026-11-24` | Extension-free Copier template with `when: false` derived vars and `2.0.0` migration notices. |
| **Benchmark: `pyOpenSci/pyos-package-template`** | OSS Repo | <https://raw.githubusercontent.com/pyOpenSci/pyos-package-template/main/copier.yml> | `2026-11-24` | Safe Copier template with `template_mode` progressive disclosure and built-in `strftime`. |
| **Benchmark: `superlinear-ai/substrate`** | OSS Repo | <https://raw.githubusercontent.com/superlinear-ai/substrate/main/copier.yml> | `2026-11-24` | Safe template using `template/{{_copier_conf.answers_file}}.jinja` and `when: false` derived names. |

*(Additional primary URLs verified in the same session and available for Stage D inline linking: <https://pypi.org/pypi/cruft/json>, <https://pypi.org/pypi/sp-repo-review/json>, <https://pypi.org/pypi/repo-review/json>, <https://pypi.org/pypi/libcst/json>, <https://registry.npmjs.org/projen>, <https://crates.io/api/v1/crates/cargo-generate>, <https://raw.githubusercontent.com/renovatebot/renovate/main/lib/modules/manager/copier/extract.ts>, <https://raw.githubusercontent.com/renovatebot/renovate/main/lib/modules/manager/copier/schema.ts>, <https://raw.githubusercontent.com/pawamoy/copier-uv/main/extensions.py>, <https://raw.githubusercontent.com/pawamoy/copier-uv/main/migrations/docs_versioning.py>, <https://raw.githubusercontent.com/scientific-python/repo-review/main/README.md>.)*

## Stage B — Current Repository Audit & Gap Analysis *(Re-verified Live `2026-11-27`)*

> [!NOTE]
> An offline interactive One-Pager & Decision Space companion lives at `.renders/decision-34-copier-lifecycle-and-self-hosting.html` (`S1`–`S4`, `D1.1`–`D4.3`, `CONFLICTS` matrix). Every `G#`, `Q#`, and `D#.#` below maps 1:1 between this brief and that Decision Space.

### Cross-Task Drift & Live-Disk Deltas (`2026-11-24` → `2026-11-27`)

Between initial Stage A/B research (`2026-11-24`) and the `2026-11-27` live-disk re-audit, parallel completed tasks landed structural moves and Renovate refactors `[Observed · H]`:

- **`T01` / `T03` (Done `2026-11-25`) dotdir consolidation:** Moved `template/.pre-commit-config.yaml.jinja` → `template/.config/.pre-commit-config.yaml.jinja` and `template/.mise/tasks/template/` → `template/.config/mise/tasks/template/` (`selfhost.py:538` updated). Gaps `G3` (`:22`) and `G7` (`init.jinja:69-81`) remain open at those new paths.
- **`T14` (Done `2026-11-25`) dependency pipeline refactor:** Renamed `renovate.yml.jinja` → `template/.github/workflows/{% if (dependency_updater | default('renovate')) == 'renovate' %}dependencies.yml{% endif %}.jinja` (`.github/workflows/dependencies.yml`), bumped `copier` pin/floor to `9.19.1` (`copier.yml:7`, `pyproject.toml:57`, `blocks/core/tools.toml.jinja:30` `with = ["copier-template-extensions==0.3.4"]`), and added `minimumReleaseAge: None` + `ignoreScripts: false` for `copier` in `template/.config/mise/tasks/repo/gen.jinja:396-405`. Containerbase's lack of `copier-template-extensions` remained unresolved in `T14`, and `template/docs/DEVELOPING.md.jinja:133,145` still references old `renovate.yml` (`G9`).
- **`selfhost.py` multiline HTML header parity (`G8` narrowed):** `includes/managed.jinja:27-32` (`managed_html()`) emits the `Managed by markurtz/template` line unprefixed inside multiline `<!-- ... -->`, so `selfhost.py:135` (`MANAGED_LINE`) already syncs `.agents/skills/*/SKILL.md` to `its own render` `[Observed · H]`. Remaining `G8` defects: dead replacement (`selfhost.py:507-510`), no orphan scan for deleted managed files, and unguarded single-line `<!-- Managed by ... -->` headers.

### Audited Repository Artifacts

- **Copier configuration, extensions & includes:**
  - `copier.yml` (`_min_copier_version: "9.19.1"`, `_migrations`, `_tasks`, `_message_after_copy`, questions & validators)
  - `extensions/__init__.py`, `extensions/blocks.py` (`@cache load_blocks()`, in-place `BlocksContext.hook`), `extensions/fmt.py`, `extensions/names.py`, `extensions/versions.py`
  - `includes/managed.jinja`, `includes/links.jinja`, `includes/examples.jinja`, `includes/package_readme.jinja`, `includes/rust.jinja`, `includes/ci.jinja`
- **Generator tooling (`src/template_tools/`) & self-hosting configs:**
  - `src/template_tools/__main__.py`, `render.py`, `selfhost.py`, `adopt.py`, `codemods.py`, `defaults.py`, `snapshots.py`, `matrix.py`, `version.py`
  - `src/template_tools/migrations/run.py`, `src/template_tools/migrations/steps.py`
  - `.config/self.yml`, `.config/defaults.yml`, `.config/mise/conf.d/generator.toml`, `.copier-answers.yml`, `pyproject.toml`, `uv.lock`
- **Rendered templates, tasks & workflows:**
  - `template/.copier-answers.yml.jinja`
  - `template/.config/mise/tasks/template/{update,blocks,init}.jinja`, `template/.config/mise/tasks/template/{% if size != 'general' %}strip{% endif %}.jinja`
  - `template/.config/.pre-commit-config.yaml.jinja`, `.config/.pre-commit-config.yaml`
  - `template/.github/workflows/{% if (dependency_updater | default('renovate')) == 'renovate' %}dependencies.yml{% endif %}.jinja`, `template/.config/mise/tasks/repo/gen.jinja`, `.github/renovate.json5`, `.github/workflows/dependencies.yml`
  - `blocks/core/tools.toml.jinja`, `.config/mise/conf.d/core.toml`, `blocks/python/ci/functional.yml.jinja`, `.github/workflows/{ci,generator}.yml`
  - `mise.toml`, `README.md`, `template/docs/DEVELOPING.md.jinja`, `docs/guides/updates.md`, `docs/getting-started/{adopting,quickstart,installation}.md`, `docs/guides/troubleshooting.md`
- **Tests:**
  - `tests/unit/test_{selfhost,migrations,codemods,render,snapshots,blocks,names,versions}.py`
  - `tests/integration/test_{self_hosting,update,adopt,questions,render_structure,rendered_scripts}.py`
  - `tests/renders/test_template_lifecycle.py`

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup (`2026-11-27`) | Gap / Decision | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Copier, extensions & Jinja2 pins** `[Fact · H]` | Run patched Copier (`>=9.18.2`), `copier-template-extensions` (`0.3.4`), `jinja2` (`3.1.6`). | `copier.yml:7` sets `_min_copier_version: "9.19.1"`; `blocks/core/tools.toml.jinja:30` pins `"pypi:copier" = { version = "9.19.1", with = ["copier-template-extensions==0.3.4"] }`; `pyproject.toml:57-59` & `uv.lock` match. | **`S1` / `G10` (`D4.3`)** | Exact `==0.3.4` inside `with = [...]` prevents supply-chain drift but is invisible to Renovate's `mise` manager. |
| **Extension architecture & phase safety** `[Observed · H]` | Self-contained relative extensions (`extensions/<mod>.py:Class`); fast/cached `ContextHook`; in-place `hook()` mutation. | `extensions/` has 4 self-contained modules (`__init__.py:7-10`); `BlocksContext.hook` (`extensions/blocks.py:273-299`) mutates `context` in place using `@cache`-backed `load_blocks()` (`631-655`). | **`G12` (`D1.2`)** | Adding `_copier_phase` filtering is optional because `load_blocks()` is `@cache`-backed. |
| **Migrations (`_migrations`)** `[Fact · H]` | Modern `command:` + PEP 440 `version:` format (not deprecated `before:`/`after:`), stdlib-only scripts via `{{ _copier_python }}`. | `copier.yml:39-45` uses modern `command:` with `{{ _copier_python }}` invoking stdlib `src/template_tools/migrations/run.py` (`steps.py` covers `raise-pins` and `move-tests-python`). | **`S2` / `S3` / `G12`** | Future releases that bump `PIN_FLOORS` must add a new versioned `_migrations` entry so updates crossing the new tag re-trigger it. |
| **Answers file template & `StrictUndefined`** `[Fact · H]` | Name answers template `{{ _copier_conf.answers_file }}.jinja` at root (`v9.15.2`); enable `jinja2.StrictUndefined` (`v9.15.0`). | `template/.copier-answers.yml.jinja` hardcodes the default name; `copier.yml` omits `_envops` (unlike `defaults.py:86`). | **Minor (`G4` / `D2.2`, `G5` / `D2.3`)** | Dynamic filename unlocks `--answers-file`; `StrictUndefined` catches template typos immediately. |
| **Pre-commit conflict guard** `[Fact · H]` | Configure `check-merge-conflict` with `args: [--assume-in-merge]` (`docs/updating.md:62-75`). | `template/.config/.pre-commit-config.yaml.jinja:22` (and `.config/.pre-commit-config.yaml:22`) runs `check-merge-conflict` without `--assume-in-merge`. | **Minor (`G3` / `D3.2`)** | Without `--assume-in-merge`, `copier update --conflict inline` markers can slip past pre-commit hooks. |
| **Canonical template source URL & Renovate** `[Fact · H]` | Use full HTTPS or Git SSH `_src_path` compatible with both Copier and Renovate (`schema.ts` rejects `gh:`); ensure `copier-template-extensions` is available in Renovate runner. | `adopt.py:78` (`CANONICAL_SOURCE`), `__main__.py:139`, `README.md:91,100`, `quickstart.md:16,27`, `installation.md:46`, `troubleshooting.md:19` use `gh:markurtz/template`; `docs/guides/updates.md:18` misstates `_tasks` vs `postUpgradeTasks`; `DEVELOPING.md.jinja:133,145` still cites `renovate.yml`; containerbase lacks `copier-template-extensions`. | **Major (`G1` / `D2.1`, `G9` / `D4.2`)** | `gh:markurtz/template` breaks Renovate's `copier` manager extraction (`schema.ts` returns `null`); plain `copier` in containerbase breaks extension loading. |
| **Showcase adoption (`template:init`)** `[Observed · H]` | Fresh render from showcase must produce the same lockfiles and derived files (`NOTICE`, `mise.lock`) as `copier copy`. | `template/.config/mise/tasks/template/init.jinja:69-89` runs `mise run gen` *before* writing `uv.lock`/`Cargo.lock`/`pnpm-lock.yaml`, skips `mise lock`, and never re-runs `mise run repo:gen`. | **Major (`G7` / `D3.3`)** | Fresh repos initialized from a showcase start with stale `NOTICE` third-party lists and no `.config/mise/mise.lock`. |
| **Brownfield adoption (`template:adopt`)** `[Observed · H]` | Infer active blocks and codemod legacy patterns reliably across all current blocks. | `adopt.py:553-556` checks `"openapi-typescript"` / `"openapi-fetch"`, missing `@hey-api/openapi-ts` actually used in `template/.../client/package.json.jinja:18`. | **Minor (`G6` / `D4.1`)** | Adopting a repo using `@hey-api/openapi-ts` fails to auto-detect the `contract` block. |
| **Self-hosting (`selfhost.py`) & lifecycle CI tests** `[Observed · H]` | `mise run self` keeps all managed headers consistent and catches orphaned self-hosted files; CI runs historical upgrade tests with full tags (`fetch-depth: 0`). | `selfhost.py:507-510` holds dead replace, skips orphan scan, and misses single-line `<!-- Managed by -->` guard (`managed_html()` multiline is already synced via `:135`); `ci.yml:234-236` & `generator.yml:48-50` use shallow checkouts, causing `test_update_from_last_release` (`test_update.py:224-229`) to skip in CI. | **Major (`G2` / `D3.1`, `G8` / `D3.4`)** | CI skips real tag-to-HEAD upgrade tests, and deleted self-hosted files can linger unnoticed. |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

The ideal setup is a self-hosting Copier `9.19.1+` generator whose rendered repositories survive automated Renovate `copier update` pull requests, showcase initialization, and brownfield adoption with strict undefined-variable checking, conflict-safe pre-commit hooks, and full-tag upgrade verification in CI `[Observed · H]`.

- **HTTPS/SSH canonical source and root dynamic answers template:** Record an HTTPS `_src_path` (`https://github.com/markurtz/template`) so both Copier and Renovate's [`schema.ts`](https://raw.githubusercontent.com/renovatebot/renovate/main/lib/modules/manager/copier/schema.ts) resolve tags (`D2.1`), and name the template answers file `{{ _copier_conf.answers_file }}.jinja` at template root (`D2.2`) per [Copier Configuring Docs](https://raw.githubusercontent.com/copier-org/copier/master/docs/configuring.md) `[Fact · H]`.
- **Fail-fast Jinja rendering with fast, self-contained extensions:** Enable `jinja2.StrictUndefined` (`D2.3`, Copier `9.15.0+` in [`CHANGELOG.md`](https://raw.githubusercontent.com/copier-org/copier/master/CHANGELOG.md)) and keep `extensions/*.py` self-contained and `@cache`-backed (`D1.2`) per [`copier-template-extensions` README](https://raw.githubusercontent.com/copier-org/copier-template-extensions/main/README.md) `[Fact · H]`.
- **Idempotent stdlib migrations on modern `command:` syntax:** Use [PEP 440](https://peps.python.org/pep-0440/) `version:` + `command:` invoking `{{ _copier_python }}` (`S2`, `S3`), adding a new versioned entry whenever a new tool-pin floor or layout migration ships `[Fact · H]`.
- **Conflict-safe inline merges and Renovate runtime parity:** Pair `--conflict inline` with `check-merge-conflict` `args: [--assume-in-merge]` (`D3.2`) per [Copier Updating Docs](https://raw.githubusercontent.com/copier-org/copier/master/docs/updating.md), and keep docs + `dependencies.yml.jinja` aligned around copy-only `_tasks`, `postUpgradeTasks`, and `copier-template-extensions` (`D4.2`) per [`containerbase/base`](https://raw.githubusercontent.com/containerbase/base/main/src/cli/tools/index.ts) `[Fact · H]`.
- **Feature-complete onboarding across `copy`, `template:init`, and `template:adopt`:** Keep showcase initialization (`template:init`) in lockstep with `copier copy` by running `mise lock` and trailing `mise run repo:gen` for `NOTICE` (`D3.3`), and keep `template:adopt` heuristics aligned with `@hey-api/openapi-ts` (`D4.1`) `[Observed · H]`.
- **Lossless self-hosting and full-tag upgrade CI:** Add orphan detection + cleanup in `selfhost.py` (`D3.4`), keep `selfhost.py` Overlay + Seed over self-`copier update` (`D1.1`), and check out full Git tags (`fetch-depth: 0`) for upgrade tests (`D3.1`) per [Copier FAQ](https://raw.githubusercontent.com/copier-org/copier/master/docs/faq.md) `[Fact · H]`.

#### 2. Directory & File Structure: Current vs. Ideal

Conditional paths vary by `size`, `primary`, `dependency_updater`, and enabled blocks: `strip.jinja` renders only when `size != 'general'`; `dependencies.yml.jinja` renders when `dependency_updater == 'renovate'`; `packages/client/` renders only when `contract` is enabled; lockfiles follow enabled language blocks.

```text
Current Repo Setup (T34 Scope, Live 2026-11-27)
├── copier.yml                                        # [change - G5/D2.3, keep - G11/D2.4] _min 9.19.1, no StrictUndefined; prompts year
├── extensions/{blocks,fmt,names,versions}.py         # [keep - G12/D1.2] self-contained Jinja extensions + @cache BlocksContext
├── includes/{managed,links,examples,package_readme,rust,ci}.jinja  # [keep - G12] managed_html emits unprefixed line
├── blocks/core/tools.toml.jinja                      # [keep - G10/D4.3] pypi:copier 9.19.1 + with = ["copier-template-extensions==0.3.4"]
├── blocks/python/ci/functional.yml.jinja             # [keep - G2] python-test checkout uses fetch-depth: 1
├── template/
│   ├── .copier-answers.yml.jinja                     # [remove - G4/D2.2] hardcoded filename blocks --answers-file
│   ├── .config/.pre-commit-config.yaml.jinja         # [change - G3/D3.2, aligned - T01] check-merge-conflict lacks --assume-in-merge
│   ├── .github/workflows/...dependencies.yml.jinja   # [choice - G9/D4.2, aligned - T14] plain containerbase copier lacks extension loader
│   ├── docs/DEVELOPING.md.jinja                      # [change - G9/D4.2] lines 133,145 still cite old renovate.yml
│   └── .config/mise/tasks/template/                  # [aligned - T01]
│       ├── init.jinja                                # [change - G7/D3.3] skips mise lock and trailing repo:gen
│       └── {update,blocks,strip}.jinja               # [keep - G12] strip conditional on size != 'general'
├── src/template_tools/
│   ├── adopt.py                                      # [change - G1/D2.1, G6/D4.1] CANONICAL_SOURCE uses gh:; misses @hey-api/openapi-ts
│   ├── selfhost.py                                   # [change - G2/D3.1, G8/D3.4] dead replace (507-510), no orphan scan
│   ├── {__main__,codemods,defaults,matrix,render,snapshots,version}.py  # [change - G1/D2.1] __main__.py help text; rest [keep - G12/D1.3]
│   └── migrations/{run,steps}.py                     # [keep - S2/S3] stdlib-only v0.2.0 steps
├── .config/{self,defaults}.yml & .config/mise/conf.d/generator.toml  # [keep]
├── .agents/skills/*/SKILL.md                         # [aligned] already synced to "its own render" via managed_html()
├── .github/workflows/{ci,generator}.yml              # [change - G2/D3.1] shallow checkouts skip test_update_from_last_release
├── README.md & docs/getting-started/{quickstart,installation}.md  # [change - G1/D2.1] gh:markurtz/template examples
├── docs/guides/{troubleshooting,updates}.md          # [change - G1/D2.1, G9/D4.2] gh: shorthand & inaccurate Renovate _tasks claim
└── tests/{unit,integration,renders}/...              # [change - G1, G2, G6, G7, G8]
```

```text
Ideal Target Setup (T34 Scope, ★ Recommended)
├── copier.yml                                        # [change - G5/D2.3, keep - D2.4] adds _envops: StrictUndefined; keeps prompted year
├── extensions/{blocks,fmt,names,versions}.py         # [keep - D1.2] self-contained Jinja extensions + @cache BlocksContext
├── includes/{managed,links,examples,package_readme,rust,ci}.jinja  # [keep]
├── blocks/core/tools.toml.jinja                      # [keep - D4.3] copier 9.19.1 + ==0.3.4 exact pin
├── blocks/python/ci/functional.yml.jinja             # [keep] downstream repos stay shallow on python-test
├── template/
│   ├── {{ _copier_conf.answers_file }}.jinja         # [add - G4/D2.2] supports --answers-file and multi-template repos
│   ├── .config/.pre-commit-config.yaml.jinja         # [change - G3/D3.2] check-merge-conflict uses args: [--assume-in-merge]
│   ├── .github/workflows/...dependencies.yml.jinja   # [change - G9/D4.2] ensures copier-template-extensions is wired for copier updates
│   ├── docs/DEVELOPING.md.jinja                      # [change - G9/D4.2] references dependencies.yml accurately
│   └── .config/mise/tasks/template/
│       ├── init.jinja                                # [change - G7/D3.3] runs mise lock + trailing repo:gen after lockfiles
│       └── {update,blocks,strip}.jinja               # [keep] strip conditional on size != 'general'
├── src/template_tools/
│   ├── adopt.py                                      # [change - D2.1, D4.1] HTTPS CANONICAL_SOURCE + @hey-api/openapi-ts check
│   ├── selfhost.py                                   # [change - D3.1, D3.4] ci.yml fetch-depth: 0 overlay, orphan scan, drop dead replace
│   ├── {__main__,codemods,defaults,matrix,render,snapshots,version}.py  # [change - D2.1] HTTPS help text in __main__.py
│   └── migrations/{run,steps}.py                     # [keep - S2/S3] stdlib-only steps; new versioned entries for future floors
├── .config/{self,defaults}.yml & .config/mise/conf.d/generator.toml  # [keep]
├── .agents/skills/*/SKILL.md                         # [keep] synced by mise run self
├── .github/workflows/ci.yml                          # [change - G2/D3.1] full-tag fetch-depth: 0 runs test_update_from_last_release
├── README.md & docs/getting-started/{quickstart,installation}.md  # [change - D2.1] https://github.com/markurtz/template URLs
├── docs/guides/{troubleshooting,updates}.md          # [change - D2.1, D4.2] HTTPS URLs + accurate _tasks vs postUpgradeTasks prose
└── tests/{unit,integration,renders}/...              # [change - G1, G2, G6, G7, G8] updated assertions + regression tests
```

#### 3. Architecture & Execution Flows: Current vs. Ideal

##### Flow Pair 1 — Downstream Lifecycle: Onboarding, Lockfiles & Automated Updates

*Current (As-Is):*

```mermaid
flowchart LR
    copy["copier copy or template:adopt with gh shorthand"] --> answers["Hardcoded .copier-answers.yml with gh source G1 G4"]
    answers --> renovate["Renovate dependencies.yml rejects gh source G1 G9"]
    init["template:init from showcase"] --> earlygen["mise run gen before lockfiles, skips mise lock G7"]
    earlygen --> stale["Stale NOTICE and missing mise.lock G7"]
    update["copier update with inline conflicts"] --> hook["check-merge-conflict without assume-in-merge G3"]
```

*Ideal (Target):*

```mermaid
flowchart LR
    copy["copier copy, template:init D3.3, or template:adopt D2.1 D4.1"] --> answers["Dynamic answers template with HTTPS source D2.1 D2.2"]
    copy --> locks["Language lockfiles, mise lock, and trailing repo:gen D3.3"]
    answers --> renovate["Renovate dependencies.yml resolves tags cleanly D2.1 D4.2"]
    renovate --> post["Stdlib migrations and postUpgradeTasks mise run gen D4.2"]
    post --> hook["check-merge-conflict with assume-in-merge blocks bad commits D3.2"]
```

##### Flow Pair 2 — Generator Self-Hosting & Release-Upgrade Verification

*Current (As-Is):*

```mermaid
flowchart LR
    copier["copier.yml with default Undefined G5"] --> selfhost["selfhost.py keeps dead replace and skips orphan scan G8"]
    selfhost --> ci["ci.yml python-test checks out fetch-depth 1 G2"]
    ci --> skip["test_update_from_last_release skips silently in CI G2"]
```

*Ideal (Target):*

```mermaid
flowchart LR
    copier["copier.yml with StrictUndefined D2.3"] --> selfhost["selfhost.py drops dead replace and checks orphans D3.4"]
    selfhost --> check["mise run self --check and test_self_hosting pass"]
    ci["Generator CI checks out full tags with fetch-depth 0 D3.1"] --> upgrade["test_update_from_last_release verifies every tag to HEAD"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported / Feeds Into | Current -> Ideal Action | Gap / Decision |
| :--- | :--- | :--- | :--- | :--- |
| `copier.yml` | `Generator-only` | Feeds `copy`, `update`, `selfhost`, `test-int`, `test-renders` | Add `_envops` `StrictUndefined`; keep prompted `year` | `G5`, `G11`, `D2.3`, `D2.4` |
| `extensions/{blocks,fmt,names,versions}.py` | `Generator-only` | Loaded by `copier-template-extensions` (`@cache load_blocks()`); `tests/unit/` | Keep self-contained, `@cache`-backed helpers | `G12`, `D1.2` |
| `includes/*.jinja` | `Generator-only` | Shared macros (`managed_html`, `spdx`, `ci`, `examples`) | Keep as single source for headers, links, CI pins | `G12` |
| `template/{{ _copier_conf.answers_file }}.jinja` | `Template-managed` | Rendered to `.copier-answers.yml`; read by `copier update`, `template:blocks`, `init`, Renovate | `git mv` from `template/.copier-answers.yml.jinja` | `G4`, `D2.2` |
| `template/.config/.pre-commit-config.yaml.jinja` -> `.config/.pre-commit-config.yaml` | `Template-managed` via `self` *(Protected)* | Local `prek` / `pre-commit` hook gate (`hooks:run`) | Add `args: [--assume-in-merge]` to `check-merge-conflict` | `G3`, `D3.2` |
| `template/.config/mise/tasks/template/init.jinja` -> `.config/mise/tasks/template/init` | `Template-managed` via `self` *(Protected)* | Showcase onboarding flow; tested by `tests/integration/test_rendered_scripts.py` | Add `mise lock` (respecting `TEMPLATE_OFFLINE`) + trailing `repo:gen` | `G7`, `D3.3` |
| `template/.config/mise/tasks/template/{update,blocks,strip}.jinja` | `Template-managed` via `self` (`strip` if `size != 'general'`) | Downstream update, block toggle, and demo strip flows; `test_template_lifecycle.py` | Keep (`template:update` mirrors Renovate `--defaults`) | `G12` |
| `blocks/core/tools.toml.jinja` -> `.config/mise/conf.d/core.toml` | `Block-fragment` -> `Seed-once` downstream; `Template-managed` via `self` | Pins `pypi:copier` `9.19.1` + `with = ["copier-template-extensions==0.3.4"]` | Keep exact `==0.3.4` pin (or track via `custom.regex`) | `G10`, `D4.3` |
| `template/.github/workflows/...dependencies.yml.jinja` & `repo/gen.jinja` | `Template-managed` via `self` *(Protected)* -> `Derived` | Automated `copier` update PRs (`postUpgradeTasks: mise run --quiet gen`) | Wire `copier-template-extensions` for Renovate `copier` runs | `G9`, `D4.2`, `T14` |
| `blocks/python/ci/functional.yml.jinja` -> `.github/workflows/{ci,generator}.yml` | `Block-fragment` -> `Template-managed` / `Generator-only` *(Protected)* | Runs `python:test-int`, `test_update_from_last_release`, `test-renders`, `test-matrix` | Give generator `ci.yml` `python-test` `fetch-depth: 0` via overlay | `G2`, `D3.1` |
| `src/template_tools/selfhost.py` & `.config/self.yml` | `Generator-only` | Powers `mise run self` and `test_self_hosting.py`; `test_selfhost.py` | Add `ci.yml` depth overlay, orphan scan, drop dead replace, guard single-line HTML | `G2`, `G8`, `D1.1`, `D3.1`, `D3.4` |
| `src/template_tools/adopt.py` & `src/template_tools/codemods.py` | `Generator-only` | Powers `mise run template:adopt`; `test_adopt.py`, `test_codemods.py` | Switch `CANONICAL_SOURCE` to HTTPS; detect `@hey-api/openapi-ts` | `G1`, `G6`, `D1.3`, `D2.1`, `D4.1` |
| `src/template_tools/migrations/{run,steps}.py` | `Generator-only` | Invoked by Copier `_migrations` via `{{ _copier_python }}`; `test_migrations.py` | Keep stdlib-only; add new versioned entries for future floors | `S2`, `S3`, `G12` |
| `docs/guides/updates.md`, `template/docs/DEVELOPING.md.jinja`, `README.md`, `quickstart.md`, `installation.md`, `troubleshooting.md` | `Project-owned` / `Derived` / `Template-managed` | User & contributor update docs; `docs:links`, `docs:prose` | Replace `gh:` with HTTPS; fix `dependencies.yml` & `postUpgradeTasks` prose | `G1`, `G9`, `D2.1`, `D4.2` |
| `.agents/skills/*/SKILL.md` | `Template-managed` via `mise run self` *(Review)* | Local agent skill definitions; `agents-verify.yml`, `test_self_hosting.py` | Keep synced via `mise run self` (already matches self notice) | `G8`, `D3.4` |

#### 5. Transfer & Adoption Path for `markurtz/template`

- **Quick wins / low-risk alignments:** `D2.1` (`G1`: `CANONICAL_SOURCE` + CLI help + docs to `https://github.com/markurtz/template`), `D2.2` (`G4`: `git mv` of `template/.copier-answers.yml.jinja` to `template/{{ _copier_conf.answers_file }}.jinja`), `D4.1` (`G6`: `@hey-api/openapi-ts` detection in `adopt.py`), and `D3.4` (`G8`: `selfhost.py` cleanup + orphan scan). Zero snapshot churn and zero protected paths.
- **Structural / protected changes:** `D2.3` (`G5`: `StrictUndefined` in `copier.yml`), `D3.1` (`G2`: `fetch-depth: 0` in protected `.github/workflows/ci.yml`), `D3.2` (`G3`: `args: [--assume-in-merge]` in `template/.config/.pre-commit-config.yaml.jinja` -> protected `.config/.pre-commit-config.yaml`), `D3.3` (`G7`: `mise lock` + trailing `repo:gen` in `template/.config/mise/tasks/template/init.jinja` -> protected `.config/mise/tasks/**`), and `D4.2` (`G9`: docs fixes + optional protected `.github/workflows/dependencies.yml` wiring). Propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`.
- **Backwards compatibility & migration impact:** No new `_migrations` entry in `copier.yml` is required. `G3` and `G7` merge cleanly via normal `copier update`; `G4` renders the exact same `.copier-answers.yml` path by default; `G5` affects template render time only. Add a short `CHANGELOG.md` note explaining how `gh:markurtz/template` users can switch `_src_path` to `https://github.com/markurtz/template` via `copier update --defaults --vcs-ref=:current:` before enabling Renovate `copier`.
- **Cross-topic dependencies & boundaries:**
  - `T14` ([14-renovate-and-dependency-automation.md](14-renovate-and-dependency-automation.md), *Done `2026-11-25`*) refactored `renovate.yml` → `dependencies.yml` and added `copier` `minimumReleaseAge: None` in `repo/gen.jinja:396-405`, leaving containerbase's missing `copier-template-extensions` open (`D4.2`).
  - `T01` / `T03` (*Done `2026-11-25`*) relocated `.pre-commit-config.yaml` and `.mise/tasks/` under `.config/` and codified four-tier ownership.
  - `T10` ([10-ci-pipeline-and-pr-checks.md](10-ci-pipeline-and-pr-checks.md)) owns `ci.yml` stage topology (`G2`/`D3.1` touches only `python-test` depth on generator self-render); `T28` owns `.config/.pre-commit-config.yaml` broadly (`G3`/`D3.2` adds `--assume-in-merge`).

## Stage B — Reconciliation Decision *(Mandatory Sign-Off Gate)*

> [!IMPORTANT]
> Do not modify `template/`, `blocks/`, or write the final `docs/concepts/` essay until the interactive Decision Space picks (`.renders/decision-34-copier-lifecycle-and-self-hosting.html`) are submitted and approved.

### Derivations & Settled Rules (`S1`–`S4`, `R1`–`R12`)

- **Settled Defaults:** `S1` (patched Copier `9.19.1` / `0.3.4` / `3.1.6` floors `[Fact · H]`), `S2` (modern `command:` PEP 440 `_migrations` `[Fact · H]`), `S3` (stdlib-only `{{ _copier_python }}` migration scripts `[Observed · H]`), `S4` (`bash 3.2` compatibility + 4-tier ownership & `.config/agents.toml` `[protected]` boundaries `[Observed · H]`).
- **Design Rules mapped to Decision Cards:** `R1` (`selfhost.py` overlay engine + orphan scan → `D1.1`, `D3.4`), `R2` (inline `extensions/*.py` + `@cache` `BlocksContext` → `D1.2`), `R3` (stdlib `ast` codemods → `D1.3`), `R4` (HTTPS `_src_path` + Renovate `copier` runtime/docs parity → `D2.1`, `D4.2`), `R5` (root `{{ _copier_conf.answers_file }}.jinja` → `D2.2`), `R6` (`StrictUndefined` in `copier.yml` → `D2.3`), `R7` (freeze `year` via prompt or `ask: false` → `D2.4`), `R8` (`fetch-depth: 0` full-tag upgrade CI → `D3.1`), `R9` (`--conflict inline` + `--assume-in-merge` → `D3.2`), `R10` (`template:init` `mise lock` + trailing `repo:gen` → `D3.3`), `R11` (`@hey-api/openapi-ts` + legacy detection → `D4.1`), `R12` (pinned `with = ["copier-template-extensions==0.3.4"]` → `D4.3`).

### Disposition per Gap (`G1`–`G12` → `D1.1`–`D4.3`)

| Gap | Decision ID | Proposed Path Forward (★ Recommended) | Disposition | Rationale, Supporting Source & Flows | Cost (Adopt vs. Leave) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **G1** | `D2.1` | Change `CANONICAL_SOURCE` (`adopt.py:78`), CLI help (`__main__.py:139`), onboarding/update docs (`README.md:91,100`, `quickstart.md:16,27`, `installation.md:46`, `troubleshooting.md:19`), and tests (`test_rendered_scripts.py:641-642`) from `gh:markurtz/template` to `https://github.com/markurtz/template`. | `Adopt (Change System)` | Renovate's [`schema.ts`](https://raw.githubusercontent.com/renovatebot/renovate/main/lib/modules/manager/copier/schema.ts) validates `_src_path` as URL or Git SSH (`gh:` fails validation and breaks **Flow 1** automated PRs). `[Fact · H]` | **Adopt:** 7 file edits, 0 snapshot churn, 0 protected paths. **Leave:** Renovate `copier` manager silently ignores every `gh:` repo. |
| **G2** (`Q1`) | `D3.1` | Run `test_update_from_last_release` with full git tags in **Flow 2** CI by adding a `SELF_HOSTED[".github/workflows/ci.yml"]` `fetch_depth: 0` overlay on `python-test` in `selfhost.py` (or dedicated step in `generator.yml`). | `Adopt (Change System)` | [Copier FAQ](https://raw.githubusercontent.com/copier-org/copier/master/docs/faq.md) & `tests/integration/test_update.py:224-229` require `fetch-depth: 0` so release tags resolve in CI. `[Fact · H]` | **Adopt:** 1 overlay/workflow edit + `self` **[PROTECTED PATH: `.github/workflows/ci.yml` or `generator.yml`]**, 0 downstream churn. **Leave:** Upgrade test skips silently in CI. |
| **G3** | `D3.2` | Add `args: [--assume-in-merge]` to `check-merge-conflict` in `template/.config/.pre-commit-config.yaml.jinja:22`, then run `mise run self` and `mise run snapshots`. | `Adopt (Change System)` | [Copier Updating Docs](https://raw.githubusercontent.com/copier-org/copier/master/docs/updating.md) explicitly instructs setting `--assume-in-merge` for `--conflict inline`. `[Fact · H]` | **Adopt:** 1-line template edit + `self` + snapshots **[PROTECTED PATH via `self`: `.config/.pre-commit-config.yaml`]**. **Leave:** Inline markers slip past hooks. |
| **G4** | `D2.2` | Rename `template/.copier-answers.yml.jinja` to `template/{{ _copier_conf.answers_file }}.jinja`. | `Adopt (Change System)` | [Copier Configuring Docs](https://raw.githubusercontent.com/copier-org/copier/master/docs/configuring.md) & `v9.15.2` require root `{{ _copier_conf.answers_file }}.jinja`. `[Fact · H]` | **Adopt:** `git mv` of 1 file; 0 snapshot diff. **Leave:** `--answers-file` overrides silently omit the answers file. |
| **G5** (`Q4`) | `D2.3` | Add `_envops:\n  undefined: jinja2.StrictUndefined` to `copier.yml` and guard any unguarded variables surfaced by `mise run test-int`. | `Adopt (Change System)` | [Copier `9.15.0`](https://raw.githubusercontent.com/copier-org/copier/master/CHANGELOG.md) added `StrictUndefined`; `defaults.py:86` already enforces it. `[Fact · H]` | **Adopt:** 2-line `copier.yml` edit (+ guards if needed), 0 protected paths. **Leave:** Typos silently render empty strings. |
| **G6** | `D4.1` | Add `"@hey-api/openapi-ts"` alongside legacy names in `_app_blocks()` (`adopt.py:553-556`) and add a test case in `test_adopt.py`. | `Adopt (Change System)` | `packages/client/package.json.jinja:18` uses `@hey-api/openapi-ts`, not `openapi-typescript`. `[Observed · H]` | **Adopt:** 1-line fix + test case, 0 snapshot churn. **Leave:** `template:adopt` misses the `contract` block. |
| **G7** | `D3.3` | Update `template/.config/mise/tasks/template/init.jinja:69-89` to run `mise lock` (respecting `TEMPLATE_OFFLINE`) and re-run `mise run repo:gen` after lockfiles; add test coverage. | `Adopt (Change System)` | Mirrors `copier.yml:81-90` post-copy sequence (`NOTICE` reads lockfiles; `mise.lock` pins checksums). `[Observed · H]` | **Adopt:** ~8 lines + `self` + snapshots **[PROTECTED PATH via `self`: `.config/mise/**`]**. **Leave:** Incomplete `NOTICE` and missing `mise.lock`. |
| **G8** | `D3.4` | In `src/template_tools/selfhost.py`: add orphan scan for deleted managed files, drop dead replace (`lines 507-510`), and guard single-line `<!-- Managed by -->` in `MANAGED_LINE` (`test_selfhost.py`). | `Adopt (Change System)` | Live audit (`2026-11-27`) confirmed multiline `managed_html()` is already synced via `:135`; dead replace & missing orphan check remain. `[Observed · H]` | **Adopt:** Small `selfhost.py` + `test_selfhost.py` update, 0 protected paths. **Leave:** Dead code + orphan blind spot remain. |
| **G9** | `D4.2` | Fix `docs/guides/updates.md:18` (`_tasks` vs `postUpgradeTasks`) and `template/docs/DEVELOPING.md.jinja:133,145` (`renovate.yml` -> `dependencies.yml`), AND decide whether to wire `copier-template-extensions` in `dependencies.yml.jinja`. | `Adopt (Docs + Optional Workflow Fix)` | `copier.yml:47-94` gates `_tasks` on `copy`; [`containerbase/base`](https://raw.githubusercontent.com/containerbase/base/main/src/cli/tools/index.ts) installs plain `copier` without `copier-template-extensions`. `[Fact · H]` | **Adopt:** 2 doc fixes (+ optional `dependencies.yml.jinja` wiring **[PROTECTED PATH via `self`: `.github/workflows/dependencies.yml`]**). **Leave:** Misleading docs + broken Renovate `copier` runs. |
| **G10** (`Q2`) | `D4.3` | Keep `"pypi:copier" = { version = "9.19.1", with = ["copier-template-extensions==0.3.4"] }` in `blocks/core/tools.toml.jinja:30` unless choosing a `custom.regex` Renovate rule. | `Keep (Document Rationale)` | `copier-template-extensions` ships rarely (`0.3.1`–`0.3.4` over 4 years); exact pin protects supply chain. `[Observed · H]` | **Keep:** Zero churn; bumped alongside Copier floor updates. **Alternative:** Add `custom.regex` rule in `repo/gen.jinja`. |
| **G11** (`Q3`) | `D2.4` | Keep prompting `year` in `copier.yml:165-168` (or switch to Copier `9.19.0` `ask: false`). | `Keep (Document Rationale)` | Prompting `year` lets users specify an earlier publication year while freezing it in `.copier-answers.yml`. `[Observed · H]` | **Keep:** Zero churn. **Alternative:** `ask: false` trims 1 interactive prompt. |
| **G12** | `D1.1`–`D1.3` | Keep and document intentional architecture in Stage D: custom `selfhost.py` overlay (`D1.1`), `@cache` `BlocksContext` (`D1.2`), stdlib `ast` codemod (`D1.3`), modern `command:` `_migrations`, and `--defaults` parity in `template:update`. | `Keep (Document Rationale)` | Verified against `selfhost.py`, `extensions/blocks.py`, `codemods.py`, `Template.migration_tasks`, and Copier docs. `[Observed · H]` | **Keep:** Zero churn; preserves lightweight stdlib-only runtime. |

### Planned Stage C System Changes *(If Recommended Picks Are Approved)*

- [ ] **G1 / `D2.1`:** Replace `gh:markurtz/template` with `https://github.com/markurtz/template` in `adopt.py:78`, `__main__.py:139`, `README.md:91,100`, `docs/getting-started/{quickstart,installation}.md`, `docs/guides/troubleshooting.md`, and `tests/integration/{test_adopt,test_rendered_scripts}.py`.
- [ ] **G2 / `D3.1` `[PROTECTED PATH: .github/workflows/ci.yml or generator.yml]`:** Add `fetch-depth: 0` for the generator's `test_update_from_last_release` run.
- [ ] **G3 / `D3.2` `[PROTECTED PATH via self: .config/.pre-commit-config.yaml]`:** Add `args: [--assume-in-merge]` under `check-merge-conflict` in `template/.config/.pre-commit-config.yaml.jinja:22`.
- [ ] **G4 / `D2.2`:** Rename `template/.copier-answers.yml.jinja` to `template/{{ _copier_conf.answers_file }}.jinja`.
- [ ] **G5 / `D2.3`:** Add `_envops:\n  undefined: jinja2.StrictUndefined` to `copier.yml` and any needed `| default(...)` guards surfaced by `test-int`.
- [ ] **G6 / `D4.1`:** Add `"@hey-api/openapi-ts"` detection to `_app_blocks()` in `adopt.py:553-556` and test coverage in `test_adopt.py`.
- [ ] **G7 / `D3.3` `[PROTECTED PATH via self: .config/mise/**]`:** Add `mise lock` (guarded by `TEMPLATE_OFFLINE`) and trailing `mise run repo:gen` to `template/.config/mise/tasks/template/init.jinja` + `test_rendered_scripts.py`.
- [ ] **G8 / `D3.4`:** Remove dead replace (`selfhost.py:507-510`), add orphan scan + single-line HTML header guard in `selfhost.py`, and add unit tests in `test_selfhost.py`.
- [ ] **G9 / `D4.2` *(if Option A chosen, `[PROTECTED PATH via self: .github/workflows/dependencies.yml]`)*:** Fix `docs/guides/updates.md:18` and `template/docs/DEVELOPING.md.jinja:133,145`, and wire `copier-template-extensions` in `dependencies.yml.jinja`.
- [ ] Propagate via `mise run self`, `mise run gen`, `mise run format`, and `mise run snapshots`.
- [ ] Pass `mise run check`, `mise run self --check`, `mise run test-int`, `mise run docs:links`, and `mise run docs:prose`.

### Open Questions for Maintainer Review *(Interactive Cards in `.renders/decision-34-copier-lifecycle-and-self-hosting.html`)*

- **`Q1` (`G2` → `D3.1` — `fetch-depth: 0` placement in generator CI):** `A` ★ (`SELF_HOSTED` overlay on `ci.yml` `python-test`), `B` (dedicated step in `generator.yml`), `C` (global `fetch-depth: 0` for all Python repos), or `D` (keep shallow `Current`).
- **`Q2` (`G10` → `D4.3` — Tracking `copier-template-extensions==0.3.4` inside `with = [...]`):** `A` ★ `Current` (manual pinned bump with Copier floor), `B` (`custom.regex` Renovate manager in `repo/gen.jinja`), or `C` (relax to `>=0.3.4`).
- **`Q3` (`G11` → `D2.4` — `year` prompt in `copier.yml:165-168`):** `A` ★ `Current` (prompt interactively), `B` (`ask: false` locked default via Copier `9.19.0+`), or `C` (`when: false` unasked).
- **`Q4` (`G5` → `D2.3` — Undefined-variable policy in `copier.yml`):** `A` ★ (`jinja2.StrictUndefined`), `B` (`jinja2.ChainableUndefined`), or `C` `Current` (default `Undefined`).
- *(Plus full L1–L4 architecture, answers filename, merge hook, showcase init, selfhost cleanup, adopt heuristic, and Renovate/docs cards `D1.1`–`D4.3` in the interactive HTML Decision Space.)*

### Sign-Off Record

- **Decision Status:** `Pending` *(`Pending` | `Approved` | `Changes Requested`)*
- **Approved By:** Pending
- **Date:** Pending
- **Notes:** Pending maintainer submission of the `DECISIONS: T34` block from `.renders/decision-34-copier-lifecycle-and-self-hosting.html`.

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:** Pending Stage B approval
- **Checks Run:** Pending Stage B approval

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/architecture/copier-lifecycle-and-self-hosting.md` *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, `.config/vale/styles/config/vocabularies/Project/accept.txt`, [PRD](../docs-deep-dives-prd.md) status
- **Verification Results:**
  - [ ] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`)
  - [ ] `mise run format --check && mise run check`
  - [ ] `mise run docs:links && mise run docs:prose` (`0` Vale errors)
  - [ ] `mise run self --check` *(if Stage C modified templates/blocks)*

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
