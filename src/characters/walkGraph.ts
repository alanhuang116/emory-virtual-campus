/**
 * Where wheels can go (tools/characters/wheels.mjs): for each way of the graph two characters, the outermost places for the middle of a wheelchair in tenths of a metre right of the way's middle
 * for somebody who goes from its first node to its second; blanks: not at all. `ways` and `metres` tell whether this belongs to the same map.
 */
export interface Rolling { ways: number; metres: number; lanes: string }
/** Ways on a floor high over the ground that the map gives no heights for, such as the last metres from a bridge to a door (tools/characters/wheels.mjs): the way, then its heights as in NavFile. Without them somebody who appears there would stand below it. */
export interface Floors { ways: number; metres: number; at: number[][] }
/**
 * Where people go on stairs (tools/characters/stairs.mjs), for the ways that lead over steps: at equal distances from the first node to the second two characters, how far to the left and to the right of the way's middle there is room for a body and steps
 * for both feet, in tenths of a metre as in `Rolling`. `soft`: the same for level ways with a wall, a hedge, a post or a bench beside them, or on them. `shut`: ways on which there is no such place, along walls or over ledges.
 * `not`: from this way into that one there is a wall, anywhere on the campus.
 */
export interface Lanes { ways: number; metres: number; lanes: [number, string][]; soft?: [number, string][]; shut: number[]; not?: [number, number][] }

/** Footpaths as a graph people can walk on (public/assets/world/nav.json). */
export interface NavFile { kinds: string[]; nodes: [number, number][]; /** Two nodes, width, kind; on a bridge or a deck also the heights from the first node to the second, at equal distances. */ edges: [number, number, number, number, number[]?][] }

/** How readily people take a way of each kind, and how likely somebody is met on a metre of it. The last metres to a door are there for whoever is shown the way (`route`): the houses have no inside, so nobody of the crowd goes in or comes out. */
const TASTE: Record<string, [number, number]> = { footway: [1, 1], sidewalk: [0.55, 0.5], crossing: [0.7, 0.35], steps: [0.6, 0.15], path: [0.3, 0.35], plaza: [1.4, 2.6], road: [0.004, 0], indoor: [0, 0], door: [0, 0] };
export const CELL = 24; const wrap = (a: number): number => a - Math.PI * 2 * Math.round(a / (Math.PI * 2));

/** What is left of the usual number of people on a way that leads nowhere else. */
const BLIND = 0.3;
const cellOf = (x: number, z: number): number => (Math.floor(x / CELL) + 2048) * 4096 + Math.floor(z / CELL) + 2048;

/** Height at a part t (0 … 1) of a way with heights. */
const rise = (h: number[], t: number): number => { const k = t * (h.length - 1), i = Math.min(h.length - 2, Math.floor(k)); return h[i] + (h[i + 1] - h[i]) * (k - i); };
/** The heights of the piece from t0 to t1. */
const piece = (h: number[] | undefined, t0: number, t1: number): number[] | undefined => { if (!h || h.length < 2) return undefined; const n = Math.max(1, Math.ceil((t1 - t0) * (h.length - 1))); return Array.from({ length: n + 1 }, (_, i) => rise(h, t0 + ((t1 - t0) * i) / n)); };
/** The ways of the map together with those to doors, which the map does not know: `links` holds x, z pairs from a way to a door and, last, the width. A way is cut where one of them begins. */
function joined(f: NavFile, links: readonly (readonly number[])[]): NavFile {
  if (!links.length) return f; const N = f.nodes, nodes = N.slice(), edges: NavFile['edges'] = [], starts = new Map<number, number[]>(), on = links.map(() => ({ e: -1, t: 0, d: 1.5 })), cuts = new Map<number, number[]>(), room = 0.8;
  links.forEach((l, i) => { const c = cellOf(l[0], l[1]), q = starts.get(c); if (q) q.push(i); else starts.set(c, [i]); });
  f.edges.forEach(([a, b, , k], e) => {
    if (a === b || f.kinds[k] === 'indoor' || f.kinds[k] === 'road') return; const [x0, z0] = N[a], ex = N[b][0] - x0, ez = N[b][1] - z0, l2 = ex * ex + ez * ez || 1, c0 = Math.floor((Math.min(x0, N[b][0]) - 1.5) / CELL), c1 = Math.floor((Math.max(x0, N[b][0]) + 1.5) / CELL), d0 = Math.floor((Math.min(z0, N[b][1]) - 1.5) / CELL), d1 = Math.floor((Math.max(z0, N[b][1]) + 1.5) / CELL);
    for (let i = c0; i <= c1; i++) for (let j = d0; j <= d1; j++) for (const n of starts.get((i + 2048) * 4096 + j + 2048) ?? []) { const [x, z] = links[n], t = Math.min(1, Math.max(0, ((x - x0) * ex + (z - z0) * ez) / l2)), d = Math.hypot(x0 + ex * t - x, z0 + ez * t - z); if (d < on[n].d) { on[n].e = e; on[n].t = t; on[n].d = d; } }
  });
  on.forEach((o, i) => { if (o.e < 0) return; const q = cuts.get(o.e); if (q) q.push(i); else cuts.set(o.e, [i]); });
  const from = new Int32Array(links.length).fill(-1); f.edges.forEach((ed, e) => {
    const q = cuts.get(e); if (!q) { edges.push(ed); return; } const [a, b, w, k] = ed, l = Math.hypot(N[b][0] - N[a][0], N[b][1] - N[a][1]); let last = a, s = 0;
    for (const i of q.sort((i, j) => on[i].t - on[j].t)) { const t = on[i].t, r = t * l; if (l - r < room) { from[i] = b; continue; } if (r - s >= room) { nodes.push([N[a][0] + (N[b][0] - N[a][0]) * t, N[a][1] + (N[b][1] - N[a][1]) * t]); edges.push([last, nodes.length - 1, w, k, piece(ed[4], s / l, t)]); last = nodes.length - 1; s = r; } from[i] = last; }
    edges.push([last, b, w, k, piece(ed[4], s / l, 1)]);
  });
  links.forEach((l, i) => { let n = from[i]; if (n < 0) return; for (let j = 2; j + 1 < l.length; j += 2) { if (j + 3 < l.length && Math.hypot(l[j] - nodes[n][0], l[j + 1] - nodes[n][1]) < 0.3) continue; nodes.push([l[j], l[j + 1]]); edges.push([n, nodes.length - 1, l[l.length - 1], f.kinds.length]); n = nodes.length - 1; } });
  return { kinds: [...f.kinds, 'door'], nodes, edges };
}

export class WalkGraph {
  readonly nx: Float32Array; readonly nz: Float32Array; readonly a: Int32Array; readonly b: Int32Array; readonly width: Float32Array; readonly len: Float32Array; readonly ux: Float32Array; readonly uz: Float32Array;
  readonly taste: Float32Array; readonly load: Float32Array; readonly road: Uint8Array; readonly steps: Uint8Array; /** Over a street. */ readonly cross: Uint8Array; readonly count: number; /** Nodes where a way ends at a door (2) or simply ends (1). */ readonly ends: Uint8Array; /** How much each way lacks people at the moment; 1 is neutral. Set by the planner, so that walkers go where they are missing. */ readonly pull: Float32Array;
  private first: Int32Array; private adj: Int32Array; readonly cells = new Map<number, number[]>(); private readonly door: Uint8Array; /** Heights of the ways that lie on a deck, see NavFile. */ readonly decks = new Map<number, number[]>(); /** Ways that only lead to a door or to nothing, see `prune`: the direction back to where ways go on (1, −1); 0 for all others. */ readonly out: Int8Array;

  /** `quiet`: x, z, radius and what is left there of the usual number of people. `doors`: x, z of ends of ways at a building. `links`: ways to doors that are not on the map. */
  constructor(map: NavFile, quiet: readonly (readonly number[])[] = [], doors: readonly (readonly number[])[] = [], links: readonly (readonly number[])[] = []) {
    const f = joined(map, links), N = f.nodes.length, ed = f.edges.filter((e) => e[0] !== e[1] && f.kinds[e[3]] !== 'indoor'), E = (this.count = ed.length);
    this.nx = Float32Array.from(f.nodes, (n) => n[0]); this.nz = Float32Array.from(f.nodes, (n) => n[1]); this.a = Int32Array.from(ed, (e) => e[0]); this.b = Int32Array.from(ed, (e) => e[1]); this.width = Float32Array.from(ed, (e) => e[2]);
    this.len = new Float32Array(E); this.ux = new Float32Array(E); this.uz = new Float32Array(E); this.taste = new Float32Array(E); this.load = new Float32Array(E); this.road = new Uint8Array(E); this.steps = new Uint8Array(E); this.cross = new Uint8Array(E); this.first = new Int32Array(N + 1); this.adj = new Int32Array(E * 2);
    const dens = new Map<number, number>(), kinds: string[] = []; this.door = new Uint8Array(E);
    for (let e = 0; e < E; e++) {
      const x0 = this.nx[this.a[e]], z0 = this.nz[this.a[e]], dx = this.nx[this.b[e]] - x0, dz = this.nz[this.b[e]] - z0, l = Math.max(0.01, Math.hypot(dx, dz)), k = (kinds[e] = f.kinds[ed[e][3]]); this.len[e] = l; this.ux[e] = dx / l; this.uz[e] = dz / l; this.taste[e] = TASTE[k]?.[0] ?? 0.3; this.road[e] = k === 'road' ? 1 : 0; this.steps[e] = k === 'steps' ? 1 : 0; this.cross[e] = k === 'crossing' ? 1 : 0; this.door[e] = k === 'door' ? 1 : 0;
      this.first[this.a[e] + 1]++; this.first[this.b[e] + 1]++; const n = Math.max(1, Math.ceil(l / 10)); let last = NaN;
      for (let i = 0; i <= n; i++) { const c = this.cell(x0 + (dx * i) / n, z0 + (dz * i) / n); if (c === last) continue; last = c; const q = this.cells.get(c); if (!q) this.cells.set(c, [e]); else if (q[q.length - 1] !== e) q.push(e); if (k === 'footway' || k === 'plaza' || k === 'steps') dens.set(c, (dens.get(c) ?? 0) + (l / n) * (k === 'plaza' ? 3 : 1)); }
    }
    ed.forEach((q, e) => { if (q[4] && q[4].length > 1) this.decks.set(e, q[4]); }); for (let i = 0; i < N; i++) this.first[i + 1] += this.first[i]; const at = this.first.slice(); for (let e = 0; e < E; e++) { this.adj[at[this.a[e]]++] = e; this.adj[at[this.b[e]]++] = e; }
    // The centre of campus is where footpaths are dense; neighbourhood streets get the odd passer-by.
    for (let e = 0; e < E; e++) {
      const x = (this.nx[this.a[e]] + this.nx[this.b[e]]) / 2, z = (this.nz[this.a[e]] + this.nz[this.b[e]]) / 2; let s = 0; for (let i = -2; i <= 2; i++) for (let j = -2; j <= 2; j++) s += (dens.get(this.cell(x + i * CELL, z + j * CELL)) ?? 0) / (1 + 0.5 * (i * i + j * j)); this.load[e] = (TASTE[kinds[e]]?.[1] ?? 0.2) * (0.05 + Math.min(1.6, s / 160)); for (const [qx, qz, r, k] of quiet) if (Math.hypot(qx - x, qz - z) < r) { this.load[e] *= k; this.taste[e] *= Math.max(0.1, k); }
    }
    this.pull = new Float32Array(E).fill(1); this.ends = new Uint8Array(N); for (let i = 0; i < N; i++) if (this.first[i + 1] - this.first[i] < 2) this.ends[i] = doors.some((d) => Math.abs(d[0] - this.nx[i]) + Math.abs(d[1] - this.nz[i]) < 0.6) ? 2 : 1;
    this.out = new Int8Array(E);
  }
  /**
   * Finds the branches from which there is no way on but back: they end at a door, at a wall, somewhere in the grass, or in the middle of a street. Nobody turns into them, so nobody has to vanish or to turn on the spot at their end, and whoever is there comes out.
   * To be called when all ways are known (after `stairs`), and again when more of them were shut.
   */
  private readonly gone: number[] = []; prune(): void {
    const N = this.ends.length, E = this.count, left = new Int32Array(N), stack: number[] = [], gone = this.gone, on = (e: number): boolean => this.taste[e] > 0 && !this.out[e]; for (let e = 0; e < E; e++) if (on(e)) { left[this.a[e]]++; left[this.b[e]]++; } for (let n = 0; n < N; n++) if (left[n] === 1) stack.push(n);
    while (stack.length) { const n = stack.pop()!; if (left[n] !== 1) continue; for (let i = this.first[n]; i < this.first[n + 1]; i++) { const e = this.adj[i]; if (!on(e)) continue; const back = this.a[e] === n ? 1 : -1, m = this.end(e, back); this.out[e] = back; this.load[e] *= BLIND; left[n] = 0; gone.push(e); if (--left[m] === 1) stack.push(m); break; } }
    for (let i = gone.length - 1; i >= 0; i--) { const e = gone[i], n = this.start(e, this.out[e]); if (left[this.end(e, this.out[e])] > 0) left[n] = 1; else this.taste[e] = this.load[e] = 0; } // no way back either, but over a street: a piece of pavement on its own
  }
  cell(x: number, z: number): number { return cellOf(x, z); }
  private flat: Float32Array | null = null; /** Set by `lane`: metres right of the middle of a way, from … to. */ lo = 0; hi = 0;
  /** Was a list made for this very map? */
  private mine(r: { ways: number; metres: number }): boolean { let sum = 0; for (let e = 0; e < this.count; e++) sum += this.len[e]; return r.ways === this.count && Math.abs(r.metres - sum) <= 2; }
  /** Takes the heights the map does not know, unless they were measured on another one. */
  floors(r: Floors | undefined): void { if (!r) return; if (!this.mine(r)) { console.warn('people: the heights of ways belong to another map'); return; } for (const [e, ...h] of r.at) if (h.length > 1 && !this.decks.has(e)) this.decks.set(e, h); }
  /** Takes the list of ways for wheels, unless it was made for another map. */
  level(r: Rolling | undefined): void {
    const E = this.count; if (!r || r.lanes.length !== 2 * E || !this.mine(r)) { if (r) console.warn('people: the ways for wheelchairs belong to another map'); return; }
    const d = (this.flat = new Float32Array(2 * E)); for (let i = 0; i < 2 * E; i++) { const c = r.lanes.charCodeAt(i); d[i] = c > 34 ? (c - 80) / 10 : i & 1 ? -1e9 : 1e9; }
  }
  get rolling(): boolean { return this.flat !== null; }
  private readonly lanes = new Map<number, Float32Array>(); private readonly firm = new Set<number>(); private readonly walls = new Set<number>();
  /** Takes the lanes on stairs, unless they were made for another map. */
  stairs(r: Lanes | undefined): void {
    if (!r) return; if (!this.mine(r)) { console.warn('people: the lanes on stairs belong to another map'); return; } for (const [e, l] of [...r.lanes, ...(r.soft ?? [])]) this.lanes.set(e, Float32Array.from(l, (_, i) => (l.charCodeAt(i) - 80) / 10)); for (const [e] of r.lanes) this.firm.add(e);
    for (const [e, o] of r.not ?? []) this.walls.add(e * this.count + o); for (const e of r.shut) this.taste[e] = this.load[e] = 0; for (const e of r.shut) for (const n of [this.a[e], this.b[e]]) { let open = 0; for (let i = this.first[n]; i < this.first[n + 1]; i++) if (this.taste[this.adj[i]] > 0) open++; if (open < 2 && !this.ends[n]) this.ends[n] = 1; }
  }
  /** Do people keep to a lane on this way from its first step to its last, without cutting a corner? */ laned(e: number): boolean { return this.firm.has(e); }
  /** Is this way one with steps or walls, where people keep to a lane? Then `lo` and `hi` say how far from its middle they may be `s` metres after its beginning, for somebody who goes in direction `dir`. */
  aisle(e: number, dir: number, s: number): boolean {
    const d = this.lanes.get(e); if (!d) return false; const n = d.length / 2 - 1, t = Math.min(1, Math.max(0, s / this.len[e])), k = (dir > 0 ? t : 1 - t) * n, i = Math.min(n - 1, Math.floor(k)) * 2, f = k - i / 2, a = d[i] + (d[i + 2] - d[i]) * f, b = d[i + 1] + (d[i + 3] - d[i + 1]) * f; this.lo = dir > 0 ? a : -b; this.hi = dir > 0 ? b : -a; return true;
  }
  /** Width of a way there, as people have it who go along it. */
  room(e: number, dir: number, s: number): number { return this.aisle(e, dir, s) ? this.hi - this.lo + 0.6 : this.width[e]; }
  /** Can a wheelchair take this way? Then `lo` and `hi` say where on it, for somebody who goes in direction `dir`. */
  lane(e: number, dir: number): boolean { const d = this.flat; if (!d || d[2 * e] > d[2 * e + 1]) return false; this.lo = dir > 0 ? d[2 * e] : -d[2 * e + 1]; this.hi = dir > 0 ? d[2 * e + 1] : -d[2 * e]; return true; }
  /** Height of a way that lies on a deck, `s` metres after its beginning for somebody who goes in direction `dir`; undefined for all others, they lie on the ground. */
  deck(e: number, dir: number, s: number): number | undefined { const h = this.decks.get(e); if (!h) return undefined; const t = Math.min(1, Math.max(0, s / this.len[e])); return rise(h, dir > 0 ? t : 1 - t); }
  end(e: number, dir: number): number { return dir > 0 ? this.b[e] : this.a[e]; }
  start(e: number, dir: number): number { return dir > 0 ? this.a[e] : this.b[e]; }

  /** The way on from the end of an edge: mostly straight, rarely back, never into a branch that leads nowhere, roads only when there is nothing else; `not`: for a wheelchair, which cannot take every way, and none of these. Returns ±(edge + 1). */
  next(e: number, dir: number, rnd: () => number, not: readonly number[] | null = null): number {
    const n = this.end(e, dir), h = Math.atan2(this.ux[e] * dir, this.uz[e] * dir), i0 = this.first[n], i1 = this.first[n + 1]; let sum = 0, pick = 0;
    for (let i = i0; i < i1; i++) {
      const q = this.adj[i], d = this.a[q] === n ? 1 : -1; if (q === e || this.out[q] === -d || this.walls.has(e * this.count + q) || (not && (not.includes(q) || !this.lane(q, 1)))) continue; const turn = Math.abs(wrap(Math.atan2(this.ux[q] * d, this.uz[q] * d) - h)); const w = this.taste[q] * (turn < 0.5 ? 1 : turn < 1.9 ? 0.42 : 0.05) * (0.3 + this.load[q]) * (this.road[e] && !this.road[q] ? 30 : 1) * this.pull[q];
      sum += w; if (rnd() * sum < w) pick = d * (q + 1);
    }
    return pick || -dir * (e + 1);
  }
  /** A random place on one of the ways through a cell, but not where `not` says so; busier ways more often. Edge and metres from its first node in `at`; false if there is none. */
  within(cell: number, rnd: () => number, at: { e: number; s: number }, not?: (x: number, z: number) => boolean): boolean {
    const l = this.cells.get(cell); if (!l) return false; let sum = 0, e = -1; for (const q of l) if (!this.road[q]) { const w = this.load[q] * Math.min(this.len[q], CELL); sum += w; if (rnd() * sum < w) e = q; } if (e < 0) return false;
    for (let i = 0; i < 6; i++) { const s = rnd() * this.len[e], x = this.nx[this.a[e]] + this.ux[e] * s, z = this.nz[this.a[e]] + this.uz[e] * s; if (this.cell(x, z) === cell && !not?.(x, z)) { at.e = e; at.s = s; return true; } } return false;
  }

  /**
   * Shortest pleasant way between two points: x, z pairs from the first to the second, kept a little right of the middle of each path. null when the paths do not connect.
   * A* over the nodes; roads and stairs count longer than they are.
   */
  route(x0: number, z0: number, x1: number, z1: number, reach = 90): Float32Array | null {
    const e0 = this.nearest(x0, z0, reach), e1 = this.nearest(x1, z1, reach); if (e0 < 0 || e1 < 0) return null; const on = (e: number, x: number, z: number): number => Math.max(0, Math.min(this.len[e], (x - this.nx[this.a[e]]) * this.ux[e] + (z - this.nz[this.a[e]]) * this.uz[e])), t0 = on(e0, x0, z0), t1 = on(e1, x1, z1);
    const N = this.nx.length, F = (this.far ??= new Float32Array(N)), from = (this.via ??= new Int32Array(N)), heap: number[] = [], key: number[] = []; F.fill(1e9); from.fill(-1); const cost = (e: number): number => (this.road[e] ? 2.6 : this.steps[e] ? 1.35 : 1) * (this.taste[e] > 0 || this.door[e] || this.road[e] ? 1 : 6), out: number[] = [x0, z0];
    if (e0 !== e1) {
      const push = (n: number, d: number, by: number): void => { if (d >= F[n]) return; F[n] = d; from[n] = by; const k = d + Math.hypot(this.nx[n] - x1, this.nz[n] - z1); let i = heap.length; heap.push(n); key.push(k); while (i > 0) { const u = (i - 1) >> 1; if (key[u] <= k) break; heap[i] = heap[u]; key[i] = key[u]; i = u; } heap[i] = n; key[i] = k; };
      const pop = (): number => { const top = heap[0], n = heap.pop()!, k = key.pop()!; if (heap.length) { let i = 0; for (;;) { let c = 2 * i + 1; if (c >= heap.length) break; if (c + 1 < heap.length && key[c + 1] < key[c]) c++; if (key[c] >= k) break; heap[i] = heap[c]; key[i] = key[c]; i = c; } heap[i] = n; key[i] = k; } return top; };
      push(this.a[e0], t0 * cost(e0), e0); push(this.b[e0], (this.len[e0] - t0) * cost(e0), e0); const ga = this.a[e1], gb = this.b[e1]; let best = 1e9, last = -1, left = 60000;
      while (heap.length && left-- > 0) {
        const k = key[0], n = pop(); if (k > best + 1) break; const d = F[n]; if (n === ga && d + t1 * cost(e1) < best) { best = d + t1 * cost(e1); last = n; } if (n === gb && d + (this.len[e1] - t1) * cost(e1) < best) { best = d + (this.len[e1] - t1) * cost(e1); last = n; }
        for (let i = this.first[n]; i < this.first[n + 1]; i++) { const e = this.adj[i], m = this.a[e] === n ? this.b[e] : this.a[e]; push(m, d + this.len[e] * cost(e), e); }
      }
      if (last < 0) return null; const chain: number[] = []; for (let n = last, i = 0; i < N; i++) { chain.push(n); const e = from[n]; if (e === e0) break; n = this.a[e] === n ? this.b[e] : this.a[e]; } chain.reverse();
      let px = this.nx[this.a[e0]] + this.ux[e0] * t0, pz = this.nz[this.a[e0]] + this.uz[e0] * t0; const put = (x: number, z: number, w: number): void => { const dx = x - px, dz = z - pz, l = Math.hypot(dx, dz); if (l < 0.3) return; const o = Math.min(0.55, Math.max(0, w / 2 - 0.45)); out.push(px + (dx / l) * Math.min(0.4, l / 3) - (dz / l) * o, pz + (dz / l) * Math.min(0.4, l / 3) + (dx / l) * o, x - (dx / l) * Math.min(0.4, l / 3) - (dz / l) * o, z - (dz / l) * Math.min(0.4, l / 3) + (dx / l) * o); px = x; pz = z; };
      let was = e0; for (const n of chain) { put(this.nx[n], this.nz[n], this.width[from[n] >= 0 ? from[n] : was]); was = from[n]; } put(this.nx[this.a[e1]] + this.ux[e1] * t1, this.nz[this.a[e1]] + this.uz[e1] * t1, this.width[e1]);
    } else out.push(this.nx[this.a[e0]] + this.ux[e0] * t0, this.nz[this.a[e0]] + this.uz[e0] * t0, this.nx[this.a[e0]] + this.ux[e0] * t1, this.nz[this.a[e0]] + this.uz[e0] * t1);
    out.push(x1, z1); return Float32Array.from(out);
  }
  private far: Float32Array | null = null; private via: Int32Array | null = null;

  /** The closest walkable edge within reach, or −1. */
  nearest(x: number, z: number, reach = 30): number { let best = -1, bd = reach; this.around(x, z, reach, (e, d) => { if (d < bd) { bd = d; best = e; } }); return best; }
  /** Every walkable edge within reach (some more than once): how far away it is, and where it is nearest. */
  around(x: number, z: number, reach: number, f: (e: number, d: number, x: number, z: number) => void): void {
    const c = Math.ceil(reach / CELL); for (let i = -c; i <= c; i++) for (let j = -c; j <= c; j++) for (const e of this.cells.get(this.cell(x + i * CELL, z + j * CELL)) ?? []) {
      if (this.road[e]) continue; const x0 = this.nx[this.a[e]], z0 = this.nz[this.a[e]], t = Math.max(0, Math.min(this.len[e], (x - x0) * this.ux[e] + (z - z0) * this.uz[e])), X = x0 + this.ux[e] * t, Z = z0 + this.uz[e] * t, d = Math.hypot(X - x, Z - z); if (d < reach) f(e, d, X, Z); }
  }
}
