"""Small things on walls, beside doors and on flat roofs: what separates a building from a model. All are methods of Part.

On a wall:   with f.on(u, z) as p: p.camera()            the origin lies in the wall face, x to the right, out is -y
On the roof: with b.at(x, y, z) as p: p.exhaust_fan()    standing on the origin
Nearly all of it exists only at LOD0 and costs 10 to 80 triangles apiece."""
from __future__ import annotations
import numpy as np
from .mesh import ALL, FINE, MID, Part, unit
from .classical import _glyphs
from .shapes import Profile, method


@method(Part)
def disc(self, x, y, z, r, d, mat, n=8, lod=FINE, r1=None):
    """Round piece standing d out of the wall plane y, centred on x, z. r1: radius of its front (default the same)."""
    q = r if r1 is None else r1; t = np.arange(n) * 2 * np.pi / n
    with self.at(x, y, z, tilt=(90, 0), lod=lod) as p: p.revolve(Profile(r, 0).to(q, d), mat, n=(n, n, n), caps=False); p.poly(np.c_[np.cos(t) * q, np.sin(t) * q, np.full(n, d)], mat)


# ---------------------------------------------------------------------------------------------- at the foot of the wall
@method(Part)
def hose_bib(self):
    """Garden tap; about 0.5 m above the ground."""
    self.mark("thing", name="hose_bib")
    self.box(-.035, .035, -.008, 0, -.035, .035, "copper_brown", skip="B", lod=FINE); self.pipe([(0, 0, 0), (0, -.075, 0), (0, -.095, -.05)], .011, "copper_brown", n=(6, 0, 0), lod=FINE); self.box(-.028, .028, -.052, -.044, .018, .026, "bronze_dark", skip="D", lod=FINE)


@method(Part)
def fire_connection(self):
    """Fire department connection: two capped inlets on a plate, about 0.9 m above the ground."""
    self.mark("thing", name="fire_connection")
    self.box(-.17, .17, -.01, 0, -.11, .11, "copper_brown", skip="B", lod=FINE)
    for s in (-1, 1): self.disc(s * .08, -.01, -.01, .045, .11, "copper_brown", 8, r1=.05); self.disc(s * .08, -.12, -.01, .026, .012, "bronze_dark", 6)


@method(Part)
def vent(self, w=.35, h=.2, mat="aluminium"):
    """Louvred outlet with a flat frame, centred on x = 0 with its lower edge at z = 0. Larger openings: Window(w, h, Louver())."""
    self.mark("thing", name="vent")
    f = .022; self.frame(-w / 2, w / 2, 0, h, f, -.02, 0, mat, lod=FINE, outer=0.0); n = max(3, min(9, int(h / .032))); s = (h - 2 * f) / n; self.quad((-w / 2 + f, -.004, f), (w / 2 - f, -.004, f), (w / 2 - f, -.004, h - f), (-w / 2 + f, -.004, h - f), "shadow_void", lod=FINE)
    for k in range(n): z = f + k * s; self.quad((-w / 2 + f, -.019, z), (w / 2 - f, -.019, z), (w / 2 - f, -.005, z + s * .5), (-w / 2 + f, -.005, z + s * .5), mat, tint=96, lod=FINE)


@method(Part)
def conduit(self, path, r=.013, mat="aluminium", *, box=True, strap=1.2):
    """Surface conduit along points (x, z) on the wall, with straps and a junction box at its end."""
    self.mark("thing", name="conduit")
    q = np.asarray(path, float); P = np.c_[q[:, 0], np.full(len(q), -r - .004), q[:, 1]]; self.pipe(P, r, mat, n=(6, 0, 0), lod=FINE, caps=False)
    for a, b in zip(P[:-1], P[1:]):
        L = np.linalg.norm(b - a); v = abs(b[2] - a[2]) > abs(b[0] - a[0])
        for t in np.arange(.25, L - .1, strap): c = a + (b - a) / L * t; w, h = (r * 2.4, .012) if v else (.012, r * 2.4); self.box(c[0] - w, c[0] + w, -2 * r - .008, 0, c[2] - h, c[2] + h, mat, skip="B", lod=FINE)
    if box: self.junction_box(*P[-1][[0, 2]], mat=mat)


@method(Part)
def junction_box(self, x=0.0, z=0.0, w=.12, h=.12, d=.065, mat="aluminium"):
    """Electrical box on the wall, centred."""
    self.box(x - w / 2, x + w / 2, -d, 0, z - h / 2, z + h / 2, mat, skip="B", lod=FINE); self.box(x - w / 2 - .006, x + w / 2 + .006, -d - .004, -d, z - h / 2 - .006, z + h / 2 + .006, mat, lod=FINE)


@method(Part)
def cabinet(self, w=.8, h=1.5, d=.35, mat="metal_panel_light", *, legs=.1):
    """Utility cabinet or transformer against the wall, standing on z = 0."""
    a = w / 2; self.box(-a, a, -d, 0, -.3, legs, "step_concrete", skip="BD", lod=MID); self.box(-a + .03, a - .03, -d + .03, 0, legs, h, mat, skip="BD", lod=MID, collide=True); self.quad((-.002, -d + .028, legs + .04), (.002, -d + .028, legs + .04), (.002, -d + .028, h - .04), (-.002, -d + .028, h - .04), "shadow_void", lod=FINE); self.box(.03, .05, -d + .01, -d + .03, h * .5, h * .5 + .12, "bronze_dark", skip="B", lod=FINE)


@method(Part)
def weep_holes(self, x0, x1, *, step=.6, w=.01, h=.06):
    """Row of open head joints at the foot of a brick wall, lower edge at z = 0."""
    n = max(1, int((x1 - x0) / step)); x = x0 + (np.arange(n) + .5) * (x1 - x0) / n; V = np.stack([np.c_[x + a, np.full(n, -.004), np.full(n, b)] for a, b in ((-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h))], 1).reshape(-1, 3); self.emit(V, (np.array([[0, 1, 2], [0, 2, 3]])[None] + np.arange(n)[:, None, None] * 4).reshape(-1, 3), np.broadcast_to([0, -1.0, 0], V.shape), V[:, [0, 2]], "shadow_void", lod=FINE)


@method(Part)
def expansion_joint(self, z0, z1, *, w=.016, mat="sign_dark"):
    """Vertical sealed joint in a long wall."""
    self.quad((-w / 2, -.004, z0), (w / 2, -.004, z0), (w / 2, -.004, z1), (-w / 2, -.004, z1), mat, lod=FINE)


# ---------------------------------------------------------------------------------------------- higher up on the wall
@method(Part)
def camera(self, kind="dome", mat="paint_white"):
    """Security camera on a short arm: 'dome' or 'bullet'. Usually 3 to 4 m up, near doors and corners."""
    self.mark("thing", name="camera")
    self.box(-.045, .045, -.02, 0, -.05, .05, mat, skip="B", lod=FINE); self.box(-.018, .018, -.17, -.02, -.012, .012, mat, skip="B", lod=FINE)
    if kind == "dome":
        with self.at(0, -.17, -.012, lod=FINE) as p: p.revolve(Profile(.0, -.105).curve(.05, .045, True, 3).to(.05, -.05), "glass_dark", n=(8, 0, 0), caps=False); p.revolve(Profile(.058, -.055).to(.06, -.01).to(.03, .012), mat, n=(8, 0, 0))
    else:
        with self.at(0, -.17, 0, rot=12, tilt=(-14, 0), lod=FINE) as p: p.box(-.036, .036, -.13, .05, -.036, .036, mat); p.box(-.042, .042, -.16, .05, .036, .042, mat); p.disc(0, -.13, 0, .024, .004, "glass_dark", 8)


@method(Part)
def wall_light(self, kind="pack", *, mat="bronze_dark", mark=True):
    """Light on a wall: 'pack' (box over a service door), 'flood' (small tilted projector), 'sconce' (half round, shining up and down). Lanterns: wall_lantern()."""
    self.mark("thing", name="wall_light")
    if kind == "pack": self.box(-.15, .15, -.09, 0, 0, .2, mat, skip="B", lod=FINE); self.quad((-.13, -.095, .02), (.13, -.095, .02), (.13, -.095, .12), (-.13, -.095, .12), "lamp_glow", lod=FINE)
    elif kind == "flood":
        self.box(-.04, .04, -.02, 0, -.04, .04, mat, skip="B", lod=FINE); self.pipe([(0, -.02, 0), (0, -.1, .03)], .012, mat, n=(5, 0, 0), caps=False, lod=FINE)
        with self.at(0, -.1, .03, tilt=(35, 0), lod=FINE) as p: p.box(-.09, .09, -.03, .04, -.07, .07, mat); p.quad((-.075, -.032, -.055), (.075, -.032, -.055), (.075, -.032, .055), (-.075, -.032, .055), "lamp_glow")
    else:
        with self.at(0, 0, 0, lod=FINE) as p: p.revolve(Profile(.085, -.13).to(.085, .13), mat, n=(12, 0, 0), arc=(180, 360), caps=False); t = np.radians(np.linspace(180, 360, 7)); r = np.c_[np.cos(t) * .084, np.sin(t) * .084]; p.poly(np.c_[r, np.full(7, .126)], "lamp_glow"); p.poly(np.c_[r, np.full(7, -.126)][::-1], "lamp_glow")
    if mark: self.mark("light", 0, -.15, 0, light="wall")


@method(Part)
def plaque(self, w, h, text=None, *, mat="bronze_dark", letters="paint_cream", size=None, d=.018):
    """Plate on the wall, centred, with lines of plain text (separate them with a line break). Never a logo or a seal."""
    self.box(-w / 2, w / 2, -d, 0, -h / 2, h / 2, mat, skip="B", lod=MID); self.frame(-w / 2 + .012, w / 2 - .012, -h / 2 + .012, h / 2 - .012, .006, -d - .003, -d, mat, lod=FINE, outer=-d)
    if text:
        L = text.split("\n"); s = size or min(h * .5 / len(L), .09); W = max((g[1][1] - g[1][0]) / g[2] for g in (_glyphs(t, "STIXGeneral", "normal") for t in L)); s = min(s, w * .84 / W); step = s * 1.75
        for i, t in enumerate(L): self.letters(t, s, letters, z=(len(L) - 1) / 2 * step - i * step - s / 2, y=-d - .002)


# ---------------------------------------------------------------------------------------------- beside and above doors
@method(Part)
def card_reader(self):
    """Black card reader with its small light; 1.1 m above the floor, 0.2 m beside the frame."""
    self.mark("thing", name="card_reader")
    self.box(-.024, .024, -.022, 0, -.06, .06, "sign_dark", skip="B", lod=FINE); self.quad((-.012, -.0235, .036), (.012, -.0235, .036), (.012, -.0235, .042), (-.012, -.0235, .042), "lamp_glow", lod=FINE)


@method(Part)
def push_button(self):
    """Square steel plate that opens the door for wheelchair users; 0.95 m above the floor."""
    self.mark("thing", name="push_button")
    self.box(-.058, .058, -.016, 0, -.058, .058, "aluminium", skip="B", lod=FINE); self.disc(0, -.016, 0, .036, .003, "metal_panel_dark", 10)


@method(Part)
def door_number(self, text, h=.09, mat="paint_white"):
    """House or room number on the wall, frame or glass, foot at z = 0."""
    self.letters(text, h, mat, y=-.004, font="DejaVu Sans")


@method(Part)
def canopy(self, w, d, t=.18, mat="metal_panel_dark", *, rods=2, rise=1.0, under=None, glass=False, lights=True):
    """Flat canopy over a door: its underside at z = 0, d deep, w wide, hung on tie rods that reach `rise` metres up the wall. glass: a glazed plate in a steel frame."""
    a = w / 2
    if glass:
        for x0, x1, y0, y1 in ((-a, a, -d, -d + .08), (-a, -a + .08, -d + .08, 0), (a - .08, a, -d + .08, 0)): self.box(x0, x1, y0, y1, 0, t, mat, lod=ALL)
        for s in (-1, 1): r = [(-a + .06, -d + .06, t * .7), (a - .06, -d + .06, t * .7), (a - .06, 0, t * .7), (-a + .06, 0, t * .7)]; self.poly(r[::s], "glass_curtain", lod=ALL)
    else:
        self.box(-a, a, -d, 0, 0, t, mat, skip="B" + ("D" if under else ""), lod=ALL)
        if under: self.quad((-a, 0, 0), (a, 0, 0), (a, -d, 0), (-a, -d, 0), under)
        if lights:
            for x in ((-.25 * w, .25 * w) if w > 1.6 else (0,)): t0 = np.arange(8) * np.pi / 4; self.poly(np.c_[x + np.cos(t0) * .06, -d * .5 + np.sin(t0) * .06, np.full(8, -.003)][::-1], "lamp_glow", lod=FINE); self.mark("light", x, -d * .5, -.05, d=(0, 0, -1), light="canopy")
    for x in (np.linspace(-a * .8, a * .8, rods) if rods else ()): self.pipe([(x, -d * .85, t), (x, 0, t + rise)], .014, "aluminium", n=(6, 3, 0), caps=False); self.box(x - .05, x + .05, -.015, 0, t + rise - .07, t + rise + .07, "aluminium", skip="B", lod=FINE)


# ---------------------------------------------------------------------------------------------- on the ground beside the wall
@method(Part)
def area_drain(self, s=.35):
    """Square grating flush with your own paving (origin = its middle, z = the paving)."""
    a = s / 2; self.quad((-a, -a, .004), (a, -a, .004), (a, a, .004), (-a, a, .004), "shadow_void", lod=FINE)
    for x in np.linspace(-a, a, 7): self.quad((x - .012, -a, .008), (x + .012, -a, .008), (x + .012, a, .008), (x - .012, a, .008), "bronze_dark", lod=FINE)


@method(Part)
def window_well(self, w, d=.9, h=.16, mat="step_concrete"):
    """Kerb with a steel grating in front of a basement window; origin on the ground at the wall, below the middle of the window."""
    a, t = w / 2, .12
    for x0, x1, y0, y1 in ((-a - t, a + t, -d - t, -d), (-a - t, -a, -d, 0), (a, a + t, -d, 0)): self.box(x0, x1, y0, y1, -.4, h, mat, skip="D", lod=MID)
    self.quad((-a, -d, h - .05), (a, -d, h - .05), (a, 0, h - .05), (-a, 0, h - .05), "shadow_void", lod=MID)
    for y in np.arange(-d + .05, -.02, .1): self.box(-a, a, y - .008, y + .008, h - .045, h - .01, "bronze_dark", skip="DLR", lod=FINE)
    self.collide_quad((-a - t, -d - t, h), (a + t, -d - t, h), (a + t, 0, h), (-a - t, 0, h))


@method(Part)
def planting_edge(self, path, *, w=.1, h=.1, mat="step_concrete", closed=False):
    """Low kerb round a planting bed at the foot of the building; follows the ground (call it on the Building itself). path: plan points."""
    q = np.asarray(path, float); q = np.vstack([q, q[:1]]) if closed else q; out = []
    for a, b in zip(q[:-1], q[1:]): n = max(1, int(np.hypot(*(b - a)) / 1.5)); out += [a + (b - a) * k / n for k in range(n)]
    out = np.array(out + [q[-1]]); z = self.ground(out[:, 0], out[:, 1]) + h; self.sweep(np.c_[out, z], Profile(-w / 2, -h - .15).to(w / 2, -h - .15).to(w / 2, 0).to(-w / 2, 0).to(-w / 2, -h - .15), mat, lod=MID)


@method(Part)
def bollard(self, h=.95, r=.057, mat="bronze_dark"):
    """Steel bollard with a domed top."""
    self.revolve(Profile(r * 1.5, 0).to(r * 1.5, .012).to(r, .014).to(r, h - r).curve(-r, r * .8, True, 3), mat, n=(10, 6, 0), lod=MID, caps=False); self.collide_box(-r, r, -r, r, 0, h)


@method(Part)
def splash_block(self, w=.3, d=.75, mat="step_concrete"):
    """Concrete tray under a downpipe, origin on the ground at the wall."""
    a = w / 2; self.box(-a, a, -d, -.04, -.1, .05, mat, skip="D", lod=FINE); self.quad((-a + .05, -d + .03, .052), (a - .05, -d + .03, .052), (a - .05, -.1, .052), (-a + .05, -.1, .052), mat, tint=96, lod=FINE)


# ---------------------------------------------------------------------------------------------- on flat roofs
@method(Part)
def exhaust_fan(self, r=.35, h=.7, mat="hvac"):
    """Mushroom fan on a square curb."""
    self.box(-r, r, -r, r, 0, h * .35, mat, skip="D", lod=MID); self.revolve(Profile(r * .7, h * .35).to(r * .7, h * .55).to(r * 1.15, h * .6).to(r * 1.1, h * .8).curve(-r * 1.1, h * .2, True, 3), mat, n=(12, 6, 0), lod=MID, caps=False)


@method(Part)
def duct(self, path, w=.6, h=.5, mat="hvac", *, feet=2.4):
    """Air duct along 3-D points (its middle line, square turns, vertical pieces allowed), w wide and h high, with flanges and feet."""
    q = np.asarray(path, float); D = np.diff(q, axis=0); L = np.linalg.norm(D, axis=1); d = np.abs(D / L[:, None]); up = (0, 0, 1) if d[:, 2].max() < .97 else ((0, -1, 0) if d[:, 1].max() < .97 else (1, 0, 0)); flat = up[2] == 0; free = dict(up=up, tol=(0, 0, 0), min_out=(0, 0, 0), path_tol=(0, 0, 0))
    def rect(e): x, y = ((h if flat else w) + e) / 2, ((w if flat else h) + e) / 2; return Profile(-x, -y).to(x, -y).to(x, y).to(-x, y).to(-x, -y)
    self.sweep(q, rect(0), mat, lod=MID, **free)
    for a, v, l in zip(q[:-1], D / L[:, None], L):
        for t in np.arange(.6, l, 1.25): c = a + v * t; self.sweep([c - v * .015, c + v * .015], rect(.05), mat, lod=FINE, **free)
        if feet and abs(v[2]) < .3:
            for t in np.arange(.4, l, feet): c = a + v * t; self.box(c[0] - .05, c[0] + .05, c[1] - .05, c[1] + .05, 0, c[2] - h / 2, "metal_panel_dark", skip="TD", lod=FINE)


@method(Part)
def cooling_tower(self, w=3.0, d=3.0, h=3.2, mat="hvac"):
    """Cooling tower: louvred box with a fan stack, standing on short legs."""
    a, c = w / 2, d / 2; r = min(w, d) * .38; self.box(-a, a, -c, c, .3, h * .84, mat); self.revolve(Profile(r * 1.06, h * .84).to(r, h * .9).to(r * 1.03, h).to(r * .96, h).to(r * .96, h * .93), mat, n=(16, 8, 0), lod=MID, caps=False); t = np.arange(16) * np.pi / 8; self.poly(np.c_[np.cos(t) * r * .97, np.sin(t) * r * .97, np.full(16, h * .93)], "shadow_void", lod=MID)
    for x, y, rot, l in ((0, -c - .01, 0, a), (0, c + .01, 180, a), (a + .01, 0, 90, c), (-a - .01, 0, 270, c)):
        with self.at(x, y, 0, rot=rot, lod=MID) as p: p.quad((-l * .92, 0, .45), (l * .92, 0, .45), (l * .92, 0, h * .62), (-l * .92, 0, h * .62), "louver")
    for x in (-a + .1, a - .1):
        for y in (-c + .1, c - .1): self.box(x - .07, x + .07, y - .07, y + .07, 0, .3, "metal_panel_dark", skip="TD", lod=FINE)


@method(Part)
def roof_hatch(self, w=.9, d=1.1, h=.35):
    """Access hatch."""
    self.box(-w / 2, w / 2, -d / 2, d / 2, 0, h, "roof_membrane", skip="DT", lod=MID); self.box(-w / 2 - .04, w / 2 + .04, -d / 2 - .04, d / 2 + .04, h, h + .06, "aluminium", lod=MID)


@method(Part)
def ladder(self, h, w=.45, mat="aluminium", *, off=.18, above=1.0):
    """Fixed ladder on a wall from z = 0 to h, its rails running `above` metres on."""
    for s in (-1, 1):
        self.pipe([(s * w / 2, -off, 0), (s * w / 2, -off, h + above)], .02, mat, n=(6, 3, 0))
        for z in np.arange(.4, h, 1.8): self.box(s * w / 2 - .02, s * w / 2 + .02, -off, 0, z, z + .05, mat, skip="FB", lod=FINE)
    for z in np.arange(.3, h + .1, .3): self.pipe([(-w / 2, -off, z), (w / 2, -off, z)], .012, mat, n=(4, 0, 0), caps=False, lod=FINE)
