"""Command line entry point: ``python -m sitegen``."""

from __future__ import annotations

import argparse
import os
import time
from pathlib import Path

from sitegen.build import build
from sitegen.config import DEFAULT_OUT_DIR, ROOT


def main() -> None:
    parser = argparse.ArgumentParser(prog="sitegen", description="Build the static site.")
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help="output directory (default: dist)",
    )
    args = parser.parse_args()

    out_dir = args.out.resolve()
    if out_dir == ROOT or out_dir in ROOT.parents:
        parser.error(f"refusing to build into {out_dir}: it contains this project")

    started = time.perf_counter()
    count = build(out_dir, tile_key=os.environ.get("CARTO_API_KEY", ""))
    print(f"Built {count} pages into {out_dir} in {time.perf_counter() - started:.1f}s")


if __name__ == "__main__":
    main()
