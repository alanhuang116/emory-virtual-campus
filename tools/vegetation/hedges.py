"""Clipped hedges and bushes whose place is known: they stand in public/assets/vegetation/shrubs.bin.gz exactly where photographs and the laser survey show them, and nothing of the free planting of shrubs.py grows in their beds.

  python -I -X utf8 tools/vegetation/hedges.py [--to file]      puts them into the published file and leaves every other plant of it as it is; a second run changes nothing

So far the plaza of the skeleton sculpture (tools/ground/dooley.py: hedges behind the bench and above the ravine, the square block at the end of the big wall, six clipped bushes, low plants under the oaks) and the hedge that runs
along the south side of the raised walk of the energy plant up to the big wall (.cache/work/quad/energy_plant_terrain.json; .95 m high on soil that lies .65 m above the walk),
and what the modellers of single houses saw on photographs beside them (low_plants.json: a line with its width, a ring or a place, each with the photograph it comes from).
shrubs.py calls put() at its end: a complete new planting keeps these beds as they are here.  What grows in the island apart from the low plants that the laser saw is a guess (KNOWN_GAPS.md)."""
import gzip, json, os, pickle, struct, sys
import numpy as np, shapely

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, os.path.join(ROOT, "tools", "ground")); import dooley, wishes
FILE = os.path.join(ROOT, "public", "assets", "vegetation", "shrubs.bin.gz"); ORDERS = os.path.join(ROOT, ".cache", "work", "quad", "energy_plant_terrain.json")
BOX, HEDGE, HOLLY, LAUREL, LAUREL_HEDGE, AZALEA, DWARF = range(7)  # KINDS of shrubs.py
LOW = os.path.join(HERE, "low_plants.json"); LAYOUT = os.path.join(ROOT, ".cache", "ground", "final.pkl")
# along the raised walk, x, y and width: the middle of the strip of soil behind its low wall (energy_plant_terrain.json), then between the two walls up to the big one
STRIP = [(5.6, 147.55, 1.7), (6.54, 148.64, 1.5), (7.9, 150.15, 1.3), (9.26, 151.65, 1.12), (10.62, 153.16, 1.0), (11.95, 154.7, .95), (13.27, 156.27, .92), (14.56, 157.88, .92), (15.82, 159.52, .98), (17.04, 161.21, 1.08), (18.24, 162.94, 1.2), (19.4, 164.72, 1.32),
         (20.54, 166.54, 1.42), (21.55, 168.25, 1.45), (22.3, 169.7, 1.2), (22.95, 170.95, .85)]
TALL = .95


def smooth(line, n=8):
    """x, y, width along a line of measured points."""
    return dooley.along(np.asarray(line, float), n)


def row(line, h, g, kind=HEDGE):
    """One clipped hedge: blocks 2 r long and r deep, side by side where it is broader than one of them, so close that its top and its sides are one surface."""
    q = smooth(line); s = np.r_[0, np.cumsum(np.hypot(*np.diff(q[:, :2], axis=0).T))]; out = []; r = .92 if s[-1] > 2.5 else .5 * s[-1] + .04; n = max(1, int(np.ceil((s[-1] - 2 * r) / (1.22 * r) - .02)) + 1)
    for i, a in enumerate(np.linspace(min(r, s[-1] / 2), max(s[-1] - r, s[-1] / 2), n)):
        x, y, w = (np.interp(a, s, q[:, k]) for k in range(3)); t = [np.interp(min(a + .4, s[-1]), s, q[:, k]) - np.interp(max(a - .4, 0), s, q[:, k]) for k in (0, 1)]; t = np.array(t) / np.hypot(*t); m = max(1, int(np.ceil((w - r) / .56 - .05)) + 1)
        for j in range(m):
            o = (j - (m - 1) / 2) * max(w - r, 0) / max(m - 1, 1); d = g.uniform(-.09, .09) if 0 < i < n - 1 else 0; out.append((x - t[1] * o + t[0] * d, y + t[0] * o + t[1] * d, kind, h * g.uniform(.985, 1.015), r if m > 1 or w >= r else max(w, .5), (np.arctan2(t[1], t[0]) / (2 * np.pi) + .5 * ((i + j) % 2)) % 1))
    return out


def filled(p, h, g, kind=HEDGE):
    """An outline full of clipped shrubs: hedges side by side along its longer side, .78 m apart."""
    e = np.asarray(p.minimum_rotated_rectangle.exterior.coords); a, b = e[1] - e[0], e[2] - e[1]; a, b = (a, b) if np.hypot(*a) > np.hypot(*b) else (b, a); m = e[:4].mean(0); w = np.hypot(*b); n = max(1, int(round((w - .5) / .78))); out = []
    for o in (np.arange(n) - (n - 1) / 2) * .78 / max(w, 1e-6):
        c = shapely.LineString([m + b * o - a * .6, m + b * o + a * .6]).intersection(p.buffer(-.2))
        for l in getattr(c, "geoms", [c]):
            if l.length > .7: out += row([(x, y, .92) for x, y in l.segmentize(2.5).coords], h, g, kind)
    return out


def beds():
    """The entries of low_plants.json with their middle line (or None) and their outline."""
    out = []
    for e in json.load(open(LOW, encoding="utf8")):
        w = e.get("width") or .6; l = shapely.LineString(e["line"]) if e.get("line") else None
        if l is not None and e.get("side") == "left": l = l.offset_curve(w / 2)  # what was measured is the front edge
        out.append((e, l, l.buffer(w / 2, cap_style="flat") if l is not None else shapely.Polygon(e["ring"]).buffer(0) if e.get("ring") else shapely.Point(e["x"], e["y"]).buffer(e.get("r") or .6)))
    return out


def spread(p, s, g):
    """Places in an outline, in staggered rows along its longer side, s apart."""
    e = np.asarray(p.minimum_rotated_rectangle.exterior.coords); a, b = e[1] - e[0], e[2] - e[1]; a = a if np.hypot(*a) > np.hypot(*b) else b; a = a / np.hypot(*a); m = e[:4].mean(0); n = int(np.hypot(*np.ptp(e, axis=0)) / s) + 2; I, J = np.meshgrid(np.arange(-n, n + 1), np.arange(-n, n + 1))
    u, v = ((I + .5 * (J % 2)) * s).ravel(), (J * s * .866).ravel(); u, v = u + g.normal(0, s * .09, u.shape), v + g.normal(0, s * .09, v.shape); X, Y = m[0] + u * a[0] - v * a[1], m[1] + u * a[1] + v * a[0]; k = shapely.contains_xy(p, X, Y); return list(zip(X[k], Y[k]))


def seen(soil, g):
    """The plants of low_plants.json; none on a pavement: where the ground of the game has no soil the plant is left out, and the count says so."""
    S, Q = [], []; shapely.prepare(soil)
    for e, l, p in beds():
        k, h, w = e["kind"], e.get("h") or .5, e.get("width") or 0; s, q = [], []; one = p.centroid
        if "hedge" in k or "clipped" in k: s = filled(p, h, g) if l is None else row([(x, y, w) for x, y in l.segmentize(2.5).coords], h, g, LAUREL_HEDGE if "glossy" in k else HEDGE)
        elif "ball" in k: s = [(one.x, one.y, BOX, h, e["r"], g.random()), (one.x + .05, one.y - .04, BOX, h * .97, e["r"] * .94, g.random())]
        elif "columnar" in k: s = [(one.x, one.y, HOLLY, min(h, 2.54), e["r"], g.random())] if h < 3 else []  # taller ones are trees (edits.json)
        elif "azalea" in k and e.get("ring"): s = [(x, y, AZALEA, h * g.uniform(.82, 1.08), g.uniform(.5, .66), g.random()) for x, y in spread(p, 1.15, g)]  # loose, with gaps between them
        elif "azalea" in k: s = [(one.x, one.y, AZALEA, h, e["r"], g.random())]
        elif "evergreen shrub" in k and e.get("r"): s = [(one.x, one.y, DWARF, h, e["r"], g.random())]
        elif "lily turf" in k: q = [(x, y, 0, g.uniform(.72, 1.02)) for x, y in spread(p, .29, g)]
        elif "camellia" in k: s = [(one.x, one.y, LAUREL, h, e["r"], g.random())]
        elif "flower bed" in k: q = [(x, y, 2, int(g.integers(1, 7)) + 8 * c) if c < 9 else (x, y, 0, g.uniform(.9, 1.2)) for (x, y), c in ((v, int(g.choice([0, 4, 9]))) for v in spread(p, .275, g))]
        elif k.startswith("flowers"): q = [(x, y, 2, int(g.integers(1, 7)) + 8 * (1 if "yellow" in k else 4)) for x, y in spread(p, .26, g)]
        elif "ground cover" in k: q = [(x, y, 1, g.uniform(.85, 1.2)) for x, y in spread(p, .27, g)]; q += [(x, y, 2, int(g.integers(1, 7)) + 8) for x, y in spread(p, .5, g)] if "flowers" in k else []
        elif "day lil" in k + e.get("seen", ""): q = [(x, y, 0, g.uniform(1.15, 1.5)) for x, y in spread(p, .44, g) if g.random() < .85] + [(x, y, 2, int(g.integers(1, 4)) + 8) for x, y in spread(p, 1.3, g) if g.random() < .6]
        elif "grasses, tall" in k: q = [(x, y, 0, g.uniform(1.38, 1.57)) for x, y in spread(p, .42, g)]  # ornamental grasses by themselves
        elif "grasses" in k: s = [(x, y, DWARF, h * g.uniform(.85, 1.05), .42, g.random()) for x, y in spread(p, .95, g) if g.random() < .55]; q = [(x, y, 0, g.uniform(1, 1.35)) for x, y in spread(p, .36, g)]
        elif "herb" in k: q = [(x, y, int(g.choice([0, 1])), g.uniform(.8, 1.2)) for x, y in spread(p, .34, g)]
        elif "tall grass" in e.get("seen", ""): q = [(x, y, 0, g.uniform(1.35, 1.57)) for x, y in spread(p, .40, g)]
        elif "juniper" in k or "low shrubs" in k: s = [(x, y, DWARF, h * g.uniform(.9, 1.1), .55, g.random()) for x, y in spread(p, .78, g)]
        elif l is None and not e.get("ring"): s = [(one.x, one.y, DWARF if h < 1.2 else LAUREL, h, e.get("r") or .6, g.random())]  # one shrub by itself
        else: r = .62 if w > 2 or h < 1 else max(.6, w / 2); s = [(x, y, DWARF if h < 1 else LAUREL, h * g.uniform(.9, 1.08), r, g.random()) for x, y in (spread(p, r * 1.4, g) if w > 1.7 or l is None else [(v.x, v.y) for v in l.interpolate(np.arange(r * .8, l.length - r * .5, r * 1.35))])]
        n = len(s) + len(q); s, q = [[v for v in t if soil.contains(shapely.Point(v[:2]))] for t in (s, q)]; S += s; Q += q; print(f"  {e['place']:10s} {k[:36]:36s} {len(s) + len(q):4d} of {n:4d} plants stand on soil")
    return S, Q


def plants():
    """Shrubs (x, y, kind, height, radius, yaw in turns) and clumps (x, y, kind, size)."""
    g = np.random.default_rng(1974); S, Q = [], []
    for q in dooley.HEDGES: w = np.broadcast_to(q["width"], len(q["line"])); S += row([(x, y, b) for (x, y), b in zip(q["line"], w)], q["h"], g)
    S += row(STRIP, TALL, g)
    for x, y, h, r in dooley.BUSHES: S += [(x, y, BOX, h, r, g.random()), (x + .1 * r, y - .1 * r, BOX, h * .97, r * .94, g.random())]  # two in one place: clipped tight one sees no twigs
    # low plants under the western oak where the laser saw them, a border of lily turf along the bricks
    x0, y0, x1, y1 = dooley.LOW_PLANTS.bounds
    for x in np.arange(x0 + .45, x1 - .3, .82):
        for y in np.arange(y0 + .4, y1 - .3, .86): S.append((x + g.uniform(-.12, .12), y + g.uniform(-.12, .12), AZALEA, g.uniform(.88, 1.05), g.uniform(.58, .66), g.random()))
    I = dooley.ISLAND; trunks = shapely.MultiPoint([q[:2] for q in dooley.OAKS]).buffer(.9)
    for off, lot in ((.32, 1.0), (.70, .92), (1.08, .45)):
        e = I.buffer(-off); e = max(e.geoms, key=lambda p: p.area) if e.geom_type != "Polygon" else e; e = e.exterior
        for a in np.arange(0, e.length, .37):
            p = e.interpolate(a + g.uniform(-.06, .06)); x, y = p.x + g.uniform(-.05, .05), p.y + g.uniform(-.05, .05)
            if g.random() < lot and not dooley.LOW_PLANTS.buffer(.3).contains(p) and not trunks.contains(p): Q.append((x, y, 0, g.uniform(.85, 1.2)))
    for x, y, h, r in dooley.YARD: S.append((x, y, AZALEA, h, r, g.random()))
    return S, Q


def zone():
    """Here nothing else grows."""
    q = smooth(STRIP); d = np.gradient(q[:, :2], axis=0); d /= np.hypot(*d.T)[:, None]; n = np.c_[-d[:, 1], d[:, 0]] * (q[:, 2:] / 2 + .25); return shapely.union_all([dooley.PLAZA, *[shapely.Point(p[:2]).buffer(.45) for p in dooley.YARD], shapely.Polygon(np.vstack([q[:, :2] + n, (q[:, :2] - n)[::-1]])).buffer(0)])


# ---------------------------------------------------------------- the file (its form: shrubs.py)
def read(path):
    """Cells of 8 m; shrubs as six rows of bytes and clumps as three, in the order of the file; their cells, their places x, y."""
    b = gzip.open(path).read(); n, m, c = struct.unpack("<III", b[:12]); cell, a, q = np.frombuffer(b, "<u2", 3 * c, 12).reshape(3, c).astype(int); o = 12 + 6 * c; S = np.frombuffer(b, "u1", 6 * n, o).reshape(6, n); Q = np.frombuffer(b, "u1", 3 * m, o + 6 * n).reshape(3, m)
    assert o + 6 * n + 3 * m == len(b) and a.sum() == n and q.sum() == m; at = lambda k, X: np.stack([(k % 180) * 8. - 620 + (X[0] + .5) / 32, 960 - (k // 180) * 8. - (X[1] + .5) / 32], 1); ks, kq = np.repeat(cell, a), np.repeat(cell, q); return S, ks, at(ks, S), Q, kq, at(kq, Q)


def coded(P, shrub):
    """Rows of bytes and cells of new plants."""
    P = np.array(P, float).reshape(-1, 6 if shrub else 4); a, b = (P[:, 0] + 620) / 8, (960 - P[:, 1]) / 8; i, j = np.floor(a), np.floor(b); u8 = lambda v: np.clip(np.round(v), 0, 255).astype("u1"); X = [np.floor((a - i) * 256), np.floor((b - j) * 256)]
    X += [P[:, 2], P[:, 3] * 50 // 1 * 2, P[:, 4] * 50 // 1 * 2, np.where(np.isin(P[:, 2], (HEDGE, LAUREL_HEDGE)), np.round(P[:, 5] % 1 * 256) % 256, P[:, 5] % 1 * 63.9 // 1 * 4)] if shrub else [P[:, 2] + 4 * np.where(P[:, 2] == 2, P[:, 3], np.clip(np.round(P[:, 3] * 10) * 4, 0, 63))]
    return np.stack([u8(v) for v in X]), (j * 180 + i).astype(int)


def write(path, S, ks, Q, kq):
    o, p = np.argsort(ks, kind="stable"), np.argsort(kq, kind="stable"); cell = np.unique(np.r_[ks, kq]); count = lambda k: np.bincount(np.searchsorted(cell, k), minlength=len(cell)).astype("<u2").tobytes()
    b = struct.pack("<III", S.shape[1], Q.shape[1], len(cell)) + cell.astype("<u2").tobytes() + count(ks) + count(kq) + S[:, o].tobytes() + Q[:, p].tobytes()
    with open(path + ".tmp", "wb") as f, gzip.GzipFile(filename="", fileobj=f, mode="wb", compresslevel=9, mtime=0) as z: z.write(b)
    os.replace(path + ".tmp", path)


def put(path, to=None):
    """The file with these plants in place of all others that stand in their beds."""
    D = pickle.load(open(LAYOUT, "rb")); b = D["buildings"]; own = shapely.union_all([shapely.make_valid(shapely.Polygon(q["poly"])) for q in wishes.terrain()["planting"] if "soil of the model" in q["what"]]); near = shapely.union_all([p for _, _, p in beds()]).buffer(3); hard = shapely.union_all([shapely.make_valid(g).intersection(near) for m, g in D["patch"].items() if m not in ("bed", "grass")] + [shapely.make_valid(h).intersection(near) for h in (b.values() if isinstance(b, dict) else [b])]); soil = near.difference(hard).buffer(.03).union(own.intersection(near))  # what is neither paved nor built on, and beds whose soil a model draws (the layout calls that a floor)
    S, ks, ps, Q, kq, pq = read(path); Z = shapely.union_all([zone(), *[p.buffer(.3).intersection(soil) for _, _, p in beds()]]); shapely.prepare(Z); a, b = ~shapely.contains_xy(Z, *ps.T), ~shapely.contains_xy(Z, *pq.T); s, q = plants(); s2, q2 = seen(soil, np.random.default_rng(2026)); (s, js), (q, jq) = coded(s + s2, True), coded(q + q2, False)
    to = to or path; write(to, np.hstack([S[:, a], s]), np.r_[ks[a], js], np.hstack([Q[:, b], q]), np.r_[kq[b], jq])
    return f"known hedges: taken out {int((~a).sum())} shrubs and {int((~b).sum())} clumps, put in {s.shape[1]} and {q.shape[1]}; now {int(a.sum()) + s.shape[1]} shrubs, {int(b.sum()) + q.shape[1]} clumps, {os.path.getsize(to) / 1000:.0f} kB"


if __name__ == "__main__": print(put(FILE, sys.argv[sys.argv.index("--to") + 1] if "--to" in sys.argv else None))
