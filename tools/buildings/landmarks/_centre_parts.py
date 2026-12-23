"""Light parts shared by the landmarks round Asbury Circle (Cox Hall, Woodruff Library, Student Center, Alabama Hall, Tarbutton Hall): drawn for the near stage only, few vertices."""
import numpy as np
from kit import *
from kit.mesh import unit


def rail(p, path, *, h=.9, r=.022, mat="aluminium", rails=1, post=1.4, posts=None, end=.0, flange=True, collide=False, n=(7, 6, 6), lod=FINE):
    """Round railing along a foot line (x, y, z), like the kit's handrail: tubes with n = (top, lower rails, posts) sides, a flat flange at the foot of each post. posts: distances
    along the path, else about every `post` metres and at every corner. end: the top rail runs on level past the last posts and turns down."""
    q = np.asarray(path, float); up = np.array([0, 0, h]); top = q + up; line = top
    if end:
        e0, e1 = unit((q[0] - q[1]) * [1, 1, 0]), unit((q[-1] - q[-2]) * [1, 1, 0]); line = np.vstack([[top[0] + e0 * end - [0, 0, .18]], [top[0] + e0 * end], top, [top[-1] + e1 * end], [top[-1] + e1 * end - [0, 0, .18]]])
    if posts is None:
        at = []
        for a, c in zip(q, q[1:]): k = max(1, int(round(np.linalg.norm(c - a) / post))); at += [a + (c - a) * t for t in np.linspace(0, 1, k + 1)[1 if at else 0:]]
    else: S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; at = [np.array([np.interp(t, S, q[:, k]) for k in range(3)]) for t in posts]
    with p.lod(lod):
        p.pipe(line, r, mat, n=(n[0],) * 3, lod=ALL)
        for k in range(1, rails): p.pipe(q + [0, 0, h * (1 - k / rails)], r * .8, mat, n=(n[1],) * 3, caps=False, lod=ALL)
        for a in at:
            p.pipe([a - [0, 0, .05], a + up], r * .9, mat, n=(n[2],) * 3, caps=False, lod=ALL)
            if flange: t = np.arange(6) * np.pi / 3; p.poly(np.c_[a[0] + np.cos(t) * r * 2.4, a[1] + np.sin(t) * r * 2.4, np.full(6, a[2] + .012)], mat)
    if collide:
        for a, c in zip(q, q[1:]): p._fence_collide(a, c, h)


def numeral(p, text, h, mat, z=.0, y=.0, w=None):
    """Roman numeral of flat bars, middle at x = 0, foot at z: thick and thin strokes, one serif line above and below, as on a tower clock."""
    adv, thick, thin, s = {"I": .27, "V": .60, "X": .62}, .085 * h, .036 * h, .05 * h; L = sum(adv[c] for c in text) * h; k = 1 if w is None else w / L; x = -L * k / 2; foot = []
    for c in text:
        a = adv[c] * h * k; m = x + a / 2
        if c == "I": p.quad((m - thick, y, z), (m + thick, y, z), (m + thick, y, z + h), (m - thick, y, z + h), mat); foot.append((x, x + a))
        else:
            e = a * .36
            for x0, x1, t in (((m - e, m + e, thick), (m + e, m - e, thin)) if c == "X" else ((m - e, m, thick), (m + e, m, thin))): p.quad((x1 - t, y, z), (x1 + t, y, z), (x0 + t, y, z + h), (x0 - t, y, z + h), mat)
            if c == "X": foot.append((x, x + a))
        x += a
    p.quad((-L * k / 2, y, z + h - s), (L * k / 2, y, z + h - s), (L * k / 2, y, z + h), (-L * k / 2, y, z + h), mat)
    for a, c in ([(foot[0][0], foot[-1][1])] if foot and foot[-1][1] - foot[0][0] < sum(b - a for a, b in foot) + 1e-6 else foot): p.quad((a, y, z), (c, y, z), (c, y, z + s), (a, y, z + s), mat)
