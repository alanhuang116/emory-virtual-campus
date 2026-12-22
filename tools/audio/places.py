"""Where the sounds of the town come from: streets, creeks and the places where people gather, taken from the campus map. Writes src/audio/places.json (world metres, x east, z south)."""
import json
from pathlib import Path
import numpy as np

m = json.loads(Path('public/assets/world/map.json').read_text('utf8'))
# share of the traffic, by street
ROADS = {'Clifton Road': 1, 'Clifton Road Northeast': 1, 'North Decatur Road': 1, 'North Decatur Road;Oxford Road Northeast': .9, 'Houston Mill Road': .6, 'Houston Mill Road Northeast': .6, 'Haygood Drive Northeast': .45, 'Oxford Road Northeast': .3, 'Dowman Drive': .2, 'Michael Street': .15, 'Michael Street Northeast': .15, 'Gatewood Road Northeast': .2, 'North Gatewood Road Northeast': .2}
# building or area name -> (how busy at the best of times, radius in metres)
PEOPLE = {'Emory Student Center': (1, 60), 'Cox Hall': (1, 50), 'Robert W. Woodruff Library': (.55, 55), 'Candler Library': (.45, 45), 'Goodrich C. White Hall': (.5, 45), 'Woodruff Physical Education Center': (.4, 55), 'Goizueta Business School Building': (.45, 45), 'Mathematics and Science Center': (.4, 45), 'Emory University Hospital': (.4, 60)}


def thin(p, tol):
    """Leave out points that lie within `tol` of the line between their neighbours (Douglas-Peucker)."""
    if len(p) < 3: return p
    a, b = p[0], p[-1]; d = b - a; L = np.hypot(*d) or 1; h = np.abs(d[0] * (p[:, 1] - a[1]) - d[1] * (p[:, 0] - a[0])) / L if np.hypot(*(b - a)) > .5 else np.hypot(*(p - a).T); i = int(np.argmax(h))
    return np.vstack([thin(p[:i + 1], tol)[:-1], thin(p[i:], tol)]) if h[i] > tol else np.array([a, b])


def lines(pick, tol): return [[w, [[round(x), round(-y)] for x, y in thin(np.array(p['pts'], float), tol).tolist()]] for p in m['paths'] if (w := pick(p))]


name = lambda b: b['name'].get('en', '') if isinstance(b.get('name'), dict) else (b.get('name') or '')
out = {'roads': lines(lambda p: ROADS.get(name(p)) if p['kind'] == 'road' else 0, 3), 'creeks': lines(lambda p: 1 if p['kind'] == 'stream' else 0, 2), 'people': []}
for q, (w, r) in PEOPLE.items():
    hit = [b for b in m['buildings'] if name(b) == q]
    if not hit: print('not on the map:', q); continue
    c = np.array(hit[0]['ring']).mean(0); out['people'].append([round(float(c[0])), round(float(-c[1])), r, w])
Path('src/audio/places.json').write_text(json.dumps(out, separators=(',', ':')).replace('],"', '],\n"') + '\n', 'utf8'); print({k: len(v) for k, v in out.items()}, Path('src/audio/places.json').stat().st_size, 'bytes')
