"""Emory Clinic, Building A, on Clifton Road: a long white house with thin tiled eaves round flat roofs, a bay with a balustrade in the middle of its street front, a taller
middle block behind it and, on the east, a glass lobby bent round a turning circle under white sails. Way 51302619.

Frame: x to the east, y to the north (0.9 degrees off the compass), z height minus 280 m. The street front looks to -x.
MEASURED: all roofs, eaves, the lobby and the sails from the lidar of 2018 (+-.1 m); places of the windows of the street front from the orthophoto of 2025 (+-.15 m), their heights, the
belt and the mouldings under the eaves from two photographs of 2017 (euhtower/044, /048), solved together (+-.1 m at the top storey, +-.2 m at the ground floor); north side of the middle
block and east side of the north wing from three aerial photographs of June 2024 (+-.3 m); east side of the south wing, its south end, lift tower, south and east fronts of the middle block
from the picture clinic/003 (about 2008), whose camera hangs on the lidar alone (parking deck, local (116.7, -17.3), 22.8 m up; +-.1 m in height, +-.3 m along).
The glass bridge on the south side of the lobby (everything between 13.7 and 19.2 m there) belongs to `clinic-skyway`."""
import os, sys
sys.path.insert(0, os.environ.get("EMORY_KIT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit.mesh import prism_mesh, unit
from centre_hospital import MEMB, level, rect, run
import numpy as np

W, BASE, TILE, SOFF, FR, GREY = "stucco_bright", "concrete_white", "roof_tile", "paint_cream", "paint_white", "aluminium"
DARK, TEAL, TRIM, JOINT = "roof_metal_dark", "paint_green", "metal_taupe_light", "bronze_dark"                   # metal edge of the flat roofs and the gutter let into the tiles; gutter at the eaves; broad edge of the towers and the plant storey; covers of the joints
WHITE, BRIGHT, SHINE = ("roof_tpo", 75), ("roof_tpo", 175), ("roof_tpo", 184)      # membranes as (material, tint), colours of the aerial of October 2025: wings and middle block; towers; lobby
LOW, SMALL = ("roof_membrane_grey", 176), ("roof_membrane", 153)                   # low roof round the planted court; roof of the small court behind the lift tower
EAVE, FLAT, F = 22.35, 23.95, (8.05, 11.4, 14.75, 18.1)       # eave and flat roof of the wings; their floors
XW, XE, YS, YN = 6.83, 28.07, 7.38, 96.72                      # walls of the wings
sash = lambda w, h, light=Sash(2, 1, 1), **kw: Window(w, h, light, depth=.13, frame=.06, mat=FR, sill=dict(h=.07, out=.04, mat=W), use="office", **kw)
SASH, DEEP = sash(1.0, 1.62), sash(1.0, 1.62, Sash(1, 1, 1), lod2=False)      # the second one stands down in the areaway, nobody sees it from afar
TALL = sash(1.0, 2.3)                                          # the two upper storeys of the street front were given taller windows between 2008 and 2017: same heads, sills nearly on the floor
SILLS, TALLS = (8.7, 12.08, 15.46, 18.84), (None, None, 14.78, 18.16)      # heads at 10.32, 13.70, 17.08, 20.46
N_PAIRS = (65.75, 71.2, 76.7, 82.2, 87.7, 93.2)                # middles of the pairs, the two windows stand .95 m to the left and right
S_PAIRS = (37.9, 32.45, 26.95, 21.45, 16.0, 10.45)
ZS, RY = 21.3, 26.5                                            # the top storey of the middle block stands out over the small court from here on; back wall of the recess between the two towers
C, G, R0 = np.array([78.63, 26.47]), np.array([78.5, 26.35]), 23.15   # middle of the sails; middle and radius of the curved glass front
PAVE, YARD = 10.40, 13.92                                      # threshold of the lobby; yard behind the building
EDGE, PARA = 46.05, 11.64                                      # north edge of the walk under the sails, a wall above the garden of the Winship Institute; top of its parapet
SKY = [(48.9, 9.58), (48.73, -1.37), (50.16, -2.89), (55.56, -3.42), (73.55, 2.3)]   # where the roof of the glass bridge begins
arc = lambda r, a: (C[0] + r * np.cos(np.radians(a)), C[1] + r * np.sin(np.radians(a)))
cur = lambda r, a: (G[0] + r * np.cos(np.radians(a)), G[1] + r * np.sin(np.radians(a)))


def pairs(f, ys, rows, axis=1, gap=.95, win=SASH, skip=lambda y, k: False, floors=F, sills=SILLS):
    """Pairs of windows at coordinates ys along a wall, in the given storeys."""
    for k in rows:
        for y in ys:
            for s in (-gap, gap):
                if skip(y + s, k): continue
                u = f.u_of(*((f.a[0], y + s) if axis else (y + s, f.a[1]))); f.put(win, u, sills[k], use="office", floor=floors[k], room=int(y * 3) + 50 * k)


def flat(b, pts, z, roofing, **kw):
    """Flat polygon that looks up, in (material, tint)."""
    level(b, pts, z, roofing[0], tint=roofing[1], **kw)


def body(b, ring, z1, z0=6):
    """Body in the shadow proxy that stands in the ground: no face at its foot."""
    V, T = prism_mesh(np.array(ring, float), z0, z1); b.shadow(V, np.array([t for t in T if t.max() >= len(V) // 2]))


BELT = Profile(0, 0).to(.05, 0).to(.05, .07).to(.012, .10).to(.012, .45).to(.05, .48).to(.05, .55).to(0, .58)      # over the ground floor: two lines and a flat field between them
board = lambda drop: Profile(-.02, -drop - .004).to(.006, -drop - .004).to(.006, -.052).to(-.02, -.052)      # board that closes an eave, 6 mm in front of the edge of the tiles


def tiled(b, ring, z, to, w, edge, gables=(), name=None):
    """Thin eave over a crown moulding, a narrow strip of tiles, the dark gutter let into the slope, the slope itself (31.4 degrees in the lidar) and the flat roof behind its dark metal edge, which runs
    along `edge`, a path counter-clockwise round the flat."""
    r = b.roof(ring, z=z, stages=[stage(run=.36, rise=.21), stage(run=.2, rise=.08, mat=DARK), stage(pitch=31.4, to=to)], deck="roof_tpo", gables=gables, mat=TILE, name=name, tiles=dict(on=True, seg=3), shadow=False)
    r.eaves(w, slope=False, mat=SOFF, drop=.17, far_mat=TEAL, fascia=board(.17), fascia_mat=TEAL); r.gutter(P.gutter(.2, .13), TEAL, edges=[k for k in range(len(ring)) if k not in gables])
    k = (to - z - .29) / np.tan(np.radians(31.4)) + .56; q = np.array(ring, float); lo, hi = q.min(0), q.max(0); s, e, n, o = [k * (g not in gables) for g in range(4)]
    V, T = prism_mesh(np.array(rect(lo[0], hi[0], lo[1], hi[1])), z - .15, to); V[4:, :2] = rect(lo[0] + o, hi[0] - e, lo[1] + s, hi[1] - n); b.shadow(V, T)
    closed = edge[0] == edge[-1]; b.sweep(edge[:-1] if closed else edge, Profile(.09, -.06).to(.09, .07).to(-.10, .07).to(-.10, -.02), DARK, z=to, closed=closed, caps=False, lod=MID, min_out=(0, 0, 0)); return r


def wings(b):
    """The two wings, the raised block between them and the bay in front."""
    s = run(b, [(XW, YS), (XE, YS), (XE, 44.6), (XW, 44.6)], EAVE - .17, mat=W, name="south wing"); n = run(b, [(XW, 52.2), (XE, 52.2), (XE, YN), (XW, YN)], EAVE - .17, mat=W, name="north wing")
    tiled(b, [(5.63, 6.18), (29.27, 6.18), (29.27, 44.62), (5.63, 44.62)], EAVE, FLAT, s, [(8.33, 43.7), (8.33, 8.88), (26.57, 8.88), (26.57, 28.05)], gables=[2], name="south wing")
    tiled(b, [(5.63, 52.18), (29.27, 52.18), (29.27, 97.92), (5.63, 97.92)], EAVE, FLAT, n, [(26.57, 55.4), (26.57, 95.22), (8.33, 95.22), (8.33, 52.4)], gables=[0], name="north wing")
    crown = Profile(0, 0).to(.04, 0).to(.06, .06).to(.17, .2).to(.17, .3).to(0, .3)      # under the eave (2017): a cream cove, a plain frieze, then a dark line over a cream one 0.6 m above the windows
    for w, sd in ((s, [s[0], s[1], s[3]]), (n, [n[1], n[2], n[3]])): w.band(21.87, crown, SOFF, sides=sd, lod=FINE); w.band(21.08, Profile(0, 0).to(.05, 0).to(.05, .12).to(.012, .15).to(0, .15), SOFF, sides=sd, lod=FINE); w.band(21.23, Profile(0, 0).to(.012, 0).to(.012, .14).to(0, .14), "stucco_grey", sides=sd, tint=90, lod=MID)
    m = run(b, [(16.7, 52.3), (5.55, 52.3), (5.55, 43.7), (16.7, 43.7)], 26.45, mat=W, closed=False, name="raised block", shadow=False, collide=False); run(b, [(16.7, 43.7), (16.7, 52.3)], 26.45, 23.0, mat=W, closed=False, shadow=False, collide=False, name="raised block, back")
    k = b.walls(rect(5.55, 16.7, 43.7, 52.3), 26.45, 26.3, W, name="under the raised roof", shadow=False, collide=False); q = rect(7.05, 15.2, 45.2, 50.8); tiled(b, rect(4.35, 17.9, 42.5, 53.5), 26.6, 28.2, k, q + q[:1], name="raised roof"); body(b, rect(6.83, 16.7, 44.6, 52.2), 26.5)
    # street front
    for f, P_, one in ((s[3], S_PAIRS, 42.45), (n[3], N_PAIRS, None)):
        pairs(f, P_, (0, 1), skip=lambda y, q: q == 0 and y > 80); pairs(f, P_, (2, 3), win=TALL, sills=TALLS)      # north of y 80 the ground lies over the sills of the ground floor
        if one: [f.put(TALL if q > 1 else SASH, f.u_of(f.a[0], one), TALLS[q] or v, use="stair", floor=F[q]) for q, v in enumerate(SILLS)]
    for f, xs in ((s[0], (11.4, 22.2)), (n[2], (12.3, 23.2))): [f.put(SASH, f.u_of(x, f.a[1]), SILLS[k], use="office", floor=F[k], room=int(x * 3) + 50 * k) for k in ((0, 1, 2, 3) if f is s[0] else (1, 2, 3)) for x in (xs if k else xs[:1])]      # two single columns at either end
    # toward the yard and the lobby
    E_ = (71.0, 76.5, 82.0, 87.5, 93.0); pairs(n[1], E_, (1, 2, 3)); pairs(n[1], E_, (0,), win=DEEP); [n[1].put(SASH, n[1].u_of(XE, 66.93), SILLS[q], use="stair", floor=F[q], room=930 + q) for q in (1, 2, 3)]; pairs(s[1], (10.2, 15.65, 21.1, 26.55), (2, 3))
    [w.band(10.88, BELT, W, sides=sd, lod=MID) for w, sd in ((s, [s[0], s[3]]), (n, [n[2], n[3]]))]
    for f, a in ((s[3], .3), (n[3], .3), (s[0], .3)):
        for u in ((.35, f.L - .35) if f is s[0] else (.35,) if f is n[3] else (f.L - .35,)):
            with f.on(u, 0) as p: x = float(b.ground(*f.point(u, .2))); p.pipe([(0, -.95, EAVE - .3), (0, -.1, EAVE - 1.2), (0, -.1, x + .25), (0, -.22, x + .1)], .045, FR, lod=MID)
    return s, n


def bay(b):
    """Projecting bay: four storeys, corner strips, cornice, balustrade with short panels, the door under its blue awning."""
    x0, y0, y1 = .5, 45.98, 60.32; w = run(b, [(XW + .1, y1), (x0, y1), (x0, y0), (XW + .1, y0)], 22.1, mat=W, closed=False, name="bay"); f = w[1]; o = .12
    body(b, rect(x0, XW, y0, y1), 22.4)
    for k in (1, 2, 3):      # a single window, three side by side, a single one (aerial of 2025; before the rebuilding three single ones); the two upper storeys as tall as on the wings
        h, z = (2.3, TALLS[k]) if k > 1 else (1.62, SILLS[k]); B = sash(1.05, h); f.put(sash(3.12, h, div_x=[-.52, .52], mullion=.14), f.u_of(x0, 53.35), z, use="office", floor=F[k], room=700 + k)
        for y in (50.15, 56.35): f.put(B, f.u_of(x0, y), z, use="office", floor=F[k], room=700 + k)
        for g in (w[0], w[2]): g.put(B, g.u_of(2.2, g.a[1]), z, use="office", floor=F[k], room=710 + k)
    f.put(sash(1.05, 1.62), f.u_of(x0, 50.15), SILLS[0], use="lobby", floor=F[0])
    z = 7.937; f.put(Door(2.0, 2.45, leaves=2, leaf=Leaf("g", (), stile=.08, handle="long"), side=0, transom=.3, mat=GREY, depth=.2, use="lobby", button=True), f.u_of(x0, 54.1), z); f.put(Window(1.5, 1.85, Fixed(2, 1), depth=.18, frame=.06, mat=GREY, use="lobby"), f.u_of(x0, 57.4), z + .62)
    b.box(-2.6, x0, 52.6, 55.6, z - .5, z, "walk_concrete", skip="DB", collide=True); b.paving.append(np.round(b.campus(np.array([(-2.6, 53.0), (-2.6, 55.2), (-8.6, 55.2), (-8.6, 53.0)], float)), 2).tolist())
    e = run(b, [(XW + .1, y0), (XW + .1, 52.2)], 22.42, mat=W, closed=False, name="bay, side of the court", shadow=False)[0]; [e.put(SASH, 3.1, SILLS[k], use="stair", floor=F[k]) for k in (0, 1, 2, 3)]
    # corner strips, string lines, cornice
    for g, us in ((f, (.55, f.L - .55)), (w[0], (w[0].L - .55,)), (w[2], (.55,))):
        for u in us:
            with g.on(u, 0, lod=MID) as p: p.box(-.4, .4, -.05, 0, 11.45, 21.55, W, skip="DB")
    w.band(10.88, BELT, W, lod=MID); [w.band(v, P.belt(.16, .035), W, lod=MID) for v in (14.6, 17.98)]
    w.band(21.6, Profile(0, 0).to(.05, 0).to(.05, .12).to(.16, .2).to(.30, .26).to(.34, .3).to(.34, .44).to(0, .5), W)
    # balustrade: low wall with piers and open panels
    path = np.array([(XW - .1, y1 + .02), (x0 - .02, y1 + .02), (x0 - .02, y0 - .02), (XW - .1, y0 - .02)]); inner = np.array([(XW - .1, y1 - .28), (x0 + .28, y1 - .28), (x0 + .28, y0 + .28), (XW - .1, y0 + .28)]); flat(b, [inner[i] for i in (0, 1, 2, 3)], 21.44, WHITE)
    for (z0_, z1_, mat) in ((22.1, 22.42, W), (23.08, 23.28, W)):
        for i in range(3):
            a, c, d, e = path[i], path[i + 1], inner[i + 1], inner[i]; b.quad((*a, z0_), (*c, z0_), (*c, z1_), (*a, z1_), mat); b.quad((*d, z0_ - (.7 if z0_ < 22.2 else 0)), (*e, z0_ - (.7 if z0_ < 22.2 else 0)), (*e, z1_), (*d, z1_), mat); b.quad((*a, z1_), (*c, z1_), (*d, z1_), (*e, z1_), mat)
            if z0_ > 23: b.quad((*c, z0_), (*a, z0_), (*e, z0_), (*d, z0_), mat, lod=MID)
    for i, n_ in ((0, 3), (1, 5), (2, 3)):
        a, c = path[i], path[i + 1]; L = np.hypot(*(c - a)); d = (c - a) / L; ang = float(np.degrees(np.arctan2(d[1], d[0])))
        for j in range(n_ + 1):
            u = L * j / n_; g0, g1 = max(u - .3, 0), min(u + .3, L)
            with b.at(*(a + d * (g0 + g1) / 2), 22.42, rot=ang) as p: p.box(-(g1 - g0) / 2, (g1 - g0) / 2, 0, .28, 0, .66, W, skip="DT")
        with b.at(*((a + c) / 2), 22.42, rot=ang, lod=MID) as p:  # vertical bars between the piers
            for j in range(n_):
                m = -L / 2 + L * (j + .5) / n_; k = int((L / n_ - .6) / .32)
                for q in range(k): u = m + (q - (k - 1) / 2) * .32; p.box(u - .055, u + .055, .08, .2, 0, .66, W, skip="DT")
    # blue awning over the door
    with f.on(f.u_of(x0, 55.3), 10.12) as p:
        a, d, h = 2.6, 1.7, 1.0; p.quad((-a, -d, .28), (a, -d, .28), (a, 0, h), (-a, 0, h), "paint_hospital"); p.quad((a, -d, .26), (-a, -d, .26), (-a, 0, h - .03), (a, 0, h - .03), "paint_hospital", lod=MID); p.quad((-a, -d, 0), (a, -d, 0), (a, -d, .28), (-a, -d, .28), "paint_hospital"); p.quad((a, -d + .01, 0), (-a, -d + .01, 0), (-a, -d + .01, .28), (a, -d + .01, .28), "paint_hospital", lod=MID)
        for sx in (-1, 1): t = [(sx * a, 0, 0), (sx * a, -d, 0), (sx * a, -d, .28), (sx * a, 0, h)]; p.poly(t if sx < 0 else t[::-1], "paint_hospital"); p.poly([(x - sx * .01, y, z_) for x, y, z_ in (t[::-1] if sx < 0 else t)], "paint_hospital", lod=MID); p.pipe([(sx * (a - .06), -d + .05, .05), (sx * (a - .06), 0, .05)], .02, GREY, lod=FINE)
        p.mark("light", 0, -.9, .1, light="spot")


def top(b, ring, z, rim=.15, roof=WHITE, edge=GREY, back=W, lip=.22):
    """Flat roof behind a low edge: the edge lies at z, the roof `rim` lower. In the middle stage both lie at z, but the edge keeps its colour: it is the line that draws the house from the air."""
    q = offset_ring(np.array(ring, float), -lip); n = len(ring); flat(b, q, z - rim, roof, lod=FINE); flat(b, q, z, roof, lod=(1,)); flat(b, ring, z, roof, lod=FAR)
    for i in range(n): j = (i + 1) % n; b.quad((*ring[i], z), (*ring[j], z), (*q[j], z), (*q[i], z), edge, lod=MID); b.quad((*q[j], z - rim), (*q[i], z - rim), (*q[i], z), (*q[j], z), back, lod=FINE)


def side(w, axis, v):
    """The longest wall of a run that lies on x = v or y = v."""
    return max((f for f in w.sides if abs(f.a[axis] - v) < .02 and abs(f.e[axis] - v) < .02), key=lambda f: f.L)


def middle(b):
    """Taller middle block: wide windows in its top storey, which stands out over the small court; plant storey; two towers with a recess between them; round glass roof over a stair in the corner; the tiled
    pyramid; plant houses on the roofs."""
    z = 25.84; run(b, [(31.0, 28.05), (31.0, 24.7), (46.9, 24.7)], z, 25.3, mat=W, closed=False, name="beam between the towers", shadow=False, collide=False)
    lo = run(b, [(31.0, 28.05), (31.0, 24.7), (38.0, 24.7), (38.0, RY), (46.85, RY)], 25.3, mat=W, closed=False, name="middle block, south"); level(b, rect(38.0, 46.8, 24.7, RY), 25.3, W, down=True, lod=MID)
    q = run(b, [(XE, 28.05), (31.0, 28.05)], 23.32, 14.4, mat=W, closed=False, name="recess beside the south wing", shadow=False)[0]; [q.put(SASH, 1.95, SILLS[k], use="stair", floor=F[k], room=900 + k) for k in (2, 3)]      # seen only from the air in the south
    m = run(b, [(46.9, 34.6), (44.0, 34.6), (44.0, 44.04), (64.13, 44.04), (64.13, 48.48), (73.72, 48.48), (73.72, 66.34), (27.85, 66.34)], ZS, mat=W, closed=False, name="middle block")
    P2 = [(46.9, 34.6), (44.9, 34.6), (44.9, 41.04), (47.9, 44.04), (64.13, 44.04), (64.13, 48.48), (73.72, 48.48), (73.72, 66.34), (27.85, 66.34)]; t = run(b, P2, z, ZS, mat=W, closed=False, name="middle block, top storey", shadow=False, collide=False)
    level(b, [(44.0, 34.6), (44.9, 34.6), (44.9, 41.04), (47.9, 44.04), (44.0, 44.04)], ZS, W, down=True, lod=MID)
    up = [(27.85, 66.34), (27.85, 55.4), (17.1, 55.4), (17.1, 28.05), (31.0, 28.05)]; run(b, up, z, 23.3, mat=W, closed=False, name="middle block above the wings", shadow=False, collide=False); P1 = [(31.0, 28.05), (31.0, 24.7), (46.9, 24.7)]; top(b, P1 + P2 + up[1:-1], z)
    cut = [(31.0, 28.05), (31.0, 24.7), (38.0, 24.7), (38.0, RY), (46.9, RY)]; body(b, cut + [(46.9, 34.6), (44.0, 34.6), (44.0, 44.04)] + P2[4:] + up[1:-1], z); b.shadow(*prism_mesh(np.array([(43.9, 34.6), *P2[1:4], (43.9, 44.04)]), ZS, z)); b.shadow(*prism_mesh(np.array(rect(38.0, 46.9, 24.7, RY)), 25.3, z))
    fl = (14.6, 18.0, 21.95); hz = (15.55, 18.84, 23.05); at = lambda f, x: f.u_of(x, f.a[1]) if abs(f.dir[0]) > .5 else f.u_of(f.a[0], x); wide = lambda w, n, h=1.7: Window(w, h, Fixed(n, 1, .05), depth=.16, frame=.06, mullion=.06, mat=GREY, use="office")
    row = lambda f, xs, k, v=None: [f.put(SASH, at(f, x), hz[k] if v is None else v, use="office", floor=fl[k], room=int(x * 3)) for x in xs]; two = lambda xs, d: [x + s * d for x in xs for s in (-1, 1)]; high = lambda f, op, x, v=hz[2]: f.put(op, at(f, x), v, use="office", floor=fl[2])
    N, E, K, S_, C_ = [(side(m, *q), side(t, *q)) for q in ((1, 66.34), (0, 73.72), (1, 48.48), (1, 44.04))] + [(side(m, 0, 44.0), side(t, 0, 44.9))]; J, cant = side(t, 0, 64.13), t.sides[2]
    # top storey (photograph clinic/003 for the south and the east, aerials of 2024 for the north; sills from the lidar)
    [high(N[1], wide(1.7, 2), 31.85 + 2.74 * k) for k in range(15)]; [high(E[1], wide(2.0, 2), y) for y in (50.48, 53.23, 56.08, 58.88)]; high(E[1], wide(3.1, 3), 62.23); high(K[1], wide(1.15, 1), 68.65); high(K[1], wide(2.95, 3), 71.6)
    high(S_[1], wide(15.7, 10), 56.1, 23.5); high(J, wide(1.65, 2), 45.05, 23.5); high(J, wide(1.45, 2), 47.45, 23.5); [high(C_[1], wide(1.0, 1, 1.0), y, 24.1) for y in (36.0, 38.1, 40.2)]; cant.put(wide(1.05, 1, 1.0), 2.17, 24.1, use="office", floor=fl[2])
    # the storeys below
    xs = [33.25 + 5.45 * k for k in range(7)]; row(N[0], two(xs, .98), 1); row(N[0], [x for x in two(xs, .98) if x > 44], 0); [row(E[0], two((51.85, 56.85, 61.7), 1.0), k) for k in (0, 1)]; [row(K[0], (68.7,), k) for k in (0, 1)]
    row(S_[0], two((45.6, 50.7, 56.1, 61.4), .95), 1); row(S_[0], two((45.6, 50.7), .95), 0); [row(C_[0], (35.8, 38.8), k) for k in (0, 1)]; front, back = side(lo, 1, 24.7), side(lo, 1, RY); [row(back, (40.1, 43.0), k, v) for k, v in ((0, None), (1, None), (2, 22.9))]
    # mouldings: a double line round the house, a sill under the wide windows, a grey fascia at the top
    out = [N[1], E[1], K[1], S_[1], J]; line = ((21.06, P.belt(.28, .09)), (21.86, P.belt(.18, .06)))
    for v, pr in line: t.band(v, pr, "stucco_grey", sides=out + [cant], lod=MID); lo.band(v, pr, "stucco_grey", sides=[front], lod=MID)
    t.band(22.65, P.belt(.38, .1), "stucco_grey", sides=[N[1], E[1], K[1]], lod=MID); t.band(24.8, P.belt(.12, .05), "stucco_grey", sides=[N[1], E[1], K[1]], lod=MID); t.band(23.1, P.belt(.38, .1), "stucco_grey", sides=[S_[1], J], lod=MID); t.band(25.33, Profile(0, 0).to(.05, 0).to(.05, .1).to(.12, .16).to(.12, .5).to(0, .5), "stucco_grey", sides=out, lod=MID)
    # east end of the narrow court between the two wings, and the underside of the storey that bridges it
    e = run(b, [(XE, 52.2), (XE, 44.6)], 23.32, mat=W, closed=False, name="end of the west court", shadow=False)[0]; [e.put(SASH, u, h, use="stair", floor=g, room=int(u)) for u in (2.3, 5.3) for h, g in zip(SILLS[1:], F[1:])]; b.quad((17.1, 52.2, 23.3), (XE, 52.2, 23.3), (XE, 44.6, 23.3), (17.1, 44.6, 23.3), W, lod=MID)
    # plant storey, one step lower in its south-west corner; the membrane is turned up round its foot. In the corner behind the lobby its white wall runs down to the roof of the annex without a moulding (clinic/003, lidar)
    b.box(64.13, 66.95, 48.33, 48.5, 13.4, z - .3, W, skip="LBDT", bevel=0, lod=ALL)
    ring = [(35.35, 54.7), (57.35, 54.7), (57.35, 48.33), (66.95, 48.33), (66.95, 64.5), (35.35, 64.5)]; w = run(b, ring, 30.48, z - .3, mat=W, name="plant storey", collide=False); top(b, ring, 30.48, edge=TRIM); s = rect(52.6, 57.35, 52.8, 54.7); run(b, s, 28.45, z - .3, mat=W, name="step of the plant storey", collide=False, shadow=False); flat(b, s, 28.45, WHITE)
    w[0].row(Window(2.2, 1.6, Louver(.11), depth=.08, mat=GREY), 27.4, [4.0, 9.0, 14.0], use="stair"); w[5].put(Window(1.6, 1.3, Louver(.11), depth=.08, mat=GREY), 5.0, 27.4, use="stair"); w[1].put(Door(1.0, 2.1, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="service", mark=False), 3.6, z - .1)
    w.band(z - .16, Profile(0, 0).to(.03, 0).to(.03, .56).to(.05, .56).to(.05, .61).to(0, .61), "roof_membrane_grey", sides=[w[3], w[4]], lod=MID)
    # lift tower and the half-round bay on its east side
    T2 = rect(46.8, 53.4, 24.85, 34.6); hi = run(b, T2, 30.2, 13.6, mat=W, name="lift tower", collide=False); top(b, T2, 30.2, .28, roof=BRIGHT, edge=TRIM, lip=.36); south, east = side(hi, 1, 24.85), side(hi, 0, 53.4)
    a = np.radians(np.linspace(-90, 90, 13))
    with b.at(53.3, 29.65, 0) as p: p.revolve(Profile(1.65, 17.2).to(1.65, 25.12).to(1.45, 25.12).to(1.45, 24.92), W, n=(24, 12, 6), arc=(-90, 90), caps=False)
    flat(b, [(53.3, 28.1), *[(53.3 + 1.5 * np.cos(q), 29.65 + 1.5 * np.sin(q)) for q in a], (53.3, 31.2)], 24.93, LOW, lod=MID); flat(b, [(53.3, 28.0), *[(53.3 + 1.65 * np.cos(q), 29.65 + 1.65 * np.sin(q)) for q in a[::4]], (53.3, 31.3)], 25.12, LOW, lod=FAR)
    for v in (19.85, 23.6):  # single windows, a little turned to the south
        with b.at(53.3, 29.65, v, rot=82) as p:
            with p.at(0, -1.63, 0) as q: q.box(-.5, .5, -.05, 0, 0, 1.05, FR, skip="B"); q.box(-.42, .42, -.062, -.05, .08, .97, "glass_dark", skip="B")
    for f, xs, vs in ((east, (26.25, 32.95), (19.9, 24.0)), (south, (50.2,), (19.9, 24.0)), (front, (35.0,), (17.0, 20.4, 24.4))):  # round plaques between the mouldings
        for x in xs:
            for v in vs:
                with f.on(at(f, x), v, lod=MID) as p: p.poly([(.28 * np.cos(q), -.03, .28 * np.sin(q)) for q in np.linspace(0, 2 * np.pi, 12, endpoint=False)], "stucco_grey")
    for v, pr in (*line, (25.4, P.belt(.34, .1))): hi.band(v, pr, "stucco_grey", sides=[east, south] + ([side(hi, 1, 34.6)] if v > 21.5 else []), lod=MID)
    b.sweep([(31.0, 28.0), (31.0, 24.7), (46.8, 24.7)], P.belt(.34, .1), "stucco_grey", z=25.4, lod=MID)
    T1 = rect(31.9, 38.0, 24.75, 31.35); run(b, T1, 30.2, z - .3, mat=W, name="stair head", collide=False); top(b, T1, 30.2, .28, roof=BRIGHT, edge=TRIM, lip=.36)
    # white sunshade over the recess, raised in its middle (lidar: 26.5 at the front, 26.65 at the back, 27.2 in the middle, with the roof and the ground seen through it)
    for x0, x1, h in ((38.05, 41.3, 26.52), (41.3, 43.5, 27.12), (43.5, 46.75, 26.52)):
        for k in range(5): y = 24.72 + .24 * k; b.box(x0 + .05, x1 - .05, y, y + .1, h - .1 + .03 * k, h + .03 * k, FR, skip="D" if k else "", bevel=0, lod=MID)
        for x in (x0, x1 - .1): b.box(x, x + .1, 24.70, 25.80, h - .2, h - .1, FR, bevel=0, lod=FINE); b.box(x + .01, x + .09, 25.6, 25.7, z - .16, h - .2, FR, skip="DT", bevel=0, lod=MID); b.box(x + .01, x + .09, 24.76, 24.86, z - .02, h - .2, FR, skip="DT", bevel=0, lod=FINE)
    # tiled pyramid on a lantern, set across the corner
    c = (37.5, 34.85); D = lambda r: [(c[0], c[1] - r), (c[0] + r, c[1]), (c[0], c[1] + r), (c[0] - r, c[1])]; y = run(b, D(2.75), 28.4, z - .3, mat=W, name="lantern", collide=False, shadow=False); r = b.roof(D(3.7), z=28.5, pitch=27.3, mat=TILE, name="pyramid", tiles=dict(on=True, seg=3)); r.eaves(y, slope=False, mat=SOFF, drop=.12, fascia=board(.12)); [g.put(Window(.8, .9, Fixed(1, 1), depth=.1, mat=FR, use="stair"), 1.95, 26.8) for g in y]
    # round glass roof over the stair in the corner: 5 m across in the aerials of 2024 and 2025, its crown at 27.45 in the lidar
    with b.at(44.6, 44.35, z - .16) as p: p.revolve(Profile(2.52, 0).to(2.52, .42).to(2.40, .42), W, n=(28, 14, 7), caps=False); p.dome(2.42, 1.3, "glass_frosted", z=.42, n=(28, 14, 7), ribs=16, rib_mat=GREY, rib=.05, seg=5)
    # joints in the roofs, read from the three aerials of 2024, pulled out flat at the height of the roof: a broad one along the north wing; a dark one round the old middle block, past the stair head to
    # the lift tower; two thin ones
    cover = lambda path, w, z_, mat, tint=None: b.sweep(path, Profile(w / 2, -.05).to(w / 2, .06).to(-w / 2, .06).to(-w / 2, -.05), mat, z=z_, caps=False, lod=MID, min_out=(0, 0, 0), tint=tint)
    cover([(17.08, 95.1), (17.08, 55.42)], .38, FLAT, TRIM); cover([(32.75, 44.05), (32.75, 31.66), (38.15, 31.66), (46.78, 33.3)], .46, z - .15, JOINT)
    cover([(17.27, 66.28), (26.45, 66.28)], .16, FLAT, "roof_capsheet", 90); cover([(17.2, 44.19), (42.1, 44.19)], .2, z - .15, "roof_capsheet", 90)
    # low white box at the foot of the lift tower (lidar: 1.02 above the roof)
    b.box(43.95, 46.85, 33.55, 34.75, z - .2, z + .87, W, skip="DR", top="roof_tpo", lod=MID)
    # penthouse with one round corner, and the low plant room behind it on the south wing
    arcs = lambda x, y, r, a0, a1, n: [(x + r * np.cos(np.radians(q)), y + r * np.sin(np.radians(q))) for q in np.linspace(a0, a1, n)]
    X = [(10.3, 23.85), (15.85, 23.85), (15.85, 30.0), *arcs(11.5, 28.8, 1.2, 90, 180, 5)]; x = run(b, X, 29.25, FLAT - .3, mat=W, name="penthouse", collide=False, shadow=False); b.shadow(*prism_mesh(np.array([*X[:3], (11.0, 30.0), (10.3, 29.3)]), FLAT - .3, 29.25)); top(b, X, 29.25, .1, roof=BRIGHT, edge=DARK, lip=.16); x[2].put(Door(1.0, 2.1, leaves=1, leaf=Leaf("p", ()), mat=FR, kind="service", mark=False), 1.0, 25.2); x[2].put(Window(.8, .5, Louver(.1), depth=.06, mat=GREY), 2.75, 28.15, use="stair")
    b.box(11.0, 15.7, 30.0, 40.9, FLAT - .1, 25.15, W, skip="DT", lod=ALL); q = rect(11.0, 15.7, 30.0, 40.9); flat(b, q, 25.15, WHITE); b.sweep([(15.7, 30.05), (15.7, 40.9), (11.0, 40.9), (11.0, 30.05)], Profile(.05, -.1).to(.05, .06).to(-.14, .06).to(-.14, 0), W, z=25.15, caps=False, lod=MID)
    # white plant house with a round north side on a dark foot, ribs across its top (lidar: 28.2 to 28.35)
    H = [(19.65, 30.75), (25.7, 30.75), (25.7, 32.7), (25.35, 33.55), (24.55, 34.15), (23.3, 34.35), (21.9, 34.1), (20.7, 33.45), (19.9, 32.6), (19.65, 32.0)]; b.extrude(offset_ring(np.array(H), -.10), z - .2, 26.12, JOINT, top=False, lod=MID, bevel=0); b.extrude(H, 26.1, 28.2, "metal_panel_light", cap_mat="paint_white", tint=170, lod=MID, bevel=0); b.poly([(*p, 26.1) for p in H[::-1]], "metal_panel_light", lod=MID)
    b.extrude([H[k] for k in (0, 1, 2, 5, 9)], z - .2, 28.2, "metal_panel_light", cap_mat="paint_white", tint=170, lod=FAR, bevel=0)
    for k in range(6): b.box(20.15 + k, 20.21 + k, 30.75, (32.7, 33.55, 34.05, 34.25, 34.1, 33.3)[k], 28.2, 28.27, "paint_white", skip="D", bevel=0, lod=FINE)
    b.shadow(*prism_mesh(np.array(rect(19.65, 25.7, 30.75, 34.0)), 26.1, 28.2))
    # red-brown shed over a shaft
    b.extrude(rect(22.0, 24.3, 39.5, 41.4), z - .2, 26.72, DARK, top=False, lod=MID, bevel=0); q = [(21.8, 39.3), (24.5, 39.3), (24.5, 41.65), (21.8, 41.65)]; zz = lambda y: 26.82 + .075 * (y - 39.3)
    b.poly([(x, y, zz(y)) for x, y in q], "copper_brown"); b.poly([(x, y, zz(y) - .2) for x, y in q[::-1]], "copper_brown", lod=FINE)
    for i in range(4): (x0, y0), (x1, y1) = q[i], q[(i + 1) % 4]; b.quad((x0, y0, zz(y0) - .2), (x1, y1, zz(y1) - .2), (x1, y1, zz(y1)), (x0, y0, zz(y0)), "copper_brown", lod=MID)
    # low annex in the yard: blank walls under a black roof (three aerials of 2024). It ends at the area way, which goes on to the wall of the house (lidar: 8.0); the ground under the end of it is not cut, so a slab lies over it
    x0, y0 = 31.25, 68.85; run(b, [(43.3, 66.4), (43.3, y0), (x0, y0), (x0, 66.4)], 17.45, mat=W, tint=118, closed=False, name="annex"); top(b, rect(x0, 43.3, 66.12, y0), 17.45, .3, roof=("roof_epdm", 128), edge=W, lip=.22)
    level(b, rect(27.95, x0 + .05, 66.25, y0 + .05), 9.72, "walk_concrete", lod=MID); b.quad((x0, y0 + .05, 7.6), (27.95, y0 + .05, 7.6), (27.95, y0 + .05, 9.72), (x0, y0 + .05, 9.72), BASE, lod=MID); b.quad((30.95, y0, 9.5), (x0, y0, 9.5), (x0, y0, 14.05), (30.95, y0, 14.05), BASE, lod=MID)
    d = YARD + .03; north = N[0]; north.put(Door(1.9, 2.25, leaves=2, leaf=Leaf("p", ()), mat="paint_grey", kind="service"), north.u_of(46.6, 66.34), d); north.put(Door(3.2, 3.0, leaves=1, leaf=Leaf("p" * 9, tuple((i + 1) / 9 for i in range(8)), handle=None, hardware=False, stile=.04, kick=.0), mat="metal_panel_light", frame=.08, depth=.18, kind="dock", reader=False), north.u_of(69.4, 66.34), d)


def court(b):
    """Low parts round the planted court between the south wing and the lobby."""
    zs, zp = 14.95, 15.5; p = [(XE, 6.9), (32.4, 6.9), (32.4, 21.0), (44.2, 21.0), (46.7, 16.9), (46.7, 9.7), (40.9, 9.7), (40.9, -8.9)]; w = run(b, p, 13.72, mat=W, closed=False, name="round the court")
    # its roof lies 0.4 m higher in the south-east; a low rim on the west, a white parapet 0.8 m high on the court side of the rest and across the roof (lidar)
    o = np.array([*p[:3], (38.6, 21.0), *p[3:5], (46.7, 15.6)]); i = np.array([(XE, 7.12), (32.18, 7.12), (32.18, 21.22), (38.6, 21.22), (44.33, 21.22), (46.92, 16.96), (46.92, 15.6)]); H = [zs] * 3 + [zp] * 3; run(b, o.tolist(), H, 13.72, mat=W, closed=False, name="round the court, top", collide=False, shadow=False)
    if YS > 6.9: run(b, [(XE, YS + .02), (XE, 6.9)], zs, mat=W, closed=False, name="corner at the south wing", shadow=False)
    north = [(XE, 6.9), (32.4, 6.9), (32.4, 21.0), (52.7, 21.0), (52.7, 24.95), (46.85, 24.95), (46.85, RY + .05), (38.0, RY + .05), (38.0, 24.95), (31.05, 24.95), (31.05, 28.1), (XE, 28.1)]; flat(b, north, 14.7, LOW, lod=MID); flat(b, north, zs, LOW, lod=FAR)
    south = [(44.2, 21.0), (46.7, 16.9), (46.7, 15.6), (52.7, 15.6), (52.7, 21.0)]; flat(b, south, 15.07, LOW)
    for k in range(6): h, z0 = H[k], 14.7 if k < 4 else 15.07; b.quad((*o[k], h), (*o[k + 1], h), (*i[k + 1], h), (*i[k], h), W if k > 2 else GREY, lod=MID); b.quad((*i[k + 1], z0), (*i[k], z0), (*i[k], h), (*i[k + 1], h), W, lod=MID)
    b.quad((XE + .01, 7.12, 14.7), (XE + .01, YS + .02, 14.7), (XE + .01, YS + .02, zs), (XE + .01, 7.12, zs), W, lod=FINE); b.quad((*i[3], zs), (*o[3], zs), (*o[3], zp), (*i[3], zp), W, lod=MID); b.box(44.33, 52.6, 20.82, 21.04, 14.7, zp, W, skip="DLR", bevel=0, lod=MID); b.box(32.18, 33.1, 21.0, 22.8, 14.7, zp, W, skip="D", bevel=0, lod=MID)
    body(b, [(XE, 6.9), (32.4, 6.9), (32.4, 21.0), (44.2, 21.0), (47.0, 15.6), (52.7, 15.6), (52.7, 24.95), (XE, 24.95)], 14.9)
    flat(b, [(43.9, 34.4), (52.7, 34.4), (52.7, 44.2), (43.9, 44.2)], 14.66, SMALL)
    pairs(w[1], (10.6, 17.2), (0,)); [w[1].put(SASH, w[1].u_of(32.4, y), 11.9, use="office", floor=11.2) for y in (9.65, 11.55, 16.25, 18.15)]
    big = Window(2.6, 2.3, Fixed(3, 2, .05), depth=.16, frame=.06, mat=GREY, use="lobby"); w[2].row(big, 8.75, [2.4, 5.9, 9.4], use="lobby"); w[2].row(Window(2.6, 1.7, Fixed(3, 1, .05), depth=.16, frame=.06, mat=GREY, use="office"), 11.75, [2.4, 5.9, 9.4])
    w[3].put(Curtain(3.6, 4.8, cols=3, rows=[.5], mat=GREY, use="lobby"), w[3].L / 2, 8.6); w[4].put(Curtain(5.6, 4.8, cols=4, rows=[.5], mat=GREY, use="lobby"), w[4].L / 2, 8.6)
    return w


def lobby(b, w):
    """Glass front on the curve, thin white roof, the beige pier in the south-east corner, the storey under the glass bridge."""
    zr = 17.42; E = np.linspace(257.5, 130.3, 17); f = run(b, [cur(R0, a) for a in E], 16.75, 9.6, mat=FR, closed=False, name="glass front", shadow=False, collide=True, below=.2)
    for i, s in enumerate(f):
        if i in (7, 8): s.put(Curtain(s.L - .10, 6.05, cols=2, rows=[.40, .72], cap=(.07, .12), hcap=(.06, .05), mat=FR, use="lobby", depth=.05, doors={0: Leaf("g", (), stile=.07, handle=None), 1: Leaf("g", (), stile=.07, handle=None)}), s.L / 2, PAVE + .02)
        else: s.put(Curtain(s.L - .10, 5.62, cols=2, rows=[.33, .70], cap=(.06, .10), hcap=(.05, .04), mat=FR, use="lobby", depth=.05), s.L / 2, 10.85, floor=PAVE)
    # roof with a thin raised edge
    back = [(63.5, 44.04), (52.6, 44.04), (52.6, 34.6), (53.4, 34.6), (53.4, 24.85), (52.6, 24.85), (52.6, 15.6), (47.4, 15.6), (47.4, 9.7), *SKY, (73.5, 3.6)]; A = np.linspace(257.4, 130.4, 25); e1, e2, e3 = [cur(R0 - .14, a) for a in A], [cur(R0 + .22, a) for a in A], [cur(R0 + .05, a) for a in A]; flat(b, e1 + back, zr, SHINE)
    for i in range(24):
        p, q, r, s = e1[i], e1[i + 1], e2[i], e2[i + 1]; b.quad((*p, 16.95), (*q, 16.95), (*q, 17.62), (*p, 17.62), FR); b.quad((*p, 17.62), (*q, 17.62), (*s, 17.62), (*r, 17.62), FR, lod=MID); b.quad((*s, zr), (*r, zr), (*r, 17.62), (*s, 17.62), FR, lod=MID); b.quad((*q, 16.95), (*p, 16.95), (*e3[i], 16.75), (*e3[i + 1], 16.75), FR, lod=MID)
        if i % 3 == 1: b.mark("light", *cur(R0 - .6, (A[i] + A[i + 1]) / 2), 16.6, light="spot")
    r1, r2 = [cur(R0 + 1.15, a) for a in A], [cur(R0 + 1.45, a) for a in A]; [b.quad((*r1[i], zr + .02), (*r1[i + 1], zr + .02), (*r2[i + 1], zr + .02), (*r2[i], zr + .02), "roof_membrane_grey", tint=140, lod=MID) for i in range(1, 23)]     # thin grey line that follows the edge
    flat(b, rect(46.7, 47.4, 9.7, 15.6), 13.72, LOW, lod=MID); run(b, [(46.7, 15.6), (47.45, 15.6)], 14.95, 13.7, mat=W, closed=False, name="round the court, corner", collide=False, shadow=False)
    run(b, [(47.4, 15.6), (47.4, 9.7)], 17.42, 13.7, mat=W, closed=False, name="lobby toward the court", collide=False, shadow=False)[0].put(Window(4.8, 1.9, Fixed(4, 1, .05), depth=.12, frame=.06, mat=GREY, use="lobby"), 2.95, 15.0)
    run(b, [(52.6, 44.04), (52.6, 34.6)], 17.42, 14.6, mat=W, closed=False, name="lobby toward the small court", collide=False, shadow=False)[0].put(Window(8.0, 1.8, Fixed(6, 1, .05), depth=.12, frame=.06, mat=GREY, use="lobby"), 4.7, 15.1); run(b, [(52.6, 24.85), (52.6, 15.6), (47.4, 15.6)], 17.42, 14.6, mat=W, closed=False, name="lobby toward the low roof", collide=False, shadow=False)
    run(b, [(47.4, 9.7), *SKY], 17.42, 13.6, mat=W, closed=False, name="lobby behind the bridge", collide=False, shadow=False)
    body(b, [*[cur(R0, a) for a in np.linspace(257, 131, 7)], (63.5, 44.04), (52.6, 44.04), (52.6, 15.6), (47.4, 9.7), SKY[1], *SKY[3:]], 17.4)
    # storey under the bridge: beige base, glass above it
    g0 = w[6]; P_ = [(40.9, -8.9), (48.3, -8.9), (52.15, -7.74), (73.5, -.6), (73.5, 1.9)]; u = run(b, P_, 13.72, mat="cast_stone", closed=False, name="under the bridge"); s = u[2]; z = 10.0
    n = 9; s.row(Curtain(2.15, 3.1, cols=2, rows=[.62], mat=GREY, use="lobby", depth=.1), z + .35, [1.55 + k * (s.L - 3.1) / (n - 1) for k in range(n)], use="lobby")
    d = u[0]; zz = 7.759; d.put(Curtain(5.6, 5.1, cols=4, rows=[.47], mat=GREY, use="lobby", depth=.1, doors={1: Leaf("g", (), stile=.07, handle="long"), 2: Leaf("g", (), stile=.07, handle="long")}), 3.7, zz); b.box(41.4, 47.8, -10.6, -8.9, zz - .6, zz, "walk_concrete", skip="DB", collide=True); b.paving.append(np.round(b.campus(np.array([(42.6, -10.6), (46.6, -10.6), (46.6, -13.5), (42.6, -13.5)], float)), 2).tolist())
    [g0.put(Curtain(3.6, 4.6, cols=3, rows=[.5], mat=GREY, use="lobby", depth=.1), x, 8.6) for x in (3.4, 9.3, 15.2)]
    run(b, rect(73.5, 75.6, 1.9, 5.9), 19.3, mat="cast_stone", name="pier"); level(b, rect(73.5, 75.6, 1.9, 5.9), 19.3, "cast_stone")


def sheet(b, ring, z, mat, **kw):
    """Level across, rising to the north: a flat polygon with z = z(y), walkable."""
    q = np.array(ring, float); ring = q if ((q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum()) > 0 else q[::-1]
    b.poly([(x, y, z(y)) for x, y in ring], mat, **kw); [b.collide(np.array([(*p, z(p[1])) for p in t]), np.array([[0, 1, 2]])) for t in earcut_quads(ring)]


def skirt(b, line, z, mat, out=.4, down=.35):
    """Edge of a paved floor that goes on under the drawn ground: nobody looks through the joint. Points of the line run round the floor with the outside on the right."""
    q = np.array(line, float); t = np.diff(q, axis=0); n = np.stack([t[:, 1], -t[:, 0]], 1) / np.linalg.norm(t, axis=1)[:, None]; m = unit(np.r_[n[:1], n[:-1] + n[1:], n[-1:]]) * out
    for i in range(len(q) - 1): (p0, p1), (o0, o1) = q[i:i + 2], (q + m)[i:i + 2]; b.quad((*p0, z(p0[1])), (*o0, z(p0[1]) - down), (*o1, z(p1[1]) - down), (*p1, z(p1[1])), mat, lod=MID)


def lit_cloth(b, G, lod):
    """Lower side of a white membrane. It lets a tenth of the daylight through, so its normals look to the northern sky instead of down to the shaded floor."""
    a, c = G.shape[:2]; k = np.arange(a * c).reshape(a, c); q = np.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:], k[:-1, 1:]], -1).reshape(-1, 4); I = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; P = G.reshape(-1, 3); n = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); I = np.where(n[:, 2:] > 0, I[:, ::-1], I)
    gu, gv = np.gradient(G, axis=0), np.gradient(G, axis=1); N = np.cross(gu, gv).reshape(-1, 3); N *= np.sign(N[:, 2:]); N = unit(N) * .8 + [0, .77, 0]; b.emit(P, I, unit(N), P[:, :2], "paint_white", lod=lod)


def parapet(b, line, top, floor, foot, th, name):
    """Retaining wall that ends in a parapet above the floor behind it, with a coping. The outside lies on the right of the line."""
    run(b, line, top, foot, mat=BASE, closed=False, name=name, shadow=False); q = np.array(line, float); t = np.diff(q, axis=0); n = np.stack([t[:, 1], -t[:, 0]], 1) / np.linalg.norm(t, axis=1)[:, None]
    m = np.array([n[0], *[(n[j] + n[j + 1]) / (1 + n[j] @ n[j + 1]) for j in range(len(n) - 1)], n[-1]]); In, a, c = q - m * th, q + m * .03, q - m * (th + .03)
    for j in range(len(q) - 1):
        b.quad((*In[j + 1], floor), (*In[j], floor), (*In[j], top), (*In[j + 1], top), BASE, lod=MID); b.collide_quad((*In[j + 1], floor), (*In[j], floor), (*In[j], top + .1), (*In[j + 1], top + .1)); z0, z1 = top - .02, top + .05
        b.quad((*a[j], z0), (*a[j + 1], z0), (*a[j + 1], z1), (*a[j], z1), BASE, lod=FINE); b.quad((*c[j + 1], z0), (*c[j], z0), (*c[j], z1), (*c[j + 1], z1), BASE, lod=FINE); b.quad((*a[j], z1), (*a[j + 1], z1), (*c[j + 1], z1), (*c[j], z1), BASE, lod=FINE); b.quad((*q[j], top), (*q[j + 1], top), (*In[j + 1], top), (*In[j], top), BASE, lod=COARSE)
    for p, o in ((In[0], q[0]), (q[-1], In[-1])): b.quad((*p, floor), (*o, floor), (*o, top + .05), (*p, top + .05), BASE, lod=MID)      # its two ends


def garden_edge(b, walk):
    """Wall between the walk and the lower garden with its parapet, on to the glazed link of the Winship Institute and beyond it round the platform; the low annex at the corner of the middle block; the passage before it."""
    foot = 7.4; w0, w1 = 102.69, 108.39                                                         # the link stands between w0 and w1, half a metre behind the edge: there the walk runs on to its south wall
    parapet(b, [(w0, 46.52), (w0, EDGE), (69.5, EDGE)], PARA, 10.3, foot, .30, "wall toward the garden"); parapet(b, [(113.6, 36.8), (111.0, EDGE), (w1, EDGE), (w1, 46.68)], PARA, 10.3, foot, .30, "wall round the platform")
    q = [(w0 - .3, 45.3, 10.80), (w1 + .3, 45.3, 10.80), (w1 + .3, 46.0, 10.80), (w1, 46.68, 10.80), (w0, 46.52, 10.80), (w0 - .3, 46.0, 10.80)]; b.poly(q, "walk_concrete"); [b.collide(np.array([(*p, 10.80) for p in t]), np.array([[0, 1, 2]])) for t in earcut_quads([p[:2] for p in q])]; skirt(b, [(w0 - .3, 46.0), (w0 - .3, 45.3), (w1 + .3, 45.3), (w1 + .3, 46.0)], lambda y: 10.80, "walk_concrete", out=.005, down=.7)      # upright: the ground takes a sloping edge for a floor
    # low annex (lidar: roof 13.4 from campus y 186.3 on, x up to 399): its roof shelters the end of the walk, its east side closes the passage below the wall
    x0, x1, y1, top_ = 64.13, 69.5, 48.48, 13.42; s = run(b, [(x0, EDGE - .1), (x1, EDGE - .1), (x1, y1)], top_ - .22, foot, mat=W, closed=False, name="annex", shadow=False)
    b.box(x0, x1 + .12, EDGE - .95, y1, top_ - .22, top_, W, skip="BLD", top="roof_gravel", bevel=0, lod=ALL); b.quad((x0, EDGE - .95, top_ - .22), (x0, y1, top_ - .22), (x1 + .12, y1, top_ - .22), (x1 + .12, EDGE - .95, top_ - .22), "plaster_ceiling", lod=MID)
    s[0].put(Door(1.0, 2.1, leaves=1, leaf=Leaf("p", ()), mat="paint_grey", kind="service", mark=False), s[0].u_of(67.6, EDGE - .1), walk(EDGE)); s[1].put(Door(1.7, 2.15, leaves=2, leaf=Leaf("p", ()), mat="paint_umber", kind="service", mark=False), 1.35, 8.06)


def covered_walk(b):
    """White roof on posts along the parapet, from the sails to the end of the platform, below the skyway (lidar: ridge 14.03 at campus y 185.85, eaves 13.60 and 13.77 at 183.65 and 187.9, x 420.8 to 440.1; white in the aerials)."""
    x0, x1 = 91.3, 110.75; Y = (42.12, 44.33, 46.42); Z = (13.60, 14.03, 13.77)
    for l, xs in ((FINE, np.linspace(x0, x1, 6)), (COARSE, (x0, x1))):
        for u, v in zip(xs[:-1], xs[1:]): b.quad((u, Y[0], Z[0]), (v, Y[0], Z[0]), (v, Y[1], Z[1]), (u, Y[1], Z[1]), "paint_white", lod=l); b.quad((u, Y[1], Z[1]), (v, Y[1], Z[1]), (v, Y[2], Z[2]), (u, Y[2], Z[2]), "paint_white", lod=l)
    for y, z, s in ((Y[0], Z[0], 1), (Y[2], Z[2], -1)): p, q = ((x0, y), (x1, y))[::s]; b.quad((*p, z - .20), (*q, z - .20), (*q, z), (*p, z), "paint_white", lod=ALL)
    for x, s in ((x0, 1), (x1, -1)): P_ = [(x, Y[0], Z[0] - .2), (x, Y[0], Z[0]), (x, Y[1], Z[1]), (x, Y[2], Z[2]), (x, Y[2], Z[2] - .2)]; b.poly(P_[::-1] if s < 0 else P_, "paint_white", lod=ALL)
    u = [(x, y, z - .2) for x, y, z in ((x0, Y[2], Z[2]), (x1, Y[2], Z[2]), (x1, Y[0], Z[0]), (x0, Y[0], Z[0]))]; b.quad(*u, "plaster_ceiling", lod=MID)
    for x in np.linspace(x0 + .9, x1 - .9, 6):
        if 102.9 < x < 108.5: continue
        for y in (43.35, 45.35): b.pipe([(x, y, 10.45), (x, y, 13.5)], .065, "paint_white", n=(8, 5, 0), caps=False); b.collide_box(x - .08, x + .08, y - .08, y + .08, 10.4, 13.0)
    b.shadow(*prism_mesh(np.array([(x0, Y[0]), (x1, Y[0]), (x1, Y[2]), (x0, Y[2])]), 13.4, 13.9))


def circle(b):
    """Drive and walk under the sails, the wall toward the garden with its parapet, columns and the ring of white sails, the covered walk to the skyway.

    North edge from the lidar of 2018: the garden lies at 8.0 to 8.6 from campus y 187.35 (x 401) and 187.65 (x 430) on, the parapet stands at y 186.8 to 187.4 with its top at 11.60 to 11.72 (photograph
    winship/016 shows it closed, pale, its top level at 11.6), the walk before the lobby ends there too. Toward the north the sails and the kerb keep a shorter distance from the middle than on the ring."""
    lane = lambda y: 10.355 + .0145 * (y - C[1]); walk = lambda y: lane(y) + .115; rk = 18.7; soft = lambda a, a0, a1: (lambda t: t * t * (3 - 2 * t))(np.clip((a0 - a) / (a0 - a1), 0, 1))
    kr = lambda a: rk - 2.07 * soft(a, 130, 90); A = np.linspace(262, 90, 24); kerb = [arc(kr(a), a) for a in A] + [(96.0, C[1] + kr(90))]; back = [cur(R0 + .1, a) for a in np.linspace(130.3, 256.5, 17)]
    sheet(b, [*kerb, (96.0, 13.0), (91.0, 9.0), (84.0, 7.7)], lane, "asphalt"); sheet(b, [*kerb, (96.0, EDGE - .1), (64.1, EDGE - .1), (64.1, 44.04), *back, (73.5, 5.9), (75.6, 5.9), (75.6, 4.4), (80.0, 4.4), (80.0, 7.85)], walk, "walk_concrete")
    skirt(b, [(80.0, 7.83), (84.0, 7.7), (91.0, 9.0), (96.0, 13.0), (96.0, kerb[-1][1])], lane, "asphalt", down=.6); skirt(b, [(75.6, 4.4), (80.0, 4.4), (80.0, 7.85), (76.03, 7.95)], walk, "concrete_smooth", out=.01)      # the second one: kerb round the corner piece of the walk
    for p, q in zip(kerb[:-1], kerb[1:]): b.quad((*p, lane(p[1]) - .02), (*q, lane(q[1]) - .02), (*q, walk(q[1])), (*p, walk(p[1])), "concrete_smooth", lod=MID)
    k2 = [arc(kr(a) + .16, a) for a in A] + [(96.0, kerb[-1][1] + .16)]; [b.quad((*kerb[i], walk(kerb[i][1]) + .009), (*kerb[i + 1], walk(kerb[i + 1][1]) + .009), (*k2[i + 1], walk(k2[i + 1][1]) + .009), (*k2[i], walk(k2[i][1]) + .009), "concrete_smooth", lod=FINE) for i in range(len(k2) - 1)]
    garden_edge(b, walk); covered_walk(b)
    # sails: ten on the half circle, three on the straight arm to the north-east
    ri, ro = 9.5, 21.2; nt, ns = 6, 4; ridge = lambda t: 15.27 + 1.27 * np.sin(np.pi * t) ** .75; near = lambda a: 1.35 * soft(a, 124, 90)     # lidar: on the straight arm the sails reach from local y 34.6 to 46.3
    def sail(at0, at1, last):
        """Between two radial ridges: at(t) gives plan points from the inside (0) to the outside (1)."""
        G = np.zeros((ns + 1, nt + 1, 3))
        for i in range(ns + 1):
            s = i / ns; k = 1 - (2 * s - 1) ** 2                     # 0 on the ridges, 1 in the middle of the sail
            for j in range(nt + 1): t = j / nt; tt = t * (1 - .045 * k) + .02 * k * (1 - t); p = (1 - s) * np.array(at0(tt)) + s * np.array(at1(tt)); G[i, j] = (*p, 15.25 + 1.15 * np.sin(np.pi * t) ** .75 * (1 - .28 * k) + .12 * (1 - k))
        for l, si, sj in ((FINE, 1, 1), ((1,), 2, 2), (FAR, 4, 3)): g = G[::si, ::sj]; b.grid(g, "paint_white", lod=l); lit_cloth(b, g - [0, 0, .02], l)
        for at in (at0, at1)[:2 if last else 1]:
            b.pipe([(*at(t), ridge(t) - .07) for t in np.linspace(0, 1, 9)], .05, GREY, n=(6, 4, 0), lod=MID, caps=False); t = .83; x, y = at(t); h = ridge(t)
            b.pipe([(x, y, walk(y)), (x, y, h + 1.1)], .09, GREY, n=(10, 6, 4), caps=False); b.collide_box(x - .12, x + .12, y - .12, y + .12, walk(y), 13.0)
            for o in (1, .5): b.pipe([(x, y, h + 1.05), (*at(o), ridge(o) + .02)], .014, "bronze_dark", n=(4, 0, 0), lod=FINE, caps=False)
    rad = lambda a: (lambda t: arc(ri - near(a) + (ro - ri) * t, a)); st = lambda x: (lambda t: (x, C[1] + ri - near(90) + (ro - ri) * t)); D = np.linspace(262, 90, 11); X = np.linspace(C[0], 91.6, 4)
    for i in range(10): sail(rad(D[i]), rad(D[i + 1]), False)
    for i in range(3): sail(st(X[i]), st(X[i + 1]), i == 2)
    b.shadow(*prism_mesh(np.array([*[arc(ri - near(a), a) for a in np.linspace(262, 90, 7)], (91.6, C[1] + ri - near(90)), (91.6, C[1] + ro - near(90)), *[arc(ro - near(a), a) for a in np.linspace(90, 262, 7)]]), 15.0, 15.2))
    for a in (184, 189, 199, 204):  # posts that keep the cars away from the doors
        x, y = arc(rk + .55, a)
        with b.at(x, y, walk(y)) as p: p.bollard(.95, .08, GREY)
    for a in (150, 210, 232):
        x, y = cur(R0 - 1.25, a)
        with b.at(x, y, walk(y), rot=a - 90, lod=MID) as p: p.box(-.95, .95, -.24, .24, .40, .46, "wood_door"); [p.box(q - .04, q + .04, -.2, .2, 0, .40, "bronze_dark", skip="DT") for q in (-.75, .75)]
    # valet parking, two rows as on the orthophoto of 2025
    for ys, xs in ((169.6, (404.6, 407.6, 410.7, 413.7, 416.7, 419.7, 422.4)), (164.2, (404.3, 407.4, 410.6, 413.8, 416.9, 420.1))):
        for x in xs: q = b.local([(x, ys)])[0]; b.cars.append([x, ys, round(float(lane(q[1])), 2), 359.1 if ys > 167 else 179.1])
    for x in np.arange(72.9, 95, 3.05): b.quad((x - .05, 22.0, lane(22.0) + .012), (x + .05, 22.0, lane(22.0) + .012), (x + .05, 32.2, lane(32.2) + .012), (x - .05, 32.2, lane(32.2) + .012), "paint_white", lod=FINE)


def earcut_quads(ring):
    """Triangles of a plan polygon."""
    from kit.mesh import earcut2
    q = np.array(ring, float); return [q[t] for t in np.asarray(earcut2([q])).reshape(-1, 3)]


def yard(b):
    """Areaway along the north wing, walls of the machine yard behind it, transformers south of the south wing."""
    x0, x1, y0, y1 = XE, 30.95, 68.85, 96.4; z = 8.0; b.pit(rect(x0 - .12, x1 + .12, y0 - .12, y1 + .12), z)  # it reaches to the wall of the annex; its rim runs inside the walls, because the ground draws an edge of its own along it
    w = run(b, [(x1, y1), (x1, y0)], 14.05, z - .3, mat=BASE, closed=False, name="areaway", shadow=False)
    # its floor: the ground leaves out the half that lies inside the outline of the map, so the whole width is a slab, 3 cm above the ground, with a strip of gravel along the house; its rims run into the walls
    f, g = z + .03, x0 + .48; b.quad((g + .06, y0 - .06, f), (x1 + .04, y0 - .06, f), (x1 + .04, y1 + .04, f), (g + .06, y1 + .04, f), "walk_concrete", lod=MID); b.quad((x0 - .06, y0 - .06, f - .015), (g, y0 - .06, f - .015), (g, y1 + .04, f - .015), (x0 - .06, y1 + .04, f - .015), "roof_gravel", tint=112, lod=MID)
    b.box(g, g + .06, y0 - .06, y1 + .04, z - .12, f + .02, "walk_concrete", skip="DFB", tint=140, bevel=0, lod=MID); b.quad((x0 - .06, y0 - .06, z - .2), (x1 + .04, y0 - .06, z - .2), (x1 + .04, y0 - .06, f), (x0 - .06, y0 - .06, f), "walk_concrete", lod=MID)
    b.collide_quad((x0 - .06, y0 - .06, f), (x1 + .04, y0 - .06, f), (x1 + .04, y1 + .04, f), (x0 - .06, y1 + .04, f))
    y2 = y1 + .3; b.quad((x1, y0, 14.05), (x1 + .3, y0, 14.05), (x1 + .3, y2, 14.05), (x1, y2, 14.05), BASE, lod=MID); b.quad((x1 + .3, y0, 8.6), (x1 + .3, y2, 8.6), (x1 + .3, y2, 14.05), (x1 + .3, y0, 14.05), BASE, lod=MID); b.quad((x1 + .3, y2, 8.6), (x1, y2, 8.6), (x1, y2, 14.05), (x1 + .3, y2, 14.05), BASE, lod=MID)
    # the wall across its north end, as thick as the one with the rail; its top climbs with the bank behind it
    b.quad((x1, y2, z - .3), (x0, y2, z - .3), (x0, y2, 12.2), (x1, y2, 14.05), BASE); b.quad((x0, y1, z - .3), (x1, y1, z - .3), (x1, y1, 14.05), (x0, y1, 12.2), BASE, lod=MID); b.quad((x0, y1, 12.2), (x1, y1, 14.05), (x1, y2, 14.05), (x0, y2, 12.2), BASE, lod=MID); b.collide_quad((x0, y1 + .15, z), (x1 + .15, y1 + .15, z), (x1 + .15, y1 + .15, 14.05), (x0, y1 + .15, 12.2))
    b.handrail([(x1 + .15, y0 + .2, 14.05), (x1 + .15, y1, 14.05)], h=.95, mat="paint_grey", kind="pipe", rails=2, post=2.2, collide=True)
    # machine yard: a screen wall on the north and the east, 19.4 at its top in the lidar, low walls on the other two sides [guess]; the white machine in it is in the list of the roofs
    R = np.array(rect(33.2, 38.3, 84.8, 95.7)); q = offset_ring(R, -.25); T = (14.95, 19.4, 19.4, 14.95); e = run(b, R.tolist(), list(T), mat=W, name="machine yard")
    for i in range(4): j = (i + 1) % 4; b.quad((*R[i], T[i]), (*R[j], T[i]), (*q[j], T[i]), (*q[i], T[i]), W, lod=MID); b.quad((*q[j], 14.3), (*q[i], 14.3), (*q[i], T[i]), (*q[j], T[i]), W, lod=MID)
    for a, c in ((q[1], R[1]), (R[3], q[3])): b.quad((*a, T[0]), (*c, T[0]), (*c, T[1]), (*a, T[1]), W, lod=MID)      # ends of the high walls
    level(b, q, 14.3, "asphalt", lod=ALL); b.box(37.93, 38.05, 86.1, 88.3, 14.3, 16.1, "paint_grey", skip="DR", bevel=0, lod=MID); e[1].put(Door(1.8, 2.2, leaves=2, leaf=Leaf("p", ()), mat="paint_grey", kind="service"), 2.4, 13.72); b.box(38.3, 40.9, 85.8, 88.6, 11.6, 13.70, "walk_concrete", skip="DW", collide=True)
    # the yard is a deck: it ends in a wall above the lower passage on the east (lidar: 13.8 to 14.0 as far as campus x 398.9 south of y 212.6, x 396.8 north of it)
    E_ = [(70.2, 66.3), (70.2, 71.5), (68.0, 71.5), (68.0, 76.0)]; Y = [(43.4, 66.36), (70.2, 66.36), *E_[1:], (43.4, 76.0)]; level(b, Y, YARD, "walk_concrete"); [b.collide(np.array([(*p, YARD) for p in t]), np.array([[0, 1, 2]])) for t in earcut_quads(Y)]
    run(b, [(68.0, 76.0), (43.4, 76.0)], YARD, mat=BASE, closed=False, name="edge of the yard", shadow=False); parapet(b, E_, YARD + .35, YARD, None, .25, "wall of the yard")
    b.handrail([(70.07, 66.5, YARD + .40), (70.07, 71.37, YARD + .40), (67.87, 71.37, YARD + .40), (67.87, 75.85, YARD + .40)], h=.70, mat="paint_grey", kind="pipe", rails=2, post=1.6, collide=True)
    # low wall round the transformers by Lowergate Drive
    b.garden_wall([(17.6, 5.6), (17.6, -3.4), (31.6, -3.4), (31.6, 2.6)], 8.35, W, thick=.3, coping=.08, coping_mat=BASE, base=5.2)
    for x in (20.6, 24.4, 28.2):
        g = float(b.ground(x, .6))
        with b.at(x, .6, g) as p: p.box(-1.1, 1.1, -.95, .95, -1.4, .12, BASE, skip="D"); p.box(-.95, .95, -.8, .8, .12, 1.7, "paint_green", collide=True, skip="D"); p.box(-.93, .93, -.84, -.8, .3, 1.55, "paint_green", lod=FINE)


def build():
    # Floors at doors have fixed heights: the ground under them is already cut for this model, a height read there would sink with every new export.
    b = Building("emory-clinic-a", "Emory Clinic, Building A", osm=["way/51302619"], origin=(330, 140), angle=.9, floors=F + (21.4,)); b.thrift = "far"
    wings(b); bay(b); middle(b); w = court(b); lobby(b, w); circle(b); yard(b)
    b.note("emory-clinic-a: windows of the west court, of the storey under the glass bridge and of the lower storeys at the north end are on no photograph; they follow the visible sides. That the two upper storeys of the bay have tall windows like the wings is read from the depth of the dark spots in the aerial of 2025 only.")
    b.note("emory-clinic-a: west side of the middle block above the roofs of the wings, the windows at the end of the recess beside the south wing, the small steel landing at the lift tower and the ladders on the roofs are guessed from single points of the lidar.")
    b.note("emory-clinic-a: machine yard behind the north wing: the two white machines (aerials of 2024 and 2025; one in the lidar of 2018) and the height of the north and east walls are measured, the low walls on the other two sides are a guess.")
    b.note("emory-clinic-a: the white sails over the turning circle have the size and height of the lidar; their number (13) and the masts are counted on aerial photographs from half a kilometre away.")
    b.foot_ok(4, "the walk climbs to the north; the aerial of 2025 shows these windows of the lowest storey close above it", x=7.03, y=73, r=3.2)
    return b


if __name__ == "__main__": build().save(budget=(60000, 9000, 1800), check="--check" in sys.argv)
