"""Squirrel geometry: levels of detail, skin weights, UV charts. Writes .cache/life/build/squirrel_mesh.npz for the texture and card steps."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo
from clay import mesh, grad, parts, field
from squirrel_clay import *
BUILD = os.path.join(geo.HERE, '../../.cache/life/build'); os.makedirs(BUILD, exist_ok=True)
sig = lambda x: 1 / (1 + np.exp(-x))
mir = lambda p: np.abs(p) * (1, 0, 0) + p * (0, 1, 1)

def warp(p):
    """Space in which the simplifier works: the head counts more than the belly."""
    head = sig((p[:, 2] - 70) / 5); muz = sig((p[:, 2] - 106) / 6); low = sig((22 - p[:, 1]) / 4); return p * (1 + .62 * head + .45 * muz + .12 * low)[:, None]

def seed_weights(P, L, v, bones):
    """Which bone owns a surface point, before smoothing. v: full mesh, left and right."""
    n = len(v); w = np.zeros((n, len(BONES))); q = mir(v); d = parts(P, L, q); left = v[:, 0] >= 0; z, y = q[:, 2], q[:, 1]
    torso = np.where(z < -46, B['pelvis'], np.where(z < -4, B['spine1'], np.where(z < 47, B['spine2'], B['neck'])))
    limb = {}
    for j, b in enumerate(bones):
        if BONES[b] in ('uarmL', 'farmL', 'handL', 'fingersL', 'thighL', 'shinL', 'footL', 'head', 'jaw', 'tail1', 'neck') and P[j, 2] > 0: limb[b] = np.minimum(limb.get(b, 1e9), d[:, j])
    ids = np.array(sorted(limb)); D = np.stack([limb[b] for b in ids], 1); bias = {'thighL': -1.0, 'uarmL': -.5, 'neck': 1.5, 'jaw': .8, 'tail1': 1.0}
    for i, b in enumerate(ids): D[:, i] += bias.get(BONES[b], 0)
    body = d[:, 0]; own = np.where(body < D.min(1) + .6, torso, ids[D.argmin(1)])
    own = np.where((own == B['head']) & (z < 72), B['neck'], own); own = np.where((own == B['neck']) & (z < 44), B['spine2'], own)
    right = {B[a + 'L']: B[a + 'R'] for a in ('uarm', 'farm', 'hand', 'fingers', 'thigh', 'shin', 'foot')}
    for a, b in right.items(): own = np.where(~left & (own == a), b, own)
    w[np.arange(n), own] = 1; return w

def reach(v):
    """Smoothing length (mm): long on the trunk, short on limbs and face."""
    q = mir(v); low = sig((40 - q[:, 1]) / 6); foot = sig((14 - q[:, 1]) / 3); head = sig((q[:, 2] - 84) / 4); return 9.5 * (1 - low) * (1 - head) + 4.2 * low * (1 - foot) + 2.6 * foot + 2.4 * head * (1 - low)

def limit(w, k=4):
    """Keeps the k largest weights; returns indices and weights that sum to 255."""
    i = np.argsort(-w, 1)[:, :k]; x = np.take_along_axis(w, i, 1); x[x < .02] = 0; x /= x.sum(1, keepdims=True); q = np.floor(x * 255 + .5).astype(int); q[:, 0] += 255 - q.sum(1); i = np.where(q > 0, i, 0); return i, q

def tail_axis(s):
    """Rest line of the tail, s in 0…1, a little upwards."""
    return J['tail1'] + np.outer(np.atleast_1d(s), np.array([0, .10, -.995]) * TAIL_LEN)
def tail_weights(s):
    """Skin weights along the tail: linear between the middles of neighbouring links."""
    s = np.clip(np.atleast_1d(s), 0, 1) * TAIL; w = np.zeros((len(s), len(BONES))); x = np.clip(s - .5, 0, TAIL - 1.001); i = x.astype(int); t = x - i; r = np.arange(len(s)); w[r, B['tail1'] + i] = 1 - t; w[r, B['tail1'] + i + 1] += t; k = np.clip(.5 - s, 0, .5); w[r, B['tail1']] -= k; w[r, 0] += k; return w

def path(v, f, start, goal, cost):
    """Cheapest edge path between two vertex sets."""
    import scipy.sparse as sp; from scipy.sparse.csgraph import dijkstra
    e, _ = geo.edges(f); L = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1) * (cost[e[:, 0]] + cost[e[:, 1]]); g = sp.coo_matrix((np.r_[L, L], (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (len(v), len(v))).tocsr(); D, pr, _ = dijkstra(g, indices=start, min_only=True, return_predecessors=True); i = goal[np.argmin(D[goal])]; out = []
    while pr[i] >= 0: out.append((pr[i], i)); i = pr[i]
    return out

def digit(a, d, length, r0, r1, claw, up=(0, 1, 0), bend=.25, sides=4):
    """Finger or toe: tapering tube of two bones and a claw. Returns v, f, t (0 root … 1 claw tip)."""
    d = np.array(d, float); d /= np.linalg.norm(d); up = np.array(up, float); s = np.cross(up, d); s /= np.linalg.norm(s); up = np.cross(d, s); rings = [(0, 0, r0), (.55, .10 * length * bend * 4, (r0 + r1) / 2 * 1.02), (1, 0, r1)]; V, T = [], []
    for t, h, r in rings:
        for k in range(sides): g = (k + .5) / sides * 2 * np.pi; V.append(a + d * length * t + up * (h + r * .95 * np.sin(g)) + s * r * np.cos(g)); T.append(t * .8)
    V.append(a + d * (length + claw) - up * (r1 * .9)); T.append(1); F = []
    for i in range(len(rings) - 1):
        for k in range(sides): p, q = i * sides + k, i * sides + (k + 1) % sides; F += [(p, q, q + sides), (p, q + sides, p + sides)]
    b = (len(rings) - 1) * sides
    for k in range(sides): F.append((b + k, b + (k + 1) % sides, len(V) - 1))
    return np.array(V), np.array(F), np.array(T)

def hand_digits():
    a = J['fingers'] + (0, .4, 3.5); return [digit(a + (dx, 0, dz), (ax, -.10, 1), l, 1.75, 1.15, 4.2) for dx, dz, ax, l in ((-5.2, -1.5, -.32, 11.5), (-1.9, .8, -.10, 14.0), (1.9, .8, .10, 14.2), (5.2, -1.2, .30, 12.0))]
def foot_digits():
    a = J['foot'] + (1.4, -8.6, 41.0); return [digit(a + (dx, 0, dz), (ax, -.05, 1), l, 1.9, 1.3, 4.2) for dx, dz, ax, l in ((-6.0, -6.5, -.30, 9.5), (-3.3, -.4, -.10, 13.0), (0, .6, .0, 14.2), (3.2, -.2, .09, 13.4), (6.0, -5, .26, 10.5))]

if __name__ == '__main__':
    c = body(); P, L = c.pack(); hv, hf = mesh(c, (0, -4, -122), (52, 142, 152), .55); mv, mf, _ = geo.simplify(warp(hv), hf, 9000, 1e9); s = np.ones(len(mv)); keep = _; mv = hv[keep]
    FV, FF, FP = geo.mirror(mv, mf); w = np.clip(geo.diffuse(FV, FF, seed_weights(P, L, FV, c.bones), reach(FV)), 0, None); w /= w.sum(1, keepdims=True); W = w[:len(mv)]
    phi, flow = geo.away_from(FV, FF, int(np.argmax(FV[:, 2]))); flow = geo.diffuse(FV, FF, flow, 5.0); nn = grad(P, L, mir(FV)) * np.where(FV[:, 0] < 0, -1, 1)[:, None] ** np.array([1, 0, 0]); limb = 1 - W[:, [B[b] for b in ('pelvis', 'spine1', 'spine2', 'neck', 'thighL')]].sum(1); limb = np.r_[limb, limb[FP[len(mv):]]]
    flow = flow / (np.linalg.norm(flow, axis=1, keepdims=True) + 1e-9) + np.array([0, -.42, 0]) * np.clip(1 - limb, 0, 1)[:, None]; flow -= nn * (flow * nn).sum(1, keepdims=True); flow /= np.linalg.norm(flow, axis=1, keepdims=True) + 1e-9
    names = ['pelvis', 'spine1', 'spine2', 'neck', 'uarmL', 'farmL', 'thighL', 'shinL', 'handL', 'footL']; att = W[:, [B[b] for b in names]]
    out = {}
    for lod, (target, aw) in enumerate(((560, .035), (250, .03), (84, .02))):
        v, f, k = geo.simplify(warp(mv), mf, target, 1e9, att, [aw] * att.shape[1]); v = mv[k]; V, F, M = geo.mirror(v, f); side = np.where(V[:, 0] < 0, -1, 1)[:, None] ** np.array([1, 0, 0]); n = grad(P, L, mir(V)) * side; ww = np.zeros((len(V), len(BONES))); ww[:len(v)] = W[k]
        swap = np.arange(len(BONES))
        for a in ('ear', 'uarm', 'farm', 'hand', 'fingers', 'thigh', 'shin', 'foot'): swap[B[a + 'L']], swap[B[a + 'R']] = B[a + 'R'], B[a + 'L']
        ww[len(v):] = ww[M[len(v):]][:, swap]; fl = np.zeros_like(V); fl[:len(v)] = flow[k]; fl[len(v):] = fl[M[len(v):]] * (-1, 1, 1); ph = np.zeros(len(V)); ph[:len(v)] = phi[k]; ph[len(v):] = ph[M[len(v):]]; out.update({f'flow{lod}': fl, f'phi{lod}': ph, f'v{lod}': V, f'f{lod}': F, f'n{lod}': n, f'w{lod}': ww, f'm{lod}': M}); print('lod', lod, len(V), 'vertices', len(F), 'triangles')
    np.savez(os.path.join(BUILD, 'squirrel_mesh.npz'), **out)
