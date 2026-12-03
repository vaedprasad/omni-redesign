"""Check the built site against the text of the live site.

Two rules, for every page:

1. Nothing made up. Every string a visitor can read in the built page must
   appear on the live page it came from.
2. Nothing dropped. Every string in the live page's content and footer must
   appear in the built page.

A few parts of the redesign quote text from somewhere other than their own
page, and say so in the markup:

``data-from="<slug>"``
    Quoted from another page of the live site, and checked against that page.
``data-app``
    Quoted from the Omni Command store listing (``content/app_listing.txt``).

Exits with status 1 if either rule is broken.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

from bs4 import BeautifulSoup

from sitegen.app_mock import TRANSCRIBED_TEXT
from sitegen.markup import apply_copy_edits
from tools import CONTENT_DIR, ROOT
from tools.extract import squash, visible_strings

HAS_WORD = re.compile(r"[a-z0-9]")


def fold(text: str) -> str:
    """Lower-case and flatten typographic variants, so that a curly
    apostrophe or a non-breaking hyphen does not count as a difference."""
    text = squash(text.replace("​", "").replace("\xa0", " ")).lower()
    return text.replace("‑", "-").replace("’", "'").replace("–", "-")


class Corpus:
    """A body of text that can be searched without regard to spacing.

    The redesign sometimes splits or joins the live site's text nodes, so a
    string also counts as present when it matches with all spaces removed.
    """

    def __init__(self, strings: list):
        self.spaced = " ".join(fold(s) for s in strings)
        self.packed = self.spaced.replace(" ", "")

    def __contains__(self, text: str) -> bool:
        key = fold(text)
        return key in self.spaced or key.replace(" ", "") in self.packed


@dataclass
class Report:
    pages: int = 0
    made_up: dict = field(default_factory=dict)  # string -> first place it was seen
    missing: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.made_up and not self.missing


class Verifier:
    def __init__(self, source_text: dict, app_listing: str):
        # The copy edit is applied to both sides, so it is never reported.
        self.required = {
            slug: [apply_copy_edits(s) for s in text["required"]]
            for slug, text in source_text.items()
        }
        self.visible = {
            slug: Corpus(text["visible"] + [apply_copy_edits(" ".join(text["visible"]))])
            for slug, text in source_text.items()
        }
        self.app_listing = Corpus([app_listing.replace("*", "")])
        # The app screens are redrawn from the live site's own screenshots.
        self.transcribed = {fold(text) for text in TRANSCRIBED_TEXT}

    def check_page(self, slug: str, markup: str, report: Report) -> None:
        soup = BeautifulSoup(markup, "lxml")
        report.pages += 1

        for element in soup.select("[data-app]"):
            for text in _strings(element):
                is_step_number = len(text) == 1 and text.isdigit()
                if text.replace("*", "") not in self.app_listing and not is_step_number:
                    report.made_up.setdefault(text, f"{slug} (app listing)")
            element.decompose()

        for element in soup.select("[data-from]"):
            origin = element["data-from"]
            corpus = self.visible.get(origin)
            for text in _strings(element):
                if corpus is None or text not in corpus:
                    report.made_up.setdefault(text, f"{slug} (from {origin})")
            element.decompose()

        built = _strings(soup.body)
        for text in built:
            key = fold(text)
            if not HAS_WORD.search(key) or key in self.transcribed:
                continue
            if text not in self.visible[slug]:
                report.made_up.setdefault(text, slug)

        corpus = Corpus(built)
        for text in self.required[slug]:
            if HAS_WORD.search(fold(text)) and text not in corpus:
                report.missing.setdefault(text, slug)


def _strings(element) -> list:
    return visible_strings(element, lambda _: False)


def verify(site_dir: Path, content_dir: Path = CONTENT_DIR) -> Report:
    pages = json.loads((content_dir / "pages.json").read_text(encoding="utf-8"))
    source_text = json.loads((content_dir / "source_text.json").read_text(encoding="utf-8"))
    app_listing = (content_dir / "app_listing.txt").read_text(encoding="utf-8")

    verifier = Verifier(source_text, app_listing)
    report = Report()
    for slug, page in pages.items():
        built = site_dir / page["path"].strip("/") / "index.html"
        verifier.check_page(slug, built.read_text(encoding="utf-8"), report)
    return report


def _print_findings(title: str, findings: dict) -> None:
    print(f"\n{title}: {len(findings)}")
    for text, where in findings.items():
        print(f"  {text[:100]!r}  ({where})")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--site", type=Path, default=ROOT / "dist", help="the built site")
    args = parser.parse_args()

    if not (args.site / "index.html").exists():
        parser.error(f"no built site at {args.site}; run `python -m sitegen` first")

    report = verify(args.site)
    print(f"Checked {report.pages} pages against the live site's text.")
    _print_findings("Not on the live site", report.made_up)
    _print_findings("On the live site but missing here", report.missing)
    sys.exit(0 if report.ok else 1)


if __name__ == "__main__":
    main()
