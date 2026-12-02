# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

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
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

import markdown
import pytest
import yaml
from zensical.config import parse_zensical_config

from extensions.blocks import example_surfaces
from hello_agentic.render import render_example

pytestmark = pytest.mark.integration

SECTIONS: tuple[str, ...] = (
    "Home",
    "Getting started",
    "Guides",
    "Concepts",
    "Examples",
    "Reference",
    "Project",
    "Blog",
)
GENERATED: tuple[str, ...] = (
    "reference/configuration.md",
    "reference/cli.md",
    "reference/api.md",
    "reference/rust.md",
    "reference/packages/",
    "examples/",
    "project/agents/",
    "project/reports/",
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
        [sys.executable, str(copy / ".config/mise/tasks/docs/gen")],
        cwd=copy,
        check=True,
        capture_output=True,
        env={key: value for key, value in os.environ.items() if key != "VIRTUAL_ENV"},
        timeout=60,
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
            "Project",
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
        guides = _pages(nav["Guides"])
        reference = _pages(nav["Reference"])
        assert ("reference/packages/index.md" in reference) == bool(packages)
        assert ("Examples" in nav) == any(example_surfaces(list(blocks)).values())
        assert ("guides/deploy.md" in guides) == ("api" in blocks)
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
            region = (region or ">>> hello-agentic:demo" in line) and (
                "<<< hello-agentic:demo" not in line
            )
            demo = ("count-words.md", "text-statistics.md")
            if any(page in line for page in demo) or (
                line.strip().startswith('"examples/') and "index.md" not in line
            ):
                assert region or line.rstrip().endswith("# hello-agentic:demo"), line


class TestSiteConfig:
    """Theme features, plugins and the agent-readable surface (S12, S19-S24)."""

    FEATURES = frozenset(
        {
            "navigation.indexes",
            "navigation.tabs",
            "navigation.instant",
            "navigation.instant.prefetch",
            "navigation.instant.progress",
            "navigation.footer",
            "navigation.path",
            "navigation.sections",
            "navigation.top",
            "search.highlight",
            "search.suggest",
            "toc.follow",
            "content.code.copy",
            "content.code.annotate",
            "content.action.edit",
            "content.action.view",
            "content.action.copy",
        }
    )

    @pytest.mark.smoke
    def test_features_and_plugins(self, rendered: Path) -> None:
        """Every decided feature is on, plus branding, privacy, social and redirects."""
        _docs_only(rendered)
        config = _config(rendered)
        assert config["theme"]["logo"] == "assets/favicon.svg"
        assert config["theme"]["favicon"] == "assets/favicon.svg"
        assert (rendered / "docs/assets/favicon.svg").is_file()
        assert set(config["theme"]["features"]) == self.FEATURES
        plugins = config["plugins"]
        for name in (
            "macros",
            "git-revision-date-localized",
            "privacy",
            "gh-admonitions",
            "social",
        ):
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
            assert "full_output" not in plugins["llmstxt"]
            assert {
                "Home",
                "Getting started",
                "Guides",
                "Concepts",
                "Reference",
                "Optional",
            } <= set(sections)
            assert sections["Home"] == ["index.md"]
            assert "concepts/index.md" in sections["Concepts"]
            assert "concepts/*/*.md" in sections["Optional"]
            assert "project/**/*.md" in sections["Optional"]
            assert "index.md" in plugins["llmstxt"]["markdown_description"]
            assert plugins["mike"] == {"canonical_version": "latest"}

    @pytest.mark.regression
    def test_agents_gen_custom_domain_and_ai_docs_section(
        self, rendered: Path, tmp_path: Path
    ) -> None:
        """agents:gen emits llms.txt for custom domains and renders AI docs help."""
        _docs_only(rendered)
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        copy = tmp_path / rendered.name
        shutil.copytree(rendered, copy)
        agents_toml = copy / ".config/agents.toml"
        agents_toml.write_text(
            re.sub(
                r'(?m)^docs = ".*"$',
                'docs = "https://docs.example.com"',
                agents_toml.read_text(encoding="utf-8"),
            ),
            encoding="utf-8",
        )
        subprocess.run(
            [sys.executable, str(copy / ".config/mise/tasks/agents/gen")],
            cwd=copy,
            check=True,
            env={
                key: value for key, value in os.environ.items() if key != "VIRTUAL_ENV"
            }
            | {"MISE_TRUSTED_CONFIG_PATHS": str(copy)},
            timeout=60,
        )
        agents_md = (copy / "AGENTS.md").read_text(encoding="utf-8")
        agents_doc = (copy / "docs/project/agents/index.md").read_text(encoding="utf-8")
        assert "## Reading These Docs with AI" in agents_doc
        if answers.get("pages"):
            assert "<https://docs.example.com/latest/llms.txt>" in agents_md
            assert "Copy as Markdown" in agents_doc
        else:
            assert "/latest/llms.txt" not in agents_md

    @pytest.mark.sanity
    def test_no_mkdocs_fallback(self, rendered: Path) -> None:
        """The docs block has no MkDocs swap, and docs:gen replaces gen-files."""
        _docs_only(rendered)
        docs = _blocks(rendered)["docs"]
        assert "swap" not in docs
        assert (rendered / ".config/mise/tasks/docs/gen").is_file()
        assert os.access(rendered / ".config/mise/tasks/docs/gen", os.X_OK)

    @pytest.mark.regression
    def test_gates(self, rendered: Path) -> None:
        """docs:links, docs:links-external, docs:prose, docs:lint, and docs:test-e2e."""
        _docs_only(rendered)
        tasks = tomllib.loads(
            (rendered / ".config/mise/config.toml").read_text(encoding="utf-8")
        )["tasks"]
        assert tasks["docs:build"]["depends"] == ["docs:gen"]
        build = tasks["docs:build"]["run"]
        assert "--strict" in (build if isinstance(build, str) else " ".join(build))
        assert "--offline --include-fragments" in tasks["docs:links"]["run"]
        external = tasks["docs:links-external"]["run"]
        assert "--max-cache-age 7d" in external
        assert "405..=409,411..=599" in external
        assert "vale" in tasks["docs:prose"]["run"]
        assert tasks["docs:lint"]["depends"] == ["docs:prose"]
        assert "docs:test-int" not in tasks
        e2e = tasks["docs:test-e2e"]["run"]
        assert "DOCS_E2E_SKIP_BUILD" in e2e
        assert "--skip-deps docs:links" in e2e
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
            "/docs/reference/packages/",
            "/docs/examples/",
            "/docs/api/",
            "/docs/reference/configuration.md",
            "/.cache/",
        ):
            assert path in ignore, path

    @pytest.mark.regression
    def test_lint_guards_template_comments(self, rendered: Path) -> None:
        """core:lint rejects unstripped TEMPLATE:* comments left under docs/."""
        lint = (rendered / ".config/mise/tasks/core/lint").read_text(encoding="utf-8")
        assert 'template_marker="<!-- ""TEMPLATE:"' in lint
        assert "--untracked" in lint
        assert ":(glob)docs/**/*.md" in lint

    @pytest.mark.regression
    def test_hand_authored_docs_use_portable_markdown(self, rendered: Path) -> None:
        """Rendered docs avoid generator-only syntax and HTML breaks in Mermaid."""
        _docs_only(rendered)
        non_portable = re.compile(r'^(?:!!!|\?\?\?)\s|^===\s+"|# \(\d+\)!', re.M)
        mermaid = re.compile(r"```mermaid\n(.*?)```", re.S)
        for path in sorted((rendered / "docs").rglob("*.md")):
            text = path.read_text(encoding="utf-8")
            assert not non_portable.search(text), path.relative_to(rendered)
            for block in mermaid.findall(text):
                assert "<br" not in block, path.relative_to(rendered)

    @pytest.mark.regression
    def test_hand_authored_docs_have_frontmatter(self, rendered: Path) -> None:
        """Rendered docs pages declare valid YAML title and description frontmatter."""
        _docs_only(rendered)
        for path in sorted((rendered / "docs").rglob("*.md")):
            text = path.read_text(encoding="utf-8")
            assert text.startswith("---\n"), path.relative_to(rendered)
            head = text.split("\n---\n", 1)[0][4:]
            data = yaml.safe_load(head)
            assert isinstance(data, dict), path.relative_to(rendered)
            assert isinstance(data.get("title"), str), path.relative_to(rendered)
            assert data["title"], path.relative_to(rendered)
            assert isinstance(data.get("description"), str), path.relative_to(rendered)
            assert data["description"], path.relative_to(rendered)

    @pytest.mark.sanity
    def test_install_tabs_uses_portable_headings(
        self, rendered: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """install_tabs() emits ### headings, cd step, and unique crates tabs."""
        _docs_only(rendered)
        spec = importlib.util.spec_from_file_location(
            "rendered_macros", rendered / "docs/.scripts/macros.py"
        )
        assert spec is not None
        assert spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        out = module.install_tabs()
        assert "### From source" in out
        assert '=== "' not in out
        repo_dir = module.REPO_BLOB.rsplit("/blob/", 1)[0].rsplit("/", 1)[-1]
        assert f"\ncd {repo_dir}\n" in out
        # Duplicate crates channels (rust lib + cli) get distinct headings.
        sys.path.insert(0, str(rendered / ".config/mise/tasks/repo"))
        try:
            readme_mod = importlib.import_module("_readme")
        finally:
            sys.path.pop(0)
        monkeypatch.setattr(
            readme_mod,
            "_channels",
            lambda _p, _r: [
                ("crates", "Lib:", ["cargo add demo-core"]),
                ("crates", "CLI:", ["cargo install demo"]),
            ],
        )
        deduped = module.install_tabs()
        assert "### crates.io\n" in deduped
        assert "### crates.io (CLI)\n" in deduped
        assert deduped.count("### crates.io\n") == 1

    @pytest.mark.regression
    def test_index_has_h1_inside_hero_and_rumdl_allows_it(self, rendered: Path) -> None:
        """docs/index.md includes an H1 inside the hero div and rumdl ignores MD041."""
        _docs_only(rendered)
        index = (rendered / "docs/index.md").read_text(encoding="utf-8")
        hero = index.split('<div class="hero" markdown>', 1)[1].split("</div>", 1)[0]
        assert re.search(r"(?m)^# .+", hero)
        rumdl = tomllib.loads(
            (rendered / ".config/rumdl.toml").read_text(encoding="utf-8")
        )
        assert "MD041" in rumdl["per-file-ignores"]["docs/index.md"]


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
        assert "| `CHANGED_ONLY` |" in page
        assert "| `CORE_HOOKS` |" not in page
        blocks = _blocks(rendered)
        py_src = (
            rendered / blocks["python"]["folder"] / "src"
            if "python" in blocks
            else rendered / "src"
        )
        has_settings = py_src.is_dir() and any(py_src.glob("*/settings.py"))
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
            text = (rendered / f"docs/reference/packages/{name}.md").read_text(
                encoding="utf-8"
            )
            assert text.startswith("---\ntitle: "), name
            assert "SPDX-License-Identifier" not in text, name
        assert (rendered / "docs/reference/packages/index.md").is_file() == bool(
            packages
        )
        if (rendered / "examples").is_dir():
            index = (rendered / "docs/examples/index.md").read_text(encoding="utf-8")
            for readme in (rendered / "examples").glob("*/README.md"):
                assert f"]({readme.parent.name}.md)" in index
                page = rendered / f"docs/examples/{readme.parent.name}.md"
                assert "hello-agentic:demo-file" not in page.read_text(encoding="utf-8")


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
            "docs_gen", str(root / ".config/mise/tasks/docs/gen")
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
        out = docs_gen_module.adapt_readme(
            text, "crates/core", "reference/packages/rust.md"
        )
        assert "![Logo](https://x/l.svg#only-light)" in out
        assert "![Logo](https://x/d.svg#only-dark)" in out

    @pytest.mark.sanity
    def test_alert(self, docs_gen_module: Any) -> None:
        """GitHub alerts stay portable GFM for Zensical's gh-admonitions plugin."""
        out = docs_gen_module.adapt_readme(
            "> [!WARNING]\n> Mind the gap.\n", "x", "reference/packages/x.md"
        )
        assert out.startswith("> [!WARNING]\n> Mind the gap.")
        assert (
            docs_gen_module._summary(["> [!NOTE]", "> Heads up.", "", "Real summary."])
            == "Real summary."
        )

    @pytest.mark.regression
    def test_links(self, docs_gen_module: Any) -> None:
        """Root files with a site page link to it; other files link to GitHub."""
        out = docs_gen_module.adapt_readme(
            "[c](../../.github/CONTRIBUTING.md) [s](src/lib.rs) [x](https://e.com)\n",
            "crates/core",
            "reference/packages/rust.md",
        )
        assert "[c](../../project/contributing.md)" in out
        assert "/blob/main/crates/core/src/lib.rs)" in out
        assert "[x](https://e.com)" in out

    @pytest.mark.regression
    def test_macros_local_assets_examples_and_inline_code(
        self, docs_gen_module: Any
    ) -> None:
        """macros.rewrite_links keeps assets/examples local and skips inline code."""
        macros = sys.modules.get("macros")
        if macros is None:
            macros = importlib.import_module("macros")
        asset = macros.rewrite_links(
            "![](docs/assets/logo-light.svg#only-light)", "", "index.md"
        )
        assert asset == "![](assets/logo-light.svg#only-light)"
        ex_topic = macros.rewrite_links(
            "[Top](../top-words/) [All](../) [Code](main.py)",
            "examples/text-stats",
            "examples/text-stats.md",
        )
        assert "[Top](../examples/top-words.md)" in ex_topic
        assert "[All](../examples/index.md)" in ex_topic
        assert "/blob/main/examples/text-stats/main.py)" in ex_topic
        inline = macros.rewrite_links(
            "Keep `[a](b.py)` literal, rewrite [`c`](examples/text-stats/).",
            "",
            "project/developing.md",
        )
        assert "`[a](b.py)`" in inline
        assert "[`c`](../examples/text-stats.md)" in inline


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
        """Blog, roadmap, adopters and errors pages render and sit in the nav."""
        pages = _pages(_config(opt_ins)["nav"])
        for page in (
            "blog/index.md",
            "project/roadmap.md",
            "project/adopters.md",
            "reference/errors.md",
        ):
            assert page in pages, page
            assert (opt_ins / "docs" / page).is_file(), page
        assert any((opt_ins / "docs/blog/posts").glob("*.md"))

    @pytest.mark.sanity
    def test_gh_admonitions_renders_all_gfm_alerts(self, opt_ins: Path) -> None:
        """Zensical's gh-admonitions plugin renders all five GFM alert kinds."""
        parsed = parse_zensical_config(str(opt_ins / "zensical.toml"))
        md = markdown.Markdown(
            extensions=parsed["markdown_extensions"],
            extension_configs=parsed["mdx_configs"],
        )
        for kind, cls in (
            ("NOTE", "note"),
            ("TIP", "tip"),
            ("IMPORTANT", "important"),
            ("WARNING", "warning"),
            ("CAUTION", "caution"),
        ):
            md.reset()
            html = md.convert(f"> [!{kind}]\n> Alert body for {kind}.")
            assert f'class="admonition {cls}"' in html, kind
        md.reset()
        legacy = md.convert("!!! note\n    Legacy admonition.")
        assert 'class="admonition note"' in legacy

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
        assert config["extra"]["consent"]["actions"] == ["accept", "reject", "manage"]

    @pytest.mark.sanity
    def test_custom_analytics_provider(self, tmp_path: Path) -> None:
        """Custom analytics disables consent and configures the overrides hook."""
        custom = render_example(
            "python",
            destination=tmp_path / "custom-analytics",
            skip_tasks=True,
            overrides={
                "docs_analytics": True,
                "docs_analytics_provider": "custom",
            },
        )
        config = _config(custom)
        assert config["extra"]["analytics"] == {"provider": "custom"}
        assert "consent" not in config["extra"]
        assert config["theme"]["custom_dir"] == "docs/overrides"
        assert "overrides/" in config["exclude_docs"]
        hook = custom / "docs/overrides/partials/integrations/analytics/custom.html"
        assert hook.is_file()
        assert "location$.subscribe" in hook.read_text(encoding="utf-8")

    @pytest.mark.regression
    def test_site_pages_gates_adopters_and_roadmap(
        self, opt_ins: Path, rendered: Path
    ) -> None:
        """SITE_PAGES includes ADOPTERS/ROADMAP only when roadmap is enabled."""
        _docs_only(rendered)
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        macros_off = (rendered / "docs/.scripts/macros.py").read_text(encoding="utf-8")
        if not answers.get("roadmap"):
            assert '"ADOPTERS.md"' not in macros_off
            assert '"ROADMAP.md"' not in macros_off
        macros_on = (opt_ins / "docs/.scripts/macros.py").read_text(encoding="utf-8")
        assert '"ADOPTERS.md": "project/adopters.md"' in macros_on
        assert '"ROADMAP.md": "project/roadmap.md"' in macros_on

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
