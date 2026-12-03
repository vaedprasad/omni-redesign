"""Loads the content snapshot."""

from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from sitegen.config import CONTENT_DIR, TEMPLATES_DIR


@dataclass(frozen=True)
class Content:
    pages: dict  # slug -> page (see tools/extract.py for the shape)
    layout: dict  # container id -> {"dir": "row" | "column", "grid": columns}
    branch_map: dict  # branch offices and the installations near them
    icons: dict  # icon name -> SVG path markup

    @classmethod
    def load(cls, content_dir: Path = CONTENT_DIR) -> Content:
        def read(name: str) -> dict:
            return json.loads((content_dir / name).read_text(encoding="utf-8"))

        icons = json.loads((TEMPLATES_DIR / "icons.json").read_text(encoding="utf-8"))
        return cls(
            pages=read("pages.json"),
            layout=read("layout.json"),
            branch_map=read("branch_map.json"),
            icons=icons["plain"],
        )


def leaves(nodes: list) -> Iterator[dict]:
    """Every non-container node in a content tree, in document order."""
    for node in nodes:
        if "children" in node:
            yield from leaves(node["children"])
        else:
            yield node
