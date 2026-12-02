# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
Self-hosting: the generator is a render of its own template.

The generator is a python-size repo with the docs block, so it holds every
file such a render gets: workflows, actions, agent setup, tool configs, mise
tasks and community files. ``mise run self`` renders the template with the
answers in ``.config/self.yml`` and keeps each managed file equal to the
render, demo lines stripped (as ``mise run hello-agentic:strip`` does), with a short
overlay where the generator differs (its Jinja sources, snapshots and renders
are not this repo's code).

Files a render owns after its first copy (the project's own words, code,
tests, docs and settings, listed in :data:`PROJECT_OWNED`) are only written
when missing. ``mise run gen`` then keeps the derived files (AGENTS.md,
CODEOWNERS, Renovate, the README's managed regions) current, as in any render.

``mise run self`` rewrites the files; ``mise run self --check`` and the
integration tier fail when they drift.

Example:
    .. code-block:: python

        from hello_agentic.selfhost import self_host

        for line in self_host(check=True):
            print(line)
"""

from __future__ import annotations

import fnmatch
import importlib.machinery
import importlib.util
import json
import os
import re
import shutil
import sys
import tempfile
import warnings
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Annotated, Any

import yaml
from copier import run_copy
from copier.errors import DirtyLocalWarning

from hello_agentic.render import ROOT_DIR

__all__ = [
    "ALWAYS_MANAGED",
    "ANSWERS_SOURCE",
    "GENERATOR_FOLDERS",
    "HELLO_AGENTIC_SOURCES",
    "PROJECT_OWNED",
    "SELF_ANSWERS",
    "SELF_HOSTED",
    "UNSEEDED",
    "Link",
    "Overlay",
    "Seed",
    "managed",
    "render_self",
    "self_files",
    "self_host",
]

SELF_ANSWERS: Annotated[Path, "The answers that describe the generator."] = (
    ROOT_DIR / ".config" / "self.yml"
)
GENERATOR_FOLDERS: Annotated[
    tuple[str, ...],
    "Jinja sources and rendered output, which the generator's own checks skip.",
] = ("template/**", "blocks/**", "defaults/**", "tests/snapshots/**", ".renders/**")
PROJECT_OWNED: Annotated[
    tuple[str, ...],
    "Rendered files the generator writes itself once they exist (globs).",
] = (
    # The project's own words, code, tests and docs.
    "README.md",
    "CHANGELOG.md",
    "CITATION.cff",
    ".github/CONTRIBUTING.md",
    "DEVELOPING.md",
    "pyproject.toml",
    "uv.lock",
    "zensical.toml",
    "conftest.py",
    "src/**",
    "tests/**",
    "docs/**",
    "examples/**",
    # Settings a render edits after its first copy.
    ".config/agents.toml",
    ".config/community.toml",
    ".config/readme.toml",
    ".config/mise/conf.d/generator.toml",
    ".config/vale/styles/config/vocabularies/Project/accept.txt",
    ".git-blame-ignore-revs",
    # Written by `mise run gen`, which checks them.
    "NOTICE",
)
HELLO_AGENTIC_SOURCES: Annotated[
    tuple[str, ...],
    "The template's own sources: changing any of them changes every render.",
] = (
    "copier.yml",
    "template/**",
    "blocks/**",
    "includes/**",
    "extensions/**",
    "defaults/**",
)
ALWAYS_MANAGED: Annotated[
    tuple[str, ...],
    "Paths inside PROJECT_OWNED globs that still follow the render.",
] = (
    "docs/.scripts/macros.py",
    "docs/.scripts/griffe_code_blocks.py",
    "docs/project/security-baseline.md",
)
UNSEEDED: Annotated[
    tuple[str, ...],
    "Project-owned globs never seeded: the render's demo package, tests and examples.",
] = ("src/**", "tests/**", "examples/**", "conftest.py", "docs/assets/logo-*.svg")
REGION: Annotated[
    re.Pattern[str],
    "A region ``mise run gen`` writes (``>>> name`` through ``<<< name``).",
] = re.compile(
    r"^[ \t]*(?:#|//|<!--)[ \t]*>>> (?P<name>[\w:-]+)"
    r"(?:[ \t]+>>>|[ \t]*-->)?[ \t]*\n"
    r".*?^[ \t]*(?:#|//|<!--)[ \t]*<<< (?P=name)"
    r"(?:[ \t]+<<<|[ \t]*-->)?[ \t]*(?:\n|\Z)",
    re.MULTILINE | re.DOTALL,
)
MANAGED_LINE: Annotated[
    re.Pattern[str],
    "The managed-file notice a render carries, replaced in self-hosted copies.",
] = re.compile(
    r"^(?:(?P<prefix>#|//|<!--) )?Managed by"
    r" markurtz/hello-agentic .*?(?P<suffix> -->)?$",
    re.MULTILINE,
)
SELF_NOTICE: Annotated[
    str,
    "Marker identifying self-hosted managed files so obsolete orphans are caught.",
] = "Managed by markurtz/hello-agentic (its own render):"
SKIP_ORPHAN_PARTS: Annotated[
    frozenset[str],
    "Folders skipped when scanning the generator root for orphaned managed files.",
] = frozenset(
    {
        ".git",
        ".venv",
        "venv",
        "node_modules",
        "__pycache__",
        ".pytest_cache",
        ".ruff_cache",
        ".mypy_cache",
        ".cache",
        "site",
        "dist",
        "build",
        "target",
        ".next",
        ".astro",
        "coverage",
        "htmlcov",
        "plans",
    }
)

ANSWERS_SOURCE: Annotated[
    list[tuple[re.Pattern[str], str]],
    "The answers file's template commit and source: the generator is its own "
    "source, so there is no template version to update to.",
] = [
    (re.compile(r"^_commit: .*\n", re.MULTILINE), ""),
    (re.compile(r"^_src_path: .*$", re.MULTILINE), "_src_path: ."),
]


@dataclass(frozen=True)
class Overlay:
    """
    The generator's changes to one rendered file.

    :param extend: Array keys (``key = [...]``) and the items to add to each.
    :param replace: Exact text pairs, each of which must occur in the render.
    :param replace_re: Regex ``(pattern, replacement)`` pairs matched once each.
    :param preserve_re: Regex patterns whose matched values stay as in the
        existing target file (preserving generator customizations across ``self``).
    :param append: Text added at the end of the file.
    """

    extend: dict[str, tuple[str, ...]] = field(default_factory=dict)
    replace: tuple[tuple[str, str], ...] = ()
    replace_re: tuple[tuple[str, str], ...] = ()
    preserve_re: tuple[str, ...] = ()
    append: str = ""


@dataclass(frozen=True)
class Link:
    """
    A symlink managed or seeded by self-hosting.

    :param target: The link target as a POSIX relative string.
    """

    target: str


@dataclass(frozen=True)
class Seed:
    """
    A project-owned file's first version, written only when it is missing.

    :param content: The rendered text (demo lines stripped), bytes or :class:`Link`.
    """

    content: str | bytes | Link


SELF_HOSTED: Annotated[
    dict[str, Overlay],
    "Managed files the generator changes, with its overlay for each.",
] = {
    ".env.example": Overlay(
        # The generator's package has no settings class, so no package keys.
        replace=(
            (
                (
                    "# --- markurtz/hello-agentic settings"
                    " (src/hello_agentic/settings.py)\n"
                    "# Log level for the package's loggers:"
                    " debug, info, warning or error.\n"
                    "# HELLO_AGENTIC_LOG_LEVEL=warning\n"
                    "# 1 also sends log records to OpenTelemetry"
                    " (needs the opentelemetry extra).\n"
                    "# HELLO_AGENTIC_OPENTELEMETRY=0\n"
                ),
                (
                    "# --- Generator\n"
                    "# 1 skips the registry name checks in renders"
                    " (set in generator.toml).\n"
                    "# HELLO_AGENTIC_OFFLINE=1\n"
                ),
            ),
        )
    ),
    ".pre-commit-config.yaml": Overlay(
        replace=(
            (
                (
                    "      - id: end-of-file-fixer\n"
                    "        exclude: ^(LICENSES/|.*(?:^|/)"
                    "(?:[^/]+\\.lock|pnpm-lock\\.yaml)$)\n"
                    "      - id: mixed-line-ending\n"
                    "        args: [--fix=lf]\n"
                    "        exclude: ^(LICENSES/|.*(?:^|/)"
                    "(?:[^/]+\\.lock|pnpm-lock\\.yaml)$)\n"
                    "      - id: trailing-whitespace\n"
                    "        args: [--markdown-linebreak-ext=md]\n"
                    "        exclude: ^(LICENSES/|.*(?:^|/)"
                    "(?:[^/]+\\.lock|pnpm-lock\\.yaml)$)\n"
                ),
                (
                    "      # Generator only: Jinja sources and snapshots keep "
                    "their bytes.\n"
                    "      - id: end-of-file-fixer\n"
                    "        exclude: ^(template/|blocks/|includes/|defaults/|"
                    "tests/snapshots/|LICENSES/|.*(?:^|/)"
                    "(?:[^/]+\\.lock|pnpm-lock\\.yaml)$)\n"
                    "      - id: mixed-line-ending\n"
                    "        args: [--fix=lf]\n"
                    "        exclude: ^(template/|blocks/|includes/|defaults/|"
                    "tests/snapshots/|LICENSES/|.*(?:^|/)"
                    "(?:[^/]+\\.lock|pnpm-lock\\.yaml)$)\n"
                    "      - id: trailing-whitespace\n"
                    "        args: [--markdown-linebreak-ext=md]\n"
                    "        exclude: ^(template/|blocks/|includes/|defaults/|"
                    "tests/snapshots/|LICENSES/|.*(?:^|/)"
                    "(?:[^/]+\\.lock|pnpm-lock\\.yaml)$)\n"
                ),
            ),
            (
                (
                    "      - id: format\n"
                    "        name: mise run format\n"
                    "        entry: mise run --quiet format\n"
                    "        language: system\n"
                    "        require_serial: true\n"
                ),
                (
                    "      - id: format\n"
                    "        name: mise run format\n"
                    "        entry: mise run --quiet format\n"
                    "        language: system\n"
                    "        require_serial: true\n"
                    "        # Generator only: Jinja sources and snapshots keep "
                    "their bytes.\n"
                    "        exclude: ^(template|blocks|includes|defaults|"
                    "tests/snapshots)/\n"
                ),
            ),
            (
                (
                    "      - id: gitleaks\n"
                    "        name: gitleaks (staged)\n"
                    "        entry: mise exec -- gitleaks git --pre-commit "
                    "--staged --redact --no-banner --config .config/gitleaks.toml\n"
                    "        language: system\n"
                    "        pass_filenames: false\n"
                ),
                (
                    "      - id: gitleaks\n"
                    "        name: gitleaks (staged)\n"
                    "        entry: mise exec -- gitleaks git --pre-commit "
                    "--staged --redact --no-banner --config .config/gitleaks.toml\n"
                    "        language: system\n"
                    "        pass_filenames: false\n"
                    "        always_run: true\n"
                ),
            ),
        )
    ),
    ".gitignore": Overlay(
        append=(
            "\n# Generator only: renders made by `mise run render` and the tests.\n"
            "/.renders/\n"
            "# The template's own .env.example source, which `.env.*` above ignores.\n"
            "!.env.example.jinja\n"
        )
    ),
    "REUSE.toml": Overlay(
        append=(
            "\n# Generator only: the template's license texts and app icons, and the\n"
            "# rendered snapshots, which hold their own headers or none.\n"
            "[[annotations]]\n"
            "path = [\n"
            '  "tests/snapshots/**",\n'
            '  "template/**/icons/**",\n'
            "]\n"
            'precedence = "closest"\n'
            "SPDX-FileCopyrightText ="
            ' "Copyright contributors to the markurtz/hello-agentic project"\n'
            'SPDX-License-Identifier = "Apache-2.0"\n\n'
            "[[annotations]]\n"
            "path = [\n"
            '  "template/LICENSE",\n'
            '  "template/LICENSES/Apache-2.0.txt",\n'
            "]\n"
            'precedence = "closest"\n'
            'SPDX-FileCopyrightText = "Copyright 2004 The Apache Software Foundation"\n'
            'SPDX-License-Identifier = "Apache-2.0"\n\n'
            "[[annotations]]\n"
            'path = ["template/LICENSES/CC-BY-SA-4.0.txt"]\n'
            'precedence = "closest"\n'
            'SPDX-FileCopyrightText = "Copyright Creative Commons Corporation"\n'
            'SPDX-License-Identifier = "CC-BY-SA-4.0"\n'
        )
    ),
    ".gitattributes": Overlay(
        append=(
            "\n# Generator only: rendered snapshots collapse in reviews, and the\n"
            "# templates read as Jinja.\n"
            "tests/snapshots/** linguist-generated=true skip-checks\n"
            "*.jinja linguist-language=Jinja\n"
            "# Jinja sources are not this repo's code: the verbs leave them alone.\n"
            "template/** skip-checks\n"
            "blocks/** skip-checks\n"
            "defaults/** skip-checks\n"
            "includes/** skip-checks\n"
        )
    ),
    ".config/typos.toml": Overlay(
        extend={"extend-exclude": ("tests/snapshots/**", ".renders/**")},
        append=(
            "# Generator only: terms and codenames cited in docs/concepts/.\n"
            'CNA = "CNA"\n'
            'certifi = "certifi"\n'
        ),
    ),
    ".config/rumdl.toml": Overlay(extend={"exclude": GENERATOR_FOLDERS}),
    ".config/tombi.toml": Overlay(extend={"exclude": GENERATOR_FOLDERS}),
    ".config/agnix.toml": Overlay(extend={"exclude": GENERATOR_FOLDERS}),
    ".config/yamlfmt.yaml": Overlay(
        replace=(
            (
                "  - .github/workflows/*.lock.yml\n",
                "  - .github/workflows/*.lock.yml\n"
                + "".join(f"  - {glob}\n" for glob in GENERATOR_FOLDERS),
            ),
        )
    ),
    ".config/yamllint.yaml": Overlay(
        replace=(
            (
                "  .github/workflows/*.lock.yml\n",
                "  .github/workflows/*.lock.yml\n"
                + "".join(
                    f"  {glob.removesuffix('**').rstrip('/')}/\n"
                    for glob in GENERATOR_FOLDERS
                ),
            ),
        )
    ),
    ".config/oxfmtrc.json": Overlay(
        replace=(
            (
                '    "pnpm-lock.yaml"\n  ]',
                '    "pnpm-lock.yaml",\n'
                + ",\n".join(f'    "{glob}"' for glob in GENERATOR_FOLDERS)
                + "\n  ]",
            ),
        )
    ),
    ".config/trivy.yaml": Overlay(
        replace=(
            (
                (
                    "  skip-dirs:\n"
                    "    - .venv\n"
                    "    - node_modules\n"
                    "    - site\n"
                    "    - target\n"
                ),
                "  skip-dirs:\n"
                "    - .venv\n"
                "    - node_modules\n"
                "    - site\n"
                "    - target\n"
                + "".join(
                    f"    - {glob.removesuffix('**').rstrip('/')}\n"
                    for glob in GENERATOR_FOLDERS
                ),
            ),
        )
    ),
    ".config/mise/config.toml": Overlay(
        replace=(
            (
                (
                    "# hatchling always ships .gitignore in the sdist, so that "
                    "one check is off for it.\n"
                    "pydistcheck --ignore unexpected-files "
                    "dist/hello_agentic-*.tar.gz"
                ),
                (
                    "# [tool.pydistcheck] in pyproject.toml configures the sdist "
                    "ignores.\n"
                    "pydistcheck dist/hello_agentic-*.tar.gz"
                ),
            ),
        )
    ),
    ".config/lychee.toml": Overlay(
        replace=(
            (
                '  "^https://github\\\\.com/markurtz/hello-agentic([/#?]|$)",\n',
                (
                    '  "^https://github\\\\.com/markurtz/hello-agentic([/#?]|$)",\n'
                    '  "^https://github\\\\.com/markurtz/hello-agentic-(apache2\\\\.0|python|polyglot)([/#?]|$)",\n'
                ),
            ),
        )
    ),
    # The template sources feed the tests and the docs, so a PR that touches only
    # them still runs both (.github/filters.yml follows blocks.toml).
    ".config/blocks.toml": Overlay(
        replace=(
            (
                '"uv.lock", ".python-version", ".config/mise/tasks/python/**"]',
                '"uv.lock", ".python-version", ".config/mise/tasks/python/**", '
                + ", ".join(f'"{glob}"' for glob in HELLO_AGENTIC_SOURCES)
                + "]",
            ),
            (
                '".config/vale.ini", ".config/vale/**"]',
                '".config/vale.ini", ".config/vale/**", "blocks/**", "extensions/**"]',
            ),
        )
    ),
    # Generator only: allow the generator's own workflow in weekly drift checks,
    # and preserve generator-owned [bots] / [actions.execution] settings, while
    # keeping rulesets, environments, and Actions policies identical to python
    # (hello-agentic:repo-gen label regions stay spliced).
    ".github/settings.toml": Overlay(
        extend={"local_workflows": ("generator.yml",)},
        preserve_re=(
            (
                r"(?m)^(?P<prefix>\[actions\.execution\]\n"
                r"(?:(?![ \t]*\[)[^\n]*\n)*?[ \t]*mode[ \t]*=[ \t]*)"
                r"(?P<value>\"[^\"]*\")"
            ),
            (
                r"(?m)^(?P<prefix>\[bots\]\n"
                r"(?:(?![ \t]*\[)[^\n]*\n)*?[ \t]*app_slug[ \t]*=[ \t]*)"
                r"(?P<value>\"[^\"]*\")"
            ),
        ),
    ),
    # Generator only: run test_update_from_last_release and tag-aware checks on
    # PRs without slowing downstream checkouts.
    ".github/workflows/ci.yml": Overlay(
        replace_re=(
            (
                (
                    r"      # Depth 2 keeps the PR merge commit's base parent for "
                    r"changed-line unit coverage\.\n"
                    r"(      - uses: actions/checkout@[^\n]+\n"
                    r"        with:\n"
                    r"          persist-credentials: false\n"
                    r"          fetch-depth: )2\b"
                ),
                (
                    r"      # Full history keeps release tags reachable for "
                    r"test_update_from_last_release (generator only).\n"
                    r"\g<1>0"
                ),
            ),
            (
                (
                    r"      # Depth 2 keeps the PR merge commit's base parent "
                    r"when available\.\n"
                    r"(      - uses: actions/checkout@[^\n]+\n"
                    r"        with:\n"
                    r"          persist-credentials: false\n"
                    r"          fetch-depth: )2\b"
                ),
                (
                    r"      # Full history keeps release tags reachable for "
                    r"test_update_from_last_release (generator only).\n"
                    r"\g<1>0"
                ),
            ),
        )
    ),
    # Generator only: keep full git history on weekly tests for tag-aware suites.
    ".github/workflows/weekly.yml": Overlay(
        replace_re=(
            (
                (
                    r"(  tests:\n"
                    r"    name: weekly \| tests \(on_weekly included\)\n"
                    r"(?:    [^\n]*\n|\n)*?"
                    r"      - uses: actions/checkout@[^\n]+\n"
                    r"        with:\n"
                    r"          persist-credentials: false\n)"
                ),
                r"\g<1>          fetch-depth: 0\n",
            ),
        )
    ),
}


def render_self(destination: Path, *, source: Path = ROOT_DIR) -> Path:
    """
    Render the template with the generator's own answers.

    :param destination: An empty or missing folder for the render.
    :param source: The copier source, the working tree by default.
    :returns: The render folder.
    """
    answers = yaml.safe_load(SELF_ANSWERS.read_text(encoding="utf-8"))
    with warnings.catch_warnings():
        # Rendering the working tree, edits included, is the point here.
        warnings.simplefilter("ignore", DirtyLocalWarning)
        _copy(source, destination, answers)
    return destination


def _copy(source: Path, destination: Path, answers: dict[str, Any]) -> None:
    run_copy(
        str(source),
        destination,
        data=answers,
        vcs_ref="HEAD",
        defaults=True,
        unsafe=True,
        quiet=True,
        skip_tasks=True,
    )


def self_files(render: Path) -> dict[str, str | bytes | Seed | Link]:
    """
    Build the generator's managed files from a render.

    :param render: A render from ``render_self``.
    :returns: Each rendered path (demo files left out) and the text, bytes or
        :class:`Link` the generator should hold, or a :class:`Seed` for a
        project-owned file.
    :raises ValueError: If an overlay does not apply to its rendered file.
    """
    strip = _strip_module(render)
    files: dict[str, str | bytes | Seed | Link] = {}
    for source in sorted(render.rglob("*")):
        path = source.relative_to(render).as_posix()
        parts = source.relative_to(render).parts
        if (
            ".git" in parts
            or "__pycache__" in parts
            or not (source.is_file() or source.is_symlink())
        ):
            continue
        if source.is_symlink():
            link = Link(source.readlink().as_posix())
            if managed(path):
                files[path] = link
            elif not any(fnmatch.fnmatchcase(path, glob) for glob in UNSEEDED):
                files[path] = Seed(link)
            continue
        try:
            text = source.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            # Images and other binary files are copied as they are.
            data = source.read_bytes()
            files[path] = data if managed(path) else Seed(data)
            continue
        if strip is not None and strip.demo_file(text):
            continue
        if strip is not None:
            text = strip.strip_text(text, path)
        if managed(path):
            files[path] = _overlay(path, text)
        elif not any(fnmatch.fnmatchcase(path, glob) for glob in UNSEEDED):
            files[path] = Seed(_overlay(path, text))
    return files


def managed(path: str) -> bool:
    """
    Tell whether the render owns a file the generator holds.

    :param path: A forward-slash path relative to the root.
    :returns: False for a path that matches :data:`PROJECT_OWNED`, unless
        :data:`ALWAYS_MANAGED` names it.
    """
    if path in ALWAYS_MANAGED:
        return True
    return not any(fnmatch.fnmatchcase(path, glob) for glob in PROJECT_OWNED)


def self_host(*, check: bool = False, root: Path = ROOT_DIR) -> list[str]:
    """
    Write the managed files, or report the ones that drifted.

    Project-owned files are written only when missing; managed files are
    rewritten (or reported) whenever they differ from the render.

    :param check: Report drift instead of writing.
    :param root: The generator root to write into.
    :returns: One line per written or drifted file.
    """
    with tempfile.TemporaryDirectory(prefix="template-self-") as scratch:
        render = render_self(Path(scratch) / "render")
        wanted = self_files(render)
        executable = {
            path
            for path in wanted
            if not (render / path).is_symlink()
            and (render / path).stat().st_mode & 0o111
        }
    lines: list[str] = []
    for path, text in wanted.items():
        target = root / path
        if isinstance(text, Seed):
            line = _sync_seed(target, path, text.content, check=check)
        elif isinstance(text, bytes):
            line = _sync_bytes(target, path, text, check=check)
        elif isinstance(text, Link):
            line = _sync_link(target, path, text.target, check=check)
        else:
            line = _sync_text(target, path, text, path in executable, check=check)
        if line:
            lines.append(line)
    for orphan in _find_orphans(root, wanted):
        relative = orphan.relative_to(root).as_posix()
        if check:
            lines.append(f"{relative} is orphaned (no longer rendered)")
        else:
            orphan.unlink()
            lines.append(f"removed orphan {relative}")
    return lines


def _keep_orphan_dir(rel_dir: Path, dirname: str) -> bool:
    if dirname in SKIP_ORPHAN_PARTS:
        return False
    child_rel = (rel_dir / dirname).as_posix() if rel_dir != Path() else dirname
    return not any(
        fnmatch.fnmatchcase(f"{child_rel}/", glob) for glob in GENERATOR_FOLDERS
    )


def _find_orphans(
    root: Path, wanted: dict[str, str | bytes | Seed | Link]
) -> list[Path]:
    """Return managed files carrying the notice that are no longer rendered."""
    orphans: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root, topdown=True, followlinks=False):
        rel_dir = Path(dirpath).relative_to(root)
        dirnames[:] = sorted(d for d in dirnames if _keep_orphan_dir(rel_dir, d))
        for filename in sorted(filenames):
            candidate = Path(dirpath, filename)
            if candidate.is_symlink() or not candidate.is_file():
                continue
            relative = candidate.relative_to(root).as_posix()
            if relative in wanted or not managed(relative):
                continue
            if any(fnmatch.fnmatchcase(relative, glob) for glob in GENERATOR_FOLDERS):
                continue
            try:
                head = "\n".join(
                    candidate.read_text(encoding="utf-8").splitlines()[:10]
                )
            except UnicodeDecodeError:
                continue
            if SELF_NOTICE in head:
                orphans.append(candidate)
    return sorted(orphans)


def _sync_seed(
    target: Path, path: str, seed: str | bytes | Link, *, check: bool
) -> str | None:
    """Write a project-owned file or link only when it is missing."""
    if target.exists() or target.is_symlink():
        return None
    if check:
        return f"{path} is missing (the render has one)"
    if isinstance(seed, Link):
        target.parent.mkdir(parents=True, exist_ok=True)
        target.symlink_to(seed.target)
        return f"linked {path}"
    _write(target, seed)
    return f"wrote {path}"


def _sync_bytes(target: Path, path: str, data: bytes, *, check: bool) -> str | None:
    """Keep a binary file equal to the render's."""
    if target.is_file() and not target.is_symlink() and target.read_bytes() == data:
        return None
    if check:
        return f"{path} differs from the render"
    _write(target, data)
    return f"wrote {path}"


def _sync_link(target: Path, path: str, link: str, *, check: bool) -> str | None:
    """Keep a symlink pointing where the render's does."""
    if target.is_symlink() and target.readlink().as_posix() == link:
        return None
    if check:
        return f"{path} should link to {link}"
    if target.is_symlink():
        target.unlink()
    elif target.is_dir():
        shutil.rmtree(target)
    elif target.exists():
        target.unlink()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.symlink_to(link)
    return f"linked {path}"


def _sync_text(
    target: Path, path: str, text: str, executable: bool, *, check: bool
) -> str | None:
    """Keep a text file equal to the render's, outside the regions gen writes."""
    current = (
        target.read_text(encoding="utf-8")
        if target.is_file() and not target.is_symlink()
        else None
    )
    overlay = SELF_HOSTED.get(path)
    if current is not None and overlay is not None and overlay.preserve_re:
        text = _preserve(text, current, overlay.preserve_re)
    mode_ok = current is None or _executable(target) == executable
    # Regions are `mise run gen`'s to write, and it checks them itself.
    if current is not None and _blank(current) == _blank(text) and mode_ok:
        return None
    if check:
        return f"{path} differs from the render"
    _write(target, _splice(text, current or ""))
    if executable:
        target.chmod(target.stat().st_mode | 0o111)
    else:
        target.chmod(target.stat().st_mode & ~0o111)
    return f"wrote {path}"


def _preserve(text: str, current: str, patterns: tuple[str, ...]) -> str:
    """Copy generator-owned values matching ``patterns`` from ``current``."""
    for pattern in patterns:
        found = re.search(pattern, current)
        if found is None:
            continue
        groups = found.groupdict()
        if "prefix" in groups and "value" in groups:
            value = groups["value"]
            text, _ = re.subn(
                pattern, lambda m, v=value: m.group("prefix") + v, text, count=1
            )
        else:
            value = found.group(0)
            text, _ = re.subn(pattern, lambda _m, v=value: v, text, count=1)
    return text


def _executable(path: Path) -> bool:
    """Tell whether any execute bit is set."""
    return bool(path.stat().st_mode & 0o111)


def _blank(text: str) -> str:
    """Drop the generated regions and the blank lines around them, for comparison."""
    text = REGION.sub("", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip("\n")


def _splice(text: str, current: str) -> str:
    """Keep the current file's generated regions in the rendered text."""
    kept = {match["name"]: match[0] for match in REGION.finditer(current)}
    return REGION.sub(lambda match: kept.get(match["name"], match[0]), text)


def _write(target: Path, text: str | bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.is_symlink():
        target.unlink()
    if isinstance(text, bytes):
        target.write_bytes(text)
    else:
        target.write_text(text, encoding="utf-8", newline="\n")


def _overlay(path: str, text: str) -> str:
    text = text.replace(
        "contributors to the template project",
        "contributors to the markurtz/hello-agentic project",
    )
    text = MANAGED_LINE.sub(
        lambda match: (
            f"{match.group('prefix') + ' ' if match.group('prefix') else ''}"
            "Managed by markurtz/hello-agentic (its own render):"
            " change the template, then run `mise run self`."
            f"{match.group('suffix') or ''}"
        ),
        text,
    )
    if path == ".copier-answers.yml":
        for pattern, value in ANSWERS_SOURCE:
            text = pattern.sub(value, text)
    overlay = SELF_HOSTED.get(path)
    if overlay is None:
        return text
    for old, new in overlay.replace:
        if old not in text:
            raise ValueError(f"{path} has no {old!r} to replace")
        text = text.replace(old, new)
    for pattern, repl in overlay.replace_re:
        text, count = re.subn(pattern, repl, text, count=1, flags=re.MULTILINE)
        if count == 0:
            raise ValueError(f"{path} has no match for {pattern!r} to replace")
    for key, items in overlay.extend.items():
        text = _extend(text, key, items, path)
    if overlay.append:
        text = text.rstrip("\n") + "\n" + overlay.append
    return text


def _strip_module(render: Path) -> ModuleType | None:
    """Load the render's ``hello-agentic:strip`` script, which knows the markers."""
    script = render / ".config/mise/tasks/hello-agentic/strip"
    if not script.is_file():
        return None
    loader = importlib.machinery.SourceFileLoader("_template_strip", str(script))
    spec = importlib.util.spec_from_loader("_template_strip", loader)
    if spec is None:
        return None
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


def _find_array_bounds(text: str, key: str, path: str) -> tuple[int, int]:
    match = re.search(rf"^({re.escape(key)}[ \t]*=[ \t]*\[)", text, re.MULTILINE)
    if match is None:
        raise ValueError(f"{path} has no {key} array to extend")
    start = match.end(1)
    depth = 1
    in_quote: str | None = None
    escaped = False
    in_comment = False
    for idx in range(start, len(text)):
        ch = text[idx]
        if in_comment:
            in_comment = ch != "\n"
        elif in_quote is not None:
            escaped, in_quote = _step_quote(ch, in_quote, escaped)
        elif ch == "#":
            in_comment = True
        elif ch in ('"', "'"):
            in_quote = ch
        elif ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                return start, idx
    raise ValueError(f"{path} has unclosed {key} array")


def _step_quote(ch: str, quote: str, escaped: bool) -> tuple[bool, str | None]:
    if escaped:
        return False, quote
    if ch == "\\" and quote == '"':
        return True, quote
    if ch == quote:
        return False, None
    return False, quote


def _split_code_comment(line: str) -> tuple[str, str]:
    in_quote: str | None = None
    escaped = False
    for idx, ch in enumerate(line):
        if in_quote is not None:
            escaped, in_quote = _step_quote(ch, in_quote, escaped)
        elif ch in ('"', "'"):
            in_quote = ch
        elif ch == "#":
            return line[:idx], line[idx:]
    return line, ""


def _append_multiline_items(body: str, items: tuple[str, ...]) -> str:
    indent = re.search(r"\n([ \t]+)\S", body)
    pad = indent.group(1) if indent else "  "
    head, tail = body.rsplit("\n", 1)
    lines = head.splitlines()
    for idx in range(len(lines) - 1, -1, -1):
        code, comment = _split_code_comment(lines[idx])
        stripped = code.rstrip()
        if not stripped:
            continue
        if not stripped.endswith((",", "[")):
            ws = code[len(stripped) :]
            lines[idx] = f"{stripped},{ws}{comment}"
        break
    head_joined = "\n".join(lines) + "\n" if lines else "\n"
    added = "".join(f"{pad}{json.dumps(item)},\n" for item in items)
    return f"{head_joined}{added}{tail}"


def _extend(text: str, key: str, items: tuple[str, ...], path: str) -> str:
    start, end = _find_array_bounds(text, key, path)
    body = text[start:end]
    if "\n" in body:
        new_body = _append_multiline_items(body, items)
    else:
        existing = body.strip().rstrip(",").strip()
        parts = [*([existing] if existing else []), *(json.dumps(i) for i in items)]
        new_body = ", ".join(parts)
    return text[:start] + new_body + text[end:]
