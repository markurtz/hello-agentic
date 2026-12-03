<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# markurtz/hello-agentic: Build Specification

This folder is the complete written specification of the `markurtz/hello-agentic` generator and of the repos it renders. It covers what the product is for, how it is put together, and the exact structure, contents and behaviour of every part. Someone who reads only these documents, starting from an empty repository, should be able to build a generator that renders the same repos as this one.

The specification describes the generator as built (release 0.6.x). It is not a plan. Where an earlier plan or research decision was changed during the build, these documents state the result, and [11 Decisions and Rationale](11-decisions.md) records why.

## Documents

Read them in order the first time. Each one stands alone after that.

| # | Document | Answers |
| :-- | :-- | :-- |
| 01 | [Product Requirements](01-product-requirements.md) | What problem it solves, for whom, the goals and non-goals, the four repos, and what "done" means |
| 02 | [Architecture](02-architecture.md) | The parts of the generator, the render pipeline, block composition, derived files, updates and self-hosting |
| 03 | [Rendered Repo Specification](03-rendered-repo.md) | Every file and folder a render produces, per size and block, with its purpose, contents and condition |
| 03a | [File Catalogue](03a-file-catalogue.md) | Every template file and derived file with its condition and purpose, generated from `docs/schema/structure.json` |
| 04 | [Stack and Tooling](04-stack.md) | Every tool for each block: its category, pin, config file and the verb that runs it |
| 05 | [CI/CD, Release and Repo Settings](05-ci-cd-release.md) | Workflows, jobs, gates, release flow, publishing, Renovate, security posture and settings as code |
| 06 | [Agent Layer](06-agent-layer.md) | `.config/agents.toml`, provider files, skills, hooks, agentic workflows, protected paths and policy |
| 07 | [Docs Site](07-docs-site.md) | The Zensical site: information architecture, generated pages, macros, quality gates and deployment |
| 08 | [Generator Engineering](08-generator-engineering.md) | The generator repo itself: layout, `hello-agentic` CLI, Jinja extensions, test tiers, snapshots, matrix, releases and migrations |
| 09 | [Questions and Composition Reference](09-questions-and-composition.md) | Every copier question with its type, default, condition and validator, and every rule between answers |
| 10 | [Engineering Standards](10-engineering-standards.md) | Code, docs, test and file standards that every generated and generator file follows |
| 11 | [Decisions and Rationale](11-decisions.md) | Every locked decision, the alternatives rejected and why, and the deviations found while building |
| 12 | [Rebuild Plan](12-rebuild-plan.md) | Build order, milestones, and the check that proves each milestone is done |

Machine-readable companions, generated from the source and checked in CI, live in [`docs/schema/`](../docs/schema/):

| File | Describes |
| :-- | :-- |
| `copier-answers.schema.json` | A rendered repo's `.copier-answers.yml` |
| `copier-data.schema.json` | Answers passed with `copier copy --data-file` |
| `block.schema.json` | A block's `blocks/<name>/block.toml` |
| `structure.json` | Every template file with its render condition, readers and purpose, plus the derived files |

Where a document and a generated companion disagree, the companion is correct for the current source and the document is out of date.

## Conventions

- **Requirement language.** Every statement is a requirement unless it is marked as a note or an example. "Must" and "never" are absolute. "Should" marks a default that a repo may change.
- **Placeholders.** `<name>` is the project slug, `<pkg>` the Python import name, `<owner>` the GitHub owner, `<block>` a block name, `<verb>` a verb name, `<topic>` an example topic.
- **Paths** are relative to the repo root of whatever is being described. `template/...` means the generator's source tree, and a bare path means the rendered repo.
- **Tables** carry the detail. Prose explains only what a table cannot.
- **Versions** of tools are pinned in the generator and move weekly. This specification names the tool and the minimum behaviour it needs, and gives versions only where a version changes behaviour. The current pins are in `blocks/<block>/tools.toml` (see [04 Stack and Tooling](04-stack.md)).

## Glossary

| Term | Meaning |
| :-- | :-- |
| Generator | The `markurtz/hello-agentic` repository: a [copier](https://copier.readthedocs.io/) template source plus its tooling |
| Render | A repository produced by `copier copy` from the generator, or the act of producing one |
| Size | The shape of a render: `general` (no language code), `python` (a root Python package) or `polyglot` (several languages) |
| Block | A unit a render can turn on: `core`, `docs`, `python`, `oci`, `rust`, `cli`, `python-ext`, `wasm`, `web`, `api`, `db`, `contract`, `notebooks`, `desktop`, plus the internal `node` block. One name is used for its folder, verb prefix, label, commit scope and CODEOWNERS entry |
| Internal block | A block that is never chosen directly and turns on with the blocks that need it (`node`) |
| Primary | The block at the repo root of a polyglot render: `python`, `rust` or `web` |
| Verb | A standard command such as `lint`. `mise run <verb>` runs `<block>:<verb>` in every enabled block that implements it |
| Block task | A mise task named `<block>:<verb>` or `<block>:<name>` |
| Fragment | A Jinja file under `blocks/<block>/` that a shared template includes for each enabled block |
| Derived file | A file a rendered repo regenerates itself with `mise run gen` (AGENTS.md, CODEOWNERS, Renovate config, ...), drift-checked in CI |
| Managed region | Text between `<!-- >>> hello-agentic:<id> -->` and `<!-- <<< hello-agentic:<id> -->` (or `# >>> hello-agentic:<id>` / `# <<< hello-agentic:<id>`) that a gen task rewrites. Text outside it belongs to the project |
| Managed file | A file whose first lines say it is managed by markurtz/hello-agentic. Changes reach it through `copier update` |
| Demo | The text-statistics example feature that showcases carry, marked so `mise run hello-agentic:strip` can remove it |
| Showcase | A published render that demonstrates one size: `hello-agentic-apache2.0` (general), `hello-agentic-python` (python), `hello-agentic-polyglot` (polyglot) |
| Bots app | The GitHub App whose short-lived token lets automation open PRs and push tags that trigger CI |
| Engine | The model provider that runs a CI agent job: `claude`, `codex` or `copilot` |
| Provider | An agent tool that gets generated config files: Antigravity, Claude, Codex, Copilot, Cursor, Gemini |
| Swap | The fallback for a pre-1.0 tool, chosen with one environment variable and run through the same verb |
| Self-hosting | The generator is itself a render of its own template; `mise run self` keeps its managed files equal to that render |

## Acceptance Test for a Rebuild

A rebuild matches this generator when all of the following hold. [12 Rebuild Plan](12-rebuild-plan.md) attaches each one to a milestone.

1. `copier copy --trust --defaults --data project_name=x` renders a python-size repo, and in that repo `mise run setup` and `mise run check` pass on a fresh clone with no prompts.
2. The four example answer sets (`minimal`, `general`, `python`, `polyglot`) render file for file the trees listed in [03 Rendered Repo Specification](03-rendered-repo.md) and in `docs/schema/structure.json`.
3. Every pairwise render matrix case renders, runs `mise run setup` and passes its own `mise run check`.
4. Each showcase render passes its own `format --check`, `lint`, `security`, `check`, `gen --check`, docs build, release checks and git hooks.
5. `copier update` from the previous release to the current one applies cleanly to each showcase with a local edit in a user-owned region.
6. Each rendered repo's `mise run agents:verify` passes in a bare Ubuntu container.
7. The generator passes `mise run self --check`, `mise run schema --check` and its own `mise run check`.
