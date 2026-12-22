"""Facts read by eye for tools/props/place.py: from the October 2025 aerial photo, the lidar and photographs of the campus (looked at, not copied).
Campus metres (x east, y north), headings 0 = north, 90 = east. Accuracy about half a metre where the aerial photo shows the thing."""
import numpy as np

# Outdoor works and monuments: OpenStreetMap name -> model, heading, id shared with data/content/art.json, better place than the map's (lidar 2018, aerial 2025) or None
ART = {"Dooley Goes On Forever": ("statue_dooley", 215, "dooley-goes-on-forever", (18.6, 184.1)), "An American Dream": ("statue_dream", 8, "an-american-dream", (-254.0, 284.7)), "Tower One": ("art_tower", 145, "tower-one", (-131.45, -33.6)),
       "Director's Chair": ("art_chair", 61, "directors-chair", (149.0, 14.3)), "Untitled installation": ("art_benchsteel", 150, "rittenberry-installation", None), "Construction #200": ("art_loop", 161, "construction-200", (245.0, -223.4)),
       "Robert W. Woodruff": ("statue_woodruff", 352, "robert-w-woodruff-statue", None), "Emory Bench": ("art_benchmarble", 84, "emory-bench", None), "Whisper Chair": ("art_whisper", 202, "whisper-chair", (-7.1, 137.9)),
       "Gravity Research Foundation Monument": ("art_gravity", 323, "gravity-monument", None)}
# Works the map does not know, or that consist of several pieces: model, x, y, heading, id (one piece carries it), extras
ART_MORE = [("art_grove", 61.3, 236.8, 196, "stone-grove", {}), ("art_grove", 63.3, 238.1, 196, None, {}), ("art_groveblock", 60.35, 236.3, 190, None, {}), ("art_groveblock", 64.35, 237.2, 201, None, {}), ("art_groveblock", 62.3, 234.9, 214, None, dict(scale=[1.05, .8])),
            ("mulchring", 62.2, 237.0, 20, None, dict(scale=[7.2, 1.], tilt=1)), ("art_resting", 56.4, 110.3, 309, "resting-figure", {}), ("mulchbed", 56.0, 110.3, 309, None, dict(tilt=1)), ("art_treechair", -231.0, -67.9, 142, "untitled-chair-dillehay", {})]
ROUTE = (57.0, -105.7, 303, 8, 1.5)                                                # Source Route: start, direction, lengths laid end to end

# Photographs whose camera is solved: thing, pixel of its foot, variant
PHOTO = {
    "Asa_Griggs_Candler_Library_on_the_Quad_at_Emory_University.jpg": [("lamp", 238, 803, "lamp"), ("lamp", 291, 812, "lamp"), ("lamp", 1520, 801, "lamp"), ("hydrant", 229, 803, None), ("bin", 1458, 800, "#123322"), ("bin", 1481, 800, "#1b1512")],
    "tour_8646_Candler_Library.jpg": [("bench", 273, 1293, "bench_stone"), ("bench", 2520, 1259, "bench_stone")],
    "fl_2890617285.jpg": [("lamp", 797, 764, "lamp_glass")],
}


def _plaza():
    """Brick court behind Candler Library: teak benches on both sides, bins between them (film_mc_candlerlibrary_exterior_05)."""
    a, u, l = np.array([91.5, 68.5]), np.array([.795, .606]), np.array([-.606, .795]); P = lambda t, s: a + u * t + l * s
    return [("bench", *P(3.2, -3.7), 322.7), ("bench", *P(8.4, -3.7), 322.7), (("bin", dict(color="#10386e")), *P(5.5, -3.8), 322.7), (("bin", dict(color="#15171a")), *P(6.4, -3.8), 322.7), ("bench", *P(4.2, 3.7), 142.7), ("bench", *P(8.8, 3.7), 142.7)]


FIXED = _plaza() + [
    ("bench", 49.6, 186.6, 226), ("bench", 52.6, 183.2, 226), ("bench", 56.0, 179.2, 226),                            # along the brick walk to Cox Hall (aerial)
    ("bench_white", -3.0, 302.4, 270), (("bin", dict(color="#10386e")), -16.34, 293.31, 95), (("bin", dict(color="#15171a")), -16.61, 294.07, 95),   # McDonough Plaza: woodpec/094
    *[(("adirondack", dict(color="#1c4f9c")), x, y, h) for x, y, h in ((-19.41, 306.66, 118), (-18.62, 307.35, 140), (-17.92, 308.23, 128))], (("lamp", {}), -25.81, 281.54, 0), (("lamp", {}), -35.16, 294.97, 0),
    *[("granitepost", x, 310.9, 0) for x in np.arange(-20.6, -5.2, 1.9)],
    ("bench_low", -20.1, 319.4, 90), ("bench_low", -19.6, 316.6, 90),
]

# Posts with chains stand on the lawn side of these walks (rough line, +1 = right of its direction); from film_mc_quad_04, tour_8086, tour_8093, tour_8099 and the Candler views
CHAINS = [([(37.5, 50), (47, 38.5), (57, 25.5)], 1), ([(-104, -33.5), (-85, -20.5), (-68, -8.5), (-46, 6.5), (-28, 16), (-6, 24), (6, 31.5), (15, 38)], 1), ([(-107, -50), (-97, -67), (-88, -78)], -1), ([(17.5, 37), (28, 22), (38, 8.5)], -1)]

SIGN_AT = {}
MOVED = {(-161, 115): (-153.6, 117.7)}                                               # places of the map that lie in the middle of a drive: the next kerb island
WAYSIGNS = [(-112, -26, "directory"), (31, 203, "directory"), (77, 146, "directory"), (-12, 312, "directory"), (214, 287, "directory"), (-34, 446, "directory"), (103, 80, "directory"), (176, -96, "directory"), (-168, -28, "directory"),
            (-31, 84, "sign_way"), (62, 18, "sign_way"), (-94, 166, "sign_way"), (-178, -24, "sign_way"), (291, -34, "sign_way"), (277, 474, "sign_way"), (58, 176, "sign_way"), (-22, 322, "sign_way"), (168, 384, "sign_way"), (292, 250, "sign_way"), (34, 246, "sign_way"),
            (24, 241, "kiosk"), (-27, 27, "kiosk")]

# Tall lights over public streets: name, spacing, sides (+1 right of the mapped direction), model
NOLAMP = [(-101, -244, 24), (-122, 47, 31)]                                                         # no lamp posts here in the photographs: Haygood-Hopkins gate (its lantern hangs in the arch)
ROADLIGHT = [("Clifton Road", 40, (1, -1), "cobra"), ("North Decatur Road", 46, (1,), "cobra"), ("Haygood", 44, (1, -1), "cobra"), ("Michael Street", 40, (1,), "cobra"), ("Houston Mill", 48, (1,), "cobra"), ("Oxford Road", 48, (-1,), "cobra"), ("Gambrell", 40, (1,), "cobra"), ("Gatewood", 44, (1,), "cobra")]
# Streets with wooden poles and overhead wires: name, spacing, side
UTILITY = [("North Decatur Road", 41, -1), ("Oxford Road", 40, 1), ("Houston Mill Road", 43, -1), ("Burlington Road", 41, 1), ("Emory Road", 41, 1), ("Ridgewood Drive", 41, 1), ("Harvard Road", 41, 1), ("Cornell Road", 41, -1), ("Westminster Way", 41, 1), ("Vickers Drive", 41, 1)]

# Lights of the sports grounds, measured in the lidar: model, x, y, heading, height
FIELDLIGHTS = [("tracklight", -150.6, 136.3, 347, 30.3), ("tracklight", -200.0, 123.2, 0, 32.3), ("tracklight", -264.0, 129.5, 30, 35.2), ("tracklight", -264.3, 226.0, 126, 32.8), ("tracklight", -134.3, 232.2, 226, 33.0),
               ("fieldlight", -96.0, 324.8, 0, 21.2), ("fieldlight", -62.4, 324.8, 0, 21.1), ("fieldlight", -28.2, 369.0, 260, 20.6),
               *[("tennislight", x, y, 90, 10.7) for x in (-224.0, -191.4, -156.5) for y in (335.3, 347.2, 359.2)], *[("tennislight", -124.1, y, 270, 10.7) for y in (335.5, 347.3, 359.4)]]
GOALS = [(-229.6, 184.0, 90), (-190.4, 181.0, 270), (-140.3, 182.7, 270)]
TENNIS_FENCE = [[(-225.2, 329.6), (-123.2, 329.6), (-123.2, 367.6), (-225.2, 367.6), (-225.2, 329.6)], [(-191.4, 329.6), (-191.4, 367.6)], [(-156.5, 329.6), (-156.5, 367.6)]]
BLEACHERS = []


def _oval(a0, a1, cx, n=26, r=44.7): t = np.radians(np.linspace(a0, a1, n)); return [(cx + r * np.cos(a), 183 + r * np.sin(a)) for a in t]


TRACK_FENCE = _oval(163, 270, -245.) + _oval(270, 415, -154.)

# Places to eat outdoors. kind -> table, chair, chairs, umbrella, chair colour, distance of the chairs
CAFE = dict(cox=("table_round", "chair", 4, "#1c4f86", "#8d9196", .84), goizueta=("table_round", "chair", 4, "#1c4f86", "#2a5f9e", .84), square=("table_square", "chair_shell", 4, None, "#21508c", .70), health=("table_round", "chair", 4, "#d9d2bd", "#9aa0a4", .84), teak=("table_teak", "chair_teak", 4, None, None, .98),
            metal=("table_x", "chair_slat", 4, None, "#77787a", .74), wicker=("table_wicker", "chair_wicker", 4, None, None, .93))
TABLES = dict(
    cox=[(85.3, 195.3, "aerial"), (88.6, 197.7, "aerial"), (91.8, 199.9, "aerial"), (94.9, 202.1, "aerial"), (66.4, 184.6, "aerial")],
    goizueta=[(256.9, -88.8, "aerial"), (257.1, -92.2, "aerial"), (266.8, -89.6, "aerial"), (257.6, -96.2, "aerial"), (262.8, -94.2, "aerial"), (260.4, -98.0, "aerial"), (264.2, -98.6, "aerial")],
    square=[(-7.6, 316.4, "inferred"), (-7.4, 325.6, "inferred"), (-7.9, 335.2, "inferred"), (-8.6, 345.0, "inferred"), (3.4, 306.6, "inferred")],
    health=[(134.4, 606.2, "aerial"), (128.0, 611.0, "aerial"), (137.6, 601.0, "inferred"), (112.0, 662.0, "aerial"), (118.4, 660.6, "aerial"), (125.0, 659.0, "aerial")],
    teak=[(18.0, 52.0, "inferred")],
    metal=[(x, y, "photo") for x, y in ((-128.6, 43.2), (-130.2, 45.6), (-133.7, 50.0), (-135.7, 52.7), (-138.6, 57.1), (-141.3, 60.6), (-125.7, 43.5), (-129.0, 48.9), (-134.0, 55.5), (-139.0, 62.5), (-126.2, 49.6), (-129.7, 54.0), (-132.2, 58.6), (-135.0, 60.9))], wicker=[(-119.9, 57.2, "photo"), (-113.9, 61.0, "photo")])
PLANTERS = [(-3.6, 311.8), (-3.6, 304.6), (47.0, 186.6), (71.6, 195.4), (66.6, 188.4), (291.0, 262.0), (216.6, 283.0), (219.6, 260.8), (101.0, 78.6), (104.4, 74.8), (-14.6, 275.6), (-22.4, 294.0), (260.4, -84.8), (253.4, -84.8), (127.0, 600.0), (141.0, 596.0)]
ABOARDS = [(-9.4, 332.8, 200, "open"), (70.6, 187.6, 300, "coffee"), (-236.6, -221.4, 40, "open"), (-206.4, -246.0, 45, "coffee"), (-186.0, -312.6, 340, "open"), (-226.6, -181.6, 45, "coffee"), (95.6, 78.4, 60, "open")]

# Bays of the surface car parks: middle of the first and last bay, number, heading, share filled by chance on top of the cars seen in the photo
ROW = [
    ((308.9, 748.6), (308.9, 725.3), 10, 90, .45), ((315.1, 748.6), (315.1, 725.3), 10, 270, .45), ((327.5, 752), (327.5, 726), 10, 90, .4), ((333.3, 752), (333.3, 726), 10, 270, .4), ((294.3, 736.8), (294.3, 722.5), 6, 270, .5), ((312, 758.7), (322, 758.7), 5, 0, .5), ((281.5, 783.5), (291.5, 773.5), 5, 50, .5),
    ((291.3, 700), (291.3, 663), 14, 270, .45), ((303.7, 692), (303.7, 679), 5, 90, .5), ((302, 665), (313, 665), 5, 180, .4),
    ((-368, 130), (-368, 158), 10, 56, .35), ((-358.4, 122), (-358.4, 182), 21, 125, .35), ((-352.7, 122), (-352.7, 182), 21, 305, .35), ((-343.6, 121), (-343.6, 182), 21, 56, .3), ((-338.5, 121), (-338.5, 182), 21, 305, .3), ((-329, 128), (-329, 182), 19, 56, .25), ((-323.3, 128), (-323.3, 182), 19, 125, .3), ((-315, 150), (-315, 186), 13, 56, .3),
    ((473.4, -87), (473.4, -121), 13, 90, .55), ((462.6, -101), (462.6, -119), 7, 270, .55), ((442.4, -95.5), (442.4, -101.3), 3, 270, .5), ((442.5, -119.5), (442.5, -125), 3, 270, .5), ((454.5, -128), (454.5, -133.6), 3, 90, .5),
    ((203, 474), (248, 474), 18, 0, .5), ((230.8, 927.5), (246.5, 912.5), 8, 45, .4), ((205.5, 961 - 2), (216, 949), 5, 230, .5), ((221, 957), (231.5, 946.5), 5, 50, .5), ((271, 929.6), (285, 929.6), 6, 0, .5), ((350.3, 806), (350.3, 786), 8, 270, .5),
    ((-341.1, 568.8), (-333.6, 577.7), 5, 128, .5), ((-337.1, 565.4), (-329.3, 575.4), 6, 308, .5), ((-326, 577.3), (-320.5, 585), 4, 128, .5), ((-327.7, 556.3), (-321.6, 562.7), 4, 128, .5),
    ((224.7, -284.5), (224.7, -298.5), 6, 270, .5), ((258, -253), (288, -253), 11, 0, .5), ((276, -262), (287, -262), 4, 180, .5), ((-131.5, -345.7), (-99.5, -324.6), 14, 329, .5), ((-104, -342.5), (-89.5, -333), 6, 149, .5), ((-113, -314), (-105, -308.5), 4, 145, .5),
    ((522.5, -146), (522.5, -160.5), 6, 270, .5), ((534.5, -134), (534.5, -172), 14, 90, .5), ((345, 341), (345, 311), 12, 90, .6), ((345, 303), (345, 268), 13, 90, .6), ((353.5, 341), (353.5, 311), 12, 270, .6), ((353.5, 303), (353.5, 268), 13, 270, .6), ((333, 338), (333, 319), 8, 270, .6), ((333, 312.5), (333, 294.5), 7, 270, .6), ((333, 285.6), (333, 265), 8, 270, .6), ((365.5, 338), (365.5, 268), 26, 90, .5),
    ((402, 445), (455, 445), 20, 0, .55), ((405, 430.3), (465, 430.3), 23, 180, .5), ((-14.5, -309), (-14.5, -341), 12, 90, .5), ((-126, 942), (-88, 914), 17, 320, .4), ((-111.7, 949.7), (-78, 930.4), 13, 150, .4), ((-98, 840), (-105, 816), 8, 90, .4),
    ((-259.0, 370.4), (-239.8, 366.6), 8, 345, .1), ((-279.6, 369.2), (-283.4, 349.6), 8, 285, .15), ((-266.4, 360.0), (-269.4, 348.0), 5, 105, .2), ((-243.6, 354.0), (-229.0, 351.6), 6, 350, .3), ((-272.2, 285.4), (-272.2, 270.6), 6, 270, .4),   # courts and Tom Aliberti park
]
# Cars seen in the aerial photo (x, y, heading[, colour]): lots, kerbs
_c = "#e4e5e2 #a5a9ab #0c0d0f #6e0c10 #14305c #54585c".split(); W, SI, BK, RD, BL, GR = _c
SEEN = [
    (327.6, 746.8, 90), (333.4, 746.6, 270), (327.7, 741.2, 90), (327.9, 738.4, 90, W), (329.3, 729.9, 90), (284, 780.7, 50), (291.4, 685.7, 270), (291, 679.6, 270), (291.2, 674.2, 270), (291.3, 666, 270), (290.9, 663.1, 270), (302.1, 665.1, 180), (304.3, 665.3, 180), (310.3, 664, 180),
    (-352.9, 159.4, 305), (-352.8, 153.9, 305), (-352.6, 145, 305), (-352.3, 139.8, 305), (-351.9, 136.7, 305), (-358.4, 142.2, 125), (-358.4, 136.1, 125), (-357.4, 127.2, 125), (-343.8, 160.3, 56), (-343.6, 157.4, 56), (-343.4, 154.7, 56), (-344.3, 148.9, 56), (-343.4, 132, 56), (-314.9, 160.3, 56), (-368.6, 139.4, 56), (-367.7, 133.3, 56), (-323.2, 138.9, 125),
    (235.4, 922.2, 45, W), (238.4, 918.4, 45, BK), (243.1, 914.8, 45, RD), (334.8, 321.9, 270, W), (234.9, -277.4, 60), (235.2, -286.3, 60), (-314.7, 571, 60), (-311.9, 574.9, 60), (-307.4, 571.6, 60), (-312.4, 564.9, 60), (-296.3, 578.2, 60), (-295.8, 583.8, 60), (-291.6, 580.4, 60, RD),
    (-312.6, -290.8, 160), (-309.3, -296.3, 20), (-291.2, -273, 140), (-287, -287.4, 60), (-283.7, -297.8, 60), (-293.3, -298, 95), (-292, -303, 95), (-295.7, -308.9, 95), (-236.3, -262.2, 95), (-231.8, -267.2, 95), (-226.7, -272.2, 95, BL), (-240.9, -273.1, 60), (-239.6, -276.7, 60), (-237.1, -281.9, 60), (-236.1, -286.3, 60, RD), (-240.7, -289.4, 60), (-249.4, -289.8, 95), (-223.1, -292.2, 120, RD), (-235.9, -298.9, 130), (-248.1, -309.7, 130), (-243.9, -314.4, 75), (-262.6, -314.2, 130),
    (-103.4, -320.7, 60), (-133.2, -341, 60), (-128.4, -337.9, 60),
    # tennis lot, fraternities
    (-259.0, 370.2, 345, BK), (-254.0, 369.3, 345, GR), (-248.2, 368.2, 345, RD), (-240.2, 366.6, 345, BK), (-280.4, 369.0, 285, W), (-279.2, 362.4, 285, GR), (-281.0, 354.8, 285, W), (-281.6, 350.0, 285, W), (-266.4, 358.4, 20, SI), (-267.8, 353.0, 200, BK), (-244.0, 353.8, 350, BL), (-241.0, 353.2, 350, BL), (-208.0, 411.2, 300, BK), (-206.8, 406.8, 300, GR), (-197.8, 417.4, 70, W), (-190.4, 402.4, 330, BK), (-185.6, 408.0, 340, SI),
    # kerb parking on Kilgo Circle and South Kilgo Circle, Dickey Drive, Asbury Circle, Clifton Road and in Emory Village
    (-152.0, -68.8, 151, BK), (-146.6, -72.0, 151, BK), (-139.0, -81.2, 151, GR), (-146.4, -90.0, 151, W), (-142.8, -94.0, 151, SI), (-139.2, -99.2, 151, W), (-45.6, 187.2, 30, W), (-46.8, 186.0, 30, W), (-41.6, 189.8, 30, W), (-36.6, 175.4, 120, BK), (110.4, 73.4, 129, W), (121.4, 64.4, 129, RD), (125.0, 60.4, 129, W), (132.2, 54.4, 129, BK), (138.6, 47.6, 129, RD), (141.6, 43.4, 129, BK), (161.0, 33.2, 135, SI), (163.4, 28.4, 138, W), (168.0, 21.4, 140, BK),
    (168.6, 277.0, 40, SI), (171.4, 274.0, 40, BL), (173.8, 278.2, 40, W), (-262.0, -181.0, 144, W), (-252.0, -191.0, 144, W), (-214.4, -213.0, 130, W), (-203.2, -224.0, 134, W), (-238.0, -211.6, 140, BK), (-215.6, -227.6, 130, W), (-210.2, -231.8, 130, SI), (-198.0, -243.0, 128, BK),
    (-194.0, -304.2, 72, BK), (-187.0, -307.6, 72, W), (-181.4, -304.8, 72, GR), (-175.4, -302.8, 72, W), (-169.4, -300.8, 72, W), (-163.4, -299.0, 72, SI), (-157.8, -297.0, 72, W), (-165.0, -287.0, 72, BK), (53.4, 505.0, 150, BK), (58.6, 504.0, 150, SI), (64.0, 503.0, 150, W), (76.0, 502.4, 150, SI), (80.4, 502.0, 150, W), (86.4, 500.6, 150, BL), (98.0, 497.2, 170, W), (125.2, 165.4, 40, W), (132.4, 157.8, 20, W), (175.0, 357.0, 0, BK), (57.4, 605.0, 100, W), (-270.0, 491.2, 20, SI), (-104.0, 485.0, 95, SI), (-98.8, 485.0, 95, W),
]
# Rows of one kind: Emory's own vans and trucks behind the steam plant, service vehicles
FLEET = [((-181, 556.6), (-150.6, 543.4), 11, 148, .95, "van", W), ((-146, 541.4), (-103.6, 523.6), 15, 148, .85, "pickup", W), ((-192.4, 567), (-195.2, 561.4), 3, 70, 1., "van", W), ((-183.4, 541.6), (-172.4, 537.6), 4, 160, .8, "van", W), ((42.2, 429), (42.6, 411), 4, 180, .7, "van", W), ((48, 427), (48.2, 411), 4, 180, .6, "pickup", W), ((88, 115), (90.4, 108), 2, 160, 1., "van", W), ((63.4, 594), (75, 592), 4, 170, 1., "pickup", W)]
CARTS = [(75.4, 122.0, 95), (-60.6, 104.0, 60), (150.6, 372.4, 90), (-245.0, 236.0, 90), (13.4, 372.0, 20)]

# The plaza in front of the Pitts Theology Library, read from three film stills with solved cameras (tools/buildings/poses/theology.json)
QUIET = [(-122, 47, 31), (-109.8, 19.2, 5), (-14, 299, 14)]                            # here the photographs show what there is: no furniture by rule, no racks of the map
_cam = {4: (-119.7, 34.6), 5: (-121.4, 32.7), 3: (-93.4, 40.7)}
PITTS = dict(bollard=[(-125.0, 40.65), (-120.87, 43.6), (-114.76, 48.84), (-112.39, 50.57), (-111.6, 51.4), (-108.9, 53.2)],
             pot=[(x, y, float(np.degrees(np.arctan2(_cam[k][0] - x, _cam[k][1] - y)))) for x, y, k in ((-123.68, 41.5, 4), (-122.13, 42.6, 4), (-113.5, 49.7, 5), (-110.2, 52.15, 5), (-98.82, 60.66, 3))],
             lamp=[(-129.18, 41.66, 0), (-134.0, 47.91, 1), (-138.24, 53.4, 0), (-142.42, 58.8, 0)], wall_lamp=[(-97.85, 61.5)], rack=[(-100.55, 59.5, 327)],
             umbrella=[(-128.3, 47.0), (-127.4, 47.2), (-131.5, 52.75), (-132.6, 52.8), (-137.0, 58.7), (-136.0, 59.2)],
             floor=-3.2)                                                               # height of the terrace in the model of the library, up to 6 m above the ground under it
# Asbury Circle from coxhall/027: a worn blue line across the brick, its drain, lids, bins, a lamp with a red-violet banner
ASBURY = dict(dash=[(8.93 + .833 * t, 236.04 - 1.708 * t, 154) for t in range(-5, 6)], grate=[(12.97, 232.85, 95), (13.42, 232.75, 95)], manhole=[(9.41, 237.71, 1.), (12.02, 234.59, .35), (15.6, 229.0, .35), (22.04, 225.04, .35)],
              bin=[(37.9, 213.9, "#10386e"), (38.2, 213.3, "#123322"), (36.1, 204.2, "#10386e"), (36.5, 203.7, "#123322")], lamp=[(42.9, 212.6, "#8c1d5a")],
              chalk=[("chalk_welcome", 9.5, 243.5, 150), ("chalk_sun", 10.9, 240.6, 150), ("chalk_day", 25.0, 231.5, 205), ("chalk_flower", 26.6, 232.9, 205)])
# The word in the paving of McDonough Plaza (woodpec/094), read when one looks west: letter, metres along its foot line
WORD = ((-9.69, 293.78), 275.3, [("inlay_e", .80), ("inlay_m", 2.72), ("inlay_o", 5.12), ("inlay_r", 7.32), ("inlay_y", 9.37)])
# Seen once: a stone with a tablet (fl_53244835120), hurdles by the track (woodpec/053), a sign on the lawn (coxhall/028)
SINGLE = [("plaque_stone", -48.5, 43.0, 140), ("hurdles", -126.6, 222.6, 270), ("hurdles", -126.2, 219.4, 270), ("yardsign", -211.8, -187.2, 140)]
