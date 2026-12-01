<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Research & Reconciliation Brief: `T34` — Generator Internals: Extensions, Migrations & Self-Hosting

- **Task ID:** `T34` *(from [PRD Master Task Roster](../docs-deep-dives-prd.md))*
- **Target Doc:** `docs/concepts/architecture/copier-lifecycle-and-self-hosting.md`
- **Priority / Scope:** `P3` · `Gen`
- **Current Stage:** `Done` *(Stages A–D complete)*
- **Implementor:** Antigravity
- **Reviewer / Decision Sign-Off:** Approved (`2026-12-01`) — `D1.1:A, D1.2:B, D1.3:C, D2.1–D2.4:A, D3.1–D3.4:A, D4.1–D4.3:A, D5.1–D5.5:A` (`SETTLED_OVERRIDES: none`)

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

## Stage B — Current Repository Audit & Gap Analysis *(Re-verified Live `2026-12-01`)*

> [!NOTE]
> An offline interactive One-Pager & Decision Space companion lives at `.renders/decision-34-copier-lifecycle-and-self-hosting.html` (`S1`–`S4`, `D1.1`–`D5.5`, `CONFLICTS` matrix). Submitted picks `D1.1`–`D4.3` are pre-loaded; `L5` (`D5.1`–`D5.5`) captures five post-`T01`–`T45` and CI/CD confirmation points before Stage C/D begins.

### Cross-Task Drift & Live-Disk Deltas (`2026-11-24` → `2026-12-01`)

All `44` companion Phase 3 tasks (`T01`–`T33`, `T35`–`T45`) are now `Done`, alongside the zero-SaaS CI/CD refactor `[Observed · H]`:

- **`T01`–`T28` dotfile & hook consolidation:** `.pre-commit-config.yaml` moved back to the repo root (`template/.pre-commit-config.yaml.jinja:21`, `[protected]` in `.config/agents.toml:116`), where `prek` runs native hooks both locally and in CI (`ci.yml:88`). Gap `G3` (`args: [--assume-in-merge]`) remains open at line `21`. `template/.config/mise/tasks/template/` retains `G7` (`init.jinja:69-89`).
- **Zero-SaaS CI/CD & Renovate runtime refactor (`T09`–`T15`, `T14` Done):** All workflows now use zero-SaaS `bullfrogsec/bullfrog@v0.11.1`, `ubuntu-slim` gate/API jobs, and simplified `ci.yml` / `generator.yml` triggers. Crucially, `template/.github/workflows/{% if (dependency_updater | default('renovate')) == 'renovate' %}dependencies.yml{% endif %}.jinja:44-63` now runs `{{ ci.checkout() }}` + `{{ ci.setup(cache="read") }}` + **`RENOVATE_BINARY_SOURCE: global`** (so `copier` and `copier-template-extensions==0.3.4` are already on `PATH`!), and root `template/DEVELOPING.md.jinja:136,162` already references `dependencies.yml`. That resolves the workflow runtime risk inside `G9` — leaving only `docs/guides/updates.md:18,31-34` and `dependencies.yml.jinja:68`'s inline comment.
- **`ci.yml` `python-test` checkout depth (`G2` updated):** `blocks/python/ci/functional.yml.jinja:29` and `.github/workflows/ci.yml:330` now check out `fetch-depth: 2` (for PR `diff-cover`) rather than `fetch-depth: 1`, which still omits historical release tags (`v0.1.0`..`v0.6.1`) and still skips `test_update_from_last_release` (`tests/integration/test_update.py:224-229`) on CI runs.
- **`selfhost.py` multiline HTML headers & test coupling (`G8` narrowed):** `.agents/skills/*/SKILL.md` headers already sync via `MANAGED_LINE` (`selfhost.py:138`); note `tests/unit/test_selfhost.py:90-116` explicitly asserts `"contributors to the template project"` at lines `553-556`, so cleanup requires syncing that test with `selfhost.py`.
- **New `v0.7.0` migrations & `adopt.py` catches (`G13`–`G14`, New `2026-12-01`):**
  - `G13` (`D5.1`): `copier.yml:44-50` placed `migrate-pypi-pins` under `version: v0.2.0` instead of `version: v0.7.0`, so `v0.2.0`–`v0.6.1` repos upgrading to `v0.7.0` skip it; additionally `v0.6.1` `blocks/core/tools.toml.jinja` had `actionlint` (moved to `jactionlint = "2.6.0"` + `.config/jactionlint.yaml`) and lacked `"aqua:oxc-project/oxc/oxfmt" = "0.80.0"`.
  - `G14` (`D5.2`): `src/template_tools/adopt.py:111` (`LEGACY_PATHS`) still moves `.pre-commit-config.yaml` into `.config/.pre-commit-config.yaml` (now inverted) and misses retired paths from `T01`–`T45` (`.config/actionlint.yaml`, `.config/taplo.toml`, `docs/DEVELOPING.md`, `.github/workflows/renovate.yml`, `llms-full.txt`).
- **Scope confirmations for submitted picks (`G15`–`G16`, New `2026-12-01`):** `D1.2: B` (`_copier_phase` guard in `extensions/blocks.py` → confirm shape in `D5.3`), `D1.3: C` (report-only `loguru` checklist → confirm deleting vs slimming `codemods.py` in `D5.4`), and Stage D newcomer-first general essay framing (`D5.5`).

### Audited Repository Artifacts

- **Copier configuration, extensions & includes:**
  - `copier.yml` (`_min_copier_version: "9.19.1"`, `_migrations`, `_tasks`, `_message_after_copy`, questions & validators)
  - `extensions/__init__.py`, `extensions/blocks.py` (`@cache load_blocks()`, `BlocksContext.hook`), `extensions/fmt.py`, `extensions/names.py`, `extensions/versions.py`
  - `includes/managed.jinja`, `includes/links.jinja`, `includes/examples.jinja`, `includes/package_readme.jinja`, `includes/rust.jinja`, `includes/ci.jinja`
- **Generator tooling (`src/template_tools/`) & self-hosting configs:**
  - `src/template_tools/__main__.py`, `render.py`, `selfhost.py`, `adopt.py`, `codemods.py`, `defaults.py`, `snapshots.py`, `matrix.py`, `version.py`
  - `src/template_tools/migrations/run.py`, `src/template_tools/migrations/steps.py`
  - `.config/self.yml`, `.config/defaults.yml`, `.config/mise/conf.d/generator.toml`, `.copier-answers.yml`, `pyproject.toml`, `uv.lock`
- **Rendered templates, tasks & workflows:**
  - `template/.copier-answers.yml.jinja`, `template/.pre-commit-config.yaml.jinja`, `.pre-commit-config.yaml`
  - `template/.config/mise/tasks/template/{update,blocks,init}.jinja`, `template/.config/mise/tasks/template/{% if size != 'general' %}strip{% endif %}.jinja`
  - `template/.github/workflows/{% if (dependency_updater | default('renovate')) == 'renovate' %}dependencies.yml{% endif %}.jinja`, `template/.config/mise/tasks/repo/gen.jinja`, `.github/renovate.json5`, `.github/workflows/{ci,generator,dependencies}.yml`
  - `blocks/core/tools.toml.jinja`, `.config/mise/conf.d/core.toml`, `blocks/python/ci/functional.yml.jinja`
  - `README.md`, `template/DEVELOPING.md.jinja`, `docs/guides/{updates,troubleshooting}.md`, `docs/getting-started/{adopting,quickstart,installation}.md`, `docs/reference/cli.md`
- **Tests:**
  - `tests/unit/test_{selfhost,migrations,codemods,render,snapshots,blocks,names,versions}.py`
  - `tests/integration/test_{self_hosting,update,adopt,questions,render_structure,rendered_scripts}.py`
  - `tests/renders/test_template_lifecycle.py`

### Current Setup vs. Modern Best Practices

| Dimension | Modern Best Practice (Stage A) | Current Repo Setup (`2026-12-01`) | Gap / Decision | Trade-Offs |
| :--- | :--- | :--- | :--- | :--- |
| **Copier, extensions & Jinja2 pins** `[Fact · H]` | Run patched Copier (`>=9.18.2`), `copier-template-extensions` (`0.3.4`), `jinja2` (`3.1.6`). | `copier.yml:7` sets `_min_copier_version: "9.19.1"`; `blocks/core/tools.toml.jinja:31` pins `"pypi:copier" = { version = "9.19.1", with = ["copier-template-extensions==0.3.4"] }`; `pyproject.toml:57-59` & `uv.lock` match. | **`S1` / `G10` (`D4.3`)** | Exact `==0.3.4` inside `with = [...]` prevents supply-chain drift while remaining invisible to Renovate's `mise` manager. |
| **Extension architecture & phase safety** `[Observed · H]` | Self-contained relative extensions (`extensions/<mod>.py:Class`); fast/cached, phase-guarded `ContextHook`; in-place `hook()` mutation. | `extensions/blocks.py:273-299` mutates `context` in place via `@cache` `load_blocks()` (`631-655`), without `_copier_phase` short-circuiting. | **`G12` (`D1.2: B`, confirm `D5.3`)** | Guarding prompt/tasks/migrate phases avoids unnecessary key calculation cleanly. |
| **Migrations (`_migrations`) & `v0.7.0` pins** `[Fact · H]` | Modern `command:` + PEP 440 `version:` matching release boundaries; stdlib-only via `{{ _copier_python }}`. | `copier.yml:44-55` has `v0.2.0` (`raise-pins`, `move-tests-python`, **`migrate-pypi-pins`**) and `v0.7.0` (`migrate-taplo-to-tombi`); misses `actionlint -> jactionlint` & `oxfmt`. | **Major (`S2`, `S3`, `G13` / `D5.1`)** | `v0.2.0`–`v0.6.1` repos upgrading to `v0.7.0` skip `migrate-pypi-pins` unless moved to `v0.7.0`. |
| **Answers file template & `StrictUndefined`** `[Fact · H]` | Name answers template `{{ _copier_conf.answers_file }}.jinja` at root (`v9.15.2`); enable `jinja2.StrictUndefined` (`v9.15.0`). | `template/.copier-answers.yml.jinja` hardcodes the default name; `copier.yml` omits `_envops` (unlike `defaults.py:86`). | **Minor (`G4` / `D2.2`, `G5` / `D2.3`)** | Dynamic filename unlocks `--answers-file`; `StrictUndefined` catches unguarded vars across all 15 blocks. |
| **Pre-commit conflict guard** `[Fact · H]` | Configure `check-merge-conflict` with `args: [--assume-in-merge]` (`docs/updating.md`). | `template/.pre-commit-config.yaml.jinja:21` & `.pre-commit-config.yaml:21` run via `prek` without `--assume-in-merge`. | **Minor (`G3` / `D3.2`)** | Inline Copier conflict markers can slip past local/CI `prek` checks. |
| **Canonical URL & zero-SaaS Renovate parity** `[Fact · H]` | HTTPS/SSH `_src_path` (`schema.ts` rejects `gh:`); pinned extensions available on Renovate `PATH`; accurate docs. | `adopt.py:78`, `__main__.py:145`, `README.md:88,97`, `quickstart.md`, `installation.md`, `troubleshooting.md`, `cli.md:82` use `gh:`; `dependencies.yml.jinja:63` fixed (`global`), `updates.md:18,31-34` still stale. | **Major (`G1` / `D2.1`, `G9` / `D4.2`)** | `gh:` breaks Renovate's `copier` manager extraction across copied/adopted repos. |
| **Showcase `init` & brownfield `adopt`** `[Observed · H]` | Showcase `init` matches `copy`; `adopt` detects current packages, cleans retired `LEGACY_PATHS`, avoids unwanted source mutations. | `init.jinja:69-89` skips `mise lock` & trailing `repo:gen`; `adopt.py:557` misses `@hey-api/openapi-ts`, `:111` inverts `.pre-commit-config.yaml`, `codemods.py` rewrites `.py` files instead of report-only (`D1.3: C`). | **Major (`G6`, `G7`, `G14`, `D5.2`, `D5.4`)** | Fresh showcase repos lack `mise.lock` & complete `NOTICE`; adopted repos drop `contract` or move `.pre-commit-config.yaml` wrong. |
| **Self-hosting & CI upgrade tests** `[Observed · H]` | `selfhost.py` catches orphans cleanly; CI runs historical upgrade tests (`fetch-depth: 0`). | `selfhost.py` skips orphan scan & single-line HTML guard (`test_selfhost.py:90` couples to `553-556`); `ci.yml:330` uses `fetch-depth: 2` (`generator.yml:50` shallow), skipping `test_update_from_last_release`. | **Major (`G2` / `D3.1`, `G8` / `D3.4`)** | CI skips real tag-to-HEAD upgrade tests, and deleted managed files linger unnoticed. |

### Ideal vs. Current Blueprint & Adoption Map

#### 1. Research-to-Ideal Synthesis (What Good Looks Like)

The ideal setup is a self-hosting Copier `9.19.1+` generator whose rendered repositories survive automated zero-SaaS Renovate `copier update` PRs, showcase initialization, and non-destructive brownfield adoption with `StrictUndefined` checks, phase-guarded extensions, accurate `v0.7.0` migrations, conflict-safe hooks, and full-tag upgrade CI `[Observed · H]`.

- **HTTPS/SSH canonical source and root dynamic answers template:** Record `https://github.com/markurtz/template` (`D2.1`) for [`schema.ts`](https://raw.githubusercontent.com/renovatebot/renovate/main/lib/modules/manager/copier/schema.ts), and name `template/{{ _copier_conf.answers_file }}.jinja` at root (`D2.2`) per [Copier Configuring Docs](https://raw.githubusercontent.com/copier-org/copier/master/docs/configuring.md) `[Fact · H]`.
- **Fail-fast Jinja rendering with phase-aware cached extensions:** Enable `jinja2.StrictUndefined` (`D2.3`) and guard `BlocksContext.hook` cleanly on `_copier_phase` (`D1.2`, `D5.3`) over `@cache`-backed `load_blocks()` `[Fact · H]`.
- **Accurate PEP 440 `_migrations`:** Use [PEP 440](https://peps.python.org/pep-0440/) `version:` + `command:` invoking stdlib scripts via `{{ _copier_python }}`, ensuring every `v0.7.0` pin/layout migration sits under `v0.7.0` (`D5.1`) `[Observed · H]`.
- **Conflict-safe inline merges and zero-SaaS Renovate parity:** Pair `--conflict inline` with `check-merge-conflict --assume-in-merge` (`D3.2`) per [Copier Updating Docs](https://raw.githubusercontent.com/copier-org/copier/master/docs/updating.md), matching `dependencies.yml` (`RENOVATE_BINARY_SOURCE: global`) and clean docs (`D4.2`) `[Fact · H]`.
- **Parity across `copy`, `template:init`, and non-destructive `template:adopt`:** Run `mise lock` + trailing `repo:gen` in `init.jinja` (`D3.3`), detect `@hey-api/openapi-ts` (`D4.1`), sync `LEGACY_PATHS` (`D5.2`), and report `loguru` usage without mutating source files (`D1.3`, `D5.4`) `[Observed · H]`.
- **Lossless self-hosting, full-tag CI, and newcomer-first docs:** Add orphan detection in `selfhost.py` (`D3.4`), bump generator `ci.yml:330` `fetch-depth: 2` → `0` (`D3.1`) per [Copier FAQ](https://raw.githubusercontent.com/copier-org/copier/master/docs/faq.md), and publish a clean general-purpose Stage D essay (`D5.5`) `[Fact · H]`.

#### 2. Directory & File Structure: Current vs. Ideal

Conditional paths vary by `size`, `primary`, `dependency_updater`, and enabled blocks: `strip.jinja` renders when `size != 'general'`; `dependencies.yml.jinja` renders when `dependency_updater == 'renovate'`; `packages/client/` renders when `contract` is enabled.

```text
Current Repo Setup (T34 Scope, Live 2026-12-01)
├── copier.yml                                        # [change - G5/D2.3, G13/D5.1] missing StrictUndefined; pypi-pins in v0.2.0
├── extensions/blocks.py                              # [change - D1.2/D5.3] needs _copier_phase guard on BlocksContext
├── includes/*.jinja                                  # [keep - G12] managed_html emits unprefixed line
├── blocks/core/tools.toml.jinja                      # [keep - G10/D4.3] pypi:copier 9.19.1 + ==0.3.4
├── template/
│   ├── .copier-answers.yml.jinja                     # [remove - G4/D2.2] hardcoded filename
│   ├── .pre-commit-config.yaml.jinja                 # [change - G3/D3.2, aligned - root] lacks --assume-in-merge
│   ├── .github/workflows/...dependencies.yml.jinja   # [aligned - T14/CI] bullfrog + global mode; tidy line 68 comment [D4.2]
│   ├── DEVELOPING.md.jinja                           # [aligned] moved to root; already cites dependencies.yml
│   └── .config/mise/tasks/template/init.jinja        # [change - G7/D3.3] skips mise lock and trailing repo:gen
├── src/template_tools/
│   ├── adopt.py                                      # [change - G1/D2.1, G6/D4.1, G14/D5.2, D5.4] gh:, hey-api, LEGACY_PATHS, loguru scan
│   ├── codemods.py                                   # [remove/choice - D1.3/D5.4] AST rewriter superseded by report-only
│   ├── selfhost.py                                   # [change - D3.1, D3.4] overlay for ci.yml depth=0; orphan scan
│   └── migrations/{run,steps}.py                     # [change - G13/D5.1] add v0.7.0 tool migrations
├── .github/workflows/ci.yml                          # [change - G2/D3.1] python-test depth=2 skips test_update_from_last_release
├── README.md & docs/getting-started/{quickstart,installation,adopting}.md  # [change - D2.1, D5.4]
├── docs/guides/{troubleshooting,updates}.md          # [change - D2.1, D4.2] HTTPS + accurate _tasks/migrations prose
└── docs/reference/cli.md                             # [change - D2.1 via docs:gen]
```

```text
Ideal Target Setup (Aligned with T01–T45 + Submitted Picks + L5 ★)
├── copier.yml                                        # [change - D2.3, D5.1] StrictUndefined; move pypi-pins + v07 tools to v0.7.0
├── extensions/blocks.py                              # [change - D1.2, D5.3] _copier_phase not in (None, 'render') guard
├── includes/*.jinja                                  # [keep] single source for headers & macros
├── blocks/core/tools.toml.jinja                      # [keep - D4.3] exact ==0.3.4 pin
├── template/
│   ├── {{ _copier_conf.answers_file }}.jinja         # [add - D2.2] supports --answers-file and multi-template repos
│   ├── .pre-commit-config.yaml.jinja                 # [change - D3.2] args: [--assume-in-merge]
│   ├── .github/workflows/...dependencies.yml.jinja   # [change - D4.2] tidy line 68 comment (runtime already global + bullfrog)
│   ├── DEVELOPING.md.jinja                           # [keep] already aligned
│   └── .config/mise/tasks/template/init.jinja        # [change - D3.3] mise lock + trailing repo:gen after lockfiles
├── src/template_tools/
│   ├── adopt.py                                      # [change - D2.1, D4.1, D5.2, D5.4] HTTPS, hey-api, synced LEGACY_PATHS, read-only scan
│   ├── selfhost.py                                   # [change - D3.1, D3.4] ci.yml depth=0 overlay + orphan scan + clean test_selfhost
│   └── migrations/{run,steps}.py                     # [change - D5.1] v0.7.0 actionlint->jactionlint, oxfmt, floors
├── .github/workflows/ci.yml                          # [change - D3.1] generator python-test fetch-depth: 0
├── docs/concepts/architecture/copier-lifecycle-and-self-hosting.md  # [add - D5.5] newcomer-focused general architecture essay
└── docs/{guides,getting-started,reference}/...       # [change - D2.1, D4.2, D5.4] synced URLs & guides
```

#### 3. Architecture & Execution Flows: Current vs. Ideal

##### Flow Pair 1 — Downstream Lifecycle, Migrations & Automated Zero-SaaS CI

*Current (As-Is):*

```mermaid
flowchart LR
    copy["copy, init G7, or adopt G1 G6 G14"] --> answers["Hardcoded answers with gh shorthand G1 G4"]
    answers --> mig["v0.7.0 update skips pypi-pins and actionlint oxfmt G13"]
    mig --> dep["dependencies.yml runs global mise tools with bullfrog"]
    dep --> hook["root pre-commit hook misses inline markers G3"]
```

*Ideal (Target):*

```mermaid
flowchart LR
    copy["copy, init D3.3, or read-only adopt D4.1 D5.2 D5.4"] --> answers["Dynamic answers template with HTTPS source D2.1 D2.2"]
    answers --> mig["Complete v0.7.0 stdlib migrations run cleanly D5.1"]
    mig --> dep["Zero-SaaS dependencies.yml resolves HTTPS tags and postUpgrade D4.2"]
    dep --> hook["root pre-commit assume-in-merge blocks conflict commits D3.2"]
```

##### Flow Pair 2 — Generator Self-Hosting & CI Upgrade Verification

*Current (As-Is):*

```mermaid
flowchart LR
    copier["copier.yml default Undefined G5"] --> selfhost["selfhost.py skips orphan scan G8"]
    selfhost --> ci["ci.yml python-test uses fetch-depth 2 G2"]
    ci --> skip["test_update_from_last_release skips in CI G2"]
```

*Ideal (Target):*

```mermaid
flowchart LR
    copier["copier.yml StrictUndefined D2.3 + phase guard D5.3"] --> selfhost["selfhost.py enforces parity and flags orphans D3.4"]
    selfhost --> ci["Generator ci.yml python-test fetch-depth 0 D3.1"]
    ci --> pass["test_update_from_last_release verifies every tag to HEAD"]
```

#### 4. Desired Files, Ownership & Flow Support Matrix

| Artifact / Path | Ownership Tier & Source | Flow(s) Supported & Checks | Current -> Ideal Action | Gap / Card |
| :--- | :--- | :--- | :--- | :--- |
| `copier.yml` | `Generator-only` | Prompts, `_migrations`, `_tasks`; `test-int`, `test-renders` | Add `StrictUndefined`; move `migrate-pypi-pins` + `v07` step to `v0.7.0` | `G5`, `G13`, `D2.3`, `D5.1` |
| `extensions/blocks.py` | `Generator-only` | `ContextHook` + `@cache` helpers; `tests/unit/test_blocks.py` | Guard non-render `_copier_phase` cleanly | `G12`, `D1.2`, `D5.3` |
| `template/{{ _copier_conf.answers_file }}.jinja` | `Template-managed` | `.copier-answers.yml` contract; `copier update`, Renovate | `git mv` from hardcoded filename | `G4`, `D2.2` |
| `template/.pre-commit-config.yaml.jinja` -> `.pre-commit-config.yaml` | `Template-managed` via `self` *(Protected)* | `prek` local & CI `core-quality` (`ci.yml:88`) | Add `args: [--assume-in-merge]` | `G3`, `D3.2` |
| `template/.config/mise/tasks/template/init.jinja` -> `.config/mise/tasks/template/init` | `Template-managed` via `self` *(Protected)* | Showcase init; `test_rendered_scripts.py` | Add `mise lock` (guarded) + trailing `repo:gen` | `G7`, `D3.3` |
| `template/.github/workflows/...dependencies.yml.jinja` | `Template-managed` via `self` *(Protected)* | Automated zero-SaaS `bullfrog` + `global` Renovate `copier` PRs | Already global; optionally tidy line 68 comment | `G9`, `D4.2`, `T14` |
| `blocks/core/tools.toml.jinja` -> `.config/mise/conf.d/core.toml` | `Block-fragment` -> `Seed-once` (`self` in generator) | Pins `pypi:copier` `9.19.1` + `with = ["copier-template-extensions==0.3.4"]` | Keep exact `==0.3.4` pin | `G10`, `D4.3` |
| `blocks/python/ci/functional.yml.jinja` -> `.github/workflows/ci.yml` | `Block-fragment` -> `Template-managed` *(Protected)* | Runs `python-test` (`fetch-depth: 2` -> `0` on generator) | Generator `SELF_HOSTED` overlay `fetch-depth: 2` -> `0` | `G2`, `D3.1` |
| `src/template_tools/selfhost.py` | `Generator-only` | `mise run self`, `test_self_hosting.py`, `test_selfhost.py` | Add `ci.yml` overlay, orphan scan, clean 553-556/tests | `G2`, `G8`, `D1.1`, `D3.1`, `D3.4` |
| `src/template_tools/adopt.py` (& `codemods.py`) | `Generator-only` | `mise run template:adopt`; `test_adopt.py` | HTTPS URL, `@hey-api/openapi-ts`, `LEGACY_PATHS`, report-only `loguru` | `G1`, `G6`, `G14`, `D1.3`, `D2.1`, `D4.1`, `D5.2`, `D5.4` |
| `src/template_tools/migrations/{run,steps}.py` | `Generator-only` | Invoked by `_migrations` via `{{ _copier_python }}` | Keep stdlib-only; add `v0.7.0` tool migrations | `S2`, `S3`, `G13`, `D5.1` |
| `docs/concepts/architecture/copier-lifecycle-and-self-hosting.md` | `Generator-only` *(Stage D)* | Newcomer-focused architecture essay (`docs:links`, `docs:prose`) | Write general lifecycle overview & extension guide | `G16`, `D5.5` |
| `docs/guides/{updates,adopting}.md`, `README.md`, `quickstart.md`, `installation.md`, `troubleshooting.md`, `docs/reference/cli.md` | `Project-owned` / `Generated` | Onboarding, update, and CLI docs | HTTPS URLs, `v0.2`/`v0.7` migrations, report-only adopt | `G1`, `G9`, `D2.1`, `D4.2`, `D5.4` |

#### 5. Transfer & Adoption Path *(Pending 5 Confirmations in L5)*

- **Submitted & Ready (`D1.1`–`D4.3`):** `D1.1: A`, `D2.1: A`, `D2.2: A`, `D2.3: A`, `D2.4: A`, `D3.1: A`, `D3.2: A`, `D3.3: A`, `D3.4: A`, `D4.1: A`, `D4.2: A`, `D4.3: A`.
- **Confirmations Needed Before Stage C/D (`L5: D5.1–D5.5`):**
  1. `D5.1` (`G13`): Fix `v0.7.0` `_migrations` trigger (`migrate-pypi-pins` + `migrate-v07-tools` for `actionlint -> jactionlint` and `oxfmt`).
  2. `D5.2` (`G14`): Sync `adopt.py LEGACY_PATHS` (fix inverted `.pre-commit-config.yaml` move + add `T01`–`T45` retirals).
  3. `D5.3` (`D1.2: B`): Exact `_copier_phase not in (None, 'render')` guard in `extensions/blocks.py`.
  4. `D5.4` (`D1.3: C`): Delete `codemods.py` in favor of slim read-only `loguru` checklist inside `adopt.py` vs keeping `codemods.py` read-only.
  5. `D5.5` (`G16`): Newcomer-first general Stage D concept essay focusing on overall approach & extensibility rather than gap-analysis quirks.

## Stage B — Reconciliation Decision *(Confirmation Gate Before Stage C/D)*

> [!IMPORTANT]
> Initial `D1.1`–`D4.3` selections are recorded from Turn 1. Confirm `D5.1`–`D5.5` in `.renders/decision-34-copier-lifecycle-and-self-hosting.html` before modifying `template/`, `blocks/`, `src/`, or writing `docs/concepts/architecture/copier-lifecycle-and-self-hosting.md`.

### Disposition per Gap (`G1`–`G16` → `D1.1`–`D5.5`)

| Gap / Item | Card | Status (`2026-12-01`) | Path Forward & Confirmation Detail |
| :--- | :--- | :--- | :--- |
| **G1** | `D2.1` | Submitted `A` | Switch `CANONICAL_SOURCE`, CLI `--source` help, onboarding docs, `docs/reference/cli.md` (`docs:gen`), and tests to `https://github.com/markurtz/template`. |
| **G2** (`Q1`) | `D3.1` | Submitted `A` | Overlay `.github/workflows/ci.yml` (`python-test` `fetch-depth: 2` -> `0`) in `selfhost.py`; zero new CI jobs (`[PROTECTED]`). |
| **G3** | `D3.2` | Submitted `A` | Add `args: [--assume-in-merge]` in root `template/.pre-commit-config.yaml.jinja:21` (`[PROTECTED]`). |
| **G4** | `D2.2` | Submitted `A` | `git mv template/.copier-answers.yml.jinja template/{{ _copier_conf.answers_file }}.jinja`. |
| **G5** (`Q4`) | `D2.3` | Submitted `A` | Add `_envops: { undefined: jinja2.StrictUndefined }` in `copier.yml` and guard any unguarded vars surfaced across all 15 blocks. |
| **G6** | `D4.1` | Submitted `A` | Detect `@hey-api/openapi-ts` alongside legacy packages in `adopt.py:557`. |
| **G7** | `D3.3` | Submitted `A` | Add `mise lock` (respecting `TEMPLATE_OFFLINE`) + trailing `mise run repo:gen` to `template/.config/mise/tasks/template/init.jinja` (`[PROTECTED]`). |
| **G8** | `D3.4` | Submitted `A` | Add orphan detection + single-line HTML header guard in `selfhost.py` and reconcile `553-556` / `test_selfhost.py:90`. |
| **G9** | `D4.2` | Submitted `A` *(Narrowed)* | `dependencies.yml.jinja:63` (`global`) and `DEVELOPING.md.jinja` ALREADY fixed on disk; update `docs/guides/updates.md:18,31-34` + `dependencies.yml.jinja:68` comment. |
| **G10** (`Q2`) | `D4.3` | Submitted `A` (`Keep`) | Keep exact `with = ["copier-template-extensions==0.3.4"]` pin in `blocks/core/tools.toml.jinja:31`. |
| **G11** (`Q3`) | `D2.4` | Submitted `A` (`Keep`) | Keep prompting `year` in `copier.yml:175-178`. |
| **G12a** | `D1.1` | Submitted `A` (`Keep`) | Keep custom `selfhost.py` Overlay + Seed mechanism. |
| **G12b** (`G15a`) | `D1.2` / `D5.3` | Submitted `B` (`Confirm D5.3`) | Guard `BlocksContext.hook` on `_copier_phase` — confirm exact `not in (None, 'render')` shape in `D5.3`. |
| **G12c** (`G15b`) | `D1.3` / `D5.4` | Submitted `C` (`Confirm D5.4`) | Switch `template:adopt` `loguru` handling to report-only checklist — confirm removing vs slimming `codemods.py` in `D5.4`. |
| **G13** *(New)* | `D5.1` | **Confirm `A`/`B`/`C`** | Fix `migrate-pypi-pins` (`v0.2.0` -> `v0.7.0`) and optionally add `migrate-v07-tools` (`actionlint -> jactionlint`, `oxfmt`, floors). |
| **G14** *(New)* | `D5.2` | **Confirm `A`/`B`/`C`** | Sync `adopt.py LEGACY_PATHS` with `T01`–`T45` moves/retirals & fix inverted `.pre-commit-config.yaml` move. |
| **G16** *(New)* | `D5.5` | **Confirm `A`/`B`/`C`** | Author Stage D essay (`docs/concepts/architecture/copier-lifecycle-and-self-hosting.md`) for general newcomer understanding & reuse, not gap-analysis trivia. |

### Sign-Off Record

- **Decision Status:** `Approved` *(all 19 picks confirmed `2026-12-01`)*
- **Locked Picks (`2026-12-01`):** `D1.1: A`, `D1.2: B`, `D1.3: C`, `D2.1: A`, `D2.2: A`, `D2.3: A`, `D2.4: A`, `D3.1: A`, `D3.2: A`, `D3.3: A`, `D3.4: A`, `D4.1: A`, `D4.2: A`, `D4.3: A`, `D5.1: A`, `D5.2: A`, `D5.3: A`, `D5.4: A`, `D5.5: A` (`SETTLED_OVERRIDES: none`)

## Stage C–D Handoff Log

### Stage C — System Standardization

- **Applied:** All approved code, template, migration, self-hosting, adoption, and test updates across `copier.yml`, `extensions/blocks.py`, `src/template_tools/{selfhost,adopt,__main__,migrations/{steps,run}}.py` (deleted `codemods.py` + `test_codemods.py`), `template/{{ _copier_conf.answers_file }}.jinja`, `template/.pre-commit-config.yaml.jinja`, `template/.github/workflows/{% ... %}dependencies.yml{% ... %}.jinja`, and onboarding/guide docs; protected `template/.config/mise/tasks/template/init.jinja` + paired test hunk staged in `.renders/t34-protected-patches.patch` (`guard.py` protects `**/.config/mise/**`).
- **Checks Run:** Propagated via `self`, `gen`, `docs:gen`, `format`, `snapshots`; verified `unit` (`252 passed`), `self --check`, `check`, `test_self_hosting.py` + `test_docs_site.py` + `test_adopt.py` + `test_rendered_scripts.py` + `test_update.py` (`7379 passed, 282 skipped`), `TestSnapshots` (`4 passed, 58 skipped`), and `test_template_lifecycle.py` (pre-existing unrelated `template/SUPPORT.md.jinja` and `DEVELOPING.md` `MD041` failures noted outside T34).

### Stage D — Concept Doc Delivery

- **Doc Path:** `docs/concepts/architecture/copier-lifecycle-and-self-hosting.md` *(authored from [`.config/docs/doc-template.md`](../../.config/docs/doc-template.md), `technical` profile; newcomer-first general architecture framing)*
- **Shared File Updates:** `zensical.toml` (`nav`), `docs/concepts/index.md`, [PRD](../docs-deep-dives-prd.md) status (`T34` -> `Done`)
- **Verification Results:**
  - [x] Zero `<!-- TEMPLATE:` markers (`core:lint` `C7` guard) and portable Markdown (no `!!!`, `===`, `# (N)!`, or Mermaid `<br/>`)
  - [x] `mise run format --check && mise run check`
  - [x] `mise run docs:links && mise run docs:prose` (`0` Vale errors)
  - [x] `mise run self --check`

## See Also

- [Parallel-Worker Handoff Protocol](../worker-handoff.md) · [PRD: Deep-Dive Documentation](../docs-deep-dives-prd.md) · [Universal Doc Template](../../.config/docs/doc-template.md)
