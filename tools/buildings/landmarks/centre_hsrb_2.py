"""Health Sciences Research Building II (HOK, opened 2023), with the glazed hall that joins it to HSRB I.

Measured on nine solved photographs and aerials (tools/buildings/poses/hsrb-2.json); there is no lidar, the house is younger than the flight of 2018.
The design grid came out of the photographs: storeys of 14'-0", marble courses of 2'-0", axes of 10'-0" on the road side and 10'-6" on the north side.
Frame: x along the road front, y into the house, z = elevation - 280. The road front bends: straight in the east, an arc of 52 m radius, straight again to the west corner."""
import functools, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit.mesh import prism_mesh, newell
from _hsrb_parts import *
from _hsrb_parts import _tris as kit_tris
from _hsrb_roofs import *

S, M, MN = 4.2672, 3.048, 3.2                               # storey; axes of the road wing and of the north wing
L1 = 20.80; L2, L3, L4, L5, L6 = (L1 + S * i for i in range(1, 6))
BASE, TOP, FOOT = 23.85, 23.85 + 31 * H, 23.6              # the marble: first bed joint, upper edge, lower edge of the white strip below it
SILLS = [BASE + H * (3 + 7 * i) for i in range(4)]
SOF = 45.45                                                 # timber soffit at the wall
GLASS, LOW, FRAME, FIN = "glass_teal", "glass_curtain", "metal_pewter", "metal_taupe"        # clearer panes in the band below the marble, where one sees into the rooms
BARS = "paint_charcoal"                                       # in the band: nearly black on every photograph
PANE = "glass_petrol"                                       # in the marble: a green solar glass, mint at a slant (photograph ceext), dark or blue seen straight on (037)

# ---- plan ------------------------------------------------------------------------------------------------------------------------------------------------------
EC, R, AN = np.array([.56, .82]), 52.3, math.radians(18.2); CEN = np.array([EC[0] - 34.4, EC[1] + R]); JOINTS = [30.85, 34.1, 37.35, 40.6, 43.8, 46.96]
_arc = lambda u: CEN + R * np.array([-math.sin(AN - (u - 30.35) / R), -math.cos(AN - (u - 30.35) / R)])
WC = _arc(30.35) + 30.35 * np.array([-math.cos(AN), math.sin(AN)]); NW = np.array([-72.1, 35.35]); TE = np.array([EC[0], 14.35])
FRONT = [WC, *[_arc(u) for u in JOINTS], EC]                # the road front, u from the west corner; the windows of the bend sit in the middle of its five facets
ROAD = [NW, *FRONT, TE]                                     # the marble of the road wing: west end, road front, east end
AXW = [.25 + M * k for k in range(10)]; AXE = [81.36 - .65 - M * k for k in range(10, 0, -1)]; AXES = AXW + JOINTS + AXE
AXWEST = [2.63 + M * k for k in range(7)]; AXEAST = [2.16 + M * k for k in range(4)]

north = lambda x: 68.4 + (x - 7.25) * .0552                  # face of the marble on the north side, east part
NE0, NE1 = np.array([4.0, north(4.0)]), np.array([-18.8, north(-18.8)]); NW0, NW1 = np.array([-44.76, 61.36]), np.array([-65.5, 51.57])
BEND = [NE1, np.array([-23.7, north(-23.7)])]               # front of the balconies: straight on, then an arc of 56.7 m radius
_c = BEND[1] + 56.7 * np.array([.0551, -.9985])
_a0 = math.atan2(*(BEND[1] - _c)[::-1]); _a1 = math.atan2(*(NW0 - _c)[::-1]); BEND += [_c + 56.7 * np.array([math.cos(a), math.sin(a)]) for a in np.linspace(_a0, _a1, 7)[1:-1]] + [NW0]
LC, LN, LW, LP = np.array([10.15, 55.85]), np.array([7.76, 68.43]), np.array([-70.5, 49.3]), np.array([-67.9, 43.95])    # louvre lines: south-east, north-east, north-west corner, pier at the stair hall
AT0, AT1 = np.array([-5.44, 28.27]), np.array([-13.31, 43.49])  # the glass wall of the atrium
SB = [np.array([3.82, 25.1]), np.array([3.82, 27.72]), np.array([-3.65, 28.16]), AT0]   # glass box of the stair, then the white pier
AXN = [.35 + MN * k for k in range(8)]
TOWER = [(-.92, 14.25), (4.4, 14.25), (4.4, 25.1), (-.92, 25.1)]
LINK = [(4.4, 23.5), (17.4, 23.5), (17.4, 28.4), (4.4, 28.4)]


def frac(vals, a, h): return [(v - a) / h for v in vals]


# ---- openings --------------------------------------------------------------------------------------------------------------------------------------------------
UP = SILLS[0] - L2                                           # a sill above its floor
LIGHTS = [(SILLS[0], L3 - .68, [27.68, 28.18], (2,)), (L3, L4 - .68, [L3 + .45, L4 - 1.68, L4 - 1.18], (0, 3)), (L4, L5 - .68, [L4 + .45, L5 - 1.68, L5 - 1.18], (0, 3)), (L5, SILLS[3] + 4 * H, [L5 + .45, 40.38], (0,))]


@functools.lru_cache(None)
def single(field, shade=None, cloth=0):
    """A pane under an enamelled field that hides the ceiling. shade: height above the sill to which the cloth shade hangs down.
    field, cloth: their seeds, see tone()"""
    return Window(1.46, 4 * H, Fixed(stile=0) if shade is None else Shaded(shade, UP, cloth), div_z=[4 * H - .55], lights={(0, 1): Enamel(UP, seed=field)}, frame=.075, mullion=.075, mat="paint_white", glass=PANE, depth=.42, reveal="marble_white")


@functools.lru_cache(None)
def light(w, k, low, field, shade=None, cloth=0):
    """One light of a group, storey k. low: the ceiling hangs lower there, one more row of fields is closed"""
    a, c, bars, shut = LIGHTS[k]; up = UP if k == 0 else 0; shut = (*shut, 2) if low and k in (1, 2) else shut
    return Window(w, c - a, Fixed(stile=0) if shade is None else Shaded(shade, up, cloth), div_z=[z - a for z in bars], lights={(0, i): Enamel(up, seed=field) for i in shut}, frame=.07, mullion=.07, mat="paint_white", glass=PANE, depth=.34, reveal="marble_white", lod2=False)


def group(f, u0, u1, piers, shades={}, dark=()):
    """Lights of four storeys in one sunk frame of smooth marble. One laboratory lies behind each storey of it, or two next to each other (a room of the game is
    at most 12 m wide): their lamps are on or off together. shades: {(storey, light): height above the sill}; dark: storeys without light at night, None = by chance"""
    n = f.recess(Void(u1 - u0, SILLS[3] + 4 * H - SILLS[0], passage=False, depth=.39, reveal="marble_white"), (u0 + u1) / 2, SILLS[0], mat="marble_white"); n.run.levels = f.run.levels; d = n.L / 2 - (u0 + u1) / 2
    cuts = [round(v, 3) for v in (u0, *[x for q in piers for x in (q - .32, q + .32)], u1)]; l = COARSE if f.run.flat is True else FAR; rnd = random.Random(f"group {f.i} {u0:.1f}"); lit = [rnd.random() < .85 if dark is None else k not in dark for k in range(4)]; half = (u0 + u1) / 2 if len(piers) > 2 else 1e9; room = lambda k, u: behind(lit[k], u / 3.05 + 3 * f.i, k)
    for i in range(0, len(cuts), 2):
        for k in range(4): s = shades.get((k, i // 2)); r = room(k, u0 + 2 if (cuts[i] + cuts[i + 1]) / 2 < half + .5 else u1 - 2); o = light(round(cuts[i + 1] - cuts[i], 3), k, len(piers) == 1, tone(r["room"], False), s, tone(r["room"], lit[k])); n.put(o if f.run.near else plain(o, fields=True), (cuts[i] + cuts[i + 1]) / 2 + d, LIGHTS[k][0], **r)
        if not f.run.near:
            with f.on(0, 0) as p, p.at(floor=L2, **room(1, u0)) as g: g.quad((cuts[i], -.10, SILLS[0]), (cuts[i + 1], -.10, SILLS[0]), (cuts[i + 1], -.10, SILLS[3] + 4 * H), (cuts[i], -.10, SILLS[3] + 4 * H), PANE, lod=l)
    if not f.run.near:
        with f.on(0, 0) as p: [p.quad((u0, -.18, a), (u1, -.18, a), (u1, -.18, c), (u0, -.18, c), "marble_white", lod=l) for a, c in ((LIGHTS[k][1], LIGHTS[k + 1][0]) for k in range(3))]


def windows(f, singles, pairs, shades=None, pair_shades={}, dark=None):
    """shades: {(storey, window): height above the sill to which the shade hangs}; None = every fourth window has one, as on the photographs.
    dark: the same pairs for the windows without light at night; None = one in five"""
    for k, v in enumerate(SILLS):
        for i, u in enumerate(singles):
            rnd = random.Random(f"{f.run.sides[0].a.round(1)} {f.i} {k} {i}"); lit = rnd.random() < .8 if dark is None else (k, i) not in dark; a = rnd.random(); s = (rnd.choice((.3, .95, 1.1, 1.35)) if a < .25 else None) if shades is None else shades.get((k, i))
            r = behind(lit, u / 3.05 + 3 * f.i, k); o = single(tone(r["room"], lit and rnd.random() < .4), s, tone(r["room"], lit) if s is not None else 0); f.put(o if f.run.near else plain(o, (0,)), u, v, **r)
    with f.on(0, 0, lod=FINE) as p:
        for z in SILLS:
            for u in singles: p.box(u - .76, u + .76, -.05, 0, z - .09, z, "marble_white", skip="BLRTD", bevel=0, lod=FINE)
    for a in pairs: group(f, a - 2.345, a + 2.345, [a], pair_shades, None if dark is None else ())


def marble_run(b, path, flat="far"):
    """The white walls twice: near ones in calm marble with single grey blocks on it, and for the middle distance a run in the livelier stone, which shows the same patchwork without them"""
    for lod, mat in ((FINE, MARBLE), (COARSE, "marble_ashlar")): w = b.walls(path, TOP, FOOT, mat, uvk=UVK, uv0=(0, -BASE), tint=TONE if lod == FINE else 110, closed=False, below=0, shadow=False, collide=lod == FINE, lod=lod, thrift=flat); w.zone(FOOT - 1, BASE, "marble_white"); w.near = lod == FINE; w.flat = flat; yield w


def finish_marble(w, seed, share=.40):
    for f in w if w.near else (): patch(f, BASE, TOP, BASE, seed, share=share) if f.L > 3 else None


# ---- the storey under the roof ---------------------------------------------------------------------------------------------------------------------------------
def crown(b, path, axes, *, cut=(None, None), fins=True):
    """Glass 0.6 m behind the marble with deep fins on the axes; axes = lengths along `path` (the face of the marble)"""
    q = off(path, -.6, cut=cut); w = b.walls(q, SOF + .02, TOP - .02, FIN, closed=False, below=0, shadow=False, collide=False, thrift=True, lod=MID); h = SOF - .06 - TOP - .04; P0 = [path_at(path, u) for u in axes]
    for f in w:
        if f.L < 1.2: continue
        us = [f.u_of(*p) for p, _ in P0 if abs((p - f.a) @ f.out - .6) < .35]; bars = sorted(round(u + s, 3) for u in us for s in (-.86, .86) if .25 < u + s < f.L - .25); cols = [(u - .06) / (f.L - .12) for u in bars]
        glazing(f, Calm(f.L - .12, h, cols=cols or 1, rows=[(44.84 - TOP - .04) / h], cap=(.05, .06), mat="metal_taupe", glass=LOW, depth=.04, use="lobby"), f.L / 2, TOP + .04)      # "lobby": golden light all night, it makes the timber above it glow
    ribbon(b, path, (0, TOP), (-.62, TOP), "metal_taupe", cut=cut, tint=90, lod=MID); ribbon(b, path, (-.62, SOF), (0, SOF), "metal_taupe", cut=cut, tint=110, lod=MID)
    if not fins: ribbon(b, path, (-.62, TOP - .01), (0, TOP - .01), "metal_taupe", cut=cut, tint=90, lod=FINE)
    for p, n in P0 if fins else ():
        with b.at(*p, 0, rot=math.degrees(math.atan2(n[1], n[0])) + 90, lod=MID) as g: g.box(-.1, .1, .1, .6, TOP, SOF, FIN, skip="TD" if min(np.hypot(*(np.asarray(path, float) - p).T)) < .8 else "BTD", lod=FINE); [g.quad((x0, y0, TOP), (x1, y1, TOP), (x1, y1, SOF), (x0, y0, SOF), FIN, lod=(1,)) for x0, y0, x1, y1 in ((-.1, .6, 0, .1), (0, .1, .1, .6))]; g.box(-.105, .105, .085, .1, TOP, SOF, "metal_taupe_light", skip="BTD", lod=FINE)


def road_wing(b):
    eu = lambda d: 81.36 - JOINTS[-1] - d
    for w in marble_run(b, ROAD):
        west, s, bend, e, east = w[0], w[1], [w[i] for i in range(2, 7)], w[7], w[8]; windows(west, [4.15, 13.3, 16.35, 19.4], [8.73], {(0, 0): 1.2, (2, 0): .3, (1, 3): .32, (2, 3): .28}, {(2, 1): 1.15}); windows(east, [3.68], [8.25], {})      # shades: photographs enr3, ceext, 037
        windows(s, [1.7, 4.82, 7.87, 26.2, 29.3], [], {(1, 1): .02, (1, 2): .1, (2, 1): .9, (0, 4): .45}, dark={(0, 0), (2, 0), (3, 0), (1, 1), (2, 1), (1, 2), (2, 2), (0, 3), (1, 3), (0, 4), (1, 4)}); group(s, 10.03, 23.99, [12.44, 15.49, 18.54, 21.58])      # dark: photograph 046
        for f, s in zip(bend, ({}, {(0, 0): 1.15, (1, 0): .5, (2, 0): 1.1}, {(0, 0): 1.2, (1, 0): .5, (2, 0): 1.3}, {}, {})): windows(f, [f.L / 2], [], s, dark=())
        windows(e, [eu(17.47), eu(14.4), eu(11.34), eu(2.18)], [eu(6.745)], dark=()); group(e, eu(33.6), eu(19.69), [eu(d) for d in (31.13, 28.08, 25.03, 21.99)]); finish_marble(w, 1)
    crown(b, ROAD, AXWEST_ON + [23.49 + u for u in AXES] + EAST_ON, cut=(None, (1, 0)))
    ribbon(b, ROAD, (-.45, FOOT), (0, FOOT), "marble_white", cut=(None, (1, 0))); ribbon(b, ROAD, (.025, FOOT), (.025, FOOT + .14), "marble_white", lod=FINE); ribbon(b, ROAD, (0, FOOT), (.025, FOOT), "marble_white", lod=FINE); ribbon(b, ROAD, (.025, FOOT + .14), (0, FOOT + .14), "marble_white", lod=FINE)


_w = float(np.hypot(*(WC - NW))); AXWEST_ON = AXWEST; EAST_ON = [_w + 81.36 + v for v in AXEAST]


# behind the glass band, in lengths along the road front: closed green fields (middle, width), at the joints of the bend and before walls (photographs 037, ceext and 046 agree to 0.2 m);
# the ends of the rooms, 2 = lamps on in the evening (046)
FIELDS = [(9.3, .6), (15.45, .6), (24.75, .58), (30.9, .62), (34.15, 1.3), (40.68, 1.15), (46.7, .62), (56.2, .85), (65.35, .62), (71.45, .55)]
ROOMS = [(9.4, 2), (15.4, 2), (24.8, 2), (34.2, 0), (40.7, 2), (46.8, 2), (56.2, 2), (65.3, 2), (71.4, 2), (99, 2)]


def strip_and_base(b):
    """The band of glass below the marble and the stone wall under it"""
    G = off(ROAD, -.4); g = b.walls(G, FOOT + .02, 20.45, FIN, closed=False, below=0, shadow=False, thrift=True)
    def band(k, u0, u1, z0, bars, start=0.0, fields=FIELDS, ends=ROOMS):
        """Side k from u0 to u1, with bars every half module about the axes; below 21.25 a row of closed fields where the glass reaches further down. start: length along the front where the marble above begins"""
        f = g[k]; o = start + float((f.a - ROAD[k]) @ (f.e - f.a)) / f.L; shut = z0 < 21; z1 = 21.25 if shut else z0; h = FOOT - z1 - .02; cols = [u for u in bars if u0 + .3 < u < u1 - .3]; w = u1 - u0
        glazing(f, Dim(w, h, cols=frac(cols, u0, w) or 1, rows=frac([23.2], z1, h), cap=(.05, .05), mat=BARS, glass=LOW, depth=.05), (u0 + u1) / 2, z1, low=z0, rooms=[(e - o, behind(lit, i)) for i, (e, lit) in enumerate(ends) if e - o > u0 + .5])
        if shut: q = Fields(w, z1 - z0, cols=frac(cols, u0, w) or 1, cap=(.05, .05), mat=BARS, depth=.05); q.lod2 = False; q.up = z0 - L1; f.put(q, (u0 + u1) / 2, z0, room=0)
        with f.on(0, 0) as p:
            for c, d in fields:
                a, e = max(c - d / 2 - o, u0 + .03), min(c + d / 2 - o, u1 - .03)
                if e - a > .12: enamel(p, a, e, z1 + .03, 23.18, .02, lod=MID)
    half = lambda axes: sorted(u + s for u in axes for s in (-.762, .762)); eu = lambda d: g[7].L - d + .4
    band(0, .06, g[0].L - .02, 21.3, half([u - .1 for u in AXWEST]), fields=[(2.05, .9), (5.35, 1.3), (11.9, 1.2), (15.05, 1.3), (22.25, 1.3)], ends=[(5.2, 2), (12, 0), (15.1, 2), (99, 2)])
    band(1, .02, 16.2, 21.3, half([u - .2 for u in AXW])); band(1, 16.34, g[1].L - .02, 20.72, half([u - .2 for u in AXW]))
    for i in range(5): m = g[2 + i].L / 2; band(2 + i, .02, 2 * m - .02, 20.72, [m - .76, m + .76], JOINTS[i])
    band(7, .02, g[7].L - .02, 20.72, half([eu(81.36 - u) for u in AXE] + [eu(34.18), eu(.65)]), JOINTS[-1]); band(8, .02, g[8].L - .02, 20.72, half(AXEAST), fields=[(8.0, .7)], ends=[(99, 2)])
    # --- limestone in blocks: west end and the first 16.2 m of the road front, with its return
    A, n = path_at(FRONT, 16.2); bw = [NW + (0, .3), WC, A]; out = -.06; q = off(bw, out); t = np.array([-n[1], n[0]]); ret = q[-1] - n * .9
    k = dict(closed=False, uvk=(1.22 / .82, .61 / .8), uv0=(0, -21.0), shadow=False, thrift=True); far = b.walls(q, 21.0, 12.0, "cast_stone_rose", tint=100, lod=COARSE, collide=False, **k); lw = b.walls(q, 21.0, 12.0, "limestone_dressed", tint=20, lod=FINE, **k); b.walls([q[-1], ret], 21.0, 12.0, "metal_taupe", closed=False, tint=60, shadow=False)
    ribbon(b, [q[0], q[1], q[2]], (0, 21.0), (-.36, 21.3), "cast_stone_tan", tint=200)
    west, s = lw[0], lw[1]
    # broad window low in the west end
    f = west; w0 = 13.8; c0 = f.u_of(*(NW + (WC - NW) / np.hypot(*(WC - NW)) * 14.5))
    for g in (west, far[0]): glazing(g, Curtain(w0, 3.45, cols=frac([2.05, 3.6, 5.05, 6.5, 7.95, 9.5, 11.0, 12.4], 0, w0), rows=[.86], cap=(.05, .06), mat="metal_taupe", glass=GLASS, depth=.3, use="lobby", sill=dict(h=.12, out=.05, ext=.0, mat="limestone_plain")), c0, 14.9)
    with f.on(c0 - w0 / 2, 14.9, .27) as p:
        for a, c in ((3.62, 5.03), (6.52, 7.93)): enamel(p, a, c, .05, 2.9, 0, ENAMEL)
    # the entrance at the west corner: a deep porch, posts, a folded glass awning
    z = 13.21; lf = Leaf("g", (), stile=.1, handle="long")
    for g, d in ((s, {2: lf, 3: lf}), (far[1], None)): r = g.recess(Void(4.75, 18.35 - z, depth=1.5, reveal="metal_taupe"), 5.27, z, mat="metal_taupe", name="porch"); r.run.levels = g.run.levels; glazing(r, Curtain(4.7, 5.04, cols=6, rows=[.5, .74], cap=(.06, .08), mat="metal_taupe", glass="glass_window", depth=.06, doors=d, use="lobby"), r.L / 2, z)
    with s.on(5.27, 0) as p:
        for x in (-2.3, -1.53, -.77, 0, .77, 1.53, 2.3): p.box(x - .06, x + .06, -.02, .16, z - .5, 16.72, "metal_taupe", skip="D", lod=FINE)
        p.box(-2.375, 2.375, -.02, .2, 16.6, 16.74, "metal_taupe", lod=MID); p.box(-2.375, 2.375, 0, .12, 18.2, 18.35, "metal_taupe", skip="BT", lod=MID)
        for i in range(6):                                                                       # the folded awning
            x0 = -2.31 + i * .77; x1 = x0 + .385; x2 = x0 + .77; Y = -1.1
            for a, c, za, zc in ((x0, x1, 17.0, 17.45), (x1, x2, 17.45, 17.0)):
                p.poly([(a, Y, za - .25), (c, Y, zc - .25), (c, .1, zc), (a, .1, za)], "glass_clear", tint=110, lod=FINE); p.bar([(c, Y, zc - .24), (c, .1, zc + .01)], .04, .05, "metal_taupe", lod=FINE)
        p.bar([(-2.31, -1.1, 16.76), (2.31, -1.1, 16.76)], .05, .06, "metal_taupe", lod=MID)
        for i in range(7): p.box(-2.3, 2.3, .1 + i * .2, .13 + i * .2, 17.75, 18.2, "metal_taupe", skip="LR", lod=FINE)
    P = lambda u, o: tuple(path_at(FRONT, u)[0] + path_at(FRONT, u)[1] * o); up = lambda x, y: 13.218 - max(0.0, float((np.array([x, y]) - P(5.27, 0)) @ path_at(FRONT, 5.27)[1])) * .072
    HB = dict(mat="paver_herring", tint=255)                                                      # red brick up to the door (aerial of October 2025), as light as the paving beside it
    pave(b, [P(2.92, -1.45), P(2.92, 0), P(7.62, 0), P(7.62, -1.45)], 13.218, 12.4, skirt=(), **HB); rb = [P(2.92, 0), P(2.92, 4.5), P(7.62, 4.5), P(7.62, 0)]; pave(b, rb, up, 12.4, skirt=(), **HB)
    for e0, e1 in zip(rb, rb[1:] + rb[:1]): kb = (*e0, 12.4), (*e1, 12.4), (*e1, up(*e1)), (*e0, up(*e0)); b.quad(*kb, HB["mat"], tint=HB["tint"], lod=MID); b.collide_quad(*kb)
    with s.on(12.0, 0) as p:
        for txt, z0 in (("HEALTH", 16.98), ("SCIENCES", 16.2), ("RESEARCH", 15.4), ("BUILDING", 14.6)): p.letters(txt, .41, "paint_umber", x=.05, z=z0, tracking=1.2, y=-.035)
    zs = [12.0, 12.8, 13.6, 14.4, 15.2, 16.0, 16.77, 17.55, 18.3, 18.55, 19.35, 20.1, 20.98]                  # bed joints read off photograph 037, with one thin course
    for i in (0, 1): blocks(lw[i], zs, .6, 1.12, [("cast_stone_rose", 105), ("cast_stone_rose", 150), ("cast_stone_rose", 190), ("cast_stone_rose", 240), ("cast_stone_tan", 70)], seed=5, share=1.0)
    # --- the side of the wing next to the glass of the stair hall, set back 1.5 m: marble, dark band and limestone turn the corner
    back = np.array([-70.45, 35.62]); n0 = path_at(ROAD, 1)[1]
    for z0, z1, m, t, end in ((12.0, 21.0, "limestone_dressed", 20, q[0]), (21.0, FOOT, "metal_taupe", 60, NW - n0 * .4), (FOOT, TOP, "marble_ashlar", 110, NW), (TOP, SOF, "metal_taupe", 60, NW - n0 * .6)): b.walls([back, end], z1, z0, m, closed=False, below=0, tint=t, shadow=False, thrift=True)
    b.poly([(*q, FOOT) for q in (back, NW - n0 * .4, NW)], "marble_white", lod=FINE)
    # --- the tall green bay between the two stones
    A1, _ = path_at(FRONT, 16.0); A2, _ = path_at(FRONT, 24.2); bay = b.walls(off([A1, A2], -.4), 20.5, 12.0, "cast_stone_rose", closed=False, tint=205, shadow=False, thrift=True)[0]
    ax = [17.8, 19.3, 20.85, 22.4]; bay.put(Shut(7.05, 5.95, cols=frac([u - 16.93 for u in ax], 0, 7.05), rows=frac([17.0, 17.8, 18.54], 14.55, 5.95), cap=(.06, .09), mat=BARS, depth=.03, use="lab"), 20.455 - 16.0, 14.55, floor=14.55, room=0)      # closed behind, dark at night (046)
    with bay.on(-16.0, 0) as p:
        for u in (18.55, 21.55): p.box(u - .06, u + .06, -.05, .02, 14.6, 17.75, BARS, skip="BTD", lod=FINE)
        p.box(16.5, 23.98, -.12, .02, 14.2, 14.55, "cast_stone_rose", tint=205, skip="B", lod=MID)
    # --- smooth pale stone in courses of 0.8 m (joints at 17.47, 18.27, 19.07 ... in photographs 046 and ceext) from there to the east corner and round the east end; down to the real ground
    # (13.1 to 18.3), not to the terrain of 2018, which lies up to 3.8 m higher here
    D, nd = path_at(FRONT, 24.0); path = [D, *FRONT[1:], TE]; Q = off(path, -.08); k = dict(closed=False, shadow=False); b.walls([Q[0] - nd * .75, *Q], 20.36, 12.4, "cast_stone_rose", tint=150, lod=COARSE, collide=False, **k); be = b.walls([Q[0] - nd * .75, *Q], 20.36, 12.4, "cast_stone_rose", tint=95, lod=FINE, **k); s = 24.0
    for f in be:
        g = (lambda u: 17.9) if f.i == len(be) - 1 else (lambda u, s=s: float(np.interp(s + u, (24, 34, 38, 44, 48, 54, 60, 66, 71, 77, 81), (13.1, 13.1, 13.4, 13.8, 14.1, 14.6, 15.0, 15.4, 16.4, 17.6, 18.3)))); s += f.L if f.i else 0
        blocks(f, [12.67 + .8 * i for i in range(10)] + [20.34], 1.25, 2.15, [("cast_stone_rose", v) for v in (175, 195, 215, 235)], seed=12, share=1.0, gap=.004, u0=.003, u1=f.L - .003, floor=g)
    ribbon(b, path, (-.045, 20.36), (-.045, 20.7), "cast_stone_rose", tint=215); ribbon(b, path, (-.045, 20.7), (-.42, 20.7), "cast_stone_rose", tint=215, lod=MID); ribbon(b, path, (-.09, 20.36), (-.045, 20.36), "cast_stone_rose", tint=215, lod=FINE)
    ends(b, path, [(-.45, 20.36), (-.045, 20.36), (-.045, 20.7), (-.45, 20.7)], "cast_stone_rose", tint=215, lod=MID)


# ---- north wing ------------------------------------------------------------------------------------------------------------------------------------------------
LOUV = [24.08 + .85344 * k for k in range(23)]


def louvres(b, path, *, cut=(None, None), lod=MID):
    """Continuous horizontal blades, five to a storey"""
    for z in LOUV:
        ribbon(b, path, (0, z - .03), (0, z + .03), FIN, lod=FINE, cut=cut, tint=150); ribbon(b, path, (0, z + .03), (-.34, z + .07), FIN, lod=lod, cut=cut); ribbon(b, path, (-.34, z + .07), (0, z - .03), FIN, lod=lod, cut=cut, tint=90)


def screened(b, path, step, first, *, cut=(None, None), fins=True, glass="glass_curtain", use="office", shut_mat="spandrel_teal"):
    """Glass behind louvres: two clear fields and three closed ones in every storey"""
    w = b.walls(off(path, -.45, cut=cut), 42.9, 23.95, FIN, closed=False, below=0, shadow=False, thrift=True); z0, z1 = LOUV[0], LOUV[-1] - .02; h = z1 - z0; rows = [LOUV[k] for k in range(1, 22)]; shut = [k for k in range(22) if k % 5 not in (2, 3)]
    for f, (d, a) in zip(w, zip(step, first)):
        if f.L < 1: continue
        cols = [a + i * d for i in range(int(f.L / d) + 1) if .3 < a + i * d < f.L - .3]; o = Calm(f.L - .1, h, cols=frac([c - .05 for c in cols], 0, f.L - .1) or 1, rows=frac([LOUV[k] for k in range(22) if k % 5 in (2, 4) and k > 0], z0, h), spandrel=tuple(range(0, 10, 2)), spandrel_mat=shut_mat[f.i % len(shut_mat)] if isinstance(shut_mat, tuple) else shut_mat, cap=(.05, .06), mat=FIN, glass=glass, depth=.03, use=use)
        glazing(f, o, f.L / 2, z0, tint=30, storeys=False)
        with f.on(0, 0, -.12, lod=FAR) as p: [p.quad((.05, 0, LOUV[i]), (f.L - .05, 0, LOUV[i]), (f.L - .05, 0, LOUV[j]), (.05, 0, LOUV[j]), "spandrel_mint", tint=40) for i, j in ((0, 2), (4, 7), (9, 12), (14, 17), (19, 22))]
        if fins:
            with f.on(0, 0, lod=MID) as p:
                for c in cols: p.box(c - .025, c + .025, -.12, -.01, LOUV[0], LOUV[-1], FIN, skip="BTD", tint=60, lod=FINE)
    return w


def north_wing(b):
    # --- marble: east part, west part; between them five curved balconies
    for w in marble_run(b, [NE0, NE1], True): windows(w[0], [1.9, 5.15, 21.15], [9.95, 16.33]); finish_marble(w, 2, .36)
    for w in marble_run(b, [NW0, NW1], True): windows(w[0], [1.95, 17.95, 21.15], [6.75, 13.15]); finish_marble(w, 3, .36)
    k = [float(np.hypot(*d)) for d in np.diff(np.array([NE0, *BEND, NW1]), axis=0)]; lb = sum(k[1:-1]); face = [NE0, *BEND, NW1]
    crown(b, face, AXN + [22.9 + .9 + MN * i for i in range(int(lb / MN))] + [22.9 + lb + u for u in AXN])
    for q in ([NE0, NE1], [NW0, NW1]): ribbon(b, q, (-.5, FOOT), (0, FOOT), "marble_white")
    # balconies: a marble parapet per storey, floor (dark, because it lies in the deep shade of the next one: the game draws no shadow there), timber soffit, glass 2.9 m back
    inner = off(BEND, -2.9); T = off(BEND, -.22)
    gw = b.walls([NE1 + (-.012, 0), inner[0], *inner[1:-1], inner[-1], NW0 + (.012, .004)], TOP - .02, L1 - .3, "metal_taupe", closed=False, below=0, shadow=False, thrift=True, lod=MID); far = [BEND[0], BEND[3], BEND[7]]; few = [*BEND[:-1:2], BEND[-1]]
    for i, F in enumerate((L1, L2, L3, L4, L5)):
        for j, (p, q) in enumerate(((inner[0], inner[3]), (inner[3], inner[7]))):
            with b.at(floor=F, room=i * 37 + j * 11, use="office", lod=FAR) as g: g.quad((*p, F - .3), (*q, F - .3), (*q, F + S - .5), (*p, F + S - .5), GLASS)
    for f in gw:
        if f.L < 2.6 or abs(f.out[1]) < .6: continue
        for i, F in enumerate((L1, L2, L3, L4, L5)):
            h = S - .52
            with b.at(lod=MID): glazing(f, Calm(f.L - .06, h, cols=max(2, round(f.L / 1.6)), rows=[.78], cap=(.05, .06), mat="metal_taupe", glass=GLASS, depth=.05, use="office"), f.L / 2, F + .02)
    for i, F in enumerate((L2, L3, L4, L5, L6)):
        lo, hi = (FOOT, F + .79) if i == 0 else (F - .84, TOP if i == 4 else F + .79); m = marble(b, BEND, hi, lo, BASE, closed=False, below=0, thick=.22, inner="marble_white", shadow=False, lod=MID); marble(b, few, hi, lo, BASE, closed=False, below=0, shadow=False, collide=False, lod=FAR)
        for f in m: patch(f, lo + .01, hi, BASE, 7 + i, share=.32)
        ribbon(b, BEND, (0, hi + .008), (-.22, hi + .008), "marble_white", lod=FINE); ribbon(b, BEND, (-.22, lo), (0, lo), "marble_white", lod=FINE)
        ribbon(b, BEND, (-.2, F), (-2.95, F), "paint_grey", tint=20, lod=FINE); ribbon(b, BEND, (-2.95, F - .5), (-.2, F - .5), "wood_soffit", across=True, lod=FINE); ribbon(b, few, (-2.95, F - .5), (-.1, F - .5), "wood_soffit", across=True, lod=(1,)); ribbon(b, few, (-.1, F), (-2.95, F), "paint_charcoal", tint=150, lod=(1,)); ribbon(b, far, (.04, F), (-2.95, F), "paint_charcoal", tint=130, lod=FAR); ribbon(b, far, (-2.95, F - .5), (.05, F - .5), "wood_soffit", across=True, lod=FAR)
        ribbon(b, BEND[::-1], (.2, lo), (.2, F - .5), "marble_white", lod=FINE) if i else None
        if i < 4: ribbon(b, BEND, (-.09, hi + .2), (-.09, hi + .25), "aluminium", lod=FINE); ribbon(b, BEND, (-.09, hi + .25), (-.14, hi + .25), "aluminium", lod=FINE)
        L = sum(float(np.hypot(*d)) for d in np.diff(np.array(BEND), axis=0))
        for j in range(8): (x, y), n = path_at(off(BEND, -1.5), 1.6 + j * 3.2); b.poly([(x - .3, y - .05, F - .506), (x - .3, y + .05, F - .506), (x + .3, y + .05, F - .506), (x + .3, y - .05, F - .506)], "lamp_cool", lod=FINE)
    # --- louvred corners and the south and east faces
    S0 = AT1 + (.0, .55); face = [S0, LC, LN, NE0]; louvres(b, face)
    screened(b, face, (1.70, 1.59, 1.25), (2.1, 1.27, 1.25), glass="glass_blue", use="lab", shut_mat=("glass_frosted", "spandrel_mint", "glass_frosted")); d = LC - S0; Ls = float(np.hypot(*d))
    crown(b, face, [2.6 + 1.7 * i for i in range(14)] + [Ls + 1.9 + 3.2 * i for i in range(4)], fins=False)
    face = [NW1, LW, LP]; louvres(b, face); screened(b, face, (1.4, 1.45), (1.4, 1.45), fins=False, glass=GLASS); crown(b, face, [2.7, 5.5 + 2.9], fins=False)
    for q in ([S0, LC, LN, NE0], [NW1, LW, LP]): ribbon(b, q, (-.5, 23.95), (.03, 23.93), FIN, tint=150, lod=MID); ribbon(b, q, (.03, 23.93), (.03, 24.04), "metal_panel_light", lod=FINE); ribbon(b, q, (.03, 24.04), (-.45, 24.06), "metal_panel_light", lod=FINE)
    d = (LP - LW) / np.hypot(*(LP - LW)); q = LP - np.array([d[1], -d[0]]) * .45; b.walls([q, q + d * .46], SOF, 21.3, FIN, closed=False, below=0, shadow=False, collide=False)
    # returns of the marble next to the glass corners
    for p, n in ((NE0, (0, -1)), (NW1, (.43, -.9))): q = np.array(p) + np.array(n) * .5; b.poly([(*q, FOOT), (*p, FOOT), (*p, TOP), (*q, TOP)] if p is NE0 else [(*p, FOOT), (*q, FOOT), (*q, TOP), (*p, TOP)], "marble_white")


# ---- ground floor of the north wing, podium, court side --------------------------------------------------------------------------------------------------------
PODW, PODE = np.array([-70.35, 50.45]), np.array([-43.6, 62.95])


def low_north(b):
    # glass under the marble, east part: from the north-east corner to the balconies; behind the balconies the glass of the loggia goes down to the terrace
    E0, E1 = np.array([4.2, 58.6]), np.array([2.2, 67.72]); g = b.walls([E0, E1, off([NE0, NE1], -.45)[1]], FOOT + .3, L1 - .5, "metal_taupe", closed=False, below=0, shadow=False, thrift=True)
    f = g[0]; glazing(f, Curtain(f.L - .3, 2.85, cols=[.2, .4, .6, .8], rows=[.86], cap=(.05, .08), mat="metal_taupe", glass="glass_window", depth=.08, doors={2: Leaf("g", (), stile=.09, handle="long")}, use="lobby"), f.L / 2, FALL(3.2, 63.2))
    b.walls([off([NE0, NE1], -.45)[1], NE1], FOOT + .02, L1 - .5, "metal_taupe", closed=False, below=0, shadow=False, collide=False); b.walls([(1.9, north(1.9) - .012), NE0 + (0, -.012)], FOOT + .3, FOOT, "marble_white", closed=False, below=0, shadow=False, collide=False)
    f = g[1]; glazing(f, Curtain(f.L - .2, 2.72, cols=14, rows=[.84], cap=(.05, .06), mat="metal_taupe", glass=GLASS, depth=.05, use="office"), f.L / 2, L1 + .04)
    # south wall under the overhang: glass with two doors near the atrium, marble towards the corner
    W0 = np.array([-12.3, 46.2]); b.walls([AT1 + (.66, 1.27), W0 + (.03, .05)], FOOT + .3, L1 - .6, "metal_panel_light", closed=False, below=0, tint=165, shadow=False); s = b.walls([W0, E0], FOOT + .3, L1 - .5, "granite_brown", closed=False, below=0, tint=200, shadow=False, thrift=True)[0]; lf = Leaf("g", (), stile=.1, handle="long", hmat="aluminium")
    glazing(s, Curtain(11.2, 2.85, cols=[.143, .286, .43, .572, .714, .857], rows=[.86], cap=(.06, .08), mat="aluminium", glass="glass_window", depth=.08, doors={1: lf, 4: lf}, use="lobby"), 5.85, L1); blocks(s, [L1 - .5 + .53 * i for i in range(8)], .5, 1.0, [("granite_brown", 255), ("limestone_buff", 60), ("limestone_buff", 128), ("cast_stone_tan", 60), ("cast_stone_rose", 60)], seed=9, share=.8, u0=11.5)   # brown and grey marble, not white
    b.poly([(*p, FOOT + .28) for p in (AT1 + (.2, .5), LC, LN, NE0, (1.9, north(1.9)), E1, E0, W0)][::-1], "paint_ivory", tint=128)
    for x, y, r in ((-7.8, 48.5, .345), (-2.1, 51.4, .345), (5.0, 54.6, .345), (8.75, 57.0, .38), (8.2, 61.8, .38), (7.2, 66.9, .38)):
        with b.at(x, y, L1 - .6) as p: p.revolve(turned((r, 0), (r, FOOT + .28 - L1 + .6)), "paint_white", n=(18, 5, 3), caps=False)
    for x, y in ((-9, 49.6), (-4, 52.2), (1, 54.6), (6.4, 57.8), (6.6, 62.5)): b.poly([(x - .12, y - .12, FOOT + .27), (x - .12, y + .12, FOOT + .27), (x + .12, y + .12, FOOT + .27), (x + .12, y - .12, FOOT + .27)], "lamp_cool", lod=MID); b.mark("light", x, y, FOOT + .2, light="spot")
    # podium of grey granite below the west part, with a ledge and a band of glass above it
    pw = b.walls([(-18.4, 75.0), PODE, PODW, LP + (-.25, -.05), LP + (.04, -.14)], 21.4, None, "granite", closed=False, tint=140, shadow=False, thrift=True)
    d = np.array([-18.4, 75.0]) - PODE; d = d / np.hypot(*d); q = np.array([-18.4, 75.0]); r = q + (d[1] * .3, -d[0] * .3); b.quad((*r, 20.6), (*q, 20.6), (*q, 21.42), (*r, 21.42), "granite", tint=140, lod=FINE)
    ribbon(b, [PODE, (-18.4, 75.0)], (.3, 20.7), (.3, 21.42), "granite", tint=140, lod=MID); ribbon(b, [(-18.4, 75.0), PODE], (.014, 21.42), (-.3, 21.42), "limestone_plain", lod=MID); ribbon(b, [(-18.4, 75.0), PODE], (.014, 21.34), (.014, 21.42), "limestone_plain", lod=FINE)      # what one sees of it from the terrace
    for u in (1.5, 5.5, 11.7, 18.0): pw[0].put(Panel(1.5, 2.3, "louver", .25), u, 17.0)
    pw[0].put(Door(2.4, 2.9, leaves=2, leaf=Leaf("p", ()), mat="metal_taupe", kind="service", depth=.3), 26.3, 15.2)
    f = pw[1]; steel = Door(2.0, 2.5, leaves=2, leaf=Leaf("p", ()), mat="metal_taupe", kind="service", depth=.25)
    glazing(f, Curtain(4.2, 4.4, cols=3, rows=[.62], cap=(.06, .08), mat="metal_taupe", glass="glass_curtain", depth=.35, doors={1: Leaf("g", (), stile=.1)}, use="lobby"), 23.75, 14.5)
    for u in (3.3, 9.85, 16.15): f.put(Panel(1.5, 4.0, "louver", .25), u, 15.4)
    f = pw[2]; glazing(f, Curtain(4.6, 3.9, cols=3, rows=[.3], cap=(.06, .08), mat="metal_taupe", glass=GLASS, depth=.3, use="lobby"), f.L / 2 - .1, 16.0)
    r = off([NW0, NW1], -.45); u = b.walls([NW0 + (.1, -2.0), r[0], r[1]], FOOT + .02, 21.2, "metal_taupe", closed=False, below=0, shadow=False, thrift=True)[1]; glazing(u, Curtain(u.L - .1, 2.1, cols=14, rows=[.82], cap=(.05, .06), mat="metal_taupe", glass=GLASS, depth=.05, use="office"), u.L / 2, 21.42)
    top = [tuple(p) for p in (PODE, PODW, LP + (-.25, -.05), LP + (.5, .2), LW + (1.1, -.2), r[1], r[0], NW0 + (1.2, -1.2))]; b.poly([(*p, 21.4) for p in top], "mulch_bark"); P, I = kit_tris(top); b.collide(np.array([(*p, 21.4) for p in P]), I)
    b.walls([NW0 + (.1, -.4), PODE], 21.4, 20.6, "granite", closed=False, below=0, tint=140, shadow=False); b.walls([NW0 + (.012, .004), r[0]], FOOT + .02, 21.3, "metal_taupe", closed=False, below=0, shadow=False, collide=False)
    # west face of the louvred block between podium and louvres
    q = off([NW1, LW, LP], -.45); v = b.walls(q, 24.0, 21.3, "metal_taupe", closed=False, below=0, shadow=False, thrift=True)
    for f in v: glazing(f, Curtain(f.L - .1, 2.5, cols=max(2, round(f.L / 1.45)), rows=[.8], cap=(.05, .06), mat="metal_taupe", glass=GLASS, depth=.05, use="office"), f.L / 2, 21.42)
    # white pier and the glass of the stair hall between the two wings
    H1 = np.array([-70.6, 35.5]); n = np.array([-.951, .308])
    with b.at(*(LP + (-.12, -.25)), 0, rot=-107.2) as p: p.box(-.3, .3, 0, .6, 12.8, SOF, "metal_panel_light", skip="TD")
    st = b.walls([LP + (.02, -.35), H1], SOF + .3, 12.6, "cast_stone_rose", closed=False, tint=150, shadow=False, thrift=True)[0]; z0 = 16.1; h = SOF - z0
    glazing(st, Curtain(st.L - .3, h, cols=[.235, .49, .745], rows=frac([18.1, 21.0, *[z for F in (L2, L3, L4, L5, L6) for z in (F - .4, F + .25)]], z0, h), spandrel=(3, 5, 7, 9, 11), spandrel_mat="spandrel_teal", cap=(.06, .1), mat="metal_taupe", glass="glass_curtain", depth=.08, use="office"), st.L / 2 + .1, z0)


def court_side(b):
    # --- marble tower of the stair, with one upright slot of glass in its road face
    t = marble(b, TOWER, 50.86, None, BASE, lod=FINE); t1 = b.walls(TOWER, 50.86, None, "marble_ashlar", uvk=UVK, uv0=(0, -BASE), tint=110, thrift=True, lod=COARSE, shadow=False, collide=False); z0 = L1 + .15; h = 45.0 - z0
    for f, cols in ((t[0], [.23, .78]), (t1[0], 1)): glazing(f, Curtain(1.97, h, cols=cols, rows=frac([z for F in (L1, L2, L3, L4, L5, L6) for z in (F - .95, F - .05, F + .75, F + 2.03) if L1 + 1 < z < 44.8], z0, h), cap=(.05, .07), mat="paint_charcoal", glass="glass_curtain", depth=.25, use="lobby"), 1.33 + .92 + .985, z0, storeys=False)
    for k, f in enumerate(t):
        if k < 3: patch(f, 21.4, 50.8, BASE, 11, share=.34)
    b.sweep(TOWER, Profile().by(.05).by(0, .09).to(0, .09), "metal_taupe", z=50.82, closed=True, lod=MID); b.poly([(x, y, 50.86) for x, y in TOWER], WHITE, tint=WT)
    # --- glass box of the stair, white pier, both beside the atrium
    rows = [z for F in (L2, L3, L4, L5, L6) for z in (F - .85, F, F + .65)] + [21.55, 45.6, 46.9]; z0 = L1 + .1; h = 47.85 - z0
    s = b.walls([SB[0] + (0, -.1), SB[1], SB[2]], 48.0, L1 - .6, "metal_taupe", closed=False, below=0, shadow=False, thrift=True); shut = tuple(i for i in range(19) if i in (2, 5, 8, 11, 14))
    rs = frac(sorted(rows), z0, h)
    glazing(s[1], Curtain(s[1].L - .1, h, cols=[.187, .395, .595, .796], rows=rs, spandrel=shut, spandrel_mat="spandrel_teal", cap=(.06, .12), mat="metal_taupe", glass="glass_curtain", depth=.05, use="lobby"), s[1].L / 2, z0, storeys=False)
    glazing(s[0], Curtain(s[0].L - .15, 47.85 - 38.6, cols=2, rows=frac([z for z in sorted(rows) if z > 39], 38.6, 47.85 - 38.6), cap=(.06, .12), mat="metal_taupe", glass="glass_curtain", depth=.05, use="lobby"), s[0].L / 2, 38.6, storeys=False)
    b.poly([(*p, 47.9) for p in (SB[0], SB[1], SB[2], (-3.65, 25.1))], WHITE, tint=WT)
    b.walls([SB[2], (-3.65, 25.1)], 48.0, 45.3, "metal_taupe", closed=False, below=0, shadow=False, collide=False); p1 = b.walls([SB[2] + (.0, .02), AT0, AT0 + (-.9, .45)], 47.9, L1 - .6, "metal_panel_light", closed=False, below=0, tint=165, shadow=False)
    p2 = b.walls([AT1 + (-.6, .5), AT1 + (.12, -.05), AT1 + (.72, 1.42)], 45.4, L1 - .6, "metal_panel_light", closed=False, below=0, tint=165, shadow=False)


# ---- roofs -------------------------------------------------------------------------------------------------------------------------------------------------------
DECK = 46.95; DECKMAT = "roof_tpo", 20                      # white like the roofs of the plant rooms, a quarter darker (sunlit parts, October 2025)
SX = np.array([-7.36, 47.03]); PE = np.array([-69.63, 49.62]); WEDGE = np.array([-.314, -.949])   # where the north eave starts at the canopy and ends in the west; direction of the western roof edge


F_ = off(FRONT, -3.4); S1 = [np.array([-73.7, 14.75]), *F_[1:-1], np.array([-14.9, 4.22]), np.array([-14.93, 25.17]), np.array([-38.04, 25.26]), np.array([-67.32, 35.05])]
N1 = [(.33, 54.34), (-4.13, 63.0), (-35.33, 61.5), (-45.72, 56.5), (-39.79, 41.09), (-12.02, 47.58)]
W1 = [(-46.6, 56.1), (-63.27, 48.33), (-59.99, 41.92), (-56.8, 40.9), (-52.7, 42.4), (-57.2, 50.7), (-46.42, 55.72)]


def plant(b):
    """Red plant rooms on the deck. Outlines from two oblique photographs of June 2024, what stands on and between them from these and the drone photograph enr3 (three directions, 0.3 to 0.6 m); names of the
    machines in tools/buildings/roofs/hsrb-2.json"""
    side = lambda i, us: [(i, u) for u in us]; k0 = float(np.hypot(*(S1[1] - S1[0]))); k7 = float(np.hypot(*(S1[7] - S1[6])))
    red(b, S1, 54.47, joints=side(0, [k0 - 6.1 * i - .4 for i in range(5) if k0 - 6.1 * i - .4 > .5]) + side(6, [k7 - 5.4 - 6.1 * i for i in range(3)]) + side(2, [.14]) + side(4, [.14]) + side(8, [6, 12, 18]) + side(9, [6.5, 13, 19.5, 26]) + side(10, [6, 12]), front=range(7)); white_top(b, S1, 54.47)
    L = [(-45.8, 13.8), (-41.3, 13.2), (-40.0, 18.8), (-43.9, 19.9)]; red(b, L, 57.0, 53.9); white_top(b, L, 57.0, .3)
    red(b, N1, 53.99, joints=side(1, [6.2, 12.4, 18.6, 24.8]) + side(2, [5.5]) + side(5, [6]) + side(4, [7, 14, 21])); white_top(b, N1, 53.99, 1.3)
    red(b, W1, 54.4, joints=side(0, [1, 4.2, 7.1, 9.0, 12.1, 13.8])); box = off(W1[1:6], -.16, closed=True); b.poly([(*p, 53.4) for p in box], WHITE, tint=WT); ribbon(b, W1, (0, 54.4), (-.16, 54.4), "paint_brickred", closed=True, tint=200, lod=MID)
    ribbon(b, box[::-1], (0, 53.4), (0, 54.4), WHITE, closed=True, tint=WT - 30, lod=MID); b.poly([(*p, 54.385) for p in (W1[6], W1[0], W1[1], W1[5])], "paint_brickred", tint=200, lod=MID)      # the single wall that goes on to the northern plant room
    slotted(b, -49.2, 48.2, 118, 5.7, 4.4, DECK - .05, 54.0, slots=((0, .95),), long=4.2)      # white machine between the plant rooms, one long dark slot in the middle of its top (June 2024 and October 2025)
    # --- yard of the cooling tower behind red louvres; beside it a lower red house with a white roof runs on to the north
    C = [(-14.9, 4.22), (-1.93, 4.22), (-1.93, 19.51), (-10.3, 19.51)]; k = dict(below=0, closed=False, shadow=False, collide=False); w = b.walls(C, 54.47, 53.5, RED, tint=235, thick=.3, inner=RED, **k); ribbon(b, C, (0, 54.47), (-.3, 54.47), RED, tint=235)
    b.walls(C[2:], 53.5, DECK - .05, RED, tint=225, **k); b.walls(off(C, -.42)[::-1], 54.3, DECK, "paint_brickred", tint=20, **k); b.walls(off(C[:3], -.4), 53.6, DECK, "paint_umber", tint=40, **k); b.collide_box(-14.9, -1.93, 4.22, 19.51, DECK, 53.5)
    b.walls(C[:3], 53.5, DECK - .05, "paint_brickred", tint=60, lod=FAR, **k)
    for i in range(18): z = DECK + .35 + i * .345; ribbon(b, C[:3], (0, z), (-.2, z + .18), "paint_brickred", lod=FINE, tint=90); ribbon(b, C[:3], (-.2, z + .15), (0, z - .03), "paint_brickred", lod=FINE, tint=30)
    for i in range(9): z = DECK + .35 + i * .69; ribbon(b, C[:3], (0, z), (-.2, z + .38), "paint_brickred", lod=(1,), tint=60)
    for x, y in ((-14.62, 4.5), (-8.4, 4.5), (-2.21, 4.5), (-2.21, 9.3), (-2.21, 14.4), (-2.21, 19.23)): b.box(x - .08, x + .08, y - .08, y + .08, DECK, 53.5, "paint_brickred", skip="TD", lod=FINE, tint=0)
    for y in (8.7, 12.4, 16.1): guard(b, -6.6, y, 55.86, 1.45, turn=0); b.quad((-9.83, y + 1.65, 49.6), (-9.83, y - 1.65, 49.6), (-9.83, y - 1.65, 55.2), (-9.83, y + 1.65, 55.2), "louver", lod=MID, tint=0)      # dark air intake on its western side, October 2025
    H1 = [(-11.2, 4.64), (-11.2, 17.9), (-10.3, 19.51), (-8.65, 20.6), (-8.65, 26.8), (-14.9, 26.8), (-14.9, 25.17)]; b.walls(H1, 51.75, DECK - .05, RED, tint=200, below=0, closed=False); b.poly([(*p, 51.5) for p in [*H1[:-1], (-14.93, 4.64)]], WHITE, tint=WT - 30)
    ribbon(b, H1, (0, 51.75), (-.2, 51.75), "paint_brickred", tint=200, lod=MID); ribbon(b, off(H1, -.2)[::-1], (0, 51.5), (0, 51.75), WHITE, tint=110, lod=MID)
    # --- the red wall that shuts the western yard off, two lean-tos at the long north wall and a steel stair up to its roof
    a, c = np.array([-61.85, 33.2]), np.array([-59.1, 41.5]); d = c - a; d /= np.hypot(*d); n = np.array([d[1], -d[0]]) * .15; b.walls([a + n, c + n, c - n, a - n], 52.85, 49.4, RED, tint=225, below=0, collide=False); [b.poly([(*q, z) for q in ((a + n, c + n, c - n, a - n)[::s])], RED, tint=200, lod=MID) for z, s in ((52.85, 1), (49.4, -1))]
    for ring, top, m, t in (([(-61.3, 33.0), (-55.6, 31.1), (-54.4, 36.7), (-59.75, 38.6)], 50.0, "metal_panel_light", 90), ([(-64.9, 34.3), (-62.1, 33.37), (-61.55, 35.0), (-64.6, 35.9)], 50.4, RED, 225)): b.walls(ring, top, DECK - .05, m, tint=t, below=0); b.poly([(*p, top) for p in ring], WHITE, tint=70 if t == 90 else 130)
    T0, T1, o = np.array([-23.4, 26.0]), np.array([-31.0, 26.0]), np.array([0, .42])                  # its foot stands on the slope beside the skylight
    for s in (-1, 1):
        e, g = T0 + o * s, T1 + o * s; q = [(*e, 47.0), (*g, 54.55), (*g, 54.85), (*e, 47.3)]; b.poly(q if s > 0 else q[::-1], "galvanized", tint=90, lod=MID); b.poly(q[::-1] if s > 0 else q, "galvanized", tint=70, lod=FINE)
        for h in (.55, 1.05): b.bar([(*e, 47.3 + h), (*g, 54.85 + h)], .045, .045, "galvanized", lod=FINE)
    for z0, z1, t in [(47.0 + 7.55 * i / 30, 47.0 + 7.55 * i / 30, -23.4 - 7.6 * i / 30) for i in range(1, 30)]: b.quad((t + .13, 25.58, z0 + .2), (t + .13, 26.42, z0 + .2), (t - .13, 26.42, z0 + .2), (t - .13, 25.58, z0 + .2), "grating", tint=255, lod=FINE)
    b.quad((T0[0], 25.58, 47.2), (T0[0], 26.42, 47.2), (T1[0], 26.42, 54.75), (T1[0], 25.58, 54.75), "grating", tint=255, lod=(1,)); b.box(-32.2, -31.0, 25.0, 26.45, 54.6, 54.75, "grating", lod=MID, tint=255)


LEAF = [(-23.7, 30.9), (-23.3, 33.1), (-23.9, 35.8), (-25.0, 38.3), (-26.6, 39.9), (-29.7, 39.7), (-33.5, 38.9), (-37.8, 37.8), (-41.5, 36.7), (-43.9, 35.7), (-44.7, 34.4), (-43.8, 33.1), (-41.7, 32.3), (-37.5, 31.7), (-34.5, 31.4), (-30.8, 30.9), (-27.4, 30.7)]
FOOT_ = [(-20.4, 26.9), (-19.2, 30.6), (-19.7, 34.6), (-21.6, 39.0), (-25.8, 41.7), (-30.2, 41.3), (-34.2, 40.4), (-38.4, 39.2), (-42.2, 38.1), (-45.2, 36.7), (-46.1, 34.3), (-45.1, 31.6), (-42.6, 28.9), (-37.7, 26.7), (-34.3, 26.0), (-30.0, 25.7), (-25.0, 25.7)]


def spline(q, n):
    """A smooth line through the points q, n pieces between two of them"""
    q = np.array(q, float); e = np.vstack([2 * q[0] - q[1], q, 2 * q[-1] - q[-2]]); out = [q[0]]
    for i in range(1, len(q)):
        a, c, d, f = e[i - 1:i + 3]
        for t in np.arange(1, n + 1) / n: out.append(.5 * (2 * c + (d - a) * t + (2 * a - 5 * c + 4 * d - f) * t * t + (3 * c - a - 3 * d + f) * t ** 3))
    return out


def leaf(b):
    """Leaf-shaped skylight over the atrium: a flat sheet of glass that leans to the north-west in a white rim, on a white hull that runs out in a wide slope on the south and east side; a curved white wall stands
    round its western tip. Plane and outline of the glass from three photographs (0.3 m), the hull and the wall from the two oblique photographs, enr3 and the vertical one of October 2025"""
    zl = lambda p: 55.1 + .1665 * (p[0] + 23.7) - .2685 * (p[1] - 30.8); up = lambda i: max(0, min(1, (-23.7 - LEAF[i][0]) / 20.6)) if i > 10 else 0; m = len(LEAF)
    O1 = [off(LEAF, .55 + .45 * (i in (0, 1, 2, 16)), closed=True)[i] for i in range(m)]; Z1 = [zl(q) + .15 + .55 * up(i) + .35 * (i in (0, 1, 15, 16)) for i, q in enumerate(LEAF)]; b.poly([(*p, zl(p)) for p in LEAF], "spandrel_mint", tint=80, lod=MID)
    for i in range(m):
        k = (i + 1) % m; a, c, e, g, u, v = LEAF[i], LEAF[k], O1[k], O1[i], FOOT_[i], FOOT_[k]; b.quad((*c, zl(c)), (*a, zl(a)), (*g, Z1[i]), (*e, Z1[k]), "paint_white", tint=220, lod=MID)
        h = .42 if i in (13, 14, 15, 16, 0, 1, 2) else 0                                            # the slope is steep under the rim and runs out flat
        if h: j, l = (np.array(g) * .45 + np.array(u) * .55, np.array(e) * .45 + np.array(v) * .55); zj, zk = DECK + (Z1[i] - DECK) * .3, DECK + (Z1[k] - DECK) * .3; b.quad((*u, DECK), (*v, DECK), (*l, zk), (*j, zj), WHITE, tint=130, lod=MID); b.quad((*j, zj), (*l, zk), (*e, Z1[k]), (*g, Z1[i]), WHITE, tint=130, lod=MID)
        else: b.quad((*u, DECK), (*v, DECK), (*e, Z1[k]), (*g, Z1[i]), WHITE, tint=130, lod=MID)
    I = [0, 3, 7, 10, 13]; b.poly([(*LEAF[i], zl(LEAF[i])) for i in I], "spandrel_mint", tint=80, lod=FAR)
    for i, k in zip(I, I[1:] + I[:1]): b.quad((*FOOT_[i], DECK), (*FOOT_[k], DECK), (*O1[k], Z1[k]), (*O1[i], Z1[i]), WHITE, tint=140, lod=FAR); b.quad((*LEAF[k], zl(LEAF[k])), (*LEAF[i], zl(LEAF[i])), (*O1[i], Z1[i]), (*O1[k], Z1[k]), "paint_white", tint=220, lod=FAR)
    # white beams under the glass, slanting across it: they show as pale stripes from the air
    from shapely.geometry import Polygon, LineString
    P0, d, n = Polygon(LEAF).buffer(-.05), np.array([.67, -.742]), np.array([.742, .67])
    for i in range(-8, 9):
        c = np.array([-34.0, 34.9]) + n * 2.45 * i; g = P0.intersection(LineString([c - d * 40, c + d * 40]))
        if g.length > 1.5: a, e = np.array(g.coords)[[0, -1]]; w = n * .22; q = [(*v, zl(v) + .03) for v in (a + w, a - w, e - w, e + w)]; b.quad(*(q if newell(np.array(q))[2] > 0 else q[::-1]), "paint_white", tint=90, lod=MID)
    W = [(-49.9, 29.75, 53.2), (-51.6, 31.0, 52.3), (-52.3, 33.0, 51.6), (-51.7, 35.3, 51.2), (-50.1, 37.3, 51.0), (-47.4, 39.4, 51.0), (-44.5, 40.9, 51.0)]
    for l, V in ((FINE, spline(W, 2)), ((1,), W), (FAR, W[::3])):
        P = np.array([q[:2] for q in V]); Q = np.array(off(P, .95))
        for i in range(len(V) - 1):
            k = i + 1; a, c, e, g = P[i], P[k], Q[k], Q[i]; za, zc = V[i][2], V[k][2]; b.quad((*c, DECK), (*a, DECK), (*a, za), (*c, zc), WHITE, tint=150, lod=l); b.quad((*c, zc), (*a, za), (*g, za), (*e, zc), "paint_white", tint=200, lod=l); b.quad((*g, DECK), (*e, DECK), (*e, zc), (*g, za), WHITE, tint=130, lod=l)
        if l != FAR: a, e = P[-1], Q[-1]; b.quad((*e, DECK), (*a, DECK), (*a, 51.0), (*e, 51.0), WHITE, tint=150, lod=l); a, e = P[0], Q[0]; b.quad((*a, DECK), (*e, DECK), (*e, 53.2), (*a, 53.2), WHITE, tint=150, lod=l)


def roofs(b):
    # --- eaves
    ax = AXWEST + [_w + u for u in AXES + [80.71]] + EAST_ON; eave_far(b, ROAD, z=SOF, cut=(None, (1, 0)), far=[ROAD[k] for k in (0, 1, 2, 4, 7, 8, 9)])
    with b.at(lod=FINE): eave(b, ROAD, ax, z=SOF, cover="roof_tpo", cut=(None, (1, 0)), hips=(1, len(ROAD) - 2), spots=[(_w + 81.36 + u, .5) for u in (.7, 3.7, 6.7, 9.8, 12.6)])
    eave_shade(b, ROAD, z=SOF, cut=(None, (1, 0)))
    P = [SX, LC, LN, NE0, *BEND, NW1, PE]; L = np.hypot(*np.diff(np.array(P), axis=0).T); c = np.r_[0, np.cumsum(L)]; m = len(L); reach = 3.05; n0 = c[3]; lb = c[-3] - c[4]
    ax = [1.55 + 3.4 * i for i in range(6)] + [c[1] + 1.9 + 3.2 * i for i in range(4)] + [n0 - 2.0] + [n0 + u for u in AXN] + [c[4] + .9 + MN * i for i in range(int(lb / MN))] + [c[-3] + u for u in AXN] + [c[-2] + 2.4]
    eave_far(b, P, reach, z=SOF, cut=((-.4595, .888), WEDGE), far=[*P[:4], BEND[0], BEND[3], BEND[7], *P[-2:]])
    with b.at(lod=FINE): eave(b, P, ax, reach, z=SOF, cover="roof_tpo", cut=((-.4595, .888), WEDGE), inner=[.59, .59] + [0] * (m - 2), hips=(1, 2), spots=[(3.2 + 3.4 * i, 1.0) for i in range(5)] + [(c[1] + 3.5 + 3.2 * i, 1.0) for i in range(3)])
    eave_shade(b, P, reach, z=SOF, cut=((-.4595, .888), WEDGE))
    q = SX - AT1; g = [AT1 + (.3, .5), SX + q / np.hypot(*q) * .3]; b.walls(g, 48.88, SOF - .02, "metal_panel_light", closed=False, below=0, tint=165, shadow=False, collide=False)
    ribbon(b, g, (0, 48.88), (-.16, 48.88), "metal_panel_light", tint=165, lod=MID); ribbon(b, g[::-1], (.16, DECK - .05), (.16, 48.88), "metal_panel_light", tint=150, lod=MID)      # its thickness and the side toward the deck
    # --- the western roof edge runs straight on over the recess of the stair hall: a blade, and open white slats behind it
    o = off(P, reach, cut=((-.4595, .888), WEDGE))[-1]; q = off(ROAD, 3.07)[0]
    for a, c in (((-.62, SOF + .39), (0, SOF + .45)), ((0, SOF + .45), (0, SOF + .50)), ((0, SOF + .50), (-.62, SOF + .44))): ribbon(b, [o, q], a, c, "metal_taupe_light", tint=120)
    A, C = off([o, q], -.17), off([o, q], .45); b.shadow(np.r_[np.c_[A, [SOF + .34] * 2], np.c_[C, [SOF + .35] * 2]], np.array([[0, 1, 3], [0, 3, 2]]))     # as in eave_shade()
    inner = [np.array([-69.0, 49.55]), np.array([-66.1, 44.2]), np.array([-71.55, 35.2])]
    for a, c in ((inner[0], inner[1]), (inner[1], inner[2])): ribbon(b, [a, c], (0, SOF - .1), (0, 48.9), "metal_taupe_light"); ribbon(b, [a, c], (0, 48.9), (-.16, 48.9), "metal_taupe_light"); ribbon(b, [c, a], (.16, DECK - .05), (.16, 48.9), "metal_taupe_light")
    G0, G1 = LP + (.02, -.35), np.array([-70.6, 35.5]); t = np.linalg.solve(np.array([G1 - G0, inner[1] - inner[2]]).T, inner[1] - G0)[0]; X = G0 + (G1 - G0) * t                    # between the glass of the stair hall and that parapet, which cross
    for q3 in ((G0, X, inner[1]), (X, inner[2], G1)): q3 = q3 if np.cross([*(q3[1] - q3[0]), 0], [*(q3[2] - q3[0]), 0])[2] > 0 else q3[::-1]; b.poly([(*e, SOF - .08) for e in q3][::-1], "metal_taupe_light", tint=120, lod=MID); b.poly([(*e, SOF + .02) for e in q3], "roof_membrane", lod=MID)
    b.poly([(*e, SOF + .04) for e in ((-67.9, 43.6), inner[1], inner[0], (-70.4, 49.25), (-67.9, 43.95))], "roof_membrane", lod=MID)      # over the glass of the north wing's west end, as far as the parapet
    d = (q - o) / np.hypot(*(q - o)); n = np.array([-d[1], d[0]]); L = float(np.hypot(*(q - o)))      # n points into the house
    def reachin(p):
        best = 0.0
        for a, c in ((inner[0], inner[1]), (inner[1], inner[2])):
            t = np.linalg.solve(np.array([n, a - c]).T, a - p)
            if -.02 <= t[1] <= 1.02: best = max(best, t[0])
        return best
    for i in range(int(L / .45)):
        p = o + d * (.3 + i * .45); w = reachin(p)
        if w > .8: a = p + n * .6; c = p + n * w; b.tris([(*a, SOF + .20), (*c, SOF - .02), (*c, SOF + .20), (*a, SOF + .40)], [[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]], "paint_white", lod=FINE)
    for k in (.62, 1.6, 2.6): a, c = o + d * .3 + n * k, q - d * .3 + n * k; b.bar([(*a, SOF + .34 - k * .06), (*c, SOF + .34 - k * .06)], .07, .2, "paint_white", lod=MID)
    # --- roof deck
    b.poly([(*p, DECK) for p in [*off(ROAD, -.4), (.2, 14.3), (-.92, 14.25), (-.92, 25.1), (-3.65, 25.1), SB[2], AT0, AT1, SX + (-6.0, -3.0), SX + (.1, .3), *off(P[1:], -.4), inner[1] + (.1, 0), inner[2] + (.1, .1)]], DECKMAT[0], tint=DECKMAT[1])
    plant(b); leaf(b)
    # --- shadows of the masses
    G = [NW, WC, FRONT[1], FRONT[4], EC, TE, (-.9, 25), AT0, (-30, 33), (-60, 40)]; lid(b, G, 12.0); lid(b, G, SOF + .6); fence(b, [G[-1], *G[:8]], 12.0, 48.7); G = [AT1, LC, LN, NE1, BEND[3], NW0, NW1, LW, LP]; lid(b, G, FOOT); lid(b, G, SOF + .6); fence(b, G, FOOT, 48.7)
    b.shadow(*prism_mesh([tuple(p) for p in [PODE, PODW, LP, (-50, 45)]], 12.0, FOOT)); lid(b, [AT0, AT1, LP, (-60, 40), (-30, 33)], SOF + .6); fence(b, [AT0, AT1], 45.4, 48.9); fence(b, [LP, (-60, 40)], 45.4, 48.7); fence(b, [(-14.9, 4.22), (-1.93, 4.22), (-1.93, 19.51), (-10.3, 19.51)], 46.9, 54.47); b.shadow(*prism_mesh([(-14.9, 4.6), (-11.2, 4.6), (-11.2, 17.9), (-8.65, 20.6), (-8.65, 26.8), (-14.9, 26.8)], 46.9, 51.7))
    b.shadow(*prism_mesh([LEAF[i] for i in (0, 2, 4, 7, 10, 13)], 46.9, 52.0)); fence(b, [(-49.9, 29.75), (-52.3, 33.0), (-50.1, 37.3), (-44.5, 40.9)], 46.9, 51.2)


# ---- atrium ------------------------------------------------------------------------------------------------------------------------------------------------------
CS, CN = np.array([2.84, 28.12]), np.array([-7.0, 47.14])    # outer corners of the white canopy
AZ = [L1 + .1, 23.5, 26.55, 29.65, 32.8, 35.9, 39.0, 42.15, 45.29]


def lerp(a, c, t): return np.asarray(a, float) + (np.asarray(c, float) - np.asarray(a, float)) * t


def atrium(b):
    """A see-through wall of 7 x 7 panes, the hall behind it (balconies, stair landings, planted wall, furniture), a slatted canopy in front"""
    d = AT1 - AT0; L = float(np.hypot(*d)); rot = math.degrees(math.atan2(d[1], d[0])); W7 = L / 7
    k = dict(closed=False, below=0, tint=165, shadow=False); w, w1 = (b.walls([AT0, AT1], AZ[1], L1 - .6, "metal_panel_light", lod=l, collide=l == FINE, **k)[0] for l in (FINE, COARSE))      # low windows in a white wall: near by one looks through them into the hall
    for i in range(7):
        u = (i + .5) * W7; w1.put(Window(2.08, 2.0, mat="paint_charcoal", glass="glass_curtain", frame=.06, depth=.14, use="lobby", lod2=False), u, 21.2); w.put(Void(2.08, 2.0, passage=False, depth=.3, reveal="metal_panel_light"), u, 21.2)
        with w.on(u, 21.2) as p:
            for q in ((-1.04, -.97, 0, 2.0), (.97, 1.04, 0, 2.0), (-.97, .97, 0, .07), (-.97, .97, 1.93, 2.0)): p.box(q[0], q[1], .12, .2, q[2], q[3], "paint_charcoal", skip="B" if q[1] - q[0] > 1 else "BTD", bevel=0, lod=FINE)
            p.quad((-.97, .15, .07), (.97, .15, .07), (.97, .15, 1.93), (-.97, .15, 1.93), "glass_clear", tint=115, lod=FINE)
    with b.at(*AT0, 0, rot=rot) as p:                                                                                                                   # x along the glass, y into the hall
        for k in range(1, 8): z, o, h = AZ[k], .09 if k in (1, 4) else .05, .07 if k in (1, 4) else .035; p.box(0, L, -o, .06, z - h, z + h, "paint_charcoal", skip="LRB", lod=FINE); p.quad((0, -.05, z - h), (L, -.05, z - h), (L, -.05, z + h), (0, -.05, z + h), "paint_charcoal", lod=(1,))
        for i in range(8): x = i * W7; p.box(x - .035, x + .035, -.08, .05, AZ[1], AZ[8], "paint_charcoal", skip="BTD", lod=FINE); p.quad((x - .035, -.06, AZ[1]), (x + .035, -.06, AZ[1]), (x + .035, -.06, AZ[8]), (x - .035, -.06, AZ[8]), "paint_charcoal", lod=(1,))
        for i in range(7):
            for k in range(1, 8): p.poly([(i * W7, 0, AZ[k]), (i * W7 + W7, 0, AZ[k]), (i * W7 + W7, 0, AZ[k + 1]), (i * W7, 0, AZ[k + 1])], "glass_clear", tint=100, lod=FINE)
        p.poly([(0, .02, AZ[1]), (L, .02, AZ[1]), (L, .02, AZ[8]), (0, .02, AZ[8])], "glass_clear", tint=100, lod=COARSE); p.collide_quad((0, 0, L1), (L, 0, L1), (L, 0, AZ[8]), (0, 0, AZ[8]))
        hall(p, L); hall_far(p, L)
        for x in (2.9, 8.6, 14.2): p.mark("light", x, -1.2, L1 + 7.8, light="walk")                                                                      # the glow of the hall on the terrace (photograph 026): its clear panes give no light of their own at night
        # --- white band over the glass; the canopy: fifteen blades and a front board that lean outward, eight cross ribs along the axes of the road wing, four dark ties (all read off photograph 026)
        p.box(-1.6, L + 1.2, -.35, .3, 45.29, 49.0, "metal_panel_light", tint=170, skip=""); ed = lambda v: (.54 * v, L - .048 * v); WH, LIT = "paint_white", "concrete_lit"
        for k in range(16):
            v = -.38 - .4345 * k; (a, c), (a1, c1) = ed(v), ed(v - .25); f = dict(lod=FINE); under = np.array([(a, v), (c, v), (c1, v - .25), (a1, v - .25)]) * .035 + .31
            p.poly([(c, v, 45.27), (a, v, 45.27), (a1, v - .25, 45.5), (c1, v - .25, 45.5)], WH, **f); p.poly([(a, v, 45.25), (c, v, 45.25), (c1, v - .25, 45.48), (a1, v - .25, 45.48)], LIT, uv=under, tint=200, **f); p.box(a, c, v - .012, v + .03, 45.215, 45.27, WH, tint=205, skip="BLRT", **f)
        for k in range(16): v = -.38 - .4345 * k; (a, c), (a1, c1) = ed(v), ed(v - .25); p.shadow([(a - .45, v - .45, 45.16), (c - .45, v - .45, 45.16), (c1 - .45, v - .70, 45.39), (a1 - .45, v - .70, 45.39)], [[0, 1, 2], [0, 2, 3]])   # from afar half shade as well; .45 m out from both walls in the court, see eave_shade()
        F, E = -.38 - .4345 * 15, -7.15; (a, c), (a1, c1), (a0, c0) = ed(F), ed(E), ed(-.35)
        p.poly([(a, F, 45.25), (a1, F - .25, 45.48), (c1, F - .25, 45.48), (c, F, 45.25)][::-1], WH, tint=95, lod=COARSE); p.poly([(a0, -.35, 45.3), (c0, -.35, 45.3), (c, F, 45.25), (a, F, 45.25)], WH, tint=80, lod=COARSE); p.poly([(a0, -.35, 45.5), (a1, F - .25, 45.5), (c1, F - .25, 45.5), (c0, -.35, 45.5)], WH, tint=95, lod=COARSE)
        for (u0, v0), (u1, v1) in (((a0, -.35), (a, F - .15)), ((c0, -.35), (c, F - .15))): p.bar([(u0, v0, 45.36), (u1, v1, 45.36)], .05, .3, WH, lod=MID)
        q = [(c0, -.35, 45.4), (L + .32, -.35, 45.4), (L + .45, F - .2, 45.4), (c, F - .2, 45.4)]; p.poly(q, WH, tint=95, lod=FINE); p.poly(q[::-1], WH, tint=95, lod=FINE)                     # up to the wall of the north wing
        for i in range(8):
            u0 = -1.4 + 2.43 * i; v1 = min(-.36, -7.2 + (17.3 - u0) / .517); p.bar([(u0 + .15, -6.92, 45.33), (u0 + (v1 + 7.2) * .517, v1, 45.33)], .04, .2, WH, lod=FINE); p.quad((u0 + .14, F - .018, 45.25), (u0 + .165, F - .018, 45.25), (u0 + .04, F - .262, 45.475), (u0 + .015, F - .262, 45.475), "paint_grey", lod=FINE)
        for i in range(4): u0 = -2.15 + 4.92 * i; p.bar([(u0 + .1, -6.5, 45.95), (u0 + 3.25, -.4, 48.7)], .26, .34, "paint_umber", lod=MID)


# the open well behind the glass, x along the glass and y into the house, worked out from the night photograph 026 at four storeys (they agree within 0.7 m)
WELL = [(-.45, 2.5), (.75, 4.8), (2.3, 7.4), (3.7, 10.2), (5.1, 11.5), (7.2, 11.5), (9.2, 10.1), (11.2, 7.9), (13.5, 5.1), (15.5, 2.9), (17.5, .9)]
BACK = [(-3.4, 4.3), (-2.1, 6.4), (-.5, 9.2), (1.5, 12.6), (4.0, 14.6), (8.6, 14.5), (11.6, 12.0), (13.7, 9.7), (15.9, 7.0), (18.0, 4.9), (19.8, 3.0)]
LANDING = [(2.5, 4.6), (2.5, 3.4), (2.85, 2.5), (3.9, 1.9), (5.9, 1.7), (7.0, 2.25), (7.7, 3.2), (7.85, 4.6)]


def hall(p, L):
    """What one sees behind the glass, by day and at night: white balconies round a leaf-shaped well, the stair with its dark tongues, a planted wall, furniture"""
    LIT, low, at, n = "glass_frosted", dict(lod=FINE), lambda q, z: (*q, z), len(WELL)
    def plaster(pts, t=235, mat=LIT):
        """Smooth white plaster in the light of the lamps: frosted panes before a lit room (use library: neutral white), plain grey by day. t = how much light falls on it; the seeds are those whose rooms are lit all night, at 1.25, 1.0 and 0.75 of the usual light"""
        P = np.array(pts, float); d = P[1, :2] - P[0, :2]; d = d / max(np.hypot(*d), 1e-6); uv = P[:, :2] - P[0, :2] if np.ptp(P[:, 2]) < .35 else np.c_[(P[:, :2] - P[0, :2]) @ d, P[:, 2] - P[0, 2]]; p.poly(P, mat, uv=uv * .035, tint=70, seed=29 if t >= 240 else 169 if t >= 215 else 115, **low)
    def wall(a, c, z0, z1, t=235, mat=LIT): plaster([at(a, z0), at(c, z0), at(c, z1), at(a, z1)], t, mat)
    def office(a, c, F, z1, room):
        with p.at(use="lobby" if room % 3 else "lab", room=room * 37 % 251, floor=F) as g: g.quad(at(a, F + .12), at(c, F + .12), at(c, z1), at(a, z1), "glass_window", **low)
        d = (c - a) / np.hypot(*(c - a)) * .03; o = np.array([d[1], -d[0]]); p.quad(at(a - d + o, F + .12), at(a + d + o, F + .12), at(a + d + o, z1), at(a - d + o, z1), "metal_taupe", **low)
    X0, X1, Y1, TOPZ = -4.2, L + 3.2, 16.0, 45.27
    plaster([(X0, .1, L1), (X1, .1, L1), (X1, Y1, L1), (X0, Y1, L1)], 200)
    p.poly([(X0, .1, TOPZ), (X0, Y1, TOPZ), (X1, Y1, TOPZ), (X1, .1, TOPZ)], "wood_soffit", tint=170, **low)                             # timber ceiling
    for a, c in (((X0, .1), (X0, Y1)), ((X0, Y1), (X1, Y1)), ((X1, Y1), (X1, .1)), ((0, .12), (X0, .12)), ((X1, .12), (L, .12))): wall(a, c, L1, TOPZ, 200)
    for k, F in enumerate((L1, L2, L3, L4, L5, L6)):
        up = TOPZ if k == 5 else F + S - .62
        for i in range(n - 1):
            a, c, e, g = WELL[i], WELL[i + 1], BACK[i + 1], BACK[i]; north = i >= 5                                                       # lit wall behind the balcony, glass before the offices and laboratories
            if i in (1, 2, 3, 6, 7, 8): wall(g, e, up - .5, up, 230); wall(g, e, F, F + .12, 200); q0, q1 = np.asarray(g, float), np.asarray(e, float); [office(lerp(q0, q1, j / 3), lerp(q0, q1, (j + 1) / 3), F, up - .5, k * 16 + i) for j in range(3)]
            else: wall(g, e, F, up, 250)
            if i < 2 and k: o, q = lerp(g, a, .03), lerp(e, c, .03); p.quad(at(o, up - .16), at(q, up - .16), at(q, up - .1), at(o, up - .1), "lamp_cool", **low)            # a line of light high on the southern walls
            if not k: continue
            wall(a, c, F - .62, F + .22, 255); p.quad(at(a, F + .24), at(c, F + .24), at(c, F + 1.05), at(a, F + 1.05), "glass_clear", tint=150, **low); wall(c, a, F - .62, F + .22, 200)
            p.bar([at(a, F + 1.07), at(c, F + 1.07)], .05, .04, "aluminium", lod=FINE); p.quad(at(a, F), at(c, F), at(e, F), at(g, F), "step_concrete", tint=140, **low); p.quad(at(g, F - .62), at(e, F - .62), at(c, F - .62), at(a, F - .62), "wood_ipe", tint=90, **low)
            x, y = lerp(lerp(a, c, .5), lerp(g, e, .5), .62); p.poly([(x - .07, y - .07, F - .63), (x - .07, y + .07, F - .63), (x + .07, y + .07, F - .63), (x + .07, y - .07, F - .63)], "lamp_cool", **low)
            if north:                                                                                                                              # strips of light under the northern balconies
                for t in (.25, .75):
                    m = lerp(lerp(a, c, t), lerp(g, e, t), .3); d = np.asarray(c, float) - a; d /= np.hypot(*d); w = np.array([-d[1], d[0]]) * .06; v = np.array([1.0, 0]) * .42; p.poly([at(m + v * u + w * h, F - .63) for u, h in ((-1, 1), (1, 1), (1, -1), (-1, -1))][::1 if np.cross([*v, 0], [*w, 0])[2] > 0 else -1], "lamp_cool", **low)
        if k: end = [WELL[0], BACK[0]]; wall(end[1], end[0], F - .62, F + .22); wall(WELL[-1], BACK[-1], F - .62, F + .22)
        if k == 5:
            for x, y in ((2.7, 8.1), (3.8, 7.7), (2.55, 10.2), (3.95, 10.0), (10.7, 7.2), (11.75, 5.6), (13.6, 4.5), (14.5, 3.7), (15.9, 2.9), (17.0, 2.4)): p.poly([(x - .42, y - .05, TOPZ - .012), (x - .42, y + .05, TOPZ - .012), (x + .42, y + .05, TOPZ - .012), (x + .42, y - .05, TOPZ - .012)], "lamp_cool", **low)
        for i, w0 in ((0, .3), (4, .4), (9, .3)): a, c = lerp(BACK[i], BACK[i + 1], w0), lerp(BACK[i], BACK[i + 1], w0 + .36); o = (c - a) / np.hypot(*(c - a)) * .045; o = np.array([o[1], -o[0]]); p.quad(at(a + o, F), at(c + o, F), at(c + o, F + 2.25), at(a + o, F + 2.25), "wood_door" if i < 5 else "glass_frosted", **low)
        if k < 5:                                                                                                                              # stair: a dark tongue half way up, on a white shaft
            z = F + 1.72; p.extrude(LANDING, z - .6, z, "paint_charcoal", cap_mat="step_concrete", bottom=False, **low); plaster([(x, y, z - .6) for x, y in LANDING][::-1], 235)
            for a, c in zip(LANDING[1:-1], LANDING[2:]): p.quad(at(a, z + .02), at(c, z + .02), at(c, z + 1.0), at(a, z + 1.0), "glass_clear", tint=150, **low); p.bar([at(a, z + 1.03), at(c, z + 1.03)], .05, .04, "aluminium", lod=FINE)
            zb = max(z - S, L1); wall((2.75, 2.35), (4.95, 2.35), zb, z - .6, 245); wall((4.95, 2.35), (4.95, 2.7), zb, z - .6, 200); wall((2.75, 4.4), (2.75, 2.35), zb, z - .6, 150)
            plaster([(4.95, 2.35, z - 1.5), (7.0, 2.5, z - .62), (4.95, 2.35, z - .62)], 235)
            for (x0, y0, z0), (x1, y1, z1) in (((7.5, 4.3, z), (10.7, 8.2, F + S)), ((9.0, 10.0, F), (6.3, 4.7, z))):                                    # two flights a storey
                v = np.array([x1 - x0, y1 - y0]); v = np.array([v[1], -v[0]]) / np.hypot(*v) * .75
                for sg in (-1, 1): a, c = (x0 + v[0] * sg, y0 + v[1] * sg), (x1 + v[0] * sg, y1 + v[1] * sg); a, c = (a, c) if sg > 0 else (c, a); za, zc = (z0, z1) if sg > 0 else (z1, z0); p.quad((*a, za - .3), (*c, zc - .3), (*c, zc + .15), (*a, za + .15), "paint_charcoal", **low); p.quad((*a, za + .2), (*c, zc + .2), (*c, zc + 1.0), (*a, za + 1.0), "glass_clear", tint=150, **low)
                o = np.array([(x0 + v[0], y0 + v[1], z0), (x1 + v[0], y1 + v[1], z1), (x1 - v[0], y1 - v[1], z1), (x0 - v[0], y0 - v[1], z0)]); o = o if newell(o)[2] > 0 else o[::-1]; p.poly(o, "step_concrete", tint=140, **low); plaster((o - [0, 0, .28])[::-1], 225)
    # planted wall at the north end of the glass
    rnd = random.Random(4); p.quad((L - .12, 1.0, L1), (L - .12, .15, L1), (L - .12, .15, 45.0), (L - .12, 1.0, 45.0), "paint_green", tint=60, **low)
    for i in range(110): y, z, r = rnd.uniform(.2, .95), rnd.uniform(L1 + .3, 44.8), rnd.uniform(.1, .26); x = L - .14 - rnd.uniform(0, .04); p.poly([(x, y + r, z - .2 * r), (x - .05, y, z - r), (x - .01, y - r, z + .1 * r), (x - .06, y, z + r)], "leaf_green", seed=rnd.randint(0, 255), tint=230, **low)
    # hall floor: sofas, tables, a reception desk
    for x, y, w, d, m, h in ((3.4, 5.6, 2.2, .8, "paint_navy", .75), (9.8, 2.5, .9, .9, "paint_navy", .42), (11.3, 3.4, 1.0, 1.0, "paint_navy", .42), (12.8, 2.3, 2.0, .8, "paint_navy", .75), (14.6, 3.6, .9, .9, "paint_navy", .42), (8.7, 5.4, 1.5, .8, "wood_door", .74), (12.0, 6.0, 1.6, .8, "wood_door", .74), (6.2, 9.4, 3.4, .8, "paint_white", 1.05), (.8, 1.6, 1.6, .7, "paint_navy", .75)):
        p.box(x - w / 2, x + w / 2, y, y + d, L1 + .05, L1 + h, m, skip="D", bevel=0, **low)
        if m == "paint_navy" and w > 1.5: p.box(x - w / 2, x + w / 2, y + d - .2, y + d, L1 + h, L1 + h + .25, m, skip="D", **low)
    for F in (L2, L3, L4, L5, L6):                                                                                             # dark lounge chairs and light desks on the northern balconies
        for x, y in ((12.4, 7.6), (15.2, 4.3)): p.box(x - .7, x + .7, y, y + .75, F + .05, F + .82, "paint_black", skip="DB", **low)
        p.box(9.6, 10.9, 10.6, 11.2, F + .1, F + .74, "wood_soffit", skip="DB", **low)
    for x, y in ((1.5, 1.5), (9, 4), (14, 2.5), (8, 9)): p.mark("light", x, y, 44.8, light="spot")


def hall_far(p, L):
    """The same hall from more than 60 m: lit back wall, white fronts of the balconies, the shaft of the stair with its dark tongues"""
    def lit(a, c, z0, z1, seed, lod=COARSE): q = np.array([(*a, z0), (*c, z0), (*c, z1), (*a, z1)], float); p.poly(q, "glass_frosted", uv=np.array([(0, 0), (.1, 0), (.1, .1), (0, .1)]), tint=70, seed=seed, lod=lod)
    far, near, back, top = (1,), [(-.45, 2.5), (5.1, 11.5), (7.2, 11.5), (17.5, .9)], [(-3.4, 4.3), (2.8, 13.6), (9.5, 13.8), (19.8, 3.0)], 45.27
    for a, c, s in zip([(-4.2, .12), *back], [*back, (L + 3.2, .12)], (169, 29, 29, 169, 169)): lit(a, c, L1, top, s)
    p.poly([(-4.2, .1, L1), (L + 3.2, .1, L1), (L + 3.2, 14, L1), (-4.2, 14, L1)], "step_concrete", tint=110, lod=COARSE); p.poly([(-4.2, .1, top), (-4.2, 14, top), (L + 3.2, 14, top), (L + 3.2, .1, top)], "wood_soffit", tint=170, lod=COARSE)
    lit((2.75, 2.35), (4.95, 2.35), L1, L5 + 1.2, 29); lit((4.95, 2.35), (4.95, 4.4), L1, L5 + 1.2, 115)
    for F in (L2, L3, L4, L5, L6):
        for a, c in ((near[0], (6.15, 11.8)), ((6.15, 11.8), near[3])): p.quad((*a, F - .62), (*c, F - .62), (*c, F + .22), (*a, F + .22), "paint_white", tint=200, lod=FAR)
        for a, c, e, g in zip(near[:-1], near[1:], back[1:], back[:-1]): p.quad((*a, F - .62), (*c, F - .62), (*c, F + .22), (*a, F + .22), "paint_white", tint=200, lod=far); p.quad((*g, F - .62), (*e, F - .62), (*c, F - .62), (*a, F - .62), "wood_ipe", tint=90, lod=far)
        z = F - S + 1.72; p.quad((2.5, 1.85, z - .6), (7.6, 1.85, z - .6), (7.6, 1.85, z), (2.5, 1.85, z), "paint_charcoal", lod=far); p.quad((7.5, 4.3, z - .3), (10.7, 8.2, F - .3), (10.7, 8.2, F + .15), (7.5, 4.3, z + .15), "paint_charcoal", lod=far)


# ---- the hall between the two buildings ---------------------------------------------------------------------------------------------------------------------------
PINK = "marble_pink"


def link(b):
    w = b.walls(LINK, 38.48, None, "metal_panel_dark", tint=95, thrift=True); road, court = w[0], w[2]; rows = [23.45, 24.85, 25.9, 28.4, 29.3, 30.0, 32.65, 33.55, 34.2]; z0, z1 = L1, 36.3; h = z1 - z0
    cols = [1.5 + 1.6 * i for i in range(6)]; lf = Leaf("g", (), stile=.1, handle="long", hmat="aluminium"); cw = lambda doors: Curtain(10.95, h, cols=frac(cols, 0, 10.95), rows=frac(rows, z0, h), cap=(.06, .09), mat="paint_charcoal", glass="glass_blue", depth=.12, doors=doors, use="lobby")
    glazing(road, cw({2: lf, 3: lf}), 6.525, z0); glazing(court, cw({3: lf, 4: lf}), 6.475, z0); b.poly([(x, y, 38.44) for x, y in off(LINK, -.02, closed=True)], WHITE, tint=WT); b.sweep(LINK, Profile().by(.04).by(0, .12).to(0, .12), "metal_panel_dark", z=38.4, closed=True, lod=MID)
    # portal of pink marble on the road side
    with b.at(0, 20.4, 0) as p:
        text_blocks(p, 6.95, 14.95, 28.6, 29.4, 8, PINK, 0, 3.1, 5, (70, 125), skip="B")
        for x0, x1 in ((6.95, 7.45), (14.45, 14.95)):
            for i in range(9): p.box(x0, x1, 0, 3.1, L1 - .9 + i * .9667, L1 - .9 + (i + 1) * .9667, PINK, tint=70 + (i * 37 + int(x0)) % 60, skip="BTD", collide=True, lod=FINE)
            p.box(x0, x1, 0, 3.1, L1 - .9, 28.6, PINK, tint=95, skip="BTD", lod=COARSE)
        p.poly([(7.45, .02, 28.6), (7.45, 3.1, 28.6), (14.45, 3.1, 28.6), (14.45, .02, 28.6)], PINK, tint=80)
        for q in ([(6.95, 28.5), (14.95, 28.5), (14.95, 29.3), (6.95, 29.3)], *[[(x, L1 - .9), (x + .5, L1 - .9), (x + .5, 28.6), (x, 28.6)] for x in (6.95, 14.45)]): p.shadow([(x, -.45, z) for x, z in q], [[0, 1, 2], [0, 2, 3]])      # .45 m farther out, see eave_shade()
        for q in ([(6.95, -.45, 28.5), (14.95, -.45, 28.5), (14.95, 3.1, 28.5), (6.95, 3.1, 28.5)], *[[(x, -.45, L1 - .9), (x, 3.1, L1 - .9), (x, 3.1, 28.6), (x, -.45, 28.6)] for x in (7.2, 14.7)]): p.shadow(q, [[0, 1, 2], [0, 2, 3]])
    # marble end of HSRB I beside the hall
    q = marble(b, [(17.4, 23.0), (20.36, 23.0), (20.36, 28.9), (17.4, 28.9)], 38.9, None, BASE); b.poly([(x, y, 38.88) for x, y in ((17.4, 23.0), (20.36, 23.0), (20.36, 28.9), (17.4, 28.9))], "metal_taupe"); [patch(f, 21.4, 38.8, BASE, 21) for f in q]
    b.sweep([(17.4, 23.0), (20.36, 23.0), (20.36, 28.9), (17.4, 28.9)], Profile().by(.05).by(0, .09).to(0, .09), "metal_taupe", z=38.86, closed=True, lod=MID)



# ---- outside -----------------------------------------------------------------------------------------------------------------------------------------------------
def climb(line, z0, z1):
    """Points of a sloping walk: its height grows evenly with its length"""
    P = np.array(line, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; return [(x, y, z0 + (z1 - z0) * t / s[-1]) for (x, y), t in zip(line, s)]


def approach(b):
    """From the walk on Haygood Drive up to the portal: 32 risers of six inches in seven flights that turn from 35 degrees to square, two ramps with steel rails and two looping walks. The corners of the stairs come from two or three solved photographs (0.02 to 0.5 m), the bends of the walks from two aerial photographs of June 2024, what the portal hides there from OpenStreetMap."""
    p = lambda *a: np.array(a, float); w = 2.75 * p(.82, -.573); g = 14.2
    F1a = p(-.14, -13.12), p(-.14, -13.12) + w, p(.44, -11.99), p(.44, -11.99) + w; F1b = p(1.11, -10.87), p(1.11, -10.87) + w, p(1.73, -9.77), p(1.73, -9.77) + w
    F2 = p(3.80, -7.90), p(5.84, -9.42), p(3.97, -6.59), p(6.56, -8.52); F3 = p(4.66, -5.6), p(7.16, -7.19), p(5.47, -4.42), p(8.17, -5.75); F4 = p(6.77, -2.76), p(9.38, -3.48), p(7.34, -.74), p(9.92, -1.14); F5 = p(8.5, 5.3), p(11.3, 5.3), p(8.5, 5.66), p(11.3, 5.66); F6 = p(8.45, 10.2), p(11.4, 10.2), p(8.45, 11.3), p(11.4, 11.3)
    for F, n, z0, z1, base in ((F1a, 5, 15.43, 16.19, g), (F1b, 5, 16.19, 16.95, g), (F2, 4, 16.95, 17.56, 15.5), (F3, 5, 17.56, 18.32, 15.8), (F4, 7, 18.32, 19.39, 16.2), (F5, 2, 19.46, 19.765, 16.8), (F6, 4, 19.8, 20.41, 17.4)): flight(b, *F, n, z0, z1, base)
    W1 = [(*F1b[2], 16.95), (-.35, -9.3, 17.03), (-2.25, -7.9, 17.17), (-3.85, -6.1, 17.34), (-4.55, -4.6, 17.42), (-4.25, -3.4, 17.46), (-3.15, -2.6, 17.52), (-1.35, -2.55, 17.63), (2.45, -2.7, 17.95), (5.67, -3.05, 18.32)]
    W0 = [(2.75, -8.37, 16.95), (.55, -7.9, 17.03), (-.95, -6.8, 17.17), (-2.25, -5.4, 17.34), (-2.7, -4.6, 17.42), (-2.6, -4.2, 17.46), (-2.25, -3.97, 17.52), (-1.15, -3.9, 17.63), (2.25, -4.1, 17.95), (5.27, -4.47, 18.32)]
    E = (18.32, 18.51, 18.70, 18.88, 19.01, 19.06, 19.10, 19.15, 19.20, 19.28, 19.36)                 # one in twelve up to the bend, then half as steep
    E1 = [(*q, z) for q, z in zip([(8.67, -5.23), (11.1, -5.42), (13.3, -5.5), (15.4, -5.35), (17.2, -4.6), (18.45, -3.1), (18.9, -1.0), (18.65, 1.1), (17.8, 2.6), (16.3, 3.45), (14.0, 3.65), (11.27, 3.75)], (*E, 19.44))]
    E0 = [(*q, z) for q, z in zip([(9.48, -3.6), (11.35, -3.85), (13.3, -3.98), (15.0, -3.85), (16.3, -3.35), (17.05, -2.4), (17.35, -1.0), (17.2, .4), (16.6, 1.4), (15.6, 1.95), (14.0, 2.1), (10.47, 2.25)], (*E, 19.42))]
    # two more walks without rails that go round the last two flights, west to the landing between them and east to the forecourt
    N1 = climb([(8.15, 2.45), (6.4, 2.45), (5.1, 2.65), (4.15, 3.5), (3.7, 4.7), (3.65, 6.2), (4.0, 7.35), (4.9, 8.25), (6.3, 8.85), (8.46, 9.0)], 19.43, 19.79); N0 = climb([(8.35, 4.0), (6.6, 4.0), (5.8, 4.15), (5.3, 4.6), (5.1, 5.2), (5.1, 6.0), (5.3, 6.6), (5.75, 7.05), (6.6, 7.35), (8.47, 7.5)], 19.44, 19.78)
    S1 = climb([(11.33, 7.5), (13.6, 7.45), (15.7, 7.75), (17.2, 8.9), (17.85, 10.7), (17.85, 12.6), (17.2, 14.4), (15.9, 15.7), (14.6, 16.1)], 19.78, 20.62); S0 = climb([(11.35, 9.0), (13.6, 8.95), (15.2, 9.2), (16.0, 9.9), (16.35, 11.0), (16.35, 12.4), (15.9, 13.5), (15.2, 14.2), (14.6, 14.4)], 19.79, 20.54)
    way(b, W0, W1, 15.4); way(b, E1, E0, 16.4); way(b, N0, N1, 17.4); way(b, S1, S0, 17.4)
    for q in (W1, W0, E1): c = np.array(q); rail(b, c[1:-1])
    pave(b, [F1a[0] + (-.9, -1.5), F1a[1] + (-.2, -1.9), F1a[1] + (.35, .1), F1a[1], F1a[0]], 15.43, g); pave(b, [F1a[2], F1a[3], F1b[1], F1b[0]], 16.19, g)
    pave(b, [F1b[2], F1b[3], (6.55, -12.05), (9.65, -11.42), (9.75, -8.6), (9.27, -6.82), (7.52, -6.57), F2[3], F2[1], F2[0], (2.75, -8.37)], 16.95, g + .6)
    pave(b, [F2[2], F2[3], F3[1], F3[0]], 17.56, 15.5); pave(b, [F3[2], F3[3], (8.67, -5.23), (9.48, -3.6), F4[1], F4[0], (5.67, -3.05), (5.27, -4.47)], 18.32, 15.8)
    pave(b, [F4[2], F4[3], (10.47, 2.25), (11.27, 3.75), F5[1], F5[0], (8.35, 4.0), (8.15, 2.45)], lambda x, y: 19.39 + (y + .9) * .0113, 16.2); pave(b, [F5[2], F5[3], (11.33, 7.5), (11.35, 9.0), F6[1], F6[0], (8.46, 9.0), (8.47, 7.5)], lambda x, y: 19.765 + (y - 5.66) * .0077, 16.8)
    up = lambda x, y: min(L1, 20.41 + (y - 11.3) * .0429)                                             # the forecourt falls towards the stairs
    pave(b, [(4.4, 14.3), (8.45, 14.3), F6[2], F6[3], (11.4, 14.3), (14.6, 14.4), (14.6, 16.1), (14.95, 16.1), (14.95, 20.4), (4.4, 20.4)], up, 17.4, skirt=(0, 1, 3, 4, 5, 6, 7)); pave(b, [(4.4, 20.4), (17.4, 20.4), (17.4, 23.5), (4.4, 23.5)], L1, 17.4, skirt=(0, 1))
    # the low wall behind the bicycle rings, the side of the upper flights
    b.garden_wall([(9.32, -6.62), (7.57, -6.37)], 17.69, STEP, thick=.3, base=15.6, coping=.05, over=0); A, B, C = p(*F2[1]), p(*F2[3]), p(7.57, -6.42)
    for q, r, zq, zr in ((A, B, 17.13, 17.73), (B, C, 17.73, 18.01)): n = p(-(r - q)[1], (r - q)[0]); n *= .14 / np.hypot(*n); b.quad((*q, 15.6), (*r, 15.6), (*r, zr), (*q, zq), STEP, tint=120); b.quad((*q, zq), (*r, zr), (*(r + n), zr), (*(q + n), zq), STEP, tint=150, lod=MID); b.quad((*(r + n), 16.88), (*(q + n), 16.88), (*(q + n), zq), (*(r + n), zr), STEP, tint=120, lod=MID); b.collide_quad((*q, 15.6), (*r, 15.6), (*r, zr), (*q, zq))
    for i in range(7):                                                                                        # bicycle rings in front of it
        with b.at(7.06 + i * .24, -8.22 - i * .035, 16.95, rot=78, lod=FINE) as r: r.pipe([(0, .42 * math.cos(t), .42 + .42 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 11)], .024, "paint_charcoal", n=(4, 0, 0), caps=False)


BEDS = dict(south=[(-5.5, 28.4), (-3.65, 28.3), (3.8, 27.9), (3.9, 28.45), (7.0, 28.45), (7.6, 31.0), (7.9, 33.6), (7.4, 35.7), (6.0, 37.2), (4.7, 37.7), (3.1, 37.8), (1.4, 37.2), (-.4, 36.9), (-2.6, 37.0), (-4.7, 37.4), (-6.3, 38.7), (-7.2, 40.5), (-7.8, 42.1), (-8.3, 44.0), (-9.2, 45.7), (-10.4, 46.4), (-12.0, 46.1), (-13.2, 43.6)],
            north=[(-6.7, 48.4), (-6.2, 47.3), (-5.0, 46.2), (-2.2, 45.6), (1.0, 45.6), (3.5, 46.4), (6.0, 47.5), (8.6, 48.6), (10.6, 49.9), (12.1, 51.7), (12.8, 53.6), (12.6, 55.2), (11.7, 56.5), (10.4, 57.3), (9.6, 57.4), (7.8, 55.4), (5.4, 53.6), (1.0, 51.2), (-2.0, 50.2), (-5.6, 49.3)],
            east=[(9.0, 60.8), (10.4, 60.9), (11.2, 62.4), (10.8, 64.3), (9.4, 66.3), (7.9, 67.6), (6.4, 68.4), (5.4, 67.6), (6.6, 66.0), (7.7, 64.2), (8.8, 62.6)], cafe=[(13.3, 28.45), (17.25, 28.45), (17.25, 41.5), (18.1, 42.4), (17.3, 43.5), (15.8, 43.9), (14.2, 43.4), (13.4, 41.8), (13.2, 38.0)])


def court(b):
    """The garden court between the wings, open to the south-east: pale concrete, four mulched beds, a curved seat wall. Outlines rectified from two solved photographs and two aerials. In the east
    the paving goes on to the big bed and runs out onto the walk round it (RUNOUT); its tables belong to the script of Building I"""
    from shapely.geometry import LineString, Polygon, box as rect
    ring = [(3.82, 28.38), (17.3, 28.38), (17.3, 41.22), *RUNOUT, (16.8, 62.6), (15.3, 61.6), (13.6, 64.5), (11.5, 68.5), (9.5, 72.0), (8.6, 76.0), (5.4, 76.0), (5.5, 73.5), (4.2, 71.0), (2.4, 69.8), (2.2, 67.72), (4.2, 58.6), (-12.3, 46.2), *map(tuple, (AT1, AT0)), (-3.65, 28.2), (3.82, 27.75)]; f = court_floor
    whole = Polygon(ring); out = LineString(RUNOUT); band = out.buffer(2.4); beds = [Polygon(q).buffer(0) for q in BEDS.values()]; far = lambda s: Polygon([(-60, (36 + 30) / .87), (60, (36 - 30) / .87), (60, 200 * s), (-60, 200 * s)]); free = whole
    for q in beds: free = free.difference(q)
    def lay(g, lod=FINE, collide=False):
        for q in getattr(g, "geoms", [g]):
            if q.geom_type == "Polygon" and q.area > .003:
                P, I = kit_tris(q); P = np.array([(x, y, f(x, y)) for x, y in P])
                if collide: b.collide(P, I)
                else: b.tris(P, I, PAVE, uv=P[:, :2], lod=lod, tint=PALE)
    for s in (1, -1): lay(free.difference(band).intersection(far(s))); lay(whole.difference(band).intersection(far(s)), collide=True)                      # the level half at the house, the sloping half beyond it
    x0, y0, x1, y1 = band.bounds; n = 1.3
    for i in range(int((x1 - x0) / n) + 1):                                                                  # the last metres in the east bend down to the walk: small squares
        for j in range(int((y1 - y0) / n) + 1): c = rect(x0 + i * n, y0 + j * n, x0 + (i + 1) * n, y0 + (j + 1) * n).intersection(band); lay(c.intersection(free)); lay(c.intersection(whole), collide=True)
    lay(whole.simplify(.4), COARSE); joints(b, free.difference(band).buffer(-.05), f, 53.8, 2.44); joints(b, free.intersection(band).buffer(-.05), f, 53.8, 2.44, piece=1.2, at=free.difference(band).buffer(-.05)); e = list(zip(ring, ring[1:])); k = len(RUNOUT)
    for a, c in e[k + 2:k + 13]: q = (*a, 17.2), (*c, 17.2), (*c, f(*c)), (*a, f(*a)); b.quad(*q, STEP, tint=100, lod=FINE); b.collide_quad(*q)
    lip = lambda q, m: (q[0] + m[0] * .03, q[1] + m[1] * .03, f(*q) - .05)                                    # a bevel of 3 cm closes the edge that lies on the ground
    for a, c in e[2:k + 2]: u = np.subtract(c, a); u = u / np.hypot(*u); m = u[1], -u[0]; b.quad(lip(a, m), lip(c, m), (*c, f(*c)), (*a, f(*a)), PAVE, tint=PALE - 14, lod=FINE)
    e = list(LineString(ring[k + 2:k + 14]).simplify(.6).coords); [b.quad((*a, 17.2), (*c, 17.2), (*c, f(*c)), (*a, f(*a)), STEP, tint=100, lod=COARSE) for a, c in zip(e, e[1:])]
    iris = lambda x, y: x > 6.5 + 1.2 * math.sin(y) and y > 47.5 + .35 * (12.8 - x) or 64 < y < 66.4                                         # upright blades at the seat wall, in the photograph on the right
    for (k, q), n in zip(BEDS.items(), (180, 130, 24, 60)): bed(b, q, f, rise=dict(south=.3, north=.42, east=.2, cafe=.15)[k], tufts=n, seed=len(k), inset=.8, tall=iris, gap=.92, fern=dict(cafe=.25, east=.3).get(k, .03))
    seat = [(12.95, 53.3), (13.05, 54.7), (12.45, 56.1), (11.2, 57.2), (9.7, 57.75)]; b.garden_wall(seat, [21.12, 21.12, 21.1, 21.08, 20.98], STEP, thick=.45, base=20.0, coping=.06, over=0)
    lamp(b, -.5, 37.0, FALL(0, 37) + .1); lamp(b, 25.4, 62.2, 20.5)
    for x, y in ((5.4, 37.6), (-7.0, 39.6), (6.8, 47.9)): b.box(x - .09, x + .09, y - .09, y + .09, FALL(x, y) - .1, FALL(x, y) + .95, "paint_charcoal", skip="D", lod=MID)


# Four flights from Andrews Circle up to the court, across the two arms of a looping walk: left and right end of the lowest and of the highest riser, number, level below and above
GARDEN = [((1.72, 88.42), (-.22, 87.38), (2.43, 87.1), (.49, 86.06), 6, 16.72, 17.62), ((3.52, 84.76), (1.48, 83.94), (4.57, 82.16), (2.53, 81.34), 8, 17.67, 18.85), ((6.35, 79.9), (3.65, 78.8), (7.15, 78.3), (4.35, 77.6), 6, 18.88, 19.78), ((7.85, 77.27), (4.95, 77.17), (8.5, 76.03), (5.5, 76.03), 5, 19.79, 20.54)]


def garden(b):
    """The stairs in the garden behind the house. Places from two aerial photographs of June 2024, heights between the pavement and the court: both walks and stairs come out at steps of 0.15 m and a rise of one in twenty"""
    for i, F in enumerate(GARDEN): flight(b, *[np.array(q, float) for q in F[:4]], *F[4:], F[5] - .8, rails=(1, 0) if i % 2 else (0, 1))
    pave(b, [GARDEN[2][3], GARDEN[2][2], GARDEN[3][0], GARDEN[3][1]][::-1], 19.785, 18.6)


def terrace(b):
    """The level walk north of the house, 4 to 6 m above the road: planting inside a wall of grey granite that carries on the podium"""
    wall = [PODE, (-18.4, 75.0), (-15.6, 76.1), (5.2, 76.0), (5.5, 73.6)]; inner = off(wall, .25)                         # (seen from the terrace the wall lies to the right)
    glass = [tuple(p) for p in off(BEND, -2.9)][::-1]; house = [(2.2, 67.72), *[tuple(p) for p in off([NE0, NE1], -.45)][1:]]
    ring = [tuple(PODE), tuple(NW0 + (.1, -.4)), *glass, *house[::-1], (2.4, 69.8), (4.2, 71.0), (5.5, 73.5), (5.2, 76.0), (-15.6, 76.1), (-18.4, 75.0)]
    bank = [(-42.6, 63.0), (-34.0, 66.6), (-27.0, 69.4), (-24.0, 71.5), (-20.0, 73.7), (-17.0, 74.0), (-11.0, 73.2), (-5.0, 73.8), (-1.0, 73.5), (2.0, 71.8), (4.4, 71.6), (5.2, 73.5), (4.95, 75.7), (-15.5, 75.8), (-18.2, 74.7), (-43.2, 62.9)]
    front = [(1.6, 67.9), (1.2, 68.9), (-.5, 70.2), (-2.0, 70.7), (-6.0, 71.2), (-10.0, 70.0), (-11.0, 68.9), (-17.5, 68.6), (-18.0, 69.3), (-20.5, 69.2), (-21.3, 67.6), (-21.2, 66.95), (-18.8, 66.8)]
    from shapely.geometry import Polygon
    level = lambda x, y: L1 + (FALL(x, y) - L1) * max(0.0, min(1.0, (x + 6) / 11.2)); free = Polygon(ring).buffer(0)                                   # it runs down to the court, which lies 0.24 m lower at its corner
    for q in (bank, front): free = free.difference(Polygon(q).buffer(0))
    for g in getattr(free, "geoms", [free]):
        if g.geom_type == "Polygon" and g.area > .05: P, I = kit_tris(g); P = np.array([(x, y, level(x, y)) for x, y in P]); b.tris(P, I, PAVE, uv=P[:, :2], tint=PALE, lod=FINE); b.collide(P, I)
    P, I = kit_tris(Polygon(ring).buffer(0).simplify(.4)); P = np.array([(x, y, level(x, y)) for x, y in P]); b.tris(P, I, PAVE, uv=P[:, :2], tint=PALE, lod=COARSE)
    for q in (bank, front): P, I = kit_tris(Polygon(q).buffer(0)); b.collide(np.array([(x, y, level(x, y)) for x, y in P]), I)
    bed(b, bank, level, .12, tufts=8, seed=31, inset=.5); bed(b, front, level, .2, tufts=14, seed=32)
    b.garden_wall(off(wall[1:], .2), 21.25, "granite", thick=.45, base=15.9, coping=.1, coping_mat="limestone_plain")


def notes(b):
    """What the script tells the game and the next reader"""
    b.entrance = (10.15, 23.5); P = [path_at(FRONT, u)[0] + path_at(FRONT, u)[1] * o for u, o in ((2.9, 4.3), (2.9, 6.6), (7.7, 6.6), (7.7, 4.3))]; b.paving.append(np.round(b.campus(P), 2).tolist())
    b.foot_ok(4, "photograph 037: the glass of this bay goes down to 14.55 and the ground before it lies at 13.2", x=-56.17, y=5.88, r=3)
    b.foot_ok(11, "stairs, ramps and court were measured in photographs of 2022 and 2023; the terrain was raised round them after hsrb-2_terrain.json, see docs/buildings/centre-hsrb.md", x=10.15, y=23.5, r=3)
    b.foot_ok(4, "photograph ceext: at its south-east end the band of glass comes down to less than half a metre above the bank", x=.11, y=14.2, r=3)
    b.foot_ok(4, "not a window: the white front of a balcony inside the atrium", x=-17.68, y=33.5, r=2)
    for x, y in ((3.04, 28.13), (-18.57, 66.97)): b.foot_ok(4, "the glass stands on the level floor of court and terrace; the bed before it is flat at its edge and heaped up in the middle", x=x, y=y, r=3)
    for x, y in ((-43.12, 62.95), (-63.16, 53.67), (-41.0, 64.08)): b.foot_ok(7, "foot of a door in sloping ground: the wall beside it ends at the sill", x=x, y=y, r=.6)
    for t in ("The walls of the podium to the north-west (doors, louvres) and the west face of the northern wing below 24 m stand in no photograph: they repeat what is known from the next face.",
              "The court side of the glazed hall and the ground floor of its road side are partly hidden behind trees and people in the photographs: number of doors and heights of the bars are read, their exact places guessed.",
              "What stands behind the glass of the atrium comes from one photograph at dusk (026): balconies, landings and ceiling are measured, furniture and doors are free.",
              "Roofs: outlines, heights and machines from two oblique aerial photographs of June 2024, the one from above of October 2025 and three solved photographs (+-0.4 m); the kinds of the small units, the dish, the ends of the ducts and what stands in the shade of the red walls are plausible."): b.note(t)


def build():
    b = Building("hsrb-2", "Health Sciences Research Building II", osm=["way/1268449466"], origin=ORIGIN, angle=ANGLE, datum=0, floors=[13.3, L1, L2, L3, L4, L5, L6]); b.thrift = "far"
    road_wing(b); strip_and_base(b); north_wing(b); low_north(b); court_side(b); roofs(b); atrium(b); link(b); approach(b); court(b); garden(b); terrace(b); notes(b); unseen(b)
    return b


if __name__ == "__main__": build().save(check="--check" in sys.argv)
