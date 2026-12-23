"""Does the ground floor make sense? Openings, doors and the foot of the walls against the drawn terrain, the steps and the footpaths (docs/buildings/GROUND_FLOOR.md).

    python tools/buildings/foot.py candler-library          every finding of a finished building (.cache/buildings/<slug>.npz)
    python tools/buildings/foot.py way/43317371              the same by OSM id; the simple stand-in if nobody has modelled it yet
    python tools/buildings/foot.py candler-library --pic     also a plan: .cache/shots/<slug>/foot.jpg
    python tools/buildings/foot.py --all [--done]            one line per building and the totals; --done leaves out the stand-ins

Each finding names the rule, the place in the frame of the building (the x and y of your script; stand-ins: campus metres) and what is wrong.
4  a window in the ground, or less than 0.6 m above grass or planting         11  threshold, landing, steps: jumps, slopes, no way down
7  a wall that does not reach 0.3 m into the ground                            12  no paved way from the door to a footpath, or something in front of it
8  (note) no plinth, or a plinth whose top edge slopes                         14  a pier or wall in front of a door, or over it
A photograph wins over a rule: say why in the script with  b.foot_ok(rule, "reason", x=.., y=.., r=..)  and the finding moves to the end of the list.

From Python: foot.check("candler-library") returns the findings, foot.Model.load() the geometry, foot.world() terrain, paving, trees and benches."""
from __future__ import annotations
import functools, glob, gzip, json, os, sys, time
import numpy as np, shapely
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import _fast, survey
from kit.mesh import ROOT

OUT = os.path.join(ROOT, ".cache", "buildings"); STAND = os.path.join(ROOT, ".cache", "work", "bpack", "massing.npz")
MATS = {m["id"]: m for m in json.load(open(os.path.join(ROOT, "tools", "buildings", "materials.json"), encoding="utf8"))}
KIND = np.array([{"wall": 1, "glass": 2, "ground": 3, "roof": 4}.get(MATS[i]["kind"], 0) if i in MATS else 0 for i in range(256)], np.uint8)  # 0 = trim, metal, lamps
PAVED = np.isin(np.arange(256), (1, 2, 3, 6, 7, 8, 9, 10, 12, 18, 19)); GROUND = "lawn,walk,brick paving,asphalt,planting,woodland floor,gravel,stone paving,deck,turf,track,water,metal,garden,golf turf,sports grass,clay,sand,court,kerb,meadow,creek".split(",")
WIND = "N NNE NE ENE E ESE SE SSE S SSW SW WSW W WNW NW NNW".split()
RULE = {4: "windows", 7: "foot of the wall", 8: "plinth", 11: "landing", 12: "way to the door", 14: "in front of the door"}


# ---------------------------------------------------------------------------------------------- the world the game draws
class World:
    def __init__(self):
        w = json.load(open(os.path.join(ROOT, "public", "assets", "world", "world.json"), encoding="utf8")); s = w["surface"]; self.box = w["core"]
        self.S = np.frombuffer(gzip.open(os.path.join(ROOT, "public", "assets", s["file"])).read(), np.uint8).reshape(s["rows"], s["cols"]); self.s = (s["x0"], s["y1"], s["res"])
        n = w["trees"]["count"]; f = np.frombuffer(gzip.open(os.path.join(ROOT, "public", "assets", w["trees"]["file"])).read()[:20 * n], "<f4").reshape(5, n); self.trees = np.c_[f[0], -f[1], np.clip(f[3] * .012, .12, .55)]
        p = os.path.join(ROOT, "data", "geo", "props.json"); self.props = [(q["x"], q["y"], q["type"]) for q in (json.load(open(p, encoding="utf8")) if os.path.exists(p) else []) if not q["type"].startswith(("flag", "bus", "sign"))]; self.pxy = np.array([q[:2] for q in self.props] or [(1e9, 1e9)], float)

    pits = ()  #: places where the building under examination wants the terrain lower (b.pits: the floors of a parking deck)
    walks = None  #: the walks it asks the ground for (b.paving), paved with the next build of tools/ground

    def ground(self, x, y):
        g = survey.ground_height(x, y)
        for ring, z in self.pits: g = np.where(shapely.contains_xy(ring, x, y), np.minimum(g, z), g)
        return g

    def cls(self, x, y):
        x0, y1, r = self.s; c = np.floor((np.asarray(x, float) - x0) / r).astype(int); q = np.floor((y1 - np.asarray(y, float)) / r).astype(int); H, W = self.S.shape
        return np.where((c >= 0) & (q >= 0) & (c < W) & (q < H), self.S[np.clip(q, 0, H - 1), np.clip(c, 0, W - 1)], 0)

    def paved(self, x, y): p = PAVED[self.cls(x, y)]; return p if self.walks is None else p | shapely.contains_xy(self.walks, x, y)


@functools.lru_cache(None)
def world(): return World()


# ---------------------------------------------------------------------------------------------- the building
class Model:
    """Triangles in campus metres (x east, y north, z up), their outward normals and materials, and what the building says about itself."""

    def __init__(self, V, N, mat, meta, windows=None):
        self.V, self.N, self.mat, self.meta, self.windows = V, N, mat, meta, windows; self.kind = KIND[mat]; self.up = N[:, 2] > .7; self._t = {}
        self.o = np.array(meta.get("origin", (0, 0)), float); a = np.radians(meta.get("angle", 0) if windows is None else 0); self.R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
        if windows is not None: self.o = np.zeros(2)
        self.doors = [(np.array([d["x"], -d["z"], d["y"]]), np.array([np.sin(np.radians(d["heading"])), np.cos(np.radians(d["heading"])), 0.0]), float(d.get("w", 2.0)), d) for d in meta.get("doors", [])]
        self.exits = [(np.array([d["x"], -d["z"], d["y"]]), np.array([np.sin(np.radians(d["heading"])), np.cos(np.radians(d["heading"])), 0.0]), float(d.get("w", 1.0)), d) for d in meta.get("exits", [])]

    @staticmethod
    def load(name):
        """A finished building by slug or OSM id, else its stand-in."""
        f = os.path.join(OUT, name + ".npz")
        if not os.path.exists(f):
            f = None
            for p in glob.glob(os.path.join(OUT, "index", "*.json")):
                q = json.load(open(p, encoding="utf8"))
                if name in q.get("osm", []): f = os.path.join(OUT, q["slug"] + ".npz")
        if f and os.path.exists(f):
            z = np.load(f); P = z["pos0"].astype(float); I = z["idx0"]; V = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1)[I]; n = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]); a = np.linalg.norm(n, axis=1); k = a > 1e-9
            return Model(V[k], n[k] / a[k][:, None], z["em0"][I[k, 0], 0], json.loads(str(z["meta"])))
        return standin(name)

    def tracer(self, key):
        """Bounding volume hierarchy over some of the triangles: 'up' surfaces to stand on, 'all', 'solid' = everything but glass."""
        if key not in self._t:
            e = np.linalg.norm(self.V - np.roll(self.V, 1, 1), axis=2).max(1); a = np.linalg.norm(np.cross(self.V[:, 1] - self.V[:, 0], self.V[:, 2] - self.V[:, 0]), axis=1); rail = (self.kind == 0) & (a / np.maximum(e, 1e-9) < .12)  # nobody walks on a handrail
            k = {"up": self.up & (self.kind != 2) & ~rail, "all": np.ones(len(self.V), bool), "solid": self.kind != 2, "wall": (self.kind == 1) | (self.kind == 3)}[key]; V = self.V[k]; i = np.flatnonzero(k)
            if len(V) == 0: V = np.array([[[1e6, 0, 0], [1e6, 1, 0], [1e6, 0, 1]]], float); i = np.array([0])
            self._t[key] = (V[:, 0].copy(), V[:, 1] - V[:, 0], V[:, 2] - V[:, 0], *_fast.bvh_build(V[:, 0].copy(), V[:, 1].copy(), V[:, 2].copy())), i
        return self._t[key]

    def rays(self, O, D, tmax, key="all"):
        """Distance to the first hit (tmax if none) and the triangle (-1)."""
        O = np.atleast_2d(np.asarray(O, float)); D = np.broadcast_to(np.asarray(D, float), O.shape).copy(); T = np.broadcast_to(np.asarray(tmax, float), len(O)).copy(); (v0, e1, e2, order, lo, hi, left, cnt), idx = self.tracer(key)
        t, k = _fast.ray_hits(O.copy(), D, T, v0, e1, e2, order, lo, hi, left, cnt); return t, np.where(k >= 0, idx[k], -1)

    def floor(self, P, ztop):
        """Highest thing to stand on below ztop: (height, True where it is part of the building)."""
        P = np.atleast_2d(np.asarray(P, float)); z = np.broadcast_to(np.asarray(ztop, float), len(P)); G = world().ground(P[:, 0], P[:, 1]); t, k = self.rays(np.c_[P[:, :2], z], (0, 0, -1), 60.0, "up"); own = np.where(k >= 0, z - t, -1e9)
        return np.maximum(G, own), own > G + .004

    def local(self, p): q = self.R @ (np.asarray(p, float)[:2] - self.o); return float(q[0]), float(q[1])


@functools.lru_cache(None)
def _stand():
    if not os.path.exists(STAND): return None
    z = np.load(STAND); d = {k: z[k] for k in z.files}; d["meta"] = json.loads(str(d["meta"])); d["at"] = {m["id"]: i for i, m in enumerate(d["meta"])}; return d


STYLES = dict(house=(.96, 1.45, .82), flats=(1.65, 1.45, .8), dorm=(1.2, 1.7, .78), office=(1.5, 2.05, .88), lab=(-.55, 1.95, .95), deck=(-.55, 1.5, 1.1), shop=(-.7, 2.7, .45), hall=(1.35, 4.1, 1.3), shed=(1.5, .8, 2.35), tower=(1.75, 1.75, .72), door=(-.02, 2.98, .02))


def standin(name):
    """One building of massing.npz; its windows exist only as numbers per wall (src/world/buildings/facade.glsl.ts), they are listed here as rectangles."""
    d = _stand()
    if d is None or name not in d["at"]: sys.exit(f"no finished building and no stand-in called {name}")
    i = d["at"][name]; m = d["meta"][i]; I = d["idx"][d["i"][i]:d["i"][i + 1]].astype(np.int64) + int(d["v"][i]); P = d["pos"].astype(float); T = P[I]; V = np.stack([T[..., 0], -T[..., 2], T[..., 1]], -1); n = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]); a = np.maximum(np.linalg.norm(n, axis=1), 1e-9); N = n / a[:, None]
    J = d["didx"][d["di"][i]:d["di"][i + 1]].astype(np.int64) + int(d["dv"][i]); T2 = d["dpos"][J].astype(float).reshape(-1, 3, 3); V2 = np.stack([T2[..., 0], -T2[..., 2], T2[..., 1]], -1); n2 = np.cross(V2[:, 1] - V2[:, 0], V2[:, 2] - V2[:, 0]); N2 = n2 / np.maximum(np.linalg.norm(n2, axis=1), 1e-9)[:, None]
    uv, fac, em = d["uv"][I].astype(float), d["fac"][I[:, 0]].astype(float), d["em"][I[:, 0]]; W = {}
    for t in np.flatnonzero((np.abs(N[:, 2]) < .3) & (fac[:, 0] > 0) & (fac[:, 1] > 0) & (a > 1e-6)):
        # u, v → place on this wall
        A = np.c_[uv[t], np.ones(3)]
        if abs(np.linalg.det(A)) < 1e-6: continue
        M = np.linalg.solve(A, V[t]); st = list(STYLES)[int(em[t, 2]) >> 4]; w, h, sill = STYLES[st]; bay, sto, ns = fac[t, 0] / 32, fac[t, 1] / 32, int(fac[t, 2]); h = min(h, sto - sill - .3); u0, u1 = uv[t, :, 0].min(), uv[t, :, 0].max(); v0, v1 = uv[t, :, 1].min(), uv[t, :, 1].max()
        ww = bay + w if w < 0 else min(w, bay - .5); base = np.floor((u0 + 4) / 64) * 64
        for k in range(max(0, int(np.floor((u0 - base) / bay + .01))), int(np.floor((u1 - base) / bay + .3))):
            for s in range((ns & 15) - 4, (ns & 15) - 4 + min(ns >> 4, 2)):
                uc, z0 = base + (k + .5) * bay, s * sto + sill
                if z0 + h < v0 or z0 > v1: continue
                key = (round(float(M[0] @ (0, 1, 0)), 3), k, s, tuple(np.round(M[2] + M[0] * uc, 1))); W.setdefault(key, dict(a=np.array([uc - ww / 2, z0, 1.0]) @ M, b=np.array([uc + ww / 2, z0, 1.0]) @ M, h=h, n=N[t], style=st, storey=s))
    q = dict(m); q["doors"] = [dict(x=e["x"], y=e["y"], z=e["z"], heading=e["heading"], w=e.get("w", 2.1)) for e in m.get("doors", [])]; return Model(np.concatenate([V, V2]), np.concatenate([N, N2]), np.r_[em[:, 0], d["dem"][J[:, 0], 0]], q, list(W.values()))


# ---------------------------------------------------------------------------------------------- findings
class Finding(dict):
    """rule, text, x, y, z (campus), side (degrees from north), size: how bad, for sorting; note: only worth a look."""
    __getattr__ = dict.get


def _side(n): return float(np.degrees(np.arctan2(n[0], n[1])) % 360)


def _groups(v, gap):
    """Labels of values that lie closer together than gap."""
    o = np.argsort(v); l = np.empty(len(v), int); l[o] = np.r_[0, np.cumsum(np.diff(v[o]) > gap)]; return l


def glass(m):
    """Windows of a finished building: list of dict(a, b: lower corners, h, n, low: [(point, height of the lowest glass there)])."""
    from scipy import ndimage as ndi
    W = world(); k = np.flatnonzero((m.kind == 2) & (np.abs(m.N[:, 2]) < .35)); c = m.V[k].mean(1); g = W.ground(c[:, 0], c[:, 1]) if len(k) else np.zeros(0); k = k[m.V[k][:, :, 2].min(1) < g + 7.0]; out = []
    if len(k) == 0: return out
    ang = np.degrees(np.arctan2(m.N[k, 0], m.N[k, 1])) % 360; ga = _groups(ang, 2.5)
    for i in range(ga.max() + 1):
        q = k[ga == i]; n = m.N[q].mean(0); n[2] = 0; n /= np.linalg.norm(n); t = np.array([-n[1], n[0], 0.0]); off = (m.V[q] @ n).mean(1); go = _groups(off, .35)  # t: to the right seen from outside
        for j in range(go.max() + 1):
            r = q[go == j]; u, z = m.V[r] @ t, m.V[r][:, :, 2]; u0, z0 = u.min() - .4, z.min() - .4; s = .08; H, B = int((z.max() - z0) / s) + 6, int((u.max() - u0) / s) + 6
            if H * B > 4e6: continue
            M = np.zeros((H, B), np.uint8); import cv2
            cv2.fillPoly(M, [np.round(np.stack([(a - u0) / s, (b - z0) / s], 1)).astype(np.int32) for a, b in zip(u, z)], 1); D = ndi.binary_dilation(M, iterations=2); L, cnt = ndi.label(D); d = float(np.median(off[go == j]))
            for l, sl in enumerate(ndi.find_objects(L), 1):
                sub = (M[sl] > 0) & (L[sl] == l); cols = np.flatnonzero(sub.any(0))
                if len(cols) < 2: continue
                zl = z0 + (sl[0].start + sub.argmax(0)[cols]) * s; ul = u0 + (sl[1].start + cols) * s; top = z0 + (sl[0].start + np.flatnonzero(sub.any(1))[-1] + 1) * s; pick = np.arange(0, len(cols), 3); P = n * d + np.outer(ul[pick], t); P[:, 2] = zl[pick]
                out.append(dict(P=P, n=n, top=float(top), w=float(ul[-1] - ul[0]), low=float(zl.min())))
    return out


def windows(m):
    W = world(); out = []; own = m.windows is None
    L = glass(m) if own else [dict(P=np.linspace(w["a"], w["b"], 5), n=w["n"], top=float(w["a"][2] + w["h"]), w=float(np.linalg.norm(w["b"] - w["a"])), low=float(w["a"][2]), style=w["style"]) for w in m.windows]
    for w in L:
        P, n = w["P"], w["n"]; c = P.mean(0); door = any(abs((c - p)[:2] @ np.array([-e[1], e[0]])) < q / 2 + 1.1 and -1.4 < (c - p)[:2] @ e[:2] < 1.0 and w["low"] < p[2] + 2.7 and w["top"] > p[2] for p, e, q, _ in m.doors + m.exits)
        if door or w.get("style") == "door": continue
        Q = P + n * (.55 if own else .3); G = W.ground(Q[:, 0], Q[:, 1]); F, mine = m.floor(Q, np.minimum(P[:, 2] + .35, w["top"])) if own else (G, np.zeros(len(G), bool)); gap = P[:, 2] - F; pav = mine | W.paved(Q[:, 0], Q[:, 1]); i = int(np.argmin(gap)); g = float(gap[i])
        if (F > w["top"] - .05).all(): continue  # below the ground as a whole: nobody sees it
        high = mine[i] and F[i] > G[i] + 1.6
        hard = "a step, terrace or roof of the building" if mine[i] else GROUND[int(W.cls(Q[i, 0], Q[i, 1]))]; wall = w["top"] - w["low"] > 2.15 or w.get("style") in ("shop", "door")
        if g < (-.08 if mine[i] else -.03): t = f"window goes {-g:.2f} m into {'the ground' if not mine[i] else hard}"
        elif high or mine[i] and g < 0: continue
        elif g < .57 and not pav[gap < .57].all(): t = f"sill only {g:.2f} m above {hard}"
        elif .15 < g < .57 and not wall: t = f"sill only {g:.2f} m above {hard}"
        else: continue
        out.append(Finding(rule=4, text=f"{w['w']:.1f} x {w['top'] - w['low']:.1f} m: {t}", x=float(P[i, 0]), y=float(P[i, 1]), z=float(P[i, 2]), side=_side(n), size=.6 - g, n=1, deep=g < -.03))
    return out


def walls(m):
    """Rules 7 and 8, from rays that look at the wall from outside at several heights."""
    W = world(); V, N = m.V, m.N; k = np.flatnonzero((m.kind == 1) & (np.abs(N[:, 2]) < .2)); c = V[k].mean(1); g = W.ground(c[:, 0], c[:, 1]) if len(k) else np.zeros(0); T, tn = V[k], N[k]; h = g + 1.1; k2 = (T[:, :, 2].min(1) < h) & (T[:, :, 2].max(1) > h); T, tn, h = T[k2], tn[k2], h[k2]; seg = []
    if len(T) == 0: return []
    # the line in which each wall triangle crosses 1.1 m above the ground
    z = T[:, :, 2] - h[:, None]; pts = np.full((len(T), 2, 3), np.nan); cnt = np.zeros(len(T), int)
    for a, b in ((0, 1), (1, 2), (2, 0)):
        x = (z[:, a] < 0) != (z[:, b] < 0); f = np.where(x, z[:, a] / np.where(x, z[:, a] - z[:, b], 1), 0); p = T[:, a] + (T[:, b] - T[:, a]) * f[:, None]; i = np.flatnonzero(x & (cnt < 2)); pts[i, cnt[i]] = p[i]; cnt[i] += 1
    ok = cnt == 2; pts, tn = pts[ok], tn[ok]; L = np.linalg.norm(pts[:, 1] - pts[:, 0], axis=1); s = 0.5; S, M = [], []
    for (a, b), n, l in zip(pts, tn, L):
        if l < .12: continue
        t = (np.arange(max(1, int(round(l / s)))) + .5) / max(1, int(round(l / s))); S.append(a + np.outer(t, b - a)); M.append(np.repeat(n[None], len(t), 0))
    if not S: return []
    S, n = np.concatenate(S), np.concatenate(M).copy(); n[:, 2] = 0; n /= np.linalg.norm(n, axis=1)[:, None]; q = np.round(np.c_[S[:, :2] / .4, np.degrees(np.arctan2(n[:, 0], n[:, 1])) / 20]).astype(int); i = np.unique(q, axis=0, return_index=True)[1]; S, n = S[i], n[i]
    t, _ = m.rays(S + n * .06, n, 2.0, "wall"); f = t >= 1.99; S, n = S[f], n[f]  # what looks at another wall is a jamb or an inner face
    if len(S) == 0: return []
    G = W.ground(S[:, 0] + n[:, 0] * .15, S[:, 1] + n[:, 1] * .15); F, mine = m.floor(S + n * .3, G + 1.7); out = []; O = S + n * .9
    def look(z, sel=slice(None), key="solid"): t, k = m.rays(np.c_[O[sel, :2], np.broadcast_to(z, len(O))[sel] if np.ndim(z) else np.full(len(O[sel]), z)], -n[sel], 1.35, key); return t, k
    free = ~(mine & (F > G + .04)); t0, k0 = look(np.where(free, G - .28, F + .05)); bad = k0 < 0; hang = np.full(len(S), np.nan)
    if bad.any():
        for dz in (.7, .5, .35, .2, .1, .03, -.05, -.12, -.2):
            t, k = look(np.where(free, G, F) + dz); hang = np.where(bad & (k >= 0), dz, hang)
    side = np.round(np.degrees(np.arctan2(n[:, 0], n[:, 1])) / 6).astype(int) % 60; off = np.round((S * n).sum(1) / .6).astype(int)
    for key in {(a, b) for a, b in zip(side[bad].tolist(), off[bad].tolist())}:
        r = np.flatnonzero(bad & (side == key[0]) & (off == key[1])); r = r[np.isfinite(hang[r])]
        if len(r) == 0: continue
        i = r[np.argmax(hang[r])]; v = float(hang[i]); lng = len(r) * s
        if v <= -.05 and lng < 1.0: continue
        txt = f"wall ends {v:.2f} m above {'the ground' if free[i] else 'the floor in front'}" if v > 0 else f"wall reaches only {-v:.2f} m into the ground"
        out.append(Finding(rule=7, text=f"{txt}, about {lng:.0f} m long", x=float(S[i, 0]), y=float(S[i, 1]), z=float(G[i] + v), side=_side(n[i]), size=max(v + .3, 0) * 3, n=lng))
    # plinth: something in front of the wall, or another material, at its foot
    r = np.flatnonzero(free & ~bad)
    if len(r) > 6 and m.windows is None:
        a, ka = look(G + .16, r, "wall"); b, kb = look(G + 1.35, r, "wall"); ok = (ka >= 0) & (kb >= 0); r, a, ka, b, kb = (v[ok] for v in (r, a, ka, b, kb)); has = (a < b - .012) | (m.mat[ka] != m.mat[kb]); miss = len(r) and 1 - has.mean()
        if len(r) and miss > .35: out.append(Finding(rule=8, note=True, text=f"no plinth on {miss * 100:.0f} % of {len(r) * s:.0f} m of wall", x=float(S[r[0], 0]), y=float(S[r[0], 1]), z=float(G[r[0]]), side=_side(n[r[np.argmin(has)]]), size=.1, n=1))
        # top edge of the plinth, by bisection between the lower and the upper look of the wall
        r, b, kb = r[has], b[has], kb[has]
        if len(r) > 6:
            lo, hi = np.full(len(r), .16), np.full(len(r), 1.35)
            for _ in range(8): mid = (lo + hi) / 2; t, k = m.rays(np.c_[O[r, :2], G[r] + mid], -n[r], 1.35, "wall"); up = (k >= 0) & (np.abs(t - b) < .008) & (m.mat[k] == m.mat[kb]); lo, hi = np.where(up, lo, mid), np.where(up, mid, hi)
            top = G[r] + hi
            for key in set(zip(side[r].tolist(), off[r].tolist())):
                q = np.flatnonzero((side[r] == key[0]) & (off[r] == key[1]))
                if len(q) < 6: continue
                u = S[r[q]] @ np.array([-n[r[q[0]], 1], n[r[q[0]], 0], 0]); o = np.argsort(u); du, dz = np.diff(u[o]), np.diff(top[q[o]]); sl = (np.abs(dz) > .006) & (np.abs(dz) < .12) & (du < .9)
                if sl.sum() * s > 3 and sl.mean() > .4: i = r[q[0]]; out.append(Finding(rule=8, note=False, text=f"top edge of the plinth slopes over {sl.sum() * s:.0f} m (it should step down in jumps)", x=float(S[i, 0]), y=float(S[i, 1]), z=float(top[q[0]]), side=_side(n[i]), size=.3, n=1))
    return out


@functools.lru_cache(4)
def _paths(x0, y0, x1, y1, r):
    """Paving of the map near a building, without crumbs smaller than 12 m²."""
    from scipy import ndimage as ndi
    X, Y = np.meshgrid(np.arange(x0, x1, r) + r / 2, np.arange(y0, y1, r) + r / 2); P = world().paved(X, Y); L, n = ndi.label(P); a = np.bincount(L.ravel()); return X, Y, P & (a[L] * r * r > 12)


def way(m, p, e, w, reach=22.0, r=.25):
    """The easiest walk from a door to a path of the map, over everything a foot can stand on: dict(found, lawn: metres over grass, jump: highest step on the way, at: its distance from the door, d: metres walked)."""
    import heapq
    n = int(2 * reach / r); c = np.round(p[:2] / r) * r; X, Y, path = _paths(round(c[0] - reach, 2), round(c[1] - reach, 2), round(c[0] + reach, 2), round(c[1] + reach, 2), r); X, Y, path = X[:n, :n], Y[:n, :n], path[:n, :n]; P = np.c_[X.ravel(), Y.ravel()]
    F, mine = m.floor(P, p[2] + .5); F, mine = F.reshape(X.shape), mine.reshape(X.shape); pav = mine | world().paved(X, Y); G = world().ground(X, Y); path = path & ~(mine & (F > G + .25))
    def free(axis):  # may one pass from a cell to the next one (+x or +y) at knee and chest height?
        d = np.array([1.0, 0, 0] if axis == 1 else [0, 1.0, 0]); f = np.ones(X.shape, bool)
        for hh in (.45, 1.2): t, _ = m.rays(np.c_[P, F.ravel() + hh], d, r, "solid"); f &= (t >= r - 1e-9).reshape(X.shape)
        return f
    fx, fy = free(1), free(0); st = p[:2] + e[:2] * .45; i, j = int((st[1] - Y[0, 0]) / r + .5), int((st[0] - X[0, 0]) / r + .5); S = X.shape[1]; cost = np.full(X.size, np.inf); prev = np.full(X.size, -1); s0 = i * S + j; cost[s0] = 0; Q = [(0.0, 0.0, s0)]
    fx, fy, FF, pv, ph = fx.ravel().tolist(), fy.ravel().tolist(), F.ravel().tolist(), pav.ravel().tolist(), path.ravel().tolist()
    while Q:
        k, d, c = heapq.heappop(Q)
        if k > cost[c] + 1e-9: continue
        if ph[c] and d > .6:  # arrived: how much of it was grass, and what was the highest jump?
            t = [c]
            while prev[t[-1]] >= 0: t.append(int(prev[t[-1]]))
            t = np.array(t[::-1]); z = F.ravel()[t]; dz = np.diff(z); i = int(np.argmax(np.abs(dz))); return dict(found=True, lawn=float((~pav.ravel()[t]).sum() * r), jump=float(dz[i]), at=(i + 1) * r + .3, d=d)
        i, j = divmod(c, S)
        for n2, ok in ((c + 1, j + 1 < S and fx[c]), (c - 1, j > 0 and fx[c - 1]), (c + S, i + 1 < X.shape[0] and fy[c]), (c - S, i > 0 and fy[c - S])):
            if not ok: continue
            dz = abs(FF[n2] - FF[c]); q = k + (.02 * r if pv[n2] else r) + (0 if dz < .21 else 6 + 40 * dz)
            if q < cost[n2] - 1e-9: cost[n2] = q; prev[n2] = c; heapq.heappush(Q, (q, d + r, n2))
    return dict(found=False)


def doors(m):
    W = world(); out = []
    for p, e, w, d in m.doors:
        t = np.array([-e[1], e[0], 0.0]); side = _side(e); loc = dict(x=float(p[0]), y=float(p[1]), z=float(p[2]), side=side, n=1); D = np.array([.35, .6, .9, 1.2, 1.5]); L = np.array([-.38, 0, .38]) * w; Q = np.array([p + e * a + t * b for a in D for b in L]); g0 = W.ground(p[0] + e[0] * .5, p[1] + e[1] * .5)
        if p[2] > g0 + 7: continue  # a balcony or roof door
        F, mine = m.floor(Q, p[2] + .5); F = F.reshape(5, 3); s = float(F[0, np.argmax(np.abs(F[0] - p[2]))] - p[2])
        if abs(s) > .05: out.append(Finding(rule=11, text=f"the {'ground' if not mine[1] else 'floor'} outside is {abs(s):.2f} m {'below' if s < 0 else 'above'} the threshold", size=abs(s) * 2, **loc))
        dv = np.abs(F - F[0, 1]).max(1); deep = D[dv > .06]
        if abs(s) <= .3 and len(deep) and deep[0] <= 1.2: out.append(Finding(rule=11, text=f"landing is level for only {deep[0] - .25:.1f} m ({dv[D == deep[0]][0] * 100:.0f} cm at {deep[0]:.1f} m)", size=float(min(dv.max(), 1)), **loc))
        O = np.array([p + e * .30 + t * b + [0, 0, z] for b in L * .8 for z in (.9, 1.5)]); h, k = m.rays(O, e, 1.3, "solid")
        if (h < 1.29).any(): i = int(np.argmin(h)); out.append(Finding(rule=14, text=f"{MATS[int(m.mat[k[i]])]['name']} stands {h[i] + .3:.1f} m in front of the door", size=1.3 - float(h[i]), **loc))
        h, k = m.rays(O, -e, .6, "all"); hid = (k >= 0) & np.isin(m.kind[k], (1, 3)) & ((m.N[k] * e).sum(1) > .5) & ~np.array([MATS[int(q)]["name"].startswith("metal") for q in m.mat[k]])  # what one sees first when one stands before the door
        if hid.sum() > 3: i = int(np.flatnonzero(hid)[0]); out.append(Finding(rule=14, text=f"a wall ({MATS[int(m.mat[k[i]])]['name']}) covers the door", size=2, **loc))
        c = p + e * 1.1; q = W.trees[np.abs(W.trees[:, :2] - c[:2]).max(1) < 3]; dist = np.linalg.norm(q[:, :2] - c[:2], axis=1) - q[:, 2] if len(q) else np.zeros(0)
        if len(dist) and dist.min() < .7: out.append(Finding(rule=12, text="a tree stands in front of the door", size=1, **loc))
        dist = np.linalg.norm(W.pxy - c[:2], axis=1); i = int(np.argmin(dist))
        if dist[i] < .9: out.append(Finding(rule=12, text=f"{W.props[i][2]} stands in front of the door", size=.8, **loc))
        r = way(m, p, e, w)
        if not r["found"]: out.append(Finding(rule=12, text="no way on foot from this door to a path within 22 m", size=2, **loc))
        else:
            z = r["jump"]
            if abs(z) >= .21: out.append(Finding(rule=11, text=f"the easiest way out has a jump of {abs(z):.2f} m {'down' if z < 0 else 'up'}, {r['at']:.1f} m from the door", size=min(.5 + abs(z) * 2, 2), **loc))
            if r["lawn"] > .8: out.append(Finding(rule=12, text=f"{r['lawn']:.1f} m of {GROUND[int(W.cls(*(p + e * .8)[:2]))]} on the way from the door to the next paving", size=min(r["lawn"] / 4, 1.5), **loc))
    if not m.doors and not (m.exits and np.prod(np.ptp(m.V.reshape(-1, 3)[:, :2], axis=0)) < 200): c = m.V.mean((0, 1)); out.append(Finding(rule=12, text="the building has no door", x=float(c[0]), y=float(c[1]), z=float(c[2]), side=0.0, size=2, n=1))
    return out


def check(name):
    """All findings of a building, worst first. name: slug, OSM id or a Model."""
    m = name if isinstance(name, Model) else Model.load(name); W = world(); W.pits = [(shapely.Polygon(q["ring"]), q["z"]) for q in m.meta.get("pits", [])]; W.walks = shapely.union_all([shapely.Polygon(r).buffer(0) for r in m.meta.get("paving", []) if len(r) > 2]) if m.meta.get("paving") else None
    F = windows(m) + walls(m) + doors(m); W.pits, W.walks = (), None
    for f in F:
        f["u"], f["v"] = m.local((f.x, f.y))
        for o in m.meta.get("foot", []):
            if o["rule"] == f.rule and (o.get("x") is None or np.hypot(f["u"] - o["x"], f["v"] - o["y"]) <= o.get("r", 3)): f["ok"] = o["why"]
    return sorted(F, key=lambda f: (bool(f.get("ok")), bool(f.note), -f["size"])), m


def picture(m, F, f):
    """Plan of the building with paving, doors and findings."""
    import cv2
    c = m.V[:, :, :2].reshape(-1, 2); lo, hi = c.min(0) - 9, c.max(0) + 9; s = min(1500 / (hi - lo).max(), 24); sz = ((hi - lo) * s).astype(int); X, Y = np.meshgrid(lo[0] + (np.arange(sz[0]) + .5) / s, hi[1] - (np.arange(sz[1]) + .5) / s); W = world()
    pal = np.array([(96, 160, 110), (190, 190, 190), (110, 130, 190), (120, 120, 120), (80, 110, 150), (90, 130, 110), (170, 170, 180), (200, 200, 205)] + [(150, 170, 150)] * 248, np.uint8); I = pal[W.cls(X, Y)]; g = W.ground(X, Y); I = np.where((np.abs(g / .5 - np.round(g / .5)) < .012)[..., None], I * .8, I).astype(np.uint8)
    px = lambda p: tuple(int(v) for v in np.round([(p[0] - lo[0]) * s, (hi[1] - p[1]) * s])); base = W.ground(m.V[:, :, 0].mean(1), m.V[:, :, 1].mean(1))
    for k, col in ((m.up & (m.V[:, :, 2].min(1) < base + 2.5), (215, 225, 235)), ((np.abs(m.N[:, 2]) < .2) & (m.V[:, :, 2].min(1) < base + 1.5) & (m.kind == 1), (40, 40, 60)), ((np.abs(m.N[:, 2]) < .2) & (m.V[:, :, 2].min(1) < base + 3) & (m.kind == 2), (200, 120, 30))):
        for t in m.V[k]: q = np.array([px(p) for p in t], np.int32); cv2.fillConvexPoly(I, q, col) if col[0] > 210 else cv2.polylines(I, [q], True, col, 1, cv2.LINE_AA)
    for p, e, w, _ in m.doors: cv2.arrowedLine(I, px(p), px(p + e * 1.5), (0, 160, 0), 2, cv2.LINE_AA, tipLength=.4)
    for i, q in enumerate(F, 1): p = px((q.x, q.y)); col = (120, 120, 120) if q.get("ok") or q.note else (30, 30, 230); cv2.circle(I, p, 6, col, 2, cv2.LINE_AA); cv2.putText(I, str(i), (p[0] + 7, p[1] - 5), 0, .5, col, 1, cv2.LINE_AA)
    os.makedirs(os.path.dirname(f), exist_ok=True); cv2.imwrite(f, I, [1, 90]); return f


def show(name, pic=False):
    t = time.time(); F, m = check(name); own = m.windows is None; bad = [f for f in F if not f.note and not f.get("ok")]
    print(f"{m.meta.get('slug') or m.meta.get('id')} ({'finished' if own else 'stand-in'}): {len(bad)} to fix, {sum(bool(f.note) for f in F)} notes, {sum(bool(f.get('ok')) for f in F)} explained; {len(m.doors)} doors  [{time.time() - t:.1f} s]")
    for i, f in enumerate(F, 1): print(f"{i:4d}  rule {f.rule:2d}  {WIND[int(f.side / 22.5 + .5) % 16]:3s} x {f['u']:7.2f} y {f['v']:7.2f} z {f.z - m.meta.get('datum', 0):6.2f}   {f.text}" + (f"   OK: {f['ok']}" if f.get("ok") else "   (note)" if f.note else ""))
    if pic: print(picture(m, F, os.path.join(ROOT, ".cache", "shots", str(m.meta.get("slug") or name).replace("/", "-"), "foot.jpg")))
    return bad


def _one(name):
    try: F, m = check(name)
    except (Exception, SystemExit) as e: return name, None, str(e)[:120], 0
    return name, [dict(f) for f in F if not f.note and not f.get("ok")], m.meta.get("name") or "", len(m.doors)


def everything(done=False):
    from multiprocessing import Pool
    os.environ.setdefault("NUMBA_NUM_THREADS", "2"); names, taken = [], set()
    for p in sorted(glob.glob(os.path.join(OUT, "index", "*.json"))):
        q = json.load(open(p, encoding="utf8"))
        if not q["slug"].startswith("_") and os.path.exists(os.path.join(OUT, q["slug"] + ".npz")): names.append(q["slug"]); taken |= set(q.get("osm", []))
    fin = len(names); d = None if done else _stand(); names += [m["id"] for m in d["meta"] if m.get("core") and m["id"] not in taken] if d else []
    with Pool(min(10, os.cpu_count() or 4)) as pool: R = pool.map(_one, names, chunksize=1 if done else 4)
    tot = {}; clean = 0
    for i, (n, F, nm, nd) in enumerate(R):
        if i == 0: print("finished buildings"); print("rule " + " ".join(f"{r:>4d}" for r in RULE), "  building")
        if i == fin: print(f"stand-ins with findings, of {len(R) - fin}")
        if F is None: print(f"  could not be read: {n}: {nm}"); continue
        c = {r: sum(f["rule"] == r for f in F) for r in RULE}; clean += not F
        for r, v in c.items(): tot[r] = tot.get(r, 0) + v
        if F or i < fin: print("     " + " ".join(f"{v or '.':>4}" for v in c.values()), f"  {n}  {nm}  ({nd} doors)")
    print(f"total of {len(R)} buildings: {clean} without findings; " + ", ".join(f"rule {r} ({RULE[r]}) {v}" for r, v in tot.items()))


if __name__ == "__main__":
    a = [v for v in sys.argv[1:] if not v.startswith("--")]
    if "--all" in sys.argv: everything("--done" in sys.argv)
    elif not a: sys.exit(__doc__)
    else: sys.exit(1 if sum(len(show(n, "--pic" in sys.argv)) for n in a) else 0)
