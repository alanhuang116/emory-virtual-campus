"""Facts read by eye for tools/props/place.py: from the October 2025 aerial photo, the lidar and photographs of the campus (looked at, not copied).
Campus metres (x east, y north), headings 0 = north, 90 = east. Accuracy about half a metre where the aerial photo shows the thing."""
import os, sys
import numpy as np
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ground"))
import dooley

# Outdoor works and monuments: OpenStreetMap name -> model, heading, id shared with data/content/art.json, better place than the map's (lidar 2018, aerial 2025; third number: height of its base on a terrace) or None
ART = {"Dooley Goes On Forever": ("statue_dooley", 332, "dooley-goes-on-forever", (19.2, 184.9)), "An American Dream": ("statue_dream", 8, "an-american-dream", (-254.0, 284.7)), "Tower One": ("art_tower", 145, "tower-one", (-131.45, -33.6)),
       "Director's Chair": ("art_chair", 61, "directors-chair", (149.0, 14.3)), "Untitled installation": ("art_benchsteel", 150, "rittenberry-installation", None), "Construction #200": ("art_loop", 161, "construction-200", (245.0, -223.4)),
       "Robert W. Woodruff": ("statue_woodruff", 352, "robert-w-woodruff-statue", None), "Emory Bench": ("art_benchmarble", 84, "emory-bench", None), "Whisper Chair": ("art_whisper", 324, "whisper-chair", (-4.35, 141.35, -4.365)),
       "Gravity Research Foundation Monument": ("art_gravity", 323, "gravity-monument", None)}
# Works the map does not know, or that consist of several pieces: model, x, y, heading, id (one piece carries it), extras
ART_MORE = [("art_grove", 61.3, 236.8, 196, "stone-grove", {}), ("art_grove", 63.3, 238.1, 196, None, {}), ("art_groveblock", 60.35, 236.3, 190, None, {}), ("art_groveblock", 64.35, 237.2, 201, None, {}), ("art_groveblock", 62.3, 234.9, 214, None, dict(scale=[1.05, .8])),
            ("mulchring", 62.2, 237.0, 20, None, dict(scale=[7.2, 1.], tilt=1)), ("art_resting", 56.4, 110.3, 309, "resting-figure", {}), ("mulchbed", 56.0, 110.3, 309, None, dict(tilt=1)), ("art_treechair", -231.0, -67.9, 142, "untitled-chair-dillehay", {})]
ROUTE = (57.0, -105.7, 303, 8, 1.5)                                                # Source Route: start, direction, lengths laid end to end

# Photographs whose camera is solved: thing, pixel of its foot, variant
PHOTO = {
    "Asa_Griggs_Candler_Library_on_the_Quad_at_Emory_University.jpg": [("lamp", 238, 803, "lamp"), ("hydrant", 229, 803, None)],                  # its second lamp and its two bins: SEEN_LAMP, SEEN_BIN
    "fl_2890617285.jpg": [("lamp", 797, 764, "lamp_glass")],
}


def _plaza():
    """Brick court behind Candler Library: teak benches on both sides, bins between them (film_mc_candlerlibrary_exterior_05)."""
    a, u, l = np.array([91.5, 68.5]), np.array([.795, .606]), np.array([-.606, .795]); P = lambda t, s: a + u * t + l * s
    return [("bench", *P(3.2, -3.7), 322.7), ("bench", *P(8.4, -3.7), 322.7), (("bin", dict(color="#10386e")), *P(5.5, -3.8), 322.7), (("bin", dict(color="#15171a")), *P(6.4, -3.8), 322.7), ("bench", *P(4.2, 3.7), 142.7), ("bench", *P(8.8, 3.7), 142.7)]


def _dooley():
    """Plaza of the skeleton sculpture (tools/ground/dooley.py has the places): bowls of terracotta, planted new for the warm months, the light behind the hedge, the black rack beside the bed with a few bicycles in it."""
    D = dooley; x, y, h = D.RACK; a, n = (np.array([np.sin(np.radians(t)), np.cos(np.radians(t))]) for t in (h, h - 90)); V, Y = ("bowl_viola", dict(season="cool")), ("bowl_pansy", dict(color="#d9a900", season="cool"))
    return [("bench", *D.BENCH), (("bin", dict(color="#123322")), *D.BINS["green"], 10), (("bin", dict(color="#10386e")), *D.BINS["blue"], 14), *[("bollard", *p, 0) for p in D.BOLLARDS],
            *[(k, *p, 47 * i) for i, (p, k) in enumerate(zip(D.BOWLS, (V, Y, V)))], *[(("bowl_summer", dict(season="warm")), *p, 80 + 111 * i) for i, p in enumerate(D.BOWLS)],
            (("cobra", dict(scale=[.75, round(D.LIGHT[3] / 9.1, 2)])), *D.LIGHT[:3]), ("rack_wave", x, y, h - 90), *[((t, dict(color=c)), *(np.array([x, y]) + a * s + n * .57), h + 90 + e) for t, c, s, e in (("bike", "#6d1518", -.69, 2), ("bike_step", "#2f5d73", 0., -3), ("bike_trail", "#c8c9c4", .69, 1))]]


FIXED = _plaza() + _dooley() + [
    (("sign_teal", dict(color="#0b3d48")), 280.81, 379.70, 88.7),                                                       # board at the porch of the health sciences administration building (centre/medicine/044)
    ("bench", 49.6, 186.6, 226), ("bench", 52.6, 183.2, 226), ("bench", 56.0, 179.2, 226),                            # along the brick walk to Cox Hall (aerial)
    (("bin", dict(color="#10386e")), -16.15, 294.45, 60), (("bin", dict(color="#15171a")), -16.6, 295.3, 60),   # McDonough Plaza: woodpec/094, its camera set right with the letters in the paving, which student-center/058 and 127 show as well
    *[(("adirondack", dict(color="#1c4f9c")), x, y, h) for x, y, h in ((-20.62, 308.8, 118), (-21.1, 309.95, 140), (-20.9, 311.4, 128))],
    *[t for i in range(3) for x, y in [(-18.62 + .48 * i, 297.18 + .62 * i)] for t in (("hoop", x, y, 38), (("bike", "bike_trail", "bike_step")[i], x + .165, y + .13, 308 + 3 * i))],
    ("bench_low", -20.1, 319.4, 90), ("bench_low", -19.6, 316.6, 90),
]

# Posts with chains stand on the lawn side of these walks (rough line, +1 = right of its direction), as the photographs with solved cameras show them; there are none before Convocation Hall and the Administration building
CHAINS = [([(-36.5, 75.8), (-33.2, 78.5), (-28.7, 81.9)], 1), ([(37.5, 50), (43.2, 43.2)], 1), ([(50.3, 33.8), (57, 25.5)], 1), ([(-9.5, 22.5), (-6, 24), (3, 30)], 1), ([(18.6, 41), (30, 50.5)], 1), ([(18.5, 36.5), (25.5, 27.5)], -1), ([(32.5, 16.5), (38, 8.5)], -1), ([(40.5, 9.5), (57, 22)], -1), ([(37, 6.5), (10, -16)], 1),
          ([(70.5, 121), (73.5, 122.5), (77, 122.8), (80.5, 121.5)], 1)]

# Signs whose place a photograph shows: name -> (model, x, y, heading or None = towards the walk) ...; an empty list = the photographs show no sign. The halls of the quadrangle have a block of granite with the name on its sloping top
SIGN_AT = {"Callaway Memorial Center": [("plaque_hall", 10.56, 37.93, None)], "Bowden Hall": [("plaque_hall", 44.8, 8.0, None)], "Convocation Hall": [("plaque_hall", -75.4, -9.3, None)], "Carlos Hall": [("plaque_hall", -30.47, -53.04, None)], "Carlos Museum": [],
           "Atwood Chemistry Center": [("sign_building", -199.8, -19.45, None)], "Eagle Hall": [("sign_building", 163.1, 395.5, 355)], "Schwartz Center for Performing Arts": [("sign_beige", 187.25, -141.8, 225), ("sign_building", 231.3, -230.4, 163)], "Goizueta Business School": [("sign_beige", 245.6, -117.7, 235)], "Woodruff Library": [], "Candler Library": [],
           "Emory Student Center": [("sign_building", 25.4, 233.6, 168), ("sign_building", 12.6, 384.1, 297)]}
MOVED = {(-161, 115): (-153.6, 117.7)}                                               # places of the map that lie in the middle of a drive: the next kerb island
WAYSIGNS = [(-112, -26, "directory"), (31, 203, "directory"), (77, 146, "directory"), (-12, 312, "directory"), (214, 287, "directory"), (-34, 446, "directory"), (103, 80, "directory"), (176, -96, "directory"), (-168, -28, "directory"),
            (62, 18, "sign_way"), (-94, 166, "sign_way"), (-178, -24, "sign_way"), (291, -34, "sign_way"), (277, 474, "sign_way"), (58, 176, "sign_way"), (-22, 322, "sign_way"), (168, 384, "sign_way"), (292, 250, "sign_way"), (34, 246, "sign_way"),
            (24, 241, "kiosk")]

# Shuttle shelters of the long kind (furniture.py: shelter_long) where the laser survey of 2018 saw their roofs, about 6.9 x 2.1 m, the front .2 m higher than the back: place in the map -> middle of the roof, where the front looks
LONG_SHELTERS = {(215.0, 249.4): (215.79, 248.93, 70.5), (212.9, 266.1): (213.57, 265.73, 97.0), (225.8, 234.3): (226.36, 234.14, 38.0), (249.7, 224.8): (250.89, 223.64, 5.0), (290.2, 289.5): (293.03, 289.0, 86.0)}
# Tall lights over public streets: name, spacing, sides (+1 right of the mapped direction), model
QUAD = [(-122, -42), (-88, -95), (70, 14), (40, 66)]                                  # the quadrangle with the walks before its halls
HOSPITAL = [(316, -32), (402, -32), (402, 125), (316, 125)]                          # forecourt and arrival of the hospital tower (euhtower/022, 028, 029, 035)
MODLANG = [(-53, 60), (-42, 54), (-20, 63), (-14, 78), (-4, 98), (2, 108), (-2, 119), (-16, 117), (-24, 104), (-42, 90), (-53, 82)]     # walk before Modern Languages (film 01-04, 07, Emory_university_psychology)
SCHWARTZ = [(214, -238), (262, -224), (282, -217), (282, -207), (262, -209), (228, -217), (214, -221)]    # lawn on North Decatur Road (006, 011, 034, 036)
GOIZUETA = [(214, -119), (224, -118), (229, -103), (217, -101)]                      # lawn before the business school (010)
HARRIS = [(285, 30), (297, 30), (297, 80), (285, 80)]                                # Clifton Road front (001, 002)
GAMBRELL = [(362, -146), (408, -146), (408, -142), (362, -142)]                      # south front of the law school (009, 012)
LIBRARY = [(86, 6), (98, 6), (108, 20), (114, 32), (113, 36), (98, 36), (88, 22)]     # forecourt of the Woodruff Library (008, 024, 026, 027)
PECENTER = [(-80, 294), (-66, 294), (-66, 308), (-80, 308)]                          # arch of the Woodruff P. E. Center (063)
SOUTHWALK = [(92.5, 659.3), (103.9, 665.6), (114.6, 655.5), (118.1, 657.4), (137.1, 621.2), (144.6, 608.1), (174.4, 554.0), (173.8, 548.8), (161.7, 549.0), (151.2, 554.7), (135.3, 583.6), (127.8, 594.3)]      # walk, lawn, terrace and lane beside 1462 Clifton Road (1462clifton/001, 006-010, rsph/047, 085)
SEEN_ALL = [QUAD, HOSPITAL, MODLANG, SCHWARTZ, GOIZUETA, HARRIS, GAMBRELL, LIBRARY, PECENTER, SOUTHWALK]                                                           # nothing stands in these areas by rule: some sixty photographs with solved cameras show what there is
PORCH = [(284, 379.5, 5.4), (284, 386, 5.4), (284, 392.5, 5.4), (284, 399, 5.4), (284, 403, 4.5)]    # lawn before the porch of the health sciences administration building: photographs show neither benches nor lamps
NOLAMP = PORCH + [(-101, -244, 24), (-122, 47, 31), (-241, -177, 24), (-206, -138, 13), (190, 380, 22), (-126, -293, 15), (-146.5, -266, 9), (93, 66, 12), (-111.2, 0, 7), (23.5, 172, 3), (12.7, 178.9, 5), (11.1, 197.4, 4)]                                         # no lamp posts by rule: the photographs show Haygood-Hopkins gate (its lantern hangs in the arch) and Lawley Fountain
LAMP_AT = [("lamp", 195.5, 383.2, None), ("lamp", 207.2, 393.2, None), ("lamp", 277.02, 366.89, None)]    # beside the big stair behind Lawley Fountain (centre/whscab/001, medicine/037) and before the health sciences administration building: model, x, y, height of the foot where the building model makes the ground
MODEL_RAILS = {1081976377, 1081976365, 1081976367}                                    # stairs whose handrails belong to a building model
ROADLIGHT = [("Clifton Road", 40, (1, -1), "cobra"), ("North Decatur Road", 46, (1,), "cobra"), ("Haygood", 44, (1, -1), "cobra"), ("Michael Street", 40, (1,), "cobra"), ("Houston Mill", 48, (1,), "cobra"), ("Oxford Road", 48, (-1,), "cobra"), ("Gambrell", 40, (1,), "cobra"), ("Gatewood", 44, (1,), "cobra")]
# Streets with wooden poles and overhead wires: name, spacing, side
UTILITY = [("North Decatur Road", 41, 1), ("Oxford Road", 40, 1), ("Houston Mill Road", 43, -1), ("Burlington Road", 41, 1), ("Emory Road", 41, 1), ("Ridgewood Drive", 41, 1), ("Harvard Road", 41, 1), ("Cornell Road", 41, -1), ("Westminster Way", 41, 1), ("Vickers Drive", 41, 1)]

# Lights of the sports grounds, measured in the lidar: model, x, y, heading, height
FIELDLIGHTS = [("tracklight", -150.6, 136.3, 347, 30.3), ("tracklight", -200.0, 123.2, 0, 32.3), ("tracklight", -264.0, 129.5, 30, 35.2), ("tracklight", -264.3, 226.0, 126, 32.8), ("tracklight", -134.3, 232.2, 226, 33.0),
               ("fieldlight", -96.0, 324.8, 0, 21.2), ("fieldlight", -62.4, 324.8, 0, 21.1), ("fieldlight", -28.2, 369.0, 260, 20.6),
               *[("tennislight", x, y, 90, 10.7) for x in (-224.0, -191.4, -156.5) for y in (335.3, 347.2, 359.2)], *[("tennislight", -124.1, y, 270, 10.7) for y in (335.5, 347.3, 359.4)]]
GOALS = [(-229.6, 184.0, 90), (-190.4, 181.0, 270), (-140.3, 182.7, 270)]
PITS = [(-264.35, 204.3, "#ecebe6"), (-136.45, 157.72, "#b3bdd3"), (-136.45, 161.97, "#b3bdd3")]  # landing mats of the pole vault under their covers: a white one in the west, a pale blue one twice as deep in the east
# The tennis courts from the aerial picture and centre/woodpec/042-046: a high fence with dark cloth on three sides; between its runs along the walk it steps back in a V with a gate in one leg
# (left end, apex x, apex y, right end, gate in the right leg?); a low barrier with cloth in front of the stands on the north side; umpires' chairs, benches and bins between the courts
TENNIS = dict(run=[[(-209.2, 329.45), (-222.1, 329.45), (-224.5, 331.1), (-224.5, 368.4)], [(-206.1, 329.45), (-192.8, 329.45)], [(-189.0, 329.45), (-174.2, 329.45)], [(-170.8, 329.45), (-157.7, 329.45)], [(-154.5, 329.45), (-141.1, 329.45)], [(-137.8, 329.45), (-125.9, 329.45), (-122.75, 332.2), (-122.75, 362.9), (-125.6, 366.4), (-126.6, 368.4)]],
              notch=[(-209.2, -207.6, 331.1, -206.1, 0), (-192.8, -190.9, 331.4, -189.0, 1), (-174.2, -172.5, 331.2, -170.8, 0), (-157.7, -156.05, 330.95, -154.5, 0), (-141.1, -139.6, 331.0, -137.8, 0)],
              low=[[(a, 365.45), (b, 365.45)] for a, b in ((-224.3, -208.3), (-206.9, -192.8), (-189.4, -174.3), (-172.9, -158.2), (-154.9, -140.3), (-138.9, -126.2))] + [[(-224.5, 368.45), (-126.6, 368.45)]],
              umpire=[(-193.2, 348.1, 270), (-157.9, 348.3, 270)], bench=[(-192.7, 350.1, 270), (-192.6, 345.9, 270), (-190.1, 350.0, 90), (-190.1, 345.0, 90), (-157.7, 350.3, 270), (-157.4, 345.4, 270), (-155.6, 350.0, 90), (-155.6, 345.3, 90)],
              bin=[(-191.7, 348.7, 270, "#12357d"), (-191.05, 348.75, 90, "#123322"), (-156.75, 348.9, 270, "#12357d"), (-156.1, 348.95, 90, "#123322")])
BLEACHERS = [(c + d, 366.95, 180) for c, n in ((-216.5, 2), (-199.8, 2), (-182.0, 2), (-165.4, 2), (-147.7, 2), (-132.6, 1)) for d in ((-3.23, 3.23) if n > 1 else (0.,))]


def _oval(a0, a1, cx, n=26, r=44.7): t = np.radians(np.linspace(a0, a1, n)); return [(cx + r * np.cos(a), 183 + r * np.sin(a)) for a in t]


TRACK_FENCE = _oval(163, 270, -245.) + _oval(270, 415, -154.)

# Places to eat outdoors. kind -> table, chair, chairs, umbrella, chair colour, distance of the chairs
CAFE = dict(cox=("table_round", "chair", 4, "#1c4f86", "#8d9196", .84), hall=("table_round", "chair", 4, None, "#8d9196", .84), goizueta=("table_round", "chair", 4, "#1c4f86", "#2a5f9e", .84), square=("table_square", "chair_shell", 4, None, "#21508c", .70), health=("table_round", "chair", 4, "#d9d2bd", "#9aa0a4", .84), teak=("table_teak", "chair_teak", 4, None, None, .98),
            metal=("table_x", "chair_slat", 4, None, "#77787a", .74), wicker=("table_wicker", "chair_wicker", 4, None, None, .93),
            coffee=("table_square", "chair_slat", 4, None, "#2b2420", .76))
FLOORS = dict(metal=-3.2, wicker=-3.2, cox=-2.22, hall=7.68)               # heights of terraces that belong to a building model
TABLES = dict(
    cox=[(85.3, 195.3, "aerial"), (88.6, 197.7, "aerial"), (91.8, 199.9, "aerial"), (94.9, 202.1, "aerial"), (66.4, 184.6, "aerial")],
    goizueta=[(256.9, -88.8, "aerial"), (257.1, -92.2, "aerial"), (266.8, -89.6, "aerial"), (257.6, -96.2, "aerial"), (262.8, -94.2, "aerial"), (260.4, -98.0, "aerial"), (264.2, -98.6, "aerial")],
    hall=[(x, y, "lidar") for x, y in ((333.71, 21.68), (333.55, 17.77), (333.02, 12.47), (332.47, 7.76), (331.51, 3.95), (332.36, .46), (330.84, 19.24), (330.88, 15.64), (329.34, 10.62), (329.17, 7.62), (328.45, .91))],     # forecourt of the hospital tower
    teak=[(18.0, 52.0, "inferred")],
    metal=[(x, y, "photo") for x, y in ((-128.6, 43.2), (-130.2, 45.6), (-133.7, 50.0), (-135.7, 52.7), (-138.6, 57.1), (-141.3, 60.6), (-125.7, 43.5), (-129.0, 48.9), (-134.0, 55.5), (-139.0, 62.5), (-126.2, 49.6), (-129.7, 54.0), (-132.2, 58.6), (-135.0, 60.9))], wicker=[(-119.9, 57.2, "photo"), (-113.9, 61.0, "photo")],
    coffee=[(x, y, "photo", *u) for x, y, *u in ((-220.95, -191.6, (.75, -.15)), (-219.1, -187.0, (.35, -.7)), (-219.9, -185.4, (-.75, .65)), (-222.2, -184.7), (-224.3, -190.6, (-.55, .3)), (-224.1, -188.0, (-.8, .1)), (-225.7, -188.6), (-206.2, -148.7), (-203.4, -154.0))])
PLANTERS = [(47.0, 186.6), (71.6, 195.4), (66.44, 188.98), (291.0, 262.0), (216.6, 283.0), (219.6, 260.8), (101.0, 78.6), (104.4, 74.8), (-14.6, 275.6), (-22.4, 294.0), (260.4, -84.8), (253.4, -84.8)]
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
    ((402, 445), (455, 445), 20, 0, .55), ((405, 430.3), (465, 430.3), 23, 180, .5), ((-14.5, -309), (-14.5, -341), 12, 90, .5), ((-124.2, 941.6), (-91.2, 919.3), 16, 35, .25), ((-105.3, 943.9), (-78.9, 926.0), 13, 215, .25), ((-101.6, 949.1), (-81.9, 935.5), 9, 4, .3), ((-98, 840), (-105, 816), 8, 90, .4),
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
FLEET = [((-181, 556.6), (-150.6, 543.4), 11, 42, .95, "van", W), ((-146, 541.4), (-103.6, 523.6), 15, 42, .85, "pickup", W), ((-192.4, 567), (-195.2, 561.4), 3, 70, 1., "van", W), ((-183.4, 541.6), (-172.4, 537.6), 4, 160, .8, "van", W), ((42.2, 429), (42.6, 411), 4, 180, .7, "van", W), ((48, 427), (48.2, 411), 4, 180, .6, "pickup", W), ((88, 115), (90.4, 108), 2, 160, 1., "van", W), ((63.4, 594), (75, 592), 4, 170, 1., "pickup", W)]
CARTS = [(75.4, 122.0, 95), (-60.6, 104.0, 60), (150.6, 372.4, 90), (-245.0, 236.0, 90), (13.4, 372.0, 20)]

# The plaza in front of the Pitts Theology Library, read from three film stills with solved cameras (tools/buildings/poses/theology.json)
PICNIC = {(92, 413): (90.8, 411.2, 71, "photo"), (84, 409): (82.2, 410.05, 71, "photo")}                                                                 # picnic tables of the map before the south gable of Raoul Hall, as photograph dorms/095 shows them (its camera solved with the building): x, y, heading
QUIET = PORCH + [(-227.3, -30.4, 3), (-122, 47, 31), (-109.8, 19.2, 5), (-14, 299, 17), (-4.1, 318.3, 3), (-3, 284, 9), (-241, -177, 24), (-206, -138, 13), (190.5, 384.5, 9), (19.5, 180.0, 9), (33.5, 178.9, 2.6), (11.4, 197.2, 2.5)]                            # here the photographs show what there is: no furniture by rule, no racks of the map
_cam = {4: (-119.7, 34.6), 5: (-121.4, 32.7), 3: (-93.4, 40.7)}
PITTS = dict(bollard=[(-125.0, 40.65), (-120.87, 43.6), (-114.76, 48.84), (-112.39, 50.57), (-111.6, 51.4), (-108.9, 53.2)],
             pot=[(x, y, float(np.degrees(np.arctan2(_cam[k][0] - x, _cam[k][1] - y)))) for x, y, k in ((-123.68, 41.5, 4), (-122.13, 42.6, 4), (-113.5, 49.7, 5), (-110.2, 52.15, 5), (-98.82, 60.66, 3))],
             lamp=[(-129.18, 41.66, 0), (-134.0, 47.91, 1), (-138.24, 53.4, 0), (-142.42, 58.8, 0)], wall_lamp=[(-97.85, 61.5)], rack=[(-100.55, 59.5, 327)],
             umbrella=[(-138.9, 59.9), (-137.2, 61.5), (-135.3, 55.1), (-133.4, 56.8), (-131.5, 50.1), (-129.5, 51.8), (-127.6, 45.8), (-125.8, 47.2)],  # square, white and open in the aerial photograph of October 2025
             floor=-3.2)                                                               # height of the terrace in the model of the library, up to 6 m above the ground under it
# The Oxford Road Building from six photographs with solved cameras (tools/buildings/poses/oxford-road-building.json): the street with the coffee terrace, and the brick court on the campus side
OXFORD = dict(lamp=[(-245.7, -178.8), (-236.65, -188.77), (-224.95, -195.1), (-261.2, -151.0), (-249.9, -162.6)], phone=[(-233.0, -188.5, 226)], sign=[(-243.25, -175.65, 137)], hydrant=[(-244.9, -179.4, 226)], nopark=[(-250.2, -165.0, 226)],
              bin=[(-247.75, -166.9, 226, "#15171a"), (-247.0, -166.6, 226, "#123322"), (-213.75, -138.25, 55, "#10386e"), (-212.95, -137.7, 55, "#123322")], rack=[(-260.3, -153.2, 317, 2), (-257.9, -155.9, 317, 1), (-255.2, -158.9, 317, 3), (-252.0, -162.7, 317, 0)],
              bench=[(-195.6, -133.0, 325), (-199.8, -136.3, 322), (-208.15, -134.35, 132), (-200.95, -122.6, 101)], lamp_banner=[(-206.05, -144.3, 228)], dome=[(-200.0, -140.2)])
# Emory Village, read off photographs of the shops with solved cameras (tools/buildings/poses/village-*.json): black bollards and bins before the corner building, the street lamp with the bent arm; the stone sign and
# its boulder in the bed opposite the main gate from two photographs and the aerial picture, one metre to the west of the real place because the kerb is drawn there
VILLAGE = dict(bollard=[(-114.10, -296.40), (-115.63, -295.01), (-117.34, -293.81), (-119.17, -292.78), (-121.07, -291.80), (-122.96, -290.96), (-125.15, -290.66), (-127.10, -290.15), (-129.30, -289.31), (-131.25, -288.55), (-133.45, -287.90), (-135.3, -287.5), (-137.5, -287.3)],
               bin=[(-133.1, -294.6), (-143.9, -294.2)], lamp=[(-150.9, -296.1, 341.6)], sign=[(-144.15, -266.3, 75)],
               give_way=[(-142.53, -264.96, 326), (-133.71, -291.5, 288)], ped=[(-144.69, -275.11, 62)])   # signs in IMG_1976, distances from their size (36 and 30 inches)
NOPED = [(-144.76, -258.54, 4), (-230.07, -196.34, 5)]                                                         # crossings where the photographs show no yellow sign
NOPOLE = [(258.0, -226.0, 14), (-125.0, -291.5, 14), (-145.3, -271.5, 9), (-120.5, -271.5, 13)]                                    # no wooden poles by rule: the photographs show there are none
# Asbury Circle from coxhall/027: a worn blue line across the brick, its drain, lids, bins, a lamp with a red-violet banner
ASBURY = dict(dash=[(8.93 + .833 * t, 236.04 - 1.708 * t, 154) for t in range(-5, 6)], grate=[(12.97, 232.85, 95), (13.42, 232.75, 95)], manhole=[(9.41, 237.71, 1.), (12.02, 234.59, .35), (15.6, 229.0, .35), (22.04, 225.04, .35)],
              bin=[(37.9, 213.9, "#10386e"), (38.2, 213.3, "#123322"), (36.1, 204.2, "#10386e"), (36.5, 203.7, "#123322")], lamp=[(42.9, 212.6, "#8c1d5a")],
              chalk=[("chalk_welcome", 9.5, 243.5, 150), ("chalk_sun", 10.9, 240.6, 150), ("chalk_day", 25.0, 231.5, 205), ("chalk_flower", 26.6, 232.9, 205)])
# The word in the paving of McDonough Plaza (woodpec/094), read when one looks west: letter, metres along its foot line
WORD = ((-9.35, 296.75), 266.5, [("inlay_e", .80), ("inlay_m", 2.72), ("inlay_o", 5.12), ("inlay_r", 7.32), ("inlay_y", 9.37)])
# The dry stream bed in the middle of Woodruff Circle: field stones along the gravel, each a dark spot of its own on the aerial picture of October 2025; turn, size in metres and which of three shapes are free
STONES = [(267.2, 259.6, 336, 0.99, 0), (265.4, 246.4, 82, 0.98, 1), (261.2, 245.8, 206, 0.95, 0), (260.2, 244.6, 150, 0.94, 1), (271.0, 257.8, 224, 0.81, 0), (268.4, 247.4, 47, 0.78, 2), (259.0, 260.0, 294, 0.69, 2),
          (239.0, 265.6, 355, 0.75, 1), (252.4, 260.6, 31, 0.76, 2), (265.0, 258.8, 176, 0.8, 0), (260.2, 255.8, 167, 0.82, 2), (255.2, 259.6, 266, 0.73, 1), (266.0, 264.4, 229, 0.59, 2), (258.2, 261.8, 97, 0.81, 1),
          (247.0, 263.6, 187, 0.71, 0), (269.8, 257.2, 357, 0.71, 1), (267.8, 249.4, 352, 0.66, 2), (242.8, 262.6, 176, 0.74, 1), (266.2, 248.2, 238, 0.67, 0), (262.0, 256.0, 19, 0.67, 0), (265.6, 261.4, 278, 0.57, 0),
          (263.0, 259.6, 78, 0.66, 0), (245.0, 263.2, 295, 0.56, 2), (258.2, 258.8, 258, 0.51, 1), (265.4, 257.8, 149, 0.62, 0), (256.6, 256.4, 296, 0.59, 0), (245.2, 265.6, 32, 0.6, 1), (262.0, 260.6, 27, 0.65, 2),
          (268.6, 257.0, 14, 0.62, 2), (246.2, 265.4, 272, 0.59, 1), (266.6, 265.0, 297, 0.49, 1), (241.0, 262.4, 38, 0.51, 0), (256.6, 259.6, 279, 0.55, 1), (254.6, 257.0, 319, 0.62, 2), (250.0, 263.6, 21, 0.51, 0),
          (269.8, 262.6, 84, 0.52, 0), (269.0, 255.2, 325, 0.43, 0), (269.2, 248.2, 347, 0.62, 1), (249.8, 261.8, 115, 0.53, 1), (268.0, 258.8, 307, 0.43, 1), (266.6, 258.2, 191, 0.54, 2), (242.8, 266.0, 348, 0.53, 1),
          (267.8, 265.6, 354, 0.49, 1), (267.8, 263.6, 205, 0.5, 1), (255.8, 262.0, 127, 0.46, 0), (264.4, 260.0, 194, 0.39, 1), (250.6, 259.4, 322, 0.57, 0), (263.8, 257.8, 41, 0.42, 1), (265.4, 256.0, 49, 0.46, 0),
          (269.0, 265.0, 31, 0.39, 0), (263.2, 261.2, 18, 0.45, 2), (251.6, 262.6, 169, 0.47, 0), (260.8, 259.6, 87, 0.49, 2), (253.4, 258.4, 321, 0.45, 2), (268.4, 253.6, 205, 0.42, 1), (270.4, 260.8, 79, 0.44, 1),
          (268.0, 254.8, 305, 0.38, 0), (264.8, 262.0, 197, 0.39, 2), (264.8, 263.6, 320, 0.4, 0), (269.8, 254.0, 139, 0.34, 2)]
# Seen once: a stone with a tablet (fl_53244835120), hurdles by the track (woodpec/053), a sign on the lawn (coxhall/028)
SINGLE = [("plaque_stone", -48.5, 43.0, 140), ("hurdles", -126.6, 222.6, 270), ("hurdles", -126.2, 219.4, 270), ("yardsign", -211.8, -187.2, 140)]

# ---- read from about 120 photographs with solved cameras (tools/buildings/poses): lines of sight of two of them crossed, or the foot of a thing followed to the ground; good to about 0.3 m ----
SEEN_BENCH = dict(bench_stone=[(5.81, 36.17), (23.91, 47.41), (30.3, -2.0), (51.4, 12.1), (59.16, 31.34), (65.0, 26.05), (46.34, 51.71), (42.4, 58.0), (-79.23, -13.08), (-58.81, 2.58), (-24.12, -48.76), (-43.82, -63.62), (-91.45, -86.56), (-97.58, -76.46), (-109.81, -58.55), (-116.62, -49.61)],      # marble slabs before the halls of the quadrangle; the one at (-58.81, 2.58) stands 3 m further west, in the bed at the ramp of Convocation Hall (u_news19): there the game has shrubs
                  bench=[(1.84, 100.53), (-4.37, 95.54), (29.1, 78.7), (32.61, 81.05)])                                                                                                                                                                                                    # teak at the back of Callaway
_g, _k, _b = "#123322", "#15171a", "#10386e"
SEEN_BIN = [(-236.08, -42.34, _k), (-229.49, -42.57, _k), (12.5, 41.45, _g), (11.95, 41.02, _k), (39.4, 3.6, _k), (40.0, 4.1, _k), (-72.75, -7.38, _g), (-71.95, -6.78, _k), (-31.12, -55.25, _g), (-31.25, -55.96, _b), (-89.1, -88.15, _k), (-88.71, -88.74, _k), (-88.29, -89.29, _k), (56.83, 27.55, _g), (56.95, 26.84, "#1b1512"), (-.95, 94.5, _g), (-1.5, 94.1, _b), (35.0, 72.9, _b), (36.6, 73.9, _g), (70.6, 141.0, _k),
            (160.09, 406.06, _g), (159.56, 407.23, _k), (88.07, 12.98, _b), (-36.9, 91.9, _b), (-36.4, 91.1, _g), (390.3, -140.0, _k), (87.33, -128.75, _g), (87.72, -129.73, _b), (-158.0, -277.6, _k)]     # Eagle Hall, library, Modern Languages, law school, Rich Memorial, village square
IN_PAVING = [(-236.65, -188.77), (-129.62, -302.6)]                                       # beside.py leaves these where they are: a photograph shows the lamp in the pavement, in line with the pits of the trees; the bench stands on a terrace
# lamps: x, y, model, colour of a banner, side it hangs on (heading from the post), height of the deck it stands on
_navy, _teal, _gold, _red = "#0a2560", "#0e7f95", "#c98a12", "#b8431d"
SEEN_LAMP = [(19.13, 39.13, "lamp_glass", _navy, 294), (36.8, 50.02, "lamp", _navy, 123), (39.6, 9.9, "lamp_glass"), (-66.6, -3.0, "lamp_glass"), (-77.1, -10.2, "lamp_glass"), (-89.4, -87.4, "lamp_glass"), (54.84, 25.37, "lamp", _teal, 144), (51.5, 166.8, "lamp", _navy, 213),                                                     # quadrangle
             (3.71, 100.22, "lamp_glass"), (-4.27, 93.31, "lamp_glass"), (28.95, 79.72, "lamp_glass"), (-106.67, 56.39, "lamp", _gold, 148), (-120.71, 15.62, "lamp_glass"), (-175.96, -10.31, "lamp"),                                                              # back of Callaway, theology, White Hall
             (-213.1, -9.69, "lamp"), (-206.76, .73, "lamp"), (-199.77, -6.71, "lamp"), (-241.2, -28.75, "lamp"), (-228.21, -12.64, "lamp"), (-223.0, -28.3, "lamp"), (-189.34, -36.07, "lamp"), (-196.24, -40.73, "lamp"), (-194.39, -17.65, "lamp"), (-167.65, -61.15, "lamp"), (-238.1, -38.6, "lamp"),      # Atwood, mathematics
             (-133.4, -74.1, "lamp", _navy, 241), (28.42, -47.0, "lamp_glass"), (6.58, -51.43, "lamp_glass"), (30.94, -41.45, "lamp_glass"),                                                                         # administration, museum, Cox Hall
             (-.27, 324.08, "lamp"), (6.5, 291.0, "lamp"), (-15.3, 289.6, "lamp", _navy, 160), (-29.0, 295.4, "lamp"), (30.03, 389.36, "lamp"), (26.9, 376.0, "lamp"), (10.3, 384.3, "lamp"), (2.04, 355.2, "lamp"),
             (-37.2, 75.15, "lamp_glass", _gold, 325), (-49.4, 63.0, "lamp_glass"), (-25.2, 70.35, "lamp_glass"), (-12.82, 108.55, "lamp_glass"), (-7.44, 111.93, "lamp_glass"),                                          # Modern Languages
             (158.74, 408.43, "lamp"), (112.45, 393.05, "lamp"), (133.88, 430.88, "lamp"), (124.7, 443.2, "lamp"), (133.2, 401.9, "lamp"), (104.5, 408.9, "lamp"),                                                      # Eagle Hall and its court
             (116.3, 478.1, "lamp", _navy, 90), (101.4, 477.6, "lamp"), (85.7, 476.6, "lamp"), (67.7, 476.6, "lamp"), (10.0, 472.0, "lamp"), (88.4, 490.1, "lamp"),                                                     # Eagle Row (raoul/096)
             (218.3, -221.7, "lamp", _gold, 27), (264.2, -213.2, "lamp", _red, 258), (191.08, -143.74, "lamp"), (192.14, -127.14, "lamp", _navy, 135), (218.71, -115.05, "lamp"),                                       # Schwartz Center, Goizueta
             (379.57, -140.72, "lamp"), (391.9, -140.5, "lamp"), (114.7, 41.0, "lamp"),                                                                                                                                 # law school, library
             (-160.0, -267.4, "lamp")]                                                                                                                                                                                  # brick square of the village (the four round the fountain belong to its model)                                                 # student center
SEEN_HYDRANT = [(-52.85, 79.63), (-98.4, -82.3), (-196.8, -17.8), (10.8, 270.4)]
GONE = {(77, 139), (-12, 115), (20, 172)}                                                        # bollards of the map: photographs show four of them before Cox Hall, see SINGLE, and three at Tull Plaza, which belong to the model of the footbridge
SINGLE += [("bollard", 73.69, 136.64, 0), ("bollard", 75.47, 137.76, 0), ("bollard", 77.19, 138.88, 0), ("bollard", 78.93, 139.98, 0), ("pot_stone", 70.5, 139.0, 120), ("kiosk", 65.5, 110.9, 20), ("cpost", 1.9, 104.4, 0), ("cpost", .9, 99.6, 0)]      # before Cox Hall and at the back of Callaway
SINGLE += [*[("bollard", x, y, 0) for x, y in ((159.16, 400.73), (159.78, 402.69), (160.15, 404.52), (107.33, 397.31), (109.19, 397.45), (110.93, 397.24))], ("bench", 115.0, 400.15, 272),                                               # Eagle Hall: passage and court (091, 094, 100)
           ("bench", 229.7, -218.7, 167), ("bench", 233.65, -217.75, 167), ("bench", 251.55, -213.5, 167), ("bench", 254.85, -212.7, 167), ("sign_ped", 243.8, -229.6, 75), ("sign_stop", 192.5, -144.5, 260),                         # Schwartz Center (006, 011, 031, 034)
           *[("granitepost", x, y, 353) for x, y in ((215.0, -120.2), (216.1, -120.1), (217.2, -119.95), (218.3, -119.8), (219.4, -119.6), (220.5, -119.4), (221.7, -119.1))],                                                         # before the lawn of the business school (010)
           ("bench", 396.8, -141.3, 180), ("bench", 400.35, -141.5, 180), ("bench", 404.1, -141.7, 180), ("bench_white", 340.3, -65.0, 270), ("bench_white", 340.45, -69.6, 270), ("bench_white", 340.7, -73.9, 270),                 # law school (002, 009)
           ("bench", 81.4, 7.3, 60), ("bench", 114.6, 20.2, 8), ("bench", -10.9, 105.0, 57), ("bench", -5.1, 109.7, 245), ("bench_stone", 88.5, -130.3, 233), ("bench_new", -192.6, 43.65, 228), ("bench_new", -187.25, 35.95, 228), ("lamp_crook", 300.6, -24.6, 95),           # library, Modern Languages, Rich Memorial, Emerson Hall, hospital (028)
           ("bench_iron", -126.45, -304.6, 33), ("bench_iron", -129.85, -303.15, 33), ("aboard", -123.83, -294.93, 35, "coffee"), ("bench", -204.84, 37.82, 145), ("lamp_court", -212.88, 34.75, 0), ("lamp_court", -208.08, 39.58, 0),
          *[("tallgrass", x, y, h) for x, y, h in ((-106.39, -243.77, 202), (-105.4, -242.85, 53), (-100.5, -248.35, 124), (-99.68, -248.04, 225), (-99.59, -247.28, 283))],                    # fountain grass at the pillars of the main gate (tour_8005); the flowers in those beds belong to the plants
                                                                                       # Emory Village, the corner (wn_slice)
           ("bench_ring", -158.8, -269.2, 0), ("bench_iron", -163.7, -267.5, 48), ("bench_iron", -161.9, -270.5, 62), ("bench_iron", -160.9, -274.4, 75), ("bench_iron", -153.3, -269.5, 308), ("bench_iron", -155.2, -272.2, 308)]    # its brick square (Golden_Sculpture, aerial)
# black picket fence on the raised bed at the north-west corner of the student center (posts, from the modeller of the building)
PICKET = [[(-1.07, 340.77), (-.97, 338.77), (-1.97, 336.47), (-2.77, 334.47), (-3.17, 332.97), (-2.97, 331.07), (-2.97, 328.57), (-2.87, 327.47), (-2.27, 324.37), (-.82, 324.47), (.53, 323.67), (1.43, 324.27), (2.0, 323.81)]]
# court of the psychology building, from photographs of 2024 and 2025 (pais_exterior_side_01-04, tour_9866): height of the paving, then model, x, y, heading, colour; chairs belong to the table before them
PAIS = [(-12.585, [("table_long", -292.7, 17.97, 334.6 + 90, None), ("bench_low", -292.07, 19.04, 64.6, None), *[("chair_teak", x, y, h, None) for x, y, h in ((-291.39, 17.46, 291.3), (-291.97, 16.62, 331.7), (-292.1, 20.09, 201.4), (-292.84, 16.5, 5.5), (-293.36, 19.68, 154.9))]]),
        (-12.585, [("table_teak", -289.66, 19.88, 23.3, None), *[("chair_teak", x, y, h, None) for x, y, h in ((-289.62, 20.68, 183.3), (-290.46, 20.0, 98.3), (-289.71, 19.09, 3.3), (-288.87, 19.77, 278.3))]]),
        (-12.585, [("table_mid", -284.91, 41.03, 23.3 + 90, None), *[("chair_teak", x, y, h, None) for x, y, h in ((-284.31, 40.28, 321.2), (-283.95, 41.11, 265.4), (-285.87, 40.95, 85.4), (-285.52, 41.78, 141.2), (-284.46, 42.09, 203.3))]]),
        *[(-12.585, [("chair_teak", x, y, h, None)]) for x, y, h in ((-287.07, 30.96, 98.3), (-287.05, 33.02, 338.3), (-287.09, 37.5, 123.3))], (-12.585, [("bin", -284.7, 21.93, 143.3, _b)]), (-12.585, [("bin", -284.13, 22.24, 143.3, _g)]), (-12.6, [("lamp_glass", -281.52, 23.51, 23.3, None)]),
        (-16.5, [("lamp_glass", -268.89, 78.23, 23.3, None)]), (-16.53, [("bin", -279.73, 75.82, 23.3, "#3a2b20")]), *[(-12.75, [("hoop", x, y, 354.2, None)]) for x, y in ((-287.91, -12.8), (-287.78, -14.0), (-287.66, -15.19))], *[(-16.4, [("hoop", x, y, 323.3, None)]) for x, y in ((-265.76, 84.5), (-264.6, 85.42))]]
# court between Atwood and Emerson, from flickr 22993908646 (autumn 2015): the timber stage of the model atwood-court and the arcade of Atwood
COURT = [(-7.53, [("table_round", -204.73, 44.8, 300.7, None), ("chair", -204.98, 44.19, 30.7, "#b9bdc0"), ("chair", -205.45, 44.8, 120.7, "#b9bdc0"), ("chair", -204.08, 44.49, 300.7, "#b9bdc0"), ("chair", -204.86, 45.46, 168.7, "#b9bdc0")]),
         (-7.53, [("table_round", -205.21, 46.85, 304.3, None), ("chair", -204.64, 46.41, 304.3, "#b9bdc0"), ("chair", -204.95, 47.45, 203.7, "#b9bdc0")]),
         (-7.53, [("table_round", -203.14, 47.07, 307.7, None), ("chair", -202.76, 46.45, 307.7, "#b9bdc0"), ("chair", -203.74, 47.47, 127.7, "#b9bdc0"), ("chair", -202.63, 47.59, 224.0, "#b9bdc0")]),
         (-7.53, [("table_round", -203.03, 48.55, 310.6, None), ("chair", -203.73, 48.75, 106.2, "#b9bdc0"), ("chair", -203.02, 49.26, 181.3, "#b9bdc0"), ("chair", -202.43, 49.1, 227.6, "#b9bdc0")]),
         (-7.81, [("table_pale", -218.64, 33.92, 35, "#e9e8e2"), ("chair", -218.22, 33.32, 325.0, "#eceae4"), ("chair", -219.01, 34.45, 145.0, "#cfd2d2")]),
         (-7.81, [("table_pale", -220.74, 36.92, 35, "#e9e8e2"), ("chair", -220.29, 36.28, 325.0, "#eceae4"), ("chair", -221.19, 37.56, 145.0, "#cfd2d2")]),
         (-7.81, [("table_pale", -222.89, 39.99, 35, "#e9e8e2"), ("chair", -222.53, 39.48, 325.0, "#eceae4"), ("chair", -223.34, 40.63, 145.0, "#cfd2d2")]),
         (-7.81, [("table_pale", -224.71, 42.59, 35, "#e9e8e2"), ("chair", -224.27, 41.96, 325.0, "#eceae4"), ("chair", -225.16, 43.23, 145.0, "#cfd2d2")]),
         (-7.81, [("table_pale", -226.48, 45.12, 35, "#e9e8e2"), ("chair", -226.08, 44.55, 325.0, "#eceae4"), ("chair", -226.87, 45.67, 145.0, "#cfd2d2")])]
# raised brick terrace at the lower entrance of Atwood (model atwood), read from the lidar of 2018; kind and colour after the court; every thing with its own height
TERRACE = [(-7.528, [('table_round', -242.57, -8.17, 0.0, None, -7.528), ('chair', -243.22, -8.54, 60.0, '#b9bdc0', -7.525), ('chair', -243.14, -7.7, 130.0, '#b9bdc0', -7.498), ('chair', -242.01, -8.65, 310.0, '#b9bdc0', -7.557)]),
           (-7.629, [('table_round', -242.11, -10.84, 0.0, None, -7.629), ('chair', -242.5, -11.49, 26.0, '#b9bdc0', -7.644), ('chair', -241.86, -11.56, 345.0, '#b9bdc0', -7.658), ('chair', -241.39, -11.01, 283.0, '#b9bdc0', -7.652)]),
           (-7.744, [('table_round', -238.58, -11.78, 0.0, None, -7.744), ('chair', -238.57, -11.05, 181.0, '#b9bdc0', -7.725), ('chair', -239.25, -12.1, 65.0, '#b9bdc0', -7.739), ('chair', -238.1, -12.35, 320.0, '#b9bdc0', -7.776)])]
