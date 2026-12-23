"""Clifton Tower, 1501 Clifton Road: a former Howard Johnson hotel, bought by the university in 1979 for a residence hall (closed 2014, renovated 2019). Brick painted white, five storeys, four open galleries
with black railings between two stair towers toward the road, slabs that stick out at the south-east end over entrance and balcony. Way 42562735.

Frame: x along the front to the right (south-east), y into the house, seen from Clifton Road; z height minus 280 m.
MEASURED: roof, lift tower, balcony, canopy from the lidar of 2018 (+-.1 m); walls, doors and windows of a typical floor from the floor plan the university publishes (+-.15 m);
heights of slabs, rails, doors and sills through the camera of a photograph taken from the road (+-.1 m). GUESSED: first floor toward the parking deck (only the head of one door
is seen over the parapet), north-west end and back repeat what the plan shows. Of the parking deck between house and road only the front with its arches is built (lidar line of the
parapet, arches from the photograph): behind it the drawn ground slopes where the real deck is level."""
import os, sys
sys.path.insert(0, os.environ.get("EMORY_KIT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from kit.mesh import prism_mesh
from centre_hospital import level, rect
import numpy as np

BRICK, CREAM, SLAB, BLACK, DARK, BLUE = "brick_white", "stucco_cream", "stucco_white", "paint_black", "paint_charcoal", "paint_navy"
XL, TL, TR, XR, YF, YG, YT, YW, YB = -1.25, 4.88, 31.75, 37.7, -.65, 2.40, 2.65, 4.09, 19.3      # towers, gallery edge, back of the towers, wall of the rooms, back
F = [21.0, 23.80, 26.51, 29.22, 31.93]; ROOF, RIM, LIFT, BASE = 34.72, 34.95, 36.17, 20.2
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
    w = b.walls([(TR, YT), (TR, YF), (XR, YF), (XR, YB), (XL, YB), (XL, YF), (TL, YF), (TL, YT)], RIM, BASE, mat=BRICK, closed=False, name="white brick", tint=172, inner=BRICK, thick=.22); se, nw, bk = w[2], w[4], w[3]
    up = F[1:]; rooms(se, [y - YF for y in ENDS], up); rooms(nw, [YB - y for y in ENDS], up); rooms(bk, [XR - x for x in BACK], up)
    se.grid(SLOT, [z + 1.3 for z in up[:3]], [3.5 - YF]); nw.grid(SLOT, [z + 1.3 for z in up], [YB - 3.5])
    se.put(Door(.95, 2.07, leaves=1, leaf=Leaf("g", (), handle="lever"), mat="paint_white", depth=.1, mark=False, reader=False, use="lobby"), 4.4 - YF, F[4])
    # entrance under the long canopy: dark glazed doors, as the photograph shows them
    lf = Leaf("g", (), stile=.07, handle="long"); se.put(Curtain(3.0, 2.62, [.2, .5, .8], [.83], mat="metal_panel_dark", glass="glass_curtain", cap=(.06, .05), hcap=(.06, .05), depth=.12, use="lobby", doors={1: lf, 2: lf}), 10.8 - YF, ENTRY, floor=ENTRY)
    # wall of the rooms, with the back of the towers
    c = b.walls([(TL, YT), (1.75, YT), (1.75, YW), (33.84, YW), (33.84, YT), (TR, YT)], ROOF - .4, BASE, mat=CREAM, closed=False, name="gallery wall", tint=196); g = c[2]; u = lambda x: x - 1.75
    g.grid(GAL, [z + .64 for z in up], [u(x) for x in WINS]); [g.put(DOOR, u(x), z) for x in DOORS for z in up]
    for z in up:
        for x in WINS:
            with g.on(u(x), z + .08) as p: p.box(-.53, .53, -.05, 0, 0, .42, "paint_cream", skip="b", lod=FINE)
    g.put(Door(1.75, 2.13, leaves=2, leaf=Leaf("g", (), handle="bar"), mat="metal_panel_dark", depth=.1, use="lobby"), u(26.6), GROUND); g.grid(LOW, [22.1], [u(x) for x in WINS if abs(x - 26.6) > 3])
    # lift tower above the roof
    t = b.walls(rect(TR, XR, YF, 3.9), LIFT, ROOF, mat=BRICK, name="lift tower", tint=172, inner=BRICK, thick=.22, collide=False); level(b, rect(TR + .2, XR - .2, YF + .2, 3.7), LIFT - .18, "roof_membrane")
    b.shadow(*prism_mesh(np.array([(XL, YF), (TL, YF), (TL, YW), (TR, YW), (TR, YF), (XR, YF), (XR, YB), (XL, YB)]), BASE, ROOF)); b.shadow(*prism_mesh(np.array(rect(TR, XR, YF, 3.9)), ROOF, LIFT))


def slabs(b):
    """Galleries with their railings, roof, balcony and canopy at the south-east end."""
    G = [(TL, YG), (TR, YG), (TR, YT), (33.84, YT), (33.84, YW), (1.75, YW), (1.75, YT), (TL, YT)]
    for z in F[1:]:
        b.deck(G, z - .34, z, SLAB, top="concrete_smooth", under=SLAB, collide=False); b.shadow(*prism_mesh(np.array(rect(TL, TR, YG, YW)), z - .34, z))
        b.handrail([(TL, YG + .09, z), (TR, YG + .09, z)], h=1.03, kind="pickets", mat=BLACK, post=1.68, spacing=.125, n=(4, 3, 0), flange=False)
        for x in np.arange(TL + .2, TR, .42): b.quad((x - .022, YG + .06, z + .06), (x + .022, YG + .06, z + .06), (x + .022, YG + .06, z + 1.0), (x - .022, YG + .06, z + 1.0), BLACK, lod=(1,))   # the railings, thinned out
        b.quad((TL, YG + .055, z + .95), (TR, YG + .055, z + .95), (TR, YG + .055, z + 1.03), (TL, YG + .055, z + 1.03), BLACK, lod=(1, 2))
    b.box(TL, TR, YG, YW + .05, ROOF - .42, ROOF + .02, SLAB, lod=ALL); b.box(TL, TR, YG, YG + .2, ROOF + .02, RIM, SLAB, skip="b", lod=MID); b.shadow(*prism_mesh(np.array(rect(TL, TR, YG, YW)), ROOF - .4, ROOF))
    level(b, [(XL + .2, YF + .2), (TL - .2, YF + .2), (TL - .2, YG + .2), (TR, YG + .2), (TR, 3.9), (XR - .2, 3.9), (XR - .2, YB - .2), (XL + .2, YB - .2)], ROOF, "roof_membrane")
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


def podium(b):
    """Front of the parking deck toward the road: a white wall with flat arches, its parapet, and the drive-in round the corner. What lies behind it is dark; the deck itself is the drawn ground."""
    y0, x1, xl, z0, top = -16.9, 40.3, -4.6, 17.0, 21.6; w = b.walls([(xl, y0), (x1, y0), (x1, -5.2)], top, z0, mat=SLAB, closed=False, name="parking deck", tint=165, thrift=True); f, r = w[0], w[1]
    for k in range(10):
        x, zb, zc = 38.6 - 2.64 * k, 18.9 if k == 0 else 18.6, 19.95 - .047 * k; f.put(Panel(2.2, zc - zb, "shadow_void", depth=.28, shape=flat_arch(2.2, zc - zb, .34, 8)), x - xl, zb)
        b.box(x - 1.33, x - 1.31, y0 - .004, y0, zc + .3, top - .2, "concrete_smooth", skip="b", lod=FINE)
    for y in (-15.95, -14.85): r.put(Panel(.72, 1.05, "shadow_void", depth=.28, shape=flat_arch(.72, 1.05, .2, 5)), y - y0, 18.8)
    r.put(Panel(5.4, 2.3, "shadow_void", depth=.28), -10.6 - y0, 17.7)
    with r.on(-10.4 - y0, 20.42) as p:
        p.box(-1.65, 1.65, -.04, 0, 0, .62, BLUE, skip="b", lod=MID); p.letters("PERMIT PARKING ONLY", .17, "paint_white", z=.34, y=-.045, font="DejaVu Sans", weight="bold"); p.letters("Clearance 6'-6\"", .15, "paint_white", z=.09, y=-.045, font="DejaVu Sans", weight="bold")
    b.quad((x1 - .3, y0 + .3, z0), (xl, y0 + .3, z0), (xl, y0 + .3, top), (x1 - .3, y0 + .3, top), SLAB, lod=MID); b.quad((x1 - .3, -5.2, z0), (x1 - .3, y0 + .3, z0), (x1 - .3, y0 + .3, top), (x1 - .3, -5.2, top), SLAB, lod=MID)
    b.quad((x1, -5.2, z0), (x1 - .3, -5.2, z0), (x1 - .3, -5.2, top), (x1, -5.2, top), SLAB, lod=MID); b.box(xl, x1 + .03, y0 - .03, y0 + .33, top - .02, top + .08, SLAB, lod=MID); b.box(x1 - .33, x1 + .03, y0 + .33, -5.17, top - .02, top + .08, SLAB, lod=MID)
    b.shadow(*prism_mesh(np.array(rect(xl, x1, y0, y0 + .3)), z0, top)); b.shadow(*prism_mesh(np.array(rect(x1 - .3, x1, y0, -5.2)), z0, top))
    for x in (38.2, 27.3): b.pipe([(x, y0 + .15, top), (x, y0 + .15, top + 2.6)], .055, "aluminium", n=(8, 4, 0)); b.pipe([(x, y0 + .15, top + 2.6), (x, y0 + .15, top + 2.68)], .26, "bronze_dark", n=(12, 6, 0)); b.pipe([(x, y0 + .15, top + 2.42), (x, y0 + .15, top + 2.6)], .15, "lamp_glow", n=(10, 0, 0), lod=FINE)


def details(b, w0=XL):
    """Round vents and lamps on the left tower, flue, name on the right tower, gallery lamps."""
    for z in (23.45, 26.2, 28.95, 31.7, 34.4):
        for r, d, m in ((.37, .10, "aluminium"), (.30, .42, "aluminium"), (.36, .30, "aluminium")): b.pipe([(1.65, YF, z), (1.65, YF - d, z)], r, m, n=(16, 8, 0), lod=MID if d > .4 else FINE)
    b.pipe([(6.1, 6.2, ROOF), (6.1, 6.2, 36.5)], .24, "aluminium", n=(14, 8, 4), lod=ALL); b.pipe([(6.1, 6.2, 36.5), (6.1, 6.2, 36.95)], .32, "aluminium", n=(14, 8, 0))
    for z in (24.6, 27.3, 30.0, 32.7): b.box(TL, TL + .16, .35, .55, z, z + .16, "paint_white", lod=FINE)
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
    b.note("Parking deck before Clifton Tower: only its white front with the flat arches and the drive-in is modelled, after two photographs; behind it the drawn ground slopes where the real deck is level, and the yard at the drive-in is simplified.")
    return b


if __name__ == "__main__": build().save(budget=(30000, 5000, 1200), check="--check" in sys.argv)
