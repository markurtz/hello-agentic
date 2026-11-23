---
# agent-review: inline review comments on a pull request, never an approval.
# Runs on request: a `/review` comment or the `agent:review` label.
# Source of agent-review.lock.yml: edit this file, then run `mise run agents:compile`.
on:
  slash_command:
    name: review
    events: [pull_request_comment]
  label_command:
    name: agent:review
    events: [pull_request]
  roles: [admin, maintainer, write]
permissions:
  contents: read
  issues: read
  pull-requests: read
  actions: read
concurrency:
  group: agent-review-${{ github.event.pull_request.number || github.event.issue.number }}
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
  create-pull-request-review-comment:
    max: 20
  submit-pull-request-review:
    max: 1
    # Comments only: a person approves or requests changes.
    allowed-events: [COMMENT]
---

# Review the pull request

Review pull request #${{ github.event.pull_request.number || github.event.issue.number }} in this repository. Read its diff, description and linked issue with the GitHub tools, and the conventions in `AGENTS.md` and the skills that cover the changed files.

Leave inline comments only where they help: bugs, missing tests, broken conventions, unclear names, docs that no longer match. Say why and suggest a fix. Then submit one review with event COMMENT that sums up the most important points. Never approve and never request changes; a person decides. Do not repeat what CI already reports.

You do not change files in this job, so `mise run check` is optional here; run it when a claim depends on it.
