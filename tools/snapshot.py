"""Download the live site's public pages into ``.cache/snapshot``.

The list of pages comes from the site's own sitemaps. Each page is saved as
HTML, together with the per-page stylesheets that ``tools.layout`` reads::

    .cache/snapshot/
        pages.tsv       url <tab> html/<slug>.html
        html/<slug>.html
        css/post-<id>.css

Pages already on disk are skipped, so an interrupted run can be resumed.
Requests are spaced out to stay polite.
"""

from __future__ import annotations

import argparse
import re
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

from tools import LIVE_ORIGIN, SNAPSHOT_DIR, USER_AGENT

SITEMAPS = ("page-sitemap.xml", "post-sitemap.xml", "branch-location-sitemap.xml")
SITEMAP_URL = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>")
PAGE_STYLESHEET = re.compile(r"""href=['"]([^'"]+/elementor/css/(post-\d+\.css))[^'"]*['"]""")
DELAY_SECONDS = 0.5


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        body = response.read()
    time.sleep(DELAY_SECONDS)
    return body


def page_urls() -> list:
    """Every page listed in the sitemaps, home page first."""
    urls = set()
    for sitemap in SITEMAPS:
        listing = fetch(f"{LIVE_ORIGIN}/{sitemap}").decode("utf-8")
        urls.update(url for url in SITEMAP_URL.findall(listing) if url.startswith(LIVE_ORIGIN))
    return sorted(urls)


def slug_for(url: str) -> str:
    """A file name for a page: ``/a/b/`` becomes ``a__b`` and ``/`` is ``home``."""
    path = urlsplit(url).path.strip("/")
    return path.replace("/", "__") or "home"


def download(out_dir: Path, limit: int = 0, refresh: bool = False) -> int:
    html_dir = out_dir / "html"
    css_dir = out_dir / "css"
    html_dir.mkdir(parents=True, exist_ok=True)
    css_dir.mkdir(parents=True, exist_ok=True)

    urls = page_urls()
    if limit:
        urls = urls[:limit]

    index = []
    for number, url in enumerate(urls, start=1):
        relative_path = f"html/{slug_for(url)}.html"
        destination = out_dir / relative_path
        if refresh or not destination.exists():
            print(f"[{number}/{len(urls)}] {url}")
            destination.write_bytes(fetch(url))
        index.append(f"{url}\t{relative_path}")

        markup = destination.read_text(encoding="utf-8", errors="ignore")
        for stylesheet_url, name in PAGE_STYLESHEET.findall(markup):
            if refresh or not (css_dir / name).exists():
                (css_dir / name).write_bytes(fetch(stylesheet_url))

    (out_dir / "pages.tsv").write_text("\n".join(index) + "\n", encoding="utf-8")
    return len(index)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=SNAPSHOT_DIR)
    parser.add_argument("--limit", type=int, default=0, help="only the first N pages")
    parser.add_argument("--refresh", action="store_true", help="download pages again")
    args = parser.parse_args()

    count = download(args.out, args.limit, args.refresh)
    print(f"{count} pages in {args.out}")


if __name__ == "__main__":
    main()
