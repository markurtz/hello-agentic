---
# agent-changelog: a maintainer adds `agent:changelog` to the release pull request,
# and the agent rewrites that release's CHANGELOG.md section from every entry in
# it, then pushes one commit for review. It never tags, publishes or merges: the
# release pull request's review approves the result.
# Source of agent-changelog.lock.yml: edit this file, then run `mise run agents:compile`.
on:
  label_command:
    name: agent:changelog
    events: [pull_request]
  roles: [admin, maintainer]
permissions:
  contents: read
  issues: read
  pull-requests: read
  actions: read
concurrency:
  group: agent-changelog-${{ github.event.pull_request.number }}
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
    # Only the release pull request (release-pr.yml titles it `release: vX.Y.Z`).
    title-prefix: "release: "
    protected-files: fallback-to-issue
  add-comment:
    max: 1
---

# Tidy the release's changelog

A maintainer asked for a cleaner changelog on release pull request #${{ github.event.pull_request.number }}. Read the pull request and the new section at the top of `CHANGELOG.md` on its branch, and the pull requests each entry came from, with the GitHub tools.

Rewrite only that release's section, and keep its structure: the `## [X.Y.Z]` heading and date, scopes as `###` headings, and the types Added, Changed, Deprecated, Removed, Fixed and Security as `####` headings, in that order, plus Migrations.

- Group entries that describe one change into one line, and drop entries that cancel out (a change and its revert).
- Write each line for a user upgrading: what changed and why it matters, in plain words. Keep each line's pull request link.
- Check Migrations: every breaking change, removal and deprecation needs a line saying what users must do, and nothing else belongs there.
- Never invent a change that no entry or pull request supports, and never touch released sections, the version number or any other file.

Push one commit with the rewritten section to the pull request's branch, then add one comment listing what you merged, reworded or added to Migrations. If the section already reads well, push nothing and say so.

## Rules for every run

- Read `AGENTS.md` first, then the skills in `.agents/skills/` that fit the task: `run-checks` always, and `write-tests`, `fix-ci` or a block's skill when they apply.
- Change only what the task needs. Never change the protected paths listed in `.config/agents.toml` `[protected]`; if the task needs one changed, stop and say so in your output instead.
- Run `mise run format`, then `mise run check`, and make it pass before any pull request or push. Never skip, disable or weaken a check or a test to get green.
- End every commit message with an `Assisted-by: claude/<model>` trailer, as `AI_POLICY.md` asks.
- Fill the pull request template's "Agent Work" section: the task link, the commands you ran with their results, the files you touched and any open questions.
- Finish with a short summary for the job summary: what you did, what you checked, and what is left.
