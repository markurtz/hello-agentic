# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""
Committed snapshots of each example render (A4.10).

``tests/snapshots/<example>/`` holds the full tree copier renders for that
example (post-render tasks skipped, so no derived files). A change to rendered
output shows up as a diff of these files in review, and the integration tests
fail until the snapshots are refreshed with ``mise run snapshots``.

The template commit that rendered a tree appears in ``.copier-answers.yml`` and
in every managed-file header, and the answers file also records where the
generator was checked out. Both are replaced by fixed markers so snapshots only
change when output does, on any machine.

Example:
    .. code-block:: python

        from template_tools.snapshots import compare_snapshot, update_snapshot

        update_snapshot("general")
        assert compare_snapshot("general", render_example("general")) == []
"""

from __future__ import annotations

import re
import shutil
import tempfile
from pathlib import Path
from typing import Annotated

from template_tools.render import ROOT_DIR, render_example

__all__ = [
    "COMMIT_MARKER",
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
    "Template commit and source path patterns; they vary by commit and machine.",
] = [
    (re.compile(r"^(_commit: ).*$", re.MULTILINE), rf"\g<1>{COMMIT_MARKER}"),
    (re.compile(r"^(_src_path: ).*$", re.MULTILINE), rf"\g<1>{SOURCE_MARKER}"),
    (
        re.compile(r"(Managed by markurtz/template )\S+"),
        rf"\g<1>{COMMIT_MARKER}",
    ),
]


def update_snapshot(name: str) -> Path:
    """
    Re-render an example and replace its snapshot.

    :param name: Example folder name under ``examples/``.
    :returns: The snapshot folder.
    """
    target = SNAPSHOTS_DIR / name
    with tempfile.TemporaryDirectory() as scratch:
        rendered = render_example(
            name, destination=Path(scratch) / name, skip_tasks=True
        )
        if target.exists():
            shutil.rmtree(target)
        for relative, content in tree_files(rendered).items():
            path = target / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
            path.chmod((rendered / relative).stat().st_mode & 0o777)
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

    :param root: A render or snapshot folder.
    :returns: POSIX relative path to normalized content; ``.git`` is skipped.
    """
    files: dict[str, bytes] = {}
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if ".git" in relative.parts or not path.is_file() or path.is_symlink():
            continue
        files[relative.as_posix()] = normalize(path.read_bytes())
    return files


def normalize(content: bytes) -> bytes:
    """
    Replace the rendering commit and source path with their markers.

    :param content: A file's bytes; binary files pass through unchanged.
    :returns: The normalized bytes.
    """
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        return content
    for pattern, replacement in VOLATILE:
        text = pattern.sub(replacement, text)
    return text.encode("utf-8")


def _executable(path: Path) -> bool:
    return bool(path.stat().st_mode & 0o111)
