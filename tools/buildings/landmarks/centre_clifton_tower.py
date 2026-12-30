"""Clifton Tower, 1501 Clifton Road: a former Howard Johnson hotel, bought by the university in 1979 for a residence hall (closed 2014, renovated 2019). Brick painted white, five storeys, four open galleries
with black railings between two stair towers toward the road, slabs that stick out at the south-east end over entrance and balcony. Way 42562735.

Frame: x along the front to the right (south-east), y into the house, seen from Clifton Road; z height minus 280 m.
MEASURED: roof, lift tower, balcony, canopy from the lidar of 2018 (+-.1 m); walls, doors and windows of a typical floor from the floor plan the university publishes (+-.15 m);
heights of slabs, rails, doors and sills through the camera of a photograph taken from the road (+-.1 m). GUESSED: first floor toward the parking deck (only the head of one door
is seen over the parapet), north-west end and back repeat what the plan shows. Parking deck between house and road: parapet, bend, drive-in and the plane of the deck from the lidar
(+-.1 m), arches, sign and lamps from the photograph; the deck covers the drawn ground, which sinks toward the walls.
Roof: aerial photographs of 2021, 2023, 2025 (white membrane, vents, drains, all in roofs/clifton-tower.json)."""
import os, sys
sys.path.insert(0, os.environ.get("EMORY_KIT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit.mesh import prism_mesh
from centre_hospital import level, rect
from _rsph_parts import drape, level as ground
from shapely.geometry import LineString, Point
import numpy as np

BRICK, CREAM, SLAB, BLACK, DARK, BLUE, METAL, ROOFING = "brick_whitewash", "stucco_sand", "stucco_bright", "paint_black", "paint_charcoal", "paint_navy", "paint_white", "roof_tpo"
WB, WS, WC, WM = 225, 190, 128, 100      # tints: brick, smooth concrete, wall of the rooms, coping
XL, TL, TR, XR, YF, YG, YT, YW, YB = -1.25, 4.88, 31.75, 37.7, -.65, 2.40, 2.65, 4.09, 19.3      # towers, gallery edge, back of the towers, wall of the rooms, back
F = [21.0, 23.80, 26.51, 29.22, 31.93]; ROOF, RIM, LIFT, LOFT, BASE = 34.72, 34.95, 36.26, 36.12, 20.2
DOORS, WINS = (3.63, 9.67, 17.36, 25.07, 32.79), (5.34, 7.96, 13.08, 15.72, 20.78, 23.44, 28.49, 31.23)
BACK, ENDS = (4.73, 8.59, 12.45, 16.31, 20.17, 24.02, 27.88, 31.74), (6.72, 16.69)

GAL = Window(1.2, 1.44, Sash(3, 2, 1, stile=.04, rail=.04), depth=.09, frame=.05, mat="paint_white", use="bedroom")
LOW = Window(1.2, 1.18, Sash(1, 1, 1, stile=.045, rail=.045), depth=.09, frame=.05, mat="paint_white", use="lobby")
ROOM = Window(1.0, 1.32, Sash(1, 1, 1, stile=.045, rail=.045), depth=.10, frame=.05, mat="paint_white", use="bedroom")
SLOT = Window(.56, 1.26, Fixed(1, 1, .04), depth=.10, frame=.04, mat="paint_white", use="stair")
DOOR = Door(.95, 2.07, leaves=1, leaf=Leaf("p", (), handle="lever", closer=False), mat=DARK, depth=.08, mark=False, reader=False, use="bedroom")


def rooms(f, us, zs):
    """Bedroom windows with the grille of the air conditioner under each of them."""
    f.grid(ROOM, [z + 1.17 for z in zs], us)
    for u in us:
        for z in zs:
            with f.on(u, z + .55) as p: p.box(-.5, .5, -.035, 0, 0, .52, "louver", skip="b", lod=FINE); p.box(-.5, .5, -.03, 0, 0, .52, "metal_taupe_light", skip="b", lod=(1,))


def shell(b):
    """White brick: both towers, the ends and the back; the wall of the rooms behind the galleries."""
    w = b.walls([(TR, YT), (TR, YF), (XR, YF), (XR, YB), (XL, YB), (XL, YF), (TL, YF), (TL, YT)], RIM, BASE, mat=BRICK, closed=False, name="white brick", tint=WB, inner=ROOFING, thick=.22); se, nw, bk = w[2], w[4], w[3]
    up = F[1:]; rooms(se, [y - YF for y in ENDS], up); rooms(nw, [YB - y for y in ENDS], up); rooms(bk, [XR - x for x in BACK], up)
    se.grid(SLOT, [z + 1.3 for z in up[:3]], [3.5 - YF]); nw.grid(SLOT, [z + 1.3 for z in up], [YB - 3.5])
    se.put(Door(.95, 2.07, leaves=1, leaf=Leaf("g", (), handle="lever"), mat="paint_white", depth=.1, mark=False, reader=False, use="lobby"), 4.4 - YF, F[4])
    # entrance under the long canopy: dark glazed doors, as the photograph shows them
    lf = Leaf("g", (), stile=.07, handle="long"); se.put(Curtain(3.0, 2.62, [.2, .5, .8], [.83], mat="metal_panel_dark", glass="glass_curtain", cap=(.06, .05), hcap=(.06, .05), depth=.12, use="lobby", doors={1: lf, 2: lf}), 10.8 - YF, ENTRY, floor=ENTRY)
    # wall of the rooms, with the back of the towers
    c = b.walls([(TL, YT), (1.75, YT), (1.75, YW), (33.84, YW), (33.84, YT), (TR, YT)], ROOF - .4, BASE, mat=CREAM, closed=False, name="gallery wall", tint=WC); g = c[2]; u = lambda x: x - 1.75
    g.grid(GAL, [z + .64 for z in up], [u(x) for x in WINS]); [g.put(DOOR, u(x), z) for x in DOORS for z in up]
    for z in up:
        for x in WINS:
            with g.on(u(x), z + .08) as p: p.box(-.53, .53, -.05, 0, 0, .42, "paint_cream", skip="b", lod=FINE)
    g.put(Door(1.75, 2.13, leaves=2, leaf=Leaf("g", (), handle="bar"), mat="metal_panel_dark", depth=.1, use="lobby"), u(26.6), GROUND); g.grid(LOW, [22.1], [u(x) for x in WINS if abs(x - 26.6) > 3])
    # lift tower above the roof
    b.walls(rect(TR, XR, YF, 3.9), LIFT, ROOF, mat=BRICK, name="lift tower", tint=WB, inner=ROOFING, thick=.22, collide=False); level(b, rect(TR + .2, XR - .2, YF + .2, 3.7), LOFT, ROOFING)
    # the edges of the floors: smooth bands in the brick (open brown and white until 2019, now all of it is painted over), and the light metal round the top of the walls
    for z in up: w.band(z - .32, P.band(.012, .32), SLAB, lod=FINE, tint=WS)
    cope = Profile(0, -.36).to(.022, -.36).to(.022, -.28).to(.045, -.28).to(.045, .02).to(-.26, .0).to(-.26, -.10)
    b.sweep([(XR, 3.92), (XR, YB), (XL, YB), (XL, YF), (TL, YF), (TL, YG), (TR, YG)], cope, METAL, z=RIM, tint=WM, bevel=0, caps=False); b.sweep(rect(TR, XR, YF, 3.9), cope, METAL, z=LIFT, closed=True, tint=WM, bevel=0)
    b.shadow(*prism_mesh(np.array([(XL, YF), (TL, YF), (TL, YW), (TR, YW), (TR, YF), (XR, YF), (XR, YB), (XL, YB)]), BASE, ROOF)); b.shadow(*prism_mesh(np.array(rect(TR, XR, YF, 3.9)), ROOF, LIFT))


def slabs(b):
    """Galleries with their railings, roof, balcony and canopy at the south-east end."""
    G = [(TL, YG), (TR, YG), (TR, YT), (33.84, YT), (33.84, YW), (1.75, YW), (1.75, YT), (TL, YT)]
    for z in F[1:]:
        b.deck(G, z - .34, z, SLAB, top="concrete_smooth", under=SLAB, collide=False); b.shadow(*prism_mesh(np.array(rect(TL, TR, YG, YW)), z - .34, z))
        b.handrail([(TL, YG + .09, z), (TR, YG + .09, z)], h=1.03, kind="pickets", mat=BLACK, post=1.68, spacing=.125, n=(4, 3, 0), flange=False)
        for x in np.arange(TL + .2, TR, .42): b.quad((x - .022, YG + .06, z + .06), (x + .022, YG + .06, z + .06), (x + .022, YG + .06, z + 1.0), (x - .022, YG + .06, z + 1.0), BLACK, lod=(1,))   # the railings, thinned out
        b.quad((TL, YG + .055, z + .95), (TR, YG + .055, z + .95), (TR, YG + .055, z + 1.03), (TL, YG + .055, z + 1.03), BLACK, lod=(1, 2))
    b.box(TL, TR, YG, YW + .05, ROOF - .42, ROOF + .02, SLAB, lod=ALL); b.box(TL, TR, YG, YG + .2, ROOF + .02, RIM, ROOFING, skip="b", lod=MID); b.shadow(*prism_mesh(np.array(rect(TL, TR, YG, YW)), ROOF - .4, ROOF))
    level(b, [(XL + .2, YF + .2), (TL - .2, YF + .2), (TL - .2, YG + .2), (TR, YG + .2), (TR, 3.9), (XR - .2, 3.9), (XR - .2, YB - .2), (XL + .2, YB - .2)], ROOF, ROOFING)
    for y0, y1, x1, z0, z1 in ((3.7, 17.4, 39.65, 23.80, 24.08), (3.15, 8.2, 39.55, 31.62, 31.93), (2.7, 8.4, 39.6, 34.36, 34.66)):
        r = rect(XR, x1, y0, y1); b.deck(r, z0, z1, SLAB, under=SLAB, collide=False); b.shadow(*prism_mesh(np.array(r), z0, z1))
    b.handrail([(XR, 3.23, 31.93), (39.47, 3.23, 31.93), (39.47, 8.12, 31.93), (XR, 8.12, 31.93)], h=1.06, kind="pickets", mat=BLACK, post=1.7, spacing=.125, n=(4, 3, 0), flange=False)
    for y in (6.0, 10.8, 15.4): b.mark("light", 38.8, y, 23.74, light="spot")


def walks(b):
    """Concrete walk under the lowest gallery and the level place before the entrance, both flush with the drawn ground at their outer edges."""
    A, B_, C, D = (TL, 1.3, 21.19), (TR, 1.3, 20.88), (TR, YW, 21.00), (TL, YW, 21.36)
    for q in ((A, B_, C, D), ((XR, 8.9, ENTRY), (39.3, 8.9, ENTRY), (39.3, 12.7, ENTRY), (XR, 12.7, ENTRY)), ((39.3, 8.9, ENTRY), (40.5, 8.9, 20.74), (40.5, 12.7, 20.74), (39.3, 12.7, ENTRY))):
        b.quad(*q, "walk_concrete", lod=MID); b.collide_quad(*q); b.paving.append(np.round(b.campus(np.array([p[:2] for p in q])), 2).tolist())
    b.quad((TL, 1.3, 20.9), (TR, 1.3, 20.6), B_, A, "walk_concrete", lod=FINE)
    for y, s in ((8.9, 1), (12.7, -1)): p = [(XR, y, 20.6), (40.5, y, 20.6), (40.5, y, 20.74), (39.3, y, ENTRY), (XR, y, ENTRY)]; b.poly(p if s > 0 else p[::-1], "walk_concrete", lod=FINE)


def flat_arch(w, h, rise, n=6):
    """Outline of an opening with a flat arch, the same in every stage."""
    r = (w * w / 4 + rise * rise) / 2 / rise; a = np.arcsin(w / 2 / r); return [(-w / 2, 0), (w / 2, 0)] + [(float(r * np.sin(t)), float(h - r + r * np.cos(t))) for t in np.linspace(a, -a, n + 1)]


def lamp(b, x, y, z, h):
    """Aluminium post with a lantern under a flat round hat."""
    b.box(x - .16, x + .16, y - .13, y + .13, z, z + .06, "aluminium", skip="D", lod=FINE); b.pipe([(x, y, z + .05), (x, y, z + h - .55)], .055, "aluminium", n=(8, 4, 0))
    with b.at(x, y, z + h - .57) as p: p.revolve(Profile(.055, 0).to(.09, .12).to(.10, .22), "aluminium", n=(10, 0, 0), caps=False); p.revolve(Profile(.10, .22).to(.17, .5), "lamp_glow", n=(10, 0, 0), caps=False); p.revolve(Profile(.37, .5).to(.37, .52).to(.10, .57), "bronze_dark", n=(14, 6, 0))


def podium(b):
    """The parking deck before the house: white walls with flat arches toward the road, the bend with the drive-in below, the wall that falls with the drive; and the deck itself, level where the drawn ground sinks toward the walls.
    All lines from the lidar points of the parapet, checked by laying them over the photograph from the road."""
    y0, x1, xl, z0, top = -16.9, 40.05, -4.6, 17.0, 21.6; bend, joint = (x1, -8.35), (44.3, -1.37); run = dict(z0=z0, mat=SLAB, closed=False, tint=WS, thrift=True)
    w = b.walls([(xl, y0), (x1, y0), bend, joint], top, name="parking deck", **run); f, r, g = w[0], w[1], w[2]
    for k in range(10):
        x, zb, zc = 38.6 - 2.64 * k, 18.9 if k == 0 else 18.6, 19.95 - .047 * k; f.put(Panel(2.2, zc - zb, "shadow_void", depth=.28, shape=flat_arch(2.2, zc - zb, .34, 8)), x - xl, zb)
    for y in (-15.95, -14.85): r.put(Panel(.72, 1.05, "shadow_void", depth=.28, shape=flat_arch(.72, 1.05, .2, 5)), y - y0, 18.8)
    g.put(Panel(6.6, 2.75, "shadow_void", depth=1.2), 3.45, 17.35)             # the drive goes in under the bend and turns left there
    with g.on(3.9, 20.45) as p:
        p.box(-1.65, 1.65, -.04, 0, 0, .62, BLUE, skip="b", lod=MID); p.letters("PERMIT PARKING ONLY", .17, "paint_white", z=.34, y=-.045, font="DejaVu Sans", weight="bold"); p.letters("Clearance 6'-6\"", .15, "paint_white", z=.09, y=-.045, font="DejaVu Sans", weight="bold")
    with g.on(7.75, 20.55) as p: p.box(-.27, .27, -.02, 0, 0, .8, "paint_signal_red", skip="b", lod=MID)                                             # connections for the fire engine, and their sign
    for u in (7.62, 7.95):
        with g.on(u, 18.95) as p: p.pipe([(0, 0, 0), (0, -.24, 0)], .09, "paint_signal_red", n=(8, 0, 0))
    # behind the walls: their inner faces, the cap with a groove under it
    tops = [(45.6, .75, 21.33), (47.15, 3.35, 20.9), (48.3, 5.25, 20.55), (49.6, 6.75, 20.4), (51.2, 7.3, 20.25), (53.1, 7.0, 20.05), (54.4, 5.9, 19.95)]; line = [joint] + [q[:2] for q in tops]; zs = [top] + [q[2] for q in tops]; T_ = .3
    q = np.array([(xl, y0), (x1, y0), bend] + line, float); d = np.diff(q, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; n = np.c_[-d[:, 1], d[:, 0]]; m = np.vstack([n[:1], n[:-1] + n[1:], n[-1:]]); m /= np.r_[1, (m[1:-1] ** 2).sum(1) / 2, 1][:, None]; inn = q + m * T_; zt = np.r_[[top] * 3, zs]
    for i in range(len(q) - 1):
        lo = [top - 1.6 if i < 3 else z - 1.6 for z in (zt[i], zt[i + 1])]; b.quad((*inn[i + 1], lo[1]), (*inn[i], lo[0]), (*inn[i], zt[i]), (*inn[i + 1], zt[i + 1]), SLAB, tint=WS, lod=MID)
        if i > 2: b.quad((*q[i], 17.6), (*q[i + 1], 17.6), (*q[i + 1], zt[i + 1]), (*q[i], zt[i]), SLAB, tint=WS); b.collide_quad((*q[i], 17.6), (*q[i + 1], 17.6), (*q[i + 1], zt[i + 1]), (*q[i], zt[i]))
        b.collide_quad((*inn[i + 1], lo[1]), (*inn[i], lo[0]), (*inn[i], zt[i]), (*inn[i + 1], zt[i + 1]))
    b.quad((*q[-1], 17.6), (*inn[-1], 17.6), (*inn[-1], zt[-1]), (*q[-1], zt[-1]), SLAB, tint=WS, lod=MID); b.quad((*inn[0], z0), (*q[0], z0), (*q[0], top), (*inn[0], top), SLAB, tint=WS, lod=MID)
    b.sweep(np.c_[q, zt], Profile(0, -.19).to(.012, -.17).to(.012, .06).to(-T_ - .012, .06).to(-T_ - .012, -.1), SLAB, tint=WS, bevel=0, min_out=(0, 0, 0), tol=(0, .03, .1))
    for x in np.arange(-1.0, 38, 4.4): b.box(x - .008, x + .008, y0 - .004, y0, 20.2, top - .2, "concrete_smooth", skip="b", lod=FINE)
    for i in range(len(q) - 1): b.shadow([(*q[i], 17.6), (*q[i + 1], 17.6), (*q[i + 1], zt[i + 1]), (*q[i], zt[i]), (*inn[i], 17.6), (*inn[i + 1], 17.6), (*inn[i + 1], zt[i + 1]), (*inn[i], zt[i])], [(0, 1, 2), (0, 2, 3), (5, 4, 7), (5, 7, 6), (3, 2, 6), (3, 6, 7)])
    for x in (38.6, 27.25): lamp(b, x, y0 + .15, top + .06, 2.92)
    lamp(b, 34.9, -2.2, DECK(34.9, -2.2) + .05, 4.1)
    # the deck: a plane through 3200 points of the lidar (+-.03 m); beyond the joint it falls with the drive
    L = LineString(inn[3:]); along = [0, 1.0, 3.0, 5.3, 7.4, 9.1, 10.9, 13.0, L.length + 1]; zd = [20.66, 20.56, 20.47, 20.3, 20.15, 19.97, 19.72, 19.3, 19.0]
    def up(x, y): t = L.project(Point(x, y)); return DECK(x, y) + .05 if t <= 0 else min(DECK(x, y) + .05, float(np.interp(t, along, zd)) + .03)
    I = [tuple(v) for v in inn]; bay = [(xl + .1, y0 + .3), *I[1:4], (38.2, 1.0), (38.2, -.7), (TR, -.7), (TR, 1.3), (TL, 1.3), (TL, -.7), (XL, -.7), (xl + .1, -.7)]; drive = I[3:8] + [(50.4, 8.9), (48.0, 8.2), (46.4, 6.3), (43.2, 1.3), (38.2, 1.0)]
    for r, m, t in ((bay, "concrete_white", PAVE), (drive, "concrete_walk", 128)): drape(b, r, m, up=up, step=2.2, hem=.12, walk=True, tint=t); b.paving.append(np.round(b.campus(np.array(r)), 2).tolist())
    far = [(xl + .3, y0 + .3), (x1 - .3, y0 + .3), (x1 - .3, -8.2), (43.6, -1.6), (31.75, -1.6), (4.9, -1.6), (xl + .3, -5)]; b.poly([(x, y, DECK(x, y) + .14) for x, y in far], "concrete_white", tint=PAVE, lod=(2,))
    flat = lambda x0, x1, y0, y1, m, **k: b.quad(*[(x, y, max(up(x, y), ground(b, x, y) + .04) + .035) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], m, **k)
    for i in range(9): flat(7.525 + 2.85 * i - .05, 7.525 + 2.85 * i + .05, -3.0, 1.25, "paint_white", lod=FINE)                              # bays: cars stand in two rows on every aerial photograph
    for i in range(14): flat(3.0 + 2.68 * i - .05, 3.0 + 2.68 * i + .05, y0 + .4, -11.6, "paint_white", lod=FINE)
    for x in (23.2, 28.9): flat(x - .62, x + .62, -2.7, -1.46, "paint_bluegrey", tint=190, lod=MID)                                       # the blue squares of two bays
    # places for cars (meta.cars; tools/props/place.py fills two of five, from the front of the list): first those that held one in October 2025. The two blue bays stay free
    row = lambda n: (8.95 + 2.85 * n, -1.35, 1) if n < 8 else (4.34 + 2.68 * (n - 8), -14.0, -1)
    for x, y, s in map(row, (2, 3, 17, 4, 18, 20, 16, 11, 0, 13, 9, 19, 6, 15, 1, 12, 8, 14, 10)): t, e = b.campus(np.array([x, y])), b.R.T @ np.array([0.0, s]); b.cars.append([*np.round(t, 2).tolist(), round(up(x, y), 2), round(float(np.degrees(np.arctan2(*e)) % 360), 1)])


def DECK(x, y): return 21.1148 - .0094 * x + .0280 * y


PAVE = 110


def details(b, w0=XL):
    """Round vents and lamps on the left tower, flue, name on the right tower, gallery lamps."""
    for z in (23.45, 26.2, 28.95, 31.7, 34.4):
        for r, d, m in ((.37, .10, "aluminium"), (.30, .42, "aluminium"), (.36, .30, "aluminium")): b.pipe([(1.65, YF, z), (1.65, YF - d, z)], r, m, n=(16, 8, 0), lod=MID if d > .4 else FINE)
    for z in (28.25, 27.75, 30.95, 33.7, 33.2):                                     # small white hoods over vents, as many as the photograph shows
        with b.at(TL, .45, z, rot=90) as p: p.quad((-.09, -.15, 0), (.09, -.15, 0), (.05, 0, .2), (-.05, 0, .2), "paint_white", lod=FINE); p.poly([(-.09, -.15, 0), (-.05, 0, .2), (-.09, 0, 0)], "paint_white", lod=FINE); p.poly([(.09, -.15, 0), (.09, 0, 0), (.05, 0, .2)], "paint_white", lod=FINE); p.quad((-.09, 0, 0), (.09, 0, 0), (.09, -.15, 0), (-.09, -.15, 0), "shadow_void", lod=FINE)
    with b.at(32.35, YF, 22.75) as p:                        # name beside the lift, small and blue as in the photograph
        p.box(-.42, .42, -.03, 0, 0, .86, BLUE, skip="b", lod=MID); p.letters("Clifton Tower", .085, "paint_white", z=.60, y=-.034); p.letters("Residential", .085, "paint_white", z=.44, y=-.034); p.letters("1501 Clifton Road", .055, "paint_white", z=.17, y=-.034)
    for z in F[1:]:
        for x in (9.0, 16.6, 24.3, 30.4): b.box(x - .13, x + .13, YW - .11, YW, z + 2.16, z + 2.32, "paint_cream", lod=FINE)
    for x in (6.6, 14.4, 22.1, 29.6):
        for z in F[1:]: b.box(x - .6, x + .6, 3.1, 3.22, z - .39, z - .34, "paint_white", lod=FINE)


def build():
    global ENTRY, GROUND
    b = Building("clifton-tower", "Clifton Tower", osm=["way/42562735"], origin=(168.51, 777.44), angle=-45.79052, floors=tuple(F)); b.thrift = "far"
    ENTRY, GROUND = 20.86, 21.07
    shell(b); slabs(b); walks(b); podium(b); details(b)
    b.note("First floor of Clifton Tower toward the parking deck: only the head of one door is visible in a photograph; windows and the glazed door there are guessed. North-west end and back after the published floor plan of a typical floor, not seen in a photograph.")
    b.note("Parking deck before Clifton Tower: walls, arches and drive-in after two photographs and the lidar; what lies under the deck is only dark; the painted bays follow the two rows of cars in the aerial photographs, the cars themselves are left out.")
    return b


if __name__ == "__main__": build().save(budget=(60000, 9000, 1800), check="--check" in sys.argv)
