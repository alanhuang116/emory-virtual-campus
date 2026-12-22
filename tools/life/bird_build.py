"""Builds the birds from the rings, measures and tiles of bird_species.py: per species a model at rest (closed wings) and one in the air (spread wings), three levels of detail each.
Both share one skeleton, so a bird changes from one to the other in the moment when its wings are folded back."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, bird_paint as P
from bird_species import SPECIES, st, C
from pack import Model, HARD, EYE, FEATHER, WING, GLOSS
BONES = ['body', 'neck', 'head', 'tail', 'thighL', 'tarsL', 'toesL', 'thighR', 'tarsR', 'toesR', 'wingL1', 'wingL2', 'wingL3', 'wingR1', 'wingR2', 'wingR3', 'prop']
PARENT = [-1, 0, 1, 0, 0, 4, 5, 0, 7, 8, 0, 10, 11, 0, 13, 14, 2]; B = {b: i for i, b in enumerate(BONES)}; NB = len(BONES); MX = np.array([-1, 1, 1.0]); ELBOW, WRIST = .24, .47
unit = lambda v: np.asarray(v, float) / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)

def two(m, v, f, n, uv, tile, bone, mat, right, tint=(1, 1, 1), ao=1.0):
    """A left piece and its mirror image."""
    m.add(v, f, n, uv, tile, bone, mat, tint, ao); m.add(np.asarray(v) * MX, np.asarray(f)[:, ::-1], np.asarray(n) * MX, uv, tile, right, mat, tint, ao)

class Bird:
    def __init__(s, name, tile, white):
        s.sp = sp = SPECIES[name]; s.name = name; s.tile = tile; s.white = (white[0] + 4, white[1] + 4, 0, 0); r = np.array(sp['rings'], float)[::-1]; s.r = r; s.z0, s.z1 = r[0, 0], r[-1, 0]
        from scipy.interpolate import PchipInterpolator
        s.f = PchipInterpolator(r[:, 0], r[:, 1:], extrapolate=False); s.leg = sp['leg']; s.wing = sp['wing']; s.tl = sp['tail']; k = np.array(s.leg['k'], float); s.knee = k; s.ankle = k + s.leg['tib'] * unit((0, -.62, -.78)); s.foot = s.ankle + s.leg['tars'] * unit((.02, -.95, .30))
        w = s.wing; s.shoulder = np.array([w['x'], w['y'], w['z']], float); x = lambda t: s.shoulder + (t * w['semi'], 0, 0); s.nz, s.hz = sp['neck'], sp['head']; yn, yh = s.ring(s.nz)[0], s.ring(s.hz)[0]; bt = sp['bill']['tip']
        j = [(0, 0, 0), (0, yn - 1, s.nz), (0, yh, s.hz), (0, s.tl['y'], s.tl['z']), s.knee, s.ankle, s.foot, s.knee * MX, s.ankle * MX, s.foot * MX, s.shoulder, x(ELBOW), x(WRIST), s.shoulder * MX, x(ELBOW) * MX, x(WRIST) * MX, (0, bt[1], bt[0])]; s.j = np.array(j, float)
    def ring(s, z): return s.f(np.clip(z, s.z0, s.z1))    # middle line, half width, up, down, place in the tile
    def surf(s, z, a, off=0.0, wmin=0.0):
        """Point of the skin at place z and angle a (0 back … pi belly), pushed out by off mm."""
        z, a, off = np.broadcast_arrays(np.asarray(z, float), np.asarray(a, float), np.asarray(off, float)); q = s.ring(z); w = np.maximum(q[..., 1], wmin); u = np.maximum(q[..., 2], wmin * .8); d = np.maximum(q[..., 3], wmin * .8); x = np.sin(a); y = np.cos(a); return np.stack([(w + off) * x, q[..., 0] + (np.where(y > 0, u, d) + off) * y, z], -1)
    def skin(s, z):
        t1 = st(s.nz - 27 * s.k, s.nz + 8 * s.k, z); t2 = st(s.nz + 5 * s.k, s.hz + 4 * s.k, z); W = np.zeros((len(z), NB)); W[:, 0] = 1 - t1; W[:, 1] = t1 * (1 - t2); W[:, 2] = t1 * t2; return W
    @property
    def k(s): return s.sp['mm'] / 250
    def body(s, m, zs, half, fly):
        """The trunk with neck and head. In the air the flank shows what the closed wing hides, so the picture is pulled over it."""
        lo = s.sp['band'][1]; cut = .40 if fly else .56; a = np.linspace(0, np.pi, half + 1); fat = 1 / np.cos(np.pi / 2 / half) ** .7; V, U, N = [], [], []; rows = []
        def tex(ang, sv, lower):
            t = ang / np.pi; up = t / cut * (.20 if fly else lo); dn = lo + .04 + (t - cut) / (1 - cut) * (1 - lo - .04); q = np.where(lower, dn, up); k = st(.21, .29, sv); return 4 + (t + (q - t) * k) * 119.5
        ia = np.sort(np.r_[a, cut * np.pi]) if half > 2 else a; low = ia > cut * np.pi - 1e-6; jc = int(np.nonzero(np.isclose(ia, cut * np.pi))[0][0]) if half > 2 else -1
        for z in zs:
            q = s.ring(z); p = s.surf(np.full(len(ia), z), ia) * (fat if half < 5 else 1, 1, 1); p[:, 1] = q[0] + (p[:, 1] - q[0]) * (fat if half < 5 else 1); ang = np.arctan2(p[:, 0], p[:, 1] - q[0]); sv = np.full(len(ia), q[4]); u = np.clip(q[4] / s.sp['end'], 0, .998) * 256; V.append(p); U.append(np.c_[np.full(len(ia), u), tex(ang, sv, low), tex(ang, sv, np.zeros(len(ia), bool))])
        n, k = len(zs), len(ia); V, U = np.concatenate(V), np.concatenate(U); F, FU = [], []
        for i in range(n - 1):
            for j in range(k - 1):
                a0, a1, b0, b1 = i * k + j, i * k + j + 1, (i + 1) * k + j, (i + 1) * k + j + 1; up = j + 1 <= jc if jc >= 0 else False
                for t in ((a0, b1, a1), (a0, b0, b1)): F.append(t); FU.append([U[q, 2 if (up and q % k == jc) else 1] for q in t])
        F = np.array(F); cu = np.stack([U[F, 0], np.array(FU)], -1); w = s.skin(V[:, 2]); vv = np.vstack([V, V * MX]); ff = np.vstack([F, F[:, ::-1] + len(V)]); key = np.unique(np.round(vv * 200).astype(np.int64), axis=0, return_index=True, return_inverse=True); keep, inv = key[1], key[2].ravel(); vv = vv[keep]; ff = inv[ff]; ww = np.vstack([w, w])[keep]
        nn = geo.vertex_normals(vv, ff); c = vv.copy(); c[:, 1] -= s.ring(vv[:, 2])[..., 0]; c[:, 2] = 0
        if (nn * c).sum() < 0: ff = ff[:, ::-1]; nn = -nn; cu2 = np.vstack([cu, cu[:, ::-1]])[:, ::-1]
        else: cu2 = np.vstack([cu, cu[:, ::-1]])
        ao = np.clip(.66 + .40 * (nn[:, 1] * .5 + .5), .5, 1); m.add(vv, ff, nn, cu2, s.tile, ww, GLOSS if s.sp.get('gloss') else FEATHER, ao=ao, corner_uv=True)
    def bill(s, m, sides, rings):
        b = s.sp['bill']; tz, ty = b['tip']; bz = b['base']; e = s.ring(bz); yb = e[0]; rx, ry = b['r']; c = np.array(b['col']); V, N, T, F = [], [], [], []; shut = (e[1:4].max() + .3 * s.k) / np.cos(np.pi / sides); full = b.get('full', 0)
        for t, r in rings:
            z = bz - 3 * s.k * (t == 0) + (tz - bz) * t; y = yb + (ty - yb) * t + b['hook'] * (.55 * t * (1 - t) * 1.6 - .45 * t ** 4)
            r += full * t * (1 - t) * 4
            for j in range(sides): a = j / sides * 2 * np.pi + (np.pi / 2 if sides == 3 else 0); V.append(((max(rx, shut) if t == 0 else rx * r) * np.cos(a), y + (max(ry, shut) if t == 0 else ry * r) * np.sin(a), z)); N.append((np.cos(a), np.sin(a), .12)); T.append(np.array(b.get('cere', c)) if t == 0 and (np.sin(a) > -.2 or b.get('around')) else c * (1 - .6 * st(.55, 1, t)))
        V.append((0, ty - b['hook'] * .55, tz)); N.append((0, .2, 1)); T.append(c * .4); n = len(rings)
        for i in range(n - 1):
            for j in range(sides): q = (j + 1) % sides; F += [(i * sides + j, i * sides + q, (i + 1) * sides + q), (i * sides + j, (i + 1) * sides + q, (i + 1) * sides + j)]
        F += [((n - 1) * sides + j, (n - 1) * sides + (j + 1) % sides, n * sides) for j in range(sides)]; m.add(V, F, unit(N), np.zeros((len(V), 2)), s.white, B['head'], HARD, tint=T, ao=.95)
    def eyes(s, m, seg):
        e = s.sp['eye']; c = np.array(e['p'], float); r = e['r']; o = unit(np.array([c[0], (c[1] - s.ring(c[2])[0]) * .5, 1.5])); u = unit(np.cross(o, (0, 1, 0))); v = np.cross(u, o); prof = [(0, .52), (.45, .47), (.50, .46), (1, .05)] if e.get('iris') else [(0, .52), (1, .05)]; col = np.array(e['col']); V, N, T = [c + o * r * prof[0][1]], [o], [(.006, .005, .005)]
        for i, (q, h) in enumerate(prof[1:]):
            for k in range(seg): a = k / seg * 2 * np.pi; d = u * np.cos(a) + v * np.sin(a); V.append(c + d * r * q + o * r * h); N.append(unit(d * q * .62 + o)); T.append((.006, .005, .005) if i == 0 and e.get('iris') else col * (.5 if i == len(prof) - 2 else 1) if e.get('iris') else (.016, .009, .006))
        F = [(0, 1 + k, 1 + (k + 1) % seg) for k in range(seg)]
        for i in range(len(prof) - 2):
            for k in range(seg): a, b = 1 + i * seg + k, 1 + i * seg + (k + 1) % seg; F += [(a, a + seg, b + seg), (a, b + seg, b)]
        two(m, V, F, N, np.zeros((len(V), 2)), s.white, B['head'], EYE, B['head'], tint=T)
    def crest(s, m, full):
        c = s.sp.get('crest')
        if not c: return
        z0, z1 = c['z0'], c['z1']; tz, ty = c['tip']; top = lambda z: s.surf(z, 0)[1]; y0, y1 = top(z0), top(z1); lo, hi = c['s']; tu = lambda t: (lo + (hi - lo) * t) / s.sp['end'] * 256; ridge = lambda u: (z0 + (tz - z0) * u, y0 + (ty - y0) * (1.2 * u - .2 * u * u)); head = np.eye(NB)[B['head']]
        # it stands on the skull but its foot lies on the skin of the neck, or the nape would gape when the head is held level on a steep neck
        if full:  # a wedge that grows out of the forehead: rounded flanks, a narrow ridge, hollow behind the tip
            V, U, W, k_ = [], [], [], 5; rows = [(0, *ridge(0), .5), (.22, *ridge(.36), .92), (.48, *ridge(.70), 1.0), (.74, tz, ty, .92), (.92, tz + (z1 - tz) * .62 + 1.5 * s.k, y1 + (ty - y1) * .40, .60)]
            for t, zr, yr, wd in rows:
                zb = z0 + (z1 - z0) * t
                for j in range(k_): a = j / (k_ - 1) * 2 - 1; e = s.surf(zb, abs(a) * c['w'] / 13 * wd, -.4); f = 1 - abs(a); h = f ** 1.25; V.append((np.sign(a) * e[0] * (1 - .62 * f) if a else 0, e[1] + (max(yr, top(zb) - .4) - e[1]) * h, zb + (zr - zb) * h)); U.append((tu(t * .8 + .2 * h), 4 + 30 * abs(a))); W.append(s.skin(np.array([zb]))[0] * (1 - h) + head * h)
            V.append((0, y1 - 1, z1 - 2 * s.k)); U.append((tu(1), 4)); W.append(s.skin(np.array([z1]))[0]); F = [q for i in range(len(rows) - 1) for j in range(k_ - 1) for q in ((i * k_ + j, i * k_ + j + 1, (i + 1) * k_ + j + 1), (i * k_ + j, (i + 1) * k_ + j + 1, (i + 1) * k_ + j))]; b = (len(rows) - 1) * k_; F += [(b + j, b + j + 1, b + k_) for j in range(k_ - 1)]
            V, F = np.array(V, float), np.array(F); n = geo.vertex_normals(V, F)
            if n[2 * k_ + 2, 1] < 0: F = F[:, ::-1]; n = -n
            m.add(V, F, n, U, s.tile, np.array(W), FEATHER, ao=.95); return
        mid = (z0 + z1) / 2; q = s.surf(mid, .62); V = [(0, y0 - 1, z0), (q[0], q[1] - .5, mid), (-q[0], q[1] - .5, mid), (0, y1 - 1, z1), (0, ridge(.5)[1], ridge(.5)[0]), (0, ty, tz)]; W = np.array([head, *s.skin(np.array([mid, mid, z1])), head, head])
        F = [(0, 1, 4), (0, 4, 2), (1, 5, 4), (4, 5, 2), (1, 3, 5), (3, 2, 5)]; N = unit(np.array([(0, .5, .8), (1, .4, .1), (-1, .4, .1), (0, .5, -.8), (0, .9, .5), (0, .8, -.3)])); m.add(np.array(V, float), F, N, [(tu(t), v) for t, v in ((0, 4), (.5, 24), (.5, 24), (1, 4), (.5, 5), (.9, 5))], s.tile, W, FEATHER, ao=.95)
    def tail(s, m, ns, nw, shade=1.0):
        """Fan with its real width; the skeleton narrows it when the bird rests."""
        t = s.tl; px = t.get('px', 90); L = t['mm'] * 1.03; fan = np.radians(t['fan']); V, U = [], []
        for i in range(ns + 1):
            f = i / ns; d = f * L; h = 7 * s.k + d * np.sin(fan) * .97 + 1.5 * s.k * f
            for j in range(nw + 1): a = j / nw * 2 - 1; V.append((a * h, t['y'] - abs(a) ** 1.5 * h * .16 + 1.2 * s.k, t['z'] + 6 * s.k - d * (1 - .05 * a * a))); U.append((160 + 2 + f * (px + 3), 128 + 32 - a * min(31.5, (h / L) * px + 1.5)))
        F = [q for i in range(ns) for j in range(nw) for q in ((i * (nw + 1) + j, i * (nw + 1) + j + 1, (i + 1) * (nw + 1) + j + 1), (i * (nw + 1) + j, (i + 1) * (nw + 1) + j + 1, (i + 1) * (nw + 1) + j))]; s.sheet(m, V, F, U, B['tail'], ao=np.repeat(np.interp(np.arange(ns + 1) / ns, [0, .35, 1], [.92 * shade, .92 * (shade + 1) / 2, .92]), nw + 1))
    def sheet(s, m, V, F, U, w, ao=1.0, up=(0, 1, 0)):
        """Double-sided feathers: the winding tells the shader which side of the painted tile to show, so the upper side must be the front."""
        V, F = np.array(V, float), np.array(F); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); F = np.where((fn @ np.array(up) < 0)[:, None], F[:, ::-1], F); m.add(V, F, geo.vertex_normals(V, F), U, s.tile, w, WING, ao=ao)
    def spread(s, m, xs, rows):
        """Open wings, flat and straight out to the sides."""
        w = s.wing; semi = w['semi']; mm = w['chord'] / 64; V, U, W = [], [], []
        for x in xs:
            for r in rows: y = r * 63; V.append((s.shoulder[0] + (x - .02 * (x == 0)) * semi - (8 * s.k if x == 0 else 0), s.shoulder[1] + np.sin(min(1, r / .3) * np.pi / 2) * (1 - .7 * max(0, r - .3)) * w['chord'] * .07 * (1 - .6 * x), s.shoulder[2] + (9 - y) * mm)); U.append((2 + x * 156, 128 + y + .5)); q = np.zeros(NB); e = st(ELBOW - .10, ELBOW + .10, x); h = st(WRIST - .09, WRIST + .09, x); q[B['wingL1']] = 1 - e; q[B['wingL2']] = e * (1 - h); q[B['wingL3']] = e * h; W.append(q)
        k = len(rows); F = [q for i in range(len(xs) - 1) for j in range(k - 1) for q in ((i * k + j, i * k + j + 1, (i + 1) * k + j + 1), (i * k + j, (i + 1) * k + j + 1, (i + 1) * k + j))]; V, W = np.array(V), np.array(W); R = W.copy(); R[:, [10, 11, 12, 13, 14, 15]] = W[:, [13, 14, 15, 10, 11, 12]]; ao = np.repeat(np.interp(xs, [0, .12, 1], [.72, .95, 1]), k); s.sheet(m, V, F, U, W, ao); s.sheet(m, V * MX, F, U, R, ao)
    def closed(s, m, n, across):
        """Closed wing: a shell that lies on the flank and runs out in a blade over the root of the tail."""
        zf = s.shoulder[2] + 7 * s.k; zb = s.tl['z'] - s.sp['tip'] * s.tl['mm']; t = np.linspace(0, 1, n + 1) ** .92; z = zf + (zb - zf) * t; top = np.interp(t, [0, .12, .4, .75, 1], [70, 34, 14, 10, 16]); low = np.interp(t, [0, .08, .3, .62, .86, 1], [86, 104, 112, 92, 62, 40]); lo, hi = s.sp['band']; s0 = s.ring(zf)[4]; V, U = [], []; wm = 9.5 * s.k * np.interp(t, [0, .7, 1], [1, 1, .62])
        for i in range(n + 1):
            for j in range(across + 1):
                b = j / across; a = np.radians(top[i] + (low[i] - top[i]) * b); off = s.k * (np.interp(b, [0, .5, 1], [.4, 3.2, 1.6]) * np.interp(t[i], [0, .1, .8, 1], [.2, 1, 1, .5])); p = s.surf(z[i], a, off, wm[i]); under = s.ring(np.maximum(z[i], s.z0))[0]; p[1] += max(0, t[i] - .62) * 3.5 * s.k; V.append(p); uu = s0 + (s.sp['end'] * .992 - s0) * t[i]; U.append((uu / s.sp['end'] * 256, (lo + (hi - lo) * b * np.interp(t[i], [0, .75, 1], [1, 1, .75])) * 119.5 + 4))
        s.blade = np.array(V[-across - 1:]); k = across + 1; F = np.array([q for i in range(n) for j in range(across) for q in ((i * k + j, i * k + j + 1, (i + 1) * k + j + 1), (i * k + j, (i + 1) * k + j + 1, (i + 1) * k + j))]); V = np.array(V); nn = geo.vertex_normals(V, F); c = V.copy(); c[:, 1] -= s.ring(V[:, 2])[..., 0]; c[:, 2] = 0
        if (nn * c).sum() < 0: F = F[:, ::-1]; nn = -nn
        nn[across::k] = unit(nn[across::k] + (0, -.45, 0)); two(m, V, F, nn, U, s.tile, B['wingL1'], GLOSS if s.sp.get('gloss') else FEATHER, B['wingR1'], ao=np.tile(np.interp(np.arange(k) / across, [0, .4, 1], [.95, 1, .84]), n + 1))
    def tube(s, m, pts, rad, sides, bones, right, mat, uv, tile, tint=(1, 1, 1), ao=.85, cap=True):
        """Tube along points; bones per ring."""
        pts = np.array(pts, float); n = len(pts); V, N, W, F, U = [], [], [], [], []
        for i in range(n):
            d = unit(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]); a = unit(np.cross(d, (0, .3, 1.0) if abs(d[2]) < .8 else (0, 1.0, 0))); b = np.cross(d, a)
            for j in range(sides): q = j / sides * 2 * np.pi; e = a * np.cos(q) + b * np.sin(q); V.append(pts[i] + e * rad[i]); N.append(e); w = np.zeros(NB); w[bones[i]] = 1; W.append(w); U.append(uv[i])
        for i in range(n - 1):
            for j in range(sides): q = (j + 1) % sides; F += [(i * sides + j, i * sides + q, (i + 1) * sides + q), (i * sides + j, (i + 1) * sides + q, (i + 1) * sides + j)]
        W = np.array(W); R = np.zeros_like(W)
        for l in range(NB): R[:, right.get(l, l)] += W[:, l]
        m.add(V, F, N, U, tile, W, mat, tint, ao); m.add(np.array(V) * MX, np.array(F)[:, ::-1], np.array(N) * MX, U, tile, R, mat, tint, ao)
    def legs(s, m, lod):
        g = s.leg; R = {4: 7, 5: 8, 6: 9, 0: 0}; k, a, f = s.knee, s.ankle, s.foot; r = g['r']; belly = (.42 / s.sp['end'] * 256, 100); T = np.array(g['tint']) * .9; col = np.array(g['col']); n = (6, 4, 3)[lod]
        p = [k + (0, 5 * s.k, 2 * s.k), k + (a - k) * .38, k + (a - k) * .80, a]; s.tube(m, p if lod == 0 else [p[0], p[2], p[3]], np.array([g['thigh'], g['thigh'] * .78, g['thigh'] * .36, r * 1.25] if lod == 0 else [g['thigh'], g['thigh'] * .48, r * 1.3]), n, [4] * 4, R, GLOSS if s.sp.get('gloss') else FEATHER, [belly] * 4, s.tile, tint=T, ao=.72)
        w = np.zeros((4, NB)); fat = (1, 1.15, 1.5)[lod]; s.tube(m, [a, a + (f - a) * .5, f + (0, r, 0)] if lod == 0 else [a, f + (0, r, 0)], np.array([1.35, .92, 1.1] if lod == 0 else [1.2, 1.0]) * r * fat, (5, 3, 3)[lod], [5, 5, 5], R, HARD, [(0, 0)] * 3, s.white, tint=col, ao=.85)
        L = g['toe']; lay = [(0, 1.0), (27, .78), (-25, .80), (180, .62)] if lod < 2 else [(0, .9), (180, .5)]; V, N, F = [], [], []
        for ang, q in lay:
            d = np.array([np.sin(np.radians(ang)), 0, np.cos(np.radians(ang))]); sd = np.array([d[2], 0, -d[0]]); b = len(V); l = L * q
            if lod == 0:
                for t, h, wd in ((0, 1.9, 1.0), (.55, 1.7, .85)): c = f + d * l * t; V += [c + sd * r * wd, c + (0, r * h, 0), c - sd * r * wd]; N += [sd + (0, .3, 0), (0, 1, 0), -sd + (0, .3, 0)]
                V += [f + d * l * .84 + (0, r * .9, 0), f + d * l - (0, 0, 0)]; N += [(0, 1, 0), d + (0, .4, 0)]
                for x in (0, 1): F += [(b + x, b + x + 1, b + x + 4), (b + x, b + x + 4, b + x + 3)]
                F += [(b + 3, b + 4, b + 6), (b + 4, b + 5, b + 6), (b + 3, b + 6, b + 7), (b + 5, b + 7, b + 6)]
            else: V += [f + sd * r * 1.3 + (0, r * .8, 0), f - sd * r * 1.3 + (0, r * .8, 0), f + d * l + (0, .3, 0)]; N += [(0, 1, 0)] * 3; F += [(b, b + 1, b + 2)]
        two(m, V, F, unit(np.array(N, float)), np.zeros((len(V), 2)), s.white, B['toesL'], HARD, B['toesR'], tint=col * 1.05, ao=.8)
    def worm(s, m):
        """Earthworm in the bill: the bone `prop` stretches it."""
        o = s.j[16] + (0, -1, -2); p = [o + (0, -y, .8 * np.sin(y * .5)) for y in (0, 9, 18, 27, 36)]; V, N, F, W = [], [], [], []
        for i, q in enumerate(p):
            for j in range(4): a = j * np.pi / 2; e = np.array([np.cos(a), 0, np.sin(a)]); V.append(q + e * (1.5 if 0 < i < 4 else .9)); N.append(e)
        for i in range(4):
            for j in range(4): q = (j + 1) % 4; F += [(i * 4 + j, i * 4 + q, i * 4 + 4 + q), (i * 4 + j, i * 4 + 4 + q, i * 4 + 4 + j)]
        m.add(V, F, N, np.zeros((len(V), 2)), s.white, B['prop'], HARD, tint=(.42, .17, .13))
    def rest(s, lod):
        m = Model(NB); r = s.r[:, 0]; n = len(r); mid = [z for z in (r[:-1] + r[1:]) / 2 if z < s.hz + 6 * s.k]; zs = [np.unique(np.r_[r, mid]), np.delete(r, [1, 4, n - 2]), r[[0, 2, 4, 7, 9, n - 1]]][lod]; s.body(m, zs, (8, 3, 2)[lod], False); s.bill(m, (6, 4, 3)[lod], (((0, 1), (.35, .80), (.75, .40)), ((0, 1), (.6, .55)), ((0, 1),))[lod]); s.crest(m, lod == 0)
        if lod < 2: s.eyes(m, (10, 5)[lod])
        s.tail(m, (3, 2, 1)[lod], (4, 2, 1)[lod], .55); s.closed(m, (11, 4, 2)[lod], (5, 2, 1)[lod]); s.legs(m, lod)
        if lod == 0 and s.name == 'robin': s.worm(m)
        return m
    def air(s, lod):
        m = Model(NB); r = s.r[:, 0]; n = len(r); zs = [r, r[[0, 2, 5, 7, 9, n - 1]], r[[0, 4, 8, n - 1]]][lod]; s.body(m, zs, (7, 3, 2)[lod], True); s.bill(m, (5, 3, 3)[lod], (((0, 1), (.6, .55)), ((0, 1),), ((0, 1),))[lod]); s.crest(m, lod == 0)
        if lod == 0: s.eyes(m, 5)
        s.tail(m, (3, 2, 1)[lod], (4, 2, 2)[lod]); s.spread(m, ([0, .10, .24, .36, .47, .60, .78, 1], [0, .24, .47, .72, 1], [0, .47, 1])[lod], ([0, .32, 1], [0, .32, 1], [0, 1])[lod])
        if lod < 2: s.legs(m, 1 + lod)
        return m
    def meta(s):
        """`lay`: how far the resting tail is raised so that it touches the wing tips that lie on it."""
        e = s.blade; lay = np.arctan2(e[:, 1].mean() - 1.5 * s.k - s.tl['y'], s.tl['z'] - e[:, 2].mean()); print(s.name, 'lay', np.degrees(lay).round(1), e.round(1).tolist())
        return dict(lay=round(float(np.clip(lay, 0, .2)), 3), bones=BONES, parents=PARENT, joints=[[round(float(x) * .001, 5) for x in p] for p in s.j], stand=s.sp['stand'], semi=round(s.wing['semi'] * .001, 4), toe=round(s.leg['toe'] * .001, 4), tail=round((s.tl['mm'] * 1.03 - 6 * s.k) * .001, 4), folded=round(s.tl['folded'] / (s.tl['mm'] * np.sin(np.radians(s.tl['fan'])) + 8 * s.k), 3), belly=round(float(s.ring(-10 * s.k)[3]) * .001, 4))

def build(atlas, pack, names=None, x0=1536, y0=0):
    """Paints the tiles into the atlas and adds all models to the pack."""
    names = names or list(SPECIES); w = np.ones((8, 8, 3), np.float32); atlas.put('white', x0 - 12, 1000, w)
    for i, n in enumerate(names):
        rgb, a, nn = P.block(n); coat = SPECIES[n].get('coat'); t = atlas.put('bird_' + n, x0 + 256 * (i % 2), y0 + 256 * (i // 2), rgb, a, None if coat else nn)
        if coat: continue    # only another plumage: the game shifts the colours of the model before it, the relief is the same
        b = Bird(n, t, atlas.tiles['white']); rest = [b.rest(l) for l in range(3)]; soars = SPECIES[n].get('soars')    # is never seen at rest
        if not soars: pack.model(n, rest, **b.meta())
        pack.model(n + '_fly', [b.air(l) for l in range(3)], **b.meta())
        if soars: pack.same(n, n + '_fly')
