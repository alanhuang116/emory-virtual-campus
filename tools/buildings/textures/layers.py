"""All tileable layers of the building material apart from marble. Each function returns (linear albedo, height in metres or a normal
map, size of the tile in metres). Patterned layers are drawn on exact module grids, so bricks and tiles have their true size;
stucco, concrete, granite, gravel, slate and wood start from CC0 scans (see docs/credits/buildings.md).
"neutral" layers are scaled to a mean of 0.5 and get their colour from the material table in src/world/buildings/table.ts.
"""
import glob, os
import numpy as np, cv2
from noise import perlin, worley, fbm, grid, smooth, lin, srgb, blur, normal_from_height

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../.cache/work/bmat/src')
C = lambda *v: np.float32(v)
mix = lambda a, b, k: a + (b - a) * (np.clip(k, 0, 1)[..., None] if np.ndim(k) else k)


def half(a): return a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2, *a.shape[2:]).mean((1, 3))


def crystal(n, seed, px=1.1):
    r = np.random.default_rng(seed); g = blur(r.standard_normal((n, n)).astype(np.float32), px); return g / g.std()


def cavity(h, m_per_px, sigma_m, depth, k):
    """Darkening of hollows: 1 on ridges, 1-k where the surface lies `depth` below its surroundings."""
    return 1 - k * np.clip((blur(h, sigma_m / m_per_px) - h) / depth, 0, 1)


def rnd(i, j, k, seed):
    """One random number per cell of an integer grid."""
    r = np.random.default_rng(seed); t = r.random((64, 64, 8)).astype(np.float32); return t[i % 64, j % 64, k]


# ---------------------------------------------------------------- marble of the gate
def fleck(n=1024, seed=331):
    """Haygood-Hopkins Gate: polished, near-white, with short blue-grey dabs of 2 to 15 cm that fall from the upper right to the lower left, thinly scattered in loose shoals, soft at their
    ends; a few hairlines; hardly any clouds."""
    from marble import bedding, streaks, lines, grain
    S = 2.0; x, y = grid(n); s, t = bedding(x, y, seed, .16, .045, .006, (-1, 1)); g = grain(n, seed + 99)
    shoal = smooth(-.06, .34, fbm(x, y, 3, 3, 4, .6, seed + 60) + .20 * streaks(s, t, 3, 1, 2, seed + 61)); dab = streaks(s, t, 21, 9, 4, seed + 30, .55, 1.15); fine = streaks(s, t, 47, 21, 3, seed + 31, .6, 1.2)
    ink = smooth(.15, .50, dab + .10 * fbm(x, y, 5, 5, 3, .55, seed + 65)) * (.12 + .88 * shoal); small = smooth(.24, .55, fine) * (.2 + .8 * shoal); halo = blur(ink, .009 * n) * 1.7; hair = lines(s, t, 9, 2, seed + 80, .975, .5, 1) * smooth(.05, .4, fbm(x, y, 2, 2, 3, .5, seed + 71))
    cloud = smooth(-.10, .50, fbm(x, y, 4, 4, 5, .60, seed + 20) + .5 * streaks(s, t, 5, 3, 4, seed + 21)); tan = lines(s, t, 7, 3, seed + 90, .95, .6, 2) * smooth(.12, .45, fbm(x, y, 3, 3, 3, .5, seed + 91))
    c = mix(C(.655, .655, .652), C(.500, .520, .570), cloud * .62); c = mix(c, C(.43, .465, .535), np.clip(halo, 0, 1) * .75)
    c = mix(c, C(.215, .245, .315), ink * .82); c = mix(c, C(.30, .33, .39), small * .62); c = mix(c, C(.42, .43, .45), hair * .35); c = mix(c, C(.43, .385, .325), tan * .38); return np.clip(c * (1 + .022 * g[..., None]), .02, 1).astype(np.float32), np.zeros((n, n), np.float32), S


# ---------------------------------------------------------------- clay roof tile
def roof_tile(n=1024, seed=5):
    """One-piece barrel tiles, 24 cm wide and laid 34.3 cm to the weather. u = 0 is the middle of a valley, v = 0 a butt edge."""
    S, cols, rows = 2.4, 10, 7; m = n * 2; x, y = grid(m); u, v = x * cols, y * rows
    wob = .012 * perlin(x * 40, y * 28, 40, 28, seed); j = np.floor(v + wob * 1.2).astype(int); r = lambda k: rnd(i, j, k, seed)
    i = np.floor(u).astype(int); ty = np.clip(v + wob * 1.2 - j, 0, 1); tx = u - i + (r(0) - .5) * .035 + (r(1) - .5) * .03 * (ty - .5)
    q = np.abs(tx - .5) / (.392 - .018 * ty); cover = np.sqrt(np.clip(1 - np.minimum(q, 1) ** 2, 0, 1)); pan = -.010 * np.sqrt(np.clip(1 - np.minimum(np.abs(np.where(tx > .5, tx - 1, tx)) / .125, 1) ** 2, 0, 1))
    h = .052 * cover ** .9 + pan + .017 * (1 - ty) + .003 * (r(2) - .5) + .0006 * fbm(x, y, 60, 60, 3, .6, seed + 3)
    lip = smooth(.030, .0, ty)                                                        # rounded front edge
    h = h - .004 * lip ** 2
    # colour, one firing per tile
    a, b = r(3), r(4); base = mix(C(.505, .228, .192), C(.545, .262, .218), smooth(.45, 1, a)); base = mix(base, C(.455, .198, .165), smooth(.42, .02, a)); base = mix(base, C(.32, .150, .130), (b > .955) * .7); base = mix(base, C(.57, .315, .255), (b < .05) * .6)
    c = base * (1 + .10 * fbm(x, y, 20, 24, 4, .6, seed + 11) + .055 * crystal(m, seed + 1, 1.6))[..., None]
    c = mix(c, C(.20, .13, .105), .32 * smooth(.0, .55, fbm(x, y, 30, 9, 4, .6, seed + 12)) * smooth(.75, .1, ty))      # grime runs toward the butt
    lichen = smooth(.42, .60, fbm(x, y, 28, 28, 4, .62, seed + 20) + .22 * fbm(x, y, 4, 4, 3, .5, seed + 21)); c = mix(c, C(.30, .29, .235), .62 * lichen * (cover > .3))
    shade = np.where(q < 1, .50 + .50 * smooth(1.0, .45, q), .36 + .14 * smooth(.0, .125, .125 - np.abs(np.where(tx > .5, tx - 1, tx))))
    under = 1 - .72 * smooth(.925, .985, ty)                                               # shadow right below the next butt edge
    c = c * (shade * under * (1 - .25 * lip))[..., None]
    return half(c), half(h), S


# ---------------------------------------------------------------- brick, running bond
def brick(n=1024, seed=8):
    """US modular brick: 203.2 mm by 67.7 mm including 9.5 mm joints. 8 bricks by 24 courses."""
    S, cols, rows = 1.6256, 8, 24; m = n * 2; x, y = grid(m); px = S / m
    wx, wy = .0016 * fbm(x, y, 24, 24, 3, .6, seed) / S, .0014 * fbm(x, y, 24, 24, 3, .6, seed + 1) / S
    v = (y + wy) * rows; j = np.floor(v).astype(int); u = (x + wx) * cols + .5 * (j % 2); i = np.floor(u).astype(int); i = i % cols
    w, hh = S / cols, S / rows; X, Y = (u - np.floor(u) - .5) * w, (v - j - .5) * hh; r = lambda k: rnd(i, j, k, seed)
    X = X + (r(5) - .5) * .0025; Y = Y + (r(6) - .5) * .0018 + X * (r(7) - .5) * .012
    qx, qy = np.abs(X) - (w / 2 - .00475) + .003, np.abs(Y) - (hh / 2 - .00475) + .003
    d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - .003 + .0009 * fbm(x, y, 90, 90, 3, .7, seed + 3)    # < 0 inside the brick
    face = smooth(.0008, -.0010, d); g = crystal(m, seed + 4, 1.2); sand = crystal(m, seed + 5, 1.9)
    h = face * (.0065 + .0014 * (r(0) - .5) + .0007 * fbm(x, y, 40, 40, 4, .6, seed + 6) + .00018 * g) + (1 - face) * (.0016 * smooth(.0045, 0, d) + .00035 * sand)
    pit = smooth(.52, .75, fbm(x, y, 70, 70, 3, .7, seed + 7)) * face; h = h - .0012 * pit
    a, b = r(1), r(2); c = mix(C(.255, .098, .062), C(.335, .145, .085), smooth(.55, 1, a)); c = mix(c, C(.165, .070, .050), smooth(.45, 0, a)); c = mix(c, C(.095, .062, .055), (b > .94) * .8)
    c = c * (1 + .16 * fbm(x, y, 16, 32, 4, .6, seed + 8) + .05 * g)[..., None]; c = mix(c, C(.42, .30, .235), .30 * smooth(.25, .7, fbm(x, y, 20, 26, 4, .65, seed + 9)))
    c = c * (1 - .45 * pit - .16 * smooth(-.006, 0, d))[..., None]
    mortar = C(.445, .405, .345) * (1 + .09 * sand + .14 * fbm(x, y, 12, 12, 4, .6, seed + 10))[..., None] * (1 - .30 * smooth(.0035, 0, d))[..., None]
    return half(mix(mortar, c, face)), half(h), S


# ---------------------------------------------------------------- laminated asphalt shingles
def shingle(n=1024, seed=12):
    """Architectural shingles: courses of 14.3 cm, uneven tabs on a second layer. Neutral."""
    S, rows = 2.0, 14; m = n * 2; x, y = grid(m); rg = np.random.default_rng(seed); v = y * rows; j = np.floor(v).astype(int); ty = v - j
    edges = np.zeros((rows, m), np.float32); up = np.zeros((rows, m), np.float32); tone = np.zeros((rows, m), np.float32); xs = (np.arange(m) + .5) / m * S
    for k in range(rows):
        cuts = [0.0]; s = float(rg.uniform(0, .3)); wide = True
        while cuts[-1] < S - .10: cuts.append(cuts[-1] + float(rg.uniform(.10, .26) if wide else rg.uniform(.06, .15))); wide = not wide
        cuts[-1] = S; id_ = np.searchsorted(cuts, (xs - s) % S, side='right') - 1; t = rg.random(len(cuts)); e = np.array(cuts); q = (xs - s) % S
        edges[k] = np.minimum(q - e[id_], e[np.minimum(id_ + 1, len(e) - 1)] - q); up[k] = (id_ % 2 == 0); tone[k] = t[id_]
    g = crystal(m, seed + 1, 1.0); g2 = crystal(m, seed + 2, 1.8); slant = .012 * (ty - .5)
    ix = np.clip(((x + slant / S) % 1 * m).astype(int), 0, m - 1); U, T, E = up[j, ix], tone[j, ix], edges[j, ix]
    h = .0050 * (1 - ty) + .0034 * U * smooth(0, .004, E) + .00030 * g + .00025 * g2 - .0025 * smooth(.025, 0, ty)
    c = .5 * (1 + .24 * (T - .5) + .10 * U * (T - .3) + .17 * g + .12 * g2 + .12 * fbm(x, y, 8, 8, 4, .6, seed + 3))
    c = c * (1 - .32 * smooth(.70, 1.0, ty) * (1 - .6 * U)) * (1 - .55 * smooth(.945, .99, ty)) * (1 - .30 * smooth(.006, 0, E) * (1 - U))
    rgb = c[..., None] * mix(C(1.0, 1.0, 1.0), C(1.05, 1.0, .94), T)
    return half(neutral(rgb)), half(h), S


# ---------------------------------------------------------------- rough granite, random ashlar
def ashlar_cells(N=64, seed=4):
    rg = np.random.default_rng(seed); id_ = -np.ones((N, N), int); B = []
    for y in range(N):
        for x0 in range(N):
            if id_[y, x0] >= 0: continue
            if x0 == 0:                                           # step back to the start of the free run, it may wrap round
                while id_[y, (x0 - 1) % N] < 0 and (x0 - 1) % N != 1: x0 -= 1
            run = 0
            while run < N and id_[y, (x0 + run) % N] < 0: run += 1
            h = int(rg.choice([3, 4, 5, 6, 7], p=[.20, .25, .25, .18, .12])); h = min(h, N - y); h = h if N - y - h == 0 or N - y - h >= 3 else (N - y if N - y <= 7 else h - (3 - (N - y - h)))
            w = int(np.clip(round(rg.lognormal(np.log(1.55 * h + .8), .34)), 3, 13))
            if run - w < 3: w = run if run <= 13 else run - 3
            for a in range(h): id_[y + a, np.arange(x0, x0 + w) % N] = len(B)
            B.append((x0 % N, y, w, h))
    return id_, np.array(B)


def granite_ashlar(n=1024, seed=21):
    """Rock-faced Lithonia gneiss, 15–35 cm high and 15–65 cm long, joints 12 mm."""
    S, N = 3.2, 64; m = n * 2; x, y = grid(m); id_, B = ashlar_cells(N, seed); cell = S / N; rg = np.random.default_rng(seed); R = rg.random((len(B), 10)).astype(np.float32)
    k = id_[np.floor(y * N).astype(int) % N, np.floor(x * N).astype(int) % N]; bx, by, bw, bh = [B[k, a] for a in range(4)]
    X, Y = ((x * N - bx) % N) * cell, (y * N - by) * cell; W, H = bw * cell, bh * cell
    e = .006 + .0035 * fbm(x, y, 40, 40, 3, .6, seed); dx, dy = np.minimum(X, W - X), np.minimum(Y, H - Y); d = np.minimum(dx, dy) - e; rr = .018
    d = np.where((dx < rr + .006) & (dy < rr + .006), rr - np.hypot(rr + .006 - dx, rr + .006 - dy) + (.006 - e), d); face = smooth(0, .003, d)
    f1, f2, cid = worley(x * 34 + .7 * perlin(x * 20, y * 20, 20, 20, seed + 2), y * 34 + .7 * perlin(x * 20, y * 20, 20, 20, seed + 3), 34, 34, seed)
    chip = (cid - .5) * .010 + .010 * ((X / W - .5) * (R[k, 0] - .5) + (Y / H - .5) * (R[k, 1] - .5)) * 2 + .007 * fbm(x, y, 14, 14, 5, .62, seed + 5)
    h = face * (.012 + .020 * (1 - np.exp(-np.maximum(d, 0) / .030)) + blur(chip, 3.0) * smooth(0, .03, d)) + (1 - face) * .004
    s = 1.0 * x + 2 * y + .35 * fbm(x, y, 3, 3, 4, .55, seed + 6) + R[k, 2] * 3; t = 2 * x - y; band = perlin(s * 16 + .0 * t, t * 3, 1 << 12, 1 << 12, seed + 7) + .6 * perlin(s * 34, t * 5, 1 << 12, 1 << 12, seed + 8)
    g = crystal(m, seed + 1, 1.0); g2 = crystal(m, seed + 9, 2.0)
    c = mix(C(.47, .46, .435), C(.33, .33, .325), smooth(-.1, .75, band) * .7) * (1 + .26 * (R[k, 3] - .5))[..., None]; c = mix(c, C(.44, .36, .265), .55 * smooth(.62, 1, R[k, 4]) * (.4 + .6 * smooth(-.3, .5, fbm(x, y, 8, 8, 4, .6, seed + 10))))
    c = c * (1 + .13 * g + .08 * g2)[..., None]; c = mix(c, C(.14, .14, .14), .55 * smooth(1.4, 2.2, g2 + .5 * g))
    c = c * cavity(h, S / m, .012, .006, .35)[..., None]
    mortar = C(.40, .385, .35) * (1 + .08 * g)[..., None]
    return half(mix(mortar, c, face) * (1 - .40 * smooth(.010, .0, np.abs(d)) * (d < .002))[..., None]), half(h), S


# ---------------------------------------------------------------- limestone, honed and brushed
def limestone(n=1024, seed=31):
    """Light beige shell limestone: even colour, thin darker seams, small shell fragments."""
    S = 1.6; m = n * 2; x, y = grid(m); g = crystal(m, seed, 1.0); g2 = crystal(m, seed + 1, 2.4); warp = .25 * fbm(x, y, 3, 3, 4, .5, seed + 2)
    bed = perlin(x * 2 + warp, y * 18 + 2 * warp, 2, 18, seed + 3) + .6 * perlin(x * 5 + warp, y * 46 + 2 * warp, 5, 46, seed + 4); cloud = fbm(x, y, 5, 7, 5, .58, seed + 5)
    f1, f2, cid = worley(x * 90, y * 150, 90, 150, seed); shell = smooth(.34, .12, f1) * (cid > .62); dark = smooth(.30, .1, f1) * (cid < .16)
    c = C(.565, .480, .370) * (1 + .055 * bed + .10 * cloud + .030 * g + .035 * g2)[..., None]; c = mix(c, C(.67, .60, .49), .42 * shell); c = mix(c, C(.38, .31, .235), .42 * dark)
    seam = smooth(.035, .0, np.abs(perlin(x * 3 + warp * 3, y * 9 + warp * 5, 3, 9, seed + 6))) * smooth(.1, .5, fbm(x, y, 4, 4, 3, .5, seed + 7)); c = mix(c, C(.40, .32, .24), .30 * seam)
    h = .00035 * fbm(x, y, 3, 120, 3, .6, seed + 8) - .0004 * dark + .00010 * g - .0003 * seam
    return half(c), half(h), S


# ---------------------------------------------------------------- CC0 scans
def load(name, *keys):
    for k in keys:
        f = [p for p in sorted(glob.glob(f'{SRC}/{name}/*')) if k.lower() in os.path.basename(p).lower()]
        if f: return cv2.imread(f[0])[:, :, ::-1].astype(np.float32) / 255
    raise FileNotFoundError(f'{name} {keys}')


def neutral(c, sat=1.0):
    """Scale to a mean of 0.5 in every channel, keeping (part of) the hue variation."""
    c = c / c.reshape(-1, 3).mean(0) * .5; l = c.mean(2, keepdims=True); return l + (c - l) * sat


def flatten(c, sigma, k):
    """Take out part of the large tonal drift, which would make the repeat visible."""
    b = np.dstack([blur(c[..., i], sigma) for i in range(3)]); return c * (c.reshape(-1, 3).mean(0) / b) ** k


def fit(a, n): return cv2.resize(a, (n, n), interpolation=cv2.INTER_AREA)


def scan(name, n, S, *, crop=None, rot=False, sat=.6, k=.6, contrast=1.0, relief=1.0):
    c = lin(load(name, 'color', 'diff')); nm = load(name, 'normalgl', 'nor'); nm = nm * 2 - 1
    if crop: c, nm = c[crop], nm[crop]
    if rot: c = np.rot90(c).copy(); nm = np.rot90(nm).copy(); nm = np.dstack([-nm[..., 1], nm[..., 0], nm[..., 2]])
    c, nm = fit(c, n), fit(nm, n); c = neutral(flatten(c, n / 7, k), sat); c = np.clip(.5 * (c / .5) ** contrast, .01, 1); nm[..., :2] *= relief
    return neutral(c), nm / np.linalg.norm(nm, axis=2, keepdims=True), S


def stucco(n=1024):
    """Fine sand-finish stucco; soft clouds added so that a plain wall does not look like plastic."""
    c, nm, S = scan('white_stucco', n, 1.6, sat=.5, k=.7, contrast=1.6, relief=1.3); x, y = grid(n)
    return neutral(c * (1 + .05 * fbm(x, y, 3, 3, 5, .6, 77) + .03 * fbm(x, y, 14, 14, 4, .6, 78))[..., None]), nm, S


def concrete_smooth(n=1024):
    a = scan('Concrete034', n, 2.4, crop=np.s_[:, :1024], k=.85, contrast=.8, relief=.45)
    # the scan is 2 : 1; half of it is used and its two cut edges are blended with a shifted copy
    c, nm = a[0], a[1]; w = smooth(0, .16, np.minimum(grid(n)[0], 1 - grid(n)[0]))[..., None]; c2, n2 = np.roll(c, (n // 3, n // 2), (0, 1)), np.roll(nm, (n // 3, n // 2), (0, 1))
    c, nm = c * w + c2 * (1 - w), nm * w + n2 * (1 - w); x, y = grid(n); hole = smooth(.62, .8, fbm(x, y, 60, 60, 3, .7, 91))
    return neutral(c * (1 - .35 * hole)[..., None]), nm / np.linalg.norm(nm, axis=2, keepdims=True), 2.4


def concrete_boards(n=1024): return scan('Concrete044A', n, 2.4, sat=.35, k=.35, contrast=.9, relief=1.4)
def granite(n=1024):
    """Crystals only: patches as large as a hand would show the repeat on every flight of steps."""
    c, nm, S = scan('Granite002A', n, .9, sat=.8, k=1, relief=.5); return neutral(flatten(c, n / 34, .92)), nm, S
def gravel(n=1024): return scan('Gravel040', n, 1.6, sat=.7, k=.8, relief=1.0)
def wood(n=1024): return scan('Wood060', n, 1.2, rot=True, sat=.8, k=.6, contrast=.9, relief=.4)


def slate(n=1024):
    """Real slates (CC0 scan), each with its own shade: grey, a little green or plum as on the older halls."""
    c, nm, S = scan('grey_roof_tiles_02', n, 2.2, sat=.9, k=.5, contrast=1.05, relief=1.2); return c, nm, S


LAYERS = [('limestone', limestone), ('granite', granite), ('stucco', stucco), ('concrete_smooth', concrete_smooth), ('concrete_boards', concrete_boards),
          ('brick', brick), ('wood', wood), ('fleck', fleck), ('shingle', shingle), ('slate', slate), ('gravel', gravel), ('granite_ashlar', granite_ashlar)]


def normal(h, S): return h if h.ndim == 3 else normal_from_height(h, S / h.shape[0])


def lit(c, nm, sun=(-.45, .55, .70)):
    s = np.float32(sun); s /= np.linalg.norm(s); return c * (np.clip((nm * s).sum(2), 0, None) * 1.05 + .25)[..., None]


if __name__ == '__main__':
    import sys, time
    names = sys.argv[2:] or [k for k, _ in LAYERS]; out = []
    for k, f in LAYERS:
        if k not in names: continue
        t = time.time(); c, h, S = f(1024); nm = normal(h, S); im = (srgb(lit(c, nm))[:, :, ::-1] * 255).astype(np.uint8); cv2.imwrite(f'{sys.argv[1]}_{k}.png', im)
        print(f'{k:16s} {S} m  mean {c.reshape(-1, 3).mean(0).round(3)}  max {c.max():.2f}  slope {np.abs(nm[..., :2]).mean():.3f}  {time.time() - t:.1f} s'); out.append(cv2.resize(im, (640, 640), interpolation=cv2.INTER_AREA))
    while len(out) % 4: out.append(out[0] * 0)
    cv2.imwrite(f'{sys.argv[1]}_all.jpg', np.vstack([np.hstack(out[i:i + 4]) for i in range(0, len(out), 4)]), [1, 90])
