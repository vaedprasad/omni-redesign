"""The interactive branch map shown on Find a Branch and on each branch page.

Pins come from the live site's own map. Each pin's card is filled from that
branch's page (title, address, telephone, hours), so no text is invented.
Nearby installations come from the Census Bureau (see tools/branch_map.py).
"""

from __future__ import annotations

import json
import re

from sitegen.content import leaves
from sitegen.links import LinkResolver
from sitegen.markup import escape, plain_text

_ZIP_CODE = re.compile(r"\b\d{5}\b")


class BranchMap:
    def __init__(self, data: dict, pages: dict, links: LinkResolver, tile_key: str = ""):
        self._data = data
        self._tile_key = tile_key
        branch_pages = {slug: page for slug, page in pages.items() if page["kind"] == "branch"}
        self._branches = [_describe(pin, branch_pages, links) for pin in data["branches"]]

    def render(self, page_slug: str = "") -> str:
        """The map widget. On a branch page it opens on that branch."""
        state = {
            "branches": self._branches,
            "bases": self._data["bases"],
            "focus": page_slug if page_slug.startswith("branch-location") else None,
        }
        # "</" would end the script element early.
        state_json = json.dumps(state).replace("</", "<\\/")

        buttons = "".join(
            f'<button type="button" data-i="{index}">'
            f'<b data-from="{branch["slug"]}">{escape(branch["title"])}</b>'
            f"<span>{escape(pin['address'])}</span></button>"
            for index, (branch, pin) in enumerate(zip(self._branches, self._data["branches"]))
        )
        key = f' data-tile-key="{escape(self._tile_key)}"' if self._tile_key else ""
        return (
            f'<div class="f-map" data-map{key}>'
            f'<script type="application/json">{state_json}</script>'
            '<div class="f-map-canvas"></div>'
            f'<div class="f-map-list">{buttons}</div>'
            '<div class="f-map-card" hidden></div>'
            '<div class="f-map-zoom">'
            '<button type="button" data-z="1" aria-label="Zoom in">+</button>'
            '<button type="button" data-z="-1" aria-label="Zoom out">−</button>'
            "</div></div>"
        )


def _describe(pin: dict, branch_pages: dict, links: LinkResolver) -> dict:
    """Pair a map pin with the branch page that has the same address."""
    location = {"lat": pin["lat"], "lng": pin["lng"], "near": pin["near"]}
    match = _find_page(pin["address"], branch_pages)
    if match is None:
        return {"slug": "", "url": "", "title": "", "address": pin["address"],
                "phone": "", "hours": "", **location}  # fmt: skip

    slug, page = match
    nodes = list(leaves(page["main"]))
    texts = _texts(nodes)
    title = next(
        (plain_text(n["html"]) for n in nodes if n["type"] == "heading" and n["tag"] == "h1"),
        "",
    )
    return {
        "slug": slug,
        "url": links.resolve(page["url"]).url,
        "title": title,
        "address": _value_after("Address", texts),
        "phone": _value_after("Telephone", texts),
        "hours": _value_after("Hours", texts),
        **location,
    }


def _find_page(address: str, branch_pages: dict) -> tuple | None:
    zip_code = _ZIP_CODE.findall(address)[-1]
    street_number = address.split()[0] + " "
    for slug, page in branch_pages.items():
        texts = _texts(leaves(page["main"]))
        if any(zip_code in text or text.startswith(street_number) for text in texts):
            return slug, page
    return None


def _texts(nodes) -> list:
    return [plain_text(n.get("html", "")) for n in nodes if n["type"] in ("heading", "rich")]


def _value_after(label: str, texts: list) -> str:
    """Branch pages list details as a label followed by its value."""
    for index, text in enumerate(texts[:-1]):
        if text == label:
            return texts[index + 1]
    return ""
