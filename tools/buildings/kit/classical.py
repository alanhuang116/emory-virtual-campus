"""Ornament, as methods of Part: pilasters, columns of the five orders, pediments, brackets, dentils, balustrades, urns, vaults, domes, cupolas, letters.

Local frame as everywhere: x to the right, y into the wall, z up. Things that hang on a wall have the wall face at y = 0 and stand out toward -y;
things that stand by themselves have their foot in the origin. Use them inside `with facade.on(u, z) as p:` or `with b.at(x, y, z) as p:`."""
from __future__ import annotations
from contextlib import contextmanager
import functools
import numpy as np
from .mesh import ALL, COARSE, FAR, FINE, MID, Part, earcut2, unit
from .shapes import P as Prof, Profile, method, simplify


# ---------------------------------------------------------------------------------------------- helpers
@method(Part)
def slab(self, outline, x0, x1, mat, *, crease=35.0, lod=ALL, tol=(0, .015, .1), tint=None, skip="", ends=True):
    """A side view (y, z) extruded from x0 to x1: brackets, rafters, cheek walls, bench ends. skip 'L' or 'R' leaves an end face out."""
    o = np.asarray(outline, float); o = o if _ccw(o) else o[::-1]
    for l in lod:
        q = o[simplify(o, tol[l], True)] if tol[l] and len(o) > 4 else o; n = len(q)
        if n < 3: continue
        d = unit(np.roll(q, -1, 0) - q); turn = np.degrees(np.arccos(np.clip((np.roll(d, 1, 0) * d).sum(1), -1, 1))); st = np.flatnonzero(turn > crease).tolist() or [0]
        for a, b in zip(st, st[1:] + [st[0] + n]): k = q[np.arange(a, b + 1) % n]; self.grid(np.stack([np.c_[np.full(len(k), x1), k], np.c_[np.full(len(k), x0), k]], 0), mat, lod=(l,), tint=tint)
        if ends and "R" not in skip: self.poly(np.c_[np.full(n, x1), q], mat, lod=(l,), tint=tint)
        if ends and "L" not in skip: self.poly(np.c_[np.full(n, x0), q][::-1], mat, lod=(l,), tint=tint)


def _ccw(p): return (np.roll(p[:, 1], -1) * p[:, 0] - np.roll(p[:, 0], -1) * p[:, 1]).sum() > 0


def spiral(r, turns=2.25, n=30, inner=.18, start=90.0, ccw=True):
    """Scroll line of a volute, from the outside in: (x, z) points round the origin."""
    t = np.linspace(0, 1, n); a = np.radians(start) + (1 if ccw else -1) * t * turns * 2 * np.pi; q = r * (1 - (1 - inner) * t ** .8); return np.c_[np.cos(a) * q, np.sin(a) * q]


# ---------------------------------------------------------------------------------------------- pilasters and columns
@method(Part)
def pilaster(self, w, h, d=.12, mat="marble_white", *, base=None, cap=None, trim=None, flutes=0, panel=None, lod=ALL):
    """Flat pilaster on a wall: centred on x = 0, standing on z = 0, h high in all, d proud of the wall. base, cap: Profiles that run round its three free
    sides (None = attic base and Tuscan cap in proportion to w, False = none). trim: material of both. panel: dict(margin, depth, mat, frame) sunk field."""
    a = w / 2; base = Prof.attic_base(w * .42, w * .12) if base is None else base; cap = Prof.cap(w * .4, w * .12) if cap is None else cap; hb = base.height if base else 0.0; hc = cap.height if cap else 0.0; path = [(-a, 0), (-a, -d), (a, -d), (a, 0)]; keep = lod if d >= .2 else tuple(l for l in lod if l < 2)
    if base: self.sweep(path, base, trim or mat, z=-base.ab[0, 1], caps=False, lod=keep, min_out=(0, .02, .3))
    if cap: self.sweep(path, cap, trim or mat, z=h - hc - cap.ab[0, 1], caps=False, lod=keep, min_out=(0, .02, .3))
    z0, z1 = hb, h - hc
    if flutes: self.box(-a, a, -d, 0, z0, z1, mat, skip="BTDF", lod=(0,)); self._flutes(-a, a, z0, z1, -d, flutes, mat); self.box(-a, a, -d, 0, z0, z1, mat, skip="BTD", lod=tuple(l for l in keep if l))
    elif panel:
        q = dict(margin=.12, depth=.03, mat=mat); q.update(panel); m = q["margin"]; self.box(-a, a, -d, 0, z0, z1, mat, skip="BTDF", lod=(0,)); self.poly([(-a, -d, z0), (a, -d, z0), (a, -d, z1), (-a, -d, z1)], mat, holes=[[(-a + m, -d, z0 + m), (-a + m, -d, z1 - m), (a - m, -d, z1 - m), (a - m, -d, z0 + m)]], lod=FINE)
        self.frame(-a, a, z0, z1, m, -d, -d + q["depth"], mat, lod=()); self._sunk(-a + m, a - m, z0 + m, z1 - m, -d, q["depth"], q["mat"], mat); self.box(-a, a, -d, 0, z0, z1, mat, skip="BTD", lod=tuple(l for l in keep if l))
    else: self.box(-a, a, -d, 0, z0, z1, mat, skip="BTD", lod=keep)


@method(Part)
def _sunk(self, x0, x1, z0, z1, y, depth, mat, side, lod=FINE):
    """Sunk field: four small reveals and the back."""
    o = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    for k in range(4): (ax, az), (bx, bz) = o[k], o[(k + 1) % 4]; self.quad((ax, y, az), (bx, y, bz), (bx, y + depth, bz), (ax, y + depth, az), side, lod=lod)
    self.quad((x0, y + depth, z0), (x1, y + depth, z0), (x1, y + depth, z1), (x0, y + depth, z1), mat, lod=lod)


@method(Part)
def _flutes(self, x0, x1, z0, z1, y, n, mat, seg=5, depth=.32):
    """Fluted front of a pilaster: n hollows with flat fillets between them, ending in half domes left square."""
    w = (x1 - x0) / (n * 1.33 + .33); g = w * .33; m = min(.12, (z1 - z0) * .05); t = np.linspace(0, np.pi, seg + 1); xs = [x0]; ys = [y]; holes = []
    for k in range(n):
        a = x0 + g + k * (w + g); hx = a + w / 2 - np.cos(t) * w / 2; hy = y + np.sin(t) * w * depth; self.grid(np.stack([np.c_[hx, hy, np.full(seg + 1, z0 + m)], np.c_[hx, hy, np.full(seg + 1, z1 - m)]], 1), mat, lod=FINE)
        holes.append([(a, y, z0 + m), (a, y, z1 - m), (a + w, y, z1 - m), (a + w, y, z0 + m)])
        for z, s in ((z0 + m, 1), (z1 - m, -1)): r = np.c_[hx, hy, np.full(seg + 1, z)]; self.poly(r[::-1] if s > 0 else r, mat, lod=FINE)
    self.poly([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], mat, holes=holes, lod=FINE)


def _shaft(r, z0, z1, top, k=7):
    """Shaft with entasis: straight lower third, then a gentle curve to the upper radius."""
    p = Profile(r * 1.06, z0).to(r * 1.06, z0 + r * .08).curve(-r * .06, r * .1, False, 2); t = np.linspace(.33, 1, k); q = [(r * (1 - (1 - top) * ((s - .33) / .67) ** 1.7), z0 + (z1 - z0) * s) for s in t]
    p.p += q; p.s += [True] * (k - 1) + [False]; p.s[-k - 1] = True; return p


@method(Part)
def column(self, r, h, order="tuscan", mat="marble_white", *, top=.84, flutes=None, base=None, trim=None, n=(20, 10, 6), collide=True, half=False):
    """Free-standing column, foot in the origin, h high in all; r = radius at the foot. order: tuscan, doric, ionic, corinthian or 'plain' (no base or
    capital). flutes: number of hollows (default 20 for doric, 24 for ionic and corinthian, 0 otherwise; pass 0 for smooth shafts). half: engaged half column."""
    fl = {"doric": 20, "ionic": 24, "corinthian": 24}.get(order, 0) if flutes is None else flutes; tm = trim or mat; rt = r * top; base = order not in ("doric", "plain") if base is None else base; arc = (180, 360) if half else (0, 360)
    hb = r * .98 if base else 0.0; hc = {"tuscan": .95, "doric": 1.0, "ionic": .95, "corinthian": 2.25, "plain": 0.0}[order] * r; z1 = h - hc
    if base:
        a = r * 1.36; self.box(-a, a, -a, 0 if half else a, 0, r * .33, tm, skip="D"); pr = Profile(r * 1.3, r * .33).torus(r * .24, r * .1).to(r * 1.2, r * .6).scotia(-r * .06, r * .16, 3).to(r * 1.2, r * .78).torus(r * .14, r * .06).to(r * 1.06, r * .98); self.revolve(pr, tm, n=n, arc=arc, caps=False, lod=MID)
    self.revolve(_shaft(r, hb, z1, top), mat, n=n, arc=arc, caps=False, flutes=fl // (2 if half else 1), flute_depth=.085, flute_z=(hb + r * .3, z1 - r * .1) if fl else None)
    if order in ("tuscan", "doric"):
        a = r * 1.22; self.revolve(Profile(rt, z1).torus(r * .1, r * .05).to(rt, z1 + r * .36).by(r * .05).by(0, r * .05).ovolo(r * .27, r * .24, 4).back(rt), tm, n=n, arc=arc, caps=False, lod=MID); self.box(-a, a, -a, 0 if half else a, h - r * .31, h, tm); self.revolve(Profile(rt, z1).to(a * .95, h - r * .3), tm, n=(0, 0, 6), arc=arc, caps=False, lod=FAR)
    elif order == "ionic": self._ionic(r, rt, z1, h, tm, half)
    elif order == "corinthian": self._corinthian(r, rt, z1, h, tm, half)
    if collide: self.collide_box(-r, r, -r, r, 0, min(h, 3.0))


@method(Part)
def _ionic(self, r, rt, z0, z1, mat, half=False):
    """Ionic capital: egg moulding, two pairs of scrolls joined by bolsters, thin abacus."""
    rv = r * .5; cx = r * .98; zc = z0 + (z1 - z0) - r * .17 - rv * .98; y = r * 1.02; back = 0 if half else y
    self.revolve(Profile(rt, z0).torus(r * .09, r * .05).to(rt * 1.02, z0 + r * .12).ovolo(r * .26, r * .3, 4).back(rt), mat, n=(20, 10, 0), arc=(180, 360) if half else (0, 360), caps=False, lod=MID)
    a = r * 1.16; self.sweep([(-a, back), (-a, -a), (a, -a), (a, back)] if half else [(-a, a), (-a, -a), (a, -a), (a, a)], Profile(0, 0).cyma(r * .08, r * .14, True, 2).to(0, r * .17), mat, z=z1 - r * .17, closed=not half, lod=MID); self.box(-a, a, -a, back if half else a, z1 - r * .17, z1, mat, lod=ALL)
    for s in (-1, 1):  # bolsters: thinner in the middle
        t = np.linspace(0, 2 * np.pi, 15); ys = np.linspace(-y, back, 7 if not half else 4); k = 1 - .28 * np.sin((ys + y) / (2 * y) * np.pi); G = np.stack([np.c_[s * cx + np.cos(t) * rv * q, np.full(15, yy), zc + np.sin(t) * rv * q] for yy, q in zip(ys, k)], 1); self.grid(G, mat, flip=True, lod=FINE); g1 = np.stack([G[::2, 0], G[::2, -1]], 1); self.grid(g1, mat, flip=True, lod=(1,))
        for f in ((-1,) if half else (-1, 1)):
            yy = f * y; o = np.c_[s * cx + np.cos(t[:-1]) * rv, np.full(14, yy), zc + np.sin(t[:-1]) * rv]; self.poly(o if f < 0 else o[::-1], mat, lod=MID)
            sp = spiral(rv * .9, 2.1, 26, .16, 90, ccw=(s < 0)); w = rv * .16 * np.linspace(1, .45, 26); d = unit(np.gradient(sp, axis=0)); m = np.c_[d[:, 1], -d[:, 0]]; A, B = sp + m * w[:, None] / 2, sp - m * w[:, None] / 2; yo = yy + f * rv * .1; Q = lambda e, v: np.c_[s * cx + e[:, 0], np.full(len(e), v), zc + e[:, 1]]
            self.grid(np.stack([Q(A, yo), Q(B, yo)], 1), mat, flip=f > 0, lod=FINE)
            for e, fl in ((A, f > 0), (B, f < 0)): self.grid(np.stack([Q(e, yy), Q(e, yo)], 1), mat, flip=fl, lod=FINE)
            with self.at(s * cx, yo, zc, lod=FINE) as p: q = np.linspace(0, 2 * np.pi, 9)[:-1]; p.poly(np.c_[np.cos(q) * rv * .16, np.full(8, f * rv * .06), np.sin(q) * rv * .16][::(1 if f < 0 else -1)], mat)
    for f in ((-1,) if half else (-1, 1)):  # channel between the scrolls
        yy = f * y; q = [(-cx, yy, zc + rv * .28), (cx, yy, zc + rv * .28), (cx, yy, zc + rv), (-cx, yy, zc + rv)]; self.poly(q if f < 0 else q[::-1], mat, lod=MID); q2 = [(-cx, yy, zc + rv * .28), (-cx, yy * .8, zc + rv * .28), (cx, yy * .8, zc + rv * .28), (cx, yy, zc + rv * .28)]; self.poly(q2 if f < 0 else q2[::-1], mat, lod=FINE)


@functools.lru_cache(None)
def _acanthus(m=7):
    """One acanthus leaf on the unit cylinder: (angle offset, height, distance from the bell), m rows of 5 points; tip curls outward and down."""
    t = np.linspace(0, 1, m); w = np.array([.95, .98, 1.0, .92, .78, .6, .34])[:m] * .92; out = np.array([.02, .03, .05, .10, .20, .34, .42]); z = np.array([0, .2, .4, .62, .82, .96, .86]); x = np.array([-1, -.5, 0, .5, 1.0]); rib = np.array([0, .035, .075, .035, 0]); return x[None] * w[:, None], np.repeat(z[:, None], 5, 1) - np.abs(x)[None] * .05 * t[:, None], out[:, None] + rib[None]


@method(Part)
def _corinthian(self, r, rt, z0, z1, mat, half=False):
    """Corinthian capital: bell, two rows of eight curling leaves, corner scrolls, hollow-sided abacus."""
    H = z1 - z0; ha = r * .28; zb = z1 - ha; arc = (180, 360) if half else (0, 360); self.revolve(Profile(rt, z0).torus(r * .1, r * .06).to(rt * .97, z0 + r * .12).to(rt * 1.0, z0 + H * .5).to(rt * 1.12, z0 + H * .72).to(rt * 1.36, zb), mat, n=(16, 10, 6), arc=arc, caps=False)
    X, Z, D = _acanthus(); a = r * 1.5; c = r * 1.16; m = 6; pts = []
    for k in range(4):  # abacus: four hollow sides with cut corners
        q = np.radians(k * 90 - 90); u = np.linspace(-1, 1, m + 1); side = np.c_[u * a * .93, -(c + (a - c) * u ** 2 * .93)]; R = np.array([[np.cos(q + np.pi / 2), -np.sin(q + np.pi / 2)], [np.sin(q + np.pi / 2), np.cos(q + np.pi / 2)]]); pts.append(side @ R.T)
    ring = np.vstack(pts); self.extrude(ring, zb, z1, mat, bottom=True, tol=(0, .04, .2), crease=40)
    for row, (n, h, zz, off) in enumerate(((8, H * .42, z0 + r * .12, 0), (8, H * .68, z0 + r * .12, 22.5))):
        for k in range(n):
            q = np.radians(k * 360 / n + off - 90)
            if half and np.sin(q) > .1: continue
            half_w = np.pi / n * 1.02; ang = q + X * half_w; rad = rt * (1.0 + .02 * row) + D * r * (.9 if row == 0 else 1.0) + .012; G = np.dstack([np.cos(ang) * rad, np.sin(ang) * rad, zz + Z * h]).transpose(1, 0, 2); self.grid(G, mat, lod=FINE)
            self.grid(G[[4, 0]][:, [0, 3, 6]], mat, lod=(1,), flip=True); self.grid(G, mat, flip=True, lod=FINE)
    for k in range(4):  # corner scrolls under the abacus
        q = np.radians(45 + 90 * k)
        if half and np.sin(q) > 0: continue
        with self.at(0, 0, 0, rot=np.degrees(q) + 90) as p:
            s = spiral(r * .24, 1.4, 18, .25, 100, ccw=True); c0 = np.array([-(r * 1.62), zb - r * .24]); L = np.r_[[(-rt * 1.02, z0 + H * .5), (-rt * 1.12, z0 + H * .66)], s + c0]; w = r * .09; d = unit(np.gradient(L, axis=0)); o = L + np.c_[-d[:, 1], d[:, 0]] * (r * np.linspace(.07, .035, len(L)))[:, None]; p.slab(np.r_[L, o[::-1]], -w, w, mat, lod=FINE, tol=(0, 0, 0))
            p.box(-w, w, -r * 1.72, -r * 1.3, zb - r * .42, zb, mat, skip="TB", lod=(1,))


# ---------------------------------------------------------------------------------------------- pediments, brackets, dentils
@method(Part)
def pediment(self, w, rise, mat, *, profile=None, tympanum=None, kind="tri", base=True, depth=0.0, returns=.0, lod=ALL):
    """Pediment on a wall plane: w wide between the wall corners, standing on z = 0 with its field in y = 0. kind: tri, segment or 'open' (no field).
    profile: cornice used for the sloping and (base=True) the level members. depth: the field lies this far behind the wall plane."""
    a = w / 2; pr = profile or Prof.cornice(.35, .3); h = pr.height; o = pr.depth; n = 1 if kind != "segment" else 8; xs = np.linspace(-a, a, 2 * n + 1); f = (1 - np.abs(xs) / a) if kind != "segment" else _arc(xs / a, rise / a)
    if base: self.sweep([(-a, returns), (-a, 0), (a, 0), (a, returns)] if returns else [(-a, 0), (a, 0)], pr, mat, z=0, lod=lod)
    zz = (h if base else 0) + f * rise; k = o + .0; X = xs.copy(); top = np.c_[X, np.zeros(len(X)), zz]; self.sweep(top, pr, mat, cut=((1, 0, 0), (1, 0, 0)), lod=lod, path_tol=(0, .02, .2))
    if kind != "open": z0 = h if base else 0; self.poly(np.r_[[(-a, depth, z0), (a, depth, z0)], np.c_[xs[::-1], np.full(len(xs), depth), zz[::-1] + h * .3][(0 if z0 < zz[-1] - 1e-6 else 1):len(xs) - (0 if z0 < zz[0] - 1e-6 else 1)]], tympanum or mat, lod=lod)


def _arc(x, k):
    """Height of a flat arc over -1..1 whose rise is k half-widths, scaled to 1 in the middle."""
    R = (1 + k * k) / (2 * k); return (np.sqrt(np.maximum(R * R - x * x, 0)) - (R - k)) / k


BRACKETS = {
    # side views as (y, z) in units of depth and height; y < 0 is out of the wall, z = 0 the top
    "scroll": [(0, 0), (-1, 0), (-1, -.12), (-.98, -.22), (-.9, -.29), (-.78, -.32), (-.7, -.36), (-.6, -.46), (-.46, -.56), (-.34, -.63), (-.28, -.72), (-.28, -.83), (-.22, -.93), (-.12, -.99), (0, -1)],
    "console": [(0, 0), (-1, 0), (-1, -.1), (-.96, -.2), (-.84, -.27), (-.66, -.31), (-.5, -.4), (-.4, -.54), (-.36, -.7), (-.38, -.82), (-.34, -.92), (-.22, -.99), (0, -1)],
    "block": [(0, 0), (-1, 0), (-1, -.62), (-.9, -.78), (-.7, -.9), (0, -1)],
    "ogee": [(0, 0), (-1, 0), (-1, -.3), (-.86, -.36), (-.72, -.5), (-.6, -.68), (-.42, -.84), (0, -1)],
    "knee": [(0, 0), (-1, 0), (-1, -.16), (-.2, -1), (0, -1)]}


@method(Part)
def bracket(self, w, d, h, mat, *, kind="scroll", outline=None, cap=0.0, lod=MID, tint=None):
    """Bracket or console hanging on a wall under something: top at z = 0, d deep, h high, w wide. kind: scroll, console, block, ogee, knee, or your own
    `outline` of (y, z) in metres. cap: thickness of a small plate on top of it (then the whole is lower by that)."""
    o = np.array(outline, float) if outline is not None else np.array(BRACKETS[kind]) * [d, h]
    if cap: self.box(-w * .6, w * .6, -d * 1.08, 0, -cap, 0, mat, skip="TB", lod=lod, tint=tint); o = o * [1, (h - cap) / h] - [0, cap]
    self.slab(o, -w / 2, w / 2, mat, lod=lod, tint=tint, skip="", tol=(0, min(d, h) * .07, .2))


@method(Part)
def keystone(self, w0, w1, z0, z1, out0, out1, mat, *, kind="scroll", lod=MID):
    """Keystone at the head of an arch, centred on x = 0: w0, out0 at the bottom, w1, out1 at the top. kind: plain or scroll (carved S-shape with side rolls)."""
    if kind == "plain":
        F = [(-w0 / 2, -out0, z0), (w0 / 2, -out0, z0), (w1 / 2, -out1, z1), (-w1 / 2, -out1, z1)]; B = [(x, 0, z) for x, _, z in F]; self.poly(F, mat, lod=lod)
        for i in range(4): j = (i + 1) % 4; self.quad(B[i], B[j], F[j], F[i], mat, lod=lod)
        return
    s = np.linspace(0, 1, 13); H = z1 - z0; y = -(out0 + (out1 - out0) * s) * (1 + .22 * np.sin(s * 2 * np.pi - 2.2)); wd = w0 + (w1 - w0) * s
    for l in lod:
        k = slice(None) if l == 0 else [0, 4, 8, 12]; S, Y, W = s[k], y[k], wd[k] / 2; g = lambda sx: np.c_[sx * W, Y, z0 + H * S]; self.grid(np.stack([g(-1), g(1)], 0), mat, lod=(l,))
        for sx in (-1, 1): q = np.stack([g(sx), g(sx) * [1, 0, 1]], 0); self.grid(q if sx > 0 else q[::-1], mat, lod=(l,))
        self.poly([(-W[0], 0, z0), (W[0], 0, z0), (W[0], Y[0], z0), (-W[0], Y[0], z0)][::1], mat, lod=(l,)); self.poly([(-W[-1], Y[-1], z1), (W[-1], Y[-1], z1), (W[-1], 0, z1), (-W[-1], 0, z1)], mat, lod=(l,))
    m = w0 * .16
    for sx in (-1, 1): self.sweep(np.c_[sx * (wd / 2 - m * .5), y, z0 + H * s], Profile(-m / 2, 0).torus(m * .01, m * .01).to(m / 2, 0).to(m / 2, m * .5).to(-m / 2, m * .5).to(-m / 2, 0), mat, up=(0, -1, 0), lod=FINE)


@method(Part)
def dentils(self, path, mat, *, w=.07, h=.09, d=.06, step=.12, z=0.0, out=0.0, closed=False, lod=FINE, tint=None):
    """Row of small blocks along a plan path (stone to the right of the path's outside, like sweep), bottom at z."""
    q = np.asarray(path, float); m = len(q) if closed else len(q) - 1
    for i in range(m):
        a, c = q[i], q[(i + 1) % len(q)]; L = np.linalg.norm(c - a); r = (c - a) / L; n = max(1, int(L / step)); s = np.array([r[1], -r[0]]); u = (np.arange(n) + .5) * L / n; k = np.arange(n)[:, None, None] * 4
        A = lambda du, o, zz: np.c_[a + r * (u + du)[:, None] + s * o, np.full(n, zz)]; x0, x1, y0, y1 = -w / 2, w / 2, out, out + d; up = np.array([0, 0, 1.0]); R, S = np.r_[r, 0], np.r_[s, 0]
        for quad, nn in (((A(x0, y1, z), A(x1, y1, z), A(x1, y1, z + h), A(x0, y1, z + h)), S), ((A(x0, y0, z), A(x0, y1, z), A(x0, y1, z + h), A(x0, y0, z + h)), -R), ((A(x1, y1, z), A(x1, y0, z), A(x1, y0, z + h), A(x1, y1, z + h)), R), ((A(x0, y0, z), A(x1, y0, z), A(x1, y1, z), A(x0, y1, z)), -up)):
            V = np.stack(quad, 1).reshape(-1, 3); self.emit(V, (np.array([[0, 1, 2], [0, 2, 3]])[None] + k).reshape(-1, 3), np.broadcast_to(nn, V.shape), V[:, [0, 2]] + V[:, [1, 1]] * [1, 0], mat, tint, lod=lod)


# ---------------------------------------------------------------------------------------------- balustrades, urns
def _baluster(h, r, kind):
    if kind == "square": return Profile(r * .8, 0).to(r * .8, h)
    f = lambda pts: [(a * r, b * h) for a, b in pts]; p = Profile(r, 0); pts = f([(1, .08), (.62, .1), (.58, .14), (.95, .27), (1.0, .36), (.86, .5), (.5, .74), (.46, .82), (.62, .85), (.62, .88), (.5, .9), (1, .92), (1, 1)]); sm = [0, 0, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0]
    p.p += pts; p.s += [bool(q) for q in sm]; return p


@method(Part)
def balustrade(self, path, h=.95, mat="limestone", *, z=0.0, closed=False, kind="turned", spacing=.27, r=.075, rail=(.24, .14), plinth=(.24, .14), pier=.34, pier_step=3.2, pier_cap=.06, ends=True, collide=True):
    """Stone balustrade along a plan path (centre line, or 3-D points for a slope). Piers stand at every corner and at most pier_step apart; pier=0: none."""
    q = np.asarray(path, float); q = np.c_[q, np.full(len(q), z)] if q.shape[1] == 2 else q + [0, 0, z]; m = len(q) if closed else len(q) - 1; hb = h - rail[1] - plinth[1]; bal = Part(); pr = _baluster(hb, r, kind)
    if kind == "square": s = r * .8; bal.box(-s, s, -s, s, 0, hb, mat, skip="TD", lod=MID)
    else: bal.revolve(pr, mat, n=(8, 4, 0), caps=False, lod=MID, tol=(0, .03, 1))
    spots = []
    for i in range(m):
        a, c = q[i], q[(i + 1) % len(q)]; d = c - a; L = np.hypot(d[0], d[1]); r2 = d[:2] / max(L, 1e-9); rot = float(np.degrees(np.arctan2(r2[1], r2[0]))); k = max(1, int(np.ceil(L / pier_step))) if pier else 1; at = np.linspace(0, 1, k + 1)
        spots += [(tuple(np.round(a + d * t, 4)), rot) for t in at]
        for t0, t1 in zip(at[:-1], at[1:]):
            A, C = a + d * t0, a + d * t1; l2 = L * (t1 - t0); g = pier / 2 / max(L, 1e-9) if pier else 0; A2, C2 = A + d * g, C - d * g; clear = l2 - pier; n = max(1, int(round(clear / spacing)))
            for (w, t), zz in ((plinth, 0.0), (rail, h - rail[1])): self.bar(np.stack([A2, C2]) + [0, 0, zz + t / 2], w, t, mat, caps=not pier, lod=ALL)
            for u in (np.arange(n) + .5) / n: p = A2 + (C2 - A2) * u; self.put(bal, *(p + [0, 0, plinth[1]]), rot)
            if collide: self._fence_collide(A, C, h)
    if pier:
        for (x, y, zz), rot in {s[0]: s for s in spots}.values():
            with self.at(x, y, zz, rot=rot) as p: e = pier / 2; p.box(-e, e, -e, e, 0, h, mat, skip="D"); p.box(-e - .03, e + .03, -e - .03, e + .03, h, h + pier_cap, mat, lod=MID) if pier_cap else None


@method(Part)
def _fence_collide(self, a, c, h):
    a, c = np.asarray(a, float), np.asarray(c, float); u = np.array([0, 0, h]); self.collide([a, c, c + u, a + u], [[0, 1, 2], [0, 2, 3]])


URNS = {"urn": [(.32, 0), (.32, .05), (.14, .1), (.12, .18), (.3, .26), (.46, .42), (.5, .56), (.44, .68), (.36, .74), (.52, .8), (.52, .84), (.3, .9), (.1, .95), (.08, 1.0)],
        "ball": [(.3, 0), (.3, .12), (.16, .18), (.14, .24), (.36, .36), (.46, .56), (.42, .76), (.26, .92), (.0, 1.0)],
        "pineapple": [(.32, 0), (.32, .08), (.16, .14), (.3, .24), (.42, .4), (.42, .58), (.32, .76), (.18, .88), (.22, .94), (.0, 1.0)],
        "vase": [(.26, 0), (.26, .06), (.12, .12), (.14, .2), (.34, .36), (.42, .6), (.38, .82), (.5, .94), (.5, 1.0), (.4, .98), (.3, .8)]}


@method(Part)
def urn(self, h, mat, *, kind="urn", n=(14, 8, 5), plinth=0.0):
    """Turned finial: urn, ball, pineapple or vase, h high, standing on the origin (on a square plinth of that height)."""
    if plinth: self.box(-h * .3, h * .3, -h * .3, h * .3, 0, plinth, mat, skip="D")
    p = Profile(URNS[kind][0][0] * h, 0); p.p = [(a * h, b * h + plinth) for a, b in URNS[kind]]; p.s = [True] * len(p.p); p.s[0] = p.s[1] = False; self.revolve(p, mat, n=n)


# ---------------------------------------------------------------------------------------------- vaults, domes, cupolas
@method(Part)
def vault(self, x0, x1, y0, y1, z, mat, *, kind="groin", rise=None, n=12, lod=ALL):
    """Ceiling seen from below over a bay: 'barrel' (axis along y), 'barrel-x', 'groin' or 'flat'. z: height of the springing; rise: default half the span."""
    if kind == "flat": self.poly([(x0, y0, z), (x0, y1, z), (x1, y1, z), (x1, y0, z)], mat, lod=lod); return
    for l in lod:
        m = {0: n, 1: max(4, n // 2), 2: 2}[l]; u = np.linspace(-1, 1, m + 1); s = np.sin(u * np.pi / 2); arch = lambda t, r: np.sqrt(np.maximum(1 - t * t, 0)) * r; X, Y = (x0 + x1) / 2 + s * (x1 - x0) / 2, (y0 + y1) / 2 + s * (y1 - y0) / 2; rx = rise or (x1 - x0) / 2; ry = rise or (y1 - y0) / 2
        if kind == "barrel": G = np.stack([np.c_[X, np.full(m + 1, yy), z + arch(s, rx)] for yy in (y0, y1)], 1); self.grid(G, mat, flip=True, lod=(l,)); continue
        if kind == "barrel-x": G = np.stack([np.c_[np.full(m + 1, xx), Y, z + arch(s, ry)] for xx in (x0, x1)], 1); self.grid(G, mat, lod=(l,)); continue
        r = min(rx, ry) if rise is None else rise; a = np.sin(u * np.pi / 2); t = np.linspace(0, 1, m // 2 + 1); cx, cy, hx, hy = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
        for side in range(4):  # four webs meeting in sharp groins, each from its open edge in to the diagonal
            lim = np.abs(a)[:, None] + (1 - np.abs(a))[:, None] * (1 - t)[None]; H = z + arch(a, r)[:, None] * np.ones_like(lim); A = np.repeat(a[:, None], m // 2 + 1, 1)
            px, py = {0: (A, -lim), 1: (lim, A), 2: (-A, lim), 3: (-lim, -A)}[side]; self.grid(np.dstack([cx + px * hx, cy + py * hy, H]), mat, flip=True, lod=(l,))


@method(Part)
def dome(self, r, h, mat, *, z=0.0, n=(32, 16, 8), ribs=0, rib_mat=None, rib=.14, top=0.0, seg=10, lod=ALL):
    """Half dome of radius r and height h on z. top: radius of the opening at the crown (for a lantern). ribs: number of raised ribs."""
    e = np.arcsin(top / r) if top else 0.0; t = np.linspace(0, np.pi / 2 - e, seg + 1); p = Profile(r, z); p.p = [(r * np.cos(q), z + h * np.sin(q)) for q in t]; p.s = [True] * len(p.p); self.revolve(p, mat, n=n, caps=False, tol=(0, .04 * r, .1 * r), lod=lod)
    for k in range(ribs):
        with self.at(0, 0, 0, rot=k * 360 / ribs, lod=MID) as q: q.sweep(np.c_[np.full(seg + 1, 0.0), -r * np.cos(t) * 1.002, z + h * np.sin(t)], Profile(-rib / 2, -.02).to(-rib / 2, rib * .35).to(rib / 2, rib * .35).to(rib / 2, -.02), rib_mat or mat, up=(0, 0, 1) if False else (0, -.02, 1), lod=MID, caps=False)


@method(Part)
@contextmanager
def shell(self, ring, z1, z0=0.0, mat="siding_white", **kw):
    """A small ring (or open run) of walls inside the current frame, with the same facades as b.walls(): `with p.shell(ring, 3.0) as w: w.front.put(...)`.
    For cupolas, dormers, penthouses, kiosks. It is finished when the block ends."""
    from .walls import Walls
    keep = getattr(self, "_walls", None); self._walls = []; w = Walls(self, ring, z1, z0, mat, **{"shadow": False, **kw})
    try: yield w; w.finish()
    finally: self._walls = keep if keep is not None else []


def polygon(r, n, start=None):
    """Regular polygon ring, counter-clockwise, flat side to the front; r = distance to the flats."""
    s = -90 - 180 / n if start is None else start; t = np.radians(s + np.arange(n) * 360 / n); R = r / np.cos(np.pi / n); return np.c_[np.cos(t) * R, np.sin(t) * R]


@method(Part)
def cupola(self, w, h, *, sides=4, mat="paint_white", opening=None, sill=.35, base=0.0, base_mat=None, cornice=None, roof="dome", roof_h=None, roof_mat="roof_copper", finial=.8, finial_mat=None, pilasters=False):
    """Lantern or cupola on the origin: w = distance between opposite sides, h = height of its walls. opening: any Window, Louver opening or Void put into every side.
    roof: dome, pyramid, ogee or flat; base: height of a plain base below it (reaching down 1 m further into the roof)."""
    ring = polygon(w / 2, sides); z = base
    if base: self.extrude(polygon(w / 2 + .12, sides), -1.0, base, base_mat or mat, bottom=False)
    with self.shell(ring, z + h, z if base else z - 1.0, mat) as s:
        for f in s:
            if opening is not None: f.put(opening, f.L / 2, z + sill)
            if pilasters:
                for u in (.09, f.L - .09):
                    with f.on(u, z) as p: p.pilaster(.16, h, .05, mat)
    c = cornice or Prof.cornice(w * .1, w * .09); self.sweep(ring, c, mat, z=z + h, closed=True); zt = z + h + c.height; self.extrude(ring, z + h, zt, mat, lod=ALL); rh = roof_h or (w * .5 if roof == "dome" else w * .7); r = polygon(w / 2 + (.02 if roof != "flat" else 0), sides)
    if roof in ("dome", "ogee"):
        t = np.linspace(0, 1, 9); k = np.sqrt(1 - t ** 2) if roof == "dome" else np.interp(t, [0, .12, .3, .5, .7, .85, 1], [1, .98, .86, .55, .25, .12, .03]); k[-1] = max(k[-1], .02)
        for l in ALL: q = slice(None) if l == 0 else (slice(None, None, 2) if l == 1 else [0, 4, 8]); self.grid(np.stack([np.c_[np.r_[r, r[:1]] * s, np.full(sides + 1, zt + rh * a)] for s, a in zip(k[q], t[q])], 1), roof_mat, sharp_u=list(range(1, sides)) if sides < 12 else None, lod=(l,))
    elif roof == "pyramid":
        for i in range(sides): a, c2 = r[i], r[(i + 1) % sides]; self.poly([(*a, zt), (*c2, zt), (0, 0, zt + rh)], roof_mat)
    else: rh = 0
    if finial:
        fm = finial_mat or roof_mat; self.revolve(Profile(.06, zt + rh - .05).to(.05, zt + rh + finial * .3).to(.13, zt + rh + finial * .36).to(.17, zt + rh + finial * .48).to(.13, zt + rh + finial * .6).to(.03, zt + rh + finial * .66).to(.008, zt + rh + finial), fm, n=(10, 6, 0), lod=MID)
    return zt + rh


# ---------------------------------------------------------------------------------------------- letters
@functools.lru_cache(None)
def _glyphs(text, font, weight, tracking=0.0):
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    pr = FontProperties(family=font, weight=weight)
    if tracking:  # letter by letter, each moved on by the extra space
        from matplotlib.textpath import text_to_path
        cap = TextPath((0, 0), "H", size=100, prop=pr).get_extents().height; adv = lambda s: text_to_path.get_text_width_height_descent(s, pr, False)[0] * 100 / pr.get_size_in_points() if s else 0.0; out = []
        for i, ch in enumerate(text):
            if ch.isspace(): continue
            from shapely.affinity import translate
            out += [translate(q, adv(text[:i + 1]) - adv(ch) + i * tracking * cap) for q in _glyphs(ch, font, weight)[0]]
        return out, (min(q.bounds[0] for q in out), max(q.bounds[2] for q in out)), cap
    tp = TextPath((0, 0), text, size=100, prop=pr); tp.should_simplify = False; rings = [np.asarray(r) for r in tp.to_polygons(closed_only=True) if len(r) > 3]; g = None
    for r in sorted(rings, key=lambda r: -abs(Polygon(r).area)):  # holes are the rings that lie inside others
        p = Polygon(r).buffer(0); g = p if g is None else (g.difference(p) if g.contains(p.representative_point()) else g.union(p))
    b = g.bounds; cap = TextPath((0, 0), "H", size=100, prop=pr).get_extents().height
    return [q for q in getattr(g, "geoms", [g])], (b[0], b[2]), cap


@method(Part)
def letters(self, text, h, mat, *, x=0.0, z=0.0, y=-.004, raised=0.0, font="STIXGeneral", weight="normal", width=None, align="center", tracking=0.0, lod=FINE):
    """Lettering on the plane y (just in front of the wall): capital height h, its foot at z. raised > 0: solid letters that thick. width: squeeze or stretch the
    line to this width. tracking: extra space between the letters, as a share of the capital height. Names of buildings only, never logos or seals."""
    G, (b0, b1), cap = _glyphs(text, font, weight, tracking); k = h / cap; kx = k if width is None else width / (b1 - b0); x0 = {"center": -(b0 + b1) / 2 * kx, "left": -b0 * kx, "right": -b1 * kx}[align] + x
    for g in G:
        g = g.simplify(cap * .012); rs = [np.array(g.exterior.coords)[:-1]] + [np.array(i.coords)[:-1] for i in g.interiors]; rs = [r * [kx, k] + [x0, z] for r in rs]; rs[0] = rs[0] if _ccw(rs[0]) else rs[0][::-1]; rs[1:] = [r[::-1] if _ccw(r) else r for r in rs[1:]]
        V = np.vstack(rs); yy = y - raised; self.emit(np.c_[V[:, 0], np.full(len(V), yy), V[:, 1]], earcut2(rs), np.broadcast_to([0, -1.0, 0], (len(V), 3)), V, mat, lod=lod)
        if raised:
            for r in rs: n = np.roll(r, -1, 0); A = np.c_[r[:, 0], np.full(len(r), yy), r[:, 1]]; B = np.c_[n[:, 0], np.full(len(r), yy), n[:, 1]]; off = [0, raised, 0]; W = np.stack([A, A + off, B + off, B], 1).reshape(-1, 3); d = unit(n - r); N = np.repeat(np.c_[d[:, 1], np.zeros(len(r)), -d[:, 0]], 4, 0); i = np.arange(len(r))[:, None, None] * 4; self.emit(W, (np.array([[0, 1, 2], [0, 2, 3]])[None] + i).reshape(-1, 3), N, W[:, [0, 2]], mat, lod=lod)
