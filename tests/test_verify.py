from __future__ import annotations

import json

import pytest

pytest.importorskip("bs4")

from sitegen.config import CONTENT_DIR
from tools.verify import Corpus, Report, Verifier, fold, verify

PAGE = "<html><body><main>{}</main></body></html>"


@pytest.fixture
def verifier() -> Verifier:
    source_text = {
        "army-loans": {
            "visible": ["Menu", "Army Loans", "THE (ALMOST) 5 STAR MILITARY LENDER", "Apply"],
            "required": ["Army Loans", "THE (ALMOST) 5 STAR MILITARY LENDER"],
        },
        "navy-loans": {"visible": ["Anchors aweigh"], "required": []},
    }
    return Verifier(source_text, app_listing="Pause your card **instantly**")


def check(verifier: Verifier, body: str, slug: str = "army-loans") -> Report:
    report = Report()
    verifier.check_page(slug, PAGE.format(body), report)
    return report


def test_fold_ignores_case_spacing_and_typography():
    assert fold("Omni’s  Same‑Day\xa0Loans") == "omni's same-day loans"


def test_a_corpus_matches_text_that_was_split_or_joined():
    corpus = Corpus(["$", "500", "Same-day funding"])
    assert "$500" in corpus
    assert "same-day FUNDING" in corpus
    assert "$600" not in corpus


def test_a_faithful_page_passes(verifier):
    report = check(verifier, "<h1>Army Loans</h1><p>THE 5 STAR MILITARY LENDER</p>")
    assert report.ok and report.pages == 1


def test_made_up_text_is_reported(verifier):
    report = check(
        verifier, "<h1>Army Loans</h1><p>THE 5 STAR MILITARY LENDER</p><p>Best rates</p>"
    )
    assert report.made_up == {"Best rates": "army-loans"}
    assert not report.missing


def test_dropped_text_is_reported(verifier):
    report = check(verifier, "<h1>Army Loans</h1>")
    assert report.missing == {"THE 5 STAR MILITARY LENDER": "army-loans"}
    assert not report.made_up


def test_quotes_from_another_page_are_checked_against_that_page(verifier):
    body = "<h1>Army Loans</h1><p>THE 5 STAR MILITARY LENDER</p><p data-from='{}'>{}</p>"
    assert check(verifier, body.format("navy-loans", "Anchors aweigh")).ok
    assert check(verifier, body.format("navy-loans", "Semper Fi")).made_up == {
        "Semper Fi": "army-loans (from navy-loans)"
    }
    assert not check(verifier, body.format("no-such-page", "Anchors aweigh")).ok


def test_app_copy_is_checked_against_the_store_listing(verifier):
    body = "<h1>Army Loans</h1><p>THE 5 STAR MILITARY LENDER</p><div data-app>{}</div>"
    assert check(verifier, body.format("<b>1</b> Pause your card instantly")).ok
    assert check(verifier, body.format("Earn cash back")).made_up == {
        "Earn cash back": "army-loans (app listing)"
    }


def test_the_built_site_passes(built_site):
    report = verify(built_site)
    assert report.pages == len(json.loads((CONTENT_DIR / "pages.json").read_text("utf-8")))
    assert report.ok, (report.made_up, report.missing)


def test_tampering_with_a_built_page_is_caught(built_site, tmp_path):
    import shutil

    site = tmp_path / "site"
    shutil.copytree(built_site, site)
    page = site / "about-us" / "index.html"
    markup = page.read_text(encoding="utf-8")
    page.write_text(markup.replace("</main>", "<p>Rates from 1% APR</p></main>"), "utf-8")

    report = verify(site)
    assert report.made_up == {"Rates from 1% APR": "about-us"}
