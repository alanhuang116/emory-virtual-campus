"""Health Sciences Research Building I (ZGF with Stanley Beaman & Sears, 2013) with the Brumley Bridge across Haygood Drive.

Measured on sixteen photographs that were solved together and tied to the lidar of 2018 (tools/buildings/poses/hsrb-1.json, 0.1 to 2 px).
The design grid came out of the photographs: storeys of 14'-0", marble courses of 2'-0", window axes of 10'-6" in the east wing and 25'-0" in the west wing.
Frame: the same as that of HSRB II next door; x runs along Haygood Drive to the south-east, y away from it to the north-east, z = elevation - 280."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit.mesh import box_mesh, prism_mesh
from _hsrb_parts import *
from _hsrb_roofs import *
import _hsrb_yard as service

S, MN = 4.2672, 3.20                                        # storey; window axes of the east wing
L1 = 20.80; L2, L3, L4 = (L1 + S * i for i in range(1, 4))
JOINT = 25.70 - 7 * H                                       # a bed joint of the marble
TOP, FOOT, BELT = JOINT + 21 * H, 21.30, JOINT + 4 * H      # upper edge of the marble, lower edge, string course over the ground floor
SOFE, SOFW = 36.80, 36.95                                   # soffit at the wall, east and west wing
REACH, LIFT = 2.47, .11
GLASS, FIN, STONE, PINK = "glass_petrol", "metal_taupe", "cast_stone_rose", "marble_blush"
DUSK, PEACH = 70, ("marble_peach", "marble_peach", "marble_blush")   # tone of the granite foot; the stone round the main entrance is more yellow than that of the café

# ---- plan ------------------------------------------------------------------------------------------------------------------------------------------------------
WX0, WX1, WY0, WY1 = 20.51, 34.80, -7.89, 31.21             # west wing
TX0, TX1, TY0, TY1 = 34.28, 38.91, -7.56, .40               # stair tower at the bridge, closed but for one slot
KY0, KY1 = 23.02, 27.00                                     # glazed link
SX0, SX1, SY0, SY1 = 46.19, 53.82, 18.26, 28.14             # stair tower in the corner of the court
EWN, EWS, ES, EEM, EEN = 49.90, 53.82, -7.91, 81.81, 77.85  # east wing: west walls north and south, south front, east walls
NW_, NN, NE_ = 53.53, 87.85, 74.30                          # its north end
YN = 82.97
GX0, GX1 = 57.79, 71.10                                     # glazed stair hall in the south front
PX0, PX1, PY0, PY1 = 57.08, 70.89, 80.0, 89.47              # box of taupe metal over the north end
AX = [29.77 + MN * k for k in range(-11, 18)]               # window axes


# ---- openings --------------------------------------------------------------------------------------------------------------------------------------------------
FRAME = "paint_bluegrey"                                    # window frames: pale grey metal, in the shade as light as the marble, in the sun half as light
_w = dict(frame=.07, mullion=.06, mat=FRAME, glass=GLASS, depth=.25, reveal="marble_white")
SINGLE = Window(1.46, 4 * H, Fixed(stile=0), div_z=[1.93], **_w)
SMALL = Window(1.46, 1.98, Fixed(stile=0), **_w)
LOW, HIGH = (Window(2.08, h, Fixed(stile=0), div_z=d, lod2=False, **_w) for h, d in ((3.20, [2.02, 2.50]), (3.11, [.62, 2.60])))
LOWP, HIGHP = (Window(2.25, h, Fixed(stile=0), div_z=d, lod2=False, **{**_w, "reveal": PINK, "depth": .30}) for h, d in ((3.20, [2.02, 2.50]), (3.11, [.62, 2.60])))
G0, GH = 21.43, 2.24                                        # windows of the ground floor
WIDE = Window(2.25, GH, Fixed(stile=0), div_z=[1.67], **{**_w, "glass": "glass_curtain"})
BAND = Window(5.44, GH, Fixed(stile=0), div_x=[-2.0, -.41, .41, 2.0], div_z=[1.67], **{**_w, "glass": "glass_curtain"})
SLIM = Window(1.50, GH, Fixed(stile=0), div_z=[1.67], **_w)
TALL = Window(1.50, 2.95, Fixed(stile=0), div_z=[2.45], **_w)
STEEL = Leaf("p", ())


def frac(vals, a, h): return [(v - a) / h for v in vals]


def marble_run(b, path, z1=TOP, z0=FOOT, *, flat="far", foot=False, closed=False):
    """The white walls twice, as next door: near ones in calm marble with single grey blocks on it, and for the middle distance a run in the livelier stone. foot: the wall goes into the ground, its lowest part in rose stone"""
    for lod, mat in ((FINE, "marble_ashlar"), (COARSE, "marble_ashlar")):
        w = b.walls(path, z1, None if foot else z0, mat, uvk=UVK, uv0=(0, -JOINT), tint=200 if lod == FINE else 192, closed=closed, below=.6 if foot else 0, shadow=False, collide=lod == FINE, lod=lod, thrift=flat); w.near = lod == FINE
        if foot: w.zone(-9, FOOT, STONE, tint=DUSK)
        yield w


def look(f, op, u, z, k=0, lit=None, at=None):
    """Sets a window with a room behind it, storey k. lit: lamps on after dusk, None = in most of them (photograph bg1); at: the middle of the room, if two windows look into it"""
    at = u if at is None else at; lit = random.Random(f"{f.run.sides[0].a.round(1)} {f.i} {k} {at:.1f}").random() < .85 if lit is None else lit
    f.put(plain(op, across=() if len(op.div_x) else (0,) if len(op.div_z) else (), upright=(1, 2) if len(op.div_x) else ()), u, z, **behind(lit and (2 if op.glass == "glass_curtain" else 1), at / MN + 3 * f.i, k))


def smooth(f, u0, u1, z0, z1, mat="marble_white", y=-.006, lod=MID, tint=None):
    with f.on(0, 0, y) as p: p.poly([(u0, 0, z0), (u1, 0, z0), (u1, 0, z1), (u0, 0, z1)], mat, lod=lod, tint=tint)


def ledge(f, u0, u1, z, h=.09, out=.05, mat="marble_white"):
    with f.on(0, 0) as p: p.box(u0, u1, -out, 0, z - h, z, mat, skip="B" if z < 25 else "BLRTD", bevel=0, lod=FINE, tint=DUSK if mat == STONE else None)      # high up one only sees its front


def pair(f, u, pink=False, rows=(0, 1)):
    """Two lights in two storeys with a smooth pier and strip between them"""
    w, e = (1.125 + .225, 2.475) if pink else (1.265, 2.305); mat = PINK if pink else "marble_white"
    for k, z, W_ in ((0, 25.70, LOWP if pink else LOW), (1, 29.30, HIGHP if pink else HIGH)):
        if k in rows: [look(f, W_, u + s * w, z, k + 1, at=u) for s in (-1, 1)]
    if f.run.near or f.run.levels == COARSE:
        smooth(f, u - .225, u + .225, 25.70, 32.41, mat); [smooth(f, u + a, u + c, 28.90, 29.30, mat, lod=FINE) for a, c in ((-e, -.225), (.225, e))]
        if pink:
            if f.run.near:
                with f.on(0, 0, -.012) as p: slabs(p, [(u - .225, u + .225, z, z + 1.12) for z in np.linspace(25.70, 32.41 - 1.118, 6)] + [(u + s * (.225 + (e - .225) * (i + .5) / 2) - (e - .225) / 4, u + s * (.225 + (e - .225) * (i + .5) / 2) + (e - .225) / 4, 28.90, 29.30) for s in (-1, 1) for i in (0, 1)], int(u * 10), back=None, gap=.008, mats=PEACH)
            for a, c, g, h in ((-e - .1, -e, 25.60, 32.55), (e, e + .1, 25.60, 32.55), (-e, e, 32.41, 32.55), (-e, e, 25.60, 25.70)): smooth(f, u + a, u + c, g, h, mat, lod=FINE)
    ledge(f, u - e, u + e, 25.70, mat=mat)
    if not f.run.near:
        with f.on(0, 0) as p, p.at(floor=L2, **behind(1, u / MN + 3 * f.i, 1)) as g: g.quad((u - e, -.10, 25.70), (u + e, -.10, 25.70), (u + e, -.10, 32.41), (u - e, -.10, 32.41), GLASS, lod=FAR)


def singles(f, us, rows=(25.70, 29.97), lit=None):
    for k, z in enumerate(rows): [(look(f, SINGLE, u, z, k + 1, lit), ledge(f, u - .75, u + .75, z)) for u in us]


def ground_row(f, items, lit=None):
    """Windows of the ground floor: (centre, type)"""
    for u, W_ in items: look(f, W_, u, G0, 0, lit); ledge(f, u - W_.w / 2 - .02, u + W_.w / 2 + .02, G0, .22, .035)


def belt(b, path, z=BELT):
    """The thin projecting course over the ground floor"""
    ribbon(b, path, (.035, z - .19), (.035, z), "marble_white", lod=MID); ribbon(b, path, (.035, z), (0, z + .01), "marble_white", lod=FINE); ribbon(b, path, (0, z - .19), (.035, z - .19), "marble_white", lod=FINE)
    q = off(path, .035); [b.quad((*(c if k else a), z - .19), (*(a if k else c), z - .19), (*(a if k else c), z), (*(c if k else a), z), "marble_white", lod=FINE) for k, (a, c) in enumerate(((path[0], q[0]), (path[-1], q[-1])))]


# ---- the storey under the roof ---------------------------------------------------------------------------------------------------------------------------------
def crown(b, path, axes, z1, *, bars=.725, piers=(), back=.55, cut=(None, None), ends=(1, 1), dark=()):
    """Glass behind the edge of the marble, deep dark fins on the axes with a narrow light on either side; piers = (length along the path, width): of white marble instead. ends: a cheek of marble closes the recess where the path begins and ends;
    dark: numbers of the sides without light after dusk"""
    q = off(path, -back, cut=cut); w = b.walls(q, z1 + .02, TOP - .02, FIN, closed=False, below=0, shadow=False, collide=False, thrift=True, lod=MID); h = z1 - .05 - TOP - .04; P0 = [path_at(path, u) for u in [*axes, *[u for u, _ in piers]]]
    for f in w:
        if f.L < 1.2: continue
        us = [f.u_of(*p) for p, _ in P0 if abs((p - f.a) @ f.out - back) < .35]; cols = [(u - .06) / (f.L - .12) for u in sorted(round(u + s, 3) for u in us for s in (-bars, bars) if .3 < u + s < f.L - .3)] or max(1, round(f.L / 1.6))
        glazing(f, Calm(f.L - .12, h, cols=cols, rows=[(36.10 - TOP - .04) / h], cap=(.05, .06), mat=FIN, glass=GLASS, depth=.04, use="office" if f.i in dark else "lobby"), f.L / 2, TOP + .04, room=behind(0, 0)["room"] if f.i in dark else None)
    ribbon(b, path, (0, TOP), (-back - .02, TOP), FIN, cut=cut, tint=90, lod=MID); ribbon(b, path, (-back - .02, z1), (0, z1 + .02), FIN, cut=cut, tint=110, lod=MID)
    for on, k in zip(ends, (0, -1)):
        if on: a, c = (path[0], q[0]) if k == 0 else (q[-1], path[-1]); b.quad((*a, TOP - .02), (*c, TOP - .02), (*c, z1 + .02), (*a, z1 + .02), "marble_ashlar", lod=MID, tint=150)
    fins_far(b, path, axes, TOP, z1, .06, back, .30, FIN, 60)
    for u in axes:
        p, n = path_at(path, u); free = min(np.hypot(*(np.array(path, float) - p).T)) < .6                    # a fin on a corner stands before the glass of the other side: it needs its back
        with b.at(*p, 0, rot=math.degrees(math.atan2(n[1], n[0])) + 90, lod=FINE) as g: g.box(-.15, .15, .06, back, TOP, z1, FIN, skip="TD" if free else "BTD", tint=60)
    for u, wd in piers:
        p, n = path_at(path, u)
        with b.at(*p, 0, rot=math.degrees(math.atan2(n[1], n[0])) + 90, lod=ALL) as g: g.box(-wd / 2, wd / 2, .03, back, TOP, z1, "marble_white", skip="BTD", bevel=0, lod=MID); g.quad((-wd / 2, .03, TOP), (wd / 2, .03, TOP), (wd / 2, .03, z1), (-wd / 2, .03, z1), "marble_white", lod=FAR)


def west_wing(b):
    # --- east wall (its windows go down below the marble), then north, west and south
    e = [(WX1, TY1), (WX1, WY1)]; c3 = (4.10, 11.72, 19.35)
    for w in marble_run(b, e, foot=True, flat=True):
        f = w[0]
        for y in c3:
            pair(f, y - TY1)
            for s in (-1.53, 1.53): look(f, TALL, y + s - TY1, 20.75, at=y - TY1); ledge(f, y + s - TY1 - .78, y + s - TY1 + .78, 20.75, .2, .05, STONE)
        if w.near: patch(f, FOOT, TOP, JOINT, 3, share=SHARE, u1=KY0 - TY1); patch(f, FOOT, TOP, JOINT, 4, share=SHARE, u0=KY1 - TY1)
    q = [(WX1, WY1), (WX0, WY1), (WX0, WY0), (24.30, WY0)]
    for w in marble_run(b, q):
        n, f, s = w[0], w[1], w[2]
        for x in (31.1, 24.2): pair(n, WX1 - x)
        for y in (19.35, 11.72, 4.10, -3.55): pair(f, WY1 - y)
        ground_row(f, [(WY1 - y + d, SLIM) for y in (19.35, 11.72, 4.10, -3.55) for d in (-1.52, 1.52)])
        if w.near: patch(n, 25.7, TOP, JOINT, 5, share=SHARE); patch(f, FOOT, TOP, JOINT, 6, share=SHARE); patch(s, FOOT, TOP, JOINT, 7, share=SHARE)
    belt(b, q[1:]); base = b.walls(q[1:], FOOT, None, STONE, closed=False, tint=DUSK, shadow=False)
    base[1].put(Door(1.95, 2.02, leaves=2, leaf=STEEL, mat="paint_white", kind="service", depth=.12), 22.37 - WX0, 17.95)
    ye = [4.10 + 3.81 * k for k in range(0, 5)] + [27.0]; yw = [27.0, 23.17, 19.35, 15.53, 11.72, 7.91, 4.10, .29, -3.55]; n = WY1 - TY1
    crown(b, [*e, *q[1:]], [y - TY1 for y in ye] + [n + WX1 - x for x in (31.1, 27.65, 24.2)] + [n + WX1 - WX0 + WY1 - y for y in yw], SOFW, bars=.95)


SHARE = .33
TONE1 = [("marble_ashlar_calm", 235), ("marble_grey", 150), ("marble_ashlar_calm", 225), ("marble_grey", 225), ("marble_ashlar_calm", 250), ("marble_grey", 125)]
_patch = patch


def patch(f, z0, z1, base, seed=1, **k):
    """Above the second storey there are half as many grey stones: nobody stands near to them"""
    k = {"tones": TONE1, "short": .6, **k}; zm = JOINT + 14 * H
    if z0 < zm < z1 - 1: _patch(f, z0, zm, base, seed, **k); k["share"] = k.get("share", .5) * .5; z0 = zm; seed += 500
    _patch(f, z0, z1, base, seed, **k)




def east_wing(b):
    # --- west side, north part, with the short return at its north end
    A = [(NW_, YN), (EWN, YN), (EWN, SY1)]; y0 = YN
    for w in marble_run(b, A):
        r, f = w[0], w[1]; singles(f, [y0 - y for y in AX if 29 < y < 82 and min(abs(y - c) for c in (72.97, 47.37)) > 2])
        for y in (72.97, 47.37): pair(f, y0 - y)
        ground_row(f, [(y0 - y, WIDE) for y in (80.97, 77.77, 68.17, 52.17, 42.57, 32.97)] + [(y0 - y, BAND) for y in (72.97, 63.37, 56.97, 47.37, 37.77)])
        for k, z in enumerate((25.66, 29.97)): look(r, SMALL, 1.8, z, k + 1); ledge(r, 1.05, 2.55, z)
        look(r, SMALL, 1.8, G0)
        if w.near: patch(r, FOOT, TOP, JOINT, 8, share=SHARE); patch(f, FOOT, TOP, JOINT, 9, share=SHARE)
    belt(b, A[1:])
    # --- south part of the west side and the wall beside the stair hall
    B = [(EWS, SY0), (EWS, -4.20), (GX0, -4.20)]
    for w in marble_run(b, B, flat=True):
        f, s = w[0], w[1]; singles(f, [SY0 - y for y in (16.97, 13.77, 4.17, .97, -2.23)]); pair(f, SY0 - 8.97); singles(s, [1.92], lit=False); ground_row(s, [(1.92, Window(1.46, GH, Fixed(stile=0), div_z=[1.67], **_w))], lit=False)      # dark on bg1 and cdm1
        ground_row(f, [(SY0 - y, Window(1.46, GH, Fixed(stile=0), div_z=[1.67], **_w)) for y in (16.97, 13.77, 10.57, 7.37, 4.17, .97, -2.23)])
        if w.near: patch(f, FOOT, TOP, JOINT, 10, share=SHARE); patch(s, FOOT, TOP, JOINT, 11, share=SHARE)
    belt(b, B)
    # --- from the stair hall round the south-east corner to the main entrance and on to the north end
    E = [(GX1, -6.00), (77.61, -6.00), (77.61, -7.93), (84.88, -7.93), (84.88, -.60), (EEM, -.60), (EEM, 21.64), (85.14, 21.64), (85.14, 34.69), (EEN, 34.69), (EEN, 82.88), (NE_, 82.88)]; g1 = Window(1.46, GH, Fixed(stile=0), div_z=[1.67], **_w)
    for w in marble_run(b, E[:8]):
        r, s, e, m = w[0], w[2], w[3], w[5]; two = Window(1.90, GH, Fixed(stile=0), div_z=[1.67], **_w); t2 = Window(1.90, 4 * H, Fixed(stile=0), div_z=[1.93], **_w)
        singles(r, [1.68, 4.83], lit=True); ground_row(r, [(1.68, g1), (4.83, g1)], lit=True)      # all golden on bg1
        for f, c in ((s, 80.95 - 77.61 + .2), (e, -4.75 + 7.93)):
            [look(f, t2, c + d, z, k + 1, at=c) for k, z in enumerate((25.70, 29.97)) for d in (-1.25, 1.25)]; ground_row(f, [(c - 1.25, two), (c + 1.25, two)]); [ledge(f, c - 2.2, c + 2.2, z) for z in (25.70, 29.97)]
        singles(m, [y + .60 for y in (4.17, 13.77, 16.97, 20.17)]); pair(m, 8.97 + .60); ground_row(m, [(4.77, WIDE), (9.57, BAND), (14.37, WIDE), (19.17, BAND)])
        if w.near:
            for i, f in enumerate(w): patch(f, FOOT, TOP, JOINT, 20 + i, share=SHARE)
    for w in marble_run(b, E[7:10], foot=True): entrance(b, w)
    lf = Leaf("g", (), stile=.11, kick=.25, handle="bar")
    for w in marble_run(b, E[9:], foot=True):
        n = w[0]; singles(n, [y - 34.69 for y in AX if 36 < y < 82 and min(abs(y - c) for c in (72.97, 47.37)) > 2]); [pair(n, y - 34.69) for y in (72.97, 47.37)]
        ground_row(n, [(y - 34.69, WIDE) for y in (80.97, 77.77, 68.17, 42.57)] + [(y - 34.69, BAND) for y in (72.97, 63.37, 56.97, 47.37, 37.77)])
        n.put(Curtain(2.25, 2.87, cols=[.26, .74], rows=[2.18 / 2.87], cap=(.06, .06), mat=FRAME, glass="glass_curtain", doors={1: lf}, depth=.25, reveal="marble_white", use="lobby"), 52.17 - 34.69, 20.80)
        if w.near:
            for i, f in enumerate(w): patch(f, FOOT, TOP, JOINT, 28 + i, share=SHARE)
    belt(b, E[:8]); belt(b, E[9:])
    # --- the north end: marble right up to the soffit beside the glass
    for w in marble_run(b, [(NE_, 82.88), (NE_, NN), (PX1, NN)], SOFE + .1): [patch(f, FOOT, SOFE, JOINT, 40, share=SHARE) for f in w if w.near]
    for w in marble_run(b, [(PX0, NN), (NW_, NN), (NW_, YN)], SOFE + .1):
        f = w[1]; [(look(f, SMALL, NN - 85.42, z, k + 1), ledge(f, 1.68, 3.18, z)) for k, z in enumerate((25.66, 29.97, 34.28))]; ground_row(f, [(NN - 85.42, Window(1.46, 2.1, Fixed(stile=0), div_z=[1.6], **_w))])
        if w.near: patch(f, FOOT, SOFE, JOINT, 41, share=SHARE); patch(w[0], FOOT, SOFE, JOINT, 42, share=SHARE)
    # --- the foot of rose stone down to the ground; the yard with its two rolling doors lies a storey lower
    YS = 90.60; base = b.walls([(PX0, 89.40), (service.XE, 89.40), (service.XE, YS), (EWN, YS), (EWN, 70.30)], FOOT, 14.0, STONE, closed=False, tint=DUSK, shadow=False); f = base[3]; b.walls([(EWN, 70.30), (EWN, SY1)], FOOT, None, STONE, closed=False, tint=DUSK, shadow=False)
    for y0_, y1_ in ((80.05, 86.1), (72.85, 78.9)):
        f.put(Panel(y1_ - y0_, 4.40, "metal_pewter", .35), YS - (y0_ + y1_) / 2, 14.25)
        with f.on(YS - y1_, 0, .345, lod=FINE) as p: [p.quad((.02, 0, z), (y1_ - y0_ - .02, 0, z), (y1_ - y0_ - .02, 0, z + .02), (.02, 0, z + .02), "paint_charcoal") for z in np.arange(14.95, 18.6, .53)]
    f.put(Door(1.1, 2.2, leaves=1, leaf=STEEL, mat="metal_taupe", kind="service", depth=.2), YS - 89.25, service.TERR)          # guessed: the way from the terrace into the low room
    b.walls(B, FOOT, None, STONE, closed=False, tint=DUSK, shadow=False)
    [b.walls(q, FOOT, None, STONE, closed=False, tint=DUSK, shadow=False) for q in (E[:8], [(NE_, 82.88), (NE_, NN), (PX1, NN)], [(WX1, WY1), (34.2, WY1)])]
    b.poly([(EWN, YN, FOOT), (NW_, YN, FOOT), (NW_, NN, FOOT), (EWN, NN, FOOT)], "step_concrete"); ribbon(b, [(PX0, NN), (EWN, NN)], (0, 20.98), (0, FOOT), STONE, tint=DUSK)      # step above the roof of the low room
    # --- glass under the roof
    ax = [y + MN / 2 for y in AX]; crown(b, A, [3.63 + YN - y for y in ax if 29 < y < 82], SOFE)
    crown(b, B, [SY0 - y for y in ax if -4 < y < 17], SOFE, dark=(1,))
    l = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(E), axis=0).T))]; two = lambda i, u: (l[i] + u, .6)            # white piers stand at the corners and between the pairs of windows
    crown(b, E, [l[5] + y + .60 for y in ax if 0 < y < 20.5] + [l[9] + y - 34.69 for y in ax if 37 < y < 82], SOFE, piers=[(l[1] + .4, .7), two(2, .3), two(2, 3.64), two(2, 6.97), two(3, .3), two(3, 3.67), two(3, 7.03), two(4, .3), two(6, .3), two(6, 3.03), *[two(7, u) for u in (.35, 3.55, 6.52, 9.5, 12.7)], *[two(8, u) for u in (.3, 3.3, 6.6)]])


# ---- glass houses: the stair hall in the south front, the link, the stair tower -----------------------------------------------------------------------------------------
DARK, CLEAR = "paint_charcoal", "glass_clear"


def lit(p, pts, t=235, mat="concrete_lit", lod=FINE):
    """A face of smooth white plaster that shines after dusk as under lamps: the texture blown up until nothing of it is left"""
    P = np.array(pts, float)
    if np.ptp(P[:, 2]) < .01 and mat == "concrete_lit":                                                       # ceilings: frosted glass is darker by day and has no clouds
        with p.at(floor=float(P[0, 2]) - 3.0) as g: g.poly(P, "glass_frosted", tint=230, lod=lod)
        return
    d = P[1] - P[0]; d = d / max(np.linalg.norm(d), 1e-6); e = P[-1] - P[0]; e = e - d * (e @ d); e = e / max(np.linalg.norm(e), 1e-6); p.poly(P, mat, uv=np.c_[(P - P[0]) @ d, (P - P[0]) @ e] * .034 + (.85, 2.15) - p._uv, tint=t, seed=90, lod=lod)


def glow(p, a, c, z0, z1, lod=FINE):
    """A white wall from a to c (plan points, seen from the right of the way) that lies in warm light after dusk: a frosted pane with a lit passage behind it"""
    with p.at(floor=z0) as g: g.quad((*a, z0), (*c, z0), (*c, z1), (*a, z1), "glass_frosted", lod=lod, tint=230)


def picket(p, a, c, h=1.05, step=.2, mat=DARK, y=0.0, both=False):
    """Rail with upright bars between two feet (x, z), seen from -y or from both sides"""
    (x0, z0), (x1, z1) = a, c; n = max(2, int(abs(x1 - x0) / step)); lo, hi = ((x0, z0), (x1, z1)) if x1 > x0 else ((x1, z1), (x0, z0))
    p.bar([(lo[0], y, lo[1] + h), (hi[0], y, hi[1] + h)], .05, .05, mat, lod=FINE); w = .011
    for i in range(1, n): t = i / n; x, z = lo[0] + (hi[0] - lo[0]) * t, lo[1] + (hi[1] - lo[1]) * t; [p.quad((x - e, y + d, z + .08), (x + e, y + d, z + .08), (x + e, y + d, z + h - .02), (x - e, y + d, z + h - .02), mat, lod=FINE) for e, d in ((w, 0), (-w, .012))[:1 + both]]


def raking(p, a, c, y0, y1, t=.42, under=None):
    """One flight between two feet (x, z): dark steel stringers in front and behind, treads as one slope, white soffit"""
    (x0, z0), (x1, z1) = (a, c) if a[0] < c[0] else (c, a); q = lambda y, u: ((x0, y, z0 - u), (x1, y, z1 - u))
    A, C = q(y0, t); E, G = q(y0, -.12); p.quad(A, C, G, E, DARK, lod=FINE, tint=110); A, C = q(y1, t); E, G = q(y1, -.12); p.quad(C, A, E, G, DARK, lod=FINE, tint=110)
    A, C = q(y0, 0); E, G = q(y1, 0); p.poly([A, C, G, E], "step_concrete", lod=FINE, tint=110); A, C = q(y0, t - .08); E, G = q(y1, t - .08); lit(p, [E, G, C, A], 190)


def grid_wall(b, a, c, z0, z1, us, zs, *, mat=DARK, d=.11, w=.065, ends=(1, 1), panes=True, bands=(), pane=64, two=False):
    """See-through curtain wall from a to c (plan points, outside to the right of the way): bars near by and in the middle distance, clear panes near by, one clear sheet further away.
    bands: opaque strips (z0, z1, material); two: a second sheet behind each pane, as in the house: twice the mirror image of the sky for the same view into it"""
    a, c = np.array(a, float), np.array(c, float); L = float(np.hypot(*(c - a))); rot = math.degrees(math.atan2(*(c - a)[::-1])); U = [0, *us, L]; Z = [z0, *zs, z1]
    with b.at(*a, 0, rot=rot) as p:
        for i, u in enumerate(U):
            if (i == 0 and not ends[0]) or (i == len(U) - 1 and not ends[1]): continue
            p.box(u - w / 2, u + w / 2, -.03, d, z0, z1, mat, skip="TD", lod=FINE); o = (i == 0) - (i == len(U) - 1); p.quad((u + (o - 1) * w / 2, -.03, z0), (u + (o + 1) * w / 2, -.03, z0), (u + (o + 1) * w / 2, -.03, z1), (u + (o - 1) * w / 2, -.03, z1), mat, lod=(1,))
        for i, z in enumerate(Z):
            p.box(0, L, -.045, d, z - w / 2, z + w / 2, mat, skip="LR", lod=FINE)
            if i % 2 == 0 or i == len(Z) - 1: p.quad((0, -.045, z - w / 2), (L, -.045, z - w / 2), (L, -.045, z + w / 2), (0, -.045, z + w / 2), mat, lod=(1,))      # of the thin bars every other one is enough there
        for e, g, m in bands: p.quad((0, .015, e), (L, .015, e), (L, .015, g), (0, .015, g), m); p.quad((0, .04, e), (L, .04, e), (L, .012, e), (0, .012, e), DARK, lod=FINE); p.quad((0, .012, g), (L, .012, g), (L, .04, g), (0, .04, g), DARK, lod=FINE); p.quad((L, .03, e), (0, .03, e), (0, .03, g), (L, .03, g), DARK, lod=FINE)
        if panes:
            cuts = sorted({z0, z1, *[z for e, g, _ in bands for z in (e, g)], *[z for i, z in enumerate(Z) if i % 3 == 0]})
            for u0, u1 in zip(U[:-1], U[1:]):
                for e, g in zip(cuts[:-1], cuts[1:]):
                    if any(k[0] <= (e + g) / 2 <= k[1] for k in bands): continue
                    for y in (.03, .10)[:1 + two]: p.poly([(u0, y, e), (u1, y, e), (u1, y, g), (u0, y, g)], CLEAR, tint=104 if two else pane, lod=FINE)
            p.poly([(0, .03, z0), (L, .03, z0), (L, .03, z1), (0, .03, z1)], CLEAR, tint=70, lod=COARSE)
            p.collide_quad((0, 0, z0 - .3), (L, 0, z0 - .3), (L, 0, z1), (0, 0, z1))


def stair_hall(b):
    """Glass from the ground to the eaves; behind it three straight flights one above the other, a gallery at every storey, white walls with a line of light"""
    z0, z1, x0, x1 = 20.64, 36.79, GX0, GX1; zs = [21.35, 24.05, 25.65, 28.30, 29.90, 32.55, 34.15]; us = [1.66, 3.31, 4.96, 6.63, 8.29, 9.95, 11.61]; ring = [(x0, -4.20), (x0, ES), (x1, ES), (x1, -6.00)]
    b.walls(ring, z0, None, STONE, closed=False, tint=DUSK, shadow=False); ribbon(b, ring, (0, z0), (-.2, z0), STONE, lod=MID, tint=DUSK)
    W4 = (L1, L2, L3, L4); grid_wall(b, ring[0], ring[1], z0, z1, [1.86], zs, ends=(0, 1), two=True); grid_wall(b, ring[1], ring[2], z0, z1, us, zs, ends=(0, 1), two=True); grid_wall(b, ring[2], ring[3], z0, z1, [], zs, ends=(0, 0), two=True)
    with b.at(0, ES - .05, 0, lod=COARSE) as p:                                                               # from further away the flights are drawn on the glass
        for k, F in enumerate(W4):
            m = F + S / 2; q = lambda xa, za, xb, zb: p.quad((xa, 0, za - .42), (xb, 0, zb - .42), (xb, 0, zb + .12), (xa, 0, za + .12), DARK)
            if k: p.quad((x0, 0, F - .5), (x1, 0, F - .5), (x1, 0, F), (x0, 0, F), DARK)
            if k < 3: q(65.21, m, 69.42, F); q(59.42, F + S, 63.74, m); q(63.74, m, 65.21, m)
    for z in (24.95, 29.20, 33.50):                                                                          # sun shelves of grey-brown metal, on short arms
        A = [(x0 - .9, -4.20), (x0 - .9, ES - .9), (x1 + .9, ES - .9), (x1 + .9, -6.00)]; m = "metal_taupe"
        for q in ([(x0, -4.20), A[0], A[1], (x0, ES)], [(x0, ES), A[1], A[2], (x1, ES)], [(x1, ES), A[2], A[3], (x1, -6.00)]): b.poly([(*e, z) for e in q], m, tint=150); b.poly([(*e, z - .10) for e in q][::-1], m, tint=110)
        ribbon(b, A, (0, z - .10), (0, z), m, tint=140, lod=MID); b.quad((x0, -4.2, z - .1), (x0 - .9, -4.2, z - .1), (x0 - .9, -4.2, z), (x0, -4.2, z), m, lod=FINE)
        for u in (0, *us, x1 - x0): x = x0 + u; b.tris([(x + s, y, h) for s in (-.02, .02) for y, h in ((ES, z - .1), (ES - .55, z - .1), (ES, z - .42))], [[0, 1, 2], [3, 5, 4]], m, lod=FINE, tint=80)
    YB, YS, YF = -4.60, -6.10, -7.60                                                                          # back wall, edge of the gallery, outer face of the stair
    b.quad((x0 + .06, -4.15, z0 - .3), (x0 + .06, YB - .02, z0 - .3), (x0 + .06, YB - .02, z1), (x0 + .06, -4.15, z1), DARK)
    b.quad((x1 - .07, -6.0, z0 - .3), (x1, -6.0, z0 - .3), (x1, -6.0, z1), (x1 - .07, -6.0, z1), DARK)
    with b.at(0, 0, 0) as p:
        [glow(p, *q, F, min(F + S, z1), ALL) for F in W4 for q in (((x0 + .05, YB), (x1 - .05, YB)), ((x1 - .06, YB), (x1 - .06, -6.0)))]; [lit(p, [(*e, 20.2), (*g, 20.2), (*g, L1), (*e, L1)]) for e, g in (((x0 + .05, YB), (x1 - .05, YB)), ((x1 - .06, YB), (x1 - .06, -6.0)))]; lit(p, [(x0 + .03, ES + .03, z1 - .02), (x0 + .03, YB, z1 - .02), (x1 - .03, YB, z1 - .02), (x1 - .03, ES + .03, z1 - .02)], 220, lod=ALL)
        p.poly([(x0, ES, L1 - .02), (x1, ES, L1 - .02), (x1, YB, L1 - .02), (x0, YB, L1 - .02)], "step_concrete", tint=120)
        for k, F in enumerate((L1, L2, L3, L4)):
            top = F + S - .5 if k < 3 else z1
            p.box(59.6, 70.6, YB - .06, YB - .01, F + 2.66, F + 2.74, "lamp_cool", skip="LRB", lod=FINE); p.box(58.35, 59.35, YB - .03, YB, F, F + 2.2, "wood_door", skip="DB", bevel=0, lod=FINE)
            if k:                                                                                             # gallery with its rail, landings at both ends
                f = [(x0 + .1, YB), (x0 + .1, YF), (59.40, YF), (59.40, YS), (69.45, YS), (69.45, YF), (x1 - .1, YF), (x1 - .1, YB)]; p.poly([(*q, F) for q in f], "step_concrete", lod=FINE, tint=120); lit(p, [(*q, F - .5) for q in f][::-1], 225)
                for (xa, ya), (xb, yb) in zip(f[1:6], f[2:7]): p.quad((xa, ya, F - .5), (xb, yb, F - .5), (xb, yb, F), (xa, ya, F), DARK, lod=FINE, tint=120)
                picket(p, (59.45, F), (69.4, F), step=.3, y=YS); picket(p, (x0 + .15, F), (59.35, F), step=.3, y=YF); picket(p, (69.5, F), (x1 - .15, F), step=.3, y=YF)
            if k < 3:
                m = F + S / 2; raking(p, (69.42, F), (65.21, m), YF, YS + .02); raking(p, (63.74, m), (59.42, F + S), YF, YS + .02); p.box(63.74, 65.21, YF, YS, m - .32, m, DARK, top="step_concrete", skip="B", lod=FINE)
                picket(p, (69.42, F), (65.21, m), y=YF); picket(p, (63.74, m), (59.42, F + S), y=YF); picket(p, (63.74, m), (65.21, m), y=YF)
        for x in (60.5, 64.3, 68.4): p.mark("light", x, -6.0, 35.9, light="spot")
        for x in (61.0, 67.9): p.mark("light", x, ES - 1.3, 23.6, light="walk")                              # the glow of the hall on the lawn (photograph bg1): its clear panes give no light of their own at night


def hoops(b, x, y, z0, z1, rot):
    """White ladder up the side of a tower (the wall lies in the direction +y of the turned frame), its rails bent over in two hoops on top"""
    with b.at(x, y, 0, rot=rot, lod=FINE) as p:
        for s in (-.37, .37): p.pipe([(s, -.55, z0), (s, -.55, z1 + .95), (s, -.47, z1 + 1.27), (s, -.27, z1 + 1.42), (s, -.07, z1 + 1.27), (s, .01, z1 + .95), (s, .01, z1 + .1)], .032, "paint_white", n=(5, 0, 0)); p.pipe([(s, -.55, z1 + .75), (s, .01, z1 + .75)], .025, "paint_white", n=(4, 0, 0))
        for z in np.arange(z0 + .3, z1 + .1, .32): p.box(-.37, .37, -.57, -.53, z - .02, z + .02, "paint_white", skip="LRB", bevel=0)


def link(b):
    """Four storeys of glass between the wings; one looks through them into the sky behind"""
    x0, x1, zt = WX1, SX0, 38.49; M = "metal_taupe"; gs, gn = (35.75, 45.15), (37.90, 44.60); z0, z1 = 20.65, 36.40; bands = [(24.00, 24.95, "metal_panel_dark"), (28.35, 29.20, "metal_panel_dark"), (32.65, 33.55, "metal_panel_dark")]; zs = [21.4, 23.6, 25.7, 29.95, 34.25]
    for lod in (FINE, COARSE):
        w = b.walls([(x0, KY0), (x1, KY0)], zt, None, M, closed=False, shadow=False, tint=100, lod=lod, collide=lod == FINE), b.walls([(x1, KY1), (x0, KY1)], zt, None, M, closed=False, shadow=False, tint=100, lod=lod, collide=lod == FINE)
        w[0][0].put(Void(gs[1] - gs[0], z1 - z0, passage=False, depth=.12, reveal=DARK), (gs[0] + gs[1]) / 2 - x0, z0); w[1][0].put(Void(gn[1] - gn[0], z1 - z0, passage=False, depth=.12, reveal=DARK), x1 - (gn[0] + gn[1]) / 2, z0)
    grid_wall(b, (gs[0], KY0 + .02), (gs[1], KY0 + .02), z0, z1, [1.55, 3.15, 4.70, 6.30, 7.90], zs, bands=bands); grid_wall(b, (gn[1], KY1 - .02), (gn[0], KY1 - .02), z0, z1, [1.1, 2.7, 4.3, 5.8], zs, bands=bands)
    for a, c in (((x0, KY0), (x1, KY0)), ((x1, KY1), (x0, KY1))):
        ribbon(b, [a, c], (.006, 37.49), (.006, 37.51), DARK, lod=FINE); ribbon(b, [a, c], (.03, zt - .09), (.03, zt), M, lod=MID, tint=80); ribbon(b, [a, c], (.03, zt), (-.25, zt), M, lod=MID, tint=100)
    b.poly([(x0 - .42, KY0, zt - .36), (x1, KY0, zt - .36), (x1, KY1, zt - .36), (x0 - .42, KY1, zt - .36)], WHITE, tint=110)      # as far as the deck of the west wing
    for a, c in (((x1, KY0), (x0, KY0)), ((x0, KY1), (x1, KY1))): ribbon(b, [a, c], (.25, zt - .36), (.25, zt), "metal_taupe_light", lod=MID)
    with b.at(0, 0, 0) as p:
        for k, F in enumerate((L1, L2, L3, L4)):
            q = [(x0 + .02, KY0 + .15), (x1 - .02, KY0 + .15), (x1 - .02, KY1 - .15), (x0 + .02, KY1 - .15)]; c = (F + S - .95) if k < 3 else 36.45; p.poly([(*e, F) for e in q], "paint_bluegrey", lod=FINE, tint=70); p.poly([(*e, c) for e in q][::-1], "wood_soffit", lod=FINE, tint=200)
            for x in (37.6, 40.4, 43.2): p.poly([(x - .5, 24.95, c - .01), (x - .5, 25.07, c - .01), (x + .5, 25.07, c - .01), (x + .5, 24.95, c - .01)], "lamp_cool", lod=FINE)
            lit(p, [(gn[1] + .1, KY1 - .14, F), (x1 - .02, KY1 - .14, F), (x1 - .02, KY1 - .14, c), (gn[1] + .1, KY1 - .14, c)], 225); lit(p, [(x0 + .02, KY1 - .14, F), (gn[0] - .1, KY1 - .14, F), (gn[0] - .1, KY1 - .14, c), (x0 + .02, KY1 - .14, c)], 225)
        p.mark("light", 40.4, 25.0, 36.0, light="spot")


def stair_tower(b):
    """Marble tower in the corner of the court; behind its big window a stair that hangs in the open, with lamps on long cables"""
    T, x0, x1, z0, z1 = 41.90, 47.10, 52.70, 21.40, 36.20; low = [(EWN, SY1), (SX0, SY1), (SX0, SY0), (EWS, SY0)]; high = [(EWS, SY0), (59.27, SY0), (59.27, 20.9)], [(55.07, SY1), (EWN, SY1)]
    for w in marble_run(b, low, T, foot=True):
        n, e, s = w[0], w[1], w[2]; c = (x0 + x1) / 2 - SX0; s.put(Void(x1 - x0, z1 - z0, passage=False, depth=.12, reveal="marble_white"), c, z0)
        glazing(n, Dim(1.2, 15.0, cols=1, rows=[.1, .26, .38, .55, .66, .82], cap=(.05, .06), mat=DARK, glass="glass_dark", depth=.2, use="lobby"), EWN - 48.5, 21.45, storeys=False)
        if w.near: patch(n, 25.7, T, JOINT, 50, share=SHARE); patch(e, 25.7, T, JOINT, 51, share=SHARE); patch(s, FOOT, T, JOINT, 52, share=SHARE)
    for q in high: [patch(f, SOFE + 1, T, JOINT, 53, share=SHARE) for w in marble_run(b, q, T, DECK - .1) for f in w if w.near]
    top = [(SX0, SY0), (59.27, SY0), (59.27, 20.9), (55.07, 20.9), (55.07, SY1), (SX0, SY1)]; b.poly([(*q, T - .69) for q in top], WHITE, tint=95); ribbon(b, top, (0, T), (-.3, T), FIN, closed=True, lod=MID); ribbon(b, top, (.02, T - .07), (.02, T), FIN, closed=True, lod=MID); ribbon(b, off(top, -.3, closed=True)[::-1], (0, T - .69), (0, T), "metal_taupe_light", closed=True, lod=MID)
    hoops(b, 54.07, SY1, DECK, T, 180)
    grid_wall(b, (x0, SY0 + .05), (x1, SY0 + .05), z0, z1, [1.45, 4.15], [24.0, 25.6, 27.25, 28.3, 29.85, 31.5, 32.55, 34.15, 34.6], two=True); b.box(x0 + .02, x1 - .02, SY0 - .02, SY0 + .16, 34.5, 34.7, DARK, skip="LR", lod=FINE)
    X0, X1, Y1 = 46.6, 53.3, 22.9
    with b.at(0, 0, 0) as p:
        for q in (((X0, SY0 + .12), (X0, Y1)), ((X0, Y1), (X1, Y1)), ((X1, Y1), (X1, SY0 + .12))): [glow(p, *q, e, g, ALL) for e, g in zip((20.9, L2, L3, L4), (L2, L3, L4, 36.4))]
        lit(p, [(X0, SY0 + .1, 36.35), (X0, Y1, 36.35), (X1, Y1, 36.35), (X1, SY0 + .1, 36.35)], 225, lod=ALL); p.poly([(X0, SY0 + .1, L1 + .1), (X1, SY0 + .1, L1 + .1), (X1, Y1, L1 + .1), (X0, Y1, L1 + .1)], "step_concrete", tint=120); ya, yb = SY0 + .35, SY0 + 1.95
        for F in (L1, L2, L3):
            a, c = F + 2.25, F + .75; p.box(X0, 48.60, ya, Y1, a - .28, a, "concrete_lit", top="step_concrete", skip="LB", bevel=0, lod=FINE); p.box(51.20, X1, ya, Y1, c - .28, c, "concrete_lit", top="step_concrete", skip="RB", bevel=0, lod=FINE)
            for xa, za, xb, zb in ((X0, a, 48.60, a), (48.60, a, 51.20, c), (51.20, c, X1, c), *([(48.60, a, 51.20, F + S + .75)] if F < L3 else [])): p.quad((xa, ya + .2, za - .4), (xb, ya + .2, zb - .4), (xb, ya + .2, zb + .1), (xa, ya + .2, za + .1), DARK, lod=COARSE)
            raking(p, (48.60, a), (51.20, c), ya, yb); raking(p, (48.60, a), (51.20, F + S + .75), Y1 - 1.6, Y1 - .1) if F < L3 else None
            for q in ([(47.2, a), (48.6, a)], [(48.6, a), (51.2, c)], [(51.2, c), (52.6, c)]): (u0, h0), (u1, h1) = q; p.quad((u0, ya - .03, h0 + .08), (u1, ya - .03, h1 + .08), (u1, ya - .03, h1 + 1.0), (u0, ya - .03, h0 + 1.0), CLEAR, tint=140, lod=FINE); p.bar([(u0, ya - .06, h0 + 1.0), (u1, ya - .06, h1 + 1.0)], .045, .045, "aluminium", lod=FINE)
        for x, y, zz in ((49.6, 20.6, (33.2, 29.0, 24.6)), (49.95, 20.9, (31.7, 27.4)), (50.2, 20.5, (34.0, 30.2, 25.8))):
            p.box(x - .006, x + .006, y, y + .012, zz[-1], 36.3, "paint_grey", skip="TDB", lod=FINE)
            for z in zz: p.box(x - .05, x + .05, y - .05, y + .05, z - .55, z + .55, "lamp_cool", skip="T", bevel=0, lod=FINE)
        p.mark("light", 49.9, 20.6, 30.0, light="spot")


def lift_tower(b):
    """Closed marble tower beside the bridge with one tall slot of glass toward the court"""
    T = 41.96; q = [(TX0, TY0), (TX1, TY0), (TX1, TY1), (TX0, TY1)]; z0, z1 = 20.85, 36.95
    for w in marble_run(b, q, T, foot=True, closed=True):
        glazing(w[1], Dim(4.45, z1 - z0, cols=3, rows=frac([21.45, 24.1, 25.0, 25.7, 28.35, 29.2, 29.95, 32.6, 33.5, 34.25, 36.35], z0, z1 - z0), cap=(.06, .06), mat=FIN, glass="glass_curtain", depth=.5, reveal=DARK, use="lobby"), -3.65 - TY0, z0)
        if w.near:
            for i, f in enumerate(w): patch(f, FOOT, T, JOINT, 60 + i, share=SHARE)
            f = w[0]; f.put(Door(1.02, 2.08, leaf=STEEL, mat="paint_white", kind="service", depth=.12), 37.0 - TX0, 17.95); ledge(w[1], -3.65 - TY0 - 2.3, -3.65 - TY0 + 2.3, z0, .2, .07, STONE)
            with f.on(36.97 - TX0, 21.0) as p: p.box(-.2, .2, -.12, 0, -.08, .08, "paint_umber", skip="B", lod=FINE)
    b.poly([(*e, T - .43) for e in q], WHITE, tint=95); ribbon(b, q, (0, T), (-.25, T), FIN, closed=True, lod=MID); ribbon(b, q, (.02, T - .07), (.02, T), FIN, closed=True, lod=MID); ribbon(b, off(q, -.25, closed=True)[::-1], (0, T - .43), (0, T), "metal_taupe_light", closed=True, lod=MID); hoops(b, 35.35, TY1, SOFW + .7, T, 180)


def north_end(b):
    """Glass under the eaves at the north end and the box of taupe metal that rises above it"""
    q = [(PX1, NN), (PX1, PY1), (PX0, PY1), (PX0, NN)]; z0, z1 = GZ, 36.9; h = z1 - z0; w = b.walls(q, z1 + .05, None, FIN, closed=False, tint=90, shadow=False, thrift=True); zs = [F + d for F in (L2, L3, L4) for d in (-1.2, -.3, .4)]
    for f in w: glazing(f, Dim(f.L - .06, h, cols=max(1, round(f.L / 1.62)), rows=frac([L1 - .3, L1 + .4, *zs], z0, h), spandrel=(0, 3, 6, 9), spandrel_mat="metal_panel_dark", cap=(.06, .08), mat=DARK, glass="glass_curtain", depth=.04, use="office"), f.L / 2, z0)
    for z in (24.95, 29.20, 33.50): b.box(PX0, PX1, PY1 - .02, PY1 + .5, z - .1, z, "metal_taupe", skip="F", lod=MID, tint=130)
    r = [(PX0, PY0), (PX1, PY0), (PX1, PY1), (PX0, PY1)]; T = 41.97; v = b.walls(r, T, 36.85, FIN, below=0, tint=120); b.poly([(*e, T - .75) for e in r], "roof_membrane", tint=53); ribbon(b, r, (0, T), (-.25, T), FIN, closed=True, lod=MID); ribbon(b, off(r, -.25, closed=True)[::-1], (0, T - .75), (0, T), "metal_taupe_light", closed=True, lod=MID)
    for f in v:
        with f.on(0, 0, -.004, lod=FINE) as p:
            for z in (39.05, 40.34): p.quad((0, 0, z), (f.L, 0, z), (f.L, 0, z + .02), (0, 0, z + .02), DARK)
            for i in range(1, round(f.L / 2.15)): u = f.L * i / round(f.L / 2.15); p.quad((u, 0, DECK), (u + .02, 0, DECK), (u + .02, 0, T - .02), (u, 0, T - .02), DARK)


GZ = 19.42                                                 # grating over the shaft behind the north end


DRIVE = service.DRIVE                                       # wall along the drive, centre line and top


_housing = service.housing


def housing(p, w, l, h, *, outlets=True, hatch=True, seed=0):
    """A generator housing of _hsrb_yard.py whose two outlets are flat rings from more than 50 m"""
    _housing(p, w, l, h, outlets=False, hatch=hatch, seed=seed)
    for x in (-.62, .62) if outlets else ():
        with p.at(x, l - .95, h + .06) as q:
            c = lambda r, n, z: [(r * math.cos(t), r * math.sin(t), z) for t in np.linspace(0, 2 * math.pi, n + 1)[:-1]]; q.revolve(turned((.43, 0), (.43, .2), (.36, .2), (.36, .02)), "metal_panel_light", n=(12, 0, 0), caps=False, lod=FINE)
            q.poly(c(.36, 12, .03), "shadow_void", lod=FINE); q.poly(c(.45, 6, .02), "metal_panel_light", lod=(1,)); q.poly(c(.36, 6, .05), "shadow_void", lod=(1,))


def yard(b):
    """The sunken court before the rolling doors (floor and south wall from the lidar of 2018, 8 cm; looks from a photograph of 2013), the service side north of it as it is since 2023/24 (_hsrb_yard.py)
    and the shaft behind the north end, which lies under a grating"""
    fl = service.court; up = lambda x: 14.87 + .034 * (x - 31.4); x0, y0, ym = 31.4, 70.40, 71.60; C = "concrete_formed"
    flat_caps(b); service.housing = housing; hole = service.pit(b, y0 + .02); service.drive_floor(b, hole); service.strip_bed(b); service.addition(b); service.machine_yard(b)
    r = [(x0, y0 - .02, up(x0)), (EWN + .02, y0 - .02, up(EWN)), (EWN + .02, ym, up(EWN)), (x0, ym, up(x0))]; b.poly(r, "walk_concrete"); b.collide_quad(*r)                       # a walk that climbs along the wall
    e = [(EWN + .02, ym, fl(EWN, ym)), (x0, ym, fl(x0, ym) - .01), (x0, ym, up(x0)), (EWN + .02, ym, up(EWN))]; b.poly(e, C, lod=MID); b.collide_quad(*e)
    h = .09                                                                                                  # the faces stand this far before the rim of the pit: the game draws an upright face of its own there
    for ring, top in (([(x0 - .3, y0 - .3), (EWN + .02, y0 - .3), (EWN + .02, y0 + h), (x0 - .3, y0 + h)], 19.27), ([(x0 - .3, y0), (x0 + h, y0), (x0 + h, DRIVE[0][1]), (x0 - .3, DRIVE[0][1])], 18.72)):
        b.walls(ring, top, 14.0, C, shadow=False); b.box(ring[0][0] - .03, ring[1][0] + (.03 if ring[1][0] < 40 else 0), ring[1][1] - .03, ring[2][1] + .03, top, top + .07, "concrete_smooth", bevel=0)
    ring, top = [(31.3, 70.3), (32.30, 70.3), (32.30, y0 + h), (x0 + h, 71.17), (31.3, 71.17)], 18.74; b.walls(ring, top, 14.0, C, shadow=False); b.poly([(*q, top) for q in ring], "concrete_smooth")          # blunt corner in the south-west
    with b.at(0, y0 - .15, 0, lod=FINE) as p: picket(p, (x0 - .1, 19.38), (EWN - .05, 19.38), h=1.5, step=.155, mat="paint_black", both=True); [p.box(x - .025, x + .025, -.025, .025, 19.3, 20.9, "paint_black", skip="D", bevel=0) for x in np.linspace(x0 - .1, EWN - .08, 9)]; p.bar([(x0 - .1, 0, 19.46), (EWN - .05, 0, 19.46)], .035, .035, "paint_black", lod=FINE)
    with b.at(x0 - .15, 0, 0, rot=90, lod=FINE) as p: picket(p, (y0, 18.84), (DRIVE[0][1], 18.84), h=1.5, step=.155, mat="paint_black", both=True); [p.box(x - .025, x + .025, -.025, .025, 18.75, 20.36, "paint_black", skip="D", bevel=0) for x in np.linspace(y0 + .05, DRIVE[0][1], 6)]; p.bar([(y0, 0, 18.92), (DRIVE[0][1], 0, 18.92)], .035, .035, "paint_black", lod=FINE)
    b.garden_wall([(x, y) for x, y, _ in DRIVE], [z for *_, z in DRIVE], C, thick=.3, base=14.4, coping=.07, coping_mat="concrete_smooth", over=.03)
    for (xa, ya, za), (xc, yc, zc) in zip(DRIVE[:-2], DRIVE[1:-1]):                                           # the fence runs on as long as the drop is a drop
        L = math.hypot(xc - xa, yc - ya); m = max(1, round(L / 2))
        with b.at(xa, ya, 0, rot=math.degrees(math.atan2(yc - ya, xc - xa)), lod=FINE) as p:
            picket(p, (0, za + .05), (L, zc + .05), h=1.5, step=.155, mat="paint_black", both=True); p.bar([(0, 0, za + .13), (L, 0, zc + .13)], .035, .035, "paint_black", lod=FINE)
            for i in range(1, m + 1): x = L * i / m; z = za + (zc - za) * i / m; p.box(x - .025, x + .025, -.025, .025, z - .04, z + 1.57, "paint_black", skip="D", bevel=0)
    fence = lambda p, q: [b.collide_quad(*r) for r in ((p, q, (*q[:2], q[2] + 1.6), (*p[:2], p[2] + 1.6)), (q, p, (*p[:2], p[2] + 1.6), (*q[:2], q[2] + 1.6)))]                 # nobody climbs over: the ground behind lies only 0.6 m under the top of the wall
    fence((x0 - .15, y0 - .15, 19.2), (EWN, y0 - .15, 19.2)); fence((x0 - .15, y0 - .15, 18.65), (x0 - .15, DRIVE[0][1], 18.65)); [fence(p, q) for p, q in zip(DRIVE[:-2], DRIVE[1:-1])]
    # --- shaft: grating in an edge of concrete, louvres toward the yard
    a, c, d = 56.3, 70.0, 96.4; q = [(a, PY1), (c, PY1), (c, d), (a, d)]; b.poly([(x, y, GZ) for x, y in q], "metal_pewter", tint=100); b.collide_quad(*[(x, y, GZ) for x, y in q])
    for i in range(1, 9): x = a + (c - a) * i / 9; b.quad((x - .04, PY1, GZ + .012), (x + .04, PY1, GZ + .012), (x + .04, d, GZ + .012), (x - .04, d, GZ + .012), "metal_panel_dark", lod=FINE)
    for y in np.arange(PY1 + .15, d, .16): b.quad((a, y, GZ + .010), (c, y, GZ + .010), (c, y + .05, GZ + .010), (a, y + .05, GZ + .010), "metal_panel_dark", lod=FINE)
    w = b.walls([(a - .3, PY1), (a, PY1), (a, d), (c, d), (c, PY1), (c + .3, PY1), (c + .3, d + .3), (a - .3, d + .3)], GZ + .12, None, C, shadow=False, below=.6); w[7].put(Panel(3.8, 2.9, "louver", .1), d + .3 - 92.68, 16.1)
    ribbon(b, [(a - .3, PY1), (a - .3, d + .3), (c + .3, d + .3), (c + .3, PY1)][::-1], (.02, GZ + .125), (-.32, GZ + .125), "concrete_smooth")


# ---- the bridge across the road --------------------------------------------------------------------------------------------------------------------------------------
BX0, BX1, BN, BS, BC, BR = 24.20, 35.35, -10.43, -56.47, -33.45, 133.4
arch = lambda y: 27.30 - (BR - math.sqrt(BR * BR - (y - BC) ** 2))


def bridge(b):
    """173 feet of marble on a shallow arch, two storeys of windows; the piers are parts of the houses at both ends. The university's shield and name on the middle window are left out."""
    ys = [-9.6 - 47.7 * i / 16 for i in range(17)]; J = JOINT; dl = [22.0, 18.87, 16.42, 13.42, 10.90, 7.95, 5.45]; _b = dict(frame=.07, mullion=.06, mat="metal_pewter", glass=GLASS, depth=.25, reveal="marble_white", use="lobby", lod2=False)
    WL, WU = Window(2.08, 3.10, Fixed(stile=0), div_z=[2.0, 2.55], **_b), Window(2.08, 3.10, Fixed(stile=0), div_z=[.57, 2.65], **_b); mid = Window(6.35, 6.60, Fixed(stile=0), div_x=[-1.15, 1.15], div_z=[2.0, 2.5, 3.05, 3.6, 4.2, 6.2], **{**_b, "lod2": True})
    for side, (path, top) in enumerate((([(BX0, -8.55), (BX0, BS - 2.43)], 37.62), ([(BX1, BS - 2.43), (BX1, -7.55)], 37.32))):
        yu = (lambda y: -8.55 - y) if side == 0 else (lambda y: y - BS + 2.43)
        for w in marble_run(b, path, top, 27.90, flat=True):
            f = w[0]
            for s in (-1, 1):
                for d in dl: f.put(plain(WL, (0,)), yu(BC + s * d), 29.60, tint=210, floor=29.4); f.put(plain(WU, (1,)), yu(BC + s * d), 33.15, tint=210, floor=33.1)
                for i in range(0, 7):
                    if i % 2: a, c = yu(BC + s * dl[i]), yu(BC + s * dl[i + 1]); m = (a + c) / 2; smooth(f, m - .19, m + .19, 29.60, 36.25); smooth(f, min(a, c) - 1.04, m - .19, 32.70, 33.15, lod=FINE); smooth(f, m + .19, max(a, c) + 1.04, 32.70, 33.15, lod=FINE); ledge(f, min(a, c) - 1.1, max(a, c) + 1.1, 29.60)
                u = yu(BC + s * 22.0); smooth(f, u - 1.04, u + 1.04, 32.70, 33.15, lod=FINE); ledge(f, u - 1.1, u + 1.1, 29.60)
                if w.near:                                                                                    # the trusses inside show as pale diagonals behind the glass
                    with f.on(0, 0, .235, lod=FINE) as p:
                        for o, i, z0, z1 in ((22.0, 0, 33.75, 35.75), (22.0, 1, 29.7, 31.55), (18.87, 0, 33.75, 35.75), (16.42, 1, 29.7, 31.55), (13.42, 0, 33.75, 35.75), (10.90, 1, 29.7, 31.55), (7.95, 0, 33.75, 35.75), (5.45, 1, 29.7, 31.55)):
                            c = yu(BC + s * o); g = 1 if (yu(BC) - c) > 0 else -1; k = (z1 - z0) * .62; a = c - g * k / 2, z1; e = c + g * k / 2, z0; p.poly([(e[0] - .07, 0, e[1]), (e[0] + .07, 0, e[1]), (a[0] + .07, 0, a[1]), (a[0] - .07, 0, a[1])], "spandrel_teal", tint=60)
            f.put(mid, yu(BC), 29.60, tint=210, floor=29.4); ledge(f, yu(BC) - 3.25, yu(BC) + 3.25, 29.60)
            with f.on(0, 0) as p:                                                                             # the wall between the arch and the first windows
                c = [y for y in ys if BS < y < BN]; c = [BN, *c, BS] if side == 0 else [BS, *c[::-1], BN]; c = c if w.near else c[::2]; P = [(yu(y), 0, arch(y) + .2) for y in c] + [(yu(c[-1]), 0, 27.90), (yu(c[0]), 0, 27.90)]; P = np.array(P); p.poly(P, MARBLE if w.near else "marble_ashlar", uv=np.c_[f.u0 + P[:, 0] * UVK[0], (P[:, 2] - J) * UVK[1]], tint=TONE if w.near else 192, lod=FINE if w.near else COARSE)
                if not w.near:
                    with p.at(use="lobby", floor=29.4) as g:
                        for s in (-1, 1):
                            for a, c in ((23.0, 21.0), (19.9, 15.4), (14.45, 9.9), (9.0, 4.4)): u0, u1 = sorted((yu(BC + s * a), yu(BC + s * c))); g.quad((u0, -.10, 29.6), (u1, -.10, 29.6), (u1, -.10, 36.25), (u0, -.10, 36.25), GLASS, lod=FAR)
            if w.near:
                patch(f, 28.05, top, J, 70 + side, share=.34, tones=[("marble_ashlar_calm", 250), ("marble_grey", 250), ("marble_ashlar_calm", 235), ("marble_grey", 225)])                # hardly any grey stones here (photographs bg1, bg6)
                with f.on(yu(BC), 0) as p: p.letters("BRUMLEY BRIDGE", .36, "paint_umber", x=0, z=28.5, y=-.024, tracking=.32); p.bar([(-2.3, -.24, 36.75), (2.3, -.24, 36.75)], .05, .05, "metal_panel_light", lod=FINE)
        n = -1 if side == 0 else 1; x = BX0 if side == 0 else BX1                                              # edge beam of light grey steel
        for y0, y1, lod in [(*q, MID) for q in zip(ys[:-1], ys[1:])] + [(*q, FAR) for q in zip(ys[:-1:4], ys[4::4])]:
            (ya, yb) = (y0, y1) if side == 0 else (y1, y0); xo, xi = x + n * .13, x - n * .03; za, zb = arch(ya), arch(yb); m = "metal_pewter"
            b.quad((xo, ya, za), (xo, yb, zb), (xo, yb, zb + .45), (xo, ya, za + .45), m, tint=70, lod=lod)
            if lod == FAR: continue
            b.quad((xo, ya, za + .45), (xo, yb, zb + .45), (x, yb, zb + .45), (x, ya, za + .45), m, lod=FINE, tint=170); b.quad((xi, ya, za), (xi, yb, zb), (xo, yb, zb), (xo, ya, za), "copper_dark", lod=MID, tint=255)
        for y in (ys[0], ys[-1]): z = arch(y); P = [(x, y, z), (x + n * .13, y, z), (x + n * .13, y, z + .45), (x, y, z + .45)]; P = P if (y == ys[-1]) == (n > 0) else P[::-1]; b.poly(P, "metal_panel_light", lod=FINE, tint=150)
        ribbon(b, path, (.05, top), (.05, top + .33), FIN, tint=50); ribbon(b, path, (.05, top + .33), (-.3, top + .33), FIN, tint=60); ribbon(b, path, (-.3, top + .33), (-.3, 37.6), WHITE, tint=105); ribbon(b, path, (0, top), (.05, top), FIN, lod=FINE)
    # underside: boards of satin brown metal laid across, .465 m wide in third bond with open joints (photograph ceext pulled flat; the length of the boards is a guess, one row of joints is seen)
    A, B = BX0 - .01, BX1 + .01; chord = lambda y: float(np.interp(-y, [-v for v in ys], [arch(v) for v in ys])) + .008; yy = [ys[0] - .465 * i for i in range(int((ys[0] - ys[-1]) / .465) + 1)] + [ys[-1]]; rnd = random.Random(4)
    under = lambda x0, x1, y0, y1, dz, mat, t, lod: b.quad((x0, y0, chord(y0) - dz), (x1, y0, chord(y0) - dz), (x1, y1, chord(y1) - dz), (x0, y1, chord(y1) - dz), mat, tint=t, lod=lod)
    for i, (y0, y1) in enumerate(zip(yy[:-1], yy[1:])):
        under(A, B, y0, y1, 0, "copper_dark", rnd.choice((190, 215, 225, 235, 245, 255)), FINE); under(A, B, y0 + .008, y0 - .008, .004, "paint_black", None, FINE)
        for x in (25.5 + 1.22 * (i % 3) + 3.66 * k for k in range(-1, 3)):
            if A + .2 < x < B - .2: under(x - .007, x + .007, y0, y1, .004, "paint_black", None, FINE)
    for y0, y1, lod in [(*q, (1,)) for q in zip(ys[:-1:2], ys[2::2])] + [(*q, FAR) for q in zip(ys[:-1:4], ys[4::4])]: under(A, B, y0, y1, 0, "copper_dark", 230, lod)
    b.poly([(BX0 + .2, BS - 2.43, 37.68), (BX1 - .2, BS - 2.43, 37.60), (BX1 - .2, -7.4, 37.60), (BX0 + .2, -7.4, 37.68)], WHITE, tint=135)
    # --- piers: blind panels toward the road in the north, glass in the south
    for w in marble_run(b, [(BX0, -8.55), (BX0, BN), (BX1, BN), (BX1, -7.55)], 27.9, foot=True):
        f = w[1]
        for x, wd in ((26.25, 1.40), (29.78, 2.75), (33.30, 1.40)): f.put(Panel(wd, 4.7, MARBLE, .32, lod2=False), x - BX0, 19.2); ledge(f, x - BX0 - wd / 2, x - BX0 + wd / 2, 19.2, .09, .04, STONE)
        if w.near: [patch(g, FOOT, 25.4, JOINT, 80 + i, share=SHARE) for i, g in enumerate(w)]
    for w in marble_run(b, [(BX1, BS - 2.43), (BX1, BS), (BX0, BS), (BX0, BS - 2.43)], 27.9, foot=True):
        f = w[1]
        for x, wd in ((26.25, 1.40), (29.78, 2.75), (33.30, 1.40)): f.put(Window(wd, 5.6, Fixed(stile=0), div_x=[0] if wd > 2 else [], div_z=[2.3, 3.0], **{**_b, "mat": DARK, "glass": "glass_curtain", "lod2": True}), BX1 - x, 18.3)
        if w.near: [patch(g, FOOT, 25.4, JOINT, 84 + i, share=SHARE) for i, g in enumerate(w)]
    # --- joints to the houses at both ends, a hand's breadth further in
    for q, z in (([(24.45, -6.60), (24.45, -8.60)], 37.6), ([(35.10, -8.60), (35.10, -7.40)], 37.6), ([(24.60, BS - 2.40), (24.60, BS - 3.5), (34.95, BS - 3.5), (34.95, BS - 2.40)], 37.5)): b.walls(q, z, None, FIN, closed=False, shadow=False, tint=60, thrift=True)
    b.walls([(BX0, BS - 2.42), (BX1, BS - 2.42)], 37.5, None, FIN, closed=False, shadow=False, tint=60, thrift=True)          # closed behind, whatever stands there
    b.poly([(24.6, BS - 3.5, 37.5), (34.95, BS - 3.5, 37.5), (34.95, BS - 2.4, 37.5), (24.6, BS - 2.4, 37.5)], FIN, lod=MID)


def entrance(b, w):
    """East front of the entrance block: two pairs of windows framed in pink marble, below them on the left the deep porch, on the right the sunk wall with the name"""
    f, n = w[0], w[1]; y0 = 21.64; lv = FINE if w.near else COARSE; top = 23.87
    for y in (24.97, 31.32): pair(f, y - y0, True)
    pair(n, 85.14 - 81.75, True)
    # --- porch: jambs of pink marble, a pier behind the left one, boarded ceiling, brick floor, two tall doors between side lights
    z0, a, c = 20.80, 22.355 - y0, 27.505 - y0; r = f.recess(Void(c - a, top - z0, passage=False, depth=1.9, reveal=PINK), (a + c) / 2, z0, mat=FIN, name="porch"); r.run.levels = f.run.levels; lf = Leaf("g", (), stile=.10, kick=.24, handle="bar")
    r.put(Curtain(4.56, top - z0 - .02, cols=[.27, .487, .704], rows=1, cap=(.06, .08), mat="metal_pewter", glass="glass_curtain", doors={1: lf, 2: lf}, depth=.05, use="lobby"), r.L / 2 + .285, z0)
    with f.on(0, 0, lod=lv) as p:
        p.quad((a, 0, z0 + .006), (c, 0, z0 + .006), (c, 1.9, z0 + .006), (a, 1.9, z0 + .006), "paver_brick"); p.quad((a, 1.9, top - .006), (c, 1.9, top - .006), (c, 0, top - .006), (a, 0, top - .006), "wood_soffit", tint=170)
        p.quad((a, .58, z0), (a + .55, .58, z0), (a + .55, .58, top), (a, .58, top), PINK); p.quad((a + .55, .58, z0), (a + .55, 1.9, z0), (a + .55, 1.9, top), (a + .55, .58, top), PINK)
    b.collide_box(*sorted((85.14 - .58, 85.14 - 1.9)), y0 + a, y0 + a + .55, z0, top)
    # --- the wall with the name, a hand's breadth further in
    a1, c1 = 28.45 - y0, 33.80 - y0; f.put(Panel(c1 - a1, top - 20.30, PINK, .18), (a1 + c1) / 2, 20.30)
    # --- glass on the north side
    n.put(Curtain(5.25, top - 20.78, cols=3, rows=[(21.35 - 20.78) / (top - 20.78)], cap=(.06, .08), mat=DARK, glass="glass_curtain", depth=.55, reveal=PINK, use="lobby"), 85.14 - 81.975, 20.78)
    if not w.near: return
    for i, g in enumerate((f, n)): patch(g, FOOT, TOP, JOINT, 26 + i, share=SHARE)
    cz = [FOOT, 21.88, 22.52, 23.07, top - .005]
    with f.on(0, 0, lod=FINE) as p:
        slabs(p, [(a + .004, a + .546, e, g) for e, g in zip(cz[:-1], cz[1:])], 5, y=.568, back=None, mats=PEACH); p.quad((a, .575, z0), (a + .55, .575, z0), (a + .55, .575, FOOT), (a, .575, FOOT), STONE, tint=DUSK)
        for x0, x1, u in ((0, .58, a + .004), (.58, 1.9, a + .554)):                                             # feet of granite at the jambs
            q = (u, x0, z0), (u, x1, z0), (u, x1, FOOT), (u, x0, FOOT); p.quad(*q, STONE, tint=DUSK)
        p.quad((c - .004, 1.9, z0), (c - .004, 0, z0), (c - .004, 0, FOOT), (c - .004, 1.9, FOOT), STONE, tint=DUSK)
        for u, v, r, L in ((a + .004, 0, 90, .58), (a + .556, .58, 90, 1.32), (c - .004, 1.9, -90, 1.9)):
            with p.at(u, v, 0, rot=r) as q: slabs(q, [(L * i / max(1, round(L)), L * (i + 1) / max(1, round(L)), e, g) for i in range(max(1, round(L))) for e, g in zip(cz[:-1], cz[1:])], int(10 * u) + r, y=-.010, back=None, mats=PEACH)
        for u in (a + 1.35, a + 2.75, a + 4.1): p.poly([(u - .07, .72, top - .012), (u - .07, .86, top - .012), (u + .07, .86, top - .012), (u + .07, .72, top - .012)], "lamp_glow")
        for u0, u1 in ((a + .60, a + 1.80), (a + 3.80, a + 5.13)): p.box(u0, u1, 1.80, 1.85, FOOT + .03, FOOT + .09, "metal_pewter", skip="LRB", bevel=0)
        X = [a1, 30.0 - y0, 32.25 - y0, c1]; Z = [FOOT, 21.88, 23.07, top]; slabs(p, [(u, v, e, g) for u, v in zip(X[:-1], X[1:]) for e, g in zip(Z[:-1], Z[1:])], 9, y=.174, mats=PEACH, tones=(150, 200)); p.quad((a1, .174, 20.3), (c1, .174, 20.3), (c1, .174, FOOT), (a1, .174, FOOT), STONE, tint=DUSK)
        for i, s in enumerate(("HEALTH", "SCIENCES", "RESEARCH", "BUILDING")): p.letters(s, .185, "paint_umber", x=31.13 - y0, z=22.76 - .257 * i, y=.168, tracking=.14)
    for u0, u1 in ((a, c), (a1, c1)):                                                                         # the pink stone shows as a thin line round both openings
        for q in ((u0 - .05, u0, FOOT, top + .05), (u1, u1 + .05, FOOT, top + .05), (u0, u1, top, top + .05)): smooth(f, *q, PINK, lod=FINE, tint=150)
    b.mark("light", 84.3, 24.9, 23.7, light="spot")


# ---- the café on the terrace -------------------------------------------------------------------------------------------------------------------------------------------
CX0, CX1, CY0, CY1 = 17.30, 34.34, 28.90, 41.21


def coffee(b):
    """A frame of pink marble slabs with glass set back in it: red chairs, white tables and round lamps inside"""
    z0, lo, hi, ft, T, D = 20.78, 24.90, 25.62, 21.55, 25.72, .55; WY, WP = 34.46, 40.24; NX, EY = CY1 - D, CX1 - .5; ring = [(CX1, WY1), (CX1, CY1), (CX0, CY1), (CX0, CY0)]
    ribbon(b, ring, (0, lo), (0, hi), PINK, tint=190); ribbon(b, ring, (-D, lo), (.013, lo), FIN, tint=90, lod=MID)
    ribbon(b, ring, (.03, hi), (.03, T), FIN, tint=50); ribbon(b, ring, (.03, T), (-.25, T), FIN, tint=60, lod=MID); ribbon(b, ring, (0, hi), (.03, hi), FIN, lod=FINE); b.poly([(CX1 - .01, WY1, T - .05), (CX1 - .01, CY1 - .01, T - .05), (CX0 + .01, CY1 - .01, T - .05), (CX0 + .01, CY0, T - .05), (WX0, CY0, T - .05), (WX0, WY1, T - .05)], "roof_membrane", tint=125)
    for i, (p0, p1, n) in enumerate(((ring[0], ring[1], 13), (ring[1], ring[2], 24), (ring[2], ring[3], 16))):
        L = float(np.hypot(p1[0] - p0[0], p1[1] - p0[1]))
        with b.at(*p0, 0, rot=math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))) as p: slabs(p, [(L * k / n, L * (k + 1) / n, lo, hi) for k in range(n)], 30 + i, y=-.012)
    # --- piers: pink slabs on a foot of granite, grey metal on the sides toward the glass
    g = b.ground(26, 41.3) - .5
    for x0, x1, y0, y1, sides in ((33.59, CX1, CY1 - .75, CY1, "NE"), (25.54, 26.27, NX, CY1, "N"), (CX0, CX0 + .75, WP, CY1, "NW")):
        b.box(x0 - .012 * ("W" in sides), x1 + .012 * ("E" in sides), y0, y1 + .012, g, lo, FIN, skip="TDB" + {"NE": "R", "N": "", "NW": "L"}[sides], bevel=0, tint=70, lod=ALL); b.collide_box(x0, x1, y0, y1, g, lo)
        for s in sides:
            (px, py), r, L = {"N": ((x1, y1), 180, x1 - x0), "E": ((x1, y0), 90, y1 - y0), "W": ((x0, y1), 270, y1 - y0)}[s]
            with b.at(px, py, 0, rot=r) as p:
                p.quad((0, 0, ft), (L, 0, ft), (L, 0, lo), (0, 0, lo), PINK, tint=190); p.quad((0, -.004, g), (L, -.004, g), (L, -.004, ft), (0, -.004, ft), STONE, tint=DUSK); slabs(p, [(0, L, e, h) for e, h in ((ft, 22.39), (22.39, 23.18), (23.18, 23.96), (23.96, 24.17), (24.17, lo))], int(x0 * 7) + r, y=-.012)
    with b.at(25.88, CY1 + .006, 23.56, rot=180, lod=FINE) as p: p.box(-.25, .25, -.17, 0, -.09, .07, "paint_charcoal", skip="B"); p.poly([(-.2, -.15, -.092), (-.2, -.03, -.092), (.2, -.03, -.092), (.2, -.15, -.092)], "lamp_glow")
    # --- glass
    M = "metal_taupe"; zs = [21.70, 24.43]; k = dict(mat=M, d=.05, w=.07, pane=95)
    grid_wall(b, (EY, WY1 + .06), (EY, CY1 - .75), z0, lo, [1.533 * i for i in range(1, 6)], zs, **k); u = 1.83
    grid_wall(b, (33.59, NX), (33.59 - 3 * u, NX), z0, lo, [u, 2 * u], zs, ends=(1, 0), **k); grid_wall(b, (33.59 - 3 * u, NX), (26.27, NX), z0, lo, [], [23.42, 24.43], **k); grid_wall(b, (25.54, NX), (CX0 + .75, NX), z0, lo, [1.87 * i for i in (1, 2, 3)], zs, **k)
    with b.at(33.59 - 3 * u, NX, 0, rot=180, lod=FINE) as p:                                                       # double door in the bay beside the pier
        for u0 in (.06, .93):
            for q in ((u0, u0 + .10, z0 + .01, 23.36), (u0 + .73, u0 + .83, z0 + .01, 23.36), (u0 + .10, u0 + .73, z0 + .01, z0 + .20), (u0 + .10, u0 + .73, 23.26, 23.36)): p.box(*q[:2], -.05, .02, *q[2:], M, skip="B", bevel=0)
        for s in (-1, 1): p.pipe([(.91 + s * .11, -.11, 21.35), (.91 + s * .11, -.11, 23.1)], .015, "aluminium", n=(5, 0, 0))
        p.mark("door", .92, 0, z0)
    b.box(CX0 + .75, 33.59, NX - .04, CY1 - .02, g, z0 - .01, STONE, skip="LRFD", bevel=0, lod=ALL, tint=DUSK); b.box(EY - .04, CX1 - .02, WY1, CY1 - .75, g, z0 - .04, STONE, skip="FBLD", bevel=0, lod=ALL, tint=DUSK)      # sill under the glass
    # --- the west side: a wide opening beside the corner, then a closed wall of slabs up to the new house
    grid_wall(b, (CX0 + D, WP), (CX0 + D, WY), z0, lo, [1.93, 3.86], zs, **k); b.box(CX0 + .02, CX0 + D + .04, WY, WP, g, z0 - .01, STONE, skip="FBRD", bevel=0, lod=ALL, tint=DUSK)
    b.quad((CX0 + D, WY, g), (CX0, WY, g), (CX0, WY, lo), (CX0 + D, WY, lo), FIN, tint=70)
    v = b.walls([(CX0, WY), (CX0, CY0)], lo, None, PINK, closed=False, tint=190, shadow=False, thrift=True); v.zone(-9, ft, STONE, tint=DUSK); Z = [ft, 22.39, 23.18, 23.96, lo]; L = WY - CY0
    with v[0].on(0, 0) as p: slabs(p, [(e, h, c0, c1) for i, (c0, c1) in enumerate(zip(Z[:-1], Z[1:])) for e, h in zip([0, *np.arange(.7 if i % 2 else 1.4, L - .3, 1.4)], [*np.arange(.7 if i % 2 else 1.4, L - .3, 1.4), L])], 77, y=-.012)
    # --- inside: floor, ceiling and two walls also show from further away
    x0, x1, y0, y1 = CX0 + .3, EY - .1, WY1 + .02, NX - .1; F = z0 + .01; b.poly([(x0, y0, F), (x1, y0, F), (x1, y1, F), (x0, y1, F)], "step_concrete", tint=90); b.poly([(x0, y0, lo - .02), (x0, y1, lo - .02), (x1, y1, lo - .02), (x1, y0, lo - .02)], "wood_soffit", tint=190)
    b.quad((x0, y0, F), (x0, WY, F), (x0, WY, lo), (x0, y0, lo), "wood_soffit", tint=150); glow(b, (x1, y0), (x0, y0), F, lo, ALL)
    with b.at(0, 0, 0, lod=FINE) as p:
        p.quad((29.8, y0 + .03, 22.45), (31.0, y0 + .03, 22.45), (31.0, y0 + .03, 23.2), (29.8, y0 + .03, 23.2), "sign_dark"); p.box(21.0, 29.4, y0, y0 + .10, F, lo - .02, "terracotta_red", skip="BD", bevel=0, tint=20)
        p.box(20.2, 24.8, y0 + 1.5, y0 + 2.2, F, F + 1.05, "wood_door", top="paint_bluegrey", skip="D", bevel=0); p.box(20.6, 24.4, y0 + .15, y0 + .55, F + 1.35, F + 1.40, "aluminium", skip="", bevel=0)
        for x, y in ((31.6, 33.0), (31.9, 36.0), (31.5, 39.0), (28.6, 34.4), (28.3, 38.6), (23.7, 38.9), (20.6, 38.7), (20.3, 35.2), (24.6, 35.9)):
            with p.at(x, y, F, rot=math.degrees(x * 3) % 90) as g:
                g.revolve(turned((.40, .71), (.40, .75), (.0, .75)), "paint_white", n=(12, 0, 0), caps=False); g.box(-.035, .035, -.035, .035, 0, .72, "metal_pewter", skip="TD", bevel=0); g.box(-.22, .22, -.22, .22, 0, .03, "metal_pewter", skip="D", bevel=0)
                for r in (0, 90, 180, 270) if int(x * 10) % 3 else (0, 180):
                    with g.at(0, 0, 0, rot=r + 20) as h:
                        h.box(-.21, .21, .55, .95, .43, .47, "paint_red", skip="", bevel=0); h.box(-.21, .21, .92, .95, .47, .84, "paint_red", skip="D", bevel=0); [h.box(u - .012, u + .012, v - .012, v + .012, 0, .43, "metal_pewter", skip="TD", bevel=0) for u in (-.19, .19) for v in (.57, .93)]
        for x, y in ((31.4, 34.5), (31.4, 37.8), (27.6, 36.4), (22.8, 37.6), (20.0, 37.0)):
            p.box(x - .008, x + .008, y - .008, y + .008, 23.35, lo, "paint_charcoal", skip="TD", bevel=0)
            with p.at(x, y, 0) as g: g.revolve(turned((.38, 23.05), (.35, 23.20), (.18, 23.32), (.0, 23.36)), "paint_charcoal", n=(12, 0, 0), caps=False); g.poly([(.36 * math.cos(t), .36 * math.sin(t), 23.06) for t in np.linspace(0, -2 * math.pi, 13)[:-1]], "lamp_glow")
        for q in (((33.55, NX - .16), (28.12, NX - .16)), ((25.5, NX - .16), (18.1, NX - .16))): (xa, ya), (xb, yb) = q; p.quad((xa, ya, 23.95), (xb, yb, 23.95), (xb, yb, 24.4), (xa, ya, 24.4), "glass_frosted", tint=150)         # blinds, half way up
        for x in (30.5, 22.0): p.mark("light", x, 36.0, 24.5, light="spot")


EV = [(EWS, SY0), (EWS, ES), (84.88, ES), (84.88, -.60), (EEM, -.60), (EEM, 21.64), (85.14, 21.64), (85.14, 34.69), (EEN, 34.69), (EEN, 82.88), (NE_, 82.88), (NE_, NN), (NW_, NN), (NW_, YN), (EWN, YN), (EWN, SY1)]
PE = [(54.10, SY0), (54.10, -4.62), (81.80, -4.62), (81.80, -.55), (81.80, -.45), (81.80, 21.80), (84.98, 21.80), (84.98, 34.00), (77.84, 34.00), (77.84, 82.40), (74.10, 82.40), (74.10, 87.50), (53.80, 87.50), (53.80, 82.40), (50.10, 82.40), (50.10, SY1)]
PZ, DECK, COVER = 39.75, 38.15, 37.85                        # top of the parapet, middle of the deck, upper edge of the white cover on the eaves (lidar of 2018)


def boards(b, ring, z0=COVER - .1, z1=PZ, *, closed=False, th=.3):
    """The parapet of lapped grey boards"""
    m = "metal_taupe_light"; ribbon(b, ring, (0, z0), (0, z1), m, closed=closed); ribbon(b, ring, (0, z1), (-th, z1), m, closed=closed, lod=MID); ribbon(b, list(ring)[::-1], (th, z0), (th, z1), m, closed=closed, lod=MID)
    for h in (.2, .46, .72, .98, 1.24): ribbon(b, ring, (.006, z1 - h - .011), (.006, z1 - h + .011), "paint_charcoal", closed=closed, lod=FINE)


def strip(b, A, za, C, zc, mat, lod=ALL, tint=None):
    """Sheet between two lines of points, A outside, C inside"""
    n = len(A); P = np.vstack([np.c_[np.asarray(A, float), np.full(n, za)], np.c_[np.asarray(C, float), np.full(n, zc)]]); i = np.arange(n - 1); b.tris(P, np.r_[np.c_[i, i + 1, i + n + 1], np.c_[i, i + n + 1, i + n]], mat, crease=30, uv=P[:, :2], lod=lod, tint=tint)


def roofs(b):
    # --- eaves
    k = dict(lift=LIFT, inner=.5, soffit="wood_ceiling_red", blade="metal_taupe"); a = [(WX1, TY1), (WX1, KY0)]; c = [(WX1, KY1), (WX1, WY1), (WX0, WY1), (WX0, WY0), (24.2, WY0)]; far = dict(lift=LIFT, soffit="wood_ceiling_red", blade="metal_taupe"); low = dict(parapet=PZ, back=-.36, deck=COVER - .28)
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(EV), axis=0).T))]; ax = [y + MN / 2 for y in AX]
    axes = [SY0 - y for y in ax if -7 < y < 17] + [L[1] + 1.66 * i - .1 for i in range(3, 12, 2)] + [L[1] + 21.6, L[1] + 24.8, L[1] + 27.7] + [L[2] + 3.6] + [L[4] + y + .6 for y in ax if 0 < y < 20] + [L[6] + u for u in (3.55, 6.52, 9.5)] + [L[8] + y - 34.69 for y in ax if 37 < y < 82] + [L[11] + 3.2 * i + 2.2 for i in range(6)] + [L[14] + YN - y for y in ax if 29 < y < 82]
    with b.at(lod=FINE):
        eave(b, a, [4.10 - TY1 + 3.81 * i for i in range(5)], REACH, z=SOFW, cover=WHITE, **low, **k)
        eave(b, c, [WY1 - KY1 + WX1 - x for x in (31.1, 27.65, 24.2)] + [WY1 - KY1 + WX1 - WX0 + WY1 - y for y in (27.0, 23.17, 19.35, 15.53, 11.72, 7.91, 4.10, .29, -3.55)], REACH, z=SOFW, hips=(1, 2, 3), cover=WHITE, **low, **k)
        eave(b, EV, axes, REACH, z=SOFE, hips=(1, 2, 3, 6, 7, 9, 11, 12, 14), parapet=None, **k)
    for q in (a, c): eave_far(b, q, REACH, z=SOFW, **low, **far)
    eave_far(b, EV, REACH, z=SOFE, parapet=None, far=[p for i, p in enumerate(EV) if i not in (3, 4)], **far)
    s1 = REACH - 1.03; strip(b, off(EV, s1), SOFE + LIFT + .64, PE, COVER, WHITE, lod=FINE, tint=135); strip(b, off(EV, REACH), SOFE + LIFT + .5, PE, COVER, WHITE, lod=COARSE, tint=120); boards(b, PE)
    for x0, x1, y1 in ((EWS, GX0, -4.20), (GX1, 77.61, -6.00)): b.poly([(x0, ES, SOFE + .02), (x0, y1, SOFE + .02), (x1, y1, SOFE + .02), (x1, ES, SOFE + .02)], FIN, tint=90)
    # --- decks: years of dust on them, so they are greyer than the covers of the eaves; that of the west wing falls to both sides
    y0, y1 = WY0 + .4, WY1 - .4; m = "roof_membrane"
    for q in ([(21.0, y0, 38.02), (27.8, y0, 38.36), (27.8, y1, 38.36), (21.0, y1, 38.02)], [(27.8, y0, 38.36), (34.5, y0, 38.02), (34.5, y1, 38.02), (27.8, y1, 38.36)]): b.poly(q, m, tint=112)
    b.poly([(*p, DECK) for p in PE], m, tint=112); z = DECK - .2
    with b.at(0, 0, 0, lod=MID) as p:
        p.box(21.1, 34.3, WY0 + .5, -5.2, 37.5, 39.5, "metal_taupe_light", top=WHITE, skip="D"); p.box(72.95, 75.35, 55.6, 83.0, z, 39.84, "metal_taupe_light", top=WHITE, skip="D")
        p.box(55.4, 72.4, 35.3, 59.5, z, 38.36, WHITE, skip="DFB", tint=115)                                   # floor of the well, seen below both red walls
        p.box(59.1, 68.9, 43.9, 51.6, 38.3, 39.55, "hvac", skip="D", tint=100)                                 # frame below the cooling towers
    # --- plant rooms behind red clay shingles, the open well between them
    fy = [79.85 - 6.4 * i for i in range(1, 10)]; RS = [(59.30, 2.10), (76.67, 2.10), (76.67, 28.41), (72.76, 28.41), (72.76, 35.40), (55.06, 35.40), (55.06, SY1), (55.10, SY1), (55.10, 20.9), (59.30, 20.9)]; RN = [(55.06, 59.40), (72.76, 59.40), (72.76, 79.81), (55.06, 79.81)]
    sh = lambda i, us: [(i, u) for u in us]; T = RT
    red(b, RS, T, DECK - .05, sh(0, (5.8, 11.6)) + sh(1, (6.4, 12.8, 19.2, 26.2)) + sh(5, (.65, 6.95)), tint=210); red(b, RN, T, DECK - .05, sh(3, [79.81 - y for y in fy if 59.6 < y < 79.7]) + sh(1, [y - 59.4 for y in fy if 59.6 < y < 79.7]) + sh(2, (5.9, 11.8)), tint=210)
    for q in (RS, RN): white_top(b, q, T, .38, edge=.35)
    ends_ = (.45, 23.55); screen(b, [(55.06, 59.40), (55.06, 35.40)], T, DECK - .05, UNDER, [59.4 - y for y in (54.0, 47.1, 41.15)] + [*ends_]); screen(b, [(72.76, 35.40), (72.76, 59.40)], T, DECK - .05, UNDER, [y - 35.4 for y in (41.15, 47.1, 54.0)] + [*ends_])
    solar(b)
    for x in (61.9, 65.8):
        for y in (45.63, 49.4): guard(b, x, y, 44.62, 1.3, w=.36)
    for x in (66.8, 64.6, 62.3):                                                                             # mouths in the top of the southern plenum
        c = lambda n, r, z: [(x + r * math.cos(t), 36.88 + r * math.sin(t), z) for t in np.linspace(0, 2 * math.pi, n + 1)[:-1]]; b.poly(c(12, .56, 43.99), "shadow_void", lod=FINE); b.poly(c(6, .6, 44.0), "shadow_void", lod=(1,))
    with b.at(53.1, 80.0, DECK) as p: p.revolve(turned((1.35, 0), (1.35, .45), (1.95, .6), (1.93, 1.0), (1.7, 1.65), (1.2, 2.2), (.6, 2.5), (0, 2.58)), "paint_white", n=(16, 8, 5), caps=False, tol=(0, .08, .45))                                      # white dome beside the northern box (aerial photographs of June 2024)


RT, UNDER = 44.76, 40.0                                     # top of the red walls; lower edge of the two that stand free beside the well
# the solar modules one by one, from the aerial photograph of October 2025: row -> (first, last) of the columns that lie side by side
CELL, X0_ = 1.99, 60.65
SOLAR = ((3.75, {0: ((0, 2), (5, 6)), 1: ((0, 0), (2, 2), (4, 6)), 2: ((0, 6),), 3: ((0, 5),), 4: ((0, 0), (2, 5)), 5: ((0, 2), (4, 6)), 6: ((0, 6),), 7: ((0, 2), (4, 6)), 8: ((0, 6),), 9: ((1, 6),), 10: ((0, 6),), 11: ((0, 3), (5, 6)), 12: ((0, 0), (2, 4), (6, 6)),
                 13: ((-2, 6),), 14: ((-2, 2), (4, 6)), 15: ((-2, 3), (6, 6)), 16: ((-1, 4),), 17: ((-2, 1), (3, 4)), 18: ((-2, 4),), 19: ((-2, 2), (4, 4)), 20: ((-2, -2), (1, 4))}),
         (61.4, {0: ((-1, 4),), 1: ((-2, -2), (0, 0), (2, 2), (4, 4)), 2: ((-2, -2), (0, 4)), 3: ((-2, 4),), 4: ((-2, 1), (3, 4)), 5: ((-2, 0), (2, 4)), 6: ((-2, 0), (2, 4)), 7: ((-2, 4),), 8: ((-2, 4),), 9: ((-2, 4),), 10: ((-2, 2),), 11: ((-2, 0), (2, 3))}))


def solar(b):
    """Dark modules on both red boxes, 10 degrees toward the front; from far away one grey sheet a field"""
    z = RT - .38; h, d = .10, .98
    with b.at(0, 0, 0) as p:
        for y0, rows in SOLAR:
            for k, runs in rows.items():
                for i, j in runs:
                    x0, x1 = X0_ + CELL * i - .98, X0_ + CELL * j + .98; y = y0 + 1.49 * k - d / 2; n = j - i + 1; P = [(x0, y, z + h), (x1, y, z + h), (x1, y + d, z + h + .17), (x0, y + d, z + h + .17)]
                    p.poly(P, "solar_array", uv=np.array([(0, 0), (n * 2.1, 0), (n * 2.1, 1.05), (0, 1.05)]), lod=MID); p.quad((x1, y + d, z), (x0, y + d, z), (x0, y + d, z + h + .17), (x1, y + d, z + h + .17), "metal_panel_light", lod=FINE, tint=90)
        for q in ([(59.7, 3.1), (73.6, 3.1), (73.6, 23.0), (73.6, 27.6), (69.6, 27.6), (69.6, 34.1), (55.75, 34.1), (55.75, 23.0), (59.7, 23.0)], [(55.8, 60.8), (69.6, 60.8), (69.6, 78.4), (55.8, 78.4)]): p.poly([(*e, z + .2) for e in q], "roof_membrane_grey", lod=FAR, tint=60)


def seats(b, x, y, z, chairs):
    """A table of the court; from more than 50 m its chairs are a seat and a back"""
    with b.at(lod=FINE): cafe(b, x, y, z, chairs)
    M = "paint_bluegrey"
    with b.at(x, y, z, lod=(1,)) as p:
        c = [(.45 * math.cos(t), .45 * math.sin(t), .75) for t in np.linspace(0, 2 * math.pi, 7)[:-1]]; p.poly(c, M, tint=95); p.quad((-.05, 0, 0), (.05, 0, 0), (.05, 0, .75), (-.05, 0, .75), "metal_pewter")
        for a in chairs:
            with p.at(.8 * math.cos(math.radians(a)), .8 * math.sin(math.radians(a)), 0, rot=a - 90) as q: q.quad((-.26, -.22, .43), (.26, -.22, .43), (.24, .2, .4), (-.24, .2, .4), M, tint=90); q.quad((-.27, .2, .4), (.27, .2, .4), (.24, .3, .82), (-.24, .3, .82), M, tint=90); q.quad((.27, .21, .4), (-.27, .21, .4), (-.24, .31, .82), (.24, .31, .82), M, tint=90)


def fittings(b):
    """Box lamps on the walls, bollards in the yard, machines in the well between the two red boxes, the timber corner under the stair"""
    for x, y, z, rot in ((22.40, WY0, 21.0, 0), (71.46, -6.0, 23.3, 0), *[(EWN, y, 19.22, -90) for y in (85.04, 81.02, 77.79, 73.84)]):
        with b.at(x, y, z, rot=rot, lod=FINE) as p: p.box(-.2, .2, -.12, 0, -.08, .08, "paint_umber", skip="BD"); p.quad((-.2, 0, -.08), (.2, 0, -.08), (.2, -.12, -.08), (-.2, -.12, -.08), "lamp_glow"); p.mark("light", 0, -.3, -.1, light="spot")
    for y in (72.6, 78.79, 79.83, 86.35):
        with b.at(EWN - .35, y, 14.38) as p: p.pipe([(0, 0, -.3), (0, 0, 1.05)], .08, "cloth_gold", n=(8, 0, 0)); p.collide_box(-.08, .08, -.08, .08, -.2, 1.05)
    for x, y, a in TABLES: seats(b, x, y, court_floor(x, y), a)                                                # they stand in the court of Building II
    with b.at(0, 0, 0, lod=FINE) as p:                                                                        # photograph by the lighting designers: slats of light timber and a bench below the first flight
        p.quad((46.62, SY0 + .13, 20.92), (46.62, SY0 + .13, 22.98), (46.62, 22.88, 22.98), (46.62, 22.88, 20.92), "wood_soffit", tint=200)
        for i in range(34): y = SY0 + .2 + i * .135; p.quad((46.64, y, 20.92), (46.64, y + .05, 20.92), (46.64, y + .05, 22.98), (46.64, y, 22.98), "paint_umber")
        p.box(46.6, 49.4, 22.25, 22.88, 20.9, 21.33, "wood_soffit", top="paint_bluegrey", skip="LBD", bevel=0, tint=190); p.box(46.6, 47.25, 19.2, 22.25, 20.9, 21.33, "wood_soffit", top="paint_bluegrey", skip="LBD", bevel=0, tint=190)
        for x, z in ((48.05, 21.5), (48.35, 21.75)): p.quad((x, 22.88, z), (x + .07, 22.88, z), (x + .07, 22.88, z + 1.1), (x, 22.88, z + 1.1), "lamp_cool")


def solids(b):
    """What casts the long shadows: masses, eaves, bridge"""
    ring = lambda *q: [tuple(map(float, e)) for e in q]; pr = lambda q, z0, z1: b.shadow(*prism_mesh(ring(*q), z0, z1)); rect = lambda x0, x1, y0, y1, z0, z1: b.shadow_box(x0, x1, y0, y1, z0, z1)
    q = [(WX0, WY0), (WX1, WY0), (WX1, WY1), (WX0, WY1)]; lid(b, q, 16.5); lid(b, q, DECK - .05); fence(b, [*q, q[0]], 16.5, PZ); [eave_shade(b, p, REACH, z=SOFW, lift=LIFT) for p in ([(WX1, TY1), (WX1, KY0)], [(WX1, KY1), (WX1, WY1), (WX0, WY1), (WX0, WY0), (24.2, WY0)])]
    rect(TX0, TX1, TY0, TY1, 16.5, 41.9); rect(WX1, SX0, KY0, KY1, 18.0, 38.4); pr([(SX0, SY0), (59.27, SY0), (59.27, 20.9), (55.07, 20.9), (55.07, SY1), (SX0, SY1)], 18.0, 41.8)
    r1, r2 = [(EWS, -4.20), (GX0, -4.20), (GX0, ES)], [(GX1, ES), (GX1, -6.00), (77.61, -6.00), (77.61, ES)]; rest = [*EV[2:], (EWS, SY1)]                                     # the east wing stands back under its roof beside the glazed stair hall
    lid(b, [*r1, *r2, *rest], 15.0); lid(b, [(EWS, ES), *rest], DECK - .05); fence(b, r1, 15.0, DECK - .05); fence(b, r2, 15.0, DECK - .05); fence(b, [r1[2], r2[0]], 15.0, PZ); fence(b, [r2[3], *rest, r1[0]], 15.0, PZ); fence(b, [r1[0], (EWS, ES), r1[2]], SOFE, PZ); fence(b, [r2[0], r2[3]], SOFE, PZ); eave_shade(b, EV, REACH, z=SOFE, lift=LIFT)
    for x in (55.18, 72.63): fence(b, [(x, 35.4), (x, 59.4)], UNDER, 44.7)
    rect(CX0, CX1, CY0, CY1, 24.9, 25.72); y = np.linspace(BS - 2.4, BN + 2.6, 8)
    for a, c in zip(y[:-1], y[1:]): b.shadow(*box_mesh(BX0, BX1, a, c, arch(min(max((a + c) / 2, BS), BN)), 37.7, bottom=False))
    rect(BX0, BX1, BN, WY0, 16.5, 28.0); rect(BX0, BX1, BS - 2.4, BS, 15.0, 28.0)


def notes(b):
    """What the script tells the game and the next reader"""
    b.entrance = (85.14, 24.93); pave_ = lambda *q: b.paving.append(np.round(b.campus(np.array(q, float)), 2).tolist())
    pave_((85.2, 22.3), (92.0, 22.3), (92.0, 27.6), (85.2, 27.6)); pave_((77.9, 50.9), (84.2, 50.9), (84.2, 53.4), (77.9, 53.4)); pave_((CX0, CY1 + .05), (CX1 + .1, CY1 + .05), (CX1 + .1, CY1 + 2.2), (CX0, CY1 + 2.2))
    b.foot_ok(4, "photographs 033 and tk10: the glass beside the entrance and that of the café reach down to the paving", x=81.98, y=34.14, r=4)
    for x, y in ((81.51, 5.0), (77.55, 40.4), (77.55, 60.0), (81.51, 16.0)): b.foot_ok(4, "photograph tk5 of 2013: the sills of the ground floor lie at 21.43, some 0.6 m above beds of mulch", x=x, y=y, r=12)
    b.foot_ok(12, "photograph tk5: a short walk leads from the side door to the pavement of the road, it is asked for in b.paving", x=77.85, y=52.17, r=3)
    b.foot_ok(11, "a sill of 6 cm: the drawn ground, a grid of one metre, lies that much below the floor", x=77.85, y=52.17, r=3)
    for s in ("The north end (glass, box of grey-brown metal, retaining wall of the yard) is known from one photograph of the north-west side and from the air: storeys and outline are measured, the division of the glass repeats that of the south front.",
              "Rooms behind the glass of the café: the red chairs, white tables, round lamps and the red wall are read through the panes in photographs of 2022 and 2023, their places are free.",
              "The west side of the café south of the wide opening is closed since the passage to HSRB II was built (2023); its joints repeat those of the other sides.",
              "Roofs: heights from the lidar of 2018, colours from the aerials of June 2024 and October 2025. Every solar module is placed as it lies in 2025; their height over the roof and their tilt are guessed. The machines of the well "
              "between the red boxes stand in tools/buildings/roofs/hsrb-1.json (positions .3 m, heights .15 m; what the smaller ones are is guessed). The white dome is younger than the lidar, its height is guessed.",
              "The two red walls beside that well hang 1.6 m above the deck on piers: seen on an aerial photograph of spring 2013 for the east one, for the west one from the sun on the deck behind it in 2025.",
              "The shield and the name of the university on the middle windows of the Brumley Bridge are left out on purpose.",
              "Walled yard north of the loading court: outlines and heights of the walls and of every machine come from aerial photographs of June 2024 and October 2025 (.3 m; .4 m). What the machines are, their doors, louvres, feet and pipes, the stairs with the gate and the railing, the doors of the small rooms and the colour of the walls are guessed. From the pavement one sees only the wall, which is higher than the machines.",
              "Curved wall of the loading court: plan from the same aerials (.3 m), its falling top from the lengths of its shadow (.4 m); the picket fence on it repeats the one of 2013."): b.note(s)


def build():
    b = Building("hsrb-1", "Health Sciences Research Building I", osm=["way/167773028", "way/167773027"], origin=ORIGIN, angle=ANGLE, datum=0, floors=[14.2, L1, L2, L3, L4]); b.thrift = "far"
    west_wing(b); east_wing(b); stair_hall(b); link(b); stair_tower(b); lift_tower(b); north_end(b); yard(b); bridge(b); coffee(b); roofs(b); fittings(b); solids(b); notes(b); unseen(b)
    return b


if __name__ == "__main__": build().save(check="--check" in sys.argv)
