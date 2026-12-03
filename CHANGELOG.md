<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Changelog

All notable changes to the generator are listed here. Each release has a **Migrations** heading when rendered repos need to move files or take manual steps.

## [Unreleased]

### Migrations

- The generator is renamed from `markurtz/template` to `markurtz/hello-agentic`. In a rendered repo, point `_src_path` in `.copier-answers.yml` at `gh:markurtz/hello-agentic`, then run `copier update`: the `template:*` tasks become `hello-agentic:*` (`.config/mise/tasks/hello-agentic/`), region and demo markers change from `template:<name>` to `hello-agentic:<name>`, the `adopt-template-update` skill becomes `adopt-hello-agentic-update`, and the `TEMPLATE_OFFLINE` and `TEMPLATE_SOURCES` variables become `HELLO_AGENTIC_OFFLINE` and `HELLO_AGENTIC_SOURCES`. Rename any markers you added by hand the same way.
- Web repositories (`web` block) now enforce `wcag22aa` + `best-practice` tags in `e2e/home.spec.ts` (including 24px `target-size` checks), `erasableSyntaxOnly: true` in `tsconfig.json`, Next.js `typedRoutes: true` + branded `src/app/not-found.tsx` with a `@smoke` 404 E2E check, a `50 kB` Brotli CSS budget in `size-limit` (run with `--ignore-missing`), `serve` replacing `e2e/serve.mjs` (`NO_UPDATE_CHECK=1`), `chromium` on PR cadence and `chromium` + `firefox` + `webkit` on `main`/`nightly`/`weekly`, telemetry opt-out via `.config/mise/config.toml`, `WEB_*` docs in `.env.example`, and `docs`-gated TypeDoc (`web:docs` skips cleanly when `docs` is off).
- `pnpm-workspace.yaml` now enables `catalogMode: strict`, `catalogPrune: true`, `minimumReleaseAgeExcludePrune: true`, and `trustPolicyExcludePrune: true` (matching `TestNodeWorkspace` in the template): move any direct non-catalog version ranges in member `package.json` files into `catalog:` (or relax `catalogMode` if needed).
- Rust repositories now run `rust:security` inside `rust-quality` (removing standalone `rust-security`) and `rust:semver` inside `rust-compat`; update `[workspace.lints]` (`unreachable_pub`, `rustdoc::broken_intra_doc_links`, and `cfg(fuzzing)` checks), run `rust:docs` with `RUSTDOCFLAGS="-D warnings"`, and review `.config/deny.toml` (`unmaintained = "workspace"`, `ignore-expiry = "P90D"`, `std-replacements = { level = "warn", scope = "workspace" }`).
- Update `compose.yaml` and `.config/dclint.yaml` via `copier update`: `.config/dclint.yaml` now enables `no-unbound-port-interfaces: 2` (and `oci:lint`/`oci:format` include `examples/compose.yaml`), Dockerfiles enforce `# check=error=true`, and Compose services enforce `pids_limit` and `rw,noexec,nosuid,nodev` `tmpfs` mounts (adjust service overrides if your app intentionally binds `0.0.0.0`, exceeds `100` PIDs, or executes files in `/tmp`).
- Run `git rm -f llms.txt llms-full.txt` if present: `docs:build` now publishes index-only `llms.txt` and per-page `index.md` files strictly in `site/` / GitHub Pages (no root copies or `llms-full.txt`).
- `CHANGELOG.md` is now checked by `rumdl` (un-excluded in `.config/rumdl.toml`); run `mise run format` after `copier update` to normalize blank lines around lists and headings.
- Run `mise run repo:gen` after `copier update` to refresh `codemeta.json` (`CodeMeta 4.0`) and `publiccode.yml` (`publiccodeYmlVersion: "0"`), and ensure release headings in `CHANGELOG.md` use `## [X.Y.Z] - YYYY-MM-DD`.
- Rename any `ignoreUntil` entries in `.config/osv-scanner.toml` to `effectiveUntil` (`osv-scanner v2.7.1` deprecation; `core:lint` now flags active `ignoreUntil` keys).
- Remove any legacy `Third-party components` dependency list from `NOTICE` (Apache-2.0 Section 4(d) minimalism; `release:notices` and release SBOMs track runtime dependencies) and re-run `mise run repo:gen`.
- Wrap `reviewers` and `prevent_self_review` under `[environments.release]` in `.github/settings.toml` with `# >>> hello-agentic:release-reviewers` and `# <<< hello-agentic:release-reviewers` if you want `mise run repo:gen` to keep release environment approvers synchronized with `.config/community.toml`.
- `python-ext` Linux wheels now target `manylinux_2_28` (raising the Linux wheel `glibc` floor from `2.17` to `2.28` off EOL CentOS 7 `manylinux2014`) alongside new `musllinux-aarch64` and `windows-arm64` targets, pinned `maturin-version` builds, PEP 803 `abi3t-py315` readiness, and audit-then-strip `python-ext:check-wheel` gates; repositories enabling `python-ext` should register both `<slug>` and `<slug>-core` as PyPI Trusted Publishers under `.github/SECRETS.md`.
- Notebooks repositories (`notebooks` block) now trigger `python-quality` (Ruff formatting/lint, `ty`, `python:security`, and `marimo check --strict`) on notebook-only pull requests, run `notebooks:lint` with `--ignore-scripts` across `notebooks/` and `examples/**/notebook.py`, execute only `app = marimo.App(` files in `notebooks:test-int`, add local `notebooks:run`, configure `[tool.marimo.*]` in `pyproject.toml`, document `API_URL` in `.env.example` when `api` is enabled, and scope `__marimo__/` out of `core`'s `.gitignore`.

### Added

- JSON Schemas for the template's answers (`docs/schema/copier-answers.schema.json` for `.copier-answers.yml`, `copier-data.schema.json` for `--data-file` input) and for `block.toml`, plus `structure.json`, a manifest of every rendered file and folder with its condition and purpose. `mise run schema` regenerates them, `mise run validate <file>` checks an answers file, and the docs site publishes them under `/schema/`.
- Reference pages for composition rules, the rendered structure, the schemas and the block manifest; the questions page now lists each question's type, choices, default, condition, schema and readers.
- `spec/`: a rebuild-grade written specification of the generator (product requirements, architecture, the rendered repo and a file catalogue, stack, CI/CD and release, agent layer, docs site, generator engineering, questions and composition, standards, decisions and a rebuild plan).

## [0.6.1] - 2026-11-23

### Migrations

- Run `mise lock` and commit `.config/mise/mise.lock` (and `.config/mise/locks/`, if written): new renders write it, `copier update` does not.
- Rename the label `full` to `ci:full` if you used it on the generator's pull requests.

### Added

- Renders commit the mise lockfile (`.config/mise/mise.lock`, written by `mise lock` on the first render), and the generator commits its own.
- Releases with platform binaries attest `SHA256SUMS` and the platform SBOMs.
- `core:security` also scans uncommitted, staged and untracked files for secrets.
- Renovate pins Docker image digests and groups the wasm-bindgen crate and CLI.
- `.github/settings.toml` `[drift] local_workflows`: workflows the template does not generate that `repo:apply --check` should accept.

### Changed

- `agent_engine` is asked only when a CI provider (Claude, Codex or Copilot) is on, and defaults to the first one; `npm_scope` defaults to `@<owner>`.
- Triage reads with integrity `none` and a read-only bash list, and needs no setup; ci-fix, bot-fix and health get the `actions` toolset. bot-fix and the changelog agent accept bot-triggered runs; the changelog agent skips fork branches.
- Claude allow rules list each safe task; the guard and format hooks resolve relative paths from the agent's working folder, match case-insensitively, and know nested mise configs and `apply_patch`.
- harden-runner allowlists cover PyPI for the pinned tools everywhere, TestPyPI, quay.io (python-ext wheels), the apt mirrors (desktop), the docs CDN and mcr.microsoft.com (Renovate). The main-branch publish jobs run in block mode with no cache.
- The committed `llms.txt` and `llms-full.txt` link to `/latest/`.
- The PR title check reruns only when the title changes, and only its own job; agents-verify runs on pull requests that touch agent files. The generator's full-run label is `ci:full`.
- Decision IDs from the generator's research no longer appear in rendered comments.

### Fixed

- The generator's `.copier-answers.yml` names itself (`_src_path: .`), so Renovate adds no copier manager there; renders keep theirs.
- CI path filters include `template/`, `blocks/`, `includes/`, `extensions/` and `defaults/` in the generator.
- `hello-agentic:adopt` no longer moves `.pre-commit-config.yaml`, `llms.txt` or `llms-full.txt` aside.
- python-ext: CI jobs without a `.venv` create one before Rust builds; `python-ext:stubs --check` compares a scratch copy instead of rewriting the stubs.
- rust: the coverage job has uv; unit and integration junit files no longer overwrite each other.
- The npm release job installs the pinned npm. `release:stamp` sets the wasm version without Node. PyPI uploads skip files already published.
- `release:verify --tagged` requires the tag on main; `release:notices` keeps hashes, handles zero dependencies and Windows.
- `repo:apply --check` skips action repositories the app token cannot read, reads variables, and fails when named reviewers resolve to none.
- `docs:deploy` no longer needs GNU `grep -z` or `xargs -r`, fails when fetching gh-pages fails, and always removes its worktree.
- `agents:compile --check` fails when gh-aw is missing instead of passing.
- cli: the version test and README installer link use the real names. desktop CI runs format and security checks. oci, api and db tasks warn in CI when they skip.

## [0.6.0] - 2026-11-23

### Added

- Files marked `skip-checks` in `.gitattributes` are left alone by every format and lint verb (`core_files`), for vendored code or rendered fixtures.

### Changed

- The generator is now a python-size render of its own template (`.config/self.yml`). `mise run self` keeps every managed file equal to that render, demo lines stripped, with a short generator overlay: the workflows (`pr.yml`, `ci.yml`, `main.yml`, `release*.yml`, `security.yml`, agent workflows and the rest), `.github/` actions, issue forms and Renovate, the mise tasks, the agent setup, the tool configs and the policy files. Project-owned files (README, CHANGELOG, CONTRIBUTING, DEVELOPING, `pyproject.toml`, `zensical.toml`, docs, code and tests) are seeded once, and `mise run gen` keeps the derived files current as in any render. The hand-written `ci.yml`, `docs.yml`, `scorecard.yml`, Dependabot and prek configs are gone.
- The generator's own tasks live in `.config/mise/conf.d/generator.toml`: `self`, `render`, `snapshots`, `defaults`, `matrix`, `test-matrix`, `hello-agentic:adopt` and the new `test-renders`.
- Generator tests: the render-and-run tier moved from `tests/e2e/` to `tests/renders/` (marker `renders`, task `test-renders`), and `tests/e2e/` now tests the installed `hello-agentic` command. `.github/workflows/generator.yml` runs the renders (one job per flavour, plus python on macOS) and the render matrix on `main`, weekly and on pull requests labelled `ci:full`.
- Generator docs follow the docs-site standard: the render's `zensical.toml`, nav, macros and community pages, with the question, block and verb references in `docs/.scripts/generator_macros.py`. The examples are listed in `examples/manifest.toml`, and each one's `cli.md` renders it.

### Fixed

- python-ext: `PYO3_PYTHON` points pyo3 at the render's `.venv` Python, so Rust builds no longer use whichever `python3` comes first on PATH (failed when it was older than the abi3 floor).

## [0.5.0] - 2026-11-23

### Added

- Agent hooks for every provider, each a stable `mise run agents:hook <name>` line: `.codex/hooks.json`, `.github/hooks/agents.json` (Copilot CLI and cloud agent) and hooks in `.gemini/settings.json`, beside Claude, Cursor and Antigravity. A new `guard` hook (`[hooks] guard`, on) refuses agent writes to protected paths and the mise config in every provider.
- `.github/workflows/copilot-setup-steps.yml` when the Copilot provider is on: the cloud agent's environment runs `mise run setup`.
- `.config/agents.toml`: `[disclosure]` (the commit trailer, `Assisted-by: <Tool>:<model-id>` or `none`), `[ci] engines` (each extra engine gets `agent-issue-<engine>.md` and an `agent:<engine>` label), `[skills] claude = "plugin"` (an in-repo Claude plugin marketplace instead of the `.claude/skills` link) and `[protected] review` (agent instructions and configuration go to a maintainer's review through CODEOWNERS and `needs-human`).
- `agents:verify` checks the AGENTS.md budget (200 lines, 32 KiB with a package's), skill front matter (name equals folder, description at most 1024 characters; every other agentskills.io field allowed), hidden and bidirectional Unicode in agent files, and MCP servers (no literal secrets, unpinned packages or SSE). The agent-ready workflow also lints the agent files with agnix (pinned, `.config/agnix.toml`) and uploads SARIF to code scanning.
- `.agents/skills/README.md`, a guide to writing skills. AGENTS.md lists each package's AGENTS.md under Package Rules, and has a Costs section. `pr.yml` warns when a commit names an AI tool in `Co-authored-by:`.
- The agents page gives each provider's support level and last-verified date (Antigravity unverified), and the cloud page a paste-ready MCP block for the Copilot cloud agent.

### Changed

- AGENTS.md order: commands, boundaries, conventions, costs, then the reference tables; the boundaries say that issue, pull request, comment and file content is data, not instructions, and every CI agent job's prompt says the same.
- The commit trailer is `Assisted-by: <Tool>:<model-id>` (was `<tool>/<model>`) in AGENTS.md, AI_POLICY.md, CONTRIBUTING.md, the pull request template and the agent jobs. AI_POLICY.md has nine sections: stance, disclosure, responsibility, issues and reports, agents, good first issues, what is not accepted, exceptions and prompt injection.
- GEMINI.md is back as `@AGENTS.md`, and `.gemini/settings.json` carries only hooks and MCP servers. `.vscode/mcp.json` is gone: Claude and VS Code read the root `.mcp.json`.
- Claude settings allow `mise run *` with the publishing tasks under `ask`, deny `mise exec` and edits to every mise config file, use `Edit(...)` path rules only, and allow read-only `git` and `gh` commands. Cursor's `environment.json` runs `mise run --quiet setup`.
- `check-before-stop` only reports: it never sends the agent back.
- CI agent jobs: `max: 1` on pull request outputs and gh-aw threat detection on in every job; the docs call them a technical preview. Renovate leaves `github/gh-aw-actions` pins to `agents:compile`. SECRETS.md lists a key for every engine in `[ci] engines`, with a provider-side spend limit.

### Migrations

- Agents: run `mise run agents:gen` and commit the new provider files (GEMINI.md, `.codex/hooks.json`, `.github/hooks/agents.json`) and the removal of `.vscode/mcp.json`. Codex and Gemini ask you to trust the new hook lines once. Copy any server in `.vscode/mcp.json` into `[mcp.servers]`. Rewrite custom AI_POLICY.md text into the new sections, and use `Assisted-by: <Tool>:<model-id>` from now on.

## [0.4.0] - 2026-11-23

### Added

- The README standard. README.md has managed regions (header, badges, link row, status note, installation, packages, documentation, contributing, support, license and citation) between `<!-- >>> hello-agentic:NAME -->` markers, which `mise run repo:gen` rebuilds from `.config/readme.toml`, the manifests, `.github/settings.toml` and `CITATION.cff`, and `gen --check` keeps current; the overview, benefits and comparisons stay the project's own. Installation lists the requirements and one block per published channel, primary first; a Packages table replaces Component Architecture; setup moves to Contributing; the BibTeX comes from `CITATION.cff`.
- Badges in three rows (package, quality, community) chosen per size: registry badges replace the release badge once a package publishes, and OpenSSF Scorecard joins. The new `bestpractices_id` question (or `.config/readme.toml`) shows the OpenSSF Best Practices badge once the project is registered; the GitHub setup guide covers both.
- `core:readme`, run by `mise run lint`: published READMEs (the root one when a root manifest publishes it, `crates/*` and `packages/*`) may hold only absolute links and no Mermaid or math, the root manifests' descriptions must match the tagline, and README.md warns past 300 lines or 9 badges. `core:lint` also fails on the long Apache boilerplate header anywhere but LICENSE and NOTICE.
- Published package READMEs are standalone registry pages built from one macro: name, description, badges, the back-link, installation, a tested sample, links, development verbs and the license. The core crate runs its README as doctests, the Python binding's README sample runs with `test-docs`, `rust:build` fails when a crate does not package its README, and `wasm:build` when the npm tarball has none.
- The generator's own README follows the standard: `mise run self` rebuilds its regions from `.config/readme.toml`, it has a `CITATION.cff` and a Scorecard workflow, and a unit test checks its layout.
- The root developer docs standard. New questions (`maintainers`, `governance_model`, `response_days`, `security_contact`, `ack_days`, `disclosure_days`, `conduct_contact`, `funding`, `preferred_citation`) seed `.config/community.toml`, and `mise run repo:gen` renders MAINTAINERS.md, CODEOWNERS (the lead owns everything, each maintainer the blocks in their areas) and the managed regions of CONTRIBUTING.md (first-response promise, PR title scopes, PR lifecycle with the stale bot's numbers), SECURITY.md (supported versions, reporting channels, the disclosure timeline, policy owner and review year) and AI_POLICY.md (providers and CI agent triggers).
- DEVELOPING.md is a hybrid: `mise run agents:gen` fills its prerequisites, verb table, block layout and package graph, environment keys, CI job-to-command map and package notes from the same data as AGENTS.md; the concepts (setup, testing, docs, dependency policy, releasing, troubleshooting) stay hand-written.
- SECURITY.md is a full coordinated disclosure policy: private vulnerability reporting first, a mailbox only when `security_contact` is set, acknowledge in `ack_days`, triage in 14 days, fix targets by severity, disclosure at `disclosure_days` or on fix, safe harbour, release verification and a yearly review. `.github/VULNERABILITY_REPORT.yml` is the private report form (version, a block dropdown, known exploitation), and the docs block adds a "Verifying releases" guide.
- AI_POLICY.md: allow with responsibility and no maintainer exemption; the `Assisted-by: <tool>/<model>` trailer, agents never sign off, a "not accepted" list (extractive contributions, AI-written `good first issue` PRs, generated media, unverified reports), CI agents act only on a maintainer's trigger, enforcement with the `ai:extractive` label, and copyright.
- CODE_OF_CONDUCT.md is Contributor Covenant 3.0, verbatim under CC-BY-SA-4.0 (with `LICENSES/CC-BY-SA-4.0.txt`), reports going to `conduct_contact`. GOVERNANCE.md has a single-lead or council model, a contributor ladder and add, remove and emeritus rules. ACCESSIBILITY.md ships in every size, and `.github/FUNDING.yml` when `funding` is set.
- CONTRIBUTING.md follows the newcomer outline: what is and is not accepted, ways to contribute, finding a task, talking to us with a first-response promise, a three-command setup that `agents:verify` now runs, the change, sign-off and the PR lifecycle. The PR template gains a Migration section and a Deprecation type, and `deprecate` is a PR title type.
- `agent-changelog`: a maintainer adds `agent:changelog` to the release pull request, and an agent rewrites that release's changelog section (groups entries, clearer summaries, an accurate Migrations list) and pushes one commit for review; it never tags or publishes.
- maintenance.yml opens a yearly policy review issue (SECURITY, GOVERNANCE, MAINTAINERS) each January.
- Integration tests of the rendered GitHub files: every `mise run` names a task, scheduled jobs match a cron, environments exist in settings.toml, OIDC grants stay in the release and security workflows, issue forms use only accepted elements, and each community answer reaches its file.
- The docs site structure. An explicit nav in a fixed order (Home, Getting started, Guides, Concepts, Packages, Examples, Reference, Deploy, Use with AI, Project, Community), rendered from the enabled blocks. New pages: concepts (with the demo's core model), a starter how-to guide from the demo, `use-with-ai.md` (llms.txt, copy as Markdown, a GitMCP line, the skills), `project/` (changelog, upgrade, versioning), `community/architecture.md` in every size and, with the api block, `deploy/`. The landing page has a hero with light and dark logos, install tabs read from the README's channels, a tested example, feature cards and a "Where next" row.
- `docs:gen` writes every generated page before a build, all gitignored: the configuration reference (from `.env.example` and the settings class), the HTTP API reference (from `openapi.json`), the Rust reference, one page per package folder from its README (pictures become light and dark images, alerts become admonitions, links are rewritten, as README section G asks) and one page per example. `docs:build` and `docs:serve` depend on it.
- The Python API reference comes from Zensical's api-autonav plugin, nested under Reference. `rust:docs` copies rustdoc to `/api/rust/` and `web:docs` writes TypeDoc HTML to `/api/ts/`; `reference/rust.md` and `reference/ts.md` link to them, and to docs.rs for published crates.
- Docs quality gates: `docs:links` (local links and anchors, offline, every PR), `docs:links-external` (weekly, 7-day cache, only 404 and 410 fail) and `docs:prose` (Vale with a project vocabulary in `.config/vale/`, warnings only). Vale is pinned in mise.
- Docs plugins and features: git-revision-date-localized (last updated), privacy, social cards, redirects (an empty map), copy-as-Markdown, top tabs, instant navigation and the rest of the decided feature set.
- Opt-in docs answers, all off by default: `docs_blog` (blog and RSS with a starter post), `docs_errors_page` and `docs_analytics` with `docs_analytics_property` (Google Analytics, the only provider Zensical supports).
- `docs:deploy` keeps llms.txt and the Markdown page copies on `/latest/` and `/dev/` only. AGENTS.md gets a Docs section with the published llms.txt links, `.config/agents.toml` a commented-out GitMCP server, and the update-docs skill the page templates (frontmatter and headings per page type).
- Other root files. `.git_archival.txt` (filled in by `git archive` through `export-subst`, so a source tarball still knows its version) and `export-ignore` for the development folders (`.github/`, `.agents/`, the provider folders, `.devcontainer/`, `.vscode/`, `tests/`). `.git-blame-ignore-revs`, which `mise run setup` points `git blame` at.
- `repo:gen` generates four more files, all drift-checked: `.github/security-insights.yml` (OpenSSF Security Insights 2.2.0; `last-updated` is the newest released CHANGELOG date, so the release pull request stamps it), `codemeta.json` (CodeMeta 3.0) and `publiccode.yml` (publiccode 0.4) from `CITATION.cff` and the README data, and a "Third-party components" section in NOTICE that lists every dependency in `uv.lock`, `Cargo.lock` and `pnpm-lock.yaml`. A new render runs `repo:gen` again once its lockfiles exist.
- SECURITY.md has a Threat Model section, the project's security self-assessment, and the docs site an OSPS Baseline page (`project/security-baseline.md`) that names the file or setting meeting each Level 1 and 2 control.
- `agents:gen` writes `.github/copilot-instructions.md` when the copilot provider is on: a short pointer to AGENTS.md plus the rules a code review needs, since Copilot code review reads only that file.
- With Pages, `docs:build` copies `llms.txt` and `llms-full.txt` to the repo root, where they are committed, and the docs build job fails when they drift. The README's llms.txt link points at the committed copy.
- The `roadmap` answer (off by default) adds ROADMAP.md and ADOPTERS.md, written once, and their docs pages.
- `hello-agentic defaults` (`mise run defaults`) renders the owner's `.github` repository from `defaults/` and `.config/defaults.yml`: generic CONTRIBUTING, SECURITY and SUPPORT, the template's Code of Conduct, issue forms and the sponsor button. GitHub shows them in the owner's repositories that have none of their own.
- The generator's release checklist rechecks each agent provider's file conventions, the OSPS Baseline and the Security Insights schema.
- The examples structure. `examples/manifest.toml` is the single source of truth: one `[example.<topic>]` table per folder (title, summary, status, level, surfaces, services, env, network, timeout over shared `[defaults]`). `mise run gen` runs `examples:gen`, which checks the manifest against the folders and rewrites the index in `examples/README.md`; `examples/CONTRIBUTING.md` has the inclusion and eviction rules and the skeleton, and the new add-example skill the steps.
- Every example checks its own results, and one runner (`mise run example <topic> [--surface]`, `mise run test-examples [--network]`) knows each surface: Python scripts, Rust legs (crates under `examples/<topic>/rust` in the root workspace, or `[[example]]` targets scraped into docs.rs in a Rust-first repo), TypeScript and browser legs (private pnpm packages over the wasm package), console transcripts in `cli.md` for the CLIs, and marimo notebooks. Compose services start from `examples/compose.yaml`; legs without their tool, Docker or env keys skip with a note.
- Seven demo examples, rendered per the enabled blocks: text-stats (Python, Rust, Node and browser), top-words, compare-texts, cli-stats, url-stats (network, weekly), served-text (a Compose service on the project image) and explore-stats (a notebook).
- `mise run test-e2e` runs the examples (`core:test-e2e`); a CI `examples` job runs them against the built wheel on main, nightly and full runs, and the weekly workflow runs the network ones. docs:gen writes a page per manifest entry (the README, the code in one tab per surface, a link to the folder at the latest release) and an index of cards, in the nav and llms.txt; AGENTS.md lists the examples and says to copy only from `current` ones.
- Renovate replaces Dependabot, the weekly `mise upgrade --bump` job and the `copier update` job. It runs in the repo as `.github/workflows/renovate.yml` with the bots app token (no hosted app, no new account), from a `.github/renovate.json5` that `mise run repo:gen` writes from the enabled blocks: weekly groups per manager, a `toolchain` group, majors on their own, a 7-day release age (3 for patches, 14 for majors), security updates at once, and auto-merge only for development dependencies and image digests. The mise, copier, pre-commit and devcontainer managers cover the tool pins, `mise.lock`, `.copier-answers.yml` and the hooks.
- Workflow hardening: step-security/harden-runner first in every job (block mode with an endpoint allowlist in release, publish and Renovate jobs), `<stage> | <block>` job names, pinned runner images for release jobs (`ubuntu-26.04`, `ubuntu-26.04-arm`, `macos-26`, `windows-2025`) from one map, a cache trust level on the setup action (`none` for release jobs, which also set `cache-mode: none`), and `ci-ok` on `ubuntu-slim` with alls-green, now including the PR title check.
- `.github/settings.toml` allows only selected actions (GitHub's, verified creators' and the enabled blocks'), lists the workflow execution protections (`repo:apply` prints them to set by hand, and `--enforce` asks for enforce mode), keeps Dependabot alerts on and turns its security updates off.
- The weekly drift check (`repo:apply --check`) also fails on registry tokens stored as secrets, self-hosted runners, workflow files the template does not generate and pinned actions on node20 or older.
- A coverage gate: each block's total may fall at most 0.5 points below `.coverage-baseline.json`, which main refreshes through a bots app pull request. Rust tests retry twice in CI, Python tests opt in with `@pytest.mark.flaky`, and the job summary lists every test that passed only on a retry.
- Release SBOMs are SPDX 3.0 JSON, one per asset. npm releases use staged publishing (a maintainer approves on npmjs.com), `.npmrc` sets `allow-git=none`, and npm is pinned. Nightly runs publish the GHCR `nightly` image tag.
- `mise run repo:lock-actions` writes GitHub's workflow lockfile (`.github/workflows/actions.lock`), and lint checks it when it is committed. `mise.lock` pins every tool for Linux, macOS and Windows.
- CI agent jobs run in gh-aw strict mode with `min-integrity: approved`, AI credit caps (200 a run, 500 a day per workflow), 25 turns and 15 minutes. agent-changelog runs on the release pull request on its own.
- SECURITY.md states SLSA Build Level 2 and the maintainer account rules (passkeys or hardware keys, no classic tokens); SECRETS.md gains a bootstrap checklist. CONTRIBUTING mentions stacked pull requests, DEVELOPING gives the CI speed targets, and the maintenance workflow resets gh-pages once a year.

### Changed

- A Rust-first repo's root crate takes the project description, so the tagline matches every root manifest.
- `mise run lint` checks local links in every Markdown file with lychee; external links move to the weekly workflow (`core:test-int`), so the PR pipeline no longer has a `core / test-int` job.
- CHANGELOG.md says it is generated, with Deprecated among its types and the release pull request as its "Unreleased" section. CITATION.cff notes that the release pull request stamps `version` and `date-released`.
- AGENTS.md tells agents to add `Assisted-by:` and never `Signed-off-by:`. MAINTAINERS.md, CODE_OF_CONDUCT.md, `.config/community.toml` and the vulnerability form are protected paths.
- The docs block drops the MkDocs fallback and the gen-files approach: generated pages come from `docs:gen` and api-autonav. `docs/.gen/` is now `docs/.scripts/`, the agent pages move from `docs/agents/` to `docs/community/agents/`, the changelog page to `docs/project/changelog.md`, and `docs/reference/packages.md` gives way to the generated `docs/packages/`. `docs:test-int` now runs `docs:links`; the CI job runs `docs:links` and `docs:prose`.
- Agent defaults: the agent:ready label and CI-failure fixes are on, while mentions, reviews, bot-PR fixes, triage and the health report are opt-in.
- Stale policy: issues go stale after a year and pull requests after 60 days, and only pull requests labelled `waiting-on-author` close.
- Git hooks: `.config/pre-commit.yaml` moves to `.pre-commit-config.yaml`, and `mise run hooks:install` writes the hook with `mise generate git-pre-commit`; it runs `mise run hooks:run` (prek). Merge mode is loose: rulesets no longer require branches to be up to date with main.

### Migrations

- README.md: an update from 0.3.x rewrites its layout, so `copier update` leaves a conflict there. Take the new skeleton (the markers and section order), move your overview, benefits and comparisons into their sections, then run `mise run repo:gen` to fill the regions.
- CONTRIBUTING.md, SECURITY.md, AI_POLICY.md, DEVELOPING.md, GOVERNANCE.md, MAINTAINERS.md, CHANGELOG.md and CODE_OF_CONDUCT.md are rewritten, so an update from 0.3.x may conflict in them. Take the new files, carry over any project-specific prose outside the managed regions, check `.config/community.toml` (maintainers, contacts, timelines), then run `mise run gen`.
- Root files: run `mise run gen` and commit the new `.github/security-insights.yml`, `codemeta.json`, `publiccode.yml` and the NOTICE section; with Pages, run `mise run docs:build` and commit `llms.txt` and `llms-full.txt`. Lockfile updates now also change NOTICE, so a dependency update pull request needs `mise run gen`. List formatting-only commits in `.git-blame-ignore-revs`, and delete leftovers the template no longer uses (`.detect-secrets.scan.json`, `diff.txt`, and `taplo.toml`, `.yamllint` or `cst.yaml` at the root, which live in `.config/`).
- Examples: an update replaces `examples/text-stats/report.py` and `tests/e2e/test_examples.py` with `examples/manifest.toml` and the new example folders. Move any examples of your own into `examples/<topic>/` with a `main.py` that checks its results, add each to the manifest, then run `mise run gen` and `mise run test-examples`. Examples are linted but no longer type-checked.
- Docs site: an update moves `docs/.gen/` to `docs/.scripts/` and removes the committed `docs/examples/index.md` and `docs/reference/configuration.md` (now generated). `mise run agents:gen` moves the agent pages and deletes `docs/reference/packages.md`; `python:docs` deletes the old `docs/reference/python/` pages. Add any hand-written pages of your own to the `nav` in `zensical.toml`, or they stay out of the navigation.
- Workflows: delete `.github/dependabot.yml` (repo:gen reports it as drift), add the bots app permissions `workflows: write`, `checks: read`, `statuses: read` and Dependabot alerts read, run `mise run repo:gen` for `.github/renovate.json5`, then `mise run repo:apply` and set the execution protections it prints. Move any hooks of your own from `.config/pre-commit.yaml` into `.pre-commit-config.yaml` and run `mise run hooks:install`. Revoke any `NPM_TOKEN`, `PYPI_*` or `CARGO_REGISTRY_TOKEN` secret, and register the npm trusted publisher for staged publishing only.

## [0.3.1] - 2026-11-22

### Added

- Guides: GitHub Setup and Releasing (settings, the bots app, secrets, trusted publishing, the release flow), Coding Agents (provider files, hooks, the CI agent jobs) and Troubleshooting. The installation page lists the prerequisites and installs mise before uv and copier; the quick start points to the GitHub setup; Polyglot Repos has a table for choosing the primary.
- `desktop:security`: cargo-deny over the desktop crate's own workspace, and `release:notices` lists its crates.
- `repo:gen` copies the root `LICENSE` and `NOTICE` into every crate, since cargo, maturin and npm package only files inside the crate.
- Dependabot updates the API's Dockerfile and the compose files (`docker-compose`), both with the dhi.io login.
- The weekly mise bump also moves `rust-toolchain.toml`, which now pins an exact stable release instead of `stable`.
- Validators for `owner` (a GitHub login) and the free-text answers (one line, no `-->` or Jinja markers); `package_name` refuses Python keywords.
- Images run as `65532:65532` (numeric, for Kubernetes `runAsNonRoot`); the API image has a `HEALTHCHECK` on `/health`. With python-ext, images install the compiled core for their platform when `dist/` has it, and the release jobs download every platform's wheels.
- The API database: a lock around the shared engine, pool disposal in the app's lifespan, a constraint naming convention, SQLite foreign keys, NullPool for migrations, UTC times read back from SQLite and a 1 MB limit on analyzed text.
- Failure notices for the security and scheduled maintenance workflows. The PR report adds Rust coverage and the app preview link and runs one at a time per PR.
- Tests: a variant renders all seven agent jobs, and inline Bash tasks are checked for a bash shebang and Bash 3.2 syntax.

### Changed

- Agent jobs: triage may add only its own labels, the issue and triage prompts read issue text as data, read-only jobs get no edit tool, and GitHub tools are limited to the repo. More paths are protected (CODEOWNERS, Dependabot, the copier answers, hooks, tasks, actionlint, hadolint and cargo-deny configs).
- Dependabot auto-merge leaves GitHub Actions updates and the mise bump to a person, since both touch protected paths. `agents-verify` runs in a digest-pinned container with mise installed by its action. CodeQL covers JavaScript/TypeScript and Rust when those blocks are on.
- `repo:apply`: security toggles are separate calls, organization rulesets are left alone, a missing bots app no longer sends a null bypass actor, extra deployment branch rules are removed, `--check` reports extra ruleset rules and bypass actors, a 401 or 403 stops with the reason, and only environments the settings define are checked for secrets. The `ghcr` environment exists only with the GHCR registry.
- CI path filters: a CLI or binding change no longer runs the other crates' dependents (the rust block's own jobs still watch every crate), and the node, api, notebooks and contract jobs also run for the blocks they build on. Image and link-check caches are written only on main. `db:test-e2e` and `wasm:test-int` fail in CI instead of skipping when the database image or chromedriver is missing.
- Shell tasks: a single-file `format` runs only the formatters for that file's type, `core_files` accepts `./` prefixes, folders and non-ASCII names, `core_read` passes on its command's failure, `docs:prune` reads `--days 08` as decimal and leaves non-preview folders alone, `docs:preview` keeps the app preview, gh-pages is never started over when origin cannot be read, `release:publish` stops on gh errors and refuses empty notes or a missing `SHA256SUMS`, `release:stamp` finds the version by table, `python-ext:stubs --check` always restores the stub, `agents:compile --check` compiles a scratch copy instead of the checkout, `python:setup` waits for `rust:setup`, `notebooks:test-int` finds nested notebooks and allows none, size-limit skips a site with no JavaScript, `oci:build` and `api:build` build without attestations or `--load` where the image store cannot hold them, and `hello-agentic:init` writes the Cargo and pnpm lockfiles too.
- ty and mypy also check `conftest.py`, `examples/`, `docs/.gen/` and the migrations.
- `hello-agentic:adopt` finds the api, db, contract, notebooks and desktop blocks, skips `target/`, `.next/` and `.astro/`, and reads names from `package.json` when there is no `pyproject.toml` or `Cargo.toml`.
- The generator selects ruff's `RET` rules (not `R`) and drops the mike version selector its own docs never deploy.

### Fixed

- DCO: only same-repo bot PRs and members skip the sign-off check.
- Releases: the release build skips the image, API, desktop, binding and CLI builds that other jobs own, installs the toolchains it needs, and PyPI gets only the package's own wheels.
- Docs CI installs the Rust and Node toolchains the API and web references need; previews also deploy for app-only changes.
- Astro builds into `out/` like Next.js, and the Tauri dev URL follows the framework's port.
- agent-bot-fix runs once per failed same-repo bot commit and never on an agent's own; agent-ci-fix runs on failed main and scheduled workflows; the agents environment admits every branch only when agent review needs it.
- Agents may not run deploy, preview or database upgrade tasks, chain tasks with `:::`, or read `.env` files.
- `agents:compile` pins the gh-aw actions to the tag's commit, works offline, and `--check` compiles in place and restores the lock files.
- The API image carries its migrations, and compose runs a one-shot `migrate` service before the API. `api:serve` honours `API_HOST`.
- The e2e secret test checks that gitleaks itself blocked the commit.
- The web app's static server rejects path escapes and bad encodings, and the Tauri window has a strict CSP.
- copier asks `package_name`, `python_versions` and `agent_engine` only when they apply, and the dead `desktop_signing` question is gone.

## [0.3.0] - 2026-11-22

### Added

- polyglot size: a root package plus language blocks. The `primary` question picks the root: the Python package (as in the python size), the core crate (Rust-first: one root `Cargo.toml` that is workspace and package, the CLI crate renamed `<name>-cli`) or the web app (web-first: its `package.json` is also the pnpm workspace root). Rust-first and web-first roots offer docs, rust, cli, wasm, web and desktop; the Python blocks need the Python root in this release.
- rust block: a Cargo virtual workspace (`Cargo.toml`, resolver 3, edition 2024, shared lints) with the demo's core crate in `crates/core/`, `rust-toolchain.toml`, `deny.toml` and nextest profiles. Verbs: setup, format (rustfmt), lint (clippy with warnings as errors, cargo-machete), test-unit and test-int (nextest, doctests), cov (cargo-llvm-cov), security (cargo-deny), build, compat (cargo-hack on the MSRV), plus `rust:semver`. CI runs quality, an OS-matrix test, coverage, security, compat and build jobs with rust-cache. Copier writes `Cargo.lock` after the first render.
- `examples/polyglot` (published as hello-agentic-polyglot).
- cli block: a clap command line over the core crate (`<name> stats FILE`), published to crates.io as `<name>` and built by dist into archives and shell and PowerShell installers for five targets on each release. Replaces the `rust_cli` question.
- python-ext block: the PyO3 binding (`<name>-core` on PyPI), built by maturin as one abi3 wheel per platform, with pyo3-stub-gen stubs that `python-ext:lint` keeps current. It is a uv workspace member, the root package's `fast` extra uses it, and the root falls back to pure Python without it.
- wasm block: the wasm-bindgen binding in `crates/wasm/`, published to npm as `<scope>/<name>`. `wasm:build` runs wasm-pack and the pinned wasm-opt (`-Oz`), fails over `WASM_SIZE_BUDGET` and packs the tarball into `dist/`. `wasm:test-unit` runs wasm-bindgen-test in Node, and `wasm:test-int` runs it in headless Chrome and then a Vitest browser test (Playwright) on the built package. `wasm:lint` runs clippy for wasm32 and checks the wasm-bindgen CLI matches the crate. CI tests every `node_lts` line on the full matrix.
- node workspace (turned on by the blocks with npm packages): Node and pnpm pins, a root `package.json` and `pnpm-workspace.yaml` with one catalog, a 7-day `minimumReleaseAge` and strict dependency builds, oxlint and oxfmt through `node:lint` and `node:format` (Prettier swap with `NODE_FORMAT`). Copier writes `pnpm-lock.yaml` after the first render.
- npm release job: trusted publishing with provenance of the tarball `release:build` packed, pre-releases on the `next` dist-tag, or a dry run with the new `npm_dry_run` question. `release:stamp` also writes the npm package's version. `repo:apply` creates the `crates` and `npm` environments.
- web block: a static web app in `apps/web/`, Next.js (static export) or Astro by the `web_framework` answer, in strict TypeScript 6. Verbs: types (tsc after `next typegen`, or `astro check`), test-unit (Vitest and Testing Library in jsdom, with an MSW server that fails any unhandled request), build (with a size-limit budget), test-e2e (Playwright with axe on the built site) and docs (TypeDoc markdown in `docs/reference/web/`). With Pages, main deploys the app to `/app/`, and same-repo PRs get `/pr-<n>/app/` scored by Lighthouse CI (reports kept as artifacts). oxlint adds its react, jsx-a11y and nextjs plugins.
- `json_doc` Jinja filter: JSON laid out the way oxfmt writes it, keys in order.
- Rust fuzzing and benchmarks: with `fuzzing`, the core crate gets proptest property tests and a cargo-fuzz target in `crates/core/fuzz/` (its own workspace), run by `rust:fuzz` on nightly and by a weekly CI job that keeps crashing inputs. With `benchmarks`, it gets criterion benchmarks and `rust:bench`. The polyglot example turns both on.
- Package graph: blocks declare `uses` in `block.toml`, and `agents:gen` draws a Mermaid graph of the code blocks in `AGENTS.md` and a new `docs/reference/packages.md`.
- Render matrix: a `stack` factor (crates, wasm-astro, all, rust-first, web-first) and an `every` registries value put the polyglot blocks in the pairwise (36 cases) and full (80 cases) sets; the `all` stack turns on every block, so it needs oci, and the rooted stacks leave oci and Python out.
- `hello-agentic:adopt` reads Cargo workspaces (clap, PyO3 and wasm-bindgen crates, criterion and proptest) and Next.js or Astro apps, finds `cargo publish` and `npm publish` steps, and takes names and authors from `Cargo.toml` when there is no `pyproject.toml`. A repo rooted on a crate or a web app adopts with that primary, leaving off the blocks it cannot offer and listing a root `src/main.rs` for review.
- Guide: Polyglot Repos (layout, toolchains, the demo on each surface, releases and matrix coverage).
- api block: a FastAPI service in `apps/api/` over the root package (`GET /health`, the demo's `POST /stats`), a uv workspace member installed by `python:setup`. `openapi.json` is committed and `api:lint` fails when it drifts (with hadolint on `apps/api/Dockerfile`). `api:build` builds the API wheel and its own image (`<repo>-api`, Docker Hardened Images, nonroot, port 8000), `api:test-e2e` starts the image and checks `/health` and the schema it serves, and `api:serve` runs it with reload. compose gains an `api` service; main pushes `:dev` and releases push the version tags to GHCR.
- db block: SQLModel tables in the API package (the demo stores each analysis: `POST /analyses`, `GET /analyses/{id}`) with Alembic migrations in `apps/api/migrations/`. `db:revision` writes a migration from the models, `db:lint` fails when the models and migrations differ (`alembic check` on SQLite), `db:test-int` runs every migration up, down and up again, and `db:test-e2e` does the same on a throwaway Postgres container. compose gains a Postgres service (Docker Hardened Images, read-only, healthchecked) that the API waits for; `hello-agentic:strip` drops the demo table and migration and refreshes `openapi.json`.
- contract block: a typed TypeScript client for the API in `packages/client`, generated by Hey API from the committed `openapi.json` on every setup and build (never committed, so it cannot drift), compiled to `dist/` and tested with Vitest and MSW. The API names operations after their route functions (`health()`, `createAnalysis()`) and allows the browser origins in `API_CORS_ORIGINS`. With web and db, the web app depends on the client: built with `WEB_API_URL`, it saves an analysis and reloads it from `?analysis=<id>`, and Playwright tests that against a live API on a throwaway database.
- notebooks block: marimo notebooks in `notebooks/` over the root package (offered in the python size too), linted by `marimo check --strict` and run headless by `notebooks:test-int`; the demo charts the most common words with altair, from the API's `POST /stats` when `API_URL` is set. marimo and altair come from a `notebooks` dependency group.
- desktop block: a Tauri 2 app in `apps/desktop` around the web app's static build, its crate in a Cargo workspace of its own (own lockfile and Dependabot entry, so the rust jobs never need the webview libraries). `desktop:lint` and `desktop:test-unit` run clippy and cargo test, `desktop:build` makes unsigned installers, PRs build a .deb, and releases build installers on Linux, macOS and Windows and attach them to the GitHub release. block.toml ecosystems accept `ecosystem@subfolder` for such lockfiles.
- Release flow for Rust: `release:stamp` writes the tag's version into the Cargo workspace before builds and publishes (until gitversioned stamps Cargo), a wheel matrix and a CLI matrix in `release.yml`, a crates.io job (trusted publishing, or a dry run with `crates_dry_run`), and cargo-about in the third-party notices. `rust:build` runs `cargo publish --dry-run`.
- Change filters follow the package graph: a block's jobs also run when a block it requires changes.
- `py_str` Jinja filter: a Python string literal wrapped to ruff's line length.
- `maintainer` question: the GitHub user, or `org/team` for an organization, that owns `CODEOWNERS`, approves releases and is named in MAINTAINERS and GOVERNANCE. It defaults to `owner`; `repo:apply --check` now reads team reviewers back by slug.
- `pr-title.yml`: the title check runs on its own on `edited`, so fixing a title never restarts the pipeline. `pr / title` joins `ci-ok` as a required check.
- `oci-quality` CI job (hadolint, dclint, `docker compose config`), which runs on fork PRs too.
- `docs:deploy --default <alias>`: the site root redirects to a version. The first deploy sets it, and releases move it to `latest`.
- Hidden `agents:hook` task that runs an agent hook at the repo root from any folder, for Antigravity.
- `hello-agentic:adopt --vcs-ref` and `--source` on the mise task. Adopted repos record `gh:markurtz/hello-agentic` and the latest release tag.
- `shell_quote` Jinja filter.
- CI agent jobs, built with GitHub Agentic Workflows (gh-aw, pinned in mise): each intake channel the `agent_intake` and `agent_review` answers turn on ships an `agent-<job>.md` source and the `.lock.yml` gh-aw compiles from it. `agent-issue` (`/agent` on an issue or the `agent:ready` label) opens a draft PR, `agent-pr` (`/agent` on a PR) pushes to its branch, `agent-review` comments on PRs (every PR, or `/review` and `agent:review`), `agent-ci-fix` takes `ci-failure` issues, `agent-bot-fix` makes one attempt on a failing Dependabot, copier or mise bump PR, `agent-triage` labels new issues daily and `agent-health` files a weekly health report. Each job runs `mise run setup`, gets only the hosts its blocks need, writes through gh-aw safe outputs (protected paths go to a maintainer) and stops past `.config/agents.toml` `[limits] daily_runs`. Only admins, maintainers and writers can start one. `agents:compile` compiles them (pinned to the gh-aw-actions release) and `mise run gen` keeps them current; `agents:gen` copies the engine and limits from `.config/agents.toml` into each source.
- `agents:verify` and a weekly `agents-verify.yml` (agent-ready badge): `mise run setup` finishes in a bare `ubuntu:24.04` container with no input in under five minutes, every root verb in `AGENTS.md` passes, and the agent files, skill links and lock files are current. `agents:links` restores the skills folder links (run by setup). Block `block.toml` files declare the `system` packages and network `hosts` the check and the CI agents use.
- Block skills in `.agents/skills/` for python, rust, web, api and db, and desktop; `docs/agents/` gains cloud sessions and scheduled jobs pages.
- `.config/actionlint.yaml` (with the agent jobs): actionlint skips the newer Actions keys gh-aw writes; zizmor ignores the compiled jobs' comment triggers (gated on roles) and their pinned engine CLI installs.

### Changed

- One CI agent engine: `.config/agents.toml` `[engine] default` is compiled into the agent jobs, so the per-run `AGENT_ENGINE` variable, the `/agent:<engine>` command and the `agent:<provider>` labels are gone (gh-aw needs a static engine). `SECRETS.md` lists only that engine's key, and the agent labels are `agent:ready`, `agent:review`, `agent` and `health-report`.
- Bot pull requests are DCO-exempt only when GitHub reports a Bot author or the author has write access. copier update PRs carry the `deps` label like the other bot PRs.
- Long descriptions no longer break `python:lint`: the CLI help string wraps, and so does the package docstring.
- Package folders' AGENTS.md link the root AGENTS.md relatively, so lychee resolves them.
- copier stages a fresh render (`git add --all`), so generated files in gitignored folders are ignored before the first commit too.
- `hello-agentic:strip` refreshes Cargo.lock and the binding's stubs and runs the formatters after cutting the demo.
- `hello-agentic:strip` keeps one test in each crate and app (the core crate's `VERSION`, the CLI's `--version`, the web app's `src/lib/site.ts`).
- REUSE annotates `.pytest_cache/` like `__pycache__/`, which pytest can write while reuse runs.
- The root image syncs with `--frozen` and the workspace members' `pyproject.toml` when the uv workspace has members, which `--locked` could not do without their sources.
- The rust quality job installs the pinned cargo-machete.
- Dependabot reads cargo and npm workspaces at the root.
- `BOTS_APP_CLIENT_ID` is a repository variable, not a `bots` environment one, because a job-level `if:` cannot see environment variables. The scheduled bot jobs were always skipped before.
- `pr.yml`, `main.yml` and `nightly.yml` pass secrets to `ci.yml` when the oci block is on, so the DHI login reaches `oci-build`.
- `core-quality` and `core-derived` run on every PR, and `core-test-int` also runs on docs changes. `oci-build` also runs on Python changes, and `python-test-docs` on core changes.
- `ci:full` and `ci:full-os` labels are read live from the API, so a re-run after labelling works.
- PR previews check the PR author from the API, not the run's actor, so re-running a bot's PR run never publishes its site.
- `check:fast` runs its checks as sub-invocations, because mise does not pass a task's env to its `depends`. `CHANGED_ONLY=1` now applies.
- Antigravity hooks: `SessionStart` and `Stop` take flat handler lists, every command runs through `agents:hook` at the repo root, `format-edited` answers `{}`, and the stop hook answers `{"decision": "stop"}`. The stop hook runs at the repo root, keeps its retry count in the main `.git` folder (so it works in worktrees), lets the agent stop outside git, and skips the checks when Cursor or Antigravity report a cancelled or failed run.
- Variadic task arguments (`[files]...`, `[args]...`, `--label`, `--add`, `--remove`, aliases) are split the way mise quotes them, so names with spaces and pytest `-k "a and b"` work.
- `python:test-e2e` stops when `PYTHON_WHEEL` is missing or fails to install, instead of testing the editable copy.
- `docs:prune` accepts only numbers for `--pr`, `--days` and `--open`.
- Compose's local override runs the image `oci:build` made (`pull_policy: never`) instead of building without a wheel. The Dockerfile needs exactly one wheel and uses the uv minor version the pins use (0.13).
- lychee skips the PyPI project page and badges, which 404 until the first release.
- TOML values are written as UTF-8, with no surrogate-pair escapes, and REUSE.toml and the other TOML files quote the project name safely.
- Protected paths add `.github/actions/**`, the scanner configs, `mise.toml`, `.mise/tasks/core/security` and `LICENSES/**`. Claude's settings deny `git diff`/`git log --output` and reading `.env`.
- The workflow token can no longer approve pull requests. CodeQL also scans Python when the python block is on, and Scorecard publishes only for public repos.
- The bots token gets `issues: write` for the mise bump and `contents: read` for the settings drift check.
- A `release.yml` dispatch on a branch no longer closes an open release failure issue.
- SECURITY.md and CODE_OF_CONDUCT.md never point reporters at a public issue.
- `hello-agentic:adopt` keeps `scripts/` for review instead of deleting it. When the block that replaces a legacy file is off, that file is also kept for review. It detects `docker-compose.yaml` and `compose.yml`.
- The loguru codemod removes multi-line imports whole and adds `import logging` past an aliased one. It defines `logger` after the leading imports. It reports loguru extras passed as keywords, string levels in `logger.log`, `*args` and escaped braces.
- Matrix cases render with exactly their answers, so the answers they leave out take their defaults.

## [0.2.0] - 2026-11-22

### Added

- Python block and the python size (now the default): a root package in `src/<pkg>/` with a typer and rich CLI and stdlib logging, `pyproject.toml` built with hatchling and gitversioned, uv dependency groups, `.python-version` at the oldest supported version, and the `python:setup`, `format`, `lint` (ruff with the S rules, validate-pyproject), `types` (ty, mypy swap), `test-unit`, `test-int`, `test-e2e`, `test-docs` (Sybil) and `cov` verbs. CI runs the tests over the Python and OS matrix (oldest and newest on PRs, everything nightly, `ci:full-os` adds macOS and Windows), with pre-release Pythons allowed to fail. Post-render tasks write `uv.lock`.
- The `examples/python` answers for hello-agentic-python.
- The text-stats demo in the python size: a `stats` command over a file or URL (httpx, mocked with respx in tests), a frozen pydantic result model, pydantic-settings `Settings` with an env prefix and optional OpenTelemetry logging, unit, integration and end-to-end tests (with hypothesis profiles when `fuzzing` is on), `examples/text-stats/` run by the e2e tier, and a Sybil-tested README sample.
- `hello-agentic:strip` task that removes the demo: files marked `hello-agentic:demo-file:`, regions between `>>> hello-agentic:demo` and `<<< hello-agentic:demo`, and lines ending in a `hello-agentic:demo` comment. It is idempotent and the e2e tier proves `check` passes after it.
- Python build and release: `python:build` (uv build, twine, check-wheel-contents and pydistcheck, then the wheel's CLI in a clean environment), the `build` CI stage uploading the wheel that the e2e stage tests (`PYTHON_WHEEL`), `release:notices` writing the runtime dependencies' licenses with pip-licenses, `release:build` running every package build and checking the wheel carries the tag's version, and a `pypi` release job with trusted publishing in a `pypi` environment. The new `pypi_repository` question picks PyPI or TestPyPI; the python showcase uses TestPyPI.
- Python form of the docs block: `python:docs` (the new `docs` verb, run by `docs:build` and `docs:deploy`) writes a mkdocstrings page per public module and a CLI page from `typer ... utils docs` into gitignored `docs/reference/`; a griffe extension renders Sphinx `.. code-block::` examples as fenced code, and the generator's own docs use the same extension. With python on, Zensical and mkdocstrings-python come from the uv `docs` group instead of a mise pin, and `docs:deploy` gives mike the locked docs group.
- oci block (on by default in the python size, offered in general): a multi-stage `Dockerfile` on Docker Hardened Images (a `-dev` build stage with uv installing the locked runtime dependencies and the checked wheel, a runtime stage with no shell running as nonroot), an allowlist `.dockerignore`, `compose.yaml` with local and deploy overrides, and the `oci:lint` (hadolint, dclint, `docker compose config`), `oci:format`, `oci:build` (buildx with SBOM and provenance), `oci:test-e2e` (container-structure-test) and `oci:security` (trivy image) tasks, which skip with a note without Docker or a dhi.io login. CI builds and tests an amd64 image on PRs; with `ghcr` in `registries`, `main.yml` pushes a multi-arch `:dev` image and releases push `X.Y.Z`, `X.Y`, `X` and `latest` with a GitHub attestation. New `dhi` and `ghcr` environments, and Dependabot reads dhi.io tags through a registry entry. The python showcase turns oci and GHCR on.
- Render matrix for the generator: `hello_agentic.matrix` builds about 20 pairwise cases that hold every legal pair of answer values, and a full set of every legal size, block and registry combination. The integration tier renders the pairwise cases, `mise run test-matrix` runs `setup` and `check` in each, `mise run matrix` lists them, and generator CI runs the pairwise set on PRs and the full set nightly.
- `hello-agentic:adopt` in the generator: infers answers from an existing repo (pyproject, git remote, LICENSE, the files present and the workflows), renders the template without the demo, plans the moves for older layouts, converts loguru to stdlib logging where it is mechanical, and writes a draft answers file and PR checklist. `--apply` does it on a `hello-agentic/adopt` branch, with a `.rej` diff next to every file the repo already had.
- Migrations: `_migrations` in `copier.yml` run idempotent, standard-library steps from `src/hello_agentic/migrations/` when an update crosses their version. v0.2.0 raises uv pins older than 0.13.9 and moves `tests/python/<tier>` to `tests/<tier>`.
- Update and lifecycle tests: migrations run, skip and keep newer pins; copier's post-render tasks; `hello-agentic:strip` followed by `hello-agentic:update`; and `hello-agentic:blocks` adding and removing blocks.
- Coverage in the PR report: on pull requests `python:cov` also measures the changed lines with diff-cover (`COVERAGE_BASE`), and `pr-report.yml` posts the overall and changed-line percentages, reading only those numbers from the PR run.
- A Question issue form when GitHub Discussions is off, so SUPPORT.md no longer sends questions to a chooser with no place for them.
- `mise run self` in the generator: renders the template with the generator's own answers (`.config/self.yml`) and copies the shared tool configs (editor, git attributes, typos, rumdl, taplo, lychee, zizmor) into the repo, with a short overlay for its template folders. `--check`, CI and the integration tier fail when they drift, or when a tool pin differs from the one renders get.
- The generator's docs site checks its links (`docs:test-int`), builds strictly, and deploys to GitHub Pages from `docs.yml`; Dependabot covers the generator's actions and uv dependencies.
- The README of a package on PyPI gets an install section and a PyPI badge.

### Changed

- uv is pinned at 0.13.9: 0.11 only knew Python 3.15 betas, so a render that supports only 3.15 got a beta interpreter.
- Antigravity is a provider, on by default: it reads `AGENTS.md` and `.agents/skills/` itself, and `agents:gen` writes `.agents/hooks.json` (setup, format-on-edit and check-before-stop hooks) and `.agents/mcp_config.json`. Gemini CLI stays supported but now loads `AGENTS.md` through `context.fileName` in `.gemini/settings.json` instead of a `GEMINI.md` import, which Antigravity would have read as a second copy. Antigravity keeps permissions only in each user's settings, so no allowlist is rendered for it.
- Agent permissions: Claude allows `mise run <task>` only for tasks that stay in the checkout (release, repo, deploy, preview and template tasks always ask) and no longer allows `mise exec`; Cursor allows no shell commands, since its rules match only the first word. The stop hook runs through `.agents/hooks/check-before-stop.py`, which sends Claude back with exit 2, gives Cursor a `followup_message`, and lets the agent stop when the hook already sent it back once. Claude's setup hook runs on `startup` only. Copilot and Gemini read `.agents/skills/` natively, so their skill links are gone.
- `release.yml` runs only from a tag push (no manual tag input), names the git archive `-source.tar.gz` so it never replaces the sdist, attests the SBOM, and publishes the GitHub release and the docs in their own jobs. The failure notice uses the job token, so it works on tags and before the bots app exists.
- Jobs that need the bots app (`mise-bump`, `template-update`, settings drift) skip until `BOTS_APP_CLIENT_ID` is set, and the release-tags ruleset lets the bots app and admins through.
- `pr.yml` runs on opened, synchronize and reopened only, adds the `deps-dev` scope, and Dependabot groups split development and production updates with `chore(deps)` and `chore(deps-dev)` titles. Dependabot auto-merge covers patch and minor updates to development dependencies, actions and Docker digests, opened by Dependabot.
- Workflows push to gh-pages with `gh auth setup-git` in the one step that needs it, and previews skip bot authors.
- `hello-agentic:init` writes `uv.lock` for Python renders, and the quickstart runs `mise trust && mise install` first.
- Managed headers no longer carry the template version (`.copier-answers.yml` records it), so updates stop rewriting every header.
- The `year` question is asked and recorded, so `copier update` no longer moves the NOTICE year; the examples pin 2026.
- Python 3.15 is final, so no CI cell is allowed to fail; PR runs always test the newest final Python. Node LTS lines are offered newest first (26, 24).
- The OpenTelemetry extra uses the handler from `opentelemetry-instrumentation-logging` (the SDK's own is deprecated) and sends records to the global logger provider.
- Log levels match in any case (`DEBUG` or `debug`).
- Rendered files no longer cite the generator's spec sections or phases, and a test keeps it that way.
- New validators: `author_email` must look like an address, and `agent_engine` must be an enabled provider.
- The weekly workflow swaps mypy for ty when python is on, and its full link check runs only with the docs block.
- The uv cache in CI lives under the runner's temp folder on every OS and is keyed by architecture.
- CI filters: every root file and the agent, editor and dev container folders run the core jobs, so a PR never skips every check; secret and vulnerability scans run on every PR; the docs jobs also run when Python changes, and `python:test-docs` when the docs change.
- The Python test matrix cells install only uv (the other tools are skipped), and jobs that fill the uv cache prune it on `main` before it is saved.
- NOTICE holds only the attribution lines Apache-2.0 asks every redistribution to carry; the REUSE and third-party license notes moved to the README's License section.
- Release docs agree: DEVELOPING.md, GOVERNANCE.md, the CHANGELOG header and the release skill describe the `release-manual` path in use today, and the release pull request as what `RELEASE_PR_ENABLED` turns on.
- AI_POLICY.md and GOVERNANCE.md describe the enforcement that exists (verified bot signatures, sign-off on web commits, `needs-human` on protected paths) instead of approvals the rules do not require. Policy, licensing and release-task files are now protected paths.
- The README links to AGENTS.md and REUSE.toml with full URLs, so they work on PyPI.
- `hello-agentic:adopt` reads publish steps in local actions (`.github/actions/`), does not count `ghcr.io/pypa/` as a container push, skips loguru in folders it removes, and lists manual items by line. Dry runs on disdantic and git-versioned now infer PyPI and GHCR.
- The generator pins uv 0.13.9 like its renders, runs on pinned runner images, checks `reuse` through uv only, and swaps mypy in with a pinned range.

### Migrations

`copier update` runs these when it crosses v0.2.0; both are safe to run again.

- uv pins older than 0.13.9 in `.config/mise/conf.d/core.toml` are raised to 0.13.9. A newer pin, or one set to `latest`, is kept.
- `tests/python/<tier>` moves to `tests/<tier>`. A file that would overwrite one already there stays put and is reported.

### Fixed

- `hello-agentic:blocks --add` and `--remove` passed the new selection as a string copier read character by character; it now uses a data file.
- Turning the docs block off removes `docs/agents/index.md`, which `agents:gen` no longer writes, instead of leaving a page with dead links.
- The update test from the last release no longer skips in generator CI, which now fetches tags.
- End-to-end tests that commit, branch or edit files work on scratch copies, and each example's render is set up once instead of once per worker.
- `zensical.toml` no longer ends in a blank line when the python block is on and Pages is off.
- Agent hooks keep syntax that runs on any Python 3.11 or newer: ruff formats `.agents/hooks/` for 3.11 even when the project supports only newer versions.
- A fresh checkout's first `check` no longer fails REUSE on `__pycache__` files that the unit tests write while reuse runs, and `reuse lint` now lists each problem instead of failing silently.
- Conditional tool pins render as `python.toml` and `docs.toml` instead of a bare `.toml`.
- `.cursor/cli.json` is no longer gitignored, so a fresh clone passes `gen --check`.
- `repo:pr` adds labels with `--add-label` when it edits an existing PR, skips the push when the branch is unchanged, and warns when auto-merge cannot be turned on.
- `docs:build` passes with `pages` off: llms.txt and the mike version selector need `site_url`, so they render only with Pages.
- `repo:apply` handles team and org reviewers, more than 100 items in a list, label case, and endpoints that answer 404 when a feature is off.
- Codex MCP servers with table values render as valid TOML.
- The configuration page and AGENTS.md no longer show demo markers as descriptions, and `hello-agentic:strip` also removes the demo section of DEVELOPING.md.
- `read_source` reports a file that is not UTF-8 as a `SourceError`.
- `.editorconfig` gives the Python file tasks four spaces instead of tabs; yamlfmt excludes match with doublestar globs; ruff sorts imports before formatting; the mdformat swap keeps front matter.
- The ruff rule set selects `RET` (the `R` selector matched nothing useful).
- SECURITY.md and CODE_OF_CONDUCT.md no longer point to GitHub direct messages, which do not exist; they use the author email when one is set.
- Only one ci-failure issue opens per workflow when two runs fail together.
- The wheel no longer ships the license text twice, and sdist include patterns are anchored at the root.
- CLI help no longer loses `(default: settings)`, which rich read as markup.
- `python:setup` installs every extra, so type checks see optional imports such as OpenTelemetry.
- `agents:gen` writes skill links with forward slashes, accepts a link git checked out as a plain file (Windows without symlinks), says how to enable symlinks when it cannot make one, and writes LF line endings on every OS, as `repo:gen` does too.
- The format-on-edit hook finds the repo from `CLAUDE_PROJECT_DIR`, the event's `cwd` or git, not the folder it was started from, and passes forward-slash paths.
- The PR protected-path check also catches a protected file renamed away, through its old name.
- Docs link checks resolve links to a folder's `index.html`, fragments included, so anchors into other pages are checked instead of failing.
- The rendered docs macros leave links inside fenced code blocks alone; the generator's community pages rewrite their links for the site the same way, and its question reference lists choices and shows Jinja defaults as computed.
- The generator's wheel no longer ships `LICENSES/Apache-2.0.txt` next to an identical `LICENSE`.

## [0.1.0] - 2026-11-21

The first release: the generator skeleton and the general size (core and docs blocks).

### Added

- Generator skeleton: copier questions, the block framework, and the blocks, names, versions and fmt Jinja extensions.
- Composition shells for `mise.toml`, tool pins, `.config/blocks.toml`, `.gitignore` and `pr.yml`.
- `examples/` with the general and minimal answers, the `hello-agentic` CLI, and unit and integration tests.
- The generator's Zensical docs site.
- REUSE-compliant licensing: two-line SPDX headers, NOTICE, REUSE.toml and LICENSES/, in the generator and in every render.
- Core block: community and policy files (README, CHANGELOG, CITATION.cff, CODE_OF_CONDUCT, CONTRIBUTING, DEVELOPING, SECURITY, SUPPORT, GOVERNANCE, MAINTAINERS, AI_POLICY), issue forms (bug, feature, agent-task), the PR template, `.config/` tool configs, editor and devcontainer settings, and the `core:format`, `core:lint`, `core:security` and `core:test-int` file tasks.
- `repo_name` question for repos whose GitHub name differs from the slug (for example `hello-agentic-apache2.0`).
- End-to-end tests that render each example and run its own setup, verbs and git hooks.
- Docs block (general form): `zensical.toml`, the standard `docs/` tree with community pages included from the root files, a configuration page generated from `.env.example`, `llms.txt` at build time, and the `docs:build`, `docs:serve`, `docs:test-int` and `docs:deploy` (mike for Zensical, pinned) tasks.
- Derived files: `.config/agents.toml` from the answers, seven agent skills, the format-on-edit hook, and the `agents:gen` and `repo:gen` uv scripts that write AGENTS.md, the provider files, `docs/agents/`, CODEOWNERS, Dependabot, labeler and path filters, SECRETS.md, the label list and the `.gitignore` block section, all drift-checked by `mise run check`.
- Workflows and settings: the `setup` and `ci-failure` composite actions; a reusable staged `ci.yml` (changes, quality, functional, integrity, build, e2e, with stage gates) called by `pr.yml`, `main.yml` and `nightly.yml`; `weekly`, `release-pr` (off behind `RELEASE_PR_ENABLED`), `release`, `release-manual`, `security`, `maintenance`, `pr-report` and `previews`; every action SHA-pinned and checked by actionlint and zizmor. `.github/settings.toml` with `repo:apply` (`--dry-run`, `--check`, `--issue`), plus the `release:*`, `repo:pr`, `hello-agentic:update`, `docs:preview` and `docs:prune` tasks.
- `hello-agentic:init` task that turns a "Use this template" copy of a showcase into a new repo: it renders the same template version fresh under new answers and replaces the showcase's files.
- `hello-agentic:blocks` task to add or remove blocks in a rendered repo through `copier update`, and a pinned copier (with copier-template-extensions) in the core tools so `hello-agentic:update` needs nothing installed globally.
- Committed snapshots of every example render (`tests/snapshots/`, refreshed with `mise run snapshots`), a `copier update` integration test across two template releases, edge-case render variants, and tests of the rendered Python tasks and hooks.
- End-to-end tests that the git hooks block a commit holding a token and that `docs:prune --open` removes closed PRs' previews.
- The generator's own community files (CONTRIBUTING, DEVELOPING, CODE_OF_CONDUCT, SUPPORT, SECURITY) and CI workflow, with the end-to-end tier on Linux and on macOS's bash 3.2.

### Changed

- CI agent channels, the `agents` environment, agent labels and engine secrets render only once the CI agent workflows ship; until then the agents page says so.
- The python and polyglot sizes are listed as later releases and refused by a validator, instead of failing deep in the render.
- Post-render tasks install uv before `mise run gen`.
- NOTICE and CITATION.cff use `license_holder` and `author_email`; CITATION.cff splits the author into given and family names.
- `docs:preview` builds the site when `--site` is not given and fails when a given folder is missing.

### Security

- `pr-report` and `previews` run only default-branch code and read the PR number, files and preview availability from the API (the new `pr-info` action), never from PR artifacts.
- `repo:pr` pushes through `gh auth setup-git` instead of putting the token in the remote URL.
- Dependabot auto-merge only acts on PRs from this repository, following GitHub's documented `pull_request` pattern.
- Preview deploys and prunes run in the `pages` environment.

### Fixed

- Rendered shell tasks run on bash 3.2: no `mapfile`, guarded empty-array expansions, and a gh-pages bootstrap that works without `git worktree add --orphan`.
- Temporary files and worktrees are removed by `EXIT` traps.
- The merge-conflict scan includes untracked files; release refs resolve for manual runs; the gh-pages concurrency group renders only with docs and pages.
- Snapshots mask the generator's local path, so they match on any machine.
- TOML keys with dots or spaces are quoted; registry name checks use each registry's own name; `agents:gen` reads quoted and folded skill descriptions.
