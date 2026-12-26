"""Recordings of the Carnegie Mellon motion capture library (mocap.cs.cmu.edu, free for every use; BVH version by B. Hahne) → turns relative to our own rest pose.

The files start with a T-pose, 120 frames per second, lengths in inches times 0.45.  Two people recorded together share one floor: their tracks fit each other.
"""
import os
import numpy as np
from common import *
from retarget import frame, turn

CMU = os.path.join(ROOT, '.cache', 'raw', 'cmu'); INCH = 0.0254 / 0.45


def read(name):
    """Names, parents, offsets, channel order and the frames of a file."""
    names, parent, off, order, stack, at = [], [], [], [], [], -1; f = open(os.path.join(CMU, name + '.bvh'), encoding='latin1')
    for line in f:
        w = line.split()
        if not w: continue
        if w[0] in ('ROOT', 'JOINT'): names.append(w[1]); parent.append(at); off.append(None); order.append([]); at = len(names) - 1
        elif w[0] == 'End': stack.append(-9)
        elif w[0] == '{':
            if not stack or stack[-1] != -9: stack.append(at)
        elif w[0] == '}':
            if stack.pop() != -9: at = parent[at]
        elif w[0] == 'OFFSET':
            if not stack or stack[-1] != -9: off[at] = [float(x) for x in w[1:4]]
        elif w[0] == 'CHANNELS': order[at] = w[2:]
        elif w[0] == 'Frame': step = float(w[2]); break
    return names, parent, np.array(off), order, step, np.array([[float(x) for x in l.split()] for l in f if l.strip()])


def spin(axis, a):
    c, s, o, z = np.cos(a), np.sin(a), np.zeros_like(a), np.ones_like(a); m = {'X': [z, o, o, o, c, -s, o, s, c], 'Y': [c, o, s, o, z, o, -s, o, c], 'Z': [c, -s, o, s, c, o, o, o, z]}[axis]; return np.stack(m, -1).reshape(a.shape + (3, 3))


def world(name):
    """Turns and places of all joints, metres, 120 Hz.  Frame 0 is the T-pose."""
    names, parent, off, order, step, V = read(name); R, P, k = {}, {}, 0
    for i, n in enumerate(names):
        r = np.repeat(np.eye(3)[None], len(V), 0); t = np.repeat(off[i][None], len(V), 0)
        for c in order[i]:
            if c.endswith('position'): t[:, 'XYZ'.index(c[0])] = V[:, k]
            else: r = r @ spin(c[0], np.radians(V[:, k]))
            k += 1
        p = parent[i]; R[n] = r if p < 0 else R[names[p]] @ r; P[n] = t if p < 0 else P[names[p]] + (R[names[p]] @ t[..., None])[..., 0]
    return R, {n: p * INCH for n, p in P.items()}, 1 / step


SPAN = {'Spine': 'LowerBack', 'Spine1': 'Spine', 'Spine2': 'Spine1', 'Neck': 'Neck1', 'Head': 'Head', 'Jaw': 'Head', 'Lid': 'Head', 'REye': 'Head', 'LEye': 'Head'}
unit = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)
axes = lambda x, y: (lambda x, y: np.stack([x, y, np.cross(x, y)], -1))(unit(np.asarray(x, float)), unit(np.asarray(y, float) - unit(np.asarray(x, float)) * (np.asarray(y, float) @ unit(np.asarray(x, float)))))


def calm(R, sigma):
    """A turn averaged with its neighbours in time."""
    if sigma <= 0: return R
    n = int(np.ceil(3 * sigma)); k = np.exp(-0.5 * (np.arange(-n, n + 1) / sigma) ** 2); k /= k.sum(); X = np.concatenate([np.repeat(R[:1], n, 0), R, np.repeat(R[-1:], n, 0)]); M = sum(w * X[i:i + len(R)] for i, w in enumerate(k)); U, _, Vt = np.linalg.svd(M); return U @ Vt


def bound(R, most):
    """Turns of at most so many radians: no wrist bends further, whatever the markers on it said."""
    a = np.arccos(np.clip((np.trace(R, axis1=1, axis2=2) - 1) / 2, -1, 1)); v = np.stack([R[:, 2, 1] - R[:, 1, 2], R[:, 0, 2] - R[:, 2, 0], R[:, 1, 0] - R[:, 0, 1]], 1); v = v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9); q = most * np.tanh(a / most); o = np.zeros(len(R)); K = np.stack([o, -v[:, 2], v[:, 1], v[:, 2], o, -v[:, 0], -v[:, 1], v[:, 0], o], 1).reshape(-1, 3, 3); return np.eye(3) + np.sin(q)[:, None, None] * K + (1 - np.cos(q))[:, None, None] * K @ K


def curl(J, s, first, second, thumb):
    """Fingers a little bent, as they hang by themselves: turns of the knuckles relative to the hand."""
    rot = lambda k, a: np.eye(3) + np.sin(a) * (K := np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])) + (1 - np.cos(a)) * K @ K; j = lambda b: J[BI[f'{s} {b}']]; y = unit(j('Mid1') - j('Hand')); z = np.cross(y, j('Index1') - j('Mid1')) * (1 if s == 'L' else -1); z = unit(z - y * (z @ y)); k = np.cross(y, z); t = unit(np.cross(unit(j('Thumb2') - j('Thumb1')), z))
    return {'Index1': rot(k, first), 'Index2': rot(k, second), 'Mid1': rot(k, first + 0.08), 'Mid2': rot(k, second + 0.06), 'Thumb1': rot(t, thumb), 'Thumb2': rot(t, thumb * 0.8)}


def load_cmu(name, J, hinge, cut=None, room=None, fps=30, fingers=(0.22, 0.34, 0.12), fit=False):
    """Model-space turns D (f, bones, 3, 3) and pelvis positions (f, 3) for our skeleton with the rest joints J; `hinge`: the axes of elbows and knees (poses.hinges), `cut`: first and last frame (30 Hz).
    `room`: the place (x, z, metres) and the heading (degrees) in the room that become the origin; without it the middle of the way and the mean heading.  Two who were recorded together find each other by it.
    `fit`: the floor grows with the legs, so that whoever has hands and feet on the ground keeps them where they were."""
    R, P, hz = world(name); n = int((len(P['Hips']) - 2) * fps / hz) + 1; at = 1 + np.round(np.arange(n) * hz / fps).astype(int); D = np.zeros((n, len(BONES), 3, 3)); sigma = hz / fps / 2.2
    now = {b: calm(r[1:], sigma)[at - 1] for b, r in R.items()}; rest = {b: r[0] for b, r in R.items()}; place = lambda b: P[b][at]; j = lambda b: J[BI[b]]
    D[:, BI['Pelvis']] = now['Hips'] @ rest['Hips'].T
    for b, s in SPAN.items(): D[:, BI[b]] = now[s] @ rest[s].T
    D[:, BI['Neck']] = calm(np.stack([now['Neck'] @ rest['Neck'].T, now['Neck1'] @ rest['Neck1'].T]).reshape(-1, 3, 3), 0).reshape(2, n, 3, 3)[1]
    for S, side, sx in (('L', 'Left', 1), ('R', 'Right', -1)):
        D[:, BI[f'{S} Clavicle']] = now[side + 'Shoulder'] @ rest[side + 'Shoulder'].T
        for kind, (a, f, h), (sa, sf, sh) in (('arm', ('UpperArm', 'Forearm', 'Hand'), ('Arm', 'ForeArm', 'Hand')), ('leg', ('Thigh', 'Calf', 'Foot'), ('UpLeg', 'Leg', 'Foot'))):
            A, F = now[side + sa], now[side + sf]; pa, pf, ph = place(side + sa), place(side + sf), place(side + sh); u, v = unit(pf - pa), unit(ph - pf); c = np.cross(u, v); inv = lambda M, x: np.einsum('fji,fj->fi', M, x)
            # direction of the bone and axis of the joint in the source's own axes: knees bend about the line across the body, elbows about the axis they are seen to bend about (some 30 degrees off the vertical of the T-pose)
            known = np.array([1.0, 0, 0] if kind == 'leg' else [0, -sx, 0.0]); du, dv = unit(inv(A, u).mean(0)), unit(inv(F, v).mean(0)); ku, kv = rest[side + sa].T @ known, rest[side + sf].T @ known; hu, hv = (ku, kv) if kind == 'leg' else (unit(inv(A, c).mean(0) + 0.02 * ku), unit(inv(F, c).mean(0) + 0.02 * kv)); g = hinge[S + kind]
            D[:, BI[f'{S} {a}']] = A @ axes(du, hu) @ axes(j(f'{S} {f}') - j(f'{S} {a}'), g).T; D[:, BI[f'{S} {f}']] = F @ axes(dv, hv) @ axes(j(f'{S} {h}') - j(f'{S} {f}'), g).T
        # the hand: fingers along x, thumb towards z in the source; most of its roll belongs to the forearm
        H = now[side + 'FingerBase'] @ axes([sx, 0, 0], [0, 0, 1]) @ axes(j(f'{S} Mid1') - j(f'{S} Hand'), j(f'{S} Index1') - j(f'{S} Mid1')).T; i = BI[f'{S} Forearm']; w = unit(j(f'{S} Hand') - j(f'{S} Forearm')); rel = np.swapaxes(D[:, i], 1, 2) @ H
        t = 2 * np.arctan2(np.stack([rel[:, 2, 1] - rel[:, 1, 2], rel[:, 0, 2] - rel[:, 2, 0], rel[:, 1, 0] - rel[:, 0, 1]], 1) @ w, 1 + np.trace(rel, axis1=1, axis2=2)); t = np.where(t < -2.6, t + 2 * np.pi, t) if np.median(t) > 0 else np.where(t > 2.6, t - 2 * np.pi, t); t = np.clip(t, -1.9, 2.2); K = np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]]); q = t * 0.6; D[:, i] = D[:, i] @ (np.eye(3) + np.sin(q)[:, None, None] * K + (1 - np.cos(q))[:, None, None] * K @ K); D[:, BI[f'{S} Hand']] = D[:, i] @ bound(np.swapaxes(D[:, i], 1, 2) @ H, 1.1)
        for b, r in curl(J, S, *fingers).items(): up = PARENT[BI[f'{S} {b}']]; D[:, BI[f'{S} {b}']] = D[:, up] @ r
        D[:, BI[f'{S} Foot']] = now[side + 'Foot'] @ rest[side + 'Foot'].T; D[:, BI[f'{S} Toe']] = now[side + 'ToeBase'] @ rest[side + 'ToeBase'].T
    hips = lambda i: 0.5 * (P['LeftUpLeg'][i] + P['RightUpLeg'][i]); long = lambda i: P['LeftUpLeg'][0, 1] - P['LeftFoot'][0, 1]; k = (J[BI['L Thigh']][1] - J[BI['L Foot']][1]) / long(0); h = hips(at); wide = k if fit else 1; root = np.stack([h[:, 0] * wide, h[:, 1] * k, h[:, 2] * wide], 1)
    lo, hi = cut or (0, n - 1); D, root = D[lo:hi + 1], root[lo:hi + 1]
    if room is None: f = D[:, BI['Pelvis'], :, 2].mean(0); room = [round(float(0.5 * (root[:, 0].min() + root[:, 0].max())), 3), round(float(0.5 * (root[:, 2].min() + root[:, 2].max())), 3), round(float(np.degrees(np.arctan2(f[0], f[2]))), 1)]
    a = -np.radians(room[2]); Y = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]); return Y @ D, (root - [room[0], 0, room[1]]) @ Y.T, room


def on_hands(name, J, room, fps=30, cut=None):
    """What feet and hands of somebody recorded do on the ground, as together.lean() wants it, for a clip loaded with `fit`: places of ankles and wrists, how surely they stand there, how far the arms are stretched."""
    R, P, hz = world(name); n = int((len(P['Hips']) - 2) * fps / hz) + 1; at = 1 + np.round(np.arange(n) * hz / fps).astype(int); k = (J[BI['L Thigh']][1] - J[BI['L Foot']][1]) / (P['LeftUpLeg'][0, 1] - P['LeftFoot'][0, 1]); a = -np.radians(room[2]); Y = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]); lo, hi = cut or (0, n - 1); feet, hands, stretch = {}, {}, {}; on = lambda h, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((b - h) / (b - a), 0, 1)); here = lambda p: (p * k - [room[0], 0, room[1]]) @ Y.T
    for S, side in (('L', 'Left'), ('R', 'Right')):
        arm, elbow, wrist, foot, toe = [P[side + b][at][lo:hi + 1] for b in ('Arm', 'ForeArm', 'Hand', 'Foot', 'ToeBase')]; hands[S] = (here(wrist), on(wrist[:, 1] * k, 0.13, 0.24)); feet[S] = (here(foot), on(np.minimum(foot[:, 1] - 0.04, toe[:, 1]) * k, 0.07, 0.17), on(foot[:, 1] * k, 0.055, 0.085)); stretch[S] = np.linalg.norm(wrist - arm, axis=1) / (np.linalg.norm(elbow - arm, axis=1) + np.linalg.norm(wrist - elbow, axis=1))
    return feet, hands, stretch


if __name__ == '__main__':
    import sys
    for n in sys.argv[1:]:
        R, P, hz = world(n); h = P['Hips']; lo = min(P['LeftToeBase'][1:, 1].min(), P['RightToeBase'][1:, 1].min()); print(f"{n}: {len(h)} frames {len(h) / hz:.1f} s, hips {h[1].round(2)} … {h[-1].round(2)}, x {h[1:, 0].min():.2f}…{h[1:, 0].max():.2f} z {h[1:, 2].min():.2f}…{h[1:, 2].max():.2f}, lowest toe {lo:.3f}, height of the head in the T-pose {P['Head'][0, 1] - P['LeftToeBase'][0, 1]:.2f}")
