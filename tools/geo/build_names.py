"""Names for "where am I": streets as polylines, squares, gardens, woods and fields as rings, from OpenStreetMap (ODbL).
Writes public/assets/world/names.json: { streets: [{n, w, p: [x, y, ...]}], areas: [{n, k, r, p: [x, y, ...]}] } in campus metres (x east, y north).
Smaller areas win over larger ones, so they come first. `zh` is given where a plain description translates; proper names stay as they are."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import osm
from shapely.geometry import LineString, Polygon, box
from shapely.ops import linemerge, unary_union
BOX = box(-1100, -900, 1300, 1400); CORE = box(-640, -520, 860, 1000)
d = osm.load(); streets, areas = {}, []
WIDTH = {"primary": 16, "secondary": 14, "tertiary": 11, "residential": 8, "unclassified": 7, "living_street": 7, "service": 5, "pedestrian": 6, "footway": 4, "path": 3, "cycleway": 4, "tertiary_link": 8}
SHORT = lambda n: re.sub(r"\s+(Northeast|NE)$", "", n)
for i, (refs, t) in d["ways"].items():
    n, h = t.get("name"), t.get("highway")
    if not n or h not in WIDTH: continue
    c = osm.coords(d, refs)
    if len(c) < 2: continue
    l = LineString(c).intersection(BOX)
    if l.is_empty: continue
    for name in {SHORT(n.split(";")[0])}: streets.setdefault(name, []).append((WIDTH[h], l))
out = []
for n, ls in sorted(streets.items()):
    g = unary_union([l for _, l in ls]); g = linemerge(g) if g.geom_type == "MultiLineString" else g; w = max(w for w, _ in ls)
    for l in getattr(g, "geoms", [g]):
        if l.length < 8: continue
        l = l.simplify(0.5); out.append({"n": n, "w": w, "p": [round(v, 1) for xy in l.coords for v in xy]})
# Named open spaces. The large lawn between the first buildings has only the word "Quadrangle" on the map; everybody calls it the Quad.
RENAME = {"Quadrangle": ("Emory Quadrangle", "Emory 主草坪（Quad）"), "Mcdonough Plaza": ("McDonough Plaza", None), "Baker Woodland": ("Baker Woodland", "Baker 林地"), "Lullwater Preserve": ("Lullwater Preserve", "Lullwater 自然保护区")}
KIND = {"garden": "garden", "flowerbed": "garden", "grass": "lawn", "park": "park", "wood": "wood", "pitch": "field", "track": "field", "parking": "parking", "theatre": "theatre", "fountain": "plaza", "pedestrian": "plaza"}
for key, tags, p in osm.polygons(d, lambda t: bool(t.get("name")) and not t.get("building")):
    k = next((KIND[t] for t in (tags.get("leisure"), tags.get("landuse"), tags.get("natural"), tags.get("amenity"), tags.get("highway")) if t in KIND), None)
    if not k or not p.intersects(CORE): continue
    en, zh = RENAME.get(tags["name"], (tags["name"], None)); q = p.intersection(BOX).simplify(0.6)
    for g in getattr(q, "geoms", [q]):
        if g.geom_type != "Polygon" or g.area < 30: continue
        areas.append({"n": en, **({"zh": zh} if zh else {}), "k": k, "r": round(g.area), "p": [round(v, 1) for xy in g.exterior.coords[:-1] for v in xy]})
areas.sort(key=lambda a: a["r"])
json.dump({"about": "Street and place names from OpenStreetMap, (c) OpenStreetMap contributors, ODbL 1.0", "streets": out, "areas": areas}, open(os.path.join(osm.ROOT, "public/assets/world/names.json"), "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))
print(len(out), "street pieces", len({s["n"] for s in out}), "names;", len(areas), "areas"); [print(a["n"], a.get("zh", ""), a["k"], a["r"]) for a in areas]
