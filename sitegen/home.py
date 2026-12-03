"""The home page.

Inner pages are rendered straight from their content tree. The home page has a
layout of its own, written as a template in ``templates/home.cjs`` and run with
Node. This module runs it and drops the app mocks into the slots it leaves.
"""

from __future__ import annotations

import shutil
import subprocess

from sitegen import app_mock
from sitegen.config import CONTENT_DIR, TEMPLATES_DIR

SLOTS = {
    "<!--mock:duo-->": app_mock.duo,
    "<!--mock:card-->": app_mock.card,
    "<!--mock:account-->": lambda: app_mock.phone("account"),
    "<!--mock:transactions-->": lambda: app_mock.phone("transactions"),
}
SITE_INDEX_SLOT = "<!--site-index-->"


def render() -> str:
    """The home page's main content, with ``SITE_INDEX_SLOT`` left to fill."""
    node = shutil.which("node")
    if node is None:
        raise SystemExit("Node.js is required to render the home page (templates/home.cjs).")
    result = subprocess.run(
        [node, str(TEMPLATES_DIR / "home.cjs"), str(CONTENT_DIR)],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    markup = result.stdout
    for slot, mock in SLOTS.items():
        markup = markup.replace(slot, mock())
    return markup
