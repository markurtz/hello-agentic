<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# 01 Product Requirements

## 1. Problem

One maintainer runs many open source repositories: Python libraries, a Rust and Python tool, template repos, and new polyglot projects. Before this generator, each repo carried its own copy of the tooling, CI and community files. The copies drifted. A fix in one repo never reached the others, the reference repo (`markurtz/disdantic`) and the templates disagreed, and every repo needed its own instructions for coding agents, which also drifted from the commands the repo really ran.

The product replaces the copies with one generator. Every repo is a render of the same standard, takes improvements through a reviewable update PR, and exposes one command vocabulary that people, CI and coding agents all use.

## 2. Users

| User | Needs |
| :-- | :-- |
| Maintainer (owner of the repos) | Start a correct repo in minutes. Keep every repo current with one review per template release. Never hand-maintain CI, agent instructions or community files |
| Contributor | Clone, run one setup command, and run the same checks CI runs. Find how to contribute, the policies and the commands without asking |
| Coding agent, local (Claude Code, Codex, Copilot, Cursor, Gemini CLI, Antigravity) | Instructions that are true: the real commands, the boundaries, the conventions. A setup that never prompts. Guardrails that stop it changing its own permissions |
| Coding agent, CI (GitHub Agentic Workflows) | A bounded, read-only job with safe outputs, triggered only by maintainers, with cost caps |
| Adopter (someone rendering their own repo) | Answer a short list of questions, or pass them as data, and get a repo that passes its own checks |
| Existing repo owner | Move an existing repo onto the standard with one adoption PR |

## 3. Goals

| ID | Goal | Measured by |
| :-- | :-- | :-- |
| G1 | One standard, three sizes. A general repo (no language code), a Python repo and a polyglot repo come from one copier source with one shared core | The same `core` block renders in every size; the size only changes which blocks are offered |
| G2 | One command vocabulary. People, CI and agents run the same `mise run <verb>` commands, and every tool is pinned | No workflow step runs a raw tool command; every job step is `mise run <block>:<verb>` |
| G3 | Blocks, not forks. Optional parts are blocks with their own files, tools, verbs, CI jobs, owners and labels. Nothing renders for a block that is off | No empty folder, unused config or orphan job in any render (snapshot and matrix tests) |
| G4 | Agent-ready by default. AGENTS.md and every provider file are generated from the verb registry and one config file, and checked for drift | `mise run agents:verify` passes in a bare container |
| G5 | Updates that land. Rendered repos take template releases through a weekly `copier update` PR; files the project owns are never overwritten | The update test applies the previous-to-current release cleanly on each showcase |
| G6 | Secure pipelines. Least-privilege workflows, pinned actions, OIDC publishing, attestations and SBOMs, one required check | zizmor and actionlint clean; the workflow structure tests pass |
| G7 | Provider-neutral agent layer. Every agent provider and every CI agent job can be switched on or off | Each provider and job has its own switch in `.config/agents.toml` |
| G8 | Self-contained repos. Everything a repo runs is vendored into it; no workflow calls back into the generator at run time | No `uses:` or script reference to `markurtz/hello-agentic` in any render |
| G9 | Fast tools, safe fallbacks. Fast pre-1.0 tools are the default, each behind its verb with a documented swap | Each swap is one environment variable |
| G10 | The generator follows its own standard. It is a python-size render of itself | `mise run self --check` passes |

## 4. Non-Goals

| Out of scope | Note |
| :-- | :-- |
| API-first, desktop-first and WASM-first primaries | Planned after v1. Only `python`, `rust` and `web` can be the root |
| Python package and Python-based blocks under a Rust-first or web-first root | The python, python-ext, api, db, contract, notebooks and oci blocks need the Python root in this release |
| A cloud deploy workflow for the API | `docs/deploy/` gives recipes only |
| Storybook, a benchmark service, slash commands, agent subagents | Skills cover agent procedures portably |
| GitHub Agent HQ issue assignment and provider GitHub Apps | CI agents run on GitHub Agentic Workflows only |
| Merge queue on a personal account | GitHub offers it only to organizations; the `merge_group` trigger stays for an organization switch |
| Docs translation (i18n) | Zensical has no multi-language support |
| Analytics other than Google Analytics | The only provider Zensical supports |
| Windows as a development host | Not tested. WSL 2 or the dev container is the supported path |
| Licenses other than Apache-2.0, and a contributor agreement other than the DCO | Fixed by the standard |
| A Makefile, justfile, `.nvmrc`, `.node-version`, `.tool-versions`, AUTHORS, `.mailmap`, `security.txt` | mise and the existing files cover each |

## 5. Products

The generator produces four public repositories.

| Repo | Role | Size | Blocks on |
| :-- | :-- | :-- | :-- |
| `markurtz/hello-agentic` | The generator: copier source, its tooling, tests and docs. A python-size render of itself | python | core, docs, python |
| `markurtz/hello-agentic-apache2.0` | General showcase: community files, the full `.github/`, mise verbs and a docs site, with no language code | general | core, docs |
| `markurtz/hello-agentic-python` | Python showcase: a root Python package with the demo, docs and a container image | python | core, docs, python, oci |
| `markurtz/hello-agentic-polyglot` | Polyglot showcase, Python first, every block on, with the demo on every surface | polyglot | every block |

Each showcase is a GitHub template repository, publishes to non-production package names (TestPyPI, dry-run crates.io and npm), and updates through `copier update` like any other render. The generator also keeps a `minimal` example (the core block alone) to prove nothing in core leans on another block, and renders the owner's `.github` defaults repository (default community files) from `defaults/`.

## 6. Functional Requirements

### 6.1 Rendering

| ID | Requirement |
| :-- | :-- |
| FR-R1 | `copier copy --trust <source> <dir>` renders a repo. Every question has a default, so `--defaults --data project_name=<x>` is enough |
| FR-R2 | The render runs `git init`, `mise run gen`, writes the lockfiles (`uv.lock`, `Cargo.lock`, `pnpm-lock.yaml`, `.config/mise/mise.lock`) and stages everything, so the first commit is complete |
| FR-R3 | Renders are deterministic: the same answers and template commit give the same tree, byte for byte, apart from lockfile resolution |
| FR-R4 | A render that cannot reach the network still completes (`HELLO_AGENTIC_OFFLINE=1` skips the registry name checks and `mise lock`) |
| FR-R5 | Impossible answer combinations are refused at question time with a message that names the fix |
| FR-R6 | Registry name availability (PyPI, crates.io, npm) is checked at render time and only warns |

### 6.2 Sizes and Blocks

| ID | Requirement |
| :-- | :-- |
| FR-B1 | Three sizes: general, python, polyglot. The size sets which blocks are offered, required and on by default ([09](09-questions-and-composition.md)) |
| FR-B2 | Fourteen selectable blocks plus `core` (always on) and `node` (internal) ([02](02-architecture.md) §4) |
| FR-B3 | A block declares itself once, in `blocks/<block>/block.toml`: kind, folder, requirements, verbs, owned paths, ecosystems, secrets, hosts, system packages, editor settings |
| FR-B4 | A block's name is identical everywhere: folder, verb prefix, label `block:<name>`, commit scope, CODEOWNERS entry and change-detection filter key |
| FR-B5 | Turning a block on or off later is one command, `mise run hello-agentic:blocks --add <b>` or `--remove <b>`, which runs `copier update` and the gen tasks |
| FR-B6 | The polyglot size puts `python`, `rust` or `web` at the root; the rest go in `crates/`, `apps/` or `packages/` |

### 6.3 Commands

| ID | Requirement |
| :-- | :-- |
| FR-C1 | Every tool runs through a mise task. Root verbs (`setup`, `format`, `lint`, `types`, `security`, `test-unit`, `test-int`, `test-e2e`, `test-docs`, `cov`, `build`, `docs`, `compat`) fan out to every enabled block that implements them |
| FR-C2 | `mise run check` is the local gate: format check, lint, types, unit tests and derived files current. `mise run check:fast` does format, lint and types on changed files |
| FR-C3 | `mise run setup` installs every pinned tool, the dependencies and the git hooks, never prompts, works in a bare container without Docker, and finishes in under 5 minutes cold |
| FR-C4 | Every pre-1.0 tool has a swap chosen by one environment variable |
| FR-C5 | A verb with nothing to do in a block exits 0 |

### 6.4 Derived Files

| ID | Requirement |
| :-- | :-- |
| FR-D1 | `mise run gen` regenerates every derived file from the repo's own config: AGENTS.md (root and per package), provider files, CODEOWNERS, labels, change filters, Renovate config, SECRETS.md, security insights, codemeta, publiccode, NOTICE, the managed regions of the README and root docs, and the examples index |
| FR-D2 | `mise run gen --check` fails when a derived file is stale, and runs in `mise run check` and CI |
| FR-D3 | Hand-written text outside managed regions is never touched |

### 6.5 CI/CD and Release

| ID | Requirement |
| :-- | :-- |
| FR-P1 | One required check, `ci-ok`, so adding or removing a block never touches the rulesets |
| FR-P2 | The PR pipeline runs staged jobs (quality, functional, integrity, build, e2e), only for the blocks a change touches, each calling the block's verbs |
| FR-P3 | Every workflow sets `permissions: {}` at the top, grants per job, pins every action by SHA, sets a timeout on every job and starts with harden-runner |
| FR-P4 | One version for the whole repo. Releases start from a `vX.Y.Z` tag, need one owner approval in the `release` environment, and publish through OIDC trusted publishing only |
| FR-P5 | Every release asset carries an SBOM, `SHA256SUMS` and a build provenance attestation; the GitHub release is immutable |
| FR-P6 | Renovate (run as a workflow with the bots app token) owns every dependency, tool pin and template update |
| FR-P7 | Repo settings, rulesets, environments and labels are code (`.github/settings.toml`) applied by `mise run repo:apply`, with weekly drift detection |
| FR-P8 | Failed main, nightly, weekly or release runs open or update one `ci-failure` issue, closed by the next green run |

### 6.6 Agents

| ID | Requirement |
| :-- | :-- |
| FR-A1 | `.config/agents.toml` is the single source for providers, intake channels, CI engine, limits, hooks, MCP servers, protected paths and disclosure |
| FR-A2 | AGENTS.md is the only instruction content; provider files point to it |
| FR-A3 | Skills live once in `.agents/skills/` and are shared with every provider |
| FR-A4 | Hooks run setup on session start, format each edited file, block writes to protected paths, and optionally advise a check before stop |
| FR-A5 | CI agent jobs run on GitHub Agentic Workflows with read-only agents, writes through safe outputs, maintainer-only triggers, draft PRs and credit caps |
| FR-A6 | Agent-assisted commits carry an `Assisted-by: <Tool>:<model-id>` trailer and never a `Signed-off-by`; a human certifies every merge |

### 6.7 Docs, Examples and Community

| ID | Requirement |
| :-- | :-- |
| FR-S1 | The docs block renders a Zensical site published to GitHub Pages with versioned docs, `/dev/` from main, PR previews, an API reference per language and an llms.txt index |
| FR-S2 | Examples are listed in `examples/manifest.toml`, verify their own results, and run in the end-to-end tier and weekly |
| FR-S3 | Every render ships the community and policy files (README, CONTRIBUTING, DEVELOPING, CODE_OF_CONDUCT, SECURITY, SUPPORT, GOVERNANCE, MAINTAINERS, AI_POLICY, ACCESSIBILITY, CHANGELOG, CITATION.cff, LICENSE, NOTICE, SECRETS.md) with their data-backed sections generated |
| FR-S4 | Every file carries SPDX headers or a REUSE.toml entry, and `reuse lint` passes |

### 6.8 Updates, Adoption and Self-Hosting

| ID | Requirement |
| :-- | :-- |
| FR-U1 | Each template release lists migrations; copier `_migrations` move files idempotently for older renders |
| FR-U2 | Tool pins are written once per repo and then owned by the repo's Renovate, so template updates never fight a repo over versions |
| FR-U3 | `hello-agentic adopt <repo>` plans moving an existing repo onto the standard and `--apply` does it on a `template/adopt` branch |
| FR-U4 | The generator keeps its own managed files equal to its own render (`mise run self`) |
| FR-U5 | `mise run hello-agentic:strip` removes the demo code, tests and examples from a showcase-derived repo and leaves it green |

## 7. Quality Requirements

| ID | Requirement | Target |
| :-- | :-- | :-- |
| Q1 | PR feedback | Lint feedback within 5 minutes; `ci-ok` p50 within 15 minutes on a warm cache |
| Q2 | Cold setup | `mise run setup` under 5 minutes in a bare container |
| Q3 | Shell portability | Every rendered shell task runs on bash 3.2 (macOS `/bin/bash`) |
| Q4 | Platforms | macOS and Linux supported and tested; Windows through WSL 2 or the dev container |
| Q5 | Supply chain | OpenSSF OSPS Baseline Level 2 met by generated files; SLSA Build Level 2 claimed |
| Q6 | Licensing | REUSE 3.3 compliant; third-party licenses listed in NOTICE and in each release's `THIRD_PARTY_LICENSES.txt` |
| Q7 | Accessibility | Web pages pass axe checks in Playwright; ACCESSIBILITY.md ships in every size |
| Q8 | Agent instruction budget | Each AGENTS.md at most 200 lines; a root-plus-package chain at most 32 KiB |
| Q9 | README budget | 120 to 220 rendered lines; warn past 300 lines or 9 badges |
| Q10 | Generator coverage | Every legal pair of matrix factors is rendered and checked |

## 8. Constraints

| Constraint | Consequence |
| :-- | :-- |
| The owner is a personal GitHub account | No merge queue: branches need not be up to date, and `main.yml` reruns every stage after each merge |
| copier renders text and diffs rendered text on update | Composition happens in templates (includes and conditional file names), never by a post-render merge |
| copier records only questions that were asked, and re-evaluates unasked defaults on each update | Values that must stay fixed (such as `year`) are asked questions |
| copier needs trust for Jinja extensions, `_tasks` and `_migrations` | Every copy and update passes `--trust` |
| Default `GITHUB_TOKEN` events do not trigger workflows | Bot PRs and tags use a GitHub App token |
| GitHub Agentic Workflows is in technical preview | Its CLI version is pinned, its lock files are committed and recompiled by `agents:compile` |
| Zensical 0.1 supports a fixed plugin list and no gen-files | Generated pages are written by a mise task before the build |
| `gitversioned` (the owner's versioning tool) cannot write release PRs yet | `release-pr.yml` ships off (`RELEASE_PR_ENABLED`); releases use the `release-manual` dispatch workflow |

## 9. Success Criteria

The product is done for a release when the [acceptance test](README.md#acceptance-test-for-a-rebuild) passes, and:

1. Each showcase renders, passes its own checks and releases to its non-production registries.
2. The generator's integration tier, renders tier and pairwise matrix pass.
3. Every existing repo the owner maintains can be adopted with one PR and then updated weekly.
