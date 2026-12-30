"""Henry L. Bowden Hall (Ivey & Crook 1951, built as the History Building) on the Quad. Emory no. 1560, OSM way/41380318.

Frame: x runs to the right (south-west) along the Quad front, y into the building (south-east), z = world height. Roof from the 2018 lidar; Quad front, north-east end and the
old rear wall from photographs of the 1950s, the 1980s, 2006 and 2015 solved together (poses/bowden*.json): 1 to 5 cm. The rear addition: lidar only, see the notes."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, ".."), HERE]
import numpy as np
import shapely.prepared
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from kit import *
from kit.mesh import ALL, earcut2, mat_id
from kit.openings import _inset
from kit.walls import Facade
from quad_carlos_hall import face, glaze, lip, panes_of

WHITE = 196
EB = "bronze_brown"                                                                              # boards and blocks under the eaves: dark brown on both colour photographs
MS, WH, GR, PK, ST, CU, PW, PC, BZ = "marble_slab", "marble_block", "marble_grey", "marble_peach", "stucco_ivory", "spandrel_mint", "paint_white", "paint_ivory", "bronze_dark"
PE, RS, CL, PR, CA, CD = PK, "limestone_buff", "marble_cloud", "marble_pale_rose", "copper_aged", "copper_dark"            # salmon stones, paler ones, grey clouded ones; corner slabs; old copper, the same painted brown
X0, X1, Y0, Y1, AX, MY = -.15, 45.97, -.25, 15.05, 22.92, 7.37              # wall faces, axis of the entrance, middle of the narrow ends
EAVE, OV, SOF = 10.20, 1.14, 10.14                                          # covering at the eave line, overhang, underside of the eaves
SIDE = [3.66 + 2.77 * k for k in range(7)]; BAYS = sorted([AX - s for s in SIDE] + [AX + s for s in SIDE]); ENDS = [MY + 2.71 * k for k in range(-2, 3)]
RI, RO, SPR, DEEP = 1.93, 2.38, 6.62, .52                                   # entrance arch: inner and outer radius, springing line, depth of the recess
TT = 205                                                                    # shade of the tiles: weathered salmon in the photographs of 2024 and 2025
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
    def _paint_fill(self, p, l, y): a = np.radians(np.linspace(0, 180, 7)); p.pane(np.c_[np.cos(a) * 1.75, np.full(7, .12) + np.sin(a) * 1.72], y, self.glass, lod=(l,))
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
WW, WL = Window(1.20, 2.255, Sash(3, 2, 2), lod2=False, extra=bed, **kw), Window(1.20, 2.255, Louver(.095, PC), lod2=False, extra=bed, **kw)
WT = Window(1.18, 1.75, Sash(3, 2, 2), frame=.055, depth=.25, reveal=WH, mat=PW, surround=(P.architrave(.24, .06), WH, "all"), use="stair")


class Ashlar(Facade):
    """Coursed ashlar laid stone by stone near the camera (stones); the wall itself is only the joints there, from 60 m on a pattern of small stones."""
    def _mat_at(self, z, l): m, t = super()._mat_at(z, l); return ("marble_broken", t) if m == MS and l else (m, t)


def stones(f, z0=2.07, z1=9.395):
    """All stones of a wall in courses. Sizes, shares and tones from fl_53233250399 (courses .20 to .34 m, stones .45 to 1.05 m long, a fifth of them salmon, a quarter grey); which stone lies where is invented."""
    rng = np.random.default_rng(f.i * 7 + int(f.L * 10)); cut = unary_union([Polygon(o["op"].outline(0) + [o["u"], o["v"]]).buffer(.031, join_style=2) for o in f.ops] or [Polygon()]); z = z0; near = shapely.prepared.prep(cut)
    kinds = ((.13, PE, (0, 40)), (.21, RS, (130, 250)), (.33, GR, (110, 230)), (.42, CL, (130, 240)), (.445, CL, (10, 70)), (.90, WH, (110, 228)), (1.01, "marble_white", (170, 245)))
    with f.on() as p:
        while z < z1 - .05:
            h = float(rng.choice([.20, .23, .26, .29, .33])); h = z1 - z if z1 - z - h < .16 else h; x = -float(rng.uniform(0, .6)); last = None
            while x < f.L:
                w = float(rng.uniform(.45, 1.05)); w = f.L - x if f.L - x - w < .2 else w; r = rng.random(); mat, t = next((m, t) for k, m, t in kinds if r < k)
                if mat == last and mat != WH: mat, t = WH, (96, 214)
                last = mat; a, c = max(x, 0), min(x + w, f.L); x += w; g = box(a + (.003 if a > 0 else 0), z + .003, c - (.003 if c < f.L else 0), z + h - .003); g = g.difference(cut) if near.intersects(g) else g
                W, H = (1.75, .9733) if mat == CL else (1.6, 40.0) if mat in (PE,) else (9.0, 9.0); u0 = W * rng.integers(0, 20) + .03 + rng.random() * max(0, min(W, 1.75) - .06 - (c - a)); v0 = H * rng.integers(0, 12) + .02 + rng.random() * max(0, min(H, 9) - .04 - h); tint = int(rng.uniform(*t)); flip = rng.random(2) < .5
                for s in getattr(g, "geoms", [g]):
                    if s.geom_type != "Polygon" or s.area < .004: continue
                    q = [np.array(orient(s).exterior.coords)[:-1]] + [np.array(e.coords)[:-1] for e in s.interiors]; V = np.vstack(q); T = V - [a, z]; T = np.where(flip, [c - a, h] - T, T) + [u0, v0]
                    p.emit(np.c_[V[:, 0], np.full(len(V), -.004), V[:, 1]], earcut2(q), np.broadcast_to([0, -1.0, 0], (len(V), 3)), T, mat, tint=tint, lod=FINE, uv_done=True)
            z += h


def joints(f, a, zs):
    """Fine dark joints between the big corner slabs."""
    with f.on() as p: [p.quad((a + .01, -.0035, z), (a + 1.24, -.0035, z), (a + 1.24, -.0035, z + .007), (a + .01, -.0035, z + .007), "sign_dark", lod=FINE) for z in zs]


def main_block(b):
    w = b.walls([(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)], z1=SOF, mat=MS, name="main", tint=80); F, E, R, N = w; w.zone(-9, 1.72, ST); w.zone(1.72, 2.06, WH); w.zone(9.40, 11, PK, 14)
    u, r = (lambda x: x - X0), (lambda x: X1 - x)
    for x in BAYS: F.put(W2, u(x), 7.20); F.put(W1, u(x), 3.19); F.put(WL if abs(x - AX + SIDE[0]) < .1 else WW, u(x), -.54); F.put(Panel(1.525, .229, GR, 0, lod2=False), u(x), 5.89)
    for k, y in enumerate(ENDS):
        for f, q in ((E, y - Y0), (N, Y1 - y)): f.put(W2, q, 7.20); f.put(W1, q, 3.19); (f.put(W0, q, -.54) if f is E or k != 3 else None); f.put(Panel(1.525, .229, GR, 0, lod2=False), q, 5.89)
    for x in (2.15, 5.18, 2 * AX - 2.15, 2 * AX - 5.18): R.put(W2, r(x), 7.20); R.put(W1, r(x), 3.19); R.put(W0, r(x), -.54); R.put(Panel(1.525, .229, GR, 0, lod2=False), r(x), 5.89)
    # corner slabs, plinth, belt and fillet
    for f, a, wr in ((F, 0, (1.25, 0)), (F, F.L - 1.25, (0, 1.25)), (R, 0, (1.25, 0)), (R, R.L - 1.25, (0, 1.25))): q = f.pier(a, a + 1.25, 2.17, 9.41, .045, wrap=wr, mat=PR, tint=215); joints(q.front_side, 0, (4.71, 6.25, 7.82))
    with F.on(F.L - 1.285) as p: p.pipe([(0, -.03, 9.40), (0, -.03, 3.30), (0, -.095, 3.22), (0, -.095, 2.90), (0, -.03, 2.82), (0, -.03, 2.17)], .021, CD, n=(6, 4, 0), caps=False, lod=MID); [p.box(-.04, .04, -.058, 0, h, h + .025, CD, skip="B", lod=FINE) for h in (8.6, 6.9, 5.2, 3.6)]
    arch = (F, u(AX) - RO, u(AX) + RO); stairs = [(R, r(x) - .84, r(x) + .84) for x in (8.97, 2 * AX - 8.97)]
    w.band(1.715, PLINTH, WH, gaps=[arch]); w.band(2.925, BELT, PK, gaps=[arch] + stairs, tint=0); w.band(9.40, P.band(.03, .085), PK, lod=FINE, tint=6)
    b.note("Bowden Hall, south-west end: its windows repeat the north-east end; a photograph of the 1950s shows the same rows there.")
    return w


def walkable(*walls):
    """Shallow recesses are left out in the far stage, but people walk into this one: the collision mesh gets its holes."""
    for f in walls:
        def surface(l, only=None, soft=False, f=f, cut=f.surface):
            keep = [(o, o.pop("blind")) for o in f.ops if "blind" in o] if only is not None else []
            q = list(cut(l, only, soft)); [o.__setitem__("blind", v) for o, v in keep]; return q
        f.surface = surface


def entrance(b, w):
    """Arch, lunette, marble doorway with its pediment, deep porch and the door of 2015."""
    F = w.front; k = F.recess(Void(2 * RI, SPR + RI + 1.2, shape="round", depth=DEEP, reveal=WH, surround=(ARCH, WH), segs=(36, 14, 6)), AX - X0, -1.2, mat=WH); m = k.L / 2; yb = Y0 + DEEP; k.put(Lunette(use="hall"), m, 6.40)
    h = 3.36; v = k.recess(Void(1.98, h + .5, depth=1.02, reveal=PK), m, FLOOR - .5, mat=PK); q = v.recess(Void(1.69, h - .02 + .5, depth=.05, reveal=PK), v.L / 2, FLOOR - .5, mat=PC); c = q.L / 2
    walkable(F, k, v, q)
    with F.on(AX - X0) as p: p.keystone(.30, .37, SPR + RI + .03, 9.40, .115, .135, WH, kind="plain")
    with k.on(m) as q0, q0.at(tint=0) as p:
        p.sweep([(-RI, 0), (RI, 0)], LEDGE, PK, z=6.10, lod=MID, tint=0); p.sweep([(-1.32, 0), (1.32, 0)], P.band(.035, .47), PK, z=3.92, lod=MID, tint=0)                          # ledge under the lunette, frieze over the door
        with p.at(0, -.004, 4.385) as g: g.pediment(2.66, .63, PK, profile=CORN, tympanum=PK)
        p.surround([(.99, FLOOR), (.99, FLOOR + h), (-.99, FLOOR + h), (-.99, FLOOR)], Profile(.325, 0).to(.325, .062).to(.285, .070).to(.270, .055).to(.09, .045).to(.075, .030).to(0, .030).to(0, -.012), PK)
        for s in (-1, 1): p.box(min(s * .985, s * 1.335), max(s * .985, s * 1.335), -.085, .0, FLOOR - .1, 1.15, PK, skip="BD", lod=MID)
    # porch wall: black glass with the name, one door leaf, a narrow side light
    q.put(Window(1.60, .97, Fixed(1, 1, .012), frame=.03, depth=.03, mat=PC, glass="granite_black", use="lobby"), c, FLOOR + 2.345)
    q.put(Door(1.22, 2.17, leaves=1, leaf=Leaf("gg", (.60,), stile=.145, kick=.20, handle="pull", hand="right", plate=False), mat=PC, frame=.04, depth=.03, use="lobby", mark=False), c - .205, FLOOR)
    q.put(Window(.36, 2.13, Fixed(1, [.40], .025, muntin=.17), frame=.03, depth=.03, mat=PC, use="lobby"), c + .625, FLOOR + .03)
    with q.on(c) as p: p.mark("door", 0, 0, FLOOR, w=1.79, button=True, reader=False, glass=True, h=2.17)                 # leaf and side light fill one doorway: the main entrance
    with q.on(c) as p: p.letters("HENRY L. BOWDEN", .125, "cloth_gold", z=FLOOR + 2.95, y=.02, width=1.32); p.letters("HALL", .125, "cloth_gold", z=FLOOR + 2.72, y=.02)
    with v.on(v.L / 2 + .915, 1.32) as p: p.push_button()
    # floor of the porch, reddish step, concrete walk that joins the two paths before the door
    g = lambda x, y: float(b.ground(x, y)); yd = yb + 1.02; K = dict(tint=90); SR = "cast_stone_rose"; b.box(AX - 2.2, AX + 2.2, Y0 - 1.03, Y0 - .10, -.2, FLOOR, SR, skip="BD", **K); b.box(AX - RI, AX + RI, Y0 - .10, yb, .0, FLOOR, SR, skip="BDLRF", **K); b.box(AX - .99, AX + .99, yb, yd + .1, .0, FLOOR, SR, skip="BDLRF", **K)
    X, Y = np.linspace(20.62, 25.22, 9), np.array([-3.35, -2.85, -2.35, -1.85, -1.22, -.80, -.26]); H = np.array([[max(max(g(x + d, y + e) for d in (-.3, 0, .3) for e in (-.2, 0, .2)) + .010, .15) for y in Y] for x in X]); H[:, 1:] = np.maximum.accumulate(H, 1)[:, 1:]; H = np.minimum(H, FLOOR - .035); G = np.dstack([*np.meshgrid(X, Y, indexing="ij"), H]); b.grid(G, "walk_concrete", G[:, :, :2], lod=FINE); b.grid(G[::4, ::3], "walk_concrete", G[::4, ::3, :2], lod=(1,))
    for e in (np.c_[np.full(7, X[-1]), Y, H[-1]], np.c_[np.full(7, X[0]), Y, H[0]][::-1], np.c_[X, np.full(9, Y[0]), H[:, 0]]): b.grid(np.stack([e - [0, 0, .4], e], 1), "walk_concrete", lod=FINE)
    i = np.arange(63).reshape(9, 7); b.collide(G.reshape(-1, 3), np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)]))
    b.collide_quad((AX - 2.2, Y0 - 1.35, FLOOR - .06), (AX + 2.2, Y0 - 1.35, FLOOR - .06), (AX + 2.2, Y0 - 1.0, FLOOR), (AX - 2.2, Y0 - 1.0, FLOOR)); b.collide_quad((AX - 2.2, Y0 - 1.0, FLOOR), (AX + 2.2, Y0 - 1.0, FLOOR), (AX + 2.2, yd + .1, FLOOR), (AX - 2.2, yd + .1, FLOOR))
    for a, y0, y1 in ((RI, Y0, yb), (.99, yb, yd)):
        for s in (-1, 1): e = [(AX + s * a, y0, 0), (AX + s * a, y1, 0), (AX + s * a, y1, 4), (AX + s * a, y0, 4)]; b.collide_quad(*(e if s < 0 else e[::-1]))


def afar(F):
    """The entrance from more than 200 m: a white arch, the rose doorway on it."""
    with F.on(AX - X0) as p:
        t = np.radians(np.linspace(0, 180, 7)); p.poly([(-RO, -.10, FLOOR), (RO, -.10, FLOOR)] + [(np.cos(a) * RO, -.10, SPR + np.sin(a) * RO) for a in t], WH, lod=FAR)
        p.poly([(-1.3, -.12, FLOOR), (1.3, -.12, FLOOR), (1.3, -.12, 4.3), (1.5, -.12, 4.4), (0, -.12, 5.35), (-1.5, -.12, 4.4), (-1.3, -.12, 4.3)], PK, tint=20, lod=FAR); p.quad((-.8, -.19, FLOOR), (.8, -.19, FLOOR), (.8, -.19, FLOOR + 3.3), (-.8, -.19, FLOOR + 3.3), "granite_black", lod=FAR)
        for x in (-16.27, 16.27): p.quad((x - .07, -.20, FLOOR), (x + .07, -.20, FLOOR), (x + .07, -.20, 9.9), (x - .07, -.20, 9.9), CA, lod=FAR)


def roof(b, w):
    top = offset_ring([(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)], OV - .44); z = EAVE + .27; r = b.roof(walls=w, overhang=OV, z=EAVE, stages=[stage(run=.44, rise=.27)], holes=[top], tint=TT, caps=False)
    with b.at(tint=84): r.eaves(w, drop=EAVE - SOF, slope=False, mat=EB, fascia=Profile(-.05, -.22).to(-.004, -.22).to(-.004, -.055).to(-.05, -.055), fascia_mat=BZ)
    P_ = [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]; b.poly([(x, y, SOF) for x, y in top[::-1]], EB, tint=84, holes=[[(x, y, SOF) for x, y in P_]])          # the boards from there to the wall (eaves() closes only what lies under the outer strip)
    b.sweep(offset_ring([(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)], OV), Profile(-.05, -.30).to(.028, -.30).to(.028, -.225).to(-.004, -.205), CU, z=EAVE + .19, closed=True, lod=MID)      # the light line right under the tiles (Emory_Quad.jpg)
    main = b.roof(offset_ring(top, -.20), z=10.24, pitch=22.5, tiles=False, tint=TT, name="main slope")
    for e, q, rot, d in r.along(w, .6925, ends=.2):                                                                              # flat wooden blocks under the eaves, four to a bay
        with b.at(q[0], q[1], SOF, rot=rot) as p: p.box(-.145, .145, .30, OV, -.07, 0, EB, skip="TB", tint=120, lod=FINE)
    # copper board above the lowest strip of tiles, the gutter behind it, a horn on every corner
    b.sweep(top, Profile(0, -.08).to(0, .16).by(.022, .012).by(0, .025).to(-.045, .197).to(-.045, -.24), CU, z=z, closed=True, lod=MID); b.sweep(top, Profile(-.045, -.24).to(-.26, -.24), CU, z=z, closed=True, lod=MID, min_out=(0, 0, 0)); b.sweep(top, Profile(0, -.04).to(0, .197).to(-.30, -.03), CU, z=z, closed=True, lod=FAR, min_out=(0, 0, 0), tol=(0, 0, .01))   # two pieces: in one the kit takes the outside for the inside
    horn = [(-.02, -.05), (-.02, .18), (.0, .30), (.06, .365), (.14, .37), (.24, .32), (.31, .22), (.345, .08), (.35, -.05)]
    for (x, y), rot in zip(top, (-45, 45, 135, -135)):
        with b.at(x, y, z + .17, rot=rot) as p: p.slab(horn[::-1], -.085, .085, CA, lod=MID)
    for x in (7.42, 38.18):
        with b.at(x, 7.34, 13.60) as p: p.revolve(Profile(.13, 0).to(.15, .10).to(.12, .22).to(.06, .29).to(0, .31), "roof_tile", n=(10, 6, 0), tint=TT - 20, lod=MID)
    b.pipe([(36.3, 6.0, 12.9), (36.3, 6.0, 13.55)], .05, "paint_black", lod=MID)
    # downpipes: green copper, the lowest two metres painted brown; round the belt and out over the plinth
    def pipe(f, u, shift=0.0):
        g = float(b.ground(*f.point(u, .3))); S = Profile(-.045, -.07).to(.045, -.07).to(.045, .07).to(-.045, .07).to(-.045, -.07); K = dict(up=(1, 0, 0), lod=MID, caps=False, tol=(0, 0, 0), min_out=(0, 0, 9), path_tol=(0, .2, 0))
        with f.on(u) as p:
            p.sweep([(0, -.62, SOF), (0, -.62, 10.02), (0, -.10, 9.62), (0, -.10, 3.36), (0, -.17, 3.26), (0, -.17, 2.88), (0, -.10, 2.78), (0, -.10, 2.40), (0, -.19, 2.24), (0, -.19, 2.02)], S, CA, **K)
            p.sweep([(0, -.19, 2.02), (0, -.19, g + .14), (0, -.32, g + .03)], S, CD, **K)
            p.box(-.11, .11, -.19, 0, 9.06, 9.30, CA, skip="B", lod=MID)
            for h, y in ((6.85, -.155), (4.80, -.155), (2.60, -.155), (1.2, -.245)): p.box(-.095, .095, y, 0, h - .02, h + .02, CA if h > 2 else CD, skip="B", lod=FINE)
    for x in (AX - 16.27, AX + 16.27): pipe(w.front, x - X0); pipe(w.back, X1 - x)
    return r


def areaway(b):
    """Grating over the areaway on both sides of the entrance and the black pipe railing along it."""
    g = lambda x, y: float(b.ground(x, y)); y1 = Y0 - .03
    for a, c in ((2.55, 19.55), (25.42, 45.1)):
        b.quad((a, -1.95, WELL), (c, -1.95, WELL), (c, y1, WELL), (a, y1, WELL), "louver"); n = int((c - a) / .15)
        for x in np.linspace(a, c, n + 1): b.box(x - .008, x + .008, -1.95, y1, WELL, WELL + .014, BZ, skip="BDF", lod=FINE)
        for y in (-1.35, -.75): b.box(a, c, y - .008, y + .008, WELL, WELL + .012, BZ, skip="BD", lod=FINE)
        b.box(a - .15, c + .15, -2.17, -1.95, -1.8, WELL + .02, "step_concrete", skip="D", lod=MID)
        for x in (a, c): b.box(x - .15, x, -1.95, y1, -1.8, WELL + .02, "step_concrete", skip="DB", lod=MID) if x == a else b.box(x, x + .15, -1.95, y1, -1.8, WELL + .02, "step_concrete", skip="DB", lod=MID)
    # The ground dips toward the sills of the basement windows below the grating: beside the entrance the bed lies at its real height (lidar), and at both ends a steep apron under the soil closes the edge.
    X, Y = np.array([19.68, 20.15, 20.66]), np.array([-2.25, -1.85, -1.3, -.7, y1 + .02]); Z = np.array([.20, .235, .262, .27, .272]); G = np.dstack([*np.meshgrid(X, Y, indexing="ij"), np.broadcast_to(Z, (3, 5))]); b.grid(G, "mulch_pine", G[:, :, :2], lod=MID); b.collide_quad(*[tuple(G[i]) for i in ((0, 0), (2, 0), (2, 4), (0, 4))])
    for x, o in ((2.40, -1), (45.25, 1)): b.quad(*[(x + o * e, y, z) for y, e, z in ((-2.17, .3, -.4), (-2.17, 0, .19), (y1, 0, .15), (y1, .3, -.4))][::-o], "mulch_pine", lod=MID)
    for s in (-1, 1):
        X = [AX + s * v for v in (2.53, 23.0)]; path = [(X[0], Y0), (X[0], -2.07), (X[1], -2.07), (X[1], Y0)]
        for z in (.95, .47):
            b.pipe([(*p, z) for p in path], .022, "paint_black", n=(7, 3, 0))
            for x in X: b.pipe([(x, Y0, z), (x, Y0 - .03, z)], .05, "paint_black", n=(9, 0, 0), lod=FINE)
        for x in X[0] + s * np.arange(10) * 2.2745: b.pipe([(x, -2.07, WELL - .3), (x, -2.07, .95)], .022, "paint_black", n=(7, 3, 0), caps=False)
        for p, q in zip(path, path[1:]): b.collide_quad((*p, -.2), (*q, -.2), (*q, .95), (*p, .95)); b.collide_quad((*q, -.2), (*p, -.2), (*p, .95), (*q, .95))
    b.foot_ok(4, "the basement windows stand in an areaway under a steel grating (history1, history2, Emory_Quad.jpg, fl_53233250399; lidar 2018)", x=AX, y=Y0, r=26)
    b.note("Bowden Hall: the areaway along the Quad front is 1.6 m deep under its grating; only the grating is modelled, the pit is not there.")


def walk(b, path, width, least=None):
    """A strip of concrete that lies on the drawn ground, from a door to the next path. least: measured height at a point, which it never goes below."""
    P_ = np.asarray(path, float); d = np.diff(P_, axis=0); L = np.r_[0, np.cumsum(np.hypot(*d.T))]; s = np.unique(np.r_[np.arange(0, L[-1], .6), L]); c = np.c_[np.interp(s, L, P_[:, 0]), np.interp(s, L, P_[:, 1])]; t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.c_[t[:, 1], -t[:, 0]]
    E = [c + n * width * k for k in (-.5, 0, .5)]; Z = np.array([[max(float(b.ground(*q)), -99 if least is None else least(*q)) for q in e] for e in E]).max(0) + .022; b.grid(np.stack([np.c_[e, Z] for e in E], 0), "walk_concrete", np.stack([np.c_[np.full(len(s), 7 + k * width), s] for k in (-.5, 0, .5)], 0), lod=MID); [b.grid(np.stack([np.c_[e, Z - .3], np.c_[e, Z]], 1)[::o], "walk_concrete", lod=FINE) for e, o in ((E[0], -1), (E[2], 1))]
    b.quad((*E[0][-1], Z[-1] - .3), (*E[0][-1], Z[-1]), (*E[2][-1], Z[-1]), (*E[2][-1], Z[-1] - .3), "walk_concrete", lod=FINE)                                    # the end away from the house


def north_end(b, w):
    """Step-free entrance on the north-east end, where the path of the map arrives."""
    N = w.left; y = ENDS[3]; g = max(float(b.ground(-.9, y + d)) for d in (-.8, 0, .8)) + .02
    N.put(Door(1.20, 1.715 - g, leaves=1, leaf=Leaf("g", (), stile=.10, handle="pull"), transom=.50, mat=PW, frame=.055, depth=.27, reveal=WH, surround=(P.flat(.03, .005), PK), button=True, use="lobby"), Y1 - y, g)
    b.box(-2.1, X0 + .02, y - 1.1, y + 1.1, g - .4, g, "walk_concrete", skip="D", collide=True)
    with N.on(Y1 - y - .95, 1.05) as p: p.wall_light("sconce")
    b.note("Bowden Hall, north-east end: the door in the fourth bay is a guess; the map has an entrance and a path there, older photographs show a window.")


def rear(b, w):
    """The two stair bays of 1951 and the addition in the middle."""
    R = w.back; r = lambda x: X1 - x
    # Lawn before the two doors as the lidar gives it. The drawn ground gives way to slabs that lie on it, so slabs that ask it for their height would sink with every new ground.
    lawn = lambda x, y: float(np.interp(y, (14.9, 15.8, 16.7, 17.6, 18.5, 19.4, 20.3, 23, 26.6), (-2.53, -2.71, -2.805, -2.855, -2.905, -2.945, -2.985, -3.085, -3.155))) - .015 * (x - 36.9)
    X = np.linspace(34.36, 40.4, 11); Y = np.array([Y1 - .02, 15.4, 15.9, 16.4, 16.9, 17.4, 17.9, 18.4, 18.9, 19.3]); G = np.array([[(x, y, lawn(x, y) - .012 - .05 * (x > 40 or y > 19)) for y in Y] for x in X]); b.grid(G, "mulch_pine", G[:, :, :2], lod=MID)
    i = np.arange(len(X) * len(Y)).reshape(len(X), len(Y)); b.collide(G.reshape(-1, 3), np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)]))
    for x in (8.97, 2 * AX - 8.97):
        g = -2.62 if x < AX else -2.61; R.put(WT, r(x), 2.32); R.put(Window(1.18, 2.12, Sash(3, 2, 2), **{**kw, "extra": sill, "use": "stair"}), r(x), 5.80)
        R.put(Door(1.96, .73 - g, leaves=2, leaf=Leaf("gp", (.55,)), transom=.72, transom_cols=4, mat=PW, depth=.38, reveal=WH, surround=(Profile(.31, 0).to(.31, .05).to(.27, .06).to(.10, .045).to(.085, .03).to(0, .03).to(0, -.01), WH), use="stair"), r(x), g)
        with R.on(r(x)) as p: p.box(-1.31, 1.31, -.055, 0, 1.05, 1.54, WH, skip="B", lod=MID); p.sweep([(-1.46, 0), (-1.46, -.02), (1.46, -.02), (1.46, 0)], Profile().by(.03).by(0, .02).by(.16).by(0, .075).cyma(.03, .06, n=3).by(0, .02).to(0, .18), WH, z=1.54, lod=MID)
        with R.on(r(x) - 1.93, -.15) as p: p.wall_lantern(w=.16, h=.60, out=.32)
        b.box(x - 1.5, x + 1.5, Y1 - .02, Y1 + 1.7, g - .5, g, "walk_concrete", skip="FD", collide=True); walk(b, [(x, Y1 + 1.6), (x, Y1 + (9.6 if x < AX else 11.2))], 1.4, None if x < AX else lawn)
    b.note("Bowden Hall, rear: the stair doors stand on the ground as before the ramp of the 1970s, which the lidar of 2018 no longer shows; their leaves are guesses.")
    # the addition: walls 1.1 m inside the rim measured by the lidar
    x0, x1, y1, rim = 11.5, 34.35, 19.5, 11.5; a = b.walls([(x1, Y1 - .3), (x1, y1), (x0, y1), (x0, Y1 - .3)], z1=10.45, mat=MS, closed=False, name="addition", tint=80); A = a[1]; a.zone(-9, 1.72, ST); a.zone(1.72, 2.06, WH); a.zone(9.40, 11, WH)
    a.band(1.715, PLINTH, WH); a.band(2.925, BELT, PK)
    for x in [AX + s * q for s in (-1, 1) for q in SIDE[1:3]]: A.put(W2, x1 - x, 7.20); A.put(W1, x1 - x, 3.19); (A.put(W0, x1 - x, -.54) if abs(x - AX) > 7.6 else None)
    for f in (a[0], a[2]): f.put(W2, 2.7, 7.20); f.put(W1, 2.7, 3.19); f.put(W0, 2.7, -.54)
    ye = 14.98; ring = [(x0, ye), (x1, ye), (x1, y1), (x0, y1)]; b.sweep([(x1, ye), (x1, y1), (x0, y1), (x0, ye)], Profile(-.05, 0).to(.06, 0).to(.06, .10).cavetto(.32, .30, 4).to(1.02, .42).to(1.02, .56).to(1.08, .60).to(1.08, 1.17).to(-.30, 1.17).to(-.30, .0), "stucco_white", z=rim - 1.17, tol=(0, .02, .2))
    b.flat_roof(ring, 10.32, "roof_membrane", tint=25)
    # stair tower and the low neck that joins it to the ridge (lidar: rim 13.82 on three sides with a slanting inner face, floor 13.42, no rim toward the ridge; neck 12.62, its edges .25 higher)
    t = [(20.05, 14.3), (25.85, 14.3), (25.85, 20.5), (20.05, 20.5)]; s = b.walls(t, z1=13.42, z0=1.9, mat="stucco_white", name="tower"); RM, RW = "roof_membrane", "stucco_white"; tx, ty = (20.05, 21.2, 21.8, 24.1, 24.7, 25.85), (14.3, 15.0, 18.7, 19.2, 20.5)
    b.poly([(tx[2], ty[0], 13.42), (tx[3], ty[0], 13.42), (tx[3], ty[2], 13.42), (tx[2], ty[2], 13.42)], RM, tint=25)
    for (xa, ya), (xb, yb) in (((tx[0], ty[0]), (tx[1], ty[0])), ((tx[4], ty[0]), (tx[5], ty[0])), ((tx[5], ty[0]), (tx[5], ty[4])), ((tx[5], ty[4]), (tx[0], ty[4])), ((tx[0], ty[4]), (tx[0], ty[0]))): b.quad((xa, ya, 13.42), (xb, yb, 13.42), (xb, yb, 13.82), (xa, ya, 13.82), RW)   # the rim, open toward the ridge
    for xo, xi, k in ((tx[1], tx[2], 1), (tx[4], tx[3], -1)): v = [(xi, ty[0], 13.42), (xi, ty[2], 13.42), (xo, ty[3], 13.82), (xo, ty[0], 13.82)]; b.poly(v[::-1] if k < 0 else v, RM, tint=60); e = [(xo, ty[0], 13.42), (xi, ty[0], 13.42), (xo, ty[0], 13.82)]; b.poly(e[::-1] if k < 0 else e, RW, lod=MID)
    b.poly([(tx[3], ty[2], 13.42), (tx[4], ty[3], 13.82), (tx[1], ty[3], 13.82), (tx[2], ty[2], 13.42)], RM, tint=60)
    b.poly([(x, y, 13.82) for x, y in ((tx[0], ty[0]), (tx[1], ty[0]), (tx[1], ty[3]), (tx[4], ty[3]), (tx[4], ty[0]), (tx[5], ty[0]), (tx[5], ty[4]), (tx[0], ty[4]))], RW, tint=110)
    b.sweep([(tx[4], ty[0]), (tx[5], ty[0]), (tx[5], ty[4]), (tx[0], ty[4]), (tx[0], ty[0]), (tx[1], ty[0])], Profile(0, -.12).to(.04, -.12).to(.04, .012).to(0, .012), "aluminium", z=13.82, lod=MID)
    n = [(20.75, 9.3), (25.3, 9.3), (25.3, 14.98), (20.75, 14.98)]; b.walls(n, z1=12.86, z0=11.5, mat=RW, name="neck", shadow=False, collide=False); b.flat_roof(n, 12.62, RM, parapet=.24, thick=.55, coping=P.coping(.04, .05), wall_mat=RW, coping_mat=RW, tint=40)
    for x in (21.55, 24.3): s.back.put(Window(1.20, 5.4, Fixed(3, 8), frame=.07, depth=.2, mat=PW, use="stair"), 25.85 - x, 3.6)
    # low entrance storey with a curved canopy
    g = max(float(b.ground(x, 22.7)) for x in np.linspace(17, 30, 8)) + .03; l = [(17.6, y1), (29.9, y1), (29.9, 22.2), (17.6, 22.2)]; e = b.walls([l[1], l[2], l[3], l[0]], z1=1.92, mat=ST, closed=False, name="entrance"); b.flat_roof(l, 1.50, "roof_membrane", parapet=.42, tint=20); B = e[1]; q = 29.9 - AX
    B.put(Curtain(5.0, 1.72 - g, cols=[.2, .4, .6, .8], rows=[(2.35) / (1.72 - g)], mat="aluminium", doors={1: Leaf("g", (), stile=.09), 2: Leaf("g", (), stile=.09), 3: Leaf("g", (), stile=.09)}, use="lobby"), q, g)
    with B.on(q, g) as p: p.mark("door", 0, 0, 0, w=2.9, glass=True, h=2.35)
    for x in (19.0, 27.6): B.put(Window(1.6, 2.1, Fixed(2, 2), frame=.05, depth=.12, mat="aluminium", use="lobby"), 29.9 - x, g + 1.0)
    c = np.linspace(-1, 1, 13); rows = [np.c_[AX + c * 2.65, np.full(13, y), z + h * (1 - c ** 2)] for y, z, h in ((21.9, 2.38, .16), (22.85, 2.50, .42))]; b.grid(np.stack(rows, 1), "concrete_white", lod=MID); b.grid(np.stack([r_ - [0, 0, .16] for r_ in rows[::-1]], 1), "concrete_white", lod=MID); f = rows[1]; b.grid(np.stack([f - [0, 0, .16], f], 1)[::-1], "concrete_white")
    for i, (r0, r1) in ((0, rows), (-1, rows[::-1])): b.quad(r0[i] - [0, 0, .16], r0[i], r1[i], r1[i] - [0, 0, .16], "concrete_white", lod=MID)                       # its two ends
    for s_ in (-1, 1): b.box(AX + s_ * 2.62 - .14, AX + s_ * 2.62 + .14, 22.2, 23.9, g - .5, g + 1.0, "concrete_white", skip="FD", collide=True); b.pipe([(AX + s_ * 2.45, 22.7, g), (AX + s_ * 2.45, 22.7, 2.45)], .07, "concrete_white", n=(10, 6, 0))
    b.box(17.6, 29.9, 22.2, 24.2, g - .5, g, "walk_concrete", skip="FD", collide=True)
    b.note("Bowden Hall, rear addition: outline, roof heights, stair tower and curved canopy are measured (lidar 2018, aerials 2024); no photograph of its walls was found, so windows, doors and wall materials are guesses.")
    return a


def build():
    b = Building("bowden", "Bowden Hall", osm=["way/41380318"], origin=(61.20, 15.36), angle=-144.1, floors=(-1.4, 2.35, 6.35)); b.thrift = "far"
    put = b.emit
    def emit(P_, I, N, UV, mat, tint=None, seed=None, lod=ALL, uv_done=False):
        """Arch, portal, plinth and sills are of the whitest marble of the house (fl_53233250399), lighter than the pattern is by itself."""
        t = b._tint if tint is None else tint
        if np.ndim(t) == 0 and t in (80, 128): w = np.isin(np.asarray(mat), [WH] if np.asarray(mat).dtype.kind == "U" else [mat_id(WH)]); tint = tint if not w.any() else WHITE if w.all() else np.where(w, WHITE, t)
        put(P_, I, N, UV, mat, tint, seed, lod, uv_done)
    b.emit = emit
    w = main_block(b); entrance(b, w); afar(w[0]); roof(b, w); areaway(b); north_end(b, w); a = rear(b, w)
    for f in (*w, *a): f.__class__ = Ashlar; stones(f)
    b.entrance = (AX, Y0)
    b.note("Bowden Hall: size, share and colour of the salmon and grey stones follow the colour photograph of 2023; which stone lies where is invented."); return b


if __name__ == "__main__": build().save(check="--check" in sys.argv)
