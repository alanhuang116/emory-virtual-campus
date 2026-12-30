"""Windows, doors, panels, niches: everything that is cut into a wall.

An Opening knows its outline and how to line and fill the hole at each level of detail. It is described once and placed many times:

    win = Window(1.10, 2.10, Sash(4, 3, 3), depth=.14, sill=dict(out=.05), surround=(P.flat(.12, .03), "marble_pink"))
    f.row(win, v=1.2, us=[...], use="office")

Local frame of an opening: x = 0 in its middle, z = 0 at its sill, y = 0 in the wall face, y > 0 into the wall."""
from __future__ import annotations
import numpy as np
from .mesh import ALL, BEVEL, COARSE, FAR, FINE, MID, MAT_KIND, MAT_NAME, Part, earcut2, mat_id, unit
from .shapes import P as Prof, Profile, method

FRAME = "paint_white"


# ---------------------------------------------------------------------------------------------- joinery: methods of Part
@method(Part)
def frame(self, x0, x1, z0, z1, w, y, yb, mat, lod=ALL, outer=0.0):
    """Rectangular frame seen from the front: face at depth y, inner edges running back to yb. w: width, or (left, right, bottom, top).
    outer: also draw the outside edges, reaching back to this depth (for a sash standing in front of something)."""
    l, r, b, t = (w,) * 4 if np.isscalar(w) else w; O = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]; I = [(x0 + l, z0 + b), (x1 - r, z0 + b), (x1 - r, z1 - t), (x0 + l, z1 - t)]
    V = np.array([(x, y, z) for x, z in O + I]); T = np.array([[k, (k + 1) % 4, 4 + (k + 1) % 4] for k in range(4)] + [[k, 4 + (k + 1) % 4, 4 + k] for k in range(4)]); keep = [q for q, ww in enumerate((b, r, t, l) * 2) if ww > 1e-6]
    self.emit(V, T[keep], np.broadcast_to([0, -1.0, 0], V.shape), V[:, [0, 2]], mat, lod=lod)
    if yb > y and not (self.flat and yb - y < .04):
        for k in range(4):
            if (b, r, t, l)[k] > 1e-6: (ax, az), (bx, bz) = I[k], I[(k + 1) % 4]; self.quad((ax, y, az), (bx, y, bz), (bx, yb, bz), (ax, yb, az), mat, lod=lod)
    if outer > y:
        for k in range(4): (ax, az), (bx, bz) = O[k], O[(k + 1) % 4]; self.quad((bx, y, bz), (ax, y, az), (ax, outer, az), (bx, outer, bz), mat, lod=lod)


@method(Part)
def mbar(self, x0, z0, x1, z1, w, y, yb, mat, lod=FINE, ends=False):
    """Straight bar between two points of the window plane. Wide ones (mullions, transoms) are square; glazing bars under 45 mm are chamfered to a ridge like the
    real ones, which also saves a third of the triangles; high above the ground they are drawn flat."""
    a, b = np.array([x0, z0], float), np.array([x1, z1], float); d = unit(b - a); n = np.array([d[1], -d[0]]) * w / 2  # n: right-hand side
    q = lambda p, yy: (p[0], yy, p[1])
    if w < .045 and not ends:
        if self.flat: self.quad(q(a + n, y), q(b + n, y), q(b - n, y), q(a - n, y), mat, lod=lod); return
        self.quad(q(a + n, yb), q(b + n, yb), q(b, y), q(a, y), mat, lod=lod); self.quad(q(a, y), q(b, y), q(b - n, yb), q(a - n, yb), mat, lod=lod); return
    self.quad(q(a + n, y), q(b + n, y), q(b - n, y), q(a - n, y), mat, lod=lod)
    self.quad(q(b + n, y), q(a + n, y), q(a + n, yb), q(b + n, yb), mat, lod=lod); self.quad(q(a - n, y), q(b - n, y), q(b - n, yb), q(a - n, yb), mat, lod=lod)
    if ends: self.quad(q(a + n, y), q(a - n, y), q(a - n, yb), q(a + n, yb), mat, lod=lod); self.quad(q(b - n, y), q(b + n, y), q(b + n, yb), q(b - n, yb), mat, lod=lod)


@method(Part)
def marc(self, cx, cz, r, w, a0, a1, y, yb, mat, n=8, lod=FINE):
    """Curved glazing bar or arched frame: centre line radius r, from angle a0 to a1 (degrees, 0 = right, 90 = up)."""
    t = np.radians(np.linspace(a0, a1, n + 1)); c, s = np.cos(t), np.sin(t); ro, ri = r + w / 2, r - w / 2; pt = lambda rr, yy: np.c_[cx + c * rr, np.full(n + 1, yy), cz + s * rr]
    ln = np.radians(abs(a1 - a0)) * r * np.linspace(0, 1, n + 1); uv = lambda k: np.dstack([np.repeat(ln[:, None], 2, 1), np.broadcast_to([0, k], (n + 1, 2))])
    if w < .045 and yb > y and not self.flat: self.grid(np.stack([pt(ro, yb), pt(r, y), pt(ri, yb)], 1), mat, np.dstack([np.repeat(ln[:, None], 3, 1), np.broadcast_to([0, w / 2, w], (n + 1, 3))]), sharp_v=[1], lod=lod); return
    self.grid(np.stack([pt(ro, y), pt(ri, y)], 1), mat, uv(w), lod=lod)
    if yb > y and not (self.flat and w < .045):
        self.grid(np.stack([pt(ri, y), pt(ri, yb)], 1), mat, uv(yb - y), lod=lod)
        self.grid(np.stack([pt(ro, yb), pt(ro, y)], 1), mat, uv(yb - y), lod=lod)


@method(Part)
def soldier(self, x0, x1, z, h=.2032, mat="brick_red", *, y=-.004, splay=0.0, lod=MID):
    """Row of standing bricks over an opening or along a wall, from x0 to x1, foot at z; splay: the row leans outward at both ends by this much (flat arch)."""
    n = max(1, int(round((x1 - x0) / .067733))); t = np.linspace(0, 1, n + 1); lo, hi = x0 + (x1 - x0) * t, x0 - splay + (x1 - x0 + 2 * splay) * t; k = np.arange(n); f = lambda x, zz: np.c_[x, np.full(n, y), np.full(n, zz)]
    V = np.stack([f(lo[:-1], z), f(lo[1:], z), f(hi[1:], z + h), f(hi[:-1], z + h)], 1).reshape(-1, 3); g, c = .067733, .2032; col = (k % 5) * c; uv = np.stack([np.c_[col, (2 * k + 1) * g], np.c_[col, 2 * k * g], np.c_[col + c, 2 * k * g], np.c_[col + c, (2 * k + 1) * g]], 1).reshape(-1, 2)  # every quad shows one whole brick of the shader's grid, turned upright
    if self.flat: lod = tuple(l for l in lod if l); self.quad((x0, y, z), (x1, y, z), (x1 + splay, y, z + h), (x0 - splay, y, z + h), mat, lod=FINE)
    if 0 in lod: self.emit(V, (np.array([[0, 1, 2], [0, 2, 3]])[None] + k[:, None, None] * 4).reshape(-1, 3), np.broadcast_to([0, -1.0, 0], V.shape), uv, mat, lod=FINE, uv_done=True)
    self.quad((x0, y, z), (x1, y, z), (x1 + splay, y, z + h), (x0 - splay, y, z + h), mat, lod=tuple(l for l in lod if l))


def _tilt(k): """A tiny fixed lean per pane: real glazing is never perfectly flat, so neighbouring panes catch different sky."""; h = np.modf(np.sin(k * np.array([12.9898, 78.233])) * 43758.5453)[0]; return unit(np.array([h[0] * .010, -1.0, h[1] * .010]))


@method(Part)
def panes(self, xs, zs, y, glass, lod=FINE, tilt=True, under=True):
    """One glass quad per pane between the cut positions xs and zs. under: high above the ground the outer panes run 3 cm under the frame."""
    xs, zs = np.array(xs, float), np.array(zs, float); V, N, I = [], [], []
    if self.flat and under: xs[[0, -1]] += (-.03, .03); zs[[0, -1]] += (-.03, .03)  # runs under the frame, whose inner edges are left out
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            b = len(V); V += [(xs[i], y, zs[j]), (xs[i + 1], y, zs[j]), (xs[i + 1], y, zs[j + 1]), (xs[i], y, zs[j + 1])]; N += [_tilt(i * 7.3 + j * 3.1 + xs[0] * 5.7 + zs[0] * 1.3) if tilt else (0, -1, 0)] * 4; I += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
    V = np.array(V); self.emit(V, I, np.array(N, float), V[:, [0, 2]], glass, lod=lod)


@method(Part)
def pane(self, ring, y, glass, lod=FINE, k=0.0):
    """One glass pane of any shape: ring of (x, z), counter-clockwise."""
    r = np.asarray(ring, float); V = np.c_[r[:, 0], np.full(len(r), y), r[:, 1]]; self.emit(V, earcut2([r]), np.broadcast_to(_tilt(k), V.shape), r, glass, lod=lod)


def sector(cx, cz, r0, r1, a0, a1, n=4):
    """Outline of a piece of a fan between two radii and two angles (degrees), counter-clockwise."""
    t = np.radians(np.linspace(a0, a1, n + 1)); o = np.c_[cx + np.cos(t) * r1, cz + np.sin(t) * r1]; return np.r_[o, [[cx, cz]]] if r0 < 1e-6 else np.r_[o, np.c_[cx + np.cos(t[::-1]) * r0, cz + np.sin(t[::-1]) * r0]]


# ---------------------------------------------------------------------------------------------- what fills one light of a window
class Light:
    """Filling of one rectangular light. Subclasses draw level 0; levels 1 and 2 are shared."""
    keep = .6  # share of the glazing bars' area that thickens the frame at LOD1, so the window keeps its brightness

    def fine(self, p, x0, x1, z0, z1, y, c): raise NotImplementedError
    def bars(self, w, h, c): """Area of frame and bars in front of the glass."""; return 0.0
    def inset(self, w, h, c): return min(self.bars(w, h, c) * self.keep / max(2 * (w + h), .1), .2 * min(w, h))
    def rails(self, z0, z1): """Heights of strong horizontal rails that stay visible at LOD1."""; return []

    def coarse(self, p, x0, x1, z0, z1, y, c):
        i = self.inset(x1 - x0, z1 - z0, c); cut = [z0 + i] + [q for r in self.rails(z0, z1) for q in (r - .03, r + .03)] + [z1 - i]
        for a, b in zip(cut[0::2], cut[1::2]): p.quad((x0 + i, y, a), (x1 - i, y, a), (x1 - i, y, b), (x0 + i, y, b), c.glass, lod=(1,))


def _cuts(a, b, n): return np.linspace(a, b, n + 1) if np.isscalar(n) else np.r_[a, a + (b - a) * np.asarray(n, float), b]


class Fixed(Light):
    """Fixed glazing, cols x rows panes. cols or rows may be a list for uneven panes: where the cuts lie, as rising fractions of the whole ([.3, .54, .84]: four rows)."""
    def __init__(self, cols=1, rows=1, stile=.045, muntin=None): self.cols, self.rows, self.stile, self.m = cols, rows, stile, muntin
    def _n(self, v): return v if np.isscalar(v) else len(v) + 1
    def bars(self, w, h, c): m = self.m or c.muntin; return 2 * (w + h) * self.stile + m * (h * (self._n(self.cols) - 1) + w * (self._n(self.rows) - 1))
    def fine(self, p, x0, x1, z0, z1, y, c):
        m = self.m or c.muntin; s = self.stile; yb = y + (.012 if p.flat else .03)
        if s: p.frame(x0, x1, z0, z1, s, y, yb, c.mat, lod=FINE)
        a, b, d, e = x0 + s, x1 - s, z0 + s, z1 - s; X, Z = _cuts(a, b, self.cols), _cuts(d, e, self.rows)
        o = .001 if p.flat else .008  # a flat bar lies a full centimetre in front of the glass
        for x in X[1:-1]: p.mbar(x, d, x, e, m, y + o, yb, c.mat)
        for z in Z[1:-1]: p.mbar(a, z, b, z, m, y + o + .001, yb, c.mat)
        p.panes(X, Z, yb, c.glass)


class Sash(Light):
    """Double-hung window: `cols` panes wide, `top` rows in the upper sash and `bottom` rows in the lower one. The upper sash stands in front."""
    def __init__(self, cols=3, top=2, bottom=None, *, split=.5, stile=.045, rail=.035, foot=.07, muntin=None): self.cols, self.top, self.bottom, self.split, self.stile, self.rail, self.foot, self.m = cols, top, bottom if bottom is not None else top, split, stile, rail, foot, muntin
    def bars(self, w, h, c): m = self.m or c.muntin; return 2 * (w + h) * self.stile + w * self.rail + m * (h * (self.cols - 1) + w * (self.top + self.bottom - 2))
    def rails(self, z0, z1): return [z0 + (z1 - z0) * (1 - self.split)]
    def fine(self, p, x0, x1, z0, z1, y, c):
        m = self.m or c.muntin; s, r = self.stile, self.rail; zm = z0 + (z1 - z0) * (1 - self.split)
        for a, b, wb, wt, yy, rows in ((zm - r / 2, z1, r, s, y, self.top), (z0, zm + r / 2, self.foot, r, y + .035, self.bottom)):
            g = yy + (.012 if p.flat else .025); p.frame(x0, x1, a, b, (s, s, wb, wt), yy, g, c.mat, lod=FINE); X, Z = _cuts(x0 + s, x1 - s, self.cols), _cuts(a + wb, b - wt, rows)
            for x in X[1:-1]: p.mbar(x, Z[0], x, Z[-1], m, yy + .006, g, c.mat)
            for z in Z[1:-1]: p.mbar(X[0], z, X[-1], z, m, yy + .007, g, c.mat)
            p.panes(X, Z, g, c.glass)
        p.quad((x0, y + .035, zm - r / 2), (x1, y + .035, zm - r / 2), (x1, y, zm - r / 2), (x0, y, zm - r / 2), c.mat, lod=FINE)  # shadow line under the upper sash


class Casement(Light):
    """Side-hung leaves next to each other, each with its own frame and cols x rows panes."""
    def __init__(self, leaves=2, cols=2, rows=4, stile=.05, muntin=None): self.leaves, self.cols, self.rows, self.stile, self.m = leaves, cols, rows, stile, muntin
    def bars(self, w, h, c): m = self.m or c.muntin; return 2 * (w + h * self.leaves) * self.stile + m * (h * (self.cols - 1) * self.leaves + w * (self.rows - 1))
    def fine(self, p, x0, x1, z0, z1, y, c):
        X = np.linspace(x0, x1, self.leaves + 1); f = Fixed(self.cols, self.rows, self.stile, self.m)
        for a, b in zip(X[:-1], X[1:]): f.fine(p, a, b, z0, z1, y, c)


class Solid(Light):
    """A closed panel instead of glass (spandrel, blind light)."""
    def __init__(self, mat=None, recess=.02): self.pmat, self.recess = mat, recess
    def fine(self, p, x0, x1, z0, z1, y, c): p.quad((x0, y + self.recess, z0), (x1, y + self.recess, z0), (x1, y + self.recess, z1), (x0, y + self.recess, z1), c.mat if self.pmat is None else self.pmat, lod=FINE)
    def coarse(self, p, x0, x1, z0, z1, y, c): p.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), c.mat if self.pmat is None else self.pmat, lod=(1,))


class Louver(Light):
    """Slanted blades."""
    def __init__(self, pitch=.11, mat="louver", blade=.09): self.pitch, self.lmat, self.blade = pitch, mat, blade
    def fine(self, p, x0, x1, z0, z1, y, c):
        n = max(2, int(round((z1 - z0) / self.pitch))); s = (z1 - z0) / n
        for k in range(n): z = z0 + k * s; p.quad((x0, y, z), (x1, y, z), (x1, y + self.blade, z + s), (x0, y + self.blade, z + s), self.lmat, lod=FINE); p.quad((x0, y + self.blade, z), (x1, y + self.blade, z), (x1, y, z), (x0, y, z), self.lmat, lod=FINE)
        yb = y + self.blade + .01; p.quad((x0 - .02, yb, z0 - .02), (x1 + .02, yb, z0 - .02), (x1 + .02, yb, z1 + .02), (x0 - .02, yb, z1 + .02), "shadow_void", lod=FINE)      # the dark duct behind the blades: nobody looks past their ends into the hollow house
    def coarse(self, p, x0, x1, z0, z1, y, c): p.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), self.lmat, lod=(1,))
    def arched(self, p, reg, y, c):
        """Blades cut to the shape of an arched head."""
        from shapely.geometry import LineString
        x0, z0, x1, z1 = reg.bounds; n = max(2, int(round((z1 - z0) / self.pitch))); s = (z1 - z0) / n
        for k in range(n):
            z = z0 + k * s; w = [LineString([(x0 - 1, q), (x1 + 1, q)]).intersection(reg) for q in (z + 1e-4, min(z + s, z1 - .01))]
            if w[0].is_empty or w[1].is_empty: continue
            (a, _, b, _), (c0, _, d, _) = w[0].bounds, w[1].bounds; p.quad((a, y, z), (b, y, z), (d, y + self.blade, z + s), (c0, y + self.blade, z + s), self.lmat, lod=FINE); p.quad((a, y + self.blade, z), (b, y + self.blade, z), (b, y, z), (a, y, z), self.lmat, lod=FINE)
        r = np.array(reg.simplify(.03).exterior.coords)[:-1]; r = r if (np.roll(r[:, 1], -1) * r[:, 0] - np.roll(r[:, 0], -1) * r[:, 1]).sum() > 0 else r[::-1]; p.poly(np.c_[r[:, 0], np.full(len(r), y + self.blade + .01), r[:, 1]], "shadow_void", lod=FINE); p.poly(np.c_[r[:, 0], np.full(len(r), c.depth), r[:, 1]], self.lmat, lod=(1,))


class Leaf(Light):
    """One door leaf. rows: heights of its fields from the top as fractions; fields: 'g' glass or 'p' panel, one letter per row (and column).
    handle: 'pull', 'long' (tall tube), 'bar' (across), 'lever', 'knob' or None. Hinges, lock and, on wood and paint, a kick plate come by themselves; hardware=False: none.
    plate: kick plate yes or no. closer: door closer on the outside (default only on closed service doors)."""
    def __init__(self, fields="gp", rows=(.6,), cols=1, stile=.12, kick=.2, handle="pull", hand="right", hmat="aluminium", muntins=(1, 1), *, hardware=True, plate=None, closer=None):
        self.fields, self.rows, self.cols, self.stile, self.kick, self.handle, self.hand, self.hmat, self.muntins, self.hardware, self.plate, self.closer = fields, rows, cols, stile, kick, handle, hand, hmat, muntins, hardware, plate, closer
    def fine(self, p, x0, x1, z0, z1, y, c):
        s = self.stile; xs = np.linspace(x0 + s, x1 - s, self.cols + 1); H = z1 - s - (z0 + self.kick); cut = np.r_[z1 - s, z1 - s - H * np.asarray(self.rows, float), z0 + self.kick]; yb = y + .03; rail = .09
        zc = [(cut[k + 1] + (rail / 2 if k < len(cut) - 2 else 0), cut[k] - (rail / 2 if k else 0)) for k in range(len(cut) - 1)]; g = .06 if self.cols > 1 else 0; p.frame(x0, x1, z0, z1, (s, s, self.kick, s), y, yb, c.mat, lod=FINE)
        for k in range(len(zc) - 1): p.mbar(xs[0], (zc[k][0] + zc[k + 1][1]) / 2, xs[-1], (zc[k][0] + zc[k + 1][1]) / 2, rail, y, yb, c.mat)
        for x in xs[1:-1]: p.mbar(x, z0 + self.kick, x, z1 - s, g, y + .0005, yb, c.mat)
        for k, (a, b) in enumerate(zc):
            for i in range(self.cols):
                u0, u1 = xs[i] + (g / 2 if i else 0), xs[i + 1] - (g / 2 if i < self.cols - 1 else 0); f = self.fields[min(k * self.cols + i if len(self.fields) >= len(zc) * self.cols else k, len(self.fields) - 1)]
                if f == "g":
                    X, Z = _cuts(u0, u1, self.muntins[0]), _cuts(a, b, self.muntins[1]); p.panes(X, Z, yb, c.glass)
                    for x in X[1:-1]: p.mbar(x, a, x, b, c.muntin, y + .01, yb, c.mat)
                    for z in Z[1:-1]: p.mbar(u0, z, u1, z, c.muntin, y + .011, yb, c.mat)
                else: q = min(.05, (u1 - u0) / 5, (b - a) / 5); p.frame(u0, u1, a, b, q, yb, yb, c.mat, lod=FINE); p.quad((u0 + q, y + .012, a + q), (u1 - q, y + .012, a + q), (u1 - q, y + .012, b - q), (u0 + q, y + .012, b - q), c.mat, lod=FINE); _bevel(p, u0, u1, a, b, q, yb, y + .012, c.mat)
        hx = x1 - s / 2 if self.hand == "right" else x0 + s / 2
        if self.handle == "pull": p.pipe([(hx, y, z0 + .92), (hx, y - .06, z0 + .92), (hx, y - .06, z0 + 1.28), (hx, y, z0 + 1.28)], .012, self.hmat, n=(6,), caps=False, lod=FINE)
        elif self.handle == "long": p.pipe([(hx, y - .055, z0 + .75), (hx, y - .055, z0 + 1.65)], .014, self.hmat, n=(8,), lod=FINE); [p.box(hx - .008, hx + .008, y - .05, y, z0 + q - .008, z0 + q + .008, self.hmat, skip="FB", lod=FINE) for q in (.88, 1.52)]
        elif self.handle == "lever": s2 = -1 if self.hand == "right" else 1; p.box(hx - .022, hx + .022, y - .008, y, z0 + .92, z0 + 1.12, self.hmat, skip="B", lod=FINE); p.pipe([(hx, y, z0 + 1.0), (hx, y - .05, z0 + 1.0), (hx + s2 * .11, y - .05, z0 + 1.0)], .009, self.hmat, n=(6,), lod=FINE)
        elif self.handle == "bar": p.box(x0 + s * .6, x1 - s * .6, y - .07, y - .03, z0 + 1.0, z0 + 1.05, self.hmat, skip="", lod=FINE)
        elif self.handle == "knob": p.box(hx - .03, hx + .03, y - .06, y, z0 + .98, z0 + 1.04, self.hmat, skip="B", lod=FINE)
        if self.hardware and not p.flat: self._hardware(p, x0, x1, z0, z1, y, c, hx)
    def _hardware(self, p, x0, x1, z0, z1, y, c, hx):
        """Hinges, lock, kick plate, closer."""
        s = self.stile; side = -1 if self.hand == "right" else 1; xh = x0 if side < 0 else x1; m = mat_id(c.mat); H = z1 - z0; soft = MAT_NAME[m].startswith(("wood", "paint"))
        for z in (z0 + .2, z0 + H / 2 - .05, z1 - .3): p.box(xh - .011, xh + .011, y - .02, y, z, z + .1, self.hmat, skip="B", lod=FINE)
        if self.handle and self.handle != "lever": p.disc(hx, y, z0 + 1.36 if self.handle == "pull" else z0 + 1.12 if self.handle != "long" else z0 + .66, .019, .008, self.hmat, 8)
        if (self.plate if self.plate is not None else soft) and self.kick >= .16: p.box(x0 + s * .3, x1 - s * .3, y - .005, y, z0 + .025, z0 + self.kick - .015, self.hmat, skip="B", lod=FINE)
        if self.closer if self.closer is not None else "g" not in self.fields: xa = xh - side * .07; xb = xh - side * .33; p.box(min(xa, xb), max(xa, xb), y - .05, y, z1 - .085, z1 - .03, self.hmat, skip="B", lod=FINE); p.bar([(xb + side * .05, y - .03, z1 - .024), (xh - side * .52, y - .16, z1 - .02), (xh - side * .30, y - .035, z1 + .02)], .02, .006, self.hmat, lod=FINE)
    def coarse(self, p, x0, x1, z0, z1, y, c):
        s = self.stile; H = z1 - s - (z0 + self.kick); cut = np.r_[z1 - s, z1 - s - H * np.asarray(self.rows, float), z0 + self.kick]
        for k in range(len(cut) - 1):
            if self.fields[min(k * self.cols, len(self.fields) - 1)] == "g": p.quad((x0 + s, y, cut[k + 1]), (x1 - s, y, cut[k + 1]), (x1 - s, y, cut[k]), (x0 + s, y, cut[k]), c.glass, lod=(1,))


def _bevel(p, x0, x1, z0, z1, q, yb, y, mat):
    O = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]; I = [(x0 + q, z0 + q), (x1 - q, z0 + q), (x1 - q, z1 - q), (x0 + q, z1 - q)]
    for k in range(4): a, b, c, d = O[k], O[(k + 1) % 4], I[(k + 1) % 4], I[k]; p.quad((a[0], yb, a[1]), (b[0], yb, b[1]), (c[0], y, c[1]), (d[0], y, d[1]), mat, lod=FINE)


class Fan:
    """Glazing of a half-round head, radii as fractions of the glass radius.
    rings: [(radius, bar width)] concentric bars; spokes: [(r_from, r_to, number of equal parts or list of angles, bar width)].
    stilt: height of the straight piece between the transom and the springing line of the arch; rings then stand on legs. bar: height of the transom."""
    def __init__(self, rings=((.55, .05),), spokes=((0, .55, 6, None), (.55, 1, 5, None)), n=14, stilt=0.0, bar=None): self.rings, self.spokes, self.n, self.stilt, self.bar = rings, spokes, n, stilt, bar
    def _ang(self, k): return np.linspace(0, 180, k + 1) if np.isscalar(k) else np.r_[0, [q for q in k if 0 < q < 180], 180]
    def fine(self, p, cx, cz, r, y, c):
        m = c.muntin; yb = y + .03; s = self.stilt; rr = sorted({0.0, 1.0} | {q for q, _ in self.rings} | {q for s in self.spokes for q in s[:2]})
        for q, w in self.rings:
            p.marc(cx, cz, r * q, w or m, 0, 180, y + .004, yb, c.mat, n=self.n)
            if s: [p.mbar(cx + e * r * q, cz - s, cx + e * r * q, cz, w or m, y + .004, yb, c.mat) for e in (-1, 1)]
        for a, b, k, w in self.spokes:
            for t in self._ang(k)[1:-1]: t = np.radians(t); p.mbar(cx + np.cos(t) * r * a, cz + np.sin(t) * r * a, cx + np.cos(t) * r * b, cz + np.sin(t) * r * b, w or m, y + .008, yb, c.mat)
        for a, b in zip(rr[:-1], rr[1:]):
            k = next((s[2] for s in self.spokes if s[0] <= a + 1e-9 and s[1] >= b - 1e-9), 1); A = self._ang(k)
            for j, (t0, t1) in enumerate(zip(A[:-1], A[1:])): p.pane(sector(cx, cz, r * a, r * b, t0, t1, max(1, int(round(self.n * (t1 - t0) / 180)))), yb, c.glass, k=j * 2.7 + a * 9)
            if s: [p.pane(np.array([(x0, cz - s), (x1, cz - s), (x1, cz), (x0, cz)]), yb, c.glass, k=a * 9 + x0) for x0, x1 in ([(cx - r * b, cx + r * b)] if a < 1e-6 else [(cx - r * b, cx - r * a), (cx + r * a, cx + r * b)])]
    def coarse(self, p, cx, cz, r, y, c):
        big = [(q, w) for q, w in self.rings if (w or 0) >= .045]; edge = [0.0] + [v for q, w in sorted(big) for v in (q - w / 2 / r, q + w / 2 / r)] + [.965]; s = self.stilt
        for a, b in zip(edge[0::2], edge[1::2]):
            g = sector(cx, cz, r * a, r * b, 0, 180, 6)
            if s: q = g.tolist(); g = np.array([(cx + r * b, cz - s)] + q[:7] + [(cx - r * b, cz - s)] + ([(cx - r * a, cz - s)] + q[7:] + [(cx + r * a, cz - s)] if a > 1e-6 else []))
            p.pane(g, y, c.glass, lod=(1,))


# ---------------------------------------------------------------------------------------------- the hole itself
class Opening:
    """A hole of width w and height h. shape: 'rect', 'segment' (flat arch, needs rise), 'round' (half-round head), 'ellipse' (rise),
    'gothic' (pointed), 'circle', or a list of (x, z) points. depth: how far the reveal goes back before anything fills it.

    reveal: material of the reveal (default: the wall). sill: dict(h, out, ext, mat). surround: (profile, material) or (profile, material, 'all').
    lintel: dict(h, ext, out, mat, splay, soldier); soldier=True: a row of standing bricks. key: dict(w, h, out, mat, top). hood: dict(kind 'flat'|'tri'|'seg', h, out, ext, mat, lift).
    shutters: dict(w, mat). extra(p): your own geometry in the local frame. use: what the room behind is for."""
    passage = False
    paintable = False  # may be drawn as a flat picture on the closed wall in the middle and far stage of a thrifty building
    eased = True  # the edge between wall and reveal is rounded off at LOD0 in stone walls

    def __init__(self, w, h, *, shape="rect", rise=None, depth=.15, reveal=None, sill=None, surround=None, lintel=None, key=None, hood=None, shutters=None, extra=None, use=None, lod2=True, segs=(16, 8, 4), collide=True):
        if not isinstance(shape, str): shape = np.asarray(shape, float).tolist()
        self.w, self.h, self.shape, self.depth, self.reveal, self.sill, self.surround, self.lintel, self.key, self.hood, self.shutters, self.extra, self.use, self.lod2, self.segs = float(w), float(h), shape, depth, reveal, sill, surround, lintel, key, hood, shutters, extra, use, lod2, segs
        self.rise = {"rect": 0.0, "round": w / 2, "circle": h / 2, "gothic": w * .866, "segment": rise or .12 * w, "ellipse": rise or w / 4}.get(shape, 0.0) if isinstance(shape, str) else 0.0; self._cache = {}
        if shape == "gothic" and rise: self.rise = rise

    # -- outline
    @property
    def spring(self): """Height where the head starts to curve."""; return self.h - self.rise
    def head(self, n):
        """Points of the head from the right springing over the top to the left one."""
        a, r = self.w / 2, self.rise; s = self.spring
        if self.shape == "rect" or r <= 0: return np.array([(a, self.h), (-a, self.h)])
        if self.shape == "segment": R = (a * a + r * r) / (2 * r); t0 = np.arcsin(a / R); t = np.linspace(t0, -t0, n + 1); return np.c_[np.sin(t) * R, s + r - R + np.cos(t) * R]
        if self.shape == "gothic": R = (a * a + r * r) / (2 * a); e = np.arctan2(r, R - a); m = max(1, n // 2); t = np.linspace(0, e, m + 1); q = np.c_[a - R + np.cos(t) * R, s + np.sin(t) * R]; return np.r_[q, (q * [-1, 1])[::-1][1:]]
        t = np.linspace(0, np.pi, n + 1); return np.c_[np.cos(t) * a, s + np.sin(t) * r]
    def outline(self, l=0):
        """Whole outline, counter-clockwise from the lower left corner."""
        n = self.segs[l]
        if not isinstance(self.shape, str): return np.asarray(self.shape, float)
        if self.shape == "circle": t = np.linspace(-np.pi / 2, 1.5 * np.pi, 2 * n + 1)[:-1]; return np.c_[np.cos(t) * self.w / 2, self.h / 2 + np.sin(t) * self.h / 2]
        a = self.w / 2; return np.r_[[(-a, 0), (a, 0)], self.head(n)]
    def bounds(self): o = self.outline(0); return float(o[:, 0].min()), float(o[:, 0].max()), float(o[:, 1].min()), float(o[:, 1].max())
    @property
    def flat_head(self): return self.shape == "rect"

    # -- the cut in the wall
    def cell(self, l):
        x0, x1, z0, z1 = self.bounds()
        if l < 2: m = 0 if self.flat_head else .06; q = m if not isinstance(self.shape, str) or self.shape == "circle" else 0; return x0 - q, x1 + q, z0 - q, z1 + m
        if not self.lod2 or self.w * self.h < .5: return None
        i = self.inset2(); return x0 + i, x1 - i, z0 + i, z1 - i - (0 if self.flat_head else self.rise * .22)
    def inset2(self): """How much smaller the opening is drawn at LOD2, to keep its brightness."""; return 0.0
    def span(self, z0, z1):
        """How wide the hole is between two heights above its sill, as (left, right), or None where a moulding may run on over it."""
        if z1 <= z0 or z1 <= 0 or z0 >= self.h: return None
        o = self.outline(0); d = np.roll(o, -1, 0) - o; f = np.abs(d[:, 1]) < 1e-9; s = np.where(f, 1.0, d[:, 1]); lo, hi = z0 - 1e-6, z1 + 1e-6; a, c = (lo - o[:, 1]) / s, (hi - o[:, 1]) / s; t0, t1 = np.maximum(0, np.minimum(a, c)), np.minimum(1, np.maximum(a, c)); t0, t1 = np.where(f, 0, t0), np.where(f, np.where((o[:, 1] >= lo) & (o[:, 1] <= hi), 1, -1), t1); k = t0 <= t1
        if not k.any(): return None
        X = np.r_[(o[:, 0] + d[:, 0] * t0)[k], (o[:, 0] + d[:, 0] * t1)[k]]; return float(X.min()), float(X.max())
    @property
    def foot_edge(self): """Does the eased edge run along the bottom too?"""; return self.sill is None and not self.passage
    def arris(self, mat, flat):
        """Width of the eased edge between this wall and the reveal at LOD0."""
        return 0.0 if flat or not self.eased or self.surround or self.depth < .05 or not isinstance(self.shape, str) or self.shape == "circle" else BEVEL.get(mat_id(mat), 0.0)

    # -- geometry
    def part(self, mat, tint=128, flat=False, arris=0.0) -> Part:
        """The finished opening in a wall of this material. flat: high above the ground, glazing bars lose their depth. arris: width of the eased edge."""
        k = (mat_id(mat), int(tint), flat, arris)
        if k not in self._cache: p = Part(); p._tint = int(tint); p.flat = flat; p.arris = arris; self._cache[k] = p; self._build(p, mat)
        return self._cache[k]

    def _build(self, p, mat):
        d = self.depth; rv = mat if self.reveal is None else self.reveal; sill = dict(self.sill) if self.sill else None; o_bottom = isinstance(self.shape, str) and self.shape != "circle"
        for l in MID:
            o = self.outline(l); x0, x1, z0, z1 = self.cell(l); es = 0.0 if l else getattr(p, "arris", 0.0); ft = es if self.foot_edge else 0.0; oq = o
            if es: oq = _inset(o, -es); oq[:2, 1] = -ft; x0 -= es; x1 += es; z0 -= ft; self._ring(p, o, oq, es, mat, ft > 0)
            if not self.flat_head:  # wall between the curved outline and the rectangular cut
                from shapely.geometry import Polygon, box
                g = box(x0, z0, x1, z1).difference(Polygon(oq))
                for q in getattr(g, "geoms", [g]):
                    if q.area < 1e-6: continue
                    r = [np.array(q.exterior.coords)[:-1]] + [np.array(i.coords)[:-1] for i in q.interiors]; r[0] = r[0] if q.exterior.is_ccw else r[0][::-1]; V = np.vstack(r); p.emit(np.c_[V[:, 0], np.zeros(len(V)), V[:, 1]], earcut2(r), np.broadcast_to([0, -1.0, 0], (len(V), 3)), V, mat, lod=(l,))
            if d > 1e-4: self._rim(p, o, d + (self.slack if l else 0), rv, (l,), (sill.get("mat") or rv) if sill and o_bottom else None, es, ft)
        a = self.w / 2
        if sill: h, out, e = sill.get("h", .1), sill.get("out", .05), sill.get("ext", .08); p.box(-a - e, a + e, -out, 0, -h, 0, sill.get("mat") or rv, skip="B", lod=MID if out >= .04 else FINE, fall=min(out / 5, h / 4))
        if self.surround:
            pr, m = self.surround[:2]; closed = len(self.surround) > 2 or self.shape == "circle"
            for l in MID: o = self.outline(l); path = o if closed else np.r_[o[1:], o[:1]]; p.surround(path, pr, m, closed=closed, lod=(l,))
        if self.lintel:
            q = {"h": .25, "ext": .1, "out": .012, "mat": mat, "splay": 0.0, **self.lintel}; z = self.h; e, s = q["ext"], q["splay"]
            if q.get("soldier"): p.soldier(-a - e, a + e, z, q["h"], q["mat"], splay=s, y=-max(q["out"], .004))
            else: p.plate([(-a - e, z), (a + e, z), (a + e + s, z + q["h"]), (-a - e - s, z + q["h"])], q["out"], q["mat"])
        if self.key:
            q = {"w": .16, "top": None, "h": .3, "out": .05, "mat": mat, "drop": .02, **self.key}; z = self.h - q["drop"]; t = q["top"] or q["w"] * 1.35; p.plate([(-q["w"] / 2, z), (q["w"] / 2, z), (t / 2, z + q["h"]), (-t / 2, z + q["h"])], q["out"] * 1.12, q["mat"])
        if self.hood: self._hood(p, {"kind": "flat", "h": .18, "out": .18, "ext": .18, "mat": mat, "lift": .15, **self.hood})
        if self.shutters:
            q = {"w": self.w / 2, "mat": "paint_black", "gap": .03, **self.shutters}
            for s in (-1, 1): xa = s * (a + q["gap"]); xb = xa + s * q["w"]; p.box(xa, xb, -.05, 0, 0, self.h, q["mat"], skip="B", lod=MID); p.frame(min(xa, xb), max(xa, xb), 0, self.h, .06, -.065, -.05, q["mat"], lod=FINE)
        self.fill(p, mat)
        if self.extra: self.extra(p)

    glazed = False
    slack = 0.0  # extra depth of the reveal at LOD1, where the glass stands in front of a frame-coloured sheet

    def _ring(self, p, o, q, r, mat, foot):
        """Eased edge: a narrow strip from outline q in the wall face to the outline o, r deep in the reveal."""
        n = len(o); d = unit(np.roll(o, -1, 0) - o); nv = np.c_[-d[:, 1], d[:, 0]]; pv = np.roll(nv, 1, 0); sm = (nv * pv).sum(1) > .87; av = unit(nv + pv); i = np.arange(0 if foot else 1, n); j = (i + 1) % n; k = len(i); up = np.array([0, -1.0, 0]); at = lambda g, y: np.c_[g[:, 0], np.full(k, y), g[:, 1]]
        A = np.where(sm[i][:, None], av[i], nv[i]); B = np.where(sm[j][:, None], av[j], nv[i]); V = np.stack([at(q[i], 0), at(q[j], 0), at(o[j], r), at(o[i], r)], 1).reshape(-1, 3); N = np.stack([np.tile(up, (k, 1)), np.tile(up, (k, 1)), at(B, 0), at(A, 0)], 1).reshape(-1, 3)
        p.emit(V, (np.array([[0, 1, 2], [0, 2, 3]])[None] + np.arange(k)[:, None, None] * 4).reshape(-1, 3), N, V[:, [0, 2]], mat, lod=FINE)

    def _rim(self, p, o, d, mat, lod, bottom=None, y0=0.0, foot=0.0):
        """Lining along the outline from the wall face (or y0 behind it) to depth d (negative: the sides of something that stands proud)."""
        n = len(o); dr = unit(np.roll(o, -1, 0) - o); turn = np.degrees(np.arccos(np.clip((np.roll(dr, 1, 0) * dr).sum(1), -1, 1))); st = [i for i in range(n) if turn[i] > 30] or [0]
        for a, b in zip(st, st[1:] + [st[0] + n]):
            y = foot if a == 0 else y0; q = o[np.arange(a, b + 1) % n]; nv = np.abs([dr[a][1], dr[a][0]]); uv = np.stack([q + nv * y, q + nv * d], 1); G = np.stack([np.c_[q[:, 0], np.full(len(q), y), q[:, 1]], np.c_[q[:, 0], np.full(len(q), d), q[:, 1]]], 1)
            p.grid(G, bottom if bottom is not None and a == 0 else mat, uv, lod=lod)

    def _hood(self, p, q):
        a, z = self.w / 2 + q["ext"], self.h + q["lift"]; pr = Prof.cornice(q["h"], q["out"])
        p.sweep([(-a, 0), (-a, -.001), (a, -.001), (a, 0)] if q["kind"] == "flat" else [(-a, -.001), (a, -.001)], pr, q["mat"], z=z, lod=MID, min_out=(0, .02, .3))
        if q["kind"] != "flat":
            t = z + q["h"]; r = q.get("rise", self.w * .22); n = 1 if q["kind"] == "tri" else 5; xs = np.linspace(-a, a, 2 * n + 1); zs = t + r * (1 - np.abs(xs) / a if q["kind"] == "tri" else np.sqrt(np.maximum(0, 1 - (xs / a) ** 2)) * .9)
            zs[[0, -1]] = t; p.poly([(-a, -.02, t)] + [(x, -.02, zz) for x, zz in zip(xs, zs)][::-1][:-1], q["mat"], lod=MID)
            p.sweep([(x, 0, zz) for x, zz in zip(xs, zs)], Prof.cornice(q["h"] * .6, q["out"]), q["mat"], lod=MID, cut=((1, 0, 0), (1, 0, 0)), min_out=(0, .02, .3))

    def fill(self, p, mat): pass

    # -- the cheap version for the middle (1) and far stage (2) of thrifty buildings (Building.thrift): the wall stays closed, the opening is a picture on it
    # The offsets from the wall are as large as the depth buffer of the game needs (about 2 cm at 200 m, 12 cm at 500 m).
    def painted(self, mat, tint=128, l=1) -> Part:
        """l: 1 middle stage, 2 far stage, 3 the only stage of a building without a middle one (drawn at level 2)."""
        k = ("painted", mat_id(mat), int(tint), l)
        if k not in self._cache: p = Part(); p._tint = int(tint); self._cache[k] = p; self._paint(p, mat, l)
        return self._cache[k]

    def _paint(self, p, mat, l):
        a = self.w / 2; y = {1: -.09 if isinstance(self, Door) else -.05, 2: -.14, 3: -.12}[l]; q = lambda x0, x1, z0, z1, m, yy=y: p.quad((x0, yy, z0), (x1, yy, z0), (x1, yy, z1), (x0, yy, z1), m, lod=(min(l, 2),))
        if l == 3: return self._paint_one(p, mat, q, a, y)
        if l == 1:
            if self.surround: w = float(self.surround[0].ab[:, 0].max()); q(-a - w, a + w, 0, self.h + w, self.surround[1], -.03)
            if self.sill: e = self.sill.get("ext", .08); q(-a - e, a + e, -self.sill.get("h", .1), 0, self.sill.get("mat") or self.reveal or mat)
            if self.lintel and self.lintel.get("mat", mat) != mat: e = self.lintel.get("ext", .1) + self.lintel.get("splay", 0) / 2; q(-a - e, a + e, self.h, self.h + self.lintel.get("h", .25), self.lintel["mat"])
            if self.hood: h = {"h": .18, "out": .18, "ext": .18, "mat": mat, "lift": .15, **self.hood}; z = self.h + h["lift"]; p.box(-a - h["ext"], a + h["ext"], -h["out"], 0, z, z + h["h"] * (1 if h.get("kind", "flat") == "flat" else 1.6), h["mat"], skip="BLR", lod=(1,))
        if self.shutters:
            w = self.shutters.get("w", a)
            if l == 2: q(-a - .03 - w, a + .03 + w, 0, self.h, self.shutters.get("mat", "paint_black"), -.07)  # one plate behind the glass
            else:
                for s in (-1, 1): q(*sorted((s * (a + .03), s * (a + .03 + w))), 0, self.h, self.shutters.get("mat", "paint_black"))
        self._paint_fill(p, l, y)

    def _paint_one(self, p, mat, q, a, y):
        """Two or three rectangles: shutters, a plate in the colour of what frames the glass, the glass."""
        z0, z1, e, plate = 0, self.h, 0, None
        if self.surround: e = float(self.surround[0].ab[:, 0].max()); z1 += e; plate = self.surround[1]
        else:
            for m, side in ((self.sill and (self.sill.get("mat") or self.reveal), 0), (self.lintel and self.lintel.get("mat"), 1)):
                if m and mat_id(m) != mat_id(mat):
                    plate = m; e = .04
                    if side: z1 = self.h + self.lintel.get("h", .25)
                    else: z0 = -self.sill.get("h", .1)
        if self.shutters: w = self.shutters.get("w", a); q(-a - .03 - w, a + .03 + w, 0, self.h, self.shutters.get("mat", "paint_black"), -.045)
        if plate is None and getattr(self, "mat", None) is not None and self.inset2() > .03: plate = self.mat
        if plate is not None: q(-a - e, a + e, z0, z1, plate, -.08)
        self._paint_fill(p, 2, y)

    def _paint_fill(self, p, l, y): pass


class Void(Opening):
    """An open passage or arcade arch: only the lined hole. People can walk through it unless passage=False."""
    def __init__(self, w, h, passage=True, **kw): super().__init__(w, h, **{"depth": .4, **kw}); self.passage = passage
    def cell(self, l): c = super().cell(min(l, 1)); return c
    def _build(self, p, mat):
        super()._build(p, mat); o = self.outline(1)
        if not self.flat_head:
            from shapely.geometry import Polygon, box
            x0, x1, z0, z1 = self.cell(2); g = box(x0, z0, x1, z1).difference(Polygon(o))
            for q in getattr(g, "geoms", [g]):
                if q.area > 1e-6: r = np.array(q.exterior.coords)[:-1]; r = r if q.exterior.is_ccw else r[::-1]; p.poly(np.c_[r[:, 0], np.zeros(len(r)), r[:, 1]], mat, lod=FAR)
        n = len(o)
        for i in range(n):
            a, b = o[i], o[(i + 1) % n]
            if i or self.shape == "circle": p.quad((a[0], 0, a[1]), (b[0], 0, b[1]), (b[0], self.depth, b[1]), (a[0], self.depth, a[1]), mat if self.reveal is None else self.reveal, lod=FAR)


class Panel(Opening):
    """A field of another stone, or a blind recess. depth > 0 recessed, 0 flush, < 0 standing proud.
    field: a second stone let into it, as (material, width, height) in the middle or (material, outline points); LOZENGE(w, h) gives a diamond outline."""
    eased = False; paintable = True
    def _paint_fill(self, p, l, y):
        o = self.outline(1)
        if l == 1 or self.w * self.h > .35: p.poly(np.c_[o[:, 0], np.full(len(o), y), o[:, 1]], self.pmat, lod=(l,))
        if self.field and l == 1: p.poly(np.c_[self.field[1][:, 0], np.full(len(self.field[1]), y - .04), self.field[1][:, 1]], self.field[0], lod=(1,))
    def span(self, z0, z1): return None
    def __init__(self, w, h, mat, depth=.02, *, field=None, **kw):
        self.pmat = mat; super().__init__(w, h, depth=max(depth, 0), **kw); self.d = depth; self.field = None
        if field: x, z = (field[1] / 2, field[2] / 2) if len(field) == 3 else (0, 0); self.field = field[0], np.array([(-x, h / 2 - z), (x, h / 2 - z), (x, h / 2 + z), (-x, h / 2 + z)]) if len(field) == 3 else np.asarray(field[1], float) + [0, h / 2]
    def cell(self, l):
        if l == 2: x0, x1, z0, z1 = self.bounds(); return None if self.w * self.h < .35 or not self.lod2 or not self.flat_head else (x0, x1, z0, z1)
        return super().cell(l)
    def fill(self, p, mat):
        for l in MID:
            o = self.outline(l); f = [np.c_[self.field[1][:, 0], np.full(len(self.field[1]), self.d), self.field[1][:, 1]]] if self.field else []; p.poly(np.c_[o[:, 0], np.full(len(o), self.d), o[:, 1]], self.pmat, holes=[f[0][::-1]] if f else (), lod=(l,))
            if f: p.poly(f[0], self.field[0], lod=(l,))
            if self.d < 0: self._rim(p, o, self.d, self.pmat, (l,))
        if self.cell(2) is not None: x0, x1, z0, z1 = self.bounds(); p.quad((x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1), self.pmat, lod=FAR)


def LOZENGE(w, h): """Diamond outline round the origin, for Panel(field=(mat, LOZENGE(.5, .9)))."""; return [(0, -h / 2), (w / 2, 0), (0, h / 2), (-w / 2, 0)]


class Niche(Opening):
    """Half-round niche with a quarter-sphere top (for statues), or a flat-backed recess with back='flat'."""
    eased = False
    def __init__(self, w, h, back="round", **kw): super().__init__(w, h, **{"depth": .0 if back == "round" else kw.pop("depth", .3), "shape": "round", **kw}); self.back = back
    def cell(self, l): return super().cell(l) if l < 2 else None
    def fill(self, p, mat):
        m = mat if self.reveal is None else self.reveal
        for l in MID:
            if self.back != "round": o = self.outline(l); p.poly(np.c_[o[:, 0], np.full(len(o), self.depth), o[:, 1]], m, lod=(l,)); continue
            n = self.segs[l]; t = np.linspace(np.pi, 0, n + 1); r = self.w / 2; x, y = np.cos(t) * r, np.sin(t) * r; k = max(2, n // 3); e = np.linspace(0, np.pi / 2, k + 1)
            rows = [np.c_[x, y, np.zeros(n + 1)]] + [np.c_[x * np.cos(q), y * np.cos(q), np.full(n + 1, self.spring + np.sin(q) * r)] for q in e]; p.grid(np.stack(rows, 1), m, lod=(l,)); p.poly(np.c_[x, y, np.zeros(n + 1)][::-1], m, lod=(l,))


class Window(Opening):
    """A glazed opening: an outer frame, optional mullions and transoms, and a filling for every light.

    light: filling of all lights, for example Sash(4, 3, 3), Fixed(2, 3), Casement(...). div_x, div_z: centre lines of mullions and transoms
    (metres from the middle / from the sill). lights: {(column, row): filling} for exceptions, rows counted from the bottom.
    fan: Fan(...) for a half-round head; its base is a transom at the springing line. frame: width of the outer frame, mullion: width of the divisions."""

    def __init__(self, w, h, light=None, *, div_x=(), div_z=(), lights=None, fan=None, frame=.06, mullion=.09, muntin=.022, mat=FRAME, glass="glass_window", frame_out=0.0, **kw):
        super().__init__(w, h, **kw); self.light = light or Fixed(); self.div_x, self.div_z, self.lights, self.fan, self.frame, self.mullion, self.muntin, self.mat, self.glass, self.frame_out = sorted(div_x), sorted(div_z), lights or {}, fan, frame, mullion, muntin, mat, glass, frame_out

    slack = .055; glazed = paintable = True
    def _far_mat(self): """What it looks like from afar: the blades of a louvre, or else glass (which is lit at night)."""; return getattr(self.light, "lmat", None) or self.glass

    def _paint_fill(self, p, l, y):
        a = self.w / 2; o = self.outline(1); f = self.frame
        if l == 2:
            if self.w * self.h < .5: return
            i = self.inset2() * .8; z1 = self.h - i - (0 if self.flat_head else self.rise * .22); p.quad((-a + i, y, i), (a - i, y, i), (a - i, y, z1), (-a + i, y, z1), self._far_mat(), lod=(2,)); return
        r = _inset(o, f * .3); r = r if self.foot else np.c_[r[:, 0], np.maximum(r[:, 1], 0)]; p.poly(np.c_[r[:, 0], np.full(len(r), y), r[:, 1]], self.mat, lod=(1,)); xs, zs = self._cells(); y -= .045  # a little narrower than built: the real frame lies in the shade of the reveal
        if self.fan and self.rise: self.fan.coarse(p, 0, self.spring, a - f, y, self)
        for i, (x0, x1) in enumerate(xs):
            for j, (z0, z1) in enumerate(zs):
                L = self.lights.get((i, j), self.light)
                if self.rise and not self.fan and j == len(zs) - 1:
                    from shapely.geometry import Polygon, box
                    q = Polygon(_inset(o, f * 1.3)).intersection(box(x0, z0, x1, self.h)); r = np.array(q.exterior.coords)[:-1]; p.pane(r if q.exterior.is_ccw else r[::-1], y, self.glass, lod=(1,)); continue
                if x1 - x0 > .02 and z1 - z0 > .02: L.coarse(p, x0, x1, z0, z1, y, self)
    foot = True  # the outer frame runs along the bottom too

    def _cells(self):
        a, f, m = self.w / 2 - self.frame, self.frame, self.mullion / 2; top = (self.spring - self.fan.stilt - (self.fan.bar or self.mullion) if self.fan else self.spring) if self.rise else self.h - f
        xs = []; lo = -a
        for x in self.div_x: xs.append((lo, x - m)); lo = x + m
        xs.append((lo, a)); zs = []; lo = f
        for z in self.div_z: zs.append((lo, z - m)); lo = z + m
        zs.append((lo, top)); return xs, zs

    def inset2(self):
        w, h = self.w, self.h; xs, zs = self._cells(); area = 2 * (w + h) * self.frame + len(self.div_x) * self.mullion * h + len(self.div_z) * self.mullion * w
        for i, (a, b) in enumerate(xs):
            for j, (c, d) in enumerate(zs): L = self.lights.get((i, j), self.light); area += L.bars(b - a, d - c, self) if isinstance(L, Light) else 0
        return min(area * .5 / (2 * (w + h)), .16 * min(w, h))

    def fill(self, p, mat):
        d, f, m = self.depth, self.frame, self.mullion; y = d - self.frame_out; yb = d + (.02 if f else 0); xs, zs = self._cells(); a = self.w / 2      # without a frame the light itself closes the reveal
        for l in MID:
            o = self.outline(l)
            if self.flat_head:
                if l == 0: p.frame(-a, a, 0, self.h, (f, f, f if self.foot else 0, f), y, yb + .06, self.mat, lod=(l,))
            elif l == 0:
                q = _inset(o, f)
                if not self.foot: q[:2, 1] = 0
                T = _ringstrip(o, q); V = np.vstack([o, q]); p.emit(np.c_[V[:, 0], np.full(len(V), y), V[:, 1]], T, np.broadcast_to([0, -1.0, 0], (len(V), 3)), V, self.mat, lod=(l,)); n = len(q); r = np.r_[q, q[:1]]
                p.grid(np.stack([np.c_[r[:, 0], np.full(n + 1, y), r[:, 1]], np.c_[r[:, 0], np.full(n + 1, yb + .06), r[:, 1]]], 1), self.mat, sharp_u=[k for k in range(1, n) if abs(_turn(q, k)) > 30], lod=(l,))
            else: p.poly(np.c_[o[:, 0], np.full(len(o), d + .055), o[:, 1]], self.mat, lod=(l,))
            if l == 1 and self.flat_head: p.quad((-a, d + .055, 0), (a, d + .055, 0), (a, d + .055, self.h), (-a, d + .055, self.h), self.mat, lod=(l,))
        for x in self.div_x: p.mbar(x, f, x, zs[-1][1] + (self.mullion / 2 if self.rise and not self.fan else 0), m, y + .001, yb + .06, self.mat)
        for z in self.div_z: p.mbar(-a + f, z, a - f, z, m, y + .002, yb + .06, self.mat)
        if self.fan and self.rise:
            bar = self.fan.bar or m; z = self.spring - self.fan.stilt - bar / 2; p.mbar(-a + f, z, a - f, z, bar, y + .0015, yb + .06, self.mat); self.fan.fine(p, 0, self.spring, a - f, yb, self); self.fan.coarse(p, 0, self.spring, a - f, d, self)
        for i, (x0, x1) in enumerate(xs):
            for j, (z0, z1) in enumerate(zs):
                L = self.lights.get((i, j), self.light)
                if self.rise and not self.fan and j == len(zs) - 1: self._arched_light(p, L, x0, x1, z0, yb); continue
                if x1 - x0 > .02 and z1 - z0 > .02: L.fine(p, x0, x1, z0, z1, yb, self); L.coarse(p, x0, x1, z0, z1, d, self)
        c = self.cell(2)
        if c: x0, x1, z0, z1 = c; p.quad((x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1), self.glass, lod=FAR)

    def _arched_light(self, p, L, x0, x1, z0, yb):
        """Rectangular bars running up into a curved head, cut off by the frame."""
        from shapely.geometry import LineString, Polygon, box
        reg = Polygon(_inset(self.outline(0), self.frame)).intersection(box(x0, z0, x1, self.h))
        if hasattr(L, "arched"): L.arched(p, reg, yb, self); return
        cols = L.cols if hasattr(L, "cols") and np.isscalar(L.cols) else 1; rows = (L.top + L.bottom) if isinstance(L, Sash) else (L.rows if hasattr(L, "rows") and np.isscalar(L.rows) else 1)
        ztop = reg.bounds[3]; X, Z = np.linspace(x0, x1, cols + 1), np.linspace(z0, ztop, rows + 1); m = self.muntin; yb2 = yb + .03
        for k, (a, b, c, d) in enumerate([(x, z0, x, ztop) for x in X[1:-1]] + [(x0, z, x1, z) for z in Z[1:-1]]):
            q = LineString([(a, b), (c, d)]).intersection(reg)
            for s in getattr(q, "geoms", [q]):
                if s.geom_type == "LineString" and s.length > .03: (a1, b1), (c1, d1) = s.coords[0], s.coords[-1]; p.mbar(a1, b1, c1, d1, (self.muntin * 1.9 if isinstance(L, Sash) and a != c and abs(b - Z[L.bottom]) < 1e-6 else m), yb + (.008 if a == c else .009), yb2, self.mat)
        for i in range(cols):
            for j in range(rows):
                q = box(X[i], Z[j], X[i + 1], Z[j + 1]).intersection(reg)
                if q.geom_type == "Polygon" and q.area > 1e-4: r = np.array(q.exterior.coords)[:-1]; p.pane(r if q.exterior.is_ccw else r[::-1], yb2, self.glass, k=i * 7.3 + j * 3.1)
        q = Polygon(_inset(self.outline(1), self.frame * 1.3)).intersection(box(x0, z0, x1, self.h)); r = np.array(q.exterior.coords)[:-1]; p.pane(r if q.exterior.is_ccw else r[::-1], self.depth, self.glass, lod=(1,))


def _turn(q, k): a = q[k] - q[k - 1]; b = q[(k + 1) % len(q)] - q[k]; return np.degrees(np.arctan2(a[0] * b[1] - a[1] * b[0], a @ b))


def _inset(o, w):
    """Outline moved inward by w, same number of points."""
    d = unit(np.roll(o, -1, 0) - o); n = np.c_[-d[:, 1], d[:, 0]]; n0 = np.roll(n, 1, 0); m = n + n0; return o + m * (w * 2 / (m * m).sum(1))[:, None]


def _ringstrip(o, q): n = len(o); i = np.arange(n); j = (i + 1) % n; return np.r_[np.c_[i, j, j + n], np.c_[i, j + n, i + n]]


class Door(Window):
    """A doorway. leaves: number of leaves; leaf: Leaf(...); transom: height of a glazed strip above the leaves, with `transom_cols` panes;
    side: width of glazed side lights. The kit records the door for the runtime (position, heading) unless mark=False.
    button: a push plate for wheelchair users beside it. reader: a card reader beside it (both find a free piece of wall by themselves). number: painted on the transom or leaf."""
    def __init__(self, w, h, *, leaves=2, leaf=None, transom=0.0, transom_cols=1, side=0.0, side_light=None, mat="wood_door", frame=.07, mullion=.07, step=0.0, mark=True, kind="door", button=False, reader=True, number=None, **kw):
        self.button, self.reader, self.number, self.transom = button, reader, number, transom
        leaf = leaf or Leaf(); x = [w / 2 - frame - side] if side else []; dz = [h - frame - transom] if transom else []; Lx = w / 2 - frame - (side + mullion / 2 if side else 0); self.lx, self.leaves, self.leaf, self.mark, self.kind = Lx, leaves, leaf, mark, kind
        super().__init__(w, h, Fixed(1, 1, .04), div_x=[-x[0], x[0]] if side else [], div_z=dz, frame=frame, mullion=mullion, mat=mat, **{"depth": .25, **kw}); mid = 1 if side else 0; self.lights[(mid, 0)] = _Leaves(leaves, leaf)
        if transom: self.lights[(mid, 1)] = Fixed(transom_cols, 1, .035, muntin=.05)
        if side: self.lights[(0, 0)] = self.lights[(2, 0)] = side_light or Fixed(1, 3, .04)
    foot = foot_edge = False
    def _far_mat(self): return self.glass if "g" in self.leaf.fields and self.leaf.fields.count("g") * 2 >= len(self.leaf.fields) else self.mat
    def _cells(self): xs, zs = super()._cells(); zs[0] = (0.0, zs[0][1]); return xs, zs
    def fill(self, p, mat):
        super().fill(p, mat); a = self.w / 2 - self.frame * .5; p.box(-a, a, self.depth - .03, self.depth + .09, 0, .014, "bronze_dark", skip="BD", lod=FINE)  # threshold
        if self.number: p.letters(str(self.number), .1 if self.transom < .3 else .14, "paint_white", z=(self.h - self.frame - self.transom / 2 - .07) if self.transom else 1.55, y=self.depth + .012, font="DejaVu Sans")
        if self.mark: p.mark(self.kind, 0, 0, 0, w=round(self.w, 2), button=self.button, reader=self.reader, glass="g" in self.leaf.fields, h=self.h)


class _Leaves(Light):
    def __init__(self, n, leaf): self.n, self.leaf = n, leaf
    def bars(self, w, h, c): return w * h * .45
    def _each(self, x0, x1):
        X = np.linspace(x0, x1, self.n + 1)
        for k, (a, b) in enumerate(zip(X[:-1], X[1:])): L = Leaf.__new__(Leaf); L.__dict__.update(self.leaf.__dict__); L.hand = self.leaf.hand if self.n == 1 else ("right" if k % 2 == 0 else "left"); yield L, a + .003, b - .003
    def fine(self, p, x0, x1, z0, z1, y, c):
        for L, a, b in self._each(x0, x1): L.fine(p, a, b, z0 + .01, z1, y, c)
    def coarse(self, p, x0, x1, z0, z1, y, c):
        for L, a, b in self._each(x0, x1): L.coarse(p, a, b, z0, z1, y, c)


class Curtain(Opening):
    """Curtain wall or shopfront. cols, rows: numbers, or lists that say where the cuts lie, as rising fractions of the whole ([.3, .54, .84]: four rows); cap: (width, how far it stands out) of the mullions; hcap: the same for
    the transoms; spandrel: {row numbers from the bottom} closed with `spandrel_mat`; doors: {column: Leaf} in the bottom row."""
    eased = False; paintable = True
    def _paint_fill(self, p, l, y):
        a = self.w / 2; X, Z = _cuts(-a, a, self.cols), _cuts(0, self.h, self.rows); m = [self.smat if j in self.spandrel else self.glass for j in range(len(Z) - 1)]; j = 0
        while j < len(m):
            k = j
            while k + 1 < len(m) and m[k + 1] == m[j]: k += 1
            p.quad((-a, y, Z[j]), (a, y, Z[j]), (a, y, Z[k + 1]), (-a, y, Z[k + 1]), m[j], lod=(l,)); j = k + 1
        if l == 1:
            for x in X: x = np.clip(x, -a + self.cap[0] / 2, a - self.cap[0] / 2); p.quad((x - self.cap[0] / 2, y - .045, 0), (x + self.cap[0] / 2, y - .045, 0), (x + self.cap[0] / 2, y - .045, self.h), (x - self.cap[0] / 2, y - .045, self.h), self.mat, lod=(1,))
            for z in Z: z = np.clip(z, self.hcap[0] / 2, self.h - self.hcap[0] / 2); p.quad((-a, y - .055, z - self.hcap[0] / 2), (a, y - .055, z - self.hcap[0] / 2), (a, y - .055, z + self.hcap[0] / 2), (-a, y - .055, z + self.hcap[0] / 2), self.mat, lod=(1,))
    def __init__(self, w, h, cols=4, rows=3, *, cap=(.06, .10), hcap=None, mat="aluminium", glass="glass_curtain", spandrel=(), spandrel_mat="glass_dark", doors=None, edge=True, depth=.05, **kw):
        super().__init__(w, h, depth=depth, **kw); self.cols, self.rows, self.cap, self.hcap, self.mat, self.glass, self.spandrel, self.smat, self.doors, self.edge = cols, rows, cap, hcap or cap, mat, glass, set(spandrel), spandrel_mat, doors or {}, edge; self.muntin = .03
    def fill(self, p, mat):
        a = self.w / 2; X, Z = _cuts(-a, a, self.cols), _cuts(0, self.h, self.rows); d = self.depth
        for j in range(len(Z) - 1):
            sp = j in self.spandrel; g = self.smat if sp else self.glass; nd = [i for i in range(len(X) - 1) if not (j == 0 and i in self.doors)]
            if len(nd) == len(X) - 1: p.panes(X, Z[j:j + 2], d, g, lod=FINE, under=False)
            else:
                for i in range(len(X) - 1):
                    if i in nd: p.panes(X[i:i + 2], Z[j:j + 2], d, g, lod=FINE, under=False)
                    else: self.doors[i].fine(p, X[i] + self.cap[0] / 2, X[i + 1] - self.cap[0] / 2, Z[j], Z[j + 1] - self.hcap[0] / 2, d, self); p.mark("door", (X[i] + X[i + 1]) / 2, 0, Z[j])
            for l, y in ((1, d), (2, 0)): p.quad((-a, y, Z[j]), (a, y, Z[j]), (a, y, Z[j + 1]), (-a, y, Z[j + 1]), g, lod=(l,))
        w, o = self.cap; wh, oh = self.hcap; r = range(0 if self.edge else 1, len(X) - (0 if self.edge else 1)); s = range(0 if self.edge else 1, len(Z) - (0 if self.edge else 1))
        for i in r: x = np.clip(X[i], -a + w / 2, a - w / 2); p.box(x - w / 2, x + w / 2, d - o, d, 0, self.h, self.mat, skip="BTD" if o <= d else "B", lod=MID)
        for j in s: z = np.clip(Z[j], wh / 2, self.h - wh / 2); p.box(-a, a, d - oh * .98, d, z - wh / 2, z + wh / 2, self.mat, skip="BLR", lod=MID)
