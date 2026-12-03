"""Scripts that refresh the content snapshot and check the generated site.

Unlike ``sitegen``, these need the packages in ``requirements-dev.txt``.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT_DIR = ROOT / "content"
SNAPSHOT_DIR = ROOT / ".cache" / "snapshot"

LIVE_ORIGIN = "https://www.omnimilitaryloans.com"
USER_AGENT = "site-snapshot/1.0"


def read_index(snapshot_dir: Path = SNAPSHOT_DIR) -> list:
    """The pages in a snapshot as ``(url, relative path)`` pairs."""
    index = snapshot_dir / "pages.tsv"
    if not index.exists():
        raise SystemExit(f"No snapshot at {snapshot_dir}. Run `python -m tools.snapshot` first.")
    rows = index.read_text(encoding="utf-8").splitlines()
    return [tuple(row.split("\t")) for row in rows if row]
