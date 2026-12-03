from __future__ import annotations

import pytest

pytest.importorskip("bs4")

from bs4 import BeautifulSoup

from tools.branch_map import miles_between, read_branches
from tools.extract import is_hidden_on_desktop, sanitize, visible_strings
from tools.layout import read_layout, strip_at_rules
from tools.snapshot import PAGE_STYLESHEET, SITEMAP_URL, slug_for


def soup(markup: str):
    return BeautifulSoup(markup, "lxml").body


# --- extract -----------------------------------------------------------------


def test_sanitize_keeps_text_and_drops_everything_else():
    fragment = soup(
        '<div><p style="color:red" class="lead">Fast &amp; <a href="/a?x=1&amp;y=2"'
        ' onclick="track()">simple</a><script>track()</script>'
        ' <span data-id="1">loans</span></p><!-- note --><h3 id="t">Rates</h3></div>'
    )
    assert sanitize(fragment.div) == (
        '<p>Fast &amp; <a href="/a?x=1&amp;y=2">simple</a> loans</p><h3>Rates</h3>'
    )


def test_sanitize_can_keep_inline_markup_only():
    fragment = soup("<div><h2>Simple <em>and</em> fast</h2><img src='x.png'></div>")
    assert sanitize(fragment.div, inline_only=True) == "Simple <em>and</em> fast"


def test_content_hidden_on_desktop_is_left_out():
    fragment = soup(
        '<div><p>Shown</p><div class="elementor-hidden-desktop"><p>Phone only</p></div></div>'
    )
    assert sanitize(fragment.div) == "<p>Shown</p>"
    assert visible_strings(fragment, is_hidden_on_desktop) == ["Shown"]


def test_visible_strings_skips_code_and_collapses_whitespace():
    fragment = soup("<div><p>One\n  two</p><style>p{}</style><script>x()</script><p>\xa0</p></div>")
    assert visible_strings(fragment, lambda _: False) == ["One two"]


# --- layout ------------------------------------------------------------------


def test_only_rules_outside_media_queries_count():
    css = (
        ".elementor-element-abc1234{--flex-direction:row;}"
        "@media(max-width:767px){.elementor-element-abc1234{--flex-direction:column;}}"
        ".elementor-element-def5678{--e-con-grid-template-columns:repeat(3, 1fr);}"
        ".elementor-element-0a0a0a0:hover{--flex-direction:column;}"
    )
    assert "@media" not in strip_at_rules(css)
    assert read_layout(css) == {"abc1234": {"dir": "row"}, "def5678": {"grid": 3}}


# --- branch map --------------------------------------------------------------


def test_distance_between_two_cities():
    norfolk, san_diego = (36.85, -76.29), (32.72, -117.16)
    assert miles_between(*norfolk, *san_diego) == pytest.approx(2319, abs=5)
    assert miles_between(*norfolk, *norfolk) == 0


def test_branches_are_read_once_each():
    poi = "<poi address='1 Main St, Norfolk, VA' images='[]' point='36.9,-76.2' props='[]'>"
    assert read_branches(poi + poi) == [
        {"address": "1 Main St, Norfolk, VA", "lat": 36.9, "lng": -76.2}
    ]


# --- snapshot ----------------------------------------------------------------


@pytest.mark.parametrize(
    "url, slug",
    [
        ("https://www.omnimilitaryloans.com/", "home"),
        ("https://www.omnimilitaryloans.com/army-loans/", "army-loans"),
        (
            "https://www.omnimilitaryloans.com/branch-location/norfolk-va/",
            "branch-location__norfolk-va",
        ),
    ],
)
def test_slug_for(url, slug):
    assert slug_for(url) == slug


def test_sitemap_and_stylesheet_patterns():
    sitemap = (
        "<url><loc>https://example.com/a/</loc></url><url><loc> https://example.com/b/ </loc></url>"
    )
    assert SITEMAP_URL.findall(sitemap) == ["https://example.com/a/", "https://example.com/b/"]

    link = (
        "<link rel='stylesheet' href='https://example.com/uploads/elementor/css/post-6.css?ver=1'>"
    )
    assert PAGE_STYLESHEET.findall(link) == [
        ("https://example.com/uploads/elementor/css/post-6.css", "post-6.css")
    ]
