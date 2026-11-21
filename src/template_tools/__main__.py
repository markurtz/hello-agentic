"""Command line entry point: ``uv run template-tools <command>``."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from template_tools import render


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="template-tools", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_render = sub.add_parser("render", help="Render a showcase from the working tree")
    p_render.add_argument("showcase", nargs="?", default="general")
    p_render.add_argument("--dest", default=None, help="Output folder (default .renders/<name>)")
    p_render.add_argument("--skip-tasks", action="store_true", help="Skip post-render tasks")

    args = parser.parse_args(argv)
    if args.command == "render":
        dest = render.render_showcase(args.showcase, dest=args.dest, skip_tasks=args.skip_tasks)
        sys.stdout.write(f"rendered {args.showcase} into {dest}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
