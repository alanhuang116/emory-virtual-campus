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


# ---- Dooley: a cast skeleton that dances out of a whirl of dark steel blades. Frame of the prop: x to the right of the figure, y up, front -Z ------------------------------------------
def basis(front, up=(0, 1, 0)): f = unit(front); x = unit(np.cross(up, f)); return np.stack([x, np.cross(f, x), f], 1)                                  # columns: left of the figure, up, front
def put(g, R, t, s=1.): return g.tf(np.asarray(R, float) * s).move(*t)
def lay(g, a, b, L, front, side=1):
    """A bone modelled from the origin down to (0, -L, 0) between two joints. front = where its front looks; side = -1 mirrors it for the other half of the body."""
    a, b, f = (np.array(v, float) for v in (a, b, front)); y = unit(a - b); f = unit(f - y * (f @ y)); return put(g, np.stack([np.cross(y, f) * side, y, f], 1), a, np.linalg.norm(a - b) / L)
def shell(pts, t):
    """Field of a thin plate that follows a dense cloud of points; t = half its thickness."""
    from scipy.spatial import cKDTree; k = cKDTree(pts); t = np.broadcast_to(np.asarray(t, float), (len(pts),))
    def f(x, y, z): d, i = k.query(np.stack([np.ravel(x), np.ravel(y), np.ravel(z)], 1)); return (d - t[i]).reshape(np.shape(x))
    return f
def sweep(p, U, V, n, m, S=150., ph=0., cap=True):
    """Bar along a line; U and V = half axes of its section at every station, U x V along the line."""
    p, U, V = (np.asarray(v, float) for v in (p, U, V)); a = np.arange(n) / n * 2 * np.pi + ph; R = p[:, None] + U[:, None] * np.cos(a)[None, :, None] + V[:, None] * np.sin(a)[None, :, None]; j = np.arange(n); e = np.roll(j, -1); run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    q = np.stack([R[:-1][:, j], R[:-1][:, e], R[1:][:, e], R[1:][:, j]], 2).reshape(-1, 4, 3); o = [Mesh(q, None, m, 0, S)]
    if cap:
        f = []; i0, i1 = 0, n - 1
        while i1 - i0 >= 2: f.append((i0, i0 + 1, i1, i1) if i1 - i0 == 2 else (i0, i0 + 1, i1 - 1, i1)); i0 += 1; i1 -= 1
        o += [Mesh(R[-1][np.array(f)], None, m, 0, S), Mesh(R[0][np.array(f)], None, m, 0, S).flipped()]
    return join(o)
def bar(p, W, a, b, n, m, S=150., ph=0., cap=True):
    """sweep() with one half axis (length a) along W, as far as the line allows, and the other (length b) across."""
    p = np.asarray(p, float); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); W = np.broadcast_to(np.asarray(W, float), p.shape); U = W - t * (W * t).sum(1, keepdims=True); U = U / np.maximum(np.linalg.norm(U, axis=1, keepdims=True), 1e-9); k = lambda v: np.broadcast_to(np.asarray(v, float), (len(p),))[:, None]; return sweep(p, U * k(a), np.cross(t, U) * k(b), n, m, S, ph, cap)


def rod(x, y, z, pts, r, n=5):
    """Field of a round bar along a smooth line, its thickness changing evenly."""
    p = spline(pts, n); r = np.interp(np.linspace(0, len(pts) - 1, len(p)), np.arange(len(pts)), r); d = None
    for i in range(len(p) - 1): c = C.cap(x, y, z, p[i], p[i + 1], r[i], r[i + 1]); d = c if d is None else np.minimum(d, c)
    return d
def arcade(x, z, a, b, z0): r = np.sqrt((x / a) ** 2 + (np.maximum(z - z0, 0) / b) ** 2); return (r - 1) * a * (1 + .35 * np.clip((z - z0) / b, 0, 1))                      # distance from the row of teeth
def skull_field(x, y, z):
    """Skull and lower jaw of life size, 0.21 m high: origin between the ears, face toward +Z."""
    ax = np.abs(x); d = C.ell(x, y, z, (0, .054, -.012), (.0700, .0790, .0845)); d = smin(d, C.ell(x, y, z, (0, .058, .031), (.0560, .0580, .0580)), .03); d = smin(d, C.ell(ax, y, z, (.040, .054, -.030), (.0325, .0390, .0450)), .02); d = smin(d, C.ell(x, y, z, (0, .018, -.052), (.048, .036, .042)), .02)
    d = smin(d, C.ell(x, y, z, (0, .004, .034), (.037, .030, .034)), .012); d = smin(d, C.ell(x, y, z, (0, -.014, .004), (.030, .016, .030)), .010); d = smin(d, C.ell(ax, y, z, (.0500, -.014, -.013), (.0095, .0190, .0120)), .008)                           # floor of the skull, behind the ears
    d = smin(d, C.chain(ax, y, z, [(.006, .0300, .0905), (.022, .0365, .0890), (.040, .0340, .0800), (.0515, .0225, .0695)], [.0066, .0066, .0062, .0055], .006), .009)                                                                                         # brow ridge
    d = smin(d, C.rbox(x, y, z, (0, -.020, .061), (.0325, .0235, .0275), .014), .010); d = smin(d, C.cap(x, y, z, (0, .029, .0880), (0, .004, .1005), .0068, .0050), .006); d = smin(d, C.chain(ax, y, z, [(.0105, .022, .0850), (.0140, -.002, .0870), (.0150, -.024, .0850)], [.0060, .0052, .0062], .004), .006)      # upper jaw, bridge of the nose
    d = smin(d, C.chain(ax, y, z, [(.0525, .0240, .0680), (.0540, .0100, .0620), (.0500, -.0040, .0650)], [.0054, .0052, .0074], .005), .005); d = smin(d, C.chain(ax, y, z, [(.0500, -.0050, .0655), (.0350, -.0085, .0765), (.0190, -.0010, .0830)], [.0070, .0060, .0050], .005), .006)                    # rim of the eye sockets
    d = smin(d, C.chain(ax, y, z, [(.0440, -.0100, .0680), (.0330, -.0270, .0660)], [.0085, .0070], .005), .010); d = smin(d, C.chain(ax, y, z, [(.0520, -.0045, .0570), (.0635, .0000, .0380), (.0665, .0050, .0180), (.0600, .0090, .0000)], [.0062, .0042, .0042, .0060], .005), .006)                      # cheek bone and its arch
    d = smax(d, -C.rbox(ax, y, z, (.0325, .0130, .0790), (.0186, .0162, .0240), .0135, C.rot("y", 17) @ C.rot("z", -9)), .0035); d = smax(d, -smin(C.ell(ax, y, z, (.0042, -.0150, .0900), (.0082, .0118, .0260)), C.ell(x, y, z, (0, -.0010, .0960), (.0066, .0130, .0200)), .006), .0025)                         # eyes, nose
    d = np.minimum(d, C.ell(ax, y, z, (.0490, .0120, .0500), (.0048, .0190, .0140)))      # outer wall of the sockets
    d = smin(d, C.cap(x, y, z, (0, -.0280, .0820), (0, -.0265, .0925), .0034, .0014), .003); t = np.maximum(np.abs(arcade(x, z, .0290, .0420, .0440)) - .0058, np.abs(y + .0330) - .0095); d = smin(d, np.maximum(t, .026 - z), .004)
    g = np.maximum(np.maximum(np.abs(arcade(x, z, .0280, .0405, .0440)) - .0036, np.abs(y + .0510) - .0130), .028 - z)                                                                                                                                                      # what the teeth stand on
    j = C.rbox(ax, y, z, (.0490, -.0360, .0200), (.0050, .0320, .0165), .0046, C.rot("x", -9)); j = smin(j, C.ell(ax, y, z, (.0500, -.0010, .0060), (.0095, .0060, .0056)), .008); j = smin(j, C.chain(ax, y, z, [(.0480, -.0160, .0330), (.0475, .0020, .0350)], [.0052, .0028], .004), .006)
    j = smin(j, C.chain(ax, y, z, [(.0475, -.0590, .0220), (.0415, -.0700, .0420), (.0300, -.0780, .0630), (.0155, -.0830, .0780), (0, -.0845, .0835)], [.0098, .0102, .0106, .0110, .0116], .008), .010); j = smin(j, C.ell(x, y, z, (0, -.0890, .0860), (.0175, .0100, .0080)), .008)
    l = np.maximum(np.maximum(np.abs(arcade(x, z, .0290, .0400, .0440)) - .0062, np.abs(y + .0690) - .0100), .026 - z); return np.minimum(np.minimum(d, smin(j, l, .008)), g)
def skull_paint(c, n):
    """Eye sockets and nose dark inside, so that the face reads as a skull in any light."""
    ax = np.abs(c[:, 0]); e = C.rbox(ax, c[:, 1], c[:, 2], (.0325, .0130, .0790), (.0186, .0162, .0240), .0135, C.rot("y", 17) @ C.rot("z", -9)); o = np.minimum(C.ell(ax, c[:, 1], c[:, 2], (.0042, -.0150, .0900), (.0082, .0118, .0260)), C.ell(ax, c[:, 1], c[:, 2], (0, -.0010, .0960), (.0066, .0130, .0200)))
    return np.where(((e < .0018) & (c[:, 2] < .0745 - .35 * np.maximum(ax - .030, 0))) | ((o < .0015) & (c[:, 2] < .0845)), I["black"], I["zinc"])
def teeth(m):
    """Both rows, tooth by tooth, for the closest level only."""
    a = np.linspace(0, np.pi / 2, 200); o = []
    for w, y0, y1, A, B in (((.0086, .0068, .0076, .0070, .0070, .0098), -.0418, -.0508, .0338, .0476), ((.0056, .0060, .0070, .0072, .0074, .0104), -.0602, -.0512, .0326, .0458)):
        c = np.c_[A * np.sin(a), .0440 + B * np.cos(a)]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; e = np.r_[0, np.cumsum(w)]
        for i in range(len(w)):
            u = np.array([e[i] + .0004, e[i + 1] - .0004]); p = np.c_[np.interp(u, s, c[:, 0]), np.interp(u, s, c[:, 1])]; k = p.mean(0) + (p.mean(0) - [0, .040]) * .035; q = .05
            for sg in (-1, 1):
                r = [(sg * (p[j] + (k - p[j]) * q)[0], (p[j] + (k - p[j]) * q)[1]) for j in (0, 1)]; T = [(sg * p[0, 0], y1, p[0, 1]), (sg * k[0], y1, k[1]), (sg * p[1, 0], y1, p[1, 1])]; G = [(r[0][0], y0, r[0][1]), (sg * k[0], y0, k[1]), (r[1][0], y0, r[1][1])]; n = [(sg * v[0] * .80, y1, .044 + (v[2] - .044) * .84) for v in (T[0], T[2])]
                f = [(G[0], G[1], T[1], T[0]), (G[1], G[2], T[2], T[1]), (T[0], T[1], n[1], n[0]), (T[1], T[2], n[1], n[1])]; g = Mesh(f, None, m, 0, 35.); o.append(g if (y1 < y0) == (sg < 0) else g.flipped())
    return join(o)


def pelvis_field():
    """Hip bone: two flared wings, sacrum, sockets, the ring below. Origin between the hip joints, front toward +Z."""
    K = spline([(.1270, .104, .036), (.1330, .126, .018), (.1275, .148, -.004), (.1085, .160, -.028), (.0820, .156, -.052), (.0600, .142, -.073), (.0440, .120, -.084)], 24); B = spline([(.1060, .052, .034), (.0980, .038, .020), (.0840, .034, .004), (.0690, .042, -.014), (.0570, .056, -.034), (.0490, .072, -.052), (.0440, .092, -.068)], 24)
    v = np.linspace(0, 1, 110)[:, None, None]; W = B[None] * (1 - v) + K[None] * v + np.sin(np.pi * v) ** .8 * np.sin(np.pi * np.linspace(.12, 1, len(K)))[None, :, None] * np.array([.0060, -.0040, -.0130]); wing = shell(W.reshape(-1, 3), .0042)
    def f(x, y, z):
        ax = np.abs(x); d = wing(ax, y, z); d = smin(d, C.chain(ax, y, z, K[::16], [.0062, .0074, .0074, .0066, .0066, .0070, .0074, .0076, .0080, .0080][:len(K[::16])], .004), .005); d = smin(d, C.chain(ax, y, z, [(.0920, .014, .004), (.0980, .040, .020), (.1060, .054, .034)], [.0230, .0130, .0072], .012), .012)
        d = smin(d, C.chain(ax, y, z, [(.0840, .034, .004), (.0570, .056, -.034), (.0470, .080, -.058)], [.0080, .0085, .0120], .008), .010); d = smin(d, C.ell(ax, y, z, (.0900, .000, .001), (.0290, .0310, .0290)), .012)
        d = smin(d, C.chain(ax, y, z, [(.0800, -.001, .018), (.0560, .009, .036), (.0300, .006, .047), (.0100, -.001, .053)], [.0130, .0088, .0084, .0098], .008), .010); d = smin(d, C.rbox(ax, y, z, (.0095, -.008, .051), (.0080, .0170, .0085), .006), .006); d = smin(d, C.chain(ax, y, z, [(.0110, -.021, .047), (.0290, -.038, .026), (.0470, -.050, -.004)], [.0072, .0064, .0084], .006), .006)
        d = smin(d, C.chain(ax, y, z, [(.0840, -.016, -.010), (.0720, -.035, -.025), (.0560, -.052, -.023)], [.0195, .0145, .0140], .010), .010); s = smin(C.ell(x, y, z, (0, .092, -.044), (.0330, .0150, .0200)), C.ell(x, y, z, (0, .080, -.062), (.0480, .0270, .0165)), .010); s = smin(s, C.ell(x, y, z, (0, .050, -.075), (.0370, .0280, .0125)), .012)
        s = smin(s, C.chain(x, y, z, [(0, .028, -.082), (0, .002, -.083), (0, -.022, -.072), (0, -.034, -.060)], [.0150, .0110, .0075, .0040], .010), .012); h = np.minimum(C.cap(ax, y, z, (.019, .068, -.05), (.021, .066, -.075), .0036), C.cap(ax, y, z, (.016, .046, -.06), (.018, .044, -.085), .0034)); s = smax(s, -h, .002)
        d = smin(smin(d, C.ell(ax, y, z, (.0470, .088, -.062), (.0110, .0280, .0140)), .006), s, .006); return smax(d, -(np.sqrt((ax - .1060) ** 2 + (y + .003) ** 2 + (z - .005) ** 2) - .0245), .003)
    return f
def femur_field(x, y, z):
    """Left thigh bone, 0.468 m from the hip joint to the knee joint."""
    d = rod(x, y, z, [(.041, -.050, -.004), (.039, -.120, .003), (.029, -.250, .008), (.012, -.390, .003), (.004, -.436, -.002)], [.0215, .0182, .0170, .0190, .0240]); d = smin(d, C.cap(x, y, z, (.004, -.004, 0), (.040, -.040, -.003), .0150, .0195), .014); d = smin(d, C.ell(x, y, z, (.050, -.030, -.010), (.0165, .0330, .0215)), .012); d = smin(d, C.ell(x, y, z, (.024, -.082, -.014), (.0120, .0160, .0120)), .012); d = smin(d, np.sqrt(x * x + y * y + z * z) - .0252, .004)
    c = smin(C.ell(x, y, z, (.0245, -.460, -.006), (.0215, .0270, .0340)), C.ell(x, y, z, (-.0235, -.462, -.006), (.0215, .0280, .0340)), .012); c = smax(c, -C.cap(x, y, z, (0, -.500, -.030), (0, -.452, -.036), .0100), .006); c = smax(c, -C.cap(x, y, z, (.001, -.430, .0420), (.001, -.480, .0400), .0130), .010); return smin(d, c, .022)
def shin_field(x, y, z):
    """Left shin and calf bone, 0.385 m from the knee joint to the ankle joint."""
    d = rod(x, y, z, [(0, -.036, .002), (-.002, -.110, .003), (-.005, -.230, .001), (-.005, -.330, 0), (-.004, -.366, 0)], [.0265, .0190, .0150, .0165, .0215]); d = smin(d, C.chain(x, y, z, [(.001, -.056, .0235), (.001, -.120, .0180), (-.003, -.230, .0130), (-.006, -.320, .0090)], [.0070, .0050, .0045, .0055], .002), .010)
    p = smin(C.ell(x, y, z, (.020, -.026, -.004), (.0220, .0130, .0260)), C.ell(x, y, z, (-.019, -.026, -.004), (.0230, .0130, .0270)), .010); d = smin(d, p, .020); d = smin(d, C.ell(x, y, z, (-.003, -.370, .001), (.0265, .0145, .0235)), .012); d = smin(d, C.cap(x, y, z, (-.0240, -.364, .003), (-.0250, -.390, .004), .0110, .0080), .008)
    return np.minimum(d, rod(x, y, z, [(.0345, -.042, -.015), (.0365, -.070, -.015), (.0370, -.210, -.012), (.0310, -.350, -.004), (.0290, -.398, -.003)], [.0115, .0078, .0068, .0088, .0095]))
def arm_field(x, y, z):
    """Left upper arm, 0.31 m."""
    d = rod(x, y, z, [(.004, -.026, 0), (.004, -.080, 0), (.002, -.170, .001), (0, -.260, .001), (0, -.288, .001)], [.0215, .0172, .0145, .0155, .0175]); d = smin(d, C.ell(x, y, z, (-.006, -.002, -.002), (.0240, .0240, .0240)), .008); d = smin(d, C.ell(x, y, z, (.0160, -.012, .004), (.0135, .0200, .0165)), .008); d = smin(d, C.ell(x, y, z, (0, -.290, .001), (.0325, .0215, .0125)), .012); return smin(d, C.cap(x, y, z, (-.0205, -.309, .003), (.0200, -.307, .004), .0130, .0120), .006)
def forearm_field(x, y, z):
    """Both bones of the forearm, 0.262 m; the thumb is on the side of +x."""
    r = rod(x, y, z, [(.0160, -.020, .003), (.0150, -.042, .003), (.0225, -.120, .004), (.0180, -.200, .003), (.0110, -.242, .001)], [.0104, .0088, .0094, .0112, .0146]); r = smin(r, C.ell(x, y, z, (.0165, -.014, .003), (.0130, .0068, .0130)), .004); r = smin(r, C.ell(x, y, z, (.0100, -.246, .001), (.0205, .0125, .0130)), .008)
    u = rod(x, y, z, [(-.0080, .010, -.017), (-.0085, -.020, -.012), (-.0140, -.110, -.006), (-.0170, -.200, -.003), (-.0175, -.244, -.002)], [.0130, .0134, .0098, .0080, .0096]); u = smax(u, -C.cap(x, y, z, (-.026, 0, .003), (.010, 0, .003), .0120), .003); return np.minimum(r, u)
SCAP = [dict(G=(.143, 1.868, .384), A=(.168, 1.901, .398), S=(.062, 1.905, .462), M=(.052, 1.868, .482), I=(.078, 1.742, .496), K=(.108, 1.880, .336)), dict(G=(-.166, 1.944, .398), A=(-.194, 1.984, .424), S=(-.082, 1.948, .474), M=(-.068, 1.908, .490), I=(-.086, 1.782, .498), K=(-.130, 1.950, .342))]
def scapula_field(p):
    """Shoulder blade: G socket, A tip of its ridge, S upper corner, M end of the ridge, I lower corner, K hook in front."""
    G, A, S_, M_, I_, K = (np.array(p[k], float) for k in "GASMIK"); u, v = np.meshgrid(np.linspace(0, 1, 90), np.linspace(0, 1, 90)); s = u + v <= 1; u, v = u[s][:, None], v[s][:, None]; tri = lambda a, b, c: a + (b - a) * u + (c - a) * v; n = unit(np.cross(I_ - S_, G - S_)); n = n if n[2] > 0 else -n
    P = np.concatenate([tri(S_, M_, G), tri(M_, I_, G)]); c = (S_ + M_ + I_ + G) / 4; P = P + n * (.010 * np.exp(-((P - c) ** 2).sum(1) / .0018))[:, None]; q = np.linspace(0, 1, 90)[:, None, None]; r = np.linspace(0, 1, 26)[None, :, None]; base = M_ + (G + n * .004 - M_) * q; ridge = (base + (M_ + (A - M_) * q - base) * r).reshape(-1, 3); f = shell(np.concatenate([P, ridge]), .0026)
    return lambda x, y, z: smin(smin(smin(f(x, y, z), C.chain(x, y, z, [S_, M_, I_, G + (I_ - G) * .12], [.0040, .0042, .0060, .0062], .003), .004), C.cap(x, y, z, M_ + (A - M_) * .4, A, .0044, .0078), .005), smin(C.ell(x, y, z, G, (.0125, .0190, .0130)), C.chain(x, y, z, [G + (S_ - G) * .10, G + (K - G) * .6 + [0, .010, 0], K], [.0085, .0066, .0056], .006), .008), .008)
class _Bones(dict):
    """Every sculpted bone in its four levels of detail, made when it is first asked for."""
    MADE = dict(skull=(skull_field, (-.080, -.112, -.106), (.080, .126, .112), .0023, ((1080, .0011), (400, .004), (84, .012), (20, .05))), femur=(femur_field, (-.056, -.500, -.054), (.080, .034, .048), .0032, ((250, .0016), (100, .004), (28, .012), (8, .05))), shin=(shin_field, (-.050, -.414, -.044), (.056, -.004, .040), .0028, ((250, .0016), (100, .004), (28, .012), (8, .05))),
                arm=(arm_field, (-.040, -.330, -.034), (.040, .030, .034), .0028, ((170, .0015), (64, .004), (20, .012), (6, .05))), forearm=(forearm_field, (-.034, -.264, -.038), (.040, .030, .024), .0025, ((210, .0015), (84, .004), (24, .012), (6, .05))))
    def __missing__(s, k):
        if k == "pelvis": a = (pelvis_field(), (-.150, -.086, -.100), (.150, .176, .068), .0027, ((690, .0016), (250, .004), (50, .014), (14, .06)))
        elif k in ("scap0", "scap1"): p = np.array(list(SCAP[int(k[-1])].values())); a = (scapula_field(SCAP[int(k[-1])]), p.min(0) - .024, p.max(0) + .024, .0028, ((150, .0018), (44, .005), (14, .015), (6, .06)))
        else: a = s.MADE[k]
        s[k] = C.levels(*a, I["zinc"], paint=skull_paint if k == "skull" else None, wrap=C.streaks); return s[k]
BONES = _Bones()
HEAD = (np.diag([-1., 1, -1]) @ C.rot("y", -32.8) @ C.rot("x", 5.5) @ C.rot("z", 8), np.array([.024, 2.045, .291]), 1.036); HIPS = (np.diag([-1., 1, -1]) @ C.rot("y", -12.1) @ C.rot("x", 1.2) @ C.rot("z", -3.4), np.array([.035, 1.333, .413]), 1.07)       # how skull and pelvis stand: turn, place, size
at_ = lambda p, v: p[0] @ np.asarray(v, float) * p[2] + p[1]
LIMB = dict(RS=(.143, 1.868, .356), RE=(.358, 1.690, .222), RW=(.598, 1.593, .063), LS=(-.170, 1.949, .368), LE=(-.485, 2.006, .436), LW=(-.728, 2.049, .292), RK=(.036, .881, .588), RA=(-.220, .836, .893), LK=(.055, .972, .086), LA=(.270, .656, .074))
CHEST = (np.array([-.008, 0, .360]), np.array([.9848, 0, .1736]), np.array([.1736, 0, -.9848])); chest = lambda u, v, w: CHEST[0] + CHEST[1] * np.asarray(u, float)[..., None] + np.array([0, 1., 0]) * np.asarray(v, float)[..., None] + CHEST[2] * np.asarray(w, float)[..., None]      # to the right, up, forward
RIBS = np.array([(.060, 1.884, 1.874, 1.868, .058), (.097, 1.872, 1.841, 1.832, .066), (.118, 1.848, 1.811, 1.802, .074), (.131, 1.818, 1.780, 1.772, .080), (.141, 1.776, 1.738, 1.743, .086), (.147, 1.747, 1.704, 1.715, .089), (.149, 1.710, 1.663, 1.697, .087), (.149, 1.682, 1.630, 1.668, .078), (.146, 1.654, 1.605, 1.640, .066), (.137, 1.632, 1.587, 1.612, .054)])      # half width of the chest, height at the side, lowest in front, at the breast bone, how far forward
HAND_L = [[(-.752, 2.040, .266), (-.784, 2.034, .226), (-.812, 2.024, .194), (-.832, 2.008, .172)], [(-.752, 2.054, .272), (-.818, 2.063, .224), (-.866, 2.077, .215), (-.906, 2.075, .212), (-.938, 2.064, .211)], [(-.756, 2.051, .283), (-.822, 2.056, .245), (-.872, 2.057, .232), (-.910, 2.043, .222), (-.937, 2.020, .216)], [(-.756, 2.045, .293), (-.815, 2.043, .264), (-.860, 2.030, .254), (-.888, 2.001, .249), (-.903, 1.965, .248)], [(-.753, 2.039, .302), (-.802, 2.030, .283), (-.840, 2.012, .278), (-.864, 1.989, .274), (-.876, 1.964, .272)]]
HAND_R = [[(.624, 1.603, .056), (.688, 1.611, .030), (.712, 1.603, .012), (.731, 1.593, -.004)], [(.638, 1.588, .060), (.687, 1.553, .044), (.715, 1.518, .034), (.727, 1.490, .030), (.732, 1.468, .028)], [(.630, 1.580, .054), (.675, 1.531, .036), (.697, 1.490, .030), (.706, 1.460, .028), (.710, 1.436, .028)], [(.621, 1.573, .050), (.648, 1.520, .042), (.664, 1.482, .036), (.671, 1.454, .034), (.675, 1.432, .034)], [(.611, 1.567, .047), (.622, 1.522, .041), (.634, 1.488, .038), (.640, 1.466, .036), (.644, 1.448, .036)]]
FOOT_L = dict(heel=(.302, .600, .160), talus=(.284, .640, .082), t=((.296, .630, .058), (.262, .614, .045), (.312, .617, .043), (.291, .617, .045), (.274, .612, .042)), ray=[[(.314, .608, .030), (.319, .570, -.033), (.302, .558, -.076), (.292, .555, -.100)], [(.292, .609, .035), (.289, .567, -.030), (.283, .558, -.060), (.277, .549, -.089)], [(.277, .609, .035), (.268, .566, -.027), (.264, .556, -.055), (.261, .546, -.078)], [(.265, .601, .026), (.254, .566, -.022), (.249, .555, -.046), (.245, .544, -.066)], [(.254, .593, .016), (.242, .561, -.023), (.239, .552, -.040), (.236, .543, -.053)]])
FOOT_R = dict(heel=(-.232, .872, .922), talus=(-.219, .822, .910), t=((-.229, .784, .925), (-.205, .770, .938), (-.247, .764, .938), (-.236, .760, .942), (-.223, .757, .945)), ray=[[(-.252, .742, .952), (-.265, .661, .998), (-.268, .628, 1.020), (-.270, .598, 1.038)], [(-.239, .737, .955), (-.253, .656, 1.002), (-.255, .622, 1.024), (-.257, .590, 1.044)], [(-.227, .735, .957), (-.240, .657, 1.002), (-.244, .624, 1.023), (-.247, .591, 1.044)], [(-.214, .733, .958), (-.228, .660, 1.000), (-.233, .626, 1.021), (-.237, .594, 1.042)], [(-.202, .731, .960), (-.213, .666, .997), (-.222, .634, 1.016), (-.230, .606, 1.035)]])
def digit(J, r, n, m):
    """The bones of one ray of a hand or a foot, thick at the joints and slender between them."""
    J = np.asarray(J, float); P, R = [], []; r = np.asarray(r, float)
    for i in range(len(J) - 1):
        for t, s in (((0, 1.),) if n < 4 else ((0, 1.), (.26, .66), (.72, .62)) if i < 1 else ((0, 1.), (.5, .64))): P.append(J[i] + (J[i + 1] - J[i]) * t); R.append(s * (r[i] + (r[i + 1] - r[i]) * t))
    return tube(P + [J[-1]], R + [r[-1] * .6], n, m, S=150., ph=np.pi / 4)
def pebble(c, r, n, m, R=np.eye(3)): a = lathe([(0, -1), (.80, -.60), (.92, .35), (0, 1)], n, m, S=150.).scale(*r); return put(a, R, c)
def horn(a, b, ra, rb, n, m, flat=(1, 1), ph=np.pi / 4): t = tube([a, b], [ra, rb], n, m, S=60., flat=flat, ph=ph); return Mesh(t.P[:-((n - 1) // 2)], t.T[:-((n - 1) // 2)], t.M[:-((n - 1) // 2)], 0, 60.)          # small process of a bone, open where it grows out
def spine(q, m):
    """24 vertebrae from the skull to the sacrum."""
    p = spline([at_(HEAD, (0, -.018, -.008)), (-.008, 1.955, .346), (-.011, 1.898, .378), (-.010, 1.825, .412), (-.005, 1.725, .428), (.001, 1.622, .410), (.010, 1.548, .392), at_(HIPS, (0, .098, -.046))], 24); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; at = lambda s: np.stack([np.interp(s, L, p[:, i]) for i in range(3)], -1); cut = [L[0], L[48], L[120], L[-1]]
    yaw = lambda y: np.radians(np.interp(y, [1.45, 1.60, 1.80, 1.90, 1.98], [17, 11, 10, 18, 34])); size = lambda y: (np.interp(y, [1.45, 1.60, 1.66, 1.85, 1.90, 2.0], [.0272, .0248, .0212, .0178, .0175, .0165]), np.interp(y, [1.45, 1.60, 1.70, 1.85, 1.95, 2.0], [.0195, .0185, .0175, .0140, .0125, .0115])); o = []
    e = np.concatenate([np.linspace(cut[i], cut[i + 1], n + 1)[:-1] for i, n in enumerate((7, 12, 5))] + [[cut[3]]])
    def column(s, k, n, soft=0):
        c = at(s); a = yaw(c[:, 1]); f = np.c_[np.sin(a), 0 * a, -np.cos(a)]; w, d = size(c[:, 1]); t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); V = f - t * (f * t).sum(1, keepdims=True); U = np.cross(V, t); g = sweep(c, U * (w * k)[:, None], V * (d * k)[:, None], n, m, 75., np.pi / n, False)
        if q: return shade(g)
        i = np.repeat(np.arange(len(c) - 1), n); e = np.stack([i, i, i + 1, i + 1], 1); R = g.P - c[e]; R -= t[e] * (R * t[e]).sum(-1, keepdims=True); l = np.linalg.norm(R, axis=-1, keepdims=True); R /= l; h = np.linalg.norm(c[i + 1] - c[i], axis=1)[:, None, None]; dl = (l[:, 2:3] - l[:, 1:2]); dl = dl * (np.asarray(k)[e] != soft)[..., None]; N = R * h - t[e] * dl; g.N = N / np.linalg.norm(N, axis=-1, keepdims=True); return g
    if q: s = np.linspace(e[0], e[-1], (0, 15, 5, 3)[q]); return column(s, np.where(np.arange(len(s)) % 2, 1.02, .84) if q == 1 else .95, (0, 5, 3, 3)[q])
    a = e[:19]; h = np.diff(e[:20]); s = np.stack([a + h[:19] * .13, a + h[:19] * .84, e[1:20] - 1e-4], 1).ravel(); o.append(column(s, np.tile([1., 1., .78], 19), 5)); a = e[19:24]; h = np.diff(e[19:]); s = np.stack([a + h * .07, a + h * .47, a + h * .87, e[20:] - 1e-4], 1).ravel(); o.append(column(s, np.tile([1., .93, 1., .86], 5), 7, .93))
    for i in range(1, 24):
        c = at((e[i] + e[i + 1]) / 2); a = yaw(c[1]); f = np.array([np.sin(a), 0, -np.cos(a)]); r = np.array([np.cos(a), 0, np.sin(a)]); w, d = size(c[1]); b = c - f * (d * .7); u = np.array([0, 1., 0])
        if i < 7: z = .020 + .014 * (i == 6) + .006 * (i == 1); o += [horn(b, b - f * z - u * .008, .0062, .0042, 4, m, (.8, 1.2))] + [horn(c + r * s * w * .7 - f * .004, c + r * s * (w + .011) - f * .010, .0062, .0044, 3, m) for s in (-1, 1) if i % 2]
        elif i < 19: o += [horn(b, b - f * .026 - u * (.020 + .014 * np.sin((i - 7) / 11 * np.pi)), .0085, .0040, 4, m, (.7, 1.3))]
        else: o += [horn(b, b - f * .034 - u * .004, .0120, .0110, 4, m, (.5, 1.25), 0)] + [Mesh(g.P[:-1], g.T[:-1], g.M[:-1], 0, 60.) for g in (tube([c + r * s * w * .6 - f * .008, c + r * s * (w + .010) - f * .009 + u * .001, c + r * s * (w + .020) - f * .012 + u * .003], [.0064, .0050, .0068], 4, m, S=60., ph=np.pi / 4) for s in (-1, 1))]
    return join([g if g.N is not None else shade(g) for g in o])
def cage(q, m):
    """Ribs, each in one piece with its cartilage, breast bone and collar bones."""
    o = []; k = (8, 5, 3)[min(q, 2)]; wb = lambda y: np.interp(y, [1.60, 1.725, 1.825, 1.895], [-.054, -.068, -.050, -.018]); ws = lambda y: np.interp(y, [1.690, 1.880], [.096, .066])
    for i, (W, yl, lo, ys, wf) in enumerate(RIBS):
        if q == 2 and i % 2 == 0: continue
        yb = 1.888 - .0236 * i; b = wb(yb); A = [(.012, yb, b - .004), (.036, yb + .002, b - .024), (W * .66, yb - .34 * (yb - yl), b - .038 + .010 * (i < 2)), (W, yl, -.014 + .012 * (i == 0)), (W * .86, yl + (lo - yl) * .66, wf * .58), (W * .58, lo, wf)]
        A += [(.034, (lo + ys) / 2 + .002, ws(ys) - .002), (.014, ys, ws(ys))] if i in (5, 6) else [(.015, ys, ws(ys))] if i < 5 else [[(.056, 1.637, .084), (.030, 1.683, .093)], [(.066, 1.611, .074), (.050, 1.645, .085)], [(.071, 1.592, .060), (.064, 1.612, .070)]][i - 7]
        c = spline(A, 10); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; n = k - (i == 0) if q < 2 else k; t = np.linspace(0, 1, n + 1); t = t - .035 * np.sin(2 * np.pi * t); c = np.stack([np.interp(t * L[-1], L, c[:, j]) for j in range(3)], 1); N = np.c_[c[:, 0] / W ** 2 * .013, 0 * t + .014, (c[:, 2] + .012) / .10 ** 2 * .010]
        for s in (-1, 1): z = s * c[:, 0]; pt = chest(z, c[:, 1], c[:, 2]); nr = CHEST[1] * (N[:, :1] * s) + np.array([0, 1., 0]) * N[:, 1:2] + CHEST[2] * N[:, 2:]; tn = np.gradient(pt, axis=0); up = np.cross(tn, nr); up *= np.sign(up[:, 1:2]); o.append(bar(pt, up, .0084 if q < 2 else .0120, .0058, (4, 3, 2)[min(q, 2)], m, cap=q == 0 and i > 6))
    for i, W in ((10, .112), (11, .072)):                                                # the two short pairs that end free
        if q: break
        yb = 1.888 - .0236 * i; b = wb(yb); c = spline([(.012, yb, b - .004), (.036, yb + .001, b - .024), (W * .72, yb - .020, b - .030), (W, yb - .052, -.030 if i == 10 else b - .012)], 3)[::2]; o += [bar(chest(s * c[:, 0], c[:, 1], c[:, 2]), (0, 1, 0), np.interp(np.arange(len(c)), [0, len(c) - 1], [.0070, .0045]), .0046, 4, m) for s in (-1, 1)]
    y = np.array([1.884, 1.872, 1.850, 1.832, 1.800, 1.750, 1.712, 1.692, 1.672])[:: 1 if q == 0 else 2 if q == 1 else 4]; h = np.interp(-y, [-1.884, -1.872, -1.850, -1.832, -1.800, -1.750, -1.712, -1.692, -1.672], [.0165, .0225, .0220, .0170, .0175, .0200, .0215, .0150, .0045]); o.append(bar(chest(0 * y, y, ws(y) + .002), CHEST[1], h, .0070, (6, 4, 3)[min(q, 2)], m, 60.))
    for a in ([(.006, 1.880, .285), (.036, 1.884, .272), (.078, 1.890, .298), (.122, 1.890, .358), (.166, 1.899, .402)], [(-.034, 1.880, .270), (-.060, 1.896, .262), (-.098, 1.932, .296), (-.142, 1.962, .368), (-.192, 1.982, .428)]): c = spline(a, 2 if q == 0 else 1); r = np.interp(np.linspace(0, 1, len(c)), [0, .12, .5, .85, 1], [.0112, .0118, .0088, .0104, .0082]); o.append(tube(c[:: 1 if q < 2 else 2], r[:: 1 if q < 2 else 2], (6, 4, 3)[min(q, 2)], m, S=100., flat=(1.1, .9)))
    return join(o)
def skeleton(q):
    m = I["zinc"]; J = {k: np.array(v) for k, v in LIMB.items()}; B = BONES; h = {s: at_(HIPS, (s * .0915, -.003, .005)) for s in (1, -1)}; o = [put(B["skull"][q], HEAD[0], HEAD[1], HEAD[2]), put(B["pelvis"][q], *HIPS), spine(q, m)]
    if q < 2: o.append(put(teeth(m), *HEAD) if q == 0 else None)
    if q < 3: o.append(cage(q, m))
    else: o.append(tube([(-.012, 1.88, .37), (-.006, 1.72, .36), (0, 1.60, .37)], [.07, .15, .10], 4, m, S=120., ph=np.pi / 4))
    o += [lay(B["femur"][q], h[1], J["LK"], .468, (.45, .12, -.90)), lay(B["femur"][q], h[-1], J["RK"], .468, (.45, -.25, -.80), -1), lay(B["shin"][q], J["LK"], J["LA"], .385, (.38, .1, -1)), lay(B["shin"][q], J["RK"], J["RA"], .385, (.10, -1, -.30), -1)]
    for s, a in ((-1, "R"), (1, "L")):
        S_, E, W = J[a + "S"], J[a + "E"], J[a + "W"]; y = unit(E - W); T = np.array([.10, .92, .30] if a == "R" else [0, .80, -.60]); o += [lay(B["arm"][q], S_, E, .310, (.2, .3, -1) if a == "R" else (.2, -.2, -1), s), lay(B["forearm"][q], E, W, .262, np.cross(T, y))]
        if q < 3: o.append(B["scap0" if a == "R" else "scap1"][q])
        if q > 2: continue
        H = HAND_R if a == "R" else HAND_L; F = FOOT_R if a == "R" else FOOT_L
        if q > 1: o += [tube([W, np.mean([d[1] for d in H[1:]], 0), np.mean([d[-1] for d in H[1:]], 0)][:: 1 if q == 2 else 2], [.017, .026, .014][:: 1 if q == 2 else 2], 3, m, S=120.), tube([F["heel"], np.mean([d[1] for d in F["ray"]], 0), np.mean([d[-1] for d in F["ray"]], 0)][:: 1 if q == 2 else 2], [.024, .030, .016][:: 1 if q == 2 else 2], 3, m, S=120.)]; continue
        n = 4 if q == 0 else 3; c = np.mean([d[0] for d in H[1:]], 0); w = unit(c - W); side = unit(np.subtract(H[1][0], H[4][0])); R = np.stack([side, w, np.cross(side, w)], 1)
        o += [digit(d, [.0112, .0114, .0094, .0078, .0066] if i else [.0112, .0104, .0086, .0070], n, m) for i, d in enumerate(H)]; o += [pebble(W + (c - W) * t + side * u, (.0118, .0112, .0118), 5, m, R) for t, u in ((.18, .014), (.10, -.001), (.24, -.015), (.72, .017), (.66, .003), (.76, -.012))] if q == 0 else [put(box(.050, .034, .018, 0, m, (0, -.012, 0), S=100.), R, W + (c - W) * .5)]
        o += [digit(d, [.0142, .0146, .0118, .0094] if i == 0 else [.0116, .0108, .0088, .0072], n, m) for i, d in enumerate(F["ray"])]; he, ta = np.array(F["heel"]), np.array(F["talus"]); up = unit(ta - he); A = J[a + "A"]; fw = unit(np.mean([d[1] for d in F["ray"]], 0) - ta); R = basis(fw, A - ta); nn = 7 if q == 0 else 4
        o += [tube([he, he + (ta - he) * .30, ta + (np.array(F["t"][1]) - ta) * .35 - R[:, 1] * .014], [.0190, .0250, .0200], nn, m, S=150., flat=(.86, 1.08)), pebble(ta, (.0245, .0215, .0300), nn - 1, m, R), tube([ta, np.array(F["t"][0]), np.mean([d[0] for d in F["ray"][:3]], 0)], [.0215, .0225, .0190], nn - 1, m, S=150.)]
        if q == 0: o += [pebble(p, r, 5, m, R) for p, r in zip(F["t"], ((.0215, .0160, .0145), (.0165, .0145, .0190), (.0140, .0150, .0165), (.0115, .0140, .0155), (.0115, .0135, .0155)))]
        K = J[a + "K"]; H_ = h[1 if a == "L" else -1]; fr = unit((.30, .10, -1) if a == "L" else (.10, -.70, -.70)); o.append(put(pebble((0, 0, 0), (.0225, .0235, .0120), 7 if q == 0 else 4, m), basis(fr), K + fr * (.040 if a == "L" else .036)))
    return join([shade(g) if g is not None and g.N is None else g for g in o])
BLADES = """
U1 -61 2222 419 -25 0 10 -89 2261 471 -26 -7 9 -120 2299 522 -27 -14 8 -154 2337 570 -28 -19 11 -196 2374 612 -32 -22 20 -245 2409 648 -35 -23 32 -298 2444 677 -36 -25 42 -356 2478 700 -32 -29 44 -415 2510 719 -24 -37 40 -477 2540 733 -13 -45 32 -540 2570 731 0 -44 27 -602 2599 716 12 -35 28
U2 -692 2598 947 35 -10 102 -737 2612 981 30 -6 111 -783 2626 1015 25 -3 118 -830 2638 1048 20 -2 119 -877 2649 1081 16 -4 112 -926 2658 1114 12 -11 95 -974 2665 1146 9 -19 71 -1022 2672 1178 5 -27 43 -1070 2681 1212 0 -29 16 -1116 2692 1247 -7 -25 -8 -1161 2704 1283 -14 -18 -32
U3s -515 2507 829 0 -3 -1 -587 2536 775 -2 -5 -1 -674 2557 752 -3 -5 -1 -767 2567 763 -2 -5 0 -860 2571 784 -1 -5 1 -953 2571 798 0 -5 2 -1047 2567 795 -1 -5 1 -1139 2557 774 -2 -6 1 -1228 2544 746 -2 -6 2 -1320 2537 727 -2 -5 2 -1415 2536 725 -1 -4 1 -1509 2540 731 0 -2 0
U4a -983 2540 808 -6 1 10 -954 2507 842 -10 -5 9 -910 2479 859 -7 -7 4 -857 2463 860 -2 -7 -1 -802 2457 865 -2 -5 2 -752 2456 888 -4 -2 6 -709 2455 923 -2 -1 4
U4b -960 2448 908 -8 -2 -5 -932 2412 941 -10 -4 0 -888 2383 941 -9 -5 3 -845 2362 912 -5 -5 -3
U5 -274 2221 584 -2 -6 -2 -332 2223 616 -5 -22 33 -392 2231 643 -8 -32 55 -454 2248 658 -12 -31 51 -516 2269 664 -14 -25 35 -579 2288 667 -11 -21 20 -644 2301 668 -4 -21 16 -710 2308 666 -4 -21 18 -775 2311 660 -8 -17 20 -840 2313 647 -8 -10 16 -904 2314 629 -3 -1 5
U5b -684 2310 648 2 -5 0 -705 2278 616 3 -7 -2 -721 2254 576 4 -7 -4 -743 2234 535 4 -7 -5 -783 2219 512 1 -5 -2
U6 -174 2100 626 -8 -2 -24 -178 2149 640 -15 -10 -22 -195 2192 658 -29 -22 1 -224 2232 665 -41 -30 24 -261 2255 642 -36 -31 20 -292 2265 604 -15 -31 -4 -340 2266 596 1 -20 -19 -387 2264 613 7 -4 -18
U7 -518 2112 677 -3 -1 7 -557 2116 629 -9 -22 20 -612 2125 604 -22 -36 37 -673 2138 602 -36 -41 52 -733 2153 600 -47 -41 57 -790 2169 584 -49 -38 52 -831 2188 542 -36 -25 36 -855 2206 488 -13 -7 18
U7c -844 2202 471 1 -12 -3 -885 2216 436 -13 -29 11 -931 2214 406 -9 -30 17 -983 2204 389 -3 -22 14 -1031 2182 369 -3 -2 5
U8 -291 2030 683 -28 -2 -33 -317 2049 725 -32 2 -33 -345 2069 766 -35 3 -35 -374 2094 802 -30 0 -39 -405 2129 821 -9 -15 -49 -429 2164 791 1 -19 -46 -451 2191 751 -8 -11 -21 -494 2218 744 -21 -3 35
M1 -448 1878 771 -4 -1 4 -490 1854 730 -15 -29 31 -537 1831 693 -19 -50 49 -588 1812 662 -14 -55 54 -642 1804 630 -13 -45 58 -691 1800 591 -21 -32 66 -731 1787 542 -33 -28 70 -766 1771 493 -41 -29 68 -809 1759 448 -37 -23 54 -864 1757 416 -10 -3 19
M1b -730 1813 464 4 -4 -17 -781 1802 432 1 -23 -16 -828 1789 396 2 -26 -1 -876 1779 360 -2 -15 19 -928 1777 328 -15 0 28
M2 -724 1864 478 -4 -1 5 -773 1858 451 7 -18 -14 -821 1847 423 29 -29 -44 -865 1835 391 50 -34 -68 -901 1820 350 50 -33 -64 -934 1804 307 34 -25 -38 -969 1784 267 -2 -5 6
M3 -307 1879 685 -1 -4 -5 -347 1866 725 7 -16 -31 -393 1851 757 11 -21 -31 -447 1837 773 8 -17 -3 -499 1841 753 -8 -2 19
M4 -574 1691 460 -7 -3 10 -617 1662 435 -6 -21 34 -656 1635 403 -6 -31 37 -688 1610 362 -5 -35 28 -710 1589 314 -3 -34 16 -719 1574 259 0 -28 7 -718 1564 202 4 -20 0 -713 1556 146 8 -11 -5
M4s -647 1607 433 -4 -6 -4 -614 1587 407 -5 -6 -2 -579 1568 383 -6 -5 0 -543 1550 358 -7 -5 3
M5 -260 1874 604 -43 7 96 -320 1822 615 -31 13 0 -374 1765 602 -6 21 -76 -414 1711 559 14 28 -115 -428 1673 490 11 26 -105 -434 1639 418 0 20 -85 -439 1607 344 -12 14 -61 -440 1576 270 -24 9 -31 -436 1546 196 -35 6 -1 -424 1515 123 -46 4 21 -405 1484 51 -54 2 32 -382 1452 -19 -62 0 37
M6 -353 1742 740 -20 1 9 -368 1684 724 -14 12 -2 -376 1630 696 -13 8 -14 -378 1577 663 -15 -1 -24 -377 1524 632 -16 -6 -26 -374 1468 605 -15 -6 -21 -368 1410 584 -16 -4 -9 -361 1350 570 -19 -2 7
L1 606 1612 69 0 -5 0 720 1615 16 4 -5 -5 782 1643 119 0 -5 19 820 1685 233 -2 -4 32 835 1737 349 -1 -4 34 831 1788 466 -1 -3 33 811 1840 582 0 -3 32 779 1896 692 2 -3 30 731 1958 793 6 -3 25 666 2022 883 5 2 21 588 2072 971 2 5 15 501 2106 1059 -1 1 3
L1f 500 2105 1069 -2 0 9 539 2085 1023 -7 -3 -2 575 2063 976 -9 -6 -13 608 2040 927 -9 -10 -23 639 2016 876 -7 -13 -32 669 1991 826 -4 -16 -40 697 1965 775 -1 -18 -46 724 1937 725 1 -17 -47 749 1906 675 2 -13 -41 772 1872 627 2 -5 -29
L2 820 1514 36 -32 -1 -10 827 1557 104 -31 -4 -18 833 1601 171 -27 -7 -28 835 1645 239 -21 -9 -36 832 1688 307 -16 -11 -36 822 1731 374 -13 -13 -29 803 1772 441 -12 -13 -18 776 1810 506 -11 -12 -9 742 1846 570 -11 -11 -3 699 1876 631 -10 -10 0 647 1900 687 -7 -8 1 591 1920 741 -4 -7 0
L2b 393 2081 1101 -3 -7 4 347 2101 1140 -10 -9 10 299 2114 1173 -26 -10 4 250 2154 1164 7 -19 -3
L2d 68 2364 1470 8 -8 -5 43 2316 1361 9 -7 -1 20 2258 1257 8 -6 3 7 2195 1154 9 -3 5 8 2138 1047 8 -2 7 22 2090 936 5 -3 9 45 2043 827 3 -3 11 76 1995 720 3 -2 12 114 1945 616 3 0 11 162 1893 517 5 3 7 221 1845 423 6 4 0 285 1803 329 5 1 -7
L2e 98 2300 1266 10 -10 -32 96 2291 1225 12 -16 -37 94 2282 1185 14 -23 -41 93 2271 1145 16 -29 -45 90 2260 1106 18 -35 -49 88 2246 1067 20 -41 -51 84 2231 1028 20 -47 -53 78 2213 992 20 -51 -51 64 2194 958 17 -50 -41 29 2189 965 5 -27 -8 -1 2195 993 -7 -2 23
L3 -142 2393 1319 -8 -2 11 -112 2370 1270 -12 -3 12 -85 2345 1220 -15 -3 14 -61 2318 1170 -19 -3 15 -44 2288 1119 -23 -2 17 -37 2253 1068 -27 0 21 -37 2216 1018 -32 5 30 -46 2178 969 -42 17 51 -75 2136 936 -52 26 61 -107 2092 905 -54 28 61 -134 2049 869 -49 27 64 -163 2009 831 -40 26 70
L3b -30 2224 668 4 -2 -11 -39 2272 710 -15 -11 -34 -65 2318 745 -21 -16 -42 -106 2355 778 -13 -16 -39 -149 2383 816 -1 -12 -35 -193 2409 854 12 -7 -32
L7 206 1828 634 10 -9 -31 226 1811 590 7 -9 -24 248 1792 548 4 -8 -16 281 1769 521 1 -7 -7 326 1752 535 0 -5 0 372 1743 517 -3 -1 8
L8 780 1681 293 -7 -4 5 724 1687 306 -5 -11 29 668 1694 322 -1 -17 47 613 1700 340 5 -19 54 557 1705 356 10 -19 61 501 1709 372 12 -19 68 450 1713 399 12 -16 65 404 1718 434 9 -12 53 360 1724 472 7 -8 36 318 1730 512 3 -3 18
L10 704 1611 128 2 -11 -9 744 1585 95 -17 -21 -9 787 1570 58 -12 -24 -16 834 1565 23 4 -20 -22 890 1562 9 0 -3 -6
L11 681 1620 127 -1 -2 -1 630 1638 129 2 -6 -12 580 1654 139 3 -7 -18 533 1668 160 3 -7 -19 490 1680 190 3 -6 -17 449 1691 224 3 -5 -14 410 1702 259 3 -3 -10
H1 298 1654 795 -3 -5 12 249 1622 836 -3 -6 11 190 1595 862 -2 -6 10 121 1580 856 -1 -7 8 56 1576 827 -1 -7 5 -8 1585 800 -2 -7 4 -76 1603 788 -3 -7 7
S1 270 -20 800 -37 -5 11 287 131 788 -37 -5 11 319 278 756 -36 -5 11 360 419 714 -36 -5 11 416 540 639 -32 -5 11 462 672 578 -28 -6 6 470 823 565 -24 -8 -1 449 974 555 -21 -10 1 406 1118 523 -19 -13 3 332 1248 517 -17 -17 8 235 1356 512 -13 -15 12 181 1442 398 -5 -9 3
S1b 308 1217 636 3 -27 -24 277 1259 625 1 -24 -12 249 1296 600 0 -19 -7 216 1319 631 4 -15 -15 186 1332 673 7 -13 -22 152 1339 713 10 -11 -25 105 1332 736 9 -9 -17 56 1312 739 6 -8 -1
S2 406 1658 577 -21 4 4 378 1609 568 -22 7 16 350 1562 581 -23 6 23 327 1513 599 -22 3 18 310 1461 614 -19 0 12 306 1405 609 -17 -2 13 307 1349 596 -16 -3 16
S2b 344 1578 585 -21 0 9 329 1517 587 -21 -1 14 318 1455 591 -22 -4 18 313 1392 599 -22 -7 23 317 1329 601 -23 -8 25 339 1270 595 -21 -5 22 375 1218 597 -14 -3 11 415 1169 602 -3 -2 -2
S3 230 1329 548 -6 -6 -29 241 1274 544 -6 -6 -25 251 1218 543 -7 -4 -22 259 1162 545 -8 -2 -20 268 1106 547 -8 -3 -15 274 1050 550 -9 -3 -15 278 994 554 -11 2 -22 278 938 555 -10 4 -20 273 882 551 -4 0 -3
S8 -422 443 906 -4 0 -1 -432 504 931 -5 0 -1 -442 566 952 -5 -1 0 -455 630 968 -5 -2 0 -478 690 984 -5 -2 0 -507 746 1007 -5 -2 0 -537 799 1031 -5 -2 0
U3 -538 2520 808 -8 2 15 -587 2529 880 3 -11 61 -650 2536 940 7 -25 94 -731 2538 970 0 -41 101 -818 2535 973 -15 -55 91 -901 2527 948 -28 -62 81 -965 2514 892 -22 -60 63 -1037 2504 845 -7 -60 36 -1122 2503 826 -15 -54 42 -1208 2504 813 -25 -47 44 -1291 2507 788 -25 -35 30 -1359 2516 734 -5 -5 12
L2r 557 1940 852 -7 -6 5 538 1961 913 -8 -7 7 518 1982 974 -9 -8 8 496 2005 1033 -9 -9 8 470 2030 1090 -8 -9 5 439 2056 1143 -6 -9 1 404 2082 1194 -5 -9 -1 366 2106 1244 -5 -8 -1 326 2129 1293 -5 -8 -2 284 2153 1340 -4 -8 -4 240 2180 1381 -2 -7 -4 193 2211 1418 0 -5 -3
L2c 319 2094 1120 -1 -3 2 272 2107 1138 0 -14 2 225 2123 1151 -7 -16 2 179 2146 1160 -11 -12 0 138 2178 1160 -1 -3 -2
L2p 564 1901 792 -2 -13 -24 549 1926 830 -9 -21 -52 518 1958 849 -16 -26 -56 479 1987 857 -19 -28 -52 434 1998 849 -3 -25 -56
L2a 433 1971 766 -3 -2 -8 480 1946 750 -9 -3 10 515 1914 723 -11 -4 8 538 1877 689 -8 -3 -1 553 1836 655 -1 0 -9
L4 216 2006 1034 -4 -3 6 186 2008 1011 -15 -32 -34 157 2017 989 -40 -30 -43 142 2050 987 -47 -20 -47 136 2087 995 -38 -17 -55 132 2123 1004 -24 -15 -61 128 2159 1016 6 -12 -57
L5 173 1965 968 -5 -3 14 188 1967 1032 -13 -6 17 218 1954 1085 -23 -12 27 260 1910 1071 -29 -14 34 289 1868 1030 -32 -8 23 311 1832 980 -27 -2 3 322 1804 923 -14 1 -10 328 1779 863 4 2 -18
L5s 247 1926 988 -10 -9 30 221 1932 1046 11 -19 34 189 1940 1099 20 -23 39 150 1949 1148 15 -21 44 104 1960 1189 -2 -14 48 48 1972 1209 -20 -4 43 35 1971 1148 -13 -4 23 35 1967 1085 -7 -4 12 35 1963 1022 -3 -4 4 37 1958 959 1 -4 -2
L9 775 1642 422 0 -10 6 819 1634 382 4 -10 28 870 1625 354 6 -10 39 925 1615 372 1 -7 11
L3a 93 2114 603 27 -11 -70 83 2145 602 -7 -13 -72 69 2168 620 -28 -12 -69 53 2185 644 -40 -11 -63 38 2199 670 -49 -9 -57 24 2213 697 -55 -7 -51 9 2226 724 -61 -5 -43 -5 2238 751 -64 -3 -35 -20 2252 778 -67 -1 -26 -34 2266 805 -65 1 -15 -47 2283 830 -55 3 2 -55 2310 846 -18 7 37
L2g 210 2321 1000 -1 -3 0 169 2338 1013 -6 -16 0 129 2352 1030 -6 -23 2 89 2364 1050 -1 -23 4
N1 -235 1714 360 -5 5 -2 -259 1669 317 -4 7 -3 -284 1623 275 -7 7 -4 -307 1574 235 -10 8 -5 -322 1519 199 -7 14 -6
N2 -486 1447 698 -15 -6 25 -540 1445 708 -3 -8 0 -594 1441 719 9 -9 -19 -647 1430 724 20 -7 -24 -676 1416 682 20 -5 -18 -685 1405 629 13 -4 -13 -690 1396 575 6 -2 -8
N3 -594 1459 421 -6 0 0 -616 1504 393 -11 -8 -3 -624 1551 361 -6 -4 -2 -640 1598 329 -4 1 -1
N4 -675 1640 380 -2 -1 0 -697 1712 340 -2 0 0
N5 -469 1407 387 8 9 -64 -467 1394 356 -1 15 -61 -466 1374 328 -11 20 -52 -471 1342 321 -21 14 -25 -484 1311 328 -8 -2 13
N6 -268 1229 394 -17 -6 20 -242 1198 361 -25 -15 9 -218 1167 330 -27 -25 22 -217 1117 326 1 -8 -12
N7 -424 990 970 -2 -4 0 -476 972 992 14 -4 -41 -524 939 1003 17 -4 -40 -561 893 993 10 -3 -15 -590 844 976 2 -4 2
N8 -354 1381 300 -10 1 0 -355 1330 280 -11 0 -1 -357 1275 280 -13 -4 -2 -351 1225 300 -6 -2 -2
N9 -383 1391 341 -13 2 4 -394 1346 324 -23 0 1 -384 1298 320 -12 -3 -1
NA -324 1197 331 -10 0 13 -392 1120 337 3 5 -12
NB -294 1224 530 -6 4 7 -284 1234 469 -4 5 3 -274 1243 407 -2 5 0 -263 1252 346 -1 5 0 -250 1261 284 -2 4 4
NC -78 1337 220 -1 4 0 -106 1330 160 -2 4 1 -133 1323 100 -3 3 1
ND -77 1276 319 -12 -3 24 -99 1241 306 -19 3 21 -119 1204 303 -8 0 -11 -136 1169 320 13 2 -38
NE -30 1344 50 -2 0 0 -48 1311 41 -9 1 -2 -59 1275 50 -14 -4 -4 -56 1242 70 -12 -4 -4
NF -134 1469 421 0 -3 4 -177 1469 385 -6 -4 5 -215 1463 343 -8 -7 5 -246 1451 297 -5 -11 4 -273 1442 249 -1 -11 2 -301 1435 199 3 -6 1
NG -137 1479 499 0 -3 0 -176 1473 456 0 -4 0 -216 1468 414 0 -4 0 -259 1465 375 0 -4 0 -304 1468 338 0 -3 0 -349 1475 300 0 -3 0
NH -122 1448 440 0 -9 0 -175 1443 413 0 -7 1 -227 1433 387 0 -6 1 -277 1417 360 0 -6 2
NI -203 1351 380 -3 -23 9 -235 1342 334 -9 -18 1 -258 1371 290 -7 -11 -3 -270 1399 241 -1 -4 -4
NJ -525 1482 500 -2 -3 0 -550 1500 466 -4 -8 -2 -573 1522 433 -4 -10 -3 -593 1546 400 -3 -9 -4
NK -153 1606 420 -1 2 -1 -187 1564 386 -3 4 0 -226 1540 342 -2 5 0 -263 1529 292 -1 4 0 -300 1524 240 0 3 0
NL -114 1501 460 1 -15 -2 -150 1512 440 -9 -22 0 -184 1529 421 -16 -24 3 -216 1546 400 -21 -14 7
NM -534 1618 520 -2 -2 2 -576 1624 473 -8 -17 4 -612 1626 420 -12 -24 4
NN -350 1614 300 -4 -34 -5 -370 1622 260 0 -24 -3 -391 1625 219 2 -17 -1 -414 1624 180 2 -12 0
NP -390 2045 620 -3 -4 -7 -428 2087 607 -14 -34 -5 -474 2123 595 -12 -46 -3 -526 2147 583 -3 -41 -1 -584 2156 571 2 -27 0 -642 2151 560 -1 -5 0
NQ -362 2349 952 -34 -10 18 -403 2375 920 -31 -23 11 -442 2412 900 0 0 0
NR -415 2322 950 -21 -12 9 -457 2338 921 -12 -19 10 -504 2328 900 -1 0 6
S5 76 482 -136 -18 -12 16 32 534 -159 -11 -16 -2 -11 598 -140 -12 -14 -5 -58 653 -110 -13 -14 -4 -104 705 -72 -14 -13 -3 -146 758 -32 -14 -11 0 -186 812 10 -14 -11 5 -222 865 56 -13 -11 6 -255 917 106 -12 -10 3 -283 968 158 -11 -7 0 -306 1022 211 -11 -6 1 -327 1078 262 -11 -5 6
S7 -405 170 870 -36 16 -52 -400 281 885 -35 16 -50 -400 388 920 -30 11 -24 -394 494 955 -23 11 -9 -373 601 980 -16 13 -6 -336 707 987 -10 16 -8 -288 808 977 -3 17 -12 -247 911 966 -5 15 -20 -262 1021 965 -33 23 -23 -296 1102 1027 -44 25 -18 -316 1141 1130 -27 16 -11 -332 1168 1238 -4 5 -3
S4 315 440 175 -30 -6 6 288 517 174 -30 -6 6 237 579 168 -24 -8 2 183 640 162 -19 -9 -2 132 703 156 -17 -9 -4 82 767 156 -17 -10 -5 32 830 165 -17 -11 -3 -18 892 183 -17 -12 0 -69 952 205 -17 -13 3 -118 1011 231 -18 -14 8 -164 1071 261 -19 -15 11 -209 1131 293 -19 -16 15
S6a -534 266 410 -42 -1 -19 -557 349 489 -37 1 -14 -578 430 569 -31 1 -11 -594 512 651 -22 0 -13 -606 595 732 -15 4 -20 -614 681 810 -13 9 -23 -618 771 884 -16 10 -6 -611 859 959 -18 6 0 -584 951 1023 -12 16 0 -543 1055 1035 -9 28 0 -498 1150 990 -7 19 0 -452 1220 910 -8 8 0
S6b -612 503 625 -18 3 0 -625 580 658 -17 -1 0 -632 661 682 -17 3 0 -632 742 708 -15 5 0 -629 824 728 -14 11 0 -618 908 734 -15 11 0 -600 990 726 -17 10 0 -577 1068 703 -17 9 0 -552 1139 666 -15 8 0 -524 1201 615 -12 7 0 -498 1257 557 -12 6 0 -466 1311 500 -6 13 0
K2 -479 937 1007 -9 9 19 -521 903 1049 -14 19 26 -543 845 1028 -18 16 7 -550 795 981 -13 20 -20 -555 752 926 -3 24 -30 -555 724 863 3 4 -8
K3 -318 1193 340 -4 1 0 -330 1140 329 -10 4 0 -350 1088 336 -12 8 1 -377 1046 360 -3 1 1
K3l -352 1164 300 -2 1 -1 -372 1125 300 -9 1 -2 -385 1088 320 -5 3 0
K5 -440 1441 99 -9 5 4 -430 1396 136 -7 3 3 -417 1355 178 -8 -1 2 -402 1313 217 -10 -3 0 -384 1269 253 -12 -7 -2 -364 1224 287 -11 -11 -4 -349 1177 320 -9 -11 -5
K6 -376 1173 340 -4 3 0 -405 1146 383 -6 6 0 -436 1117 426 -7 8 0 -467 1087 465 -7 6 0 -500 1051 501 -1 2 0
K7 -403 1204 379 -10 7 0 -423 1172 421 -12 8 0 -443 1143 465 -13 9 0 -462 1116 511 -13 10 0 -480 1090 558 -13 10 0 -498 1064 604 -12 9 0 -517 1037 651 -11 9 0
K8 -393 1409 240 -8 1 -4 -433 1351 280 -9 3 -2
K1 -202 1287 301 -8 -1 -2 -191 1236 259 -10 -1 -2 -177 1189 215 -11 0 -1 -163 1143 168 -12 -1 1 -152 1094 124 -13 -4 2 -147 1039 87 -17 -10 3 -143 978 59 -19 -12 3 -125 918 40 -4 -2 4
K4 58 1257 -20 -5 -8 0 4 1275 -27 -5 -9 0 -49 1293 -29 -5 -10 0 -103 1311 -24 -5 -12 0 -156 1328 -15 -5 -12 0 -209 1344 -4 -5 -12 0 -260 1363 12 -4 -13 1 -309 1383 31 -4 -14 1 -356 1405 55 -4 -13 1 -401 1428 80 -4 -12 2
K4b -9 1271 -20 -2 -9 0 -62 1281 -12 -2 -9 0 -114 1292 -4 -2 -8 0 -165 1306 6 -2 -8 0 -215 1321 18 -3 -8 0 -265 1338 30 -3 -8 -1
HA 30 1488 691 -2 -3 -20 80 1465 653 -4 -6 -14 131 1439 617 -7 -9 -9 184 1408 588 -8 -10 -7 236 1367 579 -6 -10 -7 280 1316 585 -6 -11 -6 321 1263 589 -9 -14 0 367 1213 583 -8 -10 2 416 1169 570 -3 -1 -4
HB 173 1335 409 9 -6 -25 188 1346 469 0 -11 -11 209 1342 529 -6 -15 -4 237 1309 574 -4 -15 -10 272 1261 594 -4 -13 -11 310 1211 590 -6 -10 -4 346 1160 577 -5 -5 0
HC 156 1324 300 -3 -1 1 156 1279 272 -3 -2 2 156 1230 251 -5 -2 1 170 1180 240 -8 -4 1
HD 84 1345 220 -4 0 0 92 1283 197 -5 -4 -2 119 1224 215 -4 -8 -2 164 1205 260 0 -7 -1
HE 97 1273 200 -6 9 -3 78 1229 175 -13 4 -1 79 1175 170 -2 -2 0
HF 174 1476 552 13 -45 30 185 1471 587 6 -51 29 201 1469 621 1 -53 24 230 1477 643 5 -45 8 267 1481 650 1 -6 -8
HG 43 1545 499 4 -35 -6 68 1537 516 0 -28 -1 91 1542 534 -1 -29 4 116 1543 550 -2 -6 3
L2q 280 2163 1049 -1 0 -2 254 2204 1077 -24 -7 -10 223 2244 1099 -36 -12 -13 193 2286 1122 -34 -13 -11 171 2328 1151 -8 -4 0
j1 -391 1423 75 6 0 0 -438 1436 98 6 0 0
j2 768 1682 296 6 0 0 821 1694 294 6 0 0
j3 -268 1393 251 6 0 0 -281 1437 244 6 0 0
j4 -486 931 1014 6 0 0 -503 964 999 6 0 0
j5 -143 1469 413 6 0 0 -150 1492 449 6 0 0
j6 -954 2440 915 6 0 0 -985 2488 923 6 0 0
j7 -354 1370 296 6 0 0 -374 1365 335 6 0 0
j8 -545 2521 818 6 0 0 -532 2520 752 6 0 0
j9 -438 1432 107 6 0 0 -462 1489 75 6 0 0
j10 821 1520 46 6 0 0 804 1551 19 6 0 0
j11 -83 1266 315 6 0 0 -37 1266 346 6 0 0
j12 129 2148 1012 6 0 0 102 2200 993 6 0 0
j13 -252 1259 296 6 0 0 -201 1270 290 6 0 0
j14 -427 1360 274 6 0 0 -411 1342 329 6 0 0
j15 599 1917 733 6 0 0 560 1880 770 6 0 0
j16 -427 1360 274 6 0 0 -481 1374 303 6 0 0
j17 -407 1197 388 6 0 0 -397 1155 364 6 0 0
j18 -267 1420 365 6 0 0 -274 1469 362 6 0 0
j19 106 1543 544 6 0 0 153 1533 547 6 0 0 167 1518 520 6 0 0
j20 -200 1278 293 6 0 0 -226 1319 329 6 0 0 -251 1326 337 6 0 0
j21 176 1337 420 6 0 0 125 1337 436 6 0 0
j22 -701 2601 954 6 0 0 -688 2573 921 6 0 0 -713 2551 911 6 0 0
j23 -324 1069 254 6 0 0 -352 1111 296 6 0 0 -373 1118 309 6 0 0
j24 279 1807 338 6 0 0 274 1788 298 6 0 0 237 1782 291 6 0 0
j25 -321 1182 338 6 0 0 -290 1206 360 6 0 0 -264 1182 377 6 0 0
j26 -131 1179 315 6 0 0 -171 1161 322 6 0 0 -199 1185 307 6 0 0
j27 -513 1043 641 6 0 0 -544 1043 692 6 0 0 -562 1073 702 6 0 0
j28 384 2085 1108 6 0 0 430 2063 1110 6 0 0 441 2054 1151 6 0 0
j29 768 1682 296 6 0 0 825 1659 311 6 0 0 830 1637 345 6 0 0
j30 147 2171 1160 6 0 0 104 2231 1145 6 0 0 110 2261 1127 6 0 0
j31 -355 1616 289 6 0 0 -317 1612 295 6 0 0 -296 1617 251 6 0 0
j32 -356 1731 737 6 0 0 -360 1756 715 6 0 0 -378 1734 674 6 0 0
j33 -128 1324 111 6 0 0 -157 1315 27 6 0 0 -158 1312 -3 6 0 0
j34 156 1314 294 6 0 0 169 1347 355 6 0 0 185 1325 390 6 0 0
j35 -542 1619 511 6 0 0 -466 1619 542 6 0 0 -429 1626 518 6 0 0
j36 -128 1324 111 6 0 0 -112 1302 47 6 0 0 -61 1285 40 6 0 0
j37 259 2146 1166 6 0 0 236 2200 1120 6 0 0 269 2214 1079 6 0 0
j38 99 2361 1045 6 0 0 54 2328 1077 6 0 0 66 2270 1082 6 0 0
j39 -434 2404 904 6 0 0 -505 2483 851 6 0 0 -518 2509 822 6 0 0
j40 -498 1447 700 6 0 0 -391 1470 649 6 0 0 -373 1495 609 6 0 0
j41 -285 2221 590 6 0 0 -197 2270 567 6 0 0 -185 2329 589 6 0 0
j42 89 2125 603 6 0 0 103 2005 636 6 0 0 84 1971 672 6 0 0
j43 39 1484 684 6 0 0 -15 1546 773 6 0 0 6 1580 814 6 0 0
j44 -157 2017 838 6 0 0 -242 2001 767 6 0 0 -288 2051 752 6 0 0"""
PAINT = """
6 943 221 877 250 809 266 746 291 702 310 683 309 688 290
7 870 318 909 301 927 269 916 241
7 839 317 877 299 894 270 880 251
7 807 312 839 296 856 273 850 257
6 777 307 799 296 809 278 798 264
6 746 299 768 294 778 280 769 269
6 780 254 800 234 830 234 848 248
6 808 223 829 201 853 208 864 239
6 831 196 847 166 862 187 872 232
5 843 162 851 121 857 96
5 876 217 867 164 859 97
7 913 227 902 191
6 925 201 903 162
6 920 161 893 138
7 919 131 892 109
5 929 106 926 84
14 657 248 680 216 706 183
11 706 183 703 139 708 88
7 687 82 697 54 707 13 713 -25
9 672 79 669 37 680 -5 693 -32
6 677 733 701 712 718 696
7 672 716 716 675 748 648 762 606
29 1073 76 1028 92
32 1023 96 989 86 957 62
9 955 54 946 22 924 4
4 1110 60 1079 50 1050 57
11 910 77 917 33
4 885 76 905 53
17 1114 140 1073 136 1032 134
5 1245 51 1196 59 1128 59"""
BLADES = {l.split()[0]: np.array(l.split()[1:], float).reshape(-1, 6) / 1000 for l in BLADES.strip().splitlines()}; PAINT = [np.array(l.split(), float) / 1000 for l in PAINT.strip().splitlines()]; HEART = np.array([-.05, 1.55, .42])
def facing(P, m, out, S=40.):
    """Quads turned so that they look along out (one direction for each, or one for all)."""
    P = np.asarray(P, float); n = np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]); w = (n * out).sum(1) < 0; P = np.where(w[:, None, None], P[:, [0, 3, 2, 1]], P); return Mesh(P, None, np.broadcast_to(m, (len(P),)).copy(), 0, S)
BRIGHT = "N1 N2 N3 N8 NC NM NR N4 N9 ND NQ K8".split()                                                                   # small leaves that are polished on both sides
def stations(b, tol):
    """Fewest points of a dense line from which it comes back within the tolerance."""
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(b[:, :3], axis=0), axis=1))]; keep = {0, len(b) - 1}; todo = [(0, len(b) - 1)]
    while todo:
        i, j = todo.pop()
        if j - i < 2: continue
        t = ((L[i:j + 1] - L[i]) / (L[j] - L[i]))[:, None]; d = b[i:j + 1] - (b[i] + (b[j] - b[i]) * t); e = np.maximum(np.linalg.norm(d[:, :3], axis=1), .8 * np.linalg.norm(d[:, 3:], axis=1)); m = int(e.argmax())
        if e[m] > tol: keep.add(i + m); todo += [(i, i + m), (i + m, j)]
    return sorted(keep)
def ribbon(k, q):
    """Blade or strut from its line of nodes: middle and half width. A thin leaf with a slight ridge and round tips, bright where its edge is worn; a side that looks up shows the sky in its steel."""
    a = BLADES[k]; leaf = k[0] not in "SKHj"; dk = I["liner" if k[0] == "S" else "black"]; half = .0045 if k[0] == "S" else .0026; b = spline(a, 8)
    if k[0] == "j": return tube(a[:, :3], [.0075, .0050, .0065][:: 4 - len(a)], 3, dk, cap=False)
    w = np.linalg.norm(b[:, 3:], axis=1); ok = np.flatnonzero(w > .0025); ok = ok if len(ok) else np.array([w.argmax()]); s = np.stack([np.interp(np.arange(len(b)), ok, b[ok, 3 + i] / w[ok]) for i in range(3)], 1); s /= np.linalg.norm(s, axis=1, keepdims=True)
    if leaf and q < 2:                                                                          # round tips
        for e in (0, -1):
            if w[e] < .009: continue
            u = unit(b[e, :3] - b[1 if e == 0 else -2, :3]); x = np.array([b[e, :3] + u * w[e] * v for v in ((.42, .74) if q == 0 and w[e] > .018 else (.6,))]); y = w[e] * np.array((.74, .22) if q == 0 and w[e] > .018 else (.35,)); z = np.repeat(s[e:e + 1] if e == 0 else s[-1:], len(y), 0); d = np.c_[x, z * y[:, None]]
            if e == 0: b, w, s = np.r_[d[::-1], b], np.r_[y[::-1], w], np.r_[z, s]
            else: b, w, s = np.r_[b, d], np.r_[w, y], np.r_[s, z]
    wide = w.max() > .036; c = b[:, :3]; g = np.gradient(c, axis=0); g /= np.linalg.norm(g, axis=1, keepdims=True); s = s - g * (s * g).sum(1, keepdims=True); s /= np.linalg.norm(s, axis=1, keepdims=True); N = np.cross(g, s); N *= 1. if ((c - HEART) * N * w[:, None]).sum() > 0 else -1.
    i = stations(np.c_[c, s * w[:, None]], (.0054 if w.max() > .034 else .0090, .016, .040, .2)[q]); c, s, w, N = c[i], s[i], w[i], N[i]; w = np.maximum(w, (0, .003, .3 * w.max(), .35 * w.max())[q]); l, r, m = c - s * w[:, None], c + s * w[:, None], c + N * (.13 * w)[:, None]; e = N * (half if k != "S5" else np.minimum(.013, .13 * np.linalg.norm(c - c[0], axis=1))[:, None]) if q == 0 else N * 0; i = np.arange(len(c) - 1); O = N[i] + N[i + 1]; o = []
    y = O[:, 1] / np.linalg.norm(O, axis=1); li = I["zinc"] if k in BRIGHT else I["skeleton"]; up, dn = (np.where(((v if k == "M5" else np.full(len(v), v.mean())) > .5) & leaf & (k != "N7") | (k in BRIGHT), li, dk) for v in (y, -y))
    st = lambda A, B, m, out, S=40.: o.append(facing(np.stack([A[i], B[i], B[i + 1], A[i + 1]], 1), m, out, S))
    if q == 0 and w.max() < .021 and leaf: b = c - N * half * 2.4; x = s[i] + s[i + 1]; st(l, r, up, O); st(l, b, dk, -x - O); st(b, r, dk, x - O); return join(o)
    if q == 0 and wide: st(l + e, m + e, up, O); st(m + e, r + e, up, O); st(l - e, m - e, dn, -O); st(m - e, r - e, dn, -O)
    else: st(l + e, r + e, up, O); st(l - e, r - e, dn, -O)
    if q == 0: x = s[i] + s[i + 1]; g = I["skeleton"] if leaf else dk; st(l - e, l + e, g, -x, 20.); st(r - e, r + e, g, x, 20.)
    return join(o)
def sheet(A, B, m, heart=None, nv=1, S=35., out=None):
    """Ruled plate between two lines of equally many points, seen from the side away from heart or along out."""
    A, B = np.asarray(A, float), np.asarray(B, float); v = np.linspace(0, 1, nv + 1)[:, None, None]; G = A[None] * (1 - v) + B[None] * v; P = np.stack([G[:-1, :-1], G[:-1, 1:], G[1:, 1:], G[1:, :-1]], 2).reshape(-1, 4, 3); u = P.mean(1) - np.asarray(heart, float) if out is None else np.asarray(out, float); n = np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]); return Mesh(P if (n * u).sum() > 0 else P[:, [0, 3, 2, 1]], None, m, 0, S)
WEDGE = dict(front=[(.082, .504, -.158), (.210, .531, -.096), (.340, .545, .014), (.459, .553, .123), (.497, .531, .266)], back=[(.045, .480, -.125), (.155, .520, .050), (.225, .530, .155), (.340, .535, .262), (.497, .531, .300)], foot=[(.540, 0, -.262), (.620, 0, -.175), (.715, 0, -.050), (.800, 0, .120), (.850, 0, .300)], rear=[(.158, 0, .084), (.230, 0, .190), (.340, 0, .290), (.520, 0, .390), (.850, 0, .300)], side=[(.540, 0, -.262), (.345, 0, -.170), (.158, 0, .084)])
SHELL = dict(top=[(-.358, .308, .860), (-.406, .293, .850), (-.468, .259, .750), (-.489, .236, .550), (-.496, .214, .402)], rim=[(-.436, .288, .905), (-.485, .264, .885), (-.522, .238, .765), (-.541, .218, .560), (-.546, .198, .388)], foot=[(-.252, 0, .583), (-.296, 0, .536), (-.347, 0, .450), (-.366, 0, .232), (-.355, 0, .113)], rear=[(-.300, 0, .660), (-.348, 0, .600), (-.402, 0, .490), (-.420, 0, .250), (-.410, 0, .130)])
def blocks(q):
    """The wedge that the figure steps on, the curved plate behind and the strut that spreads into a foot."""
    s = {0: slice(None), 1: slice(None), 2: slice(None, None, 2), 3: slice(None, None, 4)}[q]; b, li, hi = I["liner"], I["skeleton"], I["skeleton"]; W = {k: v[s] if len(v) == 5 else v[:: 1 if q < 2 else 2] for k, v in WEDGE.items()}; H = {k: v[s] for k, v in SHELL.items()}; c = (.40, .25, .08); d = (-.45, .10, .60)
    h = np.array([0, .18, .40, .66, .86, 1]) if q == 0 else np.array([0, .5, 1]) if q == 1 else np.array([0, 1.]); g = np.where(h[:-1] < .38, b, hi); r = BLADES["S6a"]; T = r[0] + (r[1] - r[0]) * .07; a, z = T[:3] - T[3:], T[:3] + T[3:]; a, z = (a, z) if a[0] > z[0] else (z, a)
    line = lambda u, v, p: np.c_[u[0] + (v[0] - u[0]) * h ** p, u[1] * (1 - h), u[2] + (v[2] - u[2]) * h ** p]; L, K, R = line(a, (-.355, 0, .113), 1.), line(z, (-.516, 0, -.100), 1.55), line(z + [-.006, 0, .022], (-.668, 0, .258), 2.5); X = (L + K) / 2 + np.c_[h ** 1.55, 0 * h, h ** 1.55] * .025; Y = (K + R) / 2 + np.c_[-.034 * h ** 1.55, 0 * h, -.020 * h ** 1.55]
    for k, y, e in (("top", .214, (-.004, 0, .006)), ("rim", .198, (-.050, 0, .010))): H[k] = [*H[k][:-1], a + (np.array([-.355, 0, .113]) - a) * (1 - y / a[1]) + e]                          # the plate ends at the foot
    A = W["front"][:1] + ([(.064, .492, -.142)] if q < 2 else []) + W["back"][:1]; o = [sheet(W["front"], W["foot"], b, c, 2 if q == 0 else 1, 50.), sheet(W["front"], W["back"], li, c), sheet(W["back"], W["rear"], b, c), sheet(A, W["side"], b, c, 1, 25.), sheet([W["front"][-1], W["back"][-1]], [W["foot"][-1], W["rear"][-1]], b, None, 1, 35., (.8, .4, .5)), sheet(H["top"], H["foot"], b, None, 2 if q == 0 else 1, 50., (1, .3, -.5)), sheet(H["top"], H["rim"], hi, None, 1, 35., (0, 1, 0))]
    if q < 3: o += [sheet(H["rim"], H["rear"], b, None, 1, 50., (-1, .2, .4)), sheet([H["top"][0], H["rim"][0]], [H["foot"][0], H["rear"][0]], b, None, 1, 35., (0, 0, 1))]
    u, v, x = (1, .1, -.9), (-.9, .3, -.5), (.2, 0, 1); o += [sheet(L, X, b, None, 1, 50., u), sheet(X, K, b, None, 1, 50., u), sheet(K, Y, g, None, 1, 75., v), sheet(Y, R, g, None, 1, 75., v), sheet(R, L, b, None, 1, 50., x)] if q < 2 else [sheet(L, K, b, None, 1, 50., u), sheet(K, R, hi, None, 1, 50., v)]
    return join(o)
def hat(q):
    """Top hat, brim up, on the head of the cane that rises out of the sleeve."""
    p = [(0, -.118), (.060, -.117), (.084, -.110), (.0925, -.094), (.0935, -.016), (.108, -.010), (.134, -.007), (.156, .004), (.1655, .022), (.160, .040), (.143, .048), (.124, .043), (.109, .026), (.096, -.006), (.084, -.096), (0, -.102)]; p = p if q == 0 else [p[i] for i in (0, 2, 4, 6, 8, 10, 13, 15)] if q == 1 else [p[i] for i in ((2, 4, 8, 13) if q == 2 else (3, 8, 13))]
    u = unit(np.array([.100, .885, -.455])); z = unit(np.array([0, 0, -1.]) - u * -u[2]); g = lathe(p, (16, 10, 6, 4)[q], I["black"], S=50., cap=False).scale(1, 1, .87); o = [put(g, np.stack([np.cross(u, z), u, z], 1), (.765, 1.450, -.130)), tube([(.757, 1.350, -.262), (.712, .690, .262)], .0115 if q < 2 else .014, (7, 4, 3, 3)[q], I["black"], S=60.)]
    if q < 2: o.append(tube([(.750, 1.318, -.266), (.755, 1.346, -.270), (.770, 1.358, -.274), (.795, 1.338, -.277), (.824, 1.307, -.279)][:: 1 if q == 0 else 2], [.0130, .0215, .0225, .0140, .0035][:: 1 if q == 0 else 2], (7, 4)[q], I["black"], S=60.))
    return join(o)
GRAIN = np.random.default_rng(11).random((16, 16, 16)) * 2 - 1
def crease(x, y, z):
    """Crest lines of crumpled cloth: 1 on the crest, falling off to both sides."""
    a = [np.broadcast_to(v, np.broadcast(x, y, z).shape) for v in (x, y, z)]; i = [np.floor(v).astype(int) for v in a]; f = [v - k for v, k in zip(a, i)]; f = [v * v * (3 - 2 * v) for v in f]; n = 0
    for c in range(8): b = (c & 1, c >> 1 & 1, c >> 2); n = n + GRAIN[tuple((k + e) % 16 for k, e in zip(i, b))] * np.prod([v if e else 1 - v for v, e in zip(f, b)], 0)
    return 1 - 2.4 * np.abs(n) ** .8
def suit_field(x, y, z):
    """The skeleton suit that has dropped to the ground: one sleeve still stands up round the cane, the chest hangs from it like a curtain with a hollow beneath, the other sleeve falls to the front and the legs lie folded."""
    E = lambda c, r, R=None: C.ell(x, y, z, c, r, R) if R is not None else C.ell(x, y, z, c, r); H = lambda p, r, k=.012: C.chain(x, y, z, p, r, k)
    b = E((.842, .238, .092), (.112, .150, .108), C.rot("x", -14) @ C.rot("z", 12)); b = smin(b, E((.832, .222, -.005), (.108, .098, .066)), .04); b = smin(b, H([(.835, .300, .110), (.735, .322, .062), (.640, .336, -.010)], [.085, .054, .040], .02), .04); b = np.maximum(b, -E((.786, .112, -.075), (.052, .062, .080)))
    b = smin(b, H([(.846, .185, -.040), (.843, .130, -.052)], [.036, .020]), .015); b = smin(b, H([(.872, .335, .195), (.826, .425, .222), (.795, .505, .278), (.738, .600, .280), (.690, .688, .252)], [.066, .026, .046, .066, .036], .022), .03)
    a = H([(.634, .338, -.022), (.655, .275, -.078), (.698, .190, -.110), (.694, .125, -.132)], [.036, .048, .060, .062]); a = smin(a, H([(.690, .085, -.140), (.688, .050, -.205)], [.064, .058]), .010); a = np.maximum(a, .011 - np.hypot(y - .118 + .15 * (x - .73), z + .200)); b = smin(b, a, .010)
    b = smin(b, E((.689, .049, -.205), (.075, .047, .052)), .012); p = E((1.010, .082, .020), (.088, .078, .096)); p = smin(p, H([(1.030, .036, -.060), (.950, .034, -.098), (.862, .034, -.112), (.812, .046, -.100)], [.040, .036, .034, .028]), .018); p = smin(p, H([(.812, .046, -.100), (.800, .078, -.080), (.850, .094, -.062), (.904, .078, -.058)], [.028, .024, .023, .022]), .010)
    p = smin(p, H([(.900, .085, .060), (.990, .110, .090), (1.060, .118, .125), (1.122, .118, .148)], [.050, .050, .050, .052]), .012); p = smin(p, H([(1.090, .040, .040), (1.160, .036, .005), (1.214, .034, -.050)], [.046, .048, .050]), .012); p = smin(p, H([(1.000, .060, .160), (1.050, .055, .250), (1.045, .052, .330)], [.055, .052, .050]), .012); b = smin(b, p, .010)
    b = np.maximum(b, -H([(.850, .064, -.150), (.822, .064, -.098)], [.015, .013]))
    w = np.clip((y - .35) / .07, 0, 1); w = w * w * (3 - 2 * w); t = 11 * (y - .4); u, v = (x - np.interp(y, [.335, .425, .505, .60, .69], [.872, .826, .795, .738, .69])) * 19, (z - np.interp(y, [.335, .425, .505, .60, .69], [.195, .222, .278, .28, .252])) * 19; Y = np.minimum(y, .13) + .42 * np.maximum(y - .13, 0); g = np.clip((.17 - y) / .06, 0, 1)
    n = (1 - w) * (.0135 + .0035 * g) * crease(x * 15 + 3.3, Y * 15, z * 15 + 9.1) + w * .0090 * crease(u * np.cos(t) - v * np.sin(t) + 2.2, y * 7, u * np.sin(t) + v * np.cos(t) + 5.1); b = b - n - .0052 * crease(x * 31, Y * 31 + 5.7, z * 31)
    for c, d, a, e, L, _ in MOUTHS:
        h, v, d = facet(d); u = [x - c[0], y - c[1], z - c[2]]; o = lambda n: u[0] * n[0] + u[1] * n[1] + u[2] * n[2]; b = np.maximum(b, -np.maximum(np.maximum((np.hypot(o(h) / a, o(v) / e) - .96) * min(a, e), -o(d) - .95 * L), o(d) - .10))
    return np.maximum(b, -y)
def facet(d): d = unit(np.array(d, float)); h = unit(np.cross([0, 1, 0], d)); return h, np.cross(d, h), d
def mouth(c, d, a, b, L, seed, n=8):
    """Open end of a sleeve or a leg: soft cloth ring, dark inside. d = where it looks, a and b = half width and height."""
    h, v, d = facet(d); t = np.arange(n) / n * 2 * np.pi; k = 1 + .10 * np.sin(2 * t + seed) + .08 * np.sin(3 * t + 2 * seed); R = h * (np.cos(t) * k * a)[:, None] + v * (np.sin(t) * k * b)[:, None]; e = np.roll(np.arange(n), -1); u = R + R[e]; j = np.arange(n); G = [np.array(c) + d * p + R * s for p, s in ((-L, .88), (0, 1.04), (-.004, .84), (-L, .62))]
    s = lambda A, B, m, o: facing(np.stack([A, B, B[e], A[e]], 1), m, o, 70.); q = G[3]; return join([s(G[0], G[1], I["webbing"], u), s(G[1], G[2], I["webbing"], u * .3 + d * .1), s(G[2], G[3], I["under"], -u), facing([(q[0], q[1], q[2], q[3]), (q[0], q[3], q[4], q[7]), (q[4], q[5], q[6], q[7])], I["under"], d)])
MOUTHS = [((.6995, .345, .018), (-.14, .42, -.90), .043, .035, .055, .4), ((.676, .700, .244), (-.70, .60, -.40), .034, .036, .045, 1.9), ((.688, .046, -.258), (-.12, .20, -.97), .068, .036, .060, 3.1), ((1.166, .118, .160), (.94, .05, .30), .050, .048, .050, 4.4), ((1.244, .042, -.085), (.60, .10, -.80), .052, .040, .050, 5.3)]
class _Suit(list):
    def __getitem__(s, q):
        if not len(s): s.extend(C.triplanar(shade(Mesh(g.P, None, g.M, 0, 52.))) for g in C.levels(suit_field, (.48, -.006, -.34), (1.31, .775, .42), .0062, ((1160, .0032), (250, .009), (46, .025), (10, .08)), I["webbing"]))
        return list.__getitem__(s, q)
SUIT = _Suit(); EYE = np.array([0, 1.6, -4.65])
def painted(g, rows, n):
    """Bones painted on the cloth: strokes drawn from where people stand, cut along the triangles of the mesh g and laid 3 mm above them."""
    A = np.concatenate([g.P[:, [0, 1, 2]], g.P[:, [0, 2, 3]]]); N = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]); l = np.linalg.norm(N, axis=1); N = N / np.maximum(l, 1e-12)[:, None]; k = (l > 1e-8) & ((N * (EYE - A[:, 0])).sum(1) > .12 * np.linalg.norm(EYE - A[:, 0], axis=1)); A, N = A[k], N[k]; E = EYE[:2]; F = E + (A[..., :2] - E) * (EYE[2] / (EYE[2] - A[..., 2]))[..., None]; lo, hi = F.min(1), F.max(1); h = (N * (A[:, 0] - EYE)).sum(1); cr = lambda a, b: a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]; F = np.where((cr(F[:, 1] - F[:, 0], F[:, 2] - F[:, 0]) < 0)[:, None, None], F[:, ::-1], F); o = []
    ray = lambda p: np.r_[p - E, -EYE[2]]; depth = lambda p, i: h[i] / (N[i] @ ray(p))
    def cut(q, t):
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            d = [cr(b - a, p - a) for p in q]; r = []
            for i in range(len(q)):
                j = (i + 1) % len(q)
                if d[i] >= 0: r.append(q[i])
                if (d[i] >= 0) != (d[j] >= 0): r.append(q[i] + (q[j] - q[i]) * (d[i] / (d[i] - d[j])))
            q = r
            if len(q) < 3: return []
        return [p for i, p in enumerate(q) if np.linalg.norm(p - q[i - 1]) > 6e-4]
    for r in rows:
        p = r[1:].reshape(-1, 2); c = spline(p, 4) if len(p) > 2 else p; c = c[stations(np.c_[c, c[:, 0] * 0], .0048 if n > 1 else .009)]; t = np.gradient(c, axis=0); s = np.c_[-t[:, 1], t[:, 0]]; s = s / np.linalg.norm(s, axis=1, keepdims=True) * r[0] * np.r_[.6, np.ones(len(c) - 2), .6][:, None]
        for i in range(len(c) - 1):
            Q = np.array([c[i] - s[i], c[i] + s[i], c[i + 1] + s[i + 1], c[i + 1] - s[i + 1]])
            for t in np.flatnonzero((lo < Q.max(0)).all(1) & (hi > Q.min(0)).all(1)):
                w = cut(list(Q), F[t])
                if len(w) < 3: continue
                m = np.mean(w, 0); d = depth(m, t); e = np.flatnonzero((lo <= m).all(1) & (hi >= m).all(1)); e = [k for k in e if all(cr(F[k][(a + 1) % 3] - F[k][a], m - F[k][a]) >= 0 for a in range(3)) and depth(m, k) < d - .002]
                if e: continue
                v = [EYE + ray(p) * (depth(p, t) - .0032 / 4.9) for p in w]; o += [(v[0], v[a], v[a + 1], v[min(a + 2, len(v) - 1)]) for a in range(1, len(v) - 1, 2)]
    P = np.array(o); return facing(P, I["white"], EYE - P.mean(1), 80.)
ORDER = sorted((k for k in BLADES if k[0] != "j"), key=lambda k: -np.linalg.norm(np.diff(BLADES[k][:, :3], axis=0), axis=1).sum() * (np.linalg.norm(BLADES[k][:, 3:], axis=1).max() + .01))
@prop("statue_dooley", (8, 22, 60, 240), solid=[(-.11, 0, .525, 1.02, 2.2, .85), (.20, 0, -.035, .28, .55, .27), (.47, 0, .045, .54, .55, .60), (-.51, 0, .01, .32, .30, .24), (.79, 0, .03, .40, .42, .62), (1.13, 0, .06, .32, .16, .56), (.76, .42, .26, .24, .34, .20), (.64, 1.2, .50, .50, .7, .32)], shade=1.4, **STATUE)
def statue_dooley(q):
    K = list(BLADES) if q == 0 else [k for k in BLADES if k[0] != "j"] if q == 1 else ORDER[:32] if q == 2 else ORDER[:10]; g = SUIT[q]; o = [ribbon(k, q) for k in K] + [blocks(q), hat(q)]
    if q == 0: o += [mouth(*v) for v in MOUTHS]
    if q < 2: o.append(painted(g, PAINT if q == 0 else PAINT[:1] + PAINT[1:6:2] + PAINT[6:10:2] + PAINT[11:15:3] + PAINT[16:], 2 if q == 0 else 1))
    return join([skeleton(q), g] + [C.triplanar(shade(p)) for p in o])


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
