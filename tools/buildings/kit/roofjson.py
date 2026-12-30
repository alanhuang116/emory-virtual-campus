"""Devices on a roof without touching the script of the building: tools/buildings/roofs/<slug>.json.

Building.save() calls place() as soon as walls and roofs have become triangles and before anything is baked. First the wrong old boxes named in the file are taken away and roofs get the
roofing they really have, then every device of the file is set down on the roof as it is drawn, checked, and handed to the levels of detail as far as the allowance of the building goes. docs/buildings/ROOFS.md explains the file.
EMORY_ROOFS=0 in the environment leaves the file out (pictures of "before"); EMORY_ROOFS=<folder> reads the files of another folder."""
from __future__ import annotations
import difflib, json, os
import numpy as np
from . import bake
from .mesh import ALL, GLASS, MAT, MAT_NAME, ROOT, WHERE, Geo, Part, mat_id
from .roofscape import KINDS, _boxes, _path3, lying, stuff

FOLDER = os.path.join(ROOT, "tools", "buildings", "roofs")
#: triangles that a roof may add: near, middle, far, shadow proxy; for ordinary buildings and for large ones (hospital, laboratories)
ALLOW = {False: (6000, 900, 60, 240), True: (14000, 2000, 120, 600)}; LARGE = 2200.0  # m2 of plan from which on a building counts as large
#: a remove rule without a material takes only pieces made mostly of these
OLD = "hvac hvac_tan louver metal_panel_light metal_panel_dark aluminium galvanized paint_white paint_cream paint_grey paint_black paint_charcoal sign_dark shadow_void metal_taupe metal_pewter zinc_panel bronze_dark roof_metal metal_seam_white glass_frosted".split()
DEVICE = {MAT[m] for m in ("hvac", "hvac_tan", "louver", "galvanized", "aluminium", "fan", "coil") if m in MAT}  # tops made of these are machines and not roofs
COMMON = {"tint", "seed", "far", "solid", "shadow", "lod"}; PLACE = {"kind", "x", "y", "z", "level", "up", "rot", "repeat", "seen", "note", "path", "ok"}
FLAT = {"patch", "stain", "ghost", "walkway", "drain", "lightning", "parapet", "pipes", "gas_pipe", "duct", "cable_tray", "screen", "platform", "guard_rail", "scupper", "roof_door", "ladder", "crossover", "sleepers"}  # may touch or cross other devices


class RoofError(ValueError):
    """Something in the file cannot be done; the build stops rather than spoil the house."""


class Top:
    """The drawn building seen from straight above: height, slope and material under plan points."""

    def __init__(self, b, l=0):
        P, N, T, E, I = b.geo[l].arrays(); t = P[I]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); self.n = n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]; self.m = E[I[:, 0], 0]; self.e = E[I[:, 0], 1]; self.R = bake.Rays(t); self.z = float(P[:, 2].max()) + 5; self.lo, self.hi = P[:, :2].min(0), P[:, :2].max(0)

    def __call__(self, q):
        """Heights (nan where there is nothing) and numbers of the triangles (-1)."""
        q = np.atleast_2d(np.asarray(q, float))[:, :2]; O = np.c_[q, np.full(len(q), self.z)]; d, i = self.R.cast(O, np.broadcast_to([0, 0, -1.0], O.shape).copy(), self.z + 200); return np.where(i >= 0, self.z - d, np.nan), i

    def grad(self, i): n = self.n[i]; return np.zeros(2) if i < 0 or n[2] < .2 else -n[:2] / n[2]
    def wall(self, p, d, far): D = np.atleast_2d(np.r_[d, 0.0]); t, i = self.R.cast(np.atleast_2d(p), D, far); return float(t[0]) if i[0] >= 0 else None


def _pieces(g):
    """The pieces of a level one by one, their indices counted from 0."""
    k = 0
    for P, N, T, E, I in zip(g.P, g.N, g.T, g.E, g.I): yield P, N, T, E, I - k; k += len(P)


def _turn(rot): a = np.radians(rot); return np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])


# ---------------------------------------------------------------------------------------------- taking away
def _thing(b, c, want):
    """The device that stands at a point: the largest small piece that covers it from above, and all pieces that touch it. Returns the box round it as (middle, w, d, rot, lowest, highest) or None."""
    from shapely.geometry import MultiPoint
    L = [(P, int(np.bincount(E[I[:, 0], 0]).argmax()), I) for P, N, T, E, I in _pieces(b.geo[0]) if len(I)]; S = [np.ptp(P[:, :2], 0) for P, _, _ in L]; ok = [m in want and s.max() <= 14 and np.prod(s) <= 80 for (P, m, _), s in zip(L, S)]; best = None
    for k, (P, m, I) in enumerate(L):
        if not ok[k] or np.prod(S[k]) < .02 or (P[:, :2].min(0) > c).any() or (P[:, :2].max(0) < c).any(): continue
        t = P[I][..., :2]; e = np.roll(t, -1, 1) - t; s = e[..., 0] * (c[1] - t[..., 1]) - e[..., 1] * (c[0] - t[..., 0])
        if ((s >= -1e-9).all(1) | (s <= 1e-9).all(1)).any() and (best is None or np.prod(S[k]) > np.prod(S[best])): best = k
    if best is None: return None
    lo, hi = np.array([P.min(0) for P, _, _ in L]), np.array([P.max(0) for P, _, _ in L]); small = np.array(ok); use = np.zeros(len(L), bool); use[best] = True; floor = lo[best, 2] - .6; new = [best]
    while new:
        k = new.pop(); near = small & ~use & (lo <= hi[k] + .04).all(1) & (hi >= lo[k] - .04).all(1) & (lo[:, 2] >= floor); use |= near; new += np.flatnonzero(near).tolist()
    r = np.array(MultiPoint(L[best][0][:, :2]).minimum_rotated_rectangle.exterior.coords) if np.prod(S[best]) else None; e = r[1] - r[0]; rot = float(np.degrees(np.arctan2(e[1], e[0]))); R = _turn(rot); Q = np.vstack([L[k][0] for k in np.flatnonzero(use)]); u = Q[:, :2] @ R.T; a, z = u.min(0), u.max(0)
    return (a + z) / 2 @ R, *(z - a), rot, float(Q[:, 2].min()), float(Q[:, 2].max())


def _remove(b, q, where):
    """Take the old pieces inside a box, or the one device that stands at a point, away from all levels. Only small pieces that stand on a roof are taken; if the roof under them is missing afterwards, or nothing fits, the build stops."""
    bad = set(q) - {"x", "y", "w", "d", "r", "rot", "mat", "z", "big", "most"}
    if bad or "x" not in q or "y" not in q: raise RoofError(f"{where}: remove needs x and y, and w and d (or r) for a box; unknown: {sorted(bad)}")
    if not {"w", "r"} & set(q):
        m = q.get("mat"); t = _thing(b, np.array([q["x"], q["y"]], float), {mat_id(v) for v in ([m] if isinstance(m, str) else m)} if m else {MAT[v] for v in OLD if v in MAT})
        if t: q = {**q, "x": t[0][0], "y": t[0][1], "w": t[1], "d": t[2], "rot": t[3], "z": q.get("z") or (t[4] - .05, t[5] + .05)}
    w, d = (2 * q["r"],) * 2 if "r" in q else (q.get("w", 2.0), q.get("d", q.get("w", 2.0))); c = np.array([q["x"], q["y"]], float); R = _turn(q.get("rot", 0)); e = .06; lo, hi = q.get("z") or (-1e9, 1e9)
    mats = q.get("mat"); want = {mat_id(m) for m in ([mats] if isinstance(mats, str) else mats)} if mats else {MAT[m] for m in OLD if m in MAT}; size = lambda P: np.ptp((P[:, :2] - c) @ R.T, 0)
    def main(E, I): return int(np.bincount(E[I[:, 0], 0]).argmax())
    def fits(P, look=None):
        u = (P[:, :2] - c) @ R.T
        if not len(P) or np.abs(u[:, 0]).max() > w / 2 + e or np.abs(u[:, 1]).max() > d / 2 + e or P[:, 2].min() < lo or P[:, 2].max() > hi: return False
        return look is None or main(*look) in want
    hit = [(P, E, I) for P, N, T, E, I in _pieces(b.geo[0]) if fits(P, (E, I))]
    if not hit:
        near = sorted(((float(np.hypot(*((P[:, :2].min(0) + P[:, :2].max(0)) / 2 - c))), MAT_NAME[main(E, I)], np.round(np.ptp(P, 0), 2).tolist(), np.round((P.min(0) + P.max(0)) / 2, 2).tolist()) for P, N, T, E, I in _pieces(b.geo[0]) if len(I) and main(E, I) in want), key=lambda v: v[0])[:4]
        raise RoofError(f"{where}: nothing to remove inside {w:g} x {d:g} m at ({c[0]:g}, {c[1]:g})" + "".join(f"\n      {m} {s[0]:g} x {s[1]:g} x {s[2]:g} m, middle ({p[0]:g}, {p[1]:g}, {p[2]:g}), {dd:.1f} m away" for dd, m, s, p in near))
    big = [np.round(np.ptp(P, 0), 1).tolist() for P, _, _ in hit if size(P).max() > 14 or np.prod(size(P)) > 80]
    if big and not q.get("big"): raise RoofError(f"{where}: would take away a piece of {big[0]} m, too large for a device; draw the box closer, or add \"big\": true when it really is one")
    if len(hit) > q.get("most", 40): raise RoofError(f"{where}: {len(hit)} pieces inside the box; draw it closer or give \"most\"")
    low = min(P[:, 2].min() for P, _, _ in hit); top = max(P[:, 2].max() for P, _, _ in hit); old = [g for g in b.geo]; keep = []
    for g in b.geo:
        n = Geo(); [n.add(P, N, T, E, I) for P, N, T, E, I in _pieces(g) if not fits(P, (E, I))]; keep.append(n)
    b.geo = keep; P = np.vstack([p for p, _, _ in hit]); a, z = P[:, :2].min(0), P[:, :2].max(0); G = np.stack(np.meshgrid(np.linspace(a[0] + .02, z[0] - .02, 9), np.linspace(a[1] + .02, z[1] - .02, 9)), -1).reshape(-1, 2); h, i = Top(b)(G); g = b.ground(G[:, 0], G[:, 1])
    hole = np.isnan(h) | (h < low - .8) | (h < g + .5)
    if hole.mean() > .12: b.geo = old; raise RoofError(f"{where}: under this piece ({MAT_NAME[main(hit[0][1], hit[0][2])]}, {np.round(np.ptp(P, 0), 1).tolist()} m) there is no roof, so it is part of the house itself; nothing was removed")
    for k in (1, 2): n = Geo(); [n.add(P, N, T, E, I) for P, N, T, E, I in _pieces(b.exact[k]) if not fits(P, (E, I))]; b.exact[k] = n
    for name in ("col", "shd"): n = Geo(); [n.add(P, N, T, E, I) for P, N, T, E, I in _pieces(getattr(b, name)) if not (fits(P) and P[:, 2].min() > low - .6 and P[:, 2].max() < top + .6)]; setattr(b, name, n)
    return len(hit)


# ---------------------------------------------------------------------------------------------- another roofing
def _roofing(b, q, where):
    """Give the roof at a point another material or tint, at every level: all faces of its material that hang together with it, so also the membrane that is turned up at a parapet; with all: every face of that
    material that looks upward, anywhere on the building. Only the look changes, never the shape. Returns the name of the old material."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    bad = set(q) - {"x", "y", "mat", "tint", "all"}
    if bad or "x" not in q or "y" not in q or not {"mat", "tint"} & set(q): raise RoofError(f"{where}: roofing needs x, y and mat or tint or both (all: true for every roof of this material); unknown: {sorted(bad)}")
    new = mat_id(stuff(q["mat"])) if q.get("mat") else None; old = None
    for lst, l in ((b.geo, 0), (b.geo, 1), (b.geo, 2), (b.exact, 1), (b.exact, 2)):
        g = lst[l]
        if not g or not g.m: continue
        P, N, T, E, I = g.arrays(); t = P[I]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); up = n[:, 2] > .3 * np.linalg.norm(n, axis=1); m = E[I[:, 0], 0]; i = int(bake.Rays(t).cast(np.array([[q["x"], q["y"], t[..., 2].max() + 5]], float), np.array([[0, 0, -1.0]]), 500.0)[1][0])
        if old is None:
            if i < 0: raise RoofError(f"{where}: no roof at ({q['x']:g}, {q['y']:g})")
            old = int(m[i])
            if old in DEVICE or old in GLASS or not up[i]: raise RoofError(f"{where}: at ({q['x']:g}, {q['y']:g}) lies {MAT_NAME.get(old, '?')}, a machine, a wall or a window; name a free place of the roof")
        elif i < 0 or m[i] != old: continue  # this level has no roof of its own there
        same = np.flatnonzero(m == old)
        if q.get("all"): hit = same[up[same]]
        else: _, k = np.unique(np.round(t[same].reshape(-1, 3) * 500).astype(np.int64), axis=0, return_inverse=True); J = k.reshape(-1, 3); r = connected_components(coo_matrix((np.ones(2 * len(J), np.int8), (np.r_[J[:, 0], J[:, 0]], np.r_[J[:, 1], J[:, 2]])), shape=(int(J.max()) + 1,) * 2), directed=False)[1][J[:, 0]]; hit = same[r == r[np.searchsorted(same, i)]]
        use = np.zeros(len(P), bool); use[I[hit]] = True
        while True:  # corners shared with other faces take these along
            k = use[I].any(1) & ~use[I].all(1)
            if not k.any(): break
            use[I[k]] = True
        if new is not None: E[use, 0] = new
        if q.get("tint") is not None: E[use, 1] = int(q["tint"])
        h = Geo(); k = 0
        for v in _pieces(g): h.add(*v[:3], E[k:k + len(v[0])], v[4]); k += len(v[0])
        lst[l] = h
    return MAT_NAME.get(old, "?")


# ---------------------------------------------------------------------------------------------- setting down
def _extent(K, p):
    """Plan size and height of a device: (x0, x1, y0, y1, top)."""
    q = K.fill(dict(p)) if K.fill else p; B = K.solid(q) if K.solid else _boxes(q); B = [B] if len(B) and np.ndim(B[0]) == 0 else B
    if len(B): return min(v[0] for v in B), max(v[1] for v in B), min(v[2] for v in B), max(v[3] for v in B), max(v[5] for v in B)
    r = q.get("r"); w, d = q.get("w") or (2 * r if r else .3), q.get("d") or q.get("w") or (2 * r if r else .3); n = q.get("n"); h = q.get("h") or .1
    if isinstance(n, (list, tuple)): w, d = n[0] * (w + q.get("gap", 0)), n[1] * (d + q.get("gap", 0))
    return -w / 2, w / 2, -d / 2, d / 2, h


def _name(top, i): return MAT_NAME.get(int(top.m[i]), "?") if i >= 0 else "nothing"


def _draw(b, top, q, where, warn):
    """One device of the file in a part of its own that already has the coordinates of the building."""
    K = KINDS.get(q.get("kind"))
    if K is None: raise RoofError(f"{where}: unknown kind {q.get('kind')!r}, did you mean {difflib.get_close_matches(str(q.get('kind')), KINDS, 3)}?")
    if K.run:  # along a path z is what the device means by it, the height above the roof; the height of the roof itself would be level
        if "z" in K.params and q.get("z") is not None: q = {**q, "over": float(q["z"])}
        if (q.get("over") or 0) > 8: raise RoofError(f"{where}: z = {q['z']:g} of a path is the height above the roof, not above the datum; \"level\" gives the height of the surface it stands on")
        if q.get("z") is not None and "z" not in K.params: raise RoofError(f"{where}: {K.name} lies on the roof and has no z; \"level\" gives the height of the surface it stands on")
        q = {**q, "z": q.get("level")}
    elif "level" in q: raise RoofError(f"{where}: level is for things along a path, {K.name} takes z")
    p = {k: v for k, v in q.items() if k not in PLACE and k != "over"}
    if q.get("over") is not None: p["z"] = q["over"]
    bad = [k for k in p if k not in K.params and k not in COMMON]
    if bad: raise RoofError(f"{where}: {K.name} has no parameter {bad[0]!r}, only {sorted(K.params)}")
    p = {k: tuple(v) if isinstance(v, list) else v for k, v in p.items() if v is not None}
    if K.params.get("mat") == "roof_membrane" and "mat" not in p:  # patches, stains, drains lie on the roofing that is there, in its tint
        c0 = [q["x"], q["y"]] if "x" in q and "y" in q else (q.get("path") or [None])[0]; i0 = int(top(c0[:2])[1][0]) if c0 else -1
        if i0 >= 0 and abs(top.n[i0][2]) > .6: p["mat"] = _name(top, i0); p.setdefault("tint", int(np.clip(int(top.e[i0]) + ((40 + int(abs(q["x"] * 7919 + q["y"] * 104729)) % 40) * (1 if int(abs(q["x"] * 31 + q["y"] * 17)) % 3 else -1) if K.name in ("patch", "ghost") else 0), 20, 236)))
    if "lod" in p: p["lod"] = ALL if p["lod"] in (None, "all") else {"near": (0,), "mid": (0, 1), "middle": (0, 1)}[p["lod"]] if isinstance(p["lod"], str) else tuple(np.atleast_1d(p["lod"]).tolist())
    up = q.get("up")
    if isinstance(up, bool): p, up = ({**p, "up": up} if "up" in K.params else p), None              # "up": true belongs to the thing itself (a fan that blows upward), a number lifts it
    rot = float(q.get("rot") or 0); say = lambda t: warn.append(f"{where}: {t}"); t = Part(b._seed); z = q.get("z"); base = dict(far=p.pop("far", True), shadow=p.pop("shadow", True)); full = {**K.params, **{k: v for k, v in p.items() if k in K.params}}
    if K.run:
        path = q.get("path") or None
        if not path or len(path) < 2: raise RoofError(f"{where}: {K.name} needs a path of at least two points")
        P = np.array([v[:2] for v in path], float); o = P[0]; hz, hi = top(P)
        if "x" in q: raise RoofError(f"{where}: a path has its own coordinates, leave x and y out")
        if np.isnan(hz[0]) and z is None: raise RoofError(f"{where}: no roof under the first point of the path ({o[0]:g}, {o[1]:g})")
        z0 = float(z) if z is not None else float(hz[0]) + float(up or 0); rel = [(*(v[:2] - o), None if len(c) < 3 else c[2]) for v, c in zip(P, path)]; step = np.nanmax(np.abs(hz - hz[0])) if len(P) else 0; flat = {"walkway", "guard_rail", "screen", "parapet"}
        if K.name in flat and step > .3: say(f"the roof under it is not level (heights differ by {step:.2f} m); split it")
        if K.name not in flat and z is None and step > .12:  # every point stands on its own roof
            own = full.get("z"); own = (.4 + full.get("h", .6) / 2 if K.name == "duct" else 0.0) if own is None else own; rel = [(x, y, own + float(h - hz[0]) if c is None and not np.isnan(h) else c) for (x, y, c), h in zip(rel, hz)]
        rel = [v[:2] if v[2] is None else v for v in rel]; S = [P[i] + (P[i + 1] - P[i]) * f for i in range(len(P) - 1) for f in np.linspace(0, 1, max(2, int(np.hypot(*(P[i + 1] - P[i])) / .5) + 1))]; hs, ti = top(np.array(S))
        def floor(x, y, z0=z0): h = top([[x + o[0], y + o[1]]])[0][0]; return 0.0 if np.isnan(h) or not -3 < h - z0 < 1.5 else float(h) - z0
        lift = lambda c: (full.get("z") if full.get("z") is not None else .4 + (full.get("h") or 0) / 2) if K.name == "duct" else full.get("z") or 0.0
        if K.name in ("duct", "pipes", "cable_tray", "gas_pipe"):
            Q = _path3(rel, lift(0)); s = np.r_[0, np.cumsum(np.hypot(*np.diff(Q[:, :2], axis=0).T))]; at = np.array([np.linalg.norm(np.asarray(S) - (Q[i, :2] + o), axis=1).argmin() for i in range(len(Q))]); r = full.get("h", 0) / 2 if K.name == "duct" else full.get("r", .05)
            zz = np.interp(np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array(S), axis=0), axis=1))], s, Q[:, 2]) + z0 if s[-1] > 0 else np.full(len(S), z0); hit = np.flatnonzero(hs > zz + r * .5)
            hit = [j for j in hit if min(np.hypot(*(S[j] - v)) for v in P) > .45]
            if hit: j = hit[0]; say(f"runs through {_name(top, ti[j])} at ({S[j][0]:.1f}, {S[j][1]:.1f}), whose top is {hs[j] - zz[j]:.2f} m higher than the middle of the {K.name}")
        off = np.isnan(hs) | (hs < z0 - 1.6) if K.name != "scupper" else np.zeros(len(hs), bool)
        if off.any() and z is None and all(len(c) < 3 for c in path): j = int(np.flatnonzero(off)[0]); say(f"leaves the roof at ({S[j][0]:.1f}, {S[j][1]:.1f})")
        with t.at(o[0], o[1], z0): getattr(t, K.method)(rel, **{k: v for k, v in p.items()}, floor=floor, **base)
        L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum(); return dict(part=t, kind=K.name, plan=None, size=L * max(full.get("w") or .2, .2), z=(z0, z0 + (full.get("h") or 1)), where=where, spots=np.array(S))
    if "x" not in q or "y" not in q: raise RoofError(f"{where}: {K.name} needs x and y")
    c = np.array([q["x"], q["y"]], float); drop = 0.0; slope = (0.0, 0.0); tilt = None
    if K.name == "dormer":  # looks down the slope and wears the roofing round it
        i0 = int(top(c)[1][0]); gr = top.grad(i0); s = float(np.hypot(*gr))
        if s < .12: raise RoofError(f"{where}: a dormer needs a sloping roof, here it rises only {s * 100:.0f} cm per metre")
        rot = float(q["rot"]) if q.get("rot") is not None else float(np.degrees(np.arctan2(gr[1], gr[0]))) - 90; full["rise"] = p["rise"] = p.get("rise", s)
        if "mat" not in p: full["mat"] = p["mat"] = _name(top, i0); p.setdefault("cover", int(top.e[i0]))
    R = _turn(rot)
    if K.wall:
        foot, i = top(c + np.array([0, -.45]) @ R); z0 = float(z) if z is not None else float(foot[0]) + float(up or 0)
        if np.isnan(z0): raise RoofError(f"{where}: no roof in front of the wall at ({c[0]:g}, {c[1]:g})")
        d = np.array([0, 1.0]) @ R; far = top.wall([*(c - d * .7), z0 + min(1.0, .5 * (full.get("h") or 1))], d, 1.5)
        if far is None: say("no wall behind it")
        else: c = c + d * (far - .7)
        with t.at(c[0], c[1], z0, rot): getattr(t, K.method)(**p, **base)
        return dict(part=t, kind=K.name, plan=None, size=1.0, z=(z0, z0 + 2), where=where, spots=np.atleast_2d(c + np.array([0, -.45]) @ R))
    x0, x1, y0, y1, h = _extent(K, full); g = np.linspace(.02, .98, 7); G = np.stack(np.meshgrid(x0 + (x1 - x0) * g, y0 + (y1 - y0) * g), -1).reshape(-1, 2); X = c + G @ R; hz, ti = top(X); mid, mi = top(c); mid, mi = float(mid[0]), int(mi[0])
    med = float(np.nanmedian(hz)) if np.isfinite(hz).any() else np.nan
    if np.isnan(mid) or abs(mid - med) > .6: j = int(np.nanargmin(np.abs(hz - med))) if np.isfinite(med) else 0; mid, mi = med, int(ti[j]); ref = X[j]
    else: ref = c
    if np.isnan(mid):
        if z is None: raise RoofError(f"{where}: no roof at ({c[0]:g}, {c[1]:g})")
        mid = float(z); say("nothing under it")
    gr = top.grad(mi); steep = np.hypot(*gr); plane = mid + (X - ref) @ gr; here = mid + (c - ref) @ gr; dev = hz - plane; z0 = float(z) if z is not None else here + float(up or 0); low = np.isnan(hz) | (dev < -.6); high = dev > .15
    if z is not None and abs(z0 - here) > .2: say(f"{'hangs' if z0 > here else 'sinks'} {abs(z0 - here):.2f} m {'above' if z0 > here else 'into'} the roof, which is at z = {here:.2f} (z: null puts it down, up: 0.5 lifts it on purpose)")
    if low.mean() > .04 and K.name != "davit": say(f"{low.mean() * 100:.0f} % of it lies beyond the edge of the roof")
    if high.any() and K.name not in FLAT: j = int(np.nanargmax(np.where(high, dev, -1))); say(f"stands in {_name(top, ti[j])} at ({X[j][0]:.1f}, {X[j][1]:.1f}), {dev[j]:.2f} m higher than the roof beside it: a wall, a parapet or an old box that has to be removed")
    if mi >= 0 and (int(top.m[mi]) in GLASS or _name(top, mi).startswith("glass")) and K.name not in FLAT: say(f"stands on glass ({_name(top, mi)}): a skylight")
    if mi >= 0 and int(top.m[mi]) in DEVICE and z is None and K.name not in FLAT: say(f"stands on {_name(top, mi)}, the top of an old box or of another machine: take that away first (remove), or give z if it is meant")
    if here - float(b.ground(*c)) < 1.0 and z is None: say("stands on the ground, not on a roof")
    if K.lies and steep > .02:
        n = np.array([*(-gr @ R.T), 1.0]); n /= np.linalg.norm(n); tilt = (np.degrees(np.arctan2(-n[1], n[2])), np.degrees(np.arcsin(n[0])))
    elif steep > .01 or (dev[~low] < -.03).any(): slope = tuple(gr @ R.T); drop = max(0.0, float(here - np.nanmin(np.where(low, np.nan, hz))))
    with t.at(c[0], c[1], z0, rot, tilt=tilt): getattr(t, K.method)(**p, drop=min(drop, 2.0), slope=slope, **base)
    from shapely.geometry import Polygon
    lay = None
    if K.name in ("patch", "stain") and z is None and not up and steep < .15 and "lod" not in p:
        rr = np.random.default_rng(int(abs(c[0]) * 1009 + abs(c[1]) * 7919)).random(2); m = mat_id(p.get("mat") or K.params["mat"]); tint = p.get("tint", 128); lay = [[(c + P @ R, m, int(np.clip(tint + dt, 0, 255))) for P, dt in lying(K.name, full, rr, n)] for n in (True, False)]
    plan = None if K.name in FLAT else Polygon(c + np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]) @ R); return dict(part=t, kind=K.name, plan=plan, size=(x1 - x0) * (y1 - y0) + h * max(x1 - x0, y1 - y0), z=(z0, z0 + h), where=where, vol=(x1 - x0) * (y1 - y0) * h, h=h, lay=lay, spots=X)


def _lift(b, top, out):
    """Many scripts draw the flat roofs of the middle and far stage at the top of the parapet, a hand or half a metre higher than they are. What stands on them is raised by as much there, or low things would drown."""
    for l in (1, 2):
        g = b.geo[2 if l == 1 and b.thrift in (True, "one") else l]
        if not g or not g.m: continue
        T = Top(b, 2 if l == 1 and b.thrift in (True, "one") else l)
        for o in out:
            k = o["part"].geo[l]
            if not k.m: continue
            q = o["spots"]; h0, _ = top(q); h1, _ = T(q); d = (h1 - h0)[np.isfinite(h0) & np.isfinite(h1) & (np.abs(h0 - np.nanmedian(h0)) < .3)] if np.isfinite(h0).any() else np.zeros(0); d = float(np.median(d)) if len(d) else 0.0
            if not .03 < d < 1.0: continue
            n = Geo(); [n.add(P + (0, 0, d), N, T_, E, I) for P, N, T_, E, I in _pieces(k)]; o["part"].geo[l] = n


# ---------------------------------------------------------------------------------------------- shade on the roof itself
def _settle(b, top, plans, lay=()):
    """Shade is kept per corner, and a flat roof has corners only at its rim, where a parapet darkens them: then the whole roof is dark and dirty, and nothing on it seems to touch it. Large flat roofs
    therefore get lines of corners inside their rim and round the machines, so that it is dark at the foot of things and clean in the open. Nothing moves. Patches and stains (lay: number of the thing,
    then per level outlines with material and tint, and its height) become parts of the roof, because what lies a finger above a roof flickers from afar. Returns the triangles added per level and (thing, level) of those."""
    import shapely
    from shapely.geometry import MultiPolygon, Polygon
    from shapely.ops import unary_union
    add = [0, 0, 0]; done = set(); thrift = b.thrift in (True, "one"); solid = [p for p, h in plans if h > .5]
    LV = {0: (0,), 1: (1,), 2: (1, 2)}  # with thrift the middle stage is made from the far one
    def rings(poly): return [q for q in (poly.geoms if hasattr(poly, "geoms") else [poly]) if isinstance(q, Polygon) and q.area > .01]
    for l, room in ((0, 900), (2 if thrift else 1, 60 if thrift else 220)):
        g = b.geo[l]; L = list(_pieces(g)); todo = []
        for k, (P, N, T, E, I) in enumerate(L):
            if len(I) < 2 or np.ptp(P[:, :2], 0).min() < 4: continue
            t = P[I]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); a = n[:, 2] / 2
            if (n[:, 2] < .985 * np.linalg.norm(n, axis=1)).any() or a.sum() < 30: continue  # only pieces that are nothing but a flat roof
            A = np.c_[P[:, :2], np.ones(len(P))]; F, *_ = np.linalg.lstsq(A, np.c_[P[:, 2], T], rcond=None)
            if np.abs(A @ F - np.c_[P[:, 2], T]).max() > 4e-3 or (E[:, :3] != E[0, :3]).any() or np.abs(N - N[0]).max() > 1e-6: continue
            todo.append((float(a.sum()), k, F))
        for area, k, F in sorted(todo, reverse=True):
            P, N, T, E, I = L[k]; whole = unary_union(shapely.polygons(P[I][..., :2])).buffer(0)
            if abs(whole.area - area) > .02 * area: continue  # drawn twice or folded
            z = lambda q: np.c_[q, np.ones(len(q))] @ F[:, 0]; new = []; edge = np.array([c.interpolate(s).coords[0] for q in rings(whole.buffer(.12, join_style="mitre")) for c in (q.exterior, *q.interiors) for s in np.arange(.5, c.length, 1.0)]).reshape(-1, 2); h, _ = top(edge); wall = np.nanmean(np.nan_to_num(h, nan=-1e3) > z(edge) + .15) if len(edge) else 0
            if l == 0 or not thrift: S = [s for s in solid if whole.contains(s.centroid)]
            else: S = []
            if l: S = sorted((s for s in S if s.area > 3), key=lambda s: -s.area)[:10]
            zones, inner = [], whole
            for d in ((.6, 2.4) if l == 0 else (1.1,)) if wall > .08 else ():
                i = MultiPolygon(rings(inner.buffer(-d, join_style="mitre", mitre_limit=2).simplify(.12)))
                if i.area < 12: break
                zones.append(inner.difference(i)); inner = i
            if S:
                foot = unary_union([s.buffer(.02, join_style="mitre") for s in S]); near = unary_union([s.buffer(.6, join_style="mitre") for s in S]).simplify(.05)
                zones = [q for v in zones + [inner] for q in (v.difference(near), v.intersection(near).difference(foot), v.intersection(foot))]
            elif zones: zones.append(inner)
            inside = whole.buffer(-.03); here = [(i, q) for i, q, h0 in lay if not any((i, m) in done for m in LV[l]) and -.12 < z(q[1][0][0]).mean() - h0 < (1.0 if l else .12) and inside.contains(Polygon(q[min(l, 1)][0][0]))]  # this roof, not a floor under it; in the farther stages it may lie at the top of its parapet
            if not zones and not here: continue
            zones = [(v, None) for v in zones or [whole]]; base = sum(len(rings(v)) for v, _ in zones)
            for i, q in here:
                for pts, m, tint in q[min(l, 1)]: s = Polygon(pts); zones = [v for v in ((v.difference(s), e) for v, e in zones) if v[0].area > 1e-4] + [(s if len(here) == 1 else unary_union([v.intersection(s) for v, _ in zones]), (m, tint))]
            tris, own = [], []
            for v, e in zones:
                T1 = [np.array(t.exterior.coords)[:3] for q in rings(v) for t in shapely.constrained_delaunay_triangles(q).geoms if t.area > 1e-5]; tris += T1; own += [e] * len(T1)
            if not tris or abs(sum(abs(np.cross(t[1] - t[0], t[2] - t[0])) / 2 for t in tris) - whole.area) > .01 * whole.area: continue
            more = len(tris) - len(I)
            if add[l] + more > room: continue
            V = np.array(tris); V = np.where((np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]) < 0)[:, None, None], V[:, ::-1], V); key = np.array([(int(E[0, 0]), int(E[0, 1])) if e is None else e for e in own]); q, j = np.unique(np.c_[np.round(V.reshape(-1, 2), 5), np.repeat(key, 3, 0)], axis=0, return_inverse=True); W = np.c_[q[:, :2], np.ones(len(q))] @ F; add[l] += more; e = np.repeat(E[:1], len(q), 0); e[:, :2] = q[:, 2:].astype(e.dtype); done |= {(i, m) for i, _ in here for m in LV[l]}
            L[k] = (np.c_[q[:, :2], W[:, 0]], np.repeat(N[:1], len(q), 0), W[:, 1:], e, j.reshape(-1, 3))
        n = Geo(); [n.add(*v) for v in L]; b.geo[l] = n
    return add, done


def at(b, pts):
    """For the check: which things of the file lie at these places, as the end of a sentence."""
    W = getattr(b, "roof_where", []); hit = {}
    for p in np.asarray(pts, float).reshape(-1, 3) if W else ():
        for name, lo, hi in W:
            if (p > lo).all() and (p < hi).all(): hit[name] = hit.get(name, 0) + 1; break
    return "" if not hit else "\n      " + str(sum(hit.values())) + " of them at things of the roof file: " + ", ".join(f"{k} ({n})" for k, n in sorted(hit.items(), key=lambda v: -v[1])[:8])


def read(slug):
    """Contents of the file of a building: (dict of the whole file, list of things), or None."""
    e = os.environ.get("EMORY_ROOFS")
    if e == "0": return None
    f = os.path.join(e or FOLDER, slug + ".json")
    if not os.path.exists(f): return None
    try: q = json.load(open(f, encoding="utf8"))
    except ValueError as x: raise RoofError(f"{f}: {x}") from None
    q = {"things": q} if isinstance(q, list) else q; bad = set(q) - {"things", "note", "large", "slug"}
    if bad: raise RoofError(f"{f}: unknown entry {sorted(bad)[0]!r} (things, note, large)")
    return q, q.get("things", [])


def place(b):
    """Read the file of building b, if there is one, and draw what it says. Returns the triangles added per level and to the shadow proxy, and the warnings."""
    got = read(b.slug)
    if got is None: return (0, 0, 0, 0), []
    q, things = got; warn = []; name = f"roofs/{b.slug}.json"; gone = 0; skins = []
    for i, t in enumerate(things):
        if "remove" in t:
            bad = set(t) - {"remove", "seen", "note"}
            if bad: raise RoofError(f"{name} #{i + 1}: a remove entry has nothing beside it but seen and note, not {sorted(bad)}")
            gone += _remove(b, t["remove"], f"{name} #{i + 1}")
    for i, t in enumerate(things):
        if "roofing" in t:
            bad = set(t) - {"roofing", "seen", "note"}
            if bad: raise RoofError(f"{name} #{i + 1}: a roofing entry has nothing beside it but seen and note, not {sorted(bad)}")
            was = _roofing(b, t["roofing"], f"{name} #{i + 1}"); skins.append(f"{was} -> {t['roofing'].get('mat', was)}" + (f" tint {t['roofing']['tint']}" if "tint" in t["roofing"] else ""))
    top = Top(b); out = []; fine = 0
    for i, t in enumerate(things):
        if "remove" in t or "roofing" in t: continue
        n, dx, dy = t.get("repeat") or (1, 0, 0); before = len(warn)
        for j in range(int(n)): out.append(_draw(b, top, {**t, "x": t["x"] + j * dx, "y": t["y"] + j * dy} if "x" in t and "y" in t else {**t, "path": [[v[0] + j * dx, v[1] + j * dy, *v[2:]] for v in t["path"]]} if t.get("path") else t, f"{name} #{i + 1}" + (f".{j + 1}" if n > 1 else "") + f" {t.get('kind')}", warn))
        if t.get("ok"): fine += len(warn) - before; del warn[before:]  # somebody has looked at it and says in ok why it is right
    b.roof_where = [(o["where"].split("json ")[1], P.min(0) - .03, P.max(0) + .03) for o in out for P in [np.vstack(o["part"].geo[0].P)] if len(P)]
    solid = [o for o in out if o["plan"] is not None]
    if len(solid) > 1:
        from shapely import STRtree
        A, B = STRtree([o["plan"] for o in solid]).query([o["plan"] for o in solid], predicate="intersects")
        for i, j in zip(A, B):
            if i < j and solid[i]["plan"].intersection(solid[j]["plan"]).area > .04 and min(solid[i]["z"][1], solid[j]["z"][1]) - max(solid[i]["z"][0], solid[j]["z"][0]) > .1: warn.append(f"{solid[i]['where']} and {solid[j]['where'].split('json ')[1]} stand in each other")
    area = float(np.prod(top.hi - top.lo)); large = q.get("large", area > LARGE); allow = ALLOW[bool(large)]; add = [0, 0, 0, 0]; out.sort(key=lambda o: -o["size"]); one = b.thrift == "one"
    def give(src, dst, k):
        for v in _pieces(src): dst.add(*v)
        add[k] += src.m
    _lift(b, top, out); more, inlaid = _settle(b, top, [(o["plan"], o.get("h", 0)) for o in solid], [(i, o["lay"], o["z"][0]) for i, o in enumerate(out) if o.get("lay")]); near = b.geo[0]; mid = b.exact[1] if b.thrift is True else None if one else b.geo[1]; far = b.exact[2] if b.thrift else b.geo[2]; left = 0
    for i, o in enumerate(out):
        g = o["part"].geo
        for l in ALL:
            if (i, l) in inlaid: g[l] = Geo()
        give(g[0], near, 0); [b.col.add(*v) for v in _pieces(o["part"].col)]
        if WHERE is not None: c = WHERE.setdefault(f"{name}: {o['kind']}", [0, 0, 0]); c[0] += g[0].m; c[1] += g[1].m
        if mid is not None:
            if add[1] + g[1].m <= allow[1]: give(g[1], mid, 1)
            else: left += 1
        if one:  # the middle distance and the far one share a stage: the large things in their middle shape
            if add[2] + g[1].m <= 300: give(g[1], far, 2)
        elif add[2] + g[2].m <= allow[2]: give(g[2], far, 2)
    for o in sorted(out, key=lambda o: -o.get("vol", 0)):
        s = o["part"].shd
        if s.m and add[3] + s.m <= allow[3] and o.get("h", 1) > .7: give(s, b.shd, 3)
    b.roof_note = f", {more[0]} / {more[1]} / {more[2]} for the shade on the roofs"
    if left: warn.append(f"{name}: {left} of {len(out)} things have no middle stage, the allowance of {allow[1]} triangles is used up by larger ones")
    if add[0] > allow[0]: warn.append(f"{name}: {add[0]} triangles near, allowance {allow[0]}")
    b.roof_note = f"roof file: {len(out)} things" + (f", {fine} remarks answered with ok" if fine else "") + (f", {gone} old pieces removed" if gone else "") + (", roofing " + "; ".join(skins) if skins else "") + f", +{add[0]} / {add[1]} / {add[2]} triangles, shadow +{add[3]}" + b.roof_note; return (add[0] + more[0], add[1] + more[1] + (more[2] if b.thrift is True else 0), add[2] + more[2], add[3]), warn
