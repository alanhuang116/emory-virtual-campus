"""Download the Microsoft Rocketbox files we use (MIT licence) into .cache/raw/rocketbox, in parallel, skipping what is there.

  python fetch.py previews            every candidate's preview image
  python fetch.py avatars             FBX + textures of everybody in cast.json, and of those whose clothes tailor.py uses (clothes.json)
  python fetch.py anims               every clip named in clips.json
  python fetch.py path <repo path>…   single files
"""
import json, os, re, sys, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.join(ROOT, '.cache', 'raw', 'rocketbox')
BASE = 'https://raw.githubusercontent.com/microsoft/Microsoft-Rocketbox/master/'
TREE = {e['path']: e['size'] for e in json.load(open(os.path.join(ROOT, '.cache/raw/dem_probe/rocketbox_tree.json'), encoding='utf8'))['tree'] if e['type'] == 'blob'}


def get(path):
    dst = os.path.join(OUT, path.replace('Assets/', '', 1)); size = TREE.get(path)
    if os.path.exists(dst) and (size is None or os.path.getsize(dst) == size): return 0
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    for attempt in range(4):
        try:
            req = urllib.request.Request(BASE + urllib.parse.quote(path), headers={'User-Agent': 'campus-research-script/1.0'})
            data = urllib.request.urlopen(req, timeout=60).read()
            if size is not None and len(data) != size: raise IOError(f'{len(data)} != {size}')
            tmp = dst + '.part'; open(tmp, 'wb').write(data); os.replace(tmp, dst); return len(data)
        except Exception as e: err = e
    print('FAILED', path, err); return 0


def avatar_dir(name): return 'Assets/Avatars/' + ('Adults/' if '_Adult_' in name or '_Party_' in name else 'Professions/') + name + '/'


def main():
    mode, rest = sys.argv[1], sys.argv[2:]
    here = os.path.dirname(os.path.abspath(__file__))
    if mode == 'previews':
        want = [p for p in TREE if re.match(r'Assets/Avatars/(Adults|Professions)/[^/]+/[^/]+\.png$', p)]
    elif mode == 'avatars':
        read = lambda f: json.load(open(os.path.join(here, f), encoding='utf8'))
        names = rest or sorted({n for c in read('cast.json')['people'] for n in (c['body'], c.get('head')) if n} | {c[k]['body'] for c in read('clothes.json')['clothes'] for k in ('top', 'legs', 'feet') if k in c})
        want = [p for n in names for p in TREE if p.startswith(avatar_dir(n)) and p.endswith(('.fbx', '.tga', '.png'))]
    elif mode == 'anims':
        names = rest or sorted({c['src'] for c in json.load(open(os.path.join(here, 'clips.json'), encoding='utf8'))['clips'] if not c['src'].startswith('m2m:')})
        want = [p for n in names for p in TREE if p.startswith('Assets/Animations/') and os.path.basename(p) == n + '.max.fbx']
        missing = [n for n in names if not any(os.path.basename(p) == n + '.max.fbx' for p in want)]
        if missing: print('not in repo:', missing)
    else: want = rest
    with ThreadPoolExecutor(12) as ex: got = list(ex.map(get, want))
    print(f'{len(want)} files, {sum(1 for g in got if g)} fetched, {sum(got) / 1e6:.1f} MB')


main()
