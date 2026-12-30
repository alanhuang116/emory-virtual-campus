"""Emory Children's Center (2015 Uppergate Drive; The S/L/A/M Collaborative with Turner Construction, opened in September 2004): five storeys of clinic, offices and laboratories.
Two long wings under low tiled roofs meet at the entrance: a front of buff stone with one tall window, curtain walls beside it, a loggia on paired columns above it and a canopy of
glass before it. Behind the north wing a block with a flat roof carries the Brumley Bridge to the Health Sciences Research Building (the bridge itself is in centre_hsrb_1.py).

Numbers and sources: docs/buildings/centre-childrens-center.md. Frame: x runs along the street front to the south-east, y into the house, the ridge of the south wing is y = 0;
all heights are game heights. The north wing has the same section and a frame of its own (x along its west front to the south, ridge y = 0): N(x, y) turns its numbers into ours."""
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from types import SimpleNamespace as NS
from _rsph_parts import *

NO, NA = (-37.305, 19.509), -50.94
_c, _s = np.cos(np.radians(NA)), np.sin(np.radians(NA))
I = lambda x, y: (float(x), float(y))
N = lambda x, y: (float(NO[0] + x * _c - y * _s), float(NO[1] + x * _s + y * _c))
RIDGE, KF, KB, DROP = 45.02, .5, 1 / 3.02, .50             # ridge (a mean: every plane within 0.09 m of the laser); slope of the tiles; slope of the raised part behind; soffit below the tiles
SB, BASE, FLAT, COP = 33.87, 20.75, 37.62, 38.0            # sill band under the recessed top floor; top of the darker ground floor; flat roofs, their parapet
WH, SILLS = 2.04, (21.30, 25.63, 29.98)                    # windows of the second to fourth floor: height and sills
S5, H5 = 34.45, 2.55                                       # top floor
CH = (23.90, 28.25, 32.60)                                 # heads of the curtain walls
JOINT = (24.45, 28.82, 33.2)
SOUTH = NS(T=I, at=(0, 0), rot=0, name="south wing", x=(-12.36, 19.0), y=(-11.42, 11.1), roof=(-12.92, 19.42, -13.47, 12.92), up=(-6.6, 12.6), rec=(-10.42, 17.12), ax=[-8.74 + 6.06 * k for k in range(5)], pipes=[-5.65, .40, 6.44, 12.48])
NORTH = NS(T=N, at=NO, rot=NA, name="north wing", x=(-14.4, 17.15), y=(-11.25, 11.0), roof=(-16.62, 17.6, -13.35, 12.92), up=(-8.1, 11.1), rec=(-12.68, 14.88), ax=[-11.0 + 6.05 * k for k in range(5)], pipes=[-7.98, -1.92, 4.12, 10.18])
WALL, WT, TAUPE, TT = "stucco_smooth", 126, "stucco_taupe", 134        # rendered walls; the darker coat of the recessed top floor
SOFFIT, ST = "stucco_taupe", 72
LOW, LT = "stucco_tan", 44                              # ground floor, block beside the entrance
STONE, TRIM, FR, GL = "stucco_sand", "cast_stone", "paint_white", "glass_window"
METAL, PIPE, DECK = "paint_charcoal", "paint_grey", "roof_membrane"
SILL = dict(h=.18, out=.06, ext=.05, mat=TRIM)
W4 = Window(2.86, WH, Fixed(2, [.75], muntin=.05), div_x=[0], mat=FR, glass=GL, frame=.065, mullion=.13, depth=.13, sill=SILL, use="office")
T4 = Window(4.20, H5, Fixed(2, [.76], muntin=.05), div_x=[0], mat=FR, glass=GL, frame=.065, mullion=.15, depth=.10, use="office")
T3L = Window(3.44, H5, Fixed(2, [.76], muntin=.05), div_x=[-.36], lights={(0, 0): Fixed(1, [.76], muntin=.05)}, mat=FR, glass=GL, frame=.065, mullion=.15, depth=.10, use="office")
T3R = Window(3.44, H5, Fixed(2, [.76], muntin=.05), div_x=[.36], lights={(1, 0): Fixed(1, [.76], muntin=.05)}, mat=FR, glass=GL, frame=.065, mullion=.15, depth=.10, use="office")
G1 = Window(2.13, 1.77, Fixed([.19, .81], [.17, .83], muntin=.055), mat=FR, glass=GL, frame=.05, depth=.50, use="office")
G2 = Window(.34, 1.28, Fixed(1, 1), mat=FR, glass=GL, frame=.03, depth=.30, sill=dict(h=.07, out=.04, ext=0, mat=TRIM), use="office", lod2=False)


def foot(b, a, c, below=.5):
    """Lowest drawn ground along a line, less a little."""
    t = np.linspace(0, 1, 9)[:, None]; q = np.array(a) + (np.array(c) - a) * t; return float(np.nanmin(b.ground(q[:, 0], q[:, 1]))) - below


def soffit(y): return RIDGE - KF * abs(y) - DROP
def raised(y): return RIDGE - KB * y - DROP


def slot(f, u, z0, z1):
    """Narrow upright window, its lowest third a pane of its own."""
    f.put(Window(.26, z1 - z0, Fixed(1, [.3], stile=.02, muntin=.04), mat=FR, glass="glass_dark", frame=.02, depth=.12, use="stair", lod2=False), u, z0)


def slots(f, u, zs=((21.4, 23.4), (24.95, 27.65), (29.1, 32.1))):
    for z0, z1 in zs: slot(f, u, z0, z1)


def curtain(f, u0, u1, cols, zs, kinds, *, doors=None, room=None, use="office", depth=.10, glass=GL, strong=None, lod2=True, **k):
    """A field of curtain wall: cols = places of the uprights, zs = heights of the transoms from below, kinds = one letter per row: v glass, p white panel."""
    w, h = u1 - u0, zs[-1] - zs[0]
    f.put(Glazing(w, h, [(x - u0) / w for x in cols] or 1, [(z - zs[0]) / h for z in zs[1:-1]] or 1, cap=(.075, .06), hcap=(.06, .05), mat=FR, mtint=116, glass=glass, spandrel=[j for j, q in enumerate(kinds) if q == "p"], spandrel_mat="metal_panel_light", depth=depth, doors=doors, use=use, strong=strong or {}, lod2=lod2, **k),
          (u0 + u1) / 2, zs[0], use=use, **({} if room is None else dict(room=room)))


def rows(foot_, heads, top=None):
    """Transoms and rows of a curtain wall that runs through several storeys: glass in three rows, two white panels before the floor."""
    zs, ks = [foot_], ""
    for i, h in enumerate(heads):
        for z, q in ([(h - 3.85, "p"), (h - 3.30, "p")] if i else []) + [(h - 2.55, "v"), (h - .55, "v"), (h, "v")]:
            if z > zs[-1] + .12: zs.append(round(z, 3)); ks += q
    if top: zs += [round((heads[-1] + top) / 2, 3), top]; ks += "pp"
    return zs, ks


# ---------------------------------------------------------------------------------------------------------------- the two wings
def wing(b, W):
    """Walls of a wing: standard windows, top floor set back a hand's breadth under the eaves, raised wall behind."""
    T = W.T; (x0, x1), (y0, y1), (r0, r1) = W.x, W.y, W.rec; c0, c1 = W.up[0] + .3, W.up[1] - .3; south = W is SOUTH
    P = [T(x0, y0), T(x1, y0), T(x1, y1), T(x0, y1)] if south else [T(x0, y0), T(x1, y0), T(x1, y1), N(-13.67, y1), N(x0, 10.1)]
    top = [SB, soffit(y0), soffit(y1), soffit(y0)] if south else [SB, soffit(y0), soffit(y1), soffit(y1), soffit(y0)]
    w = b.walls(P, top, [foot(b, p, q) for p, q in zip(P, P[1:] + P[:1])], WALL, name=W.name, tint=WT, shadow=False, thrift="far")
    w[1].gable((-y0, RIDGE - DROP), (y1 - y0, soffit(y1))); g = w[len(P) - 1]; yy = y1 if south else 10.1; g.gable((0, soffit(yy)), (yy, RIDGE - DROP))
    w.zone(-9, BASE, LOW, tint=LT); f = w[0]; u = lambda x: x - x0
    for i, z in enumerate(SILLS): f.row(W4, z, [u(x) for x in W.ax], use="office")
    ground(b, W, f, u); band = Profile(0, 0).to(.10, 0).to(.10, .22).to(.03, .30).to(0, .30)
    joints(f, up=[(u(x + d), z0, z1) for x in W.ax for d in (-1.43, 1.43) for z0, z1 in ((BASE, 21.1), (23.34, 25.4), (27.67, 29.8), (32.02, SB))] + [(u(x), BASE, SB) for x in W.pipes], level=[(z, 0, f.L) for z in JOINT] + [(20.05, 0, f.L)])
    slots(g, yy - (y0 + (1.1 if south else .8))); slots(w[1], 1.17 if south else .75)
    # ---------------------------------------------------------------- top floor: the wall steps back between the two ends
    q = [T(x0, y0), T(r0, y0), T(r0, y0 + .25), T(r1, y0 + .25), T(r1, y0), T(x1, y0)]; h = b.walls(q, [soffit(y0), soffit(y0), soffit(y0 + .25), soffit(y0), soffit(y0)], SB, WALL, closed=False, name=W.name + ", top floor", tint=WT, shadow=False, collide=False)
    t = h[2]; v = lambda x: x - r0; ax = [W.ax[0] + .38] + W.ax[1:4] + [W.ax[4] - .38]
    [h[i].zone(SB, 45, TAUPE, tint=TT) for i in (1, 2, 3)]; t.row(T4, S5, [v(x) for x in ax[1:4]], use="office"); t.put(T3L, v(ax[0]), S5, use="office"); t.put(T3R, v(ax[4]), S5, use="office")
    with t.on() as p:
        for x, a in zip(ax, (1.72, 2.1, 2.1, 2.1, 1.72)): p.quad((v(x) - a, -.006, S5 + H5), (v(x) + a, -.006, S5 + H5), (v(x) + a, -.006, S5 + H5 + .38), (v(x) - a, -.006, S5 + H5 + .38), LOW, tint=122, lod=MID)
        p.box(0, t.L, -.40, 0, SB, SB + .28, TRIM, skip="B", tint=112, lod=ALL)
    # ---------------------------------------------------------------- behind: the raised part of the roof has a wall of its own
    f = w[2]; v = lambda x: x1 - x
    if south:
        for z in SILLS: f.row(W4, z, [v(x) for x in W.ax], use="office")
        f.row(T4, S5, [v(x) for x in W.ax[1:4]], use="office"); f.put(T3R, v(ax[0]), S5, use="office"); f.put(T3L, v(ax[4]), S5, use="office"); f.row(Window(2.86, 1.6, Fixed(2, 1, muntin=.05), div_x=[0], mat=FR, glass=GL, frame=.065, mullion=.13, depth=.14, use="office"), 17.55, [v(x) for x in W.ax], use="office")
        joints(f, up=[(v(x + d), z0, z1) for x in W.ax for d in (-1.43, 1.43) for z0, z1 in ((23.34, 25.4), (27.67, 29.8), (32.02, 34.3))], level=[(z, 0, f.L) for z in JOINT]); w.band(BASE, band, TRIM, sides=[f.i], tint=112, lod=MID)
    if not south: f.zone(37.1, 45, TAUPE, tint=TT)
    b.walls([T(c1, y1), T(c0, y1)], raised(y1), soffit(y1) - .02, WALL if south else TAUPE, closed=False, name=W.name + ", raised wall", tint=WT if south else TT, shadow=False, collide=False); yk = DROP / (KF - KB)
    with b.at(*W.at, 0, rot=W.rot) as p:
        for x, s in ((c1, 1), (c0, -1)):
            r = [(x, yk, raised(yk)), (x, y1 + 1.5, RIDGE - KF * (y1 + 1.5) - .05), (x, y1 + 1.5, raised(y1 + 1.5))]; p.poly(r[::s], WALL, tint=WT)
            ye, xa, xb = y1 + 1.5, max(x, x - s * .03), min(x, x - s * .03); p.quad((xa, ye, RIDGE - KF * ye), (xb, ye, RIDGE - KF * ye), (xb, ye, raised(ye)), (xa, ye, raised(ye)), WALL, tint=WT, lod=MID)
        for x, s in ((c1 - .03, -1), (c0 + .03, 1)):                              # the same step seen from under the raised eaves
            eb = W.roof[3]; e = eb - .01; lo = lambda y: RIDGE - KF * y; zb = lo(eb); p.poly([(x, y1, soffit(y1)), (x, eb - .45, soffit(eb - .45)), (x, eb - .45, zb - .62), (x, eb - .28, zb - .62), (x, eb - .28, zb - .35), (x, e, zb - .35), (x, e, lo(e)), (x, y1 + 1.5, lo(y1 + 1.5)), (x, y1 + 1.5, raised(y1 + 1.5)), (x, y1, raised(y1))][::s], TAUPE, tint=TT, lod=MID)
        for x in W.pipes + ([-13.6] if not south else []): pipe(p, x, y0)
        if south:
            for x in W.pipes: p.pipe([(x, y1 + 1.7, raised(12.8) - .2 if c0 < x < c1 else soffit(12.8) - .1), (x, y1 + .2, 37.6), (x, y1 + .2, 16.0)], .07, PIPE, n=(6, 3, 0), lod=MID)
    return w


def pipe(p, x, y):
    """Downpipe: from the gutter slantwise back to the wall, then down before it, with a clip at every joint."""
    p.pipe([(x, y - 1.75, 38.30), (x, y - .20, 37.35), (x, y - .20, 16.0)], .075, PIPE, n=(8, 4, 0), lod=MID)
    for z in JOINT + (22.0, 26.6, 31.0): p.box(x - .11, x + .11, y - .24, y, z - .05, z + .05, PIPE, skip="B", lod=FINE)


def ground(b, W, f, u):
    """Ground floor: broad windows in deep reveals under pale lintels, a slit on either side, stone benches and a lamp over every window."""
    for i, x in enumerate(W.ax):
        f.put(G1, u(x - .06), 17.40, use="office"); [f.put(G2, u(x - .06 + d), 17.64, use="office") for d in (-1.94, 1.94)]
        with f.on(u(x - .06)) as p:
            p.box(-1.065, 1.065, -.012, 0, 19.17, 19.50, "limestone_plain", skip="B", lod=MID); p.box(-1.10, 1.10, -.05, 0, 17.27, 17.40, TRIM, skip="B", lod=FINE, tint=112)
            if W is SOUTH:
                p.box(-2.15, 2.15, -.95, -.02, 16.74, 16.86, "concrete_smooth", skip="B", lod=MID); [p.box(d - .17, d + .17, -.86, -.02, 15.9, 16.74, "concrete_smooth", skip="BTD", lod=FINE) for d in (-1.3, 1.3)]; p.collide_box(-2.15, 2.15, -.95, 0, 16.0, 16.86)
        if W is SOUTH:
            with f.on(u(x - .06), 19.80) as p: p.wall_light("flood")
    joints(f, up=[(u(x - .06 + d), 19.5, BASE) for x in W.ax for d in (-1.065, 1.065)] + [(u(x + d), 16, BASE) for x in W.pipes for d in (-.35, .35)], level=[(19.45, 0, f.L)])


EDGE = [(-.46, -.25), (-.46, -.63), (-.27, -.63), (-.27, -.36), (.012, -.36), (.012, .015), (-.05, .048)]                   # section of the metal edge: out, up from the edge of the tiles


def eaves(p, path):
    """Metal edge of a roof: the section stays upright at every corner, so that the runs along the eaves and up the gables meet (a sweep leaves a wedge open there)."""
    Q = np.array(path, float); D = np.diff(Q[:, :2], axis=0); D /= np.linalg.norm(D, axis=1)[:, None]; S = np.c_[D[:, 1], -D[:, 0]]; a, c = np.r_[S[:1], S], np.r_[S, S[-1:]]; M = (a + c) / (1 + (a * c).sum(1))[:, None]
    for l, pr in ((0, EDGE), (1, EDGE[:5] + [(.012, .03)]), (2, [(-.46, -.5), (.012, -.4), (.012, .03)])):
        R = np.stack([np.c_[Q[:, :2] + M * o, Q[:, 2] + z] for o, z in pr], 1)
        for i in range(len(Q) - 1): [p.quad(R[i, j], R[i + 1, j], R[i + 1, j + 1], R[i, j + 1], METAL, lod=(l,)) for j in range(len(pr) - 1)]
        if l < 2: p.poly(R[0], METAL, lod=(l,)); p.poly(R[-1][::-1], METAL, lod=(l,))


def tiles(b, W):
    """Tiled roof: one slope to the front, behind it two low slopes and between them the raised one; grey metal eaves in two steps, soffits along the slope."""
    T = W.T; e0, e1, ef, eb = W.roof; l0, l1 = W.up; c0, c1 = l0 + .3, l1 - .3
    def lean(r, z, k): return b.roof([T(*p) for p in r], z=z, pitch=float(np.degrees(np.arctan(k))), gables=(1, 2, 3), caps=False, mat="roof_tile", tint=255)
    r = lean([(e0, ef), (e1, ef), (e1, 0), (e0, 0)], RIDGE + KF * ef, KF); lean([(e1, eb), (c1, eb), (c1, 0), (e1, 0)], RIDGE - KF * eb, KF); lean([(c0, eb), (e0, eb), (e0, 0), (c0, 0)], RIDGE - KF * eb, KF); lean([(l1, eb), (l0, eb), (l0, 0), (l1, 0)], RIDGE - KB * eb, KB)
    r._cap((*T(e0, 0), RIDGE), (*T(e1, 0), RIDGE))
    zf, zb, zr = RIDGE + KF * ef, RIDGE - KF * eb, RIDGE - KB * eb
    low = [(c0, eb, zb), (e0, eb, zb), (e0, 0, RIDGE), (e0, ef, zf), (e1, ef, zf), (e1, 0, RIDGE), (e1, eb, zb), (c1, eb, zb)]; high = [(l1, .9, RIDGE - KB * .9), (l1, eb, zr), (l0, eb, zr), (l0, .9, RIDGE - KB * .9)]
    with b.at(*W.at, 0, rot=W.rot) as p:
        for q in (low, high): eaves(p, q)
        i = .4; s = lambda x, y, k: (x, y, RIDGE - k * abs(y) - DROP)
        for (xa, xb), (ya, yb), k in (((e0 + i, e1 - i), (ef + i, 0), KF), ((e0 + i, c0), (0, eb - i), KF), ((c1, e1 - i), (0, eb - i), KF), ((l0 + i, l1 - i), (0, eb - i), KB)): p.quad(s(xa, ya, k), s(xa, yb, k), s(xb, yb, k), s(xb, ya, k), SOFFIT, tint=ST)
        # pale strips of sheet metal: gutters at the foot of the two steps, trims along the gables (orthophoto of October 2025, aerial photographs of June 2024)
        for l, dz in ((0, .035), (1, .08)):
            t = lambda x, y: (x, y, RIDGE - KF * abs(y) + dz)
            for xa, xb, ya, yb, m in ((l1 - .02, l1 + .36, .7, eb - .02, 100), (l0 - .36, l0 + .02, .7, eb - .02, 100), (e0 + .02, e0 + .22, ef + .02, 0, 92), (e0 + .02, e0 + .22, 0, eb - .02, 92), (e1 - .22, e1 - .02, ef + .02, 0, 92), (e1 - .22, e1 - .02, 0, eb - .02, 92)): p.quad(t(xa, ya), t(xb, ya), t(xb, yb), t(xa, yb), "metal_panel_light", tint=m, lod=(l,))
    return r


def end(b, W, k, x, ya, yb, yc, yd, o1, o2, o3, win):
    """What stands before the gable of a wing: a bay with a flat cornice, a shaft without windows, a lower part whose outer corner is glass. k: 1 at the right end of the wing, -1 at the left one;
    ya to yd: where they begin and end along the gable, o1 to o3: how far they stand out; win: middle of the windows in the bay."""
    T = lambda o, y: W.T(x + k * o, y); D = lambda *q: list(q) if k > 0 else list(q)[::-1]                                       # paths run counter-clockwise at either end
    P = D(T(0, ya), T(o1, ya), T(o1, yb), T(o2, yb), T(o2, yc), T(o3, yc), T(o3, yd), T(0, yd)); Z = D(36.6, 36.6, 42.4, 42.4, 42.4, COP, COP); w = b.walls(P, Z, [foot(b, p, q) for p, q in zip(P, P[1:])], WALL, closed=False, name=W.name + ", end", tint=WT, shadow=False)
    n = len(P) - 1; S = lambda i: w[i] if k > 0 else w[n - 1 - i]; at = lambda f, o, y: f.u_of(*T(o, y)); w.zone(-9, BASE, LOW, tint=LT); [S(i).zone(SB, 36.6, TAUPE, tint=TT) for i in (0, 1)]
    f = S(1); u = lambda y: at(f, o1, y); a, c = sorted((u(win - 2.13), u(win + 2.13))); m = (a + c) / 2
    curtain(f, a, c, [m - .33, m + .33], [S5 + .12, S5 + 2.35], "v", room=11, strong={1: (.10, .07), 2: (.10, .07)}); H = [h - .38 for h in CH]; zs, ks = rows(20.95, H); curtain(f, a, c, [m - .33, m + .33], zs, ks, room=12, strong={1: (.10, .07), 2: (.10, .07)})
    if W is SOUTH: curtain(f, a, c, [m - .33, m + .33], [17.4, 18.9, 19.5], "vv", room=13)
    for i in (0, 1): w.band(SB, Profile(0, 0).to(.13, 0).to(.13, .28).to(0, .28), TRIM, sides=[S(i).i], tint=112, lod=MID)
    joints(f, level=[(z, 0, f.L) for z in JOINT + (BASE,)]); joints(S(0), level=[(z, 0, S(0).L) for z in JOINT]); joints(S(3), level=[(z, 0, S(3).L) for z in JOINT + (37.4, BASE)]); g = S(5); slots(g, at(g, o3, yc + .7), ((21.4, 23.4), (24.95, 27.65), (29.1, 32.1), (34.3, 37.0)))
    zs, ks = rows(20.95, H); zs += [zs[-1] + .55, zs[-1] + 1.10, S5 + .4, S5 + 1.95, S5 + 2.5]; ks += "ppvvv"                      # glass round the outer corner of the lower part
    for h, a, c in ((g, at(g, o3, yd - 1.75), at(g, o3, yd - .10)), (S(6), at(S(6), o3 - .10, yd), at(S(6), .15 if o3 < 1.9 else .35, yd))): curtain(h, min(a, c), max(a, c), [], zs, ks, room=14, use="stair")
    joints(g, level=[(z, 0, g.L) for z in JOINT + (BASE,)])
    for q in (D(T(0, yb), T(min(o1, o2), yb)), D(T(o3, yc), T(0, yc))): b.walls(q, 42.4, FLAT - .1, WALL, closed=False, name=W.name + ", side of the shaft", tint=WT, shadow=False, collide=False)
    # ---------------------------------------------------------------- cornice slab and roofs
    r = ccw([T(-.1, ya - .72), T(o1 + .72, ya - .72), T(o1 + .72, yb), T(-.1, yb)]); b.extrude(r, 36.52, 37.04, WALL, bottom=True, cap_mat=DECK, tint=WT + 4, bevel=0)
    q = D(T(0, ya + .35), T(o1 - .35, ya + .35), T(o1 - .35, yb)); b.walls(q, COP, 37.0, WALL, closed=False, name=W.name + ", parapet of the bay", tint=WT, shadow=False, collide=False); b.flat_roof(ccw([T(0, ya + .35), T(o1 - .35, ya + .35), T(o1 - .35, yb), T(0, yb)]), FLAT, DECK, parapet=COP - FLAT, thick=.25, wall_mat=WALL)
    b.flat_roof(ccw([T(0, yb), T(o2, yb), T(o2, yc), T(0, yc)]), 42.1, DECK, parapet=.3, thick=.25, wall_mat=WALL); b.flat_roof(ccw([T(0, yc), T(o3, yc), T(o3, yd), T(0, yd)]), FLAT, DECK, parapet=COP - FLAT, thick=.25, wall_mat=WALL)
    return w


# ---------------------------------------------------------------------------------------------------------------- between the wings
XB, XC, XP, XQ, XE = -32.15, -29.2, -27.0, -15.68, SOUTH.x[0]     # block, curtain wall, stone front, its right end, gable of the south wing
YC, YP, YB, YL = -8.4, -9.6, -4.9, -6.3                          # curtain wall, stone front, block, wall behind the loggia
XW = (XB - NO[0] - 10.0 * _s) / _c                               # where the west wall of the link meets the block (frame of the north wing)
O0, O1, OH = -23.87, -18.80, 32.26                                # the tall opening in the stone front


def link(b):
    """West wall beside the north wing, block without windows, curtain wall, right wall; behind them the back of the link."""
    o = Outline().add("west", N(17.15, -10.0), COP).add("block", N(XW, -10.0), 39.4).add("block", (XB, YB), 39.4).add("side", (XC, YB), 33.62).add("glass", (XC, YC), 33.62); p = o.p + [(XP + .02, YC)]
    w = b.walls(p, o.z, [foot(b, a, c) for a, c in zip(p, p[1:])], WALL, closed=False, name="link", tint=WT, shadow=False); w.zone(-9, BASE, LOW, tint=LT)
    [w[i].zone(-9, 45, LOW, tint=LT) for i in (1, 2)]; f = w[0]; D2 = Window(2.1, WH, Fixed(2, [.75], muntin=.05), div_x=[0], mat=FR, glass=GL, frame=.065, mullion=.11, depth=.13, sill=SILL, use="office")
    for z in SILLS + (S5 - .3,): f.put(D2, 2.0, z, use="office")
    f.put(Window(1.2, 1.8, Fixed(2, [.17, .83], muntin=.05), mat=FR, glass=GL, frame=.05, depth=.3, use="office"), 2.65, 17.45); joints(f, up=[(.95, BASE, COP), (3.05, BASE, COP)], level=[(z, 0, f.L) for z in JOINT + (BASE,)]); [joints(w[i], level=[(z, 0, w[i].L) for z in JOINT + (BASE, 37.5)]) for i in (1, 2)]
    zs, ks = rows(21.42, CH, 33.60); f = w[4]; curtain(f, .06, f.L - .035, [.80], zs, ks, room=21); s = w[3]; curtain(s, .05, s.L - .06, [.75, (s.L + .69) / 2, s.L - .8], zs, ks, room=21)
    f.put(Door(.95, 2.45, leaves=1, leaf=Leaf("g", (), stile=.09, kick=.12, handle="pull"), mat=FR, frame=.05, depth=.12, use="lobby", kind="exit", lod2=False), 1.62, 16.28)
    for z in (33.62,): b.sweep([(XC, YB), (XC, YC), (XP, YC)], Profile(-.35, z).to(.07, z).to(.07, z + .12).to(-.35, z + .12), "metal_panel_light", lod=MID)
    with b.at(0, 0, 0, lod=MID) as q: q.handrail([(XC + .12, YB - .1, 33.74), (XC + .12, YC + .12, 33.74), (XP, YC + .12, 33.74)], kind="glass", glass="glass_clear", h=.95, mat="aluminium", post=1.3, n=(6, 4, 3), flange=False)
    # ---------------------------------------------------------------- right of the stone front
    r = b.walls([(XQ, YL), (XQ, YC), (XE, YC)], [FLAT, COP], [33.0, foot(b, (XQ, YC), (XE, YC))], WALL, closed=False, name="right of the entrance", tint=WT, shadow=False); r.zone(-9, BASE, LOW, tint=LT); f = r[1]; u = lambda x: x - XQ; D1 = Window(.95, WH, Fixed(1, [.75], muntin=.05), mat=FR, glass=GL, frame=.06, depth=.13, sill=SILL, use="office", lod2=False)
    for z in SILLS + (S5 - .25,): f.put(D1, u(-14.70), z, use="office")
    f.put(Window(.55, 1.45, Fixed(1, 1), mat=FR, glass=GL, frame=.03, depth=.25, use="office", lod2=False), u(-14.98), 17.65); joints(f, up=[(u(-14.22), BASE, COP)], level=[(z, 0, f.L) for z in JOINT + (20.05,)])
    # ---------------------------------------------------------------- back, towards the garden
    a, c = (XE, SOUTH.y[1]), N(17.15, 11.0); k = b.walls([a, c], COP, foot(b, a, c), WALL, closed=False, name="back of the link", tint=WT, shadow=False); f = k[0]; k.zone(-9, BASE, LOW, tint=LT)
    for z in (S5 + .1, 30.05, 25.75, 21.45): curtain(f, .55, f.L - .55, [.55 + (f.L - 1.1) * q / 4 for q in (1, 2, 3)], [z, z + 1.45, z + 1.98], "vv", depth=.14)
    curtain(f, 1.5, f.L - 1.5, [f.L / 2], [16.25, 18.45, 19.2], "vv", doors={0: Leaf("g", (), stile=.09, kick=.12), 1: Leaf("g", (), stile=.09, kick=.12)}, use="lobby", lod2=False); joints(f, level=[(z, 0, f.L) for z in JOINT])
    b.flat_roof(ccw([N(17.15, -10.0), N(XW, -10.0), (XB + .3, YB), (XC, YB), (XE, YB), (XE, SOUTH.y[1]), N(17.15, 11.0)]), FLAT, DECK); b.sweep([a, c], Profile(-.3, FLAT).to(-.3, COP + .06).to(.05, COP + .06).to(.05, COP - .1).to(0, COP - .1), "metal_panel_light", lod=MID); b.sweep([N(17.15, -10.0), N(XW, -10.0)], Profile(-.3, FLAT).to(-.3, COP + .06).to(.05, COP + .06).to(.05, COP - .1).to(0, COP - .1), "metal_panel_light", lod=MID)
    b.extrude([(XB, YB + .02), (-26.2, YB + .02), (-26.2, YB + 1.75), (XB + .3, YB + 1.75), (XB + .3, -2.73), (XB, -2.73)], FLAT - .1, 39.4, LOW, tint=LT, bevel=0); return w


def ashlar(f, u0, u1, z0, z1, courses, seed, holes=()):
    """Buff slabs in courses of about a metre, every one in its own shade; the joints are the wall that shows between them."""
    rng = np.random.default_rng(seed)
    with f.on(lod=FINE) as p:
        for i, (a, c) in enumerate(zip(courses, courses[1:])):
            if c <= z0 or a >= z1: continue
            cuts, x = [u0], u0 - (.0, .55, .28)[i % 3]
            while x < u1: x += (1.27, 1.02, 1.30, .92)[int(rng.integers(4))]; cuts += [x] if u0 + .35 < x < u1 - .35 else []
            for l, r in zip(cuts, cuts[1:] + [u1]):
                q = Polygon([(l + .004, max(a, z0) + .004), (r - .004, max(a, z0) + .004), (r - .004, min(c, z1) - .004), (l + .004, min(c, z1) - .004)]); t = int(rng.choice((150, 164, 178, 192, 206)))
                for h in holes: q = q.difference(h)
                for g in getattr(q, "geoms", [q]):
                    if g.geom_type == "Polygon" and g.area > .01: s = [tuple(v) for v in np.array(g.exterior.coords)[:-1]]; s = s if g.exterior.is_ccw else s[::-1]; p.poly([(v[0], -.006, v[1]) for v in s], STONE, tint=t, uv=np.array(s) + rng.random(2) * 9)


def portal(b):
    """The stone front: a slab 1.2 m thick with the entrance below and one tall window above, its middle a little lower under a projecting coping."""
    zt, zm = 34.87, 34.42; w = b.walls([(XP, YC + .02), (XP, YP), (XQ, YP), (XQ, YC + .02)], [zt, zm, zt], [foot(b, (XP, YC), (XP, YP), .4), 15.7, foot(b, (XQ, YP), (XQ, YC), .4)], STONE, closed=False, name="stone front", tint=100, shadow=False)
    f = w[1]; u = lambda x: x - XP; C = [15.6, 17.18, 18.2, 19.24, 20.36] + [20.36 + 1.036 * i for i in range(1, 15)]; mid = (u(O0) + u(O1)) / 2; wo = O1 - O0
    for x0, x1 in ((XP, -24.25), (-18.55, XQ)): s = b.walls([(x0, YP), (x1, YP)], zt, zm - .01, STONE, closed=False, name="shoulder of the stone front", tint=100, shadow=False, collide=False); ashlar(s[0], 0, x1 - x0, zm, zt, C, int(-x0))
    n = f.recess(Void(wo, OH - 21.2, depth=1.08, passage=False), mid, 21.2, mat=STONE); d = f.recess(Void(wo, 19.66 - 16.26, depth=.98), mid, 16.26, mat=STONE)
    ashlar(f, 0, f.L, 15.6, zm, C, 3, [Polygon([(u(O0), 21.2), (u(O1), 21.2), (u(O1), OH), (u(O0), OH)]), Polygon([(u(O0), 15), (u(O1), 15), (u(O1), 19.66), (u(O0), 19.66)])]); [ashlar(w[i], 0, w[i].L, 15.6, zt, C, 5 + i) for i in (0, 2)]
    zs, ks = rows(21.2, CH[:2] + (OH,)); v = lambda x: x - O0 + (n.L - wo) / 2; curtain(n, (n.L - wo) / 2 + .02, (n.L + wo) / 2 - .02, [v(x) for x in (-23.17, -21.66, -21.06, -19.48)], zs, ks, room=22, use="office")
    # ---------------------------------------------------------------- the entrance: four leaves under a pale header, dark lights over it
    q = lambda x: x - O0 + (d.L - wo) / 2; L = [(-23.67 + 1.155 * i) for i in range(5)]; lf = lambda k: Leaf("g", (.245, .50, .75), stile=.10, kick=.30, handle=None, muntins=(k, 1), hardware=False)
    d.put(Glazing(wo - .02, 19.66 - 16.26, [(q(x) - q(O0) - .01) / (wo - .02) for x in L], [(19.08 - 16.26) / 3.40, (19.36 - 16.26) / 3.40], cap=(.07, .05), hcap=(.10, .06), mat=FR, mtint=108, glass="glass_dark", spandrel=[1], spandrel_mat=FR, stint=108, panels={(0, 0): FR, (5, 0): FR}, depth=.0, doors={1: Slide(-1), 2: Slide(-1), 3: Slide(1), 4: Slide(1)}, use="lobby", thin={}, strong={}), d.L / 2, 16.26, use="lobby", room=31)
    b.entrance = (-21.36, -8.62)
    with d.on() as p:
        for x in (-22.62, -20.18): p.box(q(x) - .07, q(x) + .07, -.05, 0, 19.36, 19.66, FR, skip="B", lod=FINE, tint=108)
        p.box(q(-21.36) - .06, q(-21.36) + .06, -.08, 0, 19.16, 19.24, "paint_black", skip="B", lod=FINE)
    with b.at(XP, YP, 0) as p:
        for s, h, z, wd in (("EMORY", .245, 18.99, 1.06), ("Children's", .235, 18.67, 1.20), ("Center", .235, 18.34, .87)): p.letters(s, h, "metal_panel_dark", x=u(-17.17), z=z, y=-.012, raised=.018, width=wd, font="STIXGeneral")
        p.letters("2015 Uppergate Drive", .085, "sign_dark", x=u(-17.17), z=17.93, y=-.010, width=1.1, font="DejaVu Sans", weight="bold")
    with b.at(O1, YP, 0, rot=90) as p: p.box(.30, .44, -.02, 0, 17.55, 18.05, "sign_dark", skip="B", lod=FINE)
    # ---------------------------------------------------------------- top
    lid(b, [(XP, YP), (XQ, YP), (XQ, YC), (XP, YC)], zm, STONE)
    for x0, x1 in ((XP, -24.25), (-18.55, XQ)): b.box(x0, x1, YP + .001, YC, zm, zt, STONE, skip="FD", tint=128, bevel=0)
    b.box(-24.30, -18.50, YP - .10, YC, zm, zm + .21, STONE, skip="", tint=140, lod=MID)
    return w


class Slide(Leaf):
    """Leaf of the sliding entrance: a broad light over the whole width, below it three rows with a narrow light towards the middle of the entrance."""
    def __init__(self, side): super().__init__("g", (), stile=.10, kick=.30, handle=None, hardware=False); self.side = side
    def fine(self, p, x0, x1, z0, z1, y, c):
        s, yb = self.stile, y + .03; a, e, lo, hi = x0 + s, x1 - s, z0 + self.kick, z1 - .09; p.frame(x0, x1, z0, z1, (s, s, self.kick, .09), y, yb, FR, lod=FINE); h = (hi - lo) / 4; X = [a, e - .30, e] if self.side < 0 else [a, a + .30, e]
        for i in range(4):
            z = lo + h * i; r = [a, e] if i == 3 else X; p.panes(np.array(r), np.array([z, z + h]), yb, "glass_dark")
            if i: p.mbar(a, z, e, z, .05, y + .004, yb, FR)
        p.mbar(X[1], lo, X[1], lo + 3 * h, .05, y + .005, yb, FR)


def loggia(b):
    """Top floor over the entrance: glass wall behind a terrace, two pairs of columns, a wide flat roof."""
    w = b.walls([(XC, YB), (-27.6, YB), (-27.6, YL), (XQ, YL)], [39.4, 37.4, 37.4], 33.4, LOW, closed=False, name="wall behind the loggia", tint=LT, shadow=False, collide=False); f = w[2]; f.zone(33, 38, TAUPE, tint=TT); u = lambda x: x + 27.6
    curtain(f, .05, u(-19.3), [u(x) for x in (-26.51, -25.1, -23.9, -22.7, -21.35, -20.26)], [33.75, 36.10, 36.68, 37.30], "vvv", room=23); curtain(w[1], .05, w[1].L - .05, [], [33.75, 36.10, 36.68, 37.30], "vvv", room=23)
    lid(b, [(XC + .02, YB), (XC + .02, YC), (XP, YC), (XQ, YC), (XQ, YL), (-27.6, YL), (-27.6, YB)], 33.62, "roof_gravel", tint=140)
    for x in (-26.02, -24.88, -17.86, -16.69): round_post(b, x, -9.12, 33.7, 37.42, .21, SOFFIT, n=(14, 6, 0), collide=False, tint=124)
    for x0, x1 in ((-26.42, -24.48), (-18.26, -16.29)): b.box(x0, x1, -9.36, -8.88, 37.16, 37.42, SOFFIT, skip="T", tint=124, lod=MID)
    r = [(-28.95, -11.85), (-14.12, -11.85), (-14.12, -5.0), (-28.95, -5.0)]; b.extrude(r, 37.41, 37.55, METAL, top=False, tint=140); lid(b, r, 37.41, SOFFIT, down=True, tint=8); b.sweep(r[:2], Profile(0, 37.30).to(.02, 37.30).to(.02, 37.42).to(0, 37.42), METAL, lod=FINE, tint=120)
    A, B, C, D, E, F, G = (-28.95, -11.85, 37.55), (-14.12, -11.85, 37.55), (-14.12, -9.15, 37.77), (-26.85, -9.15, 37.77), (-26.85, -5.0, 37.73), (-28.95, -5.0, 37.69), 37.63      # the rim rises inwards, 0.14 m above the flat part (laser)
    with b.at(tint=225) as p:                                                                                               # all of it bright white in the orthophoto of 2025, half as bright again as the old roofs: one white membrane
        for q in ([A, B, C, D], [A, D, E, F], [B, (*C[:2], 37.55), C], [(*F[:2], 37.55), A, F]): p.poly(q, "roof_tpo")
        p.quad((*C[:2], G), (*D[:2], G), D, C, "roof_tpo", lod=MID); p.quad((*D[:2], G), (*E[:2], G), E, D, "roof_tpo", lod=MID)
    lid(b, [D[:2], C[:2], (-14.12, -5.0), E[:2]], G, "roof_tpo", tint=165)


def shield(b):
    """Yard of the plant between the two roofs: screens of pale metal, cooling tower with two fans, plant room, shaft, two stacks (the thick one came after 2005)."""
    for q in ([(-28.9, 2.2), (-25.3, -5.02), (XE - .5, -5.02)], [(XE - .5, 5.3), (-18.6, 5.3), (-21.0, 10.4)]):
        w = b.walls(q, 41.5, FLAT - .1, "metal_panel_light", closed=False, name="screen", tint=118, shadow=False, collide=False, thick=.12, inner="metal_panel_light"); b.sweep(q, Profile(-.14, 41.49).to(.04, 41.49).to(.04, 41.6).to(-.14, 41.6).to(-.14, 41.49), "metal_panel_light", lod=MID)
    tower(b); m = "metal_panel_light"; x0, x1, y0, y1 = -19.9, -15.5, -3.05, 1.05                                    # plant room, and against the gable a shaft that is higher by 1.3 m
    b.walls([(x1, y1), (x0, y1), (x0, y0), (x1, y0)], 41.4, FLAT - .1, m, closed=False, name="plant room", tint=112, shadow=False, collide=False); b.flat_roof([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 41.25, DECK, parapet=.15, thick=.12, wall_mat=m)
    b.walls([(XE, y1), (x1, y1), (x1, y0), (XE, y0)], 42.8, FLAT - .1, WALL, closed=False, name="shaft in the yard", tint=WT, shadow=False, collide=False); b.flat_roof([(x1, y0), (XE, y0), (XE, y1), (x1, y1)], 42.55, DECK, parapet=.25, thick=.2, wall_mat=WALL)
    stack(b, -15.87, -1.3, 41.2, 46.15, .72); stack(b, -13.87, -1.7, 42.5, 46.85, .48)
    for q in ((x0, x1, y0, y1, FLAT, 41.4), (x1, XE, y0, y1, FLAT, 42.85), (-16.59, -15.15, -2.02, -.58, 41.2, 46.15), (-14.35, -13.39, -2.18, -1.22, 42.5, 46.85)): b.collide_box(*q)                  # what the drone must not fly through


def tower(b):
    """Cooling tower: two cells on one basin, pale casing with louvres on the long sides, fans flush with the deck, five broad blades each (ten dark spots in the orthophoto of 2025); the gratings along it are in the roof file."""
    with b.at(-21.95, 2.35, FLAT, rot=NA) as p:
        p.collide_box(-3.35, 3.35, -2.9, 2.9, 0, 4.74)
        p.box(-3.35, 3.35, -2.9, 2.9, .25, 1.75, "hvac", skip="D", lod=MID); p.box(-3.1, 3.1, -2.2, 2.2, 1.75, 4.62, "hvac", skip="DT"); p.box(-3.16, 3.16, -2.26, 2.26, 4.62, 4.74, "hvac", skip="", tint=168)
        for s in (1, -1): p.quad((s * -2.95, s * -2.21, 1.95), (s * 2.95, s * -2.21, 1.95), (s * 2.95, s * -2.21, 4.45), (s * -2.95, s * -2.21, 4.45), "louver", lod=MID)
        for i, x in enumerate((-1.525, 1.525)):
            with p.at(x, 0, 4.74) as q:
                q.revolve(Profile(1.22, 0).to(1.20, .17).to(1.10, .17).to(1.10, .02), "hvac", n=(20, 10, 0), caps=False, lod=MID, tint=150); q.poly([(1.11 * np.cos(t), 1.11 * np.sin(t), .02) for t in np.arange(12) * np.pi / 6], "shadow_void", lod=ALL)
                for k in range(5):
                    t = k * 2 * np.pi / 5 + .5 * i; u, v = np.array([np.cos(t), np.sin(t)]), np.array([-np.sin(t), np.cos(t)]); f = lambda r, w, z: (*(u * r + v * w), z); q.quad(f(.3, -.19, .07), f(1.05, -.25, .07), f(1.05, .25, .13), f(.3, .19, .13), "hvac", tint=140, lod=MID)
                q.poly([(.4 * np.cos(t), .4 * np.sin(t), .15) for t in np.arange(8) * np.pi / 4], "hvac", tint=120, lod=MID)


def stack(b, x, y, z0, z1, r):
    """Exhaust stack of the laboratories: a silver cylinder with a narrower mouth."""
    with b.at(x, y, 0) as p:
        p.revolve(Profile(r, z0).to(r, z1 - .35).to(r * .82, z1).to(r * .72, z1).to(r * .72, z1 - .5), "aluminium", n=(16, 7, 0), caps=False, lod=MID); p.revolve(Profile(r, z0).to(r, z1), "aluminium", n=(0, 0, 4), lod=FAR)
        for z in np.arange(z0 + 1.2, z1 - .4, 1.5): p.revolve(Profile(r + .012, z).to(r + .03, z + .04).to(r + .012, z + .08), "aluminium", n=(16, 0, 0), caps=False, lod=FINE)


# ---------------------------------------------------------------------------------------------------------------- the block that carries the bridge
def bridgehead(b):
    """Block behind the north wing: flat roof, windows in three bays, those of the top floor low under a dark shade in a field of the darker coat; the bridge leaves it to the north-east."""
    x1, y0, y1, y2, x2, zt = -17.55, 12.97, 37.4, 37.1, -30.95, 37.47; R = [(x1, y0), (x1, 19.5), (x1, 35.0), (x1, y1), (x2, y1)]; low = Window(2.86, 1.6, Fixed(2, 1, muntin=.05), div_x=[0], mat=FR, glass=GL, frame=.065, mullion=.13, depth=.14, use="office")
    w = b.walls(R, zt, [foot(b, p, q) for p, q in zip(R, R[1:])], WALL, closed=False, name="block at the bridge", tint=WT, shadow=False); w.zone(-9, 20.52, LOW, tint=LT); f = w[1]; v = lambda y: y - 19.5; ax = [v(y) for y in (21.95, 27.4, 32.85)]
    for z in SILLS: f.row(W4, z, ax, use="office")
    f.row(Window(2.9, 1.22, Fixed(2, 1, muntin=.05), div_x=[0], mat=FR, glass=GL, frame=.06, mullion=.14, depth=.12, use="office"), 34.98, ax, use="office"); f.row(low, 17.6, ax, use="office"); f.zone(SB, zt, TAUPE, tint=TT)
    cor = Profile(0, 0).to(.06, 0).to(.16, .22).to(.16, .48).to(.04, .60).to(0, .60); w.band(20.52, cor, TRIM, tint=112, lod=MID, tol=(0, .05, .3)); w.band(SB, Profile(0, 0).to(.13, 0).to(.13, .28).to(0, .28), TRIM, sides=[1], tint=112, lod=MID)
    b.box(x1, x1 + .62, 19.7, 34.3, 36.20, 36.36, METAL, skip="L"); joints(f, up=[(u + d, z0, z1) for u in ax for d in (-1.43, 1.43) for z0, z1 in ((23.34, 25.4), (27.67, 29.8), (32.02, SB))], level=[(z, 0, f.L) for z in JOINT]); [joints(w[i], level=[(z, 0, w[i].L) for z in JOINT]) for i in (0, 2)]
    e = w[3]; joints(e, level=[(z, 0, 2.6) for z in JOINT + (35.4,)])
    with e.on(.52, 18.86) as p: p.letters("2015", .40, "metal_panel_dark", y=-.012, raised=.02, width=.70)
    with e.on(.95, 36.72) as p: p.box(-.14, .14, -.03, 0, 0, .16, "shadow_void", skip="B", lod=FINE)
    # west of the bridge the wall ends at the north wing
    q = [(x2, y1), (x2, y2), (-37.40, y2)]; k = b.walls(q, zt, [foot(b, q[0], q[1]), foot(b, q[1], q[2])], WALL, closed=False, name="block west of the bridge", tint=WT, shadow=False); k.zone(-9, 20.52, LOW, tint=LT); f = k[1]; u = lambda x: x2 - x
    for z in SILLS: f.put(W4, u(-33.8), z, use="office")
    f.put(T3L, u(-33.6), S5, use="office"); f.put(low, u(-33.8), 17.0, use="office"); f.zone(SB, 37.0, TAUPE, tint=TT); k.band(20.52, cor, TRIM, sides=[1], tint=112, lod=MID, tol=(0, .05, .3)); joints(f, level=[(z, 0, f.L) for z in JOINT])
    edge = [(x1, y0), (x1, y1), (x2, y1), (x2, y2), (-37.40, y2)]; b.flat_roof(ccw(edge + [N(-13.67, 11.0), N(17.0, 11.0)]), 37.15, DECK); b.sweep(edge, Profile(-.30, 37.15).to(-.30, zt + .05).to(.05, zt + .05).to(.05, zt - .06).to(0, zt - .06), "metal_panel_light", lod=MID, tint=140)
    return w


# ---------------------------------------------------------------------------------------------------------------- canopy, entrance court
def canopy(b):
    """Glass canopy along the whole street front: two decks of clear glass on tapered steel arms, hung from the wall by thin rods, falling to a gutter near the wall."""
    G = lambda y, q: float(np.interp(y, q[0], q[1])); A = NS(x=(-25.75, -13.75), y=(-15.75, -11.35, YP - .05), z=(21.08, 20.72, 21.34), wall=YP, arms=(-24.40, -18.05), end=-9.75); B = NS(x=(-13.5, 19.0), y=(-16.7, -12.55, -11.55), z=(21.08, 20.68, 21.24), wall=-11.42, arms=(-11.65, -5.60, .45, 6.49, 12.53, 18.4), end=-11.62)
    for C in (A, B):
        z = lambda y: G(y, (C.y, C.z)); xs = [C.x[0]] + list(C.arms[1:-1] if C is B else ()) + [C.x[1]]; xs = [C.x[0], *[a for a in C.arms if C.x[0] + 1.6 < a < C.x[1] - 1.6], C.x[1]]
        with b.at(tint=158) as p:
            for a, c in zip(xs, xs[1:]):
                for (ya, za), (yb, zb) in zip(list(zip(C.y, C.z)), list(zip(C.y, C.z))[1:]): p.poly([(a, ya, za), (c, ya, za), (c, yb, zb), (a, yb, zb)], "glass_clear", lod=ALL)
        with b.at(tint=118) as p:
            for y in np.linspace(C.y[0] + .62, C.y[1] - .5, 6): p.box(*C.x, y - .025, y + .025, z(y) - .10, z(y) - .012, "metal_panel_light", skip="LR", lod=FINE)
            for x in np.arange(C.x[0] + 1.21, C.x[1] - .3, 1.21): p.quad((x - .02, C.y[0], C.z[0] + .012), (x + .02, C.y[0], C.z[0] + .012), (x + .02, C.y[1], C.z[1] + .012), (x - .02, C.y[1], C.z[1] + .012), "metal_panel_light", lod=FINE); p.quad((x - .02, C.y[1], C.z[1] - .014), (x + .02, C.y[1], C.z[1] - .014), (x + .02, C.y[0], C.z[0] - .014), (x - .02, C.y[0], C.z[0] - .014), "metal_panel_light", lod=FINE)
            p.box(*C.x, C.y[0] - .05, C.y[0] + .05, C.z[0] - .15, C.z[0] + .02, "metal_panel_light", lod=ALL); p.box(*C.x, C.y[1] - .14, C.y[1] + .14, C.z[1] - .14, C.z[1] - .02, "metal_panel_light", lod=MID); p.box(*C.x, C.y[2] - .05, C.y[2] + .05, C.z[2] - .12, C.z[2] + .02, "metal_panel_light", lod=MID)
            for x in (C.x[0], C.x[1]): p.box(x - .03, x + .03, C.y[0], C.y[1], 20.70, 20.86, "metal_panel_light", lod=FINE)
            for x in C.arms:
                p.slab([(C.end, 20.10), (C.end, 20.56), (C.y[1], 20.58), (C.y[0] + .25, 20.93), (C.y[0] + .25, 20.80)][::-1], x - .085, x + .085, "metal_panel_light", lod=MID); yr = C.y[0] + 1.5
                p.pipe([(x, C.wall - .02, 24.70), (x, yr, z(yr) - .12)], .02, "aluminium", n=(5, 3, 0), lod=MID); p.box(x - .13, x + .13, C.wall - .05, C.wall, 24.55, 24.85, "metal_panel_light", skip="B", lod=FINE)
                p.quad((x - .07, C.y[0], 21.0), (x + .07, C.y[0], 21.0), (x + .07, C.end, 21.0), (x - .07, C.end, 21.0), "metal_panel_light", lod=FAR)
    for x in SOUTH.pipes: round_post(b, x - .05, -11.74, 15.8, 20.3, .065, METAL, n=(10, 5, 0), tint=110)


def court(b):
    """Threshold, round planter of granite rubble, granite blocks between walk and lay-by."""
    z = 16.265; r = [(O0 + .01, YP + .98), (O0 + .01, YP), (-24.6, -10.6), (-24.6, -12.4), (-18.1, -12.4), (-18.1, -10.6), (O1 - .01, YP), (O1 - .01, YP + .98)]; b.poly([(*p, z) for p in ccw(r)], "walk_concrete", lod=ALL); b.collide([(*p, z) for p in ccw(r)], earcut2([np.array(ccw(r), float)])); skirt(b, r[1:-1], z, "walk_concrete")
    c, R, H = (-18.4, -16.1), 1.85, 16.76; t = lambda q, n=28: [(c[0] + q * np.cos(a), c[1] + q * np.sin(a)) for a in np.arange(n) * 2 * np.pi / n]
    with b.at(*c, 0) as p:
        p.revolve(Profile(R - .04, 15.7).to(R - .04, H - .13).to(R + .03, H - .13).to(R + .03, H).to(R - .36, H).to(R - .36, H - .22), "granite_ashlar", tint=96, n=(28, 14, 0), caps=False, lod=MID); p.poly([(q[0] - c[0], q[1] - c[1], H - .14) for q in t(R - .34, 20)], "mulch_bark", lod=MID); p.revolve(Profile(R, 15.7).to(R, H), "granite_ashlar", tint=96, n=(0, 0, 8), lod=FAR)
        for a in range(8): p.collide_quad(*[(np.cos(q) * R, np.sin(q) * R, h) for q, h in ((a * np.pi / 4, 15.8), ((a + 1) * np.pi / 4, 15.8), ((a + 1) * np.pi / 4, H), (a * np.pi / 4, H))])
    for i, (x, y) in enumerate(BLOCKS):
        g = float(b.ground(x, y)); n = .29
        with b.at(x, y, 0, rot=0) as p: p.box(-n, n, -n, n, g - .3, g + 1.12, "granite", tint=132, seed=(37 * i) % 200, collide=True, lod=MID, bevel=.02)


BLOCKS = [(-14.9, -18.05), (-14.5, -16.45), (-13.2, -15.35), (-12.1, -14.3), (-13.6, -20.8), (-14.0, -24.9), (-6.1, -12.75)]


def dock(b):
    """Loading dock at the north end: a flat-roofed box before the foot of the bay, an open steel frame, a wall that hides the steps."""
    x0 = -20.3
    with b.at(*NO, 0, rot=NA) as p:
        w = p.shell([(x0 - 3.1, -10.6), (x0 + .4, -10.6), (x0 + .4, -1.6), (x0 - 3.1, -1.6)], 19.35, 14.7, LOW, tint=LT); f = None
        with w as s:
            f = s.left; f.put(Window(3.0, 3.0, Louver(pitch=.09, mat="metal_panel_light", blade=.08), mat="metal_panel_light", frame=.08, depth=.12, use="lab"), 2.6, 15.35); f.put(Window(3.0, 3.0, Louver(pitch=.09, mat="metal_panel_light", blade=.08), mat="metal_panel_light", frame=.08, depth=.12, use="lab"), 6.3, 15.35)
        p.poly([(x0 - 3.0, -10.5, 19.2), (x0 + .4, -10.5, 19.2), (x0 + .4, -1.7, 19.2), (x0 - 3.0, -1.7, 19.2)], DECK); p.sweep([(x0 + .4, -1.6), (x0 - 3.1, -1.6), (x0 - 3.1, -10.6), (x0 + .4, -10.6)], Profile(-.2, 19.2).to(-.2, 19.42).to(.05, 19.42).to(.05, 19.25).to(0, 19.25), "metal_panel_light", lod=MID)
        xa, xb = x0 - 8.6, x0 - 3.1                                       # open frame over the bay for the lorries
        for y in (-10.4, -1.8): p.box(xa, xb, y - .12, y + .12, 18.75, 19.10, "metal_panel_light", tint=118, lod=MID)
        for x in (xa, xa + 2.75): p.box(x - .12, x + .12, -10.4, -1.8, 18.75, 19.10, "metal_panel_light", tint=118, lod=MID)
        for y in (-8.25, -6.1, -3.95): p.box(xa, xb, y - .07, y + .07, 18.82, 19.02, "metal_panel_light", tint=118, lod=MID)
        for y in (-10.4, -6.1, -1.8): p.box(xa - .1, xa + .1, y - .1, y + .1, 14.7, 18.75, "metal_panel_light", skip="TD", tint=118, collide=True, lod=MID)
    for a, c in ((N(-16.45, 8.5), N(-16.45, 12.9)),): b.garden_wall([a, c], 17.9, LOW, thick=.3, base=14.8, coping=.08, coping_mat=TRIM)


def box_at_the_walk(b):
    """White box beside the walk that comes up from the dock, newer than the survey of 2018. Place, size and height (2.3 m) from three aerial photographs of June 2024 and October 2025, tied together at a corner of the pavement nearby: a flat white lid,
    pale edges, dark below. That it is a case with louvres, a double door towards the drive and a small vent is a guess."""
    x, y, w, d = -7.9, 38.6, 2.55, 5.2; g = [float(b.ground(x + u, y + v)) for u in (-1.6, 0, 1.6) for v in (-2.95, 0, 2.95)]; z = max(max(g) + .03, g[4] + .15); h = 19.2 - z
    b.box(x - 1.6, x + 1.6, y - 2.95, y + 2.95, min(g) - .4, z, "walk_concrete", skip="D", lod=ALL, collide=True)
    with b.at(x, y, z) as p:
        p.louver_house(w, d, h, curb=.15, mat="paint_white", tint=140, far=True, shadow=True)
        with p.at(.55, -1.75, h) as q: q.mushroom_fan(.5, .32, mat="paint_white", tint=120, solid=False)
        with p.at(0, d / 2, 0, rot=180, lod=FINE) as q:
            for s in (-1, 1):
                a, c = sorted((s * .06, s * 1.16)); t = h - .12
                for z0, z1 in ((.17, .32), (.98, 1.07), (t - .13, t)): q.box(a, c, -.06, .02, z0, z1, "paint_white", skip="B", tint=132)
                for u in (a + .035, c - .035): q.box(u - .035, u + .035, -.06, .02, .17, t, "paint_white", skip="B", tint=132)
                q.box(s * .13 - .02, s * .13 + .02, -.11, -.06, .84, 1.16, "sign_dark", skip="B")
                for v in (.36, 1.0, t - .32): q.box(s * 1.19 - .025, s * 1.19 + .025, -.08, -.02, v, v + .11, "metal_panel_dark", skip="B")


def masses(b):
    """What throws the shadow."""
    for W in (SOUTH, NORTH): (x0, x1), (y0, y1) = W.x, W.y; b.shadow(*prism_mesh([W.T(x0, y0), W.T(x1, y0), W.T(x1, y1), W.T(x0, y1)], 14, 38.6))
    b.shadow(*prism_mesh([(19, -9.88), (20.86, -9.88), (20.86, -2.9), (19, -2.9)], 14, 38)); b.shadow(*prism_mesh([(19, -2.9), (20.86, -2.9), (20.86, 2.3), (19, 2.3)], 14, 42.4)); b.shadow(*prism_mesh([(19, 2.3), (20.6, 2.3), (20.6, 8), (19, 8)], 14, 38))
    b.shadow(*prism_mesh(ccw([N(-14.4, -9.8), N(-20.3, -9.8), N(-20.3, -3.2), N(-14.4, -3.2)]), 14, 38)); b.shadow(*prism_mesh(ccw([N(-14.4, -3.2), N(-20.5, -3.2), N(-20.5, 1.7), N(-14.4, 1.7)]), 14, 42.4)); b.shadow(*prism_mesh(ccw([N(-14.4, 1.7), N(-16.4, 1.7), N(-16.4, 8.5), N(-14.4, 8.5)]), 14, 38))
    b.shadow(*prism_mesh(ccw([N(17, -10.0), N(XW, -10.0), (XB, YB), (XC, YB), (XC, YC), (XE, YC), (XE, 11.1), N(17, 11.0)]), 14, 33.6)); b.shadow(*prism_mesh(ccw([N(17, -10.0), N(XW, -10.0), (XB, YB), (-27.6, YB), (-27.6, YL), (XE, YL), (XE, 11.1), N(17, 11.0)]), 33.6, FLAT)); b.shadow(*prism_mesh([(XP, YP), (XQ, YP), (XQ, YC), (XP, YC)], 14, 34.87))
    b.shadow(*prism_mesh([(-28.95, -11.85), (-14.12, -11.85), (-14.12, -5.0), (-28.95, -5.0)], 37.41, 37.63)); b.shadow(*prism_mesh([(XB, YB), (-27.6, YB), (-27.6, -3.15), (XB, -3.15)], 37, 39.4)); b.shadow(*prism_mesh(ccw([(-28.9, 2.2), (-25.3, -5), (-12.9, -5), (-12.9, 5.3), (-18.6, 5.3), (-21, 10.4)]), 37.5, 41.5)); b.shadow(*prism_mesh([(-15.5, -3.05), (XE, -3.05), (XE, 1.05), (-15.5, 1.05)], 41.5, 42.8))
    b.shadow(*prism_mesh(ccw([(-17.55, 13.0), (-17.55, 37.4), (-30.95, 37.4), (-37.4, 37.1), N(-13.67, 11.0), N(17, 11.0)]), 14, 37.47))


def build():
    b = Building("childrens-center", "Emory Children's Center", osm=["way/51313252"], origin=(540.0, 284.66), angle=-36.4); b.thrift = "far"
    for W in (SOUTH, NORTH): wing(b, W); tiles(b, W)
    end(b, SOUTH, 1, 19.0, -9.88, -2.9, 2.3, 8.0, 1.86, 1.88, 1.6, -6.3); end(b, NORTH, -1, -14.4, -9.8, -3.2, 1.7, 8.5, 5.9, 6.1, 2.0, -5.85)
    link(b); portal(b); loggia(b); shield(b); bridgehead(b); canopy(b); court(b); dock(b); box_at_the_walk(b); masses(b)
    for y in (-1.42, .15, 1.70): stack(b, 20.08, y, 42.1, 48.1, .52)          # on the shafts and before the gables: photograph of about 2005, survey of 2018, orthophoto of October 2025
    stack(b, *N(-17.45, -.33), 42.1, 47.95, .62); stack(b, *N(18.06, -.9), FLAT, 47.9, .42); stack(b, *N(18.0, .3), FLAT, 47.9, .34); b.collide_box(19.56, 20.6, -1.94, 2.22, 42.1, 48.1)
    with b.at(*NO, 0, rot=NA) as p: p.collide_box(-18.07, -16.83, -.95, .29, 42.1, 47.95); p.collide_box(17.64, 18.48, -1.32, .64, FLAT, 47.9); p.box(-14.38, -14.0, 10.7, 11.08, 15, BASE - .05, LOW, skip="D", lod=FINE, tint=LT)            # the last: behind a slit of one centimetre at the corner of the ground floor
    with b.at(*NO, 0, rot=NA) as p: p.pipe([(-16.95, -8.25, FLAT), (-16.95, -8.25, 38.0), (-17.3, -8.25, 38.35), (-18.0, -8.25, 38.35), (-18.65, -7.5, 38.35), (-18.65, -4.9, 38.35), (-18.2, -4.2, 38.4), (-17.4, -3.9, 38.95), (-17.4, -3.15, 38.95)], .27, "hvac", n=(10, 6, 0), lod=MID)      # duct on the roof of the bay (survey of 2018)
    b.paving.append(np.round(b.campus(ccw([(-24.6, -12.4), (-18.1, -12.4), (-18.1, -14.6), (-24.6, -14.6)])), 2).tolist())
    b.note("West front of the north wing and its slits: only the southernmost bay is on a photograph, the four others repeat it on the grid of the south wing.")
    b.note("Back of the south wing: windows from two aerial photographs; those of the ground floor stand behind trees and are a guess.")
    b.note("Left side of the curtain wall beside the entrance, wall behind the loggia right of its glass, ground floor of the block at the bridge: hidden on every photograph, a guess.")
    b.note("Loading dock at the north end: outline and roof from two aerial photographs, doors and posts are a guess.")
    b.foot_ok(12, "door at the back of the link: a way out to the wooded slope behind the house, no path there on the photographs from the air", x=-15.16, y=12.11)
    b.note("White box beside the walk behind the house: place, size and height from two aerial photographs of June 2024 and the orthophoto of October 2025; louvres, door and vent are a guess.")
    b.note("Granite blocks at the lay-by: number and row from two photographs, places within a metre.")
    return b


if __name__ == "__main__": build().save(check="--check" in sys.argv)
