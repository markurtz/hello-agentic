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
        assert info["swap"] == []
        assert info["owners"] == "@{owner}"

    @pytest.mark.sanity
    def test_loads_structured_swaps(self, tmp_path: Path) -> None:
        """Blocks declaring fallback tools expose structured [[swap]] tables."""
        metadata = blocks.load_blocks()
        assert metadata["core"]["swap"] == []
        assert metadata["python"]["swap"] == []
        assert metadata["node"]["swap"] == []
        (tmp_path / "alpha").mkdir()
        (tmp_path / "alpha" / "block.toml").write_text(
            'name = "alpha"\nkind = "lib"\n'
            '[[swap]]\ndefault = "ty"\nfallback = "mypy"\n'
            'env = "TOOL_SWAP"\ntask = "alpha:types"\n'
        )
        custom = blocks.load_blocks.__wrapped__(tmp_path)
        assert custom["alpha"]["swap"] == [
            {
                "default": "ty",
                "fallback": "mypy",
                "env": "TOOL_SWAP",
                "task": "alpha:types",
            }
        ]

    @pytest.mark.sanity
    def test_rejects_unknown_key(self, tmp_path: Path) -> None:
        """An unrecognized top-level key in block.toml is rejected."""
        (tmp_path / "alpha").mkdir()
        (tmp_path / "alpha" / "block.toml").write_text(
            'name = "alpha"\nkind = "lib"\nextra = true\n'
        )
        with pytest.raises(blocks.BlockError, match="unknown keys"):
            blocks.load_blocks.__wrapped__(tmp_path)

    @pytest.mark.sanity
    def test_rejects_invalid_swap(self, tmp_path: Path) -> None:
        """A [[swap]] entry missing required fields is rejected."""
        (tmp_path / "alpha").mkdir()
        (tmp_path / "alpha" / "block.toml").write_text(
            'name = "alpha"\nkind = "lib"\n[[swap]]\ndefault = "a"\n'
        )
        with pytest.raises(blocks.BlockError, match=r"\[\[swap\]\]"):
            blocks.load_blocks.__wrapped__(tmp_path)

    @pytest.mark.sanity
    def test_rejects_invalid_field_types_and_root(self, tmp_path: Path) -> None:
        """Wrong field types and unknown [root] keys are rejected."""
        (tmp_path / "alpha").mkdir()
        (tmp_path / "alpha" / "block.toml").write_text(
            'name = "alpha"\nkind = "lib"\nverbs = "lint"\n'
        )
        with pytest.raises(blocks.BlockError, match="list of strings"):
            blocks.load_blocks.__wrapped__(tmp_path)
        (tmp_path / "alpha" / "block.toml").write_text(
            'name = "alpha"\nkind = "lib"\n[root]\nbad = []\n'
        )
        with pytest.raises(blocks.BlockError, match=r"unknown \[root\] keys"):
            blocks.load_blocks.__wrapped__(tmp_path)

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

    @pytest.mark.sanity
    def test_rejects_dependency_cycle(self, mocker: MockerFixture) -> None:
        """A cycle in requires edges raises BlockError."""
        fake = {
            "core": {"requires": []},
            "a": {"requires": ["b"]},
            "b": {"requires": ["a"]},
        }
        mocker.patch.object(blocks, "load_blocks", return_value=fake)
        with pytest.raises(blocks.BlockError, match="dependency cycle"):
            blocks.order_blocks(["a"])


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
    def test_polyglot_needs_its_primary_block(self) -> None:
        """A polyglot repo requires its chosen primary block."""
        assert blocks.block_errors(["docs", "python"], "polyglot", "python") == ""
        assert "needs the python block" in blocks.block_errors(
            ["docs"], "polyglot", "python"
        )
        assert "needs the rust block" in blocks.block_errors(
            ["docs", "python"], "polyglot", "rust"
        )
        assert blocks.block_errors(["docs", "python", "rust"], "polyglot", "rust") == ""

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
    def test_single_package_sits_at_root_polyglot_roots_primary(self) -> None:
        """Root the primary block across sizes; secondary blocks use workspaces."""
        assert blocks.block_folder("python", size="python") == "."
        assert blocks.block_folder("rust", size="rust") == "."
        assert blocks.block_folder("web", size="web") == "."
        assert blocks.block_folder("python", size="polyglot", primary="python") == "."
        assert (
            blocks.block_folder("rust", size="polyglot", primary="python")
            == "crates/core"
        )
        assert (
            blocks.block_folder("web", size="polyglot", primary="python") == "apps/web"
        )
        assert blocks.block_folder("rust", size="polyglot", primary="rust") == "."
        assert (
            blocks.block_folder("python", size="polyglot", primary="rust")
            == "packages/python"
        )
        assert blocks.block_folder("web", size="polyglot", primary="rust") == "apps/web"
        assert blocks.block_folder("web", size="polyglot", primary="web") == "."
        assert (
            blocks.block_folder("python", size="polyglot", primary="web")
            == "packages/python"
        )
        assert (
            blocks.block_folder("rust", size="polyglot", primary="web") == "crates/core"
        )


class TestBlocksContext:
    """Test suite for BlocksContext phase filtering."""

    @pytest.mark.sanity
    @pytest.mark.parametrize("phase", [None, "render"])
    def test_populates_on_render_and_omitted_phase(self, phase: str | None) -> None:
        """BlocksContext populates block metadata when rendering or in direct calls."""
        ctx: dict[str, object] = {"blocks": ["docs", "python"], "size": "python"}
        if phase is not None:
            ctx["_copier_phase"] = phase
        hook = blocks.BlocksContext.__new__(blocks.BlocksContext)
        hook.hook(ctx)
        assert ctx["enabled_blocks"] == ["core", "docs", "python"]
        assert ctx["block_folders"] == {"core": ".", "docs": "docs", "python": "."}

    @pytest.mark.sanity
    @pytest.mark.parametrize("phase", ["prompt", "tasks", "migrate"])
    def test_skips_non_render_phases(self, phase: str) -> None:
        """Non-render Copier phases return early without adding render context keys."""
        ctx: dict[str, object] = {
            "_copier_phase": phase,
            "blocks": ["docs", "python"],
            "size": "python",
        }
        hook = blocks.BlocksContext.__new__(blocks.BlocksContext)
        hook.hook(ctx)
        assert "enabled_blocks" not in ctx
        assert "block_folders" not in ctx


class TestVerbBlocks:
    """Test suite for verb_blocks."""

    @pytest.mark.smoke
    def test_owners_per_verb(self) -> None:
        """Only blocks that declare a verb own it."""
        assert blocks.verb_blocks(["docs"], "lint") == ["core", "docs"]
        assert blocks.verb_blocks(["docs"], "build") == ["docs"]
        assert blocks.verb_blocks(["docs"], "types") == []
        assert blocks.verb_blocks(["docs"], "test-e2e") == ["core", "docs"]
        assert blocks.verb_blocks(["docs"], "test-int") == ["core"]


class TestEditorConfig:
    """Test suite for editor_config."""

    @pytest.mark.smoke
    def test_core_recommendations(self) -> None:
        """Core alone recommends mise, IDE parity keys and format on save."""
        editor = blocks.editor_config([])
        assert "hverlin.mise-vscode" in editor["extensions"]
        assert editor["settings"]["editor.formatOnSave"] is True
        assert editor["settings"]["typos.config"] == ".config/typos.toml"
        assert editor["settings"]["shellcheck.customArgs"] == ["--external-sources"]

    @pytest.mark.sanity
    def test_polyglot_pytest_args_and_hadolint_config(self) -> None:
        """Workspace python sets packages/python/tests and oci sets hadolint config."""
        editor = blocks.editor_config(["python", "oci"], {"python": "packages/python"})
        assert editor["settings"]["python.testing.pytestArgs"] == [
            "packages/python/tests"
        ]
        assert editor["settings"]["hadolint.cliOptions"] == [
            "--no-color",
            "--config",
            ".config/hadolint.yaml",
        ]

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
        for size in ("general", "python", "rust", "web", "polyglot"):
            assert blocks.size_error(size) == ""
        assert "not available yet" in blocks.size_error("huge")

    @pytest.mark.sanity
    def test_primaries(self) -> None:
        """Python, Rust and web primaries validate; others are refused."""
        for primary in ("python", "rust", "web"):
            assert blocks.primary_error(primary) == ""
        assert "not available yet" in blocks.primary_error("go")

    @pytest.mark.sanity
    def test_polyglot_offers_all_blocks_across_primaries(self) -> None:
        """Polyglot uses virtual workspaces so all blocks work under any primary."""
        for primary in ("python", "rust", "web"):
            choices = blocks.size_choices("polyglot", primary)
            assert {"python", "rust", "web", "oci", "api"} <= set(choices)
        assert blocks.block_errors(["python", "rust", "cli"], "polyglot", "rust") == ""
        assert blocks.block_errors(["rust"], "polyglot", "web") != ""

    @pytest.mark.sanity
    def test_single_package_rust_and_web_sizes(self) -> None:
        """Single-package rust and web sizes require their own block."""
        assert blocks.block_errors(["docs", "rust", "oci"], "rust") == ""
        assert "needs the rust block" in blocks.block_errors(["docs"], "rust")
        assert "not offered" in blocks.block_errors(["rust", "cli"], "rust")
        assert blocks.block_errors(["docs", "web", "oci"], "web") == ""
        assert "needs the web block" in blocks.block_errors(["docs"], "web")
        assert "not offered" in blocks.block_errors(["web", "wasm"], "web")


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


class TestAgentWorkflows:
    """Test suite for has_agent_workflows gate."""

    @pytest.mark.smoke
    def test_requires_ci_provider_and_ci_channel_or_review(self) -> None:
        """Local-only providers or local-only intake disable CI agent workflows."""
        assert (
            blocks.has_agent_workflows(
                ["antigravity", "cursor", "gemini"],
                ["label", "ci_failure"],
                "on-request",
            )
            is False
        )
        assert (
            blocks.has_agent_workflows(["claude"], ["local", "form"], "never") is False
        )
        assert blocks.has_agent_workflows(["claude"], ["local"], "on-request") is True
        assert blocks.has_agent_workflows(["codex"], ["docs_sync"], "never") is True
        assert blocks.has_agent_workflows(["copilot"], ["changelog"], "never") is True
