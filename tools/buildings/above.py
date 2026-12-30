"""Which faces of a finished building does a drone see from behind? The sister of peep.py for the air.

    python tools/buildings/above.py rich callaway          looks at these houses, writes their marks and prints one line for each
    python tools/buildings/above.py --all --jobs 6         every house whose marks are missing or older than its npz
    python tools/buildings/above.py --list rich            the ten marked spots of a house of which most is seen: place, square metres seen in one look, direction of that look, material

The game draws front faces only: where the first face that a look meets shows its back, one looks through it into the hollow house. peep.py looks from the walks; this one looks
from 16 directions at five heights above the horizon and straight down, with parallel rays 12 cm apart (30 and 60 cm for the middle and the far level). A face counts when no
front lies within 5 cm (20, 50) behind it. Marks go to .cache/buildings/backs/air/<slug>.json: {"slug", "size", "mtimeMs" of the npz, "levels": {"0": [triangles], "1": …, "2": …}, "seen": {"0": [[square metres in the best look, azimuth, elevation]], …}};
the packer (pack/backs.mjs) gives each of these faces a second, reversed copy. Leaves count as air; clear glass, cloth and water are drawn from both sides anyway.
The ground of the game lies round the house and hides what is below it, and so do the neighbours that touch the house, as a whole: no eye flies inside them. Those farther away are left out:
a drone can fly between them."""
from __future__ import annotations
import json, math, os, sys, time
os.environ.setdefault("NUMBA_NUM_THREADS", "1"); os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import holes as H, peep
from above_fast import look
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OUT = os.path.join(ROOT, ".cache", "buildings"); AIR = os.path.join(OUT, "backs", "air")
NAME = {m["id"]: m["name"] for m in json.load(open(os.path.join(ROOT, "tools", "buildings", "materials.json"), encoding="utf8"))}
LEAF = [i for i, n in NAME.items() if n.startswith(("leaf", "grass", "plant", "ivy", "flower"))]; BOTH = [i for i, n in NAME.items() if n == "glass_clear" or n.startswith(("cloth", "water"))]
LOOKS = [(a, e) for e in (5, 14, 28, 48, 70) for a in np.arange(0, 360, 22.5)] + [(0, 90)]; GRID, GAP, LEAST = (.12, .30, .60), (.05, .20, .50), (3, 3, 3)          # metres, metres, rays
ROUND = 24          # metres of ground round the house: a look that falls by 5 degrees and meets a wall two metres below the ground came through the ground 23 m before
TOUCH = 1.5          # metres


def marks(z, L, G, beside=()):
    """Numbers of the triangles of a level that are seen from behind, and for each the largest area in one look with the direction of this look. G: the triangles of the ground round the house. beside: its neighbours."""
    P, I, M = z[f"pos{L}"].astype(np.float64), z[f"idx{L}"].reshape(-1, 3), z[f"em{L}"][:, 0]; m = M[I[:, 0]]; T = P[I][:, :, [0, 2, 1]] * (1, -1, 1); c = np.round(T.reshape(-1, 3).mean(0)); G = [G]          # x east, y north, z up
    for s in beside:
        n = np.load(os.path.join(OUT, s + ".npz")); K = max(k for k in range(L + 1) if f"pos{k}" in n.files); J = n[f"idx{K}"].reshape(-1, 3); N = n[f"pos{K}"].astype(np.float64)[J][:, :, [0, 2, 1]] * (1, -1, 1); G.append(N[~np.isin(n[f"em{K}"][J[:, 0], 0], LEAF)])
    T, G = T - c, np.concatenate(G) - c
    area = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2; k = np.flatnonzero((area > 1e-7) & ~np.isin(m, LEAF)); n = len(k); T, both = np.concatenate([T[k], G]), np.r_[np.isin(m[k], BOTH), np.ones(len(G), bool)]; hits, top, best = np.zeros(n, np.int64), np.zeros(n, np.int64), np.zeros((n, 2), np.int64); rng = np.random.default_rng(7); res = GRID[L]
    for i, (a, e) in enumerate(LOOKS):
        a, e = math.radians(a), math.radians(e); to = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)]); right = np.array([math.cos(a), -math.sin(a), 0.0]); up = np.cross(to, right); Q = T @ np.stack([right, up, to], 1)          # the eye stands far away in the direction `to`; right x up = to
        lo, hi = Q[:n].reshape(-1, 3).min(0), Q[:n].reshape(-1, 3).max(0); o = lo[:2] - res * rng.random(2); w, h = (np.ceil((hi[:2] - o) / res).astype(int) + 1).tolist(); now = np.zeros(len(T), np.int64); look(Q, both, res, o[0], o[1], w, h, GAP[L], now); now = now[:n]; hits += now; more = now > top; top[more] = now[more]; best[more] = np.round(LOOKS[i])
    m = hits >= LEAST[L]; return k[m], np.c_[top[m] * res * res, best[m]]


def around(x, y):
    """The ground round these points, with a curtain from its rim down into the depth: no look slips in below it."""
    a, b, c, d = float(x.min()) - ROUND, float(y.min()) - ROUND, float(x.max()) + ROUND, float(y.max()) + ROUND; cloth = peep.curtain(a + 1, b + 1, c - 1, d - 1).astype(np.float64); cloth[..., 2] += np.where(cloth[..., 2] > -89, .3, 0)          # peep.py lets it end .3 m below the ground: a flat look would slip in there
    return np.concatenate([peep.terrain(a, b, c, d), cloth])


def one(slug, beside=()):
    f = os.path.join(OUT, slug + ".npz"); s = os.stat(f); z = np.load(f); r, seen = {}, {}; say = [slug]; x, y = z["pos0"][:, 0], -z["pos0"][:, 2]; G = around(x, y)
    for L in (0, 1, 2):
        if f"pos{L}" not in z.files or f"idx{L}" not in z.files: continue
        t, n = marks(z, L, G, beside); r[str(L)] = t.tolist(); seen[str(L)] = np.round(n, 2).tolist(); say.append(f"L{L} {len(t)} of {len(z[f'idx{L}']) // 3}, largest {n[:, 0].max() if len(n) else 0:.1f} m²")
    now = os.stat(f)
    if (now.st_size, now.st_mtime_ns) != (s.st_size, s.st_mtime_ns): return slug + ": written again meanwhile"
    os.makedirs(AIR, exist_ok=True); q = os.path.join(AIR, slug + ".json"); json.dump(dict(slug=slug, size=s.st_size, mtimeMs=s.st_mtime_ns / 1e6, levels=r, seen=seen), open(q + ".tmp", "w")); os.replace(q + ".tmp", q); return " | ".join(say)


def spots(slug):
    """The marked places of which most is seen, neighbours within a metre that are seen from the same direction joined."""
    from scipy.spatial import cKDTree; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    z = np.load(os.path.join(OUT, slug + ".npz")); J = json.load(open(os.path.join(AIR, slug + ".json"))); print(slug)
    for L, t in J["levels"].items():
        t = np.array(t, int); n = np.array(J["seen"][L], float).reshape(-1, 3)
        if not len(t): continue
        P, I, M = z[f"pos{L}"], z[f"idx{L}"].reshape(-1, 3), z[f"em{L}"][:, 0]; c = P[I[t]].mean(1); A = n[:, 0]; p = cKDTree(np.c_[c, n[:, 1] * 9, n[:, 2] * 9]).query_pairs(1.0, output_type="ndarray"); g = connected_components(coo_matrix((np.ones(len(p)), (p[:, 0], p[:, 1])), (len(t), len(t))), False)[1]
        for i in np.argsort(-np.bincount(g, A))[:10]: k = g == i; q = c[k].mean(0); mm = M[I[t[k], 0]]; A[k].sum() < .15 or print(f"  L{L} ({q[0]:.1f}, {-q[2]:.1f}) height {q[1]:.1f}: {A[k].sum():.2f} m² of {k.sum()} faces seen from {n[k][0, 1]:.0f}°, {n[k][0, 2]:.0f}° high; {', '.join(sorted({NAME.get(int(v), '?') for v in mm}))[:70]}")


if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if not a.startswith("--") and not a.isdigit()]; t0 = time.time()
    if "--list" in sys.argv: [spots(s) for s in names]; sys.exit()
    if not names:
        for f in sorted(os.listdir(OUT)):
            if not f.endswith(".npz") or f[0] == "_" or f.startswith(("ground-", "rails-")) or f.count(".") > 1: continue
            s, q = os.stat(os.path.join(OUT, f)), os.path.join(AIR, f[:-4] + ".json")
            if not os.path.exists(q) or abs((j := json.load(open(q)))["mtimeMs"] - s.st_mtime_ns / 1e6) > 2 or j["size"] != s.st_size: names.append(f[:-4])
    near = lambda s: [q for q in H.slugs() if q != s and H.box(q) and all(H.box(q)[i] < H.box(s)[i + 2] + TOUCH and H.box(q)[i + 2] > H.box(s)[i] - TOUCH for i in (0, 1))]; near = [near(s) for s in names]
    jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 1
    if jobs > 1 and len(names) > 1:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(jobs) as p:
            for l in p.map(one, names, near): print(l, flush=True)
    else:
        for s, n in zip(names, near): print(one(s, n), flush=True)
    print(f"{len(names)} houses, {time.time() - t0:.0f} s")
