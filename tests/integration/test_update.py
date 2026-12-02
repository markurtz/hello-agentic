# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
Integration tests: `copier update` keeps local edits across a release (A4.10).

A copy of the generator's working tree becomes a throwaway git repo tagged
``v0.0.1``. The minimal example renders from that tag, takes the kinds of local
edits real repos make (a README paragraph, a mise task, a tool pin), and is
then updated to ``v0.0.2``, which changes one template file. The update must
apply cleanly: no conflict markers, every local edit kept, the new template
text present and the tool pin left alone (``_skip_if_exists``).

A second test does the same from the generator's latest release tag to the
working tree, for every example: the path real repos take on the next release.
The working tree is tagged as a far-future release there, so every migration
in ``copier.yml`` runs too. Migrations also get their own tests: they run when
an update crosses their version, raise old tool pins, keep newer ones and move
``tests/python/`` to ``tests/``.

CI checks out the generator with its tags (``fetch-depth: 0``); without them
the last-release test has nothing to start from and skips.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest
import yaml
from copier import run_update

from hello_agentic.migrations.steps import PIN_FLOORS
from hello_agentic.render import (
    EXAMPLES_DIR,
    ROOT_DIR,
    SNAPSHOT_IGNORED,
    fill_readme,
    git_snapshot,
    render_example,
)

pytestmark = pytest.mark.integration

EXAMPLES = sorted(path.parent.name for path in EXAMPLES_DIR.glob("*/answers.yml"))

# A release number above any real one, so an update to it crosses every migration.
NEXT_RELEASE = "v999.0.0"
# The release that gave README.md its managed regions: an update from before it
# rewrites the whole layout, so README.md takes a conflict to resolve by hand
# (CHANGELOG, Migrations). Later updates must merge it cleanly.
README_STANDARD = (0, 4, 0)
# Files 0.4.0 rewrites (the README and root developer docs standards): an update
# from an earlier release may conflict in them, as its migration notes say.
STANDARD_FILES = (
    "README.md",
    ".github/AI_POLICY.md",
    "CHANGELOG.md",
    ".github/CODE_OF_CONDUCT.md",
    ".github/CONTRIBUTING.md",
    "DEVELOPING.md",
    "GOVERNANCE.md",
    "MAINTAINERS.md",
    ".github/SECURITY.md",
)
GIT_ENV = {
    "GIT_AUTHOR_NAME": "update-test",
    "GIT_AUTHOR_EMAIL": "update-test@example.com",
    "GIT_COMMITTER_NAME": "update-test",
    "GIT_COMMITTER_EMAIL": "update-test@example.com",
}


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
        env={**os.environ, **GIT_ENV},
    ).stdout.strip()


def _version(tag: str) -> tuple[int, ...]:
    """Parse a ``vX.Y.Z`` (or ``X.Y.Z-rc1``) tag into numbers."""
    match = re.match(r"^v?(\d+(?:\.\d+)*)", tag)
    if match is None:
        raise ValueError(f"cannot parse version tag {tag!r}")
    return tuple(int(part) for part in match.group(1).split("."))


def _releases() -> list[str]:
    """The newest and the oldest ``v*`` tag: the oldest crosses every migration."""
    try:
        tags = _git(ROOT_DIR, "tag", "--list", "v*", "--sort=v:refname").split()
    except subprocess.CalledProcessError:
        return [""]
    return sorted({tags[-1], tags[0]}, key=_version) if tags else [""]


def _commit_all(repo: Path, message: str) -> None:
    _git(repo, "add", "--all")
    _git(repo, "commit", "--quiet", "--no-verify", "-m", message)


@pytest.fixture
def generator(tmp_path: Path) -> Path:
    """A git copy of the generator's working tree, tagged v0.0.1."""
    return git_snapshot(tmp_path / "generator", tag="v0.0.1")


@pytest.fixture(scope="module")
def release_generator(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A git copy of the generator with release tags and HEAD working tree."""
    root = tmp_path_factory.mktemp("release-generator") / "generator"
    _git(root.parent, "clone", "--quiet", str(ROOT_DIR), str(root))
    _git(root, "rm", "-r", "--quiet", ".")
    shutil.copytree(
        ROOT_DIR,
        root,
        ignore=SNAPSHOT_IGNORED,
        symlinks=True,
        dirs_exist_ok=True,
    )
    _git(root, "add", "--all")
    _git(root, "commit", "--quiet", "--no-verify", "--allow-empty", "-m", "head")
    _git(root, "tag", NEXT_RELEASE)
    return root


class TestCopierUpdate:
    """A render takes the next template release without conflicts."""

    @pytest.mark.regression
    def test_update_keeps_local_edits(self, generator: Path, tmp_path: Path) -> None:
        """Local edits survive, the template change lands and pins stay put."""
        project = render_example(
            "minimal",
            destination=tmp_path / "project",
            source=generator,
            vcs_ref="v0.0.1",
            skip_tasks=True,
        )
        edits = _local_edits(project)

        support = generator / "template/.github/SUPPORT.md.jinja"
        support.write_text(
            support.read_text(encoding="utf-8") + "\nNew in v0.0.2.\n",
            encoding="utf-8",
        )
        changelog = generator / "template/CHANGELOG.md.jinja"
        changelog.write_text(
            changelog.read_text(encoding="utf-8")
            + "\nTemplate changelog change in v0.0.2.\n",
            encoding="utf-8",
        )
        _commit_all(generator, "release 0.0.2")
        _git(generator, "tag", "v0.0.2")

        run_update(
            str(project),
            vcs_ref="v0.0.2",
            defaults=True,
            overwrite=True,
            unsafe=True,
            quiet=True,
            skip_tasks=True,
            conflict="inline",
        )

        _assert_kept(project, edits)
        assert "New in v0.0.2." in (project / ".github/SUPPORT.md").read_text(
            encoding="utf-8"
        )
        assert "Template changelog change in v0.0.2." not in (
            project / "CHANGELOG.md"
        ).read_text(encoding="utf-8")
        answers = yaml.safe_load(
            (project / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        assert answers["_commit"] == "v0.0.2"

    @pytest.mark.regression
    def test_readme_regions_survive_update(
        self, generator: Path, tmp_path: Path
    ) -> None:
        """User sections merge cleanly; a hand-edited region regenerates."""
        project = render_example(
            "python",
            destination=tmp_path / "project",
            source=generator,
            vcs_ref="v0.0.1",
            skip_tasks=True,
        )
        _git(project, "init", "--quiet", "--initial-branch=main")
        _commit_all(project, "chore: render")
        readme = project / "README.md"
        text = readme.read_text(encoding="utf-8")
        assert '<img src="https://api.scorecard.dev' in text
        overview = "<!-- Describe what this project does"
        text = text.replace(overview, f"Our own overview.\n\n{overview}", 1)
        text = text.replace('alt="CI">', 'alt="CI">\n    <!-- hand edit -->', 1)
        readme.write_text(text, encoding="utf-8")
        _commit_all(project, "docs: our overview")

        source = generator / "template/README.md.jinja"
        source.write_text(
            source.read_text(encoding="utf-8").replace(
                "- **License clean:**", "- **License clean (v0.0.2):**", 1
            ),
            encoding="utf-8",
        )
        _commit_all(generator, "release 0.0.2")
        _git(generator, "tag", "v0.0.2")
        run_update(
            str(project),
            vcs_ref="v0.0.2",
            defaults=True,
            overwrite=True,
            unsafe=True,
            quiet=True,
            skip_tasks=True,
            conflict="inline",
        )

        _assert_kept(project, {"README.md": "Our own overview."})
        merged = readme.read_text(encoding="utf-8")
        assert "- **License clean (v0.0.2):**" in merged
        fill_readme(project)
        regenerated = readme.read_text(encoding="utf-8")
        assert "<!-- hand edit -->" not in regenerated
        assert "Our own overview." in regenerated
        assert regenerated.replace("<!-- hand edit -->\n", "") == merged.replace(
            "    <!-- hand edit -->\n", ""
        )

    @pytest.mark.sanity
    @pytest.mark.parametrize("release", _releases())
    @pytest.mark.parametrize("example", EXAMPLES)
    def test_update_from_last_release(
        self, example: str, release: str, release_generator: Path, tmp_path: Path
    ) -> None:
        """A render of a release, with that release's answers, updates cleanly."""
        if not release:
            pytest.skip("the generator has no release tag yet")
        try:
            old_answers = yaml.safe_load(
                _git(ROOT_DIR, "show", f"{release}:examples/{example}/answers.yml")
            )
        except subprocess.CalledProcessError:
            pytest.skip(f"examples/{example} is newer than {release}")
        project = render_example(
            example,
            destination=tmp_path / "project",
            source=release_generator,
            vcs_ref=release,
            skip_tasks=True,
            overrides=old_answers or {},
            exact=True,
        )
        edits = _local_edits(project)
        run_update(
            str(project),
            vcs_ref=NEXT_RELEASE,
            defaults=True,
            overwrite=True,
            unsafe=True,
            quiet=True,
            skip_tasks=True,
            conflict="inline",
        )
        before_standard = _version(release) < README_STANDARD
        _assert_kept(project, edits, allowed=STANDARD_FILES if before_standard else ())
        _assert_pins_meet_floors(project)
        if release == _releases()[-1]:
            fresh = render_example(
                example,
                destination=tmp_path / "fresh",
                source=release_generator,
                vcs_ref=NEXT_RELEASE,
                skip_tasks=True,
                overrides=old_answers or {},
                exact=True,
            )
            _assert_conf_d_superset(project, fresh)


class TestMigrations:
    """copier runs the migrations when an update crosses their version."""

    @pytest.mark.sanity
    def test_old_pin_raised_and_tests_moved(
        self, generator: Path, tmp_path: Path
    ) -> None:
        """An old uv pin is raised and tests/python/ moves to tests/."""
        project = self._render(generator, tmp_path)
        self._set_pin(project, "uv", "0.11.33")
        old = project / "tests/python/unit/test_old.py"
        old.parent.mkdir(parents=True)
        old.write_text("def test_old() -> None:\n    pass\n", encoding="utf-8")
        _commit_all(project, "chore: an older layout")
        self._release(generator, "v0.7.0")
        self._update(project, "v0.7.0")
        _assert_pins_meet_floors(project)
        assert (project / "tests/unit/test_old.py").is_file()
        assert not (project / "tests/python").exists()

    @pytest.mark.regression
    def test_v07_tools_migration(self, generator: Path, tmp_path: Path) -> None:
        """Crossing v0.7.0 replaces actionlint with jactionlint and adds oxfmt."""
        project = self._render(generator, tmp_path)
        pins_path = project / ".config/mise/conf.d/core.toml"
        pins_path.write_text(
            '[tools]\nactionlint = "1.7.12"\ntombi = "1.11.3"\nuv = "0.13.9"\n'
            '"github:github/gh-aw" = { version = "1.2.2", rename_exe = "gh-aw" }\n',
            encoding="utf-8",
        )
        legacy_cfg = project / ".config/actionlint.yaml"
        legacy_cfg.parent.mkdir(parents=True, exist_ok=True)
        legacy_cfg.write_text("self-hosted-runner: {}\n", encoding="utf-8")
        _commit_all(project, "chore: v0.6 tool pins")
        self._release(generator, "v0.7.0")
        self._update(project, "v0.7.0")
        updated = pins_path.read_text(encoding="utf-8")
        assert not any(line.startswith("actionlint") for line in updated.splitlines())
        assert 'jactionlint = "2.6.0"' in updated
        assert '"aqua:oxc-project/oxc/oxfmt" = "0.80.0"' in updated
        assert not legacy_cfg.exists()
        _assert_pins_meet_floors(project)

    @pytest.mark.regression
    def test_v07_tools_migration_polyglot_pins(
        self, generator: Path, tmp_path: Path
    ) -> None:
        """Crossing v0.7.0 seeds node/cli/diff-cover pins and upgrades pypi:reuse."""
        project = self._render(generator, tmp_path)
        conf_d = project / ".config/mise/conf.d"
        (conf_d / "core.toml").write_text(
            '[tools]\nactionlint = "1.7.12"\ntombi = "1.11.3"\n'
            '"pypi:reuse" = "6.3.0"\nuv = "0.13.9"\n',
            encoding="utf-8",
        )
        (conf_d / "node.toml").write_text(
            '[tools]\npnpm = "12.21.0"\n', encoding="utf-8"
        )
        (conf_d / "cli.toml").write_text(
            '[tools]\ncargo-dist = "0.34.0"\n', encoding="utf-8"
        )
        (conf_d / "rust.toml").write_text(
            '[tools]\nrust = "1.95.0"\n', encoding="utf-8"
        )
        _commit_all(project, "chore: v0.6 polyglot tool pins")
        self._release(generator, "v0.7.0")
        self._update(project, "v0.7.0")

        core_tools = tomllib.loads((conf_d / "core.toml").read_text(encoding="utf-8"))[
            "tools"
        ]
        node_tools = tomllib.loads((conf_d / "node.toml").read_text(encoding="utf-8"))[
            "tools"
        ]
        cli_tools = tomllib.loads((conf_d / "cli.toml").read_text(encoding="utf-8"))[
            "tools"
        ]
        assert "actionlint" not in core_tools
        assert core_tools["jactionlint"] == "2.6.0"
        assert core_tools["aqua:oxc-project/oxc/oxfmt"] == "0.80.0"
        assert core_tools["pypi:diff-cover"] == "11.0.4"
        assert core_tools["pypi:reuse"] == {
            "version": "6.3.0",
            "with": ["charset-normalizer"],
        }
        assert node_tools["aqua:oxc-project/oxc/oxlint"] == "1.95.0"
        assert cli_tools["github:rust-cross/cargo-zigbuild"] == "0.24.1"
        assert cli_tools["zig"] == "0.17.1"
        _assert_pins_meet_floors(project)

    @pytest.mark.regression
    def test_tests_python_merges_into_existing_tiers(
        self, generator: Path, tmp_path: Path
    ) -> None:
        """On a python render, tests/python/unit/ joins the existing tests/unit/."""
        project = self._render(generator, tmp_path, example="python")
        assert (project / "tests/unit").is_dir()
        kept = sorted(path.name for path in (project / "tests/unit").glob("*.py"))
        old = project / "tests/python/unit/test_old.py"
        old.parent.mkdir(parents=True)
        old.write_text("def test_old() -> None:\n    pass\n", encoding="utf-8")
        _commit_all(project, "chore: an older layout")
        self._release(generator, "v0.2.0")
        self._update(project, "v0.2.0")
        assert (project / "tests/unit/test_old.py").is_file()
        assert set(kept) <= {
            path.name for path in (project / "tests/unit").glob("*.py")
        }
        assert not (project / "tests/python").exists()

    @pytest.mark.regression
    def test_newer_pin_is_kept(self, generator: Path, tmp_path: Path) -> None:
        """A pin newer than the floor is the repo's choice and stays."""
        project = self._render(generator, tmp_path)
        self._set_pin(project, "uv", "99.0.0")
        _commit_all(project, "chore: a newer uv")
        self._release(generator, "v0.7.0")
        self._update(project, "v0.7.0")
        pins = (project / ".config/mise/conf.d/core.toml").read_text(encoding="utf-8")
        assert 'uv = "99.0.0"' in pins

    @pytest.mark.regression
    def test_skipped_below_their_version(self, generator: Path, tmp_path: Path) -> None:
        """An update that stays below a migration's version leaves pins alone."""
        project = self._render(generator, tmp_path)
        self._set_pin(project, "uv", "0.11.33")
        _commit_all(project, "chore: an old uv")
        self._release(generator, "v0.0.2")
        self._update(project, "v0.0.2")
        pins = (project / ".config/mise/conf.d/core.toml").read_text(encoding="utf-8")
        assert 'uv = "0.11.33"' in pins

    @staticmethod
    def _render(generator: Path, tmp_path: Path, example: str = "minimal") -> Path:
        project = render_example(
            example,
            destination=tmp_path / "project",
            source=generator,
            vcs_ref="v0.0.1",
            skip_tasks=True,
        )
        _git(project, "init", "--quiet", "--initial-branch=main")
        _commit_all(project, "chore: render")
        return project

    @staticmethod
    def _set_pin(project: Path, tool: str, version: str) -> None:
        pins = project / ".config/mise/conf.d/core.toml"
        text = pins.read_text(encoding="utf-8")
        start = text.index(f'\n{tool} = "') + len(f'\n{tool} = "')
        end = text.index('"', start)
        pins.write_text(text[:start] + version + text[end:], encoding="utf-8")

    @staticmethod
    def _release(generator: Path, tag: str) -> None:
        support = generator / "template/.github/SUPPORT.md.jinja"
        support.write_text(
            support.read_text(encoding="utf-8") + f"\nNew in {tag}.\n",
            encoding="utf-8",
        )
        _commit_all(generator, f"release {tag}")
        _git(generator, "tag", tag)

    @staticmethod
    def _update(project: Path, tag: str) -> None:
        run_update(
            str(project),
            vcs_ref=tag,
            defaults=True,
            overwrite=True,
            unsafe=True,
            quiet=True,
            skip_tasks=True,
            conflict="inline",
        )


def _assert_pins_meet_floors(project: Path) -> None:
    """Every pin with a floor in PIN_FLOORS is at least that version."""
    for block, tools in PIN_FLOORS.items():
        path = project / f".config/mise/conf.d/{block}.toml"
        if not path.is_file():
            continue
        loaded = tomllib.loads(path.read_text(encoding="utf-8")).get("tools", {})
        for tool, minimum in tools.items():
            entry = loaded.get(tool)
            if entry is None:
                continue
            pinned = entry["version"] if isinstance(entry, dict) else entry
            assert isinstance(pinned, str), f"{tool}: {entry!r}"
            assert _version(pinned) >= _version(minimum), (
                f"{tool}: {pinned} < {minimum}"
            )


def _assert_conf_d_superset(project: Path, fresh: Path) -> None:
    """Every conf.d tool key in a fresh render exists after updating from latest."""
    for fresh_file in sorted((fresh / ".config/mise/conf.d").glob("*.toml")):
        updated_file = project / ".config/mise/conf.d" / fresh_file.name
        assert updated_file.is_file(), f"missing {fresh_file.name}"
        fresh_tools = tomllib.loads(fresh_file.read_text(encoding="utf-8")).get(
            "tools", {}
        )
        updated_tools = tomllib.loads(updated_file.read_text(encoding="utf-8")).get(
            "tools", {}
        )
        missing = set(fresh_tools) - set(updated_tools)
        assert not missing, (
            f"{fresh_file.name} missing tool pins after update: {sorted(missing)}"
        )
        fresh_reuse = fresh_tools.get("pypi:reuse")
        if isinstance(fresh_reuse, dict) and "charset-normalizer" in (
            fresh_reuse.get("with") or []
        ):
            updated_reuse = updated_tools.get("pypi:reuse")
            assert isinstance(updated_reuse, dict)
            assert "charset-normalizer" in (updated_reuse.get("with") or [])


def _local_edits(project: Path) -> dict[str, str]:
    """Commit the render, then make and commit the local edits real repos make."""
    _git(project, "init", "--quiet", "--initial-branch=main")
    _commit_all(project, "chore: render")
    edits = {
        "README.md": "\nA local paragraph.\n",
        "CHANGELOG.md": "\n## [1.0.0]\n\n- Local release note.\n",
    }
    if (project / ".config/mise/config.toml").is_file():
        edits[".config/mise/config.toml"] = (
            '\n[tasks.local]\ndescription = "A local task"\nrun = "true"\n'
        )
    for relative, addition in edits.items():
        path = project / relative
        path.write_text(path.read_text(encoding="utf-8") + addition, encoding="utf-8")
    pins = project / ".config/mise/conf.d/core.toml"
    pins.write_text(
        pins.read_text(encoding="utf-8").replace(
            'typos = "', 'typos = "0.0.0-local" # was "', 1
        ),
        encoding="utf-8",
    )
    edits[".config/mise/conf.d/core.toml"] = "0.0.0-local"
    _commit_all(project, "chore: local edits")
    return edits


def _assert_kept(
    project: Path, edits: dict[str, str], allowed: tuple[str, ...] = ()
) -> None:
    """No conflict markers outside ``allowed``, and every local edit is still there."""
    conflicts = [
        str(path.relative_to(project))
        for path in project.rglob("*")
        if path.is_file()
        and ".git" not in path.parts
        and path.relative_to(project).as_posix() not in allowed
        and "<<<<<<< " in path.read_text(encoding="utf-8", errors="ignore")
    ]
    assert not conflicts, conflicts
    for relative, text in edits.items():
        assert text.strip() in (project / relative).read_text(encoding="utf-8"), (
            relative
        )
