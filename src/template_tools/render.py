"""Render showcases from the generator's working tree."""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHOWCASES = ROOT / "showcases"
RENDERS = ROOT / ".renders"


def showcase_answers(name: str) -> Path:
    path = SHOWCASES / f"{name}.yml"
    if not path.is_file():
        known = ", ".join(sorted(p.stem for p in SHOWCASES.glob("*.yml"))) or "none"
        msg = f"unknown showcase {name!r} (known: {known})"
        raise FileNotFoundError(msg)
    return path


def render_showcase(
    name: str,
    *,
    dest: str | Path | None = None,
    vcs_ref: str = "HEAD",
    src: str | Path = ROOT,
    skip_tasks: bool = False,
) -> Path:
    """Render ``showcases/<name>.yml`` into ``dest`` with copier and return the folder."""
    import yaml  # noqa: PLC0415 - keeps CLI start fast
    from copier import run_copy  # noqa: PLC0415

    out = Path(dest) if dest else RENDERS / name
    if out.exists():
        shutil.rmtree(out)
    run_copy(
        str(src),
        out,
        data=yaml.safe_load(showcase_answers(name).read_text(encoding="utf-8")),
        vcs_ref=vcs_ref,
        defaults=True,
        unsafe=True,
        quiet=True,
        skip_tasks=skip_tasks,
    )
    return out
