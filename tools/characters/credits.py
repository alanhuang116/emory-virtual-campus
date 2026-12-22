"""The list of models in docs/credits/characters.md, from cast.json.

  python -I -X utf8 credits.py
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import HERE, ROOT


def main():
    cast = json.load(open(os.path.join(HERE, 'cast.json'), encoding='utf8'))['people']; path = os.path.join(ROOT, 'docs', 'credits', 'characters.md'); text = open(path, encoding='utf8').read()
    rows = [f"| {p['id']} | {p['label']['en']} | {p['body']} | {p['head'] if p.get('head') and p['head'] != p['body'] else 'the same'} |" for p in sorted(cast, key=lambda p: ('fmp'.index(p['id'][0]), p['id']))]; used = {p['body'] for p in cast} | {p['head'] for p in cast if p.get('head')}
    part = f"## The {len(cast)} people and the models they are made of\n\nThe names are those of the Microsoft Rocketbox Avatar Library (MIT); {len(used)} of its models are used. \"Body\" also stands for the clothes, \"head\" for face and hair.\n\n| Person | Clothes as shown | Body | Head |\n|---|---|---|---|\n" + '\n'.join(rows) + '\n\n'
    old = re.search(r'## The \d+ people and the models.*?(?=\n## )', text, re.S); text = text[:old.start()] + part.rstrip('\n') + '\n' + text[old.end():] if old else text.replace('## Published knowledge behind our own code', part + '## Published knowledge behind our own code')
    text = re.sub(r'\| \d+ people: bodies', f'| {len(cast)} people: bodies', text); open(path, 'w', encoding='utf8', newline='\n').write(text); print(len(cast), 'people,', len(used), 'models')


main()
