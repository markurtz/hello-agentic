# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""Unit tests for the migration steps (src/hello_agentic/migrations/)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from hello_agentic.migrations import steps

pytestmark = pytest.mark.unit

RUN = Path(steps.__file__).with_name("run.py")


def _pins(root: Path, block: str, text: str) -> Path:
    path = root / ".config/mise/conf.d" / f"{block}.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


class TestParseVersion:
    """Test suite for parse_version."""

    @pytest.mark.smoke
    def test_plain(self) -> None:
        """Dotted numbers parse into a comparable tuple."""
        assert steps.parse_version("0.13.9") == (0, 13, 9)
        assert steps.parse_version("26") == (26,)

    @pytest.mark.sanity
    @pytest.mark.parametrize("text", ["latest", "lts", "1.2.3-rc1", "v1.2", ""])
    def test_other_forms(self, text: str) -> None:
        """Anything but plain numbers is left alone."""
        assert steps.parse_version(text) is None


class TestRaisePin:
    """Test suite for raise_pin."""

    @pytest.mark.smoke
    def test_raises_an_old_pin(self, tmp_path: Path) -> None:
        """An older plain pin rises to the floor and the change is reported."""
        path = _pins(tmp_path, "core", 'prek = "0.5.11"\nuv = "0.11.33"\n')
        changes = steps.raise_pin(tmp_path, "core", "uv", "0.13.9")
        assert path.read_text(encoding="utf-8") == 'prek = "0.5.11"\nuv = "0.13.9"\n'
        assert changes == [
            "raised uv in .config/mise/conf.d/core.toml from 0.11.33 to 0.13.9"
        ]

    @pytest.mark.sanity
    def test_table_and_quoted_keys(self, tmp_path: Path) -> None:
        """Quoted keys and inline tables with a version field are read too."""
        path = _pins(
            tmp_path,
            "core",
            '"pipx:copier" = { version = "9.1", uvx_args = "--with x" }\n',
        )
        assert steps.raise_pin(tmp_path, "core", "pipx:copier", "9.19.1")
        assert 'version = "9.19.1", uvx_args' in path.read_text(encoding="utf-8")

    @pytest.mark.sanity
    @pytest.mark.parametrize("pin", ["0.13.9", "1.0.0", "latest"])
    def test_keeps_new_or_symbolic_pins(self, tmp_path: Path, pin: str) -> None:
        """A pin at or above the floor, or not a plain version, is untouched."""
        path = _pins(tmp_path, "core", f'uv = "{pin}"\n')
        assert steps.raise_pin(tmp_path, "core", "uv", "0.13.9") == []
        assert path.read_text(encoding="utf-8") == f'uv = "{pin}"\n'

    @pytest.mark.sanity
    def test_missing_file_or_tool(self, tmp_path: Path) -> None:
        """No pin file, or no pin for the tool, changes nothing."""
        assert steps.raise_pin(tmp_path, "core", "uv", "0.13.9") == []
        _pins(tmp_path, "core", 'prek = "0.5.11"\n')
        assert steps.raise_pin(tmp_path, "core", "uv", "0.13.9") == []

    @pytest.mark.regression
    def test_prefix_names_do_not_match(self, tmp_path: Path) -> None:
        """Raising ``uv`` never touches a tool whose name only ends in uv."""
        path = _pins(tmp_path, "core", '"pipx:uv" = "0.1"\n')
        assert steps.raise_pin(tmp_path, "core", "uv", "0.13.9") == []
        assert path.read_text(encoding="utf-8") == '"pipx:uv" = "0.1"\n'

    @pytest.mark.regression
    def test_idempotent(self, tmp_path: Path) -> None:
        """A second run finds nothing to do."""
        _pins(tmp_path, "core", 'uv = "0.11.33"\n')
        assert steps.raise_pins(tmp_path)
        assert steps.raise_pins(tmp_path) == []

    @pytest.mark.regression
    def test_ignores_other_sections_when_tools_exists(self, tmp_path: Path) -> None:
        """raise_pin scopes to [tools] when section headers are present."""
        path = _pins(
            tmp_path,
            "core",
            '[env]\nuv = "0.1.0"\n[settings]\nuv = "0.2.0"\n[tools]\nprek = "0.5.11"\n',
        )
        assert steps.raise_pin(tmp_path, "core", "uv", "0.13.10") == []
        assert 'uv = "0.1.0"' in path.read_text(encoding="utf-8")
        assert 'uv = "0.2.0"' in path.read_text(encoding="utf-8")

    @pytest.mark.regression
    def test_crlf_preserved(self, tmp_path: Path) -> None:
        """CRLF line endings are preserved when raising a pin."""
        path = tmp_path / ".config/mise/conf.d/core.toml"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b'[tools]\r\nuv = "0.11.33"\r\n')
        changes = steps.raise_pin(tmp_path, "core", "uv", "0.13.10")
        assert changes == [
            "raised uv in .config/mise/conf.d/core.toml from 0.11.33 to 0.13.10"
        ]
        assert path.read_bytes() == b'[tools]\r\nuv = "0.13.10"\r\n'


class TestMoveTestsPython:
    """Test suite for move_tests_python."""

    @pytest.mark.smoke
    def test_moves_tiers(self, tmp_path: Path) -> None:
        """Each tier moves up a level and tests/python/ goes away."""
        (tmp_path / "tests/python/unit").mkdir(parents=True)
        (tmp_path / "tests/python/unit/test_a.py").write_text("a", encoding="utf-8")
        (tmp_path / "tests/python/conftest.py").write_text("c", encoding="utf-8")
        changes = steps.move_tests_python(tmp_path)
        assert (tmp_path / "tests/unit/test_a.py").read_text(encoding="utf-8") == "a"
        assert (tmp_path / "tests/conftest.py").is_file()
        assert not (tmp_path / "tests/python").exists()
        assert changes[-1] == "removed the empty tests/python/"

    @pytest.mark.sanity
    def test_merges_and_keeps_conflicts(self, tmp_path: Path) -> None:
        """Existing folders merge; a differing file stays put and is reported."""
        (tmp_path / "tests/python/unit").mkdir(parents=True)
        (tmp_path / "tests/unit").mkdir(parents=True)
        (tmp_path / "tests/python/unit/test_new.py").write_text("n", encoding="utf-8")
        (tmp_path / "tests/python/unit/test_same.py").write_text("s", encoding="utf-8")
        (tmp_path / "tests/unit/test_same.py").write_text("s", encoding="utf-8")
        (tmp_path / "tests/python/unit/test_diff.py").write_text("1", encoding="utf-8")
        (tmp_path / "tests/unit/test_diff.py").write_text("2", encoding="utf-8")
        changes = steps.move_tests_python(tmp_path)
        assert (tmp_path / "tests/unit/test_new.py").is_file()
        assert not (tmp_path / "tests/python/unit/test_same.py").exists()
        assert (tmp_path / "tests/python/unit/test_diff.py").is_file()
        assert any(
            line.startswith("kept tests/python/unit/test_diff.py") for line in changes
        )

    @pytest.mark.regression
    def test_nothing_to_move(self, tmp_path: Path) -> None:
        """Without tests/python/, the step does nothing."""
        assert steps.move_tests_python(tmp_path) == []


class TestMigratePypiPins:
    """Test suite for migrate_pypi_pins."""

    @pytest.mark.smoke
    def test_rewrites_pipx_and_uvx_args(self, tmp_path: Path) -> None:
        """Legacy pipx: keys and --with uvx_args upgrade cleanly."""
        content = (
            '"pipx:reuse" = { version = "6.3.0",'
            ' uvx_args = "--with charset-normalizer" }\n'
            '"pipx:yamllint" = "1.38.0"\n'
            '"pypi:extra" = { version = "1.0",'
            ' uvx_args = "--with=pkg1 --with pkg2" }\n'
        )
        path = _pins(tmp_path, "core", content)
        changes = steps.migrate_pypi_pins(tmp_path)
        assert path.read_text(encoding="utf-8") == (
            '"pypi:reuse" = { version = "6.3.0", with = ["charset-normalizer"] }\n'
            '"pypi:yamllint" = "1.38.0"\n'
            '"pypi:extra" = { version = "1.0", with = ["pkg1", "pkg2"] }\n'
        )
        assert any("renamed 2 pipx:" in line for line in changes)
        assert any("converted 2 uvx_args" in line for line in changes)

    @pytest.mark.sanity
    def test_keeps_unrecognized_uvx_args(self, tmp_path: Path) -> None:
        """Non---with uvx_args flags stay untouched and are reported."""
        content = (
            '"pypi:custom" = { version = "1.0",'
            ' uvx_args = "--python 3.12 --with pkg" }\n'
        )
        path = _pins(tmp_path, "core", content)
        changes = steps.migrate_pypi_pins(tmp_path)
        assert 'uvx_args = "--python 3.12 --with pkg"' in path.read_text(
            encoding="utf-8"
        )
        assert changes == [
            "kept uvx_args in .config/mise/conf.d/core.toml: unrecognized flags"
        ]

    @pytest.mark.regression
    def test_missing_dir_and_idempotent(self, tmp_path: Path) -> None:
        """Missing conf.d does nothing, and a second run makes no edits."""
        assert steps.migrate_pypi_pins(tmp_path) == []
        content = (
            '"pipx:validate-pyproject" = { version = "0.27",'
            ' uvx_args = "--with packaging" }\n'
        )
        _pins(tmp_path, "python", content)
        assert steps.migrate_pypi_pins(tmp_path)
        assert steps.migrate_pypi_pins(tmp_path) == []


class TestMigrateTaploToTombi:
    """Test suite for migrate_taplo_to_tombi."""

    @pytest.mark.smoke
    def test_replaces_pin_and_removes_legacy_config(self, tmp_path: Path) -> None:
        """Upgrades taplo pin in core.toml and deletes obsolete .config/taplo.toml."""
        path = _pins(tmp_path, "core", 'rumdl = "0.3.5"\ntaplo = "0.10.0"\n')
        legacy = tmp_path / ".config/taplo.toml"
        legacy.write_text('include = ["**/*.toml"]\n', encoding="utf-8")
        changes = steps.migrate_taplo_to_tombi(tmp_path)
        assert path.read_text(encoding="utf-8") == 'rumdl = "0.3.5"\ntombi = "1.11.3"\n'
        assert not legacy.exists()
        assert changes == [
            "replaced taplo pin with tombi in .config/mise/conf.d/core.toml",
            "removed obsolete .config/taplo.toml",
        ]

    @pytest.mark.regression
    def test_idempotent(self, tmp_path: Path) -> None:
        """A second run after migration does nothing."""
        _pins(tmp_path, "core", 'tombi = "1.11.3"\n')
        assert steps.migrate_taplo_to_tombi(tmp_path) == []

    @pytest.mark.regression
    def test_quoted_inline_table_and_crlf(self, tmp_path: Path) -> None:
        """Quoted taplo keys, inline tables and CRLF migrate cleanly."""
        path = tmp_path / ".config/mise/conf.d/core.toml"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(
            b'[tools]\r\n"taplo" = { version = "0.10.0", os = ["linux"] } # old\r\n'
        )
        changes = steps.migrate_taplo_to_tombi(tmp_path)
        assert changes == [
            "replaced taplo pin with tombi in .config/mise/conf.d/core.toml"
        ]
        assert path.read_bytes() == (
            b'[tools]\r\ntombi = { version = "1.11.3", os = ["linux"] } # old\r\n'
        )


class TestMigrateV07Tools:
    """Test suite for migrate_v07_tools."""

    @pytest.mark.smoke
    def test_upgrades_actionlint_adds_oxfmt_and_raises_floors(
        self, tmp_path: Path
    ) -> None:
        """Switches actionlint -> jactionlint, seeds oxfmt, lifts uv/gh-aw floors."""
        path = _pins(
            tmp_path,
            "core",
            '[tools]\nactionlint = "1.7.12"\ntombi = "1.11.3"\nuv = "0.13.9"\n'
            '"github:github/gh-aw" = { version = "1.2.2", rename_exe = "gh-aw" }\n',
        )
        old_cfg = tmp_path / ".config/actionlint.yaml"
        old_cfg.write_text("self-hosted-runner:\n  labels: []\n", encoding="utf-8")
        changes = steps.migrate_v07_tools(tmp_path)
        updated = path.read_text(encoding="utf-8")
        assert 'jactionlint = "2.6.0"' in updated
        assert not any(line.startswith("actionlint") for line in updated.splitlines())
        assert '"aqua:oxc-project/oxc/oxfmt" = "0.80.0"' in updated
        assert 'uv = "0.13.10"' in updated
        assert '"github:github/gh-aw" = { version = "1.3.1"' in updated
        assert not old_cfg.exists()
        assert len(changes) == 5
        assert steps.migrate_v07_tools(tmp_path) == []

    @pytest.mark.regression
    def test_crlf_comments_and_missing_tools_header(self, tmp_path: Path) -> None:
        """CRLF and [tools] comments insert oxfmt; missing [tools] reports nothing."""
        core = tmp_path / ".config/mise/conf.d/core.toml"
        core.parent.mkdir(parents=True, exist_ok=True)
        core.write_bytes(b'[tools] # core pins\r\n"actionlint" = "1.7.12"\r\n')
        changes = steps.migrate_v07_tools(tmp_path)
        assert len(changes) == 2
        assert core.read_bytes() == (
            b'[tools] # core pins\r\n"aqua:oxc-project/oxc/oxfmt" = "0.80.0"\r\n'
            b'jactionlint = "2.6.0"\r\n'
        )

        # Without [tools], no insertion happens and no phantom change is logged.
        core.write_text(
            '# "aqua:oxc-project/oxc/oxfmt" comment\n[env]\n', encoding="utf-8"
        )
        assert steps.migrate_v07_tools(tmp_path) == []

    @pytest.mark.regression
    def test_quoted_and_inline_actionlint(self, tmp_path: Path) -> None:
        """Inline-table actionlint upgrades to jactionlint keeping extra keys."""
        path = _pins(
            tmp_path,
            "core",
            '[tools]\n"actionlint" = { version = "1.7.12", os = ["linux"] }\n',
        )
        steps.migrate_v07_tools(tmp_path)
        updated = path.read_text(encoding="utf-8")
        assert 'jactionlint = { version = "2.6.0", os = ["linux"] }' in updated

    @pytest.mark.regression
    def test_seeds_node_and_cli_pins_idempotently(self, tmp_path: Path) -> None:
        """node.toml gets oxlint and cli.toml gets cargo-zigbuild and zig."""
        node = _pins(tmp_path, "node", '[tools]\npnpm = "12.21.0"\n')
        cli = _pins(tmp_path, "cli", '[tools]\ncargo-dist = "0.34.0"\n')
        changes = steps.migrate_v07_tools(tmp_path)
        assert '"aqua:oxc-project/oxc/oxlint" = "1.95.0"' in node.read_text(
            encoding="utf-8"
        )
        cli_text = cli.read_text(encoding="utf-8")
        assert '"github:rust-cross/cargo-zigbuild" = "0.24.1"' in cli_text
        assert 'zig = "0.17.1"' in cli_text
        assert len(changes) == 3
        assert steps.migrate_v07_tools(tmp_path) == []

    @pytest.mark.regression
    @pytest.mark.parametrize("block", ["rust", "web", "contract"])
    def test_seeds_diff_cover_only_for_rust_web_or_contract(
        self, tmp_path: Path, block: str
    ) -> None:
        """core.toml gets pypi:diff-cover when rust, web or contract exists."""
        core = _pins(
            tmp_path, "core", '[tools]\n"aqua:oxc-project/oxc/oxfmt" = "0.80.0"\n'
        )
        assert steps.migrate_v07_tools(tmp_path) == []
        assert "pypi:diff-cover" not in core.read_text(encoding="utf-8")

        _pins(tmp_path, block, "[tools]\n")
        changes = steps.migrate_v07_tools(tmp_path)
        assert changes == [
            'added "pypi:diff-cover" = "11.0.4" to .config/mise/conf.d/core.toml'
        ]
        assert '"pypi:diff-cover" = "11.0.4"' in core.read_text(encoding="utf-8")
        assert steps.migrate_v07_tools(tmp_path) == []

    @pytest.mark.regression
    @pytest.mark.parametrize(
        ("initial", "expected"),
        [
            (
                '"pypi:reuse" = "6.3.0"',
                '"pypi:reuse" = { version = "6.3.0", with = ["charset-normalizer"] }',
            ),
            (
                '"pypi:reuse" = { version = "6.3.0" }',
                '"pypi:reuse" = { version = "6.3.0", with = ["charset-normalizer"] }',
            ),
            (
                '"pypi:reuse" = { version = "6.3.0", with = ["other"] }',
                (
                    '"pypi:reuse" = { version = "6.3.0",'
                    ' with = ["other", "charset-normalizer"] }'
                ),
            ),
        ],
    )
    def test_upgrades_reuse_with_charset_normalizer(
        self, tmp_path: Path, initial: str, expected: str
    ) -> None:
        """Existing pypi:reuse pins receive charset-normalizer idempotently."""
        core = _pins(
            tmp_path,
            "core",
            f'[tools]\n"aqua:oxc-project/oxc/oxfmt" = "0.80.0"\n{initial}\n',
        )
        changes = steps.migrate_v07_tools(tmp_path)
        assert len(changes) == 1
        assert expected in core.read_text(encoding="utf-8")
        assert steps.migrate_v07_tools(tmp_path) == []

    @pytest.mark.regression
    @pytest.mark.parametrize(
        ("spec", "broken_toml"),
        [
            ("charset-normalizer>=3.0", False),
            ("charset-normalizer[extra]>=3.0", False),
            ("Charset_Normalizer == 3.3.2", False),
            ("charset-normalizer>=3.0", True),
            ("charset-normalizer[extra]>=3.0", True),
        ],
    )
    def test_reuse_with_charset_normalizer_specifier_is_noop(
        self, tmp_path: Path, spec: str, broken_toml: bool
    ) -> None:
        """Existing charset-normalizer specifiers never log false changes."""
        extra = "\nbroken = [\n" if broken_toml else ""
        initial = (
            '[tools]\n"aqua:oxc-project/oxc/oxfmt" = "0.80.0"\n'
            f'"pypi:reuse" = {{ version = "5.0.2", with = ["{spec}"] }}\n{extra}'
        )
        core = _pins(tmp_path, "core", initial)
        assert steps.migrate_v07_tools(tmp_path) == []
        assert core.read_text(encoding="utf-8") == initial
        assert steps.migrate_v07_tools(tmp_path) == []
        assert core.read_text(encoding="utf-8") == initial

    @pytest.mark.regression
    def test_reuse_with_substring_only_package_still_adds_charset_normalizer(
        self, tmp_path: Path
    ) -> None:
        """A package with charset-normalizer only as a substring still upgrades."""
        core = _pins(
            tmp_path,
            "core",
            '[tools]\n"aqua:oxc-project/oxc/oxfmt" = "0.80.0"\n'
            '"pypi:reuse" = { version = "5.0.2", with = ["my-charset-normalizer"] }\n'
            "broken = [\n",
        )
        changes = steps.migrate_v07_tools(tmp_path)
        assert len(changes) == 1
        assert (
            'with = ["my-charset-normalizer", "charset-normalizer"]'
            in core.read_text(encoding="utf-8")
        )
        assert steps.migrate_v07_tools(tmp_path) == []

    @pytest.mark.regression
    def test_runs_standalone(self, tmp_path: Path) -> None:
        """run.py executes migrate-v07-tools cleanly with bare Python."""
        _pins(tmp_path, "core", '[tools]\nactionlint = "1.7.12"\ntombi = "1.11.3"\n')
        result = subprocess.run(
            [sys.executable, "-I", str(RUN), "migrate-v07-tools"],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        assert result.returncode == 0, result.stderr
        assert "migration migrate-v07-tools: replaced actionlint pin" in result.stdout
        assert 'oxfmt" = "0.80.0"' in (
            tmp_path / ".config/mise/conf.d/core.toml"
        ).read_text(encoding="utf-8")


class TestRunScript:
    """Test suite for run.py, the entry point copier calls."""

    @pytest.mark.sanity
    def test_runs_standalone(self, tmp_path: Path) -> None:
        """run.py works with a bare Python and prints what it changed."""
        _pins(tmp_path, "core", 'uv = "0.11.33"\n')
        result = subprocess.run(
            [sys.executable, "-I", str(RUN), "raise-pins", "move-tests-python"],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        assert result.returncode == 0, result.stderr
        assert "migration raise-pins: raised uv" in result.stdout

    @pytest.mark.sanity
    def test_runs_migrate_pypi_pins(self, tmp_path: Path) -> None:
        """run.py executes migrate-pypi-pins cleanly outside the package."""
        content = (
            '"pipx:copier" = { version = "9.19.1",'
            ' uvx_args = "--with copier-template-extensions==0.3.4" }\n'
        )
        _pins(tmp_path, "core", content)
        result = subprocess.run(
            [sys.executable, "-I", str(RUN), "migrate-pypi-pins"],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        assert result.returncode == 0, result.stderr
        assert "migration migrate-pypi-pins: renamed 1 pipx:" in result.stdout
        assert "migration migrate-pypi-pins: converted 1 uvx_args" in result.stdout

    @pytest.mark.sanity
    def test_runs_migrate_taplo_to_tombi(self, tmp_path: Path) -> None:
        """run.py executes migrate-taplo-to-tombi cleanly outside the package."""
        _pins(tmp_path, "core", 'taplo = "0.10.0"\n')
        (tmp_path / ".config/taplo.toml").write_text("", encoding="utf-8")
        result = subprocess.run(
            [sys.executable, "-I", str(RUN), "migrate-taplo-to-tombi"],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        assert result.returncode == 0, result.stderr
        assert "migration migrate-taplo-to-tombi: replaced taplo pin" in result.stdout
        assert "migration migrate-taplo-to-tombi: removed obsolete" in result.stdout

    @pytest.mark.sanity
    def test_unknown_step(self, tmp_path: Path) -> None:
        """An unknown step exits with a usage error."""
        result = subprocess.run(
            [sys.executable, "-I", str(RUN), "rename-everything"],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        assert result.returncode == 2
