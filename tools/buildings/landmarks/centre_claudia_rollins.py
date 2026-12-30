"""Claudia Nance Rollins Building (SLAM, 2010), Rollins School of Public Health: nine storeys on a curved plan, a glass front of six storeys hung out over the lawn,
a base of limestone piers, a flat clay-tiled roof far out over the walls, and the glazed bridge on steel columns to the Grace Crum Rollins Building.

Numbers and sources: docs/buildings/centre-claudia-rollins.md. x runs along the lawn front from the east corner to the west-north-west, y into the building towards the
drive; all heights are game heights. Every arc of the house has one centre C: pt(R, a) gives a point by radius and angle in this frame, 92 degrees at the south-east end,
54 at the west end; one module is 4.99 degrees."""
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rsph_parts import *
from kit.mesh import MAT_NAME

C, M = (3.25, -81.81), 4.99
pt = lambda r, a: polar(C, r, a)
F = (15.0, 19.7, 24.45, 28.73, 33.0, 37.28, 41.56, 45.84, 50.12)            # floors; storeys of 4.28 m
RW, RB, RN = 113.92, 113.52, 112.88                                        # road side: upper wall, piers of the base, walls between the piers
RX, RT, RF, RL = 80.95, 84.78, 82.72, 85.82                                # lawn side: glass box, wall beside and above it, front of the base, stone wall of the lobby
XE, XS, YS = 1.71, -.83, 20.1                                              # south-east end: northern part, southern part, the step between them
ZN, ZR, ZB, SILL = 23.42, 23.87, 23.80, 24.86                              # undersides: north and east part with the tower, south part and road side, glass box; foot of its glass
ZP, ZS, ZT = 51.55, 54.1, 53.45                                            # parapet, soffit of the eaves, parapet of the north-west tower
PAIRS, HP = tuple(87.80 - M * k for k in range(5)), .795                   # road side: middles of the pairs of double mullions, half their distance (degrees)
CORNER, PIERS = 83.63, (80.31, 75.33, 70.52, 65.06)                        # lawn side: corner of the base, middles of its piers
BOW = [(9.85, 29.83), (9.18, 29.46), (8.36, 29.01), (7.55, 28.59), (6.64, 28.19), (5.77, 27.83), (4.91, 27.47), (4.04, 27.05), (3.30, 26.60), (2.60, 26.03), (1.99, 25.34), (1.48, 24.53), (1.12, 23.78), (.79, 23.02)]   # uprights of the round glass front of the south corner
UP, CREAM, BASE, BT, PINK = "stucco_smooth", "stucco_ivory", "limestone_dressed", 250, "marble_rosa"   # BASE limestone of the base with its tint BT
MET, FR, FT, DK, LT = "metal_pewter", "paint_cream", 10, "metal_panel_dark", "metal_panel_light"                                        # FR champagne frames of the base with their tint, LT frames of the upper storeys
GL, GB, GX, GP, TP, TT = "glass_teal", "glass_curtain", "glass_teal", "glass_petrol", "metal_pewter", 240                               # glass: upper storeys, base, glass box, bridge; TP metal of the bridge, tint TT
MINT, MT = ("spandrel_aqua", 128) if "spandrel_aqua" in MAT_NAME.values() else ("spandrel_mint", 20)   # the panels are a stronger blue green, about (0.24, 0.47, 0.45), than the mint of the material table
STRIP, UNDER = 1.38, .17                                                   # height of the mint panels in front of the floors, how far they reach below the floor
HI, LO = (34.18, 49.87), (25.55, 32.83)                                    # feet and heads of the tall groups of windows
MID3 = ((42.62, 49.87), (34.18, 41.33), LO)                                # the groups of two storeys
LV = (45.8, 41.5, 37.25, 32.95, 28.65, 24.2)                               # level joints of the panels
W3 = [(42.83, -12.93), (51.20, -18.24), (58.55, -8.45), (56.86, -5.88), (66.85, 9.95), (52.10, 18.50)]   # north-west tower, recess, west block


def cuts(widths):
    """Widths of the lights as positions of the bars (fractions)."""
    s = np.cumsum(widths); return [float(v / s[-1]) for v in s[:-1]]


def storeys(f, u0, u1, widths, z0, z1, *, mint=(), glass=GL, use="office", cap=(.055, .05), strong=None):
    """Glass between two positions of a wall over several storeys, one opening for each; a strip of mint glass stands in front of every floor. mint: columns closed in mint.
    From afar: one mint sheet with the glass of each storey on it, uprights in one piece over the whole height."""
    zs = [z0] + [v - UNDER for v in F if z0 + .8 < v - UNDER < z1 - 1] + [z1]; hair = {i: (.02, .012) for m in mint for i in (m, m + 1)}
    for k, (a, c) in enumerate(zip(zs[:-1], zs[1:])):
        h = c - a; rows = 1 if k == 0 else [STRIP / h]; r = 0 if k == 0 else 1
        f.put(Glazing(u1 - u0, h, cuts(widths) if len(widths) > 1 else 1, rows, cap=cap, hcap=(.07, .12), mat=LT, mtint=100, glass=glass, spandrel=() if k == 0 else (0,), spandrel_mat=MINT, stint=MT, panels={(m, r): MINT for m in mint}, strong={**hair, **(strong or {})},
                      depth=.11, paint="group"), (u0 + u1) / 2, a, use=use)
    X = u0 + (u1 - u0) * np.r_[0, np.cumsum(widths)] / sum(widths)
    with f.on() as p:
        q = lambda x0, x1, y, m, lod: p.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), m, tint=MT if m == MINT else 100, lod=lod)
        q(u0, u1, -.03, MINT, (1,))
        for m in mint: q(X[m], X[m + 1], -.075, MINT, (1,))
        for i, x in enumerate(X):
            w = {**hair, **(strong or {})}.get(i, cap)[0]; x = float(np.clip(x, u0 + w / 2, u1 - w / 2))
            if w > .035: q(x - w / 2, x + w / 2, -.10, LT, (1,))


def ledge(f, u0, u1, z):
    """Thin dark sill of metal under a group of windows."""
    with f.on() as p: p.box(u0 - .04, u1 + .04, -.09, 0, z - .11, z, "metal_taupe", skip="B", lod=FINE, bevel=0); p.quad((u0, -.06, z - .11), (u1, -.06, z - .11), (u1, -.06, z), (u0, -.06, z), "metal_taupe", lod=(1,))


def shine(p, u0, u1, z0, z1, y, lod):
    """Rail of light bars before the glass box from the middle stage on: one sheet that catches the light of the sky as the tops of the bars do."""
    p.emit([(u0, y, z0), (u1, y, z0), (u1, y, z1), (u0, y, z1)], [(0, 1, 2), (0, 2, 3)], [(0, -.6, .8)] * 4, [(u0, z0), (u1, z0), (u1, z1), (u0, z1)], LT, tint=70 if lod is FAR else 140, lod=lod)


def box_line():
    """Front of the glass box from the wall at its east end round to the wall at the tower; every facet is three lights of 1.10 degrees wide, a light of 0.57 at the corner."""
    return [pt(RT, 86.11), pt(RX, 86.11), *[pt(RX, 82.24 - 3.3 * k) for k in range(7)], (43.66, -11.62)]


def body(b):
    """Everything above the base."""
    o = Outline(); X = box_line(); o.add("C", (XE, 2.91), ZS, ZN).add("boxE", X[0], ZP - .1, SILL)
    for q in X[1:-1]: o.add("box", q, ZP - .1, SILL)
    o.add("boxW", X[-1], ZT, ZN)
    for n, q, top in zip(("NWl", "NWn", "NWr", "rec", "WB", "flank"), W3, (ZT, ZT, ZT, ZS, ZS, ZP)): o.add(n, q, top, ZR if n == "flank" else ZN)
    for a in [64.1] + sorted(c + s * HP for c in PAIRS for s in (-1, 1)): o.add("road", pt(RW, a), ZP, ZR)
    o.add("S", (XS, 32.05), ZP, ZR).add("step", (XS, YS), ZP, ZN).add("E", (XE, YS), ZS, ZN)
    w = b.walls(o.p, o.z, o.f, UP, name="upper storeys", collide=False, shadow=False, thrift=True, lod=MID); b.shadow(*prism_mesh(simple(o.p, .35), ZR, ZP))
    for n in ("boxE", "box"):
        for f in o.all(w, n): f.zone(0, 60, MET)

    # ---------------------------------------------------------------- south-east end
    s = o.of(w, "S"); y = lambda v: 32.05 - v; two = {3: (.07, .13), 4: (.07, .13)}
    for z0, z1 in (HI, LO): storeys(s, .06, y(26.2), (.89, 1.6, 1.58, .24, 1.48), z0, z1, strong=two); ledge(s, 0, y(26.2), z0)
    for z0, z1 in (*MID3[:2], (27.3, LO[1])): storeys(s, y(24.53), y(21.55), (1, 1), z0, z1); ledge(s, y(24.53), y(21.55), z0)
    joints(s, up=[(y(25.6), ZR, ZP), (y(24.9), ZR, ZP), (y(31.15), ZR, 25.4), (y(27.74), ZR, 25.4)], level=[(z, 0, s.L) for z in LV])
    e = o.of(w, "E"); y = lambda v: YS - v
    twin = Glazing(3.22, 3.08, cuts((1.22, .72, 1.22)), 2, cap=(.10, .07), hcap=(.055, .06), mat=LT, mtint=90, stint=90, glass=GL, panels={(1, 0): LT, (1, 1): LT}, depth=.12, use="office", sill=dict(h=.08, out=.06, mat="metal_taupe_light"))
    for z in (46.73, 42.46, 38.2, 33.93, 29.67, 25.42):
        for m in (17.85, 12.92)[z < 26:]: e.put(twin, y(m), z)
    for z0, z1 in MID3: storeys(e, y(7.28), e.L - .06, (1.5, 1.66, .3, .76), z0, z1, strong={2: (.07, .13), 3: (.07, .13)}); ledge(e, y(7.28), e.L + .05, z0)
    top = lambda w_, h: Glazing(w_, h, cuts((1.0, .62, 1.13)), 2, cap=(.08, .05), hcap=(.05, .05), mat=DK, glass=GL, panels={(1, 0): "paint_bluegrey", (1, 1): "paint_bluegrey"}, depth=.12, use="office")
    for m in (17.85, 12.92): e.put(top(3.0, 2.5), y(m), 51.22)
    e.put(Glazing(4.2, 2.1, cuts((1.5, 1.66, .95)), 1, cap=(.08, .05), mat=DK, glass=GL, depth=.12, use="office"), y(5.15), 51.68)
    joints(e, up=[(y(v), ZN, 50.8) for v in (15.4, 10.7, 8.6)], level=[(z, 0, e.L) for z in LV])
    with e.on() as p:
        for v0, v1, z in ((YS, 19.45, 51.6), (19.45, 16.25, 51.2), (16.25, 14.52, 51.6), (14.52, 11.32, 51.2), (11.32, 2.86, 51.6)): p.box(y(v0), y(v1), -.05, 0, z - .06, z, "metal_taupe", skip="B" if z > 51.4 else "BLR", lod=FINE)
    c = o.of(w, "C")
    for z0, z1 in MID3: storeys(c, .06, 2.83, (.95, .36, 1.42), z0, z1, strong={1: (.07, .13), 2: (.07, .13)}); ledge(c, -.05, 2.83 if z0 != HI[0] else c.L - .1, z0)
    joints(c, up=[(4.65, ZN, ZS)], level=[(z, 0, c.L) for z in LV])

    # ---------------------------------------------------------------- the glass box over the lawn: six storeys
    def glazed(f, u0, u1, widths, glass=GX, use="classroom"):
        for k, z in enumerate(F[2:8]):                                      # rail 0.6 m above the floor, a dark strip in front of the ceiling; the uprights stand behind the glass
            f.put(Glazing(u1 - u0, 3.83, cuts(widths), [.61 / 3.83, 3.43 / 3.83], cap=(.05, .02), hcap=(.05, .08), thin={2: (0, 0)}, mat=LT, mtint=40, glass=glass, spandrel=(2,), spandrel_mat="spandrel_teal", stint=60, depth=.10, use=use, paint="group"), (u0 + u1) / 2, z + .45, use=use, room=40 + 7 * k)
        with f.on() as p:
            for x in u0 + (u1 - u0) * np.r_[0, np.cumsum(widths)] / sum(widths): x = float(np.clip(x, u0 + .03, u1 - .03)); p.quad((x - .03, -.10, 24.9), (x + .03, -.10, 24.9), (x + .03, -.10, 49.9), (x - .03, -.10, 49.9), LT, tint=40, lod=(1,))
    g = o.of(w, "boxE"); B = o.all(w, "box"); glazed(g, .05, g.L - .04, (1.48, 1.45, .72))
    for k, f in enumerate(B): glazed(f, .03, f.L - .03, (.57, 1.1, 1.1, 1.1) if k == 0 else (1.1, 1.1, .19) if k == len(B) - 1 else (1, 1, 1), *(("glass_curtain", "stair") if k == len(B) - 1 else ()))   # clear glass in front of the stair beside the tower
    rail = Profile(0, 0).to(.14, 0).to(.14, .11).to(.03, .13).to(.03, .32).to(.12, .34).to(.12, .45).to(0, .45); ix = [f.i for f in (g, *B)]
    for z in F[3:8]: w.band(z, rail, LT, sides=ix, lod=FINE, across=True)
    for f in (g, *B):
        with f.on() as p: [shine(p, 0, f.L, z, z + .45, -.13, (1,)) for z in F[3:8]]
    w.band(49.95, Profile(0, 0).to(.12, 0).to(.32, .10).to(.32, 1.5).to(0, 1.5), "paint_bluegrey", sides=ix, across=True, lod=MID)
    # its underside: projecting sill, a dark recess, a band of light metal panels, one step back a second band with a lip, a grey margin, the cream soffit
    b.sweep(X, Profile(-.2, 24.60).to(-.08, 24.60).to(-.08, 24.86).to(.13, 24.86).to(.13, 24.95).to(0, 24.95), LT, lod=FINE); b.sweep(X, Profile(-.4, 24.17).to(.02, 24.17).to(.02, 24.62).to(-.12, 24.62), LT, lod=FINE)
    b.sweep(X, Profile(-.62, ZB).to(-.24, ZB).to(-.24, 23.85).to(-.30, 23.85).to(-.30, 24.2), MET, lod=FINE)
    b.sweep(X, Profile(-.62, ZB).to(-.24, ZB).to(-.24, 24.17).to(.02, 24.17).to(.02, 24.62).to(.13, 24.86).to(.13, 24.95).to(0, 24.95), LT, lod=(1,))
    lid(b, [tuple(q) for q in shift(X, .55)] + arc(C, 86.0, 60.6, 86.0, 6), ZB + .006, CREAM, down=True, lod=MID, tint=225)
    for t in range(1, 26):                                                 # open joints of the two bands, every second one runs on over the soffit
        a = 86.11 - t * 1.0024
        with b.at(*pt(RX, a), 0, rot=a - 90) as p:
            for z0, z1, d in ((24.18, 24.61, -.03), (23.87, 24.16, .285)): p.quad((-.012, d, z0), (.012, d, z0), (.012, d, z1), (-.012, d, z1), DK, lod=FINE)
            if t % 2: p.quad((-.012, 1.9, ZB - .002), (.012, 1.9, ZB - .002), (.012, .62, ZB - .002), (-.012, .62, ZB - .002), "paint_grey", lod=FINE)
    b.walls([(45.0, -9.35), X[-1]], 24.95, ZN, UP, closed=False, name="tower under the glass box", collide=False, shadow=False, lod=MID); b.walls([X[0], pt(85.98, 86.11)], 24.95, ZN, UP, closed=False, name="corner under the glass box", collide=False, shadow=False, lod=MID); b.walls([X[0], (9.6, 2.76)], 24.95, ZB, UP, closed=False, name="end of the glass box", collide=False, shadow=False, lod=MID)

    # ---------------------------------------------------------------- road side
    R = o.all(w, "road")
    for k, f in enumerate(R):
        L = f.L; last = k == len(R) - 1
        if k == 0: storeys(f, max(.06, L - 6.0), L - .06, (1.46, .82, 1.40, .82, 1.46), *HI, mint=(2,))
        elif last: storeys(f, .06, L - .06, (1.46, .82, 1.40, .82, 1.50, .72), *HI, mint=(2,))
        elif k % 2: storeys(f, .06, L - .06, (1, 1), *HI); storeys(f, .06, L - .06, (1, 1), *LO); ledge(f, 0, L, LO[0])
        else: m = (L - .12 - 2.92 - 1.40) / 2; storeys(f, .06, L - .06, (1.46, m, 1.40, m, 1.46), *HI, mint=(2,))
        ledge(f, 0, L, HI[0])
        if k % 2 == 0:                                                     # the outer lights of the lower groups lie on the long facets
            if not last: storeys(f, L - 2.17, L - .06, (.6, 1.51), *LO); ledge(f, L - 2.17, L, LO[0])
            if k: storeys(f, .06, 2.17, (1.51, .6), *LO); ledge(f, 0, 2.17, LO[0])
            if last: storeys(f, L - 2.62, L - .06, (1.55, 1.0), *LO); ledge(f, L - 2.62, L + .05, LO[0]); up = [(along(f, C, a), ZR, 34) for a in (89.87, 90.49)] + [(along(f, C, 91.61), ZR, 25.4)]
            else: up = [(L / 2 + s * .69, ZR, 34) for s in (-1, 1)] if k else [(L - 3.2, ZR, 34)]
            joints(f, up=up, level=[(z, 0, L) for z in LV[3:]])
        else: joints(f, up=[(L / 2, ZR, 25.4)], level=[(LV[-1], 0, L)])
    for f in R[1:]:                                                        # two light uprights with a dark gap over the joints of the facets
        with f.on() as p:
            for z0, z1 in (HI, LO):
                for s_ in (-1, 1): p.box(s_ * .065 - .035, s_ * .065 + .035, -.02, .11, z0, z1, LT, skip="BTD", tint=100, lod=FINE)
                p.quad((-.031, -.006, z0), (.031, -.006, z0), (.031, -.006, z1), (-.031, -.006, z1), DK, lod=FINE); p.quad((-.10, -.06, z0), (.10, -.06, z0), (.10, -.06, z1), (-.10, -.06, z1), LT, tint=100, lod=(1,)); p.quad((-.03, -.09, z0), (.03, -.09, z0), (.03, -.09, z1), (-.03, -.09, z1), DK, lod=(1,))

    # ---------------------------------------------------------------- north-west tower and west end
    f = o.of(w, "NWl")
    for z0, z1 in (HI, LO): storeys(f, 1.64, 3.0, (1,), z0, z1); storeys(f, 4.54, f.L - .06, (.95, 1.62, 1.62, .95), z0, z1, strong={1: (.12, .12), 3: (.12, .12)}); ledge(f, 1.64, 3.0, z0); ledge(f, 4.54, f.L + .05, z0)
    joints(f, up=[(.95, ZN, ZT), (3.75, ZN, ZT)], level=[(z, 0, f.L) for z in LV])
    f = o.of(w, "NWn")
    for z0, z1 in (HI, LO): storeys(f, .06, 3.2, (1.6, 1.54), z0, z1); storeys(f, 6.5, 9.7, (1, 1), z0, z1); ledge(f, -.05, 3.2, z0); ledge(f, 6.5, 9.7, z0)
    joints(f, up=[(4.85, ZN, ZT)], level=[(z, 0, f.L) for z in LV])
    f = o.of(w, "rec")
    for u0, u1 in ((.6, 3.7), (7.1, 10.1), (13.4, 16.3)):
        for z0, z1 in MID3: storeys(f, u0, u1, (1, 1), z0, z1); ledge(f, u0, u1, z0)
    joints(f, up=[(5.4, ZN, ZS), (11.75, ZN, ZS)], level=[(z, 0, f.L) for z in LV])
    f = o.of(w, "WB")
    for u0, u1, k in ((2.2, 3.5, 1), (5.6, 8.6, 2), (10.2, 13.2, 2)):
        for z0, z1 in MID3: storeys(f, u0, u1, (1,) * k, z0, z1); ledge(f, u0, u1, z0)
    joints(f, up=[(4.55, ZN, ZS), (9.4, ZN, ZS), (14.9, ZN, ZS)], level=[(z, 0, f.L) for z in LV])
    b.note("The windows of the west block, of the north-west side of the tower and of the last bay of the road side come from a slanting aerial view of 2025, their division is a guess.")
    lid(b, simple([(XE, 2.91), *arc(C, RT, 86.11, 60.05, 5), *W3, *o.pts("road"), (XS, 32.05), (XS, YS), (XE, YS)], .02), ZR, CREAM, down=True, lod=MID, tint=225)
    lid(b, [(XE, YS), (XE, 2.91), (9.0, 2.75), (9.16, 3.98), (1.9, 3.86), (1.9, YS)], ZN, CREAM, down=True, lod=MID, tint=225); lid(b, [(45.0, -9.35), X[-1], *W3, (51.8, 18.0), (66.2, 9.76), (56.55, -5.6), (57.95, -8.0), (50.9, -17.45), (43.6, -12.65), (45.2, -10.1)], ZN, CREAM, down=True, lod=MID, tint=225)
    return w, o


def far(b):
    """The far stage, drawn by hand: fewer sides, one sheet of glass per storey."""
    cut = (92.05, 85.3, 80.31, 75.32, 70.33, 64.1); up = [(34.18, 37.05), (38.5, 41.35), (42.77, 45.6), (47.05, 49.87)]; low = [(25.55, 28.5), (29.94, 32.83)]; o = Outline()
    o.add("C", (XE, 2.91), ZS).add("boxE", pt(RT, 86.11), ZP); [o.add("box", pt(RX, a), ZP) for a in (86.11, 77.5, 68.9)]; o.add("boxW", (43.66, -11.62), ZT)
    for n, q, top in zip(("NWl", "NWn", "NWr", "rec", "WB", "flank"), W3, (ZT, ZT, ZT, ZS, ZS, ZP)): o.add(n, q, top)
    [o.add("road", pt(RW, a), ZP) for a in cut[:0:-1]]; o.add("S", (XS, 32.05), ZP).add("step", (XS, YS), ZP).add("E", (XE, YS), ZS); w = b.walls(o.p, o.z, ZR, UP, name="upper storeys from afar", collide=False, shadow=False, lod=FAR); lid(b, o.p, ZR, CREAM, down=True, lod=FAR, tint=225)
    sheet = lambda p, u0, u1, z0, z1, m, t=None: p.quad((u0, -.21, z0), (u1, -.21, z0), (u1, -.21, z1), (u0, -.21, z1), m, tint=t, lod=FAR)
    for k, f in enumerate(o.all(w, "road")):                               # one light of every group is closed in mint over all four storeys
        m = f.L / 2; pictures(f, 0, f.L, up, GL, back=MINT); pictures(f, m - 3.7, m + 3.7, low, GL, back=MINT)
        with f.on() as p: [sheet(p, a, c, *HI, MINT, MT) for a, c in (((2.12, 3.52) if k == 0 else (0, .7)), ((8.88, 10.28) if k == 4 else (f.L - .7, f.L)))]
    for f in (o.of(w, "boxE"), *o.all(w, "box")):
        f.zone(0, 60, MET); pictures(f, 0, f.L, [(z + .45, z + 4.28) for z in F[2:8]], GX, use="classroom")
        with f.on() as p: [shine(p, 0, f.L, z, z + .45, -.21, FAR) for z in F[3:8]]; sheet(p, 0, f.L, 49.95, 51.45, "paint_bluegrey")
    for n, us, zs, bk in (("S", ((.06, 5.85), (7.52, 10.5)), low + up, MINT), ("E", ((.64, 3.86), (5.57, 8.79)), [(z, z + 3.1) for z in (25.42, 29.67, 33.93, 38.2, 42.46, 46.73, 50.7)], None), ("E", ((12.82, 17.1),), low + up, MINT), ("C", ((.06, 2.83),), low + up, MINT), ("NWl", ((1.64, 3.0), (4.54, 9.85)), low + up, MINT), ("NWn", ((.06, 3.2), (6.5, 9.7)), low + up, MINT), *[(n, us, zs, MINT) for n, us in (("rec", ((.6, 3.7), (7.1, 10.1), (13.4, 16.3))), ("WB", ((2.2, 3.5), (5.6, 8.6), (10.2, 13.2)))) for zs in (low, up[:2], up[2:])]):
        f = o.of(w, n)
        for u0, u1 in us: pictures(f, min(u0, f.L - .1), min(u1, f.L - .06), list(zs), GL, back=bk)
    q = Outline(); add = lambda n, p: q.add(n, p, ZR); add("lobbyN", (XE + .1, 3.70)); [add("bay", pt(RF, a)) for a in (84.0, 77.8, 71.6)]; add("bayEnd", pt(RF, 65.0)); add("Tl", (43.34, -12.90)); add("Tn", (51.0, -17.77)); add("Tr", (58.12, -8.34)); add("rec", (56.65, -5.78)); add("WB", (66.45, 9.86)); add("flank", (51.95, 18.2))
    [add("road", pt(RN + .4, a)) for a in cut[:0:-1]]; add("bow", (11.33, 31.3)); add("bow", (4.9, 27.5)); add("blockS", (XS + .05, 23.15)); add("lobbyE", (XE + .1, 14.75)); w = b.walls(q.p, ZR, None, BASE, name="base from afar", tint=BT, below=.6, shadow=False, collide=False, lod=FAR)
    for f in q.all(w, "bay"): pictures(f, .4, f.L - .4, [(15.5, 19.1), (20.0, 23.4)], GB, use="classroom")
    for f in q.all(w, "road"): pictures(f, 2.0, f.L - 2.0, [(16.4, 19.4), (21.0, 23.3)], GB)
    for f in (*q.all(w, "bow"), q.of(w, "lobbyN"), q.of(w, "lobbyE")): pictures(f, .1, f.L - .1, [(15.4, 23.5)], GB, use="lobby")
    for n, us in (("Tn", (2.0, 8.1)), ("rec", (2.2, 8.6, 14.85)), ("WB", (2.9, 7.1, 11.7))): [pictures(q.of(w, n), u - 1.2, u + 1.2, [(20.5, 22.9)], GB) for u in us]
    a = simple([pt(RT, v) for v in (84, 77.5, 71, 65, 60.05)] + [(56.0, -7.2), W3[3], (66.4, 9.7), W3[5], pt(107.6, 63.3)] + [pt(107.6, v) for v in (72, 81, 90)] + [(XE + .1, 25.78), (XE + .1, 3.2)], .02); w = b.walls(ccw(a), ZS + .02, 50.0, UP, name="attic from afar", shadow=False, collide=False, lod=FAR)
    for f in w:
        (r0, a0), (r1, a1) = [(float(np.hypot(x - C[0], y - C[1])), float(np.degrees(np.arctan2(y - C[1], x - C[0])))) for x, y in (f.a[:2], f.e[:2])]
        for r, zs, hw, gl, us, aa in ((107.6, (50.34, 53.44), 2.7, GB, "lobby", (68, 72, 76, 80, 84, 88)), (RT, (51.1, 53.45), 2.1, GL, "office", (84.05, 79.81, 75.42, 71.03, 66.64, 62.25))):
            if abs(r0 - r) + abs(r1 - r) < .1: [pictures(f, u - hw, u + hw, [zs], gl, use=us) for v in aa if min(a0, a1) < v < max(a0, a1) for u in [float(np.clip(along(f, C, v), hw + .05, f.L - hw - .05))]]
    X = [pt(RT, 86.11), *o.pts("box"), (43.66, -11.62)]; lid(b, [*X, *arc(C, RT, 60.05, 86.11, 4)[:-1]], 50.3, "roof_membrane", lod=FAR); lid(b, [X[-1], *W3[:4], (56.0, -7.2), pt(RT, 60.05)], 52.5, "roof_membrane", lod=FAR)
    lid(b, [pt(RW, v) for v in cut[::-1]] + [(XS, YS), (XE, YS), (XE, 25.78)] + arc(C, 107.6, 90, 63.3, 4) + [W3[5]], 50.3, "walk_concrete", lod=FAR, tint=100); n = len(o.p); O = [np.array(v) for v in o.p]; T = [unit(O[(i + 1) % n] - O[i]) for i in range(n)]
    I = [O[i] + .34 * np.array([-(T[i - 1] + T[i])[1], (T[i - 1] + T[i])[0]]) / (1 + T[i - 1] @ T[i]) for i in range(n)]                                    # the same outline .34 m further in
    for i in range(n):
        if o.z[i] < ZS - .1: j = (i + 1) % n; z = o.z[i] + .08; b.quad((*O[i], z), (*O[j], z), (*I[j], z), (*I[i], z), "metal_taupe_light", lod=FAR); b.quad((*I[j], 50.3), (*I[i], 50.3), (*I[i], z), (*I[j], z), UP, lod=FAR)


EAVE = 54.9; TILE, GUT, GT = 215, "metal_panel_light", 0                           # tint of the tiles (pale, aerial photographs); metal of the gutter and its tint


def eaves(d=0.0, n=8, m=12):
    """Eave line moved d inwards, counter-clockwise from the east corner: lawn arc, two straight sides round the west corner, road arc, straight south-east end. n + 1 points on the
    lawn arc, m + 1 on the road arc (outline from the lidar)."""
    c = np.array(C); x = -1.35 + d; r1, r2 = 81.65 + d, 114.52 - d; p0, p1 = np.array([52.5, -16.69]), np.array([70.97, 10.54]); t = unit(p1 - p0); v = p0 + np.array([-t[1], t[0]]) * d - c
    ang = lambda q: float(np.degrees(np.arctan2(q[1], q[0]))); hit = lambda r: ang(v + t * (-(v @ t) + np.sqrt((v @ t) ** 2 - v @ v + r * r))); end = lambda r: float(np.degrees(np.arccos((x - c[0]) / r)))
    return [*arc(C, r1, end(r1), hit(r1), n), *arc(C, r2, hit(r2), end(r2), m)]


def roof(b):
    ring, n = eaves(), 8; wells = []; G, IN, DT, K = "metal_taupe", .85, 8.3, .505; tile = lambda d: 55.08 + (d - 1.1) * K                                # height of the slope d metres in from the eave line (lidar)
    span = [(a + s * float(np.degrees(L / 2 / 111.65))) for a, L in ((81.6, 3.1), (79.4, 4.05), (76.9, 4.15), (74.7, 3.0)) for s in (1, -1)]; R0, R1 = 110.9, 112.4
    for a0, a1 in zip(span[::2], span[1::2]): wells.append([pt(R0, a0), pt(R0, a1), pt(R1, a1), pt(R1, a0)])   # four openings in the slope over the terrace of the road side, dark in a white frame on the aerial photograph of 2025
    r = b.roof(eaves(IN), z=tile(IN), pitch=float(np.degrees(np.arctan(K))), to=tile(DT), deck="roof_membrane", mat="roof_tile", tint=TILE, holes=[ccw(q) for q in wells], name="roof", caps=False, valley="", tiles=False, shadow=False); r.decks = []      # nobody sees its flat top inside the penthouse
    hip = Profile(-.17, -.05).to(-.11, .05).to(0, .10).to(.11, .05).to(.17, -.05); P, Q = eaves(IN), eaves(DT)
    for i in (0, n, n + 1, len(ring) - 1): b.sweep([(*P[i], tile(IN) + .02), (*Q[i], tile(DT) + .02)], hip, "roof_tile", lod=FINE, tint=TILE)                                 # hip tiles on the four corners
    slope = lambda r, a, up=.0: (*pt(r, a), tile(114.52 - r) + up); sheet = lambda r0, r1, a0, a1: [b.quad(slope(r0, a0, h), slope(r0, a1, h), slope(r1, a1, h), slope(r1, a0, h), "paint_white", tint=110, lod=l) for h, l in ((.07, MID), (.15, FAR))]
    cuts_ = [span[0] + .28, *[(x + y) / 2 for x, y in zip(span[1:-1:2], span[2::2])], span[-1] - .28]
    for i in range(4):                                                                          # their frame of white sheet: a strip above and below, one between every two
        sheet(R0 - .5, R0, cuts_[i], cuts_[i + 1]); sheet(R1, R1 + .5, cuts_[i], cuts_[i + 1]); sheet(R0, R1, cuts_[i], span[2 * i]); sheet(R0, R1, span[2 * i + 1], cuts_[i + 1])
        for r, sg in ((R0 - .5, -1), (R1 + .5, 1)): b.quad(*[slope(r, cuts_[i + (1 - j if sg > 0 else j)], u) for j, u in ((0, -.02), (1, -.02), (1, .07), (0, .07))], "paint_white", tint=110, lod=FINE)
    # eaves: broad flat gutter of metal, light and dark steps of the fascia, a flat margin, behind it a dark ceiling one step higher
    b.sweep(ring, Profile(-1.05, 54.4).to(-1.05, 54.05).to(.0, 54.05).to(.02, 54.42).to(.12, 54.45).to(.17, 54.52).to(.17, 54.68).to(.12, 54.70).to(.17, 54.73).to(.17, 54.88).to(.10, 54.90), G, closed=True, lod=FINE)
    b.sweep(ring, Profile(-1.05, 54.4).to(-1.05, 54.05).to(.0, 54.05).to(.14, 54.9), G, closed=True, lod=(1,)); b.sweep(simple(ring, .12), Profile(-.6, 54.1).to(.0, 54.05).to(.1, 54.95), G, closed=True, lod=FAR)
    def strip(d0, z0, d1, z1, lod):                                                              # flat ring between two lines, d metres in from the eave line; the gutter, pale and a good metre wide from the air
        P, Q = eaves(d0), eaves(d1); [b.quad((*P[i - 1], z0), (*P[i], z0), (*Q[i], z1), (*Q[i - 1], z1), GUT, tint=GT, lod=lod) for i in range(len(P))]
    strip(-.10, 54.84, IN, 54.86, FINE); strip(IN, 54.86, IN + .001, tile(IN) + .03, FINE); strip(-.10, 54.90, -.10, 54.84, FINE); strip(-.14, 54.90, IN + .02, 54.90, (1,)); strip(-.10, 54.95, IN + .05, 54.95, FAR)
    lid(b, eaves(1.0), 54.4, "paint_umber", down=True, lod=MID, holes=wells)
    for q in wells:                                                                             # shafts from the ceiling of the eaves up through the slope
        r = ccw(q); up = lambda v: tile(114.52 - float(np.hypot(v[0] - C[0], v[1] - C[1])))
        for c, d in zip(r, r[1:] + r[:1]): b.quad((*d, 54.4), (*c, 54.4), (*c, up(c) + .07), (*d, up(d) + .07), CREAM)
    lid(b, simple(ring, .12), 54.12, "paint_umber", down=True, lod=FAR)
    # white penthouse on the middle of the roof with its machines
    box = eaves(7.4, 6, 9); w = b.walls(box, 61.5, 57.9, "paint_white", name="penthouse", collide=False, shadow=False, lod=MID); lid(b, eaves(7.9, 6, 9), 61.12, "roof_membrane", lod=MID)
    b.sweep(box, Profile(.0, -.10).to(.03, -.10).to(.03, .0).to(-.52, -.03).to(-.52, -.42), "paint_white", z=61.5, closed=True, lod=MID, tol=(0, .07, .3))
    for f in w:                                                                                 # a long band of louvres low in the wall toward the road: a black band in the massing sketch of the architects (rsph3/004), the photographs do not show this side
        if f.i in range(8, 15):
            with f.on() as p: p.quad((.05, -.04, 59.03), (f.L - .05, -.04, 59.03), (f.L - .05, -.04, 60.65), (.05, -.04, 60.65), "louver", lod=(1,)); p.box(.05, f.L - .05, -.03, 0, 59.03, 60.65, "louver", skip="B", lod=FINE)
    q = simple(box, .7); lo, hi = sorted(float(np.degrees(np.arctan2(box[i][1] - C[1], box[i][0] - C[0]))) for i in (8, 15)); v = b.walls(q, 61.5, 57.9, "paint_white", name="penthouse from afar", collide=False, shadow=False, lod=FAR); lid(b, q, 61.5, "roof_membrane", lod=FAR)
    for f in v:
        if min(np.hypot(x - C[0], y - C[1]) for x, y in (f.a[:2], f.e[:2])) > 105 and f.L > 3:
            u0, u1 = sorted(float(np.clip(along(f, C, a), .05, f.L - .05)) for a in (lo, hi))
            with f.on() as p: (p.quad((u0, -.10, 59.03), (u1, -.10, 59.03), (u1, -.10, 60.65), (u0, -.10, 60.65), "louver", lod=FAR) if u1 - u0 > .5 else None)
    for z in (59.0, 59.84, 60.68): b.sweep(box, Profile(.0, -.02).to(.012, -.02).to(.012, .02).to(0, .02), "paint_grey", z=z, closed=True, lod=FINE)
    b.shadow(*prism_mesh(simple(ring, .4), 54.1, 55.6)); b.shadow(*prism_mesh(simple(box, .5), 55.6, 61.5))


def under_eaves(b):
    """Flat light boxes below the margin of the eaves, a bent pipe at each corner of the south-east end and a kinked downpipe (photographs from the south walk, the plaza and the drive)."""
    def plate(p0, p1, w=.36):
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float); d = unit(p1 - p0)
        with b.at(*p0, 0, rot=float(np.degrees(np.arctan2(d[1], d[0])))) as p: p.box(0, float(np.hypot(*(p1 - p0))), -w / 2, w / 2, 53.95, 54.06, LT, skip="T", lod=FINE)
    for y in (27.6, 21.9, 16.3, 11.4, 4.7): plate((.35, y), (-.40, y))
    for a in np.arange(90.0, 65.5, -2.35): plate(pt(112.4, a), pt(113.6, a))
    for a in np.arange(84.0, 60, -3.35): plate(pt(83.55, a), pt(82.4, a))
    for q in ([(1.66, 5.6, 53.5), (.66, 4.0, 53.84), (-.55, 1.75, 53.88), (-.68, 1.5, 54.05)], [(3.6, 30.4, 53.5), (2.7, 30.8, 53.84), (.45, 31.74, 53.88), (.25, 31.82, 54.05)], [(XE + .02, 10.9, 53.4), (.9, 10.5, 53.62), (-.6, 9.9, 53.98), (-.6, 9.9, 54.08)]):
        with b.at() as p: p.pipe(q, .045, MET, lod=FINE)


def attic(b, o):
    """Terrace behind the parapets and the set-back top storey under the eaves."""
    l = b.walls([pt(RT, 86.11)] + arc(C, RT, 82, 60.05, 5) + [(56.0, -7.2), W3[3]], ZS, 50.0, UP, closed=False, name="attic, lawn side", shadow=False, collide=False, lod=MID, thrift=True)
    r = b.walls([W3[5], pt(107.6, 63.3)] + arc(C, 107.6, 66, 90, 6) + [(XE, 25.78), (XE, YS)], ZS, 50.0, UP, closed=False, name="attic, road side", shadow=False, collide=False, lod=MID, thrift=True)
    # the hall on the top floor (photograph rsph2/015): a curved wall of tall windows with a low light over each and broad piers between, on the sunny side; what stands opposite is a guess
    hall = lambda n, **k: Glazing(n * 1.08, 3.1, n, [.77], cap=(.07, .06), hcap=(.07, .06), mat=LT, mtint=128, glass=GB, depth=.14, use="lobby", **k); leaf = Leaf("g", (), stile=.09, kick=.2, handle="long")
    for k, f in enumerate(r):
        if f.L > 7: f.put(hall(5, **(dict(doors={2: leaf, 3: leaf}) if k == 4 else {})), f.L / 2, 50.34, use="lobby")
    for f in l[:5]:                                                                              # not in the wall behind the north-west tower, whose roof stands before it
        if f.L > 5.5: f.put(Glazing(4.2, 2.35, 4, [.72], cap=(.06, .05), hcap=(.05, .05), mat=DK, glass=GL, depth=.12, use="office"), f.L / 2, 51.1, use="office")
    b.note("Claudia Nance Rollins Building, top floor behind the parapets: the windows of the curved hall toward the drive after a photograph of the room, those toward the lawn a guess. The band of louvres in the penthouse follows the massing sketch of the architects; no photograph shows that side.")
    X = box_line(); lid(b, [*X, *arc(C, RT, 60.05, 86.11, 4)[:-1]], 50.3, "roof_membrane", lod=MID); lid(b, [X[-1], *W3[:4], (56.0, -7.2), pt(RT, 60.05)], 52.5, "roof_membrane", lod=MID)
    lid(b, [pt(RW, v) for v in np.linspace(64.1, 92.05, 12)] + [(XS, YS), (XE, YS), (XE, 25.78)] + arc(C, 107.6, 90, 63.3, 6) + [W3[5]], 50.3, "walk_concrete", lod=MID, tint=100)      # the terrace of the hall, paved
    b.walls([pt(RT, 60.05), X[-1]], ZT, 50.0, UP, closed=False, name="tower over the terrace", shadow=False, collide=False)                                          # side of the north-west tower above the terrace of the lawn side
    rim = Profile(-.30, -1.2).to(-.30, 0).to(-.34, 0).to(-.34, .08).to(.04, .08).to(.04, -.02).to(0, -.02)
    for lod, q in ((FINE, rim), ((1,), Profile(-.32, -1.2).to(-.32, .08).to(.04, .08).to(.04, -.02))):
        b.sweep(o.pts("flank", "road", "S", "step") + [(XE, YS)], q, "metal_taupe_light", z=ZP, lod=lod); b.sweep([pt(RT, 60.05), *o.pts("boxW", "NWl", "NWn", "NWr", "rec")], q, "metal_taupe_light", z=ZT, lod=lod); b.sweep(X, q, "metal_taupe_light", z=ZP - .1, lod=lod)


LINK_FLOOR, GC, LIGHT = 20.35, ((53.077, 759.004), -61.42), "metal_taupe_light"   # floor of the bridge; frame of the Grace Crum Rollins Building; light frames of the doors


def base(b):
    """Ground floor and first floor under the upper body."""
    o = Outline(); add = lambda n, p, top=ZR: o.add(n, p, top); DOOR, XD = 19.55, -.06
    add("lobbyN", (1.76, 3.68)); add("stoneN", pt(RL, 86.06)); add("stoneN", pt(RL, 84.85)); add("ret", pt(RL, CORNER)); add("bay", pt(RF, CORNER))
    for a in PIERS: add("bay", pt(RF, a))
    add("towE", (44.945, -10.365)); add("Tl", (43.34, -12.90)); add("Tn", (51.015, -17.77)); add("Tr", (58.12, -8.34)); add("rec", (56.65, -5.78)); add("WB", (66.45, 9.86)); add("flank", (51.95, 18.20))
    cut, hw = tuple(85.395 - M * k for k in range(4)), .525                                    # piers of the road side: middles, half their width in degrees
    add("roadW", pt(RB, 64.1)); add("r_in", pt(RB, 65.97)); add("panel", pt(RN, 65.97))
    for a in cut[::-1]:
        add("r_out", pt(RN, a - hw)); add("pier", pt(RB, a - hw))
        if a != cut[0]: add("r_in", pt(RB, a + hw)); add("panel", pt(RN, a + hw))
    add("pierS", (11.33, 31.42)); [add("bow", q) for q in BOW[:-1]]
    add("blockSW", BOW[-1]); add("blockS", (XS, 23.20)); add("blockD", (XS, 19.55), DOOR); add("door", (XD, 19.55), DOOR); add("blockL", (XD, 16.70), DOOR); add("blockE", (XS, 16.70), DOOR); add("blockN", (XS, 14.75), DOOR); add("lobbyE", (1.76, 14.75))
    w = b.walls(o.p, o.z, None, BASE, name="base", tint=BT, below=.6, shadow=False, lod=MID); b.shadow(*prism_mesh(simple([q for q in o.p if not (q[0] < 1 and q[1] < 19.6)], .5), 13.4, ZR)); k = lambda n, i=0: o.of(w, n, i)
    lid(b, [(XS, 20.3), (XS, 14.75), (1.9, 14.75), (1.9, 20.3)], DOOR, "roof_membrane", lod=MID)

    # ---------------------------------------------------------------- lawn side: lobby, wall, five glazed bays between limestone piers
    FOOT, SPLIT, HEAD = 15.5, 19.5, 23.31; bars = lambda z0, z1, *z: [(v - z0) / (z1 - z0) for v in z]; leaf = Leaf("g", (), stile=.09, kick=.2, handle="long"); twin = {2: (.05, .16), 3: (.05, .16)}; four = (1, 1, .19, 1, 1)
    kw = dict(cap=(.05, .13), hcap=(.05, .09), glass=GB, depth=.24, mtint=FT, reveal=FR)
    def glass(f, u0, u1, widths, strong, use="classroom", z0=FOOT, low=True):
        """Ground floor and first floor of one bay: tall lights, a low one in front of the floor between them."""
        if low: f.put(Glazing(u1 - u0, SPLIT - z0, cuts(widths), bars(z0, SPLIT, *[z for z in (15.87, 18.1, 18.75) if z > z0 + .1]), mat=FR, strong=strong, use=use, bare=(2,), **kw), (u0 + u1) / 2, z0, use=use)
        f.put(Glazing(u1 - u0, HEAD - SPLIT, cuts(widths), bars(SPLIT, HEAD, 19.82, 20.6, 21.3), mat=FR, strong=strong, use="classroom", bare=(0,), **kw), (u0 + u1) / 2, SPLIT, use="classroom")
    def doors(f, u0, u1, z1, depth=.24):
        """Pair of glass doors in a light frame between two narrow lights, below a taller field of glass."""
        s = (u1 - u0 - 1.86) / 2; f.put(Glazing(u1 - u0, z1 - 15.0, cuts((s, .93, .93, s)), 1, mat=LIGHT, cap=(.07, .14), hcap=(.09, .14), glass=GB, depth=depth, doors={1: leaf, 2: leaf}, use="lobby"), (u0 + u1) / 2, 15.0, use="lobby")
    ret = k("ret"); glass(ret, 1.38, ret.L - .04, (.62, .28, .76), {1: (.05, .16), 2: (.05, .16)}); f = k("bay"); glass(f, .04, along(f, C, 80.86), (1.02, .32, 1.25, 1.32), {1: (.05, .16), 2: (.05, .16)})
    with b.at(*pt(RF, CORNER), 0) as p: p.box(-.05, .05, -.05, .05, FOOT, HEAD, FR, skip="BT", tint=FT, lod=FINE)                                     # glass corner: only a thin post
    for i, (a0, a1) in enumerate(((79.72, 75.87), (74.80, 71.03), (70.02, 65.56), (64.57, 61.0))):
        f = k("bay", i + 1); u0, u1 = along(f, C, a0), along(f, C, a1); m = (u0 + u1) / 2
        if i != 2: glass(f, u0, u1, four, twin, use="lobby" if i else "classroom"); continue
        glass(f, u0, m, (1, 1), {}, use="lobby"); glass(f, m, u1, (1, 1), {}, use="lobby", z0=17.72); doors(f, m, u1, 17.72)                 # third bay between the piers: double door in its right half
        with f.on(m) as p: p.box(-.12, .12, -.02, .14, FOOT, HEAD, FR, skip="BTD", tint=FT, lod=MID)
    # hall of two storeys at the east corner: tall sheets of glass, uprights in pairs
    hall, H0, H1 = (15.77, 18.07, 18.70, 19.94, 20.65, 21.38), 15.5, 23.40; lit = dict(cap=(.06, .16), hcap=(.055, .09), mat=FR, mtint=FT, glass=GB, depth=.17, use="lobby")
    def lobby(f, u0, u1, widths, z0=H0, dbl=()): f.put(Glazing(u1 - u0, H1 - z0, cuts(widths), bars(z0, H1, *[z for z in hall if z > z0 + .15]), strong={q: (.05, .2) for q in dbl}, **lit), (u0 + u1) / 2, z0, use="lobby")
    n = k("lobbyN"); u = 4.56; lobby(n, .05, u, (.55, .25, 1.81, 1.66, .24), dbl=(1, 2, 4)); lobby(n, u, n.L - .06, (1, 1), z0=17.8); doors(n, u, n.L - .06, 17.8, depth=.17); m = (u + n.L - .06) / 2
    with n.on(m) as p: p.box(-1.5, 1.5, -1.25, 0, 18.40, 18.60, LIGHT, skip="B", lod=MID); p.box(-1.5, 1.5, -.12, 0, 18.60, 18.72, FR, skip="B", tint=FT, lod=FINE); p.mark("light", 0, -.6, 18.3, light="spot")
    s = k("lobbyE"); lobby(s, .06, s.L - .05, (.92, .27, 1.4, 1.4, .27, 1.4, 1.4, .27, 1.4, 1.4, .27, .52), dbl=(1, 2, 4, 5, 7, 8, 10, 11))
    with b.at(1.76, 3.68, 0) as p: p.box(-.05, .06, -.05, .06, H0, H1, FR, skip="BT", tint=FT, lod=FINE)
    with s.on() as p: u = s.L - .05; p.quad((u, -.16, H0), (u, 0, H0), (u, 0, H1), (u, -.16, H1), FR, tint=FT, lod=FINE)
    with n.on() as p: p.quad((.05, 0, H0), (.05, -.16, H0), (.05, -.16, H1), (.05, 0, H1), FR, tint=FT, lod=FINE)
    b.quad((1.745, 15.35, 19.4), (1.745, 14.72, 19.4), (1.745, 14.72, ZS + .2), (1.745, 15.35, ZS + .2), BASE, tint=BT, lod=MID)      # wall between the bridge and the corner of the lobby
    # foot of the tower: a door and a small window beside the last bay, one light above another in the north wall, all in light frames
    t = k("towE"); frame = lambda op, u, v, f: (f.put(op, u, v), None)[1]; f = t; f.put(Glazing(.95, 1.85, 1, 1, cap=(.09, .05), mat=LIGHT, glass=GB, depth=.16, use="stair", sill=dict(h=.12, out=.06, mat=CREAM)), 1.40, 21.0); f.put(Door(1.05, 2.5, leaves=1, leaf=Leaf("g", (), stile=.12, kick=.3), mat=LIGHT, use="stair", depth=.16, kind="exit"), 1.40, 15.0)
    f = k("Tl"); f.put(Glazing(1.25, 2.72, 1, [.24], cap=(.08, .05), mat=LIGHT, glass=GB, depth=.16, use="office", sill=dict(h=.14, out=.07, mat=CREAM)), 1.47, 20.68); f.put(Glazing(1.25, 3.35, 1, [.12, .83], cap=(.08, .05), mat=LIGHT, glass=GB, depth=.16, use="office", sill=dict(h=.14, out=.07, mat=CREAM)), 1.47, 15.45)
    for f, us in ((k("Tn"), (2.0, 8.1)), (k("rec"), (2.2, 8.6, 14.85)), (k("WB"), (2.9, 7.1, 11.7))): f.row(Glazing(2.4, 2.4, 2, [.72], cap=(.06, .05), mat=FR, mtint=FT, glass=GB, depth=.16, use="office"), 20.5, us)

    # ---------------------------------------------------------------- main entrance under the bridge: grey granite either side of a recess, pink marble over the doors
    for q in ("blockS", "blockE", "blockN"): k(q).zone(0, 60, "gneiss_swirl", tint=0)
    k("blockD").zone(0, 60, PINK); k("blockL").zone(0, 60, PINK); d = k("door"); d.zone(0, 60, PINK); m = d.L / 2; h = 18.12 - 15.0; leaf = lambda hand: Leaf("g", (), stile=.11, kick=.3, handle="long", hand=hand)
    d.put(Glazing(d.L - .02, h, cuts((.52, .885, .885, .52)), [2.52 / h, 2.62 / h], cap=(.08, .10), hcap=(.08, .10), mat=LIGHT, glass=GB, depth=.10, doors={1: leaf("right"), 2: leaf("left")}, panels={(0, 0): LIGHT, (3, 0): LIGHT}, use="lobby"), m, 15.0, use="lobby")
    with d.on(m, 0) as p: p.box(-m, m, -.05, 0, 18.14, 18.62, PINK, skip="BT", lod=MID); p.box(-m, m, -.05, 0, 18.63, 19.27, PINK, skip="BT", lod=MID); p.letters("CLAUDIA NANCE ROLLINS BUILDING", .15, "sign_dark", x=0, z=18.30, y=-.058, width=2.4)
    b.entrance = tuple(d.point(m, .5)); b.note("The words on the pink marble over the main entrance cannot be read in any photograph; the name of the house is assumed.")

    # ---------------------------------------------------------------- round glass front of the south corner: a fin at every upright, a strong one after the first light and then after every third
    for f in o.all(w, "bow"):
        f.zone(H1 - .02, 60, UP); f.put(Glazing(f.L - .01, H1 - 15.36, 1, bars(15.36, H1, *hall), cap=(0, 0), hcap=(.06, .12), mat=FR, mtint=FT, glass=GB, depth=.02, reveal=FR, use="lobby"), f.L / 2, 15.36, use="lobby", room=77)
    for i, q in enumerate(BOW):
        t = np.asarray(BOW[min(i + 1, 13)], float) - np.asarray(BOW[max(i - 1, 0)], float); rot = np.degrees(np.arctan2(t[1], t[0])); big = i % 3 == 1
        with b.at(*q, 0, rot=rot) as p:
            h, d_ = (.05, .20) if big else (.02, .035); p.box(-h, h, -d_, .03, 15.35, 23.45, FR, skip="BD", tint=FT, lod=FINE); p.quad((-.05, -.12, 15.35), (.05, -.12, 15.35), (.05, -.12, 23.44), (-.05, -.12, 23.44), FR, tint=FT, lod=(1,))
            if i in (3, 6, 9, 12): p.quad((-.009, -.012, 23.47), (.009, -.012, 23.47), (.009, -.012, ZR), (-.009, -.012, ZR), "paint_grey", lod=FINE)                       # joints of the stone lintel
    bow = [f.i for f in o.all(w, "bow")]; w.band(15.22, Profile(0, 0).to(.34, 0).to(.36, .03).to(.36, .10).to(.33, .13).to(0, .14), CREAM, sides=bow, lod=MID, tol=(0, .02, .3)); w.band(14.3, Profile(0, 0).to(.28, 0).to(.28, .92).to(0, .92), "granite", sides=bow, lod=MID, tol=(0, .02, .3))

    # ---------------------------------------------------------------- road side: three windows on each floor between two piers, a grid of steel in front of the upper ones
    lowW = Glazing(1.70, 3.0, 2, [1.54 / 3, 2.23 / 3], cap=(.06, .05), hcap=(.05, .05), mat=FR, mtint=FT, glass=GB, depth=.16, use="office", sill=dict(h=.12, out=.08, mat=CREAM))
    topW = Glazing(1.50, 2.28, 1, 1, cap=(.11, .05), hcap=(.11, .05), mat=FR, mtint=FT, glass=GB, depth=.16, use="office", sill=dict(h=.12, out=.08, mat=CREAM))
    for f in o.all(w, "panel"):
        L = f.L; us = [L / 2 + s * 2.75 for s in (-1, 0, 1)]; f.zone(15.45, 40, CREAM); f.row(lowW, 16.27, us); f.row(topW, 20.90, us)
        joints(f, up=[((a + c) / 2, 15.45, ZR) for a, c in zip(us, us[1:])], level=[(19.8, 0, L), (16.27, 0, L)])
        with f.on() as p:
            p.box(0, L, -.06, 0, 15.35, 15.45, CREAM, skip="BLR", lod=MID)
            for z0, z1, y0, y1, e in ((22.42, 22.57, -.84, -.70, .10), (20.08, 20.40, -.92, -.68, .26)): p.box(-e, L + e, y0, y1, z0, z1, MET, lod=MID)
            for a, c in zip(us, us[1:]): u = (a + c) / 2; p.box(u - .11, u + .11, -1.0, -.92, 18.9, ZR, MET, skip="T", lod=MID)
    # granite foot that steps down with the ground, limestone course over it
    lawn = [f.i for n_ in ("lobbyN", "stoneN", "ret", "bay", "lobbyE") for f in o.all(w, n_)]; stone = [f.i for n_ in ("blockSW", "blockS", "blockD", "door", "blockL", "blockE", "blockN") for f in o.all(w, n_)]
    for f in w:
        if f.L < .5 or f.i in stone: continue
        g = float(np.nanmax(f.ground)); f.zone(0, max(g + .38, 15.0) if f.i in lawn else g + .42, "granite")
    w.band(14.4, Profile(0, 0).to(.18, 0).to(.18, .95).to(0, .95), "granite", sides=lawn, tol=(0, .02, .3)); w.band(15.35, Profile(0, 0).to(.24, 0).to(.24, .11).to(0, .14), CREAM, sides=lawn, tol=(0, .02, .3))
    # stone lintel over the glass of the lawn side
    w.band(23.34, Profile(0, 0).to(.17, 0).to(.17, .44).to(0, .44), CREAM, sides=[f.i for f in o.all(w, "bay")], across=True, tol=(0, .02, .3), lod=MID)
    return w, o


def grace(x, y):
    """Point of the frame of Grace Crum in campus metres."""
    a = np.radians(GC[1]); return GC[0][0] + x * np.cos(a) - y * np.sin(a), GC[0][1] + x * np.sin(a) + y * np.cos(a)


BRIDGE = [(-2.45, 23.58), (-3.93, 23.88), (-5.4, 24.08), (-6.82, 24.17), (-8.2, 24.2), (-9.6, 24.19), (-10.96, 24.07), (-12.3, 23.88), (-13.64, 23.61), (-15.0, 23.28), (-16.42, 22.94), (-17.9, 22.51), (-19.35, 22.01), (-20.8, 21.44), (-22.03, 20.92)]   # foot of the south glass at its joints
YB, YR = 15.2, 14.2                                                         # north side, a straight line: glass, edge of the roof


def bridge(b):
    """Glazed bridge at first-floor level: curved on the south side, straight on the north side, cut off slantwise in front of Grace Crum, from there a lower straight link. Three thick
    steel columns and two thin ones; butterfly roof, lowest along its middle (lidar)."""
    G = lambda x, y: tuple(b.local(grace(x, y))); gy = lambda p: float((np.asarray(b.campus(np.array(p, float))) - GC[0]) @ np.array([-np.sin(np.radians(GC[1])), np.cos(np.radians(GC[1]))]))
    def to_end(p, q, y): a, c = gy(p), gy(q); t = (y - a) / (c - a); return tuple(np.asarray(p, float) + (np.asarray(q, float) - p) * t)     # point of the line p-q in front of Grace Crum
    top, foot, low, band = 26.42, 25.58, 20.60, 19.90; c = np.polyfit(*np.array(BRIDGE).T, 4); x = np.linspace(BRIDGE[0][0], BRIDGE[-1][0], 80)
    S = [(XS, 23.0)] + resample(np.c_[x, np.polyval(c, x)], 14); e = to_end((-10.0, YB), (-20.0, YB), -11.1); N = [e] + [(e[0] + 1.42 * k, YB) for k in range(1, 13)] + [(XE, YB)]
    south = [tuple(q) for q in shift(S, -1.0)]; south[0] = (XS, 24.0); south[-1] = to_end(south[-2], south[-1], -10.75); north = [to_end((-10.0, YR), (-20.0, YR), -10.75), (-8.0, YR), (XE, YR)]; line = south + north; ring = line + [(XE, YS), (XS, YS)]; valley = [(XE, 18.4), tuple(b.local((48, 729.0))), tuple(b.local((58.77, 726.87)))]
    # roof: two gentle slopes down to a valley, the edge a cap with a joint at every other pane, two more steps, a soffit rising outwards and a small bead over the glass
    for side in (south, north[::-1]):
        P = resample(side, 8); Q = resample(valley, 8); g = np.array([[(*p, top - .02), (*q, 26.02)] for p, q in zip(P, Q)]); b.grid(g if side is south else g[:, ::-1], "roof_membrane", lod=MID)
    lid(b, simple(ring, .15), top - .02, "roof_membrane", lod=FAR)
    for p, q in ((south[-1], valley[-1]), (valley[-1], north[0])):              # the butterfly is open at its end: closed under the cap
        V = [(*p, top - .02 if p is not valley[-1] else 26.0), (*q, top - .02 if q is not valley[-1] else 26.0), (*q, top - .01), (*p, top - .01)]; b.poly([v for j, v in enumerate(V) if j < 2 or (p if j == 3 else q) is valley[-1]], "roof_membrane", lod=MID); b.poly([v for j, v in enumerate(V) if j < 2 or (p if j == 3 else q) is valley[-1]][::-1], "roof_membrane", lod=MID)
    edge = Profile(-1.04, -.93).to(-.62, -.97).to(-.55, -.94).to(-.55, -.88).to(-.58, -.86).to(-.58, -.66).to(-.04, -.57).to(0, -.55).to(0, -.385).to(-.02, -.375).to(-.02, -.36).to(0, -.35).to(0, -.21).to(.03, -.20).to(.03, 0).to(-.25, 0)
    b.sweep(line, edge, TP, z=top, tint=TT, lod=FINE); b.sweep(line, Profile(-1.04, -.95).to(-.58, -.95).to(-.58, -.66).to(0, -.56).to(.02, 0).to(-.25, 0), TP, z=top, tint=TT, lod=(1,), curve=30)
    # glass without uprights, dark joints from pane to pane, two rails, a band of metal panels between two ledges
    H = foot - low; E = [S[-1], N[0]]; dark = lambda p, h, z0, z1, y=-.005: p.quad((-h, y, z0), (h, y, z0), (h, y, z1), (-h, y, z1), DK, lod=FINE)
    for path, name in ((S, "bridge, south side"), (E, "bridge, end"), (N, "bridge, north side")):
        end = path is E; W = b.walls(path, foot, band, TP, closed=False, name=name, tint=TT, collide=False, shadow=False, lod=MID)
        for f in W:
            f.put(Glazing(f.L - .008, H, 6 if end else 1, [.65 / H, 4.08 / H], cap=(.04, .006) if end else (0, 0), hcap=(.075, .09), mat=DK, hmat=TP, mtint=TT, glass=GX if path is N else GP, depth=.012, reveal=DK, use="lobby", edge=False), f.L / 2, low, use="lobby", floor=LINK_FLOOR, room=61)
            with f.on() as p: dark(p, .018, low, 24.68); dark(p, .010, 24.68, foot); dark(p, .012, band, low - .06)
        for z, h, out in ((low, .09, .11), (band, .07, .14)): b.sweep(path, Profile(0, -h / 2).to(out, -h / 2).to(out, h / 2).to(0, h / 2), TP, z=z, tint=TT, lod=FINE)
    # underside: a dark gap, a light ring one step back and brushed panels, which run on to the front of Grace Crum
    body_ = [*map(tuple, S), *E[1:], *map(tuple, N[1:])] + [(XE, YS), (XS, YS)]; r1, r2 = 19.70, 19.42; flat = simple(body_, .05); inS = [tuple(q) for q in shift(S, .55)]; inS[0] = (XS, 22.45); inS[-1] = to_end(inS[-2], inS[-1], -11.2); inner = simple(inS, .02) + [to_end((-10.0, 15.75), (-20.0, 15.75), -11.2), (XE, 15.75), (XE, YS), (XS, YS)]
    lid(b, offset_ring(ccw(flat), .05), band - .029, DK, down=True, lod=MID); b.extrude(offset_ring(ccw(inner), -.3), r1 - .02, band - .03, DK, top=False, bottom=False, lod=MID); b.extrude(ccw(inner), r2, r1, TP, top=True, bottom=False, tint=TT, lod=MID); lid(b, inner, r2, "metal_taupe_light", down=True, lod=MID); b.shadow(*prism_mesh(ccw(simple(body_, .4)), r2, top))
    q = simple(body_, .45); r = b.walls(ccw(q), 26.3, r2, TP, name="bridge from afar", tint=TT, collide=False, shadow=False, lod=FAR); lid(b, q, r2, "metal_taupe", down=True, lod=FAR)
    for f in r:
        if f.L > 1 and min(f.a[0], f.e[0]) < XS - .3: pictures(f, .05, f.L - .05, [(20.5, 25.5)], GX if max(abs(f.a[1] - YB), abs(f.e[1] - YB)) < .6 else GP, use="lobby")          # the straight side has the same glass as in the nearer stages
    for t in np.linspace(.05, .95, 15):                                                      # joints of the panels from side to side, a few lamps
        a, c = station(inS, t * length(inS))[0], station(inner[-3:-5:-1], t * length(inner[-3:-5:-1]))[0]; d = unit(c - a); a, c = a + d * .02, c - d * .02; m = np.array([-d[1], d[0]]) * .04; b.quad((*(a + m), r2 - .006), (*(c + m), r2 - .006), (*(c - m), r2 - .006), (*(a - m), r2 - .006), DK, lod=FINE)
    for x, y in ((-3.2, 20.6), (-7.6, 20.4), (-12.0, 19.8), (-16.2, 19.0), (-5.4, 17.6), (-10.0, 17.4), (-14.4, 17.2)):
        b.quad(*[(x + u, y + v, r2 - .01) for u, v in ((-.12, .12), (.12, .12), (.12, -.12), (-.12, -.12))], "lamp_glow", lod=FINE); b.mark("light", x, y, r2 - .12, light="spot")
    cam_ = lambda x, y: tuple(b.local((x, y))); posts = [(cam_(54.85, 725.1), .37), (G(27.9, -11.5), .37), (G(32.1, -11.65), .37), (G(28.1, -10.85), .21), (G(32.3, -11.0), .21)]; POSTS[:] = posts
    for q, rad in posts: g = float(b.ground(*q)); round_post(b, *q, g - .5, r2 + .02, rad, TP, n=(22 if rad > .3 else 16, 9, 3), collar=(g + .62, .010), tint=0, joints=(g + .62,), seam=200)
    b.note("The five columns of the bridge stand where five photographs place them (within about 0.3 m).")
    # the lower link to Grace Crum: straight walls that draw a little together towards the tower (lidar and photograph rsph2/003), the ceiling of the passage hangs lower
    A, B, D, E_ = G(33.15, -11.1), G(32.05, -1.2), G(27.6, -1.2), G(26.75, -11.1); lo = 20.62; h = 24.59 - lo
    for p, name in (((A, B), "link, south side"), ((D, E_), "link, north side")):
        f = b.walls(p, 24.95, band, TP, closed=False, name=name, tint=TT, collide=False, shadow=False, lod=MID)[0]; f.put(Glazing(f.L - .1, h, 7, [.70 / h, 3.12 / h], cap=(.045, .03), hcap=(.07, .08), mat=DK, hmat=TP, mtint=TT, glass=GP, depth=.03, reveal=TP, use="lobby"), f.L / 2, lo, use="lobby", floor=LINK_FLOOR, room=62)
        f = b.walls(p, 24.95, band, TP, closed=False, name=name + " from afar", tint=TT, collide=False, shadow=False, lod=FAR)[0]; pictures(f, .05, f.L - .05, [(20.62, 24.5)], GP, use="lobby")
        with f.on() as q: [q.quad((u - .01, -.004, band), (u + .01, -.004, band), (u + .01, -.004, lo - .03), (u - .01, -.004, lo - .03), DK, lod=FINE) for u in (f.L * k / 7 for k in range(1, 7))]
    b.walls([B, D], 24.95, band, "metal_panel_dark", closed=False, name="end of the link at Grace Crum", collide=False, shadow=False); lid(b, [A, B, D, E_], 24.98, "roof_membrane"); lid(b, [A, B, D, E_], band, DK, down=True); [b.sweep(p, Profile(0, -.32).to(.22, -.28).to(.24, 0).to(-.2, 0), TP, z=24.99, tint=TT, lod=ALL) for p in ([A, B], [D, E_])]
    box_ = ccw([G(32.72, -11.1), G(31.72, -1.2), G(27.95, -1.2), G(27.2, -11.1)]); b.extrude(box_, 19.36, band - .01, TP, top=False, bottom=False, tint=TT, lod=MID); lid(b, box_, 19.36, LIGHT, down=True, lod=MID)
    for y in np.arange(-10.2, -1.5, 1.42): a, c = G(27.4, y), G(32.4, y); d = unit(np.subtract(c, a)); m = np.array([-d[1], d[0]]) * .012; b.quad((*(np.array(a) + m), 19.354), (*(np.array(c) + m), 19.354), (*(np.array(c) - m), 19.354), (*(np.array(a) - m), 19.354), DK, lod=FINE)
    b.shadow(*prism_mesh([A, B, D, E_], band, 25.0))


def trellis(b):
    """Canopy along the lawn front: a steel beam on pairs of round posts, tapered fins to both sides, thin purlins and glass on top. It ends in front of the west corner of the tower;
    beside the tower it is only half as deep."""
    R, z0, z1, mat, a0, a1, aT = 79.48, 19.11, 19.36, MET, 87.6, 54.6, 59.95; b.sweep(arc(C, R, a0, a1, 24), Profile(-.165, 0).to(.165, 0).to(.165, .25).to(-.165, .25).to(-.165, 0), mat, z=z0, lod=ALL, tol=(0, .04, .3), path_tol=(0, .08, .3))
    mids = [85.31 - M * k for k in range(7)]; fins = [(m + v, v) for m in mids for v in (.22, -.22, -1.3575, -2.495, -3.6325)] + [(86.67, 0), (87.56, 0)]
    for a, v in fins:
        if a < a1: continue
        c = np.array(pt(R, a)); t = np.radians(a); o = np.array([np.cos(t), np.sin(t)]); s = np.array([-o[1], o[0]]) * .04
        for d, L in ((-1, 1.75), (1, 2.20)):                                                    # .19 m high at the beam, .09 m at the tip, level on top with the beam
            if d > 0 and a < aT: continue
            p, e = c + o * d * .16, c + o * d * L; lo0, lo1 = z1 - .19, z1 - .09; V = np.array([[*(p - s), lo0], [*(p + s), lo0], [*(p + s), z1 - .004], [*(p - s), z1 - .004], [*(e - s), lo1], [*(e + s), lo1], [*(e + s), z1 - .004], [*(e - s), z1 - .004]]); f = [(0, 4, 7, 3), (5, 1, 2, 6), (4, 5, 6, 7), (1, 5, 4, 0), (3, 7, 6, 2)]
            for g in f: b.quad(*V[list(g[::-1] if d < 0 else g)], mat, lod=FINE)
            if v in (.22, -1.3575, -3.6325): b.quad(*V[[3, 7, 4, 0] if d < 0 else [0, 4, 7, 3]], mat, lod=(1,))
    zg, r0, r1 = 19.48, 78.40, 81.53
    for r in (78.46, 78.78, 79.67, 80.29, 80.87, 81.47):                                        # purlins between fins and glass
        b.sweep(arc(C, r, a0, a1 if r < 79.7 else aT, 22), Profile(-.02, 0).to(.02, 0).to(.02, .10).to(-.02, .10).to(-.02, 0), DK, z=z1, lod=FINE)
    for n, e, lod in ((24, .03, FINE), (12, .0, (1,))):
        for k in range(n):
            a, c = (a0 + (a1 - a0) * v / n for v in (k, k + 1)); q0, q1 = r0, r1 if c >= aT else 79.75
            b.poly([(*pt(q0, a - e), zg), (*pt(q0, c + e), zg), (*pt(q1, c + e), zg), (*pt(q1, a - e), zg)][::-1], "glass_clear", tint=128, lod=lod)
    lid(b, [pt(r0, v) for v in np.linspace(a0, a1, 5)] + [pt(79.75, a1), pt(79.75, aT), pt(r1, aT)] + [pt(r1, v) for v in np.linspace(68, a0, 3)], zg, "glass_clear", tint=128, lod=FAR)
    for m in mids[:-1]:
        for s in (-.22, .22): x, y = pt(R, m + s); g = float(b.ground(x, y)); round_post(b, x, y, g - .4, z0 + .02, .105, mat, n=(12, 4, 0), collar=(15.73, .015))


LINE = [(21.90, 768.53), (21.93, 768.41), (22.18, 767.43), (22.52, 766.48), (22.95, 765.56), (23.48, 764.70), (24.08, 763.89), (24.77, 763.15), (25.53, 762.48), (26.35, 761.89), (27.23, 761.38), (28.15, 760.97), (29.11, 760.65), (30.09, 760.43), (31.10, 760.30), (33.20, 760.05), (35.00, 759.25), (36.60, 758.10),
        (38.80, 756.35), (40.70, 754.30), (42.40, 751.90), (43.80, 749.50), (45.20, 746.50), (46.30, 743.50), (47.30, 739.50), (47.90, 736.90), (48.40, 734.10), (48.51, 733.50)]                      # campus metres

POSTS = []                                                                                      # columns of the bridge, (point, radius) in local metres


def terrace(b):
    """Raised terrace round the south corner behind a low curved wall with the name of the school, steps down to the drive, the big column; paved apron before the entrance."""
    z = lambda x, y: 14.86 + .003 * float(np.clip(.4 - x, 0, 3.2)); PV = "walk_concrete"; CT = 4; FL, MO = "step_granite_dark", "concrete_smooth"; seam = {-.83: 14.995, -2.75: 14.87}      # the seam with the floor under the bridge
    wall = [(-2.6, 27.5), (-1.95, 28.65), (-1.25, 29.54), (-.3, 30.42), (.69, 31.21), (1.7, 31.98), (2.76, 32.67), (3.7, 33.22), (4.61, 33.70), (5.45, 34.10), (6.17, 34.40), (7.7, 34.88), (9.25, 35.13), (10.81, 35.22), (12.6, 35.24), (12.8, 35.24)]
    # floor of blue-grey granite flags .60 m square in straight rows (photographs rsph/004, 018, rsph2/006) between the glass, the pier and the wall, level with the top of the wall; the steps start beside the pier
    face = [(XS, 23.3), (.75, 23.15), *BOW[::-1], (11.30, 31.45), (11.75, 31.45)]; rim = [tuple(q) for q in shift(wall, -.38)]
    ring = ccw(face + ([(-2.75, 23.3), (-2.75, 26.6)] + rim[:-1] + [(11.75, 34.85)])[::-1]); T = earcut2([np.array(ring)]); V = [(x, y, seam.get(round(x, 2), z(x, y)) if abs(y - 23.3) < .01 else z(x, y)) for x, y in ring]; BED = .018; low = lambda V: [(*q[:2], q[2] - BED) for q in V]; b.tris(low(V), T, MO, lod=FINE, uv=np.array(ring), tint=0); b.tris(V, T, FL, lod=COARSE, uv=np.array(ring), tint=100); b.collide(V, T); parts = [(V, T)]
    with b.at(lod=MID): b.garden_wall(shift(wall, -.2), [z(*q) + .012 for q in wall], "limestone_dressed", thick=.4, coping=.07, coping_mat=CREAM, over=.015)
    far_ = [wall[0], wall[4], wall[8], wall[-1], (12.8, 34.84)]; [b.quad((*q, z(*q) - 1.3), (*r, z(*r) - 1.3), (*r, z(*r)), (*q, z(*q)), "limestone_dressed", lod=FAR) for q, r in zip(far_[1:], far_[:-1])]
    rail = [(x, y, z(x, y)) for x, y in shift(wall, -.33)[1:-1]] + [(11.6, 34.9, 14.86)]; [b._fence_collide(np.asarray(q, float), np.asarray(r, float), .92) for q, r in zip(rail, rail[1:])]
    with b.at(lod=FINE) as p: p.handrail(rail, h=.92, r=.022, mat="metal_taupe", kind="pipe", post=1.9)
    thin = [rail[i] for i in sorted({0, len(rail) // 4, len(rail) // 2, 3 * len(rail) // 4, len(rail) - 2, len(rail) - 1})]
    for q, r in zip(thin, thin[1:]):
        for s_ in (1, -1): b.quad(*[(*(q if (j == 0) == (s_ > 0) else r)[:2], (q if (j == 0) == (s_ > 0) else r)[2] + u) for j, u in ((0, .89), (1, .89), (1, .94), (0, .94))], "metal_taupe", lod=(1,))
    # rose marble band with the name of the school, read from left (west) to right; larger initials
    for (p0, p1), words in (((12.6, 10.81), ("ROLLINS",)), ((10.81, 9.25), ("SCHOOL", "OF")), ((9.25, 7.7), ("PUBLIC",)), ((7.7, 6.17), ("HEALTH",))):
        on = lambda x: np.array([x, np.interp(x, [q[0] for q in wall], [q[1] for q in wall])]); A, B = on(p0), on(p1); L = float(np.hypot(*(B - A)))
        with b.at(*A, 0, rot=float(np.degrees(np.arctan2(*(B - A)[::-1])))) as p:
            p.quad((0, -.03, 14.42), (L, -.03, 14.42), (L, -.03, 14.785), (0, -.03, 14.785), "granite_pink", lod=MID)
            full = {"ROLLINS": (.24, 1.16), "SCHOOL": (.22, .80), "OF": (0, .30), "PUBLIC": (.21, .92), "HEALTH": (.27, .94)}; x = (L - sum(full[q][0] + full[q][1] for q in words) - .16 * (len(words) - 1)) / 2
            for q in words:
                big, rest = full[q]
                if big: p.letters(q[0], .255, "sign_dark", x=x + big / 2, z=14.475, y=-.037, width=big * .92); x += big + .015
                p.letters(q[1:] if big else q, .195, "sign_dark", x=x + rest / 2, z=14.475, y=-.037, width=rest); x += rest + .16
    for x in (5.2, 3.8, 1.25, -.4):                                                             # small lamps in the face of the wall
        i = max(k for k in range(len(wall)) if wall[k][0] <= x); q, r = np.array(wall[i]), np.array(wall[i + 1]); c = q + (r - q) * (x - q[0]) / (r - q)[0]
        with b.at(*c, 0, rot=float(np.degrees(np.arctan2(*(q - r)[::-1])))) as p: p.box(-.13, .13, -.02, 0, z(*c) - .23, z(*c) - .15, "lamp_glow", skip="B", lod=FINE)
    # five steps beside the pier, down to the west
    with b.at(11.75, 33.12, 14.86, rot=90) as p: p.steps(3.5, 5, .186, .36, "step_granite", landing=.02, below=.6)
    for y in (31.65, 34.9): 
        with b.at(lod=FINE) as p: p.handrail([(11.6, y, 14.86), (13.2, y, 14.86 - .186 * 5)], h=.9, r=.021, mat="metal_taupe", end=.3)
    round_post(b, 2.84, 31.2, 14.6, ZR + .02, .45, TP, n=(28, 12, 5), collar=(21.96, .05), tint=0, joints=(15.19, 19.2, 20.0), seam=250)
    # apron before the main entrance and under the bridge, meets the plaza
    x0, x1 = -2.75, XS; ap = lambda x: 14.995 - max(x1 - x, 0) * .065; far_y = 14.2                      # blue-grey flags under the bridge, light concrete north of it
    for q, m in (([(1.8, 3.55), (1.8, 14.78), (XS, 14.78), (XS, far_y), (x0, far_y), (x0, 3.55)], PV), ([(XS, far_y), (XS, 16.70), (-.04, 16.70), (-.04, 19.55), (XS, 19.55), (XS, 23.3), (x0, 23.3), (x0, far_y)], FL)):
        r = ccw(q); T = earcut2([np.array(r)]); V = [(x, y, ap(x)) for x, y in r]; [b.tris(low(V) if k == MO else V, T, k, lod=o, uv=np.array(r), tint=t) for k, o, t in (((PV, ALL, CT),) if m == PV else ((MO, FINE, 0), (FL, COARSE, 100)))]; b.collide(V, T); parts.append((V, T))
    # a gentle rim down to the plaza
    fall = lambda d: .06 * min(d, .9) + .12 * max(d - .9, 0); up = lambda x, y: ap(max(x, x0)) - fall(float(np.hypot(max(x0 - x, x - 1.8, 0), max(3.55 - y, y - 27.2, 0)))); top = lambda x, y: ap(max(x, x0)) + .003 + .11 * float(np.hypot(max(x0 - x, x - 1.8, 0), max(3.55 - y, 0))); xr = x0 - 1.5; e = [tuple(q) for q in shift([(-2.6, 27.5), (-1.95, 28.65)], -.38)][0]
    W1 = drape(b, [(x0, 3.55), (x0, far_y), (xr, far_y), (xr, 1.8), (3.0, 1.8), (3.0, 3.55), (1.8, 3.55)], PV, up=up, top=top, dz=.008, crown=(.03, .06), step=.5, hem=.8, walk=True, tint=CT)
    # the same flags on the whole floor under the bridge, up to the curved edge of the forecourt (photograph rsph/018), with a course of mauve ones along its edges (rsph2/006)
    south = [(xr, 28.0), (xr, 22.0), (-4.73, 21.92), (-6.90, 22.27), (-9.59, 22.64), (-11.125, 22.59), (-13.11, 22.265), (-15.03, 21.70), (-16.87, 20.84), (-18.72, 20.04), (-20.54, 19.08), (-21.97, 18.235)]; north = [(x0, far_y), (-6.80, 14.17), (-10.935, 14.15), (-15.23, 14.14), (-16.03, 16.36)]
    # the drawn ground still has the mulch of a tree here that is long gone, a few centimetres high: floor and plaza swell gently over it
    from shapely.ops import unary_union
    pit = b.local(np.array((47.6, 733.75))); hump = lambda x, y: .05 * (lambda t: t * t * (3 - 2 * t))(float(np.clip((2.1 - np.hypot(x - pit[0], y - pit[1])) / .8, 0, 1))); over = lambda x, y: (lambda h: level(b, x, y) + .008 + h if h > 0 else -9)(hump(x, y))
    W0 = drape(b, [(-13.5, 14.2), (-13.5, 12.0), (xr, 12.0), (xr, 14.2)], PV, up=over, dz=.008, step=.42, hem=.1, walk=True, tint=CT); posts = unary_union([Point(q).buffer(r + .012, 10) for q, r in [*POSTS, ((2.84, 31.2), .45)]])
    under = [(x0, 26.6), e, (-2.6, 27.5), (-2.72, 27.72), (-3.1, 28.1), *south, (-21.85, 17.23), (-19.45, 16.58), (-16.70, 15.97), *north[::-1]]; kw = dict(up=lambda x, y: max(up(x, y), over(x, y)), top=top, dz=.008, crown=(.03, .06))
    W4 = drape(b, [(xr, 12.0), (xr, 6.15), (-5.63, 8.64), (-6.88, 10.99), (-7.35, 12.0)], PV, up=over, dz=.008, step=.42, hem=.1, walk=True, tint=CT)      # between the apron and the dark line of stone: the ground module takes this corner, with floors on all sides, for a floor of the model and lowers it
    W5 = drape(b, [(-1.27, 1.80), (-.94, 1.41), (-.55, 1.80)], PV, up=over, dz=.008, step=.42, hem=.1, walk=True, tint=CT)      # the same, a hand wide, where that line crosses the edge of the apron
    W2 = drape(b, under, MO, step=.62, hem=.8, walk=True, tint=0, lod=FINE, sink=BED, **kw); drape(b, under, FL, step=1.86, tint=100, lod=(1,), **kw)      # mortar, the flags lie on it
    f0 = surface(W0, W1, W2, W4, W5, *parts[1:]); on = lambda x, y: float(np.nanmax([level(b, x, y), f0(x, y)]))
    edge = unary_union([course(b, q, .60, "flags_mauve", on, lift=.008, cut=posts) for q in ([(xr, 28.0), (xr, 22.0)], south[1:], [*north[:0:-1][1:], (XS, far_y)], [(-16.03, 16.36), (-15.44, 14.72)])])
    # the dark line of stone that runs from the floor under the bridge past the bowls and round the lawn (photographs rsph/002, rsph2/005, 006)
    strip(b, b.local(np.array(LINE)), .40, "granite_umber", on, lift=.014)
    rise = [(-2.73, 23.31), (-.84, 23.31), (-.80, 23.02), (.75, 22.92), (.95, 23.05), (1.28, 23.67), (1.63, 24.42), (2.12, 25.20), (2.71, 25.88), (3.15, 26.36), (3.1, 26.5), (-2.73, 26.5)]; kw = dict(up=lambda x, y: ap(x) + .002 - (ap(x) - 14.866) * float(np.clip((y - 23.31) / 3.2, 0, 1)), dz=-9)          # the terrace rises to the floor under the bridge
    W3 = drape(b, rise, MO, step=.7, walk=True, tint=0, lod=FINE, sink=BED, **kw); drape(b, rise, FL, step=2.1, tint=100, lod=(1,), **kw)
    terr = Polygon(ring).buffer(0); apr = Polygon([(XS, far_y), (XS, 16.70), (-.04, 16.70), (-.04, 19.55), (XS, 19.55), (XS, 23.3), (x0, 23.3), (x0, far_y)]); floor = Polygon(under).buffer(0)
    f1 = surface(W2, W3, *parts); zf = lambda x, y: (lambda h: h if h == h else max(v for v in (f1(x + s, y + t) for s in (-.02, 0, .02) for t in (-.02, 0, .02)) if v == v))(f1(x, y))
    flagstones(b, terr.union(apr).union(floor).union(Polygon([(-.80, 23.4), (-.80, 23.05), (.80, 22.98), (1.0, 23.4)])).buffer(.004).buffer(-.004).difference(edge).difference(posts), zf, FL, lift=.007)
    # the drawn ground still has a strip of bed at the foot of the low wall
    q = [(-2.6, 27.5), (-1.95, 28.65), (-1.25, 29.54), (-.3, 30.42), (.69, 31.21), (1.7, 31.98)]; drape(b, q + [tuple(v) for v in shift(q, 1.1)][::-1], PV, dz=.012, step=.6, hem=.1, tint=CT)
    landing(b, 7.70, 3.782, .93, 2.7, 14.995, PV, tint=CT); x, y = pt(RF, 66.68); landing(b, x, y, 66.68 - 90, 3.0, 14.995, PV, tint=CT); landing(b, 44.2, -11.55, 57.7 - 180 + 360 - 180 + 180, 1.6, 14.995, PV, tint=CT)


def plaza(b):
    """The two floors that the model draws itself, for the ground module (campus metres): the apron before the entrance and the raised terrace. The rest of the plaza is asked for in
    claudia-rollins_terrain.json and grace-rollins_terrain.json."""
    for q in ([(-2.75, 3.55), (1.8, 3.55), (1.8, 14.78), (XS, 14.78), (XS, 23.3), (-2.75, 23.3)], [(XS, 23.3), (.75, 23.15), (11.30, 31.45), (11.75, 31.45), (11.75, 34.85), (7.7, 34.5), (3.7, 32.84), (.69, 30.83), (-1.95, 28.27), (-2.75, 26.6), (-2.75, 23.3)]):
        b.paving.append(np.round([b.campus(np.array(p, float)) for p in q], 2).tolist())
    b.foot_ok(12, "the concrete before the lawn front is asked for in .cache/work/centre/claudia-rollins_terrain.json")
    b.foot_ok(4, "the glass of the lobby and of the class rooms starts on a stone plinth 0.5 m above the plaza: photographs rsph/001, rsph/007, rsph2/005")


def build():
    b = Building("claudia-rollins", "Claudia Nance Rollins Building", osm=["way/167782415"], origin=(44.1, 749.3), angle=165, floors=F); b.thrift = "far"
    w, o = body(b); roof(b); under_eaves(b); attic(b, o); base(b); far(b); bridge(b); trellis(b); terrace(b); plaza(b)
    return b


if __name__ == "__main__": build().save(budget=(56700, 8630, 1700), check="--check" in sys.argv)                  # with the allowance of the roof file: 60 000, 9 000, 1 800
