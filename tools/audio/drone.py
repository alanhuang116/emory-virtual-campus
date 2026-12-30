"""The drone: a real one. Steady parts of field recordings of a small quadcopter close by, brought to one level and one pitch and laid behind each other, so that the loop hovers
   evenly; the flight itself (src/audio/rotor.ts) gives it speed, load and distance.
   Recordings: Joseph SARDIN, https://bigsoundbank.com, "Drone #3" (3547) and "Drone #4" (3548), CC0 1.0; kept in .cache/audio-src/bigsoundbank, decoded by tools/audio/decode.mjs."""
import numpy as np
from scipy import signal as ss
from scipy.io import wavfile
from dsp import SR

SOURCE = '.cache/audio-work/wav/bigsoundbank_{}.wav'
# recording, from, to (seconds), hertz of its blades there
PARTS = [('3548', 5.0, 8.6, 241.0), ('3547', 7.6, 11.2, 238.0)]
PITCH, OVER, EVEN, SEAM, LEVEL = 238.0, .25, .35, .4, .04


def part(n, a, b):
    """Without the rumble of the wind on the microphone, and without slow swells: those come from the flight."""
    _, x = wavfile.read(SOURCE.format(n)); x = ss.sosfiltfilt(ss.butter(2, 90, 'high', fs=SR, output='sos'), x.astype(float)); x = ss.sosfiltfilt(ss.butter(3, 14000, 'low', fs=SR, output='sos'), x)
    x = x[int(a * SR):int(b * SR)]; w = np.hanning(2 * int(EVEN * SR) + 1); w /= w.sum(); return x / np.sqrt(ss.fftconvolve(np.pad(x * x, int(EVEN * SR), 'reflect'), w, 'valid'))


def rotor(r):
    y, m = None, int(OVER * SR); w = np.sin(np.linspace(0, np.pi / 2, m))
    for n, a, b, f in PARTS:
        x = part(n, a, b); q = np.arange(int(len(x) * f / PITCH) - 2) * PITCH / f; x = np.interp(q, np.arange(len(x)), x)
        if y is None: y = x
        else: y[-m:] = y[-m:] * w[::-1] + x[:m] * w; y = np.concatenate([y, x[m:]])
    m = int(SEAM * SR); w = np.sin(np.linspace(0, np.pi / 2, m)); y[:m] = y[:m] * w + y[-m:] * w[::-1]; y = y[:-m]  # its end flows into its beginning
    return y * LEVEL / np.sqrt(np.mean(y * y))


LOOPS = {'rotor': rotor}
