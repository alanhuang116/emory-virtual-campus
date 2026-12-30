"""From drawn parts to finished meshes: close T-junctions, weld, ambient occlusion, checks."""
from __future__ import annotations
import numpy as np
from .mesh import GLASS, MAT, MAT_KIND, MAT_NAME, unit
from . import _fast

AO_RADIUS = 5.0      # metres; the runtime's baked sky visibility takes over beyond that
GROUND_WEIGHT = .35  # sunlit ground reflects light, so it darkens much less than a wall would
_STRUCT = np.array([MAT_KIND.get(i) in ("wall", "roof", "ground") for i in range(256)])


def drop_slivers(P, I, eps=1e-9):
    c = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); return I[np.linalg.norm(c, axis=1) > eps]


def close_tjunctions(P, N, T, E, I, tol=6e-4, passes=5):
    """Insert the corner points of neighbours into edges they touch, so that no background shines through. Only stone and roof, not joinery."""
    added = 0
    for _ in range(passes):
        q = np.round(P / 2e-4).astype(np.int64); _, pid = np.unique(q, axis=0, return_inverse=True); pid = pid.reshape(-1); tri = np.flatnonzero(_STRUCT[E[I[:, 0], 0]])
        if not len(tri): break
        a = I[tri][:, [0, 1, 2]].reshape(-1); b = I[tri][:, [1, 2, 0]].reshape(-1); n = int(pid.max()) + 1; code = pid[a] * n + pid[b]; rev = pid[b] * n + pid[a]; open_ = ~np.isin(code, rev); ea, eb = a[open_], b[open_]; et = np.repeat(tri, 3)[open_]; es = np.tile([0, 1, 2], len(tri))[open_]
        _, first = np.unique(pid[np.r_[ea, eb]], return_index=True); pts = P[np.r_[ea, eb][first]]; cell = 1.0; mn = P.min(0) - .01; dims = np.maximum(((P.max(0) - mn) / cell).astype(int) + 2, 1)
        c = ((pts - mn) / cell).astype(int); k = (c[:, 0] * dims[1] + c[:, 1]) * dims[2] + c[:, 2]; o = np.argsort(k, kind="stable"); start = np.zeros(dims.prod() + 1, np.int64); np.add.at(start, k + 1, 1); start = np.cumsum(start)
        oe, op, ot = _fast.tjunctions(P[ea], P[eb], pts, start, o, cell, mn, dims.astype(np.int64), tol)
        if not len(oe): break
        s = np.lexsort((ot, oe)); oe, op, ot = oe[s], op[s], ot[s]; done = set(); drop = []; new = []; add = []; base = len(P); i = 0
        while i < len(oe):
            j = i
            while j < len(oe) and oe[j] == oe[i]: j += 1
            e = oe[i]; t = et[e]
            if t not in done:
                done.add(t); drop.append(t); v = I[t]; A, B, C = v[es[e]], v[(es[e] + 1) % 3], v[(es[e] + 2) % 3]; prev = A; last = -1
                for m in range(i, j):
                    if ot[m] - last < 1e-6: continue
                    last = ot[m]; add.append((A, B, ot[m], op[m])); new.append((prev, base + len(add) - 1, C)); prev = base + len(add) - 1
                new.append((prev, B, C))
            i = j
        A = np.array([x[0] for x in add]); B = np.array([x[1] for x in add]); t = np.array([x[2] for x in add])[:, None]; P = np.r_[P, pts[[x[3] for x in add]]]; N = np.r_[N, unit(N[A] * (1 - t) + N[B] * t)]; T = np.r_[T, T[A] * (1 - t) + T[B] * t]; E = np.r_[E, E[A]]
        I = np.r_[np.delete(I, drop, 0), np.array(new, np.int64)]; added += len(add)
    return P, N, T, E, I, added


def weld(P, N, T, E, I):
    """Merge equal vertices (0.1 mm, half a degree, 1 mm of uv) and drop unused ones."""
    K = np.c_[np.round(P * 1e4), np.round(N * 200), np.round(T * 1e3), E].astype(np.int64); K = np.ascontiguousarray(K); v = K.view([("", K.dtype)] * K.shape[1]).ravel(); _, first, inv = np.unique(v, return_index=True, return_inverse=True); I = inv.reshape(-1)[I]
    I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 2] != I[:, 0])]; used = np.unique(I); m = np.full(len(first), -1); m[used] = np.arange(len(used)); f = first[used]; return P[f], N[f], T[f], E[f], m[I]


class Rays:
    """Ray caster over a triangle soup."""
    def __init__(self, tris, weight=None): V = np.asarray(tris, float); self.V0, self.E1, self.E2 = V[:, 0].copy(), V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]; self.w = np.ones(len(V)) if weight is None else np.asarray(weight, float); self.bvh = _fast.bvh_build(V[:, 0].copy(), V[:, 1].copy(), V[:, 2].copy())
    def cast(self, O, D, tmax=1e4):
        O = np.atleast_2d(np.asarray(O, float)); D = np.broadcast_to(np.asarray(D, float), O.shape).copy()
        if not len(self.V0): return np.broadcast_to(np.asarray(tmax, float), len(O)).copy(), np.full(len(O), -1)  # nothing to hit; the search would never end in an empty tree
        return _fast.ray_hits(O.copy(), D, np.broadcast_to(np.asarray(tmax, float), len(O)).copy(), self.V0, self.E1, self.E2, *self.bvh)
    def ao(self, P, N, rays=64, radius=AO_RADIUS): k = np.arange(rays); r = np.sqrt((k + .5) / rays); a = k * 2.399963; return _fast.ao_bake(P.copy(), N.copy(), np.c_[np.cos(a) * r, np.sin(a) * r], self.w, radius, self.V0, self.E1, self.E2, *self.bvh)


def ambient(P, N, E, I, ground=None, rays=64, density=9.0, most=60):
    """Openness 0-255 for every vertex. Many points all over the surface are measured and the vertex values fitted to them by least squares
    (Kavan et al. 2011), so that the small dark spot beside a sill does not smear across the whole wall."""
    from scipy.sparse import coo_matrix, diags
    from scipy.sparse.linalg import cg
    tri = P[I]; w = np.ones(len(tri)); cr = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); ar = np.linalg.norm(cr, axis=1) / 2; fn = unit(cr)
    R = Rays(np.r_[tri, ground], np.r_[w, np.full(len(ground), GROUND_WEIGHT)]) if ground is not None and len(ground) else Rays(tri, w)
    k = np.clip(np.ceil(ar * density), 1, most).astype(int); t = np.repeat(np.arange(len(I)), k); j = np.arange(len(t)) - np.repeat(np.cumsum(k) - k, k)
    u = (j * .7548776662466927 + np.modf(t * .618034)[0] + .5) % 1; v = (j * .5698402909980532 + np.modf(t * .414214)[0] + .5) % 1; f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]; one = k[t] == 1; u[one] = v[one] = 1 / 3
    gn = np.r_[fn, np.tile([[0, 0, 1.0]], (len(R.V0) - len(fn), 1))]; n = len(P); B = np.c_[1 - u - v, u, v]; ws = np.maximum(ar[t] / k[t], 1e-9)
    def buried(t, B): Q = (tri[t] * B[..., None]).sum(1) + fn[t] * .008; H = R.cast(Q, fn[t], 1.5)[1]; return Q, (H >= 0) & ((fn[t] * gn[H]).sum(1) > 0)  # a back face straight ahead: under a quoin or a shutter, nobody sees it
    Q, hid = buried(t, B); lost = np.flatnonzero((np.bincount(t, ~hid, len(I)) == 0) & (ar > 2e-4))
    if len(lost):  # all its points are covered: perhaps an edge still shows
        C = np.array([(.92, .04, .04), (.04, .92, .04), (.04, .04, .92), (.48, .48, .04), (.04, .48, .48), (.48, .04, .48), (.72, .24, .04), (.24, .72, .04), (.04, .72, .24), (.04, .24, .72), (.24, .04, .72), (.72, .04, .24)]); t2 = np.repeat(lost, len(C)); B2 = np.tile(C, (len(lost), 1)); Q2, h2 = buried(t2, B2); s = ~h2
        t, B, Q, hid, ws = np.r_[t, t2[s]], np.r_[B, B2[s]], np.r_[Q, Q2[s]], np.r_[hid, h2[s]], np.r_[ws, np.maximum(ar[t2[s]] / len(C), 1e-9)]
    a = R.ao(Q, fn[t], rays); ws = np.where(hid, ws * 1e-4, ws)
    J = I[t]; rows = np.repeat(np.arange(len(t)), 3)
    A = coo_matrix(((B * np.sqrt(ws)[:, None]).ravel(), (rows, J.ravel())), (len(t), n)).tocsr(); rhs = A.T @ (a * np.sqrt(ws)); mass = np.bincount(J.ravel(), (B * ws[:, None]).ravel(), n) + 1e-12; mean = np.bincount(J.ravel(), (B * (ws * a)[:, None]).ravel(), n) / mass
    g = np.isin(E[I[:, 0], 0], sorted(GLASS)); mu = np.where(g, 4.0, .04) * np.maximum(ar, 1e-9); i0 = I[:, [0, 1, 2]].ravel(); i1 = I[:, [1, 2, 0]].ravel(); m = np.repeat(mu, 3)  # one even value on each pane, almost free on walls
    L = coo_matrix((np.r_[m, m, -m, -m], (np.r_[i0, i1, i0, i1], np.r_[i0, i1, i1, i0])), (n, n)).tocsr(); M = (A.T @ A + L + diags(mass * .12)).tocsr(); d = M.diagonal(); x, _ = cg(M, rhs + mass * .12 * mean, x0=mean, rtol=1e-4, maxiter=120, M=diags(1 / d))
    return np.clip(np.round(x * 255), 0, 255).astype(np.uint8)


# ---------------------------------------------------------------------------------------------- checks
def inverted(P, I, ground=None, rays=32, sample=40000):
    """Triangles whose back can be seen from the open air: they would be invisible from there, because the renderer draws front faces only."""
    t = P[I]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); ar = np.linalg.norm(n, axis=1) / 2; n = unit(n); c = t.mean(1); _, tw, cnt = np.unique(np.round(c * 2e3).astype(np.int64), axis=0, return_inverse=True, return_counts=True)
    k = np.flatnonzero((ar > 1e-4) & (cnt[tw.reshape(-1)] == 1)); k = k if len(k) <= sample else k[np.linspace(0, len(k) - 1, sample).astype(int)]  # faces drawn from both sides are left out
    i = np.arange(rays); r = np.sqrt((i + .5) / rays); a = i * 2.399963; S = np.c_[np.cos(a) * r, np.sin(a) * r, np.sqrt(1 - r * r) + 1e-3]; R = Rays(np.r_[t, ground] if ground is not None and len(ground) else t)
    N = -n[k]; ux = unit(np.cross(N, np.where(np.abs(N[:, 2:]) < .9, [[0, 0, 1.0]], [[1.0, 0, 0]]))); uy = np.cross(N, ux); D = unit(S[None, :, :1] * ux[:, None] + S[None, :, 1:2] * uy[:, None] + S[None, :, 2:] * N[:, None]).reshape(-1, 3)
    _, H = R.cast(np.repeat(c[k] + N * .003, rays, 0), D, 300.0); free = ((H < 0) & (D[:, 2] > -.02)).reshape(len(k), rays).mean(1); return k[free > .15]


def coplanar_overlaps(P, E, I, tol=.003, limit=40):
    """Pairs of different materials lying in one plane on top of each other: they would flicker. Returns [(area, material, material, centre)]."""
    from shapely import STRtree, polygons
    t = P[I]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); ar = np.linalg.norm(n, axis=1) / 2; n = unit(n); ok = np.flatnonzero(ar > 2e-3); q = np.round(n[ok] * 60).astype(int); key = {}
    for i, k in zip(ok, map(tuple, q)): key.setdefault(k, []).append(i)
    out = []
    for k, ids in key.items():
        ids = np.array(ids); nn = unit(n[ids].mean(0)); d = t[ids].mean(1) @ nn; o = np.argsort(d); ids, d = ids[o], d[o]; cut = np.flatnonzero(np.diff(d) > tol) + 1; ax = unit(np.cross(nn, [0, 0, 1.0] if abs(nn[2]) < .9 else [1.0, 0, 0])); ay = np.cross(nn, ax)
        for g in np.split(ids, cut):
            if len(g) < 2 or len(np.unique(E[I[g, 0], 0])) < 2: continue
            pl = polygons(np.stack([t[g] @ ax, t[g] @ ay], -1)); m = E[I[g, 0], 0]; a, b = STRtree(pl).query(pl, predicate="intersects"); s = (a < b) & (m[a] != m[b])
            for i, j in zip(a[s], b[s]):
                w = pl[i].intersection(pl[j]).area
                if w > 4e-3: out.append((round(w, 3), MAT_NAME.get(int(m[i])), MAT_NAME.get(int(m[j])), np.round(t[g[i]].mean(0), 2).tolist()))
    return sorted(out, reverse=True, key=lambda x: x[0])[:limit]


def flat_uv(P, T, I):
    """Triangles whose uv has no area although they have some: the shader cannot tell which way their texture runs."""
    a, b, c = (P[I[:, k]] for k in range(3)); A = np.linalg.norm(np.cross(b - a, c - a), axis=1); p, q, r = (T[I[:, k]] for k in range(3)); e, f = q - p, r - p; return np.flatnonzero((A > 1e-9) & (np.abs(e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]) < 1e-3 * A))


U_NEAR = 250  # metres; see near_u()
V_MIN, V_MAX = -32.0, 95.9  # the packed form keeps texture heights in this range (format.ts, 16 bits at 1/512 m); beyond it they stand still and the texture turns into streaks


def near_u(P, N, T, E, I):
    """Materials from 200 on share their numbers with the bars of windows, and the runtime tells the two apart by the way along the face, which stays within 256 m for a solid face (format.ts, simple.glsl.ts): beyond that phones and old laptops see glass. Each connected surface comes back by whole 2.4 m."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    bad = (E[:, 0] >= 200) & (T[:, 0] > -16000) & (np.abs(T[:, 0]) > U_NEAR)
    if not bad.any(): return T
    n = len(P); own = T[:, 0] > -16000; _, k = connected_components(coo_matrix((np.ones(2 * len(I), np.int8), (np.r_[I[:, 0], I[:, 0]], np.r_[I[:, 1], I[:, 2]])), shape=(n, n)), directed=False); m = int(k.max()) + 1; lo, hi = np.full(m, np.inf), np.full(m, -np.inf); np.minimum.at(lo, k[own], T[own, 0]); np.maximum.at(hi, k[own], T[own, 0]); hit = np.zeros(m, bool); hit[k[bad]] = True
    far = np.zeros(m); far[hit] = np.round((lo[hit] + hi[hit]) / 4.8) * 2.4; T = T.copy(); T[own, 0] -= far[k[own]]
    if (hi - lo)[hit].max() > 2 * U_NEAR: raise ValueError(f"a surface of a material from 200 on is {(hi - lo)[hit].max():.0f} m long: cut it into pieces of less than {2 * U_NEAR} m")
    return T


def range_uv(P, N, T, E, I):
    """Faces whose texture height leaves the packed range get it back by whole 2.4 m (deck_stalls: by its rows): each connected surface as one, very long ones in bands of 96 m."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    T = near_u(P, N, T, E, I); g = ~np.isin(E[:, 0], sorted(GLASS)) & (T[:, 0] > -16000); bad = g & ((T[:, 1] < V_MIN) | (T[:, 1] > V_MAX))
    if not bad.any(): return P, N, T, E, I
    n = len(P); _, k = connected_components(coo_matrix((np.ones(2 * len(I), np.int8), (np.r_[I[:, 0], I[:, 0]], np.r_[I[:, 1], I[:, 2]])), shape=(n, n)), directed=False); m = int(k.max()) + 1; lo, hi = np.full(m, np.inf), np.full(m, -np.inf); np.minimum.at(lo, k, T[:, 1]); np.maximum.at(hi, k, T[:, 1]); hit = np.zeros(m, bool); hit[k[bad]] = True
    step = np.where(E[:, 0] == MAT["deck_stalls"], 16.8, 2.4) if "deck_stalls" in MAT else np.full(n, 2.4); T = T.copy(); s1 = np.zeros(m); s1[k] = step; one = hit & (hi - lo < V_MAX - V_MIN - 2 * s1 - .5); move = np.where(one, np.round((32 - (lo + hi) / 2) / np.maximum(s1, .1)) * s1, 0.0); T[:, 1] += move[k]
    long = np.flatnonzero((hit & ~one)[k[I[:, 0]]])
    if not len(long): return P, N, T, E, I
    W = np.floor(96 / step[I[long, 0]]) * step[I[long, 0]]; band = np.floor((T[I[long], 1].min(1) - V_MIN) / W).astype(int); key = np.c_[I[long].ravel(), np.repeat(band, 3)]; u, inv = np.unique(key, axis=0, return_inverse=True); w = u[:, 0]; I = I.copy(); I[long] = n + inv.reshape(-1, 3); t = T[w].copy(); t[:, 1] -= u[:, 1] * np.floor(96 / step[w]) * step[w]; return np.r_[P, P[w]], np.r_[N, N[w]], np.r_[T, t], np.r_[E, E[w]], I


DRAWN = ("solar_array", "deck_stalls", "fan")  # their pattern lies where the script puts it, so the farther stages keep the texture coordinates
NO_UV = (-16384.0, -32.0)  # the runtime takes texture coordinates from the position where it finds these (format.ts: u = v = 0)


def compact(P, N, T, E, I, step):
    """Farther stages of ordinary buildings: positions on a grid of `step` metres along the building's own axes and no texture coordinates on walls and
    roofs. Such numbers repeat, so the stage takes about a third of the room; the game loads these stages of all buildings at the start."""
    T = T.copy(); T[~np.isin(E[:, 0], np.array(sorted(set(GLASS) | {MAT[m] for m in DRAWN if m in MAT})))] = NO_UV; return np.round(P / step) * step, N, T, E, I


def compact_ao(a, I):
    """Eight steps are enough from afar; single rectangles (window pictures) get one value."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n = len(a); _, k = connected_components(coo_matrix((np.ones(2 * len(I), np.int8), (np.r_[I[:, 0], I[:, 0]], np.r_[I[:, 1], I[:, 2]])), shape=(n, n)), directed=False); m = np.bincount(k); a = np.asarray(a, float); mean = np.bincount(k, a) / m
    return np.round(np.minimum(np.round(np.where(m[k] <= 4, mean[k], a) * (31 / 1020)) * 4, 31) * (255 / 31)).astype(np.uint8)


def mend_uv(P, N, T, E, I):
    """Give those triangles corners of their own with a plain projection: metres to the right and metres up."""
    k = flat_uv(P, T, I)
    if not len(k): return P, N, T, E, I
    v = I[k].reshape(-1); Q = P[v]; n = np.repeat(unit(np.cross(P[I[k, 1]] - P[I[k, 0]], P[I[k, 2]] - P[I[k, 0]])), 3, 0); flat = np.abs(n[:, 2]) > .94; h = unit(np.where(flat[:, None], [1.0, 0, 0], np.cross([0, 0, 1.0], n))); w = np.cross(n, h)
    I = I.copy(); I[k] = len(P) + np.arange(len(v)).reshape(-1, 3); return np.r_[P, Q], np.r_[N, N[v]], np.r_[T, np.c_[(Q * h).sum(1), (Q * w).sum(1)]], np.r_[E, E[v]], I
