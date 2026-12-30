"""The white pavilion on the island between Asbury Circle and Cox Bridge, OSM way/51311045: an open timber shelter.

Frame: x runs along the long side that faces the brick oval (towards SSE), y towards Cox Bridge, z = world height; origin = middle of the map outline.
MEASURED: lidar of 2018: low hip roof 6.35 x 3.85 m, eaves at 1.28, ridge at 1.8, floor at -1.0, jump of half a metre in the ground at the front and at the left end.
READ from the one photograph that shows it (euh/022.jpg, December 2012, 54 m away, half behind trees; camera solved on the hospital behind it, posts within 3 px = 15 cm):
two rows 2.45 m apart, each of five posts every 1.13 m, broad ones at both ends and in the middle, thin ones between, pointed heads (springing 1.7 m, point 2.0 m above the floor), eaves 60 cm out,
roof without a pattern, low planter of grey blocks in front, a low grating or bench back at the rear.
GUESSED: roof covering, floor, benches, the rear row's thin posts, the planter round the left corner (there the lidar has its jump).  
ROOF AND REAR SIDES (December 2026): the orthophoto of October 2025 and three oblique photographs of June 2024 show one white rectangle of 6.3 x 3.7 m (reflectance .44 to .54) like the white sheets on
the buildings round it, no seam and nothing on it; so the covering is a plain white sheet. The side towards Cox Bridge was never photographed: it repeats the front, with two benches."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, ".."), HERE]
import numpy as np
from kit import *

W, ROOF, F = "paint_white", "roof_membrane", -1.00
CX, CY, BAY, ROW = .72, .22, 1.135, 1.22                                                     # middle of the roof, distance of the posts, half the distance of the rows
EAVE, SOFFIT, HEAD, SPRING = 1.28, 1.17, 1.05, .71                                           # covering at the eaves, underside, foot of the beam, springing of the pointed heads
rect = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
PAD = rect(-2.12, 3.56, -1.55, 1.99)


def head(p, w, t=.06):
    """Board with a pointed head between two posts, w wide, centred on the local origin, its plane along local x."""
    a = w / 2; A = [(u * a, SPRING + v * (HEAD - .03 - SPRING)) for u, v in ((-1, 0), (-.97, .34), (-.88, .56), (0, 1), (.88, .56), (.97, .34), (1, 0))]; ring = [(-a, HEAD), *A, (a, HEAD)]
    for s in (-1, 1): p.poly([(x, s * t / 2, z) for x, z in (ring if s < 0 else ring[::-1])], W, lod=MID)
    g = np.array([[(x, s * t / 2, z) for x, z in A] for s in (1, -1)]); p.grid(g, W, uv=np.stack([g[..., 0], g[..., 1]], 2), sharp_v=[2, 3, 4], lod=FINE)


def bench(p, w):
    """Boards on a steel frame with a slatted back, front at y = 0, seat 45 cm."""
    for k in range(4): p.box(-w / 2, w / 2, .02 + k * .105, .115 + k * .105, .40, .44, "wood_weathered", lod=FINE)
    for k in range(3): p.box(-w / 2, w / 2, .47, .495, .50 + k * .11, .59 + k * .11, "wood_weathered", lod=FINE)
    p.box(-w / 2, w / 2, .02, .43, .40, .44, "wood_weathered", skip="D", lod=(1,)); p.box(-w / 2, w / 2, .47, .495, .50, .81, "wood_weathered", lod=(1,))
    for x in (-w / 2 + .18, w / 2 - .18): p.box(x - .025, x + .025, .04, .09, 0, .40, "paint_charcoal", skip="TD", lod=MID); p.box(x - .025, x + .025, .42, .47, 0, .80, "paint_charcoal", skip="D", lod=MID); p.box(x - .025, x + .025, .09, .42, .35, .40, "paint_charcoal", lod=FINE)
    p.collide_box(-w / 2, w / 2, 0, .5, 0, .8); [p.mark("seat", x, .20, .44, d=(0, -1, 0)) for x in (-w / 4, w / 4)]


def build():
    b = Building("asbury-pavilion", "Shelter at Asbury Circle", osm=["way/51311045"], origin=(82.2225, 111.2475), angle=-72.49, floors=(F,)); b.services = None; b.thrift = "far"
    X = [CX + BAY * k for k in (-2, -1, 0, 1, 2)]; Y = (CY - ROW, CY + ROW); r = rect(CX - 3.175, CX + 3.175, CY - 1.925, CY + 1.925); e = rect(CX - 3.15, CX + 3.15, CY - 1.9, CY + 1.9); H = [.24, .06, .24, .06, .24]
    b.deck(PAD, F - .9, F, "concrete_smooth")
    for x, h in zip(X, H):                                                                   # broad posts at the ends and in the middle, thin ones between
        for y in Y:
            d = .10 if h > .1 else .06; b.box(x - h, x + h, y - d, y + d, F, SOFFIT, W, skip="TD", tint=140, collide=True, lod=ALL)
            if h > .1: b.box(x - h - .018, x + h + .018, y - d - .018, y + d + .018, F, F + .15, W, skip="D", tint=140, lod=FINE); b.box(x - h - .014, x + h + .014, y - d - .014, y + d + .014, SPRING - .035, SPRING + .035, W, tint=140, lod=FINE)
    for y in Y:                                                                              # beams and pointed heads of the long rows, then of the ends
        b.box(X[0] + .24, X[-1] - .24, y - .055, y + .055, HEAD, SOFFIT, W, skip="T", tint=136, lod=MID)
        for k in range(4):
            x0, x1 = X[k] + H[k], X[k + 1] - H[k + 1]
            with b.at((x0 + x1) / 2, y, 0) as p: head(p, x1 - x0)
    for x in (X[0], X[-1]):
        b.box(x - .055, x + .055, Y[0] + .10, Y[1] - .10, HEAD, SOFFIT, W, skip="T", tint=136, lod=MID)
        with b.at(x, CY, 0, rot=90) as p: head(p, 2 * ROW - .20)
    b.roof(r, z=EAVE, pitch=float(np.degrees(np.arctan(.52 / 1.925))), mat=ROOF, tint=112)
    b.extrude(e, SOFFIT, EAVE - .01, W, top=False, tint=136); b.poly([(x, y, SOFFIT) for x, y in e][::-1], W, tint=136)
    for x in (X[1], X[3]):
        with b.at(x, CY + ROW - .62, F) as p: bench(p, 1.75)
    # planter of grey blocks round the left corner of the front
    top, t, zb, x0, y0, xr = F - .02, .30, F - .06, PAD[0][0], PAD[0][1], 1.45
    ring = lambda o: [(-3.40 - o, 1.15 + o), (-3.40 - o, -2.75 - o), (xr + o, -2.75 - o), (xr + o, y0), (xr - t - o, y0), (xr - t - o, -2.75 + t + o), (-3.40 + t + o, -2.75 + t + o), (-3.40 + t + o, 1.15 - t - o), (x0, 1.15 - t - o), (x0, 1.15 + o)]
    b.extrude(ring(0), -2.5, top - .07, "granite_ashlar", top=False, collide=True, skip=(3,), tint=108); b.extrude(ring(.025), top - .07, top, "step_stone", bottom=True, skip=(3,))
    bed = [(-3.40 + t, 1.15 - t), (-3.40 + t, -2.75 + t), (xr - t, -2.75 + t), (xr - t, y0), (x0, y0), (x0, 1.15 - t)]; q = [(x, y, zb) for x, y in bed]; b.poly(q, "mulch_pine"); b.collide(q, [[1, 2, 3], [1, 3, 4], [1, 4, 5], [1, 5, 0]])
    b.foot_ok(12, "open shelter: posts, benches and a roof, no rooms and no doors", .5, .33, 4)
    b.note("Shelter at Asbury Circle (way/51311045): posts, pointed heads and planter read from one distant picture of 2012; roof covering, floor, benches and the rear side are guessed.")
    return b


if __name__ == "__main__": build().save(budget=(4000, 900, 170), check="--check" in sys.argv)
