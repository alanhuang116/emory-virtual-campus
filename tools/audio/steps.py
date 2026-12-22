"""Footsteps for every kind of ground. Recorded steps are the core; weight and grit are added so that one pair of shoes walks everywhere."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # runs in isolated mode (-I), which hides this folder
import numpy as np
from scipy.signal import resample_poly
from dsp import SR, active_rms, band, circular, curve, db, fade, level, load, noise, rms, todb

K = 'oga_RPGsounds_Kenney_footstep0'; F = 'oga_fantozzi_Fantozzi-'; T = 'oga_kdd_DifferentSteps_0_'; C = 'oga_corsica_Corsica_S-Walking_on_snow_covered_gravel_'


def onset(x, th=.12, pre=.006):
    i = int(np.argmax(np.abs(x) > np.abs(x).max() * th)); return x[max(0, i - int(pre * SR)):]


def speed(x, k):
    """Played k times faster (pitch and length together, like another foot)."""
    return resample_poly(x, 1000, int(round(1000 * k)))


def eq(x, points): return circular(np.pad(x, (0, 2048)), curve(points))[:len(x)]
def unit(x): return x / active_rms(x)


def mix(*layers):
    n = max(len(x) + int(at * SR) for x, g, at in layers); y = np.zeros(n)
    for x, g, at in layers: i = int(at * SR); y[i:i + len(x)] += x * db(g)
    return y


def thud(rng, f=88, d=.045, soft=260, n=.24):
    """Body weight meeting the ground."""
    t = np.arange(int(n * SR)) / SR; f *= rng.uniform(.9, 1.12); ph = 2 * np.pi * np.cumsum(f * (1 + .7 * np.exp(-t / .012))) / SR; a = np.minimum(1, t / .004) * np.exp(-t / d); w = band(noise(len(t), rng), 40, soft, 2) * np.exp(-t / (d * .7)); return unit(np.sin(ph) * a + w / (rms(w) + 1e-9) * .3 * a)


def grit(rng, n, rate, lo, hi, shape, size=(.0006, .003)):
    """Small particles giving way: many tiny clicks under an envelope."""
    y = np.zeros(int(n * SR) + 800); t = np.arange(len(y)) / SR; p = np.maximum(0, shape(t)); p = p / p.sum(); k = rng.poisson(rate * n)
    for i in rng.choice(len(y), k, p=p):
        m = int(rng.uniform(*size) * SR) + 4; g = noise(m, rng) * np.exp(-4 * np.arange(m) / m) * rng.lognormal(0, .7); y[i:i + m] += g[: len(y) - i]
    return unit(band(y, lo, hi, 2))


def swish(rng, src, lo, hi, rise=.03, hold=.1, fall=.12):
    """The recorded brush of grass or leaves with its hard edges taken off."""
    x = band(src, lo, hi, 2); e = np.sqrt(np.convolve(x * x, np.ones(700) / 700, 'same')) + 1e-6; x = x / (e / e.max()) ** .55; t = np.arange(len(x)) / SR; return unit(x * np.minimum(1, t / rise) ** 1.3 * np.where(t < rise + hold, 1, np.exp(-(t - rise - hold) / fall * 2)))


def two(h=.0, toe=.1): return lambda t: np.exp(-((t - h) / .02) ** 2) + .8 * np.exp(-((t - toe) / .045) ** 2) * (t > .02)


def build(rng):
    out = []; ken = [onset(load(f'{K}{i}')) for i in range(10)]; sand = [onset(load(F + 'Sand' + s)) for s in ('L1', 'L2', 'L3', 'R1', 'R2', 'R3')]; drag = [onset(load(F + 'Stone' + s)) for s in ('L1', 'L2', 'L3', 'R1', 'R2', 'R3')]
    leaf = [onset(load(T + 'leaves01')), onset(load(T + 'leaves02'))]; wood = [onset(load(T + f'wood0{i}')) for i in (1, 2, 3)]; mud = onset(load(T + 'mud02')); stone = onset(load(T + 'stone01')); rub = onset(load(T + 'gravel'))
    snow = [onset(load(C + s)) for s in ('02', '03', '06', '08', '11', '13', '15', '17')]; ice = [onset(load(C + 'and_ice_' + s)) for s in ('01', '03', '05', '09', '18', '20', '21')]
    def add(name, i, x, target, n=.4): out.append((f'{name}-{i + 1}', level(fade(onset(x, .05, .004)[:int(n * SR)], .0015, .09), target, -4), {}))
    r = lambda a=.94, b=1.07: rng.uniform(a, b); hard = [0, 1, 2, 3, 7, 5, 6, 9]
    for i, k in enumerate(hard):
        a, t = unit(ken[k]), .085 + .02 * rng.random()
        add('concrete', i, mix((eq(speed(a, r()), [(80, -2), (250, 0), (900, 0), (3500, -2), (9000, -7)]), 0, 0), (grit(rng, .2, 260, 1800, 7500, two(0, t)), -17, 0), (thud(rng, 96, .03), -9, 0)), -22)
    for i, k in enumerate([1, 3, 4, 7, 0, 6]):
        a, t = unit(ken[k]), .09 + .02 * rng.random()
        add('asphalt', i, mix((eq(speed(a, r(.9, 1.0)), [(80, -1), (250, 0), (900, -1), (3000, -6), (8000, -14)]), 0, 0), (grit(rng, .24, 420, 1500, 6500, two(0, t)), -12, 0), (thud(rng, 90, .034), -7, 0)), -22.5)
    for i, k in enumerate([2, 0, 5, 1, 9, 3]):
        a, t = unit(ken[k]), .08 + .02 * rng.random()
        add('brick', i, mix((eq(speed(a, r(1.02, 1.12)), [(80, -4), (250, -1), (1200, 2), (3500, 0), (9000, -6)]), 0, 0), (grit(rng, .2, 300, 2200, 8000, two(0, t)), -14, 0), (thud(rng, 104, .026), -10, 0)), -22)
    for i, k in enumerate([0, 2, 7, 5, 1]):
        a = unit(ken[k]); add('stone', i, mix((eq(speed(a, r(1.0, 1.1)), [(80, -5), (300, -1), (1500, 2), (4000, 1), (9000, -5)]), 0, 0), (unit(speed(stone, r(.96, 1.1))), -9, 0), (thud(rng, 112, .024), -12, 0)), -22)
    for i, k in enumerate([0, 1, 2, 0, 2]):
        add('wood', i, mix((unit(speed(wood[k], r(.9, 1.1))), 0, 0), (eq(unit(ken[[0, 3, 7, 1, 2][i]]), [(80, 0), (400, -1), (1500, -6), (6000, -14)]), -8, 0), (thud(rng, 128, .05), -5, 0)), -21.5)
    for i in range(8):
        s, u = sand[i % 6], sand[(i * 5 + 2) % 6]
        add('grass', i, mix((swish(rng, speed(s, r(.85, 1.1)), 1100, 6500, .022, .07 + .05 * rng.random(), .15), 0, .004), (swish(rng, speed(u, r(.8, 1.0)), 700, 4200, .03, .05, .13), -4, .06 + .03 * rng.random()), (thud(rng, 78, .04, 200), -3, 0)), -25)
    for i in range(6):
        s, u = leaf[i % 2], drag[i % 6]
        add('mulch', i, mix((unit(band(speed(s, r(.85, 1.15)), 600, 9000)), 0, .002), (swish(rng, speed(u, r()), 900, 6000, .02, .08, .16), -5, .05), (thud(rng, 80, .042, 220), -5, 0)), -24)
    for i in range(5):
        add('dirt', i, mix((thud(rng, 84, .045, 320), 0, 0), (swish(rng, speed(drag[i % 6], r(.85, 1.0)), 400, 3600, .012, .05, .12), -3, 0), (eq(unit(ken[(i * 3 + 4) % 10]), [(80, 0), (300, -2), (1000, -9), (4000, -20)]), -4, 0)), -24)
    for i in range(6):
        add('gravel', i, mix((unit(band(speed(ice[i % 7], r(.95, 1.12)), 350, 11000)), 0, 0), (unit(band(speed(rub[int(.05 * i * SR):], r(1, 1.2)), 900, 11000))[:int(.3 * SR)], -5, .03), (thud(rng, 84, .038), -8, 0)), -21.5, .46)
    for i in range(8):
        add('snow', i, mix((eq(unit(speed(snow[i], r(.92, 1.06))), [(100, -4), (300, 1), (1200, 3), (3000, -1), (8000, -7)]), 0, 0), (thud(rng, 74, .05, 180), -6, 0)), -23.5, .5)
    for i, k in enumerate([1, 4, 7, 3, 6]):
        add('track', i, mix((eq(speed(unit(ken[k]), r(.85, .98)), [(80, 1), (250, 0), (700, -4), (2500, -14), (8000, -26)]), 0, 0), (swish(rng, speed(sand[i], 1.05), 1200, 5000, .01, .04, .08), -13, .02), (thud(rng, 98, .036), -3, 0)), -23.5)
    for i, k in enumerate([0, 2, 5, 7]):
        t = np.arange(int(.32 * SR)) / SR; ring = sum(np.sin(2 * np.pi * f * r(.98, 1.02) * t + i) * np.exp(-t / d) * g for f, d, g in ((430, .07, 1), (1130, .05, .6), (1890, .035, .4), (3270, .02, .25))); add('metal', i, mix((unit(speed(ken[k], r(1, 1.08))), 0, 0), (unit(fade(ring, .001, .05)), -9, .001), (thud(rng, 120, .03), -9, 0)), -22)
    for i in range(6):  # laid over any hard step when the ground is wet, and the whole step in shallow water
        n = .34; t0 = .07 + .03 * rng.random(); w = grit(rng, n, 1500, 1600, 9500, lambda t: np.exp(-((t - .006) / .012) ** 2) + .7 * np.exp(-((t - t0) / .05) ** 2) * (t > .02), (.0008, .004)); t = np.arange(int(n * SR)) / SR; b = np.zeros(len(t))
        for _ in range(int(rng.integers(5, 10))):  # drops closing: short rising tones
            at = rng.uniform(.02, .2); f = rng.uniform(900, 3800); d = rng.uniform(.004, .012); q = t - at; b += np.where(q > 0, np.sin(2 * np.pi * f * (q + 6 * q * q)) * np.exp(-np.maximum(q, 0) / d) * rng.uniform(.2, 1), 0)
        add('wet', i, mix((w, 0, 0), (unit(b), -7, 0)), -25)
    for i, k in enumerate([1, 3]): add('land', i, mix((thud(rng, 70, .08, 340, .36), 0, 0), (thud(rng, 92, .05, 500), -5, .045 + .02 * i), (eq(unit(ken[k]), [(80, 0), (400, -2), (1500, -8), (6000, -18)]), -5, 0)), -19)
    for i in range(3): add('cloth', i, eq(load(f'oga_RPGsounds_Kenney_cloth{i + 1}'), [(150, -8), (500, 0), (2500, 0), (7000, -5)]), -27, .42)
    return out


if __name__ == '__main__':
    from scipy.io import wavfile
    s = 0
    for n, x, m in build(np.random.default_rng(5)):
        wavfile.write(f'.cache/audio-work/out/step_{n}.wav', SR, x.astype(np.float32)); s += len(x) / SR; print(f'{n}:{len(x) / SR:.2f}s/{todb(active_rms(x)):.0f}/{todb(np.abs(x).max()):.0f}', end='  ')
    print('\ntotal', round(s, 1))
