import type { AssetLoader } from '../core/types.ts';

/** An entrance: the foot of the door in world units. `heading` is where somebody looks who comes out. */
export interface Door { id: string; /** Of places.json. */ place: string | null; /** Of the house, as it is on the map. */ name: string | null; x: number; y: number; z: number; heading: number; w: number }
/** Metres on foot that a side door has to save before anybody is sent to it instead of a main entrance, which is wide; how many doors of one place are looked at; and how far from the footpaths a door may be. */
const SIDE = 60, MAIN = 1.5, MOST = 16, AWAY = 25;
/** Metres: how much further another door may be before anybody is sent to one he cannot get to; from one look at the ground to the next; a cell of the search for a way round; how much longer than straight on that way may be. */
const SHUT = 80, LOOK = 0.25, CELL = 0.5, ROUND = 20;
/** What a metre right beside a wall counts, how strongly the search leans towards its goal, and after how many cells it gives up: first like somebody with time, then like somebody who squeezes through. */
const TRIES = [[4, 1.6, 350], [1.5, 2.5, 900]] as const;
/** Somebody stands at height y and goes on to x, z, a small step away. Null when a high step or a drop is in the way; otherwise where he is then, and how much room he has: 2 for an arm's length on all sides, 1 for just enough, 0 when a wall or a post has pushed him aside. */
export type Step = (x: number, y: number, z: number) => { x: number; y: number; z: number; room: 0 | 1 | 2 } | null;
let step: Step | null = null, rooms = new WeakMap<Door, number>(); const ways = new Map<string, number[] | null>();
/** Says once, for everybody who asks for a door, how one gets on on foot. Until then every way to a door is straight and free. */
export function onFoot(s: Step | null): void { step = s; ways.clear(); rooms = new WeakMap(); }
const sound = (d: Partial<Door> | null): d is Door => !!d && typeof d === 'object' && typeof d.id === 'string' && [d.x, d.y, d.z, d.heading].every((v) => Number.isFinite(v));

/**
 * The doors of the houses. They begin as positions from the map and give way to exact ones as houses are finished, so they are read while the game runs and written down
 * nowhere else. Without the file there are simply no doors.
 *
 *     const doors = await Doors.load(ctx.assets), d = doors.nearest('white-hall', p.x, p.z, (a, b, c, e) => graph.route(a, b, c, e)), end = d && front(d);
 */
export class Doors {
  private by = new Map<string, Door[]>();
  constructor(readonly all: readonly Door[] = []) { for (const d of all) for (const k of [d.place, d.id.replace(/-\d+$/, '')]) if (k) { const l = this.by.get(k); if (l) l.push(d); else this.by.set(k, [d]); } }
  static async load(assets: Pick<AssetLoader, 'json'>): Promise<Doors> { try { const l = await assets.json<unknown>('buildings/doors.json'); return new Doors((Array.isArray(l) ? l : []).filter(sound)); } catch (e) { console.warn('doors', e); return new Doors(); } }
  /** By the place, or by the house on the map ("way-123"). */
  of(id: string): readonly Door[] { return this.by.get(id) ?? []; }
  /** From the walkway at x0, z0 to where one stands before a door, round walls, rails and benches: the corners in between as x, z pairs, none when it is straight on, null when nobody gets there on foot. Found once and kept: nothing on campus moves that stands in the way. */
  tail(x0: number, z0: number, x1: number, z1: number): readonly number[] | null {
    if (!step) return []; const k = [x0, z0, x1, z1].map((v) => v.toFixed(1)).join(); let w = ways.get(k); if (w === undefined) { const d = this.all.find((q) => { if (Math.abs(q.x - x1) + Math.abs(q.z - z1) > 3) return false; const f = front(q); return Math.abs(f.x - x1) + Math.abs(f.z - z1) < 0.1; }); if (!d) return []; w = approach(d, x0, z0, step); ways.set(k, w); } return w;
  }
  /** The main entrance with the shortest way on foot; what lies between the end of the footpath and the door counts double, a door that cannot be reached is worse than another one nearby, and a loading dock that no footpath leads to is the last resort. `own`: does it belong to the place itself? Some places are
   *  groups of houses, and a hall next door is not where one wanted to go. */
  nearest(id: string, x: number, z: number, route?: (x0: number, z0: number, x1: number, z1: number) => { length: number; points?: Float32Array } | null, own?: (d: Door) => boolean): Door | null {
    const l = this.of(id).filter((d) => !own || own(d)).map((d) => { const f = front(d), side = d.w < MAIN ? SIDE : 0; return { d, f, side, far: Math.hypot(f.x - x, f.z - z) + side }; }).sort((a, b) => a.far - b.far).slice(0, MOST).map(({ d, f, side, far }) => {
      const r = route?.(x, z, f.x, f.z), p = r?.points, n = p?.length ?? 0, ex = n > 1 ? p![n - 2] : f.x, ez = n > 1 ? p![n - 1] : f.z, gap = Math.hypot(ex - f.x, ez - f.z); return { d, f, ex, ez, gap, v: r ? r.length + side + 2 * gap + (gap > AWAY ? 1e4 : 0) : 1e5 + far };
    }).sort((a, b) => a.v - b.v); let best: Door | null = null, low = Infinity;
    for (const { d, f, ex, ez, gap, v } of l) { if (v >= low) break; const c = v + (gap <= AWAY && !this.tail(ex, ez, f.x, f.z) ? SHUT : 0); if (c < low) { low = c; best = d; } } return best;
  }
}
/** Where one stands who is about to go in: two metres before the door, or closer when there is a parapet or a pillar. */
export function front(d: Door, m = room(d)): { x: number; z: number } { const a = (d.heading * Math.PI) / 180; return { x: d.x + Math.sin(a) * m, z: d.z - Math.cos(a) * m }; }

/** Straight on in small steps. What it costs: metres, and those right beside a wall count more, since whoever turns there brushes along it or gets caught on its end. Infinity when something is in the way. */
function walk(x0: number, z0: number, y: number, x1: number, z1: number, step: Step, tight = 1): number {
  const l = Math.hypot(x1 - x0, z1 - z0), n = Math.ceil(l / LOOK); let c = 0; for (let i = 1; i <= n; i++) { const h = step(x0 + ((x1 - x0) * i) / n, y, z0 + ((z1 - z0) * i) / n); if (!h?.room) return Infinity; y = h.y; c += h.room < 2 ? tight : 1; } return n && (c * l) / n;
}
function room(d: Door): number { if (!step) return 2; let m = rooms.get(d); if (m === undefined) { m = [2, 1.3, 1].find((v) => level(d, v) !== null) ?? 2; rooms.set(d, m); } return m; }
/** The ground at m metres before a door, which may be at the top of a few steps. Null when nobody can stand there. */
function level(d: Door, m: number): number | null { const f = front(d, m); for (let y = d.y; y > d.y - 1.5; y -= 0.35) { const h = step!(f.x, y, f.z); if (h?.room) return h.y; } return null; }
/** Looks from the door outward, because there the height is known: a walkway may run on a terrace as well as under it. */
function approach(d: Door, x: number, z: number, step: Step): number[] | null { const f = front(d), y = level(d, room(d)), w = y === null ? null : around(f.x, f.z, y, x, z, step); if (!w) return null; const out: number[] = []; for (let i = w.length - 2; i >= 0; i -= 2) out.push(w[i], w[i + 1]); return out; }
/** Walks straight at it and lets himself be pushed aside, as one does past a post or the end of a hedge: the height at the end, or null when he gets stuck. */
function slide(x: number, z: number, y: number, x1: number, z1: number, step: Step): number | null { for (let n = 15 * Math.hypot(x1 - x, z1 - z) + 20; n > 0; n--) { const d = Math.hypot(x1 - x, z1 - z); if (d < 0.6) return y; const h = step(x + ((x1 - x) / d) * 0.1, y, z + ((z1 - z) / d) * 0.1); if (!h) return null; x = h.x; y = h.y; z = h.z; } return null; }
/** The corners between two points; the last half metre is free anyway: people walk there. */
function around(x0: number, z0: number, y0: number, x1: number, z1: number, step: Step): number[] | null {
  const far = Math.hypot(x1 - x0, z1 - z0), k = far > 0.6 ? 1 - 0.6 / far : 0; if (walk(x0, z0, y0, x0 + (x1 - x0) * k, z0 + (z1 - z0) * k, step) < Infinity) return [];
  /** Points half a cell apart. All neighbours ask for the same ones, and looking is what takes the time; from which height they come matters only when the step is a high one. */
  const seen = new Map<number, { from: number; at: ReturnType<Step> }>(), look = (u: number, v: number, y: number): ReturnType<Step> => { const k = u * 4096 + v; let s = seen.get(k); if (!s || Math.abs((s.at ? s.at.y : s.from) - y) > (s.at ? 0.3 : 0.12)) { const h = step(x0 + (u * CELL) / 2, y, z0 + (v * CELL) / 2); seen.set(k, (s = { from: y, at: h?.room ? h : null })); } return s.at; };
  const through = (): boolean => { const y = slide(x0, z0, y0, x1, z1, step); return y !== null && slide(x1, z1, y, x0, z0, step) !== null; };
  for (const [tight, lean, cells] of TRIES) {
    const l = search(x0, z0, y0, x1, z1, look, 2 * far + ROUND, tight, lean, cells); if (!l) continue; if (l[l.length - 1].m > 1.3 * far + 3 && through()) return []; // nobody walks round the whole bed when he can squeeze past the post
    const out: number[] = []; let a = l[0]; for (let q = 2; q < l.length; q++) if (walk(a.x, a.z, a.y, l[q].x, l[q].z, step, tight) > (l[q].g - a.g) * 1.25) { a = l[q - 1]; out.push(a.x, a.z); } return out; // a straight line may cost a little more than the zigzag it replaces
  } return through() ? [] : null;
}
interface Cell { i: number; j: number; x: number; z: number; y: number; /** Metres. */ m: number; /** What they cost. */ g: number; f: number; from: Cell | null; shut: boolean }
/** A* over a grid that lies on the first point. */
function search(x0: number, z0: number, y0: number, x1: number, z1: number, look: (u: number, v: number, y: number) => ReturnType<Step>, most: number, tight: number, lean: number, cells: number): Cell[] | null {
  const first: Cell = { i: 0, j: 0, x: x0, z: z0, y: y0, m: 0, g: 0, f: 0, from: null, shut: false }, all = new Map<number, Cell>([[0, first]]), open = [first];
  for (let n = 0; open.length && n < cells; n++) {
    let b = 0; for (let q = 1; q < open.length; q++) if (open[q].f < open[b].f) b = q; const c = open[b]; open[b] = open[open.length - 1]; open.pop(); c.shut = true; const left = Math.hypot(c.x - x1, c.z - z1); if (c.m + left > most) continue; if (left < 0.75) { const l: Cell[] = []; for (let q: Cell | null = c; q; q = q.from) l.push(q); return l.reverse(); }
    for (let i = c.i - 1; i <= c.i + 1; i++) for (let j = c.j - 1; j <= c.j + 1; j++) {
      const key = i * 1024 + j, was = all.get(key), l = CELL * Math.hypot(i - c.i, j - c.j); if (was && (was.shut || was.g <= c.g + l)) continue; const m = look(c.i + i, c.j + j, c.y), e = m && look(2 * i, 2 * j, m.y); if (!e) continue; const g = c.g + (l * ((m.room < 2 ? tight : 1) + (e.room < 2 ? tight : 1))) / 2; if (was && was.g <= g) continue;
      const x = x0 + i * CELL, z = z0 + j * CELL, o = was ?? { i, j, x, z, y: 0, m: 0, g, f: 0, from: c, shut: false }; o.y = e.y; o.m = c.m + l; o.g = g; o.from = c; o.f = g + lean * Math.hypot(x - x1, z - z1); if (!was) { all.set(key, o); open.push(o); }
    }
  } return null;
}
