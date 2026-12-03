"""Small HTML helpers shared by the renderers."""

from __future__ import annotations

import html
import re

ARROW = '<i class="arr" aria-hidden="true"></i>'

_STAR = (
    '<svg viewBox="0 0 24 24"><path d="M12 2.6l2.9 6 6.6.9-4.8 4.6 1.2 6.5L12 17.5l-5.9'
    ' 3.1 1.2-6.5-4.8-4.6 6.6-.9z"/></svg>'
)
FIVE_STARS = f'<span class="stars" role="img" aria-label="5 stars">{_STAR * 5}</span>'

# The one deliberate copy edit: the live rating headline reads "THE (ALMOST)
# 5 STAR MILITARY LENDER" and the redesign drops the qualifier.
_QUALIFIER = re.compile(r"\(\s*almost\s*\)\s*", re.IGNORECASE)

_SOCIAL_ICONS = {
    "facebook": '<path d="M14 8h3V4h-3a4 4 0 0 0-4 4v2H8v4h2v8h4v-8h3l1-4h-4V8z"/>',
    "instagram": (
        '<rect x="3.5" y="3.5" width="17" height="17" rx="5" fill="none" stroke="currentColor"'
        ' stroke-width="2"/><circle cx="12" cy="12" r="4" fill="none" stroke="currentColor"'
        ' stroke-width="2"/><circle cx="17.3" cy="6.7" r="1.2"/>'
    ),
    "youtube": (
        '<path d="M21.6 7.2a2.7 2.7 0 0 0-1.9-1.9C18 4.8 12 4.8 12 4.8s-6 0-7.7.5a2.7 2.7 0 0'
        " 0-1.9 1.9C2 8.9 2 12 2 12s0 3.1.4 4.8a2.7 2.7 0 0 0 1.9 1.9c1.7.5 7.7.5 7.7.5s6 0"
        ' 7.7-.5a2.7 2.7 0 0 0 1.9-1.9c.4-1.7.4-4.8.4-4.8s0-3.1-.4-4.8zM10 15V9l5.2 3z"/>'
    ),
    "linkedin": (
        '<path d="M4 9h4v11H4zM6 3.5a2.3 2.3 0 1 1 0 4.6 2.3 2.3 0 0 1 0-4.6zM10'
        " 9h3.8v1.6c.6-1 1.9-1.9 3.8-1.9 4 0 4.4 2.5 4.4 5.8V20h-4v-4.8c0-1.4"
        ' 0-3-1.9-3s-2.1 1.4-2.1 2.9V20h-4z"/>'
    ),
    "tiktok": (
        '<path d="M16.6 3c.4 2.3 1.8 3.7 4 3.9v3.5a7.6 7.6 0 0 1-4-1.2v6.3a5.8 5.8 0 1'
        ' 1-5.8-5.8c.3 0 .6 0 .9.1v3.6a2.3 2.3 0 1 0 1.4 2.1V3z"/>'
    ),
}


def escape(value: object) -> str:
    return html.escape(str(value), quote=True)


def plain_text(markup: str) -> str:
    """Markup with tags removed and whitespace collapsed."""
    without_tags = re.sub(r"<[^>]+>", " ", html.unescape(markup))
    return re.sub(r"\s+", " ", without_tags).strip()


def is_figure(text: str) -> bool:
    """True for numeric callouts such as "$0" or "15%"."""
    return bool(re.fullmatch(r"[\d$%+.,]+", text))


def apply_copy_edits(text: str) -> str:
    return _QUALIFIER.sub("", text)


def social_icon(network: str) -> str:
    shape = _SOCIAL_ICONS.get(network, "")
    return f'<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">{shape}</svg>'
