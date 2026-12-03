"""Builds the whole site into an output directory."""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

from sitegen import home, media, page
from sitegen.branch_map import BranchMap
from sitegen.config import DEFAULT_OUT_DIR, PUBLIC_DIR
from sitegen.content import Content
from sitegen.links import LinkResolver
from sitegen.markup import apply_copy_edits
from sitegen.nodes import NodeRenderer

# Kept between builds: the Vercel project link lives next to the deployed files.
PRESERVED = {".vercel"}


class SiteBuilder:
    def __init__(self, content: Content, tile_key: str = ""):
        self.content = content
        self.links = LinkResolver(p["path"] for p in content.pages.values())
        self.branch_map = BranchMap(content.branch_map, content.pages, self.links, tile_key)
        self.asset_version = _fingerprint(PUBLIC_DIR / "assets")

    def build(self, out_dir: Path = DEFAULT_OUT_DIR) -> int:
        """Write every page and asset to ``out_dir``. Returns the page count."""
        _empty(out_dir)
        shutil.copytree(PUBLIC_DIR, out_dir, dirs_exist_ok=True)
        for slug, source in self.content.pages.items():
            destination = out_dir / source["path"].strip("/") / "index.html"
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(self.render_page(slug), encoding="utf-8")
        return len(self.content.pages)

    def render_page(self, slug: str) -> str:
        source = self.content.pages[slug]
        index = page.site_index(source, self.links)

        if source["kind"] == "home":
            main = self.links.rewrite(apply_copy_edits(home.render()))
            main = main.replace(home.SITE_INDEX_SLOT, index)
            after_main, uses_map = "", False
        else:
            main, uses_map = self._render_main(slug, source)
            after_main = index

        footer = NodeRenderer(self.links, self.content.layout, is_main=False)
        document = page.document(
            source,
            header=page.header(source, self.links),
            main=main,
            after_main=after_main,
            footer=page.footer(footer.render_many(source["footer"])),
            asset_version=self.asset_version,
            uses_map=uses_map,
        )
        document = media.replace_photos(document)
        return media.inline_icons(document, self.content.icons)

    def _render_main(self, slug: str, source: dict) -> tuple:
        renderer = NodeRenderer(
            self.links,
            self.content.layout,
            branch_map=lambda: self.branch_map.render(slug),
        )
        sections = []
        for node in source["main"]:
            inner = renderer.render(node)
            if not inner.strip():
                continue
            classes = "pg-sec" if sections else "pg-sec pg-hero"
            sections.append(
                f'<section class="{classes}"><div class="pg-in">{inner}</div></section>'
            )
        return "".join(sections), renderer.uses_map


def build(out_dir: Path = DEFAULT_OUT_DIR, tile_key: str = "") -> int:
    return SiteBuilder(Content.load(), tile_key).build(out_dir)


def _empty(directory: Path) -> None:
    """Clear a previous build without touching anything in ``PRESERVED``."""
    directory.mkdir(parents=True, exist_ok=True)
    for entry in directory.iterdir():
        if entry.name in PRESERVED:
            continue
        if entry.is_dir() and not entry.is_symlink():
            shutil.rmtree(entry)
        else:
            entry.unlink()


def _fingerprint(directory: Path) -> str:
    """A short hash of the stylesheets and scripts, used to bust caches."""
    digest = hashlib.sha1()
    for path in sorted(directory.rglob("*")):
        if path.suffix in (".css", ".js"):
            digest.update(path.relative_to(directory).as_posix().encode())
            digest.update(path.read_bytes())
    return digest.hexdigest()[:10]
