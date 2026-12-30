"""The Ridge, west building: graduate housing of 2024 between Haygood Drive and the parking deck, OSM way/1268449468 (Ayers Saint Gross; docs/buildings/centre-the-ridge.md).

Frame: origin campus (742.10, 167.38), x at 142.455 degrees = along Haygood Drive to the north-west, y into the building = to the south-west, z = NAVD88 - 280.
MEASURED on photographs solved together (tools/buildings/poses/the-ridge.json, 2 px): plan, eaves, tower, porch, all windows of the court towards Haygood Drive, the north-east ends, the first metres of the
south-east front, the west corner of the south-west court.  READ off three aerials of 2024 and 2025 (+-0.15 to 0.3 m): north-west and south-west fronts, plan of the south-west court, heat pumps.
GUESSED: see b.note.
The open court towards Haygood Drive lies between x 15 and 41; the wings run along x 1.2 (south-east) and x 58.5 (north-west), the middle wing along y 11.3; the second court, open to the south-west,
lies between x 17.7 and 41.1 behind y 28."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, ".."), HERE]
import numpy as np
from kit import *
from kit.mesh import prism_mesh
from _ridge_parts import *

EAVE, SOF, WT, DECKZ, FLOOR = 37.35, 37.25, 37.28, 37.60, 19.45                              # covering at the eaves, soffit, top of the walls, white deck, porch and ground floor
TOP, PAR = 40.20, 38.78                                                                      # tower wall, parapets (both without their caps)
PORCH = 22.55                                                                                # ceiling of the porch
#        corner, letter of the side that begins there (see skin()), foot, top (None: usual)
RING = [((1.20, 1.11), "e", PORCH, None), ((4.42, 1.11), "p", PORCH, None), ((8.67, 1.11), "p", PORCH, None), ((8.67, 2.28), "k", None, None), ((11.2, 2.28), "r", None, TOP), ((11.2, 1.43), "r", None, TOP), ((15.14, 1.43), "r", None, TOP),
        ((15.14, 11.3), "r", None, None), ((37.95, 11.3), "q", None, None), ((37.95, 13.5), "q", None, None), ((41.34, 13.5), "r", None, None), ((41.34, -7.6), "c", None, None),
        ((41.34, -11.6), "c", None, None), ((45.0, -11.6), "r", None, None), ((54.8, -11.6), "c", None, None), ((58.46, -11.6), "c", None, None), ((58.46, -7.6), "r", None, None),
        ((58.46, 46.8), "q", None, None), ((57.4, 46.8), "q", None, PAR), ((57.4, 48.85), "q", None, None), ((57.4, 50.3), "r", None, None), ((60.45, 50.3), "r", None, None), ((60.45, 58.85), "c", None, None),
        ((60.45, 62.85), "c", None, None), ((56.45, 62.85), "r", None, None), ((50.6, 62.85), "r", None, None), ((50.6, 59.55), "r", None, None), ((32.45, 59.55), "r", None, None), ((32.45, 45.05), "r", None, None),
        ((37.45, 45.05), "q", None, None), ((37.45, 46.6), "q", None, None), ((41.1, 46.6), "r", None, None), ((41.1, 43.6), "r", None, PAR), ((41.1, 25.15), "r", None, PAR), ((37.85, 25.15), "r", None, PAR), ((37.85, 27.95), "r", None, PAR),
        ((15.05, 27.95), "r", None, PAR), ((15.05, 29.7), "r", None, PAR), ((17.7, 29.7), "r", None, PAR), ((17.7, 43.6), "r", None, None), ((17.7, 46.6), "q", None, None), ((21.1, 46.6), "q", None, None), ((21.1, 45.05), "r", None, None), ((26.1, 45.05), "r", None, None),
        ((26.1, 59.65), "r", None, None), ((8.65, 59.65), "r", None, None), ((8.65, 61.35), "r", None, None), ((2.95, 61.35), "c", None, None), ((-1.05, 61.35), "c", None, None), ((-1.05, 57.35), "r", None, None),
        ((-1.05, 50.3), "r", None, None), ((2.3, 50.3), "q", None, None), ((2.3, 48.85), "q", None, PAR), ((2.3, 46.8), "q", None, None), ((1.2, 46.8), "r", None, None), ((1.2, 10.47), "p", PORCH, None), ((1.2, 4.35), "e", PORCH, None)]
#        eaves with a red band, outer lip of the gutter, counter-clockwise
RUNS = [[(-.28, 47.0), (-.28, -.29), (10.10, -.29), (10.10, 2.28)], [(15.14, 9.71), (38.73, 9.71), (38.73, 13.6)], [(39.92, 13.6), (39.92, -13.31), (59.63, -13.31), (59.63, 47.0)],
        [(57.4, 48.85), (61.9, 48.85), (61.9, 64.2), (49.1, 64.2), (49.1, 61.0), (31.3, 61.0), (31.3, 43.6), (41.1, 43.6)], [(17.7, 43.6), (27.6, 43.6), (27.6, 61.1), (10.1, 61.1), (10.1, 62.8), (-2.4, 62.8), (-2.4, 48.9), (2.3, 48.9)]]
EAVES = RUNS[0][:3] + [(10.10, 2.28), (11.2, 2.28), (11.2, 14.97), (15.14, 14.97)] + RUNS[1][:2] + [(38.73, 13.5), (39.92, 13.5)] + RUNS[2][1:] + [(57.4, 47.0)] + RUNS[3] + [(41.1, 25.15), (37.85, 25.15), (37.85, 27.95), (15.05, 27.95), (15.05, 29.7), (17.7, 29.7)] + RUNS[4] + [(2.3, 47.0)]
TOWER = [(11.2, 1.43), (15.14, 1.43), (15.14, 14.97), (11.2, 14.97)]


# ------------------------------------------------------------------------------------------------------------------------ fronts
def court(b, w):
    """The three sides of the court towards Haygood Drive and the ends of the wings: all measured."""
    n = Front(b, w, lambda c: (c, 1.11)); n.w3(1.62, 3.65, "lo", tall=(2, 3), short=(1, 4)); n.channel((4.42, 4.72)); n.vents(6.3, 3, (1, 2, 3, 4), .30)
    r = Front(b, w, lambda c: (c, 2.28)); r.slots(9.95); r.vents(9.945, 2, step=.65, zs=(22.70, 26.25, 29.60, 32.95, 36.31))
    t = Front(b, w, lambda c: (c, 1.43))
    for z0, h, bar in ((22.0, 2.2, 1.38), (25.25, 2.15, 1.38), (28.55, 2.15, 1.38), (31.85, 2.15, 1.37), (35.10, 2.18, .77)):
        t.put(Window(1.40, h, Fixed(1, [bar / h], stile=0, muntin=.05), div_x=[-.30], frame=.045, mullion=.17, mat=FRAME, depth=.10, use="stair", sill=dict(h=.12, out=.06, ext=.07, mat=TRIM)), 13.8, z0)
    t.uprights(13.07, z=((BELT[1], LOW[0]), (LOW[1], BAND[0]), (BAND[1], TOP)))
    s = Front(b, w, lambda c: (15.14, c)); s.w2(7.40)
    m = Front(b, w, lambda c: (c, 11.3)); m.pipe(15.32); m.w1(17.12, 26.37, 35.64); m.bay(19.37, 22.74, (20.30, 22.37, "hi"), 21.21); m.bay(28.68, 32.10, (29.68, 31.68, "hi"), 30.43); m.pipe(33.28)
    m.vents(16.1, 1); m.vents(19.02, 2, (0, 1, 4)); m.vents(20.9, 3, bay=True); m.vents(25.05, 2); m.vents(28.38, 2, (0, 1, 4)); m.vents(30.1, 3, bay=True); m.vents(34.2, 2); m.vents(37.35, 2)
    i = Front(b, w, lambda c: (c, 13.5)); i.w1(39.875)
    e = Front(b, w, lambda c: (41.34, c), up=-1); e.w2(12.55, 6.30, -6.0); e.w1(9.40, 2.425, -2.175); e.pipe(-4.1); e.channel((-7.33, -7.60)); e.w3(-10.75, -8.70, "lo", tall=(1, 2, 3), short=(0, 4))
    for c, k in ((12.0, 1), (8.4, 1), (7.3, 2), (4.2, 1), (1.0, 3), (-.65, 3), (-3.7, 1), (-7.85, 1)): e.vents(c, k)
    end = Front(b, w, lambda c: (c, -11.6)); end.w3(42.0, 44.0, "lo", tall=(1, 2, 3), short=(0, 4)); end.w3(55.4, 57.4, "hi", tall=(1, 2, 3), short=(0, 4)); end.channel((45.0, 44.7)); end.channel((54.8, 55.1)); end.slot(49.65)
    end.vents(47.2, 3); end.vents(52.1, 3)
    return [n, r, t, s, m, i, e, end]


def outer(b, w):
    """North-west and south-west fronts from the nadir aerial (the lean of the picture was solved from their own grid of windows), the south-east front after its measured beginning, the south-west court."""
    a = Front(b, w, lambda c: (58.46, c)); a.w3(-10.75, -8.70, "lo", tall=(1, 2, 3), short=(0, 4)); a.channel((-7.60, -7.33)); a.w2(-6.3, 0, 6.2, 9.35, 15.65, 23.3, 29.65, 32.75, 39.1); a.w1(-3.25, 3.1, 19.5, 35.85, 43.0)
    a.bay(10.75, 14.25, (11.15, 13.20, "hi"), 12.1); a.bay(24.75, 28.25, (25.2, 27.25, "hi"), 26.15); a.pipe(-5.0); a.pipe(17.4); a.pipe(34.1)
    for c in (-1.6, 4.9, 7.8, 21.4, 31.2, 37.6, 41.1): a.vents(c, 2)
    v = Front(b, w, lambda c: (60.45, c)); v.w1(51.65); v.w2(56.35); v.w3(59.6, 61.65, "hi", tall=(1, 2, 3), short=(0, 4)); v.channel((58.55, 58.85)); v.vents(54.1, 2)
    f = Front(b, w, lambda c: (c, 62.85), up=-1); f.w3(57.4, 59.45, "hi", tall=(1, 2, 3), short=(0, 4)); f.channel((56.45, 56.75)); f.w2(53.25); f.vents(54.7, 2)
    g = Front(b, w, lambda c: (c, 59.55), up=-1); g.w1(37.55, 45.2); g.w2(34.6, 41.0, 48.0); g.pipe(42.85); g.vents(39.3, 2); g.vents(46.7, 2)
    x = Front(b, w, lambda c: (32.45, c), up=-1, far=False); x.uprights(48.7, 52.3, 55.9)   # both walls of the gap between the two arms are blank
    k = Front(b, w, lambda c: (c, 45.05), far=False); k.w1(34.75); y = Front(b, w, lambda c: (c, 46.6), far=False); y.w1(40.0)
    # south arm: the mirror image of the west arm about x = 29.4, as far as trees and shadows let one see
    g2 = Front(b, w, lambda c: (c, 59.65), up=-1); g2.w1(21.3, 13.6); g2.w2(24.6, 18.2, 11.0); g2.pipe(16.1); g2.vents(19.6, 2); g2.vents(12.2, 2)
    f2 = Front(b, w, lambda c: (c, 61.35), up=-1); f2.w3(-.05, 2.0, "lo", tall=(1, 2, 3), short=(0, 4)); f2.channel((2.65, 2.95)); f2.w2(7.35); f2.vents(5.0, 2)
    v2 = Front(b, w, lambda c: (-1.05, c), up=-1); v2.w1(51.65); v2.w2(55.3); v2.w3(58.1, 60.15, "hi", tall=(1, 2, 3), short=(0, 4)); v2.channel((57.05, 57.35)); v2.vents(53.7, 2)
    x2 = Front(b, w, lambda c: (26.1, c), far=False); x2.uprights(48.7, 52.3, 55.9)
    k2 = Front(b, w, lambda c: (c, 45.05), far=False); k2.w1(23.47); y2 = Front(b, w, lambda c: (c, 46.6), far=False); y2.w2(18.58)
    # south-east front: measured to y 10, further on the rhythm of the north-west front, which agrees with it there
    q = Front(b, w, lambda c: (1.2, c), up=-1); q.channel((4.05, 4.35)); q.w3(1.56, 3.61, "lo", tall=(2, 3), short=(1, 4)); q.w2(6.15, 9.35, floors=(1, 2, 3, 4)); q.w2(15.65, 23.3, 29.65, 32.75, 39.1); q.w1(19.5, 35.85, 43.0)
    q.bay(10.75, 14.25, (11.15, 13.20, "lo"), 12.1); q.bay(24.75, 28.25, (25.2, 27.25, "lo"), 26.15); q.pipe(17.4); q.pipe(34.1)
    for c in (7.8, 21.4, 31.2, 37.6, 41.1): q.vents(c, 2, (1, 2, 3, 4) if c < 10 else (0, 1, 2, 3, 4))
    # south-west court: its west corner measured on a photograph taken there (_a12), the rest from the aerials
    c1 = Front(b, w, lambda c: (41.1, c), up=-1, far=False); c1.w2(27.0, 33.22, 39.3); c1.w1(29.85, 36.25, 42.2); c1.pipe(27.97, top=False); c1.vents(37.7, 2, (1, 2, 3, 4))
    c2 = Front(b, w, lambda c: (c, 27.95), up=-1, far=False); c2.w1(35.35, 30.75, 26.5, 21.7, 17.2); c2.pipe(33.15, top=False); c2.vents(28.65, 2, (1, 2, 3, 4)); c2.vents(19.4, 2)
    c3 = Front(b, w, lambda c: (17.7, c), far=False); c3.w2(32.0, 38.1); c3.w1(35.05, 41.1); c3.vents(36.6, 2)
    return [a, v, f, g, x, k, y, g2, f2, v2, x2, k2, y2, q, c1, c2, c3]


# ------------------------------------------------------------------------------------------------------------------------ porch, tower, roof
def porch(b):
    """Open corner under the north-east end: brick floor, square columns, granite walls, white glazed entrance."""
    X, Y, GY = 1.50, 6.20, 2.28; inner = [(1.2, 10.47), (X, 10.47), (X, Y), (5.10, Y), (5.10, GY), (8.67, GY)]
    v = b.walls(inner, PORCH, FLOOR - .5, STONE, closed=False, shadow=False, name="porch", uvk=STONES); s, d = v[1], v[2]
    leaf = Leaf("g", (), stile=.10, kick=.26, hmat="aluminium")
    d.put(Curtain(1.49, 3.0, cols=[.33, .93], rows=[.70], cap=(.07, .10), mat=FRAME, glass="glass_curtain", doors={1: leaf}, use="lobby"), d.u_of(2.255, Y), FLOOR)
    for a, c, n in ((6.26, 7.20, 1), (7.82, 10.40, 3)): s.put(Curtain(c - a, 3.0, cols=n, rows=[.70], cap=(.07, .10), mat=FRAME, glass="glass_curtain", use="lobby"), s.u_of(X, (a + c) / 2), FLOOR)
    for x0, x1, y0, y1 in ((1.27, 1.95, 1.18, 1.85), (1.27, 1.95, 4.40, 5.06), (1.27, 1.95, 7.17, 7.85), (7.93, 8.60, 1.18, 1.85)): b.box(x0, x1, y0, y1, FLOOR - .5, PORCH, GREY, skip="TD", tint=TG + 10, collide=True)
    ring = [(1.2, 1.11), (8.67, 1.11), (8.67, GY), (5.10, GY), (5.10, Y), (X, Y), (X, 10.47), (1.2, 10.47)]
    b.poly([(*p, PORCH) for p in ring[::-1]], SOFFIT, tint=120)                               # ceiling
    floor = [(.75, .62), (9.0, .62), (9.0, GY), (5.10, GY), (5.10, Y), (X, Y), (X, 10.47), (.75, 10.47)]; b.poly([(*p, FLOOR) for p in floor], "paver_herring", lod=MID); b.collide(np.array([(*p, FLOOR) for p in floor]), earcut(floor))
    b.sweep([(.75, 10.47), (.75, .62), (9.0, .62), (9.0, GY)], Profile(0, -.6).to(0, 0), "paver_herring", z=FLOOR, caps=False, lod=MID, min_out=(0, 0, 0))
    for x, y in ((3.3, 1.75), (6.8, 1.70), (3.3, 4.2)):
        with b.at(x, y, PORCH - .012) as p: p.box(-.11, .11, -.11, .11, 0, .02, "lamp_glow", skip="T", lod=FINE); p.mark("light", 0, 0, -.02, d=(0, 0, -1), light="spot")


def earcut(ring):
    from kit.mesh import earcut2
    r = np.asarray(ring, float); return earcut2([r], np.zeros(len(r)))


def roof(b, w):
    """Tower above the roof, bands of red shingles, parapets, deck and what stands on it."""
    up = b.walls([(15.14, 11.3), (15.14, 14.97), (11.2, 14.97), (11.2, 2.28)], TOP, DECKZ - .5, GREY, closed=False, shadow=False, collide=False, name="tower", tint=TG)
    b.sweep(TOWER, Profile(0, 0).to(.05, 0).to(.05, .13).to(.11, .15).to(.11, .32).to(-.30, .32).to(-.30, 0), TRIM, z=TOP, closed=True, tint=TT, tol=(0, .02, .1), min_out=(0, 0, 0)); b.poly([(*p, TOP + .1) for p in TOWER], DECK, tint=TD)
    for f in (w.near(13, 1.43), w.near(15.14, 5), *up):
        with f.on(0, 0, lod=FINE) as p: p.quad((0, -.004, 37.375), (f.L, -.004, 37.375), (f.L, -.004, 37.391), (0, -.004, 37.391), JOINT, tint=TJ)
    soffit(b, EAVES, [r[0] for r in RING], SOF, RUNS); bands(b, RUNS, EAVE, ends=((0, 0), (2, 1), (3, 0), (3, 1), (4, 0), (4, 1)), short=(0,), sof=SOF); deck(b, EAVES, RUNS, DECKZ)
    parapet(b, [(6.4, 2.28), (9.85, 2.28)], 38.65, DECKZ, thick=.40, face=SOF); parapet(b, [(9.85, 2.28), (11.2, 2.28)], 38.95, DECKZ, thick=.40, face=SOF)                               # beside the tower
    parapet(b, [(35.2, 13.5), (43.5, 13.5)], PAR + .17, DECKZ, thick=.30, face=SOF)                                                                                                    # in the inner corner of the court
    parapet(b, [(41.1, 43.6), (41.1, 25.15), (37.85, 25.15), (37.85, 27.95), (15.05, 27.95), (15.05, 29.7), (17.7, 29.7), (17.7, 43.6)], PAR + .17, DECKZ); parapet(b, [(57.4, 47.0), (57.4, 48.85)], PAR + .17, DECKZ); parapet(b, [(2.3, 48.85), (2.3, 47.0)], PAR + .17, DECKZ)
    # heat pumps, one for every flat, in rows, and the hoods of their lines: read off two oblique aerials of June 2024 and the nadir one of October 2025, +-.3 m
    for a, c in PUMPS: units(b, a, c, 1.3, DECKZ)
    curbs(b, HOODS, DECKZ, PUMPS)


PUMPS = (((6.95, 5.2), (6.95, 42.6)), ((12.15, 25.9), (12.15, 31.3)), ((12.12, 32.8), (12.12, 46.5)), ((12.55, 47.4), (12.55, 53.5)), ((10.9, 16.4), (10.9, 19.0)), ((3.85, 51.9), (3.85, 57.3)), ((8.25, 47.6), (8.25, 54.5)), ((15.55, 43.0), (15.55, 48.9)), ((14.6, 53.85), (20.3, 53.85)),
         ((15.9, 51.25), (21.35, 51.25)), ((12.2, 22.75), (13.5, 22.75)), ((15.2, 22.75), (41.4, 22.75)), ((42.9, 22.5), (45.5, 22.5)), ((15.7, 16.95), (46.4, 16.95)), ((31, 15.5), (34.9, 15.5)), ((46.9, 38.3), (46.9, 49.4)), ((46.8, 20.95), (46.8, 37.2)), ((46.9, 11.2), (46.9, 15.3)), ((46.85, -7.8), (46.85, 9.8)),
         ((51.55, 37.8), (51.55, 56.7)), ((51.65, 26.4), (51.65, 36.6)), ((51.6, 11.9), (51.6, 22.0)), ((51.25, -6.3), (51.25, 10.7)), ((45.1, 52.8), (45.1, 57.0)), ((46.95, 54.7), (46.95, 56.9)), ((45.0, 47.0), (45.0, 49.6)), ((39.25, 53.1), (43.95, 53.1)), ((37.9, 48.6), (42.25, 48.6)),
         ((54.1, 57.7), (55.5, 57.7)), ((53.3, 56.1), (55.9, 56.1)), ((53.9, 53.8), (55.3, 53.8)), ((45.1, -7.0), (45.1, -7.0)), ((48.9, -7.7), (48.9, -5.1)), ((6.3, 53.3), (6.3, 55.0)), ((6.4, 57.4), (7.9, 57.4)), ((17.0, 49.0), (17.0, 49.0)))
HOODS = ((16.9, 21.0), (21.7, 21.0), (26.05, 20.95), (30.9, 21.1), (34.75, 21.0), (41.75, 21.0), (17.0, 18.6), (21.8, 18.65), (26.2, 18.55), (30.9, 18.6), (34.6, 18.6), (41.9, 18.4), (45.5, 14.95), (45.6, 11.6), (49.4, 19.9), (49.3, 21.5), (52.9, 15.0), (53.0, 5.1), (48.2, 2.5), (48.1, -2.9), (53.3, -5.1), (53.0, -7.0),
         (47.8, 42.4), (50.0, 42.5), (45.6, 38.1), (52.9, 38.0), (48.1, 27.6), (52.9, 28.8), (47.9, 53.6), (49.8, 48.4), (53.0, 51.9), (5.2, 42.2), (5.2, 33.0), (5.1, 27.7), (5.1, 21.2), (9.9, 26.0), (8.2, 10.2), (5.3, 5.3), (13.3, 39.6), (13.4, 33.1), (3.9, 49.1), (5.5, 59.2), (14.2, 52.4), (9.7, 48.5))


def build():
    b = Building("the-ridge", "The Ridge (west building)", osm=["way/1268449468"], origin=(742.10, 167.38), angle=142.455, floors=FLOORS); b.thrift = "far"; b.services = None; b.entrance = (2.58, 6.20); Front.sof = SOF
    P = [r[0] for r in RING]; n = len(P); foot = []
    for i, (p, k, z0, z1) in enumerate(RING): g = b.ground_along(np.array(p), np.array(P[(i + 1) % n])); foot.append(z0 if z0 is not None else min(18.5, float(np.nanmin(g)) - .45))
    w = b.walls(P, [r[3] or WT for r in RING], foot, CREAM, shadow=False, thrift=True, tint=TC, uvk=STONES); skin(w, [r[1] for r in RING]); F = court(b, w) + outer(b, w); belts(w, F)
    for f in F: f.finish()
    porch(b); roof(b, w)
    low = [(8.67, 2.28), (5.10, 2.28), (5.10, 6.20), (1.50, 6.20), (1.50, 10.47), (1.2, 10.47)]; i, j = P.index((8.67, 2.28)), P.index((1.2, 10.47))
    b.shadow(*prism_mesh(outline(low + P[i + 1:j]), 18.6, 37.2)); b.shadow(*prism_mesh([(1.2, 1.11), (8.67, 1.11)] + low, PORCH, 37.2))                                               # light falls into the porch
    b.shadow(*prism_mesh(outline(EAVES), 37.0, 37.9)); b.shadow(*prism_mesh(TOWER, 37, TOP + .3))
    b.note("The Ridge, west building: windows of the south-east front beyond the first ten metres and in its first corner bay are hidden by trees on every photograph; they follow the rhythm of the north-west front.")
    b.note("The Ridge, west building: windows of the north-west and south-west fronts were read off the nadir aerial of 2025 (+-0.15 to 0.3 m along the wall) and stand at the measured heights of the court; those of the south arm's ends and of its south-east side are partly or wholly by analogy with the west arm.")
    b.note("The Ridge, west building: one wall of the gap between the two south-west arms is seen blank, the other is drawn blank by analogy; ground floor of the hidden fronts like that of the court towards Haygood Drive.")
    b.note("The Ridge, west building: the south-west court is measured only in its west corner; windows of its other walls come from the aerials and the rhythm of the measured ones.")
    b.note("The Ridge, west building: rows and number of the heat pumps and the places of the hoods where their lines go through the roof were read off aerials (+-0.3 m); size and make of the pumps, the bundles of lines beside them, vent pipes, drains and the door from the tower to the deck are plausible.")
    b.note("The Ridge, west building: the glazed side of the entrance lobby under the porch (south-east), the fittings of the entrance door and the lamps in the ceiling are plausible, not measured.")
    return b


if __name__ == "__main__": build().save(budget=(60000, 9000, 1800), check="--check" in sys.argv)
