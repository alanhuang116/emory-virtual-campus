"""What both Health Sciences Research Buildings have on their roofs beside the machines of tools/buildings/roofs: white sheets inside the red boxes, the red screens, and their eaves as one sees them from more than 50 m."""
import numpy as np
from kit import *
from _hsrb_parts import RED, ends, off, path_at, red_box, ribbon
from _middle_parts import *

WHITE, WT = "roof_tpo", 150


def white_top(b, ring, top, drop=.5, *, tint=WT, edge=.2):
    """White membrane inside the edge of a red box, `drop` below its top and turned up on the inside of the parapet, as the photographs from the air show it"""
    q = off(ring, -edge, closed=True); b.poly([(*p, top - drop) for p in q], WHITE, tint=tint, lod=MID); b.poly([(*p, top - drop) for p in ring], WHITE, tint=tint, lod=FAR)
    ribbon(b, ring, (0, top), (-edge, top), "paint_brickred", closed=True, tint=200, lod=MID); ribbon(b, q[::-1], (0, top - drop), (0, top), WHITE, closed=True, tint=max(0, tint - 30), lod=MID)


def red(b, ring, top, z0=46.90, joints=(), **kw):
    """red_box() without its grey roof, and with joints that are only a little darker than the shingles, as the photographs from the air show them. joints: [(number of the wall, length along it)]"""
    w = red_box(b, ring, top, z0, (), roof=False, **kw)
    for f in w:
        for u in [u for i, u in joints if i == f.i]:
            with f.on(u, 0) as p: p.box(-.05, .05, -.02, .02, z0, top - .03, "roof_tile_flat", skip="BTD", lod=FINE, tint=0); p.quad((-.07, -.05, z0), (.07, -.05, z0), (.07, -.05, top - .03), (-.07, -.05, top - .03), "roof_tile_flat", tint=0, lod=(1,))
    return w


def guard(b, x, y, z, r, *, mat="hvac", tint=170, w=.42, turn=45):
    """The two crossed channels over a big fan: from above they cut its dark mouth into four wedges, which is how one knows these towers in every photograph from the air"""
    with b.at(x, y, z, rot=turn, lod=MID) as p:
        for a, c in ((r, w / 2), (w / 2, r)): p.quad((-a, -c, 0), (a, -c, 0), (a, c, 0), (-a, c, 0), mat, tint=tint) if a > c else [p.quad((-a, s * r if s < 0 else a, 0), (a, s * r if s < 0 else a, 0), (a, s * a if s < 0 else r, 0), (-a, s * a if s < 0 else r, 0), mat, tint=tint) for s in (-1, 1)]


def eave_far(b, path, reach=3.07, *, z=45.45, cut=(None, None), parapet=48.88, back=-.34, deck=46.95, lift=0.0, cover=WHITE, soffit="wood_soffit", blade="metal_taupe_light", far=None):
    """The roof edge of eave() from more than 50 m (call that one with lod=FINE): timber, one dark edge for gutter and blade, white cover, boards of the parapet from outside and from inside. far = path with fewer
    corners for the last stage; parapet = None: only the edge"""
    for q, l in ((path, (1,)), (path if far is None else far, FAR)):
        k = dict(cut=cut, lod=l); s1 = reach - 1.19; o = z + lift; grey = "metal_taupe_light"
        if l == (1,): ribbon(b, q, (0, z), (s1, o + .26), soffit, across=True, tint=190, **k); ribbon(b, q, (s1, o + .26), (reach, o + .45), blade, tint=70, **k)
        else: ribbon(b, q, (0, z), (reach, o + .45), soffit, across=True, tint=110, **k)
        if parapet is None: continue
        if l == (1,): ribbon(b, q, (reach, o + .5), (s1 + .1, o + .6), blade, tint=70, **k); ribbon(b, q, (s1 + .1, o + .6), (back, deck + .28), cover, tint=120, **k)      # gutter, gap and blade are one grey band, only what lies behind them is white
        else: ribbon(b, q, (reach, o + .5), (back, deck + .28), cover, tint=100, **k)
        ribbon(b, q, (back, deck + .2), (back, parapet), grey, **k)
        ends(b, q, [(0, z), (reach, o + .45), (back, deck + .28), (back, z)], "metal_pewter", **k)
        if l == (1,): ends(b, q, [(back - .16, deck), (back, deck + .2), (back, parapet), (back - .16, parapet)], grey, **k); ribbon(b, q, (back, parapet), (back - .16, parapet), grey, **k); ribbon(b, q[::-1], (.16 - back, deck - .05), (.16 - back, parapet), grey, cut=cut[::-1], lod=l)


def fins_far(b, path, axes, z0, z1, y0, y1, w, mat, tint=None):
    """Deep fins between z0 and z1 for the middle distance, wedges of two faces: w wide at the glass y1 behind the path, sharp at the front edge y0"""
    for u in axes:
        p, n = path_at(path, u)
        with b.at(*p, 0, rot=float(np.degrees(np.arctan2(n[1], n[0]))) + 90, lod=(1,)) as g: g.quad((-w / 2, y1, z0), (0, y0, z0), (0, y0, z1), (-w / 2, y1, z1), mat, tint=tint); g.quad((0, y0, z0), (w / 2, y1, z0), (w / 2, y1, z1), (0, y0, z1), mat, tint=tint)


def screen(b, path, top, z0, z1, piers, *, thick=.45, wide=.9, tint=210, joint=True):
    """A free-standing wall of red shingles whose lower edge hangs at z1 above the deck z0; it stands on piers, lengths along the path. Photograph from the air of 2013, sunlight on the deck below it in 2025"""
    w = b.walls(path, top, z1, RED, closed=False, below=0, tint=tint, thick=thick, inner=RED, lod=MID, shadow=False)[0]; L = w.L; b.walls(path, top, z0, RED, closed=False, below=0, tint=tint, thick=thick, inner=RED, lod=FAR, shadow=False, collide=False)
    with w.on(0, 0) as p:
        p.quad((0, thick, z1), (L, thick, z1), (L, 0, z1), (0, 0, z1), RED, tint=60, lod=MID); p.quad((0, -.02, top), (L, -.02, top), (L, thick + .02, top), (0, thick + .02, top), "paint_brickred", tint=200)
        for u in piers: a, c = max(u - wide / 2, 0), min(u + wide / 2, L); p.box(a, c, 0, thick, z0, z1, RED, skip="TD", lod=MID, tint=tint)
        z = top - .12
        while z > z1 + .1: p.quad((.02, -.012, z), (L - .02, -.012, z), (L - .02, -.012, z + .022), (.02, -.012, z + .022), "roof_tile_flat", tint=0, lod=FINE); z -= .34
        for u in piers if joint else ():
            if .6 < u < L - .6: p.box(u - .05, u + .05, -.02, .02, z0, top - .03, "roof_tile_flat", skip="BTD", lod=FINE, tint=0); p.quad((u - .07, -.05, z0), (u + .07, -.05, z0), (u + .07, -.05, top - .03), (u - .07, -.05, top - .03), "roof_tile_flat", tint=0, lod=(1,))
    return w


def slotted(b, x, y, rot, w, d, z0, z1, *, slots=((-.95, .8), (.95, .8)), long=4.3, mat="metal_panel_light", tint=165):
    """A tall white machine with long dark slots in its top (coils in a V seen from above), louvres in its long sides. slots: (middle across, width)"""
    with b.at(x, y, 0, rot=rot) as p:
        p.box(-w / 2, w / 2, -d / 2, d / 2, z0, z1, mat, skip="TD", tint=tint); p.quad((-w / 2, -d / 2, z1), (w / 2, -d / 2, z1), (w / 2, d / 2, z1), (-w / 2, d / 2, z1), "paint_white", tint=150, lod=(1, 2)); a = long / 2
        for m, k in slots: p.quad((-a, m - k / 2, z1 + .02), (a, m - k / 2, z1 + .02), (a, m + k / 2, z1 + .02), (-a, m + k / 2, z1 + .02), "roof_epdm", tint=90, lod=(1,))
        e = [-d / 2] + [q for m, k in sorted(slots) for q in (m - k / 2, m + k / 2)] + [d / 2]
        with p.at(0, 0, 0, lod=FINE) as g:
            for u0, u1 in zip(e[::2], e[1::2]): g.quad((-a, u0, z1), (a, u0, z1), (a, u1, z1), (-a, u1, z1), "paint_white", tint=150)
            for s in (-1, 1): g.quad((min(s * a, s * w / 2), -d / 2, z1), (max(s * a, s * w / 2), -d / 2, z1), (max(s * a, s * w / 2), d / 2, z1), (min(s * a, s * w / 2), d / 2, z1), "paint_white", tint=150)
            for m, k in slots:
                y0, y1, h = m - k / 2, m + k / 2, z1 - .55; g.quad((-a, y0, h), (a, y0, h), (a, y1, h), (-a, y1, h), "grating", tint=60)
                g.quad((a, y0, h), (-a, y0, h), (-a, y0, z1), (a, y0, z1), mat, tint=90); g.quad((-a, y1, h), (a, y1, h), (a, y1, z1), (-a, y1, z1), mat, tint=90); g.quad((-a, y0, h), (-a, y1, h), (-a, y1, z1), (-a, y0, z1), mat, tint=90); g.quad((a, y1, h), (a, y0, h), (a, y0, z1), (a, y1, z1), mat, tint=90)
            for s in (-1, 1):
                for c in (-w / 4, w / 4): q = [(c - w / 5, s * (d / 2 + .03), z1 - 2.6), (c + w / 5, s * (d / 2 + .03), z1 - 2.6), (c + w / 5, s * (d / 2 + .03), z1 - .5), (c - w / 5, s * (d / 2 + .03), z1 - .5)]; g.quad(*(q if s < 0 else q[::-1]), "louver", tint=60)
