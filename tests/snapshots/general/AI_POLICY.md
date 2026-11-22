<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-apache2.0 project
-->

# AI Policy for template-apache2.0

template-apache2.0 welcomes contributions made with AI tools, from code completion to coding agents that open pull requests. This policy keeps those contributions accountable, reviewable and legally clean.

## Principles

1. **A person is responsible for every change.** Whoever opens, labels or merges a pull request is accountable for it, whatever tools wrote it.
1. **Disclose AI use.** Say what was AI-assisted, so reviewers know where to look harder.
1. **Same bar for everyone.** AI-written changes pass the same checks (`mise run check` locally, `ci-ok` in CI) and the same review as any other change. There is no fast path and no extra approval.
1. **Respect licenses.** Do not submit output you have reason to believe reproduces code under an incompatible license.

## Disclosure

- **Pull requests:** fill in the "Use of AI" section of the PR template. Pull requests opened by agents fill in the "Agent work" section automatically: the task link, the commands run and their results, the files touched, and open questions.
- **Commits:** add an `Assisted-by: <provider>/<model>` trailer to commits with substantial AI-generated content, for example `Assisted-by: claude/claude-opus-5`.

## Developer Certificate of Origin

The [DCO](https://developercertificate.org/) applies to AI-assisted work exactly as to any other work: by signing off, you certify that you have the right to submit the change under the project's license.

- **Local agents** (CLI and IDE) commit as the person running them, with that person's `Signed-off-by` and the `Assisted-by` trailer.
- **CI agents** commit as the repository's bot identity. The DCO check exempts a bot's commit only when GitHub verified its signature, and only on a pull request opened from this repository by a bot, or by a collaborator. A maintainer merges every pull request, and the repository requires sign-off on web commits, so the squash merge adds that maintainer's `Signed-off-by`: a person certifies every change that reaches `main`.

## How Agents Work in This Repository

- [AGENTS.md](AGENTS.md) holds the instructions every agent reads: setup, the standard verbs, code standards and boundaries. It is generated from the repository's tasks and checked in CI, so it stays accurate.
- Agents can be asked to work through the **Agent Task** issue form, which asks for a goal, acceptance checks (commands that must pass), files in scope, and what is out of scope.
- Agents are asked to open pull requests as drafts and to mark them ready once `ci-ok` passes.
- Agents never merge: AGENTS.md forbids it, and no agent identity can bypass the `main` branch rules. A pull request that changes a protected path (workflows, release tasks, policy files, licensing and agent configuration, listed under `[protected]` in `.config/agents.toml`) gets the `needs-human` label and waits for a maintainer's review.

## Reporting Problems

If you believe an AI-assisted contribution violates this policy or a license, open an issue or contact a maintainer listed in [MAINTAINERS.md](MAINTAINERS.md). For security concerns, follow [SECURITY.md](SECURITY.md).
