"""Read the saved OpenStreetMap extracts (ODbL) once and hand out nodes, ways and relations in campus metres."""
import os, pickle, sys
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from common import to_local
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(ROOT, ".cache", "raw", "osm"); PKL = os.path.join(ROOT, ".cache", "geo", "osm.pkl")
# Where the map is wrong about what a way is and somebody has looked closer.
RETAG = {1309209066: dict(highway="pedestrian")}  # between the two houses of The Ridge: a broad paved walk with a hedge along it, no street (aerial photo of October 2025)


def load(files=("main", "w", "e", "s", "n")):
    if os.path.exists(PKL): return retag(pickle.load(open(PKL, "rb")))
    ids, lon, lat, ntags, ways, rels = {}, [], [], {}, {}, {}
    for f in files:
        for el in ET.parse(os.path.join(RAW, f"map_{f}.osm")).getroot():
            tags = {t.get("k"): t.get("v") for t in el.findall("tag")}
            if el.tag == "node":
                i = int(el.get("id"))
                if i not in ids: ids[i] = len(lon); lon.append(float(el.get("lon"))); lat.append(float(el.get("lat")))
                if tags: ntags[i] = tags
            elif el.tag == "way": ways.setdefault(int(el.get("id")), ([int(n.get("ref")) for n in el.findall("nd")], tags))
            elif el.tag == "relation": rels.setdefault(int(el.get("id")), ([(m.get("type"), int(m.get("ref")), m.get("role")) for m in el.findall("member")], tags))
    x, y = to_local(np.array(lon), np.array(lat))
    d = dict(ids=ids, xy=np.c_[x, y], ntags=ntags, ways=ways, rels=rels)
    pickle.dump(d, open(PKL, "wb")); return retag(d)


def retag(d):
    for i, t in RETAG.items():
        if i in d["ways"]: d["ways"][i] = (d["ways"][i][0], t)
    return d


def coords(d, refs): return [tuple(d["xy"][d["ids"][r]]) for r in refs if r in d["ids"]]


def polygons(d, test):
    """Yield (osm id, tags, shapely polygon) for closed ways and multipolygon relations whose tags pass `test`."""
    from shapely.geometry import Polygon, LineString
    from shapely.ops import polygonize, unary_union
    for i, (refs, t) in d["ways"].items():
        if test(t) and len(refs) > 3 and refs[0] == refs[-1]:
            c = coords(d, refs)
            if len(c) > 3:
                p = Polygon(c); p = p if p.is_valid else p.buffer(0)
                if not p.is_empty: yield f"way/{i}", t, p
    for i, (mem, t) in d["rels"].items():
        if t.get("type") in ("multipolygon", "building") and test(t):
            rings = {"outer": [], "inner": []}
            for ty, r, role in mem:
                if ty == "way" and r in d["ways"] and role in ("outer", "inner", "", "outline"):
                    c = coords(d, d["ways"][r][0])
                    if len(c) > 1: rings["inner" if role == "inner" else "outer"].append(LineString(c))
            o = unary_union(list(polygonize(unary_union(rings["outer"])))) if rings["outer"] else None
            if o is None or o.is_empty: continue
            if rings["inner"]: o = o.difference(unary_union(list(polygonize(unary_union(rings["inner"])))))
            yield f"relation/{i}", t, o
