"""Winship Cancer Institute, what lies behind the ridge: the well in the roof with its two level floors, the deep yard between them, and the white house in the western hip.
Heights from the lidar of 2018 (.05 m), plan from it and from the aerial photographs of June 2024 and October 2025 (.2 m). The machines themselves stand in tools/buildings/roofs/winship.json."""
from kit import *
import _winship_parts as parts

X0, X1, Y0, Y1 = 10.3, 77.5, 10.75, 18.87                  # the opening in the tiles
D0, D1, ZT = 30.55, 47.80, 44.10                           # east and west side of the deep yard; upper edge of the white rim
GREY, FLOOR = "metal_panel_light", "roof_membrane"
floor = lambda y: 41.68 - .0233 * (y - Y0)                 # both floors fall a hand's breadth to the south
low = lambda y: 36.66 - .018 * (y - Y0)


def well(b):
    r = [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]
    b.sweep(r, Profile(-.02, -.10).to(.06, -.10).to(.06, .06).to(-.34, .06).to(-.34, -.10), "paint_white", z=ZT, closed=True, lod=MID, min_out=(0, 0, 0), bevel=0)
    for a, c in zip(r, r[1:] + r[:1]): b.quad((*c, 41.4), (*a, 41.4), (*a, ZT), (*c, ZT), "stucco_ivory", tint=140)      # cream like the fronts (aerials of June 2024)
    flat = lambda x0, x1, z, mat, **k: b.quad((x0, Y0, z(Y0)), (x1, Y0, z(Y0)), (x1, Y1, z(Y1)), (x0, Y1, z(Y1)), mat, **k)
    flat(X0, D0 - .5, floor, FLOOR, tint=34); flat(D1 + .5, X1, floor, FLOOR, tint=34); flat(D0, D1, low, "roof_gravel", tint=96, lod=MID); flat(D0 - .5, D1 + .5, lambda y: 41.0, "roof_membrane_grey", tint=40, lod=FAR)
    q = [(D0, Y0), (D1, Y0), (D1, Y1), (D0, Y1)]
    for i, (a, c) in enumerate(zip(q, q[1:] + q[:1])): b.quad((*c, 36.4), (*a, 36.4), (*a, 41.94 if i % 2 else 41.40), (*c, 41.94 if i % 2 else 41.40), GREY, tint=110, lod=MID)
    for x0, x1 in ((D0 - .5, D0), (D1, D1 + .5)): b.box(x0, x1, Y0, Y1, 41.4, 41.94, GREY, skip="DFB" + ("R" if x0 < 40 else "L"), top="paint_white", bevel=0, lod=MID)        # kerbs of the yard
    # a ledge along the northern wall, seen by the lidar in every cell: over the floors at 42.85, in the yard at 40.39 (a gutter or a covered line of pipes, a guess)
    for x0, x1, z in ((X0, D0 - .5, 42.85), (D1 + .5, X1, 42.85), (D0, D1, 40.39)): b.box(x0, x1, Y0, Y0 + .42, z - .30, z, GREY, skip="LRF", tint=150, bevel=0, lod=MID)


def hip_house(b):
    """White box in the western hip with a level roof behind a low edge, louvres to the west"""
    x0, x1, y0, y1 = 80.35, 85.6, 9.55, 19.6; r = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; z = 42.23
    b.box(x0, x1, y0, y1, 37.6, z, GREY, skip="TD", tint=150, bevel=0); b.quad(*[(*p, 42.06) for p in r], "roof_membrane", tint=16)
    for q0, q1, v0, v1 in ((x0, x1, y0, y0 + .22), (x0, x1, y1 - .22, y1), (x0, x0 + .22, y0 + .22, y1 - .22), (x1 - .22, x1, y0 + .22, y1 - .22)): b.quad((q0, v0, z), (q1, v0, z), (q1, v1, z), (q0, v1, z), "paint_white", lod=MID)
    i = [(x0 + .22, y0 + .22), (x1 - .22, y0 + .22), (x1 - .22, y1 - .22), (x0 + .22, y1 - .22)]
    for a, c in zip(i, i[1:] + i[:1]): b.quad((*c, 42.05), (*a, 42.05), (*a, z), (*c, z), "paint_white", tint=100, lod=FINE)
    with b.at(x1, 14.65, 0, rot=90) as p: p.quad((-4.4, -.02, 39.3), (4.4, -.02, 39.3), (4.4, -.02, 41.8), (-4.4, -.02, 41.8), "louver", lod=MID); p.frame(-4.5, 4.5, 39.2, 41.9, .1, -.05, -.0, GREY, lod=FINE)


def tower_top(b):
    """The flat top of the tower's hipped cap: a white rim round something grey, 1.9 by 2.1 m (aerial of October 2025), a hatch or a louvre"""
    x, y = 53.585, 1.475; b.box(x - 1.02, x + 1.02, y - 1.3, y + 1.3, 48.4, 48.74, "paint_white", skip="D", bevel=0, lod=MID); b.box(x - .62, x + .62, y - .85, y + .85, 48.74, 48.80, "roof_membrane_grey", skip="D", bevel=0, lod=MID, tint=110)


def canopy_top(b, tx0, tx1, ty0):
    """The glass canopy from above. Printed white and thick as it is, it lies there as a flat pale green, a little brighter than the roofs, in both photographs from the air of June 2024. Sheets that only look up, two centimetres
    over the panes: from below one sees the milky panes of canopy() as before."""
    p = parts; (x0, x1), (y0, y1) = p.GX, p.GY; B = p.BARS; m = "spandrel_mint"; h = lambda x, y, d: (x, y, p.pane(x, y) + d)
    X = [x0, *[(B[i] + B[i + 1]) / 2 if i in (6, 13) else B[i] for i in range(len(B)) if i not in (7, 14)], x1]; Y = [y0, -6.9, -4.73, -2.55, y1]; g = .022
    for a, c in zip(X[:-1], X[1:]):
        cells = [(a, c, Y[0], Y[1]), (a, c, Y[1], Y[2]), (max(a, tx0), min(c, tx1), Y[2], ty0)] + [(*q, u, v) for q in ((a, min(c, tx0)), (max(a, tx1), c)) for u, v in ((Y[2], Y[3]), (Y[3], Y[4]))]
        for a1, c1, u, v in cells:
            if c1 - a1 > .1: b.quad(h(a1 + g, u + g, .02), h(c1 - g, u + g, .02), h(c1 - g, v - g, .02), h(a1 + g, v - g, .02), m, tint=205, lod=FINE)
    for a, c, v in ((x0, tx0, y1), (tx0, tx1, ty0), (tx1, x1, y1)): b.quad(h(a, y0, .05), h(c, y0, .05), h(c, v, .05), h(a, v, .05), m, tint=200, lod=COARSE)
