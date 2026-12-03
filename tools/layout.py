"""Read each container's desktop layout from the live site's stylesheets.

Elementor writes one stylesheet per page, with a rule per container that says
whether its children sit in a row, a column or a grid. This collects those
rules into ``content/layout.json``, keyed by container id::

    {"b13de06": {"dir": "row"}, "5d0a1c2": {"grid": 3}}

Only rules outside media queries count: they are the desktop layout.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from tools import CONTENT_DIR, SNAPSHOT_DIR

AT_RULES = ("@media", "@supports", "@container")
RULE = re.compile(r"([^{}]+)\{([^{}]*)\}")
ELEMENT_ID = re.compile(r"\.elementor-element-([0-9a-f]{6,8})\b")
DIRECTION = re.compile(r"--flex-direction:(row|column)")
GRID_COLUMNS = re.compile(r"--e-con-grid-template-columns:repeat\((\d+)")


def strip_at_rules(css: str) -> str:
    """Remove every ``@media``, ``@supports`` and ``@container`` block."""
    kept = []
    position = 0
    while position < len(css):
        if css.startswith(AT_RULES, position):
            position = _end_of_block(css, position)
        else:
            kept.append(css[position])
            position += 1
    return "".join(kept)


def _end_of_block(css: str, start: int) -> int:
    """The index just past the block that opens at or after ``start``."""
    position = css.index("{", start) + 1
    depth = 1
    while depth and position < len(css):
        if css[position] == "{":
            depth += 1
        elif css[position] == "}":
            depth -= 1
        position += 1
    return position


def read_layout(css: str) -> dict:
    """Map container ids to their layout in one stylesheet."""
    layout: dict = {}
    for selector, body in RULE.findall(strip_at_rules(css)):
        direction = DIRECTION.search(body)
        grid = GRID_COLUMNS.search(body)
        for element_id in ELEMENT_ID.findall(selector):
            if direction and ":hover" not in selector:
                layout.setdefault(element_id, {})["dir"] = direction.group(1)
            if grid:
                layout.setdefault(element_id, {})["grid"] = int(grid.group(1))
    return layout


def read_all(css_dir: Path) -> dict:
    layout: dict = {}
    for stylesheet in sorted(css_dir.glob("*.css")):
        css = stylesheet.read_text(encoding="utf-8", errors="ignore")
        for element_id, rules in read_layout(css).items():
            layout.setdefault(element_id, {}).update(rules)
    return layout


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--snapshot", type=Path, default=SNAPSHOT_DIR)
    parser.add_argument("--out", type=Path, default=CONTENT_DIR)
    args = parser.parse_args()

    layout = read_all(args.snapshot / "css")
    (args.out / "layout.json").write_text(
        json.dumps(layout, sort_keys=True, separators=(",", ":")), encoding="utf-8"
    )
    rows = sum(1 for rules in layout.values() if rules.get("dir") == "row")
    grids = sum(1 for rules in layout.values() if "grid" in rules)
    print(f"{len(layout)} containers: {rows} rows, {grids} grids")


if __name__ == "__main__":
    main()
