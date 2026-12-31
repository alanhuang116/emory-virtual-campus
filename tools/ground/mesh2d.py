"""Cut the finished layout into one gap-free planar mesh: every tile is a set of faces with a material, paving coordinates and kerb upstand.

All outlines (paving, kerbs, gutters, paving-pattern borders, tile borders) are noded together on a 1/256 m grid and polygonised, so neighbours
always share their edges exactly.  The browser cuts the triangles along the 1 m height grid (src/world/terrain/clip.ts) and adds the heights.

  python mesh2d.py          all blocks in parallel -> .cache/ground/tiles.pkl
  python mesh2d.py 2 1      one block of 9 x 9 tiles, for testing
"""
import os, pickle, sys, time
import numpy as np, shapely
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union
from shapely.strtree import STRtree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gcommon import *
import edits
GRID = 1 / 256; BAND = .25; GUTTER = .45; KTOP = .15; FALL = 1.0; PERIOD = 13.0048  # 64 pavers of 203.2 mm
TILE = 32; BLOCK = 320; MARGIN = 6.0  # blocks hold whole 64 m tiles
# material codes of the renderer (src/world/terrain/materials.ts keeps the same order)
RM = ["base", "concrete", "brickRun", "brickHerr", "street", "lot", "bed", "gravel", "stone", "track", "court", "clay", "sand", "pond", "kerb", "paver"]
R_ = {n: i for i, n in enumerate(RM)}


def less(a, b):
    """a without b; outlines that touch each other within rounding are first drawn on a fine grid."""
    try: return a.difference(b)
    except shapely.errors.GEOSException: return shapely.difference(a.buffer(0), b.buffer(0), grid_size=GRID / 4)


def snapped(g, amin=.02):
    """On the grid of the mesh, small pieces left out."""
    h = unary_union(parts(shapely.set_precision(g, GRID), amin))
    if abs(h.area - g.area) > 1 + 2e-3 * g.length: print(f"  the grid took {g.area - h.area:.1f} m2 of {g.area:.0f}", flush=True)
    return h


def frame_at(line, L, p):
    """u along, v across (left positive) of points relative to a polyline with cumulated length L; ends continue straight."""
    a, b = line[:-1], line[1:]; d = b - a; l2 = np.maximum((d * d).sum(1), 1e-12); q = p[:, None] - a[None]; t = (q * d[None]).sum(2) / l2; tc = np.clip(t, 0, 1); e = q - tc[..., None] * d[None]; k = (e ** 2).sum(2).argmin(1); i = np.arange(len(p)); n = len(a)
    tt = np.where((k == 0) & (t[i, k] < 0), t[i, k], np.where((k == n - 1) & (t[i, k] > 1), t[i, k], tc[i, k])); ln = np.sqrt(l2[k]); u = L[k] + tt * ln; r = p - (a[k] + tt[:, None] * d[k]); c = d[k, 0] * r[:, 1] - d[k, 1] * r[:, 0]; return u, np.sign(c) * np.linalg.norm(r, axis=1)


def prep():
    """Light global part: streets from the kerb rings, paving chains, and one direction per plaza."""
    from scipy import ndimage as ndi
    from ribbon import ribbon
    t0 = time.time(); F = pickle.load(open(os.path.join(WORK, "final.pkl"), "rb")); K = pickle.load(open(os.path.join(WORK, "kerbs.pkl"), "rb")); W = pickle.load(open(os.path.join(WORK, "ways_smooth.pkl"), "rb")); P = F["patch"]; polys = []
    for r in K:
        if r["ext"]: polys.append([r["xy"], []])
        else: polys[-1][1].append(r["xy"])
    R = [Polygon(e, h).buffer(0) for e, h in polys]; seg, hs, on = [], [], []
    for r in K: p, h, o = r["xy"], r["h"], r["on"]; j = np.roll(np.arange(len(p)), -1); seg.append(np.stack([p, p[j]], 1)); hs.append(np.c_[h, h[j]]); on.append(o | o[j])
    ch = sorted(F["chains"], key=lambda c: -np.median(c[1])); rib = [ribbon(l, w + .6, .3) for l, w, _ in ch]; weave = F.get("weave", []); pav = fill_poly([P["concrete"], P["brick"]], .5) > 0; pav &= ~(fill_poly([g for _, g in weave], .5) > 0) if weave else True; lab, n = ndi.label(ndi.binary_opening(pav & ~(fill_poly(rib, .5) > 0), iterations=1)); lab = np.where(ndi.distance_transform_edt(lab == 0) < 5, lab.ravel()[(lambda i: i[0] * 2880 + i[1])(ndi.distance_transform_edt(lab == 0, return_distances=False, return_indices=True))], 0)
    c = [np.stack([np.asarray(q.coords)[:-1, :2], np.asarray(q.coords)[1:, :2]], 1) for m in ("concrete", "brick") for g in parts(P[m]) for q in [g.exterior, *g.interiors]]; c = np.concatenate(c); d = c[:, 1] - c[:, 0]; l = np.linalg.norm(d, axis=1); m = c.mean(1); k = lab[np.clip(((Y1 - m[:, 1]) * 2).astype(int), 0, 2879), np.clip(((m[:, 0] - X0) * 2).astype(int), 0, 2879)]; z = l ** 1.5 * np.exp(4j * np.arctan2(d[:, 1], d[:, 0])); ang = np.angle(np.bincount(k, z.real, n + 1) + 1j * np.bincount(k, z.imag, n + 1)) / 4
    pub = [ribbon(r["line"], r["wid"] + 1) for r in W if r["road"] and not r["hidden"] and r["tags"]["highway"] in ("secondary", "tertiary", "residential", "unclassified")]; f = os.path.join(WORK, "stairs.pkl"); stairs = pickle.load(open(f, "rb"))["footprints"] if os.path.exists(f) else []
    import osm; zone = unary_union([p for i, t, p in osm.polygons(osm.load(), lambda t: t.get("amenity") in ("university", "hospital")) if p.intersects(box(*CORE))]).intersection(box(*CORE)).buffer(30)
    def main_way(g): c = np.concatenate([np.stack([np.asarray(q.coords)[:-1, :2], np.asarray(q.coords)[1:, :2]], 1) for h in parts(g) for q in [h.exterior]]); d = c[:, 1] - c[:, 0]; return float(np.angle((np.linalg.norm(d, axis=1) ** 1.5 * np.exp(4j * np.arctan2(d[:, 1], d[:, 0]))).sum()) / 4)
    flags = [(k, main_way(g), g) for k, g in F.get("flags", [])]; squares = [(main_way(g), g) for g in F.get("squares", [])]; ring = []
    for x, y, r, w in F.get("ring", []):  # bricks set on end round a point: two half circles, each as long as a whole number of bricks, so that no walk ends in itself
        n1 = round(np.pi * r / .1016); r = n1 * .1016 / (36 * np.sin(np.pi / 36))
        for b in (0, np.pi): a = b + np.linspace(0, np.pi, 19); l, d = np.c_[x + r * np.cos(a), y + r * np.sin(a)], np.c_[np.cos(a), np.sin(a)] * w / 2; ch.append((l, np.full(19, w), {})); ring.append((len(ch) - 1, Polygon(np.r_[l + d, (l - d)[::-1]]), [LineString([p - q, p + q]) for p, q in zip(l, d)]))
    pickle.dump(dict(inlay=parts(F.get("inlay", Polygon())), flags=flags, squares=squares, weave=weave, ring=ring, patch={m: parts(g) for m, g in P.items() if not g.is_empty}, R=[q for r in R for q in parts(r)], seg=np.concatenate(seg), hs=np.concatenate(hs), on=np.concatenate(on), chains=[(l, w, np.r_[0, np.cumsum(np.linalg.norm(np.diff(l, axis=0), axis=1))]) for l, w, _ in ch], rib=rib, pub=pub, build=parts(F["buildings"].buffer(-.12, join_style="mitre")), house=parts(F["buildings"]), floors=parts(F["floors"]), open=parts(F["open"]), bark=parts(F["bark"]), strip=parts(F["strip"]), stairs=stairs, rings=F["rings"], zone=zone, plaza=lab.astype(np.int32), ang=ang), open(os.path.join(WORK, "prep.pkl"), "wb")); print("prep", len(ch), "chains", n, "plazas", round(time.time() - t0, 1), "s")


def lines_of(gs, n=24):
    o = []
    for g in gs:
        if g is None or g.is_empty: continue
        q = shapely.get_parts(shapely.get_parts(g) if g.geom_type == "GeometryCollection" else g)  # a difference may come as a collection: its polygons count too (whole tiles of lawn became paving on 22 December)
        for l in shapely.get_parts(np.where(np.isin(shapely.get_type_id(q), (3, 6)), shapely.boundary(q), q)):
            if l.geom_type != "LineString": continue
            c = shapely.get_coordinates(l)
            for i in range(0, len(c) - 1, n): o.append(LineString(c[i:i + n + 1]))
    return o


class Layer:
    """Polygons with an id each; tells which one holds a point."""
    def __init__(s, gs): s.p = [q for g in gs for q in parts(g)]; s.id = np.array([i for i, g in enumerate(gs) for _ in parts(g)], int); s.t = STRtree(s.p)
    def at(s, pts):
        r = np.full(len(pts), -1)
        if len(s.p): a, b = s.t.query(pts, predicate="intersects"); r[a[::-1]] = s.id[b[::-1]]
        return r


def block(arg):
    bx, by = arg; G_ = pickle.load(open(os.path.join(WORK, "prep.pkl"), "rb")); x0, y0 = X0 + bx * BLOCK, Y0 + by * BLOCK; B = box(x0, y0, x0 + BLOCK, y0 + BLOCK); Bm = B.buffer(MARGIN if bx < 4 and by < 4 else 40, join_style="mitre"); t0 = time.time()
    def cut(gs):
        a = np.array(gs, object)
        if not len(a): return Polygon()
        a = a[shapely.intersects(a, Bm)]; return unary_union(parts(unary_union(shapely.intersection(a, Bm)))) if len(a) else Polygon()
    snap = snapped; R = snap(cut(G_["R"])); P = {m: cut(g) for m, g in G_["patch"].items()}; E = Polygon()
    # ---- patches outside the streets reach the street edge exactly; paved crossings inside them stay their own patch
    I = cut(G_["inlay"]); wide = lambda g, d, least: parts(g.buffer(-d, join_style="mitre").buffer(d, join_style="mitre"), least)  # what was measured by hand keeps its bands of a foot, anything else in a street has to be .8 m wide
    IR = shapely.set_precision(I.intersection(R), 0); hardR = {m: snap(unary_union([*wide(P.get(m, E).intersection(R), .4, 3), *wide(P.get(m, E).intersection(IR), .06, .3)]).intersection(R)) for m in ("concrete", "brick")}; hardR["concrete"] = snap(hardR["concrete"].difference(hardR["brick"])); out = {}; taken = R
    for m in ("water", "track", "court", "kerb", "brick", "concrete", "stone", "gravel", "clay", "sand", "bed"):
        g = P.get(m, E).difference(R)
        if g.is_empty: continue
        if m in ("concrete", "brick", "bed"): g = unary_union([g, R]).buffer(.1, quad_segs=2).buffer(-.1, quad_segs=2).difference(R)
        g = snap(g.difference(taken)); k = g.buffer(-.04).buffer(.045, join_style="mitre").intersection(g)
        lost = [p for p in parts(g, .5) if not k.intersects(p.representative_point()) and shapely.set_precision(p, 0).buffer(-.04).area > .5 * p.area]  # on the grid GEOS makes nothing out of many an exact rectangle (the sand pits of the running track became lawn)
        if lost: print(f"  {m}: {len(lost)} rectangles kept, {sum(p.area for p in lost):.0f} m2 at {[tuple(round(v) for v in p.centroid.coords[0]) for p in lost[:9]]}", flush=True); k = unary_union([k, *lost])
        g = snap(k, .05); out[m] = g; taken = taken.union(g)
    pads = unary_union(list(hardR.values())); inR = R.difference(pads); street = unary_union(parts(inR.intersection(cut(G_["pub"]).buffer(3).buffer(-3)), 8)); lot = inR.difference(street)
    # ---- kerb strips
    seg, hs, on = G_["seg"], G_["hs"], G_["on"]; near = ((seg.max(1) > [x0 - 9, y0 - 9]) & (seg.min(1) < [x0 + BLOCK + 9, y0 + BLOCK + 9])).all(1); seg, hs, on = seg[near], hs[near], on[near]; ln = shapely.linestrings(seg); up = hs.max(1) > 0
    strip = lambda m, w, q: unary_union(shapely.buffer(shapely.line_merge(shapely.union_all(ln[m])), w, cap_style="flat", join_style="round", quad_segs=q)) if m.any() else E
    G = snap(strip(on, GUTTER, 3).intersection(R).difference(pads), .05); T = snap(strip(on, KTOP, 2).difference(R)); D = snap(strip(up, FALL, 3).difference(R)); ktree = STRtree(ln[up])
    # ---- paving direction: the widest walk first, plazas by their own outline
    ch, rib = G_["chains"], G_["rib"]; near = [i for i, r in enumerate(rib) if r.intersects(Bm)]; brick = out.get("brick", E); ring = [(i, g.intersection(brick), c) for i, g, c in G_["ring"] if g.intersects(Bm)]; no = unary_union([g for _, g, _ in ring]); weave = [(a, q) for a, g in G_["weave"] if g.intersects(Bm) for q in parts(snap(g.intersection(brick).difference(no)), .02)]; even = [(a, q) for a, g in G_["squares"] if g.intersects(Bm) for q in parts(snap(g.intersection(out.get("concrete", E))), .02)]; woven = unary_union([no, *[q for _, q in weave], *[q for _, q in even]]); pav = unary_union([out.get("concrete", E), brick]).difference(woven); tr = STRtree([rib[i] for i in near]); own = {}; done = []
    for k, i in enumerate(near):
        g = rib[i].intersection(pav); hi = [rib[near[j]] for j in tr.query(rib[i]) if j < k]
        if not g.is_empty: own[i] = parts(g.difference(unary_union(hi)) if hi else g, .02)
    rest = parts(pav.difference(unary_union([q for v in own.values() for q in v]).buffer(.01)), .02); ctree = STRtree([LineString(ch[i][0]) for i in near]); plaza = []
    for p in rest:
        if near and (p.area < 14 or p.buffer(-.7).is_empty): own.setdefault(near[int(ctree.nearest(p))], []).append(p)
        else: plaza.append(p)
    plaza += parts(pads, 1); frames = [(i, unary_union(v)) for i, v in own.items() if v]; lab, ang = G_["plaza"], G_["ang"]
    def pang(p): c = p.representative_point(); return float(ang[lab[int(np.clip((Y1 - c.y) * 2, 0, 2879)), int(np.clip((c.x - X0) * 2, 0, 2879))]])
    pa = [pang(p) for p in plaza]; flags = [(k, a, q) for k, a, g in G_["flags"] if g.intersects(Bm) for q in parts(g.intersection(out.get("stone", E)), .02)]; plaza += [q for _, _, q in flags]; pa += [a for _, a, _ in flags]; lay = [0] * (len(frames) + len(plaza)) + [1] * (len(even) + len(weave)) + [2] * len(ring); plaza += [q for _, q in even + weave]; pa += [a for a, _ in even + weave]; frames += [(-1 - j, p) for j, p in enumerate(plaza)] + [(i, g) for i, g, _ in ring]; lay = np.array(lay + [0]); cross = []
    for i in near:
        l, w, _ = ch[i]; d = np.diff(l, axis=0); a = np.unwrap(np.arctan2(d[:, 1], d[:, 0])); last = a[0]
        for k in range(1, len(a)):
            if abs(a[k] - last) > .06: last = a[k]; t = l[k + 1] - l[k - 1]; t = t / np.linalg.norm(t); n = np.array([-t[1], t[0]]) * (w[k] / 2 + .35); cross.append(LineString([l[k] - n, l[k] + n]))
    cross = [c for c in shapely.get_parts(shapely.intersection(np.array(cross), pav)) if c.geom_type == "LineString" and c.length > .3] if cross else []; cross += [c for *_, q in ring for c in q]
    ra = np.array(G_["rings"], object); ra = ra[shapely.intersects(ra, Bm)] if len(ra) else ra; ra = np.array([shapely.set_precision(p, GRID) for p in ra], object); spokes = [LineString([c[a], c[a + 6]]) for p in ra for c in [shapely.get_coordinates(p)] for a in (0, 3)]; zone = G_["zone"]
    house = cut(G_["house"]); U = unary_union([*[g for m, g in out.items() if m != "water"], R, house]).buffer(.01, join_style="mitre").buffer(-.01, join_style="mitre"); edge = U.boundary.difference(D.buffer(.05)); nearE = edge.buffer(BAND + .01, quad_segs=2); inner = U.buffer(-BAND, join_style="mitre"); band = less(nearE.intersection(U), inner)
    soil = out.get("bed", E); firm = unary_union([*[g for m, g in out.items() if m not in ("water", "bed")], R]); lip = soil.boundary.difference(unary_union([house.buffer(.06), edge.buffer(.02)])); nearB = lip.buffer(BAND + .01, quad_segs=2); bandB = nearB.intersection(firm)  # beds against paving and kerbs: an edge for both sides
    rims = [shapely.boundary(soil.buffer(-BAND, join_style="mitre")).intersection(unary_union([nearB, nearE])), shapely.boundary(firm.buffer(-BAND, join_style="mitre")).intersection(nearB)]; etree = STRtree(lines_of([edge, soil.boundary, *ra], 1)); drop = unary_union([cut(G_["floors"]), cut(G_["open"]), Bm.difference(box(*CORE))]); inside = cut(G_["build"]); front = house.difference(inside).intersection(unary_union([*[g for m, g in out.items() if m not in ("water", "bed")], R]).buffer(.13, join_style="mitre")); inside = unary_union(parts(shapely.set_precision(unary_union([inside, *parts(front, .004)]), GRID).difference(unary_union([drop, cut(edits.PLANTED)])))); stairs = cut(G_["stairs"])  # floors of building models replace the ground; under the rest of a building it goes on as plain paving
    mats = [(R_["pond"], "water"), (R_["track"], "track"), (R_["court"], "court"), (R_["kerb"], "kerb"), (R_["brickRun"], "brick"), (R_["concrete"], "concrete"), (R_["stone"], "stone"), (R_["gravel"], "gravel"), (R_["clay"], "clay"), (R_["sand"], "sand"), (R_["bed"], "bed")]
    LM = Layer([street, lot, hardR["concrete"], hardR["brick"], *[out.get(n, E) for _, n in mats], unary_union(list(ra)) if len(ra) else E]); code = np.array([R_["street"], R_["lot"], R_["concrete"], R_["brickHerr"], *[c for c, _ in mats], R_["bed"], 0]); LK = Layer([T, G]); LB = Layer([band]); LBB = Layer([bandB]); LS = Layer([cut(G_["strip"])]); LD = Layer([D]); LX = Layer([drop, stairs]); LI = Layer([inside]); LH = Layer([house]); LA = Layer([cut(G_["bark"])]); LF = Layer([g for _, g in frames]); LV = Layer([q for _, _, q in flags]); vid = np.array([k for k, _, _ in flags] + [0]); fid = [i for i, _ in frames]
    L0 = lines_of([*out.values(), R, G, T, D, *hardR.values(), street, shapely.boundary(inner).intersection(nearE), *rims, drop, inside, stairs, *[g for _, g in frames], *cross, *ra, *spokes]); Ls = lines_of([*[shapely.simplify(g, .05) for g in [*out.values(), *hardR.values()]], R, G, T, D, street, drop, inside, stairs, woven]); L1 = lines_of([*[shapely.simplify(g, .07) for g in [*out.values(), *hardR.values(), *[g for g in ra if g.area > 1.8]]], R, T, drop, inside, stairs, shapely.simplify(woven, .07)]); tiles = {}
    for lod, LL, size in ((0, L0, TILE), (1, L1, TILE * 2)):
        A = np.array(LL, object); tree = STRtree(A); As = np.array(Ls, object); trees = STRtree(As)
        for ix in range(int(x0 - X0) // size, -(-int(x0 - X0 + BLOCK) // size)):
            for iy in range(int(y0 - Y0) // size, -(-int(y0 - Y0 + BLOCK) // size)):
                tx, ty = X0 + ix * size, Y0 + iy * size; tb = box(tx, ty, tx + size, ty + size)
                if not (x0 <= tx < x0 + BLOCK and y0 <= ty < y0 + BLOCK): continue
                if tx >= X1 or ty >= Y1: continue
                full = lod == 0 and zone.intersects(tb); src, st = (A, tree) if full or lod else (As, trees); q = st.query(tb); c = shapely.clip_by_rect(src[q], tx, ty, tx + size, ty + size); c = c[~shapely.is_empty(c)]; net = shapely.union_all(np.r_[c, [tb.exterior]] if len(c) else np.array([tb.exterior]), grid_size=GRID); f = shapely.get_parts(shapely.polygonize(shapely.get_parts(net))); f = f[shapely.area(f) > 4e-4]; r = shapely.point_on_surface(f)
                bad = LX.at(r) >= 0; f, r = f[~bad], r[~bad]
                if not len(f): tiles[lod, ix, iy] = []; continue
                mat = code[LM.at(r)]; k = LK.at(r); inn = LI.at(r) >= 0; mat = np.where((mat == 0) & (LH.at(r) >= 0), R_["bed"], np.where(k >= 0, R_["kerb"], mat)); mat[inn] = R_["concrete"]; k[inn] = -1; bd = ((LB.at(r) >= 0) | ((LBB.at(r) >= 0) & (mat != R_["bed"]))) & ~inn; low = LS.at(r) >= 0; dn = (LD.at(r) >= 0) & ~inn; fr = LF.at(r); fr[inn] = -1; dark = LA.at(r) >= 0; slab = vid[LV.at(r)]; faces = []
                tri = shapely.constrained_delaunay_triangles(f); tp, ti = shapely.get_parts(tri, return_index=True); tc = shapely.get_coordinates(tp).reshape(-1, 4, 2)[:, :3]; key = np.rint((tc.reshape(-1, 2) - [tx, ty]) * 256).astype(np.int64); key = np.clip(key, 0, size * 256); v, inv = np.unique(key[:, 0] * 65536 + key[:, 1], return_inverse=True); xy = np.c_[v >> 16, v & 65535]; idx = inv.reshape(-1, 3); s = xy[idx]; cr = (s[:, 1, 0] - s[:, 0, 0]) * (s[:, 2, 1] - s[:, 0, 1]) - (s[:, 1, 1] - s[:, 0, 1]) * (s[:, 2, 0] - s[:, 0, 0]); idx[cr < 0] = idx[cr < 0][:, ::-1]; ok = cr != 0; idx, ti = idx[ok], ti[ok]; w = xy / 256 + [tx, ty]; q = xy[idx] / 256; ar = np.abs(cr[ok]) / 131072; wide = np.bincount(ti, ar * (2 * ar > .2 * np.hypot(*(q - q[:, [1, 2, 0]]).transpose(2, 0, 1)).sum(1)), len(f)); bd &= ~((wide > .5) & (wide > .3 * np.bincount(ti, ar, len(f))) & (k < 0)); o = shapely.points(w); e = np.full(len(w), 255, np.uint8); dl = np.zeros(len(w), np.uint8); fall = FALL if lod == 0 else KTOP * 1.01
                if len(etree.geometries):  # gardens and woods outside the campus only need the edges of their beds, so that the mulch lies down to the ground there
                    o1 = np.arange(len(w)) if full else np.unique(idx[mat[ti] == R_["bed"]]); j, ds = etree.query_nearest(o[o1], max_distance=2.6, all_matches=False, return_distance=True); e[o1[j[0]]] = np.rint(np.clip(ds * 100, 0, 255))
                if up.any(): j, ds = ktree.query_nearest(o, max_distance=fall + .01, all_matches=False, return_distance=True); sg, hh = seg[up][j[1]], hs[up][j[1]]; dv = sg[:, 1] - sg[:, 0]; tt = np.clip(((w[j[0]] - sg[:, 0]) * dv).sum(1) / np.maximum((dv * dv).sum(1), 1e-9), 0, 1); dl[j[0]] = np.rint((hh[:, 0] * (1 - tt) + hh[:, 1] * tt) * np.clip(1 - np.maximum(ds - .004, 0) / fall, 0, 1) * 1000)
                for n in range(len(f)):
                    t = idx[ti == n]; m = int(mat[n]); g = 0
                    if not len(t): continue
                    if m in (R_["concrete"], R_["brickRun"], R_["brickHerr"], R_["paver"], R_["stone"]) and fr[n] >= 0 and full:
                        i = fid[fr[n]]; g = i + 1 if i >= 0 else -1 - int(round((pa[-1 - i] % (np.pi / 2)) / (np.pi / 2) * 250))
                        if m == R_["brickRun"] and i < 0: m = R_["brickHerr"]
                    if m == R_["bed"]: g = -1 if dark[n] else -2 if low[n] else 0  # shredded bark; pine straw in the strip along a wall, a little lower than the lawn; pine straw
                    faces.append((m, g, t.astype(np.uint16), 1 if (dn[n] or k[n] == 0) else 0, 1 if bd[n] else 0, (1 if inn[n] else 0) + 2 * (int(slab[n]) if m == R_["stone"] else 0 if fr[n] < 0 or m not in (R_["brickRun"], R_["brickHerr"], R_["concrete"]) else int(lay[fr[n]]) if lod == 0 else min(int(lay[fr[n]]), 1))))
                # kerb faces: vertical strips along the street edge inside this tile
                kk = up & (seg.max(1) > [tx, ty]).all(1) & (seg.min(1) < [tx + size, ty + size]).all(1); ks = []
                for s, h in zip(seg[kk], hs[kk]):
                    c = LineString(s).intersection(tb)
                    if c.is_empty or c.length < .01: continue
                    c = np.asarray(c.coords)[[0, -1]]; dv = s[1] - s[0]; t = ((c - s[0]) @ dv) / (dv @ dv)
                    if t[0] > t[1]: c, t = c[::-1], t[::-1]
                    ks.append(np.r_[np.rint((c - [tx, ty]) * 256).ravel(), np.rint((h[0] + (h[1] - h[0]) * t) * 1000)])
                tiles[lod, ix, iy] = (faces, np.array(ks, np.int32).reshape(-1, 6), xy.astype(np.uint16), e, dl)
    n = {l: [sum(len(v[2]) for t, v in tiles.items() if t[0] == l and v), sum(len(f[2]) for t, v in tiles.items() if t[0] == l and v for f in v[0])] for l in (0, 1)}; print("block", bx, by, "verts/tris lod0", n[0], "lod1", n[1], round(time.time() - t0, 1), "s", flush=True); return tiles


if __name__ == "__main__":
    prep()
    if len(sys.argv) > 2: T = block((int(sys.argv[1]), int(sys.argv[2]))); pickle.dump(T, open(os.path.join(WORK, "tiles_test.pkl"), "wb"))
    else:
        from multiprocessing import Pool
        t0 = time.time(); T = {}
        with Pool(14) as p:
            for t in p.imap_unordered(block, [(x, y) for x in range(5) for y in range(5)]): T.update(t)
        pickle.dump(T, open(os.path.join(WORK, "tiles.pkl"), "wb")); print("all tiles", len(T), round(time.time() - t0, 1), "s")
