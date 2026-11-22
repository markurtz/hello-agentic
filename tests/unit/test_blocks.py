# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""Unit tests for the block metadata extension (extensions/blocks.py)."""

from __future__ import annotations

from pathlib import Path

import pytest
from pytest_mock import MockerFixture

from extensions import blocks

pytestmark = pytest.mark.unit


class TestLoadBlocks:
    """Test suite for load_blocks."""

    @pytest.mark.smoke
    def test_loads_every_block(self) -> None:
        """Every block folder loads with its name, kind and verbs."""
        metadata = blocks.load_blocks()
        assert {"core", "docs"} <= metadata.keys()
        for name, info in metadata.items():
            assert info["name"] == name
            assert info["kind"] in blocks.KINDS
            assert info["verbs"], f"{name} declares no verbs"

    @pytest.mark.sanity
    def test_defaults_missing_fields(self, tmp_path: Path) -> None:
        """Optional list and table fields default to empty values."""
        (tmp_path / "solo").mkdir()
        (tmp_path / "solo" / "block.toml").write_text('name = "solo"\nkind = "lib"\n')
        info = blocks.load_blocks.__wrapped__(tmp_path)["solo"]
        assert info["requires"] == info["uses"] == info["verbs"] == info["paths"] == []
        assert info["swap"] == {}

    @pytest.mark.sanity
    def test_rejects_name_mismatch(self, tmp_path: Path) -> None:
        """A block whose name differs from its folder is rejected."""
        (tmp_path / "alpha").mkdir()
        (tmp_path / "alpha" / "block.toml").write_text('name = "beta"\nkind = "core"\n')
        with pytest.raises(blocks.BlockError, match="must match its folder"):
            blocks.load_blocks.__wrapped__(tmp_path)

    @pytest.mark.sanity
    def test_rejects_unknown_kind(self, tmp_path: Path) -> None:
        """A block with an unknown kind is rejected."""
        (tmp_path / "alpha").mkdir()
        (tmp_path / "alpha" / "block.toml").write_text(
            'name = "alpha"\nkind = "widget"\n'
        )
        with pytest.raises(blocks.BlockError, match="kind"):
            blocks.load_blocks.__wrapped__(tmp_path)

    @pytest.mark.sanity
    def test_rejects_unknown_use(self, tmp_path: Path) -> None:
        """A block that uses a missing block is rejected."""
        (tmp_path / "alpha").mkdir()
        (tmp_path / "alpha" / "block.toml").write_text(
            'name = "alpha"\nkind = "lib"\nuses = ["ghost"]\n'
        )
        with pytest.raises(blocks.BlockError, match="uses unknown"):
            blocks.load_blocks.__wrapped__(tmp_path)

    @pytest.mark.sanity
    def test_rejects_unknown_requirement(self, tmp_path: Path) -> None:
        """A block that requires a missing block is rejected."""
        (tmp_path / "alpha").mkdir()
        (tmp_path / "alpha" / "block.toml").write_text(
            'name = "alpha"\nkind = "lib"\nrequires = ["missing"]\n'
        )
        with pytest.raises(blocks.BlockError, match="unknown blocks"):
            blocks.load_blocks.__wrapped__(tmp_path)


class TestOrderBlocks:
    """Test suite for order_blocks."""

    @pytest.mark.smoke
    def test_core_first(self) -> None:
        """core is always on and always first."""
        assert blocks.order_blocks(["docs"]) == ["core", "docs"]

    @pytest.mark.sanity
    @pytest.mark.parametrize("selected", [[], None, ()])
    def test_empty_selection(self, selected: list[str] | None) -> None:
        """An empty selection still enables core."""
        assert blocks.order_blocks(selected) == ["core"]

    @pytest.mark.sanity
    def test_rejects_unknown(self) -> None:
        """Unknown block names are rejected with their names."""
        with pytest.raises(blocks.BlockError, match="unknown blocks: nope"):
            blocks.order_blocks(["nope"])

    @pytest.mark.regression
    def test_deterministic(self) -> None:
        """The same selection always gives the same order."""
        assert blocks.order_blocks(["docs"]) == blocks.order_blocks(["docs", "docs"])


class TestBlockErrors:
    """Test suite for block_errors."""

    @pytest.mark.smoke
    def test_legal_selection(self) -> None:
        """A legal general selection has no errors."""
        assert blocks.block_errors(["docs"], "general") == ""
        assert blocks.block_errors([], "general") == ""

    @pytest.mark.sanity
    def test_unknown_size(self) -> None:
        """A size that does not exist is refused with a clear message."""
        assert "not available yet" in blocks.block_errors(["docs"], "huge")

    @pytest.mark.sanity
    def test_polyglot_needs_its_root_package(self) -> None:
        """A Python-first polyglot repo cannot drop the python block."""
        assert blocks.block_errors(["docs", "python"], "polyglot") == ""
        assert "needs the python block" in blocks.block_errors(["docs"], "polyglot")

    @pytest.mark.regression
    def test_internal_blocks_come_on_with_their_users(self) -> None:
        """wasm needs node, but node is never chosen: it turns on by itself."""
        assert blocks.block_info("node")["internal"] is True
        assert blocks.block_errors(["python", "rust", "wasm"], "polyglot") == ""
        assert "node" in blocks.order_blocks(["python", "rust", "wasm"])
        assert "node" not in blocks.SIZE_CHOICES["polyglot"]
        assert "wasm requires rust" in blocks.block_errors(
            ["python", "wasm"], "polyglot"
        )


class TestBlockFolder:
    """Test suite for block_folder."""

    @pytest.mark.smoke
    def test_resolves_folders(self) -> None:
        """core renders at the root and docs in docs/."""
        assert blocks.block_folder("core") == "."
        assert blocks.block_folder("docs") == "docs"

    @pytest.mark.sanity
    def test_primary_sits_at_root(self) -> None:
        """The primary block always resolves to the root."""
        assert blocks.block_folder("docs", primary="docs") == "."


class TestVerbBlocks:
    """Test suite for verb_blocks."""

    @pytest.mark.smoke
    def test_owners_per_verb(self) -> None:
        """Only blocks that declare a verb own it."""
        assert blocks.verb_blocks(["docs"], "lint") == ["core"]
        assert blocks.verb_blocks(["docs"], "build") == ["docs"]
        assert blocks.verb_blocks(["docs"], "types") == []


class TestEditorConfig:
    """Test suite for editor_config."""

    @pytest.mark.smoke
    def test_core_recommendations(self) -> None:
        """Core alone recommends mise and turns on format on save."""
        editor = blocks.editor_config([])
        assert "hverlin.mise-vscode" in editor["extensions"]
        assert editor["settings"]["editor.formatOnSave"] is True

    @pytest.mark.sanity
    def test_extensions_have_no_duplicates(self) -> None:
        """Extensions keep first-seen order without duplicates."""
        extensions = blocks.editor_config(["docs"])["extensions"]
        assert len(extensions) == len(set(extensions))

    @pytest.mark.regression
    def test_settings_merge_one_level_deep(self, mocker: MockerFixture) -> None:
        """Two blocks adding keys to the same table both keep their keys."""
        fake = {
            "core": {
                "requires": [],
                "verbs": [],
                "editor": {"settings": {"x": {"a": 1}, "y": 1}},
            },
            "docs": {
                "requires": ["core"],
                "verbs": [],
                "editor": {"settings": {"x": {"b": 2}, "y": 2}},
            },
        }
        mocker.patch.object(blocks, "load_blocks", return_value=fake)
        settings = blocks.editor_config(["docs"])["settings"]
        assert settings == {"x": {"a": 1, "b": 2}, "y": 2}


class TestSizeError:
    """Test suite for size_error."""

    @pytest.mark.smoke
    def test_sizes(self) -> None:
        """Implemented sizes pass; later ones are refused by name."""
        assert blocks.size_error("general") == ""
        assert blocks.size_error("python") == ""
        assert blocks.size_error("polyglot") == ""
        assert "not available yet" in blocks.size_error("huge")

    @pytest.mark.sanity
    def test_primaries(self) -> None:
        """Python-first, Rust-first and web-first roots render; others are refused."""
        for primary in ("python", "rust", "web"):
            assert blocks.primary_error(primary) == ""
        assert "not available yet" in blocks.primary_error("go")

    @pytest.mark.sanity
    def test_rooted_primaries_offer_fewer_blocks(self) -> None:
        """A Rust-first or web-first root offers no Python blocks and needs its own."""
        rust = blocks.size_choices("polyglot", "rust")
        assert "rust" in rust
        assert not {"python", "oci", "python-ext", "api"} & set(rust)
        assert blocks.block_errors(["rust", "cli"], "polyglot", "rust") == ""
        assert "needs the python primary" in blocks.block_errors(
            ["rust", "python-ext"], "polyglot", "rust"
        )
        assert "the web primary needs the web block" in blocks.block_errors(
            ["rust"], "polyglot", "web"
        )
        assert "python" not in blocks.size_defaults("polyglot", "web")


class TestSizeRequired:
    """Test suite for the blocks a size cannot drop."""

    @pytest.mark.sanity
    def test_python_size_needs_python(self) -> None:
        """The python size refuses a selection without the python block."""
        assert blocks.block_errors(["docs", "python"], "python") == ""
        assert "needs the python block" in blocks.block_errors(["docs"], "python")

    @pytest.mark.regression
    def test_general_does_not_offer_python(self) -> None:
        """The general size refuses the python block (A3.10)."""
        assert "not offered" in blocks.block_errors(["python"], "general")
