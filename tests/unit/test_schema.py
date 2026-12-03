# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""Unit tests for the answers and block schemas (hello_agentic/schema.py)."""

from __future__ import annotations

import functools
import itertools
import random
import tomllib
from pathlib import Path
from typing import Any

import pytest
import yaml
from jsonschema import Draft202012Validator
from typer.testing import CliRunner

from extensions import blocks
from hello_agentic import __main__ as cli
from hello_agentic import schema
from hello_agentic.render import ROOT_DIR
from hello_agentic.schema import (
    SchemaError,
    SchemaKind,
    answers_schema,
    block_schema,
    cast_to_bool,
    load_questions,
    resolve_answers,
    validate_answers,
    validate_block,
    write_schemas,
)

pytestmark = pytest.mark.unit

SNAPSHOTS = sorted((ROOT_DIR / "tests" / "snapshots").glob("*/.copier-answers.yml"))
EXAMPLES = sorted((ROOT_DIR / "examples").glob("*/answers.yml"))
STRINGS = [
    "",
    " ",
    "a",
    "abc",
    "Abc",
    "a-b",
    "a--b",
    "-a",
    "a-",
    "a_b",
    "a.b",
    ".",
    "..",
    "@x",
    "@X",
    "@x.y",
    "x@y.z",
    "x @y.z",
    "G-ABC1",
    "g-abc",
    "12",
    "1a",
    "for",
    "match",
    "class_",
    "a" * 39,
    "a" * 40,
    "a" * 101,
    "org/team",
    "org/",
    "-bad-",
    "ok-name",
    "has --> end",
    "{{ x }}",
    "{% x",
    "a\nb",
    "Mark Kurtz",
]
INTEGERS = [-1, 0, 1, 7, 13, 14, 15, 29, 30, 90]
YAML_VALUES: list[Any] = [
    [],
    {},
    None,
    "text",
    [1],
    [{"name": "a", "github": "b"}],
    [{"name": "", "github": "b"}],
    [{"name": "a"}],
    [{"name": "a", "github": "-x-"}],
    [{"name": "a", "github": "org/team", "areas": ["all"], "access": ["admin"]}],
    [{"name": "a", "github": "b", "areas": "all"}],
    {"type": "article", "title": "t"},
    {"title": "t"},
    {"type": "", "title": "t"},
]


@pytest.fixture(scope="module")
def answers() -> dict[str, Any]:
    """The answers schema, built once."""
    return answers_schema("answers")


def _legal_blocks() -> list[tuple[str, str | None, list[str]]]:
    """Every (size, primary, blocks) the blocks validator accepts."""
    legal = []
    for size in blocks.IMPLEMENTED_SIZES:
        primaries = list(blocks.IMPLEMENTED_PRIMARIES) if size == "polyglot" else [None]
        for primary in primaries:
            offered = blocks.size_choices(size, primary or "python")
            for count in range(len(offered) + 1):
                for chosen in itertools.combinations(offered, count):
                    if not blocks.block_errors(list(chosen), size, primary or "python"):
                        legal.append((size, primary, list(chosen)))
    return legal


def _data_cases(count: int) -> list[dict[str, Any]]:
    """
    Sample legal input answers across blocks, registries and the agent answers.

    :param count: How many cases to draw (seeded, so runs repeat).
    :returns: Data files, each one copier would accept.
    """
    rng = random.Random(1234)  # noqa: S311 - seeded sampling, not security
    legal = _legal_blocks()
    intake = [
        "local",
        "form",
        "mention",
        "label",
        "ci_failure",
        "bot_prs",
        "triage",
        "health_report",
    ]
    cases = []
    for _ in range(count):
        size, primary, chosen = rng.choice(legal)
        registries = [
            name
            for name, needs in (
                ("pypi", "python"),
                ("crates", "rust"),
                ("npm", "wasm"),
                ("ghcr", "oci"),
            )
            if needs in chosen and rng.random() < 0.5
        ]
        data: dict[str, Any] = {
            "project_name": "demo",
            "size": size,
            "blocks": chosen,
            "registries": registries,
            "agent_review": rng.choice(["never", "on-request", "always"]),
            "agent_intake": rng.sample(intake, rng.randint(0, 3)),
            "docs_analytics": rng.random() < 0.3,
            "docs_analytics_property": "G-ABC123",
            "roadmap": rng.random() < 0.5,
        }
        if primary:
            data["primary"] = primary
        cases.append(data)
    return cases


@functools.cache
def _default_context() -> dict[str, Any]:
    """Every answer at its default, resolved once."""
    return resolve_answers({"project_name": "demo"})[0]


def _copier_says_valid(name: str, value: Any) -> bool:
    """Render a question's copier validator for one value; empty output is valid."""
    context = {**_default_context(), name: value}
    return not _validator_template(name).render(context).strip()


@functools.cache
def _validator_template(name: str) -> Any:
    """A question's copier validator, compiled once."""
    return schema._environment().from_string(load_questions()[name]["validator"])


class TestWriteSchemas:
    """Test suite for write_schemas."""

    @pytest.mark.regression
    def test_committed_schemas_are_current(self) -> None:
        """docs/schema/ matches copier.yml; run `mise run schema` when this fails."""
        assert write_schemas(check=True) == []


class TestAnswersSchema:
    """Test suite for answers_schema."""

    @pytest.mark.smoke
    @pytest.mark.parametrize("kind", ["answers", "data"])
    def test_is_a_valid_2020_12_schema(self, kind: SchemaKind) -> None:
        """Both answers schemas are valid JSON Schema 2020-12 documents."""
        Draft202012Validator.check_schema(answers_schema(kind))

    @pytest.mark.smoke
    def test_every_question_has_a_property(self, answers: dict[str, Any]) -> None:
        """Every copier.yml question is a property with its copier metadata."""
        for name, spec in load_questions().items():
            prop = answers["properties"][name]
            assert prop["x-copier"]["group"] == spec["group"]
            assert ("when" in spec) == ("when" in prop["x-copier"])

    @pytest.mark.sanity
    @pytest.mark.parametrize("path", SNAPSHOTS, ids=lambda path: path.parent.name)
    def test_snapshot_answers_are_valid(self, path: Path) -> None:
        """Each example render's recorded answers pass the answers schema."""
        assert validate_answers(path, "answers") == []

    @pytest.mark.sanity
    @pytest.mark.parametrize("path", EXAMPLES, ids=lambda path: path.parent.name)
    def test_example_inputs_are_valid(self, path: Path) -> None:
        """Each example's answers.yml passes the data schema."""
        assert validate_answers(path, "data") == []

    @pytest.mark.sanity
    def test_rejects_unknown_keys(self) -> None:
        """An answer copier does not ask is reported instead of silently ignored."""
        problems = validate_answers(
            {"project_name": "x", "unknown_answer": "y"}, "data"
        )
        assert any("unknown_answer" in problem for problem in problems)

    @pytest.mark.sanity
    def test_data_requires_project_name(self) -> None:
        """project_name is the one answer a data file must give."""
        assert answers_schema("data")["required"] == ["project_name"]

    @pytest.mark.sanity
    def test_rule_messages_name_their_source(self) -> None:
        """A broken rule is reported by the copier rule it comes from."""
        recorded = {**resolve_answers({"project_name": "x"})[1], "_src_path": "x"}
        recorded["registries"] = ["npm"]
        recorded["npm_dry_run"] = False
        problems = validate_answers(recorded)
        assert any("needs the wasm block" in problem for problem in problems)


class TestCompositionRules:
    """Test suite for the block composition rules of the answers schema."""

    @pytest.mark.sanity
    def test_agrees_with_block_errors_everywhere(self, answers: dict[str, Any]) -> None:
        """The schema accepts a selection exactly when block_errors does."""
        rules = [
            rule
            for rule in answers["allOf"]
            if rule["$comment"].startswith(("Blocks ", "Block "))
        ]
        validator = Draft202012Validator(
            {"allOf": rules, "properties": {"blocks": answers["properties"]["blocks"]}}
        )
        pool = list(blocks.SIZE_CHOICES["polyglot"])
        for size in blocks.IMPLEMENTED_SIZES:
            primaries = (
                list(blocks.IMPLEMENTED_PRIMARIES) if size == "polyglot" else [None]
            )
            for primary in primaries:
                for mask in range(2 ** len(pool)):
                    chosen = [name for bit, name in enumerate(pool) if mask >> bit & 1]
                    document: dict[str, Any] = {"size": size, "blocks": chosen}
                    if primary:
                        document["primary"] = primary
                    expected = not blocks.block_errors(
                        chosen, size, primary or "python"
                    )
                    assert validator.is_valid(document) == expected, (
                        size,
                        primary,
                        chosen,
                    )

    @pytest.mark.regression
    def test_internal_blocks_are_refused(self, answers: dict[str, Any]) -> None:
        """node is never chosen directly, as copier refuses it."""
        assert blocks.block_errors(["node"], "general")
        assert not Draft202012Validator(answers).is_valid(
            {
                **resolve_answers({"project_name": "x", "size": "general"})[1],
                "_src_path": "x",
                "blocks": ["node"],
            }
        )


class TestPresenceRules:
    """Test suite for the when-driven presence rules of the answers schema."""

    @pytest.mark.sanity
    def test_resolved_answers_are_valid(self) -> None:
        """Answers resolved as copier does from legal inputs always pass."""
        for data in _data_cases(150):
            _, recorded = resolve_answers(data)
            assert validate_answers({**recorded, "_src_path": "x"}) == [], data

    @pytest.mark.sanity
    def test_each_conditional_answer_must_follow_its_condition(self) -> None:
        """Dropping an asked answer, or adding an unasked one, is refused."""
        conditional = [
            name for name, spec in load_questions().items() if "when" in spec
        ]
        for data in _data_cases(25):
            context, recorded = resolve_answers(data)
            base = {**recorded, "_src_path": "x"}
            for name in conditional:
                changed = dict(base)
                if name in changed:
                    del changed[name]
                else:
                    changed[name] = context[name]
                assert validate_answers(changed), (name, data)

    @pytest.mark.regression
    def test_list_conditions_follow_cast_to_bool(self) -> None:
        """A when that renders a list is always true, even for []."""
        translator = schema._Conditions(load_questions())
        assert (
            translator.translate_when("{{ agent_intake | select('in', ['x']) | list }}")
            == {}
        )

    @pytest.mark.sanity
    def test_fixed_list_filtered_by_an_answer(self) -> None:
        """A fixed list kept by membership reads as the answer holding one."""
        translator = schema._Conditions(load_questions())
        condition = translator.translate_when(
            "{{ ['claude', 'codex'] | select('in', providers) | list | length > 0 }}"
        )
        assert condition["properties"]["providers"]["contains"] == {
            "enum": ["claude", "codex"]
        }

    @pytest.mark.sanity
    def test_unknown_syntax_raises(self) -> None:
        """A condition the translator cannot read stops the build."""
        translator = schema._Conditions(load_questions())
        with pytest.raises(SchemaError):
            translator.translate_when("{{ some_function(size) }}")


class TestValueRules:
    """Test suite for the per-answer validators of the answers schema."""

    @pytest.mark.sanity
    def test_agree_with_copier_validators(self, answers: dict[str, Any]) -> None:
        """Each single-answer validator accepts exactly the values copier accepts."""
        for name, spec in load_questions().items():
            if not spec.get("validator") or name in {"blocks", "size", "primary"}:
                continue
            _, others = schema._Builder(load_questions()).validator(
                name, spec["validator"]
            )
            if others:
                continue
            kind = spec.get("type", "str")
            if spec.get("multiselect"):
                samples: list[Any] = [
                    [],
                    answers["properties"][name].get("default", [])[:1],
                ]
            else:
                samples = {"str": STRINGS, "int": INTEGERS, "yaml": YAML_VALUES}[kind]
            prop = {"$defs": answers["$defs"], **answers["properties"][name]}
            prop.pop("default", None)
            check = Draft202012Validator(prop)
            for value in samples:
                assert check.is_valid(value) == _copier_says_valid(name, value), (
                    name,
                    value,
                )


class TestResolveAnswers:
    """Test suite for resolve_answers."""

    @pytest.mark.regression
    @pytest.mark.parametrize("path", SNAPSHOTS, ids=lambda path: path.parent.name)
    def test_matches_what_copier_recorded(self, path: Path) -> None:
        """Resolving an example's inputs gives the answers copier recorded for it."""
        given = yaml.safe_load(
            (ROOT_DIR / "examples" / path.parent.name / "answers.yml").read_text()
        )
        recorded = {
            key: value
            for key, value in yaml.safe_load(path.read_text()).items()
            if not key.startswith("_")
        }
        assert resolve_answers(given)[1] == recorded


class TestCastToBool:
    """Test suite for cast_to_bool."""

    @pytest.mark.smoke
    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            ("True", True),
            ("False", False),
            ("", False),
            ("0", False),
            ("1", True),
            ("no", False),
            ("none", False),
            ("[]", True),
            ("['x']", True),
        ],
    )
    def test_reads_text_like_copier(self, text: str, expected: bool) -> None:
        """Rendered text reads as copier reads a when condition."""
        assert cast_to_bool(text) is expected


class TestBlockSchema:
    """Test suite for block_schema and validate_block."""

    @pytest.mark.smoke
    def test_is_a_valid_2020_12_schema(self) -> None:
        """block.schema.json is a valid JSON Schema 2020-12 document."""
        Draft202012Validator.check_schema(block_schema())

    @pytest.mark.sanity
    @pytest.mark.parametrize(
        "path",
        sorted((ROOT_DIR / "blocks").glob("*/block.toml")),
        ids=lambda path: path.parent.name,
    )
    def test_every_block_is_valid(self, path: Path) -> None:
        """Every block.toml follows the manifest schema."""
        assert validate_block(tomllib.loads(path.read_text(encoding="utf-8"))) == []

    @pytest.mark.sanity
    def test_covers_every_field_the_loader_defaults(self) -> None:
        """Every field load_blocks fills in is a field of the schema."""
        info = blocks.load_blocks()["core"]
        assert set(info) <= set(block_schema()["properties"])

    @pytest.mark.sanity
    def test_rejects_unknown_fields(self) -> None:
        """A misspelled field is reported."""
        problems = validate_block(
            {
                "name": "x",
                "description": "d",
                "kind": "lib",
                "folder": ".",
                "requires": [],
                "ecosystems": [],
                "verbs": [],
                "paths": [],
                "owners": "@{owner}",
                "requirez": [],
            }
        )
        assert any("requirez" in problem for problem in problems)


class TestSchemaCommands:
    """Test suite for the schema and validate commands."""

    @pytest.mark.smoke
    def test_schema_check_passes(self) -> None:
        """schema --check exits 0 when docs/schema/ is current."""
        result = CliRunner().invoke(cli.app, ["schema", "--check"])
        assert result.exit_code == 0, result.output

    @pytest.mark.sanity
    def test_validate_reports_problems(self, tmp_path: Path) -> None:
        """validate exits 1 and names the problem for a bad answers file."""
        bad = tmp_path / "answers.yml"
        bad.write_text("project_name: x\nslug: Bad_Slug\n", encoding="utf-8")
        result = CliRunner().invoke(cli.app, ["validate", str(bad)])
        assert result.exit_code == 1
        assert "slug" in result.output

    @pytest.mark.smoke
    def test_validate_accepts_a_recorded_file(self) -> None:
        """validate picks the answers schema for a recorded file and accepts it."""
        result = CliRunner().invoke(cli.app, ["validate", str(SNAPSHOTS[0])])
        assert result.exit_code == 0, result.output
        assert "valid answers file" in " ".join(result.output.split())
