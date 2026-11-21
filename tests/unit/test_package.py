import re

import template_tools


def test_version_is_semver() -> None:
    assert re.fullmatch(r"\d+\.\d+\.\d+", template_tools.__version__)
