# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""
Render examples from the generator's working tree.

Each example is a folder under ``examples/`` holding an ``answers.yml`` file.
Rendering runs copier against the local repository at ``HEAD``; copier includes
uncommitted changes automatically, so a render always reflects the files on
disk. Renders land in ``.renders/<example>/`` unless a destination is given,
and the destination is recreated on every run.

Example:
    .. code-block:: python

        from template_tools.render import render_example

        destination = render_example("general", skip_tasks=True)
        assert (destination / ".config/mise/config.toml").is_file()
"""

from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Annotated, Any

import yaml
from copier import run_copy

__all__ = [
    "EXAMPLES_DIR",
    "GIT_IDENTITY",
    "OFFLINE_ENV",
    "RENDERS_DIR",
    "ROOT_DIR",
    "SNAPSHOT_IGNORED",
    "bootstrap_render",
    "community_module",
    "example_answers",
    "fill_community",
    "fill_readme",
    "git_snapshot",
    "readme_module",
    "readme_text",
    "render_env",
    "render_example",
]

ROOT_DIR: Annotated[
    Path,
    "The generator repository root: the copier source that renders run from.",
] = Path(__file__).resolve().parents[2]
EXAMPLES_DIR: Annotated[
    Path,
    "Folder holding one subfolder per example, each with an answers.yml file.",
] = ROOT_DIR / "examples"
RENDERS_DIR: Annotated[
    Path,
    "Default parent folder for renders; gitignored and safe to delete.",
] = ROOT_DIR / ".renders"
_IGNORED_NAMES = shutil.ignore_patterns(
    ".git",
    ".venv",
    ".renders",
    "site",
    "__pycache__",
    ".pytest_cache",
    "coverage",
    "node_modules",
    "target",
)


def _ignore_snapshot(directory: str, names: list[str]) -> set[str]:
    """
    Ignore local state, build artifacts, and ``tests/snapshots`` in git snapshots.

    :param directory: Directory currently visited by ``shutil.copytree``.
    :param names: Entry names inside ``directory``.
    :returns: Names in ``directory`` to omit from the copy.
    """
    ignored = set(_IGNORED_NAMES(directory, names))
    if Path(directory).name == "tests" and "snapshots" in names:
        ignored.add("snapshots")
    return ignored


SNAPSHOT_IGNORED: Annotated[
    Any,
    "Paths a git snapshot of the generator leaves out: local state and build output.",
] = _ignore_snapshot
GIT_IDENTITY: Annotated[
    dict[str, str],
    "Author and committer for commits made by tests and snapshots.",
] = {
    "GIT_AUTHOR_NAME": "template-tools",
    "GIT_AUTHOR_EMAIL": "template-tools@example.com",
    "GIT_COMMITTER_NAME": "template-tools",
    "GIT_COMMITTER_EMAIL": "template-tools@example.com",
}
OFFLINE_ENV: Annotated[
    dict[str, str],
    "Switches that keep a render's verbs off the network and never prompting, "
    "so results do not depend on the network.",
] = {"SECURITY_OFFLINE": "1", "LINKS_OFFLINE": "1", "MISE_YES": "1"}


def _resolved(path: str | Path) -> Path:
    try:
        return Path(path).resolve()
    except OSError:
        return Path(path)


def render_env(**extra: str) -> dict[str, str]:
    """
    Build the environment a render's own verbs run in.

    The generator's virtual environment is left out (``VIRTUAL_ENV`` and its
    ``bin`` folder on ``PATH``), so a render picks its own Python as it would
    on a fresh clone, never the generator's.

    :param extra: Variables to set on top of ``OFFLINE_ENV``.
    :returns: The environment.
    """
    env = {key: value for key, value in os.environ.items() if key != "VIRTUAL_ENV"}
    venv = os.environ.get("VIRTUAL_ENV") or sys.prefix
    if _resolved(venv) != _resolved(sys.base_prefix):
        venv_path = Path(venv)
        resolved_venv = _resolved(venv_path)
        own = {
            str(venv_path / "bin"),
            str(venv_path / "Scripts"),
            str(resolved_venv / "bin"),
            str(resolved_venv / "Scripts"),
        }
        own_resolved = {_resolved(p) for p in own}
        env["PATH"] = os.pathsep.join(
            entry
            for entry in env.get("PATH", "").split(os.pathsep)
            if entry not in own and (not entry or _resolved(entry) not in own_resolved)
        )
    return {**env, **OFFLINE_ENV, **extra}


def render_example(
    name: str,
    *,
    destination: str | Path | None = None,
    vcs_ref: str = "HEAD",
    source: str | Path = ROOT_DIR,
    skip_tasks: bool = False,
    overrides: dict[str, Any] | None = None,
    exact: bool = False,
) -> Path:
    """
    Render one example with copier and return the folder it was written to.

    The destination is removed first so stale files from an earlier render can
    never leak into checks or snapshots.

    :param name: Example folder name under ``examples/``.
    :param destination: Output folder; defaults to ``.renders/<name>``.
    :param vcs_ref: Git reference of the template to render.
    :param source: The copier source, a local path or a git URL.
    :param skip_tasks: Skip copier's post-render tasks (``git init`` and
        ``mise run gen``), for checks that only inspect files. The README and
        community files' managed regions are still filled (see :func:`fill_readme`
        and :func:`fill_community`), since those steps need only the standard
        library.
    :param overrides: Answers to change on top of the example's, for test
        variants that cover other branches of the templates.
    :param exact: Use ``overrides`` as the complete answers instead of merging
        them over the example's, so an answer they leave out takes its default
        (matrix cases drop answers such as ``pages`` on purpose).
    :returns: The folder holding the render.
    :raises FileNotFoundError: If the example does not exist.
    """
    answers = (
        dict(overrides or {})
        if exact
        else {**example_answers(name), **(overrides or {})}
    )
    output = Path(destination) if destination else RENDERS_DIR / name
    if output.exists():
        shutil.rmtree(output)
    run_copy(
        str(source),
        output,
        data=answers,
        vcs_ref=vcs_ref,
        defaults=True,
        unsafe=True,
        quiet=True,
        skip_tasks=skip_tasks,
    )
    if skip_tasks:
        fill_readme(output)
        fill_community(output)
    return output


def readme_module(path: str | Path) -> ModuleType | None:
    """
    Load the README standard module from a render.

    :param path: The render folder.
    :returns: Its ``.config/mise/tasks/repo/_readme.py`` as a module, or None when the
        render has none.
    """
    module_path = Path(path) / ".config/mise/tasks/repo/_readme.py"
    spec = importlib.util.spec_from_file_location("_readme", module_path)
    if not module_path.is_file() or spec is None or spec.loader is None:
        return None
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    # dataclasses resolve the module's annotations through sys.modules.
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
        sys.modules.pop(spec.name, None)
    return module


def readme_text(module: ModuleType, root: Path) -> str:
    """
    Rebuild a README's managed regions with the standard module.

    :param module: The module, from :func:`readme_module`.
    :param root: The repo whose README.md and project files to read.
    :returns: The README with every marked region regenerated.
    """
    regions = module.render(module.load(root), root)
    return module.splice((root / "README.md").read_text(encoding="utf-8"), regions)


def fill_readme(path: str | Path) -> None:
    """
    Fill the managed regions of a render's README, as ``mise run gen`` does.

    Uses the render's own ``.config/mise/tasks/repo/_readme.py`` (standard library
    only), so the regions match what the render's ``repo:gen`` writes.

    :param path: The render folder; a render without the module or a README
        is left as is.
    """
    folder = Path(path)
    module = readme_module(folder)
    if module is None or not (folder / "README.md").is_file():
        return
    text = readme_text(module, folder)
    (folder / "README.md").write_text(text, encoding="utf-8", newline="\n")


def community_module(path: str | Path) -> ModuleType | None:
    """
    Load the community files module from a render.

    :param path: The render folder.
    :returns: Its ``.config/mise/tasks/repo/_community.py`` as a module, or None when
        the render has none.
    """
    folder = Path(path) / ".config/mise/tasks/repo"
    module_path = folder / "_community.py"
    spec = importlib.util.spec_from_file_location("_community", module_path)
    if not module_path.is_file() or spec is None or spec.loader is None:
        return None
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    # It imports _readme from its own folder, as repo:gen does; dataclasses
    # resolve the module's annotations through sys.modules.
    sys.path.insert(0, str(folder))
    stale = sys.modules.pop("_readme", None)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
        sys.path.remove(str(folder))
        sys.modules.pop(spec.name, None)
        sys.modules.pop("_readme", None)
        if stale is not None:
            sys.modules["_readme"] = stale
    return module


def fill_community(path: str | Path) -> None:
    """
    Fill the managed regions of a render's community files, as ``mise run gen`` does.

    .github/CONTRIBUTING.md, .github/SECURITY.md, .github/AI_POLICY.md and
    MAINTAINERS.md take their regions from the render's own
    ``.config/mise/tasks/repo/_community.py``.

    :param path: The render folder; a render without the module is left as is.
    """
    folder = Path(path)
    module = community_module(folder)
    if module is None:
        return
    for name, text in module.files(folder).items():
        (folder / name).write_text(text, encoding="utf-8", newline="\n")


def example_answers(name: str) -> dict[str, Any]:
    """
    Load the copier answers for one example.

    :param name: Example folder name under ``examples/``.
    :returns: The answers as a mapping, ready to pass to copier as data.
    :raises FileNotFoundError: If ``examples/<name>/answers.yml`` does not exist;
        the message lists the examples that do.
    """
    path = EXAMPLES_DIR / name / "answers.yml"
    if not path.is_file():
        known = sorted(item.parent.name for item in EXAMPLES_DIR.glob("*/answers.yml"))
        raise FileNotFoundError(
            f"unknown example {name!r} (known: {', '.join(known) or 'none'})"
        )
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def bootstrap_render(path: str | Path, *, mise: str = "mise") -> None:
    """
    Turn a render made with ``skip_tasks`` into a staged repo with its tools.

    Runs the same steps as copier's post-render tasks (``git init``, ``mise
    trust``, ``uv lock`` for Python renders and ``mise run gen``), then ``mise
    run setup``, ``mise run repo:gen`` and ``git add --all``, all with
    ``OFFLINE_ENV`` set. A desktop render also gets its app's own
    ``Cargo.lock``, as copier's task writes it.

    :param path: The render folder.
    :param mise: The mise executable.
    :raises subprocess.CalledProcessError: If a step fails.
    """
    folder = Path(path)
    env = render_env()
    git = ["git", "-c", "user.name=e2e", "-c", "user.email=e2e@example.com"]
    python = (folder / "pyproject.toml").is_file()
    desktop = folder / "apps/desktop/src-tauri/Cargo.toml"
    desktop_lock = [
        *(mise, "exec", "--", "cargo", "generate-lockfile", "--quiet"),
        *("--manifest-path", str(desktop)),
    ]
    for command in (
        [*git, "init", "--quiet", "--initial-branch=main"],
        [mise, "trust", "--quiet", "."],
        *([[mise, "exec", "--", "uv", "lock", "--quiet"]] if python else []),
        [mise, "run", "--quiet", "gen"],
        [mise, "run", "--quiet", "setup"],
        *([desktop_lock] if desktop.is_file() else []),
        # NOTICE lists the lockfiles, and setup writes pnpm-lock.yaml: regenerate
        # last, as copier's final task does.
        [mise, "run", "--quiet", "repo:gen"],
        [*git, "add", "--all"],
    ):
        subprocess.run(command, cwd=folder, env=env, check=True)


def git_snapshot(
    destination: str | Path,
    *,
    source: str | Path = ROOT_DIR,
    tag: str | None = None,
) -> Path:
    """
    Copy a working tree into a new git repo with one commit, optionally tagged.

    Renders and updates from the snapshot see exactly the files on disk,
    uncommitted changes included, under a commit and tag that resolve. Tests
    use it to stand in for template releases.

    :param destination: Folder for the new repo; must not exist.
    :param source: The tree to copy, the generator by default.
    :param tag: A tag for the commit, such as ``v0.0.1``.
    :returns: The new repo.
    :raises subprocess.CalledProcessError: If a git command fails.
    """
    repo = Path(destination)
    shutil.copytree(source, repo, ignore=SNAPSHOT_IGNORED, symlinks=True)
    env = {**os.environ, **GIT_IDENTITY}
    for command in (
        ["git", "init", "--quiet", "--initial-branch=main"],
        ["git", "add", "--all"],
        ["git", "commit", "--quiet", "--no-verify", "-m", "snapshot"],
        *([["git", "tag", tag]] if tag else []),
    ):
        subprocess.run(command, cwd=repo, env=env, check=True, capture_output=True)
    return repo
