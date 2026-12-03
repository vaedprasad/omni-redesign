"""Build the data behind the branch map.

Branch offices come from the live "Find a Branch" page, which already carries
each office's address and coordinates. The military installations near each
office come from the US Census Bureau's TIGERweb service, which publishes
installation boundaries as public data.

Writes ``content/branch_map.json``.
"""

from __future__ import annotations

import argparse
import html
import json
import math
import re
import urllib.parse
import urllib.request
from pathlib import Path

from tools import CONTENT_DIR, SNAPSHOT_DIR, USER_AGENT

TIGERWEB_URL = (
    "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb"
    "/Special_Land_Use_Areas/MapServer/3/query"
)
SOURCE = "US Census Bureau TIGERweb, Special Land Use Areas / Military Installations"

BRANCH = re.compile(r"<poi address='([^']*)'[^>]*point='([-\d.]+),([-\d.]+)'")
SEARCH_RADIUS_MILES = 25
# Past this distance an installation's center says little about where it is
# relative to the branch, so the pin goes on its nearest edge instead.
FAR_CENTER_MILES = 20
OUTLINE_POINTS = 120
EARTH_RADIUS_MILES = 3958.8


def miles_between(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance between two points."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    half_dphi = (phi2 - phi1) / 2
    half_dlambda = math.radians(lng2 - lng1) / 2
    a = math.sin(half_dphi) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(half_dlambda) ** 2
    return 2 * EARTH_RADIUS_MILES * math.asin(math.sqrt(a))


def read_branches(find_a_branch_html: str) -> list:
    """Branch offices listed on the live page, without duplicates."""
    branches = {}
    for address, lat, lng in BRANCH.findall(find_a_branch_html):
        address = html.unescape(address)
        branches.setdefault(address, {"address": address, "lat": float(lat), "lng": float(lng)})
    return list(branches.values())


def installations_near(lat: float, lng: float) -> list:
    """Installations within the search radius, as TIGERweb features."""
    query = {
        "f": "json",
        "geometry": f"{lng},{lat}",
        "geometryType": "esriGeometryPoint",
        "inSR": 4326,
        "spatialRel": "esriSpatialRelIntersects",
        "distance": SEARCH_RADIUS_MILES,
        "units": "esriSRUnit_StatuteMile",
        "outFields": "NAME",
        "returnGeometry": "true",
        "outSR": 4326,
        "maxAllowableOffset": 0.003,
    }
    request = urllib.request.Request(
        TIGERWEB_URL,
        data=urllib.parse.urlencode(query).encode(),
        headers={"User-Agent": USER_AGENT},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response).get("features", [])


def place(feature: dict, lat: float, lng: float) -> dict:
    """Where to pin an installation and how to outline it.

    An installation can be several separate areas. The one closest to the
    branch is the one that gets drawn.
    """
    closest = None
    for ring in feature["geometry"]["rings"]:
        distance, edge_lng, edge_lat = min((miles_between(lat, lng, y, x), x, y) for x, y in ring)
        pin_lng = sum(x for x, _ in ring) / len(ring)
        pin_lat = sum(y for _, y in ring) / len(ring)
        if miles_between(lat, lng, pin_lat, pin_lng) > FAR_CENTER_MILES:
            pin_lng, pin_lat = edge_lng, edge_lat
        if closest is None or distance < closest[0]:
            closest = (distance, pin_lat, pin_lng, ring)

    _, pin_lat, pin_lng, ring = closest
    step = max(1, len(ring) // OUTLINE_POINTS)
    return {
        "name": feature["attributes"]["NAME"],
        "lat": pin_lat,
        "lng": pin_lng,
        "outline": [[round(y, 4), round(x, 4)] for x, y in ring][::step],
        "near": [],
    }


def build(find_a_branch_html: str) -> dict:
    branches = read_branches(find_a_branch_html)
    bases: dict = {}
    for branch in branches:
        branch["near"] = []
        for feature in installations_near(branch["lat"], branch["lng"]):
            name = feature["attributes"]["NAME"]
            if name not in bases:
                bases[name] = place(feature, branch["lat"], branch["lng"])
            bases[name]["near"].append(branch["address"])
            branch["near"].append(name)
        print(f"{branch['address']}: {len(branch['near'])} installations nearby")
    return {"branches": branches, "bases": list(bases.values()), "source": SOURCE}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--snapshot", type=Path, default=SNAPSHOT_DIR)
    parser.add_argument("--out", type=Path, default=CONTENT_DIR)
    args = parser.parse_args()

    page = (args.snapshot / "html" / "find-a-branch.html").read_text(encoding="utf-8")
    data = build(page)
    (args.out / "branch_map.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print(f"{len(data['branches'])} branches, {len(data['bases'])} installations")


if __name__ == "__main__":
    main()
