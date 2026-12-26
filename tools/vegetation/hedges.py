"""Clipped hedges and bushes whose place is known: they stand in public/assets/vegetation/shrubs.bin.gz exactly where photographs and the laser survey show them, and nothing of the free planting of shrubs.py grows in their beds.

  python -I -X utf8 tools/vegetation/hedges.py [--to file]      puts them into the published file and leaves every other plant of it as it is; a second run changes nothing

So far the plaza of the skeleton sculpture (tools/ground/dooley.py: hedges behind the bench and above the ravine, the square block at the end of the big wall, six clipped bushes, low plants under the oaks) and the hedge that runs
along the south side of the raised walk of the energy plant up to the big wall (.cache/work/quad/energy_plant_terrain.json; .95 m high on soil that lies .65 m above the walk).
shrubs.py calls put() at its end: a complete new planting keeps these beds as they are here.  What grows in the island apart from the low plants that the laser saw is a guess (KNOWN_GAPS.md)."""
import gzip, json, os, struct, sys
import numpy as np, shapely

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, os.path.join(ROOT, "tools", "ground")); import dooley
FILE = os.path.join(ROOT, "public", "assets", "vegetation", "shrubs.bin.gz"); ORDERS = os.path.join(ROOT, ".cache", "work", "quad", "energy_plant_terrain.json")
BOX, HEDGE, HOLLY, LAUREL, LAUREL_HEDGE, AZALEA, DWARF = range(7)  # KINDS of shrubs.py
# along the raised walk, x, y and width: the middle of the strip of soil behind its low wall (energy_plant_terrain.json), then between the two walls up to the big one
STRIP = [(5.6, 147.55, 1.7), (6.54, 148.64, 1.5), (7.9, 150.15, 1.3), (9.26, 151.65, 1.12), (10.62, 153.16, 1.0), (11.95, 154.7, .95), (13.27, 156.27, .92), (14.56, 157.88, .92), (15.82, 159.52, .98), (17.04, 161.21, 1.08), (18.24, 162.94, 1.2), (19.4, 164.72, 1.32),
         (20.54, 166.54, 1.42), (21.55, 168.25, 1.45), (22.3, 169.7, 1.2), (22.95, 170.95, .85)]
TALL = .95


def smooth(line, n=8):
    """x, y, width along a line of measured points."""
    return dooley.along(np.asarray(line, float), n)


def row(line, h, g):
    """One clipped hedge: blocks 2 r long and r deep, side by side where it is broader than one of them, so close that its top and its sides are one surface."""
    q = smooth(line); s = np.r_[0, np.cumsum(np.hypot(*np.diff(q[:, :2], axis=0).T))]; out = []; r = .92 if s[-1] > 2.5 else .5 * s[-1] + .04; n = max(1, int(np.ceil((s[-1] - 2 * r) / (1.22 * r) - .02)) + 1)
    for i, a in enumerate(np.linspace(min(r, s[-1] / 2), max(s[-1] - r, s[-1] / 2), n)):
        x, y, w = (np.interp(a, s, q[:, k]) for k in range(3)); t = [np.interp(min(a + .4, s[-1]), s, q[:, k]) - np.interp(max(a - .4, 0), s, q[:, k]) for k in (0, 1)]; t = np.array(t) / np.hypot(*t); m = max(1, int(np.ceil((w - r) / .56 - .05)) + 1)
        for j in range(m):
            o = (j - (m - 1) / 2) * max(w - r, 0) / max(m - 1, 1); d = g.uniform(-.09, .09) if 0 < i < n - 1 else 0; out.append((x - t[1] * o + t[0] * d, y + t[0] * o + t[1] * d, HEDGE, h * g.uniform(.985, 1.015), r if m > 1 or w >= r else max(w, .5), (np.arctan2(t[1], t[0]) / (2 * np.pi) + .5 * ((i + j) % 2)) % 1))
    return out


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
    X += [P[:, 2], P[:, 3] * 50 // 1 * 2, P[:, 4] * 50 // 1 * 2, np.where(np.isin(P[:, 2], (HEDGE, LAUREL_HEDGE)), np.round(P[:, 5] % 1 * 256) % 256, P[:, 5] % 1 * 63.9 // 1 * 4)] if shrub else [P[:, 2] + 4 * np.clip(np.round(P[:, 3] * 10) * 4, 0, 63)]
    return np.stack([u8(v) for v in X]), (j * 180 + i).astype(int)


def write(path, S, ks, Q, kq):
    o, p = np.argsort(ks, kind="stable"), np.argsort(kq, kind="stable"); cell = np.unique(np.r_[ks, kq]); count = lambda k: np.bincount(np.searchsorted(cell, k), minlength=len(cell)).astype("<u2").tobytes()
    b = struct.pack("<III", S.shape[1], Q.shape[1], len(cell)) + cell.astype("<u2").tobytes() + count(ks) + count(kq) + S[:, o].tobytes() + Q[:, p].tobytes()
    with open(path + ".tmp", "wb") as f, gzip.GzipFile(filename="", fileobj=f, mode="wb", compresslevel=9, mtime=0) as z: z.write(b)
    os.replace(path + ".tmp", path)


def put(path, to=None):
    """The file with these plants in place of all others that stand in their beds."""
    S, ks, ps, Q, kq, pq = read(path); Z = zone(); shapely.prepare(Z); a, b = ~shapely.contains_xy(Z, *ps.T), ~shapely.contains_xy(Z, *pq.T); s, q = plants(); (s, js), (q, jq) = coded(s, True), coded(q, False)
    to = to or path; write(to, np.hstack([S[:, a], s]), np.r_[ks[a], js], np.hstack([Q[:, b], q]), np.r_[kq[b], jq])
    return f"known hedges: taken out {int((~a).sum())} shrubs and {int((~b).sum())} clumps, put in {s.shape[1]} and {q.shape[1]}; now {int(a.sum()) + s.shape[1]} shrubs, {int(b.sum()) + q.shape[1]} clumps, {os.path.getsize(to) / 1000:.0f} kB"


if __name__ == "__main__": print(put(FILE, sys.argv[sys.argv.index("--to") + 1] if "--to" in sys.argv else None))
