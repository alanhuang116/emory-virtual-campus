"""The houses on the map against the houses of the campus.  build_paths.py draws what data/geo/buildings.json knew on its day; outlines that only the lidar had found (ids lidar/...) and that the list has given up since
were groups of trees, a bridge, or a part of a house that has been built by hand in the meantime.  Where the campus has a house there (public/assets/buildings/tops.bin.gz, one square metre a cell) and no other
outline covers it, the outline is cut to that house; everything else goes.  Otherwise the map shows houses that nobody finds, and answers "that is a roof" to whoever wants to go there.
  The heights come from the lidar of 2018 and are wrong where a house was built or pulled down since, or where a tower is a small part of it: those are taken from the houses of the campus.  The drone writes them beside the names.
  What has a name but no house in the campus (a parking deck under a hall, an energy plant under a terrace) loses the name.

  python tools/geo/houses_on_map.py [--dry]     after build_paths.py, and after pack.mjs when a house has been added; running it twice changes nothing
"""
import gzip, json, os, struct, sys
import numpy as np
from scipy import ndimage as nd
from shapely import STRtree, box, contains_xy
from shapely.geometry import Polygon
from shapely.ops import unary_union

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); MAP = os.path.join(ROOT, "public", "assets", "world", "map.json")
LEAST = 60  # m2 that are worth an outline
MUCH = 2.5  # metres that a height may be wrong
SHOPS = {"Bank of America", "SunTrust"}  # names of shops beside the campus: they change faster than this list, and the campus advertises for nobody


def houses():
    """x of the west edge, z of the north edge, and for every square metre the top of what stands or hangs there, -1000 where nothing does (the format: src/play/drone/roofs.ts)."""
    raw = gzip.decompress(open(os.path.join(ROOT, "public", "assets", "buildings", "tops.bin.gz"), "rb").read()); tx, tz = struct.unpack_from("<II", raw, 0); x0, z0 = struct.unpack_from("<ff", raw, 8); m = struct.unpack_from("<I", raw, 20)[0]; n = m * 256
    table = np.frombuffer(raw, "<u2", tx * tz, 24); body = np.frombuffer(raw, "u1", n * 6, 24 + 2 * tx * tz); L = []
    for l in range(3):  # the top of what stands, the underside and the top of what hangs
        o = l * n * 2; z = body[o:o + n].astype(np.int32) | body[o + n:o + 2 * n].astype(np.int32) << 8; a = np.where(z & 1, -((z + 1) >> 1), z >> 1).reshape(m, 16, 16); a[:, 0, 0] -= 200; a[:, :, 0] = np.cumsum(a[:, :, 0], 1); a = np.cumsum(a, 2); w = np.full((tz * 16, tx * 16), -1e3)
        for i in np.nonzero(table)[0]: r, c = divmod(int(i), tx); q = a[table[i] - 1]; w[r * 16:r * 16 + 16, c * 16:c * 16 + 16] = np.where(q > -200, q / 2, -1e3)
        L.append(w)
    return x0, z0, L


def heights(m, x0, z0, L):
    """Corrects `h`, the metres from the ground beside a house to its top. That is the height all but three hundredths of its roof lie below, without what is less than three metres wide (the lamps of a parking deck); a tower of a dozen square metres or more counts to where it is two metres wide."""
    top = np.maximum(L[0], L[2]); wide, broad = (np.maximum.reduce([np.roll(nd.minimum_filter(top, size=k), (a, b), (0, 1)) for a in range(-o, k - o) for b in range(-o, k - o)]) for k, o in ((2, 1), (3, 1))); changed = []; ground = np.load(os.path.join(ROOT, ".cache", "ground", "heights.npz"))["z"]
    for b in m["buildings"]:
        q = Polygon(b["ring"], b["holes"]).buffer(0); W, S, E, N = q.bounds; x, y = np.meshgrid(np.arange(np.floor(W) + .5, E + 1), np.arange(np.floor(S) + .5, N + 1)); c, r = np.floor(x - x0).astype(int), np.floor(-y - z0).astype(int); on = (c >= 0) & (r >= 0) & (c < top.shape[1]) & (r < top.shape[0]) & contains_xy(q, x, y)
        if not on.any(): continue
        t, d = np.full(on.shape, -1e3), np.full(on.shape, -1e3); t[on], d[on] = np.where(broad > -900, broad, top)[r[on], c[on]], wide[r[on], c[on]]
        if (t[on] > -900).mean() < .6: b["name"] = None; continue  # below the ground, or a walk by now: a name in the air would point at nothing
        g = float(np.median([ground[int(np.clip(960 - v, 0, 1440)), int(np.clip(u + 620, 0, 1440))] for u, v in b["ring"]])); high = float(np.percentile(t[t > -900], 97)); lab, k = nd.label(d > high + 1.5, np.ones((3, 3))); n = np.bincount(lab.ravel(), minlength=k + 1)
        high = max([high] + [float(d[lab == i].max()) for i in range(1, k + 1) if n[i] >= 12]) - g
        if abs(high - b["h"]) > MUCH and high > 2: changed.append((b["name"], b["h"], round(high, 1))); b["h"] = round(high, 1)
    return changed


def main():
    m = json.load(open(MAP, encoding="utf8")); known = {b["id"] for b in json.load(open(os.path.join(ROOT, "data", "geo", "buildings.json"), encoding="utf8"))}
    # built by hand, but no houses: one walks on them
    decks = [q["bbox"] for q in json.load(open(os.path.join(ROOT, "public", "assets", "buildings", "buildings.json"), encoding="utf8")) if q["slug"].endswith(("bridge", "-garden", "-wetlands"))]
    x0, z0, L = houses(); full = np.maximum(L[0], L[2]) > -900; good = [Polygon(b["ring"]).buffer(.8) for b in m["buildings"] if b["id"] in known]; tree = STRtree(good); out, gone, cut = [], 0, []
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
    print(len(m["buildings"]), "outlines,", gone, "without a house taken away, cut to their houses:", cut, "->", len(out)); m["buildings"] = out; named = heights(m, x0, z0, L); print(len(named), "heights corrected, of houses with a name:", *(f"\n   {n}: {a} -> {b} m" for n, a, b in named if n))
    for b in out:
        if b["name"] and (b["name"] in SHOPS or b["name"].isdigit()): b["name"] = None
    if "--dry" not in sys.argv: json.dump(m, open(MAP, "w", encoding="utf8", newline="\n"), ensure_ascii=False, separators=(",", ":"))


main()
