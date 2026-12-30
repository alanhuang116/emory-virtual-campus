"""What the building models ask of the ground, gathered from their own files so that nothing has to be copied by hand:

  .cache/buildings/<slug>.npz (meta) and index/<slug>.json    doors; pits = [{ring, z, open}]: inside the ring the ground is not higher than z, with a sharp edge along the ring, and with `open` nothing of it is drawn;
                                                              paving = polygons that the model paves itself (the ground below is treated as paving: no lawn, no litter)
  public/assets/buildings/doors.json                          doors of buildings that have no model yet
  .cache/work/**/*_terrain.json                               lower = [{what, poly, max}], level = [{what, poly or point, h}], planting = [{what, poly}], set = [{what, points [x, y, z]}],
                                                              paving = [{what, poly, mat, firm}] to be drawn by the ground (mat: the keys of MATS below; firm: true, or the outline of a part = it stays paved beside a wall although the ground under it looks steep to banks.py), deck = [{what, way, poly}] outline of a bridge model that paves itself,
                                                              soil = [{what, poly, h, crown: [rise, reach]}] earth inside planter walls, h along them; with a crown it rises behind them (rise in all, two thirds of it within `reach`), meet = [{what, line, h}] where road and deck meet, walls = [{what, xy (higher side on the left), top [n], foot [n]}] retaining walls that the model draws
  tools/ground/pits.json                                      pits handed over before their model carried them

Coordinates: campus metres, x east, y north, heights in metres above 280."""
import functools, glob, json, os
import numpy as np, shapely
from shapely.geometry import Polygon
from gcommon import *


def files(bridges=True):
    """[(slug, path)] of the finished models: no drafts, none of the ground's own pieces, nothing that is just being written or that waits in hold.txt like in pack.mjs."""
    h = os.path.join(ROOT, ".cache", "buildings", "hold.txt"); hold = set(open(h, encoding="utf8").read().split()) if os.path.exists(h) else set()
    n = [(os.path.basename(f)[:-4], f) for f in sorted(glob.glob(os.path.join(ROOT, ".cache", "buildings", "*.npz")))]; return [(s, f) for s, f in n if s[0] != "_" and not s.startswith(("ground-", "rails-")) and "." not in s and s not in hold and (bridges or not bridge(s))]


def models():
    """{slug: everything a finished model says about itself}."""
    out = {}
    for n, f in files(False):
        try: m = json.loads(str(np.load(f, allow_pickle=False)["meta"]))
        except Exception as e: print("  unreadable", n, e); continue
        g = os.path.join(ROOT, ".cache", "buildings", "index", n + ".json")
        if os.path.exists(g): m.update({k: v for k, v in json.load(open(g, encoding="utf8")).items() if k in ("pits", "paving", "doors") and v})
        out[n] = m
    return out


def terrain():
    """All *_terrain.json files together: {lower, level, planting, set, paving, deck, soil, meet, walls}, every entry with its file."""
    out = dict(lower=[], level=[], planting=[], set=[], paving=[], deck=[], soil=[], meet=[], walls=[])
    for f in sorted(glob.glob(os.path.join(ROOT, ".cache", "work", "**", "*_terrain.json"), recursive=True)):
        d = json.load(open(f, encoding="utf8"))
        if bad := [q.get("what", "?")[:60] for q in d.get("walls", []) if not {"xy", "top", "foot"} <= set(q)]: raise SystemExit(f"{f}: walls without xy, top or foot: {bad}")
        for k in out: out[k] += [dict(q, file=os.path.basename(f)) for q in d.get(k, []) if k != "set" or (len(q["points"]) > 2 and all(len(p) > 2 for p in q["points"]))]  # some files list places of small things under "set" too
        if set(d) - set(out) - {"note", "comment", "what"}: print("  not understood in", os.path.basename(f), sorted(set(d) - set(out)))
    return out


MATS = dict(brickHerr="brick", brickRun="brick", brick="brick", concrete="concrete", asphalt="asphalt", stone="stone", gravel="gravel", bed="bed", grass="grass", lawn="grass", woodland="wild", squares="concrete", bark="bed")  # squares: concrete pavers of 0.30 m in straight rows; bark: a bed under shredded bark in place of pine straw


def bridge(slug): return slug.endswith(("-bridge", "-footbridge"))


def orders(T):
    """Surfaces that modellers ask for: [(material of final.py, "grass" or "wild" (no paving, back to what grows there), polygon, name)]."""
    out = []
    for q in T["paving"]:
        m = MATS.get(q.get("mat") or q.get("surface")); g = Polygon(q.get("poly") or q["polygon"]).buffer(0)
        if m is None: print("  unknown surface in", q["file"], q.get("mat") or q.get("surface")); continue
        out.append((m, g, q["what"]))
    return out


def firm(T=None):
    """Paving beside retaining walls that must not be taken for a steep bank (a raster of one metre turns the step at the wall into a slope): the polygons of the entries with "firm": true, or that part of them which `firm` outlines."""
    out = [(Polygon(q.get("poly") or q["polygon"]).buffer(0), q["firm"]) for q in (T or terrain())["paving"] if q.get("firm")]; return [g if k is True else g.intersection(Polygon(k)) for g, k in out]


def flags(T):
    """Among the stone surfaces those of large flags: [(1 blue-grey, tan and pinkish sandstone, 2 dark slate, 3 bluestone, 4 many colours, polygon)], after the words of the modellers; the rest is granite setts."""
    return [(1 if "three colours" in q["what"] else 4 if "many colours" in q["what"] else 3 if "bluestone" in q["what"] else 2, Polygon(q.get("poly") or q["polygon"]).buffer(0)) for q in T["paving"] if MATS.get(q.get("mat") or q.get("surface")) == "stone" and any(w in q["what"].lower() for w in ("flag", "bluestone"))]


def _of(T, mat): return [Polygon(q.get("poly") or q["polygon"]).buffer(0) for q in T["paving"] if (q.get("mat") or q.get("surface")) == mat]


def squares(T):
    """Surfaces of square concrete pavers, each with a direction of its own."""
    return _of(T, "squares")


def barks(T):
    """Beds under shredded bark."""
    return _of(T, "bark")


def decks(T): return shapely.union_all([Polygon(q["poly"]).buffer(0) for q in T["deck"]]) if T["deck"] else Polygon()


def pits(M=None, log=None):
    """[(slug, polygon, z or None, open)].  An open pit reaches as far as the model has something to show in it: strips along its rim that the model leaves bare stay ground, at the height of the ground outside."""
    M = models() if M is None else M; out = [(n, Polygon(q["ring"]).buffer(0), q.get("z"), bool(q.get("open"))) for n, m in M.items() for q in m.get("pits") or []]
    for q in json.load(open(os.path.join(ROOT, "tools", "ground", "pits.json"), encoding="utf8"))["pits"]:
        g = Polygon(q["ring"])
        if not any(n == q["slug"] and p.intersection(g).area > .5 * g.area for n, p, *_ in out): out.append((q["slug"], g, q.get("z"), bool(q.get("open"))))
    return [(n, _trimmed(n, g, log), z, o) if o else (n, g, z, o) for n, g, z, o in out]


@functools.lru_cache(64)
def _mesh(slug):
    d = np.load(os.path.join(ROOT, ".cache", "buildings", slug + ".npz")); p = d["pos0"].astype(float); return np.c_[p[:, 0], -p[:, 2]][d["idx0"].reshape(-1, 3)]


@functools.lru_cache(512)
def _shown(slug, ring):
    """What of a ring the model covers, seen from above."""
    g = shapely.from_wkb(ring); t = _mesh(slug); b = g.bounds; t = t[(t[..., 0].min(1) < b[2]) & (t[..., 0].max(1) > b[0]) & (t[..., 1].min(1) < b[3]) & (t[..., 1].max(1) > b[1])]; u, v = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]; t = t[np.abs(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]) > 4e-4]
    return shapely.union_all(shapely.polygons(np.concatenate([t, t[:, :1]], 1)), grid_size=.001).buffer(.02, join_style="mitre").buffer(-.02, join_style="mitre").intersection(g) if len(t) else Polygon()


def _trimmed(slug, g, log=None):
    if not os.path.exists(os.path.join(ROOT, ".cache", "buildings", slug + ".npz")): return g
    c = _shown(slug, shapely.to_wkb(g)); bare = [q for q in getattr(g.difference(c), "geoms", [g.difference(c)]) if q.geom_type == "Polygon" and q.area > .01 and q.intersection(g.boundary.buffer(.01)).area > .01 * q.length / 2 * .5]
    if not bare or c.area < .5 * g.area: return g
    r = g.difference(shapely.union_all(bare).buffer(.004, join_style="mitre")).buffer(-.02, join_style="mitre").buffer(.02, join_style="mitre"); r = max(getattr(r, "geoms", [r]), key=lambda q: q.area)
    if log: log(f"  pit of {slug}: {g.area - r.area:.2f} of {g.area:.1f} m2 along the rim are not covered by the model")
    return Polygon(r.exterior).simplify(.005) if r.area > .6 * g.area else g


def openings(M=None):
    """Where the ground draws nothing: open pits as far as the models cover them."""
    M = models() if M is None else M; out = []
    for n, g, z, o in pits(M):
        if not o: continue
        has = os.path.exists(os.path.join(ROOT, ".cache", "buildings", n + ".npz")); c = _shown(n, shapely.to_wkb(g)) if has else g; out.append(c if c.area > .05 * g.area else g)
    return shapely.union_all(out) if out else Polygon()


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


def uprights(boxes, pad=1.0):
    """Upright faces of the finished building models near given boxes [x0, y0, x1, y1]: corners [n, 3, 3] in campus metres and the direction [n, 2] that each face looks to."""
    P, N = [], []; boxes = np.array(boxes, float).reshape(-1, 4) + [-pad, -pad, pad, pad]
    for n, f in files():
        d = np.load(f); p = d["pos0"].astype(float)
        if not len(p): continue
        p = np.c_[p[:, 0], -p[:, 2], p[:, 1]]; lo, hi = p[:, :2].min(0), p[:, :2].max(0); b = boxes[(boxes[:, 0] < hi[0]) & (boxes[:, 2] > lo[0]) & (boxes[:, 1] < hi[1]) & (boxes[:, 3] > lo[1])]
        if not len(b): continue
        t = p[d["idx0"].reshape(-1, 3)]; m = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); a = np.linalg.norm(m, axis=1); k = (np.abs(m[:, 2]) < .35 * a) & (a > .004); t, m = t[k], m[k]; lo, hi = t[..., :2].min(1), t[..., :2].max(1); k = np.zeros(len(t), bool)
        for q in b: k |= (lo[:, 0] < q[2]) & (hi[:, 0] > q[0]) & (lo[:, 1] < q[3]) & (hi[:, 1] > q[1])
        P.append(t[k]); N.append(m[k][:, :2] / np.hypot(*m[k][:, :2].T)[:, None])
    return (np.concatenate(P), np.concatenate(N)) if P else (np.zeros((0, 3, 3)), np.zeros((0, 2)))


def centred(W, log=print):
    """Lines of walls that a model draws, moved into the middle of the wall body that it really draws: the ground steps there, and its own upright face must not stand before the stones."""
    if not W: return W
    P, N = uprights([[*np.min(q["xy"], 0), *np.max(q["xy"], 0)] for q in W]); out = []
    for q in W:
        p = np.array(q["xy"], float); d = np.diff(p, axis=0); l = np.hypot(*d.T); keep = np.r_[True, l > 1e-3]; p = p[keep]; top, foot = (np.broadcast_to(np.asarray(q[k], float), len(keep))[keep] for k in ("top", "foot")); d = np.diff(p, axis=0); l = np.hypot(*d.T)
        if not len(l): out.append(q); continue
        u = d / l[:, None]; n = np.c_[-u[:, 1], u[:, 0]]; S = []; k = (P[..., 0].min(1) < p[:, 0].max() + 1) & (P[..., 0].max(1) > p[:, 0].min() - 1) & (P[..., 1].min(1) < p[:, 1].max() + 1) & (P[..., 1].max(1) > p[:, 1].min() - 1); PP, NN = P[k], N[k]
        for i in range(len(l)):  # offset of the middle of the body from the line, at stations of each side; + = towards the higher ground
            for t in np.arange(.5 / max(1, round(l[i] / .3)), 1, 1 / max(1, round(l[i] / .3))):
                c = p[i] + d[i] * t; z0, z1 = foot[i] + (foot[i + 1] - foot[i]) * t, top[i] + (top[i + 1] - top[i]) * t
                for z in (z0 + .06, z0 + .35 * (z1 - z0), z0 + .6 * (z1 - z0)):
                    T = PP; s0 = T[..., 2] - z; k = (s0.min(1) < 0) & (s0.max(1) > 0) & (np.abs((T[:, :, :2] - c) @ n[i]).min(1) < 1.0); T, s0, m = T[k], s0[k], NN[k]
                    if not len(T): continue
                    X = []  # where the line across the wall at height z meets the faces
                    for a, b in ((0, 1), (1, 2), (2, 0)):
                        w = s0[:, a] * s0[:, b] < 0; r = np.where(w, s0[:, a] / np.where(w, s0[:, a] - s0[:, b], 1), np.nan); X.append(T[:, a, :2] + (T[:, b, :2] - T[:, a, :2]) * r[:, None])
                    X = np.stack(X, 1); o = np.argsort(np.isnan(X[..., 0]), axis=1)[:, :2]; A, B = X[np.arange(len(X)), o[:, 0]] - c, X[np.arange(len(X)), o[:, 1]] - c; a, b = A @ u[i], B @ u[i]; k = (a * b <= 0) & (np.abs(a - b) > 1e-9)
                    if not k.any(): continue
                    r = a[k] / (a[k] - b[k]); s = (A[k] + (B[k] - A[k]) * r[:, None]) @ n[i]; f = m[k] @ n[i]; front, back = s[(f < -.5) & (np.abs(s) < .75)], s[(f > .5) & (np.abs(s) < 1.0)]; best = None
                    for e in front:
                        g = back[(back > e + .08) & (back < e + .95)]; open_ = not len(g); g = e + .28 if open_ else g.min(); mid = 0. if e < -.05 and (g > .05 or open_) else (e + g) / 2  # 0: the line runs inside the body, or behind a face without a back
                        if best is None or abs(mid) < abs(best): best = mid
                    if best is not None: S.append((i, best))
        if len(S) < 2: out.append(q); continue
        S = np.array(S); o = np.array([np.median(S[S[:, 0] == i, 1]) if (S[:, 0] == i).sum() > 1 else np.nan for i in range(len(l))]); i = np.arange(len(l)); has = ~np.isnan(o); near = np.array([np.nanmedian(o[max(j - 2, 0):j + 3]) if has[max(j - 2, 0):j + 3].any() else 0. for j in i]); o = np.where(has & (np.abs(o - near) < .12), o, near); o = np.where((np.abs(o) < .04) | (np.abs(o) > .45), 0, o)
        if not o.any(): out.append(q); continue
        r = p.copy(); r[0] += n[0] * o[0]; r[-1] += n[-1] * o[-1]
        for j in range(1, len(p) - 1):  # corners: where the two moved sides meet
            a, b = n[j - 1], n[j]; D = a[0] * b[1] - a[1] * b[0]; r[j] = p[j] + (np.array([o[j - 1] * b[1] - o[j] * a[1], a[0] * o[j] - b[0] * o[j - 1]]) / D if abs(D) > .35 else (a * o[j - 1] + b * o[j]) / (1 + a @ b))
        log(f"  wall moved into its body by {np.round([o.min(), o.max()], 2).tolist()} m: {q.get('file', '')} {q['what'][:70]}"); out.append(dict(q, xy=r.tolist(), top=top.tolist(), foot=foot.tolist()))
    return out

if __name__ == "__main__":
    M = models(); print(len(M), "models"); print("pits", [(n, round(p.area), z, o) for n, p, z, o in pits(M)]); print("paving", len(paving(M))); print("doors", len(doors(M))); T = terrain(); print({k: [q["what"][:60] for q in v] for k, v in T.items()})
