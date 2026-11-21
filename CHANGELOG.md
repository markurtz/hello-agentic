<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project
-->

# Changelog

All notable changes to the generator are listed here. Each release has a **Migrations** heading when rendered repos need to move files or take manual steps.

## Unreleased

### Added

- Generator skeleton: copier questions, the block framework, and the blocks, names, versions and fmt Jinja extensions.
- Composition shells for `mise.toml`, tool pins, `.config/blocks.toml`, `.gitignore` and `pr.yml`.
- `examples/` with the general and minimal answers, the `template-tools` CLI, and unit and integration tests.
- The generator's Zensical docs site.
- REUSE-compliant licensing: two-line SPDX headers, NOTICE, REUSE.toml and LICENSES/, in the generator and in every render.
- Core block: community and policy files (README, CHANGELOG, CITATION.cff, CODE_OF_CONDUCT, CONTRIBUTING, DEVELOPING, SECURITY, SUPPORT, GOVERNANCE, MAINTAINERS, AI_POLICY), issue forms (bug, feature, agent-task), the PR template, `.config/` tool configs, editor and devcontainer settings, and the `core:format`, `core:lint`, `core:security` and `core:test-int` file tasks.
- `repo_name` question for repos whose GitHub name differs from the slug (for example `template-apache2.0`).
- End-to-end tests that render each example and run its own setup, verbs and git hooks.
- Docs block (general form): `zensical.toml`, the standard `docs/` tree with community pages included from the root files, a configuration page generated from `.env.example`, `llms.txt` at build time, and the `docs:build`, `docs:serve`, `docs:test-int` and `docs:deploy` (mike for Zensical, pinned) tasks.
- Derived files: `.config/agents.toml` from the answers, seven agent skills, the format-on-edit hook, and the `agents:gen` and `repo:gen` uv scripts that write AGENTS.md, the provider files, `docs/agents/`, CODEOWNERS, Dependabot, labeler and path filters, SECRETS.md, the label list and the `.gitignore` block section, all drift-checked by `mise run check`.
- Workflows and settings: the `setup` and `ci-failure` composite actions; a reusable staged `ci.yml` (changes, quality, functional, integrity, build, e2e, with stage gates) called by `pr.yml`, `main.yml` and `nightly.yml`; `weekly`, `release-pr` (off behind `RELEASE_PR_ENABLED`), `release`, `release-manual`, `security`, `maintenance`, `pr-report` and `previews`; every action SHA-pinned and checked by actionlint and zizmor. `.github/settings.toml` with `repo:apply` (`--dry-run`, `--check`, `--issue`), plus the `release:*`, `repo:pr`, `template:update`, `docs:preview` and `docs:prune` tasks.
