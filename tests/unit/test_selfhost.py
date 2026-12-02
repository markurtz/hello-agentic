# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""Unit tests for the self-hosting overlay (src/hello_agentic/selfhost.py)."""

from __future__ import annotations

import warnings
from pathlib import Path
from typing import Any

import pytest
from copier.errors import DirtyLocalWarning

from hello_agentic import selfhost

pytestmark = pytest.mark.unit


class TestSelfFiles:
    """self_files applies each overlay to the rendered text."""

    @pytest.fixture
    def render(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
        """A fake render with one-line and multi-line arrays."""
        (tmp_path / "a.toml").write_text(
            "# SPDX-FileCopyrightText: Copyright contributors to the template project\n"
            "# Managed by markurtz/hello-agentic (version in"
            " .copier-answers.yml) — kept\n"
            'exclude = ["x"]\n',
            encoding="utf-8",
        )
        (tmp_path / "b.toml").write_text(
            'extend-exclude = [\n  "x",\n]\n', encoding="utf-8"
        )
        monkeypatch.setattr(
            selfhost,
            "SELF_HOSTED",
            {
                "a.toml": selfhost.Overlay(
                    extend={"exclude": ("y",)}, append="z = 1\n"
                ),
                "b.toml": selfhost.Overlay(extend={"extend-exclude": ("y",)}),
            },
        )
        return tmp_path

    @pytest.mark.smoke
    def test_overlays(self, render: Path) -> None:
        """Arrays grow in their own style, headers name the generator, text appends."""
        files = selfhost.self_files(render)
        assert files["a.toml"] == (
            "# SPDX-FileCopyrightText: Copyright contributors to the"
            " markurtz/hello-agentic"
            " project\n"
            "# Managed by markurtz/hello-agentic (its own render): change the template,"
            " then run `mise run self`.\n"
            'exclude = ["x", "y"]\n'
            "z = 1\n"
        )
        assert files["b.toml"] == 'extend-exclude = [\n  "x",\n  "y",\n]\n'

    @pytest.mark.regression
    def test_missing_array(self, render: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """An overlay for an array the render dropped fails loudly."""
        overlay = selfhost.Overlay(extend={"gone": ("y",)})
        monkeypatch.setattr(selfhost, "SELF_HOSTED", {"b.toml": overlay})
        with pytest.raises(ValueError, match="no gone array"):
            selfhost.self_files(render)

    @pytest.mark.sanity
    def test_replace(self, render: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """A replace pair rewrites its text, and fails when the text is gone."""
        overlay = selfhost.Overlay(replace=(('"x"', '"w"'),))
        monkeypatch.setattr(selfhost, "SELF_HOSTED", {"b.toml": overlay})
        assert (
            selfhost.self_files(render)["b.toml"] == 'extend-exclude = [\n  "w",\n]\n'
        )
        overlay = selfhost.Overlay(replace=(("nowhere", "w"),))
        monkeypatch.setattr(selfhost, "SELF_HOSTED", {"b.toml": overlay})
        with pytest.raises(ValueError, match="no 'nowhere' to replace"):
            selfhost.self_files(render)

    @pytest.mark.sanity
    def test_project_owned(self, render: Path) -> None:
        """Project-owned files become seeds; the demo package and tests are left out."""
        (render / "README.md").write_text("# Readme\n", encoding="utf-8")
        (render / "src/pkg").mkdir(parents=True)
        (render / "src/pkg/stats.py").write_text("x = 1\n", encoding="utf-8")
        files = selfhost.self_files(render)
        assert files["README.md"] == selfhost.Seed("# Readme\n")
        assert "src/pkg/stats.py" not in files

    @pytest.mark.regression
    def test_html_managed_line_rewritten(
        self, render: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """HTML comment headers from managed_html() also rewrite for self-hosting."""
        lic = "-".join(("SPDX", "License", "Identifier")) + ": Apache-2.0"
        copy = "-".join(("SPDX", "FileCopyrightText")) + ": Copyright contributors to"
        (render / "guide.md").write_text(
            "<!--\n"
            f"{lic}\n"
            f"{copy} the template project\n"
            "Managed by markurtz/hello-agentic (version in .copier-answers.yml)"
            " — local edits are kept by copier update but may conflict\n"
            "-->\n"
            "# Guide\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(selfhost, "SELF_HOSTED", {})
        files = selfhost.self_files(render)
        assert files["guide.md"] == (
            "<!--\n"
            f"{lic}\n"
            f"{copy} the markurtz/hello-agentic project\n"
            "Managed by markurtz/hello-agentic (its own render): change the template,"
            " then run `mise run self`.\n"
            "-->\n"
            "# Guide\n"
        )

    @pytest.mark.regression
    def test_single_line_html_managed_line_rewritten(
        self, render: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Single-line HTML comment headers preserve the closing delimiter."""
        (render / "note.md").write_text(
            "<!-- Managed by markurtz/hello-agentic (version in"
            " .copier-answers.yml) -->\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(selfhost, "SELF_HOSTED", {})
        files = selfhost.self_files(render)
        assert files["note.md"] == (
            "<!-- Managed by markurtz/hello-agentic (its own render):"
            " change the template,"
            " then run `mise run self`. -->\n"
        )

    @pytest.mark.sanity
    def test_ci_overlay_sets_fetch_depth_zero(self) -> None:
        """The generator ci.yml overlay sets fetch-depth: 0 on python-test/cov."""
        overlay = selfhost.SELF_HOSTED[".github/workflows/ci.yml"]
        assert overlay.replace_re
        sample = (
            "  python-test:\n"
            "    steps:\n"
            "      # Depth 2 keeps the PR merge commit's base parent"
            " for changed-line unit coverage.\n"
            "      - uses: actions/checkout@deadbeef # v7.0.1\n"
            "        with:\n"
            "          persist-credentials: false\n"
            "          fetch-depth: 2\n"
            "  python-cov:\n"
            "    steps:\n"
            "      # Depth 2 keeps the PR merge commit's base parent when available.\n"
            "      - uses: actions/checkout@deadbeef # v7.0.1\n"
            "        with:\n"
            "          persist-credentials: false\n"
            "          fetch-depth: 2\n"
        )
        updated = selfhost._overlay(".github/workflows/ci.yml", sample)
        assert "fetch-depth: 0\n  python-cov:" in updated
        assert updated.endswith("fetch-depth: 0\n")

    @pytest.mark.regression
    def test_weekly_overlay_sets_fetch_depth_zero(self) -> None:
        """The generator weekly.yml overlay sets fetch-depth: 0 on the tests job."""
        sample = (
            "  links:\n"
            "    steps:\n"
            "      - uses: actions/checkout@deadbeef # v7.0.1\n"
            "        with:\n"
            "          persist-credentials: false\n"
            "  tests:\n"
            "    name: weekly | tests (on_weekly included)\n"
            "    steps:\n"
            "      - uses: actions/checkout@deadbeef # v7.0.1\n"
            "        with:\n"
            "          persist-credentials: false\n"
            "      - uses: $/.github/actions/setup\n"
        )
        updated = selfhost._overlay(".github/workflows/weekly.yml", sample)
        links_part, tests_part = updated.split("  tests:\n", 1)
        assert "fetch-depth:" not in links_part
        assert "persist-credentials: false\n          fetch-depth: 0\n" in tests_part

    @pytest.mark.regression
    def test_agnix_overlay_excludes_generator_folders(self) -> None:
        """The generator .config/agnix.toml overlay adds GENERATOR_FOLDERS."""
        sample = (
            'severity = "Warning"\n'
            'exclude = ["node_modules/**", "docs/project/agents/**"]\n'
        )
        updated = selfhost._overlay(".config/agnix.toml", sample)
        for folder in selfhost.GENERATOR_FOLDERS:
            assert f'"{folder}"' in updated

    @pytest.mark.regression
    def test_trivy_overlay_adds_generator_folders(self) -> None:
        """The .config/trivy.yaml overlay adds GENERATOR_FOLDERS to skip-dirs."""
        sample = (
            "scan:\n"
            "  skip-dirs:\n"
            "    - .venv\n"
            "    - node_modules\n"
            "    - site\n"
            "    - target\n"
        )
        updated = selfhost._overlay(".config/trivy.yaml", sample)
        for folder in selfhost.GENERATOR_FOLDERS:
            assert f"    - {folder.removesuffix('**').rstrip('/')}\n" in updated

    @pytest.mark.regression
    def test_reuse_overlay_splits_third_party_licenses(self) -> None:
        """The REUSE.toml overlay attributes Apache-2.0 and CC-BY-SA-4.0 texts."""
        updated = selfhost._overlay("REUSE.toml", "")
        assert "Copyright 2004 The Apache Software Foundation" in updated
        assert "Copyright Creative Commons Corporation" in updated
        assert '"template/LICENSES/CC-BY-SA-4.0.txt"' in updated
        assert '"template/LICENSES/**"' not in updated

    @pytest.mark.regression
    def test_mise_config_overlay_updates_pydistcheck_comment(self) -> None:
        """The .config/mise/config.toml overlay rewrites the sdist comment."""
        sample = (
            "# hatchling always ships .gitignore in the sdist, so that "
            "one check is off for it.\n"
            "pydistcheck --ignore unexpected-files dist/hello_agentic-*.tar.gz\n"
        )
        updated = selfhost._overlay(".config/mise/config.toml", sample)
        assert (
            "[tool.pydistcheck] in pyproject.toml configures the sdist ignores."
            in updated
        )
        assert "pydistcheck dist/hello_agentic-*.tar.gz\n" in updated
        assert "--ignore unexpected-files" not in updated

    @pytest.mark.regression
    def test_precommit_overlay_keeps_gitleaks_always_run(self) -> None:
        """The pre-commit overlay scopes excludes and sets gitleaks always_run."""
        lock_re = r"^(LICENSES/|.*(?:^|/)(?:[^/]+\.lock|pnpm-lock\.yaml)$)"
        sample = (
            "fail_fast: false\n"
            "repos:\n"
            "  - repo: https://github.com/pre-commit/pre-commit-hooks\n"
            "    hooks:\n"
            "      - id: end-of-file-fixer\n"
            f"        exclude: {lock_re}\n"
            "      - id: mixed-line-ending\n"
            "        args: [--fix=lf]\n"
            f"        exclude: {lock_re}\n"
            "      - id: trailing-whitespace\n"
            "        args: [--markdown-linebreak-ext=md]\n"
            f"        exclude: {lock_re}\n"
            "  - repo: local\n"
            "    hooks:\n"
            "      - id: format\n"
            "        name: mise run format\n"
            "        entry: mise run --quiet format\n"
            "        language: system\n"
            "        require_serial: true\n"
            "      - id: gitleaks\n"
            "        name: gitleaks (staged)\n"
            "        entry: mise exec -- gitleaks git --pre-commit "
            "--staged --redact --no-banner --config .config/gitleaks.toml\n"
            "        language: system\n"
            "        pass_filenames: false\n"
        )
        updated = selfhost._overlay(".pre-commit-config.yaml", sample)
        assert "\nexclude:" not in updated
        assert "always_run: true\n" in updated
        assert (
            "exclude: ^(template|blocks|includes|defaults|tests/snapshots)/\n"
            in updated
        )

    @pytest.mark.regression
    def test_extend_without_trailing_comma_and_bracket_in_string(
        self, render: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Multiline arrays without trailing comma or ']' in strings extend cleanly."""
        (render / "c.toml").write_text(
            'exclude = [\n  "a[0]", # comment with ]\n  "b"\n  # trailing note\n]\n',
            encoding="utf-8",
        )
        monkeypatch.setattr(
            selfhost,
            "SELF_HOSTED",
            {"c.toml": selfhost.Overlay(extend={"exclude": ("c",)})},
        )
        files = selfhost.self_files(render)
        assert files["c.toml"] == (
            'exclude = [\n  "a[0]", # comment with ]\n  "b",\n  # trailing note\n'
            '  "c",\n]\n'
        )

    @pytest.mark.regression
    def test_extend_single_line_trailing_comma_and_empty(
        self, render: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Single-line arrays with trailing comma or empty never produce ',,'."""
        (render / "d.toml").write_text(
            'first = ["x", ]\nsecond = []\n', encoding="utf-8"
        )
        monkeypatch.setattr(
            selfhost,
            "SELF_HOSTED",
            {"d.toml": selfhost.Overlay(extend={"first": ("y",), "second": ("z",)})},
        )
        files = selfhost.self_files(render)
        assert files["d.toml"] == 'first = ["x", "y"]\nsecond = ["z"]\n'


class TestManaged:
    """managed tells the render's files from the generator's own."""

    @pytest.mark.smoke
    @pytest.mark.parametrize(
        ("path", "expected"),
        [
            (".github/workflows/pr.yml", True),
            (".config/mise/config.toml", True),
            ("README.md", False),
            ("docs/index.md", False),
            ("docs/.scripts/macros.py", True),
            (".config/mise/conf.d/generator.toml", False),
            (".config/mise/conf.d/core.toml", True),
            (".github/settings.toml", True),
        ],
    )
    def test_paths(self, path: str, expected: bool) -> None:
        """Each path lands on the side its glob says."""
        assert selfhost.managed(path) is expected

    @pytest.mark.sanity
    def test_settings_overlay(self) -> None:
        """Root .github/settings.toml uses the SELF_HOSTED overlay."""
        assert ".github/settings.toml" not in selfhost.PROJECT_OWNED
        overlay = selfhost.SELF_HOSTED[".github/settings.toml"]
        assert overlay.extend["local_workflows"] == ("generator.yml",)

    @pytest.mark.sanity
    def test_constants_invariants(self) -> None:
        """SELF_HOSTED targets are managed; ALWAYS_MANAGED sits in PROJECT_OWNED."""
        for path in selfhost.SELF_HOSTED:
            assert selfhost.managed(path) is True, path
        for path in selfhost.ALWAYS_MANAGED:
            assert any(
                selfhost.fnmatch.fnmatchcase(path, glob)
                for glob in selfhost.PROJECT_OWNED
            ), path
        assert "docs/assets/logo-*.svg" in selfhost.UNSEEDED


class TestSelfHost:
    """self_host writes and checks files, keeping gen's regions."""

    @pytest.fixture
    def render(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
        """A render with a managed file holding a gen region, and a seed."""
        render = tmp_path / "render"
        render.mkdir()
        (render / "a.md").write_text(
            "top\n<!-- >>> hello-agentic:repo-gen -->\n"
            "<!-- <<< hello-agentic:repo-gen -->\nend\n",
            encoding="utf-8",
        )
        (render / "run").write_text("#!/bin/sh\n", encoding="utf-8")
        (render / "run").chmod(0o755)
        (render / "README.md").write_text("seed\n", encoding="utf-8")

        def fake_render(destination: Path, **_: object) -> Path:
            return render

        monkeypatch.setattr(selfhost, "render_self", fake_render)
        monkeypatch.setattr(selfhost, "SELF_HOSTED", {})
        return render

    @pytest.mark.smoke
    def test_write_then_check(self, render: Path, tmp_path: Path) -> None:
        """A first run writes everything; a check after it finds nothing."""
        root = tmp_path / "root"
        root.mkdir()
        assert sorted(selfhost.self_host(root=root)) == [
            "wrote README.md",
            "wrote a.md",
            "wrote run",
        ]
        assert (root / "run").stat().st_mode & 0o111
        assert selfhost.self_host(check=True, root=root) == []

    @pytest.mark.sanity
    def test_regions_kept(self, render: Path, tmp_path: Path) -> None:
        """Region bodies written by gen never count as drift and survive a rewrite."""
        root = tmp_path / "root"
        root.mkdir()
        selfhost.self_host(root=root)
        filled = (
            "top\n<!-- >>> hello-agentic:repo-gen -->\n"
            "made by gen\n"
            "<!-- <<< hello-agentic:repo-gen -->\nend\n"
        )
        (root / "a.md").write_text(filled, encoding="utf-8")
        (root / "README.md").write_text("our own words\n", encoding="utf-8")
        assert selfhost.self_host(check=True, root=root) == []
        (root / "a.md").write_text(filled.replace("top", "edited"), encoding="utf-8")
        assert selfhost.self_host(check=True, root=root) == [
            "a.md differs from the render"
        ]
        selfhost.self_host(root=root)
        assert (root / "a.md").read_text(encoding="utf-8") == filled
        assert (root / "README.md").read_text(encoding="utf-8") == "our own words\n"

    @pytest.mark.regression
    def test_prose_marker_mentions_not_treated_as_region(
        self, render: Path, tmp_path: Path
    ) -> None:
        """Docstrings or regexes naming >>>/<<< markers still update on self."""
        (render / "script.py").write_text(
            '"""\nUses ``<!-- >>> hello-agentic:<name> -->``.\n"""\n'
            "X = 2\n"
            'RE = r"<!-- <<< hello-agentic:{name} -->"\n',
            encoding="utf-8",
        )
        root = tmp_path / "root"
        root.mkdir()
        selfhost.self_host(root=root)
        (root / "script.py").write_text(
            (render / "script.py")
            .read_text(encoding="utf-8")
            .replace("X = 2", "X = 1"),
            encoding="utf-8",
        )
        assert selfhost.self_host(check=True, root=root) == [
            "script.py differs from the render"
        ]
        selfhost.self_host(root=root)
        assert "X = 2" in (root / "script.py").read_text(encoding="utf-8")

    @pytest.mark.sanity
    def test_hash_region_kept(self, render: Path, tmp_path: Path) -> None:
        """Hash-commented # >>> hello-agentic:repo-gen regions are preserved by self."""
        (render / "cfg.toml").write_text(
            "top = 1\n# >>> hello-agentic:repo-gen\n# <<< hello-agentic:repo-gen\n",
            encoding="utf-8",
        )
        root = tmp_path / "root"
        root.mkdir()
        selfhost.self_host(root=root)
        filled = (
            "top = 1\n# >>> hello-agentic:repo-gen\nname = 'x'\n"
            "# <<< hello-agentic:repo-gen\n"
        )
        (root / "cfg.toml").write_text(filled, encoding="utf-8")
        assert selfhost.self_host(check=True, root=root) == []

    @pytest.mark.sanity
    def test_orphan_detected_and_removed(self, render: Path, tmp_path: Path) -> None:
        """Flagged orphans report on check and unlink on write."""
        root = tmp_path / "root"
        root.mkdir()
        selfhost.self_host(root=root)
        orphan = root / ".github/workflows/stale.yml"
        orphan.parent.mkdir(parents=True, exist_ok=True)
        orphan.write_text(f"# {selfhost.SELF_NOTICE}\nname: stale\n", encoding="utf-8")
        project = root / "notes.md"
        project.write_text("# user file\n", encoding="utf-8")
        assert selfhost.self_host(check=True, root=root) == [
            ".github/workflows/stale.yml is orphaned (no longer rendered)"
        ]
        log = selfhost.self_host(root=root)
        assert "removed orphan .github/workflows/stale.yml" in log
        assert not orphan.exists()
        assert project.is_file()

    @pytest.mark.regression
    def test_clears_stray_execute_bit(self, render: Path, tmp_path: Path) -> None:
        """A non-executable rendered file clears stray +x bits so check passes after."""
        root = tmp_path / "root"
        root.mkdir()
        selfhost.self_host(root=root)
        (root / "a.md").chmod(0o755)
        assert selfhost.self_host(check=True, root=root) == [
            "a.md differs from the render"
        ]
        assert "wrote a.md" in selfhost.self_host(root=root)
        assert not ((root / "a.md").stat().st_mode & 0o111)
        assert selfhost.self_host(check=True, root=root) == []

    @pytest.mark.regression
    def test_literal_symlink_prefix_stays_text(
        self, render: Path, tmp_path: Path
    ) -> None:
        """A regular file starting with 'symlink:' is synced as text, not a symlink."""
        (render / "note.txt").write_text("symlink:not-a-link\n", encoding="utf-8")
        root = tmp_path / "root"
        root.mkdir()
        selfhost.self_host(root=root)
        assert not (root / "note.txt").is_symlink()
        assert (root / "note.txt").read_text(encoding="utf-8") == "symlink:not-a-link\n"

    @pytest.mark.sanity
    def test_symlinks_respect_managed_and_unseeded(
        self, render: Path, tmp_path: Path
    ) -> None:
        """Managed symlinks sync via Link; project-owned seed once; unseeded skip."""
        (render / ".claude").mkdir()
        (render / ".claude/skills").symlink_to("../.agents/skills")
        (render / "docs").mkdir()
        (render / "docs/link.md").symlink_to("index.md")
        (render / "src/pkg").mkdir(parents=True)
        (render / "src/pkg/link.py").symlink_to("stats.py")
        root = tmp_path / "root"
        root.mkdir()
        log = selfhost.self_host(root=root)
        assert "linked .claude/skills" in log
        assert "linked docs/link.md" in log
        assert not (root / "src/pkg/link.py").exists()
        assert (root / ".claude/skills").is_symlink()
        # Project-owned seed symlink is not overwritten if replaced locally.
        (root / "docs/link.md").unlink()
        (root / "docs/link.md").write_text("local\n", encoding="utf-8")
        assert selfhost.self_host(check=True, root=root) == []

    @pytest.mark.regression
    def test_unlinks_existing_file_symlinks_on_text_and_bytes(
        self, render: Path, tmp_path: Path
    ) -> None:
        """Writing managed text or bytes over an existing symlink unlinks it first."""
        (render / "icon.bin").write_bytes(b"\x89PNG\r\n\x1a\n")
        root = tmp_path / "root"
        root.mkdir()
        outside_text = tmp_path / "outside.md"
        outside_text.write_text("keep-text\n", encoding="utf-8")
        outside_bin = tmp_path / "outside.bin"
        outside_bin.write_bytes(b"keep-bin")
        (root / "a.md").symlink_to(outside_text)
        (root / "icon.bin").symlink_to(outside_bin)
        assert set(selfhost.self_host(check=True, root=root)) >= {
            "a.md differs from the render",
            "icon.bin differs from the render",
        }
        selfhost.self_host(root=root)
        assert not (root / "a.md").is_symlink()
        assert not (root / "icon.bin").is_symlink()
        assert outside_text.read_text(encoding="utf-8") == "keep-text\n"
        assert outside_bin.read_bytes() == b"keep-bin"

    @pytest.mark.regression
    def test_find_orphans_prunes_renders_and_snapshots(self, tmp_path: Path) -> None:
        """_find_orphans skips .renders/ and tests/snapshots/ without descending."""
        for rel in (
            ".renders/demo/stale.yml",
            "tests/snapshots/demo/stale.yml",
            ".github/workflows/stale.yml",
        ):
            path = tmp_path / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"# {selfhost.SELF_NOTICE}\n", encoding="utf-8")
        orphans = selfhost._find_orphans(tmp_path, {})
        assert [p.relative_to(tmp_path).as_posix() for p in orphans] == [
            ".github/workflows/stale.yml"
        ]

    @pytest.mark.regression
    def test_settings_overlay_preserves_bots_and_execution_mode(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """[actions.execution] mode and [bots] app_slug survive self_host updates."""
        render = tmp_path / "render"
        (render / ".github").mkdir(parents=True)
        (render / ".github/settings.toml").write_text(
            "[drift]\nlocal_workflows = []\n"
            '[actions.execution]\nmode = "evaluate"\n'
            '[bots]\napp_slug = ""\n',
            encoding="utf-8",
        )
        monkeypatch.setattr(selfhost, "render_self", lambda _d, **_kw: render)
        root = tmp_path / "root"
        selfhost.self_host(root=root)
        target = root / ".github/settings.toml"
        customized = (
            target.read_text(encoding="utf-8")
            .replace('mode = "evaluate"', 'mode = "active"', 1)
            .replace('app_slug = ""', 'app_slug = "my-bots-app"', 1)
        )
        target.write_text(customized, encoding="utf-8")
        assert selfhost.self_host(check=True, root=root) == []
        # An upstream edit still updates settings.toml while keeping customizations,
        # even when other keys precede mode or app_slug inside those sections.
        (render / ".github/settings.toml").write_text(
            "[drift]\nlocal_workflows = []\n"
            '[actions.execution]\nworkflow_dispatch = "admins"\nmode = "evaluate"\n'
            '[bots]\n# app comment [with brackets]\napp_slug = ""\n'
            "extra = 1\n",
            encoding="utf-8",
        )
        assert selfhost.self_host(check=True, root=root) == [
            ".github/settings.toml differs from the render"
        ]
        selfhost.self_host(root=root)
        final_text = target.read_text(encoding="utf-8")
        assert 'mode = "active"' in final_text
        assert 'app_slug = "my-bots-app"' in final_text
        assert "extra = 1\n" in final_text

        # Indented TOML section headers (e.g. "  [other_section]") must stop
        # cross-section bleed when [actions.execution] or [bots] lacks its key.
        upstream_default = (
            "[drift]\nlocal_workflows = []\n"
            '[actions.execution]\nmode = "observe"\n'
            '[bots]\napp_slug = "default-bot"\n'
        )
        indented_bleed_current = (
            "[drift]\nlocal_workflows = []\n"
            "[actions.execution]\n"
            "  [other_section]\n"
            'mode = "indented-section-bleed"\n'
            "[bots]\n"
            "\t[other_bots]\n"
            'app_slug = "indented-bots-bleed"\n'
        )
        preserved = selfhost._preserve(
            upstream_default,
            indented_bleed_current,
            selfhost.SELF_HOSTED[".github/settings.toml"].preserve_re,
        )
        assert 'mode = "observe"' in preserved
        assert 'app_slug = "default-bot"' in preserved
        assert "indented-section-bleed" not in preserved
        assert "indented-bots-bleed" not in preserved


class TestRenderSelf:
    """Test suite for render_self."""

    @pytest.mark.regression
    def test_ignores_only_dirty_local_warning(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """DirtyLocalWarning is suppressed while other warnings still surface."""
        monkeypatch.setattr(selfhost, "SELF_ANSWERS", tmp_path / "self.yml")
        (tmp_path / "self.yml").write_text("owner: x\n", encoding="utf-8")

        def fake_copy(*_args: Any, **_kwargs: Any) -> None:
            warnings.warn("dirty", DirtyLocalWarning, stacklevel=1)
            warnings.warn("keep-me", UserWarning, stacklevel=1)

        monkeypatch.setattr(selfhost, "_copy", fake_copy)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            selfhost.render_self(tmp_path / "out")
        assert [str(item.message) for item in caught] == ["keep-me"]
