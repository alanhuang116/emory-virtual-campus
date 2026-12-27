"""Bicycles and the flying disc. Parts are modelled in the frame of src/play/contracts.ts: metres, origin on the ground under the middle, +Z forward, +X left.

Styles: "city" (three-speed hub, mudguards, carrier; the one that can be ridden, in separate parts), "step" (low entry, basket) and "trail" (flat bar, suspension fork, wide tyres).
Detail d: 0 the bicycle under the player (about 12 k triangles), 1 parked and near, 2 middle, 3 far, 4 very far. No brand marks."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import *
from materials import ID as I
from furniture import thin
REG = {}
WB = 1.06; ZF, ZR = WB / 2, -WB / 2; BB = np.array([0, .285, -.084]); CR = .17; STANCE = .135; HA = np.radians(70.5); SA = np.radians(72.5)
AX = np.array([0, np.sin(HA), -np.cos(HA)]); FW = np.array([0, np.cos(HA), np.sin(HA)]); P0 = np.array([0, .345, ZF]) - FW * .05          # steering axis: point level with the front axle, direction up, and the forward normal
SV = np.array([0, np.sin(SA), -np.cos(SA)]); PIVOT = P0 + AX * .40; RAD = dict(city=.345, step=.345, trail=.352)
ax = lambda t, f=0., x=0.: P0 + AX * t + FW * f + np.array([x, 0, 0]); st = lambda t, x=0.: BB + SV * t + np.array([x, 0, 0])
CLAMP = ax(.665, .075); GRIP = np.array([.309, 1.033, .172]); SEAT = np.array([0, .962, -.300])
X = lambda *a: a


def P(d, *v): return v[min(d, len(v) - 1)]
def tb(p, r, d, m, n=10, **k): t = tube(p, r, P(d, n, max(5, n * 2 // 3), 5, 3, 3), m, **{"cap": d < 2, **k}); return thin(t, float(np.min(r))) if d >= 2 else t
def two(f): return [f(s) for s in (-1, 1)]
def wire(p, d, r=.0024, m=None): return thin(tube(spline(p, P(d, 4, 2)) if len(p) > 2 else p, r, P(d, 4, 3), I["trim"] if m is None else m, cap=False), r)
def turn(prof, n, m, cap=False, **k): return lathe(prof, n, m, cap=cap, **k).rz(-90)              # turned about the X axis; the profile is (radius, x)
def steer(m): return m.move(*-PIVOT).rx(90 - 70.5)                           # bicycle frame -> frame of the steering node (its own Y is the steering axis)


def wheel(d, style="city", rear=False):
    n = P(d, 46, 24, 14, 9, 6); R = RAD[style]; w = .0265 if style == "trail" else .0172; rb = .311; m = []; k, g = I["bikerubber"], I["gum"] if style != "trail" else I["bikerubber"]; al = I["rim"] if d < 3 else I["rimfar"]
    h = R - rb; pr = [(rb, -.011), (rb + h * .42, -w), (rb + h * .78, -w * .80), (R - .002, -w * .34), (R, 0), (R - .002, w * .34), (rb + h * .78, w * .80), (rb + h * .42, w), (rb, .011)]
    if d == 0: m += [turn(pr[2:7], n, k), turn(pr[:3], n, g), turn(pr[6:], n, g)]
    elif d == 1: m += [turn(pr[1:8:2], n, k), turn([pr[0], pr[1]], n, g), turn([pr[7], pr[8]], n, g)]
    else: m.append(tube([(0, (R - w) * np.sin(a), (R - w) * np.cos(a)) for a in np.arange(n) / n * 2 * np.pi], w, P(d, 0, 0, 4, 3, 3), k, closed=True))
    if d < 3: m.append(turn(P(d, [(rb + .001, .0112), (.299, .0118), (.291, .0075), (.2885, 0), (.291, -.0075), (.299, -.0118), (rb + .001, -.0112)], [(rb + .001, .0112), (.298, .0118), (.289, 0), (.298, -.0118), (rb + .001, -.0112)], [(rb, .011), (.289, 0), (rb, -.011)]), n, al, cap=False))
    if d < 2:
        hr = .036 if rear and style != "trail" else .021; b = .031 if rear and style != "trail" else .012; m.append(turn([(0, -.044), (.010, -.044), (.010, -.034), (hr - .003, -.032), (hr, -.030), (hr, -.026), (b, -.021), (b, .021), (hr, .026), (hr, .030), (hr - .003, .032), (.010, .034), (.010, .044), (0, .044)] if d == 0 else [(.010, -.044), (hr, -.029), (b, -.02), (b, .02), (hr, .029), (.010, .044)], P(d, 16, 8), I["aluminium"], cap=False)); N = P(d, 32, 20)
        for i in range(N):                                                       # crossed spokes, alternately to the left and the right flange
            s = 1 if i % 2 else -1; q = 1 if (i // 2) % 2 else -1; a = 2 * np.pi * i / N; f = a - q * 1.25; m.append(thin(tube([(s * .028, (hr - .003) * np.sin(f), (hr - .003) * np.cos(f)), (s * .003, .291 * np.sin(a), .291 * np.cos(a))], .00095, 3, I["steel"], cap=False), .0012))
        if d == 0: m += [rod((0, .291 * np.sin(1.7), .291 * np.cos(1.7)), (0, .262 * np.sin(1.7), .262 * np.cos(1.7)), .003, 5, I["gloss"])] + [box(.012, .062, .026, .004, I["amber"], (0, .19, 0)).rx(a) for a in (40, 220)]
        if style == "trail": m.append(turn([(.045, .040), (.085, .040), (.085, .0385), (.045, .0385)], P(d, 24, 14), I["disc"], cap=False))
        if rear: m.append(ringgear(.0384, .026, 19, d).move(-.045, 0, 0))
    elif d == 2:
        for s in (0, 180): v = disc(10, .288, I["shade"]).rz(-90).ry(s); v.T[:] = (.52, 0); m.append(v)
    return join(m)


def ringgear(r, ri, teeth, d, th=.0024, mat=None):
    n = P(d, teeth * 2, 16); a = np.arange(n) / n * 2 * np.pi; ro = np.where(np.arange(n) % 2 == 0, r + .0045, r - .0035) if d == 0 else np.full(n, r + .002); q = []
    for i in range(n):
        j = (i + 1) % n; p = lambda k, rr, x: (x, rr * np.sin(a[k]), rr * np.cos(a[k])); q += [[p(i, ri, -th), p(j, ri, -th), p(j, ro[j], -th), p(i, ro[i], -th)], [p(j, ri, th), p(i, ri, th), p(i, ro[i], th), p(j, ro[j], th)]] + ([[p(i, ro[i], -th), p(j, ro[j], -th), p(j, ro[j], th), p(i, ro[i], th)]] if d == 0 else [])
    return Mesh(q, None, I["disc"] if mat is None else mat, 0, 20.)


def shell(c, r, a0, a1, d, mat, w=.024, crown=.012, t=.0012):
    """Mudguard round the axle c between two angles (degrees; 0 = ahead, 90 = up)."""
    nu, nv = P(d, 4, 3, 1, 1), P(d, 19, 12, 6, 4); f = lambda o: (lambda u, v: (lambda x, a, rr: (x, c[1] + rr * np.sin(a), c[2] + rr * np.cos(a)))((u - .5) * 2 * w, np.radians(a0 + (a1 - a0) * v), r - crown * (2 * u - 1) ** 2 + o)); return join([grid(f(0), nu, nv, mat, S=80).flipped(), grid(f(-t), nu, nv, mat, S=80)])


def arm(a, b, ra, rb_, th, d, mat):
    """Flat tapered lever in the YZ plane from a to b with round ends, th thick across X."""
    a, b = np.asarray(a, float), np.asarray(b, float); u = (b - a)[1:]; l = np.hypot(*u); g = np.arctan2(u[0], u[1]); n = P(d, 6, 3, 2); o = [(l + rb_ * np.cos(t), rb_ * np.sin(t)) for t in np.linspace(-np.pi / 2, np.pi / 2, n + 1)] + [(ra * np.cos(t), ra * np.sin(t)) for t in np.linspace(np.pi / 2, 3 * np.pi / 2, n + 1)]
    return prism([(np.cos(g) * x - np.sin(g) * y, np.sin(g) * x + np.cos(g) * y) for x, y in o], th, mat, .003 if d == 0 else 0).ry(-90).scale(1, 1, 1).move((a[0] + b[0]) / 2, a[1], a[2]) if False else prism([(np.sin(g) * x + np.cos(g) * y, np.cos(g) * x - np.sin(g) * y) for x, y in o], th, mat, .003 if d == 0 else 0).tf([[0, 0, 1], [1, 0, 0], [0, 1, 0]]).move((a[0] + b[0]) / 2, a[1], a[2])


def saddle(d, mat, top=SEAT):
    nu, nv = P(d, 12, 6, 4, 2), P(d, 14, 8, 4, 2); L = .275
    def f(u, v, drop=1.):                                                        # v: tail 0 … nose 1, u across
        w = .078 * np.interp(v, [0, .12, .3, .5, .7, .9, 1], [.72, .97, 1, .70, .36, .26, .17]); s = 2 * u - 1; h = .012 * (1 - v) ** 2 - .006 * np.sin(np.pi * v) + .004 * v - .030 * abs(s) ** 3.4 * drop - .014 * max(0, (v - .86) / .14) ** 2 - .008 * max(0, (.12 - v) / .12) ** 2; return (-s * w, top[1] + h, top[2] - .125 + L * v)
    m = [grid(f, nu, nv, mat, uv=(.17, .28), S=85)]; k = I["trim"]
    if d < 3: m.append(grid(lambda u, v: (lambda p: (p[0] * .94, min(p[1] - .005, top[1] - .018), top[2] + (p[2] - top[2]) * .955))(f(1 - u, v)), max(2, nu // 2), nv // 2 if d else nv, k))
    if d == 0:
        for s in (-1, 1): m.append(tube(spline([(s * .012, top[1] - .022, top[2] + .125), (s * .020, top[1] - .038, top[2] + .07), (s * .022, top[1] - .045, top[2]), (s * .030, top[1] - .045, top[2] - .05), (s * .046, top[1] - .026, top[2] - .095)], 3), .0035, 6, I["steel"], cap=False)); t = np.linspace(0, 1, 20); m.append(tube(np.c_[s * .052 + .015 * np.cos(t * 6 * np.pi), top[1] - .024 - .036 * t, top[2] - .098 + .015 * np.sin(t * 6 * np.pi)], .0028, 4, I["steel"], cap=False))
    return join(m)


# The stand: plates above and below both chain stays with a bolt through them, under them a cast body, and in that the leg turns about an axis a little askew. Down it stands out to the left and a little ahead, against its stop;
# folded, SWING degrees further, it lies along the left chain stay, inside the crank and clear of the heel. src/world/props/rides.ts has the same numbers.
STAND = np.array([.040, .2655, -.150]); LEG = np.array([.105, -.2529, .018]); HINGE = np.array([.9755, .1569, -.1546]) / np.linalg.norm([.9755, .1569, -.1546]); SWING = 104.1


def mount(d):
    """What holds the stand and stays with the frame."""
    al = I["aluminium"]; b = .004 if d == 0 else 0; on = lambda m, y: m.rx(8.1).move(0, y, STAND[2])
    m = [on(box(.070, .0045, .036, 0, al), .2781), on(box(.044, .0265, .034, b, al, (.007, 0, 0)), .2520), tube([STAND - HINGE * .016, STAND - HINGE * .0065], .0122, P(d, 12, 7), al)]
    if d == 0: m += [on(box(.052, .0035, .028, 0, al), .3055), on(lathe([(.0078, 0), (.0078, .0050), (.0066, .0058), (0, .0058)], 6, I["steel"], cap=False), .3088)]
    return join(m)


def stand(d):
    """The leg, as it stands; origin on the hinge."""
    n = P(d, 10, 6, 4, 3); al = I["aluminium"]; m = [tube([(0, 0, 0), LEG * .08, LEG * .90], [.0086, .0082, .0070], n, al), tube([LEG * .885, LEG * .905, LEG * .985, LEG], [.0090, .0105, .0105, .0086], n, I["trim"])] if d < 2 else [tube([(0, 0, 0), LEG * .90], .0078, n, al), tube([LEG * .89, LEG], .0105, n, I["trim"])]
    if d < 2: m += [tube([HINGE * -.0062, HINGE * .0095], .0118, P(d, 12, 7), al)] + ([tube([HINGE * .0095, HINGE * .0135], .0070, 6, I["steel"])] if d == 0 else [])
    return join(m)


def folded(d): c, s = np.cos(np.radians(SWING)), np.sin(np.radians(SWING)); x, y, z = HINGE; K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return stand(d).tf(np.eye(3) + s * K + (1 - c) * K @ K).move(*STAND)


def frame(d, style="city"):
    pt = I["bikepaint"]; al = I["aluminium"]; k = I["trim"]; n = 12; m = []; R = RAD[style]; hub = lambda x: (x, .345, ZR); q = P(d, 1., 1., 1.1, 1.3, 1.5)
    stop, h0, h1 = (.50, .402, .555) if style == "city" else (.44, .402, .575) if style == "step" else (.42, .43, .55)
    m.append(tb([BB, st(stop)], .0145 * q, d, pt, n)); m.append(tb([ax(h0), ax(h1)], .0182 * q, d, pt, n))
    if style == "step": m += [tb(spline([ax(.520), ax(.470, -.05), (0, .53, .16), (0, .405, .02), (0, .43, -.105), st(.225)], P(d, 5, 3, 2, 1)), .0155 * q, d, pt, n), tb(spline([ax(.432), ax(.40, -.035), (0, .46, .16), (0, .325, .02), BB], P(d, 5, 3, 2, 1)), .0170 * q, d, pt, n)]
    elif style == "trail": m += [tb([st(.375), ax(.515)], .0170 * q, d, pt, n), tb([BB, ax(.462)], .0225 * q, d, pt, n)]
    else: m += [tb([st(.468), ax(.523)], .0143 * q, d, pt, n), tb([BB, ax(.437)], .0160 * q, d, pt, n)]
    hs = {"city": .455, "step": .40, "trail": .35}[style]
    for s in (-1, 1):
        cs = [(s * .020, .287, -.10), (s * .030, .297, -.17), (s * .052, .327, -.36), (s * .060, .343, ZR + .018)]; m.append(tb(cs if d < 2 else [cs[0], cs[-1]], np.array([.0125, .0115, .0095, .008])[:len(cs) if d < 2 else 2] * q, d, pt, 8)); ss = [st(hs, s * .016), st(hs - .03, s * .026) + np.array([0, 0, -.02]), (s * .058, .365, ZR + .014)]; m.append(tb(ss if d < 2 else [ss[0], ss[-1]], .0078 * q, d, pt, 8))
        if d < 2: m += [arm((s * .060, .350, ZR + .022), (s * .060, .345, ZR), .014, .015, .006, d, pt), turn([(0, -.007), (.0085, -.006), (.0085, .004), (.0045, .005), (.0045, .013), (0, .014)], P(d, 6, 5), I["steel"], cap=False).scale(s, 1, 1).move(s * .070, .345, ZR)]
    m += [turn([(0, -.036), (.0205, -.036), (.0205, .036), (0, .036)], P(d, 16, 9, 5), pt).move(*BB)] if d < 3 else []
    if d == 0 and style == "city":                                               # lugs: sleeves with a thin lip where tubes meet
        def lug(a, b, r, l=.042): u = np.asarray(b, float) - a; u /= np.linalg.norm(u); m.append(tube([a, a + u * l, a + u * (l + .004)], [r + .0028, r + .0024, r + .0002], 12, pt, cap=False))
        lug(ax(.523), st(.468), .0143, .056); lug(st(.468), ax(.523), .0143, .046); lug(ax(.437), BB, .0160, .060); lug(BB, ax(.437), .0160, .058); lug(BB, st(.5), .0145, .055); m += [tube([ax(a), ax(b)], .0213, 14, pt) for a, b in ((.402, .412), (.545, .555))] + [tube([st(.44), st(.503)], .0170, 12, pt), tube([ax(.394), ax(.401)], .0205, 14, I["steel"]), tube([ax(.556), ax(.568)], .0200, 14, I["steel"])]
    top = SEAT - np.array([0, .050, 0]); m.append(tb([st(stop - .02), st(np.dot(top - BB, SV))], .0128 * q, d, al, 10)); m.append(saddle(d, I["leather"] if style == "city" else I["trim"]))
    if d < 2: m += [tube([st(stop - .012), st(stop + .008)], .0172, P(d, 12, 8), k), rod(st(np.dot(top - BB, SV), -.026), st(np.dot(top - BB, SV), .026), .009, P(d, 10, 6), I["steel"])]
    if d == 0: m.append(rod(st(stop, -.020) + np.array([0, 0, -.012]), st(stop, .024) + np.array([0, 0, -.012]), .0032, 6, I["steel"]))
    c = -.045; r1, r2 = .0849, .0384; dz = BB[2] - ZR; dy = BB[1] - .345; D = np.hypot(dz, dy); g0 = np.arctan2(dy, dz); al2 = np.arcsin((r1 - r2) / D)        # chain round both sprockets
    if d < 3:
        N = P(d, 14, 6, 3); f1 = [(BB[1] + r1 * np.sin(t), BB[2] + r1 * np.cos(t)) for t in np.linspace(g0 + np.pi / 2 + al2, g0 - np.pi / 2 - al2, N + 1)]; f2 = [(.345 + r2 * np.sin(t), ZR + r2 * np.cos(t)) for t in np.linspace(g0 - np.pi / 2 - al2, g0 - 3 * np.pi / 2 + al2, max(3, N // 2) + 1)]; loop = np.array(f1 + f2 + f1[:1]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(loop, axis=0).T))]; M = P(d, 102, 24, 10); at = lambda v: np.array([np.interp(v % s[-1], s, loop[:, i]) for i in (0, 1)])
        for i in range(M):
            a, b = at(s[-1] * i / M), at(s[-1] * (i + 1) / M); u = b - a; u /= np.hypot(*u); e = np.array([-u[1], u[0]]) * (.0042 if d == 0 else .0045); a, b = (a - u * .0024, b + u * .0024) if d == 0 and i % 2 else (a, b); w = (.0044 if i % 2 else .0030) if d == 0 else .004; v = lambda p, sg, x: (c + x, p[0] + sg * e[0], p[1] + sg * e[1])
            m.append(Mesh([[v(a, 1, -w), v(b, 1, -w), v(b, 1, w), v(a, 1, w)], [v(b, -1, -w), v(a, -1, -w), v(a, -1, w), v(b, -1, w)], [v(a, -1, -w), v(b, -1, -w), v(b, 1, -w), v(a, 1, -w)], [v(b, -1, w), v(a, -1, w), v(a, 1, w), v(b, 1, w)]], None, I["disc"], 0, 30.))
    if style != "trail":
        if d < 4: m.append(shell((0, .345, ZR), .368, 6, 176, d, pt))
        if d < 2: m += [thin(rod((s * .064, .352, ZR), (s * .022, .345 + .36 * np.sin(np.radians(a)), ZR + .36 * np.cos(np.radians(a))), .0024, 5, I["steel"], cap=False), .0024) for s in (-1, 1) for a in ((118, 160) if d == 0 else (150,))]
        if d < 3: gd = [(.012, .350), (.004, .374), (-.035, .391), (-.12, .395), (-.32, .397), (-.52, .397), (-.552, .388), (-.545, .376), (-.52, .373), (-.32, .372), (-.12, .371), (-.055, .369), (-.018, .349)]; gd = gd if d < 2 else [gd[i] for i in (0, 2, 5, 9, 11)]; m += [prism([(z, y) for z, y in gd], .003, pt).ry(-90).scale(1, 1, 1).move(-.060, 0, 0)] + ([grid(lambda u, v: (-.060 + .016 * u, np.interp(v, [0, 1], [.3955, .3975]), -.04 - .48 * v), 1, 3, pt).flipped(), grid(lambda u, v: (-.060 + .016 * u, np.interp(v, [0, 1], [.3935, .3955]), -.04 - .48 * v), 1, 3, pt)] if d < 2 else [])
        h, r, rk = .738, .0048, I["black"]; rail = fillet([(-.056, h, -.285), (-.056, h, -.735), (.056, h, -.735), (.056, h, -.285)], .03, P(d, 4, 2, 1)); m.append(tb(rail, r * q, d, rk, 8)); cr = P(d, (-.36, -.45, -.54, -.63), (-.36, -.50, -.63), (-.45,), ()); m += [tb([(-.055, h, z), (.055, h, z)], .0036 * q, d, rk, 6) for z in cr]
        for s in (-1, 1): m += [tb([(s * .056, h, -.545), (s * .066, .356, ZR + .002)], .0042 * q, d, rk, 7)] + ([tb([(s * .056, h, -.62), (s * .066, .40, ZR - .01)], .0038, d, rk, 6), tb([(s * .056, h, -.285), (s * .024, .715, -.252)], .0038, d, rk, 6)] if d < 2 else [])
        if d == 0: m += [tube(spline([(-.030, h + .008, -.70), (-.034, h + .012, -.50), (-.012, h + .013, -.345), (.012, h + .013, -.345), (.034, h + .012, -.50), (.030, h + .008, -.70)], 5), .0028, 6, I["steel"])]
        m += [box(.072, .034, .026, .006 if d == 0 else 0, k, (0, h - .040, -.752)), box(.062, .024, .003, .001 if d == 0 else 0, I["taillamp"], (0, h - .035, -.766))] if d < 3 else []
    elif d < 2: m += [box(.018, .05, .03, .004 if d == 0 else 0, k, (-.052, .235, ZR - .012)), turn([(.004, -.005), (.018, -.004), (.018, .004), (.004, .005)], P(d, 11, 7), k).move(-.050, .228, ZR + .012), box(.05, .02, .012, .003, I["taillamp"], (0, .84, -.285))]
    if d < 2 and style != "trail": cal(m, (0, .345 + .352, ZR), np.array([0, 1., 0]), d, back=True) if False else m.extend([arm((s * .022, .742, ZR + .163), (s * .017, .655, ZR + .150), .007, .006, .009, d, al) for s in (-1, 1)] + [box(.010, .012, .048, .002 if d == 0 else 0, I["bikerubber"], (s * .0165, .645, ZR + .130)) for s in (-1, 1)] + [rod((-.026, .735, ZR + .170), (.026, .735, ZR + .170), .007, 8, al)])
    if d == 0: m += [wire([ax(.545, .012, -.021), st(.468, -.018) * [1, 1, 1] + [0, .004, .30], st(.468, -.019) + [0, 0, .05], (-.012, .775, -.29), (-.004, .752, -.362)], d), wire([ax(.455, .020, .022), (.020, .52, .13), (.020, .345, -.022), (.023, .3105, -.078), (.030, .3045, -.120), (.040, .3070, -.170), (.0606, .3356, -.360), (.068, .345, ZR + .01)], d)]
    if d < 2 and style != "trail": m.append(mount(d))
    return join(m)


def front(d, style="city"):
    """Everything that turns with the bars, in the bicycle frame; `steer` carries it into the frame of the node."""
    pt = I["bikepaint"]; al = I["aluminium"]; k = I["trim"]; q = P(d, 1., 1., 1.1, 1.3, 1.5); m = []; ch = I["chrome"] if d < 2 else al
    if style == "trail":
        for s in (-1, 1): m += [tb([ax(.405, .012, s * .052), ax(.16, .030, s * .052)], .0150 * q, d, ch if d < 2 else k, 10), tb([ax(.24, .024, s * .052), ax(-.005, .046, s * .052)], .0205 * q, d, k, 10)]
        m += [box(.135, .030, .045, .008 if d == 0 else 0, k).rx(90 - 70.5).rx(-(90 - 70.5)).move(*(ax(.395, .008) - [0, .012, 0]))]
    else:
        for s in (-1, 1): bl = [ax(.378, .0, s * .030), ax(.29, .002, s * .037), ax(.17, .004, s * .045), ax(.075, .018, s * .050), ax(0, .05, s * .053)]; m.append(tb(bl if d < 2 else [bl[0], bl[-1]], (np.array([.0135, .0130, .0112, .0092, .0076]) if d < 2 else np.array([.0125, .009])) * q, d, pt, 10, flat=(1, .82)))
        if d < 2: m += [tube([ax(.383, 0, -.040), ax(.383, 0, .040)], .0150, P(d, 12, 8), pt)] + ([tube([ax(.383, 0, s * .036), ax(.383, 0, s * .0445)], [.0172, .013], 12, ch) for s in (-1, 1)] if d == 0 else [])
        if d < 4: m.append(shell(P0 + FW * .05, .368, 58, 196, d, pt))
        if d < 2: ea = P0 + FW * .05; m += [thin(rod(ea + [s * .060, .006, 0], ea + [s * .022, .36 * np.sin(np.radians(a)), .36 * np.cos(np.radians(a))], .0024, 5, I["steel"], cap=False), .0024) for s in (-1, 1) for a in ((150, 184) if d == 0 else (170,))]
    if d < 2:
        for s in (-1, 1): m.append(turn([(0, -.007), (.0085, -.006), (.0085, .004), (.0045, .005), (.0045, .012), (0, .013)], P(d, 6, 5), I["steel"], cap=False).scale(s, 1, 1).move(*(P0 + FW * .05 + [s * .064, 0, 0])))
    m.append(tb([ax(.40), ax(.635)], .0112 * q, d, ch, 10))
    cl = CLAMP if style != "trail" else ax(.615, .085); m.append(tb([ax(.605 if style == "trail" else .650), cl], .0128 * q, d, ch if style != "trail" else k, 10))
    if d < 2: m += [tube([ax(.592 if style == "trail" else .632), ax(.625 if style == "trail" else .672)], .0165, P(d, 12, 8), ch if style != "trail" else k), rod(cl + [-.026, 0, 0], cl + [.026, 0, 0], .0195, P(d, 14, 8), ch if style != "trail" else k)]
    if style == "trail": half = [cl, cl + [.06, 0, 0], cl + [.13, .012, -.008], cl + [.30, .016, -.030], cl + [.335, .016, -.034]]; g0, g1 = half[-2] - [.085, .001, -.008], half[-1] + [.004, 0, 0]
    else: half = [cl, cl + [.055, .000, .002], cl + [.125, .016, .022], cl + [.205, .046, .018], cl + [.268, .058, -.035], cl + [.297, .052, -.100], cl + [.318, .043, -.222]]; g0, g1 = half[-2], half[-1] + (half[-1] - half[-2]) * .02
    hp = spline(half, P(d, 3, 2, 1, 1)) if d < 4 else np.array([half[0], half[-3], half[-1]]); bar = np.r_[hp[::-1] * [-1, 1, 1], hp[1:]]; m.append(tb(bar, .0112 * q, d, ch if style != "trail" else k, 10)); gm = I["leather"] if style == "city" else k
    for s in (-1, 1):
        F = np.array([s, 1, 1]); a, b = g0 * F, g1 * F; u = (b - a) / np.linalg.norm(b - a)
        if d == 0: L = np.linalg.norm(b - a); e = [(0, .0145), (.004, .0172)] + [(t, .0168 + .0010 * (i % 2)) for i, t in enumerate(np.linspace(.010, L - .012, 9))] + [(L - .006, .0185), (L, .0175), (L + .003, .010)]; m.append(tube([a + u * t for t, _ in e], [r for _, r in e], 10, gm))
        elif d < 4: m.append(tb([a, b], .0165 * q, d, gm, 8))
        if d < 2:                                                                 # brake lever, its clamp and the cable
            o = g0 * F + (-u) * .022; f2 = np.array([0, -.35, .94]) if style != "trail" else np.array([0, -.45, .89]); m += [tube([o - u * .008, o + u * .010], .0175, P(d, 12, 7), k), tube(spline([o + f2 * .012, o + f2 * .036 + u * .012, o + f2 * .048 + u * .055, o + f2 * .046 + u * .120], P(d, 3, 1)), [.0052, .0050, .0048, .0046, .0046, .0046, .0044, .0042, .0040, .0034][:len(spline([(0, 0, 0)] * 4, P(d, 3, 1)))] if False else .0046, P(d, 7, 4), al, flat=(1.3, .7))]
        if d == 0: m.append(wire([o + f2 * .014 - u * .004, o + f2 * .028 - u * .06, cl * F * [0, 1, 1] + [s * .10, .055, .085], ax(.60, .115, s * .03), ax(.545 if s < 0 else .47, .035, -.016 if s < 0 else .012)], d))
    if style != "trail":
        if d < 2:
            b = half[4] * .62 + half[3] * .38; dome = L_(P(d, [(.0235, 0), (.0238, .003), (.0215, .012), (.0145, .0185), (.006, .021), (0, .0212)], [(.0235, 0), (.02, .013), (0, .021)]), P(d, 16, 8), I["chrome"]); m += [dome.rx(12).move(*(b + [0, .012, 0])), tube([b + [0, -.004, 0], b + [0, .012, 0]], .010, 8, k)] + ([arm(b + [0, .014, .0], b + [0, .016, .038], .004, .003, .004, 0, k)] if d == 0 else [])
        lp = ax(.445, .080); lens = I["headlamp"]; m += [turn([(0, -.030), (.015, -.028), (.023, -.012), (.0265, .018), (.0265, .026), (.024, .028)], P(d, 16, 8, 5), ch if d < 2 else k, cap=False).ry(-90).move(*lp), turn([(.0245, .0265), (.014, .030), (0, .031)], P(d, 16, 8, 5), lens, cap=False).ry(-90).move(*lp)] if d < 3 else []
        if d < 2: m += [tube([lp + [0, -.008, -.02], ax(.42, .05), ax(.41, .018)], .0045, 6, k), *[arm(ax(.375, .045, s * .023), ax(.292, .045, s * .017), .007, .006, .009, d, al) for s in (-1, 1)], *[box(.010, .012, .048, .002 if d == 0 else 0, I["bikerubber"]).rx(-20).move(*ax(.285, .035, s * .0165)) for s in (-1, 1)], rod(ax(.372, .048, -.026), ax(.372, .048, .026), .007, 8, al)]
    elif d < 2: m += [box(.03, .06, .035, .006 if d == 0 else 0, k).move(*(ax(.03, .02, .062)))]
    if style == "step" and d < 4: m.append(basket(d))
    return join(m)


def L_(prof, n, mat): return lathe(prof, n, mat, cap=False)


def basket(d):
    """Steel wire basket on the front carrier."""
    c = ax(.50, .235); k = I["black"]; w, h, l = .34, .23, .24; m = []; r = .0042 if d < 2 else .006; rim = lambda y, s: [(-w / 2 * s, y, -l / 2 * s), (w / 2 * s, y, -l / 2 * s), (w / 2 * s, y, l / 2 * s), (-w / 2 * s, y, l / 2 * s)]
    for y, s in P(d, ((0, .80), (h * .5, .9), (h, 1.)), ((0, .80), (h * .5, .9), (h, 1.)), ((0, .8), (h, 1.)), ((h, 1.),)): m.append(tb(fillet(rim(y, s), .03, 2, True) if d < 2 else rim(y, s), r * (1.3 if y == h else .8), d, k, 6, closed=True))
    n = P(d, 7, 7, 3, 0)
    for e in range(4):
        for i in range(n): t = (i + .5) / n; a, b = np.array(rim(0, .8)), np.array(rim(h, 1.)); p0 = a[e] * (1 - t) + a[(e + 1) % 4] * t; p1 = b[e] * (1 - t) + b[(e + 1) % 4] * t; m.append(thin(rod(p0, p1, .0018, 3, k, cap=False), .002))
    m += [thin(rod((x, 0, -l * .4), (x, 0, l * .4), .0018, 3, k, cap=False), .002) for x in np.linspace(-.12, .12, 6)] if d < 2 else []
    m = [join(m).move(0, c[1] - .02, c[2])]; m += [thin(rod((s * .10, c[1] - .02, c[2]), P0 + FW * .05 + [s * .058, .008, 0], .0035, 6 if d < 2 else 3, k, cap=False), .0035) for s in (-1, 1)] if d < 3 else []; return join(m)


def cranks(d, style="city"):
    """Origin on the axle; right pedal straight ahead."""
    al, m = I["aluminium"], []; m.append(ringgear(.0849, .064, 42, d).move(-.045, 0, 0) if d < 2 else turn([(0, .002), (.087, .002), (.087, -.002), (0, -.002)], P(d, 0, 0, 10, 6, 4), I["disc"]).move(-.045, 0, 0))
    if d < 2: m += [arm((-.047, 0, 0), (-.047, .072 * np.sin(a), .072 * np.cos(a)), .014, .006, .005, d + 1, al) for a in np.arange(5) / 5 * 2 * np.pi + .3] + [turn([(0, -.080), (.0145, -.080), (.0165, -.076), (.0165, -.040), (.009, -.036), (.009, .062), (.0165, .064), (.0165, .076), (.0145, .080), (0, .080)] if d == 0 else [(.0165, -.08), (.0165, -.04), (.009, .05), (.0165, .08)], P(d, 14, 8), al, cap=d == 1)]
    if d < 4: m += [arm((s * .074, 0, 0), (s * .080, 0, -s * CR), .0165, .0120, .0125, min(d, 2), al) for s in (-1, 1)]
    return join(m)


def pedal(d):
    """Origin on the spindle, middle of the tread; the same on both sides."""
    k = I["bikerubber"]
    if d >= 3: return box(.095, .02, .07, 0, k, (0, -.01, 0))
    m = [box(.094, .021, .022, .004 if d == 0 else 0, k, (0, -.0105, z)) for z in (-.026, .026)] + [box(.096, .010, .034, 0, I["trim"], (0, -.005, 0)), rod((-.062, 0, 0), (.062, 0, 0), .0055, P(d, 8, 5), I["steel"])]
    if d == 0: m += [box(.004, .024, .078, .001, I["aluminium"], (x, -.012, 0)) for x in (-.049, .049)] + [box(.056, .010, .003, 0, I["amber"], (0, -.005, z)) for z in (-.0382, .0382)]
    return join(m)


def lock(d):
    """U-lock through the frame and round the rack bar."""
    p = fillet([(-.055, 0, 0), (-.055, .21, 0), (.055, .21, 0), (.055, 0, 0)], .05, P(d, 5, 3, 1)); return join([tb(p, .0075, d, I["trim"], 8), rod((-.085, 0, 0), (.085, 0, 0), .014, P(d, 10, 6, 4), I["trim"])])


def parked(style, turned, dist, **kw):
    def f(q):
        d = q + 1; R = RAD[style]; lift = R - .345; fr = front(d, style); c, s = np.cos(np.radians(turned)), np.sin(np.radians(turned)); fw = wheel(d, style, False).move(*(P0 + FW * .05)); loc = steer(join([fr, fw])).ry(turned); fr = loc.rx(-(90 - 70.5)).move(*PIVOT)
        m = [frame(d, style), fr, wheel(d, style, True).rx(17).move(0, .345, ZR), cranks(d, style).rx(-62).move(*BB)] + [pedal(d).move(sg * STANCE, 0, 0).move(0, *(np.array([[np.cos(np.radians(-62)), -np.sin(np.radians(-62))], [np.sin(np.radians(-62)), np.cos(np.radians(-62))]]) @ np.array([0, -sg * CR]))).move(*BB) for sg in (-1, 1)]
        if d < 4: m.append(folded(d) if style != "trail" else lock(d).ry(90).rx(8).move(.0, .40, -.17))
        if style == "step" and d < 3: m.append(lock(d).rz(0).move(0, .52, -.335) if False else None)
        return join(m).move(0, lift, 0).ry(180)
    REG[style_name(style)] = dict(fn=f, lods=dist, near=2, shade=(.5, 1.7), **kw)


def style_name(s): return {"city": "bike", "step": "bike_step", "trail": "bike_trail"}[s]
for s_, t_ in (("city", 4), ("step", 24), ("trail", -7)): parked(s_, t_, (4.5, 14, 38, 105))
RIDE = (5, 13, 34, 85, 260)
def part(name, f, **kw): REG["cyc_" + name] = dict(fn=f, lods=RIDE[:4], ground=False, near=2, **kw)
part("frame", lambda q: frame(q)); part("bars", lambda q: steer(front(q))); part("wheel", lambda q: wheel(q)); part("wheelr", lambda q: wheel(q, rear=True)); part("cranks", lambda q: cranks(q)); part("pedal", lambda q: pedal(q)); part("stand", lambda q: stand(q))


def frisbee(q):
    """27 cm, 175 g: flat top with flight rings, deep rim; origin in the middle."""
    h = -.016; p = [(0, .0290), (.112, .0282), (.1225, .0255), (.1240, .0060), (.1262, .0010), (.1300, 0), (.1340, .0012), (.1362, .0055), (.1368, .0115), (.1360, .0170), (.1330, .0226), (.1280, .0268), (.1215, .0291), (.1205, .0284), (.1180, .0298), (.1170, .0291), (.1145, .0303), (.1135, .0296), (.1100, .0307), (.0800, .0314), (0, .0318)]
    p = p if q == 0 else [p[i] for i in (0, 2, 3, 5, 8, 11, 19, 20)] if q == 1 else [p[i] for i in (0, 5, 8, 11, 20)]; n = (44, 22, 10)[q]; m = [lathe(p, n, I["discwhite"], (0, h, 0), cap=False, S=40)]
    if q < 2:
        for i in range(3): a0 = np.radians(120 * i); m.append(grid(lambda u, v: ((.092 + .010 * v * (1 - .8 * u)) * np.cos(a0 + u * 1.45), .03165 + h, -(.092 + .010 * v * (1 - .8 * u)) * np.sin(a0 + u * 1.45)), (9, 4)[q], 1, I["discblue"]).flipped())
    return join(m)
REG["disc"] = dict(fn=frisbee, lods=(4, 14, 90), ground=False, near=2)


if __name__ == "__main__":
    for n, d in REG.items(): c = [len(shade(d["fn"](q))) * 2 for q in range(len(d["lods"]))]; print(f"{n:12s} triangles {c}")
