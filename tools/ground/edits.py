"""Hand corrections of the ground layout, read by eye from the 2025 aerial photo, the lidar intensity and (for looking only) reference photographs.

Each entry paints one material over everything below it, in order.  Coordinates are campus metres (x east, y north), read to about 0.3-0.5 m.
Materials: asphalt, concrete, brick, stone, bed (mulched planting), grass (back to lawn), gravel, clay, sand, track, court, water.
BANDS are narrow concrete strips laid inside brick; CURBED marks planted islands with a raised rim.  DRIVEN are crossings in brick or concrete that lie in the street,
ISLANDS stand in it behind a kerb, APRONS among them have a very low one.
"""
import json, os
import numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, box
from shapely import affinity
from shapely.ops import unary_union
import dooley, village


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
UNDERGROUND = {"way/167777685", "way/775044182", "way/171973383"}  # Longstreet-Means parking deck lies below an oval lawn; the biochemistry connector is a tunnel; people walk on the roof of the Quadrangle Energy Plant: open paving and trees in the lidar
# what the program took for roofs in the lidar and is none: trees, hedges, terraces, stairs, bridges, a crane, a tent (each looked at in the photo)
UNDERGROUND |= {"lidar/%d" % n for n in (5337, 5360, 5366, 5380, 5384, 5391, 5393, 5453, 5467, 5494, 5510, 5522, 5539, 5543, 5546, 5567, 5570, 5574, 5585, 5588, 5691)} | {"way/51286431", "lidar/5582"}  # 5582: the glass bridge over Lowergate Drive, 6 m above the street

# Quadrangle Energy Plant: its model (tools/buildings/landmarks/quad_energy_plant.py) paves both courts on its roof, the raised walk to the Quad up to u = 66 and all walls.  The ground lies just below its floors and steps inside its walls.
# u runs to the north-east along the Modern Languages Building, v to the north-west, as in the model; heights of the raised walk after the model; where it ends at the plaza of the skeleton sculpture dooley.py takes over.
_q = lambda u, v: (round(-34 + .81004 * u - .58637 * v, 2), round(131 + .58637 * u + .81004 * v, 2)); _uv = lambda x, y: (.81004 * (x + 34) + .58637 * (y - 131), -.58637 * (x + 34) + .81004 * (y - 131)); _k = lambda p, q: _q(.9857 * p + .1685 * q, -.1685 * p + .9857 * q)
_n = [(66.1, 3.15), (63, 2.11), (58.5, .91), (55.7, .01), (52.9, -.84), (49.6, -1.59), (47.8, -1.89), (45, -2.29), (40.85, -2.72)]; _o = [(41.0, -11.15), (44.5, -10.08), (48.5, -9.08), (51.5, -8.48), (55, -7.48), (58.5, -6.33), (62, -5.28), (65.7, -3.98), (67.2, -3.28)]
_w = lambda u: -3.67 - .1715 * (u + 32); _W = [(-23.9, _w(-23.9)), (-26.95, _w(-26.95)), (-27.05, _w(-27.05)), (-35.4, _w(-35.4)), (-39.1, _w(-39.1)), (-39.42, -4.1), (-39.7, -5.3), (-39.8, -6.4), (-39.7, -7.6), (-39.4, -8.9), (-38.95, -10.12), (-33.3, -10.12)]
PLANT_COURT = Polygon([_q(*p) for p in [*_W[3:], (-33.3, -11.6), (-1.5, -11.6), (-.15, -9.95), (-.15, -7.15), (2.75, -7.15), (2.75, 9.0), (4.35, 9.0), (4.3, 11.0), (4.72, 13.5), (-3, 15), (-13.0, 15), (-13.0, 11.0), (-20, 11.0), (-24, 10.0), (-25.5, 0)]]).buffer(0)
PLANT_TERRACE = Polygon([_q(*p) for p in [(2.75, -7.15), (27.25, -7.15), (27.25, -11.15), (41.0, -11.15), (40.85, -2.72), (41.0, 3.4), (42.0, 8.0), (30, 12.0), (18, 13.5)]] + [_k(12.2, 27.8), _k(2.3, 27.8)] + [_q(*p) for p in [(4.72, 13.5), (4.3, 11.0), (4.35, 9.0), (2.75, 9.0)]]).buffer(0)
PLANT_WALK = Polygon([_q(*p) for p in _o] + [(23.2, 171.2), *dooley.SOUTH[::-1]] + [_q(*p) for p in _n]).buffer(0)

_ox = lambda a, o: (round(-270 + .6573 * a + .7536 * o, 2), round(-160 - .7536 * a + .6573 * o, 2))  # Oxford Road: metres along the line between its lanes from (-270, -160) to the south-east, and to the left of it
# Woodruff Circle: the island among the shuttles is a planted rain garden, and through it runs a dry stream of pale gravel with dark boulders (aerial of October 2025; the Office of Sustainability calls it a bioswale); a band of concrete 1.7 m wide lies between the kerb and the mulch
CIRCLE = Polygon([(233.35, 253.13), (235.96, 249.97), (240.31, 246.11), (242.38, 243.1), (243.68, 242.07), (246.92, 240.7), (251.23, 239.61), (253.21, 239.39), (257.21, 239.47), (261.49, 240.48), (265.8, 242.48), (269.34, 245.08), (271.01, 246.81), (273.25, 250.11), (274.48, 253.48), (274.72, 256.66), (274.41, 259.45), (273.39, 263.37), (272.47, 265.59), (270.48, 269.0), (267.66, 272.38), (265.91, 274.04), (262.08, 276.92), (258.54, 278.77), (254.69, 280.0), (250.77, 280.6), (248.37, 280.73), (243.23, 280.55), (240.5, 279.64), (237.21, 278.18), (235.15, 276.99), (234.1, 275.72), (233.29, 272.61), (231.15, 267.18), (230.36, 262.8), (230.5, 259.68), (230.77, 258.32), (231.82, 255.67)])
CIRCLE_STREAM = Polygon([(237.5, 266.8), (243, 266), (248, 265), (252, 262.8), (256, 260.8), (259, 261.5), (261.5, 264.3), (266, 265), (270, 263), (271.3, 258), (268.5, 254), (262, 254.5), (257, 255.5), (253.5, 257), (250, 260.5), (246, 263), (241, 263.3), (237.5, 264)])
def low_beds():
    """Beds for plants that photographs show beside a house where the ground had a pavement (tools/vegetation/low_plants.json, entries with "soil"; hedges.py plants them)."""
    out = []
    for e in json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vegetation", "low_plants.json"), encoding="utf8")):
        if not e.get("soil"): continue
        w = e.get("width") or .6
        if e.get("line"): l = LineString(e["line"]); out.append((l.offset_curve(w / 2) if e.get("side") == "left" else l).buffer(w / 2 + .15, cap_style="square"))
        else: out.append(Polygon(e["ring"]).buffer(.1, join_style="mitre") if e.get("ring") else Point(e["x"], e["y"]).buffer((e.get("r") or .6) + .15))
    return out


PAINT = [
    ("concrete", CIRCLE), ("bed", CIRCLE.buffer(-1.7)), ("gravel", CIRCLE_STREAM.buffer(.6).buffer(-.6).intersection(CIRCLE.buffer(-1.75))),
    # round the WaterHub: concrete beside the big shed and at the beds across the street, no shrubs where the photographs show lawn, a planted strip with a kerb east of the greenhouse; parked cars that the program took for paving
    ("concrete", Polygon([(-340.5, 606.0), (-337.4, 605.0), (-332.6, 605.0), (-331.0, 605.8), (-329.4, 609.6), (-329.2, 614.0), (-337.2, 614.6), (-338.8, 611.6), (-340.5, 608.6)])), ("concrete", Polygon([(-341.5, 615.2), (-345.7, 615.0), (-350.2, 617.3), (-351.9, 616.1), (-354.4, 620.0), (-354.2, 622.3), (-351.3, 621.4), (-349.2, 619.0), (-347, 619.5), (-343.2, 618), (-341.8, 617)])), ("concrete", Polygon([(-362.4, 619.0), (-360.4, 618.3), (-358.8, 622.2), (-360.0, 622.4)])),
    ("asphalt", box(-361.8, 574.6, -354.3, 580.7)), ("asphalt", Polygon([(-332.5, 583.2), (-329.5, 580.2), (-326.6, 579.9), (-320.2, 585.7), (-320.5, 586.9), (-323.5, 587.3), (-331.2, 586.1), (-332.3, 585.8)])), ("asphalt", Polygon([(-349.4, 587.5), (-348.1, 585.9), (-346.4, 585.5), (-344.6, 586.7), (-343.4, 588.6), (-344.4, 589.0), (-349.2, 588.9), (-349.8, 588.3)])),
    ("concrete", Polygon([(-353.6, 535.6), (-348.2, 532), (-347.6, 530.2), (-348.2, 529), (-350.2, 528.9), (-354.9, 532.2), (-355.5, 533.4), (-355.1, 534.9)])), ("grass", Polygon([(-357.5, 526.5), (-352.9, 524), (-353.3, 521.8), (-358.8, 524.2), (-358.9, 526.2)])), ("grass", Polygon([(-350.7, 543.4), (-347.8, 543.7), (-346.1, 547.2), (-343.9, 546.7), (-340.9, 545.3), (-339.9, 545.7), (-340.6, 547.4), (-345, 550.6), (-346, 550.8), (-347.1, 550.1), (-350.7, 544.7)])),
    ("bed", Polygon([(-296.6, 626.2), (-296.1, 625.9), (-296.8, 617.6), (-297.7, 614), (-296.6, 610.9), (-299.6, 610.8), (-301, 612.4), (-301.2, 617.3), (-301.6, 619.6), (-299.2, 621), (-298.5, 623.9)])), ("bed", Polygon([(-299.2, 620.2), (-301.6, 619.2), (-301.6, 623.7), (-304.5, 626.6), (-302.6, 630), (-301.2, 630.8), (-299.9, 630.8), (-297.2, 629.5), (-296.4, 628), (-296.1, 625.8), (-297, 625.8), (-298, 623.8)])),
    ("concrete", Polygon([(-409.3, 886.3), (-401.3, 884.1), (-400.9, 886.8), (-408.9, 888.8)])),  # from the path on the terrace of the towers to the footbridge
    # running track with its all-weather D-zones, straight chute and jump runway; natural-grass soccer field inside; gravel throwing sector
    ("track", oval(-199.5, 183, 45.5, 34.5 + 8 * 1.067)), ("track", box(-277.2, 216.6, -124.6, 226.1)), ("track", box(-290.6, 196, -285.2, 261.5)), ("grass", box(-251.8, 149.0, -141.3, 216.9)), ("gravel", Polygon([(-280, 249), (-257, 250.5), (-251.5, 242.5), (-273.5, 229)])),
    ("sand", box(-260.2, 203.4, -255.55, 212.0)), ("sand", box(-256.3, 153.6, -253.2, 161.6)),  # pits of the long jump
    ("grass", INFIELD[0]), ("asphalt", SCHOOL_TRACK), ("concrete", strip([(744, 449), (820, 434)], 1.2)),  # school track; the narrow strip is the jump runway
    # Asbury Circle: brick circle with a pale concrete ring band, an oval planter in the middle, the brick drive to Cox Hall and on to the library
    ("brick", ellipse(21, 213.5, 16.5, 18.6, 12)), ("brick", Polygon([(-10, 273), (1, 273), (5.5, 258), (10, 247), (14, 238), (18, 232.5), (24, 231), (30, 226), (10, 224), (5, 226), (3, 235), (0, 243), (-3.5, 255)])),
    ("brick", Polygon([(29, 199), (38, 203), (47, 191.5), (55, 181), (63, 169), (68, 160), (60, 153), (55, 163), (48, 175), (41, 179), (34, 189)])),
    ("stone", ellipse(20.9, 213.4, 7.2, 9.7, 18)), ("bed", ellipse(20.9, 213.4, 5.9, 8.3, 18)),  # mountable apron of granite setts round the planted island
    # oval lawn with a brick ring walk on top of the parking deck north of Longstreet-Means Hall
    ("bed", Polygon([(79, 402), (108, 402), (120, 402), (138, 402), (138, 451), (100, 451), (88, 449), (79, 440)])), ("brick", ellipse(112.5, 426, 20.0, 24.5)), ("grass", ellipse(112.5, 426, 16.0, 20.2)), ("brick", Polygon([(104, 400), (124, 400), (122, 406), (106, 406)])), ("brick", Polygon([(93, 446), (103, 441), (108, 446), (100, 453), (94, 453)])),
    # Clifton Road: planted median south of the hospital crossing, light paver intersection
    ("asphalt", box(300.5, -24, 317.2, 111)), ("bed", Polygon([(308.2, 18.6), (309.6, 20.5), (309.6, 55.5), (308.6, 57.5), (307.2, 55.5), (307.0, 20.5)])), ("concrete", box(300, 111, 321, 136)),
    ("concrete", Polygon([(288.6, 126.6), (293.8, 129.6), (295.2, 130.2), (300, 130.4), (300, 138), (297.2, 138.2), (295.6, 134.6), (292.6, 132.2), (289.4, 129.4)])),  # paved corner between the street from the west and the crossing
    ("bed", box(323.7, 84, 333, 107)),  # planting before the hospital tower, round the foot of the glass bridge (photograph)
    ("asphalt", box(268, 494.5, 291, 499.0)),  # Clifton Road at the south end of its bridge: strips left over between road and deck
    # garden court between residence halls (225, 322): light walks round an oval lawn, two planted beds, a curved bench with a bed behind it; what the program took for asphalt there lies in shade
    ("grass", box(206.8, 303, 237.5, 331)), ("grass", box(237.5, 302, 244.4, 333.5)), ("concrete", Polygon([(208.5, 331), (213, 331.6), (216, 329.3), (226, 328.9), (236.6, 330.2), (237.2, 320), (233.6, 319.6), (230, 321.2), (225.2, 322.3), (220.5, 321.2), (216.4, 318.4), (213.9, 314), (213.0, 306.5), (209.2, 306.5), (209.2, 313.2), (210.6, 314.5), (213.2, 319.5), (210.8, 326.5), (208.5, 328)])),
    ("bed", Polygon([(214.3, 327.8), (217, 327.2), (222.5, 326.7), (219, 325.6), (217, 324.9), (214.8, 326.2)])), ("bed", Polygon([(226.8, 326.8), (231, 327.4), (236, 327.8), (235.6, 325.4), (232.5, 324.8), (229.5, 326.2)])), ("bed", LineString([(219, 322), (221.8, 323.4), (225.4, 324), (229, 323.4), (231.8, 322)]).buffer(.45, cap_style="flat")), ("bed", Polygon([(213, 331.8), (216, 329.5), (226, 329.1), (236.6, 330.4), (236.6, 335), (213, 335)])),
    ("concrete", strip([(240.2, 333), (239.4, 325), (239.3, 318), (241, 310), (242.3, 301)], 2.4)),
    ("grass", Polygon([(334, 136.7), (345.5, 136.7), (345.5, 144.5), (337, 140)])),  # lawn in shade, not paving
    # brick between Cannon Chapel and Convocation Hall, up to the ramp with the eagle statue (given by the modeller of the chapel, lidar and photo)
    ("brick", Polygon([(-103.1, 31.0), (-99.2, 25.6), (-102.0, 24.0), (-107.6, 27.0), (-107.1, 28.3)])),
    # loading yard behind Cox Hall, up to the two big doors: flat at -4.2 to -5.1 in the lidar, in deep shade on the photo; the service road comes down into it.  That it is asphalt is assumed
    ("asphalt", Polygon([(121.5, 207.5), (131.2, 187.8), (139.2, 193.8), (136.3, 197.5), (140.5, 201.4), (150.2, 207.6), (143.2, 216.6), (136.0, 219.3), (129.5, 221.0), (126.7, 221.3), (126.6, 219.7), (124.7, 218.4), (122.5, 216.5), (123.2, 210.3)])),
    # terraces on the roof of the Quadrangle Energy Plant and the raised walk to them: pale paving in the photo
    ("concrete", PLANT_COURT.union(PLANT_TERRACE)), ("concrete", PLANT_WALK),
    # Oxford Road before the bookstore: concrete from the kerb to the lawn, 4 m wide (lidar: brightness and a step of 9 cm 5 m left of the line _ox), four mulched tree beds along the kerb (photographs), parking bays towards the south-east
    ("concrete", Polygon([_ox(18.3, 5), _ox(56, 5), (-229.2, -200.3), (-224.9, -204.0), (-221.6, -207.3), (-219.9, -205.9), (-215.6, -210.3), (-209.6, -215.4), (-204.2, -220.0), (-199.0, -225.3), (-196.5, -227.2), (-202.6, -219), (-208.8, -212.3), (-215.4, -206), (-222, -199.6), _ox(60, 9), _ox(18.3, 9)])),
    ("asphalt", Polygon([(-221.6, -207.3), (-219.9, -205.9), (-215.6, -210.3), (-209.6, -215.4), (-204.2, -220.0), (-199.0, -225.3), (-195.5, -229), (-198, -231), (-206, -222.8), (-214.5, -214.8)])),
    *[("bed", Polygon([_ox(a, 5.55), _ox(a + 3.2, 5.55), _ox(a + 3.2, 7.05), _ox(a, 7.05)])) for a in (31.4, 38.4, 45.5, 52.4)],
    # the way in from Oxford Road between the seat wall of the coffee terrace and the wall of the curved stair, and the pavement up to the planting bed (photographs and lidar; the map leads through the seat wall)
    ("concrete", Polygon([(-236.2, -184.9), (-231.2, -189.9), (-228.2, -189.6), (-226.9, -191.2), (-224.35, -192.4), (-222.19, -192.5), (-220.74, -192.35), (-219.36, -191.9), (-218.5, -191.2), (-216.7, -192.7), (-218.27, -193.6), (-220.19, -194.35), (-222.13, -195.05), (-223.6, -196.5), (-223.65, -198.4), (-223.3, -199.6), (-236.5, -185.2)])),
    # building site beside the graduate housing on Haygood Road, bare earth in the photograph of October 2025 (nothing is known of what stands there now)
    ("clay", Polygon([(599, 240), (621, 276), (627, 278), (640, 268.5), (668, 250.5), (688, 234), (686, 216), (681, 206.5), (678.8, 200.5), (671.5, 192), (665, 182.5), (659.5, 174.5), (654, 167), (649, 162.5), (641, 151.5), (636.5, 155.2), (633.5, 158.3), (629.5, 162.4), (624.3, 165), (626.4, 167.8), (627.8, 172.8), (632.3, 172.9), (636, 181), (651, 204.5), (628, 221.5), (607, 238)])),
    ("concrete", Polygon([(638.3, 150.6), (641, 151.5), (649, 162.5), (654, 167), (655.5, 166.5), (648, 155.8), (644, 150.5)])),  # the drive into it
    # sidewalk between the street and the head wall of the culvert (photograph; lidar: brightness of concrete, level with the street)
    ("concrete", Polygon([(-325.0, -336.2), (-319.6, -334.75), (-318.0, -334.45), (-313.4, -332.45), (-311.8, -331.3), (-306.3, -330.6), (-305.8, -332.6), (-311.8, -334.1), (-319.0, -336.3), (-324.4, -338.0)])),
    # Emory Clinic Building A: the turning circle under the white sails (as its model paves it) with parked cars in its middle, no lawn; pale walk along the street; pale yard behind the building
    ("asphalt", Polygon([(391.0, 160.4), (389.7, 165.1), (389.6, 169.9), (390.8, 174.6), (393.2, 178.9), (396.0, 181.8), (398.8, 183.5), (401.9, 184.2), (405.0, 184.3), (425.3, 184.6), (429.0, 183.0), (433, 182.1), (433.5, 156), (429, 152.2), (420.8, 150.4), (413.9, 149.0), (405.9, 149.1), (401.2, 150.4), (396.9, 152.8), (393.5, 156.2)])),
    ("concrete", Polygon([(396.9, 152.8), (401.2, 150.4), (405.9, 149.1), (409.9, 149.1), (409.9, 145.7), (405.5, 145.6), (403.0, 144.9), (397.0, 147.1), (391.9, 150.9), (388.0, 155.9), (385.5, 161.8), (384.8, 168.2), (385.9, 174.5), (388.6, 180.3), (393.4, 185.0), (393.4, 187.0), (425.3, 187.5), (425.3, 184.6), (405.0, 184.3), (401.9, 184.2), (398.8, 183.5), (396.0, 181.8), (393.2, 178.9), (390.8, 174.6), (389.6, 169.9), (389.7, 165.1), (391.0, 160.4), (393.5, 156.2)])),
    ("concrete", Polygon([(403.3, 145.0), (409.9, 145.6), (420.8, 148.9), (430.5, 152.3), (434.5, 156), (436, 159.3), (443, 151.2), (432, 147.2), (420, 143), (404, 139.6)])), ("concrete", Polygon([(359.9, 217.0), (390.3, 217.0), (394.5, 217.5), (394.0, 226), (391, 232), (384, 235.5), (378, 236), (378, 241), (366.7, 243), (366.7, 225.6), (359.9, 225.6)])),
    # garden before Emory Clinic Building B on Clifton Road's side street: sidewalk along the kerb, path to the parking level, two lawns, shrub bed, brick walk to the door (read from the photograph by the modeller of the building)
    ("concrete", Polygon([(372.9, 120.1), (397.1, 123.4), (415.0, 126.7), (427.0, 126.7), (437.1, 125.3), (437.0, 127.0), (426.9, 128.4), (415.4, 128.4), (401.0, 125.4), (374.2, 121.8)])), ("concrete", Polygon([(372.9, 120.1), (373.3, 109.7), (375.1, 109.7), (374.7, 120.3)])),
    ("grass", Polygon([(375.0, 119.7), (375.3, 109.9), (379.9, 109.5), (389.2, 119.3), (397.4, 119.6), (397.5, 123.2), (383.2, 121.4)])), ("grass", Polygon([(401.7, 118.0), (415.7, 118.5), (414.6, 126.3), (401.3, 123.8)])),
    ("bed", Polygon([(419.6, 118.7), (441.7, 119.4), (441.4, 126.0), (427.0, 126.5), (418.4, 126.6)])), ("brick", Polygon([(419.3, 120.4), (416.1, 120.3), (414.9, 127.8), (418.2, 128.1)])),
    # the Depot: its walk along the drive is 1.2 m wide and ends at the pale line of the kerb (photograph); the picture had read 0.5 to 1.4 m of the shaded drive as walk, with scraps of lawn in it; a sliver of grass lay before the side door
    ("asphalt", Polygon([(101.3, 489.0), (104, 488.5), (112, 488.5), (120, 488.6), (126, 488.7), (133, 488.4), (133, 487.8), (126, 486.9), (112, 486.6), (101.3, 486.8)])),
    ("concrete", Polygon([(101.3, 489.0), (104, 488.5), (112, 488.5), (120, 488.6), (126, 488.7), (133, 488.4), (133, 489.62), (125.2, 489.62), (125.2, 491.05), (123.0, 491.2), (123.0, 489.62), (112, 489.8), (103.6, 489.95)])),
    *village.PAINT, *[("bed", p) for p in low_beds()], ("bed", Polygon([(440.3, 180.2), (442.8, 179.0), (443.0, 171.6), (442.6, 163.2), (440.6, 163.2)])),  # the last: asphalt that ran up the slope beside the glazed bridge of the clinic, where the laser saw no ground
    ("concrete", Polygon([(140, 700), (150.2, 692.9), (154, 690), (156.2, 690.2), (158.4, 687.3), (161.4, 690.35), (158.5, 687.05), (154.9, 684.4), (150, 680), (145, 681.9), (140, 686)]).buffer(0)),  # east corner of the Randall Rollins Building: a tongue of asphalt read into the picture gave the paving a kerb; brick and walk lie flush (photograph 082)
    # Student Center plaza (McDonough Plaza)
    ("concrete", Polygon([(-23, 310.5), (-2.5, 310.5), (-1.5, 298), (-1.5, 290), (-0.2, 283), (1.2, 276), (-7.4, 275), (-9.5, 281.5), (-16, 279.5), (-15.5, 289), (-20.5, 294.5), (-23, 299)])), ("brick", Polygon([(-23, 326), (-14.3, 326), (-14, 350), (-2.8, 350), (-4.0, 338), (-4.4, 326), (-2.2, 318), (-1.8, 304), (-4.2, 304), (-4.4, 310.5), (-21.8, 310.5)])),
]
# Lines of walls.py that are no walls: inside these outlines the ground is a bank.
NOT_WALLS = [Polygon([(25.2, 182), (38.5, 182), (38.5, 174.6), (25.2, 177.2)]),  # edge of the lawn south of the Cox Hall bridge
             LineString([(-142.8, -297.4), (-139.8, -303.3)]).buffer(.45),  # terrace of the corner building in Emory Village: the true wall runs beside it (its modeller)
             Polygon([(-156, -97), (-149.3, -104), (-150, -105.2), (-157, -98.4)]),  # edge of a hole in the survey before Boisfeuillet Jones (its modeller, from the lidar)
             Polygon([(212.86, 81.73), (217.8, 71.68), (249.57, 87.29), (244.63, 97.34)]),  # machines in the yard of the hospital annex, taken for two low walls (lidar: the yard is level)
             Polygon([(360.7, 213.4), (360.7, 209.1), (371.2, 209.1), (371.2, 211.4), (364.2, 211.8), (362.8, 213.4)]),  # south-west corner of the yard behind Emory Clinic A: a step of the ground beside the light well that the survey invents (its modeller: the yard is level up to the wall)
             Polygon([(248.0, 90.4), (250.0, 92.4), (253.8, 91.0), (253.2, 89.9), (251.5, 89.4)]),  # end of the old line behind them
             *[LineString(l).buffer(1.2) for l in ([(92.9, 768.2), (98.6, 758.4), (101.1, 750.4)], [(104.9, 751.8), (109.4, 753.5)], [(100.0, 751.6), (110.3, 737.2), (120.1, 729.8)])],  # edges of the building pit of the Randall Rollins Building, which was dug when the lidar flew over
             LineString([(790.9, 94.2), (804.9, 98.7), (819.2, 106.2)]).buffer(1.2),  # wall along North Decatur Road that went when The Ridge was built: its main door is there now (its modeller, from photographs)
             Polygon([(399.5, 172.0), (425.2, 172.0), (425.2, 185.5), (399.5, 185.5)]),  # loop for cars before clinic A: the model lays its own paving there, and the step in the ground under it is no wall (its modeller)
             Polygon([(555.2, -30.2), (558.4, -30.2), (558.6, -51.6), (555.4, -51.6)]),  # black picket fence before the west glass of the North Decatur Building: the laser took its rails for a wall 0.8 m high (photograph: a fence only)
             Polygon([(-46.3, 793.3), (-46.4, 790.0), (-41.0, 790.0), (-29.6, 808.4), (-30.6, 814.6), (-36.4, 813.4), (-42.6, 802.6)]),  # sunken walk with a stair at the corner of Clifton Road: the model clifton-road-walk brings its walls
             *dooley.NOT_WALLS]
# Walls read from the lidar by hand: line with the higher side on its left, ground above and below at each corner.
WALLS = [
    dict(what="retaining wall between the terrace of Cox Hall and Alabama Hall and the loading yard, on to the corner of Alabama Hall",
         xy=[(123.2, 210.3), (122.42, 216.55), (124.66, 218.5), (126.6, 219.7), (126.6, 222.6), (124.9, 224.9), (123.9, 227.2), (122.9, 229.6)], top=[.35, .35, .33, -.1, -.1, .55, .7, .8], foot=[-4.4, -4.2, -3.8, -3.0, -2.6, -2.2, -1.8, -1.5]),
    dict(what="garden court of Boisfeuillet Jones, thick wall towards the lawn", xy=[(-173.85, -78.15), (-173.9, -79.0), (-172.6, -81.3), (-171.2, -83.0), (-170.75, -85.6)], top=[-3.2, -3.2, -3.2, -2.7, -2.0], foot=[-4.75, -4.7, -4.7, -4.68, -4.7]),
    dict(what="garden court of Boisfeuillet Jones, curved wall under the slope", xy=[(-184.6, -75), (-184.5, -73.2), (-183.2, -70.9), (-180.6, -69.8), (-178.6, -71.6), (-177.6, -73.2), (-177.0, -75.0), (-176.3, -76.2), (-174.7, -76.0)], top=[-3.6, -2.5, -1.6, -1.7, -2.6, -3.1, -3.2, -3.2, -3.2], foot=[-5.3, -5.2, -5.2, -5.1, -5.1, -4.9, -4.8, -4.8, -4.8]),
    dict(what="garden court of Boisfeuillet Jones, seat wall", xy=[(-189.6, -78.9), (-184.6, -75)], top=[-4.4, -4.4], foot=[-5.3, -5.3]),
    # three terraces beside the pond of the towers
    dict(what="round terrace beside the pond", xy=[(-391.0, 871.3), (-391.0, 868), (-389.4, 866.2)] + [(round(-383.9 + 8.15 * np.cos(np.radians(w)), 2), round(859.4 + 8.15 * np.sin(np.radians(w)), 2)) for w in range(130, 338, 9)] + [(-376.63, 856.3), (-375.97, 857.8), (-373.6, 857.3), (-371.5, 856.4), (-369.5, 855.4)],
         top=[2.9, 3.1, 3.3] + [3.22] * 24 + [3.24, 3.3, 3.5, 3.6, 3.7], foot=[1.5, .2, -.8] + [round(float(np.interp(w, [130, 150, 180, 225, 270, 300, 320, 337], [-1.4, -3.9, -3.9, -4.4, -4.5, -2.7, -1.3, -.6])), 2) for w in range(130, 338, 9)] + [-.4, -.2, .2, .9, 1.7]),
    dict(what="low terrace south of the pond bridge", xy=[(-415.2, 827.3), (-413.3, 829.1), (-412.1, 830.7), (-409.64, 833.6)], top=[-.5, -.45, -.45, -.45], foot=[-3.0, -4.2, -4.3, -4.3]),
    dict(what="low terrace north of the pond bridge", xy=[(-410.99, 835.14), (-411.0, 837.1), (-411.0, 843.6), (-409.0, 845.3), (-407.2, 847.5)], top=[-.45, -.45, -.5, -.55, -.6], foot=[-4.3, -4.3, -4.1, -3.8, -3.5]),
    dict(what="terrace along the towers", xy=[(-427, 883.3), (-422, 883.2), (-416, 883.2), (-410, 883.2), (-401.9, 883.25), (-401.7, 884), (-401.3, 886.8), (-401.2, 900.7), (-398.9, 900.9), (-398.9, 911)], top=[8.7] * 8 + [8.9, 8.9], foot=[7.4, 6.4, 5.2, 3.3, 2.4, 2.4, 2.6, 3.0, 3.2, 3.6]),
    # sunken way in front of the basement of the school building at (765, 270), read from the lidar: floor at 18.9, plaza at 20.2 to 21.4
    dict(what="sunken way, west part", xy=[(775.2, 254.4), (774.9, 251.4), (772.4, 252.2), (770.4, 253.0), (766.6, 255.1), (761.7, 257.9), (757.3, 260.0), (753.0, 262.4), (751.0, 263.9), (748.6, 264.3), (748.6, 265.8), (749.7, 267.5), (751.2, 268.9), (751.5, 270.3), (753.2, 271.8), (755.6, 272.2)], top=[21.1, 21.1, 21.1, 21.1, 21.2, 21.3, 21.6, 21.5, 21.3, 21.3, 21.0, 20.7, 20.6, 20.6, 20.6, 20.6], foot=[19.0] + [18.9] * 15),
    dict(what="sunken way, east part", xy=[(807.0, 235.0), (801.9, 235.2), (800.2, 236.8), (797.6, 237.6), (796.6, 239.2), (793.6, 239.9), (792.6, 241.3), (791.1, 242.0), (789.4, 243.4), (789.0, 246.8)], top=[20.2, 20.3, 20.4, 20.5, 20.6, 20.6, 20.7, 20.8, 20.9, 21.0], foot=[18.9] * 10),
    # the energy plant: the ground steps in the middle of the walls of its model
    dict(what="energy plant, wall towards Tarbutton Hall and the service drive", src="model", xy=[_q(*p) for p in _W], top=[-5.4] * 12, foot=[-11.05, -11.05, -7.65, -7.65, -10.5, -10.5, -10.5, -10.5, -10.5, -10.4, -10.0, -9.3]),
    dict(what="energy plant, end of the walk beside Tarbutton Hall above the light well", src="model", xy=[_q(-27.0, _w(-27.0) + .1), _q(-27.0, -1.6)], top=[-7.65] * 2, foot=[-11.05] * 2),
    dict(what="energy plant, raised walk and plaza of the skeleton sculpture above the ravine", src="model", xy=[_q(*p) for p in [(-1.5, -11.2), (-.15, -9.95), (-.15, -7.15), (2.75, -7.15), (16.2, -7.15), (27.25, -7.15), (27.25, -11.15), *_o]] + [p[:2] for p in dooley.STEP_EAST],
         top=[-5.4, -5.4, -5.4] + [-4.44] * 4 + [round(float(v), 2) for v in dooley.level(*np.array([_q(*p) for p in _o]).T)] + [round(p[2], 2) for p in dooley.STEP_EAST], foot=[-8.5, -8.5, -8.55, -8.6, -9.1, -9.15, -9.2, -8.6, -8.2, -7.95, -7.85, -7.76, -7.4, -7.1, -6.65, -6.45] + [p[3] for p in dooley.STEP_EAST]),
    dict(what="plaza of the skeleton sculpture and raised walk above the yard of Anthropology", src="model", xy=[p[:2] for p in dooley.STEP_WEST] + [_q(*p) for p in _n[1:]] + [_q(41.0, 3.5)], top=[round(p[2], 2) for p in dooley.STEP_WEST] + [round(float(v), 2) for v in dooley.level(*np.array([_q(*p) for p in _n[1:]]).T)] + [-4.44], foot=[p[3] for p in dooley.STEP_WEST] + [-6.5, -6.96, -7.5, -7.9, -8.05, -8.1, -8.1, -8.05, -8.05]),
    dict(what="end of the passage between Tarbutton Hall and Anthropology", src="model", xy=[_k(12.2, 27.8), _k(2.3, 27.8)], top=[-4.44] * 2, foot=[-7.9, -8.05]),
    dict(what="step between the two courts of the energy plant", src="model", xy=[_q(*p) for p in [(4.72, 13.5), (4.3, 11.0), (4.35, 9.0), (2.75, 9.0), (2.75, -7.15)]], top=[-4.44] * 5, foot=[-5.4] * 5),
    # measured in photographs by the modeller of the building: granite ashlar, thin light coping at 8.4, black railing
    dict(what="Student Center, wall of the north-west terrace", xy=[(16.65, 369.08), (14.10, 369.02), (12.4, 364.3), (10.73, 359.73)], top=[8.2, 8.2, 8.2, 8.2], foot=[7.0, 6.7, 6.2, 5.8]),
    dict(what="head wall of the culvert beside the sidewalk", xy=[(-311.6, -330.4), (-313.6, -332.2), (-318.2, -334.2), (-320.4, -334.4)], top=[-17.1, -17.1, -17.1, -17.2], foot=[-19.6, -20.7, -20.6, -17.9]),
    # behind the machine yard of the hospital annex: the straight wall under the edge of the paved deck above it, 5.5 m high (lidar: yard and terrace 1.35 to 1.5, deck 6.8 to 7.1, its parapet up to 8.3; aerial photo).
    # What the survey had drawn through the yard (two low walls, a slope) were the machines and the shadow of the wall.
    dict(what="upper deck behind the yard of the hospital annex", src="found", xy=[(263.692, 105.29), (263.769, 105.289), (261.854, 105.863), (261.286, 106.682), (255.052, 115.889), (251.139, 113.631), (251.083, 111.908), (245.88, 112.051), (241.033, 107.819), (240.531, 106.136), (241.986, 103.174), (243.309, 100.481), (244.632, 97.789), (245.955, 95.097), (247.278, 92.404), (248.601, 89.712), (249.042, 88.814), (249.13, 88.635), (249.439, 88.006), (252, 88.8), (254.336, 89.446), (256.332, 89.451), (257.96, 90.866), (264.851, 89.963), (266.943, 91.355), (268.085, 90.745), (269.146, 90.538), (272.247, 90.324), (286.325, 90.014)],
         top=[2.48, 2.48, 5.09, 6.15, 7.01, 6.97, 6.89, 6.91, 6.86, 6.86, 6.82, 6.86, 6.91, 6.96, 7.03, 7.07, 7.07, 7.07, 7.07, 7.03, 6.98, 7, 7.04, 6.86, 6.77, 6.73, 6.69, 6.5, 5.36], foot=[1.98, 1.98, 2, 2.04, 2.79, 2.42, 2.28, 2.19, 1.78, 1.51, 1.51, 1.5, 1.47, 1.43, 1.37, 1.35, 1.35, -3.4, -3.36, -2.9, -2.13, -1.65, -1.19, 0.35, 1, 1.19, 1.46, 2.18, 4.45]),
    dict(what="hospital annex, front wall of the machine yard (drawn by the model)", src="model", xy=[(214.97, 71.98), (249.08, 88.74)], top=[1.4] * 2, foot=[-3.4] * 2),
    dict(what="Oxford Road Building, service court, retaining walls in the north-west and north-east (drawn by the model): lawn just under the coping, court at their feet (lidar)", src="house", xy=[(-282.8, -128.37), (-280.42, -126.72), (-278.78, -125.57), (-275.5, -123.29), (-273.85, -122.15), (-271.39, -120.43), (-270.57, -119.86), (-268.93, -118.72), (-267.37, -117.63), (-267.19, -117.9), (-265.58, -120.21), (-263.76, -122.83), (-263.16, -123.69), (-263.09, -123.79), (-261.64, -125.87)], top=[-15.98, -15.76, -15.46, -15.02, -14.74, -14.42, -14.28, -13.85, -13.6, -13.59, -13.5, -13.5, -13.47, -13.47, -13.45], foot=[-16.31, -16.38, -16.46, -16.6, -16.64, -16.59, -16.57, -16.55, -16.55, -16.55, -16.55, -16.55, -16.55, -15.42, -15.42]),
    dict(what="Oxford Road Building, edge of the raised dock before the doors of the service court, falling as a ramp to the south-west (lidar)", xy=[(-263.12, -123.74), (-268.62, -127.57), (-269.61, -128.25), (-271.25, -129.4), (-272.89, -130.54), (-274.53, -131.68), (-276.17, -132.82), (-277.07, -133.45)], top=[-15.42, -15.42, -15.48, -15.61, -15.77, -15.92, -16.1, -16.25], foot=[-16.55, -16.62, -16.64, -16.6, -16.54, -16.46, -16.38, -16.35]),
    # White Hall: the raised bed right of the plaza stairs ends at the wall of the house and at the blank wall (both stand in the model); the other sides are the rings of its pits
    dict(what="White Hall, bed right of the plaza stairs: wall of the house, cheek of the stairs and planter wall in one line (two ends that meet leave a wedge of earth between them); at the foot of the stairs it meets the outline of their pit and leaves it before its corner, inside the wall, so that this corner belongs to the plaza", src="house", xy=[(-145.98, 27.9), (-141.13, 20.83), (-139.27, 22.09), (-139.1, 21.85), (-138.4, 20.83), (-137.6, 19.67), (-136.8, 18.51), (-136.0, 17.35), (-135.09, 16.03), (-133.43, 17.13), (-131.15, 18.68), (-130.1, 19.4), (-129.03, 20.13), (-128.62, 20.86), (-128.25, 21.26), (-127.97, 21.7037), (-127.955, 22.02), (-127.6, 22.45), (-129.68, 25.67), (-131.46, 28.41), (-132.77, 28.9)], top=[-4.1, -3.92, -3.8, -2.45, -2.1, -1.64, -1.26, -1.08, -0.88, -0.9, -0.95, -1.17, -1.57, -1.78, -1.92, -2.03, -2.12, -2.25, -2.25, -2.35, -2.6], foot=[-6.0, -6.0, -6.0, -6.0, -6.0, -6.0, -6.0, -6.0, -6.0, -3.7, -3.45, -3.35, -3.2, -3.14, -3.12, -3.0, -2.94, -2.95, -3.02, -3.06, -3.13]),
    village.WALL,
]
# Walls that go on above the ground behind them as a solid parapet, without a railing: (outline, metres).  Deck behind the yard of the hospital annex: 6.8 to 7.1, top of its wall 8.1 to 8.3 (lidar)
PARAPETS = [(LineString([(240.4, 106.4), (249.44, 88.01)]).buffer(.35, cap_style="flat"), 1.2), (LineString([(115.75, -108.18), (116.62, -112.18), (119.55, -111.55), (122.28, -113.52)]).buffer(.35), .04)]  # second one: Rich Building, low white wall without a railing, coping just above the bed
# Walls of the orders of the models (src "model") that stand in no model: drawn here all the same
DRAWN = ("Rich Memorial Building, low white wall round the sunken yard in the north",)
# Edges of bridge decks where the ground arrives at their height, besides those in bridges_terrain.json: line, height of the deck at each corner (from the models, checked against the lidar).
MEET = [
    dict(what="Mizell Bridge, paved terrace and apron beside the road at the north-west end", line=[(28.02, -53.03), (30.1, -51.57), (31.86, -50.18), (33.11, -51.79), (33.86, -51.26), (34.21, -50.71), (34.5, -49.9), (35.03, -49.1), (35.35, -48.5), (35.47, -47.99), (35.43, -47.41), (35.62, -47.33)], h=[-3.52, -3.49, -3.49, -3.56, -3.60, -3.60, -3.59, -3.58, -3.57, -3.57, -3.57, -3.57]),
    dict(what="Cox Bridge, return of the brick place at the south-east end", line=[(76.3, 146.26), (79.77, 141.62), (80.31, 142.02)], h=[-2.21, -2.21, -2.21]),
]
# Ends of decks (names in bridges_terrain.json) that lie free above the ground: no bank is heaped up to them.  The footbridge to the towers rests on the wall of their terrace, the garden runs on below it (lidar: 2.3 to 3.2 under a deck at 8.7).
NO_BANK = {"footbridge to the towers terrace, west end"}
# Levels that the measured grid cannot show, set by hand: (outline, height of the ground there in world Y or a function of x, y).  Soil inside planter walls, floors that meet a building.
_e = np.array([-103.1, 31.0]); _s = np.array([-104.7, 25.4]); LEVELS = [
    (Polygon([(-103.1, 31.0), (-99.2, 25.6), (-102.0, 24.0), (-107.6, 27.0), (-107.1, 28.3)]), lambda x, y: -1.835 - .145 * np.clip(((np.c_[x, y] - _e) @ (_s - _e)) / ((_s - _e) @ (_s - _e)) - .15, 0, 1)),
    (PLANT_COURT, -5.34), (PLANT_TERRACE, -4.365), (PLANT_WALK, dooley.level), *dooley.LEVELS,
    # floors and steps of models that run over the head of a wall: the survey rounds the edge off or lifts it, and the ground came through them
    (Polygon([(-84.9, 246.95), (-84.42, 247.02), (-84.0, 247.17), (-83.0, 247.55), (-82.0, 247.92), (-81.86, 247.98), (-81.86, 247.0)]), lambda x, y: -2.06 - .45 * np.clip(y - 247, 0, 1)),  # Woodruff P. E. Center, mulch under the edge of the upper walk
    (box(513.25, 60.75, 515.25, 67.95), 16.40), (Polygon([(458.3, -14.55), (462.7, -14.35), (462.7, -14.05), (462.05, -14.10), (461.0, -14.10), (460.0, -14.12), (459.0, -14.15), (458.3, -14.17)]), 11.80),  # Lowergate East Parking Deck: slab before the drive in, landing of the lowest flight
    (Polygon([(19.22, 308.41), (20.35, 308.47), (20.35, 309.35), (19.22, 309.35)]), lambda x, y: 1.25 + .5 * (x - 19.25)),  # Emory Student Center, end of the steps at the glass front
    (Polygon([(176.95, -147.60), (179.62, -146.96), (180.1, -146.84), (180.05, -146.50), (179.55, -146.60), (176.88, -147.30)]), 6.75),  # Fishburne Parking Deck, slab with the barriers
]
# Water. The pond at the WaterHub was empty at the survey: in the photo of 2023 it is full; its level is a guess (3.4 m below 280: under the lower footbridge, a little above the foot of the far bank). The basin at (-22, 841) is dry grass in the photo.
PONDS = [(Polygon([(-394.7, 860.6), (-392.2, 859.4), (-391.0, 855.1), (-389.0, 852.9), (-385.0, 851.1), (-381.7, 851.1), (-380.7, 849.6), (-380.5, 846.4), (-379.5, 842.4), (-379.5, 835.9), (-380.0, 834.1), (-379.7, 829.1), (-382.0, 821.9), (-385.7, 813.9), (-390.0, 808.1), (-393.2, 804.4), (-398.2, 799.4), (-402.7, 796.1), (-407.2, 791.6), (-410.7, 786.6), (-413.7, 781.6), (-420.2, 775.6), (-427.0, 767.1), (-429.2, 765.6), (-433.5, 763.9), (-437.7, 763.6), (-440.5, 764.4), (-460.5, 777.4), (-462.0, 779.4), (-460.5, 781.4), (-458.7, 781.6), (-451.7, 779.6), (-445.7, 776.9), (-439.7, 776.1), (-437.2, 776.6), (-434.2, 778.1), (-431.2, 780.4), (-426.0, 785.6), (-416.5, 796.6), (-411.5, 804.6), (-408.7, 811.9), (-408.5, 816.4), (-410.2, 821.1), (-414.2, 826.4), (-413.7, 828.6), (-410.2, 832.9), (-410.7, 842.6), (-409.0, 845.1), (-405.5, 846.1), (-398.0, 851.9), (-396.2, 854.6), (-396.5, 859.1)]), -3.4)]; LEVELS += PONDS; DRY = Polygon([(-45, 815), (0, 815), (0, 868), (-45, 868)])
def water(g): return unary_union([g.difference(unary_union([DRY, box(-470, 755, -370, 885)])), *[p for p, _ in PONDS]])


BANDS = [ring(21, 213.5, 14.2, 16.1, 12, .55), strip([(33.5, 201), (36.5, 197), (45.2, 185.3)], .55), strip([(41.5, 182.3), (47.2, 187.6)], .5)]
CURBED = [Polygon([(308.2, 18.6), (309.6, 20.5), (309.6, 55.5), (308.6, 57.5), (307.2, 55.5), (307.0, 20.5)])]
# Cannon Chapel, heights given by its modeller in the frame of the building (x along the chapel, y to the north-west, z above 280 m)
_c = lambda x, y: (round(-78 + .8100 * x - .5864 * y, 2), round(57 + .5864 * x + .8100 * y, 2)); _p = lambda *q: [[*_c(x, y), z] for x, y, z in q]
# School of Nursing: (metres along the front to the south-east from the north-west end of the porch, metres into the house) -> campus
_n = lambda s, d: (round(39.95 + .536 * s + .844 * d, 2), round(788.55 - .844 * s + .536 * d, 2))
SET = [
    dict(what="School of Nursing, land behind the glass of the porch and the windows beside it as low as the bricks before them (the survey runs up to Clifton Road there, and a bank stood before the door)", points=[(*_n(s, d), z) for s, z in ((-3.5, 15.55), (0, 15.55), (4.8, 15.55), (7.8, 15.6), (13.8, 15.75), (20, 15.68)) for d in (.05, 1.5, 4.2)]),
    dict(what="School of Nursing, west wing, land behind the windows on the court as low as the pavement before them", points=[(round(13.42 + .881 * s - .473 * d, 2), round(779.77 + .473 * s + .881 * d, 2), 15.5) for s in (.3, 6, 12, 18, 21.8) for d in (.05, 1.5, 4.2)]),
    dict(what="Emory Clinic A, the north edge of the yard behind it, as level as the yard (survey 13.9)", points=[(395.0, 217.0, 13.9), (396.5, 217.0, 13.9), (396.5, 223.0, 13.9), (395.0, 223.0, 13.9)]),
    dict(what="WaterHub, asphalt before the glass door on the east side", points=[(-305.29, 612.28, -6.87), (-303.73, 615.85, -6.87), (-301.99, 615.10, -6.97), (-303.54, 611.52, -6.97)]),
    dict(what="Administration Building of the health sciences, the plaza runs level up to the floor of the corner porch", points=[(222.75, 381.94, 14.67), (225.47, 384.65, 14.67), (227.94, 387.15, 14.69), (224.21, 380.49, 14.63), (226.87, 383.18, 14.63), (229.35, 385.68, 14.65)]),
    dict(what="Administration Building of the health sciences, the plaza runs up to the wall at its west corner (few returns there: the ground was filled from inside the house)", points=[(220.0, 380.9, 14.68), (221.0, 380.0, 14.66), (222.0, 380.0, 14.67), (221.0, 381.0, 14.68), (222.0, 381.0, 14.67), (223.0, 381.0, 14.67), (220.6, 382.6, 14.68), (222.0, 382.6, 14.67), (223.4, 382.0, 14.66), (223.9, 381.2, 14.67), (221.6, 379.0, 14.63)]),
    dict(what="White Hall, bed right of the plaza stairs, inner corner of its planter walls", points=[(-127.74, 22.38, -2.21), (-127.63, 22.43, -2.21), (-127.63, 22.48, -2.21), (-127.7, 22.56, -2.21), (-127.8, 22.5, -2.21)]),
    dict(what="Rich Building, the footway runs down to the sunken yard in the north without a step", points=[(110.5, -108.15, -0.84), (113.3, -108.15, -0.86), (114.2, -108.15, -0.80), (115.2, -108.15, -0.36), (110.5, -105.4, -0.72), (113.0, -105.4, -0.47), (114.2, -105.4, -0.36), (115.2, -105.4, -0.22)]),
    dict(what="Rich Building, bed behind the low wall round the sunken yard in the north, level up to its coping, west part (the survey blurs the edge)", points=[(115.95, -108.35, -.1), (116.2, -109.5, -.08), (116.45, -110.7, -.07), (116.72, -112.05, -.07), (118.0, -111.78, -.07), (119.5, -111.45, -.06), (119.5, -110.0, .02), (118.5, -110.0, -.02), (117.5, -110.0, -.06), (117.0, -109.0, -.06)]),
    dict(what="Rich Building, bed behind the low wall round the sunken yard in the north, level up to its coping, east part", points=[(119.6, -111.42, -.06), (120.9, -112.35, -.08), (122.2, -113.3, -.1), (122.1, -112.2, -.03), (121.8, -111.0, .05), (121.5, -110.2, .1), (120.5, -110.4, .03), (119.6, -110.0, .02)]),
    dict(what="street above the bank, level to its kerb (the survey has the bank under its last two metres)", points=[(192.5, 526.2, 8.56), (192.5, 531.5, 8.63), (196, 526.55, 8.70), (196, 532, 8.78), (200, 527.05, 9.03), (200, 532.5, 9.10), (204, 527.55, 9.37), (204, 533, 9.44), (208, 528.05, 9.70), (208, 533.5, 9.77), (212, 528.55, 10.08), (212, 534, 10.14), (216, 527.45, 10.42), (216, 532.9, 10.48), (220.0, 527.85, 10.74), (220.0, 533.3, 10.81), (224.0, 528.75, 11.1), (224.0, 534.2, 11.16), (228.0, 529.65, 11.42), (228.0, 535.1, 11.48), (232.0, 530.65, 11.71), (232.0, 536.1, 11.77), (236.0, 531.45, 12.02), (236.0, 536.9, 12.09), (240.0, 532.25, 12.31), (240.0, 537.7, 12.37), (244.0, 533.05, 12.51), (244.0, 538.5, 12.57), (248.0, 533.55, 12.66), (248.0, 539.0, 12.73), (252.0, 534.05, 12.78), (252.0, 539.5, 12.84), (256.0, 534.35, 12.84), (256.0, 539.8, 12.9)]),
    dict(what="Cannon Chapel, level strip, hedge and bank along the north-west side", points=_p((6, 13.8, -3.34), (10, 13.8, -3.45), (14, 13.8, -3.50), (17, 13.8, -3.57), (22.7, 13.8, -3.69), (6, 15.3, -3.34), (10, 15.3, -3.45), (14, 15.3, -3.50), (17, 15.3, -3.57), (22.7, 15.3, -3.69), (6, 16.6, -3.75), (14, 16.6, -3.9), (22.7, 16.6, -4.1), (6, 19.6, -5.3), (14, 19.6, -5.5), (22.7, 19.6, -5.7), (6, 22, -6.6), (14, 22, -7.1), (22.7, 22, -7.4))),
    dict(what="Cannon Chapel, ground under the magnolia", points=_p((23, 5, -3.6), (30, 5, -3.7), (23, 12, -3.7), (30, 12, -3.8))),
    dict(what="Cannon Chapel, bed behind the granite wall", points=_p((22.4, 4.4, -3.4), (28, 4.4, -3.4), (22.4, -10, -1.9), (25, -4, -2.7))),
    dict(what="Cannon Chapel, bed behind the piers", points=_p((-5, 16.2, -3.4), (1.9, 16.2, -3.4), (-5, 19, -3.8), (1.9, 19, -3.9), (-1.5, 21, -4.0))),
    dict(what="walk at the north edge of the core, even slope between the two levels the survey shows", points=[(285.6, 934.6, 25.72), (287.6, 934.6, 25.72), (288.0, 942.0, 23.2), (290.2, 942.0, 23.2)]),
    dict(what="hospital annex, floor of the machine yard behind its front wall, just under the slab of the model (lidar: 1.35 to 1.5)", points=[(222.81, 85.28, 1.4), (226.47, 77.83, 1.4), (248.73, 88.77, 1.4), (245.07, 96.22, 1.4)]),
    dict(what="hospital annex, floor of the machine yard, narrow north part", points=[(214.12, 76.89, 1.4), (216.15, 72.76, 1.4), (226.47, 77.83, 1.4), (224.44, 81.96, 1.4)]),
    dict(what="plaza before the open stair of the hospital annex, level in the lidar", points=[(162.5, 47.5, 1.84), (164.5, 45.6, 1.87), (167.0, 46.2, 1.88), (169.6, 46.2, 1.90), (171.6, 46.9, 1.90), (170.2, 50.2, 1.90), (168.8, 52.2, 1.90), (165.4, 50.6, 1.87), (164.0, 49.6, 1.85)]),
]
# Soil inside planter walls: (name, outline, height)
SOIL = [("Cannon Chapel, round planter", Point(-112.29, 31.81).buffer(2.7, quad_segs=8), -2.17), ("School of Theology, oval planter of pink marble", ellipse(-116.31, 44.38, 3.16, 2.52, 60.3, 32), -2.80),
        ("Emory Clinic A, yard behind the wall of the areaway, south part (laser survey: 13.8 to 13.9 up to the wall and to the annex)", Polygon([(360.0, 208.9), (372.2, 209.0), (372.2, 213.0), (363.0, 213.0), (363.0, 223.8), (359.8, 223.8)]), 13.86),
        ("Emory Clinic A, ground round the walled yard of machines beside the areaway (laser survey: 13.7 up to its outer wall)", Polygon([(359.8, 223.8), (369.2, 223.9), (369.0, 236.9), (359.6, 236.9)]), 13.70)]
# Earth drawn level inside the ring of a model: outline, height (the ground people cannot reach keeps its measured shape, only the drawing changes).  RINGS: the walls themselves stand there, no ground is drawn
LEVEL = [(Point(-111.886, 32.100).buffer(2.69, quad_segs=12), -2.32),
         (box(129.45, 470.30, 133.6, 470.60), 4.70)]  # Eagle Hall: the brick runs level up to the sill of the main door
RINGS = [Point(-111.886, 32.100).buffer(3.09, quad_segs=12).difference(LEVEL[0][0])]  # Cannon Chapel, round planter of brick, rim at -2.25
PLANTED = [LEVEL[0][0], SOIL[1][1]]  # beds inside the outline of a house: they stay beds
DRIVEN = [*village.DRIVEN, Polygon([(94.3, 488.95), (96.9, 489.05), (99.9, 489.15), (102.2, 489.1), (102.4, 489.3), (101.25, 491.3), (98, 491.3), (95.3, 491.15)]), Polygon([(95.3, 491.15), (98, 491.3), (101.25, 491.3), (101.35, 491.75), (101, 493.4), (100.9, 495.5), (100.95, 498.2), (100.75, 499.4), (99.3, 500.2), (98.2, 501.7), (96.9, 501.7), (96.9, 499.3), (96.4, 496.5), (96.3, 494.6), (95.1, 493.2), (95, 492.2)]), Polygon([(290.9, 244.6), (291.8, 248.8), (294.6, 253.3), (297.1, 257.0), (299.5, 257.5), (299.5, 243.2), (297.0, 242.8)])]  # first: the brick crossing and the concrete drive west of the Depot; last: the crossing in the mouth of the street that meets Clifton Road from the west, opposite Uppergate Drive
ISLANDS, APRONS = village.ISLANDS, village.APRONS
# streets in the map that are plazas on foot: McDonough Plaza before the Student Center, one flat floor of concrete and brick without a kerb (photographs of the opening)
CALM = [Polygon([(-15, 262), (9, 262), (9, 353), (-17, 353)])]
PIERS = [(72.0, 134.3, 2.2)]  # pedestals that stand on the paving (x, y, radius): the underside of the model is no floor, the ground is not lowered to it (bridge at Asbury Circle)
FEET = [(-148.97, 48.77, 4.5)]  # foot of a stair between paving (x, y, radius): the paving beside the lowest steps stays level, it is not lifted to the ramp under the steps (stair between Cannon Chapel and Theology)
