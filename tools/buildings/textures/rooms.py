"""Rooms behind the windows, modelled and lit from scratch, one square picture each.   python -X utf8 rooms.py <out folder> [name…]

Every picture is taken from a point as far in front of the window wall as the room is deep, so that the open front fills the picture and
the back wall its middle half. A point of the room with x, y in -1…1 and depth z in 0…1 is therefore found at (x, y) / (1 + z), whatever
the size of the room, and the shader can project the picture back onto the walls (src/world/buildings/glass.glsl.ts).
Stored as L / (1 + brightest channel), so lamps keep some of their brightness and all of their colour.
"""
import os, sys
import numpy as np, bpy, cv2

R = np.random.default_rng(1)
ORDER = ['office_a', 'office_b', 'meeting', 'class_a', 'class_b', 'lab', 'stacks', 'reading', 'lobby', 'corridor', 'bedroom_a', 'bedroom_b', 'hall', 'lounge']


def mat(name, c, rough=.6, emit=0.0, metal=0.0):
    k = f'{name}{c}{rough}{emit}'
    if k in bpy.data.materials: return bpy.data.materials[k]
    m = bpy.data.materials.new(k); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = emit
    return m


WALL = (.74, .72, .67); WHITE = (.8, .8, .78); WOOD = (.30, .16, .075); PALE = (.52, .37, .22); DARK = (.03, .03, .035); METAL = (.45, .46, .47); CARPET = (.10, .11, .13)


class Room:
    """x to the right, y into the room, z up; the window wall is the plane y = 0 and stays open."""

    def __init__(s, w, h, d, wall=WALL, floor=CARPET, ceiling=(.82, .81, .78), back=None, floor_rough=.8):
        s.w, s.h, s.d = w, h, d
        s.box(-.1, w + .1, 0, d + .1, -.1, 0, mat('floor', floor, floor_rough)); s.box(-.1, w + .1, 0, d + .1, h, h + .1, mat('ceil', ceiling, .9)); W = mat('wall', wall, .85)
        s.box(-.1, 0, 0, d, 0, h, W); s.box(w, w + .1, 0, d, 0, h, W); s.box(-.1, w + .1, d, d + .1, 0, h, mat('wall', back or wall, .85)); base = mat('base', (.12, .11, .1)); s.box(0, .015, 0, d, 0, .1, base); s.box(w - .015, w, 0, d, 0, .1, base); s.box(0, w, d - .015, d, 0, .1, base)

    def box(s, x0, x1, y0, y1, z0, z1, m, rot=0.0, bevel=0.0):
        bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), rotation=(0, 0, np.radians(rot))); o = bpy.context.object; o.scale = (max(x1 - x0, 1e-3), max(y1 - y0, 1e-3), max(z1 - z0, 1e-3)); o.data.materials.append(m)
        if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel / max(o.scale); b.segments = 2
        return o

    def cyl(s, x, y, z0, z1, r, m, r2=None):
        bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=r, radius2=r if r2 is None else r2, depth=z1 - z0, location=(x, y, (z0 + z1) / 2)); bpy.context.object.data.materials.append(m)

    def grid_ceiling(s, step=.6, every=(4, 3), size=(2, 1), power=9.0, colour=(1.0, .97, .90), off=(1, 1)):
        m = mat('tbar', (.6, .6, .58)); nx, ny = int(s.w / step), int(s.d / step); ox, oy = (s.w - nx * step) / 2, (s.d - ny * step) / 2
        for i in range(nx + 1): s.box(ox + i * step - .012, ox + i * step + .012, 0, s.d, s.h - .012, s.h, m)
        for j in range(ny + 1): s.box(0, s.w, oy + j * step - .012, oy + j * step + .012, s.h - .012, s.h, m)
        L = mat('lamp', colour, .5, power)
        for i in range(off[0], nx - size[0] + 1, every[0]):
            for j in range(off[1], ny - size[1] + 1, every[1]): s.box(ox + i * step + .04, ox + (i + size[0]) * step - .04, oy + j * step + .04, oy + (j + size[1]) * step - .04, s.h - .02, s.h - .008, L)

    def door(s, x, m=WOOD, glass=False, side=None):
        f, D = mat('frame', (.35, .34, .32)), mat('door', m, .45); y = s.d
        s.box(x - .06, x + .97, y - .05, y, 0, 2.17, f); s.box(x, x + .91, y - .07, y - .02, .01, 2.11, D); s.cyl(x + .82, y - .1, .98, 1.02, .03, mat('knob', METAL, .3, 0, 1.0))
        if glass: s.box(x + .3, x + .6, y - .075, y - .06, 1.1, 1.9, mat('lite', (.55, .52, .42), .3, .6))

    def desk(s, x, y, w=1.5, d=.75, m=PALE, rot=0, monitor=True, side=1):
        t = mat('top', m, .4); g = mat('leg', (.10, .10, .11), .5); s.box(x, x + w, y, y + d, .71, .745, t, bevel=.006)
        for a, b in ((x + .03, y + .03), (x + w - .07, y + .03), (x + .03, y + d - .07), (x + w - .07, y + d - .07)): s.box(a, a + .04, b, b + .04, 0, .71, g)
        s.box(x + .05, x + .45, y + .05, y + d - .05, .1, .7, mat('ped', (.4, .4, .39)))
        if monitor:
            cx = x + w * float(R.uniform(.4, .65)); s.box(cx - .27, cx + .27, y + d * .55, y + d * .55 + .03, .86, 1.2, mat('screen', DARK, .25)); s.box(cx - .255, cx + .255, y + d * .55 - .004 * side, y + d * .55 + .034 * (side < 0), .875, 1.185, mat('lit', (.30, .42, .62), .3, .8)); s.box(cx - .02, cx + .02, y + d * .55, y + d * .55 + .03, .745, .9, g)
        for _ in range(3): a, b = x + float(R.uniform(.1, w - .35)), y + float(R.uniform(.05, d - .3)); s.box(a, a + .21, b, b + .29, .745, .745 + float(R.uniform(.004, .06)), mat('paper', tuple(float(v) for v in R.uniform(.35, .85, 3)), .8), rot=float(R.uniform(-20, 20)))

    def chair(s, x, y, m=(.05, .06, .09), rot=0.0, legs=True, h=.46):
        c = mat('seat', m, .7); a = np.radians(rot); p = lambda u, v: (x + u * np.cos(a) - v * np.sin(a), y + u * np.sin(a) + v * np.cos(a)); g = mat('leg', (.25, .25, .26), .35, 0, .8)
        q = p(0, 0); s.box(q[0] - .23, q[0] + .23, q[1] - .22, q[1] + .22, h - .05, h, c, rot, .02); q = p(0, .22); s.box(q[0] - .22, q[0] + .22, q[1] - .02, q[1] + .02, h + .1, h + .5, c, rot, .02); s.cyl(*p(0, 0), .06, h - .05, .03, g)
        for u in (-.2, .2):
            for v in (-.19, .19): q = p(u, v); s.cyl(q[0], q[1], 0, h - .04, .012, g)

    def shelf(s, x0, x1, y0, y1, z1, rows, m=WOOD, axis='x', fill=.9, bright=1.0):
        t = mat('shelf', m, .5); s.box(x0, x1, y0, y1, 0, .08, t); s.box(x0, x1, y0, y1, z1 - .03, z1, t); H = (z1 - .11) / rows; along = (x0, x1) if axis == 'x' else (y0, y1)
        ends = [(x0, x0 + .025), (x1 - .025, x1)] if axis == 'x' else [(y0, y0 + .025), (y1 - .025, y1)]
        for a, b in ends: s.box(*((a, b, y0, y1) if axis == 'x' else (x0, x1, a, b)), 0, z1, t)
        for r in range(rows):
            z = .08 + r * H; s.box(x0, x1, y0, y1, z - .012, z + .012, t); p = along[0] + .04
            while p < along[1] - .06:
                if R.random() > fill: p += float(R.uniform(.1, .5)); continue
                n = float(R.uniform(.10, .32)); n = min(n, along[1] - .04 - p); hh = H * float(R.uniform(.62, .88)); base = int(R.integers(8)); col = [(.26, .06, .05), (.05, .11, .22), (.06, .17, .10), (.42, .34, .22), (.13, .12, .12), (.55, .50, .42), (.30, .18, .08), (.12, .20, .30)][base]; c = tuple(float(np.clip(v * R.uniform(.6, 1.4) * bright, .01, .8)) for v in col); k = .03
                s.box(*((p, p + n, y0 + k, y1 - k) if axis == 'x' else (x0 + k, x1 - k, p, p + n)), z + .012, z + .012 + hh, mat('book', tuple(round(v, 2) for v in c), .7)); p += n + .004

    def board(s, x0, x1, z0=.95, z1=2.1, c=(.85, .86, .86), y=None):
        y = s.d if y is None else y; s.box(x0 - .03, x1 + .03, y - .03, y, z0 - .03, z1 + .03, mat('alu', METAL, .4, 0, .8)); s.box(x0, x1, y - .035, y - .02, z0, z1, mat('board', c, .25))

    def picture(s, x, z, w, h, side='back'):
        quiet = [(.42, .36, .27), (.16, .22, .27), (.3, .33, .27), (.45, .42, .36), (.24, .16, .1), (.12, .17, .13), (.36, .2, .11), (.09, .13, .2)]; c, c2 = (tuple(round(q * float(R.uniform(.8, 1.2)), 2) for q in quiet[int(k)]) for k in R.choice(len(quiet), 2, replace=False)); f = mat('pf', (.06, .05, .04), .4); m = mat('pic', c, .6); m2 = mat('pic', c2, .6)
        if side == 'back': s.box(x, x + w, s.d - .03, s.d, z, z + h, f); s.box(x + .04, x + w - .04, s.d - .036, s.d - .02, z + .04, z + h - .04, m); s.box(x + .04, x + w * .6, s.d - .04, s.d - .02, z + .04, z + h * .5, m2)
        else: a, b = (0, .03) if side == 'left' else (s.w - .03, s.w); s.box(a, b, x, x + w, z, z + h, f); a, b = (.02, .036) if side == 'left' else (s.w - .036, s.w - .02); s.box(a, b, x + .04, x + w - .04, z + .04, z + h - .04, m)

    def plant(s, x, y, h=1.1):
        s.cyl(x, y, 0, .35, .16, mat('pot', (.5, .47, .42)), .2)
        for _ in range(26): R.uniform(0, 6.3), R.uniform(.02, .32), R.uniform(.4, h)   # keeps the row of random numbers, and with it everything else in the room
        q = np.random.default_rng(int(x * 100)); V, F = [], []
        for k in range(6):   # stems that lean outwards, with long pointed leaves that hang over
            a0, lean, top = k * 1.05 + float(q.uniform(-.3, .3)), float(q.uniform(.05, .20)) * (.6 + .4 * h), h * float(q.uniform(.78, 1.0)); s.cyl(x + .03 * np.cos(a0), y + .03 * np.sin(a0), .3, .3 + (top - .3) * .5, .008, mat('stem', (.13, .09, .05), .7))
            for i in range(int(9 + 7 * h)):
                t = float(q.uniform(.22, 1)); a = i * 2.4 + float(q.uniform(-.4, .4)); up = float(q.uniform(-.25, .55)) + .5 * (t > .92); n = float(q.uniform(.15, .25)); w = n * float(q.uniform(.17, .23)); o = np.array([x + lean * t * t * np.cos(a0), y + lean * t * t * np.sin(a0), .3 + (top - .3) * t]); d = np.array([np.cos(a), np.sin(a), 0]); c = np.array([-np.sin(a), np.cos(a), float(q.uniform(-.5, .5))]); b = len(V)
                for u, v in ((.12, .12), (.3, .75), (.5, 1), (.7, .85), (.87, .45), (1.02, .03)): m = o + d * n * u * np.cos(up) + np.array([0, 0, n * (u * np.sin(up) - .45 * u * u)]); V += [tuple(m - c * w * v), tuple(m + np.array([0, 0, -.12 * w * v])), tuple(m + c * w * v)]
                F += [(b + e * 3 + g, b + e * 3 + g + 1, b + e * 3 + g + 4, b + e * 3 + g + 3) for e in range(5) for g in range(2)]
        me = bpy.data.meshes.new('plant'); me.from_pydata([tuple(float(c) for c in v) for v in V], [], F); o = bpy.data.objects.new('plant', me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat('leaf', (.075, .17, .05), .45))

    def lamp(s, x, y, z, colour=(1.0, .72, .42), power=14.0, r=.14):
        s.cyl(x, y, z, z + .22, r, mat('shade', colour, .8, power), r * .7); s.cyl(x, y, z - .28, z, .015, mat('leg', (.1, .1, .11), .5)); s.cyl(x, y, z - .3, z - .28, .09, mat('leg', (.1, .1, .11), .5))

    def sofa(s, x, y, w=1.8, rot=0, c=(.12, .17, .24)):
        m = mat('sofa', c, .9); s.box(x, x + w, y, y + .85, .12, .43, m, bevel=.05); s.box(x, x + w, y + .62, y + .85, .4, .82, m, bevel=.05); s.box(x, x + .18, y, y + .85, .12, .62, m, bevel=.05); s.box(x + w - .18, x + w, y, y + .85, .12, .62, m, bevel=.05)


def office_a():
    r = Room(3.8, 2.75, 4.6); r.grid_ceiling(every=(3, 4), off=(1, 1)); r.door(2.5); r.shelf(.02, .34, 1.6, 4.3, 2.1, 6, axis='y'); r.desk(1.9, 1.3, 1.6); r.chair(2.7, 2.4, rot=0); r.chair(2.3, .7, (.22, .07, .06), 180); r.board(.6, 2.0); r.picture(1.6, 1.3, .8, .6, 'right'); r.plant(3.45, .5); r.desk(2.95, 3.0, .75, 1.2, monitor=False); return r
def office_b():
    r = Room(4.2, 2.75, 4.8, wall=(.66, .68, .68)); r.grid_ceiling(every=(3, 4), off=(2, 2)); r.door(.4); r.desk(.25, 1.0, 1.5); r.desk(2.4, 1.0, 1.5, side=-1); r.chair(1.0, 2.1); r.chair(3.1, 2.1, rot=20); r.shelf(1.8, 3.9, 4.45, 4.78, 1.9, 5); r.picture(1.2, 1.4, .9, .65, 'left'); r.picture(2.4, 1.3, .7, .9, 'right'); r.box(3.3, 3.8, 2.9, 3.5, 0, 1.32, mat('cab', (.36, .36, .35), .4)); return r
def meeting():
    r = Room(5.2, 2.8, 5.0, wall=(.72, .70, .64), back=(.20, .26, .32)); r.grid_ceiling(every=(4, 3), off=(1, 2), colour=(1, .93, .82)); r.box(1.2, 4.0, 1.5, 3.1, .71, .75, mat('table', WOOD, .25), bevel=.01); r.box(1.9, 3.3, 2.1, 2.5, 0, .71, mat('leg', (.10, .10, .11), .5))
    for x in (1.6, 2.6, 3.6): r.chair(x, 1.1, rot=180); r.chair(x, 3.5)
    r.board(1.0, 3.2, 1.0, 2.2, (.07, .08, .09)); r.door(4.0, glass=True); r.plant(.4, 4.5, 1.4); r.picture(1.5, 1.2, 1.3, .9, 'right'); return r
def class_a():
    r = Room(8.0, 3.1, 7.0, floor=(.24, .22, .19), floor_rough=.35); r.grid_ceiling(every=(4, 3), off=(1, 1)); r.board(1.4, 5.8, .9, 2.2); r.door(6.7, glass=True); r.box(2.2, 4.6, 6.86, 6.9, 1.2, 2.75, mat('screenw', (.85, .85, .84), .9))
    for j in range(4):
        for i in range(3): x, y = .6 + i * 2.4, .7 + j * 1.35; r.box(x, x + 1.8, y, y + .55, .72, .75, mat('top', PALE, .4)); r.box(x + .05, x + .09, y + .1, y + .5, 0, .72, mat('leg', METAL, .4)); r.box(x + 1.7, x + 1.74, y + .1, y + .5, 0, .72, mat('leg', METAL, .4)); r.chair(x + .45, y - .25, (.05, .10, .22), 180); r.chair(x + 1.3, y - .25, (.05, .10, .22), 180)
    return r
def class_b():
    r = Room(9.0, 3.4, 8.0, wall=(.70, .67, .60), floor=(.16, .12, .09), back=(.62, .58, .5)); r.grid_ceiling(every=(5, 4), off=(2, 1), size=(3, 1)); r.board(2.2, 6.8, .9, 2.4, (.05, .12, .09)); r.door(.5); r.door(7.6)
    for j in range(5):
        r.box(.8, 8.2, 1.0 + j * 1.05, 1.35 + j * 1.05, .73, .77, mat('top', WOOD, .3)); r.box(.8, 8.2, 1.3 + j * 1.05, 1.33 + j * 1.05, .2, .73, mat('modesty', PALE, .5))
        for i in range(9): r.chair(1.2 + i * .82, .7 + j * 1.05, (.30, .07, .05), 180)
    r.box(4.0, 5.0, 7.0, 7.5, 0, 1.1, mat('lectern', WOOD, .4)); return r
def lab():
    r = Room(6.6, 2.9, 7.0, wall=(.76, .77, .76), floor=(.42, .42, .40), floor_rough=.3); r.grid_ceiling(every=(3, 3), off=(1, 1), colour=(.95, 1, 1), power=10); top, cab = mat('epoxy', (.03, .03, .032), .3), mat('cabw', (.62, .60, .54), .5)
    for x in (.9, 3.7):
        r.box(x, x + 1.5, .9, 5.4, .05, .87, cab); r.box(x - .02, x + 1.52, .88, 5.42, .87, .91, top)
        for z in (1.35, 1.75): r.box(x + .6, x + .9, .95, 5.35, z, z + .025, mat('shelfg', (.5, .5, .48), .4))
        for k in range(26): a, z = float(R.uniform(1.0, 5.2)), float(R.choice([.91, 1.375, 1.775])); dx = float(R.uniform(.1, 1.35)) if z < 1 else float(R.uniform(.62, .82)); c = [(.75, .75, .72), (.10, .20, .45), (.55, .30, .06), (.65, .66, .62), (.08, .08, .09)][int(R.integers(5))]; r.cyl(x + dx, a, z, z + float(R.uniform(.08, .28)), float(R.uniform(.03, .07)), mat('bottle', c, .25))
        for y in (1.0, 5.2): r.box(x + .55, x + .6, y, y + .04, .9, 1.8, mat('leg', METAL, .4)); r.box(x + .9, x + .95, y, y + .04, .9, 1.8, mat('leg', METAL, .4))
    for y in (1.6, 3.2, 4.6): r.cyl(2.9, y, .55, .6, .17, mat('stool', (.08, .08, .09), .5)); r.cyl(2.9, y, 0, .55, .025, mat('leg', METAL, .4))
    r.box(1.2, 3.4, 6.2, 7.0, 0, 2.5, cab); r.box(1.35, 3.25, 6.18, 6.3, .95, 1.95, mat('hood', (.10, .13, .14), .15)); r.door(5.2, glass=True); return r
def stacks():
    r = Room(6.4, 2.8, 8.0, wall=(.70, .67, .58), floor=(.14, .13, .12)); r.grid_ceiling(every=(4, 2), off=(1, 0), size=(1, 2), colour=(1, .95, .85), power=10)
    for x in (.35, 1.75, 3.15, 4.55, 5.85): r.shelf(x, x + .5, 1.4, 7.0, 2.25, 6, (.32, .30, .27), 'y', .93, 1.25)
    r.shelf(1.0, 5.6, 7.7, 7.98, 2.25, 6, (.32, .30, .27), 'x', .95, 1.25); return r
def reading():
    r = Room(8.4, 4.0, 8.0, wall=(.62, .56, .44), floor=(.17, .09, .05), ceiling=(.72, .70, .64), floor_rough=.35); r.shelf(.5, 7.9, 7.6, 7.98, 2.6, 7, WOOD, 'x', .95, 1.1); r.shelf(.02, .4, 1.5, 7.0, 2.6, 7, WOOD, 'y', .95, 1.1); r.shelf(8.0, 8.38, 1.5, 7.0, 2.6, 7, WOOD, 'y', .95, 1.1)
    for y in (1.6, 4.2):
        r.box(1.6, 6.8, y, y + 1.2, .72, .77, mat('table', WOOD, .22))
        for x in (1.8, 6.5): r.box(x, x + .1, y + .1, y + 1.1, 0, .72, mat('tl', WOOD, .4))
        for x in (2.5, 4.2, 5.9): r.lamp(x, y + .6, 1.08, (1, .75, .42), 16, .16)
        for i in range(6): r.chair(2.0 + i * .88, y - .3, WOOD, 180); r.chair(2.0 + i * .88, y + 1.5, WOOD)
    for x in (2.1, 4.2, 6.3): r.cyl(x, 4.0, 3.0, 3.3, .30, mat('pendant', (1, .84, .6), .8, 9.0), .22); r.cyl(x, 4.0, 3.3, 4.0, .012, mat('leg', (.1, .1, .11), .5))
    r.picture(3.4, 2.85, 1.5, .9); return r
def lobby():
    r = Room(9.0, 4.6, 9.0, wall=(.72, .70, .66), floor=(.36, .33, .28), back=(.30, .19, .10), floor_rough=.18); L = mat('down', (1, .88, .70), .5, 40.0)
    for i in range(6):
        for j in range(5): r.cyl(1 + i * 1.4, 1.2 + j * 1.7, 4.58, 4.6, .11, L)
    for x in (1.6, 7.2): r.box(x, x + .5, 4.0, 4.5, 0, 4.6, mat('col', (.68, .66, .62), .5))
    r.sofa(2.6, 2.4, 2.1); r.sofa(5.0, 2.4, 1.6, c=(.36, .12, .06)); r.box(3.2, 4.6, 1.4, 2.0, .3, .36, mat('ct', PALE, .3)); r.box(3.35, 4.45, 1.5, 1.9, 0, .3, mat('leg', (.10, .10, .11), .5)); r.box(3.4, 6.6, 6.6, 7.3, 0, 1.08, mat('desk', (.55, .53, .5), .3)); r.box(3.3, 6.7, 6.5, 7.4, 1.08, 1.13, mat('stone', (.05, .05, .055), .15)); r.plant(8.3, 1.2, 1.9); r.plant(.8, 6.4, 1.9)
    for k in range(3): r.picture(1.0 + k * 2.9, 1.7, 1.4, 1.0)
    r.door(7.9, glass=True); return r
def corridor():
    r = Room(3.4, 2.75, 3.0, wall=(.76, .73, .66), floor=(.38, .35, .30), floor_rough=.2); r.grid_ceiling(every=(3, 3), off=(1, 1), size=(2, 1), power=9); r.door(.35); r.door(2.0, glass=True); r.board(1.42, 1.86, 1.1, 1.9, (.30, .20, .10)); r.box(1.5, 1.8, 2.72, 3.0, .85, 1.25, mat('fountain', METAL, .3, 0, .8)); return r
def bedroom_a():
    r = Room(3.4, 2.55, 4.4, wall=(.74, .69, .58), floor=(.20, .12, .07)); b, q = mat('bedw', PALE, .5), mat('quilt', (.10, .16, .30), .95); r.box(.05, 1.05, 1.9, 4.0, .1, .55, b); r.box(.05, 1.05, 1.9, 4.0, .55, .75, q, bevel=.05); r.box(.15, .95, 3.5, 3.95, .74, .9, mat('pillow', WHITE, .95), bevel=.05); r.desk(2.0, 2.6, 1.3, .65); r.chair(2.6, 2.3, (.15, .12, .1), 180); r.lamp(3.0, 3.0, 1.05, power=30); r.lamp(.25, 1.6, 1.0, power=22)
    r.box(.05, .5, 1.35, 1.8, 0, .7, b); r.door(1.2, (.6, .55, .45)); r.picture(2.2, 1.35, .9, .7); r.picture(2.2, 1.3, .7, .9, 'left'); r.picture(1.2, 1.3, 1.0, .7, 'right'); r.cyl(1.7, 2.2, 2.42, 2.55, .2, mat('dome', (1, .84, .62), .8, 10.0)); return r
def bedroom_b():
    r = Room(3.8, 2.55, 4.2, wall=(.68, .70, .70), floor=(.15, .15, .17)); q = mat('quilt', (.45, .12, .10), .95); b = mat('bedw', (.6, .58, .54), .5); r.box(2.7, 3.75, 1.6, 3.7, .1, .5, b); r.box(2.7, 3.75, 1.6, 3.7, .5, .72, q, bevel=.05); r.box(2.8, 3.65, 3.2, 3.65, .7, .87, mat('pillow', WHITE, .95), bevel=.05); r.shelf(.02, .3, 2.6, 4.0, 1.8, 5, PALE, 'y', .7, 1.3); r.desk(.05, 1.0, .65, 1.3, monitor=False); r.lamp(.35, 1.4, 1.05, power=26); r.chair(1.0, 1.6, rot=90)
    r.door(1.4, (.6, .55, .45)); r.picture(2.8, 1.3, .7, .9); r.picture(2.0, 1.45, 1.1, .75, 'right'); r.cyl(1.9, 2.0, 2.44, 2.55, .2, mat('dome', (1, .86, .66), .8, 12.0)); return r
def hall():
    r = Room(10, 7.0, 12, wall=(.70, .66, .56), floor=(.13, .07, .045), ceiling=(.24, .15, .08), back=(.60, .55, .45)); w = mat('pew', (.20, .10, .05), .35)
    for j in range(8):
        for x in (.6, 5.5): r.box(x, x + 3.9, 1.2 + j * 1.1, 1.6 + j * 1.1, .42, .46, w); r.box(x, x + 3.9, 1.6 + j * 1.1, 1.65 + j * 1.1, .42, .95, w); r.box(x, x + .06, 1.2 + j * 1.1, 1.65 + j * 1.1, 0, .95, w); r.box(x + 3.84, x + 3.9, 1.2 + j * 1.1, 1.65 + j * 1.1, 0, .95, w)
    for j in range(3):
        for x in (2.5, 7.5): r.cyl(x, 2.4 + j * 3.4, 4.2, 4.8, .34, mat('lantern', (1, .76, .45), .8, 16.0), .3); r.cyl(x, 2.4 + j * 3.4, 4.8, 7, .02, mat('leg', (.1, .1, .11), .5))
        r.box(0, 10, 2.2 + j * 3.4, 2.5 + j * 3.4, 6.5, 7.0, mat('beam', (.14, .08, .045), .5))
    r.box(3.6, 6.4, 11.0, 11.8, 0, .5, mat('step', (.45, .42, .36), .5)); r.box(4.2, 5.8, 11.5, 11.9, .5, 1.5, w); P = mat('panel', (.27, .15, .075), .5)   # a wooden back wall, no cross: law school and student centre use this picture too
    for k in range(6): r.box(3.0 + k * .67, 3.65 + k * .67, 11.93, 11.98, .5, 4.4, P)
    return r
def lounge():
    r = Room(6.4, 2.9, 6.0, wall=(.66, .60, .48), floor=(.16, .10, .07), back=(.26, .30, .26)); r.sofa(1.0, 2.6, 2.2, c=(.30, .27, .22)); r.sofa(3.8, 2.6, 1.6, c=(.10, .15, .20)); r.box(1.6, 3.2, 1.4, 2.0, .36, .42, mat('ct', WOOD, .3)); r.box(1.75, 3.05, 1.5, 1.9, 0, .36, mat('ct', WOOD, .3)); r.shelf(.3, 2.4, 5.65, 5.98, 2.1, 5, WOOD, 'x', .8, 1.2); r.board(3.0, 4.8, 1.1, 2.1, (.03, .035, .045)); r.door(5.2); r.lamp(3.5, 3.4, 1.35, power=26, r=.2); r.lamp(.6, 3.3, 1.35, power=26, r=.2); r.plant(5.9, 1.0, 1.7)
    for x in (1.6, 3.2, 4.8):
        for y in (1.5, 3.4, 5.0): r.cyl(x, y, 2.88, 2.9, .09, mat('down', (1, .85, .64), .5, 38.0))
    r.picture(1.8, 1.4, 1.2, .8, 'left'); r.picture(2.4, 1.4, 1.2, .8, 'right'); return r


def render(name, out, res=640):
    global R
    R = np.random.default_rng(sum(map(ord, name))); bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; r = globals()[name]()
    cam = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', cam); s.collection.objects.link(o); s.camera = o; o.location = (r.w / 2, -r.d, r.h / 2); o.rotation_euler = (np.pi / 2, 0, 0); cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 36; cam.lens = 36 * r.d / r.w; cam.clip_start = .05
    s.render.resolution_x = res; s.render.resolution_y = int(round(res * r.h / r.w)); s.render.engine = 'CYCLES'; s.cycles.samples = 256; s.cycles.use_denoising = True; s.cycles.max_bounces = 8; s.world = bpy.data.worlds.new('w'); s.world.use_nodes = True; s.world.node_tree.nodes['Background'].inputs[1].default_value = 0
    try:
        bpy.ops.preferences.addon_enable(module='cycles') if 'cycles' not in bpy.context.preferences.addons else None; p = bpy.context.preferences.addons['cycles'].preferences
        for t in ('OPTIX', 'CUDA'):
            try: p.compute_device_type = t; p.get_devices(); break
            except TypeError: continue
        for d in p.devices: d.use = True
        s.cycles.device = 'GPU'
    except Exception as e: print('CPU rendering:', e)
    f = os.path.join(os.path.abspath(out), name); s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_depth = '32'; s.render.filepath = f + '.exr'; s.view_settings.view_transform = 'Raw'; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(f + '.exr'); a = np.array(im.pixels[:], np.float32).reshape(im.size[1], im.size[0], -1)[::-1, :, :3]; os.remove(f + '.exr')
    a = np.maximum(a, 0); mid = a[a.shape[0] // 4:3 * a.shape[0] // 4, res // 4:3 * res // 4]; k = .42 / np.median(mid.mean(2)); a = a * k; x = a / (1 + a.max(2, keepdims=True)); x = cv2.resize(x, (512, 512), interpolation=cv2.INTER_AREA)
    y = np.where(x <= .0031308, x * 12.92, 1.055 * np.power(np.maximum(x, 1e-6), 1 / 2.4) - .055); cv2.imwrite(f + '.png', (np.clip(y, 0, 1)[:, :, ::-1] * 255 + .5).astype(np.uint8)); print(name, 'gain', round(float(k), 3))


if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for n in sys.argv[2:] or ORDER: render(n, out)
