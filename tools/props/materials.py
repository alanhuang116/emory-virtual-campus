"""Material table shared by every prop. Order = id (append only). Colours are sRGB hex of the real, dry surface; the exporter converts them to linear."""
LAYERS = ["wood", "timber", "concrete", "rock", "marble", "coat", "zinc", "bronze", "cloth", "plastic", "perf", "soil"]          # detail texture array
F = dict(TINT=1, ATLAS=2, NIGHT=4, FLEX=8, GLASS=16, MESH=32, COAT=64, DUST=128, LAMP=256, LINES=512, CLOTH=1024, CUT=2048, LIVERY=4096, INSIDE=8192, BEAM=16384, CHALK=32768)
_M = [
    # name, colour, roughness, metalness, layer, tiles per metre, flags, second colour (text, light), light strength
    ("black", "#17181a", .42, 0, "coat", 3, "DUST"), ("bronzepaint", "#3a322b", .5, 0, "coat", 3, "DUST"), ("zinc", "#9a9d9f", .48, .75, "zinc", 3, "DUST"),
    ("teak", "#a09587", .82, 0, "wood", 3.6, ""), ("teaknew", "#a9845c", .7, 0, "wood", 3.6, ""), ("concrete", "#b3aca0", .9, 0, "concrete", 1.5, "DUST"), ("caststone", "#c9c0ae", .85, 0, "concrete", 2, "DUST"),
    ("marble", "#dcd9d3", .5, 0, "marble", .8, "DUST"), ("granite", "#8f8b86", .92, 0, "rock", 1.4, "DUST"), ("granitedark", "#35373a", .22, 0, "marble", 1.2, ""), ("bronze", "#5a4633", .46, .55, "bronze", 1.2, ""),
    ("globe", "#dcd7ca", .28, 0, None, 1, "NIGHT", "#ffc98a", 5.5), ("roadlens", "#d8d6cd", .3, 0, None, 1, "NIGHT", "#ffd9a8", 14.), ("bluelight", "#2f63d6", .25, 0, None, 1, "NIGHT", "#2a6cff", 9.),
    ("signnavy", "#0f2f6b", .38, 0, None, 1, "ATLAS", "#f1efe8"), ("signblack", "#121314", .4, 0, None, 1, "ATLAS", "#f1efe8"), ("signbeige", "#c9bfa6", .5, 0, None, 1, "ATLAS", "#1c1c1c"), ("signwhite", "#e9e9e6", .4, 0, None, 1, "ATLAS", "#141414"),
    ("signgreen", "#0b5a3c", .4, 0, None, 1, "ATLAS", "#eef0ec"), ("signred", "#a3171d", .4, 0, None, 1, "ATLAS", "#f1f1ee"), ("signyellow", "#e3a712", .4, 0, None, 1, "ATLAS", "#141414"), ("signblue", "#1d4a92", .4, 0, None, 1, "ATLAS", "#f1f1ee"), ("signcream", "#e4dcc4", .5, 0, None, 1, "ATLAS", "#1c2740"),
    ("bluepaint", "#1c3f94", .3, 0, "coat", 3, ""), ("navy", "#0f2f6b", .4, 0, "coat", 3, ""), ("cream", "#ddd5bf", .5, 0, "coat", 3, "DUST"), ("copper", "#8a5a3c", .35, .8, "bronze", 2, ""), ("white", "#dfdfdb", .45, 0, "coat", 3, "DUST"),
    ("tintpaint", "#ffffff", .45, 0, "coat", 3, "TINT DUST"), ("tintcloth", "#ffffff", .92, 0, "cloth", 4, "TINT CLOTH FLEX"), ("tintplastic", "#ffffff", .5, 0, "plastic", 4, "TINT"),
    ("rubber", "#1c1c1d", .88, 0, "plastic", 5, "DUST"), ("steel", "#b9bbbd", .3, .9, "coat", 4, ""), ("pole", "#6f5c4a", .9, 0, "timber", 1, ""), ("porcelain", "#6a6f73", .25, 0, None, 1, ""), ("yellow", "#d9a514", .5, 0, "coat", 3, "DUST"),
    ("soil", "#4a3626", .98, 0, "soil", 2, ""), ("leaf", "#4d6b2c", .8, 0, "cloth", 3, "FLEX"), ("petal", "#ffffff", .8, 0, None, 1, "TINT FLEX"), ("perfgrey", "#74787b", .5, .3, "perf", 5, ""), ("perfblack", "#1e2022", .5, 0, "perf", 5, ""),
    ("glass", "#28302f", .06, 0, None, 1, "GLASS COAT"), ("chainlink", "#8f9395", .5, .6, None, 1, "GLASS MESH"), ("chainblack", "#15171a", .5, .0, None, 1, "GLASS MESH"), ("net", "#e8e8e6", .9, 0, None, 1, "GLASS MESH"), ("netblack", "#1a1a1a", .9, 0, None, 1, "GLASS MESH"), ("shade", "#000000", 1., 0, None, 1, "GLASS"),
    ("lensred", "#3a0c0c", .2, 0, None, 1, "LAMP", "#ff2a14", 10.), ("lensamber", "#3b2a08", .2, 0, None, 1, "LAMP", "#ffa01a", 10.), ("lensgreen", "#0b2f26", .2, 0, None, 1, "LAMP", "#1affb0", 9.), ("redcloth", "#a01f2c", .9, 0, "cloth", 4, "CLOTH FLEX"), ("whitecloth", "#e6e5e0", .9, 0, "cloth", 4, "CLOTH FLEX"), ("bluecloth", "#1b2f63", .9, 0, "cloth", 4, "CLOTH FLEX ATLAS", "#eceae4"), ("fringe", "#b8923e", .8, 0, "cloth", 4, "CLOTH FLEX"),
    ("bonewhite", "#d8d2c4", .7, 0, "marble", 2, ""), ("foliagegreen", "#1f4a34", .5, 0, "coat", 3, "DUST"), ("skeleton", "#6d6f70", .4, .7, "bronze", 2, ""), ("aluminium", "#c5c8ca", .4, .85, "coat", 2, "DUST"), ("brick", "#8a4b3a", .9, 0, "concrete", 2, "DUST"),
    # vehicles
    ("paint", "#ffffff", .42, .0, None, 1, "TINT COAT LINES DUST"), ("trim", "#1b1c1d", .62, 0, "plastic", 3, "DUST"), ("carglass", "#0d1112", .05, 0, None, 1, "GLASS COAT LINES"), ("darkglass", "#0b0d0e", .06, 0, None, 1, "COAT"), ("gloss", "#0c0c0d", .2, 0, None, 1, "COAT"), ("chrome", "#c9cbcd", .12, 1., None, 1, ""),
    ("headlamp", "#a9b0b4", .12, .35, None, 1, "COAT LAMP", "#fff2dc", 14.), ("taillamp", "#7d0d10", .15, 0, None, 1, "COAT LAMP", "#ff1a0c", 6.), ("amber", "#c9640f", .2, 0, None, 1, "COAT"), ("tyre", "#1d1d1e", .9, 0, "plastic", 5, "DUST"), ("rim", "#a3a6a9", .3, .85, None, 1, "DUST"), ("under", "#0f0f10", .95, 0, None, 1, ""),
    ("cabin", "#2a2a2b", .85, 0, "cloth", 3, ""), ("cabintan", "#7b6a55", .8, 0, "cloth", 3, ""), ("plate", "#dfe0dc", .5, 0, None, 1, "ATLAS", "#1f3a63"), ("screen", "#141414", .4, 0, None, 1, "ATLAS LAMP", "#ffb23a", 2.5), ("gold", "#b9964a", .4, 0, None, 1, "COAT"), ("lampdark", "#1a1c1e", .12, .2, None, 1, "COAT"), ("tailbar", "#c81a1c", .15, 0, None, 1, "COAT LAMP", "#ff1a0c", 9.), ("mirror", "#c4cace", .03, 1., None, 1, ""), ("busnavy", "#132347", .35, 0, None, 1, "COAT"), ("buswhite", "#dfe1e0", .35, 0, None, 1, "COAT DUST"),
    ("paintcut", "#ffffff", .42, .0, None, 1, "TINT COAT LINES DUST CUT"), ("cabinskin", "#1d1d1e", .85, 0, None, 1, "LINES CUT"), ("disc", "#6d6f71", .45, .8, None, 1, ""), ("rimfar", "#a3a6a9", .32, .85, None, 1, "DUST MESH"), ("paintbus", "#ffffff", .42, 0, None, 1, "TINT COAT LINES DUST LIVERY"), ("paintbuscut", "#ffffff", .42, 0, None, 1, "TINT COAT LINES DUST CUT LIVERY"),
    # bicycles, disc
    ("bikepaint", "#ffffff", .36, 0, None, 1, "TINT COAT"), ("bikerubber", "#212122", .86, 0, "plastic", 5, ""), ("gum", "#8a6a47", .82, 0, "plastic", 5, ""), ("leather", "#5c3720", .50, 0, "plastic", 9, ""), ("discwhite", "#efeee8", .40, 0, None, 1, ""), ("discblue", "#23479c", .40, 0, None, 1, ""),
    # small things (still drawn with the vehicles' material when their id is above "paint")
    ("teakdark", "#847a6d", .86, 0, "wood", 3.6, ""), ("teakpale", "#b3a89a", .8, 0, "wood", 3.6, ""), ("teaknewdark", "#8f6d49", .72, 0, "wood", 3.6, ""), ("liner", "#1d1f21", .34, 0, None, 1, ""), ("castiron", "#37332f", .60, .30, "bronze", 3, ""), ("polyconcrete", "#8c8a84", .9, 0, "concrete", 3, ""), ("mulch", "#4b3322", .97, 0, "soil", 3, ""),
    ("leafbrown", "#6d4526", .85, 0, "cloth", 3, ""), ("leaforange", "#a9581d", .8, 0, "cloth", 3, ""), ("leafyellow", "#b98a2b", .8, 0, "cloth", 3, ""), ("leafred", "#842b18", .8, 0, "cloth", 3, ""), ("paper", "#e6e0d2", .8, 0, None, 1, ""), ("cardboard", "#8f6a45", .9, 0, "cloth", 3, ""), ("bookblue", "#1f3c66", .45, 0, "plastic", 3, ""), ("bookred", "#7d1f22", .45, 0, "plastic", 3, ""), ("bookgreen", "#2c5140", .45, 0, "plastic", 3, ""), ("leafheap", "#6b4220", .95, 0, "soil", 4, ""), ("chalk", "#1b1e1d", .86, 0, None, 1, "ATLAS", "#e8e4d8"),
    # works of art
    ("corten", "#6d4c3c", .88, .05, "bronze", 2, "DUST"), ("perfcorten", "#5f4336", .88, .05, "perf", 5, "DUST"), ("chrome", "#c4c7c9", .10, 1., None, 1, ""), ("artblue", "#1c3fc6", .30, 0, "coat", 3, ""), ("perfblue", "#1a3ab8", .32, 0, "perf", 6, ""),
    ("pinkmarble", "#c79c8f", .50, 0, "marble", 1.2, "DUST"), ("signpink", "#c39789", .5, 0, None, 1, "ATLAS", "#6b463c"), ("darkbronze", "#2b2725", .40, .45, "bronze", 1.5, ""), ("bronzedark", "#4a4038", .50, .50, "bronze", 5, ""), ("signback", "#a2a5a7", .58, .20, "zinc", 2, "DUST"),
    # cabin of the shuttle: INSIDE = lit by its own lamps at night
    ("cablining", "#b4b6b2", .55, 0, None, 1, "LINES CUT INSIDE"), ("busfloor", "#4a4d52", .72, 0, "concrete", 6, "INSIDE"), ("buswall", "#b4b6b2", .55, 0, None, 1, "INSIDE"), ("busceil", "#d6d6d0", .5, 0, None, 1, "INSIDE"), ("busseat", "#33363b", .50, 0, None, 1, "INSIDE"),
    ("busfabric", "#1f3573", .92, 0, "cloth", 6, "INSIDE"), ("busyellow", "#d2a01c", .36, 0, None, 1, "INSIDE"), ("bussteel", "#b9bbbd", .28, .9, "coat", 4, "INSIDE"), ("busblack", "#17181a", .55, 0, "plastic", 14, "INSIDE"), ("buslight", "#f2f1ea", .4, 0, None, 1, "NIGHT", "#fff0d6", 3.2), ("busdoor", "#b9bcbe", .38, .35, None, 1, "INSIDE"),
    ("busink", "#1a2f66", .35, 0, None, 1, ""), ("extinguisher", "#9c1518", .30, 0, None, 1, "INSIDE"),
    ("beam", "#ffffff", 1., 0, None, 1, "GLASS BEAM"),                                       # light of the headlamps on the road, only there at night
    # small things of daily life
    ("signamber", "#dc9a30", .45, 0, None, 1, "ATLAS", "#f3f0e6"), ("signpaper", "#e6e5e0", .72, 0, None, 1, "ATLAS", "#1f2f57"), ("redpaint", "#9a1e1a", .48, 0, "coat", 3, "DUST"), ("brass", "#a8874a", .36, .85, "bronze", 3, ""), ("hose", "#2c5a3c", .5, 0, "plastic", 8, ""),
    # marks on paving: the fourth number is how much of the grain of the paving shows through (1 = chalk, 0 = inlaid stone), see FRAG_THIN
    ("chalkwhite", "#e8e6de", .95, 0, None, 1., "GLASS CHALK"), ("chalkpink", "#dd8fa3", .95, 0, None, 1., "GLASS CHALK"), ("chalkblue", "#8fb6dc", .95, 0, None, 1., "GLASS CHALK"), ("chalkyellow", "#e6d06c", .95, 0, None, 1., "GLASS CHALK"),
    ("sprayblue", "#2b62b4", .7, 0, None, .5, "GLASS CHALK"), ("sprayorange", "#d9652c", .7, 0, None, .5, "GLASS CHALK"), ("spraywhite", "#dddcd6", .7, 0, None, .5, "GLASS CHALK"), ("wornblue", "#3f5266", .45, 0, None, .55, "GLASS CHALK"), ("inlay", "#37312d", .4, 0, None, 0., "GLASS CHALK"),
    # flower pots and terrace of the theology school
    ("petalorange", "#d8611c", .8, 0, None, 1, "FLEX"), ("petalyellow", "#e2b93a", .8, 0, None, 1, "FLEX"), ("petalpink", "#cc6485", .8, 0, None, 1, "FLEX"), ("petaleye", "#3a2314", .9, 0, None, 1, "FLEX"), ("grasstan", "#8a7455", .9, 0, None, 1, "FLEX"), ("wicker", "#4a2d20", .62, 0, "cloth", 2.2, ""), ("signorange", "#cb431c", .45, 0, None, 1, "ATLAS", "#f3efe4"),
    ("windscreen", "#141517", 1., 0, None, 1, "GLASS MESH"), ("rustbar", "#402b26", .82, .1, "bronze", 3, "DUST"),
    # what people bring along and what stands on tables (tools/props/lively.py); cloth in three depths of the colour of the thing, for checks and shadowed parts
    ("tintfabric", "#ffffff", .92, 0, "cloth", 7, "TINT"), ("tintmid", "#bcbcbc", .93, 0, "cloth", 7, "TINT"), ("tintdark", "#7c7c7c", .94, 0, "cloth", 7, "TINT"), ("woolcream", "#cfc6ae", .94, 0, "cloth", 7, ""), ("webbing", "#1d1e21", .80, 0, "cloth", 9, ""),
    ("foam", "#ffffff", .90, 0, "plastic", 7, "TINT"), ("pvcorange", "#dc5518", .50, 0, "plastic", 4, ""), ("ballwhite", "#e8e7e1", .42, 0, "plastic", 12, ""), ("ceramic", "#e2dfd6", .22, 0, None, 1, ""), ("drink", "#d8b24a", .10, 0, None, 1, ""),
    ("fruitred", "#96201a", .32, 0, None, 1, ""), ("fruitgreen", "#7f9437", .34, 0, None, 1, ""), ("fruitorange", "#d57a1f", .48, 0, "plastic", 14, ""), ("bread", "#b27f45", .90, 0, "concrete", 9, ""),
    # bowls round the skeleton sculpture
    ("terracotta", "#8d6551", .88, 0, "concrete", 2, "DUST"), ("petalviolet", "#4d2a80", .8, 0, None, 1, "FLEX"), ("terramoss", "#625741", .92, 0, "concrete", 2, "DUST"), ("petalviola", "#2b1b60", .8, 0, None, 1, "FLEX"), ("petalmaroon", "#340d29", .8, 0, None, 1, "FLEX"), ("leafdark", "#32482a", .7, 0, "cloth", 3, "FLEX"), ("leafmid", "#43602c", .75, 0, "cloth", 3, "FLEX"), ("leafshade", "#18220f", .95, 0, "cloth", 3, "FLEX"), ("petallilac", "#b58fc0", .8, 0, None, 1, "FLEX"), ("stainless", "#8c8e8c", .30, .95, None, 1, ""),
    # things held in the hand (tools/props/handheld.py); they are stored ten times too large, so tiles per metre count for ten centimetres here
    ("uavshell", "#565858", .60, 0, "zinc", 3, ""), ("uavdark", "#262729", .56, 0, "zinc", 3, ""), ("uavpale", "#a4a6a6", .50, 0, "zinc", 3, ""), ("softrubber", "#18191a", .92, 0, "plastic", 4.6, ""), ("carbon", "#191a1c", .30, 0, "cloth", 1.05, ""),
    ("coil", "#a9592a", .36, .85, None, 1, ""), ("anodised", "#9a9ea2", .27, .92, "coat", 1.2, ""), ("gunmetal", "#3c4044", .34, .85, "coat", 1.2, ""), ("ink", "#d6d8d5", .5, 0, None, 1, ""), ("inkdim", "#878b8d", .55, 0, None, 1, ""),
    ("propblade", "#292b2d", .40, 0, None, 1, ""), ("proptip", "#c4c7c6", .42, 0, None, 1, ""), ("uavblur", "#33363a", .6, 0, None, 0., "GLASS CHALK"), ("lensviolet", "#2a1c50", .05, 0, None, 1, "GLASS COAT"), ("lensteal", "#0e3336", .05, 0, None, 1, "GLASS COAT"), ("smoke", "#101113", .08, 0, None, 1, "GLASS COAT"),
    ("glowwhite", "#101316", .14, 0, None, 1, "TINT LAMP", "#e6f1ff", 6.), ("glowred", "#160808", .14, 0, None, 1, "TINT LAMP", "#ff2415", 6.), ("glowcyan", "#0b1518", .14, 0, None, 1, "TINT LAMP", "#58d2ff", 6.),
    ("sisalblack", "#1d1c1a", .96, 0, "concrete", 2.2, ""), ("sisal", "#cfbd95", .94, 0, "concrete", 2.2, ""), ("sisalred", "#ab2418", .93, 0, "concrete", 2.2, ""), ("sisalgreen", "#12774a", .93, 0, "concrete", 2.2, ""), ("sisalcrack", "#8b7650", .97, 0, None, 1, ""),
    ("flight", "#ffffff", .30, 0, None, 1, "TINT"), ("toy", "#ffffff", .30, 0, "zinc", 3, "TINT"), ("toywhite", "#e6e5e0", .36, 0, "zinc", 3, ""), ("bottleblue", "#2a9fc6", .12, 0, None, 1, "GLASS COAT"), ("soapwater", "#a7d9df", .06, 0, None, 1, ""),
    ("fieldorange", "#c9561b", .52, 0, "zinc", 3, ""), ("lcd", "#98a38a", .20, 0, None, 1, ""), ("cork", "#96704a", .96, 0, "concrete", 6, ""), ("foamblue", "#1c315e", .93, 0, "plastic", 6, ""), ("slate", "#262b2d", .86, 0, "coat", 2, ""),
    ("smokedroof", "#cdbb98", .5, 0, "coat", 3, "CLOTH"),
]
NAMES = [m[0] for m in _M]; ID = {n: i for i, n in enumerate(NAMES)}
ATLAS_IDS = {i for i, m in enumerate(_M) if {"ATLAS", "LINES"} & set(m[6].split())}


def lin(h):
    r = []
    for i in (1, 3, 5): c = int(h[i:i + 2], 16) / 255; r.append(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4)
    return r


def table():
    """Twelve floats per material: rgb, roughness | metalness, layer (-1 = none), tiles per metre, flags | second rgb, strength."""
    o = []
    for m in _M:
        fl = sum(F[k] for k in m[6].split()); o += [round(v, 5) for v in (*lin(m[1]), m[2], m[3], LAYERS.index(m[4]) if m[4] else -1, m[5], fl, *(lin(m[7]) if len(m) > 7 else (0, 0, 0)), m[8] if len(m) > 8 else 0)]
    return o
