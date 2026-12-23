"""Tarbutton Hall (Emory building 1170, OSM way/41109062): one of the stucco science blocks of 1951 behind the Quad, sister of the Anthropology Building, with a wing to the south and a small modern
block in the angle that opens to Tull Plaza.

Frame: x to the right (west-south-west) along the front on the lane, y into the building toward the plaza, z = world height.
Roofs from the 2018 lidar (3 cm), modern block from the lidar and two aerials of 2024. The front follows the small picture of Emory's map (fifteen bays 6 + 3 + 6, down pipes, two box dormers) and,
for all sizes, the measured front of the Anthropology Building (quad_anthropology.py), which was built with it. West side, south end and the plaza side are inferred, see the notes."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import *

CR, ST, WP, GT, TILE, MOD, LGT = "stucco_cream", "cast_stone_tan", "paint_white", "paint_umber", "roof_tile_red", "stucco_ivory", "paint_grey"
X0, X1, Y0, Y1 = 1.12, 45.15, 2.79, 18.60                                                # walls of the main block
W0, W1, YS = 28.95, 44.20, 39.95                                                          # walls of the wing, its south end
RING = [(.22, 1.89), (46.07, 1.89), (46.07, 19.49), (.22, 19.49)]; ZE, SOF = 2.50, 2.33      # eave of the main block, soffit
RINGW = [(28.0, 18.62), (45.15, 18.62), (45.15, 40.90), (28.0, 40.90)]; ZW, SOW = .98, .81      # eave of the wing
AX = (X0 + X1) / 2; BAYS = sorted([AX + s * (6.68 + 2.44 * k) for s in (-1, 1) for k in range(6)] + [AX - 3.09, AX, AX + 3.09])
Z2, Z1_, Z0_ = -.38, -4.17, -7.55; FL = (-8.80, -5.07, -1.15)                              # sills and floors of the main block
V2, V1, V0 = -1.84, -5.55, -9.05                                                         # sills of the wing
ENDS = (2.30, 5.46, 7.90, 10.34, 13.50)
MB = [(17.4, 21.2), (26.9, 21.2), (26.9, 27.75), (17.3, 26.65)]                            # modern block


class Old(Window):
    """White wooden sash window; the lower sash stands on the sill."""
    foot = False
    def _cells(self): xs, zs = super()._cells(); zs[0] = (0.0, zs[0][1]); return xs, zs
    def fill(self, p, mat): super().fill(p, mat); a, d = self.w / 2, self.depth; p.quad((-a, d - .01, 0), (a, d - .01, 0), (a, d + .10, 0), (-a, d + .10, 0), WP, lod=FINE)      # board under the lower sash


kw = dict(stile=.065, rail=.05, foot=.08); UPS, LOS = Sash(4, 3, 2, split=.586, **kw), Sash(4, 3, 3, split=.491, **kw); wood = dict(h=.08, out=.039, ext=0, mat=WP); slab_ = dict(h=.12, out=.039, ext=.08, mat=ST)
UP, LO = Old(1.21, 1.99, UPS, depth=.02, frame=.07, sill=wood, use="office"), Old(1.21, 2.37, LOS, depth=.02, frame=.07, sill=wood, use="office")
UR, LR = Old(1.21, 1.99, UPS, depth=.15, frame=.07, sill=slab_, use="lab"), Old(1.21, 2.37, LOS, depth=.15, frame=.07, sill=slab_, use="office")
BF = Old(1.215, 1.72, Sash(4, 2, 2, **kw), depth=.15, frame=.07, sill=slab_, use="lab", lod2=False); HALF = Window(1.21, .95, Fixed(4, 2), depth=.15, frame=.07, sill=slab_, use="lab", lod2=False)
SQ = Window(1.55, 1.55, Fixed(3, 3), depth=.12, frame=.06, mat="aluminium", use="office", sill=dict(h=.08, out=.03, ext=.05, mat=MOD))
VENT = Window(1.0, .45, Louver(pitch=.09), depth=.06, frame=.04, mat=LGT, lod2=False)
NORTH = Door(1.30, 2.45, leaves=1, leaf=Leaf("gp", (.55,), stile=.13, kick=.25), transom=.35, mat=WP, frame=.09, depth=.12, use="stair", kind="exit", lod2=False)
YARD = Door(1.9, 2.25, leaves=2, leaf=Leaf("p", ()), mat="paint_charcoal", frame=.07, depth=.12, use="stair", kind="service", lod2=False)
MAIN = Curtain(3.6, 2.75, cols=[.24, .5, .76], rows=[.78], cap=(.06, .05), mat="bronze_dark", doors={1: Leaf("g", (), stile=.09, handle="long"), 2: Leaf("g", (), stile=.09, handle="long", hand="left")}, use="lobby")
GUT = P.gutter(h=.15, out=.13)


def closed_eave(b, I, O, zw, zlo, ze):
    """White boards under the eaves, in pieces so that light and shade stay where they belong, and the board behind the gutter. I, O: wall and eave corners along the path."""
    for i in range(len(I) - 1):
        a0, a1, c0, c1 = (np.array(v, float) for v in (I[i], I[i + 1], O[i], O[i + 1])); L = float(np.hypot(*(a1 - a0)))
        for l, n in ((0, max(1, int(round(L / 4)))), (1, 1), (2, 1)):
            q = np.linspace(0, 1, n + 1)
            for s, t in zip(q, q[1:]): A, B, C, D = (a0 + (a1 - a0) * s, a0 + (a1 - a0) * t, c0 + (c1 - c0) * t, c0 + (c1 - c0) * s); b.quad((*A, zlo), (*B, zlo), (*C, zlo), (*D, zlo), WP, lod=(l,), tint=150)
    b.sweep(O, Profile(-.02, zlo - ze).to(0, zlo - ze).to(0, -.045).to(-.02, -.045), WP, z=ze, lod=MID, min_out=(0, 0, 0)); b.sweep(O, Profile(-.02, zlo - ze).to(0, zlo - ze).to(0, -.045).to(-.02, -.045), GT, z=ze, lod=FAR, min_out=(0, 0, 0))


def pipe(b, x, y, d, foot, zs, r=.0425):
    """Down pipe with a swan neck: (x, y) at the wall, d = direction away from it."""
    at = lambda o, z: (x + d[0] * o, y + d[1] * o, z); b.pipe([at(.80, zs + .22), at(.80, zs + .08), at(.62, zs - .06), at(.24, zs - .20), at(.10, zs - .32), at(.10, foot)], r, GT, n=(8, 3, 0), caps=False)


def strip(b, x, y, d0, d1, z0, z1, w=.76, o=.045):
    """Raised strip round a corner with short level grooves, as on the Anthropology Building; (x, y): the corner, d0 and d1: directions away from it."""
    q, d0, d1 = np.array([x, y], float), np.array(d0, float), np.array(d1, float); out = -(d0 + d1); C = q + out * o; g = [z1 - .4157 * k for k in range(1, int((z1 - z0) / .4157))]
    for A, B, n in ((q + d0 * w - d1 * o, C, -d1), (C, q + d1 * w - d0 * o, -d0)):
        b.quad((*A, z0), (*B, z0), (*B, z1), (*A, z1), ST, tint=140); t = (B - A) / np.hypot(*(B - A)); a, c = A + t * .055 + n * .008, B - t * .055 + n * .008; a1, c1 = a + n * .015, c + n * .015
        for z in g: b.quad((*a, z), (*c, z), (*c, z + .035), (*a, z + .035), "stucco_taupe", tint=50, lod=FINE); b.quad((*a1, z), (*c1, z), (*c1, z + .035), (*a1, z + .035), "stucco_taupe", tint=90, lod=(1,))
    for a, n in ((q + d0 * w, d1), (q + d1 * w, d0)): e = a - n * o; b.quad((*a, z0), (*e, z0), (*e, z1), (*a, z1), ST, lod=FINE, tint=140); b.quad((*e, z0), (*a, z0), (*a, z1), (*e, z1), ST, lod=FINE, tint=140)
    b.poly([(*v, z1) for v in (q + d0 * w, q + d0 * w - d1 * o, C, q + d1 * w - d0 * o, q + d1 * w, q)], ST, lod=FINE, tint=140)


def main_block(b):
    w = b.walls([(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)], SOF, mat=CR, name="main block"); f, west, back, east = w
    for i, x in enumerate(BAYS):
        n = f.recess(Void(1.215, 5.88, depth=.115, passage=False), x - X0, Z1_ - .10); r = (i // 2) * 29 % 251
        n.put(LO, n.L / 2, Z1_, room=r + 3, floor=FL[1]); n.put(UP, n.L / 2, Z2, room=r + 101, floor=FL[2])
        if i != 7: f.put(BF, x - X0, Z0_, room=r + 57, floor=FL[0])
    f.put(NORTH, AX - X0, FL[0]); pass
    for s in (0, 1): f.put(VENT, BAYS[11 + 2 * s] - X0, -9.35)
    w.band(SOF - .33, Profile().to(.025, 0).to(.025, .055).to(.045, .062).to(.045, .10).to(.03, .105).cavetto(.12, .225).to(0, .33), WP, tint=150)
    f_ = lambda y: Y1 - y
    for y in ENDS:
        for z, op, fl in ((Z2, UR, FL[2]), (Z1_, LR, FL[1])): west.put(op, y, z, floor=fl); east.put(op, (Y1 - Y0) - y, z, floor=fl)
        west.put(BF, y, Z0_, floor=FL[0])
    for x in (3.90, 6.34, 8.78, 11.22, 13.66, 16.10):
        back.put(UR, X1 - x, Z2, floor=FL[2])
        if x > 5: back.put(LR, X1 - x, Z1_, floor=FL[1])
        if x > 7: high = Z0_ - max(b.ground(x + u, Y1 + .5) for u in (-.6, 0, .6)) < .63; back.put(HALF if high else BF, X1 - x, Z0_ + (.77 if high else 0), floor=FL[0])      # half windows where the sunken strip beside the plaza is high
    # base of cast stone where the lane falls, steps to the door
    w.zone(-14, -8.05, CR, tint=96)
    with b.at(AX, Y0, FL[0]) as p: p.steps(2.0, 3, rise=.15, run=.31, landing=1.5, mat="step_concrete", below=.6); [p.handrail([(s * .93, -.05, 0), (s * .93, -1.5, 0), (s * .93, -2.35, -.42)], mat="paint_black", end=.2) for s in (-1, 1)]
    closed_eave(b, [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1), (X0, Y0)], RING + RING[:1], 0, SOF, ZE)
    r = b.roof(RING, ZE, 25.0, mat=TILE, name="main roof"); r.gutter(GUT, GT, drop=.055)
    for x in (13.2, 33.2):                                                                        # box dormers of the ventilation
        r.dormer(x, 3.65, 3.15, 2.52, kind="gable", pitch=18, window=Window(2.6, 2.05, Louver(pitch=.15, mat="louver"), frame=.08, depth=.05, mat=LGT, lod2=False), wall="stucco_white", mat=TILE, over=.15, sill=.2)
    for x in (AX - 5.66, AX + 5.66, AX - 20.3, AX + 20.3): pipe(b, x, Y0, (0, -1), b.ground(x, Y0 - .3) - .1, SOF)
    pipe(b, X1, Y1 - 1.0, (1, 0), -11.7, SOF); pipe(b, 15.0, Y1, (0, 1), -10.0, SOF); pipe(b, X0, Y1 - 1.0, (-1, 0), -5.8, SOF)
    w.band(-4.62, Profile().by(.02).by(.012, .012).by(0, .03).by(-.012).by(0, .20).cyma(.022, .05, n=3).by(0, .02).to(0, .33), ST, sides=[f], lod=MID, min_out=(0, .02, .2))
    for x, y, d0, d1, z in ((X0, Y0, (0, 1), (1, 0), -8.6), (X1, Y0, (-1, 0), (0, 1), -11.4), (X1, Y1, (0, -1), (-1, 0), -11.9), (X0, Y1, (1, 0), (0, -1), -6.0)): strip(b, x, y, d0, d1, z, SOF - .33)
    return w, r


def wing(b, r0):
    w = b.walls([(W1, Y1), (W1, YS), (W0, YS), (W0, Y1)], SOW, mat=CR, closed=False, name="south wing"); west, south, east = w; w.zone(-14, -10.35, CR, tint=96)
    ys = (3.0, 5.44, 7.88, 10.95, 13.39, 15.83, 18.9)
    for u in ys:
        for z, op, fl in ((V2, UR, -2.6), (V1, LR, -6.4), (V0, UR, -10.0)): west.put(op, u, z, floor=fl)
    m = south.L / 2
    for u in (m - 5.6, m - 2.44, m, m + 2.44, m + 5.6):
        south.put(UR, u, V2, floor=-2.6); g = b.ground(*south.point(u, .4))
        if g < V1 - .5: south.put(LR, u, V1, floor=-6.4)
        if g < V0 - .5: south.put(UR, u, V0, floor=-10.0)
    for u in (1.9, 4.34, 6.78, 9.22): east.put(UR, u, V2, floor=-2.6); g = b.ground(*east.point(u, .4)); east.put(LR if g < V1 - .5 else HALF, u, V1 if g < V1 - .5 else -3.80, floor=-6.4)
    closed_eave(b, [(W1, Y1), (W1, YS), (W0, YS), (W0, Y1)], [(45.15, Y1), (45.15, 40.90), (28.0, 40.90), (28.0, Y1)], 0, SOW, ZW)
    d = 2.4; b.roof([(28.0 + d, 13.2), (45.15 - d, 13.2), (45.15 - d, 18.62), (28.0 + d, 18.62)], ZW + d * float(np.tan(np.radians(25.7))), 25.7, gables=[0, 2], mat=TILE, name="wing roof, where it runs into the main roof", tiles=False, shadow=False)
    r = b.roof(RINGW, ZW, 25.7, gables=[0], mat=TILE, name="wing roof", tiles=dict(skip=(0,))); r.gutter(GUT, GT, drop=.055, edges=[1, 2, 3])
    r.dormer(44.0, 27.8, 3.3, 2.75, kind="gable", pitch=18, window=Window(2.6, 2.1, Louver(pitch=.15, mat="louver"), frame=.08, depth=.05, mat="paint_umber", lod2=False), wall="stucco_white", mat=TILE, over=.15, sill=.18)
    pipe(b, W1, YS - 1.0, (1, 0), -11.0, SOW); pipe(b, W0 + 1.0, YS, (0, 1), -5.6, SOW)
    for x, y, d0, d1, z in ((W1, YS, (0, -1), (-1, 0), -10.9), (W0, YS, (1, 0), (0, -1), -5.6)): strip(b, x, y, d0, d1, z, SOW - .02)
    return w, r


def modern(b):
    """Small flat-roofed block of the 1990s in the angle; its front looks to Tull Plaza."""
    w = b.walls(MB, 2.90, mat=MOD, name="modern block", z0=[1.2, -11.4, -8.8, -11.4]); _, side, s, e = w; zp = float(max(b.ground(x, 28.2) for x in (20.5, 21.5, 22.5, 23.5, 24.5))) + .03
    c = s.L / 2; s.put(MAIN, c, zp + .02); b.entrance = tuple(s.point(c))
    for u in (c - 3.45, c - 1.15, c + 1.15, c + 3.45): s.put(SQ, u, .20, floor=FL[2])
    for u in (c - 3.45, c + 3.45): s.put(SQ, u, -3.55, floor=FL[1])
    for u in (1.7, 4.0): e.put(SQ, u, .20, floor=FL[2]); e.put(SQ, u, -3.55, floor=FL[1])
    w.band(-1.32, Profile().to(.03, 0).to(.03, .16).to(0, .16), "cast_stone", sides=[side, s, e], lod=FINE)
    b.flat_roof(MB, 2.60, "roof_membrane", parapet=.30, thick=.45, wall_mat=MOD, coping=P.coping(.06, .10), coping_mat="aluminium")
    with b.at(22.6, 24.0, 2.60) as p: p.skylight(1.2, 1.2, .3, kind="flat", bays=1)
    # lower piece between this block and the old wall, glazed gap beside the wing
    n = b.walls([(18.1, 21.2), (18.1, Y1)], 1.90, mat=MOD, closed=False, name="neck", z0=-10.8)[0]; n.put(SQ, n.L / 2, .10, floor=FL[2]); b.quad((18.1, Y1, 1.90), (26.9, Y1, 1.90), (26.9, 21.2, 1.90), (18.1, 21.2, 1.90), "roof_membrane"); b.box(18.04, 18.22, Y1, 21.2, 1.88, 1.98, "aluminium", lod=MID)
    b.walls([(17.4, 21.2), (18.1, 21.2)], 1.25, mat=MOD, closed=False, name="corner", z0=-10.8)  # the block stands .7 m further out than the lower piece
    g = b.walls([(W0, 26.3), (26.9, 26.3)], .70, mat=MOD, closed=False, name="link", z0=-11.4)[0]; g.put(Curtain(1.75, 5.7, cols=2, rows=[.26, .52, .76], cap=(.06, .06), mat="aluminium", use="stair"), g.L / 2, zp + .15)
    b.quad((26.9, Y1, .70), (W0, Y1, .70), (W0, 26.3, .70), (26.9, 26.3, .70), "roof_membrane"); b.box(26.9, W0, 26.24, 26.42, .68, .78, "aluminium", lod=MID)
    with s.on(c, zp + 3.0) as p:                                                                 # flat canopy with three lamps
        p.box(-2.5, 2.5, -1.7, 0, 0, .24, "aluminium", skip="B"); [p.box(x - .06, x + .06, -1.6, -1.48, -3.0, 0, "aluminium", skip="TD", collide=True) for x in (-2.35, 2.35)]
        for x in (-1.5, 0, 1.5): p.box(x - .1, x + .1, -.95, -.75, -.03, 0, "lamp_glow", skip="T", lod=FINE); p.mark("light", x, -.85, -.1, light="spot")
    with s.on(c, zp) as p: p.box(-2.0, 2.0, -1.8, .1, -.4, .015, "walk_concrete", skip="D", lod=MID); p.collide_quad((-2.0, -1.8, .015), (2.0, -1.8, .015), (2.0, .1, .015), (-2.0, .1, .015))
    return w


def build():
    b = Building("tarbutton" if not os.path.basename(__file__).startswith("_") else "_tarbutton", "Tarbutton Hall", osm=["way/41109062"], origin=(-45.33, 161.82), angle=-153.45, floors=FL); b.thrift = "far"
    w, r = main_block(b); wing(b, r); modern(b)
    b.note("Only the front on the lane is seen, on one picture of 140 pixels. Its bays, down pipes and dormers follow that picture; the sizes of windows, strips and mouldings are those of the Anthropology Building, its sister.")
    b.note("West side, south end and the sides of the wing: no photograph. Windows of the same kind at the same spacing; the storeys of the wing follow from its lower eave.")
    b.note("Modern block toward Tull Plaza: outline and height from lidar and aerials; windows, entrance and canopy are guessed.")
    b.note("Door in the middle of the lane front: guessed, the picture is hidden there by trees.")
    return b


if __name__ == "__main__": build().save(budget=(36000, 9000, 1200), check="--check" in sys.argv)
