"""The figures: Robert W. Woodruff, "An American Dream" and "Dooley Goes On Forever". Own sculpting after the general idea of the works (pose, clothes, material), not copies of their surfaces;
bodies start from MIT-licensed Rocketbox avatars. Front toward -Z like every prop. Credits: docs/credits/props.md."""
import functools, hashlib, inspect, os, pickle, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import *
from materials import ID as I
from figure import Figure, Clay, about, unit
import sculpt as C
from solid import curve, smin, smax, step
REG = {}


def prop(name, lods, **kw):
    def deco(f): REG[name] = dict(fn=f, lods=lods, **kw); return f
    return deco


def mix(a, b, t): return a + (b - a) * t


def head_frame(f): r = f.R[f.ix["Head"]]; o = f.at("Head"); j = f.j[f.ix["Head"]]; return lambda x, y, z: np.stack([x - o[0], y - o[1], z - o[2]], -1) @ r + j          # world -> the head as it is in the bind pose


def head(f, h=.0022, drop=(), age=0., hair=None, brow=.0022, low=1.36, box=None, nk=.5):
    """The head in finer clay: lids, pupils, brows, mouth and, for older people, folds and jowls."""
    o = f.at("Head"); n0 = f.at("Neck") * (1 - nk) + o * nk; b0, b1 = box or ((.115, .085, .125), (.115, .225, .15)); ax = unit(o - f.at("Neck")); c = Clay(o - b0, o + b1, h); c.add(c.mesh(f.skin(keep=lambda q: q[:, 1] > low, drop=drop, fine=4), thick=.0012, soft=.75, plug=lambda x, y, z: C.disc(x, y, z, n0, ax, .085, .0034))); hf = head_frame(f); jn = lambda b: f.j[f.ix[b]]; A = np.meshgrid(*c.ax, indexing="ij"); Q = hf(*A); W = c.V; sel = (np.abs(W) < .03) & (Q[..., 2] > jn("LEye")[2] - .055); x, y, z = Q[sel].T; V = W[sel].astype(float)                 # features only near the face
    for e, s in (("LEye", 1), ("REye", -1)):
        p = jn(e).copy(); near = np.hypot(f.v[:, 0] - p[0], f.v[:, 1] - p[1]) < .008; p[2] = min(p[2], f.v[near, 2].max() - .0122) + .0016 - .0020 * (age > 0); d = np.sqrt((x - p[0]) ** 2 + (y - p[1]) ** 2 + (z - p[2]) ** 2); u = (x - p[0]) * s
        V = smax(V, -np.maximum(np.maximum(d - .0170, np.abs(y - p[1] + .0002) - .0052 + 12 * u * u), -(z - p[2] - .004)), .0018)                      # the opening between the lids
        V = np.minimum(V, d - .0124); up = np.maximum(d - .0156, -(y - p[1] - .0040 + 11 * u * u - .06 * u)); lo = np.maximum(d - .0147, y - p[1] + .0046 - 6 * u * u); V = smin(smin(V, up, .0014), lo, .0014)
        pu = np.sqrt((x - p[0] + s * .0006) ** 2 + (y - p[1] - .0006) ** 2); V = np.maximum(V, -np.maximum(pu - .0050, .0118 - d)); V = np.maximum(V, -np.maximum(pu - .0030, .0088 - d))      # iris and pupil are cut in, as sculptors do
        b = jn(("L" if s > 0 else "R") + "InnerEyebrow"); m = jn(("L" if s > 0 else "R") + "OuterEyebrow"); br = C.chain(x, y, z, [b + [s * -.004, .003, -.0025], (b + m) / 2 + [0, .007, -.0035], m + [s * .008, .001, -.0095]], [.0036, .0042, .0024], .003) - .0006 * np.sin(x * 900 + y * 500); V = smin(V, br - brow + .0016, .004)
        if age:
            n = jn("MNose"); k = jn(("L" if s > 0 else "R") + "MouthCorner"); fold = C.chain(x, y, z, [n + [s * .0165, .004, -.018], n + [s * .027, -.016, -.022], k + [s * .012, -.004, .001]], [.0020, .0026, .0014], 0); V = smax(V, -fold, .005 * age); V = smin(V, C.ell(x, y, z, (s * .046, 1.592, .062), (.020, .020, .034)), .022 * age); bag = C.chain(x, y, z, [p + [-s * .010, -.0125, .010], p + [s * .002, -.0155, .0105], p + [s * .013, -.011, .004]], .0024, .002); V = smin(V, bag, .004 * age)
    mo = [jn("RMouthCorner") + [.002, .001, -.002], (jn("RUpperlip") + jn("RMouthBottom")) / 2 + [0, 0, .002], (jn("MUpperLip") + jn("MBottomLip")) / 2 + [0, 0, .002], (jn("LUpperlip") + jn("LMouthBottom")) / 2 + [0, 0, .002], jn("LMouthCorner") + [-.002, .001, -.002]]; V = smax(V, -C.chain(x, y, z, mo, [.0012, .0021, .0023, .0021, .0012], 0), .0025)
    if age:
        for i, (yy, w) in enumerate(((1.727, .036), (1.738, .042), (1.7485, .034))): V = V + .0011 * age * np.exp(-((y - yy - .003 * np.cos(x * 60 + i)) / .0016) ** 2) * step(w, w * .5, np.abs(x)) * (z > .06)
        V = smin(V, C.ell(x, y, z, (0, 1.560, .062), (.036, .018, .040)), .02 * age)
    W[sel] = V
    if hair is not None: sel = (np.abs(W) < .03) | (Q[..., 2] < -.10); W[sel] = hair(*Q[sel].T, W[sel].astype(float))
    c.cut_at = (n0, ax); hd = f.R[f.ix["Head"]]; c.focus = (o + hd @ (jn("MNose") + [0, .014, -.02] - jn("Head")), .075, .9); return c


def strands(seed, n=256, along=2.2, across=34.):
    """Periodic noise drawn out along one direction: combed hair, brushed metal."""
    g = np.random.default_rng(seed); f = np.fft.fftfreq(n) * n; u, v = np.meshgrid(f, f, indexing="ij"); w = np.exp(-(u / across) ** 2) * (np.abs(u) > across * .28) * np.exp(-(v / along) ** 2); a = np.fft.ifft2(np.fft.fft2(g.normal(size=(n, n))) * w).real; return a / a.std()


HAIR = strands(3)
def sample(im, u, v): from scipy import ndimage as nd; n = len(im); return nd.map_coordinates(im, np.stack([u * n, v * n]), order=1, mode="grid-wrap")
def bald_sides(x, y, z, V):
    """Short hair round the sides and the back, combed backward."""
    a = np.degrees(np.arctan2(x, z - .02)); b = np.abs(a); m = step(66, 92, b) * step(1.650, 1.672, y + .025 * step(100, 150, b)) * step(1.782, 1.742, y); return V - m * (.0026 + .0008 * np.clip(sample(HAIR, y / .20 + .0009 * b, a / 360), -1.6, 1.6))


def seat(c, h, up=.010, bare=False):
    """Make room in the coarse body for the finer head: hollow out what the head fills, from a little above the cut through its neck. bare = no collar: the neck sinks gently into the finer one and ends inside it."""
    from scipy import ndimage as nd
    o, d = h.cut_at; a = np.maximum(0, np.ceil((h.lo - c.lo) / c.h).astype(int)); b = np.minimum(c.n, np.floor((h.lo + (h.n - 1) * h.h - c.lo) / c.h).astype(int)); w = tuple(slice(x, y) for x, y in zip(a, b)); G = np.meshgrid(*[(c.ax[i][w[i]] - h.lo[i]) / h.h for i in range(3)], indexing="ij"); v = nd.map_coordinates(h.V, np.stack(G), order=1); X, Y, Z = np.meshgrid(*[c.ax[i][w[i]] for i in range(3)], indexing="ij"); t = (X - o[0]) * d[0] + (Y - o[1]) * d[1] + (Z - o[2]) * d[2]
    if bare: c.V[w] = np.maximum(c.V[w] + .0045 * step(0, .012, t) * step(.025, .012, v), -np.maximum(.016 - t, v - .012)); return c
    c.V[w] = np.where(t > up, np.maximum(c.V[w], -(v - .0025)), c.V[w]); return c


def woodruff_clay(h=.004):
    """Older man in a long buttoned overcoat: right forearm forward, the left hand holds his hat at the thigh, head turned a little to his left."""
    f = Figure("Medical_Male_03"); f.turn("Spine1", (1, 0, 0), 2); f.turn("Head", (0, 1, 0), 20).turn("Head", (1, 0, 0), 5); f.turn("Neck", (0, 1, 0), 6)
    f.aim("L UpperArm", "L Forearm", (.24, -.96, -.02)); f.aim("L Forearm", "L Hand", (-.26, -.72, .64)); f.aim("R UpperArm", "R Forearm", (-.27, -.95, -.10)); f.aim("R Forearm", "R Hand", (.30, -.12, .95), 20)
    f.curl("L", 42, 18); f.curl("R", 74, 22, (.75, 1, 1.05, 1.1)); c = Clay((-.48, -.02, -.32), (.48, 1.84, .44), h); X, Y, Z = c.grid(); body = c.mesh(f.skin(drop=(2,))); c.add(body)
    # overcoat: closed front, skirt to the middle of the calf, soft folds that grow downward, overlap edge and buttons
    a = np.arctan2(X, Z - .0); g = np.clip((1.02 - Y) / .65, 0, 1); fold = g * (.007 * np.sin(a * 7 + 1.3 + Y * 1.5) + .005 * np.sin(a * 12 + Y * 3) + .004 * np.sin(a * 3 - 1)); RX, RZ = curve([(.36, .264), (.60, .254), (.95, .224), (1.10, .206), (1.22, .178), (1.34, .11)]), curve([(.36, .200), (.60, .192), (.95, .170), (1.10, .155), (1.22, .134), (1.34, .07)]); rx, rz, zc = RX(Y), RZ(Y), .010
    k = np.sqrt((X / rx) ** 2 + ((Z - zc) / rz) ** 2); skirt = smax((k - 1) * np.minimum(rx, rz) * .92 - fold, np.maximum(.365 - Y, Y - 1.33), .02); lap = np.where((X < .035) & (Z > 0), 0, .0065); skirt = skirt - np.where(Z > 0, .0065 - lap, 0); c.add(skirt.astype(np.float32), .035)
    around_ = lambda p, r: (np.array(p) - r, np.array(p) + r)
    for y in (1.17, 1.03, .89, .75): p = (-.012, y, RZ(y) + .015); c.put(lambda x, y_, z: C.ell(x, y_, z, p, (.0140, .0140, .008)), *around_(p, .03), .003)
    for s in (-1, 1): p = (s * .176, .93, .119); c.put(lambda x, y, z: C.rbox(x, y, z, p, (.072, .026, .011), .007, C.rot("y", s * 43) @ C.rot("z", s * -5)), *around_(p, .12), .004)              # pocket flaps
    c.cut(np.where((np.abs(X) < .004) & (Z < 0) & (Y < .80), -.004, .01).astype(np.float32) + np.abs(k - 1) * .05, .004)                                                                                              # vent at the back
    # hat, brim held between thumb and fingers
    hand = (f.at("L Finger11") + f.at("L Finger01")) / 2; n = unit((.42, .10, .90)); d = unit(np.cross(np.cross(n, [0, 1, 0]), n)) * -1; o = hand + d * .125 + n * .004; u = np.cross(n, d)
    def hat(X, Y, Z):
      q = np.stack([X - o[0], Y - o[1], Z - o[2]], -1); L = np.stack([q @ u, q @ d, q @ n], -1); r = np.sqrt((L[..., 0] / .86) ** 2 + L[..., 1] ** 2); z = L[..., 2]
      brim = np.maximum(r - .152, np.abs(z - .020 * (r / .15) ** 3 - .010 * (L[..., 0] / .13) ** 2) - .0042); crown = smax(r - np.interp(z, [0, .10], [.092, .078]), np.maximum(z - .105 + .030 * np.exp(-(L[..., 0] / .030) ** 2), -z), .02); band = np.maximum(r - np.interp(z, [0, .10], [.0955, .081]), np.abs(z - .017) - .014); return smin(brim, np.minimum(crown, band), .006)
    c.put(hat, o - .2, o + .2, .003); k = head(f, drop=(0, 2), age=1., hair=bald_sides); return seat(c, k), k, f


def tail_hair(x, y, z, V):
    """Hair drawn back into a loose tail that swings behind her."""
    d = (y - 1.60) * .75 - (z + .052) * .66; m = step(-.004, .006, d) * step(.128, .110, np.abs(x)); a = np.arctan2(x, y - 1.635) / (2 * np.pi); V = V - m * (.0045 + .0019 * np.clip(sample(HAIR, a + .012 * np.sin(z * 55 + x * 20), z / .5 + .1), -1.8, 1.8))
    b = z < -.095; x, y, z, o, V = x[b], y[b], z[b], V.copy(), V[b]
    for k, (dx, dy, dz, r) in enumerate(((0, 0, 0, .027), (.012, .010, -.012, .019), (-.013, -.004, -.004, .019), (.003, -.016, .010, .018), (-.007, .018, -.020, .015))): V = smin(V, C.chain(x, y, z, [(0, 1.640, -.128), (dx * .6, 1.638 + dy * .6, -.165 + dz * .5), (dx * 1.3, 1.600 + dy * 1.4, -.212 + dz), (dx * 1.7 + .010, 1.545 + dy * 1.8, -.246 + dz * 1.4), (dx * 1.8 - .004, 1.490 + dy * 2, -.262 + dz * 1.7), (dx * 1.6 - .016, 1.452 + dy * 2.2, -.290 + dz * 2)], [r * .74, r, r * 1.02, r * .86, r * .55, .004], .004) + .0016 * np.sin((x * 1.3 + z * .4) * 520 + k), .010)
    o[b] = smin(V, C.ell(x, y, z, (0, 1.641, -.134), (.019, .021, .013)), .004); return o
def short_hair(x, y, z, V):
    """Close-cropped hair over the skull."""
    d = (y - 1.685) * .80 - (z - .012) * .60; m = step(-.012, .012, d) * step(1.580, 1.630, y); r = np.sqrt(x * x + (z + .035) ** 2); a = np.arctan2(x, z + .035) / (2 * np.pi); s = r + np.maximum(1.74 - y, 0); return V - m * (.0026 + .0014 * np.clip(sample(HAIR, a + .02 * np.sin(s * 42), s / .22), -1.8, 1.8))


def shorts(f, x, y, z, side, r=(.112, .128), length=.27, n=9, seed=0.):
    """One leg of a pair of running shorts about the posed thigh: flared, with folds that run down to the hem."""
    a, b = f.at(f"{side} Thigh"), f.at(f"{side} Calf"); d = unit(b - a); u = unit(np.cross(d, [0, 0, 1])); v = np.cross(d, u); qx, qy, qz = x - a[0], y - a[1], z - a[2]; t = qx * d[0] + qy * d[1] + qz * d[2]; p, q = qx * u[0] + qy * u[1] + qz * u[2], qx * v[0] + qy * v[1] + qz * v[2]; w = np.clip(t / length, 0, 1); an = np.arctan2(q, p); R = r[0] + (r[1] - r[0]) * w + .006 * w * np.sin(an * n + seed) + .003 * w * np.sin(an * 5 + seed * 2 + t * 20)
    return smax(np.sqrt(p * p + q * q) - R, np.maximum(-.05 - t, t - length - .006 * np.sin(an * 3 + seed)), .012)


def top(x, y, z, n):
    """Loose tank top with creases that pull from the raised right arm to the other hip."""
    ax = np.abs(x); front = n[..., 2] > 0; neck = np.where(z > -.03, 1.300, 1.365) + .15 * (ax / .082) ** 3; arm = np.interp(y, [1.22, 1.26, 1.32, 1.40, 1.46], [.30, .150, .122, .108, .104]); m = step(.004, -.004, y - neck) * step(.004, -.004, ax - arm) * step(.915, .930, y)
    u = (x * .55 + (y - 1.1) * .84); w = np.sin(u * 95 + 2.2 * np.sin(x * 17 + z * 9) + 1.4 * np.sin(y * 23)); low = step(1.24, .98, y); fold = (.0006 + .0058 * low) * w * np.clip(1.1 - np.abs(z) * 2, 0, 1) + .003 * low * np.sin(np.arctan2(x, z) * 9 + y * 14); hang = .012 * low + .006 * step(.98, .925, y); return m * (.0035 + hang + fold)
def shoes(x, y, z, n): return step(.092, .084, y) * (.0065 + .0012 * np.sin(z * 260) * (y > .05) * (z > -.02)) + .0045 * step(.026, .020, y) + .004 * step(.080, .086, y) * step(.112, .104, y)


def dream_clay(h=.0045):
    """She reaches up with the ball on her fingertips, he looks up from a deep crouch. Two athletes in tank tops and shorts."""
    F = []
    for name in ("Sports_Female_02", "Sports_Female_01"):                               # same skeleton: shirt from one, bare legs from the other
        f = Figure(name); f.turn("Spine", (0, 0, 1), 5).turn("Spine1", (0, 0, 1), 6).turn("Spine1", (1, 0, 0), -6).turn("Spine2", (0, 0, 1), 4); f.turn("R Clavicle", (0, 0, 1), -24); f.aim("R UpperArm", "R Forearm", (-.40, .88, .22)).aim("R Forearm", "R Hand", (.05, .97, .16), -60); f.hand("R", (-.06, .86, -.50), (.02, .52, .85)); f.curl("R", 13, 6, (1.1, .8, .9, 1.2))
        f.aim("L UpperArm", "L Forearm", (.36, -.92, -.08)).aim("L Forearm", "L Hand", (.10, -.90, .42), 30); f.hand("L", (.02, -.95, .30), (-.90, -.10, .10)); f.curl("L", 26, 10); f.turn("Neck", (1, 0, 0), -14).turn("Neck", (0, 1, 0), -10); f.turn("Head", (0, 1, 0), -16).turn("Head", (1, 0, 0), -24)
        f.place((0, -.006, 0)); f.reach("L Thigh", "L Calf", "L Foot", (.105, .100, -.045), (0, 0, 1)).flat("L Foot", 14); f.reach("R Thigh", "R Calf", "R Foot", (-.165, .140, -.120), (-.25, 0, 1)).flat("R Foot", -14, 20).flat("R Toe0", -14); F.append(f)
    f, g = F; A = Clay((-.46, -.02, -.42), (.50, 2.36, .42), h); A.add(A.mesh(np.concatenate([f.skin(keep=lambda q: q[:, 1] > .80, drop=(2,), fine=5, wear=top), g.skin(keep=lambda q: q[:, 1] < .92, wear=shoes)]), thick=.0014, plug=lambda x, y, z: np.maximum(np.maximum(np.abs(x) - .23, np.abs(z) - .2), np.abs(y - .86) - .008))); pel = f.at("Pelvis"); A.put(lambda x, y, z: C.ell(x, y, z, pel + [0, -.005, -.010], (.166, .110, .118)), pel - .25, pel + .25, .03)
    for s, e in (("L", 0.), ("R", 1.7)): a = f.at(f"{s} Thigh"); A.put(lambda x, y, z: shorts(f, x, y, z, s, (.098, .108), .235, 7, e), a - [.24, .38, .26], a + [.24, .12, .30], .012)
    m = Figure("Sports_Male_04"); m.place((0, -.445, 0)); m.turn("Pelvis", (1, 0, 0), 14).turn("Spine", (1, 0, 0), 8).turn("Spine1", (1, 0, 0), 10).turn("Spine2", (1, 0, 0), 4); m.reach("L Thigh", "L Calf", "L Foot", (.150, .100, .335), (.35, .4, 1)).flat("L Foot", 16); m.reach("R Thigh", "R Calf", "R Foot", (-.150, .172, -.330), (-.30, -.5, 1)).flat("R Foot", -10, 52).flat("R Toe0", -10)
    m.aim("R UpperArm", "R Forearm", (-.40, -.88, -.16)).aim("R Forearm", "R Hand", (-.10, -.86, .50)); m.hand("R", (0, -.84, .54), (.75, -.30, -.40)); m.curl("R", 28, 10); m.aim("L UpperArm", "L Forearm", (.46, -.84, .28)).aim("L Forearm", "L Hand", (-.10, -.62, .78)); m.hand("L", (-.12, -.70, .70), (-.35, -.72, -.55)); m.curl("L", 30, 10); m.turn("Neck", (1, 0, 0), -24); m.turn("Head", (0, 1, 0), 12).turn("Head", (1, 0, 0), -34); m.place((-.50, .003, .16), 24)
    B = Clay(np.r_[m.p.min(0) - .16], m.p.max(0) + .20, h); B.add(B.mesh(m.skin(), thick=.0014)); w = head(f, drop=(0, 2), hair=tail_hair, low=1.30, box=((.17, .30, .34), (.17, .22, .20))); v = head(m, drop=(0,), hair=short_hair, low=1.36, box=((.17, .10, .20), (.17, .26, .20)))
    _, k, d, p = f.palm("R"); f.ball = k + d * .045 + p * .140; return seat(A, w, bare=True), seat(B, v, bare=True), w, v, [f, m]


CLAYS = {}
def figure(name, targets, scale, y0, mat="bronze", uses=()):
    """Reduce the clay once for all levels of detail; targets[level] = triangles of each block. Finished casts are kept in .cache, because sculpting takes a minute."""
    if name not in CLAYS:
        fn = globals()[name + "_clay"]; here = os.path.dirname(os.path.abspath(__file__)); key = hashlib.sha1(("".join(inspect.getsource(f) for f in (fn, head, seat, head_frame, strands, sample, *uses)) + repr((targets, mat)) + "".join(open(os.path.join(here, p), encoding="utf8").read() for p in ("figure.py", "sculpt.py", "solid.py"))).encode()).hexdigest()[:16]; p = os.path.join(here, "..", "..", ".cache", "props", "clay", f"{name}_{key}.pkl"); os.makedirs(os.path.dirname(p), exist_ok=True)
        if not os.path.exists(p): *c, f = fn(); pickle.dump(([k.levels([(t[i], e) for t, e in targets], I[mat]) for i, k in enumerate(c)], [getattr(k, "ball", None) for k in (f if isinstance(f, list) else [f])]), open(p, "wb"))
        CLAYS[name] = pickle.load(open(p, "rb"))
    return lambda q: join([l[q] for l in CLAYS[name][0]]).scale(scale).move(0, y0, 0).ry(180)


def plinth(q, w, d, h, cap=.05, plate=True):
    g = I["granite"]; m = [box(w, h - cap, d, .012 if q == 0 else 0, g, foot=True), box(w - .08, cap, d - .08, .010 if q == 0 else 0, g, (0, h - cap, 0))]; return join(m + ([box(.36, .17, .010, .002, I["bronze"], (0, h * .5 - .10, -d / 2 - .004))] if plate and q < 2 else []))


STATUE = dict(near=2, proxy=1)
@prop("statue_woodruff", (9, 26, 70, 260), box=(1.1, 2.3, 1.0), shade=1.5, **STATUE)
def statue_woodruff(q): return join([figure("woodruff", (((4600, 2800), .0012), ((1400, 600), .005), ((400, 130), .016), ((130, 28), .05)), 1.12, .30, uses=(bald_sides,))(q), plinth(q, 1.10, 1.0, .30)])


@prop("statue_dream", (9, 26, 70, 260), box=(1.7, 2.9, 1.6), shade=2.0, **STATUE)
def statue_dream(q):
    f = figure("dream", (((3000, 2500, 2100, 2100), .0012), ((800, 680, 420, 380), .005), ((240, 200, 110, 100), .016), ((72, 60, 26, 26), .05)), 1.12, .46, uses=(tail_hair, short_hair, shorts, top, shoes))(q); g, b = I["granite"], I["bronze"]; ball = CLAYS["dream"][1][0]
    k = (28, 14, 9, 6)[q]; r = .122; a = np.radians(np.linspace(-90, 90, max(k // 2, 4) + 1)); s = lathe(np.c_[r * np.cos(a), r * np.sin(a)], k, b, S=70.); t = np.linspace(0, 2 * np.pi, 41)[:-1]
    seams = [] if q else [tube(np.c_[np.cos(t), np.sin(t), 0 * t] @ about(ax, w).T * (r + .0004), .0022, 5, b, closed=True) for ax, w in (((0, 1, 0), 20), ((0, 1, 0), 110), ((1, .2, 0), 82))]      # a basketball: raised seams
    n = (40, 20, 12, 8)[q]; return join([f, join([s] + seams).move(*ball).scale(1.12).move(0, .46, 0).ry(180), lathe([(.93, .40), (.93, .448), (.918, .46), (0, .46)], n, b, cap=False), box(2., .40, 2., .014 if q == 0 else 0, g, foot=True)] + ([box(.42, .20, .010, .002, b, (0, .10, -1.004))] if q < 2 else []))


# ---- Dooley: a pewter skeleton that dances in a whirl of black blades --------------------------------------------------------------------------------------------------------
def skull_field(x, y, z):
    """Skull with the lower jaw, about 0.21 m high; origin at the hinge of the neck, face toward +Z."""
    ax = np.abs(x); d = C.ell(x, y, z, (0, .070, -.012), (.0715, .0720, .0905)); d = smin(d, C.ell(x, y, z, (0, .072, .042), (.056, .046, .044)), .022); d = smin(d, C.ell(ax, y, z, (.045, .046, -.030), (.026, .034, .040)), .015)      # vault, brow, side
    d = smin(d, C.rbox(x, y, z, (0, -.012, .052), (.0265, .034, .022), .014), .014); d = smin(d, C.chain(ax, y, z, [(.030, .010, .066), (.052, .008, .046), (.0625, .012, .014), (.060, .016, -.012)], [.0095, .0080, .0052, .0050], .006), .008)                      # upper jaw, cheek bones
    d = smin(d, C.chain(ax, y, z, [(.012, .046, .080), (.030, .053, .074), (.050, .040, .056)], [.0070, .0075, .0062], .006), .008); d = smin(d, C.cap(x, y, z, (0, .038, .083), (0, .016, .089), .0062, .0052), .006)                                             # brow ridge, nasal bone
    d = smax(d, -C.ell(ax, y, z, (.0320, .0250, .0740), (.0192, .0172, .0290), C.rot("z", 8)), .004); d = smax(d, -C.ell(x, y, z, (0, -.0010, .0800), (.0108, .0145, .020)), .003); d = smax(d, -C.ell(ax, y, z, (.0050, -.0110, .0800), (.0066, .0070, .020)), .003)      # eyes, nose
    d = smax(d, -C.ell(ax, y, z, (.0640, .040, .024), (.012, .030, .026)), .010); d = smax(d, -C.ell(ax, y, z, (.042, -.022, .030), (.014, .024, .022)), .008)                                                                                                      # temples, below the cheek
    a = np.arctan2(ax, z - .036); r = np.hypot(x, z - .036); up = np.maximum(np.abs(r - .0385) - .0050, np.abs(y + .0390) - .0100) + .0016 * (np.abs(np.sin(a * 11.5)) < .18); lo = np.maximum(np.abs(r - .0365) - .0048, np.abs(y + .0610) - .0092) + .0016 * (np.abs(np.sin(a * 12)) < .18); arc = np.maximum(a - 1.75, 0) * .035; d = smin(d, up + arc, .003)
    j = C.chain(ax, y, z, [(.0585, .002, -.004), (.0555, -.040, .000), (.0480, -.072, .012), (.0300, -.087, .050), (0, -.090, .070)], [.0062, .0085, .0098, .0100, .0118], .010); j = smin(j, C.ell(x, y, z, (0, -.092, .071), (.018, .012, .011)), .008); j = smin(j, lo + arc, .004); return np.minimum(d, j)
def pelvis_field(x, y, z):
    """Hip bone: two flared wings, sacrum, sockets and the ring below. Origin between the hip joints."""
    ax = np.abs(x); R = C.rot("y", 38) @ C.rot("z", -18) @ C.rot("x", 12); w = C.ell(ax, y, z, (.082, .072, -.012), (.070, .082, .030), R); w = smax(w, -C.ell(ax, y, z, (.050, .092, .030), (.066, .086, .036), R), .006); w = smin(w, C.chain(ax, y, z, [(.052, .118, -.062), (.088, .154, -.030), (.126, .140, .018), (.128, .100, .044)], .0088, .008), .010)
    s = smin(C.ell(x, y, z, (0, .080, -.066), (.050, .055, .020)), C.chain(x, y, z, [(0, .070, -.070), (0, .010, -.082), (0, -.030, -.066)], [.030, .017, .007], .02), .015); g = C.chain(ax, y, z, [(.092, .012, .000), (.060, .006, .036), (.012, -.012, .052)], [.024, .012, .012], .010); g = smin(g, C.chain(ax, y, z, [(.092, .000, -.010), (.076, -.062, -.026), (.050, -.080, .004), (.014, -.022, .050)], [.022, .016, .013, .010], .010), .010); d = smin(smin(w, s, .012), g, .012); return smax(d, -(np.sqrt((ax - .118) ** 2 + (y - .002) ** 2 + (z - .004) ** 2) - .024), .004)
def costume_field(x, y, z):
    """The cloth that is tied round the foot of the cane: a slack bundle with deep folds."""
    t = np.clip(y / .46, 0, 1); cx, cz = .035 * (1 - t) - .020 * np.sin(np.pi * t), .018 * np.sin(np.pi * t); a, r = np.arctan2(z - cz, x - cx), np.hypot((x - cx) / 1.25, (z - cz) / .80); w = .016 + .062 * np.sin(np.pi * np.clip(t * .94 + .06, 0, 1) ** .72) ** .8 + .030 * np.clip(t * 9 - 8.0, 0, 1); f = np.sin(a * 5 + 6.0 * t + 1.1 * np.sin(a * 2 + 9 * t)); return np.maximum((r - w * (1 + .20 * f + .08 * np.sin(a * 11 - 13 * t))) * .62, np.maximum(y - .47 - .018 * f, -y - .003))
POSE = dict(P=(0, 1.420, 0), C7=(.045, 1.905, -.045), SK=(.030, 1.985, .020), RS=(-.150, 1.830, .010), RE=(-.420, 1.775, .100), RW=(-.655, 1.600, .230), LS=(.215, 1.872, -.020), LE=(.495, 1.905, .085), LW=(.735, 1.970, .150), RH=(-.112, 1.392, .012), RK=(-.070, .985, .095), RA=(.095, .930, -.285), LH=(.106, 1.432, .000), LK=(.052, 1.022, .150), LA=(-.120, .652, .055))
def long_bone(a, b, r, ra, rb, n, m, bow=(0, 0, 0)):
    a, b = np.array(a, float), np.array(b, float); t = np.array([0, .02, .06, .14, .35, .65, .86, .94, .98, 1]) if n > 4 else np.array([0, .08, .5, .92, 1]); R = np.array([.55 * ra, ra, ra * .92, r * 1.12, r, r * .96, r * 1.12, rb * .9, rb, .55 * rb]) if n > 4 else np.array([ra * .8, ra, r, rb, rb * .8]); return tube(a + (b - a) * t[:, None] + np.array(bow) * np.sin(np.pi * t)[:, None], R, n, m)
def finger(o, d, u, l, n, m, r=.0062, curl=.35):
    """Three little bones with knuckles; d = direction, u = the way it bends."""
    p = [np.array(o, float)]; d = unit(d); q = []; a = 0
    for i, k in enumerate(l):
        e = p[-1] + (d * np.cos(a) + np.array(u) * np.sin(a)) * k; f = [0, .22, .78] if n > 3 else [0, .5]; q += [(p[-1] + (e - p[-1]) * t, s) for t, s in zip(f, (1.45, .85, .80) if n > 3 else (1.3, .8))]; p.append(e); a += curl
    q.append((p[-1], .6)); return tube([x[0] for x in q], [r * x[1] * (1 - .25 * i / len(q)) for i, x in enumerate(q)], n, m)
def bony_hand(w, fwd, back, side, q, m, curl=.3, spread=.16):
    """w = wrist, fwd = along the fingers, back = back of the hand, side = toward the thumb."""
    w, fwd, back, side = np.array(w, float), unit(fwd), unit(back), unit(side); n = (4, 3, 3)[min(q, 2)]; o = [box(.052, .030, .024, .008 if q == 0 else 0, m, (0, -.004, 0))]; R = np.stack([side, fwd, back], 1); o = [Mesh(o[0].P @ R.T + w + fwd * .012, o[0].T, o[0].M, 0, 50.)]
    if q > 1: return join(o + [tube([w + fwd * .02, w + fwd * .16], [.03, .02], 3, m)])
    for i, (s, l) in enumerate(((.55, .92), (.20, 1.), (-.16, .95), (-.50, .78))): d = unit(fwd + side * s * spread * 2); k = w + fwd * .030 + side * s * .036; o.append(finger(k, d, -back, [.062 * l, .040 * l, .026 * l, .018 * l], n, m, .0082, curl))
    return join(o + [finger(w + fwd * .020 + side * .028, unit(side + fwd * .7), -back, [.036, .032, .024], n, m, .0088, curl * .6)])
def bony_foot(a, toe, q, m):
    """a = ankle, toe = where the middle toe ends."""
    a, toe = np.array(a, float), np.array(toe, float); d = unit(toe - a); up = unit(np.cross(np.cross(d, [0, 1, 0]), d)); s = np.cross(d, up); L = np.linalg.norm(toe - a); n = (4, 3, 3)[min(q, 2)]; o = [tube([a + up * .01, a + d * .03 - up * .020, a + d * .085 - up * .022], [.026, .030, .022], n, m), tube([a + d * .015 - up * .018, a - d * .052 - up * .045], [.024, .021], n, m)]
    if q > 1: return join(o + [tube([a + d * .08 - up * .02, toe], [.03, .018], 3, m)])
    return join(o + [finger(a + d * .080 - up * .022 + s * k * .014, d + s * k * .11, -up, [L * .44 * l, L * .17 * l, L * .10 * l], n, m, .0100 if k < 1.5 else .0125, .10) for k, l in ((-2, .84), (-1, .92), (0, 1.), (1, 1.04), (2, 1.05))])
def blade(p, w, nrm, q, m, tip=.9, t=.0045):
    """Curved steel leaf along four control points; w = greatest width, nrm = the side it shows in the middle."""
    k = (15, 9, 5, 2)[q]; c = bezier(*p, k); u = np.linspace(0, 1, k + 1) ** .92; W = w * .90 * (.13 + .87 * np.sin(np.pi * u ** (1.45 * tip)) ** .80) * .5; W[-1] = w * .10; d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); s = np.cross(d, nrm); s /= np.linalg.norm(s, axis=1, keepdims=True); n = np.cross(s, d); L, R = c - s * W[:, None], c + s * W[:, None]; b = n * (W * .16)[:, None]; T = n * t; g = []
    for i in range(k):
        j = i + 1; A = [(L[i] + T[i], (c + b + T)[i], (c + b + T)[j], L[j] + T[j]), ((c + b + T)[i], R[i] + T[i], R[j] + T[j], (c + b + T)[j]), ((c + b)[i], L[i], L[j], (c + b)[j]), (R[i], (c + b)[i], (c + b)[j], R[j])]; g += A + ([(L[i], L[i] + T[i], L[j] + T[j], L[j]), (R[i] + T[i], R[i], R[j], R[j] + T[j])] if q == 0 else [])
    return Mesh(np.array(g), None, m, 0, 40.)


def skeleton(q):
    """The figure itself in metres, front toward +Z, standing on the slab."""
    m = I["skeleton"]; J = {k: np.array(v, float) for k, v in POSE.items()}; n = (7, 5, 4, 3)[q]; o = [move_rot(BONES["skull"][q], C.rot("z", 11) @ C.rot("y", -10) @ C.rot("x", 8), J["SK"]), move_rot(BONES["pelvis"][q], C.rot("z", 9) @ C.rot("y", -14) @ C.rot("x", 6), J["P"] + [0, -.02, 0])]
    sp = spline([(-.004, 1.470, -.066), (-.012, 1.560, -.028), (.006, 1.680, -.052), (.034, 1.800, -.088), J["C7"], (.044, 1.950, -.016), J["SK"] + [0, -.004, -.008]], 8); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(sp, axis=0), axis=1))]; at = lambda t: np.stack([np.interp(t * L[-1], L, sp[:, i]) for i in range(3)], -1); nv = 22
    if q == 0: tt = (np.arange(nv * 3) + .5) / (nv * 3); rr = np.tile([.62, 1.05, 1.05], nv) * np.interp(tt, [0, .4, 1], [.025, .021, .013]); o.append(tube(at(tt), rr, 6, m)); o += [tube([at(t) + [0, 0, -.012], at(t) + [0, -.014, -.046 * (1.2 - t)]], [.0075, .004], 3, m) for t in (np.arange(1, nv - 3) + .5) / nv]
    else: o.append(tube(at(np.linspace(0, 1, (0, 22, 9, 4)[q])), (0, .021, .019, .022)[q], (0, 5, 4, 3)[q], m))
    for i in range(10 if q < 2 else 5 if q == 2 else 0):                                 # ribs: out of the spine, round the chest, up to the breast bone
        k = i if q < 2 else i * 2; t = .74 - k * .040; b = at(t); w = np.interp(k, [0, 2, 6, 9], [.066, .100, .128, .116]); dp = np.interp(k, [0, 3, 9], [.090, .132, .140]); dr = np.interp(k, [0, 9], [.045, .105]); st = np.array([.040, 1.838 - k * .024, .062 + min(k, 6) * .007]) if k < 7 else np.array([.030 , 1.690 - (k - 7) * .026, .066]); 
        for s in (-1, 1): e = st + [s * (.012 if k < 7 else .055 + .018 * (k - 7)), 0, 0 if k < 7 else -.022 * (k - 7)]; c = b * .5 + st * .5; a = np.linspace(0, 1, (9, 6, 5)[q]); ang = np.pi * (1 - a); pth = np.c_[c[0] + s * w * np.sin(np.pi * a) ** .62, b[1] - dr * np.sin(a * np.pi * .72) ** 1.3, c[2] + dp * .62 * np.cos(ang)]; pth = pth + (b - pth[0]) * (1 - a)[:, None] ** 3 + (e - pth[-1]) * (a[:, None] ** 3); o.append(tube(pth, .0084 if q < 2 else .012, (4, 3, 3)[q], m, flat=(1.25, .75) if q == 0 else None))
    st = [(.042, 1.850, .058), (.041, 1.800, .078), (.036, 1.720, .094), (.033, 1.678, .092)]; o.append(tube(st, [.020, .016, .015, .006], (6, 5, 3, 3)[q], m, flat=(1.2, .45) if q < 2 else None))
    for s, S in ((-1, "RS"), (1, "LS")):
        o.append(tube(bezier((.042 + s * .022, 1.856, .060), (.04 + s * .08, 1.870, .075), (J[S] * .5 + np.array([.04, 1.86, .02]) * .5) + [0, .03, .0], J[S] + [0, .020, -.006], (8, 5, 2, 1)[q]), .0085, (6, 4, 3, 3)[q], m))
        if q < 3: c = J[S] + [-s * .085, -.085, -.075]; V = np.array([[J[S] + [-s * .012, .008, -.030], J[S] + [-s * .070, .030, -.085], J[S] + [-s * .125, .010, -.095]], [J[S] + [-s * .030, -.040, -.050], c + [0, .030, -.016], J[S] + [-s * .130, -.060, -.100]], [J[S] + [-s * .070, -.120, -.070], J[S] + [-s * .088, -.150, -.080], J[S] + [-s * .110, -.150, -.090]]]); g = [(V[a, b], V[a, b + 1], V[a + 1, b + 1], V[a + 1, b]) for a in range(2) for b in range(2)]; o.append(Mesh(np.array(g + [x[::-1] for x in g]), None, m, 0, 40.)); o.append(tube([J[S] + [-s * .130, .004, -.098], J[S] + [-s * .060, .030, -.092], J[S] + [s * .008, .034, -.016]], [.005, .008, .009], (5, 4, 3)[q], m))
    for A, E, W, s in (("RS", "RE", "RW", -1), ("LS", "LE", "LW", 1)): u = np.array([0, .012, 0]); o += [long_bone(J[A], J[E], .0138, .0255, .0215, n, m), long_bone(J[E] + u, J[W] + u * .8, .0092, .0155, .0125, max(n - 2, 3), m, (0, .010, 0)), long_bone(J[E] - u, J[W] - u * .8, .0092, .0130, .0145, max(n - 2, 3), m, (0, -.008, .006))] if q < 3 else [tube([J[A], J[E], J[W]], .018, 3, m)]
    for H, K, A, T, s in (("RH", "RK", "RA", (.120, .765, -.330), -1), ("LH", "LK", "LA", (-.180, .490, .175), 1)):
        h = J[H] + [s * .040, -.030, .005]; o += [long_bone(h, J[K], .0170, .0215, .0325, n, m, (0, 0, .018))] if q < 3 else [tube([J[H], J[K], J[A]], .024, 3, m)]
        if q < 3: o += [tube([J[H], J[H] + [s * .024, -.010, .002], h], [.024, .015, .014], n, m), long_bone(J[K] + [-s * .004, -.030, -.004], J[A], .0148, .0305, .0205, n, m, (0, 0, .010)), long_bone(J[K] + [s * .026, -.045, -.016], J[A] + [s * .020, .010, -.006], .0076, .0110, .0110, max(n - 3, 3), m), tube([J[K] + [0, .010, .022], J[K] + [0, -.004, .034], J[K] + [0, -.020, .026]], [.008, .016, .007], max(n - 1, 3), m), bony_foot(J[A], T, q, m)]
    if q < 3: o += [bony_hand(J["LW"], (.90, .16, .24), (.05, .80, -.55), (-.18, .36, .70), q, m, .16, .34), bony_hand(J["RW"], (-.62, -.70, .34), (-.55, .45, .30), (.40, -.10, .86), q, m, .30, .12)]
    return join(o)


def move_rot(g, R, t): r = g.copy(); r.P = g.P @ np.asarray(R).T + np.asarray(t); r.N = None if g.N is None else g.N @ np.asarray(R).T; return r
class _Bones(dict):
    def __missing__(s, k):
        m = I["skeleton"]; s["skull"] = C.levels(skull_field, (-.092, -.115, -.112), (.092, .155, .108), .0026, ((1150, .0010), (340, .004), (90, .012), (22, .05)), m, wrap=C.streaks); s["pelvis"] = C.levels(pelvis_field, (-.165, -.115, -.115), (.165, .180, .085), .0034, ((560, .0012), (180, .005), (50, .015), (14, .06)), m, wrap=C.streaks); return s[k]
BONES = _Bones()
BLADES = [((-.10, 1.55, -.20), (-.50, 1.72, -.36), (-.66, 2.06, -.30), (-.54, 2.34, -.12), .085, (.7, .1, 1)), ((-.06, 1.75, -.18), (-.34, 1.96, -.32), (-.40, 2.22, -.24), (-.26, 2.46, -.06), .100, (.5, .2, 1)), ((.02, 1.85, -.20), (-.12, 2.20, -.34), (.02, 2.46, -.26), (.26, 2.62, -.08), .120, (.2, -.3, 1)),
          ((.10, 1.80, -.22), (.08, 2.24, -.34), (.34, 2.56, -.26), (.74, 2.66, -.06), .140, (0, -.5, 1)), ((.14, 1.72, -.22), (.22, 2.14, -.36), (.52, 2.42, -.28), (.96, 2.60, -.10), .150, (.1, -.6, 1)), ((.16, 1.66, -.20), (.34, 2.00, -.36), (.66, 2.26, -.30), (1.08, 2.42, -.14), .150, (.1, -.7, 1)), ((.18, 1.60, -.18), (.44, 1.86, -.36), (.76, 2.06, -.32), (1.06, 2.20, -.12), .140, (.1, -.8, 1)),
          ((.18, 1.52, -.16), (.46, 1.70, -.34), (.80, 1.78, -.30), (1.10, 1.90, -.10), .130, (.1, -.9, 1)), ((.16, 1.44, -.14), (.44, 1.50, -.32), (.74, 1.52, -.26), (.96, 1.68, -.06), .115, (.1, -.9, 1)), ((.12, 1.36, -.14), (.36, 1.28, -.32), (.60, 1.30, -.24), (.78, 1.46, -.06), .100, (0, -1, .8)), ((-.12, 1.46, -.16), (-.44, 1.44, -.32), (-.68, 1.56, -.22), (-.78, 1.82, -.04), .090, (.6, -.4, 1)), ((.06, 1.92, -.16), (.18, 2.28, -.22), (.44, 2.40, -.12), (.70, 2.34, .04), .110, (0, -1, .6))]
ARCS = [((-.62, .0, .10), (-1.02, .62, .05), (-.80, 1.32, -.06), (-.14, 1.56, -.17), .070, (.7, 0, .7)), ((-.34, .0, -.30), (-.72, .66, -.46), (-.42, 1.40, -.34), (.02, 1.72, -.19), .064, (.2, 0, 1)), ((.36, .0, -.32), (.86, .60, -.44), (.62, 1.34, -.34), (.06, 1.60, -.18), .070, (-.2, 0, 1)), ((.66, .0, .14), (1.00, .70, .10), (.66, 1.42, -.06), (.10, 1.50, -.17), .076, (-.7, 0, .7)), ((.12, .40, .20), (.62, .80, .30), (.48, 1.30, .02), (.08, 1.44, -.16), .060, (-.4, 0, 1)), ((-.10, .42, .24), (-.52, .84, .34), (-.42, 1.26, .04), (-.04, 1.42, -.14), .056, (.4, 0, 1)), ((.50, .0, .36), (.40, .50, .40), (.66, 1.02, .20), (.20, 1.36, -.12), .058, (-.3, 0, 1))]
@prop("statue_dooley", (8, 22, 60, 240), box=(2.2, 2.7, 1.2), shade=1.4, **STATUE)
def statue_dooley(q):
    k, s = I["black"], I["steel"]; o = [skeleton(q)]; o += [blade(b[:4], b[4], b[5], q, k) for b in (BLADES if q < 3 else BLADES[::2])]; o += [tube(bezier(*a[:4], (22, 11, 6, 3)[q]), a[4] * .5, (4 if q < 2 else 3), k, flat=(1., .22), S=40.) for a in (ARCS if q < 3 else ARCS[:4])]
    # hat held upside down by the brim, and the cane that carries it
    h = lathe([(0, -.146), (.034, -.142), (.064, -.126), (.085, -.096), (.094, -.050), (.095, 0), (.140, .006), (.164, .024), (.160, .030), (.136, .013), (.089, .006), (.086, -.050), (.060, -.116), (0, -.134)] if q < 2 else [(0, -.146), (.070, -.118), (.095, -.04), (.095, 0), (.164, .024)], (28, 14, 7, 5)[q], k, cap=False, S=40.); hp = np.array([-.735, 1.462, .285]); o.append(move_rot(h, C.rot("z", 8) @ C.rot("x", -10), hp)); o.append(tube([hp + [0, -.15, 0], hp + [.012, -.70, .002], hp + [.004, -1.10 if q < 3 else -1.462, .012]], [.011, .012, .013], (7, 5, 3, 3)[q], k))
    for w, h0, h1, d, at, ry in ((.78, .40, .54, .62, (.0, 0, .05), 12), (.34, .06, .34, .40, (.52, 0, .30), -20)): b = box(w, 1., d, .010 if q == 0 else 0, k, foot=True); y = b.P[..., 1].copy(); b.P[..., 1] = y * (h0 + (h1 - h0) * (.5 - b.P[..., 2] / d)); b.N = None; o.append(b.ry(ry).move(*at))
    if q < 3: o.append(COSTUME[q].copy().move(-.735, 0, .30))
    return shade(join(o)).ry(180)
class _Costume(dict):
    def __missing__(s, k): r = C.levels(costume_field, (-.16, -.02, -.14), (.20, .52, .16), .0065, ((520, .002), (150, .007), (36, .03)), I["black"], wrap=C.streaks); [s.__setitem__(i, g) for i, g in enumerate(r)]; return s[k]
COSTUME = _Costume()


def surfaces(*clays):
    """Several blocks of clay as one point and triangle list."""
    P, N, T, k = [], [], [], 0
    for c in clays: p, n, t = c.surface(); P.append(p); N.append(n); T.append(t + k); k += len(p)
    return np.concatenate(P), np.concatenate(N), np.concatenate(T)


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".cache", "props")); import raster, time
    for w in sys.argv[1:]:
        t = time.time(); *c, f = globals()[w + "_clay"](); p, n, tt = surfaces(*c); print(w, len(tt), "triangles", round(time.time() - t, 1), "s"); raster.look(f".cache/props/shots/st_{w}.jpg", p, n, tt, (0, 40, 90, 180, -60), 400); fs = f if isinstance(f, (list, tuple)) else [f]
        for i, g in enumerate(fs): e = g.at("Head") + [0, .08, 0]; Q = g.R[g.ix["Head"]]; raster.look(f".cache/props/shots/st_{w}_face{i}.jpg", (p - e) @ Q, n @ Q, tt, (0, 30, 75, 180), 420, H=.34, c=(0, 0, 0), ratio=1.1); raster.look(f".cache/props/shots/st_{w}_head{i}.jpg", p, n, tt, (0, 25, 70, 160), 420, H=.34, c=e, ratio=1.1); raster.look(f".cache/props/shots/st_{w}_hand{i}.jpg", p, n, tt, (0, 60, -60), 420, H=.40, c=g.at("R Hand"), ratio=1.); raster.look(f".cache/props/shots/st_{w}_handl{i}.jpg", p, n, tt, (0, 60, -60), 420, H=.40, c=g.at("L Hand"), ratio=1.)
