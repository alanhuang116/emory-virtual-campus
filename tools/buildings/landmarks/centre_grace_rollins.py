"""Grace Crum Rollins Building (Lord Aeck Sargent, 1995), Rollins School of Public Health: eight storeys of concrete floors that stand far out over the walls, held by free fins that
turn by a quarter of a circle on their way up; at its foot a podium of long stone panels in level stripes with a tall slot between every two of them.

Numbers and sources: docs/buildings/centre-grace-rollins.md. x runs along the plaza from the west corner to the south corner, y into the building towards Clifton Road; all heights are game
heights. Everything stands on one grid: XF across the plaza front, YF in the depth. Fins, window bars and the slots of the podium lie on it."""
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rsph_parts import *
from kit.mesh import MAT_NAME, Part

L, W = 51.2, 25.5                                                          # edge of the floors (lidar)
IN, EB, E0, NO = 1.35, .24, .09, 1.32                                               # from there back to the walls, to the lower and the upper edge of a floor, side of the notch at each corner
XF = [25.615 + (j - 6) * 3.73 for j in range(13)]; YF = [12.75 + (j - 2.5) * 3.80 for j in range(6)]
FL = (20.65, 24.55, 28.40, 32.22, 36.05, 39.88, 43.70, 47.50); TOP = 51.28; SOFF = 50.87                      # floors; upper edge of the roof slab, its underside at the wall
HAVE = set(MAT_NAME.values()); SOF, SOT = ("stucco_salmon", 128) if "stucco_salmon" in HAVE else ("marble_rosa", 255)   # undersides of the floors: a light salmon; the nearest material of the table is a little too pink
PAN, PT, FIN, FT, FAS, FAT, LIP, LPT = "cast_stone", 0, "cast_stone", 120, "concrete_smooth", 90, "cast_stone", 90      # wall panels, fins, weathered edges of the floors, their light lips and ends
LT, LTT, DK, GL, GU = "aluminium", 128, "metal_panel_dark", "glass_petrol", "glass_window"                            # light aluminium, dark metal; glass of the windows, of the strip above them


def face(p, pts, n, mat, **k):
    """A flat polygon that looks towards n, whatever the order of its points."""
    q = np.array(pts, float); m = np.zeros(3)
    for i in range(len(q)): m += np.cross(q[i - 1], q[i])
    p.poly([tuple(v) for v in (q if m @ np.asarray(n, float) > 0 else q[::-1])], mat, **k)


def sides(b):
    """The four sides of the tower as frames: x along the edge of the floors, y into the house, corner of the rectangle at 0. (frame, length, places of the fins)"""
    for i, (o, n, ax) in enumerate((((0, 0), L, XF), ((L, 0), W, YF), ((L, W), L, [L - v for v in XF[::-1]]), ((0, W), W, [W - v for v in YF[::-1]]))): yield i, b.at(*o, 0, rot=90 * i), n, ax


# ---------------------------------------------------------------------------------------------------------------------- tower
def fin(h, n, lod):
    """Free fin: a post of .48 m square, parallel to the wall at its head and at its foot, turned by a quarter of a circle between them; the arrises are straight, so it is slimmest half way up."""
    p = Part(); r = .24 * 2 ** .5; q = .252 * 2 ** .5; T = np.radians(45 + 90 * np.arange(4)); top = np.c_[r * np.cos(T), r * np.sin(T), np.full(4, h)]; low = np.c_[-q * np.sin(T), q * np.cos(T), np.zeros(4)]; t = np.linspace(0, 1, n + 1)[:, None]
    for k in range(4): m = (k + 1) % 4; p.grid(np.stack([low[k] + (top[k] - low[k]) * t, low[m] + (top[m] - low[m]) * t]), FIN, lod=lod)
    return p


def tower(b):
    for k, z in enumerate(FL):
        flat = k > 2; win = Glazing(1.5, 2.63, 2, 1, cap=(.06, .045), hcap=(.055, .045), mat=LT, mtint=LTT, glass=GL, depth=.07, use="office", flat=flat); cor = Glazing(.68, 2.63, 1, 1, cap=(.055, .045), hcap=(.055, .045), mat=LT, mtint=LTT, glass=GL, depth=.07, use="office", flat=flat)
        z1 = (*FL, TOP)[k + 1]; low = k == 0; head = SOFF - .01 if k == 7 else z1 - .46; path = [(27.4, IN), (L - IN, IN), (L - IN, W - IN), (33.0, W - IN)] if low else [(IN, IN), (L - IN, IN), (L - IN, W - IN), (IN, W - IN)]
        w = b.walls(path, z1 - .1, 20.2 if low else z - .05, PAN, closed=not low, name=f"storey {k + 1}", tint=PT, collide=False, shadow=False, thrift=True, lod=MID)
        for i, ((_, fr, n, ax), f) in enumerate(zip(sides(b), w)):
            o = 27.4 if low and i == 0 else IN; u0 = 33.35 - o if low and i == 0 else 0; u1 = f.L                  # behind the link nothing is seen
            mid = [(a + c) / 2 - o for a, c in zip(ax, ax[1:])]; mid = [u for u in mid if u0 < u < u1]; mid = mid[::5] if low and i == 1 else mid
            f.row(win, z + .03, mid)
            if not (low and i == 0): f.put(cor, .48, z + .03)
            if not (low and i == 2): f.put(cor, u1 - .48, z + .03)
            a, c = (u0, u1 - .14) if low and i == 0 else (.14, u1 - .02) if low and i == 2 else (.14, u1 - .14); bars = sorted([v - o for v in ax if a + .3 < v - o < c - .3] + [u for u in [(a_ + c_) / 2 - o for a_, c_ in zip(ax, ax[1:])] if a + .3 < u < c - .3])
            f.put(Glazing(c - a, head - z - 2.78, [(u - a) / (c - a) for u in bars], 1, cap=(.05, .045), hcap=(.04, .04), mat=LT, mtint=LTT, glass=GU, depth=.07, use="office", flat=flat), (a + c) / 2, z + 2.78)
            with f.on() as p: p.box(a - .1, c + .1, -.03, 0, z + 2.66, z + 2.78, LT, skip="BLR", tint=LTT, lod=FINE); p.quad((a, -.03, z + 2.65), (c, -.03, z + 2.65), (c, -.03, z + 2.79), (a, -.03, z + 2.79), LT, tint=LTT, lod=(1,))
        for i, fr, n, ax in sides(b):
            if low and i == 3 or low and i == 0: continue
            with fr as p: p.box(IN - .025, IN + .14, IN - .025, IN + .14, z, head + .02, LT, skip="BRTD", tint=LTT, lod=MID)                # metal post of the glass corner
        for l, m in ((FINE, 3 if k < 4 else 2), ((1,), 1)):
            q = fin(z1 - z - .25, m, l)
            for i, fr, n, ax in sides(b):
                if low and i == 3: continue
                with fr as p:
                    for u in ax:
                        if low and (i == 0 and u < 33 or i == 2 and u > 18.2 or i == 1 and 6 < u < 20): continue
                        p.put(q, u, .77, z, tint=FT)


def afar(b):
    """The tower for the far stage: every storey glazed in pieces of three bays (each a room with its own light), before them the pale panels between the windows and the fins as strips through all storeys."""
    ZF = (*FL, SOFF + .02); lo = FL[0] - .1
    for i, fr, n, ax in sides(b):
        e = [IN, *ax[3:-3:3], n - IN]
        with fr as p:
            for k, (z, z1) in enumerate(zip(ZF, ZF[1:])):
                for j, (a, c) in enumerate(zip(e, e[1:])):
                    with p.at(room=(k * 89 + i * 53 + j * 97 + 31) % 256, use="office", floor=z) as q: q.quad((a, IN, z), (c, IN, z), (c, IN, z1), (a, IN, z1), GL, lod=FAR)
            m = [IN - .9] + [(a + c) / 2 for a, c in zip(ax, ax[1:])] + [n - IN + .9]
            for a, c in zip(m, m[1:]): a, c = max(a + .86, IN), min(c - .86, n - IN); p.quad((a, IN - .16, lo), (c, IN - .16, lo), (c, IN - .16, TOP - .4), (a, IN - .16, TOP - .4), PAN, tint=PT, lod=FAR)
            for u in ax: p.quad((u - .29, .86, lo), (u, .47, lo), (u, .47, TOP - .4), (u - .29, .86, TOP - .4), FIN, tint=FT, lod=FAR); p.quad((u, .47, lo), (u + .29, .86, lo), (u + .29, .86, TOP - .4), (u, .47, TOP - .4), FIN, tint=FT, lod=FAR)


def slabs(b):
    """Edges of the floors: a leaning concrete face gone dark with the weather between two light lips, a salmon underside that falls to the wall, a notch at every corner whose cheeks are
    salmon behind a light end of concrete, under a light kerb."""
    for k, z in enumerate((*FL[1:], TOP)):
        roof = k == 7; lo = SOFF - TOP if roof else -.46; face_t, lip_t = (170, 130) if roof else (FAT, LPT)      # underside at the wall; the edge of the roof has stayed paler than the floors
        for i, fr, n, ax in sides(b):
            with fr as p:
                q = lambda y0, z0, y1, z1, m, t, lod: p.quad((NO, y0, z + z0), (n - NO, y0, z + z0), (n - NO, y1, z + z1), (NO, y1, z + z1), m, tint=t, lod=lod)
                q(IN + .01, lo, .53, -.25, SOF, SOT, MID); q(.53, -.25, EB, -.21, SOF, SOT, MID); q(EB, -.21, .222, -.165, LIP, lip_t, FINE); q(.222, -.165, .11, -.028, FAS, face_t, FINE); q(.11, -.028, E0, 0, LIP, lip_t, FINE); q(E0, 0, IN + .02, 0, FAS, 80 if roof else 50, MID)
                q(EB, -.21, E0, 0, FAS, min(255, face_t + 60), COARSE); q(IN, lo + .04, EB, -.21, SOF, SOT, FAR); q(E0, 0, IN, 0, FAS, 80 if roof else 50, FAR); end = [(EB, z - .21), (.53, z - .25), (IN + .01, z + lo), (IN + .01, z), (E0, z)]
                for a, c in zip(ax, ax[1:]): u = (a + c) / 2 + .1 * ((k * 5 + int(a)) % 3 - 1); p.quad((u - .011, .216, z - .166), (u + .011, .216, z - .166), (u + .011, .104, z - .028), (u - .011, .104, z - .028), LIP, tint=200, lod=FINE)      # joint of the edge pieces
                for x, s in ((NO, -1), (n - NO, 1)):
                    face(p, [(x, a, c) for a, c in end], (s, 0, 0), SOF, tint=SOT, lod=MID)
                    face(p, [(x + s * .006, a, z + c) for a, c in ((E0, 0), (EB, -.21), (.40, -.23), (.34, 0))], (s, 0, 0), LIP, tint=LPT, lod=FINE); p.box(min(x + s * .05, x - s * .06), max(x + s * .05, x - s * .06), .1, IN, z - .10, z + .012, LIP, skip="B", tint=30, lod=FINE, bevel=0)


SCREEN = [(14, 11.5), (14.9, 9.2), (17.5, 7.2), (20.5, 5.3), (24, 4.4), (27, 4.1), (30, 4.0), (33, 4.1), (35.5, 4.8), (37, 5.6), (38.3, 6.8), (39.5, 8.2), (40.3, 9.8), (40.7, 11.5), (40.7, 13.5), (40.2, 15.2), (39.2, 17), (37.8, 18.7), (35.7, 20.2), (33.3, 20.8), (30, 21.1), (27, 21), (24, 20.6), (21.5, 20), (19, 18.8), (17, 17.8), (15.8, 16.5), (14.7, 15), (14, 13.3)]


RZ, GRAVEL = 51.23, ("asphalt", 165)                               # the flat roof (lidar) and its small grey stones, as pale as in the aerials
HOUSE = [(25.45, 8.0), (37.45, 8.0), (37.45, 15.3), (34.25, 15.3), (34.25, 17.85), (25.45, 17.85)]   # edge of the roof of the machine house (lidar and aerial of 2025, both within .2 m)

STRUTS = (6, 3.25), (9, 3.25), (13, 2.1), (18, 2.6), (22, 2.9), (25, 2.9), (29, 3.25), (33, 3.25), (37, 3.25), (43, 3.25), (46, 3.25)   # raking struts of the screen: place along it (of 48), run; clear of the machines


def oval(n):
    """Line of the ribbed screen round the machines, counter-clockwise: n points at even distances and the normals there, which point outwards."""
    from scipy.interpolate import CubicSpline
    S = np.array([(x, 1.03 * y + .01) for x, y in SCREEN]); S = np.vstack([S, S[:1]]); d = np.r_[0, np.cumsum(np.hypot(*np.diff(S, axis=0).T))]; f = CubicSpline(d, S, bc_type="periodic"); t = np.linspace(0, d[-1], 2001); Q = f(t); k = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]
    u = np.interp(np.arange(n) / n * k[-1], k, t); P, T = f(u), f(u, 1); T /= np.linalg.norm(T, axis=1)[:, None]; return P, np.c_[T[:, 1], -T[:, 0]]


def screen(b):
    """Oval screen of white metal round the machines, open at the top: 240 upright ribs a foot apart, a flat ring on their heads that they bend in to, dark gaps under it, on a frame of posts, four rails and
    raking struts, more than half a metre clear of the roof. Place and height from three photographs with solved cameras (rsph2/001, 002, rsph/047), rails and struts from the lidar, the ring from the aerial of 2025."""
    def strips(n, rows, mat, tint, lod, inside=False, ribs=0):
        P, N = oval(n); at = lambda i, r, z: (*(P[i % n] - N[i % n] * r), RZ + z)
        for i in range(n):
            for ((r0, z0), (r1, z1)), t in zip(zip(rows, rows[1:]), np.broadcast_to(tint, len(rows) - 1)):
                V = [at(i, r0, z0), at(i + 1, r0, z0), at(i + 1, r1, z1), at(i, r1, z1)]; c = [(.2 * ribs * i + .1, z0), (.2 * ribs * (i + 1) + .1, z0), (.2 * ribs * (i + 1) + .1, z1), (.2 * ribs * i + .1, z1)]
                b.quad(*(V[::-1] if inside else V), mat, uv=(c[::-1] if inside else c) if ribs else None, tint=int(t), lod=lod)
    H = 5.75; strips(48, [(0, .55), (0, 3.70), (0, 4.70), (.08, 5.10), (.33, H - .03)], "metal_ribbed", (235, 150, 150, 170), FINE, ribs=5); strips(24, [(0, .55), (0, 3.70), (.03, 4.90), (.33, H - .03)], "metal_ribbed", (225, 130, 90), (1,), ribs=10); strips(16, [(0, .5), (0, 4.9), (.33, H)], "metal_panel_light", (190, 90), FAR)
    for n, lod in ((48, FINE), (24, (1,)), (16, FAR)): strips(n, [(.33, H), (.90, H)], "paint_white", 150, lod)
    P, N = oval(48)
    for i in range(48):                                                       # the gaps, dark under the ring
        for f in (.1, .3, .5, .7, .9):
            c, m = P[i] + (P[(i + 1) % 48] - P[i]) * f, N[i] + (N[(i + 1) % 48] - N[i]) * f; t = np.array([-m[1], m[0]]) * .062
            for (r0, z0), (r1, z1), g in (((.09, 5.12), (.32, H - .04), 30),): b.quad((*(c - t + m * (.012 - r0)), RZ + z0), (*(c + t + m * (.012 - r0)), RZ + z0), (*(c + t + m * (.012 - r1)), RZ + z1), (*(c - t + m * (.012 - r1)), RZ + z1), "metal_panel_dark", tint=g, lod=FINE)
    # its back: the ribs from behind, the inner lip of the ring, rails, posts, struts down to the roof
    strips(48, [(.10, .55), (.10, 5.45)], "metal_ribbed", 60, FINE, inside=True, ribs=5); strips(24, [(.10, .55), (.10, 5.5)], "metal_ribbed", 60, (1,), inside=True, ribs=10); strips(16, [(.10, .55), (.10, 5.6)], "metal_panel_light", 20, FAR, inside=True)
    strips(48, [(.90, H - .16), (.90, H)], "paint_white", 150, FINE, inside=True); strips(48, [(.10, .55), (0, .55)], "paint_grey", 60, FINE, inside=True)
    for z in (.65, 2.10, 3.65, 5.10): strips(32, [(.36, z - .10), (.10, z + .06)] if z < 5 else [(.60, z - .06), (.10, z + .06)], "galvanized", 128, FINE, inside=True)
    strips(24, [(.36, 3.55), (.10, 3.71)], "galvanized", 128, (1,), inside=True)
    for i in range(0, 48, 2):
        with b.at(*P[i], RZ, rot=float(np.degrees(np.arctan2(N[i][1], N[i][0]))) + 90) as p: p.box(-.06, .06, .12, .30, 0, H - .1, "galvanized", skip="FBTD", lod=FINE); p.quad((.06, .30, 0), (-.06, .30, 0), (-.06, .30, H - .1), (.06, .30, H - .1), "galvanized", lod=FINE)
    for i, r in STRUTS: a, c = P[i] - N[i] * .30, P[i] - N[i] * r; b.pipe([(*a, RZ + 3.62), (*c, RZ + .06)], .075, "galvanized", n=(4, 3, 0), caps=False, lod=MID)
    # flat white kerb along its foot on the inside
    strips(48, [(.40, .02), (.40, .20), (.74, .20)], "roof_membrane", 200, FINE); strips(48, [(.74, .02), (.74, .20)], "roof_membrane", 110, FINE, inside=True); strips(24, [(.40, .20), (.74, .20)], "roof_membrane", 200, (1,))
    P, N = oval(28); V, F_ = [], []
    for i in range(28): j = (i + 1) % 28; k = len(V); V += [(*P[i], RZ + .55), (*P[j], RZ + .55), (*(P[j] - N[j] * .2), RZ + H), (*(P[i] - N[i] * .2), RZ + H)]; F_ += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
    b.shadow(np.array(V), np.array(F_))


def roof(b):
    m, t = GRAVEL; r = [(1.33, 1.33), (L - 1.33, 1.33), (L - 1.33, W - 1.33), (1.33, W - 1.33)]
    b.sweep(r, Profile(0, 51.0).to(0, 51.64).to(.03, 51.64).to(.03, 51.72).to(-.45, 51.72).to(-.45, 51.2), "concrete_smooth", closed=True, tint=30, lod=ALL, tol=(0, .04, .2)); lid(b, [(1.6, 1.6), (L - 1.6, 1.6), (L - 1.6, W - 1.6), (1.6, W - 1.6)], RZ, m, tint=t)
    screen(b)
    # machine house in the middle: pale plaster, a deep band at its head that stands out over the walls, white coping on five sides, on the sixth the roof runs out over a low edge (lidar: roof 56.26, coping 56.68)
    q = offset_ring(HOUSE, -.32); b.walls(q, 56.2, 51.2, "paint_ivory", name="machine house", tint=150, collide=False, shadow=False, lod=MID); b.walls(HOUSE, 56.68, 51.2, "paint_ivory", name="machine house from afar", tint=150, collide=False, shadow=False, lod=FAR); lid(b, offset_ring(HOUSE, -.1), 56.26, m, tint=t + 80); b.shadow(*prism_mesh(HOUSE, 51.2, 56.6))
    e = HOUSE[2:] + HOUSE[:2]; b.sweep(e, Profile(-.34, 56.10).to(0, 56.10).to(0, 56.60).to(.03, 56.60).to(.03, 56.68).to(-.50, 56.68).to(-.50, 56.24), "paint_white", tint=170, lod=MID, caps=True, tol=(0, .04, .2)); b.sweep([HOUSE[1], HOUSE[2]], Profile(-.34, 56.02).to(0, 56.02).to(.04, 56.30).to(-.30, 56.30).to(-.30, 56.24), "paint_white", tint=150, lod=MID, caps=True, tol=(0, .04, .2))
    b.shadow(*prism_mesh([(.4, .4), (L - .4, .4), (L - .4, W - .4), (.4, W - .4)], 23.9, 51.3))


# ---------------------------------------------------------------------------------------------------------------------- podium
COP, GRAN, GRA2, VEIN, BEI, ROU, WARM, NAME, BASE, STR = ("cast_stone_rose", 0), ("granite", 20), ("granite", 190), ("marble_cloud", 170), ("concrete_beige", 90), ("concrete_beige", 10), ("cast_stone", 0), ("granite", 70), ("cast_stone", 90), ("cast_stone", 110)
ROWS = [   # courses of the striped walls from top to bottom: foot, head, (material, tint), how far they stand proud
    (23.84, 24.23, GRA2, 0), (23.68, 23.84, VEIN, .004), (23.30, 23.68, BEI, 0), (23.08, 23.30, ROU, 0), (22.68, 23.08, WARM, 0), (22.05, 22.665, BEI, 0), (21.88, 22.035, VEIN, .004), (21.30, 21.88, GRA2, 0), (21.14, 21.30, WARM, .035), (20.54, 21.14, BEI, 0),
    (20.34, 20.45, STR, .03), (20.10, 20.34, WARM, 0), (19.97, 20.10, ROU, 0), (19.20, 19.97, ("concrete_beige", 0), 0), (18.77, 19.185, BEI, 0), (17.97, 18.755, GRAN, 0), (17.86, 17.97, ("cast_stone_rose", 80), .035), (17.56, 17.84, WARM, 0), (16.85, 17.56, NAME, 0),
    (16.66, 16.835, VEIN, .003), (16.17, 16.66, ("cast_stone", 40), 0), (16.0, 16.155, ("cast_stone", 200), 0), (15.42, 15.985, ("concrete_beige", 110), 0), (10, 15.40, BASE, 0)]
MIDS = [(23.68, 24.36, GRA2, 0), (22.68, 23.68, BEI, 0), (21.88, 22.68, WARM, 0), (21.30, 21.88, GRA2, 0), (20.34, 21.30, BEI, 0), (19.20, 20.34, ("concrete_beige", 0), 0), (18.76, 19.20, BEI, 0), (17.97, 18.76, GRAN, 0), (17.56, 17.97, WARM, 0), (16.84, 17.56, NAME, 0), (16.0, 16.84, ("cast_stone", 60), 0), (10, 16.0, ("concrete_beige", 130), 0)]   # the same from 60 m
FARS = [(23.3, 24.36, GRA2, 0), (20.34, 23.3, BEI, 0), (10, 20.34, WARM, 0)]
COPE = Profile(0, -.13).to(.05, -.13).to(.05, 0).to(-.55, 0).to(-.55, -.24)


def stack(p, u0, u1, foot, top, rows, lod, m0=.0, m1=.0, uv=0.0, dark=True):
    """One panel of the striped wall between two positions: every course is a face of its own with a dark joint where two of them leave a gap, strings stand proud. m0, m1: how much longer
    a course gets at each end for every metre that it stands proud (corners)."""
    if dark: p.quad((u0, .014, foot), (u1, .014, foot), (u1, .014, top), (u0, .014, top), "paint_grey", tint=40, lod=lod)
    for a, c, (m, t), o in rows:
        a, c = max(a, foot), min(c, top)
        if c - a < .02: continue
        x0, x1 = u0 - o * m0, u1 + o * m1; k = [(x0 + uv, a), (x1 + uv, a), (x1 + uv, c), (x0 + uv, c)] if m != "concrete_stained" else [(q * .42, v * .42) for q, v in ((x0 + uv, a - c), (x1 + uv, a - c), (x1 + uv, 0), (x0 + uv, 0))]      # rain has washed the edge above into the course: wide streaks
        p.quad((x0, -o, a), (x1, -o, a), (x1, -o, c), (x0, -o, c), m, uv=k, tint=t, lod=lod)
        if o > .02: p.quad((x0, -o, c), (x1, -o, c), (x1, .014, c), (x0, .014, c), m, tint=t, lod=lod); p.quad((x0, .014, a), (x1, .014, a), (x1, -o, a), (x0, -o, a), m, tint=t, lod=lod)


def turn(a, c, e):
    """tan of half the turn of a path at c (left turns count positive)."""
    u, v = unit(np.subtract(c, a)), unit(np.subtract(e, c)); return float(np.tan(np.arctan2(u[0] * v[1] - u[1] * v[0], u @ v) / 2))


def flood(p, u, z, light=False):
    """Round black floodlight under the coping."""
    p.disc(u, 0, z, .125, .19, "paint_black", n=8, lod=FINE); p.disc(u, -.19, z, .085, .006, "lamp_glow", n=8, lod=FINE)
    if light: p.mark("light", u, -.35, z - .15, light="spot")


def striped(b, path, top, *, cuts=((), ()), foot=None, rows=ROWS, mids=MIDS, fars=FARS, ends=(0, 0), glass=None, sill=None, deep=.55, wide=.44, lamps=(), cope=True, name="", collide=True):
    """Striped wall along a line (its outside on the right) with slots on the grid. top: height, one for each side; foot: the same (None = below the ground); cuts: grid lines that cut it as x and as y;
    glass: (foot, head) of the glass strip in the slots, default: whole height; sill: a light sill piece under it with this foot, wall below; lamps: numbers of the panels with a floodlight."""
    P = [np.array(q, float) for q in path]; n = len(P) - 1; T = np.broadcast_to(top, n); g = [float(np.min([b.ground(*(P[i] + (P[i + 1] - P[i]) * s)) for s in (0, .5, 1)])) - .5 for i in range(n)]; Z = [g[i] if foot is None or np.broadcast_to(foot, n)[i] is None else float(np.broadcast_to(foot, n)[i]) for i in range(n)]
    tn = [ends[0]] + [turn(P[i - 1], P[i], P[i + 1]) for i in range(1, n)] + [ends[1]]; k = 0; runs = [[]]
    for i in range(n):
        a, c = P[i], P[i + 1]; d = c - a; Lh = float(np.hypot(*d)); e = d / Lh; rot = float(np.degrees(np.arctan2(d[1], d[0]))); inn = np.array([-e[1], e[0]])
        us = sorted({(v - a[q]) / e[q] for q in (0, 1) for v in cuts[q] if abs(e[q]) > .3 and .3 < (v - a[q]) / e[q] < Lh - .3}); h = [wide / 2 / max(abs(e[0]), abs(e[1]))] * len(us); cur = 0.0; dirc = np.array([0, np.sign(inn[1])]) if abs(inn[1]) > abs(inn[0]) else np.array([np.sign(inn[0]), 0])
        with b.at(*a, 0, rot=rot) as p:
            def piece(x0, x1, m0, m1):
                nonlocal k
                stack(p, x0, x1, Z[i], T[i], rows, FINE, m0, m1, uv=k * 7.3)
                if k in lamps: flood(p, (x0 + x1) / 2, T[i] - (.42 if T[i] > 21 else .30), True)
                runs[-1] += [tuple(a + e * x0), tuple(a + e * x1)]; k += 1
            for u, w_ in zip(us, h): piece(cur, u - w_, tn[i] if cur == 0 else 0, 0); runs.append([]); cur = u + w_
            piece(cur, Lh, tn[i] if cur == 0 else 0, tn[i + 1])
            stack(p, 0, Lh, Z[i], T[i], mids, (1,), dark=False); stack(p, 0, Lh, Z[i], T[i], fars, FAR, dark=False)
            for u, w_ in zip(us, h):
                z0, z1 = glass or (Z[i], T[i] - .7); p.quad((u - w_, -.02, z0), (u + w_, -.02, z0), (u + w_, -.02, T[i]), (u - w_, -.02, T[i]), DK, tint=60, lod=(1,))
                if sill: p.quad((u - w_, -.024, Z[i]), (u + w_, -.024, Z[i]), (u + w_, -.024, sill), (u - w_, -.024, sill), "cast_stone", tint=60, lod=(1,))
            if collide and (Z[i] < 19 or 19.9 < Z[i] < 21): p.collide_quad((0, 0, Z[i]), (Lh, 0, Z[i]), (Lh, 0, T[i]), (0, 0, T[i]))
        for u, w_ in zip(us, h):                                               # the slot: two cheeks in the same stripes, a strip of dark glass at its back
            q0, q1 = a + e * (u - w_), a + e * (u + w_); z0, z1 = glass or (Z[i], T[i] - .7); s = float(abs(dirc @ inn)); dp = dirc * deep
            for o, t in ((q0, dp), (q1 + dp, -dp)):
                with b.at(*o, 0, rot=float(np.degrees(np.arctan2(t[1], t[0])))) as p: stack(p, 0, deep, sill or Z[i], T[i], mids, FINE, uv=k * 3.1, dark=False)
            m = float(np.hypot(*(q1 - q0))); o = q0 + dp
            with b.at(*o, 0, rot=rot, room=40 + k, use="lobby", floor=z0) as p:
                zz = [z0] + [v for v in (16.2, 18.1, 19.97, 21.9) if z0 + .6 < v < z1 - .6] + [z1]; zb, o_ = (z0 - .05, 0) if sill else (Z[i], .04); p.quad((-o_, .02, zb), (m + o_, .02, zb), (m + o_, .02, T[i]), (-o_, .02, T[i]), DK, lod=FINE); p.panes([.03, m - .03], zz, 0, "glass_window", lod=FINE)
                for v in zz[1:-1]: p.quad((0, -.03, v - .03), (m, -.03, v - .03), (m, -.03, v + .03), (0, -.03, v + .03), DK, lod=FINE)
                p.box(0, m, -.10, .02, z1, z1 + .07, "cast_stone", skip="BLR", tint=150, lod=FINE, bevel=0)
            if sill: c0, c1, c2, c3 = q0 + dirc * .08, q1 + dirc * .08, q1 + dp, q0 + dp; b.quad((*c0, sill), (*c1, sill), (*c1, z0), (*c0, z0), "cast_stone", tint=90, lod=FINE); b.quad((*c0, z0), (*c1, z0), (*c2, z0), (*c3, z0), "cast_stone", tint=60, lod=FINE)
            if sill:
                with b.at(*q0, 0, rot=rot) as p: stack(p, 0, float(np.hypot(*(q1 - q0))), Z[i], sill, rows, FINE, uv=k); p.quad((0, 0, sill), (m, 0, sill), (m, deep, sill), (0, deep, sill), "cast_stone", tint=60, lod=FINE)
    if cope:
        for r in runs:
            q = [r[0]] + [v for v, u in zip(r[1:], r) if np.hypot(v[0] - u[0], v[1] - u[1]) > .02]; z = [float(T[min(max(int(np.argmin([abs(np.cross(P[j + 1] - P[j], np.subtract(m, P[j]))) / np.hypot(*(P[j + 1] - P[j])) + (0 if -.01 <= np.dot(P[j + 1] - P[j], np.subtract(m, P[j])) <= np.dot(P[j + 1] - P[j], P[j + 1] - P[j]) + .01 else 9) for j in range(n)])), 0), n - 1)]) for m in [((u[0] + v[0]) / 2, (u[1] + v[1]) / 2) for u, v in zip(q, q[1:])]]
            j = 0
            while j < len(z):                                                   # one coping as far as the height stays the same
                m = j
                while m + 1 < len(z) and z[m + 1] == z[j]: m += 1
                b.sweep(q[j:m + 2], COPE, COP[0], z=z[j], tint=COP[1], lod=FINE, tol=(0, .05, .2)); j = m + 1
        for i in range(n): b.sweep([tuple(P[i]), tuple(P[i + 1])], Profile(0, -.1).to(.05, 0).to(-.55, 0).to(-.55, -.24), COP[0], z=float(T[i]), tint=COP[1], lod=(1,), caps=False)
    if name: b.shadow_name = name


W0, K, Q1, Q2, Q3 = (-4.805, 1.22), (-3.65, -6.95), (12.49, -4.40), (16.2, -3.77), (27.4, -5.85); S3, S4 = (27.30, -11.35), (28.60, -2.0); on = lambda a, c, x: (x, a[1] + (c[1] - a[1]) * (x - a[0]) / (c[0] - a[0]))
CAFE = on(K, Q1, 2.0)
NE = [(23.4, 32.72), (23.4, 31.07), (20.29, 30.9), (18.28, 31.25), (12.43, 29.97), (9.88, 30.9), (4.95, 31.8), (4.95, 30.5), (-7.9, 28.7)]
STEP = [(27.59, 27.4), (15.2, 30.58)]                                         # north-east of this line the roof and its coping lie half a metre lower (lidar)
NW = [(-7.9, 28.7), (-4.95, 12.8), (-5.85, 1.3), (-4.85, 1.22)]
SP = [(31.5, -1.98), (31.75, -8.55), (42.45, -3.55), (54.35, -5.65), (57.35, 9.57), (57.1, 11.5)]


def podium(b):
    X, Y = XF, YF; T0, T1, T2 = 24.36, 23.75, 20.46
    striped(b, [(26.9, 33.0), (26.68, 33.27), *NE[:4], STEP[1]], T1, foot=[19.7] * 2 + [20.6] * 4, lamps=(1, 5), name="podium, road side, low part")
    striped(b, [STEP[1], *NE[4:]], T0, cuts=(X[2:4], ()), foot=[20.6] * 2 + [None] * 3, glass=(21.3, 23.57), lamps=(1,), name="podium, road side")
    striped(b, NW, T0, cuts=((), Y), glass=(19.4, 23.57), sill=18.7, lamps=(1, 3, 5), name="podium, west side")
    striped(b, [W0, K, CAFE], T0, foot=22.1, lamps=(1,), ends=(0, 0), name="podium over the cafe", collide=False)
    striped(b, [CAFE, on(K, Q1, 3.0)], T0, foot=19.1, cope=True, name="podium beside the cafe", collide=False)
    striped(b, [on(K, Q1, 3.0), Q1, Q2], T0, cuts=(X[:4], ()), foot=None, glass=(15.32, 23.57), sill=15.22, lamps=(1, 2, 3), name="podium, plaza side")
    striped(b, [Q2, Q3, (27.9, -1.2)], T1, cuts=(X[4:7], ()), foot=20.3, glass=(20.4, 23.0), lamps=(0, 1, 2), name="podium, set back over the lower wall", collide=False)
    striped(b, [Q1, S3, S4], T2, cuts=(X[3:7], ()), glass=(15.32, 19.9), sill=15.22, lamps=(1, 2, 3), name="lower wall of the plaza")
    striped(b, SP, T2, cuts=(X[8:13], Y[:2]), glass=(15.32, 19.9), sill=15.22, lamps=(1, 2, 3, 4), name="south podium")
    striped(b, [(55.0, 30.9), (42.4, 28.55), (31.07, 31.09)], T2, foot=None, name="south podium, road side")
    q = [SP[-1], (55.02, 22.72), (55.0, 30.9)]; b.walls(q, T2 - .05, None, "concrete_beige", closed=False, name="south podium, side of the link", tint=70, shadow=False); b.sweep(q, Profile(0, -.1).to(.05, 0).to(-.55, 0).to(-.55, -.24), COP[0], z=T2, tint=COP[1], lod=MID)
    striped(b, [(31.9, -1.1), (35.0, -1.1), (35.0, 1.36)], T0, foot=20.3, lamps=(), name="striped block beside the link", collide=False); lid(b, [(31.8, -.6), (34.5, -.6), (34.5, 1.36), (31.8, 1.36)], 24.2, "roof_gravel", tint=225)
    b.walls([CAFE, on(K, Q1, 3.01)], 19.1, 14.6, "cast_stone", closed=False, name="plain pier beside the terrace door", tint=170, shadow=False)
    # roofs behind the copings
    m, t = "roof_gravel", 225; up = [on(K, Q1, 1.0), Q1, Q2, (27.0, -1.55), (27.0, 24.9), (34.8, 24.9), (34.8, 26.6), (27.6, 26.6), *STEP, *NE[4:], *NW[1:3], (-4.8, 1.2), (-4.32, -2.21), K]; lid(b, simple(up, .01), 24.17, m, tint=t); lid(b, [Q2, Q3, (27.9, -1.55)], 23.65, m, tint=t)
    lid(b, [*STEP, NE[3], NE[2], NE[1], NE[0], (26.68, 33.27), (26.9, 33.0)], 23.65, m, tint=t); b.quad(*[(*q, z) for q, z in zip((STEP[0], STEP[1], STEP[1], STEP[0]), (23.6, 23.6, 24.25, 24.25))], "cast_stone", tint=60); b.sweep(STEP, COPE, COP[0], z=24.27, tint=COP[1], lod=MID)
    lid(b, [Q1, S3, on(S3, S4, 27.9), Q2], 20.35, m, tint=t); lid(b, [*SP, (55.02, 22.72), (55.0, 30.9), (42.4, 28.55), (34.6, 30.3), (34.6, 12), (31.5, 12)], 20.35, m, tint=t)
    [b.collide(*prism_mesh(ccw(r), 19.9, 20.35)) for r in ([Q1, S3, on(S3, S4, 27.9), Q2], [*SP, (55.02, 22.72), (55.0, 30.9), (42.4, 28.55), (34.6, 30.3), (34.6, 12), (31.5, 12)])]
    b.shadow(*prism_mesh(ccw(simple([(-4.0, -5.9), Q1, Q2, (27, -5), (27, 28), *NE[2:], *NW[1:3]], .6)), 13.4, 24.2)); b.shadow(*prism_mesh([Q1, S3, S4], 14.0, 20.4)); b.shadow(*prism_mesh(ccw(simple([*SP, (54, 30.5), (42.4, 28.4), (31.3, 30)], .6)), 13.6, 20.4))


# ---------------------------------------------------------------------------------------------------------------------- cafe
MET, MTT, BAR, BARS = "stucco_smooth", 50, "aluminium", (15.95, 17.97, 18.43, 19.02, 20.30, 20.97)                                           # light sheet metal, its tint; bars of all its windows stand at the same heights
at_wall = lambda a, c, u, o=0.0: (lambda e: (a[0] + e[0] * u + e[1] * o, a[1] + e[1] * u - e[0] * o))(unit(np.subtract(c, a)))   # point u metres along the wall a-c, o in front of it


def lights(w, foot, head, cols, *, glass="glass_window", **k):
    """Window of the cafe between two heights: bars at the common heights."""
    k = {**dict(cap=(.065, .06), hcap=(.05, .05), mat=BAR, depth=.20, use="lobby"), **k}; return Glazing(w, head - foot, cols, [(z - foot) / (head - foot) for z in BARS if foot + .15 < z < head - .15], glass=glass, **k)


def slot(w, foot, head, **k):
    """Dark upright gap beside a pier with two light bars in it."""
    return Glazing(w, head - foot, [.36, .68], 1, cap=(.035, .10), hcap=(.03, .02), mat=BAR, depth=.24, panels={(i, 0): DK for i in range(3)}, stint=0, use="lobby", **k)


def cafe(b):
    """West end of the ground floor under the striped wall: sheet metal, two tall windows, a window that stands out over the doors, a thin roof plate round the corner (photographs rsph/002, rsph2/005, 006, 007)."""
    HD = 21.9; C1 = at_wall(K, Q1, 5.72); w = b.walls([W0, K, C1], 22.12, 14.6, MET, closed=False, name="cafe", tint=MTT, shadow=False); f, g = w[0], w[1]; k = 3.464
    f.put(lights(2.77, 15.65, HD, [.465, .535], bare=(1,)), k + 2.335, 15.65); f.put(slot(.28, 15.65, HD, bare=(3,)), k + 3.86, 15.65)
    g.put(slot(.26, 15.55, HD, bare=(1,)), 1.19, 15.55); g.put(lights(2.40, 15.55, HD, [.46, .54], bare=(3,)), 2.52, 15.55)
    leaf = Leaf("g", (), stile=.10, kick=.32, handle="long"); zs = 15.08; h = HD - zs; rows = [(v - zs) / h for v in (17.60, *BARS[1:])]
    g.put(Glazing(.94, h, [.055, .945], rows, cap=(.05, .06), hcap=(.05, .05), mat=BAR, glass="glass_window", depth=.20, use="lobby", doors={1: leaf}), 4.89, zs); g.put(slot(.12, zs, HD, bare=(1,)), 4.36, zs)
    joints(f, level=[(z, a, c) for z in (18.43, 20.97) for a, c in ((k + .05, k + .95), (k + 4.0, f.L))]); joints(g, level=[(z, a, c) for z in (18.43, 20.97) for a, c in ((0, 1.06), (3.72, 4.30), (5.36, 5.72))])
    with f.on(k + 2.38, 15.65) as p: p.box(-1.62, 1.62, -.14, 0, -.17, 0, "limestone_plain", skip="B")
    with g.on(2.39, 15.55) as p: p.box(-1.38, 1.38, -.12, 0, -.15, 0, "limestone_plain", skip="B")
    with g.on(5.57, 18.95) as p: p.box(-.15, .15, -.62, 0, 0, 3.02, MET, skip="B", tint=MTT, lod=MID)                                          # blade that ends the roof plate
    # thin roof plate in front of the walls and round the corner
    o0, o1 = .55, .64; A, B = at_wall(W0, K, .10, o0), at_wall(W0, K, 1, o0); C, D = at_wall(K, Q1, 0, o1), at_wall(K, Q1, 5.42, o1); m = np.linalg.solve(np.c_[np.subtract(B, A), np.subtract(C, D)], np.subtract(C, A)); Z = tuple(np.add(A, np.subtract(B, A) * m[0])); R = [at_wall(W0, K, .10), A, Z, D, at_wall(K, Q1, 5.42), K]
    b.extrude(ccw(R), 21.93, 22.07, MET, bottom=True, tint=MTT + 30, bevel=0)
    # window that stands out over the doors
    with b.at(*W0, 0, rot=f.rot) as p:
        u0, u1, y0, z0 = .70, 3.42, -.50, 18.08; G = "glass_window"
        p.box(u0, u0 + .22, y0, 0, z0, 21.95, MET, skip="BT", tint=MTT, lod=ALL); p.box(u0 + .22, u1, y0, 0, z0, 18.55, MET, skip="BL", tint=MTT, lod=ALL); p.quad((u1 - .24, y0 + .12, 18.55), (u1, y0 + .12, 18.55), (u1, y0 + .12, 21.95), (u1 - .24, y0 + .12, 21.95), DK, lod=FINE)
        p.box(u1 - .13, u1 - .09, y0 + .02, y0 + .12, 18.55, 21.95, BAR, skip="BTD", lod=FINE, bevel=0); p.quad((u1, y0 + .12, 18.55), (u1, 0, 18.55), (u1, 0, 21.95), (u1, y0 + .12, 21.95), MET, tint=MTT, lod=MID)
        X = [u0 + .22, (u0 + u1 - .02) / 2, u1 - .24]; Zs = [18.55, 19.02, 20.30, 20.97, 21.95]
        with p.at(room=33, use="lobby", floor=15.3) as q: q.panes(X, Zs, y0 + .07, G, lod=FINE); q.quad((X[0], y0 + .02, 18.55), (u1, y0 + .02, 18.55), (u1, y0 + .02, 21.95), (X[0], y0 + .02, 21.95), G, lod=COARSE)
        for x in X: p.box(x - .03, x + .03, y0 + .01, y0 + .07, 18.55, 21.95, BAR, skip="BTD", lod=FINE, bevel=0)
        for z in Zs[:-1]: p.box(X[0], X[2], y0 + .02, y0 + .07, z - .025, z + .025, BAR, skip="BLR", lod=FINE, bevel=0)
    # the doors stand in a shallow box under a flat canopy
    v = b.walls([at_wall(W0, K, 1.07, .02), at_wall(W0, K, 1.07, 1.32), at_wall(W0, K, 2.99, 1.32), at_wall(W0, K, 2.99, .02)], 17.99, 14.6, MET, closed=False, name="doors of the cafe", tint=MTT, shadow=False); zs = 15.30
    leaf = lambda hand: Leaf("g", (), stile=.12, kick=.45, handle="long", hand=hand); v[1].put(Glazing(1.60, 2.56, [.04, .5, .96], 1, cap=(.05, .045), mat=MET, mtint=MTT, glass="glass_window", depth=.08, use="lobby", doors={1: leaf("left"), 2: leaf("right")}), .96, zs)
    for q, u in ((v[0], .32), (v[2], .98)): q.put(Glazing(.50, 2.45, [.22, .48, .74], 1, cap=(.035, .05), mat=BAR, glass="glass_window", depth=.08, use="lobby"), u, zs + .10)
    b.extrude(ccw([at_wall(W0, K, u, o) for u, o in ((1.02, 0), (1.02, 1.68), (3.04, 1.68), (3.04, 0))]), 17.97, 18.19, MET, bottom=True, tint=MTT + 40, bevel=0)
    x, y = at_wall(W0, K, 2.03, 1.32); landing(b, x, y, f.rot, 2.3, zs - .005, "walk_concrete", tint=4); x, y = at_wall(K, Q1, 4.89); landing(b, x, y, g.rot, 1.5, 15.075, "walk_concrete", tint=4)
    # low planter of split granite with a clipped evergreen hedge, along the west window and round the corner as far as the terrace door
    P = [at_wall(W0, K, 3.95, .85), at_wall(W0, K, 3.95 + 5.35, .85), at_wall(K, Q1, -.65, 1.12), at_wall(K, Q1, 3.55, 1.12)]; P = [P[0], tuple(np.add(P[0], np.subtract(P[1], P[0]) * ((lambda a, c, d, e: np.linalg.solve(np.c_[np.subtract(c, a), np.subtract(d, e)], np.subtract(d, a))[0])(P[0], P[1], P[2], P[3])))), P[3]]
    bed(b, [at_wall(W0, K, 3.95), *P, at_wall(K, Q1, 3.55)], 15.52, hedge_h=.78, seed=5)


# ---------------------------------------------------------------------------------------------------------------------- the way in under the link, the garden wall
TP, TT = "metal_pewter", 240                                                                                                                # metal of the bridge and the link (centre_claudia_rollins.py)


def inscription(p, u):
    """The two lines of the name that are cut into the granite course and into the light course below it."""
    words(p, "Grace Crum Rollins Building", .19, "sign_dark", x=u, z=17.03, y=-.006, width=2.9); words(p, "ROLLINS SCHOOL OF PUBLIC HEALTH", .10, "metal_taupe", x=u, z=16.44, y=-.006, width=2.1)


def underpass(b):
    """Front doors on the plaza: they stand back under the link, between the end wall of the lower tier, which carries the name and a big round lamp, and the end of the south podium."""
    y, z, top = -5.1, 15.08, 19.37; a, c = on((S3[1], S3[0]), (S4[1], S4[0]), y)[1], on((SP[1][1], SP[1][0]), (SP[0][1], SP[0][0]), y)[1]; w = b.walls([(a, y), (c, y)], top, 14.6, "metal_taupe", closed=False, name="front doors on the plaza", shadow=False)[0]; W_, H = w.L, top - z; leaf = lambda hand: Leaf("g", (), stile=.085, kick=.25, handle="long", hand=hand)
    w.put(Glazing(W_ - .02, H - .03, [.74 / W_, 1.70 / W_, 2.66 / W_], [2.80 / H, 3.10 / H], cap=(.075, .07), hcap=(.06, .06), mat="metal_taupe", glass="glass_window", depth=.06, use="lobby", doors={1: leaf("left"), 2: leaf("right")}, panels={(i, 1): "metal_taupe" for i in range(4)}), W_ / 2, z)
    d, o = 1.7, .02; F0, F1, E0_, E1_ = (a - o, y), (c + o, y), (a - .22, y - d), (c + .05, y - d); M0, M1 = (S3[0] + .02, S3[1] + .1), (SP[1][0] + .02, SP[1][1] - .3); g = lambda p: level(b, *p) + .012
    for q, h in (([F0, F1, E1_, E0_], [z - .005] * 4), ([E0_, E1_, M1, M0], [z - .005, z - .005, g(M1), g(M0)])): V = [(*p, t) for p, t in zip(q, h)][::-1]; b.quad(*V, "walk_concrete", tint=4, lod=MID); b.collide_quad(*V)
    skirt(b, [M0, M1], [g(M0), g(M1)], "walk_concrete")
    S = unit(np.subtract(S4, S3)); rot = float(np.degrees(np.arctan2(S[1], S[0])))
    with b.at(*S3, 0, rot=rot) as p:
        inscription(p, 3.32); p.disc(5.72, 0, 18.37, .32, .07, "metal_pewter", n=28, lod=FINE); p.disc(5.72, -.07, 18.37, .235, .05, "lamp_glow", n=28, lod=FINE); p.disc(5.72, 0, 18.37, .30, .10, "lamp_glow", n=10, lod=(1,)); p.mark("light", 5.72, -.4, 18.3)
    S = unit(np.subtract(S3, Q1)); rot = float(np.degrees(np.arctan2(S[1], S[0])))
    with b.at(*Q1, 0, rot=rot) as p: inscription(p, (24.0 - Q1[0]) / S[0])
    # the link ends a little way in front of the tower: closed here up to the wall under the second floor
    A, B, D, E_ = (32.05, -1.2), (31.77, IN), (27.83, IN), (27.6, -1.2); m = lambda p, q, y_: (p[0] + (q[0] - p[0]) * (y_ - p[1]) / (q[1] - p[1]), y_); lo = 20.62; h = 24.30 - lo
    for p, q in ((A, B), (D, E_)):
        f = b.walls([p, q], 24.30, 19.90, TP, closed=False, name="link, last bay", tint=TT, collide=False, shadow=False, lod=MID)[0]; f.put(Glazing(2.4, h - .02, 2, [.70 / h, 3.12 / h], cap=(.045, .03), hcap=(.07, .08), mat=DK, hmat=TP, mtint=TT, glass="glass_petrol", depth=.03, reveal=TP, use="lobby"), f.L / 2, lo, use="lobby", floor=20.4, room=62)
        e = [p, m(p, q, .10)] if p == A else [m(p, q, .10), q]; b.walls(e, 24.98, 24.30, TP, closed=False, name="link, last bay, edge", tint=TT, collide=False, shadow=False, lod=MID)
    A1, D1 = m(A, B, .10), m(D, E_, .10); lid(b, [E_, A, A1, D1], 24.98, "roof_membrane", lod=ALL); b.quad((*A1, 24.5), (*D1, 24.5), (*D1, 24.98), (*A1, 24.98), TP, tint=TT, lod=MID); lid(b, [E_, A, B, D], 19.90, "metal_taupe", down=True, lod=MID)
    b.paving.append(np.round([b.campus(q) for q in (F0, F1, SP[1], S3)], 2).tolist())


def climbers(b, a, c, parts, seed, **k):
    """Creeper that hangs over a wall a-c (its outside on the right). parts: (from, to, foot, head) along it."""
    e = unit(np.subtract(c, a)); rot = float(np.degrees(np.arctan2(e[1], e[0])))
    with b.at(*a, 0, rot=rot) as p: [vine(p, *q, seed + 10 * i, **k) for i, q in enumerate(parts)]


def garden(b):
    """Low wall in front of the podium on the plaza with a creeper between its piers; behind it a planted triangle."""
    a, c = (4.6, -6.1), (22.1, -9.1); e = unit(np.subtract(c, a)); L_ = length([a, c]); at = lambda u, o=0.0: (a[0] + e[0] * u + e[1] * o, a[1] + e[1] * u - e[0] * o); u = [(x - a[0]) / e[0] for x in XF[1:5]]; lo, hi = 17.77, 17.97; rot = float(np.degrees(np.arctan2(e[1], e[0])))
    striped(b, [at(0), at(u[3] + .23)], lo, name="garden wall"); striped(b, [at(u[3] + .23), at(L_)], hi, name="garden wall, last panel")
    with b.at(*a, 0, rot=rot) as p:
        g = 14.5
        for k, (v, w, t) in enumerate([(.23, .46, lo)] + [(q, .46, lo) for q in u] + [(L_ - .42, .60, hi)]):
            with p.at(v - w / 2, -.10) as q: stack(q, 0, w, g, t, ROWS, FINE, uv=k * 3.7)
            for s in (-1, 1): x = v + s * w / 2; V = [(x, -.10, g), (x, 0, g), (x, 0, t), (x, -.10, t)]; p.quad(*(V if s > 0 else V[::-1]), "concrete_beige", tint=70, lod=FINE)
            p.box(v - w / 2 - .05, v + w / 2 + .05, -.15, .10, t - .13, t + .012, COP[0], skip="B", tint=COP[1], lod=FINE, bevel=0)
        p.quad((L_, .30, g), (0, .30, g), (0, .30, lo), (L_, .30, lo), "concrete_beige", tint=40, lod=MID); p.quad((0, .30, g), (0, 0, g), (0, 0, lo), (0, .30, lo), "concrete_beige", tint=70, lod=MID)
    climbers(b, a, c, [(.55, u[0] - .32, 15.4, lo - .05), (u[0] + .32, u[1] - .32, 15.3, lo + .02), (u[1] + .30, u[2] - .32, 15.25, lo), (u[2] + .28, u[3] - .30, 15.3, lo + .02), (u[3] + .40, L_ - 1.0, 15.3, hi + .02)], 31, rag=(.50, .20, .24), deep=.34)
    f = lambda x, y: (x, y); tri = [at(.2, -.3), at(L_ - .3, -.3), on(Q1, S3, 21.7), Q1, on(K, Q1, 4.9)]; lid(b, tri, 17.45, "mulch_pine", lod=MID)
    hedge(b, [at(1.2, -.75), at(L_ - 3.2, -.75)], [at(1.6, -1.35), at(L_ - 3.4, -1.75)], 17.42, .62, 71, step=.9, dens=16, lod=MID)
    climbers(b, SP[1], SP[2], [(.12, 4.1, 15.2, 20.36), (3.8, 6.9, 15.2, 20.30)], 61, dens=46, size=(.15, .27), rag=(.30, .14, .30))   # none on the end wall: photograph rsph/084


# ---------------------------------------------------------------------------------------------------------------------- upper way in, on the side of Clifton Road
def upper(b):
    """Street side one storey higher (photograph rsph2/004): a level walk leads to a pair of doors in a deep recess under a striped lintel; terraces with pairs of kerbs on the grid cover the yard on both sides;
    towards Clifton Road the right-hand one ends at a wall of split stone (photograph rsph/082, aerial of 2025)."""
    T, Z = 24.36, 20.40; striped(b, [(34.85, 24.4), (34.85, 26.7), (30.92, 26.7)], T, cuts=(XF[8:9], ()), foot=20.1, glass=(21.3, 23.57), lamps=(1,), ends=(0, 0), name="striped block beside the upper doors", deep=.5)
    striped(b, [(30.92, 26.7), (27.68, 26.7)], T, cuts=(XF[7:8], ()), foot=23.33, glass=(23.36, 23.80), lamps=(0, 1), name="lintel over the upper doors", collide=False, deep=.5); striped(b, [(27.70, 25.35), (27.68, 26.7), STEP[0]], T, foot=20.1, name="portal block, side of the walk"); striped(b, [STEP[0], (26.9, 33.0)], 23.85, foot=20.1, name="portal block, low part")
    with b.at(30.92, 26.7, 0, rot=-90) as p: stack(p, 0, 1.35, 20.1, 23.33, MIDS, MID, dark=False)
    b.quad((27.69, 26.7, 23.33), (30.92, 26.7, 23.33), (30.92, 25.35, 23.33), (27.69, 25.35, 23.33), "cast_stone", tint=60, lod=MID)
    w = b.walls([(30.92, 25.35), (27.69, 25.35)], 23.34, 20.1, "metal_taupe", closed=False, name="upper doors", shadow=False)[0]; h = 23.33 - Z; W_ = w.L; leaf = lambda hand: Leaf("g", (), stile=.10, kick=.28, handle="bar", hand=hand)
    w.put(Glazing(W_ - .02, h, [.70 / W_, 1.66 / W_, 2.62 / W_], 1, cap=(.075, .07), mat="metal_taupe_light", glass="glass_window", depth=.05, use="lobby", doors={1: leaf("left"), 2: leaf("right")}), W_ / 2, Z)
    C = "walk_concrete"; b.quad((27.69, 25.36, Z - .005), (30.92, 25.36, Z - .005), (31.05, 31.0, Z - .02), (27.15, 31.0, Z - .02), C, tint=4); H = [Z - .02, 20.56, 20.56]; Y = [31.0, 44.4, 46.2]; X0, X1 = [27.15, 26.62, 26.62, 27.35], [31.05, 31.2, 31.2, 31.3]; Yl = [31.0, 40.5, 43.3, 46.2]
    # the ground of the campus sinks under these terraces from three metres outside them on: the walk goes on as a slab to the footpath, with soil on both sides
    lvl = lambda y: float(np.interp(y, Y, H)); left = lambda y: float(np.interp(y, Yl, X0)); right = lambda y: float(np.interp(y, Yl, X1)); K_ = [31.0, 34.4, 37.8, 41.1, 44.4, 46.2]
    for y0, y1 in zip(K_, K_[1:]): V = [(left(y0), y0, lvl(y0)), (right(y0), y0, lvl(y0)), (right(y1), y1, lvl(y1)), (left(y1), y1, lvl(y1))]; b.quad(*V, C, tint=4, lod=ALL); b.collide_quad((left(y0) - .2, y0, lvl(y0)), (right(y0) + .25, y0, lvl(y0)), (right(y1) + .25, y1, lvl(y1)), (left(y1) - .2, y1, lvl(y1)))
    # its end runs out flush on the footway: over the ground as measured, and in the last metre down to the ground as drawn (which the ground module lets down under the floors of this model)
    meet = lambda x, y: (lambda g: g + (level(b, x, y) - g) * min(1, max(0, 50.6 - y)))(float(b.ground(x, y))); flare = bank(b, [(27.7, 48.0), (27.95, 50.6)], rise=.5, lip=.007); low = cut_floors(b, "grace-rollins"); low_ = lambda x, y: low(x, y) + .016 if y < 50.5 and x > 27.75 + .096 * max(0, y - 48) else -1e9
    drape(b, [(left(46.2), 46.2), (right(46.2), 46.2), (31.5, 48.0), (31.7, 50.6), (27.95, 50.6), (27.7, 48.0)], C, up=lambda x, y: max(20.56 - .10 * (y - 46.2), low_(x, y)), dz=.008, crown=(.05, .05), rim=[(27.9, 49.4), (31.7, 49.4)], top=lambda x, y: max(low_(x, y), min(meet(x, y) + .007 + .055 * max(0, 50.6 - y) + .3 * max(0, 47.6 - y), flare(x, y))), step=.4, hem=.6, walk=True, tint=4)
    b.paving.append(np.round([b.campus(q) for q in ((left(31.0), 31.0), (left(40.5), 40.5), (left(43.3), 43.3), (left(46.2), 46.2), (27.7, 48.0), (27.95, 50.6), (31.7, 50.6), (31.5, 48.0), (right(46.2), 46.2), (right(40.5), 40.5), (right(31.0), 31.0))], 2).tolist())
    for s, q in ((1, [(right(y), y) for y in (39.6, 41.1, 44.4, 46.2)]), (-1, [(left(y), y) for y in (40.5, 43.3, 46.2)])):
        for p, c in zip(q, q[1:]): V = [(*p, 16.2), (*c, 17.6), (*c, lvl(c[1])), (*p, lvl(p[1]))]; b.quad(*(V if s > 0 else V[::-1]), C, lod=MID); b.collide_quad(*V)
    rim = [(38.25, 44.3), (37.75, 45.4), (36.1, 45.65), (35.05, 45.55), (34.0, 46.4), (32.5, 47.5), (31.45, 47.3)]      # the edges of the beds lie on the lawn as it is drawn: the ground module lets it down under the floors of this model and a little way round them
    drape(b, [(31.1, 39.7), (35.32, 41.08), (34.12, 42.24), *rim, (31.2, 44.4)], "mulch_pine", up=lambda x, y: max(20.50 - .10 * (x - 31.2) - .07 * max(0, x - 34.1) - .20 * max(0, y - 44.0), low(x, y)), dz=.014, crown=(.10, .20), rim=rim, top=lambda x, y, t=bank(b, rim): max(t(x, y), low(x, y)), step=.35, hem=.25, walk=True)
    q = [(35.42, 40.98), (34.10, 42.12)]; b.sweep(q, Profile(0, 17.4).to(0, 20.38).to(-.30, 20.38).to(-.30, 19.9), "concrete_smooth", tint=110, lod=MID, caps=True, tol=(0, .02, .3)); b.collide_quad((*q[0], 17.4), (*q[1], 17.4), (*q[1], 20.38), (*q[0], 20.38))
    rim = [(27.72, 48.05), (27.1, 47.9), (26.4, 47.5), (25.7, 47.1), (25, 46.8), (23, 46.2), (21, 45.5), (19, 44.9), (17, 44.2), (15, 43.4), (13, 42.4), (11, 41.3), (9.0, 39.8), (7.7, 37.0)]
    side = LineString([(26.62, 44.4), (27.35, 46.2), (27.7, 48.0)]); drape(b, [(12.4, 36.99), (17, 39.95), (26.62, 43.15), (27.35, 46.1), *rim[:10], (12.4, 42.07)], "mulch_pine", up=lambda x, y: max(20.02 if y < 43 else 20.02 + .30 * min(1, max(0, x - 25.2) / 2), 20.52 - .28 * side.distance(Point(x, y)), low(x, y)), dz=.014, crown=(.10, .20), rim=rim, top=lambda x, y, t=bank(b, rim): max(t(x, y), low(x, y)), step=.45, hem=.25, walk=True)
    # its north end falls to the lawn: there the soil keeps to the ground as it is drawn, which the ground module lets down under the floors of this model
    out_ = [(13, 42.4), (10.8, 41.7), (8.6, 40.2), (7.05, 37.1), (8.15, 34.29)]; edge = LineString(out_); base = lambda x, y: max(20.02 - .7 * max(0, 12 - x), float(b.ground(x, y)) + .03 + min(.10, .16 * edge.distance(Point(x, y))) + .12 * max(0, 1 - np.hypot(x - 10.0, y - 36.1) / .9) + .30 * max(0, 1 - np.hypot(x - 9.10, y - 35.05) / .8))
    soil = lambda x, y, low=cut_floors(b, "grace-rollins", .42): (lambda h: max(h, min(low(x, y) + .02, h + .36)))(base(x, y))      # on a steep bank that upright face stands higher than the floor that it was drawn for
    drape(b, [out_[-1], (8.8, 34.7), (10, 35.45), (13.0, 37.38), *out_[:-1]], "mulch_pine", up=soil, top=soil, step=.4, hem=.35, walk=True)
    V = [(27.69, 25.36, Z - .005), (30.92, 25.36, Z - .005), (31.05, 31.0, Z - .02), (27.15, 31.0, Z - .02)]; b.collide_quad(*V)
    # terraces: gravel between pairs of kerbs
    G = lambda p, q: min(float(b.ground(p[0] + (q[0] - p[0]) * s, p[1] + (q[1] - p[1]) * s)) for s in np.linspace(0, 1, 13)) - .45
    for ring, z, ax in (([(4.95, 31.8), (9.88, 30.9), (12.43, 29.97), (18.28, 31.25), (20.29, 30.9), (23.4, 31.07), (23.4, 32.72), (26.68, 33.27), (26.6, 43.2), (17, 40), (10, 35.5)], 21.05, XF[1:6]), ([(35.4, 25.6), (42.4, 28.55), (55.0, 30.9), (53.0, 38.5), (51.9, 42.2), (50.6, 43.6), (40.7, 45.2), (35.4, 42.5)], 19.75, XF[9:13])):
        lid(b, ring, z, "roof_gravel", tint=60); P = Polygon(ring); b.collide(*prism_mesh(ccw(ring), z - .6, z))
        for i in range(len(ring)):
            p, q = ring[i], ring[(i + 1) % len(ring)]
            if z < 20 and i not in (2, 3): continue                                          # the podium, the wall of split stone, the wall of the bed
            if min(p[1], q[1]) < 33.4 and not (p == ring[-1] or q == ring[-1]) and p[0] < 54 and q[0] < 55.5 and (p[1] < 33.3 and q[1] < 33.3): continue                                     # stands against the house
            V = [(*p, min(G(p, q), z - .3)), (*q, min(G(p, q), z - .3)), (*q, z + .22), (*p, z + .22)]; b.quad(*V, "concrete_smooth", tint=70, lod=ALL); b.quad(*[(x_, y_, z_) for (x_, y_), z_ in zip((np.add(q, 0), np.add(p, 0), np.add(p, .22 * np.array([-(q[1] - p[1]), q[0] - p[0]]) / length([p, q])), np.add(q, .22 * np.array([-(q[1] - p[1]), q[0] - p[0]]) / length([p, q]))), [z + .22] * 4)][::-1], "concrete_smooth", tint=120, lod=MID); b.collide_quad(*V)
            o = .22 * np.array([-(q[1] - p[1]), q[0] - p[0]]) / length([p, q]); b.quad((*np.add(q, o), z), (*np.add(p, o), z), (*np.add(p, o), z + .22), (*np.add(q, o), z + .22), "concrete_smooth", tint=70, lod=MID)
        for x in ax:
            c = LineString([(x, 20), (x, 60)]).intersection(P)
            if c.is_empty: continue
            _, y0, _, y1 = c.bounds
            for s in (-1, 1): b.box(x + s * .42 - .15, x + s * .42 + .15, y0 + .05, y1 - .40, z - .06, z + .20, "concrete_smooth", skip="DF", tint=110, lod=FINE, bevel=0)
            b.quad((x - .27, y0 + .05, z + .01), (x + .27, y0 + .05, z + .01), (x + .27, y1 - .05, z + .01), (x - .27, y1 - .05, z + .01), DK, tint=30, lod=FINE)
            for u0, u1, h, m, t in ((-.57, -.27, .14, "concrete_smooth", 110), (.27, .57, .14, "concrete_smooth", 110), (-.27, .27, .10, DK, 30)): b.quad((x + u0, y0 + .05, z + h), (x + u1, y0 + .05, z + h), (x + u1, y1 - .4, z + h), (x + u0, y1 - .4, z + h), m, tint=t, lod=COARSE)      # seen from the air they are the stripes of the two terraces
    q = [(50.74, 43.96), (40.77, 45.6), (34.04, 42.2)]; g = min(G(a, c) for a, c in zip(q, q[1:])) - 1.0; b.sweep(q, Profile(0, g).to(0, 21.89).to(-.40, 21.89).to(-.40, g), "granite_ashlar", lod=MID, caps=True, tol=(0, .02, .3))
    b.sweep(q, Profile(-.45, 21.88).to(.05, 21.88).to(.05, 22.0).to(-.45, 22.0).to(-.45, 21.88), "concrete_smooth", tint=170, lod=MID, caps=True, tol=(0, .02, .3)); [b.collide_quad((*a, g), (*c, g), (*c, 22.0), (*a, 22.0)) for a, c in zip(q, q[1:])]
    r = shift(q, .42); [b.quad((*a, g), (*c, g), (*c, 22.0), (*a, 22.0), "granite_ashlar", lod=FAR) for v in (q, r[::-1]) for a, c in zip(v, v[1:])]; [b.quad((*a, 22.0), (*c, 22.0), (*e, 22.0), (*d, 22.0), "concrete_smooth", tint=170, lod=FAR) for a, c, d, e in zip(q, q[1:], r, r[1:])]
    # raised bed between the walk and the right-hand terrace, low light stone wall towards the walk
    Q = [(31.05, 26.7), (31.05, 31.0), (31.2, 39.6), (35.4, 41.0), (35.4, 26.7)]; b.sweep(Q[:3], Profile(0, 20.0).to(0, 21.02).to(.04, 21.02).to(.04, 21.12).to(-.36, 21.12).to(-.36, 20.9), "cast_stone", tint=60, lod=ALL, tol=(0, .05, .2)) if False else None
    R = [(35.4, 27.2), *Q[2:4][::-1], *Q[:2][::-1]]; b.sweep(R, Profile(0, 19.6).to(0, 21.02).to(.04, 21.02).to(.04, 21.12).to(-.36, 21.12).to(-.36, 20.9), "cast_stone", tint=60, lod=ALL, tol=(0, .05, .2)); lid(b, Q, 20.98, "mulch_pine"); b.collide(*prism_mesh(ccw(Q), 20.2, 20.98)); b.collide_quad((30.92, 26.7, 20.0), (30.92, 25.35, 20.0), (30.92, 25.35, 23.4), (30.92, 26.7, 23.4))
    for p, q in ((Q[2], Q[3]), (Q[3], Q[4])): V = [(*q, min(G(p, q), 19.5)), (*p, min(G(p, q), 19.5)), (*p, 20.98), (*q, 20.98)]; b.quad(*V, "cast_stone", tint=60, lod=ALL)
    for p, q in zip(R, R[1:]): b.collide_quad((*p, 19.6), (*q, 19.6), (*q, 21.12), (*p, 21.12))
    [bush(b, x, y, 20.94, r, h, 81 + 5 * i) for i, (x, y, r, h) in enumerate(((32.7, 28.6, .60, .80), (33.8, 31.7, .66, .95), (32.6, 34.6, .58, .75), (33.6, 37.6, .68, .92)))]; S = [(26.72, 40.5), (26.72, 33.3)]; b.sweep(S[::-1], Profile(0, 19.6).to(0, 21.27).to(-.12, 21.27).to(-.12, 21.0), "concrete_smooth", tint=90, lod=MID, tol=(0, .05, .2))


def balustrades(b):
    """The two balustrades at the mouth of the walk on Clifton Road (photographs rsph2/004 and rsph/067, two solved cameras): fins of light precast concrete a foot apart with a closed panel between
    them, a steel rail on the side of the walk that ends on the road in an upright S along the pavement. Their places are good to .3 m."""
    M, TM = "cast_stone_rose", 235; e = np.array((.948, .318))
    for pts, s in (([(31.20, 40.75), (31.27, 43.3), (31.38, 46.2), (31.55, 48.5), (31.72, 50.85)], 1), ([(28.15 + .0105 * (y - 41.2) ** 2, y) for y in np.linspace(41.2, 50.3, 6)], -1)):
        G_ = [max(20.56 - .10 * max(0, y - 46.2), level(b, x, y) + .01) for x, y in pts]; yy = [q[1] for q in pts]; zf = lambda y: float(np.interp(y, (yy[0], yy[2], yy[-1]), (G_[0], G_[2], G_[-1])))
        n = int(round(length(pts) / .3)); P = np.array(resample(pts, n)); D = np.gradient(P, axis=0); D /= np.linalg.norm(D, axis=1)[:, None]; N = np.c_[D[:, 1], -D[:, 0]] * s          # N points away from the walk
        H = lambda i: .74 + .36 * np.sin(min(1, i / 5) * np.pi / 2)
        for i in range(len(P)):
            z, h = zf(P[i][1]), H(i)
            with b.at(*P[i], 0, rot=float(np.degrees(np.arctan2(D[i][1], D[i][0])))) as p:
                w, d, a, t = .0675, .10, z - .55, z + h
                for v in (-1, 1): q = [(-w, v * d, a), (w, v * d, a), (w, v * d, t - .035), (-w, v * d, t - .035)]; p.quad(*(q if v < 0 else q[::-1]), M, tint=TM, lod=MID); q = [(-w, v * d, t - .035), (w, v * d, t - .035), (w, v * (d - .035), t), (-w, v * (d - .035), t)]; p.quad(*(q if v < 0 else q[::-1]), M, tint=TM, lod=FINE)
                p.quad((-w, -d + .035, t), (w, -d + .035, t), (w, d - .035, t), (-w, d - .035, t), M, tint=TM, lod=FINE)
                for v in (-1, 1): q = [(v * w, -d, a), (v * w, d, a), (v * w, d, t - .035), (v * w, d - .035, t), (v * w, -d + .035, t), (v * w, -d, t - .035)]; p.poly(q if v > 0 else q[::-1], M, tint=TM, lod=FINE)
        k = sorted({*range(0, len(P), 3), len(P) - 1}); I = lambda i, o, dz: (*(P[i] + N[i] * o), zf(P[i][1]) + dz)
        for i, j in zip(k, k[1:]):
            for o, r in ((-.035 * s, 1), (.035 * s, -1)): V = [I(i, o * s, -.55), I(j, o * s, -.55), I(j, o * s, H(j) - .17), I(i, o * s, H(i) - .17)]; V = V if (r > 0) == (s > 0) else V[::-1]; b.quad(*V[::-1], M, tint=TM - 30, lod=ALL)
            V = [I(i, -.035, H(i) - .17), I(j, -.035, H(j) - .17), I(j, .035, H(j) - .17), I(i, .035, H(i) - .17)]; b.quad(*(V if s < 0 else V[::-1]), M, tint=TM, lod=MID)
        ring = [tuple(P[i] - N[i] * .12) for i in k] + [tuple(P[i] + N[i] * .12) for i in k[::-1]]; lo = min(zf(q[1]) for q in P); b.collide(*prism_mesh(ccw(ring), lo - .4, lo + 1.12))
        # rail and its S
        c = P[-1] - N[-1] * .19 + D[-1] * .20; z = zf(P[-1][1]); f, r = e * s, .15; far, near = .72, .27
        for A, step, lod in ((np.linspace(0, np.pi, 7), 4, FINE), (np.linspace(0, np.pi, 3), 8, (1,))):      # fewer corners in the middle stage
          path = [(*(P[0] - N[0] * .19 - D[0] * .22), zf(P[0][1]) + .52), (*(P[0] - N[0] * .19 - D[0] * .10), zf(P[0][1]) + .70)] + [(*(P[i] - N[i] * .19), zf(P[i][1]) + min(.86, H(i) - .10 if i < 4 else .86)) for i in range(1, len(P), step)] + [(*(P[-1] - N[-1] * .19), z + .87), (*(c - D[-1] * .06), z + .88), (*(c + f * .06), z + .88)]
          path += [(*(c + f * (far + r * np.sin(v))), z + .73 + r * np.cos(v)) for v in A] + [(*(c + f * (near - r * np.sin(v))), z + .43 + r * np.cos(v)) for v in A] + [(*(c + f * (far - .02)), z + .28), (*(c + f * (far + .08)), z + .22), (*(c + f * (far + .11)), z + .10), (*(c + f * (far + .11)), z - .25)]
          b.pipe(path, .021, "aluminium", n=(5, 3, 0), lod=lod)
        for i in range(1, len(P), 3): a = P[i] - N[i] * .10; g = P[i] - N[i] * .19; zz = zf(P[i][1]); b.pipe([(*a, zz + .72), (*(g * .75 + a * .25), zz + .75), (*g, zz + min(.84, H(i) - .12))], .008, "paint_grey", n=(3, 0, 0), caps=False, lod=FINE)
        o = np.array((-f[1], f[0])) * .03; b.collide(*prism_mesh(ccw([tuple(c + o), tuple(c - o), tuple(c + f * .87 - o), tuple(c + f * .87 + o)]), z - .2, z + .9))


def build():
    b = Building("grace-rollins", "Grace Crum Rollins Building", osm=["way/190480051"], origin=(53.077, 759.004), angle=-61.42, floors=FL); b.thrift = "far"
    tower(b); afar(b); slabs(b); roof(b); podium(b); cafe(b); underpass(b); garden(b); upper(b); balustrades(b)
    b.foot_ok(4, "the slots of the podium are glazed almost down to the paving (photographs rsph2/003, 006, 009)"); [b.foot_ok(12, "the concrete of the plaza is asked for in .cache/work/centre/grace-rollins_terrain.json", *q) for q in ((-5.8, -1.0, 6), (1.2, -6.2, 4))]
    b.note("Grace Crum Rollins Building: the plan of the podium comes from the ground-floor plan in the brief of the school, lidar and two solved photographs; panels, slots, fins and floors are measured in photographs")
    b.note("Grace Crum Rollins Building: guessed are the terrace door beside the cafe, the rooms behind the slots, the kinds of the smaller machines inside the roof screen (their heights and outlines come from the lidar and three aerials), the raking struts of the screen that stand in its shade, the door of the machine house, the shrubs of the upper bed, the gravel terraces towards Clifton Road (known from the aerial only) and the road side of the south podium")
    return b


if __name__ == "__main__": build().save(budget=(56850, 8690, 1680), check="--check" in sys.argv)                  # with the allowance of the roof file: 60 000, 9 000, 1 800
