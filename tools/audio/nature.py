"""Rain, wind, summer insects and thunder. Loops are exactly periodic, so they have no join."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # runs in isolated mode (-I), which hides this folder
import numpy as np
from scipy.signal import fftconvolve
from dsp import SR, active_rms, band, circular, curve, db, fade, level, load, noise, rms, slow, tail, texture, todb, wrap_add

N = lambda s: int(s * SR)
flat = lambda x, target: x * db(target) / rms(x)


def loop(x, crest=17.0, target=-26.0):
    """Finish a loop: single spikes that would pass the crest are rounded off, then the level is set."""
    for _ in range(3): x = x / rms(x); c = db(crest); k = c * .6; a = np.abs(x); x = np.where(a > k, np.sign(x) * (k + (c - k) * np.tanh((a - k) / (c - k))), x)
    return flat(x, target)


def leveled(x, win=.5, amount=.8):
    """Take the slow unevenness out of a periodic sound, so that a passing swell does not give the loop away."""
    k = np.exp(-.5 * (np.fft.fftfreq(len(x), 1 / SR) * win * 2.2) ** 2 * 4); e = np.sqrt(np.maximum(1e-12, np.fft.ifft(np.fft.fft(x * x) * k).real)); return x / (e / e.mean()) ** amount


# ---- rain ----------------------------------------------------------------------------------------------------------
def rain_leaves(rng, s=15.0):
    """Steady rain on leaves and grass: the park service recording, spread out into a long even texture, with nearer drops on leaves."""
    n = N(s); src = band(load('nps_nri-RainDEPO', .1, 4.8), 180, 15000); x = leveled(texture(src, n, rng, (.2, .5), 6, .8)); x = circular(x, curve([(60, -30), (180, -8), (500, -2), (1500, 0), (5000, 0), (9000, -1), (15000, -8)])); d = np.zeros(n)
    for _ in range(int(s * 26)):  # fat drops from the canopy, each a soft tap
        m = N(rng.uniform(.004, .016)); f = rng.uniform(700, 2600); t = np.arange(m) / SR; g = (np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * .6 + noise(m, rng) * .5) * np.minimum(1, t / .0006) * np.exp(-5 * np.arange(m) / m); wrap_add(d, rng.integers(0, n), g * rng.lognormal(0, .8))
    return loop(flat(x, 0) + flat(circular(d, curve([(200, -20), (600, 0), (4000, 0), (9000, -10)])), -14))


def rain_hard(rng, s=13.0):
    """Rain on pavement and roofs: thousands of small splashes, brighter and closer, with the odd ringing bubble."""
    n = N(s); x = np.zeros(n)
    for _ in range(int(s * 1500)):
        m = N(rng.uniform(.0008, .0035)); t = np.arange(m) / m; wrap_add(x, rng.integers(0, n), noise(m, rng) * np.minimum(1, t * 12) * np.exp(-5 * t) * rng.lognormal(0, .75))
    x = circular(x, curve([(150, -26), (600, -10), (1800, -3), (4200, 0), (8000, -2), (14000, -9)])); b = np.zeros(n)
    for _ in range(int(s * 42)):
        f = rng.uniform(1300, 5200) ; tau = rng.uniform(.002, .009); m = N(tau * 6); t = np.arange(m) / SR; wrap_add(b, rng.integers(0, n), np.sin(2 * np.pi * f * t * (1 + 3 * t)) * np.minimum(1, t / .0005) * np.exp(-t / tau) * rng.lognormal(0, .7))
    bed = circular(noise(n, rng), curve([(80, -12), (300, -9), (900, -8), (2500, -6), (6000, -5), (12000, -12)])); src = band(load('nps_nri-RainDEPO', .1, 4.8), 500, 15000); return loop(flat(x, 0) + flat(b, -13) + flat(bed, -5) + flat(leveled(texture(src, n, rng, (.2, .5), 5)), -4))


# ---- wind ----------------------------------------------------------------------------------------------------------
def leaves(rng, s=16.0):
    """A canopy moving: countless leaves touching. Broad flutter with small gusts of its own; the big gusts come from the game's wind."""
    n = N(s); x = np.zeros(n); g = np.exp(.3 * slow(n, rng, .5, .3)); p = np.cumsum(g); p /= p[-1]
    for _ in range(int(s * 2600)):
        m = N(rng.uniform(.002, .014)); t = np.arange(m) / m; wrap_add(x, np.searchsorted(p, rng.random()), noise(m, rng) * np.sin(np.pi * t) ** 2 * rng.lognormal(0, .8))
    x = circular(x, curve([(200, -34), (700, -17), (1600, -6), (3000, 0), (5200, -1), (8000, -6), (13000, -16)])); y = circular(noise(n, rng), curve([(120, -14), (350, -8), (900, -7), (2200, -8), (5000, -14), (10000, -26)])); y *= np.exp(.2 * slow(n, rng, .5, .3)); return loop(flat(x, 0) + flat(y, -5))


def air(rng, s=12.0):
    """The low, broad breath of moving air round corners and ears."""
    n = N(s); a = circular(noise(n, rng), curve([(25, -40), (60, -8), (120, 0), (260, -4), (600, -13), (1400, -25), (4000, -44)])) * np.exp(.22 * slow(n, rng, 1.1, .3)); b = circular(noise(n, rng), curve([(150, -30), (380, 0), (620, -2), (1100, -14), (3000, -34)])) * np.exp(.35 * slow(n, rng, .7, .3)); return loop(flat(a, 0) + flat(b, -9))


# ---- summer nights and days ----------------------------------------------------------------------------------------
def crickets(rng, s=12.0):
    """Field crickets, from the park service recording, made periodic by letting the end run into the beginning."""
    n, m = N(s), N(1.6); x = band(load('nps_nri-Cricket', 4.0, 4.0 + s + 1.7), 3000, 10500)[:n + m]; w = np.sin(.5 * np.pi * np.arange(m) / m) ** 2; y = x[:n].copy(); y[:m] = x[:m] * np.sqrt(w) + x[n:n + m] * np.sqrt(1 - w); return loop(leveled(y, 1.2, .6))


def pulse(rng, f0, teeth, dur, q=26):
    """One wing stroke: scraper over file (a train of tooth strikes) heard through the resonance of the wing."""
    n = N(dur); t = np.arange(n) / SR; k = int(dur * teeth); y = np.zeros(n + 600)
    for i in range(k): y[int(np.clip((i + rng.normal(0, .08)) / teeth, 0, dur) * SR)] += .5 + .5 * (i / k) + rng.normal(0, .12)
    h = np.arange(600) / SR; r = sum(g * np.sin(2 * np.pi * f * h + p) * np.exp(-np.pi * f / q * h) for f, g, p in f0); return fftconvolve(y, r)[:n + 600] * np.concatenate([np.minimum(1, t / .006), np.ones(600)])


def katydid(rng, near=True):
    """Common true katydid: rough bursts, two or three (at times four) in a phrase, about one phrase a second. Southern voices are quick."""
    k = rng.choice([2, 3, 3, 4], p=[.42, .3, .2, .08]); gap = rng.uniform(.125, .15); f = rng.uniform(.95, 1.06); teeth = rng.uniform(300, 380); y = np.zeros(N(gap * (k - 1) + .13)); reson = [(3350 * f, .9, 0), (4850 * f, 1, 1), (7300 * f, .55, 2), (9800 * f, .25, 3)]
    for i in range(k): p = pulse(rng, reson, teeth * rng.uniform(.97, 1.03), rng.uniform(.062, .085), 11) * (.8 if i == 0 else 1); a = N(i * gap); y[a:a + len(p)] += p[: len(y) - a]
    return y / active_rms(y)


def chorus(rng, s=14.0):
    """The night canopy: a few dozen katydids answering each other in two loose groups, trilling tree crickets beneath."""
    n = N(s); y = np.zeros(n); beats = 15
    for v in range(22):
        far = 0 if v < 2 else (v - 1) / 21; g = db([0, -3][v]) if v < 2 else db(-7 - 17 * far); group = v % 2; drift = 0 if v < 2 else rng.uniform(-.02, .05 + .1 * far); one = [katydid(rng) for _ in range(5)]
        for b in range(beats):
            if rng.random() < (.12 if v < 8 else .2): continue
            x = one[rng.integers(5)]; wrap_add(y, ((b + .5 * group) / beats * s + drift + rng.normal(0, .02)) * SR, (x if far < .4 else band(np.pad(x, 200), None, 9500 - 5200 * far, 1)) * g * db(rng.normal(0, 1.2)))
    far = circular(y, curve([(1000, -12), (3000, 0), (6000, -3), (10000, -12)])); H = np.zeros(n); h = noise(N(.7), rng) * np.exp(-7 * np.arange(N(.7)) / N(.7)); H[:len(h)] = h / np.sqrt(np.sum(h * h)); far = np.fft.irfft(np.fft.rfft(far) * np.fft.rfft(H), n)  # the wood answers
    trill = np.zeros(n)
    for f, rate, g in ((2890, 46, 1), (3310, 52, .8), (2560, 40, .55), (3050, 49, .5), (6480, 61, .22)):  # tree crickets: pure tones, chopped by the wings
        r = round(rate * s) / s; q = round(f * s) / s; t = np.arange(n) / SR; wob = slow(n, rng, .9, .4); trill += g * np.sin(2 * np.pi * q * t + 5 * wob) * (.5 - .5 * np.cos(2 * np.pi * r * t + 1.5 * wob)) ** 1.4 * np.exp(.35 * slow(n, rng, .35, .3))
    snow = np.zeros(n); per = round(2.35 * s)  # snowy tree crickets in step: eight quick pulses to a chirp
    for c in range(per):
        for v, g in ((0, 1), (1, .6), (2, .4)):
            for i in range(8): m = N(.0135); wrap_add(snow, ((c + .03 * v + rng.normal(0, .004)) / per * s + i * .0186) * SR, np.sin(2 * np.pi * (2930 + 35 * v) * np.arange(m) / SR) * np.sin(np.pi * np.arange(m) / m) ** 1.2 * g * (.55 + .06 * i))
    return loop(flat(y, 0) + flat(far, -10) + flat(trill, -15) + flat(snow, -15), 15)


def cicadas(rng, s=17.0):
    """Afternoon cicadas in the oaks: scissor-grinders swelling and sinking, others droning far off."""
    n = N(s); t = np.arange(n) / SR; y = np.zeros(n)
    def buzz(click, hz, q): # tymbal clicks through the abdomen's resonance
        r = round(click * s) / s; k = int(r * s); x = np.zeros(n)
        for sub, amp in ((0, 1), (.21, .8), (.44, .9), (.7, .55)):  # each buckling is several ribs giving way one after another, left and right side in turn
            for i, a in zip(((np.arange(k) + sub + rng.normal(0, .05, k)) / r * SR).astype(int) % n, amp * (1 + rng.normal(0, .25, k)) * rng.choice([-1, 1], k, p=[.3, .7])): x[i] += a
        F = np.fft.rfftfreq(n, 1 / SR); H = sum(g / (1 + (2 * q * (F - f) / f) ** 2) ** .8 for f, g in hz); return np.fft.irfft(np.fft.rfft(x) * H, n)
    for start, dur, g, f in ((.5, 13.5, 1.0, 1.0), (7.5, 12.5, .5, .93), (13.0, 11.0, .32, 1.06)):
        x = buzz(196 * f, [(5200 * f, 1), (6900 * f, .75), (4100 * f, .4), (9200 * f, .2)], 5); d = buzz(196 * f * 1.03, [(4300 * f, 1), (5600 * f, .6)], 5); x /= rms(x); d /= rms(d); rate = 1.18 * f; u = (t - start) % s; ph = 2 * np.pi * (rate * u + .06 * np.sin(u)); hi = .5 - .5 * np.cos(ph); env = np.where(u < dur, np.minimum(1, u / 3.2) ** 1.5 * np.minimum(1, (dur - u).clip(0) / 2.6) ** 1.3, 0)
        y += g * env * (x * hi ** 1.3 + d * .42 * (1 - hi) ** .8)
    F = noise(n, rng); drone = circular(F, curve([(2500, -60), (4200, -14), (5600, 0), (7600, -4), (10000, -26)])) * (1 + .25 * np.sin(2 * np.pi * round(110 * s) / s * t)) * np.exp(.25 * slow(n, rng, .4, .4)); y = flat(y, 0) + flat(drone, -9); clean = curve([(1500, -30), (2600, -12), (3500, 0), (8000, -2), (12000, -10)]); return flat(circular(loop(circular(y, clean), 15), curve([(1800, -50), (3000, 0), (20000, 0)])), -26)


# ---- thunder -------------------------------------------------------------------------------------------------------
def strike(rng, dist, sec, tort=.55, bright=1.0):
    """Thunder from first principles: a crooked channel 5 km long, every piece of it sending out a short N-shaped pressure wave that arrives after its own travel time."""
    n = N(sec); y = np.zeros(n + 9000); p = np.array([dist, 0.0, 0.0]); d = np.array([0, 0, 1.0]); t0 = None; step = 6.0; src = []
    for i in range(int(5200 / step)):
        d = d + rng.normal(0, tort, 3) * .5 + np.array([0, 0, .16]); d /= np.linalg.norm(d)
        if i > 260: d = d * np.array([1, 1, .35]) + np.array([rng.normal(0, .05), .12, 0]); d /= np.linalg.norm(d)   # once in the cloud the channel runs level
        p = p + d * step; p[2] = max(p[2], 2); r = np.linalg.norm(p); src.append((r, abs(np.dot(d, p / r))))
    t0 = min(r for r, _ in src)
    for r, c in src:
        w = max(4, int(SR * rng.uniform(.0022, .006) * (1 + r / 2600))); a = np.linspace(1, -1, w) * np.hanning(w) ** .35; i = int((r - t0) / 343 * SR)
        if i + w < len(y): y[i:i + w] += a * (1.0 / r) * (1 - .8 * c) * rng.lognormal(0, .55)
    far = min(1, dist / 3000); y = circular(np.pad(y, (0, 4096)), curve([(18, -24), (45, 0), (140, 0), (500, -5 - 10 * far), (2000, (-13 - 26 * far) * (2 - bright)), (8000, (-24 - 40 * far) * (2 - bright))]))[:n]
    t = np.arange(n) / SR; near = np.exp(-dist / 900); c = np.zeros(n)  # crackle of the nearest branches, before the air has rounded it off
    for _ in range(int(1100 * near)): m = int(SR * rng.uniform(.0004, .0016)) + 4; i = int(min(n - m - 1, rng.exponential(.22 + dist / 4000) * SR)); c[i:i + m] += np.linspace(1, -1, m) * np.hanning(m) ** .4 * rng.lognormal(0, .7)
    y = y / rms(y) * (1 + 2.6 * near * np.exp(-t / .45)) * db(-1.6 * t)
    if near > .15: c = circular(np.pad(c, (0, 4096)), curve([(200, -20), (700, 0), (2500, -3), (6000, -16)]))[:n]; y += c / np.abs(c).max() * np.abs(y).max() * (.2 + .5 * near)
    y = tail(y, 2.4, .8, rng, 45, 1100, 5)[:n]; return fade(y, .002, sec * .35)


def thunder(rng):
    """Two real rolls from the park service recording and three nearer strokes, for which the public domain has no clean recording."""
    roll = band(load('nps_nri-Thunder', 2.0, 36.0), 26, 4000); out = []
    for name, a, b in (('roll-1', 0.0, 11.0), ('roll-2', 11.6, 21.0)): out.append((name, level(fade(roll[N(a):N(b)], .35, 3.2), -19, -3), {'km': 4.5}))
    for name, dist, sec, b in (('near-1', 650, 7.5, 1.3), ('near-2', 950, 8.0, 1.2), ('mid-1', 1700, 9.0, 1.05)):
        x = strike(rng, dist, sec, .6, b); r = roll[N(4 + rng.uniform(0, 14)):][:N(sec)] * np.minimum(1, np.arange(N(sec)) / N(1.6)); x = x / active_rms(x) + r / active_rms(r) * db(-7); out.append((name, level(fade(x, .002, 2.5), -17 if 'near' in name else -18, -2), {'km': dist / 1000}))
    return out


LOOPS = {'rain-leaves': rain_leaves, 'rain-hard': rain_hard, 'leaves': leaves, 'air': air, 'crickets': crickets, 'chorus': chorus, 'cicadas': cicadas}

if __name__ == '__main__':
    import time
    from scipy.io import wavfile
    want = sys.argv[1:]
    for k, f in LOOPS.items():
        if want and k not in want: continue
        t = time.time(); x = f(np.random.default_rng(11)); wavfile.write(f'.cache/audio-work/out/loop_{k}.wav', SR, x.astype(np.float32)); e = [todb(rms(q)) for q in np.array_split(x, 16)]; print(f'{k:12s} {len(x) / SR:5.1f} s  rms {todb(rms(x)):6.1f}  peak {todb(np.abs(x).max()):6.1f}  short-term {min(e):.1f}…{max(e):.1f}  join {abs(x[0] - x[-1]):.4f} vs typical {np.abs(np.diff(x)).mean():.4f}   {time.time() - t:.1f} s')
    if not want or 'thunder' in want:
        for k, x, _ in thunder(np.random.default_rng(12)): wavfile.write(f'.cache/audio-work/out/thunder_{k}.wav', SR, x.astype(np.float32)); print(f'{k:12s} {len(x) / SR:5.1f} s  rms {todb(active_rms(x)):6.1f}  peak {todb(np.abs(x).max()):6.1f}')
