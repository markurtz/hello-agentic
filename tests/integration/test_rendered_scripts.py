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
    try:
        loader.exec_module(module)
    finally:
        sys.modules.pop(loader.name, None)
    return module


@pytest.fixture
def scripts(rendered: Path) -> Iterator[dict[str, ModuleType]]:
    """The rendered scripts, imported with the render as the working folder."""
    previous = Path.cwd()
    os.chdir(rendered)
    try:
        yield {
            "agents": _load(rendered / ".mise/tasks/agents/gen"),
            "repo": _load(rendered / ".mise/tasks/repo/gen"),
            "apply": _load(rendered / ".mise/tasks/repo/apply"),
            "blocks": _load(rendered / ".mise/tasks/template/blocks"),
            "init": _load(rendered / ".mise/tasks/template/init"),
            **(
                {"strip": _load(strip)}
                if (strip := rendered / ".mise/tasks/template/strip").is_file()
                else {}
            ),
            "hook": _load(rendered / ".agents/hooks/format-edited.py"),
            "guard": _load(rendered / ".agents/hooks/guard.py"),
            "stop": _load(rendered / ".agents/hooks/check-before-stop.py"),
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
    def test_splice_keeps_text_outside_markers(
        self, scripts: dict[str, ModuleType]
    ) -> None:
        """Only the lines between the markers change."""
        repo = scripts["repo"]
        text = "keep\n# >>> repo:gen >>>\nold\n# <<< repo:gen <<<\nafter\n"
        assert repo._splice(text, ["new"]) == (
            "keep\n# >>> repo:gen >>>\nnew\n# <<< repo:gen <<<\nafter\n"
        )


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
        answers = "_commit: v0.1.0\n_src_path: 'gh:markurtz/template'\nowner: x\n"
        assert init.template_source(answers) == ("gh:markurtz/template", "v0.1.0")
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
        """Antigravity's edit events name the file in toolCall.args.TargetFile."""
        previous = Path.cwd()
        os.chdir(rendered)
        try:
            event = {"toolCall": {"args": {"TargetFile": "README.md"}}}
            found = scripts["hook"].edited_paths(event, [])
        finally:
            os.chdir(previous)
        assert found == ["README.md"]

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
        [{"status": "aborted"}, {"status": "error"}, {"terminationReason": "error"}],
    )
    def test_interrupted_runs_skip(
        self,
        failing: ModuleType,
        monkeypatch: pytest.MonkeyPatch,
        event: dict[str, str],
    ) -> None:
        """A cancelled or failed run stops without running the checks."""
        monkeypatch.setattr(failing.sys, "stdin", io.StringIO(json.dumps(event)))
        assert failing.main(["--cursor"]) == 0
        assert failing.calls == []


class TestAntigravityFiles:
    """agents:gen writes Antigravity's hooks and MCP servers in its own shape."""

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
        assert edit["hooks"][0]["command"].startswith("mise run --quiet agents:hook ")
        # SessionStart and Stop take flat handler lists, without matcher groups.
        stop = config["check-before-stop"]["Stop"][0]
        assert stop["command"].endswith("agents:hook check-before-stop --antigravity")
        assert "matcher" not in config["setup-on-start"]["SessionStart"][0]
        assert scripts["agents"].antigravity_hook_config({}) == {}

    @pytest.mark.regression
    def test_remote_servers_use_server_url(
        self, scripts: dict[str, ModuleType]
    ) -> None:
        """A remote server's url becomes serverUrl; local servers pass through."""
        servers = {
            "docs": {"url": "https://example.com/mcp"},
            "local": {"command": "x"},
        }
        assert scripts["agents"].antigravity_servers(servers) == {
            "docs": {"serverUrl": "https://example.com/mcp"},
            "local": {"command": "x"},
        }

    @pytest.mark.regression
    def test_codex_tables_are_toml(self, scripts: dict[str, ModuleType]) -> None:
        """Codex MCP servers with table values parse as TOML."""
        text = scripts["agents"].codex_config(
            "x", {"s": {"command": "c", "env": {"A": "1"}, "args": ["-v"]}}
        )
        assert tomllib.loads(text)["mcp_servers"]["s"]["env"] == {"A": "1"}
