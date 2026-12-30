"""Openings in a finished building that one sees from the air, each as a whole. The companion of above.py, which measures single triangles.

    python tools/buildings/openings.py eagle whscab             these houses, near level, openings of one square metre or more
    python tools/buildings/openings.py --all --jobs 6 -a 2      every house, openings of two square metres or more
    python tools/buildings/openings.py eagle -L 1               the middle level

above.py marks the faces that show their back, and the packer gives them a second side. That does not help where the look leaves the house again on its far side: there a wall or a
step between two roofs is missing in the model. For every look of above.py this one takes the connected patches where the first face shows its back, checks each with exact rays (so that the
3 mm rims of thin pipes do not count) and finds from the front faces round the patch the opening through which the look came in. Patches of one opening are joined. Printed: the largest area
in one look, its direction, the box and the middle of the opening (campus metres, height above 280), and what is seen behind it."""
from __future__ import annotations
import math, os, sys, time
import above as A, holes as H          # above.py sets the number of threads: before numpy
import numpy as np
from numba import njit
from scipy import ndimage
from kit.bake import Rays
SEAM = .003


@njit(cache=True)
def shot(T, both, res, ox, oy, w, h, gap):
    """Depth of the first face and of the first front along each ray of one look, and the number of that first face."""
    z = np.full((h, w), -1e9, np.float32); f = np.full((h, w), -1e9, np.float32); who = np.full((h, w), -1, np.int32)
    for t in range(len(T)):
        ax, ay, az, bx, by, bz, cx, cy, cz = T[t, 0, 0], T[t, 0, 1], T[t, 0, 2], T[t, 1, 0], T[t, 1, 1], T[t, 1, 2], T[t, 2, 0], T[t, 2, 1], T[t, 2, 2]; det = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(det) < 1e-9: continue
        c0 = max(int(math.ceil((min(ax, bx, cx) - SEAM - ox) / res - .5)), 0); c1 = min(int(math.floor((max(ax, bx, cx) + SEAM - ox) / res - .5)), w - 1); r0 = max(int(math.ceil((min(ay, by, cy) - SEAM - oy) / res - .5)), 0); r1 = min(int(math.floor((max(ay, by, cy) + SEAM - oy) / res - .5)), h - 1)
        s = SEAM / abs(det); eu, ev, ew = s * math.hypot(cx - ax, cy - ay), s * math.hypot(bx - ax, by - ay), s * math.hypot(cx - bx, cy - by); lo, hi = min(az, bz, cz), max(az, bz, cz)
        for r in range(r0, r1 + 1):
            y = oy + (r + .5) * res
            for k in range(c0, c1 + 1):
                x = ox + (k + .5) * res; u = ((x - ax) * (cy - ay) - (cx - ax) * (y - ay)) / det; v = ((bx - ax) * (y - ay) - (x - ax) * (by - ay)) / det
                if u >= -eu and v >= -ev and u + v <= 1 + ew:
                    q = min(max(az + u * (bz - az) + v * (cz - az), lo), hi)
                    if q > z[r, k]: z[r, k] = q; who[r, k] = t
                    if (both[t] or det > 0) and q > f[r, k]: f[r, k] = q
    return z, f, who


def house(slug, L=0, least=1.0):
    """Openings of one house as text."""
    z = np.load(os.path.join(A.OUT, slug + ".npz")); P, I, M = z[f"pos{L}"].astype(np.float64), z[f"idx{L}"].reshape(-1, 3), z[f"em{L}"][:, 0]; m = M[I[:, 0]]; T = P[I][:, :, [0, 2, 1]] * (1, -1, 1); c = np.round(T.reshape(-1, 3).mean(0)); x, y = z["pos0"][:, 0], -z["pos0"][:, 2]; G = [A.around(x, y)]
    for s in [q for q in H.slugs() if q != slug and H.box(q) and all(H.box(q)[i] < H.box(slug)[i + 2] + A.TOUCH and H.box(q)[i + 2] > H.box(slug)[i] - A.TOUCH for i in (0, 1))]:
        n = np.load(os.path.join(A.OUT, s + ".npz")); K = max(k for k in range(L + 1) if f"pos{k}" in n.files); J = n[f"idx{K}"].reshape(-1, 3); G.append(n[f"pos{K}"].astype(np.float64)[J][:, :, [0, 2, 1]] * (1, -1, 1))
    G = np.concatenate(G) - c; T = T - c; area = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2; k = np.flatnonzero((area > 1e-7) & ~np.isin(m, A.LEAF)); n = len(k); T = np.concatenate([T[k], G]); both = np.r_[np.isin(m[k], A.BOTH), np.ones(len(G), bool)]; mat = m[k]; res = A.GRID[L]; gap = A.GAP[L]; out = []; caster = Rays(T); nn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    for a0, e0 in A.LOOKS:
        a, e = math.radians(a0), math.radians(e0); to = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)]); right = np.array([math.cos(a), -math.sin(a), 0.0]); up = np.cross(to, right); B = np.stack([right, up, to], 1); Q = T @ B
        lo, hi = Q[:n].reshape(-1, 3).min(0), Q[:n].reshape(-1, 3).max(0); o = lo[:2] - res * 1.5; w, h = (np.ceil((hi[:2] - o) / res).astype(int) + 2).tolist(); zz, ff, who = shot(Q, both, res, o[0], o[1], w, h, gap)
        b = (who >= 0) & (zz - ff > gap) & (who < n); lab, cnt = ndimage.label(b, np.ones((3, 3)))
        if not cnt: continue
        size = np.bincount(lab.ravel(), minlength=cnt + 1)
        for g in np.flatnonzero(size * res * res >= least):
            if g == 0: continue
            q = lab == g; r0, c0 = np.nonzero(q); O = np.c_[o[0] + (c0 + .5) * res, o[1] + (r0 + .5) * res, np.full(len(r0), hi[2] + 60)] @ B.T; d, f1 = caster.cast(O, -to); bad = (f1 >= 0) & (f1 < n) & ~both[np.maximum(f1, 0)] & ((nn[np.maximum(f1, 0)] @ to) < 0)
            if bad.any(): d2, f2 = caster.cast(O[bad] - to * (d[bad][:, None] + 1e-4), -to, gap); w2 = np.maximum(f2, 0); i2 = np.flatnonzero(bad); bad[i2[(f2 >= 0) & (both[w2] | ((nn[w2] @ to) > 0))]] = False
            if bad.sum() * res * res < least: continue
            size[g] = bad.sum(); rim = ndimage.binary_dilation(q, np.ones((3, 3))) & ~q & (who >= 0); mid = np.median(zz[q]); r_, c_ = np.nonzero(rim & (zz > mid + .15))
            if len(r_) < 4: r_, c_ = np.nonzero(rim)
            if not len(r_): continue
            E = np.c_[o[0] + (c_ + .5) * res, o[1] + (r_ + .5) * res, zz[r_, c_]]; near = E[E[:, 2] > np.percentile(E[:, 2], 50) - 1.5] @ B.T + c; mt = np.bincount(mat[who[q]]); rr, cc = np.nonzero(q); back = np.array([o[0] + (cc.mean() + .5) * res, o[1] + (rr.mean() + .5) * res, mid]) @ B.T + c
            out.append((size[g] * res * res, a0, e0, near.min(0), near.max(0), np.median(near, 0), A.NAME.get(int(mt.argmax()), "?"), back))
    out.sort(key=lambda t: -t[0]); groups = []
    for t in out:
        for g in groups:
            if np.abs(g[0][5] - t[5]).max() < 1.6 or (np.all(t[5] > g[0][3] - .6) and np.all(t[5] < g[0][4] + .6)): g.append(t); break
        else: groups.append([t])
    text = [f"{slug}, level {L}: {len(groups)} openings with {least} m2 or more"]
    for g in groups[:14]: t = g[0]; text.append(f"  {t[0]:5.2f} m2 from {t[1]:.0f} deg, {t[2]} high ({len(g)} looks) opening {np.round(t[3], 1).tolist()} .. {np.round(t[4], 1).tolist()} middle {np.round(t[5], 1).tolist()}  behind it {t[6]} at {np.round(t[7], 1).tolist()}")
    return len(groups), "\n".join(text)


def main():
    a = sys.argv[1:]; opt = lambda k, d: a[a.index(k) + 1] if k in a else d; L, least, jobs = int(opt("-L", 0)), float(opt("-a", 1)), int(opt("--jobs", 1)); skip = {a.index(k) + 1 for k in ("-L", "-a", "--jobs") if k in a}
    names = [n for i, n in enumerate(a) if not n.startswith("-") and i not in skip] if "--all" not in a else sorted(H.slugs(), key=lambda n: -os.path.getsize(os.path.join(A.OUT, n + ".npz"))); t0 = time.time(); found = 0
    if jobs > 1:
        from concurrent.futures import ProcessPoolExecutor
        house(names[0], L, least)          # compiles the loop once, before all ask for it at the same time
        with ProcessPoolExecutor(jobs) as pool: done = pool.map(house, names, [L] * len(names), [least] * len(names))
    else: done = (house(n, L, least) for n in names)
    for n, text in done:
        found += n
        if n or len(names) < 20: print(text, flush=True)
    print(f"{len(names)} houses, {found} openings, {time.time() - t0:.0f} s")


if __name__ == "__main__": main()
