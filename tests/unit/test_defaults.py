# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""Unit tests for org .github defaults rendering (src/hello_agentic/defaults.py)."""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

import pytest
import yaml

from hello_agentic import defaults

pytestmark = pytest.mark.unit


class TestRenderDefaults:
    """Test suite for render_defaults."""

    @pytest.mark.smoke
    def test_renders_defaults_and_copies_licenses(self, tmp_path: Path) -> None:
        """render_defaults renders templates and copies LICENSE and LICENSES."""
        dest = defaults.render_defaults(
            tmp_path / "out",
            answers={"owner": "acme", "is_org": False, "funding": ""},
        )
        assert dest == tmp_path / "out"
        assert (dest / "SECURITY.md").is_file()
        assert (dest / "CONTRIBUTING.md").is_file()
        assert (dest / "REUSE.toml").is_file()
        assert (dest / "LICENSE").is_file()
        assert (dest / "LICENSES").is_dir()
        assert "acme" in (dest / "README.md").read_text(encoding="utf-8")

    @pytest.mark.sanity
    def test_recreates_existing_destination(self, tmp_path: Path) -> None:
        """Existing destination content is removed before re-rendering."""
        dest = tmp_path / "out"
        dest.mkdir()
        stale = dest / "stale.txt"
        stale.write_text("stale\n", encoding="utf-8")
        defaults.render_defaults(dest, answers={"owner": "acme"})
        assert not stale.exists()
        assert (dest / "README.md").is_file()

    @pytest.mark.sanity
    def test_is_org_and_funding_render_conditional_paths(self, tmp_path: Path) -> None:
        """Conditional filenames render iff is_org / funding are truthy."""
        plain = defaults.render_defaults(
            tmp_path / "plain", answers={"owner": "u", "is_org": False, "funding": ""}
        )
        assert not (plain / "profile/README.md").exists()
        assert not (plain / ".github/DISCUSSION_TEMPLATE/q-and-a.yml").exists()
        assert not (plain / ".github/FUNDING.yml").exists()

        org = defaults.render_defaults(
            tmp_path / "org",
            answers={"owner": "acme", "is_org": True, "funding": "github: acme"},
        )
        assert (org / "profile/README.md").is_file()
        assert (org / ".github/DISCUSSION_TEMPLATE/q-and-a.yml").is_file()
        assert (org / ".github/FUNDING.yml").is_file()

    @pytest.mark.sanity
    def test_loads_default_answers_when_none(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """answers=None reads DEFAULTS_ANSWERS."""
        answers_file = tmp_path / "defaults.yml"
        answers_file.write_text("owner: from-file\nis_org: false\n", encoding="utf-8")
        monkeypatch.setattr(defaults, "DEFAULTS_ANSWERS", answers_file)
        dest = defaults.render_defaults(tmp_path / "out")
        assert "from-file" in (dest / "README.md").read_text(encoding="utf-8")

    @pytest.mark.regression
    @pytest.mark.parametrize(
        "bad_name",
        ["../escape.txt", "sub/../../escape.txt", r"sub\escape.txt"],
    )
    def test_rejects_path_traversal(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bad_name: str
    ) -> None:
        """Rendered defaults paths escaping the destination raise ValueError."""
        src = tmp_path / "defaults_src"
        src.mkdir()
        (src / "ok.txt.jinja").write_text("hello\n", encoding="utf-8")
        monkeypatch.setattr(defaults, "DEFAULTS_DIR", src)

        class FakeTemplate:
            def render(self, _ctx: dict[str, Any]) -> str:
                return bad_name

        class FakeEnv:
            def __init__(self, **_kwargs: Any) -> None:
                pass

            def from_string(self, _s: str) -> FakeTemplate:
                return FakeTemplate()

            def get_template(self, _name: str) -> FakeTemplate:
                return FakeTemplate()

        monkeypatch.setattr(defaults, "Environment", FakeEnv)
        with pytest.raises(ValueError, match="unsafe defaults output path"):
            defaults.render_defaults(tmp_path / "out", answers={"owner": "x"})

    @pytest.mark.sanity
    @pytest.mark.parametrize(
        ("is_org", "funding", "expected_tail"),
        [
            (
                False,
                "",
                (
                    "[private vulnerability report form]"
                    "(.github/VULNERABILITY_REPORT.yml) and the issue forms."
                ),
            ),
            (
                False,
                "acme",
                "the issue forms and the sponsor button.",
            ),
            (
                True,
                "",
                (
                    "[organization profile](profile/README.md) and "
                    "[Q&A discussion form](.github/DISCUSSION_TEMPLATE/q-and-a.yml)."
                ),
            ),
            (
                True,
                "acme",
                (
                    "[Q&A discussion form](.github/DISCUSSION_TEMPLATE/q-and-a.yml) "
                    "and the sponsor button."
                ),
            ),
        ],
    )
    def test_readme_conjunction_all_org_funding_combinations(
        self, tmp_path: Path, is_org: bool, funding: str, expected_tail: str
    ) -> None:
        """README.md joins its list with ', ' and 'and' for all combinations."""
        dest = defaults.render_defaults(
            tmp_path / "out",
            answers={"owner": "acme", "is_org": is_org, "funding": funding},
        )
        readme = (dest / "README.md").read_text(encoding="utf-8")
        assert expected_tail in readme

    @pytest.mark.sanity
    def test_pr_template_clean_and_reuse_covers_it(self, tmp_path: Path) -> None:
        """PR template has no SPDX comment and REUSE.toml covers it."""
        dest = defaults.render_defaults(
            tmp_path / "out",
            answers={"owner": "acme", "is_org": False, "funding": ""},
        )
        pr_template = (dest / ".github/PULL_REQUEST_TEMPLATE.md").read_text(
            encoding="utf-8"
        )
        assert pr_template.startswith("## Description\n")
        for forbidden in ("SPDX-", "Do not edit", "Generated by"):
            assert forbidden not in pr_template

        reuse_text = (dest / "REUSE.toml").read_text(encoding="utf-8")
        assert reuse_text.startswith("# SPDX-" + "License-Identifier: Apache-2.0\n")
        assert defaults.GENERATED in reuse_text
        parsed = tomllib.loads(reuse_text)
        assert parsed["SPDX-PackageName"] == "acme/.github"
        assert parsed["annotations"][0]["path"] == [".github/PULL_REQUEST_TEMPLATE.md"]

    @pytest.mark.sanity
    def test_generated_notices_and_softened_fallback_wording(
        self, tmp_path: Path
    ) -> None:
        """Generated notices appear and non-template fallback wording is softened."""
        dest = defaults.render_defaults(
            tmp_path / "out",
            answers={"owner": "acme", "is_org": False, "funding": ""},
        )
        for doc in ("CONTRIBUTING.md", "SECURITY.md", "SUPPORT.md"):
            assert defaults.GENERATED in (dest / doc).read_text(encoding="utf-8"), doc

        contributing = (dest / "CONTRIBUTING.md").read_text(encoding="utf-8")
        assert "repositories using [mise]" in contributing
        assert "Where required by the repository" in contributing
        assert "Apache-2.0 unless" not in contributing

        pr_template = (dest / ".github/PULL_REQUEST_TEMPLATE.md").read_text(
            encoding="utf-8"
        )
        assert "where required by the repository" in pr_template

        bug_form = yaml.safe_load(
            (dest / ".github/ISSUE_TEMPLATE/bug_report.yml").read_text(encoding="utf-8")
        )
        assert bug_form["labels"] == ["bug"]
        assert (
            "https://github.com/acme/.github/blob/main/SECURITY.md"
            in bug_form["body"][0]["attributes"]["value"]
        )
        fields = {item["id"]: item for item in bug_form["body"] if "id" in item}
        assert fields["logs"]["validations"]["required"] is False
        assert fields["screenshots"]["validations"]["required"] is False
