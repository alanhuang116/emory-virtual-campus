"""What the building models ask of the ground, gathered from their own files so that nothing has to be copied by hand:

  .cache/buildings/<slug>.npz (meta) and index/<slug>.json    doors; pits = [{ring, z, open}]: inside the ring the ground is not higher than z, with a sharp edge along the ring, and with `open` nothing of it is drawn;
                                                              paving = polygons that the model paves itself (the ground below is treated as paving: no lawn, no litter)
  public/assets/buildings/doors.json                          doors of buildings that have no model yet
  .cache/work/**/*_terrain.json                               lower = [{what, poly, max}], level = [{what, poly or point, h}], planting = [{what, poly}], set = [{what, points [x, y, z]}],
                                                              paving = [{what, poly, mat}] to be drawn by the ground, deck = [{what, way, poly}] outline of a bridge model that paves itself,
                                                              meet = [{what, line, h}] where road and deck meet, walls = [{what, xy (higher side on the left), top [n], foot [n]}] retaining walls that the model draws
  tools/ground/pits.json                                      pits handed over before their model carried them

Coordinates: campus metres, x east, y north, heights in metres above 280."""
import glob, json, os
import numpy as np, shapely
from shapely.geometry import Polygon
from gcommon import *


def models():
    """{slug: everything a finished model says about itself}."""
    out = {}
    for f in sorted(glob.glob(os.path.join(ROOT, ".cache", "buildings", "*.npz"))):
        n = os.path.basename(f)[:-4]
        if n[0] == "_" or n.startswith("ground-") or bridge(n): continue
        try: m = json.loads(str(np.load(f, allow_pickle=False)["meta"]))
        except Exception as e: print("  unreadable", n, e); continue
        g = os.path.join(ROOT, ".cache", "buildings", "index", n + ".json")
        if os.path.exists(g): m.update({k: v for k, v in json.load(open(g, encoding="utf8")).items() if k in ("pits", "paving", "doors") and v})
        out[n] = m
    return out


def terrain():
    """All *_terrain.json files together: {lower, level, planting, set, paving, deck, meet, walls}, every entry with its file."""
    out = dict(lower=[], level=[], planting=[], set=[], paving=[], deck=[], meet=[], walls=[])
    for f in sorted(glob.glob(os.path.join(ROOT, ".cache", "work", "**", "*_terrain.json"), recursive=True)):
        d = json.load(open(f, encoding="utf8"))
        for k in out: out[k] += [dict(q, file=os.path.basename(f)) for q in d.get(k, [])]
        if set(d) - set(out) - {"note", "comment", "what"}: print("  not understood in", os.path.basename(f), sorted(set(d) - set(out)))
    return out


MATS = dict(brickHerr="brick", brickRun="brick", brick="brick", concrete="concrete", asphalt="asphalt", stone="stone", gravel="gravel", bed="bed", grass="grass", lawn="grass", woodland="wild")


def bridge(slug): return slug.endswith(("-bridge", "-footbridge"))


def orders(T):
    """Surfaces that modellers ask for: [(material of final.py, "grass" or "wild" (no paving, back to what grows there), polygon, name)]."""
    out = []
    for q in T["paving"]:
        m = MATS.get(q.get("mat") or q.get("surface")); g = Polygon(q.get("poly") or q["polygon"]).buffer(0)
        if m is None: print("  unknown surface in", q["file"], q.get("mat") or q.get("surface")); continue
        out.append((m, g, q["what"]))
    return out


def decks(T): return shapely.union_all([Polygon(q["poly"]).buffer(0) for q in T["deck"]]) if T["deck"] else Polygon()


def pits(M=None):
    """[(slug, polygon, z or None, open)]"""
    M = models() if M is None else M; out = [(n, Polygon(q["ring"]).buffer(0), q.get("z"), bool(q.get("open"))) for n, m in M.items() for q in m.get("pits") or []]
    for q in json.load(open(os.path.join(ROOT, "tools", "ground", "pits.json"), encoding="utf8"))["pits"]:
        g = Polygon(q["ring"])
        if not any(n == q["slug"] and p.intersection(g).area > .5 * g.area for n, p, *_ in out): out.append((q["slug"], g, q.get("z"), bool(q.get("open"))))
    return out


def paving(M=None):
    M = models() if M is None else M; return [(n, g) for n, m in M.items() for r in m.get("paving") or [] if len(r) > 2 for g in [Polygon(r).buffer(0)] if g.area > .2]


def doors(M=None):
    """[dict(x, y [north], z [height], heading, w, home)]: finished models first, the general list for all other buildings."""
    M = models() if M is None else M; out, done = [], set()
    for n, m in M.items():
        done |= {str(i).replace("/", "-") for i in m.get("osmIds", [])}; own = []
        for d in m.get("doors") or []:
            if not all(k in d for k in ("x", "y", "z", "heading")) or d.get("kind") in ("garage", "roller"): continue
            if any(np.hypot(d["x"] - o["x"], -d["z"] - o["y"]) < 1.3 and abs(d["y"] - o["z"]) < .3 for o in own): continue  # leaves of one entrance
            own.append(dict(x=d["x"], y=-d["z"], z=d["y"], heading=d["heading"], w=d.get("w") or 1.0, name=n))
        out += own
    for d in json.load(open(os.path.join(ROOT, "public", "assets", "buildings", "doors.json"), encoding="utf8")):
        if d.get("kind") == "garage" or "-".join(str(d["id"]).split("-")[:2]) in done or d.get("place") in M: continue
        out.append(dict(x=d["x"], y=-d["z"], z=d["y"], heading=d["heading"], w=d["w"], name=d["name"]))
    return out


if __name__ == "__main__":
    M = models(); print(len(M), "models"); print("pits", [(n, round(p.area), z, o) for n, p, z, o in pits(M)]); print("paving", len(paving(M))); print("doors", len(doors(M))); T = terrain(); print({k: [q["what"][:60] for q in v] for k, v in T.items()})
