from __future__ import annotations

import pytest

from sitegen.links import LinkResolver
from sitegen.nodes import LONG_HEADING, NodeRenderer


def heading(text: str, tag: str = "h2") -> dict:
    return {"type": "heading", "tag": tag, "html": text}


def container(*children: dict, **fields) -> dict:
    return {"children": list(children), **fields}


@pytest.fixture
def renderer() -> NodeRenderer:
    return NodeRenderer(LinkResolver(["/", "/army-loans/"]), layout={})


def test_the_first_heading_is_set_at_display_size(renderer):
    assert renderer.render(heading("Army Loans", "h1")) == '<h1 class="hx x0">Army Loans</h1>'
    assert renderer.render(heading("Rates")) == '<h2 class="hx x2">Rates</h2>'


def test_only_the_first_h1_heading_stays_an_h1(renderer):
    first = renderer.render(heading("One", "h1"))
    second = renderer.render(heading("Two", "h1"))
    assert first.startswith("<h1") and second.startswith("<h2")


def test_the_footer_never_gets_an_h1():
    footer = NodeRenderer(LinkResolver(["/"]), layout={}, is_main=False)
    assert footer.render(heading("Contact", "h1")) == '<h2 class="hx x1">Contact</h2>'


def test_short_figures_are_set_as_numbers(renderer):
    renderer.render(heading("Title", "h1"))
    assert renderer.render(heading("$0", "h3")) == '<h3 class="hx num">$0</h3>'


def test_a_very_long_heading_reads_as_body_copy(renderer):
    text = "word " * (LONG_HEADING // 5 + 1)
    assert renderer.render(heading(text)).startswith('<p class="hx long">')


def test_an_empty_heading_renders_nothing(renderer):
    assert renderer.render(heading("<span> </span>")) == ""


def test_a_split_dollar_amount_is_rejoined(renderer):
    node = container(heading("$"), heading("500"))
    assert renderer.render(node) == '<p class="hx num">$500</p>'


def test_an_empty_container_renders_nothing(renderer):
    assert renderer.render(container(heading(""), container())) == ""


def test_layout_decides_between_stack_row_and_grid():
    links = LinkResolver(["/"])
    children = [heading("A"), heading("B"), heading("C"), heading("D")]
    layout = {"row": {"dir": "row"}, "grid": {"grid": 2}, "column": {"dir": "column"}}

    def render(**fields) -> str:
        return NodeRenderer(links, layout).render(container(*children, **fields))

    assert render(id="column").startswith('<div class="g">')
    assert render(id="row").startswith('<div class="g row" style="--cols:4">')
    assert render(id="grid").startswith('<div class="g row" style="--cols:2">')
    assert render(kind="loop-grid").startswith('<div class="g row loop" style="--cols:3">')
    assert render(legacy=True).startswith('<div class="g row" style="--cols:4">')


def test_a_row_with_one_filled_child_stays_a_stack():
    renderer = NodeRenderer(LinkResolver(["/"]), {"row": {"dir": "row"}})
    node = container(heading("Only"), heading(""), id="row")
    assert renderer.render(node).startswith('<div class="g">')


def test_links_in_rich_text_are_resolved(renderer):
    node = {
        "type": "rich",
        "html": '<p><a href="https://www.omnimilitaryloans.com/army-loans/">Army</a></p>',
    }
    assert renderer.render(node) == '<div class="rich"><p><a href="/army-loans/">Army</a></p></div>'


def test_buttons_and_lists(renderer):
    button = renderer.render({"type": "button", "text": "Apply & go", "href": "/army-loans/"})
    assert button.startswith('<a class="btn" href="/army-loans/">Apply &amp; go<i')

    menu = {"type": "list", "nav": True, "items": [{"html": "Army", "href": "/army-loans/"}]}
    assert (
        renderer.render(menu) == '<ul class="lst nav"><li><a href="/army-loans/">Army</a></li></ul>'
    )


def test_forms_are_switched_off(renderer):
    form = renderer.render({"type": "form", "fields": ["Email"], "submit": "Send"})
    assert "data-inert" in form
    assert form.count("disabled") == 2


def test_addresses_become_the_branch_map():
    renderer = NodeRenderer(LinkResolver(["/"]), {}, branch_map=lambda: "<div>map</div>")
    assert not renderer.uses_map
    assert renderer.render({"type": "addresses"}) == "<div>map</div>"
    assert renderer.uses_map


def test_unknown_node_types_are_skipped(renderer):
    assert renderer.render({"type": "something-new"}) == ""
