"""Contact sheet: sheet_look.py out.png columns seconds fmax files..."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # runs in isolated mode (-I), which hides this folder
import numpy as np
from PIL import Image, ImageDraw
from scipy.signal import stft
from look import read
out, C, sec, fmax, files = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5:]; W, H = 1560 // C - 6, 118
im = Image.new('L', (C * (W + 6), (len(files) + C - 1) // C * (H + 40)), 40); d = ImageDraw.Draw(im)
for k, f in enumerate(files):
    sr, x = read(f); pk = np.abs(x).max() + 1e-9; y = np.pad(x, (0, max(0, int(sec * sr) - len(x))))[:int(sec * sr)]
    F, t, S = stft(y, sr, nperseg=1024, noverlap=1024 - max(64, int(sec * sr / W)), boundary=None, padded=False); m = 20 * np.log10(np.abs(S) / pk + 1e-7)[F <= fmax][::-1]
    c = Image.fromarray(np.uint8(np.clip((m + 95) / 70, 0, 1) * 255)).resize((W, H), Image.BILINEAR); X, Y = k % C * (W + 6), k // C * (H + 40); im.paste(c, (X, Y + 14)); d.text((X + 2, Y + 1), f.split('/')[-1].split('\\')[-1][:-4], fill=255); e = np.abs(y)[: len(y) // W * W].reshape(W, -1).max(1) / pk
    for i, v in enumerate(e): d.line([(X + i, Y + H + 34), (X + i, Y + H + 34 - int(18 * v))], fill=220)
    d.text((X + W - 92, Y + 1), f'{len(x) / sr:.2f}s {20 * np.log10(pk):.0f}dB', fill=255)
im.save(out); print(im.size)
