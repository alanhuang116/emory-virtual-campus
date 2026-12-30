"""Winship Cancer Institute of Emory University, 1365 Clifton Road, Building C (Stanley Beaman & Sears with NBBJ, July 2003). Way 112921497. A long cream house of five storeys to the north and six to the south
under a hipped roof of clay tile, a tower with a hipped cap over the entrance, a flat glass canopy before it, a projecting head at the east end and the glazed skyway from the clinic at the back.

Frame: x along the north front to the WEST, y into the house to the SOUTH, z height minus 280 m.
MEASURED: lidar of 2018 (planes of the roof 2 cm, plane and edge of the canopy glass 2 cm, terrace); photographs 003, 004, 005 and 009 of winshipcancer.emory.edu solved together with the front, the canopy and the
lidar (1.1 px), three aerials of June 2024 for the east and north side of the head, a construction plan and photographs of the garden (archinect.com) for the south side. Guesses are written down with b.note."""
import os, sys
sys.path.insert(0, os.environ.get("EMORY_KIT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from _winship_parts import *
from _winship_parts import _box
from _middle_parts import plain
from _winship_roofs import canopy_top, hip_house, tower_top, well
import _winship_parts as parts

TILE = parts.TILE = "roof_tile_wine"; TILET = parts.TILET = 255                # red-brown clay, very even in all aerials (roof_tile_red gets blotches of lichen on the north slope); mean of the slopes in the aerial of 2025, freed from haze: 138/83/79; photograph 004 in the sun: 136/65/59


def capped(r):
    """Ridge and hip tiles as in _winship_parts, a metre a piece; there the kit gives them only to the materials it lists."""
    L = r.lines()
    for a, c in L["ridge"] + L["hip"]: r._cap(a, c, r=.12, piece=1.15, seg=2)


WA, WB, WD = (plain(w, (0,)) for w in (WA, WB, WD)); TALL = plain(TALL, (1,), fields=True)      # simpler from more than 50 m
SLIM = plain(Window(.62, 6.80, Pair(1), div_z=[.88, 2.51, 3.40, 4.03, 4.81, 6.00], lights={(0, 0): Solid(WHITE), (0, 3): Solid(WHITE)}, frame=.05, mullion=.06, mat=WHITE, depth=.24, sill=parts.SILL, glass=parts.BLUE), (1,), fields=True)

XE, X2, XH, XW, YH, YN, YS = .55, -.05, 20.11, 87.72, -10.35, .60, 29.04          # wall lines: east (north of y = 1), east (south of it), west side of the head, west end; north side of the head, front, south side
TX0, TX1, TY0, TY1 = 49.39, 57.80, -2.80, 5.75                                    # the tower
EAVE, SOFF, TOP = 35.94, 35.08, 35.30                                             # tiles at the eave, soffit, top of the walls
B1, B2, BS = 22.88, 31.55, 18.52                                                  # lower edges of the belts: over the entrance storey, under the top storey, on the south side one storey lower
PIPES = [29.6, 39.2, 48.8, 58.4, 68.0, 77.6, 87.2]; HALF = 3.05                   # down pipes 9.6 m apart; three windows in every bay, at its middle and this far beside it
A, B, C, D = (32.82, 1.60), (28.55, 2.08), (24.19, 2.08), (19.85, 2.03)           # rows of windows: sill, height
JA, JB, JC, JD = 34.0, 29.95, 25.59, 21.23; JN, JS = (21.46, 18.62, 17.88, 15.77), (16.81, 13.35, 11.62)      # level joints of the storeys; of the entrance storey, north and south


def bays(xs): return [(a + c) / 2 + d for a, c in zip(xs[:-1], xs[1:]) for d in (-HALF, 0, HALF)]


def house(b):
    ring = [(XE, YH), (XH, YH), (XH, YN), (XW, YN), (XW, YS), (X2, YS), (X2, 1.0), (XE, 1.0)]
    n = b.walls([ring[7], *ring[:4], (XW, 1.47)], TOP, (12.3, 13.0, 13.4, 13.2, 13.0), CREAM, closed=False, name="north side", tint=LIGHT)      # round both corners, so that the belts are mitred there
    s = b.walls([(XW, 1.47), *ring[4:]], TOP, (8.2, 8.4, 9.9, 12.0), CREAM, closed=False, name="rear", thrift=True, tint=LIGHT)
    b.shadow(*prism_mesh(ring, 9.0, 35.6))
    E1, N1, W1, F, W0 = n; W, S, E2, _ = s; W0.zone(12, B1, BASE, BASET); return ring, n, s, F, N1, W1, S, W, E1, E2


def north(b, n, F, N1, W1):
    """The front, the west side of the projecting head and its north side."""
    u = lambda x: F.u_of(x, YN); xs = [x for x in bays([20.0, *PIPES]) if not TX0 - 1 < x < TX1 + 1]; tower = (u(TX0), u(TX1))
    for z, h, op, use in ((A[0], A[1], WA, "office"), (B[0], B[1], WB, "lab"), (C[0], C[1], WB, "lab")): F.row(op, z, [u(x) for x in xs], use=use)
    F.row(WD, D[0], [u(x) for x in xs[-3:]], use="office")
    F.zone(12, B1, BASE, BASET); W1.zone(12, B1, BASE, BASET); N1.zone(12, B1, BASE, BASET)
    n.band(B1, BELT1, TRIM, gaps=[(F, *tower)], tint=TRIML); n.band(B2, BELT2, TRIM, gaps=[(F, *tower)], tint=TRIML)
    # the west side of the head and the bays of the front: glass from floor to floor in white frames
    v = lambda y: W1.u_of(XH, y); ys = (-8.05, -5.00, -1.95)
    for z, op in ((A[0], WA), (B[0], WB), (C[0], WB)): W1.row(op, z, [v(y) for y in ys], use="lab")
    storefront(W1, v(-5.0))
    for x in (34.4, 44.0): storefront(F, u(x), plain=x > 40)
    storefront(F, u(63.2)); storefront(F, u(72.8), door=True); storefront(F, u(24.8))
    service(b, F, u(80.0))
    # joints between the panels
    PANELS = ((26.27, 28.42), (30.63, B2), (B2 + .52, 32.69))                           # between window and window on every axis
    levels(F, (JC, JB, JA), [tower], lod=MID); faint(F, (24.07, 27.20, 28.42), [tower]); axes(F, [u(x) for x in xs], PANELS)
    levels(F, JN, [(u(x) - 3.62, u(x) + 3.62) for x in (24.8, 34.4, 44.0, 63.2, 72.8)] + [tower])
    levels(W1, (JC, JB, JA)); faint(W1, (24.07, 27.20, 28.42)); axes(W1, [v(y) for y in ys], PANELS); levels(W1, JN, [(v(-5.0) - 3.62, v(-5.0) + 3.62)])
    for x in PIPES: leader(F, u(x if x < 87 else 87.38), 14.8, -1.42 - YN)
    leader(W1, v(-9.72), 14.8, -2.06)
    head_north(b, n, N1)


def head_north(b, n, f):
    """North side of the head, known from the air only: single windows at the sides, between them a pair of tall ones over a box that stands half a metre out (photograph 004)."""
    u = lambda x: f.u_of(x, YH)
    for x in (3.4, 17.0):
        for z, op in ((A[0], WA), (B[0], WB), (C[0], WB)): f.put(op, u(x), z)
        f.put(WD, u(x), D[0])
    f.put(Window(3.5, 5.75, Pair(1), div_x=[-.62, .62], div_z=[2.05, 2.55, 4.6], frame=.06, mullion=.11, mat=WHITE, depth=.22, glass=BLUE, sill=dict(h=.13, out=.06, ext=.15, mat=TRIM), use="stair"), u(10.15), 28.62)
    levels(f, (JB, JA)); levels(f, (JC, *JN), [(u(6.2), u(14.3))]); axes(f, [u(3.4), u(17.0)], ((26.27, 28.42), (30.63, B2), (B2 + .52, 32.69)))
    BX, BY = 14.3, YH - .52; p = b.walls([(6.2, YH), (6.2, BY), (BX, BY), (BX, YH)], 28.25, 13.6, CREAM, closed=False, name="box on the head", tint=LIGHT); q = p[1]; p.zone(12, B1, BASE, BASET); p.band(B1, BELT1, TRIM, tint=TRIML); p.band(28.0, CAP, TRIM, tint=TRIML)
    b.quad((6.2, BY, 28.26), (BX, BY, 28.26), (BX, YH, 28.26), (6.2, YH, 28.26), TRIM)
    for x in (9.05, 11.25):
        q.put(WB, q.u_of(x, BY), C[0]); q.put(Window(1.12, 3.1, Pair(2), div_z=[2.1], frame=.05, mullion=.055, mat=WHITE, depth=.24, glass=BLUE, sill=SILL, use="lobby"), q.u_of(x, BY), 18.05)
    levels(q, (JC, *JN))
    leader(f, u(1.35), 13.7, -2.06); leader(f, u(18.95), 14.7, -2.06)


def rear(b, s, S, W, E1, E2):
    """South side: nine bays, one tall window of two storeys under every axis. East and west end."""
    u = lambda x: S.u_of(x, YS); P = [.8 + 9.6 * i for i in range(10)]; xs = bays(P)
    link = lambda x: 56 < x < 65
    for z, op in ((A[0], WA), (B[0], WB), (C[0], WB)): S.row(op, z, [u(x) for x in xs], use="lab")
    S.row(WD, D[0], [u(x) for x in xs], use="lab"); S.row(TALL, 10.83, [u(x) for x in xs if not link(x)], use="office")
    S.zone(8, BS, BASE, BASET); W.zone(8, BS, BASE, BASET); E2.zone(8, BS, BASE, BASET); E1.zone(8, B1, BASE, BASET)
    s.band(BS, BELT1, TRIM, sides=[S, W, E2], gaps=[(W, 0, 18.88)], tint=TRIML); s.band(B2, BELT2, TRIM, tint=TRIML)
    levels(S, (JD, JC, JB, JA)); axes(S, [u(x) for x in xs], ((26.27, 28.42), (30.63, B2)))
    levels(S, JS, [(u(63.9), u(59.0))])
    for x in P[:-1]: leader(S, u(x if x > 1 else 1.1), 10.6, -2.0, low=True)
    leader(S, u(87.3), 9.3, -2.0, low=True)
    # east end: photographs from the air show the upper storeys, the lower ones stand behind trees
    v = lambda y: E1.u_of(XE, y); y3 = (-2.2, -5.25, -8.3)
    for z, op in ((A[0], WA), (B[0], WB), (C[0], WB), (D[0], WD)): E1.row(op, z, [v(y) for y in y3], use="office")
    levels(E1, (JC, JB, JA, *JN)); leader(E1, v(.55), 12.9, -1.9); leader(E1, v(-9.75), 13.4, -1.9)
    v = lambda y: E2.u_of(X2, y)
    for z, op in ((A[0], WA), (B[0], WB), (C[0], WB)): E2.put(op, v(3.3), z)
    E2.put(WB, v(21.5), B[0]); E2.put(WB, v(21.5), C[0]); E2.put(WD, v(27.2), D[0]); E2.put(WB, v(27.2), 14.6)
    E2.put(Window(3.3, 5.75, Pair(1), div_x=[-.55, .55], div_z=[2.05, 2.55, 4.6], frame=.06, mullion=.11, mat=WHITE, depth=.22, glass=BLUE, sill=dict(h=.13, out=.06, ext=.15, mat=TRIM), use="stair"), v(14.85), 28.62)
    levels(E2, (JD, JC, JB, JA, *JS)); axes(E2, [v(y) for y in (3.3, 21.5)], ((26.27, 28.42), (30.63, B2)))
    for y in (10.6, 20.2, 28.6): leader(E2, v(y), 12.2 if y < 25 else 11.6, -1.9, low=True)
    # west end: the aerial of October 2025 leans enough to show this wall between the eaves and the yard with the cooling towers. Two windows in the first two bays, one behind the yard, the rest is blank (+-.3 m), below the
    # belt white panels like those of the south side. The top row hides under the eaves and repeats the one below it, so does the single window over the belt.
    v = lambda y: W.u_of(XW, y); ys = [v(y) for y in (20.95, 14.8, 11.75, 5.75, 2.7)]
    for z, op in ((A[0], WA), (B[0], WB), (C[0], WB)): W.row(op, z, ys, use="lab")
    W.put(WD, ys[0], D[0]); W.put(TALL, v(23.2), 10.83); W.put(SLIM, v(24.95), 10.83)
    levels(W, (JC, JB, JA)); axes(W, ys, ((26.27, 28.42), (30.63, B2)))
    for y in (9.9, 19.6, 28.6): leader(W, v(y), 19.8 if y < 20 else 9.2, -2.0, low=True)


def tower(b):
    """The tower: a window of three storeys, a smaller one that breaks through the coping, a hipped cap on posts over an open slit. Heights at the top: photograph 004, planes and edges of the cap: lidar."""
    co, sl = 41.87, 44.16                                                                                                                                     # foot of the coping, soffit of the cap
    w = b.walls([(TX0, TY0), (TX1, TY0), (TX1, TY1), (TX0, TY1)], co + .63, (12.9, 12.9, 34, 12.9), CREAM, name="tower", tint=LIGHT); f, r, k, l = w; m = f.L / 2; X = TX0 + m; w.zone(12, B1, BASE, BASET)
    thick = lambda zs, h: lambda p: [p.box(-.19, .19, .52, .70, 0, h, WHITE, skip="BTD", bevel=0, lod=MID)] + [p.box(-1.46, 1.46, .53, .70, z - .17, z + .17, WHITE, skip="BLR", bevel=0, lod=MID) for z in zs]; tall = dict(div_x=[-.76, 0, .76], frame=.07, mullion=.07, mat=WHITE, depth=.62, glass=BLUE)
    f.put(Window(2.92, 12.12, Pair(1), div_z=[1.33, 2.08, 3.02, 5.58, 6.40, 7.31, 9.32, 10.29, 11.19], reveal=CREAM, use="stair", extra=thick((2.08, 6.40, 10.29), 12.12), **tall), m, B1 + .62)
    f.put(Window(2.92, 3.20, Pair(1), div_z=[.98, 1.70, 2.45, 3.14], reveal=CREAM, sill=dict(h=.45, out=.08, ext=.02, mat=TRIM), use="stair", **{**tall, "depth": .55}), m, co + .60 - 3.22)
    b.box(X - 1.46, X + 1.46, TY0 + .50, TY0 + .56, 43.40, 43.47, WHITE, skip="B", bevel=0, lod=FINE)                                                         # its uppermost lights stand in the slit under the cap
    for x, w2 in ((-.76, .035), (0, .06), (.76, .035), (-1.42, .04), (1.42, .04)): b.box(X + x - w2, X + x + w2, TY0 + .50, TY0 + .56, co + .58, 43.40, WHITE, skip="BD", bevel=0, lod=FINE)
    n = f.recess(Opening(2.92, 21.98 - 14.3, depth=.18, reveal=BASE), m, 14.3, mat=BASE); n.zone(12, 30, BASE, BASET)                                              # the window at the foot stands with its sill in a shallow niche
    n.put(Window(2.90, 4.88, Pair(1), div_z=[.79, 2.91, 4.28], sill=dict(h=.17, out=.05, ext=0, mat=TRIM), use="lobby", extra=lambda p: [p.box(-.19, .19, .34, .52, 0, 4.88, WHITE, skip="BTD", bevel=0, lod=MID), p.box(-1.45, 1.45, .35, .52, 4.11, 4.45, WHITE, skip="BLR", bevel=0, lod=MID)], **{**tall, "depth": .44}), n.L / 2, 17.08)
    cope = Profile().by(.12).by(0, .57).to(0, .60); w.band(B1, BELT1, TRIM, tint=TRIML); w.band(co, cope, CREAM, gaps=[(f, m - 1.46, m + 1.46)], tint=LIGHT, sides=[f, r, l]); w.band(co, cope, CREAM, tint=LIGHT, sides=[k])
    JT = (JC, JB, 33.95, 37.60); low = (JN[0], *JN[2:]); levels(f, JT, [(m - 1.46, m + 1.46)], lod=MID); levels(f, low, [(m - 1.46, m + 1.46)]); axes(f, (m - 3.45, m + 3.45), ((B1 + .62, co),))
    for g in (r, l): levels(g, JT, [(4.0, g.L)] if g is r else [(0, g.L - 4.0)]); levels(g, low, [(3.5, g.L)] if g is r else [(0, g.L - 3.5)])
    for g, q in ((r, 1.9), (l, l.L - 1.9)): axes(g, (q,), ((B1 + .62, co),))
    # the open slit under the cap: a dark room set back behind the posts, which stand .18 m inside the walls
    d = .62; b.walls([(TX0 + d, TY0 + d), (TX1 - d, TY0 + d), (TX1 - d, TY1 - d), (TX0 + d, TY1 - d)], sl + .1, co + .4, "shadow_void", name="slit of the tower", shadow=False, collide=False)
    zt = co + .60; b.poly([(TX0, TY0, zt), (TX1, TY0, zt), (TX1, TY1, zt), (TX0, TY1, zt)], TRIM, lod=MID); e = .18; post = lambda x0, x1, y0, y1, lod: b.box(x0, x1, y0, y1, zt - .02, sl + .04, CREAM, skip="TD", tint=LIGHT, bevel=0, lod=lod)
    for x in (TX0 + e, TX1 - e - .94):
        for y in (TY0 + e, TY1 - e - .76): post(x, x + .94, y, y + .76, ALL)
    for x in (X - 2.155, X + 1.705):
        for y in (TY0 + e, TY1 - e - .44): post(x, x + .45, y, y + .44, MID)
    for y in (-1.10, .43, 1.96, 3.49):
        for x in (TX0 + e, TX1 - e - .44): post(x, x + .44, y, y + .40, MID)
    ring = [(47.28, -4.87), (59.89, -4.87), (59.89, 7.82), (47.28, 7.82)]; t = b.roof(ring, z=45.02, pitch=34.4, to=48.5, mat=TILE, deck="roof_membrane", name="cap of the tower", tiles=False, caps=False, tint=TILET); capped(t)
    eaves(b, ring, [], sl, 44.72, 45.02, _box(TX0 + .55, TY0 + .55, TX1 - .55, TY1 - .55), [("x", 49.55, 58.0, 1.60), ("y", -3.2, 7.0, 1.60)]); tower_top(b)


def notch(side, v, w=.30):
    """Plan of the slot in the eaves over a down pipe: n front, N north side of the head, w its west side, s south side, e east end, W west end."""
    return {"n": (v - w, YN + .02, v + w, YN - 4), "N": (v - w, YH + .02, v + w, YH - 4), "w": (XH - .02, v - w, XH + 4, v + w), "s": (v - w, YS - .02, v + w, YS + 4), "e": ((XE if v < 1 else X2) + .02, v - w, -4, v + w), "W": (XW - .02, v - w, XW + 4, v + w)}[side]


def roof(b, walls):
    ring = [(-1.28, -12.38), (22.14, -12.38), (22.14, -1.45), (89.75, -1.45), (89.75, 31.07), (-1.88, 31.07), (-1.88, .95), (-1.28, .95)]
    r = b.roof(ring, z=EAVE, pitch=33.65, to=44.1, mat=TILE, holes=[[(10.3, 10.75), (77.5, 10.75), (77.5, 18.87), (10.3, 18.87)]], name="main roof", tiles=False, caps=False, tint=TILET); capped(r)
    slots = [notch("n", x) for x in (*PIPES[:-1], 87.38)] + [notch("w", -9.72)] + [notch("N", x) for x in (1.35, 18.95)] + [notch("s", x) for x in (1.1, *[.8 + 9.6 * i for i in range(1, 9)], 87.3)] + [notch("e", y) for y in (-9.75, .55, 10.6, 20.2, 28.6)] + [notch("W", y) for y in (9.9, 19.6, 28.6)]
    eaves(b, ring, slots, SOFF, 35.64, EAVE, Polygon(walls), [("x", .8, 89.0, 1.6), ("y", -11.2, 30.5, 1.6)]); return r


def remarks(b):
    """Main door, the landing that the model paves, what photographs excuse, what is guessed."""
    b.entrance = (44.0, -1.62); b.paving.append(np.round(b.campus(np.array([(64.0, 40.3), (68.9, 40.3), (68.9, 45.1), (64.0, 45.1)])), 2).tolist()); b.paving.append(np.round(b.campus(np.array([(66.85, 32.6), (68.6, 32.6), (68.6, 40.3), (66.85, 40.3)])), 2).tolist())     # and the walk that climbs to it beside the garden wall
    b.foot_ok(4, "photographs 004 and 005: the glass of the entrance storey stands on a white foot panel directly on the brick terrace", 45, -2, 40)
    b.foot_ok(8, "photographs 003 to 005: the grey-brown storey runs down to the paving without a plinth")
    b.foot_ok(11, "photographs 003 to 005 and lidar: doors and terrace are level at 14.84; the drawn ground is up to 0.9 m too low there (winship_terrain.json)", 58, -1, 20)
    b.foot_ok(12, "photographs 003 to 005: a brick terrace reaches from the front to the drive (winship_terrain.json)", 58, -1, 20)
    b.foot_ok(12, "aerials and lidar: a landing with the stair into the healing garden before it (winship-garden)", 64, 43, 5)
    for t in ("the west end is in no photograph from the ground: two rows of its windows and the belt were read off the aerial of October 2025 that leans to the east, the top row repeats them; doors, louvres and fronts of the low house under the cooling towers are a guess, its outline, heights and the three fans are measured.",
              "the lower storeys of the east end stand behind trees in every picture: windows there repeat those above.",
              "the north side of the projecting head is known from the air only: rows and the box are measured there, bars of the tall windows are a guess.",
              "the passage under the skyway: west side after photographs 010 and 011, east side as a mirror of it; glass front and porch of beams at the garden (since about 2013) are known from lidar and aerials only.",
              "the head of the window at the foot of the tower is hidden by the glass canopy in all photographs.",
              "the glass door in the south end of the low link, toward the covered walk to the clinic, is guessed; the healing garden with its stair is a model of its own (winship-garden).",
              "the inside of the low link (one walks through it to the garden): both sliding doors, floor, ceiling, lamps, skirting and the closed doors to the institute are a plain guess, no photograph shows it.",
              "a small flat roof beside the skyway (x 55.9 to 58.5, y 29 to 31.7, top 14.9) is only in the lidar and is left out.",
              "roof: floors, kerbs, ledges and the outlines and heights of the machines in the well come from the lidar of 2018 and the aerial photographs of 2024 and 2025; what each machine is, its doors, louvres and pipes are guessed (tools/buildings/roofs/winship.json).",
              "the logo and the smallest line of the blue sign are left out."): b.note("Winship Cancer Institute: " + t)


def build():
    b = Airy("winship", "Winship Cancer Institute of Emory University", osm=["way/112921497"], origin=(493.95, 236.94), angle=-177.6, floors=(10.24, 14.60, 18.96, 23.32, 27.68, 32.04)); b.thrift = "far"; b.airy = (29.0, 59.3, -9.3, -.3, 18.9, 20.5); b.room = (58.5, 63.8, 29.2, 46.0, 10.7, 13.75)
    ring, n, s, F, N1, W1, S, W, E1, E2 = house(b); north(b, n, F, N1, W1); rear(b, s, S, W, E1, E2); tower(b); r = roof(b, ring); canopy(b, TX0, TX1, TY0); canopy_top(b, TX0, TX1, TY0); vestibule(b, YN); forecourt(b); sign(b); screens(b); skyway(b, YS); passage(b, YS); well(b); hip_house(b); annex(b, XW); remarks(b)
    return b


if __name__ == "__main__":
    b = build()
    if "--hold" in sys.argv: b.slug = "_dev-" + b.slug
    b.save(budget=(60000, 9000, 1800), check="--check" in sys.argv)
