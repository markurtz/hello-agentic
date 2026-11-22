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
import os
import sys
import tomllib
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType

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
        self, scripts: dict[str, ModuleType]
    ) -> None:
        """Engine keys and agent labels wait for the CI agent workflows."""
        repo = scripts["repo"]
        agents = {"providers": {"claude": True}, "engine": {"default": "claude"}}
        assert not repo.ci_agents_installed()
        assert "ANTHROPIC_API_KEY" not in repo.secrets("x", {}, agents)
        labels = "\n".join(repo.labels_section({}, agents))
        assert "agent:ready" not in labels
        assert "needs-human" in labels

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
