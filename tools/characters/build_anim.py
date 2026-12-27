"""Motion capture clips (clips.json) → public/assets/characters/anim.bin.gz, and those marked "late" → doings/<late>.bin.gz: what people do together (src/characters/doings.ts), fetched when somebody does it near the visitor.

  python -I -X utf8 build_anim.py [late [name …]]      (late: only those files, or some of them)

Rotations are stored as 'how far has this bone turned from the rest pose, relative to its parent', in model axes (X left, Y up,
Z forward), so a pose is nothing but one quaternion per bone plus the pelvis position, and any clip can be blended with any other.
Texture layout at run time: one texel per bone and frame, 38 quaternions followed by the pelvis position.
"""
import gzip, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from common import *
from gait import cycle
from poses import ground, hinges
from retarget import load_m2m
from bvh import load_cmu, on_hands, world
from together import Floor, ball, even, hold, lean, nape, raise_head, round_trip, shut, ss

QUANT = 16384       # quaternion scale (int16)
POS = 8192          # pelvis position scale: 1/8192 m


def quat(R):
    """Rotation matrices → quaternions xyzw, hemisphere-continuous along axis 0."""
    m = R.reshape(-1, 3, 3); q = np.zeros((len(m), 4)); tr = np.trace(m, axis1=1, axis2=2)
    c = np.stack([1 + 2 * m[:, 0, 0] - tr, 1 + 2 * m[:, 1, 1] - tr, 1 + 2 * m[:, 2, 2] - tr, 1 + tr], 1); k = np.argmax(c, 1); s = np.sqrt(np.maximum(c[np.arange(len(m)), k], 1e-12))
    for i in range(4):
        w = k == i; M = m[w]; t = s[w]
        if not w.any(): continue
        if i == 3: q[w] = np.stack([M[:, 2, 1] - M[:, 1, 2], M[:, 0, 2] - M[:, 2, 0], M[:, 1, 0] - M[:, 0, 1], t * t], 1) / (2 * t[:, None])
        else:
            a, b, d = i, (i + 1) % 3, (i + 2) % 3; v = np.zeros((w.sum(), 4)); v[:, a] = t * t; v[:, b] = M[:, a, b] + M[:, b, a]; v[:, d] = M[:, a, d] + M[:, d, a]; v[:, 3] = M[:, d, b] - M[:, b, d]; q[w] = v / (2 * t[:, None])
    q = q.reshape(R.shape[:-2] + (4,))
    for f in range(1, len(q)): q[f][(q[f] * q[f - 1]).sum(-1) < 0] *= -1
    return q


def mean_rot(Rs):
    M = np.mean(Rs, 0); U, _, Vt = np.linalg.svd(M); R = U @ Vt; bad = np.linalg.det(R) < 0; U[bad, :, 2] *= -1; return U @ Vt


def fk(d, root, J):
    """Model-space rotations and joint positions from relative ones. d (f,b,3,3), root (f,3), J rest joints (b,3)."""
    D = np.empty_like(d); P = np.empty(d.shape[:2] + (3,))
    for b, p in enumerate(PARENT):
        if p < 0: D[:, b] = d[:, b]; P[:, b] = root
        else: D[:, b] = D[:, p] @ d[:, b]; P[:, b] = P[:, p] + D[:, p] @ (J[b] - J[p])
    return D, P


def sole(g):
    """Points under the shoes of a reference body with their bone weights, and how low they sit at rest."""
    m = load_mesh('Male_Adult_20' if g == 'm' else 'Female_Adult_08'); red = np.array([BI[reduce_bone(b)] for b in m['bones']]); W = np.zeros((len(m['pos']), len(BONES))); np.add.at(W, (np.repeat(np.arange(len(m['pos'])), 8), red[m['J']].ravel()), m['W'].ravel())
    W /= W.sum(1)[:, None] + 1e-9; k = (W[:, [BI[b] for b in ('L Foot', 'L Toe', 'R Foot', 'R Toe')]].sum(1) > 0.95) & (m['pos'][:, 1] < 0.012); return m['pos'][k].astype(np.float64), W[k], float(m['pos'][k][:, 1].min())


def shoes(g):
    """All points of the shoes of a reference body, and how much of each moves with the toes."""
    m = load_mesh('Male_Adult_20' if g == 'm' else 'Female_Adult_08'); red = np.array([BI[reduce_bone(b)] for b in m['bones']]); W = np.zeros((len(m['pos']), len(BONES))); np.add.at(W, (np.repeat(np.arange(len(m['pos'])), 8), red[m['J']].ravel()), m['W'].ravel()); W /= W.sum(1)[:, None] + 1e-9; out = {}
    for s in 'LR': f, t = BI[f'{s} Foot'], BI[f'{s} Toe']; k = (W[:, f] + W[:, t] > 0.95) & (m['pos'][:, 1] < 0.1); out[s] = (m['pos'][k].astype(np.float64), W[k, t])
    return out


def plant(d, root, J, S, speed, fps, cyclic, air=False):
    """Keep the soles on the ground: level every frame, and for gaits move the pelvis a little fore and aft so that the bearing foot stands still at constant speed."""
    P0, W, base = S; g1 = lambda v, sg: np.real(np.fft.ifft(np.fft.fft(v) * np.exp(-2 * (np.pi * np.fft.fftfreq(len(v)) * sg) ** 2))) if cyclic else np.convolve(np.pad(v, 6, 'edge'), (lambda k: k / k.sum())(np.exp(-0.5 * (np.arange(-6, 7) / sg) ** 2)), 'valid')
    def points(root):
        D, P = fk(d, root, J); return np.einsum('fbij,bnj,nb->fni', D, (P0[None] - J[:, None]), W) + np.einsum('fbi,nb->fni', P, W)
    ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); root = root.copy(); moved = 0
    if cyclic:
        d, root = d[:-1], root[:-1]
        for _ in range(3):
            X = points(root); y = X[..., 1] - base; low = y.min(1); V = (np.roll(X, -1, 0) - np.roll(X, 1, 0))[..., [0, 2]] * fps / 2; V[..., 1] += speed; sp = np.linalg.norm(V, axis=2); k = y < low[:, None] + 0.007; i = np.argmin(np.where(k, sp, 99), 1); v = V[np.arange(len(V)), i, 1]; ok = (low < 0.02) & (np.abs(v) < 0.9)
            v = np.interp(np.arange(len(v)), np.nonzero(ok)[0], v[ok], period=len(v)) * np.where(ok, 1, 0.3); v = g1(v, 0.8); speed -= v.mean(); dz = -np.cumsum(v - v.mean()) / fps; dz = np.clip(dz - dz.mean(), -0.06, 0.06); root[:, 2] += dz; moved = max(moved, np.abs(dz).max())
    low = points(root)[..., 1].min(1) - base; walk = not cyclic or low.max() < 0.02; c = low * (1 - ss(0.03, 0.08, low)) if air else low if walk else low * (1 - ss(0.015, 0.05, low)); root[:, 1] -= np.maximum(g1(c, 0.7), 0 * c - 1) if walk else np.minimum(g1(c, 0.7), c * 0 + 9)
    if cyclic: root = np.concatenate([root, root[:1]])
    return root, speed, moved, low


def carry(d, root, J):
    """An umbrella is carried close: the left hand in front of the shoulder, the forearm up, the shaft past the cheek.  Everything but the arm stays as it was recorded."""
    unit = lambda v: v / np.linalg.norm(v); turn = lambda k, a: np.eye(3) + np.sin(a) * (K := np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])) + (1 - np.cos(a)) * K @ K
    axes = lambda x, y: (lambda x, y: np.stack([x, y, np.cross(x, y)], 1))(unit(x), unit(y - unit(x) * (y @ unit(x)))); angle = lambda R: np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))
    a, f, h, m = BI['L UpperArm'], BI['L Forearm'], BI['L Hand'], len(d) // 2; D, P = fk(d, root, J); D0 = D[m]; fist = D0[h].T @ (np.mean([P[m, BI['L ' + b]] for b in FIST], 0) - P[m, h]); rod = D0[h].T @ unit(P[m, BI['Head']] + [0.07, 0.62, 0.05] - P[m, h] - D0[h] @ fist)   # the middle of the fist and the way a shaft lies in it, in the axes of the hand
    u0, v0 = J[f] - J[a], J[h] - J[f]; l1, l2 = np.linalg.norm(u0), np.linalg.norm(v0); bend = unit(np.cross(D0[a] @ u0, D0[f] @ v0)); na, nf = D0[a].T @ bend, D0[f].T @ bend
    def arm(i, phi):
        S, H = P[i, a], P[i, BI['Head']]; G = S + UMBRELLA_HAND; s = unit(H + UMBRELLA_TOP - G); r = D0[h] @ rod; k = np.cross(r, s); R = turn(unit(k), np.arcsin(min(1, np.linalg.norm(k)))) @ D0[h]; Dh = turn(s, phi) @ R; W = G - Dh @ fist
        x = unit(W - S); q = min(np.linalg.norm(W - S), l1 + l2 - 1e-3); c = (l1 * l1 + q * q - l2 * l2) / (2 * l1 * q); hint = np.array([0.42, -1, -0.35]); E = S + x * l1 * c + unit(hint - x * (hint @ x)) * l1 * np.sqrt(max(0, 1 - c * c)); u, v = unit(E - S), unit(W - E); n = np.cross(u, v)
        Da, Df = axes(u, n) @ axes(u0, na).T, axes(v, n) @ axes(v0, nf).T; rel = Df.T @ Dh; w = unit(v0); tw = np.arctan2(np.array([rel[2, 1] - rel[1, 2], rel[0, 2] - rel[2, 0], rel[1, 0] - rel[0, 1]]) @ w, 1 + np.trace(rel)) * 2; Df = Df @ turn(w, tw * 0.7); return Da, Df, Dh, Df.T @ Dh, S, E, W, G
    best = min(np.radians(np.arange(-180, 180, 3)), key=lambda t: angle(arm(m, t)[3])); out = d.copy()
    for i in range(len(d)): Da, Df, Dh, *_ = arm(i, best + 0.03 * np.sin(i / 23)); out[i, a] = D[i, PARENT[a]].T @ Da; out[i, f] = Da.T @ Df; out[i, h] = Df.T @ Dh
    _, _, _, rel, S, E, W, G = arm(m, best); e = np.degrees; up = P[m, BI['Head']] + UMBRELLA_TOP - G; print(f"   umbrella: elbow {e(np.pi - np.arccos(unit(E - S) @ unit(W - E))):.0f}, wrist {e(angle(rel)):.0f}, forearm {e(np.arcsin(unit(W - E)[1])):.0f} up, shaft leans {e(np.arccos(unit(up)[1])):.0f} degrees; hand at {G.round(2)}, shoulder {S.round(2)}, head joint {P[m, BI['Head']].round(2)}, {np.linalg.norm(up):.2f} m from hand to top"); return out


def trail(D, root, every=3, ring=False):
    """Somebody who moves about or turns while they do something: their way over the ground as x, z and heading (radians), ten times a second.  Returns it, and turns and pelvis as seen from it.  `ring`: the last frame is the first one again."""
    n = len(D); f = D[:, BI['Pelvis'], :, 2]; yaw = np.unwrap(np.arctan2(f[:, 0], f[:, 2])); w = np.stack([root[:, 0], root[:, 2], yaw], 1); k = np.exp(-0.5 * (np.arange(-12, 13) / 4.0) ** 2); k /= k.sum(); w = np.stack([np.convolve(np.concatenate([c[-13:-1] - c[-1] + c[0], c, c[1:13] + c[-1] - c[0]]) if ring else np.pad(c, 12, 'edge'), k, 'valid') for c in w.T], 1); assert not ring or (n - 1) % every == 0, f'a loop of {n - 1} frames: not whole tenths of a second'
    i = np.arange(0, n - 1 + every, every); q = np.round(np.stack([np.interp(i, np.arange(n), c) for c in w.T], 1), 4); w = np.stack([np.interp(np.arange(n), i, c) for c in q.T], 1); c, s, o, z = np.cos(-w[:, 2]), np.sin(-w[:, 2]), np.zeros(n), np.ones(n); Y = np.stack([c, o, s, o, z, o, -s, o, c], -1).reshape(n, 3, 3)
    return q, np.concatenate([Y[:, None] @ D[:, :1], D[:, 1:]], 1), (Y @ (root - np.stack([w[:, 0], o, w[:, 1]], 1))[..., None])[..., 0]


def main():
    clips = json.load(open(os.environ.get('CH_CLIPS') or os.path.join(HERE, 'clips.json'), encoding='utf8'))['clips']; B = {g: skeleton(g) for g in 'mf'}; J = {g: B[g][:, :3, 3] for g in 'mf'}; S = {g: sole(g) for g in 'mf'}; bent = {}   # elbows and knees as they bend in somebody who sits
    if 'late' in sys.argv[1:]: build([c for c in clips if c['name'] == 'sit'], J, S, bent)
    else: save(os.path.join(OUT, 'anim.bin.gz'), J, *build([c for c in clips if not c.get('late')], J, S, bent))
    for name in dict.fromkeys(c['late'] for c in clips if c.get('late')):
        if len(sys.argv) < 3 or name in sys.argv[2:]: L = [c for c in clips if c.get('late') == name]; save(os.path.join(OUT, 'doings', name + '.bin.gz'), J, *pairs(L, J, *build(L, J, S, bent)))


def build(clips, J, S, bent):
    Q, roots, meta = [], [], []; at = 0
    for c in clips:
        g = c['g']; truth = room = None
        if c['src'].startswith('gait:'):   # built from measured people instead of played recordings
            d, root, more = cycle(g, c, S[g]); q = quat(d); q *= np.where(q[:1, :, 3:] < 0, -1, 1); n = len(q); info = {'name': c['name'], 'g': g, 'kind': 'move', **more, 'start': at, 'frames': n}; at += n; meta.append(info); Q.append(q); roots.append(root); print(f"{g} {c['name']:9s} {n:4d} frames {info['fps']:5.1f} fps {(n - 1) / info['fps']:5.2f} s  {info['speed']:.2f} m/s, on the ground {info['down']}"); continue
        if c['src'].startswith('m2m:'): D, root = load_m2m(c['src'][4:], g, J[g])
        elif c['src'].startswith('cmu:'): D, root, room = load_cmu(c['src'][4:], J[g], bent[g], c.get('cut'), c.get('room'), fit=bool(c.get('lean'))); print(f"   place in the room and heading: {room}")
        else:
            a = np.load(os.path.join(WORK, 'anim', c['src'] + '.npz')); names = [str(x).replace('Bip01 ', '') for x in a['bones']]; ix = {n: i for i, n in enumerate(names)}; R, P = a['R'].astype(np.float64), a['P'].astype(np.float64)
            h = c.get('from', g); ref = load_mesh('Male_Adult_20' if h == 'm' else 'Female_Adult_08'); rb = {n.replace('Bip01 ', ''): ref['bind'][i][:3, :3] for i, n in enumerate(ref['bones'])}
            D = np.empty((len(R), len(BONES), 3, 3)); turned = lambda n: R[:, ix[n]] @ rb[n].T
            for b in BONES:
                s = b[:2] if b[1:2] == ' ' else ''
                if b.endswith('Mid1'): D[:, BI[b]] = mean_rot([turned(s + 'Finger2'), turned(s + 'Finger3'), turned(s + 'Finger4')])
                elif b.endswith('Mid2'): D[:, BI[b]] = mean_rot([turned(s + 'Finger21'), turned(s + 'Finger31'), turned(s + 'Finger41')])
                elif b.endswith('Index2') or b.endswith('Thumb2'): D[:, BI[b]] = turned(SOURCE[b])
                elif b in ('Jaw', 'Lid', 'REye', 'LEye'): D[:, BI[b]] = turned('Head')
                else: D[:, BI[b]] = turned(SOURCE[b])
            root = P[:, ix['Pelvis']].copy(); truth = {b: P[:, ix[b]] for b in ('L Foot', 'R Foot', 'L Hand', 'R Hand', 'Head')} if h == g else None
            if h != g: root *= J[g][BI['Pelvis']][1] / J[h][BI['Pelvis']][1]
        if room and c['late'] != 'salsa': D = nape(D)   # the couples have it as it was: their arms go round these heads
        if c.get('head'): D = raise_head(D, c['head'])
        if c.get('loop'): D, root = round_trip(D, root, c.get('fade', 10)) if c['loop'] == 'whole' else shut(D, root, *c['loop'], c.get('fade', 10)); truth = None
        d = D.copy()
        if c.get('path'): path, d, root = trail(D, root, ring=bool(c.get('loop'))); D = np.concatenate([d[:, :1] @ np.swapaxes(D[:, :1], -1, -2) @ D[:, b:b + 1] for b in range(len(BONES))], 1); d = D.copy()
        for b, p in enumerate(PARENT):
            if p >= 0: d[:, b] = np.swapaxes(D[:, p], -1, -2) @ D[:, b]
        lo, hi = [0, len(d) - 1] if room or c.get('loop') else c.get('cut', [0, len(d) - 1]); hi = min(hi, len(d) - 1); d, root = d[lo:hi + 1], root[lo:hi + 1]; n = len(d); info = {'name': c['name'], 'g': g, 'kind': c['kind']}
        if room: info['room'] = room
        if c.get('path'): info['path'] = [round(float(v), 4) for v in path.ravel()]
        if c['name'] == 'sit': bent[g] = hinges(d[n // 2], root[n // 2], J[g])
        if c.get('times'): k = c['times']; d, root = np.concatenate([d] + [d[1:]] * (k - 1)), np.concatenate([root] + [root[1:]] * (k - 1)); n = len(d)
        _, X = fk(d, root, J[g]); err = max(np.linalg.norm(X[:, BI[b]] - v[lo:hi + 1], axis=1).max() for b, v in truth.items()) if truth and not c.get('times') else 0
        if c['kind'] == 'move':   # stationary cycle starting when the left heel lands
            v = (root[-1] - root[0]) / (n - 1); root = root - v * np.arange(n)[:, None]; d, root = d[:-1], root[:-1]; n -= 1; root[:, 0] -= root[:, 0].mean(); root[:, 2] -= root[:, 2].mean()
            _, X = fk(d, root, J[g]); lf = X[:, BI['L Foot'], 2] - root[:, 2]; k = int(np.argmax(lf)); roll = lambda x: np.concatenate([x[k:], x[:k], x[k:k + 1]]); d, root = roll(d), roll(root); n += 1
            _, X = fk(d, root, J[g]); rf = X[:-1, BI['R Foot'], 2] - root[:-1, 2]; info['speed'] = round(float(v[2] * 30), 4); info['right'] = round(float(np.argmax(rf)) / (n - 1), 3)
        elif c['kind'] == 'seat':
            z = {'start': root[0, 2], 'end': root[-1, 2]}.get(c.get('anchor'), 0.0); x = {'start': root[0, 0], 'end': root[-1, 0]}.get(c.get('anchor'), 0.0); root = root - [x, 0, z]
            if c.get('anchor'): info['travel'] = [round(float(root[0, 2]), 4), round(float(root[-1, 2]), 4)]
        if c.get('make'): d, root = ground(d, root, J[g], c['name'], g, bent[g], 30)
        elif c.get('late'):
            if not c.get('seated') and not c.get('lean'): w = 12 if c.get('loop') else 0; ring = lambda x: np.concatenate([x[-w - 1:-1], x, x[1:w + 1]]) if w else x; r, _, _, low = plant(ring(d), ring(root), J[g], S[g], 0, 30, False, bool(c.get('air'))); root = r[w:len(r) - w]; root[-1] = root[0] if w else root[-1]; print(f'   planted: sole was {low.min() * 1000:.0f} … {low.max() * 1000:.0f} mm')
            if c.get('lean'): d, root, more = lean(d, root, J[g], shoes(g), *on_hands(c['src'][4:], J[g], room, cut=c.get('cut')), 30); print(f'   on the hands: back bent {np.degrees(more.min()):.0f} … {np.degrees(more.max()):.0f} degrees more')
            if c.get('kick'): info['kick'] = kick(d, root, J[g], path); print(f"   the ball is kicked after {info['kick'][0]:.2f} s at {info['kick'][1:3]}, {info['kick'][4]} m/s")
        elif c['kind'] == 'move' or (c['kind'] in ('once', 'loop') and c['name'] not in ('jump', 'leap', 'fall', 'land', 'landhard', 'climb')):
            root, v_, mv, low = plant(d, root, J[g], S[g], info.get('speed', 0), 30, c['kind'] == 'move'); print(f'   planted: sole was {low.min() * 1000:.0f} … {low.max() * 1000:.0f} mm, pelvis moved {mv * 1000:.0f} mm fore and aft' + (f", speed {info['speed']} → {v_:.3f}" if 'speed' in info else ''))
            if 'speed' in info: info['speed'] = round(float(v_), 4)
        if c['name'] == 'umbrella': d = carry(d, root, J[g])
        fps = c['fps']
        if fps != 30:
            t = np.linspace(0, n - 1, max(2, int(round((n - 1) * fps / 30)) + 1)); i = np.minimum(np.floor(t).astype(int), n - 2); f = (t - i)[:, None]; q = quat(d); q = q[i] * (1 - f[..., None]) + q[i + 1] * f[..., None]; q /= np.linalg.norm(q, axis=-1, keepdims=True)
            root = root[i] * (1 - f) + root[i + 1] * f; info['fps'] = round((len(t) - 1) / ((n - 1) / 30), 4); n = len(t)
        else: q = quat(d); info['fps'] = 30
        q[q[0, :, 3] < 0] if False else None; q *= np.where(q[:1, :, 3:] < 0, -1, 1)
        info.update(start=at, frames=n); at += n; meta.append(info); Q.append(q); roots.append(root)
        print(f"{g} {c['name']:9s} {n:4d} frames {info['fps']:5.1f} fps {(n - 1) / info['fps']:5.1f} s  fk error {err * 1000:4.1f} mm" + (f"  {info['speed']:.2f} m/s, right foot at {info['right']}" if 'speed' in info else '') + (f"  travel {info['travel']}" if 'travel' in info else ''))
    return Q, roots, meta


def kick(d, root, J, path):
    """When the right foot meets a ball that lies on the ground, where that is (x, z), which way it goes and how fast the foot is: in the axes of the clip."""
    F = Floor(np.stack([np.interp(np.arange(len(d)) / 3, np.arange(len(path)), c) for c in path.T], 1), (0, 0, 0), len(d)); _, P = fk(d, root, J); toe, left = F.out(P[:, BI['R Toe']]), F.out(P[:, BI['L Foot']]); v = np.gradient(toe, axis=0) * 30; go = np.linalg.norm(v[:, [0, 2]], axis=1); i = int(np.argmax(np.where(toe[:, 1] < 0.3, go, 0))); u = v[i, [0, 2]] / go[i]; at = toe[i, [0, 2]] + u * 0.1
    return [round(i / 30 - 0.01, 3), round(float(at[0]), 3), round(float(at[1]), 3), round(float(np.arctan2(u[0], u[1])), 3), round(float(go[i]), 1)]


def pairs(clips, J, Q, roots, meta):
    """Two who were recorded together: their hands find each other, and the ball its way between them."""
    by = {(m['name'], m['g']): i for i, m in enumerate(meta)}
    def body(i):
        m = meta[i]; n, q = m['frames'], Q[i]; x, y, z, w = np.moveaxis(q, -1, 0); R = np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1).reshape(n, len(BONES), 3, 3)
        p = np.array(m['path']).reshape(-1, 3) if 'path' in m else None; way = None if p is None else np.stack([np.interp(np.arange(n) / m['fps'] * 10, np.arange(len(p)), c) for c in p.T], 1); return R, roots[i], J[m['g']], Floor(way, m['room'], n)
    for c in clips:
        if 'with' not in c: continue
        o = next(x for x in clips if x['name'] == c['with']); i, j = by[c['name'], c['g']], by[o['name'], o['g']]; m = meta[i]; n, fps = m['frames'], m['fps']; assert n == meta[j]['frames'], f"{c['name']} and {o['name']} are not equally long"; two = [body(i), body(j)]; first = c['loop'][0] / 30
        if c.get('hold'):
            _, A, hz = world(c['src'][4:]); _, B, _ = world(o['src'][4:]); at = 1 + np.round((first + np.arange(n) / fps) * hz).astype(int); near = {}; side = ('Left', 'Right')
            for a, b, (far, close) in ((0, 1, (0.50, 0.38)), (1, 0, (0.42, 0.32)), (0, 0, (0.26, 0.18)), (1, 1, (0.26, 0.18))): k = ss(far, close, np.linalg.norm(A[side[a] + 'FingerBase'][at] - B[side[b] + 'FingerBase'][at], axis=1)); f = int(round(c.get('fade', 10) / 30 * fps)); u = np.linspace(0, 1, f + 1)[1:]; k[-f:] = k[-f:] * (1 - u) + k[0] * u; near[a, b] = even(k, 0.15 * fps, True); near[a, b][-1] = near[a, b][0]
            d = hold(two, near, True); print(f"   {c['name']} and {o['name']} hold hands: " + ', '.join(f"{'LR'[a]}-{'LR'[b]} {np.mean(k > 0.5) * 100:.0f} %" for (a, b), k in near.items()))
            for x, k in ((d[0], i), (d[1], j)): x[-1] = x[0]; q = quat(x); Q[k] = q * np.where(q[:1, :, 3:] < 0, -1, 1)
        if c.get('ball'): m['track'] = [round(float(v), 3) for v in ball(two, fps, [[t0 - first, w, h, t1 - first, how, up - first] for t0, w, h, t1, how, up in c['ball']], 0.085, True).ravel()]
    return Q, roots, meta


def save(f, J, Q, roots, meta):
    # Stored: x, y, z of every bone (w is positive and follows from them) in steps as coarse as nobody can see: 0.03 degrees where a whole limb hangs on the joint, 0.06 at forearms, 0.12 at fingers and toes.
    # Per channel the change of the change from frame to frame, zigzag, then split into low and high bytes; gzip likes that
    for m, q in zip(meta, Q):
        if 'room' in m: q *= np.where(q[..., 3:] < 0, -1, 1)   # the same turn; who reads two frames that lie on different sides knows what to do
        b = int(q[..., 3].min(0).argmin()); w = q[:, b, 3]; assert w.min() > (0 if 'room' in m else 0.15), f"{m['g']} {m['name']}: {BONES[b]} turns too far ({w.min():.2f} in frame {w.argmin()})"
        if w.min() < 0.15: print(f"   {m['g']} {m['name']}: {BONES[b]} turned by {np.degrees(2 * np.arccos(w.min())):.0f} degrees in frame {w.argmin()}, stored less finely there")
    q = np.concatenate(Q); rows = np.concatenate([q.reshape(len(q), -1) * QUANT, np.concatenate(roots) * POS], 1); step = np.full(rows.shape[1], 8); step[-3:] = 4
    for b, name in enumerate(BONES): step[b * 4:b * 4 + 3] = 4 if any(k in name for k in ('Pelvis', 'Spine', 'Neck', 'Clavicle', 'UpperArm', 'Thigh', 'Calf')) else 16 if any(k in name for k in ('Thumb', 'Index', 'Mid', 'Toe')) else 8
    step[3:-3:4] = 0; use = step > 0; r = np.round(rows[:, use] / step[use]).astype(np.int32); starts = [m['start'] for m in meta]; dl = np.diff(r, axis=0, prepend=0); dl[starts] = r[starts]; dd = np.diff(dl, axis=0, prepend=0); dd[starts] = dl[starts]; two = [m['start'] + 1 for m in meta if m['frames'] > 1]; dd[two] = dl[two]
    dd = dd.astype(np.int16).astype(np.int32); z = ((dd << 1) ^ (dd >> 31)).astype(np.uint16).T.copy(); body = (z & 255).astype(np.uint8).tobytes() + (z >> 8).astype(np.uint8).tobytes()
    head = json.dumps({'bones': BONES, 'parent': PARENT, 'joints': {g: np.round(J[g], 5).tolist() for g in 'mf'}, 'quant': QUANT, 'pos': POS, 'frames': len(rows), 'channels': rows.shape[1], 'step': step.tolist(), 'clips': meta, 'blink': 0.62}).encode()
    head += b' ' * ((8 - (len(head) + 4) % 8) % 8); os.makedirs(os.path.dirname(f), exist_ok=True); open(f, 'wb').write(gzip.compress(np.uint32(len(head)).tobytes() + head + body, 9, mtime=0))
    print(f'{os.path.basename(f)}: {len(rows)} frames, {len(rows) * 39 * 8 / 1e6:.2f} MB, {os.path.getsize(f) / 1024:.0f} KB download')


if __name__ == '__main__': main()
