"""Collision of the ground: everything to stand on that is not the 1 m height grid, and low walls and railings that stop people.

  public/assets/ground/walk.bin.gz    kerbs with the strip that slopes down behind them, bridge decks, stairs and steps (from pieces.pkl when it exists)
  public/assets/ground/solid.bin.gz   bridge parapets, walls and fences

Format of both: gzip of little-endian u32 vertices, u32 indices, float32 x, y, z per vertex in game coordinates (X east, Y up, Z south), u32 per index."""
import gzip, os, pickle, struct, time
import numpy as np, shapely
from shapely.geometry import LineString, Polygon
from gcommon import *
FALL = 1.0  # the strip behind a kerb reaches the ground after this distance (mesh2d.py)


class Soup:
    def __init__(s): s.p, s.i, s.n = [], [], 0
    def add(s, p, i): p = np.asarray(p, np.float64).reshape(-1, 3); s.p.append(p); s.i.append(np.asarray(i, np.int64).ravel() + s.n); s.n += len(p)
    def strip(s, a, b):
        """Quads between two lines with the same number of points (x east, y north, h up)."""
        n = len(a); k = np.arange(n - 1); s.add(np.concatenate([a, b]), np.stack([k, k + 1, k + n, k + 1, k + n + 1, k + n], 1))
    def save(s, name):
        p = np.concatenate(s.p); i = np.concatenate(s.i); q = np.rint(np.c_[p[:, 0] * 64, p[:, 2] * 200, -p[:, 1] * 64]).astype(np.int64); u, inv = np.unique(q, axis=0, return_inverse=True); f = inv.reshape(-1)[i].reshape(-1, 3); f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
        f = f[np.argsort(f.min(1), kind="stable")]; v = (u / [64, 200, 64]).astype("<f4"); z = gzip.compress(struct.pack("<II", len(v), f.size) + v.tobytes() + f.astype("<u4").tobytes(), 9, mtime=0); open(os.path.join(OUT, name), "wb").write(z); print(name, len(v), "vertices", len(f), "triangles", len(z) // 1000, "kB")


def thin(P, tol):
    """Douglas-Peucker in all columns at once; returns the kept indices."""
    keep = np.zeros(len(P), bool); keep[[0, -1]] = True; todo = [(0, len(P) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2: continue
        l = np.linalg.norm(P[b, :2] - P[a, :2]); t = np.linspace(0, 1, b - a + 1)[1:-1] if l < 1e-6 else np.clip(((P[a + 1:b, :2] - P[a, :2]) @ (P[b, :2] - P[a, :2])) / l ** 2, 0, 1); e = (np.abs(P[a + 1:b] - (P[a] + t[:, None] * (P[b] - P[a]))) / tol).max(1); k = int(e.argmax())
        if e[k] > 1: keep[a + 1 + k] = True; todo += [(a, a + 1 + k), (a + 1 + k, b)]
    return np.flatnonzero(keep)


def kerbs(S, H):
    """Street edges with an upstand: the edge itself and a line FALL metres behind it."""
    R = pickle.load(open(os.path.join(WORK, "kerbs.pkl"), "rb")); n = 0
    for r in R:
        p, h = r["xy"], r["h"]; q = np.roll(p, -1, 0); d = q - p; l = np.maximum(np.linalg.norm(d, axis=1), 1e-9); m = np.c_[d[:, 1], -d[:, 0]] / l[:, None]; nv = m + np.roll(m, 1, 0); nv /= np.maximum(np.linalg.norm(nv, axis=1), .35)[:, None]
        area = .5 * float((p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]).sum()); nv *= 1 if (area > 0) == bool(r["ext"]) else -1  # away from the street: outward from an outer ring, inward to the island of an inner one
        if not (h > .02).any(): continue
        on = (h > .02) | (np.roll(h, 1) > .02) | (np.roll(h, -1) > .02); k0 = int(np.flatnonzero(~on)[0]) if (~on).any() else 0; o = np.roll(np.arange(len(p)), -k0); runs = np.split(o, np.flatnonzero(np.diff(on[o].astype(int))) + 1)
        for run in runs:
            if not on[run[0]] or len(run) < 2: continue
            if on.all(): run = np.r_[run, run[0]]
            c = p[run]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
            if L[-1] < .3: continue
            s = np.unique(np.r_[L, np.arange(0, L[-1], 1.0)]); f = lambda v: np.interp(s, L, v); x, y, hh, nx, ny = f(c[:, 0]), f(c[:, 1]), f(h[run]), f(nv[run, 0]), f(nv[run, 1]); ox, oy = x + nx * FALL, y + ny * FALL; a = bilinear(H, x, y, 1.0) + hh; b = bilinear(H, ox, oy, 1.0); k = thin(np.c_[x, y, a, ox, oy, b], np.array([.06, .06, .012, .25, .25, .02])); S.strip(np.c_[x, y, a][k], np.c_[ox, oy, b][k]); n += len(k)
    print("kerb strips", n, "cross sections")


def decks(S, W):
    for b in pickle.load(open(os.path.join(WORK, "bridges.pkl"), "rb")):
        k = np.arange(b["a"], b["b"] + 1); q, n, z = b["q"][k], b["n"][k], b["z"][k]; l, r = q + n * b["left"][k, None], q + n * b["right"][k, None]; t = thin(np.c_[l, z, r], np.array([.08, .08, .015, .08, .08])); S.strip(np.c_[l, z][t], np.c_[r, z][t]); free = (b["z"] - b["g"])[k] > .35
        for e in (l, r): # parapets
            j = np.flatnonzero(free)
            if len(j) < 2: continue
            j = np.arange(j[0], j[-1] + 1); a = np.c_[e, z][j]; a = a[thin(a, np.array([.08, .08, .03]))]; W.strip(a, a + [0, 0, 1.1])


HEIGHT = {"retaining_wall": .9, "wall": 1.0, "city_wall": 1.2, "fence": 1.2}


def walls(W, H):
    """Walls and fences of the map; heights are guesses where no tag gives one."""
    import osm
    d = osm.load(); n = 0
    for i, (refs, t) in d["ways"].items():
        b = t.get("barrier")
        if b not in HEIGHT: continue
        p = np.array(osm.coords(d, refs))
        if len(p) < 2 or not (np.abs(p - [100, 240]) < 715).all(): continue
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; s = np.unique(np.r_[l, np.arange(0, l[-1], 1.0)]); x, y = np.interp(s, l, p[:, 0]), np.interp(s, l, p[:, 1]); g = bilinear(H, x, y, 1.0)
        try: h = float(t.get("height", HEIGHT[b]))
        except ValueError: h = HEIGHT[b]
        k = thin(np.c_[x, y, g], np.array([.05, .05, .06])); W.strip(np.c_[x, y, g - .3][k], np.c_[x, y, g + h][k]); n += 1
    print("walls and fences", n)


def main():
    t0 = time.time(); H = np.load(os.path.join(WORK, "heights.npz"))["z"]; S, W = Soup(), Soup(); kerbs(S, H); decks(S, W); walls(W, H); f = os.path.join(WORK, "pieces.pkl")
    if os.path.exists(f):
        for q in pickle.load(open(f, "rb"))["collision"]: (S if q["walk"] else W).add(q["pos"], q["idx"])
    S.save("walk.bin.gz"); W.save("solid.bin.gz"); print(round(time.time() - t0, 1), "s")


if __name__ == "__main__": main()
