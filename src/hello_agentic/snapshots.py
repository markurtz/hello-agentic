# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
Committed snapshots of each example render.

``tests/snapshots/<example>/`` holds the full tree copier renders for that
example (post-render tasks skipped, so no derived files). A change to rendered
output shows up as a diff of these files in review, and the integration tests
fail until the snapshots are refreshed with ``mise run snapshots``.

The template commit and generator checkout path appear in ``.copier-answers.yml``;
both are replaced by fixed markers so snapshots only change when output does,
on any machine.

Example:
    .. code-block:: python

        from hello_agentic.snapshots import compare_snapshot, update_snapshot

        update_snapshot("general")
        assert compare_snapshot("general", render_example("general")) == []
"""

from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path
from typing import Annotated

from hello_agentic.render import ROOT_DIR, render_example

__all__ = [
    "COMMIT_MARKER",
    "FORBIDDEN_DIRS",
    "SNAPSHOTS_DIR",
    "SOURCE_MARKER",
    "compare_snapshot",
    "normalize",
    "tree_files",
    "update_snapshot",
]

SNAPSHOTS_DIR: Annotated[
    Path,
    "Folder holding one committed render per example.",
] = ROOT_DIR / "tests" / "snapshots"
FORBIDDEN_DIRS: Annotated[
    frozenset[str],
    "Tool-generated directories that must never exist inside snapshots or renders.",
] = frozenset({".venv", "node_modules", "target"})
COMMIT_MARKER: Annotated[
    str,
    "Stands in for the template commit in snapshot files.",
] = "SNAPSHOT"
SOURCE_MARKER: Annotated[
    str,
    "Stands in for the generator's local path in snapshot files.",
] = "SOURCE"
VOLATILE: Annotated[
    list[tuple[re.Pattern[str], str]],
    "Template commit and source path patterns in the answers file; "
    "they vary by commit and machine.",
] = [
    (re.compile(r"^(_commit: ).*$", re.MULTILINE), rf"\g<1>{COMMIT_MARKER}"),
    (re.compile(r"^(_src_path: ).*$", re.MULTILINE), rf"\g<1>{SOURCE_MARKER}"),
]


def update_snapshot(name: str) -> Path:
    """
    Re-render an example and replace its snapshot.

    Stages the normalized tree into a sibling temporary directory on the same
    filesystem and swaps it atomically so a failed render never deletes an
    existing snapshot.

    :param name: Example folder name under ``examples/``.
    :returns: The snapshot folder.
    """
    target = SNAPSHOTS_DIR / name
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=f".{name}-") as scratch:
        scratch_path = Path(scratch)
        rendered = render_example(
            name, destination=scratch_path / "render", skip_tasks=True
        )
        staged = scratch_path / "staged"
        staged.mkdir()
        for relative, content in tree_files(rendered).items():
            path = staged / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
            path.chmod(0o755 if _executable(rendered / relative) else 0o644)
        backup = scratch_path / "old"
        had_target = target.exists() or target.is_symlink()
        if had_target:
            target.replace(backup)
        try:
            staged.replace(target)
        except BaseException:
            if (
                had_target
                and backup.exists()
                and not (target.exists() or target.is_symlink())
            ):
                backup.replace(target)
            raise
    return target


def compare_snapshot(name: str, rendered: Path) -> list[str]:
    """
    List how a fresh render differs from the committed snapshot.

    :param name: Example folder name under ``examples/``.
    :param rendered: A fresh render of that example.
    :returns: One line per added, removed, changed or re-moded file; empty when equal.
    """
    expected = (
        tree_files(SNAPSHOTS_DIR / name) if (SNAPSHOTS_DIR / name).is_dir() else {}
    )
    actual = tree_files(rendered)
    problems = [f"new file: {path}" for path in sorted(actual.keys() - expected.keys())]
    problems += [
        f"removed file: {path}" for path in sorted(expected.keys() - actual.keys())
    ]
    for path in sorted(actual.keys() & expected.keys()):
        if actual[path] != expected[path]:
            problems.append(f"changed: {path}")
        elif _executable(rendered / path) != _executable(SNAPSHOTS_DIR / name / path):
            problems.append(f"mode changed: {path}")
    return problems


def tree_files(root: Path) -> dict[str, bytes]:
    """
    Read every file under a render, normalized.

    File and directory symlinks are omitted so snapshots stay portable across
    platforms.

    :param root: A render or snapshot folder.
    :returns: POSIX relative path to normalized content; ``.git`` is skipped.
    :raises ValueError: If ``root`` contains a forbidden artifact directory or file.
    """
    files: dict[str, bytes] = {}
    for dirpath, dirnames, filenames in os.walk(root, topdown=True, followlinks=False):
        for name in dirnames:
            if name in FORBIDDEN_DIRS:
                raise ValueError(
                    f"unexpected artifact directory {Path(dirpath, name)} in {root}"
                )
        for name in filenames:
            if name in FORBIDDEN_DIRS:
                raise ValueError(
                    f"unexpected artifact directory {Path(dirpath, name)} in {root}"
                )
        dirnames[:] = sorted(
            d for d in dirnames if d != ".git" and not Path(dirpath, d).is_symlink()
        )
        for name in sorted(filenames):
            path = Path(dirpath, name)
            if path.is_symlink() or not path.is_file():
                continue
            relative = path.relative_to(root).as_posix()
            files[relative] = normalize(path.read_bytes(), relative)
    return files


def normalize(content: bytes, path: str = ".copier-answers.yml") -> bytes:
    """
    Replace the rendering commit and source path with their markers.

    Only ``.copier-answers.yml`` is rewritten; other files pass through
    unchanged.

    :param content: A file's bytes; binary files pass through unchanged.
    :param path: POSIX relative path of the file being normalized.
    :returns: The normalized bytes.
    """
    if path != ".copier-answers.yml":
        return content
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        return content
    for pattern, replacement in VOLATILE:
        text = pattern.sub(replacement, text)
    return text.encode("utf-8")


def _executable(path: Path) -> bool:
    return bool(path.stat().st_mode & 0o111)
