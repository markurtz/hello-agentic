# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the template-apache2.0 project
# Managed by markurtz/template (version in .copier-answers.yml) — local edits are kept by copier update but may conflict
"""
The community files: MAINTAINERS.md and the data-backed regions of the policies.

``mise run repo:gen`` calls :func:`files` to rewrite each region between
``<!-- >>> template:<name> -->`` and ``<!-- <<< template:<name> -->`` in
CONTRIBUTING.md, SECURITY.md, AI_POLICY.md and MAINTAINERS.md, and
:func:`block_owners` for CODEOWNERS. The prose outside the markers belongs to
the project and is never touched.

Inputs, read at run time so the files follow the repo as it changes:

- ``.config/community.toml``: maintainers, response and security timelines,
  the conduct and security contacts, and the policy review year.
- ``.config/agents.toml``: the project name, providers, the CI engine and the
  intake channels.
- ``.config/blocks.toml``: the block names, which are the PR title scopes.
- ``.github/workflows/maintenance.yml``: the stale bot's day counts.

Standard library only, so it runs before ``mise run setup``.
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any

from _readme import splice

__all__ = [
    "EXTRA_SCOPES",
    "FILES",
    "Community",
    "block_owners",
    "files",
    "load",
    "render",
]

EXTRA_SCOPES: Annotated[
    tuple[str, ...],
    "PR title scopes beyond the block names.",
] = ("deps", "ci", "docs", "release")
FILES: Annotated[
    tuple[str, ...],
    "The files with generated regions, in the order repo:gen reports them.",
] = ("CONTRIBUTING.md", "SECURITY.md", "AI_POLICY.md", "MAINTAINERS.md")
ACCESS: Annotated[
    dict[str, str],
    "The sensitive resources a maintainer can hold, and what each covers.",
] = {
    "admin": "repository admin: settings, rulesets and environments",
    "release": "approves the `release` environment, which publishes packages",
    "secrets": "manages the environment secrets in SECRETS.md",
}
PROVIDERS: Annotated[
    dict[str, str],
    "Display names of the agent providers.",
] = {
    "antigravity": "Antigravity",
    "claude": "Claude Code",
    "codex": "Codex",
    "copilot": "GitHub Copilot",
    "cursor": "Cursor",
    "gemini": "Gemini CLI",
}
CI_CHANNELS: Annotated[
    dict[str, str],
    "CI intake channels and the maintainer action that starts each one.",
] = {
    "mention": "a maintainer comments `/agent <request>` on an issue or pull request",
    "label": "a maintainer adds the `agent:ready` label to an issue",
    "ci_failure": "a scheduled or `main` run fails and opens a `ci-failure` issue (one attempt)",
    "bot_prs": "a bot pull request the maintainers set up (Renovate: dependencies, mise pins, template updates) fails `ci-ok` (one attempt)",
    "triage": "a daily schedule a maintainer turned on: labels new issues, never closes or merges",
    "health_report": "a weekly schedule a maintainer turned on: opens one report issue",
}


@dataclass(frozen=True)
class Community:
    """Everything the community regions are built from."""

    name: str
    repo: str
    config: dict[str, Any]
    agents: dict[str, Any]
    blocks: dict[str, Any]
    stale: dict[str, int]

    @property
    def maintainers(self) -> list[dict[str, Any]]:
        """The maintainers, lead first."""
        return list(self.config.get("maintainers", []))

    @property
    def lead(self) -> str:
        """The lead's GitHub handle, or an empty string."""
        return self.maintainers[0]["github"] if self.maintainers else ""

    @property
    def security(self) -> dict[str, Any]:
        """The ``[security]`` table."""
        return dict(self.config.get("security", {}))


def load(root: Path) -> Community:
    """
    Read the files the regions are built from.

    :param root: The repository root.
    :returns: The community data.
    """
    agents = _toml(root / ".config/agents.toml")
    project = agents.get("project", {})
    stale = _stale_days(root / ".github/workflows/maintenance.yml")
    return Community(
        name=project.get("name", root.name),
        repo=project.get("repo", ""),
        config=_toml(root / ".config/community.toml"),
        agents=agents,
        blocks=_toml(root / ".config/blocks.toml"),
        stale=stale,
    )


def files(root: Path) -> dict[str, str]:
    """
    Splice the regions into each community file the repo has.

    :param root: The repository root.
    :returns: Path to new text; empty when ``.config/community.toml`` is missing.
    """
    if not (root / ".config/community.toml").is_file():
        return {}
    community = load(root)
    out: dict[str, str] = {}
    for path, regions in render(community).items():
        target = root / path
        if target.is_file():
            out[path] = splice(target.read_text(encoding="utf-8"), regions)
    return out


def render(community: Community) -> dict[str, dict[str, str]]:
    """
    Build every region body.

    :param community: The community data.
    :returns: File path to region name to body.
    """
    return {
        "CONTRIBUTING.md": {
            "response": response(community),
            "scopes": scopes(community),
            "lifecycle": lifecycle(community),
        },
        "SECURITY.md": {
            "versions": versions(),
            "reporting": reporting(community),
            "timeline": timeline(community),
            "owner": owner(community),
        },
        "AI_POLICY.md": {"agents": agents(community)},
        "MAINTAINERS.md": {
            "maintainers": maintainers_table(community),
            "emeritus": emeritus_table(community),
        },
    }


def block_owners(community: Community, block: str) -> list[str]:
    """
    List the CODEOWNERS owners of a block: the lead and every maintainer of it.

    :param community: The community data.
    :param block: The block name.
    :returns: ``@handle`` entries, lead first, without duplicates.
    """
    handles = [community.lead] if community.lead else []
    handles += [
        entry["github"]
        for entry in community.maintainers
        if block in entry.get("areas", []) or "all" in entry.get("areas", [])
    ]
    return [f"@{handle}" for handle in dict.fromkeys(handles)]


# ------------------------------------------------------------------ CONTRIBUTING


def response(community: Community) -> str:
    """
    Build the first-response promise.

    :param community: The community data.
    :returns: Markdown.
    """
    days = int(community.config.get("response_days", 7))
    return (
        f"A maintainer gives every new issue and pull request a first response within "
        f"**{days} days**: an answer, a label or a question. If {days} days pass with "
        "no reply, comment again to bump it; nothing is lost by asking."
    )


def scopes(community: Community) -> str:
    """
    Build the list of PR title scopes.

    :param community: The community data.
    :returns: Markdown.
    """
    names = dict.fromkeys([*community.blocks, *EXTRA_SCOPES])
    return "Known scopes: " + ", ".join(f"`{name}`" for name in names) + "."


def lifecycle(community: Community) -> str:
    """
    Build the pull request lifecycle, with the stale bot's numbers.

    :param community: The community data.
    :returns: Markdown.
    """
    return "\n".join(
        (
            "1. **Draft:** open the pull request as a draft while you work; CI runs on every push.",
            "1. **Checks:** mark it ready once `ci-ok` passes; it includes the title check.",
            "1. **Review:** a maintainer reviews it; the owners in `.github/CODEOWNERS` are asked automatically.",
            "1. **Merge:** a maintainer squash merges it, so the title becomes the commit on `main`.",
            (
                f"1. **Stale:** an issue with no activity for {community.stale['issue-stale']} days is marked "
                f"`stale` and closes {community.stale['issue-close']} days later unless someone comments; "
                "confirmed bugs, security reports, `help wanted` and `good first issue` never go stale. "
                f"A pull request labelled `waiting-on-author` is marked stale after {community.stale['pr-stale']} "
                f"days without activity and closes {community.stale['pr-close']} days later; other pull requests "
                "never go stale. A maintainer can add `pinned` to keep either open."
            ),
        )
    )


# ------------------------------------------------------------------ SECURITY


def versions() -> str:
    """
    Build the supported-versions table and when a version stops getting fixes.

    :returns: Markdown.
    """
    return "\n".join(
        (
            "| Version | Supported |",
            "| :------ | :-------- |",
            "| Latest minor release (`X.Y.*`) | :white_check_mark: |",
            "| Previous minor release, from 1.0 on | :white_check_mark: security fixes only |",
            "| Anything older | :x: |",
            "",
            (
                "Before 1.0, only the latest minor release gets fixes. From 1.0 on, the previous "
                "minor release also gets security fixes until the next minor release after it "
                "ships. Fixes land on `main` and ship as a patch release."
            ),
        )
    )


def reporting(community: Community) -> str:
    """
    Build the reporting channels: private vulnerability reporting, then the mailbox.

    :param community: The community data.
    :returns: Markdown.
    """
    advisories = f"{community.repo}/security/advisories/new"
    lines = [
        (
            f"1. **GitHub private vulnerability reporting (preferred):** [open a private report]({advisories}). "
            "The form asks for the affected version and component, and whether you know of active "
            "exploitation. The report stays private until the advisory is published."
        ),
    ]
    contact = str(community.security.get("contact", "")).strip()
    if contact:
        lines.append(
            f'1. **Email:** if you cannot use GitHub, write to **{contact}** with "Security" in the subject.'
        )
    return "\n".join(lines)


def timeline(community: Community) -> str:
    """
    Build the coordinated-disclosure timeline.

    :param community: The community data.
    :returns: Markdown.
    """
    security = community.security
    ack = int(security.get("ack_days", 7))
    triage = int(security.get("triage_days", 14))
    disclosure = int(security.get("disclosure_days", 90))
    return "\n".join(
        (
            "| Step | Target |",
            "| :--- | :----- |",
            f"| Acknowledge the report | within {ack} days |",
            f"| Triage: confirm it, rate its severity (CVSS) and agree a plan with you | within {triage} days |",
            "| Fix a critical or high severity issue | within 30 days of triage |",
            "| Fix a medium or low severity issue | within 90 days of triage, or the next release |",
            f"| Publish the advisory | when the fix ships, or {disclosure} days after the report, whichever is first |",
        )
    )


def owner(community: Community) -> str:
    """
    Build the policy owner and review line.

    :param community: The community data.
    :returns: Markdown.
    """
    reviewed = str(community.security.get("reviewed", "")).strip()
    lead = (
        f"[@{community.lead}](https://github.com/{community.lead})"
        if community.lead
        else "the lead maintainer"
    )
    line = (
        f"This policy is owned by {lead}, the lead maintainer, and reviewed every year"
    )
    if reviewed.isdigit():
        line += f": last reviewed in {reviewed}, next review due in {int(reviewed) + 1}"
    return line + ". A scheduled issue opens each January as a reminder."


# ------------------------------------------------------------------ AI_POLICY


def agents(community: Community) -> str:
    """
    Build the providers and CI agent channels this repository has set up.

    :param community: The community data.
    :returns: Markdown.
    """
    providers = [
        PROVIDERS.get(key, key)
        for key, on in community.agents.get("providers", {}).items()
        if on
    ]
    intake = community.agents.get("intake", {})
    channels = [text for key, text in CI_CHANNELS.items() if intake.get(key)]
    engine = community.agents.get("engine", {}).get("default", "")
    lines = [
        "Agent files are set up for: "
        + (", ".join(providers) if providers else "no provider")
        + ".",
    ]
    if channels:
        lines += [
            "",
            f"CI agent jobs run on the {PROVIDERS.get(engine, engine)} engine, and only when:",
            "",
            *(f"- {text}" for text in channels),
        ]
    else:
        lines += [
            "",
            "No CI agent jobs are turned on: agents only run locally, started by a person.",
        ]
    review = intake.get("review", "never")
    if review == "always":
        lines += [
            "",
            "An agent leaves review comments on every pull request; it never approves.",
        ]
    elif review == "on-request":
        lines += [
            "",
            "An agent reviews a pull request when a maintainer comments `/review` or adds `agent:review`; it never approves.",
        ]
    return "\n".join(lines)


# ------------------------------------------------------------------ MAINTAINERS


def maintainers_table(community: Community) -> str:
    """
    Build the maintainer table: name, handle, role, areas and sensitive access.

    :param community: The community data.
    :returns: Markdown.
    """
    rows = [
        "| Name | GitHub | Role | Areas | Access to sensitive resources |",
        "| :--- | :----- | :--- | :---- | :---------------------------- |",
    ]
    for index, entry in enumerate(community.maintainers):
        handle = entry["github"]
        url = _profile(handle)
        areas = entry.get("areas", [])
        area_text = (
            "all areas"
            if "all" in areas or not areas
            else ", ".join(f"`{area}`" for area in areas)
        )
        access = ", ".join(entry.get("access", [])) or "none"
        role = "Lead" if index == 0 else "Maintainer"
        rows.append(
            f"| {_cell(entry['name'])} | [@{handle}]({url}) | {role} | {area_text} | {access} |"
        )
    legend = "; ".join(f"**{key}**: {text}" for key, text in ACCESS.items())
    return "\n".join([*rows, "", f"Access: {legend}."])


def emeritus_table(community: Community) -> str:
    """
    Build the emeritus table, or a line saying there is no one yet.

    :param community: The community data.
    :returns: Markdown.
    """
    people = community.config.get("emeritus", [])
    if not people:
        return "None yet."
    rows = ["| Name | GitHub | Years |", "| :--- | :----- | :---- |"]
    rows += [
        f"| {_cell(entry.get('name', ''))} | [@{entry.get('github', '')}]({_profile(entry.get('github', ''))}) | {_cell(str(entry.get('years', '')))} |"
        for entry in people
    ]
    return "\n".join(rows)


# ------------------------------------------------------------------ helpers


def _profile(handle: str) -> str:
    """Return the URL of a user's profile, or of an ``org/team`` team page."""
    if "/" in handle:
        org, team = handle.split("/", 1)
        return f"https://github.com/orgs/{org}/teams/{team}"
    return f"https://github.com/{handle}"


def _stale_days(path: Path) -> dict[str, int]:
    """Return the stale bot's day counts: ``days-before-{issue,pr}-{stale,close}``."""
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    defaults = {"issue-stale": 365, "issue-close": 14, "pr-stale": 60, "pr-close": 14}
    found = {key: re.search(rf"days-before-{key}:\s*(\d+)", text) for key in defaults}
    return {
        key: int(match[1]) if match else defaults[key] for key, match in found.items()
    }


def _cell(text: str) -> str:
    return text.replace("|", "\\|").strip()


def _toml(path: Path) -> dict[str, Any]:
    return tomllib.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
