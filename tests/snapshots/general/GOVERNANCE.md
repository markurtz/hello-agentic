<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-apache2.0 project
-->

# Governance of template-apache2.0

This page describes how decisions are made for template-apache2.0, the roles people hold, and how someone takes on more responsibility. It is kept as small as the project: it changes when the project grows.

## Model

template-apache2.0 has a **lead maintainer**, listed first in [MAINTAINERS.md](MAINTAINERS.md), who has the final say. Day-to-day decisions use lazy consensus once there are two or more maintainers: a proposal stands if no maintainer objects within a week. When maintainers disagree and discussion does not resolve it, the lead decides and records the reasoning in the issue or pull request.

- **Day-to-day changes** are decided in pull requests. A maintainer merges a change once `ci-ok` passes; with more than one maintainer, another maintainer reviews it first.
- **Larger changes** (new features, breaking changes, new dependencies, or changes to policy files) start as an issue so others can weigh in before code is written.
- **Protected paths** (workflows, release tasks, policy files, licensing and agent configuration, `[protected]` in `.config/agents.toml`) are owned by the lead in `.github/CODEOWNERS`. A pull request that touches one gets the `needs-human` label and a maintainer's review, whoever wrote it.

## Contributor Ladder

| Role | How you get there | What you can do |
| :--- | :---------------- | :-------------- |
| **Contributor** | Open an issue, a review or a pull request, following [CONTRIBUTING.md](CONTRIBUTING.md). | Propose changes, review, help others. |
| **Reviewer** | Several merged pull requests and helpful reviews in an area, then a maintainer's nomination. | Triage issues and review pull requests; your approval counts toward merging. |
| **Maintainer** | Sustained contributions and good judgment as a reviewer, nominated by a maintainer and agreed by the lead. | Merge pull requests, cut releases, manage settings and secrets as listed in [MAINTAINERS.md](MAINTAINERS.md). |

Before anyone is given access to sensitive resources (repository admin, the `release` environment or secrets), the lead reviews their history in the project, and the grant is recorded in [MAINTAINERS.md](MAINTAINERS.md) in a pull request.

## Adding and Removing Maintainers

- **Adding:** a pull request that adds the person to `.config/community.toml` (and so to MAINTAINERS.md and CODEOWNERS), approved by the lead.
- **Stepping down:** a maintainer can step down at any time; their access is removed and they move to the emeritus list.
- **Inactivity:** a maintainer inactive for six months is asked whether they want to continue, and moves to emeritus after a further month without an answer.
- **Removal:** for a breach of the [Code of Conduct](CODE_OF_CONDUCT.md) or of this page, the lead can remove a maintainer and their access.

Access to release, secrets and admin is removed the day someone leaves the maintainer list.

## Security Response

Vulnerability reports follow [SECURITY.md](SECURITY.md). Only maintainers with access to the repository's security advisories see a report before it is published.

## Releases

Releases are cut from `main` by tagging it `vX.Y.Z`. Only maintainers can release: the tag comes from the release workflow, and publishing waits for a maintainer's approval in the `release` environment. [DEVELOPING.md](DEVELOPING.md#releasing) has the steps.

## Changing This Document

Changes to this page follow the "larger changes" process above and need the lead's approval. It is reviewed every year, with SECURITY.md and MAINTAINERS.md, when the yearly review issue opens.
