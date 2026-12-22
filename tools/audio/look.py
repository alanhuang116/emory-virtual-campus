"""Spectrogram strips for judging recordings by eye.
   look.py out.png seconds_per_strip fmax file.wav[:start[:end]] ...     (one strip after another, seconds marked)"""
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.io import wavfile
from scipy.signal import stft

def read(p):
    sr, x = wavfile.read(p); x = x.astype(np.float32)
    if x.dtype.kind == 'i': x /= 32768
    return sr, x if x.ndim == 1 else x.mean(1)

def strip(p, sec, fmax, W=1560, H=150, off=0.0):
    parts = p.rsplit('.wav', 1); sr, x = read(parts[0] + '.wav'); a, b = 0.0, None
    if len(parts) > 1 and parts[1].startswith(':'):
        q = parts[1][1:].split(':'); a = float(q[0]); b = float(q[1]) if len(q) > 1 else None
    y = x[int(a * sr):int(b * sr) if b else None]; out = []
    n = int(np.ceil(len(y) / sr / sec)); n = max(1, min(n, 8)); peak = np.abs(y).max() + 1e-9
    for k in range(n):
        seg = y[int(k * sec * sr):int((k + 1) * sec * sr)]; seg = np.pad(seg, (0, max(0, int(sec * sr) - len(seg))))
        N = 1024; f, t, S = stft(seg, sr, nperseg=N, noverlap=N - max(1, int(sec * sr / W)), boundary=None, padded=False)
        m = 20 * np.log10(np.abs(S) + 1e-7) - 20 * np.log10(peak); m = m[f <= fmax][::-1]
        im = Image.fromarray(np.uint8(np.clip((m + 95) / 70, 0, 1) * 255)).resize((W, H), Image.BILINEAR)
        env = np.sqrt(np.convolve(seg ** 2, np.ones(441) / 441, 'same'))[:: max(1, len(seg) // W)][:W]
        c = Image.new('L', (W, H + 34), 0); c.paste(im, (0, 14)); d = ImageDraw.Draw(c)
        for i, v in enumerate(env): d.line([(i, H + 33), (i, H + 33 - int(18 * min(1, v / peak * 1.6)))], fill=200)
        for s in range(int(sec) + 1): d.line([(s * W / sec, 0), (s * W / sec, 6)], fill=255); d.text((s * W / sec + 3, 1), f'{a + k * sec + s:.0f}', fill=255)
        d.text((W - 420, 1), f'{p.split("/")[-1].split(chr(92))[-1][:52]}  pk {20 * np.log10(peak):.0f} dB', fill=255); out.append(c)
    return out

if __name__ == '__main__':
    out, sec, fmax = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); L = [s for p in sys.argv[4:] for s in strip(p, sec, fmax)]
    W = max(i.width for i in L); im = Image.new('L', (W, sum(i.height + 2 for i in L)), 60); y = 0
    for i in L: im.paste(i, (0, y)); y += i.height + 2
    im.save(out); print(im.size)
