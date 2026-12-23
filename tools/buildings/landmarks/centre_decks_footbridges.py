"""Two open concrete footbridges, one above the other, between the Gambrell and the Lowergate East parking decks (OSM way 41169861, which knows only one of them).

MEASURED. Upper bridge: axis, direction, width 3.48 m, rims 0.38 m above the floor and about 0.3 m wide, floor climbing by 5 % from 20.24 at Gambrell to 20.86 at Lowergate East: lidar of 2023, 90 returns,
2 cm. Lower bridge: three returns that passed the edge of the upper one (rim 17.62-17.68, that is 3.05 m deeper, axis at most 0.1 m farther west) and its western edge in the aerial picture.
SEEN from the air only: light concrete, no columns, no roof. No photograph shows the bridges from the side.
GUESSED: rims as the tops of edge beams of the same height as the parapets of the decks, floor as a double tee, ledger beams at the walls, scuppers. The railing is guessed after the one of the roofed bridge
next door: none of the 60 returns from the rims met it, while the wide rails on the roofs of the decks show in every tenth return, so it consists of thin tubes.
The floors lie between the parking levels of the game (17.10 and 20.20 at Gambrell, 17.85 and 20.95 at Lowergate East): 0.04 m below the measured height at Gambrell, 0.09 m above it at Lowergate East.

Frame: x along the bridges from the wall of the Gambrell deck (0) to the wall of the Lowergate East deck (12.83), y to the west, heights above 280 m."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _skyways import *
from kit.mesh import box_mesh

b = Building("decks-footbridges", "Footbridges Gambrell Deck - Lowergate East Deck", osm=("way/41169861", "lidar/5612"), origin=(465.475, -27.04), angle=92.594); b.services = None; stand(b)
b.foot_ok(7, "bridges between two houses: nothing of them stands on the ground"); b.foot_ok(12, "bridges between two houses: they need no strip of ground")
L, IN, OUT, RIM, LOW = 12.83, 1.37, 1.74, .38, -.65; X0, X1 = -.05, L + .04; EDGE = [(1.67, LOW), (OUT, -.10), (1.68, RIM), (1.435, RIM), (IN, -.10), (1.44, LOW)]
# The edge beams are thickest at the floor: their faces lean by 7 degrees, so that the packer does not take the two bridges, one above the other, for the wall of a house (convert.mjs, parentWalls)
CONC, TINT, FLOOR, FT, UNDER = "concrete_smooth", 140, "road_concrete", 235, "concrete_smooth"
LINKS = ((17.10, 17.85, .10), (20.20, 20.95, 0.0))                                                    # floor at both ends (sills in the walls of the decks, gen/deck.py), how far west of the axis

TILT = .060                                                                                          # the floor of the Gambrell deck climbs by 6 % to the west along its wall; the first metre and a half of the bridges turns into the level
lift = lambda P, h: np.c_[np.asarray(P, float)[:, :2], np.asarray(P, float)[:, 2] + h(np.asarray(P, float)[:, 0])]
twist = lambda P: P + np.stack([0 * P[..., 0], 0 * P[..., 0], TILT * np.clip((1.6 - P[..., 0]) / 1.25, 0, 1) * P[..., 1]], -1)
for za, ze, dy in LINKS:
    fl = lambda x, a=za, e=ze: a + (e - a) * np.clip(np.asarray(x, float), 0, L) / L
    u = lambda y0, y1, z, x0=X0, x1=X1: np.array([[(x, y + dy, z + float(fl(x))) for y in (y0, y1)] for x in (x0, x1)])
    def beam(ring, x0, x1, mat, caps=True, **kw): P_, I = prism_x([(y + dy, z) for y, z in ring], x0, x1, caps); b.tris(lift(P_, fl), I, mat, crease=8, **kw)      # cross section (y, z) drawn out along the bridge
    def slab(x0, x1, y0, y1, z0, z1, mat, **kw): z = float(fl((x0 + x1) / 2)); b.box(x0, x1, y0 + dy, y1 + dy, z0 + z, z1 + z, mat, bevel=kw.pop("bevel", 0), **kw)
    # ------------------------------------------------ edge beams, floor, double tee
    for s in (-1, 1):
        ring = lambda q: [(s * y, z) for y, z in q][::s]
        (xl, _), (xo, zo), (xt, _), (xi, _), (xn, _), (xb, _) = EDGE; c = .018
        beam(ring([(xb + c, LOW), (xl - c, LOW), (xl, LOW + c), (xo, zo), (xt, RIM - c), (xt - c, RIM), (xi + c, RIM), (xi, RIM - c), (xn, zo), (xb, LOW + c)]), X0, X1, CONC, tint=TINT, lod=FINE)
        beam(ring(EDGE), X0, X1, CONC, caps=False, tint=TINT, lod=COARSE)
        for x in (.004, L - .004):                                                                    # open joint at the walls of the decks
            beam(ring([(y + (.002 if y > 1.6 else -.002), z + (.001 if z > 0 else 0)) for y, z in EDGE]), x - .012, x + .012, "paint_charcoal", caps=False, lod=FINE)
        beam([(.60, -.12), (.66, -.56), (.78, -.56), (.84, -.12)] if s > 0 else [(-.84, -.12), (-.78, -.56), (-.66, -.56), (-.60, -.12)], .25, L - .25, UNDER, caps=False, tint=122, lod=MID)                            # stem
    top = lambda y0, y1, z, xs: twist(np.array([[(x, y + dy, z + float(fl(x))) for y in (y0, y1)] for x in xs]))
    b.grid(top(-IN, IN, 0, (X0, .35, 1.6, X1)), FLOOR, tint=FT, lod=ALL)
    b.grid(u(-IN, IN, -.12), UNDER, flip=True, tint=118, lod=MID); b.grid(u(-IN, IN, LOW + .06), UNDER, flip=True, tint=110, lod=FAR)
    for x0, x1 in ((X0, .25), (L - .25, X1)): slab(x0, x1, -IN - .06, IN + .06, LOW + .04, -.10, UNDER, tint=122, skip="TFB", lod=MID)                     # cross beams at the ends
    for x in (L / 3, 2 * L / 3): slab(x - .007, x + .007, -IN, IN, 0, .003, "paint_charcoal", skip="FBLRD", lod=FINE)
    # the floors of the decks end 0.17 to 0.21 m before the wall line at Gambrell and 0.13 to 0.17 m behind it at Lowergate East: a strip of concrete closes the joint over the whole opening, a plate lies on it
    for xs, hs, yy, hp in (((-.33, -.29, .06), (-.004, .010, .010), (-1.72, 1.75), -.003), ((L - .06, L + .24, L + .28), (.010, .010, .002), (-1.744, 1.732), .003)):
        b.grid(twist(np.array([[(x, y + dy, h + float(fl(x))) for y in (-IN + .01, IN - .01)] for x, h in zip(xs, hs)])), "aluminium", tint=60, lod=FINE)
        b.grid(twist(np.array([[(x, y, hp + float(fl(x))) for y in yy] for x in ((-.28, -.03) if xs[0] < 0 else (L + .03, L + .22))])), FLOOR, tint=FT, lod=ALL)
    for x0, x1, z in ((.01, .36, za), (L - .36, L - .01, ze)):                                        # ledger from pier to pier, on which the beams lie
        q = [(x0 + .03, z + LOW - .36), (x1 - .03, z + LOW - .36), (x1 + .03, z + LOW), (x0 - .03, z + LOW)]; P_, I = prism_y(q, -2.32, 2.32, caps=True); b.tris(P_, I, CONC, crease=8, tint=TINT - 6, lod=MID)
    # ------------------------------------------------ scuppers at the low end, with the streak below them
    for s in (-1, 1):
        x, z = 1.05, float(fl(1.05)); b.pipe([(x, s * (OUT - .02) + dy, z + .055), (x, s * (OUT + .10) + dy, z + .045)], .045, "metal_taupe_light", n=(9, 0, 0), lod=FINE)
        c = np.c_[np.cos(np.arange(10) * np.pi / 5), np.sin(np.arange(10) * np.pi / 5)]; b.poly(np.c_[x + c[:, 0] * .055 * s, s * (IN + .004 + c[:, 1] * .0055) + dy, z + .058 + c[:, 1] * .055], "paint_black", lod=FINE)
        q = np.array([(-.035, -.10), (.035, -.10), (.05, -.34), (.02, -.63), (-.045, -.63), (-.055, -.29)]); b.poly(np.c_[x - q[:, 0] * s, s * (OUT + .004 - (-.10 - q[:, 1]) * .127) + dy, z + q[:, 1]][::-1], CONC, tint=62, lod=FINE)
    # ------------------------------------------------ railing: a thicker tube on five thin ones, posts on the rims
    AT, TOP = np.linspace(.16, L - .16, 9), 1.07
    for s in (-1, 1):
        y = s * 1.55 + dy; tube = lambda z, r, n, **kw: b.pipe([(x, y, z + float(fl(x))) for x in (.05, L - .05)], r, WHITE, n=n, **kw)
        tube(TOP, .026, (9, 4, 0)); [tube(z, .013, (5, 0, 0), lod=FINE, caps=False) for z in (.50, .615, .73, .845, .957)]
        for x in AT: z = float(fl(x)); b.pipe([(x, y, z + RIM), (x, y, z + TOP - .01)], .022, WHITE, n=(7, 0, 0), lod=FINE, caps=False); b.box(x - .055, x + .055, y - .055, y + .055, z + RIM + .001, z + RIM + .012, WHITE, tint=105, skip="D", bevel=0, lod=FINE)
        for l, stripes in ((1, ((.49, .545), (.665, .72), (.84, .895))), (2, ((.66, .76), (1.0, 1.09)))):    # from afar the thin tubes are stripes as white as all together
            for z0, z1 in stripes: G = np.array([[(x, y + e * .08 * (z1 - z0), z + float(fl(x))) for z, e in ((z0, -1), (z1, 1))] for x in (.05, L - .05)]); b.grid(G, WHITE, lod=(l,)); b.grid(G[::-1], WHITE, lod=(l,))
    # ------------------------------------------------ collision, shadow
    box = lambda *q: (lambda m: (lift(m[0], fl), m[1]))(box_mesh(*q))
    G = top(-OUT, OUT, 0, (-.10, .35, 1.6, L + .10)).reshape(-1, 3); b.collide(G, [[k + a for a in t] for k in (0, 2, 4) for t in ((0, 2, 3), (0, 3, 1))]); b.collide_quad(*[(x, y + dy, LOW + float(fl(x))) for x, y in ((-.1, OUT), (L + .1, OUT), (L + .1, -OUT), (-.1, -OUT))])
    for s in (-1, 1):
        y0, y1 = sorted((s * IN, s * OUT)); b.collide(*box(.02, L - .02, y0 + dy, y1 + dy, -.05, 1.10)); b.shadow(*box(0, L, y0 + dy, y1 + dy, LOW, RIM)); y = s * 1.55 + dy
        b.shadow(*box(.05, L - .05, y - .024, y + .024, TOP - .05, TOP)); b.shadow(*box(.05, L - .05, y - .02, y + .02, .72, .78))
    b.shadow(*box(0, L, dy - IN, dy + IN, -.14, 0))

# ------------------------------------------------ two round lamps under the upper bridge, like those under the ceilings of the decks
za, ze, dy = LINKS[1]; c12 = np.c_[np.cos(np.arange(12) * np.pi / 6), np.sin(np.arange(12) * np.pi / 6)]
for x in (L * .3, L * .7):
    z = za + (ze - za) * x / L - .12; b.pipe([(x, 0, z), (x, 0, z - .10)], .19, WHITE, n=(16, 0, 0), lod=FINE); b.poly(np.c_[x + c12[::-1, 0] * .15, c12[::-1, 1] * .15, np.full(12, z - .105)], "lamp_glow", lod=FINE)

b.note("Footbridges between the Gambrell and Lowergate East decks: seen only from the air; guessed are the railing, the beams below the floor and the ledgers at the walls")
if "--hold" in sys.argv: b.slug = "_" + b.slug
b.save(budget=(4000, 1200, 200), check="--check" in sys.argv)
