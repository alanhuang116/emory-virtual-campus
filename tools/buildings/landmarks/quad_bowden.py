"""Henry L. Bowden Hall (Ivey & Crook 1951, built as the History Building) on the Quad. Emory no. 1560, OSM way/41380318.

Frame: x runs to the right (south-west) along the Quad front, y into the building (south-east), z = world height. Roof from the 2018 lidar; Quad front, north-east end and the
old rear wall from photographs of the 1950s, the 1980s, 2006 and 2015 solved together (poses/bowden*.json): 1 to 5 cm. The rear addition: lidar only, see the notes."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, ".."), HERE]
import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from kit import *
from kit.openings import _inset, _Leaves
from quad_carlos_hall import face, glaze, lip, panes_of

MS, WH, GR, PK, ST, CU, PW, PC, BZ = "marble_slab", "marble_white", "marble_grey", "marble_pink", "stucco_cream", "roof_copper", "paint_white", "paint_cream", "bronze_dark"
X0, X1, Y0, Y1, AX, MY = -.15, 45.97, -.25, 15.05, 22.92, 7.37              # wall faces, axis of the entrance, middle of the narrow ends
EAVE, OV, SOF = 10.20, 1.14, 10.14                                          # covering at the eave line, overhang, underside of the eaves
SIDE = [3.66 + 2.77 * k for k in range(7)]; BAYS = sorted([AX - s for s in SIDE] + [AX + s for s in SIDE]); ENDS = [MY + 2.71 * k for k in range(-2, 3)]
RI, RO, SPR, DEEP = 1.93, 2.38, 6.62, .52                                   # entrance arch: inner and outer radius, springing line, depth of the recess
FLOOR, WELL = .32, .36                                                      # threshold, grating over the areaway

# ---- mouldings, (out, up)
PLINTH = Profile().by(.028).by(0, .325).by(.03).torus(.11, .032).by(-.022).to(0, .47)
BELT = Profile().by(.03).by(0, .10).by(.012).torus(.135, .042).by(-.012).to(0, .262)
SILL = Profile().by(.045).by(0, .025).torus(.105, .038).by(-.014).to(0, .16)
LEDGE = Profile().by(.03).by(0, .03).by(-.012).by(0, .15).cavetto(.045, .045, 3).by(.012).by(0, .06).to(0, .30)
CORN = Profile().by(.03).by(0, .03).by(.17).by(0, .085).by(.018).cyma(.032, .045, n=3).by(0, .015).to(0, .185)
ARCH = Profile(RO - RI, 0).to(RO - RI, .085).to(.315, .085).to(.300, .058).to(.165, .058).to(.150, .030).to(0, .030).to(0, -.012)      # three flat steps


class Lunette(Window):
    """Half-round window over the door: three lights, 3 panes wide, between two broad posts. Its glazing bars run through on one height."""
    def __init__(self, **kw): super().__init__(2 * (RI - .02), SPR + RI - .02 - 6.40, shape="round", depth=.07, mat=PW, segs=(36, 14, 6), **kw)
    def inset2(self): return .17
    def lights3(self, l): o = _inset(self.outline(l), .115); o[:2, 1] = .16; q = Polygon(o); return [q.intersection(box(a, 0, c, 9)) for a, c in ((-9, -.79), (-.50, .50), (.79, 9))]
    def fill(self, p, mat):
        y, m, g = self.depth, self.mat, self.glass; L = self.lights3(0); ring = lambda q: np.array(q.exterior.coords)[:-1] if q.exterior.is_ccw else np.array(q.exterior.coords)[:-1][::-1]
        face(p, Polygon(self.outline(0)).difference(unary_union(L)), y, m); V = [-1.45, -1.12, -.167, .167, 1.12, 1.45]; H = [.16 + .455 * k for k in (1, 2, 3)]
        for q in L: lip(p, ring(q), y, y + .04, m); glaze(p, panes_of(q, [((x, 0), (x, 9)) for x in V] + [((-9, h), (9, h)) for h in H]), ((0, y + .035), (.012, y + .035), (.020, y + .055)), m, g)
        for s in (-1, 1): p.box(s * .645 - .10, s * .645 + .10, y - .035, y, .02, self.h - .24, m, skip="B", lod=FINE)
        o = self.outline(1); p.poly(np.c_[o[:, 0], np.full(len(o), y + .055), o[:, 1]], m, lod=(1,)); [p.pane(ring(q), y, g, lod=(1,)) for q in self.lights3(1)]
        x0, x1, z0, z1 = self.cell(2); p.quad((x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1), g, lod=FAR)


# ---- windows: painted double-hung sashes, six panes over six, set back 0.27 m in a white marble reveal with a thin pink edge
def sill(p): p.sweep([(-.71, 0), (.71, 0)], SILL, WH, z=-.16, lod=MID)
def bed(p): p.quad((-.6, 0, WELL + .54), (.6, 0, WELL + .54), (.6, .30, WELL + .54), (-.6, .30, WELL + .54), "louver", lod=FINE)


kw = dict(frame=.055, depth=.27, reveal=WH, mat=PW, surround=(P.flat(.03, .005), PK, "all"), use="office")
W2, W1, W0 = Window(1.20, 2.12, Sash(3, 2, 2), extra=sill, **kw), Window(1.20, 2.62, Sash(3, 2, 2), **kw), Window(1.20, 2.255, Sash(3, 2, 2), lod2=False, extra=sill, **kw)
WW, WL = Window(1.20, 2.255, Sash(3, 2, 2), lod2=False, extra=bed, **kw), Window(1.20, 2.255, Louver(.095, PW), lod2=False, extra=bed, **kw)
WT = Window(1.18, 1.75, Sash(3, 2, 2), frame=.055, depth=.25, reveal=WH, mat=PW, surround=(P.architrave(.24, .06), WH, "all"), use="stair")


def joints(f, a, zs):
    """Fine dark joints between the big corner slabs."""
    with f.on() as p: [p.quad((a + .01, -.0035, z), (a + 1.24, -.0035, z), (a + 1.24, -.0035, z + .007), (a + .01, -.0035, z + .007), "sign_dark", lod=FINE) for z in zs]


def main_block(b):
    w = b.walls([(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)], z1=SOF, mat=MS, name="main"); F, E, R, N = w; w.zone(-9, 1.72, ST); w.zone(1.72, 2.06, WH); w.zone(9.40, 11, PK)
    u, r = (lambda x: x - X0), (lambda x: X1 - x)
    for x in BAYS: F.put(W2, u(x), 7.20); F.put(W1, u(x), 3.19); F.put(WL if abs(x - AX + SIDE[0]) < .1 else WW, u(x), -.54); F.put(Panel(1.525, .245, GR, 0, lod2=False), u(x), 5.89)
    for k, y in enumerate(ENDS):
        for f, q in ((E, y - Y0), (N, Y1 - y)): f.put(W2, q, 7.20); f.put(W1, q, 3.19); (f.put(W0, q, -.54) if f is E or k != 3 else None); f.put(Panel(1.525, .245, GR, 0, lod2=False), q, 5.89)
    for x in (2.15, 5.18, 2 * AX - 2.15, 2 * AX - 5.18): R.put(W2, r(x), 7.20); R.put(W1, r(x), 3.19); R.put(W0, r(x), -.54); R.put(Panel(1.525, .245, GR, 0, lod2=False), r(x), 5.89)
    # corner slabs, plinth, belt and fillet
    for f, a, wr in ((F, 0, (1.25, 0)), (F, F.L - 1.25, (0, 1.25)), (R, 0, (1.25, 0)), (R, R.L - 1.25, (0, 1.25))): q = f.pier(a, a + 1.25, 2.17, 9.41, .045, wrap=wr, mat=WH, tint=146); joints(q.front_side, 0, (4.71, 6.25, 7.82))
    with F.on(F.L - 1.285) as p: p.pipe([(0, -.03, 9.40), (0, -.03, 3.30), (0, -.095, 3.22), (0, -.095, 2.90), (0, -.03, 2.82), (0, -.03, 2.17)], .021, "copper_brown", n=(6, 4, 0), caps=False, lod=MID); [p.box(-.04, .04, -.058, 0, h, h + .025, "copper_brown", skip="B", lod=FINE) for h in (8.6, 6.9, 5.2, 3.6)]
    arch = (F, u(AX) - RO, u(AX) + RO); stairs = [(R, r(x) - .84, r(x) + .84) for x in (8.97, 2 * AX - 8.97)]
    w.band(1.715, PLINTH, WH, gaps=[arch]); w.band(2.925, BELT, PK, gaps=[arch] + stairs); w.band(9.40, P.band(.03, .085), PK, lod=FINE)
    b.note("Bowden Hall, south-west end: its windows repeat the north-east end; a photograph of the 1950s shows the same rows there.")
    return w


def entrance(b, w):
    """Arch, lunette, marble doorway with its pediment, deep porch and the door of 2015."""
    F = w.front; k = F.recess(Void(2 * RI, SPR + RI + 1.2, shape="round", depth=DEEP, reveal=WH, surround=(ARCH, WH), segs=(36, 14, 6)), AX - X0, -1.2, mat=WH); m = k.L / 2; yb = Y0 + DEEP; k.put(Lunette(use="hall"), m, 6.40)
    h = 3.36; v = k.recess(Void(1.98, h + .5, depth=1.02, reveal=PK), m, FLOOR - .5, mat=PK); q = v.recess(Void(1.69, h - .02 + .5, depth=.05, reveal=PK), v.L / 2, FLOOR - .5, mat=PC); c = q.L / 2
    with F.on(AX - X0) as p: p.keystone(.30, .37, SPR + RI + .03, 9.40, .115, .135, WH, kind="plain")
    with k.on(m) as p:
        p.sweep([(-RI, 0), (RI, 0)], LEDGE, PK, z=6.10, lod=MID); p.sweep([(-1.32, 0), (1.32, 0)], P.band(.035, .47), PK, z=3.92, lod=MID)                          # ledge under the lunette, frieze over the door
        with p.at(0, -.004, 4.385) as g: g.pediment(2.66, .63, PK, profile=CORN, tympanum=PK)
        p.surround([(.99, FLOOR), (.99, FLOOR + h), (-.99, FLOOR + h), (-.99, FLOOR)], Profile(.325, 0).to(.325, .062).to(.285, .070).to(.270, .055).to(.09, .045).to(.075, .030).to(0, .030).to(0, -.012), PK)
        for s in (-1, 1): p.box(min(s * .985, s * 1.335), max(s * .985, s * 1.335), -.085, .0, FLOOR - .1, 1.15, PK, skip="BD", lod=MID)
    # porch wall: black glass with the name, one door leaf, a narrow side light
    q.put(Window(1.60, .97, Fixed(1, 1, .012), frame=.03, depth=.03, mat=PC, glass="granite_black", use="lobby"), c, FLOOR + 2.345)
    q.put(Door(1.22, 2.17, leaves=1, leaf=Leaf("gg", (.60,), stile=.145, kick=.20, handle="pull", hand="right", plate=False), mat=PC, frame=.04, depth=.03, use="lobby", button=True, reader=False), c - .205, FLOOR)
    q.put(Window(.36, 2.13, Fixed(1, [.40], .025, muntin=.17), frame=.03, depth=.03, mat=PC, use="lobby"), c + .625, FLOOR + .03)
    with q.on(c) as p: p.letters("HENRY L. BOWDEN", .125, "bronze_ochre", z=FLOOR + 2.95, y=.02, width=1.32); p.letters("HALL", .125, "bronze_ochre", z=FLOOR + 2.72, y=.02)
    with v.on(v.L / 2 + .915, 1.32) as p: p.push_button()
    # floor of the porch, reddish step, concrete walk that joins the two paths before the door
    g = lambda x, y: float(b.ground(x, y)); yd = yb + 1.02; K = dict(tint=104, seed=108); b.box(AX - 2.2, AX + 2.2, Y0 - 1.03, Y0 - .10, -.2, FLOOR, PK, skip="BD", **K); b.box(AX - RI, AX + RI, Y0 - .10, yb, .0, FLOOR, PK, skip="BDLRF", **K); b.box(AX - .99, AX + .99, yb, yd + .1, .0, FLOOR, PK, skip="BDLRF", **K)
    X, Y = np.linspace(20.62, 25.22, 9), np.array([-3.35, -2.85, -2.35, -1.85, -1.22, -.80, -.26]); H = np.array([[max(max(g(x + d, y + e) for d in (-.3, 0, .3) for e in (-.2, 0, .2)) + .010, .15) for y in Y] for x in X]); H[:, 1:] = np.maximum.accumulate(H, 1)[:, 1:]; H = np.minimum(H, FLOOR - .035); G = np.dstack([*np.meshgrid(X, Y, indexing="ij"), H]); b.grid(G, "step_concrete", G[:, :, :2], lod=FINE); b.grid(G[::4, ::3], "step_concrete", G[::4, ::3, :2], lod=(1,))
    for e in (np.c_[np.full(7, X[-1]), Y, H[-1]], np.c_[np.full(7, X[0]), Y, H[0]][::-1], np.c_[X, np.full(9, Y[0]), H[:, 0]]): b.grid(np.stack([e - [0, 0, .4], e], 1), "step_concrete", lod=FINE)
    i = np.arange(63).reshape(9, 7); b.collide(G.reshape(-1, 3), np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)]))
    b.collide_quad((AX - 2.2, Y0 - 1.35, FLOOR - .06), (AX + 2.2, Y0 - 1.35, FLOOR - .06), (AX + 2.2, Y0 - 1.0, FLOOR), (AX - 2.2, Y0 - 1.0, FLOOR)); b.collide_quad((AX - 2.2, Y0 - 1.0, FLOOR), (AX + 2.2, Y0 - 1.0, FLOOR), (AX + 2.2, yd + .1, FLOOR), (AX - 2.2, yd + .1, FLOOR))
    for a, y0, y1 in ((RI, Y0, yb), (.99, yb, yd)):
        for s in (-1, 1): e = [(AX + s * a, y0, 0), (AX + s * a, y1, 0), (AX + s * a, y1, 4), (AX + s * a, y0, 4)]; b.collide_quad(*(e if s < 0 else e[::-1]))


def roof(b, w):
    top = offset_ring([(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)], OV - .44); z = EAVE + .27; r = b.roof(walls=w, overhang=OV, z=EAVE, stages=[stage(run=.44, rise=.27)], holes=[top], caps=False)
    r.eaves(w, drop=EAVE - SOF, slope=False, mat="wood_soffit", fascia=Profile(-.05, -.22).to(-.004, -.22).to(-.004, -.055).to(-.05, -.055), fascia_mat=BZ)
    b.sweep(offset_ring([(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)], OV), Profile(-.05, -.30).to(.028, -.30).to(.028, -.225).to(-.004, -.205), CU, z=EAVE, closed=True, lod=MID)
    main = b.roof(offset_ring(top, -.20), z=10.24, pitch=22.5, tiles=False, name="main slope")
    for e, q, rot, d in r.along(w, .6925, ends=.2):                                                                              # flat wooden blocks under the eaves, four to a bay
        with b.at(q[0], q[1], SOF, rot=rot) as p: p.box(-.145, .145, .30, OV, -.07, 0, "wood_soffit", skip="TB", tint=150, lod=FINE)
    # copper board above the lowest strip of tiles, the gutter behind it, a horn on every corner
    b.sweep(top, Profile(0, -.08).to(0, .16).by(.022, .012).by(0, .025).to(-.045, .197).to(-.045, -.24).to(-.26, -.24), CU, z=z, closed=True)
    horn = [(-.02, -.05), (-.02, .18), (.0, .30), (.06, .365), (.14, .37), (.24, .32), (.31, .22), (.345, .08), (.35, -.05)]
    for (x, y), rot in zip(top, (-45, 45, 135, -135)):
        with b.at(x, y, z + .17, rot=rot) as p: p.slab(horn[::-1], -.085, .085, CU, lod=MID)
    for x in (7.42, 38.18):
        with b.at(x, 7.34, 13.60) as p: p.revolve(Profile(.13, 0).to(.15, .10).to(.12, .22).to(.06, .29).to(0, .31), "roof_tile", n=(10, 6, 0), tint=112, lod=MID)
    b.pipe([(36.3, 6.0, 12.9), (36.3, 6.0, 13.55)], .05, "paint_black", lod=MID)
    # downpipes: green copper, the lowest two metres painted brown; round the belt and out over the plinth
    def pipe(f, u, shift=0.0):
        g = float(b.ground(*f.point(u, .3))); S = Profile(-.045, -.07).to(.045, -.07).to(.045, .07).to(-.045, .07).to(-.045, -.07); K = dict(up=(1, 0, 0), lod=MID, caps=False, tol=(0, 0, 0), min_out=(0, 0, 9), path_tol=(0, .2, 0))
        with f.on(u) as p:
            p.sweep([(0, -.62, SOF), (0, -.62, 10.02), (0, -.10, 9.62), (0, -.10, 3.36), (0, -.17, 3.26), (0, -.17, 2.88), (0, -.10, 2.78), (0, -.10, 2.40), (0, -.19, 2.24), (0, -.19, 2.02)], S, CU, **K)
            p.sweep([(0, -.19, 2.02), (0, -.19, g + .14), (0, -.32, g + .03)], S, "copper_brown", **K)
            p.box(-.11, .11, -.19, 0, 9.06, 9.30, CU, skip="B", lod=MID)
            for h, y in ((6.85, -.155), (4.80, -.155), (2.60, -.155), (1.2, -.245)): p.box(-.095, .095, y, 0, h - .02, h + .02, CU if h > 2 else "copper_brown", skip="B", lod=FINE)
    for x in (AX - 16.27, AX + 16.27): pipe(w.front, x - X0); pipe(w.back, X1 - x)
    return r


def areaway(b):
    """Grating over the areaway on both sides of the entrance and the black pipe railing along it."""
    g = lambda x, y: float(b.ground(x, y)); y1 = Y0 - .03
    for a, c in ((2.55, 19.55), (25.42, 45.1)):
        b.quad((a, -1.95, WELL), (c, -1.95, WELL), (c, y1, WELL), (a, y1, WELL), "louver"); n = int((c - a) / .15)
        for x in np.linspace(a, c, n + 1): b.box(x - .008, x + .008, -1.95, y1, WELL, WELL + .014, BZ, skip="BDF", lod=FINE)
        for y in (-1.35, -.75): b.box(a, c, y - .008, y + .008, WELL, WELL + .012, BZ, skip="BD", lod=FINE)
        b.box(a - .15, c + .15, -2.17, -1.95, -.25, WELL + .02, "step_concrete", skip="D")
        for x in (a, c): b.box(x - .15, x, -1.95, y1, -.25, WELL + .02, "step_concrete", skip="DB") if x == a else b.box(x, x + .15, -1.95, y1, -.25, WELL + .02, "step_concrete", skip="DB")
    for s in (-1, 1):
        X = [AX + s * v for v in (2.53, 23.0)]; path = [(X[0], Y0), (X[0], -2.07), (X[1], -2.07), (X[1], Y0)]
        for z in (.95, .47):
            b.pipe([(*p, z) for p in path], .022, "paint_black", n=(7, 3, 0))
            for x in X: b.pipe([(x, Y0, z), (x, Y0 - .03, z)], .05, "paint_black", n=(9, 0, 0), lod=FINE)
        for x in X[0] + s * np.arange(10) * 2.2745: b.pipe([(x, -2.07, WELL - .3), (x, -2.07, .95)], .022, "paint_black", n=(7, 3, 0), caps=False)
        for p, q in zip(path, path[1:]): b.collide_quad((*p, -.2), (*q, -.2), (*q, .95), (*p, .95)); b.collide_quad((*q, -.2), (*p, -.2), (*p, .95), (*q, .95))
    b.foot_ok(4, "the basement windows stand in an areaway under a steel grating (photographs of the 1950s, 2006 and 2015, lidar 2018)", x=AX, y=Y0, r=26)
    b.note("Bowden Hall: the areaway along the Quad front is 1.6 m deep under its grating; only the grating is modelled, the pit is not there.")


def walk(b, path, width):
    """A strip of concrete that lies on the drawn ground, from a door to the next path."""
    P_ = np.asarray(path, float); d = np.diff(P_, axis=0); L = np.r_[0, np.cumsum(np.hypot(*d.T))]; s = np.unique(np.r_[np.arange(0, L[-1], .6), L]); c = np.c_[np.interp(s, L, P_[:, 0]), np.interp(s, L, P_[:, 1])]; t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.c_[t[:, 1], -t[:, 0]]
    E = [c + n * width * k for k in (-.5, 0, .5)]; Z = np.array([[float(b.ground(*q)) for q in e] for e in E]).max(0) + .022; b.grid(np.stack([np.c_[e, Z] for e in E], 0), "step_concrete", np.stack([np.c_[np.full(len(s), k * width), s] for k in (-.5, 0, .5)], 0), lod=MID); [b.grid(np.stack([np.c_[e, Z - .3], np.c_[e, Z]], 1)[::o], "step_concrete", lod=FINE) for e, o in ((E[0], -1), (E[2], 1))]


def north_end(b, w):
    """Step-free entrance on the north-east end, where the path of the map arrives."""
    N = w.left; y = ENDS[3]; g = max(float(b.ground(-.9, y + d)) for d in (-.8, 0, .8)) + .02
    N.put(Door(1.20, 1.715 - g, leaves=1, leaf=Leaf("g", (), stile=.10, handle="pull"), transom=.50, mat=PW, frame=.055, depth=.27, reveal=WH, surround=(P.flat(.03, .005), PK), button=True, use="lobby"), Y1 - y, g)
    b.box(-2.1, X0 + .02, y - 1.1, y + 1.1, g - .4, g, "step_concrete", skip="D", collide=True)
    with N.on(Y1 - y - .95, 1.05) as p: p.wall_light("sconce")
    b.note("Bowden Hall, north-east end: the door in the fourth bay is a guess; the map has an entrance and a path there, older photographs show a window.")


def rear(b, w):
    """The two stair bays of 1951 and the addition in the middle."""
    R = w.back; r = lambda x: X1 - x
    for x in (8.97, 2 * AX - 8.97):
        g = max(float(b.ground(x + d, 15.5)) for d in (-1, 0, 1)) + .03; R.put(WT, r(x), 2.32); R.put(Window(1.18, 2.12, Sash(3, 2, 2), **{**kw, "extra": sill, "use": "stair"}), r(x), 5.80)
        R.put(Door(1.96, .73 - g, leaves=2, leaf=Leaf("gp", (.55,)), transom=.72, transom_cols=4, mat=PW, depth=.38, reveal=WH, surround=(Profile(.31, 0).to(.31, .05).to(.27, .06).to(.10, .045).to(.085, .03).to(0, .03).to(0, -.01), WH), use="stair"), r(x), g)
        with R.on(r(x)) as p: p.box(-1.31, 1.31, -.055, 0, 1.05, 1.54, WH, skip="B", lod=MID); p.sweep([(-1.46, 0), (-1.46, -.02), (1.46, -.02), (1.46, 0)], Profile().by(.03).by(0, .02).by(.16).by(0, .075).cyma(.03, .06, n=3).by(0, .02).to(0, .18), WH, z=1.54, lod=MID)
        with R.on(r(x) - 1.93, -.15) as p: p.wall_lantern(w=.16, h=.60, out=.32)
        b.box(x - 1.5, x + 1.5, Y1 - .02, Y1 + 1.7, g - .5, g, "step_concrete", skip="FD", collide=True); walk(b, [(x, Y1 + 1.6), (x, Y1 + (9.6 if x < AX else 11.2))], 1.4)
    b.note("Bowden Hall, rear: the stair doors stand on the ground as before the ramp of the 1970s, which the lidar of 2018 no longer shows; their leaves are guesses.")
    # the addition: walls 1.1 m inside the rim measured by the lidar
    x0, x1, y1, rim = 11.5, 34.35, 19.5, 11.5; a = b.walls([(x1, Y1 - .3), (x1, y1), (x0, y1), (x0, Y1 - .3)], z1=10.45, mat=MS, closed=False, name="addition"); A = a[1]; a.zone(-9, 1.72, ST); a.zone(1.72, 2.06, WH); a.zone(9.40, 11, WH)
    a.band(1.715, PLINTH, WH); a.band(2.925, BELT, PK)
    for x in [AX + s * q for s in (-1, 1) for q in SIDE[1:3]]: A.put(W2, x1 - x, 7.20); A.put(W1, x1 - x, 3.19); (A.put(W0, x1 - x, -.54) if abs(x - AX) > 7.6 else None)
    for f in (a[0], a[2]): f.put(W2, 2.7, 7.20); f.put(W1, 2.7, 3.19); f.put(W0, 2.7, -.54)
    ring = [(x0, Y1 - 3.0), (x1, Y1 - 3.0), (x1, y1), (x0, y1)]; b.sweep([(x1, Y1 - 3.0), (x1, y1), (x0, y1), (x0, Y1 - 3.0)], Profile(-.05, 0).to(.06, 0).to(.06, .10).cavetto(.32, .30, 4).to(1.02, .42).to(1.02, .56).to(1.08, .60).to(1.08, 1.17).to(-.30, 1.17).to(-.30, .0), "stucco_white", z=rim - 1.17, tol=(0, .02, .2))
    b.flat_roof(ring, 10.32, "roof_membrane"); t = [(20.1, 14.4), (25.75, 14.4), (25.75, 20.55), (20.1, 20.55)]; s = b.walls(t, z1=13.85, z0=1.9, mat="stucco_white", name="tower"); b.flat_roof(t, 13.42, "roof_gravel", parapet=.43)
    n = [(20.3, 9.0), (25.5, 9.0), (25.5, 14.45), (20.3, 14.45)]; b.walls(n, z1=12.92, z0=11.5, mat="stucco_white", name="neck", shadow=False, collide=False); b.flat_roof(n, 12.66, "roof_gravel", parapet=.26)
    for x in (21.55, 24.3): s.back.put(Window(1.20, 5.4, Fixed(3, 8), frame=.07, depth=.2, mat=PW, use="stair"), 25.75 - x, 3.6)
    # low entrance storey with a curved canopy
    g = max(float(b.ground(x, 22.7)) for x in np.linspace(17, 30, 8)) + .03; l = [(17.6, y1), (29.9, y1), (29.9, 22.2), (17.6, 22.2)]; e = b.walls([l[1], l[2], l[3], l[0]], z1=1.92, mat=ST, closed=False, name="entrance"); b.flat_roof(l, 1.50, "roof_membrane", parapet=.42); B = e[1]; q = 29.9 - AX
    B.put(Curtain(5.0, 1.72 - g, cols=[.2, .4, .6, .8], rows=[(2.35) / (1.72 - g)], mat="aluminium", doors={1: Leaf("g", (), stile=.09), 2: Leaf("g", (), stile=.09), 3: Leaf("g", (), stile=.09)}, use="lobby"), q, g)
    with B.on(q, g) as p: p.mark("door", 0, 0, 0, w=2.9, glass=True, h=2.35)
    for x in (19.0, 27.6): B.put(Window(1.6, 2.1, Fixed(2, 2), frame=.05, depth=.12, mat="aluminium", use="lobby"), 29.9 - x, g + 1.0)
    c = np.linspace(-1, 1, 13); rows = [np.c_[AX + c * 2.65, np.full(13, y), z + h * (1 - c ** 2)] for y, z, h in ((21.9, 2.38, .16), (22.85, 2.50, .42))]; b.grid(np.stack(rows[::-1], 1), "concrete_white", lod=MID); b.grid(np.stack([r_ - [0, 0, .16] for r_ in rows], 1), "concrete_white", lod=MID); f = rows[1]; b.grid(np.stack([f - [0, 0, .16], f], 1)[::-1], "concrete_white")
    for s_ in (-1, 1): b.box(AX + s_ * 2.62 - .14, AX + s_ * 2.62 + .14, 22.2, 23.9, g - .5, g + 1.0, "concrete_white", skip="FD", collide=True); b.pipe([(AX + s_ * 2.45, 22.7, g), (AX + s_ * 2.45, 22.7, 2.45)], .07, "concrete_white", n=(10, 6, 0))
    b.box(17.6, 29.9, 22.2, 24.2, g - .5, g, "step_concrete", skip="FD", collide=True)
    b.note("Bowden Hall, rear addition: outline, roof heights, stair tower and curved canopy are measured (lidar 2018, aerials 2024); no photograph of its walls was found, so windows, doors and wall materials are guesses.")


def build():
    b = Building("bowden", "Bowden Hall", osm=["way/41380318"], origin=(61.20, 15.36), angle=-144.1, floors=(-1.4, 2.35, 6.35))
    w = main_block(b); entrance(b, w); roof(b, w); areaway(b); north_end(b, w); rear(b, w); return b


if __name__ == "__main__": build().save(check="--check" in sys.argv)
