"""What a rule cannot know: hand-written parts of generated buildings that everybody walks past. One function per building; build.py calls it after the doors and before the windows.

A function works on the Gen object: g.shell("name") finds a piece of own.json, f.put / g.reserve take the place on a wall, g.sp["window"] = None keeps the rule from adding windows,
f.bare = True keeps plinth, gravel and bands away from a wall."""
from __future__ import annotations
import numpy as np, shapely
from shapely.geometry import LineString, Polygon
from kit import *
from kit.mesh import earcut2, prism_mesh, unit

SPECIAL = {}
NO_BELT = [dict(z=-999.0, h=.1, mat="limestone")]                          # keeps the rule from laying its stone belt round a brick house whose walls are cut down afterwards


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
    p.quad(*[(a, yg, b) for a, b in G], glass, lod=FINE); p.quad(*[(a, yb, b) for a, b in G], glass, lod=(1,))


def panel_bay(w, h, cols, rows, *, depth=.28, gap=.03, tint=None, sides=True, seeds=0, **kw):
    """An opening between two piers filled with cols x rows splayed panels."""
    def draw(p):
        pw, ph = (w - gap * (cols - 1)) / cols, (h - gap * (rows - 1)) / rows
        p.quad((-w / 2, depth, 0), (w / 2, depth, 0), (w / 2, depth, h), (-w / 2, depth, h), kw.get("mat", "stucco_tan"), lod=FAR)
        for i in range(1, cols): x = -w / 2 + i * (pw + gap) - gap; p.quad((x, depth + .02, 0), (x + gap, depth + .02, 0), (x + gap, depth + .02, h), (x, depth + .02, h), "shadow_void", lod=FINE)
        for j in range(1, rows): z = j * (ph + gap) - gap; p.quad((-w / 2, depth + .02, z), (w / 2, depth + .02, z), (w / 2, depth + .02, z + gap), (-w / 2, depth + .02, z + gap), "shadow_void", lod=FINE)
        f = kw.get("win", (.55, 1.8)); f = f[0] * (.3 + .7 * f[1] / ph)                            # far away the slits of a column melt into one paler strip as wide as they darken it
        for i in range(cols): x = -w / 2 + i * (pw + gap) + pw / 2; p.quad((x - f / 2, depth - .02, .5), (x + f / 2, depth - .02, .5), (x + f / 2, depth - .02, h - .5), (x - f / 2, depth - .02, h - .5), kw.get("glass", "glass_window"), lod=FAR)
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


def curve(q, step):
    """A smooth line through some points (Catmull-Rom), a point about every `step` metres."""
    q = np.array(q, float); q = np.vstack([2 * q[0] - q[1], q, 2 * q[-1] - q[-2]]); out = []
    for i in range(1, len(q) - 2):
        a, c, d, e = q[i - 1:i + 3]; n = max(1, int(np.ceil(np.hypot(*(d - c)) / step))); t = (np.arange(n) / n)[:, None]; out.append(.5 * (2 * c + (d - a) * t + (2 * a - 5 * c + 4 * d - e) * t ** 2 + (3 * c - a - 3 * d + e) * t ** 3))
    return np.vstack(out + [q[-2:-1]])


# ------------------------------------------------------------ parts for what a drone sees: roofs with uneven parapets, precast joints, louvres, gratings
def rings_of(g):
    """Every polygon of a shapely shape as (outer ring, holes), the inside always on the left."""
    out = []
    for q in getattr(g, "geoms", [g]):
        if q.geom_type != "Polygon" or q.area < 2e-3: continue
        q = shapely.geometry.polygon.orient(q, 1.0); out.append((np.array(q.exterior.coords)[:-1], [np.array(i.coords)[:-1] for i in q.interiors]))
    return out


def lid(b, ring, z, up, roof, wall, *, thick=.35, tint=None, rtint=None, cap="aluminium", ctint=None, lip=.04, drop=.09, skirt=None, stint=None, holes=(), across=False, lod=ALL):
    """Flat roof at height z whose parapets differ from side to side. ring: plan with the inside on the left; up: height of the parapet above the roof on every edge of it (0: the roof runs out to the edge). The outer
    walls have to end at z + up. thick: of the parapets, one number or one for every edge. wall, tint: stone of a step in the parapet; skirt: what is turned up behind it (default: the roofing). across: the sheets of the roofing run along x, not along y."""
    R = np.asarray(ring, float); n = len(R); up = np.round(np.broadcast_to(np.asarray(up, float), n), 3); thick = np.broadcast_to(np.asarray(thick, float), n); E = np.roll(R, -1, 0) - R; L = np.hypot(*E.T); d = E / L[:, None]; m = np.c_[-d[:, 1], d[:, 0]]; G = Polygon(R, holes); big = Polygon(R).buffer(lip, join_style=2, mitre_limit=5)
    skirt, stint = (roof, rtint) if skirt is None else (skirt, stint); bend = lambda i, j: d[i][0] * d[j][1] - d[i][1] * d[j][0]
    def strip(k):                                                          # a parapet runs through an inner corner by its thickness, through an outer one up to its edge
        p, q = (k - 1) % n, (k + 1) % n; s, t = [0.0 if abs(c) < .2 else lip if c > 0 else thick[o] if up[o] > 0 else 0.0 for c, o in ((bend(p, k), p), (bend(k, q), q))]
        A, B = R[k] - d[k] * s, R[q] + d[k] * t; return Polygon([A - m[k] * lip, B - m[k] * lip, B + m[k] * thick[k], A + m[k] * thick[k]])
    reg, done = [], Polygon()
    for h in sorted({float(u) for u in up if u > 0}, reverse=True): u = shapely.union_all([strip(k) for k in range(n) if up[k] == h]).intersection(big).difference(done); reg.append((h, u)); done = done.union(u)
    for o, i in rings_of(G.difference(done)): b.poly(np.c_[o, np.full(len(o), z)], roof, holes=[np.c_[q, np.full(len(q), z)] for q in i], uv=np.vstack([o, *i])[:, ::-1] if across else None, tint=rtint, lod=lod)
    near, mid = tuple(l for l in lod if l == 0), tuple(l for l in lod if l < 2)
    for h, u in reg:
        t = z + h; rest = [(hh, uu) for hh, uu in reg if hh < h]
        for o, i in rings_of(u):
            b.poly(np.c_[o, np.full(len(o), t)], cap, holes=[np.c_[q, np.full(len(q), t)] for q in i], tint=ctint, lod=lod)
            for r in (o, *i):
                for a, c in zip(r, np.roll(r, -1, 0)):
                    l = np.hypot(*(c - a))
                    if l < 5e-3: continue
                    e = (c - a) / l; out = np.array([e[1], -e[0]]); q = shapely.Point(*((a + c) / 2 + out * .02)); face = lambda z0, z1, mat, ti, lv: z1 - z0 > 2e-3 and lv and b.quad((*a, z0), (*c, z0), (*c, z1), (*a, z1), mat, tint=ti, lod=lv)
                    if any(hh > h and uu.contains(q) for hh, uu in reg): continue  # stands against a higher parapet
                    if big.contains(q) and not G.contains(q): continue                       # the narrow end of a lip at a corner
                    if big.contains(q):
                        low = max([z + hh for hh, uu in rest if uu.contains(q)] or [z]); own = (skirt, stint) if low <= z + .001 else (wall, tint)
                        face(low, t - drop, *own, near); face(t - drop, t, cap, ctint, near); face(low, t, *own, tuple(l for l in lod if l))
                    else:
                        v = (a + c) / 2 - out * lip - R; w = (v * d).sum(1); k = int(np.argmin(np.abs(v[:, 0] * m[:, 0] + v[:, 1] * m[:, 1]) + np.maximum(0, np.maximum(-w, w - L)) + np.where(np.abs(d @ e) > .95, 0, 50))); low = z + up[k]
                        if low < t - drop - .01: face(low, t - drop, wall, tint, lod)
                        face(max(low, t - drop) if low < t - .01 else t - drop, t, cap, ctint, mid); near and b.quad((*(a - out * lip), t - drop), (*(c - out * lip), t - drop), (*c, t - drop), (*a, t - drop), cap, tint=ctint, lod=near)


def well(b, x0, x1, y0, y1, top, floor, wall="concrete_formed", base="roof_gravel_dark", *, tint=None, btint=60, kerb=.16, wide=.24, kmat="roof_membrane", ktint=None):
    """Open pit in a flat roof (leave the hole out of the roof): four walls down to a floor, a low kerb round it."""
    Q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for a, c in zip(Q, Q[1:] + Q[:1]): b.quad((*c, floor), (*a, floor), (*a, top), (*c, top), wall, tint=tint)
    b.poly([(*q, floor) for q in Q], base, tint=btint)
    if kerb: [b.box(*v, top - .02, top + kerb, kmat, skip="D", tint=ktint, bevel=0, lod=MID) for v in ((x0 - wide, x1 + wide, y0 - wide, y0), (x0 - wide, x1 + wide, y1, y1 + wide), (x0 - wide, x0, y0, y1), (x1, x1 + wide, y0, y1))]


def joints(f, us=(), zs=(), *, u=None, z=None, mat="bronze_dark", tint=None, w=.032, far="metal_taupe"):
    """Open joints between the precast pieces of a wall: upright ones at us, level ones at zs, between u = (from, to) and z = (from, to). Close up a thin dark line, from a drone a wider and paler one; none in the far stage."""
    u0, u1 = u or (.02, f.L - .02); z0, z1 = z or (f.z0, f.z1)
    with f.on(0, 0) as p:
        for l, k, o, m in ((FINE, w / 2, .004, mat), ((1,), .05, .03, far)):
            for x in us: p.quad((x - k, -o - .0015, z0), (x + k, -o - .0015, z0), (x + k, -o - .0015, z1), (x - k, -o - .0015, z1), m, tint=tint, lod=l)
            for h in zs: p.quad((u0, -o, h - k), (u1, -o, h - k), (u1, -o, h + k), (u0, -o, h + k), m, tint=tint, lod=l)


def slats(p, x0, x1, z0, z1, *, y=-.12, pitch=.17, deep=.10, mat="bronze_brown", tint=None, posts=0, far=None, fy=None):
    """A field of storm louvres in the plane y (before the wall it gets a frame): slanting blades before a dark space, posts in between. fy: plane of its picture in the far stage, where shallow recesses are closed."""
    if y < -.05: p.frame(x0 - .05, x1 + .05, z0 - .05, z1 + .05, .06, y - .012, y, mat, lod=FINE, outer=0.0)
    n = max(1, round((z1 - z0) / pitch)); h = (z1 - z0) / n; p.quad((x0, y + deep, z0), (x1, y + deep, z0), (x1, y + deep, z1), (x0, y + deep, z1), "shadow_void", lod=FINE)
    for k in range(n): a = z0 + k * h; p.quad((x0, y, a), (x1, y, a), (x1, y + deep * .95, a + h * .8), (x0, y + deep * .95, a + h * .8), mat, tint=tint, lod=FINE)
    for k in range(1, posts + 1): x = x0 + (x1 - x0) * k / (posts + 1); p.box(x - .035, x + .035, y - .02, y + .02, z0, z1, mat, skip="BTD", tint=tint, bevel=0, lod=FINE)
    [p.quad((x0, v, z0), (x1, v, z0), (x1, v, z1), (x0, v, z1), far or mat, tint=max(0, (128 if tint is None else tint) - 110), lod=(l,)) for l, v in ((1, y), (2, y if fy is None else fy))]


class Band(Curtain):
    """Long band of windows: its mullions are bars close up and flat lines in the middle stage, there only every second one."""
    def fill(self, p, mat):
        whole = p.box; p.box = lambda *a, **k: whole(*a, **{**k, "lod": tuple(l for l in k.get("lod", ALL) if l == 0)})
        try: super().fill(p, mat)
        finally: del p.box
        n = self.cols; a, y = self.w / 2, self.depth - .04; Z = np.r_[0, self.rows, 1] * self.h
        for i in range(0, n + 1, 2): x = min(max(-a + self.w * i / n, -a + .04), a - .04); p.quad((x - .04, y, 0), (x + .04, y, 0), (x + .04, y, self.h), (x - .04, y, self.h), self.mat, lod=(1,))
        for z in Z: z = min(max(z, .05), self.h - .05); p.quad((-a, y - .01, z - .05), (a, y - .01, z - .05), (a, y - .01, z + .05), (-a, y - .01, z + .05), self.mat, lod=(1,))


def rails(b, path, z, *, h=1.07, bars=(.38, .72, 1.07), post=1.9, mat="bronze_dark", tint=None, r=.021, closed=False):
    """Plain steel railing along plan points on a floor at height z: flat bars and posts, seen from both sides; from afar only its bars."""
    P = [np.asarray(q, float) for q in path] + ([np.asarray(path[0], float)] if closed else [])
    for A, B in zip(P[:-1], P[1:]):
        d = B - A; L = float(np.hypot(*d)); n = max(1, round(L / post))
        with b.at(A[0], A[1], z, rot=float(np.degrees(np.arctan2(d[1], d[0])))) as p:
            for q in bars: p.box(0, L, -r, r, q - 2 * r, q, mat, skip="LR", tint=tint, bevel=0, lod=FINE)
            for k in range(n + 1): x = k * L / n; p.box(x - r, x + r, -r, r, 0, h - .01, mat, skip="TD", tint=tint, bevel=0, lod=FINE)
            for q in (bars[0], bars[-1]): p.quad((0, 0, q - .09), (L, 0, q - .09), (L, 0, q), (0, 0, q), mat, tint=tint, lod=(1,)); p.quad((L, 0, q - .09), (0, 0, q - .09), (0, 0, q), (L, 0, q), mat, tint=tint, lod=(1,))


def catwalk(b, x0, x1, y0, y1, z, *, t=.2, mat="grating", mtint=None, edge="bronze_dark", etint=None, rail=(), hang="", reach=.9, every=2.4):
    """Floor of steel grating in a frame. rail: plan points of the railings; hang: side (F -y, B +y, L -x, R +x) at which it is fixed to a wall, with slanting brackets below."""
    b.box(x0, x1, y0, y1, z - t, z, edge, top=mat, tint=etint, bevel=0, lod=ALL)
    for r in rail: rails(b, r, z, mat=edge, tint=etint)
    for s in hang:
        ax = s in "FB"; a, c = (x0, x1) if ax else (y0, y1); n = max(1, round((c - a) / every)); out = (y1 - y0 if ax else x1 - x0) * reach; q = {"F": (0, 1), "B": (0, -1), "L": (1, 0), "R": (-1, 0)}[s]; w = {"F": y0, "B": y1, "L": x0, "R": x1}[s]
        for k in range(n + 1):
            v = min(max(a + (c - a) * k / n, a + .06), c - .06); base = (v, w) if ax else (w, v); T = [(0, z - t), (out, z - t), (0, z - t - out * .8)]
            for i in (-1, 1): g = [(base[0] + q[0] * o + (i * .03 if ax else 0), base[1] + q[1] * o + (0 if ax else i * .03), h) for o, h in T]; nrm = np.cross(np.subtract(g[1], g[0]), np.subtract(g[2], g[0])); b.poly(g if nrm[0 if ax else 1] * i > 0 else g[::-1], edge, tint=etint, lod=MID)


def ship_ladder(b, top, foot, w=.8, *, mat="bronze_dark", tint=None):
    """Steep steel stair between two heights of a roof, in a straight line from top to foot: flat strings, open treads, a rail on both sides."""
    A, B = np.asarray(foot, float), np.asarray(top, float); d = (B - A)[:2]; run = float(np.hypot(*d)); rise = float(B[2] - A[2]); n = max(3, round(rise / .28)); s = np.array([run, rise]) / np.hypot(run, rise); q = np.array([-s[1], s[0]])
    with b.at(A[0], A[1], A[2], rot=float(np.degrees(np.arctan2(d[1], d[0])))) as p:                                                                   # x: horizontal way up the stair
        for y in (-w / 2, w / 2):
            for o0, o1, lv in ((-.09, .09, MID), (.86, .91, MID), (.48, .51, FINE)): a, c, e, g = [(np.array(v) + q * o) for v, o in (((0, 0), o0), ((run, rise), o0), ((run, rise), o1), ((0, 0), o1))]; v = [(m[0], y, m[1]) for m in (a, c, e, g)]; p.poly(v, mat, tint=tint, lod=lv); p.poly(v[::-1], mat, tint=tint, lod=lv)
            for t in (.02, .34, .66, .98): x, z = run * t, rise * t; p.box(x - .02 + q[0] * .45, x + .02 + q[0] * .45, y - .018, y + .018, z + .1, z + .92, mat, skip="TD", tint=tint, bevel=0, lod=FINE)
        for k in range(1, n): x, z = run * k / n, rise * k / n; p.box(x - .09, x + .09, -w / 2, w / 2, z - .03, z, "grating", skip="LR", tint=tint, bevel=0, lod=FINE)
        p.collide_quad((0, -w / 2, 0), (run, -w / 2, rise), (run, w / 2, rise), (0, w / 2, 0))


def shutter(f, u, z, w, h, *, mat="metal_panel_light", tint=None, deep=.22, step=.32, frame="metal_taupe"):
    """Roll-up door of a loading dock: a curtain of flat slats in a steel frame. A picture of a door, none that anybody can use."""
    def draw(p):
        n = max(3, round(h / step)); s = h / n; p.frame(-w / 2, w / 2, 0, h, (.09, .09, .02, .16), .03, deep, frame, lod=MID)
        for k in range(n): a = k * s; p.quad((-w / 2, deep - .02, a + .02), (w / 2, deep - .02, a + .02), (w / 2, deep - .045, a + s), (-w / 2, deep - .045, a + s), mat, tint=tint, lod=FINE); p.quad((-w / 2, deep, a), (w / 2, deep, a), (w / 2, deep - .02, a + .02), (-w / 2, deep - .02, a + .02), "metal_taupe", lod=FINE)
        p.quad((-w / 2, deep, 0), (w / 2, deep, 0), (w / 2, deep, h), (-w / 2, deep, h), mat, tint=tint, lod=(1, 2))
    f.put(Opening(w, h, depth=deep, extra=draw), u, z)


RED, RT = "granite_pink", 200                                              # speckled dusky red granite of the terrace, its colour as in the shade of photographs 001 and 006


def granite(b, p, stone=0, lod=ALL, seen=None, tint=None, strip=False):
    """A flat polygon of granite in one piece. The material draws a joint every .9 x .6 m by itself, which these stones do not have: for the near stage the polygon is cut into pieces that each stay inside one field of that
    pattern. stone: which field; every field has a tone of its own, so neighbouring stones differ a little. seen: what lies lower than this is hidden in the ground and stays whole; strip: too narrow for its grain to be read, stays whole."""
    p = np.asarray(p, float); tint = RT if tint is None else tint; far = tuple(k for k in lod if k); q = p - p[0]
    if far: b.poly(p, RED, tint=tint, lod=far)
    if 0 not in lod: return
    n = unit(np.cross(q, np.roll(q, -1, 0)).sum(0)); e = np.roll(p, -1, 0) - p; h = unit(np.cross([0, 0, 1.0], n)) if abs(n[2]) < .35 else unit(e[np.argmax(np.linalg.norm(e, axis=1))]); up = np.cross(n, h); V = np.c_[q @ h, q @ up]
    (x0, y0), (x1, y1) = V.min(0), V.max(0); R = Polygon(V); at = np.array([.9 * (stone % 11), 1.8 * (stone % 5)]) + .0075; low = y0 if seen is None else max(y0, seen - p[0, 2]); nx, ny = 1 if strip else int(np.ceil((x1 - x0) / .885 - 1e-6)), int(np.ceil((y1 - low) / .585 - 1e-6)); dx = (x1 - x0) / nx; dy = (y1 - low) / max(ny, 1)
    if strip: b.poly(p, RED, uv=(V - [x0, y0]) * [min(1, .885 / (x1 - x0)), 1] + at, tint=tint, lod=FINE); return
    if low > y0 + 1e-6: g = R.intersection(Polygon([(x0, y0), (x1, y0), (x1, low), (x0, low)])); v = np.array(g.exterior.coords)[:-1]; v = v if g.exterior.is_ccw else v[::-1]; b.poly(p[0] + v[:, :1] * h + v[:, 1:] * up, RED, tint=tint, lod=FINE)
    for k in range(ny):
        for i in range(nx):
            u, w = x0 + i * dx, low + k * dy; g = R.intersection(Polygon([(u, w), (u + dx, w), (u + dx, w + dy), (u, w + dy)]))
            for c in getattr(g, "geoms", [g]):
                if c.geom_type != "Polygon" or c.area < 1e-5: continue
                v = np.array(c.exterior.coords)[:-1]; v = v if c.exterior.is_ccw else v[::-1]; b.poly(p[0] + v[:, :1] * h + v[:, 1:] * up, RED, uv=v - [u, w] + at, tint=tint, lod=FINE)


def granite_box(b, x0, x1, y0, y1, z0, z1, stone=0, skip="", seen=None):
    """Block of granite without a bottom; skip: hidden faces, F front (-y), B back, L left, R right, T top."""
    f = dict(F=[(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], R=[(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], B=[(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], L=[(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], T=[(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
    for k, p in f.items():
        if k not in skip: granite(b, p, stone, seen=None if k == "T" else seen)
    b.collide_box(x0, x1, y0, y1, z0, z1)


def red_wall(b, P, top, foot, joints=(), thick=.42, far=None, seen=None, stone=0):
    """Low wall of dusky red granite along its centre line: a cap .13 m high over a joint of pale sealant, upright joints at these distances along it. far: which points of the line the far stage keeps; seen: lowest height one sees of it."""
    P = np.asarray(P, float); Z = np.broadcast_to(np.asarray(top, float), len(P)).astype(float); h = thick / 2; n = len(P); S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; J = np.sort(np.asarray(joints, float)); low = [None] * n if seen is None else np.broadcast_to(np.asarray(seen, float), n)
    cap = [(h, 0), (h, .108), (h - .02, .13), (-h + .02, .13), (-h, .108), (-h, 0)]
    for lod, ix in ((FINE, list(range(n))), ((1,), list(range(n))), (FAR, list(range(n) if far is None else far))):
        q, z = P[ix], Z[ix]; d = unit(np.diff(q, axis=0)); a = np.vstack([d[:1], d]); w = unit(a + np.vstack([d, d[-1:]])); w = np.c_[w[:, 1], -w[:, 0]] / np.maximum((w * a).sum(1), .5)[:, None]; m = len(q); at = lambda k, o, up: (*(q[k] + w[k] * o), z[k] + up)
        if lod != FINE:                                                    # both sides, the top and the ends
            for k in range(m - 1):
                for o, s in ((h, 1), (-h, -1)): i, j = (k, k + 1)[::s]; granite(b, [(*at(i, o, 0)[:2], foot), (*at(j, o, 0)[:2], foot), at(j, o, 0), at(i, o, 0)], lod=lod)
                granite(b, [at(k, h, 0), at(k + 1, h, 0), at(k + 1, -h, 0), at(k, -h, 0)], lod=lod)
            for k, s in ((0, 1), (m - 1, -1)): granite(b, [(*at(k, -h * s, 0)[:2], foot), (*at(k, h * s, 0)[:2], foot), at(k, h * s, 0), at(k, -h * s, 0)], lod=lod)
            continue
        for k in range(m - 1):
            t = stone + int(np.searchsorted(J, (S[k] + S[k + 1]) / 2)); cut = [0, *((J[(J > S[k] + .02) & (J < S[k + 1] - .02)] - S[k]) / (S[k + 1] - S[k])), 1]; mix = lambda A, B, f: tuple(np.array(A) + (np.array(B) - np.array(A)) * f)
            for g, (f0, f1) in enumerate(zip(cut[:-1], cut[1:])):          # stone by stone
                t = stone + int(np.searchsorted(J, S[k] + (f0 + f1) / 2 * (S[k + 1] - S[k]))); p = lambda o, up: (mix(at(k, o, up), at(k + 1, o, up), f0), mix(at(k, o, up), at(k + 1, o, up), f1))
                for o, s in ((h, 1), (-h, -1)): A, B = p(o, -.13)[::s]; granite(b, [(*A[:2], foot), (*B[:2], foot), B, A], t, FINE, None if seen is None else min(low[k], low[k + 1]))
                for (o0, u0), (o1, u1) in zip(cap[:-1], cap[1:]): A, B = p(o0, u0 - .13); C, D = p(o1, u1 - .13); granite(b, [A, B, D, C], t + 3, FINE, strip=abs(o1 - o0) == .02)
        for k, s, t in ((0, 1, stone), (m - 1, -1, stone + len(J))): granite(b, [(*at(k, -h * s, 0)[:2], foot), (*at(k, h * s, 0)[:2], foot), at(k, h * s, -.13), at(k, -h * s, -.13)], t, FINE, low[k]); granite(b, [at(k, o * -s, u - .13) for o, u in cap], t + 3, FINE)
        for k in range(m - 1):                                             # the sealant at the bottom of the joint
            for s in (1, -1): u, v = (q[k] + w[k] * s * (h + .002), q[k + 1] + w[k + 1] * s * (h + .002))[::s]; zu, zv = (z[k], z[k + 1])[::s]; b.quad((*u, zu - .137), (*v, zv - .137), (*v, zv - .122), (*u, zu - .122), "cast_stone", tint=60, lod=FINE)
        O, I = q + w * h, q - w * h
        for k in range(m - 1): b.collide_quad((*O[k], foot), (*O[k + 1], foot), (*O[k + 1], z[k + 1]), (*O[k], z[k])); b.collide_quad((*I[k + 1], foot), (*I[k], foot), (*I[k], z[k]), (*I[k + 1], z[k + 1])); b.collide_quad((*O[k], z[k]), (*O[k + 1], z[k + 1]), (*I[k + 1], z[k + 1]), (*I[k], z[k]))
        b.collide_quad((*I[0], foot), (*O[0], foot), (*O[0], z[0]), (*I[0], z[0])); b.collide_quad((*O[-1], foot), (*I[-1], foot), (*I[-1], z[-1]), (*O[-1], z[-1]))
    d = np.diff(P, axis=0); l = np.linalg.norm(d, axis=1); d /= l[:, None]; h += .003
    for s in J:
        i = int(np.clip(np.searchsorted(S, s, "right") - 1, 0, len(l) - 1)); t = d[i] * .005; m = P[i] + d[i] * (s - S[i]); e = np.array([d[i][1], -d[i][0]]) * h; z = np.interp(s, S, Z)
        for k in (1, -1): A, B = m + e * k - t * k, m + e * k + t * k; b.quad((*A, foot), (*B, foot), (*B, z - .13), (*A, z - .13), "cast_stone", tint=60, lod=FINE)
        e *= 1 - .024 / h; b.quad((*(m - t + e), z + .003), (*(m + t + e), z + .003), (*(m + t - e), z + .003), (*(m - t - e), z + .003), "cast_stone", tint=60, lod=FINE)


def step_light(b, x, y, z, rot):
    """White ribbed lens, a half dome on a grey plate, low on the walls beside the stairs and the ramp (photographs 006 and 009); rot 0: on a wall that looks to -y."""
    with b.at(x, y, z, rot=rot) as c:
        c.box(-.10, .10, -.014, 0, -.115, .115, "aluminium", skip="B", bevel=0, lod=FINE); e = np.linspace(-1, 1, 5); a = np.radians(np.linspace(0, 180, 6))
        for u, v in zip(e[:-1], e[1:]):                                    # each rib is wider below than above
            r0, r1 = np.sqrt(1 - (.88 * u) ** 2), .90 * np.sqrt(1 - (.88 * v) ** 2); c.grid([[(-.098 * r * np.cos(t), -.014 - .115 * r * np.sin(t), .10 * k) for r, k in ((r0, u), (r1, v))] for t in a], "lamp_glow", lod=FINE)
        c.quad((-.09, -.07, -.10), (.09, -.07, -.10), (.09, -.07, .10), (-.09, -.07, .10), "lamp_glow", lod=(1,)); c.mark("light", 0, -.17, 0, light="wall")


def cage_light(b, x, y, z):
    """Lamp at the edge of the ramp: a granite block, on it an open cage of black bars under a flat grey hood; the bulb sits up in the hood (photograph 009). z: top of the block."""
    with b.at(x, y, z) as c:
        granite_box(c, -.21, .21, -.21, .21, -.55, 0, stone=int(x)); c.collide_box(-.21, .21, -.21, .21, 0, .60)
        for k in range(6): a = np.radians(k * 60 + 30); u, v = .132 * np.cos(a), .132 * np.sin(a); c.box(u - .010, u + .010, v - .010, v + .010, 0, .54, "paint_black", skip="TD", bevel=0, lod=FINE)
        for h, r, t in ((0, .165, .022), (.262, .152, .034)): c.revolve(Profile(r, h).to(r, h + t).to(r - .042, h + t), "paint_black", n=(12, 0, 0), caps=False)
        c.revolve(Profile(.05, .47).to(.05, .53), "lamp_glow", n=(8, 0, 0)); c.revolve(Profile(.10, .53).to(.16, .53).to(.16, .55).to(.015, .632).to(0, .636), "paint_grey", n=(14, 6, 0), tint=170); c.box(-.10, .10, -.10, .10, 0, .53, "paint_black", skip="TD", bevel=0, lod=(1,)); c.mark("light", 0, 0, .42)


def terrace_1462(g, f):
    """Terrace before the entrance, the stairs down to the brick passage and what stands on it. Everything in the frame of the house: x along the front to the south-east, y into the house.
    MEASURED in the raw lidar of 2018 (floors 2 cm, lines 5 to 10 cm) and in photographs 006 (from the head of the stairs), 009 (from the entrance) and 010 (from the bridge), whose cameras are solved to 1 to 3 px:
    the ramp of slabs, the pavers, all walls and their tops, the flights, every lamp. INFERRED from the aerial of October 2025 and the lidar alone: the sloping glass behind the curved wall."""
    b = g.b; rng = np.random.default_rng(1462); ZP, ZT = 15.29, 15.75; ramp = lambda x, y: np.minimum(.0304 * np.asarray(x, float) + .0237 * np.asarray(y, float) + 14.452, ZT)
    xn, xs, ye, yk = 31.9, 47.6, -5.64, -5.22                                   # north edge, head of the stairs, faces of the wall beside the stairs
    yb, yw0, yf, YI = -5.55, -.72, -.40, (-5.23, -4.91, -4.58, -4.27)            # foot of the granite slope, face of the ledge along the wing, front of the house and edge of the entrance floor, head of the slope between the lamps: 1 in 3 up to the plane of the ramp
    # ---- pavers: 12 inch squares in half bond, level; their courses run square to the walk, which is 5.8 degrees off the front of the house; the west edge is the curved wall
    WF = curve([(31.5, -10.15), (33.2, -10.2), (35, -10.6), (37, -10.95), (39, -10.95), (41, -10.6), (42.8, -9.95), (44.4, -9.3), (46, -8.78), (47.2, -8.5), (48.6, -8.6), (49.9, -8.66)], .95); d = np.gradient(WF, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; N = np.c_[d[:, 1], -d[:, 0]]; WC, WB = WF + N * .21, WF + N * .42
    k = WF[:, 0] < xs - .2; ring = np.vstack([[(xn, -10.22)], WC[k & (WF[:, 0] > xn + .3)], [(xs, -8.7), (xs, yb + .02), (xn, yb + .02)]]); a = np.radians(5.8); e, u = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)]); R = Polygon(ring); o = np.array([xn, yb]); s, gap = .3048, .005; PAVE = "limestone_buff"      # colour: today the pavers are pale beige, a third lighter than those of the walk (aerial of October 2025); in September 2019 both had one colour
    b.poly(np.c_[ring, np.full(len(ring), ZP)], PAVE, tint=128, lod=COARSE); b.poly(np.c_[ring, np.full(len(ring), ZP - .008)], "road_concrete", tint=40, lod=FINE)
    for i in range(-4, 56):                                                    # paver by paver, every other course shifted by half a stone, the joints 1 cm wide with their worn edges
        for j in range(-20, 5):
            r = (j + .5 * (i % 2)) * s; c = R.intersection(Polygon([o + e * (i * s + a) + u * (r + k) for a, k in ((gap, gap), (s - gap, gap), (s - gap, s - gap), (gap, s - gap))]))
            for p in getattr(c, "geoms", [c]):
                if p.geom_type == "Polygon" and p.area > .0015: p = np.array(p.exterior.coords)[:-1]; p = p if Polygon(p).exterior.is_ccw else p[::-1]; b.poly(np.c_[p, np.full(len(p), ZP)], PAVE, uv=p + rng.uniform(0, 1.6, 2), tint=int(np.clip(rng.normal(166, 17), 118, 215)), lod=FINE)
    b.collide(np.c_[ring, np.full(len(ring), ZP)], earcut2([ring], np.full(len(ring), ZP))); b.quad((xn, yb + .02, ZP - .5), (xn, -10.22, ZP - .5), (xn, -10.22, ZP), (xn, yb + .02, ZP), PAVE, tint=128)
    # ---- slabs beside the wing: a ramp from the walk up to the door, .46 m over the pavers at its end; toward the pavers a slope of granite 1 in 3, wider at every lamp, from each lamp a band of granite across the slabs
    XL, xa, xe = (34.9, 39.15, 43.4), xn + .1, 47.45; Y = [-4.19, -3.04, -1.88, yw0]; lines = np.r_[32.95, 34.0, 36.0, 37.0, 38.05, 40.1, 41.1, 42.15, 44.4, 45.45, 46.45]; under = [(xa, YI[0])]
    seg = list(zip((xa,) + XL, XL + (xe,), YI))
    for x0, x1, y in seg: under += [(x0, y), (x1, y)]
    fold = lambda y: (ZT - 14.452 - .0237 * y) / .0304; under = np.array(under[1:] + [(xe, yf), (43.3, yf), (43.3, yw0), (xa, yw0)]); U = Polygon(under)
    for half, x0, x1 in ((0, xa, None), (1, None, xe)):                         # the plane of the ramp and the level before the door meet in a line that runs a little aslant
        c = U.intersection(Polygon([(xa - 1, -9), (fold(-9), -9), (fold(1), 1), (xa - 1, 1)] if not half else [(fold(-9), -9), (xe + 9, -9), (xe + 9, 1), (fold(1), 1)])); p = np.array(c.exterior.coords)[:-1]; p = p if Polygon(p).exterior.is_ccw else p[::-1]; z = ramp(p[:, 0], p[:, 1]); b.poly(np.c_[p, z - .03], "road_concrete", tint=40, lod=FINE); b.poly(np.c_[p, z], "step_concrete", tint=118, lod=COARSE); b.collide(np.c_[p, z], earcut2([p], z))
    flat = lambda q, m, t, **k: b.tris([(x, y, float(ramp(x, y)) + k.get("up", 0)) for x, y in q], [[0, 1, 2], [0, 2, 3]], m, tint=t, lod=k.get("lod", FINE)); cell = lambda x0, x1, y0, y1: [(x0 + .005, y0 + .005), (x1 - .005, y0 + .005), (x1 - .005, y1 - .005), (x0 + .005, y1 - .005)]
    for x0, x1, yi in seg:
        cut = [x0 + (.25 if x0 > xa else 0)] + [v for v in lines if x0 + .3 < v < x1 - .3] + [x1 - (.25 if x1 < xe else 0)]
        for u0, u1 in zip(cut[:-1], cut[1:]):
            for y0, y1 in zip([yi] + Y[:-1], Y): flat(cell(u0, u1, y0, y1), "step_concrete", int(rng.integers(108, 129)))
    for u0, u1 in zip((43.3, 43.65, 44.4, 45.45, 46.45), (43.65, 44.4, 45.45, 46.45, xe)): flat(cell(u0, u1, yw0, yf), "step_concrete", int(rng.integers(108, 129)))     # past the end of the ledge the slabs go on to the floor of the entrance
    for x in (44.4, 45.45, 46.45, 47.5, 48.55, 49.6): b.quad((x - .005, yf, ZT + .003), (x + .005, yf, ZT + .003), (x + .005, 2.0, ZT + .003), (x - .005, 2.0, ZT + .003), "road_concrete", tint=40, lod=FINE)      # their joints on that floor: guess, no photograph shows it
    for y in (.435, 1.59): b.quad((43.5, y - .005, ZT + .003), (49.97, y - .005, ZT + .003), (49.97, y + .005, ZT + .003), (43.5, y + .005, ZT + .003), "road_concrete", tint=40, lod=FINE)
    for i, x in enumerate(XL):
        granite(b, [(a, c, float(ramp(a, c))) for a, c in cell(x - .25, x + .25, YI[i + 1], -2.51)], 2 * i, FINE); flat(cell(x - .25, x + .25, -2.51, Y[2]), "step_concrete", 120); flat(cell(x - .25, x + .25, Y[2], Y[3]), "step_concrete", 114); flat([(x - .25, YI[i + 1]), (x + .25, YI[i + 1]), (x + .25, -2.51), (x - .25, -2.51)], RED, RT, up=.004, lod=(1,))
        p = np.array([(x - .24, YI[i] - .02), (x + .25, YI[i + 1] - .01)]); n = (p[1] - p[0])[::-1] * (-1, 1) * .012; b.tris([(px, py, float(ramp(px, py)) + .004) for px, py in (p[0] - n, p[1] - n, p[1] + n, p[0] + n)], [[0, 1, 2], [0, 2, 3]], "cast_stone", tint=150, lod=FINE)     # pale joint at the corner of the granite
    for i, (x0, x1, yi) in enumerate(seg):
        z0, z1 = float(ramp(x0, yi)), float(ramp(x1, yi)); q = [(x0, yb, ZP + .005), (x1, yb, ZP + .005), (x1, yi, z1), (x0, yi, z0)]; [granite(b, [q[a] for a in f], 5 + i) for f in ((0, 1, 2), (0, 2, 3))]; b.collide_quad(*q)
        if i: y, z = YI[i - 1], float(ramp(x0, YI[i - 1])); k = (y - yb) / (yi - yb); m = ZP + .005 + k * (z0 - ZP - .005); f = [(x0, yb, ZP + .005), (x0, yi, z0), (x0, y, z)]; granite(b, f, 5 + i); granite(b, f[::-1], 5 + i)
    for x in XL: cage_light(b, x, -5.43, 15.76)
    # ---- low walls: north end with its return along the wing, which stands on a ledge of granite with slabs behind it; the curved wall in the west; the parapet over the lower door
    red_wall(b, [(xn, -5.45), (xn, -.53), (37.3, -.53)], [16.40, 16.40, 16.41], 14.8, joints=(.12, 2.37, 6.4, 8.6), seen=15.2)
    for k, (x0, x1) in enumerate(((xn + .2, 38.85), (38.85, 41.29), (41.29, 43.3))): granite_box(b, x0, x1, yw0, -.32, 15.2, 15.83, stone=20 + k, skip="BL" + ("" if k == 2 else "R"))
    for x in (38.85, 41.29): b.quad((x - .004, yw0 - .003, 15.5), (x + .004, yw0 - .003, 15.5), (x + .004, yw0 - .003, 15.815), (x - .004, yw0 - .003, 15.815), "paint_umber", lod=FINE)
    b.box(xn + .2, 43.5, -.32, .46, 15.35, 15.81, "step_concrete", skip="DBL", tint=96, bevel=0); far = np.unique(np.r_[np.arange(0, len(WC), 3), len(WC) - 1]); top = np.interp(WC[:, 0], [44.4, 47.4], [16.40, 16.30]); red_wall(b, WC, top, 13.6, joints=np.arange(1.2, 18.6, 1.9), far=far, seen=np.where(WC[:, 0] < 47, 15.11, 13.9), stone=30)      # its foot below the steps beside its last two metres
    for x in (33.0, 35.9): step_light(b, x, yw0, float(ramp(x, yw0)) + .22, 0)
    i = int(np.argmin(np.abs(WF[:, 0] - 37.0))); step_light(b, *WF[i], ZP + .24, 180 + float(np.degrees(np.arctan2(d[i][1], d[i][0])))); red_wall(b, [(47.61, yk), (47.61, yf - .01)], 16.30, 14.02, joints=(1.46, 3.02), stone=41); b.quad((47.68, yk, 14.02), (47.68, yf - .01, 14.02), (47.82, yf - .01, 14.02), (47.82, yk, 14.02), "concrete_smooth", tint=90, lod=MID)
    # ---- sloping glass behind the curved wall, light for the rooms below: only the aerial (white bars 1.2 m apart) and the lidar (top 16.3, foot 15.85) know it
    LE = LineString(curve([(32.2, -11.5), (32.9, -11.75), (34.9, -12.55), (37.9, -13.05), (40.9, -12.75), (43.4, -11.85), (45.9, -10.7), (47.9, -9.5)], .8)); s = np.linspace(.9, float(np.linalg.norm(np.diff(WB, axis=0), axis=1).sum()) - 3.0, 14); S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(WB, axis=0), axis=1))]
    U = np.c_[np.interp(s, S, WB[:, 0]), np.interp(s, S, WB[:, 1])]; V = np.array([LE.interpolate(v).coords[0] for v in np.linspace(.15, LE.length - .1, len(s))]); zu, zl = 16.24, 15.85
    for i in range(len(s) - 1): b.quad((*V[i], zl), (*V[i + 1], zl), (*U[i + 1], zu), (*U[i], zu), "glass_dark"); b.quad((*V[i], 15.1), (*V[i + 1], 15.1), (*V[i + 1], zl), (*V[i], zl), "concrete_smooth", tint=120)
    for i in range(len(s)):
        t = (V[min(i + 1, len(s) - 1)] - V[max(i - 1, 0)]); t = t / np.linalg.norm(t) * .06; p = [(*(V[i] - t), zl + .03), (*(V[i] + t), zl + .03), (*(U[i] + t), zu + .03), (*(U[i] - t), zu + .03)]; b.quad(*p, "paint_white", lod=MID)
        for a, c in ((p[3], p[0]), (p[1], p[2])): b.quad((*a[:2], a[2] - .05), (*c[:2], c[2] - .05), c, a, "paint_white", lod=FINE)
    for i, o in ((0, 1), (-1, -1)): b.poly([(*U[i], 15.1), (*V[i], 15.1), (*V[i], zl), (*U[i], zu)][::o], "concrete_smooth", tint=120)
    b.collide(np.r_[np.c_[V, np.full(len(V), 15.1)], np.c_[V, np.full(len(V), 16.2)]], [q for i in range(len(V) - 1) for q in ((i, i + 1, i + 1 + len(V)), (i, i + 1 + len(V), i + len(V)))])
    # ---- the stairs: 9 and 16 risers of exposed aggregate between two walls that are not parallel
    yw = lambda x: np.interp(x, [47.0, 48.9, 49.9, 51.15, 53, 54.5, 56, 57.5, 59.0, 60.2], [-8.46, -8.63, -8.66, -8.75, -9.4, -9.98, -10.5, -10.95, -11.38, -11.72]); M = "aggregate_tan"; zl = 13.87; r1, t1, r2, t2 = (ZP - zl) / 9, .3625, .16, 6.4 / 15; xl, zf = 52.6, zl - 16 * r2
    sq = lambda *p, lod, tint=165: b.quad(*p, M, uv=np.array([(v[1], v[0] + v[2]) for v in p]) * 2, lod=lod, tint=tint)          # the grain of the stone is half as coarse as the material by itself
    for x0, z0, n, r, t in ((xs, ZP, 9, r1, t1), (xl, zl, 16, r2, t2)):
        for k in range(n):
            x, z = x0 + k * t, z0 - k * r; lo = z - r - (0 if k < n - 1 else .5); a, c = float(yw(x)) - .06, ye + .06; sq((x, a, lo), (x, c, lo), (x, c, z), (x, a, z), lod=(1,)); sq((x, a, lo), (x, c, lo), (x, c, z - .035), (x, a, z - .035), lod=FINE)
            sq((x + .02, a, z - .035), (x + .02, c, z - .035), (x + .02, c, z), (x + .02, a, z), lod=FINE, tint=135); sq((x, a, z), (x + .02, a, z), (x + .02, c, z), (x, c, z), lod=FINE); b.quad((x, c, z - .035), (x + .02, c, z - .035), (x + .02, a, z - .035), (x, a, z - .035), "shadow_void", lod=FINE)
            if k < n - 1: sq((x, a, z - r), (x + t, float(yw(x + t)) - .06, z - r), (x + t, c, z - r), (x, c, z - r), lod=MID)
        x1, x2 = x0 + (n - 1) * t, x0 + n * t; p = [(x0, float(yw(x0)), z0), (x2, float(yw(x2)), z0 - n * r), (x2, ye, z0 - n * r), (x0, ye, z0)]; sq(*p, lod=FAR); b.collide_quad(*p)
    x1 = xs + 8 * t1; p = [(x1, float(yw(x1)) - .06, zl), (51.15, float(yw(51.15)) - .06, zl), (xl, float(yw(xl)) - .06, zl), (xl, ye + .06, zl), (x1, ye + .06, zl)]; b.poly(p, M, uv=np.array(p)[:, :2] * 2, tint=165); b.collide(p, [[0, 1, 2], [0, 2, 3], [0, 3, 4]])
    red_wall(b, [(47.4, -5.43), (49.45, -5.43), (58.45, -5.43), (59.35, -5.43)], [16.30, 16.30, 12.42, 12.42], 10.8, joints=(1.6, 3.5, 5.0, 6.9, 10.3), seen=11.2, stone=44)
    J = [(49.9, 51.15, 15.50), (51.15, 52.95, 14.88), (52.95, 54.45, 14.25), (54.45, 55.85, 13.65), (55.85, 57.25, 13.08), (57.25, 59.4, 12.52)]
    for k, (x0, x1, z) in enumerate(J): a, c = np.array([(x0, float(yw(x0))), (x1, float(yw(x1)))]); n = np.array([(c - a)[1], -(c - a)[0]]); n *= .21 / np.linalg.norm(n); red_wall(b, [a + n, c + n], z, 10.8, seen=(13.0, 12.9, 12.4, 11.9, 11.5, 11.2)[k], stone=52 + k)
    with b.at(59.8, -11.76, 0, rot=-15) as c: granite_box(c, -.42, .42, -.42, .42, 10.8, 12.52, stone=60, seen=11.2)     # the block that ends it
    line = lambda x: np.interp(x, [xs, xs + 8 * t1, xs + 9 * t1, xl, xl + 15 * t2], [ZP, ZP - 8 * r1, zl, zl, zf + r2]) + .87
    for s, L in ((1, (47.9, 49.2, 50.6, 51.9, 53.2, 54.6, 56, 57.4, 58.8)), (-1, (48.0, 49.3, 50.6, 52, 53.4, 54.8, 56.2, 57.6, 58.9))):
        y = (lambda x: ye - .07) if s > 0 else (lambda x: float(yw(x)) + .075); b.pipe([(x, y(x), float(line(x))) for x in (47.3, xs, xs + 8 * t1, xs + 9 * t1, xl, 53, 54.5, 56, 57.5, 59.0, 59.35)], .024, "paint_black")
        for x in L: b.pipe([(x, y(x), float(line(x)) - .01), (x, y(x), float(line(x)) - .07), (x, y(x) + s * .08, float(line(x)) - .09)], .009, "paint_black", n=(5, 0, 0), lod=FINE)
    step = lambda x: float(line(x)) - .87 + .40
    for x in (48.8, 49.9, 51.4, 52.8, 54.6, 57.6): step_light(b, x, ye, step(x), 0)
    for x in (48.5, 50.5, 52.1, 53.7, 55.1, 56.5, 58.2): step_light(b, x, float(yw(x)), step(x), 180 + float(np.degrees(np.arctan2(yw(x + .3) - yw(x - .3), .6))))
    # ---- under the terrace, on the level of the passage: a glass front with a double door, over it a planter of the same granite as a roof
    W = b.walls([(47.7, yk), (47.7, -.42)], 15.4, 11.0, "concrete_smooth", closed=False, tint=110)[0]; W.put(Curtain(3.43, 2.67, cols=[.455, .725], rows=[.805], cap=(.07, .08), mat="aluminium", glass="glass_curtain", depth=.12, doors={1: Leaf("g", (), handle="pull", stile=.09), 2: Leaf("g", (), handle="pull", stile=.09, hand="left")}), 1.735, 11.35, use="lobby", floor=11.35)
    x0, x1, y0, y1, zb, zt = 47.82, 50.0, yk, -2.95, 14.02, 15.45
    for f, k in (([(x1, y0, zb), (x1, y1, zb), (x1, y1, zt), (x1, y0, zt)], ALL), ([(x1, y1, zb), (x0, y1, zb), (x0, y1, zt), (x1, y1, zt)], ALL), ([(x1, y0, zt), (x1, y1, zt), (x1 - .13, y1 - .13, zt), (x1 - .13, y0, zt)], MID), ([(x1, y1, zt), (x0, y1, zt), (x0, y1 - .13, zt), (x1 - .13, y1 - .13, zt)], MID),
                 ([(x1 - .13, y1 - .13, zt - .06), (x1 - .13, y0, zt - .06), (x1 - .13, y0, zt), (x1 - .13, y1 - .13, zt)], FINE), ([(x0, y1 - .13, zt - .06), (x1 - .13, y1 - .13, zt - .06), (x1 - .13, y1 - .13, zt), (x0, y1 - .13, zt)], FINE)): granite(b, f, 63, k)
    b.quad((x0, y0, zt - .06), (x1 - .13, y0, zt - .06), (x1 - .13, y1 - .13, zt - .06), (x0, y1 - .13, zt - .06), "mulch_bark"); b.quad((x0, y1, zb), (x1, y1, zb), (x1, y0, zb), (x0, y0, zb), "concrete_smooth", tint=90, lod=MID); b.collide_box(x0, x1, y0, y1, zb, zt)
    z = 15.02; b.quad((x1 + .003, y0, z), (x1 + .003, y1, z), (x1 + .003, y1, z + .014), (x1 + .003, y0, z + .014), "paint_umber", lod=FINE); b.quad((x1, y1 + .003, z), (x0, y1 + .003, z), (x0, y1 + .003, z + .014), (x1, y1 + .003, z + .014), "paint_umber", lod=FINE)
    for _ in range(26):                                                   # grasses in it
        x, y, a = rng.uniform(x0 + .15, x1 - .3), rng.uniform(y0 + .15, y1 - .3), rng.uniform(0, 6.28); u = np.array([np.cos(a), np.sin(a)]); h = rng.uniform(.55, .85); m = np.array([x, y])
        for k in range(3): v = np.array([np.cos(a + 1.05 * k * 2), np.sin(a + 1.05 * k * 2)]); w = np.array([-v[1], v[0]]) * .05; p = m + v * .30; b.tris([(*(m - w), zt - .06), (*(m + w), zt - .06), (*(p + w * .7), zt + h * .8), (*(p + v * .22), zt + h)], [[0, 1, 2], [0, 2, 3], [0, 2, 1], [0, 3, 2]], "leaf_bright", lod=FINE)
    b.box(x0 + .1, x1 - .2, y0 + .1, y1 - .2, zt - .06, zt + .5, "leaf_green", skip="D", tint=140, lod=COARSE)
    b.handrail([(47.6, -.34, ZT), (49.62, -.34, ZT)], h=.97, r=.02, rails=3, posts=[0, .95, 2.02], mat="paint_black"); b.collide_quad((47.6, -.34, ZT - .5), (50.0, -.34, ZT - .5), (50.0, -.34, ZT + .97), (47.6, -.34, ZT + .97)); x, y0, y1 = 43.2, -4.65, -2.03; b.pipe([(x, y1, 15.6), (x, y1, 16.64), (x, y1 - .06, 16.70), (x, y0 + .06, 16.70), (x, y0, 16.64), (x, y0, 15.5)], .03, "paint_black"); b.collide_box(x - .03, x + .03, y0, y1, 15.5, 16.73)
    with b.at(43.4, -.4, 0) as p:                                         # telephone of the campus police on the last pier: yellow box, round dark sign, blue lamp
        p.box(-.12, .12, -.13, 0, 16.82, 17.2, "cloth_gold", skip="B", tint=150, lod=MID); p.quad((-.08, -.134, 16.86), (.08, -.134, 16.86), (.08, -.134, 17.0), (-.08, -.134, 17.0), "paint_black", lod=FINE); p.disc(0, -.012, 18.88, .27, .012, "paint_charcoal", 20); p.pipe([(0, -.03, 17.2), (0, -.03, 18.6)], .012, "metal_pewter", lod=FINE)
        with p.at(-.33, -.12, 18.98) as c: c.revolve(Profile(.05, -.12).to(.07, -.04).to(.07, 0), "paint_black", n=(10, 0, 0)); c.revolve(Profile(.055, 0).to(.055, .10).to(0, .13), "paint_navy", n=(10, 0, 0)); c.box(-.03, .03, .02, .12, -.05, .0, "paint_black", skip="B", lod=FINE)
    # ---- what the ground must know
    q = np.vstack([[(xn, -.42), (xn, -10.3)], WB[(WF[:, 0] > xn + .3)], [(51.15, -8.95), (58.95, -11.5), (58.95, yk), (47.45, yk), (47.45, -.42)]]); b.paving.append(np.round(b.campus(q), 2).tolist())
    g.pads += [Polygon([(31.2, -21.4), (60.3, -21.4), (60.3, 0), (31.2, 0)]), Polygon([(47, 0), (112, 0), (112, -8.4), (47, -8.4)])]
    b.note("1462 Clifton Road: terrace, stairs and the west front are measured; the lower storey of the south and east sides, the sloping glass behind the curved wall of the terrace (seen from the air only) and what lies behind the glass door under the terrace are guesses.")


@special("way/43318134")
def clifton_1462(g):
    """1462 Clifton Road: white concrete frame, splayed precast panels, hoods over the plaza windows, the deep entrance and the terrace in front of it.
    Measured in the lidar and read off photographs 001, 006 to 010; the sides away from the promenade follow the front. The floor of the entrance lies .31 m higher than the walk: a ramp of slabs leads up to it."""
    b, q = g.b, g.sp; T, W, P = g.shell("tower"), g.shell("wing"), g.shell("plant"); tan = 96; PANEL = "stucco_taupe"; white = q["wall"][0]["tint"]; z1, z2 = 19.85, 32.45; g.roofs = lambda: None
    slit = dict(mat=PANEL, tint=tan, win=(.55, 1.95), sill=1.05)
    for f in T.w:  # three storeys of panels on all four sides
        n = round(f.L / 7.31); f.bare = f.head > 200 and f.head < 280
        for k, (u, w) in enumerate(bays(f.L, n, .6, .47)): f.put(panel_bay(w, z2 - z1, 4, 3, sides=f.bare, seeds=k + f.i * 9, **slit), u, z1, use="lab", floor=z1); g.reserve(f, u - w / 2, u + w / 2, z1, z2)
        if f.bare: front = f
        elif not g.open(f, 5, f.L - 5, 17.5): continue  # behind the low wing
        else:
            for k, (u, w) in enumerate(bays(f.L, n, .6, .47)):
                zb = max(15.95, float(f.gr[g.over(f, u - w / 2, u + w / 2)].max()) + .75); h = 18.95 - zb
                if h < 2.6 or not g.free(f, u - w / 2, u + w / 2, zb, 18.95) or not g.open(f, u - w / 2, u + w / 2, zb): continue
                f.put(panel_bay(w, h, 4, 1, sides=False, seeds=k + 60 + f.i * 9, **{**slit, "win": (.55, 1.7), "sill": .7}), u, zb, use="lab", floor=15.5); g.reserve(f, u - w / 2, u + w / 2, zb, 18.95)
    # ------------------------------------------------------------ the low wing: columns, a deep roof beam, rough panels with dark slots between them. Its roof reaches 1.95 m farther north and 1.35 m farther east
    # than the outline of the map: the columns of these two sides stand where they are, the walls (the ground is made for them) that much behind them
    XN, YE, SO, FA = -.55, 35.65, 18.51, 20.1; fw, rw, lw = [next(f for f in W.w if turn(f.head, h) < 5) for h in (241, 61, 331)]; tile = dict(panel="concrete_smooth", tint=100); PX = [-.22 + 6.04 * k for k in range(8)]; PY = [YE - .335 - 7.076 * k for k in range(6)][::-1]
    for f in (fw, rw, lw): f.bare = True
    for f in (rw, lw): f.z1 = SO + .05
    for k in range(7):
        x0, x1 = max(1.42, PX[k] + .3), PX[k + 1] - .3; u, w = (x0 + x1) / 2 - 1.4, x1 - x0; zb = max(15.45, float(fw.gr[g.over(fw, u - w / 2, u + w / 2)].max()) + .04); fw.put(slot_bay(w, SO - zb, 3 if k else 2, **tile), u, zb, use="office"); g.reserve(fw, u - w / 2, u + w / 2, zb, SO)
        with fw.on(u, zb) as p: p.quad((-w / 2, 0, .004), (w / 2, 0, .004), (w / 2, .85, .004), (-w / 2, .85, .004), "step_concrete", lod=FINE, tint=90)
    b.box(.1, 1.42, .45, .63, 15.3, SO, "concrete_smooth", skip="TDR", tint=100, bevel=0)                                                       # end wall of the walk behind the columns
    for f, M in ((rw, [43.3 - x for x in PX]), (lw, [34.3 - y for y in PY])):
        M = sorted(M)
        for a, c in zip(M[:-1], M[1:]):
            a, c = max(a + .34, .06), min(c - .34, f.L - .06); zb = max(15.45, float(f.gr[g.over(f, a, c)].max()) + .04)
            if c - a > 3 and g.free(f, a, c, zb, SO): f.put(slot_bay(c - a, SO - zb, 3, depth=.06, **tile), (a + c) / 2, zb, use="office"); g.reserve(f, a, c, zb, SO)
    for x, y in [(XN, max(y - .335, -.4)) for y in PY] + [(x - .33, YE - .65) for x in PX[1:]]: zg = float(min(lw.gr.min(), rw.gr.min())) - .5; b.box(x, x + .65, y, y + .67, zg, SO, "concrete_white", skip="TD", tint=white, bevel=.02, collide=True)
    for r in ([(XN, -.4), (1.4, -.4), (1.4, YE), (XN, YE)], [(1.4, 34.3), (42.9, 34.3), (42.9, YE), (1.4, YE)]): b.poly([(x, y, SO) for x, y in r[::-1]], "concrete_white", tint=white)
    for A, B in (((XN, -.4), (1.4, -.4)), ((42.9, YE), (XN, YE)), ((XN, YE), (XN, -.4))): b.quad((*A, SO), (*B, SO), (*B, FA), (*A, FA), "concrete_white", tint=white)
    ring = [(XN, -.4), (42.9, -.4), (42.9, YE), (XN, YE)]; lid(b, ring, 19.6, [FA - 19.6, 0, FA - 19.6, FA - 19.6], "roof_membrane", "concrete_white", thick=.85, tint=white, rtint=15, cap="roof_tpo", ctint=150, skirt="roof_tpo", stint=90, across=True); b.shadow(*prism_mesh(np.array(ring), SO, FA - .1))
    b.foot_ok(4, "photographs 008 and 009: the dark slots of the low wing run down to the floor")
    pent = b.walls([(27.3, 16.55), (39.8, 16.55), (39.8, 28.65), (27.3, 28.65)], 22.75, 19.55, "concrete_white", tint=int(white) - 25, name="wing penthouse"); joints(pent[0], us=[3.1, 6.25, 9.4]); joints(pent[3], us=[4.0, 8.1]); lid(b, pent.pts, 22.25, .5, "roof_membrane", "concrete_white", tint=int(white) - 25, rtint=20, thick=.35, cap="roof_tpo", ctint=110)
    with pent[3].on(1.5, 20.0) as p: slats(p, -.9, .9, 0, 2.0, mat="louver", tint=70)
    for v in ((27.3, 42.9, 14.0, 14.7), (27.3, 28.05, 14.7, 16.55), (39.8, 42.9, 27.95, 28.65)): b.box(*v, 19.58, 20.02, "roof_tpo", skip="D", tint=110, bevel=0)
    # ------------------------------------------------------------ roof of the tower, .98 m of parapet a metre thick; the mechanical floor on it is a hall with pits in its roof, through which it breathes
    tp = np.array(T.w.pts); lid(b, tp, 32.87, .98, "roof_membrane", "concrete_white", thick=[1.0, .62, 1.0, .55], tint=white, rtint=20, cap="roof_tpo", ctint=170, skirt="roof_tpo", stint=90, holes=[[(43.5, 6.35), (43.5, 35.65), (108.0, 35.65), (108.0, 6.35)]], across=True)
    pits = [(58.2, 59.0, 14.4, 20.2), (58.2, 59.0, 20.9, 27.0), (84.8, 100.5, 31.6, 34.7), (96.8, 100.8, 7.15, 10.65)]; HALL = "metal_panel_light"
    lid(b, P.w.pts, 37.0, .2, "roof_membrane", HALL, thick=.28, tint=100, rtint=0, cap="roof_tpo", ctint=60, holes=[[(x0, y0), (x0, y1), (x1, y1), (x1, y0)] for x0, x1, y0, y1 in pits], across=True)
    for k, v in enumerate(pits): well(b, *v, 37.0, 32.9, "metal_taupe_light" if k > 1 else "metal_taupe", tint=70, kerb=.2 if k < 2 else .14, kmat="roof_tpo", ktint=60)
    b.box(91.2, 91.75, 31.6, 34.7, 36.7, 37.05, "roof_tpo", bevel=0); [b.box(84.8, 100.5, y, y + .22, 36.45, 36.8, "galvanized", skip="LR", bevel=0, lod=MID) for y in (32.75, 33.85)]
    b.box(59.24, 60.55, 13.6, 27.6, 36.98, 37.1, "metal_seam_white", skip="D", bevel=0, tint=100); b.box(103.7, 107.55, 18.0, 23.6, 36.98, 38.45, HALL, skip="D", top="roof_membrane", tint=100, bevel=0)
    for v in ((50.3, 50.5, 30.4, 34.2), (50.5, 57.6, 30.4, 30.6), (57.5, 57.7, 27.3, 30.4), (57.5, 57.7, 10.9, 12.6), (50.5, 57.7, 10.7, 10.9), (50.3, 50.5, 6.7, 10.9), (61.0, 67.6, 15.6, 15.8), (69.6, 78.6, 21.9, 22.1), (78.6, 78.85, 10.7, 30.6), (78.85, 84.5, 30.4, 30.6), (78.85, 96.5, 10.6, 10.8), (95.6, 95.8, 15.9, 22.1)):                                      # low steps between the fields of the roofing: a pale edge and the dirt that gathers at its foot
        b.box(*v, 36.98, 37.09, "roof_membrane", skip="D", bevel=0, lod=MID, tint=128); x0, x1, y0, y1 = v
        b.box(*((x1, x1 + .27, y0, y1) if y1 - y0 > x1 - x0 else (x0, x1, y0 - .27, y0)), 36.98, 37.05, "roof_epdm", skip="D" + ("L" if y1 - y0 > x1 - x0 else "B"), bevel=0, lod=MID, tint=150)
    for f in P.w: f.bare = "all"; joints(f, us=np.arange(1.84, f.L - .6, 1.84), z=(32.9 if f.i in (0, 2) else 33.85, 37.1), mat="metal_taupe", w=.024, far="paint_grey")
    # ------------------------------------------------------------ south end: a long flat canopy of concrete over the docks of the lowest storey
    sw = next(f for f in T.w if turn(f.head, 151) < 5); x0, x1 = 108.7, 110.45; y0, y1 = 5.6, 34.9; V = [(x0, 15.95), (x0, 15.6), (x1, 15.32), (x1, 15.58)]
    for i in range(4):
        if i: a, c = V[i], V[(i + 1) % 4]; b.quad((a[0], y0, a[1]), (a[0], y1, a[1]), (c[0], y1, c[1]), (c[0], y0, c[1]), "concrete_white" if i < 3 else "roof_membrane", tint=int(white) - 30 if i < 3 else 60)
    for y, o in ((y0, -1), (y1, 1)): b.poly([(x, y, z) for x, z in V][::o], "concrete_white", tint=int(white) - 30)
    gu = lambda u, w: float(sw.gr[g.over(sw, u - w / 2, u + w / 2)].max()) + .03
    for u in (18.9, 23.3): zb = gu(u + .4, 3.3); shutter(sw, u + .4, zb, 3.3, 3.2, tint=70); g.reserve(sw, u - 1.4, u + 2.2, zb - .3, 15)
    zb = gu(27.2, 1.0); sw.put(Opening(1.05, 2.15, depth=.12, extra=lambda p: (p.frame(-.525, .525, 0, 2.15, (.06, .06, .0, .06), .02, .12, "metal_taupe", lod=MID), p.quad((-.525, .11, 0), (.525, .11, 0), (.525, .11, 2.15), (-.525, .11, 2.15), "paint_grey"))), 27.2, zb)
    with sw.on(30.4, 0) as p: slats(p, -1.5, 1.5, 12.7, 15.0, mat="louver", tint=70)
    joints(sw, us=[7.6, 14.9, 22.2 - .6, 29.0 - .4, 36.2], z=(11.6, 15.5), mat="metal_taupe", w=.03, far="metal_taupe")
    # ------------------------------------------------------------ the plaza side: hoods, dark glass below them, the entrance in the first bay
    f = front; B = bays(f.L, 9, .6, .47); u, w = B[0]; zf = 15.75; back = f.recess(Void(w, 18.85 - zf, depth=2.4), u, zf); back.zone(-99, 99, "marble_calico", 90); gw = back.L - .45; back.put(Curtain(gw, 2.86, cols=[.13, .29, .45, .52, .68, .84], rows=[.86], cap=(.07, .08), mat="paint_black", glass="glass_curtain", doors={1: Leaf("g", (), handle="pull", stile=.09), 2: Leaf("g", (), handle="pull", stile=.09, hand="left"), 4: Leaf("g", (), handle="pull", stile=.09), 5: Leaf("g", (), handle="pull", stile=.09, hand="left")}), back.L / 2 - .1, zf, use="lobby", floor=zf)
    with f.on(u, zf) as p:
        p.quad((-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 2.5, 0), (-w / 2, 2.5, 0), "step_concrete", tint=118); p.collide_quad((-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 2.5, 0), (-w / 2, 2.5, 0)); [p.revolve(Profile(.11, 0).to(.11, .012).to(.08, .012), "lamp_glow", n=(12, 0, 0)) for _ in ()]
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
    terrace_1462(g, f)
    q["window"] = None; g.walks = [k for k in g.walks if k["f"] is not front and k["f"] not in list(W.w)]
    b.note("Roofs, mechanical hall, penthouse of the wing, canopy and yard at the south end are measured (lidar 2018) or seen in the aerial photographs of 2019 to 2025; at that end the two shutters, the steel door and the louvres are guesses.")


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
    """O. Wayne Rollins Research Center. The front toward the lawn is read through the solved cameras of photographs 004, 005 and 006 (rms 1 to 11 pixels): bays of 3.29 m, five storeys of 4.3 m, deep openings with a
    light above each, L-shaped fields of glass that climb from storey to storey, the entrance bay with its portal of precast concrete and pink granite, slots and paired bays in the wing. The long sides toward the
    railway are galleries: beams of precast concrete before a band of windows, steel grating between them. Three closed towers carry the exhaust of the laboratories: yards of steel grating with fans under tall steel
    stacks. Heights and plan of everything above the first storey from the laser survey of 2018, the towers' panels from photograph rsph2/001."""
    b, q = g.b, g.sp; b.thrift = "far"; q["window"] = None; g.roofs = lambda: None; S = {s.name: s for s in g.shells}; M = S["main"].w; f = max((x for x in M if turn(x.head, 61) < 5), key=lambda x: x.L + (30 if x.a[1] < 1 else 0)); wing = max((x for x in M if turn(x.head, 61) < 5 and x is not f), key=lambda x: x.L)
    F = [15.6 + 4.3 * k for k in range(6)]; PINK, WHITE_ = "granite_pink", "paint_white"; W0 = 2.75; mid = lambda k: 60.52 - 3.29 * k; tint = q["wall"][0].get("tint"); wall = q["wall"][0]["mat"]; ROOF = dict(roof="roof_membrane", rtint=0); BOX = dict(tint=tint, bevel=0); JOINT = [z for z in (19.38, 23.68, 27.98, 32.28)]
    lower, upper, rear = 15.3, 38.38, 37.95; RS, RN, YS, YN = 27.75, 33.8, 28.62, 34.84   # top of the lowest storey; parapets toward the lawn and toward the railway; the walls behind the galleries and the planes of their beams
    made = {}; deep = lambda w: made.setdefault(w, Window(w, 2.27, Fixed(2 if w > 1.9 else 1, 1, .05), depth=.13 if w == 2.1 else .62, frame=.05, mat="aluminium", use="lab"))          # 2.1: the two that meet at the corner of the wing
    def unit(x, u, k, w=W0):
        """One bay of one storey: deep window between two bands of granite, above it a light in a white frame."""
        if not g.free(x, u - w / 2, u + w / 2, F[k] - .1, F[k] + 3.09, .02) or float(x.gr[g.over(x, u - w / 2, u + w / 2)].max()) > F[k] + .1: return
        x.put(deep(w), u, F[k] + .05, use="lab", floor=F[k]); g.reserve(x, u - w / 2, u + w / 2, F[k] - .1, F[k] + 3.09)
        with x.on(u, F[k]) as p:
            for z0, z1 in ((-.10, .05), (2.32, 2.47)): p.quad((-w / 2, -.012, z0), (w / 2, -.012, z0), (w / 2, -.012, z1), (-w / 2, -.012, z1), PINK, lod=FINE)
            p.frame(-w / 2, w / 2, 2.47, 3.09, .055, -.025, -.012, WHITE_, lod=FINE); p.quad((-w / 2, -.012, 2.47), (w / 2, -.012, 2.47), (w / 2, -.012, 3.09), (-w / 2, -.012, 3.09), "glass_window", lod=FINE)
            p.quad((-w / 2, -.02, 2.47), (w / 2, -.02, 2.47), (w / 2, -.02, 3.09), (-w / 2, -.02, 3.09), WHITE_, lod=(1,)); p.quad((-w / 2 + .07, -.035, 2.54), (w / 2 - .07, -.035, 2.54), (w / 2 - .07, -.035, 3.02), (-w / 2 + .07, -.035, 3.02), "glass_window", lod=(1,)); p.quad((-w / 2, -.02, -.1), (w / 2, -.02, -.1), (w / 2, -.02, .05), (-w / 2, -.02, .05), PINK, lod=(1,))
    def field(k, a, m, c):
        """Glass over two storeys: bays a..c in the upper storey k + 1, only a..m in the lower one; a white truss runs behind the glass at the floor between them."""
        L = mid(a) - W0 / 2; zs = F[k + 1] + .05
        for u0, u1, z0, z1, rows in ((L, mid(m) + W0 / 2, F[k] + .05, zs - .02, [3.04 / 4.28]), (L, mid(c) + W0 / 2, zs, F[k + 1] + 3.09, 1)):
            n = round((u1 - u0) / 1.55); f.put(Curtain(u1 - u0, z1 - z0, cols=n, rows=rows, cap=(.05, .05), hcap=(.09, .06), mat=WHITE_, glass="glass_curtain", depth=.12, use="atrium"), (u0 + u1) / 2, z0, floor=F[k]); g.reserve(f, u0, u1, z0 - .02, z1 + .02)
        u0, u1 = L, mid(m) + W0 / 2; n = round((u1 - u0) / 1.55); s = (u1 - u0) / n; z0, z1 = F[k] + 3.14, F[k + 1] + .0
        with f.on(0, 0) as p:
            for i in range(n): A, B = ((u0 + i * s, z0), (u0 + (i + 1) * s, z1)) if i % 2 == 0 else ((u0 + i * s, z1), (u0 + (i + 1) * s, z0)); p.quad((A[0], .085, A[1] - .05), (B[0], .085, B[1] - .05), (B[0], .085, B[1] + .05), (A[0], .085, A[1] + .05), WHITE_, lod=FINE)
    # ------------------------------------------------------------ entrance bay between the wall and the block at its right
    zf = 15.61; zt = 35.94; a0, a1 = 62.40, 71.40; back = f.recess(Void(a1 - a0, zt - zf, depth=.95, passage=True), (a0 + a1) / 2, zf); g.reserve(f, a0, a1, zf, 38.2); U = lambda u: back.L / 2 + (u - (a0 + a1) / 2)
    back.put(Curtain(back.L - .1, zt - 28.35 - .1, cols=[.175, .36, .545, .73, .915], rows=[(32.15 - 28.35) / 7.49, (33.55 - 28.35) / 7.49], cap=(.05, .06), hcap=(.10, .07), mat=WHITE_, glass="glass_curtain", depth=.03, use="atrium"), back.L / 2, 28.35, floor=28.5)
    for z0, z1 in ((24.2, 27.4), (19.95, 23.1)):
        for u, ww in ((63.15, 1.3), (70.6, 1.3)): back.put(Curtain(ww, z1 - z0, cols=1, rows=[.72], cap=(.05, .05), hcap=(.06, .05), mat="aluminium", glass="glass_curtain", depth=.03, use="lobby"), U(u), z0)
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
    f.recess(Void(.85, 2.05, depth=.9), 70.97, zt + .03)                       # the beam with the name ends short of the block
    # ------------------------------------------------------------ bays of the front
    f.bare = "all"; [field(*v) for v in ((3, 2, 1, 0), (2, 5, 4, 3), (1, 8, 7, 6), (0, 11, 10, 9))]
    wide = lambda k, a, c, h=2.62: (f.put(Curtain(mid(c) - mid(a) + W0, h, cols=2 * (a - c + 1), rows=[.72], cap=(.05, .05), hcap=(.07, .05), mat="aluminium", glass="glass_curtain", depth=.62, use="lab"), (mid(a) + mid(c)) / 2, F[k] + .05, floor=F[k]), g.reserve(f, mid(a) - W0 / 2, mid(c) + W0 / 2, F[k] - .1, F[k] + 3.09))
    wide(1, 5, 4, 3.0); wide(0, 8, 7, 3.0); wide(1, 1, 1, 3.0)
    for k in range(5): [unit(f, mid(i), k) for i in range(12)]; unit(f, 73.19, k); unit(f, 5.96, k) if k < 4 else None; [unit(f, mid(i), k) for i in (12, 13, 14, 15) if k < 4]
    # the terrace on the fifth storey: open to the sky, its parapet is the wall below, louvres and a red strip at its back
    T0, T1, TY = 6.9, 21.8, 2.0; f.z1 = 33.4; f.gable((0, upper), (T0, upper), (T0, 33.4), (T1, 33.4), (T1, upper), (f.L, upper)); tw = b.walls([(T0, 0), (T0, TY), (T1, TY), (T1, 0)], [upper, rear, upper], 32.7, wall, closed=False, tint=tint, name="terrace", shadow=False)
    b.poly([(T0, 0, 32.8), (T1, 0, 32.8), (T1, TY, 32.8), (T0, TY, 32.8)], "roof_membrane_grey", tint=170); b.box(T0, T1, 0, .28, 32.8, 33.42, wall, skip="FDLR", **BOX); b.collide_box(T0, T1, 0, .28, 32.8, 33.42)
    with tw[1].on(0, 32.8) as p:
        for i in range(4): slats(p, .25 + 3.45 * i, .25 + 3.45 * i + 3.3, .15, 3.35, tint=40, posts=1)
        p.quad((14.1, -.02, .15), (14.65, -.02, .15), (14.65, -.02, 3.35), (14.1, -.02, 3.35), "paint_brickred")
    # ------------------------------------------------------------ the wing in the north and the sides of the block
    wx = lambda x: x - wing.a[0]; wing.bare = "all"; end = next(x for x in M if x.a[0] > 135 and x.L > 9 and abs(x.dir[1]) > .9); end.bare = "all"; notch = max((x for x in M if x.dir[1] > .9 and abs(x.a[0] - 128.3) < .3), key=lambda x: x.L); low = lambda x, u, w, z0, z1, d=.82: x.recess(Void(w, z1 - z0, depth=d, passage=False), u, z0)
    big = {(3, 104.56): 1, (3, 114.4): 1, (2, 94.69): 1, (1, 94.69): 1}                # deep bays without the light above, as at the double bays of the front
    def bay(x, u, k, w, room="lab"): x.put(Curtain(w, 3.0, cols=max(2, round(w / 1.4)), rows=[.72], cap=(.05, .05), hcap=(.07, .05), mat="aluminium", glass="glass_curtain", depth=.62, use=room), u, F[k] + .05, floor=F[k]); g.reserve(x, u - w / 2, u + w / 2, F[k] - .1, F[k] + 3.09)
    for x0, x1 in ((82.1, 83.35), (126.3, 128.3)): s = low(wing, wx((x0 + x1) / 2), x1 - x0, 15.5 if x0 > 100 else 19.7, 36.15); g.reserve(wing, wx(x0), wx(x1), 15, 36.3); joints(s, zs=JOINT[1 if x0 < 100 else 0:], u=(.15, s.L - .15))
    bay(wing, wx((107.85 + 111.1) / 2), 1, 111.1 - 107.85 + W0); [bay(wing, wx(x), k, W0) for k, x in big]
    for k in range(5):
        [unit(wing, wx(x), k) for x in (80.25, 84.8, 88.1, 91.4, 94.69, 97.98, 101.27, 104.56, 107.85, 111.1, 114.4, 117.7, 121.0, 124.3, 130.1)]; unit(wing, wx(134.26), k, 2.1); unit(end, 1.19, k, 2.1); [unit(notch, u, k) for u in (2.98, 6.27, 9.56) if k]
    s = low(end, 6.05, 2.6, 15.2, 36.3, .9); s.zone(-9, 99, "bronze_dark", 60); s.put(Curtain(2.3, 20.6, cols=2, rows=[(v + .1) / 20.6 for v in (4.2, 8.5, 12.8, 17.1)], cap=(.06, .06), mat="bronze_dark", glass="glass_curtain", depth=.05, use="stair"), s.L / 2, 15.45); g.reserve(end, 4.7, 7.4, 15, 36.4)
    side = next(x for x in M if abs(x.a[0] - 79.16) < .1 and x.dir[1] > .9); side.bare = "all"; [unit(side, 3.44, k, 1.55) for k in range(5)]
    for x in (side, *[x for x in M if 77 < x.a[0] < 79.3 and x.L < 3 and x is not side]): x.z1 = upper
    wing.z1 = upper
    for x in (f, wing): [joints(x, zs=[z], u=v, mat="stucco_taupe", w=.02, far="stucco_taupe") for z in JOINT for v in (((.05, 62.35), (a1 + .05, x.L - .05)) if x is f else ((.05, wx(82.05)), (wx(83.4), wx(126.25)), (wx(128.35), x.L - .05)))]
    joints(wing, zs=[37.0], u=(.05, wing.L - .05)); joints(end, us=[8.9], zs=JOINT, u=(2.35, 4.7), z=(15.3, 37.1)); joints(end, zs=[*JOINT, 37.1], u=(7.4, end.L - .03)); joints(side, us=[2.42], z=(15.7, upper - .1)); joints(notch, zs=JOINT, u=(.05, notch.L - .05))
    # ------------------------------------------------------------ south-east end: from the second storey on the walls stand 1.25 m beyond the lowest storey, 1.5 m in the court
    coat = b.walls([(6.3, 24.3), (6.3, 11.4), (-1.25, 11.4), (-1.25, 0), (0, 0)], [rear, upper, upper, upper], lower, wall, closed=False, tint=tint, name="coat", shadow=False)
    for x in M:                                                                                                                                # what the coat hides ends below the roof
        if x.L > 1 and x.point(x.L / 2)[0] < 7.95 and x.point(x.L / 2)[1] > .5: x.z1 = 36.9
    b.poly([(-1.25, 0, lower), (-1.25, 11.4, lower), (0, 11.4, lower), (0, 0, lower)], wall, tint=tint); b.poly([(0, 10.79, lower), (0, 11.4, lower), (6.3, 11.4, lower), (6.3, 10.79, lower)], wall, tint=tint)
    joints(coat[0], us=[4.3, 8.6], zs=[*JOINT, 36.7]); joints(coat[1], us=[3.8], zs=[*JOINT, 37.0]); joints(coat[2], us=[1.9], zs=[*JOINT, 37.0]); joints(coat[3], zs=JOINT, mat="stucco_taupe", w=.02, far="stucco_taupe")
    # ------------------------------------------------------------ galleries of the long sides toward the railway
    def gallery(x, x0, x1, yo, first):
        """Storeys of a long side: a band of windows, before it beams of precast concrete with a floor of steel grating behind each, sloping struts under them. first: where the joints of the beams begin."""
        u0, u1 = sorted((x.u_of(x0, x.a[1]), x.u_of(x1, x.a[1]))); D = abs(yo - x.a[1]); us = [u for u in np.arange(x.u_of(first, 0) if x.u_of(first, 0) < u1 else u0, u1 - 1, 6.58) if u > u0 + 1]; L = u1 - u0 - 1.8; m = (u0 + u1) / 2; n = round(L / 1.645)
        for k in range(5):
            x.put(Band(L, 2.25, cols=n, rows=[.27], cap=(.05, .05), hcap=(.07, .05), mat="bronze_dark", glass="glass_window", depth=.14, use="lab"), m, F[k] + .05, floor=F[k])
            with x.on(m, F[k]) as p:
                p.quad((-L / 2, -.012, 2.32), (L / 2, -.012, 2.32), (L / 2, -.012, 2.47), (-L / 2, -.012, 2.47), "paint_brickred", tint=40, lod=FINE); p.quad((-L / 2, -.03, 2.32), (L / 2, -.03, 2.32), (L / 2, -.03, 2.47), (-L / 2, -.03, 2.47), "paint_brickred", tint=40, lod=(1,))
                p.quad((-L / 2, -.012, 2.47), (L / 2, -.012, 2.47), (L / 2, -.012, 3.09), (-L / 2, -.012, 3.09), "glass_dark", lod=FINE); p.quad((-L / 2, -.03, 2.47), (L / 2, -.03, 2.47), (L / 2, -.03, 3.09), (-L / 2, -.03, 3.09), "glass_dark", lod=(1,)); p.quad((-L / 2, -.012, .66), (L / 2, -.012, .66), (L / 2, -.012, .72), (-L / 2, -.012, .72), WHITE_, lod=MID)
        with x.on(0, 0) as p:
            for k in range(1, 6):
                t = F[k] - .3; p.box(u0, u1, -D, -D + .24, t - 1.55, t, wall, skip="LR", tint=tint, bevel=0); p.quad((u0, -D + .24, t - .06), (u1, -D + .24, t - .06), (u1, 0, t - .06), (u0, 0, t - .06), "grating", tint=60); p.quad((u0, 0, t - .1), (u1, 0, t - .1), (u1, -D + .24, t - .1), (u0, -D + .24, t - .1), "grating", tint=0, lod=MID)
                for u in us: p.quad((u - .016, -D - .004, t - 1.55), (u + .016, -D - .004, t - 1.55), (u + .016, -D - .004, t), (u - .016, -D - .004, t), "bronze_dark", lod=FINE); p.quad((u - .05, -D - .03, t - 1.55), (u + .05, -D - .03, t - 1.55), (u + .05, -D - .03, t), (u - .05, -D - .03, t), "metal_taupe", lod=(1,))
                for u in (u0 + .75, *us, *[v + 3.29 for v in us if v + 3.6 < u1], u1 - .75):
                    a, h = -D + .3, t - 1.55; e = .13; S_ = [(a, h), (a + .26, h), (0, h - .62), (0, h - .98)]                                  # a sloping strut: from the wall up to the beam
                    for s_ in (-1, 1): v = [(u + s_ * e, y, z) for y, z in S_]; p.poly(v if s_ > 0 else v[::-1], wall, tint=tint, lod=FINE)
                    p.quad((u - e, 0, h - .98), (u + e, 0, h - .98), (u + e, a, h), (u - e, a, h), wall, tint=tint, lod=MID); p.quad((u - e, a + .26, h), (u + e, a + .26, h), (u + e, 0, h - .62), (u - e, 0, h - .62), wall, tint=tint, lod=FINE)
    gs = next(x for x in M if x.dir[0] < -.9 and abs(x.a[1] - RS) < .2 and x.L > 20); gn = next(x for x in M if x.dir[0] < -.9 and abs(x.a[1] - RN) < .2 and x.L > 20); gs.bare = gn.bare = notch.bare = "all"; gallery(gs, 6.9, 59.0, YS, 52.4); gallery(gn, 73.8, 128.3, YN, 121.7)
    # ------------------------------------------------------------ lowest storey toward the railway
    B0 = 11.3; bs = max((x for x in S["south"].w if x.dir[0] < -.9), key=lambda x: x.L); bn = max((x for x in S["north"].w if x.dir[0] < -.9), key=lambda x: x.L)
    F.append(B0)                                                               # storey -1
    for i in range(7): u = bs.u_of(13.6 + 3.29 * i, YS); unit(bs, u, -1)
    for x in (45.2, 49.9): u = bs.u_of(x, YS); g.reserve(bs, u - 1.9, u + 1.9, B0 - .3, B0 + 3.4); shutter(bs, u, B0 + .02, 3.6, 3.2)
    with bs.on(0, 0) as p:
        for x in (54.4, 57.4): u = bs.u_of(x, YS); slats(p, u - 1.2, u + 1.2, 12.2, 14.4, mat="louver", tint=60)
    joints(bs, us=[bs.u_of(x, YS) for x in (11.95, 43.0, 52.6)], zs=[14.75], z=(9.5, lower), u=(.05, bs.L - .05))
    # ------------------------------------------------------------ towers with the exhaust of the laboratories
    PJ = [19.7, 24.0, 28.2, 32.4, 36.8, 41.0]; Y = 42.2                         # joints of their panels; floor of the yards on them
    t2 = S["t2"].w; r2 = [x for x in t2 if x.dir[0] < -.9 and x.a[1] > 34]
    for x in t2: x.bare = "all"; x.z1 = Y
    for x in r2: x.z1 = Y + .45; joints(x, us=[x.L / 2 if x.a[0] < 65 else 3.0], zs=PJ, z=(15.7, Y + .4), u=(.03, x.L - .03))
    for x in t2:
        if x.dir[1] < -.9 and x.a[1] > 34 or x.dir[1] > .9 and x.a[1] > 30: joints(x, zs=PJ, z=(15.7, Y))
    well = next(x for x in t2 if x.dir[0] < -.9 and 30 < x.a[1] < 31); [well.put(Band(well.L - .5, 2.25, cols=3, rows=[.27], cap=(.05, .05), mat="bronze_dark", glass="glass_window", depth=.14, use="lab"), well.L / 2, F[k] + .05, floor=F[k]) for k in range(5)]; joints(well, zs=PJ[:5])
    b.poly([(62.9, 30.5, 15.55), (67.7, 30.5, 15.55), (67.7, 34.84, 15.55), (62.9, 34.84, 15.55)], "roof_gravel_dark"); b.box(62.9, 67.7, 34.54, 34.84, 40.9, Y + .45, wall, skip="LR", **BOX)
    hi = b.walls([(56.82, 34.84), (55.6, 34.84), (55.6, 30.5), (56.82, 30.5)], 44.2, lower, wall, closed=False, tint=tint, name="shaft"); hi[0].put(Curtain(.98, 25.2, cols=1, rows=[(z - 15.7) / 25.2 for z in (18.2, 19.8, 22.4, 23.9, 26.6, 28.1, 30.7, 32.3, 35.0, 36.6, 39.3)], cap=(.05, .06), mat="bronze_dark", glass="glass_curtain", depth=.05, use="stair"), .61, 15.7); joints(hi[1], us=[2.17], zs=PJ, z=(lower, 44.2)); joints(hi[2], zs=PJ)
    b.poly([(55.6, 30.5, lower), (55.6, 34.84, lower), (56.82, 34.84, lower), (56.82, 30.5, lower)], wall, tint=tint)
    b.box(55.6, 56.82, 30.5, 34.84, 44.2, 44.27, wall, skip="D", **BOX); b.quad((56.82, 30.5, Y), (56.82, 34.84, Y), (56.82, 34.84, 44.2), (56.82, 30.5, 44.2), wall, tint=tint)
    b.box(56.82, 62.9, 34.56, 34.86, Y + .4, 44.25, wall, skip="DL", **BOX); b.box(56.82, 59.1, 30.46, 30.76, Y, 44.25, wall, skip="DL", **BOX)
    b.box(59.0, 60.05, RS, 30.46, 36.6, Y, wall, skip="RBT", **BOX)
    b.poly([(59.0, RS, Y), (73.8, RS, Y), (73.8, YN - .3, Y), (56.82, YN - .3, Y), (56.82, 30.46, Y), (59.0, 30.46, Y)], "grating", tint=190); b.box(62.9, 73.8, YN - .3, YN, Y + .4, Y + .47, "aluminium", skip="D", bevel=0); b.box(56.82, 73.8, YN - .32, YN - .3, Y, Y + .45, wall, skip="BLRDT", **BOX)
    catwalk(b, 58.9, 73.8, 25.1, RS, 42.72, hang="B", rail=[[(58.9, RS), (58.9, 25.1), (64.75, 25.1)], [(65.75, 25.1), (75.4, 25.1), (75.4, 33.6), (73.8, 33.6)]], mtint=190); catwalk(b, 73.8, 75.4, 25.1, RS, 42.72, mtint=190); catwalk(b, 73.8, 75.4, RS, 33.6, 42.72, hang="L", mtint=190)
    # tower in the south
    t1 = b.walls([(.2, 24.3), (6.3, 24.3), (6.9, 24.3), (6.9, RS), (6.9, YS), (.2, YS)], Y, [lower - .1, 36.9, 36.9, lower - .1, lower - .1, lower - .1], wall, tint=tint, name="t1"); joints(t1[0], us=[3.05], zs=PJ); joints(t1[4], us=[3.35], zs=PJ); joints(t1[5], us=[2.15], zs=PJ)
    b.poly([(.62, 22.92, lower), (6.3, 22.92, lower), (6.3, 24.3, lower), (.62, 24.3, lower)], "roof_membrane_grey", tint=170); b.poly([(.2, 24.3, lower), (.2, YS, lower), (.62, YS, lower), (.62, 24.3, lower)], wall, tint=tint)
    b.poly([(.2, 24.3, Y), (6.9, 24.3, Y), (6.9, YS, Y), (.2, YS, Y)], "grating", tint=190); b.box(.0, .28, 24.3, 27.6, Y - .3, 44.2, wall, **BOX); b.box(2.4, 7.0, YS - .1, YS + .18, Y - .3, 44.2, wall, **BOX)
    catwalk(b, .3, 6.5, 22.3, 24.3, 42.75, hang="B", rail=[[(.3, 24.3), (.3, 22.3), (6.5, 22.3)]], mtint=190); catwalk(b, 6.5, 8.8, 22.1, 29.2, 42.72, rail=[[(6.5, 22.1), (8.8, 22.1), (8.8, 29.2), (7.0, 29.2)]], mtint=190)
    # tower in the north with the glass of its stair in a notch of the corner
    N0, N1 = 30.0, 35.07; X3, XE = 128.3, 135.45; t3 = b.walls([(X3, N0), (XE, N0), (XE, 33.6), (134.2, 33.6), (134.2, YN), (X3, YN)], N1, lower - .1, wall, tint=tint, name="t3"); t3u = b.walls([(X3, N0), (XE, N0), (XE, YN), (X3, YN)], Y, N1, wall, tint=tint, name="t3 top")
    rows = [18.2, 19.8, 22.4, 23.9, 26.6, 28.1, 30.7, 32.3]; [t3[i].put(Curtain(w, N1 - 15.45, cols=c, rows=[(z - 15.4) / (N1 - 15.45) for z in rows], cap=(.05, .06), mat="bronze_dark", glass="glass_curtain", depth=.05, use="stair"), u, 15.4) for i, w, c, u in ((1, 2.8, 2, 2.15), (2, 1.13, 1, .62))]
    b.poly([(134.2, 33.6, N1), (134.2, YN, N1), (XE, YN, N1), (XE, 33.6, N1)], wall, tint=tint); joints(t3[5 - 1], us=[2.95], zs=PJ[:4]); joints(t3u[2], us=[1.2, 4.2], zs=PJ[4:]); joints(t3[0], us=[3.55], zs=PJ[:4], z=(19.9, N1)); joints(t3u[0], us=[3.55], zs=PJ[4:]); joints(t3u[1], zs=PJ[4:])
    b.poly([(X3, N0, Y), (XE, N0, Y), (XE, YN, Y), (X3, YN, Y)], "grating", tint=190); b.box(X3, 133.4, YN - .28, YN, Y, 44.2, wall, skip="D", **BOX); b.box(XE - .28, XE, N0, 33.6, Y, 44.2, wall, skip="D", **BOX); rails(b, [(133.4, YN - .05), (XE - .05, YN - .05), (XE - .05, 33.6)], Y)
    catwalk(b, 126.1, X3, 28.2, N0, 42.68, mtint=190); catwalk(b, 126.1, X3, N0, 34.3, 42.68, hang="R", rail=[[(X3, 34.3), (126.1, 34.3), (126.1, 28.2), (X3, 28.2)]], mtint=190); catwalk(b, X3, 135.0, 28.2, N0, 42.68, hang="B", rail=[[(X3, 28.2), (135.0, 28.2), (135.0, N0)]], mtint=190)
    # ------------------------------------------------------------ low part in the corner between wing and tower: a glazed way out behind the shrubs
    nw = S["notch"].w; b_ = next(x for x in nw if x.dir[1] > .9 and x.a[0] > 135); b_.bare = "all"; b_.put(Curtain(6.6, 4.05, cols=5, rows=[.55], cap=(.06, .08), mat="bronze_dark", glass="glass_curtain", depth=.12, use="lobby"), 6.6, 14.9); g.reserve(b_, 3.2, 10, 14, 19.2); lid(b, [(X3, 17.45), (XE, 17.45), (XE, N0), (X3, N0)], 19.55, [0, .4, 0, 0], "roof_gravel_dark", wall, tint=tint, thick=.3)
    # ------------------------------------------------------------ roof: 1.18 m of parapet toward the lawn, .75 m toward the railway
    h, r = upper - 37.2, rear - 37.2; ring = [(-1.25, 0), (T0, 0), (T0, TY), (T1, TY), (T1, 0), (79.16, .06), (79.16, 4.41), (77.09, 4.41), (77.1, 6.22), (96.6, 6.24), (108.4, 6.25), (135.45, 6.27), (135.45, 17.45), (X3, 17.45), (X3, N0), (X3, RN), (73.8, RN), (73.8, RS), (59.0, RS), (6.9, RS), (6.3, RS), (6.3, 24.3), (6.3, 11.4), (-1.25, 11.4)]
    lid(b, ring, 37.2, [h, h, r, h, h, h, h, h, 0, h, 0, 0, 0, r, 0, r, 0, 0, r, 0, 0, r, h, h], "roof_membrane", wall, tint=tint, rtint=0, thick=.4, ctint=150, across=True); b.shadow(*prism_mesh(np.array([(-1.25, 0), (T0, 0), (T0, TY), (T1, TY), (T1, 0), (79.16, .06), (79.16, 6.24), (135.45, 6.27), (135.45, 17.45), (X3, 17.45), (X3, RN), (73.8, RN), (73.8, RS), (6.3, RS), (6.3, 11.4), (-1.25, 11.4)]), lower, rear))
    for v in ((6.3, YS, 60.05, RS), (73.8, YN, X3, RN)): x0, y1, x1, y0 = v; b.poly([(x0, y0 - .3, lower), (x1, y0 - .3, lower), (x1, y1, lower), (x0, y1, lower)], "concrete_cast")
    # ------------------------------------------------------------ penthouses: flush with the wing they are precast with a field of brown louvres, elsewhere light metal siding
    TOP = 41.6; metal = "metal_panel_light"; A = b.walls([(41.5, 6.25), (77.1, 6.25), (96.6, 6.27), (96.6, 16.9), (41.5, 16.9)], TOP, [37.1, upper, 37.1, 37.1, 37.1], metal, name="penthouse A", tint=100); B = b.walls([(108.4, 6.27), (135.45, 6.27), (135.45, 17.45), (X3, 17.45), (108.4, 17.45)], TOP, [upper, rear, rear, 37.1, 37.1], metal, name="penthouse B", tint=100)
    for w_, i, x0, x1 in ((A, 1, 86.6, 95.85), (B, 0, 109.8, 119.0)):
        s = w_[i]; s.zone(-9, 99, wall, tint); u = s.u_of(x0, 0), s.u_of(x1, 0); rc = low(s, sum(u) / 2, x1 - x0, 38.42, 40.5, .3); rc.zone(-9, 99, "bronze_brown", 40)
        with s.on(0, 0) as p: slats(p, u[0] + .02, u[1] - .02, 38.45, 40.48, y=.14, fy=-.03, posts=7, tint=60)
    [B[i].zone(-9, 99, wall, tint) for i in (1, 2)]; joints(A[1], us=[A[1].u_of(81.85, 0)], z=(upper, TOP - .1)); joints(B[0], us=[B[0].u_of(126.3, 0)], z=(upper, TOP - .1)); joints(B[1], us=[8.9], z=(rear, TOP - .1))
    for x, zz in ((A[0], 37.4), (A[2], 38.4), (A[3], 37.4), (A[4], 37.4), (B[3], 37.4), (B[4], 38.4)): joints(x, zs=[38.45, 39.5, 40.55], us=np.arange(6.1, x.L - 3, 6.1), z=(37.3, TOP - .1), mat="metal_taupe", w=.022, far="paint_grey")
    for x, y0 in ((A[2], .33), (B[4], B[4].L - .33)): x.pier(max(0, y0 - .33), min(x.L, y0 + .33), 37.1, TOP, .03, mat=wall, tint=tint, top=False)
    for v in (A, B): lid(b, v.pts, 41.15, TOP - 41.15, "roof_membrane", metal, rtint=0, thick=.25, tint=100, ctint=200, across=True)
    # white covers over the joints of the house, the glass roof over the entrance, the steep stair down from the middle tower, wires between its stacks
    for x, y0, y1, z, w, h_ in ((48.3, 16.95, 27.3, 37.2, .42, .07), (48.9, .45, 6.2, 37.2, .42, .07), (71.5, .45, 6.2, 37.2, .42, .07), (73.6, 16.95, 25.0, 37.2, .75, .36), (69.8, 6.55, 16.6, 41.15, .42, .07)): b.box(x - w / 2, x + w / 2, y0, y1, z - .02, z + h_, "roof_tpo", skip="D", bevel=0)
    X0, X1, Y0, Y1, Z1 = 61.8, 69.3, .45, 2.65, 38.45; b.box(X0, X1, Y0, Y1, 37.15, Z1, "paint_white", skip="D", bevel=0); b.collide_box(X0, X1, Y0, Y1, 37.2, Z1)
    b.quad((X0 + .45, Y0 + .35, Z1 + .03), (X1 - .45, Y0 + .35, Z1 + .03), (X1 - .45, Y1 - .4, Z1 + .03), (X0 + .45, Y1 - .4, Z1 + .03), "glass_dark"); [b.box(x - (.05 if k == 7 else .025), x + (.05 if k == 7 else .025), Y0 + .35, Y1 - .4, Z1 + .02, Z1 + .09, "paint_white", skip="D", bevel=0, lod=MID if k % 2 else FINE) for k, x in enumerate(np.linspace(X0 + .45, X1 - .45, 15))]
    ship_ladder(b, (65.25, 25.1, 42.72), (65.25, 22.7, 37.2), .8)
    b.note("Rollins Research Center: the front, the wing and the panels of the northern tower are measured in photographs, plan and heights of the towers, penthouses and terraces in the laser survey of 2018. Guessed: the windows and the shutters in the lowest storey toward the railway, the glass strip at the corner of the middle tower (seen only as a bright strip from the air), what lies behind the louvres.")


# ------------------------------------------------------------ parts for the other large buildings
def recorded_doors(g, reach=0.0):
    """Doors that stand in the campus (placed.json) and that the table does not name; build.py adds them only to buildings without a function of their own. reach: how far such a door may stand off the wall, where the wall
    was moved to its measured place; it then goes straight into that wall."""
    for r in g.records if g.fixed and reach and not any(e["d"]["kind"] == "main" for e in g.done_doors) else ():  # the main door, whose wall now looks more than 8 degrees elsewhere
        if r["kind"] != "door" or (r["w"] or 0) < 1.7: continue
        p = np.asarray(g.b.local(np.asarray(r["at"], float)), float); c = [(abs(float((p - f.a) @ f.out)), i, f) for i, f in enumerate(g.sides()) if turn(f.head, r["head"]) < 25 and r["w"] / 2 < float((p - f.a) @ f.dir) < f.L + r["w"] / 2]
        if c and min(c)[0] < reach: f = min(c)[2]; q = f.a + f.dir * float(np.clip((p - f.a) @ f.dir, r["w"] / 2 + .7, f.L - r["w"] / 2 - .7)); at = np.asarray(g.b.campus(np.asarray(q, float)), float); r["used"] = True; g.entrance(dict(kind="main", side=f.head, at=at.tolist(), z=r["z"], w=r["w"], cover="none", steps=0, exact=True, record=dict(r, at=at))); break
    for r in g.records if g.fixed else ():
        if r.get("used"): continue
        w = g.wall_of(r)
        if not w and reach:
            p = np.asarray(g.b.local(np.asarray(r["at"], float)), float); c = [(abs(float((p - f.a) @ f.out)), i, f) for i, f in enumerate(g.sides()) if turn(f.head, r["head"]) < 20 and .7 < float((p - f.a) @ f.dir) < f.L - .7]
            if c and min(c)[0] < reach: f = min(c)[2]; q = f.a + f.dir * float((p - f.a) @ f.dir); r["used"] = True; g.entrance(dict(kind="exit", side=f.head, at=(np.asarray(g.b.origin, float) + np.asarray(q, float) @ g.b.R).tolist(), z=r["z"], w=r["w"], exact=True, record=dict(r, at=np.asarray(g.b.origin, float) + np.asarray(q, float) @ g.b.R))); continue
        if w: r["used"] = True; g.entrance(dict(kind=("garage" if (r["w"] or 0) > 2.6 else "service") if r["kind"] == "exit" else "exit", side=w[0].head, at=r["at"].tolist(), z=r["z"], w=r["w"], exact=True, record=r))


def ribbon(f, u0, u1, z, h, *, n=1, pier=.5, step=2.3, rows=1, depth=.3, mat="bronze_dark", glass="glass_window", use="office", g=None, seen=True):
    """Band of windows between u0 and u1, in n fields with piers between them."""
    w = (u1 - u0 - pier * (n - 1)) / n
    for k in range(n):
        u = u0 + w / 2 + k * (w + pier)
        if g and (not g.free(f, u - w / 2, u + w / 2, z, z + h, .05) or seen and not g.open(f, u - w / 2, u + w / 2, z)): continue
        f.put(Band(w, h, cols=max(1, round(w / step)), rows=rows, mat=mat, glass=glass, depth=depth, sill=dict(h=.06, out=.03, ext=0, mat=mat)), u, z, use=use, floor=z - .9); g and g.reserve(f, u - w / 2, u + w / 2, z, z + h)


def below(b, ring, holes, z, mat, tint=None, lod=ALL):
    """Level underside (soffit) of a roof at height z: the plan ring without the holes, seen from below."""
    for o, i in rings_of(shapely.geometry.Polygon(ring, holes).buffer(0)): b.poly(np.c_[o[::-1], np.full(len(o), z)], mat, holes=[np.c_[q[::-1], np.full(len(q), z)] for q in i], tint=tint, lod=lod)


def edge(b, ring, z0, z1, mat, tint=None, sides=None, lod=ALL):
    """Upright face along the edges of a plan ring (its inside on the left): fascia of a roof, wall of a kerb."""
    for k, (a, c) in enumerate(zip(ring, list(ring[1:]) + [ring[0]])):
        if sides is None or k in sides: b.quad((*a, z0), (*c, z0), (*c, z1), (*a, z1), mat, tint=tint, lod=lod)


@special("way/98280771")
def clinic_1525(g):
    """1525 Clifton Road: five storeys in bands of cream stucco and dark ribbon windows, in the middle of the front a tall field of glass with crimson mullions between two piers, below it an arch over the entrance, all under
    one wide hipped roof of clay tile. The lower wing has tile slopes on three sides round a sunken roof for the machines. Roof planes from the lidar of 2018, the front from a small photograph of the campus map
    (floors at 27.4, 31.6, 35.8, 40.0 and 44.2 agree with both); the other sides carry its rule on. The outline of the map lies 1.3 m too far east: the lowest storey stands on it, the storeys above stand under their roof."""
    b, q = g.b, g.sp; b.thrift = "far"; recorded_doors(g); g.roofs = lambda: None; B, W, Y = g.shell("base"), g.shell("wing"), g.shell("yard"); wall, wt = q["wall"][0]["mat"], q["wall"][0]["tint"]; TILE, TT, DARK, RED, EAVE = "roof_tile_pale", 122, "bronze_dark", "paint_red", "stucco_white"
    ROWS = [(32.4, 2.4), (36.9, 2.05), (41.1, 2.05)]; bf = next(f for f in B.w if turn(f.head, 226) < 8 and f.L > 15); be = next(f for f in B.w if turn(f.head, 136) < 8 and f.L > 30)
    for f in B.w: f.bare = "all" if f is not be else False
    for f in Y.w: f.bare = "all"
    bf.z1 = 26.9; b.quad((46.2, 2.23, 26.5), (47.62, 2.23, 26.5), (47.62, 2.23, 31.6), (46.2, 2.23, 31.6), wall, tint=wt)
    foot = float(min(f.gr.min() for f in B.w)) - .6; ring = [(23.0, 2.15), (46.2, 2.15), (46.2, 49.2), (22.3, 49.2), (22.3, 9.9), (23.0, 9.9)]; M = b.walls(ring, 50.7, [foot, 31.5, 31.5, 31.5, 31.5, foot], wall, tint=wt, name="main"); b.shadow(*prism_mesh(np.array(ring), 25.0, 50.5)); F, E, N, WE, _, C = [M[k] for k in range(6)]
    # ------------------------------------------------------------ front: bands at the corners, piers, the field of glass, the arch
    for a, c in ((.35, 3.35), (19.85, 22.85)):
        for z, h in ROWS: ribbon(F, a, c, z, h, step=1.5, depth=.4)
        F.put(Band(c - a, 4.6, cols=2, rows=[.53], mat=DARK, depth=.95), (a + c) / 2, 45.65, use="office", floor=44.2)
    um = 11.6; gw, z0, z1 = 11.0, 34.7, 50.35; L = [36.6, 39.4, 41.0, 44.1, 45.5, 48.2]; F.put(Curtain(gw, z1 - z0, cols=10, rows=[(z - z0) / (z1 - z0) for z in L], mat=DARK, glass="glass_curtain", depth=.45), um, z0, use="office", floor=35.8)
    with F.on(um, 0) as p:
        for a, c in ((z0, 36.6), (39.4, 41.0), (44.1, 45.5), (48.2, z1)): p.quad((-gw / 2, .40, a), (gw / 2, .40, a), (gw / 2, .40, c), (-gw / 2, .40, c), "glass_dark", lod=MID)
        for x in (-3.3, -1.1, 1.1, 3.3): p.box(x - .09, x + .09, .06, .44, z0, z1, RED, skip="BTD", bevel=0)
        p.box(-gw / 2, gw / 2, .02, .4, 39.82, 39.98, "paint_white", skip="BLR", bevel=0)
        for a, c in ((-11.6, -5.55), (5.55, 11.6)): p.box(a, c, -.14, 0, 31.72, 31.95, wall, skip="B", tint=wt, bevel=.03)
        p.box(-11.6, 11.6, -.12, 0, 27.1, 27.3, wall, skip="B", tint=wt, bevel=.03)
    aw, zs, zt, zb, dp = 10.6, 30.5, 33.75, 27.3, .7; arc = lambda t, o=0.0: ((aw / 2 - o) * np.cos(t), zs - zb + (zt - zs - o) * np.sin(t))
    def arch(p):
        T = np.linspace(0, np.pi, 25); head = [arc(t) for t in T]; p.poly([(-aw / 2, dp - .06, 0), (aw / 2, dp - .06, 0)] + [(x, dp - .06, z) for x, z in head], "glass_curtain")
        for t0, t1 in zip(T[:-1], T[1:]): a, c, d, e = arc(t0), arc(t1), arc(t1, .22), arc(t0, .22); p.poly([(x, dp - .16, z) for x, z in (a, c, d, e)], RED, lod=MID); p.poly([(x, y, z) for (x, z), y in ((e, dp - .16), (d, dp - .16), (d, dp - .06), (e, dp - .06))], RED, lod=FINE)
        for x in (-3.9, -2.5, -1.25, 0, 1.25, 2.5, 3.9): top = zs - zb + (zt - zs) * np.sqrt(1 - (x / (aw / 2)) ** 2) - .05; w = .06 if x else .045; p.box(x - w, x + w, dp - .2, dp - .06, 0, top, RED, skip="BTD", bevel=0, lod=MID)
        p.box(-aw / 2, aw / 2, dp - .24, dp - .06, 2.75, 3.05, RED, skip="BLR", bevel=0); [p.box(-aw / 2, aw / 2, dp - .15, dp - .06, z, z + .07, RED, skip="BLR", bevel=0, lod=FINE) for z in (0, 4.35)]
    F.put(Opening(aw, zt - zb, shape="ellipse", rise=zt - zs, depth=dp, extra=arch), um, zb, use="lobby", floor=zb)
    # ------------------------------------------------------------ the other sides of the main block
    for z, h in ROWS + [(45.9, 2.3)]: ribbon(E, .5, 38.2, z, h, n=5, pier=1.0); ribbon(C, .5, 7.2, z, h, step=1.7)
    ribbon(E, 39.4, 46.6, 45.9, 2.3); ribbon(N, .6, 23.3, 45.9, 2.3, n=3, pier=1.0); ribbon(WE, 2.4, 38.7, 46.75, 1.9, n=5, pier=1.0)
    K = b.walls([(46.2, 40.8), (47.62, 40.8), (47.62, 49.27), (46.2, 49.27)], 45.5, 31.5, wall, tint=wt, name="terrace"); lid(b, K.pts, 44.2, [1.3, 1.3, 1.3, 0], "roof_membrane", wall, thick=.25, tint=wt, cap="stucco_white", skirt=wall, stint=wt); [ribbon(K[1], .5, 7.97, z, h) for z, h in ROWS]
    b.box(46.15, 47.74, 2.11, 40.8, 31.45, 31.72, wall, top="roof_membrane", skip="LBD", tint=wt, bevel=.03)
    # ------------------------------------------------------------ the wing and its sunken roof
    wf, ww, wr = [next(f for f in W.w if turn(f.head, h) < 8 and f.L > m) for h, m in ((226, 18), (316, 15), (46, 8))]; SP = [(34.5, 36.75), (38.75, 40.95), (42.95, 43.62)]
    for f, a, c, n in ((wf, .5, 17.3, 2), (ww, .5, ww.L - .5, 3), (wr, .5, wr.L - .5, 1)):
        for z, h in ((32.4, 2.0), (36.85, 1.8), (41.05, 1.8)): ribbon(f, a, c, z, h, n=n, pier=.6)
        with f.on(0, 0) as p:
            for z0, z1 in SP: p.box(a - .1, c + .1, -.32, 0, z0, z1, wall, skip="B", tint=wt, bevel=.02)
    wf.put(Curtain(3.7, 11.6, cols=3, rows=[.2, .37, .56, .74, .93], mat=DARK, glass="glass_curtain", depth=.7), 20.05, 31.9, use="office", floor=31.6); g.reserve(wf, 18.0, 22.0, 31.6, 44)
    yw = next(f for f in Y.w if turn(f.head, 316) < 8 and f.L > 15); yn = next(f for f in Y.w if turn(f.head, 46) < 8 and f.L > 8)
    for f in (yw, yn): f.z1 = 46.4
    for z, h in ROWS: ribbon(yw, .8, 15.9, z, h, n=2, pier=.8)
    lid(b, [(6.9, 16.45), (22.3, 16.45), (22.3, 47.7), (11.5, 47.7), (11.5, 23.8), (6.9, 23.8)], 44.6, [0, 0, 1.8, 1.8, 0, 0], "roof_gravel", wall, thick=[.3, .3, .95, 1.05, .3, .3], tint=wt, rtint=70, cap=TILE, ctint=TT, skirt="roof_membrane", stint=60, drop=.14, lip=.07)
    for a, c in (((22.3, 16.45), (6.9, 16.45)), ((6.9, 16.45), (6.9, 23.8)), ((6.9, 23.8), (11.45, 23.8))): b.quad((*a, 44.5), (*c, 44.5), (*c, 46.52), (*a, 46.52), "roof_membrane", tint=60)
    # ------------------------------------------------------------ roofs
    R = [(20.2, .25), (47.65, .25), (47.65, 50.55), (20.2, 50.55)]; b.roof(R, z=50.82, stages=[stage(pitch=18.6)], pitches={0: 20.6, 2: 21.3}, mat=TILE, tint=TT, name="main"); below(b, R, [ring], 50.62, EAVE, 118); edge(b, R, 50.6, 50.84, DARK)
    U = [(-1.7, 7.85), (22.95, 7.85), (22.95, 16.45), (6.9, 16.45), (6.9, 23.8), (11.4, 23.8), (11.4, 32.35), (-1.7, 32.35)]; b.roof(U, z=43.78, stages=[stage(pitch=18.25)], gables=(1, 2, 3, 4, 5), mat=TILE, tint=TT, name="wing"); inner = [(.24, 9.77), (22.3, 9.77), (22.3, 16.4), (6.9, 16.4), (6.9, 23.85), (11.4, 23.85), (11.4, 30.45), (.24, 30.45)]
    below(b, [(-1.7, 7.85), (22.95, 7.85), (22.95, 9.77), (.24, 9.77), (.24, 30.45), (11.4, 30.45), (11.4, 32.35), (-1.7, 32.35)], [], 43.6, EAVE, 118); edge(b, U, 43.58, 43.8, DARK, sides=(0, 6, 7)); b.poly([(11.4, 30.45, 43.58), (11.4, 32.35, 43.58), (11.4, 32.35, 43.8), (11.4, 23.8, 46.55), (11.4, 23.8, 43.58)], wall, tint=wt)
    q["window"] = dict(q["window"]) if q["window"] else None
    b.note("The front follows a photograph; the ribbons of the sides and of the rear, and what stands between them, carry its rule on and are a guess. The terraces before the entrance (top at 27.3 and 24.9 m) belong to the ground and are not built.")


def boxed(f, u, z, w, h, *, cols=3, rim=.15, out=.18, mat="stucco_white", tint=None, frame="bronze_dark", use="office", floor=None):
    """Window in a projecting frame: ledge under it, hood over it, cheeks at its sides."""
    f.put(Curtain(w, h, cols=cols, rows=1, mat=frame, depth=.12), u, z, use=use, floor=z - .9 if floor is None else floor)
    with f.on(u, z) as p: p.frame(-w / 2 - rim, w / 2 + rim, -rim, h + rim, rim, -out, 0, mat, lod=MID, outer=0.0)


def undercroft(f, u, z, w, h, *, depth=2.6, wall="concrete_formed", tint=60):
    """Opening of an open parking storey: dark, with a back wall in the shade."""
    f.put(Opening(w, h, depth=depth, reveal=wall, extra=lambda p: p.quad((-w / 2, depth - .02, 0), (w / 2, depth - .02, 0), (w / 2, depth - .02, h), (-w / 2, depth - .02, h), "shadow_void")), u, z)


@special("way/98284098")
def clifton_1547(g):
    """1547 Clifton Road: two white office storeys between slim piers over an open parking storey. The lidar of 2018 has hit every window ledge of the west and of the north side: ledges at 35.6 and 39.45, hoods at 37.4 and
    41.2, windows 4.1 m wide every 7.55 m, the lower edge of the body at 33.9; the south side after the slanting aerial photographs of 2023 and 2025, the east side is a guess after the west side. The body stands 1.2 m
    farther west than the outline of the map; the storey below stands on the outline."""
    b, q = g.b, g.sp; b.thrift = "far"; recorded_doors(g); g.roofs = lambda: None; q["window"] = None; B = g.shell("base"); WH, wt, Z0, Z1 = "stucco_white", 165, 33.7, 43.0
    ring = [(-1.15, -.2), (18.2, -.2), (18.2, 31.65), (11.9, 31.65), (10.15, 33.5), (8.4, 31.65), (-1.15, 31.65)]; M = b.walls(ring, Z1, Z0, WH, tint=wt, name="body"); b.shadow(*prism_mesh(np.array(ring), Z0, Z1 - .1)); below(b, ring, [[tuple(v) for v in B.wall]], Z0, "concrete_smooth", 90)
    for o, i in rings_of(Polygon([tuple(v) for v in B.wall]).difference(Polygon(ring).buffer(-.02, join_style=2))): b.poly(np.c_[o, np.full(len(o), Z0 - .004)], "concrete_smooth", holes=[np.c_[h, np.full(len(h), Z0 - .004)] for h in i], tint=100)          # top of the storey below where it sticks out
    ends = {0: ([3.9, 9.75, 15.4], [6.8, 12.55]), 1: ([4.7, 12.2, 19.75, 27.35], [8.4, 15.95, 23.5]), 2: ([4.0], []), 3: ([1.27], []), 4: ([1.27], []), 5: ([5.55], [2.2]), 6: ([4.5, 12.1, 19.65, 27.15], [8.35, 15.9, 23.45])}
    for k, (win, pier) in ends.items():
        f = M[k]; w = min(4.1, f.L - .9)
        for u in win: [boxed(f, u, z, w, 1.62, cols=max(1, round(w / 1.05)), tint=wt) for z in (35.68, 39.52)]
        low = {1: B.w, 6: B.w}.get(k)
        with f.on(0, 0) as p:
            if k not in (3, 4): p.box(-.0, f.L, -.12, 0, Z0 - .02, 34.0, WH, skip="B", tint=wt, bevel=.02, lod=MID)
            for u in pier:
                zg = Z0 if k in (0, 5) else float(b.ground(*f.point(u, .3))) - .4; p.box(u - .26, u + .26, -.42, 0 if zg == Z0 else .5, zg, 42.62, WH, skip="D" if zg == Z0 else "DB", tint=wt, bevel=.02, collide=zg < Z0); p.box(u - .3, u + .3, -.1, .3, Z1 - .02, Z1 + .05, "metal_taupe", skip="D", bevel=0, lod=MID)
    for x, y in ((-1.15, -.2), (18.2, -.2), (18.2, 31.65), (-1.15, 31.65)):  # corner piers stand on the ground
        sx, sy = (1 if x < 9 else -1), (1 if y < 9 else -1); a, c = sorted((x - .3 * sx, x + .42 * sx)); d, e = sorted((y - .3 * sy, y + .42 * sy)); b.box(a, c, d, e, float(b.ground(x, y)) - .4, 42.62, WH, skip="D", tint=wt, bevel=.02, collide=True)
    lid(b, ring, 42.5, Z1 - 42.5, "roof_tpo", WH, thick=.36, tint=wt, rtint=150, cap="roof_tpo", ctint=190, skirt="roof_tpo", stint=140, across=False)
    # ------------------------------------------------------------ the storey below: dark openings of the parking deck, glass beside the entrance
    for f in B.w:
        side = min((226, 135, 315, 45), key=lambda h: turn(f.head, h))
        if f.L < 6: continue
        for u, w in {226: [(3.2, 4.0), (12.6, 5.0)], 135: [(4.2, 5.8), (11.8, 6.0), (19.4, 6.0), (27.0, 5.6)], 315: [(5.4, 4.4), (12.4, 6.0), (20.0, 5.6)], 45: [(2.2, 3.6)]}[side]:
            if f.L < 12 and side == 45: u, w = 6.4, 3.2
            if u + w / 2 > f.L - .2: continue
            gr = float(f.gr[g.over(f, u - w / 2, u + w / 2)].max()); z = max(gr + .95, 28.2)
            if side == 226: f.put(Curtain(w, 2.3, cols=max(2, round(w / 1.4)), rows=1, mat="bronze_dark", glass="glass_dark", depth=.15), u, gr + .5, use="lobby", floor=gr); g.reserve(f, u - w / 2, u + w / 2, gr, gr + 3); z = 31.1
            if 33.15 - z > 1.2 and g.free(f, u - w / 2, u + w / 2, z, 33.15, .1): undercroft(f, u, z, w, 33.15 - z); g.reserve(f, u - w / 2, u + w / 2, z, 33.2)
    # ------------------------------------------------------------ head of the stair with its small tile roof
    H = b.walls([(6.55, 4.25), (10.85, 4.25), (10.85, 8.6), (6.55, 8.6)], 45.2, 42.45, WH, tint=wt, name="stair"); R = [(6.2, 3.92), (11.2, 3.92), (11.2, 8.92), (6.2, 8.92)]; b.roof(R, z=45.27, stages=[stage(pitch=28)], mat="roof_tile_pale", tint=118, name="stair"); below(b, R, [H.pts], 45.12, WH, wt); edge(b, R, 45.1, 45.28, "bronze_dark")
    b.note("The east side and the open storey below the offices follow the west side and what the laser saw under the edge of the house; doors and ground storey stand on the outline of the map.")


def dress(g, run):
    """Give the walls of a run drawn by hand what the walls of the table have: direction (head), ground along the foot (gr), room taken by openings (res)."""
    for f in run:
        n = max(2, int(f.L / .2) + 1); f.us = np.linspace(0, f.L, n); f.res = []; f.cover = np.full(n, -1e9); P = f.a + f.dir * f.us[:, None]; f.gr = np.max([g.b.ground(*(P + f.out * d).T) for d in (.15, .45, .8)], 0); v = g.b.R.T @ f.out; f.head = float(np.degrees(np.arctan2(v[0], v[1])) % 360)
    return run


def terrace(b, outer, blocks, z, up, roof, wall, *, cut=(), **kw):
    """Flat roof at height z over the plan `outer` as far as no higher block stands on it; the parapet (up) runs only along the outer edges. cut: rings of openings in the roof."""
    G = Polygon(outer).buffer(0); rim = G.exterior; rest = G.difference(shapely.union_all([Polygon(r).buffer(.004, join_style=2) for r in blocks])) if blocks else G
    if cut: rest = rest.difference(shapely.union_all([Polygon(r) for r in cut]))
    for o, i in rings_of(rest.simplify(.01)): lid(b, o, z, [up if rim.distance(shapely.Point(*((a + c) / 2))) < .02 else 0.0 for a, c in zip(o, np.roll(o, -1, 0))], roof, wall, holes=i, **kw)


def block(b, ring, z0, z, up, roof, wall, *, tint=None, name=None, blocks=(), shadow=True, **kw):
    """Part of a building that rises above a roof: walls from z0 to its parapet, flat roof at z. Returns the run of its walls."""
    run = b.walls([tuple(map(float, q)) for q in ring], z + up, z0, wall, tint=tint, name=name); terrace(b, run.pts, blocks, z, up, roof, wall, tint=tint, **kw)
    return run


@special("way/51282222")
def rehab_center(g):
    """Center for Rehabilitation Medicine: cream concrete. The lidar of 2018 has a roof at 34.4 m over the whole plan and on it a second block with a roof at 39.0 m in the shape of a Z, a closed tower at the west end and between
    them an open yard for the cooling tower behind screen walls. North and east side are measured in the slanting aerial photographs of 2024 (three cameras, taken flat on the planes of the walls): ribbons of windows 1.5 m high with
    their heads at 20.35, 24.45, 28.55 and 32.65 m in bays of 7 m, a deep porch at the north-west corner under a beam, the north-east corner drawn back by 3.7 m under a blank upper wall, two open loggias at the top, a terrace with
    parasols. West end after the small photograph of the campus map. The south side carries the ribbons on."""
    b, q = g.b, g.sp; b.thrift = "far"; g.roofs = lambda: None; q["window"] = None; B = g.shell("base"); wall, wt = q["wall"][0]["mat"], q["wall"][0]["tint"]; ROOF, RT = "roof_gravel_dark", 165; X0, X1, X2, Y1, YN = 17.48, 55.82, 62.56, 25.54, 25.97; recorded_doors(g)
    t = np.radians(np.linspace(180, 360, 13)); bow = [(52.0 + 2.4 * np.cos(a), 7.2 + 2.4 * np.sin(a)) for a in t]; H = [(X0, 0), (40.4, 0), (40.4, 13.9), (49.6, 13.9)] + bow + [(54.4, 10.72), (X1, 10.72), (X1, YN), (31.85, YN), (31.85, Y1), (31.4, Y1), (31.4, 17.1), (X0, 17.1)]; T = [(-.56, 8.0), (3.0, 8.0), (3.0, 17.1), (-.56, 17.1)]
    kw = dict(thick=.32, tint=wt, rtint=RT, cap="concrete_smooth", ctint=None if wt is None else int(wt) - 20, skirt=ROOF, stint=RT, lip=.03, drop=.06); PLAN = [(-.56, 5.56), (X0, 5.56), (X0, 0), (X2, 0), (X2, 10.72), (X1, 10.72), (X1, YN), (31.85, YN), (31.85, Y1), (-.56, Y1)]
    terrace(b, PLAN, [H, T], 34.4, .16, ROOF, wall, **kw); U = block(b, H, 34.4, 39.0, .14, ROOF, wall, name="upper", **kw); W = block(b, T, 34.4, 39.05, .12, ROOF, wall, name="tower", **kw); b.shadow(*prism_mesh(np.array(H), 34.0, 39.0)); b.shadow(*prism_mesh(np.array(T), 34.0, 39.0))
    PR, NE, ZP, ZN = [(4.2, 21.65), (18.3, 21.65), (18.3, Y1), (4.2, Y1)], [(47.6, 22.2), (X1, 22.2), (X1, YN), (47.6, YN)], 27.2, 29.2; beam, over = [dress(g, b.walls(r, 34.56, z, wall, tint=wt, name=n)) for r, z, n in ((PR, ZP, "porch"), (NE, ZN, "corner"))]
    for r, z in ((PR, ZP), (NE, ZN)): below(b, r, [], z, wall, wt); b.shadow(*prism_mesh(np.array(r), z, 34.4))
    for x0, x1, y0, y1, z0, z1 in ((3.0, X0, 5.56, 5.9, 34.35, 38.85), (-.56, -.22, 5.56, 8.0, 34.35, 38.85), (3.0, X0, 12.85, 13.25, 37.7, 38.95), (-.22, 3.0, 5.56, 5.9, 34.35, 38.85)): b.box(x0, x1, y0, y1, z0, z1, wall, skip="D" if z0 < 35 else "LR", top="concrete_smooth", tint=wt, bevel=0)
    # ------------------------------------------------------------ walls: joints at the storeys, ribbons with sills and hoods of concrete
    LINES = [18.5, 22.6, 26.7, 30.8]; ROWS = [18.85, 22.95, 27.05]; TOP = 31.15
    def rows(f, u0, u1, zs, n=1, h=1.5, gap=.25):
        for z in zs:
            w = (u1 - u0 - gap * (n - 1)) / n
            for k in range(n):
                a = u0 + k * (w + gap)
                if not g.free(f, a, a + w, z, z + h, .1) or not g.open(f, a, a + w, z - .4) or float(f.gr[g.over(f, a, a + w)].max()) > z - .6: continue
                f.put(Band(w, h, cols=max(2, round(w / 1.4)), rows=1, mat="bronze_dark", glass="glass_dark", depth=.34), a + w / 2, z, use="office", floor=z - 1); g.reserve(f, a, a + w, z, z + h)
            with f.on(0, z) as p: p.box(u0 - .1, u1 + .1, -.16, 0, -.2, 0, wall, skip="B", tint=wt, bevel=.02, lod=MID); p.box(u0 - .1, u1 + .1, -.1, 0, h, h + .16, wall, skip="B", tint=wt, bevel=.02, lod=MID)
    for f in [*B.w, beam[2], over[1], over[2]]:
        f.bare = False
        if f.L < 1: continue
        joints(f, zs=[z for z in LINES if z > max(float(f.gr.max()) + 1.5, f.z0 + .2)], mat="metal_taupe", w=.05, far="metal_taupe_light")
    side = lambda h: [f for f in B.w if turn(f.head, h) < 8]; mid = lambda f: f.point(f.L / 2); uu = lambda f, x: abs(x - f.a[0]); west = max(side(270), key=lambda f: f.L); south = [f for f in side(180) if f.L > 10]; east = next(f for f in side(90) if mid(f)[0] > 60)
    N1, N2, back, near = [next(f for f in side(360) if abs(mid(f)[0] - x) < 5 and abs(mid(f)[1] - y) < .5) for x, y in ((39.7, YN), (25, Y1), (11, 21.65), (51.7, 22.2))]
    for f, x1, x0, n in ((N1, 46.6, 32.1, 2), (N2, 31.7, 18.6, 2)):
        rows(f, uu(f, x1), uu(f, x0), ROWS + ([TOP] if n and f is N2 else []), n)
        for a, c in ((46.5, 40.4), (39.6, 34.0)) if f is N1 else ((31.0, 26.6), (25.6, 19.4)): f.put(Curtain(a - c, 3.1, cols=max(3, round((a - c) / 1.5)), rows=[.72], mat="bronze_dark", glass="glass_dark", depth=.55), uu(f, (a + c) / 2), 14.0, use="office", floor=13.8); g.reserve(f, uu(f, a), uu(f, c), 13.8, 17.2)
    for f in (beam[0], beam[1], beam[3], over[0], over[3], back, near, *[f for f in B.w if turn(f.head, 90) < 8 and abs(mid(f)[0] - 4.2) < .3 or turn(f.head, 270) < 8 and abs(mid(f)[0] - 18.3) < .3 or turn(f.head, 90) < 8 and abs(mid(f)[0] - 47.6) < .3]): f.z1 = 34.2       # sides inside the house end below its roof
    rows(beam[2], uu(beam[2], 18.2), uu(beam[2], 4.5), [TOP], 2)
    with beam[2].on(0, 0) as p: p.quad((.2, -.006, 29.42), (beam[2].L - .3, -.006, 29.42), (beam[2].L - .3, -.006, 29.68), (.2, -.006, 29.68), "metal_taupe", tint=40, lod=MID)
    rows(near, .5, near.L - .35, [14.75] + ROWS); rows(back, .6, back.L - .6, [22.95], 2)
    back.put(Curtain(7.6, 3.2, cols=6, rows=[.7], mat="bronze_dark", glass="glass_dark", depth=.3), back.L / 2 - 1.0, 13.78, use="lobby", floor=13.72); back.put(Curtain(3.0, 3.2, cols=2, rows=[.7], mat="bronze_dark", glass="glass_dark", depth=.3), back.L - 2.4, 13.78, use="lobby", floor=13.72)
    for f in side(270):
        if abs(mid(f)[0] - 18.3) < .2: rows(f, .7, f.L - .7, ROWS)
    b.box(4.2, 18.3, 21.6, 25.75, 13.3, 13.76, "concrete_smooth", skip="LRBD", tint=70, bevel=0)
    for y0, y1 in ((22.2, 24.1), (24.1, YN)):                                                                                                  # paved slope below the overhang
        for x0, x1 in ((47.6, 50.4), (50.4, 53.1), (53.1, X1)): b.quad(*[(x, y, float(b.ground(x, y)) + .05) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], "concrete_smooth", tint=60)
    for f in south: rows(f, 1.4, f.L - 1.4, ([19.2] if f.L < 20 else ROWS[:1]) + ROWS[1:] + [TOP], 1 if f.L < 20 else 6)
    for z in (17.35, 21.45, 25.55, 29.65): east.put(Band(1.7, 1.3, cols=2, rows=1, mat="bronze_dark", depth=.3), 9.45, z, use="office", floor=z - 1)
    for f in dress(g, U):                                                                                                                      # the loggias under the edge of the upper roof
        if turn(f.head, 360) < 5 and mid(f)[1] > 25 and f.L > 20:
            for x0, x1 in ((34.0, 40.5), (41.7, 48.2)):
                k = f.recess(Void(x1 - x0, 3.1, depth=1.5, passage=False), uu(f, (x0 + x1) / 2), 35.0); k.put(Band(k.L - .5, 1.5, cols=5, rows=1, mat="paint_white", depth=.1), k.L / 2, 36.3, use="office", floor=35.2)
                with k.on(0, 0) as p: p.quad((.05, -.004, 35.03), (k.L - .05, -.004, 35.03), (k.L - .05, -.004, 36.28), (.05, -.004, 36.28), "stucco_bright", tint=150)
        elif turn(f.head, 180) < 5 and mid(f)[1] < 1: rows(f, 1.4, f.L - 1.4, [35.4], 3)
        elif turn(f.head, 90) < 5 and 40 < mid(f)[0] < 41: rows(f, 1.4, 11.5, [35.4], 1)
        elif turn(f.head, 360) < 5 and mid(f)[1] < 18 and f.L > 5:
            with f.on(f.L / 2, 34.4) as p: slats(p, -3.2, 3.2, .9, 3.6, mat="louver", tint=80)
    with west.on(0, 0) as p:                                                 # u = 25.54 - y: relief of dark metal, panel and window at the foot
        for k, (du, w, h) in enumerate(((0, .5, .9), (.25, .55, 1.0), (-.2, .5, .8), (.1, .6, 1.1), (.3, .45, .8), (-.1, .55, 1.0), (.15, .4, .9), (0, .3, .8))): z = 28.0 - k * .98; p.box(4.1 + du - w / 2, 4.1 + du + w / 2, -.2 - .08 * (k % 3), -.05, z - h, z, "bronze_dark", bevel=.02); p.box(4.02, 4.18, -.08, 0, z - h, z + .1, "bronze_dark", skip="BTD", bevel=0, lod=FINE)
        p.frame(6.1, 8.3, 14.4, 20.3, .12, -.05, 0, wall, lod=MID, outer=0.0); slats(p, 6.25, 8.15, 16.5, 20.15, mat="metal_taupe_light", tint=128)
    west.put(Band(1.9, 1.7, cols=1, rows=1, mat="bronze_dark", depth=.15), 7.2, 14.6, use="office", floor=13.7); g.reserve(west, 6.0, 8.4, 14.0, 20.5)
    with W[3].on(0, 0) as p: [p.quad((0, -.004, z - .03), (W[3].L, -.004, z - .03), (W[3].L, -.004, z + .03), (0, -.004, z + .03), "metal_taupe_light", lod=MID) for z in (34.55,)]
    # ------------------------------------------------------------ the terrace with its parasols north of the house, laid out in the lidar at 13.8 m
    D = [(34.2, YN), (47.4, YN), (47.4, 32.9), (38.4, 32.9), (35.2, 30.6), (34.2, 28.6)]; foot = [min(float(b.ground(*v)), 13.6) - .5 for v in D]; b.poly([(x, y, 13.78) for x, y in D], "concrete_smooth", tint=96)
    for k in range(1, 5): (xa, ya), (xc, yc) = D[k], D[k + 1]; b.quad((xa, ya, foot[k]), (xc, yc, foot[k + 1]), (xc, yc, 13.78), (xa, ya, 13.78), wall, tint=wt)
    rails(b, [(47.3, YN + .1), (47.3, 32.8), (38.45, 32.8), (35.3, 30.55), (34.35, 28.6)], 13.78)
    for x, y in ((39.0, 31.4), (41.2, 31.4), (43.4, 31.4), (45.5, 31.4), (38.6, 28.8), (41.7, 28.8), (45.1, 28.8)):
        rim = [(x + 1.25 * np.cos(a), y + 1.25 * np.sin(a)) for a in np.radians(np.arange(22.5, 384, 45))]; [b.poly([(*rim[k], 15.95), (*rim[k + 1], 15.95), (x, y, 16.5)], "stucco_bright", lod=MID) for k in range(8)]; [b.poly([(*rim[k + 1], 15.95), (*rim[k], 15.95), (x, y, 16.46)], "stucco_grey", lod=FINE) for k in range(8)]; b.box(x - .03, x + .03, y - .03, y + .03, 13.78, 16.4, "aluminium", skip="TD", bevel=0, lod=FINE); b.box(x - .4, x + .4, y - .4, y + .4, 14.48, 14.52, "metal_panel_dark", bevel=0, lod=FINE)
    b.foot_ok = True; b.note("North and east side, porch, drawn-back corner, loggias and terrace after the slanting aerial photographs of 2024, west end after a small photograph; the south side is a guess in the same manner, as is the glass at the back of the porch. Roof heights, tower, yard and screen walls from the lidar.")


# ------------------------------------------------------------ plants, laboratories and sheds: brick and metal
def louvre(f, u, z, w, h, *, mat="louver", tint=None, posts=None, far=None):
    """Field of storm louvres on a wall."""
    with f.on(u, z) as p: slats(p, -w / 2, w / 2, 0, h, mat=mat, tint=tint, posts=max(0, round(w / 1.6) - 1) if posts is None else posts, far=far)


def steel(f, u, z, w, h, *, cols=1, rows=4, tilt=(), mat="paint_white", glass="glass_dark"):
    """Old steel window flush with a wall of a works, drawn on the wall and not cut into it; panes named in tilt stand open."""
    with f.on(u, z) as p:
        p.frame(-w / 2, w / 2, 0, h, .07, -.07, 0, mat, lod=MID); p.quad((-w / 2, -.04, 0), (w / 2, -.04, 0), (w / 2, -.04, h), (-w / 2, -.04, h), glass); p.box(-w / 2 - .06, w / 2 + .06, -.13, 0, -.09, 0, mat, skip="B", bevel=0, lod=FINE)
        for k in range(1, rows): p.box(-w / 2 + .07, w / 2 - .07, -.075, -.04, h * k / rows - .03, h * k / rows + .03, mat, skip="BLR", bevel=0, lod=MID)
        for k in range(1, cols): p.box(w * (k / cols - .5) - .03, w * (k / cols - .5) + .03, -.07, -.04, .07, h - .07, mat, skip="BTD", bevel=0, lod=MID)
        for k in tilt: a, c = h * k / rows + .05, h * (k + 1) / rows - .05; v = [(-w / 2 + .05, -.42, a), (w / 2 - .05, -.42, a), (w / 2 - .05, -.08, c), (-w / 2 + .05, -.08, c)]; p.quad(*v, "metal_panel_light", tint=100, lod=MID); p.quad(*v[::-1], "metal_panel_light", tint=60, lod=FINE)


def steel_door(f, u, z, w=1.05, h=2.15, *, mat="metal_panel_light", tint=120, out=.1):
    """Leaf of a service door in the wall of a works: a picture, nobody goes through it."""
    with f.on(u, z) as p: p.frame(-w / 2 - .08, w / 2 + .08, 0, h + .08, (.08, .08, 0, .08), -.14, 0, "metal_taupe_light", lod=FINE); p.quad((-w / 2, -out, 0), (w / 2, -out, 0), (w / 2, -out, h), (-w / 2, -out, h), mat, tint=tint, lod=MID); p.box(w / 2 - .16, w / 2 - .08, -.17, -out, .98, 1.06, "bronze_dark", skip="B", bevel=0, lod=FINE)


def piers(f, us, z0, z1, *, w=.6, out=.12, mat="brick_red", tint=None, lod=ALL):
    """Shallow piers of masonry before a wall."""
    with f.on(0, 0) as p: [p.box(u - w / 2, u + w / 2, -out, 0, z0, z1, mat, skip="BD", tint=tint, bevel=0, lod=lod) for u in us]


def round_stack(b, x, y, prof, mat, *, tint=None, n=24, mouth="shadow_void", lip=None, bands=()):
    """Free-standing round chimney: prof = [(height, radius), …] from the foot to the mouth."""
    for l, k in ((FINE, n), ((1,), max(10, n // 2)), ((2,), 8)):
        t = np.linspace(0, 2 * np.pi, k + 1); P = prof if l != (2,) else [prof[0], prof[-1]]
        for (z0, r0), (z1, r1) in zip(P[:-1], P[1:]):
            for a, c in zip(t[:-1], t[1:]): b.quad((x + r0 * np.cos(a), y + r0 * np.sin(a), z0), (x + r0 * np.cos(c), y + r0 * np.sin(c), z0), (x + r1 * np.cos(c), y + r1 * np.sin(c), z1), (x + r1 * np.cos(a), y + r1 * np.sin(a), z1), mat, tint=tint, lod=l)
        z, r = P[-1]; rim = [(x + r * np.cos(a), y + r * np.sin(a), z) for a in t[:-1]]; core = [(x + .8 * r * np.cos(a), y + .8 * r * np.sin(a), z) for a in t[:-1]]; b.poly(rim, lip or mat, holes=[core], tint=tint, lod=l); b.poly([(q[0], q[1], z - .02) for q in core], mouth, lod=l)
        for zb, rb, h, m in bands if l != (2,) else ():
            for a, c in zip(t[:-1], t[1:]): b.quad((x + rb * np.cos(a), y + rb * np.sin(a), zb), (x + rb * np.cos(c), y + rb * np.sin(c), zb), (x + rb * np.cos(c), y + rb * np.sin(c), zb + h), (x + rb * np.cos(a), y + rb * np.sin(a), zb + h), m, lod=l)


@special("way/51291639")
def power_plant_10(g):
    """House 10 (way 51291639), the central plant west of Clifton Road: brick halls of five heights, seven exhaust stacks of the generators in a row behind the street front, eight cooling towers, a vaulted lean-to and an open shed at
    the street and behind it a round brick chimney of 54 m. All roofs, edges, stacks and the chimney from the lidar of 2018 (cross-sections every half metre); brick and the white perimeter of the west wing from the slanting aerial
    photographs of 2023 and 2025. South side after a photograph of 2006 (Wikimedia Commons, CDC HDR I): plain brick, four narrow steel windows, the steel box between hall and chimney, gas pipes, ladders; the other walls are a guess."""
    b, q = g.b, g.sp; b.thrift = "far"; g.roofs = lambda: None; q["window"] = None; q["bands"] = NO_BELT; B, S, L = g.shell("base"), g.shell("shed"), g.shell("lean"); wall, wt = q["wall"][0]["mat"], q["wall"][0]["tint"]; GR, WH = "roof_gravel", "roof_tpo"; X0, X1, X2, X3, YR = -.58, 41.4, 50.0, 79.69, 57.6; q["plinth"] = dict(q["plinth"], mat=wall)
    kw = dict(thick=.32, tint=wt, cap="metal_taupe_light", lip=.04, drop=.12, skirt="roof_capsheet", stint=150)
    A = [(X0, 5.83), (X2, 5.83), (X2, 12.4), (X1, 12.4), (X1, 21.6), (X0, 21.6)]; C = [(7.01, 25.16), (X1, 25.16), (X1, YR), (7.01, YR)]; E = [(48.5, 41.7), (X3, 41.7), (X3, YR), (48.5, YR)]; H = [(X2, 9.65), (X3, 9.65), (X3, 20.0), (57.2, 20.0), (57.2, 12.0), (X2, 12.0)]; K = [(X0, 21.6), (X1, 21.6), (X1, 25.16), (X0, 25.16)]
    for f in B.w:
        x, y = f.point(f.L / 2)
        f.z1 = 20.9 if turn(f.head, 17) < 8 and y < 7 or turn(f.head, 107) < 8 and x < 1 else 14.8
    recorded_doors(g)
    for r, z in ((A, 20.9), (C, 16.0), (E, 19.5), (H, 17.8)): b.shadow(*prism_mesh(np.array(r), 13.0, z))
    # ------------------------------------------------------------ roofs: the low white one, the halls, their kerbs
    terrace(b, B.w.pts, [A, C, E, H, K], 14.6, .2, WH, wall, rtint=120, **{**kw, "skirt": WH})
    pits = [[(a, 7.45), (c, 7.45), (c, 8.95), (a, 8.95)] for a, c in ((1.2, 10.7), (12.3, 21.3), (22.9, 32.6), (34.3, 37.3))]
    a = block(b, A, 14.5, 20.3, .6, GR, wall, name="hall", rtint=100, cut=pits, **kw); c = block(b, C, 14.5, 15.85, .16, GR, wall, name="rear", rtint=86, **{**kw, "thick": .2}); e = block(b, E, 14.5, 19.25, .28, GR, wall, name="boiler", rtint=90, **kw); h = block(b, H, 14.5, 16.75, 1.05, GR, wall, name="wing", rtint=108, **{**kw, "cap": "concrete_white", "thick": [1.3, 1.5, .9, .5, .4, .4]})
    b.poly([(X0, 21.6, 15.75), (X1, 21.6, 15.75), (X1, 25.16, 15.75), (X0, 25.16, 15.75)], GR, tint=92); b.box(X0, X0 + .35, 21.6, 25.16, 15.7, 20.9, wall, skip="FBLD", top="metal_taupe_light", tint=wt, bevel=0); b.box(X0, X1, 24.45, 25.16, 15.7, 16.5, "concrete_white", skip="D", bevel=.03); b.box(X0, 6.9, 25.0, 25.16, 14.5, 20.9, wall, skip="DF", tint=wt, bevel=0); b.box(X0, 6.9, 24.82, 25.0, 15.7, 20.9, "roof_capsheet", skip="DB", tint=150, bevel=0)
    for x0, x1 in ((51.4, 70.4), (72.1, 77.2)): block(b, [(x0, 49.6), (x1, 49.6), (x1, 53.7), (x0, 53.7)], 19.2, 20.15, .06, GR, "louver", rtint=84, shadow=False, thick=.12, cap="metal_taupe_light", tint=190)
    block(b, [(57.3, 10.9), (60.2, 10.9), (60.2, 18.4), (57.3, 18.4)], 16.7, 17.75, .05, GR, "metal_panel_light", rtint=120, shadow=False, thick=.1, cap="metal_panel_light")
    b.box(24.55, 24.95, 25.5, YR - .3, 15.8, 16.05, "metal_taupe_light", skip="D", bevel=0, lod=MID)                                              # expansion joint of the rear hall
    for (x0, y0), (x1, _), (_, y1), _ in pits:                                                                                                 # air wells of the generators: gratings below the roof
        b.poly([(x0, y0, 19.55), (x1, y0, 19.55), (x1, y1, 19.55), (x0, y1, 19.55)], "grating", tint=70); [b.quad((*p0, 19.5), (*p1, 19.5), (*p1, 20.3), (*p0, 20.3), "metal_panel_dark", lod=MID) for p0, p1 in (((x1, y0), (x0, y0)), ((x1, y1), (x1, y0)), ((x0, y1), (x1, y1)), ((x0, y0), (x0, y1)))]
        for x in np.arange(x0 + 1.55, x1 - .8, 1.58): b.box(x - .06, x + .06, y0, y1, 19.56, 20.3, "metal_panel_dark", skip="FBD", bevel=0, lod=MID)
    # ------------------------------------------------------------ the walls
    dress(g, a); dress(g, c); dress(g, e); dress(g, h); front = next(f for f in B.w if turn(f.head, 17) < 8 and f.point(1)[1] < 7); left = max((f for f in B.w if turn(f.head, 107) < 8 and f.point(1)[0] < 1), key=lambda f: f.L); left2 = max((f for f in B.w if turn(f.head, 107) < 8 and f.point(1)[0] > 5), key=lambda f: f.L); rear = max((f for f in B.w if turn(f.head, 197) < 8), key=lambda f: f.L); right = max((f for f in B.w if turn(f.head, 287) < 8), key=lambda f: f.L)
    def low(f, u, w): return float(f.gr[g.over(f, u - w / 2, u + w / 2)].max())
    def put(kind, f, u, w, h, z=None, **k):
        if u - w / 2 < .2 or u + w / 2 > f.L - .2: return
        z = low(f, u, w) + .03 if z is None else z
        if low(f, u, w) > z + .05 or not g.free(f, u - w / 2, u + w / 2, z, z + h, .15): return
        kind(f, u, z, w, h, **k); g.reserve(f, u - w / 2 - .1, u + w / 2 + .1, z, z + h)
    U = lambda x: x - X0                                                                                                                       # street front: one bay for each generator
    for k, x in enumerate((3.0, 8.6, 14.2, 19.4, 24.6, 30.1, 35.6)):
        if x > 23: put(shutter, front, U(x), 3.4, 3.7, tint=100)
        put(louvre, front, U(x), 4.2, 1.7, 18.6)
    put(louvre, front, U(47.8), 2.4, 1.7, 18.6); piers(front, [U(x) for x in (5.8, 11.4, 16.8, 22.0, 27.35, 32.85, 38.5, 41.4)], 12.9, 20.5, mat=wall, tint=wt)
    for f, us, z in ((left, (2.9, 8.7, 14.5), 14.4), (left, (2.9, 8.7, 14.5), 18.0)): [put(louvre, f, u, 3.6, 1.6, z) for u in us]
    [put(shutter, left, u, 3.2, 3.6, tint=100) for u in (4.6, 10.6)]; piers(left, (.35, 5.8, 11.6, left.L - .35), 7.2, 20.5, mat=wall, tint=wt)
    for u in np.arange(3.0, left2.L - 2, 5.35): put(louvre, left2, float(u), 3.0, 1.3, 13.6)
    [put(shutter, left2, u, 3.4, 3.7, tint=104) for u in (8.4, 19.1, 24.4)]; piers(left2, [.35] + [5.7 + 5.35 * k for k in range(5)] + [left2.L - .35], 7.2, 15.6, mat=wall, tint=wt)
    S_ = e[2]; at = lambda x: X3 - x; g_ = lambda x, w=1.0: low(rear, at(x), w)                                                                    # south side: see the photograph
    for x, z0, n, tl in ((50.6, 15.7, 4, ()), (53.45, 15.7, 4, ()), (56.3, 13.1, 7, ()), (59.1, 13.1, 7, ()), (66.7, 13.25, 7, (0, 1, 2, 3)), (69.6, 13.1, 7, ()), (72.4, 15.7, 4, ()), (75.2, 15.7, 4, ())): steel(S_, S_.u_of(x, YR), z0, 1.3, 18.85 - z0, rows=n, tilt=tl)
    for x in (61.4, 64.1): louvre(rear, at(x), g_(x) + .75, 1.2, 1.5, mat="metal_panel_light", tint=70)
    for x in (71.0, 75.4): louvre(rear, at(x), g_(x) + .75, 1.2, 1.5, mat="metal_panel_light", tint=70)
    for x in (19.65, 14.9): steel(rear, at(x), 13.0, 3.8, 1.5, cols=3, rows=1)
    steel_door(rear, at(35.9), g_(35.9) + .05); steel_door(rear, at(18.2), 8.35, h=2.45); louvre(rear, at(20.6), 8.15, 2.3, 1.3); louvre(rear, at(44.8), 12.35, .95, 1.2)
    with rear.on(at(37.4), g_(37.4) + 1.0) as p: p.box(-.42, .42, -.28, 0, 0, .8, "metal_panel_light", skip="B", tint=90, bevel=0, lod=MID)
    with rear.on(at(23.4), g_(23.4)) as p: p.box(-.4, .4, -.3, 0, .9, 2.9, "metal_panel_light", skip="B", tint=90, bevel=0, lod=MID); p.pipe([(-.05, -.14, 2.9), (-.05, -.14, 6.6)], .07, "metal_panel_light", n=(6, 3, 0))
    b.box(16.9, 21.4, YR, YR + 2.5, g_(19, 4) - .3, 8.33, "concrete_smooth", skip="FD", bevel=.02, collide=True); rails(b, [(16.95, YR + .1), (16.95, YR + 2.45), (19.9, YR + 2.45)], 8.33, mat="galvanized"); [b.box(21.4 + .3 * k, 21.7 + .3 * k, YR + .1, YR + 2.4, g_(22, 2) - .3, 8.33 - .17 * (k + 1), "concrete_smooth", skip="FD", bevel=0, collide=True) for k in range(3)]    # stoop of the second door
    with b.at(0, YR, 0) as p:
        p.pipe([(50.6, .32, 13.9), (47.75, .32, 13.9), (47.75, .32, 8.4)], .2, "paint_safety_yellow", n=(10, 6, 0)); [p.pipe([(50.2 + d, .3, 13.6 - d), (49.6 - d, .3, 13.6 - d), (49.6 - d, .3, 8.4)], .1, "insulation_white", n=(8, 4, 0)) for d in (0, .45)]
        p.pipe([(45.7, .2, 10.4), (45.7, .2, 17.6)], .065, "paint_safety_yellow", n=(6, 4, 0)); p.pipe([(45.7, .2, 10.4), (45.7, 4.4, 10.4), (41.0, 5.0, 9.9), (37.6, 5.0, 9.9), (37.6, 5.0, 8.7)], .09, "paint_safety_yellow", n=(8, 4, 0)); p.pipe([(41.6, 5.9, 8.8), (41.6, 5.9, 10.15), (38.2, 5.9, 10.15), (38.2, 5.9, 8.8)], .09, "paint_safety_yellow", n=(8, 4, 0))
        [p.box(x - .16, x + .16, 4.84, 5.16, 9.74, 10.06, "metal_panel_dark", skip="", bevel=.03, lod=FINE) for x in (39.0, 40.4)]; [p.box(x - .06, x + .06, 4.9, 6.0, float(b.ground(x, YR + 5.4)) - .1, 9.8, "galvanized", skip="D", bevel=0, lod=FINE) for x in (38.4, 41.4)]
    [k.on(k.u_of(*xy), z) .__enter__().ladder(h, mat="galvanized") for k, xy, z, h in ((rear, (48.2, YR), 8.9, 5.9),)]
    with e[3].on(e[3].L - 3.1 if e[3].point(0)[1] < 50 else 3.1, 14.7) as p: p.ladder(4.8, mat="galvanized")
    b.box(34.0, 37.0, YR + 2.0, YR + 4.0, 8.2, 10.0, "metal_panel_light", skip="D", tint=90, bevel=.04, collide=True)                             # transformer on the grass
    for u in (4.2, 10.0): put(louvre, right, right.L - u, 3.0, 1.4, 14.2 if u < 11 else 12.0)
    [put(shutter, right, YR - y, 3.4, 3.6, tint=104) for y in (14.4, 32.0)]; piers(e[1], (.35, 5.4, 10.6, e[1].L - .35), 14.5, 19.1, mat=wall, tint=wt); piers(right, [YR - y for y in (57.2, 52.2, 47.0, 42.1, 36.6, 31.2, 25.8, 20.4, 10.1)], 9.0, 14.5, mat=wall, tint=wt)
    [louvre(e[0], u, 15.6, 3.2, 1.8) for u in (4.0, 11.0, 18.0, 25.0)]; [louvre(e[0], u, 17.9, 3.2, .9) for u in (4.0, 11.0, 18.0, 25.0)]
    # ------------------------------------------------------------ vaulted lean-to and shed at the street, the porch at the west side
    arc = [(.05, 13.4), (.05, 14.9), (.35, 15.75), (.9, 16.75), (1.55, 17.45), (2.4, 17.95), (3.4, 18.25), (5.83, 18.4)]; lx0, lx1 = 6.7, 26.0
    for f in L.w: f.z1 = 14.0; f.bare = "all"
    for (y0, z0), (y1, z1) in zip(arc[1:-1], arc[2:]): b.quad((lx0, y0, z0), (lx1, y0, z0), (lx1, y1, z1), (lx0, y1, z1), "roof_metal", tint=150, uv="roof") if False else b.quad((lx0, y0, z0), (lx1, y0, z0), (lx1, y1, z1), (lx0, y1, z1), "metal_ribbed", tint=108)
    for x in np.linspace(lx0, lx1, 5):
        for (y0, z0), (y1, z1) in zip(arc[1:-1], arc[2:]): b.quad((x - .09, y0 - .03, z0 + .03), (x + .09, y0 - .03, z0 + .03), (x + .09, y1 - .03, z1 + .03), (x - .09, y1 - .03, z1 + .03), "metal_taupe_light", lod=MID)
        b.box(x - .1, x + .1, .02, .22, float(b.ground(x, .1)) - .3, 14.95, "metal_taupe_light", skip="TD", bevel=0, lod=MID, collide=True)
    for x, s in ((lx0, 1), (lx1, -1)): v = [(x, y, z) for y, z in arc[1:]] + [(x, 5.83, 14.9)]; b.poly(v if s > 0 else v[::-1], "metal_ribbed", tint=96)
    b.quad((lx1, .1, 14.95), (lx0, .1, 14.95), (lx0, 5.8, 14.95), (lx1, 5.8, 14.95), "metal_taupe_light", tint=60)
    for f in S.w:
        f.bare = "all"; f.z1 = 18.05; y = f.point(f.L / 2)[1]
        if f.L > 15 and y < 1: [undercroft(f, u, 13.45, 5.3, 4.2, depth=2.4, wall="metal_panel_light", tint=110) for u in (3.2, 9.28, 15.36)]; g.reserve(f, 0, f.L, 13, 18)
    R = [(52.4, -1.15), (72.3, -1.15), (72.3, 7.2), (52.4, 7.2)]; b.roof(R, z=18.15, stages=[stage(pitch=14.0)], pitches={0: 17.2, 2: 11.3}, gables=(1, 3), mat="metal_seam_white", tint=118, name="shed"); below(b, R, [], 18.05, "metal_seam_white", 60); edge(b, R, 18.0, 18.2, "paint_white"); yr = (18.15 + 7.2 * np.tan(np.radians(11.3)) - 18.15 - 1.15 * np.tan(np.radians(17.2))) / (np.tan(np.radians(17.2)) + np.tan(np.radians(11.3))); zr = 18.15 + (yr + 1.15) * np.tan(np.radians(17.2))
    b.poly([(52.42, 7.2, 18.15), (52.42, -1.15, 18.15), (52.42, yr, zr)], "metal_ribbed", tint=120); b.poly([(72.28, -1.15, 18.15), (72.28, 7.2, 18.15), (72.28, yr, zr)], "metal_ribbed", tint=120)
    b.box(X3 - .02, 81.6, 44.2, 50.4, 8.8, 12.6, wall, skip="LD", top=GR, tint=wt, bevel=0, collide=True); b.box(X3, 81.68, 44.12, 50.48, 12.6, 12.76, "metal_taupe_light", skip="LD", top="roof_capsheet", bevel=0)
    # ------------------------------------------------------------ the chimney, its flue, and the low house beside it
    round_stack(b, 63.2, 65.5, [(8.0, 2.52), (20.0, 2.12), (30.0, 1.86), (40.0, 1.65), (50.0, 1.52), (62.0, 1.42), (62.0, 1.5), (62.6, 1.5)], wall, tint=min(255, int(wt) + 34), lip="concrete_formed", bands=((60.4, 1.47, .12, "metal_panel_dark"), (44.0, 1.62, .1, "metal_panel_dark"), (26.0, 1.99, .1, "metal_panel_dark")))
    b.box(62.2, 65.3, YR - .05, 63.6, 14.4, 18.6, "metal_panel_light", skip="FD", tint=110, bevel=.04); b.quad((62.2, 63.6, 14.4), (65.3, 63.6, 14.4), (65.3, YR, 14.4), (62.2, YR, 14.4), "metal_panel_light", tint=60); [b.box(x, x + .3, 60.6, 60.9, 8.6, 14.42, "metal_panel_dark", skip="TD", bevel=0, collide=True) for x in (62.4, 64.8)]
    b.box(50.3, 56.2, YR + 2.1, YR + 5.2, 8.6, 12.05, "metal_panel_light", skip="D", top=WH, tint=190, bevel=.04, collide=True); b.box(50.3, 59.9, YR - .02, YR + 1.75, 8.6, 12.0, "paint_grey", skip="FD", top="metal_panel_light", bevel=0, collide=True)
    b.foot_ok = True; b.note("Heights, edges, stacks, cooling towers and the chimney are measured; the south side follows a photograph of 2006; louvres, shutters and piers of the other walls are a guess.")


def roof_lines(b, r, hole, *, cap=None, valley=None, w=.17, ctint=96):
    """Strips along the ridges, hips and valleys of a roof, cut off at a plan polygon that is open."""
    P = Polygon(hole).buffer(.12, join_style=2); L = r.lines()
    for kind, mat, ti in (("ridge", cap, ctint), ("hip", cap, ctint), ("valley", valley, None)):
        for a, c in L[kind] if mat else ():
            q = LineString([a[:2], c[:2]]); n = np.hypot(*(c - a)[:2]); d = unit(c - a); s = unit(np.cross(d, [0, 0, 1.0])) * w / 2; u = np.array([0, 0, .035 if kind == "valley" else .05]); at = lambda t: a + (c - a) * t
            for g in getattr(q.difference(P), "geoms", [q.difference(P)]):
                if g.is_empty or g.length < .1: continue
                t = sorted(q.project(shapely.Point(v)) / n for v in (g.coords[0], g.coords[-1])); i, j = at(t[0]), at(t[1])
                if kind == "valley": b.quad(i + s + u, j + s + u, j - s + u, i - s + u, mat, tint=ti, lod=MID)
                else: drop = np.array([0, 0, .07]); [b.quad(*(v if k > 0 else v[::-1]), mat, tint=ti, lod=FINE) for k in (1, -1) for v in [(i + s * k - drop + u, j + s * k - drop + u, j + u, i + u)]]


def splits(b, pts, z, *, w=.86, h=.95, mat="hvac", stand=.12, rot=0):
    """Outdoor units of split air conditioners in rows: louvred cubes with the dark mouth of the fan on top, each with few triangles because there are dozens."""
    for x, y in pts:
        with b.at(x, y, z, rot=rot) as p:
            p.box(-w / 2, w / 2, -w / 2, w / 2, stand, stand + h, "louver", skip="D", top=mat, tint=150, bevel=0, lod=MID); t = np.radians(np.arange(22.5, 382, 45)); p.poly([(.34 * w / .86 * np.cos(a), .34 * w / .86 * np.sin(a), stand + h + .012) for a in t], "shadow_void", lod=FINE); p.quad(*[(.3 * a, .3 * c, stand + h + .02) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))], "shadow_void", lod=(1,)); p.box(-w / 2, w / 2, -w / 2 - .02, w / 2 + .02, stand, stand + .1, mat, skip="DT", bevel=0, lod=FINE); p.box(-.08, .08, -.08, .08, stand + h + .012, stand + h + .04, mat, skip="D", bevel=0, lod=FINE)


class Pane(Curtain):
    """Glazing at the back of a balcony: from afar one dark field."""
    def _paint(self, p, mat, l): a = self.w / 2; y = {1: -.05, 2: -.14, 3: -.12}[l]; p.quad((-a, y, 0), (a, y, 0), (a, y, self.h), (-a, y, self.h), self.glass, lod=(min(l, 2),))


def balcony(g, f, u, z, w, h, *, depth=1.5, front="stucco_cream", ftint=150, rail=1.05, out=.1, glass="glass_window", doors=3, flat=False):
    """Balcony let into the wall: a dark recess with glass doors at its back and a solid parapet before it. flat: from afar the glass lies in the plane of the wall."""
    k = f.recess(Void(w, h, depth=depth, passage=False), u, z); k.put(Pane(k.L - .7, h - .5, cols=doors, rows=1, mat="bronze_dark", glass=glass, depth=.08), k.L / 2, z + .06, use="bedroom", floor=z); a = w / 2 + .06
    if flat: f.ops[-1]["blind"] = True; k.run.sunk = depth
    with f.on(u, z) as p:
        p.box(-a, a, -out, .06, -.22, rail, front, skip="B", tint=ftint, bevel=.02, lod=FINE); p.box(-a, a, -out, .06, -.22, rail, front, skip="BD", tint=ftint, bevel=0, lod=(1,)); p.quad((-a, -out - .12, -.22), (a, -out - .12, -.22), (a, -out - .12, rail), (-a, -out - .12, rail), front, tint=ftint, lod=FAR)
        p.quad((a, .06, 0), (-a, .06, 0), (-a, .06, rail), (a, .06, rail), front, tint=ftint, lod=FINE)
        if flat: p.quad((-w / 2, -.04, rail - .1), (w / 2, -.04, rail - .1), (w / 2, -.04, h), (-w / 2, -.04, h), glass, tint=90, lod=(1,))
    g.reserve(f, u - w / 2, u + w / 2, z - .2, z + h)


def bow_balcony(g, f, u, z, w, h, out, *, n=8, mat="paint_white"):
    """Balcony with a curved white parapet before a dark recess with glass doors."""
    k = f.recess(Void(w - .3, h, depth=1.3, passage=False), u, z); k.put(Pane(k.L - .6, h - .4, cols=3, rows=1, mat="paint_white", glass="glass_window", depth=.08), k.L / 2, z + .06, use="bedroom", floor=z); g.reserve(f, u - w / 2, u + w / 2, z - .25, z + h)
    with f.on(u, z) as p:
        for l, m in ((MID, n), (FAR, 3)):
            t = np.linspace(0, np.pi, m + 1); O = [(-w / 2 * np.cos(a), -out * np.sin(a) - .02) for a in t]; I = [(-(w / 2 - .12) * np.cos(a), -(out - .12) * np.sin(a) - .02) for a in t]
            for (xa, ya), (xc, yc) in zip(O[:-1], O[1:]): p.quad((xa, ya, -.24), (xc, yc, -.24), (xc, yc, 1.05), (xa, ya, 1.05), mat, lod=l)
            p.poly([(x, y, -.24) for x, y in O[::-1]], mat, tint=70, lod=l)
            for (a, c), (i, j) in zip(zip(O[:-1], O[1:]), zip(I[:-1], I[1:])): p.quad((*a, 1.05), (*c, 1.05), (*j, 1.05), (*i, 1.05), mat, lod=l); p.quad((*j, 0), (*i, 0), (*i, 1.05), (*j, 1.05), mat, tint=110, lod=l)
            p.poly([(x, y, .0) for x, y in I], "concrete_smooth", lod=l)


def paved(b, open_, rest, z, wall, wt, *, pool=None, floor="paver_buff", ftint=170, stone="limestone"):
    """Paved deck at height z beside a house. open_: its free edges as a path with the deck on the left; rest: the corners that lie inside the walls of the house. A brick wall with a coping and a railing along the free edges;
    pool: ring of a sunken basin with a stone rim (the water is enamelled glass: real water cannot stand in one model with windows)."""
    kw = dict(join_style="mitre", mitre_limit=4); D = Polygon([*open_, *rest]); L = LineString(open_); inn = L.buffer(.25, cap_style="flat", **kw).intersection(D); W = Polygon(pool) if pool else None; rim = W.buffer(.35, **kw).difference(W) if pool else None
    top = lambda shape, zz, mat, tint, lod: [b.poly(np.c_[o, np.full(len(o), zz)], mat, holes=[np.c_[q, np.full(len(q), zz)] for q in i], tint=tint, lod=lod) for o, i in rings_of(shape)]
    b.walls(list(open_), z - .14, None, wall, tint=wt, closed=False, name=f"deck{len(open_)}{z:.2f}")
    near = D.difference(inn); near = near.difference(W.buffer(.35, **kw)) if pool else near; top(near, z, floor, ftint, MID); top(D, z, floor, ftint, FAR); big = D.buffer(.05, **kw); lip = big.difference(D).intersection(L.buffer(.12, cap_style="flat", **kw)); top(inn.union(lip), z, stone, 150, MID)
    B = np.array(shapely.geometry.polygon.orient(big, 1).exterior.coords)
    for a, c in zip(B[:-1], B[1:]):
        if L.distance(shapely.Point((a + c) / 2)) < .08: b.quad((*a, z - .16), (*c, z - .16), (*c, z), (*a, z), stone, tint=150, lod=MID)
    edge(b, [*open_, *rest], z - .2, z, stone, 150, sides=range(len(open_) - 1), lod=FAR)
    P = np.array(open_, float); d = np.diff(P, axis=0); d /= np.hypot(*d.T)[:, None]; n = np.c_[-d[:, 1], d[:, 0]] * .12; Q = [P[0] + n[0]] + [P[k] + (n[k - 1] + n[k]) / (1 + float(n[k - 1] @ n[k]) / .0144) for k in range(1, len(P) - 1)] + [P[-1] + n[-1]]; rails(b, Q, z)
    if pool:
        top(rim, z, stone, 190, MID); top(W, z - .12, "spandrel_teal", 190, MID); top(W, z + .03, "spandrel_teal", 190, FAR); R = np.array(shapely.geometry.polygon.orient(W, 1).exterior.coords)
        for a, c in zip(R[:-1], R[1:]): b.quad((*c, z - .13), (*a, z - .13), (*a, z), (*c, z), "paint_bluegrey", tint=170, lod=MID)


@special("way/51311473")
def mansard_house(g):
    """Way 51311473, flats in brick with cream balconies among the trees east of the campus: five storeys under a ring of steep shingled roofs round a sunken white flat roof with rows of air conditioners; behind it a lower
    wing with a flat white roof and stepped corners. Every slope, rim and roof height from the lidar of 2018 (cross-sections), the balconies of the front from the slanting aerial photographs of 2024, machines and wooden pergolas
    from the aerial photographs of 2021 and 2025. Windows and balconies of the other sides carry the front on."""
    b, q = g.b, g.sp; b.thrift = "far"; g.roofs = lambda: None; q["bands"] = NO_BELT; F, R = g.shell("front"), g.shell("rear"); wall, wt = q["wall"][0]["mat"], q["wall"][0]["tint"]; SH, ST, WH, EV = "roof_shingle_grey", None, "roof_tpo", 19.1; recorded_doors(g)
    F.w.thrift = R.w.thrift = True
    for f in F.w: f.z1 = EV - .1
    E = [(.43, .8), (10.4, .8), (10.4, 2.5), (12.05, 2.5), (12.05, .3), (18.6, .3), (18.6, 2.5), (20.1, 2.5), (20.1, .25), (26.85, .25), (26.85, 2.5), (29.9, 2.5), (29.9, 1.3), (43.0, 1.3), (43.0, 8.05), (55.75, 8.05), (55.75, 18.65), (54.6, 18.65), (54.6, 28.87), (38.0, 28.87), (38.0, 57.33), (27.5, 57.33), (27.5, 60.4), (19.8, 60.4), (19.8, 57.33), (9.2, 57.33), (9.2, 31.4), (4.7, 27.45), (.43, 27.45)]
    S = [(7.6, 9.4), (35.8, 9.4), (35.8, 15.5), (48.1, 15.5), (48.1, 21.6), (33.3, 21.6), (33.3, 51.9), (14.3, 51.9), (14.3, 20.9), (7.6, 20.9)]
    r = b.roof(E, z=EV, stages=[stage(pitch=44.4)], pitches={26: 21.1}, gables=(0, 12, 15), mat=SH, tint=ST, holes=[S], caps=False, name="ring", shadow=False); roof_lines(b, r, S, cap=SH, valley="galvanized"); edge(b, E, EV - .2, EV + .03, "paint_white", 128, sides=[k for k in range(len(E)) if k not in (0, 12, 15)], lod=MID); edge(b, E, EV - .2, EV - .02, "paint_white", 128, sides=(0, 12, 15), lod=MID); below(b, E, [[tuple(v) for v in F.wall]], EV - .16, "paint_white", 90, lod=MID)
    for k in (0, 12, 15):                                                                                                                       # the gables: brick up to the roof
        (xa, ya), (xc, yc) = E[k], E[k + 1]; top = ((xa + xc) / 2, (ya + yc) / 2); n = np.array([-(yc - ya), xc - xa]) / np.hypot(xc - xa, yc - ya) * .35; zt = EV + np.hypot(xc - xa, yc - ya) / 2 * np.tan(np.radians(44.4)) - .1
        b.poly([(xa + n[0], ya + n[1], EV - .05), (xc + n[0], yc + n[1], EV - .05), (top[0] + n[0], top[1] + n[1], zt)], wall, tint=wt)
        for (x0, y0), (x1, y1), s in ((E[k], top, 1), (top, E[k + 1], -1)): z0, z1 = (EV, zt + .1) if s > 0 else (zt + .1, EV); b.quad((x0, y0, z0 - .34), (x1, y1, z1 - .34), (x1, y1, z1 + .02), (x0, y0, z0 + .02), "paint_white")
        b.quad((xa, ya, EV - .02), (xc, yc, EV - .02), (xc + n[0], yc + n[1], EV + .06), (xa + n[0], ya + n[1], EV + .06), SH)
        with b.at(top[0] + n[0], top[1] + n[1], 0, rot=float(np.degrees(np.arctan2(yc - ya, xc - xa)))) as p: p.box(-.6, .6, -.06, .05, EV + 1.2, EV + 2.7, "paint_white", skip="B", bevel=.02, lod=MID); p.quad((-.48, -.065, EV + 1.32), (.48, -.065, EV + 1.32), (.48, -.065, EV + 2.58), (-.48, -.065, EV + 2.58), "louver", tint=60, lod=MID)
    # ------------------------------------------------------------ the sunken roof: white sheets turned up behind the slopes
    FL = 19.62; b.poly([(x, y, FL) for x, y in S], WH, tint=150); up = lambda x, y: float(r.height(x, y)); RL = r.lines()
    for (xa, ya), (xc, yc) in zip(S, S[1:] + S[:1]):
        ln = LineString([(xa, ya), (xc, yc)]); T = [0.0, 1.0] + [ln.project(q, normalized=True) for v in RL.values() for a, c in v for q in [ln.intersection(LineString([a[:2], c[:2]]))] if q.geom_type == "Point"]; T = sorted({round(t, 4) for t in T}); P = [np.array([xa + (xc - xa) * t, ya + (yc - ya) * t]) for t in T]; d = np.array([yc - ya, -(xc - xa)]) / np.hypot(xc - xa, yc - ya)   # d: away from the well
        H = [max(FL + .02, up(x + d[0] * .02, y + d[1] * .02)) for x, y in P]
        for (p0, h0), (p1, h1) in zip(zip(P[:-1], H[:-1]), zip(P[1:], H[1:])): b.poly([(*p1, FL), (*p0, FL), (*p0, h0), (*p1, h1)], WH, tint=120); i0, i1, o0, o1 = p0 - d * .1, p1 - d * .1, p0 + d * .06, p1 + d * .06; e0, e1 = [max(FL + .03, up(*v) + .012) for v in (o0, o1)]; b.quad((*i1, h1 + .04), (*i0, h0 + .04), (*o0, e0), (*o1, e1), "aluminium", lod=MID); b.quad((*i1, h1 - .1), (*i0, h0 - .1), (*i0, h0 + .04), (*i1, h1 + .04), "aluminium", lod=MID)
    b.shadow(*prism_mesh(np.array([(3, 5), (52, 9), (52, 26), (36, 27), (36, 55), (11, 55), (11, 28), (3, 25)], float), 16.0, 22.0))
    kw = dict(thick=.2, tint=None, rtint=150, cap="aluminium", lip=.05, drop=.16, skirt=WH, stint=130)
    block(b, [(22.0, 15.9), (35.6, 15.9), (35.6, 19.9), (22.0, 19.9)], FL - .02, 23.95, .1, WH, "stucco_tan", name="lift", **kw)
    PL = [(20.6, 56.4), (26.7, 56.4), (26.7, 59.8), (20.6, 59.8)]; b.walls(PL, EV - .1, 15.95, wall, tint=wt, name="stair")
    # ------------------------------------------------------------ the rear wing
    for f in R.w: f.z1 = 16.5
    terrace(b, R.w.pts, [[tuple(v) for v in F.wall], PL], 16.03, .47, WH, wall, **{**kw, "thick": .3, "tint": wt, "cap": "aluminium"})
    block(b, [(26.0, 73.1), (34.0, 73.1), (34.0, 71.2), (36.0, 71.2), (36.0, 77.8), (30.0, 77.8), (30.0, 80.0), (26.0, 80.0)], 16.0, 20.4, .1, WH, "stucco_tan", name="lift rear", **kw)
    b.shadow(*prism_mesh(np.array([(11, 57), (36, 57), (43, 64), (53, 63), (59, 67), (59, 71), (50, 81), (44, 88), (36, 91), (18, 90), (11, 87)], float), 1.0, 16.2))
    # ------------------------------------------------------------ balconies: storeys at 5.0, 8.7, 12.4 and 16.1 m
    Z = [5.01, 8.71, 12.41, 16.11]; low = lambda f, u, w: float(f.gr[g.over(f, u - w / 2, u + w / 2)].max())
    def stack(f, u, w, zs, h=2.7, **k):
        for z in zs:
            if low(f, u, w) < z - .3 and g.free(f, u - w / 2, u + w / 2, z - .2, z + h, .1) and z + h < f.z1 - .1: balcony(g, f, u, z, w, h, **k)
    for f in F.w:
        x, y = f.point(f.L / 2)
        if turn(f.head, 0) < 5 and y < 2.05 and f.L > 4.5 and x < 32: stack(f, f.L / 2, f.L - .9, Z)
        elif turn(f.head, 270) < 5 and y > 35: [stack(f, u, 3.8, Z, flat=True) for u in np.arange(3.4, f.L - 3, 7.1)]
        elif turn(f.head, 90) < 5 and f.L > 20: [stack(f, u, 3.8, Z, flat=True) for u in np.arange(4.2, f.L - 3, 7.1)]
        elif turn(f.head, 180) < 5 and x > 38 and f.L > 8: [stack(f, u, 3.8, Z, flat=True) for u in np.arange(3.4, f.L - 2, 6.2)]
    for f in R.w:
        if f.L < 4.2 or f.point(f.L / 2)[1] < 57: continue
        n = max(1, int(f.L // 7.4)); [stack(f, f.L * (k + .5) / n, min(4.2, f.L - (1.0 if f.L > 6 else 1.7)), [1.35] + Z[:3], flat=True, depth=1.5 if f.L > 6 else .85) for k in range(n)]
    bay = next(f for f in F.w if turn(f.head, 0) < 5 and f.point(1)[1] < .2); bay.z1 = 19.45; bow = lambda f, u, zs, w, out: [bow_balcony(g, f, u, z, w, 2.7, out) for z in zs if g.free(f, u - w / 2, u + w / 2, z - .2, z + 2.7, .1)]
    for f in F.w:                                                                                                                              # flat-roofed bay before the gable with the entrance
        if f.L < 1.9 and f.point(.5)[1] < 1.75 and f is not bay and 32.5 < f.point(.5)[0] < 39.5: f.z1 = 19.45
    lid(b, [(32.77, .02), (39.19, .0), (39.19, 1.8), (32.77, 1.8)], 19.35, [.1, .1, 0, .1], WH, wall, thick=.2, rtint=120, cap="paint_white", drop=.3, lip=.12)
    bow(bay, bay.L / 2, Z[1:], 3.9, .85); right = next(f for f in F.w if turn(f.head, 0) < 5 and f.L > 11 and f.point(1)[0] > 42); bow(right, 51.2 - 42.9, Z[1:], 5.0, 1.0)
    # ------------------------------------------------------------ tiers of three-cornered balconies in the stepped corner, each with a white roof; a wooden pergola in the garden below
    for (cx, cy), p, q, top in (((40.09, 89.36), (43.2, 89.36), (40.09, 92.4), 15.1), ((50.39, 78.1), (53.58, 78.18), (50.23, 81.67), 15.1), ((53.73, 74.75), (56.9, 74.82), (53.58, 78.18), 12.2)):
        T = [(cx, cy), p, q]; d = np.subtract(q, p); n = np.array([d[1], -d[0]]) / np.hypot(*d); zs = [z for z in (1.31, *Z[:3]) if z > float(b.ground(*((np.add(p, q)) / 2))) + 1.2 and z < top - 2]
        for z, h, m, ti in [(top, .32, WH, 150)] + [(z, .22, "stucco_cream", 150) for z in zs]:
            b.poly([(*v, z) for v in T], m if z == top else "concrete_smooth", tint=ti); b.poly([(*v, z - h) for v in T[::-1]], "stucco_cream", tint=110, lod=MID); r0, r1 = (z - h, z + .06) if z == top else (z - h, z + 1.05)
            b.quad((*p, r0), (*q, r0), (*q, r1), (*p, r1), "paint_white" if z == top else "stucco_cream", tint=None if z == top else 150); b.quad((*(q - n * .1), z), (*(p - n * .1), z), (*(p - n * .1), r1), (*(q - n * .1), r1), "stucco_cream", tint=130, lod=MID); b.quad((*p, r1), (*q, r1), (*(q - n * .1), r1), (*(p - n * .1), r1), "stucco_cream", tint=150, lod=MID)
    gx0, gx1, gy0, gy1 = 52.4, 57.2, 79.4, 82.4; zg = float(b.ground(54.8, 80.9))
    for y in (gy0 + .3, gy1 - .3): b.box(gx0, gx1, y - .06, y + .06, 4.55, 4.78, "wood_deck", tint=150, bevel=0, lod=MID); [b.box(x - .08, x + .08, y - .08, y + .08, zg - .4, 4.56, "wood_deck", skip="TD", tint=140, bevel=0, lod=MID, collide=True) for x in (gx0 + .3, (gx0 + gx1) / 2, gx1 - .3)]
    for k, x in enumerate(np.arange(gx0 + .1, gx1, .42)): b.box(x - .04, x + .04, gy0, gy1, 4.78, 4.95, "wood_deck", skip="D", tint=150, bevel=0, lod=MID if k % 3 == 1 else FINE)
    # ------------------------------------------------------------ air conditioners in rows
    splits(b, [(x, y) for x in (12.4, 14.7) for y in np.arange(10.6, 19.4, 1.4)] + [(x, y) for x in (21.8, 24.0) for y in [*np.arange(35.8, 45, 1.35), *np.arange(46.8, 51.6, 1.35)]] + [(x, y) for y in (16.8, 19.5) for x in np.arange(38.6, 47.4, 1.35)], FL)
    splits(b, [(x, y) for y in (67.2, 68.6) for x in np.arange(24.3, 37, 1.3)] + [(37.4, y) for y in np.arange(71.4, 77.6, 1.3)] + [(x, 78.4) for x in np.arange(30.9, 36.2, 1.3)] + [(x, 58.9) for x in (13.8, 15.1, 16.4, 17.7, 19.0, 29.6, 30.9, 32.2, 33.5, 34.8)], 16.03, stand=.3, h=1.1)
    # ------------------------------------------------------------ the court: a paved deck higher than the garden with a swimming pool in it; a smaller terrace before the front
    # height (5.40 and 5.44, spread 4 cm), edges and the outline of the water (a gap in the points) from the lidar of 2018, colours and parasol from the aerials of 2019 to 2025; what holds the decks up, copings and rails: a guess
    pool = [(43.95, 38.6), (46.65, 38.6), (47.15, 36.9), (47.6, 34.5), (49.85, 35.2), (45.85, 48.3), (43.95, 48.3), (43.95, 44.75), (45.05, 44.75), (45.05, 41.75), (43.95, 41.75)]
    paved(b, [(53.1, 28.4), (53.1, 33.6), (47.35, 55.0), (37.55, 56.4)], [(37.55, 28.4)], 5.40, wall, wt, pool=pool); paved(b, [(21.7, 1.0), (21.7, -3.3), (30.1, -3.3), (30.1, 3.0)], [(26.4, 3.0), (26.4, 1.0)], 5.44, wall, wt)
    with b.at(44.6, 53.0, 5.40) as p:
        c = [(1.5 * np.cos(a), 1.5 * np.sin(a), 2.15) for a in np.radians(np.arange(0, 360, 45))]; [p.poly([v, w, (0, 0, 2.7)], "paint_white", lod=MID) for v, w in zip(c, c[1:] + c[:1])]; p.box(-.03, .03, -.03, .03, 0, 2.5, "paint_white", skip="TD", bevel=0, lod=MID)
    b.foot_ok = True; b.note("Roofs measured; balconies of the front bays after slanting aerial photographs. The windows and balconies of the other sides are a guess in the same manner. Pool deck and front terrace measured in the lidar; their walls, copings and rails are a guess.")


def sash(w, h, n=1, *, cols=3, rows=3, stone="limestone", sill=True, **kw):
    """White double-hung windows, n side by side with broad posts between them."""
    return Window(w, h, Sash(cols, rows, rows), div_x=[w * (k / n - .5) for k in range(1, n)], mullion=.17, frame=.07, depth=.13, mat="paint_white", sill=dict(h=.13, out=.07, ext=.08, mat=stone) if sill else None, **kw)


def slope_box(b, p0, p1, side, h, mat, tint=None, lod=ALL):
    """Coping or raking cornice: a bar with its top edge from p0 to p1, as wide as the plan vector `side` (to the left of p0 -> p1) and h high; seen from above and from both sides."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float); s = np.r_[side, 0.0]; d = np.array([0, 0, h]); q = lambda *v: b.quad(*[tuple(x) for x in v], mat, tint=tint, lod=lod)
    q(p0, p1, p1 + s, p0 + s); q(p0 - d, p1 - d, p1, p0); q(p1 + s - d, p0 + s - d, p0 + s, p1 + s); q(p0 + s - d, p0 - d, p0, p0 + s); q(p1 - d, p1 + s - d, p1 + s, p1); q(p0 + s - d, p1 + s - d, p1 - d, p0 - d)


def cupola(b, x, y, z0, *, mat="paint_white", dome="roof_metal_rose"):
    """Wooden lantern of a school: base, stage with arched louvres and corner pilasters, cornice with urns, eight-sided drum with round windows, copper dome, ball and vane. z0: under the roof."""
    bx = lambda r, a, c, m=mat, **k: b.box(x - r, x + r, y - r, y + r, a, c, m, **{"skip": "D", "bevel": 0, **k}); bx(1.32, z0, 37.5); bx(1.45, 37.5, 37.72, skip="", bevel=.03); bx(1.16, 37.7, 39.8)
    for k in range(4):
        with b.at(x, y, 0, rot=90 * k) as p:
            for s in (-1, 1): p.box(s * 1.0 - .19, s * 1.0 + .19, -1.27, -1.15, 37.72, 39.78, mat, skip="BD", bevel=0, lod=MID)
            t = np.radians(np.linspace(0, 180, 9)); A = [(-.5, 37.95), (.5, 37.95)] + [(.5 * np.cos(a), 39.0 + .5 * np.sin(a)) for a in t]; p.poly([(u, -1.175, v) for u, v in A], "louver", tint=20, lod=ALL)
            for v in np.arange(38.05, 39.35, .16): p.box(-.44, .44, -1.215, -1.18, v, v + .05, mat, skip="B", bevel=0, lod=FINE)
            for (u0, v0), (u1, v1) in zip(A[1:], A[2:] + [A[0]]): d = np.array([u1 - u0, v1 - v0]); n = np.array([d[1], -d[0]]) / max(np.hypot(*d), 1e-6) * .1; p.quad((u0 + n[0], -1.2, v0 + n[1]), (u1 + n[0], -1.2, v1 + n[1]), (u1, -1.2, v1), (u0, -1.2, v0), mat, lod=FINE)
            with p.at(0, -1.26, 41.12) as w: c = np.radians(np.arange(0, 360, 30)); w.poly([(.36 * np.cos(a), 0, .36 * np.sin(a)) for a in c], "glass_dark", lod=MID); [w.quad((.5 * np.cos(a), -.03, .5 * np.sin(a)), (.5 * np.cos(e), -.03, .5 * np.sin(e)), (.36 * np.cos(e), -.03, .36 * np.sin(e)), (.36 * np.cos(a), -.03, .36 * np.sin(a)), "limestone", lod=FINE) for a, e in zip(c, np.r_[c[1:], c[0] + 2 * np.pi])]
    bx(1.4, 39.78, 40.02, skip="", bevel=.03); bx(1.62, 40.02, 40.2, skip=""); bx(1.78, 40.2, 40.5, skip="", bevel=.04)
    for sx in (-1, 1):
        for sy in (-1, 1): b.box(x + sx * 1.42 - .13, x + sx * 1.42 + .13, y + sy * 1.42 - .13, y + sy * 1.42 + .13, 40.5, 40.75, mat, skip="D", bevel=0, lod=MID); round_stack(b, x + sx * 1.42, y + sy * 1.42, [(40.75, .08), (40.95, .19), (41.15, .13), (41.3, .03)], mat, n=8)
    for l, n in ((FINE, 16), ((1,), 10), (FAR, 8)):
        c = np.linspace(0, 2 * np.pi, n + 1) + np.pi / 8; prof = [(40.5, 1.28), (41.72, 1.28), (41.72, 1.42), (41.92, 1.42), (41.92, 1.22), (42.35, 1.13), (42.65, .92), (42.88, .55), (43.0, .12), (43.05, .0)]
        for i, ((za, ra), (zc, rc)) in enumerate(zip(prof[:-1], prof[1:])):
            for a, e in zip(c[:-1], c[1:]): v = [(x + ra * np.cos(a), y + ra * np.sin(a), za), (x + ra * np.cos(e), y + ra * np.sin(e), za), (x + rc * np.cos(e), y + rc * np.sin(e), zc), (x + rc * np.cos(a), y + rc * np.sin(a), zc)]; b.poly(v if rc > 1e-6 else v[:3], mat if i < 4 else dome, lod=l)
    with b.at(x, y, 0) as p: p.box(-.035, .035, -.035, .035, 43.0, 44.35, "bronze_dark", skip="D", bevel=0, lod=MID); p.box(-.45, .4, -.015, .015, 44.02, 44.07, "bronze_dark", bevel=0, lod=FINE)
    round_stack(b, x, y, [(43.12, .04), (43.2, .15), (43.33, .18), (43.46, .13), (43.52, .03)], "paint_brickred", tint=60, n=10)


@special("way/51290850")
def high_school(g):
    """School of 1927 east of the campus (way 51290850): brick with white stone, a middle block with a steep slate-coloured roof between chimneys, pediment and wooden cupola, long wings of classrooms with a parapet over a white
    cornice, end pavilions with gables, a deep wing behind. Front after photographs of 2008 and 2011, rear walls after the slanting aerial photographs of 2024, all roofs and edges from the lidar of 2018 (moved by -0.75 m in x:
    the outline of the map, on which doors and paths are built, lies that much farther west). The outer stairs to the real entrance on the first floor are not drawn, because the door of the campus stands at the foot of the wall."""
    b, q = g.b, g.sp; b.thrift = "far"; g.roofs = lambda: None; q["window"] = None; q["bands"] = NO_BELT; B = g.shell("base"); wall, wt = q["wall"][0]["mat"], q["wall"][0]["tint"]; ST, WH, SH, STT = "limestone", "paint_white", "roof_shingle_dark", 190; q["plinth"] = dict(q["plinth"], mat=wall)
    C = 35.36; ZR, ZP, F = 32.2, 32.45, {"front": [], "right": [], "rear": [], "left": []}; B.w.thrift = True
    for f in B.w:
        x, y = f.point(f.L / 2); k = "front" if f.dir[0] > .9 else "rear" if f.dir[0] < -.9 else "right" if f.dir[1] > 0 else "left"; F[k].append(f); mid = 26 < x < 44.5 and y < 2.72; end = x < 9.95 and (y < 2.7 or y > 21.9 or x < .1) or x > 61.95 and (y < 2.7 or y > 21.9 or x > 70.5)
        f.z1 = 33.5 if mid else 31.25 if end else ZP
    recorded_doors(g); fr = lambda x0, x1: next(f for f in F["front"] if x0 < f.point(f.L / 2)[0] < x1); wingL, mid, wingR, endL, endR = fr(10, 26), fr(30, 40), fr(45, 61), fr(0, 8), fr(62, 71)
    # ------------------------------------------------------------ roofs: the flat one, the pavilions, the middle block
    m = .543; ze = 31.2; xl, xr = 9.3 - (ZR - ze) / m, 61.35 + (ZR - ze) / m; kw = dict(thick=.3, tint=wt, rtint=213, cap="concrete_smooth", ctint=100, lip=.05, drop=.12, skirt="roof_membrane_grey", stint=170)
    FR = [(xl, 2.75), (26.64, 2.7), (26.64, 13.1), (44.07, 13.1), (44.07, 2.6), (xr, 2.6), (xr, 21.8), (43.4, 21.8), (43.4, 30.6), (44.8, 30.6), (44.8, 42.05), (25.7, 42.05), (25.6, 30.4), (27.06, 30.4), (27.06, 21.8), (xl, 21.85)]
    lid(b, FR, ZR, [.25, 0, 0, 0, .25, 0] + [.25] * 9 + [0], "roof_membrane_grey", wall, **kw); b.shadow(*prism_mesh(np.array(FR), 26.0, ZR))
    for x0, x1, out in ((-.4, 9.3, -1), (61.35, 71.05, 1)):
        E = [(x0, -.5), (x1, -.5), (x1, 25.05), (x0, 25.05)]; xm = (x0 + x1) / 2; zt = ze + (x1 - x0) / 2 * m; xa, xc = (0.0, 8.55) if out < 0 else (62.1, 70.6); b.roof(E, z=ze, stages=[stage(pitch=28.5)], gables=(0, 2), mat=SH, tint=STT, caps=False, name="pavilion"); [below(b, [(p, -.5), (q_, -.5), (q_, 25.05), (p, 25.05)], [], ze - .3, WH, 90) for p, q_ in ((x0, xa), (xc, x1))]
        edge(b, E, ze - .3, ze + .02, WH, sides=(1, 3)); up = lambda x: ze + min(x - x0, x1 - x) * m
        for yw, yo, s, mt, ti in ((.05, -.5, 1, wall, wt), (24.57, 25.05, -1, "siding_grey", 40)):
            v = [(xa, yw, 31.2), (xc, yw, 31.2), (xc, yw, up(xc) - .06), (xm, yw, zt - .06), (xa, yw, up(xa) - .06)]; b.poly(v if s > 0 else v[::-1], mt, tint=ti); y0, y1 = sorted((yw - .02 * s, yo)); b.box(x0, x1, y0, y1, 30.9, 31.22, WH, skip="", bevel=0); b.box(x0 + .16, x1 - .16, y0 + .12 * (s > 0), y1 - .12 * (s < 0), 30.68, 30.9, WH, skip="T", bevel=0, lod=MID)
            for e, t in ((x0, 1), (x1, -1)):                                                                                              # raking cornices, cut level where they meet the level one
                k = t * .12 / m; v = [(e, yo, ze - .3), (e + k, yo, ze - .3), (xm, yo, zt - .42), (xm, yo, zt), (e, yo, ze)]; b.poly(v if t * s > 0 else v[::-1], WH); v = [(e + k, yw, ze - .3), (xm, yw, zt - .42), (xm, yo, zt - .42), (e + k, yo, ze - .3)]; b.poly(v if t * s > 0 else v[::-1], WH, tint=80, lod=MID)
        with b.at(xm, .04, 32.35) as p: t = np.radians(np.arange(0, 360, 30)); p.poly([(.5 * np.cos(a), -.02, .5 * np.sin(a)) for a in t], "louver", tint=50, lod=MID); [p.quad((.66 * np.cos(a), -.05, .66 * np.sin(a)), (.66 * np.cos(e), -.05, .66 * np.sin(e)), (.5 * np.cos(e), -.05, .5 * np.sin(e)), (.5 * np.cos(a), -.05, .5 * np.sin(a)), ST, lod=MID) for a, e in zip(t, np.r_[t[1:], t[0] + 2 * np.pi])]
        xo, ym, hw = (x0, 11.9, 1.75) if out < 0 else (x1, 11.9, 1.75); zg = ze + hw * .98; xi = xo - out * (zg - ze) / m; tri = lambda *v: b.poly(v if out < 0 else v[::-1], SH, tint=STT)                    # small gable over the side entrance
        tri((xo, ym, zg), (xo, ym - hw, ze), (xi, ym, zg)); tri((xo, ym + hw, ze), (xo, ym, zg), (xi, ym, zg)); v = [(xo - out * .02, ym + hw, ze - .3), (xo - out * .02, ym - hw, ze - .3), (xo - out * .02, ym - hw, ze), (xo - out * .02, ym, zg - .05), (xo - out * .02, ym + hw, ze)]; b.poly(v if out < 0 else v[::-1], wall, tint=wt)
        for ya, yc in ((ym - hw, ym), (ym + hw, ym)): b.quad(*[(xo + out * .03, *w) for w in (((ya, ze - .22), (yc, zg - .24), (yc, zg + .03), (ya, ze + .03))[::1 if (ya < yc) == (out > 0) else -1])], WH)
    for f in F["right"]:                                                                                                                       # behind, the wall of the left pavilion stands farther out than the edge of its roof: the slope runs on over it
        if f.L < 3 and abs(f.point(1)[0] - 9.9) < .1: f.z1 = 30.82
    for f in F["rear"]:
        if f.point(1)[0] < 9.9 and 24 < f.point(1)[1] < 25: f.z1 = 30.9                                                                        # hidden behind the cornice of the gable
    zo = ze - .72 * m; b.quad((10.02, 21.85, zo), (10.02, 25.05, zo), (9.3, 25.05, ze), (9.3, 21.85, ze), SH, tint=STT); b.box(9.86, 10.02, 21.85, 25.05, zo - .2, zo - .005, WH, skip="T", bevel=0); b.poly([(10.02, 25.05, zo - .2), (9.3, 25.05, zo - .2), (9.3, 25.05, ze), (10.02, 25.05, zo)], WH); b.quad((9.3, 25.05, zo - .2), (10.02, 25.05, zo - .2), (10.02, 24.5, zo - .2), (9.3, 24.5, zo - .2), WH, tint=90, lod=MID)
    for x0, x1, k in ((xl, 8.56, 1), (62.09, xr, -1)):                                                                                     # the parapet runs on over the slope of the pavilion
        for y, s in ((2.75, 1), (21.85, -1)): up = lambda x: ze + ((9.3 - x) if k > 0 else (x - 61.35)) * m; xe = 9.92 if s < 0 and k > 0 else x1; v = [(x0, y, up(x0) - .05), (xe, y, up(xe) - .05), (xe, y, ZP), (x0, y, ZP)]; b.poly(v if s > 0 else v[::-1], wall, tint=wt)
    M = b.roof([(26.9, 1.58), (43.8, 1.58), (43.8, 13.03), (26.9, 13.03)], z=ZR, stages=[stage(pitch=40.5)], pitches={0: 40.5, 2: 42.9}, gables=(1, 3), mat=SH, tint=STT, caps=False, name="middle"); prof = [(2.7, 33.5), (5.9, 36.24), (8.7, 36.58), (13.2, 32.42)]; zs = lambda y: float(np.interp(y, [2.7, 5.9, 8.7, 13.2], [33.5, 36.24, 36.58, 32.42]))
    for xo, xi, s in ((26.64, 27.05, -1), (44.07, 43.66, 1)):                                                                                # gable walls with stone copings and chimneys
        v = [(xo, 13.2, 32.0), (xo, 2.7, 32.0)] + [(xo, y, z) for y, z in prof]; b.poly(v if s < 0 else v[::-1], wall, tint=wt); v = [(xi, 1.6, 32.1), (xi, 13.2, 32.1)] + [(xi, y, z) for y, z in prof[::-1]] + [(xi, 1.6, 33.5)]; b.poly(v if s < 0 else v[::-1], wall, tint=wt); b.quad(*[(x, 13.2, z) for x, z in ((max(xo, xi), 32.0), (min(xo, xi), 32.0), (min(xo, xi), 32.42), (max(xo, xi), 32.42))], wall, tint=wt)
        for (ya, za), (yc, zc) in ((prof[0], prof[1]), (prof[2], prof[3])): xa = max(xo, xi) + .06; slope_box(b, (xa, ya, za + .14), (xa, yc, zc + .14), (-abs(xo - xi) - .12, 0), .16, ST)
        b.box(min(xo, xi) - .06, max(xo, xi) + .06, 1.85, 2.72, 33.5, 33.64, ST, skip="", bevel=0); cx0, cx1 = (26.62, 28.12) if s < 0 else (42.58, 44.09); b.box(cx0, cx1, 5.9, 8.7, 34.6, 38.15, wall, skip="DT", tint=wt, bevel=0); b.box(cx0 - .09, cx1 + .09, 5.81, 8.79, 38.15, 38.5, ST, skip="", bevel=.03)
        with b.at(xo + s * .025, 7.3, 37.05, rot=90 * s) as p: p.quad((-1.0, 0, 0), (1.0, 0, 0), (1.0, 0, .72), (-1.0, 0, .72), "shadow_void", lod=MID); [p.box(-1.0, 1.0, -.05, 0, v, v + .06, "bronze_dark", skip="B", bevel=0, lod=FINE) for v in (.14, .34, .54)]
    b.shadow(*prism_mesh(np.array([(26.64, 3.2), (44.07, 3.2), (44.07, 11.5), (26.64, 11.5)]), 32.0, 35.4)); b.quad((43.66, 1.77, 32.2), (27.05, 1.77, 32.2), (27.05, 1.77, 33.5), (43.66, 1.77, 33.5), wall, tint=wt); b.box(26.56, 44.15, 1.29, 1.85, 33.5, 33.66, ST, skip="", bevel=.02)
    # ------------------------------------------------------------ pediment over the entrance, cornices, corner stones
    H = 3.5; za, zt = 34.08, 35.76; ya, yt = [1.58 + (z - ZR) / .854 for z in (za, zt)]; b.box(C - 3.15, C + 3.15, 1.25, 1.8, 33.5, 34.0, wall, skip="DT", tint=wt, bevel=0); b.poly([(C - 3.15, 1.25, 33.98), (C + 3.15, 1.25, 33.98), (C, 1.25, zt - .12)], wall, tint=wt)
    b.quad((C - H, .8, za), (C, .8, zt), (C, yt, zt), (C - H, ya, za), SH, tint=STT); b.quad((C, .8, zt), (C + H, .8, za), (C + H, ya, za), (C, yt, zt), SH, tint=STT)
    for s in (-1, 1):
        p0, p1 = np.array([C - H, .8, za]), np.array([C, .8, zt]); p0, p1 = (p0, p1) if s < 0 else (np.array([C, .8, zt]), np.array([C + H, .8, za])); d = np.array([0, 0, .4]); u = np.array([0, 0, .03]); b.quad(p0 - d, p1 - d, p1 + u, p0 + u, WH); k = np.array([0, .47, 0]); b.quad(p0 - d + k, p1 - d + k, p1 - d, p0 - d, WH, tint=80, lod=MID)
        v = [(C + s * H, ya, za - .4), (C + s * H, .8, za - .4), (C + s * H, .8, za), (C + s * H, ya, za)]; b.poly(v if s < 0 else v[::-1], WH); b.box(*sorted((C + s * 3.16, C + s * 3.95)), 1.27, 1.6, 33.66, 34.0, ST, skip="D", bevel=.05, lod=MID)
    def cornice(f, u0, u1, z, big, dent):
        with f.on(0, 0) as p:
            p.box(u0, u1, -.36 * big, .02, z, z + .27, WH, skip="B", bevel=0, lod=MID); p.box(u0 - .38 * big * (u0 < .01), u1 + .38 * big * (u1 > f.L - .01), -.75 * big, .02, z + .27, z + .66, WH, skip="B", bevel=.03, lod=MID); p.quad((u0, -.75 * big, z + .665), (u1, -.75 * big, z + .665), (u1, 0, z + .9), (u0, 0, z + .9), "aluminium", tint=170); p.poly([(u0, 0, z + .66), (u0, -.75 * big, z + .665), (u0, 0, z + .9)], WH, lod=MID); p.poly([(u1, -.75 * big, z + .665), (u1, 0, z + .66), (u1, 0, z + .9)], WH, lod=MID)
            p.quad((u0, -.75 * big, z), (u1, -.75 * big, z), (u1, -.75 * big, z + .66), (u0, -.75 * big, z + .66), WH, lod=FAR)
            if dent: [p.box(x - .08, x + .08, -.5 * big, -.36 * big, z + .06, z + .25, WH, skip="BT", bevel=0, lod=FINE) for x in np.arange(u0 + .14, u1 - .05, .3)]
    cornice(wingL, 0, wingL.L, 31.1, 1.0, False); cornice(wingR, 0, wingR.L, 31.1, 1.0, False); u = lambda x: x - 26.64; cornice(mid, 0, u(C - 2.85), 31.2, 1.0, True); cornice(mid, u(C + 2.85), mid.L, 31.2, 1.0, True)
    for f in F["left"] + F["right"]:
        if f.L < 1.5 and 26 < f.point(.5)[0] < 45: cornice(f, 0, f.L, 31.2, 1.0, False)
    outer = [f for f in B.w if f is endL or f is endR or f is wingL or f is wingR or f is mid or f.point(f.L / 2)[0] < .1 or f.point(f.L / 2)[0] > 70.5 or f.dir[0] < -.9 and f.point(1)[1] > 24 and f.point(1)[1] < 25]; inner = [f for f in F["left"] + F["right"] if f.L < 3 and f.point(1)[1] < 3]
    B.w.band(27.9, P.belt(.22, .06), ST, sides=outer + inner); B.w.band(22.42, P.belt(.36, .07), ST, sides=outer + inner)
    def stones(f, us):
        with f.on(0, 0) as p: [p.box(u - .38, u + .38, -.055, 0, z, z + .5, wall, skip="BD", tint=min(255, int(wt) + 8), bevel=0, lod=FINE) for u in us for z in np.arange(22.95, 30.7, .62) if abs(z + .25 - 28.0) > .4]
    stones(mid, (.4, mid.L - .4)); [stones(f, (.4, f.L - .4)) for f in (endL, endR)]
    # ------------------------------------------------------------ windows
    def put(f, op, u, z, fl):
        x0, x1, v0, v1 = op.bounds()
        if u + x0 < .15 or u + x1 > f.L - .15 or not g.free(f, u + x0, u + x1, z + v0, z + v1, .1) or float(f.gr[g.over(f, u + x0, u + x1)].max()) > z - .08: return False
        f.put(op, u, z, use="classroom", floor=fl); g.reserve(f, u + x0, u + x1, z + v0, z + v1); return True
    S, T, LS, LT = sash(1.12, 2.75), sash(3.8, 2.75, 3), sash(1.12, 1.12, rows=2), sash(3.8, 1.12, 3, rows=2)
    for f in (wingL, wingR):
        for o in (0.0, 9.58):
            for u, a, low in ((1.06, S, LS), (4.23, T, LT), (7.4, S, LS)): put(f, a, u + o, 28.13, 27.3); put(f, a, u + o, 23.85, 23.05); put(f, low, u + o, 21.28, 20.4)
    ar = Window(1.3, 2.8, Sash(4, 2, 3), shape="round", fan=Fan(), depth=.14, mat=WH, frame=.07, surround=(P.flat(.16, .05), ST), key=dict(w=.2, h=.34, out=.05, mat=ST), sill=dict(h=.13, out=.07, ext=.1, mat=ST)); rc = sash(1.3, 2.7, cols=4, lintel=dict(h=.42, ext=.14, out=.03, mat=ST, splay=.12), key=dict(w=.2, h=.46, out=.05, mat=ST))
    for x in (29.1, 31.73, 2 * C - 31.73, 2 * C - 29.1): put(mid, ar, u(x) if callable(u) else x - 26.64, 28.13, 27.3); put(mid, rc, x - 26.64, 23.85, 23.05)
    c = C - 26.64; big = Window(1.5, 2.75, Sash(4, 2, 3), shape="round", fan=Fan(), depth=.2, mat=WH, frame=.08, surround=(P.flat(.34, .09), ST), key=dict(w=.26, h=.5, out=.1, mat=ST), sill=dict(h=.13, out=.07, ext=.1, mat=ST)); put(mid, big, c, 28.2, 27.3); put(mid, Window(1.05, 1.05, Fixed(3, 3), shape="circle", depth=.12, mat=WH, surround=(P.flat(.2, .06), ST)), c, 31.95, 31.4)
    mid.put(Window(1.9, 2.1, Fixed(3, 1), shape="round", fan=Fan(), depth=.3, mat="bronze_dark", surround=(P.flat(.2, .1), ST), key=dict(w=.26, h=.42, out=.16, mat=ST)), c, 24.02, use="hall", floor=23.05)
    with mid.on(c, 0) as p:
        t = np.radians(np.linspace(90, 0, 9)); A = [(.95 * np.cos(a), 25.17 + .95 * np.sin(a)) for a in t] + [(.95, 23.95)]
        for s in (-1, 1):
            for (xa, za), (xc, zc) in zip(A, A[1:]): v = [(s * xa, -.05, za), (s * xc, -.05, zc), (s * 1.9, -.05, zc), (s * 1.9, -.05, za)]; p.poly(v if s > 0 else v[::-1], ST, lod=MID)
            v = [(0, -.05, 26.12), (s * 1.9, -.05, 26.12), (s * 1.9, -.05, 26.7), (0, -.05, 26.7)]; p.poly(v if s > 0 else v[::-1], ST, lod=MID)
    with mid.on(c, 0) as p:                                                                                                                   # stone porch: two columns with an entablature, the window above between scrolls
        for s in (-1, 1):
            p.box(s * 1.95 - .32, s * 1.95 + .32, -.62, 0, 20.9, 22.5, ST, skip="BD", bevel=.02, lod=MID, collide=True); p.box(s * 1.95 - .3, s * 1.95 + .3, -.58, 0, 26.35, 26.7, ST, skip="B", bevel=.02, lod=MID); v = [(s * 1.12, -.1, 28.15), (s * 1.75, -.1, 28.15), (s * 1.62, -.1, 28.6), (s * 1.3, -.1, 29.1), (s * 1.12, -.1, 30.2)]; p.poly(v if s > 0 else v[::-1], ST, lod=MID)
        p.box(-2.35, 2.35, -.62, 0, 26.7, 27.4, ST, skip="B", bevel=.02); p.box(-2.55, 2.55, -.8, 0, 27.4, 27.72, ST, skip="B", bevel=.04); p.box(-1.3, 1.3, -.2, 0, 31.05, 31.28, ST, skip="B", bevel=.03, lod=MID); p.box(-.75, .75, -.66, -.6, 26.8, 27.3, "limestone", skip="B", tint=100, bevel=.02, lod=FINE)
    for s in (-1, 1): X = b.campus if False else None; round_stack(b, C + s * 1.95, 1.05, [(22.5, .27), (22.65, .27), (22.65, .22), (26.15, .185), (26.15, .25), (26.35, .25)], ST, n=14, mouth=ST)
    cupola(b, 35.39, 7.25, 34.6)
    for f in F["rear"]:                                                                                                                        # rows of windows of the class rooms behind
        x, y = f.point(f.L / 2)
        if 21 < y < 22.5 and f.L > 12:
            L, n = (13.2, 5) if x < 30 else (15.0, 6); x0 = 9.95 if x < 30 else 46.75; L = min(L, 61.85 - x0) if x > 30 else L; w = (L - .35) / 2; op = sash(w - .1, 2.7, n, cols=2, rows=1)
            for z, fl in ((28.2, 27.3), (24.0, 23.1), (19.85, 19.0)): [put(f, op, f.u_of(x0 + w / 2 + k * (w + .3), y), z, fl) for k in (0, 1)]; put(f, sash(.95, 1.7), f.u_of(25.1 if x < 30 else 45.0, y), z + 1.0, fl)
    for f in F["left"] + F["right"]:
        x, y = f.point(f.L / 2)
        if f.L > 20:
            op = sash(7.5, 2.75, 6, cols=2, rows=1); [put(f, op, f.u_of(x, yy), z, fl) for yy in (4.95, 19.0) for z, fl in ((28.13, 27.3), (23.85, 23.05))]; [put(f, sash(1.12, 2.4), f.u_of(x, 11.9), z, fl) for z, fl in ((28.13, 27.3), (23.95, 23.05))]
            low = float(f.gr.max()) + .15; low < 20.6 and [put(f, sash(7.5, 2.3 if low < 20 else 1.6, 6, cols=2, rows=1), f.u_of(x, yy), 20.0 if low < 20 else 20.65, 19.0) for yy in (4.95, 19.0)]
        elif y > 22 and f.L > 8: [put(f, sash(1.25, 2.7, cols=2, rows=1), v, z, fl) for v in np.arange(1.7, f.L - 1, 2.7) for z, fl in ((28.0, 27.3), (23.8, 23.05), (19.7, 19.0))]
    back = max((f for f in F["rear"] if f.point(1)[1] > 40), key=lambda f: f.L)
    with back.on(back.L / 2 + .35, 0) as p: p.box(-1.0, 1.0, -.62, 0, float(back.gr.min()) - .4, 32.75, wall, skip="D", top=ST, tint=wt, bevel=0)                                                          # chimney breast of the deep wing
    # ------------------------------------------------------------ rain pipes in the corners of the front
    for f, us in ((wingL, (wingL.L - .22,)), (wingR, (.22,)), (wingL, (.22,)), (wingR, (wingR.L - .22,))):
        for v in us:
            zg = float(f.gr[g.over(f, v - .1, v + .1)].min())
            with f.on(v, 0) as p: p.box(-.06, .06, -.16, -.04, zg - .1, 30.6, "paint_grey", skip="BD", bevel=0, lod=MID); p.box(-.16, .16, -.26, 0, 30.6, 31.05, "paint_grey", skip="B", bevel=.02, lod=MID)
    b.foot_ok = True; b.note("Front after photographs, rear walls after slanting aerial photographs; the outer sides of the pavilions and the sides of the deep wing are a guess in the same manner. The real entrance is up a flight of outer stairs.")


def panels(f, u0, u1, z0, z1, mat, tint=None, *, out=.08, lod=ALL):
    """Cladding before a wall: one flat field with its narrow top edge."""
    with f.on(0, 0) as p: p.box(u0, u1, -out, 0, z0, z1, mat, skip="BLR", tint=tint, bevel=0, lod=lod)


def streaks(b, z, lines, mat, tint, *, wide=.3, rim=(.6, 2.4)):
    """Dirty lines along the valleys between the drains of a flat roof at height z, cut into the roof itself, so that nothing lies on top of anything. lines: (x0, y0, x1, y1), the first end at the drain, where the
    line is widest. The rest of the roof gets lines of corners inside its rim, so that the shade of the parapets stays there."""
    from kit.mesh import MAT, Geo
    from kit.roofjson import _pieces
    rr = np.random.default_rng(11); S = []
    for x0, y0, x1, y1 in lines:
        a, c = np.array([x0, y0], float), np.array([x1, y1], float); d = c - a; l = np.hypot(*d); d /= l; m = np.array([-d[1], d[0]]); t = np.array([-.02, .3, .68, 1.0]); w = wide * np.array([1.0, 1.15, .95, .4]); o = (rr.random((4, 2)) - .5) * .13; k = np.array([0, 1, .8, 0]) * (rr.random() - .5) * .7
        S.append(Polygon([a + d * l * q + m * (h + u + e) for q, u, e, h in zip(t, w, o[:, 0], k)] + [a + d * l * q + m * (h - u - e) for q, u, e, h in zip(t[::-1], w[::-1], o[::-1, 1], k[::-1])]).buffer(0))
    S = shapely.union_all(S).buffer(0)
    for lv, zones in ((0, rim), (1, rim[1:])):
        g = b.geo[lv]; n = Geo(); hit = 0
        for P, N, T, E, I in _pieces(g):
            if len(I) and np.ptp(P[:, 2]) < 1e-6 and abs(P[0, 2] - z) < .02 and N[0, 2] > .99 and np.ptp(P[:, :2], 0).min() > 8:
                whole = shapely.union_all(shapely.polygons(P[I][..., :2])).buffer(0); F = np.linalg.lstsq(np.c_[P[:, :2], np.ones(len(P))], T, rcond=None)[0]; cut = S.intersection(whole.buffer(-.1)); parts, inner = [], whole; hit += 1
                for e in zones: i = whole.buffer(-e, join_style="mitre", mitre_limit=2).simplify(.12); parts.append((inner.difference(i), None)); inner = i
                for q, own in [(v.difference(cut), None) for v, _ in parts + [(inner, None)]] + [(cut, (MAT[mat], tint))]:
                    V = [np.array(t.exterior.coords)[:3] for u in getattr(q, "geoms", [q]) if u.geom_type == "Polygon" and u.area > .01 for t in shapely.constrained_delaunay_triangles(u).geoms if t.area > 1e-5]
                    if not V: continue
                    V = np.array(V); V = np.where((np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]) < 0)[:, None, None], V[:, ::-1], V); W, j = np.unique(np.round(V.reshape(-1, 2), 5), axis=0, return_inverse=True); e = np.repeat(E[:1], len(W), 0)
                    if own: e[:, 0], e[:, 1] = own
                    n.add(np.c_[W, np.full(len(W), P[0, 2])], np.repeat(N[:1], len(W), 0), np.c_[W, np.ones(len(W))] @ F, e, j.reshape(-1, 3))
            else: n.add(P, N, T, E, I)
        assert hit, f"no flat roof at {z} in stage {lv}"
        b.geo[lv] = n


@special("way/236932644")
def fan_house(g):
    """Fan-shaped office house west of Clifton Road (way 236932644): five storeys, a slanting west side with bands of green glass between white metal, a curved glass corner, a blank front of pale stone and beside it a blade wall
    that cuts through the whole house and stands 6 m above the roof; behind the blade a small tower whose white roof falls to the front. Plan and all heights from the lidar of 2018 (cells of 1 m), the bands of the west side, the pale base
    and the colours from the aerial photographs of 2023 and 2025; the east side is mostly pale wall in 2019 and 2021, its windows and the whole rear are a guess."""
    b, q = g.b, g.sp; b.thrift = "far"; g.roofs = lambda: None; q["window"] = None; q["bands"] = NO_BELT; B = g.shell("base"); wall, wt = q["wall"][0]["mat"], q["wall"][0]["tint"]; q["plinth"] = dict(q["plinth"], mat=wall); GR, WH, GL = "roof_gravel", "metal_panel_light", "glass_teal"
    ZR, ZP, FL = 40.65, 41.2, (17.9, 22.65, 27.15, 31.65, 36.1); B.w.thrift = True
    for f in B.w: f.z1 = ZP
    recorded_doors(g, 2.0); F = list(B.w); west = max((f for f in F if f.dir[1] < -.9), key=lambda f: f.L); east = max((f for f in F if f.dir[1] > .9), key=lambda f: f.L); front = max((f for f in F if f.dir[0] > .9 and f.point(1)[1] < 3), key=lambda f: f.L); rear = max((f for f in F if f.dir[0] < -.9), key=lambda f: f.L); bow = [f for f in F if 14 < f.point(f.L / 2)[0] < 23 and f.point(f.L / 2)[1] < 9 and f.L < 2.2 and f.point(f.L / 2)[0] < 22.7]; ret = next(f for f in F if f.point(f.L / 2)[1] > 9 and f.point(f.L / 2)[0] < 14.3 and f.dir[0] > .9)
    # ------------------------------------------------------------ roof, blade, tower
    xl = lambda y: 23.55 - .222 * y; xr = lambda y: 25.25 - .222 * y; T = [(xr(14.4), 14.4), (27.95, 14.4), (28.0, 22.95), (xr(22.95), 22.95)]; S = [(xr(4.1), 4.1), (26.75, 4.1), (27.1, 14.4), (xr(14.4), 14.4)]; A = [(xl(1.3), 1.3), (xr(1.3), 1.3), (xr(22.95), 22.95), (xl(22.95), 22.95)]
    terrace(b, B.w.pts, [T, S, [(xl(2.31), 2.31), (xr(2.24), 2.24), (xr(22.95), 22.95), (xl(22.95), 22.95)]], ZR, ZP - ZR, GR, wall, thick=.95, tint=wt, rtint=12, cap="concrete_white", ctint=190, lip=.05, drop=.16, skirt="roof_membrane_grey", stint=140)
    P, Q = ((12.3, 58.0), (15.5, 43.8), (17.55, 32.6)), ((28.7, 58.6), (27.75, 44.7), (27.35, 32.5))                          # six drains, the lines as in the aerials of 2019, 2021, 2023 and 2025
    ends = (((8.4, 67.0), (12.8, 65.8), (10.8, 51.4), (16.6, 50.6)), ((10.7, 50.8), (16.3, 50.2), (14.5, 37.4), (17.6, 41.0)), ((14.3, 37.6), (19.4, 37.4), (16.5, 25.0), (21.2, 24.8))), (((26.6, 65.4), (30.4, 63.8), (26.2, 51.2), (31.2, 52.2)), ((26.2, 51.0), (30.4, 49.8), (25.4, 40.4), (30.2, 39.2)), ((25.4, 37.2), (29.8, 37.8), (24.6, 24.6), (28.6, 24.8)))
    streaks(b, ZR, [(*a, *c) for D, L in zip((P, Q), ends) for a, e in zip(D, L) for c in e], "roof_gravel_dark", 172)
    zs = lambda y: 40.62 + (y - 4.1) * .533; zt = 46.87; BM, BT = "zinc_panel", 120
    b.quad((*A[3], ZR - .1), (xl(3.71), 3.71, ZR - .1), (xl(3.71), 3.71, zt), (*A[3], zt), BM, tint=BT); b.quad((xl(3.71), 3.71, 15.8), (*A[0], 15.8), (*A[0], zt), (xl(3.71), 3.71, zt), BM, tint=BT)                    # left face of the blade: at its tip down to the ground
    b.quad((*A[0], 15.8), (xl(1.3) + .62, 1.3, 15.8), (xl(1.3) + .62, 1.3, 21.2), (*A[0], 21.2), wall, tint=wt); b.quad((*A[0], 21.2), (*A[1], 21.2), (*A[1], zt), (*A[0], zt), wall, tint=wt)
    b.quad((xl(1.3) + .62, 1.3, 15.8), (xl(2.3) + .62, 2.32, 15.8), (xl(2.3) + .62, 2.32, 21.2), (xl(1.3) + .62, 1.3, 21.2), wall, tint=wt); b.quad((xl(1.3) + .62, 1.3, 21.2), (xl(2.3) + .62, 2.32, 21.2), (xr(2.3), 2.32, 21.2), (*A[1], 21.2), wall, tint=60)
    b.quad((*A[1], 21.2), (xr(2.24), 2.24, 21.2), (xr(2.24), 2.24, zt), (*A[1], zt), wall, tint=wt); b.quad((xr(2.24), 2.24, ZR - .1), (*A[2], ZR - .1), (*A[2], zt), (xr(2.24), 2.24, zt), wall, tint=wt); b.quad((*A[2], ZR - .1), (*A[3], ZR - .1), (*A[3], zt), (*A[2], zt), wall, tint=wt); b.poly([(*p, zt) for p in A], "concrete_white", tint=170)
    b.shadow(*prism_mesh(np.array(A), 16.0, zt)); b.collide_quad((*A[3], 15.8), (*A[0], 15.8), (*A[0], 20.0), (*A[3], 20.0)) if hasattr(b, "collide_quad") else None
    t = block(b, T, ZR - .1, 45.2, .55, GR, WH, name="tower", tint=150, rtint=12, thick=.3, cap="concrete_white", ctint=190, skirt="roof_membrane_grey", stint=140); dress(g, t)
    b.quad((*S[0], zs(4.1)), (*S[1], zs(4.1)), (27.06, 13.3, zs(13.3)), (xr(13.3), 13.3, zs(13.3)), "metal_seam_white", tint=215, uv="roof") if False else b.quad((*S[0], zs(4.1)), (*S[1], zs(4.1)), (27.06, 13.3, zs(13.3)), (xr(13.3), 13.3, zs(13.3)), "metal_seam_white", tint=215)
    b.quad((xr(13.3), 13.3, zs(13.3)), (27.06, 13.3, zs(13.3)), (*S[2], zs(13.3)), (*S[3], zs(13.3)), "concrete_white", tint=190); b.poly([(*S[1], ZR - .1), (*S[2], ZR - .1), (*S[2], zs(13.3)), (27.06, 13.3, zs(13.3)), (*S[1], zs(4.1))], WH, tint=150); b.quad((*S[0], ZR - .1), (*S[1], ZR - .1), (*S[1], zs(4.1)), (*S[0], zs(4.1)), WH, tint=150); b.shadow(*prism_mesh(np.array([S[0], S[1], S[2], S[3]]), 40.0, 43.2))
    # ------------------------------------------------------------ the slanting side and the bow: glass between white metal over a pale base
    def white(f, u0, u1, top=True):
        for z0, z1 in ((27.0, 27.75), (29.75, 32.2), (34.25, 36.65), (38.7, ZP - .17)): panels(f, u0, u1, z0, z1, WH, 175)
    for z0, h in ((27.75, 2.0), (32.2, 2.05), (36.65, 2.05)):
        ribbon(west, .5, west.L - .5, z0, h, n=1, step=1.52, mat="aluminium", glass=GL, depth=.22, g=g, seen=False)
        with west.on(0, z0 + h) as p: p.box(.2, west.L - .2, -.82, -.08, .06, .15, "aluminium", skip="B", tint=150, bevel=0); [p.box(u - .03, u + .03, -.78, -.08, -.12, .06, "aluminium", skip="BT", bevel=0, lod=FINE) for u in np.arange(1.0, west.L, 3.04)]
        for f in bow: ribbon(f, .04, f.L - .04, z0 - .3, h + 1.15, n=1, step=1.0, rows=2, mat="aluminium", glass=GL, depth=.12, g=g, seen=False)
    white(west, 0, west.L)
    for f in bow: [panels(f, -.03, f.L + .03, z0, z1, WH, 175, lod=ALL if i in (0, 3) else ALL) for i, (z0, z1) in enumerate(((27.0, 27.4), (30.7, 31.85), (35.2, 36.3), (39.65, ZP - .17)))]
    with west.on(0, 40.1) as p:                                                                                                            # eyebrow at the roof: a bar carried on short arms, light falls through
        p.box(.1, west.L - .1, -.95, -.78, 0, .16, "aluminium", skip="", tint=160, bevel=0); [p.box(u - .22, u + .22, -.78, -.08, .02, .13, "aluminium", skip="FB", tint=160, bevel=0, lod=MID) for u in np.arange(.8, west.L - .4, 1.52)]
    panels(ret, 0, ret.L, 27.0, ZP - .17, WH, 175); joints(west, np.arange(3.04, west.L - 1, 3.04), (22.65,), z=(float(west.gr.min()), 27.0), far="stucco_taupe"); [joints(f, (), (22.65,), far="stucco_taupe") for f in bow]
    def slot(f, u, z, w, h, fl, cols=1, mat="aluminium"):
        if u - w / 2 < .3 or u + w / 2 > f.L - .3 or float(f.gr[g.over(f, u - w / 2, u + w / 2)].max()) > z - .3 or not g.free(f, u - w / 2, u + w / 2, z, z + h, .3): return
        f.put(Curtain(w, h, cols=cols, rows=1, mat=mat, glass=GL, depth=.2), u, z, use="office", floor=fl); g.reserve(f, u - w / 2, u + w / 2, z, z + h)
    for u in np.arange(4.56, west.L - 2, 6.08): slot(west, u, 23.7, 1.5, 1.5, 22.65); slot(west, u + 1.52, 19.0, 1.5, 1.5, 17.9)
    # ------------------------------------------------------------ front: blank stone, glass only at the entrance; east side and rear
    joints(front, np.arange(3.9, front.L - .5, 1.9), np.arange(21.2, 40.9, 2.24), z=(21.2, ZP - .2), far="stucco_taupe"); slot(front, 7.9, 17.9, 4.6, 2.9, 17.0, 3)
    with front.on(0, 0) as p: p.box(.85, 11.0, -1.5, 0, 20.75, 21.05, WH, skip="B", tint=150, bevel=.02)                                      # canopy over the entrance
    for u in np.arange(3.1, east.L - 2, 4.55):
        for k, fl in enumerate(FL): slot(east, u, fl + .85, 1.15, 2.1, fl); slot(east, u + 1.35, fl + .85, 1.15, 2.1, fl)
    joints(east, np.arange(1.6, east.L - 1, 4.55), FL[1:], far="stucco_taupe")
    for fl in FL[2:]: ribbon(rear, 3.0, rear.L - 3.0, fl + .6, 2.05, n=3, pier=1.6, step=1.52, mat="aluminium", glass=GL, depth=.2, g=g, seen=False)
    for u in np.arange(4.0, rear.L - 2, 4.56): slot(rear, u, FL[1] + .85, 1.5, 1.9, FL[1])
    joints(rear, (2.2, rear.L - 2.2), FL[1:], far="stucco_taupe")
    # ------------------------------------------------------------ flat roof on posts before the east side
    Y = 20.6; C = [(35.95, Y - .2), (38.95, Y + .2), (40.0, 25.7), (36.35, 26.1)]; zc = 22.78; b.poly([(*p, zc) for p in C], "roof_tpo", tint=130); below(b, C, [], zc - .5, WH, 130); edge(b, C, zc - .5, zc, WH, 170, sides=(0, 1, 2)); b.shadow(*prism_mesh(np.array(C), zc - .5, zc)); b.box(37.1, 38.2, 20.9, 23.4, zc, zc + .75, WH, skip="D", tint=150, bevel=.03)
    for x, y in ((38.6, 21.3), (39.5, 25.2)): b.box(x - .16, x + .16, y - .16, y + .16, float(b.ground(x, y)) - .4, zc - .45, "aluminium", skip="TD", bevel=0, collide=True)
    b.foot_ok = True; b.note("The bands of the west side, the pale base and front, the blade and all roofs are measured or seen from the air; the windows of the pale base, the east side and the whole rear are a guess. A raised foot bridge that reaches the rear west corner at 22.7 m is not built.")


@special("way/236932648")
def goods_house(g):
    """Goods house behind the fan-shaped office house (way 236932648): a long hall with a curved rear wall, before it a lower office wing and a dock wing with a flat canopy on both sides, where trucks stand in every aerial photograph.
    Plan, roofs, parapets and canopies from the lidar of 2018; pale walls from the aerial photographs of 2023; windows, shutters and joints are a guess."""
    b, q = g.b, g.sp; b.thrift = "far"; g.roofs = lambda: None; q["window"] = None; q["bands"] = NO_BELT; M, D, W = g.shell("base"), g.shell("front"), g.shell("low"); wall, wt = q["wall"][0]["mat"], q["wall"][0]["tint"]; q["plinth"] = dict(q["plinth"], mat=wall)
    RM, RT_, kw = "roof_capsheet", 214, dict(wall=wall, tint=wt, rtint=214, cap="concrete_white", ctint=185, lip=.05, drop=.17, skirt="roof_capsheet", stint=190, across=True)
    up = {"base": [.65, .35, .35, .65, 1.22] + [1.28] * 11 + [1.22], "front": [.7, .7, 0, 0, .7], "low": [.62, .62, .62, 0, 0]}; Z = {"base": 11.42, "front": 11.35, "low": 9.53}
    for s in (M, D, W):
        s.w.thrift = True; r = np.asarray(s.p["ring"], float)
        for f in s.w:
            c = f.point(f.L / 2); d = r - 0; e = np.roll(r, -1, 0) - r; t = np.clip(((c - r) * e).sum(1) / (e * e).sum(1), 0, 1); k = int(np.argmin(np.hypot(*(c - r - e * t[:, None]).T))); f.z1 = Z[s.name] + (up[s.name][k] or .35)
        lid(b, r, Z[s.name], up[s.name], RM, thick=[.95 if u > 1 else .45 for u in up[s.name]], **kw)
    side = lambda s, h: max((f for f in s.w if turn(f.head, h) < 34), key=lambda f: f.L); hd = lambda x, y: float(np.degrees(np.arctan2(*(b.campus(np.array([x, y], float)) - b.campus(np.array([0.0, 0.0]))))) % 360)
    left, right, street = side(D, hd(-1, .1)), side(D, hd(1, -.1)), side(D, hd(-.23, -1)); end, tip = side(M, hd(1, -.2)), side(M, hd(-1, -.35)); arc = [f for f in M.w if f.point(f.L / 2)[1] > 26 and turn(f.head, hd(0, 1)) < 34]
    # ------------------------------------------------------------ dock wing: canopies on both sides, shutters 1.2 m above the yard
    for P in ([(11.2, 13.6), (8.6, 13.75), (7.7, 4.9), (10.25, 4.75)], [(34.33, -1.25), (36.75, -1.15), (38.2, 12.45), (36.1, 12.78)]):
        b.poly([(*p, 9.7) for p in P], RM, tint=214); below(b, P, [], 9.28, "metal_panel_light", 150); edge(b, P, 9.28, 9.7, "metal_panel_light", 185, sides=(0, 1, 2)); b.shadow(*prism_mesh(np.array(P), 9.28, 9.7))
    def dock(f, u, w=2.75):
        gz = float(f.gr[g.over(f, u - w / 2, u + w / 2)].min()); z = gz + 1.18
        if not g.free(f, u - w / 2, u + w / 2, gz, z + 3.05, .2): return
        shutter(f, u, z, w, 2.95, mat="metal_panel_light", tint=140); g.reserve(f, u - w / 2 - .3, u + w / 2 + .3, gz, z + 3.2)
        with f.on(u, z) as p:
            for s in (-1, 1): p.box(s * (w / 2 - .25) - .14, s * (w / 2 - .25) + .14, -.24, 0, -.62, -.08, "rubber" if "rubber" in MAT else "bronze_dark", skip="B", bevel=0, lod=MID); p.box(s * (w / 2 + .32) - .2, s * (w / 2 + .32) + .2, -.32, 0, -.05, 3.1, "bronze_dark", skip="B", tint=60, bevel=0)
            p.box(-w / 2 - .52, w / 2 + .52, -.42, 0, 3.02, 3.5, "bronze_dark", skip="B", tint=60, bevel=0)
    for u in (2.6, 6.5): dock(left, left.L - .4 - u if left.dir[1] > 0 else u)
    for y in (1.6, 5.4, 9.2): dock(right, float(right.u_of(35.2, y)))
    # ------------------------------------------------------------ walls: joints of the panels, windows where offices are likely
    def slot(f, u, z, w, h, fl, cols=2):
        if u - w / 2 < .35 or u + w / 2 > f.L - .35 or float(f.gr[g.over(f, u - w / 2, u + w / 2)].max()) > z - .3 or not g.free(f, u - w / 2, u + w / 2, z, z + h, .3) or not g.open(f, u - w / 2, u + w / 2, z): return
        f.put(Curtain(w, h, cols=cols, rows=1, mat="aluminium", glass="glass_window", depth=.16), u, z, use="office", floor=fl); g.reserve(f, u - w / 2, u + w / 2, z, z + h)
    for f in arc:
        slot(f, f.L / 2, 8.95, 4.4, 1.35, 8.1, 3); slot(f, f.L / 2, 5.95 if f.gr.max() > 4.7 else 5.45, 2.9, 1.5, 4.9)
        joints(f, (.06,), (8.3,), far="stucco_taupe")
    for u in np.arange(2.6, street.L - 3, 4.1): slot(street, u, 8.75, 2.9, 1.4, 8.0); slot(street, u, 5.35, 2.9, 1.5, 4.3) if u < street.L - 6 else None
    joints(street, np.arange(4.65, street.L - 1, 4.1), (8.05,), far="stucco_taupe"); joints(left, (4.55,), (), far="stucco_taupe")
    for u in np.arange(2.2, end.L - 1, 3.9): slot(end, u, 8.95, 2.6, 1.35, 8.1); slot(end, u, 6.35, 2.6, 1.45, 5.4)
    joints(end, np.arange(4.15, end.L - 1, 3.9), (8.3,), far="stucco_taupe"); joints(tip, (tip.L / 3, tip.L * 2 / 3), (8.3,), far="stucco_taupe"); louvre(tip, tip.L * .5, 9.0, 2.2, 1.5)
    for f in W.w:
        if f.L > 6 and f.point(f.L / 2, 1.0)[1] < 20 and turn(f.head, hd(0, -1)) < 95:
            for u in np.arange(1.7, f.L - 1.2, 2.9): slot(f, u, 6.0, 2.3, 1.75, 5.0)
            joints(f, np.arange(3.15, f.L - 1, 2.9), (), far="stucco_taupe")
    b.foot_ok = True; b.note("Plan, roofs, parapets and the two dock canopies are measured (lidar 2018), the pale walls are seen in the aerial photograph of 2023; the shutters at the docks stand where trucks stand in the photographs, all windows and joints are a guess.")


@special("way/51303158")
def drug_store(g):
    """1554 North Decatur Road, the drug store of Emory Village (way 51303158): a long shop under a white flat roof; before it an arcade with a low flat roof, behind that a tall blank front under a heavy moulded cornice that returns 4 m along
    both sides. Heights and depths from the lidar of 2018, mouldings, columns and shop windows from a photograph of the front, the blank right side with its three lamps from the slanting photograph of 2024. The sign is left out."""
    b, q = g.b, g.sp; b.thrift = "far"; g.roofs = lambda: None; q["window"] = None; q["bands"] = NO_BELT; B = g.shell("base"); wall, wt = q["wall"][0]["mat"], q["wall"][0]["tint"]; CR, CT = "stucco_cream", 173; F, R, H, W = B.w; ZR, ZT, ZA = -11.15, -9.05, -11.9
    F.z1, R.z1, H.z1, W.z1 = ZT, -10.7, -10.9, -10.85; F.zone(-99.0, 999.0, CR, CT); X0, X1, Y0, Y1 = -.92, 26.74, 1.85, 48.29
    lid(b, [(X0, Y0 + 1.0), (X1, Y0 + 1.0), (X1, Y1), (X0, Y1)], ZR, [0, .45, .25, .3], "roof_tpo", wall, thick=.55, tint=wt, rtint=150, cap="metal_panel_light", ctint=170, lip=.05, drop=.14, skirt="roof_tpo", stint=140, across=True)
    # ------------------------------------------------------------ the tall front and its cornice
    b.quad((X1, Y0 + 1.0, ZR), (X0, Y0 + 1.0, ZR), (X0, Y0 + 1.0, ZT), (X1, Y0 + 1.0, ZT), "roof_tpo", tint=120); b.quad((X0, Y0, ZT), (X1, Y0, ZT), (X1, Y0 + 1.0, ZT), (X0, Y0 + 1.0, ZT), "metal_panel_light", tint=170)
    for x, s, z in ((X0, 1, W.z1), (X1, -1, R.z1)):
        a, c = sorted((x, x + .55 * s)); b.box(a, c, Y0, 5.8, z, ZT, CR, skip="FDT", tint=CT, bevel=0); b.quad((a, Y0 + 1.0, ZT), (c, Y0 + 1.0, ZT), (c, 5.8, ZT), (a, 5.8, ZT), "metal_panel_light", tint=170)
    prof = ((-9.2, ZT + .02, .4, "metal_panel_light", 160), (-9.5, -9.2, .33, "stucco_white", 150), (-9.76, -9.5, .24, CR, 160), (-9.97, -9.76, .15, CR, 160), (-10.12, -9.97, .08, CR, 160))
    for k, (z0, z1, o, m, t) in enumerate(prof):
        lv = ALL if k in (0, 1) else MID if k == 2 else FINE; b.box(X0 - o, X1 + o, Y0 - o, Y0 + .02, z0, z1, m, skip="B", tint=t, bevel=0, lod=lv); [b.box(*sorted((x - s * o, x)), Y0 + .02, 5.8 + o * .5, z0, z1, m, skip="F" + ("R" if s > 0 else "L"), tint=t, bevel=0, lod=lv) for x, s in ((X0, 1), (X1, -1))]
    # ------------------------------------------------------------ arcade: walk, columns, beam, flat roof; a second small roof at the left side
    E = 27.95; gz = lambda x, y: float(b.ground(x, y))
    for x0, x1 in zip(np.linspace(X0, E, 8)[:-1], np.linspace(X0, E, 8)[1:]):
        z = [max(gz(x, y) for y in (-1.3, -.8, 0.0, 1.6)) + .05 for x in (x0, x1)]; z = [min(v, -15.722) if x < 26 else v for v, x in zip(z, (x0, x1))]; b.quad((x0, -.95, z[0]), (x1, -.95, z[1]), (x1, Y0, z[1]), (x0, Y0, z[0]), "concrete_smooth", tint=140); b.quad((x0, -.95, z[0] - .5), (x1, -.95, z[1] - .5), (x1, -.95, z[1]), (x0, -.95, z[0]), "concrete_smooth", tint=120, lod=MID)
    def roof(x0, x1, y0, y1, skip):
        l, r = x0 + .17 * ("L" not in skip), x1 - .17 * ("R" not in skip); b.quad((x0, y0, ZA + .03), (x1, y0, ZA + .03), (x1, y1, ZA + .03), (x0, y1, ZA + .03), "roof_tpo", tint=120); b.quad((l, y1, -12.62), (r, y1, -12.62), (r, y0 + .17, -12.62), (l, y0 + .17, -12.62), CR, tint=150)
        for z0, z1, o, t in ((-13.0, -12.5, 0, 165), (-12.5, -12.36, .05, 165), (-12.36, -12.2, .1, 165), (-12.2, ZA + .03, .17, 175), (-12.5, -12.2, .06, 165)): b.box(x0 + (.17 - o) * ("L" not in skip), x1 - (.17 - o) * ("R" not in skip), y0 + (.17 - o), y1, z0, z1, CR if z1 < -12 else "stucco_white", skip=skip + "T", tint=t, bevel=0, lod=ALL if z0 in (-13.0, -12.2) else COARSE if (z0, z1) == (-12.5, -12.2) else FINE)
        b.shadow(*prism_mesh(np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]), -13.0, ZA))
    roof(X0, E, -.95, Y0, "B"); roof(-3.45, X0, 1.6, 5.75, "R"); b.quad((E - .17, Y0, -13.0), (X1, Y0, -13.0), (X1, Y0, -12.2), (E - .17, Y0, -12.2), CR, tint=165); b.quad((E, Y0, -12.2), (X1, Y0, -12.2), (X1, Y0, ZA + .03), (E, Y0, ZA + .03), CR, tint=165)
    def column(x, y):
        z = gz(x, y) - .3; b.box(x - .27, x + .27, y - .27, y + .27, z, -13.0, "stucco_white", skip="TD", tint=165, bevel=0, collide=True); b.box(x - .33, x + .33, y - .33, y + .33, z, -15.3 if x > 10 else z + 1.1, "stucco_white", skip="D", tint=165, bevel=0, lod=MID); b.box(x - .37, x + .37, y - .37, y + .37, -13.32, -13.02, "stucco_white", skip="T", tint=170, bevel=0, lod=MID)
    for x in (-.3, 5.1, 10.5, 15.9, 21.3, 27.3): column(x, -.35)
    column(-2.86, 2.2); column(-2.86, 5.3)
    # ------------------------------------------------------------ shop windows behind the arcade, lamps of the blank right side
    for x0, x1 in ((.2, 4.9), (5.4, 10.1), (10.9, 15.6), (16.2, 21.0)):
        w, u = x1 - x0, float(F.u_of((x0 + x1) / 2, Y0)); z = max(-15.35, float(F.gr.max()) + .35)
        if g.free(F, u - w / 2, u + w / 2, z, -13.1): F.put(Curtain(w, .62, cols=8, rows=1, mat="stucco_tan", glass="glass_window", depth=.12), u, -13.74, use="lobby", floor=-15.72); F.put(Curtain(w, -13.78 - z, cols=4, rows=1, mat="stucco_tan", glass="glass_window", depth=.12), u, z, use="lobby", floor=-15.72); g.reserve(F, u - w / 2, u + w / 2, z, -13.1)
    for f, ys in ((R, (7.0, 18.7, 29.7, 41.0)), (W, (9.0, 21.0, 33.0))):
        for y in ys:
            with f.on(float(f.u_of(X0, y)), -13.0) as p: p.box(-.2, .2, -.2, 0, -.14, .14, "bronze_dark", skip="B", bevel=0, lod=MID)
    joints(R, np.arange(6.1, R.L - 2, 7.6), (), z=(-15.6, -10.9), far="stucco_taupe"); joints(W, np.arange(6.1, W.L - 2, 7.6), (), z=(-15.8, -11.1), far="stucco_taupe")
    # ------------------------------------------------------------ rear: two steel boxes in the lane, rain pipes
    for x0, x1, m, t in ((2.95, 9.05, "metal_panel_light", 90), (15.3, 23.9, "metal_panel_light", 120)):
        z = min(gz(x, y) for x in (x0, x1) for y in (49.1, 51.4)) - .3; b.box(x0, x1, 49.05, 51.45, z, -14.4, m, skip="D", tint=t, bevel=0, collide=True); b.shadow(*prism_mesh(np.array([(x0, 49.05), (x1, 49.05), (x1, 51.45), (x0, 51.45)]), z, -14.4)); [b.box(u - .05, u + .05, 51.45, 51.5, z, -14.45, m, skip="FD", tint=t - 40, bevel=0, lod=FINE) for u in np.arange(x0 + .3, x1, .6)]
    for x in (.6, 11.0, 19.0, 25.9):
        with H.on(float(H.u_of(x, Y1)), 0) as p: p.pipe([(0, -.1, -16.7), (0, -.1, -11.35)], .06, "metal_panel_light", n=(6, 4, 0)); p.box(-.16, .16, -.24, 0, -11.4, -11.05, "metal_panel_light", skip="B", bevel=0, lod=MID)
    b.foot_ok = True; b.note("The number of columns and shop windows, the doors in the shop front, the left side and the rear wall are a guess; two steel boxes stood in the lane behind the shop when the lidar was flown (2018). The sign of the shop is left out on purpose.")


@special("way/334022744")
def generator_house(g):
    """House number 43 of the institute north of the campus (way 334022744), by all signs its emergency power house: one tall storey dug into the slope, in the front four bays eight metres wide between pale piers, on the roof eight white
    hoods in a row, two over each bay. The roof falls to the rear behind walls of four heights. Heights from the lidar of 2018; piers, bays and the openings of the right side from the leaning aerial photograph of 2025."""
    b, q = g.b, g.sp; b.thrift = "far"; g.roofs = lambda: None; q["window"] = None; q["bands"] = NO_BELT; B = g.shell("base"); wall, wt = q["wall"][0]["mat"], q["wall"][0]["tint"]; q["plinth"] = dict(q["plinth"], mat=wall); F, R, H, W = B.w; X0, X1, Y0, Y1 = -.7, 45.45, .77, 28.35
    F.z1, R.z1, H.z1, W.z1 = 17.72, 17.84, 15.9, 17.98; zr = lambda y: 15.7 - .048 * y; CAP, CT = "concrete_white", 190; a, c, d, e = 1.0, 44.1, 1.95, 27.55
    # ------------------------------------------------------------ roof with its fall, the four walls round it
    b.quad((a, d, zr(d)), (c, d, zr(d)), (c, e, zr(e)), (a, e, zr(e)), "roof_membrane_grey", uv=[(d, a), (d, c), (e, c), (e, a)], tint=164)
    SK, ST = "roof_membrane_grey", 150
    b.quad((c, d, zr(d) - .05), (a, d, zr(d) - .05), (a, d, 17.72), (c, d, 17.72), SK, tint=ST); b.quad((a, e, zr(e) - .05), (c, e, zr(e) - .05), (c, e, 15.9), (a, e, 15.9), SK, tint=ST)
    b.quad((a, d, zr(d) - .05), (a, e, zr(e) - .05), (a, e, 17.98), (a, d, 17.98), wall, tint=wt); b.quad((c, e, zr(e) - .05), (c, d, zr(d) - .05), (c, d, 17.84), (c, e, 17.84), wall, tint=wt)
    for x0, x1, y0, y1, z in ((X0 - .05, a, Y0 - .05, 30.0, 17.98), (c, X1 + .05, Y0 - .05, 30.0, 17.84), (a, c, Y0 - .05, d, 17.72), (a, c, e, 29.0, 15.9)): b.box(x0, x1, y0, y1, z - .02, z + .1, CAP, skip="D", tint=CT, bevel=0)
    b.box(a, c, Y1 - .02, 28.95, 15.45, 15.89, wall, skip="FLRT", tint=wt, bevel=0)                                          # the rear edge stands out over the wall
    for x0, x1, z in ((X0, a, 17.98), (c, X1, 17.84)): b.quad((x0, Y0, 17.72), (x1, Y0, 17.72), (x1, Y0, z), (x0, Y0, z), wall, tint=wt)  # ends of the side walls over the lower front
    for x0, x1, z in ((X0, a, 17.98), (c, X1, 17.84)):                                                                       # the side walls run on past the rear wall
        zg = min(float(b.ground(x, 29.5)) for x in (x0, x1)) - .5; b.box(x0, x1, Y1, 30.0, zg, z, wall, skip="FTD", tint=wt, bevel=0, collide=True)
        for u, s in ((a, 1), (c, -1)):
            if u in (x0, x1): v = [(u, d, 17.72), (u, Y0, 17.72), (u, Y0, z), (u, d, z)]; b.quad(*(v if s < 0 else v[::-1]), wall, tint=wt); w = [(u, Y1, 15.9), (u, e, 15.9), (u, e, z), (u, Y1, z)]; b.quad(*(w if s < 0 else w[::-1]), wall, tint=wt)
    b.shadow(*prism_mesh(np.array([(X0, Y0), (a, Y0), (a, 30.0), (X0, 30.0)]), 12.0, 17.98)); b.shadow(*prism_mesh(np.array([(c, Y0), (X1, Y0), (X1, 30.0), (c, 30.0)]), 7.5, 17.84)); b.shadow(*prism_mesh(np.array([(X0, Y0), (X1, Y0), (X1, d), (X0, d)]), 12.0, 17.72))
    # ------------------------------------------------------------ front: four bays with louvres over steel doors
    zt = 13.75
    for k, (x0, x1) in enumerate(((8.65, 16.55), (17.8, 25.75), (27.0, 34.95), (36.15, 43.85))):
        u0, u1 = float(F.u_of(x0, Y0)), float(F.u_of(x1, Y0)); m = (u0 + u1) / 2; w = u1 - u0
        with F.on(0, 0) as p:
            p.box(u0 - .02, u1 + .02, -.07, 0, 11.2, 11.42, "metal_panel_dark", skip="B", tint=110, bevel=0, lod=MID)
            for v in (u0, u1): p.box(v - .09, v + .09, -.12, 0, 7.3, zt + .1, "metal_panel_dark", skip="BD", tint=110, bevel=0, lod=MID)
            p.box(u0 - .09, u1 + .09, -.12, 0, zt, zt + .2, "metal_panel_dark", skip="B", tint=110, bevel=0, lod=MID)
        louvre(F, m, 11.42, w - .1, zt - 11.42, tint=88, far="metal_panel_dark")
        if k == 1:                                                                                                           # the bay with the door people use
            ud = float(F.u_of(21.9, Y0))
            for v0, v1 in ((u0 + .1, ud - 1.75), (ud + 1.75, u1 - .1)): louvre(F, (v0 + v1) / 2, 7.9, v1 - v0, 3.25, tint=88, far="metal_panel_dark"); g.reserve(F, v0, v1, 7.5, 11.2)
        else:
            for v in (m - w / 4, m + w / 4): g.free(F, v - 1.75, v + 1.75, 7.5, 11.1) and (shutter(F, v, 7.56, 3.4, 3.5, mat="metal_panel_light", tint=96), g.reserve(F, v - 1.8, v + 1.8, 7.5, 11.2))
    joints(F, [float(F.u_of(x, Y0)) for x in (8.0, 17.17, 26.37, 35.55, 44.2)], (15.8,), z=(7.6, 17.8), far="stucco_taupe")
    louvre(F, float(F.u_of(7.0, Y0)), 9.6, .9, 3.2, tint=70, far="metal_panel_dark"); louvre(F, float(F.u_of(3.6, Y0)), 13.6, 2.0, 1.4, tint=70, far="metal_panel_dark")
    # ------------------------------------------------------------ right side: louvres beside a door; blank left and rear walls with their joints
    for y, z, w, h in ((16.0, 8.6, 2.3, 4.2), (18.9, 8.6, .9, 4.2)): louvre(R, float(R.u_of(X1, y)), z, w, h, tint=78, far="metal_panel_dark"); g.reserve(R, float(R.u_of(X1, y)) - w / 2, float(R.u_of(X1, y)) + w / 2, z, z + h)
    joints(R, np.arange(4.7, R.L - 1, 4.7), (12.9,), far="stucco_taupe"); joints(W, np.arange(4.7, W.L - 1, 4.7), (), z=(12.0, 18.0), far="stucco_taupe"); joints(H, np.arange(4.6, H.L - 1, 4.6), (), z=(8.0, 15.9), far="stucco_taupe")
    for u in np.arange(6.9, H.L - 3, 9.2):
        if float(H.gr[g.over(H, u - 1.2, u + 1.2)].max()) < 12.6 and g.free(H, u - 1.1, u + 1.1, 13.2, 14.4): louvre(H, u, 13.2, 2.0, 1.0, tint=78, far="metal_panel_dark")
    for x in (9.2, 18.4, 27.6, 36.8):                                                                                       # rain pipes of the low eaves
        with H.on(float(H.u_of(x, Y1)), 0) as p: z = float(b.ground(x, Y1 + .3)); p.pipe([(0, -.11, z + .1), (0, -.11, 13.6), (0, .05, 13.9)], .07, "metal_panel_light", n=(6, 4, 0))
    # ------------------------------------------------------------ the retaining wall of the yard runs on from the left front corner
    P = [(.3, Y0, 16.25), (.3, -12.0, 16.2), (.3, -24.6, 15.75)]; low = 6.9
    for (x, y0, z0), (_, y1, z1) in zip(P, P[1:]):
        b.quad((x + .85, y1, low), (x + .85, y0, low), (x + .85, y0, z0), (x + .85, y1, z1), "concrete_cast", tint=170); b.quad((x, y0, low + 5), (x, y1, low + 5), (x, y1, z1), (x, y0, z0), "concrete_cast", tint=170); b.quad((x - .04, y1, z1), (x + .89, y1, z1), (x + .89, y0, z0), (x - .04, y0, z0), CAP, tint=CT)
        for s, m in ((-.04, 1), (.89, -1)): v = [(x + s, y0, z0 - .16), (x + s, y1, z1 - .16), (x + s, y1, z1), (x + s, y0, z0)]; b.quad(*(v if m > 0 else v[::-1]), CAP, tint=CT, lod=MID)
    b.box(.3, 8.7, -25.45, -24.6, low, 15.75, "concrete_cast", skip="DT", tint=170, bevel=0, collide=True); b.box(.26, 8.74, -25.49, -24.56, 15.6, 15.76, CAP, skip="D", tint=CT, bevel=0); b.box(.3, 1.15, -24.6, Y0, low, low + .3, "concrete_cast", skip="FBTD", tint=170, bevel=0, collide=True)
    b.shadow(*prism_mesh(np.array([(.3, -24.6), (1.15, -24.6), (1.15, Y0), (.3, Y0)]), 7.4, 15.9))
    b.foot_ok = True; b.note("What the house is for follows from its form (tall bays and paired roof hoods); shutters, louvres, the openings of the left front and the rear are a guess. Trucks and trailers before the bays are left out.")


class Plain(Curtain):
    """Window of an ordinary house: at the middle stage only the glass and its middle bars, from afar only if it is large."""
    def _paint_fill(self, p, l, y):
        a = self.w / 2
        if l == 1:
            p.quad((-a, y, 0), (a, y, 0), (a, y, self.h), (-a, y, self.h), self.glass, lod=(1,))
            for k in range(1, self.cols): x = -a + self.w * k / self.cols; p.quad((x - .04, y - .045, 0), (x + .04, y - .045, 0), (x + .04, y - .045, self.h), (x - .04, y - .045, self.h), self.mat, lod=(1,))
        elif self.w * self.h > 3.3: super()._paint_fill(p, l, y)
    def fill(self, p, mat):
        a, h, d = self.w / 2, self.h, self.depth; w, o = self.cap; y = d - o; X = [-a + self.w * k / self.cols for k in range(self.cols + 1)]; Z = [h * k / self.rows for k in range(self.rows + 1)]
        for j in range(self.rows): p.panes(X, Z[j:j + 2], d, self.glass, lod=FINE, under=False)
        for l, v in ((1, d), (2, 0)): p.quad((-a, v, 0), (a, v, 0), (a, v, h), (-a, v, h), self.glass, lod=(l,))
        for x0, x1, k in [(-a, -a + w, "BTDL"), (a - w, a, "BTDR")] + [(x - w / 2, x + w / 2, "BTD") for x in X[1:-1]]: p.box(x0, x1, y, d, 0, h, self.mat, skip=k, bevel=0, lod=FINE)
        for z0, z1, k in [(0, w, "BLRD"), (h - w, h, "BLRT")] + [(z - w / 2, z + w / 2, "BLR") for z in Z[1:-1]]: p.box(-a + w, a - w, y + .004, d, z0, z1, self.mat, skip=k, bevel=0, lod=FINE)


def afresh(g):
    """Starts the house again with the pieces of own.json: masses() drops them when the lidar has no point of the class "building" on the plan of the map (younger or wrongly classified houses)."""
    import masses as M, table
    ps = table.table()[g.id]["pieces"]; L = M.given(ps, np.zeros((0, 2)), np.zeros(0)); b, q = g.b, g.sp; keep = b.services, b.thrift
    for p in L: p["cover"] = 1.0; p["inner"] = M.touching(p["ring"], [o["ring"] for o in L if o is not p])
    g.m["parts"] = L; g.main = max(L, key=lambda p: p["n"]); g.storeys(); b.__init__(q["slug"], q["name"] or f"Building {g.id}", osm=[g.id], origin=g.m["origin"], angle=g.m["angle"], datum=0.0, floors=g.floors); b.services, b.thrift = keep
    g.S, g.shells, g.pads, g.walks, g.done_doors = b.survey, [], [], [], []; [r.pop("used", None) for r in g.records]; g.raise_shells(); g.doors()


@special("way/210683383")
def town_row(g):
    """Row of thirteen town houses on the slope north of the campus (way 210683383). Every house is 5.72 m wide and stands .355 m higher than the one before. White walls four storeys high, before the top storey a terrace over the front, in the
    top storey a narrow wing under a low hipped roof of red tiles that widens at the front, beside it an open well down to the terrace level; garages and small balconies towards the lane behind. Plan, roof forms and all heights of roofs,
    terraces and wells from the lidar of 2018 house by house, colours from the aerial photographs of 2019 to 2025; storeys below the terraces, windows and doors are a guess."""
    afresh(g); b, q = g.b, g.sp; b.thrift = "far"; g.roofs = lambda: None; q["window"] = None; q["bands"] = NO_BELT; B = g.shell("base"); wall, wt = q["wall"][0]["mat"], q["wall"][0]["tint"]; q["plinth"] = dict(q["plinth"], mat=wall); B.w.thrift = True
    N, P0, UP = 13, 5.72, .355; R = np.asarray(B.p["ring"], float); xl = [-2.05 + P0 * k for k in range(N + 1)]; yf = [float(R[2 * k][1]) for k in range(N)]; yr = [float(R[4 * N - 1 - 2 * k][1]) for k in range(N)]; TL, DK, CAP = "roof_tile_pale", "roof_membrane_grey", "stucco_white"
    G = "glass_window"; FR = "bronze_dark"; F, H, J = {}, {}, []
    for f in B.w:
        f.bare = True; m = f.point(f.L / 2); k = int(np.clip((m[0] + 2.05) // P0, 0, N - 1)); z = 40.0 + UP * k
        if f.dir[0] > .9: F[k] = f; f.z1 = z + 1.12
        elif f.dir[0] < -.9: H[k] = f; f.z1 = z + 1.1
        else: J.append(f); i = int(round((m[0] + 2.05) / P0)); f.z1 = 40.0 + UP * min(max(i - (f.out[0] > 0), 0), N - 1) + (1.1 if f.out[0] > 0 or i == 0 or m[1] < 8 else -.2)
    def win(f, u, z, w, h, cols=2, rows=1, rail=False):
        if u - w / 2 < .2 or u + w / 2 > f.L - .2 or z + h > f.z1 - .15 or float(f.gr[g.over(f, u - w / 2, u + w / 2)].max()) > z - .12 or not g.free(f, u - w / 2, u + w / 2, z, z + h, .2): return False
        f.put(Plain(w, h, cols=cols, rows=rows, mat=FR, glass=G, depth=.14), u, z, use="bedroom", floor=z - (.05 if rail else .9)); g.reserve(f, u - w / 2, u + w / 2, z, z + h); return True
    def balcony_(f, u, z, w, d, solid=False):
        with f.on(u, z) as p:
            p.box(-w / 2, w / 2, -d, 0, -.2, 0, wall, skip="B", tint=wt, bevel=0, lod=MID)
            for x0, x1, y0, y1, s in ((-w / 2, w / 2, -d, -d + .04, "D"), (-w / 2, -w / 2 + .04, -d + .04, 0, "FBD"), (w / 2 - .04, w / 2, -d + .04, 0, "FBD")):
                p.box(x0, x1, y0, y1, 1.0, 1.05, FR, skip=s, bevel=0, lod=FINE); p.box(x0, x1, y0, y1, .08, .12, FR, skip="TD" + ("LR" if s == "D" else "FB"), bevel=0, lod=FINE)
            for v in np.linspace(-w / 2 + .015, w / 2 - .015, max(3, round(w / .17))): p.box(v - .011, v + .011, -d + .01, -d + .03, .1, 1.0, FR, skip="TDLR", bevel=0, lod=FINE)
            for v in np.linspace(-d + .2, -.12, max(2, round(d / .36))): [p.box(q - .01, q + .01, v - .011, v + .011, .1, 1.0, FR, skip="TDFB", bevel=0, lod=FINE) for q in (-w / 2 + .02, w / 2 - .02)]
            p.quad((-w / 2, -d, .94), (w / 2, -d, .94), (w / 2, -d, 1.05), (-w / 2, -d, 1.05), FR, lod=(1,)); p.quad((-w / 2, -d, .05), (w / 2, -d, .05), (w / 2, -d, .94), (-w / 2, -d, .94), "stucco_grey", tint=60, lod=(1,))
    for k in range(N):
        z, x0, x1, a, e = 40.0 + UP * k, xl[k], xl[k + 1], yf[k], yr[k]; yh = a + 2.45 if k < 9 else a + 2.3; ea = z + 3.1
        # the storey under the tiles: a wing 3.1 m wide that widens to 4.5 m at the front
        T = [(x0, yh), (x0 + 4.5, yh), (x0 + 4.5, yh + 5.6), (x0 + 3.1, yh + 5.6), (x0 + 3.1, e), (x0, e)]
        t = b.walls(T, z1=ea, z0=[z - .05, z - .05, z - .05, z - .05, z + 1.0, z - UP - .05 if k else z + 1.0], mat=wall, tint=wt, name=f"top{k}"); dress(g, t); t.thrift = True
        r = b.roof(walls=t, z=ea - .06, pitch=17.5, overhang=.3, mat=TL, name=f"tiles{k}", tint=[112, 128, 140, 120, 134][k % 5], caps=False, tiles=dict(skip=(1, 2, 3, 4, 5)), shadow=False); r.eaves(t, drop=.12, slope=False, mat=wall, lod=MID)
        f0, fr, _, fs, fb, fl = t[0], t[1], t[2], t[3], t[4], t[5]
        f0.put(Plain(1.9, 2.15, cols=2, rows=1, mat=FR, glass=G, depth=.12), 1.35, z + .1, use="lobby", floor=z); f0.put(Plain(1.2, 1.3, cols=2, rows=1, mat=FR, glass=G, depth=.12), 3.55, z + .95, use="bedroom", floor=z)
        fb.put(Plain(1.5, 1.35, cols=2, rows=1, mat=FR, glass=G, depth=.12), fb.L / 2, z + 1.2, use="bedroom", floor=z + .3)
        if fs.L > 3.6: fs.put(Plain(1.7, 2.1, cols=2, rows=1, mat=FR, glass=G, depth=.12), 1.5, z + .1, use="lobby", floor=z)
        [fl.put(Plain(.9, .75, cols=1, rows=1, mat=FR, glass=G, depth=.12), u, z + 1.75, use="bedroom", floor=z) for u in (3.0, 7.4)[k % 2:] if u < fl.L - 1]
        # terrace over the front, open well beside the wing
        b.poly([(x0, a, z), (x1, a, z), (x1, e, z), (x0 + 3.1, e, z), (x0 + 3.1, yh + 5.6, z), (x0 + 4.5, yh + 5.6, z), (x0 + 4.5, yh, z), (x0, yh, z)], DK, tint=175)
        b.box(x0 + .02, x1 - .02, a, a + .25, z, z + 1.12, wall, skip="FDLR", tint=wt, bevel=0); b.box(x0 + 3.12, x1 - .02, e - .25, e, z, z + 1.1, wall, skip="BDLR", tint=wt, bevel=0)                                                        # parapets, inside and top
        n = k + 1; a1, e1 = (yf[n], yr[n]) if n < N else (e, 0); top = a if a1 > a else a1                                                                                                                                             # what stands between this house and the next
        if n < N: b.box(x1 - .12, x1 + .12, max(a, a1), a1 + (2.45 if n < 9 else 2.3), z, z + UP + 1.12, wall, skip="D", tint=wt, bevel=0, lod=MID)
        if a1 > a: b.box(x1 - .25, x1 - .02, a + .25, a1, z, z + 1.1, wall, skip="FDR", tint=wt, bevel=0)
        else: b.box(x1 + .02, x1 + .25, a1 + .25, a, z + UP, z + UP + 1.1, wall, skip="FDL", tint=wt, bevel=0)
        if n < N and e > e1: b.box(x1 - .25, x1 - .02, e1, e - .25, z, z + 1.1, wall, skip="BDR", tint=wt, bevel=0)
        if not k: b.box(x0 + .02, x0 + .25, a + .25, yh, z, z + 1.1, wall, skip="FBDL", tint=wt, bevel=0)
        b.box(x0 + 3.12, x0 + 4.1, yh + 6.5, yh + 8.9, z, z + 1.72, wall, skip="DL", tint=wt - 25, bevel=0, lod=MID) if yh + 9.4 < e else None; b.quad((x0 + 3.2, yh + 6.6, z + 1.74), (x0 + 4.02, yh + 6.6, z + 1.74), (x0 + 4.02, yh + 8.8, z + 1.74), (x0 + 3.2, yh + 8.8, z + 1.74), "glass_dark", lod=MID) if yh + 9.4 < e else None
        if k % 3 == 2 and k > 2: b.shadow(*prism_mesh(np.array([(xl[k - 2], min(yf[k - 2:k + 1])), (x1, min(yf[k - 2:k + 1])), (x1, max(yr[k - 2:k + 1])), (xl[k - 2], max(yr[k - 2:k + 1]))]), 39.5, z - .4))
        splits(b, [(x0 + 4.9, e - .95)], z, w=.75, h=.8)
        # front: door, two storeys of windows and a tall one
        f, h = F[k], H[k]; g0 = float(f.gr.max())
        for zz, hh in ((36.1, 2.5), (32.5, 1.75)): win(f, 1.45, zz + UP * k, 1.6, hh, rows=2 if hh > 2 else 1); win(f, 4.2, zz + UP * k, 1.6, hh, rows=2 if hh > 2 else 1)
        if k != 8: steel_door(f, 4.2, g0 + .1, 1.0, 2.15, mat="paint_umber", tint=120); g.reserve(f, 3.5, 4.9, g0, g0 + 2.3); win(f, 1.45, max(29.1 + UP * k, g0 + .9), 1.6, 1.5)
        # rear: garage, a deck over it, balconies with glass doors, the upper one tall
        u = lambda x: float(h.u_of(x0 + x, e)); gl = float(h.gr[g.over(h, u(4.9), u(.9))].min()); c, w = (3.25, 3.3) if k == 6 else (2.9, 4.2)
        if g.free(h, u(c) - w / 2, u(c) + w / 2, gl, gl + 2.4): shutter(h, u(c), gl + .04, w, 2.25, mat="metal_panel_light", tint=70, deep=.45); g.reserve(h, u(c) - w / 2, u(c) + w / 2, gl, gl + 2.5)
        z1, z2, z3 = 29.55 + UP * k, 32.6 + UP * k, 35.65 + UP * k; balcony_(h, u(1.6), z1, 1.9, 1.9); balcony_(h, u(4.1), z3, 1.9, 1.1); balcony_(h, u(4.1), z2, 1.9, 1.1)
        for x, zz, w, hh, r in ((1.6, z1 + .06, 1.6, 2.1, 1), (4.1, z3 + .06, 1.8, 3.2, 2), (4.1, z2 + .06, 1.6, 2.1, 1)): win(h, u(x), zz, w, hh, rows=r, rail=True)
        for x, zz, w, hh in ((4.1, z1 + .85, 1.3, 1.3), (1.6, z2 + .85, 1.5, 1.35), (1.6, z3 + .85, 1.5, 2.2)): win(h, u(x), zz, w, hh)
        if k: joints(f, (.03,), (), far="stucco_taupe", w=.05)                                                                                     # not at the two ends of the row: there one sees the line from behind
        if n < N: joints(h, (.03,), (), far="stucco_taupe", w=.05)
    # ---------------------------------------------------------------- the two end walls: rows of windows, seen as dark spots in 2025
    for f in J:
        if f.L < 6: continue
        k = 0 if f.out[0] < 0 else N - 1
        for zz in (30.9, 33.95, 37.0):
            for v in (.14, .38, .62, .86): win(f, f.L * v, zz + UP * k, 1.1, 1.45, cols=1)
        joints(f, (), [zz - .75 + UP * k for zz in (30.9, 33.95, 37.0)], far="stucco_taupe")
    b.foot_ok = True; b.note("Roofs, terraces and wells are measured house by house; storey heights below the terraces, windows, doors, garage doors and the depth of the balconies are a guess.")


def hood_vent(b, x, y, z, a, c, foot, up, mat, tint=None, *, sides="louver", stint=40):
    """Roof ventilator of a boiler house: a box of dark louvres under a wide low pyramid. a: half width of the pyramid, c: of the box, z: its lower edge, foot: roof under it."""
    P = [(x - a, y - a), (x + a, y - a), (x + a, y + a), (x - a, y + a)]; b.box(x - c, x + c, y - c, y + c, foot, z - .1, sides, skip="TD", tint=stint, bevel=0)
    for k in range(4):
        p, q = P[k], P[(k + 1) % 4]; b.poly([(*p, z), (*q, z), (x, y, z + up)], mat, tint=tint); b.quad((*p, z - .16), (*q, z - .16), (*q, z), (*p, z), mat, tint=(tint or 128) - 14, lod=MID)
        s = np.array([(x - c, y - c), (x + c, y - c), (x + c, y + c), (x - c, y + c)][k]); b.box(s[0] - .06, s[0] + .06, s[1] - .06, s[1] + .06, foot, z - .1, mat, skip="TD", tint=(tint or 128) - 20, bevel=0, lod=FINE)
    b.poly([(*p, z - .16) for p in P[::-1]], "metal_taupe", lod=MID); b.shadow(*prism_mesh(np.array(P), foot, z + .25))


def ring_deck(b, x, y, z, r0, r1, *, n=14, rail=True, mat="galvanized", arc=None):
    """Round platform of grating about a stack, with its railing; arc: only between two angles (degrees)."""
    t = np.linspace(0, 2 * np.pi, n + 1)[:-1] if arc is None else np.radians(np.linspace(*arc, max(4, round(n * (arc[1] - arc[0]) / 360) + 1))); O, I = [[(x + r * np.cos(a), y + r * np.sin(a)) for a in t] for r in (r1, r0)]
    if arc is None: b.poly([(*p, z) for p in O], "grating", holes=[[(*p, z) for p in I]], lod=MID); b.poly([(*p, z - .1) for p in O[::-1]], "grating", holes=[[(*p, z - .1) for p in I[::-1]]], tint=70, lod=MID); edge(b, O, z - .1, z, mat, lod=MID)
    else: K = O + I[::-1]; b.poly([(*p, z) for p in K], "grating", lod=MID); b.poly([(*p, z - .1) for p in K[::-1]], "grating", tint=70, lod=MID); edge(b, K, z - .1, z, mat, lod=MID)
    if rail: rails(b, O if arc is None else [I[0]] + O + [I[-1]], z, mat=mat, closed=arc is None, post=3)


def low_gable(g, B, z, rise, mat, tint, *, over=.22, soffit="metal_panel_light", ridge=20):
    """Low roof of standing-seam metal with its ridge along the front: covering, eaves, gutters, a cap on the ridge. Returns the roof and its height as a function of y."""
    b = g.b; P = np.asarray(B.w.pts, float); (X0, Y0), (X1, Y1) = P.min(0), P.max(0); ym = (Y0 + Y1) / 2; s = rise / (ym - Y0 + over); side = lambda v: next(f for f in B.w if np.dot(f.out, v) > .9); L, R = side((-1, 0)), side((1, 0))
    r = b.roof(walls=B.w, z=z, pitch=float(np.degrees(np.arctan(s))), overhang=over, gables=(R.i, L.i), mat=mat, tint=tint, caps=False, name="metal roof"); r.eaves(B.w, drop=.2, slope=True, mat=soffit, fascia_mat=mat, lod=MID); H = lambda y: float(z + s * min(y - Y0 + over, Y1 + over - y)); a, c = X0 - over + .02, X1 + over - .02
    for ya, yb, w0, w1 in ((ym - .22, ym, .22, 0), (ym, ym + .22, 0, .22)): b.quad((a, ya, H(ym) + .035 - s * w0), (c, ya, H(ym) + .035 - s * w0), (c, yb, H(ym) + .035 - s * w1), (a, yb, H(ym) + .035 - s * w1), mat, tint=tint + ridge, lod=MID)
    for y0, y1, k in ((Y0 - over - .13, Y0 - over, "B"), (Y1 + over, Y1 + over + .13, "F")): b.box(a, c, y0, y1, z - .18, z - .03, mat, skip=k, tint=tint - 22, bevel=0, lod=MID)
    return r, H


@special("way/51283232")
def steam_plant(g):
    """Steam plant south of the railway (way 51283232): one tall pale hall under a low gabled roof of red standing-seam metal. Two stacks of two metres with round platforms, a thin third one beside the wall, four large hooded roof
    ventilators, white fans; in front a rack with two thick white pipes, an open canopy, a standing tank; behind a yard with its wall, a long white box and smaller machines. Roof, stacks, hoods, rack, canopy and yard from the lidar of
    2018 and the aerial photographs of 2019 to 2025, walls after the slanting photograph of 2024: pale and nearly blank."""
    b, q = g.b, g.sp; b.thrift = "far"; g.roofs = lambda: None; q["window"] = None; q["bands"] = NO_BELT; B = g.shell("base"); wall, wt = q["wall"][0]["mat"], q["wall"][0]["tint"]; q["plinth"] = dict(q["plinth"], mat=wall)
    X0, X1, Y0, Y1 = -.96, 23.46, -1.03, 20.18; RED, WH, ST = "roof_metal_rose", "metal_panel_light", "galvanized"; F = {("F", "R", "B", "L")[int(round((np.degrees(np.arctan2(f.out[1], f.out[0])) + 90) / 90)) % 4]: f for f in B.w}; front, right, rear, left = [F[k] for k in "FRBL"]
    r, H = low_gable(g, B, 8.6, .5, RED, 130)
    # ------------------------------------------------------------ on the roof: hoods and stacks
    for x, y, z in ((4.35, 1.95, 10.12), (10.15, 1.95, 10.12), (4.35, 8.35, 10.4), (10.15, 8.35, 10.4)): hood_vent(b, x, y, z, 2.05, 1.6, H(y) - .3, .54, RED, 104)
    for x, y, top in ((1.4, 4.7, 21.4), (15.5, 4.72, 21.1)):
        round_stack(b, x, y, [(8.55, 1.3), (9.15, 1.02), (9.2, .98), (top, .98)], WH, tint=158, bands=[(9.2, 1.0, .1, ST), (12.9, 1.0, .08, ST), (16.3, 1.0, .1, ST), (top - .5, 1.02, .5, ST)]); ring_deck(b, x, y, 16.65, .98, 1.95); b.shadow(*prism_mesh(np.array([(x + .95 * np.cos(a), y + .95 * np.sin(a)) for a in np.arange(0, 6.2, np.pi / 4)]), 8.5, top))
        with b.at(x, y + 1.02, 9.0, rot=180) as p: p.ladder(8.7, mat=ST)
    round_stack(b, -2.9, 6.5, [(-1.4, .42), (19.3, .42)], WH, tint=120, n=14, bands=[(v, .44, .08, ST) for v in (3.0, 8.0, 13.0, 18.7)]); b.shadow(*prism_mesh(np.array([(-3.3, 6.1), (-2.5, 6.1), (-2.5, 6.9), (-3.3, 6.9)]), -1.2, 19.3))
    b.box(-2.3, X0 + .02, 6.6, 8.6, 8.05, 10.4, ST, skip="", tint=140, bevel=.03, lod=ALL); b.box(-2.75, -2.25, 6.75, 7.4, 8.9, 9.8, ST, skip="LR", tint=120, bevel=0, lod=MID); [b.box(-2.25, X0, y - .06, y + .06, 7.85, 8.05, "bronze_dark", skip="RT", bevel=0, lod=FINE) for y in (6.9, 8.3)]
    # ------------------------------------------------------------ in front: two thick white pipes on a rack, the canopy before them, a standing tank
    G = lambda x, y: float(b.ground(x, y)); PW = "insulation_white"
    b.pipe([(-1.75, 6.55, 8.3), (-1.75, 5.9, 7.2), (-1.75, 1.0, 7.2), (-1.75, -.3, 6.47), (-1.75, -1.47, 6.47), (9.3, -1.47, 6.47), (9.3, Y0, 6.47)], .32, PW, n=(10, 6, 4), lod=ALL); b.pipe([(-2.3, -2.55, G(-2.3, -2.55) - .1), (-2.3, -2.55, 5.75), (-1.85, -2.55, 6.27), (9.9, -2.55, 6.27), (10.6, -2.55, 5.5), (10.6, -3.2, 5.5), (10.6, -3.7, 5.0), (10.6, -3.7, G(10.6, -3.7) - .1)], .3, PW, n=(10, 6, 4), lod=ALL)
    for y, z, w in ((-2.02, 6.02, .1), (-1.32, 5.38, .13), (-2.75, 5.3, .12)): b.pipe([(-1.9, y, z), (9.0, y, z)], w, ST, n=(6, 4, 0))
    for x in (-1.3, 2.1, 5.5, 8.9):
        for y in (-2.98, -1.16): b.box(x - .08, x + .08, y - .08, y + .08, G(x, y) - .2, 6.1, "bronze_dark", skip="TD", bevel=0, lod=MID, collide=True)
        for z in (5.05, 5.9): b.box(x - .07, x + .07, -3.05, Y0, z - .1, z + .08, "bronze_dark", skip="B", bevel=0, lod=MID)
    for x in (-1.3, 2.1, 5.5): b.pipe([(x, -2.95, 5.98), (x + 3.4, -1.2, 5.98)], .04, "bronze_dark", n=(4, 0, 0))
    x0, x1, ya, yb, za, zb = -.95, 9.1, -6.9, -3.12, 3.66, 5.08; TN = "metal_taupe_light"; Q = lambda x, y, d=0: (x, y, za + (zb - za) * (y - ya) / (yb - ya) - d)
    b.quad(Q(x0, ya), Q(x1, ya), Q(x1, yb), Q(x0, yb), TN, tint=150); b.quad(Q(x0, yb, .14), Q(x1, yb, .14), Q(x1, ya, .14), Q(x0, ya, .14), TN, tint=90, lod=MID); b.quad(Q(x0, ya, .14), Q(x1, ya, .14), Q(x1, ya), Q(x0, ya), TN, tint=110); b.quad(Q(x1, ya, .14), Q(x1, yb, .14), Q(x1, yb), Q(x1, ya), TN, tint=110, lod=MID); b.quad(Q(x0, yb, .14), Q(x0, ya, .14), Q(x0, ya), Q(x0, yb), TN, tint=110, lod=MID); b.quad(Q(x1, yb, .14), Q(x0, yb, .14), Q(x0, yb), Q(x1, yb), TN, tint=110, lod=MID)
    for x in np.linspace(x0 + .5, x1 - .5, 21): b.quad(Q(x - .03, ya, -.03), Q(x + .03, ya, -.03), Q(x + .03, yb, -.03), Q(x - .03, yb, -.03), TN, tint=100, lod=FINE)
    for x in (-.7, 2.45, 5.65, 8.85): b.box(x - .07, x + .07, ya + .15, ya + .29, G(x, ya + .2) - .2, Q(x, ya + .2, .12)[2], "bronze_dark", skip="TD", bevel=0, lod=MID, collide=True); b.box(x - .06, x + .06, yb - .16, yb - .04, G(x, yb) - .2, Q(x, yb - .1, .12)[2], "bronze_dark", skip="TD", bevel=0, lod=MID)
    b.shadow(*prism_mesh(np.array([(x0, ya), (x1, ya), (x1, yb), (x0, yb)]), 4.1, 4.4)); [b.box(a, c, y - .6, y + .6, G(a, y) - .1, G(a, y) + h, m, skip="D", tint=t, bevel=.03, lod=MID, collide=True) for a, c, y, h, m, t in ((.2, 2.0, -4.2, 1.6, WH, 90), (3.0, 4.2, -4.1, 1.2, "paint_grey", 110), (6.2, 8.4, -4.2, 1.9, "metal_taupe", 120))]
    round_stack(b, 22.0, -2.15, [(G(22, -2) - .2, .98), (7.45, .98)], WH, tint=170, n=20, mouth=WH, bands=[(1.6, 1.0, .07, ST), (4.4, 1.0, .07, ST), (7.2, 1.0, .1, ST)]); b.collide_box(21.1, 22.9, -3.1, -1.25, .2, 7.4); b.shadow(*prism_mesh(np.array([(21.1, -3.0), (22.9, -3.0), (22.9, -1.3), (21.1, -1.3)]), .3, 7.4))
    with b.at(22.0, -3.15, G(22, -3.1), rot=0) as p: p.ladder(7.4, mat=ST)
    b.pipe([(22.0, -1.6, 7.45), (22.0, -1.6, 7.9), (22.0, -.6, 7.9)], .11, PW, n=(6, 4, 0)); b.pipe([(21.0, -2.1, .75), (17.6, -2.1, .75), (17.2, -1.2, 1.4), (17.2, -1.2, 5.2), (17.2, -.95, 5.2)], .1, PW, n=(6, 4, 0))
    for a, c, y0, y1, h, m, t in ((16.3, 18.0, -3.9, -2.9, 1.5, "paint_grey", 120), (19.95, 20.8, -3.6, -1.6, 1.6, WH, 110), (12.2, 13.1, -4.6, -3.6, 1.7, WH, 90)): b.box(a, c, y0, y1, G(a, y0) - .15, G(a, y0) + h, m, skip="D", tint=t, bevel=.03, lod=ALL, collide=True)
    # ------------------------------------------------------------ left side: a covered pipe way in an L, east side: two concrete platforms with rails
    for a, c, y0, y1 in ((-2.95, X0 - .02, 9.0, 24.5), (-5.8, -2.95, 21.7, 24.5)):
        b.box(a, c, y0, y1, 4.25, 4.62, WH, skip="", tint=140, bevel=0, lod=ALL)
    for x, y in ((-2.8, 9.2), (-2.8, 13.0), (-2.8, 17.0), (-2.8, 21.3), (-5.6, 21.9), (-5.6, 24.3), (-1.2, 24.3), (-1.2, 20.8)): b.box(x - .07, x + .07, y - .07, y + .07, G(x, y) - .2, 4.25, "bronze_dark", skip="TD", bevel=0, lod=MID, collide=True)
    [b.pipe([(x, 9.0, z), (x, 24.0, z)], w, m, n=(6, 4, 0)) for x, z, w, m in ((-2.5, 3.95, .16, PW), (-2.05, 3.98, .12, PW), (-1.6, 3.9, .18, PW))]; b.shadow(*prism_mesh(np.array([(-2.95, 9.0), (-.98, 9.0), (-.98, 24.5), (-2.95, 24.5)]), 4.2, 4.6))
    for y0, y1, z in ((14.9, 20.35, 1.5), (-2.75, 1.0, 1.55)):
        b.box(X1, 24.95, y0, y1, min(G(24.9, y0), G(24.9, y1)) - .3, z, "concrete_smooth", skip="LD", bevel=.02, lod=ALL, collide=True); rails(b, [(X1 + .05, y0 + .06), (24.88, y0 + .06), (24.88, y1 - .06), (X1 + .05, y1 - .06)], z, mat=ST)
    b.box(24.95, 25.85, 16.9, 20.35, min(G(25.8, 17), G(25.8, 20)) - .3, .92, "concrete_smooth", skip="LD", bevel=.02, lod=ALL, collide=True)
    # ------------------------------------------------------------ yard behind the hall: wall, long white box, machines, pipes over the way
    yw, xw, zt = 26.6, 23.0, 3.05
    for a, c, y0, y1 in ((-.2, xw + .13, yw - .13, yw + .13), (xw - .13, xw + .13, 22.0, yw - .13)): b.box(a, c, y0, y1, min(G(a, y0), G(c, y1), G(c, y0)) - .4, zt, wall, skip="D", tint=wt + 20, bevel=0, lod=ALL, collide=True); b.box(a - .04, c + .04, y0 - .04, y1 + .04, zt, zt + .09, "concrete_smooth", skip="D", bevel=0, lod=MID)
    b.shadow(*prism_mesh(np.array([(-.2, yw - .13), (xw, yw - .13), (xw, yw + .13), (-.2, yw + .13)]), .2, zt))
    b.box(13.35, 21.9, 22.55, 25.55, .75, 4.88, WH, skip="", tint=172, bevel=.05, lod=ALL, collide=True); [b.box(x - .2, x + .2, 22.7, 25.4, G(x, 24) - .2, .75, "concrete_smooth", skip="TD", bevel=0, lod=MID) for x in (14.2, 17.6, 21.0)]; b.shadow(*prism_mesh(np.array([(13.35, 22.55), (21.9, 22.55), (21.9, 25.55), (13.35, 25.55)]), .6, 4.88))
    for x in np.arange(14.42, 21.8, 1.07): b.box(x - .03, x + .03, 22.5, 22.55, .85, 4.8, WH, skip="BTD", tint=130, bevel=0, lod=FINE); b.box(x - .03, x + .03, 22.6, 25.5, 4.88, 4.92, WH, skip="D", tint=140, bevel=0, lod=FINE)
    with b.at(13.35, 24.05, .8, rot=270) as p: slats(p, -1.0, 1.0, .4, 3.4, y=-.03, mat="louver", posts=1)
    round_stack(b, 18.7, 23.7, [(4.85, .2), (5.6, .2)], ST, n=10); b.box(17.7, 19.75, Y1 - .05, 23.2, 5.35, 5.85, WH, skip="", tint=140, bevel=.03, lod=ALL); [b.box(x - .06, x + .06, 22.2, 22.32, G(x, 22) - .2, 5.35, "bronze_dark", skip="TD", bevel=0, lod=MID) for x in (17.85, 19.6)]
    for a, c, y0, y1, z0, z1, m, t in ((11.05, 12.9, 21.5, 25.6, 0, 3.3, "paint_grey", 140), (8.6, 10.0, 21.4, 23.6, 0, 3.15, WH, 100), (6.6, 8.0, 23.4, 25.2, 0, 2.1, WH, 128), (1.7, 2.9, 22.6, 25.2, 0, 2.05, "paint_grey", 120), (3.6, 5.6, 21.0, 22.0, 0, 1.75, WH, 90), (14.0, 17.0, 20.9, 21.7, 0, 1.95, ST, 120)): b.box(a, c, y0, y1, G(a, y0) - .1, z1, m, skip="D", tint=t, bevel=.03, lod=ALL, collide=True)
    b.pipe([(9.3, 22.4, 3.1), (9.3, 22.4, 4.4), (9.3, Y1, 4.4)], .16, PW, n=(8, 4, 0)); b.pipe([(3.0, 26.0, 2.75), (12.6, 26.0, 2.75), (12.6, 25.7, 2.75)], .14, PW, n=(6, 4, 0)); b.pipe([(-1.0, 23.4, 3.9), (4.6, 23.4, 3.0), (4.6, 23.4, .3)], .13, PW, n=(6, 4, 0)); b.pipe([(12.0, 23.0, 3.3), (12.0, 23.0, 3.75), (13.4, 23.0, 3.75)], .12, PW, n=(6, 4, 0))
    # ------------------------------------------------------------ the walls: pale panels, light louvres, a roll-up door
    for f in B.w: n = max(3, round(f.L / 4.07)); joints(f, [f.L * k / n for k in range(1, n)], (4.75,), far="concrete_cast", w=.04)
    def put(kind, f, u, z, w, h, **k):
        if g.free(f, u - w / 2, u + w / 2, z, z + h, .15): kind(f, u, z, w, h, **k); g.reserve(f, u - w / 2 - .1, u + w / 2 + .1, z, z + h)
    low = lambda f, u, w: float(f.gr[g.over(f, u - w / 2, u + w / 2)].max()); U = lambda f, x, y: float(f.u_of(x, y))
    put(shutter, right, U(right, X1, 10.4), low(right, U(right, X1, 10.4), 3.8) + .04, 3.7, 3.0, tint=120); [put(louvre, right, U(right, X1, y), 6.0, 2.9, 1.5, mat=WH, tint=100) for y in (2.9, 10.4, 17.0)]; put(steel_door, right, U(right, X1, 18.6), 1.52, 1.05, 2.15, mat="paint_grey"); put(steel_door, right, U(right, X1, -.35), 1.57, .95, 2.1, mat="paint_grey")
    [put(louvre, rear, U(rear, x, Y1), 5.9, 2.9, 1.5, mat=WH, tint=100) for x in (2.6, 7.4, 13.6)]; put(steel_door, rear, U(rear, 6.3, Y1), low(rear, U(rear, 6.3, Y1), 1.2) + .05, 1.05, 2.15, mat="paint_grey"); put(louvre, rear, U(rear, 12.0, Y1), 1.4, 2.0, 1.6, mat=WH, tint=90)
    [put(louvre, left, U(left, X0, y), 6.1, 2.6, 1.3, mat=WH, tint=100) for y in (12.4, 17.4)]; put(steel_door, left, U(left, X0, 3.4), low(left, U(left, X0, 3.4), 1.2) + .05, 1.05, 2.15, mat="paint_grey")
    [put(louvre, front, U(front, x, Y0), 6.9, 2.4, 1.0, mat=WH, tint=100) for x in (12.2, 17.4)]; put(louvre, front, U(front, 4.0, Y0), 1.2, 2.4, 1.8, mat=WH, tint=90)
    for f, us in ((front, (.25, front.L - .25)), (rear, (.3, rear.L - .3))): [f.on(u, 0).__enter__().pipe([(0, -.2, 8.4), (0, -.09, 8.1), (0, -.09, float(f.gr[g.over(f, u - .1, u + .1)].max()) + .15)], .055, WH, n=(6, 4, 0)) for u in us]
    b.foot_ok = True; b.note("Shape of the roof, stacks, hooded ventilators, pipe rack, canopy, tank and the boxes of the yard are measured; what the boxes are, the thin pipes, louvres, roll-up door and platforms doors are a guess.")


@special("way/51283241")
def boiler_house(g):
    """House of the ninth boiler (way 51283241): a tall white box of metal panels without windows under a low gabled roof of red standing-seam metal, one white stack of 33 m over the ground with a platform on its east side, a tall white
    machine beside the east wall. Roof, stack and machine from the lidar of 2018, white blank walls from the leaning aerial photograph of 2023; louvres, doors and pipes are a guess."""
    b, q = g.b, g.sp; b.thrift = "far"; g.roofs = lambda: None; q["window"] = None; q["bands"] = NO_BELT; B = g.shell("base"); q["plinth"] = dict(q["plinth"], mat="concrete_cast"); RED, WH, ST = "roof_metal_rose", "metal_panel_light", "galvanized"
    r, H = low_gable(g, B, 8.2, .56, RED, 128); front, right, rear, left = [next(f for f in B.w if np.dot(f.out, v) > .9) for v in ((0, -1), (1, 0), (0, 1), (-1, 0))]; X0, Y0, X1, Y1 = .6, .12, 23.8, 13.85; G = lambda x, y: float(b.ground(x, y))
    x, y = 12.15, 10.05; b.box(x - 1.05, x + 1.05, y - 1.05, y + 1.05, H(y - 1) - .2, H(y) + .22, ST, skip="D", tint=140, bevel=0, lod=ALL)
    round_stack(b, x, y, [(8.4, .85), (9.3, .7), (9.35, .68), (22.1, .68), (22.35, .95), (23.0, .95), (23.3, .68), (24.7, .68)], WH, tint=165, n=20, bands=[(12.4, .7, .08, ST), (16.0, .7, .08, ST), (19.5, .7, .08, ST)]); ring_deck(b, x, y, 14.0, .68, 1.6, arc=(-100, 65)); b.shadow(*prism_mesh(np.array([(x + .68 * np.cos(a), y + .68 * np.sin(a)) for a in np.arange(0, 6.2, np.pi / 3)]), 8.3, 24.7))
    with b.at(x - .1, y - .7, H(y) + .1, rot=0) as p: p.ladder(5.9, mat=ST)
    # ------------------------------------------------------------ east side: the tall machine on its slab, its duct into the wall, a hood high on the wall
    z = G(27, 9.5); b.box(24.75, 29.2, 7.95, 11.2, z - .3, z + .15, "concrete_smooth", skip="D", bevel=.02, lod=ALL, collide=True); b.box(25.05, 28.85, 8.3, 10.85, z + .15, 3.4, WH, skip="D", tint=170, bevel=.05, lod=ALL, collide=True); b.shadow(*prism_mesh(np.array([(25.05, 8.3), (28.85, 8.3), (28.85, 10.85), (25.05, 10.85)]), z, 3.9))
    b.box(25.3, 26.9, 8.55, 10.6, 3.4, 3.95, "louver", skip="D", tint=150, bevel=.02, lod=ALL); b.box(27.2, 28.6, 8.6, 10.55, 3.4, 3.98, WH, skip="D", tint=140, bevel=.03, lod=ALL); b.box(X1, 25.1, 9.0, 10.2, 1.6, 2.7, ST, skip="LR", bevel=.02, lod=ALL); [b.box(x0, x0 + .05, 8.26, 8.3, z + .3, 3.3, WH, skip="BTD", tint=120, bevel=0, lod=FINE) for x0 in (26.0, 26.95, 27.9)]
    with b.at(28.85, 9.55, z + .2, rot=90) as p: slats(p, -.9, .9, .3, 2.0, y=-.03, mat="louver", posts=1)
    b.poly([(X1, 6.0, 7.3), (24.85, 6.0, 6.75), (24.85, 8.0, 6.75), (X1, 8.0, 7.3)], ST, tint=140); b.box(X1, 24.85, 6.0, 8.0, 6.2, 6.75, ST, skip="TLD", tint=120, bevel=0, lod=ALL); b.poly([(X1, 6.0, 6.75), (24.85, 6.0, 6.75), (X1, 6.0, 7.3)], ST, tint=120, lod=MID); b.poly([(X1, 8.0, 6.75), (X1, 8.0, 7.3), (24.85, 8.0, 6.75)], ST, tint=120, lod=MID); b.quad((X1, 6.0, 6.2), (X1, 8.0, 6.2), (24.85, 8.0, 6.2), (24.85, 6.0, 6.2), "shadow_void", lod=MID)
    # ------------------------------------------------------------ walls: seams between the panels, louvres in the colour of the wall, gutters' pipes
    for f in B.w: n = max(3, round(f.L / 3.8)); joints(f, [1.8, 6.6, 9.6, 13.6, 16.2, 20.9] if f is front else [f.L * k / n for k in range(1, n)], (), far="metal_panel_light", w=.03)
    def put(kind, f, u, z, w, h, **k):
        if g.free(f, u - w / 2, u + w / 2, z, z + h, .15): kind(f, u, z, w, h, **k); g.reserve(f, u - w / 2 - .1, u + w / 2 + .1, z, z + h)
    low = lambda f, u, w: float(f.gr[g.over(f, u - w / 2, u + w / 2)].max()); U = lambda f, x, y: float(f.u_of(x, y))
    [put(louvre, front, U(front, x, Y0), z, w, 1.5, mat=WH, tint=112) for x, z, w in ((4.41, 5.6, 3.0), (11.9, 5.6, 3.0), (19.2, 5.6, 3.0), (12.0, .3, 2.4))]; [put(louvre, left, U(left, X0, y), 5.6, 2.8, 1.5, mat=WH, tint=112) for y in (4.0, 9.9)]
    [put(louvre, rear, U(rear, x, Y1), 5.6, 3.0, 1.5, mat=WH, tint=112) for x in (5.0, 12.2, 19.4)]; put(steel_door, rear, U(rear, 8.6, Y1), low(rear, U(rear, 8.6, Y1), 1.2) + .05, 1.05, 2.15, mat="paint_grey"); put(steel_door, right, U(right, X1, 3.2), low(right, U(right, X1, 3.2), 1.2) + .05, 1.05, 2.15, mat="paint_grey")
    with b.at(X1, 0, 0, rot=90) as p: p.pipe([(12.4, -.2, 3.2), (12.4, -.2, 7.5), (11.0, -.2, 7.9), (11.0, .3, 7.9)], .11, "insulation_white", n=(6, 4, 0))
    for f, us in ((front, (.3, front.L - .3)), (rear, (.3, rear.L - .3))):
        for u in us:
            with f.on(u, 0) as p: p.pipe([(0, -.2, 8.02), (0, -.09, 7.75), (0, -.09, low(f, u, .2) + .15)], .055, WH, n=(6, 4, 0))
    b.foot_ok = True; b.note("Roof, stack, the tall machine and the hood of the east wall are measured; what the machine is, louvres, side doors and pipes are a guess.")


# ------------------------------------------------------------ the works yard south of the railway: plain halls of metal, brick and stucco
def works(g, plinth="concrete_cast"):
    """Start of a plain hall of the works yard, all drawn by hand: no windows, belts and roofs by rule. Returns the building, its table, the height of the ground and two short helpers for openings."""
    b, q = g.b, g.sp; b.thrift = "far"; g.roofs = lambda: None; q["window"] = None; q["bands"] = NO_BELT; q["units"] = False; q["plinth"] = dict(q["plinth"], mat=plinth); b.foot_ok = True
    low = lambda f, u, w: float(f.gr[g.over(f, u - w / 2, u + w / 2)].max())
    def put(kind, f, u, z, w, h, **k):
        if not g.free(f, u - w / 2, u + w / 2, z, z + h, .15): return False
        kind(f, u, z, w, h, **k); g.reserve(f, u - w / 2 - .1, u + w / 2 + .1, z, z + h); return True
    return b, q, lambda x, y: float(b.ground(x, y)), low, put


def faces(w):
    """The longest wall of a run toward the front (-y), the right, the rear and the left of the house."""
    return [max((f for f in w if np.dot(f.out, v) > .9), key=lambda f: f.L) for v in ((0, -1), (1, 0), (0, 1), (-1, 0))]


def light(f, u, z, w, h, *, cols=2, rows=1, mat="bronze_dark", glass="glass_window", use="office", floor=None, depth=.1):
    """Plain metal window of a hall."""
    f.put(Plain(w, h, cols=cols, rows=rows, mat=mat, glass=glass, depth=depth, sill=dict(h=.05, out=.04, ext=.02, mat=mat)), u, z, use=use, floor=z - 1.0 if floor is None else floor)


def seams(g, f, step, *, mat="bronze_dark", far="metal_panel_light", w=.03, z=None):
    """Upright joints of metal panels, left out where an opening stands."""
    n = max(2, round(f.L / step)); joints(f, [u for u in (f.L * k / n for k in range(1, n)) if g.free(f, u - .08, u + .08, f.z0, f.z1, 0)], (), far=far, w=w, z=z)


def sheet(b, x0, x1, y0, z0, y1, z1, mat, tint=None, *, t=.16, rim=None, rtint=None, under="metal_taupe_light", utint=90, skip="", lod=ALL):
    """One plane of a roof that rises or falls along y, as a thin slab with its rims and its underside. skip: rims left out (F -y, B +y, L -x, R +x)."""
    Z = lambda y, d=0.0: z0 + (z1 - z0) * (y - y0) / (y1 - y0) - d; P = lambda x, y, d=0.0: (x, y, Z(y, d))
    b.quad(P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1), mat, tint=tint, lod=lod); b.quad(P(x0, y1, t), P(x1, y1, t), P(x1, y0, t), P(x0, y0, t), under, tint=utint, lod=MID)
    for s, a, c in (("F", (x0, y0), (x1, y0)), ("R", (x1, y0), (x1, y1)), ("B", (x1, y1), (x0, y1)), ("L", (x0, y1), (x0, y0))): s in skip or b.quad(P(*a, t), P(*c, t), P(*c), P(*a), rim or mat, tint=tint if rim is None else rtint, lod=lod)


def end_wall(f, pts, mat, tint=None, lod=ALL):
    """Upper part of an end wall up to the slopes of the roof: pts = [(along the wall, height), ...], counter-clockwise as seen from outside."""
    with f.on(0, 0) as p: p.poly([(u, 0, z) for u, z in pts], mat, tint=tint, lod=lod)


def rainpipe(g, f, u, z, *, out=.2, r=.055, mat="metal_panel_light", tint=None):
    """Pipe from a gutter that hangs `out` before the wall at height z down to the ground."""
    if g.free(f, u - .1, u + .1, f.z0, f.z1, 0):
        with f.on(u, 0) as p: p.pipe([(0, -out, z), (0, -.1, z - .3), (0, -.1, float(f.gr[g.over(f, u - .1, u + .1)].max()) + .12)], r, mat, n=(6, 4, 0), tint=tint) if tint is not None else p.pipe([(0, -out, z), (0, -.1, z - .3), (0, -.1, float(f.gr[g.over(f, u - .1, u + .1)].max()) + .12)], r, mat, n=(6, 4, 0))


@special("way/51306550")
def safety_store(g):
    """Storehouse of the office for environmental health and safety (way 51306550), the last hall of the works yard: a long low box of pale metal panels under one white membrane that falls to the rear by a third of a metre.
    Roof from the lidar of 2018 and four aerial photographs, pale walls from the leaning aerials of 2023 and 2025; what stands in the walls is a guess."""
    b, q, G, low, put = works(g); B = g.shell("part0"); front, right, rear, left = faces(B.w); WH = "metal_panel_light"; Z = lambda y: -3.2 - .025 * y; U = lambda f, x, y: float(f.u_of(x, y)); X0, X1, Y0, Y1 = -.3, 37.24, -.46, 12.18
    for f in B.w: f.z1 = -3.55
    sheet(b, -.5, 37.75, -.62, Z(-.62), 12.65, Z(12.65), "roof_membrane", 100, t=.42, rim=WH, rtint=110, under=WH); b.box(-.52, 37.77, -.68, -.5, -3.66, -3.02, WH, skip="", tint=150, bevel=0, lod=ALL)
    b.box(-.5, 37.75, 12.65, 12.8, Z(12.65) - .22, Z(12.65) - .03, WH, skip="F", tint=96, bevel=0, lod=MID); [rainpipe(g, rear, U(rear, x, Y1), Z(12.65) - .2, out=.55) for x in (.4, 12.3, 24.9, 36.6)]
    [put(light, front, U(front, x, Y0), -5.75, 1.5, 1.0) for x in (27.2, 30.2)]; put(louvre, front, U(front, 5.2, Y0), -5.2, 2.2, 1.1, mat=WH, tint=100); put(steel_door, front, U(front, 9.6, Y0), low(front, U(front, 9.6, Y0), 1.2) + .04, 1.05, 2.15, mat="paint_grey")
    [put(louvre, rear, U(rear, x, Y1), -4.95, 1.9, .9, mat=WH, tint=100) for x in (8.2, 29.4)]; put(steel_door, rear, U(rear, 18.6, Y1), low(rear, U(rear, 18.6, Y1), 1.2) + .04, 1.05, 2.15, mat="paint_grey"); put(louvre, right, U(right, X1, 6.0), -4.95, 1.9, .9, mat=WH, tint=100); put(louvre, left, U(left, X0, 8.4), -4.95, 1.9, .9, mat=WH, tint=100)
    for f in (front, right, rear, left): seams(g, f, 1.9)
    b.note("Roof, its raised front edge and the pale colour of the walls are measured; louvres, windows, side doors, joints and rain pipes are a guess.")


@special("way/95475041")
def services_a(g):
    """Services building A (way 95475041): stucco under a white roof that falls to the rear; along the whole front a strip of red metal slopes down from a broad parapet that hides the roof from the street. Roofs, parapets and
    machines from the lidar of 2018, colours from the aerial photographs of 2019 to 2025, the blank cream end wall from the leaning one of 2023; windows and rear wall are a guess."""
    b, q, G, low, put = works(g, "stucco_cream"); B = g.shell("base"); w, wt = q["wall"][0]["mat"], q["wall"][0]["tint"]; W = list(B.w); front, right, rear, left = W[0], W[3], W[6], W[7]; WH = "metal_panel_light"; U = lambda f, x, y: float(f.u_of(x, y)); X0, X1, Y0, Y1 = .9, 43.6, -.2, 16.5
    red = lambda y: 4.47 + .23 * y; Z = lambda y: 5.387 - .0297 * y; ya, yb, zp = 4.35, 5.25, 6.75
    for f, z in zip(W, (4.3, 4.3, 4.78, 4.78, 4.78, 4.78, 4.76, 4.3)): f.z1 = z
    L = left.L; e = L - (yb - Y0); a = L - (ya - Y0); end_wall(left, [(0, 4.3), (L, 4.3), (a, red(ya) - .1), (a, zp - .02), (e, zp - .02), (e, Z(yb) - .1), (0, Z(Y1) - .1)], w, wt); end_wall(W[1], [(0, 4.3), (W[1].L, 4.3), (W[1].L, red(2.3) - .1)], w, wt)
    b.poly([(X1, 2.3, 4.9), (X1, ya, 4.9), (X1, ya, red(ya) - .1), (X1, 2.3, red(2.3) - .1)], w, tint=wt, lod=MID)
    sheet(b, X0 - .14, X1 + .14, Y0 - .2, red(Y0 - .2), ya, red(ya), "roof_metal_rose", 190, t=.16); b.box(X0 - .14, X1 + .14, Y0 - .33, Y0 - .2, red(Y0 - .2) - .17, red(Y0 - .2) - .03, "roof_metal_rose", skip="B", tint=120, bevel=0, lod=MID)
    b.box(X0, 44.75, ya, yb, 4.9, zp - .02, w, skip="LD", tint=wt, bevel=0); b.box(43.85, 44.75, yb, 13.2, 4.9, 6.63, w, skip="FD", tint=wt, bevel=0)
    for x0, x1, y0, y1, z in ((X0 - .05, 44.8, ya - .05, yb + .05, zp), (43.8, 44.8, yb + .05, 13.25, 6.65)): b.box(x0, x1, y0, y1, z - .1, z, WH, skip="D" if z == zp else "FD", tint=190, bevel=0, lod=ALL)
    sheet(b, X0 - .12, X1 - .05, yb, Z(yb), Y1 + .16, Z(Y1 + .16), "roof_tpo", 12, t=.24, rim=WH, rtint=150, skip="F"); b.box(X1 - .05, 46.42, 2.18, Y1 + .12, 4.72, 4.95, WH, skip="", top="roof_membrane", tint=60, bevel=0, lod=ALL); b.box(44.13, 46.27, Y1 + .12, 19.27, 4.72, 4.95, WH, skip="F", top="roof_membrane", tint=60, bevel=0, lod=ALL)
    b.box(X0 - .12, X1 - .05, Y1 + .16, Y1 + .3, Z(Y1) - .2, Z(Y1) - .04, WH, skip="F", tint=110, bevel=0, lod=MID); [rainpipe(g, rear, U(rear, x, Y1), Z(Y1) - .2, out=.22) for x in (1.3, 11.4, 22.0, 32.6, 43.0)]; [rainpipe(g, front, U(front, x, Y0), red(Y0 - .2) - .15, out=.26) for x in (1.3, 12.4, 33.4, 43.2)]
    # ------------------------------------------------------------ front: windows left and right of the entrance under its flat canopy
    for x in (3.4, 6.9, 10.4, 14.5, 18.0, 27.8, 31.3, 35.6, 39.1, 41.9): u = U(front, x, Y0); put(light, front, u, max(1.9, low(front, u, 1.8) + .7), 1.7, 1.35, cols=2)
    with front.on(U(front, 22.9, Y0), 0) as p: p.box(-2.3, 2.3, -1.45, 0, 3.52, 3.7, "metal_taupe", skip="B", bevel=0, lod=ALL); [p.pipe([(x, -1.3, 3.6), (x, -.02, 4.22)], .02, "metal_taupe", n=(4, 0, 0)) for x in (-1.9, 1.9)]
    for x in (4.2, 8.4, 12.6, 27.0, 31.2): put(light, rear, U(rear, x, Y1), 1.95, 1.5, 1.15, cols=2)
    put(louvre, rear, U(rear, 17.6, Y1), 1.9, 2.0, 1.4, tint=110); put(shutter, rear, U(rear, 22.0 + 2.2, Y1), low(rear, U(rear, 24.2, Y1), 2.6) + .05, 2.4, 2.5, tint=110); put(louvre, left, U(left, X0, 12.6), 3.1, 1.6, .9, tint=110)
    put(steel_door, right, U(right, 46.2, 9.5), low(right, U(right, 46.2, 9.5), 1.2) + .05, 1.0, 2.1, mat="paint_grey"); put(light, right, U(right, 46.2, 5.5), 3.1, 1.2, .9); put(light, right, U(right, 46.2, 13.5), 3.1, 1.2, .9)
    b.note("The strip of red metal, both parapets, the fall of the white roof and the large unit are measured; windows, canopy, rear openings and rain pipes are a guess.")


@special("way/95475030")
def services_b(g):
    """Services building B (way 95475030), dug into the slope between building A and the yard: a long low hall under a gravel roof at the height of the ground behind it, with a glazed monitor and a row of machines, and at its south-east
    end a block one storey higher under a white membrane. Heights, parapets, monitor and machines from the lidar of 2018, colours from the aerial photographs of 2019 to 2025; the walls toward the yard always lie in the shade there
    and are a guess."""
    b, q, G, low, put = works(g); B, T = g.shell("base"), g.shell("tall"); w, wt = q["wall"][0]["mat"], q["wall"][0]["tint"]; WH = "metal_panel_light"; U = lambda f, x, y: float(f.u_of(x, y)); f0, r0, b0, l0 = faces(B.w); f1, r1, b1, l1 = faces(T.w); x0, xm, x1, y0, y1, yt = -.45, 14.5, 55.0, -.05, 16.4, 16.5
    for f, z in ((f0, 1.45), (r0, 1.42), (b0, 1.42), (l0, 1.0), (f1, 4.6), (r1, 4.45), (b1, 4.5), (l1, 4.5)): f.z1 = z
    lid(b, [(x0, y0), (xm, y0), (xm, yt), (x0, yt)], 4.1, [.5, .35, .4, .4], "roof_membrane", w, thick=.36, tint=wt, rtint=10, cap=WH, ctint=150); lid(b, [(xm, y0), (x1, y0), (x1, y1), (xm, y1)], 1.02, [.43, .4, .4, 0], "roof_gravel", w, thick=.36, tint=wt, rtint=12, cap=WH, ctint=140)
    # ------------------------------------------------------------ the lean-to beside the block, the monitor
    b.box(xm, 16.4, 1.45, 8.25, 1.02, 4.12, "metal_taupe_light", skip="LDT", tint=130, bevel=0, collide=True); b.box(xm, 16.48, 1.37, 8.33, 4.1, 4.22, "metal_taupe_light", skip="LD", top="roof_gravel_tan", tint=110, bevel=0, lod=ALL)
    for y in (2.8, 4.15, 5.5, 6.85): b.box(16.4, 16.43, y - .03, y + .03, 1.05, 4.1, "metal_taupe_light", skip="LTD", tint=90, bevel=0, lod=FINE)
    with b.at(16.4, 5.5, 1.02, rot=90) as p: slats(p, -.9, .9, 1.5, 2.6, y=-.03, mat="louver", posts=1)
    a, c, d, e = 17.95, 23.95, 4.75, 15.65; Z = lambda x, y, k=0.0: 2.28 - .033 * (y - 9.7) + .05 * (x - 21) - k; Q = lambda x, y, k=0.0: (x, y, Z(x, y, k))
    for p0, p1 in (((a, d), (c, d)), ((c, d), (c, e)), ((c, e), (a, e)), ((a, e), (a, d))):
        b.quad((*p0, 1.02), (*p1, 1.02), Q(*p1, .1), Q(*p0, .1), WH, tint=70); o = np.array([p1[1] - p0[1], p0[0] - p1[0]]); o = o / np.hypot(*o) * .07; v0, v1 = np.array(p0) + o, np.array(p1) + o; b.quad((*v0, Z(*p0, .14)), (*v1, Z(*p1, .14)), (*v1, Z(*p1)), (*v0, Z(*p0)), WH, tint=170, lod=MID)
    for u0, u1, m, t in ((a - .07, 20.0, "roof_tpo", 110), (20.0, 22.95, "roof_gravel_dark", 235), (22.95, c + .07, WH, 96)): b.quad(Q(u0, d - .07), Q(u1, d - .07), Q(u1, e + .07), Q(u0, e + .07), m, tint=t)
    for x in np.arange(20.3, 22.9, .42): b.quad(Q(x - .03, d, -.02), Q(x + .03, d, -.02), Q(x + .03, e, -.02), Q(x - .03, e, -.02), "metal_taupe_light", tint=40, lod=MID if round((x - 20.3) / .42) % 2 else FINE)
    b.collide_box(a, c, d, e, 1.0, 2.4)
    for y in (6.6, 10.2, 13.8):
        with b.at(c, y, 1.02, rot=90) as p: slats(p, -1.3, 1.3, .22, .95, y=-.03, mat="louver", posts=1)
        with b.at(a, y, 1.02, rot=270) as p: slats(p, -1.3, 1.3, .22, .7, y=-.03, mat="louver", posts=1)
    # ------------------------------------------------------------ walls of the block: two storeys toward the yard, one behind
    for x in (2.2, 5.6, 9.0, 12.4): put(light, f1, U(f1, x, y0), 1.7, 1.8, 1.35)
    put(shutter, f1, U(f1, 4.0, y0), low(f1, U(f1, 4.0, y0), 3.2) + .05, 3.0, 3.0, tint=110); put(steel_door, f1, U(f1, 7.4, y0), low(f1, U(f1, 7.4, y0), 1.2) + .05, 1.05, 2.15, mat="paint_grey"); [put(light, f1, U(f1, x, y0), -1.75, 1.8, 1.35) for x in (9.6, 12.4)]
    for x in (2.4, 6.0, 12.6): put(light, b1, U(b1, x, yt), 2.3, 1.5, 1.1)
    put(steel_door, b1, U(b1, 9.4, yt), low(b1, U(b1, 9.4, yt), 1.2) + .05, 1.05, 2.15, mat="paint_grey"); put(steel_door, r1, U(r1, xm, 14.6), 1.1, 1.0, 2.1, mat="paint_grey"); put(louvre, r1, U(r1, xm, 11.4), 2.3, 1.8, 1.1, tint=110); [put(light, l1, U(l1, x0, y), 1.9, 1.5, 1.2) for y in (3.2, 13.6)]
    # ------------------------------------------------------------ walls of the hall
    [put(light, f0, U(f0, x, y0), -1.85, 1.8, 1.4) for x in (19.4, 22.8, 26.2, 46.6, 50.0, 53.2)]; put(steel_door, f0, U(f0, 29.6, y0), low(f0, U(f0, 29.6, y0), 1.2) + .05, 1.05, 2.15, mat="paint_grey"); put(louvre, f0, U(f0, 32.2, y0), -1.75, 1.6, 1.2, tint=110)
    put(louvre, r0, U(r0, x1, 11.2), -.75, 2.0, 1.2, tint=110); put(steel_door, r0, U(r0, x1, 4.4), low(r0, U(r0, x1, 4.4), 1.2) + .05, 1.05, 2.15, mat="paint_grey"); joints(f0, [f0.L * k / 6 for k in range(1, 6) if g.free(f0, f0.L * k / 6 - .1, f0.L * k / 6 + .1, f0.z0, f0.z1, 0)], (), far="metal_taupe_light")
    for f, xs, z in ((f1, (.2, 14.1), 4.0), (f0, (18.0, 34.1, 45.0), .9)):
        for x in xs:
            u = U(f, x, y0)
            if g.free(f, u - .2, u + .2, f.z0, f.z1, 0):
                with f.on(u, z - .35) as p: p.box(-.17, .17, -.2, 0, 0, .3, WH, skip="B", tint=100, bevel=0, lod=FINE)
                rainpipe(g, f, u, z - .3, out=.12)
    b.note("Roofs, parapets, monitor, lean-to and the brick of the block's west side are measured; doors, windows, louvres and rain pipes toward the yard are a guess, the yard lies in the shade in every photograph.")


@special("way/51278657")
def services_c(g):
    """Services building C (way 51278657): a tall metal hall under one plane of light red standing-seam metal that rises by three quarters of a metre to the rear, with a white flashing along the upper edge. Roof from the lidar of 2018 and
    the aerial photographs of 2019 to 2025; trailers backed against the front in 2019 speak for loading docks there; walls, doors and windows are a guess."""
    b, q, G, low, put = works(g); B = g.shell("part0"); front, right, rear, left = faces(B.w); w, wt = "metal_panel_light", 120; U = lambda f, x, y: float(f.u_of(x, y)); X0, X1, Y0, Y1 = .68, 55.31, -.24, 17.32; Z = lambda y: 2.246 + .042 * y; RED, rt = "roof_metal_rose", 34
    for f, z in ((front, Z(Y0) - .1), (right, Z(Y0) - .1), (rear, Z(Y1) - .1), (left, Z(Y0) - .1)): f.z1 = z
    end_wall(right, [(0, Z(Y0) - .1), (right.L, Z(Y0) - .1), (right.L, Z(Y1) - .1)], w, wt); end_wall(left, [(0, Z(Y0) - .1), (left.L, Z(Y0) - .1), (0, Z(Y1) - .1)], w, wt)
    a, c, d, e = .04, 55.75, -.62, 17.72; sheet(b, a, c, d, Z(d), e, Z(e), RED, rt, t=.18, rim=w, rtint=150); b.box(a, c, e - .32, e + .05, Z(e) - .24, Z(e) + .14, w, skip="D", tint=185, bevel=0, lod=ALL)
    for x0, x1 in ((c - .42, c + .02), (a - .02, a + .16)): b.quad((x0, d, Z(d) + .03), (x1, d, Z(d) + .03), (x1, e - .32, Z(e - .32) + .03), (x0, e - .32, Z(e - .32) + .03), w, tint=185, lod=ALL)
    b.box(a, c, d - .15, d, Z(d) - .2, Z(d) - .03, w, skip="B", tint=110, bevel=0, lod=MID); [rainpipe(g, front, U(front, x, Y0), Z(d) - .18, out=.42) for x in (1.2, 9.0, 18.6, 29.9, 38.0, 46.0, 54.8)]
    # ------------------------------------------------------------ front: loading docks, high windows
    for x in (40.6, 48.6): put(shutter, front, U(front, x, Y0), low(front, U(front, x, Y0), 3.4) + .05, 3.2, 3.4, tint=110)
    for x in (4.4, 13.8, 23.2, 32.6, 42.0, 51.4): put(light, front, U(front, x, Y0), -.7, 2.6, 1.1, cols=3)
    [put(light, front, U(front, x, Y0), -4.7, 1.6, 1.3) for x in (3.6, 7.4, 15.4)]; put(steel_door, front, U(front, 21.6, Y0), low(front, U(front, 21.6, Y0), 1.2) + .05, 1.05, 2.15, mat="paint_grey"); put(steel_door, front, U(front, 52.6, Y0), low(front, U(front, 52.6, Y0), 1.2) + .05, 1.05, 2.15, mat="paint_grey")
    # ------------------------------------------------------------ ends and rear
    put(shutter, right, U(right, X1, 5.2), low(right, U(right, X1, 5.2), 3.8) + .05, 3.6, 3.6, tint=110); put(steel_door, right, U(right, X1, 9.6), low(right, U(right, X1, 9.6), 1.2) + .05, 1.05, 2.15, mat="paint_grey"); [put(louvre, f, U(f, x, y), -.2, 2.4, 1.3, mat=w, tint=96) for f, x, y in ((right, X1, 8.6), (left, X0, 8.6))]
    [put(light, left, U(left, X0, y), -4.4, 1.6, 1.3) for y in (4.2, 12.6)]; [put(louvre, rear, U(rear, x, Y1), .2, 2.4, 1.3, mat=w, tint=96) for x in (9.8, 28.0, 46.2)]; put(steel_door, rear, U(rear, 20.0, Y1), low(rear, U(rear, 20.0, Y1), 1.2) + .05, 1.05, 2.15, mat="paint_grey")
    for f in (front, right, rear, left): seams(g, f, 3.05, z=(-2.0, f.z1))
    b.shadow(*prism_mesh(np.array([(a, 8.5), (c, 8.5), (c, e), (a, e)]), 1.5, 2.7)); b.note("The plane of the roof, its white upper flashing and the fan on it are measured; walls, loading docks, windows, louvres and rain pipes are a guess.")


@special("way/51315226")
def services_d(g):
    """Services building D (way 51315226): a square hall of pale metal panels under a very low gabled roof of light red standing-seam metal with white rakes; on it one large and three small white ventilators. Roof from the lidar of
    2018 and four aerial photographs, the pale walls and the four small windows of the west side from the leaning aerials of 2023 and 2025; the other openings are a guess."""
    b, q, G, low, put = works(g); B = g.shell("part0"); front, right, rear, left = faces(B.w); w, wt = q["wall"][0]["mat"], q["wall"][0]["tint"]; U = lambda f, x, y: float(f.u_of(x, y)); X0, X1, Y0, Y1 = -.17, 30.63, -1.02, 24.0; RED, rt = "roof_metal_rose", 30
    yr, zr, s0, s1 = 10.35, -.02, .085, .079; Z = lambda y: zr - (s0 * (yr - y) if y < yr else s1 * (y - yr)); a, c, d, e = -.48, 30.93, -1.2, 24.45
    for f, z in ((front, Z(Y0) - .1), (right, Z(Y1) - .1), (rear, Z(Y1) - .1), (left, Z(Y1) - .1)): f.z1 = z
    z1 = Z(Y1) - .1; end_wall(right, [(0, z1), (right.L, z1), (yr - Y0, zr - .1), (0, Z(Y0) - .1)], w, wt); end_wall(left, [(0, z1), (left.L, z1), (left.L, Z(Y0) - .1), (Y1 - yr, zr - .1)], w, wt)
    sheet(b, a, c, d, Z(d), yr, zr, RED, rt, rim=w, rtint=160, skip="B"); sheet(b, a, c, yr, zr, e, Z(e), RED, rt - 14, rim=w, rtint=160, skip="F")
    for x0, x1 in ((a - .02, a + .42), (c - .42, c + .02)): [b.quad((x0, y0, Z(y0) + .03), (x1, y0, Z(y0) + .03), (x1, y1, Z(y1) + .03), (x0, y1, Z(y1) + .03), w, tint=180) for y0, y1 in ((d, yr), (yr, e))]
    for y0, y1, h0, h1 in ((yr - .2, yr, .015, .035), (yr, yr + .2, .035, .015)): b.quad((a + .42, y0, zr + h0), (c - .42, y0, zr + h0), (c - .42, y1, zr + h1), (a + .42, y1, zr + h1), RED, tint=0, lod=MID)
    for y0, y1, y, k in ((d - .14, d, d, "B"), (e, e + .14, e, "F")): b.box(a, c, y0, y1, Z(y) - .2, Z(y) - .03, w, skip=k, tint=110, bevel=0, lod=MID)
    [rainpipe(g, front, U(front, x, Y0), Z(d) - .18, out=.24) for x in (.2, 5.6, 13.0, 21.6, 30.2)]; [rainpipe(g, rear, U(rear, x, Y1), Z(e) - .18, out=.5) for x in (.2, 7.8, 15.4, 23.0, 30.2)]
    # ------------------------------------------------------------ the four small windows seen in the west wall, the same rhythm carried round the house
    for y in (3.5, 7.2, 10.4, 13.6): put(light, left, U(left, X0, y), -3.7, .95, .95, cols=1)
    [put(light, right, U(right, X1, y), -3.7, .95, .95, cols=1) for y in (3.5, 7.2, 16.0, 19.4)]; [put(light, rear, U(rear, x, Y1), -3.7, .95, .95, cols=1) for x in (3.2, 6.6, 14.2, 25.4, 28.6)]; [put(light, front, U(front, x, Y0), -3.9, .95, .95, cols=1) for x in (3.4, 22.6, 25.2)]
    put(steel_door, right, U(right, X1, 11.2), low(right, U(right, X1, 11.2), 1.2) + .05, 1.05, 2.15, mat="paint_grey"); put(shutter, rear, U(rear, 20.0, Y1), low(rear, U(rear, 20.0, Y1), 3.8) + .05, 3.6, 3.8, tint=110); put(steel_door, rear, U(rear, 10.6, Y1), low(rear, U(rear, 10.6, Y1), 1.2) + .05, 1.05, 2.15, mat="paint_grey"); put(steel_door, left, U(left, X0, 18.4), low(left, U(left, X0, 18.4), 1.2) + .05, 1.05, 2.15, mat="paint_grey")
    for f in (front, right, rear, left): seams(g, f, 1.83)
    b.shadow(*prism_mesh(np.array([(a, 4.5), (c, 4.5), (c, 16.5), (a, 16.5)]), -1.6, -.45)); b.note("Roof, rakes, ventilators and the four windows of the west wall are measured; the other windows, doors and rain pipes are a guess.")


@special("way/51307755")
def services_e(g):
    """Services building E (way 51307755): a high barn of pale metal panels. A gabled roof of tan metal with its ridge nearer to the yard, whose rear slope goes on, less steep, over a lean-to along the north side; beside the lean-to a
    white box. Roofs from the lidar of 2018 and four aerial photographs; the pale west gable with two high openings and a door, and the awning of the front from the leaning aerials of 2023 and 2025; the rest of the walls is a guess."""
    b, q, G, low, put = works(g); B, S = g.shell("part0"), g.shell("part1"); front, right, rear, left = faces(B.w); _, r1, b1, l1 = faces(S.w); w, wt = q["wall"][0]["mat"], q["wall"][0]["tint"]; TAN = "metal_taupe_light"; U = lambda f, x, y: float(f.u_of(x, y)); X0, X1, Y0, Y1, Y2 = -.02, 35.07, -.73, 15.44, 21.15
    yr, zr, s0, s1, ys, zs = 7.28, 3.53, .613, .589, 15.62, -1.38; Z = lambda y: zr - (s0 * (yr - y) if y < yr else s1 * (y - yr)); V = lambda y: zs - .285 * (y - ys); a, c, d, e, h = -.5, 35.85, -1.18, 15.8, 21.75; xl = 24.9
    for f, z in ((front, Z(Y0) - .12), (right, Z(Y1) - .12), (rear, Z(Y1) - .12), (left, Z(Y1) - .12), (r1, V(Y2) - .1), (b1, V(Y2) - .1), (l1, V(Y2) - .1)): f.z1 = z
    z1 = Z(Y1) - .12; end_wall(right, [(0, z1), (right.L, z1), (yr - Y0, zr - .12), (0, Z(Y0) - .12)], w, wt); end_wall(left, [(0, z1), (left.L, z1), (left.L, Z(Y0) - .12), (Y1 - yr, zr - .12)], w, wt)
    z2, ya = V(Y2) - .1, 15.84; end_wall(r1, [(0, z2), (r1.L, z2), (0, V(ya) - .1)], w, wt); end_wall(l1, [(0, z2), (l1.L, z2), (l1.L, V(ya) - .1)], w, wt)
    for x, s in ((X0, 1), (24.53, -1)): v = [(x, ya, -7.0), (x, Y1, -7.0), (x, Y1, V(ya) - .1), (x, ya, V(ya) - .1)]; b.quad(*(v if s > 0 else v[::-1]), w, tint=wt)
    sheet(b, a, c, d, Z(d), yr, zr, TAN, 235, rim=w, rtint=150, skip="B"); sheet(b, a, xl, yr, zr, ys, zs, TAN, 235, rim=w, rtint=150, skip="FBR"); sheet(b, xl, c, yr, zr, e, Z(e), TAN, 235, rim=w, rtint=150, skip="FL"); sheet(b, a, xl, ys, zs, h, V(h), TAN, 235, rim=w, rtint=150, skip="F")
    for y0, y1, h0, h1 in ((yr - .22, yr, -.085, .05), (yr, yr + .22, .05, -.08)): b.quad((a, y0, zr + h0), (c, y0, zr + h0), (c, y1, zr + h1), (a, y1, zr + h1), TAN, tint=150, lod=MID)
    for k, x in enumerate(np.arange(a + .61, c - .2, .61)):                                                            # standing seams, every fourth one also from the air
        lv = MID if k % 4 == 1 else FINE
        for P in (((d, Z(d)), (yr, zr)), ((yr, zr), (ys, zs) if x < xl else (e, Z(e))), ((ys, zs), (h, V(h))) if x < xl else None):
            if P: (u0, h0), (u1, h1) = P; b.quad((x - .022, u0, h0 + .022), (x + .022, u0, h0 + .022), (x + .022, u1, h1 + .022), (x - .022, u1, h1 + .022), TAN, tint=130, lod=lv)
    for x0, x1, y0, y1, z, k in ((a, c, d - .13, d, Z(d), "B"), (a, xl, h, h + .13, V(h), "F"), (xl, c, e, e + .13, Z(e), "F")): b.box(x0, x1, y0, y1, z - .2, z - .03, w, skip=k, tint=96, bevel=0, lod=MID)
    [rainpipe(g, front, U(front, x, Y0), Z(d) - .18, out=.52) for x in (.3, 8.2, 20.4, 27.9, 34.8)]; [rainpipe(g, b1, U(b1, x, Y2), V(h) - .18, out=.66) for x in (.3, 8.4, 16.4, 24.2)]
    # ------------------------------------------------------------ west gable as photographed; front with its awning over a wide shop window
    for y in (3.9, 10.2): put(louvre, left, U(left, X0, y), -1.75, 1.0, 1.35, tint=20)
    put(steel_door, left, U(left, X0, 3.3), low(left, U(left, X0, 3.3), 1.2) + .05, 1.05, 2.2, mat="paint_grey", tint=60)
    x0, x1, y0, za, zb = 12.65, 16.75, -2.25, -2.42, -2.05; sheet(b, x0, x1, y0, za, Y0, zb, w, 150, t=.12, rim=w, rtint=110, skip="B"); [b.pipe([(x, y0 + .12, za - .06), (x, Y0, za - 1.0)], .035, "metal_taupe", n=(4, 0, 0)) for x in (x0 + .15, (x0 + x1) / 2, x1 - .15)]
    put(light, front, U(front, 14.35, Y0), low(front, U(front, 14.35, Y0), 2.8) + .06, 2.8, 2.5, cols=3, rows=2, use="lobby"); [put(light, front, U(front, x, Y0), -4.9, 1.7, 1.25) for x in (2.6, 6.2, 22.4, 25.6, 28.6)]
    [put(louvre, right, U(right, X1, y), -1.75, 1.0, 1.35, tint=20) for y in (3.9, 10.2)]; put(shutter, right, U(right, X1, 7.2), low(right, U(right, X1, 7.2), 3.8) + .05, 3.6, 3.6, tint=110); put(steel_door, right, U(right, X1, 12.6), low(right, U(right, X1, 12.6), 1.2) + .05, 1.05, 2.15, mat="paint_grey")
    [put(light, b1, U(b1, x, Y2), -4.35, 1.3, .7) for x in (3.6, 7.8, 16.2, 20.4)]; put(steel_door, b1, U(b1, 12.0, Y2), low(b1, U(b1, 12.0, Y2), 1.1) + .02, 1.0, 1.9, mat="paint_grey"); put(louvre, rear, U(rear, 32.2, Y1), -3.6, 1.8, 1.0, mat=w, tint=100); put(steel_door, rear, U(rear, 29.9, Y1), low(rear, U(rear, 29.9, Y1), 1.2) + .05, 1.05, 2.15, mat="paint_grey")
    for f in (front, right, left, b1): seams(g, f, 1.83)
    # ------------------------------------------------------------ the white box beside the lean-to
    x0, x1, y0, y1 = 24.95, 28.4, 16.75, 21.75; zg = min(G(x, y) for x in (x0, x1) for y in (y0, y1)); b.box(x0, x1, y0, y1, zg - .6, -2.72, w, skip="DT", tint=165, bevel=0, collide=True); sheet(b, x0 - .08, x1 + .08, y0 - .1, -2.76, y1 + .1, -2.56, "roof_membrane", 70, t=.12, rim=w, rtint=190, under=w)
    for y in np.arange(y0 + .62, y1 - .2, .62): b.box(x1, x1 + .03, y - .03, y + .03, zg + .1, -2.8, w, skip="LTD", tint=110, bevel=0, lod=FINE)
    with b.at(x1, 19.3, G(x1 + .3, 19.3) + .08, rot=90) as p: p.frame(-.55, .55, 0, 2.1, (.07, .07, 0, .07), -.05, 0, "metal_taupe", lod=FINE); p.quad((-.5, -.035, 0), (.5, -.035, 0), (.5, -.035, 2.05), (-.5, -.035, 2.05), "paint_grey", tint=110, lod=MID)
    b.shadow(*prism_mesh(np.array([(a, 3.6), (c, 3.6), (c, 11.4), (a, 11.4)]), -2.0, 1.4)); b.shadow(*prism_mesh(np.array([(a, 6.0), (c, 6.0), (c, 8.7), (a, 8.7)]), 1.0, 2.9))
    b.note("Roofs, the lean-to, the white box, the awning, the colour of the walls and the openings of the west gable are measured; the other windows, doors, louvres and rain pipes are a guess.")


@special("way/51288404")
def north_shop(g):
    """Services building F, the North Shop (way 51288404): a flat-roofed hall and, joined to its end, a gabled one whose metal roof is pale red toward the yard and behind half white, half brown; a lean-to at the west end, a low shed in
    the corner behind, and a thick jacketed pipe that crosses the rear yard on posts and goes down into the slope of the railway. All roofs and the pipe from the lidar of 2018 and four aerial photographs; walls, doors and windows are a guess."""
    b, q, G, low, put = works(g); L, F, S, N = [g.shell(f"part{k}") for k in range(4)]; w, wt = q["wall"][0]["mat"], q["wall"][0]["tint"]; WH = "metal_panel_light"; U = lambda f, x, y: float(f.u_of(x, y)); f0, r0, b0, l0 = faces(L.w); f1, r1, b1, l1 = faces(F.w); f2, r2, b2, l2 = faces(S.w); f3, r3, b3, l3 = faces(N.w)
    yr, zr, s0, s1 = 5.75, 4.32, .49, .49; Z = lambda y: zr - (s0 * (yr - y) if y < yr else s1 * (y - yr)); RED, BR = "roof_metal_rose", "metal_taupe_light"; Y0, Y1 = -.72, 12.76
    for r, z in ((L.w, -2.78), (F.w, 1.12), (S.w, -.57), (N.w, Z(Y1) - .1)):
        for f in r: f.z1 = z
    f3.z1 = Z(Y0) - .1; f2.z1 = .42; z1 = Z(Y1) - .1
    end_wall(r3, [(0, z1), (r3.L, z1), (yr - Y0, zr - .1), (0, Z(Y0) - .1)], w, wt); end_wall(l3, [(0, z1), (l3.L, z1), (l3.L, Z(Y0) - .1), (Y1 - yr, zr - .1)], w, wt)
    end_wall(r2, [(0, -.57), (r2.L, -.57), (0, .42)], w, wt); end_wall(l2, [(0, -.57), (l2.L, -.57), (l2.L, .42)], w, wt)
    # ------------------------------------------------------------ roofs: gabled hall, flat hall, shed, lean-to
    a, m, c, d, e = 39.98, 57.6, 78.2, -1.2, 13.15; sheet(b, a, c, d, Z(d), yr, zr, RED, 96, rim=WH, rtint=120, skip="B"); sheet(b, a, m, yr, zr, e, Z(e), "roof_membrane", 92, rim=WH, rtint=140, skip="FR"); sheet(b, m, c, yr, zr, e, Z(e), BR, 150, rim=BR, rtint=100, skip="FL")
    for x in np.arange(a + .61, c - .2, .61):
        k = int(round((x - a) / .61)); lv = MID if k % 4 == 1 else FINE
        for y0, y1, h0, h1, mt, t in ((d, yr, Z(d), zr, RED, 40), (yr, e, zr, Z(e), "roof_membrane" if x < m else BR, 20 if x < m else 90)): b.quad((x - .022, y0, h0 + .022), (x + .022, y0, h0 + .022), (x + .022, y1, h1 + .022), (x - .022, y1, h1 + .022), mt, tint=t, lod=lv)
    for y0, y1, h0, h1 in ((yr - .2, yr, -.06, .05), (yr, yr + .2, .05, -.06)): b.quad((a, y0, zr + h0), (c, y0, zr + h0), (c, y1, zr + h1), (a, y1, zr + h1), WH, tint=80, lod=MID)
    sheet(b, 2.72, 40.46, -1.2, 1.2, 9.24, 1.28, "roof_membrane", 14, t=.34, rim=WH, rtint=130, skip="R"); sheet(b, 30.45, 40.4, 9.24, .52, 13.2, -.58, "roof_membrane", 100, t=.16, rim=WH, rtint=130, skip="F"); b.quad((30.45, 9.24, .36), (40.4, 9.24, .36), (40.4, 9.24, .52), (30.45, 9.24, .52), WH, tint=130, lod=MID)
    sheet(b, -.95, 2.96, -1.1, -2.62, 9.15, -2.7, "roof_membrane_grey", 120, t=.16, rim=WH, rtint=150, skip="R"); b.box(-1.09, -.95, -1.1, 9.15, -2.86, -2.62, WH, skip="R", tint=190, bevel=0, lod=ALL)
    for x0, x1, y0, y1, z, k in ((a, c, d - .13, d, Z(d), "B"), (a, c, e, e + .13, Z(e), "F"), (2.72, 39.9, -1.33, -1.2, 1.12, "B"), (2.72, 30.4, 9.24, 9.37, 1.2, "F"), (30.45, 40.4, 13.2, 13.33, -.58, "F")): b.box(x0, x1, y0, y1, z - .2, z - .03, WH, skip=k, tint=100, bevel=0, lod=MID)
    [rainpipe(g, f1, U(f1, x, -1.02), .9, out=.24) for x in (3.4, 12.0, 21.6, 30.6)]; [rainpipe(g, f3, U(f3, x, Y0), Z(d) - .18, out=.54) for x in (41.0, 52.6, 60.6, 70.0, 77.4)]; [rainpipe(g, b3, U(b3, x, Y1), Z(e) - .18, out=.45) for x in (52.0, 64.0, 77.4)]; [rainpipe(g, b1, U(b1, x, 8.98), .98, out=.3) for x in (3.4, 12.6, 21.4, 30.0)]
    # ------------------------------------------------------------ the thick pipe to the railway: from the rear corner of the flat hall over the yard, a post under it, down into the slope
    P0, P1 = np.array([4.1, 8.98]), np.array([-4.2, 16.7]); v = (P1 - P0) / np.hypot(*(P1 - P0)); zp = -1.52; J = "insulation_white"; q0, q1 = P0 + v * .5, P1 - v * .9
    b.pipe([(4.1, 8.7, zp), (4.1, 9.25, zp), (*(P0 + v * 1.1), zp), (*q1, zp), (*(P1 - v * .35), zp - .25), (*P1, zp - .8), (*P1, G(*P1) - .3)], .44, J, n=(12, 8, 5), lod=ALL)
    for t in (.36, .72):
        x, y = P0 + (P1 - P0) * t; zg = G(x, y); b.box(x - .1, x + .1, y - .1, y + .1, zg - .2, zp - .5, "galvanized", skip="TD", tint=110, bevel=0, lod=MID, collide=True); b.box(x - .55, x + .55, y - .55, y + .55, zp - .56, zp - .44, "galvanized", skip="", tint=110, bevel=0, lod=MID)
    # ------------------------------------------------------------ openings
    [put(light, f1, U(f1, x, -1.02), -2.2, 1.6, 1.25) for x in (6.4, 10.0, 15.6, 19.2, 32.4)]; put(steel_door, f1, U(f1, 22.9, -1.02), low(f1, U(f1, 22.9, -1.02), 1.2) + .05, 1.05, 2.15, mat="paint_grey"); put(steel_door, f1, U(f1, 13.0, -1.02), low(f1, U(f1, 13.0, -1.02), 1.2) + .05, 1.05, 2.15, mat="paint_grey")
    [put(light, f3, U(f3, x, Y0), max(-1.6, low(f3, U(f3, x, Y0), 1.8) + .9), 1.6, 1.2) for x in (43.6, 54.4, 57.8, 67.0, 70.6, 74.4)]; put(louvre, l3, U(l3, 40.46, yr), 2.2, 1.4, 1.2, tint=100); put(louvre, r3, U(r3, 77.76, yr), 1.6, 1.4, 1.2, tint=100)
    [put(light, b3, U(b3, x, Y1), -1.35, 1.4, 1.0) for x in (54.8, 58.6, 66.6, 70.4)]; put(steel_door, b3, U(b3, 62.4, Y1), low(b3, U(b3, 62.4, Y1), 1.2) + .05, 1.05, 2.15, mat="paint_grey"); [put(light, b1, U(b1, x, 8.98), -1.9, 1.6, 1.1) for x in (8.4, 12.0, 16.4, 24.4)]; put(shutter, b1, U(b1, 20.2, 8.98), low(b1, U(b1, 20.2, 8.98), 3.0) + .05, 2.8, 3.0, tint=110)
    put(shutter, b2, U(b2, 35.6, 12.76), low(b2, U(b2, 35.6, 12.76), 3.0) + .05, 2.8, 2.7, tint=110); put(shutter, l0, U(l0, -.04, 4.0), low(l0, U(l0, -.04, 4.0), 3.0) + .05, 2.8, 2.5, tint=110); put(steel_door, f0, U(f0, 1.4, -1.02), low(f0, U(f0, 1.4, -1.02), 1.2) + .05, 1.05, 2.15, mat="paint_grey")
    b.shadow(*prism_mesh(np.array([(a, 2.6), (c, 2.6), (c, 9.4), (a, 9.4)]), .5, 2.7)); b.note("All roofs, the lean-to, the shed behind and the thick pipe with its line and height are measured; the posts of the pipe, walls, doors, windows, louvres and rain pipes are a guess.")
