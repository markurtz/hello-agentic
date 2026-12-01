# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""
Integration tests: the rendered Python tasks and hooks, function by function.

agents:gen, repo:gen, repo:apply, template:blocks, template:init,
template:strip and the format-on-edit hook are stdlib scripts rendered into
every repo. These tests load them straight from a render and exercise their
edge cases offline; the e2e tier runs them as tasks.
"""

from __future__ import annotations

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


@pytest.fixture
def scripts(rendered: Path) -> Iterator[dict[str, ModuleType]]:
    """The rendered scripts, imported with the render as the working folder."""
    previous = Path.cwd()
    os.chdir(rendered)
    try:
        yield {
            "agents": _load(rendered / ".config/mise/tasks/agents/gen"),
            "examples": _load(rendered / ".config/mise/tasks/examples/gen"),
            "repo": _load(rendered / ".config/mise/tasks/repo/gen"),
            "apply": _load(rendered / ".config/mise/tasks/repo/apply"),
            "blocks": _load(rendered / ".config/mise/tasks/template/blocks"),
            "init": _load(rendered / ".config/mise/tasks/template/init"),
            **(
                {"strip": _load(strip)}
                if (strip := rendered / ".config/mise/tasks/template/strip").is_file()
                else {}
            ),
            "hook": _load(rendered / ".agents/hooks/format-edited.py"),
            "guard": _load(rendered / ".agents/hooks/guard.py"),
            "stop": _load(rendered / ".agents/hooks/check-before-stop.py"),
            "verify": _load(rendered / ".config/mise/tasks/agents/verify"),
        }
    finally:
        os.chdir(previous)


class TestRepoApply:
    """repo:apply's plan and drift comparison."""

    @pytest.mark.smoke
    def test_offline_plan_covers_every_area(
        self, rendered: Path, scripts: dict[str, ModuleType]
    ) -> None:
        """The dry-run plan has a call for every settings area."""
        apply = scripts["apply"]
        settings = tomllib.loads(
            (rendered / ".github/settings.toml").read_text(encoding="utf-8")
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
        self, rendered: Path, scripts: dict[str, ModuleType]
    ) -> None:
        """repo:apply --enforce sets active policy and accepts actions.lock."""
        apply = scripts["apply"]
        settings = tomllib.loads(
            (rendered / ".github/settings.toml").read_text(encoding="utf-8")
        )
        calls = apply.plan(settings, apply.Gh(offline=True), enforce=True)
        policy = next(c for c in calls if c.endpoint.endswith("/actions/policies"))
        assert policy.payload["enforcement"] == "active"
        assert apply._generated_workflow(rendered / ".github/workflows/actions.lock")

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
        assert "OPENAI_API_KEY" not in repo.secrets("x", {}, agents)
        assert "agent:ready" in "\n".join(repo.labels_section({}, agents))

    @pytest.mark.regression
    def test_pypi_secrets_include_core_only_for_python_ext(
        self, rendered: Path, scripts: dict[str, ModuleType]
    ) -> None:
        """SECRETS.md lists `<slug>-core` PyPI publishing only when python-ext is on."""
        publish = (
            tomllib.loads(
                (rendered / ".config/readme.toml").read_text(encoding="utf-8")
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
    def test_splice_keeps_text_outside_markers(
        self, scripts: dict[str, ModuleType]
    ) -> None:
        """Only the lines between the markers change."""
        repo = scripts["repo"]
        text = "keep\n# >>> template:repo-gen\nold\n# <<< template:repo-gen\nafter\n"
        assert repo._splice(text, ["new"]) == (
            "keep\n# >>> template:repo-gen\nnew\n# <<< template:repo-gen\nafter\n"
        )

    @pytest.mark.regression
    @pytest.mark.parametrize(
        "bad",
        [
            "no markers\n",
            "# >>> template:repo-gen\nold\n",
            "old\n# <<< template:repo-gen\n",
            "# <<< template:repo-gen\n# >>> template:repo-gen\n",
            (
                "# >>> template:repo-gen\n# <<< template:repo-gen\n"
                "# >>> template:repo-gen\n# <<< template:repo-gen\n"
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
                "# >>> template:repo-gen", "<!-- >>> template:examples -->"
            ).replace("# <<< template:repo-gen", "<!-- <<< template:examples -->")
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
    def test_read_tools_format_nothing(
        self, rendered: Path, scripts: dict[str, ModuleType]
    ) -> None:
        """Providers without a matcher send reads too; those are skipped."""
        hook = scripts["hook"]
        assert not hook.writes({"tool_name": "Read", "tool_input": {"file_path": "x"}})
        assert hook.writes({"tool_name": "Edit"})
        assert hook.writes({"tool_name": "apply_patch"})
        assert hook.writes({})

    @pytest.mark.regression
    def test_apply_patch_paths(
        self, rendered: Path, scripts: dict[str, ModuleType]
    ) -> None:
        """Codex's apply_patch names its files inside the patch."""
        patch = "*** Begin Patch\n*** Update File: README.md\n@@\n*** End Patch\n"
        event = {"tool_name": "apply_patch", "tool_input": {"command": patch}}
        assert scripts["hook"].edited_paths(event, [], rendered) == ["README.md"]

    @pytest.mark.regression
    def test_relative_to_the_agent_cwd(
        self, rendered: Path, scripts: dict[str, ModuleType]
    ) -> None:
        """A relative path starts from the event's cwd, not the root."""
        event = {"cwd": str(rendered / ".github"), "file_path": "settings.toml"}
        assert scripts["hook"].edited_paths(event, [], rendered) == [
            ".github/settings.toml"
        ]

    @pytest.mark.regression
    def test_antigravity_absolute_path_key(
        self, rendered: Path, scripts: dict[str, ModuleType]
    ) -> None:
        """Antigravity events naming toolCall.args.AbsolutePath are formatted."""
        event = {
            "toolCall": {
                "name": "write_to_file",
                "args": {"AbsolutePath": str(rendered / "README.md")},
            }
        }
        assert scripts["hook"].edited_paths(event, [], rendered) == ["README.md"]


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
        self, rendered: Path, scripts: dict[str, ModuleType], path: str
    ) -> None:
        """Any file mise reads tasks or config from is protected, at any depth."""
        guard = scripts["guard"]
        assert guard.blocked([path], rendered, guard._protected(rendered)) == [path]

    @pytest.mark.regression
    def test_case_differences_are_blocked(
        self, rendered: Path, scripts: dict[str, ModuleType]
    ) -> None:
        """MISE.TOML is mise.toml on macOS and Windows, so it is refused too."""
        guard = scripts["guard"]
        assert guard.blocked(["MISE.TOML"], rendered, guard._protected(rendered))
        assert guard.blocked(
            [".GITHUB/WORKFLOWS/x.yml"], rendered, guard._protected(rendered)
        )

    @pytest.mark.regression
    def test_relative_to_the_agent_cwd(
        self, rendered: Path, scripts: dict[str, ModuleType]
    ) -> None:
        """A relative path starts from the agent's folder, not the root."""
        guard = scripts["guard"]
        globs = guard._protected(rendered)
        assert guard.blocked(
            ["agents.toml"],
            rendered,
            [".config/agents.toml"],
            base=rendered / ".config",
        ) == [".config/agents.toml"]
        assert (
            guard.blocked(["README.md"], rendered, globs, base=rendered / "docs") == []
        )

    @pytest.mark.sanity
    def test_reads_pass(
        self,
        rendered: Path,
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
        rendered: Path,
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
        monkeypatch.chdir(rendered)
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
        assert guard._protected(tmp_path) == list(guard.MISE_CONFIG)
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
    @pytest.mark.parametrize(
        "key",
        ["destination", "new_path", "dest", "old_path", "source"],
    )
    @pytest.mark.parametrize(
        "target",
        [".claude/settings.json", ".mcp.json", ".agents/hooks.json"],
    )
    def test_move_rename_keys_block_provider_configs(
        self, rendered: Path, scripts: dict[str, ModuleType], key: str, target: str
    ) -> None:
        """Move/rename payload keys cannot modify provider security or MCP configs."""
        guard = scripts["guard"]
        event = {"tool_name": "move_file", "tool_input": {key: target}}
        paths = guard.written_paths(event)
        assert target in paths
        assert guard.blocked(paths, rendered, guard._protected(rendered)) == [target]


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


class TestTemplateBlocks:
    """template:blocks reads and changes the blocks answer."""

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


class TestTemplateInit:
    """template:init reads the template source and swaps in a fresh render."""

    @pytest.mark.smoke
    def test_template_source(self, scripts: dict[str, ModuleType]) -> None:
        """Plain and quoted values both read; a missing key stops the task."""
        init = scripts["init"]
        answers = (
            "_commit: v0.1.0\n"
            "_src_path: 'https://github.com/markurtz/template'\n"
            "owner: x\n"
        )
        assert init.template_source(answers) == (
            "https://github.com/markurtz/template",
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
        """init runs `mise lock` unless offline, then trailing `repo:gen`."""
        init = scripts["init"]
        (tmp_path / ".copier-answers.yml").write_text(
            "_commit: v0.1.0\n_src_path: https://github.com/markurtz/template\n",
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
            lambda cmd, **_kw: (
                calls.append(cmd) or subprocess.CompletedProcess(cmd, 0)
            ),
        )
        monkeypatch.delenv("TEMPLATE_OFFLINE", raising=False)
        assert init.main() == 0
        assert ["mise", "lock", "--quiet"] in calls
        assert calls[-1] == ["mise", "run", "--quiet", "repo:gen"]
        calls.clear()
        monkeypatch.setenv("TEMPLATE_OFFLINE", "1")
        assert init.main() == 0
        assert ["mise", "lock", "--quiet"] not in calls
        assert calls[-1] == ["mise", "run", "--quiet", "repo:gen"]


class TestTemplateStrip:
    """template:strip's marker handling."""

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
            "import demo  # template:demo\n"
            "\n\n"
            "# >>> template:demo\n"
            "def demo():\n"
            "    pass\n"
            "# <<< template:demo\n"
            "\n\n"
            "def kept():\n"
            "    pass\n"
        )
        assert strip.strip_text(text) == "import a\n\n\ndef kept():\n    pass\n"

    @pytest.mark.sanity
    def test_markdown_and_trailing_region(self, strip: ModuleType) -> None:
        """HTML comment markers work, and a cut at the end leaves one newline."""
        text = (
            "# Title\n\n<!-- >>> template:demo -->\nDemo.\n<!-- <<< template:demo -->\n"
        )
        assert strip.strip_text(text) == "# Title\n"
        assert strip.strip_text("a <!-- template:demo -->\nb\n") == "b\n"

    @pytest.mark.sanity
    def test_demo_file(self, strip: ModuleType) -> None:
        """Only a marker comment near the top marks a demo file."""
        assert strip.demo_file("# header\n# template:demo-file: gone\n")
        assert strip.demo_file("<!-- template:demo-file: gone -->\n")
        assert not strip.demo_file('text = "# template:demo-file: no"\n')
        assert not strip.demo_file("\n" * 20 + "# template:demo-file: too late\n")

    @pytest.mark.regression
    @pytest.mark.parametrize(
        "text", ["# >>> template:demo\nx\n", "x\n# <<< template:demo\n"]
    )
    def test_unbalanced_markers(self, strip: ModuleType, text: str) -> None:
        """An unclosed or unopened region is an error, not a silent cut."""
        with pytest.raises(ValueError, match="template:demo"):
            strip.strip_text(text, "f.py")

    @pytest.mark.regression
    def test_unchanged_text(self, strip: ModuleType) -> None:
        """Text without markers comes back as it was, blank lines included."""
        text = "a\n\n\n"
        assert strip.strip_text(text) == text


class TestFormatHook:
    """The format-on-edit hook only touches files inside the repo."""

    @pytest.mark.regression
    def test_rejects_paths_outside_the_repo(
        self, rendered: Path, scripts: dict[str, ModuleType]
    ) -> None:
        """Absolute and ../ paths outside the root are dropped."""
        previous = Path.cwd()
        os.chdir(rendered)
        try:
            event = {"tool_input": {"file_path": "../../etc/passwd"}}
            found = scripts["hook"].edited_paths(event, ["/etc/hosts", "README.md"])
        finally:
            os.chdir(previous)
        assert found == ["README.md"]

    @pytest.mark.sanity
    def test_antigravity_edit_path(
        self, rendered: Path, scripts: dict[str, ModuleType]
    ) -> None:
        """Antigravity edit events name the file in TargetFile or Path."""
        previous = Path.cwd()
        os.chdir(rendered)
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
        subprocess.run(["git", "init", "--quiet", str(repo)], check=True)
        monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
        monkeypatch.chdir(tmp_path)
        root = hook.project_root({"cwd": str(repo / "docs")})
        assert root == repo.resolve()
        assert hook.edited_paths({"file_path": "docs/page.md"}, [], root) == [
            "docs/page.md"
        ]
        monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(repo))
        assert hook.project_root({}) == repo.resolve()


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
        subprocess.run(["git", "init", "--quiet", str(tmp_path)], check=True)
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
        rendered: Path,
        scripts: dict[str, ModuleType],
    ) -> None:
        """cloud.md, AGENTS.md, and Cursor/Claude outputs match T18-T20 parity."""
        agents_mod = scripts["agents"]
        src = agents_mod.Sources(
            agents=agents_mod._toml(rendered / ".config/agents.toml"),
            blocks=agents_mod._toml(rendered / ".config/blocks.toml"),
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
