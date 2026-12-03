# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
Docs macros for the schema and structure reference pages.

``generator_macros.py`` registers these. Each one reads the committed schemas
in ``docs/schema/`` or the sources they are built from (``copier.yml``,
``extensions/``, ``blocks/*/block.toml`` and ``template/``), so the pages match
the release they belong to:

- ``schema_index()``: the schema files, what each describes and how to use it.
- ``answers_reference()``: every question with its type, choices, default,
  condition, validation and the files that read it.
- ``composition_reference()``: sizes, primaries, block folders, requirements
  and every cross-field rule of the answers schema.
- ``block_manifest_reference()``: the fields of ``block.toml``.
- ``structure_reference()``: the rendered tree of each example, every template
  file with the condition that turns it on, the derived files and the folders.

Nothing here writes files.
"""

from __future__ import annotations

import html
import json
import sys
from collections import defaultdict
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Annotated, Any

import yaml

__all__ = [
    "ROOT_DIR",
    "SCHEMA_FILES",
    "answers_reference",
    "block_manifest_reference",
    "composition_reference",
    "schema_index",
    "structure_reference",
]

READ_BY_LIMIT: Annotated[int, "Files named in a question's Read by line."] = 12
SHORT_DEFAULT: Annotated[int, "Longest default shown in the summary table."] = 30
ROOT_DIR: Annotated[Path, "The generator repository root."] = (
    Path(__file__).resolve().parents[2]
)
SCHEMA_FILES: Annotated[
    tuple[tuple[str, str, str], ...],
    "Each published schema: file, what it describes, and who writes it.",
] = (
    (
        "copier-answers.schema.json",
        (
            "A rendered repo's `.copier-answers.yml`: exactly the questions that were "
            "asked, and every rule between answers"
        ),
        "`mise run schema`, from `copier.yml` and `extensions/`",
    ),
    (
        "copier-data.schema.json",
        (
            "Answers you pass in with `copier copy --data-file` (any subset, each "
            "checked on its own)"
        ),
        "`mise run schema`, from `copier.yml` and `extensions/`",
    ),
    (
        "block.schema.json",
        "A block's `blocks/<name>/block.toml` manifest",
        "Hand-written; the tests check every block against it",
    ),
    (
        "structure.json",
        (
            "The structure manifest: every template file with its condition, the "
            "derived files and the folder purposes (its schema is "
            "`structure.schema.json`)"
        ),
        "`mise run schema`, from `template/`",
    ),
)
_EXAMPLES: Annotated[
    tuple[str, ...],
    "Examples whose rendered tree the structure page shows, smallest first.",
] = ("minimal", "general", "python", "polyglot")


def schema_index() -> str:
    """
    Render the table of published schemas.

    :returns: Markdown table with each file's link, subject and source.
    """
    rows = ["| File | Describes | Written by |", "| :-- | :-- | :-- |"]
    rows += [
        f"| [`{name}`](../schema/{name}) | {subject} | {source} |"
        for name, subject, source in SCHEMA_FILES
    ]
    return "\n".join(rows)


def answers_reference() -> str:  # noqa: C901, PLR0912
    """
    Render every question, grouped as in ``copier.yml``.

    :returns: Markdown: a summary table, then one section per question.
    """
    tools = _tools()
    schema = _load("copier-answers.schema.json")
    usage = tools.structure.answer_usage()
    groups: dict[str, list[tuple[str, Mapping[str, Any]]]] = defaultdict(list)
    for name, prop in schema["properties"].items():
        if not name.startswith("_"):
            groups[prop["x-copier"]["group"]].append((name, prop))
    required = set(schema["required"])
    out = [
        "| Question | Group | Type | Default | Asked |",
        "| :-- | :-- | :-- | :-- | :-- |",
    ]
    for group, items in groups.items():
        for name, prop in items:
            asked = "when its condition holds" if name not in required else "always"
            out.append(
                f"| [`{name}`](#{name.replace('_', '-')}) | {group} | {_type(prop)} | "
                f"{_default(prop, short=True)} | {asked} |"
            )
    for group, items in groups.items():
        out += ["", f"## {group}"]
        for name, prop in items:
            copier = prop["x-copier"]
            out += ["", f"### `{name}`", "", prop.get("description", "") + "."]
            facts = ["", f"- **Type:** {_type(prop)}"]
            choices = _choices(prop)
            if choices:
                facts.append(f"- **Choices:** {choices}")
            facts.append(f"- **Default:** {_default(prop)}")
            when = copier.get("when")
            facts.append(
                "- **Asked:** always, and recorded in every answers file"
                if when is None
                else f"- **Asked when:** {_code(when)}; recorded only then"
            )
            rules = _constraints(prop)
            if rules:
                facts.append(f"- **Schema:** {rules}")
            if copier.get("validator"):
                facts.append(f"- **copier validator:** {_code(copier['validator'])}")
            for value, validator in copier.get("choice_validators", {}).items():
                facts.append(f"- **`{value}` is refused when:** {_code(validator)}")
            paths = usage.get(name, [])
            if paths:
                listed = ", ".join(f"`{path}`" for path in paths[:READ_BY_LIMIT])
                more = (
                    f" and {len(paths) - READ_BY_LIMIT} more"
                    if len(paths) > READ_BY_LIMIT
                    else ""
                )
                facts.append(f"- **Read by:** {len(paths)} files: {listed}{more}")
            else:
                facts.append(
                    "- **Read by:** no template file yet (reserved for later choices)"
                )
            out += facts
    out += [
        "",
        "## Recorded by copier",
        "",
        "| Key | Meaning |",
        "| :-- | :-- |",
    ]
    for key in ("_commit", "_src_path"):
        out.append(f"| `{key}` | {schema['properties'][key]['description']} |")
    return "\n".join(out)


def composition_reference() -> str:
    """
    Render how sizes, primaries and blocks combine.

    :returns: Markdown with the size table, the primary table, the block
        table, the derived names and every cross-field rule.
    """
    blocks = _tools().blocks
    meta = blocks.load_blocks()
    out = [
        "## Sizes",
        "",
        "| Size | Blocks offered | On by default | Must include |",
        "| :-- | :-- | :-- | :-- |",
    ]
    for size in blocks.IMPLEMENTED_SIZES:
        out.append(
            f"| `{size}` | {_list(blocks.size_choices(size, 'python'))} | "
            f"{_list(blocks.size_defaults(size, 'python'))} | "
            f"{_list(blocks.SIZE_REQUIRED.get(size, ())) or 'nothing'} |"
        )
    out += [
        "",
        "`core` is always on and never listed. A polyglot repo's offer depends on its primary:",
        "",
        "## Polyglot primaries",
        "",
        "| Primary | At the root | Blocks offered | Must include |",
        "| :-- | :-- | :-- | :-- |",
    ]
    for primary in blocks.IMPLEMENTED_PRIMARIES:
        root = {
            "python": "the Python package (`pyproject.toml`, `src/`, `tests/`)",
            "rust": "the core crate (`Cargo.toml`, `src/`, `tests/`)",
            "web": "the web app (`package.json`, `src/`, `tests/`, `e2e/`)",
        }.get(primary, f"the {primary} block")
        out.append(
            f"| `{primary}` | {root} | {_list(blocks.size_choices('polyglot', primary))} | "
            f"`{primary}` |"
        )
    out += [
        "",
        "## Blocks",
        "",
        "Folders are for a Python-first repo; the primary block moves to `.`.",
        "",
        "| Block | Kind | Folder | Requires | Uses (when on) | Offered by |",
        "| :-- | :-- | :-- | :-- | :-- | :-- |",
    ]
    for name, info in sorted(meta.items()):
        offered = [
            s
            for s in blocks.IMPLEMENTED_SIZES
            if name in blocks.SIZE_CHOICES.get(s, ())
        ]
        offered_text = (
            "always on"
            if name in blocks.ALWAYS_ON
            else "turned on by the blocks that require it"
            if info["internal"]
            else _list(offered)
        )
        out.append(
            f"| [`{name}`](blocks.md#{name}) | `{info['kind']}` | "
            f"`{blocks.block_folder(name, 'python')}` | {_list(info['requires']) or '-'} | "
            f"{_list(info['uses']) or '-'} | {offered_text} |"
        )
    out += [
        "",
        "## Names derived from the answers",
        "",
        "The render context adds these to the answers (`extensions/blocks.py`, `BlocksContext`):",
        "",
        "| Name | Python or web primary | Rust primary |",
        "| :-- | :-- | :-- |",
        "| `enabled_blocks` | the `blocks` answer plus `core` and internal requirements, dependencies first | same |",
        "| `block_folders` | each enabled block's folder | same, with `rust` at `.` |",
        "| `core_crate` | `<slug>-core` | `<slug>` |",
        "| `core_lib` | `<package_name>_core` | `<package_name>` |",
        "| `cli_crate` | `<slug>` | `<slug>-cli` |",
        "| `example_surfaces` | the demo examples and the surfaces (python, rust, ts, web, cli, notebook) each renders | same |",
        "",
        "## Every rule between answers",
        "",
        (
            "The answers schema checks each of these; copier checks the same ones when it "
            "renders (`block_errors`, the `when` conditions and the validators)."
        ),
        "",
    ]
    schema = _load("copier-answers.schema.json")
    out += [f"1. {_code(rule.get('$comment', ''))}" for rule in schema.get("allOf", [])]
    return "\n".join(out)


def block_manifest_reference() -> str:
    """
    Render the fields of ``block.toml`` from its schema.

    :returns: Markdown tables for the manifest and its secret entries.
    """
    schema = _load("block.schema.json")
    required = set(schema["required"])
    out = ["| Field | Type | Required | Meaning |", "| :-- | :-- | :-- | :-- |"]
    for name, prop in schema["properties"].items():
        out.append(
            f"| `{name}` | {_type(prop, schema)} | {'yes' if name in required else 'no'} | "
            f"{_cell(prop.get('description', ''))} |"
        )
    secret = schema["$defs"]["secret"]
    out += [
        "",
        "### `[[secrets]]` entries",
        "",
        "| Field | Type | Meaning |",
        "| :-- | :-- | :-- |",
    ]
    for name, prop in secret["properties"].items():
        out.append(
            f"| `{name}` | {_type(prop, schema)} | {_cell(prop.get('description', ''))} |"
        )
    return "\n".join(out)


def structure_reference() -> str:
    """
    Render the structure of a rendered repo.

    :returns: Markdown: a tab per example with its tree, then every folder,
        every template file by top folder, and the derived files.
    """
    tools = _tools()
    manifest = json.loads(
        (ROOT_DIR / "docs" / "schema" / "structure.json").read_text(encoding="utf-8")
    )
    out = ["## Rendered trees", ""]
    out.append(
        "Each tab is one example's render (template files only; the derived "
        "files below are added by `mise run gen`)."
    )
    for example in _EXAMPLES:
        answers = yaml.safe_load(
            (ROOT_DIR / "examples" / example / "answers.yml").read_text(
                encoding="utf-8"
            )
        )
        files = tools.structure.rendered_files(answers)
        out += [
            "",
            f'=== "{example}"',
            "",
            f"    {len(files)} files.",
            "",
            "    ```text",
        ]
        out += [f"    {line}" for line in _tree(files)]
        out += ["    ```"]
    out += ["", "## Folders", "", "| Folder | Purpose |", "| :-- | :-- |"]
    out += [
        f"| `{folder['path']}/` | {_cell(folder['purpose'])} |"
        for folder in manifest["folders"]
    ]
    out += ["", "## Template files", ""]
    out.append(
        "A file with no condition is in every render. `<block>` is that block's "
        "folder; `<name>` is an answer."
    )
    by_top: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for entry in manifest["files"]:
        top = entry["path"].split("/", 1)[0] if "/" in entry["path"] else "(root)"
        by_top[top].append(entry)
    for top in sorted(by_top, key=lambda key: (key != "(root)", key)):
        out += [
            "",
            f"### `{top}`" if top != "(root)" else "### Root files",
            "",
            "| File | Rendered when | Purpose |",
            "| :-- | :-- | :-- |",
        ]
        for entry in by_top[top]:
            when = (
                " and ".join(
                    _describe(tools.structure.describe_condition, test)
                    for test in entry["conditions"]
                )
                or "always"
            )
            out.append(f"| `{entry['path']}` | {when} | {_cell(entry['purpose'])} |")
    out += [
        "",
        "## Derived files",
        "",
        (
            "Written after the render by the task named, and rewritten by every "
            "`mise run gen` (`mise run gen --check` fails when one is stale)."
        ),
        "",
        "| File | Written by | From | Exists when | Purpose |",
        "| :-- | :-- | :-- | :-- | :-- |",
    ]
    out += [
        f"| `{item['path']}` | `{item['task']}` | {_cell(item['source'])} | "
        f"{_cell(item['when'])} | {_cell(item['purpose'])} |"
        for item in manifest["derived"]
    ]
    return "\n".join(out)


def _tools() -> Any:
    """Import the generator's modules; the repo root holds ``extensions``."""
    if str(ROOT_DIR) not in sys.path:
        sys.path.insert(0, str(ROOT_DIR))
    from types import SimpleNamespace  # noqa: PLC0415

    from extensions import blocks  # noqa: PLC0415
    from hello_agentic import schema, structure  # noqa: PLC0415

    return SimpleNamespace(blocks=blocks, schema=schema, structure=structure)


def _load(name: str) -> dict[str, Any]:
    return json.loads((ROOT_DIR / "docs" / "schema" / name).read_text(encoding="utf-8"))


def _type(prop: Mapping[str, Any], root: Mapping[str, Any] | None = None) -> str:
    """
    Name a property's JSON type for a table cell.

    :param prop: The property schema.
    :param root: The schema holding ``$defs``, to name a ``$ref``.
    :returns: Such as ``string``, ``array of string`` or ``maintainers``.
    """
    if "$ref" in prop:
        name = prop["$ref"].rsplit("/", 1)[-1]
        if root and name in root.get("$defs", {}):
            return _type(root["$defs"][name], root)
        return name
    kind = prop.get("type")
    if kind == "array":
        return "list of " + _type(prop.get("items", {}), root)
    if kind:
        return kind
    if "enum" in prop:
        return "one of " + ", ".join(f"`{value}`" for value in prop["enum"])
    return "any YAML value"


def _choices(prop: Mapping[str, Any]) -> str:
    item = prop.get("items", prop)
    if "oneOf" in item:
        return ", ".join(
            f"`{entry['const']}` ({entry['title']})" for entry in item["oneOf"]
        )
    if "enum" in item:
        return ", ".join(f"`{value}`" for value in item["enum"])
    return ""


def _default(prop: Mapping[str, Any], *, short: bool = False) -> str:
    if "default" in prop:
        value = prop["default"]
        text = json.dumps(value) if not isinstance(value, str) else value
        if short and len(text) > SHORT_DEFAULT:
            return "(see below)"
        return f"`{text}`" if text else "(empty)"
    computed = prop["x-copier"].get("default", "")
    return "computed" if short else f"computed: {_code(computed)}"


def _constraints(prop: Mapping[str, Any]) -> str:
    keep = {
        key: value
        for key, value in prop.items()
        if key
        not in {
            "title",
            "description",
            "default",
            "x-copier",
            "type",
            "examples",
            "oneOf",
            "enum",
        }
        and not (key == "items" and set(value) <= {"type", "oneOf", "enum"})
    }
    return f"`{json.dumps(keep, ensure_ascii=False)}`" if keep else ""


def _describe(describe: Any, test: str) -> str:
    """Word a condition, falling back to HTML code where a pipe would split a cell."""
    text = describe(test)
    return _code(test) if "|" in text else text


def _list(names: Iterable[str]) -> str:
    return ", ".join(f"`{name}`" for name in names)


def _code(text: Any) -> str:
    """
    Format text as inline code that is safe anywhere, table cells included.

    Markdown tables split cells on ``|`` even inside backticks, and an escaped
    An escaped pipe shows its backslash in code, so the code is written as HTML.

    :param text: Any value.
    :returns: A ``<code>`` element with whitespace collapsed.
    """
    value = html.escape(" ".join(str(text).split())).replace("|", "&#124;")
    return f"<code>{value}</code>"


def _cell(text: str) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


def _tree(files: list[str]) -> list[str]:
    """
    Draw paths as an indented tree, folders first.

    :param files: Rendered file paths.
    :returns: One line per folder and file.
    """
    root: dict[str, Any] = {}
    for path in files:
        node = root
        for part in path.split("/"):
            node = node.setdefault(part, {})
    lines: list[str] = []

    def walk(node: Mapping[str, Any], depth: int) -> None:
        folders = sorted(name for name, child in node.items() if child)
        leaves = sorted(name for name, child in node.items() if not child)
        for name in folders:
            lines.append("  " * depth + name + "/")
            walk(node[name], depth + 1)
        lines.extend("  " * depth + name for name in leaves)

    walk(root, 0)
    return lines
