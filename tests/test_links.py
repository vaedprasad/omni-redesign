from __future__ import annotations

import pytest

from sitegen.links import Link, LinkResolver

LIVE = "https://www.omnimilitaryloans.com"


@pytest.fixture
def links() -> LinkResolver:
    return LinkResolver(["/", "/army-loans/", "/branch-location/norfolk-va/"])


@pytest.mark.parametrize(
    "href, expected",
    [
        (f"{LIVE}/army-loans/", Link("/army-loans/")),
        (f"{LIVE}/army-loans", Link("/army-loans/")),
        ("/army-loans/?utm_source=nav#rates", Link("/army-loans/")),
        (LIVE, Link("/")),
        (f"{LIVE}/", Link("/")),
        ("/branch-location/norfolk-va", Link("/branch-location/norfolk-va/")),
    ],
)
def test_links_to_known_pages_become_local(links, href, expected):
    assert links.resolve(href) == expected


@pytest.mark.parametrize(
    "href, url",
    [
        (
            f"{LIVE}/wp-content/uploads/disclosures.pdf",
            f"{LIVE}/wp-content/uploads/disclosures.pdf",
        ),
        ("/not-a-page-we-have/", f"{LIVE}/not-a-page-we-have/"),
        (
            "https://secure.omnimilitaryloans.com/apply",
            "https://secure.omnimilitaryloans.com/apply",
        ),
        ("//cdn.example.com/x.js", "//cdn.example.com/x.js"),
    ],
)
def test_other_links_stay_on_the_live_site(links, href, url):
    assert links.resolve(href) == Link(url, external=True)


@pytest.mark.parametrize("href", ["tel:18005551234", "mailto:help@example.com", "#faq"])
def test_phone_mail_and_fragment_links_are_untouched(links, href):
    assert links.resolve(href) == Link(href)


@pytest.mark.parametrize("href", [None, ""])
def test_missing_href_resolves_to_nothing(links, href):
    assert links.resolve(href) is None


def test_anchor_opens_external_links_in_a_new_tab(links):
    assert links.anchor("/army-loans/", "Army") == '<a href="/army-loans/">Army</a>'
    assert links.anchor("https://example.com/?a=1&b=2", "Out", "btn") == (
        '<a class="btn" href="https://example.com/?a=1&amp;b=2" target="_blank" rel="noopener">'
        "Out</a>"
    )


def test_anchor_without_a_link_is_plain_content(links):
    assert links.anchor(None, "Label") == "Label"
    assert links.anchor(None, "Label", "btn") == '<span class="btn">Label</span>'


def test_rewrite_resolves_every_href_in_a_fragment(links):
    fragment = (
        f'<p><a href="{LIVE}/army-loans/">Army</a> and '
        '<a href="https://example.com/?a=1&amp;b=2">elsewhere</a></p>'
    )
    assert links.rewrite(fragment) == (
        '<p><a href="/army-loans/">Army</a> and '
        '<a href="https://example.com/?a=1&amp;b=2" target="_blank" rel="noopener">elsewhere</a>'
        "</p>"
    )
