---
# agent-pr: a maintainer's `/agent <request>` on a pull request pushes follow-up
# commits to that pull request's branch (same-repository pull requests only).
# Source of agent-pr.lock.yml: edit this file, then run `mise run agents:compile`.
on:
  slash_command:
    name: agent
    events: [pull_request_comment]
  roles: [admin, maintainer, write]
  reaction: eyes
permissions:
  contents: read
  issues: read
  pull-requests: read
  actions: read
concurrency:
  group: agent-pr-${{ github.event.issue.number }}
  cancel-in-progress: false
engine: claude
# The engine's API key lives in the agents environment (SECRETS.md).
environment: agents
max-turns: 60
timeout-minutes: 30
network:
  allowed:
    - defaults
    - github
    # uv installs the Python tools from PyPI in every repo.
    - python
    - node
    - rust
    - playwright
    - containers
    - mise.run
    - mise.jdx.dev
    - mise-versions.jdx.dev
    - dhi.io
    - sh.rustup.rs
    - static.rust-lang.org
    - index.crates.io
    - static.crates.io
    - nodejs.org
    - registry.npmjs.org
    - cdn.playwright.dev
    - playwright.download.prss.microsoft.com
    - fonts.googleapis.com
    - fonts.gstatic.com
    - unpkg.com
tools:
  bash: true
  edit:
  github:
    toolsets: [default]
    # This repository only. Issues and PRs from anyone stay readable (triage
    # reads new issues), so content is not filtered by its author's standing.
    allowed-repos: "${{ github.repository }}"
    min-integrity: none
steps:
  - uses: ./.github/actions/setup
  - name: Set up the repo (AGENTS.md)
    run: mise run setup
  # The daily cap in .config/agents.toml [limits], across every agent job.
  - name: Stop past the daily run cap
    env:
      GH_TOKEN: ${{ github.token }}
      DAILY_RUNS: "20"
    run: |
      since=$(date -u +%Y-%m-%dT00:00:00Z)
      count=0
      for workflow in .github/workflows/agent-*.lock.yml; do
        runs=$(gh run list -R "$GITHUB_REPOSITORY" --workflow "$(basename "$workflow")" \
          --created ">=$since" --limit 100 --json databaseId --jq length)
        count=$((count + runs))
      done
      if [ "$count" -gt "$DAILY_RUNS" ]; then
        echo "::error::$count agent runs today, over the cap of $DAILY_RUNS (.config/agents.toml [limits] daily_runs)"
        exit 1
      fi
safe-outputs:
  push-to-pull-request-branch:
    target: triggering
    protected-files: fallback-to-issue
  add-comment:
    max: 1
---

# Follow up on the pull request

A maintainer asked for changes on pull request #${{ github.event.issue.number }}. Read the pull request, its review comments and the request in the triggering comment with the GitHub tools.

Only work on a pull request whose branch is in this repository; for a fork's pull request, add one comment saying the agent cannot push there and stop. Make the requested change on the pull request's branch and push it. Reply with one comment that says what changed, or what you need if the request is unclear.

## Rules for every run

- Read `AGENTS.md` first, then the skills in `.agents/skills/` that fit the task: `run-checks` always, and `write-tests`, `fix-ci` or a block's skill when they apply.
- Change only what the task needs. Never change the protected paths listed in `.config/agents.toml` `[protected]`; if the task needs one changed, stop and say so in your output instead.
- Run `mise run format`, then `mise run check`, and make it pass before any pull request or push. Never skip, disable or weaken a check or a test to get green.
- End every commit message with an `Assisted-by: claude/<model>` trailer, as `AI_POLICY.md` asks.
- Fill the pull request template's "Agent Work" section: the task link, the commands you ran with their results, the files you touched and any open questions.
- Finish with a short summary for the job summary: what you did, what you checked, and what is left.
