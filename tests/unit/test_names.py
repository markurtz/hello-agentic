from __future__ import annotations

import pytest

from extensions import names


@pytest.mark.parametrize(
    ("text", "slug"),
    [("My Project", "my-project"), ("  text--stats! ", "text-stats"), ("3d Tools", "d-tools")],
)
def test_slugify(text: str, slug: str) -> None:
    assert names.slugify(text) == slug


def test_derived_names() -> None:
    assert names.package_name("text-stats") == "text_stats"
    assert names.crate_name("Text Stats") == "text-stats"
    assert names.npm_name("text-stats", "@markurtz") == "@markurtz/text-stats"


def test_validators() -> None:
    assert names.slug_error("good-name") == ""
    assert names.slug_error("Bad_Name")
    assert names.slug_error("trailing-")
    assert names.package_error("good_name") == ""
    assert names.package_error("bad-name")
    assert names.npm_scope_error("@owner") == ""
    assert names.npm_scope_error("owner")


def test_name_warnings_offline(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TEMPLATE_OFFLINE", "1")
    assert names.name_warnings({"pypi": "requests"}) == []


def test_name_warnings_network_failure_is_silent(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TEMPLATE_OFFLINE", raising=False)
    monkeypatch.setattr(names, "_taken", lambda _url: None)
    assert names.name_warnings({"pypi": "x", "crates": "x"}) == []
    monkeypatch.setattr(names, "_taken", lambda _url: True)
    assert names.name_warnings({"pypi": "x"}) == ["pypi: x is already taken"]
