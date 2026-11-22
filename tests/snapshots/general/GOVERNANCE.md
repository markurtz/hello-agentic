<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-apache2.0 project
-->

# Governance of template-apache2.0

This document describes how decisions are made for template-apache2.0 and how people take on more responsibility in the project.

## Roles

| Role            | Who                                   | Responsibilities                                                                 |
| :-------------- | :------------------------------------ | :------------------------------------------------------------------------------- |
| **Users**       | Anyone using template-apache2.0       | Report bugs, request features, and help others.                                  |
| **Contributors**| Anyone with a merged pull request     | Propose changes through pull requests, following [CONTRIBUTING.md](CONTRIBUTING.md). |
| **Maintainers** | Listed in [MAINTAINERS.md](MAINTAINERS.md) | Review and merge pull requests, triage issues, cut releases, and enforce the [Code of Conduct](CODE_OF_CONDUCT.md). |
| **Lead**        | [markurtz](https://github.com/markurtz) | Sets direction, resolves disagreements, and owns the repository settings and secrets. |

## Decision Making

- **Day-to-day changes** are decided in pull requests. A maintainer merges a change once `ci-ok` passes. When the project has more than one maintainer, another maintainer reviews it first; the branch rules require `ci-ok` and a pull request, not an approval count, so a sole maintainer can still merge.
- **Larger changes** (new features, breaking changes, new dependencies, or changes to policy files) start as an issue so others can weigh in before code is written.
- Maintainers aim for consensus. When consensus is not reached in a reasonable time, the lead decides and records the reasoning in the issue or pull request.
- **Protected paths** (workflows, release tasks, policy files, licensing and agent configuration, listed under `[protected]` in `.config/agents.toml`) are owned by the lead in `.github/CODEOWNERS`. A pull request that touches one gets the `needs-human` label, and a maintainer reviews it whoever wrote the change.

## Becoming a Maintainer

Contributors who show sustained, high-quality contributions and good judgment in reviews may be invited to become maintainers by the existing maintainers. New maintainers are added to [MAINTAINERS.md](MAINTAINERS.md) in a pull request.

Maintainers who are inactive for six months, or who ask to step down, move to the emeritus list in [MAINTAINERS.md](MAINTAINERS.md).

## Releases

Releases are cut from `main` by tagging it `vX.Y.Z`. Only maintainers can release: the tag comes from the `release-manual` workflow or from an admin, and publishing waits for a maintainer's approval in the `release` environment. [DEVELOPING.md](DEVELOPING.md#releasing) has the steps.

## Changes to This Document

Changes to this governance document follow the "larger changes" process above and need the lead's approval.
