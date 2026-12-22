"""Eyeglasses fitted to a head: two rims, bridge and temples as swept tubes. The library's own pair is a narrow 2000s shape."""
import numpy as np

STYLES = {  # lens half width, half height, squareness, rim width, rim depth (m)
    'round': (0.0243, 0.0226, 2.15, 0.0021, 0.0026), 'rect': (0.0272, 0.0194, 3.4, 0.0026, 0.0033), 'wire': (0.0252, 0.0214, 2.6, 0.0012, 0.0012)}


def sweep(path, a, b, up, closed):
    """Rectangular tube (width a along the in-plane normal, depth b along `up`) following a path. Hard edges: four separate strips."""
    n = len(path); tan = np.roll(path, -1, 0) - np.roll(path, 1, 0)
    if not closed: tan[0] = path[1] - path[0]; tan[-1] = path[-1] - path[-2]
    tan /= np.linalg.norm(tan, axis=1)[:, None]; side = np.cross(tan, up); side /= np.linalg.norm(side, axis=1)[:, None]; dep = np.cross(side, tan)
    c = [path + side * sx * a / 2 + dep * sy * b / 2 for sx, sy in ((1, 1), (1, -1), (-1, -1), (-1, 1))]; nr = [side, -dep, -side, dep]; V, N, T = [], [], []; m = n if closed else n - 1
    for k in range(4):
        o = sum(len(v) for v in V); V.append(np.concatenate([c[k], c[(k + 1) % 4]])); N.append(np.concatenate([nr[k], nr[k]]))
        for i in range(m): j = (i + 1) % n; T += [(o + i, o + n + i, o + j), (o + j, o + n + i, o + n + j)]
    return np.concatenate(V), np.concatenate(N), np.array(T)


def glasses(style, eyeL, eyeR, head, skin):
    """eyeL/eyeR: eye joints, head: all head vertices (n,3), skin: 1 where they are bare, 0 where hair is. Returns positions, normals, triangles."""
    w, h, p, rw, rd = STYLES[style]; e = 0.5 * (eyeL + eyeR); ipd = abs(eyeL[0] - eyeR[0]) / 2; cx = max(ipd + 0.0022, w + 0.0085); cy = e[1] - 0.0025; seg = 26
    t = np.arange(seg) / seg * 2 * np.pi; ex = 2 / p; ring = np.stack([np.sign(np.cos(t)) * np.abs(np.cos(t)) ** ex * w, np.sign(np.sin(t)) * np.abs(np.sin(t)) ** ex * h], 1); ring[:, 1] += np.where(ring[:, 1] < 0, -0.0008, 0)
    def surf(x, y, r=0.006): k = (np.hypot(head[:, 0] - x, head[:, 1] - y) < r) & (head[:, 2] > e[2] - 0.02); return head[k, 2].max() if k.any() else -9
    pts = np.concatenate([ring + [s * cx, cy] for s in (1, -1)]); wrap = 0.10; z = np.array([surf(x, y) for x, y in pts]) + wrap * np.abs(pts[:, 0]); front = z.max() + 0.0025 + rd / 2
    at = lambda q: np.stack([q[:, 0], q[:, 1], front - wrap * np.abs(q[:, 0])], 1); Z = np.array([0, 0, 1.0]); parts = []
    for s in (1, -1): parts.append(sweep(at(ring + [s * cx, cy]), rw, rd, Z, True))
    bx = cx - w + 0.0006; u = np.linspace(-1, 1, 7); parts.append(sweep(at(np.stack([u * bx, cy + 0.0045 + 0.0028 * (1 - u ** 2)], 1)), rw * 0.95, rd * 0.9, Z, False))
    # how wide the head is where the temples run: bare skin between the eyes and the ears; under hair they simply go straight back and vanish in it
    k = (np.abs(head[:, 1] - e[1]) < 0.012) & (head[:, 2] < e[2] - 0.026) & (head[:, 2] > e[2] - 0.060); b = k & (skin > 0.5); hx = cx + w + rw * 0.4; hw = np.clip(np.abs(head[b, 0]).max() if b.sum() > 2 else hx + 0.006, hx + 0.002, hx + 0.013)
    ear = e[2] - 0.083
    for s in (1, -1):
        # a short end piece carries the hinge outwards; from there the temples run back, opening a little until they touch the head
        hz = front - wrap * hx; y0 = cy + h * 0.45; ex_ = max(hx + 0.0035, min(hw - 0.002, hx + 0.0075))
        path = np.array([[hx - 0.002, y0, hz], [ex_ - 0.0024, y0 + 0.0002, hz - 0.0016], [ex_, y0 + 0.0003, hz - 0.0070], [max(hw + 0.0006, ex_), y0 + 0.0005, hz - 0.040], [hw + 0.0015, y0, ear + 0.012], [hw + 0.001, y0 - 0.004, ear - 0.004], [hw - 0.001, y0 - 0.024, ear - 0.018]]) * [s, 1, 1]
        parts.append(sweep(path, max(rw * 1.3, 0.0016) if style != 'wire' else 0.0014, rw * 0.7, np.array([s, 0, 0.0]), False))
    P, N, T, o = [], [], [], 0
    for v, n, tr in parts:
        f = np.cross(v[tr[:, 1]] - v[tr[:, 0]], v[tr[:, 2]] - v[tr[:, 0]]); flip = (f * n[tr[:, 0]]).sum(1) < 0; tr = tr.copy(); tr[flip] = tr[flip][:, [0, 2, 1]]
        P.append(v); N.append(n); T.append(tr + o); o += len(v)
    return np.concatenate(P), np.concatenate(N), np.concatenate(T)
