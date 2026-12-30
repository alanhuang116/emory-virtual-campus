"""Nell Hodgson Woodruff School of Nursing (opened in January 2001), 1520 Clifton Road. Way 40860286. Two cream blocks under wide hipped roofs of clay tile: a tall one of five
storeys between the lawn and Clifton Road, which stands eight metres deep in the slope, and a low one of three storeys on University Road; a white glazed joint between them.

Frame B: x along the lawn front to the south-east, y into the building toward Clifton Road, z height minus 280 m. A(x, y) takes points of the low block, which is turned by 4.2 degrees:
x along University Road from its west to its south corner, y toward the tall block, so that its lawn side is the one with the largest x.
MEASURED: lidar of 2018 (roof planes 1.3 to 2.3 cm rms, floors of the ground, stairs); photographs of filming.emory.edu 001 and 005 (lawn, 0.8 px), 006 (stairs, 1 px, squeezed) and
014 (Clifton Road, 0.8 px, squeezed) solved together, see poses/nursing.json; the short ends after sketches and the south-east end. Guesses are written down with b.note."""
import os, sys
sys.path.insert(0, os.environ.get("EMORY_KIT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit.mesh import earcut2, newell
from kit.openings import _Leaves
import numpy as np

WALL, BASE, MARB, TILE, UMB, FR, JOINT, IRON, CREAM = "stucco_ivory", "cast_stone", "marble_pale_rose", "roof_tile", "paint_umber", "paint_white", "sign_dark", "paint_black", "paint_ivory"
SILL, SOF, COP = "cast_stone_tan", "stucco_tan", "copper_aged"  # window sills are a shade browner than the walls; pale boards under the eaves; copper of the down pipes: dark, on its way to green
CA, SA = float(np.cos(np.radians(-4.17))), float(np.sin(np.radians(-4.17)))
A = lambda x, y: (4.87 + x * CA - y * SA, -24.63 + x * SA + y * CA)
AT = lambda x, yb: A(x, (yb + 24.63 - x * SA) / CA)       # the point at x of the low block that lies on the line y = yb of frame B: its north-east side runs parallel to the tall block
X0, X1, Y0, Y1 = 2.2, 57.83, 2.65, 29.45                 # walls of the tall block
U0, U1, V0, VB = 1.95, 25.42, 2.03, -2.46                 # walls of the low block, in its own frame; the last one in frame B
AX, XE = 39.6, 31.4                                       # axes of the lawn portal and of the entrance on Clifton Road
FLOOR, UPPER = 15.57, 24.0                                # their thresholds
WELL = (22.55, 26.65, 12.05, 14.0, 37.2)                  # well in the tall roof: x, y, level of its floor
R1, R2, R3, R4, R5 = (16.35, 2.21), (20.62, 2.23), (24.81, 2.33), (29.07, 2.18), (33.16, 2.18)   # rows of windows: top of the sill, height
OFF = (-.004, -.016)                                      # painted joints lie this far in front of the wall: more in the middle stage, so that they do not flicker from afar
BELT = Profile().by(.09).by(0, .15).to(0, .19)
LOWBELT = Profile().by(.045).by(0, .19).to(0, .23)
MOULD = Profile().by(.02).by(0, .03).by(.05).by(0, .13).to(0, .19)
GUTTER = Profile(0, 0).to(.13, 0).to(.155, .05).to(.15, .30).to(.17, .40).to(.215, .455).to(.215, .52).to(.19, .52).to(.15, .50).to(0, .50)
LEAF = Leaf("gg", (.55,), stile=.095, kick=.20, handle="long")


# ------------------------------------------------------------------------------------------------ windows
class Pair(Fixed):
    """Two lights side by side without a frame of their own."""
    def __init__(self, n=2): super().__init__(n, 1, 0, muntin=.036)


def window(h, w=1.18, n=2, depth=.32, sill=.14, **kw):
    """Cream frame with n lights and a cross bar 0.63 m under the head; the sill lies in the opening and stands out 5 cm."""
    return Window(w, h, Pair(n), div_z=[h - .63], frame=.052, mullion=.06, mat=FR, depth=depth, reveal=kw.pop("reveal", None), sill=dict(h=sill, out=.05, ext=.04, mat=SILL) if sill else None, use=kw.pop("use", "office"), **kw)


W2, W3, W4 = window(R2[1]), window(R3[1], use="classroom"), window(R4[1])
W1 = Window(1.7, R1[1], Pair(3), div_z=[1.62], frame=.055, mullion=.06, mat=FR, depth=.19, sill=dict(h=.13, out=.05, ext=.04, mat=SILL), use="office")
G1 = Window(1.18, 2.2, Pair(2), div_z=[1.57], frame=.052, mullion=.06, mat=FR, depth=.22, sill=dict(h=.13, out=.05, ext=.04, mat=SILL), use="office")
NARROW = window(1.54, w=.82, n=1, use="stair")
STAIR = Window(.9, 1.6, Pair(1), div_z=[.97], frame=.05, mullion=.06, mat=FR, depth=.30, sill=dict(h=.13, out=.05, ext=.04, mat=SILL), use="stair")


def sunk(f, op, u, v, top, w=1.62):
    """A window in a panel that begins at the underside of the sill: the photographs show its outline as a fine dark joint, open at the bottom."""
    f.put(op, u, v)
    with f.on(u, 0) as p:
        a, e, y, z0 = w / 2, .006, OFF[0], v - .14
        for l in MID: p.quad((-a - e, OFF[l], top - .009), (a + e, OFF[l], top - .009), (a + e, OFF[l], top + .009), (-a - e, OFF[l], top + .009), JOINT, lod=(l,))
        for x in (-a, a): p.quad((x - e, y, z0), (x + e, y, z0), (x + e, y, top - e), (x - e, y, top - e), JOINT, lod=FINE)


def line(f, u, z0, z1, w=.022, y=0.0):
    """Upright joint, y: on a face that stands in front of the wall."""
    with f.on(u, 0, y) as p: p.expansion_joint(z0, z1, w=w)


def strip(w, z, pr, mat, **kw):
    """A band on a strip whose two ends lie in the wall behind it: without the end faces that nobody can see."""
    w.b.sweep(w.pts, pr, mat, z=z, caps=False, **kw); a = pr.ab[:, 1]; w.lines += [z + float(a.min()) - .02, z + float(a.max()) + .02]


def rustic(w, zs, z0, z1, out=.045, free=False, **kw):
    """Courses of cast stone between open joints 7.5 cm high (photograph 006): flat above, sloped below. The run itself is the bottom of the joints; zs = middle of every joint. free: see strip()."""
    edge = [z0, *[z + .0375 for z in zs]]; top = [*[z + .0175 for z in zs], z1]; put = (lambda z, pr, **k: strip(w, z, pr, BASE, **k)) if free else (lambda z, pr, **k: w.band(z, pr, BASE, **k))
    for i, (a, c) in enumerate(zip(edge, top)): h = c - a; put(a, Profile(0, 0).to(out, 0).to(out, h - .055).to(0, h) if i < len(zs) else Profile(0, 0).to(out, 0).to(out, h).to(0, h), lod=FINE, tol=(0, 0, 0), min_out=(0, 0, 0), **kw)


def courses(f, zs, gaps=(), lod=MID, h=.026):
    """Level joints of a wall as thin lines on it, left out between the pairs of `gaps`: they cost next to nothing, cut into the wall they would slice every face of it."""
    cut = [0.0, *[v for g in sorted(gaps) for v in g], f.L]
    with f.on(0, 0) as p:
        for z in zs:
            for a, c in zip(cut[0::2], cut[1::2]):
                if c - a > .05:
                    for l in lod: y = OFF[l]; p.quad((a, y, z - h / 2), (c, y, z - h / 2), (c, y, z + h / 2), (a, y, z + h / 2), JOINT, lod=(l,))


def smallcaps(p, text, h, z, x0, x1, mat, y, raised=.0):
    """A line in small capitals between x0 and x1: h = height of the large letters. raised: they stand in front of the wall by this much, on pins."""
    from kit.classical import _glyphs
    big = _glyphs("H", "STIXGeneral", "normal")[2]; runs, x = [], 0.0
    for ch in text:
        if ch == " ": x += 30; continue
        k = 1.0 if ch.isupper() else .80; g, (a, c), _ = _glyphs(ch.upper(), "STIXGeneral", "normal"); runs += [(q, k, x - a * k) for q in g]; x += (c - a) * k + 8
    s = (x1 - x0) / (x - 8); kz = h / big; yy = y - raised
    for g, k, u in runs:
        g = g.simplify(big * .027 / k); rs = [np.array(q.coords)[:-1] * [k * s, k * kz] + [x0 + u * s, z] for q in (g.exterior, *g.interiors)]
        area = lambda r: float((np.roll(r[:, 1], -1) * r[:, 0] - np.roll(r[:, 0], -1) * r[:, 1]).sum()); rs = [r if (area(r) > 0) == (i == 0) else r[::-1] for i, r in enumerate(rs)]
        p.poly([(c, yy, d) for c, d in rs[0]], mat, holes=[[(c, yy, d) for c, d in r] for r in rs[1:]], lod=FINE)


# ------------------------------------------------------------------------------------------------ eaves
def beam(p, D, lo, hi, near=0.0, e=.06, deep=.40, coarse=True):
    """A rafter seen from below, x across, -y out of the wall: the soffit above it rises from lo at its tail (y = -D) to hi at the wall, its underside stays almost level."""
    t = 1 - near / D; y = -near; T, B = lo + (hi - lo) * t, lo - .03 + (hi - deep - lo + .03) * t; q = [(-D, lo), (-D, lo - .03), (y, B), (y, T)]
    p.poly([(e, *v) for v in q], SOF, lod=FINE, tint=120); p.poly([(-e, *v) for v in q[::-1]], SOF, lod=FINE, tint=120); p.quad((-e, y, B), (e, y, B), (e, -D, lo - .03), (-e, -D, lo - .03), SOF, lod=FINE)
    if coarse: p.quad((e, -D, lo), (0, -D, lo - .03), (0, y, B), (e, y, T), SOF, lod=(1,), tint=112); p.quad((-e, y, T), (0, y, B), (0, -D, lo - .03), (-e, -D, lo), SOF, lod=(1,), tint=112)


def block(b, ring, top, foot, name):
    """Closed outline for eaves and mouldings (draws nothing), and the walls themselves in two runs: the second one, which looks at the street or the slope, has painted windows in the middle stage."""
    w = b.walls(ring, top, foot, WALL, name=name + " outline", lod=(), shadow=False, collide=False); return w, b.walls(ring[:3], top, foot[:2], WALL, closed=False, name=name, tint=150), b.walls([ring[2], ring[3], ring[0]], top, foot[2:], WALL, closed=False, name=name + " rear", thrift=True, tint=150)


def eave(b, w, r, drop, mould, rows, joints, vents={}, plain=()):
    """Everything below the soffit: rafters at the places `rows` = {side: positions along the wall}, each on a leg that stands on the marble moulding, and one along every hip; joints between
    the boards at these distances from the wall; dark louvres between two rafters beside the wall, vents = {side: [(from, to)]}."""
    s, z0 = r.S[0], r.z - drop; k = len(w)
    for f in w:
        g = w[(f.i + 1) % k]; q, q1 = r.ring[f.i], r.ring[(f.i + 1) % k]; D = float((q - f.a) @ f.out); hi = z0 + D * s
        for u in rows.get(f.i, ()):
            near = max(0.0, -u, u - f.L)
            with f.on(u, 0) as p:
                beam(p, D, z0, hi, near, coarse=f.i not in plain)
                if not near and f.i not in plain: p.box(-.06, .06, -.075, 0, mould, hi - .39, SOF, skip="BDT", lod=FINE, tint=120, bevel=0)
        for d in joints:
            if d < D - .15: P = [(*(c + (e - c) * v / D), z0 + (D - v) * s - .004) for v, (c, e) in ((d - .014, (f.a, q)), (d - .014, (g.a, q1)), (d + .014, (g.a, q1)), (d + .014, (f.a, q)))]; b.quad(*P, "wood_soffit", tint=96, lod=FINE)
        for u0, u1 in vents.get(f.i, ()):
            with f.on(0, 0) as p: p.quad(*[(u, -v, z0 + (D - v) * s - .006) for u, v in ((u0, .03), (u1, .03), (u1, .42), (u0, .42))], UMB, lod=MID)
        v = q - f.a; H = float(np.hypot(*v)); hh = z0 + min(D, float((q - f.a) @ w[f.i - 1].out)) * s
        with b.at(f.a[0], f.a[1], 0, rot=float(np.degrees(np.arctan2(v[0], -v[1])))) as p: beam(p, H, z0, hh, 0.0, .07)


def boards(b, r, w, drop):
    """Soffit and the fascia behind the gutter. Near by it ends under the edge of the tiles, in whose plane it lies; the two rear sides (roofs without single tiles) and the coarser stages
    have no such edge, there a strip goes on up to the tiles."""
    r.eaves(w, mat=SOF, slope=True, drop=drop, fascia=Profile(-.02, -drop - .004).to(0, -drop - .004).to(0, -.045).to(-.02, -.045), fascia_mat=UMB, far_mat=UMB)
    b.sweep(r.rim(), Profile(-.02, -.05).to(-.02, -.002), UMB, closed=True, lod=(1, 2), min_out=(0, 0, 0), tol=(0, 0, 0))
    P = r.rim(); assert len(P) == 4; b.sweep(P[[2, 3, 0]], Profile(0, -.045).to(0, -.002), TILE, caps=False, lod=FINE, min_out=(0, 0, 0), tol=(0, 0, 0))


def capped(r, skip=()):
    """Ridge and hip tiles, a metre a piece: nobody is nearer than fifteen metres to them."""
    L = r.lines(tiled=True)
    for a, c in L["ridge"] + L["hip"]: r._cap(a, c, r=.12, piece=1.0, seg=2)


def leader(f, u, foot, top, D, ze, head=UMB, w=.23, tint=None, side=0.0):
    """Outlet in the gutter, `side` metres beside the pipe, a pipe that slants back under the soffit, a copper head and the down pipe."""
    with f.on(u, 0) as p:
        p.pipe([(side, -D - .07, ze + .03), (side, -D - .07, ze - .09), (side * .95, -D + .06, ze - .20), (0, -.17, top + .03)], .055, UMB, n=(5, 3, 0), caps=False)
        a, d, e, z1, z2 = w, .31, .085, top - .46, top - .82
        p.box(-a, a, -d, 0, z1, top, head, skip="BDT", lod=MID, tint=tint); p.box(-a - .02, a + .02, -d - .02, 0, top - .06, top, head, skip="B", lod=FINE, tint=tint)
        p.quad((-a, -d, top - .03), (a, -d, top - .03), (a, 0, top - .03), (-a, 0, top - .03), "shadow_void", lod=FINE)
        q1, q2 = [(-a, 0), (-a, -d), (a, -d), (a, 0)], [(-e, 0), (-e, -.17), (e, -.17), (e, 0)]
        for (x0, y0), (x1, y1), (x2, y2), (x3, y3) in zip(q2[:-1], q2[1:], q1[1:], q1[:-1]): p.quad((x0, y0, z2), (x1, y1, z2), (x2, y2, z1), (x3, y3, z1), head, lod=MID, tint=tint)
        p.pipe([(0, -.10, z2 + .02), (0, -.10, foot)], .068, COP, n=(8, 4, 0), caps=False)
        for i, z in enumerate(np.arange(foot + 1.6, min(z2 - .8, foot + 9), 2.9)): p.box(-.085, .085, -.18, 0, z, z + .04, COP, skip="BT" if i else "B", lod=FINE, tint=96)


# ------------------------------------------------------------------------------------------------ the tall block
def tall(b):
    s = float(np.tan(np.radians(14.5))); d = .2; w, w1, w2 = block(b, [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)], 36.6, [19.9, 19.9, 19.4, 19.4], "tall block"); F, R, K, L = *w1, *w2
    r = b.roof([(d, .45 + d), (60 - d, .45 + d), (60 - d, 31.65 - d), (d, 31.65 - d)], z=36.49 + d * s, pitch=14.5, mat=TILE, name="tall roof", tiles=dict(seg=2, skip=(2, 3)), caps=False, holes=[[(WELL[i], WELL[j]) for i, j in ((0, 2), (1, 2), (1, 3), (0, 3))]]); capped(r); ze = 35.79; drop = r.z - ze
    boards(b, r, w, drop); r.gutter(GUTTER, UMB, drop=r.z - ze - GUTTER.height)
    w1.zone(35.60, 37.2, SOF); w2.zone(35.60, 37.2, SOF); w.band(35.47, MOULD, MARB)
    b.quad((X0, Y0, 15.0), (29.6, Y0, 15.0), (29.6, Y0, 19.95), (X0, Y0, 19.95), WALL, tint=150, lod=MID)                   # behind the glazed joint and down to the slope beside it
    e = F.u_of(29.6, Y0); arch = (F.u_of(AX, Y0) - 2.56, F.u_of(AX, Y0) + 2.56); door = (K.u_of(XE, Y1) - 2.61, K.u_of(XE, Y1) + 2.61)
    courses(F, (24.17,), [(0, e), arch]); courses(F, (28.43,), [(0, e)]); courses(F, (32.50,)); courses(R, (24.17, 28.43, 32.50)); courses(L, (24.17, 28.43, 32.50)); courses(K, (24.17, 28.43, 32.50), [door])
    xs, ys = 18.82 + 1.2085 * np.arange(-16, 35), 21.86 + 1.255 * np.arange(-17, 9); bays = [(a + .075, a + 1.133) for a in xs[4::3] if a < 57]          # rafters and vents: both photographs of the lawn front, 2 cm; ends: 006
    on = lambda f, us, reach=.9: [u for u in us if -reach < u < f.L + reach]
    eave(b, w, r, drop, 35.66, {0: on(F, [F.u_of(x, Y0) for x in xs]), 1: on(R, [R.u_of(X1, y) for y in ys]), 2: on(K, [K.u_of(x, Y1) for x in xs]), 3: on(L, [L.u_of(X0, y) for y in ys])}, (.41, .93, 1.43, 1.91),
         {0: [(F.u_of(a, Y0), F.u_of(c, Y0)) for a, c in bays], 2: [(K.u_of(c, Y1), K.u_of(a, Y1)) for a, c in bays]}, plain=(3,))
    # ---- lawn front. Left of the joint only the storeys above the low roof are seen, and a corner of the third one
    u = lambda x: F.u_of(x, Y0); full = (34.6, 44.75, 49.80, 52.44, 55.09)
    for x in full: sunk(F, W2, u(x), R2[0], 23.30); sunk(F, W3, u(x), R3[0], 27.60)
    for x in (4.94, 7.58): sunk(F, W3, u(x), R3[0], 27.60)
    up = (4.94, 7.58, 10.22, 15.50, 18.14, 24.15, 26.76, 29.44, 34.6, 37.97, 41.33, 44.75, 49.80, 52.44, 55.09)
    F.row(W4, R4[0], [u(x) for x in up]); F.row(W4, R5[0], [u(x) for x in (*up, 39.66)])
    for x, q in ((12.86, .3), (31.72, .5), (47.28, .2)): leader(F, u(x), 28.9 if x < 20 else 15.0, 35.22, 2.0, ze, side=q)
    leader(F, F.L - .75, 15.0, 35.22, 2.0, ze)
    w1.band(19.91, BELT, MARB, gaps=[(F, 0, u(29.6)), (F, u(37.04), u(42.14))])
    # ---- south-east end, toward the stairs
    v = lambda y: R.u_of(X1, y); cols = (5.30, 8.0, 10.65, 17.9, 21.4, 24.0, 26.7)
    for y in cols[:3]: sunk(R, W2, v(y), R2[0], 23.30)
    for y in cols: sunk(R, W3, v(y), R3[0], 27.60)
    for z in (R4[0], R5[0]): R.row(W4, z, [v(y) for y in cols])
    for z in (22.0, 26.3, 30.6): R.put(STAIR, v(13.6), z)
    leader(R, v(3.4), 15.0, 35.22, 1.97, ze); leader(R, v(12.2), 16.9, 35.22, 1.97, ze); leader(R, v(19.7), 19.6, 35.22, 1.97, ze); leader(R, v(28.6), ZP, 35.22, 1.97, ze)
    # ---- north-west end, on the slope
    q = lambda y: L.u_of(X0, y); cols = (26.7, 24.05, 21.4, 13.2, 10.55, 7.9, 5.26)
    for y in cols: sunk(L, W3, q(y), R3[0], 27.60)
    for z in (R4[0], R5[0]): L.row(W4, z, [q(y) for y in cols])
    for z in (26.3, 30.6): L.put(STAIR, q(17.9), z)
    leader(L, q(19.9), 22.0, 35.22, 2.0, ze); leader(L, q(12.2), 21.0, 35.22, 2.0, ze)
    # ---- Clifton Road
    k = lambda x: K.u_of(x, Y1); cols = [4.94 + 2.64 * i for i in (*range(8), *range(13, 20))]
    for x in cols: sunk(K, W3, k(x), R3[0], 27.60)
    for z in (R4[0], R5[0]): K.row(W4, z, [k(x) for x in cols])
    for x in (XE - 5.27, XE + 5.27): sunk(K, NARROW, k(x), 24.80, 26.73, w=1.25); K.put(NARROW, k(x), 29.07); K.put(NARROW, k(x), 33.16)
    for x in (XE - 3.35, XE + 3.35): line(K, k(x), 24.24, 35.47)
    for x in (11.54, 48.5): leader(K, k(x), 23.4, 35.22, 2.0, ze)
    w2.band(24.0, Profile().by(.045).by(0, .21).to(0, .24), MARB); K.zone(19, 24.0, "concrete_smooth", 104); L.zone(19, 24.0, "concrete_smooth", 118)
    clifton(b, K, k(XE)); portal(b, F, u(AX)); foot(b)
    well(b, r)


def well(b, r):
    """Machine well in the slope toward the lawn, close under the ridge: laser points 2.5 m below the tiles, and in the aerial of 2025 a white rim round deep shade."""
    x0, x1, y0, y1, zf = WELL; h = lambda y: r.height(20.0, y); m, k = "metal_panel_light", 1 / np.cos(np.radians(14.5)); L = (y1 - y0) * k
    b.quad((x0, y0, zf), (x1, y0, zf), (x1, y1, zf), (x0, y1, zf), "roof_membrane", tint=110)
    b.quad((x1, y0, zf), (x0, y0, zf), (x0, y0, h(y0)), (x1, y0, h(y0)), m, lod=MID); b.quad((x0, y1, zf), (x1, y1, zf), (x1, y1, h(y1)), (x0, y1, h(y1)), m)
    b.quad((x0, y0, zf), (x0, y1, zf), (x0, y1, h(y1)), (x0, y0, h(y0)), m); b.quad((x1, y1, zf), (x1, y0, zf), (x1, y0, h(y0)), (x1, y1, h(y1)), m)
    with r.on(x0, y0) as p:                                   # rim of bent sheet, 13 cm over the tiles
        W = x1 - x0
        for a in ((-.12, W + .12, -.12, 0.0), (-.12, W + .12, L, L + .12), (-.12, 0.0, 0.0, L), (W, W + .12, 0.0, L)): p.box(*a, -.04, .13, m, skip="D", lod=MID, bevel=0)
    # two exhaust fans: laser tops of 2018 at (24.8, 12.8) 38.82, (26.1, 13.7) 38.61 and (26.6, 13.3) 38.75; the first is a light spot in the aerial of 2025
    for x, y, w, t in ((24.85, 13.15, .8, 1.6), (26.05, 13.35, .6, 1.45)):
        with b.at(x, y, zf) as o: o.mushroom_fan(w, t, up=True, curb=t / 2)


def foot(b):
    """Ground storey of the tall block: cast stone, its face 5 cm in front of the wall, with open level joints; three-light windows in shallow panels."""
    y, x, zs = Y0 - .008, X1 + .008, (15.86, 16.62, 17.98, 19.35); w1 = b.walls([(29.57, y), (AX - 2.545, y)], 19.95, 14.4, BASE, closed=False, name="foot left"); w2 = b.walls([(AX + 2.545, y), (x, y), (x, YP)], 19.95, 14.4, BASE, closed=False, name="foot right")
    b.shadow_box(29.5, x, y, Y1, 14.8, 20)
    def panel(f, m, wide, top):
        n = f.recess(Opening(wide, top - 14.45, depth=.055), m, 14.45); return n
    def triple(f, at, wide):
        c = [f.u_of(q, y) for q in at]; m = (c[0] + c[-1]) / 2; n = panel(f, m, wide, 18.95)
        for q in c: n.put(W1, n.L / 2 + q - m, R1[0])
        courses(n, zs[:1], (), FINE, .05); courses(n, zs[1:3], [(max(.01, n.L / 2 + q - m - .86), n.L / 2 + q - m + .86) for q in c], FINE, .05)
    triple(w1[0], (34.63,), 2.4); triple(w2[0], (44.75,), 2.4); triple(w2[0], (49.80, 52.44, 55.09), 7.7)
    n = panel(w2[1], w2[1].u_of(x, 5.45), 1.62, 19.01); n.put(G1, n.L / 2, 16.38); courses(n, zs[:1], (), FINE, .05); courses(n, zs[1:3], [(n.L / 2 - .60, n.L / 2 + .60)], FINE, .05)
    for w in (w1, w2):
        rustic(w, zs, 14.4, 19.91)
        for f in w: courses(f, zs[1:], [(o["u"] - o["op"].w / 2, o["u"] + o["op"].w / 2) for o in f.ops], (1,))
    for q in (32.97, ): line(w1[0], w1[0].u_of(q, y), 14.9, 19.9, y=-.046)
    for q in (43.05, 46.23, 48.39): line(w2[0], w2[0].u_of(q, y), 14.9, 19.9, y=-.046)
    line(w2[1], w2[1].u_of(x, 4.06), 14.9, 19.9, y=-.046); line(w2[1], w2[1].u_of(x, 9.3), 14.9, 19.9, y=-.046)


# ------------------------------------------------------------------------------------------------ the two entrances
class Framed(_Leaves):
    """Door leaves in a frame of their own inside a light of a glass wall."""
    def __init__(self, n, leaf, jamb, head): super().__init__(n, leaf); self.jamb, self.head = jamb, head
    def fine(self, p, x0, x1, z0, z1, y, c): p.frame(x0, x1, z0, z1, (self.jamb, self.jamb, 0, self.head), y - .012, y + .04, c.mat, lod=FINE); super().fine(p, x0 + self.jamb, x1 - self.jamb, z0, z1 - self.head, y, c)
    def coarse(self, p, x0, x1, z0, z1, y, c): super().coarse(p, x0 + self.jamb, x1 - self.jamb, z0, z1 - self.head, y, c)


def veined(b, x, y0, y1, z0, z1, face, cuts, seed):
    """Marble slabs on the cheek of a deep entrance: every slab its own cut of the stone, joints of 6 mm. face: +1 looks toward +x."""
    ys = [y0, *cuts[0], y1]; zs = [z0, *cuts[1], z1]; e = x + face * .016; g = .003
    for i, (a, c) in enumerate(zip(ys[:-1], ys[1:])):
        for j, (d, h) in enumerate(zip(zs[:-1], zs[1:])):
            q = [(a + g, d + g), (c - g, d + g), (c - g, h - g), (a + g, h - g)]; k = seed + i * 3 + j * 7; uv = np.array([(p[0] * .62 + p[1] * .5 + k * 1.7, p[1] * .62 - p[0] * .5 + k * 2.3) for p in q]); r = [(e, *p) for p in q]
            b.poly(r if face > 0 else r[::-1], "marble_white", uv=uv if face > 0 else uv[::-1], lod=MID, tint=165)
    r = [(e - face * .006, y0, z0), (e - face * .006, y1, z0), (e - face * .006, y1, z1), (e - face * .006, y0, z1)]; b.poly(r if face > 0 else r[::-1], JOINT, lod=FINE)


def ring_joints(p, r0, r1, n, y, a0=0, a1=180):
    """Fine joints between the stones of an arch."""
    for t in np.radians(np.linspace(a0, a1, n + 1)): p.mbar(np.cos(t) * r0, np.sin(t) * r0, np.cos(t) * r1, np.sin(t) * r1, .007, y, y, JOINT, lod=FINE)


def portal(b, F, c):
    """Lawn side: a marble arch 7.5 m high round a half-round window and three upright ones; below it a lintel of marble over a porch 1.5 m deep with a glass wall."""
    r0 = 2.245; n = F.recess(Opening(2 * r0, 27.51 - .30 - 20.0, shape="round", depth=.40, surround=(P.flat(.30, .05), MARB), segs=(28, 12, 6)), c, 20.0); m = n.L / 2
    lun = Window(4.2, 3.15, Fixed(1, 1, 0), shape="round", div_x=(-1.5, -1, -.5, 0, .5, 1, 1.5), frame=.06, mullion=.05, muntin=.04, mat=FR, depth=.06, sill=dict(h=.12, out=.05, ext=.06, mat=MARB), segs=(28, 12, 6), use="library",
                 fan=Fan(rings=((.245, .05), (.49, .05), (.735, .05)), spokes=((0, .245, [90], .04), (.245, .49, [52, 128], .04), (.49, .735, [72, 108], .04), (.735, 1, [48, 90, 132], .04)), n=24, bar=.06))
    n.put(lun, m, 24.06)
    for x in (-1.515, 0, 1.515): n.put(Window(1.02, 2.16, Pair(2), div_z=[1.55], frame=.06, mullion=.06, mat=FR, depth=.09, sill=dict(h=.18, out=.05, ext=.05, mat=BASE), use="library"), m + x, 20.70)
    with F.on(c, 25.0) as p:
        ring_joints(p, 2.25, 2.54, 13, -.052)
        for s in (-1, 1):
            for z in np.linspace(-4.3, 0, 6)[:-1]: p.quad((s * 2.395 - .15, -.052, z), (s * 2.395 + .15, -.052, z), (s * 2.395 + .15, -.052, z + .007), (s * 2.395 - .15, -.052, z + .007), JOINT, lod=FINE)
    # ---- the porch
    y = Y0 - .08; w = b.walls([(AX - 2.545, Y0 + .02), (AX - 2.545, y), (AX + 2.545, y), (AX + 2.545, Y0 + .02)], 20.02, 14.8, MARB, closed=False, name="portal"); f = w[1]; m = f.L / 2; deep = 4.15 - y
    b.quad((AX - 2.545, y, 20.02), (AX + 2.545, y, 20.02), (AX + 2.545, Y0 + .02, 20.02), (AX - 2.545, Y0 + .02, 20.02), MARB)
    g = f.recess(Void(4.6, 19.0 - FLOOR, shape="segment", rise=.29, depth=deep, reveal=CREAM, segs=(16, 8, 4)), m, FLOOR, mat=CREAM); a = 2.27
    door = Window(2 * a + .04, 19.0 - FLOOR, Fixed(1, 1, 0), shape="segment", rise=.29, div_x=(-1.62, -.96, .96, 1.62), div_z=(17.80 - FLOOR, 18.62 - FLOOR), frame=.06, mullion=.07, mat=FR, depth=.05, segs=(16, 8, 4), use="lobby",
                  lights={(2, 0): Framed(2, LEAF, .10, .10)}, extra=lambda p: [p.mbar(x, 3.12, x, 3.43 - .29 * (x / 2.29) ** 2 - .05, .07, .05, .13, FR) for x in (-1.62, -.96, .96, 1.62)])
    g.put(door, g.L / 2, FLOOR)
    with g.on(g.L / 2, FLOOR) as p: p.mark("door", 0, 0, 0, w=1.62, button=True, reader=True, glass=True, h=2.1)
    for s in (-1, 1): veined(b, AX + s * 2.3, y + .01, 4.14, FLOOR, 18.71, -s, ([3.3], [15.85, 16.55, 17.95]), 3 + s)
    b.quad((AX - 2.3, y, FLOOR + .004), (AX + 2.3, y, FLOOR + .004), (AX + 2.3, 4.15, FLOOR + .004), (AX - 2.3, 4.15, FLOOR + .004), "paver_brick")
    b.paving.append(np.round(b.campus(np.array([(AX - 2.3, y - 1.6), (AX + 2.3, y - 1.6), (AX + 2.3, 4.15), (AX - 2.3, 4.15)])), 2).tolist())
    # the drawn ground climbs to the wall here, up to 1.4 m too high (no returns under the trees); photographs 001 and 005 and the lidar in front of them: level with the thresholds
    b.pit([(30.7, -16.0), (33.2, -15.8), (34.2, -12.3), (35.0, -10.2), (36.3, -8.2), (37.7, -6.0), (39.8, -3.4), (44.0, -2.5), (48.0, -1.9), (51.3, -.4), (52.4, 1.2), (52.4, 2.9), (AX + 2.3, 2.9), (AX + 2.3, 4.15), (AX - 2.3, 4.15), (AX - 2.3, 2.9), (29.3, 2.9), (29.3, -2.7), (31.6, -2.7)], FLOOR - .05, open=False)
    with f.on(m, 0) as p:
        smallcaps(p, "Nell Hodgson Woodruff", .165, 19.49, -1.10, 1.10, "bronze_dark", -.004, 0); smallcaps(p, "School of Nursing", .15, 19.25, -.84, .84, "bronze_dark", -.004, 0)
        for x in (-1.45, -.05, 1.35): p.quad((x - .003, -.002, 19.03), (x + .003, -.002, 19.03), (x + .003, -.002, 20.0), (x - .003, -.002, 20.0), JOINT, lod=FINE)
    for s in (-1, 1):
        with b.at(AX + s * 2.3, 3.35, 18.12, rot=-s * 90) as p: lantern(p)


def lantern(p):
    """Black lantern with a domed roof, carried from below by a scroll (photograph 014: 80 cm high, 60 cm in front of the wall)."""
    t = np.linspace(0, 2 * np.pi, 11)[:-1]; y = -.50; p.plate(np.c_[np.cos(t) * .06, np.sin(t) * .20], .02, IRON, lod=FINE)
    p.pipe([(0, -.02, .02), (0, -.09, -.12), (0, -.20, -.26), (0, -.34, -.33), (0, -.45, -.30), (0, y, -.20)], .014, IRON, n=(6, 3, 0), caps=False); p.pipe([(0, -.09, -.12), (0, -.15, .02), (0, -.12, .12), (0, -.06, .10)], .009, IRON, n=(4, 0, 0), lod=FINE)
    with p.at(0, y, 0) as q:
        q.revolve(Profile(0, -.21).to(.055, -.20).to(.085, -.15).to(.085, -.125), IRON, n=(10, 0, 0), caps=False, lod=FINE); q.revolve(Profile(.085, -.126).to(.15, .191), "lamp_glow", n=(10, 5, 0), caps=False)
        q.revolve(Profile(.15, .19).to(.215, .185).to(.215, .21).to(.175, .285).to(.10, .335).to(.03, .355).to(.03, .40).to(.045, .42).to(0, .50), IRON, n=(10, 0, 0), caps=False, lod=FINE); q.revolve(Profile(.15, .19).to(.215, .19).to(.17, .29).to(0, .40), IRON, n=(5, 5, 0), caps=False, lod=(1,))
        for a in (0, 90, 180, 270):
            with q.at(0, 0, 0, rot=a + 45) as h: h.quad((-.008, -.078, -.125), (.008, -.078, -.125), (.008, -.153, .19), (-.008, -.153, .19), IRON, lod=FINE)
    p.mark("light", 0, y, .03, light="lantern")


def clifton(b, K, c):
    """Clifton Road: a deep round arch in a narrow marble strip, eleven metres high, closed by one glass wall; the name stands on a white band over the doors."""
    r0, deep = 2.376, 1.63; H = 35.155 - UPPER; n = K.recess(Void(2 * r0, H, shape="round", depth=deep, reveal=MARB, surround=(P.flat(.222, .035), MARB), segs=(32, 14, 7)), c, UPPER, mat=CREAM); m = n.L / 2; a = r0 - .01
    low = Window(2 * a, 3.17, Fixed(1, 1, 0), div_x=(-1.72, -1.04, 1.04, 1.72), div_z=(2.38,), frame=.06, mullion=.08, mat=FR, depth=.03, use="lobby", lights={(2, 0): Framed(2, LEAF, .055, .05)}); n.put(low, m, UPPER)
    top = 35.155 - 28.50; n.put(Window(2 * a, top, Fixed(1, 1, 0), shape="round", div_x=(-1.72, -1.04, 1.04, 1.72), div_z=(.57, 2.48, 3.02), frame=.06, mullion=.07, muntin=.045, mat=FR, depth=.03, segs=(32, 14, 7), use="lobby",
                                      fan=Fan(rings=((1.04 / 2.306, .07), (1.72 / 2.306, .07)), spokes=((0, 1.04 / 2.306, [90], .06), (1.04 / 2.306, 1.72 / 2.306, [66, 114], .06), (1.72 / 2.306, 1, [48, 90, 132], .06)), n=26, bar=.07)), m, 28.50)
    with n.on(m, 0) as p:
        smallcaps(p, "Nell Hodgson Woodruff", .25, 27.88, -1.515, 1.515, "bronze_dark", -.004, .02); smallcaps(p, "School of Nursing", .235, 27.55, -1.16, 1.16, "bronze_dark", -.004, .02); p.letters("1520", .16, "paint_white", z=26.64, width=.35, y=-.01)
        p.mark("door", 0, 0, UPPER, w=1.8, button=True, reader=True, glass=True, h=2.2)
    x0, x1 = XE - r0, XE + r0; yb = Y1 - deep
    b.quad((x0, yb, UPPER + .004), (x1, yb, UPPER + .004), (x1, Y1, UPPER + .004), (x0, Y1, UPPER + .004), "paver_brick"); b.paving.append(np.round(b.campus(np.array([(x0, yb), (x1, yb), (x1, Y1 + 1.6), (x0, Y1 + 1.6)])), 2).tolist()); b.entrance = (XE, yb)
    for s in (-1, 1):
        x = XE + s * (r0 - .004)
        for z in np.arange(24.9, 32.7, .98): b.quad(*[(x, *q) for q in ((yb, z), (Y1, z), (Y1, z + .008), (yb, z + .008))][:: 1 if s < 0 else -1], JOINT, lod=FINE)
        b.quad(*[(x, *q) for q in ((28.62, 24), (28.628, 24), (28.628, 32.7), (28.62, 32.7))][:: 1 if s < 0 else -1], JOINT, lod=FINE)
        with b.at(XE + s * r0, yb + .4, 28.0, rot=-s * 90) as p: lantern(p)
    # ---- things on the wall beside the entrance
    with K.on(K.u_of(XE - 3.0, Y1), 24.71) as p: p.box(-.10, .10, -.10, 0, 0, .28, "bronze_ochre", skip="B", lod=FINE, tint=150)
    with K.on(K.u_of(XE - 3.7, Y1), 24.38) as p: p.vent(.20, .16)
    with K.on(K.u_of(XE - 4.4, Y1), 24.80) as p:
        p.box(-.27, .27, -.02, 0, -.23, .23, "aluminium", skip="B", lod=FINE, tint=84, bevel=0)                                      # plate with four outlets of the fire main
        for x, z in ((-.13, -.11), (.13, -.11), (-.13, .11), (.13, .11)):
            with p.at(x, -.02, z, tilt=(90, 0)) as q: q.revolve(Profile(.055, 0).to(.07, .05).to(.07, .08).to(0, .10), "aluminium", n=(8, 0, 0), caps=False, lod=FINE)


# ------------------------------------------------------------------------------------------------ the low block and the joint
def low(b):
    s = float(np.tan(np.radians(14.1))); d = .2; w, w1, w2 = block(b, [A(U0, V0), A(U1, V0), AT(U1, VB), AT(U0, VB)], 28.95, [14.0, 14.4, 15.0, 16.4], "low block"); S, E, N, W = *w1, *w2; e0, e1, n0, nb = .15 + d, 27.21 - d, .37 + d, -.87 - d
    r = b.roof([A(e0, n0), A(e1, n0), AT(e1, nb), AT(e0, nb)], z=28.93 + d * s, pitch=14.1, mat=TILE, name="low roof", tiles=dict(seg=2, skip=(2, 3)), caps=False); ze = 28.28; drop = r.z - ze
    boards(b, r, w, drop); r.gutter(GUTTER, UMB, drop=r.z - ze - GUTTER.height)
    w1.zone(27.98, 29.6, SOF); w2.zone(27.98, 29.6, SOF); w.band(27.82, MOULD.scaled(1, 1.1), MARB)
    for f in (S, E, W): courses(f, (24.17, 19.9))
    ys, xs = 13.10 + 1.2755 * np.arange(-10, 11), 13.68 + 1.2755 * np.arange(-11, 12); on = lambda f, us, reach=.9: [u for u in us if -reach < u < f.L + reach]
    eave(b, w, r, drop, 28.03, {0: on(S, [x - U0 for x in xs]), 1: on(E, [y - V0 for y in ys]), 2: [.35, 1.62, 2.90, 4.17], 3: on(W, [W.u_of(*A(U0, y)) for y in ys])}, (.92,), plain=(2, 3))
    # ---- lawn side
    c = [5.10 + 2.641 * k - V0 for k in range(7)]
    for u in c: sunk(E, W2, u, R2[0], 23.30); sunk(E, W3, u, R3[0], 27.80)
    for u in ((c[1] + c[2]) / 2, (c[4] + c[5]) / 2): line(E, u, 18.05, 27.8, .018)
    gz = (15.89, 16.18, 16.65); r1 = .953
    for u in c[1:6]: n = E.recess(Opening(1.62, 18.90 - 14.7, depth=.10), u, 14.7); n.put(G1, n.L / 2, 16.43); courses(n, gz[:2], (), FINE, .05); courses(n, gz[2:], [(n.L / 2 - .60, n.L / 2 + .60)], FINE, .05)
    for u in (c[0], c[6]):
        E.put(Door(2 * r1, 18.82 - FLOOR, shape="round", leaves=2, leaf=LEAF, frame=.07, mat=FR, depth=.20, segs=(20, 10, 5), use="lobby", fan=Fan(rings=((.34, .055),), spokes=((0, .34, 1, None), (.34, 1, [90], .05)), n=18, bar=.11)), u, FLOOR)
        with E.on(u, 18.82 - r1) as p:
            t = np.radians(np.linspace(0, 180, 25)); p.surround(np.c_[np.cos(t) * r1, np.sin(t) * r1], P.flat(.32, .06), MARB); ring_joints(p, r1 + .005, r1 + .315, 13, -.0615)
    cut = [0, c[0] - r1, c[0] + r1, c[1] - .81] + [q for k in range(1, 5) for q in (c[k] + .81, c[k + 1] - .81)] + [c[5] + .81, c[6] - r1, c[6] + r1, E.L]
    for i, (u0, u1) in enumerate(zip(cut[0::2], cut[1::2])):
        q = E.pier(u0, u1, 14.2 if i else 13.9, 18.05, .008, mat=BASE, wrap=(S.L, 0) if i == 0 else (0, 0)); free = 0 < i < 7; strip(q, 17.82, LOWBELT, MARB) if free else q.band(17.82, LOWBELT, MARB); rustic(q, gz, 14.2 if i else 13.9, 17.83, out=.042, free=free)
        for f in q:
            if f.L > .2: courses(f, gz, (), (1,))
    # ---- University Road
    for x in (5.3, 8.0, 10.7, 22.8): sunk(S, W2, x - U0, R2[0], 23.30); sunk(S, W3, x - U0, R3[0], 27.80)
    # ---- north-west side
    for u in c[::-1]: q = W.u_of(*A(U0, V0 + u)); sunk(W, W2, q, R2[0], 23.30); sunk(W, W3, q, R3[0], 27.80)
    for f, u, z, h in ((E, 2.55 - V0, 14.6, "roof_copper"), (E, 23.47 - V0, 14.9, "roof_copper"), (S, .8, 16.6, UMB), (N, 1.0, 20.0, UMB), (W, .7, 18.8, UMB), (W, W.L - .8, 16.6, UMB)): leader(f, u, z, 27.62, 1.80, ze, h, tint=96 if h == "roof_copper" else None)
    north_east(b, r, e0, e1, n0, nb)


def north_east(b, r, e0, e1, n0, nb):
    """The covering as the laser survey has it: hips and slopes follow the low block on all four sides, and the roof is cut off along the tall block. Its north-east edge therefore climbs
    half a metre toward the west, away from the gutter, which is kept level; a brown board closes the gap."""
    y = lambda x: (nb + 24.63 - x * SA) / CA; n1 = y(e1); h = (n1 - n0) / 2; t = (n1 - y(e0)) / (1 - SA / CA); H, W, E = A(e0 + t, n1 - t), A(e0 + h, n0 + h), A(e1 - h, n0 + h); a, c, d, e = A(e0, n0), A(e1, n0), A(e1, n1), A(e0, y(e0))
    F = r.F; F.n[2] = (SA, -CA); F.d[2] = (-CA, -SA); F.c[2] = np.dot(F.n[2], d)
    for f, q in zip(sorted(r.facets, key=lambda f: f["e"]), ([a, c, E, W], [c, d, E], [d, H, W, E], [e, a, W, H])): f["ring"] = np.array(q, float); f["z"] = r._z(f["k"], f["e"], f["ring"])
    capped(r); z = float(r._z(0, 3, [H])[0]); b.poly([(*d, r.z - .002), (*e, r.z - .002), (*H, z)], UMB)


def joint(b):
    """White metal and glass between the two blocks, 5 m wide, set back behind the corner of the low one."""
    x, top = 29.57, 28.55; ya = VB + .02; h = top - .05 - FLOOR; w = b.walls([(x, ya), (x, Y0)], top, 14.8, "metal_panel_light", closed=False, name="joint", shadow=False); f = w[0]; L = f.L; zs = (18.72, 20.40, 23.05, 24.31, 26.97)
    f.put(Curtain(L - .02, h, cols=[(y - ya - .01) / (L - .02) for y in (-2.2, -.98, .24, 1.47)][1:], rows=[(z - FLOOR) / h for z in zs], cap=(.065, .07), hcap=(.055, .06), mat="paint_white", glass="glass_window", spandrel=(1, 3, 5), spandrel_mat="paint_white", depth=.05), L / 2, FLOOR, use="lobby")
    x2 = 8.7; v = b.walls([(x2, Y0), (x2, ya)], top, 19.2, "metal_panel_light", closed=False, name="joint north", shadow=False); g = v[0]
    g.put(Curtain(g.L - .02, top - .05 - 20.9, cols=3, rows=[(z - 20.9) / (top - .05 - 20.9) for z in zs[2:]], cap=(.065, .07), hcap=(.055, .06), mat="paint_white", glass="glass_window", spandrel=(1, 3), spandrel_mat="paint_white", depth=.05), g.L / 2, 20.9, use="lobby")
    for r in (w, v): r.band(top - .06, Profile().by(.05).by(0, .08).to(0, .08), "paint_white")
    b.quad((x2, VB, top), (x, VB, top), (x, Y0, top), (x2, Y0, top), "roof_membrane_grey"); b.box(11.12, 11.46, VB, Y0, top - .02, top + .12, "paint_white", skip="D", lod=MID)      # a light line crosses the dark strip in the aerial of 2025
    b.shadow_box(x2, x, VB, Y0, 15, top); b.foot_ok(4, "photographs 001 and 005: the glass of the joint runs down into the planting", x, 0, 3.2)


# ------------------------------------------------------------------------------------------------ outside
FLIGHTS = ((4.03, 16.97), (8.60, 18.32), (13.45, 19.67), (20.40, 21.02))         # first riser, upper level; nine risers of 15 cm, treads of 30 cm
SL, SR = 59.80, 62.0                                                             # width of the stairs between their cheeks
YP, ZP = 20.75, 23.38                                                            # front of the plenum beside them, height of its grating


def flight(p, w, n, rise, run, mat, below=.5):
    """Steps between two cheeks: like p.steps, without the ends that nobody sees."""
    a = w / 2
    for k in range(n):
        y, z, lo = -k * run, -k * rise, -(k + 1) * rise if k < n - 1 else -n * rise - below; p.sweep([(-a, y), (a, y)], Profile(0, lo).to(0, z - .045).to(.02, z - .04).to(.02, z).to(0, z), mat, caps=False, lod=FINE, tol=(0, 0, 0), min_out=(0, 0, 0)); p.quad((-a, y, lo), (a, y, lo), (a, y, z), (-a, y, z), mat, lod=(1,))
        if k < n - 1: p.quad((-a, y - run, lo), (a, y - run, lo), (a, y, lo), (-a, y, lo), mat, lod=MID)
    p.collide_quad((-a, -n * run, -n * rise), (a, -n * run, -n * rise), (a, 0, 0), (-a, 0, 0))


def ground(b, P, mat, lod=ALL):
    """A sloping piece of ground, counter-clockwise from above. One walks on the very triangles that are drawn: its corners do not lie in one plane, and every other way to cut it would run up to half a metre beside them."""
    V = np.array(P, float); I = earcut2([V[:, :2]], V[:, 2]); b.emit(V, I, np.broadcast_to(newell(V) / np.linalg.norm(newell(V)), V.shape), V[:, :2], mat, lod=lod); b.collide(V, I)


def bed(b, P, foot, out=(), mat="mulch_pine", side=None):
    """Planting bed (or walk) as a closed body: P goes counter-clockwise, its sides reach down to `foot`; out = numbers of the edges that stand free."""
    P = [tuple(map(float, q)) for q in P]; ground(b, P, mat)
    for i, (q, r) in enumerate(zip(P, P[1:] + P[:1])):
        Q = [(*q[:2], foot), (*r[:2], foot), r, q]; b.quad(*Q, side or ("concrete_white" if i in out else mat), lod=MID if i in out else FINE)
        if i in out: b.collide_quad(*Q)


def stairs(b):
    """Forty-seven steps between the lawn and Clifton Road along the south-east end: four flights and a longer fifth one, concrete cheeks, iron rails, beds of pine bark on both sides."""
    m, W = (SL + SR) / 2, SR - SL; CON = "concrete_white"; EVEN = "step_concrete"
    lev = [(6.43, 8.60, 16.97), (11.0, 13.45, 18.32), (15.85, 20.40, 19.67), (22.80, 31.6, 21.02), (34.3, 35.5, 22.52)]
    for y, z in FLIGHTS:
        with b.at(m, y + 2.4, z) as p: flight(p, W, 9, .15, .30, EVEN)
    with b.at(m, 34.3, 22.52) as p: p.steps(W, 10, .15, .30, EVEN, below=.6, lod=MID)
    with b.at(m, 35.5, 22.67) as p: p.steps(W, 1, .15, .30, EVEN, below=.3, lod=MID)
    for y0, y1, z in lev:
        b.quad((SL, y0, z), (SR, y0, z), (SR, y1, z), (SL, y1, z), "walk_concrete", lod=MID); b.collide_quad((SL, y0, z), (SR, y0, z), (SR, y1, z), (SL, y1, z))
        for x, k in ((SL, 1), (SR, -1)): b.quad(*[(x, y0, z - 2.4), (x, y0, z), (x, y1, z), (x, y1, z - 2.4)][::k], EVEN, lod=MID)
    # the walk before the first step; above the last flight two more steps and a walk that turns to the pavement of Clifton Road (lidar: 22.67, 22.82, 22.97)
    q = [(SL - .15, 1.95, 15.64), (62.22, 1.95, 15.62), (62.06, 2.7, 15.62), (SR, 4.03, 15.62), (SL, 4.03, 15.62), (SL, 3.0, 15.63), (SL - .15, 3.0, 15.63)]; ground(b, q, "walk_concrete", MID)
    bed(b, [(SL, 35.5, 22.67), (SR, 35.5, 22.67), (SR, 37.3, 22.68), (58.55, 37.3, 22.68), (59.65, 36.0, 22.67), (SL, 35.9, 22.67)], 21.4, mat="walk_concrete", side=EVEN)
    top = [(58.5, 37.3, 22.82), (SR, 37.3, 22.82), (SR, 37.55, 22.82), (60.45, 37.85, 22.83), (58.25, 39.5, 22.90), (57.3, 41.25, 22.95), (56.35, 42.15, 22.97), (55.6, 43.0, 22.95), (54.6, 42.45, 23.0), (55.5, 41.2, 23.02), (56.5, 39.9, 22.92), (57.9, 38.05, 22.83)]
    ground(b, top, "walk_concrete"); b.paving.append(np.round(b.campus(np.array(top)[:, :2]), 2).tolist())
    for q, r in zip(top, top[1:] + top[:1]): b.quad((*q[:2], 21.6), (*r[:2], 21.6), r, q, EVEN, lod=MID)
    b.handrail([(60.4, 37.78, 22.83), (58.2, 39.42, 22.90)], h=.96, r=.021, mat=IRON, posts=(.08, 1.37, 2.66), n=(6, 3, 5))
    far = [(4.03, 15.62), (6.43, 16.97), (8.60, 16.97), (11.0, 18.32), (13.45, 18.32), (15.85, 19.67), (20.40, 19.67), (22.80, 21.02), (31.6, 21.02), (34.3, 22.52), (37.3, 22.75)]
    for (y0, z0), (y1, z1) in zip(far[:-1], far[1:]): b.quad((SL, y0, z0), (SR, y0, z0), (SR, y1, z1), (SL, y1, z1), EVEN, lod=FAR)
    # ---- cheeks: they follow the steps 27 cm above the nosings and run level beside the landings
    top = [(3.45, 15.80)]
    for (y, z), nx in zip(FLIGHTS, [f[0] for f in FLIGHTS[1:]] + [23.4]): top += [(y - .03, z - 1.20 + .27 - .02), (y + 2.4 - .24, z + .13), (nx - .5, z + .13)]
    foot = [(15.8, 17.0), (11, 15.4), (6.4, 14.5)]
    for x0, x1, T, B in ((SL - .15, SL, [*top[:-3], (YP, 19.80)], [(YP, 18.0), *foot]), (SR, SR + .15, top, [(23.4, 18.4), (20.4, 18.0), *foot])):
        b.slab([(3.45, 14.9), *T, *B], x0, x1, CON, lod=MID); b.collide(np.array([(x, y, z) for y, z in T for x in (x0, x1)]), [t for i in range(len(T) - 1) for t in ((2 * i, 2 * i + 1, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 2))])
        x = x1 if x0 < 60 else x0
        for (ya, za), (yb, zb) in zip(T[:-1], T[1:]): b.collide_quad((x, ya, za - 1), (x, yb, zb - 1), (x, yb, zb), (x, ya, za))
    b.box(SL - .45, SL - .02, 3.0, 3.45, 14.9, 15.80, CON, skip="D", lod=MID)
    # ---- beds of the left side, between the house and the cheek
    a = X1 + .05; e = SL - .15
    bed(b, [(a, 1.95, 15.67), (e, 1.95, 15.64), (e, 4.0, 15.76), (e, 6.6, 16.05), (a, 6.6, 16.42), (a, 4.0, 15.98)], 14.4); bed(b, [(a, 6.6, 17.06), (e, 6.6, 17.03), (e, 8.6, 17.12), (e, 11.0, 17.95), (a, 11.0, 18.0), (a, 8.6, 17.26)], 14.6)
    bed(b, [(a, 11.0, 18.36), (e, 11.0, 18.34), (e, 13.45, 18.40), (e, 15.85, 19.20), (a, 15.85, 19.30), (a, 13.45, 18.5)], 16.0); bed(b, [(a, 15.85, 19.80), (e, 15.85, 19.72), (e, YP + .02, 19.76), (a, YP + .02, 20.35)], 17.2)
    for y, z in ((6.6, 17.10), (11.0, 18.43), (15.85, 19.88)): b.box(a - .02, e + .01, y - .08, y + .08, z - 3.2, z, CON, skip="DL", collide=True, lod=MID)
    b.pit([(57.6, 1.95), (62.2, 1.95), (62.09, 3.0), (62.07, 4.4), (62.07, 11.0), (57.6, 11.0)], 14.9)                       # the drawn slope is higher than the lowest beds and steps
    # ---- beds of the right side, up to the podium of the Grace Crum Rollins building, and the bank up to the hedges at the top
    f = SR + .15; path = [(SR, 4.2, 16.40), (62.06, 2.6, 16.37), (62.22, 1.6, 16.31), (62.5, 1.05, 16.26)]
    b.quad((SR + .2, 4.207, 15.9), (SR, 4.2, 15.9), (SR, 4.2, 16.40), (SR + .2, 4.207, 16.40), CON, lod=FINE)
    for (xa, ya, za), (xb, yb, zb) in zip(path[:-1], path[1:]):
        d = np.array([xb - xa, yb - ya]); d /= np.hypot(*d); n = np.array([-d[1], d[0]]) * .2                        # into the bed
        b.quad((xa, ya, 14.9), (xb, yb, 14.9), (xb, yb, zb), (xa, ya, za), CON, lod=MID); b.quad((xa, ya, za), (xb, yb, zb), (xb + n[0], yb + n[1], zb), (xa + n[0], ya + n[1], za), CON, lod=MID); b.quad((xb + n[0], yb + n[1], zb - .3), (xa + n[0], ya + n[1], za - .3), (xa + n[0], ya + n[1], za), (xb + n[0], yb + n[1], zb), CON, lod=FINE); b.collide_quad((xa, ya, 14.9), (xb, yb, 14.9), (xb, yb, zb), (xa, ya, za))
    with b.at(0, 0, 0, tint=92) as p: p.garden_wall([(62.45, 1.2), (65.0, 1.2)], 16.26, "granite_ashlar", thick=.32, base=14.9, coping=.12, over=.02)
    with b.at(63.62, 1.04, 15.62, tilt=(90, 0)) as p: p.revolve(Profile(0, -.02).to(.085, -.02).to(.085, .02).to(.06, .02).to(.06, .11).to(.045, .13).to(0, .13), "steel_brushed" if "steel_brushed" in MAT else "aluminium", n=(10, 0, 0), lod=FINE)
    G = ((1.3, 65.0), (6.6, 65.9), (11.0, 66.5), (15.85, 66.4), (20.4, 65.5), (30.5, 65.0), (37.3, 64.9)); h = dict(G)              # there the sloping wall of the podium comes down (photograph 006, lidar)
    bed(b, [(62.3, 1.75, 16.12), (62.6, 1.3, 16.12), (h[1.3], 1.3, 16.12), (h[6.6], 6.6, 17.05), (f, 6.6, 17.02), (f, 4.2, 16.35)], 14.6, (2,)); bed(b, [(f, 6.6, 17.06), (h[6.6], 6.6, 17.05), (h[11.0], 11.0, 18.40), (f, 11.0, 18.06)], 14.8, (1,))
    bed(b, [(f, 11.0, 18.36), (h[11.0], 11.0, 18.40), (h[15.85], 15.85, 19.75), (f, 15.85, 19.45), (f, 13.45, 18.46)], 16.0, (1,)); bed(b, [(f, 15.85, 19.80), (h[15.85], 15.85, 19.75), (h[20.4], 20.4, 21.0), (h[30.5], 30.5, 21.1), (f, 30.5, 20.95), (f, 22.9, 20.98), (f, 20.4, 19.95)], 17.0, (1, 2))
    bed(b, [(SR + .02, 30.5, 20.98), (h[30.5], 30.5, 21.1), (h[37.3], 37.3, 22.6), (SR + .02, 37.3, 22.76), (SR + .02, 34.3, 22.44), (SR + .02, 31.7, 21.05)], 18.6, (1, 2))
    b.quad((f, 23.4, 20.98), (f, 30.5, 20.95), (SR, 30.5, 21.02), (SR, 23.4, 21.02), CON, lod=MID)
    for y, z, x in ((6.6, 17.10, 63.4), (11.0, 18.46, 63.95), (15.85, 19.89, 62.95)): b.box(f - .01, x, y - .08, y + .08, z - 3.2, z, CON, skip="D", collide=True, lod=MID)
    # ---- iron: a pipe rail on both sides of every flight, ends with a ball; pickets on the left cheek of the first flight and along the first cross wall
    for i, (y, z) in enumerate((*FLIGHTS, (31.6, 22.52))):
        run = 2.4 if i < 4 else 3.0; rise = 1.35 if i < 4 else 1.5; lo, hi = y - (.75 if i == 0 else .25), y + run + .12
        for x in (SL + .10, SR - .13):
            P0, P1 = np.array([x, lo, z - rise + .84]), np.array([x, hi, z + .84]); b.pipe([P0, P1], .021, IRON, n=(6, 3, 0), lod=MID)
            for q, zz in ((lo, z - rise), (hi, z)): b.pipe([(x, q, zz - .02), (x, q, zz + .84)], .017, IRON, n=(5, 3, 0), lod=MID, caps=False)
            mid = (lo + hi) / 2; b.pipe([(x, mid, z - rise + .4), (x, mid, (P0[2] + P1[2]) / 2)], .017, IRON, n=(5, 0, 0), lod=FINE, caps=False)
            for q in (P0, P1):
                with b.at(*q) as p: p.revolve(Profile(0, -.045).to(.045, 0).to(0, .045), IRON, n=(6, 0, 0), caps=False, lod=FINE)
            b._fence_collide(np.array([x, lo, z - rise]), np.array([x, hi, z]), .85)
    x = SL - .075
    with b.lod(FINE): b.handrail([(x, 3.5, 15.82), (x, 5.95, 17.10), (x, 6.45, 17.10)], h=.88, mat=IRON, kind="pickets", posts=(.03, 1.45, 3.2), spacing=.13); b.handrail([(a + .12, 6.6, 17.10), (x, 6.6, 17.10)], h=1.05, mat=IRON, kind="pickets", posts=(.02, x - a - .14), spacing=.14)
    ring = np.array([(SL, 1.95), (62.2, 1.95), (SR, 4.4), (SR, 37.3), (SL, 37.3)]); b.paving.append(np.round(b.campus(ring), 2).tolist())
    b.foot_ok(4, "photographs 001 and 005: sills of the ground storey 0.8 m above the brick, the bed under them is raised", 50, Y0, 8); b.foot_ok(7, "the ends of the steps are hidden between cheeks that reach the ground", 61, 7.5, 3.0); b.foot_ok(5, "photograph 006: rails of one pipe on both sides, cheeks of 27 cm", 61, 12, 14)


def nameplate(b):
    """Name of the school between two white posts on a concrete foot, beside the stairs (photograph 006; ordinary letters, no emblem)."""
    t = np.radians(np.linspace(-90, 90, 6)); ring = np.r_[np.c_[.40 + np.cos(t) * .13, np.sin(t) * .13], np.c_[-.40 - np.cos(t) * .13, -np.sin(t) * .13]]
    def words(p, text, h, z, mat):
        from kit.classical import _glyphs
        g, (a, c), big = _glyphs(text, "DejaVu Sans", "bold"); k = h / _glyphs("H", "DejaVu Sans", "bold")[2]
        for q in g:
            q = q.simplify(.033 * h / k); area = lambda r: float((np.roll(r[:, 1], -1) * r[:, 0] - np.roll(r[:, 0], -1) * r[:, 1]).sum()); rs = [np.array(r.coords)[:-1] * k - [(a + c) / 2 * k, -z] for r in (q.exterior, *q.interiors)]; rs = [r if (area(r) > 0) == (i == 0) else r[::-1] for i, r in enumerate(rs)]
            p.poly([(x, -.0255, v) for x, v in rs[0]], mat, holes=[[(x, -.0255, v) for x, v in r] for r in rs[1:]], lod=FINE)
    with b.at(58.86, 2.72, 0) as p:
        p.extrude(ring, 15.4, 15.98, "concrete_smooth", lod=MID); p.collide_box(-.5, .5, -.1, .1, 15.4, 16.9)
        for x in (-.37, .37): p.pipe([(x, 0, 15.97), (x, 0, 16.94)], .047, FR, n=(10, 4, 0))
        p.box(-.325, .325, -.022, .022, 16.09, 16.795, FR, skip="T", lod=MID, bevel=0); p.box(-.325, .325, -.022, .022, 16.795, 16.92, "sign_dark", skip="D", lod=MID, bevel=0)
        p.letters("EMORY", .062, FR, z=16.826, y=-.0255, width=.31)
        for q, z in zip(("Nell Hodgson", "Woodruff", "School of", "Nursing"), (16.675, 16.59, 16.505, 16.42)): words(p, q, .046, z, "paint_charcoal")
        p.quad((-.26, -.0255, 16.368), (.26, -.0255, 16.368), (.26, -.0255, 16.373), (-.26, -.0255, 16.373), "paint_charcoal", lod=FINE); words(p, "1520", .085, 16.225, "paint_charcoal")


def aprons(b):
    """Brick between the doors on the lawn and the concrete walk round it. Photographs 001 and 005 laid on the ground of the lidar; both show the lawn as a circle, checked in the vertical photograph of 2025."""
    E = FLOOR - .008; south = [[(30.45, -22.9, E), (32.2, -22.85, E), (32.3, -20.2, E), (30.65, -20.2, E)], [(32.2, -22.85, E), (38.7, -22.2, 15.10), (40.7, -21.9, 14.97), (41.5, -21.4, 14.94), (39.7, -19.8, 15.08), (36.0, -20.3, 15.29), (32.3, -20.2, E)]]
    north = [[(31.58, -7.15, E), (33.3, -7.3, E), (33.5, -4.5, E), (31.78, -4.3, E)], [(36.95, 1.0, E), (41.9, 1.0, E), (41.9, 2.62, E), (37.3, 2.62, E)],
             [(33.3, -7.3, E), (38.6, -8.2, 15.50), (40.9, -7.9, 15.45), (42.5, -5.9, 15.46), (45.4, -4.4, 15.45), (47.2, -4.2, 15.42), (44.3, -1.0, 15.53), (41.9, 1.0, E), (36.95, 1.0, E), (38.9, -2.6, 15.54), (40.5, -4.1, 15.49), (39.1, -5.2, 15.51), (36.2, -5.4, 15.54), (33.5, -4.5, E)]]
    for P in (*south, *north): b.poly(P, "paver_brick"); b.paving.append(np.round(b.campus(np.array(P)[:, :2]), 2).tolist())
    for P in (south[1], north[2], south[0][:2], south[0][2:], north[0][:2], north[0][2:], north[1][1:3], north[1][3:] + north[1][:1]):
        for q, r in zip(P[:-1], P[1:]): b.quad((*q[:2], q[2] - .5), (*r[:2], r[2] - .5), r, q, "mulch_pine", lod=MID)
    b.pit([(30.6, -23.2), (32.2, -23.0), (36.0, -22.6), (36.0, -20.0), (32.2, -19.9), (30.8, -19.9)], FLOOR - .05, open=False)
    # the walk itself, 1.85 m wide round the lawn, and on to the foot of the stairs
    t = np.linspace(0, np.pi, 25); ring = lambda r, t: np.c_[48.2 + r * np.cos(t), -14.0 + r * np.sin(t)]
    for h in (0, np.pi): b.paving.append(np.round(b.campus(np.r_[ring(9.9, t + h), ring(8.05, t[::-1] + h)]), 2).tolist())
    b.paving.append(np.round(b.campus(np.array([(56.6, -8.0), (57.9, -10.6), (58.1, -14.0), (62.6, -14.0), (62.6, 1.0), (62.2, 1.95), (SL - .15, 1.95), (59.4, -5.0), (58.4, -7.0)])), 2).tolist())


def areaway(b):
    """Shaft before the basement on Clifton Road under a steel grating (lidar: floor at 20.0); it turns the corner and ends beside the stairs as a cream plenum with a louvre in its front."""
    x0, x1, y1, z, t = 45.4, 59.80, 36.0, ZP, .25; xa, ym = X1 + .05, 31.4; CON = "concrete_smooth"
    flat = lambda *q: (b.quad(*[(x, y, z) for x, y in q], "roof_metal_dark", lod=ALL, tint=100), b.collide_quad(*[(x, y, z) for x, y in q]))
    flat((x0 + t, Y1), (57.6, Y1), (57.6, y1 - t), (x0 + t, y1 - t)); flat((57.6, Y1), (x1 - t, Y1), (x1 - t, ym - .12), (57.6, ym - .12)); flat((xa, YP + t), (x1 - t, YP + t), (x1 - t, Y1), (xa, Y1))
    bar = lambda xa, xb, ya, yb: b.quad((xa, ya, z + .02), (xb, ya, z + .02), (xb, yb, z + .02), (xa, yb, z + .02), "aluminium", lod=FINE, tint=88)
    for x in np.arange(x0 + t + .1, x1 - t, .16): bar(x - .012, x + .012, Y1, y1 - t if x < 57.6 else ym - .1)
    for y in np.arange(YP + t + .1, Y1, .16): bar(xa, x1 - t, y - .012, y + .012)
    for y in (31.1, 32.7, 34.3): bar(x0 + t, 57.6, y - .02, y + .02)
    b.box(x0, x0 + t, Y1, y1, 21.0, z + .06, CON, skip="DF", collide=True, lod=MID); b.box(x0 + t, 57.6, y1 - t, y1, 20.8, z + .06, CON, skip="DLR", collide=True, lod=MID); b.box(57.6, 57.75, ym, y1, 20.0, z + .06, CON, skip="D", collide=True, lod=MID)
    # ---- the plenum: front toward the lawn, long side along the walk
    w = b.walls([(xa, YP), (x1, YP), (x1, ym)], z + .08, [18.6, 18.9], WALL, closed=False, name="plenum", shadow=False); f, g = w
    f.put(Window(1.32, .92, Louver(.07, "aluminium", blade=.06), div_x=(-.22,), frame=.045, mullion=.05, mat="aluminium", depth=.07, div_z=[.46], lod2=False), .70, 20.90)
    for u in (.42, 1.02):
        with f.on(u, 20.62) as p: p.quad((-.17, -.003, 0), (.17, -.003, 0), (.17, -.003, .09), (-.17, -.003, .09), "shadow_void", lod=FINE)
    f.pier(1.58, f.L, 18.6, z + .14, .05, mat=WALL, wrap=(0, .33))
    b.box(xa + 1.58, x1, YP, YP + t, z + .08, z + .14, WALL, skip="DFR", bevel=0, lod=MID); b.box(x1 - t, x1, YP + t, YP + .33, z + .08, z + .14, WALL, skip="DFR", bevel=0, lod=MID)      # its head goes back over the whole wall
    for q in (((xa, YP), (x1, YP), (x1, YP + t), (xa, YP + t)), ((x1 - t, YP + t), (x1, YP + t), (x1, ym), (x1 - t, ym))): b.quad(*[(x, y, z + .08) for x, y in q], WALL, lod=MID); b.collide_quad(*[(x, y, z + .08) for x, y in q])
    for (xp, yp), (xq, yq) in zip([(x1 - t, ym), (x1 - t, YP + t)], [(x1 - t, YP + t), (xa, YP + t)]): b.quad((xp, yp, z - .02), (xq, yq, z - .02), (xq, yq, z + .08), (xp, yp, z + .08), WALL, lod=FINE)
    b.box(57.6, x1 - .01, ym - .12, ym, 20.8, z + .08, WALL, skip="D", collide=True, lod=MID)
    # ---- bed between the grating and the last flight, on a low wall beside the steps: the clipped hedge on it (top 24.05) belongs to the planting
    b.box(x1 - .15, x1, ym, 35.95, 20.6, 23.0, "concrete_white", skip="D", collide=True, lod=MID)
    bed(b, [(57.7, ym, 22.92), (x1 - .15, ym, 22.92), (x1 - .15, 36.0, 22.86), (58.5, 37.35, 22.85), (57.85, 38.1, 22.83), (56.9, 37.6, 22.84), (56.9, y1, 22.88), (57.7, y1, 22.9)], 20.6)
    b.shadow_box(xa, x1, YP, ym, 19.5, z)


def build():
    b = Building("nursing", "Nell Hodgson Woodruff School of Nursing", osm=["way/40860286"], origin=(17.78, 818.52), angle=-57.58, floors=(FLOOR, 19.9, UPPER, 28.3, 32.4)); b.thrift = "far"
    tall(b); low(b); joint(b); stairs(b); areaway(b); aprons(b); nameplate(b)
    b.note("School of Nursing: the well in the tall roof is measured (laser, aerial of 2025), the two exhaust fans in it stand for three laser tops at 38.6 to 38.8; the roof of the joint lies in shade between the eaves in the aerial: a grey membrane, and what the light line across it at x 11.3 is (kerb, or the head of the end wall) is not known.")
    b.note("School of Nursing: the north-west side of the low block and the north-west end of the glazed joint are in no photograph; windows repeat the lawn side.")
    b.note("School of Nursing: ground windows of the tall block at the south-east half of the lawn front stand behind trees in all photographs; three-light windows as beside the portal are a guess.")
    b.note("School of Nursing: the Clifton Road front is photographed only round the entrance; the rows beyond continue the measured grid of both corners. Down pipes there are a guess.")
    b.note("School of Nursing: the area way beside the Clifton Road front, its grating and the plenum beside the stairs are known from lidar and from one glimpse up the stairs (photograph 006); height and pattern of the grating are measured, its bars are not.")
    b.note("School of Nursing: brick aprons and the round walk are measured in photographs 001 and 005; the walk from there to the foot of the stairs is a guess.")
    b.note("School of Nursing: the soffit vents of the Clifton Road side repeat those of the lawn front.")
    return b


if __name__ == "__main__": build().save(budget=(45000, 9000, 900), check="--check" in sys.argv)
