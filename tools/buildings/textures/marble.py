"""Georgia marble, made from scratch: eight tileable sheets (white, lavender grey, the torn slate-and-white kind, Etowah pink,
the grey stone with sweeping dark bands of Candler Library, white with ochre seams, pale peach, and white with grey veils and ink-like veins).

The stone is a folded metamorphic rock, so everything starts from one bedding coordinate that is bent by slow noise; streaks and
veins are noise stretched along that bedding, then frayed by the coarse calcite grain. Colours are matched to photographs of the
Quad (sunlit slabs, linear); no photograph is used as a source.
"""
import numpy as np
from noise import perlin, fbm, grid, smooth, lin, srgb, blur

SHEET_M = 1.28  # metres covered by one sheet
KINDS = (('white', 11), ('grey', 23), ('dark', 47), ('pink', 53), ('flow', 71), ('gold', 83), ('peach', 97), ('veil', 211))
# The colours below are those of clean, sunlit slabs. Eighty summers of rain and dust take some of the light and much of the colour: (share of light left, share of saturation left, contrast)
AGED = dict(white=(.845, .85, 1.16), grey=(.80, .52, 1.10), dark=(.86, .56, .96), pink=(.88, .74, 1.0), flow=(.86, .68, 1.04), gold=(.84, .80, 1.08), peach=(.86, .66, 1.0), veil=(.875, .85, 1.0))


def grain(n, seed, px=1.1):
    """Interlocking calcite crystals, 1–4 mm across. Unit variance."""
    r = np.random.default_rng(seed); k = n / 1024
    f = lambda s: (lambda g: g / g.std())(blur(r.standard_normal((n, n)).astype(np.float32), s * k))
    return .55 * f(px) + .35 * f(px * 2.2) + .25 * f(px * 4.5)


def bedding(x, y, seed, fold, ripple, fray, slope=(1, 2)):
    """Across-bedding s and along-bedding t, both periodic on the tile: folded slowly, rippled, and frayed at crystal scale."""
    a, b = slope
    w = fold * fbm(x, y, 2, 2, 3, .5, seed) + ripple * fbm(x, y, 6, 6, 4, .62, seed + 5)
    s = a * x + b * y + w + fray * fbm(x, y, 40, 40, 3, .7, seed + 6)
    t = b * x - a * y + .5 * fold * fbm(x, y, 3, 3, 3, .5, seed + 9) + 2 * fray * fbm(x, y, 40, 40, 2, .7, seed + 7)
    return s, t


def streaks(s, t, fs, ft, octaves, seed, gain=.62, shorten=1.35):
    """Noise stretched along the bedding; finer octaves are relatively shorter, like real laminae that break up."""
    v = np.zeros_like(s); a = 1; tot = 0; fa, fb = fs, float(ft)
    for o in range(octaves):
        v += a * perlin(s * fa, t * max(1, round(fb)), fa, max(1, round(fb)), seed + o * 17); tot += a; a *= gain; fa *= 2; fb *= 2 * shorten
    return v / tot


def lines(s, t, fs, ft, seed, sharp=.80, gain=.7, octaves=3):
    """Thin dark laminae: the zero crossings of stretched noise at several spacings, broken up along their length."""
    v = np.zeros_like(s); a = 1.0
    for o in range(octaves):
        n = perlin(s * fs, t * ft, fs, ft, seed + 13 * o); keep = smooth(-.25, .35, perlin(s * fs, t * ft * 3, fs, ft * 3, seed + 13 * o + 5))
        v = np.maximum(v, a * smooth(sharp, 1.0, 1 - np.abs(n) * 1.5) * keep); a *= gain; fs *= 2; ft *= 2
    return v


def mix(a, b, k): return a + (b - a) * np.clip(k, 0, 1)[..., None]
def C(*v): return np.float32(v)


def tapered(s, t, fs, ft, seed, width=.16, gather=.0):
    """Dark veins that swell, run thin and end, in loose bundles: 1 in the middle of a vein. fs veins per sheet across the bedding."""
    n = perlin(s * fs, t * ft, fs, ft, seed); w = width * smooth(-.25, .55, perlin(s * max(1, fs // 3), t * ft * 2, max(1, fs // 3), ft * 2, seed + 1) + gather)
    return smooth(1.0, .35, np.abs(n) / np.maximum(w, 1e-3)) * (w > .01)


def sheet(kind, n=2048, seed=1):
    """Linear albedo (n, n, 3) and a gloss-loss field 0…1 (veins and grain boundaries are a little rougher)."""
    x, y = grid(n); g = grain(n, seed + 99); patch = fbm(x, y, 3, 3, 3, .5, seed + 41)
    if kind == 'white':     # nearly plain; shoals of short grey-blue flecks, a breath of grey cloud, crystals that catch a different light
        s, t = bedding(x, y, seed, .26, .05, .005)
        cloud = smooth(-.2, .6, fbm(x, y, 2, 2, 4, .55, seed + 20) + .6 * streaks(s, t, 4, 1, 4, seed + 21)); fine = streaks(s, t, 14, 5, 4, seed + 30, .7)
        shoal = smooth(.02, .42, fbm(x, y, 3, 4, 3, .55, seed + 60) + .25 * streaks(s, t, 3, 1, 2, seed + 61)); fleck = smooth(.10, .52, streaks(s, t, 15, 11, 4, seed + 31, .62, 1.2)) * shoal
        thread = lines(s, t, 7, 2, seed + 80, .90, .6, 2) * smooth(.15, .5, streaks(s, t, 3, 1, 3, seed + 40) + .4 * patch)
        c = mix(C(.705, .700, .684), C(.545, .553, .567), cloud * .62); c = mix(c, C(.655, .625, .575), .35 * smooth(.1, .6, fbm(x, y, 3, 2, 4, .5, seed + 24)))
        c = mix(c, C(.52, .53, .55), .5 * smooth(.05, .5, fine) * cloud); c = mix(c, C(.29, .315, .37), fleck * .85); c = mix(c, C(.38, .385, .39), thread * .45)
        c = c * (1 + .030 * g[..., None]); rough = .35 * fleck + .2 * thread
    elif kind == 'grey':    # even lavender grey with faint lighter and darker laminae, and now and then a bundle of dark tapering veins
        s, t = bedding(x, y, seed, .17, .030, .0045)
        fine = streaks(s, t, 26, 5, 5, seed + 30, .78); broad = streaks(s, t, 5, 1, 4, seed + 20)
        where = smooth(.10, .42, streaks(s, t, 2, 1, 2, seed + 40, .4) + .25 * patch); vein = np.maximum(tapered(s, t, 13, 1, seed + 50, .22, .1), .8 * tapered(s, t, 29, 2, seed + 55, .24)) * where
        dash = smooth(.72, .95, lines(s, t, 12, 6, seed + 80, .86, .8, 2)) * smooth(.12, .4, fbm(x, y, 3, 3, 3, .5, seed + 44))
        c = mix(C(.505, .518, .566), C(.572, .583, .620), smooth(-.45, .45, broad)); c = c * (1 + .20 * fine)[..., None]
        c = mix(c, C(.215, .225, .262), vein * .80); c = mix(c, C(.17, .175, .185), dash * .7); c = c * (1 + .045 * g[..., None]); rough = .3 * vein + .4 * dash
    elif kind == 'dark':    # Creole: slate blue and white torn into each other, sharp at the crystal; folded more gently than the white, or the bands close into rings that catch the eye on every slab
        s, t = bedding(x, y, seed, .26, .09, .012)
        big = streaks(s, t, 4, 1, 3, seed + 40, .6) + .12 * patch; fine = streaks(s, t, 16, 5, 6, seed + 30, .88, 1.45); v = .55 * big + fine
        slate = smooth(-.20, .17, v); ink = smooth(.12, .52, v + .5 * streaks(s, t, 21, 5, 4, seed + 70, .8)); light = smooth(.10, .5, streaks(s, t, 30, 8, 4, seed + 75, .8)) * slate
        c = mix(C(.695, .70, .72), C(.215, .240, .305), slate * .92); c = mix(c, C(.125, .14, .178), ink * .75); c = mix(c, C(.56, .575, .61), light * .55)
        c = c * (1 + .05 * g[..., None]); rough = .35 * slate
    elif kind == 'flow':    # Candler Library: panels of one bed, medium grey; hand-wide bundles of darker laminae sweep across, fold back and fray out
        s, t = bedding(x, y, seed, .44, .060, .0105, (1, 2)); s2 = s + .035 * fbm(x, y, 13, 13, 3, .6, seed + 3); fine = streaks(s2, t, 21, 3, 6, seed + 30, .86, 1.22); mid = streaks(s2, t, 9, 1, 5, seed + 33, .74, 1.3)
        broad = streaks(s, t, 4, 1, 2, seed + 40, .55, 1.0) + .22 * fbm(x, y, 3, 3, 4, .55, seed + 41); calm = .35 + .65 * smooth(-.30, .22, fbm(x, y, 2, 2, 3, .5, seed + 60)); band = smooth(-.02, .34, broad + .30 * mid) * calm; line = lines(s2, t, 15, 3, seed + 70, .80, .85, 3) * (.12 + .88 * band)
        c = mix(C(.600, .612, .646), C(.500, .515, .557), smooth(-.35, .45, mid) * calm); c = c * (1 + .22 * fine)[..., None]; c = mix(c, C(.270, .290, .343) * (1 + .75 * fine)[..., None], band * (.42 + .40 * smooth(-.4, .3, fine)))
        c = mix(c, C(.705, .71, .72), .5 * smooth(.08, .42, -mid) * (1 - band)); c = mix(c, C(.130, .145, .185), line * .42); c = c * (1 + .036 * g[..., None]); rough = .3 * band + .2 * line
    elif kind == 'gold':    # white with grey seams drawn out and folded; some of the beds between them are stained with ochre
        s, t = bedding(x, y, seed, .75, .16, .014); v = streaks(s, t, 4, 2, 5, seed + 30, .60, 1.2); zone = smooth(-.22, .30, fbm(x, y, 2, 2, 3, .5, seed + 13)); thick = .35 + 1.1 * smooth(-.4, .5, fbm(x, y, 9, 9, 3, .6, seed + 12))
        seam = np.maximum(smooth(.052, .006, np.abs(v) / thick), .7 * smooth(.034, .004, np.abs(v - .20) / thick)) * zone; near = smooth(.20, .0, np.abs(v - .03)) * zone; bed = smooth(.0, .035, v) * smooth(.24, .17, v) * smooth(.0, .30, fbm(x, y, 3, 3, 3, .55, seed + 14) + .12) * zone; wisp = smooth(-.3, .4, streaks(s, t, 23, 5, 4, seed + 15, .75))
        c = mix(C(.690, .685, .665), C(.575, .585, .595), .7 * smooth(-.2, .5, fbm(x, y, 3, 3, 5, .55, seed + 16) + .4 * streaks(s, t, 9, 3, 4, seed + 17, .7))); c = mix(c, C(.44, .445, .44), near * .55 * wisp); c = mix(c, C(.47, .285, .105), bed * (.35 + .55 * wisp)); c = mix(c, C(.20, .195, .185), seam * (.45 + .4 * wisp))
        c = c * (1 + .034 * g[..., None]); rough = .35 * seam + .25 * bed
    elif kind == 'veil':    # School of Medicine: white with soft veils of lavender grey; along them long seams of one to five millimetres like drawn with ink, in loose bundles, that swell, fork and end
        s, t = bedding(x, y, seed, .30, .055, .0065); s2 = s + .020 * fbm(x, y, 11, 11, 4, .6, seed + 3); patch = fbm(x, y, 2, 2, 4, .5, seed + 41); k = n / 1024
        broad = streaks(s, t, 3, 1, 4, seed + 20, .58, 1.1) + .42 * patch; mid = streaks(s2, t, 9, 1, 5, seed + 33, .72, 1.25); fine = streaks(s2, t, 27, 4, 5, seed + 30, .80, 1.25)
        cloud = smooth(-.34, .40, broad); strand = smooth(-.10, .46, mid + .35 * broad) * (.30 + .70 * cloud)
        c = mix(C(.700, .700, .696), C(.560, .572, .604), cloud * .80); c = mix(c, C(.455, .472, .515), strand * .62); c = c * (1 + .10 * fine * (.4 + .6 * cloud))[..., None]
        def off(v): gx = (np.roll(v, -1, 1) - np.roll(v, 1, 1)) / 2; gy = (np.roll(v, -1, 0) - np.roll(v, 1, 0)) / 2; return np.abs(v) / np.maximum(blur(np.hypot(gx, gy), 2 * k), 1e-4) / k   # pixels to the zero line of v, so that a bend does not thicken the seam
        where = smooth(-.06, .30, streaks(s, t, 3, 1, 3, seed + 60, .55) + .34 * fbm(x, y, 3, 3, 3, .5, seed + 61)); w = .5 + 3.0 * smooth(-.20, .55, perlin(s * 6, t * 5, 6, 5, seed + 62)) ** 2
        v1 = off(perlin(s2 * 8 + .22 * fbm(x, y, 7, 7, 4, .6, seed + 64), t, 8, 1, seed + 63)); v2 = off(perlin(s2 * 19 + .30 * fbm(x, y, 9, 9, 4, .6, seed + 65), t * 2, 19, 2, seed + 66)); part = smooth(-.10, .30, perlin(s * 5, t * 4, 5, 4, seed + 67))
        seam = np.maximum(smooth(w + .8, w * .2, v1), .75 * smooth(w * .7 + .8, w * .15, v2) * part) * where; halo = smooth(15, 0, v1) * where
        c = mix(c, C(.42, .440, .490), halo * .42 * smooth(-.5, .4, fine)); c = mix(c, C(.215, .232, .272), seam * (.42 + .35 * smooth(-.3, .3, fine)))
        hook = lines(s2 + .03 * fbm(x, y, 17, 17, 3, .6, seed + 71), t, 11, 7, seed + 72, .86, .8, 2) * smooth(.12, .46, fbm(x, y, 3, 3, 3, .55, seed + 70)); c = mix(c, C(.22, .235, .265), hook * .45)   # short dark marks in shoals
        c = c * (1 + .034 * g[..., None]); rough = .35 * seam + .2 * strand
    elif kind == 'peach':   # pale peach with bundles of grey-brown streaks
        s, t = bedding(x, y, seed, .30, .06, .008); fine = streaks(s, t, 17, 4, 5, seed + 30, .78); band = smooth(.0, .5, streaks(s, t, 3, 1, 3, seed + 40, .55) + .45 * patch)
        c = mix(C(.705, .610, .515), C(.655, .535, .455), smooth(-.4, .5, streaks(s, t, 3, 1, 4, seed + 20) + .4 * patch)); c = mix(c, C(.70, .655, .59), .5 * smooth(0, .5, -fine))
        c = mix(c, C(.345, .285, .215), band * (.25 + .75 * smooth(-.15, .35, fine)) * .80); c = mix(c, C(.20, .17, .14), band * smooth(.3, .55, fine) * .6); c = c * (1 + .036 * g[..., None]); rough = .4 * band
    else:                   # Etowah pink: salmon to orange, drawn into brown streaks, some beds almost wholly brown-green
        s, t = bedding(x, y, seed, .36, .075, .010); fine = streaks(s, t, 15, 4, 5, seed + 30, .80); band = smooth(-.22, .30, streaks(s, t, 3, 1, 3, seed + 40, .6) + .55 * patch); murk = smooth(.17, .42, streaks(s, t, 2, 1, 4, seed + 44, .62) + .45 * fbm(x, y, 3, 3, 3, .5, seed + 45))
        c = mix(C(.625, .415, .330), C(.560, .325, .250), smooth(-.45, .5, streaks(s, t, 4, 1, 4, seed + 20) + .5 * fbm(x, y, 3, 3, 4, .55, seed + 21))); c = mix(c, C(.70, .535, .445), .6 * smooth(.0, .5, streaks(s, t, 6, 2, 4, seed + 22, .7)))
        c = mix(c, C(.300, .190, .135), band * (.2 + .8 * smooth(-.2, .35, fine)) * .78); c = mix(c, C(.185, .165, .125), murk * (.45 + .55 * smooth(-.35, .2, fine)) * .75); c = mix(c, C(.12, .095, .075), smooth(.35, .6, fine) * band * .6)
        c = c * (1 + .040 * g[..., None]); rough = .35 * band + .3 * murk
    light, colour, contrast = AGED[kind]; m = c.reshape(-1, 3).mean(0); c = m + (c - m) * contrast; l = (c @ C(.3, .55, .15))[..., None]
    return np.clip((l + (c - l) * colour) * light, .02, 1).astype(np.float32), np.clip(rough, 0, 1).astype(np.float32)


if __name__ == '__main__':
    import sys, cv2
    tiles = []
    for k, sd in KINDS: c, r = sheet(k, 1024, sd); print(k, 'mean', c.reshape(-1, 3).mean(0).round(3)); tiles.append(srgb(c))
    cv2.imwrite(sys.argv[1], (np.vstack([np.hstack(tiles[:4]), np.hstack(tiles[4:])])[:, :, ::-1] * 255).astype(np.uint8))
