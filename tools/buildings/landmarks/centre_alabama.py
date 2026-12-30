"""Alabama Hall (Emory building 3010, OSM way/41109065): residence hall of 1919, an L of two three-storey wings of small marble blocks with peach-coloured marble trim under gable roofs of tile.

Frame: x to the right (south-west) along the court, y into the building (south-east), z = world height. The front gable stands on y = 0, the court lies in the angle of the wings.
Roofs from the 2018 lidar (5 cm); court side, entrance and front gable from the photographs alabama/001 (2008) and Alabama_ent2 (after the renovation of 2013), solved with the roof edges
(0.1 to 0.2 m); south-west gable from the picture of about 1930. South-east and north-east sides are inferred, see the notes."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import *
from kit.openings import _cuts

M, PK, BE, PL, TILE, DK, SOF, WP = "marble_ashlar", "marble_peach", "marble_rosa", "stucco_ivory", "roof_tile", "paint_black", "paint_umber", "paint_white"
SCR, CU, GRAN = "paint_umber", "copper_brown", "granite_ashlar"
X0, XC, XE = .61, 14.27, 43.35                                                      # walls: north-east side, court face of the cross wing, south-west gable
Y0, YL, YB, YK = .0, 9.0, 23.57, 24.62                                                # front gable, front and back of the long wing, back gable of the cross wing
EAVE = [(-.136, -.55), (15.016, -.55), (15.016, 8.265), (43.907, 8.265), (43.907, 24.319), (15.016, 24.319), (15.016, 25.173), (-.136, 25.173)]; ZE, PITCH = 12.40, 26.0
Z = (4.45, 7.43, 10.42); H, W = 1.55, .86                                              # window sills and size
B0, B1 = 3.92, 4.36                                                                  # belt of peach marble
FL = 3.0                                                                             # floor of the entrance


class Screened(Sash):
    """Double-hung window behind an insect screen: white frame, the glazing bars only show as thin greyish lines."""
    def fine(self, p, x0, x1, z0, z1, y, c):
        m = self.m or c.muntin; s, r = self.stile, self.rail; zm = z0 + (z1 - z0) * (1 - self.split)
        for a, b, wb, wt, yy, rows in ((zm - r / 2, z1, r, s, y, self.top), (z0, zm + r / 2, self.foot, r, y + .035, self.bottom)):
            g = yy + (.012 if p.flat else .025); p.frame(x0, x1, a, b, (s, s, wb, wt), yy, g, c.mat, lod=FINE); X, V = _cuts(x0 + s, x1 - s, self.cols), _cuts(a + wb, b - wt, rows)
            for x in X[1:-1]: p.quad((x - m / 2, g - .006, V[0]), (x + m / 2, g - .006, V[0]), (x + m / 2, g - .006, V[-1]), (x - m / 2, g - .006, V[-1]), "paint_grey", tint=95, lod=FINE)
            for z in V[1:-1]: p.quad((X[0], g - .006, z - m / 2), (X[-1], g - .006, z - m / 2), (X[-1], g - .006, z + m / 2), (X[0], g - .006, z + m / 2), "paint_grey", tint=95, lod=FINE)
            p.panes([X[0], X[-1]], [V[0], V[-1]], g, c.glass)
        p.quad((x0, y + .035, zm - r / 2), (x1, y + .035, zm - r / 2), (x1, y, zm - r / 2), (x0, y, zm - r / 2), c.mat, lod=FINE)


def lining(w, h, e=.06, out=.006):
    """Thin edge of peach marble round a window."""
    a = w / 2
    def draw(p):
        p.surround([(a, 0), (a, h), (-a, h), (-a, 0)], P.flat(e, out), PK, lod=FINE)
        for x0, x1, z0, z1 in ((-a - e, -a, 0, h), (a, a + e, 0, h), (-a - e, a + e, h, h + e)): p.quad((x0, -.022, z0), (x1, -.022, z0), (x1, -.022, z1), (x0, -.022, z1), PK, lod=(1,))
    return draw


SILL = dict(h=.06, out=.03, ext=.075, mat=PK)
WIN = Window(W, H, Screened(4, 2, 2, stile=.05), depth=.14, frame=.07, reveal=PK, extra=lining(W, H), sill=SILL, use="bedroom")
BARE = Window(W, H, Sash(4, 2, 2, stile=.05), depth=.14, frame=.07, reveal=PK, extra=lining(W, H), sill=SILL, use="bedroom")
LOW = Window(W, 1.15, Screened(4, 2, 2, stile=.05), depth=.14, frame=.07, sill=dict(h=.07, out=.03, ext=.05, mat=PL), use="bedroom", lod2=False)
VENT = Window(.84, .84, Louver(pitch=.10, mat=SOF), shape="circle", depth=.10, frame=.02, mat=SOF, lod2=False, segs=(20, 10, 4))
BACK = Door(1.0, 2.15, leaves=1, leaf=Leaf("gp", (.5,), stile=.12, kick=.25), mat=WP, frame=.06, depth=.14, use="stair", kind="exit")


def stair_window(f, u, z0=8.50, top=11.68, r=.93):
    """Window of the staircase: three lights under one half-round head, the middle one with an arch of its own (001 and Alabama_ent2)."""
    zs = top - r; f.put(Void(2 * r, top - z0, shape="round", depth=.13, passage=False, reveal=PK, surround=(P.flat(.115, .006), PK), segs=(24, 12, 6)), u, z0)
    with f.on(u, 0, .09) as q, q.at(0, 0, 0, use="stair", floor=FL + 3.0, room=5) as p:
        ri, ro, m = .405, .55, .855; arc = lambda rr, n, a0=0, a1=180: [(rr * np.cos(t), zs + rr * np.sin(t)) for t in np.radians(np.linspace(a0, a1, n))]
        p.pane([(-r, z0), (r, z0)] + arc(r, 13), .03, "glass_window", lod=COARSE); zz = list(np.linspace(z0 + .10, zs - .02, 8))
        for s in (-1, 1):
            p.panes(sorted((s * ro, s * (ro + m) / 2, s * m)), zz, .03, "glass_window"); p.mbar(s * (ro + m) / 2, zz[0], s * (ro + m) / 2, zs, .022, .0, .03, WP)
            p.mbar(s * (ri + ro) / 2, z0, s * (ri + ro) / 2, zs, ro - ri, -.03, .03, WP, lod=MID); p.mbar(s * (m + r) / 2, z0, s * (m + r) / 2, zs, r - m, -.03, .03, WP, lod=MID); p.mbar(s * .135, zz[0], s * .135, zs + .14, .022, .0, .03, WP)
            for z in zz[1:]: p.mbar(min(s * ro, s * m), z, max(s * ro, s * m), z, .022 if z < zz[-1] else .06, .0 if z < zz[-1] else -.02, .03, WP)
        p.panes([-ri, -.135, .135, ri], zz + [zs], .03, "glass_window"); p.pane([(-ri, zs), (ri, zs)] + arc(ri, 9)[1:-1], .03, "glass_window")
        for z in zz[1:]: p.mbar(-ri, z, ri, z, .022, .0, .03, WP)
        p.marc(0, zs, .20, .022, 0, 180, .0, .03, WP, n=9)
        for a in (45, 90, 135): t = np.radians(a); p.mbar(.20 * np.cos(t), zs + .20 * np.sin(t), ri * np.cos(t), zs + ri * np.sin(t), .022, .0, .03, WP)
        cuts = (0, 22.5, 45, 67.5, 90, 112.5, 135, 157.5, 180)
        for a0, a1 in zip(cuts, cuts[1:]): p.pane(sector(0, zs, ro, m, a0, a1, 4), .03, "glass_window")
        for a in cuts[1:-1]: t = np.radians(a); k = a in (45, 90, 135); p.mbar(ro * np.cos(t), zs + ro * np.sin(t), m * np.cos(t), zs + m * np.sin(t), .075 if k else .022, -.03 if k else .0, .03, WP)
        p.marc(0, zs, .70, .022, 0, 180, .0, .03, WP, n=16); p.marc(0, zs, (ri + ro) / 2, ro - ri, 0, 180, -.03, .03, WP, n=14, lod=MID); p.marc(0, zs, (m + r) / 2, r - m, 0, 180, -.03, .03, WP, n=18, lod=MID)
        p.mbar(-r, z0 + .05, r, z0 + .05, .10, -.03, .03, WP, lod=MID)
    with f.on(u) as p: p.plate([(-r - .11, z0 - .80), (r + .11, z0 - .80), (r + .11, z0 - .07), (-r - .11, z0 - .07)], .012, PK, lod=MID, bevel=0); p.box(-r - .13, r + .13, -.045, 0, z0 - .07, z0, PK, skip="B", lod=MID)


def pilaster(b, x, y, d0, d1, w0, w1, z0=B1, z1=11.85):
    """Corner strip of large peach-coloured slabs with a small foot and cap; (x, y): the corner, d0 and d1: directions away from it."""
    q, d0, d1 = np.array([x, y], float), np.array(d0, float), np.array(d1, float); e = .02; o = -(d0 + d1); C = q + o * e; cuts = (z0, 6.9, 9.5, z1)
    for A, B, k, w in ((q + d0 * w0 - d1 * e, C, 0, w0), (C, q + d1 * w1 - d0 * e, 1, w1)):
        for lv, zz in ((FINE, cuts), (COARSE, (z0, z1))):
            for i, (a, c) in enumerate(zip(zz, zz[1:])): u = 3.0 + 2.1 * i + 1.05 * k; h = c - a; b.quad((*A, a), (*B, a), (*B, c), (*A, c), PK, uv=np.array([(u, 1.0), (u + w, 1.0), (u + w, 1.0 + h), (u, 1.0 + h)]) if lv == FINE else None, tint=118 + 9 * i, lod=lv)
    way = [tuple(q + d0 * w0), tuple(q), tuple(q + d1 * w1)]
    b.sweep(way, Profile().to(.045, 0).to(.045, .05).to(.022, .09).to(0, .09), PK, z=z0 - .02, lod=MID, min_out=(0, .03, .2)); b.sweep(way, Profile().to(.03, 0).to(.03, .10).curve(.03, .05).to(.06, .20).to(0, .20), PK, z=z1, lod=MID, min_out=(0, .03, .2))
    for a in ((q + d0 * w0, d1), (q + d1 * w1, d0)): b.quad(*[(*p, z) for p, z in ((a[0], z0), (a[0] - a[1] * e, z0), (a[0] - a[1] * e, z1), (a[0], z1))], PK, lod=FINE); b.quad(*[(*p, z) for p, z in ((a[0] - a[1] * e, z0), (a[0], z0), (a[0], z1), (a[0] - a[1] * e, z1))], PK, lod=FINE)


def gable_trim(f, um, half, vent=True):
    """Peach marble along the slopes and across the foot of a gable, and the round vent with its four keystones."""
    t = np.tan(np.radians(PITCH)); top = lambda d: ZE + .75 * t - .16 + (half - abs(d)) * t; zb = 12.06; h = .32; k = .34 / np.cos(np.radians(PITCH)); inner = lambda d: top(d) - k; w = half - max(0, (zb + h - inner(half)) / t)
    with f.on(um) as p:
        p.plate([(-half, zb), (half, zb), (half, zb + h), (-half, zb + h)], .012, PK, lod=MID, bevel=0)
        for q in ([(-half, zb + h), (-w, zb + h), (0, inner(0)), (0, top(0)), (-half, top(half))], [(w, zb + h), (half, zb + h), (half, top(half)), (0, top(0)), (0, inner(0))]): p.plate(q, .012, PK, lod=MID, bevel=0)
        if not vent: return
        ro, ri, zc = .64, .42, 14.15; A = np.radians(np.linspace(0, 360, 25))
        for a, c in zip(A, A[1:]): p.quad((ri * np.cos(a), -.012, zc + ri * np.sin(a)), (ro * np.cos(a), -.012, zc + ro * np.sin(a)), (ro * np.cos(c), -.012, zc + ro * np.sin(c)), (ri * np.cos(c), -.012, zc + ri * np.sin(c)), PK, tint=142, lod=FINE)
        for a in (0, 90, 180, 270): s = np.radians(a); n, e = np.array([np.cos(s), np.sin(s)]), np.array([-np.sin(s), np.cos(s)]); p.plate([tuple(np.array([0, zc]) + n * r + e * v) for r, v in ((ri - .02, -.07), (ro + .13, -.11), (ro + .13, .11), (ri - .02, .07))], .03, PK, tint=120, lod=FINE, bevel=0)


def downpipe(b, q, out, z1=11.45, z0=B0 + .02, r=.068, gutter=ZE - .16):
    """Round copper pipe with a funnel under the gutter: q = foot in plan (its axis), out = plan point under the gutter."""
    b.pipe([(*out, gutter), (*out, gutter - .30), (*q, z1), (*q, z0 + .16), (q[0], q[1], z0)], r, CU, n=(10, 5, 0), caps=False)
    with b.at(*out, gutter - .28) as p: p.revolve(Profile(r * 1.02, 0).to(r * 2.0, .16).to(r * 2.0, .30), CU, n=(10, 0, 0), caps=False)


def wing_pairs(f, u0, step, n, zs, op=None, half=.79): f.grid(op or WIN, zs, [u0 + step * k + s * half for k in range(n) for s in (-1, 1)])


def build():
    b = Building("alabama" if not os.path.basename(__file__).startswith("_") else "_alabama", "Alabama Hall", osm=["way/41109065"], origin=(105.88, 247.09), angle=-143.7, floors=(3.6, 6.6, 9.6)); b.thrift = "far"
    b.entrance = (XC, 6.4)
    # white marble with soft grey veins in blocks of 0.6 x 0.3 m (001)
    ring = [(X0, Y0), (XC, Y0), (XC, YL), (XE, YL), (XE, YB), (XC, YB), (XC, YK), (X0, YK)]
    w = b.walls(ring, z1=12.45, mat=M, name="hall", tint=255, uvk=(2.0, 1.46)); G, C, N, S, B, R, K, E = w; w.zone(-12, B0, PL); w.zone(B0, B1, BE, tint=150)
    c = (X0 + XC) / 2; m = (YL + YB) / 2
    # front gable: three columns; south-west gable the same
    for f in (G, S, K): f.grid(WIN, Z, [f.L / 2 - 3.6, f.L / 2, f.L / 2 + 3.6]); f.put(VENT, f.L / 2, 14.15 - .42)
    # court side of the cross wing: two windows, entrance and staircase
    y1, y2, yd = C.u_of(XC, 2.27), C.u_of(XC, 3.52), C.u_of(XC, 6.40)
    for i, z in enumerate(Z): C.put(WIN, y1, z); C.put(BARE if i == 2 else WIN, y2, z)
    stair_window(C, yd); entrance(b, C, yd)
    # long wing: a single window beside the inner corner, then six pairs
    N.grid(WIN, Z, [1.15]); wing_pairs(N, 4.30, 4.05, 6, Z)
    # back: pairs at the same spacing over basement windows, door of the back stair
    u = [B.L - v for v in (4.30 + 4.05 * k for k in range(6))]; low = [q for q in u]
    for q in u: B.grid(WIN, Z, [q - .79, q + .79])
    B.grid(LOW, [2.12], [q + s * .78 for i, q in enumerate(u) if i != 3 for s in (-1, 1)])
    B.grid(WIN, Z, [B.L - 1.15])
    E.grid(WIN, Z, [E.L / 2 + 3.95 * k + s * .78 for k in (-2, -1, 0, 1, 2) for s in (-1, 1)]); E.grid(LOW, [1.95], [E.L / 2 + 3.95 * k + s * .78 for k in (-2, -1, 0) for s in (-1, 1)])
    # roof
    r = b.roof(EAVE, ZE, PITCH, gables=[0, 3, 6], mat=TILE, tint=192, name="roof", tiles=dict(seg=2)); r.eaves(w, drop=.15, mat=SOF, far_mat=DK, fascia=Profile(-.026, -.154).to(-.006, -.154).to(-.006, -.004).to(-.026, -.004)); r.gutter(P.gutter(.14, .13), DK, drop=.05, edges=[1, 2, 4, 5, 7])
    for f, um, half in ((G, G.L / 2, G.L / 2), (S, S.L / 2, S.L / 2), (K, K.L / 2, K.L / 2)): gable_trim(f, um, half)
    # corner strips of peach marble
    for q in ((XC, Y0, (-1, 0), (0, 1), .75, .5), (X0, Y0, (0, 1), (1, 0), .5, .75), (XE, YL, (-1, 0), (0, 1), .5, .75), (XE, YB, (0, -1), (-1, 0), .75, .5), (XC, YK, (0, -1), (-1, 0), .5, .75), (X0, YK, (1, 0), (0, -1), .75, .5)): pilaster(b, *q)
    # downpipes
    downpipe(b, (XC + .09, 1.42), (XC + .72, 1.42)); downpipe(b, (XC + 1.95, YL - .09), (XC + 1.30, YL - .72)); downpipe(b, (XE - 1.75, YL - .09), (XE - 1.75, YL - .72)); terrace(b)
    downpipe(b, (XE - 1.75, YB + .09), (XE - 1.75, YB + .70)); downpipe(b, (X0 - .09, 1.5), (X0 - .72, 1.5)); downpipe(b, (X0 - .09, YK - 1.5), (X0 - .72, YK - 1.5))
    # way out of the back stair, down to the paved strip on this side; chimney, hatch and vents of the roof are in tools/buildings/roofs/alabama.json
    z = float(b.ground(XE - u[3], YB + .5)) + .05; B.put(BACK, u[3], z)
    with B.on(u[3] - .95, z + 2.15) as p: p.wall_light()
    notes(b); return b


def entrance(b, f, u):
    """Recessed door under a lintel with the name, a flat arched light with upright bars and a keystone."""
    wd, hd, dp = 1.90, 5.25 - FL, 1.35; f.put(Void(wd, hd + .06, depth=dp, passage=True, reveal="stucco_ivory"), u, FL - .06)
    n = None
    with f.on(u) as p:
        p.quad((-wd / 2, dp, FL - .06), (wd / 2, dp, FL - .06), (wd / 2, dp, 5.25), (-wd / 2, dp, 5.25), "stucco_ivory", lod=FAR)
        s = p.shell([(-wd / 2 - .02, dp), (wd / 2 + .02, dp)], 5.27, z0=FL - .1, mat="stucco_ivory", closed=False, shadow=False)
        with s as q: q[0].put(Door(1.06, 2.16, leaves=1, leaf=Leaf("gg", (.55,), stile=.11, kick=.18, handle="pull", hand="right"), mat=WP, frame=.06, depth=.05, use="lobby", lod2=False), wd / 2 + .02 - .34, FL)
        p.quad((-wd / 2, 0, FL), (wd / 2, 0, FL), (wd / 2, dp, FL), (-wd / 2, dp, FL), "paver_brick", lod=MID); b_ = p; b_.collide_quad((-wd / 2, -.02, FL), (wd / 2, -.02, FL), (wd / 2, dp, FL), (-wd / 2, dp, FL))
        p.box(-wd / 2 - .10, wd / 2 + .10, -.025, 0, 5.25, 5.60, PK, skip="B", lod=MID); p.letters("ALABAMA HALL", .165, "paint_umber", z=5.345, y=-.028, width=1.45)
    f.put(Void(wd, .68, shape="segment", rise=.34, depth=.12, passage=False, reveal=PK, surround=(P.flat(.10, .006), PK), segs=(16, 8, 4)), u, 5.60)
    with f.on(u, 0, .08) as q, q.at(0, 0, 0, use="lobby", floor=FL, room=5) as p:
        R = (.95 ** 2 + .34 ** 2) / (2 * .34); zc = 6.28 - R; zt = lambda x: zc + np.sqrt(R * R - x * x); X = np.linspace(-.95, .95, 13)
        p.pane([(-.95, 5.60), (.95, 5.60)] + [(x, zt(x)) for x in X[::-1]], .03, "glass_window", lod=ALL)
        A = np.degrees(np.arcsin(.95 / R)); p.marc(0, zc, R - .03, .06, 90 - A, 90 + A, -.02, .03, WP, n=12, lod=MID); p.mbar(-.95, 5.63, .95, 5.63, .06, -.02, .03, WP, lod=MID)
        for x, wm in [(-.92, .06), (-.68, .09), (.68, .09), (.92, .06)]: p.mbar(x, 5.60, x, zt(x) - .02, wm, -.02, .03, WP, lod=MID)
        for x in list(np.linspace(-.68, .68, 10)[1:-1]) + [-.80, .80]: p.mbar(x, 5.62, x, zt(x) - .03, .03, .0, .03, WP)
    with f.on(u) as p: p.plate([(-.11, 6.30), (.11, 6.30), (.155, 6.66), (-.155, 6.66)], .03, PK, lod=MID)
    for s in (-1, 1):
        with f.on(u + s * (wd / 2 + .47), 5.62) as p: p.wall_lantern(w=.12, h=.52, out=.24, mat=CU)


def terrace(b):
    """Low wall of rough granite, as high as a seat, round the paved place in front of the door (Alabama_ent2: its top is 0.4 m above the place). Two ways in: along the long wing, and beside the corner
    of the building where the brick path from the north arrives; in the photograph the wall ends 1.7 m before that corner, seen almost along its line."""
    way = [(16.10, .25), (21.25, .25), (21.25, 6.45)]; b.garden_wall(way, top=3.20, mat=GRAN, thick=.42, coping=0)
    p0 = Profile(-.27, 0).to(.27, 0).to(.285, .07).to(.26, .15).to(.17, .19).to(-.17, .19).to(-.26, .15).to(-.285, .07); b.sweep(way, p0, "granite", z=3.18, lod=ALL, closed=False)
    b.paving.append(np.round(b.campus([(XC, .45), (21.05, .45), (21.05, YL), (XC, YL)]), 2).tolist()); b.paving.append(np.round(b.campus([(XC, -1.9), (15.90, -1.9), (15.90, .5), (XC, .5)]), 2).tolist())


def notes(b):
    b.note("South-east side (towards Cox Hall) and north-east side (alley to the hospital): no photograph shows them. Window pairs, belt and corner strips follow the court side, the basement windows follow from the ground, which is 1.5 to 3 m lower there.")
    b.note("South-west gable: three columns of windows after a photograph of about 1930; its corner strips and the vent follow the front gable.")
    b.note("The door inside the entrance recess is seen from one side only; its height and the depth of the recess (1.35 m) are estimated.")


if __name__ == "__main__": build().save(budget=(30000, 9000, 1000), check="--check" in sys.argv)
