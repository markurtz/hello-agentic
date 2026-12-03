<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# 03a File Catalogue

Every folder and file a render can contain, with the condition that renders it and its purpose. This appendix to [03 Rendered Repo Specification](03-rendered-repo.md) is a snapshot of `docs/schema/structure.json` (written by `mise run schema` from `template/`), which stays authoritative. Paths use the Python-primary layout; `<pkg>` is the import name, `<name>` the slug, `<web>` and `<rust>` the web and Rust block folders.

Columns: **Path** in the render; **Renders when** (always, or the block and answer conditions); **Reads** the answers the file's text uses beyond the project name; **Purpose**.

## 1. Folders

| Folder | Purpose |
| :-- | :-- |
| `.agents` | Provider-neutral agent assets: hooks and skills every provider shares |
| `.agents/hooks` | Agent hook scripts (guard risky commands, format edits, check before stop) |
| `.agents/skills` | Agent skills, one folder per skill with its SKILL.md; providers link here |
| `.agents/skills/add-example` | One agent skill: SKILL.md with its trigger description and steps |
| `.agents/skills/add-package` | One agent skill: SKILL.md with its trigger description and steps |
| `.agents/skills/adopt-hello-agentic-update` | One agent skill: SKILL.md with its trigger description and steps |
| `.agents/skills/api-db` | One agent skill: SKILL.md with its trigger description and steps |
| `.agents/skills/desktop` | One agent skill: SKILL.md with its trigger description and steps |
| `.agents/skills/fix-ci` | One agent skill: SKILL.md with its trigger description and steps |
| `.agents/skills/python` | One agent skill: SKILL.md with its trigger description and steps |
| `.agents/skills/release` | One agent skill: SKILL.md with its trigger description and steps |
| `.agents/skills/run-checks` | One agent skill: SKILL.md with its trigger description and steps |
| `.agents/skills/rust` | One agent skill: SKILL.md with its trigger description and steps |
| `.agents/skills/update-docs` | One agent skill: SKILL.md with its trigger description and steps |
| `.agents/skills/web` | One agent skill: SKILL.md with its trigger description and steps |
| `.agents/skills/write-tests` | One agent skill: SKILL.md with its trigger description and steps |
| `.config` | Every tool's config file, out of the root (linters, scanners, agents, community, blocks) |
| `.config/mise` | mise configuration fragments |
| `.config/mise/conf.d` | Tool pins and tasks per block, one file each; written once, then owned by Renovate's mise bumps |
| `.config/vale` | Vale prose-lint styles and the project vocabulary (docs block) |
| `.config/vale/styles` | Vale prose-lint styles and the project vocabulary (docs block) |
| `.config/vale/styles/config` | Vale prose-lint styles and the project vocabulary (docs block) |
| `.config/vale/styles/config/vocabularies` | Vale prose-lint styles and the project vocabulary (docs block) |
| `.config/vale/styles/config/vocabularies/Project` | Vale prose-lint styles and the project vocabulary (docs block) |
| `.devcontainer` | Dev container: image, features and setup command |
| `.github` | GitHub settings, templates, actions and workflows |
| `.github/ISSUE_TEMPLATE` | Issue forms: bug, feature, question and the agent task form |
| `.github/actions` | Composite actions the workflows share |
| `.github/actions/ci-failure` | One composite action (setup with mise, PR info, CI failure report) |
| `.github/actions/pr-info` | One composite action (setup with mise, PR info, CI failure report) |
| `.github/actions/setup` | One composite action (setup with mise, PR info, CI failure report) |
| `.github/workflows` | CI/CD pipelines (pr, main, nightly, weekly, release, security) and agent workflows |
| `.mise` | File tasks for mise |
| `.mise/tasks` | File tasks: one folder per block (block:verb), plus shared tasks |
| `.mise/tasks/agents` | One block's or one area's file tasks, run as <folder>:<task> |
| `.mise/tasks/core` | One block's or one area's file tasks, run as <folder>:<task> |
| `.mise/tasks/desktop` | One block's or one area's file tasks, run as <folder>:<task> |
| `.mise/tasks/docs` | One block's or one area's file tasks, run as <folder>:<task> |
| `.mise/tasks/examples` | One block's or one area's file tasks, run as <folder>:<task> |
| `.mise/tasks/node` | One block's or one area's file tasks, run as <folder>:<task> |
| `.mise/tasks/python` | One block's or one area's file tasks, run as <folder>:<task> |
| `.mise/tasks/release` | One block's or one area's file tasks, run as <folder>:<task> |
| `.mise/tasks/repo` | One block's or one area's file tasks, run as <folder>:<task> |
| `.mise/tasks/hello-agentic` | One block's or one area's file tasks, run as <folder>:<task> |
| `.vscode` | Recommended extensions and settings, merged from the enabled blocks |
| `<rust>` | The core Rust crate (crates/core, or the root in a Rust-first repo) |
| `<rust>/benches` | criterion benchmarks (benchmarks answer) |
| `<rust>/fuzz` | cargo-fuzz targets (fuzzing answer) |
| `<rust>/fuzz/fuzz_targets` | Fuzz targets |
| `<rust>/src` | Core crate source |
| `<rust>/tests` | Core crate integration tests |
| `<web>` | The web app (apps/web, or the root in a web-first repo): Next.js or Astro |
| `<web>/e2e` | Playwright end-to-end tests with axe accessibility checks |
| `<web>/src` | Web app source |
| `<web>/src/app` | Next.js app router pages (web_framework next) |
| `<web>/src/components` | Web app components and helpers |
| `<web>/src/lib` | Web app components and helpers |
| `<web>/src/pages` | Astro pages (web_framework astro) |
| `<web>/src/styles` | Astro global styles (web_framework astro) |
| `<web>/tests` | Vitest unit tests with Testing Library |
| `LICENSES` | License texts in REUSE layout |
| `apps` | Deployable applications (web, api, desktop) |
| `apps/api` | FastAPI service over the root package, shipped as its own image |
| `apps/api/migrations` | Alembic migrations, checked against the models (db block) |
| `apps/api/migrations/versions` | Alembic migrations, checked against the models (db block) |
| `apps/api/src` | The API package |
| `apps/api/src/<package_name>_api` | The API package |
| `apps/api/tests` | API tests |
| `apps/desktop` | Tauri desktop app around the web app's static build |
| `apps/desktop/src-tauri` | The desktop shell crate (its own Cargo workspace), icons and capabilities |
| `apps/desktop/src-tauri/capabilities` | The desktop shell crate (its own Cargo workspace), icons and capabilities |
| `apps/desktop/src-tauri/icons` | The desktop shell crate (its own Cargo workspace), icons and capabilities |
| `apps/desktop/src-tauri/src` | The desktop shell crate (its own Cargo workspace), icons and capabilities |
| `crates` | Rust crates other than the root one |
| `crates/cli` | Rust command line over the core crate (clap), released with dist |
| `crates/cli/src` | Rust command line over the core crate (clap), released with dist |
| `crates/cli/tests` | Rust command line over the core crate (clap), released with dist |
| `crates/python-ext` | Python binding of the core crate (PyO3 and maturin), with committed stubs |
| `crates/python-ext/python` | Python binding of the core crate (PyO3 and maturin), with committed stubs |
| `crates/python-ext/python/<package_name>_core` | Python binding of the core crate (PyO3 and maturin), with committed stubs |
| `crates/python-ext/python/<package_name>_core/_native` | Python binding of the core crate (PyO3 and maturin), with committed stubs |
| `crates/python-ext/src` | Python binding of the core crate (PyO3 and maturin), with committed stubs |
| `crates/python-ext/src/bin` | Python binding of the core crate (PyO3 and maturin), with committed stubs |
| `crates/python-ext/tests` | Python binding of the core crate (PyO3 and maturin), with committed stubs |
| `crates/wasm` | WebAssembly binding of the core crate (wasm-bindgen), published to npm |
| `crates/wasm/src` | WebAssembly binding of the core crate (wasm-bindgen), published to npm |
| `crates/wasm/tests` | WebAssembly binding of the core crate (wasm-bindgen), published to npm |
| `docs` | The Zensical docs site: getting started, guides, concepts, reference, project, community |
| `docs/.scripts` | Docs build macros (managed by the template) |
| `docs/assets` | Logos and images |
| `docs/blog` | The blog (docs_blog answer) |
| `docs/blog/posts` | The blog (docs_blog answer) |
| `docs/community` | Community pages; most include the root files |
| `docs/concepts` | Explanations of the ideas behind the project |
| `docs/deploy` | Deployment guide for the API (api block) |
| `docs/getting-started` | Installation and quickstart |
| `docs/guides` | Task-oriented how-to guides |
| `docs/project` | Changelog, roadmap, versioning, upgrade and security baseline |
| `docs/reference` | Reference pages; most are generated at build time |
| `examples` | Runnable examples, indexed by examples/manifest.toml and tested by mise run test-examples |
| `examples/cli-stats` | One example topic: README.md plus one entry point per surface |
| `examples/compare-texts` | One example topic: README.md plus one entry point per surface |
| `examples/compare-texts/python` | One surface (language) of a multi-surface example |
| `examples/explore-stats` | One example topic: README.md plus one entry point per surface |
| `examples/served-text` | One example topic: README.md plus one entry point per surface |
| `examples/served-text/data` | Example input data |
| `examples/served-text/python` | One surface (language) of a multi-surface example |
| `examples/text-stats` | One example topic: README.md plus one entry point per surface |
| `examples/text-stats/python` | One surface (language) of a multi-surface example |
| `examples/text-stats/rust` | One surface (language) of a multi-surface example |
| `examples/text-stats/rust/src` | One surface (language) of a multi-surface example |
| `examples/text-stats/ts` | One surface (language) of a multi-surface example |
| `examples/text-stats/web` | One surface (language) of a multi-surface example |
| `examples/top-words` | One example topic: README.md plus one entry point per surface |
| `examples/top-words/python` | One surface (language) of a multi-surface example |
| `examples/top-words/rust` | One surface (language) of a multi-surface example |
| `examples/top-words/rust/src` | One surface (language) of a multi-surface example |
| `examples/url-stats` | One example topic: README.md plus one entry point per surface |
| `examples/url-stats/python` | One surface (language) of a multi-surface example |
| `notebooks` | marimo notebooks, plain Python files run headless as integration tests |
| `packages` | Libraries other than the root package |
| `packages/client` | Typed TypeScript API client generated from apps/api/openapi.json |
| `packages/client/src` | Typed TypeScript API client generated from apps/api/openapi.json |
| `packages/client/tests` | Typed TypeScript API client generated from apps/api/openapi.json |
| `src` | The root Python package (src layout) |
| `src/<package_name>` | The import package |
| `tests` | Python tests, by tier |
| `tests/e2e` | End-to-end tests against the built wheel |
| `tests/integration` | Integration tests |
| `tests/unit` | Unit tests: fast, isolated |

## 2. Template Files

Grouped by top folder. A file whose name ends in `.jinja` in `template/` is rendered; the others copy verbatim (**Templated** column).

### 2.1 Root files

| Path | Renders when | Reads | Templated | Purpose |
| :-- | :-- | :-- | :-- | :-- |
| `.copier-answers.yml` | always |  | yes | The answers this repo was rendered with; `copier update` reads it (schema: copier-answers.schema.json) |
| `.dockerignore` | the `oci` block |  | yes | Keeps the image build context small and free of secrets |
| `.editorconfig` | always |  | yes | Editor basics: charset, line endings, indentation |
| `.env.example` | always |  | yes | Every environment variable the repo reads, with safe defaults; copy to .env |
| `.git-blame-ignore-revs` | always |  | yes | Formatting commits git blame skips |
| `.git_archival.txt` | always |  | yes | Version data for source archives (git archive), read by the version tooling |
| `.gitattributes` | always |  | yes | Line endings, diff drivers, generated-file and linguist markers |
| `.gitignore` | always |  | yes | Ignored files, sectioned; repo:gen appends each block's ignore list |
| `.npmrc` | the `node` block |  | yes | pnpm settings for the JavaScript workspace |
| `.pre-commit-config.yaml` | always |  | yes | Git hooks (run by prek): format and fast checks on commit |
| `.python-version` | the `python` block |  | yes | The Python version uv and mise use for development |
| `ACCESSIBILITY.md` | always |  | yes | Accessibility commitments and how to report a barrier |
| `ADOPTERS.md` | `roadmap` | `roadmap` | yes | Who uses the project (roadmap answer) |
| `AI_POLICY.md` | always |  | yes | Rules for AI-assisted contributions |
| `CHANGELOG.md` | always |  | yes | Release notes, written by the release tooling |
| `CITATION.cff` | always |  | yes | How to cite the project |
| `CODE_OF_CONDUCT.md` | always |  | yes | Contributor Covenant and how to report |
| `CONTRIBUTING.md` | always |  | yes | How to contribute: DCO, PR flow, review |
| `Cargo.toml` | the `rust` block |  | yes | The Cargo workspace (members, shared dependencies, lints, profiles) |
| `DEVELOPING.md` | always |  | yes | Developer guide: setup, verbs, layout, testing, releasing |
| `Dockerfile` | the `oci` block |  | yes | The root image on Docker Hardened Images |
| `GOVERNANCE.md` | always |  | yes | How decisions are made (governance_model) |
| `LICENSE` | always |  | no | Apache-2.0 license text |
| `MAINTAINERS.md` | always |  | yes | Maintainers, their areas and access |
| `NOTICE` | always |  | yes | Attribution notice, including the lockfiles' components |
| `README.md` | always |  | yes | Project front page |
| `REUSE.toml` | always |  | yes | Licensing for files that cannot carry an SPDX header |
| `ROADMAP.md` | `roadmap` | `roadmap` | yes | Planned work (roadmap answer) |
| `SECURITY.md` | always |  | yes | Supported versions and how to report a vulnerability |
| `SUPPORT.md` | always |  | yes | Where to get help |
| `compose.deploy.yaml` | the `oci` block |  | yes | Compose overrides for a deployment (published images, no source mounts) |
| `compose.override.yaml` | the `oci` block |  | yes | Compose overrides for local development |
| `compose.yaml` | the `oci` block |  | yes | Compose services: the app image and, with db, Postgres |
| `conftest.py` | the `python` block |  | yes | Root pytest configuration shared by the tests and the doc samples (Sybil) |
| `deny.toml` | the `rust` block |  | yes | cargo-deny policy: licenses, advisories, bans, sources |
| `mise.toml` | always |  | yes | Tool settings, env and the verb registry (mise run <verb>) |
| `package.json` | the `node` block and `web` is not at the root |  | yes | Root of the pnpm workspace: scripts and shared dev tools |
| `pnpm-workspace.yaml` | the `node` block |  | yes | pnpm workspace members and dependency catalogs |
| `pyproject.toml` | the `python` block |  | yes | The root Python package: metadata, dependencies, groups and every Python tool's settings |
| `rust-toolchain.toml` | the `rust` block |  | yes | The pinned Rust toolchain and components |
| `zensical.toml` | the `docs` block |  | yes | The docs site: navigation, theme, plugins |

### 2.2 `.agents/`

| Path | Renders when | Reads | Templated | Purpose |
| :-- | :-- | :-- | :-- | :-- |
| `.agents/hooks/check-before-stop.py` | always |  | yes | Agent hook: run ``mise run check:fast`` when an agent stops, and report (check_before_stop). |
| `.agents/hooks/format-edited.py` | always |  | yes | Agent hook: format the file an agent just edited (format_on_edit). |
| `.agents/hooks/guard.py` | always |  | yes | Agent hook: block agent writes to protected paths before they happen (guard). |
| `.agents/skills/README.md` | always |  | yes | What the skill does and when to use it, in one or two sentences. |
| `.agents/skills/add-example/SKILL.md` | always |  | yes | Add, change or retire a runnable example under examples/. Use when a task asks for an example or changes the public API an example uses. |
| `.agents/skills/add-package/SKILL.md` | always |  | yes | Add a block or package to the repository the supported way. Use when a task needs a new language, app or site. |
| `.agents/skills/adopt-hello-agentic-update/SKILL.md` | always |  | yes | Resolve a copier update from the template, including conflicts and migrations. Use on copier update pull requests. |
| `.agents/skills/api-db/SKILL.md` | the `api` block |  | yes | Conventions for the FastAPI service in apps/api/. Use when you change a route, a model. |
| `.agents/skills/desktop/SKILL.md` | the `desktop` block |  | yes | Conventions for the Tauri desktop app in apps/desktop/. Use when you change the desktop shell, its config or its capabilities. |
| `.agents/skills/fix-ci/SKILL.md` | always |  | yes | Diagnose and fix a failing CI job by reproducing it locally with the same mise task. Use when a pull request check or a ci-failure issue is red. |
| `.agents/skills/python/SKILL.md` | the `python` block |  | yes | Conventions for the Python package in src/<package_name>/ and its tests. Use when you change Python code, its settings or its dependencies. |
| `.agents/skills/release/SKILL.md` | always |  | yes | How releases work and what agents must never do during one. Use when a task mentions versions, tags, the changelog or publishing. |
| `.agents/skills/run-checks/SKILL.md` | always |  | yes | Run the repository's checks in the right order and read each tool's failures. Use before every commit and as the last step before opening a pull request. |
| `.agents/skills/rust/SKILL.md` | the `rust` block |  | yes | Conventions for the Cargo workspace and the MSRV. Use when you change Rust code or a Cargo.toml. |
| `.agents/skills/update-docs/SKILL.md` | always |  | yes | Update the documentation site and its generated pages. Use when behavior, settings or commands change. |
| `.agents/skills/web/SKILL.md` | the `web` block |  | yes | Conventions for the  web app. Use when you change the app, its components or its tests. |
| `.agents/skills/write-tests/SKILL.md` | always |  | yes | Add or change tests in the right tier, folder and pathway. Use whenever you change behavior. |

### 2.3 `.config/`

| Path | Renders when | Reads | Templated | Purpose |
| :-- | :-- | :-- | :-- | :-- |
| `.config/about.hbs` | the `rust` block |  | yes | cargo-about template for the Rust third-party license list |
| `.config/about.toml` | the `rust` block |  | yes | cargo-about: the Rust half of THIRD_PARTY_LICENSES.txt (release:notices). |
| `.config/actionlint.yaml` | always |  | yes | actionlint: GitHub Actions linter (mise run lint). |
| `.config/agents.toml` | always |  | yes | Agents: the single source for every agent file |
| `.config/agnix.toml` | always |  | yes | agnix: the agent-file linter agents-verify.yml runs, with its findings in code scanning. Options: <https://github.com/agent-sh/agnix> |
| `.config/blocks.toml` | always |  | yes | Enabled blocks, resolved for this repo. Input to `mise run gen`. |
| `.config/community.toml` | always |  | yes | Community: who maintains the project and the promises its policies make |
| `.config/cst.yaml` | the `oci` block |  | yes | container-structure-test: checks on the built image (mise run oci:test-e2e). |
| `.config/dclint.yaml` | the `oci` block |  | yes | dclint: compose file linter and formatter (mise run lint, mise run format). |
| `.config/gitleaks.toml` | always |  | yes | gitleaks: secret scanner (mise run security, and a prek hook on staged changes). |
| `.config/hadolint.yaml` | the `oci` block |  | yes | hadolint: Dockerfile linter (mise run lint). Docs: <https://github.com/hadolint/hadolint> |
| `.config/lychee.toml` | always |  | yes | lychee: link checker (mise run test-int). Options: <https://lychee.cli.rs/usage/config/> Results are cached in .lycheecache (gitignored) for a day. |
| `.config/mise/conf.d/api.toml` | the `api` block |  | yes | Tool pins and tasks of the api block, bumped by Renovate |
| `.config/mise/conf.d/cli.toml` | the `cli` block |  | yes | Tool pins and tasks of the cli block, bumped by Renovate |
| `.config/mise/conf.d/contract.toml` | the `contract` block |  | yes | Tool pins and tasks of the contract block, bumped by Renovate |
| `.config/mise/conf.d/core.toml` | always |  | yes | Tool pins and tasks of the core block, bumped by Renovate |
| `.config/mise/conf.d/db.toml` | the `db` block |  | yes | Tool pins and tasks of the db block, bumped by Renovate |
| `.config/mise/conf.d/desktop.toml` | the `desktop` block |  | yes | Tool pins and tasks of the desktop block, bumped by Renovate |
| `.config/mise/conf.d/docs.toml` | the `docs` block |  | yes | Tool pins and tasks of the docs block, bumped by Renovate |
| `.config/mise/conf.d/node.toml` | the `node` block |  | yes | Tool pins and tasks of the node block, bumped by Renovate |
| `.config/mise/conf.d/notebooks.toml` | the `notebooks` block |  | yes | Tool pins and tasks of the notebooks block, bumped by Renovate |
| `.config/mise/conf.d/oci.toml` | the `oci` block |  | yes | Tool pins and tasks of the oci block, bumped by Renovate |
| `.config/mise/conf.d/python-ext.toml` | the `python-ext` block |  | yes | Tool pins and tasks of the python-ext block, bumped by Renovate |
| `.config/mise/conf.d/python.toml` | the `python` block |  | yes | Tool pins and tasks of the python block, bumped by Renovate |
| `.config/mise/conf.d/rust.toml` | the `rust` block |  | yes | Tool pins and tasks of the rust block, bumped by Renovate |
| `.config/mise/conf.d/wasm.toml` | the `wasm` block |  | yes | Tool pins and tasks of the wasm block, bumped by Renovate |
| `.config/mise/conf.d/web.toml` | the `web` block |  | yes | Tool pins and tasks of the web block, bumped by Renovate |
| `.config/nextest.toml` | the `rust` block |  | yes | cargo-nextest reads this file from .config/ at the workspace root. |
| `.config/osv-scanner.toml` | always |  | yes | osv-scanner: dependency vulnerability scan over every lockfile (mise run security). |
| `.config/oxfmtrc.json` | the `node` block |  | yes | oxfmt formatter settings for the JavaScript and TypeScript files |
| `.config/oxlintrc.json` | the `node` block |  | yes | oxlint linter rules for the JavaScript and TypeScript files |
| `.config/readme.toml` | always |  | yes | README: the inputs of README.md's managed regions |
| `.config/rumdl.toml` | always |  | yes | rumdl: Markdown formatter and linter (mise run format / lint). Rules: <https://rumdl.dev/rules/> |
| `.config/taplo.toml` | always |  | yes | taplo: TOML formatter and schema linter (mise run format / lint). |
| `.config/trivy.yaml` | always |  | yes | trivy: config scanning for Dockerfiles, compose files and IaC (mise run security). |
| `.config/typos.toml` | always |  | yes | typos: spell checker for code and prose (mise run lint). |
| `.config/vale.ini` | the `docs` block |  | yes | Vale prose checks for `mise run docs:prose` (warnings only for now). |
| `.config/vale/styles/config/vocabularies/Project/accept.txt` | the `docs` block |  | yes | The project's own words Vale accepts; written once, then owned by the repo |
| `.config/yamlfmt.yaml` | always |  | yes | yamlfmt: YAML formatter (mise run format). |
| `.config/yamllint.yaml` | always |  | yes | yamllint: YAML linter (mise run lint). Formatting is yamlfmt's job, so the layout rules here agree with .config/yamlfmt.yaml. |
| `.config/zizmor.yml` | always |  | yes | zizmor: security audits for GitHub Actions workflows (mise run security). |

### 2.4 `.devcontainer/`

| Path | Renders when | Reads | Templated | Purpose |
| :-- | :-- | :-- | :-- | :-- |
| `.devcontainer/devcontainer.json` | always |  | yes | Dev container: image, features, extensions and the setup command |

### 2.5 `.github/`

| Path | Renders when | Reads | Templated | Purpose |
| :-- | :-- | :-- | :-- | :-- |
| `.github/FUNDING.yml` | `funding` | `funding` | yes | The Sponsor button on the repository page (the funding answer). |
| `.github/ISSUE_TEMPLATE/agent-task.yml` | always |  | yes | Agent-task form: a well-scoped task an AI coding agent can pick up. |
| `.github/ISSUE_TEMPLATE/bug_report.yml` | always |  | yes | Issue form: bug report |
| `.github/ISSUE_TEMPLATE/config.yml` | always |  | yes | Issue chooser: forms only, plus links for questions and private reports. |
| `.github/ISSUE_TEMPLATE/feature_request.yml` | always |  | yes | Issue form: feature request |
| `.github/ISSUE_TEMPLATE/question.yml` | not `github_discussions` | `github_discussions` | yes | Questions go here while GitHub Discussions is off (github_discussions = false). |
| `.github/PULL_REQUEST_TEMPLATE.md` | always |  | yes | Pull request template: summary, checks, DCO and AI disclosure |
| `.github/VULNERABILITY_REPORT.yml` | always |  | yes | The private vulnerability report form (issue form syntax). |
| `.github/actions/ci-failure/action.yml` | always |  | yes | Failure notice: one open `ci-failure` issue per workflow. A failed run opens it or adds a comment with the failed jobs; the next green run closes it. |
| `.github/actions/pr-info/action.yml` | always |  | yes | Trusted facts about the PR behind a finished pr.yml run, for workflow_run jobs (pr-report.yml, previews.yml). |
| `.github/actions/setup/action.yml` | always |  | yes | Every job's first step after checkout: installs the pinned tools with mise and restores the uv cache. |
| `.github/settings.toml` | always |  | yes | Repository settings as code |
| `.github/workflows/agent-bot-fix.md` | `agent_intake` has `bot_prs` | `agent_intake` | yes | agent-bot-fix: one attempt on a Renovate pull request (dependencies, mise pins, template updates) whose pr workflow failed, pushed to the bot's branch. |
| `.github/workflows/agent-changelog.md` | `always` `agent` `workflows` `ship` |  | yes | agent-changelog: when release-pr.yml opens or updates the release pull request (branch release/next), or a maintainer adds `agent:changelog` to it, the agent rewrites that release's CHANGELOG.md ... |
| `.github/workflows/agent-ci-fix.md` | `agent_intake` has `ci_failure` | `agent_intake` | yes | agent-ci-fix: one fix attempt as a draft pull request when a scheduled or main-branch workflow fails. |
| `.github/workflows/agent-health.md` | `agent_intake` has `health_report` | `agent_intake` | yes | agent-health: weekly, one issue summarizing the repository's health. |
| `.github/workflows/agent-issue.md` | `agent_intake` has `mention` or `agent_intake` has `label` | `agent_intake` | yes | agent-issue: implements an issue and opens a draft pull request. A maintainer starts it with . |
| `.github/workflows/agent-pr.md` | `agent_intake` has `mention` | `agent_intake` | yes | agent-pr: a maintainer's `/agent <request>` on a pull request pushes follow-up commits to that pull request's branch (same-repository pull requests only). |
| `.github/workflows/agent-review.md` | `agent_review` is not `never` | `agent_review` | yes | agent-review: inline review comments on a pull request, never an approval. |
| `.github/workflows/agent-triage.md` | `agent_intake` has `triage` | `agent_intake` | yes | agent-triage: daily, labels new issues and asks for missing information. |
| `.github/workflows/agents-verify.yml` | always |  | yes | The agent-ready check (README badge): in a bare Ubuntu container, follow AGENTS.md's setup section, run every documented verb and check the agent files are current (mise run agents:verify), and lint ... |
| `.github/workflows/ci.yml` | always |  | yes | The stage pipeline, called by pr, main and nightly so every event runs the same jobs. |
| `.github/workflows/copilot-setup-steps.yml` | `providers` has `copilot` | `providers` | yes | The Copilot cloud agent's environment: GitHub runs this job's steps before the agent starts, so it works on a set-up repo. |
| `.github/workflows/main.yml` | always |  | yes | After each merge to main: the full stage set once, then the /dev/ docs. |
| `.github/workflows/maintenance.yml` | always |  | yes | Maintenance automation: cleanup when a PR closes and daily, stale issues and PRs, and the yearly policy review. |
| `.github/workflows/nightly.yml` | always |  | yes | Nightly: the full stage set and a full-history secret scan, skipped when main has not changed since the last successful nightly. |
| `.github/workflows/pr-report.yml` | always |  | yes | PR report: after each pr.yml run, labels the PR by path, labels protected-path changes needs-human and upserts one report comment. |
| `.github/workflows/pr-title.yml` | always |  | yes | PR title check on every title edit, apart from pr.yml so an edit never restarts (or cancels) the stage pipeline. |
| `.github/workflows/pr.yml` | always |  | yes | PR pipeline: the PR checks (title included) plus the stage pipeline in ci.yml, then `ci-ok`, the only required check. |
| `.github/workflows/previews.yml` | the `docs` block and `pages` | `pages` | yes | Docs previews: after a green pr.yml run on a same-repo PR by a person, publishes the built site at /pr-<n>/ on gh-pages and the web app at /pr-<n>/app/, then scores the app with Lighthouse CI. |
| `.github/workflows/release-manual.yml` | always |  | yes | Interim release path: the owner enters a version, the job checks that CHANGELOG.md has its section, and tags main with the bots app token, which starts release.yml. |
| `.github/workflows/release-pr.yml` | always |  | yes | Release PR: keeps one `release: vX.Y.Z` PR up to date from the Conventional Commits since the last tag, and pushes the tag when that PR merges. |
| `.github/workflows/release.yml` | always |  | yes | Release: verify, build, one owner approval in the `release` environment, then the package registries, a draft GitHub release with assets and attestations, published at the end (works with immutable ... |
| `.github/workflows/renovate.yml` | always |  | yes | Renovate, run here on GitHub's runners with the bots app token: no hosted app, no new account and no personal token. |
| `.github/workflows/security.yml` | always |  | yes | Security: CodeQL for the workflows, OpenSSF Scorecard, and the core security verb (zizmor online, gitleaks over the full history) on main and weekly. |
| `.github/workflows/weekly.yml` | always |  | yes | Weekly: each swap tool through its verb, the full link check (root Markdown without the cache, plus the built site's external links with the docs block), the fuzz targets (rust block with fuzzing), ... |

### 2.6 `.mise/`

| Path | Renders when | Reads | Templated | Purpose |
| :-- | :-- | :-- | :-- | :-- |
| `.mise/tasks/agents/compile` | always |  | yes | Compile the agent workflows (.github/workflows/agent-*.md) into their .lock.yml files with gh-aw (--check: fail when one was stale) |
| `.mise/tasks/agents/gen` | always |  | yes | Generate AGENTS.md, the agent provider files, docs/community/agents/ and DEVELOPING.md's tables (--check: fail on drift) |
| `.mise/tasks/agents/hook` | always |  | yes | Run an agent hook: every provider's hook line is `mise run agents:hook <name>` |
| `.mise/tasks/agents/links` | always |  | yes | Replace skills links that git checked out as plain files with local copies git ignores |
| `.mise/tasks/agents/verify` | always |  | yes | Check the repo is agent-ready: CONTRIBUTING's setup without prompts in under 5 minutes, every documented verb passes, agent files current |
| `.mise/tasks/core/_lib.sh` | always |  | yes | Shared helpers for the core file tasks. Sourced, never run: mise only runs executable files, and this one is not. |
| `.mise/tasks/core/coverage-baseline` | the `python` block or the `rust` block |  | yes | Compare coverage/<block>.json with .coverage-baseline.json (--write: record it as the new baseline) |
| `.mise/tasks/core/format` | always |  | yes | Format Markdown, YAML, TOML and shell files (--check only reports) |
| `.mise/tasks/core/lint` | always |  | yes | Lint Markdown, YAML, TOML, shell, spelling, workflows, license headers, the READMEs and local links |
| `.mise/tasks/core/readme` | always |  | yes | Check the READMEs against the README standard: publish-safe links, tagline parity and the length budget |
| `.mise/tasks/core/security` | always |  | yes | Scan for secrets, vulnerable dependencies, risky configs and workflow issues |
| `.mise/tasks/core/test-int` | always |  | yes | Check every link in the Markdown files, external ones included (LINKS_OFFLINE=1 checks local links only) |
| `.mise/tasks/desktop/_cargo.sh` | the `desktop` block |  | yes | Sourced by the desktop tasks, never run. Sets cargo_args for the desktop crate's own workspace: its manifest, and --locked once its Cargo.lock exists (a fresh render writes the lockfile on its first ... |
| `.mise/tasks/docs/_pages.sh` | the `docs` block |  | yes | Shared helpers for the gh-pages tasks. Sourced, never run. Bash 3.2 compatible. |
| `.mise/tasks/docs/gen` | the `docs` block |  | yes | Write the generated docs pages (reference, packages, examples) before a build; never committed |
| `.mise/tasks/docs/preview` | the `docs` block |  | yes | Publish the built site as a PR preview at /pr-<number>/ on gh-pages (--push publishes it) |
| `.mise/tasks/docs/prune` | the `docs` block |  | yes | Remove PR previews from gh-pages: one PR's (--pr), closed PRs' (--open) or stale ones (--days); --push publishes |
| `.mise/tasks/example` | always |  | yes | Run one example from examples/manifest.toml, starting its services first |
| `.mise/tasks/examples/_examples.py` | always |  | yes | The examples manifest and runner, shared by ``examples:gen``, ``example`` and ``test-examples``. |
| `.mise/tasks/examples/gen` | always |  | yes | Check examples/manifest.toml against the folders and write the examples/README.md index (--check: fail on drift) |
| `.mise/tasks/node/format` | the `node` block |  | yes | Format JavaScript, TypeScript and package JSON files with oxfmt (--check only reports) |
| `.mise/tasks/node/lint` | the `node` block |  | yes | Lint JavaScript and TypeScript files with oxlint (warnings fail) |
| `.mise/tasks/python/docs` | the `python` block |  | yes | Write the command-line reference into docs/reference/cli.md (api-autonav builds the Python API pages) |
| `.mise/tasks/python/format` | the `python` block |  | yes | Format Python files with ruff and sort imports (--check only reports) |
| `.mise/tasks/python/lint` | the `python` block |  | yes | Lint Python files with ruff (security rules included) and validate pyproject.toml |
| `.mise/tasks/release/_lib.sh` | always |  | yes | Shared helpers for the release tasks. Sourced, never run. |
| `.mise/tasks/release/build` | always |  | yes | Build the release assets into dist/: every package, the license notices, the source archive, its SBOM and SHA256SUMS |
| `.mise/tasks/release/notices` | always |  | yes | Write the licenses of the runtime dependencies to dist/THIRD_PARTY_LICENSES.txt |
| `.mise/tasks/release/pr` | always |  | yes | Open or update the release PR, and tag the release when it merges (needs gitversioned release-pr) |
| `.mise/tasks/release/publish` | always |  | yes | Create the GitHub release as a draft, upload dist/, then publish it (needs GH_TOKEN) |
| `.mise/tasks/release/stamp` | the `rust` block |  | yes | Write a release tag's version into the Cargo workspace (Cargo.toml and Cargo.lock) and the npm packages, in the working tree only |
| `.mise/tasks/release/verify` | always |  | yes | Check a release tag: its format, its CHANGELOG.md section, and that it is new (or, with --tagged, at HEAD) |
| `.mise/tasks/repo/_community.py` | always |  | yes | The community files: MAINTAINERS.md and the data-backed regions of the policies. |
| `.mise/tasks/repo/_metadata.py` | always |  | yes | The project metadata files: Security Insights, CodeMeta, publiccode.yml and NOTICE. |
| `.mise/tasks/repo/_readme.py` | always |  | yes | The README standard: the managed regions of README.md and the README checks. |
| `.mise/tasks/repo/apply` | always |  | yes | Apply .github/settings.toml to the GitHub repo (--dry-run: print the plan; --check: report drift) |
| `.mise/tasks/repo/gen` | always |  | yes | Generate CODEOWNERS, Renovate, labeler, path filters, SECRETS.md, labels, .gitignore entries, NOTICE, Security Insights, CodeMeta, publiccode.yml and the managed regions of README, CONTRIBUTING, ... |
| `.mise/tasks/repo/lock-actions` | always |  | yes | Write .github/workflows/actions.lock: every action the workflows use, pinned to a verified commit (needs gh signed in) |
| `.mise/tasks/repo/pr` | always |  | yes | Commit the working tree to a bot branch and open or update its PR (CI helper; needs GH_TOKEN) |
| `.mise/tasks/hello-agentic/blocks` | always |  | yes | List, add or remove template blocks: copier update with a new blocks answer, at the current template version |
| `.mise/tasks/hello-agentic/init` | always |  | yes | Make a repo created with "Use this template" your own: answer the questions, re-render, replace the showcase files |
| `.mise/tasks/hello-agentic/strip` | `size` is not `general` | `size` | yes | Remove the text-stats demo: its modules, tests, examples and marked lines |
| `.mise/tasks/hello-agentic/update` | always |  | yes | Take the latest markurtz/hello-agentic release with copier update; conflicts stay as inline markers |
| `.mise/tasks/test-examples` | always |  | yes | Run every example (end-to-end tier and weekly); --network adds the ones that need it |

### 2.7 `.vscode/`

| Path | Renders when | Reads | Templated | Purpose |
| :-- | :-- | :-- | :-- | :-- |
| `.vscode/extensions.json` | always |  | yes | Recommended VS Code extensions, merged from the enabled blocks |
| `.vscode/settings.json` | always |  | yes | VS Code settings, merged from the enabled blocks |

### 2.8 `<rust>/`

| Path | Renders when | Reads | Templated | Purpose |
| :-- | :-- | :-- | :-- | :-- |
| `<rust>/Cargo.toml` | the `rust` block; `rust` is not at the root |  | yes | The core crate: the logic every other surface (CLI, Python binding, WASM) wraps. |
| `<rust>/README.md` | the `rust` block; `rust` is not at the root |  | yes | Package README, published with the package: <core_crate> |
| `<rust>/benches/analyze.rs` | the `rust` block; `benchmarks` | `benchmarks` | yes | Benchmarks of `analyze` on a short and a long text (`mise run rust:bench`). |
| `<rust>/fuzz/Cargo.toml` | the `rust` block; `fuzzing` | `fuzzing` | yes | Fuzz targets for the core crate (cargo-fuzz, libFuzzer). `mise run rust:fuzz` runs them on nightly; they sit outside the workspace, so stable builds skip them. |
| `<rust>/fuzz/fuzz_targets/analyze.rs` | the `rust` block; `fuzzing` | `fuzzing` | yes | Fuzz `analyze` with arbitrary UTF-8: it must not panic, and its counts must agree. |
| `<rust>/src/lib.rs` | the `rust` block |  | yes | Core library of <project_name>. |
| `<rust>/tests/analyze.rs` | the `rust` block |  | yes | Integration tests: the crate's public API, as a dependent crate sees it. |

### 2.9 `<web>/`

| Path | Renders when | Reads | Templated | Purpose |
| :-- | :-- | :-- | :-- | :-- |
| `<web>/README.md` | the `web` block; `web` is not at the root |  | yes | Package README, published with the package: <slug>-web |
| `<web>/astro.config.mjs` | the `web` block; `web_framework` is `astro` | `web_framework` | yes | A static site in out/, like Next.js's export, so a web app at the repo root never empties the root dist/ (packages and release files). |
| `<web>/e2e/home.spec.ts` | the `web` block |  | yes | Playwright end-to-end test |
| `<web>/e2e/serve.mjs` | the `web` block |  | yes | Serves the built site the way GitHub Pages does: static files, index.html for a folder and 404.html for anything missing. Playwright starts it (webServer). |
| `<web>/lighthouserc.json` | the `web` block |  | yes | Lighthouse CI budgets and assertions |
| `<web>/next.config.ts` | the `web` block; `web_framework` is `next` | `web_framework` | yes | A static export in out/: no server at runtime. WEB_BASE_PATH is the folder it is served from (web:deploy sets /<repo_name>/app for GitHub Pages). |
| `<web>/package.json` | the `web` block |  | yes | npm package manifest: scripts and dependencies |
| `<web>/playwright.config.ts` | the `web` block |  | yes | Browser tests on the built site (web:build), served like GitHub Pages serves it. |
| `<web>/src/app/globals.css` | the `web` block; `web_framework` is `next` | `web_framework` | yes | Global styles of the web app |
| `<web>/src/app/layout.tsx` | the `web` block; `web_framework` is `next` | `web_framework` | yes | Next.js root layout |
| `<web>/src/app/page.tsx` | the `web` block; `web_framework` is `next` | `web_framework` | yes | Next.js home page (web_framework next) |
| `<web>/src/components/TextStats.tsx` | the `web` block |  | yes | React component |
| `<web>/src/lib/api.ts` | the `web` block; the `contract` block |  | yes | The API the site calls, fixed when it is built. |
| `<web>/src/lib/site.ts` | the `web` block |  | yes | The site's name and description, shared by the page metadata and the heading. |
| `<web>/src/lib/stats.ts` | the `web` block |  | yes | Text statistics, the demo every surface shares. |
| `<web>/src/pages/404.astro` | the `web` block; `web_framework` is `astro` | `web_framework` | yes | The page for any missing path: Astro writes it as 404.html, which GitHub Pages serves. |
| `<web>/src/pages/index.astro` | the `web` block; `web_framework` is `astro` | `web_framework` | yes | The home page. React components render as islands: client:load hydrates one. |
| `<web>/src/site.json` | the `web` block |  | yes | Site metadata shared by the web app's pages |
| `<web>/src/styles/globals.css` | the `web` block; `web_framework` is `astro` | `web_framework` | yes | Global styles of the web app |
| `<web>/tests/TextStats.test.tsx` | the `web` block |  | yes | Vitest test |
| `<web>/tests/setup.test.ts` | the `web` block |  | yes | Vitest test |
| `<web>/tests/setup.ts` | the `web` block |  | yes | Shared test setup: DOM matchers, cleanup after each test and the MSW server. |
| `<web>/tests/stats.test.ts` | the `web` block |  | yes | Vitest test |
| `<web>/tsconfig.json` | the `web` block |  | yes | TypeScript compiler settings |
| `<web>/typedoc.json` | the `web` block |  | yes | TypeDoc settings for the TypeScript API reference |
| `<web>/vitest.config.ts` | the `web` block |  | yes | Unit and component tests in jsdom. MSW answers every request a test makes and fails the test on any request without a handler, so no test reaches the network. |

### 2.10 `LICENSES/`

| Path | Renders when | Reads | Templated | Purpose |
| :-- | :-- | :-- | :-- | :-- |
| `LICENSES/Apache-2.0.txt` | always |  | no | License text in REUSE layout (Apache-2) |
| `LICENSES/CC-BY-SA-4.0.txt` | always |  | no | License text in REUSE layout (CC-BY-SA-4) |

### 2.11 `apps/`

| Path | Renders when | Reads | Templated | Purpose |
| :-- | :-- | :-- | :-- | :-- |
| `apps/api/Dockerfile` | any of the `web`, `api`, `desktop` blocks; the `api` block |  | yes | The API image, built from the repo root: `mise run api:build`. Docker Hardened Images from dhi.io, like the root Dockerfile. |
| `apps/api/README.md` | any of the `web`, `api`, `desktop` blocks; the `api` block |  | yes | Package README, published with the package: <project_name> API |
| `apps/api/alembic.ini` | any of the `web`, `api`, `desktop` blocks; the `api` block; the `db` block |  | yes | Alembic, run from apps/api (the db:* tasks). The database URL comes from DATABASE_URL in migrations/env.py, never from this file. |
| `apps/api/migrations/env.py` | any of the `web`, `api`, `desktop` blocks; the `api` block; the `db` block |  | yes | Alembic environment: the API's SQLModel tables, against DATABASE_URL. |
| `apps/api/migrations/script.py.mako` | any of the `web`, `api`, `desktop` blocks; the `api` block; the `db` block |  | yes | Alembic template for new migrations |
| `apps/api/migrations/versions/0001_create_analyses.py` | any of the `web`, `api`, `desktop` blocks; the `api` block; the `db` block |  | yes | Create the analyses table. |
| `apps/api/migrations/versions/README.md` | any of the `web`, `api`, `desktop` blocks; the `api` block; the `db` block |  | yes | Package README, published with the package: Migrations |
| `apps/api/pyproject.toml` | any of the `web`, `api`, `desktop` blocks; the `api` block |  | yes | The HTTP API over the root package, a uv workspace member. It is never published to PyPI: api:build builds its wheel into the image (apps/api/Dockerfile). |
| `apps/api/src/<package_name>_api/__init__.py` | any of the `web`, `api`, `desktop` blocks; the `api` block |  | yes | HTTP API of <project_name>. |
| `apps/api/src/<package_name>_api/__main__.py` | any of the `web`, `api`, `desktop` blocks; the `api` block |  | yes | Run the API server. |
| `apps/api/src/<package_name>_api/db.py` | any of the `web`, `api`, `desktop` blocks; the `api` block; the `db` block |  | yes | SQLModel tables and the database session (db block) |
| `apps/api/src/<package_name>_api/migrate.py` | any of the `web`, `api`, `desktop` blocks; the `api` block; the `db` block |  | yes | Runs the Alembic migrations at startup (db block) |
| `apps/api/src/<package_name>_api/openapi.py` | any of the `web`, `api`, `desktop` blocks; the `api` block |  | yes | Print the API's OpenAPI schema as stable JSON (``mise run api:openapi``). |
| `apps/api/src/<package_name>_api/py.typed` | any of the `web`, `api`, `desktop` blocks; the `api` block |  | no | PEP 561 marker: the package ships type hints |
| `apps/api/tests/test_app.py` | any of the `web`, `api`, `desktop` blocks; the `api` block |  | yes | Tests of the API through its ASGI app, with no server. |
| `apps/desktop/README.md` | any of the `web`, `api`, `desktop` blocks; the `desktop` block |  | yes | Package README, published with the package: <project_name> desktop |
| `apps/desktop/package.json` | any of the `web`, `api`, `desktop` blocks; the `desktop` block |  | yes | npm package manifest: scripts and dependencies |
| `apps/desktop/src-tauri/Cargo.toml` | any of the `web`, `api`, `desktop` blocks; the `desktop` block |  | yes | The desktop shell: its own Cargo workspace and lockfile, apart from the root one, so the rust block's jobs never build Tauri or need the system webview libraries. |
| `apps/desktop/src-tauri/build.rs` | any of the `web`, `api`, `desktop` blocks; the `desktop` block |  | yes | Tauri's build step: reads tauri.conf.json and the capabilities. |
| `apps/desktop/src-tauri/capabilities/default.json` | any of the `web`, `api`, `desktop` blocks; the `desktop` block |  | yes | Tauri capabilities: what the window may call |
| `apps/desktop/src-tauri/icons/128x128.png` | any of the `web`, `api`, `desktop` blocks; the `desktop` block |  | no | Desktop app icon |
| `apps/desktop/src-tauri/icons/128x128@2x.png` | any of the `web`, `api`, `desktop` blocks; the `desktop` block |  | no | Desktop app icon |
| `apps/desktop/src-tauri/icons/32x32.png` | any of the `web`, `api`, `desktop` blocks; the `desktop` block |  | no | Desktop app icon |
| `apps/desktop/src-tauri/icons/icon.icns` | any of the `web`, `api`, `desktop` blocks; the `desktop` block |  | no | Desktop app icon |
| `apps/desktop/src-tauri/icons/icon.ico` | any of the `web`, `api`, `desktop` blocks; the `desktop` block |  | no | Desktop app icon |
| `apps/desktop/src-tauri/icons/icon.png` | any of the `web`, `api`, `desktop` blocks; the `desktop` block |  | no | Desktop app icon |
| `apps/desktop/src-tauri/src/lib.rs` | any of the `web`, `api`, `desktop` blocks; the `desktop` block |  | yes | Desktop app of <project_name>: the web app's static build in a native window, through the system webview (Tauri). |
| `apps/desktop/src-tauri/src/main.rs` | any of the `web`, `api`, `desktop` blocks; the `desktop` block |  | yes | Starts the desktop app. |
| `apps/desktop/src-tauri/tauri.conf.json` | any of the `web`, `api`, `desktop` blocks; the `desktop` block |  | yes | Tauri app settings: window, bundle targets and the web build it loads |

### 2.12 `crates/`

| Path | Renders when | Reads | Templated | Purpose |
| :-- | :-- | :-- | :-- | :-- |
| `crates/cli/Cargo.toml` | the `rust` block; the `cli` block |  | yes | The command line: a thin layer over the core crate. |
| `crates/cli/README.md` | the `rust` block; the `cli` block |  | yes | Package README, published with the package: <cli_crate> |
| `crates/cli/src/main.rs` | the `rust` block; the `cli` block |  | yes | `<slug>`: the command line of <project_name>. |
| `crates/cli/tests/cli.rs` | the `rust` block; the `cli` block |  | yes | Runs the built `<slug>` binary like a user would. |
| `crates/python-ext/Cargo.toml` | the `rust` block; the `python-ext` block |  | yes | The Python binding: a PyO3 extension module over the core crate, built by maturin (pyproject.toml) and published to PyPI as <slug>-core, never to crates.io. |
| `crates/python-ext/README.md` | the `rust` block; the `python-ext` block |  | yes | Package README, published with the package: <slug>-core |
| `crates/python-ext/pyproject.toml` | the `rust` block; the `python-ext` block |  | yes | The binding's Python package. maturin compiles src/ into <package_name>_core._native and ships it with python/<package_name>_core/. |
| `crates/python-ext/python/<package_name>_core/__init__.py` | the `rust` block; the `python-ext` block |  | yes | The compiled core of <project_name>. |
| `crates/python-ext/python/<package_name>_core/_native/__init__.pyi` | the `rust` block; the `python-ext` block |  | no | This file is automatically generated by pyo3_stub_gen ruff: noqa: E501, F401, F403, F405 |
| `crates/python-ext/python/<package_name>_core/py.typed` | the `rust` block; the `python-ext` block |  | no | PEP 561 marker: the package ships type hints |
| `crates/python-ext/src/bin/stub_gen.rs` | the `rust` block; the `python-ext` block |  | yes | Write `_native/__init__.pyi` into the Python package (`mise run python-ext:stubs`). |
| `crates/python-ext/src/lib.rs` | the `rust` block; the `python-ext` block |  | yes | Python binding of the core crate, imported as `<package_name>_core._native`. |
| `crates/python-ext/tests/test_binding.py` | the `rust` block; the `python-ext` block |  | yes | Tests of the compiled binding, called from Python. |
| `crates/wasm/Cargo.toml` | the `rust` block; the `wasm` block |  | yes | The WebAssembly binding: wasm-bindgen exports over the core crate, built by wasm-pack (mise run wasm:build) and published to npm as /<slug> (package.json), never to crates.io. |
| `crates/wasm/README.md` | the `rust` block; the `wasm` block |  | yes | Package README, published with the package: <npm_name> |
| `crates/wasm/package.json` | the `rust` block; the `wasm` block |  | yes | npm package manifest: scripts and dependencies |
| `crates/wasm/src/lib.rs` | the `rust` block; the `wasm` block |  | yes | WebAssembly binding of the core crate, published to npm as `/<slug>`. |
| `crates/wasm/tests/package.test.ts` | the `rust` block; the `wasm` block |  | yes | The built npm package in a real browser: it loads its .wasm file and its exports return what the TypeScript types say. |
| `crates/wasm/tests/web.rs` | the `rust` block; the `wasm` block |  | yes | The binding's exports, run on wasm32 by wasm-bindgen-test: in Node (`mise run wasm:test-unit`) and in headless Chrome (`mise run wasm:test-int`). |
| `crates/wasm/vitest.config.ts` | the `rust` block; the `wasm` block |  | yes | Vitest browser mode: the tests import the built package (pkg/, from `mise run wasm:pkg`) and run in Playwright's headless Chromium. |

### 2.13 `docs/`

| Path | Renders when | Reads | Templated | Purpose |
| :-- | :-- | :-- | :-- | :-- |
| `docs/.scripts/griffe_code_blocks.py` | the `docs` block; the `python` block |  | yes | Docs build helper (managed by the template) |
| `docs/.scripts/macros.py` | the `docs` block |  | yes | Macros for the docs site, loaded by Zensical's macros extension. |
| `docs/assets/logo-dark.svg` | the `docs` block |  | yes | Logo for the docs site (logo-dark) |
| `docs/assets/logo-light.svg` | the `docs` block |  | yes | Logo for the docs site (logo-light) |
| `docs/blog/index.md` | the `docs` block; `docs_blog` | `docs_blog` | yes | Docs page: News and release announcements from the <project_name> project. |
| `docs/blog/posts/introducing.md` | the `docs` block; `docs_blog` | `docs_blog` | yes | Docs page: The first release announcement of <project_name>. |
| `docs/community/accessibility.md` | the `docs` block |  | yes | Docs page that includes the matching root community file |
| `docs/community/adopters.md` | the `docs` block; `roadmap` | `roadmap` | yes | Docs page that includes the matching root community file |
| `docs/community/ai-policy.md` | the `docs` block |  | yes | Docs page that includes the matching root community file |
| `docs/community/architecture.md` | the `docs` block |  | yes | How the <project_name> repository is laid out and how a change flows through it. |
| `docs/community/code-of-conduct.md` | the `docs` block |  | yes | Docs page that includes the matching root community file |
| `docs/community/contributing.md` | the `docs` block |  | yes | Docs page that includes the matching root community file |
| `docs/community/developing.md` | the `docs` block |  | yes | Docs page that includes the matching root community file |
| `docs/community/governance.md` | the `docs` block |  | yes | Docs page that includes the matching root community file |
| `docs/community/index.md` | the `docs` block |  | yes | Docs page: the community section's overview |
| `docs/community/maintainers.md` | the `docs` block |  | yes | Docs page that includes the matching root community file |
| `docs/community/security.md` | the `docs` block |  | yes | Docs page that includes the matching root community file |
| `docs/community/support.md` | the `docs` block |  | yes | Docs page that includes the matching root community file |
| `docs/concepts/index.md` | the `docs` block |  | yes | Docs page: The ideas behind <project_name>: how it works and why. |
| `docs/concepts/text-statistics.md` | the `docs` block; the `python` block |  | yes | Docs page: text-statistics |
| `docs/deploy/index.md` | the `docs` block; the `api` block |  | yes | Docs page: Run the <project_name> API in production from its container image. |
| `docs/getting-started/index.md` | the `docs` block |  | yes | Docs page: What <project_name> is, who it is for, and the path through these docs. |
| `docs/getting-started/installation.md` | the `docs` block; `size` is not `general` | `size` | yes | Docs page: installation |
| `docs/getting-started/quickstart.md` | the `docs` block |  | yes | Docs page: Use <project_name> for the first time, in five minutes. |
| `docs/guides/count-words.md` | the `docs` block; the `python` block |  | yes | Docs page: count-words |
| `docs/guides/index.md` | the `docs` block |  | yes | Docs page: How-to guides for <project_name>, one task per page. |
| `docs/guides/verifying-releases.md` | the `docs` block |  | yes | Docs page: Check that a downloaded <project_name> release was built by this repository's CI. |
| `docs/index.md` | the `docs` block |  | yes | Docs site home page |
| `docs/project/changelog.md` | the `docs` block |  | yes | Docs page that includes CHANGELOG.md |
| `docs/project/roadmap.md` | the `docs` block; `roadmap` | `roadmap` | yes | Docs page that includes ROADMAP.md (roadmap answer) |
| `docs/project/security-baseline.md` | the `docs` block |  | yes | Docs page: How <project_name> meets the OpenSSF OSPS Baseline, Levels 1 and 2, control by control. |
| `docs/project/upgrade.md` | the `docs` block |  | yes | Docs page: What changes when you move to a new major version of <project_name>. |
| `docs/project/versioning.md` | the `docs` block |  | yes | Docs page: How <project_name> numbers its releases, how long each is supported, and what it runs on. |
| `docs/reference/errors.md` | the `docs` block; `docs_errors_page` | `docs_errors_page` | yes | Error reference page (docs_errors_page answer) |
| `docs/reference/index.md` | the `docs` block |  | yes | Docs page: Settings, commands and APIs of <project_name>. |
| `docs/reference/ts.md` | the `docs` block; the `web` block |  | yes | TypeScript API reference page (TypeDoc output) |
| `docs/use-with-ai.md` | the `docs` block |  | yes | Point a coding agent or chat assistant at the <project_name> docs. |

### 2.14 `examples/`

| Path | Renders when | Reads | Templated | Purpose |
| :-- | :-- | :-- | :-- | :-- |
| `examples/CONTRIBUTING.md` | always |  | yes | Contributing an Example |
| `examples/README.md` | always |  | yes | Package README, published with the package: Examples |
| `examples/cli-stats/README.md` | the `cli-stats` example has a surface |  | yes | Example page: Statistics from the Command Line |
| `examples/cli-stats/cli.md` | the `cli-stats` example has a surface |  | yes | Example page: Transcript |
| `examples/cli-stats/sample.txt` | the `cli-stats` example has a surface |  | yes | Example input text |
| `examples/compare-texts/README.md` | the `compare-texts` example has a surface |  | yes | Example page: Compare Two Texts |
| `examples/compare-texts/main.py` | the `compare-texts` example has a surface; `compare-texts` has only the `python` surface |  | yes | Example entry point for one surface |
| `examples/compare-texts/python/main.py` | the `compare-texts` example has a surface; `compare-texts` has the `python` surface and others |  | yes | Example entry point for one surface |
| `examples/compose.yaml` | the `served-text` example has a surface |  | yes | Services the examples start first (`services` in manifest.toml). |
| `examples/explore-stats/README.md` | the `explore-stats` example has a surface |  | yes | Example page: Explore Statistics in a Notebook |
| `examples/explore-stats/notebook.py` | the `explore-stats` example has a surface |  | yes | Analyze a text cell by cell; the last cell checks the result. |
| `examples/manifest.toml` | always |  | yes | The examples, one [example.<topic>] table per folder under examples/: the single source of truth for the index (examples/README.md), the docs pages, AGENTS.md and the runner (`mise run example ... |
| `examples/served-text/README.md` | the `served-text` example has a surface |  | yes | Example page: Read from a Running Service |
| `examples/served-text/data/poem.txt` | the `served-text` example has a surface |  | yes | Example input text |
| `examples/served-text/main.py` | the `served-text` example has a surface; `served-text` has only the `python` surface |  | yes | Example entry point for one surface |
| `examples/served-text/python/main.py` | the `served-text` example has a surface; `served-text` has the `python` surface and others |  | yes | Example entry point for one surface |
| `examples/text-stats/README.md` | the `text-stats` example has a surface |  | yes | Example page: Text Statistics |
| `examples/text-stats/main.py` | the `text-stats` example has a surface; `text-stats` has only the `python` surface |  | yes | Example entry point for one surface |
| `examples/text-stats/main.rs` | the `text-stats` example has a surface; `text-stats` has only the `rust` surface and `rust` is at the root |  | yes | Example entry point for one surface |
| `examples/text-stats/python/main.py` | the `text-stats` example has a surface; `text-stats` has the `python` surface and others |  | yes | Example entry point for one surface |
| `examples/text-stats/rust/Cargo.toml` | the `text-stats` example has a surface; `text-stats` has the `rust` surface and `rust` is not at the root |  | yes | The Rust leg of examples/text-stats/: a member of the root workspace, never published. |
| `examples/text-stats/rust/main.rs` | the `text-stats` example has a surface; `text-stats` has the `rust` surface and others and `rust` is at the root |  | yes | Example entry point for one surface |
| `examples/text-stats/rust/src/main.rs` | the `text-stats` example has a surface; `text-stats` has the `rust` surface and `rust` is not at the root |  | yes | Example entry point for one surface |
| `examples/text-stats/ts/main.ts` | the `text-stats` example has a surface; `text-stats` has the `ts` surface |  | yes | Count a text with the WebAssembly package in Node, and check the counts. |
| `examples/text-stats/ts/package.json` | the `text-stats` example has a surface; `text-stats` has the `ts` surface |  | yes | npm package manifest: scripts and dependencies |
| `examples/text-stats/web/main.test.ts` | the `text-stats` example has a surface; `text-stats` has the `web` surface |  | yes | The check: render into a real Chromium page (Vitest browser mode, Playwright). |
| `examples/text-stats/web/main.ts` | the `text-stats` example has a surface; `text-stats` has the `web` surface |  | yes | Show a text's statistics in a page with the WebAssembly package. |
| `examples/text-stats/web/package.json` | the `text-stats` example has a surface; `text-stats` has the `web` surface |  | yes | npm package manifest: scripts and dependencies |
| `examples/text-stats/web/vitest.config.ts` | the `text-stats` example has a surface; `text-stats` has the `web` surface |  | yes | Vitest settings |
| `examples/top-words/README.md` | the `top-words` example has a surface |  | yes | Example page: Top Words of a File |
| `examples/top-words/main.py` | the `top-words` example has a surface; `top-words` has only the `python` surface |  | yes | Example entry point for one surface |
| `examples/top-words/main.rs` | the `top-words` example has a surface; `top-words` has only the `rust` surface and `rust` is at the root |  | yes | Example entry point for one surface |
| `examples/top-words/python/main.py` | the `top-words` example has a surface; `top-words` has the `python` surface and others |  | yes | Example entry point for one surface |
| `examples/top-words/rust/Cargo.toml` | the `top-words` example has a surface; `top-words` has the `rust` surface and `rust` is not at the root |  | yes | The Rust leg of examples/top-words/: a member of the root workspace, never published. |
| `examples/top-words/rust/main.rs` | the `top-words` example has a surface; `top-words` has the `rust` surface and others and `rust` is at the root |  | yes | Example entry point for one surface |
| `examples/top-words/rust/src/main.rs` | the `top-words` example has a surface; `top-words` has the `rust` surface and `rust` is not at the root |  | yes | Example entry point for one surface |
| `examples/top-words/sample.txt` | the `top-words` example has a surface |  | yes | Example input text |
| `examples/url-stats/README.md` | the `url-stats` example has a surface |  | yes | Example page: Statistics of a Web Page |
| `examples/url-stats/main.py` | the `url-stats` example has a surface; `url-stats` has only the `python` surface |  | yes | Example entry point for one surface |
| `examples/url-stats/python/main.py` | the `url-stats` example has a surface; `url-stats` has the `python` surface and others |  | yes | Example entry point for one surface |

### 2.15 `notebooks/`

| Path | Renders when | Reads | Templated | Purpose |
| :-- | :-- | :-- | :-- | :-- |
| `notebooks/README.md` | the `notebooks` block |  | yes | Package README, published with the package: Notebooks |
| `notebooks/explore.py` | the `notebooks` block |  | yes | A starting notebook: the package and its version (mise run notebooks:serve). |
| `notebooks/stats.py` | the `notebooks` block |  | yes | The most common words of a text, as a chart. |

### 2.16 `packages/`

| Path | Renders when | Reads | Templated | Purpose |
| :-- | :-- | :-- | :-- | :-- |
| `packages/client/README.md` | the `contract` block |  | yes | Package README, published with the package: /<slug>-client |
| `packages/client/openapi-ts.config.ts` | the `contract` block |  | yes | Hey API writes src/generated/ from the API's committed schema: request and response types, a fetch client and one function per operation (contract:gen). |
| `packages/client/package.json` | the `contract` block |  | yes | npm package manifest: scripts and dependencies |
| `packages/client/src/index.ts` | the `contract` block |  | yes | Typed client for the <project_name> API. |
| `packages/client/tests/client.test.ts` | the `contract` block |  | yes | Vitest test |
| `packages/client/tsconfig.build.json` | the `contract` block |  | yes | TypeScript compiler settings |
| `packages/client/tsconfig.json` | the `contract` block |  | yes | TypeScript compiler settings |
| `packages/client/vitest.config.ts` | the `contract` block |  | yes | Unit tests in Node. MSW answers every request and fails a test on any request without a handler, so no test reaches a real API. |

### 2.17 `src/`

| Path | Renders when | Reads | Templated | Purpose |
| :-- | :-- | :-- | :-- | :-- |
| `src/<package_name>/__init__.py` | the `python` block |  | yes | The <project_name> package. |
| `src/<package_name>/__main__.py` | the `python` block |  | yes | Command-line interface: ``<slug>`` or ``python -m <package_name>``. |
| `src/<package_name>/py.typed` | the `python` block |  | no | PEP 561 marker: the package ships type hints |
| `src/<package_name>/settings.py` | the `python` block |  | yes | Settings for <project_name>, read from the environment and ``.env``. |
| `src/<package_name>/sources.py` | the `python` block |  | yes | Read text from a local file or an http(s) URL. |
| `src/<package_name>/stats.py` | the `python` block |  | yes | Text statistics: the demo feature every showcase shares. |

### 2.18 `tests/`

| Path | Renders when | Reads | Templated | Purpose |
| :-- | :-- | :-- | :-- | :-- |
| `tests/README.md` | the `python` block |  | yes | Package README, published with the package: Tests |
| `tests/conftest.py` | the `python` block |  | yes | Fixtures shared by every test tier. |
| `tests/e2e/test_installed.py` | the `python` block |  | yes | End-to-end tests: the installed console script runs as users run it. |
| `tests/integration/test_cli.py` | the `python` block |  | yes | Integration tests for the CLI (`src/<package_name>/__main__.py`). |
| `tests/unit/test_logging.py` | the `python` block |  | yes | Unit tests for the CLI's logging setup (`src/<package_name>/__main__.py`). |
| `tests/unit/test_native.py` | the `python` block; the `python-ext` block |  | yes | pytest tests |
| `tests/unit/test_package.py` | the `python` block |  | yes | Unit tests for the package root (`src/<package_name>/__init__.py`). |
| `tests/unit/test_settings.py` | the `python` block |  | yes | Unit tests for settings (src/<package_name>/settings.py). |
| `tests/unit/test_sources.py` | the `python` block |  | yes | Unit tests for reading sources (src/<package_name>/sources.py). |
| `tests/unit/test_stats.py` | the `python` block |  | yes | Unit tests for text statistics (src/<package_name>/stats.py). |

## 3. Derived Files

Written after the render by the task named, and rewritten by every `mise run gen`; `mise run gen --check` fails when one is stale.

| Path | Written by | From | When | Purpose |
| :-- | :-- | :-- | :-- | :-- |
| `AGENTS.md` | `agents:gen` | .config/agents.toml, blocks.toml, mise tasks | always | Instructions every coding agent reads first: verbs, layout, package graph, rules |
| `<block>/AGENTS.md` | `agents:gen` | .config/blocks.toml | each enabled lib, app or crate block outside the root | Per-package agent instructions: the package's verbs, layout and rules |
| `CLAUDE.md` | `agents:gen` | AGENTS.md | claude in providers | Claude Code entry point; points at AGENTS.md |
| `GEMINI.md` | `agents:gen` | AGENTS.md | gemini in providers | Gemini CLI entry point; points at AGENTS.md |
| `.github/copilot-instructions.md` | `agents:gen` | AGENTS.md | copilot in providers | GitHub Copilot repository instructions |
| `.agents/hooks.json` | `agents:gen` | .config/agents.toml | always | Provider-neutral hook table the per-provider hook files are built from |
| `.claude/settings.json` | `agents:gen` | .config/agents.toml | claude in providers | Claude Code permissions and hooks |
| `.claude/skills` | `agents:gen` | .agents/skills/ | claude in providers | Symlink to the shared skills folder |
| `.codex/config.toml` | `agents:gen` | .config/agents.toml | codex in providers | Codex CLI settings |
| `.codex/hooks.json` | `agents:gen` | .config/agents.toml | codex in providers | Codex CLI hooks |
| `.cursor/cli.json` | `agents:gen` | .config/agents.toml | cursor in providers | Cursor CLI permissions |
| `.cursor/environment.json` | `agents:gen` | .config/agents.toml | cursor in providers | Cursor background-agent environment (setup command) |
| `.cursor/hooks.json` | `agents:gen` | .config/agents.toml | cursor in providers | Cursor hooks |
| `.gemini/settings.json` | `agents:gen` | .config/agents.toml | gemini or antigravity in providers | Gemini CLI and Antigravity settings and hooks |
| `.github/hooks/agents.json` | `agents:gen` | .config/agents.toml | copilot in providers | Copilot coding agent hooks |
| `docs/community/agents/index.md` | `agents:gen` | .config/agents.toml | docs block | Docs page: how agents work in this repo |
| `docs/community/agents/cloud.md` | `agents:gen` | blocks.toml hosts and system packages | docs block | Docs page: cloud agent sandbox setup (hosts, packages) |
| `docs/community/agents/scheduled.md` | `agents:gen` | agent_intake | docs block | Docs page: the scheduled and event-driven CI agent jobs |
| `.github/workflows/agent-*.lock.yml` | `agents:compile` | .github/workflows/agent-*.md | one per agent workflow source | GitHub Agentic Workflows compiled from each agent-*.md (gh aw compile) |
| `.github/CODEOWNERS` | `repo:gen` | .config/community.toml, blocks.toml paths and owners | always | Review owners per block path |
| `.github/filters.yml` | `repo:gen` | blocks.toml paths and watch | always | Path filters that decide which CI jobs a change runs |
| `.github/labeler.yml` | `repo:gen` | blocks.toml paths | always | PR labels per block |
| `.github/renovate.json5` | `repo:gen` | blocks.toml ecosystems | always | Renovate config: managers, groups, schedules |
| `.github/security-insights.yml` | `repo:gen` | answers and community.toml | always | OpenSSF Security Insights manifest |
| `crates/*/LICENSE` | `repo:gen` | LICENSE | each crate under crates/ | Copy of the root license, packaged with the crate |
| `crates/*/NOTICE` | `repo:gen` | NOTICE | each crate under crates/ | Copy of the root notice, packaged with the crate |
| `SECRETS.md` | `repo:gen` | blocks.toml secrets | always | Every secret and variable the workflows read, and how to create it |
| `codemeta.json` | `repo:gen` | answers and package metadata | always | CodeMeta software metadata |
| `publiccode.yml` | `repo:gen` | answers and package metadata | always | publiccode.yml software catalog metadata |
| `examples/README.md` | `examples:gen` | examples/manifest.toml | always | Index table of the examples |
| `uv.lock` | `post-render task (uv lock)` | pyproject.toml | python block | Locked Python dependencies; owned by the repo after the first render |
| `Cargo.lock` | `post-render task (cargo generate-lockfile)` | Cargo.toml | rust block (cargo installed) | Locked Rust dependencies |
| `apps/desktop/src-tauri/Cargo.lock` | `post-render task (cargo generate-lockfile)` | apps/desktop/src-tauri/Cargo.toml | desktop block (cargo installed) | Locked dependencies of the desktop shell's own workspace |
| `pnpm-lock.yaml` | `post-render task (pnpm install --lockfile-only)` | package.json files | node block (wasm, web or contract) | Locked JavaScript dependencies |
