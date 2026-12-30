"""Robert W. Woodruff Library: tower of 1969 (Warner Burns Toan Lunde), its terrace, the round front addition of 1997 and the bridge to Candler Library.

Frame: origin = middle of the tower roof, x to the right (south-west) as you stand on the Quad side, y into the building (south-east, towards the street), z = world height.
Plan and heights from the 2018 lidar and the aerials of June 2024, facades from nine photographs solved together (poses/woodruff-library.json): 1 to 10 cm.
The tower is laid out on a 3-foot module p: bays of 9 p, the middle bay of the short sides 11 p. The addition has four equal sides, each an arc between two straight pavilions."""
import os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."), os.path.dirname(os.path.abspath(__file__))]
import numpy as np
from kit import *
from kit.classical import _glyphs
from kit.roofscape import device
from kit.mesh import MAT, earcut2, unit
from _centre_parts import rail as railing

have = lambda *names: next(m for m in names if m in MAT)          # the first of these materials that exists
C, BR, LINE = "concrete_white", "bronze_dark", "sign_dark"
PC = "paint_cream"                                                # columns, ledges and vaults are painted a warm cream, the slab above them is left grey (photographs 014 and wm, June 2024)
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
    q = Part(); r, d, m = .23, .045, 1.09; a, e = 2 * c, 2 * c - s; T, K = 31.28, Z[0] + .1
    back = [(c, 0), (c, l), (c - s, l)] + ([(c - s, m), (-c + m, e), (-c + l, e), (-c + l, a), (-c, a)] if corner else [(c - s, a), (-c + s, a), (-c + s, l), (-c, l)])
    q.extrude([(-c, 0)] + back, FOOT - .4, 9.3, PC, top=False, lod=FINE)                     # up to the terrace ceiling as a solid with eased edges, above it only the faces one can see
    q.extrude([(-c, 0), (c, 0), (c, a), (-c, a)], FOOT - .4, ZJ, PC, top=False, lod=COARSE if corner else (1,))
    if not corner: [q.quad((*A, FOOT - .4), (*E, FOOT - .4), (*E, ZJ), (*A, ZJ), PC, lod=FAR) for A, E in (((-c, a), (-c, 0)), ((-c, 0), (c, 0)), ((c, 0), (c, a)))]
    with q.lod(FINE):
        up = lambda A, E, z0, z1: q.quad((*A, z0), (*E, z0), (*E, z1), (*A, z1), PC)
        for A, E in zip(back[:-1], back[1:]): up(A, E, 9.3, ZJ if corner or (A, E) in ((back[0], back[1]), (back[2], back[3])) else K)
        if not corner: up(back[-2], back[-1], 9.3, K); up(back[-1], (-c, 0), 9.3, ZJ); up(back[-3], back[-2], 9.3, ZJ)
        for face in range(1 + corner):
            with q.at(*((0, 0, 0, 0) if not face else (-c, c, 0, -90))) as f:
                p = lambda x0, x1, y0, y1, z0, z1, mat=PC: f.quad((x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1), mat)
                p(-c, -r, 0, 0, 9.3, T); p(-r, r, d, d, 9.3, T); p(r, c, 0, 0, 9.3, T); p(-r, -r, 0, d, 9.3, T); p(r, r, d, 0, 9.3, T); p(-c, c, 0, 0, T, ZJ)
                f.quad((-r, 0, 9.3), (r, 0, 9.3), (r, d, 9.3), (-r, d, 9.3), PC); f.quad((-r, d, T), (r, d, T), (r, 0, T), (-r, 0, T), PC)
                for i, z in enumerate(Z[:4]):
                    for x0, x1, y in ((-c, -r, 0), (-r, r, d), (r, c, 0)) if i < 2 else ((-c, c, 0),): p(x0, x1, y - .004, y - .004, z - .006, z + .006, LINE)
        for sx in ((1,) if corner else (-1, 1)): y0, y1 = (0, l) if sx > 0 else (l, 0); q.quad(*[(sx * (c + .004), y, z) for y, z in ((y0, Z[0] - .006), (y1, Z[0] - .006), (y1, Z[0] + .006), (y0, Z[0] + .006))], LINE)
    q.collide_box(-c, c, 0, a, FOOT - .4, FOOT + 4); q.shadow_box(-c, c, 0, a, FOOT, 12)
    return q


def vault_foot(gy, gx=None):
    """Upper end of a column: it flares to both sides and outwards like a square trumpet. gy: reach towards the front; gx: a corner column, reach towards the left."""
    q = Part(); a = 2 * c; F = FLARE
    for lv, n in ((0, 6), (1, 4), (2, 2)):
        t = np.linspace(0, np.pi / 2, n + 1); u = 1 - np.cos(t); z = ZJ + (ZC - ZJ) * np.sin(t); o = np.zeros(n + 1)
        ring = [(-c - F * u, o + a), (-c - F * u, -gy * u), (c + F * u, -gy * u), (c + F * u, o + a)] if gx is None else [(o + c, a + F * u), (-c - gx * u, a + F * u), (-c - gx * u, -gy * u), (c + F * u, -gy * u), (c + F * u, o + a)]
        q.grid(np.array([np.c_[x, y, z] for x, y in ring]), PC, sharp_u=range(1, len(ring) - 1), lod=(lv,))
        if lv == 2: continue
        if gx is None: q.poly(np.r_[np.c_[-c - F * u, o + a, z], np.c_[c + F * u, o + a, z][::-1]], PC, lod=(lv,))
        else: q.poly(np.r_[[(c, a, ZC)], np.c_[c + F * u, o + a, z][::-1]], PC, lod=(lv,)); q.poly(np.r_[np.c_[o + c, a + F * u, z], [(c, a, ZC)]], PC, lod=(lv,))
    with q.lod(FINE):                                                                       # two small uplights on short arms in the bays beside it
        for sx in (-1, 1) if gx is None else (1,): uplight(q, sx * c, .55, 90 * sx)
        if gx is not None: uplight(q, -c + .55, a, 180)
    return q


def uplight(q, x, y, rot):
    with q.at(x, y, 31.60, rot=rot) as f: f.box(-.07, .07, -.24, 0, -.07, .10, "paint_black", skip="BT", bevel=0); f.mark("light", 0, -.19, .12, d=(0, 0, 1), light="spot")


# ---------------------------------------------------------------------------------------------- floors
def ledge(W, cl, cr, joints=False):
    """Concrete ledge under a row of windows; z = 0 its underside. cl, cr: it meets a corner column on the left or right."""
    q = Part(); w = W / 2 - c + s; e = 2 * c - s; xl, xr = (lambda d: -w - (e - d) * cl), (lambda d: w + (e - d) * cr)
    with q.lod(FINE):
        q.quad((xl(l), l, 0), (xl(YG), YG, 0), (xr(YG), YG, 0), (xr(l), l, 0), PC); q.quad((xl(l), l, 0), (xr(l), l, 0), (xr(l), l, .47), (xl(l), l, .47), PC); q.quad((xl(l), l, .47), (xr(l), l, .47), (xr(YG), YG, 1.10), (xl(YG), YG, 1.10), PC)
        for x in (-w / 3, w / 3) if joints else (): q.quad((x - .005, l - .004, 0), (x + .005, l - .004, 0), (x + .005, l - .004, .47), (x - .005, l - .004, .47), LINE)
    return q


def parapet(W, cl, cr):
    """Ledge of the top floor with the parapet of its balcony and a flat rail on short studs; its inner side is seen from the air across the corners of the balcony."""
    q = Part(); w = W / 2 - c + s; e = 2 * c - s; xl, xr = (lambda d: -w - (e - d) * cl), (lambda d: w + (e - d) * cr); f = lambda x0, x1, y0, y1, z0, z1, m=PC: q.quad((x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1), m); h = 31.42 - Z[6]
    with q.lod(FINE):
        q.quad((xl(l), l, 0), (xl(YG), YG, 0), (xr(YG), YG, 0), (xr(l), l, 0), PC); f(xl(l), xr(l), l, l, 0, .47); q.quad((xl(l), l, .47), (xr(l), l, .47), (xr(1.0), 1.0, .835), (xl(1.0), 1.0, .835), PC)
        f(-w + .05, w - .05, 1.0, 1.0, .835, h); f(-w + .05, w - .05, 1.0, 1.16, h, h); f(w - .05, -w + .05, 1.16, 1.16, .60, h); f(-w, w, 1.03, 1.03, h + .08, h + .12, BR)
        for x in (-.72 * w, 0, .72 * w): f(x - .02, x + .02, 1.04, 1.04, h, h + .08, BR)
    return q


def windows(W, cl=0, cr=0, gone=(), grade=0):
    """Window band of one bay above its ledge: small lights with grey posts below and above, dark metal screens 15 cm in front between them.
    cl, cr: next to a corner column it stops short of it, and one sees the sky through the slit. gone: numbers of screens taken away. grade: 0 near the terrace, 1 above it, 2 far up (flat pieces)."""
    q = Part(); w = W / 2 - c + s; n = 3 if W == B else 4; h = Z[1] - Z[0]; a, e = -w + .405 * cl, w - .405 * cr; sa, se = -w + .23 * cl, w - .23 * cr; K = [k * p0 for k in range(-n, n + 1)]; J = [k * p0 for k in ((-3, -1, 1, 3) if n == 3 else (-4, -2, 0, 2, 4))]
    X = [sa] + J + [se]; f = lambda x0, x1, y, z0, z1, m: q.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), m)
    with q.lod(FINE):
        q.panes([a, *J, e] if not grade else [a, J[1], J[-2], e] if grade < 2 else [a, e], (1.10, 1.47), YG, "glass_window"); q.panes([a, *K, e] if grade < 2 else [a, J[1], J[-2], e], (2.66, h), YG, "glass_window")
        for x in K:
            if not grade: f(x - .045, x + .045, YG - .09, 1.10, 1.47, PO); q.box(x - .045, x + .045, YG - .09, YG, 2.66, h, PO, skip="BTD")
            else: f(x - .045, x + .045, YG - .05, 2.66, h, PO)
        if grade < 2: f(a, e, YG - .055, h - .05, h, BR); q.quad((sa, YS, 2.67), (se, YS, 2.67), (se, YG, 2.67), (sa, YG, 2.67), PO)
        if grade < 2: f(sa, se, YS + .05, 1.45, 2.67, "shadow_void")
        for i, (u, v) in enumerate(zip(X[:-1], X[1:])):
            if i in gone:
                q.panes(np.linspace(u, v, 3), (1.47, 2.66), YG, "glass_window"); q.box(u, v, YG - .06, YG, 1.44, 1.52, PO, skip="BLR"); q.box(u, v, YG - .06, YG, 2.60, 2.68, PO, skip="BLR"); [q.box(x - .03, x + .03, YG - .06, YG, 1.52, 2.60, PO, skip="BTD") for x in np.linspace(u, v, 3)]
            elif grade < 2 or gone: f(u + .008, v - .008, YS, 1.45, 2.67, DK); q.quad((u + .008, YS, 1.45), (u + .008, YG, 1.45), (v - .008, YG, 1.45), (v - .008, YS, 1.45), DK)
        if grade == 2 and not gone: f(sa, se, YS, 1.45, 2.67, DK); q.quad((sa, YS, 1.45), (sa, YG, 1.45), (se, YG, 1.45), (se, YS, 1.45), DK)
        for x, g in ((sa, cl), (se, cr)):                                                   # ends of the screens beside the slits
            if g: q.quad(*[(x, y, z) for y, z in ((YS, 1.45), (YG, 1.45), (YG, 2.67), (YS, 2.67))][::-1 if x < 0 else 1], DK)
    if cl:                                                                                  # the cut corner of the glass box (left end only: each corner is drawn once)
        x = -w - 2 * c + s; g = 2 * c + .38; P = [(x + YG, g), (x + g, YG)]
        for z0, z1, m in ((1.10, 1.45, BR), (1.45, 2.67, DK), (2.67, h, BR)): q.quad((*P[0], z0), (*P[1], z0), (*P[1], z1), (*P[0], z1), m, lod=FINE)
        q.quad((*P[0], 1.10), (*P[1], 1.10), (*P[1], h), (*P[0], h), DK, lod=(1,)); q.poly([(x + YG, YG, 1.10), (*P[1], 1.10), (*P[0], 1.10)], PC, lod=MID); q.poly([(x + YG, YG, h), (*P[0], h), (*P[1], h)], PC, lod=MID)
    return q


def tower(b):
    ox, oy = SX - XF - BORDER, SY - YF - BORDER                                             # how far the vaults reach outwards on the short and long sides
    S, SC = shaft(False), shaft(True); feet = {XF: vault_foot(oy), YF: vault_foot(ox)}; corner = {XF: vault_foot(oy, ox), YF: vault_foot(ox, oy)}; keep = {}
    def get(f, *a): return keep.setdefault((f, a), None) or keep.update({(f, a): f(*a)}) or keep[(f, a)]
    for q, k, H in sides(b):
        row = bays(H); q.put(SC, -H + c); q.put(corner[H], -H + c)
        for (x, W), (x1, _) in zip(row[:-1], row[1:]): q.put(S, x + W / 2); q.put(feet[H], x + W / 2)
        for i, (x, W) in enumerate(row):
            cl, cr = int(i == 0), int(i == len(row) - 1); q.put(get(parapet, W, cl, cr), x, 0, Z[6])
            for j in range(6):
                gone = {(2, 4, 5): (3, 4), (2, 4, 4): (0, 1)}.get((k, j, i), ()); q.put(get(ledge, W, cl, cr, j < 2 and k > 0), x, 0, Z[j]); q.put(get(windows, W, cl, cr, gone, min(j, 2) if k else 2), x, 0, Z[j], room=17 * j + 41 * k + i // 2, use="library", floor=Z[j] + .45)
        for j, z in enumerate(Z):                                                           # farther away: plain strips behind the columns
            t = (H - l, H - YG); f = lambda e, y, z0, z1, m, lv, **kw: q.quad((-e, y, z0), (e, y, z0), (e, y, z1), (-e, y, z1), m, lod=lv, **kw); top = j == 6; y, zs, g = (1.0, .835, H - 1.0) if top else (YG, 1.1, H - YG)
            q.quad((-t[0], l, z), (YG - H, YG, z), (H - YG, YG, z), (t[0], l, z), PC, lod=(1,)); f(t[0], l, z, z + .47, PC, COARSE); q.quad((-t[0], l, z + .47), (t[0], l, z + .47), (g, y, z + zs), (-g, y, z + zs), PC, lod=COARSE)
            if top:
                f(g, y, z + zs, 31.45, PC, COARSE); f(H - 1.1, 1.03, 31.49, 31.55, BR, (1,)); q.quad((-H + 1.16, 1.16, z + .6), (H - 1.16, 1.16, z + .6), (H - 3.65, 3.65, z + .6), (-H + 3.65, 3.65, z + .6), "concrete_smooth")
                e = H - 1.16; f(-e, 1.16, z + .6, 31.45, PC, COARSE); q.quad((-g, 1.0, 31.45), (g, 1.0, 31.45), (e, 1.16, 31.45), (-e, 1.16, 31.45), PC, lod=COARSE); continue      # inner side and top of the parapet
            g1 = H - 2 * c - .23; f(g1, 1.34, z + 1.10, z + 1.45, "glass_window", (1,), seed=17 * j + 41 * k, tint=70); f(g1, 1.34, z + 1.45, z + 2.67, DK, (1,)); f(g1, 1.34, z + 2.67, Z[j + 1], "glass_window", (1,), seed=17 * j + 41 * k, tint=70)
            f(t[1], YG, z + 1.1, Z[j + 1], DK, FAR)
        g = H - 3.65; n = int(round(2 * g / (2 * p0))); X = np.linspace(-g, g, n + 1)       # glass of the top floor, set back behind a balcony
        q.panes(X, (Z[6] + .6, ZC), 3.65, "glass_dark"); q.quad((-g, 3.65, Z[6] + .6), (g, 3.65, Z[6] + .6), (g, 3.65, ZC), (-g, 3.65, ZC), "glass_dark", lod=COARSE)
        for x in X[1:-1]: q.quad((x - .03, 3.56, Z[6] + .6), (x + .03, 3.56, Z[6] + .6), (x + .03, 3.56, ZC), (x - .03, 3.56, ZC), BR, lod=FINE)
        q.box(-g, g, 3.58, 3.65, ZC - .16, ZC, BR, skip="BLRT", lod=FINE)
        for x, W in row if k else ():                                                       # joints that bound the flat crown between two vaults
            e = p0 if W == B else 2 * p0
            for u in (x - e, x + e): q.quad((u - .006, 3.6, ZC - .004), (u + .006, 3.6, ZC - .004), (u + .006, -(oy if H == XF else ox), ZC - .004), (u - .006, -(oy if H == XF else ox), ZC - .004), LINE, lod=FINE)
    soffit(b); hat(b)
    b.shadow_box(-XF + 1.4, XF - 1.4, -YF + 1.4, YF - 1.4, Z[0], ZC); b.shadow_box(-SX, SX, -SY, SY, ZC, ZT); b.shadow_box(-23, 23, -9, 9, ZT, 40.3)
    b.note("Woodruff Library: which window screens are open and what the room behind the glass of the top floor looks like is only known for one bay of the street side.")


def soffit(b):
    """Underside of the roof slab: flat ceiling between the vaults, a step, and the border with one row of square coffers (sunk on the two sides that one sees from the street, dark fields elsewhere)."""
    for q, k, H in sides(b):
        g = (SY - YF if H == XF else SX - XF) - BORDER; a = 2 * c; down = lambda x0, x1, y0, y1, **kw: q.quad((x0, y0, ZC), (x0, y1, ZC), (x1, y1, ZC), (x1, y0, ZC), PC, **kw); deep = k in (2, 3)
        for x, W in bays(H):                                                                # flat crowns between the vaults, cut where the light changes
            e = W / 2 - c - FLARE
            for y0, y1 in ((-g, 0), (0, a)): down(x - e, x + e, y0, y1, lod=MID)
        q.quad((-H + a, a, ZC), (-H + 3.65, 3.65, ZC), (H - 3.65, 3.65, ZC), (H - a, a, ZC), PC, lod=MID); q.quad((-H, -g, ZC), (-H + 3.65, 3.65, ZC), (H - 3.65, 3.65, ZC), (H, -g, ZC), PC, lod=FAR)
        A = (SX if H == XF else SY); e = -(SY - YF if H == XF else SX - XF); I = A - BORDER; n = 35 if H == XF else 18; v0, v1 = .62, 1.38; h = .38
        q.quad((-I, e + BORDER, ZC), (I, e + BORDER, ZC), (I, e + BORDER, ZS), (-I, e + BORDER, ZS), PC)
        q.quad((-A, e, ZS), (A, e, ZS), (A, e, ZT), (-A, e, ZT), C, tint=78)                 # fascia, greyer than the columns
        for x in np.linspace(-A, A, (18 if H == XF else 10))[1:-1]: q.quad((x - .006, e - .004, ZS), (x + .006, e - .004, ZS), (x + .006, e - .004, ZT), (x - .006, e - .004, ZT), LINE, lod=FINE)
        strip = lambda d0, d1, **kw: q.quad((-A + d0, e + d0, ZS), (-A + d1, e + d1, ZS), (A - d1, e + d1, ZS), (A - d0, e + d0, ZS), PC, **kw)
        strip(0, v0, lod=(0, 1) if deep else (1,)); strip(v1, BORDER, lod=(0, 1) if deep else (1,)); strip(v0, v1, lod=(1,), tint=92); strip(0, BORDER, lod=FAR if deep else (0, 2))
        q.quad((-A + .11, e + .11, ZS - .004), (-A + .13, e + .13, ZS - .004), (A - .13, e + .13, ZS - .004), (A - .11, e + .11, ZS - .004), LINE, lod=FINE)
        S = [(-A + v0, -A + v1)] + [((j + .5) * p0 - h, (j + .5) * p0 + h) for j in range(-n, n)]; cut = [*S, (A - v1, None)]; lamps = {0, 8, 18, 28, 2 * n - 7, 2 * n - 17, 2 * n - 27} if n == 35 else {9, 19, 28}; y0, y1 = e + v0, e + v1; zt = ZS + .12
        with q.lod(FINE):
            for j, (x0, x1) in enumerate(S):
                if not deep: q.quad((x0, y0, ZS - .008), (x0, y1, ZS - .008), (x1, y1, ZS - .008), (x1, y0, ZS - .008), PC, tint=58)
                else:
                    x2 = cut[j + 1][0]; q.quad((x1, y0, ZS), (x1, y1, ZS), (x2, y1, ZS), (x2, y0, ZS), PC); q.quad((x0, y0, zt), (x0, y1, zt), (x1, y1, zt), (x1, y0, zt), PC)
                    q.quad((x0, y1, ZS), (x1, y1, ZS), (x1, y1, zt), (x0, y1, zt), PC); q.quad((x0, y0, ZS), (x0, y1, ZS), (x0, y1, zt), (x0, y0, zt), PC); q.quad((x1, y1, ZS), (x1, y0, ZS), (x1, y0, zt), (x1, y1, zt), PC)
                if j in lamps: t = np.arange(8) * np.pi / 4; q.poly(np.c_[(x0 + x1) / 2 + np.sin(t) * .11, (y0 + y1) / 2 + np.cos(t) * .11, np.full(8, (zt if deep else ZS) - .012)], "paint_black")


@device("pit_tower", size=(22.0, 4.5, 5.87), solid=lambda p: (-p["w"] / 2, p["w"] / 2, -p["d"] / 2, p["d"] / 2, 0, p["h"]))
def pit_tower(k, w=22.0, d=4.5, h=5.87, *, cells=3, r=2.0, deck=5.63, mat="metal_panel_light"):
    """Cooling tower that stands in a pit: cells in a row, each with a fan nearly as wide as itself, a white deck, louvres on the long sides. Only the upper third is ever seen."""
    a, c = w / 2, d / 2; k.a, k.c = a, c; s = w / cells; X = -a + (np.arange(cells) + .5) * s; n = 14 if k.near else 8
    for q in "FB": k.rect(q, -a, a, .5, deck, 0, "louver", 60)
    for q in "LR": k.rect(q, -c, c, .5, deck, 0, mat, -18)
    for x in X: k.turn(x, 0, [(r * 1.07, deck - .01), (r, h - .06), (r, h)], n, mat, 8, soft=True) if k.near else k.turn(x, 0, [(r * 1.05, deck - .01), (r, h)], n, mat, 8)
    k.quad((-a - .06, -c - .06, deck), (a + .06, -c - .06, deck), (a + .06, c + .06, deck), (-a - .06, c + .06, deck), mat, 14)
    for x in X: k.cap(x, 0, h - (.10 if k.near else .02), r * .97, n, "fan", -14, fan=True, seed=int(37 * x) & 255)
    if not k.near: return
    for x in X: k.turn(x, 0, [(r, h), (r * .97, h), (r * .97, h - .11)], n, mat, -8)
    for q in "FB":
        for x in -a + np.arange(cells * 3 + 1) * s / 3: u = np.clip(x, -a + .05, a - .05); k.box(u - .05, u + .05, -.05, .03, .5, deck, mat, "BTD", -10, M=k.at(q))
        k.plate(q, -a - .04, a + .04, deck - .30, deck - .01, .05, mat, 0, "D")
    for q in "LR": k.plate(q, -c, c, deck - .30, deck - .01, .05, mat, -6, "D"); k.door(q, 0, 2.9, .8, 1.7, mat, -14, window=False)
    for x in X[1:] - s / 2: k.quad((x - .02, -c, deck + .004), (x + .02, -c, deck + .004), (x + .02, c, deck + .004), (x - .02, c, deck + .004), "shadow_void", 60)
    for x in X: k.box(x + s / 2 - .62, x + s / 2 - .12, -c + .12, -c + .62, deck, deck + .05, "galvanized", "D", 10)


def hat(b):
    """Roof of the tower (lidar, June 2024, October 2025): rim, gutter 1.4 m deep, upstand, hipped slopes, dark brown, round a well: its dark deck lies level with the pale coping, and in the middle
    three fans of a cooling tower look out of a pit with a broad white kerb. The small things on the deck are in roofs/woodruff-library.json."""
    ring = lambda d: [(-SX + d, -SY + d), (SX - d, -SY + d), (SX - d, SY - d), (-SX + d, SY - d)]; rect = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    def rings(steps, mats, lod):                                                            # stepped edge of the slab: (distance from the edge, height)
        for (d0, z0), (d1, z1), (m, t) in zip(steps[:-1], steps[1:], mats):
            A, E = ring(d0), ring(d1); [b.quad((*A[k], z0), (*A[(k + 1) % 4], z0), (*E[(k + 1) % 4], z1), (*E[k], z1), m, lod=lod, tint=t) for k in range(4)]
    G, U = ("roof_membrane_grey", 20), ("concrete_smooth", 118); rings([(0, ZT), (.62, ZT - .02), (.62, 35.05), (2.78, 35.05), (2.78, 37.66)], ((C, 128), (C, 80), G, U), MID); rings([(0, ZT), (2.78, ZT - .4), (2.78, 37.66)], ((C, 110), U), FAR)
    x, y0, y1 = -SX + 2.77, 1.1, 4.0; b.quad((x, y1, 36.45), (x, y0, 36.45), (x, y0, 37.4), (x, y1, 37.4), "louver", lod=FINE)
    well, pit, zw, zd, zk = (-21.95, 21.95, -6.40, 6.40), (-14.35, 10.3, -4.3, 4.35), 40.95, 40.84, 41.0; grow = lambda q, e: (q[0] - e, q[1] + e, q[2] - e, q[3] + e)
    b.roof(ring(2.745), z=37.66, stages=[stage(run=.45, rise=.08), stage(pitch=17.03, to=40.45)], mat="mulch_bark", holes=[rect(*grow(well, .02))], caps=False, tiles=False, shadow=False, tint=0)      # the only dull dark brown there is; satin paint shines white against the sun
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)): b.pipe([(sx * (SX - 2.76), sy * (SY - 2.76), 37.66), (sx * (SX - 3.2), sy * (SY - 3.2), 37.76), (sx * well[1], sy * well[3], 40.47)], .13, "copper_brown", n=(6, 3, 0), caps=False, squash=.7)
    up = lambda q, z0, z1, m, t, lod, flip=False: [b.quad(*[(*(q_[i] if e == 0 else q_[j]), z) for e, z in ((0, z0), (1, z0), (1, z1), (0, z1))][::-1 if flip else 1], m, tint=t, lod=lod) for q_ in [rect(*q)] for i, j in ((0, 1), (1, 2), (2, 3), (3, 0))]
    flat = lambda q, z, m, t, lod, hole=None: b.poly([(*v, z) for v in rect(*q)], m, holes=[[(*v, z) for v in rect(*hole)[::-1]]] if hole else (), tint=t, lod=lod)
    up(grow(well, .03), 40.36, zw, C, 118, ALL); flat(grow(well, .03), zw, C, 134, ALL, grow(well, -.36)); up(grow(well, -.36), zd - .02, zw, C, 100, ALL, True)
    DECK = ("roof_epdm", 60); flat(grow(well, -.34), zd, *DECK, MID, grow(pit, .92)); flat(grow(well, -.34), zd, *DECK, FAR)
    up(grow(pit, .95), zd - .02, zk, C, 116, MID); flat(grow(pit, .95), zk, C, 140, MID, pit); up(pit, 36.41, zk, "concrete_smooth", 70, MID, True); flat(pit, 36.41, "roof_membrane_grey", 40, MID); b.box(-14.3, -12.5, -4.25, -2.2, 40.70, 40.78, "steel_rusty", skip="LF", lod=MID, bevel=0, tint=190)
    with b.at(-2.2, .19, 36.41, tint=150) as q: q.pit_tower(far=False, shadow=False)
    b.quad((-13.2, -2.06, 41.2), (8.8, -2.06, 41.2), (8.8, 2.44, 41.2), (-13.2, 2.44, 41.2), "metal_panel_light", lod=FAR, tint=150)
    for x, s_ in ((-9.85, 0), (-2.35, 0), (4.9, 0), (-8.7, 1), (-.72, 1), (6.06, 1)): y0, y1 = ((-4.3, -2.06), (2.44, 4.35))[s_]; b.box(x - .5, x + .5, y0, y1, 40.68, 40.76, "galvanized", skip="FB", lod=MID, bevel=0)   # gratings from the kerb to the tower
    for P in ([(-7.4, -3.4, 36.38), (-7.4, -3.4, 39.55), (9.5, -3.4, 39.55), (9.5, 3.5, 39.55), (9.5, 3.5, 37.46), (-6.7, 3.5, 37.46), (-6.7, 3.5, 36.38)],): b.pipe(P, .2, "paint_grey", n=(8, 4, 0), caps=False)
    b.collide_box(*grow(well, .1), 38.5, zd)


# ---------------------------------------------------------------------------------------------- ground floor and terrace
BX, BY0, BY1, GY, GX = 25.73, -9.45, 9.83, 7.10, 12.0              # walls behind the columns; the lobby glass towards the street stands further back
TX, TY, TN, PLAZA = 39.2, 23.93, -33.35, 13.2                     # edges of the terrace; in the middle it runs on level to the pavement of the street
NECK, PLY = 12.58, 29.2                                           # half width of the connector to the front addition; end of the level way in from the street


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
        for x in X: p.box(x - r, x + r, d - .16, d, 0, h, self.mat, skip="BTD", lod=MID)


def base(b):
    w = b.walls([(-BX, BY0), (BX, BY0), (BX, BY1), (GX, BY1), (GX, GY), (-GX, GY), (-GX, BY1), (-BX, BY1)], z1=Z[0], z0=FOOT - .3, mat=BLACK, name="base", shadow=False)
    G = w[4]; leaf = Leaf("g", (), stile=.09, handle="long", hmat="aluminium"); G.zone(9.95, 11, BR)
    G.put(LobbyGlass(26 * p0, 5.8, cols=13, glass="glass_window", mat=BR, depth=.10, doors={3: leaf, 9: leaf}, use="lobby"), G.L / 2, FOOT, floor=FOOT)
    lou = Window(1.9, 1.32, Louver(.12, BR), frame=.05, mat=BR, depth=.06); w[7].put(lou, w[7].u_of(-BX, .1), 8.39); w[1].put(lou, w[1].u_of(BX, -.1), 8.39)
    for f in (-1, 1): x = f * (BX - .22); b.quad((x, -f * 1.15, 8.36), (x, f * 1.15, 8.36), (x, f * 1.15, 9.74), (x, -f * 1.15, 9.74), "shadow_void", lod=FINE)
    # flat ceiling of the arcade behind the ledges, with small round lamps
    xs, ys = [-XF + YG, -BX, -20.7, -GX, -4.14, 4.14, GX, 20.7, BX, XF - YG], [-YF + YG, BY0, -4, 4, GY, BY1, YF - YG]
    for x0, x1 in zip(xs[:-1], xs[1:]):
        for y0, y1 in zip(ys[:-1], ys[1:]):
            if -BX <= x0 and x1 <= BX and BY0 <= y0 and (y1 <= GY or (y1 <= BY1 and abs(x0 + x1) / 2 > GX)): continue
            b.quad((x0, y0, Z[0]), (x0, y1, Z[0]), (x1, y1, Z[0]), (x1, y0, Z[0]), PC, lod=MID)
    b.poly([(x, y, Z[0]) for x, y in ((-XF + YG, -YF + YG), (-XF + YG, YF - YG), (XF - YG, YF - YG), (XF - YG, -YF + YG))], PC, lod=FAR)
    for q, k, H in sides(b):
        for x, W in bays(H):
            if k == 0 and abs(x) < NECK: continue
            with q.at(x, 2.9, Z[0] - .004) as f: t = np.linspace(0, 2 * np.pi, 11)[:-1]; f.poly(np.c_[np.sin(t) * .10, np.cos(t) * .10, 0 * t], "lamp_glow", lod=FINE); f.mark("light", 0, 0, -.05, d=(0, 0, -1), light="spot")
    b.note("Woodruff Library: the walls behind the columns are photographed on the street and north-east sides only; the south-west side repeats them. The lamps in the arcade ceiling are placed by eye.")


def terrace(b):
    """Buff concrete squares with blue-grey stone on the column lines, all on the module p0, laid out from the middle of the tower."""
    P, S = (have("paver_buff", "slate_paving"), (1, 1), 128), ("granite", (.9 / p0, .6 / p0), 118); g = lambda k: k * p0
    X = sorted({round(v * f, 4) for v in (TX, 38.1, g(33), g(32), g(31), PLAZA, NECK, BX, GX, 16.56, *[g(9 * i + 4) for i in range(3)], *[g(9 * i + 5) for i in range(3)]) for f in (-1, 1)}); Y = sorted({round(v, 4) for v in (TN, TN + 1.1, -31.47, -g(24), *[f * g(k) for k in (16, 15, 14, 6, 5) for f in (-1, 1)], BY0, BY1, GY, TY - 1.05, TY, 27.0, PLY)})
    rowb = lambda x, y: (14 * p0 < abs(y) < 16 * p0 and abs(x) < 33 * p0) or (31 * p0 < abs(x) < 33 * p0 and abs(y) < 16 * p0)
    cols = lambda v: any(9 * i + 4 < abs(v) / p0 < 9 * i + 5 for i in range(4)); rows = lambda v: 5 < abs(v) / p0 < 6 or 14 < abs(v) / p0 < 15
    for y0, y1 in zip(Y[:-1], Y[1:]):
        run = None
        for x0, x1 in list(zip(X[:-1], X[1:])) + [(None, None)]:
            kind = None
            if x0 is not None:
                x, y = (x0 + x1) / 2, (y0 + y1) / 2; out = (y > TY and abs(x) > PLAZA) or (y < BY0 and abs(x) < NECK) or (y < -31.47 and abs(x) < 16.56) or (abs(x) < BX and BY0 < y < GY) or (GX < abs(x) < BX and GY < y < BY1)
                edge = (abs(x) > 38.1 and y < TY) or (TY - 1.05 < y < TY and abs(x) > PLAZA) or (y < TN + 1.1); kind = None if out else S if edge or rowb(x, y) or (abs(y) > 16 * p0 and cols(x)) or (abs(x) > 33 * p0 and rows(y)) else P
            if run and (kind is not run[0]):
                m, (su, sv), t = run[0]; q = np.array([(run[1], y0), (x0 if x0 is not None else X[-1], y0), (x0 if x0 is not None else X[-1], y1), (run[1], y1)]); b.poly(np.c_[q, np.full(4, FOOT)], m, uv=q * [su, sv], tint=t, lod=FINE); run = None
            if kind and not run: run = (kind, x0)
    ring = [(-NECK, -31.4), (-NECK, BY0), (NECK, BY0), (NECK, -31.4), (16.5, -31.4), (16.5, TN), (TX, TN), (TX, TY), (PLAZA, TY), (PLAZA, PLY), (-PLAZA, PLY), (-PLAZA, TY), (-TX, TY), (-TX, TN), (-16.5, TN), (-16.5, -31.4)]
    b.poly([(x, y, FOOT - .01) for x, y in ring], P[0], lod=COARSE); b.collide(np.c_[ring, np.full(len(ring), FOOT)], earcut2([np.array(ring)]))
    # retaining walls: smooth concrete towards the streets, granite rubble above the ravine
    cm = "concrete_smooth"; runs = [(ring[i], ring[i + 1], m) for i, m in ((5, "edge"), (6, "edge"), (7, cm), (8, cm), (9, cm), (10, cm), (11, cm), (13, cm))] + [(ring[12], (-TX, -4.72), cm), ((-TX, -11.28), ring[13], cm)]
    for a, e, m in runs:
        if m == "edge":                                                                     # deep edge of the slab, the wall below it stands back
            z = FOOT - EDGE; b.quad((*a, z), (*e, z), (*e, FOOT), (*a, FOOT), cm); u = np.subtract(e, a) / np.hypot(*np.subtract(e, a)); d = np.array([-u[1], u[0]]) * BACK; b.quad((*a, z), (*(a + d), z), (*(e + d), z), (*e, z), cm); b.collide([(*a, z), (*e, z), (*e, FOOT), (*a, FOOT)], [[0, 1, 2], [0, 2, 3]]); continue
        a, e = np.array(a, float), np.array(e, float); n = max(1, int(np.linalg.norm(e - a) / 6)); t = np.linspace(0, 1, n + 1); Q = a + (e - a) * t[:, None]; low = lambda t0: min(b.ground(*(a + (e - a) * np.clip(t0 + d, 0, 1))) for d in np.linspace(-.6, .6, 9) / n) - .5; zs = [low(v) for v in t]; top = FOOT
        b.poly(np.r_[np.c_[Q, np.minimum(zs, FOOT - .3)], np.c_[Q, np.full(n + 1, top)][::-1]], m)
        b.collide([(*a, min(zs)), (*e, min(zs)), (*e, FOOT), (*a, FOOT)], [[0, 1, 2], [0, 2, 3]])
    z = b.ground(TX + .3, TY - .3) - .6; b.quad((TX - BACK, TY - .003, z), (TX, TY - .003, z), (TX, TY - .003, FOOT - EDGE), (TX - BACK, TY - .003, FOOT - EDGE), cm)
    for q in ([(16.5, TN), (TX, TN), (TX, TY), (PLAZA, TY)], [(-PLAZA, TY), (-TX, TY), (-TX, -4.72)], [(-TX, -11.28), (-TX, TN), (-16.5, TN)]): rim(b, q)
    lower(b); railings(b); stairs(b)


EDGE, BACK, YARD = 1.9, .45, -1.72                                 # depth of the slab's edge above the ravine, how far the wall below it stands back, service yard at its foot


def lower(b):
    """Storey below the terrace on the side of the ravine: rough granite, and the service entrance where the paved yard reaches the wall."""
    w = b.walls([(16.9, TN + BACK), (TX - BACK, TN + BACK), (TX - BACK, TY)], z1=FOOT - EDGE, z0=min(b.ground(x, y) for x, y in ((16.9, TN), (TX, TN), (TX, -10), (TX, 0), (TX, 10), (TX, TY))) - .6, mat="granite_ashlar", closed=False, name="lower", shadow=False); f = w[1]; u = lambda y: f.u_of(TX - BACK, y); leaf = Leaf("p", (), hardware=True)
    f.put(Panel(3.2, 2.5, have("siding_grey", "metal_panel_light"), depth=.22, reveal="concrete_smooth", lintel=dict(h=.11, ext=.2, out=.02, mat="concrete_smooth")), u(-1.6), YARD)
    f.put(Door(1.83, 2.15, leaves=2, leaf=leaf, mat="paint_grey", depth=.18, reveal="concrete_smooth"), u(1.75), YARD); f.put(Window(1.6, .9, Louver(.12, BR), frame=.05, mat=BR, depth=.12), u(-5.0), YARD + 1.3)
    r = [(TX - .75, -4.2, YARD), (TX + 1.4, -4.2, YARD - .02), (TX + 1.4, 3.4, YARD - .02), (TX - .75, 3.4, YARD)]; b.poly(r, "concrete_smooth", lod=MID); b.collide(r, [[0, 1, 2], [0, 2, 3]]); b.paving.append(np.round(b.campus(np.array(r)[:, :2]), 2).tolist())
    for A, E in zip(r[:-1], r[1:]): b.quad((*A[:2], A[2] - .5), (*E[:2], E[2] - .5), E, A, "concrete_smooth", lod=FINE)
    with b.lod(FINE):
        for y in (-3.6, .35):
            with b.at(TX + .55, y, YARD - .01) as p: p.bollard()
    b.foot_ok(12, "service doors: the ground before them is the asphalt of the yard, the orthophoto of 2025 shows a truck parked along this wall", x=38.75, y=1.75, r=5)
    b.note("Woodruff Library: the lower storey above the ravine is known from one photograph of 1970 (deep concrete edge, rough granite set back). The service doors at the asphalt yard on the south-west side are a guess: the map shows the yard up to the wall there.")


def arc(cx, cy, r, a0, a1, n=4): t = np.radians(np.linspace(a0, a1, n + 1)); return [(cx + r * np.cos(v), cy + r * np.sin(v)) for v in t]


def fence(b, path, step=1.85, bar=.135):
    """Black railing: a broad top rail over close upright bars (three-sided with round shading, it is a long railing)."""
    q = np.array(path, float); S = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; at = lambda t: np.c_[np.interp(t, S, q[:, 0]), np.interp(t, S, q[:, 1])]; m = "paint_black"; z = lambda v, h: np.c_[v, np.full(len(v), FOOT + h)]
    def prisms(v, r, n, z0, z1):                                                            # upright bars, one ring of corners at each end
        a = np.arange(n) * 2 * np.pi / n + np.pi / n; d = np.c_[np.cos(a), np.sin(a), 0 * a]; k = len(v); V = np.repeat(np.c_[v, np.zeros(k)], n, 0) + np.tile(d * r, (k, 1)); N = np.tile(d, (k, 1)); i = np.arange(k)[:, None] * n + np.arange(n); j = np.roll(i, -1, 1); o = k * n
        T = np.c_[np.tile(np.arange(n) * .02, k), np.zeros(k * n)]; b.emit(np.r_[V + [0, 0, FOOT + z0], V + [0, 0, FOOT + z1]], np.r_[np.c_[i.ravel(), j.ravel(), j.ravel() + o], np.c_[i.ravel(), j.ravel() + o, i.ravel() + o]], np.r_[N, N], np.r_[T, T + [0, z1 - z0]], m, lod=FINE)
    fr = dict(tol=(0, 0, 0), min_out=(0, 0, 0), caps=False, lod=FINE); b.sweep(z(q, 1.055), Profile(.034, -.025).to(.034, .025).to(-.034, .025).to(-.034, -.025).to(.034, -.025), m, **fr); b.sweep(z(q, .10), Profile(.015, -.011).to(.015, .011).to(-.015, .011).to(-.015, -.011).to(.015, -.011), m, **fr)
    n = max(1, round(S[-1] / step)); prisms(at(np.linspace(0, S[-1], n + 1)), .028, 4, 0, 1.03); prisms(at(np.arange(bar / 2, S[-1], bar)), .010, 3, .11, 1.03)
    k = max(1, int(round(S[-1] / 2.4))); g = at(np.linspace(0, S[-1], k + 1)); [b.collide([(*A, FOOT), (*E, FOOT), (*E, FOOT + 1.1), (*A, FOOT + 1.1)], [[0, 1, 2], [0, 2, 3], [2, 1, 0], [3, 2, 0]]) for A, E in zip(g[:-1], g[1:])]
    k = max(1, int(round(S[-1] / 3.2))); g = at(np.linspace(0, S[-1], k + 1)); d = unit(np.gradient(g, axis=0)); i = np.arange(k)[:, None] * 2; Q = np.array([[0, 2, 3], [0, 3, 1]]); t = np.linspace(0, S[-1], k + 1)      # farther away the rail alone, one strip for each side
    for f in (1, -1): V = np.stack([np.c_[g, np.full(k + 1, FOOT + .98)], np.c_[g, np.full(k + 1, FOOT + 1.08)]], 1).reshape(-1, 3); N = np.repeat(np.c_[d[:, 1], -d[:, 0], 0 * d[:, 0]] * f, 2, 0); I = (i[:, None] + Q[None]).reshape(-1, 3); b.emit(V, I if f > 0 else I[:, ::-1], N, np.c_[np.repeat(t, 2), np.tile([0, .1], k + 1)], m, lod=(1,))


def railings(b):
    """The railing stands back from the edge and swings out in a bay between every two column lines; short straight pieces cross the stone bands."""
    r, h = 1.6, 3.45; yo = TY - 1.40; xo = TX - 1.40
    bay = lambda m, f: [f(*q) for q in [(m + h, yo - r - .6)] + arc(m + h - r, yo - r, r, 0, 90) + arc(m - h + r, yo - r, r, 90, 180) + [(m - h, yo - r - .6)]]
    link = lambda m, f: [f(m + .72, yo - 1.4), f(m - .72, yo - 1.4)]
    for f in (1, -1):
        near = lambda x, y, f=f: (f * x, y)
        for m in (2 * B, 3 * B): fence(b, bay(m, near)); fence(b, link(m + B / 2, near))
        fence(b, [(f * PLAZA, PLY - .2), (f * PLAZA, yo - r - .6)])                              # beside the level way in from the street
        c0 = arc(xo - 6.6, yo - 6.6, 6.6, 0, 90, 8)                                         # big round corner
        fence(b, [(f * x, y) for x, y in [(xo - r - .2, 14.05)] + arc(xo - r, 14.05 + r, r, -90, 0, 5) + c0 + arc(3.5 * B + .72 + r, yo - r, r, 90, 180) + [(3.5 * B + .72, yo - r - .6)]])
    side = lambda x, y: (-(y + xo - yo), x)
    for m in (9.2,): fence(b, bay(m, side))
    fence(b, bay(0, side)); fence(b, link(5.0625, side))
    side = lambda x, y: (y + xo - yo, x)                                                    # the other end: three bays, then straight on above the ravine (their shadows in October 2025)
    for m in (-9.2, 0, 9.2): fence(b, bay(m, side))
    for m in (-5.0625, 5.0625): fence(b, link(m, side))
    fence(b, [(xo, -14.6), (xo, TN + 1.6)])
    fence(b, [(xo, TN + 1.6), (16.9, TN + 1.6)]); fence(b, [(-16.9, TN + 1.6), (-xo, TN + 1.6), (-xo, -11.4)])                      # sides toward the front addition: guessed
    b.note("Woodruff Library: the railing bays are measured at the east corner; the south-west half of the terrace repeats them, those at its end and the straight piece above the ravine are drawn after the shadows they throw in the aerial of October 2025. The railing on the sides toward the front addition is a guess (the lidar shows no parapet there), the two closed lower storeys there are known only from the air.")


def rim(b, path, w=1.15, h=.18, flat=.55, mat="concrete_white", tint=165):
    """Broad pale edge of the terrace: rises 0.18 m toward the outside and ends level (lidar 2018 on all four sides, white band in both aerials). path: outer edge, the terrace on its left."""
    q = np.array(path, float); t = np.diff(q, axis=0); t /= np.hypot(*t.T)[:, None]; N = np.c_[-t[:, 1], t[:, 0]]
    def off(d): return [q[0] + N[0] * d] + [q[i] + (N[i - 1] + N[i]) / (1 + N[i - 1] @ N[i]) * d for i in range(1, len(q) - 1)] + [q[-1] + N[-1] * d]
    A, B_, C_ = off(0), off(flat), off(w); z0, z1 = FOOT + .004, FOOT + h
    for i in range(len(q) - 1):
        b.quad((*A[i], z1), (*A[i + 1], z1), (*B_[i + 1], z1), (*B_[i], z1), mat, tint=tint, lod=FINE); b.quad((*B_[i], z1), (*B_[i + 1], z1), (*C_[i + 1], z0), (*C_[i], z0), mat, tint=tint - 8, lod=FINE)
        b.quad((*A[i], z1), (*A[i + 1], z1), (*C_[i + 1], z0), (*C_[i], z0), mat, tint=tint - 4, lod=COARSE); b.quad((*A[i], FOOT), (*A[i + 1], FOOT), (*A[i + 1], z1), (*A[i], z1), mat, tint=tint - 30)
    for k, r in ((0, 1), (-1, -1)): b.poly([(*v, z) for v, z in ((A[k], FOOT), (A[k], z1), (B_[k], z1), (C_[k], z0))][::r], mat, lod=FINE, tint=tint - 30)


def stairs(b):
    """Broad flight from the north end of the terrace down to the walk on Asbury Circle."""
    y0, y1, n = -11.0, -5.0, 17
    with b.at(-TX, (y0 + y1) / 2, FOOT, rot=-90) as q:
        q.steps(y1 - y0, n, rise=(FOOT - 1.45) / n, run=.31, mat="step_concrete", below=.7); L = n * .31; dz = FOOT - 1.45
        for s_ in (-1, 1):
            x = s_ * 3.15; q.slab([(-L - .5, -dz - .8), (.1, -dz - .8), (.1, .42), (-L - .5, .42)] if s_ < 0 else [(-L - .3, -dz - .8), (.1, -dz - .8), (.1, .1), (-.3, .1), (-L - .3, -dz + .1)], x - .17, x + .17, "concrete_smooth"); q.collide_box(x - .17, x + .17, -L - .3, 0, -dz - .5, .42)
        for x in (-2.9, 0, 2.9): railing(q, [(x, 0, 0), (x, -L + .31, -dz)], h=.92, end=.3, mat="paint_black", post=1.8)


# ---------------------------------------------------------------------------------------------- front addition of 1997
ST, JT, LAV, BZ, GL, GU, VEIN = have("cast_stone", "concrete_white"), have("paint_grey", "sign_dark"), "marble_pink", have("bronze_brown", "bronze_dark"), "glass_curtain", have("paint_charcoal", "sign_dark"), have("marble_streaked", "marble_slab")
CY, CA, RL, D0, W0, UP, PIT = -51.53, 5.38, 28.36, 20.06, 16.56, -.278, 1.8207   # middle; its arcs have their centre CA beyond it and the radius RL; pavilion fronts D0, notch faces W0 from the middle; upper wall; coffers
BASE, PAVE, GLZ, WALLMAT = -.36, -.96, -.24, "stucco_taupe"                                # top of the marble base, paving, glass behind the wall
G0, G1, GM = 11.36, 22.74, 17.05                                  # the tall glass bays: edges and middle in degrees


class Run:
    """A stretch of outer wall seen from outside, left to right. kind 'a': the arc of a side (u in degrees from its axis), 'p': a pavilion front (u = x), 'n': the face of a corner notch (u = distance
    from the middle, negative on the right), 'l': a straight wall from u0 to u1 in its own frame. e is always the distance in front of the lower wall; ends() are the mitres."""
    def __init__(self, kind, s=0, u0=0., u1=0., step=1): self.kind, self.s, self.u0, self.u1, self.step = kind, s, u0, u1, step

    def ends(self, e):
        if self.kind == "l": return self.u0, self.u1
        k = D0 + e + CA; x = np.sqrt((RL + e) ** 2 - k * k); t = np.degrees(np.arctan2(x, k)); a, d = W0 + e, D0 + e
        return {"a": (-t, t), "p": (-a, -x) if self.s < 0 else (x, a), "n": (a, d) if self.s < 0 else (-d, -a)}[self.kind]

    def cuts(self, u0, u1, lv): return [u0, *([v for v in np.arange(*((-14, 15, self.step), (-12, 15, 4), (-7, 8, 7))[lv]) * PIT if u0 + .02 < v < u1 - .02] if self.kind == "a" else []), u1]

    def pt(self, u, e, lv=0):
        lo, hi = self.ends(e); u = min(max(u, lo), hi)
        if self.kind != "a": return {"p": (u, -(D0 + e)), "n": (self.s * (W0 + e), -abs(u)), "l": (u, -e)}[self.kind]
        g = self.cuts(lo, hi, lv); k = min(max(int(np.searchsorted(g, u, "right")) - 1, 0), len(g) - 2); t = (u - g[k]) / (g[k + 1] - g[k]); a = np.radians(g[k:k + 2]); q = np.c_[np.sin(a), -np.cos(a)] * (RL + e) + [0, CA]
        return tuple(q[0] + (q[1] - q[0]) * t)

    def nrm(self, u): return (np.sin(np.radians(u)), -np.cos(np.radians(u))) if self.kind == "a" else (self.s, 0) if self.kind == "n" else (0, -1)
    def run(self, u): return np.radians(u) * RL if self.kind == "a" else u


def deg(m): return np.degrees(m / 28.2)


def skin(q, r, prof, mat, u0=-99, u1=99, lod=ALL, smooth=False, uvk=1., shift=(0, 0), **k):
    """Surface along a run of wall: prof = points (e, z) from its foot up; a soffit runs outward, a ledge inward."""
    prof = np.asarray(prof, float); d = np.diff(prof, axis=0); n = unit(np.c_[d[:, 1], -d[:, 0]]); s = prof[0, 1] + np.r_[0, np.cumsum(np.hypot(*d.T))]; a = unit(np.r_[n[:1], n[:-1] + n[1:], n[-1:]]) if smooth else None; lo, hi = r.ends(prof[0, 0])
    if min(u1, hi) - max(u0, lo) < 1e-4: return
    for lv in lod:
        U = r.cuts(max(u0, lo), min(u1, hi), lv); m = len(U); N = np.array([r.nrm(u) for u in U]); L = np.array([r.run(u) for u in U]); U = [-99 if u0 <= lo else U[0], *U[1:-1], 99 if u1 >= hi else U[-1]]; i = np.arange(m - 1)
        G = np.array([[(*r.pt(u, e, lv), z) for u in U] for e, z in prof]); I = np.r_[np.c_[i, i + 1, i + 1 + m], np.c_[i, i + 1 + m, i + m]]
        for j in range(len(n)):
            nn = [np.c_[N * v[0], np.full(m, v[1])] for v in ((a[j], a[j + 1]) if smooth else (n[j], n[j]))]
            q.emit(np.r_[G[j], G[j + 1]], I, np.r_[nn[0], nn[1]], np.r_[np.c_[L, np.full(m, s[j])], np.c_[L, np.full(m, s[j + 1])]] * uvk + shift, mat, lod=(lv,), **k)


def cheek(q, r, u, z0, z1, e0, e1, face, mat, lod=ALL, **k):
    """Upright face across the wall between two offsets; face 1 looks to the right, -1 to the left."""
    for lv in lod: A, E = [r.pt(u, e, lv) for e in ((max(e0, e1), min(e0, e1)) if face > 0 else (min(e0, e1), max(e0, e1)))]; q.quad((*A, z0), (*E, z0), (*E, z1), (*A, z1), mat, lod=(lv,), **k)


def relief(q, r, us, zs, cell, lod):
    """A wall cut into fields: cell(u, z) = (material, offset); material None is an opening whose sides reach back to that offset, "" a face that is drawn elsewhere. All steps between fields are drawn."""
    lo, hi = r.ends(0); U = [-99, *[u for u in sorted(us) if lo < u < hi], 99]; mid = [(max(a, lo) + min(e, hi)) / 2 for a, e in zip(U[:-1], U[1:])]; g = [[cell(u, (a + e) / 2) for u in mid] for a, e in zip(zs[:-1], zs[1:])]; name = lambda a: a[0] or (LAV if a[0] == "" else ST)
    for j, row in enumerate(g):
        i = 0
        for k in range(len(row)):
            if k + 1 < len(row) and row[k + 1] == row[i]: continue
            if row[i][0]: skin(q, r, [(row[i][1], zs[j]), (row[i][1], zs[j + 1])], row[i][0], U[i], U[k + 1], lod)
            if k + 1 < len(row) and row[k][1] != row[k + 1][1]: a, e = row[k], row[k + 1]; f = a[1] > e[1]; cheek(q, r, U[k + 1], zs[j], zs[j + 1], a[1], e[1], 1 if f else -1, name(a if f else e), lod)
            i = k + 1
    for j in range(len(g) - 1):
        row = list(zip(g[j], g[j + 1])); i = 0
        for k in range(len(row)):
            if k + 1 < len(row) and row[k + 1] == row[i]: continue
            a, e = row[i]; i0, i = i, k + 1
            if a[1] != e[1]: skin(q, r, [(a[1], zs[j + 1]), (e[1], zs[j + 1])], name(a if a[1] > e[1] else e), U[i0], U[k + 1], lod)


UNDER = [("marble_blush", 18, 18, .37, 1.6, 0), ("marble_veined", 34, 30, .46, 1.75, .9733), ("marble_etowah", 243, 12, .11, 1.9, .98)]       # under the bridge: kind, tint +-, share, size of the pieces that the material itself cuts
MARBLE = [("marble_cloud", 235, 20, .30, 1.75, .9733), ("marble_veined", 170, 40, .16, 1.75, .9733), ("marble_pale_rose", 180, 60, .34, 1.6, 0), ("marble_blush", 165, 50, .20, 1.6, 0)]      # courses of the walls: pale grey with veins, a third of it pink
FOOTING = [(*m[:3], p, *m[4:]) for m, p in zip(MARBLE, (.10, .10, .50, .30))]                  # the marble base is pinker
PINK = [("marble_blush", 150, 50, .38, 1.6, 0), ("marble_rose", 140, 40, .16, 1.6, 0), ("marble_pale_rose", 170, 60, .18, 1.6, 0), ("marble_etowah", 235, 20, .14, 1.9, .98), ("marble_cloud", 235, 20, .14, 1.75, .9733)]           # courses of the bridge: salmon and grey


def slabs(q, r, u0, u1, z0, z1, e=0., seed=0, lod=FINE, w=None, kinds=MARBLE):
    """Course of Georgia marble: pale grey and pink streaked pieces, each cut from a place of its own; on the arcs 0.67 m long, elsewhere about a metre (w)."""
    f = deg(1.) if r.kind == "a" else 1.; w = w or ((.62, .72) if r.kind == "a" else (.68, 1.10)); lo, hi = r.ends(e); lo, hi = max(u0, lo), min(u1, hi); g = np.random.default_rng([seed, int(abs(lo) * 97) % 9973, int(z0 * 50) % 997 + 7]); a, k, last = lo, 0, (0, 0)
    while a < hi - .02 * f:
        L = g.uniform(*w) * f; e1 = hi if a + 1.4 * L > hi else a + L; k = int(g.choice(len(kinds), p=[m[3] for m in kinds])); k = (k + 2) % len(kinds) if k == last[0] == last[1] else k; last = (k, last[0]); m, t, d, _, cu, cv = kinds[k]; p, n = r.run(a), r.run(e1) - r.run(a); i, j = g.integers(1, 30), 2 * g.integers(1, 20)
        skin(q, r, [(e, z0), (e, z1)], m, u0 if a == lo else a, u1 if e1 == hi else e1, lod, tint=int(t + g.integers(-d, d + 1)), seed=int(g.integers(256)), uv_done=True, shift=(i * cu + g.uniform(.02, max(cu - n - .02, .03)) - p, j * cv + (g.uniform(.02, max(cv - z1 + z0 - .02, .03)) if cv else 0) - z0)); a = e1


def course(q, r, z0, z1, e=0., u0=-99, u1=99, kinds=MARBLE): slabs(q, r, u0, u1, z0, z1, e, 5, (1,), (2.6, 4.2), kinds)


def lines(q, r, z, spans, e=0.):
    """Horizontal joint of the stone."""
    for u0, u1 in spans: skin(q, r, [(e + .007, z - .006), (e + .007, z + .006)], JT, u0, u1, FINE)


def glazing(q, r, c0, lights, bars, rows, rails, e, z0, z1, mat=BZ, floors=None, flat=False):
    """Glass with its frame along the wall: lights and bars = (from, to[, proud]) in metres from the place c0 of the run, rows of glass and rails between them = heights. flat: frames without sides."""
    f = deg if r.kind == "a" else (lambda v: v); at = lambda m: q.at(*r.pt(m, e), 0, rot=m if r.kind == "a" else 90 * r.s if r.kind == "n" else 0, uv=(r.run(m), 0))
    for u0, u1 in lights:
        w = (u1 - u0) / 2
        with at(c0 + f((u0 + u1) / 2)) as p:
            for z in rows:
                with p.at(floor=max([v for v in (floors or (z0,)) if v <= z[0] + .3], default=z0)): p.panes((-w - .01, w + .01), z, 0, GL)
            for z in rails: p.box(-w - .01, w + .01, -.03 if flat else -.055, 0, z[0], z[1], mat, skip="BLRTD" if flat else "BLR" + "T" * (z[0] > .9) + "D" * (z[1] < .5), lod=FINE)
    for u0, u1, d in bars:
        w = (u1 - u0) / 2
        with at(c0 + f((u0 + u1) / 2)) as p: p.box(-w, w, -d, .01, z0, z1, mat, skip="BT" if d > .1 and z0 > .5 else "BTD", lod=FINE)


LIGHTS = [(-2.72, -1.588), (-1.522, -.427), (-.1475, .1475), (.427, 1.522), (1.588, 2.72)]          # a glass bay from its middle: lights, posts and mullions
BARS = [(-2.83, -2.72, .06), (-1.588, -1.522, .06), (-.427, -.1475, .15), (.1475, .427, .15), (1.522, 1.588, .06), (2.72, 2.83, .06)]


def bay(q, r, c0, z0, room, door=False, flat=False):
    """Tall glass bay over two floors; with a door it holds the entrance in its lower part."""
    lo = 3.31 if door else z0; rows = [(z0 + .06, 3.32)] * (not door) + [(3.40, 3.84), (3.92, 6.15), (6.23, 6.695), (6.775, 8.43)]; rails = [(z0, z0 + .06)] * (not door) + [(3.31, 3.41), (3.84, 3.92), (6.15, 6.23), (6.695, 6.775), (8.43, 8.51)]; a, e = c0 + deg(-2.83), c0 + deg(2.83); zc = PAVE if door else z0
    with q.at(use="library", room=room, uv=(0, 0)) as p:
        glazing(p, r, c0, LIGHTS, BARS, rows, rails, GLZ, lo, 8.51, floors=(PAVE, 3.95), flat=flat); skin(p, r, [(GLZ, zc), (GLZ, 8.51)], GL, a, e, (1,)); skin(p, r, [(GLZ, -2.5), (GLZ, 8.51)], GL, a, e, FAR)
        for u in (-.29, .29): skin(p, r, [(GLZ + .12, zc), (GLZ + .12, 8.51)], BZ, c0 + deg(u - .14), c0 + deg(u + .14), (1,))
        for z in (3.36, 3.88, 6.19, 6.73): skin(p, r, [(GLZ + .02, z - .05), (GLZ + .02, z + .05)], BZ, a, e, (1,))


def ribbon(q, r, k, flat=False):
    """Windows of the upper storey, three groups on each arc."""
    e = UP - .30; z0, z1 = 10.35, 12.35; row, rail = [(z0 + .06, z1 - .05)], [(z0, z0 + .06), (z1 - .05, z1)]; m = lambda d: np.radians(d) * 28.2
    for s_ in (-1, 0, 1):
        if s_: c0 = 17.25 * s_; f = lambda a, d: tuple(sorted((m(a * s_ - c0), m(d * s_ - c0)))); L = [f(*v) for v in ((16.39, 14.34), (14.09, 12.04), (11.79, 9.74), (18.11, 20.16), (20.41, 22.42))] + [(m(-.27), m(.27))]; V = [(*f(*v), .06) for v in ((14.34, 14.09), (12.04, 11.79), (9.74, 9.60), (20.16, 20.41), (22.42, 22.54))] + [(m(-.86), m(-.27), .13), (m(.27), m(.86), .13)]
        else: c0 = 0; h = [(.48, 1.44), (1.588, 2.60), (2.742, 3.70)]; L = [(-.14, .14)] + h + [(-v, -u) for u, v in h]; V = [t for u, v, d in ((.14, .48, .13), (1.44, 1.588, .06), (2.60, 2.742, .06), (3.70, 3.89, .06)) for t in ((u, v, d), (-v, -u, d))]
        with q.at(use="office", room=37 * k + 11 + 5 * s_, uv=(0, 0)) as p: glazing(p, r, c0, L, V, row, rail, e, z0, z1, floors=(9.45,), flat=flat); g = sorted((9.64 * s_, 22.5 * s_)) if s_ else (-7.86, 7.86); skin(p, r, [(e, z0), (e, z1)], GL, *g, (1,)); skin(p, r, [(GLZ, z0), (GLZ, 12.614)], GL, *g, FAR); skin(p, r, [(e + .1, z0), (e + .1, z1)], BZ, c0 - .8, c0 + .8, (1,))


def side(b, k):
    """One of the four equal sides. k: 0 towards the Quad with the two entrances, 1 south-west above the ravine, 2 towards the tower (its arc stands on the connector), 3 north-east."""
    A = Run("a", step=1 if k == 0 else 2); ends = [Run("n", -1), Run("p", -1), Run("p", 1), Run("n", 1)]; front, rear, grade = k == 0, k == 2, (2, 0, 0, 1)[k]; foot, zb = (-2.7, -7.8, 2.9, -3.4)[k], PAVE - .7; deep = k in (1, 3); bays = lambda a: G0 < a < G1; door = lambda a: front and abs(a - GM) < 2.34; ends_ = lambda z: z > 9.914 or 8.31 < z < 8.945
    def low(z): return ("", .02) if z > zb or not deep else (ST, .02)
    def arc(u, z, lv=0):
        a = abs(u)
        if z > 10.35: return (None, UP - .32) if z < 12.35 and (a < 7.86 or 9.64 < a < 22.5) else (ST, UP)
        if bays(a) and ((-.70 < z < 8.51 or door(a) and PAVE - .02 < z < 0) if lv == 0 else z < 8.31 and (front or z > BASE)): return None, GLZ - .02
        if k == 1 and bays(u) and -4.55 < z < -2.1 and lv == 0: return None, GLZ - .02
        if front and a < 5.7 and (-.72 if lv == 0 else -9) < z < 3.9: return None, GLZ - .02
        if front and lv == 0 and 5.15 < a < 5.79 and 5.9 < z < 8.5: return None, -.12
        if z < BASE: return low(z)
        return ("", 0) if ends_(z) else (ST, -.10 if lv == 0 and z < 8.31 and (8.13 < a < 9.02 or a > 25.42) else 0)
    glazed = lambda u, r: k == 3 and r.s > 0 and 14.32 < abs(u) < 14.76                      # only this pavilion has glass in its slots
    def flat(u, z, lv=0, r=None):
        if lv == 0 and glazed(u, r) and (BASE < z < 8.31 or 10.35 < z < 12.35): return None, (UP if z > 9 else 0) - .30
        return (ST, UP) if z > 10.35 else low(z) if z < BASE else ("", 0) if ends_(z) else (ST, -.10 if lv == 0 and z < 8.31 and 14.32 < abs(u) < 14.76 else 0)
    def notch(u, z):
        if z > 10.35: return ST, UP - (.10 if z < 12.35 and 18.43 < abs(u) < 18.86 else 0)
        if abs(u) < 18.43: return ST, -.10
        if abs(u) < 18.86 and z < 8.31: return ST, -.42 if z < 1.32 else -.13
        return low(z) if z < BASE else ("", 0) if ends_(z) else (ST, 0)
    both = lambda *v: [f * x for x in v for f in (-1, 1)]; both_ = lambda *v: [w for u, e in v for w in ((u, e), (-e, -u))]; up = [8.31, 8.945, 9.914, 10.35, 12.35, 12.614]
    with b.at(0, CY, rot=90 * k) as q:
        zs = sorted([foot] + [zb] * deep + [-4.55, -2.1] * (k == 1) + ([PAVE - .02, -.72] if front else []) + [-.70, BASE] + [3.9, 5.9, 8.5] * front + [8.51] + up)
        if rear: relief(q, A, both(7.86, 9.64, 22.5), [9.35] + up[2:], arc, FINE); relief(q, A, both(7.86, 9.64, 22.5), [9.35] + up[2:], lambda u, z: arc(u, z, 1), (1,)); relief(q, A, [], [9.35, 12.614], lambda u, z: (ST, 0), FAR)
        else:
            relief(q, A, both(7.86, 8.13, 9.02, 9.64, G0, G1, 22.5, 25.42, *((5.15, 5.7, 5.79, GM - 2.34, GM + 2.34) if front else ())), zs, arc, FINE)
            relief(q, A, both(7.86, 9.64, G0, G1, 22.5, *((5.7,) if front else ())), [foot] + [zb] * deep + [BASE] + [3.9] * front + up, lambda u, z: arc(u, z, 1), (1,))
            relief(q, A, both(7.86, 9.64, G0, G1), [foot, 8.51, 10.35, 12.614], lambda u, z: (None, GLZ - .02) if (z > 10.35 and (abs(u) < 7.86 or 9.64 < abs(u) < G1)) or bays(abs(u)) and z < 8.51 else (ST, 0), FAR)
        for r in ends:
            zz = sorted([z for z in ([zb] * deep + [BASE]) if z > foot] + [foot] + [1.32] * (r.kind == "n" and foot < 1) + up)
            relief(q, r, both(14.32, 14.76) if r.kind == "p" else both(18.43, 18.86), zz, (lambda u, z, r=r: flat(u, z, 0, r)) if r.kind == "p" else notch, FINE); relief(q, r, [], zz if r.kind == "p" else [foot, 10.35, 12.614], (lambda u, z: flat(u, z, 1)) if r.kind == "p" else lambda u, z: (ST, 0 if z < 10.35 else UP), (1,)); relief(q, r, [], [foot, 12.614], lambda u, z: (ST, 0), FAR)
        if k == 3: [glazing(q, ends[2], 14.54, [(-.18, .18)], [(-.22, -.18, .04), (.18, .22, .04)], [(z0 + .04, z1 - .04)], [(z0, z0 + .04), (z1 - .04, z1)], e, z0, z1, floors=(PAVE,)) for z0, z1, e in ((BASE, 8.31, -.28), (10.35, 12.35, UP - .28))]
        with q.at(W0 + .085, -W0 - .085) as p:                                               # down pipe in the corner of the notch
            g = UP + 1.36; p.pipe([(g, -g, 13.08), (g, -g, 12.80), (UP, -UP, 12.30), (0, 0, 11.95), (0, 0, min(foot, -1.6))], .062, GU, n=(8, 3, 0), caps=False)
            for z in (11.2, 5.2) if grade else (): p.box(-.09, .075, -.075, .09, z, z + .05, GU, skip="BL", bevel=0, lod=FINE)
        if not rear: [cheek(q, A, 99 * f, BASE, 8.31, -.10, 0, -f, ST, FINE) for f in (-1, 1)]
        # marble courses
        z0 = zb if deep else foot
        for j, r in enumerate([A] + ends):
            span = {("n", -1): (18.43, 99), ("n", 1): (-99, -18.43)}.get((r.kind, r.s), (-99, 99)); n = 10 * k + j; put = slabs if grade else (lambda *a, **k: slabs(*a, **k, w=(1.5, 2.6))); put(q, r, *span, 9.914, 10.35, seed=n)
            if r.kind != "n": course(q, r, 9.914, 10.35)
            if r.kind == "a" and rear: continue
            for a, e in [(-99, -G1), (-G0, G0), (G1, 99)] if r.kind == "a" else [span]: put(q, r, a, e, 8.31, 8.945, seed=n)
            if r.kind == "a": [put(q, r, *sorted((G0 * f, G1 * f)), 8.51, 8.945, seed=n) for f in (-1, 1)]
            if r.kind != "n": course(q, r, 8.31, 8.945)
            if rear: continue
            for a, e in ([(-99, -G1), (-G0, -5.7), (5.7, G0), (G1, 99)] if front else [(-99, -G1), (-G0, G0), (G1, 99)]) if r.kind == "a" else [span]: put(q, r, a, e, z0, BASE, .02, seed=n, kinds=FOOTING)
            for a, e in (both_((G0, GM - 2.34), (GM + 2.34, G1)) + [(-5.7, 5.7)] if front else both_((G0, G1))) if r.kind == "a" else []: put(q, r, a, e, z0, -.72 if a == -5.7 else -.70, .02, seed=n, kinds=FOOTING)
            if r.kind != "n": [course(q, r, z0, BASE, .02, a, e) for a, e in ([(-99, -G1), (-G0, -5.7), (5.7, G0), (G1, 99)] if r.kind == "a" and front else [(-99, 99)])]
        # joints
        for z in (2.19, 5.24):
            if not rear: lines(q, A, z, [(-25.42, -G1), (-G0, -9.02), (9.02, G0), (G1, 25.42)] + ([(-8.13, -5.7), (5.7, 8.13)] if front else [(-8.13, 8.13)])); lines(q, A, z, [(-99, -25.42), (-9.02, -8.13), (8.13, 9.02), (25.42, 99)], -.10)
            for r in ends:
                if z < foot: continue
                if r.kind == "p": lines(q, r, z, [(-99, -14.76), (-14.32, 14.32), (14.76, 99)]); lines(q, r, z, [(-14.76, -14.32), (14.32, 14.76)], -.10)
                else: lines(q, r, z, [(18.86, 99), (-99, -18.86)]); lines(q, r, z, [(-99, 18.43)] if r.s < 0 else [(-18.43, 99)], -.10)
        for r, U, w in ((A, (-17.09, -8.6, 8.6, 17.09), .012), (ends[1], (-14.52,), .006), (ends[2], (14.52,), .006)): [skin(q, r, [(.004, 8.945), (.004, 9.914)], JT, u - w, u + w, FINE) for u in U]
        lines(q, A, 12.35, [(-99, -22.5), (-9.64, -7.86), (7.86, 9.64), (22.5, 99)], UP); [lines(q, r, 12.35, [(-99, 99)], UP) for r in ends]
        ribbon(q, A, k, grade < 2); eaves(q, A, ends, grade)
        for s_ in (-1, 1) if not rear else (): bay(q, A, GM * s_, -.70, 40 + 2 * k + (s_ > 0), front, grade < 2)
        if front:
            [entrance(q, A, s_) for s_ in (-1, 1)]; hall(q, A)
            for r in (ends[0], ends[3]):
                with q.at(*r.pt(-r.s * 18.74, -.13), 1.38, rot=90 * r.s) as p: p.put(dome_lamp())
                with q.at(*r.pt(-r.s * 17.9, -.10), -.55, rot=90 * r.s) as p: p.hose_bib()
        if k == 1: [glazing(q, A, GM * s_, LIGHTS, BARS, [(-4.49, -2.15)], [(-4.55, -4.49), (-2.15, -2.1)], GLZ, -4.55, -2.1, floors=(-5.4,)) for s_ in (1,)]


SO, UN = "stucco_white", have("stucco_cream")                                               # plaster of the eaves


def eaves(q, A, ends, grade):
    """Cove, soffit with one row of coffers, moulding and gutter. grade: 2 the front, 1 plain coffers, 0 the far sides, coffers as dark fields."""
    U = lambda *Q: [(UP + e, z) for e, z in Q]; t = np.linspace(0, np.pi / 2, 4); cove = [(.165 * (1 - np.cos(v)), 12.614 + .221 * np.sin(v)) for v in t]; cyma = [(1.425 + .0375 * (1 - np.cos(np.pi * v)), 12.893 + .151 * v) for v in np.linspace(0, 1, 4)]; rich = grade == 2; zt = 12.945 if rich else 12.933; e0, e1 = .36, 1.0
    fields = {"a": [(-99, -25.75)] + [((k + .5) * PIT - .66, (k + .5) * PIT + .66) for k in range(-14, 14)] + [(25.75, 99)], "p": [(-99, 13.038)] + [(x - .305, x + .305) for x in (13.572, 14.412, 15.252, 16.092)] + [(16.642, 99)], "n": [(-99, 17.282)] + [(x - .305, x + .305) for x in (17.845, 18.712, 19.58)] + [(20.142, 99)]}
    for r in [A] + ends:
        cells = fields[r.kind] if r.kind == "a" or (r.kind, r.s) in (("p", 1), ("n", -1)) else [(-v, -u) for u, v in fields[r.kind][::-1]]; d = .05 if r.kind != "a" else .10; near = MID if grade == 0 else (1,)
        skin(q, r, U((0, 12.614), (.165, 12.85), (1.343, 12.85), (1.50, 13.044)), SO, lod=near, tint=112); skin(q, r, U((0, 12.614), (1.50, 13.044)), SO, lod=FAR, tint=112); skin(q, r, U((1.50, 13.044), (1.55, 13.27), (1.28, 13.27), (1.28, 13.37)), GU, lod=MID if grade == 0 else (1,)); skin(q, r, U((1.50, 13.044), (1.55, 13.27), (1.28, 13.37)), GU, lod=FAR)
        if grade == 0: [skin(q, r, U((e0, 12.846), (e1, 12.846)), SO, u, v, FINE, tint=60) for u, v in cells]; continue
        skin(q, r, U(*cove), SO, lod=FINE, smooth=True); skin(q, r, U(cove[-1], (.18, 12.85), (e0, 12.85)), SO, lod=FINE); skin(q, r, U((e1, 12.85), (1.343, 12.85), cyma[0]), SO, lod=FINE); skin(q, r, U(*cyma), SO, lod=FINE, smooth=True)
        for (_, u), (v, _) in zip(cells[:-1], cells[1:]): skin(q, r, U((e0, 12.85), (e1, 12.85)), SO, u, v, FINE)
        for i, (u, v) in enumerate(cells):
            if rich:
                skin(q, r, U((e0, 12.85), (e0, 12.90), (e0 + .05, 12.90), (e0 + .05, zt)), SO, u, v, FINE); skin(q, r, U((e1 - .05, zt), (e1 - .05, 12.90), (e1, 12.90), (e1, 12.85)), SO, u, v, FINE); skin(q, r, U((e0 + .05, zt), (e1 - .05, zt)), SO, u, v, FINE)
                for w, f in ((u, 1), (v, -1)):
                    if abs(w) < 99: cheek(q, r, w, 12.85, 12.90, UP + e0, UP + e1, f, SO, FINE); skin(q, r, U((e0 + .05, 12.90), (e1 - .05, 12.90)), SO, *sorted((w, w + f * d)), FINE); cheek(q, r, w + f * d, 12.90, zt, UP + e0 + .05, UP + e1 - .05, f, SO, FINE)
            else:
                skin(q, r, U((e0, 12.85), (e0, zt), (e1, zt), (e1, 12.85)), SO, u, v, FINE)
                for w, f in ((u, 1), (v, -1)):
                    if abs(w) < 99: cheek(q, r, w, 12.85, zt, UP + e0, UP + e1, f, SO, FINE)
            if r.kind == "a" and i - 1 in (2, 6, 10, 13, 14, 17, 21, 25):
                with q.at(*r.pt((u + v) / 2, UP + .68), zt - .005) as p: t8 = np.arange(8) * np.pi / 4; p.poly(np.c_[np.sin(t8) * .10, np.cos(t8) * .10, 0 * t8], "lamp_glow", lod=FINE)
        skin(q, r, U((1.50, 13.044), (1.55, 13.06), (1.55, 13.26), (1.51, 13.26), (1.28, 13.17), (1.28, 13.37)), GU, lod=FINE)


def crown(b):
    """Roof of the addition: red tiles, hips and valleys over the notches, a flat middle behind a metal kerb; in front of every arc a low metal skirt, a screen and a strip of membrane."""
    a, n, z0, zt = D0 + UP + 1.288, W0 + UP + 1.288, 13.37, 17.75; tan = .4985; w, d0, d1 = 12.455, 19.0, 18.35; plus = lambda a, n: [(-n, CY - a), (n, CY - a), (n, CY - n), (a, CY - n), (a, CY + n), (n, CY + n), (n, CY + a), (-n, CY + a), (-n, CY + n), (-a, CY + n), (-a, CY - n), (-n, CY - n)]
    turn = lambda P, k: [((x, y), (-y, x), (-x, -y), (y, -x))[k] for x, y in P]; hole = [(-w, -a - .6), (w, -a - .6), (w, -d1), (-w, -d1)]
    b.roof(plus(a, n), z=z0, stages=[stage(pitch=np.degrees(np.arctan(tan)), to=zt)], deck="roof_membrane", holes=[[(x, y + CY) for x, y in turn(hole, k)] for k in range(4)], caps=False, shadow=False, tint=40)
    run = (zt - z0) / tan; kerb = plus(a - run, n - run); b.sweep(kerb, Profile(.12, -.06).to(.12, .50).to(.05, .50), GU, z=zt, closed=True, lod=MID); b.sweep(kerb, Profile(.05, .50).to(-.14, .50).to(-.14, 0), "roof_tpo", z=zt, closed=True, lod=MID, tint=30)
    for k in range(4):
        with b.at(0, CY, rot=90 * k) as q:
            for f in (-1, 1): q.pipe([(f * (n + .02), -a - .02, z0 + .03), (f * (n - run), run - a, zt + .03)], .115, "roof_tile", n=(7, 4, 0), caps=False)
            A = Run("a", step=1 if k == 0 else 2); U = lambda *Q: [(UP + e, z) for e, z in Q]; t = 25.9; m = lambda y: z0 + tan * (a + y)
            skin(q, A, U((1.37, 13.28), (.46, 13.78)), have("roof_metal_dark", "roof_metal"), -t, t, tint=170); skin(q, A, U((.46, 13.76), (.46, 14.10), (.36, 14.10)), GU, -t, t, MID); skin(q, A, U((.36, 14.10), (.36, 13.70)), GU, -t, t, MID)
            for lv in ALL: P_ = [A.pt(u, UP + .36, lv) for u in A.cuts(-t, t, lv)]; q.poly([(*v, 13.79) for v in [*P_, (w, -d0), (-w, -d0)]], "roof_membrane", lod=(lv,), tint=150)
            q.quad((-w, -d0, 13.79), (w, -d0, 13.79), (w, -d0, 14.6), (-w, -d0, 14.6), GU); q.quad((-w, -d0, 14.6), (w, -d0, 14.6), (w, -d1, 14.6), (-w, -d1, 14.6), "roof_membrane", tint=150); q.quad((-w, -d1, 14.6), (w, -d1, 14.6), (w, -d1, m(-d1) + .03), (-w, -d1, m(-d1) + .03), GU)
            for f in (-1, 1): V = [(f * w, -20.25, 13.70), (f * w, -d1, 13.70), (f * w, -d1, m(-d1) + .03), (f * w, -20.25, m(-20.25) + .03)]; q.poly(V[::-1] if f > 0 else V, GU, lod=MID)
    b.shadow_box(-W0, W0, CY - 23.4, CY + 23.4, -1, 12.8); b.shadow_box(-23.4, 23.4, CY - W0, CY + W0, -1, 12.8); b.shadow_box(-18, 18, CY - 18, CY + 18, 12.8, 16.4)
    b.collide(*wall_mesh([(v, y + CY) for v, y in sum([turn(P_, k) for k in range(4) for P_ in [[(-W0, -W0), (-W0, -D0)] + [Run("a").pt(u, 0, 1) for u in np.linspace(-26.2, 26.2, 9)] + [(W0, -D0)]]], [])], -7, 5))


def wall_mesh(ring, z0, z1):
    q = np.asarray(ring, float); n = len(q); i = np.arange(n); j = (i + 1) % n; return np.r_[np.c_[q, np.full(n, z0)], np.c_[q, np.full(n, z1)]], np.r_[np.c_[i, j, j + n], np.c_[i, j + n, i + n]]


def words(q, r, text, c0, z, h, width, mat=LINE, tol=.03):
    """Letters set one by one along a wall: capital height h, foot at z, the line `width` metres long."""
    G, (b0, b1), cap = _glyphs(text, "STIXGeneral", "normal"); kx, kz = width / (b1 - b0), h / cap; f = deg if r.kind == "a" else (lambda v: v)
    for g in G:
        g = g.simplify(cap * tol); xm = (g.bounds[0] + g.bounds[2]) / 2; m = c0 + f((xm - (b0 + b1) / 2) * kx); R_ = [np.array(v.coords)[:-1] * [kx, kz] - [xm * kx, 0] for v in (g.exterior, *g.interiors)]; ccw = lambda v: (v[:, 0] * np.roll(v[:, 1], -1) - np.roll(v[:, 0], -1) * v[:, 1]).sum() > 0; R_ = [v if ccw(v) == (i == 0) else v[::-1] for i, v in enumerate(R_)]; V = np.vstack(R_)
        with q.at(*r.pt(m, .005), z, rot=m if r.kind == "a" else 0) as p: p.emit(np.c_[V[:, 0], 0 * V[:, 0], V[:, 1]], earcut2(R_), np.broadcast_to([0, -1., 0], (len(V), 3)), V, mat, lod=FINE)


class Joinery: mat, glass, muntin = BZ, GL, .025


CAN = have("glass_clear", "granite_black")                           # clear glass of the canopies


def entrance(q, r, s_):
    """Double door with side lights under a sloping glass canopy, the name of the library above it, the tablet of the Rose Library beside it."""
    c0 = 17.1 * s_; y = .26; ub, ut = np.array([-3.12, -1.87, -.28, .28, 1.87, 3.12]), np.array([-2.87, -1.74, -.30, .30, 1.74, 2.87]); low, high = (-2.95, 1.86), (.262, 3.4915)
    with q.at(use="lobby", room=47 + s_, uv=(0, 0)) as p:
        glazing(p, r, c0, [(-2.71, -1.61), (-1.55, -1.13), (1.13, 1.55), (1.61, 2.71)], [(-2.83, -2.71, .06), (-1.61, -1.55, .06), (-1.13, -.90, .11), (.90, 1.13, .11), (1.55, 1.61, .06), (2.71, 2.83, .06)], [(-.65, 1.47), (1.80, 3.35)], [(-.73, -.65), (1.47, 1.80)], GLZ, PAVE - .02, 3.35, floors=(PAVE,))
    with q.at(*r.pt(c0, .02), 0, rot=c0, use="lobby", room=47 + s_, uv=(r.run(c0), 0)) as p:
        with p.at(floor=PAVE) as g: g.panes((-.9, .9), (1.80, 3.35), y, GL)
        leaf = {f: Leaf("g", (), stile=.095, kick=.2, handle="pull" if f > 0 else None, hand="left" if f > 0 else "right", hmat="aluminium") for f in (-1, 1)}; p.box(-.915, .915, y - .10, y, 1.46, 1.80, BZ, skip="BLR", lod=MID); p.quad((-.02, y + .02, PAVE), (.02, y + .02, PAVE), (.02, y + .02, 1.46), (-.02, y + .02, 1.46), "paint_black", lod=FINE)
        for f in (-1, 1): p.box(f * .83, f * .90, y - .07, y, PAVE, 1.46, BZ, skip="BT", lod=FINE); p.quad(*[(x, y - .074, z) for x, z in ((min(f * .828, f * .868), PAVE + .01), (max(f * .828, f * .868), PAVE + .01), (max(f * .828, f * .868), 1.455), (min(f * .828, f * .868), 1.455))], "aluminium", lod=FINE); leaf[f].fine(p, *sorted((f * .83, f * .004)), PAVE + .012, 1.46, y, Joinery)
        p.box(-1.15, 1.15, .0, .42, PAVE - .06, PAVE + .006, "step_concrete", skip="BLRD", lod=MID, bevel=0); p.mark("door", 0, .1, PAVE, w=1.8)
        # canopy
        p.box(-3.24, 3.24, -3.13, -3.03, 1.53, 1.745, BZ, lod=MID); p.quad((-3.24, -3.13, 1.53), (3.24, -3.13, 1.53), (3.24, -3.13, 1.86), (-3.24, -3.13, 1.86), BZ, lod=FAR)
        for f in (-1, 1): p.bar([(f * 3.08, -3.03, 1.675), (f * 2.90, .30, 1.675)], .09, .25, BZ); T_ = [(f * 3.10, -2.92, 1.83), (f * 2.88, .22, 1.80), (f * 2.88, .22, 3.40)]; T_ = T_ if f > 0 else T_[::-1]; p.poly(T_, CAN); p.box(f * 3.20, f * 3.32, -3.12, -3.02, 1.70, 1.80, "paint_black", lod=FINE)
        for i in range(5): g = [(ub[i], *low), (ub[i + 1], *low), (ut[i + 1], *high), (ut[i], *high)]; p.poly(g, CAN)
        for u, v in zip(ub, ut): p.bar([(u, low[0], low[1]), (v, high[0], high[1])], .055, .10, BZ, lod=FINE)
        p.box(-3.12, 3.12, -3.03, -2.93, 1.745, 1.90, BZ, lod=FINE)
        for x in (-1.2, 1.2): p.mark("light", x, -1.2, 2.3, d=(0, 0, -1), light="canopy")
    words(q, r, "ROBERT W. WOODRUFF LIBRARY", 17.16 * s_, 9.34, .235, 5.41, BZ, .06)
    w = Run("p", s_); x = 13.375 * s_                                                       # tablet, plaque and call button
    with q.at(x, -D0, 0) as p: p.box(-.705, .705, -.03, 0, .34, 1.515, "marble_cloud", skip="B", lod=MID, tint=225); p.box(-.705, .705, -.034, 0, .515, .525, JT, skip="BLRTD", lod=FINE)
    with q.at(0, -.032) as p:
        for i, (t, wd) in enumerate((("STUART A. ROSE", .62), ("MANUSCRIPT, ARCHIVES", .92), ("& RARE BOOK LIBRARY", .88))): words(p, w, t, x, 1.13 - .13 * i, .062, wd, LINE, .2)
        words(p, w, "ROBERT W. WOODRUFF LIBRARY", x, .41, .048, 1.14, LINE, .2)
    with q.at(*r.pt(24.03 * s_, 0), 0, rot=24.03 * s_) as p: p.box(-.195, .195, -.012, 0, .09, .45, JT, skip="B", lod=FINE); p.quad((-.185, -.0165, .10), (.185, -.0165, .10), (.185, -.0165, .44), (-.185, -.0165, .44), ST, lod=FINE); p.quad((-.15, -.021, .15), (.15, -.021, .15), (.15, -.021, .21), (-.15, -.021, .21), "sign_dark", lod=FINE); p.box(.24, .36, -.06, 0, -.70, -.54, "paint_black", skip="B", lod=FINE)      # letter slot, outlet on the base


def hall(q, r):
    """Glass of the entrance hall between the two entrances, under the bridge, and the narrow corner windows where the bridge meets the arc."""
    with q.at(use="lobby", room=48, uv=(0, 0)) as p:
        glazing(p, r, 0, LIGHTS, BARS, [(-.66, 1.51), (1.59, 3.31), (3.39, 3.72)], [(-.72, -.66), (1.51, 1.59), (3.31, 3.39), (3.72, 3.90)], GLZ, -.72, 3.9, floors=(PAVE,)); skin(p, r, [(GLZ, -.96), (GLZ, 3.9)], GL, -5.7, 5.7, COARSE)
        for f in (-1, 1): skin(p, r, [(-.10, 5.9), (-.10, 8.5)], GL, *sorted((5.15 * f, 5.79 * f)), FINE)


def dome_lamp(arm=.6):
    """Wall lamp of the bridge piers: a wide metal shade under a ribbed body on a level arm; origin at the wall."""
    p = Part(); m = "paint_cream"
    with p.at(0, -arm, 0, lod=FINE) as q:
        q.revolve(Profile(.27, -.13).to(.10, -.045).to(.085, .045), m, n=(9, 0, 0), caps=False); q.revolve(Profile(.10, -.05).to(.265, -.13), "paint_white", n=(9, 0, 0), caps=False); q.revolve(Profile(.055, .04).to(.055, .19), "lamp_glow", n=(7, 0, 0), caps=False)
        q.revolve(Profile(.055, .108).to(.092, .108).to(.092, .124).to(.055, .124), m, n=(7, 0, 0), caps=False); q.revolve(Profile(.10, .19).to(.10, .215).to(.055, .28).to(.0, .305), m, n=(8, 0, 0)); q.mark("light", 0, 0, -.1, d=(0, 0, -1), light="wall")
    p.pipe([(0, 0, .20), (0, -arm + .05, .20)], .017, m, n=(5, 0, 0), caps=False); p.disc(0, 0, .20, .07, .02, m, n=8); return p


def link(b):
    """Short closed passage between the bridge pier and the arc."""
    for mir in (False, True):
        with b.at(mirror=mir) as m, m.at(-2.55, 0, rot=270) as f:
            r = Run("l", 0, 74.2, 75.631); zs = [3.9, 4.37, 5.50, 5.90, 8.50, 9.70]; cell = lambda u, z: (None, -.14) if 5.9 < z < 8.5 and u > 74.42 else ("", 0) if z < 4.37 or 5.5 < z < 5.9 else (ST, 0)
            relief(f, r, [74.42], zs, cell, FINE); relief(f, r, [], [3.9, 5.9, 8.5, 9.7], lambda u, z: (None, -.12) if 5.9 < z < 8.5 else (ST, 0), COARSE); slabs(f, r, -99, 99, 3.9, 4.37, seed=61, kinds=PINK); slabs(f, r, -99, 99, 5.5, 5.9, seed=62, kinds=PINK)
            with f.at(use="library", room=61, uv=(0, 0)) as p: glazing(p, r, 0, [(74.42, 74.96), (75.02, 75.60)], [(74.40, 74.46, .06), (74.96, 75.02, .06), (75.58, 75.64, .06)], [(5.96, 6.60), (6.68, 8.44)], [(5.9, 5.96), (6.60, 6.68), (8.44, 8.5)], -.12, 5.9, 8.5, floors=(3.95,)); skin(p, r, [(-.12, 5.9), (-.12, 8.5)], GL, lod=COARSE)
            f.quad((74.2, 0, 3.893), (74.2, 2.55, 3.893), (75.631, 2.55, 3.893), (75.631, 0, 3.893), SO); f.quad((74.2, 0, 9.7), (75.631, 0, 9.7), (75.631, 2.55, 9.7), (74.2, 2.55, 9.7), "roof_membrane", tint=150)


def bridge(b):
    """Covered bridge to Candler Library on a pair of double piers, marble bands and windows all along; its underside is a marble frame round a plaster field."""
    H, W = 2.85, 1.79; s0, a0, a1, s1, s2 = 75.631, 76.79, 77.20, 78.385, 96.11; mid = [81.13 + 3.048 * i for i in range(5)]; lamp = dome_lamp()
    lights = [(s1 + .07, 79.54)] + [v for c_ in mid for v in ((c_ - 1.46, c_ - .40), (c_ - .16, c_ + .16), (c_ + .40, c_ + 1.46))] + [(94.91, s2)]; bars = [(s1, s1 + .07, .05)] + [v for c_ in mid for v in ((c_ - .40, c_ - .16, .10), (c_ + .16, c_ + .40, .10))] + [(c_ - 1.588, c_ - 1.46, .05) for c_ in mid] + [(mid[-1] + 1.46, 94.91, .05)]
    for mir in (False, True):
        with b.at(mirror=mir) as m, m.at(-H, 0, rot=270) as f:
            r = Run("l", 0, s0, s2); zs = [3.694, 4.345, 5.487, 6.115, 8.324, 8.50, 8.945, 9.70]; slot = lambda u: a0 < u < a1
            def cell(u, z, lv=0):
                if u > s1 and 6.115 < z < 8.5: return None, -.23
                if slot(u) and 6.115 < z < 8.324 and lv == 0: return None, -.26
                return ("", 0) if z < 4.345 or 5.487 < z < 6.115 or (u < s1 and 8.324 < z < 8.945) else (ST, 0)
            relief(f, r, [a0, a1, s1], zs, cell, FINE); relief(f, r, [s1], [3.694, 4.345, 5.487, 6.115, 8.5, 9.70], lambda u, z: cell(u, z if z < 8.5 else 9, 1), (1,)); relief(f, r, [s1], [3.694, 6.115, 8.5, 9.7], lambda u, z: (None, -.23) if u > s1 and 6.115 < z < 8.5 else (ST, 0), FAR)
            slabs(f, r, -99, 99, 3.694, 4.345, seed=71, kinds=PINK); slabs(f, r, -99, 99, 5.487, 6.115, seed=72, kinds=PINK); slabs(f, r, -99, s1, 8.324, 8.945, seed=73, kinds=PINK); course(f, r, 3.694, 4.345, kinds=PINK); course(f, r, 5.487, 6.115, kinds=PINK)
            with f.at(use="library", room=71, uv=(0, 0)) as p:
                glazing(p, r, 0, lights, bars, [(6.17, 6.66), (6.75, 8.44)], [(6.115, 6.17), (6.66, 6.75), (8.44, 8.5)], -.21, 6.115, 8.5, floors=(4.35,)); skin(p, r, [(-.21, 6.115), (-.21, 8.5)], GL, s1, s2, COARSE); glazing(p, r, 0, [(a0 + .04, a1 - .04)], [(a0, a0 + .04, .03), (a1 - .04, a1, .03)], [(6.115, 8.324)], [], -.24, 6.115, 8.324, floors=(4.35,))
                for c_ in mid: skin(p, r, [(-.10, 6.115), (-.10, 8.5)], BZ, c_ - .4, c_ + .4, (1,))
            for z in (8.97, 9.55): lines(f, r, z, [(-99, 99)])
            for c_ in mid: skin(f, r, [(.004, 4.345), (.004, 5.487)], JT, c_ - .006, c_ + .006, FINE); [skin(f, r, [(.004, 8.97), (.004, 9.70)], JT, c_ + d - .005, c_ + d + .005, FINE) for d in (-.335, .335)]
            f.quad((s0, 0, 9.70), (s2, 0, 9.70), (s2, .38, 9.70), (s0, .38, 9.70), ST); f.quad((s2, .38, 9.31), (s0, .38, 9.31), (s0, .38, 9.70), (s2, .38, 9.70), ST, lod=MID)
            # the two shafts of the pier, their marble foot, the beam and half of the plaster field
            for u, v in ((s0, a0), (a1, s1)):
                f.box(u, v, 0, H - W, BASE, 3.694, ST, skip="TD"); f.box(u - .02, v + .02, -.02, H - W + .02, -1.8, BASE, "marble_pink", skip="D", tint=120, lod=MID); f.collide_box(u, v, 0, H - W, -1.6, 3.7); f.shadow_box(u + .06, v - .06, .06, H - W - .06, -1.6, 3.9)
                for z in (2.19,):
                    for P0, P1 in (((u, -.004), (v, -.004)), ((v + .004, 0), (v + .004, H - W)), ((v, H - W + .004), (u, H - W + .004)), ((u - .004, H - W), (u - .004, 0))): f.quad((*P0, z - .006), (*P1, z - .006), (*P1, z + .006), (*P0, z + .006), JT, lod=FINE)
            f.quad((a0, .16, -1.5), (a1, .16, -1.5), (a1, .16, 3.694), (a0, .16, 3.694), ST, lod=FAR); g = np.random.default_rng(5); n = 15; X = np.linspace(s0, s2, n + 1)
            for i in range(n):
                for y0, y1 in ((0, .53), (.53, H - W)): m, t, d, _, cu, cv = UNDER[(0, 2, 2, 1)[g.integers(4)]]; c0 = np.array([cu * g.integers(1, 26) + .1, cv * 2 * g.integers(1, 18) + .1]); f.emit([(X[i], y0, 3.694), (X[i], y1, 3.694), (X[i + 1], y1, 3.694), (X[i + 1], y0, 3.694)], [[0, 1, 2], [0, 2, 3]], np.broadcast_to([0, 0, -1.], (4, 3)), c0 + [(0, 0), (0, y1 - y0), (X[1] - X[0], y1 - y0), (X[1] - X[0], 0)], m, tint=int(t + g.integers(-d, d + 1)), seed=int(g.integers(256)), lod=FINE, uv_done=True)
            f.quad((s0, 0, 3.694), (s0, H - W, 3.694), (s2, H - W, 3.694), (s2, 0, 3.694), "marble_pink", lod=COARSE, tint=100); y = H - W
            f.quad((s2, y, 3.694), (s0, y, 3.694), (s0, y, 3.895), (s2, y, 3.895), "marble_pink", lod=MID, tint=100); f.quad((s0, y, 3.895), (s0, H, 3.895), (s2, H, 3.895), (s2, y, 3.895), UN, lod=MID)
            with f.at(77.6, H - W, 2.0, rot=180) as p: p.put(lamp)
            f.quad((s0, .30, 3.9), (s0, 0, 3.9), (s0, 0, 9.7), (s0, .30, 9.7), ST, lod=MID)
        b.shadow_box(-H, H, -s2, -s0, 3.7, 9.7)
    for y in np.arange(-79.6, -96, -3.048): b.quad((-W, y - .006, 3.889), (-W, y + .006, 3.889), (W, y + .006, 3.889), (W, y - .006, 3.889), JT, lod=FINE)
    for y in np.arange(-81.1, -96, -3.048): t = np.arange(10) * np.pi / 5; b.poly(np.c_[np.sin(t) * .13, y + np.cos(t) * .13, np.full(10, 3.884)], "paint_black", lod=FINE); b.poly(np.c_[np.sin(t) * .09, y + np.cos(t) * .09, np.full(10, 3.879)], "lamp_glow", lod=FINE); b.mark("light", 0, y, 3.8, d=(0, 0, -1), light="spot")
    b.quad((-H, -s2, 3.694), (H, -s2, 3.694), (H, -s2, 9.70), (-H, -s2, 9.70), ST); b.quad((-H + .38, -s2, 9.31), (H - .38, -s2, 9.31), (H - .38, -s0, 9.31), (-H + .38, -s0, 9.31), "roof_membrane", tint=140); b.collide_box(-H, H, -s2, -s0, 3.7, 9.7)
    b.note("Woodruff Library: the end of the bridge at Candler Library is not photographed; it simply meets the wall.")


def connector(b):
    """Low wing between the tower and the addition: glass under the two marble courses of the addition."""
    r, w = Run("l", 0, 9.45, 31.47), 12.58; X = np.linspace(13.95, 31.47, 7)
    for mir in (False, True):
        with b.at(mirror=mir) as m, m.at(-w, 0, rot=270) as f:
            zs = [3.6, 4.45, 8.31, 8.945, 9.90]; cell = lambda u, z: (None, -.16) if 4.45 < z < 8.31 else ("", 0) if 8.31 < z < 8.945 else (ST, 0); relief(f, r, [], zs, cell, MID); relief(f, r, [], [3.6, 4.45, 8.31, 9.90], lambda u, z: cell(u, 5 if 4.45 < z < 8.31 else 9.5), FAR); slabs(f, r, -99, 99, 8.31, 8.945, seed=81); course(f, r, 8.31, 8.945)
            with f.at(use="library", room=81 + mir, uv=(0, 0)) as p:
                L = [(9.45, 12.66)] + [v for u, v_ in zip(X[:-1], X[1:]) for v in ((u + .14, (u + v_) / 2 - .03), ((u + v_) / 2 + .03, v_ - .14))]; glazing(p, r, 0, L, [(u - .14, u + .14, .13) for u in X] + [((u + v) / 2 - .03, (u + v) / 2 + .03, .06) for u, v in zip(X[:-1], X[1:])], [(4.51, 6.9), (6.98, 8.25)], [(4.45, 4.51), (6.9, 6.98), (8.25, 8.31)], -.14, 4.45, 8.31, floors=(4.12,)); skin(p, r, [(-.14, 4.45), (-.14, 8.31)], GL, lod=COARSE)
                for u in X: skin(p, r, [(-.02, 4.45), (-.02, 8.31)], BZ, u - .14, u + .14, (1,))
            f.quad((9.45, 0, 9.9), (31.47, 0, 9.9), (31.47, .35, 9.9), (9.45, .35, 9.9), ST); f.quad((31.47, .35, 9.44), (9.45, .35, 9.44), (9.45, .35, 9.9), (31.47, .35, 9.9), ST, lod=MID); f.collide_box(9.45, 31.47, 0, .3, 3.5, 9)
    for f in (-1, 1):                                                                       # the two corners of the addition beside the terrace go down to the ground
        x, z = f * (W0 - .11), min(b.ground(f * (W0 + .6), y) for y in (-34.5, -33.2, -32)) - .6; q = [(x, CY + W0 - .2, z), (x, -31.4, z), (x, -31.4, 3.0), (x, CY + W0 - .2, 3.0)]; q = q if f > 0 else [q[1], q[0], q[3], q[2]]; b.quad(*q, ST); b.collide_quad(*q)
    b.quad((-w + .35, -31.4, 9.44), (w - .35, -31.4, 9.44), (w - .35, BY0, 9.44), (-w + .35, BY0, 9.44), "roof_membrane", tint=140); b.shadow_box(-w, w, -31, BY0, 3, 9.9)
    b.note("Woodruff Library: the glass walls of the low wing between tower and addition are only seen from the air; posts every 2.9 m are read off one aerial.")


# ---------------------------------------------------------------------------------------------- forecourts
def bench():
    """Slatted garden bench, 1.8 m wide, looking towards -y; origin on the ground below the middle of the seat."""
    p = Part(); m = "wood_soffit"; bx = lambda *a, **k: p.box(*a, m, bevel=0, lod=FINE, **k)
    for f in (-1, 1): x = f * .87; bx(x - .03, x + .03, -.27, -.21, 0, .62, skip="DT"); bx(x - .03, x + .03, .20, .26, 0, .90, skip="DT"); bx(x - .04, x + .04, -.32, .21, .62, .65, skip="B"); bx(x - .02, x + .02, -.21, .20, .36, .42, skip="FBT")
    for i in range(5): bx(-.84, .84, -.27 + i * .095, -.19 + i * .095, .42, .445, skip="LR")
    bx(-.84, .84, -.26, -.24, .34, .42, skip="LRT"); bx(-.84, .84, .21, .25, .84, .90, skip="LR"); bx(-.84, .84, .21, .25, .48, .53, skip="LR")
    for x in np.linspace(-.75, .75, 11): p.quad((x - .025, .222, .53), (x + .025, .222, .53), (x + .025, .222, .84), (x - .025, .222, .84), m, lod=FINE); p.quad((x + .025, .24, .53), (x - .025, .24, .53), (x - .025, .24, .84), (x + .025, .24, .84), m, lod=FINE)
    p.box(-.9, .9, -.27, .20, .40, .44, m, lod=(1,), skip="D"); p.box(-.9, .9, .20, .25, .45, .90, m, lod=(1,), skip="D"); p.collide_box(-.9, .9, -.3, .27, 0, .62)
    for x in (-.45, .45): p.mark("seat", x, 0, .44)
    return p


T0 = np.radians(161.7)                                            # direction of the upper edge of the steps into the court; its middle lies at S0 (lidar)
S0 = (-10.527, -80.141)
LOWWALL = [(-8.93, -81.90, .27), (-7.92, -82.25, .22), (-6.44, -82.65, .145), (-4.96, -82.89, .075), (-2.98, -83.12, -.02), (-1.0, -83.22, -.12), (.98, -83.19, -.22), (2.97, -83.02, -.325), (4.96, -82.77, -.435), (6.95, -82.44, -.545), (8.93, -82.10, -.66)]     # x, y of the centre line, top
BIGWALL = [(-12.93, -80.60, .51), (-13.5, -80.40, .53), (-14.2, -80.17, .56), (-15.0, -79.86, .59), (-15.8, -79.49, .62), (-16.6, -79.03, .65), (-17.4, -78.52, .69), (-18.2, -77.99, .74), (-19.0, -77.45, .78)]
WING, BED = [(-19.12, -77.55, .80), (-20.3, -80.55, .82)], [(13.25, -80.35, -.62), (15.4, -79.3, -.68), (17.5, -77.9, -.73)]
COURT = [(-16.56, -71.60), (-17.4, -73.0), (-17.5, -75.4), (-16.8, -76.85), (-15.5, -77.35), (-14.0, -77.72), (-12.6, -77.68), (-11.83, -77.39), (-7.84, -78.71), (-7.3, -77.2), (-6.95, -76.3), (-6.6, -75.5), (-6.0, -74.6)]          # paving of the sunk court; the arc of the wall closes it
SOUTHWEST = [(13.2, -74.9, -1.0), (14.7, -75.4, -1.06), (14.45, -76.35, -1.07), (13.2, -76.9, -1.05), (11.9, -77.8, -1.07), (12.1, -78.8, -1.10), (9.25, -82.0, -1.08), (8.9, -81.88, -1.06), (7.0, -82.18, -.98), (5.3, -82.45, -.94), (5.6, -79.0, -.95)]  # and before the other entrance, with heights


def steps_xy(x, y): return S0[0] + x * np.cos(T0) - y * np.sin(T0), S0[1] + x * np.sin(T0) + y * np.cos(T0)


def arc_line(u0, u1, n, e=0.): A = Run("a"); return [(x, y + CY) for x, y in (A.pt(u, e) for u in np.linspace(u0, u1, n))]


def slab_(b, ring, mat, skirt=(), depth=.4, uv=None, **k):
    """Paving over a ring of points (x, y, z), either way round, with collision and upright edges below the sides in `skirt` (numbers of points)."""
    r = np.array(ring, float); ccw = (r[:, 0] * np.roll(r[:, 1], -1) - np.roll(r[:, 0], -1) * r[:, 1]).sum() > 0; I = earcut2([r[:, :2] if ccw else r[::-1, :2]]); q = r if ccw else r[::-1]
    b.tris(q, I, mat, uv=None if uv is None else uv(q), **k); b.collide(q, I); b.paving.append(np.round(b.campus(r[:, :2]), 2).tolist())
    for i in skirt: a, e = r[i], r[(i + 1) % len(r)]; a, e = (a, e) if ccw else (e, a); b.quad((*a[:2], a[2] - depth), (*e[:2], e[2] - depth), tuple(e), tuple(a), mat, **k)


def step_rail(p, x, run, drop):
    """Tube with one rail on two posts; at both ends it bends down and back to its post."""
    y0, y1 = .12, -run - .28; h = .80; r = .021; n = (7, 0, 0); k = "paint_black"
    p.pipe([(x, y0, -.05), (x, y0, h)], r, k, n=(6, 0, 0), caps=False); p.pipe([(x, y1, -drop - .05), (x, y1, -drop + h)], r, k, n=(6, 0, 0), caps=False)
    p.pipe([(x, y0, h - .30), (x, y0 + .13, h - .30), (x, y0 + .17, h - .26), (x, y0 + .17, h - .05), (x, y0 + .12, h), (x, y0 - .16, h), (x, y1, -drop + h), (x, y1 - .20, -drop + h - .06), (x, y1 - .24, -drop + h - .10), (x, y1 - .24, -drop - .02)], r, k, n=n, caps=False)


def forecourt(b):
    """Sunk court before the north-east entrance with its steps and retaining wall, the bed of ferns behind a low curved wall, the paving before the south-west entrance, benches."""
    flat = lambda P, z: [(x, y, z) for x, y in P]; conc = lambda q: np.c_[q[:, 0], q[:, 1] + .35]
    slab_(b, flat([*arc_line(-11.36, -26.2, 9), *COURT], PAVE), "walk_concrete", skirt=range(8, 22), uv=conc, tint=122)
    arc_ = arc_line(13.3, 25.5, 6); slab_(b, [*[(x, y, z) for (x, y), z in zip(arc_, np.interp(np.linspace(13.3, 25.5, 6), (13.3, 20, 25.5), (-.95, -.95, -.99)))], *SOUTHWEST], "walk_concrete", skirt=range(5, 17), depth=.7, uv=conc, tint=122)
    with b.at(*S0, -.02, rot=np.degrees(T0), lod=MID) as p:                                 # six steps from the walk down into the court, a light landing at their head
        n, run = 6, .44; rise = (-.02 - PAVE) / n; p.steps(4.14, n, rise=rise, run=run, mat="step_concrete", below=.2, nosing=.012)
        L = [(-2.07, 0, 0), (-2.07, 1.40, -.05), (2.07, 1.40, .04), (2.07, 0, 0)]; g = [q.tolist() for q in np.array(L)]; p.tris(np.array(g)[::-1], [[0, 1, 2], [0, 2, 3]], "step_concrete"); p.collide(np.array(g)[::-1], [[0, 1, 2], [0, 2, 3]])
        for i, j in ((0, 1), (1, 2), (2, 3)): u, v = L[j], L[i]; p.quad((*u[:2], u[2] - .45), (*v[:2], v[2] - .45), v, u, "step_concrete")
        with p.lod(FINE):
            for x in (-1.68, -.14, 1.40): step_rail(p, x, run * (n - 1), rise * n)
    b.paving.append(np.round(b.campus(np.array([steps_xy(*q) for q in ((-2.07, -2.2), (2.07, -2.2), (2.07, 1.4), (-2.07, 1.4))])), 2).tolist())
    wall = dict(mat=WALLMAT, coping=.06, coping_mat="step_concrete", over=.012); foot = lambda Q, d: min(b.ground(x + u, y + v) for x, y, _ in Q for u in (-d, d) for v in (-d, d)) - .35
    for Q, th in ((LOWWALL, .42), (BIGWALL, .42), (WING, .55), (BED, .42)):
        q = np.array(Q)
        with b.lod(MID): b.garden_wall(q[:, :2], q[:, 2], thick=th, base=min(foot(Q, .5), PAVE - .3) if Q is not BED else foot(Q, .5), **wall)
    s_ = bench()
    for x, y, z, rot in ((-13.6, -75.6, PAVE, 200), (-.45, -83.88, b.ground(-.45, -83.88), 2), (7.35, -81.62, -.99, 175), (14.63, -78.35, b.ground(14.63, -78.35), -65)): b.put(s_, x, y, z, rot)
    with b.at(-8.0, -75.3, PAVE) as p: p.box(-.08, .08, -.05, .05, 0, .98, "aluminium", skip="D", lod=FINE); p.quad((-.06, -.054, .74), (.06, -.054, .74), (.06, -.054, .86), (-.06, -.054, .86), "paint_grey", lod=FINE)
    with b.at(-5.56, -75.82, min(b.ground(-5.56, -75.82), PAVE + .1), rot=200) as p: p.slab([(-.22, -.1), (.18, -.1), (.18, .50), (-.22, .28)], -.26, .26, "granite", lod=FINE); p.quad((-.21, -.205, .302), (.21, -.205, .302), (.21, .16, .505), (-.21, .16, .505), "aluminium", lod=FINE)
    b.note("Woodruff Library: walls, steps and paving of the two forecourts follow the lidar of 2018 and four photographs; where the paving of the sunk court ends towards the north (behind the statue) and the last metres of its retaining wall are a guess.")


def build():
    b = Building("woodruff-library", "Robert W. Woodruff Library", osm=["way/41169862", "way/65948344"], origin=(138.975, -47.35), angle=-143.97, floors=(PAVE, FOOT) + tuple(z + .45 for z in Z))
    tower(b); base(b); terrace(b)
    for k in range(4): side(b, k)
    crown(b); link(b); bridge(b); connector(b); forecourt(b)
    for x in (-8.8, 8.8): b.foot_ok(4, "glass of the canopy over the entrance, not a window", x=x, y=-75.6, r=4.5)
    b.foot_ok(4, "the glass of the entrance hall stands on a low marble base behind a bed of ferns, photographs centre/library/007 and 008", x=0, y=-74.3, r=5); return b


if __name__ == "__main__": build().save(budget=(60000, 9000, 2000), check="--check" in sys.argv)
