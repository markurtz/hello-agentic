# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""
Self-hosting: the generator takes its own tool configs from its templates.

The generator is a Python repo too, so the configs every render gets (editor
settings, git attributes, spell check, Markdown, TOML, link check and workflow
audit) come from rendering the template with the answers in
``.config/self.yml``. Each file is copied as rendered, with a short overlay for
the generator's own folders (``template/``, ``blocks/``, snapshots and renders,
which hold Jinja and rendered output, not this repo's code). The tool pins in
``.config/mise/conf.d/generator.toml`` must match the rendered pins for every
tool both use.

The README's managed regions follow the same standard as a render's: the
render's ``_readme.py`` rebuilds them from ``.config/readme.toml``.

``mise run self`` rewrites the files; ``mise run self --check`` and the
integration tier fail when they drift.

Example:
    .. code-block:: python

        from template_tools.selfhost import self_host

        for line in self_host(check=True):
            print(line)
"""

from __future__ import annotations

import re
import tempfile
import tomllib
import warnings
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Any

import yaml
from copier import run_copy

from template_tools.render import ROOT_DIR, readme_module, readme_text

__all__ = [
    "GENERATOR_FOLDERS",
    "SELF_ANSWERS",
    "SELF_HOSTED",
    "Overlay",
    "pin_drift",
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
] = ("template/**", "blocks/**", "tests/snapshots/**", ".renders/**")
MANAGED_LINE: Annotated[
    re.Pattern[str],
    "The managed-file notice a render carries, replaced in self-hosted copies.",
] = re.compile(r"^(#|//) Managed by markurtz/template .*$", re.MULTILINE)


@dataclass(frozen=True)
class Overlay:
    """
    The generator's changes to one rendered file.

    :param extend: Array keys (``key = [...]``) and the items to add to each.
    :param append: Text added at the end of the file.
    """

    extend: dict[str, tuple[str, ...]] = field(default_factory=dict)
    append: str = ""


SELF_HOSTED: Annotated[
    dict[str, Overlay],
    "Files the generator copies from its own render, with its overlay for each.",
] = {
    ".editorconfig": Overlay(),
    ".gitattributes": Overlay(
        append=(
            "\n# Generator only: rendered snapshots collapse in reviews, and the\n"
            "# templates read as Jinja.\n"
            "tests/snapshots/** linguist-generated=true\n"
            "*.jinja linguist-language=Jinja\n"
        )
    ),
    ".config/typos.toml": Overlay(
        extend={"extend-exclude": ("tests/snapshots/**", ".renders/**")}
    ),
    ".config/rumdl.toml": Overlay(
        extend={"exclude": GENERATOR_FOLDERS},
        append=(
            "# Generator only: the home page opens with the hero block, whose first\n"
            "# element is the H1.\n"
            '"docs/index.md" = ["MD041"]\n'
        ),
    ),
    ".config/taplo.toml": Overlay(extend={"exclude": GENERATOR_FOLDERS}),
    ".config/lychee.toml": Overlay(),
    ".config/zizmor.yml": Overlay(),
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


def self_files(render: Path) -> dict[str, str]:
    """
    Build the self-hosted files from a render.

    :param render: A render from ``render_self``.
    :returns: Each self-hosted path and the text the generator should hold.
    :raises ValueError: If an overlay names an array the rendered file lacks.
    """
    files: dict[str, str] = {}
    for path, overlay in SELF_HOSTED.items():
        text = (render / path).read_text(encoding="utf-8")
        text = text.replace(
            "contributors to the template project",
            "contributors to the markurtz/template project",
        )
        text = MANAGED_LINE.sub(
            lambda match: (
                f"{match.group(1)} Rendered from markurtz/template's own blocks by"
                " `mise run self`: change the template, then rerun."
            ),
            text,
        )
        for key, items in overlay.extend.items():
            text = _extend(text, key, items, path)
        if overlay.append:
            text = text.rstrip("\n") + "\n" + overlay.append
        files[path] = text
    return files


def pin_drift(render: Path, root: Path = ROOT_DIR) -> list[str]:
    """
    Compare the generator's tool pins with the render's.

    :param render: A render from ``render_self``.
    :param root: The generator root.
    :returns: One line per tool pinned at a different version.
    """
    rendered: dict[str, Any] = {}
    for path in sorted((render / ".config/mise/conf.d").glob("*.toml")):
        rendered.update(
            tomllib.loads(path.read_text(encoding="utf-8")).get("tools", {})
        )
    ours = tomllib.loads(
        (root / ".config/mise/conf.d/generator.toml").read_text(encoding="utf-8")
    ).get("tools", {})
    return [
        f"generator.toml pins {tool} = {_version(ours[tool])!r}, renders get"
        f" {_version(rendered[tool])!r}"
        for tool in sorted(ours.keys() & rendered.keys())
        if _version(ours[tool]) != _version(rendered[tool])
    ]


def self_host(*, check: bool = False, root: Path = ROOT_DIR) -> list[str]:
    """
    Write the self-hosted files, or report the ones that drifted.

    :param check: Report drift instead of writing.
    :param root: The generator root to write into.
    :returns: One line per written or drifted file and per drifted pin.
    """
    with tempfile.TemporaryDirectory(prefix="template-self-") as scratch:
        render = render_self(Path(scratch) / "render")
        wanted = self_files(render)
        lines = pin_drift(render, root)
        # The README follows the standard renders get: the render's own module
        # rebuilds its managed regions from .config/readme.toml.
        module = readme_module(render)
        if module is not None and (root / "README.md").is_file():
            wanted["README.md"] = readme_text(module, root)
    for path, text in wanted.items():
        target = root / path
        current = target.read_text(encoding="utf-8") if target.is_file() else None
        if current == text:
            continue
        if check:
            lines.append(f"{path} differs from the render")
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8", newline="\n")
            lines.append(f"wrote {path}")
    return lines


def _version(spec: Any) -> str:
    return str(spec.get("version") if isinstance(spec, dict) else spec)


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
