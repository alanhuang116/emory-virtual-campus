"""What moves on campus besides feet: a bicycle, a flying disc, wings, a squirrel, the doors of the shuttle.
Tyres, freewheel and engines are computed in the browser (src/audio/wheels.ts); here are the single sounds."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # runs in isolated mode (-I), which hides this folder
import numpy as np
from scipy.signal import istft, stft
from dsp import SR, active_rms, band, db, fade, gate, level, load, noise, tail, todb
from nature import N
from steps import eq, grit, mix, onset, speed, thud, unit

S = 'oga_100-CC0-SFX_0_'; SQ = 'inat_sq-769230_sq-769230'; DV = 'inat_dove-1073774_dove-1073774'


def body(rng, parts, n, soft=.0012):
    """Something light that was hit: partials that die away at their own rates. (Hz, seconds, gain)"""
    t = np.arange(N(n)) / SR; return sum(g * np.sin(2 * np.pi * f * rng.uniform(.97, 1.03) * t + rng.uniform(0, 1)) * np.exp(-t / d) for f, d, g in parts) * np.minimum(1, t / soft)


def moving(x, centre, width):
    """Noise through a band that wanders: centre(t) and width(t) in Hz."""
    n = 1024; _, t, X = stft(x, SR, nperseg=n, noverlap=n * 3 // 4); f = np.fft.rfftfreq(n, 1 / SR)[:, None]; c = centre(t)[None]; w = width(t)[None]; _, y = istft(X * np.exp(-.5 * ((f - c) / w) ** 2), SR, nperseg=n, noverlap=n * 3 // 4); return y[:len(x)]


def call(rec, a, b, lo, hi, quiet, strength=1.7):
    """An animal out of a field recording: band, hiss of the same recording taken away."""
    pre = min(a, .2); x = gate(band(load(rec, a - pre, b + .2), lo, hi), band(load(rec, *quiet), lo, hi), strength); return x[N(pre):len(x) - N(.2)]


def bicycle(rng):
    out = {'bell': (fade(load(S + 'bell_03')[N(.045):N(1.62)], .001, .7), -21)}
    rat = [onset(load(S + k)) for k in ('metal_07', 'metal_02', 'tools_02')]
    for i in range(3):
        slap = [(eq(unit(speed(rat[(i + j) % 3][:N(.12)], rng.uniform(1.05, 1.5))), [(200, -30), (900, -8), (2500, 0), (7000, -4)]), -9 - 3 * j, .012 + .034 * j + rng.uniform(0, .02)) for j in range(4)]
        out[f'jolt-{i + 1}'] = (mix((thud(rng, 118, .04, 420), 0, 0), (thud(rng, 92, .05, 300), -5, .05 + rng.uniform(0, .02)), *slap)[:N(.36)], -21)
    out['stand-up'] = (mix((eq(unit(onset(load(S + 'metal_11'))[:N(.2)]), [(150, -10), (700, 0), (5000, -3), (9000, -10)]), 0, 0), (eq(unit(onset(load(S + 'spring_03'))[:N(.16)]), [(300, -16), (1500, -3), (6000, -8)]), -13, .03)), -25)          # the stand springs up
    out['stand-down'] = (mix((eq(unit(onset(load(S + 'spring_03'))[:N(.14)]), [(300, -16), (1500, -3), (6000, -8)]), -12, 0), (eq(unit(onset(load(S + 'metal_10'))[:N(.3)]), [(120, -6), (600, 0), (4000, -4), (9000, -12)]), 0, .09), (thud(rng, 120, .03), -8, .1)), -24)  # and down, and takes the weight
    for i, (sec, sing) in enumerate(((.62, 0), (.8, 0), (.75, .5))):
        t = np.arange(N(sec)) / SR; turn = 1 + .35 * np.sin(2 * np.pi * (3.4 * t - 1.9 * t * t) + rng.uniform(0, 6)); y = moving(noise(len(t), rng), lambda q: 2600 - 900 * q / sec, lambda q: 900 + 0 * q); y = unit(y) * turn
        if sing: f = 1240 * (1 + .012 * np.sin(2 * np.pi * 31 * t) - .05 * t / sec); ph = 2 * np.pi * np.cumsum(f) / SR; y = y * .8 + sing * (np.sin(ph) + .55 * np.sin(2 * ph + 1) + .3 * np.sin(3 * ph + 2)) * (.6 + .4 * band(noise(len(t), rng), None, 40, 2) * 9).clip(0, 1.4) * np.minimum(1, t / .08)
        out[f'brake-{i + 1}' if not sing else 'squeal'] = (y * np.minimum(1, t / .05) * np.minimum(1, (sec - t) / .3) ** 1.4, -27)
    return out


def disc(rng):
    out = {}
    for i, sec in enumerate((.42, .5)):
        t = np.arange(N(sec)) / SR; y = moving(noise(len(t), rng), lambda q: 420 + 1250 * np.sin(np.pi * np.minimum(1, q / sec * 1.25)) ** 2, lambda q: 260 + 380 * np.sin(np.pi * np.minimum(1, q / sec)) ** 2)
        out[f'throw-{i + 1}'] = (unit(y) * np.minimum(1, t / .1) ** 1.6 * np.exp(-np.maximum(0, t - .13) / .1) * (1 + .25 * np.sin(2 * np.pi * 15 * t)), -26)
    for i, (k, gap) in enumerate((('hit_01', 0), ('other_06', .017), ('hit_01', .011))):
        hand = eq(unit(speed(onset(load(S + k))[:N(.14)], rng.uniform(.92, 1.12))), [(120, -8), (350, 0), (2200, 0), (5000, -7), (9000, -16)]); hollow = unit(body(rng, [(410, .03, 1), (735, .02, .7), (1290, .012, .5), (2080, .008, .3)], .16))
        out[f'catch-{i + 1}'] = (mix((hand, 0, 0), (hollow, -4, .001), *([(speed(hand, 1.1), -6, gap)] if gap else [])), -23)
    for i, s in enumerate(('leaves01', 'leaves02')):
        slide = eq(unit(speed(onset(load('oga_kdd_DifferentSteps_0_' + s))[:N(.4)], 1.25)), [(200, -16), (900, -3), (3000, 0), (7000, -8)]); hollow = unit(body(rng, [(360, .035, 1), (640, .022, .6), (1150, .012, .3)], .2)); out[f'drop-{i + 1}'] = (mix((hollow, 0, 0), (thud(rng, 130, .035), -3, 0), (slide, -7, .015), (hollow * .6, -9, .13 + .03 * i)), -25)
    return out


def animals(rng):
    out = {}
    for i, (a, b) in enumerate(((.825, 1.3), (1.872, 2.25), (3.192, 3.55))): out[f'quaa-{i + 1}'] = (tail(fade(call(SQ, a, b, 1100, 6500, (3.62, 4.5)), .006, .06), .35, .14, rng, 900, 5000, 7), -21)  # the long grating call
    for i, (a, b) in enumerate(((7.562, 7.69), (8.234, 8.36), (3.192, 3.3))): x = call(SQ, a, b, 1100, 7000, (3.62, 4.5)); t = np.arange(len(x)) / SR; out[f'kuk-{i + 1}'] = (tail(fade(x * np.exp(-np.maximum(0, t - .035) / .035), .003, .02), .3, .16, rng, 900, 5000, 7), -21)  # the short bark before it
    out['dove'] = (tail(fade(call(DV, 3.42, 6.98, 400, 1150, (7.0, 7.85), 1.9), .04, .12), .8, .18, rng, 300, 1200, 6), -22)
    for i, (beats, every, clap) in enumerate(((10, .108, 5), (8, .118, 3))):                                          # a pigeon goes up: the wings meet at the first beats
        y = np.zeros(N(beats * every + .25)); at = .01
        for k in range(beats):
            m = N(.075); w = np.sin(np.pi * np.arange(m) / m) ** 1.5; puff = band(noise(m + 800, rng), 300, 2600, 2)[400:-400] * w; j = N(at); y[j:j + m] += unit(puff) * np.exp(-k / 5.5) * rng.uniform(.85, 1.15)
            if k < clap: c = N(.02); q = band(noise(c + 800, rng), 700, 5200, 2)[400:-400] * np.exp(-np.arange(c) / SR / .0035); y[j + m // 3:j + m // 3 + c] += unit(q) * 1.5 * np.exp(-k / 3.5)
            at += every * rng.uniform(.95, 1.06)
        out[f'wings-{i + 1}'] = (y, -25)
    for i in range(2):                                                                                               # a small bird: faster, softer, higher
        y = np.zeros(N(.62)); at = .008
        for k in range(9): m = N(.034); w = np.sin(np.pi * np.arange(m) / m) ** 1.4; j = N(at); y[j:j + m] += unit(band(noise(m + 800, rng), 900, 6000, 2)[400:-400]) * w * np.exp(-k / 5) * rng.uniform(.8, 1.2); at += .057 * rng.uniform(.93, 1.08)
        out[f'flit-{i + 1}'] = (y, -29)
    leaf = [onset(load('oga_kdd_DifferentSteps_0_' + s)) for s in ('leaves01', 'leaves02')]
    for i in range(2):                                                                                               # four small feet through leaves, in bounds
        y = np.zeros(N(.95)); at = .005
        for k in range(8): q = speed(leaf[(i + k) % 2][N(rng.uniform(0, .05)):][:N(.16)], rng.uniform(1.6, 2.2)); q = fade(eq(unit(q), [(300, -24), (1200, -5), (3500, 0), (9000, -5)]), .001, .03); j = N(at); y[j:j + len(q)] += q[: len(y) - j] * rng.uniform(.55, 1) * (1 - k / 14); at += (.085 if k % 2 == 0 else .145) * rng.uniform(.9, 1.1)
        out[f'rustle-{i + 1}'] = (y, -28)
    return out


def shuttle(rng):
    hiss = lambda sec, fall: (lambda t: unit(band(noise(len(t), rng), 1700, 9500, 2)) * np.minimum(1, t / .012) * np.exp(-t / fall))(np.arange(N(sec)) / SR); slide = lambda sec: (lambda t: unit(band(noise(len(t), rng), 180, 1500, 2)) * np.sin(np.pi * t / sec) ** .7 * (1 + .3 * np.sin(2 * np.pi * 17 * t)))(np.arange(N(sec)) / SR)
    stop = eq(unit(onset(load(S + 'door_close_04'))[:N(.35)]), [(60, 0), (300, 0), (1200, -5), (4000, -14), (9000, -26)]); rubber = eq(unit(onset(load(S + 'slam_02'))[:N(.4)]), [(60, 0), (250, 0), (900, -7), (3000, -18), (9000, -32)])
    return {'doors-open': (mix((hiss(.7, .16), 0, 0), (stop, -9, .1), (slide(.75), -13, .15), (stop, -5, .86)), -23), 'doors-close': (mix((hiss(.3, .07), -4, 0), (slide(.8), -12, .08), (rubber, 0, .84), (hiss(.5, .1), -7, 1.0)), -23)}


def build(rng):
    out = {**bicycle(rng), **disc(rng), **animals(rng), **shuttle(rng)}
    return [(k, level(fade(x, .0008, min(.25, len(x) / SR * .3)), g, -3), {}) for k, (x, g) in out.items()]


if __name__ == '__main__':
    from scipy.io import wavfile
    for k, x, _ in build(np.random.default_rng(61)): wavfile.write(f'.cache/audio-work/out/thing_{k}.wav', SR, x.astype(np.float32)); print(f'{k:9s} {len(x) / SR:4.2f} s  rms {todb(active_rms(x)):6.1f}  peak {todb(np.abs(x).max()):6.1f}')
