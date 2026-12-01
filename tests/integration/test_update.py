# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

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
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml
from copier import run_update

from template_tools.migrations.steps import PIN_FLOORS
from template_tools.render import (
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


def _latest_release() -> str:
    """The generator's newest ``v*`` tag, or an empty string."""
    try:
        return _git(ROOT_DIR, "describe", "--tags", "--abbrev=0", "--match", "v*")
    except subprocess.CalledProcessError:
        return ""


def _releases() -> list[str]:
    """The newest and the oldest ``v*`` tag: the oldest crosses every migration."""
    try:
        tags = _git(ROOT_DIR, "tag", "--list", "v*", "--sort=v:refname").split()
    except subprocess.CalledProcessError:
        return [""]
    return sorted({tags[-1], tags[0]}) if tags else [""]


def _commit_all(repo: Path, message: str) -> None:
    _git(repo, "add", "--all")
    _git(repo, "commit", "--quiet", "--no-verify", "-m", message)


@pytest.fixture
def generator(tmp_path: Path) -> Path:
    """A git copy of the generator's working tree, tagged v0.0.1."""
    return git_snapshot(tmp_path / "generator", tag="v0.0.1")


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
        self, example: str, release: str, tmp_path: Path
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
        generator = tmp_path / "generator"
        _git(tmp_path, "clone", "--quiet", str(ROOT_DIR), str(generator))
        # Replace the clone's files with the working tree, deletions included.
        _git(generator, "rm", "-r", "--quiet", ".")
        shutil.copytree(
            ROOT_DIR,
            generator,
            ignore=SNAPSHOT_IGNORED,
            symlinks=True,
            dirs_exist_ok=True,
        )
        _git(generator, "add", "--all")
        _git(
            generator, "commit", "--quiet", "--no-verify", "--allow-empty", "-m", "head"
        )
        _git(generator, "tag", NEXT_RELEASE)
        project = render_example(
            example,
            destination=tmp_path / "project",
            source=generator,
            vcs_ref=release,
            skip_tasks=True,
            overrides=old_answers,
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
        text = path.read_text(encoding="utf-8")
        for tool, minimum in tools.items():
            prefixes = (f"{tool} = ", f'"{tool}" = ')
            line = next((x for x in text.splitlines() if x.startswith(prefixes)), None)
            if line is None:
                continue
            pinned = line.split("=", 1)[1].split('"')[1]
            assert tuple(map(int, pinned.split("."))) >= tuple(
                map(int, minimum.split("."))
            ), line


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


def _version(tag: str) -> tuple[int, ...]:
    """Parse a ``vX.Y.Z`` tag into numbers."""
    return tuple(int(part) for part in tag.removeprefix("v").split(".")[:3])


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
