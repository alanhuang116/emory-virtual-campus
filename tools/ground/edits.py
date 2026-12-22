"""Hand corrections of the ground layout, read by eye from the 2025 aerial photo, the lidar intensity and (for looking only) reference photographs.

Each entry paints one material over everything below it, in order.  Coordinates are campus metres (x east, y north), read to about 0.3-0.5 m.
Materials: asphalt, concrete, brick, stone, bed (mulched planting), grass (back to lawn), gravel, clay, sand, track, court, water.
BANDS are narrow concrete strips laid inside brick; CURBED marks planted islands with a raised rim.
"""
import numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, box
from shapely import affinity


def ellipse(cx, cy, a, b, rot=0.0, n=72):
    t = np.arange(n) * 2 * np.pi / n; return affinity.rotate(Polygon(np.c_[cx + a * np.cos(t), cy + b * np.sin(t)]), rot, origin=(cx, cy))


def ring(cx, cy, a, b, rot, w): return ellipse(cx, cy, a + w / 2, b + w / 2, rot).difference(ellipse(cx, cy, a - w / 2, b - w / 2, rot))


def strip(pts, w): return LineString(pts).buffer(w / 2, cap_style="flat", join_style="mitre")


def oval(cx, cy, half, r): return LineString([(cx - half, cy), (cx + half, cy)]).buffer(r, quad_segs=24)


TRACK = dict(cx=-199.5, cy=183.0, half=45.5, r_in=34.5, lane=1.067, lanes=8)  # running track, read from the 2025 photo: straights 91 m, inner radius 34.5 m, eight lanes
SOCCER = (-249.5, 151.0, -144.5, 214.6)  # touch and goal lines of Woodruff Soccer Field
# asphalt oval round the football field of Druid Hills High School, outer and inner border (2024 and 2025 photos); its east bend lies outside the core box
SCHOOL_OUT = [(852, 443), (817, 450.3), (779, 455.6), (757, 458), (745, 459.6), (735, 459.6), (728, 457), (723.2, 451), (720.4, 441), (717.2, 420), (714, 405), (714.4, 397.5), (718, 391.5), (724.5, 387.3), (734, 384.2), (768, 377.8), (800, 371.8), (818, 367.5), (852, 361)]
SCHOOL_IN = [(852, 434.3), (819.9, 440.2), (779, 447.6), (745, 452.2), (738, 452), (732.3, 448.9), (729, 443.8), (727.3, 437), (722.7, 408.5), (722.6, 403.3), (725, 398.5), (729.6, 394), (737, 391), (819.9, 376.2), (852, 370.2)]
SCHOOL_TRACK = Polygon(SCHOOL_OUT, [SCHOOL_IN]).buffer(0); INFIELD = [Polygon(SCHOOL_IN), box(-251.8, 149.0, -141.3, 216.9)]  # mown turf inside the two running tracks
WORN = [(752.5, 418, 6.5, 4.0, .9), (806, 408, 5.0, 3.0, .55), (-246.0, 182.5, 3.2, 4.5, .75), (-148.0, 182.5, 3.2, 4.5, .75)]  # bare goal mouths and trodden spots: x, y, half axes, strength (the two on the soccer field are assumed)
UNDERGROUND = {"way/167777685"}  # Longstreet-Means parking deck lies below an oval lawn

PAINT = [
    # running track with its all-weather D-zones, straight chute and jump runway; natural-grass soccer field inside; gravel throwing sector
    ("track", oval(-199.5, 183, 45.5, 34.5 + 8 * 1.067)), ("track", box(-277.2, 216.6, -124.6, 226.1)), ("track", box(-290.6, 196, -285.2, 261.5)), ("grass", box(-251.8, 149.0, -141.3, 216.9)), ("gravel", Polygon([(-280, 249), (-257, 250.5), (-251.5, 242.5), (-273.5, 229)])),
    ("grass", INFIELD[0]), ("asphalt", SCHOOL_TRACK), ("concrete", strip([(744, 449), (820, 434)], 1.2)),  # school track; the narrow strip is the jump runway
    # Asbury Circle: brick circle with a pale concrete ring band, an oval planter in the middle, the brick drive to Cox Hall and on to the library
    ("brick", ellipse(21, 213.5, 16.5, 18.6, 12)), ("brick", Polygon([(-10, 273), (1, 273), (5.5, 258), (10, 247), (14, 238), (18, 232.5), (24, 231), (30, 226), (10, 224), (5, 226), (3, 235), (0, 243), (-3.5, 255)])),
    ("brick", Polygon([(29, 199), (38, 203), (47, 191.5), (55, 181), (63, 169), (68, 160), (60, 153), (55, 163), (48, 175), (41, 179), (34, 189)])),
    ("stone", ellipse(20.9, 213.4, 7.2, 9.7, 18)), ("bed", ellipse(20.9, 213.4, 5.9, 8.3, 18)),  # mountable apron of granite setts round the planted island
    # oval lawn with a brick ring walk on top of the parking deck north of Longstreet-Means Hall
    ("bed", Polygon([(79, 402), (108, 402), (120, 402), (138, 402), (138, 451), (100, 451), (88, 449), (79, 440)])), ("brick", ellipse(112.5, 426, 20.0, 24.5)), ("grass", ellipse(112.5, 426, 16.0, 20.2)), ("brick", Polygon([(104, 400), (124, 400), (122, 406), (106, 406)])), ("brick", Polygon([(93, 446), (103, 441), (108, 446), (100, 453), (94, 453)])),
    # Clifton Road: planted median south of the hospital crossing, light paver intersection
    ("asphalt", box(300.5, -24, 317.2, 111)), ("bed", Polygon([(308.2, 18.6), (309.6, 20.5), (309.6, 55.5), (308.6, 57.5), (307.2, 55.5), (307.0, 20.5)])), ("concrete", box(300, 111, 321, 136)),
    # garden court between residence halls (225, 322): light walks round an oval lawn, two planted beds, a curved bench with a bed behind it; what the program took for asphalt there lies in shade
    ("grass", box(206.8, 303, 237.5, 331)), ("grass", box(237.5, 302, 244.4, 333.5)), ("concrete", Polygon([(208.5, 331), (213, 331.6), (216, 329.3), (226, 328.9), (236.6, 330.2), (237.2, 320), (233.6, 319.6), (230, 321.2), (225.2, 322.3), (220.5, 321.2), (216.4, 318.4), (213.9, 314), (213.0, 306.5), (209.2, 306.5), (209.2, 313.2), (210.6, 314.5), (213.2, 319.5), (210.8, 326.5), (208.5, 328)])),
    ("bed", Polygon([(214.3, 327.8), (217, 327.2), (222.5, 326.7), (219, 325.6), (217, 324.9), (214.8, 326.2)])), ("bed", Polygon([(226.8, 326.8), (231, 327.4), (236, 327.8), (235.6, 325.4), (232.5, 324.8), (229.5, 326.2)])), ("bed", LineString([(219, 322), (221.8, 323.4), (225.4, 324), (229, 323.4), (231.8, 322)]).buffer(.45, cap_style="flat")), ("bed", Polygon([(213, 331.8), (216, 329.5), (226, 329.1), (236.6, 330.4), (236.6, 335), (213, 335)])),
    ("concrete", strip([(240.2, 333), (239.4, 325), (239.3, 318), (241, 310), (242.3, 301)], 2.4)),
    ("grass", Polygon([(334, 136.7), (345.5, 136.7), (345.5, 144.5), (337, 140)])),  # lawn in shade, not paving
    # brick between Cannon Chapel and Convocation Hall, up to the ramp with the eagle statue (given by the modeller of the chapel, lidar and photo)
    ("brick", Polygon([(-103.1, 31.0), (-99.2, 25.6), (-102.0, 24.0), (-107.6, 27.0), (-107.1, 28.3)])),
    # Student Center plaza (McDonough Plaza)
    ("concrete", Polygon([(-23, 310.5), (-2.5, 310.5), (-1.5, 298), (-1.5, 290), (-0.2, 283), (1.2, 276), (-7.4, 275), (-9.5, 281.5), (-16, 279.5), (-15.5, 289), (-20.5, 294.5), (-23, 299)])), ("brick", Polygon([(-23, 326), (-14.3, 326), (-14, 350), (-2.8, 350), (-4.0, 338), (-4.4, 326), (-2.2, 318), (-1.8, 304), (-4.2, 304), (-4.4, 310.5), (-21.8, 310.5)])),
]
# Levels that the measured grid cannot show, set by hand: (outline, height of the ground there in world Y or a function of x, y).  Soil inside planter walls, floors that meet a building.
_e = np.array([-103.1, 31.0]); _s = np.array([-104.7, 25.4]); LEVELS = [
    (Polygon([(-103.1, 31.0), (-99.2, 25.6), (-102.0, 24.0), (-107.6, 27.0), (-107.1, 28.3)]), lambda x, y: -1.835 - .145 * np.clip(((np.c_[x, y] - _e) @ (_s - _e)) / ((_s - _e) @ (_s - _e)) - .15, 0, 1)),
]
BANDS = [ring(21, 213.5, 14.2, 16.1, 12, .55), strip([(33.5, 201), (36.5, 197), (45.2, 185.3)], .55), strip([(41.5, 182.3), (47.2, 187.6)], .5)]
CURBED = [Polygon([(308.2, 18.6), (309.6, 20.5), (309.6, 55.5), (308.6, 57.5), (307.2, 55.5), (307.0, 20.5)])]
# Cannon Chapel, heights given by its modeller in the frame of the building (x along the chapel, y to the north-west, z above 280 m)
_c = lambda x, y: (round(-78 + .8100 * x - .5864 * y, 2), round(57 + .5864 * x + .8100 * y, 2)); _p = lambda *q: [[*_c(x, y), z] for x, y, z in q]
SET = [
    dict(what="Cannon Chapel, level strip, hedge and bank along the north-west side", points=_p((6, 13.8, -3.34), (10, 13.8, -3.45), (14, 13.8, -3.50), (17, 13.8, -3.57), (22.7, 13.8, -3.69), (6, 15.3, -3.34), (10, 15.3, -3.45), (14, 15.3, -3.50), (17, 15.3, -3.57), (22.7, 15.3, -3.69), (6, 16.6, -3.75), (14, 16.6, -3.9), (22.7, 16.6, -4.1), (6, 19.6, -5.3), (14, 19.6, -5.5), (22.7, 19.6, -5.7), (6, 22, -6.6), (14, 22, -7.1), (22.7, 22, -7.4))),
    dict(what="Cannon Chapel, ground under the magnolia", points=_p((23, 5, -3.6), (30, 5, -3.7), (23, 14, -3.7), (30, 14, -3.8))),
    dict(what="Cannon Chapel, bed behind the granite wall", points=_p((22.4, 4.4, -3.4), (28, 4.4, -3.4), (22.4, -10, -1.9), (25, -4, -2.7))),
    dict(what="Cannon Chapel, bed behind the piers", points=_p((-5, 16.2, -3.4), (1.9, 16.2, -3.4), (-5, 19, -3.8), (1.9, 19, -3.9), (-1.5, 21, -4.0))),
]
# Soil inside planter walls: (name, outline, height)
SOIL = [("Cannon Chapel, round planter", Point(-112.29, 31.81).buffer(2.7, quad_segs=8), -2.17)]
