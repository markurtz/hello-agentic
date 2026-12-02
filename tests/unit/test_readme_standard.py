# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
Unit tests for the README standard module (.config/mise/tasks/repo/_readme.py).

The module is loaded from the repository root, which ``mise run self`` keeps
equal to the template, so these tests run without rendering.
"""

from __future__ import annotations

import dataclasses
import re
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from hello_agentic.render import ROOT_DIR, readme_module, readme_text

pytestmark = pytest.mark.unit


@pytest.fixture(scope="module")
def std() -> ModuleType:
    """The README standard module."""
    module = readme_module(ROOT_DIR)
    assert module is not None
    return module


def _project(std: ModuleType, **changes: Any) -> Any:
    """A general-size project with every workflow, changed by ``changes``."""
    base = std.Project(
        name="demo",
        repo="https://github.com/acme/demo",
        docs="https://acme.github.io/demo",
        tagline="A demo",
        size="general",
        primary="python",
        status="",
        bestpractices_id="",
        logo_light="",
        logo_dark="",
        publish=(),
        pypi_index="pypi",
        packages=(),
        files=frozenset(
            {
                ".github/workflows/main.yml",
                ".github/workflows/agents-verify.yml",
                "scorecard",
                "AGENTS.md",
                ".github/AI_POLICY.md",
                ".github/CODE_OF_CONDUCT.md",
                "DEVELOPING.md",
            }
        ),
        ci_workflow="main.yml",
        extra_badges=(),
        requirements=(),
        discussions=False,
        private_reporting=True,
    )
    return dataclasses.replace(base, **changes)


def _alts(std: ModuleType, project: Any) -> list[list[str]]:
    return [[alt for alt, _, _ in row] for row in std.badge_rows(project)]


class TestBadges:
    """Test suite for the badge rows."""

    @pytest.mark.smoke
    def test_minimal(self, std: ModuleType) -> None:
        """Minimal gets the release, CI and license badges on one row."""
        project = _project(std, size="minimal", bestpractices_id="42")
        assert _alts(std, project) == [
            ["GitHub Release"],
            ["CI"],
            ["License: Apache 2.0"],
        ]
        html = std.badges(project)
        assert "<br/>" not in html
        assert "main.yml/badge.svg?branch=main" in html
        assert 'License-Apache%202.0-blue"' in html

    @pytest.mark.sanity
    def test_general(self, std: ModuleType) -> None:
        """General adds Scorecard and Agent-ready; omits external REUSE API badge."""
        html = std.badges(_project(std))
        assert _alts(std, _project(std)) == [
            ["GitHub Release"],
            ["CI", "OpenSSF Scorecard", "Agent-ready"],
            ["License: Apache 2.0"],
        ]
        assert "<br/>" in html
        assert "agents-verify.yml/badge.svg?branch=main" in html
        assert "api.reuse.software" not in html
        assert "Issues" not in html

    @pytest.mark.sanity
    def test_python_published(self, std: ModuleType) -> None:
        """A PyPI package swaps the release badge for its version and Pythons."""
        package = std.Package("demo", ".", "pypi", "python")
        project = _project(std, size="python", packages=(package,))
        assert _alts(std, project)[0] == ["PyPI version", "Python versions"]

    @pytest.mark.sanity
    def test_testpypi_keeps_release(self, std: ModuleType) -> None:
        """TestPyPI releases have no PyPI page, so the release badge stays."""
        package = std.Package("demo", ".", "pypi", "python")
        project = _project(std, packages=(package,), pypi_index="testpypi")
        assert _alts(std, project)[0] == ["GitHub Release"]

    @pytest.mark.sanity
    def test_polyglot_registries(self, std: ModuleType) -> None:
        """Each published registry gets one badge row entry."""
        packages = (
            std.Package("demo", ".", "pypi", "python"),
            std.Package("demo-core", "crates/core", "crates", "rust"),
            std.Package("demo", "crates/cli", "crates", "cli"),
            std.Package("@acme/demo", "crates/wasm", "npm", "node"),
            std.Package("demo-api", "apps/api", "", "python"),
        )
        project = _project(std, size="polyglot", packages=packages)
        assert _alts(std, project)[0] == [
            "PyPI version",
            "Python versions",
            "crates.io",
            "npm",
        ]

    @pytest.mark.regression
    @pytest.mark.parametrize(("ident", "shown"), [("", False), ("12345", True)])
    def test_best_practices(self, std: ModuleType, ident: str, shown: bool) -> None:
        """The Best Practices badge shows only once the project has an id."""
        html = std.badges(_project(std, bestpractices_id=ident))
        assert ("bestpractices.dev/projects/12345/badge" in html) is shown
        assert ("OpenSSF Best Practices" in html) is shown

    @pytest.mark.sanity
    def test_extra_badges(self, std: ModuleType) -> None:
        """Extra badges join the row they name."""
        extra = (("package", "Built with copier", "https://img", "https://link"),)
        rows = _alts(std, _project(std, extra_badges=extra))
        assert rows[0] == ["GitHub Release", "Built with copier"]

    @pytest.mark.sanity
    def test_every_badge_links(self, std: ModuleType) -> None:
        """Every badge has alt text and a link."""
        html = std.badges(_project(std, bestpractices_id="1"))
        assert html.count("<img ") == html.count("<a href=") == html.count('alt="')


class TestLinks:
    """Test suite for the link row."""

    @pytest.mark.regression
    @pytest.mark.parametrize("discussions", [False, True])
    def test_discussions(self, std: ModuleType, discussions: bool) -> None:
        """Discussions are linked only when they are on."""
        html = std.links(_project(std, discussions=discussions))
        assert ("Discussions" in html) is discussions
        assert "Changelog" in html

    @pytest.mark.sanity
    def test_examples(self, std: ModuleType) -> None:
        """Examples link to the docs page when there is a docs site."""
        files = _project(std).files | {"examples", "zensical.toml"}
        html = std.links(_project(std, files=files))
        assert "https://acme.github.io/demo/latest/examples/" in html

    @pytest.mark.regression
    def test_roadmap_link_routing(self, std: ModuleType) -> None:
        """Roadmap links to the docs page, ROADMAP.md blob, or milestones."""
        base = _project(std)
        assert "https://github.com/acme/demo/milestones" in std.links(base)
        blob = _project(std, files=base.files | {"ROADMAP.md"})
        assert "https://github.com/acme/demo/blob/main/ROADMAP.md" in std.links(blob)
        site = _project(std, files=base.files | {"ROADMAP.md", "zensical.toml"})
        assert "https://acme.github.io/demo/latest/project/roadmap/" in std.links(site)

    @pytest.mark.regression
    def test_non_versioned_docs_urls_omit_latest(self, std: ModuleType) -> None:
        """When pages=false, GitHub tree docs URLs do not get a /latest/ prefix."""
        files = _project(std).files | {"zensical.toml", "examples", "ROADMAP.md"}
        project = _project(
            std,
            docs="https://github.com/acme/demo/tree/main/docs",
            files=files,
        )
        links_html = std.links(project)
        assert "https://github.com/acme/demo/tree/main/docs/examples/" in links_html
        assert (
            "https://github.com/acme/demo/tree/main/docs/project/roadmap/" in links_html
        )
        docs_md = std.docs(project)
        assert "https://github.com/acme/demo/tree/main/docs/concepts/" in docs_md
        assert "/latest/concepts/" not in docs_md


class TestRegions:
    """Test suite for the other regions."""

    @pytest.mark.sanity
    def test_header_logo_uses_h1(self, std: ModuleType) -> None:
        """A logo header wraps <picture> in <h1> instead of <p>."""
        html = std.header(
            _project(
                std,
                logo_light="assets/logo-light.svg",
                logo_dark="assets/logo-dark.svg",
            )
        )
        assert html.startswith('<h1 align="center">\n  <picture>')
        assert "</h1>" in html
        assert '<img alt="demo"' in html

    @pytest.mark.sanity
    def test_status(self, std: ModuleType, tmp_path: Path) -> None:
        """A status renders as a GitHub note; none renders nothing."""
        regions = std.render(_project(std, status="Pre-1.0."), tmp_path)
        assert regions["status"] == "> [!NOTE]\n> Pre-1.0."
        assert std.render(_project(std), tmp_path)["status"] == ""

    @pytest.mark.sanity
    def test_packages_table(self, std: ModuleType) -> None:
        """One package has no table; several get one row each."""
        one = (std.Package("demo", ".", "pypi", "python"),)
        assert std.packages_table(_project(std, packages=one)) == ""
        two = (*one, std.Package("demo-api", "apps/api", "", "python"))
        table = std.packages_table(_project(std, packages=two))
        assert table.startswith("## Packages")
        assert "| `apps/api/` | app, not published |" in table
        assert ".config" not in table

    @pytest.mark.sanity
    def test_install_order(self, std: ModuleType, tmp_path: Path) -> None:
        """The primary channel comes first, after the requirements line."""
        packages = (
            std.Package("demo", ".", "pypi", "python"),
            std.Package("demo-core", "crates/core", "crates", "rust"),
        )
        project = _project(
            std,
            primary="rust",
            packages=packages,
            requirements=("Python >=3.11", "Rust 1.98+ (MSRV)"),
        )
        text = std.install(project, tmp_path)
        assert text.startswith(
            "## Installation\n\nRequires Python >=3.11 and Rust 1.98+ (MSRV)."
        )
        assert text.index("cargo add demo-core") < text.index("uv add demo")
        assert std.install(_project(std), tmp_path) == ""

    @pytest.mark.regression
    def test_cli_install_channels(self, std: ModuleType, tmp_path: Path) -> None:
        """CLI install section reads dist-workspace.toml with sh + PowerShell."""
        (tmp_path / "dist-workspace.toml").write_text(
            '[dist]\ninstallers = ["shell", "powershell"]\n',
            encoding="utf-8",
        )
        project = _project(
            std,
            packages=(std.Package("demo", "crates/cli", "crates", "cli"),),
        )
        text = std.install(project, tmp_path)
        assert "cargo install demo" in text
        assert "download/demo-installer.sh | sh" in text
        assert "download/demo-installer.ps1 | iex" in text

    @pytest.mark.sanity
    def test_docs(self, std: ModuleType) -> None:
        """Documentation links Concepts and points to site llms.txt."""
        files = _project(std).files | {"zensical.toml", "llms.txt"}
        text = std.docs(_project(std, files=files))
        assert "- [Concepts](https://acme.github.io/demo/latest/concepts/):" in text
        assert "use-with-ai" not in text
        assert (
            "- [llms.txt](https://acme.github.io/demo/latest/llms.txt): "
            "the docs index for AI agents (every page also has a Markdown copy)."
        ) in text
        assert "llms-full.txt" not in text

    @pytest.mark.regression
    def test_docs_already_latest_and_non_versioned_llms(self, std: ModuleType) -> None:
        """Docs URLs already ending in /latest and pages=false omit extra /latest."""
        files = _project(std).files | {"zensical.toml", "mike", "examples", "llms.txt"}
        already_latest = std.docs(
            _project(std, docs="https://docs.example.com/latest/", files=files)
        )
        assert "/latest/latest/" not in already_latest
        assert (
            "- [Concepts](https://docs.example.com/latest/concepts/):" in already_latest
        )
        assert (
            "- [Examples](https://docs.example.com/latest/examples/):" in already_latest
        )
        assert (
            "- [llms.txt](https://docs.example.com/latest/llms.txt):" in already_latest
        )
        non_versioned_files = _project(std).files | {"zensical.toml", "llms.txt"}
        non_versioned = std.docs(
            _project(
                std,
                docs="https://github.com/acme/demo/tree/main/docs",
                files=non_versioned_files,
            )
        )
        assert "/latest/" not in non_versioned
        assert (
            "- [llms.txt](https://github.com/acme/demo/tree/main/docs/llms.txt):"
            in non_versioned
        )

    @pytest.mark.regression
    def test_ghcr_api_image_in_install_and_packages(
        self, std: ModuleType, tmp_path: Path
    ) -> None:
        """apps/api/Dockerfile with ghcr adds -api install and package links."""
        api_pkg = std.Package("demo-api", "apps/api", "", "python")
        root_pkg = std.Package("demo", ".", "pypi", "python")
        project = _project(
            std,
            publish=("ghcr",),
            packages=(root_pkg, api_pkg),
            files=_project(std).files | {"apps/api/Dockerfile"},
        )
        install_md = std.install(project, tmp_path)
        assert "docker run --rm -p 8000:8000 ghcr.io/acme/demo-api:latest" in install_md
        table = std.packages_table(project)
        assert "[GHCR](https://github.com/acme/demo/pkgs/container/demo-api)" in table

    @pytest.mark.regression
    def test_cff_unquote_and_nested_fields(self, std: ModuleType) -> None:
        """_unquote decodes JSON/YAML escapes; _cff ignores nested lists/mappings."""
        assert std._unquote(r'"A & \"B\" \u0026 \u0027C\u0027"') == "A & \"B\" & 'C'"
        assert std._unquote("'It''s fine'") == "It's fine"
        cff = "\n".join(
            (
                'title: "Demo"',
                "authors:",
                '  - family-names: "Kurtz"',
                '    given-names: "Mark"',
                "    affiliations:",
                '      - "Example Institute"',
                "preferred-citation:",
                '  type: "conference-paper"',
                '  title: "Paper & \\"Title\\""',
                "  keywords:",
                '    - "python"',
                "  identifiers:",
                '    - type: "doi"',
                '      value: "10.1000/xyz"',
                "  conference:",
                '    name: "Conf"',
                '    url: "https://conf.example.com"',
                "  authors:",
                '    - family-names: "Lovelace"',
                '      given-names: "Ada"',
                "      affiliations:",
                '        - "Oxford"',
                '  doi: "10.1000/paper"',
            )
        )
        parsed = std._cff(cff)
        assert parsed["authors"] == ["Kurtz, Mark"]
        pref = parsed["preferred-citation"]
        assert pref["type"] == "conference-paper"
        assert pref["title"] == 'Paper & "Title"'
        assert pref["authors"] == ["Lovelace, Ada"]
        assert pref["doi"] == "10.1000/paper"
        assert "url" not in pref
        assert "- type" not in pref

    @pytest.mark.regression
    def test_cff_same_indent_sequences(self, std: ModuleType) -> None:
        """_cff ignores same-indent affiliations and parses compact pref authors."""
        cff = "\n".join(
            (
                'title: "Edge Test"',
                "authors:",
                '  - name: "Org Author"',
                "    affiliations:",
                '    - address: "123 Main"',
                '      name: "Sub Affiliation Name"',
                '    - name: "Second Affiliation"',
                '  - name: "Second Author"',
                "preferred-citation:",
                '  type: "article"',
                '  title: "Compact Sequences"',
                "  authors:",
                '  - family-names: "Hopper"',
                '    given-names: "Grace"',
                "    affiliations:",
                '    - address: "123 Main"',
                '      name: "Navy"',
                '  - family-names: "Lovelace"',
                '    given-names: "Ada"',
                '  doi: "10.1000/paper"',
            )
        )
        parsed = std._cff(cff)
        assert parsed["authors"] == ["Org Author", "Second Author"]
        pref = parsed["preferred-citation"]
        assert pref["authors"] == ["Hopper, Grace", "Lovelace, Ada"]
        assert pref["doi"] == "10.1000/paper"
        assert "- family-names" not in pref

    @pytest.mark.sanity
    def test_contributing_links_existing_files(self, std: ModuleType) -> None:
        """Policy files are linked only when the repo has them."""
        text = std.contributing(_project(std, files=frozenset()))
        assert "AI_POLICY" not in text
        assert "mise trust && mise run setup" in text
        assert "AI_POLICY" in std.contributing(_project(std))

    @pytest.mark.regression
    def test_citation_from_cff(self, std: ModuleType, tmp_path: Path) -> None:
        """The BibTeX entry is built from CITATION.cff, never by hand."""
        cff = "\n".join(
            (
                'title: "Demo"',
                "version: 1.2.3",
                'doi: "10.5281/zenodo.1234"',
                "authors:",
                '  - given-names: "Ada"',
                '    family-names: "Lovelace"',
                '  - name: "Acme"',
                'repository-code: "https://github.com/acme/demo"',
                "date-released: 2025-01-02",
            )
        )
        (tmp_path / "CITATION.cff").write_text(cff + "\n", encoding="utf-8")
        text = std.citation(_project(std), tmp_path)
        assert "@software{demo," in text
        assert "author = {Lovelace, Ada and Acme}" in text
        assert "version = {1.2.3}" in text
        assert "year = {2025}" in text
        assert "doi = {10.5281/zenodo.1234}" in text
        assert std.citation(_project(std), tmp_path / "missing") == ""

    @pytest.mark.regression
    @pytest.mark.parametrize("inline_json", [True, False])
    def test_citation_preferred_citation(
        self, std: ModuleType, tmp_path: Path, inline_json: bool
    ) -> None:
        """preferred-citation overrides entry type, title, authors, and fields."""
        pref = (
            'preferred-citation: {"authors": [{"family-names": "Hopper", '
            '"given-names": "Grace"}], "doi": "10.1000/paper", '
            '"journal": "J. Compilers", "title": "On Compilers", '
            '"type": "article", "url": "https://example.com/paper", "year": 1952}'
            if inline_json
            else "\n".join(
                (
                    "preferred-citation:",
                    "  type: article",
                    '  title: "On Compilers"',
                    "  authors:",
                    '    - given-names: "Grace"',
                    '      family-names: "Hopper"',
                    '  journal: "J. Compilers"',
                    "  year: 1952",
                    '  doi: "10.1000/paper"',
                    '  url: "https://example.com/paper"',
                )
            )
        )
        cff = "\n".join(
            (
                'title: "Demo"',
                "authors:",
                '  - name: "Acme"',
                'repository-code: "https://github.com/acme/demo"',
                pref,
            )
        )
        (tmp_path / "CITATION.cff").write_text(cff + "\n", encoding="utf-8")
        text = std.citation(_project(std), tmp_path)
        assert "@article{demo," in text
        assert "author = {Hopper, Grace}" in text
        assert "title = {On Compilers}" in text
        assert "journal = {J. Compilers}" in text
        assert "year = {1952}" in text
        assert "doi = {10.1000/paper}" in text
        assert "url = {https://example.com/paper}" in text


class TestSplice:
    """Test suite for splice."""

    TEXT = (
        "intro\n<!-- >>> hello-agentic:badges -->\nold\n"
        "<!-- <<< hello-agentic:badges -->\n"
        "mine\n<!-- >>> hello-agentic:links -->\n<!-- <<< hello-agentic:links -->\n"
    )

    @pytest.mark.smoke
    def test_replaces_marked_regions(self, std: ModuleType) -> None:
        """Marked regions get the new body; the rest is kept."""
        text = std.splice(
            self.TEXT, {"badges": "new", "links": "row", "header": "unused"}
        )
        assert "old" not in text
        assert "intro\n" in text
        assert "\nmine\n" in text
        assert (
            "<!-- >>> hello-agentic:links -->\nrow\n<!-- <<< hello-agentic:links -->"
            in text
        )
        assert "unused" not in text

    @pytest.mark.sanity
    def test_idempotent_and_empty(self, std: ModuleType) -> None:
        """A second splice changes nothing; an empty body leaves bare markers."""
        once = std.splice(self.TEXT, {"badges": "", "links": "x"})
        assert std.splice(once, {"badges": "", "links": "x"}) == once
        assert (
            "<!-- >>> hello-agentic:badges -->\n<!-- <<< hello-agentic:badges -->"
            in once
        )

    @pytest.mark.regression
    @pytest.mark.parametrize(
        "bad",
        [
            "<!-- >>> hello-agentic:badges -->\norphan\n",
            "orphan\n<!-- <<< hello-agentic:badges -->\n",
            "<!-- >>> hello-agentic:badges -->\n<!-- <<< hello-agentic:links -->\n",
            (
                "<!-- >>> hello-agentic:badges -->\n"
                "<!-- >>> hello-agentic:links -->\n"
                "<!-- <<< hello-agentic:links -->\n"
                "<!-- <<< hello-agentic:badges -->\n"
            ),
            (
                "<!-- >>> hello-agentic:badges -->\n"
                "<!-- <<< hello-agentic:badges -->\n"
                "<!-- >>> hello-agentic:badges -->\n"
                "<!-- <<< hello-agentic:badges -->\n"
            ),
        ],
    )
    def test_malformed_markers_raise(self, std: ModuleType, bad: str) -> None:
        """Unclosed, mismatched, nested, or duplicate region markers fail loudly."""
        with pytest.raises(ValueError, match="hello-agentic:"):
            std.splice(bad, {"badges": "x", "links": "y"}, filename="README.md")

    @pytest.mark.regression
    def test_fenced_and_demo_markers_allowed(self, std: ModuleType) -> None:
        """Markers in code fences, duplicate demo pairs, and omitted regions pass."""
        text = (
            "```markdown\n<!-- >>> hello-agentic:badges -->\n```\n"
            "<!-- >>> hello-agentic:demo -->\na\n<!-- <<< hello-agentic:demo -->\n"
            "<!-- >>> hello-agentic:demo -->\nb\n<!-- <<< hello-agentic:demo -->\n"
        )
        assert std.splice(text, {"badges": "new"}) == text


class TestChecks:
    """Test suite for the publish-safe and budget checks."""

    @pytest.mark.smoke
    @pytest.mark.parametrize(
        ("line", "bad"),
        [
            ("[docs](docs/index.md)", True),
            ("![logo](./logo.svg)", True),
            ('<img src="assets/logo.png">', True),
            (
                '<img srcset="https://example.com/1x.png 1x, assets/2x.png 2x">',
                True,
            ),
            (
                '<img srcset="https://a.test/1x.png 1x, https://a.test/2x.png 2x">',
                False,
            ),
            ("[ref]: CONTRIBUTING.md", True),
            ("[docs](https://example.com/docs)", False),
            ("[top](#overview)", False),
            ("`[not](a/link)`", False),
        ],
    )
    def test_links(self, std: ModuleType, line: str, bad: bool) -> None:
        """Relative links and images fail; absolute URLs and anchors pass."""
        assert bool(std.publish_problems(line + "\n")) is bad

    @pytest.mark.sanity
    def test_fences(self, std: ModuleType) -> None:
        """Mermaid and math blocks fail; links inside code blocks are ignored."""
        assert std.publish_problems("```mermaid\ngraph TD\n```\n")
        assert std.publish_problems("$$\nx\n$$\n")
        assert not std.publish_problems("```bash\n[x](relative)\n```\n")

    @pytest.mark.sanity
    def test_budget(self, std: ModuleType) -> None:
        """Long READMEs and crowded badge rows warn."""
        assert std.budget_problems("line\n" * 301)
        badges = "<!-- >>> hello-agentic:badges -->\n" + "<img>\n" * 10
        assert std.budget_problems(badges + "<!-- <<< hello-agentic:badges -->\n")
        assert not std.budget_problems("short\n")

    @pytest.mark.regression
    def test_published_readmes_root_package_json(
        self, std: ModuleType, tmp_path: Path
    ) -> None:
        """Non-private root package.json includes README.md; private excludes it."""
        (tmp_path / "README.md").write_text("# Demo\n", encoding="utf-8")
        (tmp_path / "package.json").write_text('{"private": true}\n', encoding="utf-8")
        assert std.published_readmes(tmp_path) == []
        (tmp_path / "package.json").write_text(
            '{"name": "demo", "private": false}\n', encoding="utf-8"
        )
        assert std.published_readmes(tmp_path) == [tmp_path / "README.md"]

    @pytest.mark.regression
    def test_tagline_parity(self, std: ModuleType, tmp_path: Path) -> None:
        """Root manifests whose descriptions differ fail the check."""
        (tmp_path / "pyproject.toml").write_text(
            '[project]\nname = "demo"\ndescription = "One"\n', encoding="utf-8"
        )
        (tmp_path / "package.json").write_text(
            '{"description": "Two"}', encoding="utf-8"
        )
        errors, _ = std.check(tmp_path)
        assert any("descriptions differ" in error for error in errors)


class TestGeneratorReadme:
    """The generator's own README follows the standard its renders get."""

    ORDER = (
        "Overview",
        "Why Use This Template?",
        "Comparisons",
        "Installation",
        "Template Sizes",
        "Documentation",
        "Contributing",
        "Support & Security",
        "License",
        "Citation",
    )

    @pytest.mark.sanity
    def test_regions_current(self, std: ModuleType) -> None:
        """Every managed region matches what `mise run self` writes."""
        readme = (ROOT_DIR / "README.md").read_text(encoding="utf-8")
        assert readme_text(std, ROOT_DIR) == readme

    @pytest.mark.sanity
    def test_checks_pass(self, std: ModuleType) -> None:
        """The README passes the core:readme checks without warnings."""
        assert std.check(ROOT_DIR) == ([], [])

    @pytest.mark.sanity
    def test_layout(self) -> None:
        """Sections in the standard's order, with the managed regions marked."""
        readme = (ROOT_DIR / "README.md").read_text(encoding="utf-8")
        headings = re.findall(r"^## (.+)$", readme, re.MULTILINE)
        assert tuple(headings) == self.ORDER
        for region in ("header", "badges", "links", "status", "docs", "citation"):
            assert f"<!-- >>> hello-agentic:{region} -->" in readme
        assert "Open Issues" not in readme
        assert "api.scorecard.dev" in readme
        assert "Built with copier" in readme
