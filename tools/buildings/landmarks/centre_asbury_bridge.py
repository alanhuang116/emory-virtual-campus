"""Cox Bridge: Asbury Circle in front of Cox Hall, a brick plaza over the ravine. Way 224613291. x along the deck from the south-east end, y toward the ravine (south-west), deck top at -2.20.

MEASURED in the lidar of 2018: deck height, coping of the balustrade (1.10 above the deck, its middle at y = 5.70), south-east planter, the bank. From pictures of August 2025: the edge toward Cox Hall.
SEEN on photographs (.cache/ref/centre/coxhall 015, 018, 019, 027): octagonal planters, granite base wall, cast star panels 2 - 6 - 6 - 2, dark granite piers with lamp posts.
GUESSED: the arch side below the cornice, after Hornbostel's sister bridges of 1915-1920 (nobody publishes a picture of it); see the notes.
Everything north-east of the line NE (sunken court, its wall with coping and railing, canopy, ramp, steps) belongs to Cox Hall."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _bridges import *
import shapely
from shapely.geometry import Polygon, box as rect

Z = -2.20                                                     # the plaza
B, W, S0 = 2.87, .92, -7.45                                   # one panel, one pier, start of the first panel (at the planter); panels 2 - 6 - 6 - 2
PIERS = [S0 + 2 * B, S0 + 8 * B + W, S0 + 14 * B + 2 * W]; END = S0 + 16 * B + 3 * W; CEN = PIERS[1] + W / 2
Y, YI, YO = 5.70, 5.38, 6.02                                  # middle, inner and outer face of the base wall
NE = lambda s: -5.626 - .00887 * s                            # edge toward the sunken court of Cox Hall, rebuilt for August 2025 parallel to the hall (line agreed with its modeller: campus (64.74, 163.17) to (80.31, 142.01))
TOWER = lambda s: -6.65 - .1205 * s                           # edge beside the clock tower
WELL = [(19.262, NE(19.262)), (19.27, -4.80), (22.32, -4.83), (22.28, TOWER(22.28))]  # Cox Hall's stair down to the sunken walk (photographs 001, 011, 015)
RING = [(-1.2, 5.6), (-1.2, -4.9), (-7.0, -4.9), (-7.0, NE(-7.0)), *WELL, (22.5, TOWER(22.5)), (23.49, -13.04), (29.6, -13.04), (29.6, -2.6), (32.5, -1.6), (45.8, 4.7), (45.8, 5.6)]
RIM = [(0, 1), (1, 2), (10, 11), (11, 12), (12, 13), (13, 14)]  # edges that meet the ground
CREAM, GRANITE, DARK, CONC, WALL = "concrete_white", "granite_ashlar", "granite", "concrete_cast", "concrete_stained"


def pieces(g): return [q for q in (g.geoms if hasattr(g, "geoms") else [g]) if q.geom_type == "Polygon" and q.area > .01]


def build():
    D = Bridge(224613291, "asbury-bridge", "Cox Bridge (Asbury Circle)", a=16, b=50); b = D.b; ring = np.array(RING)

    # ------------------------------------------------------------ the plaza
    reg = Polygon(RING); band = rect(-50, 2.45, 90, 2.75)
    for q in pieces(reg.difference(band)): b.poly([(x, y, Z) for x, y in shapely.geometry.polygon.orient(q).exterior.coords[:-1]], "paver_herring")
    for q in pieces(reg.intersection(band)): b.poly([(x, y, Z) for x, y in shapely.geometry.polygon.orient(q).exterior.coords[:-1]], "walk_concrete")
    P = np.c_[ring, np.full(len(ring), Z - .02)]; b.collide(P, earcut2([ring]))
    for i, j in RIM:                                           # the last 0.9 m run down to the drawn ground, which lies 3 to 6 cm lower
        p, q = ring[i], ring[j]; d = q - p; L = np.hypot(*d); out = np.array([d[1], -d[0]]) / L * .9; t = np.linspace(0, 1, max(2, int(L / 1.2)) + 1)[:, None]; a = p + d * t; c = a + out
        zc = np.minimum(b.ground(c[:, 0], c[:, 1]) - .012, Z); G = np.stack([np.c_[c, zc], np.c_[a, np.full(len(a), Z)]], 1); b.grid(G, "paver_herring");
        for k in range(len(a) - 1): b.collide([G[k, 0] - [0, 0, .02], G[k + 1, 0] - [0, 0, .02], G[k + 1, 1] - [0, 0, .02], G[k, 1] - [0, 0, .02]], [[0, 1, 2], [0, 2, 3]])
    U = [(x, 5.75 if y == 5.6 else y) for x, y in RING]
    b.poly([(x, y, Z - .35) for x, y in U[::-1]], "concrete_cast", tint=100)

    # ------------------------------------------------------------ balustrade
    unit = parapet_unit(B, CREAM); wall = [(S0, PIERS[0]), (PIERS[0] + W, PIERS[1]), (PIERS[1] + W, PIERS[2]), (PIERS[2] + W, END)]
    for s0, s1 in wall:
        n = int(round((s1 - s0) / B))
        for i in range(n): b.put(unit, s0 + i * B, Y, Z + .5, col=False)
        b.box(s0, s1, YI, YO, Z - .5, Z + .43, GRANITE, skip="DLR"); b.box(s0, s1, YI - .03, YO + .03, Z + .43, Z + .5, "limestone_plain", skip="LR")
        far_rails(b, (s0, Y, Z + .5), (s1, Y, Z + .5), CREAM, h=.60, foot=.13, top=.17, t=.20, over=.13)
    b.collide_box(S0, END, YI, YO, Z - .6, Z + 1.1)
    for k, s in enumerate(PIERS):
        foot = Z - 1.0 if k == 1 else min(b.ground(s, 7.1), b.ground(s + W, 7.1)) - .6
        b.box(s, s + W, YI - .10, 7.0, Z + .02, Z + 1.10, DARK, skip="D", tint=62); b.box(s, s + W, YO - .3, 7.0, foot, Z + .02, DARK, skip="TF", tint=62) if k != 1 else None
        if k == 1:                                             # over the crown of the arch the pier hangs on a stepped corbel
            for y1, z0, z1 in ((7.0, -.45, .02), (6.78, -.72, -.45), (6.52, -.98, -.72)): b.box(s, s + W, 5.6, y1, Z + z0, Z + z1, DARK, skip="TF", tint=62)
        b.collide_box(s, s + W, YI - .10, 7.0, Z - .6 if k == 1 else foot, Z + 1.1)
        with b.at(s + W / 2, 6.45, Z + 1.10) as p: p.lamp(4.05, kind="globe", mat="paint_black", globe=.21, base=.2, collide=False)
    for s in (-8.2, END + .60):
        with b.at(s, 5.86, Z) as p: planter(p, flowers=("cloth_gold", "cloth_blue"), seed=int(s) + 20)

    # ------------------------------------------------------------ cornice, slab edge, brackets
    F = 5.76; s0, s1 = -2.4, 45.2
    cor = Profile().to(0, -.85).to(.30, -.85).to(.30, -.66).to(.42, -.60).to(.58, -.60).to(.58, -.38).to(.26, -.30).to(0, -.30); cor.p, cor.s = cor.p[1:], cor.s[1:]
    b.sweep([(s1, F), (s0, F)], cor, CONC, z=Z, tol=(0, .03, .25))

    # ------------------------------------------------------------ the arch, its columns and beams
    ys = [5.50, 2.60, -.30, -3.20]; x0, x1 = CEN - 9.4, CEN + 9.4; zb = Z - .75; back = ribs(b, x0, x1, -6.90, zb - .42, ys, CONC)
    for y in ys: b.box(3.2, 31.2, y - .19, y + .19, zb, Z - .35, "concrete_cast", skip="TLR", bevel=0, lod=MID)
    st = [CEN + k * B / 2 for k in range(-10, 11)]
    for x in st:
        b.box(x - .15, x + .15, (-5.4 if x < 18.9 else -4.7 if x < 22.7 else -6.4) if x < 29 else -2.0, 5.3, Z - .68, Z - .35, "concrete_cast", skip="TLR", bevel=0, lod=FINE); bracket(b, x, 5.70, 6.30, Z - .85, .5, CONC)
        on = x0 + .3 < x < x1 - .3; zt = float(back_height(back, x)) if on else None
        if on and zb - zt < .12: continue
        for i, y in enumerate(ys):
            z0 = zt - .08 if on else b.ground(x, y) - .6
            if zb - z0 > .2 and b.ground(x, y) < zb - .15: b.box(x - .16, x + .16, y - .16, y + .16, z0, zb, CONC, skip="TD", bevel=None if i == 0 else 0, lod=MID)
    for x, s in ((x0, 1), (x1, -1)):                           # footings
        a, c = sorted((x - .9 * s, x + .75 * s)); b.box(a, c, ys[-1] - .5, ys[0] + .35, -8.6, min(-6.15, b.ground(x, 5.5) + .12), CONC, skip="D")

    # ------------------------------------------------------------ abutments and wing walls, at least 0.6 m into the bank
    def wall_y(s0, s1, y0, y1, zt, lod=ALL):
        s = np.linspace(s0, s1, max(2, int((s1 - s0) / 2)) + 1); g = np.array([min(b.ground(u, y1 + .3), b.ground(u, y1 + 1.0), b.ground(u, y0)) for u in s]) - .6; b.solid(prism_y([(s0, zt), *zip(s, np.minimum(g, zt - .3)), (s1, zt)], y0, y1), WALL, crease=20, lod=lod); return float(g.min())
    wall_y(-2.4, 3.46, 5.3, F, Z - .30); wall_y(31.0, 45.2, 5.3, F, Z - .30)
    for x, y0 in ((3.2, -5.6), (31.0, -1.5)):                  # the faces that close the bank under the deck
        o = np.linspace(y0, 5.4, 8); g = np.array([min(b.ground(x + (.4 if x < 9 else -.4), v), b.ground(x, v)) for v in o]) - .6; b.solid(prism_x([(y0, Z - .35), *zip(o, np.minimum(g, Z - .6)), (5.4, Z - .35)], x - .2, x + .2), CONC, crease=20)
    # toward the court, the stair and the tower the space under the plaza ends at a plain wall; its other side is Cox Hall's
    path = np.array([(3.2, NE(3.2)), (7.5, NE(7.5)), (12, NE(12)), (15.5, NE(15.5)), (19.262, NE(19.262)), (19.27, -4.80), (22.32, -4.83), (22.28, TOWER(22.28)), (22.5, TOWER(22.5)), (23.49, -13.04), (29.6, -13.04)]); d = np.gradient(path, axis=0); inn = path + np.c_[-d[:, 1], d[:, 0]] / np.linalg.norm(d, axis=1)[:, None] * .6
    g = np.minimum(np.minimum(b.ground(*path.T), b.ground(*inn.T)), Z - .5) - .5; b.grid(np.stack([np.c_[path, g], np.c_[path, np.full(len(path), Z - .35)]], 1), WALL, flip=True, lod=MID)
    b.collide_box(-2.4, 3.4, 4.9, 6.0, -5.2, Z - .3); b.collide_box(31.0, 45.2, 4.9, 6.0, -6.3, Z - .3); b.collide_box(3.0, 3.4, -5.6, 5.4, -4.6, Z - .3); b.collide_box(30.8, 31.2, -1.5, 5.4, -6.2, Z - .3)
    for x in (x0, x1):
        for y in ys: b.collide_box(x - .5, x + 1.1, y - .25, y + .25, -7.5, -4.6) if x == x0 else b.collide_box(x - 1.1, x + .5, y - .25, y + .25, -7.5, -4.6)

    # ------------------------------------------------------------ shadow: the abutments go down far, so that nothing takes the open space under the deck for a solid block
    from kit.mesh import prism_mesh
    b.shadow(*prism_mesh(np.array(shapely.geometry.polygon.orient(reg.buffer(-.05, join_style=2)).exterior.coords[:-1]), Z - .8, Z - .05)); b.shadow_box(S0, END, Y - .2, Y + .2, Z - .8, Z + 1.08)
    b.shadow_box(-2.4, 3.3, -5.5, 5.7, -9.5, Z - .4); b.shadow_box(31.1, 45.0, 3.9, 5.7, -9.5, Z - .4)
    for x in PIERS: b.shadow_box(x + .02, x + W - .02, YI, 6.95, Z - .5, Z + 1.05)
    for s in (-8.2, END + .60): b.shadow_box(s - .7, s + .7, 5.2, 6.5, Z - .3, Z + 1.35)

    b.note("Cox Bridge: arch, columns, cornice and abutments on the ravine side are modelled after Hornbostel's sister bridges of 1915-1920; no picture of today's ravine side was found")
    b.note("Cox Bridge: the panels are 2.87 m long and the piers stand 6.9, 25.0 and 43.2 m from the south-east planter; read from one night photograph and the lidar, +-0.5 m")
    b.foot_ok(7, "a bridge: its slab hangs free"); b.foot_ok(12, "a bridge has no door")
    return b


if __name__ == "__main__": build().save(budget=(15000, 3000, 600), check="--check" in sys.argv)
