"""Shared by the five buildings on the west and south side of the Quad (Carlos Hall, Bowden, Administration, White Hall, Anthropology).
Starts with _, so build_all.py leaves it out.

b.flat_far = True: the far stage (more than 200 m away) has closed walls, windows are pictures 14 cm in front of them: two triangles each instead of eight to twelve."""
import numpy as np
from kit.mesh import _LABEL, FINE
from kit.walls import Facade

_build, _recess = Facade.build, Facade.recess


def build(self, l):
    b = self.b
    if l != 2 or self.skip or not getattr(b, "flat_far", False): return _build(self, l)
    sunk = getattr(self.run, "sunk", None); _LABEL.append(f"far stage of '{self.run.name.split('-')[0]}'"); S = []
    if sunk is None:
        b.thrift = True
        try: S = list(self.surface(2))
        finally: b.thrift = False
    with self.on(y=-(sunk or 0.0)) as p:
        for P, T, mat, tint in S:
            p.emit(np.c_[P[:, 0], np.zeros(len(P)), P[:, 1]], T, np.broadcast_to([0, -1.0, 0], (len(P), 3)), (P + self.uv0) * self.uvk, mat, tint, lod=(2,))
            if self.run.thick and self.run.inner: p.emit(np.c_[P[:, 0], np.full(len(P), self.run.thick), P[:, 1]], T[:, ::-1], np.broadcast_to([0, 1.0, 0], (len(P), 3)), P * [-1, 1], self.run.inner, tint, lod=(2,))
        for o in self.ops:
            q = o["op"]; m, t = self._mat_at(o["v"] + .5 * q.h, 2); t = 128 if t is None else t; kw = dict(mirror=o["mirror"], room=o["room"], use=o["use"], floor=o["floor"], tint=o["tint"], lod=(2,), col=False, marks=False)
            if not q.paintable: p.put(q.part(m, t, flat=True), o["u"], 0, o["v"], **kw)
            elif q.lod2: p.put(q.painted(m, t, 2), o["u"], 0, o["v"], **kw)
    _LABEL.pop()


def recess(self, op, u, v, **kw):
    """A shallow or blind recess is closed in the far stage; what is set into it is painted on the outer wall."""
    f = _recess(self, op, u, v, **kw)
    if getattr(self.b, "flat_far", False) and not op.passage: op.paintable = True; f.run.sunk = op.depth
    return f


Facade.build, Facade.recess = build, recess


def bond(f, x, y, z, lo, hi, holes=(), *, a=.9144, h=.4572, w=.010, mat="paint_grey", tint=None, u0=0.0, u1=None):
    """Joints of slabs a x h metres in half bond on a smooth wall, from height lo to hi: an upright and a level joint run through the point x, y, z. holes: (u0, u1, z0, z1) stay free."""
    s = f.u_of(x, y); u1 = f.L if u1 is None else u1
    def free(p0, p1, q, level):
        r = [(p0, p1)]
        for ua, ub, za, zb in holes:
            c0, c1, d0, d1 = (ua, ub, za, zb) if level else (za, zb, ua, ub)
            if d0 < q < d1: r = [t for g0, g1 in r for t in ((g0, min(g1, c0)), (max(g0, c1), g1)) if t[1] - t[0] > .01]
        return r
    with f.on() as p:
        for k in range(int(np.ceil((lo + .03 - z) / h)), int(np.floor((hi - .03 - z) / h)) + 1):
            c = z + k * h
            for p0, p1 in free(u0, u1, c, True): p.quad((p0, -.0035, c - w / 2), (p1, -.0035, c - w / 2), (p1, -.0035, c + w / 2), (p0, -.0035, c + w / 2), mat, lod=FINE, tint=tint)
        for k in range(int(np.floor((lo - z) / h)), int(np.ceil((hi - z) / h))):
            q0 = s + (k % 2) * a / 2; za, zb = max(lo, z + k * h), min(hi, z + (k + 1) * h)
            for n in range(int(np.ceil((u0 + .05 - q0) / a)), int(np.floor((u1 - .05 - q0) / a)) + 1):
                c = q0 + n * a
                for p0, p1 in free(za, zb, c, False): p.quad((c - w / 2, -.0035, p0), (c + w / 2, -.0035, p0), (c + w / 2, -.0035, p1), (c - w / 2, -.0035, p1), mat, lod=FINE, tint=tint)
