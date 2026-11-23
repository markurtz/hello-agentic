# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""
Integration tests: the rendered GitHub files do what the repo says they do.

actionlint and zizmor check that each workflow is valid and safe; these check
that the set fits together: every ``mise run`` names a real task, scheduled jobs
match a cron, environments and labels exist in ``.github/settings.toml``, issue
forms use only the elements GitHub accepts, and the community files carry
their generated regions (D26 of the root developer docs decisions).
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path
from typing import Any

import pytest
import yaml

from template_tools.render import community_module, render_example

pytestmark = pytest.mark.integration

MISE_RUN = re.compile(r"mise run (?:--quiet )?(?P<task>[A-Za-z0-9:_-]+)")
FORM_TYPES = frozenset({"checkboxes", "dropdown", "input", "markdown", "textarea"})
REGION = re.compile(
    r"^<!-- >>> template:(?P<name>[a-z-]+) -->\n"
    r"(?P<body>(?:.*\n)*?)<!-- <<< template:(?P=name) -->$",
    re.MULTILINE,
)


def _load(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if True in data:
        data["on"] = data.pop(True)
    return data


def _workflows(rendered: Path) -> dict[str, dict[str, Any]]:
    return {
        path.name: _load(path)
        for path in sorted((rendered / ".github/workflows").glob("*.yml"))
        if not path.name.endswith(".lock.yml")
    }


def _tasks(rendered: Path) -> set[str]:
    """Every task name a render defines: mise.toml tables and file tasks."""
    names = set(
        tomllib.loads((rendered / "mise.toml").read_text(encoding="utf-8")).get(
            "tasks", {}
        )
    )
    for path in (rendered / ".config/mise/conf.d").glob("*.toml"):
        names |= set(tomllib.loads(path.read_text(encoding="utf-8")).get("tasks", {}))
    for path in (rendered / ".mise/tasks").rglob("*"):
        if path.is_file() and not path.name.startswith("_") and path.suffix == "":
            names.add(":".join(path.relative_to(rendered / ".mise/tasks").parts))
    return names


def _settings(rendered: Path) -> dict[str, Any]:
    return tomllib.loads(
        (rendered / ".github/settings.toml").read_text(encoding="utf-8")
    )


class TestWorkflowWiring:
    """Each workflow's jobs, triggers and environments line up with the repo."""

    @pytest.mark.sanity
    def test_mise_commands_name_real_tasks(self, rendered: Path) -> None:
        """Every `mise run <task>` in a workflow or action names a defined task."""
        tasks = _tasks(rendered)
        files = [
            *(rendered / ".github/workflows").glob("*.yml"),
            *(rendered / ".github/actions").glob("*/action.yml"),
        ]
        for path in files:
            if path.name.endswith(".lock.yml"):
                continue
            for match in MISE_RUN.finditer(path.read_text(encoding="utf-8")):
                assert match["task"] in tasks, f"{path.name}: mise run {match['task']}"

    @pytest.mark.sanity
    def test_scheduled_jobs_match_a_cron(self, rendered: Path) -> None:
        """A job gated on `github.event.schedule == 'X'` names one of its crons."""
        for name, workflow in _workflows(rendered).items():
            crons = {entry["cron"] for entry in (workflow["on"].get("schedule") or [])}
            for job_id, job in workflow["jobs"].items():
                for cron in re.findall(
                    r"github\.event\.schedule == '([^']+)'", str(job.get("if", ""))
                ):
                    assert cron in crons, f"{name}:{job_id} waits for {cron!r}"

    @pytest.mark.sanity
    def test_scheduled_workflows_can_be_dispatched(self, rendered: Path) -> None:
        """Every scheduled workflow can be run by hand and has a concurrency group."""
        for name, workflow in _workflows(rendered).items():
            if "schedule" in workflow["on"]:
                assert "workflow_dispatch" in workflow["on"], name
                assert "concurrency" in workflow or name == "maintenance.yml", name

    @pytest.mark.sanity
    def test_environments_exist_in_settings(self, rendered: Path) -> None:
        """Every environment a job enters is in settings.toml (repo:apply makes it)."""
        declared = set(_settings(rendered).get("environments", {}))
        for name, workflow in _workflows(rendered).items():
            for job_id, job in workflow["jobs"].items():
                environment = job.get("environment")
                if isinstance(environment, dict):
                    environment = environment.get("name")
                if environment:
                    assert environment in declared, (
                        f"{name}:{job_id} uses {environment}"
                    )

    @pytest.mark.sanity
    def test_write_grants_are_per_job(self, rendered: Path) -> None:
        """No job asks for write-all, and only listed jobs may mint OIDC tokens."""
        for name, workflow in _workflows(rendered).items():
            for job_id, job in workflow["jobs"].items():
                permissions = job.get("permissions", {})
                assert permissions not in ("write-all", "read-all"), f"{name}:{job_id}"
                if permissions.get("id-token") == "write":
                    assert name in {
                        "release.yml",
                        "main.yml",
                        "security.yml",
                        "previews.yml",
                        "pr.yml",
                        "ci.yml",
                    }, f"{name}:{job_id}"

    @pytest.mark.sanity
    def test_labels_used_by_workflows_exist(self, rendered: Path) -> None:
        """Labels the workflows and policies name are in repo:gen's label set."""
        gen = (rendered / ".mise/tasks/repo/gen").read_text(encoding="utf-8")
        labels = set(re.findall(r'^\s+\("([^"]+)", "[0-9a-f]{6}"', gen, re.MULTILINE))
        wanted = {"stale", "pinned", "good first issue", "help wanted", "ai:extractive"}
        if (rendered / ".github/workflows/agent-changelog.md").is_file():
            wanted.add("agent:changelog")
        assert wanted <= labels, wanted - labels

    @pytest.mark.smoke
    def test_policy_review_is_yearly(self, rendered: Path) -> None:
        """maintenance.yml opens the yearly policy review issue SECURITY.md promises."""
        workflow = _load(rendered / ".github/workflows/maintenance.yml")
        crons = [entry["cron"] for entry in workflow["on"]["schedule"]]
        assert "0 9 2 1 *" in crons
        job = workflow["jobs"]["policy-review"]
        assert job["permissions"] == {"issues": "write"}
        assert "SECURITY.md" in job["steps"][0]["run"]
        assert (
            "policy-review"
            in workflow["on"]["workflow_dispatch"]["inputs"]["job"]["options"]
        )

    @pytest.mark.smoke
    def test_external_links_run_weekly(self, rendered: Path) -> None:
        """lint checks local links on every PR; the weekly job checks external ones."""
        lint = (rendered / ".mise/tasks/core/lint").read_text(encoding="utf-8")
        assert "lychee" in lint
        assert "--offline" in lint
        weekly = _load(rendered / ".github/workflows/weekly.yml")
        runs = " ".join(
            step.get("run", "") for step in weekly["jobs"]["links"]["steps"]
        )
        assert "mise run core:test-int" in runs
        ci = _load(rendered / ".github/workflows/ci.yml")
        assert "core-test-int" not in ci["jobs"]


class TestAgentChangelog:
    """The changelog agent runs only on a maintainer's label on the release PR."""

    @pytest.mark.sanity
    def test_trigger_and_outputs(self, rendered: Path) -> None:
        """Label-triggered by maintainers, pushes only to a release PR, never tags."""
        source = rendered / ".github/workflows/agent-changelog.md"
        if not source.is_file():
            pytest.skip("CI agent workflows are off")
        _, front, prompt = source.read_text(encoding="utf-8").split("---", 2)
        data = yaml.safe_load(front)
        trigger = data[True]
        assert trigger["label_command"]["name"] == "agent:changelog"
        assert set(trigger["roles"]) == {"admin", "maintainer"}
        outputs = data["safe-outputs"]
        assert outputs["push-to-pull-request-branch"]["title-prefix"] == "release: "
        assert set(outputs) == {"push-to-pull-request-branch", "add-comment"}
        assert data["permissions"]["contents"] == "read"
        assert "Deprecated" in prompt
        assert "Migrations" in prompt


class TestIssueForms:
    """Issue forms and the private vulnerability report form are valid."""

    @staticmethod
    def _check_form(path: Path) -> dict[str, Any]:
        form = yaml.safe_load(path.read_text(encoding="utf-8"))
        assert form["name"], path.name
        assert form["description"], path.name
        assert form["body"], path.name
        ids = [item["id"] for item in form["body"] if "id" in item]
        assert len(ids) == len(set(ids)), path.name
        for item in form["body"]:
            assert item["type"] in FORM_TYPES, f"{path.name}: {item['type']}"
            if item["type"] == "dropdown":
                assert item["attributes"]["options"], path.name
        return form

    @pytest.mark.smoke
    def test_vulnerability_report_form(self, rendered: Path) -> None:
        """The form asks for versions, a block, impact and known exploitation."""
        form = self._check_form(rendered / ".github/VULNERABILITY_REPORT.yml")
        fields = {item["id"]: item for item in form["body"] if "id" in item}
        assert {
            "summary",
            "versions",
            "component",
            "details",
            "impact",
            "exploitation",
        } <= set(fields)
        blocks = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        options = " ".join(fields["component"]["attributes"]["options"])
        for block in blocks:
            assert f"{block} (" in options, block

    @pytest.mark.sanity
    def test_issue_forms(self, rendered: Path) -> None:
        """Every issue form uses only the elements GitHub accepts."""
        for path in sorted((rendered / ".github/ISSUE_TEMPLATE").glob("*.yml")):
            if path.name != "config.yml":
                self._check_form(path)


class TestCommunityFiles:
    """The root community files ship in every size, with their regions current."""

    FILES = (
        "ACCESSIBILITY.md",
        "AI_POLICY.md",
        "CHANGELOG.md",
        "CITATION.cff",
        "CODE_OF_CONDUCT.md",
        "CONTRIBUTING.md",
        "DEVELOPING.md",
        "GOVERNANCE.md",
        "MAINTAINERS.md",
        "SECURITY.md",
        "SUPPORT.md",
    )

    @pytest.mark.smoke
    def test_files_ship(self, rendered: Path) -> None:
        """Every root file ships, including ACCESSIBILITY.md, in every size."""
        for name in self.FILES:
            assert (rendered / name).is_file(), name
        assert (rendered / ".config/community.toml").is_file()

    @pytest.mark.sanity
    def test_regions_filled_and_current(self, rendered: Path) -> None:
        """The community regions are filled, and repo:gen would not change them."""
        module = community_module(rendered)
        assert module is not None
        wanted = module.files(rendered)
        assert set(wanted) == set(module.FILES)
        for name, text in wanted.items():
            current = (rendered / name).read_text(encoding="utf-8")
            assert current == text, name
            for match in REGION.finditer(current):
                assert match["body"].strip(), f"{name}: {match['name']} is empty"

    @pytest.mark.sanity
    def test_code_of_conduct_is_covenant_3(self, rendered: Path) -> None:
        """CC 3.0 verbatim, under its own license, with the reporting note filled in."""
        text = (rendered / "CODE_OF_CONDUCT.md").read_text(encoding="utf-8")
        assert "# Contributor Covenant 3.0 Code of Conduct" in text
        assert "## Addressing and Repairing Harm" in text
        assert "[NOTE" not in text
        # Built at runtime so reuse does not read the literal as this file's tag.
        assert "-".join(("SPDX", "License", "Identifier")) + ": CC-BY-SA-4.0" in text
        assert (rendered / "LICENSES/CC-BY-SA-4.0.txt").is_file()

    @pytest.mark.sanity
    def test_security_policy(self, rendered: Path) -> None:
        """SECURITY.md has the CVD sections, and no mailbox by default."""
        text = (rendered / "SECURITY.md").read_text(encoding="utf-8")
        for heading in (
            "## Supported Versions",
            "## Reporting a Vulnerability",
            "## What Happens Next",
            "## Safe Harbour",
            "## Verifying Releases",
            "## Policy Owner",
        ):
            assert heading in text, heading
        assert "/security/advisories/new" in text
        assert "within 7 days" in text
        assert "90 days after the report" in text
        assert "**Email:**" not in text

    @pytest.mark.sanity
    def test_codeowners_lead(self, rendered: Path) -> None:
        """The first maintainer is the lead, who owns every block in CODEOWNERS."""
        module = community_module(rendered)
        assert module is not None
        data = module.load(rendered)
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        assert data.lead == answers["maintainers"][0]["github"]
        for block in data.blocks:
            assert module.block_owners(data, block)[0] == f"@{data.lead}"

    @pytest.mark.smoke
    def test_no_funding_by_default(self, rendered: Path) -> None:
        """FUNDING.yml is off unless the funding answer names a Sponsors account."""
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        assert (rendered / ".github/FUNDING.yml").is_file() == bool(
            answers.get("funding")
        )


@pytest.fixture(scope="module")
def community(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A general render with every community answer set away from its default."""
    return render_example(
        "general",
        destination=tmp_path_factory.mktemp("community") / "general",
        skip_tasks=True,
        overrides={
            "maintainers": [
                {
                    "name": "Ada Lovelace",
                    "github": "ada",
                    "areas": ["all"],
                    "access": ["admin", "release", "secrets"],
                },
                {
                    "name": "Grace Hopper",
                    "github": "grace",
                    "areas": ["docs"],
                    "access": ["release"],
                },
            ],
            "governance_model": "council",
            "response_days": 3,
            "security_contact": "security@example.com",
            "ack_days": 5,
            "disclosure_days": 60,
            "conduct_contact": "conduct@example.com",
            "funding": "ada",
            "preferred_citation": {
                "type": "article",
                "title": "A Paper",
                "doi": "10.1234/x",
            },
        },
    )


class TestCommunityAnswers:
    """Each community answer reaches the files it promises to change."""

    @pytest.mark.sanity
    def test_maintainers_and_owners(self, community: Path) -> None:
        """Both maintainers are listed; Grace co-owns the docs block with the lead."""
        text = (community / "MAINTAINERS.md").read_text(encoding="utf-8")
        assert (
            "| Ada Lovelace | [@ada](https://github.com/ada) | Lead | all areas"
            " | admin, release, secrets |" in text
        )
        assert (
            "| Grace Hopper | [@grace](https://github.com/grace) | Maintainer"
            " | `docs` | release |" in text
        )
        module = community_module(community)
        assert module is not None
        data = module.load(community)
        assert module.block_owners(data, "docs") == ["@ada", "@grace"]
        assert module.block_owners(data, "core") == ["@ada"]

    @pytest.mark.sanity
    def test_policies(self, community: Path) -> None:
        """Response, security and conduct answers land in their files."""
        assert "within **3 days**" in (community / "CONTRIBUTING.md").read_text(
            encoding="utf-8"
        )
        security = (community / "SECURITY.md").read_text(encoding="utf-8")
        assert "within 5 days" in security
        assert "60 days after the report" in security
        assert "**security@example.com**" in security
        assert "**conduct@example.com**" in (
            community / "CODE_OF_CONDUCT.md"
        ).read_text(encoding="utf-8")
        assert "council of maintainers" in (community / "GOVERNANCE.md").read_text(
            encoding="utf-8"
        )

    @pytest.mark.sanity
    def test_funding_and_citation(self, community: Path) -> None:
        """FUNDING.yml names the account; CITATION.cff has the preferred citation."""
        assert yaml.safe_load(
            (community / ".github/FUNDING.yml").read_text(encoding="utf-8")
        ) == {"github": ["ada"]}
        cff = yaml.safe_load((community / "CITATION.cff").read_text(encoding="utf-8"))
        assert cff["preferred-citation"] == {
            "type": "article",
            "title": "A Paper",
            "doi": "10.1234/x",
        }
