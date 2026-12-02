# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
Integration tests: the examples structure (E1-E28).

Covers the manifest and its parity with the folders, the examples:gen index,
the transcript checker, the workspace wiring of the Rust and TypeScript legs,
the docs pages and the strip rule for example folders. The tasks run with this
interpreter on copies of skip-task renders, so these tests need no network and
no tools; the examples themselves run in the end-to-end tests.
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

from extensions.blocks import example_surfaces
from hello_agentic.render import ROOT_DIR, render_example

pytestmark = pytest.mark.integration


def _enabled(rendered: Path) -> list[str]:
    """The render's enabled blocks, from .config/blocks.toml."""
    blocks = tomllib.loads(
        (rendered / ".config/blocks.toml").read_text(encoding="utf-8")
    )
    return list(blocks)


def _manifest(root: Path) -> dict[str, Any]:
    """The parsed examples/manifest.toml."""
    return tomllib.loads((root / "examples/manifest.toml").read_text(encoding="utf-8"))


def _env() -> dict[str, str]:
    """This environment without the venv, writing no bytecode into the renders."""
    env = {key: value for key, value in os.environ.items() if key != "VIRTUAL_ENV"}
    return env | {"PYTHONDONTWRITEBYTECODE": "1"}


def _run(copy: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """Run a standard-library file task, or Python code, in a copy."""
    return subprocess.run(
        [sys.executable, *args],
        cwd=copy,
        check=False,
        capture_output=True,
        text=True,
        env=_env(),
        timeout=60,
    )


@pytest.fixture(scope="module")
def polyglot_render(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """One polyglot render shared across pure script-logic tests."""
    return render_example(
        "polyglot",
        destination=tmp_path_factory.mktemp("examples") / "polyglot",
        skip_tasks=True,
    )


def _copy(rendered: Path, tmp_path: Path) -> Path:
    """Copy a render, so the shared one stays as copier wrote it."""
    copy = tmp_path / rendered.name
    shutil.copytree(
        rendered, copy, ignore=shutil.ignore_patterns("node_modules", ".venv")
    )
    return copy


def _problems(root: Path) -> list[str]:
    """examples:gen's manifest problems for a repo, from its own runner module."""
    code = (
        "import sys; sys.path.insert(0, '.config/mise/tasks/examples'); "
        "import _examples; "
        "print('\\n'.join(_examples.problems(_examples.load())))"
    )
    result = _run(root, "-c", code)
    assert result.returncode == 0, result.stderr
    return [line for line in result.stdout.splitlines() if line]


class TestManifest:
    """examples/manifest.toml is the single source of truth for the examples."""

    @pytest.mark.smoke
    def test_entries_match_folders(self, rendered: Path) -> None:
        """E1: one entry per topic folder, each with a README and its entry points."""
        manifest = _manifest(rendered)
        topics = set(manifest.get("example", {}))
        folders = {
            path.name for path in (rendered / "examples").iterdir() if path.is_dir()
        }
        assert topics == folders
        expected = {
            topic
            for topic, legs in example_surfaces(_enabled(rendered)).items()
            if legs
        }
        assert topics == expected
        assert _problems(rendered) == []

    @pytest.mark.sanity
    def test_defaults(self, rendered: Path) -> None:
        """E5: the defaults name every field an entry can leave out."""
        defaults = _manifest(rendered)["defaults"]
        enabled = _enabled(rendered)
        expected_surfaces = (
            ["python"]
            if "python" in enabled
            else ["rust"]
            if "rust" in enabled
            else ["web"]
            if "web" in enabled
            else []
        )
        assert defaults == {
            "status": "current",
            "level": "beginner",
            "timeout": 60,
            "services": [],
            "env": [],
            "network": False,
            "surfaces": expected_surfaces,
        }

    @pytest.mark.sanity
    def test_surfaces_follow_blocks(self, rendered: Path) -> None:
        """E8: each example's surfaces are exactly the legs its blocks bring."""
        manifest = _manifest(rendered)
        defaults = manifest["defaults"]
        legs = example_surfaces(_enabled(rendered))
        for topic, entry in manifest.get("example", {}).items():
            assert (defaults | entry)["surfaces"] == legs[topic], topic

    @pytest.mark.sanity
    def test_problems_found(self, polyglot_render: Path, tmp_path: Path) -> None:
        """A folder without an entry, and a bad value, are both reported."""
        copy = _copy(polyglot_render, tmp_path)
        (copy / "examples/stray").mkdir()
        (copy / "examples/stray/README.md").write_text("# Stray\n", encoding="utf-8")
        manifest = copy / "examples/manifest.toml"
        manifest.write_text(
            manifest.read_text(encoding="utf-8")
            + '\n[example.ghost]\ntitle = "Ghost"\n'
            + 'summary = "Gone."\nlevel = "expert"\n',
            encoding="utf-8",
        )
        found = "\n".join(_problems(copy))
        assert "examples/stray/ has no [example.stray] entry" in found
        assert "examples/ghost/ does not exist" in found


class TestIndex:
    """examples:gen writes the index in examples/README.md and checks it."""

    @pytest.mark.smoke
    def test_check_passes_on_render(self, rendered: Path, tmp_path: Path) -> None:
        """A fresh render's index is current, or gen writes it the first time."""
        copy = _copy(rendered, tmp_path)
        assert _run(copy, ".config/mise/tasks/examples/gen").returncode == 0
        result = _run(copy, ".config/mise/tasks/examples/gen", "--check")
        assert result.returncode == 0, result.stdout + result.stderr
        readme = (copy / "examples/README.md").read_text(encoding="utf-8")
        for topic, entry in _manifest(copy).get("example", {}).items():
            assert f"[{entry['title']}]({topic}/)" in readme, topic

    @pytest.mark.sanity
    def test_check_fails_on_drift(self, polyglot_render: Path, tmp_path: Path) -> None:
        """A manifest change without a gen run fails --check."""
        if not _manifest(polyglot_render).get("example"):
            pytest.skip("no examples in this render")
        copy = _copy(polyglot_render, tmp_path)
        assert _run(copy, ".config/mise/tasks/examples/gen").returncode == 0
        manifest = copy / "examples/manifest.toml"
        text = manifest.read_text(encoding="utf-8")
        topic = next(iter(_manifest(copy)["example"]))
        title = _manifest(copy)["example"][topic]["title"]
        manifest.write_text(
            text.replace(title, f"{title} renamed", 1), encoding="utf-8"
        )
        assert _run(copy, ".config/mise/tasks/examples/gen", "--check").returncode == 1


class TestTranscripts:
    """A cli.md transcript passes when each command prints what it says."""

    @pytest.mark.sanity
    def test_match_and_wildcard(self, polyglot_render: Path, tmp_path: Path) -> None:
        """Exact lines match, ``...`` matches any lines, and stderr is ignored."""
        copy = _copy(polyglot_render, tmp_path)
        (copy / "cli.md").write_text(
            "# Demo\n\n```console\n"
            "$ printf 'a\\nb\\nc\\n'; echo noise >&2\na\n...\nc\n```\n",
            encoding="utf-8",
        )
        (copy / "bad.md").write_text(
            "```console\n$ echo one\ntwo\n```\n", encoding="utf-8"
        )
        code = (
            "import os, sys; from pathlib import Path; "
            "sys.path.insert(0, '.config/mise/tasks/examples'); "
            "import _examples; env = dict(os.environ); "
            "print(len(_examples.check_transcript(Path('cli.md').resolve(), env))); "
            "print(len(_examples.check_transcript(Path('bad.md').resolve(), env)))"
        )
        result = _run(copy, "-c", code)
        assert result.returncode == 0, result.stderr
        good, bad = result.stdout.split()
        assert good == "0"
        assert int(bad) > 0

    @pytest.mark.regression
    def test_nonzero_exit_and_timeout_fail(
        self, polyglot_render: Path, tmp_path: Path
    ) -> None:
        """A non-zero command exit or timeout fails even when stdout matches."""
        copy = _copy(polyglot_render, tmp_path)
        (copy / "fail.md").write_text(
            "```console\n$ echo ok && exit 2\nok\n```\n", encoding="utf-8"
        )
        (copy / "slow.md").write_text(
            "```console\n$ sleep 3\nok\n```\n", encoding="utf-8"
        )
        code = (
            "import os, sys; from pathlib import Path; "
            "sys.path.insert(0, '.config/mise/tasks/examples'); "
            "import _examples; env = dict(os.environ); "
            "print(len(_examples.check_transcript(Path('fail.md').resolve(), env))); "
            "slow = Path('slow.md').resolve(); "
            "print(len(_examples.check_transcript(slow, env, timeout=1)))"
        )
        result = _run(copy, "-c", code)
        assert result.returncode == 0, result.stderr
        fail_n, slow_n = result.stdout.split()
        assert int(fail_n) > 0
        assert int(slow_n) > 0


class TestWorkspaces:
    """The Rust and TypeScript legs build in the root workspaces."""

    @pytest.mark.sanity
    def test_rust_legs(self, rendered: Path) -> None:
        """E14: crates under examples/ in a workspace, or [[example]] targets."""
        legs = [
            topic
            for topic, surfaces in example_surfaces(_enabled(rendered)).items()
            if "rust" in surfaces
        ]
        if not legs:
            pytest.skip("no Rust legs in this render")
        cargo = tomllib.loads((rendered / "Cargo.toml").read_text(encoding="utf-8"))
        if "package" in cargo:
            targets = {item["name"]: item["path"] for item in cargo.get("example", [])}
            assert sorted(targets) == sorted(legs)
            for path in targets.values():
                assert (rendered / path).is_file(), path
            assert cargo["package"]["metadata"]["docs"]["rs"]["cargo-args"]
        else:
            assert "examples/*/rust" in cargo["workspace"]["members"]
            for topic in legs:
                crate = tomllib.loads(
                    (rendered / f"examples/{topic}/rust/Cargo.toml").read_text(
                        encoding="utf-8"
                    )
                )
                assert crate["package"]["name"] == f"example-{topic}"
                assert crate["package"]["publish"] is False

    @pytest.mark.sanity
    def test_typescript_legs(self, rendered: Path) -> None:
        """The ts and web legs are private pnpm workspace packages."""
        legs = example_surfaces(_enabled(rendered)).get("text-stats", [])
        if "ts" not in legs:
            pytest.skip("no TypeScript legs in this render")
        workspace = yaml.safe_load(
            (rendered / "pnpm-workspace.yaml").read_text(encoding="utf-8")
        )
        assert "examples/*/ts" in workspace["packages"]
        for leg in ("ts", "web"):
            if leg in legs:
                package = rendered / f"examples/text-stats/{leg}/package.json"
                assert '"private": true' in package.read_text(encoding="utf-8")


class TestDocsPages:
    """docs:gen writes a page per manifest entry and an index of cards."""

    @pytest.mark.sanity
    def test_pages(self, rendered: Path, tmp_path: Path) -> None:
        """E20: one page per example, its code in tabs, and every page in the nav."""
        if "docs" not in _enabled(rendered):
            pytest.skip("no docs in this render")
        copy = _copy(rendered, tmp_path)
        result = _run(copy, ".config/mise/tasks/docs/gen")
        assert result.returncode == 0, result.stderr
        examples = _manifest(copy).get("example", {})
        zensical = (copy / "zensical.toml").read_text(encoding="utf-8")
        for topic in examples:
            page = (copy / f"docs/examples/{topic}.md").read_text(encoding="utf-8")
            assert "## Code" in page, topic
            assert "/tree/main/examples/" in page
            assert f'"examples/{topic}.md"' in zensical, topic
        index = (copy / "docs/examples/index.md").read_text(encoding="utf-8")
        if examples:
            assert 'class="grid cards"' in index


class TestStrip:
    """hello-agentic:strip removes whole demo example folders and keeps the manifest."""

    @pytest.mark.sanity
    def test_example_folders_marked(self, rendered: Path) -> None:
        """Every example README is a demo file, so strip deletes the folder whole."""
        for readme in (rendered / "examples").glob("*/README.md"):
            head = readme.read_text(encoding="utf-8").splitlines()[:12]
            assert any("hello-agentic:demo-file:" in line for line in head), readme

    @pytest.mark.sanity
    def test_manifest_region(self, rendered: Path) -> None:
        """The entries sit in one demo region, so a stripped manifest has none."""
        text = (rendered / "examples/manifest.toml").read_text(encoding="utf-8")
        before, _, rest = text.partition("# >>> hello-agentic:demo")
        region, _, after = rest.partition("# <<< hello-agentic:demo")
        tables = [
            line for line in (before + after).splitlines() if line.startswith("[")
        ]
        assert tables == ["[defaults]"]
        if _manifest(rendered).get("example"):
            assert "\n[example." in region

    @pytest.mark.regression
    def test_workspace_flags_and_wheel_env(
        self, polyglot_render: Path, tmp_path: Path
    ) -> None:
        """Non-root Python workspace examples pass --all-packages and set UV_NO_SYNC."""
        rust_first = render_example(
            "polyglot",
            destination=tmp_path / "rust-first",
            skip_tasks=True,
            overrides={"primary": "rust"},
        )
        cli_md = (rust_first / "examples/cli-stats/cli.md").read_text(encoding="utf-8")
        assert "uv run --quiet --all-packages " in cli_md
        explore_readme = (rust_first / "examples/explore-stats/README.md").read_text(
            encoding="utf-8"
        )
        assert "uv run --all-packages marimo edit" in explore_readme
        notebook = (polyglot_render / "examples/explore-stats/notebook.py").read_text(
            encoding="utf-8"
        )
        assert "python_floor" not in notebook
        assert '# requires-python = ">=' in notebook
        served_readme = (polyglot_render / "examples/served-text/README.md").read_text(
            encoding="utf-8"
        )
        assert "../url-stats/" not in served_readme
        runner = (
            polyglot_render / ".config/mise/tasks/examples/_examples.py"
        ).read_text(encoding="utf-8")
        assert 'env["UV_NO_SYNC"] = "1"' in runner


class TestGeneratorShowcases:
    """Parity across the generator's showcase manifest, README, CLI, docs, and CI."""

    @pytest.mark.smoke
    def test_showcase_parity(self) -> None:
        """Manifest, folders, cli.md --skip-tasks, README, zensical, and CI agree."""
        manifest = _manifest(ROOT_DIR)
        examples = manifest.get("example", {})
        defaults = manifest.get("defaults", {})
        topics = set(examples)
        folders = {
            path.name
            for path in (ROOT_DIR / "examples").iterdir()
            if path.is_dir() and not path.name.startswith((".", "_"))
        }
        assert topics == folders

        for topic in sorted(topics):
            folder = ROOT_DIR / "examples" / topic
            assert (folder / "answers.yml").is_file(), topic
            assert (folder / "cli.md").is_file(), topic
            assert (folder / "README.md").is_file(), topic
            cli_text = (folder / "cli.md").read_text(encoding="utf-8")
            assert f"hello-agentic render {topic} --skip-tasks" in cli_text, topic
            assert (defaults | examples[topic]).get("network") is False, topic

        readme_text = (ROOT_DIR / "examples/README.md").read_text(encoding="utf-8")
        _, _, after_heading = readme_text.partition("## Example Index")
        index_section = after_heading.split("\n## ", 1)[0]
        listed = set(re.findall(r"\(([^/()\s]+)/\)", index_section))
        assert listed == topics

        zensical = tomllib.loads(
            (ROOT_DIR / "zensical.toml").read_text(encoding="utf-8")
        )
        examples_nav = next(
            entry["Examples"]
            for entry in zensical["project"]["nav"]
            if isinstance(entry, dict) and "Examples" in entry
        )
        assert "examples/index.md" in examples_nav
        for topic in sorted(topics):
            assert f"examples/{topic}.md" in examples_nav, topic

        generator = yaml.safe_load(
            (ROOT_DIR / ".github/workflows/generator.yml").read_text(encoding="utf-8")
        )
        flavours = set(generator["jobs"]["renders"]["strategy"]["matrix"]["flavour"])
        assert flavours == topics | {"lifecycle"}
