"""Community-mapped agricultural shops from OpenStreetMap (Overpass API).

Only called when the farmer asks. Results are cached in memory to respect the free service.
Listings are NOT verified businesses and say nothing about stock or authorised products.
The provider URL is configurable (CROPGUARD_OVERPASS_URL) so it can be replaced.
"""

import json
import ssl
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import certifi

from .climate import distance_km
from .settings import OVERPASS_URL, SUPPLIER_LOOKUPS

_CACHE, TTL = {}, 6 * 3600
_TLS = ssl.create_default_context(cafile=certifi.where())  # maintained CA bundle; OS store may be stale
TAGS = ("agrarian", "farm", "garden_centre")


class LookupFailed(RuntimeError):
    pass


def find(latitude, longitude, radius_km=25):
    if not SUPPLIER_LOOKUPS:
        raise LookupFailed("Supplier lookups are turned off on this server.")
    key = (round(latitude, 2), round(longitude, 2), radius_km)
    if key in _CACHE and time.time() - _CACHE[key][0] < TTL:
        return _CACHE[key][1]
    radius = int(radius_km * 1000)
    shops = "|".join(TAGS)
    query = (f'[out:json][timeout:8];(node["shop"~"^({shops})$"](around:{radius},{latitude},{longitude});'
             f'way["shop"~"^({shops})$"](around:{radius},{latitude},{longitude}););out center 40;')
    request = Request(OVERPASS_URL, data=urlencode({"data": query}).encode(),
                      headers={"User-Agent": "CropGuard-student-prototype/0.1"})
    payload = None
    for attempt in range(2):  # the public endpoint asks clients to back off and retry once busy
        try:
            with urlopen(request, timeout=10, context=_TLS) as response:
                payload = json.loads(response.read(2_000_000))
            if payload.get("remark") or not isinstance(payload.get("elements"), list):
                raise LookupFailed("Incomplete map response")
            break
        except Exception as error:  # network, HTTP 429/502/504, malformed response
            if attempt == 1:
                raise LookupFailed(f"OpenStreetMap lookup failed ({error}). The free map service may be busy; "
                                   "please try again in a few minutes.") from error
            time.sleep(3)
    results = []
    for element in payload.get("elements", []):
        lat = element.get("lat", element.get("center", {}).get("lat"))
        lon = element.get("lon", element.get("center", {}).get("lon"))
        tags = element.get("tags", {})
        if lat is None or lon is None:
            continue
        address = ", ".join(tags[k] for k in ("addr:street", "addr:city") if k in tags)
        results.append(dict(name=tags.get("name", "Unnamed agricultural shop"), kind=tags.get("shop"),
                            latitude=lat, longitude=lon, address=address or None,
                            distance_km=round(distance_km(latitude, longitude, lat, lon), 1),
                            osm_url=f"https://www.openstreetmap.org/{element['type']}/{element['id']}"))
    results.sort(key=lambda r: r["distance_km"])
    out = dict(results=results[:25], radius_km=radius_km, provider="OpenStreetMap via Overpass API",
               attribution="© OpenStreetMap contributors (ODbL)", status="community_mapped_unverified")
    _CACHE[key] = (time.time(), out)
    return out
