from __future__ import annotations

import shutil

import pytest

from sitegen.build import SiteBuilder
from sitegen.content import Content


@pytest.fixture(scope="session")
def content() -> Content:
    return Content.load()


@pytest.fixture(scope="session")
def built_site(content, tmp_path_factory):
    """The whole site, built once for the test session."""
    if shutil.which("node") is None:
        pytest.skip("Node.js is needed to render the home page")
    out_dir = tmp_path_factory.mktemp("site")
    SiteBuilder(content).build(out_dir)
    return out_dir
