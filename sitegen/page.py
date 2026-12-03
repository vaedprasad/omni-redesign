"""The parts every page shares: header, footer, site index and document shell."""

from __future__ import annotations

import zlib

from sitegen.config import (
    FONTS_URL,
    LEAFLET_CSS_SRI,
    LEAFLET_JS_SRI,
    LEAFLET_URL,
    LOGO_URL,
)
from sitegen.links import LinkResolver
from sitegen.markup import ARROW, escape

# Inner pages open on a camouflage color field. The color is picked from the
# page's path, so it stays the same from build to build.
HERO_COLORS = ["#4B5320", "#3E4A3D", "#6C541E", "#7A5C3A", "#5A665C", "#2F3327"]


def hero_color(path: str) -> str:
    return HERO_COLORS[zlib.crc32(path.encode()) % len(HERO_COLORS)]


def header(page: dict, links: LinkResolver) -> str:
    site_header = page["header"]
    buttons = {button["text"]: button["href"] for button in site_header["buttons"]}
    nav = "".join(
        links.anchor(item["href"], escape(item["text"]))
        for item in site_header["nav"]
        if item["text"] != "Login"
    )
    return (
        '<header class="f-top">'
        f'<a class="logo" href="/"><img src="{LOGO_URL}" alt="Omni Financial"></a>'
        f'<nav class="f-top-nav">{nav}</nav>'
        '<div class="f-top-r">'
        f"{links.anchor(buttons.get('Login'), 'Login', 'util')}"
        f"{links.anchor(buttons.get('Apply'), 'Apply', 'btn sm')}"
        "</div></header>"
    )


def site_index(page: dict, links: LinkResolver) -> str:
    """The closing block: the main menu again, then the featured blog posts."""
    site_header = page["header"]
    menu = site_header["mega_menu"]
    nav = "".join(
        links.anchor(item["href"], escape(item["text"]) + ARROW)
        for item in site_header["nav"]
        if item["text"] != "Login"
    )
    posts = "".join(_post_card(post, links) for post in menu["posts"])
    return (
        f'<div class="f-end"><nav class="f-index">{nav}</nav>'
        f'<section class="f-blog"><h2>{escape(menu["title"])}</h2>'
        f'<div class="f-posts">{posts}</div></section></div>'
    )


def _post_card(post: dict, links: LinkResolver) -> str:
    image = ""
    if post.get("image"):
        image = f'<img src="{escape(post["image"])}" alt="" loading="lazy">'
    label = f"{image}<b>{escape(post['title'])}</b><small>{escape(post['excerpt'])}</small>"
    return links.anchor(post["href"], label, "f-post")


def footer(inner: str) -> str:
    return f'<footer class="ft"><div class="ft-in">{inner}</div></footer>'


def document(
    page: dict,
    *,
    header: str,
    main: str,
    after_main: str,
    footer: str,
    asset_version: str,
    uses_map: bool = False,
) -> str:
    """Wrap a rendered page in the HTML document."""
    v = asset_version
    styles = [f'<link rel="stylesheet" href="{FONTS_URL}">']
    scripts = [f'<script src="/assets/js/site.js?v={v}"></script>']
    if uses_map:
        styles.append(
            f'<link rel="stylesheet" href="{LEAFLET_URL}/leaflet.css"'
            f' integrity="{LEAFLET_CSS_SRI}" crossorigin="">'
        )
        scripts.append(
            f'<script src="{LEAFLET_URL}/leaflet.js"'
            f' integrity="{LEAFLET_JS_SRI}" crossorigin=""></script>'
        )
        scripts.append(f'<script src="/assets/js/branch-map.js?v={v}"></script>')
    if page["kind"] == "home":
        scripts.append(f'<script src="/assets/js/home.js?v={v}"></script>')
    styles.append(f'<link rel="stylesheet" href="/assets/css/base.css?v={v}">')
    styles.append(f'<link rel="stylesheet" href="/assets/css/afterburner.css?v={v}">')

    head = "\n".join(
        [
            '<meta charset="utf-8">',
            '<meta name="viewport" content="width=device-width,initial-scale=1">',
            f"<title>{escape(page['title'])}</title>",
            *styles,
        ]
    )
    return (
        f'<!doctype html>\n<html lang="en">\n<head>\n{head}\n</head>\n<body>\n'
        f'<div class="site" style="--fh:{hero_color(page["path"])}">'
        f"{header}<main>{main}</main>{after_main}{footer}</div>\n"
        + "\n".join(scripts)
        + "\n</body>\n</html>\n"
    )
