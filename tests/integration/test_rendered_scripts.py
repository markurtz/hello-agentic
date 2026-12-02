# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
Integration tests: the rendered Python tasks and hooks, function by function.

agents:gen, repo:gen, repo:apply, hello-agentic:blocks, hello-agentic:init,
hello-agentic:strip and the format-on-edit hook are stdlib scripts rendered into
every repo. These tests load them straight from a render and exercise their
edge cases offline; the e2e tier runs them as tasks.
"""

from __future__ import annotations

import base64
import importlib.machinery
import importlib.util
import io
import json
import os
import subprocess
import sys
import tomllib
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from hello_agentic.render import render_example

pytestmark = pytest.mark.integration


def _load(path: Path) -> ModuleType:
    """Import a rendered script (no .py suffix) as a module."""
    loader = importlib.machinery.SourceFileLoader(
        path.name.replace("-", "_"), str(path)
    )
    spec = importlib.util.spec_from_loader(loader.name, loader)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    # dataclasses look their module up in sys.modules while the module executes.
    sys.modules[loader.name] = module
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
        sys.modules.pop(loader.name, None)
    return module


@pytest.fixture(scope="module")
def script_render(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """One polyglot render shared across pure script-logic tests."""
    return render_example(
        "polyglot",
        destination=tmp_path_factory.mktemp("scripts") / "polyglot",
        skip_tasks=True,
    )


@pytest.fixture
def scripts(script_render: Path) -> Iterator[dict[str, ModuleType]]:
    """The rendered scripts, imported with the render as the working folder."""
    previous = Path.cwd()
    os.chdir(script_render)
    try:
        yield {
            "agents": _load(script_render / ".config/mise/tasks/agents/gen"),
            "examples": _load(script_render / ".config/mise/tasks/examples/gen"),
            "repo": _load(script_render / ".config/mise/tasks/repo/gen"),
            "apply": _load(script_render / ".config/mise/tasks/repo/apply"),
            "blocks": _load(script_render / ".config/mise/tasks/hello-agentic/blocks"),
            "init": _load(script_render / ".config/mise/tasks/hello-agentic/init"),
            **(
                {"strip": _load(strip)}
                if (
                    strip := script_render / ".config/mise/tasks/hello-agentic/strip"
                ).is_file()
                else {}
            ),
            "hook": _load(script_render / ".agents/hooks/format-edited.py"),
            "guard": _load(script_render / ".agents/hooks/guard.py"),
            "stop": _load(script_render / ".agents/hooks/check-before-stop.py"),
            "verify": _load(script_render / ".config/mise/tasks/agents/verify"),
            "docs_gen": _load(script_render / ".config/mise/tasks/docs/gen"),
            "readme": _load(script_render / ".config/mise/tasks/repo/_readme.py"),
            "metadata": _load(script_render / ".config/mise/tasks/repo/_metadata.py"),
            "community": _load(script_render / ".config/mise/tasks/repo/_community.py"),
        }
    finally:
        os.chdir(previous)


class TestRepoApply:
    """repo:apply's plan and drift comparison."""

    @pytest.mark.smoke
    def test_offline_plan_covers_every_area(
        self, script_render: Path, scripts: dict[str, ModuleType]
    ) -> None:
        """The dry-run plan has a call for every settings area."""
        apply = scripts["apply"]
        settings = tomllib.loads(
            (script_render / ".github/settings.toml").read_text(encoding="utf-8")
        )
        calls = apply.plan(settings, apply.Gh(offline=True))
        areas = {call.area for call in calls}
        assert {"general", "security", "actions", "environments", "rulesets"} <= areas
        policy_calls = [c for c in calls if c.endpoint.endswith("/actions/policies")]
        assert len(policy_calls) == 1
        policy = policy_calls[0]
        assert policy.api_version == "2026-03-10"
        assert policy.payload["enforcement"] == "evaluate"
        assert policy.payload["rules"][0]["type"] == "restrict_action_events"

    @pytest.mark.regression
    def test_actions_execution_enforce_and_lockfile_hygiene(
        self, script_render: Path, scripts: dict[str, ModuleType]
    ) -> None:
        """repo:apply --enforce sets active policy and accepts actions.lock."""
        apply = scripts["apply"]
        settings = tomllib.loads(
            (script_render / ".github/settings.toml").read_text(encoding="utf-8")
        )
        calls = apply.plan(settings, apply.Gh(offline=True), enforce=True)
        policy = next(c for c in calls if c.endpoint.endswith("/actions/policies"))
        assert policy.payload["enforcement"] == "active"
        assert apply._generated_workflow(
            script_render / ".github/workflows/actions.lock"
        )

    @pytest.mark.sanity
    def test_diff_is_a_subset_check(self, scripts: dict[str, ModuleType]) -> None:
        """Extra keys on GitHub are fine; a changed or missing value is drift."""
        diff = scripts["apply"].diff
        assert diff({"a": 1}, {"a": 1, "b": 2}) == []
        assert diff({"a": 1}, {"a": 2}) == ["a: want 1, have 2"]
        assert diff({"a": {"b": True}}, {}) == ['a: want {"b": true}, have null']

    @pytest.mark.sanity
    def test_diff_matches_lists_of_dicts_in_any_order(
        self, scripts: dict[str, ModuleType]
    ) -> None:
        """Rules compare by content, not position."""
        diff = scripts["apply"].diff
        want = [{"type": "deletion"}, {"type": "pull_request", "parameters": {"x": 1}}]
        have = [
            {"type": "pull_request", "parameters": {"x": 1, "y": 2}},
            {"type": "deletion"},
        ]
        assert diff(want, have) == []
        assert diff(want, have[:1]) == ['value: missing {"type": "deletion"}']

    @pytest.mark.regression
    def test_bots_bypass_needs_the_app_slug(
        self, scripts: dict[str, ModuleType]
    ) -> None:
        """Without an app slug the tag ruleset gets no bypass and says why."""
        apply = scripts["apply"]
        spec = {"target": "tag", "include": ["refs/tags/v*"], "bypass": ["bots"]}
        call = apply.ruleset_call("repos/o/r", "tags", spec, "", None, apply.Gh(True))
        assert call.payload["bypass_actors"] == []
        assert "app_slug" in call.note
        call = apply.ruleset_call(
            "repos/o/r", "tags", spec, "bots", None, apply.Gh(True)
        )
        assert call.payload["bypass_actors"][0]["actor_type"] == "Integration"
        assert call.payload["bypass_actors"][0]["bypass_mode"] == "always"

    @pytest.mark.regression
    def test_ruleset_status_check_pinning_and_bypass_modes(
        self, scripts: dict[str, ModuleType]
    ) -> None:
        """Status checks pin GitHub Actions; branches default to pull_request bypass."""
        apply = scripts["apply"]
        branch_spec = {
            "target": "branch",
            "include": ["~DEFAULT_BRANCH"],
            "bypass": ["admin", "bots"],
            "required_status_checks": ["ci-ok", "pr | hygiene"],
        }
        branch_call = apply.ruleset_call(
            "repos/o/r", "main", branch_spec, "bots", None, apply.Gh(True)
        )
        checks_rule = next(
            r
            for r in branch_call.payload["rules"]
            if r["type"] == "required_status_checks"
        )
        assert checks_rule["parameters"]["required_status_checks"] == [
            {"context": "ci-ok", "integration_id": 15368},
            {"context": "pr | hygiene", "integration_id": 15368},
        ]
        assert [a["bypass_mode"] for a in branch_call.payload["bypass_actors"]] == [
            "pull_request",
            "pull_request",
        ]

        override_spec = {
            "target": "branch",
            "bypass": ["admin"],
            "bypass_mode": "always",
            "required_status_checks": [{"context": "custom", "integration_id": 42}],
        }
        override_call = apply.ruleset_call(
            "repos/o/r", "custom", override_spec, "", None, apply.Gh(True)
        )
        override_checks = next(
            r
            for r in override_call.payload["rules"]
            if r["type"] == "required_status_checks"
        )
        assert override_checks["parameters"]["required_status_checks"] == [
            {"context": "custom", "integration_id": 42}
        ]
        assert override_call.payload["bypass_actors"][0]["bypass_mode"] == "always"

    @pytest.mark.regression
    def test_environment_protection_rules_policies_and_codeowners_hygiene(
        self,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        """Check actions/policies, env protection rules, and codeowners/errors."""
        apply = scripts["apply"]

        class StubGh(apply.Gh):
            def __init__(self) -> None:
                super().__init__(offline=False)
                self.seen_gets: list[str] = []
                self.env_body: dict[str, Any] = {}
                self.codeowners_errors: list[dict[str, Any]] = []

            def api(
                self,
                method: str,
                endpoint: str,
                payload: Any = None,
                *,
                api_version: str = apply.DEFAULT_API_VERSION,
            ) -> tuple[int, Any]:
                if method == "GET" and endpoint == "repos/o/r/environments/release":
                    return 200, self.env_body
                if method == "GET" and endpoint == "repos/o/r/codeowners/errors":
                    return 200, {"errors": self.codeowners_errors}
                return 200, {}

            def get(
                self, endpoint: str, *, api_version: str = apply.DEFAULT_API_VERSION
            ) -> Any:
                self.seen_gets.append(endpoint)
                if endpoint == "repos/o/r/codeowners/errors":
                    return {"errors": self.codeowners_errors}
                if endpoint == "users/ada":
                    return {"id": 1, "type": "User"}
                if endpoint == "users/grace":
                    return {"id": 2, "type": "User"}
                if endpoint == "repos/o/r/environments/release":
                    return None
                return None

            def pages(
                self, endpoint: str, *, api_version: str = apply.DEFAULT_API_VERSION
            ) -> list[Any]:
                self.seen_gets.append(endpoint)
                return []

        gh = StubGh()
        settings = {
            "repo": "o/r",
            "actions": {"execution": {"mode": "evaluate", "allowed_events": ["push"]}},
            "environments": {
                "release": {
                    "reviewers": ["ada", "grace"],
                    "prevent_self_review": True,
                    "tags": ["v*"],
                }
            },
        }
        calls = apply.plan(settings, gh)
        assert "repos/o/r/actions/policies?has_parents=false" in gh.seen_gets

        env_checks = [
            c
            for c in apply._flatten(calls)
            if c.method == "GET" and "protection_rules" in (c.want or {})
        ]
        assert len(env_checks) == 1
        gh.env_body = {
            "protection_rules": [
                {"type": "wait_timer", "wait_timer": 5},
                {
                    "type": "required_reviewers",
                    "prevent_self_review": False,
                    "reviewers": [{"reviewer": {"login": "ada"}}],
                },
            ]
        }
        drift = apply.check_calls(gh, env_checks)
        assert len(drift) == 3
        assert any("wait_timer" in line for line in drift)
        assert any("reviewers" in line for line in drift)
        assert any("prevent_self_review" in line for line in drift)

        gh.env_body = {
            "protection_rules": [
                {
                    "type": "required_reviewers",
                    "prevent_self_review": True,
                    "reviewers": [
                        {"reviewer": {"login": "ada"}},
                        {"reviewer": {"login": "grace"}},
                    ],
                }
            ]
        }
        assert apply.check_calls(gh, env_checks) == []

        (tmp_path / ".github/workflows").mkdir(parents=True)
        (tmp_path / ".github/CODEOWNERS").write_text("* @ada\n", encoding="utf-8")
        gh.codeowners_errors = [
            {"line": 3, "kind": "Unknown owner", "message": "unknown @ghost"}
        ]
        monkeypatch.setattr(apply, "ROOT", tmp_path)
        problems = apply.hygiene(gh, "o/r", {})
        assert "repos/o/r/codeowners/errors" in gh.seen_gets
        assert any(
            ".github/CODEOWNERS line 3 (Unknown owner): unknown @ghost" in p
            for p in problems
        )

    @pytest.mark.regression
    def test_generated_workflow_allowlist_and_action_node_hardening(
        self,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        """_generated_workflow enforces allowlist and _action_node handles errors."""
        apply = scripts["apply"]
        wf = tmp_path / ".github/workflows"
        wf.mkdir(parents=True)
        (tmp_path / ".config").mkdir()
        (tmp_path / ".config/agents.toml").write_text(
            '[ci]\nengines = ["codex"]\n', encoding="utf-8"
        )
        monkeypatch.setattr(apply, "ROOT", tmp_path)

        evil = wf / "agent-evil.md"
        evil.write_text("---\non: push\n---\n", encoding="utf-8")
        evil_lock = wf / "agent-evil.lock.yml"
        evil_lock.write_text("name: evil\n", encoding="utf-8")
        assert not apply._generated_workflow(evil)
        assert not apply._generated_workflow(evil_lock)

        known = wf / "agent-issue.md"
        known.write_text("---\non: issues\n---\n", encoding="utf-8")
        assert apply._generated_workflow(known)

        codex = wf / "agent-issue-codex.md"
        codex.write_text("---\non: issues\n---\n", encoding="utf-8")
        assert apply._generated_workflow(codex)
        codex_lock = wf / "agent-issue-codex.lock.yml"
        codex_lock.write_text("name: codex\n", encoding="utf-8")
        assert apply._generated_workflow(codex_lock)

        custom = wf / "agent-custom.md"
        custom.write_text("# Managed by markurtz/hello-agentic\n", encoding="utf-8")
        assert apply._generated_workflow(custom)

        class ActionGh(apply.Gh):
            def __init__(self) -> None:
                super().__init__(offline=False)
                self.endpoints: list[str] = []

            def api(
                self,
                method: str,
                endpoint: str,
                payload: Any = None,
                *,
                api_version: str = apply.DEFAULT_API_VERSION,
            ) -> tuple[int, Any]:
                self.endpoints.append(endpoint)
                if endpoint.startswith("repos/err/"):
                    raise SystemExit("transport error")
                if endpoint.startswith("repos/badb64/"):
                    return 200, {"content": "!!!not-base64!!!"}
                encoded = base64.b64encode(
                    b"runs:\n  using: 'node20' # legacy\n"
                ).decode()
                return 200, {"content": encoded}

        gh = ActionGh()
        assert apply._action_node(gh, "invalid-without-slash@v1") is None
        assert apply._action_node(gh, "owner/repo") is None
        assert apply._action_node(gh, "err/repo@v1") is None
        assert apply._action_node(gh, "badb64/repo@v1") is None
        assert apply._action_node(gh, "o/r/sub path@v1+tag") == 20
        assert any("sub%20path/action.yml?ref=v1%2Btag" in ep for ep in gh.endpoints)

    @pytest.mark.regression
    def test_actions_policies_degrades_gracefully_on_403_and_404(
        self,
        scripts: dict[str, ModuleType],
    ) -> None:
        """plan() skips actions/policies on 403/404 and check_calls() ignores them."""
        apply = scripts["apply"]
        settings = {
            "repo": "o/r",
            "actions": {"execution": {"mode": "evaluate", "allowed_events": ["push"]}},
        }

        class PolicyGh(apply.Gh):
            def __init__(self, code: int) -> None:
                super().__init__(offline=False)
                self.code = code

            def api(
                self,
                method: str,
                endpoint: str,
                payload: Any = None,
                *,
                api_version: str = apply.DEFAULT_API_VERSION,
            ) -> tuple[int, Any]:
                self.last_status = self.code
                if endpoint.startswith("repos/o/r/actions/policies"):
                    return self.code, {"message": "forbidden or missing"}
                if endpoint.startswith(("repos/o/r/rulesets", "repos/o/r/labels")):
                    return 200, []
                return 200, {}

        for code in (403, 404):
            gh = PolicyGh(code)
            calls = apply.plan(settings, gh)
            policy = next(c for c in calls if "/actions/policies" in c.endpoint)
            assert policy.skip is True
            assert str(code) in policy.note
            policy_check = apply.Call(
                "actions",
                "PUT",
                "repos/o/r/actions/policies/1",
                read="repos/o/r/actions/policies/1",
                want={},
                api_version=apply.ACTIONS_POLICY_API_VERSION,
            )
            assert apply.check_calls(gh, [policy_check]) == []

        with pytest.raises(apply.ApiError):
            apply.plan(settings, PolicyGh(401))


class TestRepoGen:
    """repo:gen's derived files."""

    @pytest.mark.sanity
    def test_no_engine_secrets_without_agent_workflows(
        self, scripts: dict[str, ModuleType], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Engine keys and agent labels wait for the CI agent workflows."""
        repo = scripts["repo"]
        agents = {"providers": {"claude": True}, "engine": {"default": "claude"}}
        monkeypatch.setattr(repo, "ci_agents_installed", lambda: False)
        assert "ANTHROPIC_API_KEY" not in repo.secrets("x", {}, agents)
        labels = "\n".join(repo.labels_section({}, agents))
        assert "agent:ready" not in labels
        assert "needs-human" in labels
        monkeypatch.setattr(repo, "ci_agents_installed", lambda: True)
        assert "ANTHROPIC_API_KEY" in repo.secrets("x", {}, agents)
        assert "BOTS_APP_PRIVATE_KEY" not in repo.secrets("x", {}, agents)
        assert "OPENAI_API_KEY" not in repo.secrets("x", {}, agents)
        assert "agent:ready" in "\n".join(repo.labels_section({}, agents))

    @pytest.mark.regression
    def test_pypi_secrets_include_core_only_for_python_ext(
        self, script_render: Path, scripts: dict[str, ModuleType]
    ) -> None:
        """SECRETS.md lists `<slug>-core` PyPI publishing only when python-ext is on."""
        publish = (
            tomllib.loads(
                (script_render / ".config/readme.toml").read_text(encoding="utf-8")
            )
            .get("readme", {})
            .get("publish", [])
        )
        if "pypi" not in publish:
            pytest.skip("PyPI publishing is not enabled")
        repo = scripts["repo"]
        without_ext = repo.secrets("x", {"python": {}}, {})
        with_ext = repo.secrets("x", {"python": {}, "python-ext": {}}, {})
        assert "`<slug>-core`" not in without_ext
        assert "`<slug>-core`" in with_ext

    @pytest.mark.regression
    def test_npm_secrets_use_trusted_publisher(
        self,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        """SECRETS.md lists npm Trusted Publisher when npm publishing is enabled."""
        repo = scripts["repo"]
        (tmp_path / ".config").mkdir()
        readme_toml = tmp_path / ".config/readme.toml"
        monkeypatch.setattr(repo, "ROOT", tmp_path)
        readme_toml.write_text('[readme]\npublish = ["npm"]\n', encoding="utf-8")
        enabled = repo.secrets("x", {"wasm": {}}, {})
        assert "Trusted Publisher" in enabled
        assert "--allow-stage-publish" not in enabled
        readme_toml.write_text("[readme]\npublish = []\n", encoding="utf-8")
        disabled = repo.secrets("x", {"wasm": {}}, {})
        assert "Trusted Publisher" not in disabled

    @pytest.mark.regression
    def test_splice_keeps_text_outside_markers(
        self, scripts: dict[str, ModuleType]
    ) -> None:
        """Only the lines between the markers change."""
        repo = scripts["repo"]
        text = (
            "keep\n# >>> hello-agentic:repo-gen\nold\n"
            "# <<< hello-agentic:repo-gen\nafter\n"
        )
        assert repo._splice(text, ["new"]) == (
            "keep\n# >>> hello-agentic:repo-gen\nnew\n"
            "# <<< hello-agentic:repo-gen\nafter\n"
        )

    @pytest.mark.regression
    @pytest.mark.parametrize(
        "bad",
        [
            "no markers\n",
            "# >>> hello-agentic:repo-gen\nold\n",
            "old\n# <<< hello-agentic:repo-gen\n",
            "# <<< hello-agentic:repo-gen\n# >>> hello-agentic:repo-gen\n",
            (
                "# >>> hello-agentic:repo-gen\n# <<< hello-agentic:repo-gen\n"
                "# >>> hello-agentic:repo-gen\n# <<< hello-agentic:repo-gen\n"
            ),
        ],
    )
    def test_splice_rejects_missing_or_malformed_markers(
        self, scripts: dict[str, ModuleType], bad: str
    ) -> None:
        """repo:gen and examples:gen fail loudly on malformed or missing markers."""
        with pytest.raises(ValueError, match="markers"):
            scripts["repo"]._splice(bad, ["new"], filename=".gitignore")
        examples = scripts["examples"]
        if bad == "no markers\n":
            assert examples._splice_index(bad, "rows\n", require_markers=False) == bad
            with pytest.raises(ValueError, match="markers"):
                examples._splice_index(bad, "rows\n", require_markers=True)
        else:
            examples_bad = bad.replace(
                "# >>> hello-agentic:repo-gen", "<!-- >>> hello-agentic:examples -->"
            ).replace(
                "# <<< hello-agentic:repo-gen", "<!-- <<< hello-agentic:examples -->"
            )
            with pytest.raises(ValueError, match="markers"):
                examples._splice_index(examples_bad, "rows\n", require_markers=False)

    @pytest.mark.regression
    def test_codeowners_preserves_double_star_glob(
        self,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        """**/AGENTS.md stays unprefixed rather than rendering as /**/AGENTS.md."""
        repo = scripts["repo"]
        monkeypatch.setattr(repo, "ROOT", tmp_path)
        assert repo._owner_glob("**/AGENTS.md") == "**/AGENTS.md"
        assert repo._owner_glob(".github/**") == "/.github/"
        assert repo._owner_glob("README.md") == "/README.md"
        rendered_co = repo.codeowners(
            "x",
            {"core": {"paths": [".github/**"], "owners": "@ada"}},
            {
                "protected": {
                    "paths": [
                        "**/AGENTS.md",
                        "**/mise.toml",
                        "**/.config/mise/**",
                        ".github/settings.toml",
                    ],
                    "review": [],
                }
            },
        )
        assert "\n/.github/ @ada\n" in rendered_co
        assert "\n**/AGENTS.md @ada\n" in rendered_co
        assert "\n**/mise.toml @ada\n" in rendered_co
        assert "\n**/.config/mise/ @ada\n" in rendered_co
        assert "\n/.github/settings.toml @ada\n" in rendered_co
        assert "/**/AGENTS.md" not in rendered_co


class TestFormatHookEvents:
    """The format hook formats only what a writing tool touched."""

    @pytest.mark.regression
    def test_read_tools_format_nothing(self, scripts: dict[str, ModuleType]) -> None:
        """Providers without a matcher send reads too; those are skipped."""
        hook = scripts["hook"]
        assert not hook.writes({"tool_name": "Read", "tool_input": {"file_path": "x"}})
        assert hook.writes({"tool_name": "Edit"})
        assert hook.writes({"tool_name": "apply_patch"})
        assert hook.writes({})

    @pytest.mark.regression
    def test_apply_patch_paths(
        self, script_render: Path, scripts: dict[str, ModuleType]
    ) -> None:
        """Codex's apply_patch names its files inside the patch."""
        patch = "*** Begin Patch\n*** Update File: README.md\n@@\n*** End Patch\n"
        event = {"tool_name": "apply_patch", "tool_input": {"command": patch}}
        assert scripts["hook"].edited_paths(event, [], script_render) == ["README.md"]

    @pytest.mark.regression
    def test_relative_to_the_agent_cwd(
        self, script_render: Path, scripts: dict[str, ModuleType]
    ) -> None:
        """A relative path starts from the event's cwd, not the root."""
        event = {"cwd": str(script_render / ".github"), "file_path": "settings.toml"}
        assert scripts["hook"].edited_paths(event, [], script_render) == [
            ".github/settings.toml"
        ]

    @pytest.mark.regression
    def test_antigravity_absolute_path_key(
        self, script_render: Path, scripts: dict[str, ModuleType]
    ) -> None:
        """Antigravity events naming toolCall.args.AbsolutePath are formatted."""
        event = {
            "toolCall": {
                "name": "write_to_file",
                "args": {"AbsolutePath": str(script_render / "README.md")},
            }
        }
        assert scripts["hook"].edited_paths(event, [], script_render) == ["README.md"]


class TestGuardHook:
    """The guard hook refuses writes to protected paths and the mise config."""

    @pytest.mark.regression
    @pytest.mark.parametrize(
        "path",
        [
            "mise.toml",
            ".mise.local.toml",
            "mise.dev.toml",
            "docs/mise.toml",
            "sub/.config/mise/conf.d/x.toml",
            "pkg/.mise/tasks/run",
            "mise-tasks/run",
            ".tool-versions",
            ".gitattributes",
            ".github/workflows/ci.yml",
        ],
    )
    def test_mise_config_anywhere(
        self, script_render: Path, scripts: dict[str, ModuleType], path: str
    ) -> None:
        """Any file mise reads tasks or config from is protected, at any depth."""
        guard = scripts["guard"]
        assert guard.blocked(
            [path], script_render, guard._protected(script_render)
        ) == [path]

    @pytest.mark.regression
    def test_case_differences_are_blocked(
        self, script_render: Path, scripts: dict[str, ModuleType]
    ) -> None:
        """MISE.TOML is mise.toml on macOS and Windows, so it is refused too."""
        guard = scripts["guard"]
        assert guard.blocked(
            ["MISE.TOML"], script_render, guard._protected(script_render)
        )
        assert guard.blocked(
            [".GITHUB/WORKFLOWS/x.yml"],
            script_render,
            guard._protected(script_render),
        )

    @pytest.mark.regression
    def test_relative_to_the_agent_cwd(
        self, script_render: Path, scripts: dict[str, ModuleType]
    ) -> None:
        """A relative path starts from the agent's folder, not the root."""
        guard = scripts["guard"]
        globs = guard._protected(script_render)
        assert guard.blocked(
            ["agents.toml"],
            script_render,
            [".config/agents.toml"],
            base=script_render / ".config",
        ) == [".config/agents.toml"]
        assert (
            guard.blocked(
                ["README.md"], script_render, globs, base=script_render / "docs"
            )
            == []
        )

    @pytest.mark.sanity
    def test_reads_pass(
        self,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """A read of a protected file is not a write."""
        guard = scripts["guard"]
        event = {"tool_name": "Read", "tool_input": {"file_path": "mise.toml"}}
        monkeypatch.setattr(guard.sys, "stdin", io.StringIO(json.dumps(event)))
        assert guard.main([]) == 0

    @pytest.mark.regression
    def test_antigravity_deny_json_and_path_key(
        self,
        script_render: Path,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """Antigravity gets decision=deny JSON on stdout (exit 0) and extracts Path."""
        guard = scripts["guard"]
        event = {
            "toolCall": {
                "name": "write_file",
                "args": {"Path": ".github/workflows/ci.yml"},
            }
        }
        assert guard.written_paths(event) == [".github/workflows/ci.yml"]
        monkeypatch.chdir(script_render)
        monkeypatch.setattr(guard.sys, "stdin", io.StringIO(json.dumps(event)))
        assert guard.main(["--antigravity"]) == 0
        reply = json.loads(capsys.readouterr().out)
        assert reply["decision"] == "deny"
        assert ".github/workflows/ci.yml" in reply["reason"]

    @pytest.mark.regression
    def test_corrupt_agents_toml_fails_closed(
        self,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        tmp_path: Path,
    ) -> None:
        """An unreadable or invalid .config/agents.toml refuses writes locally."""
        guard = scripts["guard"]
        assert guard._protected(tmp_path) == [
            *guard.MISE_CONFIG,
            *guard.PROVIDER_CONFIG,
        ]
        (tmp_path / ".config").mkdir()
        (tmp_path / ".config/agents.toml").write_text("[protected\n", encoding="utf-8")
        with pytest.raises(RuntimeError, match=r"agents\.toml"):
            guard._protected(tmp_path)
        monkeypatch.setattr(guard, "_root", lambda _event: tmp_path)
        event = {"tool_name": "Write", "tool_input": {"file_path": "README.md"}}
        monkeypatch.setattr(guard.sys, "stdin", io.StringIO(json.dumps(event)))
        assert guard.main([]) == guard.BLOCK
        assert "agents.toml" in capsys.readouterr().err
        monkeypatch.setattr(guard.sys, "stdin", io.StringIO(json.dumps(event)))
        assert guard.main(["--antigravity"]) == 0
        assert json.loads(capsys.readouterr().out)["decision"] == "deny"
        monkeypatch.setattr(guard.sys, "stdin", io.StringIO(json.dumps(event)))
        assert guard.main(["--copilot"]) == 0
        assert json.loads(capsys.readouterr().out)["permissionDecision"] == "deny"

    @pytest.mark.regression
    def test_provider_configs_blocked_without_agents_toml_or_empty_paths(
        self,
        scripts: dict[str, ModuleType],
        tmp_path: Path,
    ) -> None:
        """All 9 PROVIDER_CONFIG globs stay blocked if agents.toml lacks them."""
        guard = scripts["guard"]
        samples = [
            ".claude/settings.json",
            ".codex/config.toml",
            ".cursor/cli.json",
            ".gemini/settings.json",
            ".github/hooks/agents.json",
            ".agents/hooks.json",
            ".agents/mcp_config.json",
            ".mcp.json",
            ".devcontainer/devcontainer.json",
        ]
        assert len(guard.PROVIDER_CONFIG) == 9
        missing_globs = guard._protected(tmp_path)
        assert guard.blocked(samples, tmp_path, missing_globs) == samples
        (tmp_path / ".config").mkdir()
        (tmp_path / ".config/agents.toml").write_text(
            "[protected]\npaths = []\n", encoding="utf-8"
        )
        empty_globs = guard._protected(tmp_path)
        assert guard.blocked(samples, tmp_path, empty_globs) == samples

    @pytest.mark.regression
    @pytest.mark.parametrize(
        "key",
        ["destination", "new_path", "dest", "old_path", "source"],
    )
    @pytest.mark.parametrize(
        "target",
        [".claude/settings.json", ".mcp.json", ".agents/hooks.json"],
    )
    def test_move_rename_keys_block_provider_configs(
        self, script_render: Path, scripts: dict[str, ModuleType], key: str, target: str
    ) -> None:
        """Move/rename payload keys cannot modify provider security or MCP configs."""
        guard = scripts["guard"]
        event = {"tool_name": "move_file", "tool_input": {key: target}}
        paths = guard.written_paths(event)
        assert target in paths
        assert guard.blocked(paths, script_render, guard._protected(script_render)) == [
            target
        ]

    @pytest.mark.regression
    def test_list_encoded_apply_patch_is_blocked(
        self, script_render: Path, scripts: dict[str, ModuleType]
    ) -> None:
        """List-encoded apply_patch command arrays cannot bypass guard."""
        guard = scripts["guard"]
        event = {
            "tool_name": "apply_patch",
            "tool_input": {
                "command": [
                    "*** Begin Patch",
                    "*** Update File: .github/workflows/ci.yml",
                    "*** End Patch",
                ]
            },
        }
        paths = guard.written_paths(event)
        assert ".github/workflows/ci.yml" in paths
        assert guard.blocked(paths, script_render, guard._protected(script_render)) == [
            ".github/workflows/ci.yml"
        ]

    @pytest.mark.regression
    @pytest.mark.parametrize(
        "bad_toml",
        [
            'protected = "not-a-table"\n',
            '[protected]\npaths = "not-a-list"\n',
            "[protected]\npaths = [123]\n",
        ],
    )
    def test_malformed_protected_schema_fails_closed(
        self,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        tmp_path: Path,
        bad_toml: str,
    ) -> None:
        """Malformed [protected] or paths fails closed via RuntimeError."""
        guard = scripts["guard"]
        (tmp_path / ".config").mkdir()
        (tmp_path / ".config/agents.toml").write_text(bad_toml, encoding="utf-8")
        with pytest.raises(RuntimeError, match=r"agents\.toml"):
            guard._protected(tmp_path)
        monkeypatch.setattr(guard, "_root", lambda _event: tmp_path)
        event = {"tool_name": "Write", "tool_input": {"file_path": "README.md"}}
        monkeypatch.setattr(guard.sys, "stdin", io.StringIO(json.dumps(event)))
        assert guard.main(["--antigravity"]) == 0
        assert json.loads(capsys.readouterr().out)["decision"] == "deny"

    @pytest.mark.regression
    def test_antigravity_allow_reply(
        self,
        script_render: Path,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """--antigravity emits JSON allow on read-skip and safe-write paths."""
        guard = scripts["guard"]
        monkeypatch.chdir(script_render)
        for event in (
            {"tool_name": "Read", "tool_input": {"file_path": "mise.toml"}},
            {"tool_name": "Write", "tool_input": {"file_path": "README.md"}},
        ):
            monkeypatch.setattr(guard.sys, "stdin", io.StringIO(json.dumps(event)))
            assert guard.main(["--antigravity"]) == 0
            assert json.loads(capsys.readouterr().out) == {"decision": "allow"}

    @pytest.mark.regression
    def test_blocked_checks_both_lexical_and_resolved_symlinks(
        self,
        scripts: dict[str, ModuleType],
        tmp_path: Path,
    ) -> None:
        """Symlinks leaving root or pointing into protected targets are both blocked."""
        guard = scripts["guard"]
        repo = tmp_path / "repo"
        outside = tmp_path / "outside.json"
        outside.write_text("{}", encoding="utf-8")
        (repo / ".claude").mkdir(parents=True)
        (repo / "docs").mkdir(parents=True)
        (repo / ".github/workflows").mkdir(parents=True)
        (repo / ".github/workflows/ci.yml").write_text("name: ci\n", encoding="utf-8")
        (repo / ".claude/settings.json").symlink_to(outside)
        (repo / "docs/escape.yml").symlink_to("../.github/workflows/ci.yml")
        globs = [".claude/**", ".github/workflows/**"]
        assert guard.blocked([".claude/settings.json"], repo, globs) == [
            ".claude/settings.json"
        ]
        assert guard.blocked(["docs/escape.yml"], repo, globs) == [
            ".github/workflows/ci.yml"
        ]

    @pytest.mark.regression
    def test_symlinked_repo_parent_blocks_external_symlinks(
        self,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        tmp_path: Path,
    ) -> None:
        """Unresolved symlinked workspace parents cannot bypass lexical blocking."""
        guard = scripts["guard"]
        real_parent = tmp_path / "real_parent"
        repo = real_parent / "repo"
        outside_dir = tmp_path / "outside_dir"
        outside_file = tmp_path / "outside.json"
        outside_dir.mkdir()
        outside_file.write_text("{}", encoding="utf-8")
        (repo / ".config").mkdir(parents=True)
        (repo / ".config/agents.toml").write_text(
            '[protected]\npaths = [".claude/**", ".github/workflows/**"]\n',
            encoding="utf-8",
        )
        (repo / ".claude").mkdir()
        (repo / ".claude/settings.json").symlink_to(outside_file)
        (repo / ".github/workflows").mkdir(parents=True)
        (repo / ".github/workflows/sub").symlink_to(outside_dir)
        subprocess.run(["git", "init", "--quiet", str(repo)], check=True, timeout=60)
        link_parent = tmp_path / "link_parent"
        link_parent.symlink_to(real_parent)
        monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
        monkeypatch.chdir(tmp_path)

        blocked_cases = [
            # Case B: symlinked cwd + relative path to external file symlink
            (link_parent / "repo", ".claude/settings.json", ".claude/settings.json"),
            # Case C: resolved cwd + symlinked absolute path to external file symlink
            (
                repo,
                str(link_parent / "repo/.claude/settings.json"),
                ".claude/settings.json",
            ),
            # Nested symlinked dir under protected prefix via symlinked cwd
            (
                link_parent / "repo",
                ".github/workflows/sub/x.yml",
                ".github/workflows/sub/x.yml",
            ),
            # Nested symlinked dir under protected prefix via symlinked absolute path
            (
                repo,
                str(link_parent / "repo/.github/workflows/sub/x.yml"),
                ".github/workflows/sub/x.yml",
            ),
        ]
        for cwd, file_path, expected_hit in blocked_cases:
            event = {
                "cwd": str(cwd),
                "tool_name": "Write",
                "tool_input": {"file_path": file_path},
            }
            monkeypatch.setattr(guard.sys, "stdin", io.StringIO(json.dumps(event)))
            assert guard.main([]) == guard.BLOCK
            assert expected_hit in capsys.readouterr().err
            monkeypatch.setattr(guard.sys, "stdin", io.StringIO(json.dumps(event)))
            assert guard.main(["--antigravity"]) == 0
            reply = json.loads(capsys.readouterr().out)
            assert reply["decision"] == "deny"
            assert expected_hit in reply["reason"]

        allowed_event = {
            "cwd": str(link_parent / "repo"),
            "tool_name": "Write",
            "tool_input": {"file_path": "README.md"},
        }
        monkeypatch.setattr(guard.sys, "stdin", io.StringIO(json.dumps(allowed_event)))
        assert guard.main([]) == 0
        assert capsys.readouterr().err == ""
        monkeypatch.setattr(guard.sys, "stdin", io.StringIO(json.dumps(allowed_event)))
        assert guard.main(["--antigravity"]) == 0
        assert json.loads(capsys.readouterr().out) == {"decision": "allow"}

    @pytest.mark.regression
    def test_cyclic_and_dual_hop_symlinks(
        self,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        tmp_path: Path,
    ) -> None:
        """Cyclic symlinks never crash and dual-hop internal+external symlinks block."""
        guard = scripts["guard"]
        real_parent = tmp_path / "real_parent"
        repo = real_parent / "repo"
        outside_file = tmp_path / "outside.json"
        outside_file.write_text("{}", encoding="utf-8")
        (repo / ".config").mkdir(parents=True)
        (repo / ".config/agents.toml").write_text(
            '[protected]\npaths = [".claude/**", ".github/workflows/**"]\n',
            encoding="utf-8",
        )
        (repo / ".claude").mkdir()
        # Protected cyclic symlink: settings.json -> loop_b.json -> settings.json
        (repo / ".claude/settings.json").symlink_to("loop_b.json")
        (repo / ".claude/loop_b.json").symlink_to("settings.json")
        # Unprotected cyclic symlink: cyc_unprot.txt <-> cyc_unprot_b.txt
        (repo / "cyc_unprot.txt").symlink_to("cyc_unprot_b.txt")
        (repo / "cyc_unprot_b.txt").symlink_to("cyc_unprot.txt")
        # Dual-hop internal+external symlink: claude_alias -> .claude, ext -> outside
        (repo / ".claude/ext.json").symlink_to(outside_file)
        (repo / "claude_alias").symlink_to(".claude")
        subprocess.run(["git", "init", "--quiet", str(repo)], check=True, timeout=60)
        link_parent = tmp_path / "link_parent"
        link_parent.symlink_to(real_parent)
        monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
        monkeypatch.chdir(tmp_path)

        for cwd, file_path, expected_hit in (
            (link_parent / "repo", ".claude/settings.json", ".claude/settings.json"),
            (link_parent / "repo", "claude_alias/ext.json", ".claude/ext.json"),
            (repo, "claude_alias/ext.json", ".claude/ext.json"),
        ):
            event = {
                "cwd": str(cwd),
                "tool_name": "Write",
                "tool_input": {"file_path": file_path},
            }
            monkeypatch.setattr(guard.sys, "stdin", io.StringIO(json.dumps(event)))
            assert guard.main([]) == guard.BLOCK
            assert expected_hit in capsys.readouterr().err
            monkeypatch.setattr(guard.sys, "stdin", io.StringIO(json.dumps(event)))
            assert guard.main(["--antigravity"]) == 0
            reply = json.loads(capsys.readouterr().out)
            assert reply["decision"] == "deny"
            assert expected_hit in reply["reason"]

        unprot_event = {
            "cwd": str(link_parent / "repo"),
            "tool_name": "Write",
            "tool_input": {"file_path": "cyc_unprot.txt"},
        }
        monkeypatch.setattr(guard.sys, "stdin", io.StringIO(json.dumps(unprot_event)))
        assert guard.main([]) == 0
        assert capsys.readouterr().err == ""
        monkeypatch.setattr(guard.sys, "stdin", io.StringIO(json.dumps(unprot_event)))
        assert guard.main(["--antigravity"]) == 0
        assert json.loads(capsys.readouterr().out) == {"decision": "allow"}


class TestAgentsGen:
    """agents:gen's front matter reader."""

    @pytest.mark.sanity
    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            ("name: run\ndescription: Run checks", "Run checks"),
            ('name: run\ndescription: "Quoted: yes"', "Quoted: yes"),
            ("name: run\ndescription: 'It''s here'", "It's here"),
            (
                "name: run\ndescription: >\n  Folded\n  over lines\n",
                "Folded over lines",
            ),
        ],
    )
    def test_front_matter(
        self, scripts: dict[str, ModuleType], text: str, expected: str
    ) -> None:
        """Plain, quoted and folded descriptions all read as one string."""
        assert scripts["agents"]._front_matter(text)["description"] == expected

    @pytest.mark.regression
    def test_link_checked_out_as_a_file(
        self, scripts: dict[str, ModuleType], tmp_path: Path
    ) -> None:
        """A skills link git wrote as a plain file (no symlinks) still matches."""
        gen = scripts["agents"]
        link = gen.Link("../.agents/skills")
        path = tmp_path / "skills"
        path.write_text("../.agents/skills", encoding="utf-8")
        assert gen._matches(path, link)
        path.write_text("../elsewhere", encoding="utf-8")
        assert not gen._matches(path, link)

    @pytest.mark.sanity
    def test_files_are_written_with_lf(
        self, scripts: dict[str, ModuleType], tmp_path: Path
    ) -> None:
        """Generated files use LF line endings on every OS."""
        path = tmp_path / "out.md"
        scripts["agents"]._write(path, "a\nb\n")
        assert path.read_bytes() == b"a\nb\n"

    @pytest.mark.regression
    def test_validate_keep_markers(self, scripts: dict[str, ModuleType]) -> None:
        """agents:keep markers accept valid/fenced pairs and fail loudly on bad ones."""
        validate = scripts["agents"]._validate_keep_markers
        validate(
            "```md\n<!-- agents:keep:notes -->\n```\n"
            "<!-- agents:keep:notes -->\nok\n<!-- /agents:keep:notes -->\n"
        )
        for bad in (
            "<!-- agents:keep:notes -->\nunclosed\n",
            "<!-- /agents:keep:notes -->\n",
            "<!-- agents:keep:notes -->\n<!-- /agents:keep:other -->\n",
            (
                "<!-- agents:keep:a -->\n<!-- agents:keep:b -->\n"
                "<!-- /agents:keep:b -->\n<!-- /agents:keep:a -->\n"
            ),
            (
                "<!-- agents:keep:a -->\n<!-- /agents:keep:a -->\n"
                "<!-- agents:keep:a -->\n<!-- /agents:keep:a -->\n"
            ),
        ):
            with pytest.raises(ValueError, match="agents:keep"):
                validate(bad, "AGENTS.md")

    @pytest.mark.regression
    def test_scan_keep_markers_ignores_markers_inside_four_backtick_fences(
        self, scripts: dict[str, ModuleType]
    ) -> None:
        """4-backtick fences stay closed only at >=4 backticks; inner markers skip."""
        gen = scripts["agents"]
        doc = (
            "````md\n"
            "```markdown\n"
            "<!-- agents:keep:notes -->\n"
            "decoy inside fence\n"
            "<!-- /agents:keep:notes -->\n"
            "```\n"
            "````\n"
            "<!-- agents:keep:notes -->\n"
            "real body\n"
            "<!-- /agents:keep:notes -->\n"
        )
        assert gen._scan_keep_markers(doc, "AGENTS.md") == {"notes": "real body"}

    @pytest.mark.regression
    def test_ask_tasks_and_security_rules_in_claude_settings(
        self, scripts: dict[str, ModuleType]
    ) -> None:
        """ask_tasks and repo:lock-actions ask; .env.* denies spare .env.example."""
        gen = scripts["agents"]
        tasks = [
            {"name": "self"},
            {"name": "snapshots"},
            {"name": "repo:lock-actions"},
            {"name": "docs:build"},
            {"name": "check"},
        ]
        cfg = gen.claude_settings(
            {},
            [".config/agents.toml"],
            tasks,
            ask_tasks=["self", "docs:"],
        )
        allow = cfg["permissions"]["allow"]
        ask = cfg["permissions"]["ask"]
        deny = cfg["permissions"]["deny"]
        assert "Bash(mise run check *)" in allow
        for asked in ("self", "docs:build", "repo:lock-actions"):
            assert f"Bash(mise run {asked} *)" not in allow
            assert f"Bash(mise run --quiet {asked} *)" not in allow
            assert f"Bash(mise run {asked} *)" in ask
            assert f"Bash(mise run --quiet {asked} *)" in ask
        assert "Bash(mise run snapshots *)" in allow
        assert "Read(./.env.production)" in deny
        assert "Read(**/.env.staging)" in deny
        assert "Read(./.env.example)" not in deny
        assert "Read(**/.env.example)" not in deny

    @pytest.mark.regression
    def test_front_matter_handles_yaml_escaped_single_quote(
        self, scripts: dict[str, ModuleType]
    ) -> None:
        """YAML double-quoted escapes like \\' do not crash _front_matter."""
        text = 'name: run\ndescription: "It\\\'s valid YAML"'
        assert scripts["agents"]._front_matter(text)["description"] == "It's valid YAML"
        assert scripts["verify"]._front_matter(text)["description"] == "It's valid YAML"


class TestTemplateBlocks:
    """hello-agentic:blocks reads and changes the blocks answer."""

    @pytest.mark.smoke
    @pytest.mark.parametrize(
        ("answers", "expected"),
        [
            ("blocks:\n- docs\n- web\nowner: x\n", ["docs", "web"]),
            ("blocks: [docs, 'web']\n", ["docs", "web"]),
            ("blocks: []\n", []),
            ("owner: x\n", []),
        ],
    )
    def test_current_blocks(
        self, scripts: dict[str, ModuleType], answers: str, expected: list[str]
    ) -> None:
        """Both YAML list forms parse."""
        assert scripts["blocks"].current_blocks(answers) == expected

    @pytest.mark.sanity
    def test_next_blocks(self, scripts: dict[str, ModuleType]) -> None:
        """Order is kept, additions append, and core can never be removed."""
        blocks = scripts["blocks"]
        assert blocks.next_blocks(["docs"], ["web", "docs"], []) == ["docs", "web"]
        assert blocks.next_blocks(["docs", "web"], [], ["docs"]) == ["web"]
        with pytest.raises(SystemExit):
            blocks.next_blocks([], [], ["core"])

    @pytest.mark.regression
    def test_blocks_refuses_copier_yml(
        self,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        tmp_path: Path,
    ) -> None:
        """hello-agentic:blocks refuses to run inside the template source repo."""
        (tmp_path / "copier.yml").write_text(
            "_subdirectory: template\n", encoding="utf-8"
        )
        monkeypatch.chdir(tmp_path)
        assert scripts["blocks"].main() == 2
        assert "copier.yml" in capsys.readouterr().err


class TestTemplateInit:
    """hello-agentic:init reads the template source and swaps in a fresh render."""

    @pytest.mark.smoke
    def test_template_source(self, scripts: dict[str, ModuleType]) -> None:
        """Plain and quoted values both read; a missing key stops the task."""
        init = scripts["init"]
        answers = (
            "_commit: v0.1.0\n"
            "_src_path: 'https://github.com/markurtz/hello-agentic'\n"
            "owner: x\n"
        )
        assert init.template_source(answers) == (
            "https://github.com/markurtz/hello-agentic",
            "v0.1.0",
        )
        with pytest.raises(SystemExit):
            init.template_source("owner: x\n")

    @pytest.mark.sanity
    def test_replace_tree(self, scripts: dict[str, ModuleType], tmp_path: Path) -> None:
        """Showcase-only files go, rendered files land, and .git is untouched."""
        repo = tmp_path / "repo"
        render = tmp_path / "render"
        for path, text in {
            "README.md": "showcase\n",
            "src/showcase/__init__.py": "",
            ".git/HEAD": "ref: refs/heads/main\n",
        }.items():
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            (repo / path).write_text(text, encoding="utf-8")
        for path in ("README.md", "src/mine/__init__.py"):
            (render / path).parent.mkdir(parents=True, exist_ok=True)
            (render / path).write_text("mine\n", encoding="utf-8")
        removed = scripts["init"].replace_tree(
            repo, render, ["README.md", "src/showcase/__init__.py"]
        )
        assert removed == ["src/showcase/__init__.py"]
        assert not (repo / "src/showcase").exists()
        assert (repo / "README.md").read_text(encoding="utf-8") == "mine\n"
        assert (repo / "src/mine/__init__.py").is_file()
        assert (repo / ".git/HEAD").is_file()

    @pytest.mark.regression
    def test_main_runs_mise_lock_and_repo_gen(
        self,
        scripts: dict[str, ModuleType],
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """init runs `mise run gen` and `mise lock` with no trailing `repo:gen`."""
        init = scripts["init"]
        (tmp_path / ".copier-answers.yml").write_text(
            "_commit: v0.1.0\n_src_path: https://github.com/markurtz/hello-agentic\n",
            encoding="utf-8",
        )
        calls: list[list[str]] = []
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(init, "_not_fresh", lambda _repo: None)
        monkeypatch.setattr(init, "_tracked", lambda _repo: [])
        monkeypatch.setattr(init, "replace_tree", lambda _r, _src, _t: [])
        monkeypatch.setattr(
            init.subprocess,
            "run",
            lambda cmd, **_kw: calls.append(cmd) or subprocess.CompletedProcess(cmd, 0),
        )
        monkeypatch.delenv("HELLO_AGENTIC_OFFLINE", raising=False)
        assert init.main() == 0
        assert ["mise", "install", "--quiet"] in calls
        assert ["mise", "run", "gen"] in calls
        assert ["mise", "lock", "--quiet"] in calls
        assert ["mise", "run", "--quiet", "repo:gen"] not in calls
        calls.clear()
        monkeypatch.setenv("HELLO_AGENTIC_OFFLINE", "1")
        assert init.main() == 0
        assert ["mise", "install", "--quiet"] not in calls
        assert ["mise", "lock", "--quiet"] not in calls
        assert ["mise", "run", "gen"] in calls
        assert ["mise", "run", "--quiet", "repo:gen"] not in calls

    @pytest.mark.regression
    def test_replace_tree_replaces_directory_with_symlink(
        self, scripts: dict[str, ModuleType], tmp_path: Path
    ) -> None:
        """replace_tree removes an existing directory before copying a symlink."""
        repo = tmp_path / "repo"
        render = tmp_path / "render"
        (repo / ".claude/skills/demo").mkdir(parents=True)
        (repo / ".claude/skills/demo/SKILL.md").write_text("old\n", encoding="utf-8")
        (render / ".claude").mkdir(parents=True)
        (render / ".claude/skills").symlink_to("../.agents/skills")
        removed = scripts["init"].replace_tree(repo, render, [])
        assert removed == []
        assert (repo / ".claude/skills").is_symlink()
        assert (repo / ".claude/skills").readlink() == Path("../.agents/skills")


class TestTemplateStrip:
    """hello-agentic:strip's marker handling."""

    @pytest.fixture
    def strip(self, scripts: dict[str, ModuleType]) -> ModuleType:
        """The strip script, for sizes that ship the demo."""
        if "strip" not in scripts:
            pytest.skip("this size ships no demo code")
        return scripts["strip"]

    @pytest.mark.smoke
    def test_regions_and_lines(self, strip: ModuleType) -> None:
        """Regions and marked lines go; the spacing around a cut is kept."""
        text = (
            "import a\n"
            "import demo  # hello-agentic:demo\n"
            "\n\n"
            "# >>> hello-agentic:demo\n"
            "def demo():\n"
            "    pass\n"
            "# <<< hello-agentic:demo\n"
            "\n\n"
            "def kept():\n"
            "    pass\n"
        )
        assert strip.strip_text(text) == "import a\n\n\ndef kept():\n    pass\n"

    @pytest.mark.sanity
    def test_markdown_and_trailing_region(self, strip: ModuleType) -> None:
        """HTML comment markers work, and a cut at the end leaves one newline."""
        text = (
            "# Title\n\n<!-- >>> hello-agentic:demo -->\nDemo.\n"
            "<!-- <<< hello-agentic:demo -->\n"
        )
        assert strip.strip_text(text) == "# Title\n"
        assert strip.strip_text("a <!-- hello-agentic:demo -->\nb\n") == "b\n"

    @pytest.mark.sanity
    def test_demo_file(self, strip: ModuleType) -> None:
        """Only a marker comment near the top marks a demo file."""
        assert strip.demo_file("# header\n# hello-agentic:demo-file: gone\n")
        assert strip.demo_file("<!-- hello-agentic:demo-file: gone -->\n")
        assert not strip.demo_file('text = "# hello-agentic:demo-file: no"\n')
        assert not strip.demo_file("\n" * 20 + "# hello-agentic:demo-file: too late\n")

    @pytest.mark.regression
    @pytest.mark.parametrize(
        "text", ["# >>> hello-agentic:demo\nx\n", "x\n# <<< hello-agentic:demo\n"]
    )
    def test_unbalanced_markers(self, strip: ModuleType, text: str) -> None:
        """An unclosed or unopened region is an error, not a silent cut."""
        with pytest.raises(ValueError, match="hello-agentic:demo"):
            strip.strip_text(text, "f.py")

    @pytest.mark.regression
    def test_unchanged_text(self, strip: ModuleType) -> None:
        """Text without markers comes back as it was, blank lines included."""
        text = "a\n\n\n"
        assert strip.strip_text(text) == text

    @pytest.mark.regression
    def test_strip_two_pass_atomic_and_refuses_copier_yml(
        self,
        strip: ModuleType,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        tmp_path: Path,
    ) -> None:
        """Unbalanced markers abort before touching files, and copier.yml refuses."""
        (tmp_path / "copier.yml").write_text(
            "_subdirectory: template\n", encoding="utf-8"
        )
        monkeypatch.chdir(tmp_path)
        assert strip.main() == 2
        assert "copier.yml" in capsys.readouterr().err

        repo = tmp_path / "repo"
        repo.mkdir()
        (repo / "a_demo.py").write_text(
            "# hello-agentic:demo-file: demo\n", encoding="utf-8"
        )
        (repo / "b_bad.py").write_text(
            "# >>> hello-agentic:demo\nunclosed\n", encoding="utf-8"
        )
        monkeypatch.chdir(repo)
        monkeypatch.setattr(strip, "_files", lambda _repo: ["a_demo.py", "b_bad.py"])
        monkeypatch.setattr(strip.sys, "argv", ["strip"])
        monkeypatch.delenv("usage_dry_run", raising=False)
        assert strip.main() == 1
        assert (repo / "a_demo.py").is_file()


class TestFormatHook:
    """The format-on-edit hook only touches files inside the repo."""

    @pytest.mark.regression
    def test_rejects_paths_outside_the_repo(
        self, script_render: Path, scripts: dict[str, ModuleType]
    ) -> None:
        """Absolute and ../ paths outside the root are dropped."""
        previous = Path.cwd()
        os.chdir(script_render)
        try:
            event = {"tool_input": {"file_path": "../../etc/passwd"}}
            found = scripts["hook"].edited_paths(event, ["/etc/hosts", "README.md"])
        finally:
            os.chdir(previous)
        assert found == ["README.md"]

    @pytest.mark.sanity
    def test_antigravity_edit_path(
        self, script_render: Path, scripts: dict[str, ModuleType]
    ) -> None:
        """Antigravity edit events name the file in TargetFile or Path."""
        previous = Path.cwd()
        os.chdir(script_render)
        try:
            for key in ("TargetFile", "Path"):
                event = {"toolCall": {"args": {key: "README.md"}}}
                assert scripts["hook"].edited_paths(event, []) == ["README.md"]
        finally:
            os.chdir(previous)

    @pytest.mark.regression
    def test_antigravity_reply(
        self,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        tmp_path: Path,
    ) -> None:
        """With --antigravity the hook answers {} and ignores the flag as a path."""
        hook = scripts["hook"]
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(hook.sys, "stdin", io.StringIO("{}"))
        assert hook.main(["--antigravity"]) == 0
        assert json.loads(capsys.readouterr().out) == {}

    @pytest.mark.regression
    def test_root_from_the_event(
        self,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        """CLAUDE_PROJECT_DIR or the event's cwd picks the repo, not the hook's cwd."""
        hook = scripts["hook"]
        repo = tmp_path / "repo"
        (repo / "docs").mkdir(parents=True)
        (repo / "docs/page.md").write_text("# Page\n", encoding="utf-8")
        subprocess.run(["git", "init", "--quiet", str(repo)], check=True, timeout=60)
        monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
        monkeypatch.chdir(tmp_path)
        root = hook.project_root({"cwd": str(repo / "docs")})
        assert root == repo.resolve()
        assert hook.edited_paths({"file_path": "docs/page.md"}, [], root) == [
            "docs/page.md"
        ]
        monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(repo))
        assert hook.project_root({}) == repo.resolve()

    @pytest.mark.regression
    def test_extra_path_keys_non_dict_writes_and_timeout(
        self,
        script_render: Path,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """Extra path keys extract, non-dict writes() is False, timeouts exit 0."""
        hook = scripts["hook"]
        assert hook.writes("not-a-dict") is False
        for key in ("filePath", "notebook_path", "target_file"):
            assert hook.edited_paths(
                {"tool_input": {key: "README.md"}}, [], script_render
            ) == ["README.md"]

        def raise_timeout(*_args: Any, **_kwargs: Any) -> Any:
            raise subprocess.TimeoutExpired(cmd=["mise"], timeout=60)

        monkeypatch.chdir(script_render)
        monkeypatch.setattr(hook.subprocess, "run", raise_timeout)
        monkeypatch.setattr(
            hook.sys,
            "stdin",
            io.StringIO(
                json.dumps(
                    {"tool_name": "Edit", "tool_input": {"file_path": "README.md"}}
                )
            ),
        )
        assert hook.main(["--antigravity"]) == 0
        captured = capsys.readouterr()
        assert json.loads(captured.out) == {}
        assert "format-edited:" in captured.err

    @pytest.mark.regression
    def test_cyclic_symlink_is_skipped_cleanly(
        self,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        tmp_path: Path,
    ) -> None:
        """Cyclic symlinks are skipped cleanly without crashing."""
        hook = scripts["hook"]
        repo = tmp_path / "repo"
        repo.mkdir()
        (repo / "cyc_a.py").symlink_to("cyc_b.py")
        (repo / "cyc_b.py").symlink_to("cyc_a.py")
        subprocess.run(["git", "init", "--quiet", str(repo)], check=True, timeout=60)
        monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
        monkeypatch.chdir(repo)
        event = {
            "cwd": str(repo),
            "tool_name": "Edit",
            "tool_input": {"file_path": "cyc_a.py"},
        }
        assert hook.edited_paths(event, [], repo) == []
        monkeypatch.setattr(hook.sys, "stdin", io.StringIO(json.dumps(event)))
        assert hook.main(["--antigravity"]) == 0
        captured = capsys.readouterr()
        assert json.loads(captured.out) == {}
        assert captured.err == ""


class TestStopHook:
    """The check-before-stop hook answers each provider in its own format."""

    @pytest.fixture
    def failing(
        self,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> ModuleType:
        """The hook in a scratch repo's subfolder, with check:fast failing."""
        stop = scripts["stop"]
        subprocess.run(
            ["git", "init", "--quiet", str(tmp_path)], check=True, timeout=60
        )
        (tmp_path / ".agents").mkdir()
        monkeypatch.chdir(tmp_path / ".agents")
        result = subprocess.CompletedProcess([], 1, stdout="lint failed\n", stderr="")
        real_run = subprocess.run
        calls: list[dict[str, Any]] = []

        def fake_run(cmd: list[str], **kwargs: Any) -> Any:
            if cmd[0] == "git":
                return real_run(cmd, **kwargs)
            calls.append({"cmd": cmd, **kwargs})
            return result

        monkeypatch.setattr(stop.subprocess, "run", fake_run)
        monkeypatch.setattr(stop.sys, "stdin", io.StringIO("{}"))
        setattr(stop, "calls", calls)  # noqa: B010 (the tests read it back)
        return stop

    @pytest.mark.smoke
    def test_claude_gets_a_system_message(
        self, failing: ModuleType, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Claude and Codex get the output as a systemMessage, and may stop."""
        assert failing.main([]) == 0
        assert "lint failed" in json.loads(capsys.readouterr().out)["systemMessage"]

    @pytest.mark.sanity
    def test_claude_loop_guard(
        self,
        failing: ModuleType,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """A Claude event with stop_hook_active skips the checks."""
        monkeypatch.setattr(
            failing.sys, "stdin", io.StringIO('{"stop_hook_active": true}')
        )
        assert failing.main([]) == 0
        assert failing.calls == []
        assert capsys.readouterr().out == ""

    @pytest.mark.sanity
    def test_cursor_reads_stderr(
        self, failing: ModuleType, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Cursor gets the output on stderr and no follow-up, so it never loops."""
        assert failing.main(["--cursor"]) == 0
        captured = capsys.readouterr()
        assert "lint failed" in captured.err
        assert captured.out == ""

    @pytest.mark.regression
    def test_antigravity_always_stops(
        self, failing: ModuleType, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Antigravity is told to stop, with the failure as the reason."""
        for _ in range(3):
            assert failing.main(["--antigravity"]) == 0
            reply = json.loads(capsys.readouterr().out)
            assert reply["decision"] == "stop"
            assert "lint failed" in reply["reason"]

    @pytest.mark.regression
    def test_checks_run_at_the_root(self, failing: ModuleType) -> None:
        """A hook started in .agents/ still runs check:fast at the repo root."""
        failing.main([])
        assert Path(failing.calls[0]["cwd"]).resolve() == Path.cwd().parent.resolve()

    @pytest.mark.sanity
    @pytest.mark.parametrize(
        "event",
        [
            {"status": "aborted"},
            {"status": "error"},
            {"terminationReason": "error"},
            {"continuationActive": True},
            {"terminationReason": "MAX_INVOCATIONS"},
            {"terminationReason": "TERMINAL_CUSTOM_HOOK"},
            {"terminationReason": "INJECTED_RESPONSE"},
        ],
    )
    def test_interrupted_runs_skip(
        self,
        failing: ModuleType,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        event: dict[str, Any],
    ) -> None:
        """Cancelled, failed, or continuing runs stop without running checks."""
        monkeypatch.setattr(failing.sys, "stdin", io.StringIO(json.dumps(event)))
        assert failing.main(["--antigravity"]) == 0
        assert failing.calls == []
        assert json.loads(capsys.readouterr().out) == {"decision": "stop"}

    @pytest.mark.regression
    def test_copilot_agent_stop_blocks_once(
        self,
        failing: ModuleType,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """Copilot agentStop emits block once on failure, and {} when retrying."""
        assert failing.main(["--copilot"]) == 0
        reply = json.loads(capsys.readouterr().out)
        assert reply["decision"] == "block"
        assert "lint failed" in reply["reason"]
        for key in ("stop_hook_active", "stopHookActive"):
            failing.calls.clear()
            monkeypatch.setattr(
                failing.sys, "stdin", io.StringIO(json.dumps({key: True}))
            )
            assert failing.main(["--copilot"]) == 0
            assert failing.calls == []
            assert json.loads(capsys.readouterr().out) == {}

    @pytest.mark.regression
    def test_root_precedence_and_timeout_handling(
        self,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        tmp_path: Path,
    ) -> None:
        """_root honors CLAUDE_PROJECT_DIR then event cwd; timeouts report safely."""
        stop = scripts["stop"]
        repo = tmp_path / "repo"
        (repo / "sub").mkdir(parents=True)
        subprocess.run(["git", "init", "--quiet", str(repo)], check=True, timeout=60)
        monkeypatch.chdir(tmp_path)
        monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
        assert stop._root({"cwd": str(repo / "sub")}).resolve() == repo.resolve()
        monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(repo))
        assert stop._root({}).resolve() == repo.resolve()

        real_run = subprocess.run

        def fake_run(cmd: list[str], **kwargs: Any) -> Any:
            if cmd[0] == "git":
                return real_run(cmd, **kwargs)
            raise subprocess.TimeoutExpired(cmd=cmd, timeout=300)

        monkeypatch.setattr(stop.subprocess, "run", fake_run)
        monkeypatch.setattr(stop.sys, "stdin", io.StringIO("{}"))
        assert stop.main([]) == 0
        msg = json.loads(capsys.readouterr().out)["systemMessage"]
        assert "could not finish" in msg


class TestAntigravityFiles:
    """agents:gen writes per-provider hooks and MCP servers in each provider's shape."""

    @pytest.mark.sanity
    def test_hooks_by_name_then_event(self, scripts: dict[str, ModuleType]) -> None:
        """Each hook is keyed by name, then event, and runs the shared scripts."""
        config = scripts["agents"].antigravity_hook_config(
            {
                "setup_on_start": True,
                "format_on_edit": True,
                "guard": True,
                "check_before_stop": True,
            }
        )
        assert set(config) == {
            "setup-on-start",
            "guard",
            "format-on-edit",
            "check-before-stop",
        }
        edit = config["format-on-edit"]["PostToolUse"][0]
        assert "replace_file_content" in edit["matcher"]
        assert "write_file" in edit["matcher"]
        assert "edit_file" in edit["matcher"]
        guard = config["guard"]["PreToolUse"][0]
        assert "write_file" in guard["matcher"]
        assert "edit_file" in guard["matcher"]
        assert edit["hooks"][0]["command"].startswith("mise run --quiet agents:hook ")
        assert scripts["agents"].PROVIDER_SUPPORT["antigravity"][0] == "verified"
        # SessionStart and Stop take flat handler lists, without matcher groups.
        stop = config["check-before-stop"]["Stop"][0]
        assert stop["command"].endswith("agents:hook check-before-stop --antigravity")
        assert "matcher" not in config["setup-on-start"]["SessionStart"][0]
        assert scripts["agents"].antigravity_hook_config({}) == {}

    @pytest.mark.regression
    def test_remote_servers_use_url_and_strip_type(
        self, scripts: dict[str, ModuleType]
    ) -> None:
        """Antigravity keeps primary url (no serverUrl) and strips type."""
        servers = {
            "docs": {"type": "http", "url": "https://example.com/mcp"},
            "local": {"command": "x"},
        }
        assert scripts["agents"].antigravity_servers(servers) == {
            "docs": {"url": "https://example.com/mcp"},
            "local": {"command": "x"},
        }

    @pytest.mark.regression
    def test_gemini_and_codex_mcp_projections(
        self, scripts: dict[str, ModuleType]
    ) -> None:
        """Gemini maps url to httpUrl without type; Codex strips type."""
        servers = {
            "docs": {
                "type": "http",
                "url": "https://example.com/mcp",
                "headers": {"Authorization": "Bearer ${TOK}"},
            },
            "local": {"type": "stdio", "command": "uvx", "args": ["pkg==1.0.0"]},
        }
        gemini = scripts["agents"].gemini_servers(servers)
        assert gemini["docs"] == {
            "httpUrl": "https://example.com/mcp",
            "headers": {"Authorization": "Bearer ${TOK}"},
        }
        assert "type" not in gemini["local"]
        codex_text = scripts["agents"].codex_config("x", servers)
        parsed = tomllib.loads(codex_text)["mcp_servers"]
        assert parsed["docs"]["url"] == "https://example.com/mcp"
        assert "type" not in parsed["docs"]
        assert "type" not in parsed["local"]

    @pytest.mark.regression
    def test_copilot_agent_stop_hook(self, scripts: dict[str, ModuleType]) -> None:
        """Copilot wires agentStop only when check_before_stop is enabled."""
        base = scripts["agents"].copilot_hook_config(
            {"guard": True, "format_on_edit": True, "check_before_stop": False}
        )["hooks"]
        assert set(base) == {"preToolUse", "postToolUse"}
        full = scripts["agents"].copilot_hook_config(
            {"guard": True, "format_on_edit": True, "check_before_stop": True}
        )["hooks"]
        assert set(full) == {"preToolUse", "postToolUse", "agentStop"}
        assert full["agentStop"][0]["bash"].endswith("check-before-stop --copilot")

    @pytest.mark.regression
    def test_codex_tables_are_toml(self, scripts: dict[str, ModuleType]) -> None:
        """Codex MCP servers with table values parse as TOML."""
        text = scripts["agents"].codex_config(
            "x", {"s": {"command": "c", "env": {"A": "1"}, "args": ["-v"]}}
        )
        assert tomllib.loads(text)["mcp_servers"]["s"]["env"] == {"A": "1"}


class TestVerifyBudget:
    """agents:verify enforces budgets, hardened MCP rules, and optional agnix."""

    @pytest.mark.regression
    def test_max_file_bytes_rejects_oversized_root(
        self,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        """Fail check_budget when AGENTS.md exceeds 24,000 bytes."""
        verify = scripts["verify"]
        (tmp_path / "AGENTS.md").write_text("x" * 24_001 + "\n", encoding="utf-8")
        monkeypatch.setattr(verify, "ROOT", tmp_path)
        problems = verify.check_budget()
        assert len(problems) == 1
        assert "24000" in problems[0]

    @pytest.mark.regression
    def test_check_mcp_flags_and_cleartext_http(
        self,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        """check_mcp catches flag-prefixed unpinned packages and non-local http://."""
        verify = scripts["verify"]
        (tmp_path / ".config").mkdir()
        (tmp_path / ".config/agents.toml").write_text(
            "[mcp.servers.bad_uvx]\n"
            'command = "uvx"\n'
            'args = ["--from", "mcp-server-fetch", "mcp-server-fetch"]\n'
            "[mcp.servers.bad_npx]\n"
            'command = "npx"\n'
            'args = ["-p", "unpinned-pkg", "run"]\n'
            "[mcp.servers.bad_http]\n"
            'type = "http"\n'
            'url = "http://example.com/mcp"\n'
            "[mcp.servers.good_uvx]\n"
            'command = "uvx"\n'
            'args = ["--from", "mcp-server-fetch==2026.11.18", "mcp-server-fetch"]\n'
            "[mcp.servers.good_npx]\n"
            'command = "npx"\n'
            'args = ["-p", "@scope/mcp@1.2.3", "run"]\n'
            "[mcp.servers.good_local]\n"
            'type = "http"\n'
            'url = "http://127.0.0.1:8080/mcp"\n'
            "[mcp.servers.good_https]\n"
            'type = "http"\n'
            'url = "https://mcp.context7.com/mcp"\n',
            encoding="utf-8",
        )
        monkeypatch.setattr(verify, "ROOT", tmp_path)
        problems = verify.check_mcp()
        joined = "\n".join(problems)
        assert len(problems) == 3
        assert "bad_uvx" in joined
        assert "bad_npx" in joined
        assert "bad_http" in joined

    @pytest.mark.regression
    def test_check_mcp_strict_semver_and_flag_variants(
        self,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        """check_mcp rejects @next, wildcards, ranges, URLs, and flag bypasses."""
        verify = scripts["verify"]
        (tmp_path / ".config").mkdir()
        (tmp_path / ".config/agents.toml").write_text(
            "[mcp.servers.next_tag]\n"
            'command = "npx"\nargs = ["-y", "pkg@next"]\n'
            "[mcp.servers.caret_range]\n"
            'command = "npx"\nargs = ["pkg@^1.2.3"]\n'
            "[mcp.servers.attached_p]\n"
            'command = "npx"\nargs = ["-ppkg", "run"]\n'
            "[mcp.servers.empty_npx]\n"
            'command = "npx"\nargs = ["-y"]\n'
            "[mcp.servers.py_wildcard]\n"
            'command = "uvx"\nargs = ["pkg==1.*"]\n'
            "[mcp.servers.py_url]\n"
            'command = "uvx"\nargs = ["pkg@https://example.com/1.tgz"]\n'
            "[mcp.servers.py_spec_eq]\n"
            'command = "uvx"\nargs = ["--spec=unpinned", "run"]\n'
            "[mcp.servers.py_with_comma]\n"
            'command = "uvx"\nargs = ["--with", "good==1.0,bad", "main==1.0"]\n'
            "[mcp.servers.py_flag_shift]\n"
            'command = "uvx"\nargs = ["--python", "3.12", "unpinned"]\n'
            "[mcp.servers.good_node_eq]\n"
            'command = "npx"\nargs = ["--package=@scope/pkg@1.2.3-rc.1", "run"]\n'
            "[mcp.servers.good_py_eq]\n"
            'command = "uvx"\n'
            'args = ["--python", "3.12", "--with=dep==2.0.0", "main==1.0.0"]\n',
            encoding="utf-8",
        )
        monkeypatch.setattr(verify, "ROOT", tmp_path)
        problems = verify.check_mcp()
        joined = "\n".join(problems)
        for bad in (
            "next_tag",
            "caret_range",
            "attached_p",
            "empty_npx",
            "py_wildcard",
            "py_url",
            "py_spec_eq",
            "py_with_comma",
            "py_flag_shift",
        ):
            assert bad in joined, bad
        assert "good_node_eq" not in joined
        assert "good_py_eq" not in joined

    @pytest.mark.regression
    def test_check_verbs_uses_relative_skipped_under_target_parent(
        self,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        """A checkout under a 'target' parent dir is not skipped by check_verbs."""
        verify = scripts["verify"]
        checkout = tmp_path / "target/repo"
        (checkout / "packages/pkg").mkdir(parents=True)
        (checkout / "AGENTS.md").write_text("# Root\n", encoding="utf-8")
        (checkout / "packages/pkg/AGENTS.md").write_text(
            "| `mise run pkg:missing` | Missing |\n", encoding="utf-8"
        )
        monkeypatch.setattr(verify, "ROOT", checkout)
        monkeypatch.setattr(
            verify, "capture", lambda _cmd: json.dumps([{"name": "check"}])
        )
        problems = verify.check_verbs()
        assert any("pkg:missing" in p for p in problems)

    @pytest.mark.regression
    def test_check_agnix_runs_only_when_installed(
        self,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        """check_agnix skips when agnix is absent and reports non-zero exit."""
        verify = scripts["verify"]
        monkeypatch.setattr(verify, "ROOT", tmp_path)
        monkeypatch.setattr(verify.shutil, "which", lambda _name: None)
        assert verify.check_agnix() == []
        monkeypatch.setattr(verify.shutil, "which", lambda _name: "/usr/bin/agnix")
        monkeypatch.setattr(
            verify, "run", lambda _cmd: subprocess.CompletedProcess([], 1)
        )
        problems = verify.check_agnix()
        assert len(problems) == 1
        assert "agnix" in problems[0]

    @pytest.mark.regression
    @pytest.mark.parametrize(
        ("relpath", "codepoint"),
        [
            (".github/instructions/test.md", "\u061c"),
            (".github/agents/test.md", "\u206a"),
            (".agents/skills/test.md", "\U000e0100"),
            ("AGENTS.md", "\ufe0f"),
            ("pkg/AGENTS.override.md", "\u3164"),
            (".github/workflows/copilot-setup-steps.yml", "\u034f"),
        ],
    )
    def test_check_hidden_blocks_extended_unicode_and_github_surfaces(
        self,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
        relpath: str,
        codepoint: str,
    ) -> None:
        """check_hidden catches Variation Selectors, fillers, and Copilot setup."""
        verify = scripts["verify"]
        target = tmp_path / relpath
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f"Normal text {codepoint} hidden\n", encoding="utf-8")
        if relpath != "AGENTS.md":
            (tmp_path / "AGENTS.md").write_text("Plain ASCII text\n", encoding="utf-8")
        monkeypatch.setattr(verify, "ROOT", tmp_path)
        problems = verify.check_hidden()
        assert len(problems) == 1
        assert f"U+{ord(codepoint):04X}" in problems[0]

    @pytest.mark.regression
    def test_files_only_skips_setup_verbs_and_currency(
        self,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        """--files-only runs check_files() without setup, verbs, or currency."""
        verify = scripts["verify"]
        (tmp_path / ".config").mkdir()
        (tmp_path / ".config/agents.toml").write_text(
            "[mcp.servers]\n", encoding="utf-8"
        )
        (tmp_path / "AGENTS.md").write_text("# Agents\n", encoding="utf-8")
        (tmp_path / ".agents/skills").mkdir(parents=True)
        monkeypatch.setattr(verify, "ROOT", tmp_path)
        monkeypatch.setattr(
            verify,
            "check_setup",
            lambda: (_ for _ in ()).throw(AssertionError("setup called")),
        )
        monkeypatch.setattr(
            verify,
            "check_verbs",
            lambda: (_ for _ in ()).throw(AssertionError("verbs called")),
        )
        monkeypatch.setattr(
            verify,
            "check_currency",
            lambda: (_ for _ in ()).throw(AssertionError("currency called")),
        )
        monkeypatch.setattr(verify.shutil, "which", lambda _name: None)
        monkeypatch.setattr(verify.sys, "argv", ["verify", "--files-only"])
        assert verify.main() == 0

    @pytest.mark.regression
    def test_setup_commands_parses_contributing_and_skips_check(
        self,
        scripts: dict[str, ModuleType],
        tmp_path: Path,
    ) -> None:
        """setup_commands parses Get Set Up, skips mise run check, and falls back."""
        verify = scripts["verify"]
        contributing = tmp_path / "CONTRIBUTING.md"
        assert verify.setup_commands(contributing) == [["mise", "run", "setup"]]
        contributing.write_text(
            "## Get Set Up\n\n"
            "```bash\n"
            "mise trust && mise run setup  # installs tools\n"
            "mise run check\n"
            "```\n",
            encoding="utf-8",
        )
        assert verify.setup_commands(contributing) == [
            ["mise", "trust"],
            ["mise", "run", "setup"],
        ]

    @pytest.mark.regression
    def test_check_budget_enforces_lines_and_chain_cap(
        self,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        """check_budget rejects >MAX_LINES files and root+package chains >MAX_CHAIN."""
        verify = scripts["verify"]
        (tmp_path / "AGENTS.md").write_text(("line\n" * 201), encoding="utf-8")
        pkg = tmp_path / "packages/pkg"
        pkg.mkdir(parents=True)
        (pkg / "AGENTS.md").write_text("y" * 32_000 + "\n", encoding="utf-8")
        monkeypatch.setattr(verify, "ROOT", tmp_path)
        joined = "\n".join(verify.check_budget())
        assert "AGENTS.md has 201 lines" in joined
        assert "24000" in joined
        assert "32768" in joined

    @pytest.mark.regression
    def test_check_skills_validates_frontmatter_and_name_syntax(
        self,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        """check_skills enforces agentskills.io name syntax and folder match."""
        verify = scripts["verify"]
        skills = tmp_path / ".agents/skills"
        for folder, frontmatter in [
            ("good-skill", "name: good-skill\ndescription: Valid skill description"),
            ("Bad_Name", "name: Bad_Name\ndescription: Invalid chars"),
            ("mismatch", "name: other\ndescription: Mismatch"),
            ("empty-desc", "name: empty-desc\ndescription: ''"),
        ]:
            d = skills / folder
            d.mkdir(parents=True)
            (d / "SKILL.md").write_text(
                f"---\n{frontmatter}\n---\nBody\n", encoding="utf-8"
            )
        monkeypatch.setattr(verify, "ROOT", tmp_path)
        joined = "\n".join(verify.check_skills())
        assert "good-skill" not in joined
        assert "Bad_Name" in joined
        assert "mismatch" in joined
        assert "empty-desc" in joined

    @pytest.mark.regression
    def test_cloud_bootstrap_rustup_tls_and_cursor_env(
        self,
        script_render: Path,
        scripts: dict[str, ModuleType],
    ) -> None:
        """cloud.md, AGENTS.md, and Cursor/Claude outputs match T18-T20 parity."""
        agents_mod = scripts["agents"]
        src = agents_mod.Sources(
            agents=agents_mod._toml(script_render / ".config/agents.toml"),
            blocks=agents_mod._toml(script_render / ".config/blocks.toml"),
            tasks=[],
            env_keys=[],
            skills=[],
            keep=dict(agents_mod.KEEP_DEFAULTS),
        )
        built = agents_mod.build(src)
        agents_text = str(built["AGENTS.md"])
        assert "--proto '=https' --tlsv1.2 -fsSL https://mise.run" in agents_text
        assert "good first issue" in agents_text
        if "rust" in src.blocks:
            assert "rustup" in agents_text
        cloud_text = agents_mod.cloud_page(src)
        assert "--proto '=https' --tlsv1.2 -fsSL https://mise.run" in cloud_text
        providers = src.agents.get("providers", {})
        if providers.get("copilot"):
            assert "Cloud sandboxes honor repo/org firewall rules" in cloud_text
            assert "Settings -> Copilot -> MCP servers" in cloud_text
            assert "Settings -> Secrets and variables -> Agents" in cloud_text
        if providers.get("cursor"):
            cursor_env = str(built[".cursor/environment.json"])
            assert "command -v mise" in cursor_env
            assert "--proto '=https' --tlsv1.2 -fsSL" in cursor_env
        if providers.get("claude"):
            claude_cfg = json.loads(str(built[".claude/settings.json"]))
            assert claude_cfg["attribution"] == {"commit": "", "pr": ""}


class TestReadmeAndMetadata:
    """_readme, _metadata, and _community M2B-1 regressions on fresh renders."""

    @pytest.mark.regression
    def test_readme_splice_commonmark_fences_and_publish_problems(
        self, scripts: dict[str, ModuleType]
    ) -> None:
        """splice() and publish_problems() honor CommonMark fence lengths."""
        readme = scripts["readme"]
        doc = (
            "````markdown\n"
            "```md\n"
            "<!-- >>> hello-agentic:badges -->\n"
            "decoy inside nested fence\n"
            "<!-- <<< hello-agentic:badges -->\n"
            "```\n"
            "````\n"
            "Inline ```not-a-fence``` sample.\n"
            "<!-- >>> hello-agentic:badges -->\n"
            "old\n"
            "<!-- <<< hello-agentic:badges -->\n"
        )
        spliced = readme.splice(doc, {"badges": "new"})
        assert "decoy inside nested fence" in spliced
        assert (
            "<!-- >>> hello-agentic:badges -->\nnew\n<!-- <<< hello-agentic:badges -->"
            in spliced
        )
        assert spliced.count("decoy inside nested fence") == 1
        assert (
            readme.publish_problems("````md\n```\n[relative](local.md)\n```\n````\n")
            == []
        )
        assert readme.publish_problems("```mermaid title=x\ngraph TD\n```\n")

    @pytest.mark.regression
    def test_readme_html_escaping_and_bad_cff_json(
        self, scripts: dict[str, ModuleType]
    ) -> None:
        """header, badges, and links HTML-escape fields; _cff handles bad JSON."""
        readme = scripts["readme"]
        project = readme.Project(
            name='Acme & "<Tools>"',
            repo="https://github.com/acme/tools",
            docs="https://acme.github.io/tools",
            tagline="A <fast> & 'safe' tool",
            size="general",
            primary="python",
            status="",
            bestpractices_id="",
            logo_light="assets/logo&light.svg",
            logo_dark="",
            publish=(),
            pypi_index="pypi",
            packages=(),
            files=frozenset(),
            ci_workflow="main.yml",
            extra_badges=(
                ("package", 'A"B', "https://img?a=1&b=2", 'https://link?x="1"'),
            ),
            requirements=(),
            discussions=False,
            private_reporting=False,
        )
        hdr = readme.header(project)
        assert 'alt="Acme &amp; &quot;&lt;Tools&gt;&quot;"' in hdr
        assert "A &lt;fast&gt; &amp; 'safe' tool" in hdr
        assert "logo&amp;light.svg" in hdr
        bdg = readme.badges(project)
        assert 'alt="A&quot;B"' in bdg
        assert "https://img?a=1&amp;b=2" in bdg
        assert "https://link?x=&quot;1&quot;" in bdg
        lnk = readme.links(project)
        assert '<a href="https://acme.github.io/tools">Documentation</a>' in lnk
        bad_cff = (
            'title: "Demo"\n'
            "preferred-citation: {not-valid-json\n"
            "  authors: [not-valid-json\n"
        )
        assert readme._cff(bad_cff)["title"] == "Demo"

    @pytest.mark.regression
    def test_metadata_publiccode_platforms_and_yaml_quoting(
        self, scripts: dict[str, ModuleType], tmp_path: Path
    ) -> None:
        """publiccode keeps desktop platforms with apps/web; _value parses escapes."""
        meta = scripts["metadata"]
        readme = scripts["readme"]
        (tmp_path / "apps/web").mkdir(parents=True)
        project = readme.Project(
            name="demo",
            repo="https://github.com/acme/demo",
            docs="",
            tagline="Demo",
            size="web",
            primary="web",
            status="",
            bestpractices_id="",
            logo_light="",
            logo_dark="",
            publish=(),
            pypi_index="pypi",
            packages=(),
            files=frozenset(),
            ci_workflow="main.yml",
            extra_badges=(),
            requirements=(),
            discussions=False,
            private_reporting=False,
        )
        assert (
            'platforms:\n  - "web"\n  - "linux"\n  - "mac"\n  - "windows"'
            in meta.publiccode(project, None, {}, tmp_path)
        )
        assert meta._scalar(None) == "null"
        assert meta._value('"It\\\'s \\\\ fine"') == "It's \\ fine"
        assert meta._value("'It''s here'") == "It's here"

    @pytest.mark.regression
    def test_community_owner_unicode_digit_and_cell_newlines(
        self, scripts: dict[str, ModuleType]
    ) -> None:
        """owner(), reviewed_date(), and validate() reject non-ASCII digits."""
        comm = scripts["community"]
        for bad_year in ("²", "٢٠٢٦"):
            c = comm.Community(
                name="demo",
                repo="https://github.com/acme/demo",
                config={
                    "maintainers": [{"github": "ada", "areas": ["all"]}],
                    "security": {"reviewed": bad_year},
                },
                agents={},
                blocks={},
                stale={},
            )
            assert "next review due" not in comm.owner(c)
            assert comm.reviewed_date(c, previous="2025-01-01") == "2025-01-01"
            with pytest.raises(ValueError, match="must be a year"):
                comm.validate(c)
        assert "ada" in comm.maintainers_table(c)
        assert comm._cell("a | b\nc\r\nd") == "a \\| b c d"

    @pytest.mark.regression
    def test_readme_latest_links_cff_escapes_and_api_ghcr(
        self, scripts: dict[str, ModuleType], tmp_path: Path
    ) -> None:
        """HIGH-08, MED-36 ghcr-api, and M3D Caveat #2 regressions on _readme."""
        readme = scripts["readme"]
        project = readme.Project(
            name="Demo",
            repo="https://github.com/acme/demo",
            docs="https://docs.example.com",
            tagline="Demo",
            size="polyglot",
            primary="python",
            status="",
            bestpractices_id="",
            logo_light="",
            logo_dark="",
            publish=("ghcr",),
            pypi_index="pypi",
            packages=(
                readme.Package("demo", ".", "pypi", "python"),
                readme.Package("demo-api", "apps/api", "", "python"),
            ),
            files=frozenset(
                {
                    "zensical.toml",
                    "mike",
                    "examples",
                    "ROADMAP.md",
                    "llms.txt",
                    "apps/api/Dockerfile",
                }
            ),
            ci_workflow="main.yml",
            extra_badges=(),
            requirements=(),
            discussions=False,
            private_reporting=False,
        )
        assert "https://docs.example.com/latest/project/roadmap/" in readme.links(
            project
        )
        docs_text = readme.docs(project)
        assert "https://docs.example.com/latest/concepts/" in docs_text
        assert "https://docs.example.com/latest/examples/" in docs_text
        assert "https://docs.example.com/latest/llms.txt" in docs_text
        assert (
            "docker run --rm -p 8000:8000 ghcr.io/acme/demo-api:latest"
            in readme.install(project, tmp_path)
        )
        assert (
            "[GHCR](https://github.com/acme/demo/pkgs/container/demo-api)"
            in readme.packages_table(project)
        )
        cff = readme._cff(
            'title: "Demo"\n'
            "preferred-citation:\n"
            '  type: "article"\n'
            '  title: "A \\u0026 \\"B\\""\n'
            "  keywords:\n"
            '    - "k"\n'
            "  authors:\n"
            '    - family-names: "O\\u0027Connor"\n'
            '      given-names: "Ada"\n'
            "      affiliations:\n"
            '        - "Inst"\n'
        )
        assert cff["preferred-citation"]["title"] == 'A & "B"'
        assert cff["preferred-citation"]["authors"] == ["O'Connor, Ada"]


class TestExamplesRunner:
    """examples/_examples.py M2B-1 regressions."""

    @pytest.mark.regression
    def test_workspace_detection_missing_wheel_unknown_surface_and_matches(
        self,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        tmp_path: Path,
    ) -> None:
        """Verify workspace check, missing wheel, --surface check, and _matches."""
        ex = scripts["examples"]._examples
        (tmp_path / "pyproject.toml").write_text(
            '[project]\nname = "x"\n[tool.uv.workspace]\nmembers = ["apps/api"]\n',
            encoding="utf-8",
        )
        assert ex._is_uv_workspace(tmp_path) is True
        assert ex._is_uv_workspace(tmp_path / "missing") is False

        with pytest.raises(FileNotFoundError, match="PYTHON_WHEEL"):
            ex._install_wheel({"PYTHON_WHEEL": str(tmp_path / "nope.whl")})

        monkeypatch.setattr(ex, "ROOT", tmp_path)
        monkeypatch.setattr(ex, "load", list)
        monkeypatch.setattr(ex, "problems", lambda _e: [])
        (tmp_path / "examples").mkdir()
        (tmp_path / "examples/manifest.toml").write_text("", encoding="utf-8")
        assert ex.main(["--surface", "bogus"], all_examples=True) == 1
        assert "unknown surface" in capsys.readouterr().err

        actual = [f"line-{i}" for i in range(1500)]
        expected = ["line-0", "...", "line-750", "...", "line-1499"]
        assert ex._matches(expected, actual) is True
        assert ex._matches(["line-0", "...", "missing"], actual) is False


class TestDocsGen:
    """docs:gen M2B-1 regressions."""

    @pytest.mark.regression
    def test_workspace_crate_description_and_custom_example_path(
        self,
        scripts: dict[str, ModuleType],
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        """rust_page reads workspace description and examples_pages honors path."""
        docs_gen = scripts["docs_gen"]
        (tmp_path / "Cargo.toml").write_text(
            '[workspace]\nmembers = ["crates/core"]\n'
            '[workspace.package]\ndescription = "Shared workspace crate"\n',
            encoding="utf-8",
        )
        (tmp_path / "crates/core").mkdir(parents=True)
        (tmp_path / "crates/core/Cargo.toml").write_text(
            '[package]\nname = "demo-core"\ndescription = { workspace = true }\n',
            encoding="utf-8",
        )
        (tmp_path / "examples").mkdir()
        (tmp_path / "examples/manifest.toml").write_text(
            '[example.custom]\ntitle = "Custom"\nsummary = "Custom path"\n'
            'path = "samples/custom"\nsurfaces = ["python"]\n',
            encoding="utf-8",
        )
        (tmp_path / "samples/custom").mkdir(parents=True)
        (tmp_path / "samples/custom/README.md").write_text(
            "# Custom\n\nBody.\n", encoding="utf-8"
        )
        (tmp_path / "samples/custom/main.py").write_text(
            "print('ok')\n", encoding="utf-8"
        )

        monkeypatch.setattr(docs_gen, "ROOT", tmp_path)
        monkeypatch.setattr(docs_gen, "DOCS", tmp_path / "docs")
        assert "Shared workspace crate" in docs_gen.rust_page()
        pages = docs_gen.examples_pages()
        assert "examples/custom.md" in pages
        assert "print('ok')" in pages["examples/custom.md"]
        assert "/tree/" in pages["examples/custom.md"]
        assert "samples/custom" in pages["examples/custom.md"]


class TestCoreSecurity:
    """core:security SARIF mode and ARG_MAX regressions (PLANS-D3, MED-28)."""

    def _setup_repo(
        self, tmp_path: Path, script_render: Path, *, zizmor_findings: bool
    ) -> tuple[Path, Path, Path]:
        repo = tmp_path / "repo"
        repo.mkdir()
        (repo / ".config/mise/tasks/core").mkdir(parents=True)
        (repo / ".github/workflows").mkdir(parents=True)
        (repo / ".github/workflows/ci.yml").write_text("name: ci\n", encoding="utf-8")
        for name in ("gitleaks.toml", "osv-scanner.toml", "trivy.yaml", "zizmor.yml"):
            (repo / ".config" / name).write_text("", encoding="utf-8")
        for task_name in ("_lib.sh", "security"):
            src = script_render / ".config/mise/tasks/core" / task_name
            dst = repo / ".config/mise/tasks/core" / task_name
            dst.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
            dst.chmod(0o755)
        subprocess.run(["git", "init", "--quiet", str(repo)], check=True, timeout=60)
        subprocess.run(
            ["git", "-C", str(repo), "config", "user.name", "Test"],
            check=True,
            timeout=60,
        )
        subprocess.run(
            ["git", "-C", str(repo), "config", "user.email", "test@example.com"],
            check=True,
            timeout=60,
        )
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True, timeout=60)
        subprocess.run(
            ["git", "-C", str(repo), "commit", "--quiet", "--no-verify", "-m", "init"],
            check=True,
            timeout=60,
        )

        bin_dir = tmp_path / "bin"
        bin_dir.mkdir()
        (bin_dir / "gitleaks").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        mise_stub = (
            "import json; "
            'print(json.dumps({"vulnerabilities": [], "pad": "x" * 600000}))'
        )
        (bin_dir / "mise").write_text(
            f"#!/bin/sh\npython3 -c '{mise_stub}'\n",
            encoding="utf-8",
        )
        (bin_dir / "osv-scanner").write_text(
            '#!/bin/sh\nprintf \'{"version":"2.1.0","runs":[{"results":[]}]}\\n\'\n',
            encoding="utf-8",
        )
        trivy_script = "\n".join(
            [
                "#!/bin/sh",
                'out=""',
                "while [ $# -gt 0 ]; do",
                '  case "$1" in --output) out="$2"; shift 2;; *) shift;; esac',
                "done",
                'if [ -n "$out" ]; then',
                '  printf \'{"version":"2.1.0","runs":[{"results":[]}]}\\n\' >"$out"',
                "fi",
            ]
        )
        (bin_dir / "trivy").write_text(trivy_script + "\n", encoding="utf-8")
        zizmor_results = (
            '[{"ruleId":"excessive-permissions","message":{"text":"too broad"}}]'
            if zizmor_findings
            else "[]"
        )
        zizmor_payload = (
            f'{{"version":"2.1.0","runs":[{{"results":{zizmor_results}}}]}}'
        )
        (bin_dir / "zizmor").write_text(
            f"#!/bin/sh\nprintf '%s\\n' '{zizmor_payload}'\nexit 0\n",
            encoding="utf-8",
        )
        for tool in bin_dir.iterdir():
            tool.chmod(0o755)
        return repo, bin_dir, repo / ".config/mise/tasks/core/security"

    @pytest.mark.regression
    def test_sarif_dir_runs_all_scanners_and_fails_on_zizmor_findings(
        self, script_render: Path, tmp_path: Path
    ) -> None:
        """--sarif-dir emits 3 SARIF reports and fails when zizmor finds issues."""
        repo, bin_dir, sec = self._setup_repo(
            tmp_path, script_render, zizmor_findings=True
        )
        sarif_dir = tmp_path / "sarif"
        env = os.environ | {
            "PATH": f"{bin_dir}:{os.environ.get('PATH', '')}",
            "SECURITY_OFFLINE": "0",
        }
        res = subprocess.run(
            ["/bin/bash", str(sec), "--sarif-dir", str(sarif_dir)],
            cwd=repo,
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        assert res.returncode == 1, res.stdout + res.stderr
        assert "zizmor: excessive-permissions" in res.stderr
        for name in ("osv-scanner.sarif", "trivy.sarif", "zizmor.sarif"):
            assert (sarif_dir / name).is_file(), name
            assert (
                json.loads((sarif_dir / name).read_text(encoding="utf-8"))["version"]
                == "2.1.0"
            )

    @pytest.mark.sanity
    def test_sarif_dir_offline_and_large_mise_audit_json(
        self, script_render: Path, tmp_path: Path
    ) -> None:
        """SECURITY_OFFLINE=1 skips network tools and large audit JSON passes."""
        repo, bin_dir, sec = self._setup_repo(
            tmp_path, script_render, zizmor_findings=False
        )
        sarif_dir = tmp_path / "sarif-offline"
        env = os.environ | {"PATH": f"{bin_dir}:{os.environ.get('PATH', '')}"}
        off = subprocess.run(
            ["/bin/bash", str(sec), f"--sarif-dir={sarif_dir}"],
            cwd=repo,
            env=env | {"SECURITY_OFFLINE": "1"},
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        assert off.returncode == 0, off.stdout + off.stderr
        assert not (sarif_dir / "osv-scanner.sarif").exists()
        assert not (sarif_dir / "trivy.sarif").exists()
        assert (sarif_dir / "zizmor.sarif").is_file()

        online = subprocess.run(
            ["/bin/bash", str(sec)],
            cwd=repo,
            env=env | {"SECURITY_OFFLINE": "0"},
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        assert online.returncode == 0, online.stdout + online.stderr


class TestShellTasksBash32:
    """macOS /bin/bash (Bash 3.2) behavioral checks for M2B-1 shell task fixes."""

    @pytest.mark.regression
    def test_core_split_words_core_files_and_core_run_scope(
        self, script_render: Path, tmp_path: Path
    ) -> None:
        """core_split_words avoids eval; core_files and core_run work in Bash 3.2."""
        repo = tmp_path / "repo"
        (repo / ".config/mise/tasks/core").mkdir(parents=True)
        (repo / ".config/mise/tasks/python").mkdir(parents=True)
        lib = repo / ".config/mise/tasks/core/_lib.sh"
        lib.write_text(
            (script_render / ".config/mise/tasks/core/_lib.sh").read_text(
                encoding="utf-8"
            ),
            encoding="utf-8",
        )
        (repo / "keep.py").write_text("print(1)\n", encoding="utf-8")
        (repo / "gone.py").write_text("print(2)\n", encoding="utf-8")
        subprocess.run(["git", "init", "--quiet", str(repo)], check=True, timeout=60)
        subprocess.run(
            ["git", "-C", str(repo), "config", "user.name", "Test"],
            check=True,
            timeout=60,
        )
        subprocess.run(
            ["git", "-C", str(repo), "config", "user.email", "test@example.com"],
            check=True,
            timeout=60,
        )
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True, timeout=60)
        subprocess.run(
            ["git", "-C", str(repo), "commit", "--quiet", "--no-verify", "-m", "init"],
            check=True,
            timeout=60,
        )
        (repo / "gone.py").unlink()

        bash_script = "\n".join(
            [
                "set -euo pipefail",
                "source .config/mise/tasks/core/_lib.sh",
                "core_split_words arr \"'hello world' '\\$(touch pwned)' ';rm -rf /'\"",
                (
                    'printf \'%s\\n\' "count=${#arr[@]}" "item0=${arr[0]}" '
                    '"item1=${arr[1]}" "item2=${arr[2]}"'
                ),
                'if core_split_words bad "\'unclosed" 2>/dev/null; then',
                '  echo "SHOULD_FAIL"; exit 1',
                "fi",
                'usage_files="."',
                "printf '%s\\n' \"dot=$(core_files '*.py')\"",
                'usage_files="./"',
                "printf '%s\\n' \"dotslash=$(core_files '*.py')\"",
            ]
        )
        res = subprocess.run(
            ["/bin/bash", "-c", bash_script],
            cwd=repo,
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        assert res.returncode == 0, res.stdout + res.stderr
        assert not (repo / "pwned").exists()
        assert "count=3" in res.stdout
        assert "item0=hello world" in res.stdout
        assert "item1=$(touch pwned)" in res.stdout
        assert "item2=;rm -rf /" in res.stdout
        assert "dot=keep.py" in res.stdout
        assert "dotslash=keep.py" in res.stdout
        assert "gone.py" not in res.stdout

        py_caller = repo / ".config/mise/tasks/python/lint"
        py_caller.write_text(
            '#!/bin/bash\nsource "$(dirname "$0")/../core/_lib.sh"\n'
            'core_run "ruff" true\n',
            encoding="utf-8",
        )
        py_caller.chmod(0o755)
        scope_res = subprocess.run(
            ["/bin/bash", str(py_caller)],
            cwd=repo,
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        assert scope_res.returncode == 0
        assert "-- python: ruff" in scope_res.stdout

    @pytest.mark.regression
    def test_release_notices_and_yanked_guard(
        self, script_render: Path, tmp_path: Path
    ) -> None:
        """release:notices checks node_modules/license; release_notes rejects YANKED."""
        node_repo = tmp_path / "node_repo"
        node_repo.mkdir()
        (node_repo / "pnpm-lock.yaml").write_text(
            "lockfileVersion: '9.0'\n", encoding="utf-8"
        )
        bin_dir = tmp_path / "bin"
        bin_dir.mkdir()
        uv_stub = "\n".join(
            [
                "#!/bin/sh",
                'echo "uv setup noise on stdout"',
                'out=""',
                "while [ $# -gt 0 ]; do",
                '  case "$1" in --output-file) out="$2"; shift 2;; *) shift;; esac',
                "done",
                'if [ -n "$out" ]; then : >"$out"; fi',
            ]
        )
        (bin_dir / "uv").write_text(uv_stub + "\n", encoding="utf-8")
        (bin_dir / "cargo").write_text(
            "#!/bin/sh\necho 'MIT Rust Crate'\n", encoding="utf-8"
        )
        pkg_dir = node_repo / "node_modules/pkg-a"
        pkg_dir.mkdir(parents=True)
        (pkg_dir / "LICENSE").write_text("Full MIT license text\n", encoding="utf-8")
        pnpm_json = json.dumps(
            {
                "MIT": [
                    {
                        "name": "pkg-a",
                        "versions": ["1.0.0"],
                        "paths": [str(pkg_dir)],
                    }
                ]
            }
        )
        (bin_dir / "pnpm").write_text(
            f"#!/bin/sh\nprintf '%s\\n' '{pnpm_json}'\n", encoding="utf-8"
        )
        for tool in bin_dir.iterdir():
            tool.chmod(0o755)
        env = os.environ | {"PATH": f"{bin_dir}:{os.environ.get('PATH', '')}"}

        # Missing node_modules fails non-zero without creating output
        (pkg_dir.parent).rename(node_repo / "node_modules_hidden")
        notices = script_render / ".config/mise/tasks/release/notices"
        notices_res = subprocess.run(
            ["/bin/bash", str(notices)],
            cwd=node_repo,
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        assert notices_res.returncode != 0
        assert "node_modules is missing" in notices_res.stderr
        assert not (node_repo / "dist/THIRD_PARTY_LICENSES.txt").exists()

        # Present node_modules writes atomic output with JS license text
        (node_repo / "node_modules_hidden").rename(node_repo / "node_modules")
        ok_res = subprocess.run(
            ["/bin/bash", str(notices)],
            cwd=node_repo,
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        assert ok_res.returncode == 0, ok_res.stdout + ok_res.stderr
        out_text = (node_repo / "dist/THIRD_PARTY_LICENSES.txt").read_text(
            encoding="utf-8"
        )
        assert "uv setup noise on stdout" not in out_text
        assert "uv setup noise on stdout" in ok_res.stderr
        assert "Full MIT license text" in out_text

        (node_repo / ".config/mise/tasks/release").mkdir(parents=True)
        rlib = node_repo / ".config/mise/tasks/release/_lib.sh"
        rlib.write_text(
            (script_render / ".config/mise/tasks/release/_lib.sh").read_text(
                encoding="utf-8"
            ),
            encoding="utf-8",
        )
        (node_repo / "CHANGELOG.md").write_text(
            "## [0.1.0] - 2026-01-01 [YANKED]\n\n- Broken\n", encoding="utf-8"
        )
        yanked_res = subprocess.run(
            [
                "/bin/bash",
                "-c",
                "source .config/mise/tasks/release/_lib.sh && release_notes 0.1.0",
            ],
            cwd=node_repo,
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        assert yanked_res.returncode == 2
        assert "[YANKED]" in yanked_res.stderr

    @pytest.mark.regression
    def test_release_build_repo_pr_update_hook_and_pages_noindex(
        self, script_render: Path, tmp_path: Path
    ) -> None:
        """Verify tag-HEAD check, protected branch guard, copier.yml guard, and meta."""
        git_repo = tmp_path / "git_repo"
        git_repo.mkdir()
        (git_repo / "a.txt").write_text("1\n", encoding="utf-8")
        subprocess.run(
            ["git", "init", "--quiet", str(git_repo)], check=True, timeout=60
        )
        for cmd in (
            ["git", "-C", str(git_repo), "config", "user.name", "T"],
            ["git", "-C", str(git_repo), "config", "user.email", "t@e.com"],
            ["git", "-C", str(git_repo), "add", "-A"],
            ["git", "-C", str(git_repo), "commit", "--quiet", "--no-verify", "-m", "1"],
            ["git", "-C", str(git_repo), "tag", "v0.1.0"],
        ):
            subprocess.run(cmd, check=True, timeout=60)
        (git_repo / "a.txt").write_text("2\n", encoding="utf-8")
        subprocess.run(
            [
                "git",
                "-C",
                str(git_repo),
                "commit",
                "--quiet",
                "--no-verify",
                "-am",
                "2",
            ],
            check=True,
            timeout=60,
        )
        (git_repo / ".config/mise/tasks/release").mkdir(parents=True)
        for name in ("_lib.sh", "build"):
            p = git_repo / ".config/mise/tasks/release" / name
            p.write_text(
                (script_render / ".config/mise/tasks/release" / name).read_text(
                    encoding="utf-8"
                ),
                encoding="utf-8",
            )
            p.chmod(0o755)
        build_res = subprocess.run(
            ["/bin/bash", str(git_repo / ".config/mise/tasks/release/build")],
            cwd=git_repo,
            env=os.environ | {"usage_tag": "v0.1.0"},
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        assert build_res.returncode == 1
        assert "does not match" in build_res.stderr

        (git_repo / ".config/mise/tasks/core").mkdir(parents=True)
        (git_repo / ".config/mise/tasks/core/_lib.sh").write_text(
            (script_render / ".config/mise/tasks/core/_lib.sh").read_text(
                encoding="utf-8"
            ),
            encoding="utf-8",
        )
        (git_repo / ".config/mise/tasks/repo").mkdir(parents=True)
        pr_task = git_repo / ".config/mise/tasks/repo/pr"
        pr_task.write_text(
            (script_render / ".config/mise/tasks/repo/pr").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        pr_task.chmod(0o755)
        (git_repo / "dirty.txt").write_text("x\n", encoding="utf-8")
        pr_res = subprocess.run(
            ["/bin/bash", str(pr_task)],
            cwd=git_repo,
            env=os.environ
            | {"usage_title": "t", "usage_body": "b", "usage_branch": "main"},
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        assert pr_res.returncode == 2
        assert "refusing to force-push" in pr_res.stderr

        (git_repo / "copier.yml").write_text(
            "_subdirectory: template\n", encoding="utf-8"
        )
        upd_res = subprocess.run(
            [
                "/bin/bash",
                str(script_render / ".config/mise/tasks/hello-agentic/update"),
            ],
            cwd=git_repo,
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        assert upd_res.returncode == 2
        assert "copier.yml" in upd_res.stderr

        hook_res = subprocess.run(
            [
                "/bin/bash",
                str(script_render / ".config/mise/tasks/agents/hook"),
                "nonexistent",
            ],
            cwd=git_repo,
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        assert hook_res.returncode == 2
        assert "unknown hook" in hook_res.stderr

        pages_dir = tmp_path / "pages"
        pages_dir.mkdir()
        html_file = pages_dir / "index.html"
        original_html = (
            '<html><head><meta content="noindex, nofollow" name="robots">'
            "</head></html>\n"
        )
        html_file.write_text(original_html, encoding="utf-8")
        pages_sh = script_render / ".config/mise/tasks/docs/_pages.sh"
        pages_res = subprocess.run(
            ["/bin/bash", "-c", f'source "{pages_sh}" && pages_noindex "{pages_dir}"'],
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        assert pages_res.returncode == 0, pages_res.stderr
        assert html_file.read_text(encoding="utf-8") == original_html

    @pytest.mark.regression
    def test_template_update_preserves_mise_run_gen_exit_code(
        self, script_render: Path, tmp_path: Path
    ) -> None:
        """hello-agentic:update exits non-zero when mise run gen fails."""
        work = tmp_path / "consumer"
        work.mkdir()
        (work / ".config/mise/tasks/core").mkdir(parents=True)
        (work / ".config/mise/tasks/hello-agentic").mkdir(parents=True)
        (work / ".config/mise/tasks/core/_lib.sh").write_text(
            (script_render / ".config/mise/tasks/core/_lib.sh").read_text(
                encoding="utf-8"
            ),
            encoding="utf-8",
        )
        update_task = work / ".config/mise/tasks/hello-agentic/update"
        update_task.write_text(
            (script_render / ".config/mise/tasks/hello-agentic/update").read_text(
                encoding="utf-8"
            ),
            encoding="utf-8",
        )
        update_task.chmod(0o755)

        bin_dir = tmp_path / "bin"
        bin_dir.mkdir()
        (bin_dir / "copier").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        (bin_dir / "mise").write_text(
            '#!/bin/sh\nif [ "$*" = "run gen" ]; then exit 3; fi\nexit 0\n',
            encoding="utf-8",
        )
        for tool in bin_dir.iterdir():
            tool.chmod(0o755)

        res = subprocess.run(
            ["/bin/bash", str(update_task)],
            cwd=work,
            env=os.environ | {"PATH": f"{bin_dir}:{os.environ.get('PATH', '')}"},
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        assert res.returncode == 3, res.stdout + res.stderr
        assert "hello-agentic:update: mise run gen failed" in res.stderr

    @pytest.mark.regression
    def test_core_read_core_files_propagates_unclosed_quote_error(
        self, script_render: Path, tmp_path: Path
    ) -> None:
        """core_read ... core_files exits 2 on unclosed quotes in usage_files."""
        repo = tmp_path / "repo"
        (repo / ".config/mise/tasks/core").mkdir(parents=True)
        (repo / ".config/mise/tasks/core/_lib.sh").write_text(
            (script_render / ".config/mise/tasks/core/_lib.sh").read_text(
                encoding="utf-8"
            ),
            encoding="utf-8",
        )
        (repo / "a.py").write_text("print(1)\n", encoding="utf-8")
        subprocess.run(["git", "init", "--quiet", str(repo)], check=True, timeout=60)

        for shell_opts in ("set -euo pipefail", "set -eu"):
            for fn in ("core_files '*.py'", "core_shell_files"):
                script = (
                    f"{shell_opts}\n"
                    "source .config/mise/tasks/core/_lib.sh\n"
                    "res=()\n"
                    f'usage_files="\'unclosed" core_read res {fn}\n'
                )
                res = subprocess.run(
                    ["/bin/bash", "-c", script],
                    cwd=repo,
                    capture_output=True,
                    text=True,
                    check=False,
                    timeout=60,
                )
                assert res.returncode == 2, f"{shell_opts} {fn}: {res.stderr}"
                assert "No closing quotation" in res.stderr


class TestSecurityLicenseSpdx:
    """HIGH-19 recursive-descent SPDX boolean parser and strict mode checks."""

    @pytest.mark.regression
    def test_python_and_node_spdx_parsers_and_strict_mode(
        self, script_render: Path, tmp_path: Path
    ) -> None:
        """Parenthesized SPDX booleans, prose license names, and strict=1 behave."""
        cfg = tomllib.loads(
            (script_render / ".config/mise/config.toml").read_text(encoding="utf-8")
        )
        py_script = cfg["tasks"]["python:security"]["run"]
        py_marker = "uv run --no-project --quiet python - <<'PY'\n"
        py_body = py_script.split(py_marker, 1)[1].split("\nPY\n", 1)[0]
        req_file = tmp_path / "requirements.txt"
        lic_file = tmp_path / "licenses.json"
        req_file.write_text(
            "\n".join(
                [
                    "ok-group==1.0",
                    "ok-mpl==1.0",
                    "ok-isc==1.0",
                    "ok-cc0==1.0",
                    "ok-prec==1.0",
                    "bad-and==1.0",
                    "bad-unbalanced==1.0",
                    "bad-double-or==1.0",
                    "bad-or-and==1.0",
                    "bad-trailing-or==1.0",
                    "bad-paren-or==1.0",
                    "bad-semicolon==1.0",
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        lic_file.write_text(
            json.dumps(
                [
                    {
                        "Name": "ok-group",
                        "Version": "1.0",
                        "License": "(MIT OR Apache-2.0)",
                    },
                    {
                        "Name": "ok-mpl",
                        "Version": "1.0",
                        "License": "Mozilla Public License 2.0 (MPL 2.0)",
                    },
                    {
                        "Name": "ok-isc",
                        "Version": "1.0",
                        "License": "(ISC License (ISCL) OR MIT)",
                    },
                    {
                        "Name": "ok-cc0",
                        "Version": "1.0",
                        "License": (
                            "CC0 1.0 Universal (CC0 1.0) Public Domain Dedication"
                        ),
                    },
                    {
                        "Name": "ok-prec",
                        "Version": "1.0",
                        "License": "MIT OR GPL-3.0 AND Apache-2.0",
                    },
                    {
                        "Name": "bad-and",
                        "Version": "1.0",
                        "License": "(MIT OR BSD-2-Clause) AND GPL-3.0",
                    },
                    {
                        "Name": "bad-unbalanced",
                        "Version": "1.0",
                        "License": "(MIT OR Apache-2.0",
                    },
                    {
                        "Name": "bad-double-or",
                        "Version": "1.0",
                        "License": "MIT OR OR Apache-2.0",
                    },
                    {
                        "Name": "bad-or-and",
                        "Version": "1.0",
                        "License": "MIT OR AND Apache-2.0",
                    },
                    {
                        "Name": "bad-trailing-or",
                        "Version": "1.0",
                        "License": "MIT OR OR",
                    },
                    {
                        "Name": "bad-paren-or",
                        "Version": "1.0",
                        "License": "MIT OR (OR)",
                    },
                    {
                        "Name": "bad-semicolon",
                        "Version": "1.0",
                        "License": ";",
                    },
                ]
            ),
            encoding="utf-8",
        )
        env = os.environ | {"REQ_FILE": str(req_file), "LIC_FILE": str(lic_file)}
        warn_res = subprocess.run(
            [sys.executable, "-c", py_body],
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        assert warn_res.returncode == 0, warn_res.stderr
        assert "12 runtime packages (7 license warnings)" in warn_res.stdout
        for bad in (
            "bad-and",
            "bad-unbalanced",
            "bad-double-or",
            "bad-or-and",
            "bad-trailing-or",
            "bad-paren-or",
            "bad-semicolon",
        ):
            assert bad in warn_res.stderr
        for good in ("ok-group", "ok-mpl", "ok-isc", "ok-cc0", "ok-prec"):
            assert good not in warn_res.stderr

        strict_res = subprocess.run(
            [sys.executable, "-c", py_body],
            env=env | {"SECURITY_LICENSE_STRICT": "1"},
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        assert strict_res.returncode == 1
        assert "SECURITY_LICENSE_STRICT=1" in strict_res.stderr

        for solo_name, solo_lic in (
            ("bad-double-or", "MIT OR OR Apache-2.0"),
            ("bad-or-and", "MIT OR AND Apache-2.0"),
            ("bad-trailing-or", "MIT OR OR"),
            ("bad-paren-or", "MIT OR (OR)"),
            ("bad-semicolon", ";"),
        ):
            solo_req = tmp_path / "solo-req.txt"
            solo_lic_file = tmp_path / "solo-lic.json"
            solo_req.write_text(f"{solo_name}==1.0\n", encoding="utf-8")
            solo_lic_file.write_text(
                json.dumps(
                    [{"Name": solo_name, "Version": "1.0", "License": solo_lic}]
                ),
                encoding="utf-8",
            )
            solo_strict = subprocess.run(
                [sys.executable, "-c", py_body],
                env=os.environ
                | {
                    "REQ_FILE": str(solo_req),
                    "LIC_FILE": str(solo_lic_file),
                    "SECURITY_LICENSE_STRICT": "1",
                },
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
            assert solo_strict.returncode == 1, solo_lic
            assert solo_name in solo_strict.stderr

        node_bin = next(
            (
                cand
                for cand in (
                    "/opt/homebrew/bin/node",
                    "/usr/local/bin/node",
                )
                if Path(cand).is_file()
            ),
            None,
        )
        if node_bin is not None:
            node_script = cfg["tasks"]["node:security"]["run"]
            js_body = node_script.split("node -e '\n", 1)[1].rsplit("\n'", 1)[0]
            payload = json.dumps(
                {
                    "(MIT OR Apache-2.0)": [{"name": "ok-group", "version": "1.0"}],
                    "MIT OR GPL-3.0 AND Apache-2.0": [
                        {"name": "ok-prec", "version": "1.0"}
                    ],
                    "(MIT OR BSD-2-Clause) AND GPL-3.0": [
                        {"name": "bad-and", "version": "1.0"}
                    ],
                    "(MIT OR Apache-2.0": [{"name": "bad-unbal", "version": "1.0"}],
                    "MIT OR OR Apache-2.0": [
                        {"name": "bad-double-or", "version": "1.0"}
                    ],
                    "MIT OR AND Apache-2.0": [{"name": "bad-or-and", "version": "1.0"}],
                    "MIT OR OR": [{"name": "bad-trailing-or", "version": "1.0"}],
                    "MIT OR (OR)": [{"name": "bad-paren-or", "version": "1.0"}],
                    ";": [{"name": "bad-semicolon", "version": "1.0"}],
                }
            )
            node_warn = subprocess.run(
                [node_bin, "-e", js_body],
                input=payload,
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
            assert node_warn.returncode == 0, node_warn.stderr
            assert "9 runtime packages (7 license warnings)" in node_warn.stdout
            for bad in (
                "bad-and",
                "bad-unbal",
                "bad-double-or",
                "bad-or-and",
                "bad-trailing-or",
                "bad-paren-or",
                "bad-semicolon",
            ):
                assert bad in node_warn.stderr
            assert "ok-group" not in node_warn.stderr
            assert "ok-prec" not in node_warn.stderr
            node_strict = subprocess.run(
                [node_bin, "-e", js_body],
                input=payload,
                env=os.environ | {"SECURITY_LICENSE_STRICT": "1"},
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
            assert node_strict.returncode == 1
            assert "SECURITY_LICENSE_STRICT=1" in node_strict.stderr

            for solo_lic in (
                "MIT OR OR Apache-2.0",
                "MIT OR AND Apache-2.0",
                "MIT OR OR",
                "MIT OR (OR)",
                ";",
            ):
                solo_strict = subprocess.run(
                    [node_bin, "-e", js_body],
                    input=json.dumps({solo_lic: [{"name": "bad", "version": "1.0"}]}),
                    env=os.environ | {"SECURITY_LICENSE_STRICT": "1"},
                    capture_output=True,
                    text=True,
                    check=False,
                    timeout=30,
                )
                assert solo_strict.returncode == 1, solo_lic
                assert "SECURITY_LICENSE_STRICT=1" in solo_strict.stderr


class TestFormatTaskPathRouting:
    """Format tasks route ./, ././, and .// desktop paths without cross-firing."""

    @pytest.mark.regression
    def test_desktop_and_rust_format_double_slash_prefix_routing(
        self, script_render: Path, tmp_path: Path
    ) -> None:
        """desktop:format handles .//apps/desktop/... and rust:format skips it."""
        cfg = tomllib.loads(
            (script_render / ".config/mise/config.toml").read_text(encoding="utf-8")
        )
        bin_dir = tmp_path / "bin"
        bin_dir.mkdir()
        log_file = tmp_path / "cargo.log"
        cargo_shim = bin_dir / "cargo"
        cargo_shim.write_text(
            f'#!/bin/sh\nprintf "%s\\n" "$*" >> "{log_file}"\n',
            encoding="utf-8",
        )
        cargo_shim.chmod(0o755)
        env = os.environ | {
            "PATH": f"{bin_dir}:{os.environ.get('PATH', '')}",
            "usage_check": "false",
        }

        for prefix in ("", "./", "././", ".//", ".///./"):
            log_file.write_text("", encoding="utf-8")
            target = f"{prefix}apps/desktop/src-tauri/src/main.rs"
            desk_res = subprocess.run(
                ["/bin/bash", "-c", cfg["tasks"]["desktop:format"]["run"]],
                cwd=script_render,
                env=env | {"usage_files": target},
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
            assert desk_res.returncode == 0, desk_res.stderr
            rust_res = subprocess.run(
                ["/bin/bash", "-c", cfg["tasks"]["rust:format"]["run"]],
                cwd=script_render,
                env=env | {"usage_files": target},
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
            assert rust_res.returncode == 0, rust_res.stderr
            calls = log_file.read_text(encoding="utf-8").splitlines()
            assert calls == ["fmt --manifest-path apps/desktop/src-tauri/Cargo.toml"], (
                f"prefix={prefix!r}: {calls}"
            )

        # Unrelated absolute paths must not have their leading / stripped.
        log_file.write_text("", encoding="utf-8")
        abs_res = subprocess.run(
            ["/bin/bash", "-c", cfg["tasks"]["desktop:format"]["run"]],
            cwd=script_render,
            env=env | {"usage_files": "/apps/desktop/src-tauri/src/main.rs"},
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        assert abs_res.returncode == 0, abs_res.stderr
        assert log_file.read_text(encoding="utf-8").splitlines() == []
