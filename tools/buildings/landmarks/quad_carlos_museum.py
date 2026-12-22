"""Michael C. Carlos Museum (Michael Graves 1993) on the south-east side of the Quad. OSM way/51284602, with the flat link to Carlos Hall.

Frame: x runs to the right (south-west) along the Quad front, y into the building (south-east), z = world height. The building is symmetrical about x = AX; `d` below is the
distance from that axis. Roof, eaves, terrace and stairs from the 2018 lidar; the walls from photographs solved together with it (poses/carlos-museum.json): 1-3 cm on the Quad
front, about 5 cm on the plaza front. Everything hangs on pink bands whose upper edges lie at 7.40, 5.20, 3.00 and 0.80."""
import json, os, sys
from contextlib import contextmanager
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from kit import *
from kit.walls import Facade

NAMES = {m["name"] for m in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "materials.json"), encoding="utf8"))}
first = lambda *n: next(q for q in n if q in NAMES)
W, ST, PK = first("marble_panel", "marble_white"), first("stone_panel", "limestone"), "marble_pink"                                  # white marble slabs, warm grey stone slabs, pink bands
TE, CO, PL, GU, SS = first("paint_teal", "paint_charcoal"), first("concrete_stained", "concrete_white"), "stucco_cream", "paint_cream", "aluminium"  # window metal, slabs, plaster, gutters, handrails

AX = .75
YW, YP, YR, YS, YB = -5.565, -8.13, -2.90, -7.615, -10.26       # Quad side: main wall, pavilions (front, back), stair walls, entrance block
PI, PO, MX, BH = 15.56, 20.78, 16.65, 4.21                      # pavilions (inner and outer wall), main block, entrance block: distances from the axis
YM, YV, WX, YC, BX = 10.97, 19.50, 8.44, 21.43, 4.17            # plaza side: main wall, wing (end, half width), centre bay (front, half width)
SOFFIT, TOP, EAVE = 11.20, 10.89, 11.49                         # underside of the eaves, upper edge of the marble, tiles at the eave
BANDS = (7.40, 5.20, 3.00, .80); BT = .265; ROW = .9675; SLAB = 1.71
FLOOR, TERR = .83, 7.38                                         # floor behind the Quad entrance, terrace over it
PLAZA = -3.28
SLOPE = .504                                                    # stair walls: rise per metre
wall_top = lambda d: 1.347 + (15.576 - d) * SLOPE


# ---------------------------------------------------------------------------------------------- slabs with their joints where the photographs show them
class Slabs(Facade):
    """A wall whose slab joints fall on given places. `plan`: (z0, z1, height of a row, number of the lowest row, u of a joint in the even rows, length of a slab)."""
    plan = (); live = False
    def build(self, l):
        self.live = True
        try: super().build(l)
        finally: self.live = False
    @contextmanager
    def on(self, u=0.0, z=0.0, y=0.0):
        with super().on(u, z, y) as p: yield _Skin(p, self) if self.live and not u and not z and not y else p
    def lay(self, P, mat):
        P = np.asarray(P, float); m = P[:, 1].mean(); q = P.copy(); q[:, 0] -= self.u0
        if mat == PK: k = next((k for k, t in enumerate(BANDS) if t - BT - .02 < m < t + .02), None); return P if k is None else np.c_[q[:, 0] + 3.1 * k, (P[:, 1] - BANDS[k] + BT) + 1.6 * (k + 1) + .7]
        if mat not in (W, ST): return P
        for z0, z1, h, r, u, L in self.plan:
            if z0 - 1e-3 <= m <= z1 + 1e-3: return np.c_[(P[:, 0] - u) * 1.75 / L - self.u0, ((P[:, 1] - z0) / h + r) * .9733]
        return P


class _Skin:
    """Stands in for the drawing frame while a wall builds its surface: the flat stone gets its own layout, everything else passes through."""
    def __init__(self, p, f): self.p, self.f = p, f
    def __getattr__(self, k): return getattr(self.p, k)
    def emit(self, xyz, T, N, uv, mat, tint=None, seed=None, lod=ALL): return self.p.emit(xyz, T, N, self.f.lay(uv, mat), mat, tint, seed, lod)


def slabs(f, u, L=SLAB, foot=-9.0, upper=True, tall=1.1617):
    """Courses of the building: two rows between the bands, three above the uppermost one; u = a joint of the upper row in every storey."""
    f.__class__ = Slabs; f.plan = [(BANDS[0], 13, tall, 0, u, L)] if upper else [(BANDS[0], 13, tall, 0, u, L)]
    f.plan += [(b, a - BT, (a - BT - b) / 2, 1, u, L) for a, b in zip(BANDS[:-1], BANDS[1:])] + [(foot, BANDS[-1] - BT, ROW, -int(np.ceil((BANDS[-1] - BT - foot) / ROW)) % 2, u, L)]
    if foot > -8: z0, z1, h, r, u, L = f.plan.pop(); n = int(np.ceil((z1 - foot) / ROW)); f.plan.append((z1 - n * ROW, z1, ROW, n % 2, u, L))
    return f


def banded(w, mat, base, bands=BANDS):
    """Pink bands flush with the wall and the pink base course on all sides of a run."""
    for t in bands: w.zone(t - BT, t, PK)
    w.zone(-9, base, PK); return w


# ---------------------------------------------------------------------------------------------- windows
bars = dict(frame=.055, mat=TE)
BIG = Window(2.34, 3.475, Fixed(2, 3, stile=.03, muntin=.055), depth=.22, use="hall", **bars)
TALL = Window(1.15, 3.475, Fixed(1, 3, stile=.03, muntin=.055), depth=.18, use="hall", **bars)
SQF = (P.flat(.283, .006), PK)
SQ = Window(1.276, 1.29, Fixed(2, 2, stile=.03, muntin=.05), depth=.17, use="hall", surround=SQF, sill=dict(h=.265, out=.045, ext=.283, mat=PK), **bars)
FOUR = Window(1.29, 1.29, Fixed(2, 2, stile=.03, muntin=.05), depth=.17, use="hall", **bars)
GD = Door(1.32, 3.14, leaves=2, leaf=Leaf("g", (), stile=.09, kick=.12, muntins=(2, 5), hardware=False, hmat=SS), frame=.05, mat=TE, depth=.28, use="hall", surround=(P.flat(.32, .006), PK), reader=False)


def hull(b):
    """Main block with its two pavilions and the wing toward the plaza: one run of walls."""
    X = lambda d: AX + d
    ring = [(X(-PO), YP), (X(-PI), YP), (X(-PI), YW), (X(PI), YW), (X(PI), YP), (X(PO), YP), (X(PO), YR), (X(MX), YR), (X(MX), YM), (X(WX), YM), (X(WX), YV), (X(-WX), YV), (X(-WX), YM), (X(-MX), YM), (X(-MX), YR), (X(-PO), YR)]
    w = b.walls(ring, z1=SOFFIT, mat=ST, name="main"); F = dict(zip("NF NI MAIN SI SF SO SR MS RS WS WE WN RN MN NR NO".split(), w))
    banded(w, ST, .80); white = "NF NI MAIN SI SF SO SR NR NO".split()
    for k, f in F.items():
        f.zone(TOP, 12, PL)
        if k in white:
            for z0, z1 in ((-9, .80 - BT), (.80, TOP)): pass
            f.run._zones, f._zones = f.run._zones, f._zones
    for k in white:
        f = F[k]; z = [.80] + [q for t in BANDS[::-1][1:] for q in (t - BT, t)] + [TOP]
        for a, c in zip(z[0::2], z[1::2]): f.zone(a, c, W)
    for k in ("RS", "WS", "WE", "WN", "RN", "MN", "MS"):                       # the plaza side stands a storey lower: band at .80, slabs, base just above the pavement
        f = F[k]; f.zone(-9, .80 - BT, ST); f.zone(-9, -2.985, PK)
    for k, f in F.items(): slabs(f, f.L / 2, foot=-2.985 if k in ("RS", "WS", "WE", "WN", "RN", "MN", "MS") else -9.0)
    u = lambda f, d: f.u_of(X(d), f.a[1])
    m = F["MAIN"]; m.plan = [(z0, z1, h, r if z0 < 7 else 0, u(m, 9.84), L) for z0, z1, h, r, _, L in m.plan]
    for s in (-1, 1):
        for d in (6.43, 9.84, 13.27): m.put(BIG, u(m, s * d), BANDS[0])
        for d in (9.84, 13.27): m.put(SQ, u(m, s * d), BANDS[1])
        F["NF" if s < 0 else "SF"].put(SQ, 2.61, BANDS[1])
    for k in ("NO", "SO"): F[k].put(SQ, F[k].L / 2, BANDS[1])
    F["NR"].put(SQ, F["NR"].L - 2.05, BANDS[1])
    # ---- plaza side
    for k, s in (("RS", 1), ("RN", -1)):
        f = F[k]
        for d in (9.95, 12.60, 15.25):
            q = u(f, s * d); f.put(TALL, q, BANDS[0]); f.put(SQ, q, BANDS[1])
            f.put(GD, q, PLAZA + .13)
    e = F["WE"]
    for s in (-1, 1): e.put(SQ, u(e, s * 6.31), BANDS[1]); e.put(Panel(1.29, 3.13, "shadow_void", .22, reveal=PK, surround=(P.flat(.322, .006), PK)), u(e, s * 6.31), -3.28)
    # ---- north-east side: four tall windows with small ones below
    n = F["MN"]
    for y in (7.9, 5.1, 2.3, -.5): q = n.u_of(n.a[0], y); n.put(TALL, q, BANDS[0]); n.put(SQ, q, BANDS[1])
    return w, F


def roof(b, w):
    o = .80 - .10; X = lambda d: AX + d
    r = b.roof(walls=w, overhang=o, z=EAVE + .10 * .36, pitch=20, mat="roof_tile")
    r.eaves(w, slope=False, drop=r.z - SOFFIT, mat=PL, fascia=Profile(-.03, -.02).to(0, -.02).to(0, .02).to(-.03, .02), fascia_mat=GU)
    g = Profile().by(.03).by(0, .02).by(.035).by(0, .10).by(.035).by(0, .115).by(-.02).by(0, .02).back(); r.gutter(g, GU, drop=EAVE + .036 - SOFFIT - .02)
    return r


def block(b):
    """Entrance block on the Quad with its terrace, the pergola above and the stair walls at both sides."""
    X = lambda d: AX + d
    w = b.walls([(X(-BH), YW), (X(-BH), YB), (X(BH), YB), (X(BH), YW)], z1=BANDS[0], mat=W, closed=False, name="block"); banded(w, W, .80)
    L, F, R = w
    for f in w: slabs(f, f.L / 2)
    n = F.recess(Void(4.46, 4.38, depth=2.47), F.L / 2, FLOOR); n.zone(-9, 9, W)
    for t in BANDS[1:3]: n.zone(t - BT, t, PK)
    n.put(Door(1.92, 3.42, leaves=2, leaf=Leaf("gggg", (.25, .5, .75), stile=.14, kick=.16, handle="long", hmat=SS, plate=False), frame=.05, mat=TE, depth=.12, use="lobby", surround=(P.flat(.325, .01), PK), button=True), n.L / 2, FLOOR)
    b.poly([(X(-BH), YB, TERR), (X(BH), YB, TERR), (X(BH), YW, TERR), (X(-BH), YW, TERR)], "step_stone"); b.collide_quad((X(-BH), YB, TERR), (X(BH), YB, TERR), (X(BH), YW, TERR), (X(-BH), YW, TERR))
    b.poly([(X(-2.23), YB, FLOOR), (X(2.23), YB, FLOOR), (X(2.23), YB + 2.6, FLOOR), (X(-2.23), YB + 2.6, FLOOR)], "step_stone"); b.collide_quad((X(-2.23), YB, FLOOR), (X(2.23), YB, FLOOR), (X(2.23), YB + 2.6, FLOOR), (X(-2.23), YB + 2.6, FLOOR))
    with b.at(X(0), YB, FLOOR) as p: p.steps(2.2, 4, rise=.155, run=.32, mat="step_stone", landing=.25, cheeks=dict(w=.95, h=.0, mat=PK))
    with F.on(F.L / 2, 0) as p: p.letters("MICHAEL C. CARLOS", .27, "bronze_dark", z=6.33); p.letters("MUSEUM", .27, "bronze_dark", z=5.90)
    # ---- pergola
    a, yf, yb = 4.213, -10.28, -7.62
    for z0, z1 in ((8.40, 8.645), (9.64, 9.897), (10.89, 11.133)):
        b.extrude([(X(-a), yf), (X(a), yf), (X(a), yb), (X(a - 1.53), yb), (X(a - 1.53), yf + 1.05), (X(1.53 - a), yf + 1.05), (X(1.53 - a), yb), (X(-a), yb)], z0, z1, CO, bottom=True, collide=False)
    for z0, z1 in ((TERR, 8.40), (8.645, 9.64), (9.897, 10.89)):
        for d, y in [(k * 1.605, -9.76) for k in range(-2, 3)] + [(s * 3.21, -8.155) for s in (-1, 1)]:
            with b.at(X(d), y, z0) as p: p.revolve(Profile(.29, 0).to(.29, z1 - z0), CO, n=(24, 12, 6), caps=False)
    # ---- stair walls
    for s in (-1, 1):
        q = [(X(-PI), YS), (X(-BH), YS)] if s < 0 else [(X(BH), YS), (X(PI), YS)]; zs = [wall_top(PI), wall_top(BH)][::s * -1]
        v = b.walls(q, z1=min(zs), mat=W, closed=False, name=f"stair{s}", thick=.40, inner=W); banded(v, W, .80); f = v[0]; f.gable((0, zs[0]), (f.L, zs[1])); slabs(f, f.L / 2)
        x0, x1 = q[0][0], q[1][0]; b.quad((x0, YS, zs[0]), (x1, YS, zs[1]), (x1, YS + .40, zs[1]), (x0, YS + .40, zs[0]), W)
    return w


def bay(b):
    """Centre bay toward the plaza: triangular portal, tablet, four windows and the closed version of the pergola."""
    X = lambda d: AX + d
    w = b.walls([(X(BX), YV), (X(BX), YC), (X(-BX), YC), (X(-BX), YV)], z1=BANDS[0] - .06, mat=W, closed=False, name="bay")
    for t in BANDS[1:]: w.zone(t - BT, t, PK)
    w.zone(-9, -2.985, PK); E = w[1]
    for f in w: slabs(f, f.L / 2, foot=-2.985)
    for d in (-2.414, -.805, .805, 2.414): E.put(FOUR, E.L / 2 + d, BANDS[1])
    n = E.recess(Void(5.75, 3.47, shape=[(-2.875, 0), (2.875, 0), (0, 3.47)], depth=2.6), E.L / 2, -3.26); n.zone(-9, 9, W)
    with E.on(E.L / 2, 0) as p: p.letters("MICHAEL C. CARLOS", .27, "bronze_dark", z=1.90); p.letters("MUSEUM", .27, "bronze_dark", z=1.47)
    for z0, z1, e, a in ((BANDS[0] - BT, BANDS[0], .19, 4.18), (8.36, 8.62, .15, 4.15), (9.605, 9.86, .15, 4.15), (10.83, 11.17, .15, 4.16)):
        b.box(X(-a), X(a), YV - 1.0, YC + e, z0, z1, PK if z0 < 8 else ST)
    b.box(X(-3.95), X(3.95), YV - 1.0, YC - .12, 7.40, 10.9, ST, skip="TD")
    return w


def link(b):
    """Flat link to Carlos Hall."""
    x0, x1, y0, y1 = AX + MX, 27.35, -3.95, 9.97; w = b.walls([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z1=11.12, mat=ST, name="link"); banded(w, ST, .8, ())
    w[1].skip = w[3].skip = True; b.flat_roof([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 10.95, "roof_membrane", parapet=.17)


def build():
    b = Building("carlos-museum", "Michael C. Carlos Museum", osm=["way/51284602"], origin=(12, -34), angle=216.1, floors=(-3.28, .83, 7.38))
    w, F = hull(b); roof(b, w); block(b); bay(b); link(b); return b


if __name__ == "__main__": build().save(check="--check" in sys.argv)
