"""Name derivation and availability warnings (A4.5)."""

from __future__ import annotations

import os
import re
import urllib.error
import urllib.request
from typing import Any

from jinja2.ext import Extension

SLUG_RE = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
PACKAGE_RE = re.compile(r"^[a-z_][a-z0-9_]*$")
NPM_SCOPE_RE = re.compile(r"^@[a-z0-9][a-z0-9._~-]*$")
TIMEOUT_SECONDS = 3


def slugify(text: str) -> str:
    """``My Project!`` -> ``my-project``."""
    slug = re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")
    return re.sub(r"^[0-9-]+", "", slug)


def package_name(slug: str) -> str:
    """Python import name: ``my-project`` -> ``my_project``."""
    return slugify(slug).replace("-", "_")


def crate_name(slug: str) -> str:
    return slugify(slug)


def npm_name(slug: str, scope: str) -> str:
    return f"{scope}/{slugify(slug)}"


def slug_error(value: str) -> str:
    if SLUG_RE.match(str(value)):
        return ""
    return "use lowercase letters, digits and single hyphens, starting with a letter"


def package_error(value: str) -> str:
    if PACKAGE_RE.match(str(value)):
        return ""
    return "use a valid Python import name: lowercase letters, digits and underscores"


def npm_scope_error(value: str) -> str:
    if NPM_SCOPE_RE.match(str(value)):
        return ""
    return "use an npm scope such as @owner"


REGISTRY_URLS = {
    "pypi": "https://pypi.org/pypi/{name}/json",
    "crates": "https://crates.io/api/v1/crates/{name}",
    "npm": "https://registry.npmjs.org/{name}",
}


def _taken(url: str) -> bool | None:
    request = urllib.request.Request(url, headers={"User-Agent": "template-name-check"})  # noqa: S310
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS):  # noqa: S310
            return True
    except urllib.error.HTTPError as err:
        return False if err.code == 404 else None
    except (urllib.error.URLError, TimeoutError, OSError):
        return None


def name_warnings(names: dict[str, str]) -> list[str]:
    """Warn about registry names already taken. Never fatal; skipped when offline.

    Set ``TEMPLATE_OFFLINE=1`` to skip the network entirely.
    """
    if os.environ.get("TEMPLATE_OFFLINE"):
        return []
    warnings: list[str] = []
    for registry, name in names.items():
        url = REGISTRY_URLS.get(registry)
        if url and _taken(url.format(name=name)):
            warnings.append(f"{registry}: {name} is already taken")
    return warnings


class NamesExtension(Extension):
    def __init__(self, environment: Any) -> None:
        super().__init__(environment)
        environment.filters.update(
            slugify=slugify,
            package_name=package_name,
            crate_name=crate_name,
            npm_name=npm_name,
        )
        environment.globals.update(
            slug_error=slug_error,
            package_error=package_error,
            npm_scope_error=npm_scope_error,
            name_warnings=name_warnings,
        )
