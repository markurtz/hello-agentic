# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""Unit tests for the loguru codemod (src/template_tools/codemods.py)."""

from __future__ import annotations

import ast

import pytest

from template_tools.codemods import convert_loguru

pytestmark = pytest.mark.unit

MODULE = '''\
"""Module."""

from __future__ import annotations

import os
from loguru import logger

from pkg import thing


def run(x: int) -> None:
    """Run."""
    logger.success("done {} {}", x, os.sep)
    logger.trace("café {}", x)
    logger.info("named {x}", x=x)
    logger.add("file.log")
    logger.warning("plain")
'''


class TestConvertLoguru:
    """Test suite for convert_loguru."""

    @pytest.mark.smoke
    def test_mechanical_parts(self) -> None:
        """The import, renamed methods and {} placeholders are converted."""
        result = convert_loguru(MODULE)
        ast.parse(result.text)
        assert "from loguru" not in result.text
        assert "import logging\n" in result.text
        assert "\nlogger = logging.getLogger(__name__)\n" in result.text
        assert result.text.index("from pkg import thing") < result.text.index(
            "getLogger"
        )
        assert 'logger.info("done %s %s", x, os.sep)' in result.text
        assert 'logger.debug("café %s", x)' in result.text
        assert 'logger.warning("plain")' in result.text
        assert result.changed

    @pytest.mark.sanity
    def test_reports_the_rest(self) -> None:
        """loguru-only methods and named placeholders stay and are reported."""
        result = convert_loguru(MODULE)
        assert 'logger.info("named {x}", x=x)' in result.text
        assert 'logger.add("file.log")' in result.text
        assert (
            "line 15: message placeholders {x} need %-style arguments" in result.manual
        )
        assert "line 16: logger.add() has no stdlib form" in result.manual

    @pytest.mark.sanity
    def test_existing_logging_import(self) -> None:
        """A module that already imports logging keeps a single import."""
        text = "import logging\nfrom loguru import logger\n\nlogger.info('x')\n"
        result = convert_loguru(text)
        assert result.text.count("import logging") == 1
        ast.parse(result.text)

    @pytest.mark.regression
    @pytest.mark.parametrize(
        "text",
        ["import os\n", "def broken(:\n", "from loguru import logger as log\n"],
    )
    def test_unchanged(self, text: str) -> None:
        """No loguru, a syntax error or an aliased import leave the text as is."""
        result = convert_loguru(text)
        assert result.text == text
        assert not result.changed

    @pytest.mark.regression
    def test_mismatched_placeholders(self) -> None:
        """A {} count that does not match the arguments is left for a person."""
        result = convert_loguru(
            "from loguru import logger\n\nlogger.info('a {} {}', 1)\n"
        )
        assert "'a {} {}'" in result.text
        assert any("placeholders" in item for item in result.manual)


class TestConvertLoguruEdgeCases:
    """Shapes the first codemod got wrong: each result parses and runs."""

    @pytest.mark.regression
    def test_multi_line_import(self) -> None:
        """A parenthesized import is removed whole, leaving valid Python."""
        result = convert_loguru(
            "from loguru import (\n    logger,\n)\n\nlogger.info('x')\n"
        )
        ast.parse(result.text)
        assert "logger,\n" not in result.text
        assert result.text.startswith("import logging\n")

    @pytest.mark.regression
    def test_aliased_logging_import(self) -> None:
        """`import logging as std` does not provide `logging`, so it is added."""
        result = convert_loguru("import logging as std\nfrom loguru import logger\n")
        assert "\nimport logging\n" in "\n" + result.text

    @pytest.mark.regression
    def test_logger_defined_before_module_level_use(self) -> None:
        """A late import still defines logger before the module-level calls after it."""
        source = (
            '"""Doc."""\n\nfrom loguru import logger\n\nlogger.info("a")\n\nimport os\n'
        )
        result = convert_loguru(source)
        text = result.text
        assert text.index("getLogger") < text.index('logger.info("a")')
        namespace: dict[str, object] = {"__name__": "mod"}
        exec(compile(text, "mod", "exec"), namespace)  # noqa: S102

    @pytest.mark.regression
    @pytest.mark.parametrize(
        ("source", "needle"),
        [
            ('logger.info("done", user=1)\n', "loguru extras"),
            ('logger.log("INFO", "x")\n', "level number"),
            ('logger.info("{} {}", *parts)\n', "*args"),
            ('logger.info("dict {{{}}}", 1)\n', "placeholders"),
        ],
    )
    def test_reports_unsafe_calls(self, source: str, needle: str) -> None:
        """Calls stdlib would reject or misformat are reported and left alone."""
        result = convert_loguru("from loguru import logger\n" + source)
        assert source in result.text
        assert any(needle in item for item in result.manual)
