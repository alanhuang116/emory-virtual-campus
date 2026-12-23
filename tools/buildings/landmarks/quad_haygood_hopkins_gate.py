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
FL = "marble_fleck"                                     # the sign wall: a bluish marble with short dark flecks; its shader draws no joints
Z0 = -8.0                                               # 272 m in the lidar
PX, IY = 4.083, -.01                                    # pillars stand at x = -PX (HAYGOOD) and +PX (HOPKINS); plane of the ironwork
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


def stone(p, q, x0, x1, y0, y1, z0, z1, mat=M, tint=None, calm=False, **k):
    """A block with eased edges whose four sides and top are different pieces of marble."""
    t = Part(); t.box(x0, x1, y0, y1, z0, z1, mat, **k); tint = q.tone() if tint is None else tint
    for a, w, u0 in (((0, -1), x1 - x0, x0), ((1, 0), y1 - y0, y0), ((0, 1), x1 - x0, -x1), ((-1, 0), y1 - y0, -y1)):
        o = q(w, z1 - z0, u0, z0, calm)
        for g in t.geo:
            for P, N, T in zip(g.P, g.N, g.T): m = N[:, :2] @ a > .9; T[m] = np.c_[P[m][:, :2] @ (-a[1], a[0]), P[m][:, 2]] + o
    o = q(x1 - x0, y1 - y0, x0, y0)
    for l, g in enumerate(t.geo):
        for P, N, T, E, I in zip(g.P, g.N, g.T, g.E, g.I): m = np.abs(N[:, 2]) > .9; T[m] = P[m][:, :2] + o; p.emit(P, I, N, T, E[:, 0], tint=np.full(len(P), tint), lod=(l,))


def lay(p, q, path, profile, *, tint=None, calm=False, mat=M, **k):
    """One moulded stone: a sweep that lies inside one piece of marble."""
    a, z = profile.ab.T; L = np.linalg.norm(np.diff(np.asarray(path, float), axis=0), axis=1).sum() + k.pop("over", 0); h = np.linalg.norm(np.diff(profile.ab, axis=0), axis=1).sum()
    if (np.roll(z, -1) * a - np.roll(a, -1) * z).sum() < 0:                                             # a hollow behind its own chord: the kit would turn it inside out, a foot hidden in the stone below prevents that
        f = Profile(min(0, a.min()), z[0] - .004); f.p += [(a[0], z[0] - .004)] + profile.p[1:]; f.s += [False] + profile.s[1:]; profile = f
    if k.pop("closed", False):                                                                          # round a pillar: one stone per side with mitred ends
        P = np.asarray(path, float); d = unit(np.roll(P, -1, 0) - P); n = len(P); tint = q.tone() if tint is None else tint
        for i in range(n): lay(p, q, [P[i], P[(i + 1) % n]], profile, mat=mat, tint=tint + (i % 2) * 3, cut=((*unit(d[i - 1] + d[i]), 0), (*unit(d[i] + d[(i + 1) % n]), 0)), caps=False, **k)
        return
    o = max(a.max(), 0) + .01                                                                         # a mitred end runs past the end of its path
    at = q(L + 2 * o, h, -o, z[0], calm) if mat == M else tuple(q.r.random(2) * 40)
    with p.at(uv=at, tint=q.tone() if tint is None else tint) as s: s.sweep(path, profile, mat, **k)


def twice(g, q, draw):
    """Joints stand open in the fine level only. The coarser one gets the same stones with closed joints: nothing behind the wall may shine through, and nothing changes its look from one level to the next."""
    state = q.r.bit_generator.state
    for l in (0, 1):
        q.r.bit_generator.state = state
        with g.lod((l,)): draw(l == 0)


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
    p.grid(G, M, tint=84, lod=FINE); p.revolve(Profile(.087, 0).to(.147, .10).to(.13, .19).to(.077, .27).to(.012, .315), M, n=(0, 8, 0), caps=False, tint=88, tol=(0, 0, 0)); p.revolve(Profile(.10, 0).to(.147, .10).to(.012, .315), M, n=(0, 0, 4), caps=False, tint=88, lod=FAR, tol=(0, 0, 0))
    p.revolve(Profile(.10, .085).to(.150, .098), M, n=(16, 0, 0), caps=False, tint=60, tol=(0, 0, 0))
    for k in range(4):
        with p.at(rot=90 * k) as r: r.tris([(.142, -.022, .088), (.142, .022, .088), (.176, 0, .112), (.15, 0, .073)], [(0, 1, 2), (0, 2, 3), (1, 3, 2)], M, tint=92, lod=FINE)


def inset(ring, d):
    """A closed outline (counter-clockwise) moved inward by d with sharp corners."""
    P = np.asarray(ring, float); a = unit(P - np.roll(P, 1, 0)); c = unit(np.roll(P, -1, 0) - P); n = lambda v: np.c_[-v[:, 1], v[:, 0]]; return P + (n(a) + n(c)) * (d / (1 + (a * c).sum(1)))[:, None]


def shell_panel(p, q, line):
    """Raised tablet with an eared frame, a half-round head and a scallop shell, on the side toward the roundabout. y = 0 is the face of the upper shaft. Traced from two photographs
    pulled out flat (3 and 4 mm to the pixel); the depths are judged by the shadows."""
    c, tone, S = 3.25, 90, "marble_plain"; arc = lambda r, a=0.0, n=24: [(np.cos(t) * r, c + np.sin(t) * r) for t in np.linspace(np.radians(a), np.pi - np.radians(a), n + 1)]; FR, SU, PA, RE = .080, .068, .078, .048     # frame, sunk ground, text panel, niche: how far in front of the shaft
    out = [(-.4075, 1.857), (.4075, 1.857), (.4075, 3.32), (.3613, 3.32), *arc(.368, 10.96)[1:-1], (-.3613, 3.32), (-.4075, 3.32)]; inn = [(-.3645, 1.917), (.3645, 1.917), (.3645, 3.275), (.3291, 3.275), *arc(.330, 4.35)[1:-1], (-.3291, 3.275), (-.3645, 3.275)]
    uv = lambda r: np.asarray(r)[..., [1, 0]] * [1, -1.]; F = lambda r, d: np.array([(x, -d, z) for x, z in r]); K = dict(tint=tone, lod=FINE); ring = lambda r: list(map(tuple, r)) + [tuple(r[0])]
    face = lambda r, d: p.poly(F(r, d), S, uv=uv(r), **K); side = lambda r, d0, d1: p.grid(np.stack([F(r, d0), F(r, d1)], 1), S, uv=np.stack([uv(r), uv(r) + [0, .03]], 1), **K); flat = lambda r0, r1, d: p.grid(np.stack([F(r0, d), F(r1, d)], 1)[::-1], S, uv=np.stack([uv(r0), uv(r1)], 1)[::-1], **K)
    p.sweep(F(out, 0), Profile(-.0, 0).to(0, FR - .005).to(-.005, FR), S, closed=True, up=(0, -1, 0), bevel=0, **K); flat(ring(inn), ring(inset(out, .005)), FR); side(ring(inn), FR, SU)
    far = inset(out, -.007); seam = lambda r: np.array([(x, -.0342 if z < 3.329 else -.0009, z) for x, z in r]); p.grid(np.stack([seam(ring(far)), seam(ring(out))], 1), "paint_grey", tint=70, lod=FINE)                 # open joint round the tablet
    w, B, N = .3385, .2925, .265; panel = [(-w, 1.942), (w, 1.942), (w, c), (-w, c)]; hole = [(-w, 1.942), (w, 1.942), (w, c), *arc(B), (-w, c)]
    p.poly(F(inn, SU), S, holes=[F(hole, SU)[::-1]], uv=uv(inn + hole[::-1]), **K); face(panel, PA); side(ring(panel), RE, PA); flat(arc(N), arc(B), PA); side(arc(B), SU - .003, PA); side(arc(N), PA, RE); p.poly(F(arc(N + .002), RE), S, uv=uv(arc(N + .002)), tint=tone - 22, lod=FINE)
    # the shell: seven hollow flutes with a raised rim round each, running together at the hinge
    H = c + .0286; A = (-8, 19.8, 48.6, 77.2, 102.8, 131.4, 160.2, 188); tip = (.262, .2335, .231, .2286, .231, .2335, .262); low = (.205, .2316, .200, .194, .194, .200, .2316, .205); U = (-1, -.9, -.72, -.4, 0, .4, .72, .9); rows = (.20, .36, .55, .72, .84, .90, .955, 1.0)
    cols = [(i, u) for i in range(7) for u in U] + [(6, 1.0)]; G = np.empty((len(cols), len(rows), 3)); shade = np.empty(G.shape[:2])
    for n, (i, u) in enumerate(cols):
        k = (u + 1) / 2; a = np.radians(A[i] + (A[i + 1] - A[i]) * k); r = low[i] + (low[i + 1] - low[i]) * k; r += (tip[i] - r) * np.sqrt(1 - abs(u) ** 2.2); deep = np.interp(abs(u), (0, .4, .72, .9, 1), (.020, .018, .007, 0, .010))
        for m, rho in enumerate(rows): e = np.interp(rho, (.20, .36, .55, .72, .84, .90, .955, 1), (0, .35, .75, 1, 1, .75, 0, 0) if abs(u) < .95 else (.2, .7, 1, 1, 1, 1, 1, 1)); d = .076 - deep * e - (.004 if rho > .99 else 0); z = H + np.sin(a) * r * rho; low_ = (1 - k if i == 0 else k if i == 6 else 0) ** 1.4; G[n, m] = np.cos(a) * r * rho, -d, z + (c + .004 - z) * low_; shade[n, m] = tone + 4 - 1500 * (.076 - d)
    nrm = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)); nrm = nrm / np.maximum(np.linalg.norm(nrm, axis=2), 1e-9)[..., None]; nrm *= np.where(nrm[..., 1:2] > 0, -1, 1); j = np.arange(G.shape[0] * G.shape[1]).reshape(G.shape[:2]); f = np.stack([j[:-1, :-1], j[1:, :-1], j[1:, 1:], j[:-1, 1:]], -1).reshape(-1, 4)
    I = np.r_[f[:, :3], f[:, [0, 2, 3]]]; V = G.reshape(-1, 3); x, y, z = V[I[len(I) // 4]]; I = I if np.cross(y - x, z - x)[1] < 0 else I[:, ::-1]; p.emit(V, I, nrm.reshape(-1, 3), uv(V[:, [0, 2]]), S, tint=np.clip(shade, 60, 255).reshape(-1), lod=FINE)
    rim = G[:, -1]; p.grid(np.stack([rim * [1, 0, 1] + [0, -RE, 0], rim], 1), S, tint=tone - 14, lod=FINE); p.poly(F([(-.06, c + .001), (.06, c + .001), (.05, H + .035), (-.05, H + .035)], .062), S, tint=tone - 20, lod=FINE)
    with p.at(tint=tone) as t:
        for s in (1, -1): t.pipe([(s * x, -.068, z) for x, z in spline([(.226, c + .012), (.20, c + .003), (.17, c + .001), (.13, c + .003), (.095, c + .010), (.070, c + .022), (.060, c + .038), (.068, c + .054), (.088, c + .060), (.106, c + .052), (.110, c + .038), (.099, c + .028), (.088, c + .033)], .011)], .0075, S, n=(6, 0, 0), lod=FINE)      # the rim of the lowest petals rolls up beside the hinge
    p.box(-.032, .032, -.075, -.055, c + .001, c + .046, S, tint=tone, lod=FINE)
    with p.at(tint=84) as t: t.letters(line, .037, "marble_grey", z=3.141, y=-PA - .003, width=.615)
    p.poly(F(out[:3] + [(np.cos(a) * .368, c + np.sin(a) * .368) for a in np.linspace(.12, np.pi - .12, 6)] + out[-1:], FR), S, tint=tone, lod=(1,)); p.poly(F(arc(.262, 0, 6), FR + .012), S, tint=tone - 40, lod=(1,)); p.poly(F([(-.4075, 1.857), (.4075, 1.857), (.4075, 3.35), (0, 3.618), (-.4075, 3.35)], FR), S, tint=tone, lod=FAR)


THIN = dict(  # thin capitals as cut into the pillars: strokes in units of the height, left edge of the letter at 0
    H=[[(0, 0), (0, 1)], [(.62, 0), (.62, 1)], [(0, .5), (.62, .5)]], A=[[(0, 0), (.33, 1), (.72, 0)], [(.11, .34), (.585, .34)]], Y=[[(0, 1), (.38, .55), (.69, 1)], [(.38, .55), (.38, 0)]],
    G=[[(.46 + np.cos(a) * .46, .5 + np.sin(a) * .52) for a in np.radians(np.arange(44, 317, 16))], [(.80, .13), (.80, .47)]], O=[[(.46 + np.cos(a) * .46, .5 + np.sin(a) * .52) for a in np.radians(np.arange(0, 361, 15))]],
    D=[[(0, 0), (0, 1), (.36, 1)] + [(.36 + np.cos(a) * .52, .5 + np.sin(a) * .5) for a in np.radians(np.arange(75, -76, -15))] + [(.36, 0), (0, 0)]], P=[[(0, 0), (0, 1), (.20, 1)] + [(.20 + np.cos(a) * .26, .72 + np.sin(a) * .28) for a in np.radians(np.arange(72, -73, -18))] + [(.20, .44), (0, .44)]],
    K=[[(0, 0), (0, 1)], [(.47, 1), (.04, .50)], [(.09, .53), (.65, 0)]], I=[[(0, 0), (0, 1)]], N=[[(0, 0), (0, 1), (.88, 0), (.88, 1)]], S=[[(.46, .87), (.39, .97), (.27, 1.02), (.12, .97), (.05, .84), (.07, .70), (.19, .58), (.36, .46), (.48, .34), (.51, .20), (.44, .06), (.28, -.02), (.12, .01), (.01, .06)]])
SPACING = dict(HAYGOOD=(0, .117, .212, .319, .451, .589, .734), HOPKINS=(0, .117, .260, .359, .468, .528, .674))    # left edge of every letter, metres, read off the photographs


def thin_letters(p, name, width, h, z):
    from shapely.geometry import LineString
    from shapely.ops import unary_union
    for ch, x0 in zip(name, SPACING[name]):
        shape = unary_union([LineString(np.array(s) * h).buffer(.0048, cap_style=2, join_style=2) for s in THIN[ch]] + [LineString([(x * h - .012, e * h), (x * h + .012, e * h)]).buffer(.0022, cap_style=2) for x, e in {"H": ((0, 0), (0, 1), (.62, 0), (.62, 1)), "A": ((0, 0), (.72, 0)), "Y": ((.38, 0), (0, 1), (.69, 1)), "K": ((0, 0), (0, 1), (.65, 0), (.47, 1)), "I": ((0, 0), (0, 1)), "N": ((0, 0), (0, 1), (.88, 1)), "P": ((0, 0),)}.get(ch, ())])
        for g in getattr(shape, "geoms", [shape]):
            g = g.simplify(.0006); r = lambda c: np.array([(x + x0 - width / 2, -.003, y + z) for x, y in list(c.coords)[:-1]]); e = r(g.exterior); e = e if g.exterior.is_ccw else e[::-1]; p.poly(e, "paint_grey", holes=[r(i) if not i.is_ccw else r(i)[::-1] for i in g.interiors], tint=150, lod=FINE)


def far_letters(p, text, h, mat, *, width, z=0.0, y=-.004, fat=.02, tol=.06):
    """The letters of the kit for the middle distance: a little bolder and with a quarter of the corners."""
    G, (b0, b1), cap = _glyphs(text, "STIXGeneral", "normal"); k, kx = h / cap, width / (b1 - b0)
    for g in G:
        g = g.buffer(cap * fat, join_style=2).simplify(cap * tol); g = max(getattr(g, "geoms", [g]), key=lambda t: t.area); r = lambda c, ccw: np.array([((x - (b0 + b1) / 2) * kx, y, v * k + z) for x, v in list(c.coords)[:-1]])[:: 1 if c.is_ccw == ccw else -1]
        p.poly(r(g.exterior, True), mat, holes=[r(i, False) for i in g.interiors], lod=(1,))


COURSES = (1.28, 1.583, 1.877, 2.172, 2.468, 2.765, 3.062, 3.33)            # open joints of the shaft


def pillar(g, q, name, width, line):
    """One main pillar, foot of its base slab in the ground, up to the pine cone. z = lidar height of HOPKINS minus 272."""
    with g.lod(MID):
        for x0, x1 in ((-1, -.0015), (.0015, 1)): stone(g, q, x0, x1, -1, 1, -.25, .80, tint=q.tone(112, 4))
        stone(g, q, -.68, .68, -.68, .68, .80, 1.10); lay(g, q, SQ(.60), Profile(.08, 1.10).by(0, .025).by(-.008).cavetto(-.06, .13, 5).to(0, 1.28), closed=True)
        g.box(-.578, .578, -.578, .578, 1.27, 3.32, "marble_grey", skip="TD", tint=52, bevel=0)                                                                 # the stained bottom of the open joints
        for k, (z0, z1) in enumerate(zip(COURSES[:-1], COURSES[1:])): stone(g, q, -.60, .60, -.60, .60, z0 + (.010 if k else 0), z1 - (.010 if k < 6 else 0), calm=True, bevel=.005)
        for z0, z1 in ((3.33, 3.66), (3.66, 4.00), (4.00, 4.345)): stone(g, q, -.567, .567, -.567, .567, z0, z1, calm=True, bevel=.004)
        lay(g, q, SQ(.567), Profile(0, 4.34).cavetto(.042, .048, 4).by(.005).to(.047, 4.412).to(0, 4.412), closed=True, tint=98)
        lay(g, q, SQ(.473), Profile(.042, 4.52).by(0, .150).by(-.004).by(0, .003).by(.006).torus(.036, .004, 3).by(-.034, .001).to(0, 4.712).to(0, 4.73), closed=True)
    with g.lod(FAR): g.box(-.95, .95, -.95, .95, -.25, .80, M, skip="D"); g.box(-.62, .62, -.62, .62, .80, 4.41, M, skip="DT"); g.box(-.5175, .5175, -.5175, .5175, 4.55, 4.73, M, skip="D")
    tiled_cap(g, q); T = [[(*c, z) for c in SQ(h)] for h, z in SPIRE]; o = q(1.0, .8, -.5, 4.7)
    for k, sec in ((0, T), (1, T[::2] + T[-1:]), (2, [T[0], T[2], T[-1]])):
        for s in range(4): e = np.array([[t[s], t[(s + 1) % 4]] for t in sec]).transpose(1, 0, 2); w = np.linalg.norm(e[1] - e[0], axis=1) / 2; uv = np.stack([np.c_[-w, e[0][:, 2]], np.c_[w, e[0][:, 2]]]) + o; g.grid(e, M, uv=uv, tint=124, lod=(k,))
    lay(g, q, SQ(.083), Profile(0, 5.205).cavetto(.030, .016, 3).torus(.020, .006, 2).by(-.004).by(0, .004).by(.008).to(.040, 5.29).to(.034, 5.30).to(-.03, 5.33).to(-.083, 5.335), closed=True, lod=MID, tol=(0, .01, 0), min_out=(0, 0, 0))
    with g.at(0, 0, 5.325, rot=45) as f: pine_cone(f)
    with g.at(0, -.567, 0) as f: shell_panel(f, q, line); thin_letters(f, name, width, .109, 3.779)
    g.collide_box(-1, 1, -1, 1, -.3, .8); g.collide_box(-.68, .68, -.68, .68, .8, 4.4); g.shadow_box(-1, 1, -1, 1, -.3, .8); g.shadow_box(-.60, .60, -.60, .60, .8, 4.4); g.shadow_box(-.72, .72, -.72, .72, 4.4, 4.5); g.shadow_box(-.12, .12, -.12, .12, 4.5, 5.6)


# ---------------------------------------------------------------------------------------------- iron
STOUT, MATT = 1.25, "shadow_void"


def iron(p, pts, t=.014, w=.030, step=.022, lod=MID, y=0.0, smooth=True):
    """Flat or square bar in the plane of the arch: t thick in that plane, w wide across it. Points (x, z). Drawn a quarter stouter than measured: from the roundabout, at the
    resolution of a common laptop, bars of true size drown in the branches behind them and the lantern seems to float."""
    q = spline(pts, step) if smooth and len(pts) > 2 else np.asarray(pts, float); Q = np.c_[q[:, 0], np.full(len(q), y), q[:, 1]]; t, w = t * STOUT, w * STOUT
    for l in lod:
        if l == 0:                                                                                      # the faces toward the viewer are of a matt, deeper black: glossy ones shine grey in the afternoon sun and vanish before the trees
            k = dict(up=(0, -1, 0), lod=(0,), caps=False, tol=(0, 0, 0), min_out=(0, 0, 0), path_tol=(.0006, 0, 0), curve=40)
            for f in (1, -1): p.sweep(Q, Profile(-t / 2 * f, -w / 2 * f).to(t / 2 * f, -w / 2 * f), MATT, **k); p.sweep(Q, Profile(t / 2 * f, -w / 2 * f).to(t / 2 * f, w / 2 * f), IRON, **k)
            for c, d in ((Q[0], Q[0] - Q[1]), (Q[-1], Q[-1] - Q[-2])): d = unit(d); a, e = np.array((-d[2], 0, d[0])) * t / 2, np.array((0, w / 2, 0)); r = [c - a - e, c + a - e, c + a + e, c - a + e]; p.quad(*(r if np.cross(a, e) @ d > 0 else r[::-1]), IRON, lod=(0,))
        else:                                                                                           # from afar: a ribbon seen from both sides, thicker so that it stays a line and does not break up into dots
            h = max(t * (0, 1.9, 4.0)[l], (0, .036, .12)[l]) / 2
            for f in (1, -1): p.sweep(Q, Profile(-h * f, -.004 * f).to(h * f, -.004 * f), MATT, up=(0, -1, 0), lod=(l,), caps=False, tol=(0, 0, 0), min_out=(0, 0, 0), path_tol=(0, .02, .2), curve=40)


def curl(p, x, z, r, turns=1.6, start=90, ccw=True, **k): iron(p, spiral(r, turns, 22, .22, start, ccw) + [x, z], smooth=False, **k)


def leaf(p, spine, W, hy=.020, teeth=11, lod=FINE):
    """Acanthus leaf folded along its smooth outer edge. spine: that edge as (x, z) points; W: how far the toothed lobes reach to the left of it, at even steps along it; hy: half the gap between the lobes."""
    c = spline(spine, .008); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; L /= L[-1]; s = np.array([(i + f) / teeth for i in range(teeth) for f in (0, .45, .93)] + [1.0]); saw = np.array([.76, 1.0, .88] * teeth + [.85])
    c = np.c_[np.interp(s, L, c[:, 0]), np.interp(s, L, c[:, 1])]; d = unit(np.gradient(c, axis=0)); m = np.c_[-d[:, 1], d[:, 0]]; w = np.interp(s, np.linspace(0, 1, len(W)), W)
    G = np.stack([np.c_[c + m * (w * r * (saw if r == 1 else 1))[:, None], np.full(len(c), y)] for r, y in ((1, -hy), (.5, -hy * 1.15), (0, 0), (.5, hy * 1.15), (1, hy))], 1)[:, :, [0, 2, 1]]; p.grid(G, IRON, lod=lod); p.grid(G, IRON, flip=True, lod=lod)


def rose(p, x, z, r):
    a = np.linspace(0, 2 * np.pi, 21)[:-1]; e = .60 + .40 * np.abs(np.cos(2.5 * a)) ** .7
    for s in (0, 180):
        with p.at(x, 0, z, rot=s) as f: f.tris([(0, -.026, 0)] + [(np.cos(t) * r * k, -.007, np.sin(t) * r * k) for t, k in zip(a, e)], [(0, k + 1, (k + 1) % 20 + 1) for k in range(20)], IRON, crease=10, lod=FINE)


RISE = [(3.37, 4.13), (3.345, 4.28), (3.27, 4.40), (3.2, 4.485), (3.0, 4.61), (2.7, 4.762), (2.4, 4.868), (2.1, 4.965), (1.92, 5.03), (1.80, 5.07), (1.72, 5.10), (1.675, 5.12)]
BOW = [(3.095, 4.14), (3.06, 4.21), (3.0, 4.335), (2.9, 4.43), (2.8, 4.505), (2.6, 4.605), (2.4, 4.68), (2.2, 4.755), (2.0, 4.845), (1.85, 4.91), (1.75, 4.955), (1.645, 5.01), (1.60, 5.045), (1.55, 5.10), (1.505, 5.155), (1.475, 5.22), (1.455, 5.29), (1.448, 5.35), (1.455, 5.41), (1.475, 5.46), (1.51, 5.505),
       (1.555, 5.54), (1.61, 5.553), (1.66, 5.555), (1.715, 5.54), (1.755, 5.515), (1.78, 5.48), (1.785, 5.44), (1.775, 5.40), (1.755, 5.37), (1.735, 5.36)]
BOW_LEAF = ([(1.735, 5.36), (1.752, 5.40), (1.752, 5.44), (1.735, 5.475), (1.705, 5.497), (1.67, 5.50), (1.63, 5.488), (1.595, 5.46), (1.57, 5.42), (1.553, 5.38), (1.548, 5.33), (1.555, 5.28), (1.573, 5.23), (1.60, 5.185), (1.635, 5.145), (1.675, 5.112)],
            (.012, .013, .014, .015, .017, .02, .026, .036, .05, .07, .10, .14, .158, .155, .14, .11))
STRAPS = [  # scrollwork as traced, (|x|, z); a crest is a sharp point where two straps meet
    [(.816, 5.544), (.784, 5.511), (.730, 5.469), (.668, 5.4385), (.599, 5.4285), (.530, 5.4285), (.445, 5.446), (.380, 5.465), (.309, 5.50), (.219, 5.514)],
    [(.43, 5.45), (.515, 5.4385), (.584, 5.446), (.63, 5.465), (.659, 5.50), (.674, 5.542), (.674, 5.585), (.659, 5.619), (.63, 5.645), (.595, 5.654), (.561, 5.646), (.534, 5.623), (.524, 5.592), (.534, 5.559), (.557, 5.541), (.584, 5.542), (.607, 5.559), (.607, 5.585), (.584, 5.592)],
    [(.46, 5.45), (.43, 5.477), (.40, 5.50), (.38, 5.519), (.335, 5.55)],
    [(.816, 5.544), (.861, 5.515), (.907, 5.481), (.953, 5.442), (.992, 5.419), (1.03, 5.408), (1.076, 5.406), (1.122, 5.419), (1.168, 5.446), (1.215, 5.465), (1.29, 5.492), (1.33, 5.504), (1.376, 5.5115), (1.412, 5.5025), (1.445, 5.475), (1.4575, 5.442), (1.441, 5.417), (1.42, 5.4125), (1.403, 5.429), (1.416, 5.446)],
    [(1.122, 5.419), (1.168, 5.446), (1.215, 5.481), (1.234, 5.519), (1.234, 5.558), (1.222, 5.592), (1.199, 5.618), (1.165, 5.631), (1.13, 5.631), (1.099, 5.615), (1.0815, 5.5885), (1.08, 5.554), (1.095, 5.527), (1.122, 5.515), (1.149, 5.527), (1.162, 5.5515), (1.149, 5.573), (1.126, 5.569)],
    [(2.253, 5.048), (2.173, 5.025), (2.066, 5.018), (1.96, 5.018)], [(1.87, 5.046), (1.945, 5.050), (2.03, 5.093), (2.08, 5.164), (2.08, 5.245), (2.03, 5.293), (1.959, 5.304), (1.896, 5.2625), (1.887, 5.20), (1.932, 5.155), (1.98, 5.173), (1.959, 5.218)],
    [(2.253, 5.048), (2.28, 4.986), (2.351, 4.914), (2.441, 4.88), (2.53, 4.879), (2.637, 4.905), (2.744, 4.914), (2.816, 4.8875), (2.887, 4.789), (2.94, 4.718), (2.985, 4.646)],
    [(2.40, 4.89), (2.459, 4.87), (2.53, 4.914), (2.566, 4.986), (2.548, 5.048), (2.494, 5.075), (2.44, 5.048), (2.426, 4.995), (2.459, 4.959), (2.503, 4.977), (2.494, 5.0125)],
    [(2.70, 4.765), (2.735, 4.754), (2.816, 4.754), (2.8425, 4.798), (2.825, 4.843), (2.78, 4.852), (2.75, 4.807), (2.78, 4.78)], [(2.985, 4.63), (3.012, 4.62), (3.084, 4.629), (3.116, 4.664), (3.10, 4.70), (3.066, 4.705), (3.055, 4.679), (3.08, 4.668)]]
ROSES = [(1.985, 4.90, .036), (2.205, 4.86, .044), (2.455, 4.73, .042), (2.585, 4.70, .036), (2.795, 4.635, .042), (3.02, 4.435, .046), (3.253, 4.265, .034)]
VINE = [(3.235, 4.13), (3.225, 4.19), (3.20, 4.235), (3.165, 4.285), (3.12, 4.37), (3.095, 4.41), (3.03, 4.475), (2.985, 4.51), (2.94, 4.535), (2.89, 4.55), (2.84, 4.565), (2.80, 4.585), (2.77, 4.61), (2.745, 4.63), (2.71, 4.655), (2.66, 4.665), (2.56, 4.685), (2.45, 4.72), (2.35, 4.765), (2.25, 4.80), (2.15, 4.84), (2.05, 4.87), (1.99, 4.895)]
STRING_END = [(1.255, .055), (1.275, .056), (1.292, .072), (1.318, .093), (1.36, .106), (1.405, .10), (1.438, .075), (1.443, .045), (1.425, .025), (1.402, .035), (1.405, .058), (1.42, .055)]; STRING_CURL = [(1.345, .0), (1.325, .015), (1.316, .04), (1.326, .068), (1.35, .078), (1.375, .066), (1.378, .045), (1.36, .037)]
LAMP_C = [(.423, 6.003), (.440, 6.0), (.443, 5.985), (.425, 5.977), (.400, 5.985), (.385, 6.01), (.39, 6.035), (.41, 6.053), (.44, 6.055), (.475, 6.047), (.505, 6.02), (.53, 5.985), (.545, 5.945), (.553, 5.90), (.552, 5.855), (.54, 5.815), (.52, 5.78), (.49, 5.755), (.46, 5.746), (.43, 5.755), (.412, 5.775), (.409, 5.797), (.42, 5.812), (.437, 5.811), (.45, 5.80)]
LAMP_T = [(.452, 5.758), (.475, 5.785), (.493, 5.815), (.49, 5.845), (.475, 5.87), (.45, 5.884)]
LAMP_LEAF = ([(.485, 5.857), (.475, 5.872), (.45, 5.888), (.42, 5.895), (.39, 5.893), (.36, 5.882), (.33, 5.862), (.305, 5.835), (.285, 5.80), (.273, 5.76), (.267, 5.71), (.268, 5.67), (.275, 5.63), (.283, 5.60), (.281, 5.555)], (.012, .015, .022, .03, .042, .06, .078, .09, .098, .10, .098, .092, .085, .075, .068))
# the lantern's own scrolls, (distance from its axis, z): from the lower roof up to the brim of the upper one, at the brim, and the feet
CROWN_S = [(.087, 6.30), (.087, 6.22), (.097, 6.185), (.117, 6.15), (.142, 6.12), (.165, 6.10), (.19, 6.085), (.215, 6.079), (.247, 6.08), (.277, 6.09), (.295, 6.11), (.302, 6.135), (.294, 6.157), (.274, 6.17), (.252, 6.165), (.236, 6.148), (.237, 6.13), (.255, 6.122), (.266, 6.133)]
CROWN_C = [(.170, 6.342), (.186, 6.334), (.195, 6.318), (.19, 6.303), (.176, 6.297), (.165, 6.305)]
FOOT = ([(.309, 5.447), (.316, 5.437), (.308, 5.430), (.292, 5.435), (.267, 5.455), (.242, 5.475), (.222, 5.49)], [(.222, 5.49), (.240, 5.455), (.240, 5.43), (.226, 5.413), (.207, 5.410), (.188, 5.42), (.183, 5.44), (.197, 5.451), (.208, 5.44)])


def half_arch(p):
    """Everything on one side of the middle, for x > 0."""
    iron(p, RISE, .025, .025, .06, ALL); iron(p, BOW, .022, .028, .03, ALL); iron(p, [(1.69, 5.10), (1.655, 5.055), (1.643, 5.0)], .018, .028); Z = 5.258
    for z, t, x in ((5.377, .026, 1.452), (5.135, .023, 1.525)): iron(p, [(.50, z), (x, z)], t, .026, lod=ALL)
    for d, x in ((.055, 1.258), (0, 1.447), (-.055, 1.258)): p.pipe([(.50, 0, Z + d), (x, 0, Z + d)], .0058, IRON, n=(5, 3, 0))
    for s in (1, -1):
        for c in (STRING_END, STRING_CURL): iron(p, [(x, Z + s * d) for x, d in c], .010, .018, .014, FINE)
    for a, c in ((0, 3), (5, 7)): iron(p, np.vstack([spline(STRAPS[a], .022)[::-1], spline(STRAPS[c], .022)[1:]]), smooth=False)      # two bars meet in a crest
    for k, s in enumerate(STRAPS): iron(p, s) if k not in (0, 3, 5, 7) else None
    iron(p, [(.55, 5.385), (.55, 5.435)], .034, .03); leaf(p, *BOW_LEAF, teeth=13); p.pipe([(x, 0, z) for x, z in spline(VINE, .035)], .0045, IRON, n=(4, 0, 0), lod=FINE); p.pipe([(3.20, 0, 4.237), (3.253, 0, 4.262)], .004, IRON, n=(4, 0, 0), lod=FINE)
    for r in ROSES: rose(p, *r)
    # column beside the pillar
    X = (3.105, 3.165, 3.2275, 3.29, 3.35)
    for x in (3.355, 3.10): iron(p, [(x, .78), (x, 4.13)], .024, .024, lod=ALL)
    for z, t in ((4.11, .028), (3.46, .020), (3.30, .020), (1.125, .016)): iron(p, [(3.09, z), (3.365, z)], t, .025)
    for x in X[1:-1]: p.pipe([(x, 0, 1.32), (x, 0, 2.955)], .0055, IRON, n=(4, 0, 0), lod=FINE); p.pipe([(x, 0, 3.46), (x, 0, 3.935)], .0055, IRON, n=(4, 0, 0), lod=FINE)
    for a, c in zip(X[:-1], X[1:]):                                                                          # the rods end in small round arches
        for z in (2.95, 3.93): p.pipe([(a + (c - a) * k, 0, z + h) for k, h in ((0, 0), (.15, .018), (.5, .028), (.85, .018), (1, 0))], .005, IRON, n=(4, 0, 0), lod=FINE)
    for z in (4.10, 3.30): iron(p, [(3.355, z), (3.53, z)], .016, .03)
    for a in np.linspace(12, 168, 7):                                                                     # palmette
        c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); L = .155 if 30 < a < 150 else .12; k = lambda r, w: [(3.2275 + c * r - s * w, 3.125 + s * r + c * w)]
        for y0 in (0, 180): ring = k(.02, .004) + k(L * .75, .016) + k(L, .006) + k(L, -.006) + k(L * .75, -.016) + k(.02, -.004); p.poly([(x, -.006 if y0 == 0 else .006, z) for x, z in (ring[::-1] if y0 == 0 else ring)], IRON, lod=FINE)
    for x, d in ((3.178, 1), (3.277, -1)):                                                                 # pairs of scrolls: under the palmette, four at the foot
        curl(p, x, 3.055, .043, 1.5, 90, d > 0, t=.010, w=.018, lod=FINE); curl(p, x, 1.265, .043, 1.5, -90, d < 0, t=.010, w=.018, lod=FINE); curl(p, x, 1.172, .043, 1.5, 90, d > 0, t=.010, w=.018, lod=FINE)
    for y0 in (0, 180): ring = [(3.2275, .82), (3.27, .92), (3.25, 1.02), (3.2275, 1.115), (3.205, 1.02), (3.185, .92)]; p.poly([(x, -.007 if y0 == 0 else .007, z) for x, z in (ring if y0 == 0 else ring[::-1])], IRON, lod=FINE)
    iron(p, LAMP_C, .013, .030); iron(p, LAMP_T, .013, .030, lod=FINE); leaf(p, *LAMP_LEAF)                # beside the lantern


def name_plate(p):
    """The rolled sheet with EMORY on it, one half; y = 0 is the plane of the arch, it bulges toward the viewer."""
    c, r = np.array((.104, 5.085)), .044; a = np.radians(np.linspace(35, -290, 22)); tube = [tuple(c + r * np.array((-np.cos(t), np.sin(t))) * (1 if t > -4.3 else .93)) for t in a]
    mid = [(.012, 5.402), (.045, 5.392), (.070, 5.372), (.0862, 5.345), (.1093, 5.205), (.104, 5.165), (.085, 5.125)]; line = np.array(mid + tube); d = np.gradient(line, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; off = line + np.c_[d[:, 1], -d[:, 0]] * .004
    for l, k in ((0, 1), (1, 3)): ring = np.vstack([line[::k], off[::k][::-1], line[:1]]); f = Profile(*ring[0]); [f.to(*v) for v in ring[1:]]; p.sweep([(-.505, 0, 0), (.505, 0, 0)], f, IRON, lod=(l,), tol=(0, 0, 0), min_out=(0, 0, 0))
    p.box(-.505, .505, -.10, 0, 5.05, 5.40, IRON, lod=FAR, skip="B")
    with p.at(.02, -.1093, 5.205, tilt=(-9.4, 0), tint=250) as t: t.letters("EMORY", .140, "stucco_ochre", z=-.029, y=-.001, raised=.007, width=.62); far_letters(t, "EMORY", .140, "stucco_ochre", z=-.029, y=-.012, width=.62, tol=.09)       # gold leaf


def lantern_head(p):
    """Six-sided street lantern on the arch: tray on curled feet, tapering frosted panes under a thin eave, a hollow roof with a leafy crown, scrolls that carry the small upper roof with its fringe of drops, spike.
    Traced from the front (4 mm to the pixel) and checked from below and the side."""
    hexa = lambda R, z: np.array([(np.cos(np.radians(60 * k)) * R, np.sin(np.radians(60 * k)) * R, z) for k in range(6)]); nil = dict(tol=(0, 0, 0), min_out=(0, 0, 0))
    skin = lambda rs, lod=MID, **k: p.loft([hexa(R, z) for R, z in rs], IRON, smooth_u=False, smooth_v=False, lod=lod, **k); fine = lambda rs: skin(rs, FINE); mid = lambda rs: skin(rs, (1,))
    fine([(.05, 5.446), (.112, 5.447), (.112, 5.462), (.187, 5.468), (.205, 5.49), (.226, 5.53), (.222, 5.545), (.194, 5.566)]); mid([(.112, 5.45), (.226, 5.53), (.194, 5.566)])
    fine([(.300, 5.984), (.318, 5.997), (.322, 6.008), (.350, 6.018), (.357, 6.024), (.354, 6.032), (.222, 6.072), (.162, 6.102), (.112, 6.13), (.092, 6.15), (.088, 6.176), (.080, 6.176), (.05, 6.13)]); mid([(.300, 5.984), (.357, 6.024), (.162, 6.102), (.088, 6.176)])
    fine([(.04, 6.332), (.17, 6.334), (.185, 6.339), (.185, 6.35), (.162, 6.358), (.122, 6.380), (.092, 6.404), (.070, 6.43), (.057, 6.455), (.055, 6.465), (.066, 6.474), (.068, 6.486), (.060, 6.492), (.0775, 6.50), (.0775, 6.512), (.03, 6.524)]); mid([(.15, 6.24), (.185, 6.345), (.092, 6.404), (.057, 6.46), (.0775, 6.512), (.02, 6.524)])
    p.revolve(Profile(.019, 6.52).to(.017, 6.55).to(.0115, 6.65).to(.002, 6.745), IRON, n=(6, 4, 0), caps=False, tol=(0, 0, 0)); p.pipe([(0, 0, 6.12), (0, 0, 6.34)], .03, IRON, n=(6, 4, 0)); p.revolve(Profile(.007, 5.40).to(.017, 5.408).to(.017, 5.438).to(.009, 5.45), IRON, n=(8, 0, 0), lod=FINE, tol=(0, 0, 0))
    skin([(.19, 5.45), (.30, 5.985), (.355, 6.03), (.09, 6.15), (.185, 6.34), (.02, 6.72)], FAR); lo, hi = hexa(.188, 5.565), hexa(.300, 5.986)
    for k in range(6):
        a, b, c, d = lo[k], lo[(k + 1) % 6], hi[(k + 1) % 6], hi[k]; p.quad(a * [.985, .985, 1], b * [.985, .985, 1], c * [.985, .985, 1], d * [.985, .985, 1], GLOW, lod=MID); p.quad(a * [1.03, 1.03, 1], b * [1.03, 1.03, 1], c * [1.03, 1.03, 1], d * [1.03, 1.03, 1], GLOW, lod=FAR)
        p.sweep([lo[k], hi[k]], Profile(-.010, -.008).to(.010, -.008).to(.010, .010).to(-.010, .010).to(-.010, -.008), IRON, up=tuple(unit(lo[k] * [1, 1, 0])), lod=FINE, **nil); p.sweep([lo[k], hi[k]], Profile(-.014, .008).to(.014, .008), IRON, up=tuple(unit(lo[k] * [1, 1, 0])), lod=(1,), caps=False, **nil)
        for z, t in ((5.578, .022), (5.973, .022)): f = (z - 5.565) / .421; u, v = lo[k] + (hi[k] - lo[k]) * f, lo[(k + 1) % 6] + (hi[(k + 1) % 6] - lo[(k + 1) % 6]) * f; p.sweep([u, v], Profile(-.004, -t / 2).to(.008, -t / 2).to(.008, t / 2).to(-.004, t / 2).to(-.004, -t / 2), IRON, lod=FINE, **nil)
        with p.at(rot=60 * k + 30) as s:                                                                    # x points out of the middle of this side: drops under the brim, longer ones behind them, crown of leaves
            for m, w, z, T in ((.150, .086, 6.336, ((1, .018), (.83, .072), (.7, .03), (.5, .02), (.33, .022), (.17, .036), (0, .084))), (.118, .068, 6.336, ((1, .10), (.86, .13), (.7, .10), (.62, .045), (.32, .045), (.2, .10), (0, .142))), (.077, .044, 6.17, ((1, -.024), (.62, -.008), (.32, -.03), (0, -.012)))):
                r = [(-w, 0)] + [(-w * a, -b) for a, b in T] + [(w * a, -b) for a, b in T[-2::-1]] + [(w, 0)]; r = r if T[0][1] > 0 else r[::-1]
                for f in (1, -1): s.poly([(m - .003 * (f < 0), y, z + e) for y, e in (r if f > 0 else r[::-1])], IRON, lod=FINE)
        with p.at(rot=60 * k) as s:                                                                         # scrolls at the corners, in a plane through the axis
            iron(s, CROWN_S, .0125, .016, .02, FINE); iron(s, CROWN_C, .009, .014, .015, FINE)
            for c in FOOT: iron(s, c, .0125, .018, .018, FINE)
    p.mark("light", 0, 0, 5.78, light="lantern")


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
    J = [None] + [unit(unit(parts[i][1] - parts[i][0]) + unit(parts[i - 1][-1] - parts[i - 1][-2])) for i in range(1, L)] + [None]; plane = lambda i, s: None if J[i] is None else (*(J[i] * s), 0)    # every joint is a plane square to the curve

    def stones(open_):
        for i, c in enumerate(parts):
            over = .0015 * ((i > 0) + (i < L - 1)) if open_ else 0; c = gap(c, i) if open_ else c
            for path_, ct, sides in ((c, (plane(i, 1), plane(i + 1, 1)), (FACE, LID) + ((SEAT, FOOT) if k0 <= i < k1 else ())), (c[::-1], (plane(i + 1, -1), plane(i, -1)), (BACK,))):
                for f in sides: lay(g, q, path_, f, cut=ct, caps=False, over=over, tint=q.tone(128 if f is not FOOT else 118, 7), min_out=(0, 0, 0), tol=(0, .03, .08), path_tol=(0, .06, .25), bevel=0)
    twice(g, q, stones)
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
    J = JOINTS.copy(); J[0] += e; J[-1] -= e; ends = (J[0], J[-1])
    PL = Profile(.10, -.3).to(.10, .645); ROLL = Profile(.10, .645).to(.075, .648).to(.075, .66).to(.095, .662).torus(.095, .035, 5).to(.072, .762).by(0, .012).cavetto(-.050, .035, 4).by(-.004).to(0, .82)
    CORN = Profile(.0, 2.045).by(.012).by(0, .042).by(.010).cyma(.055, .036, True, 3).by(.012).by(0, .006).by(.033).to(.13, 2.162).to(.121, 2.17)
    cr = [at(J[0], SR), at(J[-1], SR), at(J[-1], RI), at(J[0], RI)]; bis = lambda u, v: unit(unit(u) + unit(v)); tan = lambda t: np.array((-np.sin(np.radians(t)), np.cos(np.radians(t)))); rad = lambda t: np.array((np.cos(np.radians(t)), np.sin(np.radians(t))))
    m = [bis(rad(J[0]), tan(J[0])), bis(tan(J[-1]), -rad(J[-1])), bis(-rad(J[-1]), -tan(J[-1])), bis(-tan(J[0]), rad(J[0]))]            # mitres at the four corners, going round counter-clockwise
    far = lambda o: np.vstack([arc(J[0] - o * 9, J[-1] + o * 9, SR + o, 9), arc(J[-1] + o * 9, J[0] - o * 9, RI - o, 9)]); g.extrude(far(.09), -.3, .74, FL, lod=FAR); g.extrude(far(0), .74, 2.07, FL, top=False, lod=FAR); g.extrude(far(.12), 2.07, 2.17, FL, lod=FAR)
    def stones(open_):
        gap = np.degrees(.0015 / SR) if open_ else 0; B = np.linspace(J[-1], J[0], 5); d = .004 * open_
        runs = [(arc(J[k] + (gap if k else 0), J[k + 1] - (gap if k < 4 else 0), SR), (m[0] if k == 0 else tan(J[k]), m[1] if k == 4 else tan(J[k + 1])), k) for k in range(5)]
        runs += [(np.array([cr[1], cr[2]]), (m[1], m[2]), 5)] + [(arc(B[k] - (gap if k else 0), B[k + 1] + (gap if k < 3 else 0), RI), (m[2] if k == 0 else -tan(B[k]), m[3] if k == 3 else -tan(B[k + 1])), 6 + k) for k in range(4)] + [(np.array([cr[3], cr[0]]), (m[3], m[0]), 10)]
        for path, (c0, c1), k in runs:
            kw = dict(mat=FL, cut=((*c0, 0), (*c1, 0)), caps=False, bevel=0, path_tol=(0, .05, .3), min_out=(0, 0, 0), tol=(0, .025, .09)); block = k in (0, 4); kw["over"] = (0 if not open_ or k in (5, 10) else .0015 if k in (0, 4, 6, 9) else .003)
            lay(g, q, path, PL, tint=q.tone(116, 5), **kw); lay(g, q, path, ROLL, tint=q.tone(126, 6), **kw); lay(g, q, path, CORN, tint=q.tone(112, 6), **kw)
            for z0, z1 in (((.82, 1.23 - d), (1.23 + d, 1.64 - d), (1.64 + d, 2.045)) if block else ((.82, 2.045),)): lay(g, q, path, Profile(0, z0).to(0, z1), tint=q.tone(136, 5), calm=True, **kw)
        for k in range(5):                                                                                     # top of the cap, in five stones
            s0, s1 = np.linspace(a0, a1, 6)[k: k + 2]; s0, s1 = (JOINTS[k] + (gap if k else 0), JOINTS[k + 1] - (gap if k < 4 else 0)); A, I = arc(s0 + (.09 if k == 0 else 0), s1 - (.09 if k == 4 else 0), SR + .121), arc(s0 + (.09 if k == 0 else 0), s1 - (.09 if k == 4 else 0), RI - .121)
            with g.at(uv=tuple(q.r.random(2) * 40), tint=q.tone(118, 6)) as p: p.grid(np.stack([np.c_[A, np.full(len(A), 2.17)], np.c_[I, np.full(len(A), 2.17)]], 1), FL)
    twice(g, q, stones)
    ring = lambda o: np.vstack([arc(J[0] + .15, J[-1] - .15, SR - o, 2.6), arc(J[-1] - .15, J[0] + .15, RI + o, 4)]); g.extrude(ring(.012), -.3, 2.16, "marble_grey", top=False, tint=52, bevel=0, lod=FINE)
    for text, z, h, spans in TEXT:
        for ch, s in zip(text, spans):
            if s is None: continue
            t = np.degrees(2.965 + (s[0] + s[1]) / 2 / SR) + 89; x, y = at(t, SR)
            with g.at(x, y, z, rot=t + 90, tint=84) as p: p.letters(ch, h, "paint_grey", z=0, y=-.003, width=s[1] - s[0]); far_letters(p, ch, h, "paint_grey", y=-.012, width=s[1] - s[0], tol=.04 if h > .2 else .09)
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
        for s, name, w, dz, line in ((-1, "HAYGOOD", .831, -.06, "ATTICUS GREENE HAYGOOD"), (1, "HOPKINS", .730, 0, "ISAAC STILES HOPKINS")):
            with g.at(s * PX, 0, dz, rot=-1.6, uv=(0, 0)) as p: pillar(p, q, name, w, line)
        with g.at(0, IY, 0) as p:
            half_arch(p); name_plate(p)
            with p.at(.012) as m: lantern_head(m)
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
    b.note("Haygood-Hopkins Gate: on the two marble tablets only the first line, the full name, can be read in the photographs and is drawn; the worn small lines below it are left out.")
    b.note("Haygood-Hopkins Gate: scrolls and palmettes at the iron columns are simplified; depth of the relief on the tablets and thickness of the granite walls are estimated.")
    return b


if __name__ == "__main__": build().save(check="--check" in sys.argv)
