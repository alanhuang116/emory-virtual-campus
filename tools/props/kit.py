"""Small mesh kit for street furniture and vehicles. Everything is a bag of quads (a triangle repeats its last corner).

Local frame of every prop: metres, X right, Y up, Z back. The front looks toward -Z, so an instance with heading 0 faces north.
UVs are metres (u along the grain); parts with text use atlas coordinates 0..1 instead (materials with flag ATLAS)."""
import numpy as np
from numba import njit, prange
UP = np.array([0., 1., 0.])


class Mesh:
    __slots__ = ("P", "N", "T", "M", "X", "S")

    def __init__(s, P, T=None, M=0, X=0, S=None, N=None):
        s.P = np.asarray(P, float).reshape(-1, 4, 3); k = len(s.P); s.N = None if N is None else np.asarray(N, float).reshape(-1, 4, 3)
        s.T = np.zeros((k, 4, 2)) if T is None else np.asarray(T, float).reshape(-1, 4, 2); s.M = np.broadcast_to(np.asarray(M, np.int32), (k,)).copy()
        s.X = np.broadcast_to(np.asarray(X, np.int32).reshape(-1, 1) if np.ndim(X) == 1 else np.asarray(X, np.int32), (k, 4)).copy(); s.S = np.full(k, 40.) if S is None else np.broadcast_to(np.asarray(S, float), (k,)).copy()

    def copy(s): m = Mesh(s.P.copy(), s.T.copy(), s.M, s.X, s.S); m.N = None if s.N is None else s.N.copy(); return m
    def move(s, x=0, y=0, z=0): m = s.copy(); m.P += np.array([x, y, z], float); return m

    def tf(s, R):
        m = s.copy(); R = np.asarray(R, float); m.P = m.P @ R.T
        if m.N is not None: n = m.N @ np.linalg.inv(R); m.N = n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
        if np.linalg.det(R) < 0: m._flip()
        return m

    def _flip(s):
        s.P = s.P[:, [1, 0, 3, 2]].copy(); s.T = s.T[:, [1, 0, 3, 2]].copy(); s.X = s.X[:, [1, 0, 3, 2]].copy()
        if s.N is not None: s.N = s.N[:, [1, 0, 3, 2]].copy()
        tri = np.all(s.P[:, 0] == s.P[:, 1], axis=1)                       # keep the repeated corner last
        if tri.any():
            for a in (s.P, s.T, s.X) + ((s.N,) if s.N is not None else ()): a[tri] = a[tri][:, [1, 2, 3, 3]]

    def flipped(s): m = s.copy(); m._flip(); m.N = None if m.N is None else -m.N; return m
    def rx(s, d): c, n = np.cos(np.radians(d)), np.sin(np.radians(d)); return s.tf([[1, 0, 0], [0, c, -n], [0, n, c]])
    def ry(s, d): c, n = np.cos(np.radians(d)), np.sin(np.radians(d)); return s.tf([[c, 0, n], [0, 1, 0], [-n, 0, c]])
    def rz(s, d): c, n = np.cos(np.radians(d)), np.sin(np.radians(d)); return s.tf([[c, -n, 0], [n, c, 0], [0, 0, 1]])
    def scale(s, x=1, y=None, z=None): return s.tf(np.diag([x, x if y is None else y, x if z is None else z]))
    def mirror(s, ax=0): d = np.ones(3); d[ax] = -1; return s.tf(np.diag(d))
    def mat(s, m): c = s.copy(); c.M[:] = m; return c
    def ex(s, v): c = s.copy(); c.X[:] = v if np.isscalar(v) else np.asarray(v); return c
    def warp(s, f): c = s.copy(); c.P = np.asarray(f(c.P.reshape(-1, 3))).reshape(-1, 4, 3); c.N = None; return c
    def __add__(s, o): return join([s, o])
    def __len__(s): return len(s.P)


def join(ms):
    ms = [m for m in ms if m is not None and len(m)]; 
    if not ms: return Mesh(np.zeros((0, 4, 3)))
    if any(m.N is not None for m in ms) and not all(m.N is not None for m in ms): ms = [m if m.N is not None else shade(m) for m in ms]
    r = Mesh(np.concatenate([m.P for m in ms]), np.concatenate([m.T for m in ms]), np.concatenate([m.M for m in ms])); r.X = np.concatenate([m.X for m in ms]); r.S = np.concatenate([m.S for m in ms])
    r.N = np.concatenate([m.N for m in ms]) if ms[0].N is not None else None; return r


def face_normals(P):
    n = np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]); t = np.all(P[:, 2] == P[:, 3], axis=1)
    if t.any(): n[t] = np.cross(P[t, 1] - P[t, 0], P[t, 2] - P[t, 0])
    a = np.linalg.norm(n, axis=1); return n / np.maximum(a, 1e-12)[:, None], a * .5


def shade(m, crease=None):
    """Area-weighted vertex normals; faces that meet at more than the crease angle keep a hard edge."""
    if len(m) == 0: return m
    r = m.copy(); fn, ar = face_normals(r.P); key = np.round(r.P.reshape(-1, 3) * 2e4).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
    f = np.repeat(np.arange(len(r)), 4); o = np.argsort(inv, kind="stable"); s = np.r_[0, np.flatnonzero(np.diff(inv[o])) + 1, len(o)]; N = np.zeros((len(o), 3)); cr = r.S if crease is None else np.full(len(r), float(crease))
    _weld(o, s, f, fn, ar, np.cos(np.radians(cr)), N); r.N = N.reshape(-1, 4, 3); return r


@njit(cache=True)
def _weld(o, s, f, fn, ar, cc, N):
    for g in range(len(s) - 1):
        for i in range(s[g], s[g + 1]):
            a = f[o[i]]; x = y = z = 0.; seen = -1
            for j in range(s[g], s[g + 1]):
                b = f[o[j]]
                if b == seen: continue                                     # a triangle counts once although one corner is repeated
                seen = b; d = fn[a, 0] * fn[b, 0] + fn[a, 1] * fn[b, 1] + fn[a, 2] * fn[b, 2]
                if d >= min(cc[a], cc[b]) - 1e-9: x += fn[b, 0] * ar[b]; y += fn[b, 1] * ar[b]; z += fn[b, 2] * ar[b]
            l = (x * x + y * y + z * z) ** .5
            if l < 1e-12: N[o[i], 0], N[o[i], 1], N[o[i], 2] = fn[a, 0], fn[a, 1], fn[a, 2]
            else: N[o[i], 0], N[o[i], 1], N[o[i], 2] = x / l, y / l, z / l


# ---------------------------------------------------------------- primitives
def box(w, h, d, b=0., mat=0, at=(0, 0, 0), S=50., foot=False, grain=None):
    """Bevelled box, base centre at `at`. foot=True leaves out the bottom face."""
    x, y, z = w / 2, h, d / 2; b = min(b, x * .49, z * .49, y * .49); q = []; uv = []; dim = np.array([w, h, d]); g = int(np.argmax(dim)) if grain is None else grain

    def put(pts):
        q.append(pts); p = np.array(pts); n = np.abs(np.cross(p[2] - p[0], p[3] - p[1])); a = int(np.argmax(n)); ax = [i for i in range(3) if i != a]
        if ax[1] == g: ax = ax[::-1]
        uv.append(p[:, ax])
    X, Z = [-x, x], [-z, z]
    put([(-x + b, y, z - b), (x - b, y, z - b), (x - b, y, -z + b), (-x + b, y, -z + b)])
    if not foot: put([(-x + b, 0, -z + b), (x - b, 0, -z + b), (x - b, 0, z - b), (-x + b, 0, z - b)])
    lo = 0 if foot else b
    put([(-x + b, lo, z), (x - b, lo, z), (x - b, y - b, z), (-x + b, y - b, z)]); put([(x - b, lo, -z), (-x + b, lo, -z), (-x + b, y - b, -z), (x - b, y - b, -z)])
    put([(x, lo, z - b), (x, lo, -z + b), (x, y - b, -z + b), (x, y - b, z - b)]); put([(-x, lo, -z + b), (-x, lo, z - b), (-x, y - b, z - b), (-x, y - b, -z + b)])
    if b > 0:
        put([(-x + b, y - b, z), (x - b, y - b, z), (x - b, y, z - b), (-x + b, y, z - b)]); put([(x - b, y - b, -z), (-x + b, y - b, -z), (-x + b, y, -z + b), (x - b, y, -z + b)])
        put([(x, y - b, z - b), (x, y - b, -z + b), (x - b, y, -z + b), (x - b, y, z - b)]); put([(-x, y - b, -z + b), (-x, y - b, z - b), (-x + b, y, z - b), (-x + b, y, -z + b)])
        put([(x - b, lo, z), (x, lo, z - b), (x, y - b, z - b), (x - b, y - b, z)]); put([(-x, lo, z - b), (-x + b, lo, z), (-x + b, y - b, z), (-x, y - b, z - b)])
        put([(x, lo, -z + b), (x - b, lo, -z), (x - b, y - b, -z), (x, y - b, -z + b)]); put([(-x + b, lo, -z), (-x, lo, -z + b), (-x, y - b, -z + b), (-x + b, y - b, -z)])
        for a, c, e in (((x - b, y - b, z), (x, y - b, z - b), (x - b, y, z - b)), ((-x, y - b, z - b), (-x + b, y - b, z), (-x + b, y, z - b)), ((x, y - b, -z + b), (x - b, y - b, -z), (x - b, y, -z + b)), ((-x + b, y - b, -z), (-x, y - b, -z + b), (-x + b, y, -z + b))): put([a, c, e, e])
        if not foot:
            put([(-x + b, 0, z - b), (x - b, 0, z - b), (x - b, b, z), (-x + b, b, z)]); put([(x - b, 0, -z + b), (-x + b, 0, -z + b), (-x + b, b, -z), (x - b, b, -z)])
            put([(x - b, 0, z - b), (x - b, 0, -z + b), (x, b, -z + b), (x, b, z - b)]); put([(-x + b, 0, -z + b), (-x + b, 0, z - b), (-x, b, z - b), (-x, b, -z + b)])
            for a, c, e in (((x, b, z - b), (x - b, b, z), (x - b, 0, z - b)), ((-x + b, b, z), (-x, b, z - b), (-x + b, 0, z - b)), ((x - b, b, -z), (x, b, -z + b), (x - b, 0, -z + b)), ((-x, b, -z + b), (-x + b, b, -z), (-x + b, 0, -z + b))): put([a, c, e, e])
    return Mesh(q, uv, mat, 0, S).move(*at)


def ring(n, r=1., ph=0.): a = np.arange(n) / n * 2 * np.pi + ph; return np.c_[np.cos(a) * r, np.sin(a) * r]


def lathe(prof, n=12, mat=0, at=(0, 0, 0), S=35., cap=True, ph=0., uv=1., arc=None, flute=None):
    """Turn (radius, height) pairs round the Y axis. flute=(count, depth, y0, y1) cuts grooves between two heights."""
    pr = np.asarray(prof, float); full = arc is None; k = n if full else n + 1; a = np.arange(k + (1 if full else 0)) / n * (2 * np.pi if full else np.radians(arc)) + ph; c, s = np.cos(a), -np.sin(a); q, t = [], []; run = np.r_[0, np.cumsum(np.hypot(*np.diff(pr, axis=0).T))]
    R = np.repeat(pr[:, :1], len(a), 1)
    if flute: R = R - flute[1] * ((pr[:, 1:] >= flute[2]) & (pr[:, 1:] <= flute[3])) * (.5 - .5 * np.cos(a * flute[0]))[None]
    V = np.stack([R * c, np.repeat(pr[:, 1:], len(a), 1), R * s], 2); rm = pr[:, 0].max()
    for i in range(len(pr) - 1):
        if pr[i, 0] < 1e-6 and pr[i + 1, 0] < 1e-6: continue
        for j in range(len(a) - 1):
            p = [V[i, j], V[i, j + 1], V[i + 1, j + 1], V[i + 1, j]]; u0, u1 = a[j] * rm * uv, a[j + 1] * rm * uv; w = [(run[i], u0), (run[i], u1), (run[i + 1], u1), (run[i + 1], u0)]
            if pr[i, 0] < 1e-6: p = [p[0], p[2], p[3], p[3]]; w = [w[0], w[2], w[3], w[3]]
            elif pr[i + 1, 0] < 1e-6: p = [p[0], p[1], p[2], p[2]]; w = [w[0], w[1], w[2], w[2]]
            q.append(p); t.append(w)
    m = Mesh(q, t, mat, 0, S)
    if cap and full:
        for i, up in ((0, 0), (len(pr) - 1, 1)):
            if pr[i, 0] > 1e-6 and not (i == 0 and pr[i, 1] <= 0): m = join([m, disc(n, pr[i, 0], mat, y=pr[i, 1], up=up, ph=ph)])
    return m.move(*at)


def disc(n, r, mat=0, y=0., up=True, ph=0.):
    c = ring(n, r, ph) * [1, -1]; q = []; i, j = 0, n - 1; order = list(range(n)); a = 0; b = n - 1       # strip of quads across the disc
    while b - a >= 2:
        if b - a == 2: q.append((a, a + 1, b, b)); break
        q.append((a, a + 1, b - 1, b)); a += 1; b -= 1
        if b - a == 1: break
    P = np.array([[(c[i, 0], y, c[i, 1]) for i in f] for f in q]); m = Mesh(P, P[:, :, [0, 2]], mat, 0, 30.)
    return m if up else m.flipped()


def tube(path, r, n=8, mat=0, closed=False, cap=True, S=60., ph=0., flat=None):
    """Round bar along a polyline (parallel transport). r may vary per point; flat=(a, b) makes an elliptical or flat bar."""
    p = np.asarray(path, float); k = len(p); r = np.broadcast_to(np.asarray(r, float), (k,)); d = np.diff(np.r_[p, p[:1]] if closed else p, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    tan = np.array([d[(i - 1) % len(d)] + d[i % len(d)] if closed or 0 < i < k - 1 else (d[0] if i == 0 else d[-1]) for i in range(k)]); tan /= np.linalg.norm(tan, axis=1, keepdims=True)
    u = np.cross(tan[0], UP if abs(tan[0][1]) < .9 else np.array([0, 0, 1.])); u /= np.linalg.norm(u); U = [u]
    for i in range(1, k): u = U[-1] - tan[i] * (U[-1] @ tan[i]); U.append(u / np.linalg.norm(u))
    U = np.array(U); V = np.cross(tan, U); a = np.arange(n) / n * 2 * np.pi + ph; fa, fb = flat or (1, 1); st = np.ones(k)
    for i in range(k):
        if closed or 0 < i < k - 1: st[i] = 1 / max(.5, np.sqrt((1 + d[(i - 1) % len(d)] @ d[i % len(d)]) / 2))
    R = p[:, None] + (U[:, None] * np.cos(a)[None, :, None] * fa + V[:, None] * np.sin(a)[None, :, None] * fb) * (r * st)[:, None, None]; run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[p, p[:1]], axis=0), axis=1))]; q, t = [], []
    for i in range(k if closed else k - 1):
        j2 = (i + 1) % k
        for j in range(n): m = (j + 1) % n; q.append([R[i, j], R[i, m], R[j2, m], R[j2, j]]); v = 2 * np.pi * r[i] / n; t.append([(run[i], j * v), (run[i], (j + 1) * v), (run[i + 1], (j + 1) * v), (run[i + 1], j * v)])
    ms = [Mesh(q, t, mat, 0, S)]
    if cap and not closed:
        for e, rev in ((0, True), (k - 1, False)):
            f = []; a0, b0 = 0, n - 1
            while b0 - a0 >= 2:
                f.append((a0, a0 + 1, b0, b0) if b0 - a0 == 2 else (a0, a0 + 1, b0 - 1, b0)); a0 += 1; b0 -= 1
            P = R[e][np.array(f)]; m = Mesh(P, np.zeros((len(f), 4, 2)), mat, 0, 30.); ms.append(m.flipped() if rev else m)
    return join(ms)


def rod(a, b, r, n=8, mat=0, cap=True): return tube([a, b], r, n, mat, cap=cap)


def prism(poly, d, mat=0, b=0., S=50., uvrot=False):
    """Extrude a 2-D outline (x, y; counter-clockwise seen from +Z) along Z, centred; optional bevel on both rims. Concave outlines are fine."""
    import mapbox_earcut as ec
    c = np.asarray(poly, float); ar = (c[:, 0] * np.roll(c[:, 1], -1) - np.roll(c[:, 0], -1) * c[:, 1]).sum()
    if ar < 0: c = c[::-1]
    e = np.roll(c, -1, 0) - c; nrm = np.c_[e[:, 1], -e[:, 0]] / np.maximum(np.linalg.norm(e, axis=1), 1e-9)[:, None]; mv = nrm + np.roll(nrm, 1, 0); mv /= np.maximum((mv * nrm).sum(1), .25)[:, None]; ci = c - mv * b if b else c
    tri = ec.triangulate_float64(ci, np.array([len(ci)], np.uint32)).reshape(-1, 3); h = d / 2; q, t = [], []; k = len(c); run = np.r_[0, np.cumsum(np.linalg.norm(e, axis=1))]
    for a, bb, cc in merge_tris(ci, tri):
        f = [a, *bb, cc]; q.append([(*ci[i], h) for i in f]); t.append([ci[i] for i in f]); g = [f[1], f[0], f[3], f[2]] if f[2] != f[3] else [f[1], f[0], f[2], f[2]]; q.append([(*ci[i], -h) for i in g]); t.append([ci[i] for i in g])
    for i in range(k):
        j = (i + 1) % k; q.append([(*c[i], -h + b), (*c[j], -h + b), (*c[j], h - b), (*c[i], h - b)][::1]); t.append([(run[i], -h), (run[i + 1], -h), (run[i + 1], h), (run[i], h)])
        if b:
            q.append([(*c[i], h - b), (*c[j], h - b), (*ci[j], h), (*ci[i], h)]); t.append([(run[i], h), (run[i + 1], h), (run[i + 1], h + b), (run[i], h + b)])
            q.append([(*c[j], -h + b), (*c[i], -h + b), (*ci[i], -h), (*ci[j], -h)]); t.append([(run[i + 1], -h), (run[i], -h), (run[i], -h - b), (run[i + 1], -h - b)])
    return Mesh(q, [[(y, x) for x, y in f] for f in t] if uvrot else t, mat, 0, S)


def merge_tris(p, tri):
    """Pair triangles into convex quads: yields (a, (b, c), d) with d == c for a lone triangle."""
    tri = [list(map(int, x)) for x in tri]; fix = []
    for a, b, c in tri:
        if (p[b][0] - p[a][0]) * (p[c][1] - p[a][1]) - (p[c][0] - p[a][0]) * (p[b][1] - p[a][1]) < 0: b, c = c, b
        fix.append((a, b, c))
    used = [False] * len(fix); edge = {}
    for i, f in enumerate(fix):
        for k in range(3): edge[(f[k], f[(k + 1) % 3])] = i
    for i, f in enumerate(fix):
        if used[i]: continue
        used[i] = True; done = False
        for k in range(3):
            a, b, c = f[k], f[(k + 1) % 3], f[(k + 2) % 3]; j = edge.get((b, a))
            if j is None or used[j]: continue
            d = [v for v in fix[j] if v not in (a, b)][0]; Q = [p[a], p[d], p[b], p[c]]; ok = all((Q[(m + 1) % 4][0] - Q[m][0]) * (Q[(m + 2) % 4][1] - Q[(m + 1) % 4][1]) - (Q[(m + 1) % 4][1] - Q[m][1]) * (Q[(m + 2) % 4][0] - Q[(m + 1) % 4][0]) > 1e-10 for m in range(4))
            if ok: used[j] = True; done = True; yield a, (d, b), c; break
        if not done: yield f[0], (f[1], f[2]), f[2]


def quad(a, b, c, d, mat=0, uv=((0, 0), (1, 0), (1, 1), (0, 1)), ex=0): return Mesh([[a, b, c, d]], [uv], mat, ex, 30.)


def panel(w, h, mat, at=(0, 0, 0), rect=(0, 0, 1, 1), back=False):
    """Upright atlas-mapped rectangle facing -Z (front). `at` is the centre of its lower edge. rect = u0, v0, u1, v1 in the atlas, v up."""
    x = w / 2; u0, v0, u1, v1 = rect; m = quad((x, 0, 0), (-x, 0, 0), (-x, h, 0), (x, h, 0), mat, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))); return (m.ry(180) if back else m).move(*at)


def grid(f, nu, nv, mat=0, S=60., uv=(1, 1), ex=None, two=False):
    """Surface from f(u, v) -> xyz over the unit square, counter-clockwise when u runs right and v runs up seen from the front."""
    u, v = np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1); V = np.array([[f(a, b) for a in u] for b in v], float); q, t, x = [], [], []
    for j in range(nv):
        for i in range(nu): c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; q.append([V[b, a] for a, b in c]); t.append([(u[a] * uv[0], v[b] * uv[1]) for a, b in c]); x.append([0 if ex is None else ex(u[a], v[b]) for a, b in c])
    m = Mesh(q, t, mat, 0, S); m.X = np.array(x, np.int32); return join([m, m.flipped()]) if two else m


def fillet(pts, r, n=5, closed=False):
    """Round the corners of a polyline."""
    p = [np.asarray(a, float) for a in pts]; k = len(p); o = []
    for i in range(k):
        if not closed and i in (0, k - 1): o.append(p[i]); continue
        a, b, c = p[i - 1], p[i], p[(i + 1) % k]; u, v = a - b, c - b; lu, lv = np.linalg.norm(u), np.linalg.norm(v); u, v = u / lu, v / lv; ang = np.arccos(np.clip(u @ v, -1, 1))
        if ang > np.pi - .02: o.append(b); continue
        rr = r[i] if np.ndim(r) else r; t = min(rr / np.tan(ang / 2), lu * .49, lv * .49); s, e = b + u * t, b + v * t; w = np.linspace(0, 1, n + 1)[:, None]; o += list((1 - w) ** 2 * s + 2 * w * (1 - w) * (b * .62 + (s + e) * .19) + w ** 2 * e)
    return np.array(o)


def around(m, n, r=0., a0=0.): return join([m.move(0, 0, r).ry(a0 + 360 * i / n) for i in range(n)])


def bezier(p0, p1, p2, p3, n): t = np.linspace(0, 1, n + 1)[:, None]; p0, p1, p2, p3 = (np.asarray(p, float) for p in (p0, p1, p2, p3)); return (1 - t) ** 3 * p0 + 3 * t * (1 - t) ** 2 * p1 + 3 * t * t * (1 - t) * p2 + t ** 3 * p3


def spline(pts, n=8, closed=False):
    """Catmull-Rom (centripetal enough for our gentle curves) through the points."""
    p = np.asarray(pts, float); k = len(p); o = []
    for i in range(k if closed else k - 1):
        a, b, c, d = (p[(i - 1) % k], p[i], p[(i + 1) % k], p[(i + 2) % k]) if closed else (p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, k - 1)]); t = np.linspace(0, 1, n, endpoint=False)[:, None]
        o.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed: o.append(p[-1:])
    return np.concatenate(o)


# ---------------------------------------------------------------- ambient occlusion
@njit(parallel=True, fastmath=True, cache=True)
def _ao(P, N, A, E1, E2, C, R2, D, ground, far, out):
    n = len(P); k = len(D)
    for i in prange(n):
        nx, ny, nz = N[i]; ox, oy, oz = P[i, 0] + nx * .004, P[i, 1] + ny * .004, P[i, 2] + nz * .004; s = 0.; w = 0.
        a = (1. if nz >= 0 else -1.); b = -1. / (a + nz); c = nx * ny * b; t1x, t1y, t1z = 1. + a * nx * nx * b, a * c, -a * nx; t2x, t2y, t2z = c, a + ny * ny * b, -ny
        for j in range(k):
            dx = t1x * D[j, 0] + t2x * D[j, 1] + nx * D[j, 2]; dy = t1y * D[j, 0] + t2y * D[j, 1] + ny * D[j, 2]; dz = t1z * D[j, 0] + t2z * D[j, 1] + nz * D[j, 2]; best = far
            if ground and dy < -1e-4: g = -oy / dy; best = min(best, g if g > 0 else 0.)
            for m in range(len(A)):
                cx, cy, cz = C[m, 0] - ox, C[m, 1] - oy, C[m, 2] - oz; b1 = cx * dx + cy * dy + cz * dz
                if cx * cx + cy * cy + cz * cz - b1 * b1 > R2[m] or b1 < -1.7 * R2[m] ** .5 or b1 * b1 - 2 * abs(b1) * R2[m] ** .5 > best * best: continue
                hx, hy, hz = dy * E2[m, 2] - dz * E2[m, 1], dz * E2[m, 0] - dx * E2[m, 2], dx * E2[m, 1] - dy * E2[m, 0]; det = E1[m, 0] * hx + E1[m, 1] * hy + E1[m, 2] * hz
                if abs(det) < 1e-12: continue
                f = 1. / det; sx, sy, sz = ox - A[m, 0], oy - A[m, 1], oz - A[m, 2]; u = f * (sx * hx + sy * hy + sz * hz)
                if u < 0 or u > 1: continue
                qx, qy, qz = sy * E1[m, 2] - sz * E1[m, 1], sz * E1[m, 0] - sx * E1[m, 2], sx * E1[m, 1] - sy * E1[m, 0]; v = f * (dx * qx + dy * qy + dz * qz)
                if v < 0 or u + v > 1: continue
                t = f * (E2[m, 0] * qx + E2[m, 1] * qy + E2[m, 2] * qz)
                if 1e-4 < t < best: best = t
            s += min(best / far, 1.) ** .7; w += 1.
        out[i] = s / w


def bake_ao(m, rays=64, far=.8, ground=True, blockers=None, lift=0., clear=None):
    """Occlusion 0..1 per corner, from the mesh itself, the ground plane and optional extra blockers."""
    m = m if m.N is not None else shade(m); src = [m if clear is None else Mesh(m.P[~clear])] + (blockers or []); T = np.concatenate([np.concatenate([b.P[:, [0, 1, 2]], b.P[:, [0, 2, 3]]]) for b in src]); area = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); T = T[area > 1e-9]
    C = T.mean(1); R2 = ((T - C[:, None]) ** 2).sum(2).max(1); i = np.arange(rays) + .5; r = np.sqrt(i / rays); th = np.pi * (1 + 5 ** .5) * i; D = np.c_[r * np.cos(th), r * np.sin(th), np.sqrt(1 - i / rays)]
    # look a little inside each face, so that a corner tucked into a joint does not blacken a whole large face; then share the value between smooth neighbours
    c = m.P.mean(1, keepdims=True) - m.P; l = np.linalg.norm(c, axis=2, keepdims=True); S = m.P + c * np.minimum(.3, .09 / np.maximum(l, 1e-6)); Q = np.c_[S.reshape(-1, 3), m.N.reshape(-1, 3)]; u, inv = np.unique(np.round(Q, 4), axis=0, return_inverse=True); out = np.zeros(len(u)); P = u[:, :3].copy(); P[:, 1] += lift; P[:, 1] = np.maximum(P[:, 1], .002) if ground else P[:, 1]
    T = T + np.array([0, lift, 0]); C = C + np.array([0, lift, 0]); _ao(P, u[:, 3:].copy(), T[:, 0].copy(), (T[:, 1] - T[:, 0]).copy(), (T[:, 2] - T[:, 0]).copy(), C.copy(), R2, D, ground, far, out); v = out[inv.ravel()]
    _, g = np.unique(np.round(np.c_[m.P.reshape(-1, 3), m.N.reshape(-1, 3) * .05], 3), axis=0, return_inverse=True); g = g.ravel(); return (np.bincount(g, v) / np.bincount(g))[g].reshape(-1, 4)


# ---------------------------------------------------------------- packing
def pack(m, ao):
    """16 bytes per corner, see src/world/props/library.ts."""
    p = np.round(m.P.reshape(-1, 3) * 1000).astype(np.int64); assert np.abs(p).max() < 32768, p.max(0)
    from materials import ATLAS_IDS
    at = np.isin(np.repeat(m.M, 4), list(ATLAS_IDS)); t = m.T.reshape(-1, 2); uv = np.where(at[:, None], np.round(np.clip(t, 0, 1) * 65535), np.round(t * 1024)).astype(np.int64) & 65535
    n = m.N.reshape(-1, 3); n = n / np.maximum(np.abs(n).sum(1, keepdims=True), 1e-9); o = n[:, :2].copy(); neg = n[:, 2] < 0; sg = np.where(n[:, :2] >= 0, 1., -1.); o[neg] = ((1 - np.abs(n[:, [1, 0]])) * sg)[neg]; o = np.round((o * .5 + .5) * 4095).astype(np.int64)
    a = np.round(np.clip(ao.reshape(-1), 0, 1) * 255).astype(np.int64); w = np.zeros((len(p), 4), np.uint32)
    w[:, 0] = (p[:, 0] & 65535) | ((p[:, 1] & 65535) << 16); w[:, 1] = (p[:, 2] & 65535) | (np.repeat(m.M, 4).astype(np.int64) << 16) | (a << 24); w[:, 2] = uv[:, 0] | (uv[:, 1] << 16); w[:, 3] = o[:, 0] | (o[:, 1] << 12) | ((m.X.reshape(-1).astype(np.int64) & 255) << 24); return w
