/** Footpaths as a graph people can walk on (public/assets/world/nav.json). */
export interface NavFile { kinds: string[]; nodes: [number, number][]; edges: [number, number, number, number][] }

/** How readily people take a way of each kind, and how likely somebody is met on a metre of it. */
const TASTE: Record<string, [number, number]> = { footway: [1, 1], sidewalk: [0.55, 0.5], crossing: [0.7, 0.35], steps: [0.6, 0.15], path: [0.3, 0.35], plaza: [1.4, 2.6], road: [0.004, 0], indoor: [0, 0] };
export const CELL = 24; const wrap = (a: number): number => a - Math.PI * 2 * Math.round(a / (Math.PI * 2));

/** How readily somebody turns into a way that ends blindly, or at a door. */
const END = [1, 0.06, 0.55];

export class WalkGraph {
  readonly nx: Float32Array; readonly nz: Float32Array; readonly a: Int32Array; readonly b: Int32Array; readonly width: Float32Array; readonly len: Float32Array; readonly ux: Float32Array; readonly uz: Float32Array;
  readonly taste: Float32Array; readonly load: Float32Array; readonly road: Uint8Array; readonly steps: Uint8Array; readonly count: number; /** Nodes where a way ends at a door (2) or simply ends (1). */ readonly ends: Uint8Array; /** How much each way lacks people at the moment; 1 is neutral. Set by the planner, so that walkers go where they are missing. */ readonly pull: Float32Array;
  private first: Int32Array; private adj: Int32Array; readonly cells = new Map<number, number[]>();

  /** `quiet`: x, z, radius and what is left there of the usual number of people. `doors`: x, z of ends of ways at a building. */
  constructor(f: NavFile, quiet: readonly (readonly number[])[] = [], doors: readonly (readonly number[])[] = []) {
    const N = f.nodes.length, ed = f.edges.filter((e) => e[0] !== e[1] && f.kinds[e[3]] !== 'indoor'), E = (this.count = ed.length);
    this.nx = Float32Array.from(f.nodes, (n) => n[0]); this.nz = Float32Array.from(f.nodes, (n) => n[1]); this.a = Int32Array.from(ed, (e) => e[0]); this.b = Int32Array.from(ed, (e) => e[1]); this.width = Float32Array.from(ed, (e) => e[2]);
    this.len = new Float32Array(E); this.ux = new Float32Array(E); this.uz = new Float32Array(E); this.taste = new Float32Array(E); this.load = new Float32Array(E); this.road = new Uint8Array(E); this.steps = new Uint8Array(E); this.first = new Int32Array(N + 1); this.adj = new Int32Array(E * 2);
    const dens = new Map<number, number>(), kinds: string[] = [];
    for (let e = 0; e < E; e++) {
      const x0 = this.nx[this.a[e]], z0 = this.nz[this.a[e]], dx = this.nx[this.b[e]] - x0, dz = this.nz[this.b[e]] - z0, l = Math.max(0.01, Math.hypot(dx, dz)), k = (kinds[e] = f.kinds[ed[e][3]]); this.len[e] = l; this.ux[e] = dx / l; this.uz[e] = dz / l; this.taste[e] = TASTE[k]?.[0] ?? 0.3; this.road[e] = k === 'road' ? 1 : 0; this.steps[e] = k === 'steps' ? 1 : 0;
      this.first[this.a[e] + 1]++; this.first[this.b[e] + 1]++; const n = Math.max(1, Math.ceil(l / 10)); let last = NaN;
      for (let i = 0; i <= n; i++) { const c = this.cell(x0 + (dx * i) / n, z0 + (dz * i) / n); if (c === last) continue; last = c; const q = this.cells.get(c); if (!q) this.cells.set(c, [e]); else if (q[q.length - 1] !== e) q.push(e); if (k === 'footway' || k === 'plaza' || k === 'steps') dens.set(c, (dens.get(c) ?? 0) + (l / n) * (k === 'plaza' ? 3 : 1)); }
    }
    for (let i = 0; i < N; i++) this.first[i + 1] += this.first[i]; const at = this.first.slice(); for (let e = 0; e < E; e++) { this.adj[at[this.a[e]]++] = e; this.adj[at[this.b[e]]++] = e; }
    // The centre of campus is where footpaths are dense; neighbourhood streets get the odd passer-by.
    for (let e = 0; e < E; e++) {
      const x = (this.nx[this.a[e]] + this.nx[this.b[e]]) / 2, z = (this.nz[this.a[e]] + this.nz[this.b[e]]) / 2; let s = 0; for (let i = -2; i <= 2; i++) for (let j = -2; j <= 2; j++) s += (dens.get(this.cell(x + i * CELL, z + j * CELL)) ?? 0) / (1 + 0.5 * (i * i + j * j)); this.load[e] = (TASTE[kinds[e]]?.[1] ?? 0.2) * (0.05 + Math.min(1.6, s / 160)); for (const [qx, qz, r, k] of quiet) if (Math.hypot(qx - x, qz - z) < r) { this.load[e] *= k; this.taste[e] *= Math.max(0.1, k); }
    }
    this.pull = new Float32Array(E).fill(1); this.ends = new Uint8Array(N); for (let i = 0; i < N; i++) if (this.first[i + 1] - this.first[i] < 2) this.ends[i] = doors.some((d) => Math.abs(d[0] - this.nx[i]) + Math.abs(d[1] - this.nz[i]) < 0.6) ? 2 : 1;
  }
  cell(x: number, z: number): number { return (Math.floor(x / CELL) + 2048) * 4096 + Math.floor(z / CELL) + 2048; }
  end(e: number, dir: number): number { return dir > 0 ? this.b[e] : this.a[e]; }
  start(e: number, dir: number): number { return dir > 0 ? this.a[e] : this.b[e]; }

  /** The way on from the end of an edge: mostly straight, rarely back, roads only when there is nothing else. Returns ±(edge + 1). */
  next(e: number, dir: number, rnd: () => number): number {
    const n = this.end(e, dir), h = Math.atan2(this.ux[e] * dir, this.uz[e] * dir), i0 = this.first[n], i1 = this.first[n + 1]; let sum = 0, pick = 0;
    for (let i = i0; i < i1; i++) {
      const q = this.adj[i]; if (q === e) continue; const d = this.a[q] === n ? 1 : -1, turn = Math.abs(wrap(Math.atan2(this.ux[q] * d, this.uz[q] * d) - h)); const w = this.taste[q] * (turn < 0.5 ? 1 : turn < 1.9 ? 0.42 : 0.05) * (0.3 + this.load[q]) * (this.road[e] && !this.road[q] ? 30 : 1) * END[this.ends[this.end(q, d)]] * this.pull[q];
      sum += w; if (rnd() * sum < w) pick = d * (q + 1);
    }
    return pick || -dir * (e + 1);
  }
  /** A random place on one of the ways through a cell; busier ways more often. Edge and metres from its first node in `at`; false if there is none. */
  within(cell: number, rnd: () => number, at: { e: number; s: number }): boolean {
    const l = this.cells.get(cell); if (!l) return false; let sum = 0, e = -1; for (const q of l) if (!this.road[q]) { const w = this.load[q] * Math.min(this.len[q], CELL); sum += w; if (rnd() * sum < w) e = q; } if (e < 0) return false;
    for (let i = 0; i < 6; i++) { const s = rnd() * this.len[e]; if (this.cell(this.nx[this.a[e]] + this.ux[e] * s, this.nz[this.a[e]] + this.uz[e] * s) === cell) { at.e = e; at.s = s; return true; } } return false;
  }

  /**
   * Shortest pleasant way between two points: x, z pairs from the first to the second, kept a little right of the middle of each path. null when the paths do not connect.
   * A* over the nodes; roads and stairs count longer than they are.
   */
  route(x0: number, z0: number, x1: number, z1: number, reach = 90): Float32Array | null {
    const e0 = this.nearest(x0, z0, reach), e1 = this.nearest(x1, z1, reach); if (e0 < 0 || e1 < 0) return null; const on = (e: number, x: number, z: number): number => Math.max(0, Math.min(this.len[e], (x - this.nx[this.a[e]]) * this.ux[e] + (z - this.nz[this.a[e]]) * this.uz[e])), t0 = on(e0, x0, z0), t1 = on(e1, x1, z1);
    const N = this.nx.length, F = (this.far ??= new Float32Array(N)), from = (this.via ??= new Int32Array(N)), heap: number[] = [], key: number[] = []; F.fill(1e9); from.fill(-1); const cost = (e: number): number => (this.road[e] ? 2.6 : this.steps[e] ? 1.35 : 1), out: number[] = [x0, z0];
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
  nearest(x: number, z: number, reach = 30): number {
    let best = -1, bd = reach; const c = Math.ceil(reach / CELL);
    for (let i = -c; i <= c; i++) for (let j = -c; j <= c; j++) for (const e of this.cells.get(this.cell(x + i * CELL, z + j * CELL)) ?? []) { if (this.road[e]) continue; const x0 = this.nx[this.a[e]], z0 = this.nz[this.a[e]], t = Math.max(0, Math.min(this.len[e], (x - x0) * this.ux[e] + (z - z0) * this.uz[e])), d = Math.hypot(x0 + this.ux[e] * t - x, z0 + this.uz[e] * t - z); if (d < bd) { bd = d; best = e; } }
    return best;
  }
}
