"""People and streets: a murmur in which no word can be made out, and the far wash of traffic."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # runs in isolated mode (-I), which hides this folder
import numpy as np
from scipy.signal import resample_poly
from dsp import SR, WAV, band, circular, curve, db, load, noise, rms, slow, texture, wrap_add
from nature import N, flat, leveled, loop


def turns(x):
    """Where a reading voice speaks and where it pauses: list of (start, end) in samples."""
    h = N(.02); e = np.sqrt(np.mean(x[:len(x) // h * h].reshape(-1, h) ** 2, 1)); on = e > np.percentile(e, 80) * .12; out, a = [], None; quiet = 0
    for i, v in enumerate(on):
        if v: a = i if a is None else a; quiet = 0
        elif a is not None:
            quiet += 1
            if quiet > 14: out.append((a * h, (i - quiet + 2) * h)); a, quiet = None, 0
    return [q for q in out if .5 * SR < q[1] - q[0] < 9 * SR]


def murmur(rng, s=19.0):
    """Forty-odd people in small groups across a lawn, from public-domain readings in several languages. Each says a phrase, pauses, listens. Distance takes the consonants away."""
    n = N(s); near, far = np.zeros(n), np.zeros(n); files = sorted(p for p in Path(WAV).glob('librivox_*.wav') if p.stem != 'librivox_English_1'); voices = []  # that one reads an author who died in 1969: free in the United States, not yet everywhere
    for p in files:
        x = band(load(p.stem, 14), 90, 5000); q = turns(x)
        if q: voices.append((x / rms(x), q))
    for v in range(48):
        x, q = voices[v % len(voices)]; k = rng.uniform(.93, 1.09); t = rng.uniform(0, s); end = t + s; dist = rng.uniform(0, 1); g = db(-3 - 13 * dist)
        while t < end - 1:
            a, b = q[rng.integers(len(q))]; b = min(b, a + N(rng.uniform(1.0, 4.2))); w = min(N(.05), (b - a) // 3); y = x[a:b].copy(); y[:w] *= np.linspace(0, 1, w); y[-w:] *= np.linspace(1, 0, w); y = resample_poly(y, 1000, int(1000 * k)); d = len(y) / SR
            if t + d < end: wrap_add(near if dist < .3 else far, t * SR, y * g * db(rng.normal(0, 2)))
            t += d + rng.exponential(1.6) + .3
    H = np.zeros(n); h = noise(N(.55), rng) * np.exp(-6.5 * np.arange(N(.55)) / N(.55)); H[:len(h)] = h / np.sqrt(np.sum(h * h)); room = np.fft.irfft(np.fft.rfft(near * .5 + far) * np.fft.rfft(H), n)
    y = circular(near, curve([(90, -24), (180, -4), (400, 0), (1000, -3), (1800, -12), (3000, -26), (5000, -46)])) + circular(far, curve([(90, -24), (180, -5), (400, 0), (900, -5), (1500, -15), (2600, -34), (5000, -60)])) + circular(room, curve([(120, -20), (300, -2), (700, 0), (1500, -12), (3000, -34)])) * .8; return flat(circular(loop(leveled(y, 1.0, .75), 15), curve([(60, -30), (100, 0), (2600, 0), (4500, -30), (9000, -70)])), -26)


def traffic(rng, s=14.0):
    """Tyres on asphalt a few hundred metres off: a soft, slowly breathing wash without a single car to point at."""
    n = N(s); y = np.zeros(n)
    for lo, hi, g, f in ((55, 160, -3, .35), (160, 420, 0, .3), (420, 1100, -2, .25), (1100, 2100, -14, .3)): x = circular(noise(n, rng), curve([(lo / 3, -50), (lo, 0), (hi, 0), (hi * 3, -44)])); y += flat(x, g) * np.exp(.24 * slow(n, rng, f, .3))
    return loop(y)


def brook(rng, s=10.0):
    """A small creek over stones, from the park service recording of a stream in the redwoods, spread out into an even loop."""
    n = N(s); x = leveled(texture(band(load('nps_nri-StreamMUWO', .2, 4.8), 160, 11000), n, rng, (.25, .6), 6, .6)); return loop(circular(x, curve([(120, -20), (350, -3), (900, 0), (3000, -2), (7000, -6), (11000, -14)])))


LOOPS = {'murmur': murmur, 'traffic': traffic, 'brook': brook}

if __name__ == '__main__':
    from scipy.io import wavfile
    from dsp import todb
    for k, f in LOOPS.items(): x = f(np.random.default_rng(21)); wavfile.write(f'.cache/audio-work/out/loop_{k}.wav', SR, x.astype(np.float32)); e = [todb(rms(q)) for q in np.array_split(x, 19)]; print(f'{k:10s} {len(x) / SR:5.1f} s  rms {todb(rms(x)):6.1f}  peak {todb(np.abs(x).max()):6.1f}  short-term {min(e):.1f}…{max(e):.1f}')
