"""Open footbridge with a roof, eight metres above the lane between the Gambrell Parking Deck and the North Decatur Building (OSM way 41169866).

MEASURED. Axis, width, roof heights: lidar of 2023. Everything else: three photographs of the police station (northdecatur/002 from the south-west, 005 toward the house, 006 toward the deck)
whose cameras were fitted together (1.7 px): two plate girders 0.68 m deep with a stiffener at every post, seven pairs of posts 2.61 m apart, railings of a thick and seven thin tubes, mats, plastered
ceiling box with six round lamps, white eaves, lintel and sign at the deck, glass on both sides of the last bay, front with the door. Roof with white edges and a grey trough: aerial picture.
SEEN: colours, yellow signs, rust at the feet of the railing, switch box, turn of the railing at the deck. GUESSED: underside between the girders (cross beams, metal deck), thickness of the webs, joint plate at the deck.
The floor falls by 0.22 m to the deck, so that it meets the parking level of the game (20.40 m) and the floor of the house (20.62 m); the real one falls by about half of that.

Frame: x = 0 at the face of the house, negative toward the deck, y to the north, heights above 280 m."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _skyways import *
from kit.mesh import box_mesh

b = Building("decatur-footbridge", "Footbridge Gambrell Deck - North Decatur Building", osm=("way/41169866",), origin=(558.35, -27.708), angle=2.43); b.services = None; stand(b)
b.foot_ok(7, "a bridge between two houses: nothing of it stands on the ground"); b.foot_ok(12, "a bridge between two houses: it needs no strip of ground")
HOUSE, DECK, X0, X1 = 20.62, 20.40, -16.40, .19                                                     # floor at both ends; ends of the model: wall of the deck, wall of the house
fl = lambda x: HOUSE + (HOUSE - DECK) / 16.35 * np.maximum(np.asarray(x, float), -16.35)            # floor; railings and girders follow it
ro = lambda x: HOUSE + .08 / 16.35 * np.maximum(np.asarray(x, float), -16.35)                       # what everything above two metres follows
POST = np.array([-16.36, -13.76, -11.15, -8.54, -5.93, -3.32, -1.41]); CONC, CEIL, MAT = "road_concrete", "plaster_ceiling", "roof_metal_dark"


def lift(P, h): P = np.array(P, float); P[:, 2] += h(P[:, 0]); return P
def beam(ring, x0, x1, mat, h=fl, caps=True, **kw): P_, I = prism_x(ring, x0, x1, caps); b.tris(lift(P_, h), I, mat, crease=8, **kw)          # cross section (y, z) drawn out along the bridge
def skin(line, x0, x1, mat, h=fl, **kw): """Open cross section; its outside lies on the left when one looks along it with y to the right."""; q = np.asarray(line, float); G = np.stack([np.c_[np.full(len(q), x), q[:, 0], q[:, 1] + h(x)] for x in (x0, x1)]); b.grid(G, mat, sharp_v=range(1, len(q) - 1), **kw)
def bar(x0, x1, y0, y1, z0, z1, mat, h=fl, **kw): b.box(x0, x1, y0, y1, z0 + float(h((x0 + x1) / 2)), z1 + float(h((x0 + x1) / 2)), mat, bevel=kw.pop("bevel", 0), **kw)
def flip(line, s): """The same cross section on the other side of the bridge."""; return line if s < 0 else [(-y, z) for y, z in line[::-1]]


# ------------------------------------------------ girders: top flange, web, bottom flange
# The packer takes upright faces of one plane that together are 2.4 m high for the wall of a house and shades all small faces beside it like its sills (convert.mjs, parentWalls). Posts, girders and
# eaves of this open bridge are none: hence the inner faces of the webs and the eaves lean by seven degrees, posts, frames and panes are turned by three (2 mm at a post), which nobody sees, and
# the mats have slanting texture axes. .cache/shots/bridges/v7/walls.py lists what the packer would take for a wall: only the front with the door.
TURN = 3.0
def tee(yc, zt, zb, w, tf, tw, lean=0.0): a, c, e, q = w / 2, tw / 2, max(lean, 0), min(lean, 0); return [(yc - a, zb), (yc + a, zb), (yc + a, zb + tf), (yc + c + e, zb + tf), (yc + c, zt - tf), (yc + a, zt - tf), (yc + a, zt), (yc - a, zt), (yc - a, zt - tf), (yc - c, zt - tf), (yc - c + q, zb + tf), (yc - a, zb + tf)]
for s in (-1, 1):
    beam(tee(s * 1.446, -.150, -.847, .24, .028, .014, -s * .084), X0, X1, WHITE, caps=False, lod=FINE); beam(tee(s * 1.446, -.10, -.847, .24, .05, .03, -s * .084), X0, X1, WHITE, caps=False, lod=(1,)); beam([(s * 1.250, -.847), (s * 1.526, -.847), (s * 1.526, 0), (s * 1.366, 0)], X0, X1, WHITE, caps=False, lod=FAR)
    for x in POST[1:]: bar(x - .007, x + .007, *sorted((s * 1.452, s * 1.558)), -.822, -.177, WHITE, skip="TD" + ("B" if s < 0 else "F"), lod=FINE)
    skin(flip([(-1.470, -.150), (-1.470, .004), (-1.435, .004)], s), X0, X1, WHITE, lod=FINE)                                  # steel edge of the slab
for x in np.r_[POST[1:], -.30]: P_, I = prism_y([(p + x, z) for p, z in tee(0, -.150, -.46, .15, .012, .010)], -1.44, 1.44, caps=False); b.tris(lift(P_, lambda v: fl(x)), I, WHITE, crease=8, lod=FINE)
u = lambda y0, y1, z, x0=X0, x1=X1, h=fl: np.array([[(x, y, z + h(x)) for y in (y0, y1)] for x in (x0, x1)])
b.grid(u(-1.44, 1.44, -.155), "metal_seam_white", flip=True, lod=ALL, tint=90)

# ------------------------------------------------ floor: concrete with a joint at every post, two rubber mats with rows of slots (5 cm long, every 6.35 cm along and 10.5 cm across the bridge)
EDGE, S0, S1, N0, N1 = 1.440, -1.25, -.34, .23, 1.15
def mat(y0, y1, x0, x1, z, lod, fine):
    """The seams of a roofing material, drawn 6.5 times closer, are the slots; narrow stripes without a pattern between them cut the lines into slots."""
    y = [y0, y1] if not fine else np.r_[y0, np.ravel([(c - .025, c + .025) for c in y0 + .035 + .105 * np.arange(int((y1 - y0 - .05) / .105) + 1)]), y1]
    for k, (a, c) in enumerate(zip(y[:-1], y[1:])): G = u(a, c, z, x0, x1); b.grid(G, MAT, uv=np.stack([G[..., 0] * (.41 / .0635 if k % 2 or not fine else .004) + (0 if k % 2 or not fine else .2), G[..., 1] + G[..., 0]], -1), tint=10, lod=lod)
b.grid(u(-EDGE, EDGE, 0), CONC, tint=235, lod=FINE)
for x in POST[1:]: bar(x - .006, x + .006, -EDGE, EDGE, 0, .003, "paint_charcoal", skip="FBLRD", lod=FINE)
for y0, y1, cut in ((S0, S1, (-16.38, -8.915, -8.885, -.25)), (N0, N1, (-16.38, -11.215, -11.185, -2.10))):
    for x0, x1 in zip(cut[0::2], cut[1::2]):
        mat(y0, y1, x0, x1, .012, FINE, True); skin([(y1, .012), (y1, 0)], x0, x1, "paint_black", lod=FINE); skin([(y0, 0), (y0, .012)], x0, x1, "paint_black", lod=FINE)
        for x, w in ((x0, -1), (x1, 1)): q = [(x, y0, 0 + fl(x)), (x, y1, 0 + fl(x)), (x, y1, .012 + fl(x)), (x, y0, .012 + fl(x))]; b.quad(*(q if w > 0 else q[::-1]), "paint_black", lod=FINE)
    mat(y0, y1, cut[0], cut[-1], 0, COARSE, False)
for y0, y1, x0, x1 in ((-EDGE, S0, X0, X1), (S1, N0, X0, X1), (N1, EDGE, X0, X1), (N0, N1, -2.10, X1), (S0, S1, -.25, X1)): G = u(y0, y1, 0, x0, x1); b.grid(G, CONC, uv=np.stack([G[..., 0], G[..., 1] + G[..., 0]], -1), tint=235, lod=COARSE)
b.box(-16.66, -16.26, -1.30, -.30, DECK - .01, DECK + .009, "aluminium", tint=60, skip="D", bevel=0, lod=FINE)                # plate over the joint at the deck
b.quad(*[(x, y, DECK + .003) for x, y in ((-16.60, -1.46), (-16.38, -1.46), (-16.38, 1.46), (-16.60, 1.46))], CONC, tint=235, lod=ALL)                    # the floor of the deck ends 0.12 m before the floor of the bridge: a strip of concrete closes the joint
P_, I = box_mesh(X0 - .3, X1, -1.47, 1.47, -.15, 0); b.collide(lift(P_, fl), I)

# ------------------------------------------------ posts with their arms, eaves, ceiling box, roof
TOP, IN = 3.60, 1.093
for x in POST:
    for s in (-1, 1):
        z0, z1 = float(fl(x)) - .15, float(ro(x)) + TOP
        with b.at(x, s * 1.506, 0, rot=TURN) as p: p.box(-.06, .06, -.06, .06, z0, z1, WHITE, skip="TD", bevel=.007, lod=FINE); p.box(-.06, .06, -.06, .06, z0, z1, WHITE, skip="TD", bevel=0, lod=COARSE)
        b.box(x - .058, x + .058, *sorted((s * 1.446, s * IN)), z1 - .195, z1, WHITE, skip="TFB", bevel=0, lod=FINE)
for s in (-1, 1):
    k = dict(h=ro, lod=FINE); skin(flip([(-IN, TOP), (-1.566, TOP)], s), X0, X1, "paint_cream", tint=110, **k); skin(flip([(-1.566, TOP), (-1.602, 3.885), (-1.535, 3.885)], s), X0, X1, WHITE, **k); skin(flip([(-1.535, 3.885), (-1.528, 3.912)], s), X0, X1, "paint_charcoal", **k)
    skin(flip([(-1.528, 3.912), (-1.750, 3.912), (-1.758, 3.965), (-1.746, 3.980), (-1.12, 3.980), (-1.12, 3.84)], s), X0, X1, WHITE, **k)
    skin(flip([(-IN, 2.96), (-IN, TOP)], s), X0, X1, "paint_cream", tint=100, h=ro, lod=ALL)
    skin(flip([(-1.566, TOP), (-1.604, 3.90), (-1.746, 3.90), (-1.758, 3.98), (-1.12, 3.98)], s), X0, X1, WHITE, h=ro, lod=(1,)); skin(flip([(-1.62, TOP), (-1.72, 3.98), (-1.12, 3.98)], s), X0, X1, WHITE, h=ro, lod=FAR); skin(flip([(-IN, TOP), (-1.60, TOP)], s), X0, X1, "paint_cream", tint=110, h=ro, lod=COARSE)
    for x in np.r_[POST[1:-1], -1.0]: bar(x - .006, x + .006, *sorted((s * IN, s * (IN + .004))), 2.96, TOP, "metal_taupe", h=ro, skip="LRTD" + ("B" if s < 0 else "F"), lod=FINE)                       # joints of the panels
    skin(flip([(-IN - .004, 3.402), (-IN - .022, 3.402), (-IN - .022, 3.424), (-IN - .004, 3.424)], s), X0, X1, "metal_taupe_light", h=ro, lod=FINE)                                                         # cable along them
G = u(-IN, IN, 2.96, h=ro); b.grid(G, CEIL, flip=True, tint=100, lod=ALL); b.grid(u(-1.12, 1.12, 3.84, h=ro), "roof_membrane", tint=10, lod=FINE); b.grid(u(-1.12, 1.12, 3.92, h=ro), "roof_membrane", tint=10, lod=COARSE)
for x in POST[1:-1]: bar(x - .006, x + .006, -IN, IN, 2.956, 2.96, "metal_taupe_light", h=ro, skip="FBLRT", lod=FINE)
LAMP = np.array([-14.50, -12.08, -9.66, -7.24, -4.82, -2.40]); c12 = np.c_[np.cos(np.arange(12) * np.pi / 6), np.sin(np.arange(12) * np.pi / 6)]
for x in LAMP:
    z = 2.96 + float(ro(x)); b.pipe([(x, 0, z), (x, 0, z - .025)], .20, "paint_black", n=(12, 0, 0), caps=False, lod=FINE); b.pipe([(x, 0, z - .025), (x, 0, z - .115)], .235, WHITE, n=(20, 0, 0), lod=FINE)
    b.poly(np.c_[x + c12[::-1, 0] * .175, c12[::-1, 1] * .175, np.full(12, z - .120)], LIGHT, lod=FINE)          # no mark("light"): the light map of the night lies on the ground, the deck keeps the light off the lane

# ------------------------------------------------ railings: a thick tube on seven thin ones, on posts that hang on to the big ones
Y, RAILS, HT = 1.325, (.874, .746, .618, .490, .361, .233, .105), 1.04; hz = lambda P: np.c_[P, fl(P[:, 0])]
def run(line, lo=RAILS, ends=True):
    """Tubes along a line in plan with rounded corners."""
    q = [np.asarray(line[0], float)[None]]; [q.append(fillet(line[k - 1], line[k], line[k + 1], .10, 3)) for k in range(1, len(line) - 1)]; Q = hz(np.vstack(q + [np.asarray(line[-1], float)[None]])); b.pipe(Q + [0, 0, HT], .0365, WHITE, n=(10, 4, 0), caps=ends)
    for z in lo: b.pipe(Q + [0, 0, z], .019, WHITE, n=(5, 0, 0), lod=FINE, caps=False)
def strut(x, y, r=.026, foot=True):
    z = float(fl(x)); b.pipe([(x, y, z), (x, y, z + HT - .02)], r, WHITE, n=(7, 0, 0), lod=FINE, caps=False)
    if foot: b.box(x - .05, x + .05, y - .05, y + .05, z + .001, z + .013, WHITE, tint=95, skip="D", bevel=0, lod=FINE)
def stain(x, y, r, long=1.7, n=9):
    """A thin patch of rust on the concrete."""
    a = np.arange(n) * 2 * np.pi / n; k = r * (.55 + .9 * np.modf(np.abs(np.sin(a * 5.3 + x * 7.1)) * 437.5)[0]); q = np.c_[x + np.cos(a) * k * long, np.clip(y + np.sin(a) * k, *sorted((np.sign(y) * EDGE, np.sign(y) * 1.27)))]; b.poly(np.c_[q, fl(q[:, 0]) + .004], "stucco_brown", tint=70, lod=FINE)
AT = np.r_[np.ravel(np.c_[POST[:-1], (POST[:-1] + POST[1:]) / 2]), POST[-1], -.10]; T0 = -16.50
run([(-17.7, -Y), (-.06, -Y)]); run([(-.06, Y), (T0, Y), (T0, .62)], ends=False); run([(T0, .62), (T0, -.20)], lo=(.39,), ends=False); run([(T0, -.20), (-17.7, -.20)])
for x in AT: [strut(x, s * Y) for s in (-1, 1)]
for x, s, r, k in ((-15.0, -1, .05, 2), (-12.35, -1, .07, 5), (-11.10, -1, .06, 3), (-9.80, -1, .05, 2), (-8.50, 1, .05, 2), (-7.2, -1, .04, 2), (-4.6, 1, .05, 3), (-3.3, -1, .05, 2.5)): stain(x, s * 1.375, r, k)      # rust at some feet
strut(T0, .62, foot=False); strut(T0, -.08, foot=False); strut(T0, -.20, .036, foot=False); [strut(-17.68, y, foot=False) for y in (-Y, -.20)]
for x in POST[1:]:
    for s in (-1, 1):
        for z in (.93, .08): b.pipe([(x, s * 1.345, z + float(fl(x))), (x, s * 1.450, z + float(fl(x)))], .014, WHITE, n=(5, 0, 0), lod=FINE, caps=False)
for s in (-1, 1):                                                                                     # from afar the seven tubes are four stripes, then one, as white as all together
    for l, stripes in ((1, ((.135, .203), (.365, .433), (.592, .660), (.820, .888))), (2, ((.42, .62), (.95, 1.08)))):
        for z0, z1 in stripes: G = np.array([[(x, s * Y + e * .08 * (z1 - z0), z + fl(x)) for z, e in ((z0, -1), (z1, 1))] for x in (X0, -.06)]); b.grid(G, WHITE, lod=(l,)); b.grid(G[::-1], WHITE, lod=(l,))
    b.collide_quad(*[(x, s * Y, float(fl(x)) + z) for x, z in ((-17.7 if s < 0 else T0, 0), (0, 0), (0, 1.1), (-17.7 if s < 0 else T0, 1.1))])
b.collide_quad((T0, Y, DECK), (T0, -.20, DECK), (T0, -.20, DECK + 1.1), (T0, Y, DECK + 1.1)); b.collide_quad((T0, -.20, DECK), (-17.7, -.20, DECK), (-17.7, -.20, DECK + 1.1), (T0, -.20, DECK + 1.1))
bar(-3.36, -3.28, -1.300, -1.262, .68, .85, "paint_black", lod=FINE)                                  # switch box at the railing

# ------------------------------------------------ at the deck: lintel with the sign; yellow signs on the posts
z = float(ro(X0)); L = -15.95
q, I = prism_x([(-IN, z + 2.04), (-.30, z + 2.04), (-.30, z + 1.85), (IN, z + 1.85), (IN, z + 2.965), (-IN, z + 2.965)], X0, L); b.tris(q, I, "paint_cream", crease=8, tint=110, lod=MID)
with b.at(L, 0, z, rot=90) as p:                                                                      # x to the north, toward you = to the house
    p.box(-.70, .70, -.035, 0, 2.20, 2.58, "paint_navy", skip="B", bevel=0, lod=MID)
    for t, zz, w in (("Gambrell", 2.425, .53), ("Parking Deck", 2.265, .76)): p.letters(t, .098, WHITE, x=-.38, z=zz, y=-.041, font="DejaVu Sans", weight="bold", width=w, align="left")
    p.quad((-.555, -.041, 2.29), (-.525, -.041, 2.29), (-.525, -.041, 2.49), (-.555, -.041, 2.49), WHITE, lod=FINE)
    for e in (-1, 1): m = np.array([(0, 2.505), (e * .085, 2.42), (e * .085, 2.382), (0, 2.467)]); m = m[::-1] if e > 0 else m; p.poly([(-.54 + a, -.042, c) for a, c in m], WHITE, lod=FINE)
for x, y, rot in ((POST[3] - .06, -1.506, -90), (POST[3] + .06, 1.506, 90)):
    with b.at(x, y, float(ro(x)), rot=rot) as p:
        p.box(-.11, .11, -.006, 0, 1.65, 1.93, "cloth_gold", tint=255, skip="BF", bevel=0, lod=MID); G = np.array([[(u, -.006, v) for v in (1.65, 1.93)] for u in (-.11, .11)])
        p.grid(G, "cloth_gold", tint=255, uv=np.dstack([.052 + .05 * (G[..., 0] + .11), .06 * G[..., 2]]), uv_done=True, seed=0, lod=MID)     # the kit's only yellow is a cloth: its texture held still where it has no fold
        for k, (t, w) in enumerate((("CAUTION!", .165), ("BRIDGE", .12), ("SLIPPERY", .165), ("WHEN", .10), ("WET!", .085))): p.letters(t, .026, "paint_black", x=0, z=1.868 - k * .047, y=-.011, font="DejaVu Sans", weight="bold", width=w)

# ------------------------------------------------ house end: glass on both sides of the last bay, front with the door
FRONT, LV = dict(mat=WHITE, glass="glass_curtain", use="lobby", lod2=False), 2.47; f0 = float(fl(0)); H = 3.60
w = b.walls([(0, -1.50), (.07, -1.46), (.07, 1.46), (0, 1.50)], f0 + H, f0 - .02, mat=WHITE, name="front", shadow=False); f = w[3]; at = lambda y: f.u_of(0, y)
f.put(Door(1.94, 2.42, leaves=2, leaf=Leaf("g", (), stile=.095, kick=.16, handle="pull", hardware=False), mat=WHITE, frame=.045, depth=.05, kind="door", mark=False, use="lobby", glass="glass_dark", lod2=False), at(0), f0)
for y in (-1.225, 1.225): f.put(Window(.45, 2.42, Fixed(1, 1, stile=.01), div_z=[.93], frame=.035, mullion=.05, depth=.05, **{**FRONT, "glass": "glass_dark"}), at(y), f0)
f.put(Window(2.92, .47, Louver(pitch=.075, mat="spandrel_teal", blade=.05), div_x=[-1.0, 1.0], frame=.035, mullion=.05, depth=.05, **FRONT), at(0), f0 + LV)
[b.quad(*[(x, s * y, f0 + z_) for x, y, z_ in ((.07, 1.32, -.15), (X1, 1.24, -.15), (X1, 1.24, 3.60), (.07, 1.32, 3.60))[::-s]], "paint_black") for s in (-1, 1)]; b.collide_box(0, X1, -1.5, 1.5, f0, f0 + 2.6)                                      # dark joint before the wall of the house
for s in (-1, 1):
    with b.lod(MID):
        for xm, wd in ((-1.32, .06), (-.60, .08), (-.0175, .075)):
            with b.at(xm, s * 1.50, f0, rot=TURN) as p: p.box(-wd / 2, wd / 2, -.03, .03, -.13, 3.60, WHITE, skip="TD", bevel=0)
    for x0, x1 in ((-1.29, -.64), (-.56, -.055)):
        with b.at((x0 + x1) / 2, s * 1.50, f0, rot=TURN if s < 0 else TURN + 180) as p:                # one sheet per pane, seen from both sides
            m = (x1 - x0) / 2; [p.box(-m, m, -.03, .03, za, zc, WHITE, skip="LR", bevel=0, lod=FINE) for za, zc in ((-.13, -.03), (.855, .905), (2.425, 2.475), (3.52, 3.60))]
            for za, zc in ((-.03, .855), (.905, 2.425), (2.475, 3.52)): p.quad((-m, 0, za), (m, 0, za), (m, 0, zc), (-m, 0, zc), "glass_clear", lod=FINE)
    with b.at(-.665, s * 1.50, f0, rot=TURN if s < 0 else TURN + 180) as p: p.quad((-.66, 0, -.10), (.66, 0, -.10), (.66, 0, 3.58), (-.66, 0, 3.58), "glass_clear", lod=COARSE)

# ------------------------------------------------ shadow
for y0, y1, z0, z1, h in ((-1.56, 1.56, -.85, 0, fl), (-1.75, 1.75, 2.96, 3.98, ro)): P_, I = box_mesh(X0, X1, y0, y1, z0, z1); b.shadow(lift(P_, h), I)
for x in POST[1:]:
    for s in (-1, 1): P_, I = box_mesh(x - .06, x + .06, *sorted((s * 1.446, s * 1.566)), 0, 2.98, bottom=False); b.shadow(lift(P_, fl), I[:8])
for s in (-1, 1):
    for z0, z1 in ((.98, 1.08), (.70, .78), (.42, .50), (.14, .22)): P_, I = box_mesh(X0, -.05, s * Y - .02, s * Y + .02, z0, z1); b.shadow(lift(P_, fl), I)

b.note("Footbridge at the Gambrell Parking Deck: the underside between the girders is guessed")
if "--hold" in sys.argv: b.slug = "_" + b.slug
b.save(budget=(8000, 2400, 400), check="--check" in sys.argv)
