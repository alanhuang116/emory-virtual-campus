"""Mouldings and free solids: Profile, sweep, pipe, extrude, revolve, loft, boolean. All are methods of Part.

A Profile is the outline of a moulding: a = how far it stands out of the wall, b = height. It starts at the wall at the bottom and
ends at the wall at the top, so the stone is on the left of the direction of travel."""
from __future__ import annotations
import numpy as np
from .mesh import ALL, FINE, MID, COARSE, FAR, Part, box_mesh, earcut2, mat_id, prism_mesh, unit

TOL = (0.0, 0.03, 0.15)       # how far a simplified outline may stray, per level of detail
MIN_OUT = (0.0, 0.025, 0.20)  # mouldings flatter than this are left out of that level


def method(cls):
    """Attach a function to a class; lets the kit spread the methods of Part over several files."""
    def deco(f): setattr(cls, f.__name__, f); return f
    return deco


def simplify(P, tol, closed=False):
    """Douglas-Peucker; returns the indices to keep."""
    P = np.asarray(P, float); n = len(P)
    if tol <= 0 or n < 3: return np.arange(n)
    if closed:
        far = int(np.argmax(np.linalg.norm(P - P[0], axis=1))); a = simplify(P[:far + 1], tol); b = simplify(np.vstack([P[far:], P[:1]]), tol)
        return np.unique(np.r_[a, (b + far)[:-1]])
    keep = np.zeros(n, bool); keep[[0, -1]] = True; st = [(0, n - 1)]
    while st:
        a, b = st.pop()
        if b - a < 2: continue
        d = P[b] - P[a]; L = np.linalg.norm(d); q = P[a + 1:b] - P[a]
        dist = np.linalg.norm(q, axis=1) if L < 1e-9 else np.linalg.norm(q - np.outer(np.clip(q @ d / L**2, 0, 1), d), axis=1); k = int(np.argmax(dist))
        if dist[k] > tol: keep[a + 1 + k] = True; st += [(a, a + 1 + k), (a + 1 + k, b)]
    return np.flatnonzero(keep)


def soften(ab, sm, r):
    """Worked stone has no knife edges: every sharp outer corner of a profile becomes two points about r away from it, shaded round."""
    d = np.diff(ab, axis=0); L = np.linalg.norm(d, axis=1); A, S = [ab[0]], [sm[0]]
    for i in range(1, len(ab) - 1):
        k = min(r, .4 * L[i - 1], .4 * L[i])
        if sm[i] or k < .0035: A.append(ab[i]); S.append(sm[i]); continue
        u, v = d[i - 1] / L[i - 1], d[i] / L[i]
        if u[0] * v[1] - u[1] * v[0] < (.4 if u @ v > 0 else 1e-3): A.append(ab[i]); S.append(sm[i])  # inner corners stay sharp
        else: A += [ab[i] - u * k, ab[i] + v * k]; S += [True, True]
    return np.array(A + [ab[-1]]), np.array(S + [sm[-1]])


def profile_normals(ab, sm):
    """Pieces of a profile between its sharp corners, as (first, last, normals (a, b) of their points)."""
    d = np.diff(ab, axis=0); f = np.c_[d[:, 1], -d[:, 0]]; cut = [0] + [i for i in range(1, len(ab) - 1) if not sm[i]] + [len(ab) - 1]; out = []
    for a, b in zip(cut[:-1], cut[1:]): N = np.zeros((b - a + 1, 2)); N[:-1] += f[a:b]; N[1:] += f[a:b]; out.append((a, b, unit(N)))
    return out


class Profile:
    """Build a moulding step by step: `Profile().by(.05).torus(.08).by(0, .02).cyma(.1, .12).back()`."""

    def __init__(self, a=0.0, b=0.0): self.p = [(float(a), float(b))]; self.s = [False]

    # -- lines
    def to(self, a, b=None): self.p.append((float(a), self.p[-1][1] if b is None else float(b))); self.s.append(False); return self
    def by(self, da=0.0, db=0.0): a, b = self.p[-1]; return self.to(a + da, b + db)
    def back(self, a=0.0): """Straight back to the wall at the current height."""; return self.to(a, self.p[-1][1]) if abs(self.p[-1][0] - a) > 1e-9 else self
    # -- curves
    def curve(self, da, db, convex=True, n=5, join=False):
        """A quarter of an ellipse. join: runs on smoothly from the curve before it."""
        a, b = self.p[-1]; t = np.linspace(0, np.pi / 2, n + 1)[1:]; horiz = (da * db > 0) == convex
        A = a + da * (np.sin(t) if horiz else 1 - np.cos(t)); B = b + db * (1 - np.cos(t) if horiz else np.sin(t))
        if join: self.s[-1] = True
        self.p += list(zip(A.tolist(), B.tolist())); self.s += [True] * (n - 1) + [False]; return self
    def ovolo(self, da, db, n=5): """Convex quarter round."""; return self.curve(da, db, True, n)
    def cavetto(self, da, db, n=5): """Concave quarter round."""; return self.curve(da, db, False, n)
    def cyma(self, da, db, reversa=False, n=4):
        """S-curve. Recta (crown of a cornice): convex below, concave above. Reversa: the other way round."""
        return self.curve(da / 2, db / 2, not reversa, n).curve(da / 2, db / 2, reversa, n, join=True)
    def torus(self, h, out=None, n=4): """Half round of height h."""; o = h / 2 if out is None else out; return self.curve(o, h / 2, True, n).curve(-o, h / 2, True, n, join=True)
    def scotia(self, da, h, n=4): """Hollow between two rolls; ends da further out (usually negative, going up)."""; d = abs(da) / 2 + h * .25; return self.curve(-d, h / 2, False, n).curve(d + da, h / 2, False, n, join=True)

    # -- whole profiles
    @property
    def ab(self): return np.array(self.p)
    @property
    def height(self): b = self.ab[:, 1]; return float(b.max() - b.min())
    @property
    def depth(self): a = self.ab[:, 0]; return float(a.max() - min(a.min(), 0))
    def scaled(self, out=1.0, up=1.0): q = Profile(); q.p = [(a * out, b * up) for a, b in self.p]; q.s = list(self.s); return q
    def moved(self, da=0.0, db=0.0): q = Profile(); q.p = [(a + da, b + db) for a, b in self.p]; q.s = list(self.s); return q
    def flipped(self): """Upside down (a base becomes a cap)."""; h = max(b for _, b in self.p) + min(b for _, b in self.p); q = Profile(); q.p = [(a, h - b) for a, b in self.p][::-1]; q.s = self.s[::-1]; return q
    def then(self, other): """Stack another profile on top of this one."""; a, b = self.p[-1]; q = Profile(); oa, ob = other.p[0]; q.p = self.p + [(x, y - ob + b) for x, y in other.p[(1 if abs(oa - a) < 1e-9 else 0):]]; q.s = self.s + other.s[(1 if abs(oa - a) < 1e-9 else 0):]; return q
    def simplified(self, tol): k = simplify(self.ab, tol); q = Profile(); q.p = [self.p[i] for i in k]; q.s = [self.s[i] for i in k]; return q


def box_profile(out, h): """Plain square band."""; return Profile().by(out).by(0, h).back()


class P:
    """Ready-made classical profiles, sized by height h and projection out (metres)."""
    band = staticmethod(box_profile)
    @staticmethod
    def belt(h=.18, out=.07): """Belt course: fillet, face, small cove and a sloping top."""; return Profile().by(out * .55).by(0, h * .22).by(out * .15).by(0, h * .4).cavetto(out * .3, h * .16, 3).by(0, h * .12).to(0, h)
    @staticmethod
    def watertable(h=.25, out=.12): """Top of a base course: a roll with a long sloping back."""; return Profile().by(out * .5).torus(h * .45, out * .5).by(0, h * .08).to(0, h)
    @staticmethod
    def sill(h=.12, out=.08): """Window sill with a drip and a sloping top."""; return Profile().by(out).by(0, h * .8).to(0, h)
    @staticmethod
    def cornice(h=.6, out=.55): """Classical cornice: bed mould, corona, crown."""; return Profile().by(out * .06).by(0, h * .1).cyma(out * .2, h * .16, True).by(0, h * .04).by(out * .42).by(0, h * .26).by(out * .03).by(0, h * .04).cyma(out * .26, h * .27).by(0, h * .06).to(0, h)
    @staticmethod
    def architrave(w=.16, out=.06): """Moulded surround of an opening, drawn from its outer edge (a) to the opening. Use with surround()."""; return Profile(w, 0).to(w, out).to(w * .82, out).to(w * .72, out * .62).to(w * .4, out * .62).to(w * .36, out * .42).to(0, out * .42).to(0, 0)
    @staticmethod
    def flat(w=.12, out=.03): """Plain flat surround."""; return Profile(w, 0).to(w, out).to(0, out).to(0, 0)
    @staticmethod
    def attic_base(h=.3, out=.1): """Column or pilaster base: plinth, torus, scotia, torus."""; return Profile().by(out).by(0, h * .34).torus(h * .24, out * .02 + h * .06).by(-out * .25).scotia(-out * .3, h * .2, 3).torus(h * .14, h * .05).back()
    @staticmethod
    def cap(h=.25, out=.1): """Tuscan pilaster cap: necking, ovolo, abacus."""; return Profile().by(out * .25).by(0, h * .1).by(-out * .2).by(0, h * .3).ovolo(out * .55, h * .25, 4).by(out * .4 - out * .0).by(0, h * .35).back()
    @staticmethod
    def coping(w_out=.06, h=.12): """Outer edge of a parapet coping with a drip."""; return Profile().by(w_out).by(0, h * .85).to(0, h)
    @staticmethod
    def gutter(h=.13, out=.13): """Ogee eave gutter."""; return Profile().by(out * .3).cyma(out * .55, h * .75, True, 3).by(out * .15).by(0, h * .25).by(-out * .2).by(0, -h * .12).to(0, h * .88)


def _auto_side(ab):
    """Stone must be on the left of the direction of travel; returns the profile that way round."""
    a, b = ab[:, 0], ab[:, 1]; return (np.roll(b, -1) * a - np.roll(a, -1) * b).sum() >= -1e-12


@method(Part)
def sweep(self, path, profile, mat, *, z=0.0, closed=False, up=(0, 0, 1), caps=True, cut=(None, None), curve=26.0, lod=ALL, tol=TOL, min_out=MIN_OUT, path_tol=(0, .02, .3), u0=0.0, tint=None, seed=None, bevel=None):
    """Run a profile along a path with mitred corners. Stone gets eased edges at LOD0 by itself (bevel=0: none, or a width in metres).
    path: points in plan (x, y) at height z, or (x, y, z). Going counter-clockwise round a building, the profile stands out to the outside.
    up: the direction of b (default vertical; for a surround in the wall plane use up=(0,-1,0), or just call surround()).
    cut: normals of the end faces (default square cuts). curve: joints that turn less than this many degrees are shaded round."""
    Q0 = np.asarray(path, float); Q0 = np.c_[Q0, np.full(len(Q0), z)] if Q0.shape[1] == 2 else Q0 + [0, 0, z]
    if closed and np.linalg.norm(Q0[0] - Q0[-1]) < 1e-9: Q0 = Q0[:-1]
    keep = np.r_[True, np.linalg.norm(np.diff(Q0, axis=0), axis=1) > 1e-6]; Q0 = Q0[keep]; W = np.asarray(up, float)
    for l in lod:
        if l not in self._levels: continue
        if l and profile.depth < min_out[l]: continue
        pr = profile.simplified(tol[l])
        if l:          # a board thinner than the tolerance would fall into the plane of its wall and flicker there: its face stays where it is
            q = profile.ab; k = [float(q[:, i].max() - pr.ab[0, i]) if np.ptp(pr.ab[:, i]) < 1e-6 and np.ptp(q[:, i]) > 1e-3 else 0.0 for i in (0, 1)]
            if any(k): pr = pr.moved(*k)
        ab, sm = pr.ab, np.array(pr.s)
        if not _auto_side(ab): ab, sm = ab[::-1], sm[::-1]
        r = 0.0 if l else (self.edge(mat, *Q0[0]) if bevel is None else bevel)
        if r: ab, sm = soften(ab, sm, r)
        Q = Q0[simplify(Q0, path_tol[l], closed)] if path_tol[l] else Q0; n = len(Q); m = n if closed else n - 1
        if m < 1 or len(ab) < 2: continue
        A = Q[:m]; B = Q[(np.arange(m) + 1) % n]; D = B - A; Lk = np.linalg.norm(D, axis=1); D = D / Lk[:, None]; S = unit(np.cross(D, W)); H = np.cross(S, D)
        prev = np.roll(D, 1, 0); M = unit(prev + D); turn = np.degrees(np.arccos(np.clip((prev * D).sum(1), -1, 1)))
        bad = np.linalg.norm(prev + D, axis=1) < .2; M[bad] = D[bad]
        M0 = M.copy(); M1 = np.roll(M, -1, 0)
        if not closed: M0[0] = D[0] if cut[0] is None else unit(cut[0]); M1[-1] = D[-1] if cut[1] is None else unit(cut[1])
        O = ab[None, :, :1] * S[:, None] + ab[None, :, 1:] * H[:, None]  # m x np x 3
        def end(at, mm): k = (O @ mm[:, :, None])[..., 0] / (D * mm).sum(1)[:, None]; return at[:, None] + O - k[..., None] * D[:, None]
        P0, P1 = end(A, M0), end(B, M1); U = np.r_[0, np.cumsum(Lk)] + u0; v = ab[0, 1] + np.r_[0, np.cumsum(np.linalg.norm(np.diff(ab, axis=0), axis=1))]; sharp = np.flatnonzero(~sm).tolist()
        round_ = turn < curve; round_[0] = round_[0] and closed
        if r and W[2] > .99 and m > 1:  # outer corners of the plan are eased as well
            pi = np.arange(m) - 1; soft = ((prev * S).sum(1) > .35) & ~round_ & (Lk > 8 * r) & (Lk[pi] > 8 * r); soft[0] &= closed; c = np.flatnonzero(soft)
            if len(c):
                P0[c] += D[c][:, None] * r; P1[pi[c]] -= D[pi[c]][:, None] * r; j = len(c)
                for a, b, nn in profile_normals(ab, sm):
                    w = b - a + 1; f = lambda i: nn[None, :, :1] * S[i][:, None] + nn[None, :, 1:] * H[i][:, None]; V = np.concatenate([P1[pi[c], a:b + 1], P0[c, a:b + 1]]).reshape(-1, 3); N = np.concatenate([f(pi[c]), f(c)]).reshape(-1, 3); e = (np.arange(w - 1)[None] + np.arange(j)[:, None] * w).ravel(); o = j * w
                    uv = np.c_[np.concatenate([np.repeat(U[c] - r * .7, w), np.repeat(U[c] + r * .7, w)]), np.tile(v[a:b + 1], 2 * j)]; self.emit(V, np.r_[np.c_[e, e + o, e + o + 1], np.c_[e, e + o + 1, e + 1]], N, uv, mat, tint, seed, (l,))
        starts = [i for i in range(m) if not round_[i]] or [0]
        for si, s in enumerate(starts):
            e = starts[(si + 1) % len(starts)]; e = e + m if e <= s else e
            if not closed and e > m: e = m
            idx = np.arange(s, e) % m
            if len(idx) == 1:
                i = idx[0]; G = np.stack([P0[i], P1[i]]); uu = np.stack([U[i] + (P0[i] - A[i]) @ D[i], U[i] + (P1[i] - A[i]) @ D[i]])
            else: G = np.concatenate([P0[idx], P1[idx[-1:]]]); a0 = U[s]; uu = np.repeat((a0 + np.r_[0, np.cumsum(Lk[idx])])[:, None], len(ab), 1)
            self.grid(G, mat, np.dstack([uu, np.broadcast_to(v, uu.shape)]), sharp_v=sharp, tint=tint, seed=seed, lod=(l,))
        if caps and not closed:
            for E in (P0[0], P1[-1][::-1]): self.poly(E, mat, tint=tint, seed=seed, lod=(l,))


def _across(path):
    """A direction that no stretch of a path runs along, for the profiles of pipes and bars: upright, or toward the front for a path with upright stretches."""
    Q = np.asarray(path, float); d = np.abs(unit(np.diff(Q, axis=0) if Q.shape[1] == 3 else np.c_[np.diff(Q, axis=0), np.zeros(len(Q) - 1)])); return (0, 0, 1) if d[:, 2].max() < .97 else ((0, -1, 0) if d[:, 1].max() < .97 else (1, 0, 0))


@method(Part)
def pipe(self, path, r, mat, *, n=(8, 4, 0), closed=False, caps=True, lod=MID, z=0.0, squash=1.0):
    """A round bar along a 3-D path (handrails, downpipes, posts). n: sides per level of detail, 0 = leave out. squash flattens it vertically."""
    for l in lod:
        k = n[l] if l < len(n) else 0
        if not k: continue
        t = np.linspace(-np.pi, np.pi, k + 1); pr = Profile(); pr.p = list(zip((np.cos(t) * r).tolist(), (np.sin(t) * r * squash).tolist())); pr.s = [True] * (k + 1)
        self.sweep(path, pr, mat, closed=closed, caps=caps, z=z, up=_across(path), lod=(l,), tol=(0, 0, 0), min_out=(0, 0, 0), path_tol=(0, 0, 0), curve=50)


@method(Part)
def bar(self, path, w, h, mat, *, closed=False, caps=True, lod=MID, z=0.0, under=False):
    """A square bar of width w and height h along a path, upright ones too; `under`: it hangs below the path instead of being centred on it."""
    b0, b1 = (-h, 0) if under else (-h / 2, h / 2); up = _across(path)
    self.sweep(path, Profile(-w / 2, b0).to(w / 2, b0).to(w / 2, b1).to(-w / 2, b1).to(-w / 2, b0), mat, closed=closed, caps=caps, z=z, up=up, lod=lod, tol=(0, 0, 0), min_out=(0, 0, 0), path_tol=(0, 0, 0))


@method(Part)
def surround(self, outline, profile, mat, *, closed=False, y=0.0, lod=MID, **kw):
    """Moulding round an opening in the wall plane. outline: (x, z) points, counter-clockwise seen from outside when closed, or from the
    right foot over the head to the left foot when open. Profile: a = away from the opening, b = out of the wall."""
    q = np.asarray(outline, float); self.sweep(np.c_[q[:, 0], np.full(len(q), y), q[:, 1]], profile, mat, closed=closed, up=(0, -1, 0), lod=lod, **kw)


@method(Part)
def extrude(self, ring, z0, z1, mat, *, holes=(), top=True, bottom=False, cap_mat=None, crease=30.0, tint=None, seed=None, lod=ALL, tol=(0, .02, .25), collide=False, bevel=None, skip=()):
    """Prism over a plan polygon (counter-clockwise; holes too). Stone gets eased edges at LOD0 by itself (bevel=0: none, or a width in metres).
    skip: numbers of hidden sides that are left out at LOD0."""
    ring = np.asarray(ring, float)
    if collide: self.collide(*prism_mesh(ring, z0, z1))
    r = (self.edge(mat, *ring[0], z0) if bevel is None else bevel) if 0 in lod and 0 in self._levels else 0.0
    r = min(r, (z1 - z0) * (.3 if top and bottom else .45))
    if r > .0035 and self._soft_prism(ring, holes, z0, z1, mat, mat if cap_mat is None else cap_mat, crease, r, top, bottom, tint, seed, skip): lod = tuple(l for l in lod if l)
    for l in lod:
        rs = [r[simplify(r, tol[l], True)] if len(r) > 4 else r for r in [ring] + [np.asarray(h, float) for h in holes]]
        if l not in self._levels or len(rs[0]) < 3: continue  # too small to be seen at this level
        for i, r in enumerate(rs):
            if len(r) < 3: continue
            r = r if (np.roll(r[:, 1], -1) * r[:, 0] - np.roll(r[:, 0], -1) * r[:, 1]).sum() > 0 else r[::-1]
            r = r if i == 0 else r[::-1]; self._ribbon(r, z0, z1, mat, crease, tint, seed, (l,))
        for on, zz, up in ((top, z1, True), (bottom, z0, False)):
            if not on: continue
            r0 = rs[0]; V = np.vstack([np.c_[r, np.full(len(r), zz)] for r in rs if len(r) > 2]); T = earcut2([r for r in rs if len(r) > 2])
            self.emit(V, T if up else T[:, ::-1], np.broadcast_to([0, 0, 1.0 if up else -1.0], V.shape), V[:, :2] * [1, 1 if up else -1], mat if cap_mat is None else cap_mat, tint, seed, (l,))


@method(Part)
def _soft_prism(self, ring, holes, z0, z1, mat, cap, crease, r, top, bottom, tint, seed, skip=()):
    """Prism with eased edges. Every face keeps its own normal, the narrow strips between them look round. Returns False if the shape is too small for it."""
    from shapely.geometry import Polygon
    if Polygon(ring).buffer(-2.2 * r).is_empty: return False
    if (np.roll(ring[:, 1], -1) * ring[:, 0] - np.roll(ring[:, 0], -1) * ring[:, 1]).sum() < 0: ring = ring[::-1]; skip = [len(ring) - 2 - k if k < len(ring) - 1 else k for k in skip]
    n = len(ring); e = np.roll(ring, -1, 0) - ring; L = np.linalg.norm(e, axis=1); d = e / L[:, None]; nv = np.c_[d[:, 1], -d[:, 0]]; p = np.arange(n) - 1; pd, pn = d[p], nv[p]; hid = np.isin(np.arange(n), list(skip)); hp = hid[p]
    turn = np.degrees(np.arctan2(pd[:, 0] * d[:, 1] - pd[:, 1] * d[:, 0], (pd * d).sum(1))); soft = (turn > crease) & (L > 3 * r) & (L[p] > 3 * r) & ~hid & ~hp; smooth = np.abs(turn) <= crease; mit = (nv + pn) / np.maximum(1 + (nv * pn).sum(1), .2)[:, None]
    mit = np.where((hid & hp)[:, None], 0, np.where(hid[:, None], pn, np.where(hp[:, None], nv, mit))); av = unit(nv + pn); s = soft[:, None] * r; q = np.roll(np.arange(n), -1)
    A = ring + d * s; C = ring[q] - d * s[q]; QA = np.where(soft[:, None], A - nv * r, ring - mit * r); QC = np.where(soft[q][:, None], C - nv * r, ring[q] - mit[q] * r); NA = np.where(smooth[:, None], av, nv); NC = np.where(smooth[q][:, None], av[q], nv); u = np.r_[0, np.cumsum(L)]
    P2 = np.stack([A, C], 1).reshape(-1, 2); Q2 = np.stack([QA, QC], 1).reshape(-1, 2); N2 = np.stack([NA, NC], 1).reshape(-1, 2); UU = np.stack([u[:-1] + s[:, 0], u[1:] - s[q][:, 0]], 1).ravel(); m = 2 * n; one = np.ones(m); up = np.broadcast_to([0, 0, 1.0], (m, 3)); side = np.c_[N2, 0 * one]
    rows = ([(Q2, z0, -up), (P2, z0 + r, side)] if bottom else [(P2, z0, side)]) + ([(P2, z1 - r, side), (Q2, z1, up)] if top else [(P2, z1, side)])
    i = np.arange(n); vis = i[~hid]; sc = i[soft]; a = np.r_[2 * vis, 2 * p[sc] + 1 if len(sc) else np.zeros(0, int)] % m; b = np.r_[2 * vis + 1, 2 * sc]; T = []
    for k in range(len(rows) - 1): o, w = k * m, (k + 1) * m; T += [np.c_[a + o, b + o, b + w], np.c_[a + o, b + w, a + w]]
    V = np.vstack([np.c_[g, np.full(m, z)] for g, z, _ in rows]); T = np.vstack(T); T = T[np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1) > 1e-10]
    self.emit(V, T, np.vstack([N for *_, N in rows]), np.vstack([np.c_[UU, np.full(m, z)] for _, z, _ in rows]), mat, tint, seed, FINE); cr = Q2[np.linalg.norm(Q2 - np.roll(Q2, 1, 0), axis=1) > 1e-6]; hs = [np.asarray(h, float) for h in holes]
    for h in hs: h2 = h if (np.roll(h[:, 1], -1) * h[:, 0] - np.roll(h[:, 0], -1) * h[:, 1]).sum() < 0 else h[::-1]; self._ribbon(h2, z0, z1, mat, crease, tint, seed, FINE)
    for on, zz, f in ((top, z1, 1), (bottom, z0, -1)):
        if on: W = np.vstack([cr] + hs); T = earcut2([cr] + hs); self.emit(np.c_[W, np.full(len(W), zz)], T[:, ::f], np.broadcast_to([0, 0, float(f)], (len(W), 3)), W * [1, f], cap, tint, seed, FINE)
    return True


@method(Part)
def plate(self, ring, d, mat, *, tint=None, lod=MID, bevel=None):
    """Plate of any outline standing d proud of the wall plane, with eased edges near the camera. ring: (x, z) points, counter-clockwise seen from the front."""
    r = np.asarray(ring, float); F = np.c_[r[:, 0], np.full(len(r), -d), r[:, 1]]
    if 0 in lod:
        with self.at(tilt=(90, 0), lod=FINE) as p: p.extrude(r, 0, d, mat, tint=tint, bevel=bevel)
    self.poly(F, mat, tint=tint, lod=tuple(l for l in lod if l))


@method(Part)
def _ribbon(self, r, z0, z1, mat, crease, tint, seed, lod):
    n = len(r); d = unit(np.roll(r, -1, 0) - r); turn = np.degrees(np.arccos(np.clip((np.roll(d, 1, 0) * d).sum(1), -1, 1))); st = np.flatnonzero(turn > crease).tolist() or [0]
    L = np.r_[0, np.cumsum(np.linalg.norm(np.roll(r, -1, 0) - r, axis=1))]
    for a, b in zip(st, st[1:] + [st[0] + n]):
        i = np.arange(a, b + 1); q = r[i % n]; u = L[np.minimum(i, n)] + np.where(i > n, L[i % n], 0); G = np.stack([np.c_[q, np.full(len(q), z0)], np.c_[q, np.full(len(q), z1)]], 1)
        self.grid(G, mat, np.dstack([np.repeat(u[:, None], 2, 1), np.broadcast_to([z0, z1], (len(q), 2))]), tint=tint, seed=seed, lod=lod)


@method(Part)
def revolve(self, profile, mat, *, n=(20, 10, 6), arc=(0, 360), caps=True, tint=None, seed=None, lod=ALL, tol=(0, .02, .12), flutes=0, flute_depth=.03, flute_z=None):
    """Turned shape: profile a = radius, b = height, from the bottom up. n: sides per level of detail (0 = leave out)."""
    for l in lod:
        k = n[l] if l < len(n) else 0
        if not k: continue
        pr = profile.simplified(tol[l]); ab, sm = pr.ab, np.array(pr.s); e = 0.0 if l else self.edge(mat, 0, 0, ab[0, 1]); ab, sm = soften(ab, sm, e) if e else (ab, sm); full = abs(arc[1] - arc[0]) >= 359.9; m = max(3, int(round(k * abs(arc[1] - arc[0]) / 360)))
        if flutes and l == 0: m = flutes * 4
        t = np.radians(np.linspace(arc[0], arc[1], m + 1)); R = np.repeat(ab[None, :, 0], m + 1, 0)
        if flutes and l == 0:
            f = np.abs(np.sin(np.arange(m + 1) * np.pi / 4)) ** 1.0 * flute_depth; in_ = np.ones(len(ab)) if flute_z is None else ((ab[:, 1] >= flute_z[0]) & (ab[:, 1] <= flute_z[1])).astype(float); R = R * (1 - f[:, None] * in_[None])
        G = np.dstack([np.cos(t)[:, None] * R, np.sin(t)[:, None] * R, np.repeat(ab[None, :, 1], m + 1, 0)]); r = max(ab[:, 0].max(), 1e-6)
        v = ab[0, 1] + np.r_[0, np.cumsum(np.linalg.norm(np.diff(ab, axis=0), axis=1))]
        self.grid(G, mat, np.dstack([np.repeat((t * r)[:, None], len(ab), 1), np.repeat(v[None], m + 1, 0)]), sharp_u=list(range(0, m + 1, 4)) if flutes and l == 0 else None, sharp_v=np.flatnonzero(~sm).tolist(), tint=tint, seed=seed, lod=(l,))
        if caps and full:
            for j, up in ((0, False), (-1, True)):
                if ab[j, 0] > 1e-4: ring = G[:-1, j]; self.poly(ring if up else ring[::-1], mat, tint=tint, seed=seed, lod=(l,))


@method(Part)
def loft(self, sections, mat, *, closed=True, caps=True, smooth_u=True, smooth_v=True, tint=None, seed=None, lod=ALL):
    """Skin over a list of rings with equal point counts, each (n, 3), counter-clockwise seen from the end it grows toward."""
    G = np.stack([np.asarray(s, float) for s in sections], 1); G = np.concatenate([G, G[:1]]) if closed else G; nu, nv = G.shape[:2]
    self.grid(G, mat, sharp_u=None if smooth_u else list(range(nu)), sharp_v=None if smooth_v else list(range(nv)), tint=tint, seed=seed, lod=lod)
    if caps and closed: self.poly(G[:-1, 0][::-1], mat, tint=tint, seed=seed, lod=lod); self.poly(G[:-1, -1], mat, tint=tint, seed=seed, lod=lod)


# ---------------------------------------------------------------------------------------------- solids and booleans
def solid_prism(ring, z0, z1): return prism_mesh(ring, z0, z1)


def solid_box(x0, x1, y0, y1, z0, z1): return box_mesh(x0, x1, y0, y1, z0, z1)


def solid_cylinder(a, b, r, n=48):
    """Closed cylinder from point a to point b."""
    a, b = np.asarray(a, float), np.asarray(b, float); d = unit(b - a); s = unit(np.cross(d, [0, 0, 1.0] if abs(d[2]) < .9 else [1.0, 0, 0])); w = np.cross(d, s); t = np.linspace(0, 2 * np.pi, n, endpoint=False); ring = np.cos(t)[:, None] * s + np.sin(t)[:, None] * w
    V = np.vstack([a + ring * r, b + ring * r, a, b]); i = np.arange(n); j = (i + 1) % n; I = np.vstack([np.c_[i, j, j + n], np.c_[i, j + n, i + n], np.c_[np.full(n, 2 * n), j, i], np.c_[np.full(n, 2 * n + 1), i + n, j + n]])
    c = V[I]; vol = np.einsum("ij,ij->i", c[:, 0], np.cross(c[:, 1], c[:, 2])).sum(); return V, I if vol > 0 else I[:, ::-1]


def boolean(A, B, op="difference"):
    """Exact boolean of two closed triangle meshes (P, I); op: difference, union, intersect. B may be a list. Uses Blender's manifold solver."""
    import bpy
    def obj(P, I, name): me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(P, float).tolist(), [], np.asarray(I).tolist()); me.validate(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
    o = obj(*A, "a"); tools = []
    for k, b in enumerate(B if isinstance(B, list) else [B]):
        t = obj(*b, f"b{k}"); tools.append(t); m = o.modifiers.new(f"m{k}", "BOOLEAN"); m.object = t; m.operation = {"difference": "DIFFERENCE", "union": "UNION", "intersect": "INTERSECT"}[op]; m.solver = "MANIFOLD" if "MANIFOLD" in m.bl_rna.properties["solver"].enum_items.keys() else "EXACT"
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh(); me.calc_loop_triangles(); n = len(me.vertices); P = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", P); I = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", I); ev.to_mesh_clear()
    for x in [o] + tools: d = x.data; bpy.data.objects.remove(x); bpy.data.meshes.remove(d)
    return P.reshape(-1, 3).astype(float), I.reshape(-1, 3).astype(np.int64)


@method(Part)
def solid(self, mesh, mat, crease=30.0, lod=ALL, collide=False, **kw):
    """Draw a (P, I) solid, for example the result of boolean()."""
    self.tris(mesh[0], mesh[1], mat, crease, lod=lod, **kw)
    if collide: self.collide(*mesh)
