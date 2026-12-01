# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""
Self-hosting: the generator is a render of its own template.

The generator is a python-size repo with the docs block, so it holds every
file such a render gets: workflows, actions, agent setup, tool configs, mise
tasks and community files. ``mise run self`` renders the template with the
answers in ``.config/self.yml`` and keeps each managed file equal to the
render, demo lines stripped (as ``mise run template:strip`` does), with a short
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

        from template_tools.selfhost import self_host

        for line in self_host(check=True):
            print(line)
"""

from __future__ import annotations

import fnmatch
import importlib.machinery
import importlib.util
import re
import tempfile
import warnings
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Annotated, Any

import yaml
from copier import run_copy

from template_tools.render import ROOT_DIR

__all__ = [
    "ALWAYS_MANAGED",
    "ANSWERS_SOURCE",
    "GENERATOR_FOLDERS",
    "PROJECT_OWNED",
    "SELF_ANSWERS",
    "SELF_HOSTED",
    "TEMPLATE_SOURCES",
    "UNSEEDED",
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
TEMPLATE_SOURCES: Annotated[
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
] = ("src/**", "tests/**", "examples/**", "conftest.py")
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
    r"^(?:(?P<prefix>#|//|<!--) )?Managed by markurtz/template .*?(?P<suffix> -->)?$",
    re.MULTILINE,
)
SELF_NOTICE: Annotated[
    str,
    "Marker identifying self-hosted managed files so obsolete orphans are caught.",
] = "Managed by markurtz/template (its own render):"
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
    :param append: Text added at the end of the file.
    """

    extend: dict[str, tuple[str, ...]] = field(default_factory=dict)
    replace: tuple[tuple[str, str], ...] = ()
    replace_re: tuple[tuple[str, str], ...] = ()
    append: str = ""


@dataclass(frozen=True)
class Seed:
    """
    A project-owned file's first version, written only when it is missing.

    :param content: The rendered text (demo lines stripped) or bytes.
    """

    content: str | bytes


SELF_HOSTED: Annotated[
    dict[str, Overlay],
    "Managed files the generator changes, with its overlay for each.",
] = {
    ".env.example": Overlay(
        # The generator's package has no settings class, so no package keys.
        replace=(
            (
                (
                    "# --- markurtz/template settings"
                    " (src/template_tools/settings.py)\n"
                    "# Log level for the package's loggers:"
                    " debug, info, warning or error.\n"
                    "# TEMPLATE_TOOLS_LOG_LEVEL=warning\n"
                    "# 1 also sends log records to OpenTelemetry"
                    " (needs the opentelemetry extra).\n"
                    "# TEMPLATE_TOOLS_OPENTELEMETRY=0\n"
                ),
                (
                    "# --- Generator\n"
                    "# 1 skips the registry name checks in renders"
                    " (set in generator.toml).\n"
                    "# TEMPLATE_OFFLINE=1\n"
                ),
            ),
        )
    ),
    ".pre-commit-config.yaml": Overlay(
        replace=(
            (
                "fail_fast: false\n",
                (
                    "fail_fast: false\n"
                    "# Generator only: Jinja sources and snapshots keep their bytes.\n"
                    "exclude: ^(template|blocks|includes|defaults|tests/snapshots)/\n"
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
            '  "template/LICENSE",\n'
            '  "template/LICENSES/**",\n'
            '  "template/**/icons/**",\n'
            "]\n"
            'precedence = "closest"\n'
            "SPDX-FileCopyrightText ="
            ' "Copyright contributors to the markurtz/template project"\n'
            'SPDX-License-Identifier = "Apache-2.0"\n'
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
            "# Generator only: terms and codenames cited in plans/research/.\n"
            'CNA = "CNA"\n'
            'Jod = "Jod"\n'
            'Pn = "Pn"\n'
            'certifi = "certifi"\n'
            'copie = "copie"\n'
            'tak = "tak"\n'
        ),
    ),
    ".config/rumdl.toml": Overlay(
        extend={"exclude": GENERATOR_FOLDERS},
        replace=(
            (
                '"docs/index.md" = ["MD033"]\n',
                (
                    "# Generator only: the home page opens with the hero block,"
                    " whose first\n"
                    "# element is the H1.\n"
                    '"docs/index.md" = ["MD033", "MD041"]\n'
                ),
            ),
        ),
    ),
    ".config/tombi.toml": Overlay(extend={"exclude": GENERATOR_FOLDERS}),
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
    ".config/mise/config.toml": Overlay(
        replace=(
            (
                "pydistcheck --ignore unexpected-files dist/template_tools-*.tar.gz",
                "pydistcheck dist/template_tools-*.tar.gz",
            ),
        )
    ),
    ".config/lychee.toml": Overlay(
        replace=(
            (
                '  "^https://github\\\\.com/markurtz/template([/#?]|$)",\n',
                (
                    '  "^https://github\\\\.com/markurtz/template([/#?]|$)",\n'
                    '  "^https://github\\\\.com/markurtz/template-(apache2\\\\.0|python|polyglot)([/#?]|$)",\n'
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
                + ", ".join(f'"{glob}"' for glob in TEMPLATE_SOURCES)
                + "]",
            ),
            (
                '".config/vale.ini", ".config/vale/**"]',
                '".config/vale.ini", ".config/vale/**", "blocks/**", "extensions/**"]',
            ),
        )
    ),
    # Generator only: allow the generator's own workflow in weekly drift checks,
    # while keeping every ruleset, environment, security toggle and Actions policy
    # identical to the python render (# >>> template:repo-gen labels stay spliced).
    ".github/settings.toml": Overlay(
        extend={"local_workflows": ("generator.yml",)},
    ),
    # Generator only: run test_update_from_last_release on PRs without slowing
    # downstream checkouts (python-cov keeps fetch-depth: 2).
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
        warnings.simplefilter("ignore")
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


def self_files(render: Path) -> dict[str, str | bytes | Seed]:
    """
    Build the generator's managed files from a render.

    :param render: A render from ``render_self``.
    :returns: Each rendered path (demo files left out) and the text (bytes
        for a binary file) the generator should hold, or a :class:`Seed` for a
        project-owned file.
    :raises ValueError: If an overlay does not apply to its rendered file.
    """
    strip = _strip_module(render)
    files: dict[str, str | bytes | Seed] = {}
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
            files[path] = f"symlink:{source.readlink().as_posix()}"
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
        elif text.startswith("symlink:"):
            line = _sync_link(target, path, text.removeprefix("symlink:"), check=check)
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


def _find_orphans(root: Path, wanted: dict[str, str | bytes | Seed]) -> list[Path]:
    """Return managed files carrying the notice that are no longer rendered."""
    orphans: list[Path] = []
    for candidate in sorted(root.rglob("*")):
        if not candidate.is_file() or candidate.is_symlink():
            continue
        parts = candidate.relative_to(root).parts
        if any(part in SKIP_ORPHAN_PARTS for part in parts):
            continue
        relative = candidate.relative_to(root).as_posix()
        if relative in wanted or not managed(relative):
            continue
        if any(fnmatch.fnmatchcase(relative, glob) for glob in GENERATOR_FOLDERS):
            continue
        try:
            head = "\n".join(candidate.read_text(encoding="utf-8").splitlines()[:10])
        except UnicodeDecodeError:
            continue
        if SELF_NOTICE in head:
            orphans.append(candidate)
    return orphans


def _sync_seed(
    target: Path, path: str, seed: str | bytes, *, check: bool
) -> str | None:
    """Write a project-owned file only when it is missing."""
    if target.exists():
        return None
    if check:
        return f"{path} is missing (the render has one)"
    _write(target, seed)
    return f"wrote {path}"


def _sync_bytes(target: Path, path: str, data: bytes, *, check: bool) -> str | None:
    """Keep a binary file equal to the render's."""
    if target.is_file() and target.read_bytes() == data:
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
    if target.is_symlink() or target.exists():
        target.unlink()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.symlink_to(link)
    return f"linked {path}"


def _sync_text(
    target: Path, path: str, text: str, executable: bool, *, check: bool
) -> str | None:
    """Keep a text file equal to the render's, outside the regions gen writes."""
    current = target.read_text(encoding="utf-8") if target.is_file() else None
    mode_ok = current is None or _executable(target) == executable
    # Regions are `mise run gen`'s to write, and it checks them itself.
    if current is not None and _blank(current) == _blank(text) and mode_ok:
        return None
    if check:
        return f"{path} differs from the render"
    _write(target, _splice(text, current or ""))
    if executable:
        target.chmod(target.stat().st_mode | 0o111)
    return f"wrote {path}"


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
    if isinstance(text, bytes):
        target.write_bytes(text)
    else:
        target.write_text(text, encoding="utf-8", newline="\n")


def _overlay(path: str, text: str) -> str:
    text = text.replace(
        "contributors to the template project",
        "contributors to the markurtz/template project",
    )
    text = MANAGED_LINE.sub(
        lambda match: (
            f"{match.group('prefix') + ' ' if match.group('prefix') else ''}"
            "Managed by markurtz/template (its own render):"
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
    """Load the render's ``template:strip`` script, which knows the demo markers."""
    script = render / ".config/mise/tasks/template/strip"
    if not script.is_file():
        return None
    loader = importlib.machinery.SourceFileLoader("_template_strip", str(script))
    spec = importlib.util.spec_from_loader("_template_strip", loader)
    if spec is None:
        return None
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def _extend(text: str, key: str, items: tuple[str, ...], path: str) -> str:
    match = re.search(
        rf"^({re.escape(key)}\s*=\s*\[)(.*?)(\])", text, re.MULTILINE | re.DOTALL
    )
    if match is None:
        raise ValueError(f"{path} has no {key} array to extend")
    body = match.group(2)
    if "\n" in body:
        indent = re.search(r"\n([ \t]+)\S", body)
        pad = indent.group(1) if indent else "  "
        added = "".join(f'{pad}"{item}",\n' for item in items)
        body = body.rstrip(" \t") + added
    else:
        body = ", ".join(
            [*([body.strip()] if body.strip() else []), *(f'"{i}"' for i in items)]
        )
    return text[: match.start(2)] + body + text[match.end(2) :]
