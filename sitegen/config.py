"""Paths and constants shared across the generator."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT_DIR = ROOT / "content"
PUBLIC_DIR = ROOT / "public"
TEMPLATES_DIR = ROOT / "templates"
DEFAULT_OUT_DIR = ROOT / "dist"

# Links to pages we have are rewritten to local paths. Everything else on this
# origin (the application, uploads, PDFs) still points at the live site.
LIVE_ORIGIN = "https://www.omnimilitaryloans.com"
UPLOADS_URL = LIVE_ORIGIN + "/wp-content/uploads"
LOGO_URL = UPLOADS_URL + "/2026/02/omni-logo-01.png"

FONTS_URL = (
    "https://fonts.googleapis.com/css2"
    "?family=Archivo:wdth,wght@62..125,300..800"
    "&family=Inter:wght@400;500;600;700"
    "&family=League+Gothic"
    "&display=swap"
)

LEAFLET_URL = "https://unpkg.com/leaflet@1.9.4/dist"
LEAFLET_CSS_SRI = "sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY="
LEAFLET_JS_SRI = "sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo="
