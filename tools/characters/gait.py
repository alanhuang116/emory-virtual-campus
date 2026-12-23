"""Walking and running cycles built from measured people instead of played recordings.

Legs, feet and pelvis follow the mean curves of gait_curves.json at any speed; the feet are placed so that a bearing sole rolls over the ground without
sliding, the pelvis moves as the stance leg and gravity make it move, knees follow from both.  Trunk and head get the counter-turn, lean and level gaze of
walking people; the arms are those of a recording, tamed.  One stride = 0 … 1 from the touchdown of the left heel; the right side is half a stride later.
"""
import json, os
import numpy as np
from common import *

CURVES = json.load(open(os.path.join(HERE, 'gait_curves.json'), encoding='utf8'))
K = 720                                   # steps of one stride while it is computed
p01 = np.arange(K) / K
rad = np.radians
RX = lambda a: _rot(a, 0)
RY = lambda a: _rot(a, 1)
RZ = lambda a: _rot(a, 2)


def _rot(a, ax):
    a = np.asarray(a, float); c, s = np.cos(a), np.sin(a); M = np.zeros(a.shape + (3, 3)); i, j = [(1, 2), (2, 0), (0, 1)][ax]; M[..., ax, ax] = 1; M[..., i, i] = M[..., j, j] = c; M[..., i, j] = -s; M[..., j, i] = s; return M


def curve(kind, name, v):
    """One curve at a speed: between the measured speeds linear, a little beyond them carried on."""
    t = CURVES[kind]; s = sorted(float(k) for k in t); i = int(np.clip(np.searchsorted(s, v) - 1, 0, len(s) - 2)); k = (v - s[i]) / (s[i + 1] - s[i]); k = min(k, 1.7 if name == 'knee' else 2.6)
    a, b = (np.array(t[f'{x:g}' if f'{x:g}' in t else str(x)][name]) for x in (s[i], s[i + 1])); c = a + (b - a) * k; return np.interp(p01 * 100, np.arange(101), c)


def low(x, n):
    """Only the first n harmonics."""
    f = np.fft.rfft(x, axis=0); f[n + 1:] = 0; return np.fft.irfft(f, len(x), axis=0)


def smoothstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def unit(v): return v / np.linalg.norm(v, axis=-1, keepdims=True)
def shift(x, by): return np.roll(x, int(round(by * K)), 0)


# speed: seconds for a stride, share of it a foot is on the ground
WALK = {0.6: (1.52, 0.675), 0.8: (1.30, 0.65), 1.0: (1.17, 0.635), 1.3: (1.03, 0.615), 1.65: (0.93, 0.60), 1.95: (0.865, 0.585), 2.2: (0.82, 0.57)}
RUN = {2.2: (0.76, 0.40), 3.0: (0.73, 0.36), 3.5: (0.71, 0.34), 4.2: (0.685, 0.315), 5.2: (0.645, 0.285), 6.2: (0.605, 0.26)}
LIFT = {2.2: 0.40, 2.5: 0.385, 3.5: 0.35, 4.5: 0.32, 6.2: 0.285}   # where the measured runners leave the ground


def tempo(kind, v): t = WALK if kind == 'walk' else RUN; s = sorted(t); return [float(np.interp(v, s, [t[k][i] for k in s])) for i in (0, 1)]


class Rig:
    def __init__(s, g, sole):
        s.g, s.J = g, skeleton(g)[:, :3, 3]; pts, w, base = sole; s.foot = {}
        for side in 'LR':
            f, t = BI[side + ' Foot'], BI[side + ' Toe']; k = w[:, f] + w[:, t] > 0.95; out = np.arctan2((s.J[t] - s.J[f])[0], (s.J[t] - s.J[f])[2]); s.foot[side] = (pts[k] - s.J[f] - [0, base, 0] * np.array(1.0), w[k][:, t:t + 1], out, s.J[t] - s.J[f])
        s.up = {side: s.J[BI[side + ' Foot']][1] for side in 'LR'}
        s.L = {}
        for side in 'LR':
            h, c, f = (s.J[BI[side + ' ' + b]] for b in ('Thigh', 'Calf', 'Foot')); s.L[side] = (c - h, f - c)
    def sole(s, side, F, T):
        """Points of the shoe seen from the ankle. F: turn of the foot, T: turn of the toes (n,3,3)."""
        pts, w, _, j = s.foot[side]; a = np.einsum('nij,pj->npi', F, pts); b = np.einsum('nij,pj->npi', T, pts - j) + np.einsum('nij,j->ni', F, j)[:, None]; return a * (1 - w) + b * w


def build(g, v, rig, arms, style=None):
    """→ relative rotations (K,38,3,3) and pelvis positions (K,3) of one stride, seconds, m/s, share of stance. arms(): the recorded upper body, in phase."""
    o = dict(out=7.0, width=None, sway=None, lean=None, arm=1.0, elbow=0.0, hips=1.0, chest=None, heel=None, high=0.0, bounce=0.85, bounce_run=0.7); o.update(style or {}); kind = 'walk' if v < 2.3 else 'run'; walk = kind == 'walk'; T, stance = tempo(kind, v); stride = v * T; J = rig.J; fast = 0 if walk else np.clip((v - 3) / 3.2, 0, 1)
    lift_ = stance if walk else float(np.interp(v, sorted(LIFT), [LIFT[k] for k in sorted(LIFT)])); warp = np.where(p01 < stance, p01 * lift_ / stance, lift_ + (p01 - stance) * (1 - lift_) / (1 - stance)); c = lambda n: np.interp(warp, np.append(p01, 1), np.append(curve(kind, n, v), curve(kind, n, v)[0]))
    thigh, knee, pitch = c('thigh'), c('knee'), c('foot'); L = np.linalg.norm(rig.L['L'][0]), np.linalg.norm(rig.L['L'][1]); kL = (L[0] + L[1]) / 0.8
    # --- pelvis: turns as measured
    yaw, lst, tilt = low(c('yaw'), 6), low(c('list'), 6), low(c('tilt'), 6); odd = lambda x: (x - shift(x, 0.5)) / 2; even = lambda x: (x + shift(x, 0.5)) / 2; yaw, lst, tilt = odd(yaw) * o['hips'] * (0.8 if walk else 1.15), odd(lst) * o['hips'] * (0.7 if walk else 0.85), even(tilt)
    # --- the foot: pitch of the sole, bend of the toes
    heel = o['heel'] if o['heel'] is not None else (0.8 if walk else 0.5 - 0.38 * fast); ph = np.where(p01 > 0.75, p01 - 1, p01); near = smoothstep(-0.22, -0.02, ph) * (ph < 0.3); pitch = np.where(pitch > 0, pitch * (1 - near * (1 - heel)), pitch)
    flat0, flat1 = (0.10, 0.62 * stance) if walk else (0.07 + 0.02 * (1 - fast), 0.52 * stance); level = smoothstep(flat0 - 0.04, flat0 + 0.02, ph) * (1 - smoothstep(flat1 - 0.10, flat1 + 0.06, ph)); level[ph < 0] = 0; pitch = pitch * (1 - 0.92 * level) if walk else pitch * (1 - 0.85 * level)
    def shoes(pitch):
        most = 34 if walk else 30; bend = np.where((p01 > flat1 - 0.1) & (p01 < 0.95), np.minimum(np.maximum(-pitch, 0), most), 0) * (1 - smoothstep(stance - 0.015, stance + 0.13, p01)) + 9 * smoothstep(0.72, 0.9, p01) * (1 - smoothstep(0.985, 1, p01)) * (1 if walk else 0.5); bend = low(bend, 26); bend = np.maximum(bend, 0)
        feet = {}
        for side in 'LR':
            sg = 1 if side == 'L' else -1; by = 0 if side == 'L' else 0.5; ax = RY(rig.foot[side][2]); foot_yaw = sg * rad(o['out'] - abs(np.degrees(rig.foot[side][2]))); P = shift(pitch, by); B = shift(bend, by)
            F = RY(foot_yaw) @ ax @ RX(-rad(P)) @ ax.T; To = F @ ax @ RX(-rad(B)) @ ax.T; S = rig.sole(side, F, To); feet[side] = (F, To, S)
        # --- one foot (left) in the world: rolls without sliding while it bears
        F, To, S = feet['L']; y = S[..., 1]; n = y.argmin(1); drop = -y.min(1); off = int(round(stance * K)); roll = np.zeros((K, 2))
        for i in range(1, K):
            a, b = n[i - 1], n[i]; d = 0.5 * ((S[i, a] - S[i - 1, a]) + (S[i, b] - S[i - 1, b])); roll[i] = roll[i - 1] - d[[0, 2]]
        return feet, drop, roll, off
    feet, drop, roll, off = shoes(pitch)
    # --- pelvis path: forward at the speed of the walk with the small surge that was measured, up and down as the legs or gravity want it
    phi = knee - thigh; rel = np.stack([L[0] * np.sin(rad(thigh)) - L[1] * np.sin(rad(phi)), -L[0] * np.cos(rad(thigh)) - L[1] * np.cos(rad(phi))], 1)   # ankle seen from the hip: ahead, up
    Pel = RY(-rad(yaw)) @ RZ(rad(lst)) @ RX(rad(tilt)); joint = {side: np.einsum('nij,j->ni', Pel, J[BI[side + ' Thigh']] - J[0]) for side in 'LR'}
    if walk:
        hy = drop - rel[:, 1] - joint['L'][:, 1]; w = np.where(ph >= 0, smoothstep(0, 0.12, ph) * (1 - smoothstep(stance - 0.14, stance - 0.02, ph)), 0); hy = np.where(w > 0, hy, 0); a, wa = hy * w + shift(hy * w, 0.5), w + shift(w, 0.5); yy = a / np.maximum(wa, 1e-6); f = np.fft.rfft(yy); f[1::2] = 0; f[7:] = 0; yy = np.fft.irfft(f, K); yy = yy.max() - (yy.max() - yy) * max(1, o['bounce'] * float(np.interp(v, [0.6, 0.8, 1.3, 1.65, 2.0, 2.2], [0.018, 0.024, 0.036, 0.045, 0.052, 0.056])) / np.ptp(yy))   # down when both feet are on the ground
        fwd = 0.010 * np.cos(4 * np.pi * (p01 - 0.02)) * min(1, v / 1.3)
    else:
        # forces: a bearing leg pushes for `stance`, otherwise the body falls freely
        push = np.zeros(K); k = int(round(stance * K)); push[:k] = np.sin(np.pi * (np.arange(k) + 0.5) / k) ** 1.15; push = push + shift(push, 0.5); acc = 9.81 * (push / push.mean() - 1); acc = shift(acc, -0.0); h = T / K; vel = np.cumsum(acc) * h; vel -= vel.mean(); yy = np.cumsum(vel) * h; yy -= yy.mean(); fwd = even(low(c('fwd'), 6)); yy = yy * o['bounce_run']   # the hip joints rise and fall less than the trunk markers of the measured runners
        hy = drop - rel[:, 1] - joint['L'][:, 1]; sel = (ph > 0.3 * stance) & (ph < 0.75 * stance); yy = yy + np.mean((hy - yy)[sel]) - (0.004 + 0.01 * fast)
    sway = o['sway'] if o['sway'] is not None else (0.022 - 0.006 * np.clip((v - 1) / 1, 0, 1) if walk else 0.006); side_x = sway * np.cos(2 * np.pi * (p01 - (0.31 if walk else 0.17)))
    width = o['width'] if o['width'] is not None else (0.085 if walk else 0.045 - 0.015 * fast)
    path = np.stack([side_x, yy, p01 * stride + fwd], 1); hip = {side: path + joint[side] for side in 'LR'}
    # --- where the foot stands: best fit of the measured leg over the stance
    full = L[0] + L[1]; z0 = hip['L'][0, 2] + rel[0, 0]; span_ = lambda k: np.sqrt(L[0] ** 2 + L[1] ** 2 + 2 * L[0] * L[1] * np.cos(rad(k)))   # distance from hip to ankle with a bent knee
    down = drop[0] - hip['L'][0, 1]; want = span_(knee[0] + (8 if walk else 6)); z0 = hip['L'][0, 2] + np.clip(np.sqrt(max(0.01, want ** 2 - down ** 2)), rel[0, 0] - 0.06, rel[0, 0] + 0.05)   # so far ahead that the knee is as bent as it was measured
    # a leg that would have to be longer than it is pushes the heel up earlier
    def reach(): r = np.stack([drop[:off] - hip['L'][:off, 1], z0 + roll[:off, 1] - hip['L'][:off, 2]], 1); return np.linalg.norm(r, axis=1) / full
    first = reach(); limit = np.minimum(0.9968 if walk else 0.993, span_(knee[:off]) / full + 0.001)   # and bends before the foot leaves the ground
    for _ in range(24):
        ex = np.zeros(K); r = reach(); late = np.arange(off) > (0.45 * off if walk else 0.4 * off); ex[:off] = np.where(late, np.maximum(0, r - limit), 0) * full
        if ex.max() < 1e-3: break
        m_ = K // 4; ex[off:off + m_] = ex[off - 1] * (1 - smoothstep(0, 1, np.arange(m_) / m_)); pitch = pitch - np.degrees(low(ex, 12).clip(0) / 0.17) * 0.8; feet, drop, roll, off = shoes(pitch)
    info = (z0 - hip['L'][0, 2], 0, reach()[0], reach()[off // 2:].max(), first[0], first[off // 2:].max()); W = np.zeros((K, 3)); W[:, 2] = z0 + roll[:, 1]; W[:, 1] = drop; mid = int(0.3 * stance * K); W[:, 0] = roll[:, 0] - roll[mid, 0]
    S = feet['L'][2]; c0 = S[mid].mean(0); W[:, 0] += width / 2 - (c0[0] - 0.0) + 0.0   # the middle of the shoe, not the ankle, stands on the line
    # --- in the air: the measured leg, drawn to where the stance ends and where the next one begins
    free = np.stack([np.zeros(K), hip['L'][:, 1] + rel[:, 1], hip['L'][:, 2] + rel[:, 0]], 1); a, b = off, K; D0 = W[a - 1] - free[a - 1]; D1 = np.array([0, W[0, 1] - free[0, 1], W[0, 2] - free[0, 2]]); h = 1.0 / K; s0 = ((W[a - 1] - W[a - 4]) - (free[a - 1] - free[a - 4])) / 3 * K; s1 = ((W[3] - W[0]) - (free[3] - free[0])) / 3 * K
    s1[1] = -(free[-1, 1] - free[-4, 1]) / 3 * K * 0 + s1[1]; span = (b - a + 1) / K; t = (np.arange(a, b) - (a - 1)) / (b - a + 1); H = lambda t: (2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2); q = H(t); lim = lambda s: np.clip(s, -2.0, 2.0)
    corr = (q[0] if walk else 1 - smoothstep(0, 0.45, t))[:, None] * D0 + (t * np.exp(-(t / 0.11) ** 2))[:, None] * lim(s0) * span + (q[2] if walk else smoothstep(0.62, 1, t))[:, None] * D1 + ((t - 1) * np.exp(-((1 - t) / 0.11) ** 2))[:, None] * lim(s1) * span; A = W.copy(); A[a:b, 1:] = (free[a:b] + corr)[:, 1:]
    xs0, xs1 = W[a - 1, 0], W[0, 0]; out_x = (0.012 if walk else 0.028); A[a:b, 0] = xs0 + (xs1 - xs0) * smoothstep(0, 1, t) + out_x * np.sin(np.pi * t) ** 2
    lift = A[:, 1] - drop; clear = (0.012 + 0.012 * np.clip((v - 1) / 1, 0, 1) if walk else 0.03) + o['high']; sw = np.zeros(K); sw[a:b] = np.sin(np.pi * np.clip((t - 0.05) / 0.9, 0, 1)) ** 1.5; need = np.maximum(0, clear * np.sin(np.pi * t) ** 0.7 - lift[a:b]); A[a:b, 1] += low(np.concatenate([need, np.zeros(off)]), 24)[:b - a].clip(0) if need.max() > 0 else 0; A[a:b, 1] = np.maximum(A[a:b, 1], drop[a:b] + 0.004 * np.sin(np.pi * t))
    ank = {'L': A}; R = A.copy(); R = np.concatenate([A[K // 2:] - [0, 0, stride], A[:K // 2]]) + [0, 0, stride / 2]; Rx = np.concatenate([A[K // 2:, 0], A[:K // 2, 0]]); R[:, 0] = -Rx; ank['R'] = R
    # --- legs from hip to ankle; nobody's knee snaps straight: near full stretch the pelvis gives way
    for _ in range(4):
        over = np.zeros(K)
        for side in 'LR':
            r = ank[side] - hip[side]; d = np.linalg.norm(r, axis=1); over = np.maximum(over, (d - full * (0.9988 if walk else 0.995)) * shift(np.arange(K) < off, 0 if side == 'L' else 0.5))
        if over.max() <= 1e-5: break
        yy_ = low(np.maximum(over, 0), 6); yy_ = np.maximum(yy_, 0) + 0.0; yy_ = (yy_ + shift(yy_, 0.5)) / 2 * 1.35 if walk else np.full(K, over.max() * 0.75); path[:, 1] -= yy_
        for side in 'LR': hip[side] = hip[side] - np.stack([np.zeros(K), yy_, np.zeros(K)], 1)
    for side in 'LR':   # in the air the foot is drawn in instead
        r = ank[side] - hip[side]; d = np.linalg.norm(r, axis=1); lim = full * (0.997 if walk else 0.992); soft = 0.008 if walk else 0.012; dd = np.where(d > lim - soft, lim - soft * np.exp(-np.maximum(0, d - lim + soft) / soft), d); fly = shift(np.arange(K) >= off, 0 if side == 'L' else 0.5); k = np.where(fly, dd / d, 1); ank[side] = hip[side] + r * k[:, None]
    D = np.zeros((K, len(BONES), 3, 3)); kn = {}; miss = 0
    for side in 'LR':
        sg = 1 if side == 'L' else -1; u0, l0 = rig.L[side]; r = ank[side] - hip[side]; d = np.linalg.norm(r, axis=1); miss = max(miss, (d - (L[0] + L[1]) * 0.9985).max()); d = np.minimum(d, (L[0] + L[1]) * 0.9985); e = unit(r); F, To, _ = feet[side]
        fy = sg * rad(o['out']); pole_yaw = 0.35 * fy - 0.45 * rad(shift(yaw, 0)); pole = np.stack([np.sin(pole_yaw), np.zeros(K), np.cos(pole_yaw)], 1); pole = unit(pole - e * (pole * e).sum(1)[:, None]); ca = (L[0] ** 2 + d ** 2 - L[1] ** 2) / (2 * L[0] * d); sa = np.sqrt(np.maximum(0, 1 - ca * ca)); u = e * ca[:, None] + pole * sa[:, None]; kp = hip[side] + u * L[0]; l = unit(ank[side] - kp); axis = unit(np.cross(e, pole)) * -1
        D[:, BI[side + ' Thigh']] = frame(u, axis) @ frame(unit(u0)[None], np.array([[1.0, 0, 0]]))[0].T; D[:, BI[side + ' Calf']] = frame(l, axis) @ frame(unit(l0)[None], np.array([[1.0, 0, 0]]))[0].T; D[:, BI[side + ' Foot']] = F; D[:, BI[side + ' Toe']] = To; kn[side] = 180 - np.degrees(np.arccos(np.clip(((-u) * l).sum(1), -1, 1)))
    D[:, 0] = Pel
    # --- trunk: leans, turns against the legs, the head stays level
    up = arms(); Bm = up['mean']; lean = o['lean'] if o['lean'] is not None else (1.5 + 1.4 * np.clip((v - 0.8) / 1.2, 0, 1) + (2 if g == 'f' else 0) if walk else 6.0 + 4.5 * fast); amp = o['chest'] if o['chest'] is not None else (np.interp(v, [0.6, 1.3, 2.0], [2.5, 4.5, 6.5]) if walk else 10.5 + 2.5 * fast)
    cy = amp * np.cos(2 * np.pi * (p01 - (0.03 if walk else 0.02))); cr = (-1.3 if walk else -2.2) * np.cos(2 * np.pi * (p01 - (0.30 if walk else 0.17))); cp = lean + (0.9 if walk else 2.0) * np.cos(4 * np.pi * (p01 - (0.07 if walk else 0.16)))   # right shoulder forward; to the bearing side; forward
    Ch = RY(rad(cy)) @ RZ(rad(cr)) @ RX(rad(cp)); Hd = RY(rad(0.12 * cy)) @ RZ(rad(0.15 * cr)) @ RX(rad(0.25 * lean + (0.7 if walk else 1.2) * np.cos(4 * np.pi * (p01 - (0.32 if walk else 0.40)))))
    for b, k in (('Spine', 0.25), ('Spine1', 0.6)): D[:, BI[b]] = between(Pel, Ch, k) @ Bm[b]
    D[:, BI['Spine2']] = Ch @ Bm['Spine2']; D[:, BI['Neck']] = between(Ch, Hd, 0.5) @ Bm['Neck']; D[:, BI['Head']] = Hd @ Bm['Head']
    for b in ('Jaw', 'Lid', 'REye', 'LEye'): D[:, BI[b]] = D[:, BI['Head']]
    d = np.zeros_like(D)
    for b, q_ in enumerate(PARENT): d[:, b] = D[:, b] if q_ < 0 else np.swapaxes(D[:, q_], 1, 2) @ D[:, b]
    for b in BONES:
        if b in up['local']: d[:, BI[b]] = up['local'][b]
    hang = o['hang'] if o.get('hang') is not None else (-6 - 2 * np.clip((v - 1.3) / 0.7, 0, 1) if walk else -20 - 5 * fast)
    for side in 'LR':
        c_, a_, f_ = (BI[f'{side} {b}'] for b in ('Clavicle', 'UpperArm', 'Forearm')); Dc = D[:, BI['Spine2']] @ d[:, c_]; Da = Dc @ d[:, a_]; w = Da @ (J[f_] - J[a_]); now = np.degrees(np.arctan2(w[:, 2], -w[:, 1])); mid = (now.max() + now.min()) / 2; Da = RX(-rad(hang - mid)) @ Da; d[:, a_] = np.swapaxes(Dc, 1, 2) @ Da
    root = path - np.stack([np.zeros(K), np.zeros(K), p01 * stride], 1)
    return d, root, {'T': T, 'stance': stance, 'speed': v, 'knee': kn['L'], 'miss': miss, 'hip': yy, 'ank': A, 'drop': drop, 'info': info, 'path': path}


def frame(y, x):
    """Columns: x made square to y, y, z = x × y."""
    x = unit(x - y * (x * y).sum(-1, keepdims=True)); return np.stack([x, y, np.cross(x, y)], -1)
def log_(R):
    c = np.clip((np.trace(R, axis1=-2, axis2=-1) - 1) / 2, -1, 1); a = np.arccos(c); v = np.stack([R[..., 2, 1] - R[..., 1, 2], R[..., 0, 2] - R[..., 2, 0], R[..., 1, 0] - R[..., 0, 1]], -1); s = np.sin(a); return v * np.where(s > 1e-6, a / (2 * np.maximum(s, 1e-6)), 0.5)[..., None]
def exp_(w):
    a = np.linalg.norm(w, axis=-1)[..., None, None]; x, y, z = w[..., 0], w[..., 1], w[..., 2]; o = np.zeros_like(x); K_ = np.stack([np.stack([o, -z, y], -1), np.stack([z, o, -x], -1), np.stack([-y, x, o], -1)], -2); return np.eye(3) + np.where(a > 1e-8, np.sin(a) / np.maximum(a, 1e-8), 1) * K_ + np.where(a > 1e-8, (1 - np.cos(a)) / np.maximum(a * a, 1e-12), 0.5) * K_ @ K_
def between(A, B, k): return A @ exp_(np.asarray(k)[..., None] * log_(np.swapaxes(A, -1, -2) @ B))
def mean_(R): U, _, Vt = np.linalg.svd(R.mean(0)); q = U @ Vt; return q if np.linalg.det(q) > 0 else U @ np.diag([1, 1, -1]) @ Vt


ARM = [f'{s} {b}' for s in 'LR' for b in ('Clavicle', 'UpperArm', 'Forearm', 'Hand', 'Thumb1', 'Thumb2', 'Index1', 'Index2', 'Mid1', 'Mid2')]


def recorded(src):
    """A recording of the library: model-space turns (n,38,3,3) of our bones."""
    a = np.load(os.path.join(WORK, 'anim', src + '.npz')); names = [str(x).replace('Bip01 ', '') for x in a['bones']]; ix = {n: i for i, n in enumerate(names)}; R = a['R'].astype(np.float64); ref = load_mesh('Male_Adult_20' if src[0] == 'm' else 'Female_Adult_08'); rb = {n.replace('Bip01 ', ''): ref['bind'][i][:3, :3] for i, n in enumerate(ref['bones'])}
    turned = lambda n: R[:, ix[n]] @ rb[n].T; D = np.empty((len(R), len(BONES), 3, 3))
    for b in BONES:
        s = b[:2] if b[1:2] == ' ' else ''
        if b.endswith('Mid1') or b.endswith('Mid2'): k = '' if b.endswith('1') else '1'; M = sum(turned(s + f'Finger{f}{k}') for f in (2, 3, 4)) / 3; U, _, Vt = np.linalg.svd(M); D[:, BI[b]] = U @ Vt
        elif b in ('Jaw', 'Lid', 'REye', 'LEye'): D[:, BI[b]] = turned('Head')
        else: D[:, BI[b]] = turned(SOURCE[b])
    return D[:-1]


def upper(src, gauge, swing=1.0, elbow=0.0, open_=0.0, lag=0.03, bones=1.0, elbow_swing=1.0):
    """The upper body of a recorded walk or run, turned so that the left arm is in front when the right heel has landed.  swing: how much of the arms' swing
    is left; elbow: more bend, degrees; open_: arms further from the body; lag: how much later than the legs."""
    D = recorded(src); n = len(D); up = lambda s: np.degrees(np.arctan2(*(D[:, BI[s + ' UpperArm']] @ U0[s])[:, [2, 1]].T * [[1], [-1]])); J = gauge.J; U0 = {s: J[BI[s + ' Forearm']] - J[BI[s + ' UpperArm']] for s in 'LR'}; V0 = {s: J[BI[s + ' Hand']] - J[BI[s + ' Forearm']] for s in 'LR'}
    f = np.fft.fft(up('L') - up('R'))[1]; by = (np.angle(f) / (2 * np.pi)) % 1; t = (p01 - (0.5 + lag) - by) % 1 * n   # cos(2π(t/n) + φ) has its top at t/n = −φ/2π
    i = np.floor(t).astype(int) % n; k = t - np.floor(t); at = lambda R: between(R[i], R[(i + 1) % n], k); out = {'mean': {}, 'local': {}}
    for b in ('Spine', 'Spine1', 'Spine2', 'Neck', 'Head'):
        M = mean_(D[:, BI[b]]); y = np.arctan2(M[0, 2], M[2, 2]); M = RY(-y) @ M; z = np.arctan2(M[1, 0], M[1, 1]); out['mean'][b] = RZ(-z) @ M
    M = out['mean']['Head']; out['mean']['Head'] = RX(np.arcsin(np.clip(M[1, 2], -1, 1))) @ M   # looks straight ahead (the third column is where the face looks)
    for s in 'LR':
        sg = 1 if s == 'L' else -1; par = lambda b: PARENT[BI[b]]; loc = {b: np.swapaxes(D[:, par(b)], 1, 2) @ D[:, BI[b]] for b in ARM if b[0] == s}; q = {b: low(at(loc[b]), 6) for b in loc}
        for b in q: U, _, Vt = np.linalg.svd(q[b]); q[b] = U @ Vt
        for b in q:
            m = mean_(q[b]); g_ = {'Clavicle': min(1, swing), 'UpperArm': swing, 'Forearm': swing * elbow_swing, 'Hand': min(1, swing)}.get(b[2:], bones); q[b] = m @ exp_(g_ * log_(m.T @ q[b]))
        hinge = unit(np.cross(U0[s], V0[s])); q[s + ' Forearm'] = q[s + ' Forearm'] @ exp_(hinge * rad(elbow))
        if open_: C = mean_(q[s + ' Clavicle']); q[s + ' UpperArm'] = C.T @ RZ(sg * rad(open_)) @ C @ q[s + ' UpperArm']
        out['local'].update(q)
    return out


def cycle(g, spec, sole, frames=36):
    """One clip of clips.json with "src": "gait:<m/s>" → relative rotations (frames + 1,38,3,3), pelvis, and what the game has to know about it."""
    rig = Rig(g, sole); arms = dict(spec['arms']); src = arms.pop('src'); curl = rad(arms.pop('curl', 0)); d, root, m = build(g, float(spec['src'][5:]), rig, lambda: upper(src, rig, **arms), spec.get('style')); i = (np.arange(frames + 1) * K // frames) % K
    if curl:   # recorded hands of walkers are stretched flat; real ones hang half closed
        for side, sg in (('L ', 1), ('R ', -1)):
            h, a, b = (rig.J[BI[side + n]] for n in ('Hand', 'Mid1', 'Index1')); y = a - h; y /= np.linalg.norm(y); z = np.cross(y, b - a) * sg; z /= np.linalg.norm(z); x = np.cross(y, z)
            for n, k in (('Index1', 0.55), ('Index2', 0.8), ('Mid1', 0.85), ('Mid2', 1.05), ('Thumb2', 0.3)): d[:, BI[side + n]] = exp_(x * curl * k) @ d[:, BI[side + n]]
    return d[i], root[i], {'speed': m['speed'], 'right': 0.5, 'down': round(m['stance'], 3), 'fps': round(frames / m['T'], 4)}
