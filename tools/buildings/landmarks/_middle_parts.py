"""Windows, curtain walls and garden walls that are simpler in the middle distance (from some 50 m on, which is how one sees a house from the air). The triangles they save there pay for the machines on the roofs.
Used by the Health Sciences Research Buildings, Winship and The Ridge."""
import copy, functools
import numpy as np
from kit import *


class _Flat:
    """Stands in for the part a curtain wall is drawn into: its bars lose their sides"""
    def __init__(self, p): self.p = p
    def __getattr__(self, name): return getattr(self.p, name)
    def box(self, x0, x1, y0, y1, z0, z1, mat, **kw): self.p.quad((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), mat, lod=FINE)


class _Bare:
    """Stands in for the part a window is drawn into: no frame behind the panes, no bars"""
    def __init__(self, p, mat): self.p, self.mat = p, mat
    def __getattr__(self, name): return getattr(self.p, name)
    def mbar(self, *a, **kw): pass
    def quad(self, a, b, c, d, mat, *rest, lod=ALL, **kw): lod == (1,) and mat == self.mat or self.p.quad(a, b, c, d, mat, *rest, lod=lod, **kw)


class _Sill:
    """Stands in for the part a window is built in: the sill is a whole bar near by only, farther off its front and its top"""
    def __init__(self, p): self.p = p
    def __getattr__(self, name): return getattr(self.p, name)
    def box(self, x0, x1, y0, y1, z0, z1, mat, skip="", lod=ALL, **kw):
        if lod != MID: return self.p.box(x0, x1, y0, y1, z0, z1, mat, skip=skip, lod=lod, **kw)
        self.p.box(x0, x1, y0, y1, z0, z1, mat, skip=skip, lod=FINE, **kw); t = kw.get("tint")
        self.p.quad((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), mat, tint=t, lod=(1,)); self.p.quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), mat, tint=t, lod=(1,))


class Plain(Window):
    """A window that is simpler in the middle distance: there one sees panes that fill their reveal and a few flat strips instead of its bars"""
    def _build(self, p, mat): super()._build(_Sill(p), mat)

    def fill(self, p, mat):
        with p.at(lod=(0, 2)): self.near.fill(p, mat)
        with p.at(lod=(1,)):
            super().fill(_Bare(p, self.mat), mat); a, y = self.w / 2, self.depth - .02
            for z in self.strips[0]: p.quad((-a, y, z - .035), (a, y, z - .035), (a, y, z + .035), (-a, y, z + .035), self.mat)
            for x in self.strips[1]: p.quad((x - .035, y, 0), (x + .035, y, 0), (x + .035, y, self.h), (x - .035, y, self.h), self.mat)

    def _paint_fill(self, p, l, y):
        if l == 2: return self.near._paint_fill(p, l, y)
        a = self.w / 2; p.quad((-a, y, 0), (a, y, 0), (a, y, self.h), (-a, y, self.h), self.glass, lod=(1,)); y -= .02
        for z in self.strips[0]: p.quad((-a, y, z - .035), (a, y, z - .035), (a, y, z + .035), (-a, y, z + .035), self.mat, lod=(1,))
        for x in self.strips[1]: p.quad((x - .035, y, 0), (x + .035, y, 0), (x + .035, y, self.h), (x - .035, y, self.h), self.mat, lod=(1,))
        for z0, z1, m in self.closed: p.quad((-a, y, z0), (a, y, z0), (a, y, z1), (-a, y, z1), m, lod=(1,))


@functools.lru_cache(None)
def plain(op, across=(), upright=(), fields=False):
    """The Window op, simpler in the middle distance. across, upright: which of its cross-bars and mullions stay there, as strips; fields: the closed fields among its lights stay"""
    o = copy.copy(op); o.__class__ = Plain; o._cache = {}; o.near = op; o.strips = [op.div_z[k] for k in across], [op.div_x[k] for k in upright]; o.frame = o.mullion = 0
    zs = op._cells()[1]; o.closed = [(zs[j][0], zs[j][1], L.pmat or op.mat) for (i, j), L in op.lights.items() if isinstance(L, Solid)] if fields else ()
    if not fields: o.div_x = o.div_z = []; o.lights = {}
    return o


class Dim(Curtain):
    """A curtain wall without bars in the middle distance, where they would be thinner than a point of the picture; closed fields stay"""
    def _paint_fill(self, p, l, y):
        cap, self.cols, self.rows = (self.cols, self.rows), 1, self.rows if self.spandrel else 1; bars = p
        class Panes:
            def quad(s, a, c, d, e, m, **kw): m == self.mat or bars.quad(a, c, d, e, m, **kw)
        super()._paint_fill(Panes(), l, y); self.cols, self.rows = cap


class Calm(Dim):
    """The same behind balconies, blades or fins, high above the ground: near by its bars are flat"""
    def fill(self, p, mat): super().fill(_Flat(p), mat)


def flat_caps(b):
    """From now on the garden walls of b lose their coping from afar: two faces and a flat top along a path with fewer corners"""
    from shapely.geometry import LineString
    from _hsrb_parts import off
    wall = b.garden_wall
    def draw(path, top, mat="granite_ashlar", *, thick=.4, base=None, coping_mat=None, **kw):
        if base is None: return wall(path, top, mat, thick=thick, base=base, coping_mat=coping_mat, **kw)
        with b.at(lod=MID): wall(path, top, mat, thick=thick, base=base, coping_mat=coping_mat, **kw)
        P = np.asarray([p[:2] for p in path], float); T = np.broadcast_to(np.asarray(top, float), len(P)); q = np.array(LineString(P).simplify(.4).coords); z = np.array([T[np.hypot(*(P - e).T).argmin()] for e in q]); O, I = off(q, thick / 2), off(q, -thick / 2)
        for i in range(len(q) - 1):
            for A, s in ((O, 1), (I, -1)): e = [(*A[i], base), (*A[i + 1], base), (*A[i + 1], z[i + 1]), (*A[i], z[i])]; b.poly(e[::s], mat, lod=FAR)
            b.poly([(*O[i], z[i]), (*O[i + 1], z[i + 1]), (*I[i + 1], z[i + 1]), (*I[i], z[i])], coping_mat or mat, lod=FAR)
    b.garden_wall = draw
