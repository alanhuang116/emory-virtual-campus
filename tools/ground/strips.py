"""Narrow strips between two barriers (the two sides of a wall, the gap between a wall and the rim of a pit) hold no node of the grid and seldom a return of the survey.  Such a piece of ground has no height of
its own: it belongs to the ground beside it with which it shares the longest border, and to the lower one if that does not decide, because a wall that stands in the gap hides it there.

  mend(G)            G: cut.Ground -> heights of all corners, and the strips that got another height
  settle(C, H, h)    the same for heights.py, before it writes: C the cut cells, H the grid, h the heights of their free corners
  main()             the same for what is published already: public/assets/ground/cuts.bin.gz.  After it: walk.py, bake.mjs, pieces.py, the packer of the buildings

Before 24 December 2026 they had the height 0, or 9 m more or less than the survey: a pillar of paving nine metres high on the steps of the building numbered 1561 in Emory Village, slabs on the lawn beside the brick walk, pits at the ends of walls."""
import gzip, os, struct
import numpy as np
import cut
from gcommon import *
Q, N = cut.Q, cut.N


def pieces(G):
    """Faces of the cut cells {(cell, face): corners}, the place of a corner in 1/128 m, and the faces joined over the sides of the cells."""
    at = np.flatnonzero(G.cell >= 0); at = at[np.argsort(G.cell[at])]; u, v = np.rint(G.u * Q).astype(int), np.rint(G.v * Q).astype(int); F, place = {}, {}
    for k, c in enumerate(at):
        r, c = divmod(int(c), N)
        for i in range(G.first[k], G.first[k + 1]): place[i] = (c * Q + u[i], r * Q + v[i])
        for t in G.T[G.tfirst[k]:G.tfirst[k + 1]]: F.setdefault((k, int(t[3])), []).append(G.first[k] + t[:3])
    side = {}; up = {f: f for f in F}
    def root(f):
        while up[f] != f: up[f] = up[up[f]]; f = up[f]
        return f
    for f, T in F.items():
        for i in {int(i) for t in T for i in t}:
            if u[i] in (0, Q) or v[i] in (0, Q): side.setdefault((*place[i], round(float(G.h[i]), 4)), []).append(f)
    for L in side.values():
        for f in L[1:]:
            if f[0] != L[0][0]: up[root(f)] = root(L[0])
    P = {}
    for f in F: P.setdefault(root(f), []).append(f)
    node = lambda f: any(u[i] in (0, Q) and v[i] in (0, Q) for t in F[f] for i in t); return F, place, [(L, not any(map(node, L))) for L in P.values()]


def rim(T):
    """The sides of a face that it does not share with itself."""
    E = {}
    for t in T:
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])): E.setdefault(tuple(sorted((int(a), int(b)))), []).append(1)
    return [e for e, n in E.items() if len(n) == 1]


def mend(G, far=5., log=print):
    F, place, P = pieces(G); h = G.h.copy(); narrow = {f for L, none in P if none for f in L}; by = {}; done = []
    for f in F: by.setdefault(f[0], []).append(f)
    for L, none in P:
        if not none: continue
        beside, own = {}, sorted({int(i) for f in L for t in F[f] for i in t}); B = []  # heights of the other ground at each corner; the borders with it
        for k, n in L:
            for f in by[k]:
                if f in narrow: continue
                for i in {int(i) for t in F[f] for i in t}: beside.setdefault(place[i], []).append(float(G.h[i]))
                R = {tuple(sorted((place[a], place[b]))): (G.h[a] + G.h[b]) / 2 for a, b in rim(F[f])}
                for a, b in rim(F[k, n]):
                    z = R.get(tuple(sorted((place[a], place[b]))))
                    if z is not None: B.append((float(np.hypot(place[a][0] - place[b][0], place[a][1] - place[b][1])) / Q, float(z)))
        off = max((min(abs(G.h[i] - z) for z in beside[place[i]]) for i in own if place[i] in beside), default=0); zero = any(abs(G.h[i]) < .0015 for i in own); x, y = X0 + np.mean([place[i][0] for i in own]) / Q, Y1 - np.mean([place[i][1] for i in own]) / Q
        if off < far and not zero: continue
        if not B: B = [(1., z) for i in own for z in beside.get(place[i], [])]  # a splinter that touches the others with its corners only
        if not B: log(f"  nothing beside it, left: ({x:.1f}, {-y:.1f})"); continue
        B.sort(key=lambda b: b[1]); z = np.array([b[1] for b in B]); w = np.array([b[0] for b in B]); j = int(np.argmax(np.diff(z))) + 1 if len(z) > 1 and np.diff(z).max() > .5 else len(z); low, high = w[:j].sum(), w[j:].sum(); lo, hi = (z[:j].min(), z[:j].max()) if low * 1.25 >= high else (z[j:].min(), z[j:].max())
        new = {}
        for i in own:
            q = [z for z in beside.get(place[i], []) if lo - .6 < z < hi + .6]
            if q: new[place[i]] = float(np.mean([z for z in q if abs(z - min(q, key=lambda z: abs(z - (lo + hi) / 2))) < .3]))
        K = np.array(list(new)); Z = np.array(list(new.values()))
        for i in own:
            if place[i] not in new: d = 1 / (np.hypot(*(K - place[i]).T) + 2.); new[place[i]] = float((d * Z).sum() / d.sum())
        for i in own: h[i] = new[place[i]]
        done.append((x, -y, float(G.h[own].min()), float(G.h[own].max()), float(h[own].min()), float(h[own].max()))); log(f"  mended: ({x:.1f}, {-y:.1f}) from {G.h[own].min():.2f} .. {G.h[own].max():.2f} to {h[own].min():.2f} .. {h[own].max():.2f}; borders {low:.2f} m low, {high:.2f} m high")
    log("narrow strips mended:", len(done)); return h, done


def settle(C, H, h):
    G = cut.Ground(H, (C, h)); new, _ = mend(G); o = h.copy(); V = [q for _, _, v, _ in C.cells for q in v]
    for i in np.flatnonzero(new != G.h):
        if V[i][0] == 1: o[V[i][1]] = new[i]
    return o


def main():
    f = os.path.join(SHIP, "cuts.bin.gz"); b = bytearray(gzip.decompress(open(f, "rb").read())); n, nv, nt = struct.unpack_from("<III", b); G = cut.Ground(); h, done = mend(G); z = np.clip(np.rint((h - G.off) / G.scale), 0, 65535).astype(int); o = 12 + 6 * n + 2 * nv
    b[o:o + nv] = (z & 255).astype(np.uint8).tobytes(); b[o + nv:o + 2 * nv] = (z >> 8).astype(np.uint8).tobytes()
    if done: open(f, "wb").write(gzip.compress(bytes(b), 9, mtime=0)); print("cuts.bin.gz", os.path.getsize(f) // 1000, "kB")


if __name__ == "__main__": main()
