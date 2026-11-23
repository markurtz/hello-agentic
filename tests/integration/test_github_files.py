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

import os
import re
import shutil
import subprocess
import sys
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
                        "nightly.yml",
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
        assert any("SECURITY.md" in step.get("run", "") for step in job["steps"])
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
    """The changelog agent runs on the release PR only (D28)."""

    @pytest.mark.sanity
    def test_trigger_and_outputs(self, rendered: Path) -> None:
        """The release PR or a maintainer's label; it changes CHANGELOG.md only."""
        source = rendered / ".github/workflows/agent-changelog.md"
        if not source.is_file():
            pytest.skip("CI agent workflows are off")
        _, front, prompt = source.read_text(encoding="utf-8").split("---", 2)
        data = yaml.safe_load(front)
        trigger = data[True]
        assert set(trigger["pull_request"]["types"]) == {
            "opened",
            "synchronize",
            "labeled",
        }
        # The release bot opens the PR; the head-repo check keeps forks out.
        assert trigger["roles"] == "all"
        assert "head.repo.full_name == github.repository" in data["if"]
        assert "release/next" in data["if"]
        assert "agent:changelog" in data["if"]
        outputs = data["safe-outputs"]
        push = outputs["push-to-pull-request-branch"]
        assert push["required-title-prefix"] == "release: "
        assert push["allowed-files"] == ["CHANGELOG.md"]
        assert set(outputs) == {
            "push-to-pull-request-branch",
            "add-comment",
            "threat-detection",
        }
        assert outputs["threat-detection"] is True
        assert push["max"] == 1
        assert data["permissions"]["contents"] == "read"
        assert "Deprecated" in prompt
        assert "Migrations" in prompt


def _jobs(rendered: Path) -> list[tuple[str, str, dict[str, Any]]]:
    """Every job of every classic workflow, as (file, job id, job)."""
    return [
        (name, job_id, job)
        for name, workflow in _workflows(rendered).items()
        for job_id, job in workflow["jobs"].items()
    ]


def _steps(rendered: Path) -> list[tuple[str, dict[str, Any]]]:
    """Every step of every classic workflow and local action, with where it is."""
    found = [
        (f"{name}:{job_id}", step)
        for name, job_id, job in _jobs(rendered)
        for step in job.get("steps", [])
    ]
    for path in (rendered / ".github/actions").glob("*/action.yml"):
        found += [
            (path.parent.name, step) for step in _load(path)["runs"].get("steps", [])
        ]
    return found


USES = re.compile(
    r"^\s*(?:- )?uses: (?P<ref>[^\s#]+)(?: # (?P<comment>\S+))?", re.MULTILINE
)
BLOCK_MODE = frozenset(
    {"release.yml", "release-pr.yml", "release-manual.yml", "renovate.yml"}
)


class TestWorkflowPolicy:
    """The workflows decisions (W1-W47) hold in every render (D26)."""

    @pytest.mark.smoke
    def test_permissions_and_triggers(self, rendered: Path) -> None:
        """Empty top-level permissions, no pull_request_target, no path filter."""
        for name, workflow in _workflows(rendered).items():
            assert workflow.get("permissions") == {}, name
            assert "pull_request_target" not in workflow["on"], name
        pr = _workflows(rendered)["pr.yml"]["on"]
        assert "paths" not in (pr.get("pull_request") or {})
        assert not (rendered / ".github/dependabot.yml").exists()

    @pytest.mark.smoke
    def test_ci_ok_is_the_one_gate(self, rendered: Path) -> None:
        """ci-ok needs every PR job, title included, and is the only required check."""
        jobs = _workflows(rendered)["pr.yml"]["jobs"]
        gate = jobs["ci-ok"]
        assert gate["name"] == "ci-ok"
        assert gate["runs-on"] == "ubuntu-slim"
        assert gate["timeout-minutes"] == 5
        assert set(gate["needs"]) == set(jobs) - {"ci-ok"}
        assert "title" in gate["needs"]
        assert any("alls-green" in step.get("uses", "") for step in gate["steps"])
        for ruleset in _settings(rendered).get("rulesets", {}).values():
            if "required_status_checks" in ruleset:
                assert ruleset["required_status_checks"] == ["ci-ok"]
                assert ruleset.get("strict") is False

    @pytest.mark.sanity
    def test_every_job_is_bounded_and_named(self, rendered: Path) -> None:
        """Each job has a timeout, and its name reads `<stage> | <block>` (W33)."""
        fixed = {"ci", "ci-ok", "ci-failure", "changes", "renovate"}
        for name, job_id, job in _jobs(rendered):
            if "uses" in job:
                continue
            assert "timeout-minutes" in job, f"{name}:{job_id}"
            assert job["name"] in fixed or " | " in job["name"], (
                f"{name}:{job_id}: {job['name']}"
            )

    @pytest.mark.sanity
    def test_harden_runner_first(self, rendered: Path) -> None:
        """harden-runner is each job's first step: block mode in release jobs (W13)."""
        for name, job_id, job in _jobs(rendered):
            if "uses" in job:
                continue
            first = job["steps"][0]
            assert "step-security/harden-runner@" in first["uses"], f"{name}:{job_id}"
            mode = first["with"]["egress-policy"]
            if name in BLOCK_MODE and job_id != "ci-failure":
                assert mode == "block", f"{name}:{job_id}"
                assert "github.com:443" in first["with"]["allowed-endpoints"]

    @pytest.mark.sanity
    def test_actions_are_pinned_and_allowed(self, rendered: Path) -> None:
        """Remote actions are SHA-pinned with a version comment and allow-listed."""
        patterns = _settings(rendered)["actions"]["selected"]["patterns_allowed"]
        owners = {pattern.split("/")[0] for pattern in patterns}
        files = [
            *(rendered / ".github/workflows").glob("*.yml"),
            *(rendered / ".github/actions").glob("*/action.yml"),
        ]
        for path in files:
            if path.name.endswith(".lock.yml"):
                continue
            for match in USES.finditer(path.read_text(encoding="utf-8")):
                ref = match["ref"]
                if ref.startswith(("./", "docker://")):
                    continue
                action, _, sha = ref.partition("@")
                assert re.fullmatch(r"[0-9a-f]{40}", sha), f"{path.name}: {ref}"
                assert (match["comment"] or "").startswith("v"), f"{path.name}: {ref}"
                owner = action.split("/")[0]
                assert owner in {"actions", "github"} or owner in owners, (
                    f"{path.name}: {ref}"
                )

    @pytest.mark.sanity
    def test_release_jobs_never_touch_the_cache(self, rendered: Path) -> None:
        """Release and Renovate jobs set cache-mode none and setup cache none (W10)."""
        for name, job_id, job in _jobs(rendered):
            if name not in BLOCK_MODE or job_id == "ci-failure":
                continue
            assert job.get("cache-mode") == "none", f"{name}:{job_id}"
            for step in job.get("steps", []):
                if step.get("uses") == "./.github/actions/setup":
                    assert step["with"]["cache"] == "none", f"{name}:{job_id}"

    @pytest.mark.sanity
    def test_runner_labels(self, rendered: Path) -> None:
        """Release and Renovate jobs pin runner images; the rest float."""
        pinned = {"ubuntu-26.04", "ubuntu-26.04-arm", "macos-26", "windows-2025"}
        floating = {
            "ubuntu-latest",
            "ubuntu-slim",
            "ubuntu-26.04-arm",
            "macos-latest",
            "windows-latest",
        }
        for name, job_id, job in _jobs(rendered):
            runs_on = str(job.get("runs-on", ""))
            if "uses" in job or "matrix" in runs_on or job_id == "ci-failure":
                continue
            if name.startswith("release") or name == "renovate.yml":
                assert runs_on in pinned, f"{name}:{job_id}: {runs_on}"
            elif name != "ci.yml":
                assert runs_on in floating, f"{name}:{job_id}: {runs_on}"

    @pytest.mark.smoke
    def test_settings(self, rendered: Path) -> None:
        """Selected actions, execution protections and alerts only (W11, W12)."""
        settings = _settings(rendered)
        actions = settings["actions"]
        assert actions["allowed_actions"] == "selected"
        assert actions["selected"]["github_owned_allowed"] is True
        execution = actions["execution"]
        assert execution["mode"] == "evaluate"
        assert execution["workflow_dispatch"] == "admins"
        assert "pull_request_target" in execution["denied_events"]
        assert not set(execution["denied_events"]) & set(execution["allowed_events"])
        security = settings.get("security", {})
        assert security.get("automated_security_fixes") is False

    @pytest.mark.sanity
    def test_renovate(self, rendered: Path, tmp_path: Path) -> None:
        """Renovate runs in-repo with the bots app; Actions updates never auto-merge."""
        workflow = _workflows(rendered)["renovate.yml"]
        assert set(workflow["on"]) == {"schedule", "workflow_dispatch", "issues"}
        job = workflow["jobs"]["renovate"]
        assert job["environment"] == "bots"
        assert job["permissions"] == {}
        assert job["timeout-minutes"] == 30
        assert workflow["concurrency"]["cancel-in-progress"] is False
        # repo:gen writes renovate.json5; skip-task renders run it on a copy.
        copy = tmp_path / "repo"
        shutil.copytree(rendered, copy, symlinks=True)
        env = {key: value for key, value in os.environ.items() if key != "VIRTUAL_ENV"}
        subprocess.run(
            [sys.executable, ".mise/tasks/repo/gen"],
            cwd=copy,
            env=env | {"PYTHONDONTWRITEBYTECODE": "1"},
            capture_output=True,
            check=True,
        )
        config = (copy / ".github/renovate.json5").read_text(encoding="utf-8")
        data = yaml.safe_load(config[config.index("{") :])
        assert {"mise", "copier", "github-actions"} <= set(data["enabledManagers"])
        rules = data["packageRules"]
        assert {
            "matchManagers": ["github-actions"],
            "automerge": False,
        }.items() <= next(
            rule
            for rule in rules
            if rule.get("matchManagers") == ["github-actions"] and "automerge" in rule
        ).items()
        assert data["minimumReleaseAge"] == "7 days"
        assert data["osvVulnerabilityAlerts"] is True

    @pytest.mark.sanity
    def test_agent_jobs(self, rendered: Path) -> None:
        """gh-aw jobs run strict, with explicit network and approved content (W16)."""
        sources = sorted((rendered / ".github/workflows").glob("agent-*.md"))
        if not sources:
            pytest.skip("CI agent workflows are off")
        for source in sources:
            front = yaml.safe_load(
                source.read_text(encoding="utf-8").split("---", 2)[1]
            )
            assert front["strict"] is True, source.name
            assert front["network"]["allowed"], source.name
            # Triage only reads and labels new issues, so it sees every author.
            integrity = "none" if source.name == "agent-triage.md" else "approved"
            assert front["tools"]["github"]["min-integrity"] == integrity, source.name
            assert "lockdown" not in front["tools"]["github"], source.name
            assert front["max-turns"] == 25, source.name
            assert front["timeout-minutes"] == 15, source.name
            assert front["max-ai-credits"] == 200, source.name
            assert front["max-daily-ai-credits"] == 500, source.name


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
