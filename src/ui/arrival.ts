import type { App } from './app.ts';
import { crosses, distanceTo, inside, type Area, type Atlas, type Building, type P2, type PathLine, type Spot } from './geo.ts';
import type { Hit } from './mapview.ts';

/** Where somebody comes to stand. Campus metres; `up`: the height of the floor there; `heading` in degrees, 0 north and 90 east. */
export interface Arrival { x: number; y: number; up?: number; heading?: number; /** How good a place it is, 0 to 1, if the campus has said so. */ good?: number }
/** Why nobody can be set down where he has pointed: on a roof, beyond the end of the campus, or where there is no room to stand. */
export type No = 'roof' | 'beyond' | 'none';

/** The walkable campus (x and y from, x and y to) as long as the game itself has not said so. */
const CAMPUS = [-600, -460, 800, 940] as const;
/** Metres: how far a place may lie from where he pointed; how far the next walkway may be, if there is none; how near one is that is taken at once by whoever points at a street; so far beyond the end still counts as the end, and so far from it does he stay. */
const REACH = 12, WAY = 35, KERB = 14, OVER = 20, EDGE = 3;
/** From here on a place is good enough not to look for a better one on the next walkway. */
const GOOD = 0.45;
/** A house of so many square metres that has no name is somebody's home. Nobody is set down in the garden round it (metres), but on the pavement before it. */
const HOME = 450, GARDEN = 14, STREET = 45;

/** Places that are seen best from a spot that has been chosen by eye: before the front door, not behind the kitchen. Campus metres, and where he looks, degrees. */
const CHOSEN: Readonly<Record<string, readonly [x: number, y: number, heading: number]>> = {
  'haygood-hopkins-gate': [-93.5, -235, 216], 'woodruff-library': [80, 14, 133], 'callaway-center': [40, 68, 276], 'baker-woodland': [36, -94, 103], 'math-and-science-center': [-231, -27, 196], 'atwood-chemistry-center': [-235, -18, 357], 'woodruff-pe-center': [-52, 276, 270], 'eagle-row': [-210, 470, 339],
  'whisper-chair': [-2.5, 141.7, 241], 'gravity-monument': [-248.7, -75.3, 144], 'emory-village': [-212.8, -297.4, 72], 'winship-cancer-institute': [441, 262.5, 160], 'former-egleston-hospital': [393.4, 331.3, 72], 'health-sciences-research-buildings': [534.3, 356.4, 27], 'lullwater-entrance': [271, 559.5, 75],
  'wagner-quadrangle': [110, 393, 12], 'waterhub': [-306.8, 600.3, 316], 'depot': [107, 477.4, 33], 'the-ridge': [752, 72, 15], 'rollins-school-of-public-health': [89.3, 676, 36], 'school-of-nursing': [31, 767, 33],
};

/** Lawns among many houses: whoever is led there comes to the chosen spot, from which he sees them, and not to the nearest of all the doors round them. */
const LAWNS = new Set(['wagner-quadrangle']);
export function lawn(id: string): { x: number; z: number; cx: number; cz: number } | null { const c = LAWNS.has(id) ? CHOSEN[id] : null; if (!c) return null; const [u, v] = ahead(c[0], c[1], c[2]); return { x: c[0], z: -c[1], cx: u, cz: -v }; }

type Fits = (x: number, y: number) => boolean;
const about = (b: Building, x: number, y: number, r: number): boolean => b.box[0] < x + r && b.box[2] > x - r && b.box[1] < y + r && b.box[3] > y - r;
const within = (b: Building, x: number, y: number): boolean => about(b, x, y, 0) && inside(b.ring, x, y) && !b.holes.some((r) => inside(r, x, y));
/** The nearest point of a line: metres to it, and where it is. */
function to(p: readonly P2[], x: number, y: number): [number, number, number] {
  let d = 1e9, u = x, v = y; for (let i = 1; i < p.length; i++) { const [ax, ay] = p[i - 1], dx = p[i][0] - ax, dy = p[i][1] - ay, l = dx * dx + dy * dy, k = l ? Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / l)) : 0, e = Math.hypot(ax + dx * k - x, ay + dy * k - y); if (e < d) { d = e; u = ax + dx * k; v = ay + dy * k; } } return [d, u, v];
}

/** For somebody who points at the map: the spot itself where one can stand; the pavement beside a street, the shore of a pond, the deck of a bridge. The sign of a place leads before its front; a roof leads nowhere. */
export function arrival(app: App, hit: Hit, x: number, y: number): Arrival | No {
  const atlas = app.atlas!, m = hit.mark, s = m ? { id: m.id, name: { en: m.name, zh: m.name }, x: m.x, y: m.y, building: null } : hit.sign && hit.place ? atlas.spot(hit.place) : null; if (s) return before(app, s) ?? 'none';
  if (atlas.buildings.some((b) => within(b, x, y))) return 'roof';
  const e = app.host.bounds, [x0, y0, x1, y1] = e ? [e[0], -e[3], e[2], -e[1]] : CAMPUS; if (x < x0 - OVER || x > x1 + OVER || y < y0 - OVER || y > y1 + OVER) return 'beyond'; x = Math.max(x0 + EDGE, Math.min(x1 - EDGE, x)); y = Math.max(y0 + EDGE, Math.min(y1 - EDGE, y));
  const pond = atlas.areas.find((a: Area) => /water|pool/.test(a.kind) && inside(a.ring, x, y)); let reach = REACH; if (pond) { const [d, u, v] = to([...pond.ring, pond.ring[0]], x, y), k = (d + 2) / (d || 1); x += (u - x) * k; y += (v - y) * k; reach = 18; }
  const { on, fits } = ground(app, x, y), line = on(x, y); if (!line && atlas.buildings.some((b) => !b.name && !b.place && b.area < HOME && about(b, x, y, GARDEN) && distanceTo(b.ring, x, y) < GARDEN)) { const s = way(app, x, y, STREET, ground(app, x, y, STREET).fits), a = s && stand(app, s[0], s[1], 6, ground(app, s[0], s[1]).fits); if (a) return a; }
  const near = (r: number): Arrival | null => { const w = way(app, x, y, r, fits); return w && stand(app, w[0], w[1], 6, fits); }, first = (line && near(KERB)) || stand(app, x, y, line ? line.w / 2 + 9 : reach, line ? (u, v) => fits(u, v) && app.ctx?.world.surfaceAt(u, -v) !== 'asphalt' : fits); if (first && (first.good ?? 1) > GOOD) return first;
  const next = near(WAY); return (first && !(next && next.good! > first.good! + 0.15) ? first : next) ?? 'none';
}
/** Before a place, a house or a sculpture: on a walkway from which one sees it, turned toward it. */
export function before(app: App, s: Spot): Arrival | null {
  const atlas = app.atlas!, c = CHOSEN[s.id]; if (c) { const a = stand(app, c[0], c[1], 3, () => true, ahead(c[0], c[1], c[2])); if (a) return a; }
  const v = app.graph && atlas.vantage(s, app.graph), small = !s.building && app.content.art.some((w) => Math.hypot(w.x - s.x, w.y - s.y) < 6); return v ? stand(app, v.x, v.y, 10, ground(app, v.x, v.y).fits, v.at, small) ?? v : stand(app, s.x, s.y, 25, ground(app, s.x, s.y).fits);
}
/** The same place once more, now that the campus stands and knows where there is room. */
export function again(app: App, a: Arrival): Arrival { return stand(app, a.x, a.y, REACH, ground(app, a.x, a.y).fits, a.heading === undefined ? undefined : ahead(a.x, a.y, a.heading)) ?? a; }
/** How high the houses reach round a place, for the lens that comes down there: asked for a spot (world units) it gives the height of the roof over it, −Infinity where there is none. The house in whose arcade he stands is left out. */
export function roofs(app: App, x: number, y: number): (x: number, z: number) => number {
  const w = app.ctx!.world, near = app.atlas!.buildings.filter((b) => about(b, x, y, 140) && !within(b, x, y)).map((b) => ({ b, top: w.groundHeight(b.cx, -b.cy) + b.h })); return (u, z) => { let top = -Infinity; for (const n of near) if (n.top > top && within(n.b, u, -z)) top = n.top; return top; };
}
/** A point straight before him. */
const ahead = (x: number, y: number, heading: number): P2 => { const r = (heading * Math.PI) / 180; return [x + Math.sin(r) * 30, y + Math.cos(r) * 30]; };

/** The nearest point of a walkway where one may stand. */
function way(app: App, x: number, y: number, reach: number, fits: Fits): P2 | null { let best: P2 | null = null; app.graph?.near(x, -y, reach, (u, z) => { const d = Math.hypot(u - x, -z - y); if (d < reach && fits(u, -z)) { reach = d; best = [u, -z]; } }); return best; }
/** What lies round a spot, for nobody stands among the cars, on the rails or in a wall: the line of traffic at a place, and whether it is free of all that. A street is as wide as its asphalt. On a bridge only what goes over it as well is in the way. */
function ground(app: App, x: number, y: number, reach = WAY, deck = false): { on: (x: number, y: number) => PathLine | undefined; fits: Fits } {
  const atlas = app.atlas!, w = app.ctx?.world, lines = atlas.paths.filter((p) => (p.kind === 'road' || p.kind === 'rail') && !p.tunnel && (!deck || !!p.bridge) && to(p.pts, x, y)[0] < reach + 30), near = deck ? [] : atlas.buildings.filter((b) => about(b, x, y, reach + 10));
  const on = (u: number, v: number): PathLine | undefined => { const more = w?.surfaceAt(u, -v) === 'asphalt' ? 7 : 0.3; return lines.find((p) => to(p.pts, u, v)[0] < (p.kind === 'rail' ? 3.6 : p.w / 2 + more)); };
  return { on, fits: (u, v) => !on(u, v) && !near.some((b) => within(b, u, v)) };
}
/** The campus itself knows best where there is room; before it stands, the map has to do. */
function stand(app: App, x: number, y: number, reach: number, fits: Fits, at?: readonly [number, number], beside = false): Arrival | null {
  const atlas = app.atlas!, w = app.ctx?.world, deck = atlas.paths.find((p) => p.bridge && to(p.pts, x, y)[0] < p.w / 2 + 1), views = at ? [] : sights(atlas, x, y); let up: number | undefined; if (deck && w) { up = w.floorHeight(x, -y, w.groundHeight(x, -y) + 25); fits = ground(app, x, y, 0, true).fits; }
  const ways: [number, number, number][] = []; app.graph?.near(x, -y, 45, (u, z) => { ways.push([u, z, Math.hypot(u - x, z + y)]); }); ways.sort((a, b) => a[2] - b[2]);
  const q = app.host.land?.({ x, z: -y, y: up, reach: deck ? 4 : reach, fits: (u, z) => fits(u, -z), ways: ways.slice(0, 160).flatMap(([u, z]) => [u, z]), sights: views, at: at && [at[0], -at[1]], beside }); if (q === null) return null; if (q) return { x: q.x, y: -q.z, up: q.y, heading: q.heading, good: q.good };
  const best = views.reduce((a, b) => (b[1] > a[1] ? b : a), [0, 0] as readonly [number, number]); return { x, y, heading: at ? (Math.atan2(at[0] - x, at[1] - y) * 180) / Math.PI : best[1] ? (best[0] * 180) / Math.PI : undefined };
}
/** What there is to see from a spot: the places round it that no house hides, radians to the right of north and how much each is worth. */
function sights(atlas: Atlas, x: number, y: number): [number, number][] {
  const near = atlas.buildings.filter((b) => about(b, x, y, 180)), out: [number, number][] = [];
  for (const p of atlas.ranked) { const own = atlas.parts.get(p.id), [u, v] = atlas.middle(p), d = Math.hypot(u - x, v - y); if (d < 16 || d > 170 || own?.some((b) => distanceTo(b.ring, x, y) < 9)) continue; if (near.some((b) => !own?.includes(b) && crosses(b.ring, x, y, u, v))) continue; out.push([Math.atan2(u - x, v - y), (1 + p.weight) * (1 - Math.abs(d - 55) / 190)]); }
  return out;
}
