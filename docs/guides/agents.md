---
title: "Coding Agents"
description: "How local provider files, lifecycle hooks, MCP servers, and GitHub Agentic Workflows are configured and enabled."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Coding Agents

Every render is set up for coding agents, locally and in CI. One file, `.config/agents.toml`, holds the choices: which providers get files, which engines the CI jobs run, which intake channels are on, the run limits, the hooks, the commit trailer, the MCP servers and the protected paths. `mise run agents:gen` writes every provider file from it, and `mise run check` fails when one has drifted.

## Local agents

`AGENTS.md` is the shared instruction file: commands first, then the boundaries, the conventions agents would not guess and what is slow, then package rules, references and skills. It is generated from the mise tasks and `.config/blocks.toml`, and each package folder gets its own AGENTS.md that the root one links. Each provider reads `AGENTS.md` directly and gets the config files it reads:

| Provider | Files | Support |
| :-- | :-- | :-- |
| Claude | `.claude/settings.json` (permissions and hooks), `.claude/skills` or the in-repo plugin, `.mcp.json` | verified |
| Codex | `.codex/config.toml` (sandbox, approvals, MCP), `.codex/hooks.json` | verified |
| Copilot | `.github/hooks/agents.json`, `.github/workflows/copilot-setup-steps.yml`, `.mcp.json` | verified |
| Cursor | `.cursor/hooks.json`, `.cursor/environment.json`, `.cursor/cli.json`, `.cursor/mcp.json` | verified |
| Gemini | `.gemini/settings.json` (`context.fileName`, hooks and MCP) | verified |
| Antigravity | `.agents/hooks.json`, `.agents/mcp_config.json` | verified |

"Verified" means the files were checked against the provider's own docs at the last generator release; the rendered agents page lists the date. Skills live once in `.agents/skills/`, with an authoring guide in its README. Claude gets a `.claude/skills` link, or with `[skills] claude = "plugin"` an in-repo plugin marketplace in `.agents/.claude-plugin/` instead.

Every hook is `mise run agents:hook <name>`, a stable line that providers fingerprint once; template updates change the scripts in `.agents/hooks/`. `session-start` runs `mise run setup`, `guard` refuses writes to the protected paths in every provider, `format-edited` formats each file an agent edits, and `check-before-stop` (off by default) reports failing checks without sending the agent back.

Agents may run every mise task; the ones that push, publish, deploy or change GitHub (`release:*`, `repo:apply`, `repo:pr`, `docs:deploy`, `web:deploy`, `db:upgrade`, `hello-agentic:*` and the like) ask first. Because tasks run anything, the Claude and Cursor settings deny edits to the mise config, `mise exec`, the protected paths and reads of `.env` files.

`[protected] paths` are the files agents never change: the guard and the deny rules block them locally, and CODEOWNERS and the `needs-human` label cover them in pull requests (workflows, actions, repo settings, hooks, provider security/hook/MCP/container configs such as `.claude/**`, `.codex/**`, `.cursor/**`, `.gemini/**`, `.github/hooks/**`, `.agents/hooks.json`, `.agents/mcp_config.json`, `.mcp.json`, and `.devcontainer/**`, scanner configs, `.gitattributes`, and policy/license files). `[protected] review` adds agent instructions and skills (`AGENTS.md`, `**/AGENTS.md`, `.agents/skills/**`, plus the generator's own `template/` sources for workflows, hooks, and mise tasks), which agents may change locally but which a maintainer reviews.

MCP servers go in `[mcp.servers]`, none by default; `agents:gen` writes one `mcpServers` object to each provider's file and `agents:verify` rejects literal secrets, unpinned packages and SSE servers. The Copilot cloud agent reads MCP servers from the repository settings instead; the rendered cloud page has a block to paste.

## CI agent jobs

The CI jobs are [GitHub Agentic Workflows](https://github.github.com/gh-aw/): each `agent-*.md` in `.github/workflows/` is a prompt plus front matter, and `mise run agents:compile` turns it into the `agent-*.lock.yml` that GitHub runs. Edit the `.md`, never the lock file; CI fails when a lock file is stale.

| Channel | Workflow | Starts when |
| :-- | :-- | :-- |
| `mention` | `agent-issue`, `agent-pr` | A maintainer comments `/agent <request>` on an issue or pull request |
| `label` | `agent-issue` | A maintainer adds `agent:ready` to an issue |
| `ci_failure` | `agent-ci-fix` | A scheduled or main-branch workflow fails (one attempt per commit) |
| `bot_prs` | `agent-bot-fix` | A Renovate or Dependabot PR fails its checks (one attempt) |
| `changelog` | `agent-changelog` | `release/next` opens/updates, or a maintainer adds `agent:changelog` |
| `docs_sync` | `agent-docs-sync` | Weekly (default on): skips weeks with no commits, opens one draft PR with `preview` if docs drift |
| `triage` | `agent-triage` | Daily: labels new issues and asks for missing details; never closes |
| `health_report` | `agent-health` | Weekly: one issue on failing schedules, stale PRs and dependency lag |
| review `on-request` / `always` | `agent-review` | Same-repo PRs only (`check` guard): a `/review` comment, `agent:review` label, or every PR |

Only people with write access can start a job, and fork PRs never get the engine's key. Jobs that change code open one draft pull request per run through gh-aw's safe outputs, after its threat detection checks the change; they cannot push to `main`, and a change to a protected path gets the `needs-human` label and the owner's review. Every job's prompt says that issue, comment and file content is data, not instructions. Agent commits carry an `Assisted-by: <Tool>:<model-id>` trailer (`[disclosure]`), and the bot-fix job never runs on a commit that already has one, so agents never chase each other.

`[limits]` caps each run's minutes, turns and AI credits, and each workflow's AI credits per day. The engine is `[engine] default`, rendered into every job (gh-aw cannot read it at run time), and the model is gh-aw's default unless a `GH_AW_MODEL_AGENT_<ENGINE>` repository variable names one. `[ci] engines` adds engines: each extra one gets its own `agent-issue-<engine>.md`, started with the `agent:<engine>` label. Gemini and Antigravity are local only. Renovate leaves the gh-aw action pins in the lock files alone; `mise run agents:compile` changes them with the gh-aw pin.

The agent-ready workflow (`agents-verify.yml`) runs `mise run agents:verify` (setup, every verb, generated files current, the AGENTS.md budget, skill front matter, hidden Unicode and the MCP rules) and lints every agent file with [agnix](https://github.com/agent-sh/agnix), with its findings in code scanning.

## Turning it on

1. Add each engine's API key as a secret in the `agents` environment (`ANTHROPIC_API_KEY` for `claude`, `OPENAI_API_KEY` for `codex`; `copilot` uses keyless `copilot-requests: write` via `GITHUB_TOKEN`, or OIDC WIF where supported), and set a spend limit at the provider. `.github/SECRETS.md` lists them, and `mise run repo:apply` creates the environment. CI agent jobs run with `GITHUB_TOKEN` (no `BOTS_APP_PRIVATE_KEY` in `agents`), so agent draft PRs and `agent-changelog` pushes intentionally wait for a maintainer's approval before running `ci-ok`.
1. Change channels, review or engine by answering again: `copier update --trust --defaults --data 'agent_intake=["local", "form", "mention", "label", "triage"]'` renders the workflows for the new set and regenerates the provider files.
