"""The list of models in docs/credits/characters.md, from cast.json and clothes.json.

  python -I -X utf8 credits.py
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import HERE, ROOT, people


def main():
    cast = people(); path = os.path.join(ROOT, 'docs', 'credits', 'characters.md'); text = open(path, encoding='utf8').read(); made = {c['name']: c for c in json.load(open(os.path.join(HERE, 'clothes.json'), encoding='utf8'))['clothes']}
    of = lambda body: [made[body][k]['body'] for k in ('top', 'legs', 'feet') if k in made[body]] if body in made else [body]   # the models a set of clothes is sewn from
    first = [p for p in cast if not p.get('of')]; key = lambda p: ('fmp'.index(p['id'][0]), p['id']); used = {b for p in cast for b in of(p['body'])} | {p['head'] for p in cast if p.get('head')}; worn = {}
    for p in cast:
        if p.get('of'): worn.setdefault(p['body'], []).append(p['id'])
    rows = [f"| {p['id']} | {p['label']['en']} | {p['body']} | {p['head'] if p.get('head') and p['head'] != p['body'] else 'the same'} |" for p in sorted(first, key=key)]; label = {p['body']: p['label']['en'] for p in cast}
    more = [f"| {c} | {label[c]} | {', '.join(dict.fromkeys(of(c)))} | {', '.join(sorted(worn[c], key=lambda i: key(dict(id=i))))} |" for c in made if c in worn]
    part = f"## The {len(first)} people and the models they are made of\n\nThe names are those of the Microsoft Rocketbox Avatar Library (MIT); {len(used)} of its models are used, those below and those of the next table together. \"Body\" also stands for the clothes, \"head\" for face and hair.\n\n| Person | Clothes as shown | Body | Head |\n|---|---|---|---|\n" + '\n'.join(rows) \
        + f"\n\n## What they wear in other weather and for sport\n\n{len(cast) - len(first)} more sets of clothes for the same people (`f12w` is `f12` in winter; w: cold, r: rain, y: sport on a warm day, t: sport on a cool one, s: soccer kit). Each garment is made from the models named here, by `tools/characters/tailor.py`: prints, stripes, emblems and lettering taken out, another cloth painted and embossed, down quilted, sleeves, tights and gloves drawn on. The knitted caps are our own (`knitwear.py`). No maker, club or team is shown.\n\n| Garment | What it is | Made from | Worn by |\n|---|---|---|---|\n" + '\n'.join(more) + '\n\n'
    old = re.search(r'## The \d+ people and the models.*?(?=\n## (?!What they wear))', text, re.S); text = text[:old.start()] + part.rstrip('\n') + '\n' + text[old.end():] if old else text.replace('## Published knowledge behind our own code', part + '## Published knowledge behind our own code')
    text = re.sub(r'\| \d+ people(?: in \d+ sets of clothes)?: bodies', f'| {len(first)} people in {len(cast)} sets of clothes: bodies', text); open(path, 'w', encoding='utf8', newline='\n').write(text); print(len(first), 'people in', len(cast), 'sets of clothes,', len(used), 'models')


main()
