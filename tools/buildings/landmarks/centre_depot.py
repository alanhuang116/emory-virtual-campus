"""The Depot, Emory building 3220, OSM way/51303656: the railway station of 1916 on Eagle Row, today the campus coffee shop.

Frame: x along the road (Eagle Row) to the east, y from the road to the railway, z = NAVD88 - 280 as everywhere; origin = south-west corner of the gutter.
MEASURED on eleven photographs solved together (tools/buildings/poses/depot.json, 1 to 2 px; brick courses then come out at 70.4 mm): outline and plane of the roof, brick walls, both bays, windows, doors,
porch posts, brackets, belt, station boards, round signs, deck, rails, pipes, roof units.  READ off single photographs (k01, k02, 002, 003): soffit boards, joinery, barn doors, ramp at the entrance.
GUESSED (see b.note): wall between the freight doors and the bay on the track side, furniture, surface of the ramp at the west end, wording of the round signs (no company names here)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, ".."), HERE]
import numpy as np
from kit import *
from kit.mesh import mat_id

PR = P                                                                                       # the kit's ready-made mouldings; P is a list of points further down
BR, STONE, ROOF, TIMBER, BOARD, GUT = "brick_red", "cast_stone", "roof_shingle_brown", "copper_dark", "wood_deck", "metal_taupe"      # copper_dark: a satin brown without joints, here the paint of timbers, boards and downpipes
WIN, DOOR, BARN, STEEL, PAVE = "paint_teal", "paint_green", "paver_sage", "metal_taupe_light", "walk_concrete"                         # paver_sage: the right grey-green for the board doors, see calm()
SIDE = "wood_weathered"                                                                      # old timbers round the deck
DARK = 100                                                                                   # tint of the brown painted timber
FIELD, CAP, WALL, SAGE, LIGHT = 140, 214, 112, 170, 205                                                                # tints of the shingles, of their caps, of the brick, of the board doors, of the windows
XR, YR, ZR, TAN = 38.24, 11.63, 7.095, .4456                                                 # roof: outer lip of the gutter (0..XR, 0..YR) and its plane, z = ZR + TAN * distance from that line
DROP, IN = .345, .115                                                                        # soffit below the covering; fascia behind the lip of the gutter
XW, XE, YS, YN = 7.832, 36.445, 1.888, 9.694                                                 # brick walls
BX0, BX1, BYF = 22.062, 31.457, .35                                                          # bay to the road
NX0, NX1, NYF = 25.12, 28.76, 10.845                                                         # telegraph bay to the track
PX0, PX1, PYS, PYM, PYN = 1.85, 4.77, 1.90, 5.76, 9.62                                       # porch posts
DECK, LOW, FL = 4.16, 3.60, 3.47                                                             # deck and freight room, landing at the steps, coffee room and main entrance
BELT0, BELT = 4.154, 4.319                                                                   # cream stone belt
COURSE, STRETCH = .0704, .2145
CEIL, BEAM = 7.76, 7.53                                                                      # ceiling of the porch, underside of its beams
rect = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def soffit_z(run): return ZR + TAN * run - DROP                                              # underside of the boards, `run` metres inside the lip of the gutter


# ------------------------------------------------------------------------------------------------------------------ timber
def beam(p, a, c, w, h, mat=TIMBER, *, tint=DARK, lod=MID, ends="ab", skip=""):
    """Square timber from a to c, w wide and h high, with the grain along it. ends: which ends show; skip: hidden sides, D below, R right, T top, L left (seen along a -> c)."""
    a, c = np.asarray(a, float), np.asarray(c, float); d = c - a; L = float(np.linalg.norm(d)); d = d / L; up = np.array([0, 0, 1.0]) if abs(d[2]) < .95 else np.array([0, 1.0, 0]); s = np.cross(d, up); s /= np.linalg.norm(s); t = np.cross(s, d)
    q = [-s * w / 2 - t * h / 2, s * w / 2 - t * h / 2, s * w / 2 + t * h / 2, -s * w / 2 + t * h / 2]; o = float(abs(a @ [3.1, 7.7, 1.3])) % 5
    for i, k in enumerate("DRTL"):
        if k in skip: continue
        j = (i + 1) % 4; b = w if k in "DT" else h; p.quad(a + q[j], a + q[i], c + q[i], c + q[j], mat, uv=np.array([(i * .31 + b, o), (i * .31, o), (i * .31, o + L), (i * .31 + b, o + L)]), tint=tint, lod=lod)
    if "a" in ends: p.quad(*[a + v for v in q], mat, tint=tint - 14, lod=lod)
    if "b" in ends: p.quad(*[c + v for v in q[::-1]], mat, tint=tint - 14, lod=lod)


def side(p, ring, x0, x1, ax, mat=TIMBER, *, tint=DARK, lod=MID, hide=()):
    """Side view of a timber as points (t out of the wall, z), x0..x1 thick, grain along the direction ax = (dt, dz). hide: numbers of its edges that touch something."""
    r = np.asarray(ring, float); ar = (r[:, 0] * np.roll(r[:, 1], -1) - np.roll(r[:, 0], -1) * r[:, 1]).sum(); n = len(r); ax = np.asarray(ax, float) / np.hypot(*ax); al = r @ ax; ac = r @ [-ax[1], ax[0]]
    f = lambda x, q: np.c_[np.full(len(q), x), -q[:, 0], q[:, 1]]; R = (r, al, ac) if ar < 0 else (r[::-1], al[::-1], ac[::-1])                                      # (y, z) = (-t, z) must run counter-clockwise for the right side
    p.poly(f(x1, R[0]), mat, uv=np.c_[R[2], R[1]], tint=tint, lod=lod); p.poly(f(x0, R[0])[::-1], mat, uv=np.c_[R[2], R[1]][::-1], tint=tint, lod=lod); q, u, v = R
    for i in range(n):
        j = (i + 1) % n; k = i if ar < 0 else (n - 2 - i) % n
        if k in hide: continue
        e = abs(u[i] - u[j]) < .35 * abs(v[i] - v[j]); uu = (v[i], v[j]) if e else (u[i], u[j])                                                                   # ends of the timber: show it across the grain
        p.quad((x0, -q[i][0], q[i][1]), (x0, -q[j][0], q[j][1]), (x1, -q[j][0], q[j][1]), (x1, -q[i][0], q[i][1]), mat, uv=np.array([(x0, uu[0]), (x0, uu[1]), (x1, uu[1]), (x1, uu[0])]), tint=tint - (14 if e else 0), lod=lod)


def bracket(p, run, *, foot=5.84):
    """Eave bracket in front of a wall (y = 0) that stands `run` metres inside the lip of the gutter: wall post, beam under the boards, long brace, and a second brace that crosses it and ends in a wooden ball."""
    s = lambda t: soffit_z(run - t); a = .07
    side(p, [(.004, foot), (.085, foot), (.15, foot + .075), (.15, s(.15) + .02), (.004, s(0) + .02)], -a, a, (0, 1), hide=(3, 4))
    side(p, [(0, s(0) - .15), (1.40, s(1.40) - .15), (1.475, s(1.475) - .115), (1.51, s(1.51) - .05), (1.51, s(1.51) + .01), (0, s(0) + .01)], -a - .002, a + .002, (1, -TAN), hide=(4, 5))
    z = lambda t, o: 6.01 + .73 * t + o / np.cos(np.arctan(.73)); e = 1.33
    side(p, [(.10, z(.10, -.075)), (e, z(e, -.075)), (e, z(e, .075)), (.10, z(.10, .075))], -a + .006, a - .006, (1, .73), hide=(1, 3))
    A, C = np.array([.05, 7.555]), np.array([.828, 6.391]); d = (C - A) / np.linalg.norm(C - A); m = np.array([-d[1], d[0]]) * .065
    side(p, [A - m, C - m, C + m, A + m], -a + .012, a - .012, d, hide=(3,))
    q = C + d * .02
    with p.at(0, -q[0], q[1], lod=FINE) as g: g.revolve(Profile(.030, -.045).to(.036, .03), TIMBER, n=(8, 0, 0), tint=DARK); g.revolve(Profile(0, -.155).curve(.062, .060, True, 3).curve(-.030, .057, True, 3), TIMBER, n=(10, 0, 0), caps=False, tint=150)


def brace(p, x, y, dx, dy, w=.145):
    """Knee brace from a porch post to the beam above it."""
    r = .03; beam(p, (x + dx * r, y + dy * r, 6.30 + r * .953), (x + dx * 1.33, y + dy * 1.33, 6.30 + 1.33 * .953), w, w, ends="")


# ------------------------------------------------------------------------------------------------------------------ roof
def boards(b, r, area, drop, mat, tint, lod=ALL, k=1.12):
    """Boards on the underside of the roof inside a plan area; they run along the eaves."""
    from shapely.geometry import Polygon
    for f in r.facets:
        e = f["e"]; d, n, c = r.F.d[e], r.F.n[e], r.F.c[e]; g = Polygon(f["ring"]).intersection(area)
        for q in getattr(g, "geoms", [g]):
            if q.geom_type != "Polygon" or q.area < 1e-4: continue
            parts = [q]
            if q.interiors: from shapely.ops import triangulate; parts = [t for t in triangulate(q) if t.representative_point().within(q)]
            for q in parts: V = np.array(q.exterior.coords)[:-1]; V = V if q.exterior.is_ccw else V[::-1]; t = V @ n - c; b.poly(np.c_[V, r.z + TAN * t - drop][::-1], mat, uv=np.c_[t * k * 1.095, V @ d][::-1], tint=tint, lod=lod)


def joints(b, r, area, drop, step=.0754, first=.0352, w=.006):
    """Dark joints between the narrow boards under the eaves (3 1/4 inch wide, counted on k02): lines along the eaves inside a plan area."""
    from shapely.geometry import LineString, Polygon
    for f in r.facets:
        e = f["e"]; d, n, c = r.F.d[e], r.F.n[e], r.F.c[e]; g = Polygon(f["ring"]).intersection(area); top = max(v @ n - c for v in np.array(f["ring"]))
        for k in range(200):
            t = first + k * step - IN
            if t < .06: continue
            if t > top: break
            o = n * (c + t); q = LineString([o - d * 90, o + d * 90]).intersection(g)
            for L in getattr(q, "geoms", [q]):
                if L.geom_type != "LineString" or L.length < .03: continue
                a, e2 = np.array(L.coords[0]), np.array(L.coords[-1]); h = n * w / 2; z = r.z + TAN * t - drop - .0015; b.poly([(*(a - h), z), (*(a + h), z), (*(e2 + h), z), (*(e2 - h), z)], "paint_black", lod=FINE)


def caps(b):
    """Bent shingles on ridge and hips: flat, .15 m to each side, each a little over the one below (003, 010)."""
    z = lambda x, y: ZR + TAN * min(x, XR - x, y, YR - y); h = YR / 2; E = [(h, h), (XR - h, h)]; u = np.array([0, 0, 1.0]); N = dict(s=(0, -TAN), n=(0, TAN), w=(-TAN, 0), e=(TAN, 0))
    for (x0, y0), (x1, y1), sides in (((IN, IN), E[0], "ws"), ((IN, YR - IN), E[0], "nw"), ((XR - IN, IN), E[1], "se"), ((XR - IN, YR - IN), E[1], "en"), (E[0], E[1], "ns")):
        a, c = np.array([x0, y0, z(x0, y0)]), np.array([x1, y1, z(x1, y1)]); d = c - a; L = np.linalg.norm(d); d /= L; k = int(round(L / .20))
        for m in sides:
            nn = np.array([*N[m], 1.0]); nn /= np.linalg.norm(nn); s = np.cross(d, nn); s *= np.sign(s[:2] @ np.array(N[m])) or 1.0; P = lambda t, o, up: a + d * t + s * o + nn * up; flip = np.cross(d, s) @ nn < 0
            q = [P(0, 0, .012), P(L, 0, .012), P(L, .15, .012), P(0, .15, .012)]; b.quad(*(q[::-1] if flip else q), ROOF, tint=CAP, lod=(1,))
            q = [P(0, 0, .004), P(L / k + .012, 0, .008), P(L / k + .012, .15, .001)]; b.poly(q[::-1] if flip else q, ROOF, tint=CAP, lod=FINE)      # the lowest one is cut along the eaves
            for i in range(1, k):
                t0, t1 = L * i / k, L * (i + 1) / k; q = [P(t0, -.002, .012), P(t1 + .012, -.002, .006), P(t1 + .012, .15, .001), P(t0, .15, .002)]; e = [P(t0, 0, -.004), P(t0, 0, .012), P(t0, .15, .002), P(t0, .15, -.004)]; b.quad(*(q[::-1] if flip else q), ROOF, tint=CAP + (i * 29 + ord(m)) % 13 - 6, lod=FINE); b.quad(*(e[::-1] if flip else e), ROOF, tint=90, lod=FINE)


def roof(b, w):
    from shapely.geometry import Polygon
    ring = rect(IN, IN, XR - IN, YR - IN); ze = ZR + TAN * IN; r = b.roof(ring, z=ze, pitch=float(np.degrees(np.arctan(TAN))), mat=ROOF, tint=FIELD, caps=False); caps(b)
    house = Polygon([(PX0 - .1, PYS - .1), (XW, PYS - .1), (XW, YS), (BX0, YS), (BX0, BYF), (BX1, BYF), (BX1, YS), (XE, YS), (XE, YN), (NX1, YN), (NX1, NYF), (NX0, NYF), (NX0, YN), (XW, YN), (XW, PYN + .1), (PX0 - .1, PYN + .1)])
    under = Polygon(ring).difference(house); boards(b, r, under, DROP, TIMBER, 112); joints(b, r, under.buffer(-.001), DROP); w[11].outline = []; r.carry(w, DROP)
    R = [(x, y) for x, y in ring]; free = dict(tol=(0, 0, .1), min_out=(0, 0, 0))
    b.sweep(R, Profile(-.028, -.367).to(0, -.367).to(0, .002), TIMBER, z=ze, closed=True, lod=ALL, tint=40, **free)                                              # fascia
    b.sweep(R, Profile(-.02, .009).to(.034, -.015).to(.030, -.026).to(-.02, -.008), ROOF, z=ze, closed=True, lod=FINE, tint=FIELD - 20, **free)                          # shingles run out over the gutter
    g = Profile(0, 0).to(.070, 0).to(.075, .030).curve(.034, .062, True, 3).to(.109, .118).to(.115, .124).to(.115, .141).to(.104, .141)                             # K-shaped gutter
    b.sweep(R, g, GUT, z=6.893, closed=True, lod=MID, tol=(0, .02, .1), min_out=(0, 0, .3))
    G = lambda a, z: [(*q, z) for q in rect(IN - a, IN - a, XR - IN + a, YR - IN + a)]
    for A, C in ((G(0, 6.908), G(.066, 6.908)), (G(.066, 6.908), G(.098, 7.030))):            # the inside of the gutter
        for i in range(4): j = (i + 1) % 4; b.quad(C[i], C[j], A[j], A[i], "metal_panel_dark", lod=MID)
    b.sweep(R, Profile(-.080, -DROP + .02).to(-.080, -DROP - .040).to(-.028, -DROP - .040).to(-.028, -DROP), TIMBER, z=ze, closed=True, lod=FINE, tint=60, **free)                   # bed mould between fascia and boards
    k = .33; z = soffit_z(k) - .028; b.pipe([(19.6, YR - k, z), (XR - k, YR - k, z), (XR - k, 2.4, z)], .022, "metal_panel_light", n=(6, 0, 0), lod=FINE); b.pipe([(19.6, YR - k - .06, z + .012), (XR - k - .06, YR - k - .06, z + .012), (XR - k - .06, 2.4, z + .012)], .011, "paint_black", n=(4, 0, 0), lod=FINE)  # conduit and cable under the boards, seen along the track (k01)
    for a, L in (((0, 1), XR), ((1, 0), YR)):                                                 # straps that hold the lip of the gutter, seen from the footbridge (003)
        for s in np.arange(.55, L - .3, .92):
            for side_ in (0, 1):
                P = [(s - .014, .012), (s + .014, .012), (s + .014, IN + .01), (s - .014, IN + .01)]; P = [(u, v if not side_ else (YR if a[1] else XR) - v) for u, v in P]; P = [(u, v, 7.036) if a[1] else (v, u, 7.036) for u, v in P]; n = np.cross(np.subtract(P[1], P[0]), np.subtract(P[2], P[1])); b.quad(*(P if n[2] > 0 else P[::-1]), "aluminium", lod=FINE)
    return r


def roof_things(b, r):
    """What stands on the roof: seen from the footbridge, from Eagle Hall and in the aerial of 2025."""
    for x, y in ((24.25, 2.05), (30.2, 2.0)):                                                 # box vents of the road side
        with r.on(x, y) as p: side(p, [(-.18, 0), (.18, 0), (.20, .03), (.18, .085), (-.14, .10), (-.18, .03)], -.18, .18, (1, 0), "metal_taupe", tint=90, lod=MID, hide=(0,))
    for x, y in ((23.3, 6.4), (29.35, 6.5)):                                                  # low vents behind the ridge: a grey lid that stands off its curb
        with r.on(x, y) as p:
            p.box(-.20, .20, -.24, .24, 0, .085, "metal_panel_dark", skip="DT", lod=MID); B = [(-.27, -.26), (-.20, -.33), (.20, -.33), (.27, -.26), (.27, .26), (.20, .33), (-.20, .33), (-.27, .26)]; p.poly([(u, v, .15) for u, v in B], "metal_panel_light", tint=128, lod=MID); p.poly([(u, v, .08) for u, v in B][::-1], "metal_panel_dark", lod=FINE)
            for (u, v), (u1, v1) in zip(B, B[1:] + B[:1]): p.quad((u, v, .08), (u1, v1, .08), (u1, v1, .15), (u, v, .15), "metal_panel_light", tint=100, lod=MID)
    for x, y, h, q in ((26.9, 1.6, .24, .05), (12.9, 4.8, .20, .05), (16.45, 7.73, .36, .05)): z = r.height(x, y); b.pipe([(x, y, z - .05), (x, y, z + h)], q, "paint_white", n=(8, 0, 0), lod=FINE)
    x, y = 16.4, 6.2; z = r.height(x, y); b.pipe([(x, y, z - .05), (x, y, 10.05)], .075, "metal_panel_dark", n=(8, 4, 0))
    with b.at(x, y, 10.05) as p: p.revolve(Profile(.075, 0).to(.17, .02).to(.17, .10).curve(-.17, .12, True, 3), "metal_panel_dark", n=(10, 0, 0), lod=FINE)
    for x, y, top, q in ((25.90, 6.82, 10.19, .32), (15.25, 9.05, 9.10, .36)):                 # two mushroom fans of bright metal (003; the second also in the aerial of 2025)
        z = r.height(x, y); h = top - z
        with b.at(x, y, z) as p:
            p.box(-q, q, -q, q, -.25, h - .42, "hvac", skip="DT", lod=MID); p.box(-q - .03, q + .03, -q - .03, q + .03, h - .45, h - .41, "hvac", lod=FINE)
            p.revolve(Profile(.24, h - .41).to(.24, h - .27), "metal_panel_dark", n=(16, 8, 0), lod=FINE, caps=False); [p.revolve(Profile(.24, h - k).to(.365, h - .27).to(.375, h - .20).to(.30, h - .09).to(.30, h - .035).curve(-.30, .035, True, 2), "aluminium", n=n, lod=l) for k, n, l in ((.30, (18, 0, 0), FINE), (.43, (0, 8, 0), (1,)))]; p.box(-q, q, -q, q, -.2, h - .05, "aluminium", skip="D", lod=(2,), tint=110)
    # kitchen exhaust and make-up air: round fan, long narrow box, slanted hood open to the east (003 of 2022 with the laser tops of 2018; on 010 of 2016 the group still stood a little farther east)
    x, y = 10.95, 7.08; z = r.height(x, y)
    with b.at(x, y, z) as p:
        h = 10.87 - z; p.box(-.36, .36, -.36, .36, -.3, h - .92, "hvac", skip="DT", lod=MID)
        p.revolve(Profile(.30, h - .92).to(.30, h - .62).to(.53, h - .57).to(.53, h - .27).to(.43, h - .20).to(.40, h).to(.36, h), "aluminium", n=(18, 8, 0), lod=MID); p.box(-.41, .41, -.41, .41, -.2, h - .02, "aluminium", skip="D", lod=(2,), tint=110)          # in one piece: from afar parts under a metre are left out
        p.poly([(.36 * np.cos(t), .36 * np.sin(t), h - .02) for t in np.linspace(0, 2 * np.pi, 13)[:-1]], "metal_panel_dark", lod=FINE)
        for k in range(2): p.revolve(Profile(.532, h - .50 + k * .15).to(.546, h - .485 + k * .15).to(.532, h - .47 + k * .15), "aluminium", n=(18, 0, 0), lod=FINE, caps=False)
    x0, x1, y0, y1 = 11.5, 14.2, 6.95, 7.5; zb = min(r.height(x0, y1), r.height(x1, y1)) - .1; zt = 10.42
    b.box(x0, x1, y0, y1, zb, zt, "hvac", skip="D")
    for x in (12.1, 12.8, 13.5): b.box(x - .02, x + .02, y0 - .02, y1 + .02, zb, zt + .02, "hvac", lod=FINE, tint=110)
    for x in (12.45, 13.15): b.quad((x - .28, y0 - .004, 9.75), (x + .28, y0 - .004, 9.75), (x + .28, y0 - .004, 10.25), (x - .28, y0 - .004, 10.25), "louver", lod=FINE)
    H = [(x1, 9.62), (x1 + .8, 9.79), (x1 + 1.3, 10.20), (x1 + 1.3, 10.24), (x1, zt)]          # the hood, a thin bent sheet
    for y, s in ((y0, 1), (y1, -1)): b.poly([(x, y, z) for x, z in H][::s], "hvac", tint=118); b.poly([(x, y + s * .015, z) for x, z in H][::-s], "hvac", tint=80, lod=MID)
    b.quad((x1, y0, zt), (H[3][0], y0, H[3][1]), (H[3][0], y1, H[3][1]), (x1, y1, zt), "hvac"); b.quad((H[1][0], y0, H[1][1]), (H[1][0], y1, H[1][1]), (H[2][0], y1, H[2][1]), (H[2][0], y0, H[2][1]), "metal_panel_dark")
    b.quad((x1, y0, 9.62), (x1, y1, 9.62), (H[1][0], y1, H[1][1]), (H[1][0], y0, H[1][1]), "hvac", tint=90); b.quad((H[2][0], y0, H[2][1]), (H[2][0], y1, H[2][1]), (H[3][0], y1, H[3][1]), (H[3][0], y0, H[3][1]), "hvac", tint=200, lod=MID)
    # small unit beside the second fan: laser tops 8.8 to 9.0, a dark top beside the large fan on 003, white in the aerial of 2025
    x0, x1, y0, y1 = 16.3, 18.1, 8.9, 9.45; zb = r.height(x0, y1) - .1; b.box(x0, x1, y0, y1, zb, 8.82, "hvac", skip="D", tint=150); b.box(x0 - .02, x1 + .02, y0 - .02, y1 + .02, 8.82, 8.86, "hvac", tint=160, lod=FINE); b.quad((x1 + .006, y0 + .06, 8.36), (x1 + .006, y1 - .06, 8.36), (x1 + .006, y1 - .06, 8.76), (x1 + .006, y0 + .06, 8.76), "louver", tint=60, lod=FINE)
    for x, y in ((10.45, 7.85), (10.0, 8.2), (11.0, 8.65)): z = r.height(x, y); b.pipe([(x, y, z - .05), (x, y, z + .2)], .05, "metal_panel_dark", n=(6, 0, 0), lod=FINE)      # small dark vents on 010


# ------------------------------------------------------------------------------------------------------------------ facades
def skin(f, u0, u1, z0, z1, mat, tint=None, y=-.003, lod=ALL):
    """Paint on the brickwork: a sheet just in front of the wall that keeps the joints of the wall."""
    P = np.array([(u0, z0), (u1, z0), (u1, z1), (u0, z1)])
    with f.on() as p: p.emit(np.c_[P[:, 0], np.full(4, y), P[:, 1]], [[0, 1, 2], [0, 2, 3]], np.broadcast_to([0, -1.0, 0], (4, 3)), (P + f.uv0) * f.uvk, mat, tint, lod=lod)


def flat_arch(f, u0, u1, z):
    """Flat arch of standing bricks, two high, leaning outward toward both ends."""
    with f.on(0, 0) as p: p.soldier(u0, u1, z, y=-.004, splay=.055); p.soldier(u0 - .055, u1 + .055, z + .2032, y=-.004, splay=.055)


def belt(w, sides, gaps=()):
    pr = Profile().to(.05, 0).to(.05, .128).to(0, .165); w.band(BELT0, pr, STONE, sides=sides, gaps=gaps, tol=(0, .02, .1), min_out=(0, 0, .2))
    for f in sides:                                                                          # joints of the stones
        n = max(1, int(round(f.L / 1.25)))
        for k in range(1, n):
            u = f.L * k / n
            if any(g[0] is f and g[1] - .1 < u < g[2] + .1 for g in gaps): continue
            with f.on(u, BELT0) as p: p.quad((-.003, -.0515, .002), (.003, -.0515, .002), (.003, -.0515, .128), (-.003, -.0515, .128), "granite_umber", lod=FINE)


def board(f, u, z, tint=90):
    """Station board painted on the brick: cream field with a teal border, one course high above and below. u: left edge of the field as you read it, z: its lower edge (a joint)."""
    W, H = 1.81, 8 * COURSE; t = .08; skin(f, u, u + W, z, z + H, "brick_whitewash", tint, y=-.007)
    for q in ((u - t, u + W + t, z - COURSE, z), (u - t, u + W + t, z + H, z + H + COURSE), (u - t, u, z, z + H), (u + W, u + W + t, z, z + H)): skin(f, *q, WIN, 170, y=-.007, lod=MID)
    with f.on(u, z) as p:
        top = H; p.letters("EMORY", .168, "paint_black", x=(.515 + 1.298) / 2, z=top - .262 - .000, y=-.012, font="DejaVu Sans", weight="bold", width=.783)
        p.letters("UNIVERSITY.GA.", .166, "paint_black", x=(.062 + 1.774) / 2, z=top - .49, y=-.012, font="DejaVu Sans", weight="bold", width=1.712)


def planks(p, x0, x1, z0, z1, y, n, mat, tint, g=.0025, d=.010):
    """Upright boards with a narrow groove between them."""
    X = np.linspace(x0, x1, n + 1)
    for k in range(n):
        t = tint + (k * 37 % 9) - 4; p.quad((X[k] + g, y, z0), (X[k + 1] - g, y, z0), (X[k + 1] - g, y, z1), (X[k] + g, y, z1), mat, tint=t, lod=FINE)
        if k < n - 1: p.quad((X[k + 1] - g, y + d, z0), (X[k + 1] + g, y + d, z0), (X[k + 1] + g, y + d, z1), (X[k + 1] - g, y + d, z1), mat, tint=0, lod=FINE)


def barn_leaf(p, x0, x1, h, *, slant=0):
    """Leaf of upright boards in a wide frame, its front at y = 0. slant: +1, -1 a diagonal brace up to the right or left; its edges read as dark lines (009, k03)."""
    s, t0, t1 = .15, .20, .20; c = SAGE; p.quad((x0, .03, 0), (x1, .03, 0), (x1, .03, h), (x0, .03, h), BARN, tint=c - 30, lod=COARSE); planks(p, x0 + s, x1 - s, .2, h - t0, .012, max(3, int(round((x1 - x0 - 2 * s) / .10))), BARN, c)
    for a, e, zz0, zz1 in ((x0, x0 + s, 0, h), (x1 - s, x1, 0, h), (x0 + s, x1 - s, 0, t1), (x0 + s, x1 - s, h - t0, h)): p.box(a, e, -.012, .03, zz0, zz1, BARN, skip="B", tint=c + 10, lod=MID)
    if slant:
        a, e = (x0 + s, x1 - s) if slant > 0 else (x1 - s, x0 + s); beam(p, (a, -.004, t1 + .06), (e, -.004, h - t0 - .06), .11, .04, BARN, tint=c + 10, ends="", lod=FINE); d = np.array([e - a, h - t0 - t1 - .12]); d /= np.linalg.norm(d); m = np.array([-d[1], d[0]]) * np.sign(slant)
        for q in (.062, -.062): o = m * q; k = m * .008; A = np.array([a, t1 + .06]) + o; C = np.array([e, h - t0 - .06]) + o; P = [(*(A - k), 0), (*(C - k), 0), (*(C + k), 0), (*(A + k), 0)]; P = [(x, .009, z) for x, z, _ in P]; p.quad(*(P if np.cross(np.subtract(P[1], P[0]), np.subtract(P[2], P[1]))[1] < 0 else P[::-1]), "paint_black", lod=FINE)


def barn_door(f, u0, u1, z0, z1):
    """Pair of board doors with diagonal braces, seen shut; a dark post stands between them (009, k03)."""
    w, h = u1 - u0, z1 - z0; f.put(Panel(w, h, DOOR, depth=.09), (u0 + u1) / 2, z0)
    with f.on((u0 + u1) / 2, z0, .030) as p: barn_leaf(p, -w / 2 + .012, -.11, h - .012, slant=1); barn_leaf(p, .11, w / 2 - .012, h - .012, slant=-1)


def sliding_door(f):
    """The wide board door of the porch (k02): one leaf of two fields that hangs in front of the brick on three iron straps with wheels. Local x runs from its north edge to the south."""
    W, H, y = 2.10, 2.095, -.055; c = 30
    with f.on(f.u_of(XW, 6.77), DECK + .02) as p:
        p.quad((0, -.030, 0), (W, -.030, 0), (W, -.030, H), (0, -.030, H), BARN, tint=120, lod=MID); p.quad((0, -.06, 0), (W, -.06, 0), (W, -.06, H), (0, -.06, H), BARN, tint=c, lod=FAR)
        for a, e in ((0, .20), (.97, 1.21), (1.90, W)): p.box(a, e, y, -.004, 0, H, BARN, skip="B", tint=c, lod=MID)
        for a, e in ((.20, .97), (1.21, 1.90)):
            planks(p, a, e, .22, 1.905, -.038, 8, BARN, c - 8); p.box(a, e, y, -.03, 0, .22, BARN, skip="BLR", tint=c, lod=MID); p.box(a, e, y, -.004, 1.905, H, BARN, skip="BLR", tint=c, lod=MID)
            for x, z in ((a + .06, 2.03), (a + .11, 1.985), (a + .42, 2.02), (e - .06, 2.03)): p.disc(x, y, z, .013, .010, "aluminium", 6)
        for x in (.085, 1.05, 1.995):
            p.box(x - .045, x + .045, y - .064, y, 1.795, H, DOOR, skip="B", tint=60, lod=FINE); p.box(x - .038, x + .038, y - .078, y - .064, 1.795, 2.31, "paint_black", skip="B", lod=MID)
            for z in (1.86, 2.02): p.disc(x, y - .078, z, .016, .014, "paint_black", 6)
            with p.at(x, y - .06, 2.31, tilt=(90, 0)) as q:                                  # wheel with three rims
                q.revolve(Profile(.060, 0).to(.060, .062), "paint_black", n=(12, 0, 0), lod=FINE)
                for k in range(3): q.revolve(Profile(.090, .002 + k * .026).to(.097, .006 + k * .026).to(.097, .012 + k * .026).to(.090, .016 + k * .026), "paint_black", n=(16, 0, 0), lod=FINE)
                q.revolve(Profile(.095, 0).to(.095, .07), "paint_black", n=(0, 8, 0), lod=(1,)); q.revolve(Profile(.016, .068).to(.016, .09), "bronze_dark", n=(6, 0, 0), lod=FINE)


def calm(b, mat):
    """Shrinks the drawing of a material on all its faces to a spot between two joints: what is left is its plain colour. Used where the kit has the right colour only as a paving."""
    m = mat_id(mat)
    for g in b.geo:
        for i, (T, E) in enumerate(zip(g.T, g.E)):
            k = E[:, 0] == m
            if k.any(): T = T.copy(); T[k] = .15 + .1 * (T[k] - T[k].min(0)); g.T[i] = T


def round_sign(p, r, d, lines, *, edge="paint_black", rim=0.0, rivets=0):
    """Round board that stands d out of the plane y = 0: its edge, a rim with rivets if there is one, raised letters. lines = (text, capital height, z, width)."""
    n = 40; t = np.arange(n) * 2 * np.pi / n; q0 = r - rim; disc = lambda k: np.c_[np.cos(t[::k]) * q0, np.full(len(t[::k]), -d + (.008 if rim else 0)), np.sin(t[::k]) * q0]
    with p.at(0, 0, 0, tilt=(90, 0)) as q:
        q.revolve(Profile(r, 0).to(r, d), edge, n=(n, 16, 0), caps=False, lod=MID)
        if rim: q.revolve(Profile(r, d).to(q0, d).to(q0, d - .008), "paint_charcoal", n=(n, 0, 0), caps=False, lod=FINE)
    p.poly(disc(1), "paint_black", lod=FINE); p.poly(disc(3) * [1 + rim / q0, 1, 1 + rim / q0], "paint_black", lod=(1,))   # not the glossy sign_dark: at night the whole board became the mirror image of the porch lamp and its words were lost
    for k in range(rivets): a = 2 * np.pi * (k + .5) / rivets; p.disc(np.cos(a) * (r - rim * .45), -d, np.sin(a) * (r - rim * .45), .008, .006, "aluminium", 6)
    for text, h, z, w in lines: p.letters(text, h, "paint_white", z=z, y=-d + (.006 if rim else -.002), font="DejaVu Sans", weight="bold", width=w)


SIGN = [("THE", .11, .235, .26), ("DEPOT", .20, -.045, .74), ("COFFEE", .125, -.28, .56)]


def windows(b, w):
    frame = dict(mat=WIN, glass="glass_window", use="hall")
    W1 = Window(.664, 1.068, Sash(1, 1, 1, stile=.05, rail=.04, foot=.075), depth=.115, frame=.045, frame_out=.07, **frame); f = w[2]                          # the wooden frames stand 4 to 5 cm behind the brick (002, k01)
    for k in range(4):                                                                       # four pairs to the road, one stone sill under each
        x = 22.601 + k * 2.245 - BX0
        for d in (0, .664 + .264): f.put(W1, x + d + .332, 5.167, room=40 + k, tint=LIGHT)
        with f.on(x, 0) as p: p.box(-.09, 2 * .664 + .264 + .09, -.052, .09, 5.002, 5.167, STONE, skip="B", fall=.022, lod=MID)
    with f.on() as p: p.soldier(.0, f.L, 6.235 + .003, y=-.0035)                             # standing bricks along the whole front
    W2 = Window(1.21, 1.87, Sash(4, 2, 2, stile=.05, rail=.04, foot=.09), depth=.10, frame=.07, frame_out=.06, **frame); W2.extra = lambda p: p.box(-.58, .58, .01, .10, 0, .10, WIN, skip="B", fall=.03, lod=FINE)
    e = w[5]
    for k, y in enumerate((3.676, 7.925)): u = e.u_of(XE, y); e.put(W2, u, BELT, room=50 + k, tint=LIGHT); flat_arch(e, u - .605, u + .605, 6.189)
    n = w[6]
    for k, x in enumerate((34.955, 30.33)): u = n.u_of(x, YN); n.put(W2, u, BELT, room=52 + k, tint=LIGHT); flat_arch(n, u - .605, u + .605, 6.189)
    n = w[10]; u = n.u_of(21.90, YN); n.put(W2, u, BELT, room=55, tint=LIGHT); flat_arch(n, u - .605, u + .605, 6.189)
    W3 = Window(1.297, 1.87, Sash(4, 2, 2, stile=.05, rail=.04, foot=.09), depth=.10, frame=.07, frame_out=.06, **frame); W3.extra = W2.extra; n = w[8]
    for x in (26.188, 27.692): u = n.u_of(x, NYF); n.put(W3, u, BELT, room=56, tint=LIGHT); flat_arch(n, u - .6485, u + .6485, 6.189)
    W4 = Window(.62, 1.87, Sash(2, 2, 2, stile=.05, rail=.04, foot=.09), depth=.10, frame=.06, frame_out=.06, **frame)
    for f in (w[7], w[9]): u = f.u_of(NX0, NYF - .42 - .31); f.put(W4, u, BELT, room=56, tint=LIGHT); flat_arch(f, u - .31, u + .31, 6.189)


class Entrance(Door):
    """Main door of 2016 in its old opening, measured on 002: one leaf between two narrow side lights, all with panels below, four panes above. x from the middle of the opening, z from its foot."""
    LEAF, LOW1, LOW2 = (1.067, 1.927), (.582, .877), (.200, .472)
    def __init__(self): super().__init__(1.60, 6.225 - FL + .012, leaves=1, leaf=Leaf("gp", (.5,)), mat=DOOR, depth=.045, frame=.06, use="lobby", reader=False)
    def _fields(self, p, x0, x1, z1, sl, sr, F, y):
        """Leaf or side light: stiles sl and sr wide, F = fields from above as (foot, head)."""
        m = self.mat; a, e = x0 + sl, x1 - sr; yb = y + .03; p.mbar(x0 + sl / 2, .01, x0 + sl / 2, z1, sl, y, yb, m); p.mbar(x1 - sr / 2, .01, x1 - sr / 2, z1, sr, y, yb, m); Z = [(.01, F[-1][0])] + [(F[k + 1][1], F[k][0]) for k in range(len(F) - 1)][::-1] + [(F[0][1], z1)]
        for u, v in Z: p.mbar(a, (u + v) / 2, e, (u + v) / 2, v - u, y, yb, m)
        p.panes([a, e], F[0], yb, self.glass)
        for u, v in F[1:]:
            q = min(.035, (e - a) / 4); p.frame(a, e, u, v, .012, y - .006, yb, m, lod=FINE); p.quad((a, yb - .004, u), (e, yb - .004, u), (e, yb - .004, v), (a, yb - .004, v), m, lod=FINE); p.frame(a + q, e - q, u + q, v - q, .004, yb - .012, yb - .004, m, lod=FINE)
    def fill(self, p, mat):
        m, a, H, y = self.mat, .80, self.h, .045; F = (self.LEAF, self.LOW1, self.LOW2); T = (2.212, H - .085)
        p.frame(-a, a, 0, H, (.055, .05, 0, .085), y, y + .09, m, lod=FINE); p.mbar(-.745, 2.147, .75, 2.147, .13, y + .002, y + .09, m); p.mbar(-.745, 2.215, .75, 2.215, .022, y - .012, y + .03, m, ends=True)
        for x in (-.46, .56): p.mbar(x, 0, x, 2.082, .06, y + .001, y + .09, m)
        X = [-.745, -.34, .05, .41, .75]; p.panes(X, T, y + .06, self.glass); [p.mbar(x, T[0], x, T[1], .035, y + .02, y + .06, m) for x in X[1:-1]]
        self._fields(p, -.745, -.49, 2.082, .05, .105, F, y + .02); self._fields(p, .59, .75, 2.082, .05, .02, F, y + .02); self._fields(p, -.427, .527, 2.080, .147, .160, F, y + .035)
        p.box(.425, .475, y + .023, y + .035, .79, 1.12, "bronze_dark", skip="B", lod=FINE); p.pipe([(.45, y + .03, 1.03), (.45, y - .02, 1.01), (.45, y - .025, .90), (.45, y + .03, .84)], .012, "bronze_dark", n=(6, 0, 0), caps=False, lod=FINE); p.disc(.45, y + .023, 1.085, .015, .008, "aluminium", 8)
        for z in (.22, .98, 1.75): p.box(-.44, -.415, y + .015, y + .035, z, z + .10, "bronze_dark", skip="B", lod=FINE)
        p.quad((-.03, y + .054, 1.09), (.18, y + .054, 1.09), (.18, y + .054, 1.387), (-.03, y + .054, 1.387), "paint_white", lod=FINE)                                                        # a sheet of paper behind the glass, as in 002 and k03
        p.box(-a + .03, a - .03, y - .01, y + .13, 0, .014, "bronze_dark", skip="BD", lod=FINE)
        p.quad((-a, y + .055, 0), (a, y + .055, 0), (a, y + .055, H), (-a, y + .055, H), m, lod=(1,)); [p.quad((u, y, v), (x, y, v), (x, y, z), (u, y, z), self.glass, lod=(1,)) for u, x, v, z in ((-.70, .71, *T), (-.28, .367, *self.LEAF), (-.695, -.595, *self.LEAF), (.64, .73, *self.LEAF))]
        p.quad((-a, 0, 0), (a, 0, 0), (a, 0, H), (-a, 0, H), self.glass, lod=FAR); p.mark("door", 0, 0, 0, w=1.0, button=False, reader=False, glass=True, h=self.h)


def entrance(b, w):
    f = w[4]; u = f.u_of(33.92, YS); f.put(Entrance(), u, FL - .012, tint=60); flat_arch(f, u - .80, u + .80, 6.225)
    with f.on(32.33 - BX1, 4.95) as p: p.plaque(.33, .40, mat="bronze_dark"); p.box(-.165, .165, -.024, -.018, .175, .20, "bronze_ochre", skip="B", lod=FINE)
    with f.on(36.17 - BX1, 4.86) as p: p.plaque(.26, .31, mat="paint_white"); p.quad((-.12, -.0195, -.05), (.12, -.0195, -.05), (.12, -.0195, .08), (-.12, -.0195, .08), "paint_hospital", lod=FINE)
    # round sign that hangs across the walk from the boards
    x, y, z, r = 33.55, 1.12, 6.40, .61
    for rot, s in ((90, 1), (-90, -1)):
        with b.at(x, y, z, rot=rot) as p: round_sign(p, r, .095, SIGN, edge="metal_pewter")
    for d in (-.31, .31): t = soffit_z(y + d); b.box(x - .012, x + .012, y + d - .03, y + d + .03, z + np.sqrt(r * r - d * d) - .02, t + .02, "paint_black", skip="TD", lod=FINE)
    # second green door, on the landing between deck and bay
    f = w[0]; D2 = Door(.93, 6.22 - LOW - .02, leaves=1, leaf=Leaf("gp", (.56,), stile=.12, kick=.18, handle="lever", hmat="bronze_dark"), transom=.42, mat=DOOR, depth=.12, frame=.055, use="lobby", kind="exit", reader=False)
    u = f.u_of(21.465, YS); f.put(D2, u, LOW + .02, tint=60); flat_arch(f, u - .465, min(u + .465, f.L - .12), 6.22)


def track_side(b, w):
    """Old doors of the track side, shut: nothing but ballast in front of them today."""
    n = w[6]; g = 3.74; D3 = Door(1.58, 6.19 - g, leaves=2, leaf=Leaf("pp", (.5,), handle=None, stile=.11, kick=.14, plate=False, closer=False), transom=.50, transom_cols=4, mat=DOOR, depth=.12, mark=False, use="hall", reader=False); u = n.u_of(32.61, YN); n.put(D3, u, g, tint=60); flat_arch(n, u - .79, u + .79, 6.19)
    n = w[10]; D4 = Door(1.0, 6.19 - g, leaves=1, leaf=Leaf("gp", (.5,), handle="knob", hmat="bronze_dark", stile=.12, kick=.16, plate=False), transom=.50, transom_cols=3, mat=DOOR, depth=.12, mark=False, use="hall", reader=False); u = n.u_of(23.96, YN); n.put(D4, u, g, tint=60); flat_arch(n, u - .5, u + .5, 6.19)
    barn_door(n, n.u_of(15.37, YN), n.u_of(13.38, YN), DECK, 6.38)
    for f, u, g in ((w[6], w[6].u_of(32.61, YN), 1.72), (n, n.u_of(23.96, YN), 1.14)):
        with f.on(u, 3.74) as p: p.box(-g / 2, g / 2, -.10, .02, -.14, -.006, "step_concrete", skip="B", lod=MID)


# ------------------------------------------------------------------------------------------------------------------ porch
def pendant(b, x, y, z, top, *, r=.19, tint=None):
    """Lamp with a dark metal shade on a rod: z = lower rim of the shade."""
    b.pipe([(x, y, z + .20), (x, y, top)], .010, "paint_black", n=(5, 0, 0), lod=FINE)
    with b.at(x, y, z) as p:
        p.revolve(Profile(r, 0).to(r * .93, .035).to(.055, .15).to(.045, .24).to(.0, .245), "paint_black", n=(16, 6, 0), lod=MID, caps=False); p.revolve(Profile(.045, .148).to(r * .90, .037).to(r - .0015, 0), "paint_white", n=(16, 0, 0), lod=FINE, caps=False)
        p.revolve(Profile(0, -.012).curve(.05, .05, True, 3).to(.03, .11), "lamp_glow", n=(8, 0, 0), lod=FINE, caps=False); p.poly([(.05 * np.cos(t), .05 * np.sin(t), .146) for t in np.linspace(0, -2 * np.pi, 17)[:-1]], "paint_white", lod=FINE); p.mark("light", 0, 0, 0)


def ceiling_fan(b, x, y, a0):
    """Fan in the middle of the porch: long rod, three slim grey blades (the end of one is seen on k02; if the axle stands in the middle, its tip is a metre away from it), small lamp below."""
    z = 6.90; b.pipe([(x, y, z + .10), (x, y, CEIL)], .014, "paint_black", n=(6, 3, 0)); b.box(x - .06, x + .06, y - .06, y + .06, CEIL - .05, CEIL, "paint_black", skip="T", lod=FINE)
    with b.at(x, y, z) as p:
        p.revolve(Profile(.045, -.10).to(.10, -.085).to(.115, -.03).to(.115, .04).to(.05, .10), "metal_panel_dark", n=(16, 6, 0), lod=MID); p.revolve(Profile(0, -.17).curve(.075, .045, True, 4).to(.075, -.095), "lamp_glow", n=(12, 0, 0), lod=FINE, caps=False); p.mark("light", 0, 0, -.17)
        B = [(.10, -.035, .004), (.36, -.070, .018), (.64, -.075, .020), (.86, -.045, .012), (1.0, .035, -.004), (.84, .035, -.006), (.56, .036, -.010), (.28, .040, -.012), (.10, .035, -.006)]
        for k in range(3):
            with p.at(rot=a0 + 120 * k, lod=MID) as q: q.poly(B, "metal_panel_light", tint=120); q.poly([(u, v, t - .008) for u, v, t in B][::-1], "metal_panel_light", tint=90); [q.quad((*c[:2], c[2] - .008), (*d[:2], d[2] - .008), d, c, "metal_panel_light", tint=100, lod=FINE) for c, d in zip(B, B[1:] + B[:1])]


def globe_sign(b):
    """Cream ball with the name of the house, hung in the corner of the porch."""
    x, y, z, r = 1.17, 1.62, 6.25, .34; b.pipe([(x, y, z + r - .01), (x, y, soffit_z(x) + .02)], .014, "paint_black", n=(6, 0, 0), lod=FINE)
    with b.at(x, y, z) as p:
        t = np.linspace(-90, 90, 11); pr = Profile(0, -r)
        for a in t[1:]: pr = pr.to(r * np.cos(np.radians(a)), r * np.sin(np.radians(a)))
        pr.s = [True] * len(pr.p); p.revolve(pr, "paint_cream", n=(24, 10, 0), caps=False, lod=MID, tint=150); p.revolve(Profile(.05, r - .02).to(.05, r + .03).to(0, r + .035), "paint_black", n=(8, 0, 0), lod=FINE)
        for face in (-48, 132):                                                              # read from the crossing, and from the porch
            for word, zz, h, step in (("THE", .045, .125, 19.0), ("DEPOT", -.145, .15, 18.5)):
                e = np.degrees(np.arcsin((zz + h / 2) / r))
                for k, ch in enumerate(word):
                    az = face + (k - (len(word) - 1) / 2) * step / np.cos(np.radians(e)) * .92
                    with p.at(rot=az) as q:
                        with q.at(0, -r * np.cos(np.radians(e)), r * np.sin(np.radians(e)), tilt=(-e, 0)) as g: g.letters(ch, h, "paint_black", z=-h / 2, y=-.007, font="DejaVu Sans", weight="bold", width=.078 if ch != "T" else .085)


def porch(b, w):
    for x, y, D in ((PX0, PYS, ((1, 0), (0, 1))), (PX0, PYM, ((0, 1), (0, -1))), (PX0, PYN, ((1, 0), (0, -1))), (PX1, PYS, ((1, 0), (-1, 0))), (PX1, PYN, ((1, 0), (-1, 0)))):
        a = .0975; b.box(x - a, x + a, y - a, y + a, DECK, BEAM + .01, TIMBER, skip="TD", tint=DARK, collide=True, lod=ALL)
        for d in D: brace(b, x, y, *d)
    for y in (PYS, PYN): beam(b, (PX0 - .1, y, 7.655), (XW, y, 7.655), .20, .25, ends="a", skip="T", lod=ALL)
    beam(b, (PX0, PYS + .1, 7.655), (PX0, PYN - .1, 7.655), .20, .25, ends="", skip="T", lod=ALL)
    c = np.array(rect(PX0 + .1, PYS + .1, XW, PYN - .1)); b.poly(np.c_[c, np.full(4, CEIL)][::-1], TIMBER, tint=128)
    for y in np.arange(PYS + .1 + .0725, PYN - .1, .0725): b.quad((PX0 + .1, y - .003, CEIL - .0015), (PX0 + .1, y + .003, CEIL - .0015), (XW, y + .003, CEIL - .0015), (XW, y - .003, CEIL - .0015), "paint_black", lod=FINE)
    w.band(CEIL - .065, Profile().cavetto(.05, .05).to(.055, .065), TIMBER, sides=[w[11]], lod=FINE, tint=160)
    f = w[11]; u = lambda y: f.u_of(XW, y); board(f, u(6.65), 6.510, tint=40)
    sliding_door(f)
    with f.on(u(3.27), 6.46) as p: round_sign(p, .675, .048, [(t, h * 1.2, z * 1.2, q * 1.2) for t, h, z, q in SIGN], rim=.045, rivets=24)
    ceiling_fan(b, 4.80, 5.75, -39); globe_sign(b)
    for m, x, y, dx, dy, dz, L, R in (("metal_panel_light", 7.10, 2.75, .5, .1, -1.0, .24, .112), ("paint_charcoal", 6.50, 3.38, 1.33, -.11, -1.1, .30, .10)):      # two spot lights under the boards (k02); the dark one lights the round sign
        b.box(x - .05, x + .05, y - .05, y + .05, CEIL - .03, CEIL, "paint_ivory", skip="T", lod=FINE)
        with b.at(x, y, CEIL - .05, rot=float(np.degrees(np.arctan2(-dx, dy))), tilt=(float(np.degrees(np.arctan2(np.hypot(dx, dy), -dz))), 0), lod=FINE) as q:
            c = lambda r, z, k=14: [(r * np.cos(t), r * np.sin(t), z) for t in np.linspace(0, -2 * np.pi, k + 1)[:-1]]; pr = Profile(R, -L).to(R * .92, -L * .86).to(R * .70, -L * .60).to(R * .42, -L * .32).to(.024, -.03).to(.016, .02); pr.s = [False] + [True] * 5; q.revolve(pr, m, n=(14, 0, 0), caps=False); q.poly(c(R * .985, -L + .003), "paint_grey", tint=60); q.poly(c(R * .45, -L - .001, 10), "lamp_glow")


def chair(p, tint=128):
    """Aluminium garden chair with slats, seen from the front; seat at .45."""
    m = "aluminium"; a = .21
    for s in (-1, 1): p.pipe([(s * a, .0, 0), (s * a * .95, .06, .44), (s * a * .95, .40, .45), (s * a * .9, .47, .84)], .011, m, n=(5, 0, 0), lod=FINE); p.pipe([(s * a, .45, 0), (s * a * .95, .36, .44)], .011, m, n=(5, 0, 0), lod=FINE)
    for k in range(4): p.box(-.20, .20, .04 + k * .09, .105 + k * .09, .445, .458, m, lod=FINE)
    for k in range(3): z = .56 + k * .095; y = .425 + k * .018; p.box(-.19, .19, y, y + .012, z, z + .065, m, lod=FINE)
    p.box(-.2, .2, .04, .4, .44, .46, m, skip="D", lod=(1,)); p.box(-.19, .19, .43, .45, .55, .84, m, lod=(1,)); p.mark("seat", 0, .20, .46, d=(0, -1, 0))


def table(p, r=.36):
    p.revolve(Profile(.02, .70).to(r, .70).to(r, .73).to(0, .73), "aluminium", n=(18, 8, 0), lod=MID, caps=False); p.pipe([(0, 0, .02), (0, 0, .70)], .03, "paint_black", n=(8, 0, 0), lod=FINE)
    for k in range(4):
        with p.at(rot=45 + 90 * k, lod=FINE) as q: q.box(0, .27, -.02, .02, 0, .03, "paint_black", skip="LD")
    p.collide_box(-r * .8, r * .8, -r * .8, r * .8, 0, .73)


def deck(b):
    from shapely.geometry import Polygon
    x0, x1, y0, y1 = 1.75, 18.50, -.38, 11.50; xl, yr = .66, 10.0                            # its west edge lies under the porch posts; at the north-west corner a landing one ramp wide joins it (007 and 008 crossed: +-0.05 m)
    R = [(x0, y0), (x1, y0), (x1, YS), (XW, YS), (XW, YN), (XW, y1), (xl, y1), (xl, yr), (x0, yr)]; q = np.array(R)
    b.poly(np.c_[q, np.full(len(q), DECK)], BOARD, uv=q[:, ::-1], tint=150)
    for a in ((x0, y0, x1, YS), (x0, YS, XW, y1), (xl, yr, x0, y1)): (xa, ya, xb, yb) = a; b.collide_quad((xa, ya, DECK), (xb, ya, DECK), (xb, yb, DECK), (xa, yb, DECK))
    # its sides: a plank and timbers laid on each other, down into the ground
    for A, C in ((R[0], R[1]), (R[1], (x1, YS)), ((XW, YN - .05), (XW, y1)), ((XW, y1), (xl, y1)), ((xl, y1), (xl, yr)), (R[8], R[0])):
        A, C = np.array(A, float), np.array(C, float); d = (C - A) / np.linalg.norm(C - A); o = np.array([d[1], -d[0]]); A, C = A - d * .02, C + d * .02
        b.quad((*(A + o * .02), DECK - .04), (*(C + o * .02), DECK - .04), (*(C + o * .02), DECK), (*(A + o * .02), DECK), BOARD, tint=140, lod=MID, uv=np.array([(0, 0), (0, 9), (.1, 9), (.1, 0)])); b.quad((*A, DECK), (*(A + o * .02), DECK), (*(C + o * .02), DECK), (*C, DECK), BOARD, tint=150, lod=FINE)
        for k in range(5):
            z = DECK - .04 - .20 * k; s = .012 * (k % 2); a, c = A + o * -.06, C + o * -.06; beam(b, (*(a - o * s), z - .10), (*(c - o * s), z - .10), .12, .188, SIDE, tint=(96, 108, 88, 100, 92)[k], skip="L", lod=FINE)
        b.quad((*A, DECK - 1.05), (*C, DECK - 1.05), (*C, DECK - .04), (*A, DECK - .04), SIDE, tint=70, lod=COARSE); b.quad((*(A - o * .02), DECK - 1.05), (*(C - o * .02), DECK - 1.05), (*(C - o * .02), DECK), (*(A - o * .02), DECK), "shadow_void", lod=FINE)
        P_ = [(*A, DECK - 1.05), (*C, DECK - 1.05), (*C, DECK), (*A, DECK)]; b.collide_quad(*P_)
    b.shadow_box(x0, x1, y0, YS, DECK - .9, DECK); b.shadow_box(x0, XW, YS, y1, DECK - .9, DECK)

    def rail(a, c, posts, top=1.11, foot=-.25, bars=4, lod=MID):
        """Steel rail outside the edge: bars on square posts; a, c = its line at the level of the floor."""
        a, c = np.asarray(a, float), np.asarray(c, float); L = np.linalg.norm((c - a)[:2]); u = np.array([0, 0, 1.0])
        for k in range(bars): h = top - k * .275; b.pipe([a + u * h, c + u * h], .021 if k == 0 else .017, STEEL, n=(6 if k == 0 else 5, 3 if k == 0 else 0, 0), lod=lod)
        for t in posts:
            p = a + (c - a) * (t / L)
            with b.at(*p, rot=float(np.degrees(np.arctan2(c[1] - a[1], c[0] - a[0])))) as g: g.box(-.025, .025, -.025, .025, foot, top, STEEL, skip="D", lod=MID)
        b._fence_collide(a, c, top)
    Y, X = -.43, 1.70; N = y1 + .05; rail((X, Y, DECK), (18.45, Y, DECK), [x - X for x in (2.2, 4.25, 6.3, 8.2, 10.2, 12.2, 14.25, 16.3, 18.4)])
    rail((X, yr, DECK), (X, Y, DECK), [yr - y for y in (9.86, 7.90, 5.97, 4.01, 2.10, .16)], top=1.13); rail((xl - .05, N, DECK), (xl - .05, yr, DECK), [.05, N - yr], top=1.02); rail((XW + .05, N, DECK), (xl - .05, N, DECK), np.linspace(.05, XW + .1 - xl, 5)[:-1])
    rail((XW + .05, YN + .08, DECK), (XW + .05, N, DECK), [0]); rail((18.45, .82, DECK), (18.45, YS - .06, DECK), [0, .95])
    # steps at the east end, down to the landing
    n, rise, run, wd = 4, (DECK - LOW) / 4, .29, 1.20; ym = y0 + wd / 2
    with b.at(x1 + .012, ym, DECK, rot=90) as p: p.steps(wd, n, rise=rise, run=run, mat=BOARD, nosing=.02, side_mat=SIDE, below=.3)
    e = x1 + (n - 1) * run + .12
    for y in (y0 + .03, y0 + wd - .03): rail((x1, y, DECK), (e, y, LOW), [np.hypot(e - x1, 0)], top=1.06, foot=0, bars=4)
    # sloping walk along the west end, from the landing down to the crossing
    ye, ze = 1.30, 3.55; L = yr - ye; xo, xi = xl, x0
    T = np.array([(xo, yr), (xo, ye), (xi, ye), (xi, yr)]); Z = np.array([DECK, ze, ze, DECK]); b.poly(np.c_[T, Z], BOARD, uv=np.c_[T[:, 1], T[:, 0]], tint=140); b.collide_quad(*np.c_[T, Z])
    b.poly([(xo, yr, 3.0), (xo, ye, 3.0), (xo, ye, ze), (xo, yr, DECK)], SIDE, tint=70, lod=ALL, uv=np.array([(0, 0), (0, L), (ze - 3, L), (1.16, 0)])); b.poly([(xo, ye, 3.0), (xi, ye, 3.0), (xi, ye, ze), (xo, ye, ze)], SIDE, tint=70)
    from shapely.geometry import box as area
    under = Polygon([(yr, 3.0), (yr, DECK - .06), (ye, ze - .06), (ye, 3.0)])                # its outer side: planks laid on each other, cut along the slope, and a board under the walk
    for k in range(6):
        g = under.intersection(area(0, DECK - .24 - .2 * k, 11, DECK - .05 - .2 * k))
        if g.is_empty or g.geom_type != "Polygon": continue
        x = xo - .03 + .010 * (k % 2); q = np.array(g.exterior.coords)[:-1]; q = q if g.exterior.is_ccw else q[::-1]; b.poly([(x, y, z) for y, z in q[::-1]], SIDE, tint=(100, 90, 104, 94, 98, 92)[k], uv=np.c_[q[::-1, 1], q[::-1, 0]], lod=MID)
    b.poly([(xo - .03, ye, 3.0), (xo, ye, 3.0), (xo, ye, ze), (xo - .03, ye, ze)], SIDE, tint=70, lod=MID)
    beam(b, (xo - .035, yr, DECK - .05), (xo - .035, ye, ze - .05), .07, .12, SIDE, tint=112, ends="b", lod=MID)
    rail((xo - .05, yr, DECK), (xo - .05, 1.36, 3.41), [yr - y for y in (7.84, 5.69, 3.53, 1.36)], top=1.02, foot=-.3)
    b.collide_quad((xo, yr, 3.0), (xo, ye, 3.0), (xo, ye, ze), (xo, yr, DECK))


def units(b):
    """Two condensers and a low screen of boards that stand on the ground before the ramp (007 and 008 crossed); the green cabinet and the yellow posts beside them are things of the campus, not of the house."""
    x0, x1, z0, z1 = -1.2, -.12, 3.47, 4.24
    for y in (5.52, 7.70):
        w, c = 2.1, y + 1.05; b.box(x0, x1, y, y + w, 3.2, z1 - .05, "paint_grey", skip="D", tint=112, lod=ALL, collide=True); b.box(x0 - .03, x1 + .03, y - .02, y + w + .02, z1 - .05, z1, "paint_grey", tint=128, lod=MID)
        for s in (-1, 1):                                                                    # the coils sit in slanted recesses at both ends
            q = [(x0 - .004, c + s * k, z) for k, z in ((.42, z0 + .12), (1.0, z0 + .12), (1.0, z1 - .09), (.68, z1 - .09))]; b.poly(q if s < 0 else q[::-1], "shadow_void", lod=MID)
        b.box(x0 - .02, x1, y, y + w, 3.2, z0 + .06, "paint_grey", skip="DTB", tint=84, lod=FINE)
    P = [np.array(p) for p in ((-2.42, 3.85), (-2.48, 3.15), (-1.90, 2.96))]
    for A, C in zip(P, P[1:]):
        d = C - A; L = np.hypot(*d); d = d / L; o = np.array([d[1], -d[0]]); n = max(3, int(round(L / .1)))
        for i in range(n): e, f = A + d * (L * i / n + .004), A + d * (L * (i + 1) / n - .004); prism(b, e, f, o * .02, 3.2, 4.14 + .01 * (i % 2), (150, 166, 142, 158)[i % 4], FINE)
        prism(b, A, C, o * .02, 3.2, 4.15, 150, (1,))
    for q in P: b.box(q[0] - .04, q[0] + .04, q[1] - .04, q[1] + .04, 3.2, 4.19, SIDE, skip="D", tint=140, lod=FINE)


def prism(b, a, c, o, z0, z1, tint, lod):
    """One upright board from a to c in plan, 2 |o| thick."""
    r = [a - o, c - o, c + o, a + o]; r = r if (r[1][0] - r[0][0]) * (r[2][1] - r[0][1]) - (r[1][1] - r[0][1]) * (r[2][0] - r[0][0]) > 0 else r[::-1]
    for i in range(4): p, q = r[i], r[(i + 1) % 4]; b.quad((*p, z0), (*q, z0), (*q, z1), (*p, z1), SIDE, tint=tint, lod=lod)
    b.poly([(*p, z1) for p in r], SIDE, tint=tint, lod=lod)


def freight(b, w):
    """South wall of the freight room, behind the deck: board doors and the counter in front of them."""
    f = w[0]; barn_door(f, 13.28 - XW, 15.31 - XW, DECK, 6.38)
    with f.on(13.875 - XW, DECK) as p:
        a, d = 1.175, .36; p.box(-a, a, -d, -.10, 0, .90, DOOR, skip="BTD", tint=200, lod=MID, collide=True); p.box(-a - .05, a + .05, -d - .06, -.06, .90, .94, "wood_weathered", tint=128, lod=MID)
        for s in (-1, 1): x = s * a / 2; [beam(p, (x - t * .50, -d - .008, .07), (x + t * .50, -d - .008, .85), .10, .016, DOOR, tint=255, ends="", lod=FINE) for t in (s,)]
        for x0, x1, z0, z1 in ((-a, a, 0, .09), (-a, a, .80, .90), (-a, -a + .10, .09, .80), (-.05, .05, .09, .80), (a - .10, a, .09, .80)): p.box(x0, x1, -d - .018, -d, z0, z1, DOOR, skip="B", tint=255, lod=FINE)
    for x in (9.3, 14.2, 20.4): pendant(b, x, 1.16, 6.40, soffit_z(1.16) + .02)


# ------------------------------------------------------------------------------------------------------------------ ground
def landings(b):
    """Floor before the green side door and the long concrete walk that sinks to the main entrance, with its kerbs and pipe rails."""
    def floor(ring, z, mat=PAVE, tint=None, skirt=.5):
        q = np.asarray(ring, float); Z = np.broadcast_to(np.asarray(z, float), (len(q),)); b.poly(np.c_[q, Z], mat, tint=tint)
        for i in range(1, len(q) - 1): b.collide(np.c_[q, Z][[0, i, i + 1]], [[0, 1, 2]])
        for i in range(len(q)): j = (i + 1) % len(q); b.quad((*q[i], Z[i] - skirt), (*q[j], Z[j] - skirt), (*q[j], Z[j]), (*q[i], Z[i]), mat, tint=tint, lod=FINE)
    kerb = "step_concrete"
    def wall(a, c, za, zc, t=.15, down=.7, lod=MID, col=True):
        """Low concrete kerb between two plan points, its top from za to zc."""
        a, c = np.asarray(a, float), np.asarray(c, float); d = (c - a) / np.linalg.norm(c - a); o = np.array([d[1], -d[0]]) * t / 2; A = [(*(a + o), za), (*(c + o), zc), (*(c - o), zc), (*(a - o), za)]; b.poly(A, kerb, tint=110, lod=lod); G = [(x, y, z - down) for x, y, z in A]
        for i in range(4): j = (i + 1) % 4; b.quad(G[i], G[j], A[j], A[i], kerb, tint=110, lod=lod); col and b.collide_quad(G[i], G[j], A[j], A[i])
    # side door: level with the pavement, .55 below the deck
    y0 = -1.30; floor([(19.42, y0), (21.33, y0), (21.33, BYF), (BX0, BYF), (BX0, YS), (18.5, YS), (18.5, .84), (19.42, .84)], LOW)
    wall((21.40, y0), (21.40, BYF + .05), 3.66, 3.86); wall((21.40, BYF - .02), (BX0, BYF - .02), 3.86, 3.88); wall((19.35, -.42), (19.35, y0), 3.86, 3.66)
    m, r = STEEL, .021
    for h in (1.02, .72, .42): b.pipe([(21.40, y0 - .06, LOW + h), (21.40, .30, LOW + h)], r if h > 1 else .017, m, n=(6, 3 if h > 1 else 0, 0))
    for y in (y0 - .06, -.55, .30): b.box(21.375, 21.425, y - .025, y + .025, LOW - .2, LOW + 1.02, m, skip="D", lod=MID)
    b._fence_collide(np.array([21.40, y0, LOW]), np.array([21.40, .30, LOW]), 1.02)
    # main entrance: the recess lies .25 below the pavement; the walk sinks to it from the east at 1 : 15
    z0 = FL - .02; xa, xb, zb = 36.60, 43.20, 3.90; yi, yo = .60, 1.92; zw = lambda x: z0 + (zb - z0) * np.clip((x - xa) / (xb - xa), 0, 1)
    floor([(BX1, yi), (33.56, yi), (33.56, .80), (34.62, .80), (34.62, yi), (xa, yi), (xa, yo), (XE, yo), (XE, YS), (BX1, YS)], z0); floor([(xa, yi), (xb, yi), (xb, yo), (xa, yo)], [z0, zb, zb, z0])
    floor([(33.56, -.42), (34.62, -.42), (34.62, .80), (33.56, .80)], [3.73, 3.74, z0, z0])                                     # short slope from the pavement, beside the bed
    wall((34.55, .525), (41.45, .525), 3.71, 3.80); wall((41.45, .525), (xb, .525), 3.80, zb, down=.3, col=False); wall((41.0, 1.995), (XE + .05, 1.995), 3.81, 3.74)
    wall((33.53, .57), (BX1, .525), 3.86, 3.88); wall((33.53, -.62), (33.53, .62), 3.80, 3.86)                          # kerb of the flower bed in front of the bay
    zs = lambda x: 4.20 + (x - 36.26) * .080; X = (37.55, 38.80, 40.05, 41.3); y = .54
    b.pipe([(36.30, y, zs(36.3) - .42), (36.26, y, zs(36.26) - .38), (36.26, y, zs(36.26) - .04), (36.30, y, zs(36.3)), (41.24, y, zs(41.24)), (41.30, y, zs(41.3) - .05), (41.30, y, 3.6)], .024, m, n=(8, 4, 0)); b.pipe([(36.30, y, zs(36.3) - .42), (41.3, y, zs(41.3) - .42)], .021, m, n=(6, 0, 0))
    for x in X[:3]: b.pipe([(x, y, 3.55), (x, y, zs(x))], .022, m, n=(6, 3, 0), caps=False)
    zn = lambda x: min(4.625, 4.25 + (x - 36.7) * .0785); y = 1.99; X = (36.66, 39.1, 41.4, 42.75)
    for h in (0, -.42): b.pipe([(X[0], y, zn(X[0]) + h), (41.4, y, zn(41.4) + h), (42.70, y, 4.63 + h), (42.75, y, 4.58 + h)], .024 if not h else .021, m, n=(8 if not h else 6, 4 if not h else 0, 0))
    for x in X: b.pipe([(x, y, 3.5), (x, y, zn(x) - (.045 if x == X[-1] else 0))], .022, m, n=(6, 3, 0), caps=x == X[-1])
    b._fence_collide(np.array([36.26, .54, 3.6]), np.array([41.3, .54, 3.8]), .85); b._fence_collide(np.array([36.66, 1.99, 3.6]), np.array([42.75, 1.99, 3.9]), .85)


# ------------------------------------------------------------------------------------------------------------------ pipes
def pipes(b, w):
    r = .046; q = dict(n=(8, 4, 0), caps=False); m = TIMBER
    def drop(x, y, dx, dy, run, z1=6.18, foot=3.4, kink=.12):
        """From the gutter at (x, y) straight back, slanting, to the wall `run` metres behind it, then down."""
        A = np.array([x, y, 6.91]); B = np.array([x + dx * run, y + dy * run, z1]); d = (B - A) / np.linalg.norm(B - A); b.pipe([A, A - [0, 0, .06], A + d * kink * 1.3, B - d * .06, B - [0, 0, .07], (B[0], B[1], foot)], r, m, **q)
        for z in np.arange(foot + .5, z1 - .2, 1.15): b.box(B[0] - .062, B[0] + .062, B[1] - .062, B[1] + .062, z, z + .03, m, lod=FINE)
    g = .065
    for x, y1 in ((PX0 + .16, PYS), (8.35 - .20, YS), (15.75 + .22, YS), (36.10, YS)): drop(x, g, 0, 1, y1 - g - (.165 if y1 == PYS else .075), foot=DECK if x < 18 else FL)
    for x, y1 in ((PX0 + .16, PYN), (8.35 - .2, YN), (15.75 + .22, YN), (24.72, YN)): drop(x, YR - g, 0, -1, YR - g - y1 - (.165 if y1 == PYN else .075), foot=DECK if x < 8 else 3.3)
    f = w[2]; x = 24.5                                                                        # brown square pipe on the bay
    b.sweep([(x, .10, 6.92), (x, .12, 6.80), (x, BYF - .055, 6.62), (x, BYF - .055, 4.42), (x, BYF - .105, 4.30), (x, BYF - .105, 3.6)], Profile(-.042, -.036).to(.042, -.036).to(.042, .036).to(-.042, .036).to(-.042, -.036), m, up=(0, -1, 0), lod=MID, tol=(0, 0, 0), min_out=(0, 0, 0), caps=False)
    for z in (4.75, 5.9): b.box(x - .06, x + .06, BYF - .10, BYF, z, z + .03, m, skip="B", lod=FINE)
    # north-east corner: one pipe from the east gutter, one from the north gutter, both into a pipe on the east wall; cabinet and conduits beside it
    X, Y = XE + .075, 8.76; b.pipe([(XR - g, Y, 6.91), (XR - g, Y, 6.84), (XR - g - .12, Y, 6.77), (X + .05, Y, 6.02), (X, Y, 5.93), (X, Y, 3.4)], r, m, **q); b.pipe([(X + .02, YR - g, 6.91), (X + .02, YR - g, 6.84), (X + .02, YR - g - .12, 6.76), (X + .02, Y + .05, 5.20)], r, m, **q)
    with w[5].on(w[5].u_of(XE, 9.31), 4.30) as p:
        p.box(-.27, .27, -.30, -.02, 0, .64, "metal_panel_light", skip="B", lod=MID); p.box(-.24, .24, -.306, -.30, .03, .61, "metal_panel_light", skip="B", tint=140, lod=FINE); p.box(.17, .19, -.325, -.306, .26, .36, "aluminium", skip="B", lod=FINE)
        for k, x in enumerate((-.16, -.09, .02, .16)): p.pipe([(x, -.06, .60), (x, -.06, .92)], .022, WIN, n=(6, 0, 0), lod=FINE)
        p.pipe([(.30, -.06, .30), (.30, -.06, 1.95)], .035, "paint_white", n=(8, 3, 0), lod=MID); [p.pipe([(x, -.08, -1.1), (x, -.08, .02)], .030, "metal_panel_light", n=(6, 0, 0), lod=FINE) for x in (-.15, .10)]


def brackets(b):
    for x in (8.30, 10.4, 12.7, 15.7, 18.7, 31.535, 36.2):                                    # the sixth stands in the corner of the recess, against the side of the bay (002)
        with b.at(x, YS, 0) as p: bracket(p, YS)
    for x in (8.28, 10.5, 12.8, 15.7, 18.7, 20.95, 22.98, 31.38, 33.88, 36.2):
        with b.at(x, YN, 0, rot=180) as p: bracket(p, YR - YN)
    for y in (2.06, 4.48, 7.0, 9.48):
        with b.at(XE, y, 0, rot=90) as p: bracket(p, XR - XE)


def furniture(b):
    """Tables and chairs on the deck and in the porch, as on photographs of 2009 to 2022; the places are free."""
    def group(x, y, rots, r=.36):
        with b.at(x, y, DECK) as p:
            table(p, r)
            for a in rots:
                with p.at(rot=a) as q:
                    with q.at(0, -.58 - r * .3, 0, rot=180) as c: chair(c)
    group(3.1, 5.4, (90, 270)); group(3.3, 3.2, (30, 210)); group(3.2, 7.6, (100, 280)); group(5.6, 8.4, (0, 180)); group(5.9, 3.0, (75, 255)); group(9.35, .45, (90, 270)); group(11.4, .45, (90, 270))


def build():
    b = Building("depot", "The Depot", osm=["way/51303656"], origin=(103.544, 490.876), angle=-.7, floors=(FL,)); b.thrift = "far"; b.services = None; b.entrance = (33.94, YS)
    top = [6.5] * 12; top[11] = CEIL + .04; k = np.array([.2032 / STRETCH, .067733 / COURSE])
    w = b.walls([(XW, YS), (BX0, YS), (BX0, BYF), (BX1, BYF), (BX1, YS), (XE, YS), (XE, YN), (NX1, YN), (NX1, NYF), (NX0, NYF), (NX0, YN), (XW, YN)], z1=top, mat=BR, uvk=k, name="brick", below=.6, tint=WALL)
    for f in w: f.uv0 = np.array([((-f.u0) % .2032) / k[0], 62 * COURSE - BELT])                                                                              # whole bricks start at every corner, a joint lies on the belt
    r = roof(b, w); windows(b, w); entrance(b, w); track_side(b, w); freight(b, w); porch(b, w)
    s = w[0]; t = w[4]; n = w[10]; belt(w, [w[1], w[2], w[3], t, w[5], w[6], w[7], w[8], w[9], n], gaps=[(t, 33.10 - BX1, 34.78 - BX1), (n, n.u_of(21.27, YN), n.L)])
    e = w[5]; board(e, e.u_of(XE, 4.95), 6.243, tint=0)
    w.band(6.66, Profile().to(.018, 0).to(.018, .10).cavetto(.05, .06).to(.075, .165).to(.075, .26), TIMBER, sides=[w[2]], lod=MID, tint=150, tol=(0, .03, .2))   # wooden moulding under the eaves of the bay
    brackets(b); pipes(b, w); roof_things(b, r); deck(b); units(b); landings(b); furniture(b); calm(b, BARN)
    b.foot_ok(7, "meter cabinet on the wall, seen on 009 and 003", x=36.6, y=9.3, r=.8)
    b.note("The Depot: wall between freight doors and telegraph bay on the track side, and the doors there, after an aerial photograph of about 1960; whether the platform on that side still stands is not known, it is left out.")
    b.note("The Depot: on the roof the grilles in the side of the long exhaust box, the cap of the dark stack and the three small vents of the north slope are drawn after photographs of a few pixels; the condensate and power lines of the machines are left out.")
    b.note("The Depot: the two round signs carry the words THE DEPOT COFFEE instead of the name and mark of the present tenant.")
    b.note("The Depot: the deck's edge to the track (it ends where the landing of the ramp ends), its rail there, the surface of the ramp and the furniture are plausible, not measured; of the ceiling fan one blade is seen on a photograph.")
    return b


if __name__ == "__main__": build().save(budget=(35000, 5000, 600), check="--check" in sys.argv)
