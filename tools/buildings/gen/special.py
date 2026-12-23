"""What a rule cannot know: hand-written parts of generated buildings that everybody walks past. One function per building; build.py calls it after the doors and before the windows.

A function works on the Gen object: g.shell("name") finds a piece of own.json, f.put / g.reserve take the place on a wall, g.sp["window"] = None keeps the rule from adding windows,
f.bare = True keeps plinth, gravel and bands away from a wall."""
from __future__ import annotations
import numpy as np, shapely
from shapely.geometry import Polygon
from kit import *

SPECIAL = {}


def turn(a, b): """Angle between two compass directions."""; return abs((a - b + 180) % 360 - 180)


def special(bid):
    def put(fn): SPECIAL[bid] = fn; return fn
    return put


def bays(L, n, corner, pier):
    """Clear openings between n + 1 piers of a front: [(u of the middle, width)]."""
    s = L / n; e = [corner] + [k * s for k in range(1, n)] + [L - corner]; return [((a + (pier / 2 if k else 0) + c - (pier / 2 if k < n - 1 else 0)) / 2, c - a - (pier / 2 if k else 0) - (pier / 2 if k < n - 1 else 0)) for k, (a, c) in enumerate(zip(e[:-1], e[1:]))]


def splayed(p, x, z, w, h, y, *, win=(.55, 1.8), sill=1.0, rim=.085, deep=.25, fr=.11, up=.11, mat="stucco_tan", tint=None, glass="glass_window", sides=True):
    """Precast panel with its lower left corner at (x, z): a flat rim, four faces slanting back to a raised frame round a slit window."""
    q = lambda a, b, c, d: [(a, b), (c, b), (c, d), (a, d)]; cx = x + w / 2; O, A = q(x, z, x + w, z + h), q(x + rim, z + rim, x + w - rim, z + h - rim); G = q(cx - win[0] / 2, z + sill, cx + win[0] / 2, z + sill + win[1]); I = q(cx - win[0] / 2 - fr, z + sill - fr, cx + win[0] / 2 + fr, z + sill + win[1] + fr); yb, yg = y + deep, y + deep + .05
    p.frame(x, x + w, z, z + h, rim, y, y, mat, lod=FINE)
    for l, U, V in ((FINE, A, I), ((1,), O, G)):
        for k in range(4): a, b, c, d = U[k], U[(k + 1) % 4], V[(k + 1) % 4], V[k]; p.quad((a[0], y, a[1]), (b[0], y, b[1]), (c[0], yb, c[1]), (d[0], yb, d[1]), mat, tint=tint, lod=l)
    p.frame(I[0][0], I[2][0], I[0][1], I[2][1], fr, yb - up, yg, mat, lod=FINE, outer=yb if sides else 0.0)
    p.quad(*[(a, yg, b) for a, b in G], glass, lod=FINE); p.quad(*[(a, yb, b) for a, b in G], glass, lod=(1,)); p.quad(*[(a, y - .02, b) for a, b in G], glass, lod=FAR)


def panel_bay(w, h, cols, rows, *, depth=.28, gap=.03, tint=None, sides=True, seeds=0, **kw):
    """An opening between two piers filled with cols x rows splayed panels."""
    def draw(p):
        pw, ph = (w - gap * (cols - 1)) / cols, (h - gap * (rows - 1)) / rows
        p.quad((-w / 2, depth, 0), (w / 2, depth, 0), (w / 2, depth, h), (-w / 2, depth, h), kw.get("mat", "stucco_tan"), lod=FAR)
        for i in range(1, cols): x = -w / 2 + i * (pw + gap) - gap; p.quad((x, depth + .02, 0), (x + gap, depth + .02, 0), (x + gap, depth + .02, h), (x, depth + .02, h), "shadow_void", lod=MID)
        for j in range(1, rows): z = j * (ph + gap) - gap; p.quad((-w / 2, depth + .02, z), (w / 2, depth + .02, z), (w / 2, depth + .02, z + gap), (-w / 2, depth + .02, z + gap), "shadow_void", lod=MID)
        for j in range(rows):
            with p.at(0, 0, 0, room=(seeds * 37 + j * 91) % 256): [splayed(p, -w / 2 + i * (pw + gap), j * (ph + gap), pw, ph, depth, tint=tint, sides=sides, **kw) for i in range(cols)]
    return Opening(w, h, depth=depth, extra=draw)


def slot_bay(w, h, slots, *, depth=.85, panel="stucco_grey", tint=None, sw=.34):
    """An opening between two columns, closed far back by rough panels with narrow dark windows from floor to ceiling between them."""
    def draw(p):
        c = (np.arange(1, slots + 1) / (slots + 1) - .5) * w; e = np.r_[-w / 2, c, w / 2]
        for k in range(slots + 1):
            a, b = e[k] + (sw / 2 if k else 0), e[k + 1] - (sw / 2 if k < slots else 0); p.quad((a, depth, 0), (b, depth, 0), (b, depth, h), (a, depth, h), panel, tint=tint)
        for x in c:
            p.quad((x - sw / 2, depth + .16, 0), (x + sw / 2, depth + .16, 0), (x + sw / 2, depth + .16, h), (x - sw / 2, depth + .16, h), "glass_dark", lod=MID); p.quad((x - sw / 2, depth, 0), (x + sw / 2, depth, 0), (x + sw / 2, depth, h), (x - sw / 2, depth, h), "glass_dark", lod=FAR)
            for s in (-1, 1): v = [(x + s * sw / 2, depth, 0), (x + s * sw / 2, depth + .16, 0), (x + s * sw / 2, depth + .16, h), (x + s * sw / 2, depth, h)]; p.poly(v if s < 0 else v[::-1], "concrete_smooth", lod=MID, tint=70)
    return Opening(w, h, depth=depth, extra=draw, lod2=True)


def hood(p, w, z0, z1, ztop, out=1.05, mat="concrete_white", tint=None, cols=5):
    """Box over a shop-like window: white front and cheeks, a sloping skylight on top. x = 0 in its middle, y = 0 in the wall."""
    a = w / 2; b = -.06; p.quad((-a, -out, z0), (a, -out, z0), (a, -out, z1), (-a, -out, z1), mat, tint=tint); zj = z0 + (z1 - z0) * .6; p.quad((-a, -out - .003, zj), (a, -out - .003, zj), (a, -out - .003, zj + .02), (-a, -out - .003, zj + .02), "shadow_void", lod=FINE)
    for s in (-1, 1): v = [(s * a, 0, z0), (s * a, -out, z0), (s * a, -out, z1), (s * a, b, ztop), (s * a, 0, ztop)]; p.poly(v if s < 0 else v[::-1], mat, tint=tint)
    p.quad((-a, 0, z0), (a, 0, z0), (a, -out, z0), (-a, -out, z0), mat, tint=tint, lod=MID); d = np.array([0, b + out, ztop - z1]); L = np.hypot(*d[1:]); n = np.array([0, -d[2], d[1]]) / L; at = lambda x, t, k=0.0: tuple(np.array([x, -out, z1]) + d * t + n * k)
    p.quad(at(-a, 0), at(a, 0), at(a, 1), at(-a, 1), "glass_dark")
    for x, ww in [(-a + .05, .1), (a - .05, .1)] + [(-a + w * k / cols, .05) for k in range(1, cols)]: p.quad(at(x - ww / 2, 0, .05), at(x + ww / 2, 0, .05), at(x + ww / 2, 1, .05), at(x - ww / 2, 1, .05), "bronze_dark", lod=MID)
    p.box(-a - .02, a + .02, -out - .04, -out + .1, z1 - .12, z1 + .07, "bronze_dark", skip="B", lod=MID)


PINK = "granite_pink" if "granite_pink" in MAT else "granite"; SLABS = "slate_paving" if "slate_paving" in MAT else "step_concrete"


def granite(b, path, top, thick=.42, base=None, **kw):
    with b.at(tint=235): b.garden_wall(path, top, PINK, thick=thick, coping=.12, coping_mat=PINK, over=.03, base=base, **kw)


@special("way/43318134")
def clifton_1462(g):
    """1462 Clifton Road: white concrete frame, splayed precast panels, hoods over the plaza windows, the deep entrance and the terrace in front of it.
    Measured in the lidar (terrace 15.4, plaza 11.3, stairs between x 48.6 and 59) and read off photographs 001, 006 to 010; the sides away from the promenade follow the front."""
    b, q = g.b, g.sp; T, W = g.shell("tower"), g.shell("wing"); tan = 14; white = q["wall"][0]["tint"]; z1, z2 = 19.85, 31.8
    for f in T.w:  # three storeys of panels on all four sides
        n = round(f.L / 7.31); f.bare = f.head > 200 and f.head < 280
        for k, (u, w) in enumerate(bays(f.L, n, .6, .47)): f.put(panel_bay(w, z2 - z1, 4, 3, tint=tan, sides=f.bare, seeds=k + f.i * 9), u, z1, use="lab", floor=z1); g.reserve(f, u - w / 2, u + w / 2, z1, z2)
        if f.bare: front = f
        elif not g.open(f, 5, f.L - 5, 17.5): continue  # behind the low wing
        else:
            for k, (u, w) in enumerate(bays(f.L, n, .6, .47)):
                zb = max(15.55, float(f.gr[g.over(f, u - w / 2, u + w / 2)].max()) + .75); h = 18.95 - zb
                if h < 2.6 or not g.free(f, u - w / 2, u + w / 2, zb, 18.95) or not g.open(f, u - w / 2, u + w / 2, zb): continue
                f.put(panel_bay(w, h, 4, 1, tint=tan, sides=False, seeds=k + 60 + f.i * 9, win=(.55, 1.7), sill=.85), u, zb, use="lab", floor=15.5); g.reserve(f, u - w / 2, u + w / 2, zb, 18.95)
    for f in W.w:  # the low wing: columns, a deep roof beam, rough panels with dark slots far behind them
        if f.L < 12 or not g.open(f, f.L * .3, f.L * .7, 17.5): continue
        n = max(1, round(f.L / 7.31)); k3 = 3 if f.L > 38 else 2; f.bare = True
        for u, w in bays(f.L, n, .5, .47):
            zb = max(15.45, float(f.gr[g.over(f, u - w / 2, u + w / 2)].max()) + .04); f.put(slot_bay(w, 18.35 - zb, k3, tint=150), u, zb, use="office"); g.reserve(f, u - w / 2, u + w / 2, zb, 18.35)
            with f.on(u, zb) as p: p.quad((-w / 2, 0, .004), (w / 2, 0, .004), (w / 2, .85, .004), (-w / 2, .85, .004), "step_concrete", lod=FINE, tint=90)
    b.foot_ok(4, "photographs 008 and 009: the dark slots of the low wing run down to the floor")
    # ------------------------------------------------------------ the plaza side: hoods, dark glass below them, the entrance in the first bay
    f = front; B = bays(f.L, 9, .6, .47); u, w = B[0]; zf = 15.44; back = f.recess(Void(w, 18.85 - zf, depth=2.4), u, zf); back.zone(-99, 99, "marble_calico", 90); gw = back.L - .45; back.put(Curtain(gw, 2.86, cols=[.13, .29, .45, .52, .68, .84], rows=[.86], cap=(.07, .08), mat="paint_black", glass="glass_curtain", doors={1: Leaf("g", (), handle="pull", stile=.09), 2: Leaf("g", (), handle="pull", stile=.09, hand="left"), 4: Leaf("g", (), handle="pull", stile=.09), 5: Leaf("g", (), handle="pull", stile=.09, hand="left")}), back.L / 2 - .1, zf, use="lobby", floor=zf)
    with f.on(u, zf) as p:
        p.quad((-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 2.5, 0), (-w / 2, 2.5, 0), "step_stone", tint=100); p.collide_quad((-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 2.5, 0), (-w / 2, 2.5, 0)); [p.revolve(Profile(.11, 0).to(.11, .012).to(.08, .012), "lamp_glow", n=(12, 0, 0)) for _ in ()]
        for x in (-2.0, 0, 2.0):
            with p.at(x, 1.1, 18.835 - zf, tilt=(180, 0)) as c: c.revolve(Profile(.12, 0).to(.12, .012), "paint_white", n=(12, 0, 0)); c.revolve(Profile(.09, .0125).to(.09, .014), "lamp_glow", n=(12, 0, 0)); c.mark("light", 0, 0, .05)
    with f.on(u, 0) as p: p.letters("1462", .62, "sign_dark", z=19.13, raised=.05, width=1.75)
    g.done_doors.append(dict(d=dict(kind="main"), f=f, u=u, z=zf, op=Door(1.9, 2.4), w=1.9)); lamps = []
    for k, (u, w) in enumerate(B[1:], 1):
        gr = float(f.gr[g.over(f, u - w / 2, u + w / 2)].max()); zb = max(11.34, gr + (.0 if k == 3 else .12)); hh = 14.4 - zb; lib = k == 3
        f.put(Curtain(w, hh, cols=[.17, .335, .5, .665, .83] if lib else 5, rows=[2.45 / hh] if lib else [.33], cap=(.06, .07), mat="paint_black", glass="glass_curtain", doors={c: Leaf("g", (), handle="pull", stile=.09, hand="left" if c % 2 else "right") for c in (1, 2, 3, 4)} if lib else None, depth=.5), u, zb, use="lobby" if lib else "library", floor=zb); g.reserve(f, u - w / 2, u + w / 2, zb, 19.0)
        with f.on(u, 0) as p:
            hood(p, w - .25, 14.45, 17.0, 18.45, tint=white); p.quad((-w / 2, -.004, 18.5), (w / 2, -.004, 18.5), (w / 2, -.004, 18.9), (-w / 2, -.004, 18.9), "louver", lod=MID)
            if lib:
                p.collide_quad((-w / 2, .5, zb), (w / 2, .5, zb), (w / 2, .5, 14), (-w / 2, .5, 14)); p.quad((-w / 2, 0, zb), (w / 2, 0, zb), (w / 2, .5, zb), (-w / 2, .5, zb), "step_stone")
                with p.at(0, -1.054, 0) as s: [s.letters(t, h, "sign_dark", z=z, raised=.03) for t, h, z in (("WOODRUFF", .25, 15.68), ("HEALTH SCIENCES CENTER", .25, 15.28), ("LIBRARY", .25, 14.88))]
                for x in (-1.6, 0, 1.6):
                    with p.at(x, -1.054, 16.45) as s: s.wall_light("flood")
    g.done_doors.append(dict(d=dict(kind="main"), f=f, u=B[3][0], z=11.34, op=Door(1.9, 2.4), w=1.9))
    # ------------------------------------------------------------ the terrace and the stairs to the plaza
    y0 = float(f.a[1]); x0, x1, ye = 20.0, 48.6, -21.4; zt = 15.42; s0, s1 = y0 - 6.0, y0 - 11.2; low = lambda *P: min(float(b.ground(*p)) for p in P) - .5
    b.extrude([(x0, ye), (x1, ye), (x1, y0), (x0, y0)], low((x1, ye), (x1, y0), (x1, -10)), zt, PINK, cap_mat=SLABS, collide=True)
    n = 9; X = np.linspace(x0 - 3.2, x0, 2); Y = np.linspace(ye, y0, n); G = np.array([[(x, y, max(zt if i else -99, float(b.ground(x, y)) + .012)) for y in Y] for i, x in enumerate(X)]); b.grid(G, SLABS, lod=MID)
    granite(b, [(x1 - .22, y0 - .1), (x1 - .22, s0 + .2)], zt + 1.05, base=11.0); granite(b, [(x1 - .22, s1 - .2), (x1 - .22, ye)], zt + 1.05, base=11.0)
    r, t, n1, n2, ld = .1555, .33, 10, 16, 1.7; X = x1; Z = zt; w = s0 - s1
    with b.at(x1, (s0 + s1) / 2, zt, rot=90) as p:
        p.steps(w, n1, r, t, "step_concrete", landing=0, below=.9)
        with p.at(0, -(n1 - 1) * t, -n1 * r) as c: c.extrude([(-w / 2, -ld), (w / 2, -ld), (w / 2, 0), (-w / 2, 0)], -2.8, 0, "step_concrete", collide=True)
        with p.at(0, -(n1 - 1) * t - ld, -n1 * r) as c: c.steps(w, n2, r, t, "step_concrete", landing=0, below=.9)
        L1 = (n1 - 1) * t; L2 = L1 + ld; L3 = L2 + (n2 - 1) * t; foot = [(0, 0), (L1, -n1 * r), (L2, -n1 * r), (L3, -(n1 + n2) * r), (L3 + .7, -(n1 + n2) * r)]
        for s in (-1, 1):
            p.handrail([(s * (w / 2 - .1), -d, h) for d, h in foot[:4]], end=.3, rails=1, post=1.65)
            for d, h in ((1.2, -.45), (L1 + .8, -n1 * r), (L2 + 1.6, -n1 * r - .75), (L2 + 3.8, -n1 * r - 1.75)):
                with p.at(s * (w / 2 - .002), -d, h + .42, rot=90 if s < 0 else -90) as c: c.disc(0, 0, 0, .13, .09, "lamp_glow", 10, r1=.05); c.mark("light", 0, -.15, 0)
    for y in (s0 + .21, s1 - .21): granite(b, [(x1 + d, y) for d, _ in foot], [zt + h + 1.05 for _, h in foot], base=10.9)
    with b.at(x1 - 2.2, y0 - 5.7, zt) as p: p.handrail([(0, 0, 0), (0, 4.6, 0)], rails=2, h=.95) if False else None
    b.handrail([(50.4, y0 - .5, zt), (50.4, y0 - .5, zt)], rails=1) if False else None
    for v in ([(x0, ye), (x1, ye), (x1, y0), (x0, y0)], [(x1 + L3 - .5, y0 - 30), (112, y0 - 30), (112, y0), (50.2, y0), (50.2, s0 + .45), (x1 + L3 - .5, s0 + .45)]): b.paving.append(np.round(b.campus(np.array(v)), 2).tolist())
    g.pads += [Polygon([(x0 - 3, ye), (x1, ye), (x1, y0), (x0 - 3, y0)]), Polygon([(x1, y0), (112, y0), (112, y0 - 8), (x1, y0 - 8)])]; b.note("1462 Clifton Road: terrace, stairs and the west front are measured; the lower storey of the south and east sides and the far edge of the terrace toward the School of Medicine are guesses.")
    q["window"] = None; g.walks = [k for k in g.walks if k["f"] is not front and k["f"] not in list(W.w)]


@special("way/51283225")
def eagle_15(g):
    """15 Eagle Row: white porch of two storeys in front of the door, after photograph fraternity/005 (44.8 px = 1 m on its front): four tapered piers, a balcony with balusters, two posts and a frieze
    with a low arch. It has no roof: the lidar of 2018 sees the balcony floor through it."""
    f = next(f for f in g.shell("main").w if turn(f.head, 167) < 10); u0 = f.u_of(17.0, 0); a, D = 3.8, float(f.a[1]) + 1.0; z0, z1, zb, za, zt = -6.315, -3.2, -2.55, -.3, 1.33; W = "paint_white"
    box4 = lambda h, z, y: np.array([(-h, y - h, z), (h, y - h, z), (h, y + h, z), (-h, y + h, z)])
    with f.on(u0, 0) as p:
        low = min(g.ground(f, u0 + k * a, o) for k in (-1.03, -.5, 0, .5, 1.03) for o in (.3, D * .5, D, D + .5)) - .5; p.extrude([(-a - .1, -D - .15), (a + .1, -D - .15), (a + .1, 0), (-a - .1, 0)], min(low, z0 - .3), z0, "step_concrete", collide=True)
        for x in (-a + .38, -1.28, 1.28, a - .38):
            with p.at(x, -D + .4, 0) as q: q.box(-.42, .42, -.42, .42, z0, z0 + .28, W, skip="D", lod=MID); q.loft([box4(.37, z0 + .02, 0), box4(.28, z1, 0)], W, smooth_u=False); q.collide_box(-.37, .37, -.37, .37, z0, z0 + 2.5)
        p.box(-a, a, -D, 0, z1, zb - .1, W, skip="TB"); p.box(-a - .07, a + .07, -D - .07, 0, zb - .1, zb, W, skip="TB"); p.quad((-a - .07, -D - .07, zb), (a + .07, -D - .07, zb), (a + .07, 0, zb), (-a - .07, 0, zb), "step_concrete")
        for x in (-a + .3, a - .3):
            with p.at(x, -D + .3, 0) as q: q.loft([box4(.27, zb, 0), box4(.23, za + .02, 0)], W, smooth_u=False)
        t = np.linspace(np.pi, 0, 13); o = a - .5; arch = [(np.cos(v) * o, za + np.sin(v) * .36) for v in t]
        with p.at(0, -D, 0, tilt=(90, 0)) as q: q.extrude([(-a, za)] + arch + [(a, za), (a, zt), (-a, zt)], -.42, 0, W)
        for s in (-1, 1): x0, x1 = sorted((s * a, s * (a - .42))); p.box(x0, x1, -D + .42, 0, za + .1, zt, W, skip="FBT")
        for x0, x1, y0, y1 in ((-a - .12, a + .12, -D - .12, -D + .5), (-a - .12, -a + .5, -D + .5, 0), (a - .5, a + .12, -D + .5, 0)): p.box(x0, x1, y0, y1, zt, zt + .27, W, skip="B" if y1 == 0 else "")
        for x in (-1.25, 1.25): p.box(x - .09, x + .09, -D + .22, -D + .4, zb, zb + 1.08, W, skip="D", lod=MID)
        p.handrail([(-a + .5, -D + .31), (a - .5, -D + .31)], h=1.0, kind="pickets", mat=W, z=zb, spacing=.15)
        for s in (-1, 1): p.handrail([(s * (a - .3), -D + .55), (s * (a - .3), -.05)], h=1.0, kind="pickets", mat=W, z=zb, spacing=.15)
        gz = max(g.ground(f, u0 + a + k, D - .3) for k in (.2, 1.5, 2.8)); p.handrail([(a + .1, -D + .25), (a + 2.9, -D + .25)], h=1.0, kind="pickets", mat=W, z=gz - .02, spacing=.15)
        p.letters("15", .22, "sign_dark", x=-1.28, z=z1 - .42, y=-D + .09)
        p.quad((-.7, -D * .5 - .08, z1 - .02), (-.7, -D * .5 + .08, z1 - .02), (.7, -D * .5 + .08, z1 - .02), (.7, -D * .5 - .08, z1 - .02), "lamp_glow", lod=MID); p.mark("light", 0, -D * .5, z1 - .1, light="ceiling")
    b_note = g.b.foot_ok(4, "photograph fraternity/005: the window beside the porch stands low over its floor", x=18.9, y=1.3, r=1.0); k = g.over(f, u0 - a, u0 + a); f.gr[k] = np.minimum(f.gr[k], z0); f.paved[k] = True; w = dict(g.sp["window"])
    for s in (-1, 1): g.window_at(f, u0 + s * 2.55, 0, {**w, "w": 1.5, "h": 2.1, "sill": .35}, room=7 + s)
    for i, x in enumerate((-2.1, 0, 2.1)): g.window_at(f, u0 + x, 1, {**w, "w": 1.5, "h": 2.25, "sill": max(.02, zb + .03 - g.level[1]), "panes": "2 leaves of 2x4"}, room=20 + i)
    g.reserve(f, u0 - a - .1, u0 + a + .1, -99, zt + .3); g.pad(f, u0 - a - .1, u0 + a + .1, D + .2)
    for v in g.walks:
        if v["f"] is f and abs(v["u"] - u0) < 2: v["out"] = D + .2
    for h in g.shell("main").w:  # white knees under the deep eaves
        n = int(h.L / 1.95)
        for u in (np.arange(n) + .5) * h.L / max(n, 1):
            if h is f and abs(u - u0) < a + .2 or not g.open(h, u - .1, u + .1, h.top - 1): continue
            with h.on(float(u), h.top + .0) as p: p.bracket(.1, .75, .42, W, kind="knee", lod=FINE)


@special("way/42562695")
def rollins(g):
    """O. Wayne Rollins Research Center: the front toward the lawn, read through the solved camera of photograph 004 (rms 1 pixel): twelve bays of 3.29 m, five storeys of 4.3 m,
    deep openings with a light above each, L-shaped fields of glass that climb from storey to storey, the entrance bay with its portal of precast concrete and pink granite."""
    b, q = g.b, g.sp; f = max((x for x in g.sides() if turn(x.head, 61) < 5), key=lambda x: x.L + (30 if x.a[1] < 1 else 0)); wing = [x for x in g.sides() if turn(x.head, 61) < 5 and x.L > 40 and x is not f]
    F = [15.6 + 4.3 * k for k in range(5)]; PINK, WHITE_ = "granite_pink", "paint_white"; w = 2.75; mid = lambda k: 60.52 - 3.29 * k; tint = q["wall"][0].get("tint"); wall = q["wall"][0]["mat"]
    deep = Window(w, 2.27, Fixed(2, 1, .05), depth=.62, frame=.05, mat="aluminium", use="lab")
    def unit(x, u, k):
        """One bay of one storey: deep window between two bands of granite, above it a light in a white frame."""
        if not g.free(x, u - w / 2, u + w / 2, F[k] - .1, F[k] + 3.09, .02) or float(x.gr[g.over(x, u - w / 2, u + w / 2)].max()) > F[k] + .1: return
        x.put(deep, u, F[k] + .05, use="lab", floor=F[k]); g.reserve(x, u - w / 2, u + w / 2, F[k] - .1, F[k] + 3.09)
        with x.on(u, F[k]) as p:
            for z0, z1 in ((-.10, .05), (2.32, 2.47)): p.quad((-w / 2, -.012, z0), (w / 2, -.012, z0), (w / 2, -.012, z1), (-w / 2, -.012, z1), PINK, lod=FINE)
            p.frame(-w / 2, w / 2, 2.47, 3.09, .055, -.025, -.012, WHITE_, lod=FINE); p.quad((-w / 2, -.012, 2.47), (w / 2, -.012, 2.47), (w / 2, -.012, 3.09), (-w / 2, -.012, 3.09), "glass_window", lod=FINE)
            p.quad((-w / 2, -.02, 2.47), (w / 2, -.02, 2.47), (w / 2, -.02, 3.09), (-w / 2, -.02, 3.09), WHITE_, lod=(1,)); p.quad((-w / 2 + .07, -.035, 2.54), (w / 2 - .07, -.035, 2.54), (w / 2 - .07, -.035, 3.02), (-w / 2 + .07, -.035, 3.02), "glass_window", lod=(1,)); p.quad((-w / 2, -.02, -.1), (w / 2, -.02, -.1), (w / 2, -.02, .05), (-w / 2, -.02, .05), PINK, lod=(1,))
    def field(k, a, m, c):
        """Glass over two storeys: bays a..c in the upper storey k + 1, only a..m in the lower one."""
        L = mid(a) - w / 2; zs = F[k + 1] - .65
        for u0, u1, z0, z1, rows in ((L, mid(m) + w / 2, F[k] + .05, zs - .02, []), (L, mid(c) + w / 2, zs, F[k + 1] + 3.09, [1.4 / 3.74])):
            n = round((u1 - u0) / 1.55); f.put(Curtain(u1 - u0, z1 - z0, cols=n, rows=rows or 1, cap=(.05, .05), hcap=(.09, .06), mat=WHITE_, glass="glass_curtain", depth=.12, use="atrium"), (u0 + u1) / 2, z0, floor=F[k]); g.reserve(f, u0, u1, z0 - .02, z1 + .02)
    # ------------------------------------------------------------ entrance bay between the wall and the block at its right
    zf = 15.61; zt = 35.94; a0, a1 = 62.40, 70.61; back = f.recess(Void(a1 - a0, zt - zf, depth=.95, passage=True), (a0 + a1) / 2, zf); g.reserve(f, a0, a1, zf, 38.2); U = lambda u: back.L / 2 + (u - (a0 + a1) / 2)
    back.put(Curtain(back.L - .1, zt - 28.35 - .1, cols=[.175, .36, .545, .73, .915], rows=[(32.15 - 28.35) / 7.49, (33.55 - 28.35) / 7.49], cap=(.05, .06), hcap=(.10, .07), mat=WHITE_, glass="glass_curtain", depth=.03, use="atrium"), back.L / 2, 28.35, floor=28.5)
    for z0, z1 in ((24.2, 27.4), (19.95, 23.1)):
        for u, ww in ((63.15, 1.3), (70.15, .75)): back.put(Curtain(ww, z1 - z0, cols=1, rows=[.72], cap=(.05, .05), hcap=(.06, .05), mat="aluminium", glass="glass_curtain", depth=.03, use="lobby"), U(u), z0)
    back.put(Curtain(1.3, 2.9, cols=1, rows=[.75], cap=(.05, .05), mat="aluminium", glass="glass_curtain", depth=.03, use="lobby"), U(63.15), zf + .05)
    door = Door(2.3, 2.45, leaves=2, leaf=Leaf("g", (), handle="bar"), transom=.5, mat="paint_black", kind="door", use="lobby")
    back.put(door, U(66.83), zf + .01); g.done_doors.append(dict(d=dict(kind="main"), f=back, u=U(66.83), z=zf + .01, op=door, w=2.3)); q["sign"] = None
    with f.on(0, 0) as p:
        kw = dict(tint=tint, bevel=0); p.box(68.36, 69.80, 0, .95, zf - .3, 28.53, wall, skip="DB", collide=True, **kw); p.box(63.88, 68.36, 0, .95, 27.41, 28.53, wall, skip="BR", **kw)
        for z0, z1 in ((23.03, 24.18), (18.71, 19.95)): p.box(a0, 68.36, 0, .95, z0, z1, wall, skip="BLR", **kw)
        for z0, z1 in ((zf, 18.71), (19.95, 23.03), (24.18, 27.41)):
            p.box(63.92, 65.43, .04, .95, z0, z1, PINK, skip="BTD", collide=z0 < 16, bevel=0); [p.box(63.9, 68.36, -.02, .9, za, zb, PINK, skip="BR", bevel=0, lod=MID) for za, zb in ((z1 - .14, z1), (z0, z0 + .14))[:1 if z0 < 16 else 2]]; p.box(68.22, 68.36, -.02, .9, z0, z1, PINK, skip="BR", bevel=0, lod=MID)
            if z0 > 16:
                p.quad((65.43, .70, z0), (68.22, .70, z0), (68.22, .70, z1), (65.43, .70, z1), "glass_curtain"); p.box(65.43, 68.22, .64, .70, z1 - .86, z1 - .76, WHITE_, skip="BLR", bevel=0, lod=MID); [p.box(u - .03, u + .03, .65, .70, z0, z1, "aluminium", skip="BTD", bevel=0, lod=FINE) for u in (66.36, 67.29)]
        p.quad((a0, 0, zf + .004), (a1, 0, zf + .004), (a1, .95, zf + .004), (a0, .95, zf + .004), "walk_concrete", lod=MID); p.collide_quad((a0, -.02, zf), (a1, -.02, zf), (a1, .95, zf), (a0, .95, zf))
        for text, h, u, z in (("1510", .40, 66.73, 19.02), ("O. WAYNE ROLLINS", .60, 66.45, 37.22), ("RESEARCH CENTER", .40, 66.45, 36.50)):
            with p.at(u, -.002, z) as t: t.letters(text, h, "stucco_taupe", raised=.004)
    f.recess(Void(.85, 2.05, depth=.9), 70.17, zt + .03)                       # the beam with the name ends short of the block
    # ------------------------------------------------------------ bays
    f.bare = "all"; [field(*v) for v in ((3, 2, 1, 0), (2, 5, 4, 3), (1, 8, 7, 6), (0, 11, 10, 9))]
    wide = lambda k, a, c, h=2.62: (f.put(Curtain(mid(c) - mid(a) + w, h, cols=2 * (a - c + 1), rows=[.72], cap=(.05, .05), hcap=(.07, .05), mat="aluminium", glass="glass_curtain", depth=.62, use="lab"), (mid(a) + mid(c)) / 2, F[k] + .05, floor=F[k]), g.reserve(f, mid(a) - w / 2, mid(c) + w / 2, F[k] - .1, F[k] + 3.09))
    wide(1, 5, 4, 3.0); wide(0, 8, 7, 3.0); wide(1, 1, 1, 3.0)
    for k in range(5): [unit(f, mid(i), k) for i in range(12)]; unit(f, 73.19, k); unit(f, 5.96, k); [unit(f, mid(i), k) for i in (12, 13, 14, 15) if k < 4]
    top = f.recess(Void(12.4, 4.6, depth=2.8), 14.3, 33.35); top.zone(-9, 99, PINK, 70); top.put(Curtain(8.0, 2.4, cols=5, rows=1, cap=(.06, .05), mat="aluminium", glass="glass_curtain", depth=.1, use="office"), top.L / 2, 33.4)
    with f.on(14.3, 33.35) as p: p.box(-6.2, 6.2, 0, .25, 0, .55, wall, skip="BLRD", tint=tint, bevel=0)
    for x in wing:
        x.bare = "all"; n = int((x.L - 2.2) / 3.29); s0 = (x.L - 3.29 * (n - 1)) / 2
        for k in range(5): [unit(x, s0 + 3.29 * i, k) for i in range(n)]
    # joints of the precast pieces at the floors, near the camera only
    for x in (f, *wing):
        for z in (19.38, 23.68, 27.98, 32.28):
            for u0, u1 in (((.05, 62.35), (70.65, x.L - .05)) if x is f else ((.05, x.L - .05),)):
                with x.on(0, z) as p: p.quad((u0, -.004, 0), (u1, -.004, 0), (u1, -.004, .02), (u0, -.004, .02), "stucco_taupe", lod=FINE)
    b.note("Rollins Research Center: the front between the entrance and the corner of the lower part is measured in a photograph; the left end of the front, the wing in the north and the terrace on the fourth floor repeat it, sides toward the railway follow the rule.")
