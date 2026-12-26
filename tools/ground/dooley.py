"""The brick plaza round the skeleton sculpture ("Dooley Goes on Forever"), between Asbury Circle, the raised walk to the Quadrangle and the yard of the Anthropology Building.
Campus metres, x east, y north; heights in world Y (0 = 280 m above the sea).

MEASURED  heights of the paving (lidar of 2018: medians of cells of 1.8 m, to a centimetre), both walls, the clipped hedges, the beds and the ground outside (lidar, to 15 cm, and one photograph whose camera is
          solved), the pattern of the bricks and the ring among them (that photograph laid flat on the paving), bench, bins, bowls, bollards, rack and the patch of concrete (the same).  How far the brick of
          the plaza reaches: aerial photographs of 2019 to 2025, and the laser, to which it looks darker (3 600 to 4 200) than that of Asbury Circle (4 600 to 5 400) and much darker than soil and lawn.
GUESSED   the ground under the two oaks towards Asbury Circle.  The laser saw it only in the gap between the crowns: it rises 7 in 100 there, and low plants 1 m high stand on it; hence a planted island and not
          paving.  What else grows there, the hedge along the west edge north of y = 178.6, and the retaining walls that stand hidden behind the hedges.

Read by edits.py and late.py (ground), tools/buildings/landmarks/quad_dooley_plaza.py and quad_energy_plant.py (walls), tools/vegetation/hedges.py (hedges, bushes) and tools/props/sitedata.py (furniture)."""
import numpy as np
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

P = lambda *q: Polygon(q).buffer(0)

# ---- paving: x, y, height
FLOOR = [(6.4, 186.4, -3.08), (6.3, 187.9, -3.01), (6.3, 189.8, -2.94), (8.3, 186.2, -2.92), (7.7, 188.3, -2.92), (10.2, 198.8, -2.43), (12.0, 186.4, -2.73), (11.9, 199.3, -2.27), (11.6, 200.3, -2.27), (13.9, 179.1, -2.79), (13.4, 180.7, -2.76),
         (13.7, 182.7, -2.74), (13.5, 184.7, -2.76), (13.5, 186.2, -2.70), (13.2, 199.6, -2.21), (13.3, 200.3, -2.19), (15.5, 177.7, -2.83), (15.3, 179.1, -2.79), (15.1, 180.8, -2.76), (15.3, 182.7, -2.73), (15.2, 184.6, -2.74), (15.3, 186.5, -2.70),
         (15.3, 187.9, -2.65), (15.2, 199.6, -2.23), (17.2, 177.6, -2.84), (17.1, 179.3, -2.79), (17.2, 180.8, -2.75), (17.1, 182.6, -2.72), (17.1, 184.5, -2.72), (17.1, 186.3, -2.69), (16.9, 188.0, -2.65), (17.2, 189.4, -2.57), (17.1, 199.3, -2.22),
         (19.1, 170.1, -3.04), (19.2, 171.6, -2.98), (18.8, 177.4, -2.85), (18.8, 179.2, -2.80), (18.9, 181.1, -2.75), (18.9, 182.6, -2.71), (19.1, 184.4, -2.68), (18.9, 186.3, -2.67), (18.5, 188.1, -2.63), (18.6, 189.9, -2.51), (19.2, 197.4, -2.19),
         (18.7, 198.9, -2.17), (20.7, 170.1, -3.01), (20.8, 172.0, -2.95), (21.1, 173.7, -2.94), (21.3, 175.4, -2.91), (20.6, 177.4, -2.86), (20.7, 179.1, -2.81), (20.5, 181.0, -2.76), (20.8, 182.6, -2.71), (20.9, 184.4, -2.69), (20.7, 195.4, -2.09),
         (20.7, 197.1, -2.11), (20.7, 198.5, -2.13), (22.4, 171.9, -2.93), (22.6, 173.6, -2.89), (22.7, 175.5, -2.89), (22.5, 177.2, -2.87), (22.5, 179.1, -2.82), (22.4, 180.9, -2.76), (22.2, 182.6, -2.72), (22.5, 195.7, -2.06), (22.5, 197.1, -2.06),
         (22.5, 198.4, -2.11), (24.0, 177.6, -2.85), (24.0, 179.1, -2.82), (24.3, 181.0, -2.76), (24.3, 197.0, -2.15), (23.9, 198.5, -2.11), (25.9, 181.1, -2.72), (25.9, 197.1, -2.16), (26.1, 198.5, -2.12), (27.9, 182.0, -2.62), (28.0, 195.3, -2.15),
         (27.9, 197.0, -2.16), (30.0, 182.2, -2.55), (29.8, 193.8, -2.23), (29.9, 195.3, -2.19), (29.5, 196.9, -2.16), (31.4, 181.2, -2.49), (31.5, 182.7, -2.41), (31.6, 191.8, -2.23), (31.5, 193.4, -2.22), (31.3, 194.7, -2.20), (33.2, 180.8, -2.41),
         (33.0, 182.7, -2.33), (33.2, 184.5, -2.24), (33.4, 186.3, -2.20), (33.4, 188.2, -2.18), (33.3, 189.7, -2.18), (33.2, 191.5, -2.26), (35.3, 179.2, -2.32), (35.0, 181.0, -2.32), (35.0, 182.8, -2.26), (35.0, 184.4, -2.21), (35.0, 186.2, -2.19),
         (35.2, 188.1, -2.21), (35.0, 189.9, -2.29)]
_fit = []


def floor(x, y):
    """Height of the paving: one smooth surface through the measured points (they lie .2 cm off it, single returns 1 cm)."""
    if not _fit:
        from scipy.interpolate import RBFInterpolator
        q = np.array(FLOOR); _fit.append(RBFInterpolator(q[:, :2], q[:, 2], kernel="thin_plate_spline", smoothing=.5))
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); return _fit[0](np.c_[x.ravel(), y.ravel()]).reshape(x.shape)


def level(x, y):
    """Height of the ground: the paving, and on the raised walk the height of its model up to u = 66, from there on over into the plaza."""
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); u, v = .81004 * (x + 34) + .58637 * (y - 131), -.58637 * (x + 34) + .81004 * (y - 131); f = floor(x, y)
    r = -3.87554 + .04675 * (u - 50) + .01626 * (v + 4) - .00005 * (u - 50) ** 2 + .00044 * (u - 50) * (v + 4); w = np.where(v < 3.4, np.clip((u - 66) / 2.5, 0, 1), 1.0); return np.maximum(r, -4.365) * (1 - w) + f * w


# ---- the big curved wall towards the ravine: inner face from south to north, its thickness there, the ground outside
MAIN = np.array([(22.65, 171.27, .95, -5.95), (22.83, 172.6, .93, -5.82), (23.19, 174.0, .80, -5.55), (23.74, 175.3, .68, -5.12), (24.35, 176.45, .58, -4.75), (24.89, 177.38, .53, -4.45), (25.46, 178.48, .50, -4.24), (25.9, 179.6, .50, -4.10)])
HIGH, LOW, BACK = 1.0, .78, 1.08  # front edge of the big wall and of the low one above the paving; the coping of the big wall rises towards its back
JOINTS = (1.17, 2.26, 5.36, 8.01); LAMP = 4.89  # upright joints and the middle of the louvred box, metres along the inner face from its north end (photograph; between 2.26 and 5.36 the sculpture hides most of the wall)


def along(P, n=6):
    """A smooth line through measured points (any number of columns), n pieces between two of them."""
    P = np.asarray(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for a, b, c, d in zip(Q[:-3], Q[1:-2], Q[2:-1], Q[3:]):
        for t in np.arange(n) / n: out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [P[-1]])


def main_wall(n=4, share=1.0):
    """Inner face, line at `share` of its thickness (1: outer face, .5: middle), height of the ground outside, from south to north."""
    q = along(MAIN, n); d = np.gradient(q[:, :2], axis=0); d /= np.hypot(*d.T)[:, None]; return q[:, :2], q[:, :2] + np.c_[d[:, 1], -d[:, 0]] * (q[:, 2] * share)[:, None], q[:, 3]


# ---- raised walk of the energy plant in its own frame (u to the north-east, v to the north-west): how its low wall and the outer wall behind the hedge end at the big wall (its model has the rest)
LOW_END = [(65.5, -1.80), (66.6, -1.36), (67.6, -1.10), (68.5, -.90), (69.5, -.60)]; OUTER_END = [(67.2, -3.40), (68.1, -2.95), (69.2, -2.10), (70.18, -1.25)]
_xy = lambda u, v: (round(-34 + .81004 * u - .58637 * v, 2), round(131 + .58637 * u + .81004 * v, 2))

NORTH_END = [(66.0, 2.92), (66.57, 3.54)]; WEST_WALL = [(17.85, 172.9), (17.95, 174.05)]  # the wall on the other side of the raised walk goes on for .8 m (u, v), then a low one (x, y; lidar: .77 m) up to the long hedge

# ---- edges where the ground breaks off; the plaza lies on their left.  x, y, ground below
WEST = np.array([(12.3, 183.4, -4.0), (12.28, 181.2, -4.9), (12.3, 178.9, -5.6), (12.45, 177.3, -6.0), (13.3, 175.6, -6.15), (15.0, 174.2, -6.17), (17.78, 173.85, -6.1), (17.7, 172.95, -6.15), (17.55, 172.35, -6.4)])  # down to the yard of Anthropology, ends in the north wall of the raised walk
EAST = np.array([(26.05, 178.25, -4.25), (26.9, 178.38, -4.1), (27.6, 178.3, -4.0), (29.1, 177.6, -3.93), (30.5, 176.8, -3.9), (32.0, 176.35, -3.8), (33.5, 175.95, -3.7), (35.0, 175.85, -3.62), (36.6, 175.45, -3.3), (37.7, 175.35, -2.95)])  # behind the hedge above the ravine, ends beside the Cox Bridge

# ---- surfaces
_arc = [(round(21 + 16.5 * np.cos(np.radians(12)) * np.cos(t) - 18.6 * np.sin(np.radians(12)) * np.sin(t), 2), round(213.5 + 16.5 * np.sin(np.radians(12)) * np.cos(t) + 18.6 * np.cos(np.radians(12)) * np.sin(t), 2)) for t in np.radians(np.arange(232, 303, 5.))]
SOUTH = [(17.6, 172.31), (20.35, 173.6), (20.8, 173.0), (21.66, 172.3), (22.8, 172.2)]  # here the pale paving of the raised walk begins
CENTRE = (19.03, 182.01)  # middle of the ring among the bricks and of the whole plaza, a circle of 7.3 m towards the oaks
_open = P((12.08, 186.76), (5.08, 191.14), (11.5, 198.8), *_arc, (28.7, 197.2), (33.1, 191.6), (34.6, 188.3), (33.7, 184.9), (33.7, 183.0), (26.0, 182.5), (19.2, 182.8))  # the lawn that the map had between the walks before
KERB = [(25.3, 198.15), (26.3, 197.35), (27.4, 196.15), (28.9, 194.5), (31.9, 191.5), (34.3, 189.1), (36.9, 186.6), (42.35, 181.45)]  # pale band between the drive and the walk along the island (photograph of 2019; the laser sees a step of 12 cm there)
_east = P((24.0, 186.0), (26.0, 184.2), (28.2, 183.3), (30.6, 183.5), (31.7, 184.6), (32.3, 186.0), (32.4, 187.3), (32.0, 188.5), (30.5, 190.1), (27.5, 193.1), (25.6, 194.4), (24.0, 195.0), (24.0, 196.0), (28.7, 197.2), (33.1, 191.6), (34.6, 188.3), (34.3, 184.9), (34.3, 179.4), (36.2, 177.0), (30, 176.9), (26.05, 178.25), (22, 181))
_below = P(*EAST[:, :2], (37.7, 173.0), (26.05, 173.0))  # ground under the edge above the ravine
_paved = unary_union([P((12.3, 183.4), (12.3, 187.12), (19.2, 182.8), (26.0, 182.5), (26.05, 178.25), (24.6, 176.7), (23.3, 173.6), *SOUTH[::-1], (17.78, 173.85), (15.0, 174.2), (13.3, 175.6), (12.45, 177.3), (12.3, 178.9)), Point(*CENTRE).buffer(7.3, 32).intersection(box(12.3, 181, 27, 190)), _east])
_one = lambda g: max(g.geoms, key=lambda q: q.area) if g.geom_type != "Polygon" else g; ISLAND = _one(_open.difference(_paved).buffer(0))
ISLAND = unary_union([ISLAND.buffer(-.8).buffer(.8, 8), ISLAND.intersection(box(0, 193, 20, 200))]).buffer(.6, 8).buffer(-.6, 8).simplify(.03)  # planted, under two oaks
BRICK = _one(unary_union([_paved, _open.difference(ISLAND)]).buffer(.005).buffer(-.005).difference(_below))
PALE = [P(*SOUTH, (22.7, 171.3), (20.6, 168.3), (15.7, 169.4), (17.55, 172.31))]  # what the map had there before stays the concrete of the walk
PATCH = P((24.33, 174.31), (23.63, 174.21), (22.37, 175.24), (21.75, 175.86), (22.15, 176.12), (23.27, 176.03), (23.75, 175.77), (24.0, 175.3)).difference(P(*main_wall(4, .3)[1], *main_wall(4, 3)[1][::-1]))  # rough concrete at the foot of the big wall
WOVEN = unary_union([BRICK, P((3.6, 196.0), (3.6, 183.0), (12.4, 181.0), (12.4, 187.3), (5.5, 191.6)), P((30.0, 190.6), (33.2, 187.3), (36.2, 185.0), (39.3, 182.8), (42.0, 180.2), (43.4, 178.9), (43.4, 172.0), (26.0, 172.0), (26.0, 186.0))])  # so far the laser sees the same brick: up to Asbury Circle on both sides
RING = (*CENTRE, 1.25, .2032)  # bricks set on end round this point: x, y, radius of their middle, length
WEAVE = np.radians(-15.0)  # direction of the joints of the basket weave (pairs of bricks, 8 inches square)

# ---- beds: soil from the brick to the edge
BED_WEST = P(*WEST[2:7, :2], (20.42, 173.9), (20.42, 176.22), (16.3, 176.24), (15.5, 176.45), (14.75, 177.0), (14.3, 177.62), (13.55, 178.35), (13.1, 179.2), (12.97, 181.0), (13.0, 183.3), (12.3, 183.4), (12.28, 181.2))
EDGING = [(25.72, 178.7), (25.95, 179.66), (26.32, 181.15), (27.0, 181.0), (29.6, 180.12), (32.2, 179.2), (33.0, 178.72), (33.45, 178.1), (34.6, 177.55), (36.5, 177.0), (37.9, 176.9)]  # black steel strip along the brick
BED_EAST = P(*EDGING, (37.8, 175.45), *EAST[::-1, :2][1:])
OAKS = [(12.6, 192.2, 11.0, 7.1), (25.5, 188.0, 11.8, 6.9)]  # x, y, height, radius of the crown: two domes in the lidar (tools/vegetation/edits.json has them; the survey had made seven trees of them)
LOW_PLANTS = P((10.5, 191.0), (12.8, 191.0), (12.8, 194.2), (10.5, 194.2))  # 1 m high

# ---- clipped hedges and bushes.  HEDGES: middle line, width, height above the ground; BUSHES: x, y, height, radius
_low = [_xy(u, v) for u, v in along(LOW_END, 2)]
HEDGES = [dict(what="long hedge behind the bench", line=[(20.3, 175.05), (16.4, 175.1), (15.25, 175.5), (14.3, 176.35), (13.42, 177.45), (12.9, 178.6)], width=(2.1, 2.1, 1.9, 1.5, 1.2, .95), h=1.45), dict(what="hedge along the west edge (guessed), up to the end of the wall below", line=[(12.68, 178.6), (12.6, 180.4), (12.62, 183.25)], width=.72, h=1.35),
          dict(what="square block at the end of the big wall", line=[(26.42, 178.75), (26.5, 179.95)], width=.9, h=1.0), dict(what="hedge above the ravine", line=[(27.3, 178.9), (29.2, 178.2), (30.7, 177.5), (32.6, 177.0), (34.6, 176.75), (37.6, 176.15)], width=1.1, h=1.45)]


def hedge_ring(q):
    """Outline of a hedge."""
    p = np.array(q["line"], float); w = np.broadcast_to(q["width"], len(p)) / 2; d = np.gradient(p, axis=0); d /= np.hypot(*d.T)[:, None]; n = np.c_[-d[:, 1], d[:, 0]] * w[:, None]; return Polygon(np.vstack([p + n, (p - n)[::-1]])).buffer(0)


BUSHES = [(26.95, 180.45, .5, .55), (28.1, 180.0, 1.15, .75), (29.0, 179.85, 1.25, .85), (30.0, 179.6, 1.3, .85), (30.9, 179.2, 1.25, .8), (31.7, 178.85, 1.1, .7)]
YARD = [(26.2, 177.8, .66, .44), (26.98, 177.62, .52, .4), (25.72, 177.32, .54, .38)]  # guessed: low shrubs in the corner of the yard, where the big wall and the wall above the ravine meet; behind them the edge of the bricks comes out of the corner

# ---- furniture: x, y, heading (tools/props/sitedata.py puts it there).  STAND: two long stainless bows side by side, 9 cm apart and shifted against each other (outlines of both tubes in the photograph, off by a pixel or two); they run along 171.5 degrees.  RACK: black tube that goes up and down six times beside the bed, its row runs along 104
# degrees; the photograph shows its near end, fitted to 2 pixels: .46 m from bow to bow, 1 m high.  The map has a rack 3 m further to the south-east, where the hedge stands.
BENCH = (17.55, 176.88, 10); BINS = dict(green=(16.3, 176.92), blue=(15.62, 177.12)); BOWLS = [(20.03, 183.34), (19.16, 182.85), (18.40, 183.55)]; BOLLARDS = [(21.62, 172.04), (20.6, 172.45)]; STAND = (17.47, 185.94, 171.5); RACK = (32.79, 179.63, 104); SKELETON = (19.2, 184.9, 332)
LIGHT = (30.9, 176.5, 268, 5.0)  # square bronze post behind the hedge above the ravine, its arm over the plaza: heading of the arm, height above the lower ground (photograph; how far away it stands follows from the breadth of the post, 5 inches)
BOX = P((28.35, 175.1), (30.75, 174.35), (31.25, 175.85), (28.85, 176.6))  # green cabinet of some machine on the lower ground, top at -1.70

# ================================================================ for the ground (edits.py, late.py)
_mid = main_wall(2, .5)
SURFACES = [("brick", BRICK, "plaza of the skeleton sculpture"), ("concrete", PALE[0], "end of the raised walk"), ("concrete", PATCH, "rough concrete before the big wall"), ("bed", BED_WEST, "bed of the long hedge"), ("bed", BED_EAST, "bed above the ravine"), ("bed", ISLAND, "planted island under the oaks"), ("kerb", LineString(KERB).buffer(.25, cap_style="flat"), "band between the drive and the walk")]
PLAZA = unary_union([BRICK, ISLAND, BED_WEST, BED_EAST, *PALE]).buffer(.005).buffer(-.005)
LEVELS = [(PLAZA, level)]
NOT_WALLS = [P((13.4, 180.3), (18.3, 177.3), (17.6, 176.4), (13.0, 179.2))]  # the program saw an edge in the middle of the paving
# the line of the ground's step, from the raised walk round the big wall to the bridge: (x, y, ground above, ground below)
STEP_EAST = [(*_xy(u, v + .12), float(floor(*_xy(u, v + 1.6))), z) for (u, v), z in zip([*OUTER_END[1:3], (69.98, -1.42)], (-6.30, -6.1, -5.95))] + [(round(x, 2), round(y, 2), float(floor(x - .6, y)), round(z, 2)) for (x, y), z in zip(_mid[1][1:-2], _mid[2][1:-2])] + [(x, y, float(floor(x, y + 1.2)), z) for x, y, z in EAST]
STEP_WEST = [(x, y, float(floor(x + .7, y)), z) for x, y, z in WEST]
BEYOND = unary_union([P(*_mid[1], *main_wall(2, 3)[1][::-1]), _below])  # outside the big wall and below the hedges: what the map had there as paving is bare ground


def lay(F, put):
    """Puts the surfaces into the layout F of the ground.  put(material or None, polygon, what) gives a place another surface.  No ring of mulch stays where a tree of the old survey stood; the bricks get their pattern."""
    P = F["patch"]; put(None, BEYOND.intersection(unary_union([P["concrete"], P["brick"]])), "bare ground outside the big wall and below the hedges")
    for m, g, what in SURFACES: put(m, g, what)
    F["bark"] = F["bark"].difference(PLAZA); F["rings"] = [q for q in F["rings"] if not PLAZA.contains(q.centroid)]; F["weave"] = [(float(WEAVE), WOVEN)]; F["ring"] = [RING]
