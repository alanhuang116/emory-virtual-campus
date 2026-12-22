"""Haygood-Hopkins Gate (Philip Shutze 1937, back over Dowman Drive since 2009) with its low marble walls, benches, granite walls and the curved sign wall.

Frame: origin midway between the two pillars, x to the right as one comes from the roundabout, y into the campus. Pillars, caps and ironwork are traced from a rectified
photograph (1 cm), positions and the plan of the sign wall come from the 2018 lidar (pulse energy, 5 to 10 cm). Heights in this file are lidar heights minus 272 m."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "textures")]
import numpy as np
from kit import *
from kit.classical import _glyphs
from kit.mesh import unit
from kit.shapes import simplify
from layout import panels

M, IRON, GLOW, GR = "marble_white", "paint_black", "lamp_glow", "granite_ashlar"
Z0 = -8.0                                               # 272 m in the lidar
PX, IY = 4.083, -.03                                    # pillars stand at x = -PX (HAYGOOD) and +PX (HOPKINS); plane of the ironwork
SC, SR = np.array((16.70, -7.53)), 6.33                 # sign wall: centre of its curve, radius of the slab face
JOINTS = np.degrees([2.365, 2.605, 2.815, 3.115, 3.325, 3.528]) + 89    # its joints, degrees from +x


# ---------------------------------------------------------------------------------------------- stone
class Quarry:
    """The marble shader draws a wall of big panels with joints of its own. Here every stone is modelled, so each gets a piece of one single panel: q(w, h) returns the uv
    offset for a face that spans x ... x + w and z ... z + h in its frame."""
    CALM = {54, 61, 63, 72, 73, 85, 136, 143, 153, 187, 190, 195, 224, 271, 280, 284, 286, 287, 303, 306, 318, 361, 363, 378, 414, 421, 459, 461, 469, 478, 479, 483, 531, 567, 575, 578, 582}   # slabs with few veins: tablets, sign

    def __init__(self, seed): self.s = [s[:4] for s in panels().slabs]; self.r = np.random.default_rng(1937); self.dx = np.floor(seed / 255 * 32) * .8

    def __call__(self, w, h, x=None, z=0.0, calm=False):
        x = -w / 2 if x is None else x; fits = lambda s: s[2] * .1 > w + .03 and s[3] * .1 > h + .03; fit = [s for k, s in enumerate(self.s) if calm and k in self.CALM and fits(s)] or [s for s in self.s if fits(s)] or [max(self.s, key=lambda s: min(s[2] * .1 - w, 0) + min(s[3] * .1 - h, 0))]
        sx, sy, sw, sh = fit[self.r.integers(len(fit))]; a, c = self.r.random(2) * .9 + .05
        return np.array((sx * .1 + (sw * .1 - w) * a - x - self.dx, sy * .1 + (sh * .1 - h) * c - z))

    def tone(self, mid=128, spread=9): return int(mid + self.r.normal() * spread)


def stone(p, q, x0, x1, y0, y1, z0, z1, mat=M, tint=None, **k):
    """A block with eased edges whose four sides and top are different pieces of marble."""
    t = Part(); t.box(x0, x1, y0, y1, z0, z1, mat, **k); tint = q.tone() if tint is None else tint
    for a, w, u0 in (((0, -1), x1 - x0, x0), ((1, 0), y1 - y0, y0), ((0, 1), x1 - x0, -x1), ((-1, 0), y1 - y0, -y1)):
        o = q(w, z1 - z0, u0, z0)
        for g in t.geo:
            for P, N, T in zip(g.P, g.N, g.T): m = N[:, :2] @ a > .9; T[m] = np.c_[P[m][:, :2] @ (-a[1], a[0]), P[m][:, 2]] + o
    o = q(x1 - x0, y1 - y0, x0, y0)
    for l, g in enumerate(t.geo):
        for P, N, T, E, I in zip(g.P, g.N, g.T, g.E, g.I): m = np.abs(N[:, 2]) > .9; T[m] = P[m][:, :2] + o; p.emit(P, I, N, T, E[:, 0], tint=np.full(len(P), tint), lod=(l,))


def lay(p, q, path, profile, *, tint=None, calm=False, **k):
    """One moulded stone: a sweep that lies inside one piece of marble."""
    a, z = profile.ab.T; L = np.linalg.norm(np.diff(np.asarray(path, float), axis=0), axis=1).sum(); h = np.linalg.norm(np.diff(profile.ab, axis=0), axis=1).sum()
    if (np.roll(z, -1) * a - np.roll(a, -1) * z).sum() < 0:                                             # a hollow behind its own chord: the kit would turn it inside out, a foot hidden in the stone below prevents that
        f = Profile(min(0, a.min()), z[0] - .004); f.p += [(a[0], z[0] - .004)] + profile.p[1:]; f.s += [False] + profile.s[1:]; profile = f
    if k.pop("closed", False):                                                                          # round a pillar: one stone per side with mitred ends
        P = np.asarray(path, float); d = unit(np.roll(P, -1, 0) - P); n = len(P); tint = q.tone() if tint is None else tint
        for i in range(n): lay(p, q, [P[i], P[(i + 1) % n]], profile, tint=tint + (i % 2) * 3, cut=((*unit(d[i - 1] + d[i]), 0), (*unit(d[i] + d[(i + 1) % n]), 0)), caps=False, **k)
        return
    o = max(a.max(), 0) + .01                                                                         # a mitred end runs past the end of its path
    with p.at(uv=q(L + 2 * o, h, -o, z[0], calm), tint=q.tone() if tint is None else tint) as s: s.sweep(path, profile, M, **k)


def spline(pts, step):
    """Smooth curve through points, resampled."""
    P = np.asarray(pts, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1) ** .5)]; m = np.empty_like(P); m[1:-1] = (P[2:] - P[:-2]) / (t[2:] - t[:-2])[:, None]
    m[0] = 2 * (P[1] - P[0]) / (t[1] - t[0]) - m[1] if len(P) > 2 else (P[1] - P[0]) / (t[1] - t[0]); m[-1] = 2 * (P[-1] - P[-2]) / (t[-1] - t[-2]) - m[-2] if len(P) > 2 else m[0]; out = [P[:1]]
    for i in range(len(P) - 1):
        n = max(1, int(np.ceil(np.linalg.norm(P[i + 1] - P[i]) / step))); s = np.linspace(0, 1, n + 1)[1:, None]; d = t[i + 1] - t[i]
        out.append((2 * s**3 - 3 * s**2 + 1) * P[i] + (s**3 - 2 * s**2 + s) * d * m[i] + (3 * s**2 - 2 * s**3) * P[i + 1] + (s**3 - s**2) * d * m[i + 1])
    return np.vstack(out)


def cut(path, size):
    """Cut a polyline into pieces of about `size` metres."""
    P = np.asarray(path, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = max(1, int(round(s[-1] / size))); out = []
    for a, c in zip(np.linspace(0, s[-1], n + 1)[:-1], np.linspace(0, s[-1], n + 1)[1:]):
        t = np.r_[a, s[(s > a + .02) & (s < c - .02)], c]; out.append(np.c_[np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])])
    return out


# ---------------------------------------------------------------------------------------------- pillars
SQ = lambda h: [(-h, -h), (h, -h), (h, h), (-h, h)]
SPIRE = ((.473, 4.730), (.335, 4.780), (.228, 4.840), (.168, 4.900), (.125, 4.970), (.102, 5.055), (.0875, 5.135), (.083, 5.215))


def tiled_cap(p, q):
    """The marble lid carved as a small tiled roof: on each side five full pillows between six narrow flat strips that draw together toward the top, a round one on each corner."""
    PITCH, HS = .234, .0425; hump = lambda t: np.sqrt(max(0, 1 - t * t))
    for l in (0, 1):
        pads, th, arc = ((-.95, -.75, -.42, 0, .42, .75, .95), np.radians((0, 14, 32, 58, 90)), (0, 18, 45, 72, 90)) if l == 0 else ((0,), np.radians((0, 45, 90)), (45,)); cols, dark = [], []     # (kind, position, height of the pillow 0 ... 1)
        for k in range(6):
            s = (k - 2.5) * PITCH; a, c = s - HS, s + HS; dark += [len(cols) + 1, len(cols) + 5]          # double columns keep the edges of the strips sharp; a fine dark groove runs along them
            cols += [("s", a, 0), ("s", a, 0), ("s", a + .008, .1), ("s", a + .008, .1), ("s", c - .008, .1), ("s", c - .008, .1), ("s", c, 0), ("s", c, 0)] if l == 0 else [("s", s, 0)]
            if k < 5: cols += [("s", s + PITCH / 2 + t * (PITCH / 2 - HS), hump(t)) for t in pads]
        cols += [("c", a, hump((a - 45) / 48)) for a in arc]; n = len(cols); mid = n - 1 - len(arc) // 2       # the seam between two sides lies on the middle of the corner
        out_p, z_p, out_s, z_s = .5175 + .2175 * np.cos(th), 4.39 + .17 * np.sin(th), .5175 + .208 * np.cos(th), 4.427 + .128 * np.sin(th); f = 1 - .21 * (1 - np.cos(th)); rc = .09 * np.cos(th)
        G = np.empty((4 * n, len(th), 3))
        for i, (kind, a, e) in enumerate(cols):
            o = out_s + (out_p - out_s) * e; z = z_s + (z_p - z_s) * e
            if kind == "s": x, y = a * f, -o
            else: c, t = o - rc, np.radians(a); x, y = c + rc * np.sin(t), -(c + rc * np.cos(t))
            for s in range(4): cs, sn = [(1, 0), (0, 1), (-1, 0), (0, -1)][s]; G[s * n + i] = np.c_[x * cs - y * sn, x * sn + y * cs, z]
        P = np.concatenate([G, G[:1]]); a, b, c, d = P[:-1, :-1], P[1:, :-1], P[1:, 1:], P[:-1, 1:]; F = np.cross(c - a, d - b); N = np.zeros_like(P); N[:-1, :-1] += F; N[1:, :-1] += F; N[1:, 1:] += F; N[:-1, 1:] += F
        N[0] = N[-1] = N[0] + N[-1]; m = len(th); S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, 0], axis=0), axis=1))]; V = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[0], axis=0), axis=1))]
        for s in range(4):                                                                              # one stone per side
            i0, i1 = s * n + mid - n, s * n + mid; ii = np.arange(i0, i1 + 1) % (4 * n); uu = S[ii]; uu = np.where(np.arange(i0, i1 + 1) < 0, uu - S[-1], uu); uu = uu - uu[0]
            j = np.arange((n + 1) * m).reshape(n + 1, m); w = np.stack([j[:-1, :-1], j[1:, :-1], j[1:, 1:], j[:-1, 1:]], -1); U = np.dstack([np.repeat(uu[:, None], m, 1), np.repeat(V[None], n + 1, 0)]).reshape(-1, 2); groove = np.isin(ii[:-1] % n, dark) & (l == 0)
            for on, mat, tint in ((~groove & (np.diff(uu) > 1e-6), M, q.tone(98, 5)), (groove, "paint_grey", 90)):
                f = w[on].reshape(-1, 4)
                if len(f): p.emit(P[ii].reshape(-1, 3), np.r_[f[:, :3], f[:, [0, 2, 3]]], N[ii].reshape(-1, 3), U + q(uu[-1], V[-1], 0, 0), mat, tint=tint, lod=(l,))
        rim = P[np.r_[True, np.diff(S) > 1e-6], 0]; ledge = np.c_[np.clip(rim[:, :2] * 1.25, -.612, .612), np.full(len(rim), 4.412)]; p.grid(np.stack([ledge, rim], 1), M, tint=96, lod=(l,))        # underside, stained brown
    for s in range(4):
        with p.at(0, 0, 0, rot=90 * s) as r:
            for k in range(6):                                                                          # ends of the lower tiles, seen in the gap under each strip
                with r.at((k - 2.5) * PITCH, -.52, 4.405) as d: d.plate([(-.045, 0), (.045, 0), (.041, .022), (.024, .043), (0, .050), (-.024, .043), (-.041, .022)], .105, M, lod=FINE)
    p.loft([[(*c, z) for c in SQ(h)] for h, z in ((.70, 4.40), (.68, 4.49), (.5175, 4.56))], M, smooth_u=False, caps=False, lod=FAR)


def pine_cone(p):
    """The finial: a cup of leaves and an egg set with pointed scales, on the origin."""
    H, R = (0, .075, .115, .15, .19, .23, .27, .295, .315), (.09, .132, .147, .145, .131, .108, .077, .05, .012); rad = lambda z: np.interp(z, H, R); NS, zs = 10, np.array((.056, .098, .138, .176, .211, .242, .268, .290, .308, .316))
    ring = lambda j, i: np.array([np.cos((i + j % 2 / 2) * 2 * np.pi / NS) * rad(zs[j]), np.sin((i + j % 2 / 2) * 2 * np.pi / NS) * rad(zs[j]), zs[j]]); P, I = [], []
    for j in range(1, len(zs) - 1):
        for i in range(NS):
            a, c = ring(j, i), ring(j, i + 1); lo, hi = ring(j - 1, i + 1 if j % 2 else i), ring(j + 1, i + 1 if j % 2 else i); mid = (a + c) / 2; ang = np.arctan2(mid[1], mid[0]); r = rad(zs[j]) + .023 * (1 - .06 * j)
            k = len(P); P += [a, lo, c, hi, (np.cos(ang) * r, np.sin(ang) * r, zs[j] + .010)]; I += [(k, k + 1, k + 4), (k + 1, k + 2, k + 4), (k + 2, k + 3, k + 4), (k + 3, k, k + 4)]
    p.tris(np.array(P), I, M, crease=15, tint=88, lod=FINE)
    t = np.linspace(0, 2 * np.pi, 73); rib = np.abs(np.sin(t * 6)) ** .6; G = np.empty((73, 5, 3))                               # twelve upright leaves with deep furrows between them
    for j, (z, r, f, dip) in enumerate(((0, .086, .10, 0), (.030, .108, .20, 0), (.062, .134, .22, 0), (.092, .155, .16, .012), (.106, .163, .0, .020))): rr = r * (1 - f * (1 - rib)); G[:, j] = np.c_[np.cos(t) * rr, np.sin(t) * rr, z - dip * (1 - rib)]
    p.grid(G, M, tint=84, lod=FINE); p.revolve(Profile(.087, 0).to(.147, .10).to(.13, .19).to(.077, .27).to(.012, .315), M, n=(0, 8, 4), caps=False, tint=88, tol=(0, 0, 0))
    p.revolve(Profile(.10, .085).to(.150, .098), M, n=(16, 0, 0), caps=False, tint=60, tol=(0, 0, 0))
    for k in range(4):
        with p.at(rot=90 * k) as r: r.tris([(.142, -.022, .088), (.142, .022, .088), (.176, 0, .112), (.15, 0, .073)], [(0, 1, 2), (0, 2, 3), (1, 3, 2)], M, tint=92, lod=FINE)


def shell_panel(p, q):
    """Raised tablet with a half-round head and a scallop shell, on the side toward the roundabout. y = 0 is the face of the upper shaft."""
    top, c = .080, 3.19; arch = lambda r, n=24: [(np.cos(t) * r, c + .01 + np.sin(t) * r) for t in np.linspace(0, np.pi, n + 1)]
    out = [(-.405, 1.80), (.405, 1.80), (.405, 3.22), (.36, 3.22), *arch(.36), (-.36, 3.22), (-.405, 3.22)]; inn = [(-.327, 1.87), (.327, 1.87), *arch(.325)]; hole = [(-.283, c), (.283, c), *arch(.283)[1:-1]]; tone = 150
    F = lambda r, d: np.array([(x, -d, z) for x, z in r]); D = top - .010; o = q(1.78, .82, 1.8, -.41, True); uv = lambda r: np.asarray(r)[..., [1, 0]] * [1, -1] + o   # a tall slab: the bed of the stone stands upright
    p.sweep(F(out, 0), Profile(-.0, 0).to(0, top - .006).to(-.006, top), M, closed=True, up=(0, -1, 0), lod=FINE, tint=tone, bevel=0)                          # its edge
    shr = [(x * (1 - .006 / .405), z + (.006 if z < 1.9 else -.006 if z > 3.2 else 0)) for x, z in out]
    o3, i3 = shr[4:-2], inn[2:]; w = .327; b0, t0 = shr[0], shr[2]
    p.grid(np.stack([F(i3, top), F(o3, top)], 1)[::-1], M, uv=np.stack([uv(i3), uv(o3)], 1)[::-1], tint=tone, lod=FINE)                                                   # round head of the frame
    for m in (-1, 1): x0, x1 = sorted((m * w, m * t0[0])); r = [(x0, b0[1]), (x1, b0[1]), (x1, t0[1]), (x0, t0[1])]; p.poly(F(r, top), M, uv=uv(r), tint=tone, lod=FINE)
    r = [(-w, b0[1]), (w, b0[1]), (w, 1.87), (-w, 1.87)]; p.poly(F(r, top), M, uv=uv(r), tint=tone, lod=FINE); p.sweep(F(inn, D), Profile(.005, .010).to(0, 0), "paint_grey", closed=True, up=(0, -1, 0), lod=FINE, tint=120, bevel=0)
    seam = lambda r: np.array([(x, -.0342 if z < 3.329 else -.0009, z) for x, z in r]); far = [(-.412, 1.793), (.412, 1.793), (.412, 3.227), (.367, 3.227), *arch(.367), (-.367, 3.227), (-.412, 3.227)]
    p.grid(np.stack([seam(far + far[:1]), seam(out + out[:1])], 1), "paint_grey", tint=70, lod=FINE)                                                                 # open joint round the tablet
    r = [(-w, 1.87), (w, 1.87), (w, c), (-w, c)]; p.poly(F(r, D), M, uv=uv(r), tint=tone, lod=FINE); h3 = [(.283, c), *arch(.283)[1:-1], (-.283, c)]; i4 = [(w, c), *i3[1:-1], (-w, c)]
    p.grid(np.stack([F(h3, D), F(i4, D)], 1)[::-1], M, uv=np.stack([uv(h3), uv(i4)], 1)[::-1], tint=tone, lod=FINE)
    t = np.linspace(0, np.pi, 7 * 8 + 1); rib = np.abs(np.sin(7 * t)); edge = .238 + .024 * rib ** .55; rho = np.array((.10, .22, .40, .58, .74, .87, .95, 1.0)); g = np.array((.16, .34, .60, .82, .97, .92, .55, 0))   # seven flutes that run together at the hinge
    H = np.empty((2, len(t), len(rho), 3)); cs = np.c_[np.cos(t), np.sin(t)]
    for v, deep in enumerate((.033, .060)): H[v] = np.dstack([cs[:, :1] * edge[:, None] * rho, -D + deep * (.10 + .90 * rib[:, None] ** .8) * g, c + cs[:, 1:] * edge[:, None] * rho])        # the light sees the flutes as deep as they are, the slab leaves room for half of it
    E = H[1]; N = np.cross(np.gradient(E, axis=1), np.gradient(E, axis=0)); N = N / np.maximum(np.linalg.norm(N, axis=2), 1e-9)[..., None]; N *= np.where(N[..., 1:2] > 0, -1, 1); n, m = len(t), len(rho); j = np.arange(n * m).reshape(n, m)
    w = np.stack([j[:-1, :-1], j[:-1, 1:], j[1:, 1:], j[1:, :-1]], -1).reshape(-1, 4); I = np.r_[w[:, :3], w[:, [0, 2, 3]]]; V = H[0].reshape(-1, 3); a, b, d = V[I[0]]; I = I if np.cross(b - a, d - a)[1] < 0 else I[:, ::-1]
    shade = np.clip(tone - 46 * (rib[:, None] ** .8 * g) + 6, 60, 255).reshape(-1); p.emit(V, I, N.reshape(-1, 3), uv(V[:, [0, 2]]), M, tint=shade, lod=FINE)
    rim = np.stack([H[0][:, -1], np.c_[cs[:, 0] * .283, np.full(n, -D), c + .01 * (cs[:, 1] > .001) + cs[:, 1] * .283]], 1); p.grid(rim[::-1], M, tint=tone, lod=FINE)
    p.poly(F([(np.cos(a) * r, c + np.sin(a) * r) for a, r in zip(np.linspace(0, np.pi, 9), (.036, .030, .034, .024, .030, .024, .034, .030, .036))], D + .003), M, tint=tone, lod=FINE)
    p.poly(F(out[:3] + [(np.cos(a) * .36, 3.2 + np.sin(a) * .36) for a in np.linspace(.1, np.pi - .1, 6)] + out[-1:], top), M, tint=tone, lod=(1,)); p.poly(F([(-.405, 1.80), (.405, 1.80), (.405, 3.3), (0, 3.56), (-.405, 3.3)], top), M, tint=tone, lod=FAR)


THIN = dict(  # thin capitals as cut into the pillars: strokes in units of the height
    H=[[(0, 0), (0, 1)], [(.72, 0), (.72, 1)], [(0, .5), (.72, .5)]], A=[[(0, 0), (.36, 1), (.72, 0)], [(.13, .34), (.59, .34)]], Y=[[(0, 1), (.30, .48), (.60, 1)], [(.30, .48), (.30, 0)]],
    G=[[(.5 + np.cos(a) * .47, .5 + np.sin(a) * .5) for a in np.radians(np.arange(48, 321, 16))], [(.84, .16), (.84, .46)]], O=[[(.5 + np.cos(a) * .47, .5 + np.sin(a) * .5) for a in np.radians(np.arange(0, 361, 15))]],
    D=[[(0, 0), (0, 1), (.30, 1)] + [(.30 + np.cos(a) * .44, .5 + np.sin(a) * .5) for a in np.radians(np.arange(75, -76, -15))] + [(.30, 0), (0, 0)]], P=[[(0, 0), (0, 1), (.22, 1)] + [(.22 + np.cos(a) * .24, .74 + np.sin(a) * .26) for a in np.radians(np.arange(60, -61, -20))] + [(.22, .48), (0, .48)]],
    K=[[(0, 0), (0, 1)], [(.62, 1), (0, .42)], [(.17, .58), (.68, 0)]], I=[[(0, 0), (0, 1)]], N=[[(0, 0), (0, 1), (.74, 0), (.74, 1)]], S=[[(.50, .86), (.42, .96), (.28, 1), (.12, .95), (.04, .82), (.07, .68), (.20, .57), (.36, .46), (.49, .34), (.52, .20), (.44, .06), (.28, 0), (.12, .03), (.02, .14)]])
SPACING = dict(HAYGOOD=(0, .123, .213, .331, .470, .606, .751), HOPKINS=(0, .121, .270, .367, .478, .538, .690))    # left edge of every letter, metres, read off the photograph


def thin_letters(p, name, width, h, z):
    from shapely.geometry import LineString
    from shapely.ops import unary_union
    for ch, x0 in zip(name, SPACING[name]):
        shape = unary_union([LineString(np.array(s) * h).buffer(.0048, cap_style=2, join_style=2) for s in THIN[ch]] + [LineString([(x * h - .012, e * h), (x * h + .012, e * h)]).buffer(.0022, cap_style=2) for x, e in {"H": ((0, 0), (0, 1), (.72, 0), (.72, 1)), "A": ((0, 0), (.72, 0)), "Y": ((.3, 0), (0, 1), (.6, 1)), "K": ((0, 0), (0, 1), (.68, 0), (.62, 1)), "I": ((0, 0), (0, 1)), "N": ((0, 0), (0, 1), (.74, 1)), "P": ((0, 0),)}.get(ch, ())])
        for g in getattr(shape, "geoms", [shape]):
            g = g.simplify(.0006); r = lambda c: np.array([(x + x0 - width / 2, -.003, y + z) for x, y in list(c.coords)[:-1]]); e = r(g.exterior); e = e if g.exterior.is_ccw else e[::-1]; p.poly(e, "paint_grey", holes=[r(i) if not i.is_ccw else r(i)[::-1] for i in g.interiors], tint=150, lod=FINE)


def pillar(g, q, name, width):
    """One main pillar, foot of its base slab in the ground, up to the pine cone. z = lidar height of HOPKINS minus 272."""
    with g.lod(MID):
        for x0, x1 in ((-1, -.0015), (.0015, 1)): stone(g, q, x0, x1, -1, 1, -.25, .80, tint=q.tone(112, 4))
        stone(g, q, -.68, .68, -.68, .68, .80, 1.10); lay(g, q, SQ(.60), Profile(.08, 1.10).by(0, .025).by(-.008).cavetto(-.06, .13, 5).to(0, 1.28), closed=True)
        g.box(-.578, .578, -.578, .578, 1.27, 3.32, "marble_grey", skip="TD", tint=52, bevel=0)                                                                 # the stained bottom of the open joints
        for k in range(7): d = 2.05 / 7; stone(g, q, -.60, .60, -.60, .60, 1.28 + k * d, 1.28 + (k + 1) * d - (.022 if k < 6 else 0), bevel=.005)
        for z0, z1 in ((3.33, 3.66), (3.66, 4.00), (4.00, 4.345)): stone(g, q, -.567, .567, -.567, .567, z0, z1, bevel=.004)
        lay(g, q, SQ(.567), Profile(0, 4.34).cavetto(.042, .048, 4).by(.005).to(.047, 4.412).to(0, 4.412), closed=True, tint=98)
        lay(g, q, SQ(.473), Profile(.042, 4.52).by(0, .150).by(-.004).by(0, .003).by(.006).torus(.036, .004, 3).by(-.034, .001).to(0, 4.712).to(0, 4.73), closed=True)
    with g.lod(FAR): g.box(-.95, .95, -.95, .95, -.25, .80, M); g.box(-.62, .62, -.62, .62, .80, 4.41, M); g.box(-.5175, .5175, -.5175, .5175, 4.55, 4.73, M)
    tiled_cap(g, q); T = [[(*c, z) for c in SQ(h)] for h, z in SPIRE]; o = q(1.0, .8, -.5, 4.7)
    for k, sec in ((0, T), (1, T[::2] + T[-1:]), (2, [T[0], T[2], T[-1]])):
        for s in range(4): e = np.array([[t[s], t[(s + 1) % 4]] for t in sec]).transpose(1, 0, 2); w = np.linalg.norm(e[1] - e[0], axis=1) / 2; uv = np.stack([np.c_[-w, e[0][:, 2]], np.c_[w, e[0][:, 2]]]) + o; g.grid(e, M, uv=uv, tint=124, lod=(k,))
    lay(g, q, SQ(.083), Profile(0, 5.205).cavetto(.030, .016, 3).torus(.020, .006, 2).by(-.004).by(0, .004).by(.008).to(.040, 5.29).to(.034, 5.30).to(-.03, 5.33).to(-.083, 5.335), closed=True, lod=MID, tol=(0, .01, 0), min_out=(0, 0, 0))
    with g.at(0, 0, 5.325, rot=45) as f: pine_cone(f)
    with g.at(0, -.567, 0) as f: shell_panel(f, q); thin_letters(f, name, width, .114, 3.71)
    g.collide_box(-1, 1, -1, 1, -.3, .8); g.collide_box(-.68, .68, -.68, .68, .8, 4.4); g.shadow_box(-1, 1, -1, 1, -.3, .8); g.shadow_box(-.60, .60, -.60, .60, .8, 4.4); g.shadow_box(-.72, .72, -.72, .72, 4.4, 4.5); g.shadow_box(-.12, .12, -.12, .12, 4.5, 5.6)


# ---------------------------------------------------------------------------------------------- iron
def iron(p, pts, t=.010, w=.026, step=.022, lod=MID, y=0.0, smooth=True):
    """Flat or square bar in the plane of the arch: t thick in that plane, w wide across it. Points (x, z)."""
    q = spline(pts, step) if smooth and len(pts) > 2 else np.asarray(pts, float); Q = np.c_[q[:, 0], np.full(len(q), y), q[:, 1]]
    for l in lod:
        if l == 0: p.sweep(Q, Profile(-t / 2, -w / 2).to(t / 2, -w / 2).to(t / 2, w / 2).to(-t / 2, w / 2).to(-t / 2, -w / 2), IRON, up=(0, -1, 0), lod=(0,), tol=(0, 0, 0), min_out=(0, 0, 0), path_tol=(.0006, 0, 0), curve=40)
        else:                                                                                           # from afar: a ribbon seen from both sides, a little thicker so that it does not break up into dots
            h = max(t, (0, .018, .045)[l]) / 2
            for f in (1, -1): p.sweep(Q, Profile(-h * f, -.004 * f).to(h * f, -.004 * f), IRON, up=(0, -1, 0), lod=(l,), caps=False, tol=(0, 0, 0), min_out=(0, 0, 0), path_tol=(0, .02, .12), curve=40)


def curl(p, x, z, r, turns=1.6, start=90, ccw=True, **k): iron(p, spiral(r, turns, 22, .22, start, ccw) + [x, z], smooth=False, **k)


def leaf(p, pts, w, teeth=9, lod=FINE):
    """Acanthus leaf: a bent, toothed ribbon along (x, z) points, w = half width, its edges curl to the left of the path."""
    c = spline(pts, .02); n = len(c); d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; m = np.c_[-d[:, 1], d[:, 0]]; s = np.linspace(0, 1, n); saw = 1 - .34 * np.abs(np.sin(s * np.pi * teeth)); half = w * saw * np.sin(np.pi * np.clip(.16 + .84 * s, 0, 1)) ** .7 + .004
    G = np.stack([np.c_[c + m * (.020 * abs(k) ** 1.6 - .006 * (k == 0)), k * half] for k in (-1, -.5, 0, .5, 1)], 1)[:, :, [0, 2, 1]]
    p.grid(G, IRON, lod=lod); p.grid(G, IRON, flip=True, lod=lod)


RISE = [(3.37, 4.13), (3.33, 4.30), (3.23, 4.45), (3.0, 4.61), (2.74, 4.74), (2.43, 4.87), (2.06, 4.99), (1.77, 5.09)]
BOW = [(3.10, 4.14), (3.02, 4.28), (2.85, 4.44), (2.60, 4.585), (2.40, 4.69), (2.04, 4.83), (1.68, 4.99), (1.537, 5.108), (1.495, 5.175), (1.474, 5.25), (1.466, 5.333), (1.474, 5.408), (1.503, 5.467), (1.553, 5.5125), (1.612, 5.532), (1.67, 5.532),
       (1.72, 5.508), (1.749, 5.471), (1.7575, 5.425), (1.745, 5.383), (1.716, 5.35), (1.678, 5.333), (1.637, 5.342)]
STRAPS = [  # scrollwork as traced, (|x|, z); a crest is a sharp point where two straps meet
    [(.816, 5.544), (.784, 5.511), (.730, 5.469), (.668, 5.4385), (.599, 5.4285), (.530, 5.4285), (.445, 5.446), (.380, 5.465), (.309, 5.50), (.219, 5.514)],
    [(.43, 5.45), (.515, 5.4385), (.584, 5.446), (.63, 5.465), (.659, 5.50), (.674, 5.542), (.674, 5.585), (.659, 5.619), (.63, 5.645), (.595, 5.654), (.561, 5.646), (.534, 5.623), (.524, 5.592), (.534, 5.559), (.557, 5.541), (.584, 5.542), (.607, 5.559), (.607, 5.585), (.584, 5.592)],
    [(.46, 5.45), (.43, 5.477), (.40, 5.50), (.38, 5.519), (.335, 5.55)],
    [(.816, 5.544), (.861, 5.515), (.907, 5.481), (.953, 5.442), (.992, 5.419), (1.03, 5.408), (1.076, 5.406), (1.122, 5.419), (1.168, 5.446), (1.215, 5.465), (1.29, 5.492), (1.33, 5.504), (1.376, 5.5115), (1.412, 5.5025), (1.445, 5.475), (1.4575, 5.442), (1.441, 5.417), (1.42, 5.4125), (1.403, 5.429), (1.416, 5.446)],
    [(1.122, 5.419), (1.168, 5.446), (1.215, 5.481), (1.234, 5.519), (1.234, 5.558), (1.222, 5.592), (1.199, 5.618), (1.165, 5.631), (1.13, 5.631), (1.099, 5.615), (1.0815, 5.5885), (1.08, 5.554), (1.095, 5.527), (1.122, 5.515), (1.149, 5.527), (1.162, 5.5515), (1.149, 5.573), (1.126, 5.569)],
    [(2.253, 5.048), (2.173, 5.025), (2.066, 5.018), (1.941, 5.025), (1.834, 5.048)], [(1.834, 5.04), (1.941, 5.048), (2.03, 5.093), (2.08, 5.164), (2.08, 5.245), (2.03, 5.293), (1.959, 5.304), (1.896, 5.2625), (1.887, 5.20), (1.932, 5.155), (1.98, 5.173), (1.959, 5.218)],
    [(2.253, 5.048), (2.28, 4.986), (2.351, 4.914), (2.441, 4.88), (2.53, 4.879), (2.637, 4.905), (2.744, 4.914), (2.816, 4.8875), (2.887, 4.789), (2.94, 4.718), (2.985, 4.646)],
    [(2.40, 4.89), (2.459, 4.87), (2.53, 4.914), (2.566, 4.986), (2.548, 5.048), (2.494, 5.075), (2.44, 5.048), (2.426, 4.995), (2.459, 4.959), (2.503, 4.977), (2.494, 5.0125)],
    [(2.70, 4.765), (2.735, 4.754), (2.816, 4.754), (2.8425, 4.798), (2.825, 4.843), (2.78, 4.852), (2.75, 4.807), (2.78, 4.78)], [(2.985, 4.63), (3.012, 4.62), (3.084, 4.629), (3.116, 4.664), (3.10, 4.70), (3.066, 4.705), (3.055, 4.679), (3.08, 4.668)]]
ROSES = [(1.994, 4.923), (2.209, 4.861), (2.459, 4.727), (2.60, 4.69), (2.80, 4.643), (3.02, 4.44), (3.26, 4.2625)]
LAMP_S = [(.418, 6.0), (.43, 5.975), (.46, 5.968), (.482, 5.99), (.478, 6.03), (.44, 6.052), (.487, 6.057), (.55, 6.0), (.576, 5.893), (.559, 5.80), (.514, 5.754), (.451, 5.746), (.40, 5.78), (.395, 5.835), (.43, 5.862), (.47, 5.845), (.478, 5.805), (.45, 5.79)]


def half_arch(p):
    """Everything on one side of the middle, for x > 0."""
    iron(p, RISE, .025, .025, .06, ALL); iron(p, BOW, .022, .028, .035, ALL); iron(p, [(1.70, 5.085), (1.68, 4.99)], .02, .03)
    for z in (5.377, 5.133): iron(p, [(.50, z), (1.47, z)], .026, .026, lod=ALL)
    for z in (5.312, 5.255, 5.206): p.pipe([(.50, 0, z), (1.245 if z > 5.25 else 1.21, 0, z)], .0038, IRON, n=(5, 3, 0))
    for s in STRAPS: iron(p, s, .009, .026)
    iron(p, [(.565, 5.385), (.565, 5.435)], .03, .03)
    for x, z, a, c in ((1.29, 5.30, 200, True), (1.385, 5.30, -20, False), (1.29, 5.205, 160, False), (1.385, 5.205, 20, True)): curl(p, x, z, .044, 1.5, a, c, t=.007, w=.014, lod=FINE)
    leaf(p, [(1.80, 5.085), (1.70, 5.085), (1.62, 5.14), (1.56, 5.235), (1.535, 5.335), (1.55, 5.42), (1.597, 5.465), (1.65, 5.468), (1.695, 5.43), (1.70, 5.39)], .050, 9)
    v = spline(np.array(ROSES) + [0, .0], .05); p.pipe(np.c_[v[:, 0], 0 * v[:, 0], v[:, 1] + .012 * np.sin(np.arange(len(v)) * 1.1)], .004, IRON, n=(4, 0, 0), lod=FINE)
    for x, z in ROSES:
        r = [(np.cos(a) * (.036 if k % 2 == 0 else .017), np.sin(a) * (.036 if k % 2 == 0 else .017)) for k, a in enumerate(np.linspace(0, 2 * np.pi, 11)[:-1])]
        for s in (0, 180):
            with p.at(x, 0, z, rot=s) as f: f.tris([(0, -.022, 0)] + [(a, -.006, c) for a, c in r], [(0, k + 1, (k + 1) % 10 + 1) for k in range(10)], IRON, crease=10, lod=FINE)
    # column beside the pillar
    for x in (3.355, 3.10): iron(p, [(x, .78), (x, 4.13)], .025, .025, lod=ALL)
    for z, t in ((4.12, .025), (3.47, .022), (3.30, .010), (3.09, .022)): iron(p, [(3.09, z), (3.365, z)], t, .025)
    for x in (3.165, 3.2275, 3.29): p.pipe([(x, 0, 1.12), (x, 0, 3.08)], .0045, IRON, n=(4, 0, 0), lod=FINE); p.pipe([(x, 0, 3.31), (x, 0, 3.97)], .0045, IRON, n=(4, 0, 0), lod=FINE)
    for z in (1.60, 2.08, 2.60, 3.64, 3.96): p.pipe([(3.10, 0, z), (3.355, 0, z)], .0045, IRON, n=(4, 0, 0), lod=FINE)
    for z in (4.10, 3.30): iron(p, [(3.355, z), (3.53, z)], .016, .03)
    for a in np.linspace(12, 168, 7):                                                                     # palmette
        c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); L = .155 if 30 < a < 150 else .12; k = lambda r, w: [(3.2275 + c * r - s * w, 3.10 + s * r + c * w)]
        for y0 in (0, 180): ring = k(.02, .004) + k(L * .75, .016) + k(L, .006) + k(L, -.006) + k(L * .75, -.016) + k(.02, -.004); p.poly([(x, -.006 if y0 == 0 else .006, z) for x, z in (ring[::-1] if y0 == 0 else ring)], IRON, lod=FINE)
    for x, d in ((3.17, 1), (3.285, -1)): curl(p, x, 1.15, .05, 1.5, 90, d > 0, t=.008, w=.016, lod=FINE); curl(p, x, .95, .05, 1.5, -90, d < 0, t=.008, w=.016, lod=FINE)
    for y0 in (0, 180): ring = [(3.2275, .84), (3.27, .93), (3.245, 1.02), (3.2275, 1.12), (3.21, 1.02), (3.185, .93)]; p.poly([(x, -.007 if y0 == 0 else .007, z) for x, z in (ring if y0 == 0 else ring[::-1])], IRON, lod=FINE)
    # beside the lantern
    iron(p, LAMP_S, .010, .028); leaf(p, [(.415, 5.86), (.36, 5.873), (.305, 5.82), (.288, 5.745), (.295, 5.66), (.318, 5.555)], .042, 8); curl(p, .235, 5.452, .026, 1.4, 180, t=.006, w=.014, lod=FINE); curl(p, .30, 5.455, .024, 1.4, 0, False, t=.006, w=.014, lod=FINE)


def name_plate(p):
    """The rolled sheet with EMORY on it, one half; y = 0 is the plane of the arch, it bulges toward the viewer."""
    c, r = np.array((.104, 5.085)), .044; a = np.radians(np.linspace(35, -290, 22)); tube = [tuple(c + r * np.array((-np.cos(t), np.sin(t))) * (1 if t > -4.3 else .93)) for t in a]
    mid = [(.012, 5.402), (.045, 5.392), (.070, 5.372), (.0862, 5.345), (.1093, 5.205), (.104, 5.165), (.085, 5.125)]; line = np.array(mid + tube); d = np.gradient(line, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; off = line + np.c_[d[:, 1], -d[:, 0]] * .004
    for l, k in ((0, 1), (1, 3)): ring = np.vstack([line[::k], off[::k][::-1], line[:1]]); f = Profile(*ring[0]); [f.to(*v) for v in ring[1:]]; p.sweep([(-.505, 0, 0), (.505, 0, 0)], f, IRON, lod=(l,), tol=(0, 0, 0), min_out=(0, 0, 0))
    p.box(-.505, .505, -.10, 0, 5.05, 5.40, IRON, lod=FAR, skip="B")
    with p.at(0, -.1093, 5.205, tilt=(-9.4, 0), tint=96) as t: t.letters("EMORY", .137, "terracotta_cream", z=.004, y=-.001, raised=.007, width=.604)


def lantern_head(p):
    """Six-sided street lantern on the arch: tray, tapering frosted panes, two roofs with a fringe of leaves between them, spike."""
    hexa = lambda R, z: np.array([(np.cos(np.radians(60 * k)) * R, np.sin(np.radians(60 * k)) * R, z) for k in range(6)])
    skin = lambda rs, lod=MID, **k: p.loft([hexa(R, z) for R, z in rs], IRON, smooth_u=False, smooth_v=False, lod=lod, **k)
    skin([(.05, 5.455), (.13, 5.475), (.235, 5.535), (.235, 5.55), (.215, 5.57)]); skin([(.315, 5.985), (.33, 6.02), (.35, 6.06), (.352, 6.085), (.30, 6.115), (.20, 6.15), (.125, 6.19), (.10, 6.225), (.10, 6.31)])
    skin([(.15, 6.30), (.215, 6.305), (.215, 6.318), (.15, 6.35), (.10, 6.395), (.072, 6.45), (.066, 6.475), (.088, 6.495), (.088, 6.515), (.03, 6.525)]); p.pipe([(0, 0, 5.40), (0, 0, 5.46)], .02, IRON)
    p.revolve(Profile(.026, 6.52).to(.014, 6.64).to(.002, 6.80), IRON, n=(6, 4, 0), caps=False, tol=(0, 0, 0)); lo, hi = hexa(.203, 5.57), hexa(.322, 6.0)
    for k in range(6):
        a, b, c, d = lo[k], lo[(k + 1) % 6], hi[(k + 1) % 6], hi[k]; p.quad(a * [.985, .985, 1], b * [.985, .985, 1], c * [.985, .985, 1], d * [.985, .985, 1], GLOW, lod=ALL); e = (hi[k] - lo[k]) * 1.0
        p.sweep([lo[k], hi[k]], Profile(-.011, -.008).to(.011, -.008).to(.011, .010).to(-.011, .010).to(-.011, -.008), IRON, up=tuple(unit(lo[k] * [1, 1, 0])), tol=(0, 0, 0), min_out=(0, 0, 0), lod=MID)
        for z, t in ((5.585, .02), (5.975, .02)): f = (z - 5.57) / .43; u, v = lo[k] + (hi[k] - lo[k]) * f, lo[(k + 1) % 6] + (hi[(k + 1) % 6] - lo[(k + 1) % 6]) * f; p.sweep([u, v], Profile(-.004, -t / 2).to(.008, -t / 2).to(.008, t / 2).to(-.004, t / 2).to(-.004, -t / 2), IRON, tol=(0, 0, 0), min_out=(0, 0, 0), lod=FINE)
        with p.at(rot=60 * k + 30) as s:                                                                    # x points out of the middle of this side
            m = .186; w = .1075; teeth = [(-w, 0), (-w, -.055), (-w * .8, -.085), (-w * .55, -.05), (-w * .28, -.10), (0, -.115), (w * .28, -.10), (w * .55, -.05), (w * .8, -.085), (w, -.055), (w, 0)]
            for f in (1, -1): s.poly([(m - .004 * (f < 0), y, 6.306 + z) for y, z in (teeth if f > 0 else teeth[::-1])], IRON, lod=FINE)
        with p.at(rot=60 * k) as s:                                                                         # scrolls at the corners, in a plane through the axis
            iron(s, [(.115, 6.27), (.12, 6.19), (.16, 6.135), (.215, 6.115), (.262, 6.135), (.272, 6.17), (.25, 6.19), (.228, 6.175), (.236, 6.155)], .007, .014, .02, FINE); iron(s, [(.19, 6.31), (.222, 6.30), (.243, 6.275), (.235, 6.25), (.212, 6.255), (.215, 6.272)], .006, .012, .015, FINE)
    p.mark("light", 0, 0, 5.8, light="lantern")


# ---------------------------------------------------------------------------------------------- low walls, sign wall, granite
def short_pier(g, q, x, y, top, cap):
    with g.at(x, y, 0, uv=(0, 0)) as p:
        z = [-.3, .62, 1.47, 1.82, 2.13, 2.45, 2.77, top - .135]; h = .435; p.box(-h + .02, h - .02, -h + .02, h - .02, 1.4, top - .12, "marble_grey", skip="TD", tint=52, bevel=0, lod=MID)
        with p.lod(MID):
            stone(p, q, -h - .07, h + .07, -h - .07, h + .07, -.3, .62); lay(p, q, SQ(h), Profile(.07, .62).by(0, .02).cavetto(-.06, .09, 4).to(0, .75), closed=True); stone(p, q, -h, h, -h, h, .74, 1.46, bevel=.005)
            for a, c in zip(z[2:-1], z[3:]): stone(p, q, -h, h, -h, h, a, c - .022 if c < top - .2 else c, bevel=.005)
            lay(p, q, SQ(h), Profile(0, top - .14).cavetto(.10, .045, 4).to(.11, top - .092).to(0, top - .092), closed=True, tint=104); stone(p, q, -cap / 2, cap / 2, -cap / 2, cap / 2, top - .092, top, bevel=.012)
        p.box(-h, h, -h, h, -.3, top - .1, M, skip="D", lod=FAR); p.box(-cap / 2, cap / 2, -cap / 2, cap / 2, top - .1, top, M, lod=FAR); p.collide_box(-h, h, -h, h, -.3, top); p.shadow_box(-h, h, -h, h, -.3, top)


def low_wall(g, q, path, top, bench=None, foot=-.3):
    """Marble wall 0.4 m thick with a rounded coping; path = centre line with the bench on its right. bench: the part of the length (0 ... 1) that has one."""
    N = np.linspace(-np.pi / 2, np.pi / 2, 6); nose = lambda f, a, z0, z1: [f.to(a - .035 + np.cos(t) * .035, (z0 + z1) / 2 + np.sin(t) * (z1 - z0) / 2) for t in N] and f
    FACE = Profile(.20, foot).to(.20, top - .175); BACK = FACE; COP = nose(Profile(.20, top - .175).by(.008).by(0, .012).cavetto(.045, .045, 4).by(.012).to(.265, top - .08), .30, top - .08, top).to(0, top + .002)
    LID = Profile(); LID.p, LID.s = COP.p + [(-a, z) for a, z in COP.p[-2::-1]], COP.s + COP.s[-2::-1]                             # the coping is one stone from edge to edge
    SEAT = nose(Profile(.60, .515).by(.006).cavetto(.040, .045, 4).by(.010).to(.656, .575), .70, .575, .65).to(.19, .655); FOOT = Profile(.60, foot).to(.60, .52); whole = spline(path, .3); parts = cut(whole, 1.95); L = len(parts); k0, k1 = (0, 0) if bench is None else (round(bench[0] * L), round(bench[1] * L))
    gap = lambda c, i: np.vstack([c[0] + unit(c[1] - c[0]) * (.0015 if i else 0), c[1:-1], c[-1] - unit(c[-1] - c[-2]) * (.0015 if i < L - 1 else 0)])
    for i, c in enumerate(parts):
        c = gap(c, i)
        with g.lod(MID):
            for path_, sides in ((c, (FACE, LID) + ((SEAT, FOOT) if k0 <= i < k1 else ())), (c[::-1], (BACK,))):
                for f in sides: lay(g, q, path_, f, caps=False, tint=q.tone(128 if f is not FOOT else 118, 7), min_out=(0, 0, 0), tol=(0, .03, .08), path_tol=(0, .06, .25), bevel=0)
    for c, s in ((parts[0][:2], 0), (parts[-1][-2:], 1)):                                                   # closed ends
        d = unit(c[1] - c[0]); r = np.array((d[1], -d[0])); at = c[0] if s == 0 else c[1]; ring = np.array([(a, z) for a, z in [(.2, foot)] + [tuple(v) for v in COP.ab] + [(-a, z) for a, z in COP.ab[::-1]] + [(-.2, foot)]]); P = np.c_[at + ring[:, :1] * r, ring[:, 1]]; g.poly(P[::-1] if s else P, M, lod=MID)
    for i, s in ((k0, 0), (k1 - 1, 1)):
        if bench is None: break
        c = parts[i]; d = unit(c[1] - c[0]) if s == 0 else unit(c[-1] - c[-2]); r = np.array((d[1], -d[0])); at = c[0] if s == 0 else c[-1]; ring = np.vstack([[(.2, foot)], FOOT.ab, SEAT.ab, [(.2, .65)]]); P = np.c_[at + ring[:, :1] * r, ring[:, 1]]; g.poly(P[::-1] if s else P, M, lod=MID)
    core = spline(path, .6); g.sweep(core, Profile(-.17, foot).to(.17, foot).to(.17, top - .03).to(-.17, top - .03).to(-.17, foot), "marble_grey", tint=52, bevel=0, caps=False, lod=FINE)       # what shows in the joints
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(core, axis=0), axis=1))]; keep = simplify(np.c_[core, 0 * run], .05, False); rough, at_ = core[keep], run[keep] / run[-1]
    g.sweep(rough, Profile(.24, foot).to(.24, top).to(-.24, top).to(-.24, foot), M, lod=FAR, tol=(0, 0, 0))
    if bench is not None: on = (at_ >= bench[0] - .1) & (at_ <= bench[1] + .1); g.sweep(rough[on] if on.sum() > 1 else rough, Profile(.66, foot).to(.66, .65).to(.2, .65), M, lod=FAR, tol=(0, 0, 0), caps=False)
    body = lambda a, c, r, o0, o1, z: [(*(a + r * o1), foot - .1), (*(c + r * o1), foot - .1), (*(c + r * o1), z), (*(a + r * o1), z), (*(a + r * o0), foot - .1), (*(c + r * o0), foot - .1), (*(c + r * o0), z), (*(a + r * o0), z)]
    for i, (a, c) in enumerate(zip(rough[:-1], rough[1:])):
        d = unit(c - a); r = np.array((d[1], -d[0])); I = [[0, 1, 2], [0, 2, 3], [5, 4, 7], [5, 7, 6], [3, 2, 6], [3, 6, 7]]; P = body(a, c, r, -.24, .24, top); g.collide(P, I); g.shadow(P, I + ([[4, 0, 3], [4, 3, 7]] if i == 0 else []) + ([[1, 5, 6], [1, 6, 2]] if i == len(rough) - 2 else []))
        if bench is not None and bench[0] - .02 <= (at_[i] + at_[i + 1]) / 2 <= bench[1] + .02: g.collide(body(a, c, r, .2, .68, .65), I)
    if bench is not None:
        for f in np.arange(bench[0] + .06, bench[1] - .03, 1.6 / run[-1]): m = np.array([np.interp(f * run[-1], run, core[:, k]) for k in (0, 1)]); d = unit(np.array([np.interp(f * run[-1] + .2, run, core[:, k]) for k in (0, 1)]) - m); r = np.array((d[1], -d[0])); g.mark("seat", *(m + r * .46), .65, d=(*r, 0))


TEXT = [("EMORY UNIVERSITY", 1.515, .250, [(-1.37, -1.19), (-1.16, -.88), (-.85, -.58), (-.55, -.33), (-.35, -.15), None, (.03, .28), (.32, .58), (.62, .70), (.73, .97), (1.01, 1.17), (1.22, 1.45), (1.47, 1.63), (1.68, 1.76), (1.79, 2.02), (2.04, 2.25)]),
        ("F", 1.19, .110, [(-.47, -.405)]), ("OUNDED", 1.19, .076, [(-.385, -.305), (-.285, -.205), (-.19, -.105), (-.085, .0), (.02, .08), (.10, .19)]), ("1", 1.19, .078, [(.285, .315)]), ("8", 1.19, .112, [(.35, .43)]), ("3", 1.155, .112, [(.445, .50)]), ("6", 1.19, .112, [(.54, .61)])]


def sign_wall(g, q):
    """EMORY UNIVERSITY, FOUNDED 1836: five slabs on a tight curve, plinth, roll, cornice. Angles from the centre SC, radii from the face of the slabs."""
    a0, a1 = JOINTS[0], JOINTS[-1]; RI = SR - 1.20 + .26; e = np.degrees(.13 / SR); at = lambda t, r: SC + r * np.array((np.cos(np.radians(t)), np.sin(np.radians(t)))); arc = lambda s, t, r, d=2.6: np.array([at(k, r) for k in np.linspace(s, t, max(2, int(np.ceil(abs(t - s) / d)) + 1))])
    J = JOINTS.copy(); J[0] += e; J[-1] -= e; ends = (J[0], J[-1]); gap = np.degrees(.0015 / SR)
    PL = Profile(.10, -.3).to(.10, .645); ROLL = Profile(.10, .645).to(.075, .648).to(.075, .66).to(.095, .662).torus(.095, .035, 5).to(.072, .762).by(0, .012).cavetto(-.050, .035, 4).by(-.004).to(0, .82)
    CORN = Profile(.0, 2.045).by(.012).by(0, .042).by(.010).cyma(.055, .036, True, 3).by(.012).by(0, .006).by(.033).to(.13, 2.162).to(.121, 2.17)
    cr = [at(J[0], SR), at(J[-1], SR), at(J[-1], RI), at(J[0], RI)]; bis = lambda u, v: unit(unit(u) + unit(v)); tan = lambda t: np.array((-np.sin(np.radians(t)), np.cos(np.radians(t)))); rad = lambda t: np.array((np.cos(np.radians(t)), np.sin(np.radians(t))))
    m = [bis(rad(J[0]), tan(J[0])), bis(tan(J[-1]), -rad(J[-1])), bis(-rad(J[-1]), -tan(J[-1])), bis(-tan(J[0]), rad(J[0]))]            # mitres at the four corners, going round counter-clockwise
    runs = [(arc(J[k] + (gap if k else 0), J[k + 1] - (gap if k < 4 else 0), SR), (m[0] if k == 0 else None, m[1] if k == 4 else None), k) for k in range(5)]
    B = np.linspace(J[-1], J[0], 5); runs += [(np.array([cr[1], cr[2]]), (m[1], m[2]), 5)] + [(arc(B[k] - (gap if k else 0), B[k + 1] + (gap if k < 3 else 0), RI), (m[2] if k == 0 else None, m[3] if k == 3 else None), 6 + k) for k in range(4)] + [(np.array([cr[3], cr[0]]), (m[3], m[0]), 10)]
    far = lambda o: np.vstack([arc(J[0] - o * 9, J[-1] + o * 9, SR + o, 9), arc(J[-1] + o * 9, J[0] - o * 9, RI - o, 9)]); g.extrude(far(.09), -.3, .74, M, lod=FAR); g.extrude(far(0), .74, 2.07, M, top=False, lod=FAR); g.extrude(far(.12), 2.07, 2.17, M, lod=FAR)
    with g.lod(MID):
        for path, (c0, c1), k in runs:
            ct = tuple(None if c is None else (*c, 0) for c in (c0, c1)); kw = dict(cut=ct, caps=False, bevel=0, path_tol=(0, .05, .3), min_out=(0, 0, 0), tol=(0, .025, .09)); block = k in (0, 4)
            lay(g, q, path, PL, tint=q.tone(116, 5), **kw); lay(g, q, path, ROLL, tint=q.tone(126, 6), **kw); lay(g, q, path, CORN, tint=q.tone(112, 6), **kw)
            for z0, z1 in (((.82, 1.226), (1.234, 1.636), (1.644, 2.045)) if block else ((.82, 2.045),)): lay(g, q, path, Profile(0, z0).to(0, z1), tint=q.tone(136, 5), calm=True, **kw)
        for k in range(5):                                                                                     # top of the cap, in five stones
            s0, s1 = np.linspace(a0, a1, 6)[k: k + 2]; s0, s1 = (JOINTS[k] + (gap if k else 0), JOINTS[k + 1] - (gap if k < 4 else 0)); A, I = arc(s0 + (.09 if k == 0 else 0), s1 - (.09 if k == 4 else 0), SR + .121), arc(s0 + (.09 if k == 0 else 0), s1 - (.09 if k == 4 else 0), RI - .121)
            with g.at(uv=q(2.0, 1.25, 0, 0), tint=q.tone(118, 6)) as p: p.grid(np.stack([np.c_[A, np.full(len(A), 2.17)], np.c_[I, np.full(len(A), 2.17)]], 1), M)
    ring = lambda o: np.vstack([arc(J[0] + .15, J[-1] - .15, SR - o, 2.6), arc(J[-1] - .15, J[0] + .15, RI + o, 4)]); g.extrude(ring(.012), -.3, 2.16, "marble_grey", top=False, tint=52, bevel=0, lod=FINE)
    for text, z, h, spans in TEXT:
        for ch, s in zip(text, spans):
            if s is None: continue
            t = np.degrees(2.965 + (s[0] + s[1]) / 2 / SR) + 89; x, y = at(t, SR)
            with g.at(x, y, z, rot=t + 90, tint=84) as p: p.letters(ch, h, "paint_grey", z=0, y=-.003, width=s[1] - s[0], lod=MID)
    for s, t in zip(np.linspace(a0, a1, 9)[:-1], np.linspace(a0, a1, 9)[1:]):
        a, b, c, d = at(s, SR + .1), at(t, SR + .1), at(t, RI - .1), at(s, RI - .1); P = [(*v, z) for z in (-.4, 2.17) for v in (a, b, c, d)]; I = [[0, 1, 5], [0, 5, 4], [2, 3, 7], [2, 7, 6], [4, 5, 6], [4, 6, 7]] + ([[3, 0, 4], [3, 4, 7]] if s == a0 else []) + ([[1, 2, 6], [1, 6, 5]] if t == a1 else [])
        g.collide(P, I); g.shadow(P, [[0, 1, 5], [0, 5, 4], [2, 3, 7], [2, 7, 6], [4, 5, 6], [4, 6, 7], [3, 0, 4], [3, 4, 7], [1, 2, 6], [1, 6, 5], [0, 2, 1], [0, 3, 2]])


def granite(b, path, top, end, cap, ztop, rot):
    P = np.asarray(path, float); s = lambda Q: np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; h = .47
    for lod, Q, on in ((MID, spline(P, 1.1), True), (FAR, P[sorted({0, *range(2, len(P) - 1, 3), len(P) - 1})], False)):
        with b.at(lod=lod) as w: w.garden_wall(Q, np.interp(s(Q) / s(Q)[-1], s(P) / s(P)[-1], top) + Z0, GR, thick=.46, coping=.13, coping_mat="granite", over=.045, ends=False, collide=on)
    with b.at(*end, Z0, rot=rot) as p:
        g = float(b.ground(*end)) - Z0; p.box(-h, h, -h, h, g - .4, ztop - .13, GR, skip="DT"); p.box(-cap / 2, cap / 2, -cap / 2, cap / 2, ztop - .13, ztop, "limestone", tint=96); p.collide_box(-h, h, -h, h, g - .4, ztop); p.shadow_box(-h, h, -h, h, g - .4, ztop)


def build():
    b = Building("haygood-hopkins-gate", "Haygood-Hopkins Gate", osm=[], origin=(-100.52, -243.88), angle=-44.0, floors=(-7.9,)); b.services = None; q = Quarry(b._seed)
    with b.at(0, 0, Z0, uv=(0, 0)) as g:
        for s, name, w, dz in ((-1, "HAYGOOD", .84, -.06), (1, "HOPKINS", .75, 0)):
            with g.at(s * PX, 0, dz, rot=-1.6, uv=(0, 0)) as p: pillar(p, q, name, w)
        with g.at(0, IY, 0) as p:
            half_arch(p); lantern_head(p); name_plate(p)
            with p.at(0, 0, 0, rot=180) as m: name_plate(m)
            with p.at(mirror=True) as m: half_arch(m)
        short_pier(g, q, 8.01, -.02, 3.14, 1.24); short_pier(g, q, -7.72, .11, 3.09, 1.28)
        low_wall(g, q, [(8.03, -.40), (8.10, -1.87), (8.30, -4.57), (8.63, -5.78), (9.06, -7.29), (9.49, -8.30), (9.83, -8.80), (10.22, -9.41), (10.63, -9.90), (11.12, -10.39), (12.50, -11.54)], 1.15, bench=(0, 1))
        low_wall(g, q, [(-8.93, -15.05), (-8.80, -11.0), (-8.55, -7.58), (-8.43, -6.08), (-8.18, -4.49), (-8.09, -3.79), (-8.04, -2.49), (-7.90, -.28)], 1.18, bench=(.45, 1), foot=-.95); low_wall(g, q, [(-10.6, -15.0), (-9.13, -15.02)], 1.18, foot=-.95)
        sign_wall(g, q)
    granite(b, [(-7.60, .45), (-7.36, 2.18), (-7.40, 3.81), (-7.60, 4.73), (-7.86, 5.72), (-8.16, 6.83), (-8.53, 7.86), (-9.08, 8.72), (-9.56, 9.64), (-9.90, 10.57), (-10.35, 11.25), (-10.9, 11.72)], (1.34, 1.36, 1.43, 1.57, 1.65, 1.70, 1.76, 1.84, 1.90, 1.97, 2.04, 2.09), (-11.16, 11.96), 1.18, 2.96, 42)
    granite(b, [(7.85, .35), (7.26, 1.29), (5.9, 4.3), (4.47, 7.21), (3.57, 8.21), (3.06, 9.32), (2.91, 10.98), (2.43, 12.05), (1.89, 13.33), (1.13, 14.41), (.39, 16.61), (-.72, 18.19), (-1.55, 19.15)], (1.35, 1.37, 1.44, 1.52, 1.60, 1.64, 1.69, 1.72, 1.78, 1.84, 1.95, 2.07, 2.09), (-1.98, 19.65), 1.27, 3.01, 40)
    b.foot_ok(12, "a gate, two pillars with an open arch: no doors")
    b.note("Haygood-Hopkins Gate: the university shield that is carved beside EMORY UNIVERSITY on the sign wall is left out on purpose (no seals or logos).")
    b.note("Haygood-Hopkins Gate: back of the sign wall, the far end of the left low wall and the length of its bench are guessed, trees hide them on every photograph.")
    b.note("Haygood-Hopkins Gate: small scrolls between the rails, at the foot of the iron columns and on the lantern are simplified; the thickness of the granite walls is estimated.")
    return b


if __name__ == "__main__": build().save(check="--check" in sys.argv)
