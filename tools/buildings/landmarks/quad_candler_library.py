"""Asa Griggs Candler Library (E. L. Tilton 1926, rear wing 2003), the head of the Quad. Emory no. 1580, OSM way/43317371.

Frame: x runs to the right (south-east) along the Quad front, y into the building (north-east), z = world height. Plan and roof from the 2018 lidar, facades from
bundle-adjusted photographs (poses/candler-library*.json): widths and heights good to 1-5 cm on the Quad side, about 10 cm at the back."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from kit import *
from kit.mesh import unit
from kit.openings import LOZENGE

W, PK, GR, ST, CR, DK = "marble_white", "marble_pink", "marble_grey", "stucco_cream", "paint_white", "bronze_dark"
TI, TT, TP = "roof_tile_pale", 128, "roof_tpo"               # shade of the barrel tiles (pale salmon from above in 2025); the white sheet of 2025 on every flat roof
AX, OV = 27.65, 1.327                                   # axis of the entrance, overhang of the eaves
BAYS = (8.10, 11.31, 12.91, 15.95, 17.57, 20.59, 22.17)  # window centres on the front, metres from the axis
END = (-7.89, -4.72, -3.15, 0, 3.15, 4.72, 7.89)         # the same on the narrow ends, from their middle at y = 12.40

# ---- mouldings, (out, up) from the wall
WATER = Profile().by(.03).by(0, .25).cyma(.055, .12, True).by(.012).by(0, .07).to(0, .47)
PEDESTAL = Profile().by(.02).by(0, .25).cyma(.07, .13, True).by(.015).by(0, .08).back()
BELT = Profile().by(.015).by(0, .05).cyma(.045, .09, True).by(.012).by(0, .06).to(0, .22)
PINK = Profile().by(.022).by(0, .31).by(.008).cyma(.05, .11, True).by(0, .05).to(0, .48)
BED = Profile().by(.02).by(0, .05).cyma(.15, .17).by(.02).by(0, .06).back()
BASE = Profile().by(.10).by(0, .07).torus(.12, .035).by(-.03).by(0, .02).cavetto(-.05, .07, 3).by(0, .02).back()
CAP = Profile().by(.018).torus(.05, .014).back(.004).by(0, .16).by(.012).cyma(.055, .11, True).by(.012).by(0, .10).back()
ARCH = Profile(.49, 0).to(.49, .09).to(.46, .135).to(.41, .135).to(.375, .09).to(.33, .07).to(.05, .07).to(.035, .045).to(0, .045).to(0, 0)
DOORCASE = Profile(.39, 0).to(.39, .30).to(.345, .30).to(.30, .265).to(.27, .25).to(.05, .25).to(.03, .22).to(0, .22).to(0, 0)

# ---- windows, all painted wood; panes as counted on the photographs
sash = Sash(3, 2, 2, stile=.052, rail=.04)
W1 = Window(1.045, 2.04, sash, depth=.17, use="library")
W2 = Window(1.045, 2.05, sash, depth=.17, use="library", sill=dict(h=.31, out=.012, ext=.09))
W3 = Window(.88, 1.46, Sash(3, 1, 1, stile=.05, rail=.04), depth=.13, use="office")
W0 = Window(.93, 1.52, sash, depth=.15, reveal=ST, use="office", lod2=False)
LV = Window(.93, 1.52, Louver(.1, CR), depth=.12, reveal=ST, lod2=False)
SLOT = Window(.878, 4.30, div_z=(1.605, 3.165), lights={(0, 0): Fixed(3, 3), (0, 1): Fixed(3, 3), (0, 2): Fixed(3, 2)}, mullion=.10, depth=.13, use="stair")
READ = Window(2.25, 4.15, Sash(3, 3, 3), shape="round", div_x=[0], mullion=.25, frame=.1, depth=.24, use="library", segs=(20, 8, 4),
              fan=Fan(rings=((.33, .025), (.66, .10)), spokes=((0, .33, [30, 60, 90, 120, 150], .022), (.33, .66, [30, 60, 90, 120, 150], .022), (.66, 1, [30, 62, 90, 118, 150], .04)), stilt=.19, bar=.2, n=16))
REAR = Window(.98, 1.95, sash, depth=.16, use="office")
field = lambda w: Panel(w + .62, 1.2, GR, 0, field=(PK, w, .68))
lozenge = Panel(1.05, 1.32, GR, 0, field=(PK, LOZENGE(.52, .98)))


class GreatWindow(Window):
    """The half-round window over the entrance: a thick inner arch on legs, two thick rays, thin rays and rings, all round one centre."""
    def _cells(self): return [(-1.337, -.73), (-.63, .63), (.73, 1.337)], [(.13, 2.62)]
    def fill(self, p, mat):
        c = 7.261 - 5.97; a = 1.467; y = self.depth; g = y + .05; m = self.mat; T = .022; super().fill(p, mat)                     # c: height of the common centre
        for s in (-1, 1): p.mbar(s * .68, .13, s * .68, c, .14, y + .004, g, m); p.mbar(s * .303, .13, s * .303, c, T, y + .012, g, m)
        p.marc(0, c, .68, .14, 0, 180, y + .004, g, m, 20); p.marc(0, c, 1.03, T, 0, 180, y + .012, g, m, 20); p.marc(0, c, .303, T, 0, 180, y + .012, g, m, 12)
        ray = lambda t, r0, r1, w: p.mbar(np.cos(np.radians(t)) * r0, c + np.sin(np.radians(t)) * r0, np.cos(np.radians(t)) * r1, c + np.sin(np.radians(t)) * r1, w, y + .008, g, m)
        for t in (56, 124): ray(t, .75, 1.337, .095)
        for t in (19.5, 90, 160.5): ray(t, .75, 1.337, T)
        for t in (54, 126): ray(t, .303, .61, T)
        for s in (-1, 1): p.mbar(s * .75, c - .02, s * 1.337, c - .02, .13, y + .006, g, m); p.mbar(s * 1.043, .13, s * 1.043, c - .085, T, y + .012, g, m); p.mbar(s * .75, c - .66, s * 1.337, c - .66, T, y + .013, g, m)
        p.mbar(-.61, c, .61, c, T, y + .013, g, m); p.mbar(-.61, c - .66, .61, c - .66, T, y + .013, g, m)
        k = 0
        for r0, r1, A in ((.75, 1.03, (0, 19.5, 56, 90, 124, 160.5, 180)), (1.03, 1.337, (0, 19.5, 56, 90, 124, 160.5, 180)), (.303, .61, (0, 54, 126, 180)), (0, .303, (0, 180))):
            for t0, t1 in zip(A[:-1], A[1:]): k += 1; p.pane(sector(0, c, r0, r1, t0, t1, max(2, int((t1 - t0) / 14))), g, self.glass, k=k * 2.3)
        for xs in ((-1.337, -1.043, -.75), (-.61, -.303, .303, .61), (.75, 1.043, 1.337)): p.panes(xs, (.13, c - .66, c), g, self.glass)
        for r0, r1, A in ((.75, 1.31, ((4, 52), (60, 120), (128, 176))),): [p.pane(sector(0, c, r0, r1, t0, t1, 4), y - .0, self.glass, lod=(1,)) for t0, t1 in A]
        p.pane(np.r_[[(.6, .15)], sector(0, c, 0, .6, 0, 180, 8)[:-1], [(-.6, .15)]], y, self.glass, lod=(1,)); [p.quad((min(s * .76, s * 1.31), y, .15), (max(s * .76, s * 1.31), y, .15), (max(s * .76, s * 1.31), y, c - .08), (min(s * .76, s * 1.31), y, c - .08), self.glass, lod=(1,)) for s in (-1, 1)]


def lampstand(h, globe, fat=1):
    """Cast lamp on four claw feet, h to the middle of its globe."""
    p = Part(); a = .32
    for sx in (-1, 1):
        for sy in (-1, 1):
            with p.at(sx * (a - .05), sy * (a - .05), 0, rot=45 * (1 if sx == sy else -1) + (180 if sy > 0 else 0)) as q: q.slab([(-.09, 0), (-.10, .05), (-.04, .08), (-.03, .16), (.06, .16), (.05, .06), (.06, 0)], -.045, .045, DK, lod=FINE)
    ring = [(-a, -a), (-a * .3, -a * .8), (a * .3, -a * .8), (a, -a), (a * .8, -a * .3), (a * .8, a * .3), (a, a), (a * .3, a * .8), (-a * .3, a * .8), (-a, a), (-a * .8, a * .3), (-a * .8, -a * .3)]
    p.extrude(ring, .15, .25, DK, bottom=True, lod=FINE); p.box(-a, a, -a, a, 0, .25, DK, skip="D", lod=(1,)); z = h - globe * .93
    if fat == 1:
        p.revolve(Profile(.25, .25).to(.25, .29).torus(.05, .02, 2).cavetto(-.13, .22, 3).torus(.05, .025, 2).to(.10, .66), DK, n=(12, 6, 0), caps=False); p.revolve(Profile(.10, .66).to(.076, z - .22), DK, n=(12, 6, 4), flutes=11, flute_depth=.14, caps=False)
        p.revolve(Profile(.076, z - .22).torus(.05, .022, 2).to(.08, z - .12).cavetto(.055, .10, 3).to(.135, z), DK, n=(12, 6, 0), caps=False)
    else: p.revolve(Profile(.27, .25).to(.27, .29).torus(.07, .03, 2).to(.22, .38).to(.20, .43).torus(.05, .02, 2).cyma(-.07, .32, n=3).to(.115, z - .24).torus(.04, .02, 2).cavetto(-.02, .06, 2).cavetto(.05, .10, 2).to(.15, z), DK, n=(12, 6, 4), caps=False)
    t = np.linspace(-np.pi / 2 + .5, np.pi / 2, 8); g = Profile(); g.p = [(np.cos(q) * globe, h + np.sin(q) * globe) for q in t]; g.s = [True] * 8
    p.revolve(g, "lamp_glow", n=(14, 8, 5), caps=False); p.mark("light", 0, 0, h, light="globe"); p.collide_box(-.3, .3, -.3, .3, 0, 1.6); return p


def main_block(b):
    x0, x1, y0, yp, yr, yj = 1.327, 53.973, -.583, -3.9, 22.973, 23.953; pl, pr, jl, jr = AX - 6.325, AX + 6.325, 9.07, 46.33
    w = b.walls([(x0, y0), (pl, y0), (pl, yp), (pr, yp), (pr, y0), (x1, y0), (x1, yj), (jr, yj), (jr, yr), (jl, yr), (jl, yj), (x0, yj)], z1=12.7, mat=W, name="main")
    FL, RL, PV, RR, FR, SE, PR, JR, RD, JL, PL, NW = w; plain = [FL, FR, SE, PR, JR, RD, JL, PL, NW]
    for f in plain: f.zone(-9, 1.78, ST)

    # -------- wings on the Quad and the narrow ends
    for f, u in ((FL, lambda o: AX - o - x0), (FR, lambda o: AX + o - pr)):
        for o in BAYS: f.put(W1, u(o), 3.37); f.put(W2, u(o), 6.86); f.put(W3, u(o), 10.51)
        for o in (8.10, 11.36, 12.91, 15.98, 17.52, 21.4): f.put(LV if f is FL and o in (12.91, 21.4) else W0, u(o), .24)
        f.put(field(1.15), u(9.705), 10.8); f.put(field(.975), u(14.43), 10.8); f.put(field(.975), u(19.08), 10.8); f.put(field(.7), u(23.72), 10.8); f.put(lozenge, u(25.3), 10.72)
        with f.on(u(19.2)) as p: p.downpipe(-.2, 12.3, jog=(2.25, .09), mat="copper_brown", off=.10)
    for f, u in ((NW, lambda y: yj - y), (SE, lambda y: y - y0)):
        bridge = f is SE
        for k, e in enumerate(END):
            if not (bridge and abs(e) < 3.5): f.put(W1, u(12.40 + e), 3.37); f.put(W2, u(12.40 + e), 6.86)
            f.put(W3, u(12.40 + e), 10.51)
            if not (bridge and abs(e) < 3.5): f.put(W0, u(12.40 + e), .24 if bridge else -.05)
        for y, q in ((12.40 - 9.2, .7), (12.40 - 6.3, .9), (12.40 - 1.575, .55), (12.40 + 1.575, .55), (12.40 + 6.3, .9), (12.40 + 9.2, .7)): f.put(field(q), u(y), 10.8)
        f.put(lozenge, u(23.0), 10.72); f.put(lozenge, u(.55), 10.72)
        with f.on(u(21.6)) as p: p.downpipe(-1.2, 12.3, jog=(2.25, .09), mat="copper_brown", off=.10)
    b.note("Candler Library: the south-east end and the southern half of the north-west end repeat the measured northern half; no photograph shows them.")

    # -------- back: end pavilions with a pair of windows per floor, reading room with nine arches between them
    for f, xs in ((PL, (4.20, 5.85)), (PR, (AX * 2 - 4.20, AX * 2 - 5.85))):
        us = [f.a[0] - x for x in xs]; m = sum(us) / 2
        for u in us: f.put(W1, u, 3.37); f.put(W2, u, 6.86); f.put(W3, u, 10.51); f.put(W0, u, .1)
        for s in (-1, 1): f.put(lozenge, m + s * 2.35, 10.72)
    for k in range(9): RD.put(READ, jr - (AX + (k - 4) * 3.97), 7.45, room=77, floor=5.9)
    def arched(f, u, v, a, h):                                                                                                   # the far stage paints a window as a rectangle: two pieces of wall in its upper corners give the arch back
        with f.on(u, v) as p:
            for s in (-1, 1): q = [(s * a, -.17, h), (s * a, -.17, h - a), (s * a * .71, -.17, h - a * .29), (0, -.17, h)]; p.poly(q if s < 0 else q[::-1], W, lod=FAR)
    for k in range(9): arched(RD, jr - (AX + (k - 4) * 3.97), 7.45, 1.125, 4.15)
    RD.zone(7.0, 7.45, PK)
    for u in (.55, 8.85, RD.L - 8.85, RD.L - .55):
        with RD.on(u) as p: p.downpipe(6.8, 12.3, mat="copper_brown", off=.10)

    # -------- entrance pavilion: two pedestals, four giant pilasters, attic strips
    out, mid = (0, .94), (2.266, 3.292); D = .13                                                                              # pilasters along u; the outer ones wrap the corner
    sym = lambda a: [a, (PV.L - a[1], PV.L - a[0])]; wraps = lambda k: (1.07, 0) if k == 0 else (0, 1.07)
    for k, (u0, u1) in enumerate(sym((0, 3.425))):
        ped = PV.pier(u0, u1, None, 2.27, .25, wrap=(RL.L, 0) if k == 0 else (0, RR.L)); ped.band(1.80, PEDESTAL, W, lod=ALL, tol=(0, .02, .1), min_out=(0, 0, .05)); ped.band(-.9, Profile().by(.055).by(0, 1.66).to(0, 1.72), W, lod=MID)
        q = PV.pier(*sym(out)[k], 2.27, 10.03, D, wrap=wraps(k)); q.band(2.27, BASE, W, lod=MID, min_out=(0, 0, 9)); q.band(9.60, CAP, W, lod=MID, min_out=(0, 0, 9))
        q = PV.pier(*sym(mid)[k], 2.27, 10.03, D); q.band(2.27, BASE, W, lod=MID, min_out=(0, 0, 9)); q.band(9.60, CAP, W, lod=MID, min_out=(0, 0, 9))
        for (a, c), wr in ((sym((0, .80))[k], tuple(.93 if v else 0 for v in wraps(k))), (sym((2.33, 3.25))[k], (0, 0))):                # attic: strips with a sunk pink panel
            s = PV.pier(a, c, 10.50, 12.30, .07, wrap=wr); g = s.front_side; g.put(Panel(.47, 1.22, PK, .03), g.L / 2, 10.79)
        PV.put(SLOT, sym((1.18, 2.06))[k][0] + .44, 4.62); PV.put(W3, sym((1.18, 2.06))[k][0] + .44, 10.51)
    brk = [(PV, *a, D) for v in (out, mid) for a in sym(v)] + [(RL, RL.L - 1.07, RL.L, D), (RR, 0, 1.07, D)]
    atk = [(PV, *a, .07) for v in ((0, .80), (2.33, 3.25)) for a in sym(v)] + [(RL, RL.L - .93, RL.L, .07), (RR, 0, .93, .07)]
    w.band(1.78, WATER, W, sides=[f for f in w if f in plain], tol=(0, .02, .2)); w.band(3.17, BELT, W, sides=[f for f in w if f in plain], min_out=(0, .02, .2))
    for a, c in sym((.94, 2.266)) + sym((3.292, 3.905)): w.band(3.17, BELT, W, sides=[PV], gaps=[(PV, 0, a), (PV, c, PV.L)], lod=MID, min_out=(0, .02, .2))
    w.band(10.03, PINK, PK, sides=[f for f in w if f is not RD], breaks=brk, min_out=(0, 0, 0), tol=(.007, .02, .09), lod=MID); w.band(10.03, Profile(.06, 0).to(.06, .48), PK, sides=[f for f in w if f is not RD], breaks=brk, min_out=(0, 0, 0), tol=(0, 0, 0), lod=FAR); w.band(12.25, BED, PK, breaks=atk, min_out=(0, 0, 0), tol=(.007, .02, .15))
    w.quoins(2.25, 10.03, W, corners=[0, 5, 6, 11], h=20, long=.25, short=.25, out=.025, lod=FINE)

    # -------- the great arch
    m = PV.L / 2; n = PV.recess(Void(3.86, 8.13, shape="round", depth=.45, surround=(ARCH, W), segs=(28, 12, 6)), m, 1.07); c = n.L / 2
    n.put(Door(2.146, 3.545, leaves=2, leaf=Leaf("gpp", (.625, .74), stile=.13, kick=.17, hmat="aluminium"), transom=.84, transom_cols=5, mullion=.30, frame=.06, mat=DK, depth=.10, surround=(DOORCASE, W), use="lobby"), c, 1.185)
    n.put(GreatWindow(2.934, 2.758, shape="round", frame=.13, depth=.12, use="lobby", segs=(28, 12, 6)), c, 5.97)
    arched(PV, m, 5.97, 1.467, 2.758)
    with n.on(c, 5.45) as p: p.sweep([(-1.817, 0), (-1.817, -.001), (1.817, -.001), (1.817, 0)], Profile().by(.05).by(0, .04).cyma(.15, .12, True).by(.16).by(0, .13).by(.02).by(0, .05).back(), W, min_out=(0, 0, .2)); p.box(-1.65, 1.65, -.62, .0, -4.38, -4.27, W, skip="DB", lod=MID)
    with PV.on(m, 9.41) as p: p.keystone(.45, .63, 0, .62, .17, .24, W); p.poly([(-.15, -.262, .42), (-.13, -.262, .22), (0, -.262, .09), (.13, -.262, .22), (.15, -.262, .42)], W, lod=FINE)
    frame = Panel(5.5, 1.21, W, 0, field=(W, 5.1, .81)); PV.put(frame, m, 10.78)
    with PV.on(m) as p:
        p.surround([(-2.55, 10.98), (2.55, 10.98), (2.55, 11.79), (-2.55, 11.79)], Profile(.2, 0).to(.17, .035).to(.04, .035).to(0, 0), W, closed=True, lod=FINE)
        p.letters("THE ASA GRIGGS CANDLER", .21, "sign_dark", z=11.43, width=4.645); p.letters("LIBRARY", .21, "sign_dark", z=11.14, width=1.48); [p.quad((s * 1.4675 - .4675, -.004, 11.19), (s * 1.4675 + .4675, -.004, 11.19), (s * 1.4675 + .4675, -.004, 11.22), (s * 1.4675 - .4675, -.004, 11.22), "sign_dark", lod=FINE) for s in (-1, 1)]
    for f, u in ((FL, FL.L - .12), (FR, .12)):
        with f.on(u) as p: p.downpipe(-.2, 12.3, jog=(2.25, .09), mat="copper_brown", off=.12)
    return w


def main_roof(b, w):
    r = b.roof(walls=w, overhang=OV, z=12.72, stages=[stage(run=.95, rise=.15), stage(run=.05, rise=.27, mat=DK), stage(run=.30, rise=.01, mat="metal_taupe"), stage(pitch=26.3, to=16.62)], tiles=dict(seg=2), mat=TI, tint=TT, valley="paint_grey")
    for p, q in r.lines()["valley"]:  # the kit draws the metal of the valleys near the camera only
        if np.linalg.norm(q - p) > 1: d = unit(q - p); s = unit(np.cross(d, [0, 0, 1.0])) * .10; h = np.array([0, 0, .06]); b.quad(p + s + h, q + s + h, q - s + h, p - s + h, "paint_grey", lod=(1,))
    r.eaves(w, drop=.12, mat="paint_black", fascia=Profile(-.03, -.12).to(0, -.12).to(.012, -.05).to(-.03, -.045), fascia_mat="copper_brown")
    along = r.along; r.along = lambda *u, **k: (q for q in along(*u, **k) if q[3] < OV)                                           # none beside a corner that stands forward: there the next wall lies metres behind and the rafter would come out through the tiles
    for t, lod in ((.9, FINE), (1.8, (1,))): r.rafters(w, step=t, w=.11, h=.25, inset=.24, tail=[(0, 0), (0, -.11), (.55, -.11), (.55, -.25)], mat="paint_black", ends=.55, lod=lod)
    # the flat top: a sheet a hand above the tiles inside a dark edge, grey flashing under it (aerial photographs of 2005 and 2025, lidar 2018)
    ring = [(8.24, 6.33), (47.06, 6.33), (47.06, 16.06), (8.24, 16.06)]; b.poly([(x, y, DECK) for x, y in ring], TP, tint=122); b.sweep(ring, Profile(.04, -.30).to(.04, .02).to(-.12, .02).to(-.12, 0), DK, z=DECK, closed=True, bevel=0); b.sweep(ring, Profile(.26, -.355).to(.03, -.24), "metal_taupe_light", z=DECK, closed=True, lod=FINE, tint=190)
    b.sweep(ring, Profile(.06, -.33).to(.06, .02), DK, z=DECK, closed=True, lod=FAR, min_out=(0, 0, 0))
    with b.at(27.62, 8.2, DECK) as p: p.skylight(2.5, 11.8, .85, bays=12, curb=.35)
    for x, y, w_, l_ in ((15.85, 14.55, 2.05, 2.60), (22.45, 13.00, 1.55, 1.50), (34.75, 12.75, 1.30, 1.25), (45.05, 13.00, 1.60, 1.50)): hood(b, x, y, w_, l_)
    return r


DECK = 16.83


def hood(b, x, y, w, l):
    """Gravity ventilator on the flat roof: a kerb and a ribbed sheet bent over it like a low barrel, its axis along y (photograph of 2005 from the east; places and sizes from the photograph of 2025 and the lidar)."""
    a, c = w / 2, l / 2; k = np.array([(-1, .40), (-.93, .59), (-.66, .73), (0, .80), (.66, .73), (.93, .59), (1, .40)]) * [a, 1]
    with b.at(x, y, DECK) as p:
        p.box(-a + .22, a - .22, -c + .18, c - .18, 0, .46, "metal_panel_light", skip="DT", tint=70, bevel=0)
        for pts, lod in ((k, FINE), (k[[0, 2, 4, 6]], (1,))):
            L = np.stack([np.c_[pts[:, 0], np.full(len(pts), v), pts[:, 1]] for v in (-c, c)], 1); p.grid(L, "galvanized", lod=lod, tint=190)
            for v, q in ((-c, pts[::-1]), (c, pts)): p.poly([(u, v, z) for u, z in q], "galvanized", lod=lod, tint=120)
        p.quad((-a, c, .40), (a, c, .40), (a, -c, .40), (-a, -c, .40), "shadow_void", lod=FINE)
        p.quad((-a, -c, .62), (a, -c, .62), (a, c, .62), (-a, c, .62), "galvanized", lod=FAR, tint=190)
        for v in np.linspace(-c + .02, c - .02, max(3, int(round(l / .42)) + 1)):
            for (u0, z0), (u1, z1) in zip(k[:-1], k[1:]): p.quad((u1, v - .015, z1 + .018), (u1, v + .015, z1 + .018), (u0, v + .015, z0 + .018), (u0, v - .015, z0 + .018), "galvanized", lod=FINE, tint=230) if v < 9 else None


def quad_steps(b):
    with b.at(AX, -3.9, 1.07) as p:
        p.steps(6.04, 6, rise=.146, run=.358, landing=1.79, sides=True, mat=W, nosing=.02); L = lampstand(2.41, .215)
        for s in (-1, 1):
            p.box(s * 2.83, s * 4.07, -1.60, -.2, -1.2, .23, W, skip="DB", collide=True); p.put(L, s * 3.466, -.94, .23)
            f = lambda y: max(-.876, min(0, (y + 1.79) * .4078)); ys = (-1.50, -1.93, -2.65, -3.38, -4.3); top = [(s * .975, -1.42, .87), (s * .975, -1.93, .87 + f(-1.93)), (s * .975, -3.75, .87 + f(-3.75)), (s * .975, -4.32, .87 + f(-3.75))]
            p.pipe([(s * .975, -1.42, .70)] + top + [(s * .975, -4.32, -.90)], .021, "bronze_dark", n=(8, 4, 0)); [p.pipe([(s * .975, y, f(y) - .15), (s * .975, y, .87 + f(max(y, -3.75)))], .016, "bronze_dark", n=(6, 3, 0), caps=False) for y in ys[1:4]]
            p._fence_collide((s * .975, -1.5, 0), (s * .975, -3.9, -.876), .9)


def rear_wing(b):
    """One-storey wing of 2003 with its porch towards Asbury Circle."""
    xl, xr, yb, yw = 10.07, 45.40, 22.973, 35.47; c = (xl + xr) / 2 - .05
    w = b.walls([(xr, yb), (xr, yw), (xl, yw), (xl, yb)], z1=6.75, mat=W, name="wing"); E, N, Q, H = w; H.skip = True; w.zone(-9, 1.62, ST)
    for o in (4.45, 6.68, 8.27, 10.65, 12.27, 14.6, 16.2):
        for s in (-1, 1): N.put(REAR, xr - c - s * o, 3.36)
    for o in (6.68, 8.27, 10.65, 12.27, 14.6, 16.2):
        for s in (-1, 1): N.put(W0, xr - c - s * o, .06, use="office")
    for f in (E, Q):
        u = (lambda y: y - yb) if f is E else (lambda y: yw - y)
        for y in (25.7, 27.3, 31.2, 32.8): f.put(REAR, u(y), 3.36); f.put(W0, u(y), -.05)
        with f.on(u(34.9)) as p: p.downpipe(-1, 6.3, jog=(2.0, .08), mat="copper_brown", off=.09)
    with N.on(N.L - .8) as p: p.downpipe(-1, 6.3, jog=(2.0, .08), mat="copper_brown", off=.09)
    b.note("Candler Library: the four windows on each narrow end of the rear wing are placed by eye; photographs show them only at a grazing angle.")
    px0, px1, pf, gap = c - 3.16, c + 3.16, 37.70, [(N, xr - c - 3.16, xr - c + 3.16)]
    w.band(1.62, WATER.scaled(.9, .85), W, sides=[E, N, Q], gaps=gap, tol=(0, .02, .2)); w.band(2.98, BELT, W, sides=[E, N, Q], gaps=gap, min_out=(0, .02, .2)); w.band(6.08, Profile().by(.02).by(0, .2).by(.01).cyma(.09, .17).by(0, .06).back(), PK, sides=[E, N, Q], gaps=gap, min_out=(0, 0, .0), tol=(0, .02, .09))
    # roof: low hipped tile roof; its back slope ends in a flat gutter strip along the old wall
    hole = [(xl - 3, 24.0), (xr + 3, 24.0), (xr + 3, 27.0), (xl - 3, 27.0)]; body = [(px0, 34.3), (px1, 34.3), (px1, 37.6), (px0, 37.6)]
    e0, e1 = 9.0, 46.15; r = b.roof([(e0, 25.44), (e1, 25.44), (e1, 36.62), (e0, 36.62)], z=6.93, stages=[stage(run=.5, rise=.11), stage(pitch=26.4)], holes=[hole, body], shadow=False, tiles=dict(seg=2), mat=TI, tint=TT); r.eaves([(xl, 20), (xr, 20), (xr, yw), (xl, yw)], drop=.12, mat="paint_black", fascia=Profile(-.03, -.124).to(-.010, -.124).to(-.010, -.004).to(-.03, -.004), fascia_mat="copper_brown"); r.carry([E, N, Q], .12)
    lines, along = r.lines, r.along; r.along = lambda *u, **k: (q for q in along(*u, **k) if q[1][1] > 27.1)                      # hip tiles and rafters only where there is a tiled roof, not over the flat strip
    r.lines = lambda tiled=False: {k: [(p + (q - p) * (27.0 - p[1]) / (q[1] - p[1]) if p[1] < 27.0 < q[1] else p, q) for p, q in v] for k, v in lines(tiled).items()}
    for t, lod in ((.9, FINE), (1.8, (1,))): r.rafters([(xl, 20), (xr, 20), (xr, yw), (xl, yw)], step=t, w=.11, h=.22, inset=.24, tail=[(0, 0), (0, -.10), (.55, -.10), (.55, -.22)], mat="paint_black", ends=.55, edges=(1, 2, 3), lod=lod)
    r.gutter(P.gutter(.12, .11), DK, edges=(1, 2, 3))
    b.poly([(e0, yb, 6.74), (e1, yb, 6.74), (e1, 27.0, 6.74), (e0, 27.0, 6.74)], TP, tint=105)
    for x0, x1, xe in ((e0, xl + .02, e0), (xr - .02, e1, e1)):                                 # ends of this strip over the side walls: soffit and edge board
        b.quad((x0, 25.4, 6.72), (x1, 25.4, 6.72), (x1, yb, 6.72), (x0, yb, 6.72), "paint_black", lod=MID); edge = [(xe, 25.44, 6.62), (xe, yb, 6.62), (xe, yb, 6.76), (xe, 25.44, 6.76)]; b.poly(edge if xe < 20 else edge[::-1], "copper_brown", lod=MID)
        for y in (23.5, 24.4, 25.99, 26.8): b.box(max(x0, e0 + .24), min(x1, e1 - .24), y - .055, y + .055, 6.52, 6.72, "paint_black", skip="T", bevel=0, lod=FINE)
    b.poly([(e0 + .02, 27.0, 6.74), (e1 - .02, 27.0, 6.74), (e1 - .02, 27.0, 6.95), (e1 - .5, 27.0, 7.06), (e1 - 1.56, 27.0, 7.59), (e0 + 1.56, 27.0, 7.59), (e0 + .5, 27.0, 7.06), (e0 + .02, 27.0, 6.95)], DK, lod=MID)
    u0, u1, v0, v1, h0, h1 = 31.1, 33.4, 24.85, 26.99, 6.94, 7.34; b.quad((u0, v0, h0), (u1, v0, h0), (u1, v1, h1), (u0, v1, h1), TP, tint=80); b.quad((u0, v0, 6.74), (u1, v0, 6.74), (u1, v0, h0), (u0, v0, h0), TP, tint=80, lod=MID)                 # low slanting lid on the strip (lidar, photograph of 2025)
    b.poly([(u1, v0, 6.74), (u1, v1, 6.74), (u1, v1, h1), (u1, v0, h0)], TP, tint=80, lod=MID); b.poly([(u0, v1, 6.74), (u0, v0, 6.74), (u0, v0, h0), (u0, v1, h1)], TP, tint=80, lod=MID)
    # porch
    g = b.walls([(px1, 34.3), (px1, pf), (px0, pf), (px0, 34.3)], z1=7.95 - .3, mat=W, name="porch", closed=False, shadow=False); A, F, B = g; m = F.L / 2; v0 = 2.52
    n = F.recess(Void(3.42, 2.91, depth=1.65), m, v0); k = n.L / 2; g.band(6.27, Profile().by(.02).by(0, .22).by(.01).cyma(.13, .13, True).by(0, .04).back(), PK, min_out=(0, 0, .1)); g.band(3.02, Profile().by(.06).by(0, .20).to(.02, .27).to(0, .27), W, gaps=[(F, m - 1.71, m + 1.71)], min_out=(0, 0, .2))
    with F.on(m, v0) as p: p.collide_quad((-1.71, -.02, 0), (1.71, -.02, 0), (1.71, 1.65, 0), (-1.71, 1.65, 0)); [p.collide_quad((s * 1.71, 0, -.1), (s * 1.71, 1.65, -.1), (s * 1.71, 1.65, 2.95), (s * 1.71, 0, 2.95)) for s in (-1, 1)]    # floor and cheeks of the porch for whoever walks in from the stair
    slot = Panel(.34, 2.14, GR, .5); F.put(slot, m - 2.46, 3.29); F.put(slot, m + 2.46, 3.29); A.put(slot, A.L - .87, 3.29); B.put(slot, .87, 3.29)
    n.put(Door(2.74, 2.55, leaves=2, leaf=Leaf("gp", (.47,), stile=.11, kick=.15, hmat="bronze_dark"), side=.36, side_light=Fixed(1, [.40], .03), transom=.32, frame=.07, mullion=.06, mat="wood_door", depth=.12, reveal=PK, use="lobby"), k, v0)
    n.zone(v0 - 1, 9, PK); F.put(Panel(2.96, .60, W, .03), m, 6.86)
    with F.on(m) as p: p.letters("Candler Library", .15, "sign_dark", z=7.08, width=1.70, y=.026)
    with n.on(k) as p: p.letters("550", .13, "paint_white", z=v0 + 2.27, y=.115, font="DejaVu Sans")
    ring = [(px0, 34.3), (px1, 34.3), (px1, pf), (px0, pf)]; q = offset_ring(ring, .15); i = offset_ring(ring, -.85); b.extrude(q, 7.65, 7.95, W, holes=[[(x, max(y, 34.0) if y < 36 else y) for x, y in i]], bottom=True); b.poly([(*u, 7.45) for u in i], TP, tint=122); b._ribbon(np.array(i)[::-1], 7.45, 7.95, W, 30, None, None, MID)
    b.shadow_box(px0, px1, 34.3, pf, -.3, 7.95)
    # steps between two pedestals with lamps, the three lowest ones in front of them
    L = lampstand(1.21, .205, fat=2); gz = .70
    with b.at(c, pf, v0, rot=180) as p:
        t, h = .292, .1645; p.steps(4.16, 8, h, t, W, landing=.14, cheeks=dict(w=0.0, h=0), below=.7); lo = -11 * h - 1.5  # the ground falls towards the wing beside the pedestals
        for j, a in enumerate((2.47, 2.79, 3.11)): y0, y1, z = -.14 - (8 + j) * t, -2.15 if j == 0 else -.14 - (7 + j) * t, -(8 + j) * h; p.box(-a, a, y0, y1 if j else -.14 - 7 * t, lo, z, W, skip="D"); p.collide_box(-a, a, y0, y1, lo, z)
        for s in (-1, 1):
            u = lambda a, e: (min(s * a, s * e), max(s * a, s * e)); wall, cap = u(2.09, 2.74), u(2.05, 2.79); p.box(*wall, -2.15, 0, lo, .72, W, skip="D", collide=True); p.box(*cap, -1.5, 0, .72, .93, W); p.box(*u(2.03, 2.85), -2.21, -1.5, .70, .95, W)
            with p.at(s * 2.44, -2.15) as q: q.surround([(-.21, -1.45), (.21, -1.45), (.21, .55), (-.21, .55)], Profile(0, 0).to(0, .012).to(.03, .02).to(.05, 0), W, closed=True, lod=FINE)
            p.put(L, s * 2.42, -1.82, .95); p.box(*u(2.74, 3.70), -2.13, -1.5, lo, -1.10, W, skip="D", collide=True)
            e = np.radians(np.linspace(-90, 90, 9)); roll = np.c_[3.53 + np.cos(e) * .16, -.94 + np.sin(e) * .16]; curl = [(3.38, -.80), (3.15, -.72), (2.95, -.55), (2.84, -.32), (2.74, -.28)]; o = np.r_[[(2.74, -1.10), (3.53, -1.10)], roll, curl]
            with p.at(0, -1.85, 0, rot=90) as q: q.slab([(-s * x, z) for x, z in o], -.22, .22, W, lod=MID)
            z = lambda y: min(0, max(-11 * h, (y + .14) * h / t)); rail = [(s * 1.95, .02, .90), (s * 1.95, -.14, .90), (s * 1.95, -2.3, .90 + z(-2.3)), (s * 3.55, -3.55, -11 * h + .92), (s * 3.95, -3.8, -11 * h + .90)]
            p.pipe([(s * 1.95, .02, .02)] + rail + [(s * 3.95, -3.8, lo)], .021, DK, n=(8, 4, 0)); [p.pipe([(s * 1.95, y, z(y) - .2), (s * 1.95, y, .90 + z(y))], .017, DK, n=(6, 3, 0), caps=False) for y in (-.8, -1.55, -2.3)]
        p.pipe([(0, .02, .02), (0, .02, .90), (0, -.14, .90), (0, -.14 - 11 * t, .90 - 11 * h), (0, -3.75, .90 - 11 * h), (0, -3.75, lo)], .021, DK, n=(8, 4, 0)); [p.pipe([(0, y, z(y) - .2), (0, y, .90 + z(y))], .017, DK, n=(6, 3, 0), caps=False) for y in (-.8, -1.55, -2.3)]


def build():
    b = Building("candler-library", "Candler Library", osm=["way/43317371"], origin=(41.27, 67.18), angle=-54, floors=(-1.0, 2.4, 6.0, 9.6)); b.thrift = "far"
    w = main_block(b); main_roof(b, w); quad_steps(b); rear_wing(b); return b


if __name__ == "__main__": build().save(check="--check" in sys.argv)
