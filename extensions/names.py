# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/template project

"""
Name derivation, validation and registry availability warnings (A4.5).

The ``slug``, ``package_name`` and ``npm_scope`` questions derive their defaults
and run their validators through these helpers. Availability checks look the
derived names up on PyPI, crates.io and npm and only ever warn: they are skipped
when offline, on any network error, or when ``TEMPLATE_OFFLINE`` is set.

Example:
    .. code-block:: python

        from extensions.names import package_name, slugify

        assert slugify("Text Stats!") == "text-stats"
        assert package_name("text-stats") == "text_stats"
"""

from __future__ import annotations

import keyword
import os
import re
import urllib.error
import urllib.request
from typing import Annotated, Any

from jinja2.ext import Extension

__all__ = [
    "ACCESS_KEYS",
    "EMAIL_PATTERN",
    "HANDLE_PATTERN",
    "LOGIN_PATTERN",
    "MAX_RELEASE_REVIEWERS",
    "NPM_SCOPE_PATTERN",
    "PACKAGE_PATTERN",
    "REGISTRY_URLS",
    "REPO_NAME_PATTERN",
    "SLUG_PATTERN",
    "TEXT_FORBIDDEN",
    "TIMEOUT_SECONDS",
    "NamesExtension",
    "crate_name",
    "email_error",
    "handle_error",
    "maintainers_error",
    "name_warnings",
    "npm_name",
    "npm_scope_error",
    "owner_error",
    "package_error",
    "package_name",
    "registry_names",
    "repo_name_error",
    "slug_error",
    "slugify",
    "text_error",
]

ACCESS_KEYS: Annotated[
    frozenset[str],
    "Valid sensitive access keys for maintainers.",
] = frozenset({"admin", "release", "secrets"})
MAX_RELEASE_REVIEWERS: Annotated[
    int,
    "GitHub deployment environment reviewer cap.",
] = 6

REPO_NAME_PATTERN: Annotated[
    re.Pattern[str],
    "Legal GitHub repository names.",
] = re.compile(r"^[A-Za-z0-9._-]{1,100}$")
SLUG_PATTERN: Annotated[
    re.Pattern[str],
    "Repo slug: lowercase words of letters and digits joined by single hyphens.",
] = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
PACKAGE_PATTERN: Annotated[
    re.Pattern[str],
    "Python import name: lowercase letters, digits and underscores.",
] = re.compile(r"^[a-z_][a-z0-9_]*$")
NPM_SCOPE_PATTERN: Annotated[
    re.Pattern[str],
    "npm scope such as @owner.",
] = re.compile(r"^@[a-z0-9][a-z0-9._~-]*$")
HANDLE_PATTERN: Annotated[
    re.Pattern[str],
    "A GitHub user login, or an organization's team as org/team.",
] = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})(?:/[A-Za-z0-9][A-Za-z0-9_.-]*)?")
LOGIN_PATTERN: Annotated[
    re.Pattern[str],
    "A GitHub user or organization login: up to 39 letters, digits and single "
    "inner hyphens.",
] = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}")
TEXT_FORBIDDEN: Annotated[
    tuple[str, ...],
    "Substrings a free-text answer may not hold: line breaks split TOML, YAML and "
    "Markdown lines, --> ends the HTML comments it lands in, and Jinja markers would "
    "render. Quotes and backslashes are fine: every template escapes them.",
] = ("\n", "\r", "-->", "{{", "{%")
EMAIL_PATTERN: Annotated[
    re.Pattern[str],
    "A plausible email address: one @, no spaces, a dot in the domain.",
] = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
REGISTRY_URLS: Annotated[
    dict[str, str],
    "Lookup URL per registry; a 200 response means the name is taken.",
] = {
    "pypi": "https://pypi.org/pypi/{name}/json",
    "crates": "https://crates.io/api/v1/crates/{name}",
    "npm": "https://registry.npmjs.org/{name}",
}
TIMEOUT_SECONDS: Annotated[
    float,
    "Per-request timeout for availability checks, kept short so renders stay fast.",
] = 3.0


class NamesExtension(Extension):
    """
    Add the name helpers as Jinja filters and globals.

    Filters: ``slugify``, ``package_name``, ``crate_name`` and ``npm_name``.
    Globals: ``slug_error``, ``repo_name_error``, ``package_error``,
    ``npm_scope_error``, ``email_error``, ``handle_error``, ``maintainers_error``,
    ``owner_error``, ``text_error``, ``name_warnings`` and ``registry_names``.
    """

    def __init__(self, environment: Any) -> None:
        super().__init__(environment)
        environment.filters.update(
            crate_name=crate_name,
            npm_name=npm_name,
            package_name=package_name,
            slugify=slugify,
        )
        environment.globals.update(
            email_error=email_error,
            handle_error=handle_error,
            maintainers_error=maintainers_error,
            name_warnings=name_warnings,
            registry_names=registry_names,
            npm_scope_error=npm_scope_error,
            owner_error=owner_error,
            text_error=text_error,
            package_error=package_error,
            slug_error=slug_error,
            repo_name_error=repo_name_error,
        )


def slugify(text: str) -> str:
    """
    Turn free text into a repo slug.

    :param text: Any text, such as the project name.
    :returns: Lowercase words joined by hyphens, with leading digits removed.
    """
    slug = re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")
    return re.sub(r"^[0-9-]+", "", slug)


def package_name(slug: str) -> str:
    """
    Derive the Python import name from a slug.

    :param slug: Repo slug or free text.
    :returns: The slug with hyphens replaced by underscores.
    """
    return slugify(slug).replace("-", "_")


def crate_name(slug: str) -> str:
    """
    Derive the crates.io name from a slug.

    :param slug: Repo slug or free text.
    :returns: The normalized slug; crates.io accepts hyphens.
    """
    return slugify(slug)


def npm_name(slug: str, scope: str) -> str:
    """
    Derive a scoped npm package name.

    :param slug: Repo slug or free text.
    :param scope: npm scope, such as ``@markurtz``.
    :returns: ``<scope>/<slug>``.
    """
    return f"{scope}/{slugify(slug)}"


def slug_error(value: str) -> str:
    """
    Validate a slug answer.

    :param value: The answer.
    :returns: An empty string when valid, otherwise the validator message.
    """
    if SLUG_PATTERN.match(str(value)):
        return ""
    return "use lowercase letters, digits and single hyphens, starting with a letter"


def repo_name_error(value: str) -> str:
    """
    Validate a GitHub repository name answer.

    GitHub allows letters, digits, hyphens, underscores and dots, up to 100
    characters; ``.`` and ``..`` are reserved.

    :param value: The answer.
    :returns: An empty string when valid, otherwise the validator message.
    """
    text = str(value)
    if REPO_NAME_PATTERN.match(text) and text not in {".", ".."}:
        return ""
    return "use letters, digits, '-', '_' or '.', at most 100 characters"


def package_error(value: str) -> str:
    """
    Validate a Python package name answer.

    :param value: The answer.
    :returns: An empty string when valid, otherwise the validator message.
    """
    text = str(value)
    if keyword.iskeyword(text) or keyword.issoftkeyword(text):
        return f"{text} is a Python keyword; pick another import name"
    if PACKAGE_PATTERN.match(text):
        return ""
    return "use a valid Python import name: lowercase letters, digits and underscores"


def npm_scope_error(value: str) -> str:
    """
    Validate an npm scope answer.

    :param value: The answer.
    :returns: An empty string when valid, otherwise the validator message.
    """
    if NPM_SCOPE_PATTERN.match(str(value)):
        return ""
    return "use an npm scope such as @owner"


def email_error(value: str) -> str:
    """
    Validate an optional email answer.

    :param value: The answer; empty means no email.
    :returns: An empty string when empty or valid, otherwise the validator message.
    """
    text = str(value or "").strip()
    if not text or EMAIL_PATTERN.match(text):
        return ""
    return "use an address such as name@example.com, or leave it empty"


def handle_error(value: str) -> str:
    """
    Validate a maintainer answer: a GitHub user login or ``org/team``.

    An organization login alone cannot own code or approve deployments, so
    an organization names one of its teams.

    :param value: The answer, without a leading ``@``.
    :returns: An empty string when valid, otherwise the validator message.
    """
    text = str(value or "").strip()
    if HANDLE_PATTERN.fullmatch(text):
        return ""
    return "use a GitHub login such as octocat, or org/team for an organization's team"


def maintainers_error(value: object) -> str:
    """
    Validate the maintainers answer: a non-empty list of maintainer mappings.

    Each entry needs a ``name`` and a unique ``github`` handle (a login, or
    ``org/team``); ``areas``, ``access``, and ``affiliation`` are optional, with
    valid access keys and at most :data:`MAX_RELEASE_REVIEWERS` release approvers.

    :param value: The parsed YAML answer.
    :returns: An empty string when valid, otherwise the validator message.
    """
    if not isinstance(value, list) or not value:
        return "list at least one maintainer: [{name: ..., github: ...}]"
    seen: set[str] = set()
    release_count = 0
    for index, entry in enumerate(value, 1):
        if problem := _single_maintainer_error(entry, index, seen):
            return problem
        if isinstance(entry, dict) and "release" in entry.get("access", []):
            release_count += 1
    if release_count > MAX_RELEASE_REVIEWERS:
        return (
            f"at most {MAX_RELEASE_REVIEWERS} maintainers may hold release access"
            " (GitHub environment limit)"
        )
    return ""


def _single_maintainer_error(entry: object, index: int, seen: set[str]) -> str:
    """Validate one maintainer mapping and update seen lowercase handles."""
    if not isinstance(entry, dict):
        return f"maintainer {index} must be a mapping with name and github"
    if not str(entry.get("name") or "").strip():
        return f"maintainer {index} needs a name"
    github = str(entry.get("github") or "").strip().lstrip("@")
    lowered = github.lower()
    if problem := handle_error(github):
        return f"maintainer {index}: {problem}"
    if lowered in seen:
        return f"maintainer {index}: duplicate github handle {github!r}"
    seen.add(lowered)
    return (
        _areas_error(entry, index)
        or _access_error(entry.get("access", []), index)
        or _affiliation_error(entry.get("affiliation"), index)
    )


def _access_error(access: object, index: int) -> str:
    """Validate optional ``access`` list on one maintainer mapping."""
    if not isinstance(access, list) or not all(isinstance(i, str) for i in access):
        return f"maintainer {index}: access must be a list of strings"
    bad = [item for item in access if item not in ACCESS_KEYS]
    if bad:
        keys = ", ".join(sorted(ACCESS_KEYS))
        return f"maintainer {index}: unknown access {bad[0]!r} (use {keys})"
    return ""


def _areas_error(entry: dict[str, Any], index: int) -> str:
    """Validate optional ``areas`` list on one maintainer mapping."""
    if "areas" not in entry:
        return ""
    areas = entry["areas"]
    if (
        not isinstance(areas, list)
        or not areas
        or not all(isinstance(item, str) and item.strip() for item in areas)
    ):
        return f"maintainer {index}: areas must be a non-empty list of strings"
    return ""


def _affiliation_error(affiliation: object, index: int) -> str:
    """Validate optional ``affiliation`` string on one maintainer mapping."""
    if affiliation is None:
        return ""
    if not isinstance(affiliation, str):
        return f"maintainer {index}: affiliation must be a string"
    if aff_problem := text_error(affiliation):
        return f"maintainer {index}: affiliation {aff_problem}"
    return ""


def owner_error(value: str) -> str:
    """
    Validate an owner answer: a GitHub user or organization login.

    :param value: The answer.
    :returns: An empty string when valid, otherwise the validator message.
    """
    if LOGIN_PATTERN.fullmatch(str(value or "").strip()):
        return ""
    return "use a GitHub user or organization login, such as octocat"


def text_error(value: str, *, required: bool = False) -> str:
    """
    Validate a one-line free-text answer such as the project name.

    :param value: The answer.
    :param required: True when an empty answer is an error.
    :returns: An empty string when valid, otherwise the validator message.
    """
    text = str(value or "")
    if required and not text.strip():
        return "an answer is required"
    if any(part in text for part in TEXT_FORBIDDEN):
        return "use one line without --> or Jinja markers ({{ or {%)"
    return ""


def name_warnings(names: dict[str, str]) -> list[str]:
    """
    Warn about registry names that are already taken. Never fatal.

    :param names: Name to check per registry key (``pypi``, ``crates``, ``npm``).
    :returns: One message per taken name; empty when offline, on any network
        error, or when ``TEMPLATE_OFFLINE`` is set.
    """
    if os.environ.get("TEMPLATE_OFFLINE"):
        return []
    warnings: list[str] = []
    for registry, name in names.items():
        url = REGISTRY_URLS.get(registry)
        if url and _is_taken(url.format(name=name)):
            warnings.append(f"{registry}: {name} is already taken")
    return warnings


def registry_names(
    registries: list[str] | None, slug: str, npm_scope: str = ""
) -> dict[str, str]:
    """
    Map each chosen publish registry to the name the repo would publish under.

    :param registries: The ``registries`` answer (``pypi``, ``crates``, ``npm``, ...).
    :param slug: The repo slug.
    :param npm_scope: The npm scope, used for the npm package name.
    :returns: Registry key to package name, for :func:`name_warnings`. Registries
        without a name lookup (such as ``ghcr``) are left out.
    """
    names = {
        "pypi": slug,
        "crates": crate_name(slug),
        "npm": npm_name(slug, npm_scope) if npm_scope else slug,
    }
    return {key: names[key] for key in registries or () if key in names}


def _is_taken(url: str) -> bool | None:
    """
    Look a name up on a registry.

    :param url: The registry lookup URL for one name.
    :returns: ``True`` if taken, ``False`` if free, ``None`` if unknown.
    """
    request = urllib.request.Request(  # noqa: S310 - fixed https registry URLs only
        url, headers={"User-Agent": "template-name-check"}
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS):  # noqa: S310
            return True
    except urllib.error.HTTPError as error:
        return False if error.code == 404 else None  # noqa: PLR2004 - HTTP Not Found
    except (urllib.error.URLError, TimeoutError, OSError):
        return None
