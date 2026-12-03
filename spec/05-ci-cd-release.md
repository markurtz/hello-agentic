<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# 05 CI/CD, Release and Repo Settings

This document covers how a rendered repo runs CI on GitHub Actions, how it releases and publishes, how dependencies stay current, and how its GitHub settings are kept as code. The agent workflows (`agent-*.md`) are covered in [06 Agent Layer](06-agent-layer.md).

## 1. Principles

| # | Principle | Requirement |
| :-- | :-- | :-- |
| P1 | CI runs verbs | Every CI step that checks code runs `mise run <block>:<verb>`. Workflows never inline a tool's command, so local runs and CI runs cannot drift apart. |
| P2 | One pipeline | `ci.yml` is a reusable workflow (`workflow_call`) that holds every check. `pr.yml`, `main.yml` and `nightly.yml` call it with different inputs. |
| P3 | One required check | `ci-ok` is the only required status check. It passes only when every job it needs succeeded or was skipped on purpose. |
| P4 | Least privilege | Each workflow sets `permissions: {}`, and each job grants only what it uses. `persist-credentials: false` is set on every checkout. |
| P5 | Pinned actions | Every `uses:` names a full commit SHA with a `# vX.Y.Z` comment. Settings require SHA pinning and allow only listed actions. |
| P6 | Hardened runners | The first step of every Linux job is `step-security/harden-runner` with `egress-policy: audit`. |
| P7 | No long-lived publish secrets | PyPI, crates.io, npm and GHCR publish through OIDC trusted publishing or `GITHUB_TOKEN`. The only stored secrets are the bots app key, the Docker Hardened Images read token and the agent engine keys. |
| P8 | Bots app token | Automation that must start other workflows (release tags, Renovate PRs, drift issues, coverage baseline) mints a short-lived GitHub App token from `BOTS_APP_CLIENT_ID` and `BOTS_APP_PRIVATE_KEY`. Every such job is skipped while `vars.BOTS_APP_CLIENT_ID` is empty. |
| P9 | Failure notices | Every scheduled or push workflow ends with a `ci-failure` job that uses `.github/actions/ci-failure`. A failed run opens one `ci-failure` issue per workflow, or comments on the open one. The next green run closes it. |
| P10 | Cache trust | `.github/actions/setup` installs the mise tools and restores the uv cache with a trust level: `write` on main and the weekly run, `read` on PRs and `none` for release and publish jobs. |
| P11 | Timeouts | Every job sets `timeout-minutes` (5 for gates, 10 to 30 for checks, 45 for heavy builds). |
| P12 | Runners | `ubuntu-latest` by default and `ubuntu-slim` for tiny gate jobs. `ubuntu-26.04` and `ubuntu-26.04-arm` are used where a version is named. The matrix OS set is listed in §3.2. |

## 2. Workflow Inventory

| File | Name | Triggers | Purpose |
| :-- | :-- | :-- | :-- |
| `ci.yml` | ci | `workflow_call` (`full`, `matrix`, `cache`) | The stage pipeline (§3) |
| `pr.yml` | pr | `pull_request` (opened, synchronize, reopened), `merge_group` | `labels` (reads `ci:*` labels live), `dco`, `protected-paths` (advisory annotations), `title`, then `ci`, then `ci-ok` |
| `pr-title.yml` | pr-title | `pull_request` (opened, edited, reopened, synchronize), `merge_group` | Conventional Commits title check with `amannn/action-semantic-pull-request`. A title edit re-runs the failed title job in `pr.yml` |
| `pr-report.yml` | pr-report | `workflow_run` of pr | Runs main's own copy with a write token. Labels by path (`labeler.yml`), labels protected-path changes `needs-human` and upserts one report comment. The only thing it reads from the PR run is coverage numbers, which it validates |
| `previews.yml` | previews | `workflow_run` of pr (success) | For same-repo PRs opened by a person: publishes the site at `/pr-<n>/` and the app at `/pr-<n>/app/` on `gh-pages`, then runs Lighthouse CI. Fork and bot PRs get artifacts only |
| `main.yml` | main | `push` to main | `ci` with `full: true`, then `/dev/` docs, `dev` images and the coverage baseline PR |
| `nightly.yml` | nightly | daily 06:00 UTC, dispatch (`force`) | Skipped when main is unchanged since the last green nightly. Runs the full `ci`, a full-history secret scan and the `nightly` GHCR image tag. PyPI and npm never get nightlies |
| `weekly.yml` | weekly | Sunday 07:00 UTC, dispatch | Each swap through its verb, the full link check, the examples with network, fuzzing (rust with `fuzzing`) and settings drift |
| `security.yml` | security | push to main, Monday 05:00 UTC, dispatch | CodeQL (`actions` plus each language present: python, javascript-typescript, rust), OpenSSF Scorecard, and `core:security` online over the full history |
| `maintenance.yml` | maintenance | daily 05:00 UTC, 2 January 09:00 UTC, PR closed, dispatch (`job`) | Preview cleanup, stale issues and PRs, the yearly policy review issue and the yearly `gh-pages` reset |
| `renovate.yml` | renovate | every 4 hours (minute 17), dispatch, Dependency Dashboard issue edits | Self-hosted Renovate with the bots app token (§6) |
| `release-pr.yml` | release-pr | push to main, dispatch | Maintains the `release: vX.Y.Z` PR on `release/next` and tags when it merges. Gated by `vars.RELEASE_PR_ENABLED == 'true'` (off until gitversioned ships `release-pr`) |
| `release-manual.yml` | release-manual | dispatch (`version`) on main | The interim release path. Checks that CHANGELOG.md has the section, then tags main with the bots app token |
| `release.yml` | release | push of a `v*` tag, dispatch on a tag | Verify, build, approve, publish, GitHub release, docs (§5) |
| `agents-verify.yml` | agent-ready | Sunday 08:00 UTC, push to main touching template answers or agent files, PRs touching agent files, dispatch | `agents:verify` in a bare Ubuntu container (not on PRs), plus agnix. The workflow name is the README badge text |
| `copilot-setup-steps.yml` | copilot-setup-steps | dispatch, PRs that change it | Generated (only when Copilot is a provider) so Copilot's agent installs the tools with `mise run setup` |
| `agent-*.md` and `.lock.yml` | see [06](06-agent-layer.md) | | gh-aw agent workflows, compiled by `agents:compile` |

Composite actions in `.github/actions/`:

| Action | Purpose |
| :-- | :-- |
| `setup` | Installs mise and the pinned tools (`jdx/mise-action`), restores caches at the chosen trust level, and adds `Swatinem/rust-cache` when Rust is on |
| `ci-failure` | Opens, comments on or closes the per-workflow `ci-failure` issue |
| `pr-info` | Resolves the PR number, head SHA and author for `workflow_run` jobs from the API, never from the PR's own files |

## 3. The Stage Pipeline (`ci.yml`)

### 3.1 Stages

Jobs are grouped into stages. Each stage ends in a `stage-<name>` gate job with `if: always()`, which fails when any job it needs failed or was cancelled. Each job in the next stage `needs` the previous gate, so a failing stage stops the later ones.

| Order | Stage | Jobs (`<block>-<kind>`, named `<kind> \| <block>`) |
| :-- | :-- | :-- |
| 0 | changes | `changes`: `dorny/paths-filter` with `.github/filters.yml` (generated). It outputs `shared` plus one flag per block |
| 1 | quality | `core-quality` and `core-security` (always run), then `<block>-quality` (format check, lint, types) for each block with code, and `<block>-types` for contract and web |
| 2 | functional | `python-test` (matrix), `python-test-docs`, `python-cov`, `api-test`, `rust-test` (OS matrix), `rust-cov`, `contract-test`, `db-test`, `web-test`, `docs-test-int` (links and prose), `notebooks-test`, `python-ext-test` (OS matrix), `wasm-test` (Node matrix), `wasm-test-browser` |
| 3 | integrity | `core-derived` (`gen --check`, and `self` drift in the generator), `rust-security`, `rust-compat` |
| 4 | build | `<block>-build` for oci, python, api, rust, cli, web, desktop, docs, python-ext and wasm, plus `python-ext-wheels` (only with `matrix: full`) |
| 5 | e2e | `examples` (only with `full`), `python-test-e2e` (installs the built wheel, matrix), `cli-test-e2e`, `db-test-e2e` |

The blocks a render does not enable have no jobs. `stage-*` gates list exactly the jobs that exist.

### 3.2 Inputs, Path Filters and Matrices

| Input | Values | Effect |
| :-- | :-- | :-- |
| `full` | boolean (default false) | Runs every block's jobs. Without it, a block's job runs only when `changes.outputs.<block>` or `shared` is true. `shared` covers `mise.toml`, `.config/mise/**`, `.github/workflows/**`, `.github/actions/**` and lockfiles shared by blocks |
| `matrix` | `pr` (default), `os`, `full` | `pr`: the oldest and newest Python and the first Node line, Linux only. `os`: `pr` plus macOS and Windows. `full`: every Python and Node version on `ubuntu-latest`, `ubuntu-26.04-arm`, `macos-latest` and `windows-latest` |
| `cache` | `none`, `read`, `write`, empty | The setup action's cache trust level |

| Caller | `full` | `matrix` |
| :-- | :-- | :-- |
| `pr.yml` | false, or true with the `ci:full` label | `pr`, or `os` with the `ci:full-os` label |
| `pr.yml` on `merge_group` | true | `pr` |
| `main.yml` | true | `pr` |
| `nightly.yml` | true | `full` |

Labels do not restart CI. After adding a `ci:*` label, re-run `pr.yml`, which reads the labels live.

### 3.3 Concurrency

PR workflows cancel the previous run for the same PR (group `<workflow>-<ref>-<PR number>`). A re-run (`run_attempt > 1`) gets its own concurrency group, so it never cancels the newest push. Release, publish and Renovate jobs never cancel.

### 3.4 `ci-ok`

`ci-ok` needs `labels`, `title`, `dco`, `protected-paths` and `ci`. It uses `re-actors/alls-green`. On `merge_group` it allows `title`, `dco` and `protected-paths` to be skipped. The `merge_group` triggers are there for a later move to an organization merge queue. A personal account has none, so main uses loose mode: a PR does not need to be up to date, because `main.yml` runs everything again after each merge and files `ci-failure` if it fails.

## 4. PR Checks

| Check | Rule |
| :-- | :-- |
| Title | Conventional Commits. The types are feat, fix, perf, refactor, docs, test, build, ci, chore, revert, deprecate and release. The scope is optional and, when present, must be an enabled block name or `deps`, `deps-dev`, `ci` or `release`. Breaking changes use `!` |
| DCO | Every human commit has a `Signed-off-by: Name <email>` line. A bot commit is exempt only when it is verified and the PR was opened by a same-repo bot or a collaborator |
| Protected paths | Advisory. Annotates changes to the paths listed in `.config/agents.toml` `[protected]`, and `pr-report.yml` labels the PR `needs-human` |
| PR template | `.github/PULL_REQUEST_TEMPLATE.md` has the sections Description, Type of Change, Migration, Test Plan, Related Issues, Screenshots / Visuals, Use of AI (per `AI_POLICY.md`), Agent Work and Checklist |
| Coverage | `python-cov` and `rust-cov` compare against `.coverage-baseline.json` with `core:coverage-baseline`. A drop fails unless the PR has `coverage:skip`. `main.yml` opens a bot PR that records the new baseline |
| Review | Zero approvals required (solo maintainer). CODEOWNERS (generated, one line per block folder) requests reviews |

## 5. Release Flow

### 5.1 Versioning

gitversioned derives every version from git tags. Tags are `vX.Y.Z` or `vX.Y.Z-rc.N`. Python packages get the version at build time through the hatch hook. Cargo and npm get it from `release:stamp`, which writes it into the working tree only and never commits it. CHANGELOG.md follows Keep a Changelog, with one section per release.

### 5.2 Paths to a Tag

| Path | When | Steps |
| :-- | :-- | :-- |
| Release PR | `RELEASE_PR_ENABLED=true` | `release-pr.yml` keeps `release/next` and its `release: vX.Y.Z` PR up to date from the Conventional Commits since the last tag. The `agent:changelog` label lets an agent rewrite the CHANGELOG section on that branch. Merging the PR pushes the tag with the bots token |
| Manual | Default until release-pr is on | The owner dispatches `release-manual.yml` with a version. It checks the CHANGELOG section and tags main with the bots token |

Only the bots app and admins can create, move or delete `v*` tags, through the `release-tags` ruleset.

### 5.3 `release.yml`

| Order | Job | Detail |
| :-- | :-- | :-- |
| 1 | `verify` | `release:verify <tag> --tagged`: tag format, CHANGELOG section, the tag is new and at HEAD |
| 2 | `build` | `release:build`: every package, `THIRD_PARTY_LICENSES.txt` (`release:notices`), source archive, SBOMs, `SHA256SUMS`. Build provenance and SBOM attestations with `actions/attest` |
| 2 | `wheels` | python-ext: abi3 wheels per platform with `PyO3/maturin-action`, then abi3audit |
| 2 | `cli` | cargo-dist archives per target |
| 2 | `desktop` | Unsigned Tauri installers per OS |
| 3 | `approve` | The `release` environment. One owner approval (`prevent_self_review = false`), and only `v*` tags may deploy |
| 4 | `pypi` | `pypa/gh-action-pypi-publish` with trusted publishing in the `pypi` environment |
| 4 | `crates` | `rust-lang/crates-io-auth-action` (OIDC), then `cargo publish` in dependency order |
| 4 | `npm` | npm trusted publishing with `npm stage publish` and provenance. A pre-release goes to the `next` dist-tag, so `latest` stays the last final release |
| 4 | `ghcr`, `ghcr-api` | `docker/build-push-action` to GHCR with SBOM and provenance. A final release gets `X.Y.Z`, `X.Y`, `X` and `latest`. A pre-release gets only its own tag |
| 5 | `github-release` | Creates a draft release, uploads `dist/`, then publishes it. This order works with immutable releases |
| 6 | `docs-release` | `docs:deploy` with mike: the `X.Y` version with the `latest` alias and default for final releases. A pre-release leaves `/latest/` alone |
| 7 | `ci-failure` | As in P9 |

Each publish job runs only when its registry is in the `registries` answer and its block is on. Release and publish jobs use cache trust `none`.

### 5.4 Release Assets and Supply Chain

| Asset | Format |
| :-- | :-- |
| SBOM | SPDX 3.0 JSON from syft for every package and the source. A copy in SPDX 2.3 under `build/sbom/` is what gets attested, because `actions/attest` reads only SPDX 2.x |
| Checksums | `SHA256SUMS` over `dist/` |
| Provenance | GitHub artifact attestations (SLSA build provenance) for every asset and image |
| Notices | `THIRD_PARTY_LICENSES.txt` from pip-licenses, cargo-about and the npm packages' licenses |
| Security Insights | `.github/security-insights.yml` (OpenSSF Security Insights 2.0), generated |

## 6. Dependency Updates (Renovate)

Renovate replaces Dependabot version updates and the earlier mise bump job. Dependabot alerts stay on, and Dependabot security updates are off.

| Setting | Value |
| :-- | :-- |
| Runner | `renovate.yml`, self-hosted with `renovatebot/github-action` and the bots app token, every 4 hours. Config in `.github/renovate.json5` (generated) |
| Presets | `config:recommended`, `helpers:pinGitHubActionDigestsToSemver` |
| Managers | mise, copier, github-actions, dockerfile, docker-compose, pep621, cargo, npm, devcontainer, pre-commit, custom regex (`rust-toolchain.toml` channel follows Rust stable) |
| Schedule | Before 06:00 UTC on Monday. Vulnerability fixes at any time, with no release-age wait |
| Release age | 7 days by default, 3 days for patches, 14 days for majors |
| Grouping | Per manager, minor and patch together. Dev dependencies are grouped separately and automerge |
| Automerge | Platform automerge on `ci-ok` for dev dependency groups and image digests. Never for github-actions (protected `.github/` files) or copier updates |
| Disabled | gh-aw's own actions and `agent-*.lock.yml` (only `agents:compile` changes them) |
| Coupled | `wasm-bindgen` crate and CLI move in one PR |
| Post-upgrade | `mise run --quiet gen` on the branch, so derived files stay current |
| Commits | `chore(deps): ...`, label `deps`, Dependency Dashboard on |
| Image pins | Every image is pinned to its digest. Pulling from `dhi.io` uses the `DHI_*` credentials in the `bots` environment |

## 7. Repo Settings as Code

`.github/settings.toml` is the single source for GitHub settings. `mise run repo:apply` applies it through the gh CLI and is safe to rerun. `--dry-run` prints the calls, and `--check` reports drift. The weekly `settings-drift` job files drift as an issue and also reports any workflow the template does not generate unless it is listed in `[drift].local_workflows`.

| Section | Contents |
| :-- | :-- |
| `[repository]` | Squash merges only, with the PR title and body as the commit. Delete branch on merge, auto-merge, update branch, web sign-off required. Issues on, and wiki, projects and discussions off |
| `[repository.security_and_analysis]` | Secret scanning and push protection on |
| `[security]` | Vulnerability alerts on, automated security fixes off, private vulnerability reporting on, immutable releases on |
| `[actions]` | Selected actions only: GitHub-owned, verified creators, and a generated allowlist of the actions the workflows use. SHA pinning required |
| `[actions.execution]` | Allowed events (merge_group, pull_request, push, schedule, workflow_call, workflow_dispatch, workflow_run, issues, issue_comment, pull_request_review_comment). Manual runs are for admins. `discussion`, `discussion_comment` and `pull_request_target` are denied. Mode `evaluate` (no API yet, so `repo:apply` prints it as a manual step) |
| `[actions.workflow]` | Default token read-only, and the token cannot approve PRs |
| `[actions.retention]` | 14 days |
| `[pages]` | From `gh-pages` at `/` |
| `[bots]` | `app_slug` of the bots app, so the tag ruleset can allow it |
| `[environments.*]` | `release` (owner review, `v*` tags), `pypi` (`v*`), `pages` (main and `v*`), `dhi` (any branch), `ghcr` (main and `v*`), `bots` (main), `agents` (any branch, because pull_request triggers run on merge refs; fork PRs never get secrets) |
| `[rulesets.main]` | Default branch: no deletion, no force push, linear history, `ci-ok` required, loose mode, squash only, zero approvals, admin bypass |
| `[rulesets.release-branches]` | Same rules for `release/*`, except `release/next` |
| `[rulesets.release-tags]` | `v*` tags: only the bots app and admins may create, update or delete |
| `[[labels]]` | Generated by `repo:gen` (§7.1) |

### 7.1 Labels

| Group | Labels |
| :-- | :-- |
| Type | `type:bug`, `type:feature`, `type:docs`, `type:question`, `type:chore`, `type:security` |
| Block | `block:<name>` for each enabled block (applied by `labeler.yml`) |
| CI | `ci:full`, `ci:full-os`, `coverage:skip`, `ci-failure`, `settings-drift` |
| Release | `release:rc`, `release:skip` |
| Triage | `needs-human`, `deps`, `stale`, `pinned`, `confirmed`, `good first issue`, `help wanted`, `waiting-on-author`, `health-report` |
| Agents | `agent`, `agent:ready`, `agent:review`, `agent:changelog`, `ai:extractive`, plus `agent-issue-<engine>` for each extra engine |

### 7.2 Secrets and Variables

`SECRETS.md` is generated from the enabled blocks and lists every entry with its kind, environment, whether it is required, who reads it and how to create it.

| Name | Kind | Environment | Used by |
| :-- | :-- | :-- | :-- |
| `BOTS_APP_CLIENT_ID` | variable | repository | Every bots-token job |
| `BOTS_APP_PRIVATE_KEY` | secret | `bots` | Minting the bots token |
| `DHI_USERNAME`, `DHI_TOKEN` | variable, secret | `dhi`, `bots`, `ghcr` | Pulls from `dhi.io` (a free Docker account and a read-only token) |
| `RELEASE_PR_ENABLED` | variable | repository | Turns on `release-pr.yml` |
| `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `COPILOT_GITHUB_TOKEN` | secret | `agents` | The CI agent engines that are enabled (claude, codex, copilot) |
| `GH_AW_*` | secret (optional) | repository | gh-aw's own optional tokens and telemetry, referenced by the compiled lock files |

## 8. Scheduled Work Summary

| When (UTC) | Workflow | Work |
| :-- | :-- | :-- |
| Every 4 hours | renovate | Dependency PRs |
| Daily 05:00 | maintenance | Preview cleanup, stale |
| Daily 06:00 | nightly | Full matrix CI if main changed, history scan, nightly image |
| Monday 05:00 | security | CodeQL, Scorecard, online scans |
| Sunday 07:00 | weekly | Swaps, links, examples with network, fuzzing, settings drift |
| Sunday 08:00 | agent-ready | `agents:verify` in a bare container |
| 2 January 09:00 | maintenance | Policy review issue, `gh-pages` reset |

Note: the header comment of the rendered `weekly.yml` still says that the mise bump and copier update PRs live in `maintenance.yml`. Renovate does both now, so the comment is out of date and should be fixed in the template.
