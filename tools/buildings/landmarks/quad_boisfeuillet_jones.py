"""Boisfeuillet Jones Center, 200 Dowman Drive (late 1980s). Emory no. 1130, OSM way/41169867.

Frame: x runs to the right (north-west) along the Dowman Drive front, y into the building (south-west), z = elevation - 280 m. Roof, eaves and terrace from the 2018 lidar; the front from
one photograph solved together with the lidar roof (poses/boisfeuillet-jones*.json): 1 to 3 cm near the middle, 5 cm at the ends. The front is symmetrical about x = 25.42. Of the garden
side and the two ends there is no photograph: positions of the windows and the balcony there come from the aerial of 2025, the lidar and two photographs taken inside; the rest is a guess."""
import os, re, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")); sys.path.insert(0, os.path.join(ROOT, "tools", "buildings"))
import zlib
from contextlib import contextmanager
import numpy as np
import shapely
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient
from kit import *
from kit import mesh
from kit.mesh import prism_mesh

ST, VEIN, TAB, TAN, BASE, JO = "stucco_bright", "marble_vein", "marble_plain", "stucco_ochre", "stucco_brown", "paint_umber"
FR, SOF, RAF, GUT, PIPE, RAIL, CAPS, SILLS = "paint_white", "paint_black", "bronze_dark", "paint_umber", "paint_umber", "paint_black", "concrete_smooth", "cast_stone"
BROWN = 128                                               # tint of the tan plaster at the foot of the terrace and of the garden side
A = 25.42                                                 # axis
X0, X1, PL, PR = 1.58, 49.19, 18.80, 32.04                # wall faces: ends, pavilions
YF, YP, YR, YQ = 5.278, 3.178, 24.17, 25.42               # front, front pavilion, rear, rear pavilion
SOFFIT, RL, CZ, TE, G = 7.765, 7.71, 7.515, -.71, -4.72   # boards of the eaves, underside of the rafter blocks, foot of the crown moulding, terrace, ground floor
BAYS = [7.543 + 2.818 * k for k in range(6)]              # window axes of the wings, from A
RIDGE, FLAT, WELL = 11.82, 11.55, 7.54                    # top of the tiles, the flat strip behind them, floor of the well


# ================================================================ streaked marble, block by block
SHEET = 1.35                                              # metres that the picture of the dark marble covers in `marble_vein`, which the shader lays exactly by our coordinates


def _slopes(n=384):
    """Structure tensor of that picture (n, n, 3), smoothed to one centimetre: where its streaks run, and how straight."""
    sys.path.insert(0, os.path.join(ROOT, "tools", "buildings", "textures")); import marble
    from scipy.ndimage import gaussian_filter as G
    g = G(marble.sheet("dark", n, dict(marble.KINDS)["dark"])[0].mean(2), 2.2, mode="wrap"); y, x = np.gradient(np.pad(g, 1, mode="wrap")); x, y = x[1:-1, 1:-1], y[1:-1, 1:-1]; return np.stack([x * x, x * y, y * y], -1)


class Jones(Building):
    """Every face of a marble block is a piece of its own of the streaked marble, turned so that its veins run at the angle given with `veins` (degrees from the horizontal, rising to the right)."""
    _angle, _mild, _J = None, False, None

    @contextmanager
    def veins(self, angle):
        old, self._angle = self._angle, angle
        try: yield self
        finally: self._angle = old

    @contextmanager
    def mild(self, on=True):
        """Blocks cut from the calmer, cloudy stone: portal, lintels, frames of the panels."""
        old, self._mild = self._mild, on
        try: yield self
        finally: self._mild = old

    def _fit(self, q, key):
        """Texture coordinates for the points q of one flat face: the best of 240 pieces of the sheet, seen for direction and straightness of the streaks."""
        if Jones._J is None: Jones._J = _slopes()
        J, n, rng = Jones._J, 384, np.random.default_rng(key); c, d = (q.min(0) + q.max(0)) / 2, np.ptp(q, 0); su, sv = (.72, 1.40) if self._mild else (.60, 1.50)
        want = (self._angle + rng.uniform(-5, 5)) if self._angle is not None else rng.uniform(15, 50) * rng.choice([-1, 1])
        a = np.radians(11.3 - want + rng.normal(0, 14, 240)) + np.pi * rng.integers(0, 2, 240); k, s = np.cos(a), np.sin(a); A = np.stack([np.stack([k * su, -s * su], -1), np.stack([-s * sv, -k * sv], -1)], 1) / SHEET  # from (u, v) to the picture, whose second axis points down
        t0 = rng.uniform(0, 1, (240, 2)); g = np.stack(np.meshgrid(np.linspace(-.45, .45, 9) * d[0], np.linspace(-.45, .45, 11) * d[1]), -1).reshape(-1, 2); i = (((np.einsum("nab,kb->nka", A, g) + t0[:, None]) % 1) * n).astype(int) % n
        m = J[i[..., 1], i[..., 0]].mean(1); T = np.einsum("nba,nbc,ncd->nad", A, np.stack([m[:, :2], m[:, 1:]], 1), A); w = T[:, 0, 0] + T[:, 1, 1]; straight = np.hypot(T[:, 0, 0] - T[:, 1, 1], 2 * T[:, 0, 1]) / w
        off = (np.degrees(np.arctan2(2 * T[:, 0, 1], T[:, 0, 0] - T[:, 1, 1]) / 2) + 90 - want + 90) % 180 - 90; b = int(np.argmin((off / 14) ** 2 + 1.5 * np.abs(straight - .55) + .4 * w / w.mean() if self._mild else (off / 8) ** 2 + 2.5 * (1 - straight))); r = (q - c) @ A[b].T + t0[b]
        return np.c_[r[:, 0], 12 - r[:, 1]] * SHEET, int(128 + rng.uniform(-1, 1) * (7 if self._mild else 11))

    @contextmanager
    def far_only(self):
        """What is drawn here with lod=FAR belongs to the far stage alone (thrifty buildings repeat it in the middle one)."""
        keep, self.geo[2] = self.geo[2], self.exact[2]
        try: yield self
        finally: self.geo[2] = keep

    def emit(self, P, I, N, UV, mat, tint=None, seed=None, lod=ALL, uv_done=False):
        m = mat if np.ndim(mat) else [mesh.mat_id(mat)]
        if 0 not in lod and all(q == mesh.MAT[VEIN] for q in m): mat = m = "marble_banded"      # the coarser stages keep no coordinates: there the shader cuts its own blocks
        elif not uv_done and len(P) > 2 and all(q == mesh.MAT[VEIN] for q in m):
            P = np.asarray(P, float); N = np.broadcast_to(np.asarray(N, float), P.shape); I = np.asarray(I).reshape(-1, 3); n = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); ax = np.argmax(np.abs(n) * (1, 1.02, 1.01), 1); out, off = [], 0
            for g, uv in ((0, (1, 2)), (1, (0, 2)), (2, (0, 1))):
                J = I[ax == g]
                if not len(J): continue
                v, k = np.unique(J, return_inverse=True); w = self._M[:, :3] @ ((P[v].min(0) + P[v].max(0)) / 2) + self._M[:, 3]; key = zlib.crc32(np.round(w * 5).astype(int).tobytes() + bytes([g])); T, tone = self._fit(P[v][:, uv], key); out.append((P[v], k.reshape(-1, 3) + off, N[v], T, np.full(len(v), tone, np.uint8))); off += len(v)
            P, I, N, UV, tone = (np.concatenate(q) for q in zip(*out)); uv_done = True; mat = VEIN; tint = tone if tint is None else tint
        own = mesh.WHERE is not None and not mesh._LABEL
        if own:                                           # --where should name the line of this script, not this one
            f = sys._getframe(1)
            while f.f_back and "kit" in f.f_code.co_filename.replace("\\", "/").split("/")[-2]: f = f.f_back
            mesh._LABEL.append(f"line {f.f_lineno} ({f.f_code.co_name})")
        try: super().emit(P, I, N, UV, mat, tint, seed, lod, uv_done)
        finally: mesh._LABEL.pop() if own else None


def rect(x0, x1, z0, z1): return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
def sheet(p, x0, x1, z0, z1, y, mat, lod=ALL, tint=None): p.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), mat, lod=lod, tint=tint)
def flip(ring, s=-1): return [(s * x, z) for x, z in ring][::-1] if s < 0 else ring


def flush(p, rings, out=.010, far=.036):
    """Marble let into the plaster: slabs with thin dark joints between and around them."""
    for r in rings:
        r = np.asarray(r, float); q, e = offset_ring(r, -.0035), offset_ring(r, .0035); p.poly(np.c_[q[:, 0], np.full(len(q), -out), q[:, 1]], VEIN, lod=FINE); p.poly(np.c_[e[:, 0], np.full(len(e), -out + .006), e[:, 1]], JO, lod=FINE)
        if far: p.poly(np.c_[r[:, 0], np.full(len(r), -far), r[:, 1]], VEIN, lod=(1,))


def raised(p, rings, d, far=True):
    """Marble that stands d proud, with eased edges and open joints."""
    for r in rings:
        r = np.asarray(r, float); p.plate(offset_ring(r, -.002), d, VEIN, lod=FINE)
        if far: p.poly(np.c_[r[:, 0], np.full(len(r), -max(d, .036)), r[:, 1]], VEIN, lod=(1,))


def block(p, x0, x1, y0, z0, z1, y1=.05, skip="B", lod=MID, mat=VEIN): p.box(min(x0, x1), max(x0, x1), y0, y1, z0, z1, mat, skip=skip, lod=lod)


def course(f, z0, z1, cuts, angle=None, out=.010):
    """A level band of flush stones on side f, cut at the places `cuts` (metres along the wall)."""
    with f.on() as p, f.b.veins(angle): flush(p, [rect(a, c, z0, z1) for a, c in zip(cuts, cuts[1:]) if c - a > .05], out, far=0)
    picture(f, cuts[0], cuts[-1], z0, z1)


def picture(f, x0, x1, z0, z1, mat=VEIN, y=(-.03, -.12)):
    """Flat rectangle on side f for the middle and the far stage."""
    with f.on() as p:
        with f.b.middle_only(): sheet(p, x0, x1, z0, z1, y[0], mat, (1,))
        with f.b.far_only(): sheet(p, x0, x1, z0, z1, y[1], mat, FAR)


# ================================================================ openings
UP = Window(1.165, 2.094, Fixed(2, 2, .012, .05), frame=.04, depth=.20, mat=FR, sill=dict(h=.10, out=.025, ext=.02, mat=SILLS), use="office")
MID_ = Window(1.165, 2.516, Fixed(2, [.597], .012, .05), frame=.04, depth=.20, mat=FR, sill=dict(h=.10, out=.025, ext=.02, mat=SILLS), use="office")
LOW = Window(1.165, 2.05, Fixed(2, 2, .012, .05), frame=.04, depth=.20, mat=FR, sill=dict(h=.10, out=.025, ext=.02, mat=SILLS), use="office")
PAV = Window(1.42, 2.253, Fixed(2, 2, .012, .055), frame=.05, depth=.22, mat=FR, use="lobby")
EYE = Window(.98, .98, Fixed(1, 1, 0), shape="circle", frame=.055, depth=.09, mat=FR, use="lobby", segs=(24, 12, 6))
GLASS_LEAF = Leaf("gg", (.61,), stile=.115, kick=.36, handle="pull", hmat="aluminium", plate=False, closer=False)


# ================================================================ front
def portal(b, f):
    m = A - PL; bot = -.76
    n = f.recess(Void(3.078, 5.167 - bot, depth=.038, reveal=JO, passage=False, lod2=False), m, bot, mat=JO); k = n.L / 2
    q = n.recess(Void(2.454, 1.227 + 2.49 - bot, shape="round", depth=.313, reveal=VEIN, passage=False, segs=(24, 12, 6), lod2=False), k, bot, mat=JO); c = q.L / 2
    q.put(Door(2.138, 2.204, leaves=2, leaf=GLASS_LEAF, frame=.05, depth=.05, mat=FR, use="lobby", reader=False, lod2=False), c, -.70)
    q.put(Window(2.054, .44, Fixed(1, 1, 0), div_x=(0,), mullion=.12, frame=.045, depth=.05, mat=FR, use="lobby", lod2=False), c, 1.72)
    q.put(Window(2.36, 1.21, Fixed(1, 1, 0), shape="round", frame=.02, depth=.05, mat=RAF, use="lobby", segs=(24, 12, 6), lod2=False), c, 2.46)
    with q.on(c) as p:
        with b.veins(-62): raised(p, [rect(*sorted((s * 1.069, s * 1.235)), a, d) for s in (-1, 1) for a, d in ((-.74, .655), (.655, 1.504))], .02)
        with b.veins(-50): raised(p, [rect(*sorted((s * 1.027, s * 1.235)), 1.72, 2.16) for s in (-1, 1)], .02)
        with b.veins(28): raised(p, [rect(a, d, z0, z1) for z0, z1 in ((1.504, 1.72), (2.16, 2.40)) for a, d in ((-1.235, 0), (0, 1.235))], .03)
        with b.veins(15): raised(p, [rect(a, d, 2.40, 2.49) for a, d in ((-1.235, 0), (0, 1.235))], .055)
        p.letters("200", .165, "paint_white", x=0, z=2.64, y=.09, font="DejaVu Sans", weight="bold", width=.27)
        for t, z in (("Boisfeuillet Jones", .79), ("Center", .71)): p.letters(t, .045, "paint_white", x=.53, z=z, y=.055, font="DejaVu Sans", width=.44 if z > .75 else .18)
    # jamb stones and voussoirs of the recess, the stepped keystone, the tablet in its frame
    key = [(-.218, 3.69), (.218, 3.69), (.282, 4.121), (.15, 4.121), (.15, 4.234), (-.15, 4.234), (-.15, 4.121), (-.282, 4.121)]; arch = shapely.Point(0, 2.49).buffer(1.227, 64)
    fan = shapely.unary_union([box(-1.539, 2.445, 1.539, 4.11), box(-.54, 4.0, .54, 4.234)] + [box(*sorted((t * 1.005, t * 1.539))[:1], 4.0, max(t * 1.005, t * 1.539), 4.30) for t in (-1, 1)]) - arch - box(-1.227, 2.4, 1.227, 2.49) - Polygon(key); ang = [0, 12, 30, 48, 63, 78, 90]
    with n.on(k) as p:
        Z = [-.74, -.236, .21, .655, 1.10, 1.545, 1.99, 2.445]
        for s in (-1, 1):
            with b.veins(-s * 58), b.mild(False): flush(p, [rect(*sorted((s * 1.227, s * 1.539)), a, d) for a, d in zip(Z, Z[1:])], .012)
            for i, (a, d) in enumerate(zip(ang, ang[1:])):
                ray = lambda t: (s * 6 * np.cos(np.radians(t)), 2.49 + 6 * np.sin(np.radians(t))); w = Polygon([(0, 2.49), ray(a), ray(d)] if a else [(0, 2.40), (s * 6, 2.40), ray(d), (0, 2.49)]); g = fan & w.buffer(0)
                for o in getattr(g, "geoms", [g]):
                    if o.geom_type == "Polygon" and o.area > .01:
                        with b.veins(s * [20, 25, 45, 62, 65, 70][i]): flush(p, [np.array(orient(o).exterior.coords)[:-1]], .012)
            with b.veins(-52): flush(p, [rect(*sorted((s * 1.005, s * 1.539)), 4.30, 5.19)], .012)
            with b.veins(s * 60): raised(p, [rect(*sorted((s * .912, s * 1.005)), 4.234, 5.09)], .016, far=False)
            with b.veins(s * 15): raised(p, [rect(*sorted((s * .54, s * 1.005)), 4.11, 4.234)], .016, far=False)
        with b.veins(80): raised(p, [key], .022)
        with b.veins(12): raised(p, [rect(-1.005, 0, 5.09, 5.19), rect(0, 1.005, 5.09, 5.19), rect(-1.005, 1.005, 4.981, 5.09), rect(-.66, .66, 4.234, 4.33)], .016, far=False)
        p.poly([(x, -.012, z) for x, z in ((-.912, 4.234), (-.66, 4.234), (-.66, 4.33), (.66, 4.33), (.66, 4.234), (.912, 4.234), (.912, 4.981), (-.912, 4.981))], TAB, lod=FINE); sheet(p, -.912, .912, 4.237, 4.981, -.03, TAB, (1,))
        p.letters("BOISFEUILLET JONES", .13, "sign_dark", z=4.716, y=-.0155, width=1.70); p.letters("CENTER", .13, "sign_dark", z=4.47, y=-.0155, width=.75)
        for s in (-1, 1):                                 # a small leaf on each side of the second line
            leaf = lambda pts: p.poly([(x, -.0155, z) for x, z in np.array(orient(Polygon([(s * (.655 + u), 4.50 + v) for u, v in pts])).exterior.coords)[:-1]], "sign_dark", lod=FINE)
            leaf([(-.028, .0), (.0, -.014), (.028, .0), (.030, .034), (.012, .056), (-.008, .050), (-.026, .030)]); leaf([(.028, .0), (.060, .012), (.066, .026), (.058, .020), (.030, .010)]); leaf([(-.028, .016), (-.052, .004), (-.062, .022), (-.050, .050), (-.056, .024), (-.049, .014), (-.028, .024)])
    with f.on(m) as p:
        for s in (-1, 1):                                 # pilasters: plinth, three stones, cap, necking, block, necking
            p.box(*sorted((s * 1.56, s * 2.325)), -.262, .0, -.74, 4.03, JO, skip="BTD", lod=FINE); p.box(*sorted((s * 1.615, s * 2.283)), -.245, .0, 4.03, 5.17, JO, skip="BTD", lod=FINE)
            for a, c, y, z0, z1, v in ((1.488, 2.403, -.350, -1.0, -.472, 60), (1.51, 2.380, -.318, -.468, -.382, 20), (1.539, 2.344, -.288, -.378, 1.118, -55), (1.539, 2.344, -.288, 1.122, 2.918, (-66, -70)), (1.539, 2.344, -.288, 2.922, 4.033, (-62, -60)), (1.53, 2.366, -.310, 4.037, 4.134, 25),
                                       (1.522, 2.375, -.330, 4.138, 4.236, 12), (1.60, 2.298, -.258, 4.236, 4.350, 25), (1.587, 2.311, -.270, 4.352, 5.088, (-45, 60)), (1.60, 2.298, -.258, 5.09, 5.168, 30)):
                with b.veins(v[s > 0] if np.ndim(v) else v * s): block(p, s * a, s * c, -y * -1, z0, z1, .038, lod=FINE)
        J = (-1.93, -1.03, 0, 1.03, 1.93)                 # entablature: three layers, each a little farther out
        for z0, z1, h, y in ((5.169, 5.268, 2.407, -.318), (5.270, 5.382, 2.764, -.338), (5.384, 5.534, 2.922, -.358)):
            q = [-h, *J, h]
            with b.veins(18):
                for a, d in zip(q, q[1:]): block(p, a + .002, d - .002, y, z0, z1, lod=FINE)
        p.box(-2.38, 2.38, -.30, 0, 5.17, 5.53, JO, skip="BTD", lod=FINE)
        hood(b, p); half = lambda r, z, y, n: [(r * np.cos(q), y, z + r * np.sin(q)) for q in np.linspace(0, np.pi, n)]
        with b.middle_only(), p.at(use="lobby", room=41, floor=-.70):
            sheet(p, -1.539, 1.539, -.74, 5.17, -.03, VEIN, (1,)); p.poly([(-1.227, -.07, -.74), (1.227, -.07, -.74), *half(1.227, 2.49, -.07, 8)], VEIN, tint=104, lod=(1,)); sheet(p, -.912, .912, 4.237, 4.981, -.07, TAB, (1,))
            for s in (-1, 1): block(p, s * 1.539, s * 2.344, -.288, -1.0, 5.167, .038, lod=(1,)); sheet(p, *sorted((s * .10, s * .98)), -.42, 1.40, -.15, "glass_window", (1,)); sheet(p, *sorted((s * .06, s * 1.0)), 1.76, 2.12, -.11, "glass_window", (1,))
            sheet(p, -1.069, 1.069, -.70, 1.50, -.11, FR, (1,)); p.poly(half(1.16, 2.50, -.11, 8), "glass_window", lod=(1,)); block(p, -2.91, 2.91, -.345, 5.169, 5.534, lod=(1,))
        with b.far_only(), p.at(use="lobby", room=41, floor=-.70): sheet(p, -2.37, 2.37, -.74, 5.53, -.12, VEIN, FAR); p.poly([(-1.05, -.26, -.74), (1.05, -.26, -.74), *half(1.16, 2.50, -.26, 5)], "glass_window", lod=FAR)
    f.put(Window(3.042, 1.124, Fixed(1, 1, 0), div_x=(-.89, .89), shape="segment", rise=.351, frame=.05, mullion=.055, depth=.102, reveal=VEIN, mat=FR, use="lobby", segs=(16, 8, 4)), m, 5.576)


def hood(b, p):
    """Segmental marble hood over the portal: voussoirs in two fasciae, spandrels, metal on its back; in front of the wall by 33 cm."""
    zc, ro, ri, hw, y = 3.2275, 3.7225, 3.4725, 1.521, -.328; a0 = np.degrees(np.arcsin((5.535 - zc) / ro)); disc = lambda r: shapely.Point(0, zc).buffer(r, 128)
    body = disc(ro) & box(-4, 5.535, 4, 8); hole = disc(ri) & box(-hw, 5.0, hw, 8); ring = body - disc(ri); T = np.linspace(a0 - 4, 184 - a0, 22); r1 = ri + .115
    cut = lambda g: [np.array(orient(o).exterior.coords)[:-1] for o in getattr(g, "geoms", [g]) if o.geom_type == "Polygon" and o.area > 1e-3]
    with p.at(y=y) as q:
        q.poly([(x, .008, z) for x, z in cut(body - hole)[0]], JO, lod=FINE)
        for k, (a, d) in enumerate(zip(T, T[1:])):
            w = Polygon([(0, zc)] + [(9 * np.cos(np.radians(t)), zc + 9 * np.sin(np.radians(t))) for t in (a, (a + d) / 2, d)]); v = (a + d) / 2
            for g, o in ((ring & disc(r1), .0), (ring - disc(r1), .014)):
                for r in cut(g & w):
                    r = np.array(Polygon(r).simplify(.0015).exterior.coords)[:-1]; r = r if Polygon(r).exterior.is_ccw else r[::-1]
                    with b.veins(v - 90 + 30 * (-1) ** k): q.poly([(x, -o, z) for x, z in offset_ring(r, -.002)], VEIN, lod=FINE)
        for s in (-1, 1):
            g = (body & disc(ri)) - box(-hw, 0, hw, 9)
            for piece, v in ((box(0, 0, 9, 9) if s > 0 else box(-9, 0, 0, 9), 68 * s),):
                for r in cut(g & piece):
                    r = np.array(Polygon(r).simplify(.002).exterior.coords)[:-1]
                    with b.veins(v): q.poly([(x, 0, z) for x, z in offset_ring(r if Polygon(r).exterior.is_ccw else r[::-1], -.002)], VEIN, lod=FINE)
    ang = np.radians(np.linspace(180 - a0, a0, 7)); inn = [(-hw, 6.349), (-hw, 6.349), (-.8, 6.606), (0, 6.70), (.8, 6.606), (hw, 6.349), (hw, 6.349)]
    for only, l, u in ((b.middle_only, 1, y), (b.far_only, 2, -.12)):                                                     # coarser stages: the ring in six pieces round the window, on both sides down to the entablature
        with only():
            o = [(ro * np.cos(w), zc + ro * np.sin(w)) for w in ang]
            for q in zip(zip(inn, inn[1:]), zip(o, o[1:])): (i0, i1), (o0, o1) = q; p.poly([(x, u, z) for x, z in ([i1, o1, o0, i0] if i0 != i1 else [i1, o1, o0])], VEIN, lod=(l,))
            for s in (-1, 1): r = [(s * hw, u, 5.535), (s * ro * np.cos(np.radians(a0)), u, 5.535), (s * hw, u, 6.349)]; p.poly(r if s > 0 else r[::-1], VEIN, lod=(l,))
            if l == 1: p.grid(np.stack([np.array([(x, v, z + .01) for x, z in o]) for v in (y - .02, 0)])[::-1], GUT, lod=(1,)); [p.quad(*[(s * hw, a, z) for a, z in ((y, 5.535), (0, 5.535), (0, 6.349), (y, 6.349))][::-s], VEIN, lod=(1,)) for s in (-1, 1)]
    p.marc(0, zc, ro + .011, .022, a0, 180 - a0, y - .03, 0, GUT, n=28, lod=FINE)      # flashing on its back
    t = np.degrees(np.arccos(hw / ri)); X = np.radians(np.linspace(180 - t, t, 13))                                       # lining of its window
    for i, (a, d) in enumerate(zip(X, X[1:])):
        with b.veins(20 * (-1) ** i): p.quad(*[(ri * np.cos(w), yy, zc + ri * np.sin(w)) for w, yy in ((a, y), (d, y), (d, 0), (a, 0))], VEIN, lod=FINE)
    for s in (-1, 1):
        Q = [(s * hw, y, 5.535), (s * hw, 0, 5.535), (s * hw, 0, 6.349), (s * hw, y, 6.349)]; p.quad(*(Q if s < 0 else Q[::-1]), VEIN, lod=FINE)
    p.box(-hw, hw, y + .02, .1, 5.535, 5.576, VEIN, skip="BDLR", lod=FINE)


def dressed(b, f, u):
    """Window of the front pavilion with its marble: jambs, lintel, pediment, sill and the panel below."""
    f.put(PAV, u, 1.478)
    with f.on(u) as p:
        with b.far_only(): sheet(p, -.985, .985, -.05, 1.44, -.12, VEIN, FAR); p.poly([(-1.13, -.12, 3.76), (1.13, -.12, 3.76), (1.17, -.12, 4.30), (0, -.12, 4.842), (-1.17, -.12, 4.30)], VEIN, lod=FAR)
    with f.on(u) as p, b.middle_only():
        for s in (-1, 1):
            with b.veins(s * 62): flush(p, [rect(*sorted((s * .71, s * .984)), a, c) for a, c in ((1.478, 2.62), (2.62, 3.731))])
            with b.veins(-s * 25): raised(p, [flip([(.65, 4.236), (1.175, 4.236), (1.175, 4.32), (0, 4.842), (0, 4.525)], s)], .085)
            with b.veins(-s * 25): raised(p, [flip([(1.175, 4.262), (1.175, 4.32), (0, 4.842), (0, 4.70)], s)], .105, far=False)
        with b.veins(20), b.mild(): flush(p, [rect(-.984, .984, 3.731, 4.004)])
        with b.veins(30): flush(p, [[(-.65, 4.236), (.65, 4.236), (0, 4.525)]], .012)
        with b.veins(12), b.mild(): block(p, -1.05, 1.05, -.045, 4.006, 4.124); block(p, -1.135, 1.135, -.075, 4.126, 4.235); block(p, -1.085, 1.085, -.06, 1.36, 1.476)
        top = [(-.985, 1.135), (-.72, 1.135), (-.72, 1.02), (.72, 1.02), (.72, 1.135), (.985, 1.135), (.985, 1.358), (-.985, 1.358)]; low = [(-.985, -.05), (.985, -.05), (.985, .227), (.72, .227), (.72, .318), (-.72, .318), (-.72, .227), (-.985, .227)]
        side = [(-.985, .227), (-.72, .227), (-.72, .318), (-.615, .318), (-.615, 1.02), (-.72, 1.02), (-.72, 1.135), (-.985, 1.135)]
        with b.veins(-48), b.mild(): raised(p, [top], .035)
        with b.veins(50), b.mild(): raised(p, [low], .035)
        with b.veins(-65), b.mild(): raised(p, [side, flip(side)], .035)
        with b.veins(-28 if u < f.L / 2 else 28): flush(p, [rect(-.615, .615, .318, 1.02)], .006, far=.036)


def round_window(b, f, u):
    f.put(EYE, u, 6.115 - .49)
    with f.on(u, 6.115) as p:
        for k in range(4):
            r = sector(0, 0, .488, .62, k * 90, k * 90 + 90, 9)
            with b.veins(k * 90 + 45 + 100): flush(p, [r], .014, far=0)
        with b.middle_only(): p.poly([(.62 * np.cos(q), -.02, .62 * np.sin(q)) for q in np.linspace(0, 2 * np.pi, 11)[:-1]], VEIN, lod=(1,))


def quoins(f, z, us, angle):
    with f.on() as p, f.b.veins(angle):
        for a, c in us: flush(p, [rect(a, c, z0, z1) for z0, z1 in zip(z, z[1:])], far=0)


QZ = (-1.0, .67, 2.04, 3.39, 4.64, 5.88, 7.13)
def front(b, w):
    FL, SL, PV, SR, FR_ = w[0], w[1], w[2], w[3], w[4]
    for f in (FL, FR_):
        u = lambda o: f.u_of(A - o if f is FL else A + o, YF); us = sorted(u(o) for o in BAYS)
        f.row(UP, 3.879, us); f.row(MID_, -.582, us, use="office")
        J = sorted([u(o) + d for o in BAYS for d in (-.60, .60)]); J = [0] + [j for j in J if .2 < j < f.L - .2] + [f.L]; course(f, 3.054, 3.374, J, 22); course(f, 6.861, 7.017, np.linspace(0, f.L, 12), 25)
        for o in (9.05, 20.31):
            with f.on(u(o)) as p: gooseneck(p, -.73)
    b.foot_ok(4, "windows down to the terrace as on photo tour_7926_B_Jones_Center", x=10, y=YF, r=9); b.foot_ok(4, "windows down to the terrace as on photo tour_7926_B_Jones_Center", x=41, y=YF, r=9)
    m = PV.L / 2
    for s in (-1, 1): dressed(b, PV, m + s * 4.224); round_window(b, PV, m + s * 4.21)
    with b.mild(): portal(b, PV)
    for f, us, v in ((PV, [(.0, .867)], 63), (PV, [(PV.L - .867, PV.L)], -63), (SL, [(SL.L - .867, SL.L)], 63), (SR, [(0, .867)], -63)): quoins(f, QZ, us, v); quoins(f, (7.29, 7.53), us, v)
    q = np.r_[0, np.linspace(.867, PV.L - .867, 8), PV.L]; course(PV, 7.13, 7.29, q, 24)
    for f in (SL, SR): course(f, 7.13, 7.29, [0, f.L / 2, f.L], 24)
    with PV.on(m) as p:
        for s in (-1, 1):                                 # sill course between corner strips, windows and portal
            with b.veins(s * 24): raised(p, [rect(*sorted((s * a, s * c)), 1.135, 1.476) for a, c in ((2.42, 3.137), (5.311, 5.753))], .016)
        for z0, z1, xs in ((4.234, 4.239, ((-5.753, -5.40), (-3.05, -2.38), (2.38, 3.05), (5.40, 5.753))),):
            for a, c in xs: sheet(p, a, c, z0, z1, -.004, JO, FINE, 200)
        for x, z0, z1 in ((-1.515, 6.67, 7.125), (1.515, 6.67, 7.125), (-1.515, 7.293, CZ), (1.515, 7.293, CZ), (-4.54, 7.293, CZ), (4.54, 7.293, CZ)): sheet(p, x - .003, x + .003, z0, z1, -.004, JO, FINE, 200)
        p.box(1.93, 2.03, -.31, -.28, .455, .565, "sign_dark", lod=FINE, bevel=0); p.box(1.92, 2.04, -.303, -.28, .32, .44, "aluminium", lod=FINE, bevel=0)      # card reader and push plate on the right pilaster
        p.junction_box(2.94, .13, .10, .12)
    for f in (PV,):
        picture(f, 0, .867, -1, 7.53); picture(f, f.L - .867, f.L, -1, 7.53)


def gooseneck(p, z0, shoe=False):
    """Downpipe: from the gutter back under the eave, a bend, then down the wall."""
    y = YP - YF; p.pipe([(0, -1.25, 7.74), (0, -1.25, 7.63), (0, -1.12, 7.52), (0, -.24, 7.17), (0, -.085, 7.03), (0, -.085, z0)], .055, PIPE, n=(6, 0, 0), lod=FINE, caps=False)
    with p.middle_only(): p.box(-.045, .045, -.13, .0, z0, 7.10, PIPE, skip="BTD", lod=(1,)); p.quad((-.045, -1.2, 7.62), (-.045, -.13, 7.02), (.045, -.13, 7.02), (.045, -1.2, 7.62), PIPE, lod=(1,))
    for z in np.arange(z0 + 1.0, 6.9, 2.05): p.box(-.075, .075, -.10, 0, z, z + .03, PIPE, skip="B", lod=FINE)


# ================================================================ garden side and ends
def rear(b, w):
    RR, QR, QV, QL, RL = w[6], w[7], w[8], w[9], w[10]; ux = lambda f, x: f.u_of(x, YR)
    for f in (RR, RL):
        sg = 1 if f is RR else -1; us = sorted(ux(f, A + sg * o) for o in BAYS)
        f.row(UP, 3.879, us); f.row(MID_, -.582, us); f.row(LOW, -3.90, us)
        J = sorted([u + d for u in us for d in (-.60, .60)]); J = [0] + [j for j in J if .2 < j < f.L - .2] + [f.L]
        course(f, 3.054, 3.374, J, 22); course(f, 6.861, 7.017, np.linspace(0, f.L, 12), 25); course(f, -1.02, -.70, J, 22)
        for o in (9.05, 20.31):
            with f.on(ux(f, A + sg * o)) as p: gooseneck(p, -5.0)
    m = QV.L / 2; TALL = Window(1.42, 3.182, Fixed(2, [.249], .012, .055), frame=.05, depth=.20, mat=FR, sill=dict(h=.10, out=.025, ext=.02, mat=SILLS), use="library"); HIGH = Window(1.42, 2.094, Fixed(2, 2, .012, .055), frame=.05, depth=.20, mat=FR, sill=dict(h=.10, out=.025, ext=.02, mat=SILLS), use="library")
    for s in (-1, 1): QV.put(TALL, m + s * 2.40, -.582); QV.put(HIGH, m + s * 2.40, 3.879); QV.put(MID_, m + s * 5.04, -.582); QV.put(UP, m + s * 5.04, 3.879); QV.put(LOW, m + s * 5.04, -3.90)
    QV.put(Window(2.14, 2.094, Fixed(2, 2, .012, .055), frame=.05, depth=.20, mat=FR, sill=dict(h=.10, out=.025, ext=.02, mat=SILLS), use="library"), m, 3.879)
    QV.put(Door(2.14, 3.30, leaves=2, leaf=GLASS_LEAF, transom=.73, transom_cols=1, frame=.05, depth=.20, mat=FR, use="library", mark=False, reader=False), m, -.70)
    ZQ = (-5.4, -3.55, -2.35, -1.02, .35, 1.70, 3.054)
    for f, a, c, v in ((QV, 0, .867, 63), (QV, QV.L - .867, QV.L, -63), (QR, QR.L - .867, QR.L, 63), (QL, 0, .867, -63)): quoins(f, (-5.4, -3.62, -2.35, -1.02), [(a, c)], v); quoins(f, (-.70, .55, 1.80, 3.054), [(a, c)], v); quoins(f, (3.374, 4.64, 5.88, 7.13), [(a, c)], v); quoins(f, (7.29, 7.53), [(a, c)], v)
    q = np.r_[0, np.linspace(.867, QV.L - .867, 8), QV.L]; course(QV, 7.13, 7.29, q, 24); course(QV, 3.054, 3.374, q, 24); course(QV, -1.02, -.70, np.r_[0, .867, 2.6, 4.03], 24); course(QV, -1.02, -.70, np.r_[QV.L - 4.03, QV.L - 2.6, QV.L - .867, QV.L], 24)
    for f in (QR, QL): course(f, 7.13, 7.29, [0, f.L], 24); course(f, 3.054, 3.374, [0, f.L], 24); course(f, -1.02, -.70, [0, f.L], 24)
    picture(QV, 0, .867, -5.2, 7.53); picture(QV, QV.L - .867, QV.L, -5.2, 7.53)
    # entrance from the garden: double door with side lights in a plain marble frame, under the balcony
    QV.put(Door(3.30, 2.85, leaves=2, leaf=GLASS_LEAF, transom=.55, transom_cols=2, side=.62, frame=.05, depth=.25, mat=FR, use="lobby", button=True), m, G - .03)
    with QV.on(m) as p:
        with b.veins(63): raised(p, [rect(-2.07, -1.65, a, c) for a, c in ((-5.2, -3.85), (-3.85, -2.55), (-2.55, -1.92))], .05)
        with b.veins(-63): raised(p, [rect(1.65, 2.07, a, c) for a, c in ((-5.2, -3.85), (-3.85, -2.55), (-2.55, -1.92))], .05)
        with b.veins(24): raised(p, [rect(a, c, -1.92, -1.50) for a, c in ((-2.07, -.7), (-.7, .7), (.7, 2.07))], .05)
        for s in (-1, 1):
            with p.at(s * 2.36, 0, -2.75) as q: q.wall_light("sconce")
    balcony(b); b.note("Boisfeuillet Jones Center: the garden side and both ends were never photographed; the windows of the middle floor, the glazed door and the balcony there are measured (aerial 2025, lidar, photographs from inside), sills and heads of the other floors, the marble and the lower entrance repeat the front.")
    b.note("Boisfeuillet Jones Center: doors in the two ends are guessed from the walks that lead to them, so are the stair windows above them, the lamps and the grilles.")


def balcony(b):
    x0, x1, y1, z = 22.96, 27.88, 27.80, -.72
    b.deck([(x0, YQ), (x1, YQ), (x1, y1), (x0, y1)], z - .24, z, ST, top="walk_concrete")
    for x in (x0 + .26, x1 - .26): b.box(x - .22, x + .22, y1 - .48, y1 - .04, G - .6, z - .24, ST, skip="TD", collide=True); b.box(x - .26, x + .26, y1 - .52, y1, G - .6, G + .30, ST, skip="D", lod=MID)
    P = [(x0 + .07, YQ + .02), (x0 + .07, y1 - .07), (x1 - .07, y1 - .07), (x1 - .07, YQ + .02)]; q = [(x, y, z) for x, y in P]
    with b.middle_only(): b.pipe([(x, y, z + .92) for x, y in P], .024, RAIL, n=(0, 3, 0), lod=(1,), caps=False)
    b.pipe([(x, y, z + .92) for x, y in P], .024, RAIL, n=(8, 0, 0), lod=FINE); [b.pipe([(x, y, z + h) for x, y in P], .012, RAIL, n=(5, 0, 0), lod=FINE) for h in (.80, .12)]
    for a, c in zip(P, P[1:]):
        L = np.hypot(c[0] - a[0], c[1] - a[1]); n = max(1, round(L / 1.2))
        for k in range(n + 1): t = k / n; x, y = a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t; b.pipe([(x, y, z - .02), (x, y, z + .92)], .016, RAIL, n=(6, 0, 0), lod=FINE)
    for a, c in zip(q, q[1:]): b.collide_quad((*a[:2], z), (*c[:2], z), (*c[:2], z + 1), (*a[:2], z + 1))


def ends(b, w):
    """North-west end (walk from the Quad, x = X1) and south-east end (parking); hardly any window below the upper floor on the aerials (2024: the middle floor of the north-west end is plain wall from the front corner to y 13)."""
    NW_, SE_ = w[5], w[11]; D = Door(1.12, 2.55, leaves=1, leaf=Leaf("gg", (.61,), stile=.12, kick=.36, handle="pull", hmat="aluminium", plate=False), transom=.34, frame=.05, depth=.20, mat=FR, use="stair")
    for f in (NW_, SE_):
        m = f.L / 2; us = [m + 2.818 * k for k in (-2, -1, 0, 1, 2)]; f.row(UP, 3.879, us); f.put(Window(1.165, 2.516, Fixed(2, [.597], .012, .05), frame=.04, depth=.20, mat=FR, sill=dict(h=.10, out=.025, ext=.02, mat=SILLS), use="stair", lod2=False), us[3] if f is NW_ else m, -.582)      # window of the stair behind the door below it
        J = sorted([u + d for u in us for d in (-.60, .60)]); course(f, 3.054, 3.374, [0, *J, f.L], 22); course(f, 6.861, 7.017, np.linspace(0, f.L, 13), 25); course(f, -1.02, -.70, [0, *J, f.L], 22)
    NW_.put(D, NW_.u_of(X1, 16.2), -4.78)
    with NW_.on(NW_.u_of(X1, 16.2)) as p:
        with b.veins(63): raised(p, [rect(-.86, -.56, a, c) for a, c in ((-5.3, -3.6), (-3.6, -2.20))], .04)
        with b.veins(-63): raised(p, [rect(.56, .86, a, c) for a, c in ((-5.3, -3.6), (-3.6, -2.20))], .04)
        with b.veins(20): raised(p, [rect(-.86, .86, -2.20, -1.90)], .04)
        with p.at(1.15, 0, -2.65) as q: q.wall_light("sconce")
    SE_.put(Door(1.12, 2.15, leaves=1, leaf=Leaf("p", (), handle="lever", hmat="aluminium"), frame=.05, depth=.12, mat="metal_taupe", use="stair"), SE_.u_of(X0, 14.6), -4.75)
    for v in (9.0, 20.2): SE_.put(LOW, SE_.u_of(X0, v), -3.90)
    for f, y, z in ((SE_, 15.95, -2.35), (NW_, 9.2, -1.75), (NW_, 21.4, -1.75)):                                          # lamp beside the service door, two flood lights over the walk
        with f.on(f.u_of(X1 if f is NW_ else X0, y), z) as p: p.wall_light("pack")
    for f, y, w_, h_ in ((SE_, 11.9, .9, .6), (SE_, 17.6, .6, .4), (NW_, 11.9, .9, .6)):                                  # air grilles of the ground floor
        with f.on(f.u_of(X1 if f is NW_ else X0, y), -2.15) as p: p.vent(w_, h_, mat="metal_taupe")


# ================================================================ eaves and roof
CROWN = Profile().to(.015, .035).to(.015, .088).to(.055, .102).to(.094, .124).to(.112, .152).to(.122, .195).to(-.05, .195)
def roof(b, w):
    E = [(.20, 3.88), (17.50, 3.88), (17.50, 1.84), (33.40, 1.84), (33.40, 3.88), (50.57, 3.88), (50.57, 25.55), (33.40, 25.55), (33.40, 26.76), (17.50, 26.76), (17.50, 25.55), (.20, 25.55)]
    ring = offset_ring(np.array(E), -.10); z = 7.87 + .10 * .4966; quad = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; well = quad(8.50, 12.0, 42.65, 17.5)      # what lies inside the kerb is drawn by top()
    r = b.roof(ring, z=z, stages=[stage(pitch=np.degrees(np.arctan(.4966)), to=RIDGE)], deck="roof_tile", holes=[well], mat="roof_tile", tiles=dict(seg=2), name="roof")
    r.eaves(w, drop=z - SOFFIT, slope=False, mat=SOF, fascia=Profile(-.02, SOFFIT - z).to(0, SOFFIT - z).to(0, 0).to(-.02, 0), fascia_mat=GUT)
    r.gutter(Profile(-.01, 0).to(.02, 0).cyma(.065, .055, n=3).by(0, .035).by(-.012).back(), GUT, drop=.05)
    b.sweep(offset_ring(np.array(E), -.39), Profile(0, .03).to(0, 0).to(.028, 0).to(.028, .03), RAF, z=SOFFIT - .028, closed=True, lod=FINE)      # trim between the outer board and the field with the rafter blocks
    over = [1.398, 1.30, 1.338, 1.30, 1.398, 1.38, 1.38, 1.30, 1.34, 1.30, 1.38, 1.38]
    for i, (f, o) in enumerate(zip(w, over)):             # flat rafter blocks, evenly spaced between the corners of the walls
        n = round(f.L / .63)
        for k in range(n + 1):
            if (i in (1, 7) and k > 1) or (i in (3, 9) and k < n - 1): continue
            with f.on(k * f.L / n, RL) as p:
                p.box(-.0675, .0675, -(o - .41), 0, 0, SOFFIT - RL, RAF, skip="TB", lod=FINE)
                if i < 5:                                 # bolts in countersunk holes
                    for y in (.10, .42, .62): p.poly([(.024 * np.cos(q), -(o - .41) + y + .024 * np.sin(q), -.002) for q in np.linspace(0, -2 * np.pi, 7)[:-1]], SOF, lod=FINE)
    for u in (-2.52, 2.52):                               # downlights in the boards over both entrances
        for y in (2.64, 25.96):
            with b.at(A + u, y, SOFFIT) as p: p.revolve(Profile(.115, 0).to(.112, -.012).to(.09, -.012).to(.082, 0), "aluminium", n=(16, 0, 0), caps=False); p.poly([(.084 * np.cos(q), .084 * np.sin(q), -.003) for q in np.linspace(0, -2 * np.pi, 13)[:-1]], "lamp_glow", lod=FINE); p.mark("light", 0, 0, -.05, d=(0, 0, -1), light="spot")
    top(b)
    return r


def top(b):
    """Flat strip along the ridge, 27 cm below the top of the tiles, with a well for machines. Lidar 2018: floors at 11.55 and 7.54, kerbs, the two tall things in the well; aerial of 2025: joint, brown grilles, colours."""
    KERB, FELT, WALL = "roof_membrane", "roof_membrane_grey", "stucco_bright"; X, Y, Xi, Yi, W = (8.50, 42.65), (12.0, 17.5), (8.85, 42.30), (12.35, 17.15), (30.70, 40.40); q = lambda x0, x1, y0, y1, z, m, **k: b.quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), m, **k)
    for x0, x1, y0, y1 in ((*X, Y[0], Yi[0]), (*X, Yi[1], Y[1]), (X[0], Xi[0], *Yi), (Xi[1], X[1], *Yi)): q(x0, x1, y0, y1, RIDGE, KERB)
    for x0, x1 in ((Xi[0], W[0]), (W[1], Xi[1])): q(x0, x1, *Yi, FLAT, FELT, tint=238, lod=MID); q(x0, x1, *Yi, RIDGE, FELT, tint=238, lod=FAR)      # farther away the strip lies level with its kerb
    q(*W, *Yi, WELL, FELT, tint=255); b.sweep([(X[0], Y[0]), (X[1], Y[0]), (X[1], Y[1]), (X[0], Y[1])], Profile(0, -.16).to(0, 0), KERB, z=RIDGE, closed=True, bevel=0, min_out=(0, 0, 0), tol=(0, 0, 0))      # outer side of the kerb above the edge of the tiles
    up = lambda a, c, z0, z1, m, **k: b.quad((*a, z0), (*c, z0), (*c, z1), (*a, z1), m, **k)                                # faces to the right of a -> c
    for x0, x1, z0, m, l in ((Xi[0], W[0], FLAT, KERB, MID), (*W, WELL, WALL, ALL), (W[1], Xi[1], FLAT, KERB, MID)): up((x1, Yi[0]), (x0, Yi[0]), z0, RIDGE, m, lod=l); up((x0, Yi[1]), (x1, Yi[1]), z0, RIDGE, m, lod=l)
    up((Xi[0], Yi[0]), (Xi[0], Yi[1]), FLAT, RIDGE, KERB, lod=MID); up((Xi[1], Yi[1]), (Xi[1], Yi[0]), FLAT, RIDGE, KERB, lod=MID); up((W[0], Yi[0]), (W[0], Yi[1]), WELL, FLAT, WALL, lod=MID); up((W[1], Yi[1]), (W[1], Yi[0]), WELL, FLAT, WALL, lod=MID); up((W[0], Yi[0]), (W[0], Yi[1]), WELL, RIDGE, WALL, lod=FAR); up((W[1], Yi[1]), (W[1], Yi[0]), WELL, RIDGE, WALL, lod=FAR)
    b.box(W[0] - .32, W[0], *Yi, FLAT, FLAT + .10, KERB, skip="DFB", lod=MID); b.box(W[1], W[1] + .22, *Yi, FLAT, FLAT + .07, KERB, skip="DFB", lod=MID)
    for y0, y1 in ((Y[0] + .02, Yi[0]), (Yi[1], Y[1] - .02)): b.box(W[0] - .32, W[1] + .22, y0, y1, RIDGE, RIDGE + .05, KERB, skip="D", lod=MID)                                             # the kerb stands higher along the well
    b.box(20.05, 20.36, Yi[0], 15.5, FLAT, FLAT + .09, "roof_tpo", skip="DF", lod=MID)                                     # joint over two thirds of the width
    for x0, x1, y0, y1 in ((16.20, 20.05, 12.22, 12.68), (11.0, 13.8, 17.10, 17.48)):                                     # brown grilles let into the kerb, with a pale rim round them
        s = 1 if y0 < 15 else -1; k = (y0, y1 + .33) if s > 0 else (y0 - .33, y1)
        b.box(x0 - .24, x1 + .24, *k, FLAT, RIDGE - .035, KERB, skip="D", lod=MID); b.box(x0, x1, y0, y1, RIDGE - .035, RIDGE + .012, "copper_dark", skip="D", lod=MID, tint=60)
        for v in np.arange(y0 + .07, y1 - .03, .10): b.box(x0 + .02, x1 - .02, v, v + .035, RIDGE + .012, RIDGE + .040, "copper_dark", skip="D", lod=FINE)
    b.box(W[0], 31.50, 14.95, 16.20, WELL, 11.02, "hvac", skip="DL", lod=MID); b.box(W[0], 31.56, 14.89, 16.26, 11.02, 11.08, "hvac", skip="L", lod=MID)      # riser beside the wall of the well
    with b.at(31.50, 15.575, WELL + 1.2, rot=90) as p: p.box(-.5, .5, -.02, 0, 0, 1.6, "louver", skip="B", lod=MID)
    b.note("Boisfeuillet Jones Center: what the two tall things in the well on the roof are (a stair head and a riser are drawn), the ladder there, the vent pipes and the drains is guessed; their places and sizes are measured.")


# ================================================================ terrace on Dowman Drive
def terrace(b):
    floor = [(X0 + .3, -1.0), (18.80, -1.0), (19.12, -2.55), (21.9, -4.15), (22.0, -4.15), (22.0, -3.62), (28.55, -3.62), (28.55, -4.10), (28.9, -4.10), (31.62, -2.55), (32.2, -1.0), (X1 - .3, -1.0), (X1 - .3, YF + .2), (PR, YF + .2), (PR, YP + .2), (PL, YP + .2), (PL, YF + .2), (X0 + .3, YF + .2)]
    b.terrace(floor, TE, "slate_paving", wall_mat=BASE, z0=-3.4, coping=False, edges=[1, 9])
    def parapet(path, top, base, thick=.38, ends=True):
        """Plastered wall with a brown foot up to the terrace and a pale stone on top. path: outer face, building to the left."""
        P = np.asarray(path, float); d = np.diff(P, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; n = np.c_[d[:, 1], -d[:, 0]]; mid = [P[0] - n[0] * thick / 2]
        for i in range(1, len(P) - 1): k = n[i - 1] + n[i]; mid.append(P[i] - k / (k @ n[i]) * thick / 2)
        mid.append(P[-1] - n[-1] * thick / 2); b.garden_wall(mid, top - .09, ST, thick=thick, base=TE - .02, coping=.09, coping_mat=CAPS, over=.045, ends=ends); return mid
    ends_ = [(X0, YF + .01), (X0, -1.10), (18.80, -1.10)], [(32.20, -1.10), (X1, -1.10), (X1, YF + .01)]
    for path in ends_:
        with b.lod(FINE): mid = parapet(path, .04, None)
        q = np.asarray(mid); d = np.diff(q, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]
        for (a, c), i, k, (ex, ey) in zip(zip(path, path[1:]), q, q[1:], d):
            n = np.array([ey, -ex]) * .235; b.quad((*a, TE), (*c, TE), (*c, -.05), (*a, -.05), ST, lod=FAR); b.quad((*(k - n * .81), TE), (*(i - n * .81), TE), (*(i - n * .81), -.05), (*(k - n * .81), -.05), ST, lod=FAR)
            b.quad((*(i + n), .04), (*(k + n), .04), (*(k - n), .04), (*(i - n), .04), CAPS, lod=FAR); b.quad((*(i + n), -.05), (*(k + n), -.05), (*(k + n), .04), (*(i + n), .04), CAPS, lod=FAR)
        b.walls(path, TE - .02, -5.6, BASE, closed=False, tint=BROWN, name="terrace")
        b.pipe([(x, y, .18) for x, y in mid], .021, RAIL, n=(8, 0, 0), lod=FINE)
        q = np.asarray(mid); L = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
        for s in np.arange(.5, L[-1] - .3, 1.85): b.pipe([(np.interp(s, L, q[:, 0]), np.interp(s, L, q[:, 1]), z) for z in (.02, .18)], .014, RAIL, n=(6, 0, 0), lod=FINE)
    # steps between two piers with scrolled shoulders, diagonal parapets back to the terrace walls
    with b.at(25.325, -3.62, TE) as p: p.steps(6.45, 3, rise=.163, run=.30, mat="step_concrete", landing=0, below=1.1)
    for s, xp in ((-1, 21.765), (1, 28.845)):
        W = lambda x: xp + s * x
        b.box(xp - .355, xp + .355, -4.67, -4.27, -2.6, TE + .01, BASE, skip="DT", tint=BROWN, collide=True); b.box(xp - .335, xp + .335, -4.65, -4.29, TE, .385, ST, skip="DT", collide=True); b.box(xp - .385, xp + .385, -4.70, -4.24, .385, .49, CAPS)
        prof = [(0, .33), (.08, .315), (.15, .265), (.20, .20), (.22, .14), (.20, .085), (.15, .045), (.115, .005), (.115, -.045), (.15, -.095), (.22, -.13), (.62, -.135), (.625, -.21), (.85, -.21), (.93, -.27), (.965, -.36), (.945, -.45), (.88, -.52), (.88, TE)]
        q = np.array([(.0, TE)] + [(u, z) for u, z in prof][::-1])                                                          # shoulder: side view, u away from the pier
        ring = [(xp + s * (.335 + u), z) for u, z in q]; ring = ring if s > 0 else ring[::-1]
        with b.at(0, -4.60, 0) as p:
            solid_side(p, ring, .26, ST); solid_side(p, [(xp + s * .335, -2.6), (xp + s * 1.24, -2.6), (xp + s * 1.24, TE), (xp + s * .335, TE)][::s], .26, BASE, BROWN)
            with b.middle_only():
                for z0, z1, m in ((-2.6, TE, BASE), (TE, -.16, ST)): p.box(*sorted((xp + s * .33, xp + s * 1.24)), .0, .26, z0, z1, m, skip=("RL"[s > 0]) + "D" + ("T" if m == BASE else ""), lod=(1,))
        # diagonal: solid plaster, open under the coping beside the pier with stout round balusters
        a, c = np.array([W(2.55), -2.58]), np.array([W(.10), -4.02]); (a, c) = (a, c) if s < 0 else (c, a); L = np.linalg.norm(c - a); u0, u1 = (0, L - 1.15) if s < 0 else (1.15, L)
        with b.at(*a, 0, rot=np.degrees(np.arctan2(c[1] - a[1], c[0] - a[0]))) as p:
            p.box(-.01, L, -.16, .16, -2.6, TE - .012, BASE, skip="DT", tint=BROWN, lod=FINE); p.box(0, L, -.15, .15, TE - .012, -.40, ST, skip="D", collide=True, lod=FINE); p.box(u0, u1, -.15, .15, -.40, -.05, ST, skip="DT", lod=FINE); p.box(-.05, L, -.19, .19, -.05, .075, CAPS, lod=FINE)
            p.box(0, L, -.16, .16, -2.6, TE, BASE, skip="DTBLR", tint=BROWN, lod=FAR); p.box(0, L, -.16, .16, TE, .0, ST, skip="DTLR", lod=FAR); p.box(0, L, -.19, .19, .0, .075, CAPS, skip="DLR", lod=FAR); p.collide_box(0, L, -.15, .15, -.4, .07)
            for t in (.22, .55, .88):
                with p.at(L - t if s < 0 else t, 0, -.40) as q: q.revolve(Profile(.055, 0).to(.055, .30).to(.075, .32).to(.075, .35), "stucco_cream", n=(12, 6, 0), caps=False)
        b.box(*sorted((W(-.335 - .02), W(-.335 + .24))), -4.29, -2.95, TE - .55, -.16, ST, skip="D", collide=True, lod=FINE); b.box(*sorted((W(-.335 - .06), W(-.335 + .28))), -4.29, -2.91, -.16, -.05, CAPS, lod=FINE)
    with b.at(28.855, -4.655, 0) as p: p.box(-.065, .065, -.045, 0, .22, .33, "sign_dark", skip="B", lod=FINE, bevel=0); p.quad((-.018, -.047, .245), (.03, -.047, .245), (.03, -.047, .268), (-.018, -.047, .268), "paint_cream", lod=FINE); p.quad((-.03, -.047, .295), (.045, -.047, .295), (.045, -.047, .312), (-.03, -.047, .312), "paint_red", lod=FINE)
    rails(b)


def solid_side(p, ring, d, mat, tint=None):
    """Upright slab with the outline ring (x, z), its front in y = 0, d thick."""
    r = np.asarray(ring, float)
    if (np.roll(r, -1, 0)[:, 1] + r[:, 1]) @ (np.roll(r, -1, 0)[:, 0] - r[:, 0]) > 0: r = r[::-1]
    with p.at(tilt=(90, 0)) as q: q.extrude(r, -d, 0, mat, bottom=True, tint=tint, lod=FINE)
    p.collide_box(r[:, 0].min(), r[:, 0].max(), 0, d, r[:, 1].min(), r[:, 1].max())


def rails(b):
    """Three plain tube handrails on the steps, their ends turned down."""
    up = TE + .90
    for x, lo, a0, a1, e in ((22.24, -.30, -4.62, -4.42, -2.98), (25.35, -.31, -5.49, -4.78, -3.10), (28.38, -.30, -4.62, -4.42, -2.98)):
        b.pipe([(x, a0, lo - .17), (x, a0 - .02, lo - .06), (x, a0 + .06, lo), (x, a1, lo), (x, -3.74, up), (x, e, up), (x, e + .05, up - .05), (x, e + .04, up - .16)], .024, RAIL, n=(8, 0, 0), lod=FINE)
        with b.middle_only(): b.pipe([(x, a0, -1.3), (x, a0, lo), (x, a1, lo), (x, -3.74, up), (x, e, up), (x, e, TE)], .024, RAIL, n=(0, 3, 0), lod=(1,), caps=False)
        for y, z0, z1 in ((a0 + .10, -1.45, lo), (a1 - .02, -1.45, lo), (-3.74, TE - .3, up), (e - .06, TE - .05, up)): b.pipe([(x, y, z0), (x, y, z1)], .022, RAIL, n=(8, 0, 0), lod=FINE, caps=False)


# ================================================================
def build():
    b = Jones("boisfeuillet-jones", "Boisfeuillet Jones Center", osm=["way/41169867"], origin=(-142.82, -125.49), angle=125, floors=(G, -.70, 3.2)); b.thrift = True
    w = b.walls([(X0, YF), (PL, YF), (PL, YP), (PR, YP), (PR, YF), (X1, YF), (X1, YR), (PR, YR), (PR, YQ), (PL, YQ), (PL, YR), (X0, YR)], SOFFIT, -5.7, ST, name="main")
    for i, f in enumerate(w):
        pav = i in (1, 2, 3, 7, 8, 9); f.zone(7.29 if pav else 7.02, 9, TAN)
        if i >= 5: f.zone(-9, -4.17, BASE, BROWN)
    front(b, w); rear(b, w); ends(b, w); r = roof(b, w); terrace(b)
    w.band(CZ, CROWN, TAN, tol=(0, .012, .2), min_out=(0, .02, .3))
    return b


if __name__ == "__main__": build().save(budget=(30000, 5000, 900), check="--check" in sys.argv)
