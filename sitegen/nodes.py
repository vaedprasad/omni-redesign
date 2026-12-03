"""Renders a page's content tree to HTML.

Containers become layout wrappers and every leaf node type has a ``render_*``
method. Text is written out exactly as it was extracted.
"""

from __future__ import annotations

import re
from typing import Callable

from sitegen import app_mock
from sitegen.links import LinkResolver
from sitegen.markup import (
    ARROW,
    FIVE_STARS,
    apply_copy_edits,
    escape,
    is_figure,
    plain_text,
    social_icon,
)

HEADING_TAGS = ("h1", "h2", "h3", "h4", "h5", "h6")
HEADING_SIZES = {"h1": "x1", "h2": "x2", "h3": "x3", "h4": "x3", "h5": "x4", "h6": "x4"}
LOOP_KINDS = ("loop-grid", "loop-carousel", "nested-carousel")

# Headings longer than this read as body copy on the live site.
LONG_HEADING = 110


class NodeRenderer:
    """Renders one region (main content or footer) of one page."""

    def __init__(
        self,
        links: LinkResolver,
        layout: dict,
        *,
        branch_map: Callable[[], str] | None = None,
        is_main: bool = True,
    ):
        self.links = links
        self.layout = layout
        self.branch_map = branch_map
        self.uses_map = False
        # Only the first <h1> heading stays an <h1>, and a page's first heading
        # is set at display size.
        self._has_h1 = not is_main
        self._awaiting_title = is_main

    def render(self, node: dict) -> str:
        if "children" in node:
            return self.container(node)
        method = getattr(self, "render_" + node["type"], None)
        return method(node) if method else ""

    def render_many(self, nodes: list) -> str:
        return "".join(self.render(node) for node in nodes)

    def html(self, markup: str) -> str:
        """Extracted markup with its links resolved."""
        return self.links.rewrite(apply_copy_edits(markup))

    # --- containers ----------------------------------------------------------

    def container(self, node: dict) -> str:
        amount = _split_dollar_amount(node)
        if amount:
            return f'<p class="hx num">${amount}</p>'

        rendered = [self.render(child) for child in node["children"]]
        inner = "".join(rendered)
        if not inner.strip():
            return ""

        kind = node.get("kind")
        if kind == "item":
            return f'<div class="g item rv">{inner}</div>'

        filled = sum(1 for part in rendered if part.strip())
        layout = self.layout.get(node.get("id") or "", {})
        if kind in LOOP_KINDS:
            columns = min(filled, 3)
        elif layout.get("grid"):
            columns = layout["grid"]
        elif (layout.get("dir") == "row" or node.get("legacy")) and filled >= 2:
            columns = min(filled, 6)
        else:
            return f'<div class="g">{inner}</div>'

        loop = " loop" if kind in LOOP_KINDS else ""
        return f'<div class="g row{loop}" style="--cols:{columns}">{inner}</div>'

    # --- text ----------------------------------------------------------------

    def render_heading(self, node: dict) -> str:
        body = self.html(node.get("html", ""))
        text = plain_text(body)
        if not text:
            return ""

        tag = node["tag"] if node["tag"] in HEADING_TAGS else "p"
        if tag == "h1":
            if self._has_h1:
                tag = "h2"
            self._has_h1 = True

        if is_figure(text) and len(text) <= 6:
            size = "num"
        elif len(text) > LONG_HEADING:
            return f'<p class="hx long">{body}</p>'
        elif self._awaiting_title:
            size = "x0"
            self._awaiting_title = False
        else:
            size = HEADING_SIZES.get(node["tag"], "x4")
        return f'<{tag} class="hx {size}">{body}</{tag}>'

    def render_rich(self, node: dict) -> str:
        classes = "rich"
        if node.get("post"):
            classes += " post"
        if node.get("excerpt"):
            classes += " excerpt"
        return f'<div class="{classes}">{self.html(node["html"])}</div>'

    def render_list(self, node: dict) -> str:
        rows = []
        for item in node["items"]:
            label = self.html(item["html"])
            if item.get("href"):
                label = self.links.anchor(item["href"], label)
            rows.append(f"<li>{label}</li>")
        classes = "lst nav" if node.get("nav") else "lst"
        return f'<ul class="{classes}">{"".join(rows)}</ul>'

    def render_faq(self, node: dict) -> str:
        items = "".join(
            f'<details><summary>{escape(item["question"])}<i aria-hidden="true"></i></summary>'
            f'<div class="rich">{self.html(item["answer"])}</div></details>'
            for item in node["items"]
        )
        return f'<div class="faq">{items}</div>'

    def render_meta(self, node: dict) -> str:
        items = "".join(f"<span>{escape(item)}</span>" for item in node["items"])
        return f'<p class="meta">{items}</p>'

    def render_divider(self, node: dict) -> str:
        return '<hr class="div">'

    # --- media ---------------------------------------------------------------

    def render_image(self, node: dict) -> str:
        src = node["src"]
        mock = app_mock.for_image(src)
        if mock:
            return f'<figure class="im mock">{mock}</figure>'

        img = f'<img src="{escape(src)}" alt="{escape(node.get("alt", ""))}" loading="lazy">'
        if node.get("href"):
            img = self.links.anchor(node["href"], img)
        caption = node.get("caption")
        if caption:
            img += f"<figcaption>{escape(caption)}</figcaption>"

        classes = "im"
        if src.lower().endswith(".svg"):
            classes += " icon"
        if node.get("featured"):
            classes += " feat"
        return f'<figure class="{classes}">{img}</figure>'

    def render_box(self, node: dict) -> str:
        title = self.html(node["title"])
        if "<a " not in title and node.get("href"):
            title = self.links.anchor(node["href"], title)
        img = ""
        if node.get("image"):
            img = f'<img src="{escape(node["image"])}" alt="" loading="lazy">'
        description = self.html(node.get("description", ""))
        if description:
            description = f'<div class="box-d">{description}</div>'
        return (
            f'<div class="box">{img}<div><div class="box-t">{title}</div>{description}</div></div>'
        )

    def render_map(self, node: dict) -> str:
        return (
            f'<div class="map"><iframe src="{escape(node["src"])}"'
            f' title="{escape(node.get("title", ""))}" loading="lazy"'
            ' referrerpolicy="no-referrer-when-downgrade"></iframe></div>'
        )

    def render_addresses(self, node: dict) -> str:
        """The live site lists branch addresses; here they become a map."""
        if self.branch_map is None:
            return ""
        self.uses_map = True
        return self.branch_map()

    # --- links and navigation ------------------------------------------------

    def render_button(self, node: dict) -> str:
        return self.links.anchor(node.get("href") or "#", escape(node["text"]) + ARROW, "btn")

    def render_social(self, node: dict) -> str:
        links = []
        for item in node["items"]:
            label = social_icon(item["network"])
            if item.get("text"):
                label += f"<span>{escape(item['text'])}</span>"
            links.append(self.links.anchor(item["href"], label, "soc-a"))
        return f'<div class="soc">{"".join(links)}</div>'

    def render_breadcrumbs(self, node: dict) -> str:
        parts = []
        for item in node["items"]:
            label = escape(item["text"])
            if item.get("href"):
                parts.append(self.links.anchor(item["href"], label))
            else:
                parts.append(f"<span>{label}</span>")
        return f'<nav class="crumbs">{"".join(parts)}</nav>'

    def render_post_nav(self, node: dict) -> str:
        links = []
        for side in ("prev", "next"):
            target = node.get(side)
            if target:
                label = f"<small>{escape(target['label'])}</small><b>{escape(target['title'])}</b>"
                links.append(self.links.anchor(target["href"], label, f"pn {side}"))
        return f'<nav class="postnav">{"".join(links)}</nav>'

    # --- reviews -------------------------------------------------------------

    def render_reviews(self, node: dict) -> str:
        cards = "".join(self._review_card(review) for review in node["items"])
        return f'<div class="revs" data-revs><div class="revs-track">{cards}</div></div>'

    def _review_card(self, review: dict) -> str:
        avatar = ""
        if review.get("avatar"):
            avatar = (
                f'<img src="{escape(review["avatar"])}" alt="" loading="lazy"'
                ' referrerpolicy="no-referrer">'
            )
        reply = ""
        if review.get("reply"):
            reply = f'<div class="rev-reply">{review["reply"]}</div>'
        name = self.links.anchor(review["href"], escape(review["name"]))
        return (
            f'<article class="rev">{FIVE_STARS}<p>{review["text"]}</p>{reply}'
            f'<div class="rev-who">{avatar}<span><b>{name}</b>'
            f"<small>{escape(review['time'])}</small></span></div></article>"
        )

    def render_rating_hero(self, node: dict) -> str:
        title = escape(apply_copy_edits(node["title"]))
        return (
            f'<div class="stars5">{FIVE_STARS}<h2 class="hx x1">{title}</h2>'
            f'<p class="lead">{escape(node["subtitle"])}</p></div>'
        )

    def render_rating(self, node: dict) -> str:
        return f'<div class="rating">{FIVE_STARS}<span>{escape(node["text"])}</span></div>'

    # --- forms ---------------------------------------------------------------
    #
    # Forms are shown but switched off: this site has nowhere to send them.

    def render_search(self, node: dict) -> str:
        return (
            '<form class="srch" role="search" data-inert><label>'
            f'<span class="sr">{escape(node["label"])}</span>'
            f'<input type="search" placeholder="{escape(node["placeholder"])}">'
            "</label></form>"
        )

    def render_form(self, node: dict) -> str:
        fields = "".join(
            f'<label>{escape(label)}<input type="text" disabled></label>'
            for label in node["fields"]
        )
        return (
            f'<form class="frm" data-inert>{fields}'
            f'<button type="submit" class="btn" disabled>{escape(node["submit"])}</button></form>'
        )


def _split_dollar_amount(node: dict) -> str | None:
    """The live site sets "$" and its number as two headings; rejoin them."""
    children = node["children"]
    if len(children) != 2 or any(child.get("type") != "heading" for child in children):
        return None
    symbol, amount = (plain_text(child.get("html", "")) for child in children)
    return amount if symbol == "$" and re.fullmatch(r"\d+", amount) else None
