"""What people do together, on top of the recordings: a loop that closes, hands that hold each other, hands that carry weight on the ground, a ball that goes from one to the other.

A recording never fits another body exactly.  Feet are put right by build_anim.plant(); here the hands get to where they were: two who danced together hold each other's hands, whoever leaned
on the floor leans on it, and the ball is where the hands are that threw and caught it.  Arrays: D turns in model axes (f, bones, 3, 3), d the same relative to the parent, root (f, 3), J rest joints.
"""
import numpy as np
from common import *

unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
T = lambda R: np.swapaxes(R, -1, -2)
dot = lambda a, b: (a * b).sum(-1)


def spin(k, a):
    """Turns about the axes k (f, 3) by the angles a (f)."""
    k = np.broadcast_to(k, np.shape(a) + (3,)); o = np.zeros(np.shape(a)); K = np.stack([o, -k[..., 2], k[..., 1], k[..., 2], o, -k[..., 0], -k[..., 1], k[..., 0], o], -1).reshape(np.shape(a) + (3, 3)); return np.eye(3) + np.sin(a)[..., None, None] * K + (1 - np.cos(a))[..., None, None] * K @ K


def arc(u, v, share=1.0, most=np.pi):
    """The shortest turn from the direction u to v, or a share of it, at most so many radians."""
    u, v = unit(u), unit(v); a = np.arccos(np.clip(dot(u, v), -1, 1)); return spin(unit(np.cross(u, v)), np.minimum(a * share, most))


def between(A, B, w):
    """Turns on the way from A to B."""
    R = T(A) @ B; a = np.arccos(np.clip((np.trace(R, axis1=-2, axis2=-1) - 1) / 2, -1, 1)); k = unit(np.stack([R[..., 2, 1] - R[..., 1, 2], R[..., 0, 2] - R[..., 2, 0], R[..., 1, 0] - R[..., 0, 1]], -1)); return A @ spin(k, a * w)


def even(v, sigma, ring=False):
    """Averaged with its neighbours in time (frames)."""
    n = int(np.ceil(3 * sigma)); k = np.exp(-0.5 * (np.arange(-n, n + 1) / max(1e-6, sigma)) ** 2); k /= k.sum(); w = v.reshape(len(v), -1); w = np.concatenate([w[-n - 1:-1], w, w[1:n + 1]]) if ring else np.pad(w, ((n, n), (0, 0)), 'edge'); return np.stack([np.convolve(c, k, 'valid') for c in w.T], 1).reshape(v.shape)


def fk(d, root, J):
    D = np.empty_like(d); P = np.empty(d.shape[:2] + (3,))
    for b, p in enumerate(PARENT):
        if p < 0: D[:, b] = d[:, b]; P[:, b] = root
        else: D[:, b] = D[:, p] @ d[:, b]; P[:, b] = P[:, p] + D[:, p] @ (J[b] - J[p])
    return D, P


def local(D):
    d = D.copy()
    for b, p in enumerate(PARENT):
        if p >= 0: d[:, b] = T(D[:, p]) @ D[:, b]
    return d


def shut(D, root, i, j, f):
    """Frames i … j as a ring: the last f of them pass over into those before i, so that the last one is the first one again."""
    assert i >= f and j < len(D), f'a loop from {i} to {j} with {f} frames to close it does not fit into {len(D)}'; w = ss(0, f, np.arange(1, f + 1)); D1, r1 = D[i:j + 1].copy(), root[i:j + 1].copy(); D1[-f:] = between(D[j - f + 1:j + 1], D[i - f + 1:i + 1], w[:, None]); r1[-f:] = root[j - f + 1:j + 1] * (1 - w[:, None]) + root[i - f + 1:i + 1] * w[:, None]; D1[-1], r1[-1] = D1[0], r1[0]; return D1, r1


def round_trip(D, root, f, play=12):
    """A recording that ends the way it began: the first and the last frame that fit each other best, and the little that is still missing spread over the last f frames."""
    n = len(D); X = np.concatenate([D[:, [BI[b] for b in ('Pelvis', 'Spine2', 'Head', 'L UpperArm', 'R UpperArm', 'L Forearm', 'R Forearm', 'L Thigh', 'R Thigh', 'L Calf', 'R Calf')]].reshape(n, -1), root * 3], 1); X = np.concatenate([X, np.gradient(X, axis=0) * 5], 1); c, i, j = min((float(np.square(X[i] - X[j]).sum()), i, j) for i in range(1, play) for j in range(n - 1 - play, n - 1)); D, root = D[i:j + 1].copy(), root[i:j + 1].copy()
    w = ss(0, f, np.arange(1, f + 1)); D[-f:] = between(D[-f:], D[-f:] @ (T(D[-1]) @ D[0]), w[:, None]); root[-f:] += (root[0] - root[-1]) * w[:, None]; D[-1], root[-1] = D[0], root[0]; print(f'   a ring from frame {i} to {j} of {n}, {np.sqrt(c):.2f} apart'); return D, root


def raise_head(D, degrees):
    """The marker on the head sat askew: eyes so many degrees higher."""
    a = -np.radians(degrees) * np.ones(len(D)); X = np.array([1.0, 0, 0])
    for b, k in (('Neck', 0.4), ('Head', 1), ('Jaw', 1), ('Lid', 1), ('REye', 1), ('LEye', 1)): D[:, BI[b]] = D[:, BI[b]] @ spin(X, a * k)
    return D


def nape(D, most=62, share=0.45):
    """A neck bends in seven places, ours in two.  A recording puts nearly all of it into the lower one, and more than any neck can do: the throat of whoever looks up from the floor was drawn out like that of a swan.
    So the head is turned against the chest by `most` degrees at the very most, gently approached, and the neck has its share of that."""
    b = [BI[k] for k in ('Head', 'Jaw', 'Lid', 'REye', 'LEye')]; C, own = D[:, BI['Spine2']], T(D[:, b[:1]]) @ D[:, b]; H = T(C) @ D[:, b[0]]
    w = np.stack([H[:, 2, 1] - H[:, 1, 2], H[:, 0, 2] - H[:, 2, 0], H[:, 1, 0] - H[:, 0, 1]], 1); s = np.linalg.norm(w, axis=1); a = np.arctan2(s, np.trace(H, axis1=1, axis2=2) - 1); w = w / (s[:, None] + 1e-9); q = np.radians(most) * np.tanh(a / np.radians(most)); o = np.zeros(len(D)); K = np.stack([o, -w[:, 2], w[:, 1], w[:, 2], o, -w[:, 0], -w[:, 1], w[:, 0], o], 1).reshape(-1, 3, 3); by = lambda q: np.eye(3) + np.sin(q)[:, None, None] * K + (1 - np.cos(q))[:, None, None] * K @ K
    D[:, BI['Neck']] = C @ by(q * share); D[:, b] = (C @ by(q))[:, None] @ own; return D


LIMB = {'arm': ('UpperArm', 'Forearm', 'Hand'), 'leg': ('Thigh', 'Calf', 'Foot')}


def reach(d, root, J, s, kind, W, end=None, keep=1.0):
    """The hand (wrist) or foot (ankle) of side s goes to W (f, 3); elbow or knee stay as near to where they were as they can. `end`: turn of the hand in the world, else as it was."""
    D, P = fk(d, root, J); a, f, h = [BI[f'{s} {n}'] for n in LIMB[kind]]; S, E, H = P[:, a], P[:, f], P[:, h]; l1, l2 = np.linalg.norm(J[f] - J[a]), np.linalg.norm(J[h] - J[f]); u, v = unit(E - S), unit(H - E); n = np.cross(u, v); weak = np.linalg.norm(n, axis=1) < 0.03
    if weak.any(): n[weak] = np.median(n[~weak], 0) if (~weak).any() else D[weak, a] @ np.array([1.0, 0, 0])
    n = unit(n); q = np.clip(np.linalg.norm(W - S, axis=1), abs(l1 - l2) + 0.02, (l1 + l2) * 0.9985); bend = np.pi - np.arccos(np.clip((l1 * l1 + l2 * l2 - q * q) / (2 * l1 * l2), -1, 1)); now = np.arctan2(dot(np.cross(u, v), n), dot(u, v)); R1 = spin(n, bend - now); H1 = E + (R1 @ (H - E)[..., None])[..., 0]; R2 = arc(H1 - S, W - S); Da, Df = R2 @ D[:, a], R2 @ R1 @ D[:, f]
    Dh = end if end is not None else between(R2 @ R1 @ D[:, h], D[:, h], keep * np.ones(len(d))); p = PARENT[a]; d = d.copy(); d[:, a] = T(D[:, p]) @ Da; d[:, f] = T(Da) @ Df; d[:, h] = T(Df) @ Dh; return d


def palms(J, s):
    """Where a thing is held, seen from the hand: point on the palm and axes across it, along the fingers and out of it (poses.ts: palm)."""
    h, m, i = [J[BI[f'{s} {b}']] for b in ('Hand', 'Mid1', 'Index1')]; y = unit(m - h); z = unit(np.cross(y, i - m) * (1 if s == 'L' else -1)); return (m - h) * 0.85 + z * 0.028, np.stack([np.cross(y, z), y, z], 1)


def palm(D, P, J, s):
    o, A = palms(J, s); h = BI[f'{s} Hand']; return P[:, h] + D[:, h] @ o, D[:, h] @ A


def fingers(d, J, s, first, second, thumb):
    """Fingers bent by these angles (f)."""
    _, A = palms(J, s); x, y, z = A.T; k = np.cross(y, z); t = unit(np.cross(unit(J[BI[f'{s} Thumb2']] - J[BI[f'{s} Thumb1']]), z)); d[:, BI[f'{s} Index1']] = spin(k, first); d[:, BI[f'{s} Index2']] = spin(k, second); d[:, BI[f'{s} Mid1']] = spin(k, first + 0.08); d[:, BI[f'{s} Mid2']] = spin(k, second + 0.06); d[:, BI[f'{s} Thumb1']] = spin(t, thumb); d[:, BI[f'{s} Thumb2']] = spin(t, thumb * 0.8); return d


# ---- two who hold hands ----------------------------------------------------------------------------------------------------------------------------
class Floor:
    """Somebody on the floor of the room they were recorded in: from a clip's own axes to those of the room and back."""
    def __init__(self, path, room, n):
        """path: x, z, heading for every frame, or None."""
        w = np.zeros((n, 3)) if path is None else path; a = np.radians(room[2]); c, s = np.cos(a), np.sin(a); self.yaw = w[:, 2] + a; self.at = np.stack([w[:, 0] * c + w[:, 1] * s + room[0], np.zeros(n), -w[:, 0] * s + w[:, 1] * c + room[1]], 1); c, s, o, z = np.cos(self.yaw), np.sin(self.yaw), np.zeros(n), np.ones(n); self.Y = np.stack([c, o, s, o, z, o, -s, o, c], -1).reshape(n, 3, 3)
    def out(self, p): return (self.Y @ p[..., None])[..., 0] + self.at
    def back(self, p): return (T(self.Y) @ (p - self.at)[..., None])[..., 0]


HEAD, NECK, KEEP = (0.05, 0.13), -0.15, 0.18   # the core of a head above its joint, how far down the neck goes, and how far from both two joined hands pass (m): hair, and half a hand


def past(X, held, heads, arms, ring, keep=KEEP):
    """The way X (f, 3) of two joined hands or of one, led past the heads.  Those who were recorded are of other sizes: a hand that went over a head there would go through it here.  Over it or beside it, whichever asks for less, gently before and after, and
    no farther than the arms are long.  heads: [(joint, up)], arms: [(shoulder, length)]."""
    n = len(X) - ring; X, e = X.copy(), np.zeros((n, 3))
    def off(x, H, up, low): q = H + up * np.clip(dot(x - H, up), low, HEAD[1])[:, None]; r = np.linalg.norm(x - q, axis=1); return r - keep, (x - q) / (r[:, None] + 1e-9)
    hit = np.nonzero((np.min([off(X[:n], H[:n], up[:n], HEAD[0])[0] for H, up in heads], 0) < 0) & (held[:n] > 0.3))[0]
    for run in np.split(hit, np.nonzero(np.diff(hit) > 9)[0] + 1) if len(hit) else []:
        f = np.arange(run[0] - 14, run[-1] + 15); f = f % n if ring else f[(f >= 0) & (f < n)]; m = len(f); far = np.abs((f[:, None] - run + n // 2) % n - n // 2).min(1); on = (far < 6) & (held[f] > 0.3); best = None
        Z = np.zeros((m + 2, m)); i = np.arange(m); Z[i, i] = Z[i + 2, i] = 1; Z[i + 1, i] = -2; B = np.kron(np.eye(3), np.eye(m) + 10 * Z.T @ Z); most = [np.maximum(L, np.linalg.norm(X[f] - S[f], axis=1)) for S, L in arms]
        for lift in (0, 0.25):   # from where it is, and from above
            w = heads[1][1][f] * lift * np.exp(-far ** 2 / 12)[:, None]
            for _ in range(60):
                A, b, x = B.copy(), np.zeros(3 * m), X[f] + w
                for N, g, k in [(N, dot(N, w) - g, on * (g < 0) * 4e4) for g, N in (off(x, H[f], up[f], NECK) for H, up in heads)] + [(u, dot(u, w) - (r - L), on * (r > L) * 1.5e3) for u, r, L in ((unit(x - S[f]), np.linalg.norm(x - S[f], axis=1), L) for (S, _), L in zip(arms, most))]:
                    for c in range(3):
                        b[c * m + i] += k * N[:, c] * g
                        for q in range(3): A[c * m + i, q * m + i] += k * N[:, c] * N[:, q]
                w = w + 0.6 * (np.linalg.solve(A, b).reshape(3, m).T - w)
            cost = (w ** 2).sum() + 10 * ((Z @ w) ** 2).sum() + 50 * sum((np.minimum(off(X[f] + w, H[f], up[f], NECK)[0], 0) ** 2 * on).sum() for H, up in heads)
            if best is None or cost < best[0] - 1e-3: best = cost, w
        X[f] += best[1]
    if ring: X[-1] = X[0]
    return X


def shrug(d, root, J, s, W):
    """Whoever reaches as far as they can lifts the shoulder too."""
    D, P = fk(d, root, J); a, f, h, c = [BI[f'{s} {n}'] for n in ('UpperArm', 'Forearm', 'Hand', 'Clavicle')]; L = np.linalg.norm(J[f] - J[a]) + np.linalg.norm(J[h] - J[f]); go = W - P[:, a]; r = np.linalg.norm(go, axis=1); d = d.copy()
    x = r - 0.95 * L; x = 0.06 * np.tanh(np.maximum(x, 0) ** 2 / (np.abs(x) + 0.01) / 0.06); d[:, c] = T(D[:, PARENT[c]]) @ arc(P[:, a] - P[:, c], P[:, a] - P[:, c] + go * (x / r)[:, None]) @ D[:, c]; return d


def out_of_hair(d, two, ring):
    """What `hold` leaves: hands that hold nothing, and arms, go round the heads as well.  A hand may lie on the hair; an elbow turns about the line from shoulder to wrist until upper arm and forearm are clear."""
    n = len(d[0]); Z = [fk(d[who], *two[who][1:3]) for who in (0, 1)]; heads = [(F.out(P[:, BI['Head']]), (F.Y @ D[:, BI['Head']])[..., 1]) for (D, P), (_, _, _, F) in zip(Z, two)]; turns = np.radians(np.arange(-75, 76, 5))
    def bare(p, own): return np.min([np.linalg.norm(p - H - up * np.clip(dot(p - H, up), *HEAD)[..., None], axis=-1) + (0.03 if k == own else 0) for k, (H, up) in enumerate(heads)], 0)
    for who in (0, 1):
        _, root, J, F = two[who]
        for s in 'LR':
            a, f, h = [BI[f'{s} {b}'] for b in ('UpperArm', 'Forearm', 'Hand')]; L = np.linalg.norm(J[f] - J[a]) + np.linalg.norm(J[h] - J[f]); D, P = fk(d[who], root, J); c, _ = palm(D, P, J, s); c = F.out(c); go = past(c, np.ones(n), heads, [(F.out(P[:, a]), L + 0.07)], ring, 0.145) - c
            if np.abs(go).max() > 1e-4: W = P[:, h] + F.back(c + go) - F.back(c); d[who] = reach(shrug(d[who], root, J, s, W), root, J, s, 'arm', W, end=D[:, h]); D, P = fk(d[who], root, J)
            S, E, H = [F.out(P[:, b]) for b in (a, f, h)]; k = unit(H - S); room = np.array([np.min([bare(S + (B - S) * t, who) for t in (0.6, 0.8, 1)] + [bare(B + (H - B) * t, who) for t in (0.2, 0.4, 0.6, 0.8)], 0) for B in (S + (spin(k, np.full(n, x)) @ (E - S)[..., None])[..., 0] for x in turns)]); now = room[len(turns) // 2]
            if now.min() > 0.15: continue
            cost = np.maximum(0.16 - room, 0) * 40 + np.abs(turns)[:, None] * 0.35; x = turns[np.argmin(cost, 0)] * (now < 0.16); u = np.where(np.abs(x) > 0, 1.0, 0.0)
            wide = np.array([x[np.arange(i - 2, i + 3) % n][np.argmax(np.abs(x[np.arange(i - 2, i + 3) % n]))] if u[np.arange(i - 2, i + 3) % n].any() else 0 for i in range(n)]); x = even(wide, 1.6, ring); x[-1] = x[0] if ring else x[-1]
            R = spin((T(F.Y) @ k[..., None])[..., 0], x); p = PARENT[a]; Da, Df = R @ D[:, a], R @ D[:, f]; d[who] = d[who].copy(); d[who][:, a] = T(D[:, p]) @ Da; d[who][:, f] = T(Da) @ Df; d[who][:, h] = T(Df) @ D[:, h]
    return d


def hold(two, near, ring):
    """two: [(d, root, J, Floor)] of a pair, near[(i, j)] (f): how surely hand i of the first (0 left, 1 right) holds hand j of the second. Returns both d.  The hands meet half way, palm on palm, never inside a head, and the fingers close."""
    d = [t[0].copy() for t in two]; n = len(d[0]); w = {k: v.copy() for k, v in near.items()}
    for k in w:   # a hand holds one other hand
        for q in w:
            if q != k and (q[0] == k[0]) != (q[1] == k[1]): w[k] = np.where(near[q] > near[k], w[k] * (1 - near[q]), w[k])
    grip = [np.zeros((n, 2)), np.zeros((n, 2))]
    for _ in range(2):
        for (i, j), k in w.items():
            if k.max() < 0.02: continue
            X = []
            for who, side in ((0, i), (1, j)): dd, root, J, F = d[who], *two[who][1:]; D, P = fk(dd, root, J); c, A = palm(D, P, J, 'LR'[side]); X.append((F.out(c), F.Y @ A, F, D, P, J, root))
            mid = 0.5 * (X[0][0] + X[1][0]); z = unit(X[0][1][..., 2] - X[1][1][..., 2]); arm = lambda J, s: sum(np.linalg.norm(J[BI[f'{s} {b}']] - J[BI[f'{s} {a}']]) for a, b in (('UpperArm', 'Forearm'), ('Forearm', 'Hand'))) + 0.85 * np.linalg.norm(palms(J, s)[0])
            aside = past(mid, k, [(F.out(P[:, BI['Head']]), (F.Y @ D[:, BI['Head']])[..., 1]) for _, _, F, D, P, _, _ in X], [(F.out(P[:, BI[f"{'LR'[side]} UpperArm"]]), arm(J, 'LR'[side])) for (_, _, F, _, P, J, _), side in zip(X, (i, j))], ring) - mid
            for who, side, sg in ((0, i, 1), (1, j, -1)):
                c, A, F, D, P, J, root = X[who]; s = 'LR'[side]; R = arc(A[..., 2], z * sg, k, 0.9); Dh = T(F.Y) @ (R @ F.Y @ D[:, BI[f'{s} Hand']]); o, _ = palms(J, s); goal = F.back(c + (mid - c) * k[:, None] + aside * np.minimum(1, 2.5 * k)[:, None]) - Dh @ o; d[who] = reach(shrug(d[who], root, J, s, goal), root, J, s, 'arm', goal, end=Dh); grip[who][:, side] = np.maximum(grip[who][:, side], k)
    d = out_of_hair(d, two, ring)
    for who in (0, 1):
        for side in (0, 1): k = grip[who][:, side]; fingers(d[who], two[who][2], 'LR'[side], 0.22 + 0.34 * k, 0.34 + 0.42 * k, 0.12 + 0.3 * k)
    return d


# ---- hands on the ground ---------------------------------------------------------------------------------------------------------------------------
WRIST = 0.072       # the wrist above the ground when the palm lies flat on it


def lean(d, root, J, shoes, feet, hands, stretch, fps):
    """Somebody who carries weight on hands and feet.  feet, hands: {'L': (place of the ankle or wrist (f, 3), 0 … 1 how surely it stands on the ground, for feet also how surely the whole sole does)}, stretch: {'L': how far the arm was stretched, 1 straight}, shoes: {'L': points of the shoe and how much of each belongs to the toes}.
    Every shoe gets to the ground as it is turned, sole or instep; the back bends a little more or less until the shoulders are as far from the hands as they were, then the arms do the rest."""
    n = len(d); root = root.copy(); low = {}
    def lowest(D, s): f, t = BI[f'{s} Foot'], BI[f'{s} Toe']; p, w = shoes[s]; a = np.einsum('fij,nj->fni', D[:, f], p - J[f])[..., 1]; b = np.einsum('fij,nj->fni', D[:, t], p - J[t])[..., 1] + np.einsum('fij,j->fi', D[:, f], J[t] - J[f])[:, None, 1]; return (a * (1 - w) + b * w).min(1)
    D, P = fk(d, root, J); Y = np.array([0, 1.0, 0]); d = d.copy()
    for s in 'LR': f, t, k = BI[f'{s} Foot'], BI[f'{s} Toe'], feet[s][2]; d[:, f] = T(D[:, PARENT[f]]) @ arc(D[:, f] @ Y, np.broadcast_to(Y, (n, 3)), k) @ D[:, f]; d[:, t] = between(d[:, t], np.broadcast_to(np.eye(3), (n, 3, 3)), k)
    D, P = fk(d, root, J); y = np.minimum(*[P[:, BI[f'{s} Foot'], 1] + lowest(D, s) for s in 'LR']); up = (root[:, 1] > root[:, 1].max() - 0.12) & (feet['L'][1] > 0.9) & (feet['R'][1] > 0.9); root[:, 1] -= np.median(y[up]) if up.any() else y.min()
    for last in (False, False, True):
        D, P = fk(d, root, J); goal, more = {}, np.zeros(n)
        for s in 'LR': f, h = BI[f'{s} Foot'], BI[f'{s} Thigh']; H, k, _ = feet[s]; q = np.stack([H[:, 0], -lowest(D, s), H[:, 2]], 1); goal[s] = P[:, f] + (q - P[:, f]) * k[:, None]; v = goal[s] - P[:, h]; far = np.linalg.norm(v, axis=1) - 0.997 * (np.linalg.norm(J[BI[f'{s} Calf']] - J[h]) + np.linalg.norm(J[f] - J[BI[f'{s} Calf']])); more = np.maximum(more, np.maximum(0, far) / np.maximum(0.35, -v[:, 1] / np.linalg.norm(v, axis=1)))
        if not last: root[:, 1] -= even(more, fps * 0.12)
    for s in 'LR': goal[s] = even(goal[s], 1.2); d = reach(d, root, J, s, 'leg', goal[s])
    hands = {s: (h * [1, 0, 1] + [0, WRIST, 0], k) for s, (h, k) in hands.items()}
    L = {s: np.linalg.norm(J[BI[f'{s} Forearm']] - J[BI[f'{s} UpperArm']]) + np.linalg.norm(J[BI[f'{s} Hand']] - J[BI[f'{s} Forearm']]) for s in 'LR'}; back = [BI[b] for b in ('Spine', 'Spine1', 'Spine2')]; total = np.zeros(n); d0 = d.copy(); w = np.maximum(hands['L'][1], hands['R'][1])
    def bent(a):
        q = d0.copy()
        for b in back: q[:, b] = spin(np.array([1.0, 0, 0]), a / 3) @ d0[:, b]
        return q
    def off(a):
        D, P = fk(bent(a), root, J); e = sum(hands[s][1] * (np.linalg.norm(hands[s][0] - P[:, BI[f'{s} UpperArm']], axis=1) - stretch[s] * L[s]) for s in 'LR'); return e / (hands['L'][1] + hands['R'][1] + 1e-6)
    A = np.radians(np.arange(-30, 31, 2.0)); E = np.stack([off(np.full(n, a)) for a in A]); cost = np.abs(E) + 0.03 * np.abs(A)[:, None]; total = A[cost.argmin(0)] * ss(0, 0.5, w); total = even(total, fps * 0.16); d = bent(total)
    for s in 'LR':
        H, k = hands[s]; D, P = fk(d, root, J); h = BI[f'{s} Hand']; _, A_ = palms(J, s); z = (D[:, h] @ A_)[..., 2]; R = arc(z, np.broadcast_to([0, -1.0, 0], z.shape), k * ss(1.2, 0.8, np.arccos(np.clip(-z[:, 1], -1, 1)))); goal = P[:, h] + (H - P[:, h]) * k[:, None]; d = reach(d, root, J, s, 'arm', goal, end=R @ D[:, h]); k2 = 1 - k * 0.85; fingers(d, J, s, 0.22 * k2, 0.34 * k2, 0.12 * k2)
    return d, root, total


# ---- a ball ----------------------------------------------------------------------------------------------------------------------------------------
G = 9.81


def ball(two, fps, plan, radius, ring):
    """The way of a ball between two people, in the axes of the room: (f, 7) place, long axis, whose it is (0 the first, 1 the second, between: in the air).
    plan: [seconds, who (0/1), hand ('L', 'R', 'B' both), seconds, 'catch' | 'drop', seconds it is picked up]: thrown, by whom, caught or touched, and lifted from the grass if it fell."""
    n = len(two[0][0]); t = np.arange(n) / fps; total = (n - 1) / fps; H = {}
    for who, (d, root, J, F) in enumerate(two):
        D, P = fk(d, root, J)
        for s in 'LR': c, A = palm(D, P, J, s); H[who, s] = (F.out(c + A[..., 2] * radius * 0.94), F.Y @ A)
    at = lambda v, q: np.stack([np.interp(q % total if ring else q, t, c) for c in v.T], -1)
    def held(who, q, hand):
        (l, A), (r, B) = H[who, 'L'], H[who, 'R']; pl, pr = at(l, q), at(r, q); apart = np.linalg.norm(pl - pr, axis=-1); both = np.ones_like(apart) if hand == 'B' else ss(0.34, 0.14, apart); one = pl if hand == 'L' else pr; X = at((A if hand == 'L' else B)[..., 0], q); Y = at(A[..., 0] - B[..., 0], q); mid = 0.5 * (pl + pr); return one + (mid - one) * both[..., None], unit(X * (1 - both[..., None]) + np.where(dot(X, Y) < 0, -1, 1)[..., None] * Y * 0.5 * both[..., None])
    out = np.zeros((n, 7)); done = np.zeros(n, bool); plan = sorted(plan); N = len(plan)
    for k, (t0, who, hand, t1, how, up) in enumerate(plan):
        last = plan[k - 1]; since = last[5] if last[4] == 'drop' else last[3]; since -= total if k == 0 and ring else 0; into = 1 - who
        i = np.nonzero(((t - since) % total if ring else t - since) <= t0 - since)[0]; p, x = held(who, t[i], hand); out[i] = np.concatenate([p, x, np.full((len(i), 1), who)], 1); done[i] = True   # in the hands
        p0, x0 = held(who, np.array([t0]), hand); nxt = plan[(k + 1) % N][2]; p1, x1 = held(into, np.array([t1]), 'B' if how == 'drop' else nxt); p0, p1 = p0[0], p1[0]; T1 = t1 - t0; v = (p1 - p0) / T1 + np.array([0, G * T1 / 2, 0]); u = (t - t0) % total if ring else t - t0; i = np.nonzero((u > 0) & (u < T1))[0]; q = u[i][:, None]; p = p0 + v * q - np.array([0, G / 2, 0]) * q * q; f = q[:, 0] / T1; vel = unit(v - np.array([0, G, 0]) * q); out[i] = np.concatenate([p, vel, (who + (into - who) * f)[:, None]], 1); done[i] = True
        if how == 'drop':   # it slips through the fingers, falls, jumps once or twice and lies there until it is lifted
            p2, _ = held(into, np.array([up]), nxt); p2 = p2[0]; T2 = up - t1; i = np.nonzero((u >= T1) & (u < T1 + T2))[0]; q = u[i] - T1; y = np.zeros(len(i)); h, s0 = p1[1], 0.0; low = radius * 0.98; fall = np.sqrt(2 * max(0.01, h - low) / G); vy = 0.0; a = q; y = np.where(a < fall, h - G / 2 * a * a, low); s0 = fall; vy = G * fall * 0.42
            while vy > 0.35: hop = 2 * vy / G; b = a - s0; y = np.where((b >= 0) & (b < hop), low + vy * b - G / 2 * b * b, y); s0 += hop; vy *= 0.42
            m = ss(0, min(T2 * 0.9, s0 + 0.25), q); m = 1 - (1 - np.clip(q / min(T2 * 0.92, s0 + 0.3), 0, 1)) ** 2; p = p1 + (p2 - p1) * m[:, None]; p[:, 1] = np.maximum(y, low); lift = ss(T2 - 0.12, T2, q); p[:, 1] += (p2[1] - low) * lift; turn = 5.5 * (1 - m); x = np.stack([np.cos(turn), 0.55 * np.sin(turn * 2) * (1 - m), np.sin(turn)], 1); out[i] = np.concatenate([p, unit(x), np.full((len(i), 1), into)], 1); done[i] = True
    assert done.all(), f'nobody has the ball at {t[~done][:8].round(2)}'; return out
