"""Portraits for the avatar picker: public/assets/characters/portraits/<id>.webp, 3:4, cut out (alpha).

  python -I -X utf8 portraits.py [ids …]

Renders dev/characters.html?mode=booth twice per person, on white and on black, and takes the difference as the outline.
"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2, numpy as np
from common import OUT, ROOT, WORK

RUN = os.path.abspath(os.environ.get('CH_RUN') or ROOT)   # the copy of the game that shows them
W, H, SCALE = 270, 360, 3   # 300 px high on the page, with a reserve for sharp screens


def main():
    people = json.load(open(os.path.join(OUT, 'people.json'), encoding='utf8'))['people']; ids = sys.argv[1:] or [p['id'] for p in people if p['player']]; bag = {p['id']: 'backpack' in p['bags'] and p['role'] == 'student' and sum(map(ord, p['id'])) % 5 < 3 for p in people}
    tmp = os.path.join(WORK, 'tmp', f'portraits_{os.getpid()}'); out = os.path.join(OUT, 'portraits'); os.makedirs(tmp, exist_ok=True); os.makedirs(out, exist_ok=True); rel = os.path.relpath(tmp, RUN).replace('\\', '/')
    empty = [{'eval': f"return await window.__booth('',{c},false)", 'wait': 700, 'out': f'{rel}/empty{k}.png'} for k, c in ((1, '0xffffff'), (0, '0x000000'))]
    steps = empty + [{'eval': f"return await window.__booth('{i}',{c},{str(bag[i]).lower()},20,{40 if k else 0})", 'wait': 900, 'out': f'{rel}/{i}{k}.png'} for i in ids for k, c in ((1, '0xffffff'), (0, '0x000000'))]
    f = os.path.join(tmp, 'steps.json'); json.dump(steps, open(f, 'w')); r = subprocess.run(['node', 'tools/shot.mjs', '--page', 'dev/characters.html', '--query', 'mode=booth&quality=ultra&hour=14&exposure=0.9', '--steps', f, '--out', f'{rel}/start.png', '--size', f'{W * SCALE}x{H * SCALE}', '--timeout', '90'], cwd=RUN, capture_output=True, text=True, encoding='utf8')
    if 'error' in r.stdout and '"ready":true' not in r.stdout: print(r.stdout[-2000:])
    read = lambda n: cv2.imread(os.path.join(tmp, n)).astype(np.float32); e1, e0 = read('empty1.png'), read('empty0.png'); total = 0
    for i in ids:
        a, b = read(f'{i}1.png'), read(f'{i}0.png'); al = np.clip(1 - ((a - b) / np.maximum(e1 - e0, 1)).mean(2), 0, 1); al = np.clip((al - 0.03) / 0.94, 0, 1); c = np.where(al[..., None] > 0.02, (b - e0 * (1 - al[..., None])) / np.maximum(al[..., None], 0.02), 0)
        pre = cv2.resize(np.dstack([c * al[..., None], al * 255]), (W, H), interpolation=cv2.INTER_AREA); k = np.maximum(pre[..., 3:] / 255, 1e-3); im = np.dstack([np.clip(pre[..., :3] / k, 0, 255) * (k > 0.004), pre[..., 3]])
        ok, buf = cv2.imencode('.webp', np.clip(im + 0.5, 0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 84]); open(os.path.join(out, f'{i}.webp'), 'wb').write(buf.tobytes()); total += len(buf)
    print(len(ids), 'portraits', total // 1024, 'KB')


main()
