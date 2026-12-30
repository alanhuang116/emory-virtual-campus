"""Tarbutton Hall (Emory building 1170, OSM way/41109062): one of the stucco science blocks of 1951 behind the Quad, sister of the Anthropology Building, with a wing to the south and a small modern
block in the angle that opens to Tull Plaza.

Frame: x to the right (west-south-west) along the front on the lane, y into the building toward the plaza, z = world height.
Roofs from the 2018 lidar (3 cm). The front follows the small picture of Emory's map (fifteen bays 6 + 3 + 6, down pipes, two box dormers) and, for all sizes, the measured front of the Anthropology
Building (quad_anthropology.py), which was built with it. The modern block and its porch on Tull Plaza are measured in a photograph taken at night (plaza side), in two oblique aerials of June 2024 and
in the lidar. West side and south end are inferred, see the notes."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import *
from kit.mesh import prism_mesh
from quad_modern_languages import weathered

CR, ST, WP, GT, TILE, MOD, LGT = "stucco_cream", "cast_stone_tan", "paint_white", "paint_umber", "roof_tile_pale", "stucco_ivory", "paint_grey"
X0, X1, Y0, Y1 = 1.12, 45.15, 2.79, 18.60                                                # walls of the main block
W0, W1, YS = 28.95, 44.20, 39.95                                                          # walls of the wing, its south end
RING = [(.22, 1.89), (46.07, 1.89), (46.07, 19.49), (.22, 19.49)]; ZE, SOF = 2.50, 2.33      # eave of the main block, soffit
RINGW = [(28.0, 18.62), (45.15, 18.62), (45.15, 40.90), (28.0, 40.90)]; ZW, SOW = .98, .81      # eave of the wing
AX = (X0 + X1) / 2; BAYS = sorted([AX + s * (6.68 + 2.44 * k) for s in (-1, 1) for k in range(6)] + [AX - 3.09, AX, AX + 3.09])
Z2, Z1_, Z0_ = -.38, -4.17, -7.55; FL = (-8.80, -5.07, -1.15)                              # sills and floors of the main block
V2, V1, V0 = -1.84, -5.55, -9.05                                                         # sills of the wing
ENDS = (2.30, 5.46, 7.90, 10.34, 13.50)
EDGE = [(17.84, 20.80), (27.75, 20.80), (27.75, 28.27), (23.03, 27.81), (22.93, 28.39), (16.755, 27.376)]; MB = [tuple(q) for q in offset_ring(EDGE, -.44)]      # modern block: outer edge of its white coping, its walls
PO, PR = (19.427, 30.350), 189.35                                                         # porch on Tull Plaza: a point of its front line and its turn; it runs parallel to the porch of the Modern Languages Building
CT, ZS, ZD, ZJ, ZC, ZT, Z7, ZP = -5.34, -2.31, -1.555, -1.12, -.745, -.673, -3.47, -4.39      # paving; soffit, string, open joint, cap and top of the screens; joint of the piers, top of their plinths
GY, PK, PS, MV, JT = "stucco_bright", "marble_etowah", "marble_tull", "marble_plain", "paint_grey"


#: tone of the tiles by the direction of the slope, beside the same slopes of Candler Library (.86 to 1.05 of them in the aerial of 2025 and in June 2024); algae have darkened the one away from the sun
AGED = {144: ("roof_tile_pale", 135), 54: ("roof_tile_pale", 115), 234: ("roof_tile_pale", 95), 324: ("roof_tile", 15)}


class Tarbutton(Building):
    thrift = "far"
    def finish(self): super().finish(); weathered(self, [TILE], AGED)


class Old(Window):
    """White wooden sash window; the lower sash stands on the sill."""
    foot = False
    def _cells(self): xs, zs = super()._cells(); zs[0] = (0.0, zs[0][1]); return xs, zs
    def fill(self, p, mat): super().fill(p, mat); a, d = self.w / 2, self.depth; p.quad((-a, d, 0), (a, d, 0), (a, d + .10, 0), (-a, d + .10, 0), WP, lod=FINE)      # board under the lower sash


kw = dict(stile=.065, rail=.05, foot=.08); UPS, LOS = Sash(4, 3, 2, split=.586, **kw), Sash(4, 3, 3, split=.491, **kw); wood = dict(h=.08, out=.039, ext=0, mat=WP); slab_ = dict(h=.12, out=.039, ext=.08, mat=ST)
UP, LO = Old(1.21, 1.99, UPS, depth=.02, frame=.07, sill=wood, use="office"), Old(1.21, 2.37, LOS, depth=.02, frame=.07, sill=wood, use="office")
UR, LR = Old(1.21, 1.99, UPS, depth=.15, frame=.07, sill=slab_, use="lab"), Old(1.21, 2.37, LOS, depth=.15, frame=.07, sill=slab_, use="office")
BF = Old(1.215, 1.72, Sash(4, 2, 2, **kw), depth=.15, frame=.07, sill=slab_, use="lab", lod2=False); HALF = Window(1.21, .95, Fixed(4, 2), depth=.15, frame=.07, sill=slab_, use="lab", lod2=False)
LOW = Window(1.21, .98, Fixed(4, 3), depth=.15, frame=.075, sill=slab_, mat=WP, use="lab", lod2=False); BLIND = Window(1.21, .48, Fixed(1, 1), depth=.10, frame=.06, mat=WP, glass="glass_frosted", use="lab", lod2=False)      # lower windows of the wing toward the plaza
BIG = Window(1.76, 1.71, Fixed(1, 1, .02), div_x=[-.293, .293], div_z=[1.077], lights={(i, 1): Fixed(2, 2, .02, .06) for i in range(3)}, depth=.15, frame=.055, mullion=.065, mat=WP, use="office"); STAIR = Window(2.70, 3.55, Fixed(1, 1, .02), div_x=[-.45, .45], div_z=[1.05, 2.10, 2.95], lights={(i, 3): Fixed(2, 1, .02, .06) for i in range(3)}, depth=.15, frame=.055, mullion=.065, mat=WP, use="stair"); LEAN = Window(.98, 1.55, Fixed(1, 1, .02), div_z=[.95], lights={(0, 1): Fixed(3, 2, .02, .06)}, depth=.15, frame=.055, mullion=.065, mat=WP, use="office")
VENT = Window(1.0, .45, Louver(pitch=.09), depth=.06, frame=.04, mat=LGT, lod2=False); BLOW = Window(2.9, 1.92, Louver(pitch=.15, mat=WP), frame=.08, depth=.05, mat=WP, lod2=False)      # in the front of the dormers
NORTH = Door(1.30, 2.45, leaves=1, leaf=Leaf("gp", (.55,), stile=.13, kick=.25), transom=.35, mat=WP, frame=.09, depth=.12, use="stair", kind="exit", lod2=False)
YARD = Door(1.9, 2.25, leaves=2, leaf=Leaf("p", ()), mat="paint_charcoal", frame=.07, depth=.12, use="stair", kind="service", lod2=False)
MAIN = Door(1.36, 2.55, leaves=2, leaf=Leaf("g", (), stile=.095, kick=.26, handle="pull", hmat="sign_dark", muntins=(2, 6)), transom=.40, transom_cols=4, mat=WP, frame=.055, mullion=.056, depth=.11, use="lobby")      # the door on the night photograph
SIDE = Door(1.0, 2.45, leaves=1, leaf=Leaf("g", (), stile=.095, kick=.26, handle="pull", hmat="sign_dark", muntins=(3, 6)), transom=.33, transom_cols=3, mat=WP, frame=.055, mullion=.056, depth=.08, use="lobby", mark=False, reader=False, lod2=False)
GUT = P.gutter(h=.15, out=.13)


def dormer(b, o, rot, ze0, pitch0, *, hw, hr, front, ze, pitch, op, name):
    """Ventilation dormer under a hipped roof of its own, as on the Modern Languages Building. o: point of the main eave below its middle, rot: direction of that eave, ze0, pitch0: height and slope of the
    main roof; hw, hr: half widths of its walls and of its tiles, front: how far the edge of its tiles stands up the slope from the eave; ze, pitch: its own eave and slope; op: the louvre in its front."""
    k0 = float(np.tan(np.radians(pitch0))); c, s = np.cos(np.radians(rot)), np.sin(np.radians(rot)); W = lambda x, y: (o[0] + c * x - s * y, o[1] + s * x + c * y); back = lambda h: (h - ze0) / k0; on = lambda x, y, h: (x, y, ze0 + y * k0 + h)
    t = np.tan(np.radians(pitch)); top = ze + hr * t; so = ze - .30; wall = front + hr - hw; z0 = ze0 + wall * k0; zw = ze - .37; m0 = "stucco_bright"
    b.roof([W(-hr, front), W(hr, front), W(hr, back(ze)), W(0, back(top)), W(-hr, back(ze))], z=ze, pitch=pitch, mat=TILE, gables=[2, 3], name=name, tiles=dict(skip=(1, 2, 3, 4), seg=2), shadow=False)
    b.walls([W(-hw, wall), W(hw, wall)], ze - .02, z0 - .06, m0, closed=False, name=name, shadow=False, collide=False)[0].put(op, hw, z0 + .16)
    with b.at(o[0], o[1], 0, rot=rot) as p:
        f = front + .02; hf = hr - .09; path = [(-hf, back(so) + .2), (-hf, f), (hf, f), (hf, back(so) + .2)]; flat = dict(tol=(0, 0, 0), min_out=(0, 0, 0))
        for k in (-1, 1):
            T = [(k * hw, wall, z0), (k * hw, wall, zw), (k * hw, back(zw), zw)]; p.poly(T if k < 0 else T[::-1], m0); Q = [(k * hr, front, ze - .046), (k * hr, back(ze), ze - .046), (k * hr, back(ze), ze + .004), (k * hr, front, ze + .004)]; p.quad(*(Q if k > 0 else Q[::-1]), TILE, lod=FINE)
            e = k * (hw + .005); Q = [(e, wall - .02, z0 - .05), (e, back(so), so - .05), (e, back(so) - .11, so + .03), (e, wall - .02, z0 + .09)]; p.quad(*(Q if k > 0 else Q[::-1]), LGT, lod=FINE, tint=110)      # flashing up the side
            a, d = np.array([k * hr, back(ze), ze]), np.array([0, back(top), top])                  # valley: a strip of dull metal on each slope, a white apron on the tiles below (white dots in the aerial)
            for m, h, l in ((np.array([-k * .15, 0, .15 * t]), .045, FINE), (np.array([k * .15, 0, 0]), .045, FINE), (np.array([k * .21, 0, 0]), .09, (1,))): ax = np.array([0, 0, h]); Q = [a + ax, d + ax, d + ax + m, a + ax + m]; n = np.cross(Q[1] - Q[0], Q[2] - Q[0]); p.quad(*(Q if n[2] > 0 else Q[::-1]), "roof_epdm", lod=l, tint=190)
            x = np.linspace(*sorted((k * (hr - .16), k * (hr + .32))), 5); v0, v1 = back(ze) - .32, back(ze)
            for i in range(4): h0, h1 = (.05, .085) if i % 2 == 0 else (.085, .05); p.quad(on(x[i], v0, h0), on(x[i + 1], v0, h1), on(x[i + 1], v1, h1), on(x[i], v1, h0), WP, lod=FINE)
            p.quad(on(x[0], v0, .10), on(x[4], v0, .10), on(x[4], v1, .10), on(x[0], v1, .10), WP, lod=(1,))
        p.box(-hw, hw, wall - .012, wall, z0 - .03, z0 + .07, LGT, skip="BD", lod=FINE, tint=110)
        p.sweep(path, Profile(-.27, -.07).to(-.07, -.07).to(-.07, 0).to(0, 0).to(0, .20), WP, z=so, caps=False, lod=FINE); p.sweep(path, Profile(0, .20).to(.05, .20).to(.05, .255).to(.09, .255), GT, z=so, caps=False, lod=FINE)      # board, edge and underside of the tiles
        p.sweep(path, Profile(-.27, 0).to(0, 0).to(0, .17), WP, z=so, caps=False, lod=(1,), **flat); p.sweep(path, Profile(-.02, .17).to(-.02, .27).to(.09, .27).to(.09, .297).to(0, .297), GT, z=so, caps=False, lod=(1,), **flat); p.sweep(path, Profile(0, 0).to(0, .27), WP, z=so, caps=False, lod=FAR, **flat)
    V = np.array([(*W(-hr, front), ze), (*W(hr, front), ze), (*W(hr, back(ze)), ze), (*W(-hr, back(ze)), ze), (*W(0, front + hr), top), (*W(0, back(top)), top)]); b.shadow(V, np.array([[0, 1, 4], [1, 2, 5], [1, 5, 4], [3, 0, 4], [3, 4, 5], [2, 3, 5], [0, 2, 1], [0, 3, 2]])); b.shadow(*prism_mesh(np.array([W(-hw, wall), W(hw, wall), W(hw, back(ze)), W(-hw, back(ze))]), ze0 + .3, ze))


def closed_eave(b, I, O, zw, zlo, ze):
    """White boards under the eaves, in pieces so that light and shade stay where they belong, and the board behind the gutter. I, O: wall and eave corners along the path."""
    for i in range(len(I) - 1):
        a0, a1, c0, c1 = (np.array(v, float) for v in (I[i], I[i + 1], O[i], O[i + 1])); L = float(np.hypot(*(a1 - a0)))
        for l, n in ((0, max(1, int(round(L / 4)))), (1, 1), (2, 1)):
            q = np.linspace(0, 1, n + 1)
            for s, t in zip(q, q[1:]): A, B, C, D = (a0 + (a1 - a0) * s, a0 + (a1 - a0) * t, c0 + (c1 - c0) * t, c0 + (c1 - c0) * s); b.quad((*A, zlo), (*B, zlo), (*C, zlo), (*D, zlo), WP, lod=(l,), tint=150)
    for m, h, lv in ((WP, -.045, FINE), (WP, -.002, (1,)), (GT, -.002, FAR)): b.sweep(O, Profile(-.02, zlo - ze).to(0, zlo - ze).to(0, h).to(-.02, h), m, z=ze, lod=lv, min_out=(0, 0, 0))      # farther away it reaches up to the tiles, whose thick edge is missing there


def pipe(b, x, y, d, foot, zs, r=.0425):
    """Down pipe with a swan neck: (x, y) at the wall, d = direction away from it."""
    at = lambda o, z: (x + d[0] * o, y + d[1] * o, z); b.pipe([at(.80, zs + .22), at(.80, zs + .08), at(.62, zs - .06), at(.24, zs - .20), at(.10, zs - .32), at(.10, foot)], r, GT, n=(6, 3, 0), caps=False)


def strip(b, x, y, d0, d1, z0, z1, w=.76, o=.045):
    """Raised strip round a corner with short level grooves, as on the Anthropology Building; (x, y): the corner, d0 and d1: directions away from it."""
    q, d0, d1 = np.array([x, y], float), np.array(d0, float), np.array(d1, float); out = -(d0 + d1); C = q + out * o; g = [z1 - .4157 * k for k in range(1, int((z1 - z0) / .4157))]
    for A, B, n in ((q + d0 * w - d1 * o, C, -d1), (C, q + d1 * w - d0 * o, -d0)):
        b.quad((*A, z0), (*B, z0), (*B, z1), (*A, z1), ST, tint=140); t = (B - A) / np.hypot(*(B - A)); a, c = A + t * .055 + n * .008, B - t * .055 + n * .008; a1, c1 = a + n * .015, c + n * .015
        for z in g: b.quad((*a, z), (*c, z), (*c, z + .035), (*a, z + .035), "stucco_taupe", tint=50, lod=FINE)
        for z in g[::2]: b.quad((*a1, z), (*c1, z), (*c1, z + .055), (*a1, z + .055), "stucco_taupe", tint=90, lod=(1,))      # every second one from afar, a little stronger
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
    with b.at(AX, Y0, FL[0]) as p: p.steps(2.0, 3, rise=.15, run=.31, landing=1.5, mat="step_concrete", below=.6); [p.handrail([(s * .93, -.05, 0), (s * .93, -1.5, 0), (s * .93, -2.35, -.42)], mat="paint_black", end=.2, n=(6, 5, 4)) for s in (-1, 1)]
    closed_eave(b, [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1), (X0, Y0)], RING + RING[:1], 0, SOF, ZE)
    r = b.roof(RING, ZE, 25.0, mat=TILE, name="main roof", tiles=dict(seg=2)); r.gutter(GUT, GT, drop=.055)
    for i, x in enumerate((13.10, 33.07)): dormer(b, (x, RING[0][1]), 0, ZE, 25.0, hw=1.87, hr=2.12, front=1.11, ze=5.80, pitch=17.3, op=BLOW, name=f"dormer {i}")      # ventilation; all sizes from the lidar, hipped front from the aerial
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
    for u, op, z in ((1.99, BLIND, -3.94), (4.43, LOW, -4.44), (6.88, LOW, -4.44), (9.46, LOW, -4.44)): east.put(UR, u, V2, floor=-2.6); east.put(op, u, z, floor=-6.4)      # night photograph
    pipe(b, W0, 34.3, (-1, 0), -4.6, SOW)
    closed_eave(b, [(W1, Y1), (W1, YS), (W0, YS), (W0, Y1)], [(45.15, Y1), (45.15, 40.90), (28.0, 40.90), (28.0, Y1)], 0, SOW, ZW)
    d = 2.4; b.roof([(28.0 + d, 13.2), (45.15 - d, 13.2), (45.15 - d, 18.62), (28.0 + d, 18.62)], ZW + d * float(np.tan(np.radians(25.7))), 25.7, gables=[0, 2], mat=TILE, name="wing roof, where it runs into the main roof", tiles=False, shadow=False)
    r = b.roof(RINGW, ZW, 25.7, gables=[0], mat=TILE, name="wing roof", tiles=dict(skip=(0,), seg=2)); r.gutter(GUT, GT, drop=.055, edges=[1, 2, 3])
    dormer(b, (45.15, 27.74), 90, ZW, 25.7, hw=2.03, hr=2.28, front=.35, ze=4.34, pitch=18.7, op=BLOW, name="dormer of the wing")
    pipe(b, W1, YS - 1.0, (1, 0), -11.0, SOW); pipe(b, W0 + 1.0, YS, (0, 1), -5.6, SOW)
    for x, y, d0, d1, z in ((W1, YS, (0, -1), (-1, 0), -10.9), (W0, YS, (1, 0), (0, -1), -5.6)): strip(b, x, y, d0, d1, z, SOW - .02)
    return w, r


def lamp():
    """Round white bulkhead lamp behind a cage, as at the porch of the Modern Languages Building."""
    p = Part()
    with p.at(tilt=(90, 0)) as q: q.revolve(Profile(.139, .106).to(.128, .126).to(.117, .106).to(.139, .106), WP, n=(8, 0, 0), lod=FINE); q.revolve(Profile(.14, 0).to(.14, .05).to(.112, .05), WP, n=(8, 0, 0)); q.revolve(Profile(.112, .05).to(.112, .08).to(.085, .135).to(0, .165), "lamp_glow", n=(8, 0, 0))
    for t in (np.pi / 4, 3 * np.pi / 4): c, s = np.cos(t), np.sin(t); p.pipe([(c * r, y, s * r) for r, y in ((.136, -.04), (.126, -.125), (0, -.195), (-.126, -.125), (-.136, -.04))], .010, WP, n=(3,), caps=False, lod=FINE)
    p.box(-.11, .11, -.16, 0, -.11, .11, "lamp_glow", skip="B", lod=(1,)); p.mark("light", 0, -.25, 0, light="spot"); return p


def modern(b):
    """Block of the 1990s in the angle and its porch of one storey on Tull Plaza. The porch lies in a frame of its own: x to the right as seen from the plaza, y into the building."""
    P_ = np.array(PO); a = np.radians(PR); X_, Y_ = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)]); lo = lambda x, y: tuple(P_ + x * X_ + y * Y_); at = lambda **k: b.at(*PO, 0, rot=PR, **k)
    # ---- upper storey: walls that lean out at the top to a broad white coping
    w = b.walls(MB, 2.27, mat=MOD, name="modern block", z0=[1.2, -.4, -9.2, CT - 1.2, -1.7, -10.9], tint=235); back, east, far, jog, near, end = w
    b.sweep(MB, Profile(0, 2.27).to(.41, 2.76), MOD, closed=True, tint=235, min_out=(0, 0, 0), tol=(0, 0, 0), bevel=0); b.sweep(MB, Profile(.40, 2.76).to(.44, 2.76).to(.44, 2.88).to(-.51, 2.88).to(-.51, 2.60), WP, closed=True, min_out=(0, 0, 0), tol=(0, 0, 0), bevel=0)
    f = offset_ring(MB, -.505); b.poly([(*q, 2.61) for q in f], "roof_membrane"); b.shadow(*prism_mesh(np.array(EDGE), 2.55, 2.88))
    for l, o, h in ((0, .010, .024), (1, .03, .035)): w.band(2.255, Profile().to(o, 0).to(o, h).to(0, h), JT, lod=(l,), min_out=(0, 0, 0), tol=(0, 0, 0), sides=[near, far, jog, end, east])
    for u in (near.L / 2 - 1.215, near.L / 2 + 1.215): near.put(BIG, u, -.38, floor=FL[2])
    for u in (1.68, 4.18): end.put(BIG, u, -.38, floor=FL[2]); end.put(BIG, u, -4.10, floor=FL[1])
    far.put(STAIR, far.L / 2, -3.30, floor=FL[1])
    for g, us in ((near, (near.L / 2 - 1.215, near.L / 2 + 1.215)), (end, (1.68, 4.18))):
        for u in us:
            with g.on(u, 1.65) as p, p.at(uv=(u * 1.7, .3 * u)) as q: q.box(-.155, .155, -.022, 0, 0, .31, PS, skip="B", lod=MID)
    w.band(-1.22, Profile().to(.05, 0).to(.05, .03).to(.065, .03).to(.065, .10).to(0, .10), MOD, sides=[far, end], lod=MID, tint=96)
    with far.on(far.L / 2, 0) as p: h = far.L / 2; p.box(-h, h, -.30, 0, CT - .5, -3.42, MOD, skip="DB", tint=112, collide=True); p.box(-h - .02, h + .02, -.33, 0, -3.42, -3.36, MV, skip="B", lod=MID)      # ledge along the little court: lidar
    # ---- lower pieces between this block and the old walls
    n = b.walls([(18.36, 21.4), (18.36, Y1)], 1.45, mat=MOD, closed=False, name="neck", z0=-10.8, tint=235)[0]; n.put(LEAN, n.L / 2, -.30, floor=FL[2]); b.quad((18.36, Y1, 1.45), (27.31, Y1, 1.45), (27.31, 21.3, 1.45), (18.36, 21.3, 1.45), "roof_membrane"); b.box(18.30, 18.50, Y1, 21.24, 1.43, 1.53, WP, lod=MID)
    b.walls([(27.31, Y1), (27.31, 21.3)], 1.45, mat=MOD, closed=False, name="neck, west end", z0=-.2, tint=235, shadow=False, collide=False)      # above the roof of the link
    g = b.walls([(W0, 27.3), (27.31, 27.3)], 0, mat=MOD, closed=False, name="link", z0=CT - 3.4, tint=235)[0]; g.put(Curtain(1.10, 4.5, cols=2, rows=[.25, .5, .78], cap=(.06, .06), mat=WP, use="stair"), g.L / 2, CT + .35); b.quad((27.31, Y1, 0), (W0, Y1, 0), (W0, 27.3, 0), (27.31, 27.3, 0), "roof_membrane"); b.box(27.31, W0, 27.22, 27.36, -.02, .08, WP, lod=MID)
    # ---- vestibule behind the portico: a low solid roof
    v = b.walls([lo(-2.70, 2.94), lo(-2.70, 1.05), lo(2.46, 1.05), lo(2.46, 2.94)], -1.2, [CT - 1.2] * 3, GY, closed=False, name="vestibule", tint=100); v[2].put(SIDE, .72, -4.875, floor=FL[1])
    # ---- screens toward the plaza: one beam with a string, an open joint and a cap on three piers, and on a wall with flat piers beside them
    XA, XB, XC, XD, YF, YW, TH = -2.61, 2.46, 7.92, -5.50, .63, .745, .30; path = [(XD, 2.05), (XD, YF), (XA, YF), (XA, 0), (XB, 0), (XB, YF), (XC, YF), (XC, 2.05)]; k0 = dict(min_out=(0, 0, 0), tol=(0, 0, 0), path_tol=(0, 0, 0), bevel=0)
    near_ = b.walls([lo(XB, YW), lo(XC, YW)], ZS, CT - 1.0, GY, closed=False, name="screen", tint=100)[0]; far_ = b.walls([lo(XD, YW), lo(XA, YW)], ZS, CT - 1.0, GY, closed=False, name="far screen", tint=100)[0]
    near_.put(MAIN, 3.79 - XB, -4.875, floor=FL[1]); b.entrance = tuple(near_.point(3.79 - XB)); [f_.run.band(CT - .3, Profile().to(.05, 0).to(.05, ZP - CT + .3).to(0, ZP - CT + .3), MV, lod=MID, tint=60) for f_ in (near_, far_)]
    with at() as p:
        p.sweep(path, Profile(0, ZS).to(0, ZJ - .012).to(-.03, ZJ - .012).to(-.03, ZJ + .012).to(0, ZJ + .012).to(0, ZC).to(-TH, ZC).to(-TH, ZS).to(0, ZS), GY, tint=100, lod=FINE, **k0); p.sweep(path, Profile(0, ZD).to(.028, ZD).to(.028, ZD + .06).to(0, ZD + .06), GY, tint=30, lod=FINE, **k0)
        p.sweep(path, Profile(0, ZC).to(.03, ZC).to(.03, ZT).to(-TH - .02, ZT).to(-TH - .02, ZC).to(-TH, ZC), GY, tint=30, lod=FINE, **k0)
        for l in COARSE: p.sweep(path, Profile(0, ZS).to(0, ZT).to(-TH, ZT).to(-TH, ZS).to(0, ZS), GY, tint=90, lod=(l,), **k0)
        p.sweep(path, Profile(.022, ZJ - .035).to(.022, ZJ + .02), JT, lod=(1,), **k0)
        for x, y in ((-1.12, 0), (1.04, 0), (3.69, YF), (5.49, YF), (6.38, YF), (7.27, YF), (-3.9, YF)): p.box(x - .006, x + .006, y - .003, y, ZJ + .012, ZC, JT, skip="BTD", lod=FINE)
        for x, y in ((2.14, 0), (-2.29, 0), (5.165, YF), (XC - .32, YF), (-5.18, YF)):                                                          # veined pink marble over the piers with a lamp
            with p.at(uv=(1.9 * x, .4)) as q: h = .32; q.box(x - h, x + h, y - .012, y, ZS + .004, ZD - .004, PK, skip="B", lod=FINE); [q.quad((x - h, y - .03 * l, ZS), (x + h, y - .03 * l, ZS), (x + h, y - .03 * l, ZD), (x - h, y - .03 * l, ZD), PK, lod=(l,)) for l in COARSE]
        for x, o in ((XB, 1), (XA, -1)):
            for l, e_ in ((0, .012), (1, .03)):
                q = [(x + o * e_, 0, ZS + .004), (x + o * e_, YF, ZS + .004), (x + o * e_, YF, ZD - .004), (x + o * e_, 0, ZD - .004)]; p.quad(*q[::o], PK, uv=[(4 * o + v0, h0) for v0, h0 in ((0, 0), (YF, 0), (YF, .75), (0, .75))][::o], lod=(l,))
        L_ = lamp()
        def pier(x0, x1, y, d, light=True, col=True):
            p.box(x0, x1, y, y + d, ZP, ZS, GY, skip="TDB" if d < .2 else "TD", tint=100, lod=MID); p.box(x0 - .05, x1 + .05, y - .05, y + d + (.05 if d > .2 else 0), CT - .9, ZP, MV, skip="DB" if d < .2 else "D", lod=MID, tint=60); p.box(x0, x1, y, y + d, CT, ZS, GY, skip="TDB", tint=100, lod=FAR)
            p.box(x0 - .0015, x1 + .0015, y - .0015, y + d + (.0015 if d > .2 else 0), Z7 - .005, Z7 + .005, JT, skip="TDB" if d < .2 else "TD", lod=FINE, bevel=0)
            if col: p.collide_box(x0 - .05, x1 + .05, y - .05, y + d + .05, CT - .1, ZS)
            if light:
                with p.at((x0 + x1) / 2, y, -2.57) as q: q.put(L_)
        for x0, x1 in ((XA, XA + .64), (-.385, .235), (XB - .64, XB)): pier(x0, x1, 0, TH)
        for x0, x1, on in ((4.845, 5.485, True), (6.065, 6.685, False), (XC - .64, XC, True), (XD, XD + .64, True), (-4.29, -3.67, False)): pier(x0, x1, YF, YW - YF, on)
        for x0, x1 in ((XB - .3, XB), (XA, XA + .3)): p.box(x0, x1, TH, 1.05, CT - .9, ZS, GY, skip="FBTD", tint=100, collide=True)          # cheeks of the portico
        for x in (1.065, -1.12): p.plate([(x - .56, ZS), (x + .56, ZS), (x + .56, -2.06), (x, -1.70), (x - .56, -2.06)], .095, GY, tint=30, lod=MID)      # small gables over both ways in
        # back of the screens, end walls, floor behind the door with its two steps
        for x0, x1 in ((XB, XC), (XD, -2.70)): p.quad((x1, YF + TH, CT - .9), (x0, YF + TH, CT - .9), (x0, YF + TH, ZS), (x1, YF + TH, ZS), GY, tint=100); p.collide_box(x0, x1, YW, YF + TH, CT - .1, ZS)
        for x0, x1, o in ((XC - .3, XC, 1), (XD, XD + .3, -1)): p.box(x0, x1, YW, 2.05, CT - 1.0, ZS, GY, skip="FTD", tint=100, collide=True); p.box(x0 - .04, x1 + .04, YW + .01, 2.10, CT - .9, ZP, MV, skip="FD", lod=MID, tint=60)
        p.box(3.06, 4.52, .60, YW + .02, CT - .2, -5.105, "step_concrete", skip="DB", collide=True); p.box(3.11, 4.47, YW - .055, YW, CT - .2, -4.875, "step_concrete", skip="DB", collide=True, lod=MID)
        p.box(4.86, 4.97, YF - .07, YF, -3.49, -3.30, "sign_dark", skip="B", lod=FINE)                                                         # card reader beside the door
        # white slats over the way behind the screens: every pulse of the laser goes half through them
        for x0, x1, ys, zz in ((XB, XC - .3, np.arange(1.01, 1.90, .145), (.93, 1.95)), (XD + .3, -2.70, np.arange(1.01, 1.90, .145), (.93, 1.95)), (XA + .3, XB - .3, np.arange(.40, 1.0, .145), (.30, 1.05))):
            z_ = lambda y: -.80 + .13 * (y - .6)
            for y in ys: p.box(x0, x1, y - .036, y + .036, z_(y) - .03, z_(y) + .012, WP, skip="LR", lod=FINE)
            for y in ys[::2]: p.box(x0, x1, y - .072, y + .072, z_(y) - .02, z_(y) + .012, WP, skip="LR", lod=(1,))
            p.quad((x0, zz[0], -.74), (x1, zz[0], -.74), (x1, zz[1], -.70), (x0, zz[1], -.70), WP, lod=FAR, tint=205); p.shadow_box(x0, x1, zz[0], zz[1], -.76, -.70)
            for x in np.linspace(x0, x1, max(3, int(round((x1 - x0) / 1.2)) + 1))[1:-1]: p.box(x - .04, x + .04, zz[0], zz[1], -.99, -.835, WP, skip="FB", lod=FINE)
        for x0, x1, posts in ((XB, XC - .3, (4.2, 5.95)), (XD + .3, -2.70, (-3.95,))):
            p.box(x0, x1, 1.93, 2.05, -.86, -.655, WP, skip="LR", lod=MID)
            for x in posts: p.box(x - .06, x + .06, 1.93, 2.05, CT - .2, -.86, WP, skip="TD", lod=MID, collide=True)
        # vestibule: roof and parapets; shade
        p.quad((-2.70, 1.05, -1.40), (2.46, 1.05, -1.40), (2.46, 2.94, -1.40), (-2.70, 2.94, -1.40), "roof_membrane_grey", tint=150)
        for x0, x1 in ((-2.70, -2.50), (2.26, 2.46)): p.box(x0, x1, 1.05, 2.94, -1.42, -1.2, GY, skip="LRFBD" if False else "FBD", tint=100, lod=MID); p.box(x0 - .03, x1 + .03, 1.05, 2.94, -1.2, -1.15, WP, skip="FBD", lod=MID)
        p.quad((2.46, 2.94, CT - .5), (2.70, 2.94, CT - .5), (2.70, 2.94, -1.6), (2.46, 2.94, -1.6), MOD, tint=235)
        for x0, x1, y in ((XA, XB, 0), (XB, XC, YF), (XD, XA, YF)): p.shadow_box(x0, x1, y, y + TH, ZS, ZT); p.collide_box(x0, x1, y, y + TH, ZS, ZT)
        p.shadow_box(XB, XC, YW, YF + TH, CT, ZS); p.shadow_box(XD, XA, YW, YF + TH, CT, ZS)
        for x in (XA + .32, -.075, XB - .32): p.shadow_box(x - .32, x + .32, 0, TH, CT, ZS)
    b.foot_ok(11, "two steps lead up to the door: photograph taken at night", 15.8, 29.0); [b.foot_ok(4, "low windows behind the planter: photograph taken at night", W0 + .2, YS - u) for u in (1.99, 4.43, 6.88, 9.46)]
    return w


def build():
    b = Tarbutton("tarbutton" if not os.path.basename(__file__).startswith("_") else "_tarbutton", "Tarbutton Hall", osm=["way/41109062"], origin=(-45.33, 161.82), angle=-153.45, floors=FL)
    w, r = main_block(b); wing(b, r); modern(b)
    b.note("Only the front on the lane is seen, on one picture of 140 pixels. Its bays, down pipes and dormers follow that picture; the sizes of windows, strips and mouldings are those of the Anthropology Building, its sister.")
    b.note("West side, south end and the sides of the wing: no photograph. Windows of the same kind at the same spacing; the storeys of the wing follow from its lower eave.")
    b.note("Modern block toward Tull Plaza: outline, heights and coping from lidar and aerials; upper windows, the screens with their piers, marble, lamps and gables and the glazed door from a photograph taken at night, measured to about 3 cm.")
    b.note("Plaza side, guessed: the front of the western screen (mirror image of the eastern one, without a door), the rear beam and posts under the slats, size and direction of the slats, the white door at the end of the vestibule, the tall window over the little court, the lower windows of the end wall, the window of the neck and the glazing of the link.")
    b.note("Door in the middle of the lane front: guessed, the picture is hidden there by trees.")
    return b


if __name__ == "__main__": build().save(budget=(36000, 9000, 1200), check="--check" in sys.argv)
