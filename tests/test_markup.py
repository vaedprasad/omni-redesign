from __future__ import annotations

import pytest

from sitegen.markup import apply_copy_edits, escape, is_figure, plain_text


def test_plain_text_drops_tags_and_collapses_whitespace():
    assert plain_text("<h2>Fast &amp;\n  <em>simple</em></h2>") == "Fast & simple"


@pytest.mark.parametrize("text", ["$0", "15%", "1,000+", "4.9"])
def test_figures(text):
    assert is_figure(text)


@pytest.mark.parametrize("text", ["", "$0 fees", "A+", "24/7"])
def test_not_figures(text):
    assert not is_figure(text)


def test_the_rating_headline_loses_its_qualifier():
    assert apply_copy_edits("THE (ALMOST) 5 STAR MILITARY LENDER") == "THE 5 STAR MILITARY LENDER"
    assert apply_copy_edits("Almost there") == "Almost there"


def test_escape_covers_attribute_quotes():
    assert escape('a "b" <c> & d') == "a &quot;b&quot; &lt;c&gt; &amp; d"
