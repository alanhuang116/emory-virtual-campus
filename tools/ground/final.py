"""Finished ground layout: every surface as clean, disjoint polygons, plus the raster of surface classes for the rest of the game.

Input: auto.pkl (layout.py), edits.py, OSM areas, lidar shrubs, trees.  Output: .cache/ground/final.pkl
{patch: {material: MultiPolygon}, road: street surface incl. paved crossings, buildings, chains: walk centrelines with widths} and surface.bin.gz.
"""
import itertools, gzip, json, os, pickle, time, zlib
import numpy as np, shapely, cv2
from scipy import ndimage as ndi
from shapely.geometry import LineString, Polygon, Point, box
from shapely.ops import unary_union
from shapely import affinity
from gcommon import *
import cut, edits, kerbline, osm, surface, wishes
from layout import CORE_BOX, parts, opened, closing
from outline import contours, clean
from ribbon import ribbon
MATS = ["base", "concrete", "brick", "asphalt", "bed", "gravel", "stone", "track", "court", "clay", "sand", "water", "kerb", "turf"]


def trees():
    N = json.load(open(os.path.join(WORLD, "world.json"), encoding="utf8"))["trees"]["count"]; b = gzip.decompress(open(os.path.join(WORLD, "trees.bin.gz"), "rb").read()); f = np.frombuffer(b[:20 * N], np.float32).reshape(5, N); s = np.frombuffer(b[20 * N:22 * N], np.uint8).reshape(2, N)
    return dict(x=f[0], y=-f[1], g=f[2], h=f[3], r=f[4], ever=s[0], setting=s[1])


def tree_rings():
    """Mulch rings chosen by the vegetation module (x, z, radius), with an uneven outline of twelve corners."""
    v = np.frombuffer(gzip.decompress(open(os.path.join(ROOT, "public", "assets", "vegetation", "rings.bin.gz"), "rb").read()), np.float32).reshape(-1, 3).astype(float); r = np.random.default_rng(4); t = np.arange(12) * np.pi / 6; out = []
    for x, z, a in v:
        k = r.normal(0, 1, 6); w = 1 + .07 * (k[0] * np.cos(t) + k[1] * np.sin(t)) + .05 * (k[2] * np.cos(2 * t) + k[3] * np.sin(2 * t)) + .03 * (k[4] * np.cos(3 * t) + k[5] * np.sin(3 * t)); q = t + r.uniform(0, .52); out.append(Polygon(np.c_[x + a * w * np.cos(q), -z + a * w * np.sin(q)]))
    return [p for p in out if abs(p.centroid.x - 100) < 715 and abs(p.centroid.y - 240) < 715]


def houses():
    """Outlines of the buildings: finished models where they really stand, the map elsewhere.  Returns {name: outline}, what the map covers but the model leaves open, and the floors that models bring along."""
    f = os.path.join(WORK, "footprints.pkl"); M = pickle.load(open(f, "rb")) if os.path.exists(f) else {}; B = {o["id"]: Polygon(o["footprint"], o["holes"]).buffer(0) for o in buildings() if o["id"] not in edits.UNDERGROUND}; free = []
    for n, q in M.items():
        if not q["walls"]: continue
        W = unary_union(q["walls"]); old = [B.pop(i) for i in q["ids"] if i in B]; B[n] = W; free += [unary_union(old).difference(W.buffer(.25, join_style="mitre"))] if old else []
    return B, unary_union(free), unary_union([p for q in M.values() for p in q["floors"]])


def ground():
    """The ground of the last run, before it was lowered under floors, with its steps."""
    return cut.Ground(np.load(os.path.join(WORK, "heights.npz"))["raw"], pickle.load(open(os.path.join(WORK, "cuts.pkl"), "rb")))


def doorways(P, B, home, M, W, fields):
    """Paving before every campus door: a level landing that reaches 1.6 m beyond its steps, and where none comes near it a walk to the nearest paving that crosses no house and no wall."""
    H = ground(); D = [d for d in wishes.doors(M) if box(X0 + 4, Y0 + 4, X1 - 4, Y1 - 4).contains(Point(d["x"], d["y"])) and not home.contains(Point(d["x"], d["y"]))]
    pav = unary_union([P["concrete"], P["brick"], P["asphalt"]]); shapely.prepare(pav); wall = B.buffer(-.4).union(W.buffer(.1)); shapely.prepare(wall); R = fill_poly([pav], .5) > 0; R = ndi.binary_erosion(R); con, bri, pads = [], [], []; made = 0
    for d in D:
        a = np.radians(d["heading"]); p, n = np.array([d["x"], d["y"]]), np.array([np.sin(a), np.cos(a)]); t = np.array([n[1], -n[0]]); w = max(d["w"] + .6, 1.6) / 2; q = p + n * 1.8; gap = d["z"] - float(H.height(q[:1], q[1:])[0]); out = 1.25 + (max(0, int(np.ceil(gap / .165 - .1)) - 1) * .32 if .13 < gap < 2.2 else 0) + 1.6
        pad = Polygon([p - n * .3 - t * w, p - n * .3 + t * w, p + n * out + t * w, p + n * out - t * w]); end = LineString([p + n * out - t * w * .8, p + n * out + t * w * .8]); G = [pad]
        if pav.distance(end) > .12:
            c = p + n * (out - .75); i, j = int((Y1 - c[1]) * 2), int((c[0] - X0) * 2); k = 50; v, u = np.nonzero(R[max(i - k, 0):i + k, max(j - k, 0):j + k]); X = np.c_[X0 + .25 + (u + max(j - k, 0)) * .5, Y1 - .25 - (v + max(i - k, 0)) * .5]; e = X - c; r = np.hypot(*e.T); ok = (e @ n > -.25 * r) & (r < 25); X, r = X[ok], r[ok]
            for m in np.argsort(r)[::7][:120]:
                l = LineString([c, X[m] + (X[m] - c) / max(r[m], .1) * .35])
                if not l.buffer(.8).intersects(wall): G.append(l.buffer(.76, cap_style="flat")); made += 1; break
        (bri if P["brick"].distance(G[-1]) < .3 and P["concrete"].distance(G[-1]) > .1 else con).extend(G)
        pads.append((c := p + n * max(out - .5, .8), a, pad))
    more = joined(P, B, W, unary_union(con + bri), pads, H, fields); print("doors", len(D), "straight walks to them", made, "routed walks", len(more)); return unary_union(con + more).difference(B), unary_union(bri).difference(B)


def joined(P, B, W, new, pads, H, fields, reach=48.0):
    """Doors whose paving hangs on nothing: a walk of 1.8 m to the network of walks and streets, round houses and walls and along gentle ground.  The map and the photographs do not show these walks (guessed)."""
    from skimage.graph import MCP_Geometric
    hard = fill_poly([P["concrete"], P["brick"], P["asphalt"], new], .5) > 0; wall = fill_poly([W.buffer(.3)], .5) > 0; house = fill_poly([B.buffer(-.1)], .5) > 0; way = ndi.binary_dilation(hard) & ~wall & ~house; lab, n = ndi.label(way); net = (np.bincount(lab.ravel()) * .25 > 1500); net[0] = False; out = []
    c = np.arange(2880) * .5 + .25; z = H.height(*np.meshgrid(X0 + c, Y1 - c)); g = np.hypot(*np.gradient(ndi.gaussian_filter(z, 1.5), .5)); cost = np.where(hard, .35, 1.0) * (1 + np.minimum((g / .12) ** 2, 14)); near = ndi.distance_transform_edt(~(house | wall)) * .5; cost = np.where(near < 1.2, cost * 4, cost); shut = wall | house | (fill_poly([P["water"], *fields], .5) > 0); shut |= near < .8
    for q, a, pad in pads:
        if pad.difference(B).area < 1.2: continue
        i, j = int((Y1 - q[1]) * 2), int((q[0] - X0) * 2); w = slice(max(i - 2, 0), i + 3), slice(max(j - 2, 0), j + 3)
        if net[lab[w]].any(): continue
        k = int(reach * 2); r0, c0 = max(i - k, 0), max(j - k, 0); s = slice(r0, i + k), slice(c0, j + k); C = cost[s].copy(); bad = shut[s].copy(); own = fill_box(pad.buffer(.6), r0, c0, bad.shape); C[bad & ~own] = -1; m = MCP_Geometric(C); D, _ = m.find_costs([(i - r0, j - c0)]); t = np.where(net[lab[s]], D, np.inf); e = np.unravel_index(int(np.argmin(t)), t.shape)
        if not np.isfinite(t[e]) or t[e] > 2 * 160: print("  no way to the door at", np.round(q, 1)); continue
        p = np.array(m.traceback(e), float); p = np.c_[X0 + (p[:, 1] + c0) * .5 + .25, Y1 - (p[:, 0] + r0) * .5 - .25]
        for sig in (5, 3, 1.5, .5):
            v = p.copy(); f = np.pad(p, ((40, 40), (0, 0)), mode="reflect", reflect_type="odd") if len(p) > 41 else np.vstack([np.repeat(p[:1], 40, 0), p, np.repeat(p[-1:], 40, 0)]); v = ndi.gaussian_filter1d(f, sig, axis=0)[40:-40]; v[0], v[-1] = p[0], p[-1]; l = LineString(v)
            if l.difference(pad.buffer(.5)).distance(B) > .75 and not l.difference(pad.buffer(.5)).buffer(.8).intersects(W): break
        l = LineString(v).simplify(.12); d = np.array(l.coords); u = (d[-1] - d[-2]) / np.hypot(*(d[-1] - d[-2])); l = LineString([*d, d[-1] + u * .5]); walk = l.buffer(.9, join_style="round", cap_style="flat"); out.append(walk); print(f"  walk of {l.length:.0f} m to the door at {np.round(q, 1).tolist()}"); f = fill_box(walk, r0, c0, bad.shape); way[s] |= f & ~shut[s]; lab[s][f] = lab[s][e]
    return out


def fill_box(g, r0, c0, shape):
    """Raster (0.5 m) of a polygon in a window of the core that starts at row r0, column c0."""
    m = np.zeros(shape, np.uint8); b = parts(g)
    for p in b: cv2.fillPoly(m, [np.rint((np.asarray(p.exterior.coords)[:, :2] - [X0, Y1]) * [2, -2] * 16 - 8 - np.array([c0, r0]) * 16).astype(np.int32)], 1, shift=4)
    return m > 0


def slivers(g, W, thin=.55, least=12.0):
    """A walk that was drawn a little too wide does not climb the wall beside it: narrow or small bits that a wall cuts off go."""
    out = []; gone = 0.; w = shapely.get_parts(W); tr = shapely.STRtree(w)
    for p in parts(g):
        i = tr.query(p, predicate="intersects")
        if not len(i): out.append(p); continue
        q = parts(p.difference(unary_union(w[i]).buffer(.02, cap_style="flat"))); most = max((x.area for x in q), default=0); keep = [x for x in q if x.area == most or not (x.area < least or x.buffer(-thin).is_empty)]; gone += sum(x.area for x in q) - sum(x.area for x in keep); out.append(unary_union([x.buffer(.025, join_style="mitre") for x in keep]).intersection(p) if len(keep) < len(q) else p)
    return unary_union(out), gone


def _many(q): q = [p for g in q for p in parts(g)]; return shapely.multipolygons(q) if len(q) else Polygon()


def without(G, g):
    """G minus g, worked out only for the pieces of G that g touches."""
    if G.is_empty or g.is_empty: return G
    q = shapely.get_parts(G); shapely.prepare(g); k = shapely.intersects(q, g); return _many([*q[~k], *shapely.difference(q[k], g)]) if k.any() else G


def together(G, g):
    """G and g in one, worked out only for the pieces of G that g touches."""
    if G.is_empty or g.is_empty: return g if G.is_empty else G
    q = shapely.get_parts(G); shapely.prepare(g); k = shapely.intersects(q, g); return _many([*q[~k], unary_union([*q[k], g])])


def rims(P, B, keep):
    """A strip of a bed narrower than 40 cm between paving and the wall of a house is paved like its neighbour; what a modeller wants planted (keep) stays."""
    bed = P["bed"]; near = B.buffer(.06); shapely.prepare(near); shapely.prepare(keep); T = {m: parts(P[m]) for m in ("concrete", "brick", "stone")}; tr = {m: shapely.STRtree(v) for m, v in T.items()}; got = {m: [] for m in T}
    for p in [p for b in parts(bed) if near.intersects(b) for p in parts(b.difference(b.buffer(-.2, join_style="mitre").buffer(.22, join_style="mitre")))]:
        if p.area < .01 or not p.intersects(near) or keep.contains(p.representative_point()): continue
        q = p.buffer(.04, quad_segs=1); a = {m: sum(q.intersection(T[m][i]).area for i in tr[m].query(q)) for m in T}; m = max(a, key=a.get)
        if a[m] > .004 * p.length: got[m].append(p.buffer(.012, join_style="mitre").difference(B))
    new = unary_union([q for v in got.values() for q in v]); P = dict(P); P["bed"] = without(bed, new)
    for m, v in got.items():
        if v: P[m] = together(P[m], unary_union([q.difference(unary_union([T[k][i] for k in T if k != m for i in tr[k].query(q)])) for q in v]))
    print("strips of beds along walls that are paved now:", sum(map(len, got.values())), round(new.area, 1), "m2"); return P


def pits(P):
    """Trees that stand in paving (tools/vegetation/pits.json): square openings on plazas, round ones elsewhere; several close together become one planted strip."""
    f = os.path.join(ROOT, "tools", "vegetation", "pits.json"); out = []; T = np.array(json.load(open(f))) if os.path.exists(f) else np.zeros((0, 3)); q = shapely.points(T[:, 0], -T[:, 1]); plaza = unary_union([P["concrete"], P["brick"]]); shapely.prepare(plaza); seg = np.concatenate([np.stack([np.asarray(r.coords)[:-1, :2], np.asarray(r.coords)[1:, :2]], 1) for g in parts(plaza) for r in [g.exterior, *g.interiors]]); mid = seg.mean(1); d = seg[:, 1] - seg[:, 0]; L = np.hypot(*d.T)
    for (x, z, r), p in zip(T, q):
        if plaza.contains(p.buffer(r)): e = np.hypot(*(mid - [x, -z]).T); w = np.where(e < 25, L ** 1.5, 0); a = np.angle((w * np.exp(4j * np.arctan2(d[:, 1], d[:, 0]))).sum()) / 4; out.append(affinity.rotate(box(x - r, -z - r, x + r, -z + r), a, use_radians=True))
        else: out.append(p.buffer(r + .15, quad_segs=3))
    strips = [g for g in parts(unary_union(shapely.buffer(q, T[:, 2] + .9)).buffer(1.6).buffer(-1.6)) if g.area > 24 and shapely.contains(g, q).sum() > 2]; return unary_union([*out, *strips])


def decks(free=False):
    """Outlines of the bridge decks (free: only where they hang above the ground).  The lidar took some of them for buildings."""
    f = os.path.join(WORK, "bridges.pkl"); out = []
    for b in pickle.load(open(f, "rb")) if os.path.exists(f) else []:
        k = np.arange(b["a"], b["b"] + 1)
        if free: h = np.flatnonzero((b["z"] - b["g"])[k] > .25); k = k[h[0]:h[-1] + 1]
        out.append(Polygon(np.vstack([b["q"][k] + b["n"][k] * b["left"][k, None], (b["q"][k] + b["n"][k] * b["right"][k, None])[::-1]])).buffer(0))
    return unary_union(out)


def shrubs():
    """0.5 m map of low woody plants: lidar returns 0.35-2.2 m above the ground."""
    L = lidar(); q = L["cls"] == 3; X = L["xyz"][q]; h = X[:, 2] - BASE - bilinear(dem(), X[:, 0], X[:, 1], .5); q = (h > .35) & (h < 2.2)
    n = np.bincount(np.clip(((Y1 - X[q, 1]) * 2).astype(int), 0, 2879) * 2880 + np.clip(((X[q, 0] - X0) * 2).astype(int), 0, 2879), minlength=2880 ** 2).reshape(2880, 2880).astype(np.float32); return ndi.gaussian_filter(n, 2.2)


def chains(W):
    """Join way pieces that run straight through a node, so that paving patterns do too.  Returns [(line, width per station, tags, brickish)]."""
    P = [r for r in W if not r["hidden"] and (not r["road"] or r.get("mat") == "light") and r["tags"].get("footway") != "crossing" and r["tags"].get("highway") != "steps" and len(r["line"]) > 1]; ends = {}
    for i, r in enumerate(P):
        q = r["line"]; k = min(3, len(q) - 1); ends.setdefault(r["n0"], []).append((i, 0, (q[k] - q[0]) / np.linalg.norm(q[k] - q[0]))); ends.setdefault(r["n1"], []).append((i, 1, (q[-1 - k] - q[-1]) / np.linalg.norm(q[-1 - k] - q[-1])))
    link = {}
    for e in ends.values():
        C = sorted((float(a[2] @ b[2]) + .1 * abs(np.log(P[a[0]]["width"] / P[b[0]]["width"])), x, y) for x, a in enumerate(e) for y, b in enumerate(e) if x < y and a[0] != b[0]); used = set()
        for c, x, y in C:
            if c < -.86 and x not in used and y not in used: used |= {x, y}; link[e[x][:2]] = e[y][:2]; link[e[y][:2]] = e[x][:2]
    done, out = set(), []
    for i in range(len(P)):
        if i in done: continue
        a = (i, 0); seen = {i}
        while a in link and link[a][0] not in seen: b = link[a]; seen.add(b[0]); a = (b[0], 1 - b[1])
        run = []; done.add(a[0]); cur = a
        while True:
            j, s = cur; q, w = P[j]["line"], P[j]["wid"]; run.append((q, w) if s == 0 else (q[::-1], w[::-1])); done.add(j); o = (j, 1 - s)
            if o not in link or link[o][0] in done: break
            cur = link[o]
        q = np.concatenate([r[0] if n == 0 else r[0][1:] for n, r in enumerate(run)]); w = np.concatenate([r[1] if n == 0 else r[1][1:] for n, r in enumerate(run)]); out.append((q, w, P[i]["tags"]))
    return out


def poly(g, amin=.05): return unary_union([p for p in parts(g, amin)]) if not g.is_empty else Polygon()



def ragged(g, reach=.55, step=.7, seed=7):
    """Ballast that no kerb holds: its rim runs in and out by up to half a metre."""
    rng = np.random.default_rng(seed)
    def ring(r):
        l = LineString(r.coords); n = max(12, int(l.length / step)); p = shapely.get_coordinates(shapely.line_interpolate_point(l, np.arange(n) * l.length / n)); d = np.roll(p, -1, 0) - np.roll(p, 1, 0); d /= np.maximum(np.hypot(d[:, 0], d[:, 1])[:, None], 1e-6)
        q = sum(k * ndi.gaussian_filter1d(rng.normal(size=n), s, mode="wrap") * np.sqrt(3.5 * s) for s, k in ((1.2, .45), (5, .55))); return p + np.c_[d[:, 1], -d[:, 0]] * (np.clip(q, -1.5, 1.5) / 1.5 * reach)[:, None]
    return poly(unary_union([Polygon(ring(p.exterior), [ring(h) for h in p.interiors if Polygon(h).area > 20]).buffer(0) for p in parts(g, 1.0)]))


def main():
    t0 = time.time(); d = osm.load(); D = pickle.load(open(os.path.join(WORK, "auto.pkl"), "rb")); W = pickle.load(open(os.path.join(WORK, "ways_smooth.pkl"), "rb")); O = D["osm"]
    T = wishes.terrain(); houses_, free, floors = houses(); out = unary_union([g for _, g, _ in wishes.orders(T)] + [Polygon(q["poly"]).buffer(0) for q in T["planting"]]); shapely.prepare(out)  # what a modeller wants paved or planted lies in the open: courts
    houses_ = {n: unary_union([p for p in parts(g.difference(out)) if p.area > .5]) if out.intersects(g) else g for n, g in houses_.items()}
    B = unary_union(list(houses_.values())).intersection(CORE_BOX.buffer(40)); dk = decks().buffer(.5, join_style="mitre"); B = unary_union([q for p in parts(B) for q in ([p] if not p.intersects(dk) else parts(opened(p.difference(dk), .9), 6))]); home = unary_union([p for _, t, p in osm.polygons(d, lambda t: t.get("landuse") == "residential")]).buffer(0); shapely.prepare(home)
    P = {m: Polygon() for m in MATS[1:]}; light = unary_union([D["light"], *D["light_isl"]]); P["brick"] = opened(light.intersection(D["brick"]), .25); P["concrete"] = light.difference(P["brick"]); P["asphalt"] = D["asphalt"].difference(unary_union(D["soft_isl"] + D["light_isl"]))
    P["concrete"] = P["concrete"].difference(P["asphalt"]); P["brick"] = P["brick"].difference(P["asphalt"])
    big = unary_union([ribbon(r["line"], r["wid"], .2) for r in W if r["road"] and not r["hidden"] and r["tags"]["highway"] in ("secondary", "tertiary", "residential", "unclassified")]); P, more, less, said = kerbline.settle(P, closing(unary_union([P["asphalt"], big.difference(unary_union(D["soft_isl"]))]), .5), unary_union([*edits.CALM, decks()])); big = big.union(more).difference(less); print(said)  # kerbs where the laser survey saw them
    M = wishes.models(); walls = unary_union([LineString(w["xy"]) for w in pickle.load(open(os.path.join(WORK, "walls.pkl"), "rb")) if w["J"] > .5]).difference(unary_union(edits.NOT_WALLS)); con, bri = doorways(P, B, home, M, walls, [*[p for t, p in O["pitch"]], *edits.INFIELD, *O["tennis"], O["water"], O["track"]]); free = opened(free.difference(unary_union([P["concrete"], P["brick"], P["asphalt"], B])), .4); P["brick"] = P["brick"].union(bri.difference(unary_union([P["asphalt"], P["concrete"]]))); P["concrete"] = unary_union([P["concrete"], con, free]).difference(unary_union([P["asphalt"], P["brick"]]))
    hard = unary_union([P["concrete"], P["brick"], P["asphalt"]]); print("hard", round(hard.area), round(time.time() - t0, 1), "s")
    wood = surface.woodland(d); sh = shrubs(); sports = [p for t, p in O["pitch"]] + edits.INFIELD; S = np.load(os.path.join(WORK, "seg.npy")); green = cv2.resize(((S[..., 2] > 128) & (np.load(os.path.join(WORK, "evidence.npz"))["photo_w"] > 0)).astype(np.float32), (2880, 2880), interpolation=cv2.INTER_AREA)
    # ---- planted beds: shrubs seen by the lidar, a strip along campus buildings, mulch rings round lawn trees
    f = sh - .24; f[wood] = -1; f[fill_poly([home, *sports, O["rail"].buffer(6)], .5) > 0] = -1; f[fill_poly([hard.buffer(.4)], .5) > 0] -= .3; shr = [clean(p, 2.0) for p in contours(f, .5, 0, 9, 6)]
    camp = [p for g in houses_.values() for p in parts(g) if p.area > 250 and p.intersects(CORE_BOX) and not p.representative_point().within(home)]
    found = unary_union([p.buffer(2.1, join_style="mitre").difference(p) for p in camp]); foot = unary_union([g.buffer(.55, join_style="mitre", mitre_limit=2) for g in houses_.values() if g.area > 12 and g.intersects(CORE_BOX) and not g.representative_point().within(home)])  # no lawn grows into a wall
    rings = tree_rings()
    block = unary_union([hard, B, *sports]); bed = unary_union([*shr, found]).buffer(.6, quad_segs=2).buffer(-.6, quad_segs=2); bed = opened(bed.difference(unary_union([hard.buffer(.02), B, *sports])), .45); bed = unary_union([p for p in parts(bed, 4)])
    prepared = shapely.MultiPolygon(parts(bed.union(block))); shapely.prepare(prepared); free = [p for p in rings if not prepared.intersects(p.buffer(.5))]; tr = shapely.STRtree(free); lone = [p for i, p in enumerate(free) if len(tr.query(p.buffer(.3), predicate="intersects")) == 1]; ids = {id(p) for p in lone}; bed = unary_union([bed, unary_union([p for p in rings if id(p) not in ids]).difference(block)]); bed = bed.simplify(.1); strip = foot.difference(block).difference(bed); bed = unary_union([bed, strip]); P["bed"] = poly(bed, .3); print("beds", round(P["bed"].area), "tree rings", len(rings), "free-standing", len(lone), round(time.time() - t0, 1), "s")
    # ---- sports, water, ballast
    def put(m, g):
        for k in P:
            if k != m: P[k] = without(P[k], g)
        P[m] = together(P[m], g)
    im = photo().astype(np.float32); red = ndi.gaussian_filter(im[0] - im[2], 1.2); pit = [p for t, p in O["pitch"] if t.get("sport") in ("baseball", "softball")]; q = np.where(fill_poly(pit, .3) > 0, red - 55, -60); clay = [clean(p, 5.0) for p in contours(q, .3, 0, 25, 60)]
    if clay: put("clay", unary_union(clay))
    put("court", unary_union([p.buffer(3.2, join_style="mitre") for p in O["tennis"]]).buffer(1.2, join_style="mitre").buffer(-1.2, join_style="mitre")); put("track", O["track"].difference(unary_union(sports).buffer(1.0))); put("track", O["jump"]); put("sand", unary_union([p for _, t, p in osm.polygons(d, lambda t: t.get("golf") == "bunker") if p.intersects(CORE_BOX)]))
    put("gravel", unary_union([ragged(O["rail"]), *[p for _, t, p in osm.polygons(d, lambda t: t.get("power") == "substation") if p.intersects(CORE_BOX)]])); put("water", edits.water(O["water"].intersection(CORE_BOX.buffer(20))))  # the yards of the three substations are gravel in the photograph
    for m, g in edits.PAINT: put(m, g) if m != "grass" else [P.__setitem__(k, P[k].difference(g)) for k in P if not P[k].is_empty]
    for g in edits.BANDS: put("kerb", g)
    pit = pits(P); put("bed", pit); lone = [p for p in lone if not any(g.intersects(p) for m, g in edits.PAINT)]; bark = unary_union([pit.buffer(.2), *lone, *wishes.barks(T)])  # shredded bark in tree pits and rings and where a modeller saw it, pine straw along buildings and in shrub beds
    # ---- what the modellers ask for: surfaces, planting, their own paving (nothing may grow through it), pits; bridges pave themselves, and nothing is paved in the ravine below them
    ask = [*wishes.orders(T), *[("bed", Polygon(q["poly"]).buffer(0), q["what"]) for q in T["planting"]], *[("concrete", g, n + " (paved by the model)") for n, g in wishes.paving(M)], *[("concrete", g, n + " (pit)") for n, g, z, o in wishes.pits(M)]]
    for m, g, what in ask: print(f"  asked for: {m:9s}{g.area:7.1f} m2  {what[:80]}")
    for m, run in itertools.groupby(ask, lambda q: q[0]):  # in the given order, neighbours of one kind together
        g = unary_union([q[1] for q in run])
        if m in ("grass", "wild"): P = {k: without(q, g) if k != "water" else q for k, q in P.items()}
        else: put(m, g)
    P = rims(P, B, unary_union([Polygon(q["poly"]).buffer(0) for q in T["planting"]])); under = unary_union([decks(True), wishes.decks(T)]); P = {k: g if k in ("gravel", "water") or g.is_empty else g.difference(under) for k, g in P.items()}; gone = 0.
    for m in ("concrete", "brick", "stone", "asphalt"): P[m], a = slivers(P[m], walls); gone += a
    print("cut off behind walls", round(gone), "m2")
    P = {k: poly(shapely.set_precision(g.intersection(CORE_BOX), 1 / 256), .15) for k, g in P.items()}
    # ---- what vehicles drive on: asphalt plus paved crossings and junctions laid in light paving
    foot = [g for m, g, what in wishes.orders(T) if m in ("concrete", "brick", "stone", "grass") and not any(w in what.lower() for w in ("crossing", "drive", "road", "street", "apron", "yard"))] + [g for m, g, what in wishes.orders(T) if any(w in what.lower() for w in ("footway", "footpath", "forecourt"))]  # walks of the modellers stay walks where the ribbon of a street overlaps them
    road = closing(unary_union([P["asphalt"], *edits.DRIVEN, big.difference(unary_union([P["bed"], *foot]))]), .5); road = slivers(road.difference(unary_union([pit, under, *edits.ISLANDS, *edits.CALM, *[g for m, g in edits.PAINT if m == "bed"], *[g for _, g, z, o in wishes.pits(M)]])), walls)[0]
    pickle.dump(dict(patch=P, road=road, buildings=B, floors=floors, bark=bark, home=home, chains=chains(W), camp=camp, rings=lone, strip=strip, open=wishes.openings(M), under=under, flags=wishes.flags(T), squares=wishes.squares(T)), open(os.path.join(WORK, "final.pkl"), "wb")); print({k: round(g.area) for k, g in P.items()}, "road", round(road.area), round(time.time() - t0, 1), "s")
    burn({**P, "bed": unary_union([P["bed"], *lone])}, wood, d, home, sports, sh, O, T)


def burn(P, wood, d, home, sports, sh, O, T):
    C = surface.CODE; out = np.full((2880, 2880), C["lawn"], np.uint8); F = lambda g: fill_poly([g] if not isinstance(g, list) else g, .5) > 0; out[F(home)] = C["private garden"]; out[F([p for _, t, p in osm.polygons(d, lambda t: t.get("leisure") == "golf_course")])] = C["golf turf"]; out[wood] = C["woodland floor, leaf litter"]; out[F(sports)] = C["sports grass"]
    for m, c in (("bed", "planted bed, mulch"), ("concrete", "concrete walk"), ("brick", "brick paving"), ("asphalt", "street or parking asphalt"), ("stone", "stone paving"), ("track", "running track"), ("court", "sports court"), ("clay", "clay infield or bare clay"), ("sand", "sand"), ("gravel", "gravel or railway ballast"), ("water", "open water"), ("kerb", "kerb and gutter")): out[F(P[m])] = C[c]
    for q in T["deck"]:  # feet hear the deck, and nothing is planted on it
        t = d["ways"].get(q.get("way"), (0, {}))[1]; k = t.get("highway"); out[F(Polygon(q["poly"]).buffer(0))] = C["brick paving" if q.get("way") == 224613291 else "wooden deck" if "wooden" in q["what"] else "concrete walk" if k in ("footway", "path", "steps", None) else "street or parking asphalt"]
    surface.write(out)


if __name__ == "__main__": main()
