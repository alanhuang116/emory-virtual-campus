"""Alumni Memorial University Center (Emory building 1022, OSM relation/7249634): the old dining hall of the 1920s on the west, the block of three storeys of 1950 on
the east (a U open to the west), a flat connection of five arches between them, a low wing on the north.

Frame: x to the east, y to the north, z = world height. Roofs from the 2018 lidar (3 cm). East front from photograph amuc/002 and two pictures of 1955 of Emory's
digital library (n am_102, am_058), south side from pictures of the 1950s (am_491, am_645), west front from studentcenter/072, am_498 (frontal, gives the shapes) and
the drone picture studentcenter/138: 2 to 6 cm. North side and low wing from an aerial picture of about 1960 (am_740) and the aerials of 2024."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import *
from centre_complex import face, ring
from kit.openings import _bevel
from kit.roofs import _inside

M, V = "marble_coursed" if "marble_coursed" in MAT else "marble_ashlar", "marble_cloud" if "marble_cloud" in MAT else "marble_veined"
G, PK, STU, WP, TILE = "marble_grey", "marble_pink", "stucco_white", "paint_white", "roof_tile"
COP, SOF, IRON, GLAZ = "copper_aged", "paint_umber", "paint_black", "paint_charcoal"
AX, EX = 4.755, 4.97                                                     # axes of the west and of the east entrance
BLOCK = [(22.95, -13.6), (44.12, -13.6), (44.12, -4.98), (43.57, -4.98), (43.57, 14.9), (44.12, 14.9), (44.12, 23.46), (22.95, 23.46), (22.95, 11.92), (32.06, 11.92), (32.06, -1.0), (22.95, -1.0)]
HALL = [(-11.80, -14.27), (4.85, -14.27), (4.85, 23.77), (-11.80, 23.77), (-11.80, AX + 5.56), (-16.36, AX + 5.56), (-16.36, AX - 5.56), (-11.80, AX - 5.56)]
SC = .963                                                                # the frontal picture of the west entrance is drawn at 1 : .963


class Courses:
    """Lays the bed joints of the marble (its pattern has courses of .438 m) on the measured ones. rows: (lowest joint, height of a course) for every strip of wall
    between two belts, from below; the wall comes in such strips, one for every zone."""
    __array_ufunc__ = None
    def __init__(self, *rows): self.rows = rows
    def __radd__(self, P): z = P[:, 1].mean(); z0, h = ([r for r in self.rows if r[0] <= z] or self.rows[:1])[-1]; return np.c_[P[:, 0] * 1.03, (P[:, 1] - z0) * .438 / h + 3.504]
    def __add__(self, q): return np.asarray(q, float)


def cut(rng):
    """Middle of a cell of the streaked marble: every cell (1.75 x .9733 m, half bond) shows another cut of the stone."""
    i, j = rng.integers(3, 40, 2); return np.array([(i + .5 * (j % 2) + .5) * 1.75, (j + .5) * .9733])


def own(p, rng, x, z):
    """Frame in which the point (x, z) of the wall plane lies in the middle of such a cell: draw one block in it."""
    return p.at(uv=cut(rng) - [x, z] - p._uv)


# ---------------------------------------------------------------------------------------------- windows and doors
SASH = dict(depth=.10, frame=.07, use="office")


def casing(w, h, e=.19, d=.045):
    """Grey frame with one step round a sash window."""
    a = w / 2; return lambda p: p.surround([(a, 0), (a, h), (-a, h), (-a, 0)], Profile(e, 0).to(e, d).to(.055, d).to(0, d - .018), G, lod=MID, bevel=0, tol=(0, .02, .1))
W3 = Window(1.235, 1.69, Sash(3, 2, 2), **SASH)
W2 = Window(1.225, 1.67, Sash(3, 2, 2), **SASH)
W1 = Window(1.12, 1.99, Sash(3, 2, 2), extra=casing(1.12, 1.99), **SASH)
LOW = Window(.98, 1.40, Sash(4, 2, 2), depth=.12, frame=.06, use="office", lod2=False)
CUT = Window(.98, .90, Fixed(4, [.40, .80]), depth=.12, frame=.06, use="office", lod2=False)
R0 = 1.045
FAN = Fan(rings=((.51, .13),), spokes=((0, .45, [45, 90, 135], None), (.57, 1, [57, 123], .10), (.57, .99, [28, 90, 152], None)), bar=.24, n=8)


def arched(z0, zs, r=R0, **k):
    """The great arched window: a middle light of three by six panes between two narrow ones, a fan with an inner half circle (072, am_491)."""
    side, mid = Fixed(1, 6, .05), Sash(3, 3, 3)
    return Window(2 * r, zs - z0 + r, side, div_x=[-.565, .565], lights={(1, 0): mid}, fan=FAN, shape="round", frame=.07, mullion=.21, depth=.17, use="hall", segs=(12, 6, 6), **k)


THIN = Profile(.25, 0).to(.25, .02).to(0, .02)                            # flat frame of grey marble; its inner edge is the reveal


def rim(w, h, r, e=.25, mat=G, key=None):
    """Flat grey frame round an arched opening (feet at the sill) and its keystone: (width below, above, foot and top over the crown, how far it stands out)."""
    def draw(p):
        zs = h - r; o = [(r, 0)] + [(r * np.cos(t), zs + r * np.sin(t)) for t in np.linspace(0, np.pi, 15)] + [(-r, 0)]
        p.surround(o, Profile(e, 0).to(e, .02).to(0, .02), mat, lod=FINE, bevel=0); o = o[:1] + o[1:-1:2] + o[-1:]; p.surround(o, Profile(e, 0).to(e, .03).to(0, .03), mat, lod=(1,), bevel=0, path_tol=(0, 0, 0), min_out=(0, 0, 0))
        if key:
            w0, w1, a, c, d = key; F = [(-w0 / 2, h + a), (w0 / 2, h + a), (w1 / 2, h + c), (-w1 / 2, h + c)]; p.poly([(x, -d, z) for x, z in F], mat, tint=150, lod=MID)
            for (x, z), (x1, z1) in zip(F, F[1:] + F[:1]): p.quad((x, 0, z), (x1, 0, z1), (x1, -d, z1), (x, -d, z), mat, tint=140, lod=FINE)
    return draw


ARCH = arched(9.27, 12.32, extra=rim(2.09, 3.05 + R0, R0, key=(.24, .32, -.01, .46, .07)))
TALL = arched(9.27, 12.42, 1.07, extra=rim(2.14, 3.15 + 1.07, 1.07, .22))


def plain(*sides):
    """Sash windows that nobody passes close by: their glazing bars are drawn without depth."""
    for f in sides: f._high = lambda o: not o["op"].div_x


def quoins(b, w, corners, rows, long=.78, short=.54, out=.02, top=99, seed=1, mat=V, tint=112):
    """Corner stones of blue-grey marble, one to a course. On the east and west faces the stones of the odd courses are long, on the north and south faces the others
    (f1, aa2). rows: joints from below. Near by every stone is its own cut, with a dark joint; farther off a strip with the ends of the long ones."""
    rng = np.random.default_rng(seed); n = len(w.sides); e_ = .003
    for c in corners:
        f, g = w[c], w[(c - 1) % n]; o = (f.out + g.out) * out; q = f.a + o; R = [(z0, min(z1, top), odd) for z0, z1, odd in rows if z0 < top]; zz, zt = R[0][0], R[-1][1]
        def sheet(s, d, nn, a0, a1, z0, z1, m, t, lod, uv=None, back=0.0): A, B = q + d * a0 - s.out * back, q + d * a1 - s.out * back; A, B = (A, B) if nn else (B, A); b.quad((*A, z0), (*B, z0), (*B, z1), (*A, z1), m, uv=uv, tint=t, lod=lod)
        for s, d, nn, L in ((f, f.dir, 1, f.L), (g, -g.dir, 0, g.L)):
            k0 = min(short, L - .03) + out; k1 = min(long, L - .03) + out; ew = abs(s.out[0]) > .5
            for z0, z1, odd in R:
                a = k1 if ew == bool(odd) else k0; mid = cut(rng); t = int(np.clip(tint + rng.integers(-20, 21), 0, 255)); uv = np.array([(0, -.21), (a, -.21), (a, .21), (0, .21)]) + mid + (0 if nn else [-a, 0]); sheet(s, d, nn, 0, a, z0 + e_, z1 - e_, mat, t, FINE, uv)
                e = q + d * a; r = e - s.out * out; k = q + d * k0; kk = k - s.out * out; E = [(*e, z0), (*r, z0), (*r, z1), (*e, z1)]; b.poly(E if nn else E[::-1], mat, tint=t - 10, lod=FINE) if z0 < 13 else None
                if a > k0 + .05:
                    if long > .7 and z1 < 11.5: sheet(s, d, nn, k0, a, z0, z1, mat, t, (1,))
                    for z, up in ((z0, 0), (z1, 1)) if z0 < 11.4 else (): T = [(*k, z), (*e, z), (*r, z), (*kk, z)]; T = T if nn else T[::-1]; b.poly(T if up else T[::-1], mat, tint=t - 16 if up else 60, lod=FINE)
            sheet(s, d, nn, 0, k0, zz, zt, "limestone_plain", 40, FINE, back=.008); sheet(s, d, nn, 0, k0, zz, zt, mat, tint, (1,)); sheet(s, d, nn, 0, (k0 + k1) / 2, zz, zt, G, 70, FAR, back=-out)


def belt(f, u0, u1, z0, z1, out=.025, mat=G, tint=108, far=False):
    """Flat course of grey marble with a thin dark joint under it."""
    with f.on() as p:
        p.box(u0, u1, -out, 0, z0, z1, mat, skip="BLR", tint=tint, lod=FINE, bevel=0); p.quad((u0, -out, z0), (u1, -out, z0), (u1, -out, z1), (u0, -out, z1), mat, tint=tint, lod=(1,))
        p.quad((u0, -.007, z0 - .02), (u1, -.007, z0 - .02), (u1, -.007, z0), (u0, -.007, z0), "limestone_plain", tint=40, lod=FINE)
        if far: p.quad((u0, -.06, z0), (u1, -.06, z0), (u1, -.06, z1), (u0, -.06, z1), mat, tint=tint, lod=FAR)


BASEMOULD = Profile(-.012, 0).to(.05, 0).to(.05, .165).to(.030, .175).to(.030, .19).to(.05, .20).cyma(.055, .075, n=2).to(.115, .30).to(.115, .325).to(-.012, .345)


# ---------------------------------------------------------------------------------------------- roofs
def capped(b, *a, court=False, **k):
    """A tiled roof whose ridge tiles are longer and simpler than usual; nobody comes nearer than ten metres. court: leave out the edge strips inside the court."""
    k.setdefault("valley", "roof_metal_rose"); r = b.roof(*a, **k); r._cap = lambda p, q: Roof._cap(r, p, q, .11, .80, 2)          # a thin pale line in photograph 138; the brown metal of the kit flashes orange in the sun
    def ends(*u):
        quad = b.quad; b.quad = lambda A, B, C, D, m, **v: None if m == TILE and abs(A[1] - B[1]) < 1e-6 and -.9 < A[1] < 12 else quad(A, B, C, D, m, **v)
        try: Roof._tile_edges(r, *u)
        finally: del b.quad
    if court:          # the kit leaves out ridge tiles over a hole, but not the metal of a valley: it hung in the air over the court
        lines = r.lines; free = lambda s: not any(_inside(h, ((s[0] + s[1])[:2] / 2)[None])[0] for h in r.holes)
        def kept(tiled=False): L = lines(tiled); L["valley"] = [s for s in L["valley"] if free(s)]; return L
        r._tile_edges, r.lines = ends, kept
    return r


def gutter(tile, rise, trough, apron, up, light, dark):
    """Gutter laid into the slope: a strip of tiles at the eave, a lip, a dark trough and a light sheet that leads up to the field of the roof. Widths measured in 138, the aerial of 2025 and, for the hall, 072."""
    return [stage(run=tile, rise=rise), stage(run=.02, rise=.05, mat=light), stage(run=.02, rise=-.06, mat=dark), stage(run=trough, rise=.0, mat=dark), stage(run=apron, rise=up, mat=light)]


STEP = [(.02, .01), (.02, -.17), (-.27, -.14), (-.80, .01)]


def eave(b, r, w, path, zs, quads, edges, step=.59, bare=()):
    """Level dark soffit on a row of small stepped brackets, copper board under the tile ends (002, 072, am_491). path: the outer edge from its start to its end; bare: its sections without the row of tile ends."""
    for q in quads: b.poly([(*v, zs) for v in q][::-1], SOF, tint=100)
    zt = r.z; h = zt - .05 - zs
    b.sweep(path, Profile(0, 0).to(0, h - .05).to(-.02, h - .04).to(-.02, h), COP, z=zs, min_out=(0, 0, 0), tol=(0, .02, .1), caps=False)
    for i, (p, q) in enumerate(zip(path, path[1:])):               # the thickness of the tiles: without it one looks from the air over the copper board through the whole house
        for lod, h1 in ((FINE, .006), ((1, 2), 0.))[0 if i in bare else 1:]: b.quad((*p, zt - .055), (*q, zt - .055), (*q, zt + h1), (*p, zt + h1), TILE, tint=r.tint, lod=lod)
    for e, p, rot, d in r.along(w, step, ends=.45, edges=edges):
        if d > 1.6: continue
        with b.at(p[0], p[1], zs, rot=rot, lod=FINE) as q:
            V = [(d + y * d / .92, z) for y, z in STEP]
            for x in (-.06, .06): F = [(x, y, z) for y, z in V]; face(q, F, (x, 0, 0), SOF, tint=86, lod=FINE)
            for (y0, z0), (y1, z1) in zip(V[1:], V[2:]): q.quad((-.06, y1, z1), (.06, y1, z1), (.06, y0, z0), (-.06, y0, z0), SOF, tint=80, lod=FINE)


# ---------------------------------------------------------------------------------------------- the block of 1950
ROWS = [(8.24, 8.66, 1), (8.66, 9.08, 0), (9.08, 9.69, 1), (9.69, 10.11, 0), (10.11, 10.53, 1), (10.53, 10.95, 0), (10.95, 11.36, 1), (11.36, 11.78, 0), (11.78, 12.20, 1), (12.20, 12.61, 0), (12.61, 13.03, 1), (13.03, 13.45, 0), (13.45, 13.86, 1), (13.86, 14.28, 0),
        (14.28, 14.68, 1), (14.68, 15.03, 1), (15.03, 15.40, 1), (15.40, 15.80, 0), (15.80, 16.40, 1), (16.40, 16.80, 0), (16.80, 17.22, 1), (17.22, 17.62, 0), (17.62, 18.02, 1)]
RINGB = [(21.9, -14.6), (45.12, -14.6), (45.12, -3.98), (44.57, -3.98), (44.57, 13.9), (45.12, 13.9), (45.12, 24.46), (21.9, 24.46), (21.9, 11.14), (30.67, 11.14), (30.67, 0.0), (21.9, 0.0)]


HOOD = Profile(0, 0).to(.03, 0).to(.10, .10).to(.235, .115).to(.24, .175).to(.29, .235).to(0, .265)


def lintel_hood(p, z=11.50, a=1.02, mat=G):
    """Straight hood on a small moulding over the windows of the main floor."""
    p.sweep([(-a + .26, .0), (-a + .26, -.001), (a - .26, -.001), (a - .26, .0)], HOOD, mat, z=z, tint=34, lod=FINE, bevel=0); p.box(-a + .02, a - .02, -.27, 0, z + .08, z + .26, mat, skip="B", tint=34, lod=(1,), bevel=0)


def block(b):
    w = b.walls(BLOCK, z1=[18.12] * 8 + [18.72, 18.90, 18.74, 18.12], z0=[4.2] * 12, mat=M, name="block of 1950", uv0=(0, 0))
    lay = Courses((7.9, .42), (8.24, .42), (9.27, .4162), (15.03, .385), (15.97, .4125))
    for f in w: f.uv0 = lay
    w.zone(-9, 7.9, STU); w.zone(7.9, 8.24, G)
    for z0, z1 in ((9.08, 9.27), (14.68, 15.03), (15.80, 15.97)): w.zone(z0, z1, G, 108)
    S, E1, J1, E2, J2, E3, N, WN, C1, C2, C3, WS = w; plain(*w)
    y = lambda f, v: f.u_of(f.a[0], v); x = lambda f, v: f.u_of(v, f.a[1])
    pair = lambda f, u, op, z: [f.put(op, u + s * .615, z) for s in (-1, 1)]
    # south and east: the same rows of windows
    for f, us in ((S, [x(S, 33.6 + 3.882 * k) for k in range(-2, 3)]), (E1, [y(E1, v) for v in (-11.19, -7.31)]), (E3, [y(E3, v) for v in (17.13, 21.05)])):
        for u in us:
            f.put(W3, u, 15.97); f.put(W2, u, 12.62); f.put(W1, u, 9.28)
            with f.on(u) as p: lintel_hood(p)
            g = b.ground(*f.point(u, .4)); pair(f, u, LOW, 6.48) if g < 6.25 else pair(f, u, CUT, 6.98)
    for v in (-3.32, .84, 4.99, 9.10, 13.23): E2.put(W3, y(E2, v), 15.97)
    for v in (-3.32, 13.23): E2.put(TALL, y(E2, v), 9.27); pair(E2, y(E2, v), CUT, 6.98)
    # north: the raised wing hides the lower rows west of x = 36.2
    for v in (41.0, 37.6, 35.0, 32.45, 30.1, 26.35): N.put(W3, x(N, v), 15.97)
    for v in (41.0, 37.55):
        N.put(W2, x(N, v), 12.62); N.put(W1, x(N, v), 9.28)
        with N.on(x(N, v)) as p: lintel_hood(p)
    # west faces of the two arms
    for v in (-10.4, -7.5, -4.5): WS.put(W3, y(WS, v), 15.97)
    WS.put(W2, y(WS, -10.3), 12.62); WS.put(W1, y(WS, -10.3), 9.28); pair(WS, y(WS, -10.3), LOW, 6.48)
    with WS.on(y(WS, -10.3)) as p: lintel_hood(p)
    for v in (21.4, 17.1): WN.put(W3, y(WN, v), 15.97)
    for f, v in ((WS, -6.9),): f.put(Window(.75, .36, Louver(pitch=.07, mat="paint_grey", blade=.045), depth=.05, frame=.04, mat=WP, lod2=False), y(f, v), 13.98)
    # belts between the corner stones, water table
    odd = {9.08: 1, 14.68: 1, 15.80: 1}
    for f, q0, q1, zmin in ((S, 1, 1, 0), (E1, 1, 1, 0), (E2, 0, 0, 0), (E3, 1, 1, 0), (N, 1, 1, 0), (WN, 1, 1, 14), (WS, 1, 1, 0)):
        for z0, z1 in ((9.08, 9.27), (14.68, 15.03), (15.80, 15.97)):
            if z0 < zmin: continue
            q = .80 if (abs(f.out[0]) > .5) else .56
            spans = [(q * q0, f.L - q * q1)]
            if f is E2 and z0 < 15: spans = [(0, y(E2, -1.6)), (y(E2, 11.6), f.L)]
            if f is N and z0 < 15: spans = [(q, x(N, 36.15))]
            for u0, u1 in spans: belt(f, u0, u1, z0, z1, far=z0 == 14.68)
    w.band(7.90, BASEMOULD, G, sides=[S, E1, J1, E2, J2, E3, N, WS], gaps=[(E2, y(E2, -1.6), y(E2, 11.6)), (N, x(N, 36.15), N.L), (WS, 0, y(WS, -8.55))], tint=104, min_out=(0, .04, .2))
    # fillet of white marble under the soffit
    w.band(17.98, Profile(-.012, 0).to(.03, 0).to(.03, .04).cyma(.035, .05, n=1).to(.075, .14).to(-.012, .14), M, sides=[S, E1, J1, E2, J2, E3, N, WN, WS], min_out=(0, .04, .2), tint=122)
    quoins(b, w, (0, 1, 2, 5, 6, 7), ROWS)
    quoins(b, w, (8, 11), [r for r in ROWS if r[0] >= 13.8], seed=4)
    # roof: hips on the three arms, cut off along the walls of the court
    cutout = [(23.0, -1.0), (23.24, -1.28), (32.06, -1.28), (32.06, 12.40), (23.24, 12.40), (23.0, 12.07)]
    r = capped(b, RINGB, 18.42, stages=gutter(.80, .28, .20, .34, .19, "galvanized", "roof_metal_dark") + [stage(pitch=21.65)], pitches={0: 20.18, 6: 22.6, 8: 22.6, 10: 21.5}, holes=[cutout], mat=TILE, name="block", tiles=dict(seg=2, skip=(6, 7)), court=True)
    R, Q = RINGB, BLOCK; quads = [[R[i], R[(i + 1) % 12], Q[(i + 1) % 12], Q[i]] for i in (0, 1, 2, 3, 4, 5, 6)]
    quads += [[R[11], R[0], Q[0], Q[11]], [R[11], Q[11], (23.0, -1.0), (23.0, 0.0)], [R[7], R[8], Q[8], Q[7]], [R[8], (23.0, 11.14), (23.0, 11.92), Q[8]]]
    path = [(23.0, 0.0), R[11]] + R[:9] + [(23.0, 11.14)]
    eave(b, r, w, path, 18.13, quads, [0, 1, 3, 5], bare=(0, 8, 9, 10))
    # cut faces of the wide eaves at the court, dark drip edge along the court
    for y0, d in ((0.0, -1), (11.14, 1)):
        k = 1.0 if d < 0 else .953; pf = [(0, 18.13), (0, 18.42), (.80, 18.70), (.82, 18.75), (.84, 18.69), (1.0, 18.69), (1.0, 18.13)]
        face(b, [(23.0, y0 + d * k * a, z) for a, z in pf], (1, 0, 0), COP)
    for q in ([(23.0, 12.07, 18.75), (32.06, 12.07, 18.75), (32.15, 12.62, 18.955), (23.38, 12.62, 18.955)], [(23.38, -1.48, 18.955), (32.15, -1.48, 18.955), (32.06, -1.0, 18.76), (23.0, -1.0, 18.76)], [(32.06, 12.07, 18.90), (32.06, -1.0, 18.90), (32.15, -1.48, 18.955), (32.15, 12.62, 18.955)], [(32.06, 12.07, 18.75), (32.06, 12.07, 18.90), (32.15, 12.62, 18.955)], [(32.06, -1.0, 18.76), (32.15, -1.48, 18.955), (32.06, -1.0, 18.90)]): b.poly(q, TILE)   # over the court the tiles run down to the edge
    drip = Profile(-.16, .03).to(.05, -.02).to(.05, -.14).to(.0, -.14)
    for a, c, z in (((23.0, 11.92), (32.06, 11.92), 18.74), ((32.06, 11.92), (32.06, -1.0), 18.90), ((32.06, -1.0), (23.0, -1.0), 18.745)): b.sweep([a, c], drip, COP, z=z, lod=MID, min_out=(0, 0, .3))
    b.quad((32.06, 12.08, 18.72), (32.06, 11.90, 18.72), (32.06, 11.90, 18.92), (32.06, 12.08, 18.92), COP, lod=MID)          # end of the higher edge in the corner
    return w, r


# ---------------------------------------------------------------------------------------------- the old dining hall
RINGH = [(-12.75, -15.25), (5.78, -15.25), (5.78, 24.75), (-12.75, 24.75), (-12.75, 11.47), (-17.35, 11.47), (-17.35, -1.96), (-12.75, -1.96)]
ROWH = [(8.24, 8.66, 1), (8.66, 9.08, 0), (9.08, 9.69, 1)] + [(9.27 + .4175 * k, 9.27 + .4175 * (k + 1), (k + 1) % 2) for k in range(1, 11)]
ARCHES = (-8.415, -3.48, 1.455)


def hall(b):
    w = b.walls(HALL, z1=14.62, z0=[4.2, 4.2, 6.4, 6.2, 6.2, 6.2, 6.2, 5.2], mat=M, name="dining hall")
    lay = Courses((7.9, .42), (8.24, .42), (9.27, .4175))
    for f in w: f.uv0 = lay
    w.zone(-9, 7.9, STU); w.zone(7.9, 8.24, G); w.zone(9.08, 9.27, G, 108); w.zone(13.98, 14.45, PK)
    S, E, N, Wn, Bn, Bw, Bs, Ws = w; plain(S); y = lambda f, v: f.u_of(f.a[0], v); x = lambda f, v: f.u_of(v, f.a[1])
    for k in range(3): Ws.put(ARCH, y(Ws, AX - 7.82 - 3.96 * k), 9.27); Wn.put(ARCH, y(Wn, AX + 7.82 + 3.96 * k), 9.27)
    for v in ARCHES: S.put(ARCH, x(S, v), 9.27); N.put(ARCH, x(N, v), 9.27)
    E.put(ARCH, y(E, -11.0), 9.27)
    small = Window(.75, 1.22, Sash(2, 2, 2), depth=.14, frame=.05, sill=dict(h=.09, out=.05, ext=.05, mat=STU), use="office", lod2=False)
    for v in ARCHES:
        for s in (-1, 1):
            if v == ARCHES[0] and s < 0: continue
            S.put(small, x(S, v + s * .65), 6.70)
    DOORS = Door(1.62, 2.62, leaves=1, leaf=Leaf("g", (1,), stile=.13, kick=.25, handle="pull"), side=.45, transom=.42, mat=WP, frame=.06, mullion=.10, depth=.14, use="lobby")
    S.put(DOORS, x(S, -9.53), 5.20)
    # belts, water table, entablature with the frieze of orange pink marble
    for f, q0, q1 in ((S, 1, 1), (E, 1, 0), (N, 1, 1), (Wn, 1, 0), (Bn, 0, 1), (Ws, 0, 1), (Bs, 1, 0)):
        q = .71 if abs(f.out[0]) > .5 else .51; belt(f, q * q0, (f.L if f is not E else y(E, -8.55)) - q * q1, 9.08, 9.27)
    belt(E, y(E, 19.12), E.L - .7, 9.08, 9.27)
    w.band(7.90, BASEMOULD, G, gaps=[(E, y(E, -8.55), y(E, 19.12)), (Bw, Bw.L / 2 - 1.95, Bw.L / 2 + 1.95)], tint=104, min_out=(0, .04, .2))
    w.band(13.86, Profile(-.012, 0).to(.02, 0).to(.02, .035).cyma(.035, .05, n=1).to(.07, .10).to(.07, .12).to(-.012, .13), G, gaps=[(E, y(E, -8.55), y(E, 19.12))], tint=128, min_out=(0, .04, .2))
    w.band(14.44, Profile(-.012, 0).to(.02, 0).to(.02, .03).cyma(.05, .07, n=1).to(.08, .16).to(-.012, .16), G, gaps=[(E, y(E, -8.55), y(E, 19.12))], tint=128, min_out=(0, .04, .2))
    quoins(b, w, (0, 1, 2, 3, 5, 6), ROWH, long=.69, short=.49, seed=9)
    r = capped(b, RINGH, 14.87, stages=gutter(.56, .15, .18, .24, .17, "roof_metal_rose", "copper_brown") + [stage(pitch=22.4)], pitches={4: 19.6, 6: 19.6}, mat=TILE, name="dining hall", tiles=dict(seg=2, skip=(1,)))
    R, Q = RINGH, HALL; eave(b, r, w, R + [R[0]], 14.60, [[R[i], R[(i + 1) % 8], Q[(i + 1) % 8], Q[i]] for i in range(8)], [0, 2, 3, 4, 5, 6, 7], bare=(1,))
    return w, r


# ---------------------------------------------------------------------------------------------- connection, roof room, low wing
def connection(b):
    x0, x1, ys, yn = 4.85, 22.95, -8.55, 19.12; zt = 13.98
    f = b.walls([(x0, ys), (x1, ys)], z1=zt, z0=4.2, mat=M, closed=False, name="connection, south")[0]; g = b.walls([(x1, yn), (x0, yn)], z1=zt, z0=6.2, mat=M, closed=False, name="connection, north")[0]
    lay = Courses((7.9, .42), (8.24, .42), (9.27, .4175)); f.uv0 = g.uv0 = lay
    for q in (f, g): q.zone(-9, 7.9, STU); q.zone(7.9, 8.24, G); q.zone(9.09, 9.29, G, 108); q.zone(13.84, 14, G)
    r = 1.047; op = Window(2 * r, 12.50 - 8.24, Fixed(1, 1, .02), div_x=[-.51, .51], fan=Fan(rings=(), spokes=(), bar=.20, n=10), shape="round", frame=.09, mullion=.22, depth=.20, use="lobby", segs=(12, 6, 6), extra=rim(2 * r, 12.50 - 8.24, r, .206, key=(.20, .31, -.01, .51, .06)))
    low = Window(1.50, 2.54, Fixed(1, 1, .03), div_x=[0], mullion=.42, frame=.07, depth=.10, use="office", lod2=False)
    xs = [13.81 + 3.004 * k for k in range(-2, 3)]
    for v in xs: f.put(op, f.u_of(v, 0), 8.24); f.put(low, f.u_of(v, 0), 4.95)
    cuts = [x0] + [v for q in xs for v in (q - r - .206, q + r + .206)] + [x1]
    for a, c in zip(cuts[0::2], cuts[1::2]): belt(f, f.u_of(a, 0), f.u_of(c, 0), 9.09, 9.29)
    f.run.band(7.90, BASEMOULD, G, tint=104, min_out=(0, .04, .2)); g.run.band(7.90, BASEMOULD, G, tint=104, min_out=(0, .04, .2))
    with f.on(f.u_of(13.80, 0)) as p: p.letters("ALUMNI  MEMORIAL", .30, "limestone_plain", z=13.27, y=-.004, width=5.70)
    g.put(arched(9.27, 11.45, 1.0, extra=rim(2.0, 3.18, 1.0, .2)), g.u_of(8.5, 0), 9.27)
    for y0, y1, z0, z1 in ((ys + .02, 5.5, 13.51, 13.73), (5.5, yn - .02, 13.73, 13.52)):                                                 # two slopes of 1.6 % (lidar), white sheets laid across them (aerial of 2025)
        b.quad((x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1), "roof_membrane", tint=112, uv=[(y0, -x0), (y0, -x1), (y1, -x1), (y1, -x0)])
        b.quad((x0 + .02, y0, z0 - .02), (x0 + .02, y1, z1 - .02), (x0 + .02, y1, z1 + .28), (x0 + .02, y0, z0 + .28), "roof_membrane", tint=128, lod=MID)
    for y0, y1 in ((ys - .03, ys + .36), (yn - .36, yn + .03)): b.box(x0, x1, y0, y1, 13.84, zt, "marble_white", skip="LRD", tint=128, lod=MID); b.box(x0, x1, y0 + .04, y1 - .04, 13.4, 13.85, M, skip="LRTD", lod=MID)
    return f, g


def roof_room(b):
    """Low room on the flat roof inside the U: white panels between brown posts, six louvres to the west (drone picture); its roof rises 0.3 m to the east (lidar)."""
    x0, x1, y0, y1 = 20.3, 32.05, -1.9, 12.0; zt = 16.42
    w = b.walls([(22.9, y1), (x0, y1), (x0, y0), (22.9, y0)], z1=zt, z0=13.3, mat="stucco_bright", closed=False, name="roof room")
    N, W, S = w; plain(W, S)
    for k in range(6): W.put(Window(1.04, 2.05, Louver(pitch=.13, mat="paint_grey"), depth=.07, frame=.05, mat=WP, lod2=False), W.u_of(x0, 8.24 - 1.24 * k), 13.94)
    S.put(Window(1.16, 1.50, Louver(pitch=.12, mat="paint_grey"), div_x=[0], depth=.06, frame=.05, mat=WP, lod2=False), S.u_of(21.72, y0), 14.26)
    for f, us in ((W, (.05, W.u_of(x0, 8.98), W.u_of(x0, 1.30), W.L - .05)), (S, (.05,))):
        with f.on(lod=MID) as p: [p.box(u - .05, u + .05, -.025, 0, 13.6, zt - .06, "copper_brown", skip="BTD", bevel=0) for u in us]
    b.quad((x0, y0, 16.42), (x1, y0, 16.68), (x1, y1 - .1, 16.68), (x0, y1 - .1, 16.42), "roof_membrane", tint=114)
    b.sweep([(23.0, y1), (x0, y1), (x0, y0), (23.0, y0)], Profile(0, 0).to(.04, 0).to(.04, .10).to(-.12, .12).to(-.12, -.05), "copper_brown", z=zt - .08, lod=MID, min_out=(0, .02, .3))


def wing(b):
    """Low wing on the north, raised by a storey after 1960: two boxes with a flat roof."""
    W2E = Window(.82, 1.62, Sash(2, 2, 2), depth=.12, frame=.06, sill=dict(h=.10, out=.05, ext=.05, mat=G), use="office")
    path = [(36.15, 23.46), (36.15, 39.9), (25.2, 39.9), (25.2, 30.5), (20.1, 30.5), (20.1, 23.46), (22.95, 23.46)]
    w = b.walls(path, z1=15.97, z0=5.6, mat=STU, closed=False, name="north wing"); E, N, W, N2, W2, S2 = w; plain(*w); ends = {E: (0, .025), N: (-.025, .025), W: (-.025, 0), N2: (0, .025), W2: (-.025, .025), S2: (-.025, 0)}
    w.zone(7.9, 11.5, M); w.zone(11.50, 11.85, G, 120); [W.put(W2E, W.u_of(25.2, v), 12.45) for v in (31.3, 34.65)]; W.put(Window(1.2, .9, Louver(pitch=.10, mat="aluminium", blade=.05), depth=.06, frame=.05, mat=WP, lod2=False), W.u_of(25.2, 36.6), 9.6)
    for z0, z1 in ((11.50, 11.85),):
        for f, (e0, e1) in ends.items(): belt(f, e0, f.L + e1, z0, z1, tint=120)
    tri = Window(1.82, 2.15, Sash(2, 2, 2), div_x=[-.42, .42], lights={(0, 0): Sash(1, 2, 2), (2, 0): Sash(1, 2, 2)}, frame=.06, mullion=.10, depth=.12, sill=dict(h=.12, out=.05, ext=.06, mat=G), use="office")
    for v in (25.9, 31.4, 36.9): E.put(tri, E.u_of(36.15, v), 9.35); E.put(W2E, E.u_of(36.15, v), 12.85)
    for v in (33.0, 28.4): N.put(tri, N.u_of(v, 39.9), 9.35); N.put(W2E, N.u_of(v, 39.9), 12.85)
    for v in (25.08, 28.95): W2.put(W2E, W2.u_of(20.1, v), 12.45)
    b.flat_roof([(36.15, 23.5), (36.15, 39.9), (25.2, 39.9), (25.2, 30.5), (20.1, 30.5), (20.1, 23.5)], 15.30, "roof_membrane", parapet=.67, thick=.35, wall_mat="roof_membrane", coping=P.coping(.04, .10), coping_mat="marble_plain")
    b.poly([(x, y, 15.80 - .0275 * (x - 20.4)) for x, y in ((35.80, 23.85), (35.80, 39.55), (25.55, 39.55), (25.55, 30.15), (20.45, 30.15), (20.45, 23.85))], "roof_membrane", tint=140)
    # corner between the wing and the connection: a flat roof at 12.25 and machines on a lower one (lidar, aerial photograph); its walls are guesses
    c = b.walls([(20.1, 23.46), (17.6, 23.46), (17.6, 19.12)], z1=12.34, z0=6.2, mat=STU, closed=False, name="service corner"); d = b.walls([(17.6, 22.9), (13.9, 22.9), (13.9, 19.12)], z1=10.36, z0=6.2, mat=STU, closed=False, name="machine deck")
    c[0].put(Door(1.82, 2.13, leaves=2, leaf=Leaf("p", (), handle="lever"), mat="paint_grey", frame=.06, depth=.12, use="office", kind="service"), 1.42, 7.40); c[1].put(Window(.95, 1.3, Sash(2, 2, 2), depth=.12, frame=.06, sill=dict(h=.10, out=.05, ext=.05, mat=G), use="office"), 1.7, 10.2)
    d[0].put(Window(1.5, 1.1, Louver(pitch=.10, mat="aluminium", blade=.05), depth=.06, frame=.05, mat="paint_grey", lod2=False), 1.9, 7.75)
    b.flat_roof([(20.1, 19.15), (22.95, 19.15), (22.95, 23.46), (17.6, 23.46), (17.6, 19.15)], 12.24, "roof_membrane", tint=100); b.flat_roof([(13.9, 19.15), (17.6, 19.15), (17.6, 22.9), (13.9, 22.9)], 10.18, "roof_membrane_grey")
    b.sweep([(20.1, 23.46), (17.6, 23.46), (17.6, 19.12)], Profile(0, 0).to(.05, 0).to(.05, .12).to(-.25, .13).to(-.25, -.1), "bronze_dark", z=12.29, lod=MID, min_out=(0, .02, .3)); b.sweep([(17.6, 22.9), (13.9, 22.9), (13.9, 19.12)], Profile(0, 0).to(.05, 0).to(.05, .10).to(-.2, .11).to(-.2, -.1), "metal_panel_light", z=10.31, lod=MID, min_out=(0, .02, .3))
    return w


# ---------------------------------------------------------------------------------------------- south side: bed walls, sloping walk with railings
def grounds(b):
    """White walls along the walk that falls from the west plaza to the south terrace, black railings, curbs of the planted beds (drone picture)."""
    WALK = ([-20.6, -18, -15, -11, -4, 1, 5], [6.62, 6.5, 6.35, 6.1, 5.9, 5.7, 5.5]); z = lambda x, d=0.0: float(np.interp(x, *WALK)) + d; k = dict(thick=.30, base=4.3, coping=.09, coping_mat="limestone_plain", over=.03)
    b.garden_wall([(-20.9, -16.6), (-11.4, -16.6), (-11.4, -14.3)], [7.08, 6.93, 6.93], STU, **k)
    b.garden_wall([(x, -19.15) for x in (-20.6, -18, -15, -11, -4, 1.0, 3.0)], [z(x, .13) for x in (-20.6, -18, -15, -11, -4, 1.0, 3.0)], STU, **k); b.garden_wall([(x, -16.72) for x in (-11.25, -4, 1.0, 2.2)], [z(x, .15) for x in (-11.25, -4, 1.0, 2.2)], STU, **{**k, "thick": .22})
    for y, xs, d in ((-19.15, (-20.4, -15, -11, -4, 2.8), .13), (-16.72, (-11.1, -4, 2.0), .15)): 
        L = [(x, y, z(x, d)) for x in xs]
        with b.at(0, 0, 0, lod=FINE) as p: p.handrail(L, h=.95, mat=IRON, kind="pickets", post=1.2, spacing=.18, collide=True)
        for h in (.08, .95): b.bar([(*q[:2], q[2] + h) for q in (L[0], L[-1])], .05, .03, IRON, lod=(1,))
        for x in np.linspace(xs[0], xs[-1], int((xs[-1] - xs[0]) / 1.9)): b.quad((x - .03, y, z(x, d)), (x + .03, y, z(x, d)), (x + .03, y, z(x, d + .95)), (x - .03, y, z(x, d + .95)), IRON, lod=(1,)); b.quad((x + .03, y, z(x, d)), (x - .03, y, z(x, d)), (x - .03, y, z(x, d + .95)), (x + .03, y, z(x, d + .95)), IRON, lod=(1,))
    curb = Profile(-.08, -.25).to(-.08, .11).to(-.06, .13).to(.06, .13).to(.08, .11).to(.08, -.25)
    for path in ([(-18.45, .42, 6.88), (-19.85, .6, 6.88), (-20.5, -3.1, 6.85), (-20.9, -8.4, 6.76), (-20.7, -13.0, 6.67), (-20.9, -16.4, 6.60)], [(-18.45, 9.35, 6.88), (-19.9, 10.5, 6.90), (-20.65, 14.4, 6.98), (-20.3, 20.0, 7.05), (-19.8, 24.0, 7.12), (-19.2, 26.6, 7.15), (-18.2, 28.6, 7.18), (-16.6, 29.8, 7.2), (-14.3, 30.8, 7.2), (-6.0, 30.8, 7.25)]): b.sweep(path, curb, "concrete_smooth", lod=MID, min_out=(0, 0, 0), tol=(0, .03, .1))


# ---------------------------------------------------------------------------------------------- east entrance block
W1E = Window(1.13, 1.99, Sash(3, 2, 2), extra=casing(1.13, 1.99), **SASH)


def entrance_block(b):
    x0, x1, y0, y1 = 43.57, 48.39, EX - 6.6, EX + 6.6
    w = b.walls([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z1=15.14, z0=4.2, mat=M, closed=False, name="east entrance"); S, F, N = w; plain(S, N)
    lay = Courses((7.83, .39), (8.20, .41), (9.22, .4183))
    for f in w: f.uv0 = lay
    w.zone(-9, 7.83, STU); w.zone(7.83, 8.12, G, 100); w.zone(9.02, 9.22, G, 100); w.zone(14.24, 14.72, G, 104); w.zone(14.72, 15.2, "marble_white", 116)
    quoins(b, w, (1, 2), [(8.12, 8.60, 1), (8.60, 9.02, 0), (9.02, 9.22, 1)] + [(9.22 + .4183 * k, 9.22 + .4183 * (k + 1), k % 2) for k in range(12)], long=.90, short=.90, out=.045, seed=21, tint=104)
    for s in (-1, 1):
        F.put(W1E, F.L / 2 + s * 3.84, 9.22); F.put(Window(.98, 1.52, Sash(4, 2, 2), depth=.12, frame=.06, use="office", lod2=False), F.L / 2 + s * 3.84, 6.31)
        with F.on(F.L / 2 + s * 3.84) as p: lintel_hood(p, z=11.44)
    for f in (S, N):
        u = f.u_of(45.9, 0); f.put(W1E, u, 9.22)
        with f.on(u) as p: lintel_hood(p, z=11.44)
    b.flat_roof([(x0, y0 + .1), (x1 - .1, y0 + .1), (x1 - .1, y1 - .1), (x0, y1 - .1)], 14.80, "roof_membrane")
    return w


# ---------------------------------------------------------------------------------------------- the two portals
# Both entrances have the same stone frame. It is drawn in the units of the frontal picture am_498, in which the threshold lies at 7.45 and everything is 1 / .963 too large.
JZ = 7.45
class Tone:
    """An opening in another colour: the doors of the east entrance are dark in a white frame."""
    def __init__(self, c, mat): self.__dict__.update(c.__dict__); self.mat = mat


def wood_leaf(rows, stile=.165, mat=GLAZ):
    """Panelled door leaf. rows: (foot, head) of the fields above the floor."""
    L = Leaf("p", (), handle=None, hardware=False)
    def fine(p, x0, x1, z0, z1, y, c):
        R = [(x0 + stile, x1 - stile, z0 + a, z0 + d) for a, d in rows]; p.poly([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], mat, holes=[[(a, y, u), (a, y, v), (d, y, v), (d, y, u)] for a, d, u, v in R], lod=FINE)
        for a, d, u, v in R:
            p.surround([(a, u), (d, u), (d, v), (a, v)], Profile(.012, 0).to(.012, .012).to(-.022, .012).to(-.034, -.016), mat, closed=True, y=y, lod=FINE); k = min(.10, (v - u) * .27); q = .034
            _bevel(p, a + q, d - q, u + q, v - q, k, y + .016, y + .001, mat); p.quad((a + q + k, y + .001, u + q + k), (d - q - k, y + .001, u + q + k), (d - q - k, y + .001, v - q - k), (a + q + k, y + .001, v - q - k), mat, lod=FINE)
        x = x1 if x0 + x1 < 0 else x0; p.box(x - .006, x + .006, y - .012, y, z0, z1, mat, skip="BTD", lod=FINE)
        if x0 + x1 > 0: p.box(x0 + .055, x0 + .10, y - .012, y, z0 + 1.02, z0 + 1.20, "bronze_ochre", skip="B", lod=FINE); p.pipe([(x0 + .078, y, z0 + 1.08), (x0 + .078, y - .055, z0 + 1.08), (x0 + .19, y - .055, z0 + 1.08)], .010, "bronze_ochre", n=(5,), lod=FINE)
    L.fine = fine; L.coarse = lambda p, x0, x1, z0, z1, y, c: None; return L


def glass_leaf(mat="bronze_dark"):
    """Glazed leaf in a dark metal frame, whatever the colour of the frame it hangs in."""
    k = dict(stile=.095, kick=.17, handle="pull", hmat="bronze_dark", plate=False); L = Leaf("g", (), **k)
    def fine(p, x0, x1, z0, z1, y, c): K = Leaf("g", (), **k); K.hand = "right" if x0 + x1 < 0 else "left"; K.fine(p, x0, x1, z0, z1, y, Tone(c, mat))
    def coarse(p, x0, x1, z0, z1, y, c): p.quad((x0, y - .01, z0), (x1, y - .01, z0), (x1, y - .01, z1), (x0, y - .01, z1), mat, lod=(1,)); p.quad((x0 + .1, y - .03, z0 + .17), (x1 - .1, y - .03, z0 + .17), (x1 - .1, y - .03, z1 - .1), (x0 + .1, y - .03, z1 - .1), c.glass, lod=(1,))
    L.fine, L.coarse = fine, coarse; return L


PFAN = Fan(rings=((.34, .024), (.70, .024), (.16, .06)), spokes=((.16, 1, 10, .022),), n=14, bar=.15)
WEST = Door(1.907, 3.602, leaves=2, leaf=wood_leaf([(.31, .87), (1.04, 1.27), (1.48, 2.00), (2.23, 2.43)]), shape="round", fan=PFAN, frame=.085, mat=GLAZ, depth=.27, reveal=G, segs=(24, 12, 6), use="lobby")
EAST = Door(1.907, 3.602, leaves=2, leaf=glass_leaf(), shape="round", fan=PFAN, frame=.105, mat=WP, depth=.27, reveal=G, segs=(24, 12, 6), use="lobby")

ARCHIV = Profile(.20, 0).to(.20, .085).to(.165, .098).to(.15, .07).to(.08, .07).to(.07, .042).to(0, .042)
PBASE = Profile(0, 0).to(.055, 0).to(.055, .125).to(.045, .135).torus(.065, .022, 3).to(.02, .205).to(.018, .235).to(0, .25)
PCAP = Profile(0, 0).to(.022, .01).to(.022, .045).to(.012, .055).to(.012, .115).cyma(.045, .09, True).to(.065, .215).to(.10, .225).to(.10, .30).to(.12, .37).to(0, .37)
CORN = Profile(0, 0).to(.03, 0).to(.03, .045).cyma(.06, .075, True).to(.10, .13).to(.27, .14).to(.27, .23).to(.295, .24).cyma(.07, .10).to(.37, .36).to(0, .38)
JOINTS = (7.70, 7.97, 8.28, 8.65, 8.96, 9.33, 9.64, 10.01, 10.32, 10.69, 11.00, 11.37)


def block_(p, rng, x0, x1, z0, z1, out, g=.028, mat=V, tint=128, sides=True):
    """One rusticated stone of a pilaster with chamfered beds, cut from its own piece of marble."""
    X = [(x0, 0), (x0, -out), (x1, -out), (x1, 0)] if sides else [(x0, -out), (x1, -out)]; I = [(x0 + g, 0), (x0 + g, -out + g), (x1 - g, -out + g), (x1 - g, 0)] if sides else [(x0, -out + g), (x1, -out + g)]
    P = np.array([[(*(b if j in (0, 3) else a), z) for j, z in enumerate((z0, z0 + g, z1 - g, z1))] for a, b in zip(X, I)]); u = np.array([x0 - out, x0, x1, x1 + out] if sides else [x0, x1])
    with own(p, rng, (x0 + x1) / 2, (z0 + z1) / 2) as q: q.grid(P, mat, uv=np.dstack([np.repeat(u[:, None], 4, 1), P[..., 2]]), sharp_u=[1, 2], sharp_v=[1, 2], tint=tint, lod=FINE)


def flutes(p, w0, w1, z0, z1, d0, d1, mat, tint=None, S=((0, .55), (.06, .95), (.20, .92), (.42, .62), (.66, .72), (.86, 1), (1, 1)), n=9):
    """Fluted scroll at the head of an arch: w0, d0 at the bottom, w1, d1 at the top."""
    G_ = np.array([[(x * (w0 + (w1 - w0) * t), -(d0 + (d1 - d0) * t) * k + (.022 if i % 2 else 0), z0 + (z1 - z0) * t) for t, k in S] for i, x in enumerate(np.linspace(-.5, .5, n))]); p.grid(G_, mat, tint=tint, lod=FINE); p.quad(G_[0, 0], G_[-1, 0], G_[-1, -1], G_[0, -1], mat, tint=tint, lod=(1,))
    for i, sx in ((0, -1), (-1, 1)): q = [tuple(v) for v in G_[i]]; face(p, q + [(q[-1][0], 0, q[-1][2]), (q[0][0], 0, q[0][2])], (sx, 0, 0), mat, tint=tint, lod=MID)
    p.quad((-w0 / 2, 0, z0), (w0 / 2, 0, z0), tuple(G_[-1, 0]), tuple(G_[0, 0]), mat, tint=90, lod=FINE); p.poly([(w1 / 2, 0, z1), (-w1 / 2, 0, z1)] + [tuple(v) for v in G_[:, -1]], mat, tint=tint, lod=FINE); p.quad(tuple(G_[0, -1]), tuple(G_[-1, -1]), (w1 / 2, 0, z1), (-w1 / 2, 0, z1), mat, tint=tint, lod=(1,))


def bowl(p, zb, cz, rows, mat, n, lod, tint=None):
    """Arched cornice: rows (radius, out) of its section from the lower edge up, cut off level at zb."""
    P = np.array([[(r * np.sin(t * a), -o, cz + r * np.cos(t * a)) for r, o in rows for a in (np.arccos((zb - cz) / r),)] for t in np.linspace(-1, 1, n + 1)]); p.grid(P, mat, sharp_v=[k for k in range(1, len(rows) - 1) if not (2 <= k + 1 < 4 and len(rows) > 8)], tint=tint, lod=lod)


def portal(b, f, u, z0, west):
    """Door with fan, moulded arch, rusticated pilasters, wedge stones, keystone, tablet, broken cornice and segmental hood (j1, e4, e5)."""
    rng = np.random.default_rng(11 if west else 5); f.put(WEST if west else EAST, u, z0); arc = lambda r, a0, a1, n: [(r * np.cos(t), 10.2 + r * np.sin(t)) for t in np.radians(np.linspace(a0, a1, n))]
    with f.on(u) as q, q.at(0, 0, z0 - JZ * SC, scale=SC) as p:
        p.surround([(.99, JZ)] + arc(.99, 0, 180, 17) + [(-.99, JZ)], ARCHIV, G, tint=138, lod=MID, bevel=0, path_tol=(0, .02, .1))
        # pilasters and the thin layer beside them
        for s in (-1, 1):
            a, d = sorted((s * 1.29, s * 1.93)); c, e = sorted((s * 1.18, s * 1.30))
            for z, z1 in zip(JOINTS, JOINTS[1:]):
                t = int(np.clip(rng.normal(130, 16), 95, 170)); block_(p, rng, a, d, z, z1, .15, tint=t)
                if z1 <= 10.33: block_(p, rng, c, e, z, z1, .075, tint=t, sides=False)
            p.box(c, e, -.075, 0, JZ, 7.70, G, skip="BD", lod=FINE); path = [(a, 0), (a, -.15), (d, -.15), (d, 0)]
            p.sweep(path, PBASE, G, z=JZ, tint=132, bevel=0, lod=MID, min_out=(0, 0, 0)); p.sweep(path, PCAP, G, z=11.375, tint=140, bevel=0, lod=MID, min_out=(0, 0, 0)); p.box(a, d, -.15, 0, JZ, 11.75, V, skip="BTD", lod=COARSE)
            # architrave with drops, fluted block of the frieze
            p.box(a, d, -.145, 0, 11.745, 12.42, G, skip="BTD", tint=128, lod=MID, bevel=0); p.sweep([(a, 0), (a, -.145), (d, -.145), (d, 0)], Profile(0, 0).to(.022, 0).to(.022, .045).to(0, .055), G, z=11.965, tint=146, bevel=0, lod=FINE)
            for k in range(6): p.box(a + .14 + k * .062, a + .178 + k * .062, -.165, -.145, 11.915, 11.965, G, skip="BT", tint=150, lod=FINE, bevel=0)
            for k in range(4): p.box(a + .15 + k * .096, a + .205 + k * .096, -.158, -.145, 12.06, 12.38, G, skip="BD", tint=140, lod=FINE, bevel=0)
        # wedge stones between the arch and the pilasters
        J = [((1.258, 10.704), (1.124, 10.625)), ((1.19, 11.007), (.99, 10.855)), ((1.077, 11.37), (.809, 11.079)), ((.836, 11.645), (.574, 11.23)), ((.473, 11.80), (.366, 11.31))]; ang = lambda v: np.degrees(np.arctan2(v[1] - 10.2, v[0]))
        A = [5.8] + [ang(j[1]) for j in J] + [81.5]; side = lambda i: arc(1.175, A[i], A[i + 1], 3 if i < 4 else 2)[::-1]
        W_ = [[(1.30, 10.32), (1.30, 10.69), J[0][0]] + side(0), [J[0][0], (1.30, 10.69), (1.30, 11.0), J[1][0]] + side(1), [J[1][0], (1.30, 11.0), (1.30, 11.37), J[2][0]] + side(2),
              [J[2][0], (1.077, 11.78), (.90, 11.78), J[3][0]] + side(3), [J[3][0], (.90, 11.78), (.68, 11.82), J[4][0]] + side(4), [J[4][0], (.17, 11.82)] + side(5)]
        for i, w in enumerate(W_ + [[(1.077, 11.37), (1.30, 11.37), (1.30, 11.78), (1.077, 11.78)]]):
            for s in (-1, 1):
                r = [(s * x, z) for x, z in w]; r = r if (s > 0) else r[::-1]; k = sum(x0 * z1 - x1 * z0_ for (x0, z0_), (x1, z1) in zip(r, r[1:] + r[:1])); r = r if k > 0 else r[::-1]; m = np.mean(r, 0)
                with own(p, rng, *m) as o: o.plate(r, .075, V, tint=int(np.clip(rng.normal(130, 14), 95, 165)), bevel=.02, lod=FINE)
        o = [(1.19, 10.0), (1.30, 10.0), (1.30, 12.41), (-1.30, 12.41), (-1.30, 10.0), (-1.19, 10.0)] + arc(1.19, 172, 8, 8); p.poly([(x, -.075, z) for x, z in o], V, tint=130, lod=(1,))
        with p.at(0, -.07, 0) as o: flutes(o, .29, .37, 11.19, 11.80, .13, .19, G, 158)
        # tablet with its ears between two round paterae
        p.box(-1.30, 1.30, -.07, 0, 11.79, 12.42, G, skip="BTDLR", tint=122, lod=FINE, bevel=0); ear = [(-.89, 11.72), (-.73, 11.72), (-.73, 11.87), (.73, 11.87), (.73, 11.72), (.89, 11.72), (.89, 12.34), (-.89, 12.34)]
        p.surround(ear, Profile(.07, .05).to(.07, .125).to(.045, .135).to(.03, .115).to(0, .10), G, closed=True, tint=150, lod=FINE, bevel=0); p.poly([(x, -.10, z) for x, z in ear], "marble_plain" if west else "marble_white", tint=150 if west else 120, lod=MID)
        if west:
            for s in (-1, 1):
                for r, d, r1 in ((.18, .035, .165), (.125, .052, .11), (.06, .075, .035)): p.disc(s * 1.115, -.07, 12.2, r, d, G, 14 if r > .1 else 9, r1=r1)
        else: p.letters("HARLAND", .125, "paint_grey", z=12.12, y=-.103, width=.86); p.letters("CINEMA", .115, "paint_grey", z=11.945, y=-.103, width=.70)
        # cornice that breaks forward over the pilasters, hood on it
        way = [(-1.93, 0), (-1.93, -.15), (-1.27, -.15), (-1.27, -.09), (1.27, -.09), (1.27, -.15), (1.93, -.15), (1.93, 0)]; p.sweep(way, CORN, G, z=12.41, tint=150, lod=(0, 1), bevel=0, min_out=(0, 0, 0)); p.box(-2.4, 2.4, -.5, 0, 12.55, 12.79, G, skip="BD", tint=150, lod=FAR)
        cz = 13.92 - 3.264; full = [(2.84, .10), (2.855, .22), (2.92, .35), (3.02, .42), (3.04, .42), (3.04, .465), (3.145, .465), (3.165, .505), (3.264, .505), (3.30, 0)]
        for s in (-1, 1): face(p, [(s * float(np.sqrt(r * r - (12.79 - cz) ** 2)), -o, 12.79) for r, o in [(2.84, 0)] + full], (0, 0, -1), G, tint=120, lod=(0, 1))      # foot of the hood: seen from below beside the door
        bowl(p, 12.79, cz, full, G, 16, FINE, 150); bowl(p, 12.79, cz, [(2.84, .10), (3.02, .42), (3.04, .47), (3.264, .505), (3.30, 0)], G, 8, (1,), 150); bowl(p, 12.79, cz, [(2.9, .3), (3.264, .505), (3.30, 0)], G, 5, FAR, 150)
        fld = lambda x0, x1, y, m, t, lod: p.poly([(x0, y, 12.79), (x1, y, 12.79)] + [(x, y, cz + np.sqrt(2.86 ** 2 - x * x)) for x in np.linspace(x1, x0, 9)], m, tint=t, lod=lod)
        stone = "marble_banded" if west else V
        with own(p, rng, 0, 13.17) as o: o.poly([(-1.3, -.09, 12.79), (1.3, -.09, 12.79)] + [(x, -.09, cz + np.sqrt(2.86 ** 2 - x * x)) for x in np.linspace(1.3, -1.3, 9)], stone, tint=134, lod=ALL)
        for s in (-1, 1):
            x0, x1 = sorted((s * 1.3, s * 1.87)); r = [(x0, 12.79), (x1, 12.79)] + [(x, cz + np.sqrt(2.86 ** 2 - x * x)) for x in np.linspace(x1, x0, 5)]
            with own(p, rng, s * 1.55, 13.0) as o: o.poly([(x, -.15, z) for x, z in r], stone, tint=120, lod=MID); h = cz + np.sqrt(2.86 ** 2 - 1.3 ** 2); face(o, [(s * 1.3, -.15, 12.79), (s * 1.3, -.09, 12.79), (s * 1.3, -.09, h), (s * 1.3, -.15, h)], (-s, 0, 0), stone, tint=110, lod=FINE)


# ---------------------------------------------------------------------------------------------- windows of the west bay
BAYW = Window(1.146, 1.955, Sash(2, 2, 2, rail=.045), div_x=[0], mullion=.10, frame=.075, depth=.10, reveal=G, use="lobby")
SHELF = Profile(0, 0).to(.035, 0).cyma(.05, .05, True).to(.10, .06).to(.10, .115).to(.13, .145).to(0, .155)
LEVEL = Profile(0, 0).to(.03, 0).to(.07, .04).to(.20, .045).to(.20, .095).to(.225, .105).to(0, .11)
RAKE = Profile(0, 0).to(.05, .03).to(.18, .035).to(.18, .085).to(.23, .135).to(0, .14)


def bay_window(b, f, u, z0=7.50):
    """Window of two pairs of lights between flat strips, pediment above, shelf on fluted consoles and a field of pink marble below (j1, ac1)."""
    rng = np.random.default_rng(int(u * 100) + 7); f.put(BAYW, u, z0 + (9.26 - JZ) * SC)
    with f.on(u) as q, q.at(0, 0, z0 - JZ * SC, scale=SC) as p:
        for s in (-1, 1):
            a, d = sorted((s * .60, s * .815)); cx = s * .7075
            with own(p, rng, cx, 10.4) as o: o.box(a, d, -.035, 0, 9.24, 11.69, V, skip="BTD", tint=128, lod=MID, bevel=0)
            p.box(a + .01, d - .01, -.055, -.035, 11.36, 11.69, G, skip="BT", tint=132, lod=FINE, bevel=0); [p.box(cx - .075 + k * .06, cx - .045 + k * .06, -.055, -.035, 11.29, 11.36, G, skip="BT", tint=140, lod=FINE, bevel=0) for k in range(3)]
            # console with flutes
            pr = [(0, 9.09), (-.15, 9.09), (-.155, 8.98), (-.125, 8.82), (-.085, 8.62), (-.072, 8.44), (-.08, 8.25), (-.055, 8.16), (0, 8.12)]
            p.slab(pr, cx - .125, cx + .125, G, tint=138, lod=FINE); p.box(cx - .125, cx + .125, -.12, 0, 8.14, 9.09, G, skip="BTD", tint=130, lod=(1,), bevel=0)
            for k in (-1, 0, 1): R = np.array([[(cx + k * .076 + e, y - .016, z) for y, z in pr[1:-1]] for e in (-.026, .026)]); p.grid(R, G, flip=True, tint=150, lod=FINE)
        p.box(-.60, .60, -.02, 0, 11.31, 11.69, G, skip="BTLR", tint=122, lod=MID, bevel=0)
        way = lambda a, o: [(-a, 0), (-a, -o), (a, -o), (a, 0)]
        p.sweep(way(.83, .035), LEVEL, G, z=11.69, tint=142, lod=FINE, bevel=0, min_out=(0, 0, 0)); p.sweep(way(.83, .03), SHELF, G, z=9.09, tint=146, lod=FINE, bevel=0, min_out=(0, 0, 0)); [p.box(-.98, .98, -.2, 0, z, z + .13, G, skip="B", tint=144, lod=(1,), bevel=0) for z in (9.1, 11.68)]
        k = [(-1.055, 0, 11.80), (0, 0, 12.335), (1.055, 0, 11.80)]; p.sweep(k, RAKE, G, tint=150, cut=((1, 0, 0), (1, 0, 0)), lod=ALL, bevel=0, min_out=(0, 0, 0), path_tol=(0, 0, 0))
        with own(p, rng, 0, 12.0) as o: o.poly([(-1.05, -.02, 11.78), (1.05, -.02, 11.78), (0, -.02, 12.36)], V, tint=122, lod=ALL)
        # apron
        p.box(-.582, .582, -.03, 0, 8.13, 9.10, G, skip="BTD", tint=126, lod=FINE, bevel=0); p.surround([(-.48, 8.31), (.48, 8.31), (.48, 8.97), (-.48, 8.97)], Profile(.035, 0).to(.035, .014).to(.008, .02).to(0, 0), G, closed=True, y=-.03, tint=146, lod=FINE, bevel=0)
        with own(p, rng, 0, 8.64) as o: o.quad((-.48, -.038, 8.31), (.48, -.038, 8.31), (.48, -.038, 8.97), (-.48, -.038, 8.97), PK, tint=132, lod=FINE); o.quad((-.55, -.04, 8.2), (.55, -.04, 8.2), (.55, -.04, 9.0), (-.55, -.04, 9.0), PK, tint=132, lod=COARSE)


def pink_disc(f, u, z, r=.49):
    """Round field of pink marble in a grey ring."""
    c = lambda q, n: [(q * np.cos(t), z + q * np.sin(t)) for t in np.arange(n) * 2 * np.pi / n]
    with f.on(u) as p:
        p.surround(c(r - .075, 14), Profile(.075, 0).to(.075, .028).to(.03, .034).to(0, .012), G, closed=True, tint=140, lod=FINE, bevel=0); p.poly([(x, -.012, w) for x, w in c(r - .07, 14)], PK, tint=132, lod=FINE)
        for l, n in ((1, 12), (2, 7)): p.poly([(x, -.022, w) for x, w in c(r, n)], G, tint=128, lod=(l,)) if l == 1 else None; p.poly([(x, -.044, w) for x, w in c(r - .07, n)], PK, tint=132, lod=(l,))


# ---------------------------------------------------------------------------------------------- lanterns with a crown of spikes
def crown(p, x, y, z, r, n=8, h=.34, tall=.62):
    for a in np.arange(n) * 2 * np.pi / n + .2: e = np.array([np.cos(a), np.sin(a)]); q = np.array([x, y]); p.pipe([(*(q + e * r), z), (*(q + e * r * 1.35), z + h * .5), (*(q + e * r * 1.25), z + h)], .011, IRON, n=(3, 0, 0), caps=False, lod=FINE)
    if tall: p.pipe([(x, y, z), (x, y, z + tall)], .016, IRON, n=(4, 0, 0), lod=FINE)


def cage(p, x, y, z0, z1, r0, r1, n=6):
    """Glass between corner bars, collar on top."""
    g = lambda r, z: [np.array([x + r * np.cos(a), y + r * np.sin(a), z]) for a in np.arange(n) * 2 * np.pi / n]; A, B = g(r0, z0), g(r1, z1)
    for k in range(n): j = (k + 1) % n; p.quad(A[k], A[j], B[j], B[k], "lamp_glow", tint=96, lod=MID); p.bar([A[k], B[k]], .022, .022, IRON, caps=False, lod=FINE)
    p.mark("light", x, y, (z0 + z1) / 2, light="lantern")


def turned(p, x, y, pts, n=(7, 0, 0)):
    with p.at(x, y, 0) as q: g = Profile(*pts[0]); [g.to(*v) for v in pts[1:]]; q.revolve(g, IRON, n=n, caps=False)


def lantern_w(p, y=-.24):
    """West: on a box shaped bracket, heights of the frontal picture."""
    p.box(-.14, .14, y - .11, 0, 9.30, 9.52, IRON, skip="B", lod=MID); p.box(-.165, .165, y - .135, 0, 9.52, 9.555, IRON, skip="B", lod=FINE)
    p.box(-.22, .22, y - .22, y + .22, 10.44, 10.56, IRON, lod=(1,)); p.box(-.08, .08, y - .08, y + .08, 9.55, 9.93, IRON, skip="D", lod=(1,)); turned(p, 0, y, [(.10, 9.555), (.045, 9.60), (.05, 9.64), (.11, 9.74), (.12, 9.83), (.17, 9.87), (.17, 9.93), (.0, 9.93)]); cage(p, 0, y, 9.93, 10.44, .145, .20); turned(p, 0, y, [(.0, 10.44), (.20, 10.44), (.27, 10.49), (.27, 10.54), (.20, 10.58), (.17, 10.62), (.0, 10.66)]); crown(p, 0, y, 10.55, .20)


def lantern_e(p, y=-.36):
    """East: round plate on the wall, arm that curls under the cage."""
    p.box(-.2, .2, y - .2, y + .2, 10.28, 10.42, IRON, lod=(1,)); p.box(-.17, .17, y - .17, y + .17, 9.6, 9.68, IRON, lod=(1,)); p.disc(0, 0, 9.42, .175, .035, IRON, 14); p.disc(0, -.035, 9.42, .12, .03, IRON, 12); p.pipe([(0, -.05, 9.42), (0, -.15, 9.37), (0, y + .06, 9.36), (0, y, 9.44), (0, y, 9.60)], .042, IRON, n=(6, 4, 0), caps=False)
    turned(p, 0, y, [(.05, 9.56), (.10, 9.60), (.20, 9.64), (.20, 9.68), (.0, 9.68)]); cage(p, 0, y, 9.68, 10.27, .17, .19); turned(p, 0, y, [(.0, 10.27), (.19, 10.27), (.235, 10.30), (.235, 10.40), (.20, 10.43), (.0, 10.44)]); crown(p, 0, y, 10.41, .19, n=9, h=.40, tall=0)


# ---------------------------------------------------------------------------------------------- balusters and porches
def pear(h, n=7, mat=V):
    """Pear shaped baluster on a square block and under a square plate."""
    p = Part(); s = h / .46; g = Profile(.052, .055 * s)
    for r, z in ((.034, .085), (.076, .165), (.056, .28), (.033, .35), (.045, .42)): g.to(r, z * s); g.s[-1] = r != .05
    p.revolve(g, mat, n=(n, 0, 0), caps=False, lod=FINE); p.box(-.075, .075, -.075, .075, 0, .055 * s, mat, skip="D", lod=FINE, bevel=0); p.box(-.07, .07, -.07, .07, .42 * s, h, mat, skip="T", lod=FINE, bevel=0); p.box(-.055, .055, -.055, .055, 0, h, mat, skip="TDB", lod=(1,), bevel=0); return p


def vase(h, mat=V):
    """The same baluster eight metres over the ground: four rings of five sides."""
    p = Part(); g = Profile(.062, 0).to(.076, .36 * h).to(.034, .76 * h).to(.056, h); p.revolve(g, mat, n=(5, 0, 0), caps=False, lod=FINE); p.box(-.055, .055, -.055, .055, 0, h, mat, skip="TDB", lod=(1,), bevel=0); return p


def scroll_side(s, zf, mat=V):
    """Outline of the scroll that leans on the end pier: x away from the pier, z over the platform."""
    c, r = np.array([.62, .235]), .195; low = [(c[0] + r * np.cos(t), c[1] + r * np.sin(t)) for t in np.radians(np.linspace(-75, 105, 9))]
    q = [(0, .05), (.60, .05)] + low[1:] + [(.50, .43), (.36, .455), (.26, .54), (.20, .64), (.21, .70), (.20, .77), (.13, .80), (.07, .775), (0, .77)]; return [(s * x, zf + z) for x, z in q], c, r


def porch(b, f, u, thr, zp, D, wall, piers, half, block, w=.215, pl=.43):
    """Balustrades beside the door that end in piers with scrolls, a low sill step, and the cheek block under the scrolls. thr: threshold, zp: platform, D: front of the
    piers, wall: length of the half pier at the wall, piers: positions of the balusters, half: offset of the balustrade, block: the cheek from its inner to its outer end, w: half width and pl: depth of the end piers."""
    top = thr + .73; B = pear(top - .155 - zp - .19, n=6)
    with f.on(u) as p:
        for x0, x1 in ((-half - .02, half + .02),): p.box(x0, x1, -.42, 0, zp - .1, thr, G, skip="BD", tint=156, collide=True)
        for s in (-1, 1):
            c = s * half; e = .15                                                                                                      # die of the piers, half width of the rail
            p.box(c - e, c + e, -wall, 0, zp, top - .15, V, skip="BTD", lod=MID, bevel=.01); p.box(c - w, c + w, -D, -D + pl, zp + .16, top - .15, V, skip="TD", lod=MID, bevel=.012); p.box(c - w - .03, c + w + .03, -D - .03, -D + pl + .03, zp - .02, zp + .16, V, skip="D", lod=MID, bevel=.012)
            p.box(c - .13, c + .13, -D + pl, -wall, zp - .02, zp + .19, V, skip="FBD", lod=MID, bevel=0)                                                       # plinth of the balusters
            for y in piers: p.put(B, c, -y, zp + .19)
            cap = Profile(0, 0).to(.02, 0).to(.02, .03).to(.06, .075).to(.075, .08).to(.075, .14).to(.05, .155).to(0, .155)
            run = [(c - e, 0), (c - e, -D + pl), (c - w, -D + pl), (c - w, -D), (c + w, -D), (c + w, -D + pl), (c + e, -D + pl), (c + e, 0)]; p.sweep(run, cap, G, z=top - .155, tint=146, lod=FINE, bevel=0, min_out=(0, 0, 0)); p.poly([(x, y, top) for x, y in run], G, tint=150, lod=FINE); p.box(c - e - .06, c + e + .06, -D - .06, 0, top - .14, top, G, skip="B", tint=146, lod=(1,), bevel=0); p.poly([(x, y, top - .155) for x, y in run][::-1], G, tint=70, lod=FINE)
            p.box(c - w, c + w, -D, 0, zp, top, V, skip="BD", tint=120, lod=FAR); p.collide_box(c - w, c + w, -D, 0, zp, top)
            # scroll
            o, m, r = scroll_side(s, zp); x0 = s * (half + w); yy = -D + .10; q = [(x0 + x, z) for x, z in o]; q = q if s > 0 else q[::-1]
            with p.at(0, yy + .22, 0) as t: t.plate(q, .22, V, lod=FINE, tint=120, bevel=.012); t.poly([(x, 0, z) for x, z in q][::-1], V, tint=110, lod=FINE)
            k = [(x0 + s * x, zp + z) for x, z in ((0, .02), (.62, .02), (.82, .24), (.62, .43), (.30, .50), (.20, .78), (0, .78))]
            with p.at(0, yy + .22, 0, tilt=(90, 0)) as t: t.extrude(k if s > 0 else k[::-1], 0, .22, V, tint=116, bevel=0, lod=(1,))
            t = np.radians(np.linspace(100, 100 + 540, 14) if s > 0 else np.linspace(80, 80 - 540, 14)); k = r * np.linspace(.92, .22, 14); p.pipe([(x0 + s * m[0] + a * np.cos(v), yy - .004, zp + m[1] + a * np.sin(v)) for a, v in zip(k, t)], .012, V, n=(4, 0, 0), caps=False, lod=FINE)
            t = np.radians(np.linspace(-90, 270, 9)); p.pipe([(x0 + s * (.135 + .035 * np.cos(v)), yy - .003, zp + .735 + .035 * np.sin(v)) for v in t], .010, V, n=(4, 0, 0), caps=False, lod=FINE)
            a, d = sorted((s * block[0], s * block[1])); p.box(*sorted((x0, x0 + s * .88)), yy - .02, yy + .24, zp, zp + .055, V, skip="BD", lod=FINE); p.box(a, d, -D - .06, -D + .42, zp - 1.2, zp, V, skip="D", tint=112, lod=ALL, collide=True, bevel=.015)
            p.collide_box(*sorted((x0, x0 + s * .8)), yy, yy + .22, zp, zp + .6)


def flight(p, hw, y0, yb, z, n, rise, run, mat=G, tint=126):
    """Steps round three sides of a platform: its front lies at y0, the side steps die against a wall at yb. z: height of the platform."""
    ns = .02; end = z - n * rise - .5
    for k in range(n):
        x, y, t = hw + k * run, y0 - k * run, z - k * rise; lo = t - rise if k < n - 1 else end; path = [(-x, yb), (-x, y), (x, y), (x, yb)]
        p.sweep(path, Profile(0, lo).to(0, t - .045).to(ns, t - .04).to(ns, t).to(0, t), mat, caps=False, lod=FINE, tint=tint, tol=(0, 0, 0), min_out=(0, 0, 0))
        for (xa, ya), (xc, yc) in zip(path, path[1:]): p.quad((xa, ya, lo), (xc, yc, lo), (xc, yc, t), (xa, ya, t), mat, tint=tint, lod=COARSE if k in (0, n - 1) else (1,))
        if k < n - 1: x1, y1 = x + run, y - run; p.poly([(-x1, yb, t - rise), (-x1, y1, t - rise), (x1, y1, t - rise), (x1, yb, t - rise), (x, yb, t - rise), (x, y, t - rise), (-x, y, t - rise), (-x, yb, t - rise)], mat, tint=tint + 8, lod=MID)
    X, Y, g = hw + n * run, y0 - n * run, z - n * rise; p.collide_quad((-hw, y0, z), (hw, y0, z), (hw, 0, z), (-hw, 0, z)); p.collide_quad((-X, Y, g), (X, Y, g), (hw, y0, z), (-hw, y0, z)); p.collide_quad((-X, yb, g), (-X, Y, g), (-hw, y0, z), (-hw, yb, z)); p.collide_quad((X, Y, g), (X, yb, g), (hw, yb, z), (hw, y0, z))


def pipe(b, f, u, z1, z0, mat=COP, r=.055, jog=8.28, head=None, dy=.06):
    """Downpipe with straps that passes the water table; head: height of the top of a conductor head."""
    with f.on(u) as p:
        a, c = -.075, -.075 - dy; p.pipe([(0, a, z1), (0, a, jog + .10), (0, c, jog - .08), (0, c, z0)] if jog else [(0, a, z1), (0, a, z0)], r, mat, n=(8, 3, 0), caps=False)
        if head: p.slab([(0, head - .32), (-.10, head - .32), (-.19, head - .10), (-.19, head), (0, head)], -.17, .17, mat, lod=MID); p.box(-.19, .19, -.21, 0, head - .02, head + .02, mat, skip="B", lod=FINE)
        for z in np.arange(max(z0 + .6, 8.6 if jog else z0 + .6), z1 - .3, 1.9): p.box(-r - .035, r + .035, a - r - .012, 0, z, z + .05, mat, skip="B", lod=FINE)


def west_entrance(b, Bw, Bn, Bs):
    """Middle of the bay: the portal, a window and a disc on either side, porch, lanterns."""
    u0 = Bw.L / 2; z0 = 7.50; portal(b, Bw, u0, z0, True)
    for s in (-1, 1): bay_window(b, Bw, u0 + s * 3.40); pink_disc(Bw, u0 + s * 3.40, 13.20)
    for f in (Bn, Bs): u = f.u_of(-13.72, 0); bay_window(b, f, u); pink_disc(f, u, 13.20)
    with Bw.on(u0) as q, q.at(0, 0, z0 - JZ * SC, scale=SC) as p:
        for s in (-1, 1):
            with p.at(s * 2.42, 0, 0) as t: lantern_w(t)
    zp = 7.36; porch(b, Bw, u0, z0, zp, 2.0, .28, (.407, .661, .915, 1.169, 1.423), 2.29, (2.31, 3.95), w=.25, pl=.45)
    with Bw.on(u0) as p:
        for s in (-1, 1): face(p, [(s * 2.31, -1.66, zp - 1.3), (s * 2.31, 0, zp - 1.3), (s * 2.31, 0, zp), (s * 2.31, -1.66, zp)], (s, 0, 0), V, tint=112)       # side of the platform behind the cheeks
        p.poly([(-2.31, -3.10, zp), (2.31, -3.10, zp), (2.31, 0, zp), (-2.31, 0, zp)], V, tint=120); flight(p, 2.31, -3.10, -2.06, zp, 3, .16, .345, V, 118)
        for s in (-1, 1):                                                                                                                      # thin black handrails beside the side steps
            x = lambda v: s * v; y = -2.11; P_ = [(x(2.07), y, zp), (x(2.07), y, 8.20), (x(2.37), y, 8.20), (x(3.21), y, 7.80), (x(3.52), y, 7.80), (x(3.52), y, 6.80)]; p.pipe(P_, .021, IRON, n=(6, 3, 0))


def east_entrance(b, w):
    S, F, N = w; u0 = F.L / 2; z0 = 7.44; zp = 7.26; portal(b, F, u0, z0, False)
    with F.on(u0) as p:
        for s in (-1, 1):
            with p.at(s * 2.45, 0, 0) as t: lantern_e(t)
    porch(b, F, u0, z0, zp, 2.09, .37, (.48, .74, 1.0, 1.25, 1.50), 2.16, (2.43, 3.60))
    with F.on(u0) as p:
        p.box(-2.43, 2.43, -2.22, 0, 4.6, zp, V, skip="BD", tint=132, top=G); flight(p, 2.15, -2.23, -2.15, zp, 4, .1525, .33, tint=138)
        # open stairs to the basement on both sides of the porch: a landing that is entered from the drive, then down along the wall towards the porch (bd1)
        zl, zm = 4.93, 6.15; n, run = 7, .27; rise = (zm - zl) / n; W = 1.31; ST = "step_concrete"
        for s in (-1, 1):
            X = lambda *v: sorted(s * q for q in v); flat = lambda x0, x1, y0, y1, z: (p.quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), ST, lod=MID), p.collide_quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)))
            t0 = 5.17 - n * run; flat(*X(2.43, t0), -W, 0, zl); flat(*X(5.17, 6.56), -W, 0, zm)
            for k in range(n):
                z = zl + (k + 1) * rise; x = t0 + k * run; x0, x1 = X(x, x + run + (.02 if k < n - 1 else 0)); p.quad((x0, -W, z), (x1, -W, z), (x1, 0, z), (x0, 0, z), ST, lod=MID); face(p, [(s * x, -W, z - rise), (s * x, 0, z - rise), (s * x, 0, z), (s * x, -W, z)], (-s, 0, 0), ST, tint=100, lod=MID)
            C = [(s * t0, -W, zl), (s * 5.17, -W, zm), (s * 5.17, 0, zm), (s * t0, 0, zl)]; p.collide_quad(*(C if s > 0 else C[::-1]))
            x0, x1 = X(4.79, 6.56); r3 = (6.65 - zm) / 3                                                                       # three steps down from the drive
            for k in range(3): y0 = -W - (k + 1) * .30; z = zm + (k + 1) * r3; p.quad((x0, y0, z), (x1, y0, z), (x1, y0 + .30, z), (x0, y0 + .30, z), ST, lod=MID) if k < 2 else None; p.quad((x0, -W - k * .30, z - r3), (x0, -W - k * .30, z), (x1, -W - k * .30, z), (x1, -W - k * .30, z - r3), ST, tint=100, lod=MID)
            p.quad((x0, -W - .90, 6.65), (x1, -W - .90, 6.65), (x1, -W - .60, 6.65), (x0, -W - .60, 6.65), ST, lod=MID); p.collide_quad((x0, -W - .9, 6.65), (x1, -W - .9, 6.65), (x1, -W, zm), (x0, -W, zm))
            wall = lambda x0, x1, y0, y1, z: p.box(x0, x1, y0, y1, 4.5, z, "concrete_smooth", skip="D", lod=ALL if z > 6.7 else MID, collide=True)
            wall(*X(2.43, 4.79), -W - .20, -W, 6.72); wall(*X(6.56, 6.70), -W - .95, 0, 6.70); wall(*X(4.70, 4.79), -W - .90, -W - .20, 6.68)
            bar = lambda *q, r=.024: p.pipe(list(q), r, IRON, n=(6, 3, 0), caps=False)
            x = s * 6.63; y = -W - .56; bar((x, 0, 7.49), (x, y, 7.49), (x, y, 6.6)); bar((x, 0, 7.02), (x, y, 7.02), r=.019); p.disc(x, 0, 7.49, .05, .02, IRON, 8)
            y = -W - .10; bar((s * 4.72, y, 6.7), (s * 4.72, y, 7.50), (s * 2.72, y, 7.50)); bar((s * 4.72, y, 7.07), (s * 2.72, y, 7.07), r=.019); bar((s * 3.70, y, 6.7), (s * 3.70, y, 7.50))
            bar((s * 5.14, -.07, 6.96), (s * 3.42, -.07, 5.80), (s * 3.05, -.07, 5.80), r=.019); [bar((s * v, -.01, z - .07), (s * v, -.07, z - .01), r=.010) for v, z in ((4.95, 6.83), (3.6, 5.92))]
            F.put(CELLAR, u0 + s * 2.86, zl + .02)
            r = [F.point(u0 + s * v, o) for v, o in ((2.43, 0), (2.43, W + .1), (4.79, W + .1), (4.79, W + .9), (6.60, W + .9), (6.60, 0))]; b.pit(r if s > 0 else r[::-1], zl - .15)
        p.letters("EAST", .115, IRON, x=5.62, z=7.63, y=-.012, font="DejaVu Sans", weight="bold"); p.letters("ENTRANCE", .115, IRON, x=5.62, z=7.45, y=-.012, font="DejaVu Sans", weight="bold")


CELLAR = Door(.82, 2.05, leaves=1, leaf=Leaf("p", (), handle="lever"), mat="paint_grey", frame=.05, depth=.12, use="office", kind="service", lod2=False)


def parapet(b, w):
    """Entablature and balustraded parapet of the east entrance block: three groups of seven balusters on the front, one on either side (002)."""
    S, F, N = w; z0, z1 = 15.14, 15.78; B = vase(z1 - z0 - .10); half = 1.025
    w.band(14.24, Profile(0, 0).to(.02, 0).to(.02, .03).cyma(.03, .05, n=1).to(.055, .10).to(.055, .125).to(0, .135), G, tint=150, min_out=(0, .04, .2))
    w.band(14.65, Profile(0, 0).to(.04, .02).to(.05, .05).to(.13, .055).to(.13, .09).to(.155, .125).to(0, .14), G, tint=134, min_out=(0, 0, 0)); w.band(14.94, Profile(0, 0).to(.02, 0).to(.02, .02).to(0, .035), G, tint=150, lod=FINE)
    for f, cs in ((S, [f_ for f_ in (S.L - 2.49,)]), (F, [F.L / 2 - 3.82, F.L / 2, F.L / 2 + 3.82]), (N, [2.49])):
        cut = [0] + [v for c in cs for v in (c - half, c + half)] + [f.L]
        with f.on() as p:
            p.box(0, f.L, .0, .30, 14.76, z0, "marble_white", skip="FDLR", tint=112, bevel=0)
            for a, c in zip(cut[0::2], cut[1::2]): p.box(a, c, .0, .30, z0, z1, "marble_white", skip="TD" + ("L" if a == 0 else "") + ("R" if c == f.L else ""), tint=112, bevel=0)
            for c in cs:
                p.box(c - half, c + half, .03, .27, z0 - .02, z0 + .05, "marble_white", skip="LRD", tint=118, lod=MID, bevel=0); p.box(c - half, c + half, .03, .27, z1 - .05, z1, "marble_white", skip="LRT", tint=100, lod=FINE, bevel=0); p.quad((c - half, .15, z0), (c + half, .15, z0), (c + half, .15, z1), (c - half, .15, z1), "marble_grey", tint=80, lod=FAR)
                for k in range(-3, 4): p.put(B, c + k * .28, .15, z0 + .05)
    x0, x1, y0, y1 = 43.57, 48.39, EX - 6.6, EX + 6.6
    b.sweep([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], Profile(-.34, .20).to(-.34, 0).to(.0, 0).to(.045, .035).to(.045, .14).to(.03, .20).to(-.34, .20), G, z=z1, tint=128, bevel=0, tol=(0, .03, .1), min_out=(0, 0, 0))


def odds(b, bl, rb, con, room):
    """Pipes, chimney, vents, corner porch."""
    S, E1, J1, E2, J2, E3, N, WN, C1, C2, C3, WS = bl; f, g = con; gr = lambda w, u: float(b.ground(*w.point(u, .15))) - .1
    for w, x in ((S, 24.0), (S, 43.45)): u = w.u_of(x, 0); pipe(b, w, u, 18.12, gr(w, u), IRON)
    for x in (42.5, ): u = N.u_of(x, 0); pipe(b, N, u, 18.12, gr(N, u), IRON)
    u = N.u_of(23.8, 0); pipe(b, N, u, 18.12, 15.9, IRON, jog=None)
    for w, y in ((WS, -2.65), (WN, 12.9)): pipe(b, w, w.u_of(0, y), 18.12, 13.5, IRON, jog=None)
    u = WS.u_of(0, -8.5); pipe(b, WS, u, 13.4, gr(WS, u), IRON, head=13.62); pipe(b, C1, C1.u_of(31.6, 0), 18.7, 16.42, IRON, jog=None)
    for x in (5.18, 18.45): u = f.u_of(x, 0); pipe(b, f, u, 13.4, gr(f, u), IRON, head=13.57)
    # dark necks of the dome fans in the roof file (x, y, roof, width, height, kerb): the kit leaves a gap between kerb and hood, and one saw the roof through it
    for x, y, z, w, h, c in ((9.8, 13.4, 13.608, .85, .72, .3), (15.8, 4.8, 13.719, .85, .72, .3), (17.9, -2.25, 13.608, .85, .72, .3), (19.4, 16.55, 13.559, .85, .6, .3), (35.95, 5.75, 21.12, .8, .6, .2), (36.15, 4.75, 21.12, .8, .55, .2), (26.55, 25.95, 15.631, .7, .55, .275)):
        b.pipe([(x, y, z + c), (x, y, z + c + (h - c) * .22 + .03)], w * .36, "shadow_void", n=(8, 0, 0), lod=FINE, caps=False)
    # duct head of the kitchens and the heating plant: dark sides, white lid (drone picture, lidar: lid at 21.10); the two fans on it are in the roof file
    b.box(35.10, 37.20, 4.20, 6.20, 19.6, 21.02, "bronze_dark", skip="DT", lod=ALL); b.box(35.02, 37.28, 4.12, 6.28, 21.02, 21.12, WP, lod=ALL, bevel=0)
    for v in (18.15, 16.25): WN.put(Window(.75, .36, Louver(pitch=.07, mat="paint_grey", blade=.045), depth=.05, frame=.04, mat=WP, lod2=False), WN.u_of(0, v), 14.12)
    C1.put(Window(1.1, 1.1, Louver(pitch=.10, mat="metal_panel_light"), depth=.05, frame=.04, mat=WP, lod2=False), C1.u_of(31.0, 0), 16.75)
    C1.put(Door(.92, 1.25, leaves=1, leaf=Leaf("p", (), handle="lever"), mat="paint_brickred", depth=.08, use="stair", mark=False, lod2=False), C1.u_of(28.35, 0), 16.62)


def build():
    b = Building("amuc", "Alumni Memorial University Center", osm=["relation/7249634"], origin=(100, 300), angle=.4, floors=(4.4, 7.44, 11.75, 15.10)); b.services = None; b.thrift = "far"
    bl, rb = block(b); ha, rh = hall(b); con = connection(b); room = roof_room(b); wing(b); en = entrance_block(b)
    S, E, N, Wn, Bn, Bw, Bs, Ws = ha; west_entrance(b, Bw, Bn, Bs); east_entrance(b, en); parapet(b, en); odds(b, bl, rb, con, room); grounds(b); b.entrance = (-16.4, AX)
    for x, y, r in ((43.6, 3.5, 21), (34, -13.4, 11.5), (22.9, -10.3, 2.5)): b.foot_ok(4, "windows of the basement just above the lawn: photographs amuc/002, am_102 and am_645", x=x, y=y, r=r)
    b.foot_ok(11, "one low step from the platform to the threshold: photographs studentcenter/072 and amuc/002", x=-16.4, y=AX, r=2); b.foot_ok(11, "one low step from the platform to the threshold: photograph amuc/002", x=48.4, y=EX, r=2)
    b.note("North side: the wing was raised by a storey after the only photograph of it (about 1960): the windows of its west wall are read off the oblique aerials of 2024, those of its north and east walls follow them; the walls of the service corner are guesses, its roofs and the condenser come from the lidar.")
    b.note("Basement: the doors at the foot of the two east stairs, the basement windows of the south side behind the trees and the glazed door's lower half were not seen.")
    b.note("West faces of the two arms above the connection and the walls of the court: windows from the drone picture and by the rhythm of the other sides.")
    return b


if __name__ == "__main__": build().save(check="--check" in sys.argv)
