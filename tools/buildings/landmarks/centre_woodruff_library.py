"""Robert W. Woodruff Library: tower of 1969 (Warner Burns Toan Lunde), its terrace, the round front addition of 1997 and the bridge to Candler Library.

Frame: origin = middle of the tower roof, x to the right (south-west) as you stand on the Quad side, y into the building (south-east, towards the street), z = world height.
Plan and heights from the 2018 lidar and the aerials of June 2024, facades from nine photographs solved together (poses/woodruff-library.json): 1 to 10 cm.
The tower is laid out on a 3-foot module p: bays of 9 p, the middle bay of the short sides 11 p. The addition has four equal sides, each an arc between two straight pavilions."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from kit import *
from kit.classical import _glyphs
from kit.mesh import MAT, earcut2, unit

have = lambda *names: next(m for m in names if m in MAT)          # the first of these materials that exists
C, BR, LINE = "concrete_white", "bronze_dark", "sign_dark"
DK, PO, BLACK = have("paint_charcoal", "metal_panel_dark"), have("paint_grey", "aluminium"), have("granite_black", "sign_dark")
p0 = .9144; B, M = 9 * p0, 11 * p0                                  # bays, module
XF, YF, FOOT = 29.489, 13.945, 4.12                               # outer faces of the columns, terrace
c, l, s = .686, .41, .025                                        # half a column; ledge fronts and the small step in the column sides lie l behind the faces
Z = [10.68 + 3.15 * k for k in range(7)]                         # undersides of the seven ledges
ZJ, ZC, ZS, ZT = 31.85, 34.29, 34.64, 36.42                       # spring of the vaults, their crown, border of the soffit, top of the slab
SX, SY, BORDER = 33.99, 18.445, 1.80                               # half slab, width of the coffered border
YG, YS = 1.39, 1.24                                               # glass and dark screens behind the column faces
FLARE = 2.535                                                     # sideways reach of the vaults


def sides(b):
    """The four sides of the tower, each as if one stood in front of it: y = 0 is the plane of the column faces, H half the distance between the outer column faces."""
    for k, (rot, o, H) in enumerate(((0, (0, -YF), XF), (90, (XF, 0), YF), (180, (0, YF), XF), (270, (-XF, 0), YF))):
        with b.at(*o, rot=rot) as q: yield q, k, H


def bays(H): return [((i - 3) * B, B) for i in range(7)] if H == XF else [(-(M + B) / 2, B), (0, M), ((M + B) / 2, B)]


# ---------------------------------------------------------------------------------------------- columns and vaults
def shaft(corner):
    """Column with a sunk middle strip on its outer faces and a small step in its sides. corner: outer faces are the front and the left side, the inner corner is cut."""
    q = Part(); r, d, m = .23, .045, 1.09; a, e = 2 * c, 2 * c - s
    back = [(c, 0), (c, l), (c - s, l)] + ([(c - s, m), (-c + m, e), (-c + l, e), (-c + l, a), (-c, a)] if corner else [(c - s, a), (-c + s, a), (-c + s, l), (-c, l)])
    left = [(-c, c + r), (-c + d, c + r), (-c + d, c - r), (-c, c - r)] if corner else []
    plain, sunk = [(-c, 0)] + back, [(-c, 0), (-r, 0), (-r, d), (r, d), (r, 0)] + back + left
    q.extrude(plain, FOOT - .4, 9.3, C, top=False, lod=FINE); q.extrude(sunk, 9.3, 31.28, C, top=False, lod=FINE); q.extrude(plain, 31.28, ZJ, C, top=False, lod=FINE)
    q.extrude([(-c, 0), (c, 0), (c, a), (-c, a)], FOOT - .4, ZJ, C, top=False, lod=COARSE)
    with q.lod(FINE):
        for face in range(1 + corner):
            with q.at(*((0, 0, 0, 0) if not face else (-c, c, 0, -90))) as f:
                f.quad((-r, 0, 9.3), (r, 0, 9.3), (r, d, 9.3), (-r, d, 9.3), C); f.quad((-r, d, 31.28), (r, d, 31.28), (r, 0, 31.28), (-r, 0, 31.28), C)
                for z in Z + [ZJ]:
                    for x0, x1, y in ((-c, -r, 0), (-r, r, d), (r, c, 0)):
                        y = 0 if z == ZJ else y
                        f.quad((x0, y - .004, z - .006), (x1, y - .004, z - .006), (x1, y - .004, z + .006), (x0, y - .004, z + .006), LINE)
        for z in Z:
            for sx in ((1,) if corner else (-1, 1)):
                y0, y1 = (0, l) if sx > 0 else (l, 0); q.quad((sx * (c + .004), y0, z - .006), (sx * (c + .004), y1, z - .006), (sx * (c + .004), y1, z + .006), (sx * (c + .004), y0, z + .006), LINE)
            if corner: q.quad((-c + l, a + .004, z - .006), (-c, a + .004, z - .006), (-c, a + .004, z + .006), (-c + l, a + .004, z + .006), LINE)
    q.collide_box(-c, c, 0, a, FOOT - .4, FOOT + 4); q.shadow_box(-c, c, 0, a, FOOT, 12)
    return q


def vault_foot(gy, gx=None):
    """Upper end of a column: it flares to both sides and outwards like a square trumpet. gy: reach towards the front; gx: a corner column, reach towards the left."""
    q = Part(); a = 2 * c; F = FLARE
    for lv, n in ((0, 11), (1, 5), (2, 2)):
        t = np.linspace(0, np.pi / 2, n + 1); u = 1 - np.cos(t); z = ZJ + (ZC - ZJ) * np.sin(t); o = np.zeros(n + 1)
        ring = [(-c - F * u, o + a), (-c - F * u, -gy * u), (c + F * u, -gy * u), (c + F * u, o + a)] if gx is None else [(o + c, a + F * u), (-c - gx * u, a + F * u), (-c - gx * u, -gy * u), (c + F * u, -gy * u), (c + F * u, o + a)]
        q.grid(np.array([np.c_[x, y, z] for x, y in ring]), C, sharp_u=range(1, len(ring) - 1), lod=(lv,))
        if gx is None: q.poly(np.r_[np.c_[-c - F * u, o + a, z], np.c_[c + F * u, o + a, z][::-1]], C, lod=(lv,))
        elif lv < 2: q.poly(np.r_[[(c, a, ZC)], np.c_[c + F * u, o + a, z][::-1]], C, lod=(lv,)); q.poly(np.r_[np.c_[o + c, a + F * u, z], [(c, a, ZC)]], C, lod=(lv,))
    with q.lod(FINE):                                                                       # two small uplights on short arms in the bays beside it
        for sx in (-1, 1) if gx is None else (1,): uplight(q, sx * c, .55, 90 * sx)
        if gx is not None: uplight(q, -c + .55, a, 180)
    return q


def uplight(q, x, y, rot):
    with q.at(x, y, 31.60, rot=rot) as f:
        f.box(-.02, .02, -.12, 0, -.03, .01, "paint_black", skip="B"); f.box(-.07, .07, -.26, -.12, -.09, .10, "paint_black")
        f.quad((-.055, -.245, .101), (.055, -.245, .101), (.055, -.135, .101), (-.055, -.135, .101), "lamp_glow"); f.mark("light", 0, -.19, .12, d=(0, 0, 1), light="spot")


# ---------------------------------------------------------------------------------------------- floors
def ledge(W, cl, cr, top=False):
    """Concrete ledge under a row of windows; z = 0 its underside. cl, cr: it meets a corner column on the left or right. top: it carries the parapet of the top floor."""
    q = Part(); w = W / 2 - c + s; e = 2 * c - s; xl, xr = (lambda d: -w - (e - d) * cl), (lambda d: w + (e - d) * cr); yb, zb = (1.0, .835) if top else (YG, 1.10); face = lambda *P, **k: q.quad(*P, C, **k)
    face((xl(l), l, 0), (xl(YG), YG, 0), (xr(YG), YG, 0), (xr(l), l, 0), lod=MID); face((xl(l), l, 0), (xr(l), l, 0), (xr(l), l, .47), (xl(l), l, .47), lod=MID); face((xl(l), l, .47), (xr(l), l, .47), (xr(yb), yb, zb), (xl(yb), yb, zb), lod=MID)
    for x in (-w / 3, w / 3): q.quad((x - .005, l - .004, 0), (x + .005, l - .004, 0), (x + .005, l - .004, .47), (x - .005, l - .004, .47), LINE, lod=FINE)
    if top:
        g = .05; q.box(-w + g, w - g, 1.0, 1.16, zb, 31.42 - Z[6], C, skip="BD", lod=MID, bevel=0); q.box(-w, w, 1.03, 1.08, 31.50 - Z[6], 31.54 - Z[6], BR, skip="BLR", lod=MID); q.quad((xl(1.16), 1.16, .6), (xr(1.16), 1.16, .6), (xr(3.65), 3.65, .6), (xl(3.65), 3.65, .6), "concrete_smooth", lod=MID)
        for x in np.arange(-3, 4) * w / 3.2: q.box(x - .015, x + .015, 1.04, 1.07, 31.42 - Z[6], 31.50 - Z[6], BR, skip="TD", lod=FINE)
    return q


def windows(W, cl=0, cr=0, gone=(), high=False):
    """Window band of one bay above its ledge: small lights with grey posts below and above, dark metal screens 15 cm in front between them.
    cl, cr: next to a corner column it stops short of it, and one sees the sky through the slit. gone: numbers of screens taken away. high: far above the ground, posts and rails are drawn flat."""
    q = Part(); w = W / 2 - c + s; n = 3 if W == B else 4; h = Z[1] - Z[0]; a, e = -w + .405 * cl, w - .405 * cr; sa, se = -w + .23 * cl, w - .23 * cr; K = [k * p0 for k in range(-n, n + 1)]; J = [k * p0 for k in ((-3, -1, 1, 3) if n == 3 else (-4, -2, 0, 2, 4))]
    X = [sa] + J + [se]; open_ = [(X[i], X[i + 1]) for i in gone]; inside = lambda x: any(u - .01 < x < v + .01 for u, v in open_)
    with q.lod(FINE):
        for z0, z1 in ((1.10, 1.47), (2.66, h)):
            q.panes([a] + K + [e], (z0, z1), YG, "glass_window")
            for x in K: q.box(x - .045, x + .045, YG - (.04 if high else .09), YG, z0, z1, PO, skip="BTDLR" if high else "BTD")
        q.box(a, e, YG - .05, YG, 1.10, 1.145, BR, skip="BDLR"); q.box(a, e, YG - .05, YG, h - .05, h, BR, skip="BTLR")
        for i, (u, v) in enumerate(zip(X[:-1], X[1:])):
            if i in gone:
                q.panes(np.linspace(u, v, 3), (1.47, 2.66), YG, "glass_window"); q.box(u, v, YG - .06, YG, 1.44, 1.52, PO, skip="BLR"); q.box(u, v, YG - .06, YG, 2.60, 2.68, PO, skip="BLR"); [q.box(x - .03, x + .03, YG - .06, YG, 1.52, 2.60, PO, skip="BTD") for x in np.linspace(u, v, 3)]; continue
            end = (cl and i == 0, cr and i == len(X) - 2); q.box(u + (0 if end[0] else .008), v - (0 if end[1] else .008), YS, YG if not any(end) else YS + .06, 1.45, 2.67, DK, skip="BT" + ("" if end[0] else "L") + ("" if end[1] else "R"))
            q.quad((u, YS + .05, 1.45), (v, YS + .05, 1.45), (v, YS + .05, 2.67), (u, YS + .05, 2.67), "shadow_void"); q.quad((u, YS, 2.67), (v, YS, 2.67), (v, YG, 2.67), (u, YG, 2.67), PO)
    with q.lod((1,)):
        for z0, z1, m in ((1.10, 1.45, "glass_window"), (1.45, 2.67, DK), (2.67, h, "glass_window")): q.quad((sa, 1.34, z0), (se, 1.34, z0), (se, 1.34, z1), (sa, 1.34, z1), m)
    if cl:                                                                                  # the cut corner of the glass box (left end only: each corner is drawn once)
        x = -w - 2 * c + s; g = 2 * c + .38; P = [(x + YG, g), (x + g, YG)]
        for z0, z1, m in ((1.10, 1.45, BR), (1.45, 2.67, DK), (2.67, h, BR)): q.quad((*P[0], z0), (*P[1], z0), (*P[1], z1), (*P[0], z1), m, lod=MID)
        q.poly([(x + YG, YG, 1.10), (*P[1], 1.10), (*P[0], 1.10)], C, lod=MID); q.poly([(x + YG, YG, h), (*P[0], h), (*P[1], h)], C, lod=MID)
    return q


def tower(b):
    ox, oy = SX - XF - BORDER, SY - YF - BORDER                                             # how far the vaults reach outwards on the short and long sides
    S, SC = shaft(False), shaft(True); feet = {XF: vault_foot(oy), YF: vault_foot(ox)}; corner = {XF: vault_foot(oy, ox), YF: vault_foot(ox, oy)}; keep = {}
    def get(f, *a): return keep.setdefault((f, a), None) or keep.update({(f, a): f(*a)}) or keep[(f, a)]
    for q, k, H in sides(b):
        row = bays(H); q.put(SC, -H + c); q.put(corner[H], -H + c)
        for (x, W), (x1, _) in zip(row[:-1], row[1:]): q.put(S, x + W / 2); q.put(feet[H], x + W / 2)
        for i, (x, W) in enumerate(row):
            cl, cr = int(i == 0), int(i == len(row) - 1); q.put(get(ledge, W, cl, cr, True), x, 0, Z[6])
            for j in range(6):
                gone = {(2, 4, 5): (3, 4), (2, 4, 4): (0, 1)}.get((k, j, i), ()); q.put(get(ledge, W, cl, cr), x, 0, Z[j]); q.put(get(windows, W, cl, cr, gone, j > 1), x, 0, Z[j], room=17 * j + 41 * k + i // 2, use="library", floor=Z[j] + .45)
        with q.lod(FAR):                                                                    # far away: plain strips behind the columns
            for j, z in enumerate(Z):
                t = (H - l, H - YG); q.quad((-t[0], l, z), (-t[1], YG, z), (t[1], YG, z), (t[0], l, z), C); q.quad((-t[0], l, z), (t[0], l, z), (t[0], l, z + .47), (-t[0], l, z + .47), C); q.quad((-t[0], l, z + .47), (t[0], l, z + .47), (t[1], YG, z + 1.1), (-t[1], YG, z + 1.1), C)
                if j < 6: q.quad((-t[1], YG, z + 1.1), (t[1], YG, z + 1.1), (t[1], YG, z + 2.67), (-t[1], YG, z + 2.67), DK); q.quad((-t[1], YG, z + 2.67), (t[1], YG, z + 2.67), (t[1], YG, Z[j + 1]), (-t[1], YG, Z[j + 1]), "glass_window", seed=17 * j + 41 * k, tint=70)
                else: q.quad((-t[1], YG, z + 1.1), (t[1], YG, z + 1.1), (t[1], YG, 31.45), (-t[1], YG, 31.45), C)
        g = H - 3.65; n = int(round(2 * g / (2 * p0))); X = np.linspace(-g, g, n + 1)       # glass of the top floor, set back behind a balcony
        q.panes(X, (Z[6] + .6, ZC), 3.65, "glass_dark"); q.quad((-g, 3.65, Z[6] + .6), (g, 3.65, Z[6] + .6), (g, 3.65, ZC), (-g, 3.65, ZC), "glass_dark", lod=COARSE)
        for x in X[1:-1]: q.box(x - .03, x + .03, 3.56, 3.65, Z[6] + .6, ZC, BR, skip="BTD", lod=FINE)
        q.box(-g, g, 3.58, 3.65, ZC - .16, ZC, BR, skip="BLRT", lod=FINE)
        for x, W in row:                                                                    # joints that bound the flat crown between two vaults
            e = p0 if W == B else 2 * p0
            for u in (x - e, x + e): q.quad((u - .006, 3.6, ZC - .004), (u + .006, 3.6, ZC - .004), (u + .006, -(oy if H == XF else ox), ZC - .004), (u - .006, -(oy if H == XF else ox), ZC - .004), LINE, lod=FINE)
    soffit(b); hat(b)
    b.shadow_box(-XF + 1.4, XF - 1.4, -YF + 1.4, YF - 1.4, Z[0], ZC); b.shadow_box(-SX, SX, -SY, SY, ZC, ZT); b.shadow_box(-23, 23, -9, 9, ZT, 40.3)
    b.note("Woodruff Library: which window screens are open and what the room behind the glass of the top floor looks like is only known for one bay of the street side.")


def soffit(b):
    """Underside of the roof slab: flat ceiling between the vaults, a step, and the border with one row of square coffers."""
    for q, k, H in sides(b):
        g = (SY - YF if H == XF else SX - XF) - BORDER; a = 2 * c; down = lambda x0, x1, y0, y1, **kw: q.quad((x0, y0, ZC), (x0, y1, ZC), (x1, y1, ZC), (x1, y0, ZC), C, **kw)
        for x, W in bays(H):                                                                # flat crowns between the vaults, cut where the light changes
            e = W / 2 - c - FLARE
            for y0, y1 in ((-g, -g * .5), (-g * .5, 0), (0, a)): down(x - e, x + e, y0, y1, lod=MID)
            down(x - e, x + e, -g, a, lod=FAR)
        q.quad((-H + a, a, ZC), (-H + 3.65, 3.65, ZC), (H - 3.65, 3.65, ZC), (H - a, a, ZC), C)
        A = (SX if H == XF else SY); e = -(SY - YF if H == XF else SX - XF); I = A - BORDER; n = 35 if H == XF else 18; v0, v1 = .62, 1.38; h = .38
        q.quad((-I, e + BORDER, ZC), (I, e + BORDER, ZC), (I, e + BORDER, ZS), (-I, e + BORDER, ZS), C)
        q.quad((-A, e, ZS), (A, e, ZS), (A, e, ZT), (-A, e, ZT), C, tint=78)                 # fascia, greyer than the columns
        J = np.linspace(-A, A, (18 if H == XF else 10))[1:-1]
        for x in J: q.quad((x - .006, e - .004, ZS), (x + .006, e - .004, ZS), (x + .006, e - .004, ZT), (x - .006, e - .004, ZT), LINE, lod=FINE)
        strip = lambda d0, d1, **kw: q.quad((-A + d0, e + d0, ZS), (-A + d1, e + d1, ZS), (A - d1, e + d1, ZS), (A - d0, e + d0, ZS), C, **kw)
        strip(0, v0, lod=MID); strip(v1, BORDER, lod=MID); strip(0, BORDER, lod=FAR)
        q.quad((-A + .11, e + .11, ZS - .004), (-A + .13, e + .13, ZS - .004), (A - .13, e + .13, ZS - .004), (A - .11, e + .11, ZS - .004), LINE, lod=FINE)
        S = [(-A + v0, -A + v1)] + [((j + .5) * p0 - h, (j + .5) * p0 + h) for j in range(-n, n)]; cut = [s_ for s_ in S] + [(A - v1, None)]; lamps = {0, 8, 18, 28, 2 * n - 7, 2 * n - 17, 2 * n - 27} if n == 35 else {9, 19, 28}
        for j, (x0, x1) in enumerate(S):
            q.quad((x1, e + v0, ZS), (x1, e + v1, ZS), (cut[j + 1][0], e + v1, ZS), (cut[j + 1][0], e + v0, ZS), C, lod=MID)
            q.quad((x0, e + v0, ZS), (x0, e + v1, ZS), (x1, e + v1, ZS), (x1, e + v0, ZS), C, tint=58, lod=(1,))
            with q.lod(FINE):
                y0, y1, zt = e + v0, e + v1, ZS + .12; q.quad((x0, y0, zt), (x0, y1, zt), (x1, y1, zt), (x1, y0, zt), C)
                q.quad((x1, y0, ZS), (x0, y0, ZS), (x0, y0, zt), (x1, y0, zt), C); q.quad((x0, y1, ZS), (x1, y1, ZS), (x1, y1, zt), (x0, y1, zt), C); q.quad((x0, y0, ZS), (x0, y1, ZS), (x0, y1, zt), (x0, y0, zt), C); q.quad((x1, y1, ZS), (x1, y0, ZS), (x1, y0, zt), (x1, y1, zt), C)
                if j in lamps: t = np.linspace(0, 2 * np.pi, 9)[:-1]; q.poly(np.c_[(x0 + x1) / 2 + np.sin(t) * .11, (y0 + y1) / 2 + np.cos(t) * .11, np.full(8, zt - .004)], "paint_black")


def hat(b):
    """Roof of the tower: rim, gutter, upstand, hipped slopes round a well with three big fans."""
    ring = lambda dx, dy=None: [(-SX + dx, -SY + (dx if dy is None else dy)), (SX - dx, -SY + (dx if dy is None else dy)), (SX - dx, SY - (dx if dy is None else dy)), (-SX + dx, SY - (dx if dy is None else dy))]
    b.poly([(x, y, ZT) for x, y in ring(0)], C, holes=[[(x, y, ZT) for x, y in ring(1.3)][::-1]], tint=78)
    r = ring(1.3); [b.quad((*r[(k + 1) % 4], 35.08), (*r[k], 35.08), (*r[k], ZT), (*r[(k + 1) % 4], ZT), C, lod=MID) for k in range(4)]
    b.poly([(x, y, 35.08) for x, y in ring(1.3)], "roof_membrane", holes=[[(x, y, 35.08) for x, y in ring(2.6)][::-1]], tint=70, lod=MID); b.poly([(x, y, ZT - .02) for x, y in ring(1.3)], "roof_membrane", tint=50, lod=FAR)
    b.extrude(ring(2.6), 35.08, 37.62, "concrete_smooth", top=False, tint=150)
    for x, y0, y1 in ((-SX + 2.59, 1.1, 4.0),): b.quad((x, y1, 35.4), (x, y0, 35.4), (x, y0, 37.3), (x, y1, 37.3), "louver", lod=MID)
    well = [(-15.5, -4.8), (10.3, -4.8), (10.3, 4.8), (-15.5, 4.8)]
    b.roof(ring(2.45), z=37.62, stages=[stage(run=1.05, rise=.12), stage(pitch=17.03, to=40.35)], mat="roof_shingle_brown", deck="roof_membrane", caps=False, tiles=False, shadow=False)
    d = [(-22.6, -6.8), (22.6, -6.8), (22.6, 6.8), (-22.6, 6.8)]; b.extrude(d, 40.0, 40.93, C, holes=[[(x * .985, y * .955) for x, y in d]], tint=110, lod=MID)
    with b.lod(MID):
        b.extrude(well, 40.37, 40.9, C, tint=110); b.extrude([(-13.3, -2.5), (8.6, -2.5), (8.6, 2.8), (-13.3, 2.8)], 40.4, 42.05, "hvac")
        for x in (-9.0, -1.5, 5.8):
            with b.at(x, .1, 42.05) as q: q.revolve(Profile(2.15, 0).to(2.15, .35).to(2.0, .35).to(2.0, .02), "hvac", n=(24, 12, 0), caps=False); q.poly([(np.cos(t) * 2.0, np.sin(t) * 2.0, .03) for t in np.linspace(0, 2 * np.pi, 25)[:-1]], "shadow_void")
        for x, y in ((14.7, -.7), (16.3, -.7), (18, -.7), (19.8, -.7), (20.8, -2.6), (20.5, 5)):
            with b.at(x, y, 40.35) as q: q.equipment(1.1, 1.1, .9)


# ---------------------------------------------------------------------------------------------- ground floor and terrace
BX, BY0, BY1, GY, GX = 25.73, -9.45, 9.83, 7.10, 12.0              # walls behind the columns; the lobby glass towards the street stands further back
TX, TY, TN, PLAZA = 39.2, 23.93, -33.35, 13.2                     # edges of the terrace; in the middle it runs on level to the pavement of the street
NECK = 12.6                                                       # half width of the connector to the front addition


class LobbyGlass(Curtain):
    """Glass between tall bronze posts; the fields in `doors` hold a pair of glass doors under a transom."""
    def fill(self, p, mat):
        a = self.w / 2; X = np.linspace(-a, a, self.cols + 1); d, h, hd, r = self.depth, self.h, 2.9, .065
        for i in range(self.cols):
            u, v = X[i] + r, X[i + 1] - r
            if i in self.doors:
                p.panes((u, v), (hd + .12, h), d, self.glass); p.box(u, v, d - .10, d, hd, hd + .12, self.mat, skip="BLR", lod=MID); m = (u + v) / 2
                for x0, x1 in ((u, m - .004), (m + .004, v)): self.doors[i].fine(p, x0, x1, 0, hd, d, self)
                p.mark("door", m, 0, 0, w=1.8)
            else: p.panes((u, v), (.12, h), d, self.glass); p.box(u, v, d - .06, d, 0, .12, self.mat, skip="BLR", lod=FINE)
        p.quad((-a, d, 0), (a, d, 0), (a, d, h), (-a, d, h), self.glass, lod=COARSE)
        for x in X[1:-1]: p.box(x - r, x + r, d - .16, d, 0, h, self.mat, skip="BTD", lod=MID)


def base(b):
    w = b.walls([(-BX, BY0), (BX, BY0), (BX, BY1), (GX, BY1), (GX, GY), (-GX, GY), (-GX, BY1), (-BX, BY1)], z1=Z[0], z0=FOOT - .3, mat=BLACK, name="base", shadow=False)
    G = w[4]; leaf = Leaf("g", (), stile=.09, handle="long", hmat="aluminium"); G.zone(9.95, 11, BR)
    G.put(LobbyGlass(26 * p0, 5.8, cols=13, glass="glass_window", mat=BR, depth=.10, doors={3: leaf, 9: leaf}, use="lobby"), G.L / 2, FOOT, floor=FOOT)
    lou = Window(1.9, 1.32, Louver(.12, BR), frame=.05, mat=BR, depth=.06); w[7].put(lou, w[7].u_of(-BX, .1), 8.39); w[1].put(lou, w[1].u_of(BX, -.1), 8.39)
    # flat ceiling of the arcade behind the ledges, with small round lamps
    xs, ys = [-XF + YG, -BX, -20.7, -GX, -4.14, 4.14, GX, 20.7, BX, XF - YG], [-YF + YG, BY0, -4, 4, GY, BY1, YF - YG]
    for x0, x1 in zip(xs[:-1], xs[1:]):
        for y0, y1 in zip(ys[:-1], ys[1:]):
            if -BX <= x0 and x1 <= BX and BY0 <= y0 and (y1 <= GY or (y1 <= BY1 and abs(x0 + x1) / 2 > GX)): continue
            b.quad((x0, y0, Z[0]), (x0, y1, Z[0]), (x1, y1, Z[0]), (x1, y0, Z[0]), C, lod=MID)
    b.poly([(x, y, Z[0]) for x, y in ((-XF + YG, -YF + YG), (-XF + YG, YF - YG), (XF - YG, YF - YG), (XF - YG, -YF + YG))], C, lod=FAR)
    for q, k, H in sides(b):
        for x, W in bays(H):
            if k == 0 and abs(x) < NECK: continue
            with q.at(x, 2.9, Z[0] - .004) as f: t = np.linspace(0, 2 * np.pi, 11)[:-1]; f.poly(np.c_[np.sin(t) * .10, np.cos(t) * .10, 0 * t], "lamp_glow", lod=FINE); f.mark("light", 0, 0, -.05, d=(0, 0, -1), light="spot")
    b.note("Woodruff Library: the walls behind the columns are photographed on the street and north-east sides only; the south-west side repeats them. The lamps in the arcade ceiling are placed by eye.")


def terrace(b):
    """Buff concrete squares with blue-grey stone on the column lines, all on the module p0, laid out from the middle of the tower."""
    P, S = (have("precast_panel"), (3 / p0, 1.5 / p0), 104), ("granite", (.9 / p0, .6 / p0), 118); g = lambda k: k * p0
    X = sorted({round(v * f, 4) for v in (TX, 38.1, g(33), g(32), g(31), PLAZA, NECK, *[g(9 * i + 4) for i in range(3)], *[g(9 * i + 5) for i in range(3)]) for f in (-1, 1)}); Y = sorted({round(v, 4) for v in (TN, TN + 1.1, -g(24), *[f * g(k) for k in (16, 15, 14, 6, 5) for f in (-1, 1)], BY0, BY1, GY, TY - 1.05, TY, 27.0, 30.0)})
    rowb = lambda x, y: (14 * p0 < abs(y) < 16 * p0 and abs(x) < 33 * p0) or (31 * p0 < abs(x) < 33 * p0 and abs(y) < 16 * p0)
    cols = lambda v: any(9 * i + 4 < abs(v) / p0 < 9 * i + 5 for i in range(4)); rows = lambda v: 5 < abs(v) / p0 < 6 or 14 < abs(v) / p0 < 15
    for y0, y1 in zip(Y[:-1], Y[1:]):
        run = None
        for x0, x1 in list(zip(X[:-1], X[1:])) + [(None, None)]:
            kind = None
            if x0 is not None:
                x, y = (x0 + x1) / 2, (y0 + y1) / 2; out = (y > TY and abs(x) > PLAZA) or (y < BY0 and abs(x) < NECK) or (abs(x) < BX and BY0 < y < GY) or (GX < abs(x) < BX and GY < y < BY1)
                edge = (abs(x) > 38.1 and y < TY) or (TY - 1.05 < y < TY and abs(x) > PLAZA) or (y < TN + 1.1); kind = None if out else S if edge or rowb(x, y) or (abs(y) > 16 * p0 and cols(x)) or (abs(x) > 33 * p0 and rows(y)) else P
            if run and (kind is not run[0]):
                m, (su, sv), t = run[0]; q = np.array([(run[1], y0), (x0 if x0 is not None else X[-1], y0), (x0 if x0 is not None else X[-1], y1), (run[1], y1)]); b.poly(np.c_[q, np.full(4, FOOT)], m, uv=q * [su, sv], tint=t, lod=MID); run = None
            if kind and not run: run = (kind, x0)
    ring = [(-NECK, TN), (-NECK, BY0), (NECK, BY0), (NECK, TN), (TX, TN), (TX, TY), (PLAZA, TY), (PLAZA, 30), (-PLAZA, 30), (-PLAZA, TY), (-TX, TY), (-TX, TN)]; from kit.mesh import earcut2
    b.poly([(x, y, FOOT) for x, y in ring], P[0], lod=FAR); b.collide(np.c_[ring, np.full(len(ring), FOOT)], earcut2([np.array(ring)]))
    # retaining walls: smooth concrete towards the streets, granite rubble above the ravine
    for i, m in ((3, "granite_ashlar"), (4, "granite_ashlar"), (5, "concrete_smooth"), (6, "concrete_smooth"), (8, "concrete_smooth"), (9, "concrete_smooth"), (10, "concrete_smooth"), (11, "concrete_smooth")):
        a, e = np.array(ring[i], float), np.array(ring[(i + 1) % len(ring)], float); n = max(1, int(np.linalg.norm(e - a) / 6)); t = np.linspace(0, 1, n + 1); Q = a + (e - a) * t[:, None]; zs = [b.ground(*q) - .5 for q in Q]; top = FOOT - .28 if m != "concrete_smooth" else FOOT
        b.poly(np.r_[np.c_[Q, np.minimum(zs, FOOT - .3)], np.c_[Q, np.full(n + 1, top)][::-1]], m)
        if top < FOOT: b.quad((*a, top), (*e, top), (*e, FOOT), (*a, FOOT), "concrete_smooth")
        b.collide([(*a, min(zs)), (*e, min(zs)), (*e, FOOT), (*a, FOOT)], [[0, 1, 2], [0, 2, 3]])
    railings(b); stairs(b)


def arc(cx, cy, r, a0, a1, n=6): t = np.radians(np.linspace(a0, a1, n + 1)); return [(cx + r * np.cos(v), cy + r * np.sin(v)) for v in t]


def fence(b, path, step=1.85):
    """Black railing with close upright bars and a broad top rail."""
    q = np.array(path, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; n = max(1, round(L[-1] / step))
    b.handrail(np.c_[q, np.full(len(q), FOOT)], h=1.03, kind="pickets", spacing=.135, mat="paint_black", posts=np.linspace(0, L[-1], n + 1), collide=True); b.pipe(np.c_[q, np.full(len(q), FOOT + 1.05)], .034, "paint_black", n=(8, 4, 0))


def railings(b):
    """The railing stands back from the edge and swings out in a bay between every two column lines; short straight pieces cross the stone bands."""
    r, h = 1.6, 3.45; yo = TY - 1.40; xo = TX - 1.40
    bay = lambda m, f: [f(*q) for q in [(m + h, yo - r - .6)] + arc(m + h - r, yo - r, r, 0, 90) + arc(m - h + r, yo - r, r, 90, 180) + [(m - h, yo - r - .6)]]
    link = lambda m, f: [f(m + .72, yo - 1.4), f(m - .72, yo - 1.4)]
    for f in (1, -1):
        near = lambda x, y, f=f: (f * x, y)
        for m in (2 * B, 3 * B): fence(b, bay(m, near)); fence(b, link(m + B / 2, near))
        fence(b, [(f * PLAZA, 29.6), (f * PLAZA, yo - r - .6)])                              # beside the level way in from the street
        c0 = arc(xo - 6.6, yo - 6.6, 6.6, 0, 90, 8)                                         # big round corner
        fence(b, [(f * x, y) for x, y in [(xo - r - .2, 14.05)] + arc(xo - r, 14.05 + r, r, -90, 0, 5) + c0 + arc(3.5 * B + .72 + r, yo - r, r, 90, 180) + [(3.5 * B + .72, yo - r - .6)]])
    side = lambda x, y: (-(y + xo - yo), x)
    for m in (9.2,): fence(b, bay(m, side))
    fence(b, bay(0, side)); fence(b, link(5.0625, side))
    fence(b, [(-xo, -11.4), (-xo, TN + 1.4), (-NECK - .2, TN + 1.4)])
    # low solid parapet above the ravine
    b.garden_wall([(TX - .2, 12.6), (TX - .2, TN + .2), (NECK, TN + .2)], FOOT + 1.0, "concrete_smooth", thick=.35, base=FOOT, coping=.1, over=.0)
    b.note("Woodruff Library: the railing bays are measured at the east corner; the south-west half of the terrace repeats them. The parapet above the ravine and the two closed lower storeys there are known only from the air.")


def stairs(b):
    """Broad flight from the north end of the terrace down to the walk on Asbury Circle."""
    y0, y1, n = -11.0, -5.0, 17
    with b.at(-TX, (y0 + y1) / 2, FOOT, rot=-90) as q:
        q.steps(y1 - y0, n, rise=(FOOT - 1.45) / n, run=.31, mat="step_concrete", below=.7); L = n * .31; dz = FOOT - 1.45
        for s_ in (-1, 1):
            x = s_ * 3.15; q.slab([(-L - .5, -dz - .8), (.1, -dz - .8), (.1, .42), (-L - .5, .42)] if s_ > 0 else [(-L - .3, -dz - .8), (.1, -dz - .8), (.1, .1), (-.3, .1), (-L - .3, -dz + .1)], x - .17, x + .17, "concrete_smooth"); q.collide_box(x - .17, x + .17, -L - .3, 0, -dz - .5, .42)
        for x in (-2.9, 0, 2.9): q.handrail([(x, 0, 0), (x, -L + .31, -dz)], h=.92, end=.3, mat="paint_black")


def build():
    b = Building("woodruff-library", "Robert W. Woodruff Library", osm=["way/41169862", "way/65948344"], origin=(138.975, -47.35), angle=-143.97, floors=(-1.0, FOOT) + tuple(z + .45 for z in Z))
    tower(b); base(b); terrace(b); return b


if __name__ == "__main__": build().save(budget=(60000, 9000, 2000), check="--check" in sys.argv)
