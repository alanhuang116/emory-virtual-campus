"""Contact sheet of baked tiles for looking at: colour with occlusion on a sky-grey ground, and a lit preview.   python tile_sheet.py out.jpg name_v ..."""
import os, sys, numpy as np, cv2
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); D = os.path.join(ROOT, '.cache/vegetation/tiles')
srgb = lambda x: np.where(x <= 0.0031308, x * 12.92, 1.055 * np.clip(x, 0, None) ** (1 / 2.4) - 0.055)
names = sys.argv[2:]; C = 480; cols = min(4, len(names)); rows = -(-len(names) // cols); sheet = np.zeros((rows * (C + 18), cols * C, 3), np.uint8)
L = np.array([0.35, 0.55, 0.76]); L /= np.linalg.norm(L)
for i, n in enumerate(names):
    z = np.load(os.path.join(D, n + '.npz')); a = z['a'].astype(np.float32); alb = z['alb'].astype(np.float32); nn = z['n'].astype(np.float32); occ = z['occ'].astype(np.float32); nn /= np.linalg.norm(nn, axis=-1, keepdims=True) + 1e-4
    nl = np.clip(nn @ L, 0, 1); rad = alb * (nl[..., None] * 1.55 * np.clip(occ * 1.3 - 0.2, 0, 1)[..., None] + occ[..., None] * 0.45 + 0.35 * alb * 4) * 2.6; bg = np.array([0.52, 0.62, 0.78]); a1 = (a > 0.4) * np.clip(a * 1.5, 0, 1)
    im = srgb(rad * a1[..., None] + bg * (1 - a1[..., None])); im = cv2.resize((np.clip(im, 0, 1) * 255).astype(np.uint8)[..., ::-1], (C, C), interpolation=cv2.INTER_AREA); y, x = i // cols * (C + 18), i % cols * C; sheet[y + 18:y + 18 + C, x:x + C] = im
    cv2.putText(sheet, f"{n}  {float(z['size']):.2f} m  cover {float((a > .5).mean()):.2f}", (x + 4, y + 13), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
cv2.imwrite(os.path.join(ROOT, sys.argv[1]), sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])
