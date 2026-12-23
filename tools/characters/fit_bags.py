"""Put the bags on every body and the props into the hands.

  python -I -X utf8 fit_bags.py [id …]      (after build_people.py, build_bags.py and `encode.mjs --bags`)

A bag body is carried rigidly by the upper back (backpack) or the hip (messenger).  Its straps are pulled over the wearer: rays find the
clothed surface along a guide path, the path is tightened like elastic but never sinks in, and every strap point inherits the skin
weights of the cloth beneath it.  Writes people/<id>/bags.bin; props go to bags/kit/props.bin, one version per skeleton.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from common import *
from build_bags import A, BOX, tube

ARM = [i for i, b in enumerate(BONES) if any(k in b for k in ('Forearm', 'Hand', 'Thumb', 'Index', 'Mid'))]
unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


class Body:
    def __init__(self, m):
        self.P = m['pos'].astype(float); n = len(self.P); self.W = np.zeros((n, len(BONES))); np.put_along_axis(self.W, m['joints'].astype(int), m['weights'] / 255., 1); self.N = m['nrm'].astype(float)
        t = m['opaque'].astype(int); arm = self.W[:, ARM].sum(1) + self.W[:, BI['L UpperArm']] + self.W[:, BI['R UpperArm']]; head = self.W[:, BI['Head']] + self.W[:, BI['Jaw']] + self.W[:, BI['Lid']]
        kind, piece, turns = m['kind'][t[:, 0]], m['slot'][t[:, 0]] == 4, head[t].max(1); bare = piece & (kind == 4) & (turns < 0.05)   # in a wide neckline the skin of the shoulders belongs to the piece of the head: without it a strap falls through the hole
        ok = (arm[t].max(1) < 0.85) & (turns < 0.5) & (bare | ~np.isin(kind, (2, 3, 4, 8))) & ~(piece & (kind == 0));   # cloth and skin of the body only: hair and collar-length locks must not lift the straps, and a headscarf lies over them
        self.t = t[ok]; a = self.P[self.t[:, 0]]; self.A, self.E1, self.E2 = a, self.P[self.t[:, 1]] - a, self.P[self.t[:, 2]] - a; self.used = np.unique(self.t)
    def ray(self, o, d):
        """First hit from outside; returns distance, normal."""
        p = np.cross(d, self.E2); det = (self.E1 * p).sum(1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); s = o - self.A; u = (s * p).sum(1) * inv; q = np.cross(s, self.E1); v = (q * d).sum(1) * inv; h = (self.E2 * q).sum(1) * inv
        k = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (h > 0); return (np.inf, None) if not k.any() else (lambda i: (h[i], self.normal(i, u[i], v[i])))(np.where(k, h, np.inf).argmin())
    def normal(self, i, u, v): a, b, c = self.N[self.t[i]]; return unit(a * (1 - u - v) + b * u + c * v)
    def weights(self, X):
        """Skin weights of the cloth under each point; what the upper arm carries goes to the collarbone, straps do not follow the elbow."""
        U = self.used; out = np.zeros((len(X), len(BONES)))
        for i, x in enumerate(X): d = np.linalg.norm(self.P[U] - x, axis=1); j = np.argsort(d)[:8]; w = 1 / (d[j] + 0.004) ** 2; out[i] = (self.W[U[j]] * w[:, None]).sum(0) / w.sum()
        for s in 'LR': c = BI[f'{s} Clavicle']; k = BI[f'{s} UpperArm']; out[:, c] += out[:, k]; out[:, k] = 0
        out[:, ARM] = 0; return out / out.sum(1)[:, None]


def catmull(P, n):
    P = np.asarray(P, float); m = len(P); t = np.linspace(0, m - 1 - 1e-9, n); i = t.astype(int); f = (t - i)[:, None]; g = lambda k: P[np.clip(k, 0, m - 1)]; a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
    return 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - 3 * c + d - a) * f ** 3)


def lay(body, H, D, gap, fixed=None, rounds=40):
    """Guide points H with outward directions D → a taut path lying on the body, with surface normals."""
    D = unit(D); n = len(H); t = np.zeros(n); N = D.copy()
    for i in range(n):
        h, nn = body.ray(H[i] + D[i] * 0.7, -D[i])
        if np.isfinite(h) and h < 0.8: t[i] = 0.7 - h; N[i] = nn   # deeper than the middle of the body: there was a gap, and that is the other side of it
        else: t[i] = np.nan
    t[np.isnan(t) & (D[:, 1] > 0.5)] = 0   # nothing on the shoulder (a headscarf hides that there is none): the guide's own height
    ok = ~np.isnan(t); t = np.interp(np.arange(n), np.nonzero(ok)[0], t[ok]); lo = t + gap
    for _ in range(5): lo[1:-1] = np.maximum(lo[1:-1], 0.25 * lo[:-2] + 0.5 * lo[1:-1] + 0.25 * lo[2:])   # cloth gives, webbing does not follow every fold
    x = lo.copy(); pos = lambda: H + D * x[:, None]
    fx = {} if fixed is None else fixed
    for _ in range(rounds):   # elastic: every point is pulled to the middle of its neighbours, along its own direction only
        p = pos()
        for i, v in fx.items(): p[i] = v
        mid = 0.5 * (p[:-2] + p[2:]); x[1:-1] = np.maximum(lo[1:-1], x[1:-1] + ((mid - p[1:-1]) * D[1:-1]).sum(1) * 0.8)
    p = pos()
    for i, v in fx.items(): p[i] = v
    for _ in range(8): N[1:-1] = unit(N[:-2] + 2 * N[1:-1] + N[2:])
    for _ in range(4):   # even spacing, no kinks, and out of the body again
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); u = np.linspace(0, s[-1], n); p = np.stack([np.interp(u, s, p[:, k]) for k in range(3)], 1); N = unit(np.stack([np.interp(u, s, N[:, k]) for k in range(3)], 1))
        for _ in range(5): p[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
        push = np.zeros(n)
        for i in range(1, n - 1): h, _n = body.ray(p[i] + N[i] * 0.12, -N[i]); push[i] = max(0.0, 0.12 - h + gap) if np.isfinite(h) and h > 0.02 else 0
        for _ in range(2): push[1:-1] = np.maximum(push[1:-1], (push[:-2] + 2 * push[1:-1] + push[2:]) / 4)
        p = p + N * push[:, None]
    return p, N


def ribbon(p, N, W, width, thick, uvbox, L0, L1, sect):
    """Swept strap. sect: 5 = padded with a crown, 4 = flat box, 2 = one-sided strip."""
    n = len(p); T = unit(np.gradient(p, axis=0)); N = unit(N - T * (N * T).sum(1)[:, None]); S = np.cross(T, N); w = np.broadcast_to(width, n)[:, None] / 2; h = np.broadcast_to(thick, n)[:, None]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); s = L0 + (L1 - L0) * s / s[-1]; x0, y0, x1, y1 = uvbox
    rows = {5: [(-1, .55, 0, -.8), (0, 1, .5, .0), (1, .55, 1, .8), (1, 0, .97, 1.0), (-1, 0, .03, -1.0)], 4: [(-1, 1, 0, -.5), (1, 1, 1, .5), (1, 0, .97, 1.0), (-1, 0, .03, -1.0)], 2: [(-1, 1, 0, -.3), (1, 1, 1, .3)]}[sect]
    P, Nn, U = [], [], []
    for a, b, v, lean in rows: P.append(p + S * w * a + N * h * b); Nn.append(unit(N * (1 - abs(lean) * 0.75) + S * lean) if sect != 2 else unit(N + S * lean)); U.append(np.stack([x0 + (x1 - x0) * s, np.full(n, y0 + (y1 - y0) * v)], 1))
    k = len(rows); i = np.arange(n - 1); tri = []
    for c in (range(k - 1) if sect == 2 else [0, 1, 2, 4] if sect == 5 else [0, 1, 3]): a, b = c * n + i, ((c + 1) % k) * n + i; tri += [np.stack([a, b, a + 1], 1), np.stack([b, b + 1, a + 1], 1)]
    P, Nn, U, tri = np.concatenate(P), np.concatenate(Nn), np.concatenate(U), np.concatenate(tri); f = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]]); bad = (f * Nn[tri[:, 0]]).sum(1) < 0; tri[bad] = tri[bad][:, [0, 2, 1]]
    return P, Nn, U, np.tile(W, (k, 1)), tri


class Part:
    """Vertices with full weights plus one index list per level of detail."""
    def __init__(self): self.v = {k: [] for k in ('pos', 'nrm', 'uv', 'W', 'ao', 'kind')}; self.l = [[], [], [], []]; self.n = 0
    def add(self, pos, nrm, uv, W, lods, ao=1.0, kind=0):
        n = len(pos); W = np.broadcast_to(W, (n, len(BONES)))
        for k, a in dict(pos=pos, nrm=nrm, uv=uv, W=W, ao=np.broadcast_to(ao, n), kind=np.broadcast_to(kind, n)).items(): self.v[k].append(np.asarray(a))
        for i, t in enumerate(lods):
            if t is not None: self.l[i].append(np.asarray(t) + self.n)
        self.n += n
    def arrays(self, name):
        v = {k: np.concatenate(a) for k, a in self.v.items()}; o = np.argsort(-v['W'], axis=1)[:, :4]; w = np.take_along_axis(v['W'], o, 1); w /= w.sum(1)[:, None]; wi = np.floor(w * 255 + .5).astype(int); wi[:, 0] += 255 - wi.sum(1)
        out = {'pos': v['pos'].astype('<f4'), 'nrm': v['nrm'].astype('<f4'), 'uv': v['uv'].astype('<f4'), 'joints': o.astype('u1'), 'weights': wi.astype('u1'), 'ao': np.clip(v['ao'] * 255, 0, 255).astype('u1'), 'slot': np.full(self.n, 6, 'u1'), 'kind': v['kind'].astype('u1')}
        for i in range(4): out[f'lod{i}'] = (np.concatenate(self.l[i]) if self.l[i] else np.zeros((0, 3))).astype('<u4')
        return {f'{name}.{k}': a for k, a in out.items()}


def rigid(**w): v = np.zeros(len(BONES)); [v.__setitem__(BI[k.replace('_', ' ')], x) for k, x in w.items()]; return v
def smooth_w(W, it=3):
    for _ in range(it): W[1:-1] = (W[:-2] + 2 * W[1:-1] + W[2:]) / 4
    return W / W.sum(1)[:, None]


def backpack(b, J, g, bag, lods, meta):
    k = J[BI['L UpperArm']][0] / 0.21; zc = J[BI['Spine2']][2]; top = max(2.0 - b.ray(np.array([s * 0.115 * k, 2.0, zc + dz]), np.array([0, -1.0, 0]))[0] for s in (1, -1) for dz in (-0.03, 0, 0.03)); size = 0.87 if g == 'f' else 0.96
    # sit the padded panel against the most prominent part of the back, tilted with it
    h = 0.427 * size; y0 = top - 0.055 - h; ys = np.linspace(y0 + 0.04, y0 + h - 0.03, 12); prof = np.array([max(-0.6 + b.ray(np.array([x * k, y, -0.6]), np.array([0, 0, 1.0]))[0] for x in (0,)) for y in ys]); side = np.array([min(-0.6 + b.ray(np.array([x * k, y, -0.6]), np.array([0, 0, 1.0]))[0] for x in (-0.09, 0.09)) for y in ys]); z = np.minimum(prof, side)
    tilt = np.clip(np.polyfit(ys, z, 1)[0], -0.16, 0.10); ym = y0 + h / 2; off = (z - tilt * (ys - ym)).min() + 0.012; a = np.arctan(tilt); R = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]]); R = R.T if (R @ [0, 1, 0])[2] * tilt < 0 else R
    P = (bag['pos'] * size - [0, h / 2, 0]) @ R.T + [0, ym, off]; N = bag['nrm'] @ R.T; rig = rigid(Spine2=0.75, Spine1=0.25); part = Part(); part.add(P, N, bag['uv'], rig, lods, bag['ao'] / 255., bag['kind'])
    at = lambda x, y, zz: (np.array([x, y - h / 2, zz]) @ R.T) + [0, ym, off]
    g_ = [(.082, -.062, 0, (0, 0, -1)), (.098, -.020, 0, (0, .75, -.66)), (.113, .0, .0, (.10, 1, 0)), (.120, -.03, 0, (.06, .72, .70)), (.128, -.11, 0, (0, .15, 1)), (.136, -.20, 0, (.1, 0, 1)), (.142, -.285, 0, (.4, 0, .92)), (.114, -.345, 0, (.85, 0, .5)), (.100, -.385, 0, (.95, 0, -.25)), (.095, -.42, 0, (.72, 0, -.70))]
    for s in (1, -1):
        H = np.array([[s * x * k, top + y, zc + dz] for x, y, dz, _ in g_]); D = np.array([np.array(d) * [s, 1, 1] for *_, d in g_]); n = 44; H, D = catmull(H, n), catmull(D, n); start, end = at(s * 0.062, h - 0.025, 0.0), at(s * 0.125, 0.035, -0.012)
        p, N_ = lay(b, H, D, 0.003, {0: start}); p = np.concatenate([p, [p[-1] * 0.4 + end * 0.6, end]]); N_ = np.concatenate([N_, [N_[-1], N_[-1]]]); W = b.weights(p); f = np.minimum(np.clip(1 - np.arange(len(p)) / 6, 0, 1), 1) + np.clip(1 - np.arange(len(p))[::-1] / 7, 0, 1); W = smooth_w(W * (1 - f[:, None]) + rig * f[:, None], 6)
        u = np.arange(len(p)) / (len(p) - 1); cut = int(0.66 * len(p)); wid = (0.056 if g == 'f' else 0.062) * (1 - 0.45 * np.clip((u - 0.56) / 0.10, 0, 1)); th = 0.0115 * (1 - 0.5 * np.clip((u - 0.6) / 0.06, 0, 1))
        for l, (st, sec) in enumerate(((1, 5), (3, 4), (6, 2))):
            i = np.unique(np.concatenate([np.arange(0, cut + 1, st), [cut]])); r = ribbon(p[i], N_[i], W[i], wid[i], th[i], meta['strapUV'], 0, 0.62, sec); part.add(*r[:4], [r[4] if q == l else None for q in range(4)], 0.92)
            i = np.unique(np.concatenate([np.arange(max(0, cut - 1), len(p), st), [len(p) - 1]])); r = ribbon(p[i] + N_[i] * 0.001, N_[i], W[i], 0.026, 0.0035, meta['webUV'], 0, 0.35, 4 if sec > 2 else 2); part.add(*r[:4], [r[4] if q == l else None for q in range(4)], 0.85)
    return part


def messenger(b, J, g, bag, lods, meta):
    """Strap from the wearer's left shoulder across the chest to the right hip; the bag rests behind the hip, out of the way of the arm."""
    k = J[BI['L UpperArm']][0] / 0.21; zc = J[BI['Spine2']][2]; tops = [2.0 - b.ray(np.array([x * k, 2.0, zc + dz]), np.array([0, -1.0, 0]))[0] for x, dz in ((0.10, 0), (0.12, 0), (0.12, -0.03), (0.14, 0), (0.16, 0), (0.18, 0))]; top = next((y for y in tops if y > 1.3), J[BI['L UpperArm']][1] + 0.06); size = 0.86 if g == 'f' else 0.98; yb = J[0][1] + 0.075; th = np.radians(38)   # facing back and right
    d = np.array([-np.sin(th), 0, -np.cos(th)]); R = np.stack([np.array([np.cos(th), 0, -np.sin(th)]) * -1, [0, 1, 0], -d], 1)
    if np.linalg.det(R) < 0: R[:, 0] *= -1
    c = np.array([-0.075 * k, yb, zc]); r = max(1.0 - b.ray(c + [0, y, 0] + d * 1.0, -d)[0] for y in (-0.10, -0.05, 0, 0.05, 0.10)); o = c + d * (r + 0.004); P = bag['pos'] * size @ R.T + o; N = bag['nrm'] @ R.T; rig = rigid(Pelvis=0.72, Spine=0.28); part = Part(); part.add(P, N, bag['uv'], rig, lods, bag['ao'] / 255., bag['kind'])
    at = lambda x: np.array([x * size, 0.118 * size, -0.03]) @ R.T + o; e0, e1 = at(-0.166), at(0.166); e0, e1 = (e0, e1) if e0[2] > e1[2] else (e1, e0)   # e0 is the corner nearer the front
    g_ = [(e0[0] * 0.4, e0[1] - top + 0.03, (-.92, 0, .38)), (-.06, -.36, (-.62, 0, .78)), (.0, -.25, (-.12, 0, 1)), (.052, -.14, (.05, .1, 1)), (.088, -.045, (.05, .62, .78)), (.100, 0, (0, 1, 0)), (.090, -.045, (.05, .6, -.8)), (.055, -.14, (0, .1, -1)), (.010, -.25, (-.05, 0, -1)), (-.03, -.36, (-.15, 0, -1))]
    H = np.array([[x * k, top + y, zc] for x, y, _ in g_]); D = np.array([q for *_, q in g_]); n = 56; H, D = catmull(H, n), catmull(D, n); p, N_ = lay(b, H, D, 0.002, rounds=90); p = np.concatenate([[e0], p, [e1]]); N_ = np.concatenate([[N_[0]], N_, [N_[-1]]]); q = np.arange(len(p))
    W = b.weights(p); f = np.clip(1 - q / 8, 0, 1) + np.clip(1 - q[::-1] / 8, 0, 1); W = smooth_w(W * (1 - f[:, None]) + rig * f[:, None], 6)
    for l, (st, sec) in enumerate(((1, 4), (3, 4), (6, 2))): i = np.unique(np.concatenate([np.arange(0, len(p), st), [len(p) - 1]])); r = ribbon(p[i], N_[i], W[i], 0.038, 0.0035, meta['webUV'], 0, 1, sec); part.add(*r[:4], [r[4] if q_ == l else None for q_ in range(4)], 0.92)
    return part


def hold(D, P, J, bone, X, N):
    """World placement in a pose → rest-pose coordinates carried by one bone."""
    b = BI[bone]; return (X - P[b]) @ D[b] + J[b], N @ D[b]


def props(meta, lods):
    a = Anim(); phone = load_pack(os.path.join(WORK, 'bags', 'kit', 'phone.bin'))[1]; umb = load_pack(os.path.join(WORK, 'bags', 'kit', 'umbrella.bin'))[1]; out = {}
    grip = lambda P, s: np.mean([P[BI[f'{s} {f}']] for f in FIST], 0); frame = lambda up, z: (lambda y: np.stack([np.cross(y, unit(z - y * (z @ y))), y, unit(z - y * (z @ y))], 1))(unit(up))
    for g in 'mf':
        ts = np.linspace(0.05, 0.95, 19)
        D, P, J = a.pose(g, 'text', 0.5); c = grip(P, 'R'); eyes = 0.5 * (P[BI['LEye']] + P[BI['REye']]); n = unit(eyes - c); f = unit(P[BI['R Mid1']] - P[BI['R Hand']]); F = frame(f * 0.8 + np.array([0, 0.35, 0.2]), n); x = phone['pos'] @ F.T + c + n * 0.012 + f * 0.022
        for name, (X, Nn) in {'phone_text': (x, phone['nrm'] @ F.T)}.items(): X, Nn = hold(D, P, J, 'R Hand', X, Nn); q = Part(); q.add(X, Nn, phone['uv'], rigid(R_Hand=1), lods['phone'], phone['ao'] / 255., phone['kind']); out.update(q.arrays(f'{name}_{g}'))
        # at the ear: flat against the cheek, lower end at the mouth
        best = min(ts, key=lambda t: (lambda q: np.linalg.norm(grip(q[1], 'R') - q[1][BI['Head']] - q[0][BI['Head']] @ np.array([-0.09, 0.07, 0.0])))(a.pose(g, 'call', t))); D, P, J = a.pose(g, 'call', best); hd = D[BI['Head']]; ear = P[BI['Head']] + hd @ (J[BI['REye']] - J[BI['Head']] + np.array([-0.052, -0.012, -0.080])); ax = unit(hd @ np.array([0.10, 0.80, -0.55])); F = frame(ax, hd @ np.array([1.0, 0, 0.12])); X = phone['pos'] @ F.T + ear - ax * 0.045; X, Nn = hold(D, P, J, 'R Hand', X, phone['nrm'] @ F.T); q = Part(); q.add(X, Nn, phone['uv'], rigid(R_Hand=1), lods['phone'], phone['ao'] / 255., phone['kind']); out.update(q.arrays(f'phone_call_{g}')); print(g, 'call: grip to phone', np.linalg.norm(grip(P, 'R') - (ear - ax * 0.045)).round(3), 'at', round(float(best), 2))
        D, P, J = a.pose(g, 'umbrella', 0.5); c = grip(P, 'L'); up = P[BI['Head']] + UMBRELLA_TOP - c; F = frame(up, np.array([0, 0, 1.0])); x = umb['pos'].copy(); x[:, 1] += (np.linalg.norm(up) - x[:, 1].max() + 0.045) * np.clip((x[:, 1] - 0.10) / 0.55, 0, 1)   # the shaft as long as it has to be
        q = Part(); X, Nn = hold(D, P, J, 'L Hand', x @ F.T + c, umb['nrm'] @ F.T); q.add(X, Nn, umb['uv'], rigid(L_Hand=1), lods['umbrella'], umb['ao'] / 255., umb['kind']); u = [(BOX['metal'][k] + BOX['metal'][k + 2]) / 2 / A for k in (0, 1)]
        for l, r in ((2, 0.009), (3, 0.016)): t, _, i, n = tube([[0, -0.03, 0], [0, 0.3, 0], [0, np.linalg.norm(up) - 0.03, 0]], r, 3); X, Nn = hold(D, P, J, 'L Hand', t @ F.T + c, n @ F.T); q.add(X, Nn, np.tile(u, (len(t), 1)), rigid(L_Hand=1), [i if k == l else None for k in range(4)], 1.0, 5)   # from a distance a real shaft is thinner than a pixel, and the canopy would float
        out.update(q.arrays(f'umbrella_{g}'))
    names = sorted({k.split('.')[0] for k in out}); save_pack(os.path.join(WORK, 'bags', 'kit', 'props.bin'), {'parts': names}, out); print('props', names)


def main():
    lods = {n: [np.array(l, int).reshape(-1, 3) for l in v] for n, v in json.load(open(os.path.join(WORK, 'bags', 'lods.json'))).items()}; bags = {'backpack': load_pack(os.path.join(WORK, 'bags', 'backpack', 'mesh.bin')), 'messenger': load_pack(os.path.join(WORK, 'bags', 'kit', 'messenger.bin'))}; a = Anim()
    props(None, lods)
    for c in json.load(open(os.path.join(HERE, 'cast.json'), encoding='utf8'))['people']:
        f = os.path.join(WORK, 'people', c['id'], 'mesh.bin')
        if (sys.argv[1:] and c['id'] not in sys.argv[1:]) or not os.path.exists(f): continue
        b = Body(load_pack(f)[1]); J = np.array(a.h['joints'][c['g']]); out = {}; note = []
        for n in c.get('bags', []): meta, m = bags[n]; q = globals()[n](b, J, c['g'], m, lods[n], meta).arrays(n); out.update(q); note.append(f"{n} {len(q[n + '.pos'])}v " + '/'.join(str(len(q[f'{n}.lod{i}'])) for i in range(4)))
        if out: save_pack(os.path.join(WORK, 'people', c['id'], 'bags.bin'), {'parts': c['bags']}, out)
        print(c['id'], '; '.join(note), flush=True)


if __name__ == '__main__': main()
