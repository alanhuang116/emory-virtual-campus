"""Hair painter: draws single hairs that follow a flow field over a mesh, straight into its UV charts, or into flat cards.
Colour, height and coverage come out at working resolution; `finish` turns the height into a normal map and shades the gaps."""
import numpy as np, numba as nb

@nb.njit(fastmath=True, cache=True)
def _seg(img, hgt, cov, x0, y0, x1, y1, hw, a, r, g, b, h0, h1, first):
    """One straight piece of a hair, soft edges, laid over what is there. Thin hairs count by the area they cover."""
    H, W = hgt.shape; dx, dy = x1 - x0, y1 - y0; l2 = dx * dx + dy * dy + 1e-9; R = hw + .75; amp = a * min(1.0, 2 * hw + .15)
    ia, ib = max(int(np.floor(min(x0, x1) - R)), 0), min(int(np.ceil(max(x0, x1) + R)), W - 1); ja, jb = max(int(np.floor(min(y0, y1) - R)), 0), min(int(np.ceil(max(y0, y1) + R)), H - 1)
    for j in range(ja, jb + 1):
        for i in range(ia, ib + 1):
            px, py = i + .5 - x0, j + .5 - y0; t = (px * dx + py * dy) / l2
            if t < 0:
                if not first: continue
                t = 0.0
            if t > 1: continue
            ex, ey = px - dx * t, py - dy * t; d = np.sqrt(ex * ex + ey * ey); c = R - d
            if c <= 0: continue
            c = min(c, 1.0) * amp; k = 1 - c; img[j, i, 0] = img[j, i, 0] * k + r * c; img[j, i, 1] = img[j, i, 1] * k + g * c; img[j, i, 2] = img[j, i, 2] * k + b * c; hgt[j, i] = hgt[j, i] * k + (h0 + (h1 - h0) * t) * c; cov[j, i] = cov[j, i] * k + c

@nb.njit(fastmath=True, cache=True)
def _ramp(stops, cols, n, t):
    """Colour along a hair: n stops with linear blends."""
    if t <= stops[0]: return cols[0, 0], cols[0, 1], cols[0, 2]
    for i in range(1, n):
        if t <= stops[i]: k = (t - stops[i - 1]) / max(stops[i] - stops[i - 1], 1e-6); return cols[i - 1, 0] + (cols[i, 0] - cols[i - 1, 0]) * k, cols[i - 1, 1] + (cols[i, 1] - cols[i - 1, 1]) * k, cols[i - 1, 2] + (cols[i, 2] - cols[i - 1, 2]) * k
    return cols[n - 1, 0], cols[n - 1, 1], cols[n - 1, 2]

@nb.njit(fastmath=True, cache=True)
def _bary(V, F, f, p):
    a, b, c = V[F[f, 0]], V[F[f, 1]], V[F[f, 2]]; u = b - a; v = c - a; w = p - a; uu = (u * u).sum(); uv = (u * v).sum(); vv = (v * v).sum(); wu = (w * u).sum(); wv = (w * v).sum(); d = uu * vv - uv * uv + 1e-12; s = (wu * vv - wv * uv) / d; t = (wv * uu - wu * uv) / d; return 1 - s - t, s, t

@nb.njit(fastmath=True, cache=True)
def hairs_on_mesh(img, hgt, cov, V, F, NB, UV, FLOW, order, face, pos, length, width, bias, lift, kind, stops, cols, nstop, tint, alpha, step):
    """Walks every hair over the surface. V mm, UV px per face corner, NB neighbour face across the edge opposite to corner k, FLOW unit vector per vertex, bias sideways lean per hair."""
    for q in order:
        f = face[q]; p = pos[q].copy(); L = length[q]; n = max(2, int(L / step)); ds = L / n; k = kind[q]; have = False; ux = uy = 0.0; first = True
        for i in range(n + 1):
            b0, b1, b2 = _bary(V, F, f, p); jumps = 0; seam = False
            while min(b0, b1, b2) < -1e-4 and jumps < 5:
                e = 0 if (b0 <= b1 and b0 <= b2) else (1 if b1 <= b2 else 2); g = NB[f, e]
                if g < 0: break
                # is the chart cut along this edge? compare the UV of the two shared corners
                cut = True
                for s in range(3):
                    for r in range(3):
                        if F[g, s] == F[f, r] and r != e:
                            if abs(UV[g, s, 0] - UV[f, r, 0]) + abs(UV[g, s, 1] - UV[f, r, 1]) < .01: cut = False
                seam = seam or cut; f = g; b0, b1, b2 = _bary(V, F, f, p); jumps += 1
            b0 = min(max(b0, 0.0), 1.0); b1 = min(max(b1, 0.0), 1.0); b2 = min(max(b2, 0.0), 1.0); s = b0 + b1 + b2; b0 /= s; b1 /= s; b2 /= s
            p = V[F[f, 0]] * b0 + V[F[f, 1]] * b1 + V[F[f, 2]] * b2
            x = UV[f, 0, 0] * b0 + UV[f, 1, 0] * b1 + UV[f, 2, 0] * b2; y = UV[f, 0, 1] * b0 + UV[f, 1, 1] * b1 + UV[f, 2, 1] * b2; t = i / n
            if have and not seam and abs(x - ux) + abs(y - uy) < 40:
                r, g_, b = _ramp(stops[k], cols[k], nstop[k], t); w = width[q] * (1.0 if t < .55 else 1.0 - (t - .55) / .45 * .8); tt = tint[q]
                _seg(img, hgt, cov, ux, uy, x, y, w, alpha[q] * min(1.0, .35 + 2.2 * t), r * tt[0], g_ * tt[1], b * tt[2], lift[q] * (t - 1.0 / n), lift[q] * t, first); first = False
            ux, uy = x, y; have = True
            d = FLOW[F[f, 0]] * b0 + FLOW[F[f, 1]] * b1 + FLOW[F[f, 2]] * b2; e1 = V[F[f, 1]] - V[F[f, 0]]; e2 = V[F[f, 2]] - V[F[f, 0]]; nn = np.cross(e1, e2); nn = nn / (np.sqrt((nn * nn).sum()) + 1e-12); sd = np.cross(nn, d); d = d + sd * bias[q, 0] + sd * bias[q, 1] * t; d = d - nn * (d * nn).sum(); d = d / (np.sqrt((d * d).sum()) + 1e-12); p = p + d * ds

@nb.njit(fastmath=True, cache=True)
def hairs_on_card(img, hgt, cov, order, path, width, kind, stops, cols, nstop, tint, alpha, lift):
    """Flat hairs: path = (hair, point, xy) in pixels."""
    m = path.shape[1]
    for q in order:
        k = kind[q]; tt = tint[q]
        for i in range(1, m):
            t = i / (m - 1); r, g, b = _ramp(stops[k], cols[k], nstop[k], t); w = width[q] * (1.0 if t < .5 else 1.0 - (t - .5) / .5 * .8); _seg(img, hgt, cov, path[q, i - 1, 0], path[q, i - 1, 1], path[q, i, 0], path[q, i, 1], w, alpha[q], r * tt[0], g * tt[1], b * tt[2], lift[q] * (t - 1.0 / m), lift[q] * t, i == 1)

@nb.njit(parallel=True, cache=True)
def raster(size, UV, attr):
    """Interpolates per-corner values over the charts: returns (size, size, k) and the face index (-1 outside)."""
    k = attr.shape[2]; out = np.zeros((size, size, k), np.float32); idx = -np.ones((size, size), np.int32)
    for f in range(UV.shape[0]):
        a, b, c = UV[f]; d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-9: continue
        x0, x1 = max(int(min(a[0], b[0], c[0]) - 1), 0), min(int(max(a[0], b[0], c[0]) + 1), size - 1); y0, y1 = max(int(min(a[1], b[1], c[1]) - 1), 0), min(int(max(a[1], b[1], c[1]) + 1), size - 1)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px, py = x + .5 - a[0], y + .5 - a[1]; s = (px * (c[1] - a[1]) - (c[0] - a[0]) * py) / d; t = ((b[0] - a[0]) * py - px * (b[1] - a[1])) / d; e = -.02 if idx[y, x] < 0 else 0.0
                if s >= e and t >= e and s + t <= 1 - e:
                    idx[y, x] = f
                    for i in range(k): out[y, x, i] = attr[f, 0, i] * (1 - s - t) + attr[f, 1, i] * s + attr[f, 2, i] * t
    return out, idx

def neighbours(f):
    """Face across the edge opposite to each corner."""
    d = {}; n = -np.ones((len(f), 3), int)
    for i, t in enumerate(f):
        for k in range(3): e = tuple(sorted((t[(k + 1) % 3], t[(k + 2) % 3]))); d.setdefault(e, []).append((i, k))
    for l in d.values():
        if len(l) == 2: (a, i), (b, j) = l; n[a, i] = b; n[b, j] = a
    return n

def noise3(p, scale, seed=0):
    """Smooth value noise in space, about -1…1; p in mm, scale in mm."""
    q = p / scale + seed * 17.17; i = np.floor(q).astype(np.int64); f = q - i; f = f * f * (3 - 2 * f); o = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                n = ((i[:, 0] + dx) * 374761393 + (i[:, 1] + dy) * 668265263 + (i[:, 2] + dz) * 2147483647 + seed * 144665) & 0xffffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; h = ((n ^ (n >> 16)) & 0xffff) / 32767.5 - 1; o = o + h * (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
    return o

def dilate(img, mask, steps):
    """Bleeds colours over chart borders so that small mips stay clean."""
    from scipy.ndimage import distance_transform_edt
    d, i = distance_transform_edt(~mask, return_indices=True); g = d <= steps; out = img.copy(); out[g] = img[i[0][g], i[1][g]]; return out

def normals(h, mm_per_px, strength=1.0, blur=.6):
    """Tangent-space normal map from a height map in mm (x along u, y along v)."""
    from scipy.ndimage import gaussian_filter
    g = gaussian_filter(h, blur) * strength / mm_per_px; gx = np.gradient(g, axis=1); gy = np.gradient(g, axis=0); n = np.stack([-gx, -gy, np.ones_like(g)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)

def half(a): return a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2, *a.shape[2:]).mean((1, 3))
def srgb(c): c = np.clip(c, 0, 1); return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
def linear(c): c = np.asarray(c, float); return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
