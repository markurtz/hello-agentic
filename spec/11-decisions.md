<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# 11 Decisions and Rationale

This document records why the generator is built the way it is. The decisions were made on the template decision page (levels L1 to L5), in the area specs A1 to A5 and in the research rounds (W, A, S, R, E and D rows). The other documents state what to build. This one says why, names the alternatives that were rejected, and lists where the build departed from an earlier plan. A rebuild should keep these decisions unless the reason behind one no longer holds.

## 1. Foundation Decisions

| # | Decision | Rejected alternatives | Why |
| :-- | :-- | :-- | :-- |
| L1.1 | One core and three sizes (general, python, polyglot) from one copier source | Separate template repos per size; cookiecutter; a custom generator | One standard, one update path. copier is the only mature tool with `copier update` (a three-way merge of template changes) |
| L1.2 | The full core is always on. Blocks are opt-in | A minimal core with opt-in community files | Every repo gets the same policy, CI and agent baseline |
| L1.3 | Agent-first hybrid: people and agents use the same verbs and docs | Agent-only files; human-only docs | Agents work best when the human path is explicit and checked |
| L1.4 | Fast pre-1.0 tools (prek, rumdl, ty, oxfmt) behind verbs, each with a stable swap | Only stable tools; pre-1.0 tools called directly | Speed now, with a one-variable fallback if a tool breaks |
| L2.1 | Showcase repos are renders, updated like any user repo | Hand-maintained example repos | The update path is proven on every release |
| L2.2 | The primary package sits at the root. Extras go in `crates/`, `apps/` and `packages/` | Everything under `packages/`; a `src/` monorepo | Matches uv, ruff and polars layouts, and keeps the common single-package case flat |
| L2.3 | mise is the single tool installer and task runner | Make, just, Hatch envs, Nx, Turborepo | One file pins every tool for every language and runs on Linux, macOS and Windows |
| L2.4 | mise tasks are the verb registry, and `AGENTS.md` is generated from them | A hand-written command list | The docs cannot drift from the commands |
| L3.1 | Web: Next.js or Astro, both static | One framework; a server-rendered app | Static output fits GitHub Pages and the desktop shell |
| L3.2 | oxlint and oxfmt (Prettier swap) | ESLint and Prettier; Biome (the first recommendation) | oxlint covers more ESLint rules than Biome, and both are far faster than ESLint. oxfmt is pre-1.0, so Prettier is the swap |
| L3.3 | Zensical everywhere | MkDocs Material; Sphinx; Docusaurus | Successor to MkDocs Material, with one site format for every size |
| L3.4 | A core crate plus binding packages (PyO3, wasm-bindgen, CLI) | Separate repos per binding | One version, one CHANGELOG, shared tests |
| L3.5 | Docker Hardened Images | Distroless; Chainguard; official slim images | Minimal CVE surface with a free tier, and non-root by default |
| L4.1 | One stage pipeline (`ci.yml`) over a mise setup action, with path filters and stage gates | One workflow per block; a single job | Fast failure, block isolation and the same jobs on every event |
| L4.2 | gitversioned owns versions and releases for every language | release-please; semantic-release; changesets | One tool for Python, Cargo and npm, maintained by the owner |
| L4.3 | Supply-chain baseline: SHA pins, harden-runner, OIDC publishing, SBOMs, attestations, immutable releases | Signing with long-lived keys | Meets OpenSSF baseline level 1 and most of level 2 without stored publish secrets |
| L4.4 | Renovate for every dependency, tool and template update | Dependabot plus a weekly `mise upgrade --bump` PR (the original pick) | Renovate covers mise, copier, Cargo, pnpm catalogs and custom regex in one bot, groups updates, runs `gen` after upgrades and respects release age |
| L4.5 | GitHub Pages for docs, the web app and PR previews | Netlify; Vercel; Read the Docs | No extra account, and previews live next to the published site |
| L5.1 | A generated root `AGENTS.md` plus one per package | One root file only; provider-specific files | Every provider reads `AGENTS.md`, and per-package files keep context small |
| L5.2 | Setup, format and guard hooks for every provider | No hooks | Agents start ready, leave formatted files and cannot write protected paths |
| L5.3 | A provider-neutral agent layer where every provider and job can be switched on or off | One preferred provider | Contributors use different tools, and the repo should serve all of them |
| L5.4 | An LLVM-style AI policy plus DCO | No AI policy; a ban | Allows assistance with disclosure and human sign-off |
| L5.5 | GOVERNANCE, MAINTAINERS and CODEOWNERS | README-only governance | Clear ownership for reviews, releases and security |

## 2. Picks That Differ From the First Recommendation

| Area | Pick | Recommendation it replaced | Why |
| :-- | :-- | :-- | :-- |
| Python versions | 3.11 to 3.15 | A free-threaded nightly job as well | Kept the matrix small |
| Runtime defaults | typer, rich, pydantic, pydantic-settings, httpx in the root package only | httpx opt-in | Every real project of the owner's needs them |
| Logging | stdlib `logging` with a rich handler in the CLI. loguru removed everywhere, with a codemod | Keep loguru | A library should not install a global logger |
| Docs samples | Sybil | pytest-markdown-docs | Works on READMEs and docs with skip markers |
| Stale bot | `actions/stale` on issues and PRs | No bot | The owner wants a tidy tracker |
| Providers | All six on by default | Three on by default | Neutral by default, and each is cheap to turn off |
| Skills | Real files in `.agents/skills/`, symlinked for Claude | Generated copies per provider | One source, no drift |
| Merge mode | Loose mode: `ci-ok` required, branches need not be up to date, `main.yml` reruns everything after each merge | A merge queue, then up-to-date branches | Merge queues need an organization. Up-to-date branches doubled CI for a solo maintainer |
| Bot token | A GitHub App owned by the repo owner | A fine-grained personal token | PATs tie automation to one account and expire. Workflow-token PRs and tags start no CI |
| `copilot-setup-steps.yml` | Generated when Copilot is on | Not shipped (an earlier review answer) | The agentic research found Copilot's cloud agent needs it to install tools |
| GEMINI.md | Kept as `@AGENTS.md` | `context.fileName` in `.gemini/settings.json` only | Works with every Gemini CLI version |
| Commit trailer | `Assisted-by: <Tool>:<model-id>` | `Assisted-by: <Tool>/<model>` | Matches the agentic research |
| Showcases | TestPyPI, and dry runs for crates.io and npm | Real registries | Keeps the real names free |

## 3. Rationale Notes

| Topic | Reasoning |
| :-- | :-- |
| Verbs only in CI | CI and local runs match when both call `mise run <block>:<verb>` |
| `ci-ok` as the only required check | Adding or removing a block never touches the rulesets |
| Environment-bound publishers | A stolen workflow cannot publish from any other workflow or branch |
| Prevent self-review off | A solo owner must be able to approve their own release |
| Text-level composition | copier's update diff works on rendered text. A post-render merge step would make conflicts harder, and the template tree reads like the output |
| Vendored code | Repos stay self-contained and forkable, a broken generator commit cannot break every repo at once, and zizmor sees all workflow code |
| Pin files written once | Repos stay current without fighting the template over versions |
| Derived files generated in the repo | Generation follows the repo's own tasks and folders without waiting for a template update |
| No slash commands or subagents in provider files | Skills cover them portably. Commands are provider-specific |
| Protected paths | Stops an agent from quietly widening its own permissions or silencing the checks that review it |
| DCO and agents | An agent cannot make the DCO's statement, so a person signs off every merged change |
| gh-aw | One job definition serves every CI engine, with strict mode, threat detection and safe outputs |
| Hooks through `mise run agents:hook` | Providers ask users to trust hook lines again when they change. A stable wrapper means template updates change only the scripts |
| `.env.example` | Agents and people learn every setting from one file |
| Examples by task | Readers browse by task, not by language |
| Trust | Jinja extensions, `_tasks` and `_migrations` are unsafe features in copier, so every copy and update uses `--trust` |
| Static `[engine]` | gh-aw cannot read the engine from a variable, so `gen` writes it and recompiles |
| Coverage baseline file | A PR cannot quietly lower coverage, and the baseline moves only through a reviewed bot PR |
| llms.txt on latest and dev only | Agents should read current docs, not old versions |

## 4. Deviations Found While Building

Each row is a place where the build could not follow the plan as written, and what it does instead.

| Plan | As built | Reason |
| :-- | :-- | :-- |
| A `skip_if_newer` filter for tool pins | Per-block `conf.d` files in `_skip_if_exists` | copier renders without seeing the repo's current files |
| `$/` local action references (W3) | `./` references | actionlint rejects `$/` |
| A required `actions.lock` (W2) | Opt-in: `repo:lock-actions` writes it, lint verifies it when present | It needs network to write, and Renovate does not refresh it |
| Nightly PyPI and npm builds (W8) | Only a nightly GHCR image | Needs a dev-version scheme in gitversioned |
| `/agent changelog` (D28) | The `agent:changelog` label | It would collide with agent-pr's `/agent` |
| cargo-sbom (W24) | syft for every SBOM | One tool covers every ecosystem at SPDX 3.0 |
| SPDX 3.0 attestations | SPDX 3.0 assets, with an SPDX 2.3 copy attested | `actions/attest` reads only SPDX 2.x |
| gh-aw actions lock file (A27) | Not written | gh-aw 1.2.2 no longer writes `.github/aw/actions-lock.json` |
| A provider-action fallback for agent jobs (A3, A34) | None | No maintained claude-code-action or codex-action equivalent exists to fall back to |
| An engine dropdown in the agent-task form (A2) | Engines by label only | Issue form dropdowns cannot set labels |
| A run counter for agent jobs (A14) | AI credit caps per run and per day | gh-aw enforces credits, not runs |
| Gemini as a CI engine | Local only | gh-aw deprecated its Gemini engine. The standing rule is to drop anything upstream deprecates |
| `docs_i18n` (S30) | Not built | Zensical has no multi-language support |
| include-markdown for root files | The `include_root` macro | Zensical maps include-markdown to Snippets, with no link rewriting |
| Analytics providers | Google only | The only provider Zensical supports |
| A Rust CLI reference page (clap-markdown) | Not built | Deferred |
| `prek.toml` | `.pre-commit-config.yaml` | Both prek and the pre-commit swap read it |
| A `packages/tsconfig` package | Per-package `tsconfig.json` | Fewer moving parts for at most four TypeScript packages |
| Tailwind, shadcn/ui, TanStack, tsdown in the web stack | Not included | Kept the web app minimal. Projects add their own UI stack |
| Free-threaded Python job | Not included | Kept the matrix small |
| Agent HQ assignment | Not included | Out of scope for the provider-neutral layer |

## 5. Pushbacks Kept After Review

Review rounds proposed these changes. They were not applied, for the reasons given.

| Proposal | Kept as is | Reason |
| :-- | :-- | :-- |
| An `oci_base` choice of base image | Docker Hardened Images only | Locked decision L3.5 |
| Neutral defaults for owner and author | The generator owner's values | Locked: the owner renders most repos. Others pass `--data` |
| Other licenses than Apache-2.0 | Apache-2.0 only, with DCO | The standard is for the owner's projects |
| Not committing `llms-full.txt` | Committed with `pages` | Tools that read the repo, not the site, can use it (R9) |
| Treating wasm-pack as deprecated | Kept | It moved to the wasm-bindgen org and is maintained (0.15.1) |
| A `STAGE` guard on migrations | None | copier runs migrations after the update by default |
| Root coverage of `apps/api` and `python-ext` | Separate test runs | They have their own environments |

## 6. Deferred Work

These are known gaps at 0.6.x. A rebuild may leave them out.

| Area | Item |
| :-- | :-- |
| Release | `release-pr.yml` waits for gitversioned's `release-pr` command (`RELEASE_PR_ENABLED`). gitversioned's Cargo and npm stamping is partly done in `release:stamp` |
| Release | Idempotent reruns of crates.io and npm publishing. JavaScript licenses in the notices |
| Web | Tauri content security policy. Client ESM imports. TypeDoc without the docs block |
| Containers | oci for rust and web primaries. trivy severity split |
| Agents | Verifying the Copilot, Codex, Gemini and Antigravity hook formats in the real tools. Prompt trimming. `AGENTS.md` size in large polyglot renders |
| Developer experience | devcontainer features for Rust and Docker. copier `_tasks` on Windows. `hello-agentic:init` ordering |
| Docs | A reviewed information architecture for polyglot packages. Pinning the mike fork and its fallback |
| Generator | Restructuring snapshots. `db_engine` is asked but unused |
| Comments | `weekly.yml` and `copier.yml` comments still mention the retired mise bump PR |
