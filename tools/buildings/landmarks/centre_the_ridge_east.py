"""The Ridge, east building: graduate housing of 2024 with the community centre and the leasing office, 1649 North Decatur Road, OSM way/1268449467 (Ayers Saint Gross; docs/buildings/centre-the-ridge.md).

Frame B: origin campus (772.60, 99.28), x at 27.621 degrees = along North Decatur Road to the north-east, y into the building = to the north-west, z = NAVD88 - 280.
Frame A: the middle and the north-west wing stand at 24.84 degrees to it; A(x, y) turns their coordinates into frame B.
MEASURED on photographs solved together (tools/buildings/poses/the-ridge-east.json, 1 to 3 px): plan, eaves, tower, glazed corner, main entrance, the fronts to the road, to the north-east court and to the
south-west court, the south-west end.  READ off aerials of 2023 to 2025 only (+-0.2 to 0.3 m): north-west front, south-west front and roof plan of the west leg, heat pumps.  GUESSED: see b.note."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, ".."), HERE]
import numpy as np
from kit import *
from kit.mesh import earcut2, prism_mesh
from _ridge_parts import *

EAVE, SOF, WT, DECKZ, FLOOR, LOBBY = 37.00, 36.93, 36.96, 37.25, 19.25, 19.00                # covering at the eaves, soffit, top of the walls, white deck, public ground floor of the middle wing and of the road wing
TOP = 40.63                                                                                  # tower wall without its cap
PL, UP = 23.42, (1, 2, 3, 4)                                                                 # foot of the downpipes over the granite, storeys above it
ROT = float(np.degrees(np.arctan2(.4200, .9075)))
PROUD = .19                                                                                  # how far the granite ground floor stands before the stucco in the two courts (corners seen on _n15 and _a10; _v4)


def A(x, y): """Frame of the middle and the north-west wing to that of the script."""; return (-42.293 + .9075 * x - .4200 * y, 36.535 + .4200 * x + .9075 * y)


T0, T1, T2, TS = A(82.14, -64.63), A(82.14, -56.91), (52.50, 17.70), A(78.12, -64.63)         # corners of the tower: east, north, west, south
TE = (56.20, 10.90)                                                                          # where the north-east end meets it
G = 22.80                                                                                    # foot of the walls that stand over something open or glazed
#        corner, letter of the side that begins there (see skin()), foot, top (None: usual)
RING = [((1.05, .76), "d", G, None), ((4.32, .76), "g", G, None), ((23.78, .76), "g", 23.3, None), ((23.78, 2.38), "k", 23.3, None), ((30.24, 2.38), "g", 23.3, None), ((30.24, .76), "g", G, None),
        ((54.0, .76), "d", G, None), ((57.6, .76), "d", G, None), ((57.6, 4.06), "g", G, None), ((57.6, 8.57), "g", G, None), ((56.2, 8.57), "g", G, None), ((56.2, 10.30), "g", G, 38.6),
        (TE, "t", G, TOP), (T0, "t", G, TOP), (A(82.14, -61.85), "g", None, TOP), (T1, "g", None, TOP), (T2, "g", G, None), (A(46.75, -42.392), "g", G, None),
        (A(46.75, -14.88), "r", None, None), (A(54.88, -14.88), "r", None, None), (A(54.88, -8.4), "r", None, None), (A(57.12, -8.4), "r", None, None), (A(57.12, -4.75), "c", None, None), (A(57.12, -1.34), "c", None, None),
        (A(53.75, -1.34), "r", None, None), ((-40.95, 35.68), "r", None, None), ((-40.95, 32.9), "r", None, None), ((-50.8, 32.9), "r", None, None), ((-50.8, 4.45), "c", None, None), ((-50.8, .9), "c", None, None),
        ((-47.25, .9), "r", None, None), ((-38.75, .9), "c", None, None), ((-35.2, .9), "c", None, None), ((-35.2, 4.45), "r", None, None), (A(-.325, -17.59), "r", None, None), (A(30.25, -17.59), "g", G, None),
        ((3.20, 10.27), "g", None, None), ((1.05, 10.27), "g", None, None), ((1.05, 4.32), "d", None, None)]
#        eaves with a red band, outer lip of the gutter, counter-clockwise
RUNS = [[(28.42, 2.95), (28.42, -.73), (59.12, -.73), (59.12, 10.30), (56.20, 10.30)],
        [(53.88, 19.43), (18.84, 19.43), A(48.27, -16.4), A(56.1, -16.4), A(56.1, -9.9), A(58.4, -9.9), A(58.4, -.07), A(-.18, -.07), (-42.43, 34.38), (-52.26, 34.38), (-52.26, -.55), (-33.8, -.55), (-33.8, 19.42), A(25.6, -19.07)],
        [A(28.8, -18.2), (.92, 11.75), (-.39, 11.75), (-.39, -.73), (24.92, -.73), (24.92, 2.95)]]
EAVES = [(28.42, 2.38)] + RUNS[0][1:] + [TE, TS, T2, (53.88, 18.34)] + RUNS[1] + [A(28.8, -19.07)] + RUNS[2][1:5] + [(24.92, 2.38)]
TOWER = [TS, T0, T1, A(78.12, -56.91)]


# ------------------------------------------------------------------------------------------------------------------------ fronts
def road(b, w):
    """North Decatur Road and the south-west end: measured."""
    d = Front(b, w, lambda c: (c, .76)); d.w3(1.36, 3.41, "lo", tall=(2, 3), short=(1, 4)); d.channel((4.32, 4.54)); d.w2(6.60, 8.49, 15.48, 18.73, floors=UP); d.pipe(9.70, low=PL); d.bay(10.63, 14.12, (11.22, 13.28, "lo"), 12.30, floors=(1, 4))
    d.w1(21.91, floors=UP); d.vents(1.75, 1, UP); d.vents(5.60, 3, UP); d.vents(13.62, 1, (1, 2, 3), bay=True, zs=(0, 26.40, 29.68, 33.0)); d.vents(14.15, 3, (4,)); d.vents(18.6, 3, (2, 3)); d.vents(17.2, 3, (1, 4)); d.vents(23.1, 1, UP)
    v = b.walls([(1.05, .764), (23.78, .764)], G + .02, None, STONE, closed=False, shadow=False, name="road", below=1.5, uvk=STONES); g = Front(b, v, lambda c: (c, .764)); w[0].course = w[1].course = w[5].course = True   # the ground floor is a wall of its own: windows stand under the seams of the zones above
    for c in (4.08, 8.0, 12.9, 16.6, 19.0, 21.58): framed(g, c)
    n = Front(b, w, lambda c: (c, .76)); n.w1(31.62, 36.45, 48.25, floors=UP); n.w2(40.24, 52.40, floors=UP); n.bay(42.20, 45.92, (42.90, 44.95, "hi"), 44.08, floors=(1, 4)); n.pipe(46.48, low=PL); n.channel((53.70, 54.0)); n.w3(55.03, 57.08, "hi", tall=(2, 3), short=(1, 4))
    n.vents(34.1, 3, UP); n.vents(38.6, 2, UP); n.vents(42.55, 1, (1, 2, 3), bay=True, zs=(0, 26.40, 29.68, 33.0)); n.vents(50.6, 3, UP); n.vents(54.6, 1, UP); w[5].canopy = (15.86, 23.76); v = b.walls([(30.24, .764), (48.9, .764)], G + .02, None, STONE, closed=False, shadow=False, name="road2", below=.9, uvk=STONES); framed(Front(b, v, lambda c: (c, .764)), 42.40, 5.0, 4.49, (19.44, 21.93), div=(-1.66, 0, 1.66), bar=.76)
    k = Front(b, w, lambda c: (c, 2.38)); k.w1(26.85, floors=UP); k.pipe(24.5, low=23.5, top=False, ground=23.5); k.pipe(29.5, low=23.5, top=False, ground=23.5); k.vents(28.55, 2, UP)
    e = Front(b, w, lambda c: (57.6, c)); e.w3(1.20, 3.25, "lo", tall=(2, 3), short=(1, 4)); e.channel((4.06, 4.37)); e.rule(4.37, 8.57, 25.85, 29.2, 32.55)
    with e.at(5.98)[0].on(e.at(5.98)[1], 31.98, lod=FINE) as p: p.letters("EMORY", .42, "metal_panel_dark", width=1.74, raised=.05)
    s = Front(b, w, lambda c: (1.05, c), up=-1); s.w3(1.17, 3.22, "lo", tall=(2, 3), short=(1, 4)); s.channel((4.32, 4.56)); s.slots(9.24, ((24.26, 25.83), (26.78, 29.2), (30.10, 32.54), (33.48, 35.88))); s.rule(4.56, 7.60, 25.85, 29.2, 32.55); s.uprights(7.62); framed(s, 2.60)
    return [d, n, k, e, s]


def tower(b, w):
    """Stair and corner rooms at the north-east end, a storey higher than the rest; its cream ground floor sits back a hand's breadth behind the granite and the stone course."""
    rows = ((24.22, 1.56, None), (26.78, 2.35, .77), (30.04, 2.40, .80), (34.29, 1.53, None), (36.53, 2.45, .77)); F = []
    for c, side, line in ((-62.92, "lo", lambda c: A(82.14, c)), (80.60, "hi", lambda c: A(c, -64.63))):
        f = Front(b, w, line); F.append(f); q, u = f.at(c); lo, hi = (.02, u - 1.02) if side == "lo" else (u + 1.02, q.L - .02)
        for z, h, bar in rows:
            f.put(window("W3", h, bar), c, z, side == "hi", use="lobby")
            if z != 34.29:
                with q.on(0, 0, lod=FINE) as p: p.box(lo, hi, -.07, 0, z - .10, z, TRIM, skip="B" + ("R" if side == "lo" else "L"), tint=TT)   # the sills run on to the corner
    n = Front(b, w, lambda c: A(82.14, c)); g = n.at(-59.0)[0]; F += [n]; n.uprights(-58.12, z=((BELT[1], LOW[0]), (LOW[1], BAND[0]), (BAND[1], TOP)))
    f = F[0].at(-62.9)[0]
    for q, a, c in ((f, 2.72, f.L), (g, 0, g.L - 1.21)):
        with q.on(0, 0, lod=FINE) as p: [seam(p, a, z - .008, c, z + .008) for z in (25.85, 29.2, 38.93)]
    m = Front(b, w, lambda c: A(c, -56.91), up=-1); F += [m]; m.uprights(79.62, z=((BELT[1], LOW[0]), (LOW[1], BAND[0]), (BAND[1], TOP)))
    m.put(Door(1.11, 2.26, leaves=1, leaf=Leaf("g", (), stile=.13, kick=.27, hmat="aluminium"), mat=FRAME, depth=.12, use="stair"), 80.52, 18.05); f, u = m.at(79.44)
    with f.on(u, 21.14, lod=FINE) as p: p.box(-.12, .12, -.16, 0, 0, .19, IRON, skip="BD"); p.quad((-.11, -.01, 0), (.11, -.01, 0), (.11, -.15, 0), (-.11, -.15, 0), "lamp_glow"); p.mark("light", 0, -.2, -.05, light="pack")   # small black lamp beside the door (_j08)
    for q in (*w.facing(ROT, 5), *w.facing(ROT + 90, 5), *w.facing(ROT - 90, 5)):
        if q.z1 > 40:
            with q.on(0, 0, lod=FINE) as p: seam(p, 0, 37.312, q.L, 37.328)
    # ground floor
    r = [A(80.12, -64.53), A(82.04, -64.53), A(82.04, -61.85), A(82.14, -61.85)]; v = b.walls(r, G + .02, 16.9, CREAM, closed=False, shadow=False, name="towerfoot", tint=TC, uvk=STONES); s, e = v[0], v[1]; v[2].zone(0, 99, STONE, 128)
    e.put(window("W3", 2.40, .74), -62.92 + 64.53, 19.04, use="lobby"); s.put(Window(1.26, 2.40, Fixed(1, [.675], stile=0, muntin=.05), div_x=[.215], frame=.05, mullion=.11, mat=FRAME, depth=.10, use="lobby", sill=dict(h=.10, out=.05, ext=.02, mat=TRIM)), 80.88 - 80.12, 19.04)
    b.poly([(*q, G) for q in (A(80.0, -64.63), A(80.0, -64.53), A(82.04, -64.53), A(82.04, -61.85), A(82.14, -61.85), T0)], CAST, tint=128, lod=MID)
    foot = [A(80.12, -64.63), T0, A(82.14, -61.85)]; b.walls(foot, 18.9, 16.88, STONE, closed=False, shadow=False, name="towerbase", uvk=STONES); b.sweep(foot, Profile(0, 0).to(.05, 0).to(.05, .09).to(-.11, .10), TRIM, z=18.90, tint=TT, lod=MID, min_out=(0, 0, 0))
    # the canopy drains into a white head and a pipe at the corner
    with b.at(*A(0, -64.63), 0, rot=ROT) as p:
        p.box(80.72, 81.04, -.36, -.02, 23.18, 23.50, FRAME, tint=TW, lod=MID); p.box(80.79, 80.97, -.27, -.09, 22.86, 23.18, FRAME, skip="T", tint=TW, lod=FINE); p.box(80.97, 81.73, -.20, -.08, 22.86, 22.98, FRAME, skip="L", tint=TW, lod=FINE); p.box(81.55, 81.73, -.20, -.08, 17.4, 22.86, FRAME, skip="TD", tint=TW, lod=MID)
    return F


def granite(b, w):
    """Granite ground floors of the two courts: walls of their own before the stucco, under one course and belt of cream cast stone. Returns the wall of the north-east and that of the south-west court."""
    ne = off([T2, A(46.75, -42.392), A(46.75, -14.88)], PROUD); ne[0] = (52.95, 17.70 + PROUD); sw = np.vstack([off([A(30.25, -17.59), (3.20, 10.27)], PROUD), [(3.20, 10.27)]]); out = []
    for i in (16, 17, 35): w[i].proud = True
    for r, name in ((ne, "court-ne"), (sw, "court-sw")):
        v = b.walls(r, G + .02, 17.55 if name == "court-ne" else 18.3, STONE, closed=False, shadow=False, thrift=True, name=name, tint=128, uvk=STONES); out.append(v)   # beside the tower door the ground lies at 18.02
        for l, q in ((0, Profile(-.02, 0).to(.03, 0).to(.03, .378).to(.050, .378).to(.062, .408).to(.062, .498).to(-PROUD, .538)), (1, Profile(.02, 0).to(.062, .498).to(-PROUD, .538))): b.sweep(r, q, CAST, z=G + .012, tint=138, lod=(l,), tol=(0, 0, 0), min_out=(0, 0, 0))
        for f in v:
            if f.L > 2:
                n = int(round(f.L / 1.25))
                with f.on(0, 0, y=-.034, lod=FINE) as p: [seam(p, f.L * i / n - .006, G + .06, f.L * i / n + .006, BELT[0] - .01, 60) for i in range(1, n)]
    return out


def courts(b, w, v):
    """The two courts. North-east: measured on _n15, _t1, _a10; south-west: on _j09, _v4. v: the granite ground floors."""
    q = Front(b, w, lambda c: (c, 17.7), up=-1); q.w2(51.03, 41.07, 28.30, 18.62, floors=UP); q.w1(47.80, 37.08, 25.17, 21.73, floors=UP); q.bay(42.42, 46.12, (43.12, 45.17, "hi"), 44.33, floors=(1, 4)); q.bay(29.89, 33.25, (30.84, 32.92, "lo"), 32.09, floors=(1, 4)); q.pipe(39.65, low=PL, jog=PROUD); q.pipe(23.32, low=PL, jog=PROUD)
    z = (0, 26.38, 29.71, 33.06, 36.63); q.exact = True                                       # vents and joints: _j08
    for c, k, d in ((51.08, 3, .33), (41.10, 3, .25), (38.76, 3, .29), (28.24, 3, .29), (18.65, 3, .28), (46.53, 1, 0), (35.26, 1, 0), (34.01, 1, 0)): q.vents(c, k, UP, d, zs=z)
    q.vents(23.80, 1, (1, 2, 3), zs=z); q.vents(22.94, 1, (1, 2, 3), zs=z); q.vents(45.68, 1, (4,), zs=z); q.vents(30.58, 3, (4,), .29, zs=z); q.vents(44.81, 1, (1, 2, 3), bay=True, zs=z); q.vents(31.37, 3, (1, 2, 3), .29, bay=True, zs=z)
    q.uprights(49.33, 34.92, 26.53); q.uprights(46.07, 42.5, 33.29, 31.16, 29.91, z=((BAND[1], SOF),))
    q0 = Front(b, v[0], lambda c: (c, 17.7 + PROUD), up=-1); framed(q0, 50.11, 2.13, 1.57, (19.66, 22.04), 18.70); framed(q0, 21.58, 1.55, 1.05, (19.62, 22.0), "sill"); framed(q0, 19.05, 1.30, .85, (19.62, 22.0), "sill")
    for c0, c1 in ((40.45, 44.73), (31.67, 35.93)):                                             # glazed roll-up doors of the common room (photographed open)
        f, u = q0.at((c0 + c1) / 2); W = c1 - c0; f.put(Curtain(W - .44, 2.98, cols=4, rows=[.2, .4, .6, .8], cap=(.06, .05), hcap=(.08, .05), mat=FRAME, glass="glass_curtain", depth=.22, reveal=FRAME, use="lobby"), u, 19.02)
        with f.on(u, 0) as p:
            p.box(-W / 2, W / 2, -.02, 0, 22.0, G, CAST, skip="BT", tint=136, lod=MID); [p.box(s * W / 2, s * (W / 2 - .22), -.02, 0, 18.4, 22.0, FRAME, skip="BTD", tint=TW, lod=MID) for s in (-1, 1)]; [seam(p, x * W / 4 - .006, 22.04, x * W / 4 + .006, G - .01, 60, -.024) for x in (-1, 0, 1)]
    # middle wing, north-east: two glazed bays, one beside the open passage
    m = Front(b, w, lambda c: A(46.75, c)); m.w2(-40.32, -33.85, -30.65, -24.27, floors=UP); m.w1(-27.42, -20.33, -15.97, floors=UP); m.bay(-38.92, -35.25, (-38.0, -35.94, "lo"), -37.03, floors=(1, 4)); m.pipe(-39.65, low=PL, jog=PROUD); m.pipe(-28.65, low=PL, jog=PROUD)
    [m.vents(c, 1, k, zs=z) for c, k in ((-29.6, UP), (-34.65, UP), (-25.4, UP), (-18.65, UP), (-39.41, UP), (-38.95, (4,)), (-38.38, (4,)))]; m.vents(-37.69, 1, (1, 2, 3), bay=True, zs=z); m.uprights(-32.15)      # those south of -28 stand behind a tree on every photograph: guessed
    m0 = Front(b, v[0], lambda c: A(46.75 + PROUD, c)); shop(m0, -38.75, -35.9, (1.40,)); shop(m0, -34.70, -29.65, (1.05, 2.40, 3.75)); shop(m0, -28.55, -24.75, (.95, 2.45))
    # middle wing, south-west
    s = Front(b, w, lambda c: A(30.25, c), up=-1); s.w1(-20.44, -27.62, -37.28, floors=UP); s.w2(-24.43, -30.88, -34.03, -40.46, floors=UP); s.pipe(-29.25, low=PL, jog=PROUD); s.pipe(-39.18, low=PL, jog=PROUD); s.vents(-22.45, 3, UP); s.vents(-25.8, 1, UP); s.vents(-32.46, 3, UP); s.vents(-35.45, 1, UP); s.vents(-38.6, 1, UP)
    leaf = Leaf("g", (), stile=.10, kick=.24, hmat="aluminium"); s0 = Front(b, v[1], lambda c: A(30.25 - PROUD, c), up=-1); shop(s0, -34.50, -29.86, (1.47, 2.395, 3.32, 3.92), z=(FLOOR, 22.0), rows=(21.43,), depth=.45, doors={1: leaf, 2: leaf}, sill=False); shop(s0, -38.34, -35.97, (1.33,), z=(20.44, 22.0), depth=.45); framed(s0, -40.52, 1.40, .95)
    # north-west wing towards the south-west court: windows on all five floors
    k = Front(b, w, lambda c: A(c, -17.59)); k.w1(1.78, 6.47, 20.0, 23.38); k.bay(8.50, 12.20, (9.58, 11.63, "lo"), 10.52); k.w2(13.38, 17.08, 26.30); k.pipe(4.05); k.pipe(24.95)
    k.vents(.10, 1, UP); k.vents(3.35, 2); k.vents(8.05, 1); k.vents(10.05, 1, (2, 3), bay=True); k.vents(13.45, 3); k.vents(16.95, 3); k.vents(21.75, 2); k.vents(27.3, 2)
    # its south-east front towards the north-east court is blank
    n = Front(b, w, lambda c: A(c, -14.88)); n.pipe(48.70); n.uprights(50.6, 52.75)
    h = Front(b, w, lambda c: A(54.88, c)); h.w1(-12.05); h.slot(-9.1, 1.0, caps=(23.08, 26.42, 29.72, 33.04, 36.38)); h.vents(-10.28, 1, UP, zs=z)       # _j08, as the next front
    j = Front(b, w, lambda c: A(57.12, c)); j.w3(-3.76, -1.71, "hi", tall=(1, 2, 3), short=(0, 4)); j.channel((-4.95, -4.75)); j.vents(-6.55, 1, UP, zs=z); j.vents(-4.28, 1, (0, 1, 2, 3), zs=(23.05, 26.35, *z[2:])); j.uprights(-7.33); j.rule(-7.33, -4.95, 25.85, 29.2, 32.5)
    return [q, m, s, k, n, h, j]


def back(b, w):
    """North-west front and the west leg: read off aerials, the leg's front to the court measured as far as it is seen."""
    a = Front(b, w, lambda c: A(c, -1.34), up=-1); a.w3(54.2, 56.25, "hi", tall=(1, 2, 3), short=(0, 4)); a.channel((53.55, 53.75)); a.w1(52.35, 35.6, 30.8, 20.0, 6.47, 1.78); a.w2(49.27, 46.1, 39.7, 26.5, 17.15, 13.4)
    a.bay(41.1, 44.65, (42.0, 44.05, "lo"), 43.15); a.bay(21.9, 25.45, (22.75, 24.8, "lo"), 23.9); a.bay(8.6, 12.2, (9.58, 11.63, "lo"), 10.52); a.pipe(50.6); a.pipe(33.2); a.pipe(15.3)
    for c in (47.7, 37.7, 28.4, 18.5, 4.1): a.vents(c, 2)
    r = Front(b, w, lambda c: (c, .9)); r.w3(-50.45, -48.4, "lo", tall=(1, 2, 3), short=(0, 4)); r.w3(-37.6, -35.55, "hi", tall=(1, 2, 3), short=(0, 4)); r.channel((-47.25, -47.0)); r.channel((-39.0, -38.75)); r.slot(-43.0); r.vents(-45.4, 3); r.vents(-40.6, 3)
    e = Front(b, w, lambda c: (-35.2, c)); e.w3(1.37, 3.42, "lo", tall=(1, 2, 3), short=(0, 4)); e.channel((4.45, 4.70)); e.w1(7.3, 14.3); e.w2(11.2, 17.6); e.pipe(9.6); e.vents(9.1, 2); e.vents(12.6, 2); e.vents(16.2, 1)
    s = Front(b, w, lambda c: (-50.8, c), up=-1); s.w3(1.37, 3.42, "lo", tall=(1, 2, 3), short=(0, 4)); s.channel((4.45, 4.70)); s.w1(7.75, 18.45, 27.8); s.w2(15.35, 21.6, 24.65, 30.85); s.slots(11.7); s.pipe(13.4); s.vents(9.8, 2); s.vents(23.0, 2); s.vents(29.3, 2)
    n = Front(b, w, lambda c: (c, 32.9), up=-1, far=False); n.w1(-48.4, -43.4); n.w2(-45.9)
    return [a, r, e, s, n]


# ------------------------------------------------------------------------------------------------------------------------ ground floor
def entrance(b):
    """Main entrance from North Decatur Road: storefront between granite cheeks under a flat canopy."""
    v = b.walls([(23.78, .76), (24.44, .76), (24.44, 1.65), (28.54, 1.65), (28.54, .76), (30.24, .76)], 23.3, 18.6, STONE, closed=False, shadow=False, name="entrance", uvk=STONES); s = v[2]; leaf = Leaf("g", (), stile=.12, kick=.30, hmat="aluminium"); W = 4.06
    s.zone(22.08, 99, CAST, 134); s.put(Curtain(W, 3.03, cols=[1.24 / W, 3.12 / W], rows=[2.54 / 3.03], cap=(.09, .10), mat=FRAME, glass="glass_curtain", doors={1: pair(leaf)}, use="lobby"), s.L / 2, LOBBY)
    with s.on(0, 0) as p:
        for x in (1.05, 2.10, 3.10): seam(p, x - .006, 22.10, x + .006, 22.81, 60)
        p.box(0, s.L, -.05, 0, 22.03, 22.08, FRAME, skip="BLR", tint=TW - 20, lod=FINE)
    slab_canopy(b, [(23.5, -.20), (30.55, -.20), (30.55, .76), (30.24, .76), (30.24, 2.38), (23.78, 2.38), (23.78, .76), (23.5, .76)], 22.82, 23.57, lamps=((25.8, .57), (27.7, .60)), joints=2.35, edges=(7, 0, 1))
    with b.at(29.95, .76, 0) as p:                                                             # downpipe under the canopy, with a shoe
        p.box(-.085, .085, -.13, -.01, 19.62, 22.82, FRAME, skip="TBD", tint=TW, lod=MID); p.box(-.09, .09, -.34, -.16, 19.06, 19.40, FRAME, skip="D", tint=TW, lod=MID)
        p.quad((-.09, -.34, 19.40), (.09, -.34, 19.40), (.085, -.13, 19.66), (-.085, -.13, 19.66), FRAME, tint=TW)
        for x in (-.09, .09): t = [(x, -.34, 19.40), (x, -.13, 19.66), (x, 0, 19.66), (x, 0, 19.40)]; p.poly(t if x < 0 else t[::-1], FRAME, tint=TW, lod=FINE)
    floor = [(24.0, -.6), (29.4, -.6), (29.4, .76), (28.54, .76), (28.54, 1.65), (24.44, 1.65), (24.44, .76), (24.0, .76)]; plate(b, floor, LOBBY, "paver_herring")


def plate(b, ring, z, mat, drop=.5):
    """Paved floor with its edge, also to walk on."""
    r = np.asarray(ring, float); b.poly(np.c_[r, np.full(len(r), z)], mat, lod=MID); b.collide(np.c_[r, np.full(len(r), z)], earcut2([r], np.zeros(len(r))))
    b.sweep(r, Profile(0, -drop).to(0, 0), mat, z=z, closed=True, caps=False, lod=MID, min_out=(0, 0, 0))


def lobby(b):
    """Glazed corner of the common room at the north-east end, with a cream canopy round it."""
    v = b.walls([(48.9, .76), (57.6, .76), (57.6, 11.67)], 22.92, 17.0, CAST, closed=False, shadow=False, name="lobby", tint=134, uvk=STONES); r, e = v[0], v[1]; v.zone(-99, 18.90, STONE, 128); z0, z1, tr = 18.96, 21.92, 21.40
    X = (49.94, 51.06, 52.39, 53.77, 55.11, 56.32); Y = (1.53, 2.62, 3.71, 4.83, 6.10, 7.36, 8.55, 9.80, 11.08)
    for f, c0, cs in ((r, 48.9, X), (e, .76, Y)):
        W = f.L - (.04 if f is r else .62); f.put(Curtain(W, z1 - z0, cols=[(x - c0 - .02) / W for x in cs if x - c0 - .02 < W - .1], rows=[(tr - z0) / (z1 - z0)], cap=(.07, .11), mat=FRAME, glass="glass_curtain", use="lobby"), .02 + W / 2, z0)
        with f.on(0, 0) as p: [seam(p, x - c0 - .006, z1 + .05, x - c0 + .006, 22.88, 60) for x in cs]
    b.box(57.53, 57.67, .69, .83, z0, z1, FRAME, skip="TD", tint=TW, lod=MID)                  # corner post
    b.sweep([(48.9, .76), (57.6, .76), (57.6, 11.55)], Profile(0, 0).to(.09, 0).to(.09, .08).to(0, .09), TRIM, z=18.88, tint=TT, lod=MID, min_out=(0, 0, 0))
    slab_canopy(b, [(46.1, -.04), (58.2, -.04), (58.2, 11.81), TE, (56.2, 8.57), (57.6, 8.57), (57.6, .76), (46.1, .76)], 22.90, 23.66, lamps=((50.5, .36), (53.1, .36), (55.7, .36), (57.9, 3.2), (57.9, 6.0), (57.9, 8.8)), joints=1.95, edges=(7, 0, 1))


def passage(b, v):
    """Open way through the middle wing, from the terrace to the brick court: brick floor, granite walls, grey columns under a grey beam, the door to the flats and one to the common room."""
    low, top = 18.4, G; ne = Front(b, v[0], lambda c: A(46.75 + PROUD, c)); sw = Front(b, v[1], lambda c: A(30.25 - PROUD, c), up=-1)
    for F, a, c in ((ne, -24.62, -17.40), (sw, -28.46, -17.65)): f, u = F.at((a + c) / 2); z = f.z0; f.put(Void(abs(c - a), top - z, depth=.30 + PROUD, reveal=STONE), u, z)
    n = b.walls([A(30.55, -17.65), A(46.45, -17.40)], top, low, STONE, closed=False, shadow=False, name="passage-nw", uvk=STONES); g = n[0]; q = b.walls([A(46.45, -24.62), A(38.0, -24.62), A(38.0, -28.46), A(30.55, -28.46)], top, low, STONE, closed=False, shadow=False, name="passage-se", uvk=STONES)
    leaf = Leaf("g", (), stile=.10, kick=.24, hmat="aluminium"); g.put(Door(1.62, 2.42, leaves=2, leaf=leaf, mat=FRAME, depth=.12, use="lobby"), g.u_of(*A(43.28, -17.45)), FLOOR); g.put(Window(1.02, 2.46, Fixed(2, 1, stile=.03, muntin=.05), frame=.07, mat=FRAME, depth=.12, use="lobby", sill=dict(h=.09, out=.05, ext=.05, mat=TRIM)), g.u_of(*A(33.42, -17.6)), 19.70)
    q[0].put(Curtain(5.2, 2.75, cols=[.26, .44, .62], rows=[.86], cap=(.07, .08), mat=FRAME, glass="glass_curtain", doors={1: leaf, 2: leaf}, use="lobby"), 4.2, FLOOR); q[2].put(Curtain(4.4, 2.25, cols=3, rows=1, cap=(.07, .08), mat=FRAME, glass="glass_curtain", use="lobby"), 3.6, 19.75)
    ring = [A(30.55, -28.46), A(38.0, -28.46), A(38.0, -24.62), A(46.45, -24.62), A(46.45, -17.40), A(30.55, -17.65)]; b.poly([(*p, top) for p in ring[::-1]], "stucco_taupe", tint=150)   # between the heads of the two openings
    floor = [A(29.9, -28.46), A(38.0, -28.46), A(38.0, -24.62), A(47.1, -24.62), A(47.1, -17.40), A(29.9, -17.65)]; plate(b, floor, FLOOR, "paver_herring"); b.pit(floor, FLOOR - .05, open=False)
    with b.at(*A(0, 0), 0, rot=ROT) as p:
        for x0, x1, y0, y1 in ((46.13, 46.73, -21.15, -20.50), (30.28, 30.80, -20.93, -20.32)): p.box(x0, x1, y0, y1, low, 22.45, GREY, skip="TD", tint=TG + 14, collide=True, lod=MID)
        for x0, y0, y1 in ((46.13, -24.62, -17.42), (30.28, -28.46, -17.66)): p.box(x0 + .04, x0 + .50, y0, y1, 22.45, top, GREY, skip="TFB", tint=TG + 14, lod=MID)
        for x in (33.5, 38.2, 42.9):
            for y in (-19.4, -22.6): p.box(x - .10, x + .10, y - .10, y + .10, top - .012, top + .01, "lamp_glow", skip="T", lod=FINE); p.mark("light", x, y, top - .03, d=(0, 0, -1), light="spot")


# ------------------------------------------------------------------------------------------------------------------------ roof
def roof(b, w):
    up = b.walls([T2, TS, TE], TOP, DECKZ - .5, GREY, closed=False, shadow=False, collide=False, name="tower", tint=TG)
    b.sweep(TOWER, Profile(0, 0).to(.05, 0).to(.05, .13).to(.11, .15).to(.11, .32).to(-.30, .32).to(-.30, 0), TRIM, z=TOP, closed=True, tint=TT, lod=MID, tol=(0, .02, .1), min_out=(0, 0, 0)); b.sweep(TOWER, Profile(.05, 0).to(.05, .32), TRIM, z=TOP, closed=True, tint=TT, lod=(2,), min_out=(0, 0, 0)); b.poly([(*p, TOP + .1) for p in TOWER], DECK, tint=TD)
    P = [r[0] for r in RING]; soffit(b, EAVES, P, SOF, RUNS); bands(b, RUNS, EAVE, ends=((0, 0), (1, 0), (1, 1), (2, 0), (2, 1)), short=(0,), sof=SOF); deck(b, EAVES, RUNS + [[A(25.6, -19.07), A(28.8, -19.07), A(28.8, -18.2)]], DECKZ)
    c0, c1, c2 = A(25.6, -18.94), A(28.93, -18.94), A(28.93, -18.2); b.sweep([A(25.6, -19.07), A(28.8, -19.07), A(28.8, -18.2)], Profile(-GUT - .02, .23).to(-GUT - .02, 0).to(-.03, 0).to(0, .03).to(0, .26).to(-.02, .29).to(-GUT - .02, .29), FRAME, z=EAVE - .29, tint=TW, min_out=(0, 0, 0))      # inner corner of the south-west court: gutter without a red band
    b.sweep([c0, c1, c2], Profile(0, 0).to(0, DECKZ - EAVE), TRIM, z=EAVE, caps=False, tint=TT, lod=MID, min_out=(0, 0, 0)); b.poly([(*q, DECKZ - .001) for q in (c0, c1, A(28.93, -16.4), A(25.6, -16.4))], DECK, tint=TD)
    parapet(b, [(22.0, 2.38), (31.4, 2.38)], 38.52, DECKZ, thick=.40, face=SOF); parapet(b, [(56.2, 10.30), TE], 38.62, DECKZ, thick=.30)
    with b.at(*A(0, 0), 0, rot=ROT) as p:                                                      # two white housings over the inner corner (aerials of 2024 and 2025)
        for x0, x1, y0, y1, z in ((26.85, 35.6, -18.8, -14.6, 39.95), (38.7, 41.8, -17.6, -10.5, 39.0)): p.box(x0, x1, y0, y1, DECKZ - .02, z, TRIM, skip="D", tint=TT, top=DECK)
    # heat pumps, one for every flat, in rows, and the hoods of their lines: read off the oblique aerials of June 2024 (+-.3 m), the nadir one of October 2025 shows the same rows
    for q in PUMPS: units(b, q[0], q[1], q[2] if len(q) > 2 else 1.3, DECKZ)
    for q in PUMPS_A: units(b, A(*q[0]), A(*q[1]), q[2] if len(q) > 2 else 1.3, DECKZ, rot0=ROT)
    rows = [q[:2] for q in PUMPS] + [(A(*q[0]), A(*q[1])) for q in PUMPS_A]; curbs(b, HOODS, DECKZ, rows); curbs(b, [(*A(*q), ROT) for q in HOODS_A], DECKZ, rows)


PUMPS = (((6.4, 6.9), (24.9, 6.9)), ((6.0, 5.7), (6.0, 5.7)), ((27.9, 7.0), (52.9, 7.0)), ((26.5, 4.8), (26.5, 4.8)), ((20.4, 12.0), (50.6, 12.0)), ((-45.55, 4.3), (-45.55, 8.9), 1.1), ((-46.7, 4.2), (-46.7, 4.2)), ((-43.65, 10.1), (-43.65, 15.1), 1.0), ((-40.6, 4.4), (-40.6, 23.2)),
         ((-47.8, 17.9), (-47.8, 19.1), 1.2), ((-46.2, 17.1), (-46.2, 19.6), 1.2), ((-47.75, 22.6), (-47.75, 24.0)), ((-45.95, 23.3), (-45.95, 24.5), 1.2), ((-43.4, 6.8), (-43.4, 6.8)))
PUMPS_A = (((-1.9, -12.38), (31.0, -12.38)), ((1.8, -6.05), (8.3, -6.05)), ((9.7, -6.85), (11.0, -6.85)), ((9.7, -5.6), (11.0, -5.6)), ((13.1, -6.68), (52.2, -6.68)), ((7.8, -8.73), (13.6, -8.73), 1.17), ((45.0, -12.28), (48.8, -12.28)), ((43.4, -10.22), (49.4, -10.22), 1.2), ((50.6, -9.5), (50.6, -9.5)),
           ((36.9, -38.2), (36.9, -34.5), 1.23), ((35.6, -38.0), (35.6, -36.6)), ((35.2, -41.2), (36.4, -41.2), 1.2), ((37.0, -29.2), (37.0, -21.2)), ((35.3, -20.1), (37.5, -20.1), 1.1), ((42.3, -39.5), (42.3, -35.5)), ((42.3, -31.1), (42.3, -21.8)))
HOODS = ((14.5, 5.6), (20.4, 5.4), (19.3, 13.7), (26.3, 8.3), (32.6, 8.5), (36.3, 8.5), (47.1, 8.4), (41.4, 13.9), (26.4, 13.9), (25.0, 5.6), (-43.9, 3.7), (-45.5, 21.1), (-45.6, 26.1), (-43.2, 29.0), (-39.7, 29.6), (-39.3, 17.3), (-35.3, 27.2), (-36.6, 30.2), (-30.4, 29.6), (-42.6, 5.7))
HOODS_A = ((2.5, -11.35), (7.9, -11.3), (13.2, -13.7), (19.1, -13.8), (25.9, -13.7), (2.6, -8.4), (-.3, -7.5), (12.9, -5.4), (18.7, -5.4), (25.7, -5.5), (31.1, -8.9), (36.0, -8.9), (45.0, -5.5), (51.8, -5.2), (50.8, -8.4), (39.8, -18.7))


# ------------------------------------------------------------------------------------------------------------------------ the two courts
#        centre line of the wall between the terrace and the lawn, campus metres from east to west: joint solution of four photographs (_a10, _n15, _c02, _t1) with the lamp posts, +-0.1 to 0.15 m
TERR = [(806.73, 144.19), (805.2, 143.42), (803.45, 142.5), (801.75, 141.6), (800.05, 140.68), (798.36, 139.82), (796.58, 139.02), (794.6, 138.38), (792.7, 137.86), (791.2, 137.55), (789.73, 137.46), (788.54, 137.44), (787.32, 137.47), (786.04, 137.56), (784.8, 137.7), (783.53, 137.89), (782.38, 138.15),
        (781.15, 138.49), (779.75, 138.94), (777.98, 139.62), (776.17, 140.34), (774.4, 141.14), (772.73, 142.06), (771.18, 143.18), (769.7, 144.43), (768.32, 145.8), (766.94, 147.21), (765.57, 148.6), (764.19, 150.01), (762.81, 151.42), (761.44, 152.83), (760.07, 154.24)]
STEPS = [(806.73, 144.19), (799.18, 140.21), (789.8, 137.46), (781.15, 138.48), (774.04, 141.33), (764.02, 150.18), (760.07, 154.24)]        # where its level changes ...
CAPZ = [(18.67, 0), (18.98, 1), (19.29, 1), (19.435, 1), (19.58, 1), (19.30, 0)]                                                  # ... and top of its cap between them, with a rail (1) or without
RAMPW = [(804.80, 139.09), (803.04, 138.14), (801.89, 137.56), (800.88, 137.03), (799.65, 136.52), (798.59, 136.10), (797.51, 135.74), (795.24, 135.15), (792.94, 134.71), (791.2, 134.54)]     # wall between the ramp and the ground in front of the common room (posts of its rail on _a10)
RAMPX = [(791.03, 136.07), (792.83, 136.27), (794.29, 136.56), (795.73, 136.96), (797.14, 137.45), (798.53, 138.0), (799.89, 138.6), (801.24, 139.24), (802.58, 139.92), (803.9, 140.62), (805.2, 141.34), (806.5, 142.07), (807.79, 142.82), (809.07, 143.57), (810.34, 144.32), (811.2, 144.82)]       # middle line of the ramp ...
RAMPZ = ((-1, 18.89), (0, 18.89), (.6, 18.88), (1.3, 18.84), (3, 18.705), (5, 18.555), (7, 18.385), (8.5, 18.27), (9.3, 18.23), (10.3, 18.205), (12.1, 18.165), (13.5, 18.09), (15.4, 17.995), (18, 17.92), (20, 17.87), (22, 17.82))      # ... and its height along that line, from the foot of both walls and of both handrails (_a10, _c02)
PLANTER = [(762.15, 98.89), (761.76, 100.28), (761.23, 101.56), (760.57, 102.74), (759.82, 103.86), (759.0, 104.98), (758.11, 106.18), (757.02, 107.48), (755.64, 108.78), (753.9, 109.85), (751.86, 110.43), (749.74, 110.32), (747.79, 109.47), (746.24, 108.01), (745.21, 106.18), (744.66, 104.22),
           (744.49, 102.31), (744.6, 100.53), (744.93, 98.89), (745.46, 97.4), (746.17, 96.08), (747.03, 94.93), (747.96, 93.91), (748.89, 92.93), (749.85, 91.88), (750.93, 90.73), (752.25, 89.55), (753.9, 88.56), (755.81, 88.03), (757.81, 88.15), (759.62, 88.98), (761.03, 90.38), (761.95, 92.14), (762.4, 93.98), (762.51, 95.76), (762.4, 97.39)]  # outer edge of its cap (_j09, _n17, aerial)
SEAT = [(753.75, 76.57), (755.63, 78.22), (757.73, 80.02), (759.73, 81.72), (761.13, 82.82), (762.13, 83.66), (763.62, 84.76), (765.2, 85.86), (766.88, 86.9), (768.67, 87.88), (770.5, 88.66), (771.9, 89.08)]       # centre line of the seat wall
BED = [(16.32, 21.2), (17.17, 21.42), (18.01, 21.76), (19.42, 22.17), (20.85, 22.67), (21.68, 22.84), (22.2, 22.88), (22.99, 22.77), (23.49, 22.56), (23.91, 22.31), (24.19, 22.07), (24.6, 21.5), (24.9, 20.8), (25.05, 19.9), (25.05, 18.9), (24.95, 17.7)]      # planting bed in the corner, frame B (_t1; its east side is guessed)


def terrace(b):
    """North-east court: brick terrace held by a granite wall in six levels with a black rail, the concrete ramp between two walls down to the walk, the planting bed in the corner."""
    from scipy.interpolate import RBFInterpolator
    from shapely.geometry import LineString, Point, Polygon
    L = b.local; line = smooth(L(TERR), .8, .02); at = L(STEPS); foot, s, hw = 17.35, 0.0, .25; low = [foot] + [z - .03 for z, _ in CAPZ]
    for i, (z, rail) in enumerate(CAPZ):
        q = cut(line, at[i], at[i + 1]); last = i == len(CAPZ) - 1; s = low_wall(b, q, z, foot, thick=2 * hw, ends=(low[i] if i < 5 else None, CAPZ[5][0] - .03 if i == 4 else foot if last else None), s0=s, inside=i < 2)
        if rail: guard(b, q, z, inset=(.25 if i == 1 else .05, .10 if i == 4 else .05))
    r = smooth(L(RAMPW), .8, .02); f = np.array([L([(804.95, 136.18)])[0][0], 17.70]); d = (r[0] - f) / np.hypot(*(r[0] - f)); back = np.array([f, r[0] - d * .10]); low_wall(b, r, 18.97, foot, thick=2 * hw, ends=(foot, foot)); low_wall(b, back, 18.97, foot, thick=2 * hw, ends=(None, foot), s0=20.0)
    guard(b, r, 18.97, inset=(0, .22)); guard(b, np.array([f, r[0]]), 18.97, inset=(.06, 0), last=False)
    # brick: heights along the house, along the wall and at the doors (_t1, _n15), a smooth surface through them; it runs on to the glass of the bays
    K = [(*A(46.75, y), z) for y, z in ((-42.3, 19.23), (-38.4, 19.25), (-34.8, 19.243), (-29.0, 19.243), (-24.6, 19.24), (-17.4, 19.24))] + [(*A(x, -14.88), z) for x, z in ((47.5, 19.35), (50.2, 19.396), (54.7, 19.403))] + [(x, 17.7, z) for x, z in ((22.0, 19.17), (27.0, 19.07), (31.9, 19.005), (36.0, 19.005), (45.5, 18.98))]
    K += [(*L([(x, y)])[0], z) for x, y, z in ((771.12, 141.54, 19.46), (775.0, 140.52, 19.30), (777.05, 139.74, 19.23), (779.0, 139.05, 19.16), (781.1, 138.2, 19.08), (783.1, 137.7, 19.03), (784.9, 137.45, 18.97), (786.6, 137.25, 18.92), (788.4, 137.2, 18.89), (790.5, 137.25, 18.885), (791.05, 134.8, 18.895), (791.2, 134.2, 18.90), (795.0, 134.6, 18.93), (800.0, 136.4, 18.95), (804.4, 138.6, 18.955), (767.0, 146.6, 19.44), (764.6, 149.0, 19.31), (763.2, 150.5, 19.25), (761.5, 152.2, 19.235), (759.9, 153.8, 19.22), (759.6, 152.4, 19.24))]
    K = np.array(K); g = RBFInterpolator(K[:, :2], K[:, 2], smoothing=.6, kernel="thin_plate_spline"); inner = off(line, -hw); i0 = int(np.hypot(*(inner - L([(790.95, 137.28)])[0]).T).argmin()); south = off(r, -hw); top = L([(791.08, 134.80)])[0]
    north = off(r, hw); ring = np.vstack([[f], [r[0]], south[1:], north[-1:], [top], inner[i0:], [A(57.12, -8.4), A(54.88, -8.4), A(54.88, -14.88), A(46.75, -14.88), A(46.75, -24.68), A(46.16, -24.72), A(46.16, -38.78), A(46.75, -38.82), A(46.75, -42.392)]]); G = Polygon(ring).buffer(0); c = smooth(BED, .5, .01); bed = Polygon([*c, (17.94, 17.70)]).buffer(0); edge = LineString(c).buffer(.33, cap_style="flat")
    q = G.difference(bed.union(edge)); q = max(getattr(q, "geoms", [q]), key=lambda o: o.area); paved(b, np.array(q.exterior.coords)[:-1][::1 if q.exterior.is_ccw else -1], g, "paver_herring")
    h = off(c, -.33); s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
    for l, k in ((0, slice(None)), (1, slice(None, None, 4))):                                 # its border: one row of bricks laid across
        e0, e1 = c[k], h[k]; b.grid(np.stack([np.c_[e0, g(e0)], np.c_[e1, g(e1)]], 1), "paver_brick", np.dstack([np.tile([0, .20], (len(e0), 1)), np.repeat(s[k][:, None], 2, 1) * .68]), lod=(l,))
    b.pit(np.array(G.simplify(.05).exterior.coords)[:-1], 18.62, open=False)
    m = bed.intersection(Polygon([A(46.75, -30), A(46.75, -42.392), (30, 17.70), (30, 30)])); m = np.array(m.exterior.coords)[:-1][::1 if m.exterior.is_ccw else -1]; paved(b, m, lambda P: g(P) - .02 + .10 * np.clip([bed.exterior.distance(Point(*p)) / 1.5 for p in P], 0, 1), "mulch_pine", step=1.6)
    # ramp: concrete between the two walls. It ends level with the walk; nothing may dip into the ground: the ground is kept below every floor of a model, so that a dip makes a hole
    axis = smooth(L(RAMPX), .7, .03); X = np.array(RAMPZ); end = L([(810.3, 143.0), (809.6, 145.35)]); zr = lambda P: np.interp(chainage(axis, P), X[:, 0], X[:, 1])
    j = i0; R = np.vstack([[top], north[::-1], L([(805.3, 139.3), (807.0, 140.5)]), end, L([(808.3, 144.9)]), inner[:j + 1]]); m = len(north); paved(b, R, zr, "step_concrete", step=2.2, drop=.7, edges=range(m, m + 6))
    n0, n1 = np.array(A(57.12, -8.4)), inner[-1]; o = L([(758.7, 153.0), (759.1, 155.0)]); w = [float(g([n0])[0]), float(g([n1])[0]), 19.22, 19.26]; v = [(*p, z) for p, z in zip((n0, n1, o[1], o[0]), w)]; b.quad(*v, "paver_herring", lod=MID); b.collide_quad(*v)
    for q0, q1 in ((v[1], v[2]), (v[2], v[3]), (v[3], v[0])): b.quad((*q0[:2], 18.4), (*q1[:2], 18.4), q1, q0, "paver_herring", lod=FINE)
    for q, p0, p1 in ((off(line, -hw - .10), (791.06, 137.2), (801.9, 141.4)), (off(r, hw + .10), (791.22, 134.9), (802.9, 138.5))): handrail(b, cut(q[::-1], *L([p0, p1])), zr)      # on both sides, the upper end level for 0.3 m (_a10)


def chainage(axis, P):
    """Distance along a plan line of the places on it that are nearest to the points P; beyond its ends it runs on straight."""
    d = np.diff(axis, axis=0); m = (d * d).sum(1); s = np.r_[0, np.cumsum(np.sqrt(m))]; P = np.atleast_2d(np.asarray(P, float)); t = ((P[:, None] - axis[None, :-1]) * d[None]).sum(2) / m; c = np.clip(t, 0, 1); c[:, 0] = np.minimum(t[:, 0], 1); c[:, -1] = np.maximum(t[:, -1], 0)
    k = np.hypot(*np.moveaxis(axis[None, :-1] + c[..., None] * d[None] - P[:, None], 2, 0)).argmin(1); i = np.arange(len(P)); return s[k] + c[i, k] * np.sqrt(m[k])


def handrail(b, q, ground, h=.95, post=1.45):
    """Slim round handrail on its own posts beside a wall, from its upper end downwards; the first 0.3 m run level."""
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; at = lambda s: np.c_[np.interp(s, L, q[:, 0]), np.interp(s, L, q[:, 1])]; n = int(round(L[-1] / post)); s = np.linspace(0, L[-1], n + 1); P = at(s); z = ground(P); T = np.r_[0, .32, s[1:]]; R = at(T); top = np.interp(T, s, z) + h; top[1] = top[0]
    b.pipe(np.c_[R, top - .02], .02, IRON, n=(6, 0, 0), lod=FINE)
    for p, g, a in zip(P, z, np.interp(s, T, top)):
        with b.at(*p, 0) as o: o.pipe([(0, 0, g - .03), (0, 0, a - .03)], .02, IRON, n=(5, 0, 0), lod=FINE, caps=False)


def brickcourt(b):
    """South-west court: the round planter in four levels and the seat wall beside the walk. Mulch, brick and shrubs belong to the ground."""
    P = np.array(PLANTER + PLANTER[:1]); ring = off(smooth(b.local(np.vstack([P, P[1:3]])), 1.0, .02), -.24); L = b.local; foot = 18.25
    for a, c, z, e0, e1, s in (((750.66, 91.0), (760.24, 89.51), 19.65, None, None, 0), ((760.24, 89.51), (762.18, 93.08), 19.95, 19.62, None, 11.0), ((762.18, 93.08), (761.35, 101.2), 20.23, 19.92, None, 15.0), ((761.35, 101.2), (745.64, 97.02), 20.59, 20.20, 20.20, 24.0), ((745.64, 97.02), (747.65, 94.23), 20.23, None, 19.92, 58.0), ((747.65, 94.23), (750.66, 91.0), 19.95, None, 19.62, 62.0)):
        a, c = L([a, c]); low_wall(b, round_cut(ring, a, c), z, foot, ends=(e0, e1), s0=s, inside=False)
    q = smooth(L(SEAT), .8, .02); low_wall(b, q[::-1], 19.33, foot, thick=.66, ends=(foot, foot)); m = off(q, -.05); d = np.gradient(q, axis=0); d /= np.hypot(*d.T)[:, None]
    for i in range(1, len(q) - 1, 2):                                                          # places to sit, as soon as the ground beside it is drawn at its true height (18.9)
        n = np.array([-d[i][1], d[i][0]])
        if .25 < 19.33 - float(b.ground(*(q[i] + n * .7))) < .70: b.mark("seat", *m[i], 19.33, d=(*n, 0))


def round_cut(ring, a, c):
    """The stretch from a to c of a closed ring, counter-clockwise."""
    r = ring; i, j = (int(np.hypot(*(r - q).T).argmin()) for q in (a, c)); n = int(np.hypot(*(r[5:] - r[0]).T).argmin()) + 5; r = r[:n]; j %= n; i %= n; k = np.arange(i, j + 1 if j > i else j + n + 1) % n; q = r[k].copy()
    d0, d1 = q[1] - q[0], q[-1] - q[-2]; q[0] += d0 * ((a - q[0]) @ d0) / (d0 @ d0); q[-1] += d1 * ((c - q[-1]) @ d1) / (d1 @ d1); return q


def build():
    b = Building("the-ridge-east", "The Ridge (east building)", osm=["way/1268449467"], origin=(772.60, 99.28), angle=27.621, floors=FLOORS); b.thrift = "far"; b.services = None; b.entrance = (26.6, 1.65); Front.sof = SOF
    P = [r[0] for r in RING]; n = len(P); foot = []
    for i, (p, k, z0, z1) in enumerate(RING): g = b.ground_along(np.array(p), np.array(P[(i + 1) % n])); foot.append(z0 if z0 is not None else min(18.3, float(np.nanmin(g)) - .45))
    w = b.walls(P, [r[3] or WT for r in RING], foot, CREAM, shadow=False, thrift=True, tint=TC, uvk=STONES); skin(w, [r[1] for r in RING]); v = granite(b, w); F = road(b, w) + tower(b, w) + courts(b, w, v) + back(b, w); belts(w, F); passage(b, v)
    for f in F: f.finish()
    entrance(b); lobby(b); roof(b, w); terrace(b); brickcourt(b)
    b.shadow(*prism_mesh(outline(P), G, 37.0)); b.shadow(*prism_mesh(outline(EAVES), 36.8, 37.6)); b.shadow(*prism_mesh(TOWER, 37, TOP + .3))
    b.shadow(*prism_mesh(outline([(1.05, .76), (57.6, .76), (57.6, 11.55), T0, T1, T2, A(46.75, -42.392), A(46.75, -24.62), A(38.0, -24.62), A(38.0, -28.46), A(30.25, -28.46), (3.2, 10.27), (1.05, 10.27)]), 17.4, G))
    b.shadow(*prism_mesh(outline([A(30.25, -17.65), A(46.75, -17.4), A(46.75, -14.88), A(54.88, -14.88), A(54.88, -8.4), A(57.12, -8.4), A(57.12, -1.34), (-40.95, 35.68), (-40.95, 32.9), (-50.8, 32.9), (-50.8, .9), (-35.2, .9), A(-.325, -17.59)]), 17.4, G))
    b.note("The Ridge, east building: windows of the north-west front, of the west leg's south-west front and of its end towards North Decatur Road were read off aerial photographs (+-0.2 to 0.3 m along the wall) or follow the rhythm of the measured fronts; ground floor there like that of the south-west court.")
    b.note("The Ridge, east building: inner south-east wall of the open passage (glazing, door to the common room) and the lights of its ceiling are plausible, not measured; its other wall is measured.")
    b.note("The Ridge, east building: the two glazed roll-up doors to the terrace are drawn closed, as on two photographs of 2024; on others they stand open.")
    b.note("The Ridge, east building: the glazed front of the corner lobby towards North Decatur Road really stands about 0.2 m before the wall above it, and the north-east face of the tower about 0.23 m further back than it is drawn (three photographs crossed).")
    b.note("The Ridge, east building: the university's shield on the north-east end is left out on purpose, only the name is drawn.")
    b.note("The Ridge, east building: walls, rails, levels and ramp of the terrace were measured on four photographs (+-0.1 to 0.15 m); the lower ends of the two handrails, the foot of the short return wall and the outer end of the planting bed are assumed.")
    b.note("The Ridge, east building: rows and number of the heat pumps, the hoods where their lines go through the roof, the two pale units and the low ducts were read off aerials (+-0.3 m); size and make of the machines, the bundles of lines, vent pipes, drains and the door in the white housing are plausible.")
    b.note("The Ridge, both buildings: round exhaust caps are placed after two photographs of 2024 on the measured fronts and by analogy on the others.")
    return b


if __name__ == "__main__": build().save(budget=(60000, 9000, 1800), check="--check" in sys.argv)
