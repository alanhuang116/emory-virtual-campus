"""The houses on the map against the houses of the campus.  build_paths.py draws what data/geo/buildings.json knew on its day; outlines that only the lidar had found (ids lidar/...) and that the list has given up since
were groups of trees, a bridge, or a part of a house that has been built by hand in the meantime.  Where the campus has a house there (public/assets/buildings/tops.bin.gz, one square metre a cell) and no other
outline covers it, the outline is cut to that house; everything else goes.  Otherwise the map shows houses that nobody finds, and answers "that is a roof" to whoever wants to go there.

  python tools/geo/houses_on_map.py [--dry]     after build_paths.py, and after pack.mjs when a house has been added; running it twice changes nothing
"""
import gzip, json, os, struct, sys
import numpy as np
from shapely import STRtree, box, contains_xy
from shapely.geometry import Polygon
from shapely.ops import unary_union

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); MAP = os.path.join(ROOT, "public", "assets", "world", "map.json")
LEAST = 60  # m2 that are worth an outline


def houses():
    """x of the west edge, z of the north edge, and for every square metre whether a house stands or hangs there (the format: src/play/drone/roofs.ts)."""
    raw = gzip.decompress(open(os.path.join(ROOT, "public", "assets", "buildings", "tops.bin.gz"), "rb").read()); tx, tz = struct.unpack_from("<II", raw, 0); x0, z0 = struct.unpack_from("<ff", raw, 8); m = struct.unpack_from("<I", raw, 20)[0]; n = m * 256
    table = np.frombuffer(raw, "<u2", tx * tz, 24); body = np.frombuffer(raw, "u1", n * 6, 24 + 2 * tx * tz); has = np.zeros((m, 16, 16), bool)
    for l in (0, 2):  # the tops of what stands, and of what hangs
        o = l * n * 2; z = body[o:o + n].astype(np.int32) | body[o + n:o + 2 * n].astype(np.int32) << 8; a = np.where(z & 1, -((z + 1) >> 1), z >> 1).reshape(m, 16, 16); a[:, 0, 0] -= 200; a[:, :, 0] = np.cumsum(a[:, :, 0], 1); has |= np.cumsum(a, 2) > -200
    full = np.zeros((tz * 16, tx * 16), bool)
    for i in np.nonzero(table)[0]: r, c = divmod(int(i), tx); full[r * 16:r * 16 + 16, c * 16:c * 16 + 16] = has[table[i] - 1]
    return x0, z0, full


def main():
    m = json.load(open(MAP, encoding="utf8")); known = {b["id"] for b in json.load(open(os.path.join(ROOT, "data", "geo", "buildings.json"), encoding="utf8"))}
    # built by hand, but no houses: one walks on them
    decks = [q["bbox"] for q in json.load(open(os.path.join(ROOT, "public", "assets", "buildings", "buildings.json"), encoding="utf8")) if q["slug"].endswith(("bridge", "-garden", "-wetlands"))]
    x0, z0, full = houses(); good = [Polygon(b["ring"]).buffer(.8) for b in m["buildings"] if b["id"] in known]; tree = STRtree(good); out, gone, cut = [], 0, []
    for b in m["buildings"]:
        if b["id"] in known: out.append(b); continue
        p = Polygon(b["ring"]).buffer(0); near = [good[i] for i in tree.query(p)]; free = p.difference(unary_union(near)) if near else p; w, s, e, n = p.bounds
        x, y = np.meshgrid(np.arange(np.floor(w) + .5, e), np.arange(np.floor(s) + .5, n)); c, r = np.floor(x - x0).astype(int), np.floor(-y - z0).astype(int); on = (c >= 0) & (r >= 0) & (c < full.shape[1]) & (r < full.shape[0]) & contains_xy(free, x, y); on[on] = full[r[on], c[on]]
        for q in decks: on &= ~((x > q[0]) & (x < q[3]) & (-y > q[2]) & (-y < q[5]))
        deck = sum(p.intersection(box(q[0], -q[5], q[3], -q[2])).area for q in decks)
        if on.sum() > .8 * p.area and deck < 9: out.append(b); continue
        g = unary_union([box(u - .5, v - .5, u + .5, v + .5) for u, v in zip(x[on], y[on])]).buffer(1, join_style=2).buffer(-2, join_style=2).buffer(1, join_style=2).simplify(.9) if on.any() else Polygon(); k = 0
        for q in getattr(g, "geoms", [g]):
            if q.area < LEAST: continue
            ring = [[round(u, 2), round(v, 2)] for u, v in q.exterior.coords[:-1]]; out.append({**b, "id": b["id"] + ("" if not k else f"-{k}"), "ring": ring, "holes": [[[round(u, 2), round(v, 2)] for u, v in h.coords[:-1]] for h in q.interiors if Polygon(h).area > 25]}); k += 1; cut.append((b["id"], round(q.area), [round(v) for v in q.centroid.coords[0]]))
        gone += not k
    print(len(m["buildings"]), "outlines,", gone, "without a house taken away, cut to their houses:", cut, "->", len(out))
    if "--dry" not in sys.argv: m["buildings"] = out; json.dump(m, open(MAP, "w", encoding="utf8", newline="\n"), ensure_ascii=False, separators=(",", ":"))


main()
