// Closes the holes in houses. Behind their walls the houses are hollow, and their floor may lie storeys below: where a pane, a door or the corner of a wall has no solid, a visitor walks or jumps into them.
// First every wall that is drawn and was never made solid gets an invisible upright plate. Then this finds the narrowest place between outside and inside, puts a plate there, and looks again until nobody gets in;
// at the end the visitor's own body tries it.
//   node tools/play/check.mjs pits --seal [building]   writes public/assets/world/plugs.json, which src/play/boot.ts and ride-world.ts add to the walls
import * as THREE from 'three';
import type { RayHit, WorldQuery } from '../src/core/types.ts';
import { plateSoup, type Plate } from '../src/play/plugs.ts';
import { Motor } from '../src/player/motor.ts';
import { World } from '../src/world/query.ts';
import { Felt, S } from './ride-felt.ts';
import { shellsOf, type Shells } from './ride-shell.ts';
import { sightOf, type Sight } from './ride-sight.ts';
import type { Files, Real } from './ride-world.ts';

export interface House { slug: string; bbox: number[] }
/** A line of plates seen from above: corners, lower and upper edge, height of the floor before it; `fall` when one drops in, `ring` when it closes on itself, `parts` when it was put together from shorter ones. */
interface Line { pts: [number, number][]; low: number; high: number; y: number; fall: boolean; ring: boolean; parts?: Line[] }
/** With a run-up and a jump he pulls himself up to 1.6 m; the plates have to hold against that too. */
const MOST = 1.65, /** What is wider is no hole but an open side. */ WIDE = 7, BIG = 1 << 28, r2 = (v: number): number => Math.round(v * 100) / 100;

/** The campus with plates in front of its holes. `World` takes nothing more once it is built, so they stand in a small world of their own, which pushes and stops exactly as the large one does. */
export class Plated implements WorldQuery {
  private more: World | null = null;
  constructor(readonly world: World) {}
  set(l: readonly Plate[]): void { if (l.length) { const s = plateSoup(l); this.more = new World(this.world.terrain); this.more.addSolid(s.pos, s.idx); this.more.build(); } else this.more = null; }
  groundHeight(x: number, z: number): number { return this.world.groundHeight(x, z); }
  groundNormal(x: number, z: number, out: THREE.Vector3): THREE.Vector3 { return this.world.groundNormal(x, z, out); }
  floorHeight(x: number, z: number, y: number): number { return this.world.floorHeight(x, z, y); }
  surfaceAt(x: number, z: number): ReturnType<WorldQuery['surfaceAt']> { return this.world.surfaceAt(x, z); }
  raycast(o: THREE.Vector3, d: THREE.Vector3, max: number, terrain?: boolean): RayHit | null { const a = this.world.raycast(o, d, max, terrain), b = this.more?.raycast(o, d, a?.distance ?? max); return b ?? a; }
  resolveCapsule(p: THREE.Vector3, r: number, h: number): boolean { let t = false; for (let i = 0; i < 4; i++) { const a = this.world.resolveCapsule(p, r, h), b = this.more?.resolveCapsule(p, r, h) ?? false; t ||= a || b; if (!b) break; } return t; }
}

/** The smallest set of steps that separates outside from inside (Dinic's algorithm). Place 0 is outside, place 1 inside. */
class Net {
  private to: number[] = []; private cap: number[] = []; private nextOf: number[] = []; private first: number[] = [-1, -1]; private level: Int32Array = new Int32Array(0);
  add(a: number, b: number, c: number): void { while (this.first.length <= Math.max(a, b)) this.first.push(-1); this.to.push(b, a); this.cap.push(c, 0); this.nextOf.push(this.first[a], this.first[b]); this.first[a] = this.to.length - 2; this.first[b] = this.to.length - 1; }
  private reach(): boolean { const q = [0], l = (this.level = new Int32Array(this.first.length).fill(-1)); l[0] = 0; for (let h = 0; h < q.length; h++) for (let e = this.first[q[h]]; e >= 0; e = this.nextOf[e]) if (this.cap[e] > 0 && l[this.to[e]] < 0) { l[this.to[e]] = l[q[h]] + 1; q.push(this.to[e]); } return l[1] >= 0; }
  /** The places from which one still comes inside when the flow is full: the cut lies as close to the inside as it can. */
  cut(): Uint8Array {
    while (this.reach()) {
      const at = this.first.slice(), way: number[] = []; for (let v = 0; ; ) {
        if (v === 1) { let f = BIG; for (const e of way) f = Math.min(f, this.cap[e]); for (const e of way) { this.cap[e] -= f; this.cap[e ^ 1] += f; } way.length = 0; v = 0; continue; }
        let e = at[v]; while (e >= 0 && !(this.cap[e] > 0 && this.level[this.to[e]] === this.level[v] + 1)) e = this.nextOf[e]; at[v] = e; if (e >= 0) { way.push(e); v = this.to[e]; } else { if (!way.length) break; this.level[v] = -1; v = this.to[way.pop()! ^ 1]; }
      }
    }
    const in1 = new Uint8Array(this.first.length), q = [1]; in1[1] = 1; for (let h = 0; h < q.length; h++) for (let e = this.first[q[h]]; e >= 0; e = this.nextOf[e]) if (this.cap[e ^ 1] > 0 && !in1[this.to[e]]) { in1[this.to[e]] = 1; q.push(this.to[e]); } return in1;
  }
}

type Step = [out: number, into: number];
type Spot = [number, number, number];
/** Where people walk: footpaths, and the ground before doors. */
export interface Ways { lines: [number, number, number, number][]; doors: { x: number; y: number; z: number; ox: number; oz: number; w: number; name: string }[] }
export async function waysOf(R: Real): Promise<Ways> {
  const nav = await R.files.json<{ nodes: [number, number][]; edges: [number, number, number, number][]; kinds: string[] }>('world/nav.json'), doors = await R.files.json<{ id: string; x: number; y: number; z: number; heading: number; w: number }[]>('buildings/doors.json');
  return { lines: nav.edges.filter((e) => nav.kinds[e[3]] !== 'indoor').map(([a, b]) => [...nav.nodes[a], ...nav.nodes[b]] as [number, number, number, number]), doors: doors.map((d) => { const h = (d.heading * Math.PI) / 180; return { x: d.x, y: d.y, z: d.z, ox: Math.sin(h), oz: -Math.cos(h), w: d.w, name: d.id }; }) };
}
const crosses = (p: readonly number[], ax: number, az: number, bx: number, bz: number): boolean => { const ux = p[2] - p[0], uz = p[3] - p[1], vx = bx - ax, vz = bz - az, n = ux * vz - uz * vx; if (Math.abs(n) < 1e-9) return false; const s = ((ax - p[0]) * vz - (az - p[1]) * vx) / n, t = ((ax - p[0]) * uz - (az - p[1]) * ux) / n; return s >= 0 && s <= 1 && t >= 0 && t <= 1; };

/** Metres from a plate, seen from above. */
const off = (p: Plate, x: number, z: number): number => { const ux = p[2] - p[0], uz = p[3] - p[1], t = Math.min(1, Math.max(0, ((x - p[0]) * ux + (z - p[1]) * uz) / (ux * ux + uz * uz || 1))); return Math.hypot(x - p[0] - ux * t, z - p[1] - uz * t); };

/** The corners of a line that matter: what lies nearer than this to the straight way between them is a step of the lattice. */
function corners(pts: readonly (readonly [number, number])[], soft: number): number[] {
  const keep = [0], cut = (i: number, j: number): void => { const [ax, az] = pts[i], [bx, bz] = pts[j], l = Math.hypot(bx - ax, bz - az); let far = 0, k = -1; for (let t = i + 1; t < j; t++) { const e = l > 0.2 ? Math.abs((pts[t][0] - ax) * (bz - az) - (pts[t][1] - az) * (bx - ax)) / l : Math.hypot(pts[t][0] - ax, pts[t][1] - az); if (e > far) { far = e; k = t; } } if (far > soft) { cut(i, k); cut(k, j); } else keep.push(j); }; cut(0, pts.length - 1); return keep;
}
const long = ({ pts }: Line): number => { const k = corners(pts, 0.6); let l = 0; for (let i = 1; i < k.length; i++) l += Math.hypot(pts[k[i]][0] - pts[k[i - 1]][0], pts[k[i]][1] - pts[k[i - 1]][1]); return l; };

/** One house and seven metres round it. */
export class Site {
  readonly f: Felt; readonly plates: Plate[] = []; readonly seeds: number[] = []; /** 1 a footpath or the ground before a door, 2 a way that has to stay open. */ private path: Uint8Array; /** Steps already tried: 1 no, 2 yes. */ private memo: Uint8Array; /** 1 somebody comes here, 2 nobody. */ private known: Uint8Array; private been: Int32Array; private turn = 0;
  constructor(readonly slug: string, b: readonly number[], readonly world: Plated, shells: Shells, ways: Ways) {
    const f = (this.f = new Felt(world, shells, Math.max(-599.5, b[0] - 7), Math.max(-939.5, b[2] - 7), Math.min(799.5, b[3] + 7), Math.min(459.5, b[5] + 7), 4)), { M } = f, n = f.N * M; this.path = new Uint8Array(n); this.memo = new Uint8Array(n * 4 * M); this.known = new Uint8Array(n); this.been = new Int32Array(n);
    const x0 = f.x0, z0 = f.z0, x1 = x0 + f.W * S, z1 = z0 + f.H * S, on = (x: number, z: number, y?: number): void => { const c = f.at(x, z); if (c >= 0) for (let k = c * M; k < (c + 1) * M; k++) if (y === undefined) this.path[k] = 1; else if (f.ok(k) && Math.abs(f.Y[k] - y) < 0.7) this.path[k] = f.free[k] = 1; };
    for (const [ax, az, bx, bz] of ways.lines) if (Math.max(ax, bx) > x0 && Math.min(ax, bx) < x1 && Math.max(az, bz) > z0 && Math.min(az, bz) < z1) { const m = Math.ceil(Math.hypot(bx - ax, bz - az) / 0.4) || 1; for (let i = 0; i <= m; i++) on(ax + ((bx - ax) * i) / m, az + ((bz - az) * i) / m); }
    for (const e of ways.doors) if (e.x > x0 && e.x < x1 && e.z > z0 && e.z < z1) for (let a = 0.4; a < 1.7; a += 0.4) for (let s = -e.w / 2 + 0.2; s < e.w / 2; s += 0.4) on(e.x + e.ox * a - e.oz * s, e.z + e.oz * a + e.ox * s, e.y);
    // a hollow house has walls all round and holes in them; what is open along a third of its edge is a yard, a porch or the space between a stair and a wall, and what is no larger than a step or two is a nook
    const seen = new Uint8Array(n), side = [0, 0, 0, 0]; for (let z = Math.max(b[2], z0); z < b[5]; z += S) for (let x = Math.max(b[0], x0); x < b[3]; x += S) { const c = f.at(x, z); if (c >= 0) for (let k = c * M; k < (c + 1) * M; k++) {
      if (seen[k] || !f.ok(k) || !f.inside(k)) continue; const l = [k]; let edge = 0, open = 0; seen[k] = 1; for (let h = 0; h < l.length; h++) { const a = l[h]; side.fill(0); this.round(a, (q, s) => { if (!f.inside(q)) side[s] = 2; else if (Math.abs(f.Y[q] - f.Y[a]) < 0.7) { side[s] ||= 1; if (!seen[q]) { seen[q] = 1; l.push(q); } } }); for (const s of side) if (s !== 1) { edge++; open += s / 2; } }
      if (l.length < 6 || open > 0.36 * edge) for (const a of l) f.free[a] = 1; else for (const a of l) this.seeds.push(a);
    } }
  }
  /** Every place from which one gets to `a` with one step. */
  private round(a: number, take: (b: number, side: number) => void): void { const { f, memo } = this, { M } = f, p = Math.floor(a / M); for (let s = 0; s < 4; s++) { const c = f.next(p, s); if (c >= 0) for (let i = 0; i < M; i++) { const b = c * M + i, m = (a * 4 + s) * M + i; if (!memo[m]) memo[m] = f.ok(b) && f.pass(b, a, MOST) ? 2 : 1; if (memo[m] === 2) take(b, s); } } }
  /** People walk here, or hardly anything of the house stands round it. */
  private out(k: number): boolean { return this.path[k] === 2 || (this.path[k] === 1 && this.f.shut(k) < 0.55) || this.f.outside(k); }
  /** Do people come here from the edge of the piece, without passing through the house? `list` gets the whole yard when they do not. */
  private open(k: number, list?: number[]): boolean {
    const { f, known, been } = this; if (known[k]) return known[k] === 1; const id = ++this.turn, l = [k], from = new Map<number, number>(); been[k] = id;
    for (let h = 0; h < l.length; h++) {
      const a = l[h], c = Math.floor(a / f.M); if (known[a] === 1 || (f.edge(c) && (this.path[a] || f.Y[a] - this.world.groundHeight(f.x(c), f.z(c)) < 0.7) && this.out(a))) { for (let b: number | undefined = a; b !== undefined; b = from.get(b)) known[b] = 1; return true; }
      this.round(a, (b) => { if (been[b] === id || known[b] === 2 || (!this.path[b] && f.inside(b))) return; been[b] = id; from.set(b, a); l.push(b); });
    }
    for (const a of l) known[a] = 2; if (list) list.push(...l); return false;
  }

  /** The way somebody takes from here to the edge, as far away from the house as it goes, stays open two metres wide: a stair beside a hole is no hole. False when it does not come near the house at all. */
  private keep(k: number): boolean {
    const { f, path } = this, { M, Y, P } = f, from = new Map<number, number>([[k, k]]), far = new Map<number, number>([[k, 0]]), todo: number[][] = [[k]]; let end = -1;
    for (let d = 0; d < todo.length && end < 0; d++) for (const a of todo[d] ?? []) { if (far.get(a) !== d) continue; const c = Math.floor(a / M); if (f.edge(c) && (path[a] || Y[a] - this.world.groundHeight(f.x(c), f.z(c)) < 0.7) && this.out(a)) { end = a; break; } this.round(a, (b) => { if (!path[b] && f.inside(b)) return; const e = d + 1 + (f.outside(b) ? 0 : Math.round(8 * f.shut(b))); if (e < (far.get(b) ?? BIG)) { far.set(b, e); from.set(b, a); (todo[e] ??= []).push(b); } }); }
    if (end < 0) return false; let any = false; for (let a = end; ; a = from.get(a)!) { if (!this.out(a) || !f.outside(a)) for (let j = -2; j <= 2; j++) for (let i = -2; i <= 2; i++) { const c = f.at(P[a * 2] + i * S, P[a * 2 + 1] + j * S); if (c >= 0) for (let b = c * M; b < (c + 1) * M; b++) if (path[b] < 2 && f.ok(b) && Math.abs(Y[b] - Y[a]) < 0.5 + 0.2 * Math.hypot(i, j) && !f.inside(b)) { path[b] = 2; any = true; } } if (a === k) break; } this.known.fill(0); return any;
  }

  /** A few steps of run-up to a place at the rim, from as far out as they reach: a plate will stand right there. */
  private before(r: number): number[] { const { P } = this.f, from = new Map<number, number>([[r, -1]]); let l = [r], far = r, d = 0; for (let i = 0; i < 3; i++) { const next: number[] = []; for (const a of l) this.round(a, (b) => { if (from.has(b) || !this.out(b)) return; from.set(b, a); next.push(b); const e = Math.hypot(P[b * 2] - P[r * 2], P[b * 2 + 1] - P[r * 2 + 1]); if (e > d) { d = e; far = b; } }); l = next; } const w: number[] = []; for (let k = far; k >= 0; k = from.get(k)!) w.push(k); return w; }

  /** The steps to close so that nobody gets inside, and the ways the holes were found on, from outside to inside. */
  search(): { steps: Step[]; ways: number[][] } {
    const { f } = this, { Y, P } = f, n = f.N * f.M, mark = new Uint8Array(n), /** The step towards the inside, plus one. */ on = new Int32Array(n), q: number[] = [], rims: number[] = []; for (const k of this.seeds) if (f.ok(k)) { mark[k] = 1; q.push(k); }
    // from the inside back to where people walk: 1 inside or between, 2 outside
    for (let h = 0; h < q.length; h++) this.round(q[h], (b) => { if (mark[b]) return; on[b] = q[h] + 1; if (this.out(b)) { mark[b] = 2; rims.push(b); } else { mark[b] = 1; q.push(b); } });
    if (!rims.some((r) => this.open(r))) return { steps: [], ways: [] }; // a yard that has no other way out than through the house needs no plate
    // whoever stands in an opening, right in front of a plate, still sees the house all round: such a corner is no inside any more
    const nook = new Set<number>(); if (this.plates.length) { const done = new Set<number>(); for (const k of q) { if (done.has(k) || !f.inside(k)) continue; const l = [k]; done.add(k); for (let h = 0; h < l.length && l.length < 12; h++) this.round(l[h], (b) => { if (!done.has(b) && mark[b] === 1 && f.inside(b)) { done.add(b); l.push(b); } }); if (l.length < 12 && l.every((a) => this.plates.some((p) => off(p, P[a * 2], P[a * 2 + 1]) < 0.9))) for (const a of l) nook.add(a); } }
    const net = new Net(), id = new Map<number, number>(), list: [number, number, number, number][] = [], name = (k: number): number => { if (nook.has(k)) return -1; if (mark[k] === 2) return this.open(k) ? 0 : -1; if (f.inside(k)) return 1; let v = id.get(k); if (v === undefined) id.set(k, (v = id.size + 2)); return v; };
    for (const a of q) { const u = name(a); if (u >= 0) this.round(a, (b) => { const v = name(b); if (v < 0 || v === 1 || v === u) return; net.add(v, u, 4 - (Y[b] - Y[a] > 1.35 ? 1 : 0) - (f.shut(b) < 0.5 && f.shut(a) >= 0.5 ? 1 : 0)); list.push([v, u, b, a]); }); } // the rim of a fall and the line of the wall itself come cheaper
    const in1 = net.cut(), steps = list.filter(([v, u]) => !in1[v] && in1[u]).map(([, , b, a]) => [b, a] as Step), ways: number[][] = [], seen = new Set<string>();
    for (const [b] of steps) { let r = b; for (let i = 0; i < 400 && mark[r] !== 2; i++) { let back = -1; this.round(r, (c) => { if (back < 0 && (mark[c] === 2 ? this.open(c) : on[c] === r + 1)) back = c; }); if (back < 0) break; r = back; } const key = `${Math.round(P[r * 2] / 3)},${Math.round(P[r * 2 + 1] / 3)}`; if (seen.has(key)) continue; seen.add(key); const w = this.before(r); for (let k = r, i = 0; on[k] && i < 13; i++) { k = on[k] - 1; w.push(k); } ways.push(w); }
    return { steps, ways };
  }

  /** Does somebody who stays outside walk across this line? */
  private crossed(ax: number, az: number, bx: number, bz: number, y: number): boolean {
    const { f } = this, { M, P, Y } = f, l = Math.hypot(bx - ax, bz - az), p = [ax, az, bx, bz]; for (let s = 0; s <= l + 0.01; s += 0.25) for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) {
      const c = f.at(ax + ((bx - ax) * s) / (l || 1) + i * S, az + ((bz - az) * s) / (l || 1) + j * S); if (c < 0) continue; for (let a = c * M; a < (c + 1) * M; a++) { if (!f.ok(a) || Math.abs(Y[a] - y) > 1.2 || !this.out(a)) continue; let hit = false; this.round(a, (b) => { if (!hit && Math.abs(Y[b] - Y[a]) < 1.2 && crosses(p, P[a * 2], P[a * 2 + 1], P[b * 2], P[b * 2 + 1]) && this.out(b)) hit = true; }); if (hit) return true; }
    } return false;
  }
  /** Lines between the squares of these steps. Slots along a wall are found here and there only, where the squares happen to fall into them, so the pieces in between are closed too unless somebody walks there. */
  lines(steps: readonly Step[]): Line[] {
    type Bit = { a: string; b: string; low: number; high: number; y: number; fall: boolean }; const { f } = this, { M, Y, W } = f, bits: Bit[] = [], at = new Map<string, Bit[]>(), xy = (s: string): [number, number] => { const [u, v] = s.split(',').map(Number); return [f.x0 + (u / 2) * S, f.z0 + (v / 2) * S]; };
    const decks = (i: number, j: number): number[] => { const l: number[] = []; for (let v = Math.max(0, j - 2); v <= Math.min(f.H - 1, j + 2); v++) for (let u = Math.max(0, i - 2); u <= Math.min(W - 1, i + 2); u++) for (let k = (v * W + u) * M, e = k + M; k < e; k++) if (f.ok(k)) l.push(Y[k]); return l; };
    for (const [b, a] of steps) { const p = Math.floor(b / M), q = Math.floor(a / M), i = p % W, j = (p - i) / W, u = q % W, v = (q - u) / W, y = Y[b], hi = Math.max(y, Y[a]), over = [f.ceiling(a), f.ceiling(b), ...decks(i, j)].filter((c) => c > hi + 1.5), fall = Y[a] < y - 1.35, x = i + u, z = j + v, e: Bit = { a: u !== i ? `${x},${z - 1}` : `${x - 1},${z}`, b: u !== i ? `${x},${z + 1}` : `${x + 1},${z}`, low: (Y[a] < y - 0.45 ? y : Math.min(y, Y[a])) - 0.3, high: Math.min(hi + 2.6, ...over.map((c) => c + 0.1)), y, fall }; bits.push(e); for (const c of [e.a, e.b]) { const l = at.get(c); if (l) l.push(e); else at.set(c, [e]); } }
    const left = new Set(bits), out: Line[] = [], near = (c: string, o: Bit): Bit | undefined => at.get(c)!.find((e) => left.has(e) && Math.abs(e.y - o.y) < 2 && Math.abs(e.high - o.high) < 0.9); // under a deck the plate ends at the deck, for people walk on it
    while (left.size) {
      const first: Bit = left.values().next().value!, line = [first.a, first.b], g: Line = { pts: [], low: first.low, high: first.high, y: first.y, fall: first.fall, ring: false }; left.delete(first);
      for (const end of [0, 1]) for (let last = first; ; ) { const c = end ? line[line.length - 1] : line[0], e = near(c, last); if (!e) break; left.delete(e); last = e; g.low = Math.min(g.low, e.low); g.high = Math.max(g.high, e.high); g.fall &&= e.fall; const o = e.a === c ? e.b : e.a; if (end) line.push(o); else line.unshift(o); }
      g.pts = line.map(xy); g.ring = line.length > 3 && line[0] === line[line.length - 1]; out.push(g);
    }
    for (let on = true; on; ) {
      on = false; let best = 3.1, pair: [number, number, number, number] | null = null; for (let i = 0; i < out.length; i++) for (let j = i + 1; j < out.length; j++) { const a = out[i], b = out[j]; if (a.ring || b.ring || Math.abs(a.y - b.y) > 0.8 || Math.abs(a.high - b.high) > 0.9) continue; for (const s of [0, 1]) for (const t of [0, 1]) { const p = a.pts[s ? a.pts.length - 1 : 0], q = b.pts[t ? b.pts.length - 1 : 0], d = Math.hypot(p[0] - q[0], p[1] - q[1]); if (d < best && (d < 0.8 || (a.fall && b.fall)) && !this.crossed(p[0], p[1], q[0], q[1], a.y)) { best = d; pair = [i, j, s, t]; } } }
      if (pair) { const [i, j, s, t] = pair, a = out[i], b = out[j], p = s ? a.pts : [...a.pts].reverse(), q = t ? [...b.pts].reverse() : b.pts; out[i] = { pts: [...p, ...q], low: Math.min(a.low, b.low), high: Math.max(a.high, b.high), y: b.y, fall: a.fall && b.fall, ring: false, parts: [...(a.parts ?? [a]), ...(b.parts ?? [b])] }; out.splice(j, 1); on = true; }
    }
    return out;
  }
  /** Plates along a line, straight where the wall is straight, and as far to both sides as it takes to reach the wall. */
  build(g: Line, wide = true): Plate[] {
    const { pts } = g, keep = corners(pts, g.ring || !wide ? 0.1 : 0.4), o = new THREE.Vector3(), d = new THREE.Vector3(), out: Plate[] = [];
    const more = (x: number, z: number, sx: number, sz: number): number => { if (!wide) return 0.05; let far = 0.3; for (const h of [0.5, 1, 1.5]) { const t = this.world.raycast(o.set(x - sx * 0.2, g.y + h, z - sz * 0.2), d.set(sx, 0, sz), 1.05); if (t) far = Math.max(far, t.distance - 0.16); } return this.crossed(x, z, x + sx * far, z + sz * far, g.y) ? 0.1 : far; };
    keep.forEach((k, i) => {
      if (!i) return; let [ax, az] = pts[keep[i - 1]], [bx, bz] = pts[k]; const l = Math.hypot(bx - ax, bz - az); if (l < 0.05) return; const ux = (bx - ax) / l, uz = (bz - az) / l;
      if (!g.ring) { if (i === 1) { const m = more(ax, az, -ux, -uz); ax -= ux * m; az -= uz * m; } if (i === keep.length - 1) { const m = more(bx, bz, ux, uz); bx += ux * m; bz += uz * m; } } out.push([r2(ax), r2(az), r2(bx), r2(bz), r2(g.low), r2(g.high), this.slug]);
    }); return out;
  }
  /** Walls that are drawn and that the body walks through: a plate right at each, as long as it is drawn there. */
  drawn(sight: Sight): Plate[] {
    const { f } = this, { M, P, Y } = f, near = new Uint8Array(f.N), o = new THREE.Vector3(), d = new THREE.Vector3(), t = sight.pos, x1 = f.x0 + f.W * S, z1 = f.z0 + f.H * S, hits: { x: number; y: number; z: number; nx: number; nz: number; top: number }[] = [], out: Plate[] = [];
    for (let i = 0; i < t.length; i += 9) { if (Math.max(t[i], t[i + 3], t[i + 6]) < f.x0 || Math.min(t[i], t[i + 3], t[i + 6]) > x1 || Math.max(t[i + 2], t[i + 5], t[i + 8]) < f.z0 || Math.min(t[i + 2], t[i + 5], t[i + 8]) > z1) continue; for (let e = 0; e < 3; e++) { const a = i + e * 3, b = i + ((e + 1) % 3) * 3, m = Math.ceil(Math.hypot(t[b] - t[a], t[b + 2] - t[a + 2]) / 0.4) || 1; for (let k = 0; k <= m; k++) for (let v = -1; v < 2; v++) for (let u = -1; u < 2; u++) { const c = f.at(t[a] + ((t[b] - t[a]) * k) / m + u * S, t[a + 2] + ((t[b + 2] - t[a + 2]) * k) / m + v * S); if (c >= 0) near[c] = 1; } } }
    // steps that the solids allow and the picture does not
    for (let c = 0; c < f.N; c++) if (near[c]) for (let s = 0; s < 4; s++) { const n = f.next(c, s); if (n < 0) continue; for (let a = c * M; a < (c + 1) * M; a++) { if (!f.ok(a)) continue; for (let b = n * M; b < (n + 1) * M; b++) {
      if (!f.ok(b) || Math.abs(Y[a] - Y[b]) > 0.6) continue; const xa = P[a * 2], za = P[a * 2 + 1], dx = P[b * 2] - xa, dz = P[b * 2 + 1] - za, l = Math.hypot(dx, dz), y = Math.max(Y[a], Y[b]); if (l < 0.05) continue; d.set(dx / l, 0, dz / l);
      let seen = 0, solid = 0, top = 0, hit: RayHit | null = null; for (const h of [0.5, 0.9, 1.3, 1.6]) { const v = sight.world.raycast(o.set(xa, y + h, za), d, l); if (v) { seen++; top = h; if (!hit || v.distance < hit.distance) hit = v; } } if (seen < 3 || !hit) continue; const n2 = Math.hypot(hit.normal.x, hit.normal.z); if (n2 < 0.5) continue;
      for (const h of [0.5, 0.9, 1.3]) if (this.world.raycast(o.set(xa, y + h, za), d, hit.distance + 0.45)) solid++; if (solid > 1 || !f.pass(a, b) || !this.out(a) || !this.open(a)) continue; hits.push({ x: hit.point.x, y, z: hit.point.z, nx: hit.normal.x / n2, nz: hit.normal.z / n2, top });
    } } }
    const left = new Set(hits), wall = (x: number, y: number, z: number, nx: number, nz: number): boolean => { for (const h of [0.9, 1.3]) if (!sight.world.raycast(o.set(x + nx * 0.3, y + h, z + nz * 0.3), d.set(-nx, 0, -nz), 0.45)) return false; return true; };
    for (const h of hits) {
      if (!left.has(h)) continue; const { nx, nz } = h, tx = -nz, tz = nx, run = [...left].filter((q) => Math.abs(q.nx * nx + q.nz * nz) > 0.96 && Math.abs((q.x - h.x) * nx + (q.z - h.z) * nz) < 0.15 && Math.abs(q.y - h.y) < 1.2).map((q) => ({ q, t: (q.x - h.x) * tx + (q.z - h.z) * tz })).sort((a, b) => a.t - b.t), i0 = run.findIndex((r) => r.q === h); let i = i0, j = i0;
      while (i > 0 && run[i].t - run[i - 1].t < 0.8) i--; while (j < run.length - 1 && run[j + 1].t - run[j].t < 0.8) j++; const own = run.slice(i, j + 1); for (const r of own) left.delete(r.q); let a = own[0].t, b = own[own.length - 1].t; const ya = own[0].q.y, yb = own[own.length - 1].q.y;
      for (let k = 0; k < 7 && wall(h.x + tx * (a - 0.1), ya, h.z + tz * (a - 0.1), nx, nz); k++) a -= 0.1; for (let k = 0; k < 7 && wall(h.x + tx * (b + 0.1), yb, h.z + tz * (b + 0.1), nx, nz); k++) b += 0.1; if (b - a < 0.1) { a -= 0.1; b += 0.1; }
      const ys = own.map((r) => r.q.y), high = Math.max(...own.map((r) => (r.q.top > 1.5 && wall(r.q.x, r.q.y + 0.9, r.q.z, r.q.nx, r.q.nz) ? r.q.y + 2.4 : r.q.y + r.q.top + 0.1))); out.push([r2(h.x + tx * a), r2(h.z + tz * a), r2(h.x + tx * b), r2(h.z + tz * b), r2(Math.min(...ys) - 0.3), r2(high), this.slug]);
    }
    return out;
  }
  /** Does one look at the back of the walls behind this line? Then a wall is missing there and the house is hollow. Before a yard, a porch or a terrace the walls look at the visitor. */
  hollow(steps: readonly Step[], sight: Sight): boolean {
    const { P, Y } = this.f, o = new THREE.Vector3(), d = new THREE.Vector3(); let back = 0, front = 0; const n = Math.max(1, Math.floor(steps.length / 12)); for (let i = 0; i < steps.length; i += n) { const [b, a] = steps[i], ux = this.f.x(Math.floor(a / this.f.M)) - this.f.x(Math.floor(b / this.f.M)), uz = this.f.z(Math.floor(a / this.f.M)) - this.f.z(Math.floor(b / this.f.M)), h = Math.atan2(ux, uz);
      for (let k = -4; k <= 4; k++) for (const e of [0.9, 1.5]) { d.set(Math.sin(h + k * 0.28), 0, Math.cos(h + k * 0.28)); const v = sight.world.raycast(o.set(P[a * 2], Y[a] + e, P[a * 2 + 1]), d, 70); if (v) { if (v.normal.dot(d) > 0) back++; else front++; } } }
    return back > 1.5 * front;
  }
  /** Puts plates up. If they shut off a place that people came to before, it takes them away again and says which; `again` when the way there is kept open from now on. `sure`: a wall is drawn there, only a footpath or a door behind it speaks against it. */
  put(l: readonly Plate[], sure = false): '' | 'again' | (string & {}) {
    if (!l.length) return ''; const { f, memo } = this, { M, P, Y } = f, B = 4 * M, around: number[] = [], x0 = Math.min(...l.map((p) => Math.min(p[0], p[2]))) - 1.2, x1 = Math.max(...l.map((p) => Math.max(p[0], p[2]))) + 1.2, z0 = Math.min(...l.map((p) => Math.min(p[1], p[3]))) - 1.2, z1 = Math.max(...l.map((p) => Math.max(p[1], p[3]))) + 1.2;
    const cells = (m: number, take: (k: number) => void): void => { for (let z = z0 - m; z <= z1 + S + m; z += S) for (let x = x0 - m; x <= x1 + S + m; x += S) { const c = f.at(x, z); if (c >= 0) for (let k = c * M; k < (c + 1) * M; k++) take(k); } }, fresh = (): void => { this.world.set(this.plates); f.forget(x0, z0, x1, z1); cells(S, (k) => memo.fill(0, k * B, (k + 1) * B)); this.known.fill(0); };
    cells(0, (k) => { if (f.ok(k) && this.out(k) && this.open(k)) around.push(k); }); this.plates.push(...l); fresh();
    let lost = '', at = -1; for (const k of around) { const yard: number[] = []; if (!f.ok(k) || this.open(k, yard) || !yard.length) continue; const way = yard.find((a) => this.path[a]); if (way !== undefined || (yard.length > 8 && !sure)) { const a = way ?? k; lost = `${(yard.length * S * S).toFixed(1)} m² round (${P[a * 2].toFixed(1)}, ${Y[a].toFixed(1)}, ${P[a * 2 + 1].toFixed(1)})${way === undefined ? '' : ' with a footpath or a door'}`; at = k; break; } }
    if (lost) { this.plates.length -= l.length; fresh(); if (!sure && this.keep(at)) return 'again'; } return lost;
  }
}

/** The body goes a way, and where it gets no further it jumps, as anybody would. Does it stand in the end where the way is inside (from place `from` on), and not only in the opening before a plate? */
function follow(m: Motor, way: readonly Spot[], from: number, plates: readonly Plate[] = [], fast = 2.4): string {
  const near = plates.filter((p) => way.some((w) => off(p, w[0], w[2]) < 3)), inside = (): boolean => m.grounded && !near.some((p) => off(p, m.pos.x, m.pos.z) < 0.7) && way.some((w, i) => i >= from && Math.hypot(m.pos.x - w[0], m.pos.z - w[2]) < 0.6 && Math.abs(m.pos.y - w[1]) < 1);
  m.place(way[0][0], way[0][1], way[0][2], 0); let i = Math.min(1, way.length - 1), still = 0, jumped = 0;
  for (let t = 0; t < 800; t++) { const n = way[i], dx = n[0] - m.pos.x, dz = n[2] - m.pos.z, l = Math.hypot(dx, dz), x = m.pos.x, z = m.pos.z; if (l < 0.3 && i < way.length - 1) { i++; continue; } m.step({ x: dx / (l || 1), z: dz / (l || 1), speed: l > 0.1 ? fast : 0, face: null, high: true }); still = Math.hypot(m.pos.x - x, m.pos.z - z) < 0.004 && m.grounded ? still + 1 : 0; if (still === 20) { still = 0; if (l < 0.35 || ++jumped > 6) break; m.jump(); } if (t % 45 === 44 && inside()) return jumped ? 'jumping' : 'walking'; }
  return inside() ? (jumped ? 'jumping' : 'walking') : '';
}

/** What was done to a house: its plates, the ways through its holes with how the body took them before, sides that stand open and were left so, and what is left to say. */
export interface Sealed { slug: string; plates: Plate[]; /** How many of them stand at walls that are drawn. */ drawn: number; ways: { at: Spot[]; from: number; how: string }[]; sides: string[]; rounds: number; odd: string[]; ms: number }
export interface Tools { R: Real; world: Plated; shells: Shells; ways: Ways; sight: Sight }
export async function tools(R: Real): Promise<Tools> { return { R, world: new Plated(R.world), shells: await shellsOf(R), ways: await waysOf(R), sight: await sightOf(R) }; }
/** Houses on the ground one can walk on, the largest first. */
export async function houses(files: Files, where = ''): Promise<House[]> { const l = (await files.json<House[]>('buildings/buildings.json')).filter((h) => (!where || where.split(',').some((t) => h.slug.includes(t))) && h.bbox[3] > -595 && h.bbox[0] < 795 && h.bbox[5] > -935 && h.bbox[2] < 455).map((h) => ({ slug: h.slug, bbox: h.bbox })), size = (h: House): number => (h.bbox[3] - h.bbox[0]) * (h.bbox[5] - h.bbox[2]); if (!l.length) throw new Error(`no building called ${where}`); return l.sort((a, b) => size(b) - size(a)); }

export function sealHouse(T: Tools, h: House): Sealed {
  const t0 = performance.now(); T.world.set([]); const s = new Site(h.slug, h.bbox, T.world, T.shells, T.ways), { f } = s, m = new Motor(T.R.world), out: Sealed = { slug: h.slug, plates: s.plates, drawn: 0, ways: [], sides: [], rounds: 0, odd: [], ms: 0 }, given = new Set<string>(), spot = (k: number): Spot => [f.P[k * 2], f.Y[k], f.P[k * 2 + 1]]; let again = false;
  // a second plate at the same place helps nobody
  const lay = (g: Line): void => { const key = JSON.stringify([g.pts, g.low, g.high]); if (given.has(key)) return; let lost = s.put(s.build(g)); if (lost === 'again') again = true; if (!lost) given.add(key); if (!lost || lost === 'again') return; if (g.parts) return g.parts.forEach(lay); lost = s.put(s.build(g, false)); if (lost === 'again') again = true; else if (lost) { given.add(key); out.odd.push(`left open at (${g.pts[0][0].toFixed(1)}, ${g.y.toFixed(1)}, ${g.pts[0][1].toFixed(1)}), for a plate there would shut off ${lost}`); } };
  for (const p of s.drawn(T.sight)) { const lost = s.put([p], true); if (lost) out.odd.push(`a drawn wall can be walked through at (${p[0]}, ${(p[4] + 0.3).toFixed(1)}, ${p[1]}) to (${p[2]}, ${p[3]}), for a plate there would shut off ${lost}`); } out.drawn = s.plates.length;
  while (s.seeds.length) {
    const { steps, ways } = s.search(), n = s.plates.length, lines = s.lines(steps), across = (g: Line): Step[] => steps.filter(([b, a]) => { const c = Math.floor(b / f.M), d = Math.floor(a / f.M); return g.pts.some((p, j) => j > 0 && crosses([...g.pts[j - 1], ...p], f.x(c), f.z(c), f.x(d), f.z(d))); }), wide = lines.filter((g) => long(g) > WIDE && !g.fall && !s.hollow(across(g), T.sight)); // a terrace, a porch or a yard that the walls stand round on three sides, or a wall that was forgotten: no plate can tell
    out.sides = wide.map((g) => { const a = g.pts[0], b = g.pts[g.pts.length - 1]; return `${long(g).toFixed(0)} m from (${a[0].toFixed(1)}, ${g.y.toFixed(1)}, ${a[1].toFixed(1)}) to (${b[0].toFixed(1)}, ${b[1].toFixed(1)})${g.fall ? ', one falls' : ''}`; });
    const through = (w: readonly number[], g: Line): boolean => w.some((k, i) => { if (!i) return false; const c = Math.floor(w[i - 1] / f.M), d = Math.floor(k / f.M); return g.pts.some((p, j) => j > 0 && crosses([...g.pts[j - 1], ...p], f.x(c), f.z(c), f.x(d), f.z(d))); });
    if (!steps.length || ++out.rounds > 14) break;
    for (const w of ways) { const at = w.map(spot); if (!wide.some((g) => through(w, g)) && !out.ways.some((o) => Math.hypot(o.at[0][0] - at[0][0], o.at[0][1] - at[0][1], o.at[0][2] - at[0][2]) < 1)) { const from = w.findIndex((k) => f.inside(k)); if (from >= 0) out.ways.push({ at, from, how: follow(m, at, from) }); } }
    again = false; for (const g of lines) if (!wide.includes(g)) lay(g); if (s.plates.length === n && !again) break;
  }
  out.ms = performance.now() - t0; return out;
}

/** Set by hand: holes that the body only finds in a jump. Student Center: between the top of the wall by the road and the edge of the terrace, a fall of five metres into the hollow below. */
const HAND: Plate[] = [[58.72, -282.4, 58.96, -280.4, 7.7, 9.3, 'student-center']];

/** The plates of all houses: what two neighbours put up at the same hole becomes one. */
export function merge(l: readonly Sealed[]): Plate[] {
  const all = [...l.flatMap((h) => h.plates), ...HAND.filter((p) => l.some((h) => h.slug === p[6]))].sort((a, b) => Math.hypot(b[2] - b[0], b[3] - b[1]) - Math.hypot(a[2] - a[0], a[3] - a[1])), plates: Plate[] = [];
  for (const p of all) if (!plates.some((q) => q[6] !== p[6] && q[4] < p[4] + 0.4 && q[5] > p[5] - 0.4 && off(q, p[0], p[1]) < 0.3 && off(q, p[2], p[3]) < 0.3)) plates.push(p); return plates.sort((a, b) => (a[6] < b[6] ? -1 : a[6] > b[6] ? 1 : a[0] - b[0]));
}
/** The body tries every way of a house again with all plates up, at a walk and at a run. Where does it still get in? */
export function tryOut(T: Tools, plates: readonly Plate[], h: Sealed): Spot[] { T.world.set(plates); const m = new Motor(T.world); return h.ways.filter((w) => follow(m, w.at, w.from, plates) || follow(m, w.at, w.from, plates, 6.2)).map((w) => w.at[0]); }
/** What there is to say in the end; `open`: for every house the places where the body still gets in. */
export function report(l: readonly Sealed[], open: readonly Spot[][], plates: readonly Plate[]): Record<string, unknown> {
  const at = (p: Spot): string => `(${p.map((v) => v.toFixed(1)).join(', ')})`, rows: string[] = [], odd: string[] = [], sides: string[] = [], drawn: string[] = [], length = (l: readonly Plate[]): number => l.reduce((s, p) => s + Math.hypot(p[2] - p[0], p[3] - p[1]), 0); let holes = 0, body = 0, still = 0, metres = 0;
  l.forEach((h, i) => {
    for (const o of h.odd) odd.push(`${h.slug}: ${o}`); for (const o of h.sides) sides.push(`${h.slug}: ${o}`); if (h.drawn) { const l = h.plates.slice(0, h.drawn), m = length(l), p = [...l].sort((a, b) => length([b]) - length([a]))[0]; metres += m; drawn.push(`${m.toFixed(1).padStart(6)} m  ${h.slug}: ${h.drawn} plates, the longest from (${p[0]}, ${(p[4] + 0.3).toFixed(1)}, ${p[1]}) to (${p[2]}, ${p[3]})`); } if (!h.ways.length) return; const real = h.ways.filter((w) => w.how), len = length(h.plates.slice(h.drawn)); holes += h.ways.length; body += real.length; still += open[i].length;
    rows.push(`${h.slug}: ${h.plates.length - h.drawn} plates, ${len.toFixed(1)} m, ${h.rounds} rounds, ${(h.ms / 1000).toFixed(1)} s; ${h.ways.length} holes, the body gets in through ${real.length}${real.length ? `: ${real.map((w) => `${at(w.at[0])} ${w.how}`).join('; ')}` : ''}`); if (open[i].length) odd.push(`${h.slug}: STILL OPEN at ${open[i].map(at).join(', ')}`);
  });
  return { houses: l.length, withHoles: rows.length, plates: plates.length, holes, bodyGotIn: body, stillGetsIn: still, wallsThatAreDrawnButNotSolid: `${metres.toFixed(0)} m`, rows: rows.sort(), 'drawn walls without a solid, closed too': drawn.sort((a, b) => parseFloat(b) - parseFloat(a)), 'open sides, left as they are': sides.sort(), odd };
}
/** All in one go; tools/play/check.mjs shares the houses out among several threads. */
export async function seal(R: Real, where = ''): Promise<{ plates: Plate[]; report: Record<string, unknown> }> { const T = await tools(R), l = (await houses(R.files, where)).map((h) => sealHouse(T, h)), plates = merge(l); return { plates, report: report(l, l.map((h) => tryOut(T, plates, h)), plates) }; }
