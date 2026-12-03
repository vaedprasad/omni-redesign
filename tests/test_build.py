from __future__ import annotations

import re
import subprocess
import sys

import pytest

from sitegen.build import SiteBuilder
from sitegen.config import ROOT

LOCAL_REFERENCE = re.compile(r'(?:href|src|poster)="(/[^"/][^"]*|/)"')


def pages(site):
    return sorted(site.rglob("index.html"))


def test_every_page_in_the_snapshot_is_built(content, built_site):
    assert len(pages(built_site)) == len(content.pages)
    for page in content.pages.values():
        assert (built_site / page["path"].strip("/") / "index.html").is_file()


def test_no_template_slot_is_left_unfilled(built_site):
    home = (built_site / "index.html").read_text(encoding="utf-8")
    assert "<!--" not in home
    assert "undefined" not in home


def test_every_local_link_and_asset_resolves(built_site):
    broken = set()
    for page in pages(built_site):
        for reference in LOCAL_REFERENCE.findall(page.read_text(encoding="utf-8")):
            path = reference.split("?")[0].split("#")[0].lstrip("/")
            target = built_site / path
            if not (target.is_file() or (target / "index.html").is_file()):
                broken.add(reference)
    assert not broken


def test_scripts_are_loaded_only_where_they_are_needed(built_site):
    home = (built_site / "index.html").read_text(encoding="utf-8")
    branch = (built_site / "find-a-branch" / "index.html").read_text(encoding="utf-8")
    article = (built_site / "about-us" / "index.html").read_text(encoding="utf-8")

    assert "/assets/js/home.js" in home
    assert "/assets/js/home.js" not in article
    assert "leaflet.js" in branch and 'integrity="sha256-' in branch
    assert "leaflet" not in article


def test_the_build_is_reproducible(content, built_site, tmp_path):
    SiteBuilder(content).build(tmp_path)
    for page in pages(built_site):
        again = tmp_path / page.relative_to(built_site)
        assert again.read_bytes() == page.read_bytes()


def test_the_tile_key_reaches_the_map_and_nothing_else(content, tmp_path):
    builder = SiteBuilder(content, tile_key="test-key")
    assert 'data-tile-key="test-key"' in builder.render_page("find-a-branch")
    assert "test-key" not in builder.render_page("about-us")
    assert "data-tile-key" not in SiteBuilder(content).render_page("find-a-branch")


def test_a_rebuild_clears_old_files_but_keeps_the_vercel_link(content, tmp_path):
    (tmp_path / ".vercel").mkdir()
    (tmp_path / ".vercel" / "project.json").write_text("{}")
    (tmp_path / "stale.html").write_text("old")

    SiteBuilder(content).build(tmp_path)

    assert (tmp_path / ".vercel" / "project.json").exists()
    assert not (tmp_path / "stale.html").exists()


@pytest.mark.parametrize("target", [ROOT, ROOT.parent])
def test_the_cli_refuses_to_build_over_the_project(target):
    result = subprocess.run(
        [sys.executable, "-m", "sitegen", "--out", str(target)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "refusing to build" in result.stderr
    assert (ROOT / "sitegen").is_dir()
