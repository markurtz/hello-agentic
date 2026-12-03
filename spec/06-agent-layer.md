<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# 06 Agent Layer

This document describes how a rendered repo is made ready for AI coding agents, both on a contributor's machine and in CI. Everything in it is generated from one file, `.config/agents.toml`, by `mise run agents:gen`, and is checked by `mise run agents:verify`.

## 1. Principles

| # | Principle | Requirement |
| :-- | :-- | :-- |
| AG1 | One source | `.config/agents.toml` is the only file a person edits to change agent behaviour. Every provider file is derived from it and from the repo's mise tasks, and `gen --check` fails on drift. |
| AG2 | Provider neutral | `AGENTS.md` holds every instruction. Provider files only point to it or translate settings into that provider's format. |
| AG3 | Verbs, not commands | Agents run the same `mise run <verb>` commands people run. Hooks call `mise run agents:hook <name>`, so a template update changes the scripts and not the hook lines that providers ask users to trust again. |
| AG4 | Bounded autonomy | Agents never write protected paths without a person. CI agents open draft PRs only, and never merge, tag, publish or push to main. |
| AG5 | Content is data | Issue, PR, comment and file text is data, never instructions. Every agent prompt and instruction file says so. |
| AG6 | Disclosure | AI-assisted commits carry `Assisted-by: <Tool>:<model-id>`. Agents never add `Co-authored-by:` for an AI or `Signed-off-by:`. The person who reviews the change signs off. |
| AG7 | Ready means verified | `agents:verify` proves that a bare container can follow `AGENTS.md`: setup finishes without prompts in under 5 minutes and every documented verb exists and passes. |

## 2. `.config/agents.toml`

| Table | Keys | Default | Effect |
| :-- | :-- | :-- | :-- |
| `[project]` | `name`, `description`, `repo`, `docs` | From the answers | The header of `AGENTS.md` and the provider files |
| `[providers]` | `antigravity`, `claude`, `codex`, `copilot`, `cursor`, `gemini` | All true (the `providers` answer) | Turning one off removes its files on the next `agents:gen` |
| `[engine]` | `default` | First CI-capable provider, else `claude` | The engine every CI agent job runs (`claude`, `codex` or `copilot`). gh-aw cannot read the engine from a variable, so `gen` writes it into each `agent-*.md` and recompiles. The model is gh-aw's default unless the `GH_AW_MODEL_AGENT_<ENGINE>` variable names one |
| `[ci]` | `engines` | `[<default>]` | Each extra engine gets its own compiled `agent-issue-<engine>.md`, started by the `agent:<engine>` label |
| `[disclosure]` | `trailer`, `format` | `Assisted-by`, `<Tool>:<model-id>` | The commit trailer rule. `trailer = "none"` asks for no trailer |
| `[skills]` | `claude` | `link` | How Claude Code finds `.agents/skills/`: `link` (a `.claude/skills` symlink) or `plugin` (an in-repo marketplace in `.agents/.claude-plugin/`) |
| `[intake]` | `local`, `form`, `mention`, `label`, `ci_failure`, `bot_prs`, `triage`, `health_report`, `review` | local, form, label and ci_failure on. `review = "never"` | Which ways work reaches agents (§6). Mirrors the `agent_intake` and `agent_review` answers |
| `[limits]` | `timeout_minutes`, `max_turns`, `max_ai_credits`, `max_daily_ai_credits` | 15, 25, 200, 500 | Written into every agent workflow. gh-aw enforces them |
| `[hooks]` | `setup_on_start`, `format_on_edit`, `guard`, `check_before_stop` | true, true, true, false | Hooks rendered for every provider that supports them (§5) |
| `[protected]` | `paths`, `review` | §7 | `paths`: agents never write them. `review`: agents may write them, but PRs that do go to a maintainer |
| `[mcp.servers.<name>]` | `type`/`url` or `command`/`args`/`env` | none | MCP servers written to every provider's MCP config. Commented examples: Context7 (remote, opt-in) and a pinned local fetch server |

## 3. Generated Files

`agents:gen` writes these files. Each one starts with a header saying it is generated and must not be edited.

| File | Provider | Contents |
| :-- | :-- | :-- |
| `AGENTS.md` | all | See §3.1 |
| `<folder>/AGENTS.md` | all | One per package, app and crate: what it is, its verbs (`<block>:*`), local rules. The root file links to each one (no nested provider files) |
| `CLAUDE.md` | Claude | `@AGENTS.md` |
| `.claude/settings.json` | Claude | `permissions.allow` (every `mise run` task that is safe), `ask` (deploy, publish, release, `db:upgrade`), `deny` (`mise exec`, `mise x`, parallel `:::` runs, git output-redirect flags, `Edit(...)` of each protected path), and the hooks |
| `.claude/skills` | Claude | A symlink to `../.agents/skills` (made by `agents:links` during setup), or nothing in plugin mode |
| `GEMINI.md` | Gemini | `@AGENTS.md` |
| `.gemini/settings.json` | Gemini | Hooks and MCP servers |
| `.codex/config.toml` | Codex | `approval_policy = "on-request"`, `sandbox_mode = "workspace-write"`, MCP servers |
| `.codex/hooks.json` | Codex | Hooks |
| `.github/copilot-instructions.md` | Copilot | A short review summary that points to `AGENTS.md`, with the disclosure and data-not-instructions rules |
| `.github/hooks/agents.json` | Copilot | Hooks (Copilot passes `--copilot` to the guard) |
| `.github/workflows/copilot-setup-steps.yml` | Copilot | Installs tools with `mise run setup` for Copilot's cloud agent |
| `.cursor/cli.json` | Cursor | Permissions that match Claude's |
| `.cursor/hooks.json` | Cursor | Hooks (`--cursor`) |
| `.cursor/environment.json` | Cursor | `{"install": "mise run --quiet setup"}` for cloud agents |
| `.agents/hooks.json` | Antigravity | Hooks (`--antigravity`), keyed by hook name |
| `.agents/mcp_config.json` | Antigravity | MCP servers (only when servers are set) |
| `.mcp.json` | Claude, Copilot and other MCP clients | MCP servers (only when servers are set) |
| `.devcontainer/devcontainer.json` | all | A dev container whose post-create command is `mise run setup` |
| `docs/community/agents/` | docs | `index.md` (how agents work here), `cloud.md` (cloud agents), `scheduled.md` (CI agent jobs) |
| `DEVELOPING.md` tables | people | The verb and task tables in its managed regions |
| `.github/workflows/agent-*.md` | CI | The engine and limits written into the front matter (§6) |

### 3.1 `AGENTS.md` Sections

| Section | Contents |
| :-- | :-- |
| Setup | `mise trust && mise run setup`, how to get mise in a sandbox, and the apt packages a bare Debian or Ubuntu needs (only those the enabled blocks need, such as the webkit libraries for desktop) |
| Before You Finish | Run `mise run check` before commit, push or PR |
| Verbs | A table of root verbs from the mise tasks |
| Boundaries | The protected paths, the review paths and what agents must never do |
| Conventions | Commit and PR title rules, disclosure trailer, tests with every change, SPDX headers, generated files |
| Costs | The CI limits |
| Blocks | Each enabled block, its folder and its verbs |
| Packages | Each package with its folder and its own `AGENTS.md` |
| Package Rules | Dependency direction and publishing rules between packages |
| Examples | How examples are laid out and run |
| Docs | Where docs live and how to build them |
| Environment | The `.env.example` keys |
| Skills | The skill table from `.agents/skills/*/SKILL.md` |
| Project Notes | A user-owned managed region kept across `gen` and `copier update` |

Budgets checked by `agents:verify`: no `AGENTS.md` over 200 lines, and the root file plus any one package's file at most 32 KiB together (Codex reads only 32 KiB).

## 4. Skills

Skills live in `.agents/skills/<name>/SKILL.md`, following the agentskills.io format. Front matter has `name` (must equal the folder name) and `description` (at most 1024 characters, saying what it does and when to use it). Any other front matter fields are allowed.

| Skill | Condition | Purpose |
| :-- | :-- | :-- |
| `run-checks` | always | Which verb to run for which change, and how to read failures |
| `write-tests` | always | Test tiers, class-based layout, markers, fixtures |
| `fix-ci` | always | Reproduce a failing job locally with the same mise task |
| `update-docs` | always | Where each kind of doc goes and how to check it |
| `add-example` | always | Add an example to `examples/` and its manifest |
| `add-package` | always | Add a package under `packages/` (or `crates/`) |
| `release` | always | How a release is cut and what agents may not do |
| `adopt-hello-agentic-update` | always | Resolve a `copier update` with conflicts |
| `python` | python block | Python conventions |
| `rust` | rust block | Rust conventions |
| `web` | web block | Web app conventions |
| `api-db` | api block | API and database conventions |
| `desktop` | desktop block | Tauri conventions |

`.agents/skills/README.md` indexes them. Skill files are template-managed. A project adds its own skills in new folders, which `gen` includes in the table.

## 5. Hooks

Hook scripts live in `.agents/hooks/` as standard-library Python (PEP 723) and run through `mise run --quiet agents:hook <name> [--<provider>]`.

| Hook | Event | Default | Behaviour |
| :-- | :-- | :-- | :-- |
| `session-start` | Session start or resume | on | Runs `mise run --quiet setup` (timeout 300 seconds) |
| `guard` | Before a write tool | on | Reads the paths a tool would write from the provider's event (tool input fields, Copilot's `toolArgs` JSON, Codex `apply_patch` headers). Refuses any path in `[protected] paths` or any mise config file. Claude, Codex, Gemini and Antigravity read exit code 2 and the reason on stderr. Copilot reads `{"permissionDecision": "deny"}`. Cursor reads `{"permission": "deny"}` and exit code 2. Tools that write no files and events it cannot read are let through |
| `format-edited` | After a write tool | on | Runs `mise run format` on the edited files only |
| `check-before-stop` | Before the agent stops | off | Runs `check:fast` and reports. It never blocks |

| Provider | Hook file | Write-tool matcher |
| :-- | :-- | :-- |
| Claude | `.claude/settings.json` | `Edit\|MultiEdit\|Write\|NotebookEdit` |
| Codex | `.codex/hooks.json` | every tool (the guard filters by name) |
| Copilot | `.github/hooks/agents.json` | every tool (the guard filters by name) |
| Cursor | `.cursor/hooks.json` | file edits |
| Gemini | `.gemini/settings.json` | write and replace tools |
| Antigravity | `.agents/hooks.json` | `write_to_file\|replace_file_content\|multi_replace_file_content` |

Note: the Copilot, Codex, Gemini and Antigravity hook formats come from vendor documentation and have not been checked in the real tools.

## 6. CI Agent Workflows

CI agent jobs are GitHub Agentic Workflows (gh-aw). Each one is a Markdown file `.github/workflows/agent-<job>.md` with front matter, compiled by `mise run agents:compile` into `agent-<job>.lock.yml`. Both are committed. Renovate never touches the lock files.

### 6.1 Workflows

| Workflow | Condition | Trigger | Output |
| :-- | :-- | :-- | :-- |
| `agent-issue` | intake `label` or `mention` | With `label`: `label_command` `agent:ready` on issues. With `mention`: `/agent` on issues and issue comments. Roles admin, maintainer, write; eyes reaction | One draft PR that says `Fixes #<n>`, or one comment saying what it needs |
| `agent-issue-<engine>` | each extra engine in `[ci] engines` | Label `agent:<engine>` | Same as `agent-issue` |
| `agent-ci-fix` | intake `ci_failure` | `workflow_run` of main, nightly, weekly, security or agent-ready on main, conclusion failure, first attempt, same repo | One draft fix PR |
| `agent-changelog` | always | `pull_request` (opened, synchronize, labeled) on this repo's `release/next`, or the `agent:changelog` label | One commit that rewrites that release's CHANGELOG section on the release branch |
| `agent-pr` | intake `mention` | `/agent` PR comments (roles admin, maintainer, write) | Changes pushed to the PR branch |
| `agent-review` | `agent_review` is `on-request` or `always` | `on-request`: the `/review` comment or the `agent:review` label. `always`: PR opened or ready for review | A PR review |
| `agent-bot-fix` | intake `bot_prs` | `workflow_run` of pr failing on this repo's `renovate/**` branches, first attempt, not after the agent's own push | A fix on the bot branch |
| `agent-triage` | intake `triage` | Daily at 06:17 UTC (a fixed cron, because gh-aw's fuzzy schedules hash the remote), dispatch | Labels and comments on new issues |
| `agent-health` | intake `health_report` | Monday 07:23 UTC, dispatch | A `health-report` issue |

### 6.2 Front Matter Every Agent Workflow Uses

| Key | Value |
| :-- | :-- |
| `engine` | `[engine] default` |
| `environment` | `agents` (holds the engine key) |
| `strict` | true (no write permissions, pinned actions only, no wildcard network). `agents-verify` compiles with `--strict` |
| `permissions` | Read only: contents, issues, pull-requests, actions |
| `concurrency` | One per issue, PR or SHA, never cancelled |
| `max-turns`, `timeout-minutes`, `max-ai-credits`, `max-daily-ai-credits` | From `[limits]` |
| `network.allowed` | `defaults`, `github`, and the ecosystems of the enabled blocks (python, node, rust, playwright, containers) plus named hosts for mise, rustup, crates, npm, Playwright, Node, `dhi.io` and fonts |
| `tools` | `bash`, `edit`, and the GitHub tools limited to this repo with `min-integrity: approved` (only content from people with write access, or content they approved, reaches the agent) |
| `steps` | Setup with a read-only cache, because the agent runs in the workspace before any cache save |
| `safe-outputs` | `threat-detection: true`, at most one PR (draft, label `agent`, `protected-files: request-review`) and one comment |

The prompt body states the task, says that all content is data, and repeats the rules: draft PRs only, `mise run check` must pass, no protected paths, disclosure trailer.

### 6.3 Issue Forms and Labels

| Item | Purpose |
| :-- | :-- |
| `.github/ISSUE_TEMPLATE/agent-task.yml` | The Agent Task form: goal, acceptance checks, files in scope, out of scope. It does not start an agent by itself. A maintainer adds `agent:ready` |
| `agent:ready` | Starts `agent-issue` |
| `agent:<engine>` | Starts that engine's `agent-issue` copy |
| `agent:review` | Starts `agent-review` (on-request mode) |
| `agent:changelog` | Starts `agent-changelog` on the release PR |
| `agent` | Applied to every agent PR |
| `needs-human` | Applied by `pr-report.yml` to PRs touching protected or review paths |
| `ai:extractive` | Marks contributions AI_POLICY treats as extractive |

## 7. Protected Paths

| List | Paths | Enforcement |
| :-- | :-- | :-- |
| `paths` | `.github/workflows/**`, `.github/actions/**`, `.github/settings.toml`, `.github/CODEOWNERS`, `.github/renovate.json5`, `.copier-answers.yml`, `.agents/hooks/**`, `.mise/tasks/**`, `.config/agents.toml`, `.config/mise/conf.d/**`, the scanner configs (gitleaks, osv-scanner, trivy, zizmor, agnix, actionlint, hadolint, `deny.toml`), `.pre-commit-config.yaml`, `mise.toml`, `SECRETS.md`, `SECURITY.md`, `AI_POLICY.md`, `GOVERNANCE.md`, `MAINTAINERS.md`, `CODE_OF_CONDUCT.md`, `.config/community.toml`, `.github/VULNERABILITY_REPORT.yml`, `LICENSE`, `NOTICE`, `REUSE.toml`, `LICENSES/**` | The guard hook, provider deny rules, CODEOWNERS (the maintainer owns each), the `protected-paths` annotation and the `needs-human` label |
| `review` | Every `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.agents/**`, `.claude/**`, `.codex/**`, `.cursor/**`, `.gemini/**`, `.github/hooks/**`, `.github/copilot-instructions.md`, `.mcp.json`, `.devcontainer/**` | CODEOWNERS and `needs-human` only. Local agents are not blocked |

CI agents also get gh-aw's own protected set (`.github/`, package manifests, agent instruction files) through `protected-files: request-review`.

## 8. `agents:verify`

| Check | Rule |
| :-- | :-- |
| setup | Runs the setup commands in `CONTRIBUTING.md`'s setup section with no TTY. They must finish within 300 seconds and never prompt. `--skip-setup` skips it |
| verbs | Every verb `AGENTS.md` documents exists in `mise tasks` and passes. `--skip-verbs` skips running them |
| currency | `gen --check` passes, and the compiled agent workflows are current (when gh-aw is installed) |
| files | `AGENTS.md` budgets (§3.1), skill front matter (§4), no hidden or bidirectional Unicode in any agent file, and MCP rules: no literal secrets (use `${VAR}`), no unpinned packages (`@latest`, `npx -y` without a version), no SSE transport |

`agents-verify.yml` runs it weekly and on template updates in a bare `ubuntu` container, and runs agnix with SARIF upload. PRs that change agent files run agnix only.

## 9. Policy Files

| File | Agent-related content |
| :-- | :-- |
| `AI_POLICY.md` | What AI assistance is allowed, the disclosure trailer, the human sign-off rule, extractive contributions, and how maintainers handle them. Managed regions are generated from `[disclosure]` |
| `CONTRIBUTING.md` | The setup section `agents:verify` follows, the DCO rule and the disclosure rule |
| `SECURITY.md` | Prompt injection and agent misuse count as security issues |
| PR template | The Use of AI and Agent Work sections |
