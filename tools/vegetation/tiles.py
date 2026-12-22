"""Model twigs leaf by leaf in Blender and bake them to square tiles: colour, coverage, normal, leaf id, occlusion, sunlight between the leaves.

A tile shows one branch end seen from its upper side, base at the bottom centre, tip up.  The tree cards carry these tiles, so
leaf shape, size, spacing and self-shadowing inside a card are real geometry, not paint.
    python tiles.py [name ...]      default: every tile.   Output: .cache/vegetation/tiles/<name>.npz  (1024 px, linear, premultiplied off)
"""
import os, sys, json, math, time
import numpy as np, cv2, bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SPR = os.path.join(ROOT, '.cache/vegetation/sprites'); OUT = os.path.join(ROOT, '.cache/vegetation/tiles'); os.makedirs(OUT, exist_ok=True)
RES = 1024
UP = np.array([0, 0, 1.0])


def unit(v): return v / max(np.linalg.norm(v), 1e-9)
def rot(v, k, a):
    k = unit(k); c, s = math.cos(a), math.sin(a); return v * c + np.cross(k, v) * s + k * np.dot(k, v) * (1 - c)
def lin(c): c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


class Twig:
    """Collects leaves and wood in the tile frame: x right, y along the branch, z toward the viewer (upper side)."""
    def __init__(s, size, seed): s.size = size; s.r = np.random.default_rng(seed); s.leaves = []; s.tubes = []
    def u(s, a, b): return s.r.uniform(a, b)
    def g(s, d): return float(np.clip(s.r.normal(0, d), -2.2 * d, 2.2 * d))
    def tube(s, pts, r0, r1, col=0): s.tubes.append((np.asarray(pts, float), r0, r1, col))
    def shoot(s, p, d, L, bend=0.10, up=0.0, n=7, zig=0.0):
        """A gently wandering shoot; returns its points."""
        pts = [np.asarray(p, float)]; d = unit(np.asarray(d, float)); h = L / (n - 1)
        for i in range(n - 1):
            d = unit(d + np.array([s.g(bend), s.g(bend), s.g(bend * 0.7) + up / (n - 1)])); q = d
            if zig: q = unit(d + np.cross(d, UP) * zig * (1 if i % 2 else -1))
            pts.append(pts[-1] + q * h)
        return np.array(pts)
    @staticmethod
    def at(pts, t):
        x = np.clip(t, 0, 1) * (len(pts) - 1); i = min(int(x), len(pts) - 2); f = x - i
        return pts[i] * (1 - f) + pts[i + 1] * f, unit(pts[i + 1] - pts[i])
    def leaf(s, p, d, n, L, sp, pet=0.0, fold=0.22, curl=0.25, kind=0, tint=1.0, id=None, petr=0.0011, width=1.0):
        d = unit(d); p = np.asarray(p, float)
        if pet > 0:
            q = p + d * pet + np.array([0, 0, -0.12 * pet]); s.tube([p, (p + q) / 2 + np.array([0, 0, 0.06 * pet]), q], petr, petr * 0.8, 1); p = q
        n = unit(n - d * np.dot(n, d)); s.leaves.append((p, d, n, L, sp, s.u(0, 1) if id is None else id, tint, fold + s.g(0.08), curl + s.g(0.15), kind, width))
    def foliate(s, pts, count, sp, L, ang=(45, 70), pet=0.01, mode='spiral', t0=0.1, power=0.8, flat=0.55, roll=22, tilt=18, droop=14, fold=0.22, curl=0.25, tint=0.10, phase=None, shrink=0.25, width=1.0, young=0.0):
        """Leaves along a shoot.  mode: spiral, two (distichous), opp (opposite pairs), rosette (crowded at the tip).  young: how much lighter the last leaves are."""
        phi = s.u(0, 6.28) if phase is None else phase; k = 0
        while k < count:
            t = t0 + (1 - t0) * ((k + 0.5) / count) ** power
            if mode == 'rosette': t = 1 - 0.42 * (1 - (k + 0.5) / count) ** 1.6
            p, ax = s.at(pts, t); side = unit(np.cross(ax, UP)); upv = unit(np.cross(side, ax)); reps = 2 if mode == 'opp' else 1
            if mode == 'spiral' or mode == 'rosette': phi += 2.39996
            elif mode == 'two': phi = math.pi * (k % 2) + s.g(0.25)
            else: phi += math.pi / 2 if s.u(0, 1) < 0.5 else 0
            for m in range(reps):
                f = phi + math.pi * m; a = math.radians(s.u(*ang)) * (0.55 if (mode == 'rosette' and k > count * 0.7) else 1)
                d = ax * math.cos(a) + (side * math.cos(f) + upv * math.sin(f)) * math.sin(a); d[2] *= (1 - flat); d = unit(d); d = unit(d - UP * math.sin(math.radians(droop + s.g(tilt))))
                n = rot(rot(UP + 0.25 * ax, d, math.radians(s.g(roll))), side, math.radians(s.g(tilt)))
                ll = s.u(*L) * (1 - shrink * (1 - abs(2 * t - 1)) * 0 - (shrink if t > 0.97 else 0) * s.u(0, 1))
                s.leaf(p, d, n, ll, sp[int(s.r.integers(len(sp)))], pet * s.u(0.7, 1.3), fold, curl, tint=(1 + s.g(tint)) * (1 + young * max(0, t - 0.72) / 0.28), width=width); k += 1


def cherry_flower(t, c, n, R, pet, sp=0, kind=1):
    """Open flower of `pet` petals facing n."""
    a0 = t.u(0, 6.28); e = unit(np.cross(n, [0.3, 0.9, 0.2])); f = np.cross(n, e)
    for i in range(pet):
        a = a0 + i * 2 * math.pi / pet; d = unit((e * math.cos(a) + f * math.sin(a)) + n * t.u(0.15, 0.5)); t.leaf(c, d, unit(n - d * 0.2), R * t.u(0.92, 1.08), sp, 0, 0.12, -0.35, kind, tint=1 + t.g(0.05))


def branchlets(t, L, n, ln, ang, opp=False, planar=0.3, r=0.0045, bend=0.07, up=0.10, start=0.06, taper=0.55, lift=0.0, zig=0.0, x0=0.0, sub=0):
    """Main axis with side shoots and, if `sub`, shoots on those; returns [(points, relative length)], the axis first."""
    ax = t.shoot([x0, 0, 0], [t.g(0.05), 1, 0], L, bend * 0.6, up, 9, zig); t.tube(ax, r, r * 0.35); out = [(ax, 1.0)]; sgn = 1 if t.u(0, 1) < 0.5 else -1
    for i in range(n):
        f = start + (0.96 - start) * (i + 0.4) / n; p, d = t.at(ax, f); side = unit(np.cross(d, UP))
        for s in ((1, -1) if opp else (sgn,)):
            a = math.radians(t.u(*ang)) * (1.12 - 0.3 * f); prof = (1 - taper * f) * min(1, 0.75 + 1.2 * f); l = t.u(*ln) * prof
            q = d * math.cos(a) + side * s * math.sin(a); q = unit(q + UP * (t.g(planar) + lift)); b = t.shoot(p, q, l, bend * 1.3, up, 6, zig); t.tube(b, r * 0.6 * (0.6 + 0.4 * prof), r * 0.28); out.append((b, l))
            for j in range(sub if l > 0.55 * ln[1] or sub > 2 else max(0, sub - 1)):
                g = 0.22 + 0.55 * (j + t.u(0.2, 0.8)) / sub; pp, dd = t.at(b, g); sd = unit(np.cross(dd, UP)) * (1 if (j + i) % 2 else -1); w = math.radians(t.u(*ang)); qq = unit(dd * math.cos(w) + sd * math.sin(w) + UP * t.g(planar)); c = t.shoot(pp, qq, l * t.u(0.42, 0.62) * (1.15 - 0.5 * g), bend * 1.3, up, 5, zig); t.tube(c, r * 0.36, r * 0.24); out.append((c, l * 0.6))
        sgn = -sgn
    return out


S = {k: [f'LeafSet{n}_{i}' for i in ii] for k, (n, ii) in {
    'oak': ('016', [0, 3, 4, 5, 0, 3]), 'oakdry': ('012', range(8)), 'willow': ('013', [0, 3, 4, 5, 1]), 'maple': ('028', [0, 1, 2, 3, 8, 9, 10]), 'beech': ('014', range(6)), 'cherry': ('001', [0, 1, 3, 4, 5]),
    'laurel': ('022', [1, 2, 4, 5]), 'dogwood': ('018', range(3)), 'round': ('024', range(6)), 'small': ('003', [1, 2, 3]), 'box': ('002', range(6)), 'cedar': ('019', range(3)), 'ivy': ('029', [0, 1, 3, 4, 6, 7, 8]), 'ivy2': ('017', [0, 2, 3])}.items()}
S |= {'tulip': [f'tulip_{i}' for i in range(4)], 'gum': [f'gum_{i}' for i in range(4)], 'holly': [f'holly_{i}' for i in range(3)]}

# target mean linear albedo of a mature summer leaf, upper side; underside multiplier
ALB = {'oak': (.052, .098, .026), 'willow': (.050, .092, .026), 'maple': (.050, .100, .028), 'beech': (.056, .110, .028), 'cherry': (.048, .092, .026), 'laurel': (.030, .062, .020), 'dogwood': (.058, .108, .030), 'round': (.050, .098, .026), 'small': (.044, .082, .026),
       'box': (.046, .086, .024), 'cedar': (.034, .058, .026), 'ivy': (.032, .066, .020), 'ivy2': (.034, .064, .026), 'tulip': (.062, .122, .030), 'gum': (.050, .104, .027), 'holly': (.026, .054, .018), 'oakdry': (.19, .10, .045)}


def T_white_oak(t, v, k=1.0):
    for b, l in branchlets(t, 0.95, 10, (0.36, 0.58), (40, 66), bend=0.10, r=0.0055, planar=0.40, sub=2): t.foliate(b, 9 if l < 1 else 13, S['oak'], (0.095, 0.145), (35, 75), 0.012, 'rosette' if l < 1 else 'spiral', t0=0.20, droop=12, roll=26, tilt=20, curl=0.18)
def T_willow_oak(t, v):
    for b, l in branchlets(t, 0.97, 13, (0.36, 0.60), (36, 60), bend=0.08, r=0.004, planar=0.3, sub=3): t.foliate(b, int(9 + 34 * l) if l < 1 else 40, S['willow'], (0.075, 0.115), (32, 58), 0.004, 'spiral', t0=0.05, droop=10, roll=35, tilt=22, curl=0.15, flat=0.5)
def T_red_maple(t, v):
    for b, l in branchlets(t, 0.92, 6, (0.36, 0.56), (40, 60), opp=True, r=0.0045, planar=0.18, sub=1): t.foliate(b, 9 if l < 1 else 12, S['maple'], (0.085, 0.13), (48, 85), 0.05, 'opp', t0=0.18, droop=20, roll=24, tilt=20, flat=0.7, curl=0.2)
def T_tulip(t, v):
    for b, l in branchlets(t, 0.92, 9, (0.34, 0.54), (42, 66), r=0.005, planar=0.3, sub=1): t.foliate(b, 7 if l < 1 else 9, S['tulip'], (0.115, 0.165), (45, 80), 0.06, 'spiral', t0=0.22, droop=22, roll=28, tilt=24, flat=0.6, curl=0.12, fold=0.16)
def T_sweetgum(t, v):
    for b, l in branchlets(t, 0.92, 9, (0.34, 0.54), (44, 66), r=0.005, planar=0.3, sub=2): t.foliate(b, 8 if l < 1 else 11, S['gum'], (0.105, 0.150), (45, 80), 0.05, 'spiral', t0=0.22, droop=22, roll=28, tilt=24, flat=0.55, curl=0.15, fold=0.12)
def T_beech(t, v):
    for b, l in branchlets(t, 0.95, 12, (0.34, 0.54), (44, 62), r=0.0035, planar=0.10, zig=0.12, bend=0.04, sub=2): t.foliate(b, 9 if l < 1 else 14, S['beech'], (0.085, 0.12), (48, 62), 0.006, 'two', t0=0.10, droop=6, roll=14, tilt=12, flat=0.85, curl=0.10)
def T_magnolia(t, v):
    for b, l in branchlets(t, 0.82, 8, (0.30, 0.48), (42, 64), r=0.008, planar=0.35, up=0.2, sub=1):
        t.foliate(b, 12 if l < 1 else 14, S['laurel'], (0.17, 0.235), (38, 78), 0.018, 'rosette', droop=2, roll=20, tilt=22, flat=0.35, curl=0.10, fold=0.30, width=1.15)
def magnolia_flower(t, c, n):
    """Open bowl of nine broad petals round a green cone, 20 to 23 cm wide, facing n."""
    n = unit(n); e = unit(np.cross(n, [0.3, 0.9, 0.2])); g = np.cross(n, e); a0 = t.u(0, 6.28)
    for ring, (R, rise, cup) in enumerate(((0.120, 0.16, -0.42), (0.114, 0.48, -0.58), (0.092, 1.05, -0.62))):
        for i in range(3):
            a = a0 + (i + 0.5 * ring) * 2 * math.pi / 3 + t.g(0.10); q = unit(e * math.cos(a) + g * math.sin(a) + n * (rise + t.g(0.09))); t.leaf(c + n * 0.004 * ring, q, unit(n - q * np.dot(n, q)), R * t.u(0.93, 1.07), 'magnolia_petal', 0, 0.20, cup, 1, tint=1 + t.g(0.03), width=1.42)
    t.tube([c, c + n * 0.016, c + n * 0.034], 0.0085, 0.0050, 2)
def T_magnolia_bloom(t, v):
    T_magnolia(t, v); ax = t.tubes[0][0]; d = unit(ax[-1] - ax[-2]); magnolia_flower(t, ax[-1] + d * 0.030 + UP * 0.02, UP * 0.80 + d * 0.60 + np.array([0.18, 0, 0]))
def T_b_magnolia_bloom(t, v):
    # at the end of the last twig, on top of its ring of leaves; what grew in its place goes
    bough(T_magnolia, *B['magnolia'][1:])(t, v); ax = t.tubes[0][0]; d = unit(ax[-1] - ax[-2]); c = ax[-1] + d * 0.40; near = [l for l in t.leaves if np.hypot(*(l[0] + l[1] * l[3] * 0.5 - c)[:2]) < 0.13]; c[2] = max([(l[0] + l[1] * l[3] * 0.5)[2] for l in near] + [c[2]]) + 0.03
    magnolia_flower(t, c, UP * 0.85 + d * 0.50 + np.array([0.16, 0, 0])); t.tube([c - d * 0.10 - UP * 0.05, c], 0.005, 0.004)
def T_dogwood(t, v):
    for b, l in branchlets(t, 0.64, 6, (0.24, 0.40), (46, 66), opp=True, r=0.0035, planar=0.12, up=0.25, sub=1): t.foliate(b, 7 if l < 1 else 9, S['dogwood'], (0.085, 0.13), (45, 75), 0.012, 'opp', t0=0.3, droop=16, roll=16, tilt=16, flat=0.75, curl=0.28)
def T_dogwood_bloom(t, v):
    for b, l in branchlets(t, 0.64, 7, (0.24, 0.40), (46, 66), opp=True, r=0.0035, planar=0.10, up=0.35, sub=2):
        for f in ([1.0] if l < 1 else [0.55, 1.0]) + ([0.6] if t.u(0, 1) < 0.35 else []):
            p, d = t.at(b, f); n = unit(UP + 0.35 * d + np.array([t.g(0.22), t.g(0.22), 0])); c = p + n * 0.012; a0 = t.u(0, 1.57); e = unit(np.cross(n, [0.3, 0.9, 0.2])); g = np.cross(n, e); R = t.u(0.040, 0.052)
            for i in range(4):
                a = a0 + i * math.pi / 2; q = unit(e * math.cos(a) + g * math.sin(a) + n * t.u(0.02, 0.22)); t.leaf(c, q, n, R * (1.06 if i % 2 else 0.95), 'dogwood_bract', 0, 0.10, -0.10, 1, tint=1 + t.g(0.04), width=1.12)
            for i in range(7): t.tube([c, c + n * 0.006 + (e * t.g(0.004) + g * t.g(0.004))], 0.0022, 0.002, 2)
        if t.u(0, 1) < 0.8: t.foliate(b, 4, S['dogwood'], (0.035, 0.06), (30, 60), 0.004, 'opp', t0=0.75, droop=-15, roll=14, tilt=14, flat=0.3, fold=0.4)
def T_crape(t, v):
    for b, l in branchlets(t, 0.64, 10, (0.24, 0.40), (34, 58), r=0.003, planar=0.3, up=0.25, sub=2): t.foliate(b, 13 if l < 1 else 22, S['round'], (0.05, 0.075), (45, 70), 0.003, 'two', t0=0.08, droop=8, roll=26, tilt=22, flat=0.55, width=0.8)
def T_crape_bloom(t, v):
    bs = branchlets(t, 0.54, 9, (0.24, 0.38), (32, 56), r=0.003, planar=0.3, up=0.25, sub=1)
    for i, (b, l) in enumerate(bs):
        t.foliate(b, 12 if l < 1 else 16, S['round'], (0.045, 0.07), (45, 70), 0.003, 'two', t0=0.05, droop=8, roll=26, tilt=22, flat=0.55, width=0.8)
        if i == 0 or t.u(0, 1) < 0.55:
            p, d = t.at(b, 1.0); H = t.u(0.12, 0.18); t.tube([p, p + d * H], 0.0018, 0.001, 0)
            for k in range(26):
                f = t.u(0.0, 1.0); w = 0.055 * (1 - 0.75 * f); a = t.u(0, 6.28); e = unit(np.cross(d, UP)); g = np.cross(e, d); c = p + d * (H * f) + (e * math.cos(a) + g * math.sin(a)) * w * t.u(0.5, 1.0); out = unit(c - (p + d * H * f) + d * 0.02 + UP * 0.02)
                for m in range(6): t.leaf(c, unit(out * 0.4 + t.r.normal(0, 1, 3)), t.r.normal(0, 1, 3), t.u(0.016, 0.024), f'crape_petal_{m % 2}', 0, 0.2, 0.3, 1, tint=1 + t.g(0.12))
def T_cherry(t, v):
    for b, l in branchlets(t, 0.78, 10, (0.28, 0.46), (40, 62), r=0.0035, planar=0.25, up=0.12, sub=2): t.foliate(b, 9 if l < 1 else 14, S['cherry'], (0.085, 0.125), (45, 70), 0.016, 'spiral', t0=0.12, droop=20, roll=24, tilt=20, flat=0.6, curl=0.22)
def T_cherry_bloom(t, v):
    for b, l in branchlets(t, 0.78, 10, (0.28, 0.46), (40, 62), r=0.004, planar=0.25, up=0.12, sub=2):
        for k in range(6 if l < 1 else 11):
            p, d = t.at(b, 0.10 + 0.9 * (k + t.u(0.2, 0.8)) / (6 if l < 1 else 11))
            for m in range(int(t.r.integers(3, 6))):
                q = unit(t.r.normal(0, 1, 3) + UP * 0.5 + d * 0.2); c = p + q * t.u(0.018, 0.034); t.tube([p, (p + c) / 2 + UP * 0.002, c], 0.0007, 0.0007, 1); cherry_flower(t, c, unit(q + UP * 0.35), t.u(0.0165, 0.0195), 5, 'cherry_petal')
        if t.u(0, 1) < 0.35: t.foliate(b, 3, S['cherry'], (0.03, 0.05), (20, 50), 0.004, 'spiral', t0=0.85, droop=-10)
def T_holly(t, v):
    for b, l in branchlets(t, 0.70, 11, (0.26, 0.42), (44, 68), r=0.0035, planar=0.35, sub=2): t.foliate(b, 13 if l < 1 else 20, S['holly'], (0.064, 0.09), (45, 78), 0.005, 'spiral', t0=0.08, droop=6, roll=30, tilt=26, flat=0.4, fold=0.3, curl=0.12)
    for b in [x for x in t.tubes if x[1] > 0.0018][:9]:
        if t.u(0, 1) < 0.6:
            p, d = t.at(b[0], t.u(0.4, 0.8))
            for m in range(5): q = p + t.r.normal(0, 0.007, 3) + UP * 0.012; t.tube([q, q + UP * 0.006], 0.0042, 0.0042, 3)
def T_cedar(t, v):
    for b, l in branchlets(t, 0.82, 14, (0.28, 0.46), (32, 54), r=0.004, planar=0.3, up=0.12, sub=2): t.foliate(b, 8 if l < 1 else 16, S['cedar'], (0.12, 0.19), (22, 46), 0.0, 'spiral', t0=0.05, droop=2, roll=30, tilt=18, flat=0.5, fold=0.1, curl=0.1)
def brush(t, b, cover, n, ndl, L, r, c0=None):
    """Loblolly needles around a shoot. They open wide, so that the outline is a haze and not an edge."""
    for k in range(n):
        f = 1 - cover * ((k + 0.5) / n) ** 1.1; p, d = t.at(b, f); e = unit(np.cross(d, UP)); g = np.cross(e, d); a = k * 2.39996; al = math.radians(24 + 58 * ((k + 0.5) / n) ** 0.55 + t.g(13)); q = unit(d * math.cos(al) + (e * math.cos(a) + g * math.sin(a)) * math.sin(al)); L0 = t.u(*L)
        for m in range(ndl):
            qq = unit(q + t.r.normal(0, 0.10, 3)); l = L0 * t.u(0.9, 1.05); sag = UP * -t.u(0.008, 0.040); pts = [p + qq * l * x + sag * x * x for x in (0, 0.35, 0.7, 1)]; t.tube(pts, r, r * 0.5, 10 + ((k * 7 + m) % 5 if c0 is None or k % 3 == 0 else c0))
def T_pine(t, v):
    ax = t.shoot([0, 0, 0], [t.g(0.05), 1, 0], 0.55, 0.05, 0.2, 8); t.tube(ax, 0.007, 0.0045); bs = [(ax, 0.36)]; a0 = t.u(0, 6.28)
    for i, f in enumerate([0.26, 0.42, 0.56, 0.70, 0.84]):
        p, d = t.at(ax, f); e = unit(np.cross(d, UP)); g = np.cross(e, d); a = a0 + i * 2.39996 + t.g(0.25); side = e * math.cos(a) + g * math.sin(a); q = unit(d * 0.70 + side * t.u(0.60, 0.95) + UP * 0.12); b = t.shoot(p, q, t.u(0.15, 0.26), 0.07, 0.35, 6); t.tube(b, 0.0045, 0.0036); bs.append((b, 0.66))
    for b, cover in bs: brush(t, b, cover, 70 if cover < 0.5 else 56, 3, (0.125, 0.205), 0.00082)
def T_b_pine(t, v):
    """A pine branch end: separate brushes at the ends of long bare twigs, sky between them."""
    ax = t.shoot([0, 0, 0], [t.g(0.06), 1, 0], 1.28, 0.07, 0.25, 11); t.tube(ax, 0.012, 0.0055); br = [(ax, 1.28)]; done = []; n = 12
    for i in range(n):
        f = 0.20 + 0.74 * (i + t.u(0.1, 0.9)) / n; p, d = t.at(ax, f); side = unit(np.cross(d, UP)) * (1 if i % 2 else -1); an = math.radians(t.u(38, 66)); L = t.u(0.42, 0.80) * (1 - 0.42 * f); b = t.shoot(p, unit(d * math.cos(an) + side * math.sin(an) + UP * t.g(0.34)), L, 0.09, 0.2, 8); t.tube(b, 0.0068, 0.004); br.append((b, L))
    for b, L in br:
        for f in (1.0, 0.84, 0.70, 0.56, 0.42):
            if L * (1 - f) > 0.62 or f < 1 and L < 0.3: continue
            p, d = t.at(b, f); s = unit(np.cross(d, UP)) * (1 if t.u(0, 1) < 0.5 else -1)
            c = b if f == 1 else t.shoot(p, unit(d * 0.75 + s * t.u(0.45, 0.9) + UP * t.u(-0.1, 0.5)), t.u(0.12, 0.24), 0.08, 0.3, 5); q = np.asarray(c[-1])
            if any(np.hypot(*(q - o)[:2]) < 0.150 for o in done): continue
            if f < 1: t.tube(c, 0.0042, 0.0034)
            done.append(q); m = c if f < 1 else [t.at(b, x)[0] for x in np.linspace(max(0.0, 1 - 0.22 / L), 1, 5)]; brush(t, m, 0.75, int(t.r.integers(44, 62)), 2, (0.11, 0.185), 0.0012, int(t.r.integers(5)))
def T_box(t, v):
    """Boxwood: small elliptic leaves in opposite pairs, close together on short upright shoots."""
    for b, l in branchlets(t, 0.29, 30, (0.12, 0.19), (30, 70), r=0.0017, planar=0.55, sub=5, taper=0.22, start=0.03): t.foliate(b, max(5, int(l / 0.0095)) if l < 1 else 24, S['laurel'], (0.017, 0.026), (36, 68), 0.0, 'opp', t0=0.08, power=0.95, droop=-6, roll=34, tilt=28, flat=0.25, fold=0.24, curl=0.16, width=1.12, young=0.55 if t.u(0, 1) < 0.5 else 0.0)
def T_dwarf(t, v):
    """Dwarf holly (yaupon, 'Helleri'): still smaller leaves, single, on a dense broom of twigs."""
    for b, l in branchlets(t, 0.27, 30, (0.11, 0.18), (28, 70), r=0.0016, planar=0.6, sub=5, taper=0.22, start=0.03): t.foliate(b, max(8, int(l / 0.0052)) if l < 1 else 40, S['small'], (0.015, 0.023), (34, 74), 0.0008, 'spiral', t0=0.06, power=0.95, droop=-4, roll=36, tilt=30, flat=0.2, fold=0.2, curl=0.1, width=1.15, young=0.8 if t.u(0, 1) < 0.45 else 0.0)
def T_azalea(t, v):
    for b, l in branchlets(t, 0.38, 12, (0.17, 0.28), (32, 64), r=0.002, planar=0.5, sub=2): t.foliate(b, 13 if l < 1 else 16, S['small'], (0.038, 0.058), (30, 75), 0.002, 'rosette' if l < 1 else 'spiral', t0=0.1, droop=2, roll=28, tilt=24, flat=0.3)
def T_azalea_bloom(t, v):
    for b, l in branchlets(t, 0.38, 12, (0.17, 0.28), (32, 64), r=0.002, planar=0.5, sub=1):
        t.foliate(b, 8, S['small'], (0.032, 0.048), (30, 75), 0.002, 'spiral', t0=0.1, droop=2, roll=28, tilt=24, flat=0.3)
        for f in ((0.6, 0.82, 1.0) if l < 1 else (0.3, 0.55, 0.8, 1.0)):
            p, d = t.at(b, f); n = unit(UP * 0.9 + d * 0.5 + t.r.normal(0, 0.4, 3)); cherry_flower(t, p + n * 0.012, n, t.u(0.024, 0.031), 5, 'azalea_petal')
def T_laurel(t, v):
    for b, l in branchlets(t, 0.52, 11, (0.22, 0.36), (34, 62), r=0.003, planar=0.45, up=0.2, sub=2): t.foliate(b, 11 if l < 1 else 15, S['laurel'], (0.065, 0.10), (32, 68), 0.004, 'spiral', t0=0.08, droop=-4, roll=26, tilt=22, flat=0.35, fold=0.32, curl=0.12)
def T_liriope(t, v):
    for i in range(95):
        a = t.u(0, 6.28); lean = t.u(0.15, 1.0); d = unit(np.array([math.cos(a) * lean * 0.75, 1, math.sin(a) * lean * 0.75])); L = t.u(0.22, 0.38); p = np.array([math.cos(a) * 0.03 * t.u(0, 1), 0.0, math.sin(a) * 0.03])
        out = np.array([d[0], 0, d[2]]); pts = [p + d * L * x + (out * 0.55 - np.array([0, 0.62, 0])) * L * x ** 2.4 * lean for x in np.linspace(0, 1, 7)]; t.tube(pts, 0.0030, 0.0008, 20 + i % 5)
def T_ivy(t, v):
    for i in range(120):
        p = np.array([t.u(-0.27, 0.27), t.u(0.03, 0.55), t.u(-0.03, 0.03)]); a = t.u(0, 6.28); d = np.array([math.cos(a), math.sin(a), t.g(0.15)]); t.leaf(p, d, UP + t.r.normal(0, 0.28, 3), t.u(0.055, 0.095), (S['ivy'] + S['ivy2'][:1])[int(t.r.integers(8))], 0.0, 0.12, 0.15, tint=1 + t.g(0.16))
def bare(t, L, n1, l1, a1, r, fine, opp=False, up=0.15, bend=0.10):
    t.tubes.clear()
    for b, l in branchlets(t, L, n1, l1, a1, opp=opp, r=r, planar=0.4, up=up, bend=bend):
        for j in range(fine if l < 1 else fine + 2):
            p, d = t.at(b, 0.18 + 0.82 * (j + t.u(0.2, 0.8)) / (fine + (0 if l < 1 else 2))); side = unit(np.cross(d, UP)) * (1 if j % 2 else -1); q = unit(d * 0.8 + side * t.u(0.4, 0.8) + UP * t.g(0.4)); c = t.shoot(p, q, t.u(0.06, 0.15), 0.12, up, 5); t.tube(c, r * 0.36, r * 0.26)
def T_bare_oak(t, v): bare(t, 0.93, 9, (0.26, 0.46), (36, 60), 0.0060, 6)
def T_bare_fine(t, v): bare(t, 0.90, 7, (0.24, 0.44), (32, 52), 0.0048, 7, opp=v == 1, up=0.3)
def T_bare_small(t, v): bare(t, 0.62, 6, (0.18, 0.32), (36, 58), 0.0042, 5, opp=v == 0, up=0.4)
def T_bare_crape(t, v): bare(t, 0.62, 8, (0.20, 0.34), (24, 42), 0.0036, 6, up=0.3)


def bough(fn, L, n, ln, ang, k, opp=False, planar=0.25, r=0.013, up=0.12, keep=0.36, more=1.45):
    """Larger branch assembled from whole twigs: what one card shows at the middle distance.
    Open on purpose. A real branch end is a loose set of sprays with sky between them; a closed outline would read as one giant leaf."""
    def go(t, v):
        bs = branchlets(t, L, round(n * more), ln, ang, opp=opp, planar=planar * 1.3, r=r, up=up); k0 = k * 0.88
        for i, (b, l) in enumerate(bs):
            for f in ((0.40 + t.u(0, 0.12), 0.72, 0.99) if l < 1 and more > 1 else (0.68, 0.99) if l < 1 else (0.48, 0.66, 0.84, 1.0)):
                sub = Twig(1.0, int(t.r.integers(1 << 30))); fn(sub, v); p, d = t.at(b, f); q0 = k0 * t.u(0.8, 1.15)
                if f < 0.9: d = unit(d + np.cross(d, UP) * (0.95 if t.u(0, 1) < 0.5 else -0.95))
                x = unit(np.cross(d, UP)); z = unit(np.cross(x, d) + x * t.g(0.45)); x = np.cross(d, z); M = np.stack([x, d, z], 1) * q0; O = np.stack([x, d, z], 1)
                for (q, dd, nn, LL, *rest) in sub.leaves:
                    if t.u(0, 1) < keep: t.leaves.append((p + M @ q, O @ dd, O @ nn, LL * max(q0, 0.72), *rest))
                for j, (pts, r0, r1, c) in enumerate(sub.tubes):
                    if (r0 > 0.0016 and (c < 10 or j * 37 % 100 < 100 * keep)) or c >= 10 and j * 37 % 100 < 100 * min(keep * 1.5, 1): t.tubes.append((p + pts @ M.T, r0 * max(q0, 0.85), r1 * max(q0, 0.85), c))
    return go


# name: (function, tile size in metres, variants, tilt of the view in degrees per variant)
TILES = {
    'white_oak': (T_white_oak, 1.10, 2, (0, 38)), 'willow_oak': (T_willow_oak, 1.06, 2, (0, 35)), 'red_maple': (T_red_maple, 1.02, 2, (0, 42)), 'tulip': (T_tulip, 1.08, 2, (0, 42)), 'sweetgum': (T_sweetgum, 1.06, 2, (0, 40)), 'beech': (T_beech, 1.02, 2, (0, 48)),
    'magnolia': (T_magnolia, 1.02, 2, (0, 40)), 'dogwood': (T_dogwood, 0.76, 2, (0, 45)), 'crape': (T_crape, 0.72, 2, (0, 35)), 'cherry': (T_cherry, 0.88, 2, (0, 40)), 'holly': (T_holly, 0.78, 2, (0, 40)), 'cedar': (T_cedar, 0.96, 2, (0, 40)), 'pine': (T_pine, 0.82, 2, (0, 45)),
    'dogwood_bloom': (T_dogwood_bloom, 0.76, 2, (0, 38)), 'crape_bloom': (T_crape_bloom, 0.72, 2, (0, 35)), 'cherry_bloom': (T_cherry_bloom, 0.88, 2, (0, 40)), 'magnolia_bloom': (T_magnolia_bloom, 1.02, 1, (0,)),
    'bare_oak': (T_bare_oak, 1.10, 2, (0, 0)), 'bare_fine': (T_bare_fine, 1.04, 2, (0, 0)), 'bare_small': (T_bare_small, 0.76, 2, (0, 0)), 'bare_crape': (T_bare_crape, 0.72, 1, (0,)),
    'box': (T_box, 0.42, 2, (0, 45)), 'dwarf': (T_dwarf, 0.38, 2, (0, 45)), 'azalea': (T_azalea, 0.46, 2, (0, 45)), 'azalea_bloom': (T_azalea_bloom, 0.46, 2, (0, 45)), 'laurel': (T_laurel, 0.62, 2, (0, 42)), 'liriope': (T_liriope, 0.56, 2, (0, 0)), 'ivy': (T_ivy, 0.60, 2, (0, 0)),
}
B = {'white_oak': (T_white_oak, 1.25, 6, (0.55, 0.95), (38, 60), 0.62), 'willow_oak': (T_willow_oak, 1.30, 7, (0.5, 0.9), (32, 54), 0.60), 'red_maple': (T_red_maple, 1.25, 4, (0.5, 0.9), (36, 54), 0.62, True), 'tulip': (T_tulip, 1.25, 6, (0.5, 0.9), (38, 60), 0.62), 'sweetgum': (T_sweetgum, 1.25, 6, (0.5, 0.9), (40, 62), 0.62),
     'beech': (T_beech, 1.30, 7, (0.55, 0.95), (42, 58), 0.60, False, 0.1), 'magnolia': (T_magnolia, 1.15, 5, (0.45, 0.75), (38, 58), 0.72), 'dogwood': (T_dogwood, 0.85, 4, (0.35, 0.6), (42, 62), 0.64, True, 0.1), 'crape': (T_crape, 0.85, 6, (0.32, 0.55), (28, 48), 0.62), 'cherry': (T_cherry, 1.05, 6, (0.42, 0.75), (36, 56), 0.62),
     'holly': (T_holly, 0.95, 6, (0.38, 0.65), (42, 62), 0.62), 'cedar': (T_cedar, 1.10, 8, (0.4, 0.7), (28, 46), 0.60), 'pine': (T_pine, 1.10, 5, (0.45, 0.75), (42, 62), 0.92),
     'dogwood_bloom': (T_dogwood_bloom, 0.85, 4, (0.35, 0.6), (42, 62), 0.64, True, 0.1), 'crape_bloom': (T_crape_bloom, 0.85, 6, (0.32, 0.55), (28, 48), 0.62), 'cherry_bloom': (T_cherry_bloom, 1.05, 6, (0.42, 0.75), (36, 56), 0.62),
     'bare_oak': (T_bare_oak, 1.25, 6, (0.55, 0.95), (36, 58), 0.62), 'bare_fine': (T_bare_fine, 1.25, 6, (0.5, 0.9), (30, 50), 0.62), 'bare_small': (T_bare_small, 0.9, 6, (0.38, 0.62), (36, 56), 0.64), 'bare_crape': (T_bare_crape, 0.9, 6, (0.36, 0.6), (24, 40), 0.64)}
for k, a in B.items():
    if k == 'pine': TILES['b_pine'] = (T_b_pine, 2.05, 2, (0, 38)); continue
    TILES['b_' + k] = (bough(*a[:6], *(a[6:]), **({'keep': 0.75, 'more': 1.2} if 'bare' in k or 'bloom' in k else {})), {'dogwood': 1.42, 'crape': 1.36, 'cherry': 1.72, 'holly': 1.55, 'dogwood_bloom': 1.42, 'crape_bloom': 1.36, 'cherry_bloom': 1.72, 'bare_small': 1.45, 'bare_crape': 1.42, 'magnolia': 1.95, 'cedar': 1.80}.get(k, 2.05), 2, (0, 38 if not k.startswith('bare') else 0))

TILES['b_magnolia_bloom'] = (T_b_magnolia_bloom, 1.95, 1, (0,))

WOODCOL = {0: (.085, .070, .052), 1: (.075, .100, .035), 2: (.30, .36, .08), 3: (.42, .018, .014), 10: (.050, .080, .024), 11: (.062, .094, .027), 12: (.043, .070, .022), 13: (.070, .100, .030), 14: (.054, .086, .028), 20: (.040, .078, .020), 21: (.052, .095, .024), 22: (.034, .066, .018), 23: (.060, .100, .026), 24: (.046, .086, .022)}
_sprites = {}


def sprite(name):
    if name in _sprites: return _sprites[name]
    im = cv2.imread(os.path.join(SPR, name + '.png'), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255; n = cv2.imread(os.path.join(SPR, name + '_n.png'))[..., ::-1].astype(np.float32) / 255
    rgb = lin(im[..., 2::-1]).astype(np.float32); a = im[..., 3]; key = next((k for k, v in S.items() if name in v), None)
    if key:  # bring the scan to a measured summer reflectance, keep veins and blotches
        m = a > 0.6; lum = rgb @ np.array([.25, .65, .10], np.float32); mean = lum[m].mean(); keep, con = (0.06, 0.45) if key in ('maple', 'willow') else (0.35, 0.8); d = np.clip(lum / mean, 0.25, 2.2) ** con; hue = np.clip(rgb / np.maximum(lum[..., None], 1e-3) / (rgb[m].mean(0) / mean), 0.6, 1.6) ** keep
        rgb = np.array(ALB[key], np.float32) * d[..., None] * hue
    _sprites[name] = (rgb, a, n); return _sprites[name]


def build(t, tilt):
    """Blender meshes for the leaves and the wood of a twig."""
    names = sorted({l[4] for l in t.leaves}) or ['LeafSet016_0']; cols = math.ceil(math.sqrt(len(names))); rows = math.ceil(len(names) / cols); W, H = cols * 512, rows * 512
    col = np.zeros((H, W, 4), np.float32); nm = np.zeros((H, W, 4), np.float32); nm[..., 3] = 1
    for i, nme in enumerate(names):
        r, a, n = sprite(nme); y, x = i // cols * 512, i % cols * 512; col[y:y + 512, x:x + 512, :3] = r; col[y:y + 512, x:x + 512, 3] = a; nm[y:y + 512, x:x + 512, :3] = n
    def image(n, arr):
        im = bpy.data.images.new(n, W, H, alpha=True, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; im.pixels.foreach_set(arr[::-1].ravel()); im.update(); return im
    imgs = image('col', col), image('nrm', nm)
    # leaves: 4 x 6 grid each
    U, V = np.meshgrid(np.linspace(-0.5, 0.5, 5), np.linspace(0, 1, 7)); U, V = U.ravel(), V.ravel(); nv = len(U); quads = np.array([[j * 5 + i, j * 5 + i + 1, (j + 1) * 5 + i + 1, (j + 1) * 5 + i] for j in range(6) for i in range(4)])
    P, F, UV, A = [], [], [], []
    ct, st = math.cos(math.radians(tilt)), math.sin(math.radians(tilt)); R = np.array([[ct, 0, st], [0, 1, 0], [-st, 0, ct]])
    for i, (p, d, n, L, sp, idr, tint, fold, curl, kind, wid) in enumerate(t.leaves):
        s = np.cross(d, n); v = V - 0.03; q = p + np.outer(v * L, d) + np.outer(U * L * wid, s) + np.outer(np.abs(U) * L * math.tan(np.clip(fold, -0.5, 0.7)) - curl * L * v * np.abs(v), n)
        k = names.index(sp); cx, cy = k % cols, k // cols; P.append(q @ R.T); F.append(quads + i * nv); UV.append(np.stack([(cx + U + 0.5) / cols, 1 - (cy + 1 - V) / rows], 1)); A.append(np.tile([idr, kind, tint, 1.0], (nv, 1)))
    objs = []
    def mesh(name, P, F, UV, A):
        m = bpy.data.meshes.new(name); m.vertices.add(len(P)); m.vertices.foreach_set('co', P.astype(np.float32).ravel()); m.loops.add(F.size); m.loops.foreach_set('vertex_index', F.ravel().astype(np.int32)); m.polygons.add(len(F)); m.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype=np.int32))
        m.polygons.foreach_set('loop_total', np.full(len(F), 4, np.int32)); uv = m.uv_layers.new(name='uv'); uv.data.foreach_set('uv', UV[F.ravel()].astype(np.float32).ravel()); at = m.attributes.new('leaf', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', A.astype(np.float32).ravel())
        m.update(calc_edges=True); m.validate(); m.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); objs.append(o); return o
    leaf = mesh('leaves', np.concatenate(P), np.concatenate(F), np.concatenate(UV), np.concatenate(A)) if P else None
    P, F, A, base = [], [], [], 0; K = 5; px = t.size / 512
    for pts, r0, r1, c in t.tubes:
        n = len(pts); d = np.gradient(pts, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; s = np.cross(d, [0.21, 0.13, 0.97]); s /= np.linalg.norm(s, axis=1, keepdims=True) + 1e-9; q = np.cross(d, s); rr = np.maximum(np.linspace(r0, r1, n), 0.55 * px if c != 1 else 0.4 * px)
        for j in range(K): a = 2 * math.pi * j / K; P.append((pts + s * (math.cos(a) * rr)[:, None] + q * (math.sin(a) * rr)[:, None]) @ R.T)
        idx = lambda j, i: base + (j % K) * n + i
        F.append(np.array([[idx(j, i), idx(j + 1, i), idx(j + 1, i + 1), idx(j, i + 1)] for j in range(K) for i in range(n - 1)])); w = WOODCOL[c]; A.append(np.tile([*w, 0.0 if c == 0 else (0.35 if c in (1,) else 0.1 if c in (2, 3) else 0.3 + 0.13 * (c % 10))], (n * K, 1))); base += n * K
    wood = mesh('wood', np.concatenate(P), np.concatenate(F), np.zeros((base, 2)), np.concatenate(A)) if P else None
    return leaf, wood, imgs


def materials(imgs):
    """One emission material per output, for leaves and for wood, plus a white one for occlusion."""
    out = {}
    for what in ('leaf', 'wood'):
        for mode in ('alb', 'nrm', 'id', 'occ', 'sun'):
            m = bpy.data.materials.new(f'{what}_{mode}'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = lambda k, **kw: (lambda n: ([setattr(n, a, b) for a, b in kw.items()], n)[1])(nt.nodes.new(k)); L = nt.links.new
            end = N('ShaderNodeOutputMaterial'); at = N('ShaderNodeAttribute', attribute_name='leaf'); geo = N('ShaderNodeNewGeometry'); em = N('ShaderNodeEmission'); sh = em.outputs[0]; nrm = geo.outputs['Normal']
            if what == 'leaf':
                tx = N('ShaderNodeTexImage', image=imgs[0], interpolation='Cubic', extension='EXTEND'); uv = N('ShaderNodeUVMap', uv_map='uv'); L(uv.outputs[0], tx.inputs[0]); nt_ = N('ShaderNodeTexImage', image=imgs[1], extension='EXTEND'); L(uv.outputs[0], nt_.inputs[0]); nn = N('ShaderNodeNormalMap', uv_map='uv'); nn.inputs[0].default_value = 0.7; L(nt_.outputs[0], nn.inputs[1]); nrm = nn.outputs[0]
                sep = N('ShaderNodeSeparateColor'); L(at.outputs['Color'], sep.inputs[0])
            if mode == 'alb':
                if what == 'leaf':
                    # underside: paler and greyer
                    und = N('ShaderNodeMix', data_type='RGBA'); hs = N('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.72; hs.inputs['Value'].default_value = 1.45; L(tx.outputs[0], hs.inputs['Color']); flag = N('ShaderNodeMath', operation='MULTIPLY'); inv = N('ShaderNodeMath', operation='SUBTRACT'); inv.inputs[0].default_value = 1; L(sep.outputs[1], inv.inputs[1]); L(geo.outputs['Backfacing'], flag.inputs[0]); L(inv.outputs[0], flag.inputs[1])
                    L(flag.outputs[0], und.inputs[0]); L(tx.outputs[0], und.inputs[6]); L(hs.outputs[0], und.inputs[7]); mu = N('ShaderNodeVectorMath', operation='SCALE'); L(und.outputs[2], mu.inputs[0]); L(sep.outputs[2], mu.inputs['Scale']); L(mu.outputs[0], em.inputs[0])
                else:
                    ns = N('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 60; mr = N('ShaderNodeMapRange'); mr.inputs[3].default_value = 0.7; mr.inputs[4].default_value = 1.35; L(ns.outputs[0], mr.inputs[0]); mu = N('ShaderNodeVectorMath', operation='SCALE'); L(at.outputs['Color'], mu.inputs[0]); L(mr.outputs[0], mu.inputs['Scale']); L(mu.outputs[0], em.inputs[0])
            elif mode == 'nrm':
                a = N('ShaderNodeVectorMath', operation='MULTIPLY_ADD'); a.inputs[1].default_value = (0.5, 0.5, 0.5); a.inputs[2].default_value = (0.5, 0.5, 0.5); L(nrm, a.inputs[0]); L(a.outputs[0], em.inputs[0])
            elif mode == 'id':
                if what == 'leaf':
                    # flower 0.1, leaves 0.25..1; green channel = seen from below
                    c = N('ShaderNodeMapRange'); c.inputs[3].default_value = 0.25; c.inputs[4].default_value = 1; L(sep.outputs[0], c.inputs[0]); mx = N('ShaderNodeMix'); L(sep.outputs[1], mx.inputs[0]); L(c.outputs[0], mx.inputs[2]); mx.inputs[3].default_value = 0.1; cb = N('ShaderNodeCombineColor'); L(mx.outputs[0], cb.inputs[0]); L(geo.outputs['Backfacing'], cb.inputs[1]); L(cb.outputs[0], em.inputs[0])
                else: cb = N('ShaderNodeCombineColor'); L(at.outputs['Alpha'], cb.inputs[0]); L(cb.outputs[0], em.inputs[0])
            else:
                df = N('ShaderNodeBsdfDiffuse'); df.inputs[0].default_value = (0.5, 0.5, 0.5, 1); L(nrm, df.inputs['Normal']); sh = df.outputs[0]
                if mode == 'sun' and what == 'leaf': tl = N('ShaderNodeBsdfTranslucent'); tl.inputs[0].default_value = (0.2, 0.2, 0.2, 1); ad = N('ShaderNodeAddShader'); L(sh, ad.inputs[0]); L(tl.outputs[0], ad.inputs[1]); sh = ad.outputs[0]
            if what == 'leaf':
                tr = N('ShaderNodeBsdfTransparent'); mix = N('ShaderNodeMixShader'); cut = N('ShaderNodeMapRange'); cut.inputs[1].default_value = 0.35; cut.inputs[2].default_value = 0.65; L(tx.outputs[1], cut.inputs[0]); L(cut.outputs[0], mix.inputs[0]); L(tr.outputs[0], mix.inputs[1]); L(sh, mix.inputs[2]); sh = mix.outputs[0]
            L(sh, end.inputs[0]); out[what, mode] = m
    return out


def setup(size):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA'):
        try: p.compute_device_type = kind; p.get_devices(); break
        except TypeError: pass
    for d in p.devices: d.use = d.type != 'CPU'
    c = sc.cycles; c.device = 'GPU'; c.samples = 48; c.use_denoising = False; c.max_bounces = 1; c.transparent_max_bounces = 48; c.pixel_filter_type = 'BLACKMAN_HARRIS'; c.filter_width = 1.2; c.use_adaptive_sampling = False
    r = sc.render; r.resolution_x = r.resolution_y = RES; r.film_transparent = True; r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_mode = 'RGBA'; r.image_settings.color_depth = '32'; r.use_persistent_data = False; sc.view_settings.view_transform = 'Raw'
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = size; cam.clip_end = 40; o = bpy.data.objects.new('c', cam); o.location = (0, size / 2, 20); sc.collection.objects.link(o); sc.camera = o
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1)
    # the sun for the light pattern stands over the outer end of the twig, 40 degrees from the vertical of its upper side
    s = bpy.data.lights.new('sun', 'SUN'); s.energy = 2 * math.pi; s.angle = 0.02; o = bpy.data.objects.new('sun', s); o.rotation_mode = 'QUATERNION'; from mathutils import Vector; o.rotation_quaternion = Vector((0.38, 0.52, 0.80)).to_track_quat('Z', 'Y'); sc.collection.objects.link(o); return sc


def render(sc, tmp):
    sc.render.filepath = tmp; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(tmp + '.exr'); im.colorspace_settings.name = 'Non-Color'; a = np.empty(RES * RES * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    return a.reshape(RES, RES, 4)[::-1]


def fit(t, tilt):
    """Choose the tile size so that the twig fills it, then drop the few leaves that would be cut by the border."""
    ct, st = math.cos(math.radians(tilt)), math.sin(math.radians(tilt)); ext = []
    for (p, d, n, L, *_) in t.leaves:
        s_ = np.cross(unit(d), n) * 0.33 * L; q = np.array([p, p + d * L * 0.97, p + d * L * 0.5 + s_, p + d * L * 0.5 - s_]); x = q[:, 0] * ct + q[:, 2] * st; ext.append((x.min(), x.max(), q[:, 1].min(), q[:, 1].max()))
    if not ext:
        for (pts, r0, r1, c) in t.tubes: x = pts[:, 0] * ct + pts[:, 2] * st; ext.append((x.min(), x.max(), pts[:, 1].min(), pts[:, 1].max()))
    if t.tubes and len(t.tubes) > 200 and len(t.leaves) < 5:  # needles and blades are tubes
        ext = [(min(x), max(x), min(y), max(y)) for x, y in ((pts[:, 0] * ct + pts[:, 2] * st, pts[:, 1]) for (pts, *_) in t.tubes)]
    e = np.array(ext); half = np.percentile(np.maximum(-e[:, 0], e[:, 1]), 98.5); top = np.percentile(e[:, 3], 99); t.size = float(max(2 * half, top) * 1.012); lim = t.size * 0.498
    ok = (e[:, 0] > -lim) & (e[:, 1] < lim) & (e[:, 3] < 2 * lim) & (e[:, 2] > 0.004 * t.size)
    if len(t.leaves) >= 5: t.leaves = [l for l, k in zip(t.leaves, ok) if k]
    return t.size


def bake(name):
    fn, size, nvar, tilts = TILES[name]
    for v in range(nvar):
        t0 = time.time(); t = Twig(size, 1000 + sum(map(ord, name)) * 7 + v * 31); fn(t, v); size = fit(t, tilts[v]); out = {}; sc = setup(size); leaf, wood, imgs = build(t, tilts[v]); mats = materials(imgs); tmp = os.path.join(OUT, f'_{os.getpid()}')
        for mode in ('alb', 'nrm', 'id', 'occ', 'sun'):
            sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0 if mode == 'sun' else 1; bpy.data.lights['sun'].energy = 2 * math.pi if mode == 'sun' else 0
            for o, k in ((leaf, 'leaf'), (wood, 'wood')):
                if o: o.data.materials.clear(); o.data.materials.append(mats[k, mode])
            sc.cycles.samples = 96 if mode == 'occ' else 64 if mode == 'sun' else 32; out[mode] = render(sc, tmp)
        os.remove(tmp + '.exr'); a = out['alb'][..., 3]; un = lambda x: x[..., :3] / np.maximum(x[..., 3:], 1e-4)
        alb = un(out['alb']); n = un(out['nrm']) * 2 - 1; idv = un(out['id']); occ = np.clip(un(out['occ'])[..., 0] / 0.5, 0, 1); sun = np.clip(un(out['sun'])[..., 0], 0, 2)
        np.savez_compressed(os.path.join(OUT, f'{name}_{v}.npz'), alb=alb.astype(np.float16), a=a.astype(np.float16), n=n.astype(np.float16), id=idv[..., :2].astype(np.float16), occ=occ.astype(np.float16), sun=sun.astype(np.float16), size=size)
        print(f'{name}_{v}: {size:.2f} m, {len(t.leaves)} leaves, {len(t.tubes)} tubes, cover {float((a > 0.5).mean()):.2f}, occ {float(occ[a > 0.5].mean()):.2f}, sun {float(sun[a > 0.5].mean()):.2f}, {time.time() - t0:.1f}s', flush=True)


if __name__ == '__main__':
    todo = sys.argv[1:] or list(TILES)
    for n in todo: bake(n)
