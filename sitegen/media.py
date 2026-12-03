"""Swaps some of the live site's images for the redesign's own.

Both swaps run over a finished page, so they also catch images that sit inside
extracted rich text.
"""

from __future__ import annotations

import re

from sitegen.config import UPLOADS_URL

# Blog artwork on the live site -> a public-domain U.S. government photograph
# in public/assets/photo (sources in CREDITS.md). Keys are regular expressions
# matched against the upload's URL.
PHOTOS = {
    "024c76de": "vets",
    "d3f2e8de": "repair",
    "7c58032c": "extra",
    "8ed10cab": "valoan",
    "bafa4f24": "budget",
    "HOL26-BLOG": "holiday",
    "HOLPLANBLOG26": "holiday",
    "8814b005": "mla",
    "5af735a7": "makemoney",
    r"2026/08/image-6\.": "dawn",
    r"2026/08/image-10\.": "carrier",
    r"2026/11/image-56\.": "debt",
}

# Icon files on the live site -> the redrawn icon in templates/icons.json.
# They are inlined as SVG so they pick up the page's text color.
ICONS = {
    "Icon-Group.svg": "fast",
    "Icon-Group-1.svg": "sameday",
    "fi_9375390.svg": "excellent",
    "Icon-Group-2.svg": "mla",
    "Vector.svg": "army",
    "army-loans-2.svg": "army",
    "navy.svg": "navy",
    "navy-loans-3.svg": "navy",
    "air-force.svg": "airforce",
    "air-force-2.svg": "airforce",
    "marines.svg": "marines",
    "Marines-Loans.svg": "marines",
    "coast-guard.svg": "coast",
    "Coast-Guard.svg": "coast",
    "spaceforce.svg": "space",
    "Space-Force.svg": "space",
    "career-retired.svg": "retired",
    "CR-3.svg": "retired",
    "DOD-SVG-2-01.svg": "dod",
    "DOD-SVG-2-2.svg": "dod",
}

_UPLOAD = r"https?://(?:www\.)?omnimilitaryloans\.com/wp-content/uploads/"
_PHOTO_URL = re.compile(_UPLOAD + r"[^\"'\s)]*?(?:" + "|".join(PHOTOS) + r")[^\"'\s),]*")
_ICON_IMG = re.compile(
    r'<img src="' + re.escape(UPLOADS_URL) + r"/\d{4}/\d{2}/"
    r"(" + "|".join(re.escape(name) for name in ICONS) + r')"[^>]*>'
)
_ICON_SVG = (
    '<svg class="fi fi-n fi-in" viewBox="0 0 64 64" fill="none" stroke="currentColor"'
    ' stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    "{paths}</svg>"
)


def replace_photos(page: str) -> str:
    def local_photo(match: re.Match) -> str:
        url = match.group(0)
        for pattern, name in PHOTOS.items():
            if re.search(pattern, url):
                return f"/assets/photo/{name}.jpg"
        return url

    return _PHOTO_URL.sub(local_photo, page)


def inline_icons(page: str, icons: dict) -> str:
    return _ICON_IMG.sub(
        lambda match: _ICON_SVG.format(paths=icons[ICONS[match.group(1)]]),
        page,
    )
