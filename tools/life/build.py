"""Builds every animal: python tools/life/build.py [--fast]  (then node tools/life/build.mjs encodes the atlas and copies the result to public/assets/life)."""
import os, sys, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); OUT = os.path.join(HERE, '../../.cache/life/build')
from pack import Pack, Atlas
def step(*names):
    for n in names: subprocess.run([sys.executable, '-X', 'utf8', os.path.join(HERE, n)], check=True)
STEPS = dict(m=('squirrel_mesh.py', 'squirrel_uv.py', 'squirrel_paint.py'), p=('squirrel_paint.py',), c=('squirrel_cards.py',))
for a in ('m', 'p', 'c') if len(sys.argv) < 2 else [x for x in sys.argv[1:] if x in 'mpc']:
    if not (a == 'p' and len(sys.argv) < 2): step(*STEPS[a])
import squirrel_build as S, bird_build as Q, insect_paint as I
at = Atlas(2048, 1024); pk = Pack((2048, 1024)); lods, y = S.build(at); print('cards end at', y); pk.model('squirrel', lods, **S.META()); Q.build(at, pk); I.build(at, pk)
pk.meta['tiles'] = {k: v for k, v in at.tiles.items() if k in ('body',)}; pk.write(OUT); at.save(OUT)
