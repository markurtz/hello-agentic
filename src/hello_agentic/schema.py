# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
JSON Schemas for the generator's answers, built from ``copier.yml``.

``copier.yml`` stays the single source of every question. This module reads it,
together with the block rules in ``extensions/blocks.py`` and the validators in
``extensions/names.py``, and writes two JSON Schema (draft 2020-12) documents
into ``docs/schema/``, where the docs site publishes them:

- ``copier-answers.schema.json`` describes a recorded ``.copier-answers.yml``:
  every question that was asked is present, every question that was not asked
  is absent, and the cross-field rules hold (block composition, registry needs,
  the CI agent engine).
- ``copier-data.schema.json`` describes an input answers file for
  ``copier copy --data-file``: any subset of the questions, each checked on its
  own. The cross-field rules are copier's job at render time.

Each question's ``when`` condition and inline Jinja ``if`` validators are
translated from their Jinja syntax tree, so a new question or condition needs
no change here unless it uses syntax the translator does not know, in which
case :func:`answers_schema` raises :class:`SchemaError` naming it. Validators
that call an extension function map through :data:`FUNCTION_RULES`. The tests
check the schema against copier's own validators on every block combination.

Example:
    .. code-block:: python

        from hello_agentic.schema import validate_answers

        problems = validate_answers({"project_name": "demo"}, kind="data")
        assert problems == []
"""

from __future__ import annotations

import json
import keyword
import re
from collections.abc import Callable, Iterator, Mapping
from functools import cache
from pathlib import Path
from typing import Annotated, Any, Literal

import yaml
from jinja2 import Environment, meta, nodes
from jsonschema import Draft202012Validator

from extensions import blocks as blocks_ext
from extensions import names as names_ext
from extensions.blocks import BlocksExtension
from extensions.fmt import FmtExtension, json_doc
from extensions.names import NamesExtension
from extensions.versions import VersionsExtension
from hello_agentic.render import ROOT_DIR

__all__ = [
    "BLOCK_SCHEMA_FILE",
    "COPIER_FILE",
    "COPIER_TYPES",
    "DIALECT",
    "FUNCTION_RULES",
    "SCHEMA_DIR",
    "SCHEMA_FILES",
    "SCHEMA_URL",
    "STATIC_GLOBALS",
    "VALIDATOR_RULES",
    "SchemaError",
    "SchemaKind",
    "answers_schema",
    "block_schema",
    "cast_to_bool",
    "load_questions",
    "resolve_answers",
    "schema_texts",
    "validate_answers",
    "validate_block",
    "write_schemas",
]

SchemaKind = Literal["answers", "data"]

COPIER_FILE: Annotated[Path, "The generator's question file."] = ROOT_DIR / "copier.yml"
SCHEMA_DIR: Annotated[
    Path,
    "Folder holding the published schemas; the docs site serves it at /schema/.",
] = ROOT_DIR / "docs" / "schema"
SCHEMA_URL: Annotated[
    str,
    "Base URL the docs site publishes the schemas under; each schema's $id.",
] = "https://markurtz.github.io/hello-agentic/schema/"
DIALECT: Annotated[str, "The JSON Schema dialect every schema declares."] = (
    "https://json-schema.org/draft/2020-12/schema"
)
SCHEMA_FILES: Annotated[
    dict[SchemaKind, str],
    "File name of each generated answers schema in SCHEMA_DIR.",
] = {"answers": "copier-answers.schema.json", "data": "copier-data.schema.json"}
BLOCK_SCHEMA_FILE: Annotated[
    Path,
    "The hand-written schema of blocks/<name>/block.toml (a contract, not derived).",
] = SCHEMA_DIR / "block.schema.json"
COPIER_TYPES: Annotated[
    dict[str, str | None],
    "JSON type per copier question type; None means any YAML value.",
] = {
    "str": "string",
    "int": "integer",
    "float": "number",
    "bool": "boolean",
    "yaml": None,
    "json": None,
}
STATIC_GLOBALS: Annotated[
    frozenset[str],
    "Template globals whose value is fixed for a release, so a default or "
    "choice list built only from them is written into the schema as a value.",
] = frozenset(
    {
        "PYTHON_VERSIONS",
        "PYTHON_PRERELEASES",
        "NODE_LTS",
        "NODE_RELEASES",
        "RUST_MSRV",
        "RUST_STABLE",
        "CI_AGENT_PROVIDERS",
        "CI_AGENT_CHANNELS",
        "DEFAULT_AGENT_INTAKE",
    }
)
TEXT_PATTERN: Annotated[
    str,
    "One line with none of names.TEXT_FORBIDDEN in it (ECMA-262 syntax).",
] = r"^(?:(?!-->|\{\{|\{%)[^\r\n])*$"
FALSY: Annotated[
    list[Any],
    "JSON values Jinja treats as false.",
] = [None, False, 0, "", [], {}]
FALSE_WORDS: Annotated[
    frozenset[str],
    "Rendered texts copier's cast_to_bool reads as false, besides blank and 0.",
] = frozenset({"n", "no", "f", "false", "off", "~", "null", "none"})
PRIVATE_KEYS: Annotated[
    dict[str, dict[str, Any]],
    "Keys copier itself records in every answers file.",
] = {
    "_commit": {
        "type": "string",
        "title": "Template commit",
        "description": "The template version (tag, or tag plus distance and sha) "
        "the repo was last rendered or updated from. `copier update` starts here.",
        "examples": ["v0.6.0", "v0.6.0-3-g1a2b3c4"],
    },
    "_src_path": {
        "type": "string",
        "title": "Template source",
        "description": "Where copier fetches the template from: a git URL such as "
        "gh:markurtz/hello-agentic, or a local path.",
        "examples": ["gh:markurtz/hello-agentic"],
    },
}


class SchemaError(ValueError):
    """``copier.yml`` uses Jinja the schema translator cannot express."""


def _pattern(compiled: re.Pattern[str], *, full: bool = False) -> str:
    """
    Turn a Python pattern from extensions/names.py into an anchored ECMA pattern.

    :param compiled: The compiled Python pattern.
    :param full: True when the extension uses ``fullmatch`` (unanchored source).
    :returns: The pattern text, anchored at both ends.
    """
    text = compiled.pattern
    return f"^(?:{text})$" if full else text


VALIDATOR_RULES: Annotated[
    dict[str, dict[str, Any]],
    "Value schemas for validators too procedural to translate (a {% set %} or "
    "string methods); a test checks each against copier's own validator.",
] = {
    "bestpractices_id": {"type": "string", "pattern": "^[0-9]*$"},
    "preferred_citation": {
        "anyOf": [
            {"enum": [None, False, 0, ""]},
            {"type": "array", "maxItems": 0},
            {"type": "object", "maxProperties": 0},
            {
                "type": "object",
                "required": ["type", "title", "authors"],
                "properties": {
                    "type": {"minLength": 1},
                    "title": {"minLength": 1},
                    "authors": {"type": "array", "minItems": 1},
                },
            },
        ]
    },
}
FUNCTION_RULES: Annotated[
    dict[str, Callable[..., dict[str, Any]]],
    "Value schema per validator function from the extensions, called with the "
    "validator's keyword arguments. Functions with no value rule (the block "
    "and size checks) map to an empty schema: their rules live in the "
    "composition part of the answers schema.",
] = {
    "text_error": lambda required=False: {
        "type": "string",
        "pattern": TEXT_PATTERN,
        **({"minLength": 1, "allOf": [{"pattern": r"\S"}]} if required else {}),
    },
    "slug_error": lambda primary="": {
        "type": "string",
        "pattern": names_ext.SLUG_PATTERN.pattern,
        **(
            {"not": {"enum": sorted(names_ext.RUST_KEYWORDS)}}
            if primary == "rust"
            else {}
        ),
    },
    "repo_name_error": lambda: {
        "type": "string",
        "pattern": names_ext.REPO_NAME_PATTERN.pattern,
        "not": {"enum": [".", ".."]},
    },
    "owner_error": lambda: {
        "type": "string",
        "pattern": _pattern(names_ext.LOGIN_PATTERN, full=True),
    },
    "handle_error": lambda: {
        "type": "string",
        "pattern": _pattern(names_ext.HANDLE_PATTERN, full=True),
    },
    "email_error": lambda: {
        "type": "string",
        "anyOf": [{"maxLength": 0}, {"pattern": names_ext.EMAIL_PATTERN.pattern}],
    },
    "npm_scope_error": lambda: {
        "type": "string",
        "pattern": names_ext.NPM_SCOPE_PATTERN.pattern,
    },
    "package_error": lambda: {
        "type": "string",
        "pattern": names_ext.PACKAGE_PATTERN.pattern,
        "not": {"enum": sorted({*keyword.kwlist, *keyword.softkwlist})},
    },
    "maintainers_error": lambda: {"$ref": "#/$defs/maintainers"},
    "size_error": dict,
    "primary_error": dict,
    "block_errors": dict,
}


def load_questions(path: Path = COPIER_FILE) -> dict[str, dict[str, Any]]:
    """
    Read every question from ``copier.yml``, with the group it sits under.

    Groups come from the file's ``# ---...--- <Group>`` banner comments.

    :param path: The copier file.
    :returns: Question name to its settings, in file order, each with a
        ``group`` key added.
    """
    text = path.read_text(encoding="utf-8")
    config = yaml.safe_load(text)
    groups: dict[str, str] = {}
    group = "General"
    for line in text.splitlines():
        banner = re.match(r"^# -{8,}\s+(.+?)\s*$", line)
        if banner:
            group = re.sub(r"\s*\(.*\)$", "", banner.group(1))
            continue
        key = re.match(r"^([a-z][a-z0-9_]*):", line)
        if key:
            groups[key.group(1)] = group
    return {
        name: {**spec, "group": groups.get(name, "General")}
        for name, spec in config.items()
        if not name.startswith("_") and isinstance(spec, dict)
    }


def answers_schema(kind: SchemaKind = "answers") -> dict[str, Any]:
    """
    Build the JSON Schema for a recorded answers file or an input data file.

    :param kind: ``answers`` for ``.copier-answers.yml`` (strict: presence
        follows each question's ``when`` and the cross-field rules apply), or
        ``data`` for a ``--data-file`` (any subset, each answer on its own).
    :returns: The schema document.
    :raises SchemaError: If a condition, choice list or validator uses Jinja
        the translator cannot express.
    """
    questions = load_questions()
    builder = _Builder(questions)
    properties: dict[str, Any] = {}
    if kind == "answers":
        properties.update(PRIVATE_KEYS)
    for name, spec in questions.items():
        properties[name] = builder.property(name, spec)
    schema: dict[str, Any] = {
        "$schema": DIALECT,
        "$id": SCHEMA_URL + SCHEMA_FILES[kind],
        "$comment": (
            "Generated from copier.yml by `mise run schema`; do not edit. "
            "Apache-2.0, as REUSE.toml records for every JSON file."
        ),
        "title": (
            "markurtz/hello-agentic answers file (.copier-answers.yml)"
            if kind == "answers"
            else "markurtz/hello-agentic input answers (copier --data-file)"
        ),
        "description": (
            "The answers copier recorded for a repo rendered from "
            "markurtz/hello-agentic. A question is present exactly when it was asked "
            "(its `when` held), and the cross-field rules of the template hold."
            if kind == "answers"
            else "Answers to pass to `copier copy --data-file`. Every key is optional "
            "except project_name; each value is checked on its own, and copier checks "
            "the rules between answers when it renders."
        ),
        "type": "object",
        "properties": properties,
        "additionalProperties": False,
        "required": builder.required(kind),
        "$defs": builder.defs(),
    }
    if kind == "answers":
        schema["allOf"] = builder.rules()
    return schema


def resolve_answers(
    data: Mapping[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """
    Resolve answers the way ``copier copy --defaults`` does, without rendering.

    Questions resolve in file order: a given answer wins, else the default is
    rendered with the given answers and the ones resolved so far. A question
    is asked (and recorded) when its ``when`` renders to text
    :func:`cast_to_bool` reads as true. Every
    question, asked or not, keeps its value in the render context.

    :param data: The given answers, as in a ``--data-file``.
    :returns: ``(context, recorded)``: every question's value, and the ones
        an answers file records.
    """
    env = _environment()
    questions = load_questions()
    # Given answers are in the context from the start, as copier's init answers.
    context: dict[str, Any] = {
        name: _cast(questions[name], value)
        for name, value in data.items()
        if name in questions
    }
    recorded: dict[str, Any] = {}
    for name, spec in questions.items():
        when = spec.get("when", True)
        if isinstance(when, str):
            asked = cast_to_bool(env.from_string(when).render(context))
        else:
            asked = bool(when)
        if name in data:
            value = data[name]
        else:
            value = spec.get("default")
            if isinstance(value, str):
                value = env.from_string(value).render(context)
        value = _cast(spec, value)
        if spec.get("multiselect") and isinstance(value, list):
            value = _choice_order(spec, value, env, context)
        context[name] = value
        if asked:
            recorded[name] = value
    return context, recorded


def _choice_order(
    spec: Mapping[str, Any], value: list[Any], env: Environment, context: dict[str, Any]
) -> list[Any]:
    """
    Order a multiselect answer as copier records it: in the order of its choices.

    :param spec: The question's copier.yml settings.
    :param value: The selected values.
    :param env: The Jinja environment, for choices written in Jinja.
    :param context: The answers so far, for those choices.
    :returns: The values in choice order; values that are not choices go last.
    """
    choices = spec.get("choices")
    if isinstance(choices, str):
        choices = yaml.safe_load(env.from_string(choices).render(context))
    if isinstance(choices, dict):
        choices = list(choices.values())
    order = [
        item.get("value", item) if isinstance(item, dict) else item
        for item in choices or []
    ]
    return [item for item in order if item in value] + [
        item for item in value if item not in order
    ]


def cast_to_bool(value: Any) -> bool:
    """
    Read rendered text as a boolean, as copier does for ``when``.

    Numbers are false only when zero; the YAML words for false and null and
    empty text are false; any other text, including ``[]``, is true.

    :param value: Rendered text or a value.
    :returns: The boolean.
    """
    try:
        return bool(float(value))
    except (TypeError, ValueError):
        pass
    if isinstance(value, str):
        lower = value.strip().lower()
        return bool(lower) and lower not in FALSE_WORDS
    return bool(value)


def _cast(spec: Mapping[str, Any], value: Any) -> Any:
    """
    Parse and cast one answer to its question's type, as copier does.

    :param spec: The question's settings.
    :param value: The given answer or rendered default.
    :returns: The typed value.
    """
    kind = spec.get("type", "str")
    if spec.get("multiselect"):
        items = yaml.safe_load(value) if isinstance(value, str) else value
        return [_cast({"type": kind}, item) for item in items or []]
    if kind in {"yaml", "json"}:
        return yaml.safe_load(value) if isinstance(value, str) else value
    if kind == "bool":
        return value if isinstance(value, bool) else cast_to_bool(value)
    if kind == "int":
        return int(value)
    if kind == "float":
        return float(value)
    return "" if value is None else str(value)


def block_schema() -> dict[str, Any]:
    """
    Read the hand-written schema of ``blocks/<name>/block.toml``.

    :returns: The schema document.
    """
    return json.loads(BLOCK_SCHEMA_FILE.read_text(encoding="utf-8"))


def schema_texts() -> dict[Path, str]:
    """
    Render each generated schema as the text committed under ``docs/schema/``.

    :returns: File path to its JSON text, laid out as oxfmt writes it (so
        ``mise run format`` leaves it alone), with a final newline.
    """
    return {
        SCHEMA_DIR / file: json_doc(answers_schema(kind)) + "\n"
        for kind, file in SCHEMA_FILES.items()
    }


def write_schemas(*, check: bool = False) -> list[Path]:
    """
    Write the generated schemas, or report the ones that drifted.

    :param check: Only compare; write nothing.
    :returns: The files that differ (``check``) or were rewritten.
    """
    changed: list[Path] = []
    for path, text in schema_texts().items():
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current == text:
            continue
        changed.append(path)
        if not check:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    return changed


def validate_answers(
    answers: Mapping[str, Any] | Path, kind: SchemaKind = "answers"
) -> list[str]:
    """
    Check answers against the generated schema.

    :param answers: Parsed answers, or a YAML file holding them.
    :param kind: Which schema to check against (see :func:`answers_schema`).
    :returns: One message per problem, ``<path>: <message>``; empty when valid.
    """
    if isinstance(answers, Path):
        answers = yaml.safe_load(answers.read_text(encoding="utf-8")) or {}
    schema = _cached_schema(kind)
    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(answers), key=lambda e: e.json_path)
    return [_message(error, schema) for error in errors]


def validate_block(metadata: Mapping[str, Any]) -> list[str]:
    """
    Check one parsed block.toml against the block schema.

    :param metadata: The parsed TOML.
    :returns: One message per problem; empty when valid.
    """
    validator = Draft202012Validator(block_schema())
    return [
        f"{'/'.join(map(str, error.absolute_path)) or '(root)'}: {error.message}"
        for error in validator.iter_errors(metadata)
    ]


@cache
def _cached_schema(kind: SchemaKind) -> dict[str, Any]:
    """Build each schema once per process; copier.yml does not change mid-run."""
    return answers_schema(kind)


@cache
def _environment() -> Environment:
    """Build a Jinja environment with the template's extensions."""
    from jinja2_ansible_filters import AnsibleCoreFiltersExtension  # noqa: PLC0415

    return Environment(  # noqa: S701 - parses copier.yml, never renders HTML
        extensions=[
            AnsibleCoreFiltersExtension,
            BlocksExtension,
            NamesExtension,
            VersionsExtension,
            FmtExtension,
        ]
    )


def _is_jinja(value: Any) -> bool:
    return isinstance(value, str) and ("{{" in value or "{%" in value)


def _static(source: str) -> Any:
    """
    Render a Jinja default or choice list that reads only STATIC_GLOBALS.

    :param source: The Jinja text from copier.yml.
    :returns: The rendered value, parsed as YAML like copier does.
    :raises LookupError: If the text reads an answer or a non-static global.
    """
    env = _environment()
    names = meta.find_undeclared_variables(env.parse(source))
    if not names <= STATIC_GLOBALS:
        raise LookupError(sorted(names - STATIC_GLOBALS))
    return yaml.safe_load(env.from_string(source).render())


class _Builder:
    """Build property schemas, conditions and rules for one copier.yml."""

    def __init__(self, questions: dict[str, dict[str, Any]]) -> None:
        self.questions = questions

    # ------------------------------------------------------------ properties

    def property(self, name: str, spec: Mapping[str, Any]) -> dict[str, Any]:
        """
        Build one question's property schema with its copier annotations.

        :param name: Question name.
        :param spec: Its copier.yml settings.
        :returns: The property schema.
        """
        json_type = COPIER_TYPES[spec.get("type", "str")]
        multi = bool(spec.get("multiselect"))
        item: dict[str, Any] = {"type": json_type} if json_type else {}
        options = self.choices(name, spec)
        if options is not None:
            labelled = [entry for entry in options if entry.get("title")]
            if labelled:
                item["oneOf"] = [
                    {"const": entry["const"], "title": entry["title"]}
                    for entry in options
                ]
            else:
                item["enum"] = [entry["const"] for entry in options]
        value_rule = self.value_rule(name, spec)
        if multi:
            schema: dict[str, Any] = {
                "type": "array",
                "items": item,
                "uniqueItems": True,
            }
        else:
            schema = dict(item)
        schema = _merge(schema, value_rule)
        out: dict[str, Any] = {
            "title": name.replace("_", " ").capitalize(),
            "description": " ".join(str(spec.get("help", "")).split()),
            **schema,
        }
        default, computed = self.default(spec)
        if not computed:
            out["default"] = default
        if spec.get("placeholder"):
            out["examples"] = [spec["placeholder"]]
        copier: dict[str, Any] = {
            "group": spec["group"],
            "type": spec.get("type", "str"),
        }
        if multi:
            copier["multiselect"] = True
        if computed:
            copier["default"] = spec.get("default")
        if "when" in spec:
            copier["when"] = spec["when"]
        if spec.get("validator"):
            copier["validator"] = spec["validator"]
        disabled = {
            str(entry["const"]): entry["validator"]
            for entry in options or []
            if entry.get("validator")
        }
        if disabled:
            copier["choice_validators"] = disabled
        out["x-copier"] = copier
        return out

    def choices(
        self, name: str, spec: Mapping[str, Any]
    ) -> list[dict[str, Any]] | None:
        """
        Resolve a question's choices to ``{const, title, validator}`` entries.

        :param name: Question name.
        :param spec: Its copier.yml settings.
        :returns: The entries, or None for a question without choices.
        :raises SchemaError: If a Jinja choice list reads other answers and has
            no rule here.
        """
        raw = spec.get("choices")
        if raw is None:
            return None
        if _is_jinja(raw):
            if name == "blocks":
                offered = sorted(
                    {
                        item
                        for values in blocks_ext.SIZE_CHOICES.values()
                        for item in values
                    }
                )
                return [{"const": item} for item in [*blocks_ext.ALWAYS_ON, *offered]]
            try:
                raw = _static(raw)
            except LookupError as error:
                raise SchemaError(f"{name}: choices read answers {error}") from error
        if isinstance(raw, Mapping):
            entries = []
            for label, value in raw.items():
                if isinstance(value, Mapping):
                    entries.append(
                        {
                            "const": value["value"],
                            "title": str(label),
                            "validator": value.get("validator"),
                        }
                    )
                else:
                    entries.append({"const": value, "title": str(label)})
            return entries
        return [{"const": value} for value in raw]

    def default(self, spec: Mapping[str, Any]) -> tuple[Any, bool]:
        """
        Resolve a question's default.

        :param spec: Its copier.yml settings.
        :returns: ``(value, computed)``; computed defaults depend on other
            answers or the date, and are recorded as Jinja in ``x-copier``.
        """
        raw = spec.get("default")
        if _is_jinja(raw):
            try:
                return _static(str(raw)), False
            except LookupError:
                return raw, True
        structured = spec.get("multiselect") or spec.get("type") in {"yaml", "json"}
        if structured and isinstance(raw, str):
            return yaml.safe_load(raw), False
        return raw, False

    def value_rule(self, name: str, spec: Mapping[str, Any]) -> dict[str, Any]:
        """
        Translate a question's validator into a schema on its value alone.

        Validators that read other answers become rules of the answers schema
        instead (see :meth:`rules`).

        :param name: Question name.
        :param spec: Its copier.yml settings.
        :returns: The value schema; empty when the question has no validator.
        """
        source = spec.get("validator")
        if not source:
            return {}
        rule, others = self.validator(name, source)
        return {} if others else rule

    def validator(self, name: str, source: str) -> tuple[dict[str, Any], set[str]]:
        """
        Translate validator text into a schema of valid answers.

        :param name: The question the validator checks.
        :param source: The validator's Jinja text.
        :returns: ``(schema, others)``: a value schema when the validator reads
            only this answer (``others`` empty), else an object schema over
            the answers it reads (``others`` names them).
        :raises SchemaError: If the text is neither one call of a validator
            function nor one Jinja ``if`` tag around a message.
        """
        if name in VALIDATOR_RULES:
            return dict(VALIDATOR_RULES[name]), set()
        body = [
            node
            for node in _environment().parse(source).body
            if not (
                isinstance(node, nodes.Output)
                and all(
                    isinstance(child, nodes.TemplateData) and not child.data.strip()
                    for child in node.nodes
                )
            )
        ]
        if len(body) != 1:
            raise SchemaError(f"{name}: validator is not one expression: {source}")
        node = body[0]
        if (
            isinstance(node, nodes.Output)
            and len(node.nodes) == 1
            and isinstance(node.nodes[0], nodes.Or)
        ):
            return self._or_validator(name, node.nodes[0], source)
        if isinstance(node, nodes.Output) and len(node.nodes) == 1:
            return self._function(name, node.nodes[0], source), set()
        if isinstance(node, nodes.If) and not node.elif_ and not node.else_:
            translator = _Conditions(self.questions, self_name=name)
            test = translator.translate(node.test)
            wrap: Callable[[dict[str, Any]], dict[str, Any]] = lambda rule: rule  # noqa: E731
            if translator.others:
                # The test reads other answers: build it over the whole document.
                test = _Conditions(self.questions).translate(node.test)
                wrap = lambda rule: {"properties": {name: rule}}  # noqa: E731
            inner = [child for child in node.body if not _blank(child)]
            calls = [
                child.nodes[0]
                for child in inner
                if isinstance(child, nodes.Output)
                and len(child.nodes) == 1
                and isinstance(child.nodes[0], nodes.Call)
            ]
            if calls and len(calls) == len(inner) == 1:
                rule = {
                    "if": test,
                    "then": wrap(self._function(name, calls[0], source)),
                }
            else:
                rule = {"not": test}
            return rule, translator.others
        raise SchemaError(f"{name}: unsupported validator: {source}")

    def _or_validator(
        self, name: str, node: nodes.Or, source: str
    ) -> tuple[dict[str, Any], set[str]]:
        """
        Translate ``own(x) or (check(y) if test else '')`` into a document rule.

        The left call checks this answer; the right one checks another answer
        when ``test`` (over the other answers) holds, such as the slug being
        no Rust keyword when the size is ``rust``.

        :param name: The question the validator belongs to.
        :param node: The ``or`` expression.
        :param source: The validator's Jinja text, for errors.
        :returns: ``(schema, others)`` as :meth:`validator` returns them.
        :raises SchemaError: If the expression has another shape.
        """
        right = node.right
        if not (
            isinstance(right, nodes.CondExpr)
            and isinstance(right.expr1, nodes.Call)
            and right.expr1.args
            and isinstance(right.expr1.args[0], nodes.Name)
            and isinstance(right.expr2, nodes.Const)
            and not right.expr2.value
        ):
            raise SchemaError(f"{name}: unsupported validator: {source}")
        target = right.expr1.args[0].name
        test = _Conditions(self.questions).translate(right.test)
        others = {target} | {
            ref.name for ref in right.test.find_all(nodes.Name) if ref.name != name
        }
        rule = {
            "allOf": [
                {"properties": {name: self._function(name, node.left, source)}},
                {
                    "if": test,
                    "then": {
                        "properties": {
                            target: self._function(
                                target,
                                right.expr1,
                                source,
                                known=_equalities(right.test),
                            )
                        }
                    },
                },
            ]
        }
        return rule, others

    def _function(
        self,
        name: str,
        call: nodes.Node,
        source: str,
        *,
        known: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        if not (isinstance(call, nodes.Call) and isinstance(call.node, nodes.Name)):
            raise SchemaError(f"{name}: unsupported validator: {source}")
        rule = FUNCTION_RULES.get(call.node.name)
        if rule is None:
            function = call.node.name
            raise SchemaError(f"{name}: {function} has no FUNCTION_RULES entry")
        kwargs = {}
        for kw in call.kwargs:
            if isinstance(kw.value, nodes.Name) and kw.value.name in (known or {}):
                kwargs[kw.key] = (known or {})[kw.value.name]
            else:
                kwargs[kw.key] = kw.value.as_const()
        return rule(**kwargs)

    # ------------------------------------------------------------ document

    def required(self, kind: SchemaKind) -> list[str]:
        """
        List the keys a document must hold.

        :param kind: ``answers``: every unconditional question plus
            ``_src_path``. ``data``: the unconditional questions whose default
            fails their own validator, so they must be given.
        :returns: Key names.
        """
        if kind == "answers":
            return ["_src_path"] + [
                name for name, spec in self.questions.items() if "when" not in spec
            ]
        needed = []
        for name, spec in self.questions.items():
            default, computed = self.default(spec)
            if computed or "when" in spec:
                continue
            schema = self.property(name, spec)
            schema.pop("default", None)
            if not Draft202012Validator({"$defs": self.defs(), **schema}).is_valid(
                default
            ):
                needed.append(name)
        return needed

    def defs(self) -> dict[str, Any]:
        """
        Shared definitions: block names and the maintainer entry.

        :returns: The ``$defs`` table.
        """
        handle = FUNCTION_RULES["handle_error"]()
        return {
            "block": {
                "title": "Block name",
                "description": "A block under blocks/; see the block catalog.",
                "enum": sorted(blocks_ext.load_blocks()),
            },
            "maintainers": {
                "type": "array",
                "minItems": 1,
                "items": {"$ref": "#/$defs/maintainer"},
            },
            "maintainer": {
                "type": "object",
                "title": "Maintainer",
                "required": ["name", "github"],
                "properties": {
                    "name": {"type": "string", "pattern": r"\S"},
                    "github": {
                        **handle,
                        "description": "GitHub login, or org/team for a team",
                    },
                    "areas": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": 'Block names, or "all"',
                    },
                    "access": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Sensitive resources: admin, release, secrets",
                    },
                },
            },
        }

    def rules(self) -> list[dict[str, Any]]:
        """
        Build the answers schema's cross-field rules.

        :returns: ``allOf`` entries, each with a ``$comment`` naming its source:
            presence per ``when``, validators that read other answers,
            choice validators, and the block composition rules.
        """
        out: list[dict[str, Any]] = []
        for name, spec in self.questions.items():
            out.extend(self._presence(name, spec))
            source = spec.get("validator")
            if source:
                rule, others = self.validator(name, source)
                if others:
                    out.append(
                        {
                            "$comment": f"{name} validator: {source}",
                            "if": {"required": [name]},
                            "then": rule,
                        }
                    )
            for entry in self.choices(name, spec) or []:
                if entry.get("validator"):
                    out.append(self._choice_rule(name, spec, entry))
        out.extend(_composition_rules())
        return [_simplify(rule) for rule in out]

    def _presence(self, name: str, spec: Mapping[str, Any]) -> Iterator[dict[str, Any]]:
        if "when" not in spec:
            return
        when = spec["when"]
        if when is False or when is True:
            yield {
                "$comment": f"{name} when: {when}",
                **({"required": [name]} if when else {"not": {"required": [name]}}),
            }
            return
        condition = _Conditions(self.questions).translate_when(when)
        yield {
            "$comment": f"{name} is asked when {when}",
            "if": condition,
            "then": {"required": [name]},
            "else": {"not": {"required": [name]}},
        }

    def _choice_rule(
        self, name: str, spec: Mapping[str, Any], entry: Mapping[str, Any]
    ) -> dict[str, Any]:
        translator = _Conditions(self.questions)
        node = _environment().parse(entry["validator"]).body
        tests = [item for item in node if isinstance(item, nodes.If)]
        if len(tests) != 1:
            raise SchemaError(
                f"{name}: unsupported choice validator {entry['validator']}"
            )
        test = translator.translate(tests[0].test)
        chosen = (
            {"contains": {"const": entry["const"]}}
            if spec.get("multiselect")
            else {"const": entry["const"]}
        )
        return {
            "$comment": f"{name} choice {entry['const']!r}: {entry['validator']}",
            "if": {"required": [name], "properties": {name: chosen}},
            "then": {"not": test},
        }


class _Conditions:
    """
    Translate Jinja conditions from copier.yml into JSON Schema.

    An atom on an answer that may be absent (an unasked question) is true when
    the absent answer's default satisfies it, as in copier, where an unasked
    question still holds its default.
    """

    def __init__(
        self, questions: dict[str, dict[str, Any]], self_name: str = ""
    ) -> None:
        self.questions = questions
        self.self_name = self_name
        self.others: set[str] = set()

    def translate_text(self, source: str) -> dict[str, Any]:
        """
        Translate a condition written as one Jinja expression.

        :param source: The condition text.
        :returns: An object schema that holds exactly when the condition does.
        :raises SchemaError: For text that is not one expression.
        """
        body = _environment().parse(source).body
        if (
            len(body) != 1
            or not isinstance(body[0], nodes.Output)
            or len(body[0].nodes) != 1
        ):
            raise SchemaError(f"not one expression: {source}")
        return self.translate(body[0].nodes[0])

    def translate_when(self, source: str) -> dict[str, Any]:
        """
        Translate a ``when`` condition the way copier evaluates it.

        copier renders the condition to text and reads that text with
        ``cast_to_bool``, which counts any rendered list (even ``[]``) as true.
        So a condition whose value can be a list is not plain Jinja truthiness;
        this follows copier, operand by operand.

        :param source: The ``when`` text.
        :returns: An object schema that holds exactly when copier asks.
        :raises SchemaError: For text that is not one expression, or a value
            whose text cast_to_bool reads in ways the schema cannot follow
            (a free-text answer).
        """
        body = _environment().parse(source).body
        if (
            len(body) != 1
            or not isinstance(body[0], nodes.Output)
            or len(body[0].nodes) != 1
        ):
            raise SchemaError(f"not one expression: {source}")
        return self._cast(body[0].nodes[0])

    def value_kind(self, node: nodes.Node | None) -> str:  # noqa: PLR0911
        """
        Name the kind of value an expression renders.

        :param node: A Jinja expression node.
        :returns: ``bool``, ``list``, ``int``, ``str`` or ``other``.
        """
        if isinstance(node, nodes.Compare | nodes.Not | nodes.Test):
            return "bool"
        if (
            isinstance(node, nodes.Call)
            and isinstance(node.node, nodes.Name)
            and node.node.name == "has_agent_workflows"
        ):
            return "bool"
        if isinstance(node, nodes.Or | nodes.And):
            kinds = {self.value_kind(node.left), self.value_kind(node.right)}
            return kinds.pop() if len(kinds) == 1 else "other"
        if isinstance(node, nodes.Const):
            return {bool: "bool", int: "int", str: "str", list: "list"}.get(
                type(node.value), "other"
            )
        if isinstance(node, nodes.Filter):
            if node.name in {"list", "select", "reject", "enabled_blocks"}:
                return "list"
            if node.name == "length":
                return "int"
            if node.name == "default":
                return self.value_kind(node.node)
            return "other"
        if isinstance(node, nodes.Name) and node.name in self.questions:
            spec = self.questions[node.name]
            if spec.get("multiselect"):
                return "list"
            return {"bool": "bool", "int": "int", "str": "str"}.get(
                spec.get("type", "str"), "other"
            )
        return "other"

    def _cast(self, node: nodes.Node) -> dict[str, Any]:
        """
        Translate ``cast_to_bool(render(node))``.

        :param node: A Jinja expression node.
        :returns: The schema.
        :raises SchemaError: When the rendered text is a free-text answer.
        """
        kind = self.value_kind(node)
        if kind in {"bool", "int"}:
            return self.translate(node)
        if kind == "list":
            return {}  # Any rendered list, even "[]", is true to cast_to_bool.
        if isinstance(node, nodes.Or):
            left = self.translate(node.left)
            return {
                "anyOf": [
                    {"allOf": [left, self._cast(node.left)]},
                    {"allOf": [{"not": left}, self._cast(node.right)]},
                ]
            }
        if isinstance(node, nodes.And):
            left = self.translate(node.left)
            return {
                "anyOf": [
                    {"allOf": [left, self._cast(node.right)]},
                    {"allOf": [{"not": left}, self._cast(node.left)]},
                ]
            }
        raise SchemaError(f"cannot follow cast_to_bool of a {kind} value: {node}")

    def translate(self, node: nodes.Node) -> dict[str, Any]:  # noqa: PLR0911
        """
        Translate one expression node.

        :param node: A Jinja expression node.
        :returns: The schema.
        :raises SchemaError: For syntax the translator does not know.
        """
        if isinstance(node, nodes.Or):
            return {"anyOf": [self.translate(node.left), self.translate(node.right)]}
        if isinstance(node, nodes.And):
            return {"allOf": [self.translate(node.left), self.translate(node.right)]}
        if isinstance(node, nodes.Not):
            return {"not": self.translate(node.node)}
        if isinstance(node, nodes.Compare) and len(node.ops) == 1:
            return self._compare(node.expr, node.ops[0].op, node.ops[0].expr)
        if isinstance(node, nodes.Test) and node.name == "mapping":
            name = self._name(node.node)
            return self._on(name, {"type": "object"})
        if isinstance(node, nodes.Call) and isinstance(node.node, nodes.Getattr):
            return self._method(node)
        if (
            isinstance(node, nodes.Call)
            and isinstance(node.node, nodes.Name)
            and node.node.name == "has_agent_workflows"
        ):
            return self._agent_workflows(node)
        if isinstance(node, nodes.Filter) and node.name == "regex_search":
            name = self._name(node.node)
            return self._on(
                name, {"type": "string", "pattern": node.args[0].as_const()}
            )
        name, item = self._sequence(node)
        if item is not None:
            return self._on(name, {"type": "array", "contains": item})
        return self._on(name, self._truthy(name))

    def _compare(self, left: nodes.Node, op: str, right: nodes.Node) -> dict[str, Any]:
        if isinstance(left, nodes.Const) and op in {"in", "notin"}:
            name, item = self._sequence(right)
            atom = self._on(
                name,
                {"type": "array", "contains": {"const": left.value, **(item or {})}},
            )
            return atom if op == "in" else {"not": atom}
        if (
            isinstance(left, nodes.Name | nodes.Filter)
            and isinstance(right, nodes.Name)
            and op in {"in", "notin"}
        ):
            name, other = self._name(left), self._name(right)
            values = [
                choice["const"]
                for choice in _Builder(self.questions).choices(
                    name, self.questions[name]
                )
                or []
            ]
            if not values:
                raise SchemaError(f"{name} in {other}: {name} has no choices")
            atom = {
                "anyOf": [
                    {
                        "allOf": [
                            self._on(name, {"const": value}),
                            self._on(
                                other, {"type": "array", "contains": {"const": value}}
                            ),
                        ]
                    }
                    for value in values
                ]
            }
            return atom if op == "in" else {"not": atom}
        if isinstance(right, nodes.Const):
            if isinstance(left, nodes.Filter) and left.name == "length":
                name, item = self._sequence(left.node)
                if op == "gt" and right.value == 0:
                    return self._on(
                        name,
                        {
                            "type": "array",
                            **({"contains": item} if item else {"minItems": 1}),
                        },
                    )
                raise SchemaError(f"unsupported length comparison: {op} {right.value}")
            name, value = self._name(left), right.value
            atom = {
                "eq": {"const": value},
                "ne": {"not": {"const": value}},
                "lt": {"exclusiveMaximum": value},
                "lteq": {"maximum": value},
                "gt": {"exclusiveMinimum": value},
                "gteq": {"minimum": value},
            }.get(op)
            if atom is None:
                raise SchemaError(f"unsupported comparison {op}")
            return self._on(name, atom)
        raise SchemaError(f"unsupported comparison: {left} {op} {right}")

    def _method(self, node: nodes.Call) -> dict[str, Any]:
        target = node.node
        if not isinstance(target, nodes.Getattr):
            raise SchemaError("unsupported call")
        if target.attr == "isdigit":
            return self._on(
                self._name(target.node), {"type": "string", "pattern": "^[0-9]+$"}
            )
        if target.attr == "get" and len(node.args) == 1:
            key = node.args[0].as_const()
            return self._on(
                self._name(target.node),
                {
                    "type": "object",
                    "required": [key],
                    "properties": {key: {"not": {"enum": FALSY}}},
                },
            )
        raise SchemaError(f"unsupported method call .{target.attr}()")

    def _sequence(self, node: nodes.Node | None) -> tuple[str, dict[str, Any] | None]:
        """
        Unwrap a filter chain over a list answer.

        A fixed list filtered by an answer (``[...] | select('in', name)``)
        reads as ``name`` filtered by that list: both are empty exactly when
        the answer holds none of the listed values.

        :param node: ``name``, or ``name | enabled_blocks``, ``| list``,
            ``| select('in', [...])``, ``| reject('equalto', x)`` chains, or
            ``[...] | select('in', name)``.
        :returns: ``(answer name, item schema)``: when the chain filters items,
            the schema an item must meet to survive; else None.
        """
        item: dict[str, Any] | None = None
        answer: nodes.Node | None = None
        while isinstance(node, nodes.Filter):
            if node.name == "select" and node.args[0].as_const() == "in":
                if isinstance(node.args[1], nodes.Const | nodes.List):
                    item = {"enum": list(node.args[1].as_const())}
                else:
                    answer = node.args[1]
            elif node.name == "reject" and node.args[0].as_const() == "equalto":
                item = {"not": {"const": node.args[1].as_const()}}
            elif node.name not in {"list", "enabled_blocks", "default", "string"}:
                raise SchemaError(f"unsupported filter {node.name}")
            node = node.node
        if answer is not None:
            if isinstance(node, nodes.Name) and node.name in STATIC_GLOBALS:
                values = list(getattr(blocks_ext, node.name))
            elif isinstance(node, nodes.Const | nodes.List):
                values = list(node.as_const())
            else:
                raise SchemaError(f"select('in', {answer}) over {node}")
            return self._name(answer), {"enum": values}
        return self._name(node), item

    def _name(self, node: nodes.Node | None) -> str:
        while isinstance(node, nodes.Filter) and node.name in {"default", "string"}:
            node = node.node
        if not isinstance(node, nodes.Name):
            raise SchemaError(f"expected an answer name, got {node}")
        if node.name not in self.questions:
            raise SchemaError(f"{node.name} is not a question")
        if node.name != self.self_name:
            self.others.add(node.name)
        return node.name

    def _truthy(self, name: str) -> dict[str, Any]:
        kind = self.questions[name].get("type", "str")
        if self.questions[name].get("multiselect"):
            return {"type": "array", "minItems": 1}
        return {
            "bool": {"const": True},
            "str": {"type": "string", "minLength": 1},
            "int": {"not": {"const": 0}},
        }.get(kind, {"not": {"enum": FALSY}})

    def _agent_workflows(self, node: nodes.Call) -> dict[str, Any]:
        """
        Translate ``has_agent_workflows(providers, agent_intake, agent_review)``.

        :param node: The call.
        :returns: A CI-capable provider is picked, and either PR review is on or
            a CI intake channel is picked.
        :raises SchemaError: If the arguments are not three answer names.
        """
        names = [self._name(arg) for arg in node.args]
        if len(names) != 3:  # noqa: PLR2004 - providers, intake and review
            raise SchemaError(f"has_agent_workflows needs three answers: {node}")
        providers, intake, review = names

        def any_of(values: tuple[str, ...]) -> dict[str, Any]:
            return {"type": "array", "contains": {"enum": list(values)}}

        return {
            "allOf": [
                self._on(providers, any_of(blocks_ext.CI_AGENT_PROVIDERS)),
                {
                    "anyOf": [
                        self._on(review, {"not": {"const": "never"}}),
                        self._on(intake, any_of(blocks_ext.CI_AGENT_CHANNELS)),
                    ]
                },
            ]
        }

    def _on(self, name: str, atom: dict[str, Any]) -> dict[str, Any]:
        """
        Apply an atom to one answer, minding answers that may be absent.

        :param name: The answer.
        :param atom: Schema its value must meet.
        :returns: The atom itself when ``name`` is the validated question, else
            an object schema; an absent answer counts as its default.
        :raises SchemaError: If the answer may be absent and its default is
            computed.
        """
        if name == self.self_name:
            return atom
        test = {"required": [name], "properties": {name: atom}}
        spec = self.questions[name]
        if "when" not in spec:
            return test
        default, computed = _Builder(self.questions).default(spec)
        if computed:
            raise SchemaError(f"{name} may be unasked and its default is computed")
        if Draft202012Validator(atom).is_valid(default):
            return {"anyOf": [{"not": {"required": [name]}}, test]}
        return test


def _composition_rules() -> list[dict[str, Any]]:
    """
    Encode ``extensions.blocks.block_errors`` as schema rules.

    :returns: Rules for each size (and polyglot primary): the blocks offered
        and the blocks required; then each block's ``requires`` edges.
    """
    rules: list[dict[str, Any]] = []
    always = list(blocks_ext.ALWAYS_ON)
    for size in blocks_ext.IMPLEMENTED_SIZES:
        primaries: list[str | None] = (
            list(blocks_ext.IMPLEMENTED_PRIMARIES) if size == "polyglot" else [None]
        )
        for primary in primaries:
            offered = always + blocks_ext.size_choices(size, primary)
            needed = [primary] if primary else []
            needed += [
                name
                for name in blocks_ext.SIZE_REQUIRED.get(size, ())
                if name not in needed
            ]
            condition: dict[str, Any] = {
                "required": ["size"],
                "properties": {"size": {"const": size}},
            }
            label = f"the {size} size"
            if primary:
                condition["required"].append("primary")
                condition["properties"]["primary"] = {"const": primary}
                label += f" with the {primary} primary"
            blocks_rule: dict[str, Any] = {"items": {"enum": offered}}
            if needed:
                blocks_rule["allOf"] = [
                    {"contains": {"const": name}} for name in needed
                ]
            rules.append(
                {
                    "$comment": f"Blocks {label} offers"
                    + (f" and needs ({', '.join(needed)})" if needed else ""),
                    "if": condition,
                    "then": {"properties": {"blocks": blocks_rule}},
                }
            )
    metadata = blocks_ext.load_blocks()
    for name, info in sorted(metadata.items()):
        needs = [
            req
            for req in info["requires"]
            if req not in blocks_ext.ALWAYS_ON and not metadata[req]["internal"]
        ]
        if info["internal"] or not needs:
            continue
        rules.append(
            {
                "$comment": (
                    f"Block {name} requires {', '.join(needs)}"
                    f" (blocks/{name}/block.toml)"
                ),
                "if": {
                    "required": ["blocks"],
                    "properties": {"blocks": {"contains": {"const": name}}},
                },
                "then": {
                    "properties": {
                        "blocks": {
                            "allOf": [{"contains": {"const": req}} for req in needs]
                        }
                    }
                },
            }
        )
    return rules


def _simplify(schema: Any) -> Any:  # noqa: C901, PLR0911, PLR0912
    """
    Fold trivially true parts out of a translated condition.

    ``{}`` is always true: it drops out of ``allOf``, makes an ``anyOf`` true,
    and ``anyOf [X, not X]`` is true too. Duplicates in either list go.

    :param schema: A schema, or any value inside one.
    :returns: An equivalent, smaller schema.
    """
    if isinstance(schema, list):
        return [_simplify(item) for item in schema]
    if not isinstance(schema, dict):
        return schema
    out = {key: _simplify(value) for key, value in schema.items()}
    if "allOf" in out:
        parts: list[Any] = []
        flat = [
            inner
            for part in out.pop("allOf")
            for inner in (part["allOf"] if list(part) == ["allOf"] else [part])
        ]
        for part in flat:
            if part != {} and part not in parts:
                parts.append(part)
        if len(parts) == 1 and not out:
            return parts[0]
        if parts:
            out["allOf"] = parts
    if "anyOf" in out:
        options: list[Any] = []
        flat = [
            inner
            for option in out["anyOf"]
            for inner in (option["anyOf"] if list(option) == ["anyOf"] else [option])
        ]
        for option in flat:
            if option not in options:
                options.append(option)
        negated = any({"not": option} in options for option in options)
        if {} in options or negated:
            out.pop("anyOf")
        elif len(options) == 1 and len(out) == 1:
            return options[0]
        else:
            out["anyOf"] = options
    if out.get("not") == {} and len(out) == 1:
        return {"not": {}}
    if "if" in out and out["if"] == {}:
        rest = {
            key: value
            for key, value in out.items()
            if key not in {"if", "then", "else"}
        }
        return {**rest, **out.get("then", {})}
    return out


def _merge(base: dict[str, Any], extra: dict[str, Any]) -> dict[str, Any]:
    """
    Combine two schemas for one value, keeping both sets of keywords.

    :param base: The type and choice schema.
    :param extra: The validator schema.
    :returns: One schema; clashing keywords move into ``allOf``.
    """
    merged = dict(base)
    rest: dict[str, Any] = {}
    for key, value in extra.items():
        if key not in merged or merged[key] == value:
            merged[key] = value
        else:
            rest[key] = value
    if rest:
        merged.setdefault("allOf", []).append(rest)
    return merged


def _message(error: Any, schema: Mapping[str, Any]) -> str:
    """
    Word a validation error by the rule or validator it comes from.

    :param error: A jsonschema ``ValidationError``.
    :param schema: The schema that raised it.
    :returns: ``<location>: <message>``, where a rule names its ``$comment``
        and a validator its copier message instead of dumping the document.
    """
    where = "/".join(map(str, error.absolute_path)) or "(root)"
    path = list(error.absolute_schema_path)
    if path[:1] == ["allOf"]:
        comment = schema["allOf"][path[1]].get("$comment", "")
        if error.validator == "required":
            return f"{where}: {error.message} ({comment})"
        if error.validator == "not" and error.validator_value.get("required"):
            missing = error.validator_value["required"][0]
            return (
                f"{missing}: must be absent, as it is only recorded when asked"
                f" ({comment})"
            )
        return f"{where}: breaks the rule: {comment}"
    if path[:1] == ["properties"] and error.validator in {
        "not",
        "anyOf",
        "allOf",
        "if",
    }:
        source = schema["properties"][path[1]].get("x-copier", {}).get("validator", "")
        text = " ".join(re.sub(r"\{[%{#].*?[%}#]\}", " ", source).split())
        if text:
            return f"{where}: {text}"
    return f"{where}: {error.message}"


def _equalities(test: nodes.Node) -> dict[str, Any]:
    """
    Read the ``name == 'value'`` facts a test guarantees when it holds.

    :param test: A Jinja test expression.
    :returns: Answer names mapped to the constants they equal.
    """
    if (
        isinstance(test, nodes.Compare)
        and isinstance(test.expr, nodes.Name)
        and len(test.ops) == 1
        and test.ops[0].op == "eq"
        and isinstance(test.ops[0].expr, nodes.Const)
    ):
        return {test.expr.name: test.ops[0].expr.value}
    return {}


def _blank(node: nodes.Node) -> bool:
    return isinstance(node, nodes.Output) and all(
        isinstance(child, nodes.TemplateData) and not child.data.strip()
        for child in node.nodes
    )
