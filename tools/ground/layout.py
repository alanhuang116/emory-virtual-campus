"""Automatic part of the ground layout: clean polygons for asphalt, light paving (brick / concrete) and road-paving patches.

Streets and walks come from the fitted ribbons (tools/ground/smooth_ways.py); everything wider or irregular (plazas, parking, corner radii,
bays) from the segmentation outlines.  Hand corrections are applied afterwards by tools/ground/edits.py.  Output .cache/ground/auto.pkl.
"""
import os, pickle, time
import numpy as np, shapely
from scipy import ndimage as ndi
from shapely.geometry import LineString, Polygon, box, Point
from shapely.ops import unary_union
from shapely.strtree import STRtree
from gcommon import *
import osm, segment
from fit_ways import rasters
from outline import contours, clean
from ribbon import ribbon
CORE_BOX = box(*CORE)


def opened(p, r): return p.buffer(-r, join_style="mitre").buffer(r, quad_segs=3)


def parts(g, amin=0.0): return [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area > amin]


def evidence_sum(polys, field):
    """Sum of a 0.3 m raster over each polygon."""
    if not polys: return np.zeros(0)
    ids = fill_poly(polys, .3, values=list(range(1, len(polys) + 1)), dtype=np.int32); return np.bincount(ids.ravel(), field.ravel(), len(polys) + 1)[1:len(polys) + 1]


def osm_layers(d):
    P = lambda f: [p.intersection(CORE_BOX.buffer(30)) for _, t, p in osm.polygons(d, f) if p.intersects(CORE_BOX)]
    rail = [LineString(osm.coords(d, r)) for r, t in d["ways"].values() if t.get("railway") == "rail" and len(osm.coords(d, r)) > 1]
    return dict(rail=unary_union([g.buffer(3.4) for g in rail]).intersection(CORE_BOX.buffer(30)), track=unary_union(P(lambda t: t.get("leisure") == "track" and t.get("sport") == "running")), jump=unary_union(P(lambda t: t.get("leisure") == "track" and t.get("sport") == "athletics")),
                tennis=P(lambda t: t.get("sport") == "tennis"), pitch=[(t, p) for _, t, p in osm.polygons(d, lambda t: t.get("leisure") == "pitch" and t.get("sport") != "tennis") if p.intersects(CORE_BOX)], water=unary_union(P(lambda t: t.get("natural") == "water")), parking=unary_union(P(lambda t: t.get("amenity") == "parking" and t.get("parking") in (None, "surface") and "building" not in t)))


def closing(g, r): return g.buffer(r, quad_segs=6).buffer(-r, quad_segs=6)


def footprints(): return unary_union([Polygon(o["footprint"], o["holes"]).buffer(0) for o in buildings()]).intersection(CORE_BOX.buffer(40))


def extras(seg, rib, ev, reach, r, amin, vmin, lam):
    """Paving outside the ribbons that is wide enough and well enough seen to be real: plazas, bays, lots, flared mouths."""
    ex = parts(opened(seg.difference(rib.buffer(reach)), r), amin); e = evidence_sum(ex, ev) * .09; keep = [p for p, v in zip(ex, e) if v > vmin * p.area]
    if not keep: return Polygon()
    room = shapely.union(seg, rib.buffer(.01)); g = unary_union([p.buffer(reach + .15, join_style="mitre") for p in keep]).intersection(room); return unary_union([clean(q, lam) for q in parts(g, 1)])


def main():
    t0 = time.time(); d = osm.load(); W = pickle.load(open(os.path.join(WORK, "ways_smooth.pkl"), "rb")); S = np.load(os.path.join(WORK, "seg.npy")).astype(np.float32) / 255; O = osm_layers(d); lid, pho = rasters(True); ev = lid + pho; B = footprints(); near = B.buffer(1.6)
    vis = [r for r in W if not r["hidden"]]; street = [r for r in vis if r["road"] and r.get("mat") != "light"]; drive_light = [r for r in vis if r["road"] and r.get("mat") == "light"]; foot = [r for r in vis if not r["road"] and r["tags"].get("footway") != "crossing"]
    # ---- asphalt
    notA = unary_union([O["rail"].buffer(1.5), O["track"].buffer(1.0), O["jump"], *[p.buffer(4) for p in O["tennis"]]])
    fA = S[..., 0] - np.maximum(S[..., 1], S[..., 2]); fA[fill_poly([notA], .3) > 0] = -1
    segA = unary_union(contours(fA, .3, 0, 12, 8)).simplify(.06).buffer(0); ribA = unary_union([ribbon(r["line"], r["wid"], .2) for r in street]).buffer(0)
    exA = extras(segA, ribA, ev[0] - np.maximum(ev[1], ev[2]), .5, 1.0, 14, .12, 3.0).difference(B.buffer(-.5)); A = closing(unary_union([ribA, exA]), 2.4); A = opened(A, .7); A = unary_union([clean(p, 2.4) for p in parts(A, 15)]).buffer(0)
    print("asphalt", len(parts(A)), round(A.area), "m2; ribbons", round(ribA.area), round(time.time() - t0, 1), "s")
    # ---- light paving
    fC = np.maximum(S[..., 1], 0) - np.maximum(S[..., 2], S[..., 0]); segC = unary_union(contours(fC, .3, 0, 5, 4)).simplify(.06).buffer(0); ribC = unary_union([ribbon(r["line"], r["wid"], .1) for r in foot + drive_light]).buffer(0)
    exC = extras(segC.difference(B), ribC, ev[1] - np.maximum(ev[2], ev[0]), .4, .8, 7, .12, 2.2); small = [p for p in parts(exC) if p.area < 25 and p.intersection(near).area > .6 * p.area]; exC = exC.difference(unary_union(small)) if small else exC
    C = closing(unary_union([ribC, exC]), .9); C = unary_union([clean(p, .9) for p in parts(opened(C, .35), 3)]).buffer(0).difference(B.buffer(-.3)); print("light paving", round(C.area), "ribbons", round(ribC.area), round(time.time() - t0, 1), "s")
    # ---- islands inside streets: only where the lidar itself saw kerbed ground, parked cars also look light in the photo
    isl = opened(ribA.buffer(-.4).difference(unary_union([clean(p, 2.0) for p in parts(segA)]).buffer(0)), .6); isl = parts(isl, 4); e = evidence_sum(isl, np.maximum(lid[1], lid[2]) - lid[0]); s = evidence_sum(isl, lid[2] - np.maximum(lid[0], lid[1])); ar = np.array([p.area for p in isl])
    soft_isl = [p for p, v, w in zip(isl, s, ar) if v > 2 + .4 * w]; light_isl = [p for p, v, u, w in zip(isl, e, s, ar) if v > 2 + .7 * w and not u > 2 + .4 * w]; print("street islands: green", len(soft_isl), "paved", len(light_isl))
    out = dict(asphalt=A, light=C, soft_isl=soft_isl, light_isl=light_isl, osm=O, buildings=B, ribA=ribA, ribC=ribC, exA=exA, exC=exC); out["brick"] = brick_split(foot + drive_light, unary_union([C, *light_isl])); print("brick share of light paving", round(out["brick"].intersection(C).area / C.area, 3))
    pickle.dump(out, open(os.path.join(WORK, "auto.pkl"), "wb")); print("layout", round(time.time() - t0, 1), "s")


def brick_split(walks, light):
    """Brick or concrete: second segmentation of the light paving by redness and OSM surface tags."""
    red = np.load(os.path.join(WORK, "red.npy")); v = np.isfinite(red); u = np.where(v, np.clip((np.nan_to_num(red) - .048) / .03, -2, 2) * .3, 0).astype(np.float32)
    tag = lambda f: fill_poly([ribbon(r["line"], np.maximum(r["wid"], 2)) for r in walks if f(r["tags"])], .3) > 0
    u[tag(lambda t: t.get("surface") in ("paving_stones", "bricks", "brick"))] += .45; u[tag(lambda t: t.get("surface") == "concrete")] -= .3
    U = np.stack([-u, u, np.full_like(u, 9)]).astype(np.float32); U -= U.min(0); m = fill_poly([light.buffer(.9)], .3) > 0; lam = np.where(m, .75, .03).astype(np.float32); x = np.exp(-U); x /= x.sum(0); x = x.astype(np.float32); xb = x.copy(); p = np.zeros((3, 2) + u.shape, np.float32); s = np.float32(1 / np.sqrt(8))
    for i in range(260): segment.step_dual(p, xb, lam, s); segment.step_primal(x, xb, p, U, s)
    np.save(os.path.join(WORK, "brickness.npy"), np.rint(x[0] * 255).astype(np.uint8)); return unary_union([clean(q, 2.2) for q in contours(x[0] - x[1], .3, 0, 25, 25)]).buffer(0)


if __name__ == "__main__": main()
