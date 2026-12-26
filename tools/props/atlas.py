"""Text and pictogram atlas as a distance field (one channel). 2048 x 1024, 128 = outline, about 5 px per 0.1 of range.
Plain wording in open fonts only: no logo, shield or seal. Writes public/assets/props/signs*.ktx2 and .cache/props/atlas.json (name -> u0, v0, u1, v1 with v up)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
import ktx2
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); W, H, SS, SPREAD = 2048, 1024, 4, 5.
F = {"sans": "LibreFranklin.ttf", "serif": "SortsMillGoudy-Regular.ttf", "cond": "opensans/OpenSans[wdth,wght].ttf"}


def font(face, size, wght=600):
    f = ImageFont.truetype(os.path.join(ROOT, ".cache", "font-src", F[face]), size)
    if face == "sans": f.set_variation_by_axes([wght])
    if face == "cond": f.set_variation_by_axes([wght, 75])                            # narrow letters of traffic signs
    return f


class Cell:
    """Drawing surface in final pixels; everything is supersampled and turned into a distance field."""
    def __init__(s, w, h): s.w, s.h = w, h; s.im = Image.new("L", (w * SS, h * SS), 0); s.d = ImageDraw.Draw(s.im)

    def text(s, x, y, t, px, face="sans", wght=600, anchor="mm", track=0., maxw=None, fill=255, caps=False):
        f = font(face, int(round(px * SS)), wght); run = lambda f: sum(f.getlength(c) for c in t) + track * px * SS * (len(t) - 1) if caps is False else None
        if caps:                                                                    # small capitals: first letters of words larger
            f2 = font(face, int(round(px * SS * .78)), wght); g = []
            for c in t: g.append((c.upper(), f if c.isupper() or not c.isalpha() else f2))
        else: g = [(c, f) for c in t]
        tot = sum(ff.getlength(c) for c, ff in g) + track * px * SS * (len(g) - 1)
        if maxw and tot > maxw * SS: return s.text(x, y, t, px * maxw * SS / tot, face, wght, anchor, track, None, fill, caps)
        cx = x * SS - (tot / 2 if anchor[0] == "m" else tot if anchor[0] == "r" else 0); by = y * SS + (f.getbbox("H")[3] - f.getbbox("H")[1]) / 2
        for c, ff in g: s.d.text((cx, by), c, font=ff, fill=fill, anchor="ls"); cx += ff.getlength(c) + track * px * SS
        return px

    def rect(s, x0, y0, x1, y1, r=0, fill=255, w=0): s.d.rounded_rectangle([v * SS for v in (x0, y0, x1, y1)], r * SS, fill=None if w else fill, outline=fill if w else None, width=int(w * SS))
    def poly(s, p, fill=255): s.d.polygon([(x * SS, y * SS) for x, y in p], fill=fill)
    def line(s, p, w, fill=255): s.d.line([(x * SS, y * SS) for x, y in p], fill=fill, width=int(w * SS), joint="curve"); [s.d.ellipse([(x - w / 2) * SS, (y - w / 2) * SS, (x + w / 2) * SS, (y + w / 2) * SS], fill=fill) for x, y in p]
    def disc(s, x, y, r, fill=255): s.d.ellipse([(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS], fill=fill)
    def rot(s, a): s.im = s.im.rotate(a, expand=True); s.w, s.h = s.im.width // SS, s.im.height // SS; s.d = ImageDraw.Draw(s.im); return s

    def sdf(s):
        a = np.asarray(s.im, float) / 255; a = np.pad(a, 8 * SS, constant_values=0) if False else a; i = a > .5; d = (nd.distance_transform_edt(i) if i.any() else np.zeros(a.shape)) - (nd.distance_transform_edt(~i) if (~i).any() and i.any() else np.full(a.shape, 0. if i.all() else 99.))
        d = cv2.resize(d.astype(np.float32), (s.w, s.h), interpolation=cv2.INTER_AREA) / SS; return np.clip(np.round(128 + d / SPREAD * 127), 0, 255).astype(np.uint8)


def stop_word(c, x, y, h):
    """STOP in strokes of one width, narrow and square-shouldered like the letters of the road signs; h = height of the capitals."""
    from shapely.geometry import LineString
    t = .148 * h; w = .57 * h; a = t / 2; H = h; r = (w - t) / 2; q = np.linspace(0, np.pi / 2, 9); arc = lambda cx, cy, rx, ry, a0, a1: [(cx + rx * np.cos(k), cy + ry * np.sin(k)) for k in np.linspace(a0, a1, 14)]; P2 = np.pi / 2
    R = .27 * h - a; up, lo = H - a - R * .98, a + R * 1.02                          # S: two bowls joined by a slant
    S = arc(w / 2, up, r, R * .98, .02, np.pi) + [(a + .02 * h, up - .10 * h), (w / 2 - .10 * h, H / 2 + .035 * h), (w / 2 + .10 * h, H / 2 - .035 * h), (w - a - .02 * h, lo + .10 * h)] + arc(w / 2, lo, r, R * 1.02, 0, -np.pi + .02)
    O = arc(w / 2, H - a - r, r, r, 0, np.pi) + arc(w / 2, a + r, r, r, np.pi, 2 * np.pi); b = .27 * h - a; Pb = [(a, H - a), (w * .92 - a - b, H - a)] + arc(w * .92 - a - b, H - a - b, b, b, P2, -P2) + [(a, H - a - 2 * b)]
    L = [(w, [(S, 0)]), (w * .96, [([(0, H - a), (w * .96, H - a)], 0), ([(w * .48, 0), (w * .48, H)], 0)]), (w, [(O, 1)]), (w * .92, [([(a, 0), (a, H)], 0), (Pb, 0)])]; gap = .13 * h; tot = sum(k[0] for k in L) + 3 * gap; X = x - tot / 2
    for wd, parts in L:
        for l, closed in parts:
            g = LineString(l + l[:1] if closed else l).buffer(a, cap_style=2, join_style=1); c.poly([(X + u, y + H / 2 - v) for u, v in g.exterior.coords]); [c.poly([(X + u, y + H / 2 - v) for u, v in i.coords], 0) for i in g.interiors]
        X += wd + gap


def person(c, x, y, h):
    """Walking figure pictogram, feet at y, height h."""
    k = h / 100; P = lambda *a: [(x + u * k, y - v * k) for u, v in a]; c.disc(x + 2 * k, y - 92 * k, 7.5 * k); c.line(P((1, 78), (-2, 48)), 14 * k); c.line(P((0, 46), (13, 25), (10, 3), (18, 2)), 8 * k); c.line(P((-3, 46), (-9, 24), (-22, 5)), 8 * k); c.line(P((3, 77), (16, 62), (25, 56)), 6 * k); c.line(P((-1, 77), (-13, 64), (-14, 48)), 6 * k)


# name on the sign, address as tagged in OpenStreetMap (or read on a photo of the sign; empty when neither), OSM way it stands at
BUILD = [("Goodrich C. White Hall", "301 Dowman Drive", 41109069), ("Candler Library", "550 Asbury Circle", 43317371), ("Woodruff Library", "540 Asbury Circle", 41169862), ("Emory Student Center", "605 Asbury Circle", 761840928), ("Convocation Hall", "505 North Kilgo Circle", 41109070),
         ("Carlos Museum", "571 South Kilgo Circle", 51284602), ("Bowden Hall", "", 41380318), ("Callaway Memorial Center", "537 North Kilgo Circle", 51287336), ("Rich Memorial Building", "", 0), ("Goizueta Business School", "", 51304281), ("Schwartz Center for Performing Arts", "", 51313299),
         ("Cox Hall", "", 51305052), ("Mathematics and Science Center", "400 Dowman Drive", 41109068), ("Atwood Chemistry Center", "1515 Dickey Drive", 167837145), ("Modern Languages", "532 North Kilgo Circle", 41109064), ("William R. Cannon Chapel", "515 North Kilgo Circle", 51286211),
         ("Candler School of Theology", "1531 Dickey Drive", 167837151), ("Glenn Memorial Church", "1652 North Decatur Road", 51294626), ("Administration", "201 Dowman Drive", 41109061), ("Tarbutton Hall", "1555 Dickey Drive", 41109062), ("Woodruff P. E. Center", "", 0), ("Gambrell Hall", "", 51300212),
         ("Rollins School of Public Health", "1518 Clifton Road", 167782415), ("School of Nursing", "1520 Clifton Road", 40860286), ("School of Medicine", "", 40859912), ("Psychology and Interdisciplinary Sciences", "36 Eagle Row", 167837153), ("Alabama Hall", "", 41109065), ("McDonough Field", "", 0),
         ("Anthropology", "1557 Dickey Drive", 41109063), ("Carlos Hall", "", 288252107), ("Boisfeuillet Jones Center", "200 Dowman Drive", 41169867), ("1462 Clifton Road", "", 43318134), ("Emory University Hospital", "1364 Clifton Road", 61494982), ("Emory Clinic Building A", "1365 Clifton Road", 51302619),
         ("Rollins Research Center", "1510 Clifton Road", 42562695), ("Harris Hall", "", 41169863), ("Emerson Hall", "1521 Dickey Drive", 51295534), ("Eagle Hall", "646 Means Drive", 51310984), ("Turman Hall", "640 Means Drive", 216261215), ("Few Hall", "4 Eagle Row", 167837141), ("Evans Hall", "4 Eagle Row", 167837152),
         ("Raoul Hall", "2 Eagle Row", 286360476), ("The Depot", "1 Eagle Row", 51303656), ("Hamilton Holmes Hall", "623 Pierce Promenade", 51301581), ("Health Sciences Research Building", "", 167773028), ("Whitehead Biomedical Research Building", "", 43318133), ("Oxford Road Building", "1390 Oxford Road", 0)]
STREETS = ["Clifton Rd", "N Decatur Rd", "Oxford Rd", "Dowman Dr", "Asbury Cir", "Dickey Dr", "Eagle Row", "Pierce Dr", "Kilgo Cir", "Fishburne Dr", "Gambrell Dr", "Houston Mill Rd", "Haygood Dr", "Ridgewood Dr", "Emory Dr", "Peavine Creek Dr", "S Kilgo Cir", "Woodruff Cir", "Michael St", "Lowergate Dr", "Uppergate Dr", "Means Dr", "Burlington Rd"]


def cells():
    C = {}
    for i, (n, a, _) in enumerate(BUILD):
        c = Cell(256, 80); lines = [n]; dy = 0 if a else 10
        if len(n) > 21: w = n.split(" "); k = min(range(1, len(w)), key=lambda k: abs(len(" ".join(w[:k])) - len(" ".join(w[k:])))); lines = [" ".join(w[:k]), " ".join(w[k:])]
        if len(lines) == 1: c.text(128, 31 + dy, n, 34, "serif", maxw=236, track=.03, caps=True); c.text(128, 62, a, 13.5, "sans", 450)
        else: c.text(128, 19 + dy, lines[0], 27, "serif", maxw=236, track=.03, caps=True); c.text(128, 43 + dy, lines[1], 27, "serif", maxw=236, track=.03, caps=True); c.text(128, 68, a, 12.5, "sans", 450)
        C[f"b{i}"] = c
    for i, n in enumerate(STREETS): c = Cell(192, 40); c.text(96, 20, n, 25, "sans", 600, maxw=176); C[f"st{i}"] = c
    c = Cell(48, 320); t = Cell(320, 48); t.text(160, 24, "EMORY POLICE", 36, "sans", 700, track=.04); C["police"] = t.rot(90)
    c = Cell(48, 224); t = Cell(224, 48); t.text(112, 24, "EMERGENCY", 30, "sans", 700, track=.05); C["emergency"] = t.rot(90)
    c = Cell(160, 160); a = np.radians(np.arange(8) * 45 + 22.5); R = 78
    for r, f in ((R, 255), (R - 5, 0)): c.poly([(80 + r / np.cos(np.pi / 8) * np.cos(x), 80 + r / np.cos(np.pi / 8) * np.sin(x)) for x in a], f)
    stop_word(c, 80, 80, 51); C["stop"] = c
    c = Cell(160, 160); c.poly([(80, 2), (158, 80), (80, 158), (2, 80)]); c.poly([(80, 8), (152, 80), (80, 152), (8, 80)], 0); person(c, 80, 122, 82); C["ped"] = c
    c = Cell(96, 48); c.rect(0, 0, 96, 48); c.rect(3, 3, 93, 45, 2, 0); c.line([(78, 24), (30, 24)], 7); c.poly([(12, 24), (36, 8), (36, 40)]); C["arrow"] = c
    c = Cell(96, 120); c.rect(3, 3, 93, 117, 6, 255, 2.5); c.text(48, 22, "SPEED", 18, "sans", 700); c.text(48, 42, "LIMIT", 18, "sans", 700); c.text(48, 82, "25", 56, "sans", 700); C["speed25"] = c
    c = Cell(96, 120); c.rect(3, 3, 93, 117, 6, 255, 2.5); c.text(48, 22, "SPEED", 18, "sans", 700); c.text(48, 42, "LIMIT", 18, "sans", 700); c.text(48, 82, "35", 56, "sans", 700); C["speed35"] = c
    c = Cell(96, 120); c.text(48, 40, "P", 66, "sans", 700); c.text(48, 84, "PERMIT", 20, "cond", 750); c.text(48, 104, "PARKING", 20, "cond", 750); C["permit"] = c
    c = Cell(96, 96); c.text(48, 49, "P", 82, "sans", 750); C["P"] = c
    c = Cell(96, 120); c.rect(3, 3, 93, 117, 6, 255, 2.5); c.text(48, 25, "NO", 30, "cond", 800); c.text(48, 53, "PARKING", 23, "cond", 800, maxw=76); c.text(48, 76, "ANY", 23, "cond", 800); c.text(48, 98, "TIME", 23, "cond", 800); C["nopark"] = c
    c = Cell(64, 384); t = Cell(384, 64); t.text(192, 32, "Campus Shuttle", 40, "sans", 500); C["shuttlev"] = t.rot(90)
    c = Cell(128, 192); c.text(64, 22, "SHUTTLE STOP", 14, "sans", 700, track=.04); c.rect(38, 42, 90, 88, 7); c.rect(43, 48, 85, 66, 2, 0); c.disc(49, 80, 3.6, 0); c.disc(79, 80, 3.6, 0); c.rect(44, 88, 54, 94, 2); c.rect(74, 88, 84, 94, 2)
    for i, w in enumerate((92, 80, 88, 66)): c.rect(16, 112 + i * 17, 16 + w, 118 + i * 17, 2)
    C["busstop"] = c
    c = Cell(256, 40); c.text(128, 20, "A  CLIFTON", 28, "sans", 650, track=.06); C["dest"] = c
    c = Cell(320, 40); c.text(160, 20, "CAMPUS SHUTTLE", 28, "sans", 650, track=.08); C["led"] = c
    c = Cell(96, 40); c.text(48, 20, "EXIT", 28, "sans", 700, track=.08); C["exit"] = c
    c = Cell(320, 32); c.text(160, 16, "PLEASE HOLD ON WHILE THE BUS IS MOVING", 13.5, "sans", 650, track=.04, maxw=304); C["hold"] = c
    c = Cell(64, 64); c.disc(29, 9, 5.5); c.line([(29, 18), (31, 36), (45, 36), (52, 52)], 5.5); c.line([(30, 25), (43, 26)], 4.5); [c.line([(28 + 17 * np.cos(t), 43 + 17 * np.sin(t)), (28 + 17 * np.cos(t + .22), 43 + 17 * np.sin(t + .22))], 4) for t in np.arange(.35, 3.9, .2)]; C["wheelchair"] = c
    c = Cell(192, 256); c.text(96, 24, "CAMPUS", 24, "serif", track=.06); c.line([(20, 44), (172, 44)], 1.6)
    for i, (t, a) in enumerate((("Library", 0), ("Quadrangle", 0), ("Museum", 1), ("Student Center", 1), ("Shuttle", 2), ("Visitor Parking", 2))):
        y = 70 + i * 31; c.text(50, y, t, 19, "sans", 500, anchor="lm"); dx, dy = ((0, -1), (1, 0), (-1, 0))[a]; c.line([(27 - dx * 9, y - dy * 9), (27 + dx * 6, y + dy * 6)], 3.4); c.poly([(27 + dx * 12, y + dy * 12), (27 + dx * 2 - dy * 8, y + dy * 2 - dx * 8), (27 + dx * 2 + dy * 8, y + dy * 2 + dx * 8)])
    C["way"] = c
    c = Cell(256, 256); r = np.random.default_rng(4)                                 # generic plan graphic: lawns, buildings, a "you are here" dot
    c.text(128, 20, "CAMPUS MAP", 22, "sans", 650, track=.05); c.rect(10, 38, 246, 246, 3, 255, 2)
    for _ in range(30): x, y, w, h = r.integers(20, 210), r.integers(48, 214), r.integers(9, 30), r.integers(9, 24); c.rect(x, y, x + w, y + h, 1)
    c.line([(12, 200), (90, 170), (150, 180), (244, 120)], 3); c.line([(120, 40), (130, 110), (96, 244)], 3); C["map"] = c
    for i in range(3):
        c = Cell(112, 40); s = "".join(r.choice(list("ABCDEFGHJKLMNPRSTUVWXY"), 3)) + " " + "".join(map(str, r.integers(0, 10, 4))); c.text(56, 21, s, 27, "sans", 600, maxw=104); C[f"plate{i}"] = c
    c = Cell(128, 256); c.text(64, 128, "WELCOME", 30, "sans", 500); t = Cell(256, 128); t.text(128, 64, "Welcome", 58, "serif"); C["banner0"] = t.rot(90)
    c = Cell(128, 256); c.line([(-4, 180), (40, 150), (90, 168), (132, 130)], 5); c.line([(-4, 200), (40, 170), (90, 188), (132, 150)], 5); c.line([(-4, 220), (40, 190), (90, 208), (132, 170)], 5); C["banner1"] = c
    c = Cell(192, 104); q = 104 / 9.5                                                # star field of the flag
    for i in range(9):
        for j in range(11):
            if (i + j) % 2 == 0:
                x, y = 192 * (j + 1) / 12, 104 * (i + 1) / 10; c.poly([(x + (4.6 if k % 2 == 0 else 1.8) * np.sin(k * np.pi / 5), y - (4.6 if k % 2 == 0 else 1.8) * np.cos(k * np.pi / 5)) for k in range(10)])
    C["stars"] = c
    c = Cell(96, 96); c.rect(4, 4, 92, 92, 5, 255, 3); c.text(48, 31, "VISITOR", 21, "cond", 750); c.text(48, 54, "PARKING", 21, "cond", 750, maxw=74); c.line([(24, 76), (66, 76)], 4); c.poly([(78, 76), (62, 67), (62, 85)]); C["visitor"] = c
    c = Cell(96, 64); c.text(48, 20, "TICKET", 18, "sans", 700); c.rect(20, 38, 76, 46, 2); C["ticket"] = c
    c = Cell(128, 64); c.text(64, 32, "26", 40, "sans", 650); C["busno"] = c
    c = Cell(64, 64); person(c, 32, 56, 48); C["walk"] = c
    c = Cell(64, 64)
    for a, l in ((-70, 24), (-90, 28), (-110, 26), (-128, 22)): x = np.radians(a); c.line([(34, 42), (34 + l * np.cos(x), 42 + l * np.sin(x))], 6)
    c.disc(33, 46, 11); c.line([(38, 50), (50, 38)], 6); C["hand"] = c
    c = Cell(128, 192); c.text(64, 34, "OPEN", 40, "serif", track=.06); c.line([(24, 62), (104, 62)], 1.8); c.text(64, 88, "Welcome in", 19, "serif"); c.line([(34, 130), (88, 130)], 5); c.poly([(108, 130), (84, 116), (84, 144)]); C["open"] = c
    c = Cell(128, 192); c.text(64, 30, "Coffee", 38, "serif"); c.text(64, 62, "& TEA", 17, "sans", 600, track=.12); c.poly([(36, 100), (88, 100), (80, 148), (44, 148)]); c.line([(88, 108), (100, 110), (101, 124), (85, 130)], 5); c.line([(28, 158), (96, 158)], 4)
    for x in (50, 63, 76): c.line([(x, 94), (x - 3, 88), (x + 3, 82), (x, 76)], 2.6)
    C["coffee"] = c
    c = Cell(160, 40); c.text(80, 20, "BIKE REPAIR", 23, "sans", 700, track=.05, maxw=150); C["repairtxt"] = c
    c = Cell(128, 48); c.text(64, 24, "MAIL", 38, "sans", 700, track=.10); C["mail"] = c
    c = Cell(96, 32); c.text(48, 16, "ELECTRIC", 17, "sans", 700, track=.06); C["electric"] = c
    c = Cell(48, 48); c.poly([(24, 3), (46, 43), (2, 43)]); c.poly([(24, 9), (41, 40), (7, 40)], 0); c.poly([(27, 16), (18, 29), (23.5, 29), (20, 38), (30, 25), (25, 25)]); C["hazard"] = c
    c = Cell(96, 64)
    for i, w in enumerate((70, 84, 60, 78)): c.rect(6, 6 + i * 15, 6 + w, 12 + i * 15, 1)
    C["lines"] = c
    for k, t in dict(hstudy="STUDY GROUP", hroom="ROOM TO SHARE", hchess="CHESS CLUB", hlost="LOST: KEYS", hmic="OPEN MIC", hbike="BIKE FOR SALE", hvol="VOLUNTEER", hlang="LANGUAGE TABLE").items(): c = Cell(104, 30); c.text(52, 15, t, 22, "cond", 800, maxw=94); C[k] = c       # headings of the sheets on the kiosks
    c = Cell(96, 32); c.text(48, 16, "NEWS", 28, "sans", 800, track=.04, maxw=86); C["news"] = c; c = Cell(64, 32); c.text(32, 16, "FDC", 27, "sans", 700, track=.04, maxw=56); C["fdc"] = c
    c = Cell(172, 30); c.text(86, 15, "FARMERS MARKET", 21, "sans", 800, maxw=160); C["market"] = c; c = Cell(172, 30); c.text(86, 9, "Tuesdays", 13, "sans", 600); c.text(86, 22, "McDonough Plaza", 13, "sans", 600); C["plaza"] = c
    c = Cell(230, 34); c.text(115, 17, "WELCOME", 44, "serif", track=.05, maxw=220); C["welcome"] = c; c = Cell(204, 34); c.text(102, 17, "CAMPUS", 44, "serif", track=.05, maxw=194); C["campus"] = c
    c = Cell(120, 30); c.text(60, 15, "JOIN US", 29, "serif", track=.05, maxw=112); C["joinus"] = c; c = Cell(190, 30); c.text(95, 15, "COFFEE \u00b7 TEA", 29, "serif", track=.05, maxw=182); C["coffeetea"] = c
    c = Cell(16, 16); C["blank"] = c; c = Cell(16, 16); c.rect(-9, -9, 30, 30); C["full"] = c
    return C


def build():
    C = cells(); A = np.zeros((H, W), np.uint8); g = 4; sky = np.zeros(W, int); R = {}
    for k, c in sorted(C.items(), key=lambda t: (-t[1].h, -t[1].w)):                 # lowest place on the skyline that is wide enough
        w = c.w + g; top = np.array([sky[i:i + w].max() for i in range(0, W - w + 1, 4)]); i = int(np.argmin(top)); x0, y0 = i * 4, int(top[i]); assert y0 + c.h + g <= H, "atlas full"; sky[x0:x0 + w] = y0 + c.h + g; x, y = x0 + g // 2, y0 + g // 2
        A[y0:y0 + c.h + g, x0:x0 + w] = np.pad(c.sdf(), g // 2, mode="edge"); R[k] = [round(x / W, 6), round(1 - (y + c.h) / H, 6), round((x + c.w) / W, 6), round(1 - y / H, 6)]
    p = os.path.join(ROOT, ".cache", "props", "tex", "signs.png"); os.makedirs(os.path.dirname(p), exist_ok=True); cv2.imwrite(p, cv2.merge([A, A, A])); json.dump(dict(rects=R, build=BUILD, streets=STREETS), open(os.path.join(ROOT, ".cache", "props", "atlas.json"), "w"), indent=0); print("atlas used to row", sky.max(), "of", H, len(R), "cells")
    ktx2.again(["signs"])


if __name__ == "__main__": build()
