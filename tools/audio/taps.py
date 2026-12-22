"""Sounds of the interface: paper, stone, a wooden mallet, a camera shutter. Short, quiet, never musical tricks."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # runs in isolated mode (-I), which hides this folder
import numpy as np
from dsp import SR, active_rms, band, circular, curve, db, fade, level, load, noise, tail, todb
from nature import N

R = 'oga_RPGsounds_Kenney_'
def unit(x): return x / active_rms(x)
def eq(x, pts): return circular(np.pad(x, (0, 3000)), curve(pts))[:len(x)]
def trim(x, th=.03, pre=.003): i = int(np.argmax(np.abs(x) > np.abs(x).max() * th)); return x[max(0, i - int(pre * SR)):]


def modes(rng, parts, n, strike=.0008):
    """A small struck body: partials that die away at their own rates, begun by the touch of a soft mallet."""
    t = np.arange(N(n)) / SR; y = sum(g * np.sin(2 * np.pi * f * t + rng.uniform(0, .4)) * np.exp(-t / d) for f, d, g in parts); a = np.minimum(1, t / strike); touch = band(noise(len(t), rng), 300, 5000, 2) * np.exp(-t / .0035); return y * a + touch * .12


def turn(k, a, b): return fade(eq(load(R + k)[N(a):N(b)], [(120, -16), (400, -4), (1500, 0), (5000, -3), (9000, -10)]), .035, .06)


def lay(*l):
    n = max(len(x) + N(at) for x, g, at in l); y = np.zeros(n)
    for x, g, at in l: y[N(at):N(at) + len(x)] += x * db(g)
    return y


def build(rng):
    stone = lambda f, n=.16: modes(rng, [(f, .022, 1), (f * 2.31, .012, .5), (f * 3.87, .007, .3), (f * .52, .03, .5)], n); wood = lambda f, n=.3: modes(rng, [(f, .06, 1), (f * 2.74, .024, .35), (f * 5.1, .01, .14)], n)
    paper = lambda k, a, b: eq(unit(trim(load(R + k))[N(a):N(b)]), [(120, -14), (400, -3), (1500, 0), (5000, -3), (9000, -9)]); sfx = lambda k: load('oga_100-CC0-SFX_0_' + k)
    marimba = lambda f, n=1.2: modes(rng, [(f, .34, 1), (f * 3.93, .07, .16), (f * 9.4, .02, .05)], n, .0016)
    out = {
        'tick': (stone(1650, .07), -30), 'select': (lay((unit(stone(980)), 0, 0), (unit(stone(1480, .1)), -7, .012)), -27),
        'open': (lay((paper('bookOpen', 0, .16), 0, 0), (unit(wood(210, .2)), -9, .012)), -26), 'close': (lay((eq(unit(trim(load(R + 'bookClose'))[:N(.2)]), [(80, -4), (200, 0), (900, -3), (3000, -11), (8000, -20)]), 0, 0),), -26),
        'page': (turn('bookFlip2', .045, .37), -29), 'page-2': (turn('bookFlip1', .29, .56), -29),
        'arrive': (tail(lay((marimba(523.25), 0, 0), (marimba(783.99), -3, .16)), .9, .22, rng, 300, 4000, 5), -29),       # two warm notes, a fifth apart
        'start': (tail(lay((marimba(392.0, 1.6), 0, 0), (marimba(587.33, 1.6), -2, .14), (marimba(783.99, 1.8), -4, .3), (unit(wood(196, .3)), -14, 0)), 1.4, .28, rng, 250, 4000, 5), -27),
        'shutter': (lay((eq(unit(trim(sfx('switch_01'))[:N(.09)]), [(200, -10), (800, 0), (5000, -1), (9000, -8)]), 0, 0), (eq(unit(trim(sfx('switch_02'))[:N(.12)]), [(200, -6), (800, 0), (4000, -4), (9000, -12)]), -3, .085), (band(noise(N(.09), rng), 1500, 7000, 2) * np.hanning(N(.09)), -20, .015)), -25),
    }
    return [(k, level(fade(x, .0008, min(.3, len(x) / SR * .4)), g, -4), {}) for k, (x, g) in out.items()]


if __name__ == '__main__':
    from scipy.io import wavfile
    for k, x, _ in build(np.random.default_rng(31)): wavfile.write(f'.cache/audio-work/out/tap_{k}.wav', SR, x.astype(np.float32)); print(f'{k:9s} {len(x) / SR:4.2f} s  rms {todb(active_rms(x)):6.1f}  peak {todb(np.abs(x).max()):6.1f}')
