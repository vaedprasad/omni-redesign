"""The Omni debit card and Omni Command app screens, drawn in HTML.

The live site shows these as flat images. Here they are rebuilt as markup so
they stay sharp at any size and can be animated. Every word on them is
transcribed from those images.
"""

from __future__ import annotations

from sitegen.config import LOGO_URL

# The text that appears in the source images, for tools/verify.py.
TRANSCRIBED_TEXT = [
    "DEBIT", "ACCOUNT", "PAUSE", "ATM", "PIN",
    "Recent Transaction", "04 APR 2026",
    "Direct deposit", "+ $2,500", "Netflix", "- $15.76",
    "Skyboud Coffee", "- $23.34", "Born and Raised", "- $236.56",
    "Account Information", "Debit Card Information",
    "Card Number", "0000 0000 0000 5218", "Expiry", "CVV", "00/27",
    "Account Number", "4423777010", "Routing Number", "022598880",
]  # fmt: skip

# Image file on the live site -> the mock that replaces it.
REPLACED_IMAGES = {
    "Mask-group-9.png": "duo",
    "Mask-group-10.png": "duo",
    "Frame-1984078687-5-1007x1024-1.png": "duo",
    "Mask-group-5.png": "account",
    "Mask-group-10.jpg": "transactions",
    "Group-12-scaled-1.png": "card",
}

TRANSACTIONS = [
    ("Direct deposit", "+ $2,500", "m-in"),
    ("Netflix", "- $15.76", "m-out"),
    ("Skyboud Coffee", "- $23.34", "m-out"),
    ("Born and Raised", "- $236.56", "m-out"),
]

_CONTACTLESS = (
    '<svg class="m-nfc" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"'
    ' stroke-linecap="round"><path d="M7 8.5a5 5 0 0 1 0 7M10.5 6a8.5 8.5 0 0 1 0 12M14 3.6a12'
    ' 12 0 0 1 0 16.8"/></svg>'
)
_COPY = (
    '<svg class="m-copy" viewBox="0 0 24 24" fill="none" stroke="currentColor"'
    ' stroke-width="1.8"><rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a1 1'
    ' 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3"/></svg>'
)
_SHORTCUTS = [
    (
        "ACCOUNT",
        '<circle cx="12" cy="12" r="8.5"/><path d="M14.6 9.2c-.5-.9-1.5-1.4-2.6-1.4-1.5 0-2.6.8-2.6'
        " 2s1.1 1.7 2.6 2.1 2.6.9 2.6 2.1-1.1 2-2.6 2c-1.2"
        ' 0-2.2-.5-2.7-1.4M12 6.3v1.5M12 16.3v1.5"/>',
    ),
    ("PAUSE", '<circle cx="12" cy="12" r="8.5"/><path d="M10 9v6M14 9v6"/>'),
    (
        "ATM",
        '<rect x="6.5" y="3.5" width="11" height="17" rx="1.5"/><rect x="9" y="6.5" width="6"'
        ' height="4"/><path d="M9.5 14h5M9.5 17h5"/>',
    ),
    ("PIN", '<circle cx="16" cy="8" r="4"/><path d="M13.2 10.8L4 20M7 17l2 2M9.5 14.5l2 2"/>'),
]


def _icon(paths: str) -> str:
    return (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"'
        f' stroke-linecap="round" stroke-linejoin="round">{paths}</svg>'
    )


def _card_face(logo_alt: str = "") -> str:
    return (
        f'{_CONTACTLESS}<span class="m-chip"></span>'
        f'<img class="m-logo" src="{LOGO_URL}" alt="{logo_alt}">'
        '<span class="m-debit">DEBIT</span><span class="m-mc"><i></i><i></i></span>'
    )


def card(extra_class: str = "") -> str:
    classes = f"m-card {extra_class}".strip()
    return (
        f'<div class="{classes}" data-tilt><div class="oc">{_card_face("Omni Financial")}'
        '<span class="m-sheen"></span></div></div>'
    )


def _app_header(highlight_first: bool) -> str:
    shortcuts = "".join(
        f'<span class="m-btn{" on" if highlight_first and index == 0 else ""}">'
        f"{_icon(paths)}<b>{label}</b></span>"
        for index, (label, paths) in enumerate(_SHORTCUTS)
    )
    return (
        f'<div class="m-head"><img class="m-hlogo" src="{LOGO_URL}" alt="">'
        '<span class="m-ava"></span></div>'
        f'<div class="m-mini">{_card_face()}</div>'
        f'<div class="m-btns">{shortcuts}</div>'
    )


def _transactions_screen() -> str:
    rows = "".join(
        f'<p class="m-row {direction}"><span>{name}</span><b>{amount}</b></p>'
        for name, amount, direction in TRANSACTIONS
    )
    return f'<p class="m-sec">Recent Transaction</p><p class="m-date">04 APR 2026</p>{rows}'


def _account_screen() -> str:
    return (
        '<p class="m-title"><i>‹</i>Account Information</p>'
        '<p class="m-h">Debit Card Information</p>'
        '<div class="m-box"><small class="g">Card Number</small>'
        '<b class="m-num">0000 0000 0000 5218</b>'
        '<div class="m-two"><span><small class="g">Expiry</small><b>00/27</b></span>'
        '<span><small class="g">CVV</small><b>00/27</b></span></div></div>'
        '<p class="m-h">Account Information</p>'
        '<div class="m-box m-ring">'
        f"{_copyable('Account Number', '4423777010')}"
        f"{_copyable('Routing Number', '022598880')}"
        "</div>"
    )


def _copyable(label: str, value: str) -> str:
    return f'<div class="m-kv"><span><small>{label}</small><b>{value}</b></span>{_COPY}</div>'


def phone(screen: str = "transactions") -> str:
    """A phone showing either the ``transactions`` or the ``account`` screen."""
    if screen == "transactions":
        header, body = _app_header(highlight_first=True), _transactions_screen()
    else:
        header, body = _app_header(highlight_first=False), _account_screen()
    return (
        '<div class="m-phone"><i class="m-btnside"></i>'
        f'<div class="m-screen">{header}<div class="m-body">{body}</div></div></div>'
    )


def duo() -> str:
    """The phone with the card overlapping it."""
    return f'<div class="m-duo">{phone("transactions")}{card("m-duo-card")}</div>'


def for_image(src: str) -> str | None:
    """The mock that stands in for an image on the live site, if any."""
    kind = REPLACED_IMAGES.get(src.rsplit("/", 1)[-1].split("?")[0])
    if kind is None:
        return None
    if kind == "duo":
        return duo()
    inner = card() if kind == "card" else phone(kind)
    return f'<div class="m-solo">{inner}</div>'
