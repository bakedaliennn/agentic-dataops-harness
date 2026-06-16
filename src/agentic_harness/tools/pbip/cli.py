"""CLI: print a catalog for a Power BI ``.pbip`` project.

    pbip-catalog path/to/Project.pbip
    pbip-catalog path/to/Project.pbip --format json
"""

from __future__ import annotations

import argparse
import json

from agentic_harness.tools.pbip.extractor import extract


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="pbip-catalog",
        description="Extract a catalog (tables, columns, measures, relationships) from a .pbip.",
    )
    parser.add_argument("project", help="Path to a .pbip file or project folder.")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    args = parser.parse_args(argv)

    catalog = extract(args.project)
    if args.format == "markdown":
        print(catalog.to_markdown())
    else:
        frames = catalog.to_polars()
        print(json.dumps({k: v.to_dicts() for k, v in frames.items()}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
