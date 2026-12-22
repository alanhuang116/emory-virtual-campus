"""Small tools shared by the sound builders. Everything is mono float at 44.1 kHz until it is written."""
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, istft, sosfiltfilt, stft

SR = 44100
WAV = '.cache/audio-work/wav/'


def load(name, a=0.0, b=None):
    sr, x = wavfile.read(f'{WAV}{name}.wav'); assert sr == SR
    x = x.astype(np.float64); return x[int(a * SR):int(b * SR) if b else None]


def db(v): return 10 ** (v / 20)
def rms(x): return float(np.sqrt(np.mean(np.square(x)) + 1e-20))
def todb(v): return 20 * np.log10(v + 1e-12)


def band(x, lo=None, hi=None, order=4):
    if lo: x = sosfiltfilt(butter(order, lo, 'hp', fs=SR, output='sos'), x)
    if hi and hi < SR / 2 - 100: x = sosfiltfilt(butter(order, hi, 'lp', fs=SR, output='sos'), x)
    return x


def active_rms(x, win=0.02, under=18):
    """Level of the parts that sound, not of the pauses."""
    n = int(win * SR); f = np.pad(x, (0, -len(x) % n)).reshape(-1, n); p = np.mean(f * f, 1); return float(np.sqrt(p[p > p.max() * db(-under) ** 2].mean() + 1e-20))


def fade(x, a=0.004, b=0.03):
    x = x.copy(); na, nb = max(1, int(a * SR)), max(1, int(b * SR)); x[:na] *= .5 - .5 * np.cos(np.pi * np.arange(na) / na); x[-nb:] *= .5 + .5 * np.cos(np.pi * np.arange(1, nb + 1) / nb); return x


def level(x, target, ceiling=-2.0, by=active_rms):
    """Bring to a level in dB, rounding off peaks that would pass the ceiling."""
    x = x * db(target) / by(x); c = db(ceiling); k = c * .7; a = np.abs(x); over = a > k; y = x.copy(); y[over] = np.sign(x[over]) * (k + (c - k) * np.tanh((a[over] - k) / (c - k))); return y


def gate(x, noise, strength=1.6, floor=-26, n=1024):
    """Spectral gating against a noise sample from the same recording."""
    hop = n // 4; pad = np.pad(x, (n, n)); f, t, S = stft(pad, SR, nperseg=n, noverlap=n - hop); _, _, N = stft(noise, SR, nperseg=n, noverlap=n - hop)
    mag = np.sqrt(np.mean(np.abs(N) ** 2, 1, keepdims=True)) * strength; r = np.abs(S) / (mag + 1e-12); g = np.clip((r ** 2 - 1) / (r ** 2 + .6), 0, 1)
    k = np.array([.25, .5, .25]); g = np.apply_along_axis(lambda v: np.convolve(v, k, 'same'), 0, g); up = np.array([.12, .2, .36, .2, .12]); g = np.apply_along_axis(lambda v: np.convolve(v, up, 'same'), 1, g)
    g = db(floor) + (1 - db(floor)) * g; _, y = istft(S * g, SR, nperseg=n, noverlap=n - hop); return y[n:n + len(x)]


# ---- exactly periodic things: everything wraps round, so a loop has no join ----
def wrap_add(buf, at, grain):
    i = (int(at) + np.arange(len(grain))) % len(buf); np.add.at(buf, i, grain)


def circular(x, shape):
    """Filter a periodic signal with any frequency response, still periodic. shape(f) -> gain."""
    X = np.fft.rfft(x); return np.fft.irfft(X * shape(np.fft.rfftfreq(len(x), 1 / SR)), len(x))


def noise(n, rng): return rng.standard_normal(n)


def curve(points):
    """Gain curve through (Hz, dB) points, straight lines over log frequency."""
    f0, g0 = zip(*points); lf = np.log(f0)
    return lambda f: db(np.interp(np.log(np.maximum(f, 1)), lf, g0))


def slow(n, rng, fastest, power=1.0):
    """Periodic random curve with mean 0 and deviation 1 whose changes are no faster than `fastest` Hz."""
    k = max(2, int(fastest * n / SR)); X = np.zeros(n // 2 + 1, complex); i = np.arange(1, k + 1); X[i] = (rng.standard_normal(k) + 1j * rng.standard_normal(k)) / i ** power; y = np.fft.irfft(X, n); return y / y.std()


def texture(src, n, rng, grain=(.16, .42), density=5.0, spread=.0):
    """A long periodic texture from a short stationary recording: many overlapping windowed pieces from random places."""
    out = np.zeros(n); mean = sum(grain) / 2; count = int(n / SR / mean * density)
    for j in range(count):
        g = int(rng.uniform(*grain) * SR); a = rng.integers(0, len(src) - g); w = np.sin(np.pi * (np.arange(g) + .5) / g) ** 2; wrap_add(out, (j + rng.random()) / count * n, src[a:a + g] * w * db(rng.normal(0, spread)))
    return out / np.sqrt(density * .375)


def tail(x, seconds, wet, rng, lo=300, hi=5000, decay=6.0):
    """Leaves and walls answer: a short diffuse tail."""
    n = int(seconds * SR); h = noise(n, rng) * np.exp(-decay * np.arange(n) / n); h = band(np.pad(h, (400, 400)), lo, hi, 2)[400:-400]; h *= wet / np.sqrt(np.sum(h * h)); m = len(x) + n; L = 1 << int(np.ceil(np.log2(m))); y = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(h, L), L)[:m]; y[:len(x)] += x; return y
