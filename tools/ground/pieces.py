"""Built pieces of the ground as real geometry: the outdoor stairs of stairs.py and the retaining walls of heights.py (barriers.pkl), made with the building kit, one small model for every 64 m of campus.

  .cache/tools/venv/Scripts/python.exe -X utf8 -W ignore -u tools/ground/pieces.py [--only stairs|walls] [--cell 07_12 ...]      (without -I; ground of the stage)

Output .cache/ground/pieces/ground-<column>_<row>.npz; publish.py moves them to .cache/buildings together with the ground that they belong to, and the packer of the buildings (tools/buildings/pack/pack.mjs) puts them into
the game with three levels of detail and their collision.  .cache/ground/pieces/ground_pieces.json: the OSM ways of the stairs that have their own rails (for tools/props/place.py).
What a wall looks like (granite, white or raw concrete, rubble) follows the walls that the photographs show near by: LOOKS.  Heights, lines and lengths are measured, facing, copings and railings are not."""
import argparse, glob, json, os, pickle, sys, time
from itertools import pairwise
import numpy as np, shapely
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from gcommon import *
sys.path.insert(0, os.path.join(ROOT, "tools", "buildings"))
import cut, drawn, edits, stairs as st, wishes
from kit import ALL, COARSE, FAR, FINE, MID, Building, Profile, building
from kit.mesh import earcut2, prism_mesh
def patient(a, b, own=os.replace):
    """Moves a finished file into place; on Windows that fails while another program is reading the old one."""
    for _ in range(40):
        try: return own(a, b)
        except PermissionError: time.sleep(.25)
    return own(a, b)


os.replace = patient
CELL = 64.0; BLACK = "paint_black"; building.OUT = os.path.join(WORK, "pieces"); os.makedirs(os.path.join(building.OUT, "index"), exist_ok=True)
NOTE = "Stairs and retaining walls of the campus ground: lines, heights and number of steps are measured in the lidar or taken from the map; facing, copings, railings and side walls follow neighbouring walls on photographs"

# ---------------------------------------------------------------------------------------------- what walls and stairs are made of
GRANITE = dict(face="granite_ashlar", cap="cast_stone", cap_h=.08, over=.04, joints=0, weep=2.4, steps="step_stone"); RUBBLE = dict(face="rubble_stone", cap="rubble_stone", cap_h=.07, over=.02, joints=0, weep=0, steps="step_stone")
WHITE = dict(face="concrete_white", cap="concrete_white", cap_h=.06, over=.035, joints=5.5, weep=2.75, steps="step_concrete"); RAW = dict(face="concrete_stained", cap="concrete_smooth", cap_h=.06, over=.03, joints=6.0, weep=3.0, steps="step_concrete")
LOOKS = [  # first region that holds a place; campus metres
    (shapely.box(-286, -138, -255, -112), RAW),             # service court of the Oxford Road Building: edge of the dock (concrete is a guess, the lidar gives only its line and height)
    (shapely.box(114.5, -114.5, 123.5, -107.5), WHITE),     # sunken yard of the Rich Building, white like the house
    (shapely.box(100, 172, 160, 232), RAW),                 # loading yard behind Cox Hall
    (shapely.box(40, 130, 145, 215), WHITE),                # Cox Hall
    (shapely.box(-215, -125, 152, 192), GRANITE),           # Quad, ravine, Dickey Drive
    (shapely.box(-310, 120, -52, 335), WHITE),              # sports centre and its fields
    (shapely.box(195, -45, 302, 82), GRANITE),              # Hopkins and Thomas Hall
    (shapely.box(-95, 262, 196, 470), GRANITE),             # residence halls
    (shapely.box(180, 236, 302, 420), GRANITE),             # School of Medicine
    (shapely.box(305, 105, 470, 210), WHITE),               # Lowergate Drive and the clinic
    (shapely.box(130, -260, 330, -60), GRANITE),            # business school, Schwartz Center
]


def look(x, y, home=None, tall=0.):
    """What a wall or stair is made of; away from the regions above, walls up to 2.2 m are granite like most on the campus, higher ones concrete, and low concrete stays without the black streaks."""
    p = shapely.Point(x, y)
    if home is not None and home.contains(p): return RUBBLE
    q = next((q for g, q in LOOKS if g.contains(p)), RAW if tall > 2.2 else GRANITE); return dict(q, face="concrete_smooth", weep=0) if q is RAW and tall < 1.5 else q


# ---------------------------------------------------------------------------------------------- helpers
def stretch(s, lo, hi, want=None):
    """A line with few corners between two bounds: from every corner as far straight on as it goes, level if possible (or parallel to `want`).  Returns [(s, z)]."""
    n = len(s); w = np.zeros(n) if want is None else np.asarray(want, float); lo, hi = np.asarray(lo, float) - w, np.asarray(hi, float) - w; out = [(s[0], lo[0] + min(.05, (hi[0] - lo[0]) / 2))]; k = 0
    while k < n - 1:
        a, b = -1e9, 1e9; e = k; y0 = out[-1][1]
        for j in range(k + 1, n):
            d = s[j] - s[k]; p, q = max(a, (lo[j] - y0) / d), min(b, (hi[j] - y0) / d)
            if p > q: break
            a, b, e = p, q, j
        if e == k: e = k + 1; out.append((s[e], min(max(y0, lo[e]), hi[e])))
        else: out.append((s[e], y0 + min(max(0., a), b) * (s[e] - s[k])))
        k = e
    o = np.array(out); o[:, 1] += np.interp(o[:, 0], s, w)
    if want is None: return o
    k = np.unique(np.r_[o[:, 0], np.asarray(s)[thin_line(np.c_[s, w], .02)]]); base = np.interp(k, o[:, 0], o[:, 1] - np.interp(o[:, 0], s, w)); return np.c_[k, base + np.interp(k, s, w)]


def thin_line(p, tol):
    """Numbers of the points of a path [n,2] that matter (Douglas-Peucker)."""
    keep = np.zeros(len(p), bool); keep[[0, -1]] = True; todo = [(0, len(p) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2: continue
        d = p[b] - p[a]; l = d @ d; t = np.clip(((p[a + 1:b] - p[a]) @ d) / l, 0, 1) if l > 0 else np.zeros(b - a - 1); e = np.linalg.norm(p[a + 1:b] - p[a] - t[:, None] * d, axis=1); k = int(e.argmax())
        if e[k] > tol: keep[a + 1 + k] = True; todo += [(a, a + 1 + k), (a + 1 + k, b)]
    return np.flatnonzero(keep)


def sides(q):
    """Unit normals to the left of a path [n,2] at its points, lengthened at corners so that a parallel line keeps its distance."""
    d = np.diff(q, axis=0); d = d / np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]; a, b = np.vstack([d[:1], d]), np.vstack([d, d[-1:]]); m = np.c_[-(a[:, 1] + b[:, 1]), a[:, 0] + b[:, 0]]; return m * (2 / np.maximum((m * m).sum(1), 1.0))[:, None]


def runs(mask, gap=0, least=1):
    """[(first, last + 1)] of the stretches of True, holes of up to `gap` stations closed."""
    m = np.asarray(mask, bool); m = ndi.binary_closing(np.pad(m, gap + 1), np.ones(2 * (gap // 2) + 1)).astype(bool)[gap + 1:-gap - 1] | m if gap > 1 else m; lab, n = ndi.label(m); return [(int(i[0]), int(i[-1]) + 1) for i in (np.flatnonzero(lab == k) for k in range(1, n + 1)) if len(i) >= least]


# ---------------------------------------------------------------------------------------------- the model of one cell
class Piece(Building):
    """A model whose ground is the ground of the stage, with its steps."""
    G = None; TRI = None; TREE = None
    def ground(self, x, y):
        p = self.campus(np.c_[np.atleast_1d(x), np.atleast_1d(y)]); g = self.G.height(p[:, 0], p[:, 1]); return float(g[0]) if np.ndim(x) == 0 else g
    def _ground_tris(self, P, margin=3.0, step=1.0):
        q = np.unique(np.round(self.campus(P[:, :2]) / 1.5), axis=0) * 1.5; k = np.unique(np.concatenate([np.asarray(v, int) for v in self.TREE.query_ball_point(q, margin + .5)] + [np.zeros(0, int)])).astype(int); T = self.TRI[k]; c = T.mean(1, keepdims=True); m = T + (c - T) * 1e-3; z = self.G.height(m[..., 0].ravel(), m[..., 1].ravel()).reshape(-1, 3); return np.dstack([self.local(T.reshape(-1, 2)).reshape(-1, 3, 2), z])


def flat(b, g, z, mat, lod=ALL, collide=True, skirt=0.0):
    """Level paving over a plan polygon in campus metres."""
    for a in shapely.get_parts(g):
        if a.geom_type != "Polygon" or a.area < .003: continue
        r = b.local(np.array(shapely.geometry.polygon.orient(a, 1.0).exterior.coords)[:-1]); P = np.c_[r, np.full(len(r), z)]; b.poly(P, mat, lod=lod)
        if collide: b.collide(P, earcut2([r]))


def flight(p, w, n, rise, run, mat, below=.35):
    """n risers going down toward -y from the edge at y = 0, z = 0; without sides, which are hidden in walls or in the ground."""
    a = w / 2; T = -np.arange(n + 1) * rise; F = -np.arange(n) * run
    for l in ALL:
        if l == 2: p.quad((-a, F[-1] - run / 2, T[n]), (a, F[-1] - run / 2, T[n]), (a, 0, 0), (-a, 0, 0), mat, lod=(2,)); continue
        for k in range(n):
            lo = T[k + 1] - (below if k == n - 1 else 0); y = F[k]
            if l == 0: p.sweep([(-a, y), (a, y)], Profile(0, lo).to(0, T[k] - .045).to(.02, T[k] - .04).to(.02, T[k]).to(0, T[k]), mat, caps=False, lod=(0,), tol=(0, 0, 0), min_out=(0, 0, 0))
            else: p.quad((-a, y, lo), (a, y, lo), (a, y, T[k]), (-a, y, T[k]), mat, lod=(1,))
            if k < n - 1: p.quad((-a, F[k + 1], T[k + 1]), (a, F[k + 1], T[k + 1]), (a, y, T[k + 1]), (-a, y, T[k + 1]), mat, lod=(l,))
    p.collide_quad((-a, -n * run, T[n]), (a, -n * run, T[n]), (a, 0, 0), (-a, 0, 0))


def saw(p, w, n, rise, run, mat, below=.35):
    """The open sides of a low flight."""
    a = w / 2; T = -np.arange(n + 1) * rise; F = -np.arange(n) * run; o = np.array([(.02, T[-1] - below), (.02, 0)] + [q for k in range(n) for q in ((F[k], T[k]), (F[k], T[k + 1]))]); o[-1] = (F[-1], T[-1] - below)
    for s in (-1, 1): q = np.c_[np.full(len(o), s * a), o]; ccw = (np.roll(o[:, 1], -1) * o[:, 0] - np.roll(o[:, 0], -1) * o[:, 1]).sum() > 0; p.poly(q if ccw == (s > 0) else q[::-1], mat, lod=MID)


def wall(b, q, top, left, right, tl, tr, L, *, low=None, collide=True, joints=True, ends=(True, True), start=0.0):
    """Wall along the plan path q [n,2] (campus metres), its coping at the heights top [n].  left, right: how deep its faces go on both sides [n]; tl, tr: distance of these faces from the path.
    low: 'left' or 'right', the side from which one sees most of it (weep holes, joints)."""
    n = len(q); m = sides(q); A, B = b.local(q + m * tl), b.local(q - m * tr); S = start + np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; ch, zt = L["cap_h"], np.asarray(top, float); up = zt - ch; stain = L["face"] == "concrete_stained"; tall = float((zt - np.minimum(left, right)).max()) > .9
    for F, foot, sg in ((A, left, -1), (B, right, 1)):
        for i in range(n - 1):
            j = i + 1; f = np.array([foot[i], foot[j]]); u = np.array([up[i], up[j]]); mid = np.minimum(f + .75, u - .04); rows = [f, mid, u] if (u - f).min() > .95 else [f, u]
            for l in ((0,), (1,)):
                R = rows if l == (0,) else [f, u]
                for lo, hi in zip(R[:-1], R[1:]):
                    P = np.array([(*F[i], lo[0]), (*F[j], lo[1]), (*F[j], hi[1]), (*F[i], hi[0])]); v = P[:, 2] - (np.array([zt[i], zt[j], zt[j], zt[i]]) if stain else 0); uv = np.c_[np.array([S[i], S[j], S[j], S[i]]) * sg, v]; b.poly(P[::sg], L["face"], uv=uv[::sg], lod=l)
            if tall: P = np.array([(*F[i], f[0]), (*F[j], f[1]), (*F[j], zt[j]), (*F[i], zt[i])]); b.poly(P[::sg], L["face"], uv=np.c_[np.array([S[i], S[j], S[j], S[i]]) * sg, P[:, 2] - (zt[[i, j, j, i]] if stain else 0)][::sg], lod=FAR)
            if collide: P = np.array([(*F[i], f[0]), (*F[j], f[1]), (*F[j], zt[j]), (*F[i], zt[i])]); b.collide(P, [[0, 1, 2], [0, 2, 3]])
    for i, sg, real in ((0, 1, ends[0]), (n - 1, -1, ends[1])):
        if not real: continue
        lo = min(left[i], right[i]); P = np.array([(*A[i], lo), (*B[i], lo), (*B[i], up[i]), (*A[i], up[i])]); b.poly(P[::sg], L["face"], lod=MID)
        if collide: b.collide(np.array([(*A[i], lo), (*B[i], lo), (*B[i], zt[i]), (*A[i], zt[i])]), [[0, 1, 2], [0, 2, 3]])
    for i in range(n - 1):
        P = np.array([(*B[i], zt[i]), (*B[i + 1], zt[i + 1]), (*A[i + 1], zt[i + 1]), (*A[i], zt[i])])
        if collide: b.collide(P, [[0, 1, 2], [0, 2, 3]])
        if tall: b.poly(P, L["cap"], lod=FAR)
    o, c = L["over"], b.local(q); b.sweep(np.c_[c, up], Profile(-(tl + o), 0).to(tr + o, 0).to(tr + o, ch * .82).to(tr + o - .015, ch).to(-(tl + o) + .015, ch).to(-(tl + o), ch * .82).to(-(tl + o), 0), L["cap"], lod=MID, curve=30, min_out=(0, 0, 0), tol=(0, .03, .05), path_tol=(0, .03, .2))
    if not low or not joints: return
    F, foot, sg = (A, left, -1) if low == "left" else (B, right, 1)
    for i in range(n - 1):  # joints and weep holes sit on the face that shows
        l = S[i + 1] - S[i]; e = (F[i + 1] - F[i]) / max(np.hypot(*(F[i + 1] - F[i])), 1e-6) * sg; rot = float(np.degrees(np.arctan2(e[1], e[0]))); at = lambda s: (F[i] + (F[i + 1] - F[i]) * (s - S[i]) / l, foot[i] + (foot[i + 1] - foot[i]) * (s - S[i]) / l, up[i] + (up[i + 1] - up[i]) * (s - S[i]) / l)
        for step, kind in ((L["joints"], "joint"), (L["weep"], "weep")):
            if not step: continue
            for s in np.arange(np.ceil((S[i] + .15 - step * (.5 if kind == "weep" else 0)) / step) * step + step * (.5 if kind == "weep" else 0), S[i + 1] - .1, step):
                p, f, u = at(s)
                if u - f < (.55 if kind == "joint" else 1.15): continue
                with b.at(*p, 0, rot=rot) as k:
                    if kind == "joint": k.expansion_joint(f, u, w=.018)
                    else:
                        z = f + .3 + .18; t = np.arange(6) * np.pi / 3; k.poly(np.c_[np.cos(t) * .032, np.full(6, -.006), z + np.sin(t) * .032], "shadow_void", lod=FINE); k.quad((-.05, -.004, f), (.055, -.004, f), (.03, -.004, z), (-.03, -.004, z), L["face"], tint=88, lod=FINE)


def shade(b, q, z0, z1, t=.12):
    """Shadow proxy of a wall."""
    k = thin_line(q, .4)
    for i, j in zip(k[:-1], k[1:]): m = sides(q[[i, j]]); r = np.vstack([q[[i, j]] - m * t, (q[[i, j]] + m * t)[::-1]]); b.shadow(*prism_mesh(b.local(r), float(min(z0[i], z0[j])), float(min(z1[i], z1[j]))))


def pickets(b, q, z, h=1.02):
    """Black steel railing with upright bars on a wall."""
    b.handrail(np.c_[b.local(q), z], kind="pickets", h=h, mat=BLACK, post=1.9, spacing=.125, collide=True)


# ---------------------------------------------------------------------------------------------- stairs
def turns(A, F):
    """Landings on which the axis of a stair turns by more than 100 degrees: (end of the flight before, begin of the next one, inner side: 1 left, -1 right)."""
    d = np.diff(A, axis=0); S = np.cumsum(np.hypot(*d.T))[:-1]; h = np.degrees(np.arctan2(d[:, 1], d[:, 0])); t = (np.diff(h) + 180) % 360 - 180; out = []
    for f, g in zip(F, F[1:]):
        k = (S > f["s1"] - .05) & (S < g["s0"] + .05); a = t[k].sum() if k.any() else 0.
        if abs(a) > 100: out.append((f["s1"], g["s0"], int(np.sign(a))))
    return out


def between(a, b, gaps):
    """What is left of the stretch a ... b without the gaps."""
    out = []
    for p, q in sorted(gaps): out.append((a, p)); a = q
    return [*out, (a, b)]


def stair(b, o):
    A, w = np.asarray(o["axis"], float), o["w"]; G = b.G; P = lambda s, d=0.0: (lambda q, u: q + np.c_[-u[:, 1], u[:, 0]] * d)(*st.along(A, np.atleast_1d(s)))
    for u in o["units"]:
        F = u["flights"]; total = sum(f["n"] for f in F); mid = P((F[0]["s0"] + F[-1]["s1"]) / 2)[0]; L = look(*mid, tall=3. if o["mat"] == "concrete" else 0.); mat = L["steps"]; land = "walk_concrete" if mat == "step_concrete" else mat; walled = total > 3
        prev = F[0]["s0"]; zp = F[0]["z0"]; half = w / 2 + (.02 if walled else 0); bend = np.r_[0, np.cumsum(np.hypot(*np.diff(A, axis=0).T))]
        def sides_of(s0, s1, z):  # the open sides of the level parts of a low stair
            t = np.r_[s0, bend[(bend > s0 + .02) & (bend < s1 - .02)], s1]
            for e in (1, -1):
                q = b.local(P(t, e * half))
                for i in range(len(t) - 1): l, r = (q[i + 1], q[i])[::e]; b.poly(np.array([(*l, z - .35), (*r, z - .35), (*r, z), (*l, z)]), mat, lod=MID)
        for i, f in enumerate(F):
            up = 1 if f["z1"] > f["z0"] else -1; r = f["run"]; a, c = f["s0"] + r / 2, f["s1"] - r / 2; flat(b, st.outline(A, prev, a, half), zp, land if i else mat); None if walled else sides_of(prev, a, zp); prev, zp = c, f["z1"]; sb, sh = (a, c) if up > 0 else (c, a); pb, ph = P(sb)[0], P(sh)[0]; d = ph - pb if f["n"] > 1 else st.along(A, np.array([sh]))[1][0] * up; run = np.hypot(*d) / (f["n"] - 1) if f["n"] > 1 else r; d = d / np.hypot(*d); t = b.local(ph)
            with b.at(*t, max(f["z0"], f["z1"]), rot=float(np.degrees(np.arctan2(d[1], d[0]))) - 90) as k:
                flight(k, 2 * half, f["n"], f["rise"], run, mat)
                if not walled: saw(k, 2 * half, f["n"], f["rise"], run, mat)
        flat(b, st.outline(A, prev, F[-1]["s1"], half), zp, mat); None if walled else sides_of(prev, F[-1]["s1"], zp)
        for e, z, g in ((F[0]["s0"], F[0]["z0"], -1), (F[-1]["s1"], zp, 1)):  # face under the outer edge of the first and the last step: where the walk lies lower one must not look through under them
            l, r = b.local(P(e, half))[0], b.local(P(e, -half))[0]; q = np.array([(*r, z - .35), (*l, z - .35), (*l, z), (*r, z)]); b.poly(q[::g], mat, lod=MID)
        s = np.unique(np.r_[[f[k] for f in F for k in ("s0", "s1")], np.arange(F[0]["s0"], F[-1]["s1"], .25), np.clip(np.r_[0, np.cumsum(np.hypot(*np.diff(A, axis=0).T))], F[0]["s0"], F[-1]["s1"])]); s = s[np.r_[True, np.diff(s) > .02]]; z = st.ramp(o, s)
        if not walled: continue
        turn = turns(A, F); S_, Z_ = s, z  # where the stair turns back on its landing no wall and no rail may cross it
        for e in (1, -1):
            for a, c in between(S_[0], S_[-1], [q[:2] for q in turn if q[2] == e]):
                q = (S_ >= a - 1e-6) & (S_ <= c + 1e-6); s, z = S_[q], Z_[q]
                if len(s) < 3: continue
                out = ndi.median_filter(G.height(*P(s, e * (w / 2 + st.CHEEK + .22)).T), 5, mode="nearest"); lo = np.maximum(z + .17, out + .07); T = stretch(s, lo, lo + .10, z); k = T[:, 0]; k = np.unique(np.r_[k, [v for v in np.r_[0, np.cumsum(np.hypot(*np.diff(A, axis=0).T))] if s[0] < v < s[-1]]]); top = np.interp(k, T[:, 0], T[:, 1]); line = P(k, e * (w / 2 + st.CHEEK / 2)); zz, oo = np.interp(k, s, z), np.interp(k, s, ndi.minimum_filter1d(out, 5)); inner, outer = np.minimum(zz, oo) - .35, np.minimum(oo, zz) - .35; l, r = (outer, inner) if e > 0 else (inner, outer); C = dict(L, joints=0, weep=0, cap_h=.05, over=.025); wall(b, line, top, l, r, st.CHEEK / 2, st.CHEEK / 2, C)
                deep = np.abs(out - z)
                if deep.max() > .9: shade(b, line, np.minimum(zz, oo) - .2, top)
                for i, j in runs(deep > .68, 5, 5):  # a drop beside the steps, or down onto them
                    m = np.unique(np.r_[s[i], k[(k > s[i] + .2) & (k < s[j - 1] - .2)], s[j - 1]])
                    if m[-1] - m[0] > 1.0: pickets(b, P(m, e * (w / 2 + st.CHEEK / 2)), np.interp(m, k, top) - .01, 1.02 if (out - z)[i:j].mean() > 0 else .92)
        for e in ((1, -1) if w < 3.6 else (1, -1, 0)):
            for a, c in between(F[0]["s0"], F[-1]["s1"], [q[:2] for q in turn if q[2] != e]): rail(b, P, [f for f in F if f["s0"] > a - .01 and f["s1"] < c + .01], e * (w / 2 - .075), posts=True)


def rail(b, P, F, d, h=.9, r=.021, posts=True):
    """Handrail of round pipe along the flights of a stair, level over the landings, `d` metres left of the axis; its ends run on level and turn down."""
    L = []
    for f in F:
        up = 1 if f["z1"] > f["z0"] else -1; a, c = f["s0"] + f["run"] / 2, f["s1"] - f["run"] / 2; na, nc = (f["z0"] + f["rise"], f["z1"]) if up > 0 else (f["z0"], f["z1"] + f["rise"]); L += [(a, na), (c, nc)]  # height of the nosings at the first and the last riser
        if up > 0: L[-2:-2] = [(a - f["run"], f["z0"])]  # at the foot the rail goes on for one tread
        else: L += [(c + f["run"], f["z1"])]
    k = [L[0]]
    for q in L[1:]: k += [q] if q[0] > k[-1][0] + .05 else []
    s, z = np.array(k).T; z = z + h; s, z = np.r_[s[0] - .28, s, s[-1] + .28], np.r_[z[0], z, z[-1]]; q = np.c_[b.local(P(s, d)), z]; q = np.vstack([q[0] - [0, 0, .16], q, q[-1] - [0, 0, .16]]); b.pipe(q, r, BLACK, n=(8, 4, 0))
    for f in F:  # posts stand on the treads
        up = 1 if f["z1"] > f["z0"] else -1; n = f["n"]; m = max(1, int(round(n * f["run"] / 1.35))); ks = np.unique(np.rint(np.linspace(0, n, m + 1)).astype(int))
        for j in ks:
            t = f["s0"] + j * f["run"]; t = t - .12 if j == n and up < 0 else t; foot = f["z0"] + up * j * f["rise"]; p = b.local(P(t, d))[0]; head = float(np.interp(t, s, z)); b.pipe([(*p, foot - .04), (*p, head)], r * .92, BLACK, n=(6, 3, 0), caps=False)
            with b.at(*p, foot, lod=FINE) as c: c.revolve(Profile(r * 2.3, -.01).to(r * 2.2, .01).to(r, .014), BLACK, n=(6,), caps=False)
    e = b.local(P(s[1:-1], d)); [b._fence_collide(np.r_[e[i], z[i + 1] - h], np.r_[e[i + 1], z[i + 2] - h], h) for i in range(len(e) - 1)]


# ---------------------------------------------------------------------------------------------- walls
def modelled(grid=.25):
    """Plan raster of upright faces of finished building models near the ground (walls that they bring along): lowest and highest z."""
    n = int(SIZE / grid); lo, hi = np.full((n, n), 1e9, np.float32), np.full((n, n), -1e9, np.float32)
    for s, f in wishes.files():
        d = np.load(f); p = d["pos0"].astype(float); t = np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)[d["idx0"].reshape(-1, 3)]; m = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); a = np.linalg.norm(m, axis=1); k = (np.abs(m[:, 2]) < .3 * a) & (a > .06); t = t[k]
        if not len(t): continue
        e = np.linalg.norm(t[:, [1, 2, 0], :2] - t[..., :2], axis=2); i = e.argmax(1); r = np.arange(len(t)); A, B = t[r, i, :2], t[r, (i + 1) % 3, :2]; l = e[r, i]; z0, z1 = t[..., 2].min(1), t[..., 2].max(1); q = l > .2; A, B, l, z0, z1 = A[q], B[q], l[q], z0[q], z1[q]; c = np.maximum(np.ceil(l / grid).astype(int), 1); j = np.repeat(np.arange(len(c)), c + 1); w = (np.arange(len(j)) - np.repeat(np.r_[0, np.cumsum(c + 1)[:-1]], c + 1)) / c[j]; X = A[j] + (B[j] - A[j]) * w[:, None]; u, v = ((X[:, 0] - X0) / grid).astype(int), ((Y1 - X[:, 1]) / grid).astype(int); ok = (u >= 0) & (v >= 0) & (u < n) & (v < n); np.minimum.at(lo, (v[ok], u[ok]), z0[j[ok]]); np.maximum.at(hi, (v[ok], u[ok]), z1[j[ok]])
    return ndi.minimum_filter(lo, 5), ndi.maximum_filter(hi, 5)


def wall_runs(G):
    """Stretches of retaining wall to be built: dict(q [n,2] higher side on the left, hi, lo [n] ground on both sides, rail [n] bool, look, what)."""
    W = pickle.load(open(os.path.join(WORK, "barriers.pkl"), "rb")); F = pickle.load(open(os.path.join(WORK, "final.pkl"), "rb")); lo_, hi_ = modelled(); D = lambda g: ndi.distance_transform_edt(~(fill_poly(g if isinstance(g, list) else [g], .5) > 0)) * .5; at = lambda R, p, n=2: R[np.clip(((Y1 - p[:, 1]) * n).astype(int), 0, R.shape[0] - 1), np.clip(((p[:, 0] - X0) * n).astype(int), 0, R.shape[1] - 1)]
    walkway = D([F["patch"][m] for m in ("concrete", "brick", "stone")]); street = D([F["road"], F["patch"]["asphalt"]]); house = D(F["buildings"]); core = fill_poly([F["buildings"]], .25) > 0; out_of = ndi.distance_transform_edt(~core) * .25; home = F["home"]; shapely.prepare(home); out = []; gone = dict(natural=0., model=0., house=0., low=0.)
    for k, o in enumerate(W):
        if o["src"] not in ("found", "hand") and o.get("what") not in edits.DRAWN: continue
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(o["xy"], axis=0).T))]; s = np.arange(0, L[-1] + 1e-6, .5) if L[-1] > 1 else np.zeros(0)
        if len(s) < 3: continue
        q = np.c_[np.interp(s, L, o["xy"][:, 0]), np.interp(s, L, o["xy"][:, 1])]; m = sides(q); m = m / np.linalg.norm(m, axis=1)[:, None]; hi, lo = G.height(*(q + m * .32).T), G.height(*(q - m * .32).T); J = hi - lo; ok = J > .3; gone["low"] += .5 * (~ok).sum(); z = (hi + lo) / 2; c = np.clip(((Y1 - q[:, 1]) * 4).astype(int), 0, 5759), np.clip(((q[:, 0] - X0) * 4).astype(int), 0, 5759); has = (lo_[c] < z) & (hi_[c] > z); gone["model"] += .5 * (ok & has).sum(); ok &= ~has; near = at(out_of, q, 4) < .5; gone["house"] += .5 * (ok & near).sum(); ok &= ~near
        a, b = at(walkway, q + m * .5), at(street, q); far = np.minimum(np.minimum(at(walkway, q), b), at(house, q)) > 7; par = np.zeros(len(q))
        for g, v in edits.PARAPETS: par[shapely.contains_xy(g, q[:, 0], q[:, 1])] = v
        for i, j in [(c, min(e + 1, j)) for i, j in runs(ok, 3, 3) for c, e in pairwise([i, *[k for k in range(i + 1, j) if par[k] != par[k - 1]], j])]:  # a parapet is a piece of its own
            if s[j - 1] - s[i] < 1.4 or J[i:j].max() < .4: gone["low"] += .5 * (j - i); continue
            if o["src"] == "found" and far[i:j].mean() > .8: gone["natural"] += .5 * (j - i); continue
            r = slice(i, j); c = q[r].mean(0); private = home.contains(shapely.Point(c)); out.append(plan(dict(q=q[r], hi=ndi.median_filter(hi[r], 5, mode="nearest"), lo=ndi.median_filter(lo[r], 5, mode="nearest"), rail=(J[r] > .72) & (np.minimum(a, b)[r] < 2.6) & (not private) & (par[i] == 0), up=float(par[i]), look=look(*c, home, float(np.percentile(J[r], 80))), what=o.get("what", ""), id=k)))
    print("walls", len(out), "stretches", round(sum(.5 * (len(w["q"]) - 1) for w in out)), "m; left out, metres:", {k: round(v) for k, v in gone.items()}); return out


def plan(w):
    """Corners, top and railing of a whole wall: straight pieces, a top with few bends that bridges short dips of the ground above, a railing that does not stop for a metre or two."""
    q, hi, lo, L = w["q"], w["hi"], w["lo"], w["look"]; n = len(q); s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; J = float(np.median(hi - lo)); seat = J < .62 and L is not RUBBLE; m = min(n // 2 * 2 - 1, 23); up = np.minimum(ndi.grey_closing(np.pad(hi, m, mode="edge"), m)[m:-m], hi + .7) if m > 2 else hi
    a = np.maximum(up + .05, lo + .40) if seat else up + .06 + w["up"]; T = stretch(s, a, a + (.16 if seat else .32)); k = np.zeros(n, bool); k[thin_line(q, .09)] = True; k[np.searchsorted(s, T[:, 0]).clip(0, n - 1)] = True; rail = np.zeros(n, bool)
    for i, j in runs(w["rail"], 9, 4):
        i, j = 0 if i < 6 else i, n if n - j < 6 else j
        if s[j - 1] - s[i] > 3.4: rail[i:j] = True
    return dict(w, s=s, seat=seat, top=np.interp(s, T[:, 0], T[:, 1]), corner=k, rail=rail, J=J)


def retaining(b, w):
    """One piece of retaining wall: straight stretches, a coping, a railing where a walk runs above."""
    q, hi, lo, L, s, seat = w["q"], w["hi"], w["lo"], w["look"], w["s"] - w["s"][0], w["seat"]; k = np.flatnonzero(w["corner"]); k = np.unique(np.r_[0, k, len(s) - 1]); k = k[np.r_[True, np.diff(s[k]) > .2]]; k[-1] = len(s) - 1; top = w["top"][k]; deep = lambda z: np.minimum(ndi.minimum_filter1d(z, 7), np.interp(s, s[k], ndi.minimum_filter1d(z, 7)[k]))[k] - .3; tl, tr = (.32, .12) if seat else (.23, .12)
    wall(b, q[k], top, deep(hi), deep(lo), tl, tr, dict(L, cap_h=.09, over=.05) if seat else L, low="right", ends=w["ends"], start=float(w["s"][0]))
    if w["J"] > .8: shade(b, q[k], lo[k] - .2, top)
    for i, j in runs(w["rail"]):
        m = np.unique(np.r_[i, k[(k > i) & (k < j - 1)], j - 1])
        if len(m) > 1: n = sides(q[m]); pickets(b, q[m] + n * .05, np.interp(s[m], s[k], top) - .01)


# ---------------------------------------------------------------------------------------------- all of it
def split(w, most=36.0):
    """Long walls in pieces of at most this length."""
    n = len(w["q"]); c = max(1, int(np.ceil(.5 * (n - 1) / most))); e = np.rint(np.linspace(0, n - 1, c + 1)).astype(int); near = np.convolve(w["corner"], np.ones(5), "same") > 0; e[1:-1] = [next((v + d for d in sorted(range(-9, 10), key=abs) if 3 < v + d < n - 4 and not near[v + d]), v) for v in e[1:-1]]  # not in a corner
    return [dict(w, ends=(a == 0, z == n - 1), **{k: w[k][a:z + 1] for k in ("q", "hi", "lo", "rail", "s", "top", "corner")}) for a, z in zip(e[:-1], e[1:])]


def cell_of(p): return "%02d_%02d" % (int((p[0] - X0) // CELL), int((p[1] - Y0) // CELL))


def make(job):
    """Runs in a process of its own."""
    name, S, W = job
    if Piece.G is None:
        Piece.G = cut.Ground(stage=True); xy, _ = drawn.triangles(STAGE); Piece.TRI = xy; Piece.TREE = cKDTree(xy.mean(1))
    i, j = (int(v) for v in name.split("_")); b = Piece("ground-" + name, origin=(X0 + (i + .5) * CELL, Y0 + (j + .5) * CELL), angle=0); b.name = None; b.services = None; b.note(NOTE)
    for o in S: stair(b, o)
    for w in W: retaining(b, w)
    b.save(budget=(40000, 6000, 900), quiet=True); return name, b.stats["tris"], b.stats["warnings"]


def main():
    import multiprocessing as mp
    a = argparse.ArgumentParser(); a.add_argument("--only"); a.add_argument("--cell", nargs="*"); a = a.parse_args(); t0 = time.time(); G = cut.Ground(stage=True); D = pickle.load(open(os.path.join(WORK, "stairs.pkl"), "rb"))["stairs"]; J = {}
    for o in D if a.only != "walls" else []: J.setdefault(cell_of(shapely.union_all([u["poly"] for u in o["units"]]).centroid.coords[0]), ([], []))[0].append(o)
    R = wall_runs(G) if a.only != "stairs" else []
    for w in R:
        for p in split(w): J.setdefault(cell_of(p["q"].mean(0)), ([], []))[1].append(p)
    jobs = [(k, *v) for k, v in sorted(J.items()) if not a.cell or k in a.cell]
    with mp.Pool(min(10, max(1, len(jobs)))) as P: out = P.map(make, jobs, chunksize=1)
    for n, t, w in out: [print("  !", n, x) for x in w if "budget" in x or "invalid" in x]
    t = np.array([t for _, t, _ in out]); print(len(out), "models, triangles", t.sum(0).tolist(), "largest", t.max(0).tolist(), out[int(t[:, 0].argmax())][0])
    if not a.cell and not a.only:
        for f in glob.glob(os.path.join(building.OUT, "ground-*.npz")) + glob.glob(os.path.join(building.OUT, "index", "ground-*.json")):
            if os.path.basename(f).split(".")[0][7:] not in J: os.remove(f)
        json.dump(dict(note="made by tools/ground/pieces.py. steps: OSM ways of stairs that are drawn with rails of their own", steps=sorted(int(o["way"]) for o in D if o["way"] and any(sum(f["n"] for f in u["flights"]) > 3 for u in o["units"])), low=sorted(int(o["way"]) for o in D if o["way"] and all(sum(f["n"] for f in u["flights"]) <= 3 for u in o["units"]))), open(os.path.join(building.OUT, "ground_pieces.json"), "w"), indent=1)
    print(round(time.time() - t0, 1), "s")


if __name__ == "__main__": main()
