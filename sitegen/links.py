"""Link rewriting.

The snapshot holds absolute links to the live site. A link to a page we have
becomes a local path; any other link is kept and opens in a new tab.
"""

from __future__ import annotations

import html
import re
from collections.abc import Iterable
from dataclasses import dataclass

from sitegen.config import LIVE_ORIGIN
from sitegen.markup import escape

_HREF = re.compile(r'href="([^"]*)"')
_NEW_TAB = ' target="_blank" rel="noopener"'


@dataclass(frozen=True)
class Link:
    url: str
    external: bool = False


class LinkResolver:
    def __init__(self, page_paths: Iterable[str]):
        self._paths = {path.rstrip("/") or "/" for path in page_paths}

    def resolve(self, href: str | None) -> Link | None:
        if not href:
            return None
        url = href.strip()
        if url.startswith(("tel:", "mailto:", "#")):
            return Link(url)
        if url.startswith(LIVE_ORIGIN):
            url = url[len(LIVE_ORIGIN) :] or "/"
        if url.startswith("/") and not url.startswith("//"):
            path = url.split("?")[0].split("#")[0].rstrip("/") or "/"
            if path in self._paths:
                return Link("/" if path == "/" else path + "/")
            return Link(LIVE_ORIGIN + url, external=True)
        return Link(url, external=True)

    def anchor(self, href: str | None, inner: str, css_class: str = "") -> str:
        """An ``<a>`` around ``inner``, or a plain span when there is no link."""
        class_attr = f' class="{css_class}"' if css_class else ""
        link = self.resolve(href)
        if link is None:
            return f"<span{class_attr}>{inner}</span>" if css_class else inner
        new_tab = _NEW_TAB if link.external else ""
        return f'<a{class_attr} href="{escape(link.url)}"{new_tab}>{inner}</a>'

    def rewrite(self, markup: str) -> str:
        """Resolve every ``href`` inside a fragment of HTML."""

        def replace(match: re.Match) -> str:
            link = self.resolve(html.unescape(match.group(1)))
            if link is None:
                return 'href="#"'
            return f'href="{escape(link.url)}"{_NEW_TAB if link.external else ""}'

        return _HREF.sub(replace, markup)
