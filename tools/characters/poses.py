"""Poses on the ground, made from recorded movements: the upper body keeps its life, arms and legs are put where they belong.

  lawn        leaning back on both hands: lifted out of the ground, hands and soles on it
  prone       lying on the elbows, legs flat
  read        the same with both hands at a book and the lower legs swinging in the air
  cross       cross-legged, hands on the shins          crossread   a book in the lap          crosstype   a laptop in the lap

Model axes: X left, Y up, Z forward, metres, origin on the ground below the pelvis of somebody who stands.  things.json tells the game where book and laptop are.
"""
import numpy as np
from common import *

unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
rot = lambda k, a: np.eye(3) + np.sin(a) * (K := np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])) + (1 - np.cos(a)) * K @ K
axes = lambda x, y: (lambda x, y: np.stack([x, y, np.cross(x, y)], 1))(unit(x), unit(np.asarray(y, float) - unit(x) * (np.asarray(y, float) @ unit(x))))
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
HIP = 0.118         # the joint of the hip above the ground when somebody sits on it
ELBOW = 0.046       # the elbow above the ground when it rests there
# Where things lie: middle of the lower edge of an open book in front of somebody lying there; laptop and book in the lap: middle of the hinge side nearest to the body
BOOK = {'m': (0.0, 0.93), 'f': (0.0, 0.815)}; LAPTOP = (0.198, 0.222); LAPBOOK = (0.196, 0.262, 0.60)


class Doll:
    """One moment of a body: turns relative to the parent (d), pelvis (root) and rest joints (J)."""
    def __init__(self, d, root, J): self.d, self.root, self.J = d.copy(), root.copy(), J; self.solve()
    def solve(self):
        self.D = np.empty_like(self.d); self.P = np.empty((len(BONES), 3))
        for b, p in enumerate(PARENT):
            if p < 0: self.D[b] = self.d[b]; self.P[b] = self.root
            else: self.D[b] = self.D[p] @ self.d[b]; self.P[b] = self.P[p] + self.D[p] @ (self.J[b] - self.J[p])
    def set(self, bone, D): b = BI[bone]; self.d[b] = self.D[PARENT[b]].T @ D if PARENT[b] >= 0 else D; self.solve()
    def add(self, bone, R): b = BI[bone]; self.d[b] = R @ self.d[b]; self.solve()
    def limb(self, s, kind, W, pole, hinge, end=None, twist=0.7):
        """Two bones that reach W, the joint between them towards `pole`; `hinge`: the axis it bends about, in the rest axes of both bones. end: turn of the hand or foot."""
        a, f, h = [BI[f'{s} {n}'] for n in (('UpperArm', 'Forearm', 'Hand') if kind == 'arm' else ('Thigh', 'Calf', 'Foot'))]; J = self.J; u0, v0 = J[f] - J[a], J[h] - J[f]; l1, l2 = np.linalg.norm(u0), np.linalg.norm(v0)
        S = self.P[a]; x = unit(W - S); q = min(np.linalg.norm(W - S), (l1 + l2) * 0.9995); c = np.clip((l1 * l1 + q * q - l2 * l2) / (2 * l1 * q), -1, 1); pole = np.asarray(pole, float); E = S + x * l1 * c + unit(pole - x * (pole @ x)) * l1 * np.sqrt(1 - c * c); u, v = unit(E - S), unit(S + x * q - E); n = np.cross(u, v)
        Da, Df = axes(u, n) @ axes(u0, hinge).T, axes(v, n) @ axes(v0, hinge).T
        if end is not None:
            rel = Df.T @ end; w = unit(v0); t = np.arctan2(np.array([rel[2, 1] - rel[1, 2], rel[0, 2] - rel[2, 0], rel[1, 0] - rel[0, 1]]) @ w, 1 + np.trace(rel)) * 2; t -= 2 * np.pi * np.round(t / 2 / np.pi); Df = Df @ rot(w, t * twist)
        self.set(BONES[a], Da); self.set(BONES[f], Df)
        if end is not None: self.set(BONES[h], end)
        return E
    def palm(self, s, fingers, down):
        """Turn of the hand whose fingers point along `fingers` and whose palm looks along `down`."""
        J = self.J; h, m, i = J[BI[f'{s} Hand']], J[BI[f'{s} Mid1']], J[BI[f'{s} Index1']]; y = unit(m - h); z = np.cross(y, i - m) * (1 if s == 'L' else -1); return axes(fingers, down) @ axes(y, z).T
    def curl(self, s, first, second, thumb=0.0, spread=0.0):
        """Fingers bent towards the palm, radians at the knuckles and in the middle."""
        J = self.J; y = unit(J[BI[f'{s} Mid1']] - J[BI[f'{s} Hand']]); z = np.cross(y, J[BI[f'{s} Index1']] - J[BI[f'{s} Mid1']]) * (1 if s == 'L' else -1); z = unit(z - y * (z @ y)); k = np.cross(y, z)
        for f, more in (('Index', -0.04), ('Mid', 0.04)): self.d[BI[f'{s} {f}1']] = rot(k, first + more) @ rot(z, spread * (1 if f == 'Index' else -0.4)); self.d[BI[f'{s} {f}2']] = rot(k, second)
        t = unit(J[BI[f'{s} Thumb2']] - J[BI[f'{s} Thumb1']]); kt = unit(np.cross(t, z)); self.d[BI[f'{s} Thumb1']] = rot(kt, thumb); self.d[BI[f'{s} Thumb2']] = rot(kt, thumb * 0.8); self.solve()
    def foot(self, s, toe, top):
        """Turn of the foot that points along `toe` with its instep towards `top`."""
        J = self.J; f = J[BI[f'{s} Toe']] - J[BI[f'{s} Foot']]; f = unit(f * [1, 0, 1]); return axes(toe, top) @ axes(f, [0, 1.0, 0]).T


def hinges(d, root, J):
    """Axis of every elbow and knee in the rest axes of its bones, taken from a pose with bent limbs."""
    b = Doll(d, root, J); out = {}
    for s in 'LR':
        for kind, (a, f, h) in (('arm', ('UpperArm', 'Forearm', 'Hand')), ('leg', ('Thigh', 'Calf', 'Foot'))): a, f, h = [BI[f'{s} {n}'] for n in (a, f, h)]; n = unit(np.cross(b.P[f] - b.P[a], b.P[h] - b.P[f])); out[s + kind] = unit(b.D[a].T @ n + b.D[f].T @ n)
    return out


def ground(d, root, J, name, g, hinge, fps):
    """The whole clip, moment by moment. Returns d, root."""
    n = len(d); d, root = d.copy(), root.copy(); t = np.arange(n) / fps; rng = np.random.default_rng(len(name) * 7 + ord(g)); k = 1.0 if g == 'm' else 0.94; X = np.array([1.0, 0, 0]); info = {}
    if name == 'lawn':
        mid = Doll(d[n // 2], root[n // 2], J); lift = HIP - np.mean([mid.P[BI['L Thigh']][1], mid.P[BI['R Thigh']][1]])
        for i in range(n):
            b = Doll(d[i], root[i], J); keep = {s: (b.P[BI[f'{s} Foot']].copy(), b.D[BI[f'{s} Foot']].copy(), b.P[BI[f'{s} Calf']] - b.P[BI[f'{s} Thigh']], b.P[BI[f'{s} Hand']].copy(), b.D[BI[f'{s} Hand']].copy(), b.P[BI[f'{s} Forearm']] - b.P[BI[f'{s} UpperArm']]) for s in 'LR'}; b.root = b.root + [0, lift, 0]; b.solve()
            for s in 'LR':
                F, Df, kn, H, Dh, el = keep[s]; b.limb(s, 'leg', F, kn + [0, 0.02, 0], hinge[s + 'leg'], Df, 0); side = 1 if s == 'L' else -1; b.limb(s, 'arm', np.array([H[0], 0.072, H[2]]), el, hinge[s + 'arm'], b.palm(s, (side * 0.72, -0.10, -0.66), (0, -1, 0.05)), 0.7); b.curl(s, 0.05, 0.08, 0.05, 0.12)
            d[i], root[i] = b.d, b.root
        return d, root
    if name in ('prone', 'read'):
        for i in range(n):
            b = Doll(d[i], root[i], J); w = 2 * np.pi * i / max(1, n - 1)
            for s, side in (('L', 1), ('R', -1)):
                S = b.P[BI[f'{s} UpperArm']]; l1 = np.linalg.norm(J[BI[f'{s} Forearm']] - J[BI[f'{s} UpperArm']]); l2 = np.linalg.norm(J[BI[f'{s} Hand']] - J[BI[f'{s} Forearm']]); dy = S[1] - ELBOW; dx = 0.05; E = np.array([S[0] + side * dx, ELBOW, S[2] + np.sqrt(max(1e-4, l1 * l1 - dy * dy - dx * dx))])
                if name == 'read': W = np.array([side * 0.148 * k, 0.052, 0]); fingers, down = (-side * 0.42, -0.16, 0.90), (-side * 0.12, -1, -0.12)
                else: W = np.array([side * 0.035 * k, 0.045 if s == 'L' else 0.078, 0]); fingers, down = (-side * 0.92, 0.02, 0.36), (0, -1, 0)   # one forearm across the other hand
                dz = np.sqrt(max(1e-4, l2 * l2 - (W[0] - E[0]) ** 2 - (W[1] - E[1]) ** 2)); W[2] = E[2] + dz; b.limb(s, 'arm', W, E - S, hinge[s + 'arm'], b.palm(s, fingers, down), 0.7); b.curl(s, 0.16, 0.22, 0.10, 0.10); info[s] = W
                if name == 'read':   # lower legs in the air, crossing slowly
                    th = BI[f'{s} Thigh']; H = b.P[th]; p = 0.0 if s == 'L' else 1.9; kn = np.array([side * (0.085 + 0.01 * np.sin(w + p)), 0.068, H[2] - np.linalg.norm(J[BI[f'{s} Calf']] - J[th]) * 0.99]); l3 = np.linalg.norm(J[BI[f'{s} Foot']] - J[BI[f'{s} Calf']]); up = np.radians((82 if s == 'L' else 104) + (15 if s == 'L' else 11) * np.sin(w * (2 if s == 'L' else 1) + p)); lean = -side * (0.16 + 0.05 * np.sin(w + p))
                    v = unit([lean, np.sin(up), -np.cos(up)]); u = unit(kn - H); axis = unit(np.cross(u, v)); u0, v0 = J[BI[f'{s} Calf']] - J[th], J[BI[f'{s} Foot']] - J[BI[f'{s} Calf']]; hz = hinge[s + 'leg']; b.set(f'{s} Thigh', axes(u, axis) @ axes(u0, hz).T); b.set(f'{s} Calf', axes(v, axis) @ axes(v0, hz).T); b.set(f'{s} Foot', b.foot(s, unit(np.cross(axis, v) * -0.72 + v * 0.70), unit(np.cross(axis, v) * -0.70 - v * 0.72)))
            d[i], root[i] = b.d, b.root
        if name == 'read': print('   hands at the book', {s: v.round(3).tolist() for s, v in info.items()})
        return d, root
    # cross-legged: the right shin lies in front of the left one
    mean = root.mean(0); back = {'cross': 0.20, 'crossread': 0.16, 'crosstype': 0.14}[name]
    typing = np.zeros((n, 4)); on = np.clip(np.convolve(rng.normal(0, 1, n + 40), np.ones(12) / 12, 'same')[20:20 + n] * 6 + 0.6, 0, 1)
    for j in range(4): typing[:, j] = on * np.clip(rng.normal(0, 0.16, n), -0.22, 0.28)
    for i in range(n):
        b = Doll(d[i], root[i], J); sway = b.root - mean; b.root = np.array([sway[0] * 0.3, 0, sway[2] * 0.3]); D0 = b.D[BI['Pelvis']]; b.set('Pelvis', rot(X, -back) @ D0)
        for q, a in (('Spine', 0.34), ('Spine1', 0.33), ('Spine2', 0.33)): b.add(q, rot(X, (back + {'cross': 0.04, 'crossread': 0.12, 'crosstype': 0.17}[name]) * a))
        b.root[1] += HIP - np.mean([b.P[BI['L Thigh']][1], b.P[BI['R Thigh']][1]]); b.solve(); hz = np.array([0, 0, b.P[BI['L Thigh']][2] * 0.5 + b.P[BI['R Thigh']][2] * 0.5]); b.root[2] -= hz[2]; b.solve()
        L = 0.40 if g == 'm' else 0.424; m = L / 0.40; A = {'L': np.array([-0.055 * m, 0.080, 0.262 * m]), 'R': np.array([0.075 * m, 0.098, 0.372 * m])}
        for s, side in (('L', 1), ('R', -1)):
            E = b.limb(s, 'leg', A[s], (side * 1.0, 0.42, 0.42), hinge[s + 'leg']); shin = unit(b.P[BI[f'{s} Foot']] - b.P[BI[f'{s} Calf']]); front = unit(np.array([-side * 0.05, 0.35, 1.0]) - shin * (np.array([-side * 0.05, 0.35, 1.0]) @ shin)); a = np.radians(43); toe = shin * np.cos(a) + front * np.sin(a); b.set(f'{s} Foot', b.foot(s, toe + [0, -0.10, 0], front * np.cos(a) - shin * np.sin(a)))
            if name == 'cross': W = np.array([side * (0.215 if s == 'L' else 0.185) * m, 0.222 if s == 'L' else 0.228, 0.300 * m if s == 'L' else 0.318 * m]); fingers, down = (-side * 0.62, -0.34, 0.66), (-side * 0.10, -1, -0.35); bend = (0.34, 0.42, 0.12)
            elif name == 'crossread': W = np.array([side * 0.166, LAPBOOK[0] + 0.040, LAPBOOK[1] + 0.030]); fingers, down = (-side * 0.20, 0.42, 0.88), (-side * 0.62, 0.70, -0.30); bend = (0.42, 0.45, -0.10)
            else: W = np.array([side * 0.088, LAPTOP[0] + 0.066, LAPTOP[1] - 0.004]); fingers, down = (-side * 0.16, -0.10, 0.96), (side * 0.06, -1, -0.10); q = 0 if s == 'L' else 2; bend = (0.36 + typing[i, q], 0.62 + typing[i, q + 1], 0.12)
            b.limb(s, 'arm', W, (side * 0.75, -0.75, -0.55), hinge[s + 'arm'], b.palm(s, fingers, down), 0.7); b.curl(s, *bend, 0.06 if name == 'crosstype' else 0.03)
        d[i], root[i] = b.d, b.root
        if i == n // 2: print('   ', name, g, {q: b.P[BI[q]].round(3).tolist() for q in ('Head', 'L Calf', 'R Calf', 'L Foot', 'R Foot', 'L Toe', 'R Toe', 'L Forearm', 'L Hand', 'R Hand', 'L Index2')})
    return d, root
