"""R. Randall Rollins Building (SLAM, 2022), Rollins School of Public Health: a curved hall of limestone and glass on the plaza with a roof terrace on top, behind it six white
storeys round a deep field of glass, a glass box towards Clifton Road and a flat hipped roof of clay tiles that floats far out over the walls.

Numbers and sources: docs/buildings/centre-randall-rollins.md. x runs along the plaza from the Grace Crum Rollins Building to the south-east, y into the building towards Clifton Road;
all heights are game heights. The hall is an arc: hp(a) is its point at a degrees from the depth axis. The house is younger than the lidar: everything is measured in six solved
photographs, the outline of the university and a section of the architects."""
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shapely.geometry import LineString, Point
from _rsph_parts import *
from _randall_parts import A0, A1, Airy, BAYS, C, HALF, PR, R, hp, inside, shade

F = (15.66, 20.72, 25.15, 29.27, 33.54, 37.81, 42.07, 46.34, 50.61)       # floors
ZT, ZS, ZH = 25.15, 16.43, 24.09                                           # terrace, sill and head of the tall glass of the hall
ZC = 26.03                                                                 # top of the hall
ZU, ZP, ZB, ZL = 28.45, 51.88, 50.74, 29.50                                # white storeys: underside, parapet; parapet of the glass box; string course over the limestone
GND = 14.3                                                                 # foot of the walls, under the drawn ground
WHITE, WT, STONE, ST = "stucco_smooth", 145, "limestone_dressed", 170
FR, FT, DK, LT = "paint_cream", 10, "metal_panel_dark", "metal_panel_light"  # champagne metal with its tint, dark and light metal
HF, HT = "metal_taupe_light", 150                                             # window frames of the hall: a darker champagne, half as light as the stone (photographs rsph/047, 048, 076)
BRZ, BRL, GRAN, PINK, PT, PL = "metal_taupe", "metal_taupe_light", "granite", "marble_rosa", 45, 170
GL = GB = "glass_petrol"; GX, GS = "glass_blue", "glass_petrol"; HG, CL = "glass_clear", 48   # glass: white storeys and link; south-east and street side; hall (one looks through it: half of the light)
UPR, UT = "metal_panel_light", 90                                          # uprights of the white storeys
ROWS = dict(top=(46.67, 50.04, (49.3,), ()), mid=(38.03, 45.05, (40.77, 41.52, 42.25), (2,)), low=(30.58, 36.50, (32.19, 33.01, 33.77), (2,)))   # windows: foot, head, bars (the lowest one carries the sunshade), rows closed in mint
D = .25                                                                    # depth of the windows
below = lambda z: max(f for f in F if f <= z + .6)                         # floor of the storey a window belongs to
above = lambda z: min((f for f in F if f > below(z) + .1), default=F[-1])  # floor of the storey over it
mint = lambda z, k=.74: dict(enamel=(z - below(z), k, 200))                # pale green fields behind the glass of an opening whose sill is at z


def storey(z, row, i, a, c, cells=(0,)):
    """Room behind an opening whose sill is at z, and the change to the next storey from the given row of lights on. a, c: which rooms are lit, see rooms()."""
    r, q = rooms(below(z), i, lit=a, cells=cells), rooms(above(z), i, lit=c, cells=cells); return r, dict(lift=(row, above(z) - below(z), (q - r) % 256))


def cuts(widths):
    """Widths of the lights as positions of the bars (fractions)."""
    s = np.cumsum(widths); return [float(v / s[-1]) for v in s[:-1]] if len(widths) > 1 else 1


def bars(z0, z1, *z): return [(v - z0) / (z1 - z0) for v in z if z0 + .02 < v < z1 - .02]


def strip(p, x0, x1, z, h, out, mat, tint=None, back=.02, lod=ALL):
    """Thin plate or course in front of a wall, its top at z."""
    p.box(x0, x1, -out, back, z - h, z, mat, skip="B", tint=tint, lod=FINE, bevel=0)
    if 1 in lod: p.quad((x0, -out, z - max(h, .09)), (x1, -out, z - max(h, .09)), (x1, -out, z), (x0, -out, z), mat, tint=tint, lod=(1,))


def win(f, u0, u1, widths, rows=("top", "mid", "low"), corner=0, use="office", n=0, glass=GL):
    """A column of windows with sunshade and sill. corner: -1 it goes on round the corner of the house at the left end, 1 at the right end."""
    for i, r in enumerate(rows):
        z0, z1, lines, pale = ROWS[r]; lit = lambda k: ((0, .22), (.3, .6), (.75, 1))[(f.i + k + int(u0)) % 3]; room, up = storey(z0, 3, f.i * 5 + int(u0 * 3) + n, lit(2 * i), lit(2 * i + 1))
        f.put(Glazing(u1 - u0, z1 - z0, cuts(widths), bars(z0, z1, *lines), cap=(.055, .07), hcap=(.045, .06), mat=UPR, mtint=UT, glass=glass, spandrel=pale, depth=D, mitre=(corner < 0, corner > 0), **mint(z0), **(up if pale else {})), (u0 + u1) / 2, z0, use=use, room=room)
        with f.on() as p:
            for z, h, o, m, t in ((lines[0], .07, .33, BRZ, None), (z0, .13, .13, WHITE, 120)):       # the plate of the front covers the corner, the one of the side starts behind it
                a, c = ((D if m == BRZ else .02) if corner < 0 else u0 - (.04 if m == WHITE else 0)), (u1 + o if corner > 0 else u1 + (.04 if m == WHITE else 0)); strip(p, a, c, z, h, o, m, t, back=D if m == BRZ else .02)


# ---------------------------------------------------------------------------------------------------------------------- white storeys, glass box
def body(b):
    o = Outline(); LOW = GND
    for n, q, top, foot in (("main", (10.72, -1.81), ZP, ZU), ("s1", (47.58, -1.81), ZP, ZU), ("slot", (47.58, -.95), ZP, ZU), ("s2", (48.33, -.95), ZP, ZU), ("se", (48.33, -3.09), ZP, LOW), ("SE", (57.0, -3.09), ZP, LOW), ("eN", (57.0, 15.5), ZP, LOW), ("eE", (51.8, 15.5), ZP, LOW),
                            ("st", (51.8, 24.23), ZP, ZU), ("bE", (41.12, 24.23), ZB, 28.9), ("box", (41.12, 26.55), ZB, 28.9), ("bN", (-.32, 26.55), ZB, 28.9), ("bS", (-.32, 16.98), ZB, 28.9), ("NW", (.85, 16.98), ZP, ZU), ("wN", (.85, 8.6), ZP, ZU), ("wS", (6.4, 8.6), ZP, ZU), ("W", (6.4, .11), ZP, 24.9), ("wE", (10.72, .11), ZP, 24.9)): o.add(n, q, top, foot)
    w = b.walls(o.p, o.z, o.f, WHITE, name="white storeys", tint=WT, collide=False, shadow=False, thrift=True, lod=MID); k = lambda n: o.of(w, n)
    b.shadow(*prism_mesh([(6.4, .11), (10.72, .11), (10.72, -1.81), (47.9, -1.81), (47.9, -3.09), (57, -3.09), (57, 15.5), (51.8, 15.5), (51.8, 24.23), (41.12, 24.23), (41.12, 26.6), (-.3, 26.6), (-.3, 16.98), (.85, 16.98), (.85, 8.6), (6.4, 8.6)], ZU, ZP)); b.shadow(*prism_mesh([(48.33, -3.09), (57, -3.09), (57, 15.5), (51.8, 15.5), (48.33, 8.4)], GND, ZU)); lid(b, o.p, 50.3, "roof_membrane", lod=MID)
    level = (32.25, 36.5, 40.75, 45.0, 49.3)

    # ---------------------------------------------------------------- plaza side: two columns of windows, the deep field of glass, the block at the south-east corner
    f = k("main"); u = lambda x: x - 10.72
    for a, c in ((13.01, 15.95), (17.59, 20.58)): win(f, u(a), u(c), (1, 1))
    x0, x1, z0, z1, dp = 22.17, 45.18, 30.15, 50.2, 1.45; bk = f.recess(Void(x1 - x0, z1 - z0, passage=False, depth=dp), u((x0 + x1) / 2), z0, mat=BRL, name="field of glass"); m = bk.L / 2
    for i, (a, c) in enumerate(zip((z0, 32.19, 36.50, 40.77, 45.0, 49.3), (32.19, 36.50, 40.77, 45.0, 49.3, z1))):                                      # storeys from one sunshade to the next: clear strip, mint, tall glass
        g = [(0, 0)] if i in (0, 5) else [(a + .80, a + 1.56)]; r = bars(a, c, *g[0]) if i not in (0, 5) else 1; room, up = storey(a, 2, 3 + i, 2, 2, range(-3, 4))
        bk.put(Glazing(x1 - x0, c - a, 15, r, cap=(.055, .09), hcap=(.045, .06), mat=UPR, mtint=UT, glass=GL if i < 5 else "louver", spandrel=(1,) if i not in (0, 5) else (), depth=.03, reveal=BRL, bare=(0, 1, 2, 3), **mint(a), **(up if i not in (0, 5) else {})), m, a, use="office", room=room)
        with bk.on(m) as p:
            if i: strip(p, -(x1 - x0) / 2, (x1 - x0) / 2, a + .03, .09, .42, BRZ, back=.0)
    with f.on() as p: strip(p, u(x0) - .1, u(x1) + .1, z0, .16, .10, WHITE, 120)
    joints(f, up=[(u(16.77), ZU, ZP), (u(21.4), ZU, ZP), (u(46.35), ZU, ZP), (u(11.9), ZU, ZP)], level=[(z, 0, f.L) for z in level])
    f = k("se"); win(f, 52.27 - 48.33, f.L, (1, 1, 1), corner=1); joints(f, up=[(1.95, ZL, ZP)], level=[(z, 0, f.L) for z in level])
    f = k("SE"); y = lambda v: v + 3.09; win(f, 0, y(.60), (.71, 1.52, 1.5), corner=-1); win(f, y(9.58), y(14.2), (1, 1, 1)); joints(f, up=[(y(v), ZL, ZP) for v in (2.06, 5.13, 8.18)], level=[(z, 0, f.L) for z in level])
    # ---------------------------------------------------------------- the other sides
    f = k("eE"); win(f, f.L - 1.55, f.L, (1,), corner=1); joints(f, level=[(z, 0, f.L) for z in level]); f = k("eN"); joints(f, level=[(z, 0, f.L) for z in level])
    f = k("st"); win(f, 0, 51.8 - 47.57, (.7, 1.52, 1.5), corner=-1); joints(f, up=[(6.2, ZU, ZP)], level=[(z, 0, f.L) for z in level])
    f = k("NW"); y = lambda v: 16.98 - v; win(f, y(15.20), y(12.36), (1, 1)); win(f, y(10.03), f.L, (1,), corner=1); joints(f, up=[(y(11.2), ZU, ZP)], level=[(z, 0, f.L) for z in level])
    f = k("wN"); win(f, 0, 2.56 - .85, (1,), corner=-1); joints(f, level=[(z, 0, f.L) for z in level])
    f = k("wS"); win(f, f.L - 1.5, f.L, (1,), corner=1); joints(f, level=[(z, 0, f.L) for z in level])
    f = k("W"); win(f, 0, 9.66 - 6.4, (1, 1), corner=-1); joints(f, level=[(z, 0, f.L) for z in (28.6, *level)])
    b.note("The narrow windows on the hidden sides of the white storeys (E notch, return of the west block) follow the corner windows that can be seen.")
    # thin moulding along the parapets, string course over the limestone
    for n in ("main", "s1", "slot", "s2", "se", "SE", "eN", "eE", "st", "NW", "wN", "W", "wE"): w.band(ZP - .02, Profile(0, 0).to(.05, 0).to(.09, .05).to(.09, .13).to(-.25, .14), WHITE, sides=[k(n).i], tint=120, lod=MID, tol=(0, .02, .3))
    w.band(ZP - .47, Profile(0, 0).to(.05, 0).to(.05, .45).to(0, .45), WHITE, sides=[k("NW").i, k("wN").i], tint=130, lod=MID)
    # their inner side, seen from the air between them and the eaves; the last one: parapet of the glass box
    for q, z, m, t in (([(48.33, -.70), (47.33, -.70), (47.33, -1.56), (10.97, -1.56), (10.97, .25)], ZP + .12, WHITE, WT), ([(6.45, 8.85), (1.10, 8.85), (1.10, 16.98), (.85, 16.98)], ZP + .12, WHITE, WT), ([(41.12, 24.23), (41.12, 23.98), (51.55, 23.98), (51.55, 22.5)], ZP + .12, WHITE, WT), ([(.08, 17.0), (.08, 26.15), (40.72, 26.15), (40.72, 24.23)], ZB, FR, FT + 20)): b.walls(q, z, 50.28, m, closed=False, name="inner side of a parapet", tint=t, collide=False, shadow=False, lod=MID)

    # ---------------------------------------------------------------- glass box towards Clifton Road: five storeys, 27 lights, double brown fascias, single sunshades round the north corner
    for n in ("bE", "box", "bN", "bS"): k(n).zone(0, 60, FR, tint=FT + 20)
    band = (46.51, 42.28, 37.99, 33.72); st = (29.47, 33.72, 37.99, 42.28, 46.51, 49.28); sun = (32.19, 36.51, 40.77, 45.00)
    def glazed(f, u0, u1, n, far_, room, use="office"):
        for i, (a, c) in enumerate(zip(st, st[1:])):
            low = a + (1.42 if i == 0 else 1.25); s = sun[i] if i < 4 else None; e = [u0 + (u1 - u0) * far_] if 0 < far_ < 1 else []; X = [u0, *e, u1]
            for q, (p0, p1) in enumerate(zip(X, X[1:])):
                shade = far_ == 1 or q == 1; r = bars(a, c, s) if shade and s else bars(a, c, low); nn = max(1, round(n * (p1 - p0) / (u1 - u0)))
                f.put(Glazing(p1 - p0, c - a, nn, r, cap=(.04, .012), hcap=(.05, .03), mat="metal_pewter", mtint=170, glass=GX, depth=.06, paint="plate", bare=(0, 1, 2, 3)), (p0 + p1) / 2, a, use=use, room=room + 11 * i)
                if shade and s:
                    with f.on() as p: strip(p, p0, p1, s, .09, .34, BRZ, back=.05)
    f = k("box"); glazed(f, .06, f.L - .06, 27, 23 / 27, 100); g = k("bN"); glazed(g, .06, g.L - .06, 6, 1, 160); ix = [f.i, g.i]
    for z in band: w.band(z - .38, Profile(0, 0).to(.30, 0).to(.30, .07).to(.08, .08).to(.08, .30).to(.30, .31).to(.30, .38).to(0, .38), BRZ, sides=ix, across=True, lod=FINE); w.band(z - .38, Profile(0, 0).to(.30, 0).to(.30, .38).to(0, .38), BRZ, sides=ix, across=True, lod=(1,))
    every = [k(n).i for n in ("bE", "box", "bN", "bS")]
    w.band(49.28, Profile(-.05, 0).to(.30, 0).to(.30, 1.02).to(.26, 1.04).to(.26, 1.10).to(.34, 1.12).to(.34, 1.46).to(-.4, 1.46), FR, sides=every, across=True, tint=FT + 20, lod=MID); w.band(28.86, Profile(-.6, 0).to(.30, 0).to(.30, .55).to(0, .61), FR, sides=every, across=True, tint=FT + 20, lod=MID)
    with f.on() as p:                                                      # joints of the panels
        for i in range(1, 27): x = .06 + (f.L - .12) * i / 27; [p.quad((x - .008, -y0, a), (x + .008, -y0, a), (x + .008, -y0, c), (x - .008, -y0, c), "paint_grey", lod=FINE) for a, c, y0 in ((49.30, 50.28, .305), (50.42, 50.72, .345), (28.88, 29.40, .305))]
    for x, y, r in ((8.3, 26.85, 180), (20.5, 26.85, 180), (32.9, 26.85, 180), (-.62, 21.1, -90)):              # small black lamps on the upper fascia (photograph rsph/074)
        with b.at(x, y, 49.9, rot=r) as p: p.box(-.06, .06, -.17, 0, -.05, .06, "paint_black", skip="B", lod=FINE, bevel=0)
    return w, o


def attic(b):
    """Set-back top storey between the parapets and the ceiling of the eaves."""
    r = [(6.45, 22.5), (6.45, .25), (48.33, .25), (48.33, -3.0), (56.9, -3.0), (56.9, 15.4), (51.7, 15.4), (51.7, 22.5)]; w = b.walls(r, 55.2, 50.2, WHITE, name="attic", tint=WT, collide=False, shadow=False, thrift=True, lod=MID); f = w[1]; u = lambda x: x - 6.45
    op = lambda W, H, n: Glazing(W, H, n, 1, cap=(.06, .05), mat=FR, mtint=FT, glass=GL, depth=.16, use="office")
    for i, (a, c) in enumerate(((13.07, 16.0), (17.66, 20.65))): f.put(op(c - a, 1.9, 3), u((a + c) / 2), 52.65, room=rooms(F[-1], i, lit=(.4, 1)))
    f.put(Panel(12.4, 1.5, DK, depth=.5), u(36.2), 52.2)
    f = w[7]
    for i, x in enumerate((13.45, 21.86, 26.5, 31.1, 35.8, 44.25)): f.put(op(2.9, 1.75, 3), 51.7 - x, 52.65, room=rooms(F[-1], 2 + i, lit=((.4, 1), (0, .2))[i % 3 == 1]))
    return w


# ---------------------------------------------------------------------------------------------------------------------- roof
EAVE, PENT = (2.19, -6.44, 57.93, 25.12), (8.63, .13, 51.74, 18.52)        # tile edge, white penthouse: x0, y0, x1, y1
ZE, KT, KS, BR = 55.30, .424, .40, 1.10                                    # height of the tile edge, slope of the tiles, of the ceiling under the eaves, width of its level border
HOLE = (30.2, -2.9, 42.75, -.95)                                           # opening through the roof (aerials of 2021, 2023 and 2025, photograph rsph/047)
SEPS = ((35.12, 36.1), (37.12, 37.98))                                     # the two walls across it
YARD, XM, ZY = (17.9, 2.55, 29.25, 15.55), 23.35, 63.55                    # on the roof of the penthouse: a small house at the left, at its right an open yard for an air handler behind the same white wall; the wall between them; their top
TP = 10                                                                    # membrane of the penthouse: light and even, a little greyer than new
TILE, TT = "roof_tile_pale", 170                                                                   # colour of the tiles on all four slopes in the aerial of 2025: (.42, .17, .15), a third paler than those of Claudia Nance


def rect(q, d=0.0): x0, y0, x1, y1 = q; return [(x0 + d, y0 + d), (x1 - d, y0 + d), (x1 - d, y1 - d), (x0 + d, y1 - d)]


def roof(b, attic_):
    ring = rect(EAVE); hole = rect(HOLE); G = "paint_cream"; up = lambda y: ZE + KT * (y - EAVE[1])
    r = b.roof(ring, z=ZE, pitch=float(np.degrees(np.arctan(KT))), to=58.4, deck="roof_membrane", mat=TILE, tint=TT, holes=[hole], name="roof", caps=False, valley="", tiles=False, shadow=False); r.carry(attic_, .30)   # the walls of the attic end between ceiling and tiles
    hip = Profile(-.17, -.05).to(-.11, .05).to(0, .10).to(.11, .05).to(.17, -.05); t = (58.4 - ZE) / KT
    for p, q in zip(rect(EAVE), rect(EAVE, t)): b.sweep([(*p, ZE + .02), (*q, 58.42)], hip, TILE, tint=TT - 20, lod=FINE)
    # edge: rounded ends of the tiles over a gutter board, white fascia, level border, step, ceiling that rises with the roof
    b.sweep(ring, Profile(0, 54.80).to(0, 55.22).to(.05, 55.22).to(.05, 55.30).to(-.3, 55.40), G, closed=True, tint=90, lod=MID); lid(b, ring, 54.80, G, down=True, lod=MID, holes=[rect(EAVE, BR)], tint=70)
    n = int(((EAVE[2] - EAVE[0]) + (EAVE[3] - EAVE[1])) * 2 / .30)
    for i in range(4):
        p, q = np.array(ring[i]), np.array(ring[(i + 1) % 4]); L = np.hypot(*(q - p)); d = (q - p) / L; k = int(L / .29)
        with b.at(*p, 0, rot=90 * i) as c:
            X = np.linspace(.15, L - .15, k)
            V = np.array([[x + dx, -.06, z] for x in X for dx, z in ((-.10, 55.26), (.10, 55.26), (.0, 55.40))]); c.emit(V, np.arange(len(V)).reshape(-1, 3), np.broadcast_to([0, -1.0, 0], (len(V), 3)), V[:, [0, 2]], TILE, tint=90, lod=FINE)      # ends of the round tiles
    B0, zb = rect(EAVE, BR), 54.90; b.sweep(B0, Profile(0, 54.80).to(0, zb).to(-.05, zb), G, closed=True, lod=FINE, tint=60)
    W = [(6.45, .25), (48.33, .25), (48.33, -3.0), (56.83, -3.0), (56.83, 22.5), (6.45, 22.5)]                                                       # walls of the attic; the ceiling ends there
    zc = lambda x, y: zb + KS * min(x - EAVE[0] - BR, EAVE[2] - BR - x, y - EAVE[1] - BR, EAVE[3] - BR - y)
    (x0, y0), (x1, y1) = B0[0], B0[2]; q = lambda *P, holes=(): b.poly([(x, y, zc(x, y) + .001) for x, y in P][::-1], "cast_stone_tan", lod=MID, tint=20, holes=[[(x, y, zc(x, y)) for x, y in h] for h in holes])
    hx = lambda y: x0 + (y - y0)                                           # hip of the west corners
    q((x0, y0), (48.33, y0), (48.33, .25), (hx(.25), .25), holes=[rect(HOLE)]); q((48.33, y0), (x1, y0), (x1 - (-3.0 - y0), -3.0), (48.33, -3.0));
    q((x0, y1), (x0, y0), (hx(.25), .25), (6.45, .25), (6.45, 22.5), (x0 + (y1 - 22.5), 22.5)); q((x1, y1), (x0, y1), (x0 + (y1 - 22.5), 22.5), (x1 - (y1 - 22.5), 22.5)); q((x1, y0), (x1, -3.0), (x1 - (-3.0 - y0), -3.0))
    d = y1 - 22.5; q((x1, 22.5), (x1, y1), (x1 - d, 22.5)); q((51.7, 15.4), (x1, 15.4), (x1, 22.5), (x1 - d, 22.5), (51.7, y1 - (x1 - 51.7))); q((51.7, y1 - (x1 - 51.7)), (x1 - d, 22.5), (51.7, 22.5))      # notch at the east corner
    # opening: light metal lining between ceiling and tiles, a broad flashing round it on the tiles, two walls across it
    h = rect(HOLE); fl = [(29.95, -3.35), (43.0, -3.35), (43.0, -.3), (29.95, -.3)]; sl = lambda q, dz: [(x, y, up(y) + dz) for x, y in q]
    for p, c in zip(h, h[1:] + h[:1]): b.quad((*c, zc(*c)), (*p, zc(*p)), (*p, up(p[1]) + .12), (*c, up(c[1]) + .12), LT, tint=100)
    b.sweep([(*p, up(p[1]) + .12) for p in h], Profile(-.0, -.12).to(.12, -.12).to(.12, .02).to(-.04, .02).to(-.04, -.12), LT, closed=True, tint=110, lod=FINE); b.poly(sl(fl, .03), LT, lod=MID, tint=120, holes=[sl(h, .03)[::-1]]); b.poly(sl(fl, .12), LT, lod=FAR, tint=120, holes=[sl(h, .12)[::-1]])
    for x0_, x1_ in SEPS:
        y0_, y1_ = HOLE[1], HOLE[3]; b.quad(*sl([(x0_, y0_), (x1_, y0_), (x1_, y1_), (x0_, y1_)], .10), LT, tint=120); b.quad(*[(x, y, zc(x, y) + .05) for x, y in ((x0_, y1_), (x1_, y1_), (x1_, y0_), (x0_, y0_))], LT, tint=100, lod=MID)
        b.quad((x1_, y0_, zc(x1_, y0_)), (x1_, y1_, zc(x1_, y1_)), (x1_, y1_, up(y1_) + .1), (x1_, y0_, up(y0_) + .1), LT, tint=90, lod=MID); b.quad((x0_, y1_, zc(x0_, y1_)), (x0_, y0_, zc(x0_, y0_)), (x0_, y0_, up(y0_) + .1), (x0_, y1_, up(y1_) + .1), LT, tint=90, lod=MID)
    lid(b, rect(EAVE), 54.82, G, down=True, lod=FAR, tint=60, holes=[hole]); [b.quad((*c, 54.82), (*p, 54.82), (*p, zc(*p)), (*c, zc(*c)), LT, tint=90, lod=FAR) for p, c in zip(h, h[1:] + h[:1])]; [b.quad((*p, 54.8), (*q, 54.8), (*q, 55.35), (*p, 55.35), G, tint=90, lod=FAR) for p, q in zip(ring, ring[1:] + ring[:1])]
    # struts of dark bronze flat under the ceiling, from the wall outwards; tie rods
    def strut(x, y, rot, L=2.0, s0=.25):
        with b.at(x, y, 0, rot=rot) as p:                                  # x along the wall, y inwards
            c, s = np.cos(np.radians(rot)), np.sin(np.radians(rot)); at = lambda v: zc(x + s * v, y - c * v) - .03; V = np.array([[u, -v, at(v) - h] for v in (s0, s0 + L) for u, h in ((-.17, .20), (.17, .20), (.17, 0), (-.17, 0))])
            for g in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7)): p.quad(*V[list(g)], BRZ, lod=FINE)
            p.quad(*V[[0, 1, 5, 4]], BRZ, lod=(1,)); (p.quad(*V[[7, 6, 2, 3]], BRZ, lod=FINE) if y < 1 and HOLE[0] < x < HOLE[2] else None)      # seen from above through the opening
    for x in (14.2, 18.9, 23.6, 28.8, 35.35, 37.3, 46.7): strut(x, .25, 0)
    for x in (51.2, 54.6): strut(x, -3.0, 0, 1.6)
    for y in (3.4, 8.0, 12.6, 17.2, 21.3): strut(6.45, y, 270)
    for x in (10.5, 14.2, 18.9, 23.4, 28.2, 32.8, 37.4, 42.1, 46.6): strut(x, 22.5, 180, 1.1, .1)
    for a in ((6.45, .25, 315), (6.45, 22.5, 225)): strut(*a, 2.2, .3)
    rod = lambda p, q: b.pipe([p, q], .022, LT, n=(5, 0, 0), caps=False, lod=FINE)
    for x in (12.6, 27.9, 43.1, 51.5): y = -3.0 if x > 48.33 else .25; rod((x, y0 + .1, zb), (x, y, zb - .55))
    for x in (10.3, 18.9, 28.8, 38.7, 47.3): rod((x, y1 - .1, zb), (x, 22.5, 54.1))
    for y in (1.0, 5.6, 10.2): rod((57.0, y, 53.9), (57.75, y, 54.78))
    # white penthouse, a band of louvres on the plaza side, machines on its roof
    p = b.walls(rect(PENT), 61.45, 57.2, WHITE, name="penthouse", tint=WT, collide=False, shadow=False, lod=MID); p[0].put(Panel(33.6, 1.6, DK, depth=.22), 30.1 - PENT[0], 58.35)
    with p[0].on(30.1 - PENT[0]) as c:
        for i in range(9): z = 58.36 + .178 * i; c.quad((-16.8, .02, z), (16.8, .02, z), (16.8, .02, z + .085), (-16.8, .02, z + .085), LT, tint=110, lod=MID); c.quad((-16.8, .20, z + .15), (-16.8, .02, z), (16.8, .02, z), (16.8, .20, z + .15), LT, tint=40, lod=FINE)
        for x in np.linspace(-16.8, 16.8, 23): c.quad((x - .03, .0, 58.35), (x + .03, .0, 58.35), (x + .03, .0, 59.95), (x - .03, .0, 59.95), LT, tint=90, lod=FINE)
    joints(p[0], up=[(x, 57.8, 61.4) for x in np.arange(4.3, 43, 4.55)]); joints(p[1], up=[(x, 57.8, 61.4) for x in (4.6, 9.2, 13.8)]); joints(p[2], up=[(x, 57.8, 61.4) for x in np.arange(4.3, 43, 4.55)]); joints(p[3], up=[(x, 57.8, 61.4) for x in (4.6, 9.2, 13.8)])
    b.sweep(rect(PENT), Profile(-.35, -.4).to(-.35, .0).to(.06, .0).to(.06, -.09).to(0, -.09), WHITE, z=61.45, closed=True, tint=120, lod=MID); lid(b, rect(PENT, .2), 61.1, "roof_tpo", tint=TP, lod=MID)
    # on it: a small house for the machines of stair and lifts, and a yard open to the sky for the air handler (machine and small things: roofs/randall-rollins.json)
    x0, y0, x1, y1 = YARD; cap = Profile(-.25, .0).to(.03, .0).to(.03, .07).to(-.28, .07).to(-.28, .0); hut, yard = rect((x0, y0, XM, y1)), [(XM, y0), (x1, y0), (x1, y1), (XM, y1)]
    for r, cl, nm in ((hut, True, "house on the roof"), (yard, False, "yard on the roof")):
        w = b.walls(r, ZY, 61.0, WHITE, closed=cl, tint=WT, thick=.25, inner=WHITE, name=nm, collide=False, shadow=False, lod=MID); b.sweep(r, cap, LT, z=ZY, closed=cl, lod=MID, tint=130, tol=(0, .05, .1))
        for f in w: joints(f, up=[(u, 61.3, ZY) for u in np.arange(1.5, f.L - .5, 1.5)], level=[(62.35, 0, f.L)])
    lid(b, rect((x0, y0, XM, y1), .25), 63.12, "roof_tpo", tint=TP, lod=MID); b.shadow(*prism_mesh(rect(YARD), 61.1, ZY - .05))
    b.walls(rect(YARD), ZY, 61.0, WHITE, tint=WT, name="yard from afar", collide=False, shadow=False, lod=FAR); lid(b, rect(YARD), ZY - .04, "roof_tpo", tint=TP, lod=FAR)
    q = b.walls(rect(PENT), 61.45, 57.2, WHITE, name="penthouse from afar", tint=WT, collide=False, shadow=False, lod=FAR); lid(b, rect(PENT), 61.44, "roof_tpo", tint=TP, lod=FAR)
    with q[0].on() as c: c.quad((30.1 - 8.63 - 16.8, -.15, 58.35), (30.1 - 8.63 + 16.8, -.15, 58.35), (30.1 - 8.63 + 16.8, -.15, 59.95), (30.1 - 8.63 - 16.8, -.15, 59.95), "louver", lod=FAR)
    x0, y0, x1, y1 = EAVE; u0, v0, u1, v1 = HOLE
    for q in ((x0, y0, u0, y1), (u1, y0, x1, y1), (u0, y0, u1, v0), (u0, v1, u1, y1)): b.shadow(*prism_mesh(rect(q), 54.8, 55.4))          # the sun shines through the opening onto the wall
    b.shadow(*prism_mesh(rect(PENT), 55.4, 61.4))

# ---------------------------------------------------------------------------------------------------------------------- hall
LENSES = (17.81, 20.18, 20.82, 21.55)                                      # transoms of the hall; the third one is a deep ledge in front of the floor
FRIT = 158
EDGE = .10                                                                 # width of the metal lining round every half of a bay


def half(f, k, z0, lights, zs, side, door=False):
    """Half a bay: a box of champagne metal that stands proud of the stone, a stone panel over it, glass behind. side: -1 the pier is at its left end, 1 at its right end; at the other end a dark gap
    parts it from its neighbour. door: a single glass door beside a narrow light at the pier."""
    L, e, g = f.L, EDGE, .035; a, c = (0, L - g) if side < 0 else (g, L); u0, u1, dp = (e, L - e, .15); kw = dict(cap=(.05, .11), hcap=(.05, .10), mat=HF, mtint=HT, glass=HG, clear=CL, depth=dp, reveal=HF)
    if not door: f.put(Glazing(u1 - u0, ZH - z0, cuts(lights), bars(z0, ZH, *zs), thin={3: (.06, .26)} if len(zs) > 2 else {}, **kw), (u0 + u1) / 2, z0, use="atrium", room=60 + k)
    else:
        zd = LENSES[0]; W = u1 - u0; X = np.array([0, .44, 1.46, W]); X = X if side < 0 else (W - X)[::-1]; f.put(Glazing(W, ZH - zd, 2, bars(zd, ZH, *zs), thin={2: (.06, .26)}, bare=(0,), **kw), (u0 + u1) / 2, zd, use="atrium", room=60 + k)
        for i in range(3):
            w = X[i + 1] - X[i]; m = u0 + (X[i] + X[i + 1]) / 2
            if i != 1: f.put(Glazing(w, zd - z0, 1, 1, bare=(2, 1 if i == 0 else 3), **kw), m, z0, use="atrium", room=60 + k)
            else:
                with f.on() as p: xa, xb = u0 + X[1], u0 + X[2]; [p.quad(*(q if s else q[::-1]), HF, tint=HT, lod=FINE) for s in (0, 1) for q in ([(xa, .175, z0), (xa, .06, z0), (xa, .06, zd), (xa, .175, zd)], [(xb, .06, z0), (xb, .175, z0), (xb, .175, zd), (xb, .06, zd)])]
                f.put(Glazing(w, zd - F[0], 1, 1, bare=(2,), doors={0: Leaf("gg", (.42,), stile=.14, kick=.28, handle="long", hand="right" if side > 0 else "left")}, **{**kw, "mat": FR, "mtint": FT}), m, F[0], use="atrium", room=60 + k)
    with f.on() as p:
        if len(zs) > 2: p.quad((u0, .165, 20.21), (u1, .165, 20.21), (u1, .165, 21.52), (u0, .165, 21.52), HG, tint=FRIT, lod=MID)      # white print on the band of glass over the ledge
        for x0, x1 in ((a, u0), (u1, c)): p.box(x0, x1, -PR, 0, z0 - .01, ZH + .07, HF, skip="BTD", tint=HT, lod=FINE, bevel=0); p.quad((x0, -PR, z0), (x1, -PR, z0), (x1, -PR, ZH + .07), (x0, -PR, ZH + .07), HF, tint=HT, lod=(1,))
        p.box(u0, u1, -PR, 0, ZH, ZH + .07, HF, skip="BTLR", tint=HT, lod=FINE, bevel=0); p.box(a, c, -PR, 0, ZH + .07, 24.66, STONE, skip="BD", tint=ST, lod=FINE); p.quad((a, -PR, ZH), (c, -PR, ZH), (c, -PR, 24.66), (a, -PR, 24.66), STONE, tint=ST, lod=(1,))
        for x0, x1 in ((0, u0), (u1, L)): p.quad((x1, .152, z0), (x0, .152, z0), (x0, .152, ZH + .01), (x1, .152, ZH + .01), HF, tint=HT, lod=FINE)      # seen from inside
        x = (L, L - g) if side < 0 else (0, g); p.quad((min(x), -.03, z0), (max(x), -.03, z0), (max(x), -.03, 24.62), (min(x), -.03, 24.62), DK, lod=MID)


def hall(b):
    o = Outline(); o.add("ret", (20.3, -13.4), ZC - .1, GND).add("p", hp(A0), ZC - .1, GND)
    for i, c in enumerate(BAYS): ft = 21.2 if i == 0 else GND; o.add("a", hp(c - HALF), ZC - .1, ft).add("z", hp(c), ZC - .1, ft).add("p", hp(c + HALF), ZC - .1, GND)
    XS = 55.15; o.add("end", hp(A1), ZC - .1, GND).add("back", (56.25, -13.85), ZC - .1, GND).add("s0", (XS, -13.85), ZC - .1, GND).add("sa", (XS, -12.3), ZC - .1, GND).add("sz", (XS, -9.25), ZC - .1, GND).add("s1", (XS, -6.2), ZC - .1, GND); path = o.p + [(XS, -3.0)]
    w = b.walls(path, o.z, o.f, STONE, closed=False, name="hall", tint=ST, shadow=False, thrift="far", lod=MID); shade(b, simple(ccw([hp(a, R - .05) for a in np.linspace(A0, A1, 14)] + [(XS, -3.0), (20.3, 0), (20.3, -13.4)]), .02), GND, ZC - .1)
    for f in w: f.zone(0, 16.26, GRAN)                                        # shows in the middle stage, which leaves the plinth out
    for i, (c, a, z) in enumerate(zip(BAYS, o.all(w, "a"), o.all(w, "z"))):
        if i == 0: half(a, i, 21.6, (.66, .90, 1.44), (), -1); half(z, i, 21.6, (1.44, .90, .66), (), 1)
        else: half(a, i, ZS, (1, 1), LENSES, -1, door=i > 2); half(z, i, ZS, (1, 1), LENSES, 1, door=i > 2)
    half(o.of(w, "sa"), 5, ZS, (1, 1), LENSES, -1); half(o.of(w, "sz"), 5, ZS, (1, 1), LENSES, 1)
    # granite plinth with a light cap; it follows the bays and stops at the doors
    deg = lambda u: float(np.degrees(u / R)); line = [("pt", hp(A0))]; q = [(20.3, -13.4), hp(A0, R + .03), hp(BAYS[0] - HALF - .9, R + .03)]; runs = []
    def plinth(q, caps=True, lod=MID): b.sweep(q, Profile(0, GND).to(0, 16.26), GRAN, lod=lod, caps=caps, tol=(0, .02, .3)); b.sweep(q, Profile(0, 16.26).to(.09, 16.27).to(.09, 16.40).to(-.36, 16.43), STONE, lod=lod, tint=ST, caps=caps, tol=(0, .02, .3))
    plinth(q); q = [hp(BAYS[0] + HALF + .62, R + .03), hp(BAYS[1] - HALF, R + .03)]
    for i, c in enumerate(BAYS[1:], 1):
        q += [hp(c - HALF, R + PR + .03)]
        if i > 2: q += [hp(c - HALF + deg(EDGE + .44), R + PR + .03)]; runs.append(q); q = [hp(c - HALF + deg(EDGE + 1.46), R + PR + .03)]
        q += [hp(c, R + PR + .03)]
        if i > 2: q += [hp(c + HALF - deg(EDGE + 1.46), R + PR + .03)]; runs.append(q); q = [hp(c + HALF - deg(EDGE + .44), R + PR + .03)]
        q += [hp(c + HALF, R + PR + .03), hp(c + HALF, R + .03)]
        if i < 4: q += [hp(BAYS[i + 1] - HALF, R + .03)]
    runs.append(q + [hp(A1 + .03, R + .03), (56.28, -13.82), (XS + .03, -13.82), (XS + .03, -12.3), (XS + PR + .03, -12.3), (XS + PR + .03, -6.2), (XS + .03, -6.2), (XS + .03, -3.15)])
    for q in runs: plinth(q)
    for c in BAYS[3:]:
        for a, s in ((c - HALF + deg(EDGE + .44), 1), (c - HALF + deg(EDGE + 1.46), -1), (c + HALF - deg(EDGE + 1.46), 1), (c + HALF - deg(EDGE + .44), -1)):
            P, Q = (hp(a, R + PR + .03), hp(a, R + PR - .16))[::s]; b.quad((*P, 15.2), (*Q, 15.2), (*Q, 16.27), (*P, 16.27), GRAN, lod=MID); P, Q = (hp(a, R + PR + .12), hp(a, R + PR - .16))[::s]; b.quad((*P, 16.27), (*Q, 16.27), (*Q, 16.42), (*P, 16.42), STONE, tint=ST, lod=MID)
    # top: light cap, a dark joint, a band of grey metal panels; its broad top carries the trellis
    r = [(20.3, -13.4), *[hp(a) for a in np.linspace(A0, A1, 25)], (56.25, -13.85), (XS, -13.85), (XS, -3.1)]; b.sweep(r, Profile(-.02, 25.50).to(.02, 25.50).to(.02, 25.88).to(-.03, 25.88), "paint_grey", lod=FINE, tint=190, curve=30); b.sweep(r, Profile(-.03, 25.86).to(.10, 25.93).to(.10, 26.02).to(-1.0, ZC).to(-1.0, ZT), STONE, lod=MID, tint=ST, curve=30, tol=(0, .03, .3)); b.sweep(r, Profile(0, 25.36).to(.035, 25.37).to(.035, 25.42).to(0, 25.43), STONE, lod=FINE, tint=ST, curve=30)
    for c0, c1 in zip((A0, *[c + HALF for c in BAYS]), ([c - HALF for c in BAYS] + [A1])):                                                                       # small dark lamps on the piers
        if c0 == A0: continue
        a = (c0 + c1) / 2 if c1 != A1 else c0 + .6; x, y = hp(a)
        with b.at(x, y, 23.62, rot=a) as p: p.box(-.035, .035, -.16, 0, -.03, .03, "bronze_dark", skip="B", lod=FINE); p.pipe([(0, -.16, .04), (0, -.19, -.20)], .05, "bronze_dark", n=(8, 0, 0), lod=FINE)
    return w, o


def portal(b):
    """Way in from the plaza: a front of blue-grey granite before the first bay, inside it a frame of pink marble with the name of the house, glass far back."""
    A, B = np.array([20.07, -17.66]), np.array([26.07, -18.68]); t = unit(B - A); n = np.array([-t[1], t[0]]); T = lambda u, y: tuple(A + t * u + n * y); rot = float(np.degrees(np.arctan2(t[1], t[0])))
    path = [T(-.89, 1.0), T(-.89, .36), T(-.24, .36), T(-.24, 0), T(5.86, 0), T(5.86, .36), T(6.51, .36), T(6.51, 1.0)]; w = b.walls(path, 20.99, GND, GRAN, closed=False, name="portal", tint=70, shadow=False, lod=MID); f = w[3]; u = lambda x: x + .24
    i0, i1, zt, dp = .79, 4.81, 20.17, .80; hd = dict(handle="long", stile=.11, kick=.28); zs = bars(F[0], zt, 17.85, 18.45)
    f.put(Glazing(i1 - i0, zt - F[0], [(v - i0) / (i1 - i0) for v in (1.87, 2.88, 3.89)], zs, cap=(.07, .08), hcap=(.05, .06), mat=HF, mtint=HT, glass=HG, clear=CL, depth=dp, reveal=PINK, doors={1: Leaf("g", (), hand="right", **hd), 2: Leaf("g", (), hand="left", **hd)}, spandrel=(1,), spandrel_mat=HF, stint=HT, use="lobby"), u((i0 + i1) / 2), F[0], use="lobby", room=70)
    b.entrance = tuple(f.point(u(2.88), .6))
    with b.at(*A, 0, rot=rot) as p:
        for x0, x1, z0, z1 in ((.36, i0, GND + .6, 20.62), (i1, 5.27, GND + .6, 20.62), (i0, i1, zt, 20.62)): p.box(x0, x1, -.035, 0, z0, z1, PINK, tint=PT if z0 < 20 else PL, skip="BD" if z0 < 20 else "BLR", lod=MID)
        words(p, "R. RANDALL ROLLINS BUILDING", .15, "sign_dark", x=(i0 + i1) / 2, z=20.315, y=-.04, width=3.45)
        for x0, x1 in ((i0, i0 + .05), (i1 - .05, i1)): p.box(x0, x1, .34, dp, F[0], zt, HF, skip="BTD", tint=HT, lod=FINE)
        p.box(i0, i1, .34, dp, zt - .05, zt, HF, skip="BTLR", tint=HT, lod=FINE); p.box(i0 + .05, i1 - .05, dp - .34, dp, 17.87, 18.43, HF, skip="BLR", tint=HT, lod=FINE); p.quad((i0 + .05, dp - .30, 17.87), (i1 - .05, dp - .30, 17.87), (i1 - .05, dp - .30, 18.43), (i0 + .05, dp - .30, 18.43), HF, tint=HT, lod=(1,)); p.mark("light", 2.88, .35, 17.8, light="spot")
        # glazed sill that slopes up to the window over the cornice
        X = (.16, 1.12, 2.55, 3.07, 4.50, 5.46); [p.quad((a, .06, 21.27), (c, .06, 21.27), (c, .66, 21.55), (a, .66, 21.55), LT if i != 2 else FR, tint=90 if i != 2 else FT, lod=MID) for i, (a, c) in enumerate(zip(X, X[1:]))]
        for x in (.16, 1.12, 2.55, 3.07, 4.50, 5.46): p.poly([(x - .03, .05, 21.285), (x + .03, .05, 21.285), (x + .03, .67, 21.575), (x - .03, .67, 21.575)], FR, tint=FT, lod=FINE)
        p.box(-.10, .13, .06, .72, 21.2, 21.52, FR, skip="BD", tint=FT, lod=FINE); p.box(5.49, 5.72, .06, .72, 21.2, 21.52, FR, skip="BD", tint=FT, lod=FINE)
    b.sweep(path, Profile(0, 20.97).to(.05, 20.98).to(.05, 21.05).to(.12, 21.07).to(.12, 21.24).to(-.8, 21.26), "cast_stone_tan", tint=20, lod=MID); lid(b, [path[0], path[1], path[2], path[3], path[4], path[5], path[6], path[7]], 21.245, "cast_stone_tan", tint=20, lod=MID)
    for p0, p1 in ((T(-.92, .33), T(-.24, .33)), (T(-.27, -.03), T(.33, -.03)), (T(5.30, -.03), T(5.89, -.03)), (T(5.89, .33), T(6.54, .33))): b.sweep([p0, p1], Profile(0, GND).to(0, 15.92).to(-.03, 15.94), STONE, tint=ST, lod=FINE)
    return T, rot


# ---------------------------------------------------------------------------------------------------------------------- link to Grace Crum
LA, LB, LD = (-10.39, -9.74), (4.87, -12.08), (20.23, -13.74)              # its front line on the plaza side, a kink of 2.5 degrees in the middle


def link(b):
    """Two storeys of glass between the hall and Grace Crum: the lower one stands back behind a planted strip, the upper one in front of it carries the words ROLLINS PLAZA and a roof garden."""
    M = 1.5245; w1, w2 = [15.44 - .2555 - 9 * M] + [M] * 9 + [.2555], [1.27] + [M] * 9 + [15.45 - 1.27 - 9 * M]; up = [tuple(q) for q in shift([LA, LB, LD], -.45)]; up[-1] = (20.18, -14.2)
    w = b.walls(up, 26.0, 20.25, BRZ, closed=False, name="link, upper storey", tint=250, collide=False, shadow=False, thrift=True, lod=MID); z0, z1 = 20.95, 25.07
    for f, W in zip(w, (w1, w2)):
        k = f.L / sum(W); W = [v * k for v in W]; f.put(Glazing(f.L, z1 - z0, cuts(W), bars(z0, z1, 21.68, 24.27), cap=(.022, .008), hcap=(.05, .035), mat=DK, hmat=LT, mtint=120, glass=GB, spandrel=(2,), depth=.03, bare=(0, 1, 2, 3), use="lobby", **mint(z0, .52)), f.L / 2, z0, use="lobby", room=81)
        X = np.r_[0, np.cumsum(W)]
        with f.on() as p:
            strip(p, 0, f.L, z0 + .02, .055, .05, LT, 120)
            for x in X[1:-1]: [p.quad((x - .012, -.006, a), (x + .012, -.006, a), (x + .012, -.006, c), (x - .012, -.006, c), "paint_grey", tint=220, lod=FINE) for a, c in ((20.27, z0 - .05), (z1 + .01, 25.82))]
    f = w[1]
    with f.on(2.19, 24.47) as p:                                            # white letters on the mint glass
        x = -3.04
        for big, rest, wd in (("R", "OLLINS", 3.18), ("P", "LAZA", 2.52)): a = .50; words(p, big, .55, "paint_white", x=x, z=0, y=-.012, align="left", width=a, tint=255); words(p, rest, .39, "paint_white", x=x + a + .07, z=0, y=-.012, align="left", width=wd - a - .07, tint=255); x += wd + .38
    b.sweep(up, Profile(.0, 25.84).to(.04, 25.86).to(.04, 26.15).to(-.40, 26.15).to(-.40, 25.3), "concrete_smooth", tint=90, lod=MID, tol=(0, .02, .3)); lid(b, [*up, LD, LB, LA], 20.25, BRZ, down=True, lod=MID, tint=250)
    # lower storey, from the side wall of Grace Crum's podium; light sill
    s = np.array(LA) + (np.array(LB) - LA) * .245; lo = [tuple(s), LB, (20.30, -13.75)]; L1 = float(np.hypot(*(np.array(LB) - s))); w = b.walls(lo, 20.3, GND, "concrete_smooth", closed=False, name="link, lower storey", tint=170, shadow=False, thrift=True, lod=MID)
    for f, W in zip(w, ([L1 - .2555 - 7 * M] + [M] * 7 + [.2555], w2)): k = (f.L - .02) / sum(W); f.put(Glazing(f.L - .02, 20.24 - 16.42, cuts([v * k for v in W]), bars(16.42, 20.24, 16.62), cap=(.035, .03), hcap=(.03, .03), mat=DK, mtint=150, glass=GB, depth=.04, bare=(1, 3), use="lobby"), f.L / 2, 16.42, use="lobby", room=83)
    b.sweep(lo, Profile(0, 15.4).to(.10, 15.4).to(.10, 16.40).to(-.05, 16.43), "concrete_smooth", tint=170, lod=MID, tol=(0, .02, .3)); b.shadow(*prism_mesh([up[0], up[1], up[2], (20.3, 0), (6.4, 0), (-3.2, 8.4), (-7.96, -7.1)], 20.3, 26.0))


# ---------------------------------------------------------------------------------------------------------------------- street side
def street(b, w, o):
    """Towards Clifton Road: a base of limestone with blind bays behind steel frames, a recessed storey of glass above it, the low glass hall at the north corner."""
    pth = [(51.8, 24.4), (41.5, 24.4), (41.5, 25.5), (5.72, 25.5)]; s = b.walls(pth, 25.06, GND, STONE, closed=False, name="base on the street side", tint=ST, shadow=False, thrift=True, lod=MID); b.shadow(*prism_mesh([(-3.0, 8.4), (55, 8.4), (55, 15.5), (51.8, 15.5), (51.8, 24.4), (41.5, 24.4), (41.5, 25.45), (-1.7, 25.45)], GND, 25.2))
    b.sweep(pth, Profile(0, 25.02).to(.05, 25.03).to(.07, 25.08).to(.07, 25.21).to(-.35, 25.24), STONE, tint=ST, lod=MID, tol=(0, .02, .3)); b.sweep(pth, Profile(0, 24.20).to(.045, 24.21).to(.045, 24.27).to(0, 24.29), STONE, tint=ST, lod=FINE)
    def niche(f, u, W=3.0, louvre=False):
        z0, z1 = GND + .3, 22.95; dp = .48 if louvre else .22; f.put(Panel(W, z1 - z0, STONE, depth=dp), u, z0)
        with f.on(u) as p:
            p.box(-W / 2 - .02, W / 2 + .02, -PR, 0, z1 + .02, 23.45, STONE, skip="B", tint=ST, lod=FINE); p.quad((-W / 2, -PR, z1), (W / 2, -PR, z1), (W / 2, -PR, 23.45), (-W / 2, -PR, 23.45), STONE, tint=ST, lod=(1,))
            for x in (-W / 2 + .12, .12): p.box(x - .055, x + .055, -.62, -.50, 20.2, 22.98, BRL, tint=60, lod=MID); [p.box(x - .025, x + .025, -.50, dp, z, z + .05, BRL, skip="FB", tint=60, lod=FINE) for z in (20.45, 22.7)]
            for z in (21.80, 22.02): p.box(-W / 2 - .55, W / 2 - .30, -.68, -.62, z, z + .12, BRL, tint=110, lod=FINE)
            p.quad((-W / 2 - .55, -.66, 21.80), (W / 2 - .30, -.66, 21.80), (W / 2 - .30, -.66, 22.14), (-W / 2 - .55, -.66, 22.14), BRL, tint=110, lod=(1,))
            if louvre: [p.quad((x0, dp - .02, 17.6), (x1, dp - .02, 17.6), (x1, dp - .02, 20.2), (x0, dp - .02, 20.2), "louver", tint=70, lod=MID) for x0, x1 in ((-W / 2 + .03, -.04), (.04, W / 2 - .03))]; p.box(-.04, .04, dp - .08, dp, 17.6, 20.25, FR, skip="BT", lod=FINE)
            else: p.box(-W / 2, W / 2, dp - .08, dp, 20.2, 20.3, "concrete_smooth", skip="B", tint=150, lod=FINE); p.quad((-W / 2 + .04, dp - .012, 17.4), (W / 2 - .04, dp - .012, 17.4), (W / 2 - .04, dp - .012, 20.2), (-W / 2 + .04, dp - .012, 20.2), "louver", tint=235, lod=FINE)
    f = s[2]
    for x in (35.9, 31.08, 26.5, 21.85, 13.4, 8.8): niche(f, 41.5 - x, 3.04 if x in (31.08, 26.5) else 2.98, x in (31.08, 26.5))
    for x in (48.8, 44.3): niche(s[0], 51.8 - x)
    # recessed storey of glass; it steps forward over the hall at the north corner
    q = [(51.8, 24.2), (41.4, 24.2), (41.4, 25.35), (5.65, 25.35), (5.65, 25.8), (.62, 25.8), (.62, 8.75), (6.5, 8.75)]; g = b.walls(q, ZU + .45, ZT - .1, BRL, closed=False, name="third floor, street side", collide=False, shadow=False, thrift=True, lod=MID); lid(b, [(41.3, 24.0), (41.3, 26.3), (-.1, 26.3), (-.1, 16.9), (6.4, 16.9), (6.4, 24.0)], 28.87, FR, down=True, lod=MID, tint=60)
    for f, n in zip(g, (7, 1, 23, 0, 3, 11, 4)):
        if n: f.put(Glazing(f.L - .06, 28.40 - 25.28, n, bars(25.28, 28.4, 26.16), cap=(.05, .08), hcap=(.05, .06), mat=FR, mtint=FT, glass=GS, depth=.06, bare=(0, 2), use="classroom"), f.L / 2, 25.28, use="classroom", room=90 + n)
    # hall at the north corner: glass over a stone foot, two fascias, a pair of doors on the terrace towards Grace Crum
    N = [(5.72, 25.4), (5.72, 25.95), (-1.70, 25.95), (-3.03, 8.43), (-9.2, 5.35)]; h = b.walls(N, 25.15, GND, STONE, closed=False, name="north hall", tint=ST, shadow=False, thrift=True, lod=MID); kw = dict(cap=(.045, .05), hcap=(.05, .06), mat=BRL, mtint=100, glass=GS, depth=.10, reveal=FR)
    for f in h: f.zone(24.4, 40, FR, tint=FT)
    f = h[1]; f.put(Glazing(f.L - .40, 24.50 - 20.95, cuts((1.45, 1.47, 1.49, 1.48, 1.1)), bars(20.95, 24.5, 21.60), use="lobby", **kw), f.L / 2 + .12, 20.95, use="lobby", room=95)
    f = h[2]; L = f.L; zd = 23.05; X = [.08, 1.48, 3.55]; f.put(Glazing(L - .10, 24.50 - zd, [(v - .05) / (L - .1) for v in (1.48, 2.52, 3.55, *np.linspace(3.55, L - .05, 10)[1:-1])], 1, bare=(0,), use="lobby", **kw), L / 2, zd, use="lobby", room=96)
    f.put(Glazing(1.43, zd - 20.76, 1, 1, bare=(1, 2), use="lobby", **kw), .765, 20.76, use="lobby", room=96); f.put(Glazing(2.07, zd - 20.72, 2, 1, bare=(1, 2, 3), doors={i: Leaf("g", (), stile=.10, kick=.25, handle="bar", hand=("right", "left")[i]) for i in (0, 1)}, use="lobby", **kw), 2.515, 20.72, use="lobby", room=96); f.put(Glazing(L - .05 - 3.55, zd - 20.76, 9, 1, bare=(2, 3), use="lobby", **kw), (3.55 + L - .05) / 2, 20.76, use="lobby", room=96)
    f = h[3]; f.put(Glazing(f.L - .2, 24.5 - 20.9, 4, bars(20.9, 24.5, zd), use="lobby", **kw), f.L / 2, 20.9, use="lobby", room=97)
    top = N[:4]; b.sweep(top, Profile(0, 24.50).to(.06, 24.50).to(.06, 25.06).to(-.02, 25.10), FR, tint=FT, lod=MID); b.sweep(top, Profile(0, 25.09).to(.20, 25.09).to(.20, 25.16).to(.17, 25.18).to(.17, 26.14).to(.20, 26.16).to(.20, 26.22).to(-.25, 26.22).to(-.25, ZT), FR, tint=FT, lod=MID); b.sweep(N[3:], Profile(0, 24.50).to(.10, 24.50).to(.10, 25.10).to(-.3, 25.12), FR, tint=FT, lod=MID)
    for f, X in ((h[1], np.arange(1.45, 7, 1.48)), (h[2], np.arange(1.5, 17, 1.72))):
        with f.on() as p: [p.quad((x - .008, -y0, a), (x + .008, -y0, a), (x + .008, -y0, c), (x - .008, -y0, c), "paint_grey", lod=FINE) for x in X for a, c, y0 in ((24.52, 25.05, .065), (25.2, 26.12, .175))]
    with h[2].on(2.515) as p: p.mark("light", 0, -.5, 23.3, light="spot")
    # hidden wall of the upper floor towards the tower of Grace Crum, roof of the passage between the two houses
    bk = b.walls([(-9.8, 2.2), (-5.35, 2.0), (-7.96, -7.10), (-9.46, -6.90), LA, tuple(shift([LA, LB], -.45)[0])], [25.15, 25.95, 25.95, 25.95, 25.84], 20.3, WHITE, closed=False, name="back of the link", tint=WT, shadow=False, collide=False, lod=MID); b.sweep([(-5.35, 2.0), (-7.96, -7.10), (-9.46, -6.90), LA], Profile(.0, 25.9).to(.04, 25.9).to(.04, 26.15).to(-.40, 26.15).to(-.40, 25.3), "concrete_smooth", tint=90, lod=MID, tol=(0, .03, .3)); [bk[1].put(Glazing(2.6, 2.4, 2, 1, mat=DK, glass=GS, depth=.1, use="office"), u, 21.6) for u in (2.4, 6.6)]
    b.note("The storey between the link and the tower of Grace Crum (its wall over the podium, the passage at its north end) is known from the outline of the university, the aerial and two photographs from Clifton Road; its windows towards the narrow court are guessed.")


def corner(b, w, o):
    """Limestone below the string course: tall glass at the south corner, the entrance on the south-east side with its granite frame, the panel with the name of the school."""
    k = lambda n: o.of(w, n)
    for n in ("se", "SE", "eN", "eE"): k(n).zone(0, ZL, STONE, tint=ST).zone(0, 16.24, GRAN)
    b.quad((51.8, 24.2, GND), (51.8, 24.41, GND), (51.8, 24.41, 25.2), (51.8, 24.2, 25.2), STONE, tint=ST, lod=MID)
    q = [(47.95, -3.09), (57.0, -3.09), (57.0, 9.57), (56.72, 9.57), (56.72, 14.14), (57.0, 14.14), (57.0, 15.5), (51.8, 15.5), (51.8, 24.4)]; [b.collide_quad((*u, GND), (*v, GND), (*v, ZU), (*u, ZU)) for u, v in zip(q, q[1:])]
    ix = [k(n).i for n in ("se", "SE", "eN", "eE")]; w.band(ZL - .02, Profile(0, 0).to(.10, .02).to(.12, .05).to(.12, .17).to(0, .19), STONE, sides=ix, tint=ST, lod=MID, tol=(0, .02, .3)); w.band(28.55, Profile(0, 0).to(.05, 0).to(.05, .94).to(0, .94), STONE, sides=ix, tint=ST, lod=MID, across=True, tol=(0, .02, .3))
    kw = dict(cap=(.06, .09), hcap=(.05, .08), mat=FR, mtint=FT, glass=GL, depth=D, reveal=FR); zs = (17.81, 20.18, 20.82, 21.55, 24.10, 25.02, 26.06); f = k("se"); f.put(Glazing(8.67 - 6.91, 28.5 - ZS, 1, bars(ZS, 28.5, *zs), mitre=(False, True), **kw), (8.67 + 6.91) / 2, ZS, use="stair")
    f = k("SE"); f.put(Glazing(3.69, 28.5 - ZS, cuts((.71, 1.52, 1.5)), bars(ZS, 28.5, *zs), mitre=(True, False), **kw), 3.69 / 2, ZS, use="stair"); y = lambda v: v + 3.09; L = f.L
    # window over the entrance
    m = y((9.58 + 14.2) / 2); W = 4.62
    f.put(Glazing(W, 28.5 - 25.14, cuts((1.45, 1.62, 1.55)), bars(25.14, 28.5, 26.12), **kw), m, 25.14, use="office")
    with f.on(m) as p: strip(p, -W / 2 - .06, W / 2 + .06, 25.14, .16, .12, STONE, ST); p.box(-W / 2, W / 2, -.10, 0, 24.34, 24.96, STONE, skip="B", tint=ST, lod=MID)
    # entrance: grey granite frame a little behind the wall, a thin frame of pink marble, two fields of glass with the name between them, sliding doors far back
    g0, g1, ET = 9.57, 14.14, 200; bk = f.recess(Void(g1 - g0, 24.32 - F[0], passage=True, depth=.25), y((g0 + g1) / 2), F[0], mat=GRAN, name="granite frame"); f.ops[-1]["blind"] = False; m = bk.L / 2 + ((10.03 + 13.69) - (g0 + g1)) / 2; a, c = -1.72, 1.72; up4 = cuts((.64, 1.08, 1.08, .64)); e = dict(cap=(.07, .07), hcap=(.05, .07), mat=BRL, mtint=ET, glass=GL, reveal=PINK)
    bk.put(Glazing(c - a, 23.2 - 20.85, up4, bars(20.85, 23.2, 21.5), depth=.12, bare=(0,), use="lobby", **e), m, 20.85); bk.put(Glazing(c - a, 20.15 - 18.25, up4, bars(18.25, 20.15, 19.4), depth=.12, bare=(0, 2), use="lobby", **e), m, 18.25); bk.put(Glazing(c - a, 18.07 - F[0], cuts((.86, .82, .81, .86)), bars(F[0], 18.07, 17.78), panels={(i, 1): BRL for i in range(4)}, stint=ET, depth=.32, bare=(2,), doors={i: Leaf("g", (), stile=.07, kick=.14, handle=None, hardware=False) for i in range(4)}, use="lobby", **e), m, F[0])
    with bk.on(m) as p:
        for x0, x1, z0, z1 in ((-1.86, a, F[0], 23.5), (c, 1.80, F[0], 23.5), (a, c, 23.2, 23.5)): p.box(x0, x1, -.03, 0, z0, z1, PINK, tint=PT, skip="BD", lod=MID)
        p.box(a, c, -.03, .10, 20.17, 20.83, PINK, tint=PL, skip="BLR", lod=MID); words(p, "R. RANDALL ROLLINS BUILDING", .20, "sign_dark", z=20.38, y=-.035, width=2.95); p.quad((a, .02, 18.09), (c, .02, 18.09), (c, .12, 18.25), (a, .12, 18.25), BRL, tint=ET, lod=MID); p.box(a, c, .02, .32, 18.03, 18.09, BRL, skip="BLR", tint=ET, lod=FINE); p.box(-.13, .13, .27, .32, 17.86, 17.95, DK, skip="B", lod=FINE); p.mark("light", 0, .1, 18.0, light="spot")
    # panel with the name of the school (plain letters)
    s0, s1 = 3.31, 6.97; W = s1 - s0; f.put(Panel(W, 23.4 - 19.2, STONE, depth=.05), y((s0 + s1) / 2), 19.2)
    with f.on(y((s0 + s1) / 2)) as p:
        p.box(-W / 2 - .03, W / 2 + .03, -.14, 0, 23.42, 24.06, STONE, skip="B", tint=ST, lod=MID); strip(p, -W / 2 - .04, W / 2 + .04, 19.2, .12, .07, STONE, ST)
        for t, h, z, wd in (("EMORY", .56, 21.55, 2.10), ("ROLLINS", .33, 20.86, 2.06), ("SCHOOL OF", .22, 20.47, 2.06), ("PUBLIC", .33, 19.99, 2.06), ("HEALTH", .33, 19.52, 2.06)): words(p, t, h, "sign_dark", z=z, y=.042, width=wd)
        p.quad((-1.02, .042, 21.33), (1.02, .042, 21.33), (1.02, .042, 21.355), (-1.02, .042, 21.355), "sign_dark", lod=FINE)
    # granite plinth with its cap; it stops at the entrance
    for q in ([(56.95, -3.12), (57.03, -3.12), (57.03, g0 - .02)], [(57.03, g1 + .02), (57.03, 15.53), (51.83, 15.53), (51.83, 24.4)]): b.sweep(q, Profile(0, GND).to(0, 16.24), GRAN, lod=MID, tol=(0, .02, .3)); b.sweep(q, Profile(0, 16.24).to(.10, 16.25).to(.10, 16.38).to(-.05, 16.41), STONE, tint=ST, lod=MID, tol=(0, .02, .3))
    b.sweep([(55.22, -3.12), (57.03, -3.12)], Profile(0, GND).to(0, 16.24).to(.10, 16.25).to(.10, 16.38).to(-.05, 16.41), STONE, tint=ST, lod=MID)


# ---------------------------------------------------------------------------------------------------------------------- roof terrace
RB, SW = 61.25, 54.4                                                       # posts of the trellis: radius on the plaza side, x of the short south-east side
POSTS = [hp(c + s, RB) for c in (-8.76, -1.91, 4.92, 11.73) for s in (-.19, .19)] + [hp(c + s, RB) for c in BAYS for s in (-.73, .73)] + [(19.72, -16.17), (20.33, -16.2), (55.5, -14.95), (54.46, -14.45), (SW, -13.15), (SW, -10.4), (SW, -8.95), (SW, -6.25), (SW, -5.8)]


def trellis(b):
    """White steel on the parapet of the hall: round posts, a box beam, thin tapered arms that carry a flat plate over the edge. The plate runs on past the two short sides and is cut off square there."""
    Z0, Z1, W, T = 27.32, 27.70, "paint_white", 70
    for q in ([hp(a, RB) for a in np.linspace(-14.9, 18.6, 21)], [(SW, -15.3), (SW, -4.5)], [(20.45, -16.2), (21.0, -13.15)]): b.sweep(q, Profile(-.11, Z0).to(.11, Z0).to(.11, Z1).to(-.11, Z1).to(-.11, Z0), W, lod=MID, tint=T, curve=20, tol=(0, .03, .3))
    flare = lambda a: float(np.interp(a, (-16.8, -15, -13.3, -11, 18, 19.6), (63.1, 62.8, 62.58, 62.47, 62.53, 62.6))); inner = lambda a: float(np.interp(a, (-15.2, -13.4, -11), (61.95, 61.75, 61.68)))
    def plate(n, lod, t=.035):
        r = [hp(a, flare(a)) for a in np.linspace(-16.8, 19.6, n)] + [(57.1, -13.05), (55.95, -13.05), (55.95, -4.2), (54.95, -4.2), (54.95, -12.1), (54.52, -12.1), (54.52, -15.12), (56.0, -14.95)] + [hp(a, inner(a)) for a in np.linspace(18.85, -15.2, n)] + [(20.02, -16.05), (20.25, -14.3), (20.35, -13.15), (19.36, -13.05), (19.11, -14.4), (18.57, -14.4)]
        lid(b, r, Z1 + t, W, lod=lod, tint=T); lid(b, r, Z1, W, lod=lod, tint=T, down=True); [b.quad((*p, Z1), (*q, Z1), (*q, Z1 + t), (*p, Z1 + t), W, tint=T + 40, lod=lod) for p, q in zip(r, r[1:] + r[:1])]
    plate(23, FINE); plate(11, (1,))
    def arm(p, q):
        p, q = np.array(p), np.array(q); d = unit(q - p); n = np.array([d[1], -d[0]]) * .045; a, c, e, f, lo, z = p + n, q + n, q - n, p - n, Z0 + .04, Z1 - .05
        b.quad((*a, lo), (*c, z), (*c, Z1), (*a, Z1), W, tint=T, lod=MID); b.quad((*e, z), (*f, lo), (*f, Z1), (*e, Z1), W, tint=T, lod=MID); b.quad((*f, lo), (*e, z), (*c, z), (*a, lo), W, tint=T, lod=FINE); b.quad((*c, z), (*e, z), (*e, Z1), (*c, Z1), W, tint=T, lod=FINE)
    for i, (x, y) in enumerate(POSTS):
        round_post(b, x, y, ZC - .03, Z0, .105, W, n=(12, 6, 0), collide=False, tint=T); a = float(np.degrees(np.arctan2(x - C[0], C[1] - y)))
        if i < 18: arm(hp(a, RB + .1), hp(a, flare(a) - .06)); lamp = hp(a, RB + .05)
        elif y > -14.6: arm((x + .1, y), (55.88, y)); lamp = (x + .05, y)
        else: arm(*(((55.6, -15.1), (57.0, -15.3)) if x > 40 else ((x, y - .1), hp(a - 1.2, flare(a - 1.2) - .06)))); lamp = (x, y)
        with b.at(*lamp, Z1 + .03, rot=a) as p: p.box(-.05, .05, -.13, .10, .0, .13, "bronze_dark", skip="D", lod=FINE, bevel=0)      # small dark lamp on the beam
    for q in ([hp(a, 61.0) for a in np.linspace(-14.6, 18.2, 17)], [(54.2, -14.3), (54.2, -3.4)]):                                      # low rail behind the parapet
        b.sweep(q, Profile(-.02, 26.38).to(.02, 26.38).to(.02, 26.42).to(-.02, 26.42).to(-.02, 26.38), LT, lod=FINE, tint=90, curve=20)
        for x, y in resample(q, max(2, round(length(q) / 1.45))): b.box(x - .02, x + .02, y - .02, y + .02, ZC - .02, 26.5, LT, skip="D", tint=70, lod=FINE, bevel=0)


GROUNDS = (("mulch_pine", 105, None), ("leaf_green", 0, int(TONES[52])), ("leaf_green", 40, int(TONES[84])), ("concrete_mossy", 0, None), ("aggregate_tan", 0, None))   # bark, evergreen cover, taller grass, thyme, dry grass
# Planting as the aerial of October 2025 shows it, three years after the photographs with bare bark: places and widths from the aerial, heights from the shadows, kinds not copied.
HEADS = ((43.8, -14.1, 1.8, 1.2, 4.8, 116), (46.0, -11.1, 1.55, 1.1, 4.4, 108), (45.9, -7.2, 1.45, 1.1, 4.3, 104), (2.5, -6.4, 1.9, 1.1, 4.5, 104), (6.9, -6.1, 2.15, 1.2, 4.9, 108), (5.3, -8.6, 1.05, .8, 3.1, 116))      # round-headed small trees: x, y, radius, foot and top of the crown over the soil, tone
SPIRES = ((33.1, -13.4, 6.9, .72), (35.6, -14.2, 6.6, .74), (37.2, -12.9, 5.8, .70), (38.4, -9.6, 5.6, .72))            # slender trees: x, y, height, radius
CLIPPED = ((14.1, -9.9), (16.45, -9.7), (18.75, -9.8))                       # clipped heads on short stems, nearly touching by now
DOMES = ((51.8, -5.8, .85, 1.0, 118), (52.2, -8.5, .85, 1.0, 118), (52.0, -11.1, 1.0, 1.1, 114), (52.5, -13.5, .8, .9, 84), (49.4, -8.7, 1.05, 1.1, 60), (49.9, -11.2, 1.1, 1.2, 62), (48.4, -13.0, .95, 1.0, 68), (50.4, -6.9, .7, .8, 76), (47.2, -15.2, .75, .7, 74), (48.0, -5.6, .75, .7, 104),
         (37.8, -6.5, .95, .9, 60), (36.6, -9.2, 1.05, .9, 56), (34.9, -11.3, .95, .9, 66), (32.4, -14.2, 1.1, .9, 56), (30.4, -14.0, .9, .8, 62), (28.6, -14.7, .8, .7, 70), (39.4, -4.2, 1.2, 1.2, 86), (42.0, -3.9, 1.05, 1.2, 112), (40.5, -6.9, 1.1, 1.0, 80), (42.4, -8.8, .95, .9, 94), (40.4, -11.4, 1.15, 1.1, 108), (39.6, -14.3, 1.1, 1.0, 62), (43.0, -11.3, .8, .8, 66), (42.9, -6.3, .8, .8, 64),
         (-2.8, -6.0, 1.15, 1.2, 84), (-.2, -7.5, .95, .9, 72), (-4.7, -5.8, .6, .7, 100), (7.6, -9.6, 1.0, .7, 58), (9.2, -9.2, .75, .7, 66), (-.2, -4.2, 1.0, 1.0, 70), (8.4, -2.4, .9, .9, 70), (4.4, -3.4, .8, .8, 66), (9.7, -5.9, .6, .8, 62), (-5.2, -3.2, 1.0, .9, 64), (-2.4, -2.4, 1.05, 1.0, 58), (1.3, -1.9, 1.0, .9, 62), (6.1, -1.5, .9, .9, 60))      # broad bushes: x, y, radius, height, tone
VENT = (49.8, -14.1)                                                         # a white box in the slope like those over the link


def mesa(b, ring, zf, mat, *, lod=MID, tint=None, seed=None, step=0.0):
    """Planted ground: a plan polygon whose height follows zf(x, y); with step its rim is parted into pieces of that length and points inside follow the relief.
    mat: a material, or a function that tells for the middles of the triangles which of the kinds (material, tint, seed) of GROUNDS grows there."""
    P = Polygon(ring).buffer(0); rs = []
    for k in range(4 if step else 1):
        q = P.buffer(-k * step)
        if q.is_empty or q.geom_type != "Polygon": break
        c = np.array(q.exterior.coords)[:-1]; rs.append(np.array(resample(np.r_[c, c[:1]], max(6, int(q.exterior.length / step))))[:-1] if step else c)
    for i, r in enumerate(rs):
        hole = rs[i + 1] if i + 1 < len(rs) else None; R2 = [np.array(ccw(r))] + ([np.array(ccw(hole))[::-1]] if hole is not None else []); V = np.vstack(R2); I = np.asarray(earcut2(R2)).reshape(-1, 3); kinds = mat(V[I].mean(1)) if callable(mat) else None; Q = np.c_[V, [zf(*v) for v in V]]
        for k in [None] if kinds is None else np.unique(kinds): m, t, s = (mat, tint, seed) if k is None else GROUNDS[k]; b.emit(Q, I if k is None else I[kinds == k], np.broadcast_to([0, 0, 1.0], (len(V), 3)), V, m, tint=t, seed=s, lod=lod)


def scatter(ring, n, seed):
    """n points strewn over a plan polygon."""
    P = Polygon(ring).buffer(0); g = np.random.default_rng(seed); x0, y0, x1, y1 = P.bounds; Q = []
    while len(Q) < n:
        q = (g.uniform(x0, x1), g.uniform(y0, y1))
        if P.contains(Point(q)): Q.append(q)
    return np.array(Q)


def slim(p, x, y, z, h, r, seed, *, n=150, tone=(95, 38), size=(.15, .28), foot=.08):
    """Slender young tree: a thin stem and single leaves in a spindle round it; from the middle stage on a closed spindle."""
    g = np.random.default_rng(seed); w = lambda t: np.sin(np.pi * np.clip(t, 0, 1) ** .72) ** .8 * (1.05 - .4 * t); p.pipe([(x, y, z - .1), (x + g.uniform(-.06, .06), y + g.uniform(-.06, .06), z + h * .5), (x, y, z + h * .96)], .028, "wood_silver", n=(4, 0, 0), caps=False, lod=FINE)
    t = g.beta(1.35, 1.5, n); a = g.uniform(0, 2 * np.pi, n); q = r * w(t) * np.sqrt(g.uniform(.12, 1, n)); D = np.c_[np.cos(a), np.sin(a), np.full(n, .3)]; D /= np.linalg.norm(D, axis=1)[:, None]; leafage(p, np.c_[x + q * np.cos(a), y + q * np.sin(a), z + h * (foot + (1 - foot) * t)], D, size, seed + 1, tone, hang=.1)
    Z = lambda t: z + h * (foot + (1 - foot) * t); lump(p, x, y, [(0, Z(.0), -1), (.62 * r * w(.3), Z(.3), 0), (.56 * r * w(.68), Z(.68), .3), (0, Z(1), 1)], 5, (1,), tone[0] * 1.25, seed); lump(p, x, y, [(0, Z(.0), -1), (.66 * r, Z(.4), .1), (0, Z(1), 1)], 4, FAR, tone[0] * 1.25, seed)


def lump(p, x, y, rings, n, lod, tone, seed, tint=60):
    """Smooth closed body of a plant for the middle and the far stage: rings (radius, height, how far the surface looks up there) from the foot to the top; a ring without width is one point."""
    g = np.random.default_rng(seed); a = 2 * np.pi * (np.arange(n) + g.uniform()) / n; h = rings[-1][1] - rings[0][1]; V, N, I, at = [], [], [], []
    for j, (r, z, up) in enumerate(rings): at.append((len(V), r > 0)); V += [(x + r * q * np.cos(t), y + r * q * np.sin(t), z + d * h * (j > 0)) for t, q, d in zip(a, g.uniform(.84, 1.13, n), g.uniform(-.06, .06, n))] if r > 0 else [(x, y, z)]; N += [(np.cos(t), np.sin(t), up) for t in a] if r > 0 else [(0, 0, up)]
    for (i, u), (j, w) in zip(at, at[1:]): I += [(i + m, i + (m + 1) % n, j + ((m + 1) % n if w else 0)) for m in range(n) if u] + [(i + (m if u else 0), j + (m + 1) % n, j + m) for m in range(n) if w]
    I = np.array(I).ravel(); V, N = np.array(V, float)[I], np.array(N, float)[I] + g.normal(size=(len(I), 3)) * .16; C = TONES[np.clip(tone + g.normal(size=len(I) // 3) * 26, 4, 250).astype(int)]      # every triangle has its own brightness: clumps of leaves, no ball
    p.emit(V, np.arange(len(V)).reshape(-1, 3), N, V @ np.array([[1, 0], [1, 0], [0, 1.0]]), "leaf_green", tint=tint, seed=np.repeat(C, 3), lod=lod)


def crown(p, x, y, z, r, z0, z1, seed, *, tone=108, n=700, size=(.17, .30), sides=8, stems=3, spread=.4):
    """Round-headed small tree: thin stems, an uneven inside, leaves round it; from the middle stage on a closed body."""
    g = np.random.default_rng(seed); h = z1 - z0; ph = g.uniform(0, 6.28, 2); lobe = lambda a: 1 + .09 * np.cos(3 * a + ph[0]) + .06 * np.cos(5 * a + ph[1]); w = lambda t: np.sqrt(np.clip(1 - (2 * t - 1) ** 2, 0, 1)) * (1.05 - .1 * t); Z = lambda t: z + z0 + h * t
    for k in range(stems): t = 2.1 * k + g.uniform(0, 1.2); p.pipe([(x + .10 * np.cos(t), y + .10 * np.sin(t), z - .1), (x + spread * r * np.cos(t), y + spread * r * np.sin(t), Z(.35))], .035, "wood_silver", n=(4, 0, 0), caps=False, lod=FINE)
    p.pipe([(x, y, z - .1), (x, y, Z(.2))], .05, "wood_silver", n=(0, 3, 0), caps=False, lod=(1,))
    a = np.linspace(0, 2 * np.pi, sides + 1); q = .82 * r * lobe(a) * np.r_[1, g.uniform(.92, 1.08, sides - 1), 1]; facets(p, np.array([[(x + c * w(t) * np.cos(v), y + c * w(t) * np.sin(v), Z(t)) for t in (.06, .30, .62, .88, .985)] for v, c in zip(a, q)]), seed + 1, tone=(tone * .55, 30), tint=40)
    t = g.uniform(.05, 1, n) ** .8; v = g.uniform(0, 2 * np.pi, n); q = r * lobe(v) * w(t) * np.sqrt(g.uniform(.62, 1.10, n)); D = np.c_[np.cos(v) * w(t), np.sin(v) * w(t), 2 * t - 1 + .15]; D /= np.linalg.norm(D, axis=1)[:, None]; leafage(p, np.c_[x + q * np.cos(v), y + q * np.sin(v), Z(t)], D, size, seed + 2, (np.clip(tone + 34 * (t - .5), 4, 240), 38), w=.42, hang=.1)
    lump(p, x, y, [(0, Z(.03), -1), (r * w(.32), Z(.32), -.2), (.96 * r * w(.72), Z(.72), .7), (0, Z(1), 1)], 7, (1,), tone * .82, seed); lump(p, x, y, [(0, Z(.04), -1), (r * w(.32), Z(.32), -.1), (.96 * r * w(.72), Z(.72), .7), (0, Z(1), 1)], 6, FAR, tone * .82, seed)


def dome(p, x, y, z, r, h, seed, *, tone=80, dens=12, size=(.14, .25), n=8):
    """Broad evergreen bush as one sees it from above: a shell whose facets differ in brightness and leaves that stand out of it; from the middle stage on a smooth low body."""
    g = np.random.default_rng(seed); a = np.linspace(0, 2 * np.pi, n + 1); R = g.uniform(.84, 1.14, n); R = np.r_[R, R[0]]; T = np.array([(.80, -.06), (1.0, .34), (.72, .82), (.04, 1.0)]); G = np.zeros((n + 1, 4, 3))
    for j, (t, u) in enumerate(T): G[:, j] = np.c_[x + r * R * t * np.cos(a), y + r * R * t * np.sin(a), np.full(n + 1, z + h * u) + (np.r_[g.normal(size=n), 0] * .07 * h if 0 < j < 3 else 0)]
    G[-1] = G[0]; facets(p, G, seed + 1, tone=(tone * .55, 28), tint=40)
    m = int(dens * (4.7 * r * h + 1.9 * r * r)); u = g.uniform(.03, 1, m) ** .7; v = g.uniform(0, 2 * np.pi, m); q = r * np.interp(v, a, R) * np.interp(u, T[:, 1], T[:, 0]) * np.sqrt(g.uniform(.55, 1.1, m)); D = np.c_[np.cos(v), np.sin(v), .25 + 1.6 * u * u]; D /= np.linalg.norm(D, axis=1)[:, None]; leafage(p, np.c_[x + q * np.cos(v), y + q * np.sin(v), z + h * u], D, size, seed + 2, (tone, 32), w=.42, hang=.15)
    lump(p, x, y, [(.92 * r, z, .3), (.84 * r, z + .58 * h, .8), (0, z + h, 1)], 6, (1,), tone * .82, seed); lump(p, x, y, [(.95 * r, z, .4), (.82 * r, z + .58 * h, .9), (0, z + h, 1)] if r >= 1 else [(r, z, .6), (0, z + h * 1.02, 1)], 5, FAR, tone * .82, seed)


def terrace(b):
    """Roof of the hall and of the link: paving, a curved seat wall before a planted slope, a white pavilion with a metal roof, a canopy of glass on pairs of columns, and the recessed storey behind it all."""
    G = WHITE
    # ---------------------------------------------------------------- recessed storey: wall of glass, a white end with a dark door, ceiling of the overhang with square lamps
    kw = dict(closed=False, tint=WT, collide=False, shadow=False, thrift=True, lod=MID); w = [*b.walls([(6.4, 8.8), (6.4, .11)], ZU + .1, ZT - .15, WHITE, name="third floor, west side", **kw), *b.walls([(10.72, .11), (10.72, 0), (44.6, 0), (48.35, 0)], ZU + .1, ZT - .15, WHITE, name="third floor, terrace side", **kw)[1:]]; f = w[1]; f.zone(0, 60, FR, tint=FT); u = lambda x: x - 10.72
    f.put(Glazing(u(44.5) - u(10.9), 28.42 - 25.2, 23, bars(25.2, 28.42, 26.2), cap=(.05, .07), hcap=(.05, .06), mat=FR, mtint=FT, glass=GB, depth=.08, bare=(0, 2), doors={8: Leaf("gg", (.6,), stile=.10, kick=.2, handle="long", hand="left")}, use="lobby"), u(27.7), 25.2, use="lobby", room=120)
    w[0].put(Glazing(4.4, 2.3, 3, bars(0, 2.3, .9), cap=(.05, .07), mat=FR, mtint=FT, glass=GB, depth=.1, use="office"), 5.9, 25.95); w[2].put(Door(1.0, 2.3, leaves=1, leaf=Leaf("g", (), stile=.12, handle="lever"), mat=DK, mark=False, reader=False, depth=.12), 2.4, ZT)
    b.walls([(48.33, .05), (48.33, -3.09)], ZU + .1, ZT - .2, STONE, closed=False, name="third floor, end of the terrace", tint=ST, collide=False, shadow=False)          # side of the south-east block, limestone like its foot (photograph 076)
    lid(b, [(6.5, -.05), (10.72, -.05), (10.72, -1.8), (47.58, -1.8), (47.58, -.95), (48.33, -.95), (48.33, .05), (6.5, .05)], ZU + .01, G, down=True, lod=MID, tint=120)
    for i, x in enumerate(np.arange(13.4, 46.5, 2.9)): V = [(x - .14, -.74), (x + .14, -.74), (x + .14, -1.02), (x - .14, -1.02)]; b.quad(*[(*v, ZU - .002) for v in V], "lamp_glow", lod=FINE); (b.mark("light", x, -.9, ZU - .1, d=(0, 0, -1), light="spot") if i in (2, 5, 8) else None)
    # ---------------------------------------------------------------- floors
    rim = LineString([(20.3, -13.4), *[hp(a) for a in np.linspace(A0, A1, 25)], (56.25, -13.85), (55.15, -13.85), (55.15, -3.0)]); top = Polygon([(20.3, -13.4), *[hp(a) for a in np.linspace(A0, A1, 25)], (55.15, -13.85), (55.15, -3.05), (48.33, -3.05), (48.33, .05), (6.4, .05), (6.4, 8.8), (.62, 8.8), (.62, 25.8), (-1.5, 25.8), (-2.9, 8.5), (-9.0, 5.3), (-9.75, 2.2), (-5.35, 2.0), (-7.96, -7.1), (-9.4, -6.9), tuple(LA), tuple(LB), (20.2, -13.62)]).buffer(0).difference(rim.buffer(.96, cap_style=2))
    if top.geom_type != "Polygon": top = max(top.geoms, key=lambda q: q.area)
    face = [(48.33, -1.75), (37.3, -1.75), (36.85, -4.2), (36.0, -6.32), (35.02, -8.1), (33.8, -9.55), (32.4, -10.7), (30.8, -11.6), (29.0, -12.4), (27.6, -13.5), (26.7, -15.0), (26.55, -17.5)]                                                 # seat wall, side of the paving
    slope = Polygon([*face, (56, -19), (56, -1.75)]).buffer(0).intersection(top); kerb = [(20.95, -14.2), (21.1, -9.0), (21.35, -6.25)]; hut = (11.35, -5.85, 21.75, -2.9)
    west = Polygon([(-12, -14), (20.6, -14.5), (20.75, -9.0), (21.0, -6.45), (10.7, -6.45), (10.7, -.4), (-3.4, -.4), (-5.35, 2.0), (-12, -5)]).buffer(0).intersection(top); west = west if west.geom_type == "Polygon" else max(west.geoms, key=lambda q: q.area); north = top.intersection(Polygon([(-12, 14), (-12, -.4), (10.7, -.4), (10.7, 30), (-4, 30)])); pave = top.difference(slope).difference(west).difference(north).difference(Polygon(rect(hut)))
    for P, z, mat, t in ((pave, ZT, "paver_pale", 100), (north, ZT - .1, "roof_gravel", None)):
        for q in getattr(P, "geoms", [P]):
            if q.area > .05: lid(b, list(q.exterior.coords)[:-1], z, mat, lod=MID, tint=t, holes=[list(h.coords)[:-1] for h in q.interiors])
    gx = lambda x, y: 25.50 + .55 * float(np.clip((x - 35) / 9, 0, 1) * np.clip((-1.5 - y) / 6, 0, 1)); wave = lambda Q: np.sin(Q[:, 0] * 1.35 + 1.9 * np.sin(Q[:, 1] * .9)) * np.cos(Q[:, 1] * 1.15 + .5 * Q[:, 0]) + .45 * np.sin(Q[:, 0] * 3.7 + Q[:, 1] * 2.9); edge = LineString([hp(v) for v in np.linspace(A0, A1, 25)]); front = LineString([LA, LB, LD])
    def soil(Q, line, wide, pale): w = wave(Q); d = np.array([line.distance(Point(q)) for q in Q]); return np.where((d < wide) & (w > -.8), np.where(w > .75, 3, 4), np.where((np.hypot(Q[:, 0] - pale[0], Q[:, 1] - pale[1]) < pale[2]) | (w > 1.05), 3, np.where(w > .40, 2, np.where(w < -1.0, 0, 1))))      # evergreen cover nearly everywhere, a strip of dry grass along the outer edge, a pale patch, bark in a few gaps
    for l, s in ((FINE, 1.15), ((1,), 2.6)): mesa(b, [q for q in slope.exterior.coords][:-1], gx, lambda Q: soil(Q, edge, 2.3, (45.4, -4.4, 1.5)), step=s, lod=l)
    gw = lambda x, y: float(np.interp(y, (-12.5, -10.5, -6.5, -1), (26.0, 25.95, 25.5, 25.35))) if x < 19 else 25.6; 
    for l, s in ((FINE, 1.15), ((1,), 2.6)): mesa(b, [q for q in west.exterior.coords][:-1], gw, lambda Q: soil(Q, front, 2.9, (11.2, -9.6, 1.3)), step=s, lod=l)
    for P in (slope, west): q = P.buffer(-.12).simplify(.35); lid(b, list(q.exterior.coords)[:-1], 25.2, "mulch_pine", lod=MID, tint=105)                     # solid ground under the leaves of the cover
    b.sweep(face, Profile(0, 25.1).to(0, 25.50).to(.04, 25.50).to(.04, 25.60).to(-.52, 25.60).to(-.52, 25.4), "concrete_smooth", lod=MID, tint=120, tol=(0, .03, .3)); b.sweep(kerb, Profile(0, 25.1).to(0, 25.52).to(-.36, 25.52).to(-.36, 25.3), "concrete_smooth", lod=MID, tint=110, tol=(0, .03, .3))
    for y in (-7.9, -9.3, -10.7, -12.1): b.box(20.72, 20.84, y - .06, y + .06, 25.4, 26.35, LT, skip="D", tint=120, lod=MID, bevel=0)                                                  # square light posts
    # ---------------------------------------------------------------- pavilion
    r = rect(hut); p = b.walls(r, 27.0, ZT - .2, WHITE, name="pavilion on the terrace", tint=WT, collide=False, shadow=False, lod=MID); b.sweep(r, Profile(0, 26.84).to(.07, 26.86).to(.07, 27.0).to(-.25, 27.02), WHITE, closed=True, tint=110, lod=MID, tol=(0, .03, .3)); b.sweep(r, Profile(0, 25.4).to(.05, 25.4).to(.05, 25.52).to(0, 25.56), WHITE, closed=True, tint=80, lod=FINE)
    p[1].put(Glazing(1.95, 2.0, 2, 1, cap=(.06, .06), mat=FR, mtint=FT, glass=GB, depth=.08, use="lobby", doors={0: Leaf("g", (), stile=.1, handle="bar", hand="right")}), 1.5, ZT + .01); c = rect(hut, .16); g = b.walls(c, 27.85, 26.9, FR, name="clerestory of the pavilion", tint=FT, collide=False, shadow=False, thrift=True, lod=MID)
    for f, n in zip(g, (7, 2, 7, 2)): f.put(Glazing(f.L - .1, .74, n, 1, cap=(.05, .05), mat=FR, mtint=FT, glass=GB, depth=.06, bare=(0, 2), use="lobby"), f.L / 2, 27.04, use="lobby", room=130)
    X0, X1, Y0, Y1 = 10.55, 23.25, -6.2, -1.75; zr = lambda y: 27.95 + (y - Y0) * .04; V = [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]; b.quad(*[(*v, zr(v[1])) for v in V], "metal_pewter", tint=255, lod=MID); b.quad(*[(*v, zr(v[1]) - .14) for v in V[::-1]], G, tint=90, lod=MID); [b.quad((*a, zr(a[1]) - .14), (*c, zr(c[1]) - .14), (*c, zr(c[1])), (*a, zr(a[1])), BRZ, tint=150, lod=MID) for a, c in zip(V, V[1:] + V[:1])]
    for x in np.arange(X0 + .22, X1, .45): b.quad((x - .012, Y0, zr(Y0) + .045), (x + .012, Y0, zr(Y0) + .045), (x + .012, Y1, zr(Y1) + .045), (x - .012, Y1, zr(Y1) + .045), LT, tint=60, lod=FINE); [b.quad(*(q if s > 0 else q[::-1]), LT, tint=20, lod=FINE) for s in (-1, 1) for q in ([(x + s * .012, Y0, zr(Y0)), (x + s * .012, Y1, zr(Y1)), (x + s * .012, Y1, zr(Y1) + .045), (x + s * .012, Y0, zr(Y0) + .045)],)]
    # ---------------------------------------------------------------- canopy: glass on tapered beams that rise from a spine to both sides
    ys, W = -4.25, "paint_white"; b.box(22.9, 35.9, ys - .10, ys + .10, 27.56, 27.92, W, tint=80, lod=MID, bevel=0)
    for x in 23.35 + 2.9 * np.arange(5): [round_post(b, x + s * .16, ys, ZT, 27.58, .085, W, n=(12, 5, 0), collar=(25.95, .016), collide=False, tint=80) for s in (-1, 1)]
    for x in 23.3 + 1.45 * np.arange(9):
        for y1, z1 in ((-6.6, 28.12), (-2.45, 28.10)):
            s = 1 if y1 > ys else -1; a, c = ys + s * .08, y1
            for t in (-1, 1): q = [(x + t * .04, a, 27.62), (x + t * .04, c, z1 - .13), (x + t * .04, c, z1), (x + t * .04, a, 27.92)]; b.quad(*(q if s * t > 0 else q[::-1]), W, tint=80, lod=MID)
            q = [(x - .04, a, 27.62), (x - .04, c, z1 - .13), (x + .04, c, z1 - .13), (x + .04, a, 27.62)]; b.quad(*(q if s > 0 else q[::-1]), W, tint=60, lod=MID)
        if x < 34.5:
            for y1, z1 in ((-6.5, 28.15), (-2.55, 28.13)): q = [(x, ys, 27.96), (x + 1.45, ys, 27.96), (x + 1.45, y1, z1), (x, y1, z1)]; [b.poly(o, "spandrel_mint", tint=0, lod=MID) for o in (q, q[::-1])]; [b.quad(*[(u, y, z + .02) for u, y, z in ((x + e, ys, 27.96), (x + e + .05, ys, 27.96), (x + e + .05, y1, z1), (x + e, y1, z1))][::(1 if y1 > ys else -1)], W, tint=150, lod=FINE) for e in (0.0, .70)]
    # ---------------------------------------------------------------- furniture (photograph 076, 2022)
    disc = lambda x, y, z, r, n, m, t, lod: b.poly([(x + r * np.cos(a), y + r * np.sin(a), z) for a in 2 * np.pi * np.arange(n) / n], m, tint=t, lod=lod)
    def chair(x, y, rot):                                                  # its back away from the table
        with b.at(x, y, ZT, rot=rot) as p:
            for k, l in ((-.22, FINE), (-.235, (1,))): q = [(-k, k, .45), (-k, -k, .45), (k, -k, .45), (k, k, .45)]; p.quad(*q, "metal_panel_dark", tint=200, lod=l)
            q = [(-.21, .23, .52), (.21, .23, .52), (.20, .29, .86), (-.20, .29, .86)]; p.quad(*q, "metal_panel_dark", tint=200, lod=MID); p.quad(*q[::-1], "metal_panel_dark", tint=200, lod=MID)
            for u, v in ((-.2, -.2), (.2, -.2), (.2, .22), (-.2, .22)): p.pipe([(u * 1.12, v * 1.12, 0), (u, v, .45)], .014, "metal_pewter", n=(3, 0, 0), caps=False, lod=FINE)
    for i, (x, y) in enumerate(((23.35, -6.35), (25.95, -6.6), (28.95, -6.45), (32.05, -6.5), (29.25, -9.9))):
        disc(x, y, ZT + .74, .45, 10, "metal_pewter", 200, FINE); disc(x, y, ZT + .74, .46, 6, "metal_pewter", 200, (1,)); disc(x, y, ZT + .03, .24, 6, "metal_pewter", 60, FINE); b.pipe([(x, y, ZT), (x, y, ZT + .73)], .035, "metal_pewter", n=(5, 0, 0), caps=False, lod=FINE)
        for a in (12, 118, 205, 296)[:3 + (i in (0, 3, 4))]: a = np.radians(a + 23 * i); chair(x + .84 * np.cos(a), y + .84 * np.sin(a), float(np.degrees(a)) - 90 + (-9, 14, 4)[int(np.degrees(a)) % 3])
    chair(24.4, -10.0, 200)
    with b.at(23.85, -8.65, ZT, rot=float(np.degrees(np.arctan2(-3.65, -1.1)))) as p: p.box(0, 3.81, -.23, .23, 0, .45, "paint_white", skip="D", tint=80, bevel=0, lod=ALL)
    # ---------------------------------------------------------------- planting
    ground = lambda x, y: (gx if x > 21 else gw)(x, y); flat = lambda n: np.broadcast_to([0, 0, 1.0], (n, 3))
    for P, n, mt, t, k in ((slope.intersection(edge.buffer(2.3)).buffer(-.12), 460, "aggregate_tan", 128, 5), (west.intersection(front.buffer(2.9)).buffer(-.12), 460, "aggregate_tan", 128, 6), (slope.buffer(-.4), 300, "leaf_green", 96, 7)):                                      # blades of grass: dry along the outer edge, green between the bushes
        P = max(getattr(P, "geoms", [P]), key=lambda q: q.area); B = scatter(P.exterior.coords, n, k)
        with b.at(tint=0) as p: leafage(p, np.c_[B, [ground(*q) for q in B]], flat(n), (.30, .52), 70 + k, (np.full(n, t), 34), w=.10 if k < 7 else .16, hang=-.75, mat=mt)
    for i, (x, y, h, r) in enumerate(SPIRES): slim(b, x, y, gx(x, y), h, r, 200 + 7 * i, n=340, size=(.22, .38), tone=(92, 42))
    for i, (x, y, r, z0, z1, t) in enumerate(HEADS): crown(b, x, y, ground(x, y), r, z0, z1, 300 + 7 * i, tone=t, n=int(190 * r * r) + 100)
    for i, (x, y) in enumerate(CLIPPED): crown(b, x, y, gw(x, y), 1.18, .55, 2.55, 500 + 7 * i, tone=66, n=360, size=(.11, .20), stems=1, spread=0)
    for i, (x, y, r, h, t) in enumerate(DOMES): dome(b, x, y, ground(x, y) - .03, 1.14 * r, 1.06 * h, 400 + 7 * i, tone=t, dens=10)
    b.box(VENT[0] - .4, VENT[0] + .4, VENT[1] - .4, VENT[1] + .4, 25.8, 26.45, "paint_white", skip="D", tint=90, lod=MID, bevel=0)
    for k in range(9): x = 17.59 - 2.65 * k; y = float(np.interp(x, (LA[0], LB[0], LD[0]), (LA[1], LB[1], LD[1]))) + .95; b.box(x - .27, x + .27, y - .27, y + .27, 25.85, 26.22, "paint_white", skip="D", tint=90, lod=MID, bevel=0)                 # square white boxes in a row behind the parapet
    b.note("The roof terrace: walls, pavilion, canopy, tables and bench from the photographs of 2022; its plants as the aerial of October 2025 shows them, when the bark of 2022 was grown over: places and widths of the crowns from the aerial, heights estimated, kinds not copied.")


# ---------------------------------------------------------------------------------------------------------------------- ground before the doors
ND, STAIR = 20.70, (-1.07, .345, 7, 19.55)                                   # platform before the north doors; its stairs: first riser, tread, number of risers, ground at their foot


def north(b):
    """Platform before the north doors: a parapet towards the terrace of Grace Crum, seven steps down towards Clifton Road behind a wall of split stone whose cap goes down with them (photograph rsph/082, aerial of 2025)."""
    K, W, ST_ = "concrete_smooth", "walk_concrete", "granite_ashlar"; A, B = np.array([-2.4, 28.5]), np.array([1.24, 29.63]); L = float(np.hypot(*(B - A))); t = (B - A) / L; n = np.array([t[1], -t[0]]); nb = np.array([-.4056, -.914]); M = (n + nb) / (1 + n @ nb)
    x0, dx, N, zg = STAIR; h = (ND - zg) / N; yi = lambda x: A[1] + .4 * n[1] + (x - A[0] - .4 * n[0]) * t[1] / t[0]; PW = [(-8.52, 15.25), (-7.5, 20.2), (-5.52, 29.47)]
    lid(b, [PW[0], (-2.5, 14.9), (-1.70, 25.95), (x0, 25.95), (x0, yi(x0)), tuple(A + .4 * M), (-5.5, 29.44), PW[1]], ND, W)
    for q in ([(-8.52, 15.25), (-2.5, 14.9), (-1.7, 25.95), (-6.27, 25.95)], [(-6.27, 25.95), (x0, 25.95), (x0, yi(x0)), (-5.5, 29.44)]): b.collide_quad(*[(*p, ND) for p in q])
    for k in range(N):
        x, z = x0 + k * dx, ND - k * h; b.quad((x, 25.95, z - h), (x, yi(x), z - h), (x, yi(x), z), (x, 25.95, z), K, tint=95, lod=MID)
        if k < N - 1: b.quad((x, 25.95, z - h), (x + dx, 25.95, z - h), (x + dx, yi(x + dx), z - h), (x, yi(x), z - h), W, tint=140, lod=MID)
        b.quad((x + .02, 25.96, z + .004), (x + .02, yi(x) - .01, z + .004), (x - .04, yi(x) - .01, z + .004), (x - .04, 25.96, z + .004), K, tint=20, lod=FINE)
    x1 = x0 + (N - 1) * dx; b.collide_quad((x0, 25.95, ND), (x1 + dx, 25.95, zg), (x1 + dx, yi(x1), zg), (x0, yi(x0), ND)); b.quad((x0, yi(x0), ND), (x0, 25.95, ND), (x1, 25.95, zg + .03), (x1, yi(x1), zg + .03), W, lod=FAR) if False else None
    for y0, y1 in ((26.22, 26.22), (yi(x0) - .22, yi(x1) - .22)): b.handrail([(x0 - .25, y0, ND), (x0, y0, ND), (x1, y1, zg), (x1 + .3, y1, zg)], h=.9, r=.022, mat="paint_grey", post=.9, end=.0, n=(8, 5, 5), flange=False)
    # wall of split stone beside the stairs; its other two sides belong to the terrace of Grace Crum (centre_grace_rollins.py)
    g = 18.4; top = lambda s: 22.0 - 1.1 * max(0.0, s - 1.39) / (L - 1.39); S = [0.0, 1.39, L]; o = lambda s, d=0.0: tuple(A + t * s - n * d); i = lambda s, d=0.0: tuple(A + t * s + n * (.4 + d)) if s else tuple(A + (.4 + d) * M)
    for s, e in zip(S, S[1:]):
        b.quad((*o(e), g), (*o(s), g), (*o(s), top(s) - .11), (*o(e), top(e) - .11), ST_, lod=ALL); b.quad((*i(s), 19.3), (*i(e), 19.3), (*i(e), top(e) - .11), (*i(s), top(s) - .11), ST_, lod=ALL)
        for P, Q, d in ((o, e, .05), (i, s, .05)): r = s if Q == e else e; b.quad((*P(Q, d), top(Q) - .12), (*P(r, d), top(r) - .12), (*P(r, d), top(r)), (*P(Q, d), top(Q)), K, tint=170, lod=MID)
        b.quad((*o(s, .05), top(s) - .12), (*o(e, .05), top(e) - .12), (*o(e, -.02), top(e) - .12), (*o(s, -.02), top(s) - .12), K, tint=120, lod=FINE)
        if s: b.quad((*o(e, .05), top(e)), (*o(s, .05), top(s)), (*i(s, .05), top(s)), (*i(e, .05), top(e)), K, tint=170, lod=ALL)
    lid(b, [o(S[1], .05), o(0, .05), tuple(A + .45 * nb), i(0, .05), i(S[1], .05)], 22.0, K, tint=170); w = tuple(A + .4 * nb); b.quad((*w, 19.3), (*i(0), 19.3), (*i(0), 21.89), (*w, 21.89), ST_, lod=MID)
    b.quad((*i(L), g), (*o(L), g), (*o(L), top(L) - .11), (*i(L), top(L) - .11), ST_, lod=ALL); b.quad((*i(L, .05), top(L) - .12), (*o(L, .05), top(L) - .12), (*o(L, .05), top(L)), (*i(L, .05), top(L)), K, tint=170, lod=MID)
    b.collide_quad((*B, g), (*A, g), (*A, 22.0), (*B, top(L)))
    # parapet between the two terraces
    b.sweep(PW, Profile(0, ND - .05).to(0, 21.90).to(-.32, 21.90).to(-.32, 19.3), K, tint=115, lod=ALL, tol=(0, .02, .3)); b.sweep(PW, Profile(-.36, 21.89).to(.04, 21.89).to(.04, 22.0).to(-.36, 22.0).to(-.36, 21.89), K, tint=185, lod=MID, tol=(0, .02, .3)); [b.collide_quad((*p, 19.3), (*q, 19.3), (*q, 22.0), (*p, 22.0)) for p, q in zip(PW, PW[1:])]
    c = lambda q: np.round(b.campus(q), 2).tolist(); b.paving.append([c(q) for q in ((x0, 25.95), (x1, 25.95), (x1, yi(x1)), (x0, yi(x0)))])
    b.note("Platform before the north doors: its height, the parapet and the sloping end of the stone wall are measured in photograph rsph/082; that the slope belongs to seven steps is concluded from the wall, the steps themselves are hidden there.")


def forecourt(b):
    """Thresholds of the doors, the landing and the two steps up before the south-east doors. The plaza is drawn by the ground (.cache/work/centre/randall-rollins_terrain.json): it was raised with the house in 2022."""
    Z = F[0] - .005; K, W, BR_ = "concrete_smooth", "walk_concrete", "paver_herring"; b.paving.clear() if b.paving else None
    # hall: brick up to the foot of the glass
    A = np.linspace(-9.5, 18.9, 20); G = lambda p: min(Z, level(b, *p) + .012)
    for a, c in zip(A, A[1:]):
        r0, r1, r2 = R - .05, R + .50, R + .85; V = [(*hp(a, r0), Z), (*hp(a, r1), Z), (*hp(c, r1), Z), (*hp(c, r0), Z)]; b.quad(*V, BR_, tint=235, lod=MID); b.collide_quad(*V); V = [(*hp(a, r1), Z), (*hp(a, r2), G(hp(a, r2))), (*hp(c, r2), G(hp(c, r2))), (*hp(c, r1), Z)]; b.quad(*V, BR_, tint=235, lod=MID); b.collide_quad(*V)
    skirt(b, [hp(a, R + .85) for a in A], [G(hp(a, R + .85)) for a in A], BR_)
    for a, s in ((A[0], 1), (A[-1], -1)): V = [(*hp(a, R - .05), Z - .4), (*hp(a, R + .85), Z - .4), (*hp(a, R + .85), G(hp(a, R + .85))), (*hp(a, R - .05), Z)]; b.quad(*(V if s > 0 else V[::-1]), BR_, tint=235, lod=MID)
    # portal
    P0, P1 = np.array([20.07, -17.66]), np.array([26.07, -18.68]); t = unit(P1 - P0); n = np.array([-t[1], t[0]]); T = lambda u, y: tuple(P0 + t * u + n * y); V = [(*T(.79, .8), Z), (*T(.79, -.03), Z), (*T(4.81, -.03), Z), (*T(4.81, .8), Z)]; b.quad(*V, BR_, tint=235, lod=MID); b.collide_quad(*V); landing(b, *T(2.81, -.02), float(np.degrees(np.arctan2(t[1], t[0]))), 6.1, Z, BR_, deep=.55, slope=.4, side=.25)
    # south-east entrance: level landing, two steps up to the square, cheeks of split stone, three rails of galvanised steel
    x1, y0, y1, zt = 60.9, 9.45, 14.2, 15.89; V = [(56.4, y0, Z), (x1, y0, Z), (x1, y1, Z), (56.4, y1, Z)]; b.quad(*V, BR_, tint=235, lod=MID); b.collide_quad(*V); b.quad((57.6, y0, Z + .006), (58.1, y0, Z + .006), (58.1, y1, Z + .006), (57.6, y1, Z + .006), W, tint=170, lod=FINE); V = [(57.0, 8.2, Z), (58.7, 8.2, Z), (58.7, y0, Z), (57.0, y0, Z)]; b.quad(*V, K, tint=140, lod=MID); b.quad((57.0, 8.2, Z - .5), (58.7, 8.2, Z - .5), (58.7, 8.2, Z), (57.0, 8.2, Z), K, lod=MID); b.quad((58.7, 8.2, Z - .5), (58.7, y0, Z - .5), (58.7, y0, Z), (58.7, 8.2, Z), K, lod=MID)
    h = (zt - Z) / 2; xe = x1 + 1.0
    for x, z, w in ((x1, Z, .36), (x1 + .36, Z + h, .64)): b.quad((x, y1, z), (x, y0, z), (x, y0, z + h), (x, y1, z + h), K, tint=100, lod=MID); b.quad((x, y0, z + h), (x + w, y0, z + h), (x + w, y1, z + h), (x, y1, z + h), K, tint=165, lod=MID)
    drape(b, [(xe, y0), (62.55, y0), (62.55, y1), (xe, y1)], BR_, up=lambda x, y: 15.888, dz=.012, step=.7, hem=.5, walk=True, tint=255); drape(b, [(64.92, 8.0), (65.30, 8.0), (65.30, 17.2), (64.92, 17.2)], K, dz=.022, step=1.2, hem=.12, tint=200); V = [(x1 - .1, y0, Z), (x1 + .4, y0, zt), (x1 + .4, y1, zt), (x1 - .1, y1, Z)]; b.collide_quad(*V); V = [(x1 + .4, y0, zt), (xe, y0, zt), (xe, y1, zt), (x1 + .4, y1, zt)]; b.collide_quad(*V)
    for x0, a, c, z in ((57.05, y1, y1 + .55, 16.40), (60.7, y0 - .55, y0, 16.42)): b.box(x0, 62.5, a, c, GND + .4, z - .10, "granite_ashlar", skip="D", lod=ALL, collide=True); b.box(x0, 62.55, a - .05, c + .05, z - .10, z, K, tint=170, skip="L", lod=MID)
    for y in (y0 + .22, (y0 + y1) / 2, y1 - .22): b.handrail([(x1 + .75, y, zt), (x1 - .05, y, Z)], h=.9, r=.03, mat="paint_grey", post=.4, end=.0, n=(8, 5, 5), flange=False)
    # soil between the pad, the landing and the low cheek, which stand a hand's breadth over the ground here
    drape(b, [(56.6, 8.21), (56.6, 7.0), (62.9, 7.6), (62.6, 8.88), (60.72, 8.88), (60.72, 9.44), (58.71, 9.44), (58.71, 8.21)], "mulch_bark", up=lambda x, y: 15.615 - .20 * max(0, 8.6 - y), dz=.02, step=.5, hem=.2)
    # east corner: the drawn ground still shows the drive of the house that stood here before; in truth a planted slope behind the cheek (photograph rsph/048); its plants belong to the game (tools/vegetation/low_plants.json)
    drape(b, [(51.82, 15.52), (57.02, 15.52), (57.02, 14.78), (62.45, 14.78), (62.3, 20.5), (62.1, 26.6), (57.4, 26.7), (52.2, 25.7), (41.3, 26.0), (41.3, 24.42), (51.82, 24.42)], "mulch_bark", dz=.045, step=.7, hem=.25, walk=True)
    c = lambda q: np.round(b.campus(q), 2).tolist(); b.paving.append([c(q) for q in ((57.0, y0), (xe, y0), (xe, y1), (57.0, y1))]); b.paving.append([c(T(*q)) for q in ((.79, .6), (.79, -.5), (4.81, -.5), (4.81, .6))])


# ---- the three raised beds between the house and the plaza walk.  Outer edge of their walls in campus metres, the bed on the left hand: crossed lines of sight of the photographs rsph/047, 084 and 085 (they miss each other by
# some centimetres), rsph/076 laid onto the ground, the aerial of October 2025.  Tops 15.87, along the walk about .45 m over the ground.
TB, TS = 15.87, 15.98                                                      # top of the block walls, of the wide seats


def curve(q, step=.45):
    """A smooth line through some points (Catmull-Rom)."""
    q = np.array(q, float); q = np.vstack([2 * q[0] - q[1], q, 2 * q[-1] - q[-2]]); out = []
    for i in range(1, len(q) - 2):
        a, c, d, e = q[i - 1:i + 3]; n = max(1, int(np.ceil(np.hypot(*(d - c)) / step))); t = (np.arange(n) / n)[:, None]; out += (.5 * (2 * c + (d - a) * t + (2 * a - 5 * c + 4 * d - e) * t ** 2 + (3 * c - a - 3 * d + e) * t ** 3)).tolist()
    return [tuple(p) for p in out] + [tuple(q[-2])]


BED_A = [(101.0, 683.2), (96.3, 680.05), (93.65, 678.28), (93.15, 677.85), *curve([(92.98, 677.35), (94.5, 674.75), (96.15, 672.35), (97.7, 670.6)]), (98.0, 670.33), (98.4, 670.3), (101.6, 672.5), (106.75, 676.45)]
BED_B = [(105.75, 672.55), (100.75, 668.08), (100.42, 667.65), (100.45, 667.2), *curve([(100.7, 666.85), (102.5, 665.2), (105.0, 663.75), (107.2, 662.85), (109.5, 662.2), (111.7, 661.85), (113.5, 661.76)]), (113.95, 662.2)]
BED_C = [(89.75, 704.3), (88.7, 703.4), *curve([(85.9, 704.3), (82.6, 705.1), (79.9, 703.3)]), (76.75, 701.05), (76.62, 700.75), *curve([(76.75, 700.35), (80.2, 695.2), (83.0, 691.65), (85.05, 689.0)]), (85.45, 688.72), (85.95, 688.8), (88.1, 690.25), (88.5, 690.2), (90.2, 687.95)]
JOG = [(109.72, 665.98), (111.12, 667.13)]                                 # bed B: between the two wide seats
KERB = [(93.45, 682.95), (93.95, 684.85), (96.0, 687.05), (98.0, 688.35)]  # bed C towards the brick before the portal: a low edge
SEATS = [((106.0, 672.35), (110.9, 667.4)), ((109.45, 666.25), (114.45, 661.9)), ((90.55, 687.3), (93.1, 682.9))]   # middle lines of the wide seats, .75 m


def block_wall(b, way, top=TB, *, w=.36, foot=14.9, vents=(), course=.2):
    """A low wall of smooth light grey blocks, two courses with pale joints (rsph/085: units of .61 by .20 m, one over the other); way: its outer edge in local metres, the walk on the right. vents: metres along it."""
    M, TM = "cast_stone", 96; q = np.array(way, float); b.sweep([tuple(v) for v in q], Profile(0, foot).to(0, top).to(-w, top).to(-w, top - .4), M, tint=TM, lod=MID, tol=(0, .03)); L = length(q); J = dict(tint=205, lod=FINE)
    for s in np.arange(.61, L - .15, .61):
        p, a = station(q, s); t = np.array([np.cos(np.radians(a)), np.sin(np.radians(a))]); n = np.array([t[1], -t[0]]); f = lambda u, o, z: (*(p + t * u + n * o), z)
        b.quad(f(-.004, .0015, foot + .2), f(.004, .0015, foot + .2), f(.004, .0015, top), f(-.004, .0015, top), M, **J); b.quad(f(-.004, 0, top + .0015), f(.004, 0, top + .0015), f(.004, -w, top + .0015), f(-.004, -w, top + .0015), M, **J)
    o = shift(q, -.0015)
    for i in range(len(o) - 1):
        for k in (1, 2): z = top - course * k; b.quad((*o[i], z - .004), (*o[i + 1], z - .004), (*o[i + 1], z + .004), (*o[i], z + .004), M, **J)
    for s in vents:
        p, a = station(q, s); t = np.array([np.cos(np.radians(a)), np.sin(np.radians(a))]); n = np.array([t[1], -t[0]]); f = lambda u, z: (*(p + t * u + n * .004), z); b.quad(f(-.15, top - .375), f(.15, top - .375), f(.15, top - .215), f(-.15, top - .215), "louver", tint=70, lod=FINE)
    c = np.array(LineString(q).simplify(.07).coords); i_ = shift(c, w)
    for i in range(len(c) - 1): b.collide_quad((*c[i], foot), (*c[i + 1], foot), (*c[i + 1], top), (*c[i], top)); b.collide_quad((*c[i], top), (*c[i + 1], top), (*i_[i + 1], top), (*i_[i], top)); b.collide_quad((*i_[i + 1], foot), (*i_[i], foot), (*i_[i], top), (*i_[i + 1], top))


def wide_seat(b, a, c, top=TS, *, w=.75, foot=14.9):
    """A wide seat: a smooth light slab on split stone (rsph/047 and 085: the rough end beside the walk; the aerial: its broad light top)."""
    a, c = np.array(a, float), np.array(c, float); t = unit(c - a); n = np.array([-t[1], t[0]]); r = lambda d, e: [tuple(a - t * e - n * d), tuple(c + t * e - n * d), tuple(c + t * e + n * d), tuple(a - t * e + n * d)]
    R = r(w / 2 - .04, -.04); b.sweep([*R], Profile(0, foot).to(0, top - .10), "granite_ashlar", closed=True, lod=MID, tint=150); R = r(w / 2, 0); b.sweep([*R], Profile(-.05, top - .10).to(0, top - .10).to(0, top).to(-.05, top), "concrete_smooth", closed=True, tint=175, lod=MID); lid(b, R, top, "concrete_smooth", lod=MID, tint=175)
    L = float(np.hypot(*(c - a)))
    for s in np.arange(1.52, L - .5, 1.52): p = a + t * s; f = lambda u, o: (*(p + t * u + n * o), top + .0015); b.quad(f(-.004, -w / 2), f(.004, -w / 2), f(.004, w / 2), f(-.004, w / 2), "paint_grey", tint=90, lod=FINE)
    for i in range(4): p, q = R[i], R[(i + 1) % 4]; b.collide_quad((*p, foot), (*q, foot), (*q, top), (*p, top))
    b.collide_quad(*[(*p, top) for p in R])


def offset(q, e):
    """Corners of a convex outline (seen from above against the clock) moved outwards by e metres."""
    q = np.array(q, float); d = np.roll(q, -1, 0) - q; m = np.c_[d[:, 1], -d[:, 0]] / np.hypot(*d.T)[:, None]; c = (m * q).sum(1) + e; return np.array([np.linalg.solve(np.array([m[k - 1], m[k]]), [c[k - 1], c[k]]) for k in range(len(q))])


def wedge(b, mid, zh, *, az=62.0, foot=15.95, glass=GL):
    """A skylight of blue-grey granite over the rooms under the plaza: a body with leaning sides; on it, set back by a hand's breadth, an upright rim that holds one pane of glass. It is highest towards the plaza walk, falls by 15 degrees
    towards the hall and grows wider on the way. Corners by crossed lines of sight of rsph/047 and 084 (they miss by 1 to 5 cm), the outline of the glass from rsph/076. mid: middle of the high edge of the rim, campus metres; zh: its top."""
    a = np.array(b.local(mid), float); r = np.radians(az); t = unit(np.array(b.local((mid[0] + np.sin(r), mid[1] + np.cos(r)))) - a); n = np.array([-t[1], t[0]]); P = lambda v: (*(a + t * v[0] + n * v[1]), v[2])
    L, wh = 1.55, .60; wl = wh + L * np.tan(np.radians(16)); fall = np.tan(np.radians(15)); on = lambda q, dz: np.c_[q, zh - q[:, 0] * fall + dz]; rim = np.array([(0, wh), (0, -wh), (L, -wl), (L, wl)])
    body, base, top, inn, pane = on(offset(rim, .13), -.17), on(rim, -.17), on(rim, 0), on(offset(rim, -.06), 0), on(offset(rim, -.06), -.035); N = []
    for k in range(4): u = body[(k + 1) % 4] - body[k]; m = np.array([u[1], -u[0]]) / np.hypot(*u[:2]); N.append(np.cross(u, [*(m * (.30 if k % 2 == 0 else .55)), -1]))
    foot_ = np.array([np.linalg.solve(np.array([N[k - 1], N[k], [0, 0, 1]]), [N[k - 1] @ body[k], N[k] @ body[k], foot]) for k in range(4)])
    for k in range(4):
        q = (k + 1) % 4; f = lambda x, y, tint, lod: b.quad(P(x[k]), P(x[q]), P(y[q]), P(y[k]), GRAN, tint=tint, lod=lod)
        f(foot_, body, 62, MID); f(body, base, 100, MID); f(base, top, 62, MID); f(top, inn, 100, MID); b.quad(P(pane[q]), P(pane[k]), P(inn[k]), P(inn[q]), GRAN, tint=50, lod=FINE); b.collide_quad(P(foot_[k]), P(foot_[q]), P(top[q]), P(top[k]))
    b.quad(*[P(v) for v in pane], glass, lod=MID); b.collide_quad(*[P(v) for v in top]); b.paving.append([np.round(b.campus(tuple(a + t * u + n * o)), 2).tolist() for u, o in offset(foot_[:, :2], -.06)])


def speaker(b, p, z):
    """A garden loudspeaker, a green cap on short legs (rsph/047, 085)."""
    with b.at(*b.local(p), z) as q: q.revolve(Profile(.165, -.25).to(.165, .06).to(.135, .07).to(.135, .15), "paint_green", n=(10, 0, 0), lod=FINE, tint=20); q.revolve(Profile(.185, .13).to(.178, .30).to(.155, .385).to(.10, .405).to(0, .41), "paint_green", n=(14, 0, 0), lod=FINE, tint=70); q.box(-.15, .15, -.15, .15, -.1, .38, "paint_green", skip="D", tint=60, lod=(1,), bevel=0)


WEDGES = [((99.81, 678.33), 16.71), ((105.54, 667.25), 16.71), ((93.73, 688.99), 16.70)]
SPEAKERS = [((102.52, 674.74), 16.12), ((102.42, 672.73), 16.10), ((111.07, 663.33), 16.0)]


def raised_beds(b):
    """Walls round the beds before the hall and the link, wide seats, skylights; the soil inside belongs to the ground (.cache/work/centre/randall-rollins_terrain.json), the plants to the game (tools/vegetation/low_plants.json)."""
    at = lambda q: [tuple(b.local(p)) for p in q]
    block_wall(b, at(BED_A), vents=(13.2, 18.6)); block_wall(b, at(BED_B), vents=(9.0, 14.5, 20.0)); block_wall(b, at(BED_C), vents=(20.5, 26.0)); block_wall(b, at(JOG)); block_wall(b, at(KERB), 15.83, w=.15)
    for a, c in SEATS: wide_seat(b, b.local(a), b.local(c))
    for q in WEDGES: wedge(b, *q)
    for q in SPEAKERS: speaker(b, *q)


def seat_walls(b):
    """The precast seat wall on the west side of the south walk: a rounded cap on a base that stands back, small louvred boxes in it. Photographs rsph2/008 and 009 (older than this house) and rsph/084 (2022) show its
    shape and that it runs straight on along the whole plaza walk; the aerial of 2025 shows its light top where no tree hangs over it. It stands where these show it, good to .7 m."""
    M, TM = "cast_stone", 15; half = [(.26, .22), (.29, .22), (.345, .238), (.38, .282), (.39, .335), (.382, .385), (.355, .428), (.295, .467), (.22, .49), (.13, .50)]; mirror = lambda q: [(-o, h) for o, h in q] + q[::-1]
    full, slim = mirror(half), mirror([(.28, .22), (.39, .30), (.39, .42), (.25, .50)])                 # the cap, .78 m wide; its base stands back by .12 m (section of the walls of the south walk, centre_south_walk.py)
    for line in ([(71.6, 699.4), (75.3, 693.9), (79.2, 688.3), (83.1, 682.6), (86.9, 677.05), (90.4, 671.7), (92.2, 669.0)], [(92.85, 668.05), (95.2, 664.6), (97.36, 661.33)]):
        q = [tuple(b.local(p)) for p in line]; n = 2 * int(round(length(q) / 3.01)); P = np.array(resample(q, n)); D = np.gradient(P, axis=0); D /= np.linalg.norm(D, axis=1)[:, None]; N = np.c_[-D[:, 1], D[:, 0]]     # N to the left of the way
        g = np.array([float(np.mean([level(b, *(p + m * s)) for s in (.7, 1.0)])) for p, m in zip(P, N)]); g = np.convolve(np.r_[g[0], g, g[-1]], (.25, .5, .25), "valid"); g[0], g[-1] = g[1] * 2 - g[2], g[-2] * 2 - g[-3]
        for sec, k, lod in ((full, range(len(P)), FINE), (slim, range(0, len(P), 2) if len(P) % 2 else [*range(0, len(P) - 1, 2), len(P) - 1], (1,))):
            V = np.array([[(*(P[i] + N[i] * -o), g[i] + h) for o, h in sec] for i in k]); b.grid(V, M, sharp_v=[1, len(sec) - 2] if lod == FINE else None, flip=True, tint=TM, lod=lod)
            for i, e in ((k[0], 1), (k[-1], -1)):
                for w, X, t in ((sec, M, TM), ([(-.27, -.6), (-.27, .222), (.27, .222), (.27, -.6)], "cast_stone_tan", 118)): r = [(*(P[i] + N[i] * -o), g[i] + h) for o, h in w]; b.poly(r[::-1] if e > 0 else r, X, tint=t, lod=lod)
            for w in ([(-.27, -.6), (-.27, .222)], [(.27, .222), (.27, -.6)]): b.grid(np.array([[(*(P[i] + N[i] * -o), g[i] + h) for o, h in w] for i in k]), "cast_stone_tan", flip=True, tint=118, lod=lod)
        for i in range(2, len(P) - 1, 2):                                                              # joints between the units, ten feet long
            for (o0, h0), (o1, h1) in zip(full[1:-2], full[2:-1]):
                a, c = np.array((o0, h0)), np.array((o1, h1)); m = np.array((-(c - a)[1], (c - a)[0])); m = m / np.hypot(*m) * .0015; f = lambda v, s: (*(P[i] + N[i] * -(v + m)[0] + D[i] * s), g[i] + (v + m)[1]); b.quad(f(a, .006), f(a, -.006), f(c, -.006), f(c, .006), "paint_grey", tint=40, lod=FINE)
        for i in range(2, len(P) - 1, 2):                                                               # louvred boxes low on the base towards the walk, one beside every joint
            m = P[i] + D[i] * .22 + N[i] * .272; z = g[i]; a, c = m - D[i] * .13, m + D[i] * .13; r = [(*a, z + .03), (*c, z + .03), (*c, z + .19), (*a, z + .19)]; b.quad(*r[::-1], "metal_panel_dark", tint=60, lod=FINE)
        K = [*range(0, len(P) - 1, 3), len(P) - 1]
        for i, j in zip(K, K[1:]):
            c = lambda t, s, h: (*(P[t] + N[t] * s * .39), g[t] + h); b.collide_quad(c(i, -1, -.4), c(j, -1, -.4), c(j, -1, .5), c(i, -1, .5)); b.collide_quad(c(j, 1, -.4), c(i, 1, -.4), c(i, 1, .5), c(j, 1, .5)); b.collide_quad(c(i, -1, .5), c(j, -1, .5), c(j, 1, .5), c(i, 1, .5))
        for i, s in ((0, 1), (len(P) - 1, -1)): c = lambda e, h: (*(P[i] + N[i] * e * .39), g[i] + h); r = [c(1, -.4), c(-1, -.4), c(-1, .5), c(1, .5)]; b.collide_quad(*(r if s > 0 else r[::-1]))


def far(b):
    """The far stage, drawn by hand: fewer sides, one sheet of glass per storey."""
    M = "spandrel_mint"; low, mid, top = [(30.58, 33.01), (33.77, 36.50)], [(38.03, 41.52), (42.25, 45.05)], [(46.67, 50.04)]
    def panes(f, u0, u1, zs):
        """Sheets of glass, storey over storey, and between them the enamel behind the same green glass that the nearer stages have."""
        pictures(f, u0, u1, zs, GL)
        with f.on() as p: [enamel(p, u0, u1, a[1], c[0], -.14, GL, k=.74, lod=FAR) for a, c in zip(zs, zs[1:])]
    def col(f, u0, u1): [panes(f, u0, u1, z) for z in (low, mid, top)]
    o = Outline()
    for n, q, t, foot in (("main", (10.72, -1.81), ZP, ZU), ("s2", (48.33, -1.81), ZP, ZU), ("se", (48.33, -3.09), ZP, GND), ("SE", (57.0, -3.09), ZP, GND), ("eN", (57.0, 15.5), ZP, GND), ("eE", (51.8, 15.5), ZP, GND), ("st", (51.8, 24.23), ZP, ZU), ("bE", (41.12, 24.23), ZB, 28.9),
                          ("box", (41.12, 26.80), ZB, 28.9), ("bN", (-.55, 26.80), ZB, 28.9), ("bS", (-.55, 16.98), ZB, 28.9), ("NW", (.85, 16.98), ZP, ZU), ("wN", (.85, 8.6), ZP, ZU), ("wS", (6.4, 8.6), ZP, 24.9), ("W", (6.4, .11), ZP, 24.9), ("wE", (10.72, .11), ZP, 24.9)): o.add(n, q, t, foot)
    w = b.walls(o.p, o.z, o.f, WHITE, name="white storeys from afar", tint=WT, collide=False, shadow=False, lod=FAR); k = lambda n: o.of(w, n); lid(b, o.p, 50.6, "roof_membrane", lod=FAR)
    for n, us in (("main", ((2.29, 5.23), (6.87, 9.86))), ("se", ((3.94, 8.6),)), ("SE", ((.06, 3.69), (12.67, 17.29))), ("eE", ((7.18, 8.67),)), ("st", ((.06, 4.23),)), ("NW", ((1.78, 4.62), (6.95, 8.32))), ("wN", ((.06, 1.71),)), ("wS", ((6.99, 8.43),)), ("W", ((.06, 3.26),))): [col(k(n), *u) for u in us]
    pictures(k("wS"), 3.5, 7.9, [(25.95, 28.25)], GB); v = b.walls([(-9.2, 5.35), (-5.35, 2.0), (-7.96, -7.10), (-9.46, -6.90), LA, tuple(shift([LA, LB], -.45)[0])], [25.15, 26.15, 26.15, 26.15, 26.1], 20.3, WHITE, closed=False, name="back of the link from afar", tint=WT, collide=False, shadow=False, lod=FAR); [pictures(v[1], u - 1.3, u + 1.3, [(21.6, 24.0)], GS) for u in (2.4, 6.6)]
    f = k("main"); u0, u1 = 22.17 - 10.72, 45.18 - 10.72; panes(f, u0, u1, [(30.15, 32.99), (33.75, 37.30), (38.06, 41.57), (42.33, 45.8), (46.56, 50.2)])
    with f.on() as p: [p.quad((u0, -.30, z - .14), (u1, -.30, z - .14), (u1, -.30, z), (u0, -.30, z), BRZ, lod=FAR) for z in (32.19, 36.5, 40.77, 45.0, 49.3)]
    st = [(29.47, 33.34), (33.72, 37.61), (37.99, 41.90), (42.28, 46.13), (46.51, 49.28)]
    for n in ("bE", "box", "bN", "bS"): k(n).zone(0, 60, FR, tint=FT + 20)
    for n in ("bE", "box", "bN"): f = k(n); pictures(f, .06, f.L - .06, st, GX, back=BRZ)
    for n in ("se", "SE", "eN", "eE"): k(n).zone(0, ZL, STONE, tint=ST)
    pictures(k("se"), 6.91, 8.6, [(ZS, 28.5)], GL, use="stair"); f = k("SE"); pictures(f, .06, 3.69, [(ZS, 28.5)], GL, use="stair"); m = 3.09 + 11.86; pictures(f, m - 2.31, m + 2.31, [(25.14, 28.5)], GL)
    with f.on(m) as p: p.quad((-2.28, -.05, F[0]), (2.28, -.05, F[0]), (2.28, -.05, 24.3), (-2.28, -.05, 24.3), GRAN, lod=FAR)
    pictures(f, m - 1.72, m + 1.72, [(F[0], 23.2)], GL, use="lobby", y=-.2)
    # attic, storeys that stand back, base on the street side, hall at the north corner
    w = b.walls([(6.45, 22.5), (6.45, .25), (48.33, .25), (48.33, -3.0), (56.9, -3.0), (56.9, 15.4), (51.7, 15.4), (51.7, 22.5)], 55.6, 50.3, WHITE, name="attic from afar", tint=WT, collide=False, shadow=False, lod=FAR); [pictures(w[1], a - 6.45, c - 6.45, [(52.65, 54.55)], GL) for a, c in ((13.07, 16.0), (17.66, 20.65))]; [pictures(w[7], 50.25 - x, 53.15 - x, [(52.65, 54.4)], GL) for x in (13.45, 21.86, 26.5, 31.1, 35.8, 44.25)]
    w = b.walls([(6.4, .05), (48.33, .05)], 28.6, 25.0, FR, closed=False, name="terrace storey from afar", tint=FT, collide=False, shadow=False, lod=FAR); pictures(w[0], 4.5, 38.1, [(25.3, 28.4)], GB, use="lobby"); lid(b, [(10.72, .05), (10.72, -1.81), (48.33, -1.81), (48.33, .05)], ZU, WHITE, down=True, lod=FAR, tint=120)
    w = b.walls([(51.8, 24.2), (41.4, 24.2), (41.4, 25.35), (.62, 25.6), (.62, 8.75), (6.4, 8.75)], 28.95, 25.0, BRL, closed=False, name="third floor from afar", collide=False, shadow=False, lod=FAR); [pictures(w[i], .1, w[i].L - .1, [(25.4, 28.3)], GS, use="classroom") for i in (0, 2, 3)]; lid(b, [(-.55, 16.98), (41.12, 16.98), (41.12, 26.80), (-.55, 26.80)], 28.9, FR, down=True, lod=FAR, tint=60)
    w = b.walls([(51.8, 24.4), (41.5, 24.4), (41.5, 25.5), (5.72, 25.5), (5.72, 25.95), (-1.70, 25.95), (-3.03, 8.43), (-9.2, 5.35)], [25.2] * 4 + [26.2] * 3, GND, STONE, closed=False, name="base from afar", tint=ST, collide=False, shadow=False, lod=FAR); [w[i].zone(24.4, 40, FR, tint=FT) for i in (4, 5, 6)]; pictures(w[4], .3, 7.2, [(20.95, 24.45)], GS, use="lobby"); pictures(w[5], .1, w[5].L - .1, [(20.76, 24.45)], GS, use="lobby")
    with w[2].on() as p: [p.quad((41.5 - x - 1.45, -.03, 17.6), (41.5 - x + 1.45, -.03, 17.6), (41.5 - x + 1.45, -.03, 20.2), (41.5 - x - 1.45, -.03, 20.2), "louver", tint=70, lod=FAR) for x in (31.08, 26.5)]
    # inner sides of the parapets, in the planes of the walls
    for q, z0, z1, m, t in (([(48.33, -1.81), (10.72, -1.81), (10.72, .2)], 50.6, ZP, WHITE, WT), ([(6.4, 8.6), (.85, 8.6), (.85, 16.98)], 50.6, ZP, WHITE, WT), ([(41.12, 24.23), (51.8, 24.23), (51.8, 22.5)], 50.6, ZP, WHITE, WT), ([(55.15, -3.0), (55.15, -13.85)], 25.1, 26.0, STONE, ST), ([(-7.96, -7.10), (-5.35, 2.0)], 25.1, 26.15, WHITE, WT), ([(-9.2, 5.35), (-3.03, 8.43), (-1.70, 25.95), (5.72, 25.95)], 25.1, 26.2, FR, FT), ([LD, LB, LA], 25.1, 26.1, "concrete_smooth", 90)): b.walls(q, z1, z0, m, closed=False, name="inner side of a parapet from afar", tint=t, collide=False, shadow=False, lod=FAR)
    # hall, portal, link
    e = [A0] + [c + v for c in BAYS for v in (-HALF, HALF)] + [A1]; q = [(20.3, -13.4), *[hp(a, R + .1) for a in e], (56.25, -13.85), (55.15, -13.85), (55.15, -3.0)]; w = b.walls(q, 26.0, GND, STONE, closed=False, name="hall from afar", tint=ST, collide=False, shadow=False, lod=FAR)
    for f, u0, u1, z in ((w[2], .1, w[2].L - .1, 21.6), *[(w[2 + 2 * i], .1, w[2 + 2 * i].L - .1, ZS) for i in range(1, 5)], (w[len(w) - 1], 1.55, 7.65, ZS)):          # murals and timber behind the clear glass, a window above them that shines at night
        pictures(f, u0, u1, [(max(z, 21.55), ZH)], "glass_window", use="lobby"); m = (u0 + u1) / 2
        with f.on() as p: (p.quad((u0, -.08, z), (u1, -.08, z), (u1, -.08, 21.55), (u0, -.08, 21.55), BRZ, tint=0, lod=FAR) if z < 21 else None); p.quad((m - .16, -.2, z), (m + .16, -.2, z), (m + .16, -.2, ZH), (m - .16, -.2, ZH), FR, tint=FT, lod=FAR)
    P0, P1 = np.array([20.07, -17.66]), np.array([26.07, -18.68]); t = unit(P1 - P0); n = np.array([-t[1], t[0]]); T = lambda u, y: tuple(P0 + t * u + n * y); q = [T(-.89, 1.2), T(-.89, .2), T(6.51, .2), T(6.51, 1.2)]; w = b.walls(q, 21.25, GND, GRAN, closed=False, name="portal from afar", tint=70, collide=False, shadow=False, lod=FAR); lid(b, q, 21.24, "cast_stone_tan", lod=FAR)
    with w[1].on() as p: p.quad((1.25, -.12, 15.6), (6.16, -.12, 15.6), (6.16, -.12, 20.62), (1.25, -.12, 20.62), PINK, tint=PT, lod=FAR)
    pictures(w[1], 1.68, 5.70, [(F[0], 20.17)], "glass_window", use="lobby", y=-.35)
    up = [tuple(q) for q in shift([LA, LB, LD], -.45)]; w = b.walls(up, 26.1, 20.2, BRZ, closed=False, name="link from afar", tint=250, collide=False, shadow=False, lod=FAR); [pictures(f, .02, f.L - .02, [(20.95, 24.27)], GB, use="lobby") for f in w]; [b.quad((*a, 26.1), (*c, 26.1), (*e, 26.1), (*d, 26.1), "concrete_smooth", tint=90, lod=FAR) for a, c, d, e in zip(up, up[1:], (LA, LB), (LB, LD))]
    for f in w:
        with f.on() as p: enamel(p, .02, f.L - .02, 24.27, 25.07, -.12, GB, k=.52, lod=FAR)
    w = b.walls([(-6.65, -10.31), LB, (20.30, -13.75)], 20.3, GND, "concrete_smooth", closed=False, name="link, foot from afar", tint=170, collide=False, shadow=False, lod=FAR); [pictures(f, .05, f.L - .05, [(16.42, 20.2)], GB, use="lobby") for f in w]
    # roof terrace: paving, planted fields, dark evergreens, pavilion, canopy, white trellis
    arc = lambda r, n=9: [hp(a, r) for a in np.linspace(A0, A1, n)]; ring = [(-9.2, 5.35), (-5.35, 2.0), (-7.96, -7.1), (-9.4, -6.9), LA, LB, LD, (20.3, -13.4), *arc(R), (55.15, -13.85), (55.15, -3.0), (48.33, -3.0), (48.33, .05), (6.4, .05), (6.4, 8.75), (.62, 8.75), (.62, 25.6), (-1.7, 25.95), (-3.03, 8.43)]
    lid(b, ring, 25.15, "paver_pale", lod=FAR, tint=100); rim = lambda r, n=6: [hp(a, r) for a in np.linspace(-7.5, 18.2, n)]; soil = lambda q, k: mesa(b, q, lambda x, y: 25.6, GROUNDS[k][0], tint=GROUNDS[k][1], seed=GROUNDS[k][2], lod=FAR)
    soil([(26.6, -16.0), *rim(R - 2.3), (54.2, -3.1), (48.3, -1.9), (37.3, -1.9), (35.5, -7.2), (31.5, -11.2), (27.3, -14)], 1); soil([(26.6, -17.4), *rim(R - .9), *rim(R - 2.3)[::-1], (26.6, -16.0)], 4)                    # evergreen cover, dry grass along the edge; bushes and trees: terrace()
    soil([(-8.4, -7.0), (5.1, -9.2), (20.6, -10.8), (20.8, -6.5), (10.7, -6.4), (10.7, -.4), (-3.4, -.4)], 1); soil([(-9.0, -9.0), (4.9, -11.2), (20.4, -12.8), (20.6, -10.8), (5.1, -9.2), (-8.4, -7.0)], 4)
    b.walls(rect((11.35, -5.85, 21.75, -2.9)), 27.9, 25.0, WHITE, name="pavilion from afar", tint=WT, collide=False, shadow=False, lod=FAR); V = [(10.55, -6.2), (23.25, -6.2), (23.25, -1.75), (10.55, -1.75)]; b.quad(*[(*v, 28.0) for v in V], "metal_pewter", tint=255, lod=FAR); b.quad(*[(*v, 27.86) for v in V[::-1]], WHITE, tint=90, lod=FAR)
    V = [(23.3, -6.5), (34.9, -6.5), (34.9, -2.5), (23.3, -2.5)]; b.quad(*[(*v, 28.05) for v in V], M, tint=0, lod=FAR); b.quad(*[(*v, 28.03) for v in V[::-1]], M, tint=0, lod=FAR)
    A = arc(62.5, 10); I = arc(61.6, 10)
    for i in range(9): b.quad((*A[i], 27.34), (*A[i + 1], 27.34), (*A[i + 1], 27.72), (*A[i], 27.72), "paint_white", tint=80, lod=FAR); b.quad((*A[i], 27.72), (*A[i + 1], 27.72), (*I[i + 1], 27.72), (*I[i], 27.72), "paint_white", tint=80, lod=FAR)


def build():
    b = Airy("randall-rollins", "R. Randall Rollins Building", osm=["way/1118927410"], origin=(96.800, 714.2335), angle=-46.85, floors=F); b.thrift = "far"; b.dim = {GL: .55}
    w, o = body(b); roof(b, attic(b)); hall(b); portal(b); inside(b); link(b); street(b, w, o); corner(b, w, o); trellis(b); terrace(b); forecourt(b); seat_walls(b); raised_beds(b); north(b); far(b)
    b.foot_ok(4, "the openings of the hall go down to its floor, because four of them hold doors; a granite plinth .45 m high stands in all the others (photographs rsph/047, 048, 085). Inside, the glass of the stairs and of the gallery stands on steps", 33, -8, 28.5)
    b.foot_ok(7, "panels inside the hall, behind its glass: they stand on the floor of the hall, which lies higher than the ground of the campus under the house", 45.2, -5.4, 4)
    b.foot_ok(7, "end of the parapet between the two terraces: it stands on the roof of the link", -5.8, 29.4, 1.5)
    b.foot_ok(11, "level plaza right up to the glass of the hall (photographs rsph/047, 085)", 33, -14, 20)
    b.note("The precast seat wall on the west side of the plaza walk stands where the aerial of 2025 and photograph rsph/084 show it, good to .7 m; its shape comes from two photographs older than this house.")
    b.note("The raised beds before the hall and the link: walls, wide seats and tops from photographs rsph/047, 076, 084 and 085; guessed: the wall of the bed before the link towards the small paved court, its low edge before the portal.")
    b.note("Guessed: the slope at the east corner, the wall above the second storey on the south-east side near the link, the rooms behind the glass except the hall; on the roof the kind of the big machine in the open yard, the drains and the small pipes. No photograph shows solar panels.")
    return b


if __name__ == "__main__": build().save(budget=(58100, 8800, 1680), check="--check" in sys.argv)                  # with the allowance of the roof file: 60 000, 9 000, 1 800
