"""Sunken walk with its stair, the wall of the lawn above it and the two pergolas on the corner of Clifton Road, in front of 1599 Clifton Road.

Frame: x along the walk to the NORTH-EAST (58.23 degrees), y to the NORTH-WEST over the lawn, z up, all heights game heights (NAVD88 - 280); the origin is the south corner of the southern pergola.
MEASURED in the raw lidar of 2018 (tools: every return with its strength and its number): floor, flight, top and both faces of the parapet, line and top of the lawn wall, the solid tops of the seven piers, the arms
that stick out of the slats on both sides, the edges and the height of the slats and the openings in them over the piers. The aerial of 2025 shows the same piers by their shadows and their pale tops.
GUESSED: see remarks(). The ground around it belongs to the terrain (.cache/work/centre/clifton-road-walk_terrain.json)."""
import os, sys

sys.path.insert(0, os.environ.get("EMORY_KIT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import *
from kit.mesh import prism_mesh

WALL, FLOOR, STEP, PIER, STEEL, WOOD, RAIL = "concrete_smooth", "walk_concrete", "step_concrete", "cast_stone", "metal_taupe", "wood_silver", "bronze_dark"

# ---------------------------------------------------------------------------------------------- the walk
SOUTH, SIDE, NORTH = -.72, .12, 1.50          # faces of the walls: parapet along the walk, parapet along the stair, lawn wall
MOUTH, FOOT, LAND, OUT = -1.75, 17.00, 22.04, 22.30        # where the walk begins, first and last riser, edge of the landing
LOW, HIGH, N = 14.20, 17.58, 19               # foot and head of the stair: 19 risers of 0.178 m, treads of 0.28 m (7 and 11 inches)
FX, FZ = (MOUTH, 5.0, 8.0, 13.0, FOOT), (14.15, 14.11, 14.16, 14.16, LOW)
PARAPET = [(MOUTH, 15.05), (2.2, 15.06), (7.4, 16.46), (10.4, 16.47), (15.2, 17.72), (17.5, 17.72)]                    # x and top of the parapet: level, rising, level, rising, level
PT, PEND = 17.72, 26.6                        # top of the parapet along the stair, and where it ends in the lawn under the trees

# ---------------------------------------------------------------------------------------------- the lawn wall: outer face, lawn on the left hand; top; ground before it
LAWN = np.array([(18.2, 18.40, 17.60, 17.42), (12.5, 18.40, 17.66, 17.18), (6.6, 18.38, 17.71, 16.82), (1.6, 18.28, 17.72, 16.52), (-.5, 18.20, 17.75, 16.42), (-1.6, 17.93, 17.78, 16.32), (-2.6, 17.42, 17.80, 16.20), (-3.6, 16.70, 17.80, 16.12),
                 (-4.6, 15.75, 17.80, 16.02), (-5.45, 14.85, 17.80, 15.93), (-6.2, 14.05, 17.80, 15.86), (-6.72, 13.20, 17.80, 15.75), (-6.92, 12.20, 17.80, 15.60), (-6.95, 11.0, 17.80, 15.42), (-6.92, 9.5, 17.80, 15.22), (-6.88, 8.2, 17.80, 15.00),
                 (-6.85, 7.2, 17.80, 14.86), (-6.6, 6.25, 17.80, 14.73), (-6.0, 5.4, 17.80, 14.62), (-5.3, 4.6, 17.80, 14.50), (-4.6, 3.87, 17.80, 14.43), (-3.97, 3.16, 17.80, 14.33), (-3.25, 2.4, 17.80, 14.24), (-2.7, 1.85, 17.80, 14.15), (-2.2, NORTH, 17.80, 14.13),
                 (OUT, NORTH, 17.80, 14.13)])
THICK = .40

# ---------------------------------------------------------------------------------------------- the pergolas: middle line, ends, piers (x0, x1), arms
PZ, AZ, SZ = 21.10, 21.48, 21.87              # tops of the piers, of the arms, of the slats
ONE = dict(c=2.46, x=(0.0, 22.53), piers=((1.05, 2.97), (8.32, 9.20), (13.60, 14.50), (19.72, 21.68)), arms=(1.40, 2.70, 8.76, 14.05, 20.10, 21.35), base=(16.9,) * 4)
TWO = dict(c=17.50, x=(2.25, 20.05), piers=((3.30, 4.05), (9.70, 12.85), (18.45, 19.22)), arms=(3.68, 9.95, 12.55, 18.84), base=(16.2, 16.4, 16.8))
HALF, ARM, SLAT = .94, 2.47, 1.70             # from the middle line: faces of a pier, ends of the arms, ends of the slats


def beside(p, d):
    """The path moved to its left by d, with mitred corners."""
    p = np.asarray(p, float); t = np.diff(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.c_[-t[:, 1], t[:, 0]]; a, c = np.vstack([n[:1], n]), np.vstack([n, n[-1:]]); m = a + c
    return p + m * (2 * d / (m * m).sum(1))[:, None]


def fin(p, x, w, prof, mat, lod):
    """Plate of the width w across x with this outline in y and z (counter-clockwise seen from +x)."""
    q = np.asarray(prof, float); a, c = x - w / 2, x + w / 2; p.poly(np.c_[np.full(len(q), c), q], mat, lod=lod); p.poly(np.c_[np.full(len(q), a), q][::-1], mat, lod=lod)
    for (y0, z0), (y1, z1) in zip(q, np.roll(q, -1, 0)): p.quad((a, y0, z0), (a, y1, z1), (c, y1, z1), (c, y0, z0), mat, lod=lod)


def walk(b):
    """Floor, flight and hand rails."""
    for x0, x1, z0, z1 in zip(FX, FX[1:], FZ, FZ[1:]): b.quad((x0, SOUTH, z0), (x1, SOUTH, z1), (x1, NORTH, z1), (x0, NORTH, z0), FLOOR, lod=MID)
    b.quad((MOUTH, SOUTH, FZ[0]), (FOOT, SOUTH, LOW), (FOOT, NORTH, LOW), (MOUTH, NORTH, FZ[0]), FLOOR, lod=FAR); b.collide_quad((MOUTH, SOUTH, FZ[0]), (FOOT, SOUTH, LOW), (FOOT, NORTH, LOW), (MOUTH, NORTH, FZ[0]))
    b.quad((MOUTH, NORTH, FZ[0]), (MOUTH, NORTH, 13.7), (MOUTH, SOUTH, 13.7), (MOUTH, SOUTH, FZ[0]), FLOOR, lod=FINE)           # edge of the slab towards the pavement
    with b.at(OUT, (SIDE + NORTH) / 2, HIGH, rot=-90) as p: p.steps(NORTH - SIDE, N, (HIGH - LOW) / N, .28, STEP, landing=OUT - LAND, below=.2)
    b.quad((OUT, SIDE, HIGH - .7), (OUT, NORTH, HIGH - .7), (OUT, NORTH, HIGH), (OUT, SIDE, HIGH), STEP, lod=FINE)       # end of the slab under the lawn
    for y in (SIDE + .08, NORTH - .08):       # pipe rails beside both walls: the nosings lie on one line
        q = [(FOOT - .02, y, LOW + (HIGH - LOW) / N), (LAND, y, HIGH)]; b.handrail(q, h=.90, r=.021, mat=RAIL, post=1.7, end=.30, n=(8, 0, 5))


def walls(b):
    """The parapet on the side of the street, the wall of the lawn."""
    x, z = np.array(PARAPET).T; y = SOUTH - .37; near = dict(coping=.09, over=.02)
    with b.lod(MID) as p: p.garden_wall([(a, y) for a in x], z, WALL, thick=.74, base=13.7, **near); p.garden_wall([(FOOT - .05, SIDE - .45), (PEND, SIDE - .45)], PT + .005, WALL, thick=.90, base=13.9, **near)
    for (a, h), (c, g) in zip(PARAPET, PARAPET[1:]):
        for y0, s in ((SOUTH - .74, 1), (SOUTH, -1)): q = [(a, y0, 13.9), (c, y0, 13.9), (c, y0, g), (a, y0, h)][::s]; b.poly(q, WALL, lod=FAR)
        b.quad((a, SOUTH - .74, h), (c, SOUTH - .74, g), (c, SOUTH, g), (a, SOUTH, h), WALL, lod=FAR)
    b.quad((MOUTH, SOUTH, 13.9), (MOUTH, SOUTH - .74, 13.9), (MOUTH, SOUTH - .74, PARAPET[0][1]), (MOUTH, SOUTH, PARAPET[0][1]), WALL, lod=FAR); b.box(FOOT - .05, PEND, SIDE - .90, SIDE, 13.9, PT, WALL, skip="D", lod=FAR)
    face = LAWN[:, :2]
    with b.lod(MID) as p: p.garden_wall(beside(face, THICK / 2), LAWN[:, 2], WALL, thick=THICK, base=13.7, coping=.10, over=.03)
    k = [0, 2, 4, 7, 10, 13, 16, 19, 24, 25]; o, i = face[k], beside(face, THICK)[k]; t = LAWN[k, 2]
    for j in range(len(k) - 1):
        b.poly([(*o[j], 13.9), (*o[j + 1], 13.9), (*o[j + 1], t[j + 1]), (*o[j], t[j])], WALL, lod=FAR); b.poly([(*o[j], t[j]), (*o[j + 1], t[j + 1]), (*i[j + 1], t[j + 1]), (*i[j], t[j])], WALL, lod=FAR); b.poly([(*i[j + 1], 17.2), (*i[j], 17.2), (*i[j], t[j]), (*i[j + 1], t[j + 1])], WALL, lod=FAR)
    b.shadow_box(MOUTH, 8.0, SOUTH - .74, SOUTH, 13.7, 15.4); b.shadow_box(8.0, 17.5, SOUTH - .74, SOUTH, 13.7, 16.6); b.shadow_box(FOOT, PEND, SIDE - .9, SIDE, 13.7, PT); k = [0, 5, 10, 16, 24, 25]; o, i = face[k], beside(face, THICK)[k]
    for j in range(len(k) - 1): b.shadow(*prism_mesh([o[j], o[j + 1], i[j + 1], i[j]], 13.7, 17.7))


def pergola(b, c, x, piers, arms, base, seed):
    """One row of broad piers in the middle; arms of steel lie across their tops and carry four long beams and the slats, which leave the piers open to the sky."""
    r = np.random.default_rng(seed); (a, e), L = x, x[1] - x[0]
    for (p0, p1), z in zip(piers, base):
        b.box(p0, p1, c - HALF, c + HALF, z, PZ, PIER, skip="D", lod=FINE, bevel=.02); b.box(p0, p1, c - HALF, c + HALF, z, PZ, PIER, skip="D", lod=COARSE); b.collide_box(p0, p1, c - HALF, c + HALF, z, PZ); b.shadow_box(p0, p1, c - HALF, c + HALF, z, PZ)
    arm = [(-ARM, AZ - .15), (-HALF, PZ), (HALF, PZ), (ARM, AZ - .15), (ARM, AZ), (-ARM, AZ)]
    for u in arms: fin(b, u, .16, [(c + v, w) for v, w in arm], STEEL, ALL); b.shadow_box(u - .08, u + .08, c - ARM, c + ARM, AZ - .2, AZ)
    for v in (-1.60, -.99, .99, 1.60):        # long beams, their grain along them
        with b.at(a, c + v, 0, rot=-90) as p: p.box(-.04, .04, .03, L - .03, AZ, SZ - .09, WOOD, tint=int(r.normal(122, 8)), lod=MID); p.box(-.04, .04, .03, L - .03, AZ, SZ - .09, WOOD, skip="FB", lod=FAR if abs(v) > 1 else ())
        b.shadow_box(a, e, c + v * .8 - .13, c + v * .8 + .13, SZ - .09, SZ)      # the shadow of the slats: stripes along the roof, as the aerial shows them on the lawn
    n = int(round(L / .30)); open_ = [(p0 - .02, p1 + .02) for p0, p1 in piers]
    for k in range(n + 1):
        u = a + .045 + (L - .09) * k / n; t = int(np.clip(r.normal(132, 13), 96, 168)); two = any(p0 < u < p1 for p0, p1 in open_)
        for y0, y1 in (((-SLAT, -HALF - .10), (HALF + .10, SLAT)) if two else ((-SLAT, SLAT),)): b.box(u - .045, u + .045, c + y0, c + y1, SZ - .09, SZ, WOOD, tint=t, lod=FINE, bevel=0); b.box(u - .045, u + .045, c + y0, c + y1, SZ - .09, SZ, WOOD, skip="FB", tint=t, lod=(1,), bevel=0)
    m = 13                                    # from far away: a fifth as many, five times as broad
    for k in range(m):
        u = a + L * (k + .5) / m; w = L / m * .15
        if any(p0 < u < p1 for p0, p1 in open_): continue
        b.quad((u - w, c - SLAT, SZ), (u + w, c - SLAT, SZ), (u + w, c + SLAT, SZ), (u - w, c + SLAT, SZ), WOOD, lod=FAR); b.quad((u - w, c + SLAT, SZ - .09), (u + w, c + SLAT, SZ - .09), (u + w, c - SLAT, SZ - .09), (u - w, c - SLAT, SZ - .09), WOOD, lod=FAR)


def remarks(b):
    b.foot_ok(12, "walls, stair and pergolas beside a public walk: reached on foot from every side"); b.foot_ok(8, "no house: the walls stand directly in paving and lawn")
    b.note("Walk at 1599 Clifton Road: walls, stair, piers, arms and the height of the slats are measured by laser; guesses are the materials and colours, the section of arms, long beams and slats (the laser gives only how much they cover, about a third), and the hand rails of the stair.")
    b.note("Walk at 1599 Clifton Road: a low rail or wall about 1 m high between the slope and the pavement of Clifton Road shows in the laser survey (campus metres, from (-40.5, 785.1) over (-34.3, 796.5) and (-27.0, 809.1) to the north-east); it is not modelled because nothing says what it is.")


def build():
    b = Building("clifton-road-walk", "Walk and pergolas at 1599 Clifton Road", osm=[], origin=(-43.31, 792.68), angle=58.23, floors=(14.2, 17.6)); b.services = None
    walk(b); walls(b); pergola(b, **ONE, seed=3); pergola(b, **TWO, seed=5); remarks(b)
    ring = [(MOUTH, SOUTH - .37), (FOOT + .25, SOUTH - .37), (FOOT + .25, SIDE - .45), (OUT, SIDE - .45), (OUT, NORTH + THICK / 2), (MOUTH, NORTH + THICK / 2)]; b.pit(ring, 13.95, open=True)
    b.paving.append([np.round(b.campus(p), 2).tolist() for p in ((MOUTH, SOUTH), (FOOT, SOUTH), (FOOT, SIDE), (OUT, SIDE), (OUT, NORTH), (MOUTH, NORTH))])
    return b.save(budget=(9000, 2500, 500), check="--check" in sys.argv)


if __name__ == "__main__": build()
