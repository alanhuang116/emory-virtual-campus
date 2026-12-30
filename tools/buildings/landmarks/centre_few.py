"""Few Hall and Evans Hall (2008), the two sister halls above McDonough Field: two wings each that meet at an angle, five storeys of cream stucco over granite, hipped tiled roofs with exposed
rafters, grey-green fields round the glazed corners, entrances under steel canopies with timber soffits that face each other across the court.

Frames: x along the north wing, y to the north (Few -19.8, Evans -6.8 degrees), z = world height; S(u, v) = frame of the southern wing. Roofs from the lidar of 2018 (5 cm). Photographs dorms/105,
093, 102 and 097 solved together with the eaves (1 to 5 px): Few south, west, east and field sides, Evans field sides and east end 5 to 20 cm. Roofs, the northern and western sides, both ends towards the south-west and
the links after the oblique aerial photograph dorms/106 (December 2012, from the south-west, 13 cm a pixel, solved for each hall) and the oblique views of June 2024 from the north-east."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import *
from centre_firstyear import *
from centre_raoul import flag, GLASS_DOOR
from centre_turman import rafters, BELT_, SCREEN
SCR_, WOODEN, REDM = "metal_taupe_light", "wood_ceiling_red", "paint_brickred"

ZE, ZS, TAN_ = 24.12, 23.82, float(np.tan(np.radians(18.4)))             # eaves, soffit
RED = 240                                                                # tint of the tiles: they are lighter and more orange in both aerial photographs than the plain material
HZ = (19.00, 15.77, 12.53)                                               # sills of the fourth, third and second storey
TS_, B1, B0 = 21.88, 21.43, 11.43                                        # sill of the top storey, foot of the two grey belts
GY, FG, FT, PIPE, SOFF, LOWC = "granite", "stucco_grey", 45, "metal_taupe_light", "paint_umber", "stucco_taupe"
WOOD = Leaf("g", (1,), stile=.14, kick=.20, handle="long", hmat="aluminium")
RS = dict(h=.085, out=.055, ext=.09, mat="metal_taupe_light"); D6 = dict(depth=.09); K = dict(mat=WH, frame=.045, mullion=.09, use="bedroom", **D6)
SUR = dict(surround=(P.flat(.17, .03), LOWC), mat=WH, frame=.05, mullion=.10, depth=.14)

T3 = Window(1.74, 1.55, Fixed(1, [.64], .04), div_x=[-.29, .29], lights={(1, 0): Screened(1, .98, scr=SCR_)}, sill=RS, **K); T3C = Window(1.74, 1.55, Fixed(1, [.64], .04), div_x=[-.29, .29], sill=RS, **K)
S2 = Window(1.10, 1.55, Fixed(2, [.64], .045, muntin=.05), sill=RS, **K); S2W = Window(1.34, 1.58, Fixed(2, [.64], .045, muntin=.05), sill=RS, **K); S1 = Window(1.06, 1.55, Screened(2, .98, scr=SCR_), sill=RS, **K); SL = Window(.42, 1.55, Fixed(1, [.64], .04), sill=RS, lod2=False, **K)
G2 = Window(1.14, 1.58, Fixed(2, [.64], .045, muntin=.05), use="bedroom", **SUR); G3 = Window(1.66, 1.58, Fixed(1, [.64], .04), div_x=[-.28, .28], use="bedroom", **SUR); G2S, G3S = Window(1.14, 1.20, Fixed(2, [.62], .045, muntin=.05), use="bedroom", **SUR), Window(1.66, 1.20, Fixed(1, [.62], .04), div_x=[-.28, .28], use="bedroom", **SUR); G1 = Window(.50, 1.58, Fixed(1, [.64], .04), use="stair", lod2=False, **SUR)


def top(w, xs=(), dark=(), **k):
    """Window of the top storey: closed white panels below, glass up to the rafters. dark: lights behind insect screens."""
    n = len(xs) + 1; L = {(i, 0): Solid(WH, recess=.012) for i in range(n)}; L.update({(i, 1): SCREEN for i in dark})
    return Window(w, 1.66, Fixed(1, 1, .03), div_x=list(xs), div_z=[.42], lights=L, frame=.05, mullion=.07, depth=.07, mat=WH, sill=RS, use="bedroom", **k)


A2W, A4W = top(1.34, (0,)), top(2.44, (-.61, 0, .61)); A3, A4, A2, A1, A0 = top(2.06, (-.53, .53), (1,)), top(2.10, (-.53, 0, .53)), top(1.06, (0,)), top(1.08, (), (0,)), top(.40, lod2=False)


# ---------------------------------------------------------------------------------------------- parts
def fields(b):
    """Grey-green fields in the stucco: drawn at the end, when all openings are known, as rectangles that leave them out, with a thin shadow line round them."""
    for f, u0, u1, z0, z1, edge, FG, FT in b.__dict__.pop("_fields", ()):
        O = [(o["u"] + o["op"].bounds()[0], o["u"] + o["op"].bounds()[1], o["v"] + o["op"].bounds()[2], o["v"] + o["op"].bounds()[3]) for o in f.ops]; O = [q for q in O if q[1] > u0 + .01 and q[0] < u1 - .01 and q[3] > z0 + .01 and q[2] < z1 - .01]
        Z = sorted({z0, z1, *[min(max(z, z0), z1) for q in O for z in q[2:]]}); R = {}
        for a, c in zip(Z[:-1], Z[1:]):
            if c - a < .01: continue
            for s in _free_(u0, u1, [q[:2] for q in O if q[2] < (a + c) / 2 < q[3]]):
                L = R.setdefault((round(s[0], 3), round(s[1], 3)), [])
                if L and abs(L[-1][1] - a) < 1e-6: L[-1][1] = c
                else: L.append([a, c])
        if mat_ := FG == GY: blocks(f, u0, u1, z0, z1, O)
        with f.on() as p:
            for (a, c), L in R.items():
                for g, h in L: p.quad((a, -.010, g), (c, -.010, g), (c, -.010, h), (a, -.010, h), FG, tint=30 if mat_ else FT, lod=FINE); p.quad((a, -.010, g), (c, -.010, g), (c, -.010, h), (a, -.010, h), FG, tint=FT, lod=(1,)); p.quad((a, -.03, g), (c, -.03, g), (c, -.03, h), (a, -.03, h), FG, tint=FT, lod=FAR) if (c - a) * (h - g) > 1.2 else None
            for u in edge:
                for g, h in _free_(z0, z1, [q[2:] for q in O if q[0] - .02 < u < q[1] + .02]): p.quad((u - .014, -.014, g), (u + .014, -.014, g), (u + .014, -.014, h), (u - .014, -.014, h), ST, tint=20, lod=FINE)
            if edge: p.quad((u0, -.014, z1 - .014), (u1, -.014, z1 - .014), (u1, -.014, z1 + .014), (u0, -.014, z1 + .014), ST, tint=20, lod=FINE)


def _free_(a, c, blocks):
    out = [(a, c)]
    for p, q in blocks: out = [r for g, h in out for r in ((g, min(h, p)), (max(g, q), h)) if r[1] - r[0] > .02]
    return out


def field(f, u0, u1, z0, z1, edge=None, mat=FG, tint=FT): f.b.__dict__.setdefault("_fields", []).append((f, u0, u1, z0, z1, edge if edge is not None else [u for u in (u0, u1) if .1 < u < f.L - .1], mat, tint))


def blocks(f, u0, u1, z0, z1, O):
    """Smooth stones round an entrance: a low course under the belt, then courses of .43 m, stones of about .9 m, each with its own tone; the joints show the darker ground behind them."""
    R = np.random.default_rng(int(f.L * 100)); Z = [z1, *np.arange(z1 - .27, z0, -.43), z0]
    with f.on() as p:
        for i, (h, g) in enumerate(zip(Z[:-1], Z[1:])):
            if h - g < .05: continue
            X = [u0]
            while X[-1] < u1 - .05: X.append(min(u1, X[-1] + (R.uniform(.80, 1.02) if len(X) > 1 or i % 2 else R.uniform(.35, .55))))
            E = sorted({g, h, *[min(max(v, g), h) for q in O for v in q[2:]]})
            for a, c in zip(X[:-1], X[1:]):
                t = int(R.uniform(140, 205))
                for za, zb in zip(E[:-1], E[1:]):
                    if zb - za < .02: continue
                    for k, m in _free_(a, c, [q[:2] for q in O if q[2] < (za + zb) / 2 < q[3]]): e = lambda v, w: .005 if abs(v - w) < 1e-6 else 0; p.quad((k + e(k, a), -.015, za + e(za, g)), (m - e(m, c), -.015, za + e(za, g)), (m - e(m, c), -.015, zb - e(zb, h)), (k + e(k, a), -.015, zb - e(zb, h)), GY, tint=t, lod=FINE)


def ashlar(f, u0, u1, z0, z1=B0):
    """Smooth grey stone round an entrance."""
    field(f, u0, u1, z0, z1, edge=(), mat=GY, tint=150)


def bays(f, u, w, bands, xs=(), open="", t=.45, **k):
    """Glass of a corner or common room, one unit per storey. bands: (foot, head) or (foot, head, heights of its cross bars)."""
    for q in bands: z0, z1 = q[:2]; f.put(Bay(w, z1 - z0, xs, q[2] if len(q) > 2 else (t,), open=open, mat=WH, cap=(.065, .055), glass="glass_curtain", use="lobby", depth=.07, **k), u, z0)


UP3 = ((18.45, 20.55), (15.30, 17.40), (12.05, 14.20)); UPS = ((18.45, 20.55), (15.30, 17.40), (12.70, 14.20, ())); LO3 = ((16.60, 18.72), (13.40, 15.53), (10.28, 12.42)); STR = ((17.50, 19.40), (14.00, 15.95), (10.50, 12.45)); GRD = ((8.42, 10.70, (1.80,)),)


def big(f, u, z=8.38, w=2.65, h=2.50):
    """Wide window of the common rooms in the granite: a narrow light on the left, a cross bar near the top, the wide light halved below it; sill of tan stone."""
    f.put(Bay(w, h, (.17 * w,), (.80 * h,), bars=((.575 * w, 0, .80 * h),), mat=WH, cap=(.06, .05), glass="glass_curtain", use="lobby", depth=.26), u, z)
    with f.on() as p: p.box(u - w / 2 - .06, u + w / 2 + .06, -.07, .12, z - .13, z + .008, LOWC, skip="B", lod=MID, bevel=0)


def pipe(f, u, neck=0.0, z0=None, eave=1.24):
    p = f.b.ground; z = float(p(*(np.asarray(f.a) + (np.asarray(f.c) - np.asarray(f.a)) * u / f.L)[:2])) if z0 is None and hasattr(f, "c") else (7.6 if z0 is None else z0)
    spout(f, u, ZE - .25, z + .02, eave=eave, neck=neck, funnel=None, mat=PIPE, fall=.62)


def eaves(b, r, w, paths, notch=None):
    """Level soffit between the walls and a light fascia, box gutter with its joints along the given open paths."""
    from shapely.geometry import Polygon
    g = Polygon(offset_ring(r.ring, -.10)).difference(Polygon(w.pts)); g = g.difference(notch) if notch is not None else g
    for q in getattr(g, "geoms", [g]):
        if q.geom_type != "Polygon" or q.area < .02: continue
        tri = _tri(q); [b.poly([(x, y, ZS) for x, y in t][::-1], SOFF, tint=128) for t in tri]
    z = ZE - .06; h = z - ZS + .005; k = dict(z=z, bevel=0, tol=(0, 0, 0), min_out=(0, 0, 0))
    for c in paths:
        b.sweep(c, Profile(-.12, -h).to(-.10, -h).to(-.10, -.17).to(.055, -.17).to(.07, -.145).to(.115, -.08).to(.12, 0).to(.10, 0).to(.10, -.05).to(0, -.05), PIPE, lod=FINE, **k); b.sweep(c, Profile(-.10, -h).to(-.10, -.17).to(.07, -.17).to(.12, 0).to(0, -.02), PIPE, lod=(1,), **k); b.sweep(c, Profile(.10, -.25).to(0, .06), PIPE, lod=FAR, **k); tile_ends(b, c, ZE, .11, FINE); tile_ends(b, c, ZE, .08, (1,))
        for a, e in zip(c[:-1], c[1:]):
            a, e = np.asarray(a, float), np.asarray(e, float); L = float(np.linalg.norm(e - a)); d = (e - a) / L; o = np.array([d[1], -d[0]])
            for u in np.arange(.6, L - .1, 1.22): p0, p1 = a + d * (u - .006), a + d * (u + .006); b.quad((*(p0 + o * .1195), z - .075), (*(p1 + o * .1195), z - .075), (*(p1 + o * .1245), z - .004), (*(p0 + o * .1245), z - .004), PIPE, tint=60, lod=FINE)


def _tri(q):
    from shapely import constrained_delaunay_triangles
    return [np.array(t.exterior.coords)[:-1] if t.exterior.is_ccw else np.array(t.exterior.coords)[:-1][::-1] for t in constrained_delaunay_triangles(q).geoms]


def raft(b, f, ov=1.24, n=None, **k): n = n or max(2, int(round(f.L / 1.22)) + 1); rafters(b, f, ov, np.linspace(.05, f.L - .05, n), zw=23.60, zf=23.70, zs=ZS, w=.16, **k)


def canopy(b, f, u0, u1, depth=2.80, zw=11.70, zf=12.06, rods=(), beams=(), z_rod=13.75, bot=11.05, drain=None, floor=7.95):
    """Steel canopy: flat roof that rises to the front, tapered beams, boards of warm timber below, hung on rods."""
    M = "metal_taupe_light"; t = .17
    with f.on() as p:
        y = -depth; zt = lambda q: zw + (zf - zw) * (-q / depth)
        p.quad((u0, y, zf), (u1, y, zf), (u1, 0, zw), (u0, 0, zw), "roof_metal", tint=215, lod=ALL)                                                 # roof: grey metal with seams (dorms/106, slanting photographs of 2024)
        p.quad((u0, y, zf - t), (u1, y, zf - t), (u1, y, zf), (u0, y, zf), M, tint=110, lod=ALL)
        for u, s in ((u0, 1), (u1, -1)): q = [(u, 0, zw - t), (u, y, zf - t), (u, y, zf), (u, 0, zw)]; p.poly(q if s > 0 else q[::-1], M, tint=100, lod=ALL)
        p.quad((u0, 0, zw - t), (u1, 0, zw - t), (u1, y, zf - t), (u0, y, zf - t), WOODEN, lod=ALL); p.box(u0 + .05, u1 - .05, -.15, 0, bot + .02, bot + (.42 if bot < 11.2 else .22), M, skip="B", tint=110, lod=MID, bevel=0)
        for u in beams:
            a, c = u - .06, u + .06; y1 = y + .12; q = [(0, bot), (0, zw - t), (y1, zf - t), (y1, zf - t - .13)]
            p.poly([(a, yy, z) for yy, z in q][::-1], M, tint=70, lod=MID); p.poly([(c, yy, z) for yy, z in q], M, tint=70, lod=MID); p.quad((a, 0, bot), (c, 0, bot), (c, y1, zf - t - .13), (a, y1, zf - t - .13), M, tint=60, lod=MID); p.quad((a, y1, zf - t - .13), (c, y1, zf - t - .13), (c, y1, zf - t), (a, y1, zf - t), M, tint=70, lod=FINE)
        for u in rods:
            p.pipe([(u, -.05, z_rod), (u, y + .30, zt(y + .30) + .10)], .016, "metal_taupe", n=(6, 0, 0), caps=False, lod=FINE); p.bar([(u, -.05, z_rod), (u, y + .30, zt(y + .30) + .08)], .03, .03, "metal_taupe", lod=(1,)); p.box(u - .05, u + .05, -.05, 0, z_rod - .10, z_rod + .10, "metal_taupe", skip="B", lod=FINE, bevel=0); p.box(u - .06, u + .06, y + .24, y + .38, zt(y + .3), zt(y + .3) + .10, "metal_taupe", skip="D", lod=FINE, bevel=0)
        if drain is not None: p.pipe([(drain, -.20, bot + .10), (drain, -.12, bot - .22), (drain, -.10, bot - .45), (drain, -.10, floor + .02)], .045, M, n=(8, 0, 0), caps=False, lod=FINE)
        p.mark("light", (u0 + u1) / 2, -1.2, 11.2, light="spot")


def drum(p, u, z, r=.20, h=.26):
    """Half-round metal wall light, open above and below."""
    with p.at(u, 0, z) as q: q.revolve(Profile(r, 0).to(r, h), "metal_taupe_light", n=(12, 0, 0), arc=(180, 360), caps=False, lod=FINE, tint=190); [q.revolve(v, "lamp_glow", n=(12, 0, 0), arc=(180, 360), caps=False, lod=FINE) for v in (Profile(0, .02).to(r, .02), Profile(r, h - .02).to(0, h - .02))]; q.mark("light", 0, -.15, 0, light="wall")


def entrance(b, f, u, F_, w=4.75, flip=False, h=2.75):
    """Glazed front of an entrance: side lights, a cross bar and a pair of timber doors."""
    X, i, x = ((.30, 2.15, 2.60, 4.55), 1, 3.60) if flip else ((.20, 2.15, 2.60, 4.45), 3, 1.15)
    f.put(Bay(w, h, X, (2.32,), doors={i: (2.32, 2, WOOD)}, bars=((x, 0, 2.32),), dmat=WOODEN, mat=WH, cap=(.065, .055), glass="glass_window", use="lobby", depth=.14), u, F_)


def frame(b, o, ang):
    """S(u, v): point of the southern wing's frame in the building's frame."""
    O, A = np.array(b.origin if hasattr(b, "origin") else (0, 0), float), np.radians(b.angle); c, s = np.cos(A), np.sin(A); t = np.radians(ang)
    def S(u, v): p = np.array(o, float) + u * np.array([np.cos(t), np.sin(t)]) + v * np.array([-np.sin(t), np.cos(t)]) - O; return float(p[0] * c + p[1] * s), float(-p[0] * s + p[1] * c)
    return S


def cross_u(S, u, x):
    """Point of the line u = const of the southern wing where it meets x = const."""
    a, c = np.array(S(u, 0)), np.array(S(u, 1)); return tuple(a + (c - a) * (x - a[0]) / (c - a)[0])


def cross(S, v, x=None, y=None):
    """Point of the line v = const of the southern wing where it meets x = const or y = const."""
    a, c = np.array(S(0, v)), np.array(S(1, v)); d = c - a; t = (y - a[1]) / d[1] if x is None else (x - a[0]) / d[0]; return tuple(a + d * t)


def tower(b, ring_, z, louvers=(), slot=None):
    """White penthouse of the ventilation on the tiles: stucco walls, a flat white roof inside a thin dark rim. louvers: (side, u, z, w, h); slot: (side, u, z) of a small opening low in the wall."""
    w = b.walls(ring_, z + .05, 24.2, "stucco_white", tint=110, collide=False, name="penthouse"); b.poly([(x, y, z) for x, y in ring_], "roof_tpo", tint=190, lod=ALL)
    w.band(z - .04, Profile().to(.05, 0).to(.05, .13).to(-.14, .13).to(-.14, .02), "metal_pewter", tint=60, lod=MID)
    for i, u, v, ww, h in louvers: w[i].put(Window(ww, h, Louver(.13, mat="bronze_dark"), mat="bronze_dark", frame=.06, depth=.06), u, v)
    if slot: w[slot[0]].put(Window(.34, .16, Louver(.07, mat="metal_taupe", blade=.05), mat="metal_taupe", frame=.02, depth=.04, lod2=False), *slot[1:])


def rake(b, r, S, u, field, end, east):
    """The slope of the southern wing towards the field has no hip at its northern end: it runs on, under the penthouse, to a rake across the wing, where the lower strip of tiles in the angle passes below it.
    field, end, east: numbers of the three edges; u: place of the rake on the axis of the wing."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    half = Polygon([S(u, -60), S(60, -60), S(60, 60), S(u, 60)]); P_ = lambda e: unary_union([Polygon(f["ring"]).buffer(0) for f in r.facets if f["e"] == e]); low = P_(east); old = unary_union([low, P_(end)]); new = {field: unary_union([P_(field), old.intersection(half)]), east: low.difference(half)}
    keep = [f for f in r.facets if f["e"] not in (field, end, east)]
    for e, g in new.items():
        for q in getattr(g, "geoms", [g]):
            if q.geom_type == "Polygon" and q.area > .05: q = q.simplify(1e-4); c = np.array(q.exterior.coords)[:-1]; c = c if q.exterior.is_ccw else c[::-1]; keep.append(dict(k=0, e=e, ring=c, z=r._z(0, e, c)))
    r.facets = keep


def shed(b, x0, x1, yb, zb, yf, zf, ye):
    """Dormer of the ducts on the northern slope: a flat white roof that rises to the north, cheeks hung with tiles, louvres in the front. ye: line of the eave below it."""
    t, q = .15, .12; z = ZE + (ye - yf + q) * TAN_ - .10; m = ((x0 + x1) / 2, (yb + yf) / 2, (zb + zf) / 2 - .8); k = dict(lod=ALL); up = (zf - zb) / (yf - yb)
    b.poly([(x0, yb, zb), (x1, yb, zb), (x1, yf, zf), (x0, yf, zf)], "roof_tpo", tint=190, **k); W = "metal_panel_light"
    face(b, [(x0, yf, zf - t), (x1, yf, zf - t), (x1, yf, zf), (x0, yf, zf)], (0, 1, 0), W, tint=128, **k); face(b, [(x0, yf, zf - t), (x1, yf, zf - t), (x1, yf - q, zf - t - up * q), (x0, yf - q, zf - t - up * q)], (0, 0, -1), W, tint=100, lod=MID)
    for x, s in ((x0, -1), (x1, 1)):
        xi = x - s * q; face(b, [(x, yb, zb - t), (x, yf, zf - t), (x, yf, zf), (x, yb, zb)], (s, 0, 0), W, tint=128, **k); face(b, [(x, yb, zb - t), (x, yf, zf - t), (xi, yf, zf - t), (xi, yb, zb - t)], (0, 0, -1), W, tint=100, lod=MID)
        face(b, [(xi, yb, zb - t), (xi, yf - q, zf - t - up * q), (xi, yf - q, z), (xi, yb, zb - t - .25)], (s, 0, 0), TILE, tint=90, **k)
    y = yf - q; h = zf - t - up * q; face(b, [(x0 + q, y, z), (x1 - q, y, z), (x1 - q, y, h), (x0 + q, y, h)], (0, 1, 0), "metal_taupe_light", tint=128, **k); n = 2; L = (x1 - x0 - 2 * q - .12) / n
    for i in range(n): a = x0 + q + .12 + i * L; face(b, [(a, y + .012, z + .32), (a + L - .12, y + .012, z + .32), (a + L - .12, y + .012, h - .12), (a, y + .012, h - .12)], (0, 1, 0), "louver", tint=60, **k)


def finish(b, w, gaps=()):
    """Granite below, the two grey belts with their joints, fields, late parts. gaps: (side, u0, u1) where the lower belt is missing."""
    for f in w: f.zone(-9, B0, GR, 78)
    w.band(B1, BELT_, GY, lod=ALL, tint=150); w.band(B0, BELT_, GY, lod=MID, tint=150, gaps=list(gaps)); R = np.random.default_rng(5)
    for f in w:
        G = [g[1:] for g in gaps if g[0] == f.i]; low = _free_(0, f.L, [(a - .001, c + .001) for a, c in G]); O = [(o["u"] + o["op"].bounds()[0] - .03, o["u"] + o["op"].bounds()[1] + .03) for o in f.ops if o["v"] + o["op"].bounds()[2] < B0 + .3 and o["v"] + o["op"].bounds()[3] > B0 + .05]
        with f.on() as p:
            for z, L in ((B1, [(0, f.L)]), (B0, low)):
                for a, c in L:
                    p.quad((a, -.03, z), (c, -.03, z), (c, -.03, z + .39), (a, -.03, z + .39), GY, tint=150, lod=FAR); u = a + .3
                    while u < c - .15:
                        if z == B1 or not any(q[0] < u < q[1] for q in O): p.quad((u - .006, -.0345, z + .01), (u + .006, -.0345, z + .01), (u + .006, -.0345, z + .385), (u - .006, -.0345, z + .385), GY, tint=0, lod=FINE)
                        u += float(R.uniform(.50, .72))
    fields(b); late(b)


# ============================================================================================== Few Hall
def few():
    b = Building("few", "Few Hall", osm=["way/167837141"], origin=(-40, 420), angle=-19.8, floors=(3.65, 8.0, 11.9, 15.15, 18.4, 21.6)); b.services = None; b.thrift = "far"; S = frame(b, (-25, 408), -79.85)
    from shapely.geometry import Polygon
    XW, YS, YN, U0, U1, V0, V1 = -30.71, -2.23, 11.15, -8.05, 18.71, -7.53, 6.10; yl, vl = .55, -4.85
    J = cross(S, 0, y=7.80); uj = -16.66; n1, n0 = np.array(S(uj, 0)), np.array(S(uj, 1)); t = (7.80 - n1[1]) / (n0 - n1)[1]; J = tuple(n1 + (n0 - n1) * t)
    w = run(b, [(XW, YS), (2.60, YS), (2.60, yl), cross(S, vl, y=yl), S(U0, vl), S(U0, V0), S(U1, V0), S(U1, V1), S(uj, V1), J, (3.95, 7.80), (3.95, YN), (-5.25, YN), (-5.25, 13.20), (-17.70, 13.20), (-17.70, YN), (XW, YN)], ZS + .02, None, ST, name="walls")
    s0, s1, s2, s3, s4, s5, s6, s7, s8, s9, s10, s11, s12, s13, s14, s15, s16 = [w[i] for i in range(17)]
    # ---- roof: one surface over both wings, cut out above the link in the south
    X0 = -31.75; a = cross(S, -8.86, y=-3.55); rg = [(X0, -3.55), a, S(20.0, -8.86), S(20.0, 7.26), S(-17.9, 7.26), None, (5.15, 9.02), (5.15, 12.37), (-4.02, 12.37), (-4.02, 14.42), (-18.93, 14.42), (-18.93, 12.37), (X0, 12.37)]
    m1, m0 = np.array(S(-17.9, 0)), np.array(S(-17.9, 1)); rg[5] = tuple(m1 + (m0 - m1) * ((9.02 - m1[1]) / (m0 - m1)[1])); xe = 3.85; P3 = cross(S, vl, y=yl)
    notch = [(xe, -4.6), S(-8.12, -10.2), S(-8.12, vl), P3, (xe, yl)]; r = b.roof(rg, ZE, 18.4, mat=TILE, tint=RED, tiles=dict(seg=3), holes=[notch], valley="granite_mahogany", name="roof"); open_holes(r)
    eaves(b, r, w, [[S(-8.12, -8.86), S(20.0, -8.86), S(20.0, 7.26), S(-17.9, 7.26), rg[5], rg[6], rg[7], rg[8], rg[9], rg[10], rg[11], rg[12], rg[0], (xe, -3.55)]], Polygon(notch))
    zy, zv = (lambda y: ZE + (y + 3.55) * TAN_), (lambda v: ZE + (v + 8.86) * TAN_)
    zm = 24.25; k = dict(tint=150, lod=ALL); face(b, [(xe, yl, ZS), (*P3, ZS), (*P3, zm), (xe, yl, zm)], (0, -1, 0), ST, lod=ALL); face(b, [(xe, yl, zm), (*P3, zm), (*P3, zy(yl)), (xe, yl, zy(yl))], (0, -1, 0), REDM, **k)      # over the wall of the link: red sheet with seams and a flat trim below the tiles (dorms/102, 106)
    for x in np.arange(xe + .42, P3[0] - .1, .42): b.quad((x - .012, yl - .025, zm), (x + .012, yl - .025, zm), (x + .012, yl - .025, zy(yl) - .16), (x - .012, yl - .025, zy(yl) - .16), REDM, tint=60, lod=FINE)
    b.sweep([(xe, yl), (P3[0], yl)], Profile(0, -.20).to(.05, -.20).to(.07, -.02).to(0, 0), REDM, z=zy(yl), lod=MID, bevel=0, tint=230)
    q = [S(-8.12, vl), P3]; face(b, [(*q[1], ZS + .021), (*q[0], ZS + .021), (*q[0], zv(vl)), (*q[1], zv(vl))], (-1, -.5, 0), REDM, **k); face(b, [(*S(-8.12, -8.86), ZS), (*S(-8.12, vl), ZS), (*S(-8.12, vl), zv(vl)), (*S(-8.12, -8.86), ZE)], (-1, 1, 0), REDM, **k); face(b, [(xe, -3.55, ZS), (xe, yl, ZS), (xe, yl, zy(yl)), (xe, -3.55, ZE)], (1, 0, 0), REDM, **k)
    b.sweep([(2.9, yl - .02), (P3[0] + .1, yl - .02)], Profile(0, -.30).to(.28, -.30).to(.34, 0).to(0, 0), PIPE, z=ZE - .05, lod=MID, bevel=0)
    tower(b, ring(-8.8, 0.0, -5.2, 4.0), 27.02, slot=(0, 2.30, 25.72)); shed(b, -13.9, -9.6, 9.9, 25.68, 13.4, 26.07, 14.42)
    # ---- south side of the north wing: glazed corner in the west, triples, two pairs of large windows of the common rooms in the east
    f = s0; I = lambda u: u; cols(f, I, (5.5, 9.0, 12.4, 15.9, 19.25), A3, TS_); cols(f, I, (1.5, 22.9), A2, TS_); cols(f, I, (26.9, 29.95), A4, TS_); cols(f, I, (5.5, 8.93, 12.45, 16.0, 19.3), T3, HZ); cols(f, I, 23.0, S2, HZ)
    bays(f, 1.325, 2.65, UP3 + GRD, (1.5,), "L"); field(f, 0, 3.15, 8.0, 20.62); [bays(f, u, 2.2, UPS, (1.1,)) for u in (26.75, 29.75)]; field(f, 25.4, 31.8, 12.62, 20.68)
    [big(f, u) for u in (5.08, 8.45, 11.85)]; cols(f, I, (15.65, 19.0), G3, 9.02); cols(f, I, 23.0, G2, 9.02); cols(f, I, (26.75, 29.75), G3, 9.02)
    with f.on() as p: [p.box(u - .07, u + .07, -.10, 0, 11.13, 11.22, "metal_taupe", skip="B", lod=FINE, bevel=0) for u in np.linspace(18.15, 19.85, 7)]
    for u, nk, z0 in ((3.45, 0, 7.7), (14.3, 0, 6.6), (24.75, 0, 4.6)): pipe(f, u, nk, z0)
    joints(f, [(u, (11.9, 21.4)) for u in (7.2, 10.7, 17.65, 21.2)], ((18.9, (3.2, 25.4)), (15.68, (3.2, 25.4)), (12.44, (3.2, 25.4))))
    # ---- link in the south: one tall column of common rooms, a third of it hidden behind the corner in photograph dorms/106
    f = s2; bays(f, 3.03, 2.65, UP3 + GRD, (.90, 1.75)); field(f, .95, 5.10, 8.0, 20.62); f.put(A4W, 3.03, TS_)
    # ---- west side of the south wing
    f = s5; cols(f, I, (1.95, 5.5, 9.15, 12.8, 16.6, 20.35), A3, TS_); cols(f, I, 25.1, A2, TS_); cols(f, I, (1.75, 5.35, 8.95, 12.65, 16.4, 20.25), T3, HZ); bays(f, f.L - .875, 1.75, UPS, (), "R"); field(f, f.L - 2.3, f.L, 12.62, 20.62)
    cols(f, I, (.55, 1.6, 3.95), G1, 9.02); f.put(G1, 4.75, 9.02); cols(f, I, (1.2, 3.95), G1, 4.55)
    for u, z0 in ((7.35, 11.75), (14.6, 11.75), (22.45, 11.75)): pipe(f, u, 0, z0)
    joints(f, [(u, (11.9, 21.4)) for u in (3.55, 10.8, 18.35)], ((18.9, (0, f.L - 2.3)), (15.68, (0, f.L - 2.3)), (12.44, (0, f.L - 2.3))))
    # ---- south end towards the road
    f = s6; f.put(A4W, 3.25, TS_); cols(f, I, (7.88, 12.05), A2W, TS_); cols(f, I, 7.80, S2W, HZ); bays(f, 2.03, 4.06, UPS, (1.50, 2.80), "L"); field(f, 0, 4.72, 12.62, 20.62); bays(f, f.L - .85, 1.70, LO3, (), "R", t=.56); field(f, f.L - 2.32, f.L, 9.0, 20.52); cols(f, I, (1.55, 3.45, 5.88, 7.82), G2, 9.02); pipe(f, 9.38, 0, 4.4)
    f.put(Bay(3.26, 3.0, (.68, 1.56, 2.70), (2.48,), doors={1: (2.48, 1, Leaf("g", (1,), stile=.12, kick=.25, handle="long", hmat="aluminium"))}, mat=WH, cap=(.07, .06), glass="glass_window", use="lobby", depth=.20), 2.55, 3.66); f.put(Bay(2.90, 3.0, (.62, 1.45, 2.28), (2.48,), mat=WH, cap=(.07, .06), glass="glass_window", use="lobby", depth=.20), 6.85, 3.66); joints(f, [(6.5, (11.9, 21.4)), (10.6, (11.9, 21.4))], ((18.9, (4.8, 11.5)), (15.68, (4.8, 11.5)), (12.44, (4.8, 11.5))))
    # ---- east side with the entrance under the wide canopy
    f = s7; L = f.L; cols(f, I, (1.1, 5.0, 19.95), A2, TS_); cols(f, I, (7.9, 25.55), A0, TS_); f.put(A3, 10.65, TS_); cols(f, I, (13.72, 29.65, 33.55), A1, TS_); cols(f, I, (16.83, 23.05), A4, TS_)
    cols(f, I, 5.0, S2W, HZ); cols(f, I, (19.95, 23.05), S2, HZ); cols(f, I, (10.65, 13.72, 29.65), S1, HZ); f.put(T3, 16.83, HZ[0]); f.put(T3, 16.83, HZ[1]); f.put(T3, 16.83, HZ[2]); cols(f, I, (7.9, 25.55), SL, HZ)
    bays(f, .725, 1.45, LO3, (), "L", t=.56); field(f, 0, 1.95, 9.0, 20.52); bays(f, L - .775, 1.55, UP3 + GRD, (), "R"); field(f, L - 2.15, L, 7.2, 20.62)
    for a, c in ((13.05, 14.40), (15.85, 17.82), (19.27, 20.63)): field(f, a, c, HZ[2] + 1.55, B1, edge=())
    for u in (10.65, 23.05): field(f, u - .62, u + .62, HZ[2] + 1.55, HZ[2] + 1.80, edge=())
    for u, z0 in ((2.18, 6.2), (8.80, 7.7), (24.6, 7.7), (31.2, 7.3)): pipe(f, u, 0, z0)
    cols(f, I, (5.55, 11.15), G2, 9.02); cols(f, I, 8.45, G1, 9.02); cols(f, I, (23.55, 30.15), G2, 9.02); cols(f, I, 26.1, G1, 9.02)
    F_ = 8.05; ashlar(f, 12.65, 21.9, 7.2); entrance(b, f, 18.45, F_, flip=True, h=2.65); flag(b, [S(6.05, 6.0), S(6.05, 9.05), S(2.9, 9.05), S(2.9, 9.344), S(-.2, 9.344), S(-.2, 9.05), S(-3.2, 9.05), S(-3.2, 6.0)], 8.03, "paver_brick", d=1.5); east_stair(b, S); f.put(Window(1.05, 2.30, Fixed(1, [.78], .05), mat=WH, frame=.05, depth=.14, use="lobby"), 14.25, 8.55)
    canopy(b, f, 12.65, 21.85, depth=2.95, zw=11.92, zf=12.20, rods=(12.75, 15.4, 18.95, 21.7), beams=(12.72, 15.55, 18.85, 21.78), bot=11.42); joints(f, [(u, (11.9, 21.4)) for u in (3.5, 12.2, 21.6, 27.6)], ((18.9, (2.0, L - 2.2)), (15.68, (2.0, L - 2.2)), (12.44, (2.0, L - 2.2))))
    # ---- west end with the entrance to the court
    f = s16; L = f.L; court_end(b, f, lambda d: L - d, True); flag(b, ring(-33.75, .05, XW + .1, 7.35), 7.95, "paver_brick", d=.6)
    # ---- northern sides: windows, pipes and the green field of the projection after dorms/106 and the oblique views of 2024 from the north-east; the ground storey is behind trees there
    f = s8; L = f.L; bays(f, .70, 1.40, UP3 + GRD, (), "L"); field(f, 0, 2.05, 7.2, 20.62); cols(f, I, (1.2, 4.7), A2, TS_); cols(f, I, 4.7, S2, HZ); f.put(G2, 4.7, 9.02); pipe(f, 2.6, 0, 7.8)
    f = s15; L = f.L; X = (4.0, 6.65); cols(f, I, X, A2, TS_); cols(f, I, X, S2, HZ); cols(f, I, X, G2, 9.02); bays(f, L - 1.2, 2.4, UP3 + GRD, (1.2,), "R"); field(f, L - 2.95, L, 8.0, 20.62); f.put(A2W, L - 1.4, TS_); pipe(f, 1.7, 0, 7.8); pipe(f, 8.6, 0, 7.8)
    f = s13; X = (2.5, 5.35, 7.2, 10.0); cols(f, I, X, A2, TS_); cols(f, I, X, S2, HZ); cols(f, I, X, G2, 9.02); field(f, 4.4, 8.1, B0 + .39, B1); [pipe(f, u, 0, 7.8) for u in (1.1, 11.2)]
    f = s11; X = (1.5, 4.3, 7.5); cols(f, I, X, A2, TS_); cols(f, I, X, S2, HZ); cols(f, I, X, G2, 9.02); pipe(f, 5.9, 0, 7.8)
    f = s9; bays(f, 2.25, 2.10, UP3, (1.05,)); f.put(A2W, 2.25, TS_); pipe(f, .45, 0, 7.8)
    # ---- the grey belt over the granite, the smooth stone round the court entrance
    finish(b, w, [(0, 0, 3.15), (2, .95, 5.10), (5, s5.L - 2.3, s5.L), (6, 0, .001), (6, s6.L - 2.1, s6.L), (7, 0, 2.05), (7, s7.L - 2.15, s7.L), (8, 0, 2.05), (15, s15.L - 2.95, s15.L), (16, 0, 2.95), (16, s16.L - 1.95, s16.L)]); [raft(b, f) for f in (s0, s5, s6, s7, s8, s11, s13, s15, s16)]
    pavilion(b, S)
    b.note("Few Hall: windows of the ground storey on the northern sides, louvres in the front of the northern dormer, the left light of the glass in the southern link, the door in the south end and the glazed front of the eastern entrance behind trees")
    rods(b, (((-23.6, 4.41), (-3.0, 4.41)), ((12.7, 1.7), (23.35, -16.75)))); boots(b); return b


Panel_ = Window(1.12, 1.62, Solid(FG, recess=.02), mat=FG, frame=.02, depth=.03, use="stair", lod2=False)


def court_end(b, f, cu, flip):
    """End of the north wing towards the court, measured from its field-side corner: corner glass, two columns of windows, the entrance under its canopy, smooth grey stone round it."""
    L = f.L; o, o2 = ("R", "L") if flip else ("L", "R"); X = lambda q: [cu(d) for d in np.atleast_1d(q)]
    for u in X((1.35, 3.72, 7.35, L - 1.3)): f.put(A2, u, TS_)
    for u in X((3.68, 7.28)): [f.put(S2, u, z) for z in HZ]
    bays(f, cu(.65), 1.30, UP3 + GRD, (), o); field(f, *sorted((cu(0), cu(1.95))), 7.6, 20.62); bays(f, cu(L - 1.0), 2.0, UP3 + GRD, (1.0,), o2); field(f, *sorted((cu(L - 2.80), cu(L))), 7.6, 20.62)
    F_ = 7.97; entrance(b, f, cu(5.42), F_, flip=not flip); pipe(f, cu(10.28), 0, 7.9)
    u0, u1 = sorted((cu(2.15), cu(9.55))); canopy(b, f, u0, u1, rods=sorted(X((2.40, 5.85, 9.25))), beams=sorted(X((2.32, 5.85, 9.38))), drain=cu(9.30)); ashlar(f, *sorted((cu(1.95), cu(L - 2.80))), 7.4)
    joints(f, [(u, (11.9, 21.4)) for u in X((2.2, 5.5, 8.7))], tuple((z, tuple(sorted((cu(1.95), cu(L - 2.80))))) for z in (18.9, 15.68, 12.44)))
    with f.on() as p:
        for u in X((2.45, 8.12)): drum(p, u, 10.48)


def east_stair(b, S):
    """Flight from the terrace before the east door down to the walk along the bank, where the map has its footpath; granite side walls and dark rails like those of the terrace in photograph dorms/105."""
    n, rise, run, a, w, h, q = 8, .164, .42, 1.2, .35, .38, .09; k = rise / run; x, y = S(1.35, 9.35); ye = -(n - 1) * run - run * .6
    with b.at(x, y, 8.03, rot=119.95) as p:
        p.steps(2 * a, n, rise, run, "step_granite", cheeks=dict(w=w, h=h, mat=GY, cap=q, slope=True), below=.45, collide=False)
        p.collide_quad((-a, -n * run, -n * rise), (a, -n * run, -n * rise), (a, 0, 0), (-a, 0, 0))
        for s in (-1, 1):
            x0, x1 = sorted((s * a, s * (a + w))); z0, z1 = h + q, h + q + ye * k; p.collide_quad((x0, ye, z1), (x1, ye, z1), (x1, 0, z0), (x0, 0, z0)); p.collide_quad((x0, ye, -2.2), (x1, ye, -2.2), (x1, ye, z1), (x0, ye, z1)); p.collide_quad((x1, 0, -1), (x0, 0, -1), (x0, 0, z0), (x1, 0, z0))
            for xx in (x0, x1): p.collide_quad((xx, ye, -2.2), (xx, 0, -1), (xx, 0, z0), (xx, ye, z1))
    with b.at(x, y, 8.03, rot=119.95, lod=MID) as p:
        for s in (-1, 1): z0, z1 = h + q, h + q + ye * k; p.handrail([(s * (a + w / 2), -.12, z0 - .12 * k), (s * (a + w / 2), ye + .18, z1 + .18 * k)], h=.58, r=.021, mat="paint_black", post=1.2, end=.30)


def pavilion(b, S):
    """Granite pavilion in front of the west side, two storeys. The skew front with four bays is a thick wall that stands on its own .7 m above a roof of grey metal with standing seams; in the north the glass of the stair
    ends under the thin edge of that roof. Entrance under a small canopy. Shape after dorms/102 and 106; heights from the lidar: roof 11.67..11.84, top of the wall 12.3..12.5."""
    A, C, T, VW = np.array((-2.70, -12.74)), np.array((16.45, -7.60)), .80, -7.45; F_, ZR = 3.72, 11.72; D = (C - A) / np.linalg.norm(C - A); N = np.array((-D[1], D[0]))      # u, v along and away from the main wall
    P0 = A + (0, T / N[1]); Q0 = P0 + D * (VW - P0[1]) / D[1]; e, p, a, c, d, q = S(A[0], -7.40), S(*P0), S(*A), S(*C), S(C[0], -7.40), S(*Q0)                                # p, q: inner line of the thick wall
    g = run(b, [e, p], ZR, None, GR, closed=False, below=.35, name="stair of the pavilion")[0]; w = run(b, [p, a, c], 12.40, None, GR, closed=False, below=.35, name="pavilion"); n_, f = w[0], w[1]
    w.band(12.03, Profile().to(.03, 0).to(.03, .37).to(0, .37), GY, tint=140, lod=ALL, tol=(0, .01, .15)); face(b, [(*r, 12.40) for r in (p, a, c, d, q)], (0, 0, 1), GY, tint=140)
    face(b, [(*p, ZR - .02), (*q, ZR - .02), (*q, 12.40), (*p, 12.40)], (*_n(a, c), 0), GR); b.poly([(*S(*r), ZR) for r in ((A[0], VW), P0, Q0)], "roof_metal", tint=215, uv=np.array([(A[0], VW), P0, Q0]), lod=ALL)      # seams at right angles to the main wall
    o = -np.array(_n(e, p)); b.extrude([e, tuple(e + o * .28), tuple(p + o * .28), p], ZR - .30, ZR + .035, SCR_, tint=120, bottom=True, bevel=0, lod=ALL)                       # edge of the roof over the glass
    m0, m1 = S(A[0], -7.555), S(Q0[0] - .25, -7.555); face(b, [(*m0, ZR), (*m1, ZR), (*m1, ZR + .16), (*m0, ZR + .16)], tuple(np.subtract(S(0, -1), S(0, 0))) + (0,), "metal_taupe", tint=90, lod=MID)
    spout(n_, .14, ZR - .27, F_ + .02, eave=.20, neck=0, funnel=None, mat=PIPE, fall=.36)
    b.pipe([(*S(-.70, -7.635), ZR + .20), (*S(-.82, -7.66), ZR + .11), (*S(-2.62, -7.66), ZR + .09)], .055, PIPE, n=(8, 0, 0), lod=FINE)                                         # the downpipe of the main roof runs on to the edge
    for u in (2.95, 7.5, 11.5, 16.0): f.put(G3, u, 9.02)
    B_ = lambda w_: Bay(w_, 2.75, (.45, w_ - .52), (2.18,), mat=WH, cap=(.065, .055), glass="glass_curtain", use="lobby", depth=.20)
    for u, w_ in ((7.5, 2.30), (11.5, 2.40), (16.0, 2.55)): f.put(B_(w_), u, F_)
    f.put(Bay(3.0, 2.80, (.48, 2.30), (2.25,), doors={1: (2.25, 2, WOOD)}, dmat=WOODEN, mat=WH, cap=(.065, .055), glass="glass_window", use="lobby", depth=.16), 3.0, F_)
    m, o = (np.array(c) - np.array(a)) / f.L, -np.array(_n(a, c)); P_ = lambda u, v: tuple(np.array(a) + m * u + o * v); flag(b, [P_(1.0, -.1), P_(1.0, 3.3), P_(5.2, 3.3), P_(5.2, -.1)], F_ - .02, "walk_concrete", d=.6)
    canopy(b, f, 1.15, 4.85, depth=2.6, zw=7.35, zf=7.72, rods=(1.45, 4.55), beams=(1.25, 4.75), z_rod=9.35, bot=6.75)
    g.put(Bay(4.0, 7.6, (.80, 1.60, 2.40, 3.20), (1.9, 3.7, 4.2, 6.2), mat=WH, cap=(.06, .055), glass="glass_curtain", use="stair", depth=.08), 2.15, F_ + .03)
    b.foot_ok(4, "glass fronts of the pavilion stand on its floor, photo dorms/102", x=14.0, y=-18.0, r=5.5); b.foot_ok(4, "glazed staircase corner of the pavilion, photo dorms/102", x=9.7, y=-8.1, r=2.5)
    b.foot_ok(4, "glass front of the common room stands on the walk, photo dorms/106", x=26.2, y=-22.96, r=1.5); b.note("Few Hall, pavilion: plan from the lidar (.2 m), front from photograph dorms/102, bars of the stair glass after its shape there")


# ============================================================================================ Evans Hall
def evans():
    b = Building("evans", "Evans Hall", osm=["way/167837152"], origin=(-90, 435), angle=-6.8, floors=(8.0, 11.9, 15.15, 18.4, 21.6)); b.services = None; b.thrift = "far"; S = frame(b, (-107.5, 414.8), -121.1); I = lambda u: u
    XE, YS, YN, XW, U0, U1, V0, V1 = 14.65, -4.0, 9.95, -14.20, -14.96, 15.60, -6.25, 7.78; e0, e1 = np.array(S(U0, V1)), np.array(S(U0, 0)); K0 = tuple(e0 + (e1 - e0) * ((-3.5 - e0[0]) / (e1 - e0)[0]))
    w = run(b, [(-3.5, YS), (XE, YS), (XE, YN), (5.9, YN), (5.9, 12.0), (-6.8, 12.0), (-6.8, YN), (XW, YN), cross(S, V0, x=XW), S(-7.5, V0), S(-7.5, -7.95), S(5.0, -7.95), S(5.0, V0), S(U1, V0), S(U1, V1), S(U0, V1), K0], ZS + .02, None, ST, name="walls")
    s0, s1, s2, s3, s4, s5, s6, s7, s8, s9, s10, s11, s12, s13, s14, s15, s16 = [w[i] for i in range(17)]
    # ---- roof: planes and edges from the lidar (2 to 6 cm); the steeper strip in the angle rises to the ridge of the western slope
    UR, XQ = -15.85, -1.90; q = cross_u(S, UR, XQ)
    rg = [(15.84, -5.19), (15.84, 11.15), (7.1, 11.15), (7.1, 13.2), (-8.0, 13.2), (-8.0, 11.15), (-15.4, 11.15), cross(S, -7.5, x=-15.4), S(-8.7, -7.5), S(-8.7, -9.2), S(6.2, -9.2), S(6.2, -7.5), S(16.72, -7.5), S(16.72, 8.97), S(UR, 8.97), q, (XQ, -5.19)]
    r = b.roof(rg, ZE, 18.4, mat=TILE, tint=RED, tiles=dict(seg=3), pitches={15: 24.5}, valley="granite_mahogany", name="roof"); rake(b, r, S, UR, 13, 14, 15); eaves(b, r, w, [[*rg[15:], *rg[:15]]])
    zf, ze = (lambda v: ZE + (8.97 - v) * TAN_), (lambda x: ZE + (XQ - x) * float(np.tan(np.radians(24.5)))); n = (*(np.array(S(UR - 1, 0)) - np.array(S(UR, 0))), 0); V = lambda p: 8.97 - float(np.hypot(*(np.array(p) - np.array(S(UR, 8.97))))); t = cross_u(S, UR, -3.6)
    face(b, [(*S(UR, 8.97), ZS), (*q, ZS), (*q, zf(V(q))), (*S(UR, 8.97), ZE)], n, PIPE, tint=110, lod=ALL); face(b, [(*q, ZE), (*t, ze(t[0])), (*t, zf(V(t))), (*q, zf(V(q)))], n, PIPE, tint=110, lod=ALL)
    tower(b, [(-7.85, -8.45), (-3.5, -10.54), (-3.5, -2.72), (-7.85, -2.72)], 27.07, [(1, 2.30, 24.98, 2.75, 1.28), (1, 5.88, 24.98, 2.70, 1.28)])
    for x0, x1, yb, zb, yf, zf, ye in ((-9.75, -5.85, 6.25, 25.78, 9.35, 26.20, 11.15), (5.60, 9.60, 6.25, 25.78, 9.35, 26.20, 11.15), (-1.85, 2.10, 8.65, 25.66, 12.35, 26.09, 13.20)): shed(b, x0, x1, yb, zb, yf, zf, ye)
    # ---- side of the south wing towards the field
    f = s14; L = f.L; f.put(A4, 2.6, TS_); f.put(A4, 25.25, TS_); f.put(A4, 28.4, TS_); X = (6.8, 10.7, 14.15, 17.8, 21.45); cols(f, I, X, A3, TS_); cols(f, I, X, T3, HZ); cols(f, I, (*X, 28.5), G3, 9.02); f.put(G3, 25.2, 9.02)
    TALL = ((15.45, 20.60, (.50, 2.15, 3.25, 3.70)), (8.95, 14.20, (1.75, 3.20, 3.70))); bays(f, 1.90, 3.80, TALL, (1.35, 2.55), "L"); field(f, 0, 4.45, 8.92, 20.75); [bays(f, u, 2.45, UPS, (1.22,)) for u in (25.2, 28.4)]; field(f, 23.45, 29.95, 12.62, 20.68)
    for u, z0 in ((8.65, 6.9), (15.9, 7.7), (23.2, 7.7)): pipe(f, u, 0, z0)
    joints(f, [(u, (11.9, 21.4)) for u in (5.0, 12.4, 19.6)], ((18.9, (4.45, 23.45)), (15.68, (4.45, 23.45)), (12.44, (4.45, 23.45))))
    # ---- side of the north wing towards the field, end towards the court
    f = s0; ax = lambda x: np.asarray(x, float) + 3.5; cols(f, ax, (-1.6, 2.0, 5.6, 9.25), A3, TS_); f.put(A2, ax(13.2), TS_); cols(f, ax, (-1.65, 1.95, 5.6, 9.2), T3, HZ); bays(f, ax(13.375), 2.55, UP3 + GRD, (1.28,), "R"); field(f, ax(11.35), f.L, 7.6, 20.62); [big(f, float(ax(x))) for x in (2.0, 5.5, 9.1)]; b.foot_ok(4, "windows of the common rooms reach down to the terrace, photo dorms/093", x=5.5, y=-4, r=7)
    for x in (-.15, 10.75): pipe(f, float(ax(x)), 0, 7.8)
    joints(f, [(float(ax(x)), (11.9, 21.4)) for x in (3.8, 7.4)], ((18.9, (0, ax(11.35))), (15.68, (0, ax(11.35))), (12.44, (0, ax(11.35))))); court_end(b, s1, lambda d: d, False); flag(b, ring(XE - .1, -1.85, 17.7, 5.45), 7.95, "paver_brick", d=.6)
    # ---- link: blank panels in two columns, the pipe between them
    f = s16; [f.put(Panel_, u, z) for u in (f.L * .28, f.L * .70) for z in (*HZ, TS_ + .02)]; pipe(f, f.L * .49, 0, 7.8)
    # ---- northern sides after the oblique views of 2024 from the north-east; the ground storey is behind trees there
    f = s2; bays(f, 1.2, 2.4, UP3 + GRD, (1.2,), "L"); field(f, 0, 2.95, 7.6, 20.62); f.put(A2W, 1.4, TS_); cols(f, I, 5.5, A2, TS_); cols(f, I, 5.5, S2, HZ); cols(f, I, 7.6, A0, TS_); cols(f, I, 7.6, SL, HZ); cols(f, I, 5.5, G2, 9.02); cols(f, I, 7.6, G1, 9.02); pipe(f, 3.35, 0, 7.8)
    f = s4; X = (2.55, 5.4, 7.3, 10.15); cols(f, I, X, A2, TS_); cols(f, I, X, S2, HZ); cols(f, I, X, G2, 9.02); field(f, 4.45, 8.25, B0 + .39, B1); [pipe(f, u, 0, 7.8) for u in (1.1, 11.5)]
    f = s6; cols(f, I, 1.9, A0, TS_); cols(f, I, 1.9, SL, HZ); cols(f, I, 5.2, A2, TS_); cols(f, I, 5.2, S2, HZ); cols(f, I, 1.9, G1, 9.02); cols(f, I, 5.2, G2, 9.02); pipe(f, 3.4, 0, 7.8)
    # ---- west and south-west, every column after dorms/106
    f = s7; f.put(A2, 1.2, TS_); f.put(A2, 5.3, TS_); f.put(A3, 8.0, TS_); f.put(A4, 11.2, TS_); cols(f, I, (1.15, 5.35, 8.0, 11.1), S2, HZ); cols(f, I, (1.6, 8.1, 11.1), G2, 9.02); f.put(G1, 5.2, 9.02); pipe(f, 3.85, 0, 7.8)
    with f.on() as p: drum(p, 4.55, 10.15)
    f = s8; X = (.95, 3.6, 6.5); cols(f, I, X, A2, TS_); cols(f, I, X, S2, HZ); cols(f, I, X, G2S, 9.98); pipe(f, 5.0, 0, 8.6)
    f = s10; X = (2.5, 5.35, 7.2, 10.0); cols(f, I, X, A2, TS_); cols(f, I, X, S2, HZ); cols(f, I, X, G2S, 9.98); field(f, 4.4, 8.1, B0 + .39, B1); [pipe(f, u, 0, 9.3) for u in (1.1, 11.2)]
    f = s12; X = (2.25, 5.5); cols(f, I, X, A2, TS_); cols(f, I, X, S2, HZ); cols(f, I, X, G2S, 9.98); f.put(A2, 9.2, TS_); bays(f, f.L - .875, 1.75, STR, (), "R", t=.50); field(f, f.L - 2.3, f.L, 11.82, 20.75); pipe(f, 6.95, 0, 9.3)
    f = s13; L = f.L; bays(f, .80, 1.60, STR, (), "L", t=.50); field(f, 0, 2.35, 11.82, 20.75); bays(f, L - 2.065, 4.13, TALL, (1.35, 2.75), "R"); field(f, L - 4.75, L, 8.92, 20.75); f.put(A2, 1.55, TS_); f.put(A2, 6.0, TS_); f.put(A4W, 11.1, TS_); cols(f, I, 6.0, S2, HZ); f.put(G2S, 6.0, 9.98); pipe(f, 8.3, 0, 8.2)
    joints(f, [(3.9, (11.9, 21.4))], ((18.9, (2.35, L - 4.75)), (15.68, (2.35, L - 4.75)), (12.44, (2.35, L - 4.75)))); joints(s7, [(6.7, (11.9, 21.4)), (9.6, (11.9, 21.4))], (18.9, 15.68, 12.44))
    finish(b, w, [(0, ax(11.35), s0.L), (1, 0, 1.95), (1, s1.L - 2.80, s1.L), (2, 0, 2.95), (12, s12.L - .001, s12.L), (13, s13.L - 4.75, s13.L), (14, 0, 4.45)]); [raft(b, f) for f in (s0, s1, s2, s4, s6, s7, s8, s10, s12, s13, s14)]
    b.note("Evans Hall: windows of the ground storey on the north, north-west and south-west behind trees, louvres in the fronts of the three northern dormers; the link's blank panels are measured to about .3 m")
    rods(b, (((-7.0, 2.98), (7.5, 2.98)), ((-17.7, -29.95), (-8.0, -8.45)))); boots(b); return b


def _n(a, c):
    """Unit normal to the left of a -> c."""
    d = np.array(c, float) - np.array(a, float); d /= np.linalg.norm(d); return (-d[1], d[0])


HALLS = (few, evans)
def build(): return [f() for f in HALLS]


if __name__ == "__main__":
    A = [a for a in sys.argv[1:] if not a.startswith("-")]
    for f in HALLS:
        if not A or f.__name__ in A: f().save(budget=(60000, 9000, 1500), check="--check" in sys.argv)
