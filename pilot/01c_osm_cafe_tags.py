"""Step 1c - café service tags from OpenStreetMap (drive-through, takeaway, outdoor seating, internet access).

OSM mappers sometimes record how a café serves its customers. These are declared attributes, like Google's
service list, so 12_cafe_types.py uses them as evidence for the café types (no inference).
Licence: OpenStreetMap contributors, ODbL 1.0 (https://www.openstreetmap.org/copyright).

Query: every node or way tagged amenity=cafe inside the project bounding box (config.BBOX), via the Overpass API.
Run from pilot/:  python 01c_osm_cafe_tags.py
Output: data/raw/osm_cafes_jeddah.csv  (osm_id, name, name_en, lat, lon, drive_through, takeaway, outdoor_seating,
        indoor_seating, internet_access, brand, retrieved)
"""
import datetime as dt
import json
import time
import urllib.parse
import urllib.request

import pandas as pd

from config import BBOX, RAW

ENDPOINTS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
TAGS = ["drive_through", "takeaway", "outdoor_seating", "indoor_seating", "internet_access", "brand"]


def query():
    b = f"{BBOX['ymin']},{BBOX['xmin']},{BBOX['ymax']},{BBOX['xmax']}"
    q = f'[out:json][timeout:120];(node["amenity"="cafe"]({b});way["amenity"="cafe"]({b}););out center tags;'
    for attempt in range(3):
        for url in ENDPOINTS:
            try:
                req = urllib.request.Request(url, data=urllib.parse.urlencode({"data": q}).encode(),
                                             headers={"User-Agent": "senior-project-research-script"})
                return json.load(urllib.request.urlopen(req, timeout=180))["elements"]
            except Exception as e:      # Overpass servers are often busy; try the other one, then wait
                print(f"{url}: {e}")
        time.sleep(30)
    raise SystemExit("Overpass did not answer; try again later")


def main():
    rows = []
    for e in query():
        t = e.get("tags", {})
        lat, lon = (e.get("lat"), e.get("lon")) if e["type"] == "node" else (e["center"]["lat"], e["center"]["lon"])
        rows.append(dict(osm_id=f"{e['type']}/{e['id']}", name=t.get("name"), name_en=t.get("name:en"),
                         lat=lat, lon=lon, **{k: t.get(k) for k in TAGS}))
    d = pd.DataFrame(rows)
    d["retrieved"] = dt.date.today().isoformat()
    d.to_csv(RAW / "osm_cafes_jeddah.csv", index=False, encoding="utf-8-sig")
    print(f"{len(d)} OSM cafés; tagged: " + ", ".join(f"{k} {d[k].notna().sum()}" for k in TAGS))


if __name__ == "__main__":
    main()
