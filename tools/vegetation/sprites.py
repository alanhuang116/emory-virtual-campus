"""Cut the CC0 leaf scans (ambientCG) into single, upright leaf sprites.

Each sprite is a square RGBA PNG (16 px margin): petiole at the bottom centre, tip at the top, colour bled outward so that
filtering never picks up the scan background.  A matching normal map is written beside it.  Output: .cache/vegetation/sprites/<set>_<n>.png
    .cache/tools/venv/Scripts/python.exe -I -X utf8 tools/vegetation/sprites.py
"""
import os, sys, json
import numpy as np, cv2
from scipy import ndimage as ndi

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SRC = os.path.join(ROOT, '.cache/vegetation/src'); OUT = os.path.join(ROOT, '.cache/vegetation/sprites'); os.makedirs(OUT, exist_ok=True)
SIZE = 512

# set -> direction of the leaf tip in the scan ('up', 'right', 'left', 'down'), or 'auto' = petiole end is the thin one
SETS = {
    'LeafSet001': 'up', 'LeafSet003': 'up', 'LeafSet005': 'up', 'LeafSet007': 'right', 'LeafSet009': 'up', 'LeafSet010': 'up',
    'LeafSet012': 'left', 'LeafSet013': 'up', 'LeafSet014': 'up', 'LeafSet016': 'up', 'LeafSet017': 'up', 'LeafSet018': 'up',
    'LeafSet019': 'left', 'LeafSet022': 'up', 'LeafSet024': 'up', 'LeafSet025': 'up', 'LeafSet027': 'up', 'LeafSet028': 'right',
    'LeafSet029': 'right', 'LeafSet030': 'left', 'LeafSet002': 'up', 'FlowerSet001': 'up',
}
ROT = {'up': 0, 'right': 1, 'left': -1, 'down': 2}  # quarter turns counter-clockwise that bring the tip up


def load(name, what):
    for ext in ('png', 'jpg'):
        p = os.path.join(SRC, name, f'{name}_2K-{ext.upper()}_{what}.{ext}')
        if os.path.exists(p):
            return cv2.imread(p, cv2.IMREAD_UNCHANGED)
    return None


def bleed(rgb, a):
    """Fill transparent texels with the colour of the nearest solid one."""
    solid = a > 0.9
    if not solid.any():
        return rgb
    idx = ndi.distance_transform_edt(~solid, return_distances=False, return_indices=True)
    return rgb[idx[0], idx[1]]


def main():
    index = {}
    for name, tip in SETS.items():
        col, op, nrm = load(name, 'Color'), load(name, 'Opacity'), load(name, 'NormalGL')
        if col is None or op is None:
            print('missing', name); continue
        col = (col[..., :3] / (65535.0 if col.dtype == np.uint16 else 255.0)).astype(np.float32)
        op = (op if op.ndim == 2 else op[..., 0]).astype(np.float32); op /= 65535.0 if op.max() > 255 else 255.0
        nrm = (nrm[..., :3] / (65535.0 if nrm.dtype == np.uint16 else 255.0)).astype(np.float32)
        k = ROT[tip]
        # rotating the picture also rotates the tangent-space normal
        n = nrm[..., ::-1] * 2 - 1
        col, op, n = np.rot90(col, k), np.rot90(op, k), np.rot90(n, k)
        c, s = {0: (1, 0), 1: (0, 1), -1: (0, -1), 2: (-1, 0)}[k]
        n = np.stack([c * n[..., 0] - s * n[..., 1], s * n[..., 0] + c * n[..., 1], n[..., 2]], -1)
        mask = ndi.binary_opening(op > 0.5, iterations=2)
        lab, cnt = ndi.label(ndi.binary_dilation(mask, iterations=6))
        boxes = ndi.find_objects(lab); area = ndi.sum(mask, lab, range(1, cnt + 1)); keep = [i for i in range(cnt) if area[i] > 0.15 * np.max(area)]
        keep.sort(key=lambda i: (round(boxes[i][0].start / op.shape[0] * 5), boxes[i][1].start))
        out = []
        for j, i in enumerate(keep):
            b = boxes[i]; m = (lab[b] == i + 1); a = op[b] * m; rgb = col[b]; nn = n[b]
            h, w = a.shape; side = max(h, w); sc = (SIZE - 32) / side
            hh, ww = max(1, round(h * sc)), max(1, round(w * sc)); interp = cv2.INTER_AREA if sc < 1 else cv2.INTER_CUBIC
            a2 = np.clip(cv2.resize(a, (ww, hh), interpolation=interp), 0, 1); rgb = cv2.resize(bleed(rgb, a), (ww, hh), interpolation=interp); nn = cv2.resize(nn, (ww, hh), interpolation=cv2.INTER_AREA)
            A = np.zeros((SIZE, SIZE), np.float32); C = np.zeros((SIZE, SIZE, 3), np.float32); N = np.zeros((SIZE, SIZE, 3), np.float32); N[..., 2] = 1
            x0 = (SIZE - ww) // 2; y0 = SIZE - 16 - hh
            A[y0:y0 + hh, x0:x0 + ww] = a2; C[y0:y0 + hh, x0:x0 + ww] = np.clip(rgb, 0, 1); N[y0:y0 + hh, x0:x0 + ww] = nn
            C = bleed(C, A); N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-3)
            f = f'{name}_{j}'
            cv2.imwrite(os.path.join(OUT, f + '.png'), (np.dstack([C, A]) * 255 + 0.5).astype(np.uint8))
            cv2.imwrite(os.path.join(OUT, f + '_n.png'), ((N[..., ::-1] * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8))
            solid = A > 0.6; lin = np.where(C <= 0.04045, C / 12.92, ((C + 0.055) / 1.055) ** 2.4)
            out.append({'file': f, 'aspect': round(ww / hh, 3), 'mean': [round(float(x), 4) for x in lin[solid].mean(0)[::-1]], 'fill': round(float(a2.mean()), 3)})
        index[name] = out; print(name, len(out), [o['mean'] for o in out][:3])
    json.dump(index, open(os.path.join(OUT, 'index.json'), 'w'), indent=1)
    # contact sheet
    files = [o['file'] for v in index.values() for o in v]; cols = 14; cell = 140
    sheet = np.full(((len(files) + cols - 1) // cols * (cell + 16), cols * cell, 3), 60, np.uint8)
    for i, f in enumerate(files):
        im = cv2.imread(os.path.join(OUT, f + '.png'), cv2.IMREAD_UNCHANGED); im = cv2.resize(im, (cell, cell), interpolation=cv2.INTER_AREA).astype(np.float32); a = im[..., 3:] / 255
        y, x = i // cols * (cell + 16), i % cols * cell; sheet[y:y + cell, x:x + cell] = (im[..., :3] * a + 60 * (1 - a)).astype(np.uint8)
        cv2.putText(sheet, f.replace('LeafSet', 'L'), (x + 2, y + cell + 12), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(os.path.join(ROOT, '.cache/vegetation/sprites_sheet.jpg'), sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])


if __name__ == '__main__':
    main()
