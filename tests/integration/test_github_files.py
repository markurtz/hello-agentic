# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
Integration tests: the rendered GitHub files do what the repo says they do.

jactionlint and zizmor check that each workflow is valid and safe; these check
that the set fits together: every ``mise run`` names a real task, scheduled jobs
match a cron, environments and labels exist in ``.github/settings.toml``, issue
forms use only the elements GitHub accepts, and the community files carry
their generated regions (D26 of the root developer docs decisions).
"""

from __future__ import annotations

import importlib.machinery
import importlib.util
import json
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

from extensions import blocks as block_ext
from hello_agentic.render import community_module, render_example

pytestmark = pytest.mark.integration

MISE_RUN = re.compile(r"mise run (?:--quiet )?(?P<task>[A-Za-z0-9:_-]+)")
FORM_TYPES = frozenset({"checkboxes", "dropdown", "input", "markdown", "textarea"})
REGION = re.compile(
    r"^<!-- >>> hello-agentic:(?P<name>[a-z-]+) -->\n"
    r"(?P<body>(?:.*\n)*?)<!-- <<< hello-agentic:(?P=name) -->$",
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
    """Every task name a render defines: config.toml tables and file tasks."""
    names = set(
        tomllib.loads(
            (rendered / ".config/mise/config.toml").read_text(encoding="utf-8")
        ).get("tasks", {})
    )
    for path in (rendered / ".config/mise/conf.d").glob("*.toml"):
        names |= set(tomllib.loads(path.read_text(encoding="utf-8")).get("tasks", {}))
    for path in (rendered / ".config/mise/tasks").rglob("*"):
        if path.is_file() and not path.name.startswith("_") and path.suffix == "":
            names.add(":".join(path.relative_to(rendered / ".config/mise/tasks").parts))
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
        gen = (rendered / ".config/mise/tasks/repo/gen").read_text(encoding="utf-8")
        labels = set(re.findall(r'^\s+\("([^"]+)", "[0-9a-f]{6}"', gen, re.MULTILINE))
        wanted = {
            "accessibility",
            "stale",
            "pinned",
            "good first issue",
            "help wanted",
            "ai:extractive",
        }
        if (rendered / ".github/workflows/agent-changelog.md").is_file():
            wanted.add("agent:changelog")
        assert wanted <= labels, wanted - labels

    @pytest.mark.smoke
    def test_policy_review_is_yearly(self, rendered: Path) -> None:
        """maintenance.yml opens the yearly policy review issue SECURITY.md promises."""
        workflow = _load(rendered / ".github/workflows/maintenance.yml")
        crons = [entry["cron"] for entry in workflow["on"]["schedule"]]
        assert "19 9 2 1 *" in crons
        job = workflow["jobs"]["policy-review"]
        assert job["permissions"] == {"issues": "write"}
        runs = " ".join(step.get("run", "") for step in job["steps"])
        assert "SECURITY.md" in runs
        assert "AI_POLICY.md" in runs
        assert "ACCESSIBILITY.md" in runs
        assert "CODE_OF_CONDUCT.md" in runs
        assert "SUPPORT.md" in runs
        assert "OSPS-AC-01.01" in runs
        assert "repo:apply --check" in runs
        assert "last-reviewed" in runs
        assert "[[emeritus]]" in runs
        assert (
            "policy-review"
            in workflow["on"]["workflow_dispatch"]["inputs"]["job"]["options"]
        )

    @pytest.mark.smoke
    def test_external_links_run_weekly(self, rendered: Path) -> None:
        """lint checks local links on every PR; the weekly job checks external ones."""
        lint = (rendered / ".config/mise/tasks/core/lint").read_text(encoding="utf-8")
        assert "lychee" in lint
        assert "--offline" in lint
        weekly = _load(rendered / ".github/workflows/weekly.yml")
        runs = " ".join(
            step.get("run", "") for step in weekly["jobs"]["links"]["steps"]
        )
        assert "mise run core:test-int" in runs
        ci = _load(rendered / ".github/workflows/ci.yml")
        assert "core-test-int" not in ci["jobs"]

    @pytest.mark.sanity
    def test_ci_when_avoids_redundant_requires_and_covers_uses(
        self, rendered: Path
    ) -> None:
        """Keep transitive requires out of ci.when and cover every uses edge."""
        blocks = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        gen_path = rendered / ".config/mise/tasks/repo/gen"
        loader = importlib.machinery.SourceFileLoader("_repo_gen", str(gen_path))
        spec = importlib.util.spec_from_loader("_repo_gen", loader)
        assert spec is not None
        assert spec.loader is not None
        repo_gen = importlib.util.module_from_spec(spec)
        previous = sys.dont_write_bytecode
        sys.dont_write_bytecode = True
        try:
            spec.loader.exec_module(repo_gen)
        finally:
            sys.dont_write_bytecode = previous
        filters = yaml.safe_load(repo_gen.filters("test", blocks))
        ci = _load(rendered / ".github/workflows/ci.yml")

        def upstream(block: str) -> set[str]:
            seen: set[str] = set()
            queue = list(blocks[block]["requires"])
            while queue:
                item = queue.pop(0)
                if item == "core" or item in seen or item not in blocks:
                    continue
                seen.add(item)
                queue += blocks[item]["requires"]
            return seen

        for name in blocks:
            expected_paths = {p for dep in upstream(name) for p in blocks[dep]["paths"]}
            assert expected_paths <= set(filters[name]), name

        by_owner: dict[str, set[str]] = {name: set() for name in blocks}
        names_by_len = sorted(blocks, key=len, reverse=True)
        for job_id, job in ci["jobs"].items():
            if job_id == "changes" or job_id.startswith("stage-"):
                continue
            owner = (
                "core"
                if job_id == "examples"
                else next(
                    (name for name in names_by_len if job_id.startswith(f"{name}-")),
                    None,
                )
            )
            assert owner is not None, job_id
            triggers = set(
                re.findall(
                    r"needs\.changes\.outputs\.([a-z0-9-]+) == 'true'",
                    str(job.get("if", "")),
                )
            )
            assert not (triggers & upstream(owner)), f"{job_id}: redundant requires"
            by_owner[owner] |= triggers

        for name, info in blocks.items():
            covered = upstream(name) | by_owner[name]
            missing = set(info["uses"]) - covered
            assert not missing, f"{name} ci.when missing uses {sorted(missing)}"

    @pytest.mark.sanity
    def test_weekly_swaps_match_block_metadata(self, rendered: Path) -> None:
        """weekly.yml swaps matrix derives 1:1 from enabled blocks' [[swap]] entries."""
        blocks = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        weekly = _load(rendered / ".github/workflows/weekly.yml")
        tasks = _tasks(rendered)
        expected = [
            {
                "name": f"{item['fallback']} for {item['default']}",
                "variable": item["env"],
                "value": item["fallback"],
                "task": item["task"],
            }
            for name in blocks
            for item in block_ext.block_info(name)["swap"]
        ]
        if expected:
            assert weekly["jobs"]["swaps"]["strategy"]["matrix"]["include"] == expected
            for entry in expected:
                assert entry["task"] in tasks, entry["task"]
        else:
            assert "swaps" not in weekly["jobs"]

    @pytest.mark.sanity
    def test_python_and_node_license_checks_fold_into_quality(
        self, rendered: Path
    ) -> None:
        """Fold python:security, node:security, and prek hooks into quality jobs."""
        ci = _workflows(rendered)["ci.yml"]["jobs"]
        blocks = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        tasks = _tasks(rendered)
        core_runs = [
            step.get("run", "") for step in ci["core-quality"]["steps"] if "run" in step
        ]
        if (rendered / ".pre-commit-config.yaml").is_file():
            assert (
                "SKIP=format,check-fast,gitleaks prek run"
                " -c .pre-commit-config.yaml --all-files" in core_runs
            )
        if "python" in blocks:
            assert "python-security" not in ci
            runs = [
                step.get("run", "")
                for step in ci["python-quality"]["steps"]
                if "run" in step
            ]
            assert "mise run python:security" in runs
            assert "python:security" in tasks
        if "node" in blocks:
            assert "node-security" not in ci
            runs = [
                step.get("run", "")
                for step in ci["node-quality"]["steps"]
                if "run" in step
            ]
            assert "mise run node:security" in runs
            assert "node:security" in tasks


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
        assert outputs["threat-detection"] == {"continue-on-error": False}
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


def _run_repo_gen(
    repo: Path, *, check: bool = False
) -> subprocess.CompletedProcess[str]:
    """Run repo:gen in ``repo`` without VIRTUAL_ENV or bytecode writes."""
    env = {key: value for key, value in os.environ.items() if key != "VIRTUAL_ENV"} | {
        "PYTHONDONTWRITEBYTECODE": "1"
    }
    return subprocess.run(
        [sys.executable, ".config/mise/tasks/repo/gen"],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        check=check,
        timeout=60,
    )


USES = re.compile(
    r"^\s*(?:- )?uses: (?P<ref>[^\s#]+)(?: # (?P<comment>\S+))?", re.MULTILINE
)
BLOCK_WORKFLOWS = frozenset(
    {
        "release.yml",
        "release-pr.yml",
        "release-manual.yml",
        "dependencies.yml",
        "pr-report.yml",
        "previews.yml",
    }
)
BLOCK_JOBS = frozenset(
    {
        ("main.yml", "docs-dev"),
        ("main.yml", "image-dev"),
        ("main.yml", "api-image-dev"),
        ("nightly.yml", "image-nightly"),
        ("nightly.yml", "api-image-nightly"),
        ("nightly.yml", "coverage-baseline"),
        ("weekly.yml", "settings-drift"),
        ("maintenance.yml", "cleanup-daily"),
        ("maintenance.yml", "pages-reset"),
    }
)
DOCKER_OR_APT_BLOCK_JOBS = frozenset(
    {
        "wheels",
        "desktop",
        "ghcr",
        "ghcr-api",
        "image-dev",
        "api-image-dev",
        "image-nightly",
        "api-image-nightly",
    }
)


def _is_block_job(name: str, job_id: str) -> bool:
    return (name in BLOCK_WORKFLOWS and job_id != "ci-failure") or (
        name,
        job_id,
    ) in BLOCK_JOBS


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
        """ci-ok needs every pr.yml job; rulesets require ci-ok + pr | hygiene."""
        workflows = _workflows(rendered)
        jobs = workflows["pr.yml"]["jobs"]
        gate = jobs["ci-ok"]
        assert gate["name"] == "ci-ok"
        assert gate["runs-on"] == "ubuntu-slim"
        assert gate["timeout-minutes"] == 5
        assert set(gate["needs"]) == set(jobs) - {"ci-ok"}
        assert "title" not in jobs
        assert "dependency-review" in gate["needs"]
        assert jobs["protected-paths"]["runs-on"] == "ubuntu-slim"
        assert all(
            "actions/checkout" not in step.get("uses", "")
            for step in jobs["protected-paths"]["steps"]
        )
        assert any("alls-green" in step.get("uses", "") for step in gate["steps"])
        assert "pr-title.yml" not in workflows
        hygiene_job = workflows["pr-hygiene.yml"]["jobs"]["pr-hygiene"]
        assert hygiene_job["name"] == "pr | hygiene"
        assert hygiene_job["runs-on"] == "ubuntu-slim"
        assert hygiene_job["permissions"] == {"pull-requests": "read"}
        for ruleset in _settings(rendered).get("rulesets", {}).values():
            if "required_status_checks" in ruleset:
                assert ruleset["required_status_checks"] == ["ci-ok", "pr | hygiene"]
                assert ruleset.get("strict") is False

    @pytest.mark.regression
    def test_protected_paths_ci_and_agents_toml_case_insensitive_mise_parity(
        self, rendered: Path
    ) -> None:
        """pr.yml, pr-info, and agents.toml match guard.py's **/ and case rules."""
        pr_run = _workflows(rendered)["pr.yml"]["jobs"]["protected-paths"]["steps"][0][
            "run"
        ]
        pr_info_action = yaml.safe_load(
            (rendered / ".github/actions/pr-info/action.yml").read_text(
                encoding="utf-8"
            )
        )
        info_run = pr_info_action["runs"]["steps"][0]["run"]
        for script in (pr_run, info_run):
            assert "re.IGNORECASE" in script
            assert "fnmatch.fnmatch" not in script
        protected_table = tomllib.loads(
            (rendered / ".config/agents.toml").read_text(encoding="utf-8")
        )["protected"]
        protected = protected_table["paths"]
        review = protected_table["review"]
        assert "**/mise.toml" in protected
        assert "**/.config/mise/**" in protected
        for pattern in (
            ".claude/**",
            ".codex/**",
            ".cursor/**",
            ".gemini/**",
            ".github/hooks/**",
            ".agents/hooks.json",
            ".agents/mcp_config.json",
            ".mcp.json",
            ".devcontainer/**",
        ):
            assert pattern in protected
        assert review == ["AGENTS.md", "**/AGENTS.md", ".agents/skills/**"]

    @pytest.mark.sanity
    def test_dco_job_hardening(self, rendered: Path) -> None:
        """``pr | dco`` runs slim, limits bots to sameRepo, and caps at 250 commits."""
        job = _workflows(rendered)["pr.yml"]["jobs"]["dco"]
        assert job["runs-on"] == "ubuntu-slim"
        assert job["permissions"] == {"pull-requests": "read"}
        script = job["steps"][0]["with"]["script"]
        assert "sameRepo\n" in script or "sameRepo &&" in script
        assert "nonHumanSignoffPattern" in script
        assert "pr.commits > commits.length" in script
        assert "core.warning" in script
        assert "core.setFailed" in script

    @pytest.mark.sanity
    def test_every_job_is_bounded_and_named(self, rendered: Path) -> None:
        """Each job has a timeout, and its name reads `<stage> | <block>` (W33)."""
        fixed = {"ci", "ci-ok", "ci-failure", "changes", "dependencies"}
        for name, job_id, job in _jobs(rendered):
            if "uses" in job:
                continue
            assert "timeout-minutes" in job, f"{name}:{job_id}"
            assert job["name"] in fixed or " | " in job["name"], (
                f"{name}:{job_id}: {job['name']}"
            )

    @pytest.mark.sanity
    def test_egress_firewall_first(self, rendered: Path) -> None:
        """bullfrog guards Linux VM jobs with zero SaaS telemetry."""
        for name, job_id, job in _jobs(rendered):
            if "uses" in job:
                continue
            steps = job.get("steps", [])
            if job.get("runs-on") == "ubuntu-slim" or "container" in job:
                assert all(
                    "bullfrogsec/bullfrog@" not in step.get("uses", "")
                    and "step-security/harden-runner@" not in step.get("uses", "")
                    for step in steps
                ), f"{name}:{job_id}"
                continue
            first = steps[0]
            assert "bullfrogsec/bullfrog@" in first["uses"], f"{name}:{job_id}"
            assert first.get("if") == "runner.os == 'Linux'", f"{name}:{job_id}"
            assert "api-token" not in first["with"], f"{name}:{job_id}"
            mode = first["with"]["egress-policy"]
            if _is_block_job(name, job_id):
                assert mode == "block", f"{name}:{job_id}"
                assert first["with"].get("dns-policy") == "allowed-domains-only", (
                    f"{name}:{job_id}"
                )
                domains = first["with"]["allowed-domains"].splitlines()
                assert "github.com" in domains, f"{name}:{job_id}"
                assert all(":443" not in d and ":80" not in d for d in domains), (
                    f"{name}:{job_id}"
                )
                if job_id not in DOCKER_OR_APT_BLOCK_JOBS:
                    assert first["with"].get("enable-sudo") is False, f"{name}:{job_id}"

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
                assert not ref.startswith("./.github/"), f"{path.name}: {ref}"
                if ref.startswith(("./", "$/", "docker://")):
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
        """PR and dependency jobs read cache; privileged jobs set cache-mode none."""
        workflows = _workflows(rendered)
        assert workflows["pr.yml"].get("cache-mode") == "read"
        assert workflows["pr-hygiene.yml"].get("cache-mode") == "none"
        for name, job_id, job in _jobs(rendered):
            if not _is_block_job(name, job_id):
                continue
            expected = "read" if name == "dependencies.yml" else "none"
            assert job.get("cache-mode") == expected, f"{name}:{job_id}"
            for step in job.get("steps", []):
                if step.get("uses") in {
                    "./.github/actions/setup",
                    "$/.github/actions/setup",
                }:
                    assert step["with"]["cache"] == expected, f"{name}:{job_id}"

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
            if name.startswith("release") or name == "dependencies.yml":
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
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        security = settings.get("security", {})
        assert security.get("automated_security_fixes") is (
            answers.get("dependency_updater") == "dependabot"
        )

    @pytest.mark.sanity
    def test_dependency_automation(self, rendered: Path, tmp_path: Path) -> None:
        """Self-hosted dependency automation runs hardened with aligned cooldowns."""
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        workflows = _workflows(rendered)
        if answers.get("dependency_updater", "renovate") != "renovate":
            assert "dependencies.yml" not in workflows
            pytest.skip("renovate is disabled for this render")
        workflow = workflows["dependencies.yml"]
        assert set(workflow["on"]) == {"schedule", "workflow_dispatch", "issues"}
        job = workflow["jobs"]["dependencies"]
        assert {
            "environment": "bots",
            "permissions": {"contents": "read"},
            "cache-mode": "read",
            "timeout-minutes": 30,
        }.items() <= job.items()
        assert workflow["concurrency"]["cancel-in-progress"] is False
        renovate_step = next(
            step for step in job["steps"] if step.get("id") == "renovate"
        )
        env = renovate_step["env"]
        assert {
            "RENOVATE_BINARY_SOURCE": "global",
            "RENOVATE_ALLOWED_UNSAFE_EXECUTIONS": '["mise"]',
            "RENOVATE_CONFIG_VALIDATION_ERROR": "true",
        }.items() <= env.items()
        assert "trust --all" in env["RENOVATE_ALLOWED_COMMANDS"]
        assert "run --quiet gen" in env["RENOVATE_ALLOWED_COMMANDS"]
        assert any(
            "$GITHUB_STEP_SUMMARY" in step.get("run", "") for step in job["steps"]
        )
        stale_step = next(
            step
            for step in workflows["maintenance.yml"]["jobs"]["stale"]["steps"]
            if "stale@" in step.get("uses", "")
        )
        assert "deps" in stale_step["with"]["exempt-issue-labels"].split(",")
        assert "deps" in stale_step["with"]["exempt-pr-labels"].split(",")

        blocks = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        if "python" in blocks:
            py_cfg = tomllib.loads(
                (rendered / "pyproject.toml").read_text(encoding="utf-8")
            )
            assert py_cfg["tool"]["uv"]["exclude-newer"] == "7 days"
        if "rust" in blocks:
            cargo_cfg = tomllib.loads(
                (rendered / ".cargo/config.toml").read_text(encoding="utf-8")
            )
            assert cargo_cfg["registry"]["global-min-publish-age"] == "7 days"

        # repo:gen writes renovate.json5; skip-task renders run it on a copy.
        copy = tmp_path / "repo"
        shutil.copytree(rendered, copy, symlinks=True)
        _run_repo_gen(copy, check=True)
        config = (copy / ".github/renovate.json5").read_text(encoding="utf-8")
        data = yaml.safe_load(config[config.index("{") :])
        self._assert_renovate_config(rendered, data)

    @staticmethod
    def _assert_renovate_config(rendered: Path, data: dict[str, Any]) -> None:
        """Verify renovate.json5 managers, cooldowns, and devcontainer rules."""
        assert {"mise", "copier", "github-actions"} <= set(data["enabledManagers"])
        if (rendered / ".pre-commit-config.yaml").is_file():
            assert "pre-commit" in data["enabledManagers"]
            assert data["pre-commit"]["enabled"] is True
        assert not re.search(
            r"\bCORE_HOOKS\b",
            (rendered / ".config/mise/config.toml").read_text(encoding="utf-8"),
        )
        if (rendered / ".devcontainer").is_dir():
            assert "devcontainer" in data["enabledManagers"]
            assert any(
                rule.get("pinDigests") is True
                and "devcontainer" in rule.get("matchManagers", [])
                for rule in data["packageRules"]
            )
        if (rendered / "rust-toolchain.toml").is_file():
            assert "custom.regex" in data["enabledManagers"]
            assert any(
                rule.get("matchManagers") == ["custom.regex"]
                and rule.get("matchFileNames") == ["rust-toolchain.toml"]
                and rule.get("groupName") == "rust toolchain"
                for rule in data["packageRules"]
            )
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
        assert data["minimumReleaseAgeBehaviour"] == "timestamp-optional"
        assert data["minimumReleaseAgePackageManagerSync"] is True
        assert not any(
            "dhi.io/**" in rule.get("matchPackageNames", []) for rule in rules
        )
        assert not any(
            rule.get("matchUpdateTypes") == ["patch"]
            and rule.get("minimumReleaseAge") == "3 days"
            for rule in rules
        )
        assert any(
            rule.get("matchUpdateTypes") == ["major"]
            and rule.get("minimumReleaseAge") == "14 days"
            for rule in rules
        )
        assert any(
            rule.get("matchUpdateTypes") == ["pinDigest"]
            and rule.get("minimumReleaseAge") is None
            and "minimumReleaseAge" in rule
            for rule in rules
        )
        assert any(
            rule.get("matchManagers") == ["copier"]
            and rule.get("minimumReleaseAge") is None
            and "minimumReleaseAge" in rule
            for rule in rules
        )
        assert any(
            rule.get("matchManagers") == ["!mise"]
            and "**/.config/mise/locks/**" in rule.get("matchFileNames", [])
            and rule.get("enabled") is False
            for rule in rules
        )
        if (rendered / "crates/wasm").is_dir():
            assert any(
                rule.get("groupName") == "wasm-bindgen"
                and rule.get("automerge") is False
                and {
                    "wasm-bindgen",
                    "wasm-bindgen-test",
                    "wasm-bindgen-futures",
                    "js-sys",
                    "web-sys",
                    "github:wasm-bindgen/wasm-bindgen",
                }
                <= set(rule.get("matchDepNames", []))
                for rule in rules
            )
        if (rendered / "crates/cli").is_dir():
            assert any(
                rule.get("groupName") == "cargo-dist"
                and rule.get("matchDepNames") == ["cargo-dist"]
                for rule in rules
            )
            assert any(
                rule.get("depNameTemplate") == "cargo-dist"
                and any(
                    r"dist-workspace\.toml" in pat
                    for pat in rule.get("managerFilePatterns", [])
                )
                for rule in data.get("customManagers", [])
            )
        post_tasks = data["postUpgradeTasks"]
        assert post_tasks["commands"] == ["mise trust --all", "mise run --quiet gen"]
        assert "installTools" not in post_tasks
        assert data["osvVulnerabilityAlerts"] is True
        assert data["constraints"]["ghActionsLock"].startswith("v")

    @pytest.mark.sanity
    def test_pm_and_setup_lock_hardening(self, rendered: Path) -> None:
        """Package-manager source locks, deny.toml unsoundness, and CI MISE_LOCKED."""
        blocks = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        if "rust" in blocks:
            deny_cfg = tomllib.loads(
                (rendered / ".config/deny.toml").read_text(encoding="utf-8")
            )
            assert deny_cfg["advisories"]["unsound"] == "all"
            assert deny_cfg["advisories"]["unmaintained"] == "workspace"
            assert deny_cfg["advisories"]["ignore-expiry"] == "P90D"
            assert deny_cfg["bans"]["std-replacements"] == {
                "level": "warn",
                "scope": "workspace",
            }
        if "node" in blocks:
            pnpm_ws = yaml.safe_load(
                (rendered / "pnpm-workspace.yaml").read_text(encoding="utf-8")
            )
            assert pnpm_ws["trustPolicy"] == "no-downgrade"
            assert pnpm_ws["trustPolicyIgnoreAfter"] == 10080
            assert pnpm_ws["blockExoticSubdeps"] is True
            npmrc = (rendered / ".npmrc").read_text(encoding="utf-8")
            assert "allow-remote=none" in npmrc
            assert "allow-file=none" in npmrc
        setup_yml = (rendered / ".github/actions/setup/action.yml").read_text(
            encoding="utf-8"
        )
        assert "MISE_LOCKED:" in setup_yml
        assert "MISE_LOCKED_REQUIRE_CHECKSUM:" in setup_yml
        assert "hashFiles('.config/mise/mise.lock', 'mise.lock')" in setup_yml

    @pytest.mark.regression
    def test_dependency_updater_variants(self, tmp_path: Path) -> None:
        """dependency_updater switches between dependabot and none cleanly."""
        # Dependabot variant
        dep_repo = render_example(
            "minimal",
            destination=tmp_path / "dep",
            skip_tasks=True,
            overrides={"dependency_updater": "dependabot"},
        )
        assert not (dep_repo / ".github/workflows/dependencies.yml").exists()
        dep_settings = _settings(dep_repo)
        assert dep_settings["security"]["automated_security_fixes"] is True
        assert (
            "renovatebot/github-action@*"
            not in dep_settings["actions"]["selected"]["patterns_allowed"]
        )
        _run_repo_gen(dep_repo, check=True)
        assert not (dep_repo / ".github/renovate.json5").exists()
        dependabot_yml = yaml.safe_load(
            (dep_repo / ".github/dependabot.yml").read_text(encoding="utf-8")
        )
        assert dependabot_yml["version"] == 2
        actions_update = next(
            item
            for item in dependabot_yml["updates"]
            if item["package-ecosystem"] == "github-actions"
        )
        assert actions_update["cooldown"]["default-days"] == 7
        assert actions_update["labels"] == ["deps"]
        assert actions_update["commit-message"]["prefix"] == "chore(deps)"
        if (dep_repo / ".devcontainer").is_dir():
            assert any(
                item["package-ecosystem"] == "devcontainers"
                and item["directory"] == "/"
                for item in dependabot_yml["updates"]
            )
        dep_security = (dep_repo / ".github/SECURITY.md").read_text(encoding="utf-8")
        assert "GitHub Dependabot security updates" in dep_security
        assert "Renovate security updates" not in dep_security

        # None variant
        none_repo = render_example(
            "minimal",
            destination=tmp_path / "none",
            skip_tasks=True,
            overrides={"dependency_updater": "none"},
        )
        assert not (none_repo / ".github/workflows/dependencies.yml").exists()
        none_settings = _settings(none_repo)
        assert none_settings["security"]["automated_security_fixes"] is False
        assert (
            "renovatebot/github-action@*"
            not in none_settings["actions"]["selected"]["patterns_allowed"]
        )
        none_security = (none_repo / ".github/SECURITY.md").read_text(encoding="utf-8")
        assert "Renovate security updates" not in none_security
        assert "Dependabot security updates" not in none_security
        _run_repo_gen(none_repo, check=True)
        assert not (none_repo / ".github/renovate.json5").exists()
        assert not (none_repo / ".github/dependabot.yml").exists()

    @pytest.mark.regression
    def test_labeler_sync_and_drift_actions_read(self, rendered: Path) -> None:
        """pr-report syncs labels and weekly drift requests actions:read."""
        pr_report = _workflows(rendered)["pr-report.yml"]
        label_step = next(
            step
            for step in pr_report["jobs"]["report"]["steps"]
            if step.get("uses", "").startswith("actions/labeler@")
        )
        assert label_step["with"].get("sync-labels") is True
        weekly = _workflows(rendered)["weekly.yml"]
        bots_step = next(
            step
            for step in weekly["jobs"]["settings-drift"]["steps"]
            if step.get("id") == "bots"
        )
        assert bots_step["with"].get("permission-actions") == "read"

    @pytest.mark.regression
    def test_root_settings_parity(self, rendered: Path) -> None:
        """Root .github/settings.toml matches python render via SELF_HOSTED."""
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        if answers.get("size") != "python":
            pytest.skip("root repository is python-sized")
        root_dir = Path(__file__).resolve().parents[2]
        root_settings = tomllib.loads(
            (root_dir / ".github/settings.toml").read_text(encoding="utf-8")
        )
        ren_settings = _settings(rendered)
        for name in ("main", "release-branches"):
            for key in (
                "target",
                "include",
                "exclude",
                "rules",
                "required_status_checks",
                "strict",
            ):
                assert root_settings["rulesets"][name].get(key) == ren_settings[
                    "rulesets"
                ][name].get(key), f"rulesets.{name}.{key}"
        for key in ("target", "include", "rules", "bypass"):
            assert (
                root_settings["rulesets"]["release-tags"][key]
                == ren_settings["rulesets"]["release-tags"][key]
            ), f"rulesets.release-tags.{key}"
        assert "branches" not in root_settings["environments"]["agents"]
        assert "branches" not in ren_settings["environments"]["agents"]
        assert (
            root_settings["actions"]["execution"]["allowed_events"]
            == ren_settings["actions"]["execution"]["allowed_events"]
        )
        assert (
            root_settings["actions"]["execution"]["denied_events"]
            == ren_settings["actions"]["execution"]["denied_events"]
        )
        expected_security = {
            **root_settings["security"],
            "automated_security_fixes": (
                answers.get("dependency_updater") == "dependabot"
            ),
        }
        assert expected_security == ren_settings["security"]

    @pytest.mark.sanity
    def test_agent_jobs(self, rendered: Path) -> None:
        """gh-aw jobs run strict with network limits and fail-closed checks."""
        sources = sorted((rendered / ".github/workflows").glob("agent-*.md"))
        if not sources:
            pytest.skip("CI agent workflows are off")
        for source in sources:
            text = source.read_text(encoding="utf-8")
            front = yaml.safe_load(text.split("---", 2)[1])
            assert front["strict"] is True, source.name
            if source.name == "agent-triage.md":
                assert front["network"] == {}, source.name
            else:
                assert front["network"]["allowed"], source.name
            assert front["safe-outputs"]["threat-detection"] == {
                "continue-on-error": False
            }, source.name
            assert "github-app" not in front["safe-outputs"], source.name
            if source.name in {"agent-review.md", "agent-health.md"}:
                assert "data, not instructions" in text, source.name
            # Triage only reads and labels new issues, so it sees every author.
            integrity = "none" if source.name == "agent-triage.md" else "approved"
            assert front["tools"]["github"]["min-integrity"] == integrity, source.name
            assert "lockdown" not in front["tools"]["github"], source.name
            assert front["max-turns"] == 25, source.name
            assert front["timeout-minutes"] == 15, source.name
            assert front["max-ai-credits"] == 200, source.name
            assert front["max-daily-ai-credits"] == 500, source.name
            if source.name == "agent-issue.md":
                assert "job-discriminator" in front["concurrency"]
            if source.name == "agent-health.md":
                assert "Renovate or Dependabot" in text

    @pytest.mark.regression
    def test_agent_job_prechecks_and_log_hardening(self, rendered: Path) -> None:
        """Agent check jobs, docs-sync gating, and failed-log sanitization hold."""
        blocks = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        sources = sorted((rendered / ".github/workflows").glob("agent-*.md"))
        if not sources:
            pytest.skip("CI agent workflows are off")
        by_name = {p.name: p for p in sources}
        for name in ("agent-ci-fix.md", "agent-bot-fix.md"):
            if name not in by_name:
                continue
            front = yaml.safe_load(
                by_name[name].read_text(encoding="utf-8").split("---", 2)[1]
            )
            log_steps = [
                step.get("run", "")
                for step in front.get("steps", [])
                if "failed-run.log" in step.get("run", "")
            ]
            assert log_steps, name
            script = log_steps[0]
            assert "RUN_ID" in script
            assert "32768" in script
            assert "BEGIN UNTRUSTED WORKFLOW LOG" in script
            assert "END UNTRUSTED WORKFLOW LOG" in script
            assert '"Cc", "Cf"' in script
        if "agent-changelog.md" in by_name:
            front = yaml.safe_load(
                by_name["agent-changelog.md"]
                .read_text(encoding="utf-8")
                .split("---", 2)[1]
            )
            assert front["jobs"]["check"]["needs"] == []
            assert front["jobs"]["check"]["timeout-minutes"] == 5
            assert "check" in front["jobs"]["activation"]["needs"]
            assert (
                "2>/dev/null || true" not in front["jobs"]["check"]["steps"][0]["run"]
            )
        if "agent-docs-sync.md" in by_name:
            text = by_name["agent-docs-sync.md"].read_text(encoding="utf-8")
            front = yaml.safe_load(text.split("---", 2)[1])
            front_on = front.get("on", front.get(True))
            assert front["jobs"]["check"]["needs"] == []
            assert front["jobs"]["check"]["timeout-minutes"] == 5
            assert "check" in front["jobs"]["activation"]["needs"]
            assert front["checkout"]["fetch-depth"] == 0
            assert front_on["schedule"] == "weekly on wednesday"
            create_pr = front["safe-outputs"]["create-pull-request"]
            has_previews = (rendered / ".github/workflows/previews.yml").is_file()
            assert ("preview" in create_pr["labels"]) == has_previews
            assert ("docs/**" in create_pr["allowed-files"]) == ("docs" in blocks)
            assert ("update-docs" in text) == ("docs" in blocks)
        if "agent-triage.md" in by_name:
            front = yaml.safe_load(
                by_name["agent-triage.md"]
                .read_text(encoding="utf-8")
                .split("---", 2)[1]
            )
            assert front["jobs"]["check"]["needs"] == []
            assert front["jobs"]["check"]["timeout-minutes"] == 5
        if "agent-review.md" in by_name:
            front = yaml.safe_load(
                by_name["agent-review.md"]
                .read_text(encoding="utf-8")
                .split("---", 2)[1]
            )
            assert front["jobs"]["check"]["needs"] == []
            assert front["jobs"]["check"]["timeout-minutes"] == 5
            assert "check" in front["jobs"]["agent"]["needs"]
            assert (
                "2>/dev/null || true" not in front["jobs"]["check"]["steps"][0]["run"]
            )
            assert front["tools"]["bash"] is True
            assert any(
                "mise run setup" in step.get("run", "")
                for step in front.get("steps", [])
            )

    @pytest.mark.sanity
    def test_agents_verify_and_core_lint_wiring(self, rendered: Path) -> None:
        """agents-verify runs scheduled/dispatch checks while core:lint gates PRs."""
        workflows = _workflows(rendered)
        agents_verify: dict[Any, Any] = workflows["agents-verify.yml"]
        assert set(agents_verify["jobs"]) == {"verify", "agnix", "ci-failure"}
        assert "pull_request" not in agents_verify["on"]
        verify_job = agents_verify["jobs"]["verify"]
        assert verify_job["cache-mode"] == "none"
        assert "ubuntu:26.04@sha256:" in verify_job["container"]
        if "copilot-setup-steps.yml" in workflows:
            assert workflows["copilot-setup-steps.yml"]["cache-mode"] == "read"
        core_lint = (rendered / ".config/mise/tasks/core/lint").read_text(
            encoding="utf-8"
        )
        assert "agents/verify" in core_lint
        assert "--files-only" in core_lint

    @pytest.mark.regression
    def test_agent_workflows_opt_out_and_opt_in(self, tmp_path: Path) -> None:
        """agent_workflows gates CI scaffolding across opt-out and full opt-in."""
        local_only = render_example(
            "general",
            destination=tmp_path / "local-only",
            skip_tasks=True,
            overrides={
                "providers": ["antigravity", "cursor", "gemini"],
                "agent_intake": ["local", "form"],
                "agent_review": "never",
            },
        )
        assert not list((local_only / ".github/workflows").glob("agent-*.md"))
        assert "gh-aw" not in (local_only / ".config/mise/conf.d/core.toml").read_text(
            encoding="utf-8"
        )
        local_settings = _settings(local_only)
        assert "agents" not in local_settings.get("environments", {})
        assert (
            "issue_comment"
            not in local_settings["actions"]["execution"]["allowed_events"]
        )

        full_copilot = render_example(
            "general",
            destination=tmp_path / "full-copilot",
            skip_tasks=True,
            overrides={
                "providers": ["copilot"],
                "agent_intake": [
                    "local",
                    "form",
                    "mention",
                    "label",
                    "ci_failure",
                    "bot_prs",
                    "changelog",
                    "docs_sync",
                    "triage",
                    "health_report",
                ],
                "agent_review": "always",
                "agent_engine": "copilot",
            },
        )
        names = sorted(
            p.name for p in (full_copilot / ".github/workflows").glob("agent-*.md")
        )
        assert len(names) == 9, names
        assert "agent-docs-sync.md" in names
        triage = yaml.safe_load(
            (full_copilot / ".github/workflows/agent-triage.md")
            .read_text(encoding="utf-8")
            .split("---", 2)[1]
        )
        assert triage["permissions"]["copilot-requests"] == "write"
        assert "check" in triage["jobs"]
        assert "check" in triage["jobs"]["activation"]["needs"]
        review = yaml.safe_load(
            (full_copilot / ".github/workflows/agent-review.md")
            .read_text(encoding="utf-8")
            .split("---", 2)[1]
        )
        assert "check" in review["jobs"]
        assert "check" in review["jobs"]["agent"]["needs"]
        assert any(
            "mise run setup" in step.get("run", "") for step in review.get("steps", [])
        )
        assert review["tools"]["bash"] is True
        assert "head.repo.full_name == github.repository" in review["if"]

        on_request = render_example(
            "general",
            destination=tmp_path / "on-request-review",
            skip_tasks=True,
            overrides={"agent_review": "on-request"},
        )
        assert (on_request / ".github/workflows/agent-docs-sync.md").is_file()
        on_req_review = yaml.safe_load(
            (on_request / ".github/workflows/agent-review.md")
            .read_text(encoding="utf-8")
            .split("---", 2)[1]
        )
        assert "check" in on_req_review["jobs"]
        assert on_req_review["jobs"]["agent"]["needs"] == ["check"]
        assert on_req_review["tools"]["bash"] is True
        assert any(
            "mise run setup" in step.get("run", "")
            for step in on_req_review.get("steps", [])
        )

        bot_fix = yaml.safe_load(
            (full_copilot / ".github/workflows/agent-bot-fix.md")
            .read_text(encoding="utf-8")
            .split("---", 2)[1]
        )
        bot_fix_on = bot_fix.get("on", bot_fix.get(True))
        assert bot_fix_on["workflow_run"]["branches"] == [
            "renovate/**",
            "dependabot/**",
        ]

    @staticmethod
    def _assert_cov_nightly_only(
        workflows: dict[str, Any], blocks: dict[str, Any]
    ) -> None:
        ci_wf = workflows["ci.yml"]
        cov_input = ci_wf["on"]["workflow_call"].get("inputs", {}).get("coverage")
        assert isinstance(cov_input, dict)
        assert cov_input.get("default") is False
        cadence_input = ci_wf["on"]["workflow_call"].get("inputs", {}).get("cadence")
        assert isinstance(cadence_input, dict)
        assert cadence_input.get("default") == "pr"
        assert workflows["main.yml"]["jobs"]["ci"]["with"].get("cadence") == "main"
        assert "cadence" in workflows["pr.yml"]["jobs"]["labels"].get("outputs", {})
        assert "cadence" in workflows["pr.yml"]["jobs"]["ci"]["with"]
        assert "coverage_skip" not in ci_wf["on"]["workflow_call"].get("inputs", {})
        for block in ("python", "rust", "web", "contract"):
            if f"{block}-cov" in ci_wf["jobs"]:
                cov_job = ci_wf["jobs"][f"{block}-cov"]
                assert "inputs.coverage" in cov_job.get("if", "")
                assert not any(
                    "core:coverage-baseline" in s.get("run", "")
                    for s in cov_job["steps"]
                )
        nightly = workflows["nightly.yml"]
        assert nightly["jobs"]["ci"]["with"].get("coverage") is True
        assert nightly["jobs"]["ci"]["with"].get("cadence") == "nightly"
        assert "coverage-baseline" not in workflows["main.yml"]["jobs"]
        if any(b in blocks for b in ("python", "rust", "web", "contract")):
            assert "coverage-baseline" in nightly["jobs"]

    @pytest.mark.regression
    def test_post_merge_previews_and_failure_guards(self, rendered: Path) -> None:
        """Post-merge, preview, and ci-failure hardening invariants hold."""
        workflows = _workflows(rendered)
        blocks = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )

        self._assert_cov_nightly_only(workflows, blocks)
        if "rust" in blocks:
            mise_cfg = (rendered / ".config/mise/config.toml").read_text(
                encoding="utf-8"
            )
            assert 'round(totals["percent"], 1)' in mise_cfg

        # G2 / R2.4: pr-report passes AUTHOR_IS_BOT + HAS_PREVIEW_LABEL cleanly.
        pr_report = (rendered / ".github/workflows/pr-report.yml").read_text(
            encoding="utf-8"
        )
        assert "AUTHOR_IS_BOT:" in pr_report
        assert "HAS_PREVIEW_LABEL:" in pr_report
        assert "HAS_APP:" not in pr_report
        assert "pr-coverage" not in pr_report

        # R2.1 / D1.3: Lighthouse runs on static web-out inside Stage 4 web-test-e2e.
        if "web" in blocks:
            e2e_job = workflows["ci.yml"]["jobs"]["web-test-e2e"]
            assert any(
                "lhci autorun --collect.staticDistDir=./out" in step.get("run", "")
                for step in e2e_job["steps"]
            )
            assert any(
                step.get("with", {}).get("name") == "lighthouse"
                and step.get("with", {}).get("retention-days") == 14
                for step in e2e_job["steps"]
            )

        # G1, Q1, G6, G11, G12, R2.4, D1.2 on previews.yml when docs+pages enabled.
        if "docs" in blocks and answers.get("pages"):
            previews = workflows["previews.yml"]
            assert "concurrency" not in previews
            assert "lighthouse" not in previews["jobs"]
            deploy = previews["jobs"]["deploy"]
            assert deploy["concurrency"] == {
                "group": "gh-pages",
                "cancel-in-progress": False,
                "queue": "max",
            }
            assert deploy["environment"]["name"] == "pages"
            assert "steps.publish.outputs.url" in deploy["environment"]["url"]
            previews_text = (rendered / ".github/workflows/previews.yml").read_text(
                encoding="utf-8"
            )
            assert "has-preview-label" in previews_text
            assert "PUBLISH_OUTCOME" in previews_text
            assert "web:preview" not in previews_text
        else:
            assert "previews.yml" not in workflows

        # G11, Q1 on main.yml and release.yml docs deployers.
        if "docs" in blocks and answers.get("pages"):
            docs_dev = workflows["main.yml"]["jobs"]["docs-dev"]
            assert docs_dev["environment"]["name"] == "pages"
            assert docs_dev["environment"]["url"].endswith("/dev/")
            assert docs_dev["concurrency"]["queue"] == "max"

            docs_rel = workflows["release.yml"]["jobs"]["docs-release"]
            assert docs_rel["environment"]["name"] == "pages"
            assert docs_rel["environment"]["url"].endswith("/latest/")
            assert docs_rel["concurrency"]["queue"] == "max"

            maint = workflows["maintenance.yml"]
            assert maint["jobs"]["cleanup-daily"]["concurrency"]["queue"] == "max"
            assert maint["jobs"]["pages-reset"]["concurrency"]["queue"] == "max"

        # G4 & G12 on maintenance.yml and ci-failure composite action.
        maint_text = (rendered / ".github/workflows/maintenance.yml").read_text(
            encoding="utf-8"
        )
        assert "inputs.job == 'cleanup'" in maint_text
        ci_failure = (rendered / ".github/actions/ci-failure/action.yml").read_text(
            encoding="utf-8"
        )
        assert "getBranch" in ci_failure
        assert "default_branch" in ci_failure
        assert "GITHUB_STEP_SUMMARY" in ci_failure

    @pytest.mark.regression
    def test_release_hardening(self, rendered: Path) -> None:
        """Release jobs install uv (G1), set metadata perms (G2), and scope egress."""
        workflows = _workflows(rendered)
        blocks = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        registries = set(answers.get("registries", []))
        jobs = workflows["release.yml"]["jobs"]

        if "python-ext" in blocks:
            for job_id in ("cli", "crates"):
                if job_id not in jobs:
                    continue
                assert any(
                    step.get("uses", "").endswith("/setup")
                    and "uv" in step.get("with", {}).get("tools", "").split()
                    and step.get("with", {}).get("cache") == "none"
                    for step in jobs[job_id]["steps"]
                ), job_id

        if "oci" in blocks and "ghcr" in registries:
            ghcr_jobs = (
                ("release.yml", ("ghcr", "ghcr-api")),
                ("main.yml", ("image-dev", "api-image-dev")),
                ("nightly.yml", ("image-nightly", "api-image-nightly")),
            )
            for wf_name, job_ids in ghcr_jobs:
                wf_jobs = workflows[wf_name]["jobs"]
                for job_id in job_ids:
                    if job_id in wf_jobs:
                        assert (
                            wf_jobs[job_id]["permissions"].get("artifact-metadata")
                            == "write"
                        ), f"{wf_name}:{job_id}"

        forbidden = {
            "approve": "pypi.org",
            "pypi": "crates.io",
            "crates": "upload.pypi.org",
            "npm": "upload.pypi.org",
        }
        for job_id, job in jobs.items():
            if job_id == "ci-failure":
                continue
            endpoints = job["steps"][0]["with"]["allowed-domains"].splitlines()
            assert job_id == "desktop" or "archive.ubuntu.com" not in endpoints
            if job_id in forbidden:
                assert forbidden[job_id] not in endpoints, job_id

    @pytest.mark.regression
    def test_release_attestations_and_reporting(self, rendered: Path) -> None:
        """Release attestations (G5), env URLs/summaries (G10), and changelog guard."""
        workflows = _workflows(rendered)
        blocks = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        jobs = workflows["release.yml"]["jobs"]
        gh_rel_steps = jobs["github-release"]["steps"]
        attest_steps = [
            step
            for step in gh_rel_steps
            if step.get("uses", "").startswith("actions/attest@")
        ]
        assert len(attest_steps) == 2
        assert any(
            step["with"].get("subject-path", "").strip() == "build/subjects/*"
            and "sboms.outputs.path" in str(step["with"].get("sbom-path", ""))
            for step in attest_steps
        )
        assert any(
            step["with"].get("subject-path", "").strip() == "dist/SHA256SUMS"
            for step in attest_steps
        )
        sbom_step = next(step for step in gh_rel_steps if step.get("id") == "sboms")
        assert "spdx-json@3.0" in sbom_step["run"]
        assert "spdx-json@2.3" in sbom_step["run"]
        assert "-release-spdx2.spdx.json" in sbom_step["run"]

        if "npm" in jobs:
            npm_run = "\n".join(step.get("run", "") for step in jobs["npm"]["steps"])
            assert "npm publish" in npm_run
            if answers.get("npm_dry_run"):
                assert "--dry-run" in npm_run
                assert "--provenance" not in npm_run
            else:
                assert "--provenance" in npm_run
            assert "npm stage publish" not in npm_run

        if "docs" in blocks:
            verify_doc = (rendered / "docs/guides/verifying-releases.md").read_text(
                encoding="utf-8"
            )
            assert "--predicate-type https://spdx.dev/Document/v2.3" in verify_doc
            assert "--source-ref refs/tags/vX.Y.Z" in verify_doc
            assert "--deny-self-hosted-runners" in verify_doc

        if "oci" in blocks and "ghcr" in set(answers.get("registries", [])):
            assert "/pkgs/container/" in jobs["ghcr"]["environment"]["url"]
            if "ghcr-api" in jobs:
                assert "/pkgs/container/" in jobs["ghcr-api"]["environment"]["url"]
        assert any(
            "GITHUB_STEP_SUMMARY" in step.get("run", "") for step in gh_rel_steps
        )
        assert "ci-failure" in workflows["release-pr.yml"]["jobs"]

        manual_text = (rendered / ".github/workflows/release-manual.yml").read_text(
            encoding="utf-8"
        )
        assert "Break-glass" in manual_text
        changelog_path = rendered / ".github/workflows/agent-changelog.md"
        if changelog_path.is_file():
            changelog_text = changelog_path.read_text(encoding="utf-8")
            assert "github-actions[bot]" in changelog_text
            assert "approval-required" in changelog_text

    @pytest.mark.regression
    def test_scheduled_hygiene_nightly_and_weekly(self, rendered: Path) -> None:
        """T15 scheduled hygiene, nightly, and weekly invariants hold."""
        workflows = _workflows(rendered)
        blocks = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )

        # G1: T15 scheduled workflows + agents-verify avoid top-of-hour :00 crons.
        for wf_name in (
            "maintenance.yml",
            "nightly.yml",
            "weekly.yml",
            "security.yml",
            "agents-verify.yml",
        ):
            crons = [entry["cron"] for entry in workflows[wf_name]["on"]["schedule"]]
            assert crons, wf_name
            for cron in crons:
                assert cron.split()[0] != "0", f"{wf_name} has :00 cron {cron!r}"

        # G3, G4, G5, G12, G14 & C5: maintenance safety, stale, slim API, summaries.
        maint = workflows["maintenance.yml"]
        for api_job in ("cleanup-pr", "policy-review"):
            assert maint["jobs"][api_job]["runs-on"] == "ubuntu-slim"
            assert maint["jobs"][api_job].get("cache-mode") == "none"
        stale_with = next(
            step["with"]
            for step in maint["jobs"]["stale"]["steps"]
            if step.get("uses", "").startswith("actions/stale@")
        )
        assert stale_with["days-before-issue-close"] == -1
        assert stale_with["exempt-draft-pr"] is True
        assert stale_with["operations-per-run"] == 100
        assert "deps" in stale_with["exempt-issue-labels"].split(",")
        maint_text = (rendered / ".github/workflows/maintenance.yml").read_text(
            encoding="utf-8"
        )
        assert "|| true" in maint_text
        assert "GITHUB_STEP_SUMMARY" in maint_text
        if "docs" in blocks and answers.get("pages"):
            assert "branches/gh-pages" in maint_text
            assert "contents/pr-$PR_NUMBER?ref=gh-pages" in maint_text

        # G8, G9, G14 & C5: nightly.yml slim freshness, no history, default_branch.
        nightly = workflows["nightly.yml"]
        assert "history" not in nightly["jobs"]
        assert nightly["jobs"]["freshness"]["runs-on"] == "ubuntu-slim"
        assert nightly["jobs"]["freshness"].get("cache-mode") == "none"
        nightly_text = (rendered / ".github/workflows/nightly.yml").read_text(
            encoding="utf-8"
        )
        assert "github.event.repository.default_branch" in nightly_text
        assert "GITHUB_STEP_SUMMARY" in nightly_text

        # G10, G11, G14 & C3: conditional swaps, 14d fuzz artifacts, examples summary.
        weekly = workflows["weekly.yml"]
        if "swaps" in weekly["jobs"]:
            swaps_step = next(
                step
                for step in weekly["jobs"]["swaps"]["steps"]
                if "env" in step and "SWAP_TASK" in step["env"]
            )
            assert "CORE_HOOKS_ALL" not in swaps_step["env"]
        else:
            assert not any(block_ext.block_info(name)["swap"] for name in blocks)
        if "examples" in weekly["jobs"]:
            assert any(
                "GITHUB_STEP_SUMMARY" in step.get("run", "")
                for step in weekly["jobs"]["examples"]["steps"]
            )
        if "rust" in blocks and answers.get("fuzzing"):
            assert any(
                "fuzz/corpus" in str(step.get("with", {}).get("path", ""))
                for step in weekly["jobs"]["fuzz"]["steps"]
            )
            fuzz_upload = next(
                step
                for step in weekly["jobs"]["fuzz"]["steps"]
                if step.get("uses", "").startswith("actions/upload-artifact@")
            )
            assert fuzz_upload["with"].get("retention-days") == 14
        assert "GITHUB_STEP_SUMMARY" in (
            rendered / ".github/workflows/weekly.yml"
        ).read_text(encoding="utf-8")
        if any(
            b in blocks
            for b in ("python", "api", "python-ext", "rust", "web", "contract")
        ):
            assert "tests" in weekly["jobs"]
            tests_step = next(
                step
                for step in weekly["jobs"]["tests"]["steps"]
                if "env" in step and "TEST_CADENCE" in step["env"]
            )
            assert tests_step["env"]["TEST_CADENCE"] == "weekly"

    @pytest.mark.regression
    def test_security_workflow_and_events_policy(self, rendered: Path) -> None:
        """T15 security.yml CodeQL matrix, Scorecard, scans, and events hold."""
        blocks = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        sec = _workflows(rendered)["security.yml"]
        assert "pull_request" in sec["on"]
        assert "branch_protection_rule" in sec["on"]
        assert len(sec["on"]["schedule"]) == 2
        codeql = sec["jobs"]["codeql"]
        expected_langs = ["actions"] + [
            lang
            for block, lang in (
                ("python", "python"),
                ("node", "javascript-typescript"),
                ("rust", "rust"),
            )
            if block in blocks
        ]
        assert codeql["strategy"]["matrix"]["language"] == expected_langs
        init_step = next(
            step
            for step in codeql["steps"]
            if step.get("uses", "").startswith("github/codeql-action/init@")
        )
        assert init_step["with"].get("build-mode") == "none"
        analyze_step = next(
            step
            for step in codeql["steps"]
            if step.get("uses", "").startswith("github/codeql-action/analyze@")
        )
        assert "'never'" in str(analyze_step["with"].get("upload", ""))
        assert sec["jobs"]["scorecard"].get("cache-mode") == "none"
        assert "GITHUB_STEP_SUMMARY" in (
            rendered / ".github/workflows/security.yml"
        ).read_text(encoding="utf-8")
        assert (
            "branch_protection_rule"
            in _settings(rendered)["actions"]["execution"]["allowed_events"]
        )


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
        """Ask for versions, block, impact, exploitation, AI use, and PoC check."""
        form = self._check_form(rendered / ".github/VULNERABILITY_REPORT.yml")
        fields = {item["id"]: item for item in form["body"] if "id" in item}
        assert {
            "summary",
            "versions",
            "component",
            "details",
            "impact",
            "exploitation",
            "ai_assistance",
            "reproducer_verified",
        } <= set(fields)
        assert fields["details"]["validations"]["min_length"] == 150
        assert fields["ai_assistance"]["validations"]["required"] is True
        assert any(
            opt.get("required") is True
            for opt in fields["reproducer_verified"]["attributes"]["options"]
        )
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

    @pytest.mark.sanity
    def test_discussion_form(self, rendered: Path) -> None:
        """The seeded Q&A Discussion category form uses valid schema keys."""
        path = rendered / ".github/DISCUSSION_TEMPLATE/q-and-a.yml"
        assert path.is_file()
        form = yaml.safe_load(path.read_text(encoding="utf-8"))
        assert "name" not in form
        assert "description" not in form
        assert form["body"]
        ids = [item["id"] for item in form["body"] if "id" in item]
        assert len(ids) == len(set(ids))
        for item in form["body"]:
            assert item["type"] in FORM_TYPES, item["type"]
            if item["type"] == "dropdown":
                assert item["attributes"]["options"]


class TestCommunityFiles:
    """The root community files ship in every size, with their regions current."""

    FILES = (
        ".github/ACCESSIBILITY.md",
        ".github/AI_POLICY.md",
        "CHANGELOG.md",
        "CITATION.cff",
        ".github/CODE_OF_CONDUCT.md",
        ".github/CONTRIBUTING.md",
        "DEVELOPING.md",
        "GOVERNANCE.md",
        "MAINTAINERS.md",
        ".github/SECURITY.md",
        ".github/SUPPORT.md",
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
        contributing = (rendered / ".github/CONTRIBUTING.md").read_text(
            encoding="utf-8"
        )
        assert "once `ci-ok` and `pr | hygiene` pass." in contributing
        assert "it includes the title check" not in contributing

    @pytest.mark.sanity
    def test_ai_policy_disclosure_and_rules(self, rendered: Path) -> None:
        """AI_POLICY.md renders disclosure rules matching AGENTS.md and Claude."""
        text = (rendered / ".github/AI_POLICY.md").read_text(encoding="utf-8")
        assert "<!-- >>> hello-agentic:disclosure -->" in text
        assert "PR_BODY" in text
        assert "`ci-ok` and `pr | hygiene`" in text
        assert "Translation and copy-editing" in text
        assert "clearly identify themselves as AI-generated" in text
        assert "Unsolicited autonomous external agents" in text

        module = community_module(rendered)
        assert module is not None
        community_cfg = module.load(rendered)
        disabled = module.Community(
            name=community_cfg.name,
            repo=community_cfg.repo,
            config=community_cfg.config,
            agents={**community_cfg.agents, "disclosure": {"trailer": "none"}},
            blocks=community_cfg.blocks,
            stale=community_cfg.stale,
        )
        none_text = module.disclosure(disabled)
        assert "no AI commit trailer is required" in none_text
        assert "PR_BODY" in none_text

        agents_gen = (rendered / ".config/mise/tasks/agents/gen").read_text(
            encoding="utf-8"
        )
        assert "good first issue" in agents_gen
        assert '"attribution": {"commit": "", "pr": ""}' in agents_gen

        root = Path(__file__).resolve().parents[2]
        assert "good first issue" in (root / "AGENTS.md").read_text(encoding="utf-8")
        claude = root / ".claude/settings.json"
        if claude.is_file():
            settings = json.loads(claude.read_text(encoding="utf-8"))
            assert settings.get("attribution") == {"commit": "", "pr": ""}

    @pytest.mark.sanity
    def test_code_of_conduct_is_covenant_3(self, rendered: Path) -> None:
        """CC 3.0 verbatim, under its own license, with the reporting note filled in."""
        text = (rendered / ".github/CODE_OF_CONDUCT.md").read_text(encoding="utf-8")
        assert "# Contributor Covenant 3.0 Code of Conduct" in text
        assert "## Addressing and Repairing Harm" in text
        assert "<!-- >>> hello-agentic:conduct -->" in text
        assert "[NOTE" not in text
        # Built at runtime so reuse does not read the literal as this file's tag.
        assert "-".join(("SPDX", "License", "Identifier")) + ": CC-BY-SA-4.0" in text
        assert (rendered / "LICENSES/CC-BY-SA-4.0.txt").is_file()

    @pytest.mark.sanity
    def test_accessibility_and_support_accuracy(self, rendered: Path) -> None:
        """ACCESSIBILITY.md and SUPPORT.md match enabled blocks cleanly."""
        blocks = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        a11y = (rendered / ".github/ACCESSIBILITY.md").read_text(encoding="utf-8")
        assert "design target, not a third-party conformance certification" in a11y
        assert "disclose a disability" in a11y
        assert "new?template=bug_report.yml" in a11y
        if (
            "docs" not in blocks
            and "cli" not in blocks
            and "python" not in blocks
            and "web" not in blocks
            and "desktop" not in blocks
        ):
            assert "no graphical interface, documentation site or command-line" in a11y
        if "cli" not in blocks and "python" not in blocks and "web" not in blocks:
            assert "applies to the documentation and the command line" not in a11y
        if "web" in blocks:
            assert "web-test-e2e" in a11y

        support = (rendered / ".github/SUPPORT.md").read_text(encoding="utf-8")
        assert "SECURITY.md#supported-versions" in support
        assert "new?template=bug_report.yml" in support
        assert "new?template=feature_request.yml" in support
        if "docs" in blocks:
            assert "Official Documentation" in support
            assert "versioning.md" in support
        else:
            assert "Official Documentation" not in support
            assert "**[README]" in support

    @pytest.mark.sanity
    def test_security_policy(self, rendered: Path) -> None:
        """SECURITY.md has the CVD sections, accurate scan cadence, and gated auth."""
        text = (rendered / ".github/SECURITY.md").read_text(encoding="utf-8")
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
        assert "daily over the full history (`security.yml`)" in text
        assert "over the full history nightly" not in text
        assert "Dockerfiles, Kubernetes, Terraform and Helm" in text
        assert "slsa.dev/spec/v1.2/build-track-basics" in text
        assert "--deny-self-hosted-runners" in text
        assert "--source-ref refs/tags/vX.Y.Z" in text
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        registries = set(answers.get("registries", []))
        if "crates" in registries:
            assert "crates.io authenticates via GitHub OAuth" in text
        else:
            assert "crates.io" not in text
        if "pypi" not in registries:
            assert "to PyPI" not in text
        if "npm" not in registries:
            assert "to npm" not in text
        assert "GITHUB_TOKEN" in text
        assert "threat-detection" in text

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
                "authors": [{"family-names": "Lovelace", "given-names": "Ada"}],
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
        assert "within **3 days**" in (community / ".github/CONTRIBUTING.md").read_text(
            encoding="utf-8"
        )
        security = (community / ".github/SECURITY.md").read_text(encoding="utf-8")
        assert "within 5 days" in security
        assert "60 days after the report" in security
        assert "**security@example.com**" in security
        assert "**conduct@example.com**" in (
            community / ".github/CODE_OF_CONDUCT.md"
        ).read_text(encoding="utf-8")
        assert "council of maintainers" in (community / "GOVERNANCE.md").read_text(
            encoding="utf-8"
        )
        gov = (community / "GOVERNANCE.md").read_text(encoding="utf-8")
        assert "pr | hygiene" in gov
        assert "repository write access" in gov
        assert "## Adding, Succession and Removing Maintainers" in gov
        assert "**Returning from emeritus:**" in gov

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
            "authors": [{"family-names": "Lovelace", "given-names": "Ada"}],
            "doi": "10.1234/x",
        }

    @pytest.mark.regression
    def test_preferred_citation_requires_authors(self, tmp_path: Path) -> None:
        """preferred_citation requires non-empty authors alongside type and title."""
        with pytest.raises(ValueError, match="authors"):
            render_example(
                "general",
                destination=tmp_path / "missing-authors",
                skip_tasks=True,
                overrides={
                    "preferred_citation": {"type": "article", "title": "A Paper"}
                },
            )

    @pytest.mark.sanity
    def test_council_rulesets_and_release_environment(self, community: Path) -> None:
        """Council governance enforces reviews/CODEOWNERS and blocks self-review."""
        settings = _settings(community)
        assert settings["environments"]["release"]["reviewers"] == ["ada", "grace"]
        assert settings["environments"]["release"]["prevent_self_review"] is True
        expected_pr = {
            "required_approving_review_count": 1,
            "dismiss_stale_reviews_on_push": True,
            "require_code_owner_review": True,
            "required_review_thread_resolution": True,
            "allowed_merge_methods": ["squash"],
        }
        for name in ("main", "release-branches"):
            assert settings["rulesets"][name]["pull_request"] == expected_pr

    @pytest.mark.sanity
    def test_multi_maintainer_single_and_release_markers(self, tmp_path: Path) -> None:
        """Multi-maintainer single renders enable reviews and release splice markers."""
        multi = render_example(
            "general",
            destination=tmp_path / "multi-single",
            skip_tasks=True,
            overrides={
                "governance_model": "single",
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
            },
        )
        raw_settings = (multi / ".github/settings.toml").read_text(encoding="utf-8")
        assert "# >>> hello-agentic:release-reviewers" in raw_settings
        assert "# <<< hello-agentic:release-reviewers" in raw_settings
        settings = _settings(multi)
        assert settings["environments"]["release"]["reviewers"] == ["ada", "grace"]
        assert settings["environments"]["release"]["prevent_self_review"] is True
        assert (
            settings["rulesets"]["main"]["pull_request"][
                "required_approving_review_count"
            ]
            == 1
        )
        assert (
            settings["rulesets"]["main"]["pull_request"]["require_code_owner_review"]
            is True
        )

    @pytest.mark.sanity
    def test_security_baseline_lists_osps_gv_04_01(self, rendered: Path) -> None:
        """Docs renders include OSPS-GV-04.01 (L3) in security-baseline.md."""
        baseline = rendered / "docs/project/security-baseline.md"
        if not baseline.is_file():
            pytest.skip("docs block not enabled")
        text = baseline.read_text(encoding="utf-8")
        assert "| OSPS-GV-04.01 Formal review of permission grants | L3 |" in text

    @pytest.mark.sanity
    def test_governance_model_and_release_splice_follow_community_toml(
        self, tmp_path: Path
    ) -> None:
        """Syncing community.toml updates GOVERNANCE, settings, and CODEOWNERS."""
        multi = render_example(
            "general",
            destination=tmp_path / "sync-check",
            skip_tasks=True,
            overrides={
                "governance_model": "single",
                "maintainers": [
                    {
                        "name": "Ada Lovelace",
                        "github": "ada",
                        "areas": ["all"],
                        "access": ["admin", "release", "secrets"],
                        "affiliation": "Analytical Engine Lab",
                    },
                    {
                        "name": "Grace Hopper",
                        "github": "grace",
                        "areas": ["docs"],
                        "access": ["admin", "release"],
                    },
                ],
            },
        )
        maintainers = (multi / "MAINTAINERS.md").read_text(encoding="utf-8")
        assert "| Affiliation |" in maintainers
        assert "| Analytical Engine Lab |" in maintainers
        # Post-copy toggle: switch to council and drop Grace's release access.
        comm_path = multi / ".config/community.toml"
        comm_text = (
            comm_path.read_text(encoding="utf-8")
            .replace('governance = "single"', 'governance = "council"', 1)
            .replace('access = ["admin", "release"]', 'access = ["admin"]', 1)
        )
        comm_path.write_text(comm_text, encoding="utf-8")
        res = _run_repo_gen(multi)
        assert res.returncode == 0, res.stderr
        assert "council of maintainers" in (multi / "GOVERNANCE.md").read_text(
            encoding="utf-8"
        )
        settings_text = (multi / ".github/settings.toml").read_text(encoding="utf-8")
        assert 'reviewers = ["ada"]' in settings_text
        assert "prevent_self_review = false" in settings_text
        codeowners = (multi / ".github/CODEOWNERS").read_text(encoding="utf-8")
        assert "/GOVERNANCE.md @ada @grace" in codeowners

    @pytest.mark.regression
    def test_org_team_urls_and_release_marker_warning(self, tmp_path: Path) -> None:
        """org/team handles map to team URLs and Organization; missing marker warns."""
        org_repo = render_example(
            "general",
            destination=tmp_path / "org-team",
            skip_tasks=True,
            overrides={"maintainer": "acme/core-team"},
        )
        res = _run_repo_gen(org_repo)
        assert res.returncode == 0, res.stderr
        sec = (org_repo / ".github/SECURITY.md").read_text(encoding="utf-8")
        assert "https://github.com/orgs/acme/teams/core-team" in sec
        cm = json.loads((org_repo / "codemeta.json").read_text(encoding="utf-8"))
        assert cm["maintainer"][0]["@type"] == "Organization"
        assert (
            cm["maintainer"][0]["@id"] == "https://github.com/orgs/acme/teams/core-team"
        )
        # A council repo with a single org/team reviewer still blocks self-review.
        comm_path = org_repo / ".config/community.toml"
        orig_comm = comm_path.read_text(encoding="utf-8")
        comm_path.write_text(
            orig_comm.replace('governance = "single"', 'governance = "council"', 1),
            encoding="utf-8",
        )
        team_res = _run_repo_gen(org_repo)
        assert team_res.returncode == 0, team_res.stderr
        team_settings = (org_repo / ".github/settings.toml").read_text(encoding="utf-8")
        assert 'reviewers = ["acme/core-team"]' in team_settings
        assert "prevent_self_review = true" in team_settings
        comm_path.write_text(orig_comm, encoding="utf-8")
        # Removing optional release-reviewers markers warns rather than crashing.
        settings_path = org_repo / ".github/settings.toml"
        cleaned = (
            settings_path.read_text(encoding="utf-8")
            .replace("# >>> hello-agentic:release-reviewers\n", "")
            .replace("# <<< hello-agentic:release-reviewers\n", "")
        )
        settings_path.write_text(cleaned, encoding="utf-8")
        warn_res = _run_repo_gen(org_repo)
        assert warn_res.returncode == 0
        assert "hello-agentic:release-reviewers" in warn_res.stderr
        # Invalid governance/access fails loudly in repo:gen.
        try:
            comm_path.write_text(
                orig_comm.replace('governance = "single"', 'governance = "bdfl"', 1),
                encoding="utf-8",
            )
            bad_res = _run_repo_gen(org_repo)
            assert bad_res.returncode == 1
            assert "unknown governance" in bad_res.stderr
        finally:
            comm_path.write_text(orig_comm, encoding="utf-8")

    @pytest.mark.sanity
    def test_discussions_enabled_routing_and_seed(self, tmp_path: Path) -> None:
        """Turning on github_discussions swaps Q&A links while keeping CI isolated."""
        disc = render_example(
            "general",
            destination=tmp_path / "discussions-on",
            skip_tasks=True,
            overrides={"github_discussions": True},
        )
        assert not (disc / ".github/ISSUE_TEMPLATE/question.yml").exists()
        assert (disc / ".github/DISCUSSION_TEMPLATE/q-and-a.yml").is_file()
        cfg = yaml.safe_load(
            (disc / ".github/ISSUE_TEMPLATE/config.yml").read_text(encoding="utf-8")
        )
        assert any("/discussions" in item["url"] for item in cfg["contact_links"])
        support = (disc / ".github/SUPPORT.md").read_text(encoding="utf-8")
        assert "/discussions/new?category=q-and-a" in support
        denied = _settings(disc)["actions"]["execution"]["denied_events"]
        assert "discussion" in denied
        assert "discussion_comment" in denied

    @pytest.mark.sanity
    def test_conduct_sync_and_funding_platforms_metadata(self, tmp_path: Path) -> None:
        """[conduct] syncs CODE_OF_CONDUCT.md and 12-platform FUNDING feeds Insights."""
        repo = render_example(
            "general",
            destination=tmp_path / "conduct-funding",
            skip_tasks=True,
            overrides={"funding": "alice"},
        )
        # Update [conduct] contact and replace FUNDING.yml with non-GitHub platform.
        comm_path = repo / ".config/community.toml"
        comm_text = re.sub(
            r'(\[conduct\][\s\S]*?\ncontact = )""',
            r'\1"alias@example.org"',
            comm_path.read_text(encoding="utf-8"),
            count=1,
        )
        comm_path.write_text(comm_text, encoding="utf-8")
        funding_path = repo / ".github/FUNDING.yml"
        assert "Managed by markurtz/hello-agentic" not in funding_path.read_text(
            encoding="utf-8"
        )
        funding_path.write_text("open_collective: my-collective\n", encoding="utf-8")
        res = _run_repo_gen(repo)
        assert res.returncode == 0, res.stderr
        assert "alias@example.org" in (repo / ".github/CODE_OF_CONDUCT.md").read_text(
            encoding="utf-8"
        )
        insights = yaml.safe_load(
            (repo / ".github/security-insights.yml").read_text(encoding="utf-8")
        )
        assert (
            insights["project"]["funding"] == "https://opencollective.com/my-collective"
        )

    @pytest.mark.regression
    def test_security_sarif_and_split_ci_failure(self, rendered: Path) -> None:
        """PLANS-D3, HIGH-27, and MED-04 workflow hardening invariants hold."""
        workflows = _workflows(rendered)
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )

        # PLANS-D3 (Option B): security.yml scans uploads SARIF for osv/trivy/zizmor.
        scans = workflows["security.yml"]["jobs"]["scans"]
        assert scans["permissions"].get("security-events") == "write"
        scans_run = "\n".join(step.get("run", "") for step in scans["steps"])
        assert "mise run core:security --sarif-dir .reports/sarif" in scans_run
        sarif_uploads = [
            step
            for step in scans["steps"]
            if step.get("uses", "").startswith("github/codeql-action/upload-sarif@")
        ]
        assert {step["with"]["category"] for step in sarif_uploads} == {
            "osv-scanner",
            "trivy",
            "zizmor",
        }
        assert any(
            step.get("uses") == "$/.github/actions/setup"
            and step.get("with", {}).get("cache") == "none"
            for step in scans["steps"]
        )

        # HIGH-27: split failure_notice jobs in security.yml and maintenance.yml.
        sec_jobs = workflows["security.yml"]["jobs"]
        assert {"ci-failure-weekly", "ci-failure-scans"} <= set(sec_jobs)
        assert "ci-failure" not in sec_jobs
        maint_jobs = workflows["maintenance.yml"]["jobs"]
        assert {"ci-failure-daily", "ci-failure-yearly"} <= set(maint_jobs)
        assert "ci-failure" not in maint_jobs
        ci_failure_action = yaml.safe_load(
            (rendered / ".github/actions/ci-failure/action.yml").read_text(
                encoding="utf-8"
            )
        )
        assert {"key", "allow-close"} <= set(ci_failure_action["inputs"])

        # MED-04: workflow-level cache-mode none, hardened notices, gated actions.
        for wf_name in (
            "release.yml",
            "release-manual.yml",
            "release-pr.yml",
            "pr-report.yml",
            "security.yml",
        ):
            assert workflows[wf_name].get("cache-mode") == "none", wf_name
        if "previews.yml" in workflows:
            assert workflows["previews.yml"].get("cache-mode") == "none"
        for wf_name, job_id in (
            ("security.yml", "ci-failure-scans"),
            ("maintenance.yml", "ci-failure-daily"),
            ("release.yml", "ci-failure"),
        ):
            first = workflows[wf_name]["jobs"][job_id]["steps"][0]
            assert first["with"]["egress-policy"] == "block"
            assert first["with"]["enable-sudo"] is False
        patterns = _settings(rendered)["actions"]["selected"]["patterns_allowed"]
        registries = set(answers.get("registries", []))
        if "pypi" not in registries:
            assert "pypa/gh-action-pypi-publish@*" not in patterns
        if "crates" not in registries or answers.get("crates_dry_run"):
            assert "rust-lang/crates-io-auth-action@*" not in patterns

    @pytest.mark.regression
    def test_workflow_cache_dco_and_template_nits(self, rendered: Path) -> None:
        """MED-29, MED-30, and LOW-06 workflow and template invariants hold."""
        workflows = _workflows(rendered)
        blocks = tomllib.loads(
            (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
        )
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )

        # MED-29: maintenance, weekly, copilot cache, DCO regex, and dependencies.yml.
        maint_text = (rendered / ".github/workflows/maintenance.yml").read_text(
            encoding="utf-8"
        )
        assert "gh workflow run" not in maint_text
        weekly_text = (rendered / ".github/workflows/weekly.yml").read_text(
            encoding="utf-8"
        )
        assert "inputs.cache" not in weekly_text
        if "copilot-setup-steps.yml" in workflows:
            setup_step = next(
                s
                for s in workflows["copilot-setup-steps.yml"]["jobs"][
                    "copilot-setup-steps"
                ]["steps"]
                if s.get("uses") == "$/.github/actions/setup"
            )
            assert setup_step["with"]["cache"] == "read"
        dco_script = workflows["pr.yml"]["jobs"]["dco"]["steps"][0]["with"]["script"]
        match = re.search(
            r"const nonHumanSignoffPattern = (/(?:\\.|[^/])+/[gimsuy]*);", dco_script
        )
        assert match is not None
        assert r"\bclaude\b.*noreply" not in match.group(1)
        if "dependencies.yml" in workflows:
            dep_wf = workflows["dependencies.yml"]
            assert "BOTS_APP_CLIENT_ID" in dep_wf["jobs"]["ci-failure"].get("if", "")
            if "oci" in blocks:
                dep_text = (rendered / ".github/workflows/dependencies.yml").read_text(
                    encoding="utf-8"
                )
                assert "jq -cn" in dep_text
                assert "zizmor: ignore[github-env]" in dep_text

        # MED-30: main.yml wheels=false, python-ext-wheels, pr-hygiene agent+paths.
        registries = set(answers.get("registries", []))
        if "oci" in blocks and "ghcr" in registries:
            img_dev = workflows["main.yml"]["jobs"]["image-dev"]
            assert not any(
                s.get("with", {}).get("pattern") == "wheels-*" for s in img_dev["steps"]
            )
        if "python-ext" in blocks:
            wheels_job = workflows["ci.yml"]["jobs"]["python-ext-wheels"]
            assert any(
                s.get("uses", "").startswith("actions/upload-artifact@")
                and s.get("if") == "startsWith(matrix.name, 'linux-')"
                for s in wheels_job["steps"]
            )
        hygiene_script = workflows["pr-hygiene.yml"]["jobs"]["pr-hygiene"]["steps"][1][
            "with"
        ]["script"]
        assert "isAgentPr" in hygiene_script
        assert "e2e" in hygiene_script
        assert "astro" in hygiene_script
        assert "src-tauri" in hygiene_script

        # LOW-06: agnix.sarif empty check, nightly.yml spacing, PR & bug templates.
        agnix_run = "\n".join(
            s.get("run", "")
            for s in workflows["agents-verify.yml"]["jobs"]["agnix"]["steps"]
        )
        assert "! -s agnix.sarif" in agnix_run
        nightly_text = (rendered / ".github/workflows/nightly.yml").read_text(
            encoding="utf-8"
        )
        assert " " * 15 not in nightly_text
        pr_tpl = (rendered / ".github/PULL_REQUEST_TEMPLATE.md").read_text(
            encoding="utf-8"
        )
        assert "\n- Fixes #" not in pr_tpl
        bug_tpl = (rendered / ".github/ISSUE_TEMPLATE/bug_report.yml").read_text(
            encoding="utf-8"
        )
        if not answers.get("github_discussions"):
            assert "GitHub Issues" not in bug_tpl
        if "form" not in set(answers.get("agent_intake", [])):
            ai_policy = (rendered / ".github/AI_POLICY.md").read_text(encoding="utf-8")
            assert "Agent Task issue form" not in ai_policy
