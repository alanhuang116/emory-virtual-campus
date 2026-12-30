"""What stands on flat roofs, as a drone sees it: air conditioning, laboratory exhaust, vents, ducts, pipes, hatches, skylights, ladders, screens. All are methods of Part.

Every device is one function that draws itself for one level of detail. The decorator @device turns it into a method and enters it in KINDS, where the reader of
tools/buildings/roofs/<slug>.json finds it (roofjson.py) and where docs/buildings/ROOFS.md takes its table from.

  * Origin: middle of the device, z = 0 on the roof. w along x, d along y (front = -y), h = total height above the roof, kerb included. Metres.
  * Common to all: tint (128 neutral; None: every machine gets a grey of its own), seed, far (True / False: a box in the far stage; None: big things only), solid (box that the
    visitor and the drone bump into; None: everything higher than 1 m), shadow (box in the shadow proxy; None: big things), drop (how far the kerb reaches below z = 0),
    slope (dz/dx, dz/dy of the roof, for the flashing of pipes on slopes).
  * Near (level 0) one sees seams, doors, louvres, blades; the middle level (from about 30 to 140 m on, which is where a drone usually is) tiles the sides of the box with different
    materials instead of laying pictures over it: cheaper, and nothing can flicker."""
from __future__ import annotations
import inspect, zlib
from dataclasses import dataclass, field
import numpy as np
from .mesh import ALL, MAT, Part, mat_id, _BOX_C, _BOX_F, _BOX_N
from .shapes import method

#: materials for the air view; as long as one is missing from materials.json its stand-in is used
STAND_IN = {"fan": "shadow_void", "coil": "louver", "insulation_white": "paint_white", "paint_safety_yellow": "cloth_gold", "galvanized": "hvac", "hvac_tan": "hvac", "grating": "louver", "roof_capsheet": "roof_gravel",
            "roof_epdm": "paint_charcoal", "roof_tpo": "roof_membrane", "roof_walkpad": "roof_gravel", "steel_rusty": "metal_panel_dark", "metal_ribbed": "metal_panel_light"}
#: packaged rooftop units that exist: tons of cooling, then length, depth and height with a kerb of 0.36 m
TONS = {3: (1.9, 1.2, 1.2), 5: (1.9, 1.2, 1.3), 7.5: (2.25, 1.5, 1.5), 10: (2.25, 1.5, 1.65), 12.5: (2.95, 1.6, 1.65), 15: (3.1, 2.15, 1.75), 20: (3.9, 2.2, 1.9), 25: (4.1, 2.25, 1.95), 40: (6.4, 2.4, 2.2), 60: (8.6, 2.45, 2.3)}
_SIDE = {"F": ((0, -1), (1, 0)), "B": ((0, 1), (-1, 0)), "L": ((-1, 0), (0, -1)), "R": ((1, 0), (0, 1))}  # outward normal, and what lies to the right of somebody who looks at that side


def stuff(name) -> int:
    """Number of a material, or of its stand-in while the material does not exist yet."""
    return mat_id(name if not isinstance(name, str) or name in MAT else STAND_IN.get(name, name))


@dataclass
class Kind:
    """One entry of the catalogue."""
    name: str; method: str; draw: object; about: str; size: tuple; params: dict = field(default_factory=dict)
    lies: bool = False  # lies flat on a slope (patches, skylights) instead of standing upright on it
    run: bool = False  # drawn along a path
    wall: bool = False  # hangs on a wall instead of standing on the roof


KINDS: dict[str, Kind] = {}


class _Kit:
    """One device at one level of detail (l = 0 near, 1 middle, 2 far). Collects faces in the frame of the device and hands them over in one piece, so that a device is never
    torn apart by a size filter and can be taken away again as a whole. t = tint relative to the device; r = random numbers, the same at every level."""

    def __init__(self, l, tint, seed, r, drop=0.0, slope=(0.0, 0.0), floor=None):
        self.l, self.tint, self.seed, self.r, self.drop, self.slope = l, int(tint), int(seed), r, float(drop), slope; self.near = l == 0; self.z0 = -float(drop) - .02; self.floor = floor or (lambda x, y: 0.0)
        self.o = []; self.n = 0; self.a = self.c = 0.0; self.mirror = False; self.skin = False; self.shift = np.round(r[14:16] * 24, 1)

    # -- faces
    def add(self, P, N, T, I, mat, t=0, seed=None):
        P = np.asarray(P, float); m = len(P); N = np.broadcast_to(np.asarray(N, float), (m, 3)); I = np.asarray(I, np.int64)
        if self.mirror: P, N, I = P * (-1, 1, 1), N * (-1, 1, 1), I[:, ::-1]
        i = stuff(mat); T = np.asarray(T, float) + (0 if mat in ("fan", "roof_walkpad") else self.shift)
        self.o.append((P, N, T, I + self.n, np.full(m, i), np.full(m, np.clip(self.tint + t, 0, 255)), np.full(m, self.seed if seed is None else int(seed) & 255))); self.n += m

    def quad(self, a, b, c, d, mat, t=0, uv=None, seed=None):
        P = np.array([a, b, c, d], float); n = np.cross(P[2] - P[0], P[3] - P[1]); n = n / max(np.linalg.norm(n), 1e-12); self.add(P, n, Part._plane_uv(None, P, n) if uv is None else uv, _Q, mat, t, seed)

    def both(self, a, b, c, d, mat, t=0, back=0):
        """Thin sheet that is seen from both sides; back: tint of the far side relative to the near one."""
        self.quad(a, b, c, d, mat, t); self.quad(a, d, c, b, mat, t + back)

    def poly(self, pts, mat, t=0, uv=None, seed=None):
        """Convex polygon, counter-clockwise from outside."""
        P = np.array(pts, float); n = np.cross(P[1:-1] - P[0], P[2:] - P[0]).sum(0); n = n / max(np.linalg.norm(n), 1e-12); i = np.arange(1, len(P) - 1); self.add(P, n, Part._plane_uv(None, P, n) if uv is None else uv, np.c_[0 * i, i, i + 1], mat, t, seed)

    def box(self, x0, x1, y0, y1, z0, z1, mat, skip="D", t=0, top=None, tt=None, M=None):
        """Box without the faces named in skip; top, tt: other material and tint on top. M: 3 x 4 frame it is drawn in."""
        keep = [i for i, f in enumerate(_BOX_F) if f not in skip]; C = _BOX_C[keep]; lo, hi = np.array([x0, y0, z0], float), np.array([x1, y1, z1], float); V = lo + C * (hi - lo)
        for q, i in zip(V, keep):
            n = _BOX_N[i]; up = abs(n[2]) > .5; uv = q[:, :2] * (1, n[2]) if up else np.c_[q[:, 0] * -n[1] + q[:, 1] * n[0], q[:, 2]]
            if M is not None: q = q @ M[:, :3].T + M[:, 3]; n = M[:, :3] @ n
            self.add(q, n, uv, _Q, top if top and i == 4 else mat, tt if tt is not None and i == 4 else t)

    def at(self, side):
        """Frame on one side of the current body (half sizes a, c): x to the right as seen from outside, y into the body, z up."""
        n, r = _SIDE[side]; f = self.c if side in "FB" else self.a; return np.array([[r[0], -n[0], 0, n[0] * f], [r[1], -n[1], 0, n[1] * f], [0, 0, 1, 0]], float)

    def rect(self, side, u0, u1, z0, z1, out, mat, t=0, uv=None, seed=None):
        """Flat rectangle in front of a side of the body, 2 triangles."""
        M = self.at(side); P = np.array([[u0, -out, z0], [u1, -out, z0], [u1, -out, z1], [u0, -out, z1]]); self.add(P @ M[:, :3].T + M[:, 3], -M[:, 1], P[:, [0, 2]] if uv is None else uv, _Q, mat, t, seed)

    def plate(self, side, u0, u1, z0, z1, out, mat, t=0, skip=""):
        """Door, box or panel standing out of a side of the body, 10 triangles."""
        self.box(u0, u1, -out, .01, z0, z1, mat, "B" + skip, t, M=self.at(side))

    def seam(self, side, u, z0, z1, w=.014, out=.012): self.rect(side, u - w / 2, u + w / 2, z0, z1, out, "shadow_void")

    def wedge(self, side, u0, u1, z0, z1, out, mat, t=0, lip=.4, mouth="shadow_void"):
        """Rain hood over an opening: slopes down from z1, has a front lip and is open below. 10 triangles near, 6 in the middle level."""
        M = self.at(side); f = lambda u, o, z: M @ (u, -o, z, 1); zl = z0 + (z1 - z0) * .16; zt = zl + (z1 - z0) * lip if self.near else zl
        self.quad(f(u0, out, zt), f(u1, out, zt), f(u1, 0, z1), f(u0, 0, z1), mat, t + 4)
        if self.near: self.quad(f(u0, out, zl), f(u1, out, zl), f(u1, out, zt), f(u0, out, zt), mat, t)
        for u, s in ((u0, 1), (u1, -1)): q = [f(u, 0, z0), f(u, out, zl)] + ([f(u, out, zt)] if self.near else []) + [f(u, 0, z1)]; self.poly(q[::s], mat, t - 4)
        self.quad(f(u0, 0, z0), f(u1, 0, z0), f(u1, out, zl), f(u0, out, zl), mouth, 0)

    # -- turned shapes, bars and tubes
    def turn(self, x, y, prof, n, mat, t=0, soft=False, phase=0.0, squeeze=None):
        """Turned shape about a vertical axis: radius and height from the bottom up along the outside; a profile that runs downward shows its inside."""
        p = np.array(prof, float); a = phase + np.arange(n + 1) * 2 * np.pi / n; cs = np.c_[np.cos(a), np.sin(a)]; m = n + 1; d = np.diff(p, axis=0); L = np.hypot(*d.T); g = np.c_[d[:, 1], -d[:, 0]] / L[:, None]; v = np.r_[0, np.cumsum(L)]; R = max(p[:, 0].max(), 1e-3); j = np.arange(n)
        for i in range(len(d)):
            e = []
            for k, q in ((i, p[i]), (i + 1, p[i + 1])):
                nn = g[i] + (g[k - 1] if k == i and i else 0) + (g[k] if k > i and k < len(d) else 0) if soft else g[i]; nn = nn / np.hypot(*nn); e.append((np.c_[cs * q[0] + (x, y), np.full(m, q[1])], np.c_[cs * nn[0], np.full(m, nn[1])], np.c_[a * R, np.full(m, v[k])]))
            I = ([np.c_[j, j + 1, j + 1 + m]] if p[i, 0] > 1e-6 else []) + ([np.c_[j, j + 1 + m, j + m]] if p[i + 1, 0] > 1e-6 else [])
            self.add(np.vstack([e[0][0], e[1][0]]), np.vstack([e[0][1], e[1][1]]), np.vstack([e[0][2], e[1][2]]), np.vstack(I), mat, t)

    def cap(self, x, y, z, r, n, mat, t=0, down=False, phase=0.0, fan=False, seed=None):
        """Round lid of n corners; fan: the mouth of a fan is painted on it."""
        a = phase + np.arange(n) * 2 * np.pi / n; cs = np.c_[np.cos(a), np.sin(a)]; P = np.c_[cs * r + (x, y), np.full(n, z)]; self.poly(P[::-1] if down else P, "fan" if fan else mat, t, cs / np.cos(np.pi / n) if fan else None, seed)

    def fan(self, x, y, z, r, hx=None, hy=None, ring=.07, n=12, t=0):
        """Fan that blows upward, in a housing whose top lies at z. Near: a ring stands on the housing. Middle: one picture of size 2 hx by 2 hy that is the top of the housing itself."""
        self.fans = getattr(self, "fans", 0) + 1; s = int(self.r[self.fans % 13] * 255) + self.fans * 37
        if self.near: self.turn(x, y, [(r * 1.07, z - .01), (r, z + ring * .45), (r, z + ring)] if n > 10 else [(r * 1.03, z - .01), (r, z + ring)], n, "hvac", t + 6); self.cap(x, y, z + ring, r, n, "fan", t, fan=True, seed=s)
        else: hx, hy = hx or r * 1.1, hy or r * 1.1; self.quad((x - hx, y - hy, z), (x + hx, y - hy, z), (x + hx, y + hy, z), (x - hx, y + hy, z), "fan", t, np.array([[-hx, -hy], [hx, -hy], [hx, hy], [-hx, hy]]) / r, s)

    def tube(self, path, ring, mat, t=0, flat=False, ends=(False, False), seed=None):
        """A section swept along points with mitred corners. ring: points (right, up) counter-clockwise; flat: every side is a plane (ducts, square bars). u runs along it."""
        Q = np.asarray(path, float); D = np.diff(Q, axis=0); L = np.linalg.norm(D, axis=1); ok = L > 1e-6; Q = Q[np.r_[True, ok]]; D = D[ok] / L[ok][:, None]; L = L[ok]; m = len(D); O = np.asarray(ring, float); n = len(O)
        if not m: return
        lv = [i for i in range(m) if abs(D[i, 2]) < .97]; i0 = lv[0] if lv else 0; s = np.cross(D[i0], (0, 0, 1.0)) if lv else np.array([1.0, 0, 0]); s = s / np.linalg.norm(s); S = np.zeros((m, 3)); S[i0] = s  # the section is carried round the corners without twisting
        def carry(s, a, b): x = np.cross(a, b); c = a @ b; return s if np.linalg.norm(x) < 1e-6 else s * c + np.cross(x, s) + x * (x @ s) / (1 + c)
        for i in range(i0 + 1, m): S[i] = carry(S[i - 1], D[i - 1], D[i])
        for i in range(i0 - 1, -1, -1): S[i] = carry(S[i + 1], D[i + 1], D[i])
        H = np.cross(S, D); V = np.zeros((m + 1, n, 3)); e = O - np.roll(O, 1, 0); g = np.c_[(np.roll(O, -1, 0) - O)[:, 1], -(np.roll(O, -1, 0) - O)[:, 0]]; g = g / np.linalg.norm(g, axis=1)[:, None]; nv = g + np.roll(g, 1, 0); nv = nv / np.linalg.norm(nv, axis=1)[:, None]
        for i in range(m + 1):
            j = min(i, m - 1); o = O[:, :1] * S[j] + O[:, 1:] * H[j]; M = D[0] if i == 0 else D[-1] if i == m else D[i - 1] + D[i]; V[i] = Q[i] + o - ((o @ M) / (D[j] @ M))[:, None] * D[j]
        U = np.r_[0, np.cumsum(L)]; arc = np.r_[0, np.cumsum(np.linalg.norm(np.roll(O, -1, 0) - O, axis=1))]; k = np.arange(n); nx = (k + 1) % n
        for i in range(m):
            if flat: P = np.stack([V[i][nx], V[i][k], V[i + 1][k], V[i + 1][nx]], 1).reshape(-1, 3); N = np.repeat(g[:, :1] * S[i] + g[:, 1:] * H[i], 4, 0); T = np.stack([np.c_[np.full(n, U[i]), arc[1:]], np.c_[np.full(n, U[i]), arc[:-1]], np.c_[np.full(n, U[i + 1]), arc[:-1]], np.c_[np.full(n, U[i + 1]), arc[1:]]], 1).reshape(-1, 2); I = (_Q[None] + k[:, None, None] * 4).reshape(-1, 3)
            else: w = np.r_[k, 0]; N0 = (nv[:, :1] * S[i] + nv[:, 1:] * H[i])[w]; P = np.vstack([V[i][w], V[i + 1][w]]); N = np.vstack([N0, N0]); T = np.vstack([np.c_[np.full(n + 1, U[i]), arc], np.c_[np.full(n + 1, U[i + 1]), arc]]); j = np.arange(n); I = np.vstack([np.c_[j + 1, j, j + n + 1], np.c_[j + 1, j + n + 1, j + n + 2]])
            self.add(P, N, T, I, mat, t, seed)
        if ends[0]: self.poly(V[0], mat, t, seed=seed)
        if ends[1]: self.poly(V[-1][::-1], mat, t, seed=seed)

    def pipe(self, path, r, mat, t=0, n=6, ends=(False, False)): a = np.arange(n) * 2 * np.pi / n + np.pi / n; self.tube(path, np.c_[np.cos(a), np.sin(a)] * r, mat, t, False, ends)
    def bar(self, a, b, w, mat, t=0, n=3, h=None, ends=(False, False)):
        """Thin straight member from a to b: three-sided and shaded round, or n = 4: a square section w by h."""
        if n == 4: x, y = w / 2, (h or w) / 2; self.tube([a, b], [(-x, -y), (x, -y), (x, y), (-x, y)], mat, t, True, ends)
        else: self.pipe([a, b], w / 2, mat, t, n, ends)

    # -- things that return on many machines
    def legs(self, a, c, z, mat="galvanized", t=-10, beam=.2, nx=None):
        """Steel dunnage under a machine: two beams along it on short posts that stand on the roof. The beams end at height z."""
        if z < .03: return
        b = min(beam, z * .7) if z >= .25 else z - self.z0; n = nx or max(2, int(np.ceil(2 * a / 3.2)) + 1)
        for s in (-1, 1):
            self.box(-a - .08, a + .08, s * c - .07, s * c + .07, z - b, z, mat, "D" if self.near else "DLR", t)
            if self.near and z - b > .06:
                for x in np.linspace(-a + .12, a - .12, n): self.box(x - .06, x + .06, s * c - .06, s * c + .06, self.z0, z - b, mat, "DT", t)

    def door(self, side, u, z0, w, h, mat, t=0, window=True, out=.03):
        """Access door with a window and two latches: 16 triangles near."""
        self.plate(side, u - w / 2, u + w / 2, z0, z0 + h, out, mat, t)
        if window: self.rect(side, u - .13, u + .13, z0 + h * .66, z0 + h * .66 + .26, out + .012, "glass_dark")
        for q in (.24, .72): self.rect(side, u + w / 2 - .1, u + w / 2 - .05, z0 + h * q, z0 + h * q + .13, out + .014, "sign_dark")

    def rail(self, path, h=1.07, mat="paint_safety_yellow", t=0, post=1.8, closed=False, r=.024, mid=True):
        """Guard rail of pipe along foot points: 6 triangles per bar near, one upright strip in the middle level."""
        q = [np.asarray(p, float) for p in path] + ([np.asarray(path[0], float)] if closed else [])
        for a, b in zip(q[:-1], q[1:]):
            L = np.linalg.norm(b - a); n = max(1, int(round(L / post)))
            if not self.near: self.both(a + (0, 0, h - .07), b + (0, 0, h - .07), b + (0, 0, h), a + (0, 0, h), mat, t); continue
            for z in (h, h * .52) if mid else (h,): self.bar(a + (0, 0, z), b + (0, 0, z), 2 * r, mat, t)
            for i in range(n + (1 if b is q[-1] and not closed else 0)): p = a + (b - a) * i / n; self.bar(p - (0, 0, .02), p + (0, 0, h), 2 * r, mat, t)

    def rungs(self, side, u, w, z0, z1, off, mat="galvanized", t=0, step=.3):
        """Ladder in front of a side of the body."""
        M = self.at(side); f = lambda x, o, z: M @ (x, -o, z, 1)
        for s in (-1, 1): self.bar(f(u + s * w / 2, off, z0), f(u + s * w / 2, off, z1), .05, mat, t)
        for z in np.arange(z0 + step, z1 - .1, step) if self.near else (): self.both(f(u - w / 2, off, z), f(u + w / 2, off, z), f(u + w / 2, off, z + .035), f(u - w / 2, off, z + .035), mat, t + 8)

    def done(self, part):
        if not self.o: return
        P, N, T, I, M, C, S = (np.concatenate(q) for q in zip(*self.o))
        if self.skin: T = (P @ part._M[:, :3].T + part._M[:, 3])[:, :2]; S = np.full(len(P), part._seed)  # part of the roof's own surface: its texture runs on, only the tint differs
        part.emit(P, I, N, T, M, C, S, lod=(self.l,), uv_done=True)


_Q = np.array([[0, 1, 2], [0, 2, 3]])
_COMMON = ("tint", "seed", "far", "solid", "shadow", "drop", "slope", "lod")


def device(kind, *, size=(1, 1, 1), lies=False, run=False, wall=False, fill=None, far=None, solid=None):
    """Turn a drawing function f(k, w, d, h, ...) into a method of Part and enter it in the catalogue. fill: completes the parameters. far: draws its own far stage.
    solid: function of the parameters that gives the box (x0, x1, y0, y1, z0, z1) or a list of them for collision and shadow; default w by d by h."""
    def deco(f):
        sig = inspect.signature(f); names = list(sig.parameters)[1:]
        def m(self, *a, tint=None, seed=None, far=None, solid=None, shadow=None, drop=0.0, slope=(0.0, 0.0), lod=ALL, floor=None, **kw):
            v = sig.bind(None, *a, **kw); v.apply_defaults(); p = dict(list(v.arguments.items())[1:]); p = fill(p) if fill else p
            at = self._M[:, 3]; g = np.random.default_rng(zlib.crc32(f"{kind} {at[0]:.1f} {at[1]:.1f} {at[2]:.1f}".encode())); r = g.random(16); s = int(r[13] * 255) if seed is None else int(seed) & 255
            t = tint if tint is not None else self._tint if self._tint != 128 else 128 + int(round((r[12] - .55) * 52))
            B = _boxes(p) if K.solid is None else K.solid(p); B = [B] if len(B) and np.ndim(B[0]) == 0 else B; big = max(((b[1] - b[0]) * (b[3] - b[2]) * (b[5] - b[4]) for b in B), default=0); top = max((b[5] for b in B), default=0)
            for l in ALL:
                if l not in lod or l not in self._levels: continue
                k = _Kit(l, t, s, r, drop, slope, floor)
                if l < 2: f(k, **p)
                elif not (far if far is not None else big > 9 and top > 1.3 or kind == "stack" and top > 3.5): continue  # tall stacks stand against the sky
                elif K.far: K.far(k, **p)
                else: [k.box(*b, p.get("mat") or (p.get("glass") if kind == "skylight" else None) or "hvac", "D") for b in B if (b[1] - b[0]) * (b[3] - b[2]) * (b[5] - b[4]) > .3 * big]
                k.done(self)
            for b in B:
                if solid if solid is not None else top > 1.0: self.collide_box(*b[:4], b[4] - drop, b[5])
                if shadow if shadow is not None else big > 9 and top > 1.3 and self.shd.m < 330: self.shadow_box(*b[:4], b[4] - drop, b[5])
            return self
        m.__name__ = f.__name__; m.__doc__ = f.__doc__; m.__module__ = f.__module__; P = inspect.Parameter
        m.__signature__ = sig.replace(parameters=[P("self", P.POSITIONAL_OR_KEYWORD)] + [q for q in list(sig.parameters.values())[1:]] + [P("common", P.VAR_KEYWORD)]); m.__wrapped_code__ = f.__code__
        K = KINDS[kind] = Kind(kind, f.__name__, m, inspect.cleandoc(f.__doc__ or ""), size, {n: sig.parameters[n].default for n in names}, lies, run, wall); K.solid, K.far, K.fill = solid_, far_, fill
        setattr(Part, f.__name__, m); return m
    solid_, far_ = solid, far
    return deco


def _boxes(p): w, d, h = (p.get(q) for q in "wdh"); return [] if None in (w, d, h) else [(-w / 2, w / 2, -d / 2, d / 2, 0.0, h)]


# ---------------------------------------------------------------------------------------------- cooling and air handling
def _tons(p):
    if p["w"] is None or p["d"] is None or p["h"] is None: q = TONS[min(TONS, key=lambda t: abs(t - (p["tons"] or 7.5)))]; p.update({k: q[i] if p[k] is None else p[k] for i, k in enumerate("wdh")})
    return p


@device("rtu", size=(2.25, 1.5, 1.5), fill=_tons)
def rooftop_unit(k, w=None, d=None, h=None, *, tons=7.5, fans=None, hood=True, flip=False, curb=.36, mat="hvac"):
    """Packaged rooftop unit on a kerb: condenser coil and fans at the right end, fresh-air hood at the left end, doors in front. Give tons (3, 5, 7.5, 10, 12.5, 15, 20, 25, 40, 60) or w, d, h.
    fans: (along w, along d). flip: mirrored, condenser at the left. mat: hvac (grey) or hvac_tan (beige)."""
    k.mirror = flip; a, c = w / 2, d / 2; k.a, k.c = a, c; curb = min(curb, h * .35); rows = max(1, min(2, int(d / .72))); cols = max(1, int(round(.42 * w / .98)))
    if fans: cols, rows = fans
    s = min(cols * min(1.12, d / rows * 1.15), w * .56); xc = a - s; r = min(.41, .41 * min(s / cols, d / rows)); X, Y = xc + (np.arange(cols) + .5) * s / cols, -c + (np.arange(rows) + .5) * d / rows; t1, t2 = int(k.r[0] * 14 - 7), int(k.r[1] * 14 - 7)
    n = max(1, min(6, int(round((w - s) / .85)))); x = np.linspace(-a, xc, n + 1); hz0, hz1 = curb + (h - curb) * .3, curb + (h - curb) * .92; ho = min(.62, .3 * h)
    k.box(-a + .07, a - .07, -c + .07, c - .07, k.z0, curb + .02, "galvanized", "DT", -12)
    if not k.near:
        for side, f in (("F", 1), ("B", -1)): u = sorted((-a * f, xc * f)); v = sorted((xc * f, a * f)); k.rect(side, *u, curb, h, 0, mat, t1); k.rect(side, *v, curb, h, 0, "coil", 30)
        k.rect("L", -c, c, curb, h, 0, mat, t2); k.rect("R", -c, c, curb, h, 0, "coil", 30); k.quad((-a, -c, h), (xc, -c, h), (xc, c, h), (-a, c, h), mat, 5)
        [k.fan(q, p, h, r, s / cols / 2, d / rows / 2) for q in X for p in Y]
        if hood: k.wedge("L", -c * .72, c * .72, hz0, hz1, ho, mat, t1)
        return
    zb = curb + .13; zt = h - .035; k.box(-a, a, -c, c, curb, zb, mat, "T", -22); k.box(-a + .012, a - .012, -c + .012, c - .012, zb - .01, zt + .01, mat, "DT"); k.box(-a - .02, a + .02, -c - .02, c + .02, zt, h, mat, "", 5)
    for u in (-.22 * w, .12 * w): k.rect("F", u - .11, u + .11, curb + .03, curb + .1, .012, "shadow_void"); k.rect("B", u - .11, u + .11, curb + .03, curb + .1, .012, "shadow_void")
    z0, z1 = zb + .06, zt - .07; k.rect("R", -c + .07, c - .07, z0, z1, .014, "coil", 24); k.rect("B", -a + .07, -xc - .05, z0, z1, .014, "coil", 24)
    if cols > 1 or s > 1.05: k.rect("F", xc + .06, a - .07, z0, z1, .014, "coil", 24)
    else: k.plate("F", xc + .05, a - .06, z0 - .03, z1 + .03, .014, mat, t2)
    k.rect("R", -c + .07, c - .07, (z0 + z1) / 2 - .02, (z0 + z1) / 2 + .02, .028, mat); k.rect("B", -a + .07, -xc - .05, (z0 + z1) / 2 - .02, (z0 + z1) / 2 + .02, .028, mat)
    [k.fan(q, p, h, r, n=12 if len(X) * len(Y) < 4 else 10) for q in X for p in Y]
    for i in range(n):  # doors in front, seams behind and on the lid
        if i < 4:
            k.plate("F", x[i] + .035, x[i + 1] - .035, z0 - .03, z1 + .03, .014, mat, (t1, t2, -t1, 3)[i])
            for q in (.2, .75): k.rect("F", x[i + 1] - .11, x[i + 1] - .07, z0 + (z1 - z0) * q, z0 + (z1 - z0) * q + .09, .026, "sign_dark")
        else: k.seam("F", x[i], z0, z1)
        k.seam("B", -x[i + 1], z0, z1); k.quad((x[i + 1] - .008, -c, h + .012), (x[i + 1] + .008, -c, h + .012), (x[i + 1] + .008, c, h + .012), (x[i + 1] - .008, c, h + .012), "sign_dark", 60)
    u = (x[0] + x[1]) / 2; k.rect("F", u - .1, u + .06, z0 + (z1 - z0) * .5, z0 + (z1 - z0) * .5 + .1, .026, "paint_white"); k.rect("F", u - .1, u - .02, z0 + (z1 - z0) * .62, z0 + (z1 - z0) * .62 + .05, .026, "paint_safety_yellow")
    u = xc - .02; z = z0 + (z1 - z0) * .3; k.plate("F", u - .13, u + .11, z, z + .36, .15, "paint_grey", 10); k.rect("F", u + .02, u + .07, z + .12, z + .24, .165, "paint_red"); k.bar((u, -c - .07, k.z0), (u, -c - .07, z + .02), .045, "galvanized")
    if hood: k.wedge("L", -c * .72, c * .72, hz0, hz1, ho, mat, t1)
    if w > 2: k.wedge("B", a - .95, a - .25, z0 + .05, z0 + (z1 - z0) * .55, .26, mat, t2)


def _wall_pipe(k, x, y0, y1, z, r, t=0, n=6, mat="insulation_white"):
    """Insulated pipe that comes out of the roof at y0 and turns into a machine at y1."""
    k.pipe([(x, y0, k.z0), (x, y0, z), (x, y1, z)], r, mat, t, n)


@device("ahu", size=(7.5, 2.6, 2.9))
def air_handler(k, w=7.5, d=2.6, h=2.9, *, sections=None, curb=.35, hood=True, walk=False, pipes=2, flip=False, mat="metal_panel_light"):
    """Large custom air handler built of sections: seams with battens, doors with windows, intake louvres under a hood at the left end, insulated pipes into its front.
    walk: catwalk of grating with a rail along the front. pipes: how many. flip: intake at the right."""
    k.mirror = flip; curb = min(curb, h * .3); a, c = w / 2, d / 2; k.a, k.c = a, c; n = sections or max(2, int(round(w / 1.55))); x = np.linspace(-a, a, n + 1); zi = curb + (h - curb) * .28; xp = x[min(n - 1, n // 2)] + .45
    k.box(-a + .1, a - .1, -c + .1, c - .1, k.z0, curb + .02, "galvanized", "DT", -14)
    for i in range(pipes): _wall_pipe(k, xp + i * .34, -c - (1.05 if walk else .4), -c + .05, curb + .3 + min(.25 + .32 * i, (h - curb - .55) * (i + 1) / pipes), .085, k.r[2 + i] * 20 - 10, 6 if k.near else 3)
    if walk:
        y0, y1 = -c - .95, -c - .04; k.box(-a + .1, a - .1, y0, y1, curb - .08, curb, "galvanized", "" if k.near else "DLRB", 0, "grating"); k.rail([(-a + .1, y0 + .03, curb), (a - .1, y0 + .03, curb)], mat="galvanized")
        for u in np.linspace(-a + .3, a - .3, max(2, int(w / 2.4))) if k.near else (): k.bar((u, y0 + .08, k.z0), (u, y0 + .08, curb - .06), .06, "galvanized")
    if not k.near:
        for q in "FBR": k.rect(q, -(a if q in "FB" else c), a if q in "FB" else c, curb, h, 0, mat)
        k.rect("L", -c, c, curb, zi, 0, mat); k.rect("L", -c, c, zi, h, 0, "louver"); k.quad((-a - .03, -c - .03, h), (a + .03, -c - .03, h), (a + .03, c + .03, h), (-a - .03, c + .03, h), mat, 6)
        for i in range(1, n): k.quad((x[i] - .045, -c, h + .04), (x[i] + .045, -c, h + .04), (x[i] + .045, c, h + .04), (x[i] - .045, c, h + .04), "hvac", -30)
        for i in range(0, n, 2): k.rect("F", x[i] + .26 * w / n, x[i] + .7 * w / n, curb + .15, min(curb + 1.9, h - .2), .05, "hvac", -24)
        if hood: k.wedge("L", -c * .9, c * .9, zi, h - .15, .8, mat)
        return
    zb, zt = curb + .16, h - .06; k.box(-a, a, -c, c, curb, zb, "paint_grey", "T", -10); k.box(-a + .025, a - .025, -c + .025, c - .025, zb - .01, zt + .01, mat, "DT"); k.box(-a - .05, a + .05, -c - .05, c + .05, zt, h, mat, "", 6)
    for i in range(1, n):  # a batten over every joint
        k.box(x[i] - .035, x[i] + .035, -c - .05, c + .05, h, h + .045, "hvac", "DFB", -8)
        for q in "FB": f = 1 if q == "F" else -1; k.box(x[i] * f - .035, x[i] * f + .035, -.02, .03, zb, zt, "hvac", "BTD", -8, M=k.at(q))
    dw, dh = min(.72, (w / n) * .6), min(1.75, zt - zb - .25); k.c, k.a = c - .025, a - .025
    for i in range(n):
        if i % 2 == 0 or n < 4: k.door("F", (x[i] + x[i + 1]) / 2 - .12, zb + .12, dw, dh, mat, -6, window=True)
        else: k.rect("F", x[i] + .16, x[i + 1] - .16, zb + .3, zb + .9, .014, "paint_grey", 20) if i % 4 == 1 else None
        if i % 3 == 1: k.door("B", -(x[i] + x[i + 1]) / 2, zb + .12, dw, dh, mat, -4, window=False)
    k.rect("L", -c + .16, c - .16, zi, zt - .12, .016, "louver"); k.rect("R", -c + .3, c - .3, zb + .3, zt - .4, .016, "louver", 14)
    if hood: k.wedge("L", -c * .9, c * .9, zi, zt - .05, .8, mat, 3)
    u, zp = x[-1] - .5, min(zb + 1.35, zt - .08); k.plate("F", u - .3, u + .3, max(zp - .9, zb + .08), zp, .24, "paint_grey", 6); k.rect("F", u - .1, u + .1, zp - .35, zp - .2, .255, "glass_dark"); k.rect("F", x[0] + .12, x[0] + .34, zt - .45, zt - .3, .016, "paint_white")


@device("condenser", size=(.9, .9, 1.0))
def condenser(k, w=.9, d=.9, h=1.0, *, fans=None, stand=.12, mat="hvac"):
    """Split-system condensing unit: louvred cube with a fan on top (w > 1.5: two fans in a row), on sleepers of height stand, with its two refrigerant lines. Large and flat (w 4.5, d 2.3, h 1.2, fans (4, 2)) it is a dry cooler."""
    stand = min(stand, h * .4); a, c = w / 2, d / 2; k.a, k.c = a, c; n, m = fans if isinstance(fans, (list, tuple)) else (fans or (2 if w > 1.5 else 1), 1); X = [(-a + (i + .5) * w / n, -c + (j + .5) * d / m) for j in range(m) for i in range(n)]; r = .44 * min(w / n, d / m); z = stand
    if not k.near:
        [k.rect(q, -(a if q in "FB" else c), a if q in "FB" else c, max(z - .08, 0), h, 0, "louver", 16) for q in "FBLR"]; [k.fan(u, v, h, r, w / n / 2, d / m / 2) for u, v in X]; return
    for s in (-1, 1): k.box(-a - .04, a + .04, s * c * .62 - .06, s * c * .62 + .06, k.z0, z, "wood_weathered" if k.r[3] > .6 else "sign_dark", "D", 30)
    k.box(-a, a, -c, c, z, z + .07, mat, "T", -8); k.box(-a + .015, a - .015, -c + .015, c - .015, z + .06, h - .06, "louver", "DT", 26); k.box(-a, a, -c, c, h - .065, h, mat, "", 4)
    for sx in (-1, 1):
        for sy in (-1, 1): k.box(sx * (a - .02) - .022, sx * (a - .02) + .022, sy * (c - .02) - .022, sy * (c - .02) + .022, z + .06, h - .05, mat, "DTB" if sy < 0 else "DTF", 0)
    [k.fan(u, v, h, r, ring=.045, n=12 if len(X) < 3 else 8) for u, v in X]; k.plate("F", a - .34, a - .04, z + .12, h - .16, .02, mat, 3); k.rect("F", a - .27, a - .13, h - .4, h - .3, .033, "paint_white")
    for i in (0, 1): k.pipe([(a - .12 - .07 * i, -c + .02, z + .2 + .07 * i), (a - .12 - .07 * i, -c - .16, z + .2 + .07 * i), (a - .12 - .07 * i, -c - .16, k.z0)], (.03, .015)[i], ("sign_dark", "copper_brown")[i], 0, 3)


@device("minisplit", size=(.95, .36, .85))
def mini_split(k, w=.95, d=.36, h=.85, *, stand=.12, mat="paint_ivory"):
    """Outdoor unit of a split system that blows forward: flat box with one fan in its front (h > 1.1: two above each other), on two feet."""
    stand = min(stand, h * .35); a, c = w / 2, d / 2; k.a, k.c = a, c; n = 2 if h > 1.1 else 1; z = stand; b = (h - z) / n; r = min(.43 * b, a * .62); u = -a + r * 1.25
    k.box(-a, a, -c, c, z, h, mat, "FD" if not k.near else "F")
    for i in range(n):
        zc = z + b * (i + .5); q = np.array([[-a - u, -b / 2], [a - u, -b / 2], [a - u, b / 2], [-a - u, b / 2]]) / r; k.rect("F", -a, a, z + b * i, z + b * (i + 1), 0, "fan", 14, q, int(k.r[i] * 255))
    if not k.near: return
    k.rect("B", -a + .06, a - .06, z + .06, h - .06, .014, "coil", 20); k.rect("L", -c + .05, c - .05, z + .08, h - .1, .012, "louver", 40); k.plate("R", -c + .08, c - .06, z + .12, min(z + .5, h - .08), .05, mat, -6)
    for s in (-1, 1): k.box(s * a * .7 - .035, s * a * .7 + .035, -c - .06, c + .06, k.z0, z, "sign_dark", "DT", 30)
    k.pipe([(a - .02, .05, z + .22), (a + .12, .05, z + .22), (a + .12, .05, k.z0)], .035, "insulation_white", 0, 4)


@device("chiller", size=(6.0, 2.25, 2.6))
def chiller(k, w=6.0, d=2.25, h=2.6, *, fans=None, stand=.3, flip=False, mat="hvac"):
    """Air-cooled chiller: rows of fans on a deck, slanting coils under it, compressors and a control panel at the left end, on steel dunnage. fans: (along w, along d)."""
    k.mirror = flip; stand = min(stand, h * .3); a, c = w / 2, d / 2; cols, rows = fans or (max(2, int(round(w / 1.15))), 2 if d > 1.75 else 1); r = .44 * min(w / cols, d / rows); X, Y = -a + (np.arange(cols) + .5) * w / cols, -c + (np.arange(rows) + .5) * d / rows
    ring = .16; zd = h - ring if k.near else h - .06; zl = stand + (h - stand) * .38; yb = c * .42; k.legs(a, c * .82, stand)
    if not k.near:
        for s in (-1, 1): q = [(-a, -c, zd - .2), (-a, -c + yb * .5, stand), (a, -c + yb * .5, stand), (a, -c, zd - .2)]; k.quad(*[(x * -s, y * -s, z) for x, y, z in q], "coil", 24)
        for s in (-1, 1): k.poly([(s * a, s * v, z) for v, z in ((-c + yb * .5, stand), (c - yb * .5, stand), (c, zd - .2), (-c, zd - .2))], mat if s < 0 else "coil", -14)
        k.box(-a - .02, a + .02, -c - .02, c + .02, zd - .2, zd, mat, "DT"); [k.fan(x, y, zd, r, w / cols / 2 + (.02 if x in (X[0], X[-1]) else 0), d / rows / 2 + .02) for x in X for y in Y]; return
    k.box(-a, a, -c * .9, c * .9, stand, stand + .16, mat, "", -14); k.box(-a, a, -c, c, zd - .17, zd, mat, "", 3); zc = zd - .16
    for s in (-1, 1):
        q = [(-a + .05, -c + .05, zc), (-a + .05, -c + yb, zl), (a - .05, -c + yb, zl), (a - .05, -c + .05, zc)]; k.quad(*[(x * -s, y * -s, z) for x, y, z in q], "coil", 24)  # the coils lean outward like a V
        q = [(-a + .05, -c + yb, zl), (-a + .05, -c + .3, stand + .15), (a - .05, -c + .3, stand + .15), (a - .05, -c + yb, zl)]; k.quad(*[(x * -s, y * -s, z) for x, y, z in q], "shadow_void")
        for x in np.linspace(-a + .06, a - .06, max(2, cols // 2 + 1)): k.bar((x, s * (c - .06), stand + .1), (x, s * (c - .06), zc + .02), .09, mat, 0, 4)
        for e in (((-c + .3, stand + .15), (c - .3, stand + .15), (c - yb, zl), (-c + yb, zl)), ((-c + yb, zl), (c - yb, zl), (c - .05, zc), (-c + .05, zc))): k.poly([(s * (a - .05), s * v, z) for v, z in e], mat, -10)
    for i in range(max(1, cols // 3)): x = -a * .55 + i * 1.5; k.pipe([(x - .45, -c * .62, stand + .42), (x + .45, -c * .62, stand + .42)], .2, "paint_charcoal", 30, 8, (True, True))
    k.pipe([(-a * .2, -c * .5, stand + .3), (a + .35, -c * .5, stand + .3), (a + .35, -c * .5, k.z0)], .1, "insulation_white", 0, 6); k.pipe([(-a * .2, -c * .1, stand + .34), (a + .35, -c * .1, stand + .34), (a + .35, -c * .1, k.z0)], .1, "insulation_white", -8, 6)
    k.a, k.c = a, c; zp = min(stand + 1.9, zc - .1); k.plate("L", -c * .7, c * .3, stand + .3, zp, .22, mat, 8); k.rect("L", -c * .5, -c * .22, zp - .6, zp - .35, .235, "glass_dark"); k.rect("L", -c * .1, c * .18, zp - .6, zp - .45, .235, "paint_white"); k.seam("L", -c * .2, stand + .35, zp - .05, out=.232)
    [k.fan(x, y, zd, r, ring=ring, n=10 if cols * rows <= 10 else 8) for x in X for y in Y]


def _cells(p): w, d, h, n = p["w"], p["d"], p["h"], p["cells"]; return (-w * n / 2, w * n / 2, -d / 2, d / 2, 0.0, h)


def _tower_far(k, w, d, h, *, cells=1, mat="hvac", **_):
    a, c = w * cells / 2, d / 2; k.box(-a, a, -c, c, 0, h * .84, mat, "D")
    for i in range(cells): x = -a + (i + .5) * w; r = min(w, d) * .36; k.turn(x, 0, [(r, h * .84), (r, h)], 5, mat); k.cap(x, 0, h, r, 5, "fan", 0, fan=True)


@device("cooling_tower", size=(3.0, 3.6, 4.2), solid=_cells, far=_tower_far)
def cooling_tower(k, w=3.0, d=3.0, h=3.2, mat="hvac", *, cells=1, stand=None, rail=True, ladder=True, pipes=True):
    """Cooling tower: cells side by side along x, each w wide, with louvres in front and behind, basin, fan stack (h reaches its rim), guard rail, ladder at the right end and the
    warm water pipes on top. stand: height of the steel under it (default a tenth of h)."""
    W = w * cells; a, c = W / 2, d / 2; k.a, k.c = a, c; st = .1 * h + .1 if stand is None else stand; body = h - max(.55, .15 * h); zb = st + (body - st) * .2; r = min(w, d) * .37; X = -a + (np.arange(cells) + .5) * w; rail = rail and h > 2.6
    k.legs(a * .96, c * .72, st, "steel_rusty" if k.r[4] > .7 else "galvanized")
    if not k.near:
        k.rect("F", -a, a, st, body, 0, "louver", 10); k.rect("B", -a, a, st, body, 0, "louver", 10); k.rect("L", -c, c, st, body, 0, mat, -4); k.rect("R", -c, c, st, body, 0, mat, -4); k.quad((-a - .03, -c - .03, body), (a + .03, -c - .03, body), (a + .03, c + .03, body), (-a - .03, c + .03, body), mat, 4)
        for x in X: k.turn(x, 0, [(r * 1.08, body - .01), (r, h)], 8, mat, 6); k.cap(x, 0, h, r, 8, "fan", 0, fan=True)
        if rail: k.rail([(-a, -c, body), (a, -c, body), (a, c, body), (-a, c, body)], closed=True)
        if pipes: k.pipe([(-a - .3, c * .62, k.z0), (-a - .3, c * .62, body + .3), (a - .4, c * .62, body + .3)], .13, "insulation_white", 0, 3)
        return
    e = .05; k.box(-a, a, -c, c, st, zb, mat, "T", -8)  # cold water basin
    for s, q in ((-1, "L"), (1, "R")): k.rect(q, -c, c, zb, body, 0, mat, s * 3); [k.box(u - .03, u + .03, -.035, .02, zb, body, mat, "BTD", -10, M=k.at(q)) for u in np.linspace(-c + .05, c - .05, 4)]
    for q in "FB":
        k.rect(q, -a, a, zb, body, -.14, "shadow_void", 40); M = k.at(q); m = max(4, int((body - zb) / .42)); hb = (body - zb) / m
        for j in range(m): z = zb + hb * j; f = lambda u, o, zz: M @ (u, -o, zz, 1); k.quad(f(-a, .02, z), f(a, .02, z), f(a, -.13, z + hb * 1.02), f(-a, -.13, z + hb * 1.02), "galvanized" if mat == "hvac" else mat, -6)
        for x in -a + np.arange(cells + 1) * w: u = np.clip(x, -a + .05, a - .05); k.box(u - .05, u + .05, -.045, .14, zb, body, mat, "BTD", -4, M=M)
    k.box(-a - e, a + e, -c - e, c + e, body, body + .07, mat, "", 4); zf = body + .07; k.door("R", 0, zb + .1, .75, min(1.7, body - zb - .2), mat, -8, window=False)
    for x in X:
        n = 12 if cells < 3 else 10; k.turn(x, 0, [(r * 1.12, zf - .01), (r * 1.0, zf + (h - zf) * .45), (r * 1.02, h)], n, mat, 6, soft=True); k.turn(x, 0, [(r * 1.02, h), (r * .95, h - .16)], n, mat, -6); k.cap(x, 0, h - .13, r * .96, n, "fan", -6, fan=True)
        k.box(x - w * .4, x + w * .4, -c + .06, -c + .06 + .5 * min(1, d / 3.6), zf - .01, zf + .2, "galvanized", "D", 0); k.box(x - w * .4, x + w * .4, c - .06 - .5 * min(1, d / 3.6), c - .06, zf - .01, zf + .2, "galvanized", "D", 0)
    if pipes:
        k.pipe([(-a - .35, c * .62, k.z0), (-a - .35, c * .62, zf + .42), (a - w * .5, c * .62, zf + .42)], .13, "insulation_white", 0, 8)
        for x in X: k.pipe([(x, c * .62, zf + .42), (x, -c + .3, zf + .42), (x, -c + .3, zf + .18)], .09, "insulation_white", 4, 5) if d < 2.4 * r else k.pipe([(x, c * .62, zf + .42), (x, c * .62, zf + .18)], .09, "insulation_white", 4, 5)
    if rail: k.rail([(-a, -c, zf), (a, -c, zf), (a, c, zf), (-a, c, zf)], closed=True, post=2.2)
    if ladder: k.rungs("R", c * .72, .42, st - .1 if st > .3 else .1, zf + (1.05 if rail else .3), .16, step=.34)


# ---------------------------------------------------------------------------------------------- exhaust
def _plume(p): w = p["w"] or p["n"] * p["pitch"]; p["w"] = w; return p


@device("plume_fans", size=(5.4, 1.9, 5.0), fill=_plume, solid=lambda p: [(-p["w"] / 2, p["w"] / 2, -p["d"] / 2, p["d"] / 2, 0, p["h"] * .3), (-p["w"] / 2 + .3, p["w"] / 2 - .3, -.55, .55, p["h"] * .3, p["h"])])
def lab_exhaust(k, n=3, w=None, d=1.9, h=5.0, *, pitch=1.8, plenum=None, r=None, band="paint_white", mat="hvac"):
    """Laboratory exhaust: a row of n fans on one shared plenum, each with a nozzle and a bell-mouthed wind band that throws the plume high. h: to the rim of the wind bands."""
    a, c = w / 2, d / 2; k.a, k.c = a, c; zp = plenum or max(1.0, .27 * h); p = w / n; r = r or min(.52, .29 * p, .27 * d); X = -a + (np.arange(n) + .5) * p; m = 10 if k.near else 6; z1 = zp + .32; z2 = z1 + (h - z1) * .36; z3 = z1 + (h - z1) * .55; zb = z1 + (h - z1) * .5
    if k.near:
        k.box(-a + .08, a - .08, -c + .08, c - .08, k.z0, .22, "galvanized", "DT", -12); k.box(-a, a, -c, c, .2, zp - .05, mat, "T"); k.box(-a - .03, a + .03, -c - .03, c + .03, zp - .05, zp, mat, "", 5); k.door("F", -a + .6, .35, .6, min(.8, zp - .5), mat, -6, window=False)
        for i in range(1, n): k.seam("F", -a + i * p, .24, zp - .07); k.seam("B", a - i * p, .24, zp - .07)
        k.wedge("L", -c * .7, c * .7, .35, zp - .15, .4, mat)
    else: k.box(-a, a, -c, c, k.z0, zp, mat, "D")
    for i, x in enumerate(X):
        t = int(k.r[i % 8] * 16 - 8); s = r * 1.15
        if k.near: k.box(x - s, x + s, -s, s, zp, zp + .2, "galvanized", "D", -8); k.turn(x, 0, [(s, zp + .2), (r, z1), (r, z2)], m, mat, t); k.turn(x, 0, [(r, z2), (r * .66, z3), (r * .66, zb + (h - zb) * .5)], m, mat, t + 3)
        else: k.turn(x, 0, [(r, zp), (r, z2), (r * .7, zb + .1)], m, mat, t)
        k.turn(x, 0, [(r * 1.55, zb), (r * 1.2, zb + (h - zb) * .28), (r * 1.12, h)] if k.near else [(r * 1.45, zb), (r * 1.12, h)], m, band, t, soft=True)
        if k.near: k.turn(x, 0, [(r * 1.12, h), (r * 1.05, h - .01), (r * 1.05, h - .5)], m, band, t - 26); k.cap(x, 0, h - .45, r * 1.06, m, "shadow_void"); k.turn(x, 0, [(r * 1.18, zb + (h - zb) * .28), (r * 1.5, zb)], m, "shadow_void"); k.box(x + r * .8, x + r * .8 + .42, -.2, .2, z1 + .1, z1 + .55, mat, "", -12)
        else: k.cap(x, 0, h - .08, r * 1.12, m, "shadow_void")


@device("stack", size=(.4, .4, 4.5), solid=lambda p: (-p["r"], p["r"], -p["r"], p["r"], 0, p["h"]))
def exhaust_stack(k, r=.2, h=4.5, *, guys=3, cone=True, base=None, mat="galvanized"):
    """Tall thin exhaust stack with bolted flanges, a nozzle at its mouth and guy wires. base: height of a square box (fan or damper) it stands on."""
    m = 8 if k.near else 5; z = base or 0.0; top = h - (.45 if cone else 0)
    if base: k.box(-r * 1.7, r * 1.7, -r * 1.7, r * 1.7, k.z0, base, "hvac", "D")
    if not k.near: k.turn(0, 0, [(r, k.z0 if not base else z), (r, top)] + ([(r * .7, h)] if cone else []), m, mat); k.cap(0, 0, h, r * (.7 if cone else 1), m, "shadow_void"); return
    k.turn(0, 0, [(r, z - .02), (r, top)] + ([(r * .7, h)] if cone else []), m, mat, 0); q = r * (.7 if cone else 1); qi = min(q * .93, q - .02) if q > .05 else q * .6; k.turn(0, 0, [(q, h), (qi, h - .01), (qi, h - .2)], m, mat, -20); k.cap(0, 0, h - .2, qi, m, "shadow_void")
    if not base: k.turn(0, 0, [(r * 2.0, k.z0), (r * 1.04, .28)], m, "galvanized", -18)
    k.turn(0, 0, [(r + .035, top * .5 - .025), (r + .035, top * .5 + .02), (r, top * .5 + .021)], m, mat, -10)
    for i in range(guys): b = (i / guys + k.r[5] * .3) * 2 * np.pi; o = np.array([np.cos(b), np.sin(b)]); q = h * .42; k.bar((*o * r, top * .74), (*o * q, .02), .016, "sign_dark", 40); k.box(o[0] * q - .07, o[0] * q + .07, o[1] * q - .07, o[1] * q + .07, k.z0, .05, "galvanized", "D")


@device("blower", size=(1.7, 1.2, 1.7))
def blower(k, w=1.7, d=1.2, h=1.7, *, stand=.25, flip=False, mat="hvac"):
    """Centrifugal exhaust fan (utility set): snail-shaped housing blowing up at its right side, motor under a cover at the front, round inlet behind, on a steel frame."""
    k.mirror = flip; stand = min(stand, h * .3); a, c = w / 2, d / 2; k.a, k.c = a, c; R = min((h - stand) * .4, w * .36); xc, zc = -a + R * 1.02, stand + R * 1.0; y0, y1 = -c + d * .36, c - d * .1
    th = np.radians(np.linspace(0, 270, 9 if k.near else 5)); g = R * (1.0 - .3 * np.linspace(0, 1, len(th))); ring = [(xc + np.sin(t) * q * -1, zc - np.cos(t) * q) for t, q in zip(th, g)]  # clockwise from the lowest point, seen from the front
    ring = [(xc + R * 1.05, zc)] + [ring[0]] + ring[1:]; xr = xc + R * 1.05; q = np.array(ring[::-1] + [(xc + R * .35, h - .12), (xr, h - .12)]); q = np.array([(xc + R * .9, zc - R * .42)] + ring[1:-1] + [(xc + R * .28, zc + R * .62), (xc + R * .28, h - .1), (xr, h - .1), (xr, zc - R * .1)])[::-1]
    ar = (np.roll(q[:, 0], -1) * q[:, 1] - np.roll(q[:, 1], -1) * q[:, 0]).sum(); q = q if ar < 0 else q[::-1]; n = len(q)
    from .mesh import earcut2
    T = earcut2([q]); f = np.c_[q[:, 0], np.full(n, y0), q[:, 1]]; b = np.c_[q[:, 0], np.full(n, y1), q[:, 1]]; k.add(f, (0, -1.0, 0), q, T, mat, 2); k.add(b, (0, 1.0, 0), q, T[:, ::-1], mat, -4)
    for i in range(n):
        j = (i + 1) % n
        if not (abs(q[i, 1] - (h - .1)) < 1e-6 and abs(q[j, 1] - (h - .1)) < 1e-6): k.quad(f[j], f[i], b[i], b[j], mat, -2)
    k.quad((xc + R * .28, y0, h - .1), (xr, y0, h - .1), (xr, y1, h - .1), (xc + R * .28, y1, h - .1), "shadow_void")
    if not k.near: k.box(-a * .8, min(a * .5, xr), -c, y0, stand, min(stand + .75, zc + R * .5), mat, "BD", -8); k.legs(a * .9, c * .7, stand); return
    x0 = xc + R * .28; [k.box(*b, h - .14, h, mat, "D" if i > 1 else "D", 4) for i, b in enumerate(((x0 - .04, xr + .04, y0 - .04, y0 + .01), (x0 - .04, xr + .04, y1 - .01, y1 + .04), (x0 - .04, x0 + .01, y0 + .01, y1 - .01), (xr - .01, xr + .04, y0 + .01, y1 - .01)))]
    k.legs(a, c * .8, stand, beam=.12); k.box(-a, a, -c * .8, c * .8, stand - .005, stand + .04, "galvanized", "", -10); zm = min(zc + .32, zc + R * .7); k.box(xc - R * .5, min(xc + .75, a), -c, y0 - .02, stand + .04, zm, mat, "D", -8); k.seam("F", xc + .1, stand + .1, zm - .04); k.rect("F", xc - R * .4, xc + .02, zm - .3 * (zm - stand), zm - .06, .012, "louver")
    M = np.array([[1, 0, 0, xc], [0, 0, 1, y1], [0, -1, 0, zc]], float)
    a_ = np.arange(11) * 2 * np.pi / 10; cs = np.c_[np.cos(a_), np.sin(a_)] * R * .62; P = np.vstack([np.c_[cs[:, 0] + xc, np.full(11, y1 - .01), cs[:, 1] + zc], np.c_[cs[:, 0] + xc, np.full(11, c + .12), cs[:, 1] + zc]]); j = np.arange(10); k.add(P, np.vstack([np.c_[cs[:, 0], np.zeros(11), cs[:, 1]]] * 2) / (R * .62), P[:, [0, 2]], np.vstack([np.c_[j, j + 1, j + 12], np.c_[j, j + 12, j + 11]])[:, ::-1], "galvanized"); k.poly(P[11:21][::-1], "shadow_void")


@device("mushroom", size=(.75, .75, .7))
def mushroom_fan(k, w=.75, h=.7, *, d=None, up=False, curb=.3, mat="galvanized"):
    """Roof exhaust fan with a spun aluminium hood on a square kerb, w = diameter of the hood. up: blows upward through an open drum with a screen (kitchens) instead of down under the hood."""
    r = w / 2; q = r * (.78 if up else .68); zc = min(curb, h * .5); n = 10 if k.near else 6; k.box(-q, q, -q, q, k.z0, zc, "galvanized" if k.near else mat, "D" if up else "DT", -10); p = np.pi / n
    if up:
        k.turn(0, 0, [(r * .66, zc - .01), (r * .78, zc + (h - zc) * .45), (r, h)] if k.near else [(r * .7, zc), (r, h)], n, mat, 0, phase=p); e = min(.05, (h - zc) * .16) if k.near else 0; ri = r * (.94 - .4 * e / (h - zc)); k.cap(0, 0, h - e, ri if k.near else r, n, "fan", 10, phase=p, fan=True)
        if k.near: k.turn(0, 0, [(r, h), (r * .95, h), (ri, h - e - .01)], n, mat, -8, phase=p)
        return
    z1 = zc + (h - zc) * .22; H = h - z1
    if k.near: k.box(-q - .04, q + .04, -q - .04, q + .04, zc - .05, zc + .01, mat, "", 0); k.turn(0, 0, [(q * .72, zc), (q * .72, z1 + .01)], n, "shadow_void", 30, phase=p); k.turn(0, 0, [(r, z1), (r * .97, z1 + H * .3), (r * .62, z1 + H * .8), (r * .3, h - .02), (0, h)], n, mat, 0, True, p); k.cap(0, 0, z1, r, n, "shadow_void", 20, True, p)
    else: k.turn(0, 0, [(r, zc - .02), (r * .55, h)], n, mat, 0, True, p); k.cap(0, 0, h, r * .55, n, mat, 5, phase=p)


@device("relief_vent", size=(1.2, 1.2, .8))
def relief_vent(k, w=1.2, d=1.2, h=.8, *, curb=.25, mat="hvac"):
    """Gravity ventilator: low square or long hood with louvred sides and a shallow hipped cap, for relief and intake air."""
    curb = min(curb, h * .45); a, c = w / 2, d / 2; k.a, k.c = a * .84, c * .84; z0, z1 = curb, h - min(.16, h * .2); e = 0.0; k.box(-a * .84, a * .84, -c * .84, c * .84, k.z0, z1, "galvanized", "DT", -10)
    if k.near:
        for q in "FBLR": s = (a if q in "FB" else c) * .84; k.rect(q, -s + .05, s - .05, z0 + .04, z1 - .03, .014, "louver", 20)
        k.box(-a, a, -c, c, z1 - .06, z1, mat, "T", 0)
    else:
        for q in "FBLR": s = (a if q in "FB" else c) * .84; k.rect(q, -s, s, z0, z1, .035, "louver", 20)
    x, y = max(a - min(a, c) * .9, 0), max(c - min(a, c) * .9, 0); t = [(-x, -y, h), (x, -y, h), (x, y, h), (-x, y, h)]; b = [(-a, -c, z1), (a, -c, z1), (a, c, z1), (-a, c, z1)]
    for i in range(4): j = (i + 1) % 4; same = np.allclose(t[i], t[j]); k.poly([b[i], b[j], t[j]] if same else [b[i], b[j], t[j], t[i]], mat, (3, 0, 5, -2)[i])
    if x > 0 and y > 0: k.quad(*t, mat)


@device("louver_house", size=(2.4, 1.8, 1.5))
def louver_house(k, w=2.4, d=1.8, h=1.5, *, curb=.3, mat="metal_panel_light"):
    """Penthouse of louvres over a shaft: storm louvres on all four sides between corner posts, flat lid that sticks out."""
    a, c = w / 2, d / 2; k.a, k.c = a, c; k.box(-a, a, -c, c, k.z0, curb, mat, "DT", -8)
    if not k.near: [k.rect(q, -(a if q in "FB" else c), a if q in "FB" else c, curb, h, 0, "louver", 14) for q in "FBLR"]; k.quad((-a - .06, -c - .06, h), (a + .06, -c - .06, h), (a + .06, c + .06, h), (-a - .06, c + .06, h), mat, 4); return
    k.box(-a + .05, a - .05, -c + .05, c - .05, curb - .01, h - .05, "louver", "DT", 14); k.box(-a - .08, a + .08, -c - .08, c + .08, h - .09, h, mat, "", 4)
    for sx in (-1, 1):
        for sy in (-1, 1): k.box(min(sx * a, sx * (a - .1)), max(sx * a, sx * (a - .1)), min(sy * c, sy * (c - .1)), max(sy * c, sy * (c - .1)), curb - .01, h - .08, mat, "DT")
    for q in "FB": n = int(w / 1.3); [k.box(u - .04, u + .04, 0, .06, curb - .01, h - .08, mat, "DTB", M=k.at(q)) for u in np.linspace(-a, a, n + 2)[1:-1]]


@device("turbine", size=(.4, .4, .6))
def turbine_vent(k, w=.4, h=.6, *, d=None, mat="galvanized"):
    """Turbine ventilator: a ball of curved vanes on a round neck, turned by the wind."""
    r = w / 2; z = h - w * .85; n = 10 if k.near else 6
    if k.near: _flash(k, r * .72, .12); k.turn(0, 0, [(r * .7, k.z0), (r * .7, z + .02)], n, "galvanized", -6)
    else: k.turn(0, 0, [(r * .7, k.z0), (r, z + (h - z) * .5), (r * .4, h)], n, mat, 0, True); k.cap(0, 0, h, r * .4, n, mat); return
    b = [(r * .74, z), (r, z + (h - z) * .32), (r, z + (h - z) * .66), (r * .5, h), (0, h + .01)]; k.turn(0, 0, b, n, mat, 0, False)
    for i in range(n): t = (i + .5) * 2 * np.pi / n; o = np.array([np.cos(t), np.sin(t)]); p = np.array([-o[1], o[0]]); q = r * np.cos(np.pi / n) + .008; k.quad((*(o * q - p * .02), z + (h - z) * .33), (*(o * q + p * .02), z + (h - z) * .33), (*(o * q + p * .02), z + (h - z) * .65), (*(o * q - p * .02), z + (h - z) * .65), "shadow_void")


def _flash(k, r, h, mat="galvanized", s=None):
    """Flashing of a pipe: a cone on a plate that lies on the roof, sloping with it."""
    gx, gy = k.slope; s = s or max(.16, r * 2.6); f = lambda x, y, z=0.0: (x, y, x * gx + y * gy + z)
    k.quad(f(-s, -s, .02), f(s, -s, .02), f(s, s, .02), f(-s, s, .02), mat, -14); n = 8; a = np.arange(n + 1) * 2 * np.pi / n; cs = np.c_[np.cos(a), np.sin(a)]; up = h + r * np.hypot(gx, gy)
    P = np.vstack([[f(x, y, .016) for x, y in cs * min(r * 1.9, s * .92)], np.c_[cs * r * 1.06, np.full(n + 1, up)]]); j = np.arange(n); N = np.vstack([np.c_[cs, np.full(n + 1, .5)]] * 2); k.add(P, N / np.linalg.norm(N, axis=1)[:, None], P[:, [0, 2]], np.vstack([np.c_[j, j + 1, j + n + 2], np.c_[j, j + n + 2, j + n + 1]]), mat, -20)


@device("vent_pipe", size=(.11, .11, .4))
def vent_pipe(k, r=.055, h=.4, *, mat="paint_grey"):
    """Plumbing vent with a lead boot; stands upright on a slope too, its flashing follows the roof."""
    n = 8 if k.near else 4; low = k.z0 - (r * 3 + .05) * np.hypot(*k.slope)
    if k.near: _flash(k, r, min(.16, h * .5)); k.turn(0, 0, [(r, low), (r, h)], n, mat); k.cap(0, 0, h, r, n, "shadow_void")
    else: k.turn(0, 0, [(r * 1.3, low), (r * 1.3, h)], n, mat); k.cap(0, 0, h, r * 1.3, n, "shadow_void")


@device("flue", size=(.35, .35, 1.3))
def flue(k, r=.13, h=1.3, *, cap="rain", mat="galvanized"):
    """Flue of a boiler or a water heater: round pipe with a storm collar. cap: 'rain' (cone hat), 'tee' (closed drum) or None."""
    n = 10 if k.near else 6; low = k.z0 - r * 3 * np.hypot(*k.slope); zt = h - (r * 1.3 if cap else 0)
    if k.near: _flash(k, r, .2); k.turn(0, 0, [(r * 1.5, .22), (r * 1.02, .3)], n, mat, -10)
    k.turn(0, 0, [(r, low), (r, zt)], n, mat); k.cap(0, 0, zt, r, n, "shadow_void")
    if cap == "rain":
        for i in range(3) if k.near else (): t = i * 2.094; k.bar((np.cos(t) * r, np.sin(t) * r, zt - .05), (np.cos(t) * r * 1.2, np.sin(t) * r * 1.2, zt + r * .7), .02, mat)
        k.turn(0, 0, [(r * 1.75, zt + r * .55), (r * .2, h), (0, h)] if k.near else [(r * 1.75, zt + r * .5), (0, h)], n, mat, 4)
        if k.near: k.cap(0, 0, zt + r * .56, r * 1.74, n, mat, -30, down=True)
    elif cap: k.turn(0, 0, [(r * 1.02, zt - .02), (r * 1.6, zt), (r * 1.6, h), (0, h + .02)], n, mat, 4)


@device("gooseneck", size=(.45, .9, .9))
def gooseneck(k, w=.45, d=.9, h=.9, *, round=False, curb=.2, mat="galvanized"):
    """Duct that rises from the roof and bends over so that rain stays out; its screened mouth looks down at the front. round: a pipe instead of a square duct."""
    curb = min(curb, h * .3); t = min(w, d * .45, (h - curb) * .42); y0 = d / 2 - t / 2; R = min((d - t) / 2, h - curb - .2 - t / 2); y1 = y0 - 2 * R; m = 6 if k.near else 2; a = np.linspace(0, np.pi, m + 1); zc = h - R - t / 2; low = max(zc - .18, curb + .06); p = [(0, y0, k.z0)] + [(0, (y0 + y1) / 2 + np.cos(b) * R, zc + np.sin(b) * R) for b in a] + [(0, y1, low)]
    if round: k.pipe(p, t / 2, mat, 0, 8 if k.near else 5)
    else: k.tube(p, [(-w / 2, -t / 2), (w / 2, -t / 2), (w / 2, t / 2), (-w / 2, t / 2)], mat, 0, True)
    q = t / 2 * (.95 if round else 1); x = q if round else w / 2; k.quad((-x, y1 + q, low + .01), (x, y1 + q, low + .01), (x, y1 - q, low + .01), (-x, y1 - q, low + .01), "shadow_void")
    if k.near: x = (t if round else w) / 2 + .06; k.box(-x, x, y0 - t / 2 - .06, y0 + t / 2 + .06, k.z0, curb, "galvanized", "D", -14)


def _dormer(p, s=None):
    """Depth of a dormer: its top runs back until it meets the slope. s: rise of the roof per metre toward the back."""
    s = max(p.get("rise") or .45 if s is None else s, .05); a = np.tan(np.radians(p["pitch"] if p["pitch"] is not None else 8.0 if p["shape"] == "shed" else 28.0)); w = p["w"] / 2
    if p["shape"] == "shed": a = min(a, s * .6); return a, p["h"] / (s - a), p["h"] / (s - a)
    return a, p["h"] / s, (p["h"] + w * a) / s


def _dormer_box(p): a, e, r = _dormer(p); return (-p["w"] / 2, p["w"] / 2, 0.0, min(r, 8.0), 0.0, p["h"] + (p["w"] / 2 * a if p["shape"] != "shed" else 0))


@device("dormer", size=(1.4, 3.0, 1.6), solid=_dormer_box)
def roof_dormer(k, w=1.4, h=1.2, *, shape="gable", pitch=None, front="window", wall="paint_white", mat="roof_tile", over=.12, cover=None, rise=None):
    """Dormer on a slope of tiles, slates or shingles. Its place is the middle of the foot of its front, and it looks down the slope by itself; h: height of the front up to the eave; how far it runs back follows
    from the slope. shape: gable, hip or shed. front: window, louver or solid. Low and small (shape shed, w 0.8, h 0.3, front louver, wall and mat galvanized) it is one of the vents of an attic. mat: the roofing of the slope."""
    s = max(k.slope[1], .05) if rise is None else rise; g, de, dr = _dormer(dict(w=w, h=h, shape=shape, pitch=pitch), s); a = w / 2; o = over; t = 0 if cover is None else int(cover) - k.tint; f = -.25; top = h + (a * g if shape != "shed" else 0)
    foot = lambda y: s * y; low = min(-.05, k.z0)
    if shape == "shed":
        k.quad((-a, 0, low), (a, 0, low), (a, 0, h), (-a, 0, h), wall)
        for q in (-1, 1): T = [(q * a, 0, low), (q * a, de, foot(de) - .02), (q * a, 0, h)]; k.poly(T if q > 0 else [T[0], T[2], T[1]], wall, -6)
        k.quad((-a - o, -o, h - o * g + .03), (a + o, -o, h - o * g + .03), (a + o, de + .08, h + (de + .08) * g + .03), (-a - o, de + .08, h + (de + .08) * g + .03), mat, t)
        if k.near: k.quad((-a - o, -o, h - o * g - .04), (a + o, -o, h - o * g - .04), (a + o, -o, h - o * g + .03), (-a - o, -o, h - o * g + .03), wall, 4); k.quad((-a - o, 0, h - .04), (a + o, 0, h - .04), (a + o, -o, h - o * g - .04), (-a - o, -o, h - o * g - .04), wall, -20)
    else:
        tip = [] if shape == "hip" else [(0, 0, top)]; k.poly([(-a, 0, low), (a, 0, low), (a, 0, h), *tip, (-a, 0, h)], wall); z = h - o * g; ye = max(z / s, .1)
        for q in (-1, 1):
            T = [(q * a, 0, low), (q * a, de, foot(de) - .02), (q * a, 0, h)]; k.poly(T if q > 0 else [T[0], T[2], T[1]], wall, -6)
            e0, e1, r1, r0 = (q * (a + o), -o, z + .03), (q * (a + o), ye + .06, z + .03), (0, dr + .06, top + .03), (0, -o if shape != "hip" else min(a, dr * .6) - o, top + .03); Q = [e0, e1, r1, r0]; k.poly(Q if q > 0 else Q[::-1], mat, t + (3 if q > 0 else -3))
            if k.near and shape != "hip": F = [(q * (a + o), -o, z - .06), (q * (a + o), -o, z + .03), (0, -o, top + .03), (0, -o, top - .08)]; k.poly(F if q > 0 else F[::-1], wall, 6); U = [(q * (a + o), -o, z - .06), (0, -o, top - .08), (0, 0, top - .08), (q * (a + o), 0, z - .06)]; k.poly(U if q > 0 else U[::-1], wall, -20)
        if shape == "hip": y = min(a, dr * .6) - o; k.poly([(-a - o, -o, z + .03), (a + o, -o, z + .03), (0, y, top + .03)], mat, t)
    b, c, z1 = a - min(.12, w * .12), min(.12, h * .15), h - min(.08, h * .12); M = "louver" if front == "louver" else "glass_dark"
    if front in ("louver", "window"):
        k.quad((-b, -.012, c), (b, -.012, c), (b, -.012, z1), (-b, -.012, z1), M, 0)
        if k.near:
            for x0, x1, y0, y1 in ((-b - .05, -b, c - .05, z1 + .05), (b, b + .05, c - .05, z1 + .05), (-b, b, c - .05, c), (-b, b, z1, z1 + .05)): k.box(x0, x1, -.035, .01, y0, y1, wall, "B", 5)
            if front == "window": k.box(-b, b, -.03, .01, (c + z1) / 2 - .02, (c + z1) / 2 + .02, wall, "BLR", 5); k.box(-.012, .012, -.022, .01, c, z1, wall, "BTD", 5)


@device("chimney", size=(1.0, .65, 1.6))
def roof_chimney(k, w=1.0, d=.65, h=1.6, *, pots=1, cap="limestone", mat="brick_red", step=True):
    """Chimney stack of brick or stone with a corbelled head, a cap and round clay pots. Its foot follows the slope by itself; h is measured where its middle stands."""
    a, c = w / 2, d / 2; low = k.z0 - (a * abs(k.slope[0]) + c * abs(k.slope[1])); z = h - (.28 if pots else 0); k.box(-a, a, -c, c, low, z - .12, mat, "DT")
    if k.near and step: k.box(-a - .04, a + .04, -c - .04, c + .04, z - .42, z - .3, mat, "", 5); k.box(-a - .05, a + .05, -c - .05, c + .05, z - .2, z - .11, mat, "T", 5)
    e = .07; k.box(-a - e, a + e, -c - e, c + e, z - .11, z, cap, "" if k.near else "D")
    for i in range(int(pots)):
        x = (i - (pots - 1) / 2) * min(.42, w / max(pots, 1)); r = min(.13, c * .5); n = 10 if k.near else 5; k.turn(x, 0, [(r, z), (r * .86, h - .05), (r * 1.08, h - .04), (r * 1.08, h)] if k.near else [(r, z), (r, h)], n, "terracotta_red", 0); k.cap(x, 0, h, r * (1.08 if k.near else 1), n, "shadow_void")


# ---------------------------------------------------------------------------------------------- ducts, pipes, wires
def _arc(path, R, m):
    """Round every corner of a path with an arc of m pieces."""
    q = [np.asarray(p, float) for p in path]; out = [q[0]]
    for a, b, c in zip(q[:-2], q[1:-1], q[2:]):
        u, v = a - b, c - b; lu, lv = np.linalg.norm(u), np.linalg.norm(v); u, v = u / lu, v / lv; an = np.arccos(np.clip(u @ v, -1, 1))
        if an > 3.05 or m < 1: out.append(b); continue
        t = min(R / np.tan(an / 2), .45 * lu, .45 * lv); Rr = t * np.tan(an / 2); w = u + v; ce = b + w / np.linalg.norm(w) * Rr / np.sin(an / 2); s, e = b + u * t - ce, b + v * t - ce; th = np.arccos(np.clip(s @ e / (np.linalg.norm(s) * np.linalg.norm(e)), -1, 1))
        out += [ce + (np.sin((1 - f) * th) * s + np.sin(f * th) * e) / np.sin(th) for f in np.linspace(0, 1, m + 1)]
    return np.array(out + [q[-1]])


def _stands(k, path, every, under, wide, first=.5):
    """Places along the level parts of a path where a support belongs: (x, y, height of the underside, direction, floor)."""
    out = []
    for a, b in zip(path[:-1], path[1:]) if every and every > 0 else ():
        a, b = np.asarray(a, float), np.asarray(b, float); v = b - a; L = np.linalg.norm(v)
        if L < .6 or abs(v[2]) > .35 * L: continue
        n = max(1, int(np.ceil((L - first) / every)))
        for t in np.linspace(min(first, L * .3), L - min(first, L * .3), n + 1 if L > 1.6 else 1): p = a + v / L * t; out.append((p[0], p[1], p[2] - under, v[:2] / np.hypot(*v[:2]), k.floor(p[0], p[1])))
    return out


def _path3(path, z): return np.array([(*p[:2], z if len(p) < 3 or p[2] is None else p[2]) for p in path], float)


def _duct_far(k, path, w, h, z=None, mat="galvanized", **_): p = _path3(path, (z if z is not None else .4 + h / 2)); k.tube(p, [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], mat, 0, True)


def _duct_solid(p):
    q = _path3(p["path"], p["z"] if p["z"] is not None else .4 + p["h"] / 2); out = []; f = p["w"] / 2
    for a, b in zip(q[:-1], q[1:]):
        if abs(a[0] - b[0]) < .3 or abs(a[1] - b[1]) < .3: lo, hi = np.minimum(a, b) - (f, f, p["h"] / 2), np.maximum(a, b) + (f, f, p["h"] / 2); out.append((lo[0], hi[0], lo[1], hi[1], max(lo[2], 0), hi[2]))
    return out


@device("duct", size=(.8, 0, .6), run=True, far=_duct_far, solid=_duct_solid)
def duct_run(k, path, w=.8, h=.6, *, z=None, round=False, mat="galvanized", flex=False, every=2.6, cap=(True, True)):
    """Air duct along points (x, y) or (x, y, height of its middle), w wide and h high (round: w = diameter), with flanged joints, steel stands and rounded elbows.
    z: height of the middle where a point gives none (default 0.4 m clear of the roof). mat: galvanized, insulation_white (jacketed) or paint_white. flex: a dark flexible sleeve at its first end."""
    rnd = round; h = w if rnd else h; z = .4 + h / 2 if z is None else z; q = _path3(path, z)
    for i, j in ((0, 1), (-1, -2)) if len(q) > 2 else ():  # an end piece shorter than the duct is wide cannot turn the corner
        v = q[i] - q[j]; L = np.linalg.norm(v); short = .62 * (h if abs(v[2]) > .5 * L or abs(q[j][2] - q[j + (1 if j == 1 else -1)][2]) > .1 else w)
        if 0 < L < short: q[i] = q[j] + v / L * short
    n = (10 if w > .35 else 8) if k.near else 5; p = _arc(q, w * .9, 3 if k.near else 1) if rnd else q
    ring = lambda e: [(-w / 2 - e, -h / 2 - e), (w / 2 + e, -h / 2 - e), (w / 2 + e, h / 2 + e), (-w / 2 - e, h / 2 + e)]
    if rnd: k.pipe(p, w / 2, mat, 0, n, cap)
    else: k.tube(p, ring(0), mat, 0, True, cap)
    if not k.near:
        for x, y, zz, v, f in _stands(k, q, every * 1.6, h / 2, w)[:4] if w > .7 else ():  # low ones as the dark gap under the duct, high ones as two legs
            e = w / 2 + .05
            for s0, s1 in ((-e, e),) if zz - f < .6 else ((-e, .09 - e), (e - .09, e)): k.both(*[(x + v[1] * s, y - v[0] * s, g) for s, g in ((s0, f), (s1, f), (s1, zz), (s0, zz))], *(("sign_dark", 60) if zz - f < .6 else ("galvanized", -40)))
        return
    if flex: a, b = q[0], q[1]; v = (b - a) / np.linalg.norm(b - a); (k.pipe([a + v * .08, a + v * .3], w / 2 + .02, "sign_dark", 50, n)) if rnd else k.tube([a + v * .08, a + v * .3], ring(.02), "sign_dark", 50, True)
    for a, b in zip(q[:-1], q[1:]):  # flanges
        L = np.linalg.norm(b - a); v = (b - a) / L; m = int((L - .5) / (1.5 if not rnd else 2.4))
        for t in (np.arange(m) + 1) * L / (m + 1) if m > 0 else (): c = a + v * t; k.pipe([c - v * .02, c + v * .02], w / 2 + .025, mat, -14, n) if rnd else k.tube([c - v * .02, c + v * .02], ring(.028), mat, -14, True)
    for x, y, zz, v, f in _stands(k, q, every, h / 2, w):
        o = np.array([v[1], -v[0]]) * (w / 2 + .05); [k.bar((x + s * o[0], y + s * o[1], f - .02), (x + s * o[0], y + s * o[1], zz + (.12 if not rnd else .02)), .05, "galvanized", -20) for s in (-1, 1)]; k.bar((x - o[0] * 1.1, y - o[1] * 1.1, zz - .03), (x + o[0] * 1.1, y + o[1] * 1.1, zz - .03), .05, "galvanized", -20, 4)


@device("pipes", size=(.2, 0, .45), run=True, solid=lambda p: [])
def pipe_run(k, path, r=.09, n=1, *, gap=None, z=.45, mat="insulation_white", every=2.6, valve=False, tail=True):
    """Pipes along the roof, n side by side: white insulation by default, elbows, blocks or strut stands under them. z: height of their middle. valve: a hand wheel near the start.
    Points: (x, y) or (x, y, z); a vertical piece is two points above each other."""
    gap = gap or r * 2 + .12; q = _path3(path, z); m = (8 if r > .07 else 6) if k.near else 3; flat = np.diff(q[:, :2], axis=0); L = np.hypot(*flat.T)
    d = [v / l if l > .05 else None for v, l in zip(flat, L)]; first = next((v for v in d if v is not None), np.array([1.0, 0])); d = [first if v is None else v for v in d]
    for i in range(len(d)):  # a vertical piece keeps the direction of its neighbour
        if L[i] <= .05: d[i] = d[i - 1] if i else d[min(1, len(d) - 1)]
    for i in range(n):
        o = (i - (n - 1) / 2) * gap; s = []
        for j in range(len(q)):
            a, b = d[max(j - 1, 0)], d[min(j, len(d) - 1)]; na, nb = np.array([a[1], -a[0]]), np.array([b[1], -b[0]]); mm = na + nb; mm = mm / max(np.linalg.norm(mm), 1e-6); s.append(q[j] + np.r_[mm * o / max(mm @ na, .3), 0])
        t = int((k.r[i % 8] - .5) * 18); k.pipe(_arc(s, r * 2.2, 2 if k.near and r > .05 else 0) if len(s) > 2 else s, r, mat, t, m, (tail, tail) if k.near or r > .07 else (False, False))
        if valve and k.near: v = (s[1] - s[0]) / np.linalg.norm(s[1] - s[0]); c = s[0] + v * .6; k.pipe([c - v * .1, c + v * .1], r * 1.35, "paint_charcoal", 20, 6, (True, True)); k.turn(c[0], c[1], [(.03, c[2] + r), (.03, c[2] + r + .2)], 4, "sign_dark"); k.cap(c[0], c[1], c[2] + r + .2, .11, 8, "paint_red"); k.cap(c[0], c[1], c[2] + r + .195, .11, 8, "paint_red", down=True)
    w = ((n - 1) * gap + 2 * r) / 2 + .1
    for x, y, zz, v, f in _stands(k, q, every, r, 0) if k.near else ():
        o = np.array([v[1], -v[0]]); M = np.array([[o[0], v[0], 0, x], [o[1], v[1], 0, y], [0, 0, 1, 0]])
        if zz - f < .3: k.box(-w, w, -.07, .07, f - .02, zz + .01, "sign_dark" if k.r[9] > .4 else "wood_weathered", "D", 40, M=M)
        else: k.box(-w, w, -.03, .03, zz - .05, zz + .005, "galvanized", "", -10, M=M); [k.bar((x + s * o[0] * (w - .04), y + s * o[1] * (w - .04), f - .02), (x + s * o[0] * (w - .04), y + s * o[1] * (w - .04), zz - .03), .045, "galvanized", -10) for s in (-1, 1)]


@device("gas_pipe", size=(.06, 0, .2), run=True, solid=lambda p: [])
def gas_pipe(k, path, r=.035, *, z=.2, every=2.4):
    """Yellow gas pipe on rubber blocks, with a shut-off cock at its last point."""
    q = _path3(path, z); k.pipe(q, r, "paint_safety_yellow", 0, 6 if k.near else 3, (True, True) if k.near else (False, False))
    for x, y, zz, v, f in _stands(k, q, every, r, 0) if k.near else (): M = np.array([[v[1], v[0], 0, x], [-v[0], v[1], 0, y], [0, 0, 1, 0]]); k.box(-.13, .13, -.06, .06, f - .02, zz + .01, "sign_dark", "D", 34, M=M)
    if k.near: e = q[-1]; k.box(e[0] - .05, e[0] + .05, e[1] - .05, e[1] + .05, e[2] - .05, e[2] + .06, "copper_brown", ""); k.box(e[0] - .015, e[0] + .015, e[1] - .02, e[1] + .14, e[2] + .06, e[2] + .075, "paint_safety_yellow", "")


@device("cable_tray", size=(.45, 0, .4), run=True, solid=lambda p: [])
def cable_tray(k, path, w=.45, *, z=.4, cables=True, every=2.4):
    """Ladder-type cable tray of galvanised steel on stands, with black cables lying in it."""
    q = _path3(path, z)
    if not k.near: k.tube(q, [(-w / 2, -.05), (w / 2, -.05), (w / 2, .05), (-w / 2, .05)], "galvanized", 0, True); return
    for s in (-1, 1): o = s * w / 2; k.tube(q, [(o - .012, -.05), (o + .012, -.05), (o + .012, .05), (o - .012, .05)], "galvanized", 0, True)
    for a, b in zip(q[:-1], q[1:]):
        L = np.linalg.norm(b - a); v = (b - a) / L
        if abs(v[2]) > .4: continue
        M = np.array([[v[1], v[0], 0, 0], [-v[0], v[1], 0, 0], [0, 0, 1, 0]])
        for t in np.arange(.2, L - .1, .45): p = a + v * t; M[:, 3] = p; k.box(-w / 2, w / 2, -.02, .02, -.045, -.02, "galvanized", "DLRFB", -8, M=M)
    if cables: k.tube(q, [(-w * .33, -.018), (w * .22, -.018), (w * .16, .022), (-w * .27, .022)], "sign_dark", 30, True)
    for x, y, zz, v, f in _stands(k, q, every, .05, w): [k.bar((x + s * v[1] * w * .45, y - s * v[0] * w * .45, f - .02), (x + s * v[1] * w * .45, y - s * v[0] * w * .45, zz), .04, "galvanized", -14) for s in (-1, 1)]


@device("electrical", size=(.8, .3, 1.5))
def electrical_box(k, w=.8, d=.3, h=1.5, *, legs=.45, doors=None, mat="paint_grey"):
    """Electrical cabinet on a strut frame: doors, handles, a warning label, conduits down into the roof. Small ones (w = 0.3, h = 1.1, legs = 0.6) are disconnect switches."""
    legs = min(legs, h * .55); a, c = w / 2, d / 2; k.a, k.c = a, c; n = doors or max(1, int(round(w / .7))); k.box(-a, a, -c, c, legs if k.near else 0, h, mat, "" if k.near else "D")
    if not k.near: return
    for i in range(n): u0, u1 = -a + i * w / n, -a + (i + 1) * w / n; k.plate("F", u0 + .02, u1 - .02, legs + .03, h - .03, .016, mat, 5); k.rect("F", u1 - .09, u1 - .06, (h + legs) / 2 - .06, (h + legs) / 2 + .08, .03, "sign_dark")
    k.rect("F", -a + .06, -a + .17, h - .2, h - .11, .03, "paint_safety_yellow")
    if w < .5: k.plate("R", -.04, .04, (h + legs) / 2, (h + legs) / 2 + .16, .05, "paint_red")
    for x in (-a + .05, a - .05): k.bar((x, c + .02, k.z0), (x, c + .02, h - .1), .042, "galvanized", 0, 4)
    for x in np.linspace(-a * .4, a * .4, 2): k.bar((x, 0, k.z0), (x, 0, legs + .01), .05, "galvanized")


# ---------------------------------------------------------------------------------------------- ways up, light from above
@device("hatch", size=(.9, 1.1, .35), lies=True)
def roof_hatch(k, w=.9, d=1.1, h=.35, *, rail=False, mat="galvanized"):
    """Roof hatch: insulated kerb, lid with a rounded edge, hold-open arm. rail: yellow safety rail with a gap at the front."""
    a, c = w / 2, d / 2; k.box(-a, a, -c, c, k.z0, h - .02, "roof_membrane" if k.near else mat, "DT", -10)
    if k.near:
        k.box(-a - .05, a + .05, -c - .05, c + .05, h - .06, h, mat, "", 0); e = .09; k.box(-a - .05 + e, a + .05 - e, -c - .05 + e, c + .05 - e, h, h + .03, mat, "D", 5); k.box(-.06, .06, -c - .08, -c - .04, h - .14, h - .03, "sign_dark", "B", 20)
        if rail:
            k.rail([(-a * .45, -c - .3, 0), (-a - .3, -c - .3, 0), (-a - .3, c + .3, 0), (a + .3, c + .3, 0), (a + .3, -c - .3, 0), (a * .45, -c - .3, 0)], post=1.9)
    else:
        k.quad((-a - .05, -c - .05, h), (a + .05, -c - .05, h), (a + .05, c + .05, h), (-a - .05, c + .05, h), mat, 5)
        if rail: k.rail([(-a - .3, -c - .3, 0), (-a - .3, c + .3, 0), (a + .3, c + .3, 0), (a + .3, -c - .3, 0)])


@device("skylight", size=(1.2, 1.2, .45), lies=True)
def dome_skylight(k, w=1.2, d=1.2, h=.45, *, n=(1, 1), gap=.5, shape="dome", glass="glass_frosted", frame="hvac"):
    """Skylight of plastic or glass on a kerb. shape: 'dome', 'pyramid', 'flat' or 'ridge' (long gable, along x). n: number in a row along x and along y, `gap` apart; w, d = one of them. glass: glass_frosted is greyish like old plastic; paint_white for the white domes, glass_dark for tinted ones."""
    nx, ny = n
    for i in range(nx):
        for j in range(ny): _light(k, (i - (nx - 1) / 2) * (w + gap), (j - (ny - 1) / 2) * (d + gap), w / 2, d / 2, h, shape, glass, frame)


def _light(k, x, y, a, c, h, kind, glass, frame):
    rise = {"dome": .32 * min(a, c) + .05, "pyramid": .62 * min(a, c), "flat": .02, "ridge": .6 * c}[kind]; z = max(h - rise, .12); f = lambda u, v, zz: (x + u, y + v, zz)
    k.box(x - a, x + a, y - c, y + c, k.z0, z, frame if not k.near else "roof_membrane", "DT", -8)
    if k.near: k.box(x - a - .03, x + a + .03, y - c - .03, y + c + .03, z - .06, z, frame, "", 0)
    a, c = a - .02, c - .02; z = z + (.006 if k.near else 0)
    if kind == "flat": k.quad(f(-a, -c, z + .02), f(a, -c, z + .02), f(a, c, z + .02), f(-a, c, z + .02), glass, 0); return
    if kind == "pyramid" or (kind == "dome" and not k.near):
        for p, q in (((-a, -c), (a, -c)), ((a, -c), (a, c)), ((a, c), (-a, c)), ((-a, c), (-a, -c))): k.poly([f(*p, z), f(*q, z), f(0, 0, z + rise)], glass)
        if k.near: [k.bar(f(*p, z + .01), f(0, 0, z + rise + .015), .05, frame) for p in ((-a, -c), (a, -c), (a, c), (-a, c))]
        return
    if kind == "ridge":
        k.quad(f(-a, -c, z), f(a, -c, z), f(a, 0, z + rise), f(-a, 0, z + rise), glass); k.quad(f(a, c, z), f(-a, c, z), f(-a, 0, z + rise), f(a, 0, z + rise), glass); k.poly([f(a, -c, z), f(a, c, z), f(a, 0, z + rise)], glass); k.poly([f(-a, c, z), f(-a, -c, z), f(-a, 0, z + rise)], glass)
        for u in np.linspace(-a, a, max(2, int(2 * a / .9) + 1)) if k.near else (): k.bar(f(u, -c, z + .01), f(u, 0, z + rise + .012), .05, frame); k.bar(f(u, c, z + .01), f(u, 0, z + rise + .012), .05, frame)
        k.bar(f(-a, 0, z + rise + .01), f(a, 0, z + rise + .01), .07, frame); return
    g = [(1, 0.0), (.8, .62), (.42, .93), (0, 1.0)]; m = 3; V, N, T, I = [], [], [], []; s = np.linspace(-1, 1, 5); G = np.array([[(u, v) for v in s] for u in s]); H = (1 - np.abs(G[..., 0]) ** 2.6) * (1 - np.abs(G[..., 1]) ** 2.6); P = np.dstack([x + G[..., 0] * a, y + G[..., 1] * c, z + H * rise])
    E1, E2 = np.gradient(P, axis=0), np.gradient(P, axis=1); N = np.cross(E1, E2); N /= np.linalg.norm(N, axis=2)[..., None]; q = np.arange(25).reshape(5, 5); a0, a1, a2, a3 = q[:-1, :-1].ravel(), q[1:, :-1].ravel(), q[1:, 1:].ravel(), q[:-1, 1:].ravel(); k.add(P.reshape(-1, 3), N.reshape(-1, 3), P.reshape(-1, 3)[:, :2], np.vstack([np.c_[a0, a1, a2], np.c_[a0, a2, a3]]), glass)


@device("smoke_vent", size=(1.25, 2.5, .45), lies=True)
def smoke_vent(k, w=1.25, d=2.5, h=.45, *, mat="galvanized"):
    """Smoke vent: kerb with two lids side by side and a gutter between them."""
    a, c = w / 2, d / 2; k.box(-a, a, -c, c, k.z0, h - .07, mat, "DT", -14)
    if not k.near: k.quad((-a - .05, -c - .05, h), (a + .05, -c - .05, h), (a + .05, c + .05, h), (-a - .05, c + .05, h), mat, 4); k.quad((-a, -.05, h + .04), (a, -.05, h + .04), (a, .05, h + .04), (-a, .05, h + .04), "sign_dark", 30); return
    for s in (-1, 1): y0, y1 = sorted((s * .03, s * (c + .05))); k.box(-a - .05, a + .05, y0, y1, h - .1, h, mat, "", s * 3); k.box(-a + .1, a - .1, y0 + .12, y1 - .12, h, h + .025, mat, "D", 6); k.box(-.09, .09, *sorted((s * (c + .05), s * (c + .09))), h - .13, h - .03, "sign_dark", "", 20)


@device("bulkhead", size=(3.0, 4.0, 2.8))
def bulkhead(k, w=3.0, d=4.0, h=2.8, *, mat="stucco_grey", top="roof_membrane", door="F", louver="R", coping="aluminium"):
    """Small house on a roof for a stair or a lift machine: walls, low metal edge, steel door with a lamp on side `door`, louvre on side `louver` (F, B, L, R or None)."""
    a, c = w / 2, d / 2; k.a, k.c = a, c; k.box(-a, a, -c, c, k.z0, h - .1, mat, "D", 0, top); e = .06
    if not k.near:
        k.box(-a - e, a + e, -c - e, c + e, h - .16, h, coping, "DT"); k.quad((-a - e, -c - e, h), (a + e, -c - e, h), (a + e, c + e, h), (-a - e, c + e, h), top)
        if door: ud = -(a if door in "FB" else c) * .5 if louver == door and (a if door in "FB" else c) > 1.3 else 0.0; k.rect(door, ud - .5, ud + .5, .05, min(2.15, h - .3), .05, "paint_grey", -20)
        return
    for x0, x1, y0, y1 in ((-a - e, a + e, -c - e, -c + .1), (-a - e, a + e, c - .1, c + e), (-a - e, -a + .1, -c + .1, c - .1), (a - .1, a + e, -c + .1, c - .1)): k.box(x0, x1, y0, y1, h - .16, h, coping, "")
    s = (a if (louver or "F") in "FB" else c); u0, u1 = -s * .6, s * .6; both = door and louver == door
    if door: ud = -(a if door in "FB" else c) * .5 if both and s > 1.3 else 0.0; _door(k, door, ud, h=min(2.1, h - .4), lamp=h > 2.72); u0 = max(u0, ud + .75) if both else u0
    if louver and u1 - u0 > .4: k.plate(louver, u0, u1, h * .45, h - .4, .05, coping, -6); k.rect(louver, u0 + .06, u1 - .06, h * .45 + .06, h - .46, .064, "louver", 14)


def _door(k, side, u, w=.95, h=2.1, mat="paint_grey", lamp=True):
    k.plate(side, u - w / 2 - .06, u + w / 2 + .06, .1, h + .16, .03, mat, -14); k.plate(side, u - w / 2, u + w / 2, .12, h + .1, .05, mat, 0); k.rect(side, u + w / 2 - .14, u + w / 2 - .09, 1.05, 1.2, .066, "sign_dark"); k.box(u - w / 2 - .1, u + w / 2 + .1, -.35, .01, k.z0, .1, "step_concrete", "BD", M=k.at(side))
    if lamp: k.plate(side, u - .14, u + .14, h + .3, h + .48, .12, "bronze_dark"); k.rect(side, u - .11, u + .11, h + .32, h + .43, .134, "lamp_glow")


@device("roof_door", size=(1.0, .1, 2.2), wall=True, solid=lambda p: [])
def roof_door(k, w=.95, h=2.1, *, lamp=True, mat="paint_grey"):
    """Steel door with a frame, a sill and a lamp above it, for the wall of a penthouse: origin in the wall face at the foot of the door, front = -y."""
    k.a = k.c = 0.0
    if k.near: _door(k, "F", 0, w, h, mat, lamp)
    else: k.rect("F", -w / 2 - .05, w / 2 + .05, .1, h + .1, .05, mat, -14)


def _ladder_size(p): return (-.4, .4, -.75, 0, 0, p["h"])


@device("ladder", size=(.45, .75, 4.0), wall=True, solid=lambda p: [])
def caged_ladder(k, h=4.0, w=.45, *, cage=None, off=.2, above=1.07, mat="galvanized"):
    """Fixed ladder on a wall from z = 0 to h, rails running `above` higher; a cage from 2.2 m on when it is higher than 4 m (cage = True or False decides it). Origin in the wall face, front = -y."""
    k.a = k.c = 0.0; cage = h > 4 if cage is None else cage; top = h + above; k.rungs("F", 0, w, 0, top, off, mat, step=.3)
    if k.near:
        for z in np.arange(.6, h, 2.0): [k.box(s * w / 2 - .02, s * w / 2 + .02, -off, .01, z, z + .05, mat, "FB") for s in (-1, 1)]
    if not cage: return
    m = 6 if k.near else 3; t = np.linspace(np.pi, 2 * np.pi, m + 1); R = .37; arc = np.c_[np.cos(t) * R, np.sin(t) * (.68 - off) - off]
    for z in np.linspace(2.2, top, max(2, int((top - 2.2) / (1.2 if k.near else 2.4)) + 1)):  # hoops, seen from both sides
        for s in (1, -1): P = np.vstack([np.c_[arc, np.full(m + 1, z)], np.c_[arc, np.full(m + 1, z + .06)]]); j = np.arange(m); I = np.vstack([np.c_[j, j + 1, j + m + 2], np.c_[j, j + m + 2, j + m + 1]]); N = np.c_[np.cos(t), np.sin(t), 0 * t]; k.add(P, np.vstack([N, N]) * s, P[:, [0, 2]], I[:, ::s], mat)
    for i in (range(0, m + 1, 1) if k.near else (1, 2)): k.bar((*arc[i], 2.2), (*arc[i], top), .035, mat)


@device("crossover", size=(.8, 2.6, 1.1))
def crossover(k, w=.8, d=2.6, h=1.1, *, mat="galvanized", rail="paint_safety_yellow"):
    """Steps over a pipe or a parapet: stairs up and down along y with a grating on top at height h, rails on both sides."""
    a, c = w / 2, d / 2; n = max(3, int(round(h / .23))); run = min(.24, (c - .35) / n); y1 = c - n * run
    k.box(-a, a, -y1, y1, h - .06, h, mat, "" if k.near else "DLR", 0, "grating")
    for s in (-1, 1):
        if k.near:
            for i in range(1, n): z, y = h - i * h / n, s * (y1 + i * run - run / 2); k.box(-a + .03, a - .03, y - .13, y + .13, z - .035, z, mat, "D", 0, "grating")
            for x in (-a, a): k.bar((x, s * y1, h - .05), (x, s * c, .05), .05, mat, -8, 4, .16)
        else: q = [(-a, s * c, .02), (a, s * c, .02), (a, s * y1, h - .02), (-a, s * y1, h - .02)]; k.both(*(q if s < 0 else q[::-1]), "grating", 0, -30)
        for x in (-a, a):
            q = [(x, s * c, .95), (x, s * y1, h + 1.0)]; k.bar(*q, .045, rail)
            if k.near: k.bar((x, s * c, k.z0), (x, s * c, .95), .045, rail); k.bar((x, s * y1, k.z0), (x, s * y1, h + 1.0), .045, rail)
    for x in (-a, a): k.bar((x, -y1, h + 1.0), (x, y1, h + 1.0), .045, rail)


@device("walkway", size=(.76, 0, .02), run=True, solid=lambda p: [])
def walkway(k, path, w=.76, *, mat="roof_walkpad"):
    """Strip of walkway pads on the membrane along points (x, y); two pads wide with w = 1.52."""
    q = np.asarray([p[:2] for p in path], float); z = .02 if k.near else FAR_UP
    for a, b in zip(q[:-1], q[1:]):
        L = np.hypot(*(b - a)); v = (b - a) / L; o = np.array([v[1], -v[0]]) * w / 2; e = v * (w / 2 if a is not q[0] else 0); s = a + (v * w / 2 if not np.allclose(a, q[0]) else 0); f = b + (v * w / 2 if not np.allclose(b, q[-1]) else 0); L = np.hypot(*(f - s)); fl = k.floor(*(s + f) / 2)
        P = [(*(s + o), fl + z), (*(f + o), fl + z), (*(f - o), fl + z), (*(s - o), fl + z)]; k.quad(*P, mat, 0, np.array([[w, 0], [w, L], [0, L], [0, 0]]))
        if k.near:
            for p, r in ((0, 1), (2, 3)): k.quad((*P[p][:2], fl - .01), (*P[r][:2], fl - .01), P[r], P[p], mat, -20)


@device("guard_rail", size=(0, 0, 1.07), run=True, solid=lambda p: [])
def guard_rail(k, path, h=1.07, *, mat="paint_safety_yellow", feet=True, closed=False, post=2.4):
    """Free-standing guard rail along points (x, y): two pipes on posts, each on a heavy round foot."""
    q = [(*p[:2], 0.0) for p in path]; k.rail(q, h, mat, post=post, closed=closed)
    if feet and k.near:
        q = q + ([q[0]] if closed else [])
        for a, b in zip(q[:-1], q[1:]): a, b = np.array(a), np.array(b); n = max(1, int(round(np.linalg.norm(b - a) / post))); [k.turn(*(a + (b - a) * i / n)[:2], [(.2, k.z0), (.19, .05), (.03, .07)], 6, "sign_dark", 30) for i in range(n + (0 if closed else 1))]


@device("anchor", size=(.3, .3, .45))
def fall_anchor(k, h=.45, *, w=.3, d=.3):
    """Anchor post for a safety line: flashed foot, round post, forged ring."""
    if not k.near: k.turn(0, 0, [(.07, k.z0), (.05, h + .1)], 3, "galvanized"); return
    k.turn(0, 0, [(.15, k.z0), (.13, .05), (.05, .22)], 7, "roof_membrane", -12); k.turn(0, 0, [(.045, .2), (.045, h), (0, h + .01)], 7, "galvanized"); k.box(-.012, .012, -.055, .055, h, h + .1, "paint_safety_yellow", "D")


@device("lightning", size=(.02, 0, .35), run=True, solid=lambda p: [])
def lightning_rods(k, path, h=.35, *, step=6.5, z=0.0, closed=False):
    """Lightning protection: pointed rods every `step` metres along points (x, y) with a bare conductor lying between them. z: height of the surface it runs on (top of a parapet)."""
    q = _path3(path, z); q = np.vstack([q, q[:1]]) if closed else q; S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; n = max(1, int(round(S[-1] / step)))
    if k.near: [k.quad(*[p + o for p, o in zip((a, b, b, a), (e, e, -e, -e))], "aluminium", -20) for a, b in zip(q[:-1] + (0, 0, .014), q[1:] + (0, 0, .014)) for v in [(b - a) / max(np.linalg.norm(b - a), 1e-6)] for e in [np.array([v[1], -v[0], 0]) * .014]]
    for t in np.linspace(0, S[-1], n + 1)[: -1 if closed else None]:
        p = np.array([np.interp(t, S, q[:, i]) for i in range(3)])
        if k.near: k.box(p[0] - .05, p[0] + .05, p[1] - .05, p[1] + .05, p[2] - .01, p[2] + .03, "aluminium", "D"); k.turn(p[0], p[1], [(.012, p[2]), (.012, p[2] + h * .9), (0, p[2] + h)], 4, "aluminium")


# ---------------------------------------------------------------------------------------------- aerials
@device("whip", size=(.06, .06, 3.0), solid=lambda p: [])
def whip_antenna(k, h=3.0, *, w=.05, d=.05, foot=True):
    """Thin white rod aerial on a short steel post."""
    if k.near: k.box(-.12, .12, -.12, .12, k.z0, .04, "galvanized", "D") if foot else None; k.turn(0, 0, [(.035, 0), (.035, h * .3)], 6, "galvanized"); k.turn(0, 0, [(.022, h * .3), (.014, h)], 5, "paint_white"); k.cap(0, 0, h, .014, 5, "paint_white")
    else: k.turn(0, 0, [(.03, k.z0), (.02, h)], 3, "paint_white")


@device("antennas", size=(1.6, 1.6, 3.0), solid=lambda p: (-.5, .5, -.5, .5, 0, p["h"]))
def panel_antennas(k, h=3.0, n=3, *, w=1.6, d=1.6, size=1.4, mat="paint_ivory"):
    """Mobile phone aerials: n tall flat panels round a steel mast on a ballasted frame, with radio boxes behind them."""
    R = w / 2 - .12; k.turn(0, 0, [(.06, k.z0), (.06, h)], 6 if k.near else 3, "galvanized")
    if k.near: k.cap(0, 0, h, .06, 6, "galvanized"); [k.box(-.75, .75, s * .5 - .1, s * .5 + .1, k.z0, .2, "step_concrete", "D") for s in (-1, 1)]; [k.bar((x, -.7, .24), (x, .7, .24), .07, "galvanized", 0, 4) for x in (-.4, .4)]; [k.bar((np.cos(t) * .6, np.sin(t) * .6, .25), (0, 0, h * .55), .045, "galvanized") for t in (.8, 2.9, 5.0)]
    for i in range(n):
        t = i * 2 * np.pi / n + .5; o = np.array([np.cos(t), np.sin(t)]); M = np.array([[-o[1], -o[0], 0, o[0] * R], [o[0], -o[1], 0, o[1] * R], [0, 0, 1, h - size - .05]]); k.box(-.15, .15, -.06, .06, 0, size, mat, "" if k.near else "D", int(k.r[i] * 10), M=M)
        for z in (.25, size - .25) if k.near else (size * .5,): k.bar((0, 0, h - size - .05 + z), (*o * (R - .05), h - size - .05 + z), .04, "galvanized")
        if k.near: k.box(-.13, .13, .1, .26, .35, .85, "paint_grey", "", 10, M=M)


def _dish(p): r = p["w"] / 2; p["h"] = p["h"] or r * np.sin(np.radians(90 - p["up"])) * 2 + max(.35, r * .5); return p


@device("dish", size=(1.8, 1.8, 2.0), fill=_dish, solid=lambda p: (-p["w"] * .4, p["w"] * .4, -p["w"] * .4, p["w"] * .4, 0, p["h"]))
def satellite_dish(k, w=1.8, h=None, *, d=None, up=45.0, mesh=False, mat="paint_ivory"):
    """Satellite dish of diameter w that looks toward -y, `up` degrees above the horizon, on a pipe with a ballasted frame; turn it with rot (toward the south here)."""
    r = w / 2; n = 12 if k.near else 8; b = np.radians(up); zc = h - r * np.cos(b); ax = np.array([0, -np.cos(b), np.sin(b)]); u = np.array([1.0, 0, 0]); v = np.cross(ax, u); f = r * .75; t = np.arange(n + 1) * 2 * np.pi / n; C = np.array([0, 0, zc])
    rings = [(0.0, 0.0), (.55, .55 ** 2 * r / (4 * .75)), (1.0, r / (4 * .75))] if k.near else [(0.0, 0.0), (1.0, r / 3.0)]
    pt = lambda q, z: C + (np.cos(t)[:, None] * u + np.sin(t)[:, None] * v) * q * r + ax * (z - .12 * r)
    for s in (1, -1):
        for (q0, z0), (q1, z1) in zip(rings[:-1], rings[1:]):
            A, B = pt(q0, z0 - (0 if s > 0 else .02)), pt(q1, z1 - (0 if s > 0 else .02)); g = lambda q: (ax - (np.cos(t)[:, None] * u + np.sin(t)[:, None] * v) * q * r / (2 * f)) * s; N = np.vstack([g(q0), g(q1)]); j = np.arange(n); I = np.vstack([np.c_[j, j + n + 1, j + n + 2]] + ([np.c_[j, j + n + 2, j + 1]] if q0 else [])); k.add(np.vstack([A, B]), N / np.linalg.norm(N, axis=1)[:, None], np.vstack([A, B])[:, :2], I if s > 0 else I[:, ::-1], mat, 0 if s > 0 else -16)
    F = C + ax * (f - .1 * r); rim = pt(1.0, rings[-1][1]); k.turn(0, .1 * r, [(.06, k.z0), (.06, zc - r * (.12 - .1 * np.cos(b)) / np.sin(b) - .05)], 6 if k.near else 3, "galvanized")
    if k.near: [k.bar(rim[i], F, .03, "galvanized") for i in (1, n // 3 + 1, 2 * n // 3 + 1)]; k.bar(F - ax * .1, F + ax * .08, .13, "paint_white", 0, 6, ends=(True, True)); [k.box(-r * .7, r * .7, s * r * .5 - .1, s * r * .5 + .1, k.z0, .18, "step_concrete", "D") for s in (-1, 1)]; [k.bar((x, -r * .6, .21), (x, r * .6, .21), .07, "galvanized", 0, 4) for x in (-r * .35, r * .35)]


@device("roof_camera", size=(.3, .3, 1.6), solid=lambda p: [])
def roof_camera(k, h=1.6, *, w=.3, d=.3):
    """Turning camera dome on an arm at the edge of a roof."""
    k.turn(0, 0, [(.04, k.z0), (.04, h)], 6 if k.near else 3, "paint_white")
    if k.near: k.bar((0, 0, h - .05), (0, -.45, h + .05), .05, "paint_white"); k.turn(0, -.45, [(0, h - .27), (.09, h - .2), (.1, h - .12)], 8, "glass_dark", 0, True); k.turn(0, -.45, [(.11, h - .12), (.1, h), (.03, h + .05)], 8, "paint_white"); k.cap(0, -.45, h + .05, .03, 8, "paint_white")


@device("davit", size=(.4, 1.6, 2.4), solid=lambda p: (-.2, .2, -.2, .2, 0, p["h"]))
def davit(k, h=2.4, d=1.6, *, w=.4, arm=True, mat="paint_safety_yellow"):
    """Davit for window washers: a socket on the roof and, with arm, the mast and the boom that reaches out over the edge toward -y."""
    n = 8 if k.near else 4; k.turn(0, 0, [(.12, k.z0), (.12, .55)], n, "galvanized"); k.cap(0, 0, .55, .12, n, "galvanized")
    if k.near: k.box(-.2, .2, -.2, .2, k.z0, .04, "galvanized", "D")
    if arm: k.turn(0, 0, [(.07, .5), (.06, h - .1)], n, mat); k.bar((0, .25, h - .1), (0, -d, h), .1, mat, 0, 4, .14, (True, True)); k.bar((0, 0, h * .62), (0, -d * .5, h - .07), .06, mat)


# ---------------------------------------------------------------------------------------------- screens and platforms
def _screen_solid(p):
    q = [np.asarray(v[:2], float) for v in p["path"]]; q = q + ([q[0]] if p["closed"] else []); out = []
    for a, b in zip(q[:-1], q[1:]):
        if min(abs(a - b)) < .3: lo, hi = np.minimum(a, b) - .06, np.maximum(a, b) + .06; out.append((lo[0], hi[0], lo[1], hi[1], 0, p["h"]))
    return out


def _screen_far(k, path, h=2.4, *, closed=False, mat="louver", z=0.0, **_):
    q = [np.asarray(v[:2], float) for v in path]; q = q + ([q[0]] if closed else [])
    for a, b in zip(q[:-1], q[1:]): P = [(*a, z), (*b, z), (*b, h), (*a, h)]; k.quad(*P, mat); k.quad(*P[::-1], mat, -10)


@device("screen", size=(0, 0, 2.4), run=True, solid=_screen_solid, far=_screen_far)
def equipment_screen(k, path, h=2.4, *, closed=False, mat="louver", z=.25, frame="galvanized", bay=2.4, brace=True, cap="aluminium"):
    """Screen round machines along points (x, y), going counter-clockwise round them so that its good side looks outward: panels of `mat` (louver, metal_ribbed, metal_panel_light...)
    from z to h, a cap on top, and behind them steel posts with braces down to the roof."""
    q = [np.asarray(v[:2], float) for v in path]; q = q + ([q[0]] if closed else []); th = .05
    for i, (a, b) in enumerate(zip(q[:-1], q[1:])):
        L = np.hypot(*(b - a)); v = (b - a) / L; n = np.array([v[1], -v[0]]); f = lambda p, o, zz: (*(p + n * o), zz); uv = np.array([[0, z], [L, z], [L, h], [0, h]])
        k.quad(f(a, th, z), f(b, th, z), f(b, th, h - .05), f(a, th, h - .05), mat, 0, uv); k.quad(f(b, 0, z), f(a, 0, z), f(a, 0, h - .05), f(b, 0, h - .05), mat if mat != "louver" else "louver", -16, uv[:, :])
        M = np.array([[v[0], -n[0], 0, a[0]], [v[1], -n[1], 0, a[1]], [0, 0, 1, 0]], float); k.box(0, L, -th - .02, .03, h - .06, h, cap, "" if k.near else "DLR", M=M)
        if k.near: k.box(0, L, -th, 0, z - .03, z, cap, "", -8, M=M); m = max(1, int(round(L / bay)))
        if k.near:
            for j in range(m + 1):
                p = a + v * np.clip(L * j / m, .06, L - .06); s = np.array([[v[0], -n[0], 0, p[0]], [v[1], -n[1], 0, p[1]], [0, 0, 1, 0]], float); k.box(-.04, .04, .005, .09, k.z0, h - .1, frame, "DT", -12, M=s)
                if brace and h > 1.3 and 0 < j < m or (brace and m < 2 and j == 0): k.bar(f(p, -.06, h * .72), f(p, -.06 - h * .5, .04), .06, frame, -12); k.box(-.09, .09, h * .5 - .04, h * .5 + .14, k.z0, .05, frame, "D", -12, M=s)


@device("platform", size=(3.0, 2.0, .6))
def platform(k, w=3.0, d=2.0, h=.6, *, rail=("F", "B", "L", "R"), mat="galvanized", stair=False):
    """Steel platform with a grating floor at height h on beams and posts. rail: sides that get a guard rail. stair: steps down at the front in the middle."""
    a, c = w / 2, d / 2; b = min(.2, h * .4); k.box(-a, a, -c, c, h - b, h, mat, "D" if not k.near else "", -8, "grating"); C = {"F": ((-a, -c), (a, -c)), "R": ((a, -c), (a, c)), "B": ((a, c), (-a, c)), "L": ((-a, c), (-a, -c))}
    for s in ("FBLR" if rail is True else rail or ()): p, q = C[s]; k.rail([(*p, h), (*q, h)], mat="paint_safety_yellow")
    nx, ny = max(2, int(np.ceil(w / 3)) + 1), max(2, int(np.ceil(d / 3)) + 1)
    if k.near: [k.box(x - .05, x + .05, y - .05, y + .05, k.z0, h - b, mat, "DT", -12) for i, x in enumerate(np.linspace(-a + .1, a - .1, nx)) for j, y in enumerate(np.linspace(-c + .1, c - .1, ny)) if i in (0, nx - 1) or j in (0, ny - 1)]
    if stair and k.near: n = max(1, int(round(h / .2))); [k.box(-.4, .4, -c - .26 * (i + 1), -c - .26 * i, h - (i + 1) * h / (n + 1) - .035, h - (i + 1) * h / (n + 1), mat, "", 0, "grating") for i in range(n)]


# ---------------------------------------------------------------------------------------------- the roof surface itself
FAR_UP = .08  # what lies on a roof lies so high in the middle stage: at 300 m the depth of the picture cannot tell 5 cm from nothing, and the thing would flicker


def lying(kind, p, r, near=True):
    """Outlines of a patch or a stain in its own frame, from the outside in: list of (corners, difference of tint). roofjson cuts them into the roof itself, so that nothing lies on top of anything."""
    w, d = p["w"] / 2, p["d"] / 2; box = lambda e: np.array([(-w - e, -d - e), (w + e, -d - e), (w + e, d + e), (-w - e, d + e)])
    if kind == "patch": return ([(box(.05), -90)] if near and p.get("seam", True) else []) + [(box(0), 0)]
    n = 11 if near else 8; t = np.arange(n) * 2 * np.pi / n; q = 1 + .16 * np.sin(t * 2 + r[0] * 6) + .1 * np.sin(t * 3 + r[1] * 6); P = np.c_[np.cos(t) * q * w, np.sin(t) * q * d]; k = int(p.get("dark", -95)); return [(P, k)] + ([(P * .86, k // 2)] if near else [])


def _lay(k, kind, mat, **p):
    """The same as faces a little above the roof, each ring beside the next."""
    k.skin = True; z = .02 if k.near else FAR_UP; L = lying(kind, p, k.r, k.near)
    for (P, t), nxt in zip(L, L[1:] + [None]):
        if nxt is None: k.poly(np.c_[P, np.full(len(P), z)], mat, t); continue
        Q = nxt[0]; m = len(P)
        for i in range(m): j = (i + 1) % m; k.quad((*P[i], z), (*P[j], z), (*Q[j], z), (*Q[i], z), mat, t)


@device("patch", size=(2.0, 1.4, .02), lies=True, solid=lambda p: [])
def roof_patch(k, w=2.0, d=1.4, *, mat="roof_membrane", seam=True):
    """Patch of newer or older roofing, flat on the roof; it takes the roofing under it, a little lighter or darker (or give tint, 128 = as in the table). A dark line of bleeding seam runs round it when near."""
    _lay(k, "patch", mat, w=w, d=d, seam=seam)


@device("stain", size=(3.0, 2.0, .02), lies=True, solid=lambda p: [])
def roof_stain(k, w=3.0, d=2.0, *, mat="roof_membrane", dark=-95):
    """Dirt that a pond leaves when it dries: a flat uneven round shape, darker than the roof it lies on (dark: by how much, 128 would be a fifth), with a darker rim."""
    _lay(k, "stain", mat, w=w, d=d, dark=dark)


@device("ghost", size=(2.2, 1.5, .16), lies=True, solid=lambda p: [])
def equipment_ghost(k, w=2.2, d=1.5, h=.16, *, mat="roof_membrane", capped=True):
    """Trace of a machine that has gone: its kerb covered with a flat lid (capped), or only a square of cleaner roofing with a rim."""
    a, c = w / 2, d / 2
    if capped: k.box(-a, a, -c, c, k.z0, h, mat, "D" if not k.near else "DT", -8); k.box(-a - .04, a + .04, -c - .04, c + .04, h - .05, h + .02, mat, "", 6) if k.near else None
    else: z = .02 if k.near else FAR_UP; k.quad((-a, -c, z), (a, -c, z), (a, c, z), (-a, c, z), mat, 18); [k.box(*b, k.z0, .06, mat, "D", -22) for b in ((-a - .08, a + .08, -c - .08, -c), (-a - .08, a + .08, c, c + .08), (-a - .08, -a, -c, c), (a, a + .08, -c, c))] if k.near else None


@device("tank", size=(1.2, 1.2, 1.8), solid=lambda p: (-p["r"], p["r"], -p["r"], p["r"], 0, p["h"]))
def tank(k, r=.6, h=1.8, *, lid="dome", stand=.15, mat="paint_ivory"):
    """Upright round tank or drum on a round foot: water, expansion or gas tank. lid: 'dome', 'flat' or 'open' (a round wall round an empty space). A band and a pipe on it when near."""
    n = 16 if k.near else 8; zt = h - (r * .28 if lid == "dome" else 0); stand = k.z0 if lid == "open" else min(stand, h * .3)
    if stand > 0: k.turn(0, 0, [(r * .92, k.z0), (r * .92, stand)], n, "concrete_cast" if "concrete_cast" in MAT else "concrete", 4)
    prof = [(r, stand), (r, zt)] + ([(r * .82, zt + r * .17), (r * .45, h - .01), (.02, h)] if lid == "dome" else [])
    k.turn(0, 0, prof, n, mat)
    if lid == "flat": k.cap(0, 0, h, r, n, mat, 6)
    if lid == "open": k.turn(0, 0, [(r - .1, h), (r - .1, .02)], n, mat, -14); k.turn(0, 0, [(r, h), (r - .1, h)], n, mat, 8); k.cap(0, 0, .02, r - .1, n, "shadow_void")
    if not k.near: return
    if lid != "open": k.turn(0, 0, [(r + .012, zt * .62), (r + .012, zt * .62 + .06)], n, "galvanized", -6); k.pipe([(r * .7, -r - .1, k.z0), (r * .7, -r - .1, stand + .3), (r * .6, -r * .7, stand + .3)], .035, "galvanized", 0, 5)


@device("sleepers", size=(2.0, 1.6, .2), solid=lambda p: [])
def sleepers(k, w=2.0, d=1.6, h=.2, *, n=2, mat="steel_rusty"):
    """Beams left on a roof, or laid for a machine to come: n of them along x."""
    c = d / 2; [k.box(-w / 2, w / 2, y - .07, y + .07, k.z0, h, mat, "D", int(k.r[i] * 20 - 10)) for i, y in enumerate(np.linspace(-c + .07, c - .07, n))]


@device("drain", size=(.4, .4, .12), solid=lambda p: [])
def roof_drain(k, r=.17, *, h=.12, sump=1.1, mat="roof_membrane"):
    """Roof drain: domed strainer in a clamping ring, in the middle of a square of dirtier roofing."""
    k.skin = True
    if not k.near: return  # smaller than a point of the picture from there on
    s = sump / 2; k.quad((-s, -s, .012), (s, -s, .012), (s, s, .012), (-s, s, .012), mat, -24); k.turn(0, 0, [(r * 1.25, 0), (r * 1.2, .03), (r * .9, .035)], 10, "sign_dark", 40); k.turn(0, 0, [(r * .92, .02), (r * .8, h * .8), (r * .3, h), (0, h)], 10, "paint_charcoal", 0, True)


@device("scupper", size=(.35, .3, .25), wall=True, solid=lambda p: [])
def scupper(k, w=.35, h=.2, *, d=.02, lip=True, mat="copper_brown"):
    """Overflow through a parapet: dark opening with a metal lining. Origin at the foot of the opening in the wall face, front = -y; lip: a spout that sticks out."""
    k.a = k.c = 0.0; a = w / 2
    if not k.near: k.rect("F", -a, a, 0, h, .05, "shadow_void"); return
    k.plate("F", -a - .05, a + .05, -.05, h + .05, .012, mat); k.rect("F", -a, a, 0, h, .026, "shadow_void"); k.box(-a, a, -.13, .01, -.02, 0, mat, "B") if lip else None


@device("parapet", size=(.3, 0, .6), run=True, solid=lambda p: [])
def parapet_trim(k, path, h=.6, *, z=None, thick=.3, closed=True, joint=3.0, coping="aluminium", skirt="roof_membrane", band=.3, cover=False):
    """Finish of an existing parapet on its roof side. path: the inner foot line of the parapet, (x, y) going counter-clockwise round the roof; h: height of the parapet above the roof.
    Draws the strip of membrane that is turned up with its metal bar, a darker gutter line at the foot, and the joints of the coping (cover: a whole new coping of width `thick` as well)."""
    q = [np.asarray(v[:2], float) for v in path]; q = q + ([q[0]] if closed else [])
    for a, b in zip(q[:-1], q[1:]):
        L = np.hypot(*(b - a))
        if L < .3: continue
        v = (b - a) / L; n = np.array([-v[1], v[0]]); f = lambda t, o, zz: (*(a + v * t + n * o), zz); hb = min(h * .85, max(band, .25)); e = .02 if k.near else .05
        k.quad(f(L, 0 + e, 0), f(0, 0 + e, 0), f(0, 0 + e, hb), f(L, 0 + e, hb), skirt, 8) if k.near else None; k.quad(f(0, e, e), f(L, e, e), f(L, e + .32, e), f(0, e + .32, e), skirt, -22)
        if k.near: k.quad(f(L, e + .012, hb - .03), f(0, e + .012, hb - .03), f(0, e + .012, hb + .012), f(L, e + .012, hb + .012), "aluminium", -10)
        if cover: M = np.array([[v[0], n[0], 0, a[0]], [v[1], n[1], 0, a[1]], [0, 0, 1, 0]], float); k.box(-thick - .03, L + thick + .03, -thick - .03, .03, h, h + .06, coping, "D" if k.near else "DLR", M=M)
        top = h + (.06 if cover else 0) + .014
        for t in np.arange(joint / 2, L, joint) if k.near else (): k.quad(f(t - .05, -thick - .035, top), f(t + .05, -thick - .035, top), f(t + .05, .035, top), f(t - .05, .035, top), coping, -26)


@device("solar", size=(6.8, 4.4, .5), lies=True, solid=lambda p: [])
def solar_rows(k, w=6.8, d=4.4, h=.5, *, rows=None, tilt=10.0, mat="solar_array"):
    """Solar modules in rows along x on low ballasted frames, tilted toward -y. Modules are 1.7 by 1.0 m; rows: how many (default: as many as fit in d)."""
    n = rows or max(1, int(d / 1.45)); p = d / n; b = np.radians(tilt); m = min(p * .82, 1.02)
    for i in range(n):
        y = -d / 2 + i * p + .05; z = .16; A, B = np.array([0, y, z]), np.array([0, y + m * np.cos(b), z + m * np.sin(b)]); L = np.array([w / 2, 0, 0]); k.quad(A - L, A + L, B + L, B - L, mat, 0, np.array([[0, 0], [w, 0], [w, m], [0, m]]))
        if k.near: k.quad(B + L, A + L, A - L, B - L, "aluminium", -30); k.quad(B + L, (w / 2, B[1] + .05, .02), (-w / 2, B[1] + .05, .02), B - L, "galvanized", -10); [k.poly([(s * w / 2, A[1], .02), (s * w / 2, B[1] + .05, .02), B + s * L, A + s * L][::s], "galvanized", -12) for s in (1, -1)]; k.quad((-w / 2, A[1], .02), (w / 2, A[1], .02), A + L, A - L, "galvanized", -14)
        else: k.quad(B + L, (w / 2, B[1] + .05, .02), (-w / 2, B[1] + .05, .02), B - L, "galvanized", -14)


# ---------------------------------------------------------------------------------------------- older names, still used by the scripts of many buildings
def likely(w, d, h):
    """What a machine of this size usually is: (kind, turned by 90 degrees)."""
    a, b = max(w, d), min(w, d); t = d > w
    if h < .5 or b < .3: return None, t
    if a >= 5.2 and 1.9 <= h <= 4.4 and b >= 1.4: return "ahu", t
    if a <= 1.35 and h <= 1.45: return "condenser" if b > .55 else "electrical", t
    if a / b > 1.75 and a <= 2.4 and h <= 1.5: return "condenser", t
    if h <= 2.6 and a <= 9.5 and b >= .9: return "rtu", t
    return None, t


@method(Part)
def equipment(self, w, d, h, *, mat="hvac", louvers=True, curb=.15, kind=None, tint=None, **kw):
    """Machine of measured size, w by d by h, centred on the local origin. It becomes what usually has this size (packaged unit, air handler, condensing unit, cabinet) or `kind` of the
    catalogue in docs/buildings/ROOFS.md. louvers=False: a plain box on a kerb, for ducts, lids and kerbs."""
    k, turn = (kind, d > w) if kind else likely(w, d, h) if louvers else (None, False)
    if k is None:
        a, c = w / 2, d / 2; self.box(-a + .05, a - .05, -c + .05, c - .05, 0, curb, "metal_panel_dark", skip="DT", lod=(0, 1)); self.box(-a, a, -c, c, curb, h, mat, skip="D", tint=tint)
        if louvers and w > .8 and h > .7:
            for y, r in ((-c - .014, 0), (c + .014, 180)):
                with self.at(0, y, 0, rot=r, lod=(0,)) as p: p.quad((-a * .7, 0, curb + h * .2), (a * .7, 0, curb + h * .2), (a * .7, 0, h * .85), (-a * .7, 0, h * .85), "louver")
        return
    if k in ("rtu", "chiller", "condenser") or mat != "hvac": kw.setdefault("mat", mat)
    if k == "electrical": kw.pop("mat", None)
    with self.at(0, 0, 0, rot=90 if turn else 0): getattr(self, KINDS[k].method)(w=max(w, d), d=min(w, d), h=h, tint=tint, **kw)


@method(Part)
def exhaust_fan(self, r=.35, h=.7, mat="hvac", **kw):
    """Mushroom fan on a square kerb of half width r; see mushroom_fan()."""
    self.mushroom_fan(w=2.3 * r, h=h, mat="galvanized" if mat == "hvac" else mat, **kw)


@method(Part)
def duct(self, path, w=.6, h=.5, mat="hvac", *, feet=2.4, **kw):
    """Air duct along 3-D points (its middle line); see duct_run(). feet: distance of its stands, 0 for none."""
    self.duct_run(path, w, h, mat="galvanized" if mat == "hvac" else mat, every=feet, **kw)


#: the order of the tables in docs/buildings/ROOFS.md
GROUPS = {"Air and cooling": "rtu ahu condenser minisplit chiller cooling_tower louver_house relief_vent turbine", "Exhaust and vents": "plume_fans stack blower mushroom flue gooseneck vent_pipe chimney",
          "Ducts, pipes, electricity, tanks": "duct pipes gas_pipe cable_tray electrical tank", "Ways up and about": "bulkhead roof_door hatch ladder crossover walkway guard_rail platform davit anchor", "Light, smoke, sun": "skylight dormer smoke_vent solar",
          "Masts and aerials": "antennas dish whip roof_camera lightning", "Screens and edges": "screen parapet scupper", "The roofing itself": "patch stain ghost drain sleepers"}


def table():
    """Markdown tables of the catalogue for docs/buildings/ROOFS.md, one per group, with triangles near / middle level / far at the default size."""
    line = dict(path=[(0, 0), (6, 0)]); left = [k for k in KINDS if k not in " ".join(GROUPS.values()).split()]; out = []
    for title, names in {**GROUPS, **({"Others": " ".join(left)} if left else {})}.items():
        out += [f"### {title}", "", "| kind | what it is | parameters and their defaults | w x d x h | triangles |", "| --- | --- | --- | --- | --- |"]
        for n in names.split():
            k = KINDS[n]; p = Part(); getattr(p, k.method)(**({**line, **({"closed": False} if "closed" in k.params else {})} if k.run else {})); c = p.counts(); show = lambda v: "" if v is inspect.Parameter.empty else " " + ("-" if v is None else str(v).lower() if isinstance(v, bool) else "[" + ", ".join(map(str, v)) + "]" if isinstance(v, tuple) else str(v))
            a = ", ".join(f"`{m}`{show(v)}" for m, v in k.params.items()); s = "along a path" if k.run else " x ".join(f"{v:g}" for v in k.size); out.append(f"| `{n}` | {' '.join(k.about.split())}" + (f" In scripts: `{k.method}()`." if k.method != n else "") + f" | {a} | {s} | {c[0]} / {c[1]} / {c[2]} |")
        out.append("")
    return "\n".join(out).rstrip()
