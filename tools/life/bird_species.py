"""Measures and colours of the birds. Lengths in mm from field guides' usual figures, body rings shaped after the scans and rounded to the fuller outline of a living bird.
rings: z (bill forward), height of the middle line, half width, up, down, place s on the unrolled scan (0 bill tip, 1 tail tip)."""
import numpy as np
st = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
C = lambda *c: np.array(c, float)
mixc = lambda a, b, t: a + (np.asarray(b) - a) * np.asarray(t)[..., None]
def flat(c, e=None, edge=.5, tip=None, tipat=.9): 
    """Plain vane, lighter towards the edge, with another colour at the tip."""
    c = np.array(c, float); e = c if e is None else np.array(e, float)
    def f(t, u):
        r = mixc(np.broadcast_to(c, t.shape + (3,)), e, edge * st(.55, 1, np.abs(u)) + .25 * edge * st(.7, 1, t)); return r if tip is None else mixc(r, np.array(tip, float), st(tipat, tipat + .05, t))
    return f
def barred(c, bar, n, w=.35, e=None, tip=None, tipat=.92, lo=.0, soft=.12):
    g = flat(c, e, .4)
    def f(t, u): r = mixc(g(t, u), np.array(bar, float), st(.5 - w / 2 - soft, .5 - w / 2 + soft * .2, np.abs(((t * n + .15 * np.abs(u)) % 1) - .5) * -1 + .5) * st(lo, lo + .05, t)); return r if tip is None else mixc(r, np.array(tip, float), st(tipat, tipat + .03, t))
    return f

hs = lambda im: (im.max(-1) - im.min(-1)) / (im.max(-1) + 1e-6)

def jay_dye(im, S, A):
    """The skin has faded to brown: back, crown and tail base are blue on a living jay."""
    l = (im @ (.3, .6, .1))[..., None]; back = st(.50, .40, A) * st(.055, .09, S); blue = C(.66, .86, 1.52) * l * .86; im = mixc(im, blue, back * (1 - .7 * st(.35, .5, l[..., 0]))); w = st(.45, .6, A); im = mixc(im, l * C(1.03, 1.0, .96) * 1.12, w * .75); return mixc(im, C(.012, .012, .015), st(.034, .02, np.abs(S - (.195 + .05 * A))) * st(.28, .42, A) * .9)
def card_dye(im, S, A):
    l = (im @ (.45, .45, .1))[..., None]; dull = st(.60, .45, hs(im)) * st(.13, .16, S); im = mixc(im, l * C(2.6, .52, .30) * .9 + C(.03, 0, 0), dull); l = (im @ (.6, .3, .1))[..., None]; im = mixc(im * C(.78, .36, .58), l * C(1.12, .125, .10), .45); face = np.maximum(st(.095, .080, S), st(.150, .125, S) * st(.50, .62, A)); return mixc(im, C(.012, .010, .010), face)
def robin_dye(im, S, A):
    """Back and wings of a living robin are an even grey-brown; the skin of the scan is patchy there."""
    l = (im @ (.3, .6, .1))[..., None]; red = st(.30, .55, hs(im)); back = st(.52, .40, A) * (1 - .85 * red) * st(.17, .22, S); im = mixc(im, C(.082, .074, .066) * (.55 + .45 * np.clip(l / .10, .4, 2)), back * .85)
    im = mixc(im, C(.017, .016, .016), st(.215, .165, S) * st(.86, .70, A) * .88); return im * np.where((A > .5)[..., None], 1.12, 1.0)
def crow_dye(im, S, A): l = (im @ (.3, .6, .1))[..., None]; l = l / l.mean(); return C(.0135, .0135, .0165) * (.55 + .45 * np.clip(l, .3, 2.2))
def pigeon_dye(im, S, A):
    """The neck shimmers less, the two dark bars of the wing are clear."""
    neck = st(.33, .27, S) * st(.12, .17, S); l = (im @ (.3, .6, .1))[..., None]; im = mixc(im * C(1.12, 1.06, 1.17), mixc(im, l * C(.92, .90, 1.02), .52), neck); f = np.clip(A / .55, 0, 1); bar = 0
    for s0, w in ((.475, .017), (.585, .021)): bar = np.maximum(bar, st(1.25, .8, np.abs(S - (s0 - .085 * f * f)) / (w * (.55 + .6 * f))) * st(.10, .16, A) * st(.57, .54, A))
    return mixc(im, C(.030, .031, .037), bar * .93)
def hawk_dye(im, S, A): return im * C(1.05, 1.0, .82)

def streaked(dark, brown, pale, w=.34):
    """Feather of a sparrow's back: a black drop along the shaft, brown on one side of it, pale on the other."""
    d, b, p = C(*dark), C(*brown), C(*pale)
    def f(t, u): return mixc(mixc(np.broadcast_to(b, t.shape + (3,)), p, st(-.42, -.80, u)), d, st(w + .14, w - .06, np.abs(u - .10)) * st(1.0, .93, t))
    return f
def plume(c, fringe=1.22, tip=None, tipat=.7, shaft=1.0):
    """Feather of head and breast, a little lighter at its rim."""
    c = C(*c); e = c * fringe if tip is None else C(*tip)
    def f(t, u): return mixc(mixc(np.broadcast_to(c, t.shape + (3,)), c * shaft, st(.3, .0, np.abs(u))), e, np.maximum(st(tipat, 1, t), .6 * st(.55, 1, np.abs(u))))
    return f
BACK = {True: ((.020, .016, .014), (.190, .098, .053), (.33, .22, .130)), False: ((.022, .017, .014), (.190, .134, .082), (.40, .30, .185))}
def sparrow(male):
    """House sparrow, painted feather by feather after the descriptions of field guides; no picture was traced. s: place from the tip of the bill to that of the tail, a: angle from the back (0) to the belly (1)."""
    I = np.interp
    def own(d, x, y, L, W, s, a, r):
        a = abs(a + r.normal(0, .011)); a = 1 - abs(1 - a); s += r.normal(0, .0035); v = 1 + r.normal(0, .06); q = lambda *c: tuple(k * v for k in c); lay = lambda col, kl=1.04, kw=1.0, shade=.14, ang=0: d.feather(x, y, ang, L * kl, W * kw, col, tip=.55, shade=shade, shaft=.10)
        if s > .245 and a < I(s, [.25, .30, .47, .52, .60, .68], [.40, .45, .45, .46, .5, .55]):                   # back and rump
            if s > .47: return lay(plume(q(.155, .130, .105) if male else q(.160, .130, .098), 1.2), 1.3, 1.1)
            dark, brown, pale = BACK[male]; return lay(streaked(dark, q(*brown), q(*pale), .36), 1.75, .80, .22)
        if male:
            crown = I(s, [.08, .125, .155, .19, .225, .25], [.30, .30, .22, .17, .12, .0]); cheek = I(s, [.08, .125, .15, .20, .235, .26], [.36, .40, .42, .50, .47, .42]); bib = I(s, [.08, .14, .185, .215, .25, .285, .312], [.60, .665, .71, .70, .68, .74, 1.05]) + r.normal(0, .012)
            if a > bib: return lay(plume(q(.017, .016, .016), 1.4, tip=q(.17, .16, .15) if s > .215 else None, tipat=I(s, [.215, .31], [.95, .66])), 1.2, .9)
            if s < .128 and a > crown + .02 and a < .55: return lay(plume(q(.022, .020, .019), 1.4))                    # from the bill to the eye
            if a < crown: return lay(plume(q(.150, .143, .132), 1.18, shaft=.85))
            if a < cheek: return lay(plume(q(.128, .039, .021), 1.25))
            if s < .245: return lay(plume(q(.50, .48, .45), 1.05), 1.2)
        elif s < .25:
            if a < I(s, [.08, .13, .20, .25], [.31, .30, .27, .33]): return lay(plume(q(.135, .106, .076), 1.25, shaft=.75))
            if s > .118 and s < .222 and a < I(s, [.12, .16, .22], [.345, .375, .40]): return lay(plume(q(.36, .285, .195), 1.06), 1.3)
            if s > .135 and s < .225 and a < I(s, [.135, .22], [.455, .47]): return lay(plume(q(.088, .066, .048), 1.2), 1.3)
            if a < I(s, [.08, .15, .25], [.56, .655, .60]): return lay(plume(q(.215, .178, .135), 1.1), 1.2)
            return lay(plume(q(.36, .325, .275), 1.05), 1.2)
        # below: soft, almost without edges
        v = 1 + r.normal(0, .022); low = st(.60, .84, a); breast = st(.36, .27, s); base = C(.262, .238, .205) if male else C(.252, .214, .167); belly = C(.46, .43, .385) if male else C(.42, .385, .33); c = base * (1 - low) + belly * low; c = c * (1 + (.10 if male else -.16) * breast); lay(plume(q(*c), 1.04, shaft=.96), 1.5, 1.15, .05)
    return own
def shoulder(male):
    """Feathers of the shoulder over the closed wing: start along and across it, direction, length and half width as shares of the wing, colour."""
    dark, brown, pale = BACK[male]; return [(-.05 + .055 * i, .10 + .035 * (i % 2) - .02 * i, -3 - 2 * (i % 2), .20 + .02 * i, .125 - .008 * i, streaked(dark, brown, pale, .42)) for i in (4, 3, 2, 1, 0)] + [(-.07 + .05 * i, .24 - .035 * i, -5, .15 + .015 * i, .115, streaked(dark, brown, pale, .40)) for i in (3, 2, 1, 0)]
ROWS = (('g', .09, .31, .095, 10, .22), ('m', .045, .150, .10, 9, .4), ('l', .0, .105, .11, 9, .5), ('l', -.04, .085, .12, 8, .5))

SPECIES = dict(
    robin=dict(mm=250, side=0, end=.70, cut=[(.095, .135, .16, .62), (.56, .71, .60, 1.01)], bad=lambda im, S, A: ((im.min(-1) > .30) & (S < .16) & (A < .75)) | ((im.min(-1) > .22) & (A < .5) & (S > .4)), dye=robin_dye, band=(.05, .34), fold=True, tip=.16, stand=(42, 6),
        rings=[(80, 4, 3.6, 3.6, 3.6, .097), (77, 4.5, 7.2, 7.2, 6.6, .10), (71, 5, 11, 11.5, 9.6, .115), (62, 5, 13.6, 14, 12.6, .145), (52, 4, 14.6, 14.5, 15, .185), (41, 2, 18, 16, 20, .235), (27, 0, 24, 19.5, 27, .295), (10, -1, 28, 22.5, 31.5, .37), (-8, -1, 28.5, 23, 31.5, .44), (-26, 0, 25, 21, 27, .51), (-43, 1, 18.5, 16.5, 19.5, .575), (-57, 2, 12, 11, 11.5, .63), (-70, 2, 8, 5, 5.5, .68)],
        bill=dict(tip=(99, 1.5), base=79, r=(3.4, 4.0), col=(.56, .31, .055), hook=1.5), eye=dict(p=(12.2, 8.6, 69.5), r=3.5, col=(.8, .55, .4), ring=((.50, .49, .47), .50)), neck=40, head=57, tail=dict(z=-64, y=2, len=lambda f: 1 - .05 * f, mm=92, folded=18, fan=17, col=lambda f: flat((.030, .029, .029), (.050, .047, .045), tip=(.55, .55, .55) if f > .8 else None, tipat=.86), under=lambda f: flat((.075, .072, .070), (.11, .11, .11), tip=(.6, .6, .6) if f > .8 else None, tipat=.86), cov=lambda b: flat((.09, .085, .08)) if not b else flat((.45, .44, .42))),
        leg=dict(k=(10, -15, -10), tib=27, tars=33, toe=23, r=1.55, col=(.115, .065, .042), thigh=9.5, tint=(.75, .7, .68)),
        wing=dict(z=27, x=18, y=9, semi=166, chord=70, primaries=9, secondaries=9, slen=.86, plen=lambda f: .47 - .06 * abs(f - .72) ** 1.2 - .16 * (1 - f) ** 1.3, p=lambda f: flat((.034, .031, .029), (.080, .074, .068)), s=lambda f: flat((.038, .034, .031), (.095, .086, .077)), g=lambda f: flat((.044, .040, .037), (.115, .106, .098)), m=lambda f: flat((.054, .050, .047), (.088, .083, .079)), l=lambda f: flat((.064, .059, .055), (.090, .085, .080)),
            under=dict(p=lambda f: flat((.15, .14, .13), (.22, .21, .20)), s=lambda f: flat((.16, .15, .14), (.22, .21, .20)), g=lambda f: flat((.26, .17, .10)), m=lambda f: flat((.40, .16, .045)), l=lambda f: flat((.40, .15, .04))))),
    cardinal=dict(mm=222, side=1, end=.62, cut=[(.085, .115, .10, .35), (.50, .63, .62, 1.01)], dye=card_dye, band=(.04, .40), tip=.12, stand=(44, 0),
        rings=[(57, 3, 5, 5, 5, .085), (54, 3.5, 8.5, 8.5, 8.5, .092), (48, 4, 12, 12.5, 12, .108), (40, 4, 14, 14.5, 14, .14), (31, 3, 15, 15, 16.5, .185), (21, 1, 18.5, 16.5, 20.5, .235), (8, -.5, 22.5, 18.5, 25.5, .30), (-7, -1, 24, 19.5, 27, .37), (-22, 0, 22.5, 18.5, 24, .43), (-36, 1, 17, 15, 17.5, .49), (-48, 2, 11.5, 10, 10.5, .54), (-60, 2, 7.5, 5, 5, .60)],
        bill=dict(tip=(71, 0), base=56.5, r=(6.0, 6.8), col=(.66, .13, .045), hook=2.5), eye=dict(p=(11.4, 7.6, 46), r=3.0, col=(.7, .5, .4)), crest=dict(z0=54, z1=13, tip=(19, 34), w=12, s=(.105, .30)), neck=20, head=36, tail=dict(z=-54, y=2, len=lambda f: 1 - .10 * f, mm=100, folded=16, fan=14, col=lambda f: flat((.21, .040, .022), (.40, .060, .028)), under=lambda f: flat((.24, .055, .033), (.36, .07, .04)), cov=lambda b: flat((.36, .055, .03))),
        leg=dict(k=(9, -13, -8), tib=22, tars=25, toe=17, r=1.35, col=(.20, .085, .06), thigh=8.5, tint=(1, .9, .9)),
        wing=dict(z=17, x=15, y=8, semi=128, chord=62, primaries=9, secondaries=9, slen=.88, open=74, plen=lambda f: .44 - .08 * abs(f - .60) ** 1.2 - .13 * (1 - f) ** 1.3, p=lambda f: flat((.085, .035, .028), (.42, .055, .028), .8), s=lambda f: flat((.12, .036, .026), (.42, .055, .028), .8), g=lambda f: flat((.26, .05, .03), (.45, .06, .03)), m=lambda f: flat((.38, .055, .03)), l=lambda f: flat((.46, .062, .03)),
            under=dict(p=lambda f: flat((.22, .10, .08), (.40, .10, .06)), s=lambda f: flat((.26, .09, .06), (.40, .09, .05)), g=lambda f: flat((.44, .09, .05)), m=lambda f: flat((.5, .08, .04)), l=lambda f: flat((.5, .08, .04))))),
    jay=dict(mm=280, side=1, end=.70, cut=[(.095, .135, .28, .50), (.555, .71, .55, 1.01)], dye=jay_dye, band=(.09, .50), fold=True, tip=.16, stand=(40, 6),
        rings=[(83, 4, 4, 4, 4, .098), (79, 5, 8, 8, 8, .103), (72, 5.5, 12, 12.5, 11.5, .12), (63, 5.5, 14.5, 15, 14.5, .15), (52, 4.5, 15.5, 15.5, 16.5, .19), (40, 2, 19.5, 17, 21.5, .24), (25, 0, 25, 20, 27.5, .305), (7, -1, 28.5, 22.5, 31, .38), (-12, -1, 28.5, 23, 31, .45), (-30, 0, 24.5, 20.5, 26, .52), (-46, 1, 18, 16, 18.5, .58), (-60, 2, 12, 10.5, 11, .63), (-73, 2, 8, 5, 5.5, .68)],
        bill=dict(tip=(107, 1.5), base=82, r=(4.8, 5.6), col=(.018, .017, .018), hook=1.5), eye=dict(p=(12.6, 9.2, 71), r=3.6, col=(.8, .55, .4)), crest=dict(z0=76, z1=34, tip=(41, 31), w=11.5, s=(.125, .27)), neck=40, head=57, tail=dict(z=-66, y=2, len=lambda f: 1 - .16 * f, mm=118, folded=19, fan=17, col=lambda f: barred((.090, .185, .39), (.012, .014, .020), 13, .24, e=(.13, .25, .47), tip=(.72, .74, .76) if f > .12 else None, tipat=.86 if f > .3 else .94), under=lambda f: barred((.24, .26, .31), (.12, .13, .15), 9, .26, tip=(.7, .7, .7), tipat=.86), cov=lambda b: flat((.17, .24, .42)) if not b else flat((.6, .6, .6))),
        leg=dict(k=(10.5, -15, -10), tib=28, tars=35, toe=24, r=1.7, col=(.022, .021, .022), thigh=9.5, tint=(.9, .9, .95)),
        wing=dict(z=25, x=18, y=9, semi=182, chord=84, primaries=10, secondaries=10, slen=.88, open=78, plen=lambda f: .46 - .08 * abs(f - .62) ** 1.2 - .13 * (1 - f) ** 1.3, p=lambda f: flat((.055, .060, .075), (.12, .26, .52), .8), s=lambda f: barred((.090, .185, .40), (.010, .012, .018), 12, .26, tip=(.70, .72, .74), tipat=.88), g=lambda f: barred((.095, .19, .41), (.010, .012, .018), 8, .26, tip=(.70, .72, .74), tipat=.86), m=lambda f: flat((.12, .185, .34), (.15, .235, .41)), l=lambda f: flat((.145, .19, .32), (.18, .235, .38)), a=lambda f: flat((.095, .19, .40)),
            under=dict(p=lambda f: flat((.17, .18, .20), (.24, .26, .30)), s=lambda f: barred((.22, .24, .29), (.12, .13, .16), 8, .3, tip=(.7, .7, .7), tipat=.85), g=lambda f: flat((.30, .31, .34)), m=lambda f: flat((.36, .36, .38)), l=lambda f: flat((.36, .36, .38))))),
    crow=dict(mm=450, side=1, end=.72, cut=[(.52, .73, .55, 1.01)], dye=crow_dye, band=(.07, .54), fold=True, tip=.80, gloss=True, fringe=.45, relief=1.25, stand=(29, 13),
        rings=[(129, 6, 7.4, 8, 7.4, .11), (124, 7, 13, 14, 12, .12), (112, 8, 20.5, 22, 20, .145), (97, 8, 26, 26.5, 29, .18), (80, 6, 30, 28, 38, .22), (60, 3, 37, 30, 45, .27), (34, 0, 43, 34, 47, .33), (4, -2, 50, 39.5, 53, .40), (-28, -2, 50, 40, 52, .475), (-58, 0, 43, 35.5, 43, .55), (-84, 2, 31, 27, 30, .61), (-106, 3, 20, 17, 17, .665), (-126, 3, 13, 8, 8, .71)],
        bill=dict(tip=(177, 1), base=127, r=(8.6, 12.0), col=(.014, .0135, .0135), hook=5, full=.10), eye=dict(p=(20.6, 13.5, 111), r=5.2, col=(.7, .5, .4)), neck=58, head=86, tail=dict(z=-114, y=3, len=lambda f: 1 - .13 * f, mm=172, folded=25, fan=18, col=lambda f: flat((.0135, .0135, .017), (.024, .024, .031)), under=lambda f: flat((.024, .024, .027), (.034, .034, .038)), cov=lambda b: flat((.015, .015, .019))),
        leg=dict(k=(17, -24, -12), tib=57, tars=60, toe=44, r=3.1, col=(.014, .0135, .013), thigh=17, tint=(.9, .9, .9)),
        wing=dict(z=38, x=30, y=16, semi=408, chord=176, primaries=10, secondaries=10, slen=.90, notch=.42, pw=5.8, open=84, ptip=.16, plen=lambda f: .48 - .10 * abs(f - .66) ** 1.2 - .17 * (1 - f) ** 1.4, p=lambda f: flat((.0135, .0135, .0165), (.024, .024, .031)), s=lambda f: flat((.0135, .0135, .017), (.026, .026, .034)), g=lambda f: flat((.014, .014, .018), (.027, .027, .036)), m=lambda f: flat((.014, .014, .018), (.026, .026, .034)), l=lambda f: flat((.014, .014, .018), (.026, .026, .034)),
            under=dict(p=lambda f: flat((.030, .030, .033), (.040, .040, .045)), s=lambda f: flat((.028, .028, .031), (.038, .038, .043)), g=lambda f: flat((.018, .018, .021)), m=lambda f: flat((.016, .016, .019)), l=lambda f: flat((.016, .016, .019))))),
    pigeon=dict(mm=330, side=1, end=.76, cut=[(.52, .72, .82, 1.01)], dye=pigeon_dye, band=(.0, .60), tip=.70, stand=(26, 48),
        rings=[(110, 3, 5, 5, 5, .068), (106, 4, 9, 9.5, 8.5, .075), (97, 5, 13.5, 15, 12.5, .095), (86, 5, 16, 17.5, 16, .125), (74, 4, 18, 18, 19.5, .16), (60, 2, 24, 21.5, 26, .205), (42, 0, 34, 27, 36, .26), (18, -2, 43, 33.5, 45, .34), (-8, -2.5, 45, 35.5, 47, .43), (-34, -1, 40, 33, 41, .52), (-57, 1, 30, 26, 29, .60), (-76, 2.5, 20, 16.5, 17, .67), (-92, 3, 13, 8, 8, .73)],
        bill=dict(tip=(128, 0), base=109, r=(3.8, 4.6), col=(.045, .042, .045), hook=2.5, cere=(.52, .49, .48)), eye=dict(p=(14.0, 9.6, 96), r=3.2, col=(.62, .13, .030), iris=True, ring=((.24, .24, .25), 0)), neck=62, head=82, tail=dict(z=-84, y=3, len=lambda f: 1 - .07 * f, mm=112, px=74, folded=24, fan=20, col=lambda f: flat((.17, .185, .21), (.21, .225, .25), tip=(.035, .036, .042), tipat=.78), under=lambda f: flat((.20, .21, .23), tip=(.06, .06, .07), tipat=.78), cov=lambda b: flat((.22, .235, .26))),
        leg=dict(k=(15, -23, -8), tib=32, tars=31, toe=29, r=2.4, col=(.27, .078, .066), thigh=15.5, tint=(1, 1, 1)),
        wing=dict(z=40, x=26, y=14, semi=300, chord=124, primaries=10, secondaries=10, slen=.80, open=84, ptip=.35, plen=lambda f: .33 + .19 * f, p=lambda f: flat((.20, .21, .235), (.13, .135, .15), tip=(.05, .05, .058), tipat=.55), s=lambda f: flat((.30, .315, .34), (.36, .37, .39), tip=(.028, .029, .034), tipat=.62), g=lambda f: flat((.30, .315, .34), (.36, .37, .39), tip=(.030, .031, .036), tipat=.70) if f > .35 else flat((.27, .28, .305), (.33, .34, .36)), m=lambda f: flat((.31, .325, .35), (.37, .38, .40)), l=lambda f: flat((.31, .325, .35), (.36, .37, .39)),
            a=lambda f: flat((.27, .28, .305), (.33, .34, .36)), under=dict(p=lambda f: flat((.42, .43, .45), (.30, .31, .33), tip=(.16, .16, .18), tipat=.7), s=lambda f: flat((.50, .51, .53), tip=(.18, .18, .20), tipat=.8), g=lambda f: flat((.62, .62, .64)), m=lambda f: flat((.66, .66, .67)), l=lambda f: flat((.62, .62, .64))))),
    hawk=dict(mm=520, soars=True, side=0, end=.72, cut=[(.50, .73, .58, 1.01)], dye=hawk_dye, band=(.05, .50), tip=.72, stand=(62, -8),
        rings=[(168, 4, 8, 8, 8, .06), (162, 5, 16, 16, 15, .066), (148, 6, 25, 26, 23, .085), (130, 6, 30, 31, 29, .12), (108, 4, 33, 32, 34, .165), (82, 1, 43, 37, 44, .22), (48, -1, 56, 43, 56, .29), (10, -2, 62, 47, 62, .37), (-30, -2, 60, 46, 59, .46), (-68, 0, 49, 39, 46, .54), (-100, 2, 34, 28, 31, .61), (-126, 3, 21, 17, 18, .665), (-148, 3, 14, 8, 8, .71)],
        bill=dict(tip=(184, -6), base=167, r=(6.5, 8), col=(.03, .03, .035), hook=9, cere=(.50, .34, .05), around=1), eye=dict(p=(24, 13, 147), r=6, col=(1.2, .7, .3)), neck=80, head=110, tail=dict(z=-136, y=3, len=lambda f: 1 - .05 * f, mm=205, px=56, w=5, folded=34, fan=27, col=lambda f: flat((.34, .115, .045), (.42, .16, .07), tip=(.05, .02, .012), tipat=.86), under=lambda f: flat((.50, .33, .24), (.58, .42, .33), tip=(.62, .52, .44), tipat=.93), cov=lambda b: flat((.40, .33, .25)) if not b else flat((.70, .66, .58))),
        leg=dict(k=(20, -30, -20), tib=60, tars=70, toe=50, r=4, col=(.40, .27, .07), thigh=20, tint=(1, 1, 1)),
        wing=dict(z=60, x=40, y=18, semi=566, chord=246, primaries=10, secondaries=12, slen=.86, notch=.45, pw=6.2, open=80, ptip=.14, plen=lambda f: .46 - .10 * abs(f - .62) ** 1.2 - .13 * (1 - f) ** 1.4, p=lambda f: barred((.10, .066, .044), (.035, .024, .017), 7, .3, e=(.14, .10, .07)), s=lambda f: barred((.11, .072, .046), (.040, .027, .019), 7, .3, e=(.17, .12, .08)), g=lambda f: flat((.075, .048, .031), (.20, .145, .10)), m=lambda f: flat((.075, .048, .031), (.22, .165, .115)), l=lambda f: flat((.068, .043, .028), (.16, .11, .075)),
            under=dict(p=lambda f: barred((.66, .63, .57), (.34, .31, .27), 8, .18, tip=(.06, .05, .045), tipat=.80 if f < .55 else .62), s=lambda f: barred((.64, .61, .55), (.36, .33, .29), 9, .18, tip=(.12, .10, .085), tipat=.90), g=lambda f: flat((.62, .56, .47), (.70, .65, .56)), m=lambda f: flat((.62, .50, .38), (.70, .60, .48)), l=lambda f: flat((.055, .036, .024)) if f < .92 else flat((.62, .50, .38)), a=lambda f: flat((.06, .045, .035))))),
    sparrow=dict(mm=155, end=.68, own=sparrow(True), band=(.07, .44), fold=True, relief=.55, fringe=.05, rows=ROWS, scapulars=shoulder(True), tip=.16, stand=(36, 4),
        rings=[(51, 2.5, 4.6, 4.8, 4.4, .071), (48.5, 3, 6.9, 7.3, 6.7, .087), (44, 3.4, 9.1, 9.7, 8.9, .116), (38, 3.2, 10.5, 10.7, 10.4, .155), (31, 2.4, 11.3, 10.8, 12, .20), (24, 1, 13.4, 11.8, 15, .245), (14, -.2, 17.2, 14, 18.8, .31), (3, -.8, 19.3, 15.6, 20.8, .381), (-8, -.6, 18.6, 15.3, 19.6, .452), (-19, 0, 15, 13, 15.4, .523), (-28, .8, 10.4, 9.5, 10.2, .581), (-36, 1.4, 6.8, 6.1, 6.3, .632), (-43, 1.4, 4.7, 3.2, 3.4, .677)],
        bill=dict(tip=(62, 1.0), base=50, r=(4.2, 4.9), col=(.085, .066, .050), hook=1.5, full=.10), eye=dict(p=(8.95, 5.7, 42.6), r=2.35, col=(.7, .5, .4), ring=((.030, .027, .025), 0)), neck=24, head=36, tail=dict(z=-38, y=1.4, len=lambda f: .95 + .05 * f, mm=56, folded=11, fan=16, col=lambda f: flat((.050, .040, .033), (.150, .112, .080), .7), under=lambda f: flat((.150, .135, .118), (.21, .19, .165)), cov=lambda b: flat((.135, .112, .090), (.19, .16, .13)) if not b else flat((.42, .39, .34))),
        leg=dict(k=(6.6, -9.5, -5), tib=16.5, tars=19, toe=15, r=1.05, col=(.255, .140, .100), thigh=6.2, tint=(.80, .76, .72)),
        wing=dict(z=14, x=12, y=5.5, semi=108, chord=50, primaries=9, secondaries=9, slen=.88, open=76, plen=lambda f: .44 - .07 * abs(f - .64) ** 1.2 - .13 * (1 - f) ** 1.3, p=lambda f: flat((.038, .030, .024), (.185, .125, .078), .75), s=lambda f: flat((.036, .028, .022), (.275, .165, .090), .95), g=lambda f: flat((.030, .023, .018), (.310, .170, .090), 1.0), m=lambda f: flat((.030, .024, .020), tip=(.62, .59, .53), tipat=.68), l=lambda f: flat((.112, .034, .018), (.155, .055, .030)),
            under=dict(p=lambda f: flat((.20, .185, .165), (.28, .26, .235)), s=lambda f: flat((.21, .195, .175), (.29, .27, .245)), g=lambda f: flat((.42, .39, .35)), m=lambda f: flat((.50, .47, .43)), l=lambda f: flat((.50, .47, .43))))),
)
SPECIES['hen'] = dict(SPECIES['sparrow'], coat=True, own=sparrow(False), scapulars=shoulder(False), eye=dict(SPECIES['sparrow']['eye'], ring=((.27, .215, .150), 0)), wing=dict(SPECIES['sparrow']['wing'], s=lambda f: flat((.040, .031, .024), (.270, .195, .120), .95), g=lambda f: flat((.036, .028, .021), (.290, .205, .125), 1.0), m=lambda f: flat((.040, .031, .024), tip=(.46, .40, .31), tipat=.68), l=lambda f: flat((.115, .088, .062), (.185, .145, .105))))
