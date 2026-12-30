"""Harris Hall (a nurses' home of about 1929), Emory no. 3070, OSM way/41169863.

Frame: x to the right (north) along the front on Clifton Road, y into the building (west), z = world height. x = 0 is the axis of the door, y = 0 the face of the
centre block. Roofs from the 2018 lidar (3 cm); front from seven photographs solved together with the roof planes (poses/harris.json, 1 to 2 px: 2 to 5 cm);
south end, link and rear wing's end from photograph 011 (10 cm). North end, west side and north court are inferred, see the notes."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from kit import *

W, TILE, DK, PW, PK, IRON, LEAD, MEM = "stucco_white", "roof_tile", "paint_umber", "paint_white", "marble_pink", "paint_black", "roof_metal", "roof_tpo"
T30 = np.tan(np.radians(30))
AXES = (3.94, 7.72, 10.24, 12.76, 15.28, 17.80, 20.32)      # window axes left and right of the door
HOODED, PANELLED = (3.94, 7.72, 15.28, 20.32), (3.94, 7.72, 15.28, 17.80, 20.32)
Y = lambda x: 0 if abs(x) < 9.03 else (.54 if abs(x) < 13.83 else .22)   # face of the front at x

# ---- mouldings, (out, up) from the wall
BELT = Profile().by(.022).by(0, .045).by(.012).by(0, .05).cyma(.045, .07, True).by(.02).by(0, .05).to(0, .25)
STRING = Profile().by(.035).by(0, .04).to(.0, .06)
HOOD = Profile().by(.03).by(0, .03).cyma(.05, .045, True).by(.045).by(0, .045).by(.015).by(0, .025).to(0, .16)
SHELF = Profile().by(.05).by(0, .035).cyma(.06, .07, True).by(.055).by(0, .06).cyma(.04, .045).by(0, .02).to(0, .25)
SILL = Profile().by(.05).by(0, .03).curve(.045, .045, False, 2).by(0, .04).to(0, .12)
FOOTM = Profile().by(.045).by(0, .035).by(-.02, .03).back()
FRAME = Profile(.13, 0).to(.13, .028).to(.012, .028).to(0, .016).to(0, 0)                  # raised flat stucco frame round the windows
ARCHF = Profile(.115, 0).to(.115, .035).to(.085, .026).to(0, .022).to(0, 0)
ARCHIV = Profile(.215, 0).to(.215, .05).to(.185, .078).to(.165, .078).to(.15, .052).to(.07, .052).to(.06, .03).to(0, .03).to(0, 0)
AEDI = Profile(.24, 0).to(.24, .06).to(.20, .07).to(.19, .05).to(.055, .05).to(.05, .03).to(0, .03).to(0, 0)
RING = Profile(.15, 0).to(.15, .04).to(.12, .075).to(.09, .05).to(.04, .045).to(.03, .02).to(0, .02)
NICHE = Profile(.075, 0).to(.075, .02).to(.05, .04).to(.02, .03).to(0, .01).to(0, 0)
ENT = Profile().by(.035).by(0, .03).cyma(.03, .05, True).by(0, .02).to(.02, .105).by(0, .145).by(.02).cyma(.035, .045, True).to(.03, .30).torus(.2, .045, 4).by(.05).by(0, .13).cyma(.07, .05).back()
FRIEZE = lambda h: Profile().by(.03).by(0, .05).by(.02).by(0, h - .05).back()
GUTTER = Profile(.0, .02).to(.07, 0).to(.12, .03).to(.14, .13).to(.12, .13).to(0, .10); GUTTER.s = [False, True, True, False, False, False]
RAIL_C = Profile().by(.03).by(0, .03).cyma(.03, .03, True).by(.012).by(0, .05).to(0, .13)


TT = 224                                                                # tint of the tiles, a seventh lighter than the material: aerial photograph of 2025
def face(b, pts, n, mat, **k):
    """Polygon in space, turned round if it does not look towards n."""
    q = np.asarray(pts, float); m = np.cross(q, np.roll(q, -1, 0)).sum(0); b.poly([tuple(v) for v in (q if m @ np.asarray(n, float) > 0 else q[::-1])], mat, **k)
def ring(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


class LowFan(Fan):
    """Fan whose inner arch and rays start from the transom, below the springing line of the outer arch. r: inner arch in metres; rays: angles; through: the rays run to its centre."""
    def __init__(self, r, rays, through=False, **k): super().__init__(rings=(), spokes=(), **k); self.r, self.rays, self.through = r, rays, through
    def fine(self, p, cx, cz, R, y, c):
        from shapely.geometry import Polygon
        m, yb, s, r = c.muntin, y + .03, self.stilt, self.r; zb = cz - s; t = np.linspace(0, np.pi, 13); far = lambda a: -s * np.sin(a) * -1 + np.sqrt(R * R - (s * np.cos(a)) ** 2); A = [np.radians(a) for a in self.rays]
        p.marc(cx, zb, r, m, 0, 180, y + .004, yb, c.mat, n=7)
        for a in A: d0 = 0 if self.through else r; d1 = far(a); p.mbar(cx + np.cos(a) * d0, zb + np.sin(a) * d0, cx + np.cos(a) * d1, zb + np.sin(a) * d1, m, y + .008, yb, c.mat)
        out = Polygon([(cx - R, zb), (cx + R, zb)] + [(cx + np.cos(q) * R, cz + np.sin(q) * R) for q in t]).buffer(0); disc = Polygon([(cx + np.cos(q) * r, zb + np.sin(q) * r) for q in t]); cuts = [0] + A + [np.pi]
        for i, (a0, a1) in enumerate(zip(cuts[:-1], cuts[1:])):
            wedge = Polygon([(cx, zb)] + [(cx + np.cos(q) * 3, zb + np.sin(q) * 3) for q in np.linspace(a0, a1, 5)])
            for g in [wedge.intersection(out.difference(disc))] + ([wedge.intersection(disc)] if self.through else []):
                for q in getattr(g, "geoms", [g]):
                    if q.geom_type == "Polygon" and q.area > 1e-4: v = np.array(q.exterior.coords)[:-1]; p.pane(v if q.exterior.is_ccw else v[::-1], yb, c.glass, k=i * 2.7)
        if not self.through: p.pane(np.array(disc.exterior.coords)[:-1], yb, c.glass, k=5)


class FarSash(Sash):
    """Six-over-six sash for the plain sides, where nobody comes close: one pane of glass per sash, bars drawn flat."""
    def fine(self, p, x0, x1, z0, z1, y, c):
        s = .042; q = lambda a, b, d, e, o: p.quad((a, y - o, d), (b, y - o, d), (b, y - o, e), (a, y - o, e), c.mat, lod=FINE); zm = (z0 + z1) / 2; a, b = x0 + s, x1 - s; w = (b - a) / 3
        p.panes([x0, x1], [z0, zm, z1], y + .012, c.glass); p.frame(x0, x1, z0, z1, (s, s, .06, s), y - .001, y - .001, c.mat, lod=FINE); q(a, b, zm - .02, zm + .02, 0)
        for k in (1, 2): q(a + w * k - .011, a + w * k + .011, z0 + .06, z1 - s, -.002)
        for z in ((z0 + .06 + zm - .02) / 2, (z1 - s + zm + .02) / 2): q(a, b, z - .011, z + .011, -.003)


# ---- windows: deep white moulded frames, six over six
SIX = Sash(3, 2, 2, stile=.05, rail=.04)
white = dict(depth=.17, reveal=PW, frame=.075, mat=PW, sill=dict(h=.045, out=.035, ext=.02, mat=PW))
W3 = Window(1.01, 1.79, SIX, use="bedroom", **white)
W2 = Window(1.01, 1.76, SIX, use="office", **white)
W2C = Window(1.01, 1.46, SIX, use="office", **white)
W1 = Window(1.0, 2.23, SIX, shape="round", fan=LowFan(.145, (45, 90, 135), stilt=.12, bar=.03), use="office", segs=(10, 6, 4), **white)
FRENCH = Window(1.33, 3.545, Casement(2, 2, 5), div_z=[2.28], lights={(0, 1): Fixed(4, 1)}, mullion=.06, frame=.05, muntin=.028, shape="round", fan=LowFan(.33, (45, 135), True, stilt=.10, bar=.04), depth=.05, reveal=W, use="lobby", segs=(20, 8, 4))
DOOR = Door(1.47, 2.64, leaves=2, leaf=Leaf("gp", (.665,), stile=.095, kick=.12, muntins=(2, 4), handle="pull", hmat=IRON), mat=PW, frame=.045, depth=.15, reveal=PW, use="lobby")
CELLAR = Window(1.05, .42, Solid("metal_panel_light", .03), frame=.09, mat=PW, depth=.05, lod2=False)
plain = dict(depth=.13, frame=.05, mat=PW, extra=lambda p: p.box(-.49, .49, -.035, 0, -.07, 0, W, skip="B", lod=FINE, bevel=0))
R3 = Window(.90, 1.62, FarSash(3, 2, 2), use="bedroom", **plain)                                      # link and rear wing
R3N = Window(.90, 1.62, FarSash(3, 2, 2), use="office", **plain)                                       # back of the front wing, seen from the air
R1 = Window(.90, 1.30, FarSash(3, 1, 1), use="office", lod2=False, **plain)
for q in (W1, W2, W3, W2C, R3, R3N, R1, CELLAR): q.eased = False
FLUSH = Door(1.0, 2.45, leaves=1, leaf=Leaf("p", (1,), handle="knob", closer=True), mat=PW, frame=.05, depth=.08, use="stair", mark=False)


# ---------------------------------------------------------------------------------------------- balusters, balconies
def baluster(h, half=False):
    """Double-bellied baluster on a square block, h high in all."""
    p = Part(); k = (h - .08) / .52; g = Profile(.050, .08)
    for r, z in ((.031, .12), (.068, .215), (.034, .325), (.066, .445), (.031, .55), (.054, .60)) if not half else ((.031, .12), (.068, .215), (.033, .32), (.066, .44), (.031, .55), (.054, .60)): g.to(r, .08 + (z - .08) * k); g.s[-1] = True
    p.revolve(g, W, n=(6, 0, 0) if not half else (5, 0, 0), arc=(180, 360) if half else (0, 360), caps=False); p.box(-.052, .052, -.052, 0 if half else .052, 0, .08, W, skip="DBT" if half else "DT", lod=FINE, bevel=0)
    if not half: p.box(-.045, .045, -.045, .045, 0, h, W, skip="DTB", lod=(1,), bevel=0)
    return p


def rosette(p, x, z, r, y=0, petals=8, d=.03, lod=FINE):
    """Flat carved flower in the wall plane."""
    a = np.linspace(0, 2 * np.pi, 2 * petals + 1); G = np.array([[(x + np.cos(t) * q * r, y - (h if i % 2 else h * .25) * d, z + np.sin(t) * q * r) for q, h in ((.99, .0), (.86, .8), (.55, 1), (.26, .35))] for i, t in enumerate(a)])
    p.grid(G, W, sharp_u=list(range(1, 2 * petals, 1)), lod=lod); p.disc(x, y, z, r * .27, d * 1.1, W, 8, lod=lod, r1=r * .16)


def roundel(p, x, z, r, y=0):
    t = np.linspace(0, 2 * np.pi, 13)[:-1]; p.surround(np.c_[x + np.cos(t) * r * .72, z + np.sin(t) * r * .72], Profile(r * .28, 0).to(r * .2, .02).to(r * .08, .02).to(0, .004), W, closed=True, y=y, lod=FINE); p.disc(x, y, z, r * .5, .016, W, 8, r1=r * .2)


def balcony(b, hw, y1, z0, z1, zr, posts, groups, side, y0=0.0, x=0.0, edge=.10, pw=.25):
    """Slab z0..z1 with moulded edge, rail (top at zr) on fat balusters. hw: half width to the outer face of the rail, y1: its front face, posts and groups of
    balusters along the front: positions from the axis; side: number of balusters on each return; edge: how far the slab stands out below the rail."""
    B = baluster(zr - .15 - z1); g = .10; yc = y1 + g; D = z1 - z0
    with b.at(x, 0, 0) as p:
        base = [(-hw, y0), (-hw, y1), (hw, y1), (hw, y0)]
        p.sweep(base, Profile(edge - .09, 0).cyma(.05, D * .4, True).by(.015).by(0, D * .52).by(.0, .0).to(-.12, D), W, z=z0, min_out=(0, 0, 0), tol=(0, .02, .1)); e = edge - .025
        p.poly([(hw + e - .07, y0, z0), (hw + e - .07, y1 - e + .07, z0), (-hw - e + .07, y1 - e + .07, z0), (-hw - e + .07, y0, z0)][::-1] if False else [(-hw - e + .07, y0, z0), (hw + e - .07, y0, z0), (hw + e - .07, y1 - e + .07, z0), (-hw - e + .07, y1 - e + .07, z0)], W)
        p.poly([(-hw, y1, z1), (hw, y1, z1), (hw, y0, z1), (-hw, y0, z1)], W, tint=104)
        h, o = D * .52, e + .005; edge3 = [(-hw - o, y0), (-hw - o, y1 - o), (hw + o, y1 - o), (hw + o, y0)]                                    # black streaks of the rain
        for (xa, ya), (xc, yc_) in zip(edge3[:-1], edge3[1:]): L = float(np.hypot(xc - xa, yc_ - ya)); p.quad((xa, ya, z1 - h), (xc, yc_, z1 - h), (xc, yc_, z1), (xa, ya, z1), "concrete_stained", uv=[(0, -h), (L, -h), (L, 0), (0, 0)], tint=190, lod=MID)
        path = [(-hw + g, y0), (-hw + g, yc), (hw - g, yc), (hw - g, y0)]
        p.bar(path, .17, .07, W, z=zr - .115); p.bar(path, .24, .05, W, z=zr - .055); p.bar(path, .20, .03, W, z=zr - .015, lod=FINE)
        for q in posts:
            p.box(q - pw / 2, q + pw / 2, yc - .10, yc + .10, z1, zr - .15, W, skip="TD", lod=MID)
            if side is not None and pw > .2: roundel(p, q, (z1 + zr - .15) / 2, .09, y=yc - .10); p.frame(q - pw / 2 + .02, q + pw / 2 - .02, z1 + .03, zr - .18, .014, yc - .108, yc - .10, W, lod=FINE, outer=yc - .10)
        for xs in groups:
            for q in xs: p.put(B, q, yc, z1)
        for s in (-1, 1):
            for k in range(side): p.put(B, s * (hw - g), yc + .10 + (y0 - yc - .10) * (k + .5) / side, z1)
        p.shadow_box(-hw, hw, y1, y0, z0, z1)


def halves(a, c, n): return [a + (k + .5) * (c - a) / n for k in range(n)]


# ---------------------------------------------------------------------------------------------- ornament
def trophy(b, x, y, zs):
    """Plaster ornament: bow, oval, framed panel of pink mosaic, garland. zs: heights of bow, oval, panel (z0, z1), end of the garland, half width of the panel."""
    zb, zo, z0, z1, ze, hw, ro = zs; rope = lambda pts, r=.018: p.pipe([(q[0], -r * .6, q[1]) for q in pts], r, W, n=(5, 0, 0), lod=FINE)
    with b.at(x, y, 0) as p:
        t = np.linspace(0, 2 * np.pi, 15)[:-1]; o = np.c_[np.cos(t) * ro * .82, zo + np.sin(t) * ro]
        p.surround(o, Profile(.06, 0).to(.05, .035).to(.025, .045).to(0, .02), W, closed=True, lod=FINE); p.poly([(q[0], -.012, q[1]) for q in o], PK, lod=MID)
        for s in (-1, 1):                                                                                                                  # bow with two loops and a knot, hanging ribbons
            u = np.linspace(0, 2 * np.pi, 9); rope([(s * (.13 + .11 * np.cos(q + np.pi)), zb + .02 + .055 * np.sin(q) + .03 * np.cos(q + np.pi)) for q in u], .02); rope([(0, zb), (s * .09, zb - .10), (s * .06, zb - .17), (s * .14, zb - .22)], .016)
            rope([(s * ro * .7, zo + .02), (s * (ro + .12), zo + .06), (s * (ro + .20), zo - .01), (s * (ro + .30), zo + .05), (s * (ro + .36), zo + .01)], .016); p.disc(s * (ro + .30), 0, zo + .03, .035, .03, W, 6)
        p.disc(0, 0, zb, .05, .05, W, 8, r1=.03); zc = zo - ro
        for q, r in (((-.17, zc - .0), .045), ((-.10, zc - .07), .055), ((0, zc - .11), .065), ((.10, zc - .07), .055), ((.17, zc - .0), .045), ((0, zc - .19), .04)): p.disc(q[0], 0, q[1], r, r * .9, W, 7, r1=r * .45)
        p.surround([(-hw, z0), (hw, z0), (hw, z1), (-hw, z1)], Profile(.065, 0).to(.065, .03).to(.04, .045).to(.015, .03).to(0, .01), W, closed=True); p.quad((-hw, -.014, z0), (hw, -.014, z0), (hw, -.014, z1), (-hw, -.014, z1), PK, lod=MID)
        for s in (-1, 1): rope([(s * (hw + .06), z1 + .06), (s * (hw + .12), z1 + .02), (s * (hw + .08), (z0 + z1) / 2 + .1), (s * (hw + .12), (z0 + z1) / 2), (s * (hw + .08), (z0 + z1) / 2 - .1), (s * (hw + .12), z0 - .02), (s * (hw + .02), z0 - .07)], .018)
        for k in range(9): a = -1 + k / 4; p.disc(a * hw * .85, 0, z0 - .20 + .10 * a * a, .05 + .02 * (1 - a * a), .06, W, 7, r1=.03)                   # garland
        for s in (-1, 1): rope([(0, z0 - .27), (s * .05, (z0 + ze) / 2 - .1), (s * .02, ze + .08), (s * .09, ze)], .017)


def scrolls(p, z):
    """Broken scroll with an urn of flowers over the door, standing on z."""
    for s in (-1, 1):
        t = np.linspace(0, 1, 9); lo = [(.95 - .02 * q, z) for q in (0,)]; top = [(.94 - .62 * q, z + .035 + .215 * q ** 2.2) for q in t]; o = lo + top + [(.27, z + .225), (.24, z + .12), (.27, z)]
        o = [(s * a, c) for a, c in o]; ar = sum(a * d - c * e for (a, c), (e, d) in zip(o, o[1:] + o[:1])); p.plate(o if ar > 0 else o[::-1], .10, W)
        p.disc(s * .30, -.10, z + .115, .105, .025, W, 10, r1=.085); p.disc(s * .30, -.125, z + .115, .045, .02, W, 7, r1=.02); p.pipe([(s * a, -.10, c) for a, c in top], .018, W, n=(5, 0, 0), lod=FINE)
        p.disc(s * .90, -.10, z + .05, .04, .02, W, 7, r1=.02)
        for k in range(3): p.disc(s * (.44 + k * .035), -.10, z + .09 - .028 * k, .035, .03, W, 5, r1=.01)
    p.box(-.25, .25, -.13, 0, z, z + .24, W, skip="DB", lod=MID); p.box(-.03, .03, -.16, -.13, z + .02, z + .2, W, skip="B", lod=FINE); p.box(-.07, .07, -.15, -.13, z + .09, z + .13, W, skip="B", lod=FINE)
    with p.at(0, -.10, z + .26) as q:
        q.revolve(Profile(.07, 0).to(.05, .03).to(.06, .045).curve(.10, .12).to(.17, .20).to(.15, .20), W, n=(12, 6, 0)); rng = np.random.default_rng(7)
        for k in range(15): a = rng.uniform(0, 2 * np.pi); e = rng.uniform(.02, .15); q.revolve(Profile(.0, 0).to(.045, .02).to(.05, .05).to(.03, .08).to(0, .09), W, n=(6, 0, 0), lod=FINE) if False else q.put(BUD, np.cos(a) * e, np.sin(a) * e * .7, .17 + .13 * (1 - (e / .16) ** 2) + rng.uniform(-.01, .03))


def _bud(): p = Part(); g = Profile(0, 0); g.to(.040, .015); g.to(.048, .045); g.to(.03, .078); g.to(0, .088); g.s = [True] * len(g.p); p.revolve(g, W, n=(6, 0, 0), lod=FINE, caps=False); return p
BUD = _bud()


def console(b, x, y, z1, w=.31, h=.62, d=.17):
    """Scroll console with three grooves."""
    s = np.linspace(0, 1, 11); prof = [(0, 0)] + [(-(d * (1 - .72 * q) + .035 * np.sin(q * np.pi * 2)), -h * q) for q in s] + [(0, -h)]
    with b.at(x, y, z1) as p:
        p.slab(prof, -w / 2 + .012, w / 2 - .012, W, tol=(0, .02, .2), skip="")
        out = [(a - .022 if i not in (0, len(prof) - 1) else a, c) for i, (a, c) in enumerate(prof)]
        for k in range(4): c = -w / 2 + .035 + k * (w - .07) / 3; p.slab(out, c - .026, c + .026, W, lod=FINE)
        p.box(-w / 2 - .015, w / 2 + .015, -d - .05, 0, -.03, 0, W, skip="B", lod=MID); p.disc(0, -d * .28 - .02, -h + .03, .05, .02, W, 7, r1=.03)


def scroll_key(p, w0, w1, z0, z1, d0, d1):
    """Fluted scroll at the head of an arch: w0, d0 at the bottom, w1, d1 at the top."""
    n = 9; S = ((0, .55), (.06, .95), (.20, .92), (.42, .62), (.66, .72), (.86, 1), (1, 1)); xs = np.linspace(-.5, .5, n)
    G = np.array([[(x * (w0 + (w1 - w0) * t), -(d0 + (d1 - d0) * t) * k + (.018 if i % 2 else 0), z0 + (z1 - z0) * t) for t, k in S] for i, x in enumerate(xs)]); p.grid(G, W, lod=FINE)
    for l in ((1,),): p.quad(G[0, 0], G[-1, 0], G[-1, -1], G[0, -1], W, lod=l)
    for i, sx in ((0, -1), (-1, 1)):
        q = [tuple(v) for v in G[i]]; o = q + [(q[-1][0], 0, q[-1][2]), (q[0][0], 0, q[0][2])]; face(p, o, (sx, 0, 0), W, lod=MID)
    p.quad((-w0 / 2, 0, z0), (w0 / 2, 0, z0), tuple(G[-1, 0]), tuple(G[0, 0]), W, lod=FINE)


def bell_lantern(p):
    """Black lantern with a bell shaped hood, tapered glass, a block that holds it to the wall and a pin below; z = 0 at the rim of the hood."""
    y = -.17; q = [np.array([(sx * h, y + sy * h, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) for h, z in ((.052, -.22), (.088, 0))]
    with p.at(0, y, 0) as c: c.revolve(_soft(Profile(.138, 0), [(.075, .045), (.05, .09), (.032, .125), (.024, .15), (0, .158)]), IRON, n=(10, 6, 0), caps=False)
    p.poly([(np.cos(a) * .138, y + np.sin(a) * .138, 0) for a in -np.linspace(0, 2 * np.pi, 11)[:-1]], IRON)
    for k in range(4): p.quad(q[0][k], q[0][(k + 1) % 4], q[1][(k + 1) % 4], q[1][k], "lamp_glow", tint=70); p.bar([q[0][k], q[1][k]], .014, .014, IRON, lod=FINE)
    p.box(-.058, .058, y - .058, y + .058, -.24, -.215, IRON, lod=FINE); p.box(-.042, .042, y - .035, 0, -.37, -.235, IRON, skip="B"); p.box(-.007, .007, y - .007, y + .007, -.48, -.37, IRON, skip="T", lod=FINE); p.mark("light", 0, y, -.12, light="lantern")


# ---------------------------------------------------------------------------------------------- front wing
HEAD = [(.5, 8.51)] + [(.5 * np.cos(q), 10.24 + .5 * np.sin(q)) for q in np.linspace(0, np.pi, 11)] + [(-.5, 8.51)]                     # outline of the arched windows
FRONT = [(-21.75, .22), (-13.83, .22), (-13.83, .54), (-9.03, .54), (-9.03, 0), (9.03, 0), (9.03, .54), (13.83, .54), (13.83, .22), (21.75, .22), (21.75, 12.15), (13.83, 12.15), (13.83, 11.87), (-13.83, 11.87), (-13.83, 12.15), (-21.75, 12.15)]


def front_wing(b):
    w = b.walls(FRONT, z1=18.2, mat=W, name="front wing"); SP, _, SR, _, C, _, NR, _, NP, NE, NB, _, MB, _, SB, SE = w; c0 = 9.03; C.z1 = 18.86
    side = lambda x: C if abs(x) < 9.03 else ((NR if x > 0 else SR) if abs(x) < 13.83 else (NP if x > 0 else SP))
    put = lambda op, x, z, **k: side(x).put(op, side(x).u_of(x, 0), z, **k)
    C.gable((c0 - 3.42, 18.86), (c0 - 3.42, 20.95), (c0 + 3.42, 20.95), (c0 + 3.42, 18.86))
    belts = [f for f in w if f is not MB]; w.band(11.62, BELT, W, sides=belts, tol=(0, .05, .2), min_out=(0, 0, .3))
    for z in (8.26, 12.46, 15.57): w.band(z, STRING, W, sides=belts, lod=FINE, gaps=[(C, c0 - 3.0, c0 + 3.0)] if z < 15 else [(C, c0 - 3.0, c0 + 3.0)])
    w.band(18.15, FRIEZE(.36), DK, sides=[f for f in w if f is not C], tol=(0, .03, .3), min_out=(0, 0, .3)); w.band(18.32, FRIEZE(.50), DK, sides=[C], gaps=[(C, c0 - 2.88, c0 + 2.88)], tol=(0, .03, .3), min_out=(0, 0, .3))

    # -------- windows on Clifton Road
    BH = baluster(.60, True); under = Panel(1.08, .62, W, .10, lod2=False)
    for s in (-1, 1):
        for a in AXES:
            x = s * a; y = Y(x); put(W3, x, 15.76); put(W2, x, 12.66); put(W1, x, 8.51)
            with b.at(x, y, 0) as p:
                p.surround(HEAD, ARCHF, W, lod=FINE)
                p.surround([(.505, 15.62), (.505, 17.55), (-.505, 17.55), (-.505, 15.62)], FRAME, W, lod=FINE)
                if a != 17.80: p.surround([(.505, 12.52), (.505, 14.42), (-.505, 14.42), (-.505, 12.52)], FRAME, W, lod=FINE)
                for q in (-1, 1): p.box(q * .545 - .075, q * .545 + .075, -.055, 0, 10.08, 10.20, W, skip="B", lod=FINE)                                  # imposts of the arch
                if a in HOODED:
                    p.sweep([(-.70, 0), (-.70, -.001), (.70, -.001), (.70, 0)], HOOD, W, z=14.59, lod=ALL, min_out=(0, 0, .3), tol=(0, .02, .1))
                    for q in (-1, 1): p.slab([(0, 14.47), (0, 14.60), (-.11, 14.60), (-.11, 14.56), (-.045, 14.47)], q * .74 - .055, q * .74 + .055, W, lod=FINE)
                    p.sweep([(-.60, 0), (-.60, -.001), (.60, -.001), (.60, 0)], SILL, W, z=12.45, lod=FINE)
                if a in PANELLED:
                    p.sweep([(-.60, 0), (-.60, -.001), (.60, -.001), (.60, 0)], SILL, W, z=8.27, lod=FINE); p.sweep([(-.60, 0), (-.60, -.001), (.60, -.001), (.60, 0)], FOOTM, W, z=7.55, lod=FINE)
                for ok, z in ((a in HOODED, 11.86), (a in PANELLED, 7.63)):
                    if ok:
                        for q in (-.3675, -.1225, .1225, .3675): p.put(BH, q, .085, z)
            if a in HOODED: put(under, x, 11.855)
            if a in PANELLED: put(under, x, 7.625)
        x = s * 3.94; put(CELLAR, x, 6.72)
        # aedicule: arch on strips, scroll key, balcony on two brackets
        x = s * 17.80
        with b.at(x, .22, 0) as p:
            t = np.linspace(0, np.pi, 15); p.surround([(.73, 12.5)] + [(np.cos(q) * .73, 14.43 + np.sin(q) * .73) for q in t] + [(-.73, 12.5)], AEDI, W, lod=MID)
            for q in (-1, 1): p.sweep([(q * .85 - .125, 0), (q * .85 - .125, -.055), (q * .85 + .125, -.055), (q * .85 + .125, 0)], Profile().by(.012).by(0, .05).cyma(.03, .05, True).by(.01).by(0, .035).to(0, .16), W, z=14.31, lod=FINE)
            with p.at(0, -.02, 0) as q: scroll_key(q, .27, .40, 15.12, 15.52, .10, .17); q.box(-.235, .235, -.225, 0, 15.52, 15.575, W, skip="B", lod=MID)
        balcony(b, 1.10, -.53, 11.70, 11.88, 12.55, (-.99, .99), [halves(-.87, .87, 6)], 1, y0=.22, x=x, pw=.19)
        br = [(0, 0), (-.68, 0), (-.68, -.05), (-.66, -.12), (-.60, -.18), (-.51, -.215), (-.40, -.225), (-.33, -.24), (-.27, -.28), (-.235, -.34), (-.22, -.40), (-.18, -.43), (0, -.43)]
        for q in (-1, 1):
            with b.at(x + q * .90, .22, 11.71) as p: p.bracket(.24, .68, .43, W, outline=br)
        # second floor beside the axis, behind the long balcony
        x = s * 1.92; put(W2C, x, 12.83, use="lobby"); C.put(Panel(.92, .46, W, .03, lod2=False), C.u_of(x, 0), 12.0)
        with b.at(x, 0, 0) as p: p.surround([(.505, 11.9), (.505, 14.29), (-.505, 14.29), (-.505, 11.9)], FRAME, W)
        trophy(b, s * 5.83, 0, (18.12, 17.67, 16.60, 17.10, 16.05, .37, .19))
    trophy(b, 0, 0, (14.78, 14.30, 13.24, 13.65, 12.86, .35, .18))
    b.foot_ok(3, "cellar windows with grey panels beside the door block stand on the ground, photo harris/003", x=-3.94, y=0, r=1.5); b.foot_ok(3, "cellar windows, photo harris/003", x=3.94, y=0, r=1.5)

    # -------- loggia: three arches on coupled columns, French windows behind
    z0, zs, R = 14.93, 17.85, .665; t = np.linspace(0, np.pi, 17); arch = lambda c: [(c + np.cos(q) * R, zs - z0 + np.sin(q) * R) for q in t]
    shape = [(-2.83, 0), (2.83, 0), (2.83, zs - z0)] + arch(1.92) + arch(0) + arch(-1.92) + [(-2.83, zs - z0)]
    n = C.recess(Void(5.66, 3.585, shape=shape, depth=.5, passage=False), c0, z0); m = n.L / 2
    for k, x in enumerate((-1.92, 0, 1.92)):
        n.put(FRENCH, m + x, 14.97, floor=14.95, room=31); b.poly([(x + .6, -.012, 14.95), (x + .6, -.012, 17.9), (x + .36, -.012, 18.4), (x - .36, -.012, 18.4), (x - .6, -.012, 17.9), (x - .6, -.012, 14.95)], "glass_dark", lod=FAR)
        with b.at(x, 0, 0) as p:
            p.surround([(np.cos(q) * R, zs + np.sin(q) * R) for q in t], ARCHIV, W, lod=MID)
            with p.at(0, -.03, 0) as q: scroll_key(q, .25, .40, 18.53, 18.96, .10, .18); q.box(-.235, .235, -.235, 0, 19.0, 19.05, W, skip="B", lod=MID); q.box(-.20, .20, -.20, 0, 18.955, 19.0, W, skip="BT", lod=FINE)
    COL = Part(); h = zs - z0; COL.revolve(Profile(.135, .09).to(.15, .11).to(.15, .13).to(.125, .16).to(.114, .19).to(.112, h * .4).to(.098, h - .20).to(.112, h - .185).to(.112, h - .165).to(.098, h - .155).to(.098, h - .115).to(.145, h - .06), W, n=(8, 5, 0), caps=False, tol=(0, .03, .1))
    COL.box(-.155, .155, -.155, .155, 0, .09, W, skip="D", lod=FINE, bevel=0); COL.box(-.158, .158, -.158, .158, h - .06, h, W, skip="T", lod=MID, bevel=0)
    for x in (-2.71, -1.13, -.79, .79, 1.13, 2.71): b.put(COL, x, .125, z0)
    for x in (-1.92, 1.92):
        C.put(Panel(.92, .92, PK, .05, shape="circle", segs=(12, 5, 4)), c0 + x, 19.74 - .46)
        with b.at(x, 0, 0) as p: v = np.linspace(0, 2 * np.pi, 25)[:-1]; p.surround(np.c_[np.cos(v) * .46, 19.74 + np.sin(v) * .46], RING, W, closed=True, lod=FINE)
    # upper balcony on four brackets
    balcony(b, 3.03, -.70, 14.75, 14.93, 15.75, (-2.87, -.96, .96, 2.87), [halves(-2.745, -1.085, 6), halves(-.835, .835, 6), halves(1.085, 2.745, 6)], 2)
    kn = [(0, 0), (-.62, 0), (-.62, -.09), (-.56, -.17), (-.44, -.24), (-.30, -.29), (-.20, -.36), (-.17, -.45), (0, -.45)]
    for x in (-2.87, -.96, .96, 2.87):
        with b.at(x, 0, 14.76) as p: p.bracket(.27, .62, .45, W, outline=kn)
    # long balcony over the entrance
    balcony(b, 3.15, -.80, 11.57, 11.79, 12.54, (-2.96, -1.08, 1.08, 2.96), [halves(-2.80, -1.22, 6), halves(-.92, .92, 7), halves(1.22, 2.80, 6)], 2, edge=.11)
    return w


def entrance(b, C):
    """Projecting bay with the door, two niches and four consoles under the long balcony."""
    c0 = 9.03; D = .38; C.put(Void(5.0, 3.9, depth=.02), c0, 7.0); w = C.pier(c0 - 2.97, c0 + 2.97, None, 11.57, D, top=False, name="entrance"); f = w.front_side; u = lambda x: 2.97 + x
    f.put(DOOR, u(0), 7.03)
    for s in (-1, 1): f.put(Niche(1.08, 2.32, surround=(NICHE, W), segs=(14, 6, 4)), u(s * 1.89), 8.37)
    br = [(f, u(x) - .155, u(x) + .155, .13) for x in (-2.65, -1.06, 1.06, 2.65)]
    w.band(10.87, ENT, W, sides=[f], breaks=br, tol=(0, .015, .1), min_out=(0, 0, .3)); w.band(10.87, ENT, W, sides=[w[0], w[2]], lod=MID)
    cuts = [-2.97] + [v for x in (-2.65, -1.06, 1.06, 2.65) for v in (x - .155, x + .155)] + [2.97]
    for k, (x0, x1) in enumerate(zip(cuts[:-1], cuts[1:])):
        o = .13 if k % 2 else 0
        with b.at(0, -D - o, 0) as p: p.dentils([(x0 + .02, 0), (x1 - .02, 0)], W, w=.055, h=.065, d=.05, step=.108, z=11.42, out=.085)
    for x in (-2.65, -1.06, 1.06, 2.65): console(b, x, -D, 10.86)
    with b.at(0, -D, 0) as p:
        for s in (-1, 1):
            p.box(s * 2.705 - .15, s * 2.705 + .15, -.05, 0, 6.3, 10.24, W, skip="BDT", lod=MID)                                       # outer strips
            x0, x1 = sorted((s * 1.24, s * 2.52)); p.box(x0, x1, -.06, 0, 6.3, 8.25, W, skip="BD", lod=MID)                                # pedestal of the niche
            q = [(x0, 0), (x0, -.06), (x1, -.06), (x1, 0)]; p.sweep(q, SILL, W, z=8.24, lod=MID); p.sweep(q, FOOTM, W, z=7.53, lod=MID)
            with p.at(s * 1.05, 0, 9.17) as r: bell_lantern(r)
        p.surround([(.735, 6.98), (.735, 9.67), (-.735, 9.67), (-.735, 6.98)], Profile(.195, 0).to(.195, .05).to(.17, .06).to(.15, .045).to(.02, .045).to(0, .03).to(0, 0), W)
        p.sweep([(-.93, 0), (-.93, -.03), (.93, -.03), (.93, 0)], SHELF, W, z=9.84, min_out=(0, 0, 0), tol=(0, .02, .1)); p.box(-.96, .96, -.13, 0, 10.07, 10.165, W, skip="BD", lod=MID); scrolls(p, 10.165)
        p.box(1.0, 1.17, -.012, 0, 8.38, 8.66, PW, skip="B", lod=FINE); p.box(1.0, 1.17, -.014, -.012, 8.60, 8.66, "sign_dark", skip="B", lod=FINE)            # small plate beside the door
        p.disc(-1.08, 0, 8.52, .135, .012, "sign_dark", 14)
    g = lambda x, y: float(b.ground(x, y)) + .02; q = [(-1.35, -2.9, g(-1.35, -2.9)), (1.35, -2.9, g(1.35, -2.9)), (1.35, -D, 7.015), (-1.35, -D, 7.015)]; b.poly(q, "step_concrete"); b.collide_quad(*q)
    for i in (0, 1, 3): u, v = q[i], q[(i + 1) % 4]; b.quad((*u[:2], 6.5), (*v[:2], 6.5), v, u, "step_concrete")                                       # the walk rises to the door without a step


# ---------------------------------------------------------------------------------------------- roofs
def tile_ends(b, r, edge, gap):
    """Tile ends of a roof whose front eave (this edge) is interrupted for |x| < gap by the gable wall."""
    keep, quad = r.facets, b.quad; r.facets = [f for f in keep if f["e"] != edge]; r._tile_edges(3); r.facets = [f for f in keep if f["e"] == edge]
    b.quad = lambda A, B, C, D, *a, **k: [quad((x0, A[1], A[2]), (x1, B[1], B[2]), (x1, C[1], C[2]), (x0, D[1], D[2]), *a, **k) for x0, x1 in ((A[0], -gap), (gap, B[0]))]; r._tile_edges(3); b.quad = quad; r.facets = keep


def board(drop=.10):
    """Board that closes the edge of the eaves, 6 mm behind the band under the tile ends: in one plane the two flicker."""
    return Profile(-.026, -drop - .004).to(-.006, -drop - .004).to(-.006, -.004).to(-.026, -.004)


def two_tones(r):
    """The tint of this roof belongs to its tiles only, the flat top keeps the colour of its covering."""
    def draw():
        f, d, t = r.facets, r.decks, r.tint; r.decks = []; type(r)._surface(r); r.facets, r.decks, r.tint = [], d, None; type(r)._surface(r); r.facets, r.tint = f, t
    r._surface = draw


def roofs(b, w, link, rear):
    F = b.roof([(-22.17, -.178), (-13.43, -.178), (-13.43, .099), (13.43, .099), (13.43, -.178), (22.17, -.178), (22.17, 12.55), (13.43, 12.55), (13.43, 12.28), (-13.43, 12.28), (-13.43, 12.55), (-22.17, 12.55)], 18.39, stages=[stage(pitch=30, to=21.0)], deck=MEM, tint=TT, name="wing roof", tiles=False,
               holes=[[(-9.40, -1), (9.40, -1), (9.40, .70), (5.50, 4.60), (5.50, 7.74), (-5.50, 7.74), (-5.50, 4.60), (-9.40, .70)], [(-6.38, 13.5), (-6.38, 12.28), (-1.86, 7.76), (2.10, 7.76), (6.62, 12.28), (6.62, 13.5)]])
    two_tones(F)
    # the eave runs behind the gable wall: nothing of it may show in the loggia, so its edge board, gutter, rafters and tile ends stop at the centre block
    sweep, along = b.sweep, F.along; b.sweep = lambda *a, **k: None; F.along = lambda *a, **k: (q for q in along(*a, **k) if q[0] != 2 or abs(q[1][0]) > 9.3)
    F.eaves(w, drop=.10, mat=DK); b.sweep = sweep; F.rafters(w, step=.6, w=.11, h=.09, tail="square", ends=.35, inset=.05, mat=DK, lod=FINE, edges=(0, 2, 4, 5, 11)); r = [tuple(q) for q in F.ring]; path = [(9.06, .099)] + r[3:] + r[:3] + [(-9.06, .099)]
    b.sweep(path, Profile(-.02, -.10).to(0, -.10).to(0, -.045).to(-.02, -.045), DK, z=18.39, min_out=(0, 0, 0), tol=(0, .02, .1)); b.sweep(path, GUTTER, DK, z=18.37 - GUTTER.height, lod=MID, min_out=(0, .04, .3)); tile_ends(b, F, 2, 9.06)
    for a, c in (((-19.55 + 1.9, 4.35), (-5.5, 4.62)), ((5.5, 4.62), (17.65, 4.35)), ((-17.65, 8.03), (-5.5, 7.76)), ((5.5, 7.76), (17.65, 8.03))): F._cap((*a, 21.0), (*c, 21.0), piece=1.2)
    for x in (-17.65, 17.65): F._cap((x, 4.35, 21.0), (x, 8.03, 21.0), piece=1.2)
    # centre block: its front eave stops at the gable wall with a little hipped return
    att = [(3.36, 0), (3.36, 3.3), (0, 5.55), (-3.36, 3.3), (-3.36, 0)]
    K = b.roof([(-9.42, -.387), (9.42, -.387), (9.42, 11.68), (-9.42, 11.68)], 18.74, 30, tint=TT, name="centre roof", holes=[[(9.8, .75), (9.45, .75), (5.53, 4.65), (5.53, 7.79), (-5.53, 7.79), (-5.53, 4.65), (-9.45, .75), (-9.8, .75), (-9.8, 12.2), (9.8, 12.2)],
               [(2.87, -.8), (2.87, -.387), (3.257, 0)] + att + [(-3.257, 0), (-2.87, -.387), (-2.87, -.8)], [(-2.0, 8.0), (.12, 5.79), (2.25, 8.0)]], tiles=False)
    tile_ends(b, K, 0, 2.87)
    for s in (-1, 1):
        A, B, H = (s * 2.87, -.387, 18.74), (s * 2.87, 0, 18.74), (s * 3.257, 0, 18.963); face(b, [A, B, H], (-s, 0, 1), TILE, tint=TT); K._cap(A, H, r=.09, piece=.28); q = lambda x, y, z: (s * x, y, z)
        face(b, [q(2.87, -.387, 18.64), q(9.42, -.387, 18.64), q(9.03, 0, 18.863), q(2.87, 0, 18.863)], (0, 0, -1), DK); face(b, [q(9.42, -.387, 18.64), q(9.42, .72, 18.64), q(9.03, .72, 18.863), q(9.03, 0, 18.863)], (0, 0, -1), DK)
        path = [q(2.87, 0, 0), q(2.87, -.387, 0), q(9.42, -.387, 0), q(9.42, .72, 0)]; path = [v[:2] for v in (path if s > 0 else path[::-1])]
        b.sweep(path, board(), DK, z=18.74, min_out=(0, 0, 0)); b.sweep(path, GUTTER, DK, z=18.59, lod=MID)
        for x in np.arange(3.6, 9.2, .6): b.slab([(-.34, 18.665), (.02, 18.873), (.02, 18.783), (-.34, 18.575)], s * x - .055, s * x + .055, DK, lod=FINE)
    # attic behind the gable, then the pediment with its own tiles
    g = b.walls([(-3.42, 3.2), (-3.42, .0)], 20.9, 18.6, W, closed=False, shadow=False, collide=False, name="attic", below=0); b.walls([(3.42, .0), (3.42, 3.2)], 20.9, 18.6, W, closed=False, shadow=False, collide=False, name="attic", below=0)
    A = b.roof([(-3.74, .75), (3.74, .75), (3.74, 5.7), (-3.74, 5.7)], 22.2 - .39 * 3.74, float(np.degrees(np.arctan(.39))), gables=[0, 2], tint=TT, name="attic roof", holes=[[(3.9, 2.98), (3.9, 5.8), (0, 5.8), (0, 5.62)], [(-3.9, 2.98), (0, 5.62), (0, 5.8), (-3.9, 5.8)]]); A.eaves(ring(-3.42, .5, 3.42, 5.9), drop=.09, mat=DK, fascia=board(.09))
    pediment(b)
    # link and rear wing
    L = b.roof([(-6.41, 5.7), (6.65, 5.7), (6.65, 36.4), (-6.41, 36.4)], 18.39, 30, gables=[0, 2], tint=TT, name="link roof", tiles=dict(seg=2), holes=[[(-6.8, 5.5), (.12, 5.72), (-6.41, 12.25), (-6.8, 12.25)], [(7.0, 5.5), (7.0, 12.25), (6.65, 12.25), (.12, 5.72)]])
    L.eaves(ring(-6.01, 5, 6.25, 37), drop=.10, mat=DK, fascia=board())
    for x, d in ((6.65, -1), (-6.41, 1)):
        for y in np.arange(12.7, 35.3, .6):
            with b.at(x, y, 18.29, rot=90 if d < 0 else -90) as p: [p.quad(*q, DK, lod=FINE) for q in (((-.055, .05, -.06), (-.055, .42, .153), (.055, .42, .153), (.055, .05, -.06)), ((-.055, .05, -.06), (-.055, .05, .03), (-.055, .42, .243), (-.055, .42, .153)), ((.055, .05, -.06), (.055, .42, .153), (.055, .42, .243), (.055, .05, .03)), ((-.055, .05, -.06), (.055, .05, -.06), (.055, .05, .03), (-.055, .05, .03)))]
    L.carry([link[0], link[2]], .10)
    for x, d in ((6.65, 1), (-6.41, -1)): b.sweep([(x, 12.4), (x, 35.4)] if d > 0 else [(x, 35.4), (x, 12.4)], GUTTER, DK, z=18.27, lod=MID)
    R = b.roof([(-22.26, 35.06), (22.47, 35.06), (22.47, 48.21), (-22.26, 48.21)], 21.55, 30, tint=TT, name="rear roof", tiles=False, caps=False); keep = R.facets; R.facets = [f for f in keep if f["e"] == 0]; R._tile_edges(2); R.facets = keep; R.eaves(rear, drop=.10, mat=DK, fascia=board(), rafters=dict(step=.6, w=.11, h=.09, tail="square", ends=.35, inset=.05, lod=FINE, edges=(0, 1, 3))); R.gutter(GUTTER, DK, drop=.02)
    for k in ("ridge", "hip"):
        for a, c in R.lines()[k]: R._cap(a, c, piece=1.2)
    on_roofs(b, F, K, L, R)


def pediment(b):
    """Gable over the loggia: toothed dark cornice, white field, tiled verge, three finials."""
    s = .385; hw = 3.80; z = lambda x, top: top - s * abs(x)
    CORN = Profile().by(.05).by(0, .07).by(.03).by(0, .16).by(.24).by(0, .07).cyma(.05, .06).back()                                         # level cornice, 20.67 to 21.03
    b.sweep([(-3.42, .8), (-3.42, 0), (3.42, 0), (3.42, .8)], CORN, DK, z=20.67, min_out=(0, 0, 0), tol=(0, .02, .1))
    chev = lambda lo, hi, a: [(-a, z(a, lo)), (0, lo), (a, z(a, lo)), (a, z(a, hi)), (0, hi), (-a, z(a, hi))]
    with b.at(0, .02, 0) as p:
        face(p, [(-3.0, 0, 20.95), (3.0, 0, 20.95), (0, 0, 22.13)], (0, -1, 0), W)
        p.plate(chev(22.10, 22.42, 3.42), .10, DK, lod=ALL); p.plate(chev(22.40, 22.54, hw), .42, DK, lod=ALL)
        for q in (-1, 1):
            for k in range(12): x = q * (.16 + .285 * k); p.poly([(x - .05, -.36, z(x - .05, 22.24)), (x + .05, -.36, z(x + .05, 22.24)), (x + .05, -.36, z(x + .05, 22.41)), (x - .05, -.36, z(x - .05, 22.41))], DK, lod=FINE); [face(p, [(x + e, -.36, z(x + e, 22.24)), (x + e, -.10, z(x + e, 22.24)), (x + e, -.10, z(x + e, 22.41)), (x + e, -.36, z(x + e, 22.41))], (e, 0, 0), DK, lod=FINE) for e in (-.05, .05)]; face(p, [(x - .05, -.36, z(x - .05, 22.24)), (x + .05, -.36, z(x + .05, 22.24)), (x + .05, -.10, z(x + .05, 22.24)), (x - .05, -.10, z(x - .05, 22.24))], (0, 0, -1), DK, lod=FINE)
        for k in range(24): x = -3.335 + k * .29; p.box(x - .045, x + .045, -.29, -.08, 20.79, 20.89, DK, skip="BT", lod=FINE)
        for q in (-1, 1):
            face(p, [(q * hw, -.42, z(hw, 22.40)), (q * hw, .8, z(hw, 22.40)), (q * hw, .8, z(hw, 22.55)), (q * hw, -.42, z(hw, 22.55))], (q, 0, 0), DK); face(p, [(q * hw, -.42, z(hw, 22.40)), (q * hw, .8, z(hw, 22.40)), (q * 3.40, .8, z(3.40, 22.40)), (q * 3.40, -.42, z(3.40, 22.40))], (0, 0, -1), DK)
            face(p, [(q * 3.42, 0, 20.9), (q * 3.42, .8, 20.9), (q * 3.42, .8, z(3.42, 22.45)), (q * 3.42, 0, z(3.42, 22.45))], (q, 0, 0), DK)
        face(p, [(-3.6, .78, 20.7), (0, .78, 22.1), (3.6, .78, 20.7), (3.6, .78, z(3.6, 22.55)), (0, .78, 22.55), (-3.6, .78, z(3.6, 22.55))], (0, 1, 0), W)
    P = b.roof([(-3.83, -.41), (3.83, -.41), (3.83, .82), (-3.83, .82)], 22.57 - s * 3.83, float(np.degrees(np.arctan(s))), gables=[0, 2], tint=TT, name="pediment roof", shadow=False)
    for q in (-1, 1):                                                                                                                     # verge: the tile courses seen from the front
        n = 12
        for k in range(n):
            x0, x1 = q * 3.83 * (1 - k / n), q * 3.83 * (1 - (k + 1) / n - .01); a, c = (x0, x1) if q < 0 else (x1, x0); up = lambda x, o: 22.57 - s * abs(x) + o; lo, hi = (.045, .012) if q < 0 else (.012, .045)
            b.poly([(a, -.43, up(a, -.045)), (c, -.43, up(c, -.045)), (c, -.43, up(c, hi)), (a, -.43, up(a, lo))], TILE, tint=TT, lod=FINE); face(b, [(a, -.43, up(a, lo)), (c, -.43, up(c, hi)), (c, -.33, up(c, hi)), (a, -.33, up(a, lo))], (0, 0, 1), TILE, tint=TT, lod=FINE)
    b.poly([(-.13, -.44, 22.52), (.13, -.44, 22.52), (.10, -.44, 22.66), (0, -.44, 22.72), (-.10, -.44, 22.66)], TILE, tint=TT, lod=FINE)
    b.shadow_box(-3.42, 3.42, 0, .8, 18.5, 21.2)
    # finials on pedestals
    def pedestal(x, y, zt, hw, foot):
        b.box(x - hw + .07, x + hw - .07, y - hw + .07, y + hw - .07, foot, zt - .14, W, skip="TD", lod=ALL, bevel=.01); b.sweep([(x - hw + .07, y - hw + .07), (x + hw - .07, y - hw + .07), (x + hw - .07, y + hw - .07), (x - hw + .07, y + hw - .07)], Profile().by(.02).by(0, .03).cyma(.04, .05, True).by(.01).by(0, .06).back(), W, z=zt - .14, closed=True, lod=MID); b.poly([(x - hw, y - hw, zt), (x + hw, y - hw, zt), (x + hw, y + hw, zt), (x - hw, y + hw, zt)], W, lod=ALL)
    soft = lambda pts: _soft(Profile(*pts[0]), pts[1:])
    for q in (-1, 1):
        pedestal(q * 3.13, .12, 21.86, .33, 21.1)
        with b.at(q * 3.13, .12, 21.86) as p: p.revolve(soft([(.16, 0), (.16, .03), (.09, .07), (.06, .13), (.055, .17), (.09, .20), (.14, .25), (.166, .335), (.14, .42), (.08, .475), (0, .50)]), W, n=(16, 8, 5), caps=False)
    pedestal(0, .12, 23.0, .35, 22.1)
    with b.at(0, .12, 23.0) as p: p.revolve(soft([(.20, 0), (.20, .04), (.13, .08), (.115, .12), (.20, .20), (.225, .30), (.17, .41), (.10, .46), (.11, .49), (.19, .56), (.26, .68), (.24, .80), (.13, .90), (.08, .95), (.07, 1.0), (.115, 1.05), (.115, 1.12), (.06, 1.18), (0, 1.20)]), W, n=(16, 8, 5), caps=False)
    # volutes beside the gable wall
    for q in (-1, 1):
        t = np.linspace(0, 1, 9); hollow = [(4.34 - .81 * v, 19.875 + .58 * v ** 2.1) for v in t]; o = [(3.42, 19.18), (4.34, 19.18), (4.60, 19.26), (4.695, 19.50), (4.62, 19.74)] + hollow + [(3.62, 20.60), (3.50, 20.66), (3.42, 20.62)]; o = [(q * a, c) for a, c in o]; o = o if q > 0 else o[::-1]
        with b.at(0, .30, 0) as p:
            p.plate(o, .29, W, lod=ALL); p.poly([(a, 0, c) for a, c in o][::-1], W, lod=MID); p.box(*sorted((q * 3.40, q * 4.62)), -.36, .06, 18.95, 19.19, LEAD, skip="DB", lod=MID)
        with b.at(q * 4.34, .01, 0) as p:
            u = np.linspace(0, 2 * np.pi, 19)[:-1]; p.surround(np.c_[np.cos(u) * .285, 19.52 + np.sin(u) * .285], Profile(.07, 0).to(.06, .035).to(.03, .045).to(0, .01), W, closed=True, lod=FINE); rosette(p, 0, 19.52, .27, d=.045)
        with b.at(q * 3.54, .01, 0) as p: p.disc(0, 0, 20.55, .095, .03, W, 9, r1=.08); p.disc(0, -.03, 20.55, .045, .02, W, 7, r1=.02)
        with b.at(0, .01, 0) as p: p.pipe([(q * a, 0, c - .015) for a, c in hollow], .022, W, n=(5, 0, 0), lod=FINE); p.pipe([(q * 3.50, 0, 20.40), (q * 3.50, 0, 19.25), (q * 4.02, 0, 19.25)], .012, W, n=(4, 0, 0), lod=FINE)


def _soft(g, pts):
    for q in pts: g.to(*q); g.s[-1] = True
    return g


def eyebrow(p, R=.66):
    """Half-round attic vent on a slope of 30 degrees: dark blades in a brown rim and a white lead apron (photo 012), pale metal cover that runs back into the slope (aerial photographs). Frame level, y into the slope."""
    for n, lod in ((10, FINE), (5, (1,))):
        t = np.linspace(0, np.pi, n + 1); o = [(np.cos(q) * R, 0, np.sin(q) * R) for q in t]; p.poly([(R, 0, -.03)] + o[1:-1] + [(-R, 0, -.03)], "louver", tint=60, lod=lod); r = R + .05
        p.grid(np.array([[(np.cos(q) * r, v, np.sin(q) * r) for v in (-.07, max(-.07, np.sin(q) * r / T30))] for q in t[::-1]]), "galvanized", tint=170, lod=lod)
    t = np.linspace(0, np.pi, 11); q3 = lambda k, a: (np.cos(t[k]) * a, -.07, np.sin(t[k]) * a)
    for k in range(10): p.quad(q3(k + 1, R), q3(k, R), q3(k, R + .05), q3(k + 1, R + .05), "bronze_brown", lod=FINE)
    z = lambda y: y * T30 + .035; p.quad((-.88, -.40, z(-.40)), (.88, -.40, z(-.40)), (.88, 0, z(0)), (-.88, 0, z(0)), PW, lod=MID)


def skylights(p, w=1.0, l=1.7, gap=.08):
    """Two flush skylights side by side: dark frames, a white lead apron below. x along the eave, y up the slope."""
    a, c, h, e = w + gap / 2, l / 2, .10, .075; X = [(-a + e, -gap / 2 - e), (gap / 2 + e, a - e)]
    for A, B in (((-a, -c), (a, -c)), ((a, -c), (a, c)), ((a, c), (-a, c)), ((-a, c), (-a, -c))): p.quad((*A, -.03), (*B, -.03), (*B, h), (*A, h), DK, lod=MID)
    for x0, x1, y0, y1 in ((-a, a, -c, -c + e), (-a, a, c - e, c), (-a, X[0][0], -c + e, c - e), (X[0][1], X[1][0], -c + e, c - e), (X[1][1], a, -c + e, c - e)): p.quad((x0, y0, h), (x1, y0, h), (x1, y1, h), (x0, y1, h), DK, lod=MID)
    for x0, x1 in X: p.quad((x0, -c + e, h), (x1, -c + e, h), (x1, c - e, h), (x0, c - e, h), "glass_frosted", lod=MID)
    p.quad((-a - .14, -c - .40, .035), (a + .14, -c - .40, .035), (a + .14, -c, .035), (-a - .14, -c, .035), PW, lod=MID)


def on_roofs(b, F, K, L, R):
    with b.at(-20.6, 6.07, 18.9) as p: p.box(-.48, .48, -.79, .79, -.4, 2.13, W, skip="DT", lod=ALL); p.box(-.56, .56, -.87, .87, 2.13, 2.27, W, lod=ALL)                                       # chimney on the south hip
    # pairs of skylights and half-round attic vents: places from the aerial photograph of 2025 (0.3 m), look from photo 012; what stands on the two white decks is in roofs/harris.json
    for x, y in ((3.75, 18.5), (3.75, 24.2), (3.75, 31.7), (-3.9, 13.1), (-3.9, 19.4), (-3.9, 25.1), (-3.9, 33.0)):
        with L.on(x, y) as p: skylights(p)
    for y in (12.6, 18.5, 24.2, 29.7):
        for x in (1.95, -1.75):
            with L.on(x, y, flat=True) as p: eyebrow(p)
    for x in (-13.4, -7.3, 6.9, 12.1):
        with F.on(x, 9.4, flat=True) as p: eyebrow(p)
    # white penthouse with its own tiled hip on the east slope of the rear wing
    w = b.walls(ring(-5.12, 37.52, .62, 41.12), 25.6, 22.4, W, name="penthouse", collide=False, below=0); r = b.roof(ring(-5.45, 37.2, .95, 41.45), 25.68, 24, tint=TT, name="penthouse roof", shadow=False, tiles=False); r.eaves(w, drop=.08, mat=DK)
    w[0].put(Window(1.6, .9, Louver()), 1.4, 24.3); w[0].put(Window(1.6, .9, Louver()), 4.35, 24.3)


# ---------------------------------------------------------------------------------------------- ends, link, rear wing
def ends(b, w):
    SE, NE = w[15], w[9]
    for f, s in ((SE, -1), (NE, 1)):
        u = lambda y: f.u_of(0, y)
        f.put(W3, u(9.6), 15.76); f.put(W2, u(9.6), 12.66); f.put(W1, u(9.7), 8.51); f.put(FLUSH, u(6.2), 15.0); f.put(FLUSH, u(6.2), 11.9)
        f.put(W3, u(3.1), 15.76); f.put(W2, u(3.1), 12.66); f.put(W1, u(3.1), 8.51)                                                     # second column: north end from the oblique photographs, the south end repeats it
        for y in (9.6, 3.1):
            with f.on(u(y)) as p: p.surround([(.505, 15.62), (.505, 17.55), (-.505, 17.55), (-.505, 15.62)], FRAME, W, lod=FINE); p.surround([(.505, 12.52), (.505, 14.42), (-.505, 14.42), (-.505, 12.52)], FRAME, W, lod=FINE)
        with f.on(u(5.35), 17.05) as p: p.wall_light("flood")
        with f.on(u(.70)) as p: p.downpipe(4.3 if s > 0 else 5.9, 18.2, mat=DK, r=.055, off=.09, head=False, jog=(12.0, .09))
    # side door at the end of the covered walk from Thomas Hall
    z = 5.33; SE.put(Door(1.05, 2.15, leaves=1, leaf=Leaf("gp", (.45,), handle="lever"), mat=PW, frame=.05, depth=.12, use="lobby"), SE.u_of(0, 6.75), z)
    b.box(-23.65, -21.75, 5.95, 7.65, z - .5, z - .015, "walk_concrete", skip="DR", lod=MID, bevel=0); b.collide_quad((-23.65, 5.95, z - .015), (-21.75, 5.95, z - .015), (-21.75, 7.65, z - .015), (-23.65, 7.65, z - .015))
    with SE.on(SE.u_of(0, 7.65), z + 2.0) as p: p.wall_light("pack")
    b.note("Harris Hall: the side door at the end of the covered walk from Thomas Hall is assumed; no photograph shows it.")
    fire_stair(b, -1, 13.62, 10.5); fire_stair(b, 1, 13.0, 9.5)
    for x in (-9.17, 9.17):
        with b.at(x, .54, 0) as p: p.downpipe(6.3 if x < 0 else 5.6, 18.2, mat=DK, r=.055, off=.09, head=False, jog=(12.0, .09))
    # back of the front wing: plain windows, seen from the courts and from the air
    for f, xs in ((w[14], (-20.32, -15.28)), (w[10], (20.32, 15.28)), (w[12], (-12.76, -10.24, -7.4, 7.4, 10.24, 12.76))):
        for x in xs:
            for z in (15.98, 12.99, 8.96, 6.04): f.put(R3N, f.u_of(x, 0), z)
    b.note("Harris Hall: window columns on the back of the front wing are read from the 2025 aerial photograph north of the link and mirrored south of it."); b.note("Harris Hall: the second window column of the south end is taken from the north end (oblique photographs), the doors of the north end from the south end; a black steel fire stair is visible there from the road (photo 002), its lower part is assumed.")


def fire_stair(b, s, zB, zD):
    """Black steel stair on the end of the front wing: from the doors straight out and back again, the last flight along the wall. s = -1 south, 1 north."""
    X = 21.75; P = lambda y, d, z: (s * (X + d), y, z)
    def deck(y0, y1, d0, d1, z): x0, x1 = sorted((s * (X + d0), s * (X + d1))); b.box(x0, x1, y0, y1, z - .16, z, IRON, lod=MID)
    def flight(y0, y1, d0, z0, d1, z1):
        n = max(3, int(round((z0 - z1) / .19)))
        for y in (y0 + .02, y1 - .02): b.bar([P(y, d0, z0 - .12), P(y, d1, z1 - .12)], .04, .24, IRON, lod=MID)
        for k in range(1, n): d = d0 + (d1 - d0) * k / n; z = z0 + (z1 - z0) * k / n; h = abs(d1 - d0) / n / 2 + .01; x0, x1 = sorted((s * (X + d - h), s * (X + d + h))); b.box(x0, x1, y0 + .04, y1 - .04, z - .03, z, IRON, lod=FINE)
        b.quad(*[P(*q) for q in ((y0, d0, z0 - .1), (y1, d0, z0 - .1), (y1, d1, z1 - .1), (y0, d1, z1 - .1))], IRON, lod=(1,)); b.quad(*[P(*q) for q in ((y0, d1, z1 - .1), (y1, d1, z1 - .1), (y1, d0, z0 - .1), (y0, d0, z0 - .1))], IRON, lod=(1,))
        for y in (y0 + .02, y1 - .02): rail([(y, d0, z0), (y, d1, z1)])
    def rail(pts, h=1.03):
        q = [np.array(P(*v), float) for v in pts]; up = np.array([0, 0, 1.0])
        b.bar([v + up * h for v in q], .035, .035, IRON, lod=FINE); b.bar([v + up * h * .52 for v in q], .025, .025, IRON, lod=FINE)
        for a, c in zip(q[:-1], q[1:]):
            n = max(1, int(round(np.linalg.norm(c - a) / 1.1)))
            for k in range(n + 1): v = a + (c - a) * k / n; b.pipe([v, v + up * h], .017, IRON, n=(3, 0, 0), caps=False, lod=FINE)
    deck(5.7, 6.85, 0, 1.0, 14.95); rail([(6.83, .05, 14.95), (6.83, 1.0, 14.95)]); rail([(5.72, .05, 14.95), (5.72, 1.0, 14.95)])
    for z0, zo, z1 in ((14.95, zB, 11.85), (11.85, zD, 8.75)):
        flight(5.8, 6.8, 1.0, z0, 3.0, zo); deck(4.65, 6.85, 3.0, 4.0, zo); rail([(6.83, 3.0, zo), (6.83, 3.98, zo), (4.67, 3.98, zo), (4.67, 3.0, zo)]); flight(4.7, 5.7, 3.0, zo, .95, z1); deck(4.65, 6.9 if z1 > 9 else 7.75, 0, 1.0, z1); rail([(4.67, .05, z1), (4.67, .95, z1)])
        if z1 > 9: rail([(6.88, .05, z1), (6.88, 1.0, z1)])
        else: rail([(5.75, .98, z1), (7.7, .98, z1)])
        for y, d in ((6.85, .98), (4.65, .98)): b.bar([P(y, .03, z1 - .75), P(y, .95, z1 - .14)], .06, .06, IRON, lod=MID)
    ye, ze = (11.7, 5.45) if s < 0 else (13.6, 2.9)
    for d in (.12, 1.0): b.bar([P(7.7, d, 8.63), P(ye, d, ze - .1)], .04, .26, IRON, lod=MID)
    n = int(round((8.75 - ze) / .19))
    for k in range(1, n): y = 7.7 + (ye - 7.7) * k / n; z = 8.75 + (ze - 8.75) * k / n; x0, x1 = sorted((s * (X + .14), s * (X + .98))); b.box(x0, x1, y - .14, y + .14, z - .03, z, IRON, lod=FINE)
    b.quad(*[P(*q) for q in ((7.7, .1, 8.6), (7.7, 1.0, 8.6), (ye, 1.0, ze - .1), (ye, .1, ze - .1))][::s], IRON, lod=(1,)); b.quad(*[P(*q) for q in ((7.7, .1, 8.6), (7.7, 1.0, 8.6), (ye, 1.0, ze - .1), (ye, .1, ze - .1))][::-s], IRON, lod=(1,))
    b.handrail([P(7.7, 1.0, 8.75), P(ye, 1.0, ze)], h=1.0, r=.02, mat=IRON, kind="pickets", spacing=.25, end=.25)
    # to walk on: decks and flights as floors, their railings as walls (a visitor may climb up to the top door and cannot fall off)
    def floor(y0, y1, d0, za, d1, zb): q = [P(y0, d0, za), P(y1, d0, za), P(y1, d1, zb), P(y0, d1, zb)]; b.collide_quad(*(q if (q[1][1] - q[0][1]) * (q[3][0] - q[0][0]) < 0 else q[::-1]))
    def guard(y0, d0, za, y1, d1, zb): b.collide_quad(P(y0, d0, za - .15), P(y1, d1, zb - .15), P(y1, d1, zb + 1.1), P(y0, d0, za + 1.1))
    floor(5.7, 6.85, 0, 14.95, 1.0, 14.95); guard(6.85, 0, 14.95, 6.85, 1.0, 14.95); guard(5.7, 0, 14.95, 5.7, 1.0, 14.95)
    for z0, zo, z1 in ((14.95, zB, 11.85), (11.85, zD, 8.75)):
        yb = 6.9 if z1 > 9 else 7.75; floor(5.75, 6.85, 1.0, z0, 3.0, zo); floor(4.65, 6.85, 3.0, zo, 4.0, zo); floor(4.65, 5.75, 3.0, zo, 1.0, z1); floor(4.65, yb, 0, z1, 1.0, z1)
        for g in ((6.85, 1.0, z0, 6.85, 3.0, zo), (5.77, 1.0, z0, 5.77, 3.0, zo), (6.85, 3.0, zo, 6.85, 4.0, zo), (6.85, 4.0, zo, 4.65, 4.0, zo), (4.65, 4.0, zo, 4.65, 3.0, zo), (4.65, 3.0, zo, 4.65, 1.0, z1), (5.73, 3.0, zo, 5.73, 1.0, z1), (4.65, 1.0, z1, 4.65, 0, z1), (yb, 0, z1, yb, 1.0, z1) if z1 > 9 else (5.75, 1.0, z1, yb, 1.0, z1)): guard(*g)
    k = (8.75 - ze) / (ye - 7.7); q = [P(7.75, 0, 8.75), P(7.75, 1.0, 8.75), P(ye + .3, 1.0, ze - .3 * k), P(ye + .3, 0, ze - .3 * k)]; b.collide_quad(*(q if s > 0 else q[::-1])); guard(7.75, 1.0, 8.75, ye + .1, 1.0, ze)
    for y in (4.7, 6.8):
        for d in (3.05, 3.95): x = s * (X + d); g = float(b.ground(x, y)); b.box(x - .05, x + .05, y - .05, y + .05, g - .4, zB - .1, IRON, skip="TD", lod=MID, bevel=0); b.collide_box(x - .08, x + .08, y - .08, y + .08, g - .4, g + 2.5)


def link_and_rear(b):
    k = b.walls([(6.25, 11.87), (6.25, 35.5), (-6.01, 35.5), (-6.01, 11.87)], 18.4, mat=W, name="link"); N, E, S, G = k; E.skip = G.skip = True
    r = b.walls([(-21.8, 35.5), (22.0, 35.5), (22.0, 47.8), (-21.8, 47.8)], 21.5, mat=W, name="rear wing"); EA, NO, WE, SO = r
    for z in (8.26,): k.band(z, STRING, W, sides=[S], lod=FINE)
    k.band(18.15, FRIEZE(.36), DK, sides=[N, S], lod=MID, tol=(0, .03, .3)); r.band(21.30, FRIEZE(.36), DK, tol=(0, .03, .3), min_out=(0, 0, .3))
    rows = (15.98, 12.99, 8.96, 6.04)
    for y in (15.05, 18.6, 22.1, 25.6, 29.2, 32.75):
        for z in rows: S.put(R3, S.u_of(0, y), z, use="bedroom"); N.put(R3, N.u_of(0, y), z, use="bedroom")
        if y > 28: S.put(R1, S.u_of(0, y), 3.08)
        if y > 17: N.put(R3, N.u_of(0, y), 2.9)
    S.put(Door(.95, 2.05, leaves=1, leaf=Leaf("p", (1,)), mat="paint_charcoal", frame=.05, depth=.12, use="stair", surround=(P.flat(.09, .02), PW), kind="service"), S.u_of(0, 25.85), 2.42)
    for y, z in ((23.85, 18.2), (12.6, 18.2), (34.9, 18.2)):
        with S.on(S.u_of(0, y)) as p: p.downpipe(1.0, z, mat=DK, r=.05, off=.08, head=False)
    for y in (12.6, 23.85, 34.9):
        with N.on(N.u_of(0, y)) as p: p.downpipe(-.2, 18.2, mat=DK, r=.05, off=.08, head=False)
    with S.on(S.u_of(0, 27.2), 4.9) as p: p.wall_light("pack")
    six = (19.44, 16.29, 13.19, 9.13, 6.09, 2.95)
    # rear wing: ends with one column, long sides with a window in every bay
    for f in (SO, NO):
        u = f.u_of(0, 41.15 if f is SO else 41.65)
        for z in six[:5]: f.put(R3, u, z)
    SO.put(Door(.95, 2.3, leaves=1, leaf=Leaf("gp", (.42,), cols=1), mat=PW, frame=.05, depth=.14, use="stair", kind="service"), SO.u_of(0, 40.95), 1.0 + 1.05)
    NO.put(R3, NO.u_of(0, 41.65), 2.95)
    with NO.on(NO.u_of(0, 38.7)) as p: p.downpipe(-1.2, 21.2, mat=DK, r=.05, off=.08, head=False)
    with SO.on(SO.u_of(0, 41.1)) as p: p.box(-.75, .75, -.55, 0, 4.50, 4.60, W, skip="B", lod=MID); p.wall_light("pack") if False else None
    with SO.on(SO.u_of(0, 42.05), 4.15) as p: p.wall_light("flood")
    with SO.on(SO.u_of(0, 38.0)) as p: p.downpipe(.5, 21.2, mat=DK, r=.05, off=.08, head=False)
    for x in (-19.6, -15.3, -10.95, 8.05, 12.5, 16.8):                                                                                   # north part from the oblique photographs, south part from photo 011 (the first one stands behind a trunk there)
        for z in six: EA.put(R3, EA.u_of(x, 35.5), z)
    for x in (19.25, 14.7, 10.25, 5.75, 1.3, -3.2, -7.65, -12.15, -16.6, -20.35):                                                       # read from the leaning walls in the 2025 aerial photograph
        for z in six[:5] if x < -20 else six: WE.put(R3, WE.u_of(x, 47.8), z)
    for x in (-18.45, -1.0, 16.85):
        with WE.on(WE.u_of(x, 47.8)) as p: p.downpipe(-1.5, 21.2, mat=DK, r=.05, off=.08, head=False)
    b.note("Harris Hall: window columns, rows and downpipes of the west side are read from the 2025 aerial photograph; the window columns in the east wall of the rear wing from oblique photographs of June 2024 (north of the link) and photo 011 (south of it), the southernmost one is assumed.")
    return k, r


def build():
    b = Building("harris", "Harris Hall", osm=["way/41169863"], origin=(284.187, 49.617), angle=90.75, floors=(-.9, 2.0, 5.1, 7.03, 8.1, 11.9, 12.2, 15.0, 15.3, 18.5))
    b.services = None; b.thrift = "far"; b.bevel = 0; w = front_wing(b); b.bevel = 1; entrance(b, w[4]); b.bevel = 0; k, r = link_and_rear(b); ends(b, w); roofs(b, w, k, r)
    b.note("Harris Hall: skylights, attic vents and the units on the roof decks are placed from the aerial photograph of 2025 (0.3 m); the fourth pair of skylights in the south slope of the link lies in the shade of a tree there.")
    return b


if __name__ == "__main__":
    build().save(budget=(60000, 9000, 2000), check="--check" in sys.argv)
