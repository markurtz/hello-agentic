# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""Unit tests for the block metadata extension (extensions/blocks.py)."""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path
from typing import Any

import jinja2
import pytest
import yaml
from pytest_mock import MockerFixture

from extensions import blocks, fmt, names, versions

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
        (tmp_path / "solo" / "block.toml").write_text(
            'name = "solo"\nkind = "lib"\n', encoding="utf-8"
        )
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
            'env = "TOOL_SWAP"\ntask = "alpha:types"\n',
            encoding="utf-8",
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
            'name = "alpha"\nkind = "lib"\nextra = true\n', encoding="utf-8"
        )
        with pytest.raises(blocks.BlockError, match="unknown keys"):
            blocks.load_blocks.__wrapped__(tmp_path)

    @pytest.mark.sanity
    def test_rejects_invalid_swap(self, tmp_path: Path) -> None:
        """A [[swap]] entry missing required fields is rejected."""
        (tmp_path / "alpha").mkdir()
        (tmp_path / "alpha" / "block.toml").write_text(
            'name = "alpha"\nkind = "lib"\n[[swap]]\ndefault = "a"\n', encoding="utf-8"
        )
        with pytest.raises(blocks.BlockError, match=r"\[\[swap\]\]"):
            blocks.load_blocks.__wrapped__(tmp_path)

    @pytest.mark.sanity
    def test_rejects_invalid_field_types_and_root(self, tmp_path: Path) -> None:
        """Wrong field types and unknown [root] keys are rejected."""
        (tmp_path / "alpha").mkdir()
        (tmp_path / "alpha" / "block.toml").write_text(
            'name = "alpha"\nkind = "lib"\nverbs = "lint"\n', encoding="utf-8"
        )
        with pytest.raises(blocks.BlockError, match="list of strings"):
            blocks.load_blocks.__wrapped__(tmp_path)
        (tmp_path / "alpha" / "block.toml").write_text(
            'name = "alpha"\nkind = "lib"\n[root]\nbad = []\n', encoding="utf-8"
        )
        with pytest.raises(blocks.BlockError, match=r"unknown \[root\] keys"):
            blocks.load_blocks.__wrapped__(tmp_path)

    @pytest.mark.sanity
    def test_rejects_name_mismatch(self, tmp_path: Path) -> None:
        """A block whose name differs from its folder is rejected."""
        (tmp_path / "alpha").mkdir()
        (tmp_path / "alpha" / "block.toml").write_text(
            'name = "beta"\nkind = "core"\n', encoding="utf-8"
        )
        with pytest.raises(blocks.BlockError, match="must match its folder"):
            blocks.load_blocks.__wrapped__(tmp_path)

    @pytest.mark.sanity
    def test_rejects_unknown_kind(self, tmp_path: Path) -> None:
        """A block with an unknown kind is rejected."""
        (tmp_path / "alpha").mkdir()
        (tmp_path / "alpha" / "block.toml").write_text(
            'name = "alpha"\nkind = "widget"\n', encoding="utf-8"
        )
        with pytest.raises(blocks.BlockError, match="kind"):
            blocks.load_blocks.__wrapped__(tmp_path)

    @pytest.mark.sanity
    def test_rejects_unknown_use(self, tmp_path: Path) -> None:
        """A block that uses a missing block is rejected."""
        (tmp_path / "alpha").mkdir()
        (tmp_path / "alpha" / "block.toml").write_text(
            'name = "alpha"\nkind = "lib"\nuses = ["ghost"]\n', encoding="utf-8"
        )
        with pytest.raises(blocks.BlockError, match="uses unknown"):
            blocks.load_blocks.__wrapped__(tmp_path)

    @pytest.mark.sanity
    def test_rejects_unknown_requirement(self, tmp_path: Path) -> None:
        """A block that requires a missing block is rejected."""
        (tmp_path / "alpha").mkdir()
        (tmp_path / "alpha" / "block.toml").write_text(
            'name = "alpha"\nkind = "lib"\nrequires = ["missing"]\n', encoding="utf-8"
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

    @pytest.mark.regression
    def test_wasm_lib_is_independent_of_python_block(self) -> None:
        """wasm_lib derives from slug even when python and package_name are absent."""
        hook = blocks.BlocksContext.__new__(blocks.BlocksContext)
        no_py: dict[str, object] = {
            "blocks": ["rust", "wasm"],
            "size": "polyglot",
            "primary": "rust",
            "slug": "my-app",
        }
        hook.hook(no_py)
        assert no_py["wasm_lib"] == "my_app_wasm"
        custom_py: dict[str, object] = {
            "blocks": ["python", "rust", "wasm"],
            "size": "polyglot",
            "primary": "python",
            "slug": "my-app",
            "package_name": "custom_pkg",
        }
        hook.hook(custom_py)
        assert custom_py["wasm_lib"] == "my_app_wasm"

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
        assert blocks.has_agent_workflows(["claude"], None, "never") is True


def _render_context(
    selected: list[str],
    *,
    size: str = "polyglot",
    primary: str = "python",
    pages: bool = True,
    fuzzing: bool = True,
    agent_workflows_on: bool = True,
    python_enabled: bool = True,
) -> dict[str, Any]:
    """Build a Jinja context matching Copier's BlocksContext for static checks."""
    ctx: dict[str, Any] = {
        "blocks": selected,
        "size": size,
        "primary": primary,
        "owner": "acme",
        "repo_name": "demo",
        "slug": "demo",
        "package_name": "demo",
        "project_name": "Demo",
        "author": "Acme Maintainer",
        "year": 2026,
        "pages": pages,
        "github_discussions": False,
        "fuzzing": fuzzing,
        "benchmarks": False,
        "web_framework": "next",
        "npm_scope": "@acme",
        "python_versions": list(versions.PYTHON_VERSIONS),
        "node_lts": list(versions.NODE_LTS),
        "registries": [
            r
            for r, b in (
                ("pypi", "python"),
                ("crates", "rust"),
                ("npm", "wasm"),
                ("ghcr", "oci"),
            )
            if b in selected or (b == "python" and python_enabled)
        ],
        "pypi_repository": "pypi",
        "crates_dry_run": False,
        "npm_dry_run": False,
        "dependency_updater": "renovate",
        "providers": ["copilot", "claude"] if agent_workflows_on else ["claude"],
        "agent_intake": (
            ["local", "form", "mention", "label", "ci_failure", "docs_sync"]
            if agent_workflows_on
            else ["local"]
        ),
        "agent_review": "on-request" if agent_workflows_on else "never",
        "agent_engine": "copilot",
        "needs": ["changes"],
        "_copier_conf": {"compiler_version": "9.8.0"},
    }
    hook = blocks.BlocksContext.__new__(blocks.BlocksContext)
    hook.hook(ctx)
    return ctx


def _jinja_env() -> jinja2.Environment:
    """Create a Jinja2 environment wired with the generator extensions."""
    root = Path(__file__).resolve().parents[2]
    return jinja2.Environment(
        loader=jinja2.FileSystemLoader(root),
        autoescape=jinja2.select_autoescape(["html", "xml"]),
        extensions=[
            blocks.BlocksExtension,
            versions.VersionsExtension,
            fmt.FmtExtension,
            names.NamesExtension,
        ],
    )


_BARE_MISE_TOOLS = frozenset(
    {
        "cargo-deny",
        "cargo-dist",
        "cargo-nextest",
        "container-structure-test",
        "gitleaks",
        "hadolint",
        "jactionlint",
        "lychee",
        "osv-scanner",
        "pnpm",
        "prek",
        "python",
        "rumdl",
        "shellcheck",
        "shfmt",
        "syft",
        "tombi",
        "trivy",
        "typos",
        "uv",
        "vale",
        "yamlfmt",
        "zizmor",
    }
)

_GITHUB_HOSTS = frozenset(
    {
        "github.com",
        "api.github.com",
        "objects.githubusercontent.com",
        "release-assets.githubusercontent.com",
    }
)


def _render_filename(env: jinja2.Environment, path: Path, ctx: dict[str, Any]) -> str:
    """Evaluate a conditional Jinja template filename against ``ctx``."""
    return env.from_string(path.name.removesuffix(".jinja")).render(ctx).strip()


def _tools_tokens(raw: str) -> list[str]:
    """Extract literal tool keys from a setup ``with.tools`` string."""
    tokens: list[str] = []
    # Keep branch values after && (skip comparison operands like 'Linux').
    for expr in re.findall(r"\$\{\{.*?\}\}", raw):
        branch = expr.split("&&", 1)[1] if "&&" in expr else expr
        for quoted in re.findall(r"'([^']+)'", branch):
            tokens.extend(quoted.split())
    bare = re.sub(r"\$\{\{.*?\}\}", " ", raw)
    tokens.extend(bare.split())
    return [tok for tok in tokens if tok]


def _mise_install_tokens(command: str) -> list[str]:
    """Extract tool tokens from ``mise install <tool>...`` shell lines."""
    tokens: list[str] = []
    for line in command.splitlines():
        match = re.match(r"^\s*mise\s+install\s+([^#;&|]+)", line)
        if not match:
            continue
        for tok in match.group(1).split():
            if not tok.startswith("-"):
                tokens.append(tok.split("@", 1)[0])
    return tokens


def _declared_tools(
    env: jinja2.Environment, root: Path, ctx: dict[str, Any]
) -> set[str]:
    """Collect all tool keys declared across enabled block tools.toml files."""
    declared: set[str] = set()
    for block_name in ctx["enabled_blocks"]:
        tpl_path = f"blocks/{block_name}/tools.toml.jinja"
        if (root / tpl_path).is_file():
            rendered = env.get_template(tpl_path).render(ctx)
            declared.update(tomllib.loads(rendered).get("tools", {}))
    return declared


def _conf_d_tools(env: jinja2.Environment, root: Path, ctx: dict[str, Any]) -> set[str]:
    """Collect all tool keys declared across rendered .config/mise/conf.d/*.toml."""
    found: set[str] = set()
    for path in sorted((root / "template/.config/mise/conf.d").glob("*.jinja")):
        if not _render_filename(env, path, ctx).endswith(".toml"):
            continue
        rendered = env.get_template(path.relative_to(root).as_posix()).render(ctx)
        if rendered.strip():
            found.update(tomllib.loads(rendered).get("tools", {}))
    return found


def _workflow_templates(
    env: jinja2.Environment, root: Path, ctx: dict[str, Any]
) -> list[str]:
    """Return workflow and block-CI template paths active for ``ctx``."""
    templates = [
        p.relative_to(root).as_posix()
        for block_name in ctx["enabled_blocks"]
        if (ci_dir := root / "blocks" / block_name / "ci").is_dir()
        for p in sorted(ci_dir.glob("*.jinja"))
        if _render_filename(env, p, ctx).endswith((".yml", ".yaml"))
    ]
    templates.extend(
        p.relative_to(root).as_posix()
        for p in sorted((root / "template/.github/workflows").glob("*.jinja"))
        if _render_filename(env, p, ctx).endswith((".yml", ".yaml"))
    )
    return templates


def _setup_tool_invocations(
    env: jinja2.Environment, root: Path, ctx: dict[str, Any]
) -> list[tuple[str, str, str]]:
    """Yield (template_path, job_id, tool_token) for setup and mise install steps."""
    calls: list[tuple[str, str, str]] = []
    for tpl_path in _workflow_templates(env, root, ctx):
        text = env.get_template(tpl_path).render(ctx)
        if not text.strip():
            continue
        doc_text = text if "\njobs:" in text else f"jobs:\n{text}"
        parsed = yaml.safe_load(doc_text) or {}
        for job_id, job in (parsed.get("jobs") or {}).items():
            if not isinstance(job, dict):
                continue
            for step in job.get("steps") or []:
                if not isinstance(step, dict):
                    continue
                uses = str(step.get("uses", ""))
                if uses.endswith("/.github/actions/setup"):
                    raw_tools = str((step.get("with") or {}).get("tools", ""))
                    for tok in _tools_tokens(raw_tools):
                        calls.append((tpl_path, job_id, tok))
                if "run" in step:
                    for tok in _mise_install_tokens(str(step["run"])):
                        calls.append((tpl_path, job_id, tok))
    return calls


def _tool_required_hosts(tool_key: str) -> set[str]:
    """Map every mise tool key/backend to the network hosts it needs at install time."""
    if tool_key == "node":
        return {"nodejs.org"}
    if tool_key == "zig":
        return {"ziglang.org"}
    if tool_key.startswith("npm:"):
        return {"nodejs.org", "registry.npmjs.org"}
    if tool_key.startswith("pypi:"):
        return {"pypi.org", "files.pythonhosted.org"}
    if tool_key.startswith(("github:", "aqua:")):
        return set(_GITHUB_HOSTS)
    if tool_key in _BARE_MISE_TOOLS:
        return set(_GITHUB_HOSTS) | {"mise-versions.jdx.dev"}
    raise AssertionError(
        f"Unmapped mise tool backend/name {tool_key!r}; "
        "map its hosts in _tool_required_hosts"
    )


def _blocking_job_domains(job: dict[str, Any]) -> set[str] | None:
    """Return allowed-domains when a job uses bullfrog egress-policy: block."""
    for step in job.get("steps") or []:
        if not isinstance(step, dict):
            continue
        uses = str(step.get("uses", ""))
        with_cfg = step.get("with") or {}
        if (
            uses.startswith("bullfrogsec/bullfrog@")
            and with_cfg.get("egress-policy") == "block"
        ):
            return set(str(with_cfg.get("allowed-domains", "")).split())
    return None


def _assert_blocking_job_hosts(
    env: jinja2.Environment, root: Path, ctx: dict[str, Any], declared: set[str]
) -> None:
    """Verify every egress-blocking job covers hosts for its setup/mise steps."""
    for tpl_path in _workflow_templates(env, root, ctx):
        text = env.get_template(tpl_path).render(ctx)
        if not text.strip():
            continue
        doc_text = text if "\njobs:" in text else f"jobs:\n{text}"
        parsed = yaml.safe_load(doc_text) or {}
        for job_id, job in (parsed.get("jobs") or {}).items():
            if not isinstance(job, dict):
                continue
            block_domains = _blocking_job_domains(job)
            if block_domains is None:
                continue
            for step in job.get("steps") or []:
                if not isinstance(step, dict):
                    continue
                uses = str(step.get("uses", ""))
                if uses.endswith("/.github/actions/setup"):
                    raw_tools = str((step.get("with") or {}).get("tools", ""))
                    keys = (
                        _tools_tokens(raw_tools)
                        if raw_tools.strip()
                        else sorted(declared)
                    )
                    for key in keys:
                        required = _tool_required_hosts(key)
                        assert required <= block_domains, (
                            f"{tpl_path}:{job_id}: {key!r} needs "
                            f"{sorted(required - block_domains)}"
                        )
                if "run" in step:
                    for key in _mise_install_tokens(str(step["run"])):
                        required = _tool_required_hosts(key)
                        assert required <= block_domains, (
                            f"{tpl_path}:{job_id}: mise install {key!r} "
                            f"needs {sorted(required - block_domains)}"
                        )


def _all_size_configs() -> list[dict[str, Any]]:
    """Representative render contexts covering every size, primary, and core-only."""
    return [
        _render_context(
            [
                "python",
                "rust",
                "web",
                "oci",
                "api",
                "db",
                "cli",
                "python-ext",
                "wasm",
                "contract",
                "desktop",
                "notebooks",
                "docs",
            ],
            size="polyglot",
            primary="python",
            fuzzing=True,
            agent_workflows_on=True,
            python_enabled=True,
        ),
        _render_context(
            ["rust", "oci", "cli", "docs"],
            size="polyglot",
            primary="rust",
            fuzzing=True,
            agent_workflows_on=False,
            python_enabled=False,
        ),
        _render_context(
            ["docs"],
            size="general",
            primary="python",
            fuzzing=False,
            agent_workflows_on=True,
            python_enabled=False,
        ),
        _render_context(
            [],
            size="general",
            primary="python",
            pages=False,
            fuzzing=False,
            agent_workflows_on=False,
            python_enabled=False,
        ),
        _render_context(
            ["docs", "python", "oci"],
            size="python",
            primary="python",
            fuzzing=False,
            agent_workflows_on=True,
            python_enabled=True,
        ),
        _render_context(
            ["docs", "rust", "oci"],
            size="rust",
            primary="rust",
            fuzzing=False,
            agent_workflows_on=False,
            python_enabled=False,
        ),
        _render_context(
            ["docs", "web", "oci"],
            size="web",
            primary="web",
            fuzzing=False,
            agent_workflows_on=False,
            python_enabled=False,
        ),
    ]


class TestCiToolAndHostParity:
    """Static parity between CI setup(tools=...), tools.toml, and Bullfrog hosts."""

    @pytest.mark.sanity
    def test_ci_setup_tools_exist_in_tools_toml(self) -> None:
        """Every setup/mise-install tool token exists in tools.toml and conf.d."""
        root = Path(__file__).resolve().parents[2]
        env = _jinja_env()
        for ctx in _all_size_configs():
            declared = _declared_tools(env, root, ctx)
            assert _conf_d_tools(env, root, ctx) == declared
            for tpl_path, job_id, tok in _setup_tool_invocations(env, root, ctx):
                assert tok in declared, (
                    f"{tpl_path}:{job_id}: {tok!r} missing from {sorted(declared)}"
                )

    @pytest.mark.sanity
    def test_setup_endpoints_cover_block_tool_hosts(self) -> None:
        """Bullfrog setup_endpoints and blocking jobs cover every declared tool host."""
        root = Path(__file__).resolve().parents[2]
        env = _jinja_env()
        probe = env.from_string(
            "{% import 'includes/ci.jinja' as ci with context %}"
            "{{ (ci.base_endpoints + ci.setup_endpoints) | tojson }}"
        )
        for ctx in _all_size_configs():
            endpoints = set(json.loads(probe.render(ctx)))
            declared = _declared_tools(env, root, ctx)
            for tok in sorted(declared):
                required = _tool_required_hosts(tok)
                assert required <= endpoints, (
                    f"{tok!r} requires {sorted(required - endpoints)} outside "
                    f"base+setup endpoints for size={ctx['size']}"
                )
            if "node" in declared or any(t.startswith("npm:") for t in declared):
                assert {"nodejs.org", "registry.npmjs.org"} <= endpoints
                if "oci" in ctx["enabled_blocks"]:
                    assert {"nodejs.org", "registry.npmjs.org"} <= set(
                        blocks.block_info("oci")["hosts"]
                    )
            if "zig" in declared:
                assert "ziglang.org" in endpoints
                if "cli" in ctx["enabled_blocks"]:
                    assert "ziglang.org" in blocks.block_info("cli")["hosts"]

            # Every egress-blocking job calling setup or mise install must allow
            # every host required by the tools that step installs.
            _assert_blocking_job_hosts(env, root, ctx, declared)


class TestGhAwPin:
    """Test suite for the gh-aw pin that agents:compile falls back to offline."""

    @pytest.mark.regression
    def test_compile_pair_matches_the_tool_pin(self) -> None:
        """agents:compile's offline pair names the gh-aw version core pins."""
        root = Path(__file__).resolve().parents[2]
        tools = (root / "blocks/core/tools.toml.jinja").read_text(encoding="utf-8")
        pinned = re.search(r'"github:github/gh-aw" = \{ version = "([^"]+)"', tools)
        task = root / "template/.config/mise/tasks/agents/compile.jinja"
        compile_task = task.read_text(encoding="utf-8")
        pair = re.search(r'^pinned_version="v([^"]+)"$', compile_task, re.MULTILINE)
        sha = re.search(r'^pinned_sha="([0-9a-f]{40})"$', compile_task, re.MULTILINE)
        assert pinned is not None
        assert pair is not None
        assert sha is not None
        assert pair.group(1) == pinned.group(1)
