<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Coding Agents

Every render is set up for coding agents, locally and in CI. One file, `.config/agents.toml`, holds the choices: which providers get files, which engine the CI jobs run, which intake channels are on, the run limits, the hooks and the protected paths. `mise run agents:gen` writes every provider file from it, and `mise run check` fails when one has drifted.

## Local agents

`AGENTS.md` is the shared instruction file: the repo's verbs, folders, boundaries and package graph, generated from the mise tasks and `.config/blocks.toml`. Each provider gets what it reads:

| Provider | Files |
| :-- | :-- |
| Claude | `CLAUDE.md` (imports `AGENTS.md`), `.claude/settings.json` (permissions and hooks), `.claude/skills` |
| Codex | `.codex/config.toml` |
| Copilot | `.github/skills`, `.vscode/mcp.json` |
| Cursor | `.cursor/hooks.json`, `.cursor/environment.json`, `.cursor/cli.json` |
| Gemini, Antigravity | `GEMINI.md`, `.gemini/settings.json`, `.gemini/skills`, `.agents/hooks.json` |

Skills live once in `.agents/skills/`; the provider folders link to them. The hooks in `[hooks]` run `mise run setup` when a session starts, format each file an agent edits, and (when `check_before_stop` is on) run `mise run check:fast` before the agent stops.

Agents may run every verb except the ones that push, publish, deploy or change GitHub (`release:*`, `repo:apply`, `repo:pr`, `docs:deploy`, `web:deploy`, `db:upgrade`, `template:*` and the like), which they ask about first. The Claude settings also deny edits to the protected paths and reads of `.env` files.

## CI agent jobs

The CI jobs are [GitHub Agentic Workflows](https://github.github.com/gh-aw/): each `agent-*.md` in `.github/workflows/` is a prompt plus front matter, and `mise run agents:compile` turns it into the `agent-*.lock.yml` that GitHub runs. Edit the `.md`, never the lock file; CI fails when a lock file is stale.

| Channel | Workflow | Starts when |
| :-- | :-- | :-- |
| `mention` | `agent-issue`, `agent-pr` | A maintainer comments `/agent <request>` on an issue or pull request |
| `label` | `agent-issue` | A maintainer adds `agent:ready` to an issue |
| `ci_failure` | `agent-ci-fix` | A scheduled or main-branch workflow fails (one attempt per commit) |
| `bot_prs` | `agent-bot-fix` | A Renovate PR (dependencies, mise pins or a template update) fails its checks (one attempt) |
| `triage` | `agent-triage` | Daily: labels new issues and asks for missing details; never closes |
| `health_report` | `agent-health` | Weekly: one issue on failing schedules, stale PRs and dependency lag |
| review `on-request` / `always` | `agent-review` | A `/review` comment or the `agent:review` label, or every PR |

Only people with write access can start a job, and fork PRs never get the engine's key. Jobs that change code open draft pull requests through gh-aw's safe outputs; they cannot push to `main`, and a change to a protected path gets the `needs-human` label and the owner's review. Agent commits carry an `Assisted-by:` trailer, and the bot-fix job never runs on a commit that already has one, so agents never chase each other.

`[limits]` caps each run's minutes and turns and the runs per day. Pick the engine with the `agent_engine` question (Claude, Codex or Copilot); Gemini and Antigravity are local only.

## Turning it on

1. Add the engine's API key as a secret in the `agents` environment (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY` or `COPILOT_GITHUB_TOKEN`). `SECRETS.md` lists it, and `mise run repo:apply` creates the environment.
1. Change channels, review or engine by answering again: `copier update --trust --defaults --data 'agent_intake=["local", "form", "mention", "label", "triage"]'` renders the workflows for the new set and regenerates the provider files.
