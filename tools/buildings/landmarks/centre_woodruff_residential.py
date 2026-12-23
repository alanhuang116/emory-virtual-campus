"""George and Irene Woodruff Residential Center (1986, Aeck Associates): a half ring of cream stucco under tiled roofs round a court on Clifton Road, two stair towers at its back,
a flat dining hall behind it and a long flat-roofed wing down the hill.

Frame: origin = centre of the half ring, y = its axis (from the court to the east-south-east), x to the right when one faces the entrance; angles run from the south end of the
ring (0) over the entrance (90) to its north end (180): P(angle, radius). The long wing has a frame of its own, Q(u, w): u along the wing away from the ring, w to the east.
MEASURED: rings, roof planes, towers, parapets and all heights of roofs from the lidar of 2018 (planes +-.03 m); storeys of 3.05 m, windows, bands and mouldings from the
architects' elevations of 15 April 1986; walls, columns, pillars from their furniture plans of 1987; everything on the court side read through the solved camera of a
photograph (+-.1 m). GUESSED: windows of the long wing towards the east (as in the west), its bay, the back of the dining hall, colour of the tile band."""
import copy, os, sys
sys.path.insert(0, os.environ.get("EMORY_KIT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit.mesh import prism_mesh
from centre_hospital import level
import numpy as np
from shapely.geometry import Polygon

CREAM, BLOCK, TILE, WHITE, PINK = "cast_stone", "brick_buff", "roof_tile", "paint_white", "cast_stone_rose"
PR = P                                                     # profile helpers of the kit; P is used for points below
UV = (.5, .3335)                                           # split-faced concrete blocks of 0.41 x 0.20 m
L = [11.15 + 3.048 * i for i in range(6)]                  # floors one to six; the court lies on the third
RO, RI, RM, RU, EO, EI, EM, EU = 30.5, 16.05, 18.3, 21.9, 31.0, 15.55, 17.85, 21.55       # walls and eaves
EAVE, PITCH, BASE = 29.56, 26.25, 19.36
PAIRS = (4.4, 16.4, 43.4, 54.8, 62.2, 73.9, 81.4)          # window pairs of the outer wall, mirrored beyond the axis
C0 = np.array([234.556, 698.573]); A0 = np.radians(-97.15); B0, AB = np.array([255.0, 645.0]), np.radians(-60.46)


def P(al, r, *z): a = np.radians(al); return (float(r * np.cos(a)), float(r * np.sin(a)), *z)


def Q(u, w):
    """Point of the long wing's own frame."""
    p = B0 + u * np.array([np.cos(AB), np.sin(AB)]) + w * np.array([-np.sin(AB), np.cos(AB)]) - C0; return float(p @ [np.cos(A0), np.sin(A0)]), float(p @ [-np.sin(A0), np.cos(A0)])


mirror = lambda als: sorted({round(a, 3) for a in als} | {round(180 - a, 3) for a in als})
span = lambda als, a, c: [q for q in als if a - 1e-6 <= q <= c + 1e-6]
OUT = mirror([0, 7, 13.2, 20, 25, 30, 35, 40, 46.6, 52, 58.6, 65.5, 71, 77.5, 84.5, 90])  # facets of the outer wall
COURT = mirror([0, 6.5, 13.25, 20, 26.5, 33.3, 39.2 - .6, 44.4, 49.6, 59.5, 65, 68.0, 72.7, 77.25, 81.8, 90])  # of the court walls, a window or two in each
FOOT = mirror([0, 7, 14, 20.5, 26.5, 34, 43.5, 50, 59, 67.6, 72.35, 76.9, 81.5, 90])
RAD = mirror([0, 6.6, 13.2, 20, 26.5, 33.2, 40, 46.25, 52.5, 58.75, 65, 71.25, 77.5, 83.75, 90])  # of the roofs
strip = lambda als, r0, r1: [P(a, r1) for a in als] + [P(a, r0) for a in als[::-1]]


def facing(b, als, r, z0, z1, mat, inward=True, **kw):
    """Curved face of straight pieces that looks to the court, or away from it."""
    for a, c in zip(als[:-1], als[1:]):
        q = (c, a) if inward else (a, c); b.quad(P(q[0], r, z0), P(q[1], r, z0), P(q[1], r, z1), P(q[0], r, z1), mat, **kw)


SILL = dict(h=.10, out=.05, ext=.05, mat=CREAM)
ROOM = Window(.90, 1.24, Sash(1, 1, 1, stile=.04, rail=.04), depth=.10, frame=.05, mat=WHITE, sill=SILL, use="bedroom")
PLAIN = Window(.90, 1.24, Fixed(1, 2, .08), depth=.10, frame=0, mat=WHITE, use="bedroom", lod2=False)


def pairs(f, zs, us, d=.665, op=PLAIN):
    """Pairs of bedroom windows (us: their middles, zs: sills): plain sills, one pane for both in the far stage."""
    f.grid(op, zs, [u + s for u in us for s in ((-d, d) if d else (0,))], rooms=2 if d else 1)
    for z in zs:
        for u in us:
            with f.on(u, z) as p:
                for s in ((-d, d) if d else (0,)): p.box(s - .5, s + .5, -.05, .0, -.10, .0, CREAM, skip="B", lod=FINE, bevel=0)
                w = .9 if d else .45; p.quad((-w, -.02, 0), (w, -.02, 0), (w, -.02, 1.24), (-w, -.02, 1.24), "glass_window", lod=(2,))


SLOT = Window(.50, 1.62, Fixed(1, 1, .04), depth=.10, frame=.05, mat=WHITE, sill=SILL, use="stair"); SMALL = Window(.50, .50, Fixed(1, 1, .04), depth=.10, frame=.05, mat=WHITE, use="stair")
TALL = Window(1.15, 2.2, Fixed(2, 4, .04), depth=.10, frame=.05, mat=WHITE, sill=SILL, use="hall")
FOUR = Window(1.06, 1.10, Fixed(2, 2, .045), depth=.12, frame=.06, mat=WHITE, use="lobby")
STEP = Profile(0, 0).to(.14, 0).to(.14, .62).to(.09, .66).to(.09, .92).to(.05, .96).to(.05, 1.22).to(0, 1.24)      # moulding between blocks and stucco
KW = dict(tiles=dict(seg=3), caps=False, valley="", shadow=False)


def ring(b):
    """Storeys four to six of the half ring, the towers' outer walls included."""
    side = lambda als, r: [P(a, r) for a in als]; I = COURT[::-1]
    pts = [(RI, .2), (RO, .2)] + side(OUT[1:-1], RO) + [(-RO, .2), (-RI, .2)] + side(span(I, 153.5, 179), RI) + side(span(I, 26.5, 153.5), RM) + side(span(I, 1, 26.5), RI)
    n = len(pts); q = np.array(pts); m = (q + np.roll(q, -1, 0)) / 2; al = np.degrees(np.arctan2(m[:, 1], m[:, 0])); r = np.hypot(*m.T); top = np.full(n, 29.70)
    top[(r > 30) & (np.abs(np.abs(al - 90) - 60) < 10)] = 36.75; top[(r > 17.9) & (r < 18.6)] = 30.75; top[(r > 17.9) & (r < 18.6) & (np.abs(al - 90) < 25)] = 24.45
    w = b.walls(pts, list(top), BASE, mat=CREAM, name="ring", thrift=True, shadow=False); half = RAD[::2]; b.shadow(*prism_mesh(np.array(strip(half, RI, RO)), BASE, 30.0)); b.shadow(*prism_mesh(np.array(strip(half, 19.5, 27.0)), 29.9, 32.9))
    for k in range(n):                                     # the short walls between end blocks and middle bays follow the roof
        if 16.5 < r[k] < 17.9 and al[k] > 5 and al[k] < 175: f = w[k]; f.gable((0, 30.8 if al[k] < 90 else 29.75), (f.L, 29.75 if al[k] < 90 else 30.8))
    outer = [k for k in range(n) if r[k] > 29 and top[k] < 30]; ends = [k for k in range(n) if abs(m[k, 1] - .2) < .01]; inner = [k for k in range(n) if r[k] < 17.9 and k not in ends]
    w.band(BASE, STEP, CREAM, sides=[k for k in range(n) if r[k] > 29 or k in ends or k in inner], lod=MID); w.band(28.5, P_FRIEZE, CREAM, sides=outer + ends + inner, lod=MID)
    for z in (L[4], L[5]): w.band(z - .012, Profile(0, 0).to(.006, 0).to(.006, .024).to(0, .024), "stucco_tan", lod=FINE, min_out=(0, 0, 0), tol=(0, 0, 0))
    spot = lambda al_, r_: (lambda f: (f, f.u_of(*P(al_, r_))))(w.near(*P(al_, r_))); S = [L[i] + .82 for i in (3, 4, 5)]
    for c in PAIRS + tuple(180 - c for c in PAIRS): f, u = spot(c, RO); pairs(f, S, [u])
    for c in (3.4, 22.2, 176.6, 157.8): f, u = spot(c, RI); pairs(f, S, [u], 0)
    for k in ends:
        f = w[k]; pairs(f, S, [f.L / 2 - 1.75, f.L / 2 + 1.75], 0); f.grid(TALL, [L[i] + .22 for i in (3, 4, 5)], [f.L / 2])
    f, u = spot(157.0, RO); pairs(f, S[1:], [u], .5); f, u = spot(153.0, RO); f.put(Door(1.0, 2.15, leaves=1, leaf=Leaf("gp", (.5,)), mat="paint_grey", kind="exit", use="stair"), u, L[3] - .38)
    for s in (0, 1):
        t = (lambda a: 180 - a) if s else (lambda a: a)
        for c, z in ((62.15, 0), (54.4, 0), (46.9, 0), (40.7, 0), (46.9, 1), (40.7, 1), (46.9, 2), (40.7, 2)): f, u = spot(t(c), RM); f.put(ROOM, u, S[z] + (.05 if z else .03))
        f, u = spot(t(62.15), RM); f.put(SLOT, u, 27.0); f.put(SMALL, u, 29.0); f, u = spot(t(62.15), RM); loggia(b, f, u, .73, 1.05, None); f, u = spot(t(54.55), RM); f.put(SLOT, u, 27.0); f.put(SMALL, u, 29.0); loggia(b, f, u, 2.55, 1.85, .62)
        for c in (79.4, 75.0, 70.4): f, u = spot(t(c), RM); f.grid(FOUR, [20.95, 22.42], [u])
        for c, z0, z1 in ((60.35, 21.1, 30.4), (65.9, 20.3, 24.2)): f, u = spot(t(c), RM); drain(f, u, z0, z1)
        for c in (82.9, 67.1): f, u = spot(t(c), RM); lamp(b, f, u, 22.6)
        for c in (41.2, 90 - .6): f, u = spot(t(c), RO); drain(f, u, 17.3 if s or c > 80 else 14.2, 29.3)
    for k, u in ((0, .35), (n - 1, .4)): pass
    f = w[ends[0]]; drain(f, .35, 17.0, 29.3); f = w[ends[1]]; drain(f, f.L - .35, 17.2, 29.3)
    return w


P_FRIEZE = Profile(0, 0).to(.07, 0).to(.07, .95).to(0, .95)


def drain(f, u, z0, z1):
    with f.on(u, 0) as p: p.downpipe(z0, z1, mat=WHITE, r=.055, off=.10, head=False)


def lamp(b, f, u, z):
    """Small wall lamp: frosted glass between a dark back plate, lid and foot."""
    with f.on(u, z) as p:
        p.box(-.095, .095, -.02, 0, -.14, .14, "bronze_dark", skip="b", lod=FINE, bevel=0); p.box(-.07, .07, -.13, -.02, -.10, .10, "lamp_glow", skip="b", lod=FINE, bevel=0)
        for v in (-.125, .10): p.box(-.09, .09, -.15, -.02, v, v + .025, "bronze_dark", skip="b", lod=FINE, bevel=0)


def loggia(b, f, u, w, h, rise):
    """Balcony cut into the bay, with a flat arch or square, a dark room behind it and a white rail."""
    op = Void(w, h, passage=False, depth=1.3, collide=False) if rise is None else Void(w, h, shape="ellipse", rise=rise, passage=False, depth=1.3, collide=False)
    k = f.recess(op, u, 24.42, mat=CREAM)
    if w > 1: k.put(Window(1.9, 1.35, Fixed(2, 1, .05), depth=.05, frame=.06, mat="bronze_dark", use="hall"), k.L / 2, 24.55)
    with f.on(u, 24.42) as p: p.bar([(-w / 2, .08, .30), (w / 2, .08, .30)], .06, .05, WHITE, lod=MID); [p.bar([(x, .08, 0), (x, .08, .28)], .035, .035, WHITE, lod=FINE) for x in ((0,) if w < 1 else (-.62, .62))]


def foot(b):
    """Ground floor on the court: wall of split blocks, colonnade, terrace, vestibule between the two pillars."""
    g = b.walls([(-RM, .2)] + [P(a, RM) for a in FOOT[1:-1][::-1]] + [(RM, .2)], 19.62, 16.2, mat=BLOCK, closed=False, uvk=UV, name="court wall", thrift=True); spot = lambda al, r=RM: (lambda f: (f, f.u_of(*P(al, r))))(g.near(*P(al, r)))
    big = Window(1.02, 1.98, Fixed(2, 3, .05), depth=.12, frame=.07, mat=WHITE, use="lobby"); high = Window(1.25, .74, Fixed(2, 1, .05), depth=.12, frame=.07, mat=WHITE, sill=dict(h=.08, out=.04, ext=.04, mat=BLOCK), use="office")
    for s in (0, 1):
        t = (lambda a: 180 - a) if s else (lambda a: a); dz = .2 if s else 0
        for c in (79.2, 74.6, 70.0): f, u = spot(t(c)); f.put(big, u, 17.32)
        for c in (54.5, 40.0, 30.2): f, u = spot(t(c)); f.put(high, u, 18.55)
        for c in (58.6, 47.6, 36.6, 23.0): f, u = spot(t(c)); lamp(b, f, u, 19.05)
        f, u = spot(t(17.2)); f.put(Door(1.0, 2.13, leaves=1, leaf=Leaf("gp", (.55,)), mat="paint_grey", kind="exit", use="hall"), u, 17.19 if not s else 17.42)
    # pavement under the storeys: a kerb of ten centimetres along the drive, as high as the ground is drawn
    zi = lambda a: float(np.interp(a, [0, 5, 10, 152, 162, 172, 180], [17.10, 17.08, 17.10, 17.10, 17.14, 17.20, 17.20])); zw = lambda a: float(np.interp(a, [0, 90, 110, 128, 150, 162, 172, 180], [17.16, 17.16, 17.20, 17.27, 17.44, 17.45, 17.38, 17.24]))
    A = np.arange(0, 180.1, 6)
    for a, c in zip(A[:-1], A[1:]):
        q = [P(a, 15.62, zi(a)), P(a, RM + .12, zw(a)), P(c, RM + .12, zw(c)), P(c, 15.62, zi(c))]; b.quad(*q, "walk_concrete", lod=MID); b.collide_quad(*q); b.quad(P(c, 15.62, zi(c) - .4), P(a, 15.62, zi(a) - .4), q[0], q[3], "step_concrete", lod=MID)
    # columns, beam over them, ceilings
    col = Profile(.205, 0).to(.205, .10).to(.175, .13).to(.175, 1.74).to(.205, 1.77).to(.205, 1.86).to(.175, 1.89).to(.175, 2.12)
    for a in mirror([12.2, 35, 45, 55, 65.0, 74.9]):
        x, y = P(a, 16.4); z = zi(a) + (zw(a) - zi(a)) * .29
        with b.at(x, y, z) as p: p.revolve(col, CREAM, n=(10, 0, 0), caps=False); p.box(-.16, .16, -.16, .16, 0, 2.12, CREAM, skip="TD", lod=COARSE, bevel=0); p.collide_box(-.2, .2, -.2, .2, -.3, 2.2)
    beam = lambda als: (b.extrude(strip(als, 15.74, 16.24), 19.16, 19.76, CREAM, bottom=True, lod=ALL, bevel=0))
    for als in (span(RAD, 26.5, 86.0) + [84.4], [95.6] + span(RAD, 94.0, 153.5)): beam(sorted(set(als)))
    for als in (span(RAD, 0, 26.5), span(RAD, 153.5, 180)): level(b, strip(als, RI, RM + .05), BASE, CREAM, down=True, lod=MID)
    level(b, strip(span(RAD, 26.5, 153.5), 16.2, RM + .05), 19.60, CREAM, down=True, lod=MID)
    for s in (0, 1):                                       # rough piers under the end blocks
        t = (lambda a: 180 - a) if s else (lambda a: a)
        for a, c, k in ((.75, 7.2, 3.4), (26.4, 19.6, 23.2)):
            r = [P(t(a), RI), P(t(a), 17.0), P(t(k), 17.0), P(t(k), 16.42), P(t(c), 16.42), P(t(c), RI)]; r = r if Polygon(r).exterior.is_ccw else r[::-1]; b.walls(r, BASE, 16.4, mat=BLOCK, uvk=UV, name="pier", thrift=True, shadow=False)
    # terrace over the colonnade: parapet with ball finials, rail, floor
    for lo, hi in ((65, 84.4), (95.6, 115)):
        als = [lo] + [a for a in RAD if lo < a < hi] + [hi]; b.extrude(strip(als, 15.80, 16.06), 19.76, 21.08, CREAM, lod=ALL, bevel=0); b.pipe([P(a, 15.93, 21.27) for a in als], .025, WHITE, n=(5, 3, 0)); [b.pipe([P(a, 15.93, 21.08), P(a, 15.93, 21.27)], .016, WHITE, n=(4, 0, 0), lod=FINE) for a in np.arange(lo + 2.4, hi - 1, 4.4)]
    level(b, strip(span(RAD, 65, 115), 16.0, RM + .02), 20.24, "roof_membrane", tint=120)
    for a in (65.0, 115.0):                                # its ends beside the tiled roofs
        r0, r1 = 15.80, RM; q = [P(a, r0, 19.76), P(a, r1, 19.76), P(a, r1, 21.08), P(a, r0, 21.08)]; b.quad(*(q if a < 90 else q[::-1]), CREAM, lod=MID); k = [P(a + (.9 if a < 90 else -.9), *v) for v in ((r0, 20.2), (r1, 20.2), (r1, 21.08), (r0, 21.08))]; b.quad(*(k[::-1] if a < 90 else k), CREAM, lod=MID); c = [q[3], q[2], k[2], k[3]]; b.quad(*(c if a < 90 else c[::-1]), CREAM, lod=MID)
    ball = Profile(.30, .0).to(.30, .06).to(.10, .31).to(.14, .38).to(.155, .46).to(.13, .55).to(0, .62)
    for a, r in ((64.4, 15.95), (74.6, 15.93), (105.4, 15.93), (115.6, 15.95), (64.4, 17.7), (115.6, 17.7)):
        with b.at(*P(a, r), 21.06, rot=a - 90) as p: p.box(-.31, .31, -.22, .22, -.04, .12, CREAM, skip="D", lod=MID, bevel=0); p.at(0, 0, .12).__enter__().revolve(ball, CREAM, n=(8, 4, 0), lod=MID, caps=False)


def porch(b):
    """Two square pillars on rough blocks, tent roof of tiles, glazed vestibule, bowed balcony with the name."""
    cap = Profile(0, 0).to(.05, 0).to(.05, .92).to(0, .95)
    for s in (-1, 1):
        x = 1.45 * s; b.walls([(x - .55, 15.0), (x + .55, 15.0), (x + .55, 16.1), (x - .55, 16.1)], 19.42, 16.4, mat=BLOCK, uvk=UV, name="pillar foot", thrift=True, shadow=False)
        w = b.walls([(x - .45, 15.1), (x + .45, 15.1), (x + .45, 16.0), (x - .45, 16.0)], 24.1, 19.4, mat=CREAM, name="pillar", thrift=True, collide=False, shadow=False); w.band(19.42, Profile(0, 0).to(.10, 0).to(.10, .06).to(0, .16), CREAM, lod=MID); w.band(23.15, cap, CREAM, lod=MID)
        level(b, [(x - .55, 15.0), (x + .55, 15.0), (x + .55, 16.1), (x - .55, 16.1)], 19.42, CREAM, lod=MID)
        b.walls([P(90 - s * 2.5 if s > 0 else 96.1, RM), P(90 - s * 2.5 if s > 0 else 96.1, RM - .28), P(83.9 if s > 0 else 92.5, RM - .28), P(83.9 if s > 0 else 92.5, RM)], 24.3, 20.24, mat=CREAM, closed=False, name="pilaster", thrift=True, collide=False).band(23.2, cap, CREAM, lod=MID)
    ringp = [(-1.92, 14.85), (1.92, 14.85), (1.92, 18.6), (-1.92, 18.6)]; b.roof(ringp, z=24.12, pitch=37, mat=TILE, caps=True, shadow=True, valley=""); b.extrude(ringp, 23.94, 24.10, CREAM, bottom=False, top=False, lod=MID, bevel=0); level(b, ringp, 23.94, "wood_soffit", down=True)
    with b.at(0, 16.4, 22.75) as p: p.revolve(Profile(0, 0).to(.17, 0).to(.17, .95).to(0, .95), "lamp_glow", n=(10, 6, 0), lod=MID); p.bar([(0, 0, .95), (0, 0, 1.2)], .03, .03, "bronze_dark", lod=FINE)
    # vestibule: glass between the pillars, doors to both sides under the terrace
    v = b.walls([(-1.42, 18.45), (-1.42, 15.52), (1.42, 15.52), (1.42, 18.45)], 19.95, 16.8, mat=BLOCK, closed=False, uvk=UV, name="vestibule", thrift=True, shadow=False)
    v[1].put(Curtain(1.84, 2.78, 2, [.255, .525, .795], cap=(.06, .05), hcap=(.06, .05), mat=WHITE, glass="glass_curtain", depth=.10, use="lobby"), v[1].L / 2, 17.10)
    for f, u in ((v[0], 1.12), (v[2], v[2].L - 1.12)): f.put(Door(1.72, 2.13, leaves=2, leaf=Leaf("g", (), handle="bar"), transom=.35, mat=WHITE, use="lobby", number=None), u, 17.17)
    b.entrance = (1.42, 17.0); level(b, [(-1.42, 15.52), (1.42, 15.52), (1.42, 18.3), (-1.42, 18.3)], 19.95, CREAM, lod=MID)
    X = np.linspace(-1.0, 1.0, 7); Y = 15.62 - .52 * (1 - X ** 2)
    bow = lambda z, d=0: np.array([(x, y - d, z) for x, y in zip(X, Y)]); b.grid(np.stack([bow(19.90, .05), bow(20.02, .05), bow(20.03), bow(21.06)], 1), CREAM, sharp_v=(1, 2)); q = [(x, y) for x, y in zip(X, Y)] + [(1.0, 16.0), (-1.0, 16.0)]
    level(b, q, 21.06, CREAM, lod=MID); level(b, [(x, y - .05) for x, y in zip(X, Y)] + [(1.0, 15.9), (-1.0, 15.9)], 19.90, CREAM, down=True, lod=MID); b.pipe([(x, y + .06, 21.25) for x, y in zip(X, Y)], .025, WHITE, n=(5, 3, 0))
    for word, x, z in (("GEORGE AND", -.535, 20.60), ("IRENE", .0, 20.60), ("WOODRUFF", .535, 20.60), ("RESIDENTIAL", -.26, 20.44), ("CENTER", .36, 20.44)):
        with b.at(x, 15.62 - .52 * (1 - x * x) - .012, z, rot=np.degrees(np.arctan(1.04 * x))) as p: p.letters(word, .076, "bronze_dark")


def roofs(b):
    """The ring roof: one slope outside, one inside that is cut back over the middle bays and further over the entrance; lean-to roofs of the court; tent roofs of the towers."""
    tower = [[P(a, 23.62) if a in (lo, hi) else P(a, 23.62) for a in (hi, (lo + hi) / 2, lo)] + [P(lo, 31.7), P((lo + hi) / 2, 31.9), P(hi, 31.7)] for lo, hi in ((20, 40), (140, 160))]
    eave = [(EI, -.25), (EO, -.25)] + [P(a, EO) for a in RAD[1:-1]] + [(-EO, -.25), (-EI, -.25)] + [P(a, EI) for a in RAD[1:-1][::-1]]
    r = b.roof(eave, z=EAVE, pitch=PITCH, mat=TILE, name="ring roof", holes=tower, **{**KW, "tiles": dict(seg=2)}); k = r.S[0]; full = r.lines(); mid = lambda e: (r.ring[e] + r.ring[(e + 1) % len(r.ring)]) / 2; keep = []; parts = {"M": [], "C": []}
    for f in r.facets:
        m = mid(f["e"]); al = np.degrees(np.arctan2(m[1], m[0])); rad = np.hypot(*m)
        zone = None if rad > 20 or not 26.5 < al < 153.5 else ("C" if 65 < al < 115 else "M"); keep.append(f) if zone is None else parts[zone].append(f)
    r.facets = keep
    for zone, e0 in (("M", EM), ("C", EU)):
        q = copy.copy(r); t0 = e0 - EI; q.T = [t0] + list(r.T[1:]); q.Z = [EAVE + k * t0] + list(r.Z[1:]); q.facets = []; q.holes = []; q.name = f"ring roof {zone}"; b._roofs.append(q)
        for f in parts[zone]:
            e = f["e"]; n, d, o = r.F.n[e], r.F.d[e], r.ring[e] + r.F.n[e] * t0; half = Polygon([o - d * 60, o + d * 60, o + d * 60 + n * 60, o - d * 60 + n * 60]); g = Polygon(f["ring"]).intersection(half)
            for h in getattr(g, "geoms", [g]):
                if h.geom_type == "Polygon" and h.area > .01: v = np.array(h.exterior.coords)[:-1]; v = v if h.exterior.is_ccw else v[::-1]; q.facets.append(dict(k=0, e=e, ring=v, z=q._z(0, e, v)))
    for a, c in full["ridge"] + full["hip"]:
        if np.linalg.norm(c - a) > .4 and (abs(a[2] - c[2]) < .02 or min(a[1], c[1]) < 6): r._cap(a, c)
    # eaves: soffit, gutter, plain edge from afar
    def under(als, wall, edge, z):
        level(b, strip(als, min(wall, edge), max(wall, edge)), z - .14, CREAM, down=True, lod=MID); path = [P(a, edge) for a in (als if edge > 25 else als[::-1])]
        b.sweep(path, P_GUTTER, WHITE, z=z - .17, lod=FINE, min_out=(0, 0, 0)); facing(b, als, edge, z - .14, z, WHITE, inward=edge < 25, lod=(1,))
    zm, zc = EAVE + k * (EM - EI), EAVE + k * (EU - EI)
    for lo, hi in ((0, 20), (40, 140), (160, 180)): under(span(RAD, lo, hi), RO - .02, EO, EAVE)
    for lo, hi in ((0, 26.5), (153.5, 180)): under(span(RAD, lo, hi), RI + .02, EI, EAVE)
    for lo, hi in ((26.5, 65), (115, 153.5)): under(span(RAD, lo, hi), RM + .02, EM, zm)
    under(span(RAD, 65, 115), RU + .02, EU, zc)
    for s in (-1, 1): q = [(s * EI, -.25), (s * EO, -.25), (s * EO, .22), (s * EI, .22)]; level(b, q, EAVE - .14, CREAM, down=True, lod=MID); p = [(s * EI, -.25), (s * EO, -.25)]; b.sweep(p if s > 0 else p[::-1], P_GUTTER, WHITE, z=EAVE - .17, lod=FINE, min_out=(0, 0, 0))
    # cheeks where the eave jumps from the end blocks to the middle bays and from these to the entrance
    for a in (26.5, 153.5, 65.0, 115.0):
        r0, r1 = (EI, EM) if abs(a - 90) > 40 else (EM, EU); h = lambda x: EAVE + k * (x - EI); q = [P(a, r0, h(r0) - .16), P(a, r1, h(r1) - .16), P(a, r1, h(r1)), P(a, r0, h(r0))]; b.quad(*(q[::-1] if a < 90 else q), WHITE, lod=MID)
    # upper wall behind the entrance roof with its two flanks
    lean = lambda x: 24.33 + .469 * (x - EM); up = b.walls([P(a, RU) for a in (115, 109.2, 100.8, 93.7, 86.3, 79.2, 70.8, 65)], 32.5, 25.6, mat=CREAM, closed=False, name="upper wall", thrift=True, collide=False)
    for a in (65.0, 115.0):
        q = [P(a, RM, lean(RM) - .1), P(a, RU, lean(RU) - .1), P(a, RU, 32.6), P(a, RM, 30.85)]; b.poly(q[::-1] if a < 90 else q, PINK, tint=140)
    light = lambda n, w, h=.96: Window(w, h, Fixed(n, 1, .05), depth=.12, frame=.06, mat=WHITE, use="library"); spot = lambda al: (lambda f: (f, f.u_of(*P(al, RU))))(up.near(*P(al, RU)))
    for s in (-1, 1): f, u = spot(90 + 7.7 * s); f.put(light(2, 1.75), u, 26.98); f, u = spot(90 + 15.0 * s); f.put(light(3, 2.9), u, 26.98)
    f, u = spot(90); f.grid(light(1, .68, 1.0), [26.98, 28.16], [u - .38, u + .38])
    facing(b, [96.5, 115], RU - .05, 29.05, 29.16, "terracotta_red", lod=FINE); facing(b, [65, 83.5], RU - .05, 29.05, 29.16, "terracotta_red", lod=FINE)
    up.band(29.16, Profile(0, 0).to(.06, 0).to(.06, .10).to(0, .12), CREAM, lod=MID); up.band(31.2, Profile(0, 0).to(.10, 0).to(.10, .42).to(.20, .46).to(.20, 1.0).to(0, 1.0), CREAM, lod=MID)
    b.roof(strip(span(RAD, 65, 115), EM, RU + .05), z=24.33, pitch=np.degrees(np.arctan(.469)), mat=TILE, name="entrance roof", gables=wallside(len(span(RAD, 65, 115))), **KW); under(span(RAD, 65, 115), RM + .02, EM, 24.33)
    for lo, hi in ((26.5, 65), (115, 153.5)):
        als = span(RAD, lo, hi); b.roof(strip(als, 15.62, RM + .02), z=19.80, pitch=np.degrees(np.arctan(.469)), mat=TILE, name="colonnade roof", gables=wallside(len(als)), **KW); path = [P(a, 15.62) for a in als[::-1]]; b.sweep(path, P_GUTTER, "aluminium", z=19.63, lod=FINE, min_out=(0, 0, 0)); facing(b, als, 15.62, 19.66, 19.80, "aluminium", lod=(1,)); level(b, strip(als, 15.62, 15.80), 19.70, CREAM, down=True, lod=FINE)
    # towers
    for lo, hi in ((20, 40), (140, 160)):
        c = (lo + hi) / 2; path = [P(hi, RO), P(hi, 23.6), P(c, 23.6), P(lo, 23.6), P(lo, RO)]; t = b.walls(path, 36.75, 28.2, mat=CREAM, closed=False, name="tower", thrift=True, collide=False); plan = [P(lo, RO), P(c, RO), P(hi, RO), P(hi, 23.6), P(c, 23.6), P(lo, 23.6)]; b.shadow(*prism_mesh(np.array(plan), 18, 36.75))
        o = offset_ring(np.array(plan), .07); b.extrude(o, 35.75, 36.8, CREAM, top=False, bottom=True, lod=MID, bevel=0); o = offset_ring(np.array(plan), .5); b.roof(o, z=37.12, pitch=26.4, mat=TILE, name="tower roof", tiles=False, caps=True, valley=""); level(b, o, 36.95, CREAM, down=True, lod=MID); b.extrude(o, 36.95, 37.1, WHITE, top=False, lod=MID, bevel=0)


wallside = lambda n: list(range(0, n))                     # strip(): its first n edges lie at the wall or close the ends
P_GUTTER = Profile(0, 0).to(.09, 0).to(.13, .05).to(.13, .14).to(.10, .14).to(0, .12)


def base(b):
    """Blocks below the stucco on the outer side: two storeys show in the south, one in the east, half of one beside the mound in the north."""
    pts = [(RM, .2), (RO, .2)] + [P(a, RO) for a in OUT[1:-1]] + [(-RO, .2), (-RM, .2)]; w = b.walls(pts, BASE + .02, None, mat=BLOCK, closed=False, uvk=UV, name="base", thrift=True); b.shadow(*prism_mesh(np.array(strip(RAD[::2], RM, RO)), 13, BASE))
    spot = lambda al: (lambda f: (f, f.u_of(*P(al, RO))))(w.near(*P(al, RO)))
    for c in (43.4, 54.8, 62.2, 73.9, 180 - 73.9, 180 - 62.2, 180 - 54.8): f, u = spot(c); pairs(f, [L[2] + .80] + ([L[1] + .82] if c < 73 else []), [u])
    for c, d in ((16.4, (-.665, .665)), (4.4, (-.665,)), (175.6, (.665,))): f, u = spot(c); pairs(f, [L[2] + .80], [u + q for q in d], 0)
    f = w[0]; pairs(f, [L[2] + .75], [3.2, 9.0], 0); f = w[len(pts) - 2]; pairs(f, [L[2] + .75], [f.L - 9.0], 0); f.put(Door(1.75, 2.1, leaves=2, leaf=Leaf("g", (), handle="bar"), mat=WHITE, kind="exit", use="hall"), f.L - 4.6, 17.30)
    f, u = spot(136.8); f.put(Door(1.8, 2.13, leaves=2, leaf=Leaf("p", ()), mat="paint_grey", kind="service", use="hall"), u, 17.36)
    return w


def hall(b):
    """Dining hall: flat roof behind a moulded parapet, two corner pavilions with tent roofs, glass towards its terrace in the south."""
    r = [(-10.33, 33.0), (9.7, 33.2), (9.62, 49.4), (5.42, 49.35), (5.4, 48.1), (-6.2, 48.1), (-6.2, 49.2), (-10.4, 49.15), (-10.4, 45.27), (-14.43, 45.27), (-14.43, 37.08), (-10.33, 37.06)]
    w = b.walls(r, 21.5, None, mat=CREAM, name="hall", thrift=True, inner=CREAM, thick=.28); w.zone(-9, 18.45, BLOCK); w.band(18.45, PR.watertable(.12, .06), CREAM, lod=MID); w.band(20.0, Profile(0, 0).to(.07, 0).to(.07, .28).to(.14, .32).to(.14, .62).to(.22, .68).to(.22, 1.5).to(0, 1.5), CREAM, lod=MID); level(b, r, 20.98, "roof_membrane")
    s = w[1]; z = 17.28; leaf = {1: Leaf("g", (), handle="bar"), 2: Leaf("g", (), handle="bar")}
    s.put(Curtain(3.0, 2.58, [.21, .5, .79], [.83], cap=(.07, .06), hcap=(.07, .06), mat=WHITE, glass="glass_curtain", depth=.10, use="hall", doors=leaf), 2.9, z); s.put(Curtain(6.9, 1.95, 7, 3, cap=(.07, .06), hcap=(.07, .06), mat=WHITE, glass="glass_curtain", depth=.10, use="hall"), 8.4, z + .63); pav = Window(1.9, 1.95, Fixed(2, 3, .05), depth=.10, frame=.06, mat=WHITE, use="hall")
    s.put(pav, s.L - 2.1, z + .63); w[2].put(pav, w[2].L / 2, z + .63); w[6].put(pav, w[6].L / 2, z + .63); w[7].put(pav, w[7].L / 2, z + .63); f = w[4]; f.row(pav, z + .63, [2.0, 4.6]); f.put(Door(1.85, 2.13, leaves=2, leaf=Leaf("g", (), handle="bar"), transom=.4, mat=WHITE, use="hall"), 8.4, 17.27)
    with f.on(8.4, 19.95) as p: p.box(-1.5, 1.5, -1.3, 0, -.05, .10, WHITE, skip="B", lod=ALL)
    w[9].put(Door(1.9, 2.13, leaves=2, leaf=Leaf("p", ()), mat="paint_grey", kind="service", use="hall"), 5.6, 17.26)
    for x0, x1, y0, y1 in ((-10.4, -6.2, 45.2, 49.15), (5.42, 9.62, 45.3, 49.4)): q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; b.walls(q, 21.62, 20.9, mat=CREAM, name="pavilion", thrift=True, collide=False, shadow=False); b.roof(q, z=21.66, pitch=29, mat=TILE, overhang=.18, name="pavilion roof", tiles=dict(seg=2), valley="")
    for x0, x1, y0, y1, h in ((-4.6, -2.4, 34.0, 35.6, 1.1), (3.2, 4.3, 38.6, 40.4, .9), (-.6, .4, 41.2, 42.2, .8), (-12.6, -10.6, 40.4, 41.8, 1.0)): b.box(x0, x1, y0, y1, 20.98, 20.98 + h, "hvac", skip="D", lod=MID)
    # link to the ring
    k = b.walls([(-5.9, 33.1), (-5.9, 29.8), (2.4, 29.8), (2.4, 33.3)][2:], 20.95, None, mat=BLOCK, uvk=UV, closed=False, name="link south", thrift=True); k[0].put(Door(1.75, 2.13, leaves=2, leaf=Leaf("g", (), handle="bar"), mat=WHITE, use="hall"), k[0].L - 1.45, 17.24)
    b.walls([(-5.9, 33.1), (-5.9, 29.8)], 20.95, None, mat=BLOCK, uvk=UV, closed=False, name="link north", thrift=True); level(b, [(-5.9, 29.8), (2.4, 29.8), (2.4, 33.3), (-5.9, 33.1)], 20.75, "roof_membrane")
    # terrace: two white pergolas
    for y0 in (37.4, 41.6):
        for x in (10.6, 13.6):
            for y in (y0 + .2, y0 + 3.0):
                with b.at(x, y, 17.0) as p: p.box(-.08, .08, -.08, .08, -.3, 2.55, WHITE, skip="D", lod=MID, collide=True, bevel=0)
            b.box(x - .06, x + .06, y0, y0 + 3.2, 19.5, 19.68, WHITE, lod=MID, bevel=0)
        for y in np.linspace(y0 + .1, y0 + 3.1, 9): b.box(10.3, 13.9, y - .03, y + .03, 19.68, 19.80, WHITE, lod=MID, bevel=0)


def wing(b):
    """The long wing: five storeys, blocks below, stucco above, a band of clay tiles under the parapet, curved bay with a penthouse on it."""
    t = np.linspace(-1, 1, 7); bay = [(26.5 + 6.7 * s, -8.4 - 1.9 * (1 - s * s)) for s in t]; ringb = [(-23.05, -8.4)] + bay + [(41.3, -8.4), (41.3, -4.4), (48.7, -4.4), (48.7, 4.7), (41.3, 4.7), (41.3, 8.65), (32.9, 8.65), (32.9, 6.45), (30.4, 6.45), (30.4, 8.65), (-23.05, 8.65)]
    q = [Q(*p) for p in ringb]; zb = 16.28; lo = b.walls(q, zb + .02, None, mat=BLOCK, uvk=UV, name="wing foot", thrift=True, shadow=False); hi = b.walls(q, 27.8, zb, mat=CREAM, name="wing", thrift=True, collide=False, shadow=False); b.shadow(*prism_mesh(np.array(q), 10, 27.8)); n = len(q)
    hi.band(zb, Profile(0, 0).to(.14, 0).to(.14, .85).to(.09, .89).to(.09, 1.14).to(.05, 1.18).to(.05, 1.43).to(0, 1.45), CREAM, lod=MID); hi.band(25.47, PR.band(.03, .78), "terracotta_red", lod=MID); hi.zone(25.47, 26.25, "terracotta_red"); hi.band(26.72, Profile(0, 0).to(.07, 0).to(.07, .32).to(.15, .36).to(.15, 1.08).to(0, 1.08), CREAM, lod=MID)
    for z in (L[3], L[4]): hi.band(z - .012, Profile(0, 0).to(.006, 0).to(.006, .024).to(0, .024), "stucco_tan", lod=FINE, min_out=(0, 0, 0), tol=(0, 0, 0))
    us = [1.7, 6.55, 10.05, 15.1, 18.6, 23.65, 27.15, 32.2, 35.7, 40.75]; low, high = [L[0] + .82, L[1] + .82], [L[i] + .82 for i in (2, 3, 4)]
    for run_, S in ((lo, low), (hi, high)):
        pairs(run_[0], S, us); pairs(run_[7], S, (1.5, 6.1))                                                        # west
        f = run_[17]; pairs(f, S, [f.L - u for u in us] + [3.4]); pairs(run_[13], S, (2.0, 6.66))                      # east
        f = run_[10]; pairs(f, S, [f.L / 2 - 3.65, f.L / 2 + 3.65], 0)                                                                                                                   # south end
        for k in range(1, 7):
            f = run_[k]
            if run_ is hi: f.grid(Curtain(f.L - .35, 1.5, 2, 1, cap=(.06, .05), hcap=(.06, .05), mat=WHITE, glass="glass_window", depth=.16, use="hall"), [z - .05 for z in S], [f.L / 2])
            else: f.put(Window(1.0, 3.2, Fixed(1, 3, .05), depth=.12, frame=.06, mat=WHITE, use="hall"), f.L / 2, L[0] + .5); f.put(Window(.62, .62, Fixed(1, 1, .05), depth=.12, frame=.06, mat=WHITE, use="hall"), f.L / 2, 15.45)
    e = lo[15]; e.put(Door(1.75, 2.13, leaves=2, leaf=Leaf("g", (), handle="bar"), mat=WHITE, kind="exit", use="stair"), e.L / 2, 11.15); r = [Q(30.4, 6.45), Q(32.9, 6.45), Q(32.9, 9.1), Q(30.4, 9.1)]; b.poly([(*v, 11.14) for v in r], "step_concrete"); b.collide_quad(*[(*v, 11.14) for v in r])
    for a, c in zip(r, r[1:] + r[:1]): b.quad((*a, 10.4), (*c, 10.4), (*c, 11.14), (*a, 11.14), "step_concrete", lod=MID)
    # parapet from inside, roof, penthouse
    p = np.array(q); e = np.roll(p, -1, 0) - p; e /= np.hypot(*e.T)[:, None]; m = np.c_[-e[:, 1], e[:, 0]]; h = m + np.roll(m, 1, 0); i = p + h * (.32 / (m * h).sum(1))[:, None]
    for a in range(n): c = (a + 1) % n; b.quad((*p[a], 27.8), (*p[c], 27.8), (*i[c], 27.8), (*i[a], 27.8), CREAM, lod=MID); b.quad((*i[c], 26.95), (*i[a], 26.95), (*i[a], 27.8), (*i[c], 27.8), CREAM, lod=MID)
    level(b, i, 26.95, "roof_gravel", lod=MID); level(b, p, 27.5, "roof_gravel", lod=FAR)
    ph = [(20.5, -.6)] + [(20.5, -8.4 - 1.9 * (1 - ((20.5 - 26.5) / 6.7) ** 2) + .12)] + [(u, w + .12) for u, w in bay[1:-1]] + [(32.7, -8.4 - 1.9 * (1 - ((32.7 - 26.5) / 6.7) ** 2) + .12), (32.7, -.6)]; r = [Q(*v) for v in ph]; w = b.walls(r, 31.55, 26.9, mat=CREAM, name="penthouse", thrift=True, collide=False, inner=CREAM, thick=.25); w.band(30.45, Profile(0, 0).to(.07, 0).to(.07, .34).to(.15, .38).to(.15, 1.1).to(0, 1.1), CREAM, lod=MID); level(b, r, 30.95, "roof_membrane"); w[len(r) - 1].put(Panel(1.9, 2.13, "paint_grey", .06), 3.2, 27.05)
    with b.at(*Q(26.5, -10.18), 28.3, rot=float(np.degrees(AB - A0))) as k: k.plate([(1.05 * np.cos(x), 1.05 * np.sin(x)) for x in np.linspace(0, np.pi, 13)], .05, "glass_dark", lod=MID); k.surround([(1.05 * np.cos(x), 1.05 * np.sin(x)) for x in np.linspace(0, np.pi, 13)], PR.flat(.14, .08), CREAM, lod=MID)
    # corridor bridge to the ring, five storeys
    c = [(-28.4, -.25), (-22.9, -.25), (-22.9, 2.75), (-28.4, 2.75)]; Z = 27.3
    for a, d, s in ((c[0], c[1], 0), (c[2], c[3], 1)):
        g = b.walls([Q(*a), Q(*d)], BASE, None, mat=BLOCK, uvk=UV, closed=False, name="bridge foot", thrift=True); w = b.walls([Q(*a), Q(*d)], Z, BASE, mat=CREAM, closed=False, name="bridge", thrift=True, collide=False); pairs(w[0], high[1:], [w[0].L / 2]); pairs(g[0], high[:1], [g[0].L / 2]); g[0].put(Door(1.75, 2.13, leaves=2, leaf=Leaf("g", (), handle="bar"), transom=.6, mat=WHITE, use="stair", kind="door" if not s else "exit"), g[0].L / 2 - (.3 if not s else -.3), 14.28); w.band(BASE, STEP, CREAM, lod=MID)
        v = [Q(-27.6, a[1] + (-2.0 if not s else 0)), Q(-23.2, a[1] + (-2.0 if not s else 0)), Q(-23.2, a[1] + (0 if not s else 2.0)), Q(-27.6, a[1] + (0 if not s else 2.0))]; b.poly([(*k, 14.27) for k in v], "step_concrete"); b.collide_quad(*[(*k, 14.27) for k in v]); [b.quad((*j, 13.0), (*k, 13.0), (*k, 14.27), (*j, 14.27), BLOCK, lod=MID) for j, k in zip(v, v[1:] + v[:1])]
    level(b, [Q(*v) for v in c], Z - .12, "roof_membrane"); b.shadow(*prism_mesh(np.array([Q(*v) for v in c]), 13, Z))


def build():
    b = Building("woodruff-residential-center", "Woodruff Residential Center", osm=["way/51291647"], origin=tuple(C0), angle=-97.15, floors=tuple(L)); b.thrift = "far"
    ring(b); foot(b); porch(b); roofs(b); base(b); hall(b); wing(b)
    b.note("Windows of the long wing towards the east repeat those of the west front, which are read off a perspective drawing of 1986 (+-.5 m); its curved bay and its back are simplified. No photograph of this wing was found.")
    b.note("Colour of the band of clay tiles under the parapet of the long wing guessed; back and entrance of the dining hall after the plans of 1987 only.")
    b.note("Side doors of the vestibule: in the plan and half visible in a photograph; exits under the end blocks, of the ring's north end and of the corridor bridge after the plans, their look is guessed.")
    return b


if __name__ == "__main__": build().save(budget=(61500, 7600, 2000), check="--check" in sys.argv)
