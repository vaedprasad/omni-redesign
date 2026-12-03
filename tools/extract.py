"""Turn the raw HTML snapshot into structured content.

The live site is built with Elementor, so every page is a tree of containers
and widgets. This walks that tree and writes two files:

``content/pages.json``
    One entry per page: its header, main content and footer as a tree of
    nodes. Containers have ``children``; everything else has a ``type``
    (heading, rich, image, button, list, reviews, ...). Text is copied exactly
    and markup is reduced to a small whitelist of tags.

``content/source_text.json``
    The text a visitor can read on each live page. ``tools.verify`` compares
    the generated site against it.

Run ``python -m tools.snapshot`` first to fetch the HTML.
"""

from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path
from typing import Callable

from bs4 import BeautifulSoup, Comment, NavigableString, Tag

from tools import CONTENT_DIR, LIVE_ORIGIN, SNAPSHOT_DIR, read_index

Node = dict

# Decorative images (dots, swooshes, background shapes) carry no content.
DECORATIVE_IMAGE = re.compile(
    r"^(dot\.|Ellipse|ellipse|top-ellipse|bottom-ellipse|Vector-\d|Vector-3"
    r"|faq-person-vector|inatant-|military-shape|Bg-|Rectangle-"
    r"|paid-round-shape|quote\.webp|star\.svg|launch_3146247)"
)

INLINE_TAGS = {"a", "strong", "b", "em", "i", "sup", "sub", "br", "u"}
BLOCK_TAGS = {
    "p", "ul", "ol", "li", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote",
    "table", "thead", "tbody", "tr", "td", "th", "hr", "img", "figure", "figcaption",
}  # fmt: skip
DROPPED_TAGS = {"script", "style", "noscript", "svg", "button", "iframe", "input", "form"}

CONTAINER_CLASSES = ("e-con", "elementor-section", "elementor-column")
LOOP_CLASSES = ("e-loop-item", "e-n-carousel")
PAGE_ROOT = '[data-elementor-type="wp-page"], [data-elementor-type="single-post"]'
MEGA_MENU_TITLE = "Military Life & Money"


# --- small helpers -----------------------------------------------------------


def squash(text: str) -> str:
    """Collapse runs of whitespace."""
    return re.sub(r"\s+", " ", text).strip()


def text_of(element: Tag | None) -> str:
    return squash(element.get_text(" ")) if element else ""


def has_text(markup: str) -> bool:
    return bool(squash(BeautifulSoup(markup, "lxml").get_text(" ")))


def ancestors_and_self(element: Tag):
    yield element
    yield from (parent for parent in element.parents if isinstance(parent, Tag))


def is_hidden_on_desktop(element: Tag) -> bool:
    return any(
        "elementor-hidden-desktop" in (node.get("class") or [])
        for node in ancestors_and_self(element)
    )


def is_hidden_everywhere(element: Tag) -> bool:
    for node in ancestors_and_self(element):
        classes = " ".join(node.get("class") or [])
        if all(f"elementor-hidden-{size}" in classes for size in ("desktop", "tablet", "mobile")):
            return True
    return False


def image_source(img: Tag | None) -> str | None:
    """The real image URL, looking past lazy-loading placeholders."""
    if img is None:
        return None
    for attribute in ("data-lazy-src", "data-src", "src"):
        value = img.get(attribute)
        if value and not value.startswith("data:"):
            return value
    return None


def is_decorative(src: str) -> bool:
    return bool(DECORATIVE_IMAGE.match(src.rsplit("/", 1)[-1]))


def make_node(node_type: str, **fields) -> Node:
    """Build a leaf node, leaving out fields that are empty."""
    node = {"type": node_type}
    node.update({key: value for key, value in fields.items() if value not in (None, "", False)})
    return node


def link(text: str, href: str | None, **extra) -> dict:
    item = {"text": text, **extra}
    if href:
        item["href"] = href
    return item


def sanitize(element: Tag, inline_only: bool = False) -> str:
    """Reduce a fragment to whitelisted tags, keeping its text exactly."""
    parts = []
    for child in element.children:
        if isinstance(child, Comment):
            continue
        if isinstance(child, NavigableString):
            parts.append(html.escape(str(child), quote=False))
            continue
        if not isinstance(child, Tag) or child.name in DROPPED_TAGS:
            continue
        if is_hidden_on_desktop(child):
            continue

        name = child.name
        if name == "img":
            src = image_source(child)
            if src and not inline_only and not is_decorative(src):
                alt = html.escape(child.get("alt") or "")
                parts.append(f'<img src="{html.escape(src)}" alt="{alt}" loading="lazy">')
            continue

        inner = sanitize(child, inline_only)
        if name == "br":
            parts.append("<br>")
        elif name == "a":
            parts.append(f'<a href="{html.escape(child.get("href") or "")}">{inner}</a>')
        elif name in INLINE_TAGS:
            parts.append(f"<{name}>{inner}</{name}>")
        elif name == "hr" and not inline_only:
            parts.append("<hr>")
        elif name in BLOCK_TAGS and not inline_only:
            parts.append(f"<{name}>{inner}</{name}>")
        else:
            parts.append(inner)
    return "".join(parts)


def visible_strings(element: Tag | None, is_hidden: Callable[[Tag], bool]) -> list:
    """Every text node a visitor can read inside ``element``."""
    if element is None:
        return []
    strings = []
    for text in element.find_all(string=True):
        if isinstance(text, Comment):
            continue
        if text.parent.name in ("script", "style", "noscript", "title"):
            continue
        if is_hidden(text.parent):
            continue
        value = squash(str(text).replace("​", "").replace("\xa0", " "))
        if value:
            strings.append(value)
    return strings


# --- widgets -----------------------------------------------------------------
#
# Each handler receives the widget's content element and returns a node, or
# None when the widget has nothing worth keeping.


def nav_menu(content: Tag, in_footer: bool, **_) -> Node | None:
    if not in_footer:  # the header menu is captured separately
        return None
    menu = content.select_one(".elementor-nav-menu--main") or content
    items = [{"html": text_of(a), "href": a.get("href")} for a in menu.select("a") if text_of(a)]
    return make_node("list", items=items, nav=True) if items else None


def social_icons(content: Tag, in_footer: bool, **_) -> Node | None:
    if not in_footer:
        return None
    items = []
    for a in content.select("a.elementor-social-icon"):
        prefix = "elementor-social-icon-"
        networks = [name[len(prefix) :] for name in a.get("class", []) if name.startswith(prefix)]
        items.append(
            {"text": text_of(a), "href": a.get("href"), "network": networks[0] if networks else ""}
        )
    return make_node("social", items=items)


def search(content: Tag, **_) -> Node:
    field = content.select_one("input")
    label = content.select_one(".elementor-screen-only")
    return {
        "type": "search",
        "label": text_of(label),
        "placeholder": field.get("placeholder", "") if field else "",
    }


def heading(content: Tag, **_) -> Node | None:
    title = content.select_one(".elementor-heading-title") or content.select_one(
        "h1,h2,h3,h4,h5,h6,p,div,span"
    )
    if title is not None and not text_of(title) and text_of(content):
        # An empty title element next to real text: keep the text as it is.
        return make_node("rich", html=sanitize(content).strip())
    markup = sanitize(title or content, inline_only=True).strip()
    if not has_text(markup):
        return None
    return make_node("heading", tag=title.name if title else "div", html=markup)


def post_title(content: Tag, **_) -> Node:
    title = content.select_one("h1,h2,h3,h4,h5,h6") or content
    return make_node("heading", tag=title.name, html=sanitize(title, inline_only=True).strip())


def rich_text(content: Tag, widget: str, **_) -> Node | None:
    markup = sanitize(content).strip()
    if not has_text(markup) and "<img" not in markup:
        return None
    return make_node(
        "rich",
        html=markup,
        post=widget == "theme-post-content.default",
        excerpt=widget == "theme-post-excerpt.default",
    )


def image(content: Tag, widget: str, **_) -> Node | None:
    src = image_source(content.select_one("img"))
    if not src or is_decorative(src):
        return None
    anchor = content.select_one("a")
    caption = content.select_one("figcaption")
    return make_node(
        "image",
        src=src,
        alt=content.select_one("img").get("alt"),
        href=anchor.get("href") if anchor else None,
        caption=text_of(caption),
        featured=widget.startswith("theme-post"),
    )


def button(content: Tag, **_) -> Node | None:
    label = text_of(content)
    if not label or label == "menu-backdrop-toggle":
        return None
    anchor = content.select_one("a")
    return make_node("button", text=label, href=anchor.get("href") if anchor else None)


def icon_box(content: Tag, **_) -> Node:
    title = content.select_one(".elementor-icon-box-title, .elementor-image-box-title")
    description = content.select_one(
        ".elementor-icon-box-description, .elementor-image-box-description"
    )
    anchor = content.select_one("a")
    src = image_source(content.select_one("img"))
    node = make_node(
        "box",
        description=sanitize(description).strip() if description else "",
        href=anchor.get("href") if anchor else None,
        image=src if src and not is_decorative(src) else None,
    )
    node["title"] = sanitize(title, inline_only=True).strip() if title else ""
    return node


def icon_list(content: Tag, **_) -> Node | None:
    items = []
    for row in content.select("li"):
        anchor = row.select_one("a")
        label = row.select_one(".elementor-icon-list-text") or row
        markup = sanitize(label, inline_only=True).strip()
        if has_text(markup):
            items.append({"html": markup, "href": anchor.get("href") if anchor else None})
    return make_node("list", items=items) if items else None


def divider(content: Tag, **_) -> Node:
    return {"type": "divider"}


def google_map(content: Tag, **_) -> Node | None:
    frame = content.select_one("iframe")
    src = frame and (frame.get("data-lazy-src") or frame.get("data-src") or frame.get("src"))
    return make_node("map", src=src, title=frame.get("title")) if src else None


def post_info(content: Tag, **_) -> Node | None:
    items = [text_of(row) for row in content.select("li") if text_of(row)]
    return make_node("meta", items=items) if items else None


def breadcrumbs(content: Tag, **_) -> Node | None:
    trail = content.select_one("p, nav, span#breadcrumbs, .rank-math-breadcrumb, .breadcrumb")
    items = []
    for part in trail.find_all(["a", "span"]) if trail else []:
        if part.find(["a", "span"]):
            continue
        label = text_of(part)
        if label and label != "»":
            items.append(link(label, part.get("href") if part.name == "a" else None))
    return make_node("breadcrumbs", items=items) if items else None


def post_navigation(content: Tag, **_) -> Node | None:
    node = {"type": "post_nav"}
    for side in ("prev", "next"):
        anchor = content.select_one(f".elementor-post-navigation__{side} a")
        if anchor:
            node[side] = {
                "href": anchor.get("href"),
                "label": text_of(anchor.select_one(f".post-navigation__{side}--label")),
                "title": text_of(anchor.select_one(f".post-navigation__{side}--title")),
            }
    return node if len(node) > 1 else None


def accordion(content: Tag, **_) -> Node:
    items = []
    for item in content.select("details, .e-n-accordion-item"):
        title = item.select_one("summary, .e-n-accordion-item-title")
        if title is None:
            continue
        question = text_of(title.select_one(".e-n-accordion-item-title-text") or title)
        editors = item.select(".elementor-widget-text-editor .elementor-widget-container")
        if editors:
            answer = "".join(sanitize(editor) for editor in editors)
        else:
            body = [c for c in item.children if isinstance(c, Tag) and c.name != "summary"]
            answer = "".join(
                sanitize(part.select_one(".elementor-widget-container") or part) for part in body
            )
        if question:
            items.append({"question": question, "answer": answer})
    return {"type": "faq", "items": items}


def review_cards(content: Tag) -> list:
    cards = []
    for card in content.select(".rpi-card"):
        name = card.select_one(".rpi-name")
        text = card.select_one(".rpi-text")
        reply = card.select_one(".rpi-reply")
        cards.append(
            {
                "name": text_of(name),
                "href": name.get("href") if name else "",
                "time": text_of(card.select_one(".rpi-time")),
                "text": sanitize(text, inline_only=True) if text else "",
                "reply": sanitize(reply, inline_only=True) if reply else "",
                "avatar": image_source(card.select_one("img")),
            }
        )
    return cards


def own_text(element: Tag) -> str:
    """Text of an element without comments, scripts or styles."""
    return squash(
        "".join(
            text
            for text in element.find_all(string=True)
            if not isinstance(text, Comment) and text.parent.name not in ("script", "style")
        )
    )


def embed(content: Tag, **_) -> Node | None:
    """Shortcode and raw HTML widgets: reviews, rating badges, maps and forms."""
    if content.select_one(".rpi-card"):
        return {"type": "reviews", "items": review_cards(content)}

    hero = content.select_one(".omni-reviews-hero")
    if hero:
        return {
            "type": "rating_hero",
            "title": text_of(hero.select_one(".omni-reviews-title")),
            "subtitle": own_text(hero.select_one(".omni-reviews-subtitle")),
        }

    if content.select_one("mappress-map"):
        addresses = [text_of(poi) for poi in content.select("mappress-map poi") if text_of(poi)]
        return {"type": "addresses", "items": addresses}

    if content.select_one(".rpi-badge, .rpi-rating") or re.match(
        r"^\d\.\d Based on", text_of(content)
    ):
        return {"type": "rating", "text": own_text(content)}

    form = content.select_one("form")
    if form:
        submit = form.select_one("[type=submit]")
        return {
            "type": "form",
            "fields": [text_of(label) for label in form.select("label") if text_of(label)],
            "submit": (submit.get("value") or text_of(submit)) if submit else "",
        }

    markup = sanitize(content).strip()
    return make_node("rich", html=markup) if has_text(markup) else None


WIDGETS: dict = {
    "nav-menu.default": nav_menu,
    "social-icons.default": social_icons,
    "search.default": search,
    "heading.default": heading,
    "theme-post-title.default": post_title,
    "text-editor.default": rich_text,
    "theme-post-content.default": rich_text,
    "theme-post-excerpt.default": rich_text,
    "image.default": image,
    "theme-post-featured-image.default": image,
    "button.default": button,
    "icon-box.default": icon_box,
    "image-box.default": icon_box,
    "icon-list.default": icon_list,
    "divider.default": divider,
    "google_maps.default": google_map,
    "post-info.default": post_info,
    "breadcrumbs.default": breadcrumbs,
    "post-navigation.default": post_navigation,
    "nested-accordion.default": accordion,
    "shortcode.default": embed,
    "html.default": embed,
}

# Widgets with no content of their own. The loop widgets are walked as
# containers instead.
IGNORED_WIDGETS = {
    "theme-site-logo.default",
    "icon.default",
    "loop-grid.post",
    "loop-carousel.post",
    "nested-carousel.default",
}


# --- tree walk ---------------------------------------------------------------


class Extractor:
    """Walks one region of a page and returns its nodes."""

    def __init__(self, in_footer: bool = False):
        self.in_footer = in_footer

    def walk_children(self, element: Tag) -> list:
        nodes = []
        for child in element.children:
            nodes += self.walk(child)
        return nodes

    def walk(self, element) -> list:
        if not isinstance(element, Tag) or element.name in ("script", "style", "noscript"):
            return []
        if is_hidden_on_desktop(element):
            return []

        classes = element.get("class") or []
        if "elementor-widget" in classes or element.get("data-widget_type"):
            return self.widget(element)

        is_structural = any(name in classes for name in CONTAINER_CLASSES)
        holds_widgets = element.select_one(".elementor-widget") is not None
        if not holds_widgets and not is_structural and element.name not in ("link", "meta"):
            return self.loose_markup(element)

        children = self.walk_children(element)
        is_container = (
            is_structural
            or any(name in classes for name in LOOP_CLASSES)
            or element.get("data-elementor-type") in ("section", "loop-item")
        )
        if not is_container:
            return children
        if not children:
            return []

        is_loop_item = "e-loop-item" in classes or element.get("data-elementor-type") == "loop-item"
        only_child_is_container = len(children) == 1 and "children" in children[0]
        if only_child_is_container and element.get("data-elementor-type") != "loop-item":
            return children  # collapse wrappers that only hold another container

        node = {"children": children, "id": element.get("data-id")}
        if "elementor-section" in classes:
            node["legacy"] = True
        if is_loop_item:
            node["kind"] = "item"
        return [node]

    def widget(self, element: Tag) -> list:
        widget_type = element.get("data-widget_type", "")
        has_nested_widgets = element.select_one(".elementor-widget") is not None
        if has_nested_widgets and widget_type != "nested-accordion.default":
            children = self.walk_children(element)
            kind = widget_type.split(".")[0]
            return [{"children": children, "kind": kind}] if children else []
        node = self.leaf(element, widget_type)
        return [node] if node else []

    def leaf(self, element: Tag, widget_type: str) -> Node | None:
        if widget_type in IGNORED_WIDGETS:
            return None
        content = element.select_one(".elementor-widget-container") or element
        handler = WIDGETS.get(widget_type)
        if handler:
            return handler(content, widget=widget_type, in_footer=self.in_footer)
        # A widget we have not seen before: keep its text so nothing is lost.
        markup = sanitize(content).strip()
        return make_node("rich", html=markup) if has_text(markup) else None

    @staticmethod
    def loose_markup(element: Tag) -> list:
        """Plain HTML that sits outside any widget."""
        if element.name in BLOCK_TAGS:
            wrapper = BeautifulSoup(f"<div>{element}</div>", "lxml").div
            markup = sanitize(wrapper).strip()
        else:
            markup = sanitize(element).strip()
        return [make_node("rich", html=markup)] if has_text(markup) else []


# --- pages -------------------------------------------------------------------


def extract_header(soup: BeautifulSoup) -> dict:
    header = soup.select_one('[data-elementor-type="header"]')
    menu = header.select_one(".elementor-nav-menu--main") or header.select_one("nav")
    nav = [{"text": text_of(a), "href": a.get("href")} for a in menu.select("ul > li > a")]

    buttons = {}
    for widget in header.select(".elementor-widget-button"):
        anchor = widget.select_one("a")
        label = text_of(widget)
        if anchor and label and label != "menu-backdrop-toggle":
            buttons.setdefault(label, {"text": label, "href": anchor.get("href")})

    has_title = any(
        text_of(widget) == MEGA_MENU_TITLE for widget in header.select(".elementor-widget-heading")
    )
    posts = []
    for item in header.select('[data-elementor-type="loop-item"]'):
        titles = [text_of(title) for title in item.select(".elementor-heading-title")]
        anchor = item.select_one("a[href]")
        posts.append(
            {
                "title": titles[0] if titles else "",
                "excerpt": titles[1] if len(titles) > 1 else "",
                "href": anchor.get("href") if anchor else None,
                "image": image_source(item.select_one("img")),
            }
        )
    return {
        "nav": nav,
        "buttons": list(buttons.values()),
        "mega_menu": {"title": MEGA_MENU_TITLE if has_title else "", "posts": posts},
    }


def page_kind(slug: str, soup: BeautifulSoup) -> str:
    body_classes = " ".join(soup.body.get("class") or [])
    if "single-post" in body_classes:
        return "post"
    if "single-branch-location" in body_classes:
        return "branch"
    if slug == "home":
        return "home"
    if slug.startswith("notices"):
        return "notice"
    return "page"


def extract_page(slug: str, url: str, soup: BeautifulSoup) -> dict | None:
    root = soup.select_one(PAGE_ROOT)
    if root is None:
        return None
    footer = soup.select_one('[data-elementor-type="footer"]')
    return {
        "url": url,
        "path": "/" + url.replace(LIVE_ORIGIN, "").strip("/"),
        "title": squash(soup.title.get_text()) if soup.title else slug,
        "kind": page_kind(slug, soup),
        "header": extract_header(soup),
        "main": Extractor().walk_children(root),
        "footer": Extractor(in_footer=True).walk_children(footer),
    }


def extract_source_text(soup: BeautifulSoup) -> dict:
    """What the live page shows: all of it, and the part a redesign must keep."""
    body = soup.body
    controls = [
        squash(field.get("value") or "")
        for field in body.select("input[type=submit], input[type=button]")
    ]
    placeholders = [
        squash(field.get("placeholder") or "") for field in body.select("input, textarea")
    ]
    main = soup.select_one(PAGE_ROOT)
    footer = soup.select_one('[data-elementor-type="footer"]')
    return {
        "visible": [
            s for s in visible_strings(body, is_hidden_everywhere) + controls + placeholders if s
        ],
        "required": visible_strings(main, is_hidden_on_desktop)
        + visible_strings(footer, is_hidden_on_desktop),
    }


def extract_all(snapshot_dir: Path) -> tuple:
    pages, source_text = {}, {}
    for url, relative_path in read_index(snapshot_dir):
        slug = Path(relative_path).stem
        markup = (snapshot_dir / relative_path).read_text(encoding="utf-8", errors="ignore")
        soup = BeautifulSoup(markup, "lxml")
        page = extract_page(slug, url, soup)
        if page is None:
            continue
        pages[slug] = page
        source_text[slug] = extract_source_text(soup)
    return pages, source_text


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--snapshot", type=Path, default=SNAPSHOT_DIR)
    parser.add_argument("--out", type=Path, default=CONTENT_DIR)
    args = parser.parse_args()

    pages, source_text = extract_all(args.snapshot)
    write_json(args.out / "pages.json", pages)
    write_json(args.out / "source_text.json", source_text)
    print(f"extracted {len(pages)} pages")


if __name__ == "__main__":
    main()
