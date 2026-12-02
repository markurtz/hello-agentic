# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""Unit tests for the self-hosted examples:gen task."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

pytestmark = pytest.mark.unit

SCRIPT = Path(__file__).resolve().parents[2] / ".config/mise/tasks/examples/gen"


def _load_task() -> ModuleType:
    """Import .config/mise/tasks/examples/gen by path."""
    loader = importlib.machinery.SourceFileLoader("_examples_gen", str(SCRIPT))
    spec = importlib.util.spec_from_loader("_examples_gen", loader)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


class TestExamplesGen:
    """Test suite for examples:gen CommonMark fence and marker handling."""

    @pytest.mark.regression
    def test_splice_index_ignores_markers_inside_commonmark_fences(self) -> None:
        """4-backtick, tilde, and inline-backtick fences keep CommonMark pairing."""
        gen = _load_task()
        doc = (
            "# Examples\n\n"
            "````markdown\n"
            "```md\n"
            "<!-- >>> template:examples -->\n"
            "decoy inside nested fence\n"
            "<!-- <<< template:examples -->\n"
            "```\n"
            "````\n\n"
            "~~~~md\n"
            "~~~\n"
            "<!-- >>> template:examples -->\n"
            "~~~~\n\n"
            "Inline ```not-a-fence``` sample.\n\n"
            "<!-- >>> template:examples -->\n"
            "old table\n"
            "<!-- <<< template:examples -->\n"
        )
        updated = gen._splice_index(doc, "new table\n", require_markers=True)
        assert "decoy inside nested fence" in updated
        assert "old table" not in updated
        assert (
            "<!-- >>> template:examples -->\nnew table\n<!-- <<< template:examples -->"
            in updated
        )

    @pytest.mark.regression
    @pytest.mark.parametrize(
        "bad",
        [
            "<!-- >>> template:examples -->\nmissing close\n",
            "<!-- <<< template:examples -->\n",
            (
                "<!-- >>> template:examples -->\n<!-- <<< template:examples -->\n"
                "<!-- >>> template:examples -->\n<!-- <<< template:examples -->\n"
            ),
        ],
    )
    def test_splice_index_rejects_malformed_markers(self, bad: str) -> None:
        """Unbalanced or duplicate markers outside fences raise ValueError."""
        gen = _load_task()
        with pytest.raises(ValueError, match="template:examples"):
            gen._splice_index(bad, "rows\n", require_markers=True)

    @pytest.mark.regression
    def test_empty_index_links_sibling_contributing(self) -> None:
        """Empty examples index points at sibling CONTRIBUTING.md."""
        gen = _load_task()
        body = gen.index([])
        assert "[CONTRIBUTING.md](CONTRIBUTING.md)" in body
        assert "../.github/CONTRIBUTING.md" not in body
