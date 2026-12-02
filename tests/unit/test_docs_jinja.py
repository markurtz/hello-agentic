# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""Unit tests guarding docs/**/*.md against unescaped Jinja tags (CRIT-14)."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from typing import Any

import jinja2
import jinja2.nodes
import pytest
import yaml

pytestmark = pytest.mark.unit

ROOT_DIR = Path(__file__).resolve().parents[2]
DOCS_DIR = ROOT_DIR / "docs"
RAW_BLOCK_RE = re.compile(
    r"\{%-?\s*raw\s*-?%\}.*?\{%-?\s*endraw\s*-?%\}",
    re.DOTALL,
)
FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)


def _registered_macros() -> set[str]:
    """Return all macro names registered by docs/.scripts/generator_macros.py."""
    path = DOCS_DIR / ".scripts" / "generator_macros.py"
    spec = importlib.util.spec_from_file_location("generator_macros", path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    macros: set[str] = set()

    class _DummyEnv:
        def macro(self, fn: Any, name: str | None = None) -> Any:
            macros.add(name or fn.__name__)
            return fn

    module.define_env(_DummyEnv())
    return macros


def _should_render_macros(text: str) -> bool:
    """Return False when YAML frontmatter sets ``render_macros: false``."""
    match = FRONTMATTER_RE.match(text)
    if not match:
        return True
    meta = yaml.safe_load(match.group(1))
    return not (isinstance(meta, dict) and meta.get("render_macros") is False)


def _check_variable(
    env: jinja2.Environment,
    lineno: int,
    expr: str,
    registered_macros: set[str],
) -> str | None:
    """Validate that a ``{{ ... }}`` expression calls one registered docs macro."""
    try:
        ast = env.parse("{{ " + expr + " }}")
    except jinja2.TemplateSyntaxError as exc:
        return (
            f"line {lineno}: invalid Jinja expression {{{{ {expr} }}}}: {exc.message}"
        )
    output = ast.body[0] if ast.body else None
    node = (
        output.nodes[0]
        if isinstance(output, jinja2.nodes.Output) and len(output.nodes) == 1
        else None
    )
    if (
        isinstance(node, jinja2.nodes.Call)
        and isinstance(node.node, jinja2.nodes.Name)
        and node.node.name in registered_macros
    ):
        return None
    return (
        f"line {lineno}: Jinja expression {{{{ {expr} }}}} "
        "is not a registered docs macro"
    )


def find_unescaped_jinja(text: str, *, registered_macros: set[str]) -> list[str]:
    """Return human-readable descriptions of any unescaped Jinja in ``text``."""
    if not _should_render_macros(text):
        return []

    stripped = RAW_BLOCK_RE.sub("", text)
    env = jinja2.Environment(autoescape=True)
    errors: list[str] = []

    try:
        tokens = list(env.lexer.tokeniter(stripped, name="doc"))
    except jinja2.TemplateSyntaxError as exc:
        return [f"line {exc.lineno}: {exc.message}"]

    idx = 0
    while idx < len(tokens):
        lineno, kind, _value = tokens[idx]
        if kind == "block_begin":
            errors.append(f"line {lineno}: unescaped Jinja statement tag ({{% ... %}})")
            while idx < len(tokens) and tokens[idx][1] != "block_end":
                idx += 1
        elif kind == "comment_begin":
            errors.append(f"line {lineno}: unescaped Jinja comment tag ({{# ... #}})")
            while idx < len(tokens) and tokens[idx][1] != "comment_end":
                idx += 1
        elif kind == "variable_begin":
            expr_parts: list[str] = []
            idx += 1
            while idx < len(tokens) and tokens[idx][1] != "variable_end":
                expr_parts.append(tokens[idx][2])
                idx += 1
            if issue := _check_variable(
                env, lineno, " ".join(expr_parts).strip(), registered_macros
            ):
                errors.append(issue)
        idx += 1

    return errors


class TestDocsJinja:
    """Validate that generator docs do not leak unescaped Jinja syntax."""

    @pytest.mark.smoke
    @pytest.mark.regression
    def test_repo_docs_have_no_unescaped_jinja(self) -> None:
        """All docs/**/*.md pages except .scripts/ render without raw Jinja leaks."""
        macros = _registered_macros()
        failures: dict[str, list[str]] = {}
        for path in sorted(DOCS_DIR.rglob("*.md")):
            if ".scripts" in path.relative_to(DOCS_DIR).parts:
                continue
            issues = find_unescaped_jinja(
                path.read_text(encoding="utf-8"),
                registered_macros=macros,
            )
            if issues:
                failures[path.relative_to(ROOT_DIR).as_posix()] = issues
        assert failures == {}

    @pytest.mark.sanity
    def test_raw_blocks_and_render_macros_false_are_accepted(self) -> None:
        """Paired raw blocks, render_macros: false, and registered macros pass."""
        macros = _registered_macros()
        valid_raw = (
            "Path: `template/{% raw %}{% if x %}a{% endif %}{% endraw %}` "
            "and {{ block_catalog() }}."
        )
        assert find_unescaped_jinja(valid_raw, registered_macros=macros) == []

        disabled = (
            "---\ntitle: T\nrender_macros: false\n---\n"
            "Literal {{ x }} and {% if y %}.\n"
        )
        assert find_unescaped_jinja(disabled, registered_macros=macros) == []

    @pytest.mark.regression
    @pytest.mark.parametrize(
        "snippet",
        [
            "Unwrapped {% if 'rust' in enabled_blocks %}deny.toml{% endif %}.jinja",
            "Unknown variable {{ enabled_blocks }}",
            "Comment {# secret #}",
            "Unclosed {% raw %} {% if x %}",
            "Unclosed {{ expr",
        ],
    )
    def test_rejects_raw_jinja_and_unknown_variables(self, snippet: str) -> None:
        """Raw statements, comments, unknown expressions, and unclosed tags fail."""
        macros = _registered_macros()
        assert find_unescaped_jinja(snippet, registered_macros=macros) != []
