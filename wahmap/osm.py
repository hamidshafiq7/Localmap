"""Download OpenStreetMap data and convert it to the compact map format."""
import json
import time
import urllib.parse
import urllib.request

BBOX = (33.720, 72.680, 33.830, 72.820)  # south, west, north, east
SERVERS = ("https://overpass-api.de/api/interpreter",
           "https://overpass.kumi.systems/api/interpreter")
POI_KEYS = ("amenity", "shop", "tourism", "leisure", "office",
            "healthcare", "historic", "place", "railway")
INFO_KEYS = ("name:ur", "phone", "contact:phone", "website", "opening_hours",
             "addr:street", "addr:housenumber", "operator", "religion", "cuisine")


def query():
    box = ",".join(map(str, BBOX))
    ways = "".join(f"way[{k}];" for k in (
        "highway", "building", "landuse", "leisure", "natural", "waterway",
        "railway", "amenity", "shop", "tourism"))
    nodes = "".join(f"node[{k}];" for k in POI_KEYS)
    return f"[out:json][timeout:180][bbox:{box}];({ways}{nodes});out body geom;"


def download():
    body = urllib.parse.urlencode({"data": query()}).encode()
    error = None
    for url in SERVERS * 2:
        try:
            req = urllib.request.Request(
                url, body, {"User-Agent": "wah-cantt-maps/1.0"})
            with urllib.request.urlopen(req, timeout=240) as res:
                return json.load(res)
        except Exception as exc:  # try the next mirror
            error = exc
            time.sleep(10)
    raise RuntimeError(f"Could not download map data: {error}")


def _poi(tags, lat, lon):
    for key in POI_KEYS:
        if key in tags:
            name = tags.get("name") or tags.get("name:en")
            if not name:
                return None
            poi = {"n": name, "c": tags[key].replace("_", " "), "g": key,
                   "la": round(lat, 6), "lo": round(lon, 6)}
            info = {k: tags[k] for k in INFO_KEYS if k in tags}
            if info:
                poi["i"] = info
            return poi
    return None


def _area_kind(tags):
    if "building" in tags:
        return "building"
    if tags.get("natural") == "water" or "waterway" in tags:
        return "water"
    if "railway" in tags:
        return "rail"
    if (tags.get("leisure") in ("park", "garden", "pitch", "golf_course")
            or tags.get("landuse") in ("grass", "forest", "meadow", "farmland",
                                       "recreation_ground", "cemetery")
            or tags.get("natural") in ("wood", "scrub", "grassland")):
        return "green"
    return None


def convert(raw):
    """Overpass JSON -> {meta, nodes, roads, areas, pois}."""
    ids, nodes, roads, areas, pois = {}, [], [], [], []
    for el in raw["elements"]:
        tags = el.get("tags", {})
        if el["type"] == "node":
            poi = _poi(tags, el["lat"], el["lon"])
            if poi:
                pois.append(poi)
            continue
        geom = el.get("geometry")
        if el["type"] != "way" or not geom:
            continue
        pts = [[round(g["lat"], 6), round(g["lon"], 6)] for g in geom]
        if "highway" in tags and tags.get("area") != "yes":
            path = []
            for nid, pt in zip(el["nodes"], pts):
                if nid not in ids:
                    ids[nid] = len(nodes)
                    nodes.append(pt)
                path.append(ids[nid])
            oneway = tags.get("oneway")
            road = {"t": tags["highway"], "p": path}
            if tags.get("name"):
                road["n"] = tags["name"]
            if oneway == "-1":
                road["o"] = -1
            elif (oneway in ("yes", "1", "true")
                  or tags.get("junction") == "roundabout"):
                road["o"] = 1
            if tags.get("access") in ("no", "private"):
                road["x"] = 1
            roads.append(road)
            continue
        kind = _area_kind(tags)
        if kind:
            area = {"k": kind, "p": pts}
            if tags.get("waterway"):
                area["l"] = 1
            areas.append(area)
        poi = _poi(tags, sum(p[0] for p in pts) / len(pts),
                   sum(p[1] for p in pts) / len(pts))
        if poi:
            pois.append(poi)
    meta = {"name": "Wah Cantt", "demo": False,
            "date": raw.get("osm3s", {}).get("timestamp_osm_base", "")[:10]}
    return {"meta": meta, "nodes": nodes, "roads": roads,
            "areas": areas, "pois": pois}
