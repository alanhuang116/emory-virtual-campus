"""The Complex: Hopkins, Smith and Thomas Halls (Emory nos. 3080, 3130, 3140; OSM way/287210917, 287210916, 51290398), three residence halls of one design,
with the glazed links between them, the lounge at Thomas and the covered walk to Harris Hall.

One frame for all: x along the hall, y into it, z = world height. The front (y = -6.1) is the road side: south at Hopkins and Smith, east at Thomas.
Roofs from the 2018 lidar (3 cm). Windows from photographs dorms/109 (Hopkins, court), harris/011 (Thomas, lounge) and emap/3080, 3130 (road side), solved on the
roof planes: 3 to 10 cm; east side of Thomas and north side of Smith from the aerials of 2024 (15 cm). Smith is the same hall one storey (3.05 m) lower."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from kit import *

W, TILE, DK, AL, PC, MEM, IRON, CON = "stucco_ivory", "roof_tile", "paint_umber", "aluminium", "paint_cream", "roof_membrane", "paint_black", "concrete_smooth"
HX, HY, S = 20.17, 6.1, .41                                             # half length and depth of the walls, slope of the roof
TT = 255                                                                # tiles a fifth lighter than the material: aerial photograph of 2025 and the oblique ones of 2024
HEADS = (16.50, 13.45, 10.40, 7.35); H = 1.04                           # window heads from the top storey down
TEN = tuple(s * v for v in (2.48, 6.40, 10.32, 14.24, 18.16) for s in (-1, 1)); NINE = tuple(-17.95 + 3.96 * k for k in range(9))


def face(b, pts, n, mat, **k):
    """Polygon in space, turned round if it does not look towards n."""
    q = np.asarray(pts, float); m = np.cross(q, np.roll(q, -1, 0)).sum(0); b.poly([tuple(v) for v in (q if m @ np.asarray(n, float) > 0 else q[::-1])], mat, **k)
def ring(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


# ---- windows and doors
WIN = Window(2.11, H, div_x=[-.40], mat=AL, frame=.045, mullion=.07, depth=.15, sill=dict(h=.10, out=.055, ext=.10, mat="concrete_white"), use="bedroom")
SERVICE = Door(1.0, 2.05, leaves=1, leaf=Leaf("p", (1,), handle="lever", hmat=AL), mat="paint_white", frame=.05, depth=.10, use="stair", kind="service")
ENTRY = Door(2.66, 2.13, leaves=2, leaf=Leaf("g", (1,), stile=.17, kick=.24, handle="pull"), side=.27, mat="paint_white", frame=.06, mullion=.06, depth=.12, use="lobby")
WIDE = Window(2.45, H, div_x=[.48], mat=AL, frame=.045, mullion=.07, depth=.15, sill=dict(h=.10, out=.055, ext=.10, mat="concrete_white"), use="stair")
ROOFDOOR = Door(.95, 2.05, leaves=1, leaf=Leaf("p", (1,), handle="lever", hmat=AL), mat="paint_white", frame=.05, depth=.10, use="stair", kind="service", mark=False, reader=False)


GUT = Profile(0, .02); GUT.to(.035, .0); GUT.to(.09, .0); GUT.to(.135, .03); GUT.to(.155, .075); GUT.to(.155, .10); GUT.to(.135, .10); GUT.to(0, .085); GUT.s = [False, True, True, True, False, False, False, False][:len(GUT.p)]


def hall(slug, name, osm, origin, angle, dz=.0, rx=21.0, ry=6.87, ze=17.37, windows={}):
    """One hall: walls, roof, deep eaves with framed soffit, windows. windows: {side: {row: columns}}; sides 0 road, 1 right end, 2 court, 3 left end."""
    b = Building(slug, name, osm=osm, origin=origin, angle=angle, floors=tuple(v + dz for v in (5.2, 8.25, 11.3, 14.35))); b.services = None; b.thrift = "far"
    w = b.walls(ring(-HX, -HY, HX, HY), z1=ze + .09, mat=W, name=name)
    for k, rows in windows.items():
        f = w[k]
        for r, cs in rows.items():
            for c in cs: f.put(WIN, f.u_of(c, 0) if k in (0, 2) else f.u_of(0, c), HEADS[r] + dz - H)
    R = b.roof(ring(-rx, -ry, rx, ry), ze, float(np.degrees(np.arctan(S))), mat=TILE, tint=TT, name="roof", tiles=dict(seg=2))
    # eaves: brown board on the wall, framed soffit between broad ribs, dark screens over the windows, half-round gutter
    zi, zo = ze + .05, ze - .15
    for k, (L, o) in enumerate(((HX, ry - HY), (HY, rx - HX), (HX, ry - HY), (HY, rx - HX))):
        ends = (rx - HX, ry - HY)[k % 2] - .06; o -= .06; f = w[k]
        with b.at(*f.point(f.L / 2), 0, rot=(0, 90, 180, -90)[k]) as p:
            face(p, [(-L - ends, -o, zo), (L + ends, -o, zo), (L, 0, zi), (-L, 0, zi)], (0, 0, -1), PC, tint=112, lod=MID)
            p.box(-L - .03, L + .03, -.035, 0, ze - .20, zi, DK, skip="BT", lod=MID, bevel=0)                                             # brown board
            sl = (zi - zo) / o; at = lambda y, d=0: zo + (y + o) * sl - d
            cs = sorted((c if k == 0 else -c) for c in windows.get(k, {}).get(0, ())) if k in (0, 2) else []; step = 3.95 / 4
            x0 = cs[0] if cs else 0; ribs = [x0 + step * i for i in range(-60, 61) if abs(x0 + step * i) < L + .3]
            for x in ribs: p.slab([(-.02, at(-.02)), (-o, at(-o)), (-o, at(-o, .055)), (-.02, at(-.02, .055))], x - .085, x + .085, PC, tint=112, lod=FINE, skip="")
            for y0, y1 in ((-.15, -.03), (-o, -o + .14)): p.slab([(y1, at(y1)), (y0, at(y0)), (y0, at(y0, .055)), (y1, at(y1, .055))], -L - ends * .8, L + ends * .8, PC, tint=112, lod=FINE)
            for c in cs:
                for x in (c, c - step):
                    if x + step < L + .1 and x > -L - .1: face(p, [(x + .10, -o + .16, at(-o + .16, .006)), (x + step - .10, -o + .16, at(-o + .16, .006)), (x + step - .10, -.17, at(-.17, .006)), (x + .10, -.17, at(-.17, .006))], (0, 0, -1), "louver", tint=70, lod=FINE)
    r = ring(-rx, -ry, rx, ry); b.sweep(r, Profile(-.075, -.16).to(-.045, -.16).to(-.045, -.03).to(-.075, -.03), DK, z=ze, closed=True, min_out=(0, 0, .3), lod=MID); b.sweep([(x * (1 - .03 / abs(x)), y * (1 - .03 / abs(y))) for x, y in r], GUT, DK, z=ze - .135, closed=True, lod=MID, min_out=(0, .04, .3))
    return b, w, R


def splash(b, f, *skip, h=.32, step=1.3):
    """The foot of the wall, stained by rain and mulch (dorms/109): one tone darker, following the ground. skip: from .. to along the wall (doors, wings), local x or y."""
    k = 0 if abs(f.dir[0]) > .5 else 1; at = lambda v: f.u_of(*((v, 0) if k == 0 else (0, v))); u0, u1 = 0, f.L; cuts = sorted(tuple(sorted((at(a), at(c)))) for a, c in skip); runs, a = [], u0
    for c, d in cuts:
        if c > a: runs.append((a, c))
        a = max(a, d)
    if a < u1 - .05: runs.append((a, u1))
    g = lambda u: float(b.ground(*f.point(u, .12)))
    for lod, st in ((0, step), (1, 4.0)):
        for a, c in runs:
            us = np.linspace(a, c, max(1, int(round((c - a) / st))) + 1); q = [(f.point(u, .007 if lod == 0 else .012), g(u)) for u in us]
            for (p0, z0), (p1, z1) in zip(q, q[1:]): b.quad((*p0, z0 - .5), (*p1, z1 - .5), (*p1, z1 + h), (*p0, z0 + h), "stucco_greige", tint=104, lod=[lod])


def pipe(b, f, u, z0, z1, mat=W, r=.045, tint=None):
    with f.on(u) as p: p.downpipe(z0, z1, mat=mat, r=r, off=.085, head=False)


def vents(b, R, fans, spots, h=.36):
    """On the roof: exhaust hoods on the ridge (lidar) and small white vent caps (aerial photograph of 2025, 0.4 m)."""
    for x, y in fans:
        with b.at(x, y, R.height(x, y) - .10, lod=FINE) as p: p.exhaust_fan(.37, .92, "paint_white")
        with b.at(x, y, R.height(x, y) - .10, lod=(1,)) as p: p.box(-.29, .29, -.29, .29, 0, .32, "paint_white", skip="TD", bevel=0); p.revolve(Profile(.425, .28).curve(-.425, .64, n=4), "paint_white", n=(0, 8, 0), caps=False)   # still a dome from 80 m
    for x, y in spots:
        with b.at(x, y, R.height(x, y)) as p:
            p.revolve(Profile(.07, -.12).to(.07, h - .10), "paint_white", n=(7, 0, 0), caps=False); p.revolve(Profile(.07, h - .10).to(.20, h - .10).to(.20, h - .03).to(.0, h + .04), "paint_white", n=(9, 5, 0), caps=False)


# ---------------------------------------------------------------------------------------------- glazed links
def link(b, path, storeys, z_roof, doors={}, base=None, name="link", out=.40):
    """One long face of a glazed link: path = line of the glass (outside on the right), slabs stand `out` in front of it. storeys: (top of the slab below, foot of the
    slab above); doors: {storey: (first field from the left, leaves)}."""
    L = float(np.hypot(*np.subtract(path[1], path[0]))); M = 1.17; n = int((L - .3) / M); e = (L - n * M) / 2; X = [.0] + [e + M * k for k in range(n + 1)] + [L]
    w = b.walls(path, z1=storeys[-1][1] + .05, z0=base, mat=W, closed=False, name=name); f = w[0]
    def glass(i0, i1, z0, z1): a, c = X[i0] + (.03 if i0 == 0 else 0), X[i1] - (.03 if i1 == n + 2 else 0); m = (a + c) / 2; f.put(Window(c - a, z1 - z0, None, div_x=[X[i] - m for i in range(i0 + 1, i1)], div_z=[1.12], mat=AL, frame=.05, mullion=.055, depth=.03, glass="glass_curtain", use="lobby"), m, z0, floor=z0, room=17)
    for k, (z0, z1) in enumerate(storeys):
        if k in doors:
            i, m = doors[k]; glass(0, i, z0, z1); glass(i + m, n + 2, z0, z1); a, c = X[i], X[i + m]
            f.put(Door(c - a, z1 - z0, leaves=m, leaf=Leaf("g", (1,), stile=.09, kick=.22, handle="pull"), transom=z1 - z0 - 2.25, mat=AL, frame=.05, mullion=.05, depth=.03, use="lobby"), (a + c) / 2, z0)
        else: glass(0, n + 2, z0, z1)
    with f.on(0) as p:
        for z0, z1 in [(storeys[0][0] - .30, storeys[0][0])] + [(storeys[k][1], storeys[k + 1][0]) for k in range(len(storeys) - 1)]: p.box(0, L, -out, .02, z0, z1, W, skip="BLR", lod=ALL if z0 > 6 else MID, bevel=0)
        p.box(0, L, -out, .02, storeys[-1][1], z_roof + .06, W, skip="BLR", bevel=0)
        for x in X[1:-1]: p.box(x - .022, x + .022, -out + .128, -out + .172, z_roof, z_roof + 1.05, IRON, skip="TD", lod=MID, bevel=0)      # thin posts on the edge of the roof, one above every mullion; what runs between them is too thin to be seen (dorms/109)
    return f, X


def entrance(b, f, u, z, light=True, deep=2.4):
    """The double door of the halls: white frame, narrow side lights, box lamp to the left of it; it takes the place of a window."""
    f.put(ENTRY, u, z)
    if light:
        with f.on(u - 1.66, 7.02 + z - 5.25) as p: boxlamp(p)
    q = np.array([f.point(u - 1.5), f.point(u + 1.5), f.point(u - 1.5, deep), f.point(u + 1.5, deep)]); deep and landing(b, q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max())


def landing(b, x0, x1, y0, y1, lift=.035, mat="walk_concrete"):
    """Level concrete before a door, a few centimetres above the drawn ground, as a slab with sides."""
    z = max(float(b.ground(x, y)) for x in np.linspace(x0, x1, 5) for y in np.linspace(y0, y1, 6)) + lift; b.box(x0, x1, y0, y1, z - .5, z, mat, skip="D", lod=MID, bevel=0); b.collide_quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)); return z


def boxlamp(p):
    """White box lamp, foot at z = 0."""
    p.box(-.19, .19, -.14, 0, 0, .20, "paint_white", skip="BD", lod=MID, bevel=0); p.quad((-.19, 0, 0), (.19, 0, 0), (.19, -.14, 0), (-.19, -.14, 0), "lamp_glow", lod=FINE); p.mark("light", 0, -.2, -.05, light="pack")


def hopkins():
    n4 = (17.92, 14.0, 10.1, 2.28, -1.63, -5.54)                                                         # nothing west of them: above the link to Smith Hall the wall is plain (oblique photographs of June 2024)
    b, w, R = hall("hopkins", "Hopkins Hall", ["way/287210917"], (245.8, -21.61), .43, windows={0: {0: TEN, 1: TEN, 2: TEN, 3: [x for x in TEN if x < 11]}, 2: {r: n4 for r in range(4)}})
    So, Ea, No, We = w
    # court side: service door, two box lamps, narrow slot of panels through all storeys
    u = lambda x: No.u_of(x, 0); No.put(SERVICE, u(7.65), 5.24)
    for x, z in ((7.95, 7.62), (6.62, 7.12)):
        with No.on(u(x), z) as p: boxlamp(p)
    zs = 6.75; zt = 17.13; n = No.recess(Void(.40, zt - zs, depth=.07, passage=False, sill=dict(h=.06, out=.05, ext=.08, mat="concrete_white")), u(5.58), zs, mat="metal_panel_light", margin=.0)
    with n.on(n.L / 2) as p:
        p.frame(-.20, .20, zs, zt, .035, -.03, 0, "paint_white", lod=MID)
        for z in (6.93, 9.98, 10.45, 13.03, 13.52, 16.08, 16.57): p.box(-.17, .17, -.025, 0, z - .015, z + .015, "paint_white", skip="BLR", lod=FINE, bevel=0)
        for z in (9.995, 13.045, 16.095): p.panes([-.165, .165], [z, z + .44], -.008, "glass_dark", lod=MID)
    No.put(ROOFDOOR, u(-16.5), 11.54); pipe(b, No, u(-19.95), 11.52, 17.2)                                # way out onto the roof of the link and the pipe in the corner: a grey and a pale spot in the same photographs
    pipe(b, No, u(.6), 5.1, 17.2); splash(b, So); splash(b, No, (-19.24, -8.21), (7.1, 8.2)); splash(b, We, (-.25, 2.45)); b.foot_ok(8, "no plinth: the plaster runs down into the mulch, stained at the foot, photo dorms/109")
    for x, z0 in ((.5, 5.1), (-19.85, 5.3)): pipe(b, So, So.u_of(x, 0), z0, 17.2)
    with No.on(u(19.75), 16.55) as p: p.wall_light("flood", mat="paint_white")
    west_end(b, We)
    # links: to Thomas (three storeys to the court, two to the road) and to Smith (two storeys on a base)
    ST = ((5.33, 7.98), (8.42, 11.0), (11.37, 13.98))
    link(b, [(31.02, 5.05), (HX, 5.05)], ST, 14.52, doors={0: (4, 1)}, name="link to Thomas, court"); link(b, [(HX, -5.05), (31.02, -5.05)], ((8.24, 11.0), ST[2]), 14.52, doors={0: (2, 2)}, name="link to Thomas, road")
    landing(b, 25.6, 28.0, 5.4, 8.3, .02); landing(b, 21.4, 23.9, -7.7, -5.4, .02); b.flat_roof(ring(HX, -5.45, 31.02, 5.45), 14.52, MEM); Ea.put(ROOFDOOR, Ea.u_of(0, .4), 14.55)
    link(b, [(-18.85, 13.45), (-18.85, HY)], ((5.33, 7.98), (8.42, 10.95)), 11.49, name="link to Smith, west"); link(b, [(-8.6, HY), (-8.6, 13.45)], ((5.33, 7.98), (8.42, 10.95)), 11.49, name="link to Smith, court")
    b.flat_roof(ring(-19.25, HY, -8.2, 13.45), 11.49, MEM)
    b.shadow_box(HX, 31.02, -5.4, 5.4, 5, 14.5); b.shadow_box(-19.2, -8.2, HY, 13.4, 2, 11.5)
    # areaway along the road: retaining wall with its parapet, railing on the bank west of it
    b.garden_wall([(2.9, -10.5), (2.9, -7.9), (12.95, -7.9), (12.95, -6.1)], 8.95, "concrete_cast", thick=.25, base=4.9, coping=.07, over=.03, coping_mat="concrete_smooth")
    xs = np.arange(-15.5, 2.8, 1.5); b.handrail([(x, -10.75, float(b.ground(x, -10.75))) for x in xs], h=1.05, kind="pickets", mat="paint_grey", spacing=.14, r=.02, collide=True)
    vents(b, R, [(-9.98, 0), (9.28, .1)], [(-15.7, 2.0), (-11.8, -2.0), (-7.9, 3.0), (-3.9, 1.45), (0, -2.2), (8.0, 4.6), (11.6, 1.3), (11.4, -3.6)])
    b.foot_ok(4, "glazed links with glass down to the floor slab, photo dorms/109 (court) and emap/3130 (west)")
    b.note("Hopkins Hall: retaining wall and railing of the areaway on the road side are placed from a small photograph (emap/3080, 0.5 m)."); b.note("Hopkins Hall: the lower halves of the links on the side of Smith Hall and the doors to the roof terraces are assumed.")
    return b


def west_end(b, f, dz=.0, y=1.1, z0=5.35, deep=2.4):
    """Closed end of a hall: one wide window per storey at the end of the corridor, the entrance below it."""
    u = f.u_of(0, y)
    for h in HEADS[:3]: f.put(WIDE, u, h + dz - H)
    entrance(b, f, u, z0, light=False, deep=deep)
    with f.on(u, 7.75 + dz) as p: boxlamp(p)


def corridor_end(b, f, y, rows=(0, 1, 2, 3), dz=.0):
    """End of a hall that no photograph shows: the wide window at the end of the corridor in every storey, as on the ends of Hopkins and Thomas that are known."""
    for r in rows: f.put(WIDE, f.u_of(0, y), HEADS[r] + dz - H)


def thomas():
    we = (17.5, 13.55, 9.6, 5.65, 1.7, -2.25, -6.2)
    b, w, R = hall("thomas", "Thomas Hall", ["way/51290398", "lidar/5603"], (283.01, -7.12), 90.4, rx=21.07, ry=6.74, ze=17.40, windows={0: {0: NINE, 1: NINE, 2: NINE, 3: NINE[6:]}, 2: {0: we + (-10.15, -14.1, -18.05), 1: we, 2: we, 3: (5.65, 1.7, -2.25)}})
    Ea, No, We, So = w; u = lambda x: We.u_of(x, 0)
    for x in (9.6, -6.2): entrance(b, We, u(x), 5.33)
    west_end(b, No, y=-1.1, z0=5.30, deep=0); corridor_end(b, So, 1.1)
    pipe(b, We, u(20.04), 8.5, 17.2, DK); pipe(b, Ea, Ea.u_of(.0, 0), 6.4, 17.2); pipe(b, Ea, Ea.u_of(19.9, 0), 5.1, 17.2); pipe(b, We, u(-.25), 5.1, 17.2)
    splash(b, We, (11.6, 20.2), (8.25, 10.95), (-7.55, -4.85), (-19.5, -9.05)); splash(b, Ea); splash(b, So); splash(b, No, (-2.45, .25), (1.45, 6.2)); b.foot_ok(8, "no plinth: the plaster runs down into the mulch, stained at the foot, photo dorms/109")
    lounge(b); walk(b); vents(b, R, [(-10.12, 0), (10.25, 0)], [(15.65, -5.1), (7.65, .7), (-.1, .95), (-8.2, 2.8), (-8.1, -2.6), (-12.1, -2.2), (-14.2, .7)])
    b.foot_ok(4, "tall windows of the lounge start 0.1 m above the terrace, photo harris/011")
    b.note("Thomas Hall: the corridor windows in the south end are assumed after its north end; emap/3140 shows a plain wall there with a tree before its middle. Piers and windows of the lounge's north side repeat the photographed west side.")
    return b


# ---------------------------------------------------------------------------------------------- lounge and covered walk
CAN = 8.18                                                                                                                                   # underside of the canopy
def slab(b, pts, z0, z1, strip=True, name="canopy"):
    """Thin concrete roof over a plan polygon: stained edge, brown metal strip, membrane."""
    b.poly([(x, y, z0) for x, y in pts][::-1], "concrete_smooth", tint=120); b.poly([(x, y, z1) for x, y in pts], MEM)
    for (xa, ya), (xc, yc) in zip(pts, pts[1:] + pts[:1]):
        L = float(np.hypot(xc - xa, yc - ya)); b.quad((xa, ya, z0), (xc, yc, z0), (xc, yc, z1), (xa, ya, z1), "concrete_stained", uv=[(0, -(z1 - z0)), (L, -(z1 - z0)), (L, 0), (0, 0)], tint=150)
    if strip: b.bar([(x, y, z1 + .015) for x, y in pts], .05, .06, DK, closed=True, lod=MID)


def lounge(b):
    """Glazed corner under a flat canopy round the north-west corner of Thomas Hall (photo harris/011)."""
    can = [(10.25, HY), (HX, HY), (HX, -1.3), (24.45, -1.3), (24.45, 9.61), (10.25, 9.61)]; slab(b, can, CAN, 8.42)
    x0, x1, y0, y1 = 11.62, 23.6, 1.45, 8.32; w = b.walls([(HX, y0), (x1, y0), (x1, y1), (x0, y1), (x0, HY)], z1=CAN, mat=W, closed=False, name="lounge"); E, N, Wt, So = w
    # west and north sides: broad piers with a grille at the foot, tall windows set back on both sides, slim posts between the pairs
    def bays(f, L, n, us=0):
        m = (L - .20) / n; ww = (m - .20 - (1.60 if m > 3.7 else 1.30)) / 2
        for k in range(n):
            a = us + .20 + m * k; p1 = m - .20 - 2 * ww
            for u in (a + ww / 2, a + ww + p1 + ww / 2): f.put(Window(ww - .004, 2.70, None, div_z=[.92, 2.02], mat="paint_white", frame=.05, mullion=.05, depth=.17, reveal=W, use="lobby"), u, 5.47, floor=5.3, room=5)
            with f.on(a + ww + p1 / 2, 5.52) as p: p.frame(-.63, .63, 0, .45, .03, -.02, 0, PC, lod=FINE); p.quad((-.6, -.006, .03), (.6, -.006, .03), (.6, -.006, .42), (-.6, -.006, .42), "louver", tint=150, lod=MID)
    bays(Wt, Wt.L, 3); bays(N, N.L, 2)
    # south face: corner post and a glazed field of two by three
    L = So.L; So.put(Window(1.74, 2.68, None, div_x=[.105], div_z=[.88, 2.02], mat=AL, frame=.05, mullion=.065, depth=.04, use="lobby"), .40 + .87, 5.47, floor=5.3, room=5)
    E.put(Door(1.9, 2.5, leaves=2, leaf=Leaf("g", (1,), stile=.10, kick=.25, handle="pull"), transom=.35, mat=AL, frame=.05, depth=.06, use="lobby"), 1.75, 5.30)
    # small tiled strip on the canopy against the wall
    r0, r1 = (10.32, 20.1); face(b, [(r0, 7.0, 8.45), (r1, 7.0, 8.45), (r1, HY, 8.73), (r0, HY, 8.73)], (0, .3, 1), TILE, tint=TT); face(b, [(r0, 7.0, 8.43), (r0, HY, 8.43), (r0, HY, 8.73), (r0, 7.0, 8.45)], (-1, 0, 0), TILE, tint=TT); face(b, [(r0 - .04, 6.98, 8.47), (r0 - .04, HY, 8.75), (r0 - .04, HY, 8.63), (r0 - .04, 6.98, 8.40)], (-1, 0, 0), DK, lod=FINE)
    z = 5.29; b.box(HX, 24.45, -1.3, y0, z - .5, z, "walk_concrete", skip="DL", lod=MID, bevel=0); b.collide_quad((HX, -1.3, z), (24.45, -1.3, z), (24.45, y0, z), (HX, y0, z))      # floor of the porch
    b.shadow_box(10.25, 24.45, HY, 9.6, 8.1, 8.45); b.shadow_box(HX, 24.45, -1.3, 9.6, 8.1, 8.45); b.shadow_box(x0, x1, HY, y1, 5, 8.2)


def paving(b, x0, x1, y0, y1, lift=.03, step=.9, mat="walk_concrete"):
    """Concrete that follows the drawn ground."""
    xs, ys = np.linspace(x0, x1, max(2, int(round((x1 - x0) / step)) + 1)), np.linspace(y0, y1, max(2, int(round((y1 - y0) / step)) + 1)); G = np.array([[(x, y, b.ground(x, y) + lift) for y in ys] for x in xs]); b.grid(G, mat, uv=np.stack([G[..., 0], G[..., 1]], -1), uv_done=True, lod=MID)
    for i in range(len(xs) - 1): b.collide_quad(G[i, 0], G[i + 1, 0], G[i + 1, -1], G[i, -1])


def walk(b):
    """Covered walk from the lounge to the side door of Harris Hall: flat roof on thin steel posts."""
    paving(b, 24.4, 34.95, -1.25, 1.2); paving(b, 33.05, 34.95, 1.2, 5.9)
    pts = [(24.45, -1.35), (34.93, -1.35), (34.93, 5.5), (33.0, 5.5), (33.0, 1.3), (24.45, 1.3)]; slab(b, pts, 8.12, 8.35)
    for x, y in [(x, y) for x in (25.6, 28.3, 31.0) for y in (-1.15, 1.1)] + [(33.2, -1.15), (33.2, 1.1), (33.2, 3.2), (33.2, 5.3), (34.7, -1.15)]:
        g = float(b.ground(x, y)); b.box(x - .038, x + .038, y - .038, y + .038, g - .3, 8.12, "paint_white", skip="TD", lod=MID, bevel=0); b.collide_box(x - .06, x + .06, y - .06, y + .06, g - .3, g + 2.4)
    b.shadow_box(24.45, 34.93, -1.35, 1.3, 8.12, 8.35); b.shadow_box(33.0, 34.93, 1.3, 5.5, 8.12, 8.35)
    b.note("The covered walk between Thomas and Harris Halls is known from the lidar only; its posts are assumed.")


def smith():
    left = [x for x in TEN if x < 7]
    b, w, R = hall("smith", "Smith Hall", ["way/287210916"], (217.92, -2.31), .54, dz=-3.05, ze=14.32, windows={0: {0: TEN, 1: left, 2: left, 3: [x for x in TEN if x < 3]}, 2: {r: tuple(-x for x in NINE) for r in range(4)}})
    So, Ea, No, We = w; west_end(b, We, dz=-3.05, z0=2.20); corridor_end(b, Ea, -1.1, dz=-3.05)
    splash(b, So, (8.7, 19.75)); splash(b, Ea); splash(b, No); splash(b, We, (-.25, 2.45)); b.foot_ok(8, "no plinth: the plaster runs down into the mulch, stained at the foot, photo dorms/109")
    pipe(b, No, No.u_of(.13, 0), 1.6, 14.1); pipe(b, So, So.u_of(.5, 0), 1.9, 14.1); pipe(b, So, So.u_of(-19.85, 0), 1.9, 14.1)
    vents(b, R, [(-9.4, .1), (9.82, .1)], [(-15.9, 4.2), (-12.3, -2.1), (3.5, -2.0), (7.6, -3.4), (11.9, 1.4), (12.7, -5.1), (16.0, -1.4)])
    b.note("Smith Hall: south side as Hopkins Hall (one window of it is visible in emap/3130); the east end is hidden by trees in all photographs, its corridor windows are assumed after the ends of the other two halls.")
    return b


def build(): return [hopkins(), smith(), thomas()]


if __name__ == "__main__":
    pick = [a for a in sys.argv[1:] if a[:2] != "--"]
    for f in (hopkins, smith, thomas):
        if not pick or f.__name__ in pick: f().save(budget=(30000, 6000, 1500), check="--check" in sys.argv)
