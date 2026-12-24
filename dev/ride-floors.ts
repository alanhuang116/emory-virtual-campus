// Do the shoes stand on what one sees? Wherever a visitor gets to, every 12.5 cm, this compares the height at which the feet are set down (the floor of src/world/query.ts and the treads of
// src/characters/treads.ts, exactly as src/characters/avatars.ts asks for them) with what is drawn there from near by: the tiles of the ground, the finest level of every building, and the props.
//   node tools/ground/floors.mjs [building or x0,z0,x1,z1] [--out file.json] [--props]
// Nothing is asked with rays: the triangles that look up are drawn into a map of heights, tile by tile, so the whole campus takes about a minute and a half, most of it to find out where one gets to.
// Not counted: strips narrower than 25 cm (the edges of steps and kerbs, joints, nosings), whatever is soft (plants, leaves; lawn and mulch hide some centimetres more), water, and places where a wall keeps the feet away.
import * as THREE from 'three';
import { Treads } from '../src/characters/treads.ts';
import { decodePage } from '../src/world/buildings/decode.ts';
import { CELL, ORIGIN, STEP } from '../src/world/buildings/format.ts';
import { isWater } from '../src/world/buildings/table.ts';
import materials from '../tools/buildings/materials.json';
import { ACROSS, BED, drawnGround, inOrder, KINDS, NORTH, POND, TILE as SIDE, WEST } from '../tools/ground/drawn.ts';
import { Felt, S } from './ride-felt.ts';
import { housesOf, namer, type Out } from './ride-real.ts';
import { shellsOf } from './ride-shell.ts';
import { soup, type Real } from './ride-world.ts';

/** Metres between two looks, looks along a tile, storeys at one place. */
const C = 0.125, N = SIDE / C, LEVELS = 3;
/** The figure looks for the ground of its feet this far over the place where it stands (src/characters/feet.ts); what is drawn up to this far over the shoes hides them. */
const REACH = 0.55, OVER = 0.5;
/** Centimetres nobody sees: the ground is drawn within 1.5 cm of what is measured (tools/ground/bake.ts); what grass and mulch hide besides; a floor up to this far over the shoes would cut through the body. */
export const SINK = 0.025, FLOAT = 0.04; const SOFTER = 0.025, WAIST = 1.5;
/** A body keeps this far from walls, and its feet are at most so far from its middle. */
const BODY = 0.32, FOOT = 0.2;
const LEAF = (materials as { id: number; name: string }[]).find((m) => m.name === 'leaf_green')!.id, SOFT = /^(flowers|tallgrass|leafpile|mulch|waterbag|bag$|cup$|books$|paper_loose|bottle|helmet|yardsign|banner|flag_|cyc_|bike)/;

/** Triangles that look up, sorted into the tiles they touch. `who`: what they belong to. */
class Sheet {
  private p: Float32Array = new Float32Array(9 << 16); private o: Int32Array = new Int32Array(1 << 16); n = 0; private start: Uint32Array | null = null; private list = new Uint32Array(0);
  add(ax: number, ay: number, az: number, bx: number, by: number, bz: number, cx: number, cy: number, cz: number, who: number): void {
    if (this.n * 9 === this.p.length) { const p = new Float32Array(this.p.length * 2), o = new Int32Array(this.o.length * 2); p.set(this.p); o.set(this.o); this.p = p; this.o = o; } const k = this.n * 9, p = this.p; p[k] = ax; p[k + 1] = ay; p[k + 2] = az; p[k + 3] = bx; p[k + 4] = by; p[k + 5] = bz; p[k + 6] = cx; p[k + 7] = cy; p[k + 8] = cz; this.o[this.n++] = who; this.start = null;
  }
  private span(i: number): [number, number, number, number] {
    const p = this.p, k = i * 9, f = (v: number, o: number): number => Math.max(0, Math.min(ACROSS - 1, Math.floor((v - o) / SIDE))); return [f(Math.min(p[k], p[k + 3], p[k + 6]), WEST), f(Math.max(p[k], p[k + 3], p[k + 6]), WEST), f(Math.min(p[k + 2], p[k + 5], p[k + 8]), NORTH), f(Math.max(p[k + 2], p[k + 5], p[k + 8]), NORTH)];
  }
  private sort(): void {
    const T = ACROSS, start = new Uint32Array(T * T + 1); for (let i = 0; i < this.n; i++) { const [a, b, c, d] = this.span(i); for (let z = c; z <= d; z++) for (let x = a; x <= b; x++) start[z * T + x + 1]++; } for (let i = 1; i < start.length; i++) start[i] += start[i - 1];
    const next = start.slice(); this.list = new Uint32Array(start[T * T]); for (let i = 0; i < this.n; i++) { const [a, b, c, d] = this.span(i); for (let z = c; z <= d; z++) for (let x = a; x <= b; x++) this.list[next[z * T + x]++] = i; } this.start = start;
  }
  /** Hands over every look on every triangle of a tile: number of the look, height, owner. */
  draw(tx: number, tz: number, put: (k: number, h: number, who: number) => void): void { if (!this.start) this.sort(); const t = tz * ACROSS + tx, s = this.start!; for (let j = s[t]; j < s[t + 1]; j++) { const i = this.list[j]; paint(this.p, i * 9, WEST + tx * SIDE, NORTH + tz * SIDE, this.o[i], put); } }
}
/** One triangle (nine numbers from `k` on) on the looks of the tile whose north-west corner is given. */
function paint(p: ArrayLike<number>, k: number, x0: number, z0: number, who: number, put: (k: number, h: number, who: number) => void): void {
  const ax = (p[k] - x0) / C - 0.5, az = (p[k + 2] - z0) / C - 0.5, bx = (p[k + 3] - x0) / C - 0.5, bz = (p[k + 5] - z0) / C - 0.5, cx = (p[k + 6] - x0) / C - 0.5, cz = (p[k + 8] - z0) / C - 0.5; let u0 = Math.ceil(Math.min(ax, bx, cx) - 1e-3), u1 = Math.floor(Math.max(ax, bx, cx) + 1e-3), v0 = Math.ceil(Math.min(az, bz, cz) - 1e-3), v1 = Math.floor(Math.max(az, bz, cz) + 1e-3); if (u0 < 0) u0 = 0; if (v0 < 0) v0 = 0; if (u1 >= N) u1 = N - 1; if (v1 >= N) v1 = N - 1; if (u0 > u1 || v0 > v1) return;
  const d = (bx - ax) * (cz - az) - (cx - ax) * (bz - az); if (Math.abs(d) < 1e-9) return; const ay = p[k + 1], uy = p[k + 4] - ay, vy = p[k + 7] - ay, e = -1e-3;
  for (let v = v0; v <= v1; v++) for (let u = u0; u <= u1; u++) { const a = ((u - ax) * (cz - az) - (cx - ax) * (v - az)) / d, b = ((bx - ax) * (v - az) - (u - ax) * (bz - az)) / d; if (a < e || b < e || a + b > 1 - e) continue; put(v * N + u, ay + uy * a + vy * b, who); }
}

/** What is drawn of the buildings from near by, as far as it looks up. Owners are numbers of the index; `names` finds the page of each. */
async function housesDrawn(R: Real): Promise<{ sheet: Sheet; names: string[] }> {
  type Index = { files: [string, number, ...number[]][]; buildings: number[][]; chunks: number[][] }; const ix = await R.files.json<Index>('buildings/index.json'), sheet = new Sheet(), best = new Int8Array(ix.buildings.length).fill(9), names = ix.buildings.map(() => ''), pages = new Map<number, number[][]>(), q = new Float64Array(9), x1 = WEST + ACROSS * SIDE, z1 = NORTH + ACROSS * SIDE;
  for (const c of ix.chunks) { const l = ix.files[c[0]][1]; if (l < 3) best[c[1]] = Math.min(best[c[1]], l); }
  for (const c of ix.chunks) { const b = ix.buildings[c[1]]; if (ix.files[c[0]][1] !== best[c[1]] || b[3] < WEST || b[0] > x1 || b[5] < NORTH || b[2] > z1) continue; names[c[1]] = ix.files[c[0]][0].replace('near/', ''); const l = pages.get(c[0]); if (l) l.push(c); else pages.set(c[0], [c]); }
  for (const [f, l] of pages) {
    const d = decodePage(await R.files.bytes(`buildings/${ix.files[f][0]}.bin.gz`));
    for (const [, who, first, a, b, c] of l) for (let i = first; i < first + a + b + c; i += 3) {
      const m = d.aEm![d.index[i] * 4]; if (m === LEAF) continue; const own = isWater(m) ? WET : who; // the leaves of planted beds are no floor, the soil under them is
      for (let k = 0; k < 3; k++) { const o = d.index[i + k] * 4, w = d.aPos[o + 3]; q[k * 3] = d.aPos[o] / STEP + (w & 31) * CELL + ORIGIN[0]; q[k * 3 + 1] = d.aPos[o + 1] / STEP + (w >> 10) * CELL + ORIGIN[1]; q[k * 3 + 2] = d.aPos[o + 2] / STEP + ((w >> 5) & 31) * CELL + ORIGIN[2]; }
      if (rises(q)) sheet.add(q[0], q[1], q[2], q[3], q[4], q[5], q[6], q[7], q[8], own);
    }
  }
  return { sheet, names };
}
/** Does its front look up, no steeper than 60 degrees? */
function rises(q: ArrayLike<number>, k = 0): boolean { const ax = q[k + 3] - q[k], ay = q[k + 4] - q[k + 1], az = q[k + 5] - q[k + 2], bx = q[k + 6] - q[k], by = q[k + 7] - q[k + 1], bz = q[k + 8] - q[k + 2], ny = az * bx - ax * bz; return ny > 1e-7 && ny > 0.5 * Math.hypot(ay * bz - az * by, ny, ax * by - ay * bx); }

/** The props from near by (src/world/props/material.ts puts them together in the same way); owners are types of the library. */
function propsDrawn(R: Real): Sheet {
  type Item = { type: number; x: number; y: number; z: number; heading: number; sx?: number; sy?: number; tilt?: [number, number]; round?: boolean }; const sheet = new Sheet(), V = R.lib.vert.image.data as Uint32Array, own = new Map<number, Float32Array>(), i16 = (v: number): number => (v << 16) >> 16;
  const shape = (t: number): Float32Array => { let s = own.get(t); if (s) return s; const l = R.lib.types[t].lod[0], out: number[] = []; for (const g of [0, 4]) for (let c = l[g] * R.lib.piece * 4, e = c + l[g + 1] * R.lib.piece * 4; c < e; c += 4) { const at = (n: number): number[] => { const o = (c + n) * 4; return [i16(V[o]) / 1000, (V[o] >> 16) / 1000, i16(V[o + 1]) / 1000]; }, [p, q, r, u] = [0, 1, 2, 3].map(at); out.push(...p, ...q, ...r, ...p, ...r, ...u); } s = new Float32Array(out); own.set(t, s); return s; };
  const q = new Float64Array(9); for (const p of R.things as Item[]) {
    if (SOFT.test(R.lib.types[p.type].n)) continue; const s = shape(p.type), a = (p.heading * Math.PI) / 180, c = Math.cos(a), n = Math.sin(a), sx = p.sx ?? 1, sy = p.sy ?? 1, sz = p.round ? sx : sy, [tx, tz] = p.tilt ?? [0, 0];
    for (let i = 0; i < s.length; i += 9) { for (let k = 0; k < 9; k += 3) { const x = s[i + k] * sx, z = s[i + k + 2] * sz; q[k] = p.x + c * x - n * z; q[k + 1] = p.y + s[i + k + 1] * sy + tx * x + tz * z; q[k + 2] = p.z + n * x + c * z; } if (rises(q)) sheet.add(q[0], q[1], q[2], q[3], q[4], q[5], q[6], q[7], q[8], -1000 - p.type); }
  } return sheet;
}

/** What carries (1 the ground's own steps, kerbs and decks, 2 the solids of the buildings) and what is drawn. Owners of what is drawn: number of a building, −100 − kind of ground, −1000 − type of a prop. */
interface Layers { walk: Sheet; houses: Sheet; things: Sheet | null; names: string[]; treads: Treads | null; ground(tx: number, tz: number, put: (k: number, h: number, who: number) => void): Promise<void> }
async function layers(R: Real, props = true): Promise<Layers> {
  const walk = new Sheet(); let who = 1; for (const path of ['ground/walk.bin.gz', 'buildings/colliders.bin.gz']) { await soup(R.files, path, (P, I) => { for (let i = 0; i < I.length; i += 3) { const a = I[i] * 3, b = I[i + 1] * 3, c = I[i + 2] * 3; walk.add(P[a], P[a + 1], P[a + 2], P[b], P[b + 1], P[b + 2], P[c], P[c + 1], P[c + 2], who); } }); who++; }
  const { sheet: houses, names } = await housesDrawn(R), tile = await drawnGround(R.files, R.world.terrain), q = new Float64Array(9);
  const ground: Layers['ground'] = async (tx, tz, put) => {
    const t = await tile(tx, tz); if (!t) return; const { pos: P, idx: I } = t; for (let i = 0; i < I.length; i += 3) { const kind = t.kind(I[i]); for (let k = 0; k < 3; k++) for (let c = 0; c < 3; c++) q[k * 3 + c] = P[I[i + k] * 3 + c]; if (rises(q)) paint(q, 0, WEST + tx * SIDE, NORTH + tz * SIDE, kind === POND ? WET : -100 - kind, put); }
  };
  return { walk, houses, things: props ? propsDrawn(R) : null, names, treads: Treads.from(await R.files.json('characters/treads.json').catch(() => null)), ground };
}
const called = (R: Real, names: string[]) => (w: number): string => (w === -2 ? 'nothing' : w === WET ? 'water' : w <= -1000 ? R.lib.types[-1000 - w].n : w <= -100 ? `ground:${KINDS[-100 - w]}` : names[w]);
/** Owner of water, which nobody stands on. */
const WET = -3;
/** What lawn and mulch hide besides. */
const soft = (w: number): number => (w === -100 || w === -100 - BED ? SOFTER : 0);

/** Everything that carries and everything that is drawn round a point, from above: for whoever repairs a place. */
export async function look(R: Real, x: number, z: number, half = 0): Promise<string[]> {
  const L = await layers(R), tx = Math.floor((x - WEST) / SIDE), tz = Math.floor((z - NORTH) / SIDE), what = called(R, L.names), out: string[] = [], X = WEST + tx * SIDE, Z = NORTH + tz * SIDE;
  const u0 = Math.floor((x - X) / C), v0 = Math.floor((z - Z) / C), at = new Map<number, [number, string][]>(); for (let v = v0 - half; v <= v0 + half; v++) for (let u = u0 - half; u <= u0 + half; u++) if (u >= 0 && v >= 0 && u < N && v < N) at.set(v * N + u, []); const put = (tag: (w: number) => string) => (k: number, h: number, w: number): void => { at.get(k)?.push([h, tag(w)]); };
  L.walk.draw(tx, tz, put((w) => `carries: ${w === 1 ? 'ground/walk' : 'collider'}`)); await L.ground(tx, tz, put(what)); L.houses.draw(tx, tz, put(what)); L.things?.draw(tx, tz, put(what));
  for (const [k, l] of at) { const px = X + ((k % N) + 0.5) * C, pz = Z + (Math.floor(k / N) + 0.5) * C, g = R.world.groundHeight(px, pz); l.push([g, 'carries: terrain']); const f = R.world.floorHeight(px, pz, g + 0.55), t = L.treads?.at(px, pz, f); if (t !== undefined && t !== f) l.push([t, 'carries: tread']); l.sort((a, b) => b[0] - a[0]); out.push(`(${px.toFixed(2)}, ${pz.toFixed(2)}) ${l.filter(([h]) => h > g - 3 && h < g + 9).map(([h, w]) => `${h.toFixed(3)} ${w}`).join(' | ')}`); }
  return out;
}

export interface Spot { /** 'inside': a floor is drawn between the knees and the chest, and nothing keeps him out of it. */ kind: 'sinks' | 'floats' | 'nothing' | 'inside'; /** Square metres. */ area: number; /** The middle one of all differences and the largest, metres. */ mid: number; most: number; /** A place in the middle of it, and how high the feet are there. */ x: number; y: number; z: number; size: [number, number]; /** What is drawn there, and what carries. */ drawn: string; walked: string; at: string }
const DOWN = new THREE.Vector3(0, -1, 0);
/** Every look that is wrong: tile, number, storey. */
export interface Bad { x: number; z: number; y: number; d: number; kind: number; drawn: number; walked: number }

export async function floors(R: Real, where = '', o: { props?: boolean; say?: (s: string) => void } = {}): Promise<{ spots: Spot[]; bad: Bad[]; looks: number; metres: number; stands: Out }> {
  const { world } = R, say = o.say ?? ((): void => {}), n4 = where.split(',').map(Number), all = !where, l = all || (n4.length === 4 && n4.every(Number.isFinite)) ? [] : (await housesOf(R)).filter((h) => where.split(',').some((t) => h.slug.includes(t))); if (!all && !l.length && n4.length !== 4) throw new Error(`no building called ${where}`);
  const [x0, z0, x1, z1] = all ? [-599.5, -939.5, 799.5, 459.5] : l.length ? [Math.max(-599.5, Math.min(...l.map((h) => h.bbox[0])) - 15), Math.max(-939.5, Math.min(...l.map((h) => h.bbox[2])) - 15), Math.min(799.5, Math.max(...l.map((h) => h.bbox[3])) + 15), Math.min(459.5, Math.max(...l.map((h) => h.bbox[5])) + 15)] : n4;
  // ---- where he gets to: from the Quad, or from the ground at the edge of the box (of a plain box: from 40 m further out, so that stairs near by count)
  const pad = all || l.length ? 0 : 40, f = new Felt(world, await shellsOf(R), Math.max(-599.5, x0 - pad), Math.max(-939.5, z0 - pad), Math.min(799.5, x1 + pad), Math.min(459.5, z1 + pad), 3), M = f.M, there = new Uint8Array(f.N * M), todo = new Int32Array(f.N * M); let n = 0; const begin = (k: number): void => { if (f.ok(k) && !there[k]) { there[k] = 1; todo[n++] = k; } };
  if (all) begin(f.at(-60, 30) * M); else for (let c = 0; c < f.N; c++) if (f.edge(c)) for (let k = c * M; k < (c + 1) * M; k++) if (f.ok(k) && !f.inside(k) && (!pad || Math.abs(f.Y[k] - world.groundHeight(f.P[k * 2], f.P[k * 2 + 1])) < 0.6)) begin(k);
  /** Would he have to get under another floor to fall there? Then he bumps into it, or lands on it. */
  const under = (a: number, b: number, q: number): boolean => { if (f.Y[b] > f.Y[a] - 0.5) return false; for (let u = q * M; u < (q + 1) * M; u++) if (u !== b && f.Y[u] > f.Y[b] + 0.3 && f.Y[u] < f.Y[a] + 1.6) return true; return false; };
  for (let h = 0; h < n; h++) { const a = todo[h], c = Math.floor(a / M); for (let s = 0; s < 4; s++) { const q = f.next(c, s); if (q >= 0) for (let b = q * M; b < (q + 1) * M; b++) if (!there[b] && f.ok(b) && f.pass(a, b) && !under(a, b, q)) { there[b] = 1; todo[n++] = b; } } }
  if (pad) { let m = 0; for (let h = 0; h < n; h++) { const x = f.P[todo[h] * 2], z = f.P[todo[h] * 2 + 1]; if (x >= x0 && x < x1 && z >= z0 && z < z1) todo[m++] = todo[h]; } n = m; } say(`${n} places`);
  const places: number[][] = Array.from({ length: ACROSS * ACROSS }, () => []); for (let h = 0; h < n; h++) { const k = todo[h], x = f.P[k * 2], z = f.P[k * 2 + 1], a = Math.floor((x - 0.3 - WEST) / SIDE), b = Math.floor((x + 0.3 - WEST) / SIDE), c = Math.floor((z - 0.3 - NORTH) / SIDE), d = Math.floor((z + 0.3 - NORTH) / SIDE); for (let j = c; j <= d; j++) for (let i = a; i <= b; i++) if (i >= 0 && j >= 0 && i < ACROSS && j < ACROSS) places[j * ACROSS + i].push(k); }
  const { walk, houses, things, names, treads, ground } = await layers(R, o.props !== false); say(`${houses.n} triangles of buildings, ${things?.n ?? 0} of props, ${walk.n} that carry`);
  // ---- tile by tile
  const K = N * N * LEVELS, base = new Float32Array(K), near = new Float32Array(K), T = new Float32Array(K), up = new Float32Array(K), low = new Float32Array(K), mid = new Float32Array(K), upBy = new Int32Array(K), lowBy = new Int32Array(K), midBy = new Int32Array(K), by = new Uint8Array(K), bad: Bad[] = [], v = new THREE.Vector3(); let looks = 0, atop = 0; const wet = new Uint8Array(K); const low1: { x: number; y: number; z: number; d: number }[] = []; let stood = 0;
  for (const [tx, tz] of inOrder()) {
    const t = tz * ACROSS + tx, X = WEST + tx * SIDE, Z = NORTH + tz * SIDE; if (!places[t].length) continue; base.fill(NaN); near.fill(1e9); up.fill(-1e9); low.fill(-1e9); mid.fill(-1e9); T.fill(-1e9); by.fill(0); wet.fill(0);
    // where a foot may be, and from which height it looks for the ground: the nearest place of every storey
    for (const k of places[t]) {
      const px = f.P[k * 2], pz = f.P[k * 2 + 1], y = f.Y[k], u0 = Math.max(0, Math.ceil((px - 0.3 - X) / C - 0.5)), u1 = Math.min(N - 1, Math.floor((px + 0.3 - X) / C - 0.5)), v0 = Math.max(0, Math.ceil((pz - 0.3 - Z) / C - 0.5)), v1 = Math.min(N - 1, Math.floor((pz + 0.3 - Z) / C - 0.5));
      for (let q = v0; q <= v1; q++) for (let p = u0; p <= u1; p++) { const d = Math.hypot(X + (p + 0.5) * C - px, Z + (q + 0.5) * C - pz), i = (q * N + p) * LEVELS; let s = 0; while (s < LEVELS && base[i + s] === base[i + s] && Math.abs(base[i + s] - y) > 0.9) s++; if (s < LEVELS && d < near[i + s]) { near[i + s] = d; base[i + s] = y; } }
    }
    for (let q = 0; q < N; q++) for (let p = 0; p < N; p++) { const i = (q * N + p) * LEVELS; if (base[i] !== base[i]) continue; const g = world.groundHeight(X + (p + 0.5) * C, Z + (q + 0.5) * C); for (let s = 0; s < LEVELS && base[i + s] === base[i + s]; s++) { looks++; T[i + s] = g <= base[i + s] + REACH ? g : -1e9; } }
    walk.draw(tx, tz, (k, h, w) => { for (let i = k * LEVELS, e = i + LEVELS; i < e && base[i] === base[i]; i++) if (h <= base[i] + REACH && h > T[i]) { T[i] = h; by[i] = w; } });
    if (treads) for (let i = 0; i < K; i++) if (by[i]) { const k = Math.floor(i / LEVELS), h = treads.at(X + ((k % N) + 0.5) * C, Z + (Math.floor(k / N) + 0.5) * C, T[i]); if (h !== T[i]) { T[i] = h; by[i] = 3; } }
    // whoever has climbed a bench, a car or a wall stands on what stops the others (`onto` in src/world/query.ts)
    for (let i = 0; i < K; i++) if (base[i] === base[i] && base[i] - T[i] > 0.25) { const k = Math.floor(i / LEVELS), h = world.raycast(v.set(X + ((k % N) + 0.5) * C, base[i] + REACH, Z + (Math.floor(k / N) + 0.5) * C), DOWN, 0.9); if (h && h.surface !== 'wood' && Math.abs(h.normal.y) > 0.7) { T[i] = h.point.y; by[i] = 4; atop++; } }
    const put = (k: number, h: number, w: number): void => { for (let i = k * LEVELS, e = i + LEVELS; i < e && base[i] === base[i]; i++) { const d = h - T[i]; if (w === WET) { if (Math.abs(d) < 1.5) wet[i] = 1; continue; } if (d > SINK + soft(w)) { if (d <= OVER) { if (h > up[i]) { up[i] = h; upBy[i] = w; } } else if (d < WAIST && h > mid[i]) { mid[i] = h; midBy[i] = w; } } else if (h > low[i]) { low[i] = h; lowBy[i] = w; } } };
    await ground(tx, tz, put); houses.draw(tx, tz, put); things?.draw(tx, tz, put);
    // ---- the wrong ones: at least two looks wide and deep, and where a foot can be
    const flag = new Uint8Array(K); for (let i = 0; i < K; i++) if (base[i] === base[i] && T[i] > -1e8 && !wet[i]) flag[i] = up[i] > -1e8 ? 1 : mid[i] > -1e8 ? 4 : T[i] - low[i] > OVER ? 3 : T[i] - low[i] > FLOAT ? 2 : 0;
    const same = (k: number, i: number): boolean => { for (let s = 0; s < LEVELS; s++) if (flag[k * LEVELS + s] === flag[i] && Math.abs(T[k * LEVELS + s] - T[i]) < 0.35) return true; return false; };
    for (let i = 0; i < K; i++) {
      if (!flag[i]) continue; const k = Math.floor(i / LEVELS), p = k % N, q = Math.floor(k / N); let wide = false; for (const a of [0, -1]) for (const b of [0, -1]) if (!wide) { let ok = true; for (const c of [0, 1]) for (const d of [0, 1]) { const u = p + a + c, w = q + b + d; if (u < 0 || w < 0 || u >= N || w >= N) continue; if (!same(w * N + u, i)) ok = false; } wide = ok; } if (!wide) continue;
      const x = X + (p + 0.5) * C, z = Z + (q + 0.5) * C; v.set(x, base[i], z); world.resolveCapsule(v, BODY, 1.75); if (Math.hypot(v.x - x, v.z - z) > FOOT) continue; if (f.around(x, base[i], z) > 0.6) continue;
      bad.push({ x, z, y: T[i], d: flag[i] === 1 ? up[i] - T[i] : flag[i] === 4 ? mid[i] - T[i] : flag[i] === 2 ? T[i] - low[i] : low[i] > T[i] - 9 ? T[i] - low[i] : 9, kind: flag[i], drawn: flag[i] === 1 ? upBy[i] : flag[i] === 4 ? midBy[i] : flag[i] === 2 ? lowBy[i] : -2, walked: by[i] });
    }
    // ---- bodies on something the feet know nothing of: the top of a bench, a wall
    for (const k of places[t]) { const px = f.P[k * 2], pz = f.P[k * 2 + 1]; if (px < X || pz < Z || px >= X + SIDE || pz >= Z + SIDE) continue; stood++; const h = world.floorHeight(px, pz, f.Y[k] + REACH); if (f.Y[k] - h > 0.08) low1.push({ x: px, y: f.Y[k], z: pz, d: f.Y[k] - h }); }
  }
  say(`${looks} looks, ${bad.length} wrong; ${atop} on the tops of benches, cars and walls`);
  // ---- together what lies together
  const at = await namer(R), cell = new Map<string, number[]>(), key = (x: number, z: number): string => `${Math.floor(x / C)},${Math.floor(z / C)}`; bad.forEach((b, i) => { const k = key(b.x, b.z), l1 = cell.get(k); if (l1) l1.push(i); else cell.set(k, [i]); });
  const what = called(R, names), WALKED = ['terrain', 'ground/walk', 'collider', 'tread', 'top of a solid'], seen = new Uint8Array(bad.length), spots: Spot[] = [];
  for (let i = 0; i < bad.length; i++) {
    if (seen[i]) continue; const g = [i]; seen[i] = 1; for (let h = 0; h < g.length; h++) { const b = bad[g[h]]; for (let a = -1; a <= 1; a++) for (let c = -1; c <= 1; c++) for (const j of cell.get(key(b.x + a * C, b.z + c * C)) ?? []) if (!seen[j] && bad[j].kind === b.kind && (bad[j].drawn === b.drawn || (b.kind !== 1 && b.kind !== 4)) && Math.abs(bad[j].y - b.y) < 0.4) { seen[j] = 1; g.push(j); } }
    const L = g.map((j) => bad[j]), ds = L.map((b) => b.d).sort((a, b) => a - b), mx = L.reduce((s, b) => s + b.x, 0) / L.length, mz = L.reduce((s, b) => s + b.z, 0) / L.length, m = L.reduce((a, b) => (Math.hypot(b.x - mx, b.z - mz) < Math.hypot(a.x - mx, a.z - mz) ? b : a)), xs = L.map((b) => b.x), zs = L.map((b) => b.z), often = (q: (b: Bad) => number): number => { const c = new Map<number, number>(); for (const b of L) c.set(q(b), (c.get(q(b)) ?? 0) + 1); return [...c].sort((a, b) => b[1] - a[1])[0][0]; };
    let a0 = Infinity, a1 = -Infinity, b0 = Infinity, b1 = -Infinity; for (const x of xs) { a0 = Math.min(a0, x); a1 = Math.max(a1, x); } for (const z of zs) { b0 = Math.min(b0, z); b1 = Math.max(b1, z); }
    spots.push({ kind: (['', 'sinks', 'floats', 'nothing', 'inside'] as const)[L[0].kind] as Spot['kind'], area: L.length * C * C, mid: ds[ds.length >> 1], most: ds[ds.length - 1], x: m.x, y: m.y, z: m.z, size: [a1 - a0 + C, b1 - b0 + C], drawn: what(often((b) => b.drawn)), walked: WALKED[often((b) => b.walked)], at: at(m.x, m.z) });
  }
  spots.sort((a, b) => b.area * Math.min(b.mid, 0.3) - a.area * Math.min(a.mid, 0.3)); const hist = new Map<string, number>(); for (const b of low1) { const k = at(b.x, b.z); hist.set(k, (hist.get(k) ?? 0) + 1); }
  return { spots, bad, looks, metres: n * S * S, stands: { places: stood, feetTooLow: low1.length, where: [...hist].sort((a, b) => b[1] - a[1]).slice(0, 12).map(([k, c]) => `${k}: ${c}`), some: low1.filter((_, i) => i % Math.max(1, Math.floor(low1.length / 25)) === 0).map((b) => `(${b.x.toFixed(2)}, ${b.y.toFixed(2)}, ${b.z.toFixed(2)}) ${b.d.toFixed(2)}`) } };
}
