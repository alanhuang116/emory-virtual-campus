"""Slab layouts: which marble slab covers which 5 cm cell of a 25.6 × 12.8 m wall that repeats in both directions.

One RGBA8 texel per cell, read by the shader with texelFetch and by bake() below, which must do exactly the same arithmetic:
  R = dx (5 bits, cells from the slab's left edge) | class << 5   (0 white, 1 grey, 2 slate and white, 3 pink; +4 = mirrored)
  G = w - 1 (5 bits) | r2 << 5
  B = dy (4 bits, cells from the slab's bottom edge) | (h - 1) << 4
  A = r1, a random byte
r2 also chooses the bed: a quarter of the white slabs have ochre seams, a third of the pink ones are peach, see kind().
Rows count upward from the building datum. Patterns are stacked: 0 coursed (Callaway), 1 broken range "calico" (Convocation Hall),
2 large panels of one veined bed (Candler Library, trim, columns), 3 long pink pieces (friezes, bands, surrounds), 4 small broken
ashlar of white, blue-grey and pink stones (old wings of the School of Medicine), whose class 2 is light pink, 5 like number 1 in calmer
stones (Dobbs Hall): white, blue-grey and a few cream ones, nothing orange, 6 the mosaic of the Hospital Tower: 61 stones in 9 columns of 38.1 cm and 27 rows
of 19.05 cm that repeat, with cells of 19.05 cm and three periods side by side, each cut from other places. In patterns
2 and 3 a cell is 10 cm, so they repeat every 51.2 × 25.6 m, and the class bits are unused: each has a single kind of stone.
"""
import numpy as np
from noise import smooth

CELL, NX, NY = .05, 512, 256
WHITE, GREY, DARK, PINK, FLOW, GOLD, PEACH, VEIL = 0, 1, 2, 3, 4, 5, 6, 7
PATTERN = [dict(cell=.05, scale=1.0), dict(cell=.05, scale=1.0), dict(cell=.10, scale=.50), dict(cell=.10, scale=.70), dict(cell=.05, scale=1.0), dict(cell=.05, scale=1.0), dict(cell=.1905, scale=1.0, n=(54, 27))]


class Wall:
    def __init__(self, seed, nx=NX, ny=NY):
        self.nx, self.ny = nx, ny; self.r = np.random.default_rng(seed); self.id = -np.ones((ny, nx), np.int32); self.slabs = []; self.bits = {}

    def put(self, x, y, w, h, cls):
        k = len(self.slabs); self.slabs.append((x % self.nx, y % self.ny, w, h, cls))
        for j in range(h): self.id[(y + j) % self.ny, np.arange(x, x + w) % self.nx] = k

    def pack(self):
        o = np.zeros((self.ny, self.nx, 4), np.uint8); self.rows = []
        for k, (x, y, w, h, c) in enumerate(self.slabs):
            r1, r2, m = int(self.r.integers(256)), int(self.r.integers(8)), int(self.r.random() < .38); lo, hi = self.bits.get(k, (0, 8)); r2 = lo + r2 % (hi - lo); self.rows.append((x, y, w - 1, h - 1, c | m << 2 | r2 << 3, r1))
            xs, ys = np.arange(w), np.arange(h); X, Y = np.meshgrid(xs, ys); jx, jy = (x + X) % self.nx, (y + Y) % self.ny
            o[jy, jx, 0] = X | (c | m << 2) << 5; o[jy, jx, 1] = (w - 1) | r2 << 5; o[jy, jx, 2] = Y | (h - 1) << 4; o[jy, jx, 3] = r1
        return o

    def table(self):
        """The same wall as a list, 8 bytes per slab: x u16, y u8, w-1 u8, h-1 u8, class | mirror << 2 | r2 << 3 u8, r1 u8, 0. The browser rebuilds the texture from it."""
        self.pack() if not hasattr(self, 'rows') else None; a = np.zeros(len(self.rows), np.dtype([('x', '<u2'), ('y', 'u1'), ('w', 'u1'), ('h', 'u1'), ('c', 'u1'), ('r', 'u1'), ('_', 'u1')]))
        for k, col in zip('xywhcr', zip(*self.rows)): a[k] = col
        return a


def pick(r, p): return int(r.choice(len(p), p=np.asarray(p) / np.sum(p)))


def split_course(r, total, mean, lo, hi, avoid):
    """Cut a course of `total` cells into lengths lo…hi whose joints stay clear of the joints below."""
    for _ in range(400):
        cuts, x = [], int(r.integers(0, hi)); x0 = x
        while True:
            w = int(np.clip(round(r.lognormal(np.log(mean), .38)), lo, hi)); best = None
            for d in (0, 1, -1, 2, -2, 3):
                if lo <= w + d <= hi and (x + w + d) % total not in avoid: best = w + d; break
            w = best or w
            left = x0 + total - (x + w)
            if left == 0: cuts.append((x, w)); return cuts
            if left < lo:
                if lo <= x0 + total - x <= hi: cuts.append((x, x0 + total - x)); return cuts
                break
            cuts.append((x, w)); x += w
    raise RuntimeError('course does not close')


def coursed(seed=3):
    """Callaway: courses of 25–35 cm right across the wall, some slabs two courses high, white, cream and pale grey, every ninth pale salmon, a few with golden veins."""
    W = Wall(seed); r = W.r; hs = []
    while sum(hs) < NY:
        hs.append(int(r.choice([5, 6, 7], p=[.36, .40, .24])))
        if sum(hs) > NY - 5 and sum(hs) != NY: hs = hs[:-3]
    y = 0; below = set(); last = None
    for k, h in enumerate(hs):
        joints = split_course(r, NX, 9, 4, 18, below); below = set()
        for x, w in joints:
            for d in (-1, 0, 1): below.add((x + d) % NX)
            free = W.id[y % NY, np.arange(x, x + w) % NX] < 0
            if not free.all():
                i = 0
                while i < w:                       # keep what a tall slab of the course below left over
                    if not free[i]: i += 1; continue
                    j = i
                    while j < w and free[j]: j += 1
                    W.put(x + i, y, j - i, h, cls_coursed(r, W, x + i, y)); i = j
                continue
            tall = r.random() < .10 and 5 <= w <= 14 and k + 1 < len(hs) and h + hs[k + 1] <= 13
            W.put(x, y, w, h + hs[k + 1] if tall else h, cls_coursed(r, W, x, y))
        y += h
    return W


def near(W, x, y, cls):
    n = 0
    for dy in (-2, 2, 7):
        for dx in (-3, 3, 9):
            i = W.id[(y + dy) % NY, (x + dx) % NX]
            if i >= 0 and W.slabs[i][4] == cls: n += 1
    return n


def cls_coursed(r, W, x, y):
    c = pick(r, [.535, .265, .08, .12])
    if c in (DARK, PINK) and near(W, x, y, c) >= (2 if c == DARK else 3) and r.random() < .7: c = GREY
    return c


def broken(seed=5, small_p=(.41, .26, .17, .16), large_p=(.47, .29, .165, .075), pinks=3):
    """Carlos Hall, Convocation Hall: random ashlar without courses. Pieces of 20–60 cm, roughly square to twice as long as high, laid wherever
    the lowest gap is; one in ten is pink to orange, mostly the smaller ones, one in six is dark with blue-grey veins (measured on photographs of both). Carlos Hall has
    pink to tan stones on more than a fifth of its walls, see all_walls()."""
    W = Wall(seed); r = W.r; H = np.array([3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14]); P = np.array([.05, .08, .10, .12, .13, .14, .12, .10, .07, .05, .02, .02])
    for y in range(NY):
        while True:
            free = W.id[y] < 0
            if not free.any(): break
            if not free.all():                                                                # start at the left end of a gap
                st = np.flatnonzero(free & ~np.roll(free, 1)); x = int(st[0]); run = 0
                while run < NX and free[(x + run) % NX]: run += 1
            else: x, run = 0, NX
            left = NY - y; h = int(r.choice(H, p=P))
            if 0 < left - h < 3: h = left if left <= 14 else left - 4
            up = 0                                                                             # do not leave a step of a hand's breadth to the neighbour on the left
            while up < 14 and y + up < NY and W.id[y + up, (x - 1) % NX] >= 0: up += 1
            if 0 < abs(up - h) < 4 and 4 <= up <= 14 and (left - up == 0 or left - up >= 4): h = up if r.random() < .75 or up <= 6 else h
            w = int(np.clip(round(r.lognormal(np.log(1.35 * h + 1.2), .34)), 4, 24))
            if run - w < 4: w = run if run <= 26 else run - 5
            small = w * h <= 60; c = pick(r, small_p if small else large_p)
            if c == PINK and near(W, x, y, PINK) >= pinks and r.random() < .7: c = GREY
            W.put(x, y, w, h, c)
    return W


def small(seed=27):
    """Old wings of the School of Medicine: stones 15–50 cm high (mostly 20–35) and 30–120 cm long without through courses; half of them white, a quarter pale grey, the
    rest light pink and, mostly small ones, pink (measured on a rectified photograph), never more than two pink ones side by side."""
    W = Wall(seed); r = W.r; H = np.arange(3, 11); P = np.array([.10, .20, .24, .19, .12, .07, .05, .03])
    for y in range(NY):
        while True:
            free = W.id[y] < 0
            if not free.any(): break
            if not free.all():
                st = np.flatnonzero(free & ~np.roll(free, 1)); x = int(st[0]); run = 0
                while run < NX and free[(x + run) % NX]: run += 1
            else: x, run = 0, NX
            left = NY - y; h = int(r.choice(H, p=P))
            if 0 < left - h < 3: h = left if left <= 10 else left - 4
            up = 0                                                                             # no steps of a finger's breadth to the neighbour on the left
            while up < 10 and y + up < NY and W.id[y + up, (x - 1) % NX] >= 0: up += 1
            if abs(up - h) == 1 and up > 1 and (left - up == 0 or left - up >= 3): h = up
            h = min(h, left); w = int(np.clip(round(r.lognormal(np.log(1.35 * h + 3.2), .36)), 5, 28))
            if run - w < 5: w = run if run <= 28 else run - 6
            c = pick(r, [.40, .28, .14, .18] if w * h <= 40 else [.55, .29, .12, .04])
            if c >= 2 and near(W, x, y, 2) + near(W, x, y, 3) >= 2: c = 0 if r.random() < .75 else 1
            W.put(x, y, w, h, c)
    return W


def panels(seed=9, heights=(9, 13), mean=18, lo=10, hi=26):
    """Panels about 1.8 × 1.1 m (cells of 10 cm) whose joints are hard to see."""
    W = Wall(seed); r = W.r; hs = []
    while sum(hs) < NY:
        hs.append(int(r.integers(heights[0], heights[1] + 1)))
        if NY - sum(hs) < heights[0] and sum(hs) != NY: hs = hs[:-3]
    y = 0; below = set()
    for h in hs:
        js = split_course(r, NX, mean, lo, hi, below); below = {(x + d) % NX for x, _ in js for d in (-2, -1, 0, 1, 2)}
        for x, w in js: W.put(x, y, w, h, 0)
        y += h
    return W


# Hospital Tower: column, row from the top, width, height (in columns and rows), kind: White with dark veins, Light, Grey, Peach, Red
MOSAIC = """1,0,2,3,P 3,0,2,3,W 5,0,1,3,G 6,0,2,3,P 8,0,2,3,G 0,3,2,2,W 2,3,1,2,L 3,3,3,2,L 6,3,1,2,L 7,3,2,2,W 0,5,1,2,L 1,5,2,2,W 3,5,1,2,R 4,5,2,4,G 6,5,1,4,P 7,5,2,2,W 0,7,2,2,P 2,7,1,2,L 3,7,1,4,W
7,7,2,2,P 0,9,1,2,R 1,9,1,2,L 2,9,1,2,P 4,9,2,2,G 6,9,1,2,W 7,9,2,2,R 0,11,2,3,G 2,11,3,3,W 5,11,1,4,P 6,11,2,4,G 8,11,1,3,W 0,14,1,3,W 1,14,2,3,P 3,14,1,3,G 4,14,1,3,L 5,15,2,2,W 7,15,1,2,L 8,14,1,3,G
0,17,1,2,L 1,17,2,2,R 3,17,1,4,P 4,17,1,2,L 5,17,2,2,R 7,17,2,2,W 0,19,1,4,W 1,19,2,4,G 4,19,2,2,W 6,19,1,2,G 7,19,2,2,W 3,21,1,2,L 4,21,2,4,P 6,21,3,2,W 0,23,2,2,W 2,23,2,2,W 6,23,2,4,G 8,23,1,2,W
0,25,1,2,L 1,25,2,2,G 3,25,2,2,W 5,25,1,2,L 8,25,1,2,L"""


def mosaic(seed=61):
    """Squares and oblongs of five stones without through joints; u = 0 is the left edge of the first column, v = 0 the lower edge of the lowest row."""
    W = Wall(seed, 54, 27)
    for k in range(3):
        for s in MOSAIC.split():
            c, r, w, h, q = s.split(','); c, r, w, h = int(c), int(r), int(w), int(h); W.bits[len(W.slabs)] = {'P': (0, 3), 'R': (3, 8)}.get(q, (0, 8)); W.put(c * 2 + 18 * k, 27 - r - h, w * 2, h, {'W': DARK, 'L': WHITE, 'G': GREY}.get(q, PINK))
    return W


def all_walls(): return [coursed(), broken(5, (.36, .22, .16, .26), (.41, .26, .15, .18), 4), panels(), panels(19, (16, 16), 15, 10, 20), small(), broken(), mosaic()]
def all_layouts(): return [w.pack() for w in all_walls()]


def kind(cls, r2, p):
    """Sheet of a slab: class and three random bits. Same rule as bKind() in opaque.glsl.ts."""
    if p == 6: return np.select([cls == PINK, cls == DARK, cls == GREY], [np.where(r2 < 3, PEACH, PINK), np.where(r2 < 4, VEIL, DARK), np.where(r2 < 3, GREY, FLOW)], WHITE)
    if p == 5: return np.where(cls == PINK, np.where(r2 < 3, PEACH, WHITE), np.where((cls == WHITE) & (r2 > 6), GOLD, cls))
    if p == 4: return np.where(cls == 2, PEACH, np.where(cls == GREY, np.where(r2 < 1, DARK, GREY), cls))
    return np.where(p == 2, FLOW, np.where((p == 3) | (cls == PINK), np.where(r2 < (2 if p == 3 else 3), PEACH, PINK), np.where((cls == WHITE) & (r2 > 5), GOLD, cls)))


def slab(c, r1, r2, k, p):
    """Colour of one slab from its sheet; mirrors bSlab() in src/world/buildings/opaque.glsl.ts. A power deepens the stone and its veins together; the tint goes from cool to
    creamy, on pink stone from rose to orange."""
    a = (r1 / 255. - .5)[..., None]; b = (r2 / 7.)[..., None]; k = k[..., None]; amp = np.float32([.55, .80, .45, .60, .80, .40, .50, .60])[k]; g = 2 ** (a * amp * (.8 if p == 0 else .6 if p > 3 else 1.)); pink = (k == PINK) | (k == PEACH)
    grey = (k == GREY) | (k == DARK); f = C(1., 1., 1.)
    if p == 0: f = np.where(k == PINK, C(1.27, 1.32, 1.45), np.where(k == PEACH, C(1.05, .87, .86), f))   # pale salmon beside the white
    if p == 1: f = np.where(pink, C(1.20, 1.17, 1.22), np.where(grey, C(.97, 1., 1.06), C(1.02, 1., 1.05)))
    if p == 6: f = np.select([k == GREY, k == FLOW, k == DARK, k == VEIL, k == PINK, k == PEACH], [C(.62, .625, .625), C(.57, .573, .57), C(1.137, 1.089, 1.01), C(.83, .80, .763), C(.928, .748, .693), C(1.078, .92, .877)], C(1.16, 1.123, 1.058))
    if p == 5: f = np.where(pink, C(.98, 1.03, 1.06), np.where(grey, C(.93, .97, 1.), C(.985, 1., 1.01)))
    if p == 4: f = np.where(k == GREY, np.where((r2 == 1)[..., None], C(.78, .79, .80), C(1.17, 1.165, 1.175)), np.where(k == DARK, 1.04, np.where(k == PINK, C(1.24, 1.05, 1.06), np.where(k == PEACH, C(1.05, .97, 1.0), C(1., 1., 1.02)))))
    return np.clip(c, 1e-4, 1) ** g * f * np.where(pink, mix(C(1.01, .99, .97), C(1.0, .955, .88), b), mix(C(.985, 1., 1.02), C(1.005, .997, .97), b))


def C(*v): return np.float32(v)
def mix(a, b, k): return a + (b - a) * k


def bake(L, sheets, pattern, n=(1024, 2048), sheet_m=1.28, region=None, ss=2):
    NY, NX = L.shape[:2]
    """Render a wall from the layout. region = (u0, v0, width, height) in metres; default the whole period."""
    P = PATTERN[pattern]; cell, scale = P['cell'], P['scale']
    u0, v0, w, h = region or (0, 0, NX * cell, NY * cell); H, W = n[0] * ss, n[1] * ss
    u = u0 + (np.arange(W) + .5) / W * w; v = v0 + (1 - (np.arange(H) + .5) / H) * h
    ci, cj = np.floor(u / cell).astype(int), np.floor(v / cell).astype(int)
    T = L[np.ix_(cj % NY, ci % NX)].astype(np.int32)
    dx, cls, mir = T[..., 0] & 31, (T[..., 0] >> 5) & 3, T[..., 0] >> 7
    sw, r2 = (T[..., 1] & 31) + 1, T[..., 1] >> 5; dy, sh, r1 = T[..., 2] & 15, (T[..., 2] >> 4) + 1, T[..., 3]
    cls = kind(cls, r2, pattern)
    px = (dx + (u / cell - ci)[None, :]) * cell; py = (dy + (v / cell - cj)[:, None]) * cell
    ox, oy = ((r1 * 97 + r2 * 41) % 256) / 256., ((r1 * 57 + r2 * 113) % 256) / 256.
    ang = ((r1 * 13 + r2) & 15) / 15. * 2 - 1; ang = ang * (1., 1., .9, .35, 1., 1., 1.)[pattern]; ca, sa = np.cos(ang), np.sin(ang)   # every slab was cut at its own angle
    qx, qy = px * ca + py * sa, py * ca - px * sa
    su = np.where(mir == 1, -qx, qx) * scale / sheet_m + ox; sv = qy * scale / sheet_m + oy
    m = sheets[0].shape[0]; out = np.zeros((H, W, 3), np.float32)
    lod = max(0, int(np.floor(np.log2(max(1e-6, (w / W) * scale / sheet_m * m)))))
    for c in range(len(sheets)):
        k = cls == c
        if not k.any(): continue
        s = sheets[c]
        for _ in range(lod): s = s.reshape(s.shape[0] // 2, 2, s.shape[1] // 2, 2, 3).mean((1, 3))
        mm = s.shape[0]; fx, fy = (su[k] % 1) * mm - .5, ((1 - sv[k]) % 1) * mm - .5
        x0, y0 = np.floor(fx).astype(int), np.floor(fy).astype(int); tx, ty = (fx - x0)[:, None], (fy - y0)[:, None]
        q = lambda a, b: s[b % mm, a % mm]
        out[k] = (q(x0, y0) * (1 - tx) + q(x0 + 1, y0) * tx) * (1 - ty) + (q(x0, y0 + 1) * (1 - tx) + q(x0 + 1, y0 + 1) * tx) * ty
    out = slab(out, r1, r2, cls, pattern); joint = .005 if pattern in (1, 5) else .0035 if pattern == 6 else .003
    d = np.minimum(np.minimum(px, sw * cell - px), np.minimum(py, sh * cell - py)); fw = w / W
    cov = (np.clip((joint * .5 - d) / fw + .5, 0, 1) * min(1, joint / fw))[..., None]; out = mix(out, C(.50, .455, .385), cov) if pattern in (1, 5) else out * (1 - cov * .35)
    if ss > 1: out = out.reshape(n[0], ss, n[1], ss, 3).mean((1, 3))
    return out.astype(np.float32)


if __name__ == '__main__':
    import sys, cv2
    from marble import sheet, KINDS
    from noise import srgb
    S = [sheet(k, 1024, s)[0] for k, s in KINDS]; Ls = all_layouts()
    for i, (L, m) in enumerate(zip(Ls, (6, 6, 12, 8, 6, 6, 6))):
        im = bake(L, S, i, (900, 1200), region=(3, 2, m, m * .75)); cv2.imwrite(f'{sys.argv[1]}_{i}.png', (srgb(im)[:, :, ::-1] * 255).astype(np.uint8))
        c = kind((L[..., 0] >> 5) & 3, L[..., 1] >> 5, i); print(i, 'share', {k: round(float((c == q).mean()), 3) for q, (k, _) in enumerate(KINDS)}, 'mean', im.mean((0, 1)).round(3))
