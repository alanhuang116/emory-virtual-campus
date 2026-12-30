"""What a rule cannot know: hand-written parts of generated buildings that everybody walks past. One function per building; build.py calls it after the doors and before the windows.

A function works on the Gen object: g.shell("name") finds a piece of own.json, f.put / g.reserve take the place on a wall, g.sp["window"] = None keeps the rule from adding windows,
f.bare = True keeps plinth, gravel and bands away from a wall."""
from __future__ import annotations
import numpy as np, shapely
from shapely.geometry import LineString, Polygon
from kit import *
from kit.mesh import earcut2, unit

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


def curve(q, step):
    """A smooth line through some points (Catmull-Rom), a point about every `step` metres."""
    q = np.array(q, float); q = np.vstack([2 * q[0] - q[1], q, 2 * q[-1] - q[-2]]); out = []
    for i in range(1, len(q) - 2):
        a, c, d, e = q[i - 1:i + 3]; n = max(1, int(np.ceil(np.hypot(*(d - c)) / step))); t = (np.arange(n) / n)[:, None]; out.append(.5 * (2 * c + (d - a) * t + (2 * a - 5 * c + 4 * d - e) * t ** 2 + (3 * c - a - 3 * d + e) * t ** 3))
    return np.vstack(out + [q[-2:-1]])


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
