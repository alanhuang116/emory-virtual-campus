"""Shared by the four science buildings of 2001 to 2015 (Math & Science, Emerson, Atwood, PAIS). Starts with _, so build_all.py leaves it out."""
import os, sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "textures"))
import layout
from kit.mesh import mat_id


def rosy(b, mat="marble_pink"):
    """Call it last in build(): after the walls are drawn, every piece of pink marble is moved to a pink place of the pattern."""
    done = b.finish
    def finish(): done(); _rosy(b, mat)
    b.finish = finish


def _rosy(b, mat):
    """The pink marble of these buildings has no pale pieces, but a quarter of the pieces in the wall pattern are. Every stone gets a pink piece of its own that is long
    enough for it; long mouldings move to a stretch of the pattern without pale pieces."""
    W = layout.panels(19, (16, 16), 15, 10, 20); W.pack(); rows = [r for r in W.rows if r[4] >> 3 >= 2]; pale = np.ones((layout.NY, layout.NX), bool)
    for x, y, w, h, _, _ in rows:
        for j in range(h + 1): pale[(y + j) % layout.NY, np.arange(x, x + w + 1) % layout.NX] = False
    R = np.array([(x, y, w + 1, h + 1) for x, y, w, h, _, _ in rows]) * .1; rng = np.random.default_rng(5); order = np.c_[rng.permutation(np.repeat(np.arange(layout.NX), 16))[:6000], rng.integers(0, layout.NY, 6000)]
    for g in b.geo:
        P, N, T, E, I = g.arrays(); F = I[E[I[:, 0], 0] == mat_id(mat)] if len(I) else I
        if not len(F): continue
        T = T.astype(float).copy(); used = np.unique(F); key = np.round(np.c_[P[used], T[used]] * 1e3).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.reshape(-1); at = -np.ones(len(P), np.int64); at[used] = inv; G = at[F]; n = inv.max() + 1
        lab = connected_components(coo_matrix((np.ones(2 * len(G)), (np.r_[G[:, 0], G[:, 1]], np.r_[G[:, 1], G[:, 2]])), (n, n)), directed=False)[1]; lf = lab[G[:, 0]]; lv = lab[inv]
        for c in range(lab.max() + 1):
            v = used[lv == c]; f = F[lf == c]; off = np.floor(E[v[0], 2] / 255 * 32) * .8; t = T[v] + (off, 0); lo, hi = t.min(0), t.max(0); d = hi - lo; h = int(abs(P[v].mean(0) @ (173.1, 311.7, 97.3)) * 4)
            fit = R[(R[:, 2] > d[0] + .03) & (R[:, 3] > d[1] + .03)]
            if len(fit): r = fit[h % len(fit)]; T[v] += r[:2] + (r[2:] - d) * (.5, .5) - lo; continue
            A, B, C = (T[f[:, k]] + (off, 0) for k in range(3)); m = 9; q = [(i / m, j / m) for i in range(m + 1) for j in range(m + 1 - i)]; S = np.concatenate([A + (B - A) * i + (C - A) * j for i, j in q]); cell = np.unique(np.floor(S / .1).astype(int), axis=0)
            best = min(((pale[(cell[:, 1] + dy) % layout.NY, (cell[:, 0] + dx) % layout.NX].sum(), k) for k, (dx, dy) in enumerate(np.roll(order, h % 997, 0))), default=(0, 0)); dx, dy = np.roll(order, h % 997, 0)[best[1]]; T[v] += (dx * .1, dy * .1)
        g.P, g.N, g.T, g.E, g.I = [P], [N], [T], [E], [I]
