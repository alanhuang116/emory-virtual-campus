"""Cox Bridge: Asbury Circle in front of Cox Hall, a brick plaza over the ravine. Way 224613291. x along the deck from the south-east end, y toward the ravine (south-west), deck top at -2.20.

MEASURED in the lidar of 2018: deck height, coping of the balustrade (1.10 above the deck, its middle at y = 5.70), south-east planter, the bank. From pictures of August 2025: the edge toward Cox Hall.
SEEN on photographs (.cache/ref/centre/coxhall 015, 018, 019, 027): octagonal planters, granite base wall, cast star panels 2 - 6 - 6 - 2, dark granite piers with lamp posts.
PAVING from photograph 015, laid flat on the computer (a brick is 0.102 m wide there): a band of pale slabs 0.23 m wide between two rows of bricks set crosswise; toward Cox Hall a herringbone whose bricks lie
along and across the deck, toward the balustrade bricks in straight rows along the deck. Evergreen shrub and yellow pansies in the planters. GUESSED: the row of bricks where deck and plaza meet.
GUESSED: the arch side below the cornice, after Hornbostel's sister bridges of 1915-1920 (nobody publishes a picture of it); see the notes.
Everything north-east of the line NE (sunken court, its wall with coping and railing, canopy, ramp, steps) belongs to Cox Hall."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _bridges import *
import shapely
from shapely.geometry import Polygon, box as rect

Z = -2.20                                                     # the plaza
B, W, S0 = 2.87, .92, -7.45                                   # one panel, one pier, start of the first panel (at the planter); panels 2 - 6 - 6 - 2
PIERS = [S0 + 2 * B, S0 + 8 * B + W, S0 + 14 * B + 2 * W]; END = S0 + 16 * B + 3 * W; CEN = PIERS[1] + W / 2
Y, YI, YO = 5.70, 5.38, 6.02                                  # middle, inner and outer face of the base wall
NE = lambda s: -5.626 - .00887 * s                            # edge toward the sunken court of Cox Hall, rebuilt for August 2025 parallel to the hall (line agreed with its modeller: campus (64.74, 163.17) to (80.31, 142.01))
TOWER = lambda s: -6.65 - .1205 * s                           # edge beside the clock tower
WELL = [(19.262, NE(19.262)), (19.27, -4.80), (22.32, -4.83), (22.28, TOWER(22.28))]  # Cox Hall's stair down to the sunken walk (photographs 001, 011, 015)
RING = [(-1.2, 5.6), (-1.2, -4.9), (-7.0, -4.9), (-7.0, NE(-7.0)), *WELL, (22.5, TOWER(22.5)), (23.49, -13.04), (29.6, -13.04), (29.6, -2.6), (32.5, -1.6), (45.8, 4.7), (45.8, 5.6)]
RIM = {(0, 1): .9, (1, 2): .9, (2, 3): 1.6, (10, 11): .9, (11, 12): .9, (12, 13): .9, (13, 14): .9}  # edges that meet the ground, and how far the paving runs on over it
BAND, ROW, TONE = (2.49, 2.72), .2032, 96                     # pale band, length of a brick, tone that brings the bricks in rows to the colour of the herringbone
CREAM, GRANITE, DARK, CONC, WALL = "cast_stone", "granite_ashlar", "granite", "concrete_cast", "concrete_stained"


def pieces(g): return [q for q in (g.geoms if hasattr(g, "geoms") else [g]) if q.geom_type == "Polygon" and q.area > .01]


# ---------------------------------------------------------------------------------------------- brick
def lay(mat, P):
    """Texture coordinates of a paving: herringbone along and across the deck, straight rows along it, slabs of 0.61 m in the band."""
    x, y = np.asarray(P)[..., 0], np.asarray(P)[..., 1]
    return np.stack({"paver_herring": ((x - y) * .5 ** .5, (x + y) * .5 ** .5), "paver_brick": (x, y / 1.5), "walk_concrete": (y, x * 1.5 / .61)}[mat], -1)


def zones(end):
    """(material, polygon) of the paving, over the deck and beyond its ends. end: where the row of single bricks beside the band stops (None: no row, the field reaches the band)."""
    a, c = BAND; f = rect(-90, -90, 90, a); return [("paver_herring", f if end is None else f.difference(rect(-1.2, a - ROW, end, a + .01))), ("walk_concrete", rect(-90, a, 90, c)), ("paver_brick", rect(-90, c, 90, 90))]


def row(b, p, q, out, z, g):
    """One row of bricks set crosswise, from p to q in plan, their length along `out`. Every one takes the looks of another brick of the herringbone."""
    p, q, out = (np.asarray(v, float) for v in (p, q, out)); n = max(1, int(round(np.hypot(*(q - p)) / .1016))); d = (q - p) / n; o = p + d * np.arange(n)[:, None]; C = np.stack([o, o + out, o + out + d, o + d], 1); K = np.array([(0, 0), (2, 0), (2, 1), (0, 1)])
    if d[0] * out[1] - d[1] * out[0] > 0: C, K = C[:, ::-1], K[::-1]                        # counter-clockwise from above
    cy = g.integers(0, 12, n); k = np.stack([cy + 4 * g.integers(0, 4, n), cy], -1)[:, None] + K; uv = np.stack([k[..., 0] - k[..., 1], k[..., 0] + k[..., 1]], -1) / (2 * 6.9597)
    P = np.dstack([C, z(C) + .0008]).reshape(-1, 3)                   # 0.8 mm higher, so that the kit does not cut the field beside it at every brick
    b.emit(P, (np.array([[0, 1, 2], [0, 2, 3]])[None] + 4 * np.arange(n)[:, None, None]).reshape(-1, 3), np.broadcast_to([0, 0, 1.0], P.shape), uv.reshape(-1, 2), "paver_herring", lod=FINE, uv_done=True)


# ---------------------------------------------------------------------------------------------- the two planters
def leaves(p, o, d, n, l, w, tone, lift=.0):
    """Single leaves of two triangles, folded along the middle: stalk o, direction d, upper side n (all [k, 3]), length l, width w, brightness tone 0 to 255. lift: how far the rim stands above the middle."""
    k = len(o); s = np.cross(d, n); s /= np.linalg.norm(s, axis=1)[:, None]; l, w = l[:, None], w[:, None]; mid = o + d * l * .45
    P = np.stack([o, mid + s * w * .5 + n * lift * w, o + d * l, mid - s * w * .5 + n * lift * w], 1).reshape(-1, 3); up = np.array([0, 0, .9]); N = np.stack([n + up, n + up + s * .5, n + up, n + up - s * .5], 1).reshape(-1, 3)
    p.emit(P, (np.array([[0, 1, 2], [0, 2, 3]])[None] + 4 * np.arange(k)[:, None, None]).reshape(-1, 3), N, P[:, :2], "leaf_green", None, np.repeat(np.clip(tone, 0, 255).astype(int), 4), FINE)


def plants(p, r, seed):
    """What grew in the planters on photograph 015: a dark evergreen shrub in the middle, yellow pansies round it that hang over the rim here and there."""
    g = np.random.default_rng(seed); U = lambda a, b, k: g.uniform(a, b, k); unit = lambda v: v / np.linalg.norm(v, axis=1)[:, None]
    # shrub: two coats of leaves like scales on an uneven dome, the inner one large and dark, and a dark body inside
    for k, size, r0, tone, off in ((84, (.19, .25, .14, .18), .84, 8, .10), (230, (.095, .14, .050, .072), 1.0, 78, .38)):
        i = np.arange(k) + .5; a, z = 2.39996 * i + U(-.25, .25, k), i / k * .97; e = np.sqrt(1 - z ** 2); lump = 1 + .11 * np.sin(3 * a + seed) + .09 * np.sin(5 * a + 7 * z); c = np.c_[np.cos(a) * e, np.sin(a) * e, z]; o = c * [.33, .33, .60] * (r0 * lump * U(.94, 1.06, k))[:, None] + [0, 0, .03]
        n = unit(c * [1, 1, .6] + g.normal(0, .20, (k, 3))); e1 = unit(np.cross([.02, .03, 1.0], n)); e2 = np.cross(n, e1); w = np.pi / 2 + g.normal(0, .75, k) * (1 + 2 * z ** 4); d = unit(e1 * np.cos(w)[:, None] + e2 * np.sin(w)[:, None] + n * U(0, off, k)[:, None]); l, h = U(*size[:2], k), U(*size[2:], k); leaves(p, o - d * l[:, None] * .4, d, unit(np.cross(np.cross(d, n), d)), l, h, tone + 40 * z * (r0 == 1) + g.normal(0, 10 + 18 * (r0 == 1), k), .12)
    t = np.linspace(0, 2 * np.pi, 9)[:-1]; R = lambda q, z: np.c_[np.cos(t) * q, np.sin(t) * q, np.full(8, z)]
    def body(q, h, lod, tone, mat): V = np.vstack([R(q * .92, 0), R(q, h * .45), R(q * .62, h * .85), [[0, 0, h]]]); p.tris(V, [T for m in (0, 8) for j in range(8) for T in ([m + j, m + (j + 1) % 8, m + 8 + (j + 1) % 8], [m + j, m + 8 + (j + 1) % 8, m + 8 + j])] + [[24, 16 + j, 16 + (j + 1) % 8] for j in range(8)], mat, crease=70, seed=tone, lod=lod)
    body(.24, .50, FINE, 0, "leaf_green"); body(.35, .64, (1,), 40, "leaf_green")
    # pansies: low leaves, then the blossoms, five petals of one or two colours round a dark eye
    V = np.vstack([np.c_[R(r + .02, 0)[:, :2], .012 + .02 * g.random(8)], np.c_[R(r * .72, 0)[:, :2], .045 + .03 * g.random(8)], np.c_[R(r * .36, 0)[:, :2], .05 + .02 * g.random(8)]]); p.tris(V, [T for m in (0, 8) for j in range(8) for T in ([m + j, m + (j + 1) % 8, m + 8 + (j + 1) % 8], [m + j, m + 8 + (j + 1) % 8, m + 8 + j])], "leaf_green", crease=70, seed=4, lod=FINE)
    k = 190; i = np.arange(k) + .5; a, q = 2.39996 * i + U(-.3, .3, k), np.sqrt(.12 + .92 * i / k) * r; o = np.c_[np.cos(a) * q, np.sin(a) * q, U(.05, .095, k)]; w = a + g.normal(0, .9, k); d = unit(np.c_[np.cos(w), np.sin(w), U(-.35, .65, k)]); n = unit(np.array([0, 0, 1.0]) - d * d[:, 2:]); l = U(.080, .115, k); leaves(p, o - d * l[:, None] * .5, d, n, l, U(.046, .062, k), g.normal(84, 36, k), .10)
    k = 38; a, q = 2.39996 * np.arange(k) + U(-.3, .3, k), np.sqrt((np.arange(k) + .5) / k * .78 + .24) * r * .98; o = np.c_[np.cos(a) * q, np.sin(a) * q, U(.115, .155, k)]; f = unit(np.c_[np.cos(a) * U(.1, .8, k), np.sin(a) * U(.1, .8, k), np.ones(k)]); s1 = unit(np.cross(f, np.c_[-np.sin(a), np.cos(a), np.zeros(k)])); s2 = np.cross(f, s1)
    for m in range(5):                                         # one petal of all blossoms at a time: a blunt kite of two triangles
        h = 2 * np.pi * (m + .5 * (m > 2) * .3) / 5 + .3; e = s1 * np.cos(h) + s2 * np.sin(h); x = s1 * -np.sin(h) + s2 * np.cos(h); l = (U(.026, .033, k) * (1.0 if m in (0, 1, 4) else .9))[:, None]
        P = np.stack([o + f * .002 * m, o + e * l * .62 + x * l * .56 + f * .004, o + e * l + f * .001 * m, o + e * l * .62 - x * l * .56 + f * .004], 1).reshape(-1, 3); T = (np.array([[0, 3, 2], [0, 2, 1]])[None] + 4 * np.arange(k)[:, None, None]).reshape(-1, 3)
        F = np.cross(P[T[0, 1]] - P[T[0, 0]], P[T[0, 2]] - P[T[0, 0]]); T = T if F @ f[0] > 0 else T[:, ::-1]; uv = np.tile([[.05, 0], [.052, .02], [.055, .03], [.05, .02]], (k, 1)); p.emit(P, T, np.repeat(f, 4, 0), uv, "cloth_gold", None, 0, FINE, uv_done=True)
    E = np.stack([o + f * .006 + (s1 * np.cos(h) + s2 * np.sin(h)) * .0065 for h in (0, 2.1, 4.2)], 1).reshape(-1, 3); T = np.arange(3 * k).reshape(-1, 3); F = np.cross(E[1] - E[0], E[2] - E[0]); p.emit(E, T if F @ f[0] > 0 else T[:, ::-1], np.repeat(f, 3, 0), E[:, :2], "wood_door", None, None, FINE)
    V = np.vstack([R(r, .03), R(r * .5, .10)]); p.tris(V, [T for j in range(8) for T in ([j, (j + 1) % 8, 8 + (j + 1) % 8], [j, 8 + (j + 1) % 8, 8 + j])], "leaf_green", crease=70, seed=100, lod=(1,))


def planter(p, seed, r=.86, h=1.40, below=.5):
    """Octagonal cast planter with a round-edged rim, standing on the origin."""
    R = lambda k, z: np.c_[polygon(k, 8), np.full(8, z)]
    S = [(r, -below), (r, .24), (r - .03, .27), (r - .09, .29), (r - .13, h * .70), (r - .07, h * .73), (r - .07, h * .79), (r - .12, h * .80), (r - .10, h * .86), (r + .02, h * .90), (r + .05, h * .945), (r + .02, h * .985), (r - .05, h), (r - .13, h - .008), (r - .16, h - .03)]
    p.loft([R(*v) for v in S], CREAM, smooth_u=False, smooth_v=False, caps=False, lod=FINE); p.loft([R(*S[i]) for i in (0, 1, 3, 4, 8, 10, 12)], CREAM, smooth_u=False, smooth_v=False, caps=True, lod=(1,)); p.box(-r * .8, r * .8, -r * .8, r * .8, -below, h, CREAM, skip="D", lod=FAR)
    p.loft([R(r - .16, h - .03), R(r - .16, h - .09)], CREAM, smooth_u=False, smooth_v=False, caps=False, lod=FINE); p.poly(R(r - .16, h - .09), "wood_door", tint=20, lod=FINE)
    with p.at(0, 0, h - .09) as c: plants(c, r - .19, seed)
    from kit.mesh import prism_mesh
    p.collide(*prism_mesh(np.asarray(polygon(r * .93, 8), float), -below, h))


def build():
    D = Bridge(224613291, "asbury-bridge", "Cox Bridge (Asbury Circle)", a=16, b=50); b = D.b; ring = np.array(RING)

    # ------------------------------------------------------------ the plaza
    reg = Polygon(RING)
    side = [np.array(reg.intersection(rect(20, y - .01, 90, y + .01)).bounds)[2] for y in (BAND[0] - ROW, BAND[0])]; end = float(min(side)); dice = np.random.default_rng(15)
    def pave(g, z, lod):
        for m, a in zones(end if lod is FINE else None):
            cells = [a] if m != "paver_brick" or lod == FAR else [a.intersection(rect(x, -90, x + 2.9, 90)) for x in np.arange(-20, 95, 2.9)]          # compact pieces: long slivers count as sills for the packer and go dark with the wall beside them
            for q in (q for c in cells for q in pieces(g.intersection(c))): P = np.array(shapely.geometry.polygon.orient(q).exterior.coords[:-1]); b.poly(np.c_[P, z(P)], m, uv=lay(m, P), tint=TONE if m == "paver_brick" else None, lod=lod)
    level = lambda P: np.full(np.shape(P)[:-1], Z)
    pave(reg, level, FINE); pave(reg, level, (1,)); b.poly(np.c_[ring, np.full(len(ring), Z)], "paver_herring", lod=FAR)
    row(b, (-1.2, BAND[0] - ROW), (end, BAND[0] - ROW), (0, ROW), level, dice)
    # Cox Hall's curb and landing end 3 cm above the plaza: a strip of the same stone 1 cm behind their face closes the slit to the court, for both sides
    for s0, s1, m in ((-7.0, -6.55, "walk_concrete"), (-6.55, 19.262, "slate_slab")):
        for y, (u, v) in ((-.010, (s1, s0)), (-.012, (s0, s1))): b.quad((u, NE(u) + y, Z - .10), (v, NE(v) + y, Z - .10), (v, NE(v) + y, Z + .05), (u, NE(u) + y, Z + .05), m, tint=104 if m == "slate_slab" else None, lod=MID)
    P = np.c_[ring, np.full(len(ring), Z - .02)]; b.collide(P, earcut2([ring]))
    out = {}                                                   # the paving runs on to the drawn ground, which lies 3 to 6 cm lower, and ends there with a row of bricks set along the way
    for (i, j), w in RIM.items():
        p, q = ring[i], ring[j]; d = q - p; L = np.hypot(*d); d = d / L; n = np.array([d[1], -d[0]]); t = np.linspace(0, 1, max(1, int(np.ceil(L / .6))) + 1); a = p + d * L * t[:, None]; c = a + n * w; miter = [0.0, 0.0]
        for m, (e, s) in enumerate((((i - 1, i), -1), ((j, j + 1), 1))):        # where the edge of the deck bends outward, both strips meet on the line to the corner of their outer edges
            if e in RIM and np.cross(d, f := (ring[e[1]] - ring[e[0]]) / np.hypot(*(ring[e[1]] - ring[e[0]]))) * s > .02: g = np.array([f[1], -f[0]]); miter[m] = float((RIM[e] - w * (n @ g)) / (d @ g) * s)
        if (i, j) == (2, 3): miter[1] = .10                    # up to the walk of Cox Hall
        c[0] -= d * miter[0]; c[-1] += d * miter[1]
        near = np.max([b.ground(*(c + n * u + d * v).T) for u in (-.15, 0, .05) for v in (-.3, 0, .3)], 0); out[i, j] = [p, q, d, L, n, t, a, c, w, miter, near + .008]
    for i, j in out:
        if out[i, j][9][1] and (j, j + 1) in out: k = (j, j + 1); out[i, j][10][-1] = out[k][10][0] = max(out[i, j][10][-1], out[k][10][0])
    c, zc = out[1, 2][7], out[1, 2][10]; k = c[:, 0] < -4.8; zc[k] = np.maximum(zc[k], Z + np.interp(c[k, 0], [c[-1, 0], -4.8], [zc[-1] - Z, -.045]))      # no dip where the ground beside the strip is a trench; the apron below covers it
    CUT = int(np.flatnonzero(c[:, 0] < -3.9)[0])               # from this sample on the corner has one paving with the strip, without the row of bricks between them
    for key, (p, q, d, L, n, t, a, c, w, miter, zc) in out.items():
        def fall(P, key=key, p=p, d=d, L=L, n=n, w=w, t=t, zc=zc): P = np.asarray(P, float); s = ((P - p) @ d) / L; k = np.clip(((P - p) @ n) / w, 0, 1); return Z + (np.interp(s, t, zc) - Z) * k + (key == (2, 3)) * (1 - k) * np.interp(s * L, [0, .38, .76], [0, .014, .042])      # before the landing of Cox Hall up to its height: the ground there stands 3 cm above the plaza
        o = a + (c - a) * (1 - ROW / w)
        for k in range(len(a) - 1):
            e_ = c if key == (2, 3) or key == (1, 2) and k >= CUT else o; cell = Polygon([a[k + 1], a[k], e_[k], e_[k + 1]]).buffer(0); pave(cell, fall, FINE)
            whole = Polygon([a[k + 1], a[k], c[k], c[k + 1]]).buffer(0); G = [np.r_[v, fall(v) - .02] for v in (a[k + 1] - n * .06, a[k] - n * .06, c[k], c[k + 1])]; b.collide(G, [[0, 1, 2], [0, 2, 3]] if np.cross(a[k] - a[k + 1], c[k] - a[k]) > 0 else [[0, 2, 1], [0, 3, 2]])
            if k % 2 == 0: e = min(k + 2, len(a) - 1); pave(Polygon([a[e], a[k], c[k], c[e]]).buffer(0), fall, (1,))
        F = np.array([a[-1], a[0], c[0], c[-1]]); F = F if np.cross(F[1] - F[0], F[2] - F[1]) > 0 else F[::-1]; b.poly(np.c_[F, fall(F)], "paver_herring", lod=FAR)
        if key != (2, 3): row(b, p + n * (w - ROW) - d * miter[0], p + n * (w - ROW) + d * L * t[CUT] if key == (1, 2) else q + n * (w - ROW) + d * miter[1], n * ROW, fall, dice)
        E = np.c_[c, zc]; foot = lambda P: np.c_[P[:, :2], np.minimum(P[:, 2] - .06, b.ground(P[:, 0], P[:, 1]) - .22)]; b.grid(np.stack([foot(E), E], 1), "paver_herring", uv=np.stack([np.c_[t * L, np.zeros(len(t))], np.c_[t * L, np.full(len(t), .06)]], 1), lod=FINE)
    x, y = ring[2]; b.quad((x, y - .76, Z - .01), (x, y, Z - .01), (x, y, Z), (x, y - .76, Z + .042), 'paver_herring', lod=FINE)
    # the free sides of the paving: at the steps to the garden a short face, beside the planter in the south an edge of concrete, flush with the bricks and 0.3 m down into the lawn
    a, c, zc = (out[0, 1][k][0] for k in (6, 7, 10)); E = np.array([[*a, Z], [*c, zc]]); b.grid(np.stack([foot(E), E], 1), "paver_herring", lod=FINE)
    c, zc = (out[13, 14][k][-1] for k in (7, 10)); x = np.array([END + .3, 45.8, c[0] + .02]); top = np.array([Z, Z, zc]) + .002; low = np.array([float(np.min(b.ground(np.full(3, u), np.array([5.6, 5.76, 6.0])))) for u in x]) - .3
    e = lambda y, z: np.c_[x, np.full(3, y), z]; b.grid(np.stack([e(5.80, low), e(5.80, top)], 1), CONC, flip=True, lod=MID); b.grid(np.stack([e(5.6, top), e(5.80, top)], 1), CONC, lod=MID); b.quad((x[2], 5.6, low[2]), (x[2], 5.80, low[2]), (x[2], 5.80, top[2]), (x[2], 5.6, top[2]), CONC, lod=MID)
    b.collide([(x[0], 5.80, low[0]), (x[2], 5.80, low[2]), (x[2], 5.80, top[2]), (x[0], 5.80, top[0])], [[0, 2, 1], [0, 3, 2]])
    # at the corner before Cox Hall the ground beside the strip is a trench 1 m wide and up to 0.2 m deep: the paving runs on over it, always above the drawn ground, and ends beyond it on straight lines with the same row of bricks
    c1, z1, c2, z2 = out[1, 2][7], out[1, 2][10], out[2, 3][7], out[2, 3][10]; w = 1.3; x0 = c1[CUT, 0]; y0 = c1[-1, 1]; k = np.arange(CUT + 1, len(c1) - 1); Q = np.vstack([c1[CUT], (x0 - ROW, y0), c1[k], (ring[2][0], y0), c1[-1], (c1[-1, 0], ring[2][1]), c2[1:]])
    zq = np.r_[z1[CUT], np.interp(x0 - ROW, c1[::-1, 0], z1[::-1]), z1[k], np.interp(-ring[2][0], -c1[-2:, 0], z1[-2:]), z1[-1], np.interp(-ring[2][1], -c2[:2, 1], z2[:2]), z2[1:]]; m = len(k) + 3; off = np.array([(0, w)] * m + [(-w, w)] + [(-w, 0)] * (len(Q) - m - 1), float); f = np.array([0, .28, .56, 1 - ROW / w, 1])
    A = Q[:, None] + off[:, None] * f[:, None]; g = np.max([b.ground(A[..., 0] + u, A[..., 1] + v) for u in (-.2, 0, .2) for v in (-.2, 0, .2)], 0) + .008; g[:, -1] = np.max([b.ground(*(A[:, -1] - off * v + np.c_[off[:, 1], -off[:, 0]] / w * u).T) for v in (0, .07, .14) for u in (-.2, 0, .2)], 0) + .006; g[:, 0] = zq - .001; h = g[:, :1] * (1 - f) + g[:, -1:] * f; A = np.dstack([A, np.maximum(h, g)])
    def on(P, T=np.concatenate([np.stack([A[:-1, :-1], A[1:, :-1], A[1:, 1:]], 2).reshape(-1, 3, 3), np.stack([A[:-1, :-1], A[1:, 1:], A[:-1, 1:]], 2).reshape(-1, 3, 3)])):
        P = np.asarray(P, float); q = P.reshape(-1, P.shape[-1])[:, None, :2] - T[:, 0, :2]; u, v = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; D = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]; s_, t_ = (q[..., 0] * v[:, 1] - q[..., 1] * v[:, 0]) / D, (u[:, 0] * q[..., 1] - u[:, 1] * q[..., 0]) / D
        i = np.maximum(np.maximum(-s_, -t_), s_ + t_ - 1).argmin(1); j = np.arange(len(i)); return (T[i, 0, 2] + s_[j, i] * u[i, 2] + t_[j, i] * v[i, 2]).reshape(P.shape[:-1])
    b.grid(A[1:, :-1], "paver_herring", uv=lay("paver_herring", A[1:, :-1]), flip=True, lod=FINE); i = [0, m // 2, m, len(Q) - 1]; G = A[i][:, [0, 4]]; b.grid(G, "paver_herring", uv=lay("paver_herring", G), flip=True, lod=(1,))
    xe, ye = Q[m] + off[m]; r = ROW; row(b, (x0, y0), (x0, ye - r), (-r, 0), on, dice); row(b, (x0, ye - r), (xe, ye - r), (0, r), on, dice); row(b, (xe + r, ye - r), (xe + r, Q[-1, 1]), (-r, 0), on, dice)
    rim = np.vstack([A[0], A[1:, -1], A[-1][::-1][1:]]); b.grid(np.stack([rim - [0, 0, .35], rim], 1), "paver_herring", flip=False, lod=FINE)
    for u, v in zip(i[:-1], i[1:]):
        for j, l in ((0, 2), (2, 4)): q = [A[u, j] - [*off[u] * .05 * (j == 0), 0], A[v, j] - [*off[v] * .05 * (j == 0), 0], A[v, l], A[u, l]]; b.collide([v_ - [0, 0, .02] for v_ in q], [[0, 2, 1], [0, 3, 2]])
    print('corner: outline', np.round([Q[0], Q[0] + off[0], Q[m] + off[m], Q[-1] + off[-1]], 2).tolist(), 'edge above the plaza', np.round(A[:, -1, 2] - Z, 3).tolist(), 'inside raised by', np.round((A[..., 2] - h).max(0), 3).tolist())
    U = [(x, 5.75 if y == 5.6 else y) for x, y in RING]
    b.poly([(x, y, Z - .35) for x, y in U[::-1]], "concrete_cast", tint=100)

    # ------------------------------------------------------------ balustrade
    unit = parapet_unit(B, CREAM); wall = [(S0, PIERS[0]), (PIERS[0] + W, PIERS[1]), (PIERS[1] + W, PIERS[2]), (PIERS[2] + W, END)]
    for s0, s1 in wall:
        n = int(round((s1 - s0) / B))
        for i in range(n): b.put(unit, s0 + i * B, Y, Z + .5, col=False)
        b.box(s0, s1, YI, YO, Z - .5, Z + .43, GRANITE, skip="DLR"); b.box(s0, s1, YI - .03, YO + .03, Z + .43, Z + .5, "limestone_plain", skip="LR")
        far_rails(b, (s0, Y, Z + .5), (s1, Y, Z + .5), CREAM, h=.60, foot=.13, top=.17, t=.20, over=.13)
    b.collide_box(S0, END, YI, YO, Z - .6, Z + 1.1)
    for k, s in enumerate(PIERS):
        foot = Z - 1.0 if k == 1 else min(b.ground(s, 7.1), b.ground(s + W, 7.1)) - .6
        b.box(s, s + W, YI - .10, 7.0, Z + .02, Z + 1.10, DARK, skip="D", tint=62); b.box(s, s + W, YO - .3, 7.0, foot, Z + .02, DARK, skip="TF", tint=62) if k != 1 else None
        if k == 1:                                             # over the crown of the arch the pier hangs on a stepped corbel
            for y1, z0, z1 in ((7.0, -.45, .02), (6.78, -.72, -.45), (6.52, -.98, -.72)): b.box(s, s + W, 5.6, y1, Z + z0, Z + z1, DARK, skip="TF", tint=62)
        b.collide_box(s, s + W, YI - .10, 7.0, Z - .6 if k == 1 else foot, Z + 1.1)
        with b.at(s + W / 2, 6.45, Z + 1.10) as p: p.lamp(4.05, kind="globe", mat="paint_black", globe=.21, base=.2, collide=False)
    for s in (-8.2, END + .60):
        with b.at(s, 5.86, Z) as p: planter(p, int(s) + 20)

    # ------------------------------------------------------------ cornice, slab edge, brackets
    F = 5.76; s0, s1 = -2.4, 45.2
    cor = Profile().to(0, -.85).to(.30, -.85).to(.30, -.66).to(.42, -.60).to(.58, -.60).to(.58, -.38).to(.26, -.30).to(0, -.30); cor.p, cor.s = cor.p[1:], cor.s[1:]
    b.sweep([(s1, F), (s0, F)], cor, CONC, z=Z, tol=(0, .03, .25))

    # ------------------------------------------------------------ the arch, its columns and beams
    ys = [5.50, 2.60, -.30, -3.20]; x0, x1 = CEN - 9.4, CEN + 9.4; zb = Z - .75; back = ribs(b, x0, x1, -6.90, zb - .42, ys, CONC)
    for y in ys: b.box(3.2, 31.2, y - .19, y + .19, zb, Z - .35, "concrete_cast", skip="TLR", bevel=0, lod=MID)
    st = [CEN + k * B / 2 for k in range(-10, 11)]
    for x in st:
        b.box(x - .15, x + .15, (-5.4 if x < 18.9 else -4.7 if x < 22.7 else -6.4) if x < 29 else -2.0, 5.3, Z - .68, Z - .35, "concrete_cast", skip="TLR", bevel=0, lod=FINE); bracket(b, x, 5.70, 6.30, Z - .85, .5, CONC)
        on = x0 + .3 < x < x1 - .3; zt = float(back_height(back, x)) if on else None
        if on and zb - zt < .12: continue
        for y in ys:
            z0 = zt - .08 if on else b.ground(x, y) - .6
            if zb - z0 > .2 and b.ground(x, y) < zb - .15: b.box(x - .16, x + .16, y - .16, y + .16, z0, zb, CONC, skip="TD", bevel=0, lod=MID)
    for x, s in ((x0, 1), (x1, -1)):                           # footings
        a, c = sorted((x - .9 * s, x + .75 * s)); b.box(a, c, ys[-1] - .5, ys[0] + .35, -8.6, min(-6.15, b.ground(x, 5.5) + .12), CONC, skip="D")

    # ------------------------------------------------------------ abutments and wing walls, at least 0.6 m into the bank
    def wall_y(s0, s1, y0, y1, zt, lod=ALL):
        s = np.linspace(s0, s1, max(2, int((s1 - s0) / 2)) + 1); g = np.array([min(b.ground(u, y1 + .3), b.ground(u, y1 + 1.0), b.ground(u, y0)) for u in s]) - .6; b.solid(prism_y([(s0, zt), *zip(s, np.minimum(g, zt - .3)), (s1, zt)], y0, y1), WALL, crease=20, lod=lod); return float(g.min())
    wall_y(-2.4, 3.46, 5.3, F, Z - .30); wall_y(31.0, 45.2, 5.3, F, Z - .30)
    for x, y0 in ((3.2, -5.6), (31.0, -1.5)):                  # the faces that close the bank under the deck
        o = np.linspace(y0, 5.4, 8); g = np.array([min(b.ground(x + (.4 if x < 9 else -.4), v), b.ground(x, v)) for v in o]) - .6; b.solid(prism_x([(y0, Z - .35), *zip(o, np.minimum(g, Z - .6)), (5.4, Z - .35)], x - .2, x + .2), CONC, crease=20)
    # nobody gets where the head would go through the beams: invisible stops across the bank under both ends, 1.7 m of headroom before them
    stop = lambda p, q, last=4: b.collide([(*p, float(b.ground(*p)) - .6), (*q, float(b.ground(*q)) - .6), (*q, Z - .4), (*p, Z - .4)], [[0, 2, 3], [0, 1, 2]][:last])
    stop((9.0, -5.6), (5.0, 5.5)); stop((5.0, 5.5), (3.4, 5.5), 1); stop((24.3, 1.5), (19.4, -4.7)); stop((31.0, 4.9), (24.3, 1.5))
    # toward the court, the stair and the tower the space under the plaza ends at a plain wall; its other side is Cox Hall's
    path = np.array([(3.2, NE(3.2)), (7.5, NE(7.5)), (12, NE(12)), (15.5, NE(15.5)), (19.262, NE(19.262)), (19.27, -4.80), (22.32, -4.83), (22.28, TOWER(22.28)), (22.5, TOWER(22.5)), (23.49, -13.04), (29.6, -13.04)]); d = np.gradient(path, axis=0); inn = path + np.c_[-d[:, 1], d[:, 0]] / np.linalg.norm(d, axis=1)[:, None] * .6
    g = np.minimum(np.minimum(b.ground(*path.T), b.ground(*inn.T)), Z - .5) - .5; b.grid(np.stack([np.c_[path, g], np.c_[path, np.full(len(path), Z - .35)]], 1), WALL, flip=True, lod=MID)
    b.collide_box(-2.4, 3.4, 4.9, 6.0, -5.2, Z - .3); b.collide_box(31.0, 45.2, 4.9, 6.0, -6.3, Z - .3); b.collide_box(3.0, 3.4, -5.6, 5.4, -4.6, Z - .3); b.collide_box(30.8, 31.2, -1.5, 5.4, -6.2, Z - .3)
    for x in (x0, x1):
        for y in ys: b.collide_box(x - .5, x + 1.1, y - .25, y + .25, -7.5, -4.6) if x == x0 else b.collide_box(x - 1.1, x + .5, y - .25, y + .25, -7.5, -4.6)

    # ------------------------------------------------------------ shadow: the abutments go down far, so that nothing takes the open space under the deck for a solid block
    from kit.mesh import prism_mesh
    b.shadow(*prism_mesh(np.array(shapely.geometry.polygon.orient(reg.buffer(-.05, join_style=2)).exterior.coords[:-1]), Z - .8, Z - .05)); b.shadow_box(S0, END, Y - .2, Y + .2, Z - .8, Z + 1.08)
    b.shadow_box(-2.4, 3.3, -5.5, 5.7, -9.5, Z - .4); b.shadow_box(31.1, 45.0, 3.9, 5.7, -9.5, Z - .4)
    for x in PIERS: b.shadow_box(x + .02, x + W - .02, YI, 6.95, Z - .5, Z + 1.05)
    for s in (-8.2, END + .60): b.shadow_box(s - .7, s + .7, 5.2, 6.5, Z - .3, Z + 1.35)

    b.note("Cox Bridge: arch, columns, cornice and abutments on the ravine side are modelled after Hornbostel's sister bridges of 1915-1920; no picture of today's ravine side was found")
    b.note("Cox Bridge: the panels are 2.87 m long and the piers stand 6.9, 25.0 and 43.2 m from the south-east planter; read from one night photograph and the lidar, +-0.5 m")
    b.foot_ok(7, "a bridge: its slab hangs free"); b.foot_ok(12, "a bridge has no door")
    return b


if __name__ == "__main__":
    b = build()
    if "--hold" in sys.argv: b.slug = "_" + b.slug             # a trial that nobody packs
    b.save(budget=(15000, 3000, 600), check="--check" in sys.argv)
