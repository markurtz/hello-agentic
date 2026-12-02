# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""Integration tests: OCI Dockerfile, .dockerignore, compose, and env alignment."""

from __future__ import annotations

import json
import re
import shlex
from pathlib import Path
from typing import Any

import pytest
import yaml

from hello_agentic.render import EXAMPLES_DIR, render_example

pytestmark = pytest.mark.integration

REPO_ROOT = EXAMPLES_DIR.parent

TARGETED_CASES: dict[str, tuple[str, dict[str, Any]]] = {
    "api-no-db": (
        "polyglot",
        {"blocks": ["python", "api", "oci"], "registries": ["ghcr"]},
    ),
    "polyglot-service": (
        "polyglot",
        {
            "blocks": ["docs", "python", "api", "db", "notebooks", "oci"],
            "registries": ["ghcr"],
        },
    ),
    "api-special-chars": (
        "polyglot",
        {
            "project_name": "Mark's Api & Co <v1>",
            "description": "Fast API & tools 🚀 for Zürich",
            "blocks": ["python", "api", "db", "oci"],
            "registries": ["ghcr"],
        },
    ),
    "web-api-db-oci": (
        "polyglot",
        {
            "primary": "web",
            "blocks": ["docs", "web", "python", "api", "db", "oci"],
            "registries": ["ghcr"],
        },
    ),
}

_COPY_OR_ADD_RE = re.compile(r"^(COPY|ADD)\s+(.+)$", re.IGNORECASE)
_RUN_RE = re.compile(r"^RUN\s+(.+)$", re.IGNORECASE)
_MOUNT_RE = re.compile(r"--mount=(\S+)")
_WHL_RE = re.compile(r"/dist/([^\s;]+?\.whl)")
_VAR_RE = re.compile(r'"?\$[A-Za-z_][A-Za-z0-9_]*"?')
_ENV_KEY_VAR = re.compile(r"^\s*(?:#\s*)?([A-Z][A-Z0-9_]*)=(.*)$")

_EXPECTED_DB_CAPS = ["CHOWN", "DAC_OVERRIDE", "FOWNER", "SETGID", "SETUID"]


@pytest.fixture(scope="module", params=list(TARGETED_CASES))
def targeted_oci_render(
    request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory
) -> Path:
    """Render targeted OCI combinations not covered by the pairwise matrix."""
    name = str(request.param)
    base, overrides = TARGETED_CASES[name]
    destination = tmp_path_factory.mktemp("oci_targeted") / name
    return render_example(
        base,
        destination=destination,
        skip_tasks=True,
        overrides=overrides,
    )


def _logical_instructions(dockerfile: Path) -> list[str]:
    """Parse a Dockerfile into logical instructions, joining line continuations."""
    instructions: list[str] = []
    current: list[str] = []
    for raw in dockerfile.read_text(encoding="utf-8").splitlines():
        stripped = raw.strip()
        if not current and (not stripped or stripped.startswith("#")):
            continue
        if current and stripped.startswith("#"):
            continue
        if raw.rstrip().endswith("\\"):
            current.append(raw.rstrip()[:-1].strip())
        else:
            current.append(stripped)
            joined = " ".join(part for part in current if part)
            if joined:
                instructions.append(joined)
            current = []
    if current:
        instructions.append(" ".join(part for part in current if part))
    return instructions


def _parse_copy_add_tokens(rest: str) -> list[str]:
    """Split COPY/ADD arguments from either JSON-array or shell syntax."""
    if rest.lstrip().startswith("["):
        loaded = json.loads(rest)
        return [str(item) for item in loaded]
    return shlex.split(rest)


def _copy_add_sources(instruction: str) -> list[str]:
    """Extract build-context source paths from a COPY or ADD instruction."""
    match = _COPY_OR_ADD_RE.match(instruction)
    if match is None:
        return []
    op = match.group(1).upper()
    rest = match.group(2).strip()
    tokens: list[str] = []
    while rest.startswith("--"):
        flag, _, tail = rest.partition(" ")
        if flag.startswith("--from="):
            return []
        rest = tail.strip()
    tokens = _parse_copy_add_tokens(rest)
    if len(tokens) < 2:
        return []
    sources: list[str] = []
    for src in tokens[:-1]:
        if op == "ADD" and src.startswith(("http://", "https://")):
            continue
        sources.append(src.lstrip("./"))
    return sources


def _mount_bind_sources(instruction: str) -> list[str]:
    """Extract build-context source paths from RUN --mount=type=bind instructions."""
    if _RUN_RE.match(instruction) is None:
        return []
    sources: list[str] = []
    for spec in _MOUNT_RE.findall(instruction):
        pairs = dict(part.split("=", 1) for part in spec.split(",") if "=" in part)
        if pairs.get("type") != "bind" or "from" in pairs or "source" not in pairs:
            continue
        src = pairs["source"].lstrip("./")
        if src == "dist":
            wheels = _WHL_RE.findall(instruction)
            if wheels:
                for raw_whl in wheels:
                    clean = _VAR_RE.sub("x86_64", raw_whl).replace("*", "0")
                    clean = clean.strip("\"'")
                    sources.append(f"dist/{clean}")
            else:
                sources.append("dist/example-0.whl")
        else:
            sources.append(src)
    return sources


def _expand_context_paths(dockerfile: Path, rendered: Path) -> list[str]:
    """Collect concrete relative paths read from the build context."""
    raw_sources: list[str] = []
    for instr in _logical_instructions(dockerfile):
        raw_sources.extend(_copy_add_sources(instr))
        raw_sources.extend(_mount_bind_sources(instr))
    paths: list[str] = []
    for src in raw_sources:
        cleaned = src.rstrip("/")
        candidate = rendered / cleaned
        if candidate.is_dir():
            files = [
                item.relative_to(rendered).as_posix()
                for item in sorted(candidate.rglob("*"))
                if item.is_file()
            ]
            assert files, f"Expected non-empty directory {cleaned} in {rendered}"
            paths.extend(files)
            paths.append(f"{cleaned}/versions/001.py")
        else:
            paths.append(cleaned)
    return list(dict.fromkeys(paths))


def _glob_to_regex(pattern: str) -> re.Pattern[str]:
    """Translate a Docker .dockerignore pattern into an anchored regex."""
    parts: list[str] = ["^"]
    idx = 0
    length = len(pattern)
    while idx < length:
        if pattern.startswith("**/", idx):
            parts.append("(?:.+/)?")
            idx += 3
        elif pattern.startswith("**", idx):
            parts.append(".*")
            idx += 2
        elif pattern[idx] == "*":
            parts.append("[^/]*")
            idx += 1
        elif pattern[idx] == "?":
            parts.append("[^/]")
            idx += 1
        else:
            parts.append(re.escape(pattern[idx]))
            idx += 1
    parts.append("(?:$|/)")
    return re.compile("".join(parts))


def _compile_dockerignore(dockerignore: Path) -> list[tuple[bool, re.Pattern[str]]]:
    """Compile .dockerignore rules in evaluation order (last match wins)."""
    rules: list[tuple[bool, re.Pattern[str]]] = []
    for raw in dockerignore.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        negated = line.startswith("!")
        pattern = (line[1:] if negated else line).lstrip("/")
        if pattern != "/":
            pattern = pattern.rstrip("/")
        rules.append((negated, _glob_to_regex(pattern)))
    return rules


def _is_ignored(rules: list[tuple[bool, re.Pattern[str]]], rel_path: str) -> bool:
    """Evaluate compiled .dockerignore rules sequentially on a relative path."""
    ignored = False
    for negated, regex in rules:
        if regex.match(rel_path) is not None:
            ignored = not negated
    return ignored


def _assert_oci_context_matches(root: Path) -> None:
    """Assert .dockerignore admits every Dockerfile input and blocks secrets."""
    dockerignore = root / ".dockerignore"
    rules = _compile_dockerignore(dockerignore)
    for rel in (".env", ".git/config", ".venv/bin/python"):
        assert _is_ignored(rules, rel), f"{rel} must be ignored in {root}"
    dockerfiles = [root / "Dockerfile"]
    api_dockerfile = root / "apps/api/Dockerfile"
    if api_dockerfile.is_file():
        dockerfiles.append(api_dockerfile)
    for dockerfile in dockerfiles:
        paths = _expand_context_paths(dockerfile, root)
        assert paths, f"No context paths extracted from {dockerfile}"
        for rel in paths:
            assert not _is_ignored(rules, rel), (
                f"{dockerfile.relative_to(root)} reads {rel}, "
                f"but {dockerignore.relative_to(root)} ignores it"
            )


def _assert_compose_deploy_valid(root: Path) -> None:
    """Verify compose.deploy.yaml key order, API_DOCS_ENABLED, and db restart."""
    deploy_path = root / "compose.deploy.yaml"
    if not deploy_path.is_file():
        return
    data = yaml.safe_load(deploy_path.read_text(encoding="utf-8"))
    services = data["services"]
    if "api" in services:
        api = services["api"]
        api_keys = list(api.keys())
        assert api_keys.index("environment") < api_keys.index("restart")
        assert api_keys.index("restart") < api_keys.index("pull_policy")
        assert api["environment"]["API_DOCS_ENABLED"] == "false"
        if "db" in services:
            assert "DATABASE_URL" in api["environment"]
        else:
            assert "DATABASE_URL" not in api["environment"]
    if "db" in services:
        assert services["db"]["restart"] == "unless-stopped"
    if "migrate" in services:
        mig_keys = list(services["migrate"].keys())
        assert mig_keys.index("environment") < mig_keys.index("pull_policy")


class TestDockerignoreParity:
    """Every path read from the build context by Dockerfiles passes .dockerignore."""

    @pytest.mark.regression
    def test_rendered_dockerfiles_match_dockerignore(self, rendered: Path) -> None:
        """All session renders with OCI allow every COPY and bind-mount source."""
        if not (rendered / "Dockerfile").is_file():
            pytest.skip("oci block is off for this render")
        _assert_oci_context_matches(rendered)

    @pytest.mark.regression
    def test_targeted_oci_combinations_match_dockerignore(
        self, targeted_oci_render: Path
    ) -> None:
        """Targeted api-no-db, polyglot-service, web-api-db, and special chars match."""
        _assert_oci_context_matches(targeted_oci_render)

    @pytest.mark.sanity
    def test_cst_matches_dockerfile_and_dockerignore(self, rendered: Path) -> None:
        """cst.yaml doc assertions match Dockerfile COPY and pass .dockerignore."""
        cst_path = rendered / ".config/cst.yaml"
        if not cst_path.is_file():
            pytest.skip("oci block is off for this render")
        cst = yaml.safe_load(cst_path.read_text(encoding="utf-8"))
        dockerfile = (rendered / "Dockerfile").read_text(encoding="utf-8")
        rules = _compile_dockerignore(rendered / ".dockerignore")
        doc_paths = [
            entry["path"]
            for entry in cst["fileExistenceTests"]
            if entry["shouldExist"] is True
            and entry["path"].startswith("/usr/share/doc/")
        ]
        assert len(doc_paths) == 2
        for doc_path in doc_paths:
            filename = Path(doc_path).name
            assert filename in {"LICENSE", "NOTICE"}
            assert not _is_ignored(rules, filename)
        assert re.search(r"COPY .*LICENSE NOTICE /usr/share/doc/", dockerfile)


class TestDockerfileHardening:
    """Dockerfiles validate Linux wheels, escape LABELs cleanly, and note digests."""

    @pytest.mark.regression
    def test_python_ext_wheel_install_checks_platform_without_fallback(
        self, rendered: Path
    ) -> None:
        """python-ext wheel install checks Linux arch and never swallows failures."""
        if not (rendered / "Dockerfile").is_file():
            pytest.skip("oci block is off for this render")
        if not (rendered / "crates/python-ext").is_dir():
            pytest.skip("python-ext block is off for this render")
        for rel in ("Dockerfile", "apps/api/Dockerfile"):
            path = rendered / rel
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8")
            assert "|| echo" not in text, f"{rel} must not swallow pip install errors"
            assert "uname -m" in text
            assert "manylinux_" in text
            assert "linux_" in text

    @pytest.mark.regression
    def test_dockerfile_labels_avoid_html_escapes(
        self, targeted_oci_render: Path
    ) -> None:
        """LABEL values use json_doc so apostrophes, <, >, & and UTF-8 stay literal."""
        if "Mark's Api & Co" not in (
            targeted_oci_render / ".copier-answers.yml"
        ).read_text(encoding="utf-8"):
            pytest.skip("only check special-chars render")
        for rel in ("Dockerfile", "apps/api/Dockerfile"):
            text = (targeted_oci_render / rel).read_text(encoding="utf-8")
            for escape in (r"\u0027", r"\u0026", r"\u003c", r"\u003e"):
                assert escape not in text
            assert (
                "Fast API & tools 🚀 for Zürich" in text
                or "Mark's Api & Co <v1>" in text
            )

    @pytest.mark.sanity
    def test_dockerfiles_document_digest_pinning(self, rendered: Path) -> None:
        """Dockerfiles document Renovate pinDigests and manual @sha256: pinning."""
        if not (rendered / "Dockerfile").is_file():
            pytest.skip("oci block is off for this render")
        for rel in ("Dockerfile", "apps/api/Dockerfile"):
            path = rendered / rel
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8")
            assert "pinDigests" in text
            assert "@sha256:" in text


class TestComposeAndEnvAlignment:
    """Compose files and .env.example stay aligned across OCI, API, DB, and examples."""

    @pytest.mark.regression
    def test_examples_compose_uses_local_oci_image_and_preserves_comment(
        self, rendered: Path
    ) -> None:
        """examples/compose.yaml uses oci:build's image and keeps comments safe."""
        compose_path = rendered / "examples/compose.yaml"
        if not compose_path.is_file():
            pytest.skip("served-text example compose is not rendered")
        answers = yaml.safe_load(
            (rendered / ".copier-answers.yml").read_text(encoding="utf-8")
        )
        repo_lower = str(answers["repo_name"]).lower()
        raw_text = compose_path.read_text(encoding="utf-8")
        data = yaml.safe_load(raw_text)
        assert (
            data["services"]["files"]["image"] == f"${{OCI_IMAGE:-{repo_lower}:local}}"
        )
        # No inline comment under services.files where `dclint --fix` would delete it.
        services_section = raw_text.split("\nservices:\n", 1)[1]
        assert "\n    #" not in services_section

    @pytest.mark.regression
    def test_compose_api_healthcheck_and_db_capabilities(self, rendered: Path) -> None:
        """compose.yaml api service defines stdlib healthcheck and db keeps 5 caps."""
        compose_path = rendered / "compose.yaml"
        if not compose_path.is_file():
            pytest.skip("oci block is off for this render")
        data = yaml.safe_load(compose_path.read_text(encoding="utf-8"))
        services = data["services"]
        if "api" in services:
            api = services["api"]
            hc = api["healthcheck"]
            assert hc["test"][:3] == ["CMD", "python", "-c"]
            assert "urllib.request" in hc["test"][3]
            assert "http://127.0.0.1:8000/health" in hc["test"][3]
            api_keys = list(api.keys())
            assert api_keys.index("ports") < api_keys.index("healthcheck")
            assert api_keys.index("healthcheck") < api_keys.index("cap_drop")
        if "db" in services:
            assert services["db"]["cap_add"] == _EXPECTED_DB_CAPS

    @pytest.mark.regression
    def test_compose_deploy_structure_rendered(self, rendered: Path) -> None:
        """compose.deploy.yaml orders environment first, disables docs, restarts db."""
        _assert_compose_deploy_valid(rendered)

    @pytest.mark.regression
    def test_compose_deploy_structure_targeted(self, targeted_oci_render: Path) -> None:
        """compose.deploy.yaml handles api-no-db and api+db combinations cleanly."""
        _assert_compose_deploy_valid(targeted_oci_render)

    @pytest.mark.regression
    def test_env_example_oci_and_db_keys_and_newlines(self, rendered: Path) -> None:
        """Rendered .env.example documents IMAGE_TAG, local-only DB URL, and pwd."""
        if not (rendered / "Dockerfile").is_file():
            pytest.skip("oci block is off for this render")
        env_text = (rendered / ".env.example").read_text(encoding="utf-8")
        keys = {
            match.group(1): match.group(2)
            for line in env_text.splitlines()
            if (match := _ENV_KEY_VAR.match(line)) is not None
        }
        assert keys.get("IMAGE_TAG") == "dev"
        if (rendered / "apps/api/migrations").is_dir():
            assert ":local-only@127.0.0.1:5432/" in keys.get("DATABASE_URL", "")
            assert "POSTGRES_PASSWORD" in keys
            assert keys["POSTGRES_PASSWORD"] == ""
            assert "URL-unsafe" in env_text
        for rel in ("blocks/oci/env.example.jinja", "blocks/db/env.example.jinja"):
            raw = (REPO_ROOT / rel).read_text(encoding="utf-8")
            assert raw.endswith("\n")
            assert not raw.endswith("\n\n")
