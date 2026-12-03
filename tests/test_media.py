from __future__ import annotations

from sitegen.config import PUBLIC_DIR, UPLOADS_URL
from sitegen.media import ICONS, PHOTOS, inline_icons, replace_photos


def test_every_size_of_a_replaced_photo_points_at_the_local_file():
    page = (
        f'<img src="{UPLOADS_URL}/2026/03/8814b005-cover.png">'
        f'<img src="{UPLOADS_URL}/2026/03/8814b005-cover-300x200.png">'
    )
    assert replace_photos(page) == (
        '<img src="/assets/photo/mla.jpg"><img src="/assets/photo/mla.jpg">'
    )


def test_numbered_uploads_match_exactly():
    assert replace_photos(f"{UPLOADS_URL}/2026/08/image-6.png") == "/assets/photo/dawn.jpg"


def test_other_uploads_are_left_alone():
    page = f'<img src="{UPLOADS_URL}/2026/08/image-60.png">'
    assert replace_photos(page) == page


def test_every_replacement_photo_exists():
    for name in set(PHOTOS.values()):
        assert (PUBLIC_DIR / "assets" / "photo" / f"{name}.jpg").is_file()


def test_icon_images_are_inlined_as_svg(content):
    page = f'<figure><img src="{UPLOADS_URL}/2026/02/navy.svg" alt="" loading="lazy"></figure>'
    inlined = inline_icons(page, content.icons)
    assert inlined.startswith('<figure><svg class="fi fi-n fi-in"')
    assert content.icons["navy"] in inlined
    assert "<img" not in inlined


def test_every_mapped_icon_is_drawn(content):
    assert set(ICONS.values()) <= set(content.icons)
