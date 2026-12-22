"""Collision of the ground: everything to stand on that is not the height grid with its cut cells, and what stops people.

  public/assets/ground/walk.bin.gz    kerbs with the strip that slopes down behind them, decks of bridges that have no model yet, stairs and steps (from pieces.pkl when it exists)
  public/assets/ground/solid.bin.gz   parapets of those bridges, and the upright faces where the ground steps (retaining walls): nothing that is not also drawn

Format of both: gzip of little-endian u32 vertices, u32 indices, float32 x, y, z per vertex in game coordinates (X east, Y up, Z south), u32 per index."""
import gzip, json, os, pickle, struct, time
import numpy as np, shapely
from gcommon import *
import cut
FALL = 1.0  # the strip behind a kerb reaches the ground after this distance (mesh2d.py)


class Soup:
    def __init__(s): s.p, s.i, s.n = [], [], 0
    def add(s, p, i): p = np.asarray(p, np.float64).reshape(-1, 3); s.p.append(p); s.i.append(np.asarray(i, np.int64).ravel() + s.n); s.n += len(p)
    def strip(s, a, b):
        """Quads between two lines with the same number of points (x east, y north, h up)."""
        n = len(a); k = np.arange(n - 1); s.add(np.concatenate([a, b]), np.stack([k, k + 1, k + n, k + 1, k + n + 1, k + n], 1))
    def save(s, name):
        p = np.concatenate(s.p); i = np.concatenate(s.i); q = np.rint(np.c_[p[:, 0] * 64, p[:, 2] * 128, -p[:, 1] * 64]).astype(np.int64); u, inv = np.unique(q, axis=0, return_inverse=True); f = inv.reshape(-1)[i].reshape(-1, 3); f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
        r = f.ravel(); _, first = np.unique(r, return_index=True); used = r[np.sort(first)]; m = np.full(len(u), -1); m[used] = np.arange(len(used)); f = m[f]; v = (u[used] / [64, 128, 64]).astype("<f4")  # corners in the order of their use: a third smaller than sorted by place
        z = gzip.compress(struct.pack("<II", len(v), f.size) + v.tobytes() + f.astype("<u4").tobytes(), 9, mtime=0); open(os.path.join(OUT, name), "wb").write(z); print(name, len(v), "vertices", len(f), "triangles", len(z) // 1000, "kB")


def thin(P, tol):
    """Douglas-Peucker in all columns at once; returns the kept indices."""
    keep = np.zeros(len(P), bool); keep[[0, -1]] = True; todo = [(0, len(P) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2: continue
        l = np.linalg.norm(P[b, :2] - P[a, :2]); t = np.linspace(0, 1, b - a + 1)[1:-1] if l < 1e-6 else np.clip(((P[a + 1:b, :2] - P[a, :2]) @ (P[b, :2] - P[a, :2])) / l ** 2, 0, 1); e = (np.abs(P[a + 1:b] - (P[a] + t[:, None] * (P[b] - P[a]))) / tol).max(1); k = int(e.argmax())
        if e[k] > 1: keep[a + 1 + k] = True; todo += [(a, a + 1 + k), (a + 1 + k, b)]
    return np.flatnonzero(keep)


def kerbs(S, G):
    """Street edges with an upstand: the edge itself and a line FALL metres behind it, or as far as the next wall."""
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
            s = np.unique(np.r_[L, np.arange(0, L[-1], 1.0)]); f = lambda v: np.interp(s, L, v); x, y, hh, nx, ny = f(c[:, 0]), f(c[:, 1]), f(h[run]), f(nv[run, 0]), f(nv[run, 1]); reach = np.full(len(s), FALL)
            for t in (1., .7, .4): w = (reach >= t * FALL) & G.blocked(np.c_[x, y], np.c_[x + nx * t * FALL, y + ny * t * FALL]); reach[w] = max(t - .3, .1) * FALL
            ox, oy = x + nx * reach, y + ny * reach; a = G.height(x, y) + hh; b = G.height(ox, oy) + hh * (1 - reach / FALL); k = thin(np.c_[x, y, a, ox, oy, b], np.array([.10, .10, .02, .40, .40, .04])); S.strip(np.c_[x, y, a][k], np.c_[ox, oy, b][k]); n += len(k)
    print("kerb strips", n, "cross sections")


def modelled():
    """OSM ways of the bridges whose finished model is in the game: it brings its own floor and parapets."""
    T = json.load(open(os.path.join(ROOT, ".cache", "work", "bridges_models.json"), encoding="utf8")); have = {f[0].split("/")[-1] for f in json.load(open(os.path.join(ROOT, "public", "assets", "buildings", "index.json"), encoding="utf8"))["files"]}; return {int(w): n for w, n in T.items() if w.isdigit() and n in have}


def decks(S, W):
    done = modelled(); print("bridges with a model:", sorted(done.values()))
    for b in pickle.load(open(os.path.join(WORK, "bridges.pkl"), "rb")):
        if b["id"] in done: continue
        k = np.arange(b["a"], b["b"] + 1); q, n, z = b["q"][k], b["n"][k], b["z"][k]; l, r = q + n * b["left"][k, None], q + n * b["right"][k, None]; t = thin(np.c_[l, z, r], np.array([.08, .08, .015, .08, .08])); S.strip(np.c_[l, z][t], np.c_[r, z][t]); free = (b["z"] - b["g"])[k] > .35; print("  deck of", b["id"], b["name"])
        for e in (l, r): # parapets
            j = np.flatnonzero(free)
            if len(j) < 2: continue
            j = np.arange(j[0], j[-1] + 1); a = np.c_[e, z][j]; a = a[thin(a, np.array([.08, .08, .03]))]; W.strip(a, a + [0, 0, 1.1])


def faces(W, G, least=.45):
    """The upright faces where the ground steps.  Not those round the pits of building models, which bring their own walls."""
    import wishes
    F = pickle.load(open(os.path.join(WORK, "final.pkl"), "rb")); inside = F["buildings"].buffer(-.4); pits = shapely.union_all([g.boundary for _, g, *_ in wishes.pits()]).buffer(.06); shapely.prepare(inside); shapely.prepare(pits); a, b, lo, hi = G.faces(); k = (hi - lo).max(1) > least; m = (a + b) / 2; k &= ~shapely.contains_xy(inside, m[:, 0], m[:, 1]) & ~shapely.contains_xy(pits, m[:, 0], m[:, 1]); a, b, lo, hi = a[k], b[k], lo[k], hi[k]; n = len(a)
    p = np.concatenate([np.c_[a, lo[:, 0]], np.c_[b, lo[:, 1]], np.c_[b, hi[:, 1]], np.c_[a, hi[:, 0]]]); i = np.arange(n); W.add(p, np.concatenate([np.stack([i, i + n, i + 2 * n], 1), np.stack([i, i + 2 * n, i + 3 * n], 1)])); print("upright faces", n, round(float(np.hypot(*(b - a).T).sum())), "m")


def main():
    t0 = time.time(); G = cut.Ground(stage=True); S, W = Soup(), Soup(); kerbs(S, G); decks(S, W); faces(W, G); f = os.path.join(WORK, "pieces.pkl")
    if os.path.exists(f):
        for q in pickle.load(open(f, "rb"))["collision"]: (S if q["walk"] else W).add(q["pos"], q["idx"])
    S.save("walk.bin.gz"); W.save("solid.bin.gz"); print(round(time.time() - t0, 1), "s")


if __name__ == "__main__": main()
