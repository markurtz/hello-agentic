from __future__ import annotations

from pathlib import Path

import pytest

from extensions import blocks


def test_every_block_loads() -> None:
    meta = blocks.load_blocks()
    assert {"core", "docs"} <= meta.keys()
    for name, info in meta.items():
        assert info["name"] == name
        assert info["verbs"], f"{name} declares no verbs"


def test_order_puts_core_first_and_is_deterministic() -> None:
    assert blocks.order_blocks(["docs"]) == ["core", "docs"]
    assert blocks.order_blocks([]) == ["core"]
    assert blocks.order_blocks(None) == ["core"]


def test_unknown_block_rejected() -> None:
    with pytest.raises(blocks.BlockError, match="unknown blocks: nope"):
        blocks.order_blocks(["nope"])


def test_block_errors() -> None:
    assert blocks.block_errors(["docs"], "general") == ""
    assert "not available yet" in blocks.block_errors(["docs"], "polyglot")


def test_folder_resolution() -> None:
    assert blocks.block_folder("core") == "."
    assert blocks.block_folder("docs") == "docs"


def test_verb_blocks() -> None:
    assert blocks.verb_blocks(["docs"], "lint") == ["core"]
    assert blocks.verb_blocks(["docs"], "build") == ["docs"]
    assert blocks.verb_blocks(["docs"], "types") == []


def test_bad_block_toml(tmp_path: Path) -> None:
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "block.toml").write_text('name = "y"\nkind = "core"\n')
    with pytest.raises(blocks.BlockError, match="must match its folder"):
        blocks.load_blocks.__wrapped__(tmp_path)


def test_missing_requirement(tmp_path: Path) -> None:
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "block.toml").write_text('name = "a"\nkind = "lib"\nrequires = ["zzz"]\n')
    with pytest.raises(blocks.BlockError, match="unknown blocks"):
        blocks.load_blocks.__wrapped__(tmp_path)
