# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""
Integration tests: the docs site's structure, navigation and generated pages.

The docs block follows the docs site decisions (S1-S31): an explicit nav in a
fixed order, api-autonav for the Python API, ``docs:gen`` for every other
generated page, the opt-in pages behind their answers, and the link and prose
gates as mise tasks. ``docs:gen`` runs here on skip-task renders, so these tests
need no network and no build.
"""

from __future__ import annotations

import importlib.machinery
import importlib.util
import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

import pytest
import yaml

from extensions.blocks import example_surfaces
from template_tools.render import render_example

pytestmark = pytest.mark.integration

SECTIONS: tuple[str, ...] = (
    "Home",
    "Getting started",
    "Guides",
    "Concepts",
    "Packages",
    "Examples",
    "Reference",
    "Deploy",
    "Use with AI",
    "Blog",
    "Project",
    "Community",
)
GENERATED: tuple[str, ...] = (
    "reference/configuration.md",
    "reference/cli.md",
    "reference/api.md",
    "reference/rust.md",
    "packages/",
    "examples/",
    "community/agents/",
)
PACKAGE_KINDS = frozenset({"lib", "app", "crate"})


def _config(rendered: Path) -> dict[str, Any]:
    """The rendered zensical.toml's [project] table."""
    return tomllib.loads((rendered / "zensical.toml").read_text(encoding="utf-8"))[
        "project"
    ]


def _pages(entry: Any) -> list[str]:
    """Every page path in a nav entry, depth first."""
    if isinstance(entry, str):
        return [entry]
    if isinstance(entry, list):
        return [page for item in entry for page in _pages(item)]
    return [page for value in entry.values() for page in _pages(value)]


def _blocks(rendered: Path) -> dict[str, Any]:
    """The render's resolved blocks."""
    return tomllib.loads((rendered / ".config/blocks.toml").read_text(encoding="utf-8"))


def _docs_gen(rendered: Path, tmp_path: Path) -> Path:
    """
    Run docs:gen's script (standard library only) on a copy of a render.

    The shared render stays as copier wrote it; the copy gets the generated pages.
    """
    copy = tmp_path / rendered.name
    shutil.copytree(
        rendered, copy, ignore=shutil.ignore_patterns("node_modules", ".venv")
    )
    subprocess.run(
        [sys.executable, str(copy / ".mise/tasks/docs/gen")],
        cwd=copy,
        check=True,
        capture_output=True,
        env={key: value for key, value in os.environ.items() if key != "VIRTUAL_ENV"},
    )
    return copy


def _docs_only(rendered: Path) -> None:
    """Skip a render without the docs block."""
    if not (rendered / "zensical.toml").is_file():
        pytest.skip("docs block is off for this example")


class TestNav:
    """The explicit nav: section order, real pages and per-block entries (S8)."""

    @pytest.mark.smoke
    def test_sections_in_order(self, rendered: Path) -> None:
        """Top-level sections keep the decided order; the fixed ones always show."""
        _docs_only(rendered)
        titles = [next(iter(entry)) for entry in _config(rendered)["nav"]]
        assert titles == [title for title in SECTIONS if title in titles]
        for required in (
            "Home",
            "Getting started",
            "Guides",
            "Concepts",
            "Reference",
            "Use with AI",
            "Project",
            "Community",
        ):
            assert required in titles

    @pytest.mark.sanity
    def test_every_page_exists(self, rendered: Path) -> None:
        """Each nav page is a rendered file, or one docs:gen or agents:gen writes."""
        _docs_only(rendered)
        for page in _pages(_config(rendered)["nav"]):
            if page.startswith(GENERATED):
                continue
            assert (rendered / "docs" / page).is_file(), page

    @pytest.mark.sanity
    def test_block_entries(self, rendered: Path) -> None:
        """Packages, Examples, the Python API and language pages follow the blocks."""
        _docs_only(rendered)
        config = _config(rendered)
        nav = {next(iter(entry)): entry for entry in config["nav"]}
        blocks = _blocks(rendered)
        packages = [
            name
            for name, info in blocks.items()
            if info.get("kind") in PACKAGE_KINDS and info.get("folder", ".") != "."
        ]
        assert ("Packages" in nav) == bool(packages)
        assert ("Examples" in nav) == any(example_surfaces(list(blocks)).values())
        assert ("Deploy" in nav) == ("api" in blocks)
        reference = _pages(nav["Reference"])
        for block, page in (
            ("python", "reference/cli.md"),
            ("api", "reference/api.md"),
            ("rust", "reference/rust.md"),
            ("web", "reference/ts.md"),
        ):
            assert (page in reference) == (block in blocks), page
        python_section = {"Python API": []} in nav["Reference"]["Reference"]
        assert python_section == ("python" in blocks)
        assert ("api-autonav" in config["plugins"]) == ("python" in blocks)

    @pytest.mark.regression
    def test_demo_entries_are_marked(self, rendered: Path) -> None:
        """Nav lines for demo pages carry the marker, or sit in a demo region."""
        _docs_only(rendered)
        region = False
        for line in (
            (rendered / "zensical.toml").read_text(encoding="utf-8").splitlines()
        ):
            region = (region or ">>> template:demo" in line) and (
                "<<< template:demo" not in line
            )
            demo = ("count-words.md", "text-statistics.md")
            if any(page in line for page in demo) or (
                line.strip().startswith('"examples/') and "index.md" not in line
            ):
                assert region or line.rstrip().endswith("# template:demo"), line


class TestSiteConfig:
    """Theme features, plugins and the agent-readable surface (S12, S19-S24)."""

    FEATURES = frozenset(
        {
            "navigation.indexes",
            "navigation.tabs",
            "navigation.instant",
            "navigation.footer",
            "search.suggest",
            "content.code.copy",
            "content.code.annotate",
            "content.action.edit",
            "content.action.view",
            "content.action.copy",
            "content.tabs.link",
        }
    )

    @pytest.mark.smoke
    def test_features_and_plugins(self, rendered: Path) -> None:
        """Every decided feature is on, plus privacy, social and redirects."""
        _docs_only(rendered)
        config = _config(rendered)
        assert set(config["theme"]["features"]) == self.FEATURES
        plugins = config["plugins"]
        for name in ("macros", "git-revision-date-localized", "privacy", "social"):
            assert name in plugins, name
        assert plugins["redirects"] == {"redirect_maps": {}}
        assert plugins["macros"]["module_name"] == "docs/.scripts/macros"
        revision = plugins["git-revision-date-localized"]
        assert revision["type"] == "date"
        assert revision["fallback_to_build_date"] is True
        assert "gen-files" not in plugins

    @pytest.mark.sanity
    def test_llms_txt_with_pages(self, rendered: Path) -> None:
        """llms.txt ships with Pages, with the decided sections."""
        _docs_only(rendered)
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        plugins = _config(rendered)["plugins"]
        assert ("llmstxt" in plugins) == bool(answers.get("pages"))
        if "llmstxt" in plugins:
            sections = plugins["llmstxt"]["sections"]
            assert {"Getting started", "Guides", "Concepts", "Reference"} <= set(
                sections
            )
            assert plugins["llmstxt"]["full_output"] == "llms-full.txt"

    @pytest.mark.sanity
    def test_no_mkdocs_fallback(self, rendered: Path) -> None:
        """The docs block has no MkDocs swap, and docs:gen replaces gen-files."""
        _docs_only(rendered)
        docs = _blocks(rendered)["docs"]
        assert docs.get("swap", {}) == {}
        assert (rendered / ".mise/tasks/docs/gen").is_file()
        assert os.access(rendered / ".mise/tasks/docs/gen", os.X_OK)

    @pytest.mark.regression
    def test_gates(self, rendered: Path) -> None:
        """docs:links, docs:links-external and docs:prose exist; Vale is pinned."""
        _docs_only(rendered)
        tasks = tomllib.loads((rendered / "mise.toml").read_text(encoding="utf-8"))[
            "tasks"
        ]
        assert tasks["docs:build"]["depends"] == ["docs:gen"]
        build = tasks["docs:build"]["run"]
        assert "--strict" in (build if isinstance(build, str) else " ".join(build))
        assert "--offline --include-fragments" in tasks["docs:links"]["run"]
        external = tasks["docs:links-external"]["run"]
        assert "--max-cache-age 7d" in external
        assert "405..=409,411..=599" in external
        assert "vale" in tasks["docs:prose"]["run"]
        assert tasks["docs:test-int"]["depends"] == ["docs:links"]
        pins = tomllib.loads(
            (rendered / ".config/mise/conf.d/docs.toml").read_text(encoding="utf-8")
        )["tools"]
        assert "vale" in pins
        assert (rendered / ".config/vale.ini").is_file()

    @pytest.mark.regression
    def test_ignored_generated_paths(self, rendered: Path) -> None:
        """Every docs:gen output is gitignored, so it is never committed."""
        _docs_only(rendered)
        ignore = _blocks(rendered)["docs"]["ignore"]
        for path in (
            "/docs/packages/",
            "/docs/examples/",
            "/docs/api/",
            "/docs/reference/configuration.md",
            "/.cache/",
        ):
            assert path in ignore, path


class TestDocsGen:
    """docs:gen writes the generated pages from their sources (S1, README section G)."""

    @pytest.mark.smoke
    def test_configuration_page(self, rendered: Path, tmp_path: Path) -> None:
        """The configuration page lists the keys of .env.example."""
        _docs_only(rendered)
        rendered = _docs_gen(rendered, tmp_path)
        page = (rendered / "docs/reference/configuration.md").read_text(
            encoding="utf-8"
        )
        assert page.startswith("---\ntitle: ")
        assert "| `CORE_HOOKS` |" in page
        has_settings = (rendered / "src").is_dir() and any(
            (rendered / "src").glob("*/settings.py")
        )
        assert ("::: " in page) == has_settings

    @pytest.mark.sanity
    def test_packages_and_examples(self, rendered: Path, tmp_path: Path) -> None:
        """A page per package folder and per example, each with frontmatter."""
        _docs_only(rendered)
        rendered = _docs_gen(rendered, tmp_path)
        blocks = _blocks(rendered)
        packages = [
            name
            for name, info in blocks.items()
            if info.get("kind") in PACKAGE_KINDS and info.get("folder", ".") != "."
        ]
        for name in packages:
            text = (rendered / f"docs/packages/{name}.md").read_text(encoding="utf-8")
            assert text.startswith("---\ntitle: "), name
            assert "SPDX-License-Identifier" not in text, name
        assert (rendered / "docs/packages/index.md").is_file() == bool(packages)
        if (rendered / "examples").is_dir():
            index = (rendered / "docs/examples/index.md").read_text(encoding="utf-8")
            for readme in (rendered / "examples").glob("*/README.md"):
                assert f"]({readme.parent.name}.md)" in index
                page = rendered / f"docs/examples/{readme.parent.name}.md"
                assert "template:demo-file" not in page.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def docs_gen_module(tmp_path_factory: pytest.TempPathFactory) -> Any:
    """docs:gen's script from a python render, imported as a module."""
    root = render_example(
        "python",
        destination=tmp_path_factory.mktemp("docs-gen") / "python",
        skip_tasks=True,
    )
    sys.path.insert(0, str(root / "docs/.scripts"))
    try:
        loader = importlib.machinery.SourceFileLoader(
            "docs_gen", str(root / ".mise/tasks/docs/gen")
        )
        spec = importlib.util.spec_from_loader("docs_gen", loader)
        assert spec is not None
        module = importlib.util.module_from_spec(spec)
        loader.exec_module(module)
    finally:
        sys.path.pop(0)
        sys.modules.pop("macros", None)
    return module


class TestAdaptReadme:
    """README text becomes a site page: pictures, alerts and links (section G)."""

    @pytest.mark.smoke
    def test_picture(self, docs_gen_module: Any) -> None:
        """A <picture> becomes a light and a dark image."""
        text = (
            "<picture>\n"
            '  <source media="(prefers-color-scheme: dark)" srcset="https://x/d.svg">\n'
            '  <img alt="Logo" src="https://x/l.svg">\n'
            "</picture>\n"
        )
        out = docs_gen_module.adapt_readme(text, "crates/core", "packages/rust.md")
        assert "![Logo](https://x/l.svg#only-light)" in out
        assert "![Logo](https://x/d.svg#only-dark)" in out

    @pytest.mark.sanity
    def test_alert(self, docs_gen_module: Any) -> None:
        """A GitHub alert becomes an admonition."""
        out = docs_gen_module.adapt_readme(
            "> [!WARNING]\n> Mind the gap.\n", "x", "packages/x.md"
        )
        assert out.startswith("!!! warning\n\n    Mind the gap.")

    @pytest.mark.regression
    def test_links(self, docs_gen_module: Any) -> None:
        """Root files with a site page link to it; other files link to GitHub."""
        out = docs_gen_module.adapt_readme(
            "[c](../../CONTRIBUTING.md) [s](src/lib.rs) [x](https://e.com)\n",
            "crates/core",
            "packages/rust.md",
        )
        assert "[c](../community/contributing.md)" in out
        assert "/blob/main/crates/core/src/lib.rs)" in out
        assert "[x](https://e.com)" in out


@pytest.fixture(scope="module")
def opt_ins(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A python render with every docs opt-in answer on."""
    return render_example(
        "python",
        destination=tmp_path_factory.mktemp("docs-opt-ins") / "python",
        skip_tasks=True,
        overrides={
            "docs_blog": True,
            "roadmap": True,
            "docs_errors_page": True,
            "docs_analytics": True,
            "docs_analytics_property": "G-ABC123",
        },
    )


class TestOptIns:
    """The opt-in pages and settings appear only behind their answers (S27-S30)."""

    @pytest.mark.sanity
    def test_pages_and_nav(self, opt_ins: Path) -> None:
        """Blog, roadmap and errors pages render and sit in the nav."""
        pages = _pages(_config(opt_ins)["nav"])
        for page in ("blog/index.md", "project/roadmap.md", "reference/errors.md"):
            assert page in pages, page
            assert (opt_ins / "docs" / page).is_file(), page
        assert any((opt_ins / "docs/blog/posts").glob("*.md"))

    @pytest.mark.sanity
    def test_plugins_and_analytics(self, opt_ins: Path) -> None:
        """The blog and RSS plugins and the analytics block follow the answers."""
        config = _config(opt_ins)
        assert "blog" in config["plugins"]
        assert "rss" in config["plugins"]
        assert config["extra"]["analytics"] == {
            "provider": "google",
            "property": "G-ABC123",
        }

    @pytest.mark.regression
    def test_off_by_default(self, rendered: Path) -> None:
        """Without the answers there is no blog, roadmap, errors page or analytics."""
        _docs_only(rendered)
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        if any(answers.get(key) for key in ("docs_blog", "roadmap")):
            pytest.skip("a matrix case turned an opt-in on")
        config = _config(rendered)
        assert "blog" not in config["plugins"]
        assert "analytics" not in config.get("extra", {})
        assert not (rendered / "docs/blog").exists()
        assert not (rendered / "docs/project/roadmap.md").exists()
