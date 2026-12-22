/** The walkway graph: nearest point, shortest walk, walk without steps. World units (x east, z south). */
export interface NavFile { kinds: string[]; nodes: [number, number][]; edges: [number, number, number, number][] }
export interface Path {
  /** x, z pairs from start to goal. */
  points: Float32Array; length: number; /** Separate stretches of steps along the way. */ steps: number;
  /** The start or goal had to leave the network by this many metres. */ off: number;
}
/** How far a door may stand from the nearest walkway for the last steps to be shown, metres. */
export const DOOR = 25;
interface Snap { edge: number; t: number; x: number; z: number; d: number }

/** How much longer a metre feels: walkways first, car lanes only when there is nothing better. */
const COST: Record<string, number> = { footway: 1, sidewalk: 1, crossing: 1.05, steps: 1.25, path: 1.05, plaza: 1, road: 1.45 };

export class WalkGraph {
  /** The last stretch from the walkway to a door, round walls and rails: the corners in between as x, z pairs. ui.ts sets it. */
  tail: ((x0: number, z0: number, x1: number, z1: number) => readonly number[] | null) | null = null;
  readonly x: Float32Array; readonly z: Float32Array;
  private a: Uint16Array | Uint32Array; private b: Uint16Array | Uint32Array; private kind: Uint8Array; private len: Float32Array; private cost: Float32Array;
  private first: Uint32Array; private next: Int32Array; private to: Uint32Array; private via: Uint32Array; private isStep: Uint8Array; private comp: [Int32Array, Int32Array];
  private grid = new Map<number, number[]>(); private g: Float64Array; private from: Int32Array; private fromEdge: Int32Array; private seen: Uint32Array; private pass = 0;

  constructor(file: NavFile) {
    // Rooms are not modelled, so a way that OSM draws through a building's inside cannot be walked here.
    const f = { ...file, edges: file.edges.filter((e) => file.kinds[e[3]] !== 'indoor') }, n = f.nodes.length, m = f.edges.length, U = Uint32Array; this.x = new Float32Array(n + 2); this.z = new Float32Array(n + 2); f.nodes.forEach(([x, z], i) => { this.x[i] = x; this.z[i] = z; });
    this.a = new U(m); this.b = new U(m); this.kind = new Uint8Array(m); this.len = new Float32Array(m); this.cost = new Float32Array(m); this.isStep = new Uint8Array(m);
    f.edges.forEach(([a, b, , k], i) => { this.a[i] = a; this.b[i] = b; this.kind[i] = k; const l = Math.hypot(this.x[a] - this.x[b], this.z[a] - this.z[b]), name = f.kinds[k] ?? 'footway'; this.len[i] = l; this.cost[i] = l * (COST[name] ?? 1.1); this.isStep[i] = name === 'steps' ? 1 : 0; });
    // Linked adjacency in flat arrays.
    this.first = new U(n + 2).fill(0xffffffff); this.next = new Int32Array(m * 2); this.to = new U(m * 2); this.via = new U(m * 2); let c = 0;
    const link = (p: number, q: number, e: number) => { this.to[c] = q; this.via[c] = e; this.next[c] = this.first[p] === 0xffffffff ? -1 : this.first[p]; this.first[p] = c++; };
    for (let i = 0; i < m; i++) { link(this.a[i], this.b[i], i); link(this.b[i], this.a[i], i); }
    this.g = new Float64Array(n + 2); this.from = new Int32Array(n + 2); this.fromEdge = new Int32Array(n + 2); this.seen = new U(n + 2); this.comp = [this.components(false, n), this.components(true, n)];
    const C = 24; for (let i = 0; i < m; i++) { const p = this.a[i], q = this.b[i], x0 = Math.floor(Math.min(this.x[p], this.x[q]) / C), x1 = Math.floor(Math.max(this.x[p], this.x[q]) / C), z0 = Math.floor(Math.min(this.z[p], this.z[q]) / C), z1 = Math.floor(Math.max(this.z[p], this.z[q]) / C); for (let u = x0; u <= x1; u++) for (let v = z0; v <= z1; v++) { const k = u * 4096 + v, l = this.grid.get(k); if (l) l.push(i); else this.grid.set(k, [i]); } }
  }
  /** Labels each node with its connected part (without steps if asked); the largest part is 0. */
  private components(noSteps: boolean, n: number): Int32Array {
    const id = new Int32Array(n + 2).fill(-1), size: number[] = [], stack: number[] = [];
    for (let i = 0; i < n; i++) { if (id[i] >= 0) continue; const c = size.length; let k = 0; stack.push(i); id[i] = c; while (stack.length) { const u = stack.pop()!; k++; for (let e = this.first[u] === 0xffffffff ? -1 : this.first[u]; e >= 0; e = this.next[e]) { if (noSteps && this.isStep[this.via[e]]) continue; const v = this.to[e]; if (id[v] < 0) { id[v] = c; stack.push(v); } } } size.push(k); }
    const big = size.indexOf(Math.max(...size)); for (let i = 0; i < n; i++) id[i] = id[i] === big ? 0 : id[i] + 1; return id;
  }
  /** Nearest point on a walkway of the main network, up to 150 m away. */
  snap(x: number, z: number, noSteps = false): Snap | null {
    const C = 24, u = Math.floor(x / C), v = Math.floor(z / C), comp = this.comp[noSteps ? 1 : 0]; let best: Snap | null = null;
    for (let r = 0; r <= 7; r++) {
      if (best && best.d < (r - 1) * C) break;
      for (let i = -r; i <= r; i++) for (let j = -r; j <= r; j++) {
        if (Math.max(Math.abs(i), Math.abs(j)) !== r) continue; const l = this.grid.get((u + i) * 4096 + v + j); if (!l) continue;
        for (const e of l) {
          if (comp[this.a[e]] !== 0 || comp[this.b[e]] !== 0 || (noSteps && this.isStep[e])) continue; const ax = this.x[this.a[e]], az = this.z[this.a[e]], dx = this.x[this.b[e]] - ax, dz = this.z[this.b[e]] - az, q = dx * dx + dz * dz, t = q ? Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / q)) : 0;
          const px = ax + dx * t, pz = az + dz * t, d = Math.hypot(px - x, pz - z); if (!best || d < best.d) best = { edge: e, t, x: px, z: pz, d };
        }
      }
    }
    return best;
  }
  /** Points about every 2 m on walkways (not car lanes) within `r` metres. */
  near(x: number, z: number, r: number, fn: (x: number, z: number) => void): void {
    const C = 24, done = new Set<number>();
    for (let u = Math.floor((x - r) / C); u <= Math.floor((x + r) / C); u++) for (let v = Math.floor((z - r) / C); v <= Math.floor((z + r) / C); v++) for (const e of this.grid.get(u * 4096 + v) ?? []) {
      if (done.has(e) || this.isStep[e] || this.cost[e] > this.len[e] * 1.3) continue; done.add(e); const ax = this.x[this.a[e]], az = this.z[this.a[e]], bx = this.x[this.b[e]], bz = this.z[this.b[e]], n = Math.max(1, Math.round(this.len[e] / 2));
      for (let i = 0; i <= n; i++) { const px = ax + ((bx - ax) * i) / n, pz = az + ((bz - az) * i) / n; if (Math.hypot(px - x, pz - z) <= r) fn(px, pz); }
    }
  }
  /** Every stretch one can reach without a step, and the steps themselves, as x0, z0, x1, z1. */
  network(): { free: number[]; steps: number[] } { const free: number[] = [], steps: number[] = [], c = this.comp[1]; for (let e = 0; e < this.a.length; e++) { const a = this.a[e], b = this.b[e], q = [this.x[a], this.z[a], this.x[b], this.z[b]]; if (this.isStep[e]) steps.push(...q); else if (c[a] === 0 && c[b] === 0 && this.cost[e] < this.len[e] * 1.3) free.push(...q); } return { free, steps }; }
  /** A* with walking comfort as cost. Returns null when the two ends are not connected. The way ends on the walkway nearest to the goal, or at the goal itself when that lies within `reach` metres of it. */
  route(x0: number, z0: number, x1: number, z1: number, noSteps = false, reach = 0): Path | null {
    const s = this.snap(x0, z0, noSteps), t = this.snap(x1, z1, noSteps); if (!s || !t) return null; const off = Math.max(s.d, t.d);
    const done = (p: number[], steps: number): Path => { const q = simplify(t.d > 0.4 && t.d <= reach ? [x0, z0, ...p, ...(this.tail?.(t.x, t.z, x1, z1) ?? []), x1, z1] : [x0, z0, ...p]); let l = 0; for (let i = 2; i < q.length; i += 2) l += Math.hypot(q[i] - q[i - 2], q[i + 1] - q[i - 1]); return { points: Float32Array.from(q), length: l, steps, off }; };
    if (s.edge === t.edge) return done([s.x, s.z, t.x, t.z], this.isStep[s.edge]);
    const { a, b, cost, g, seen, from, fromEdge, first, next, to, via } = this, pass = ++this.pass, heap: number[] = [], hv: number[] = [];
    const push = (n: number, f: number) => { let i = heap.length; heap.push(n); hv.push(f); while (i) { const p = (i - 1) >> 1; if (hv[p] <= hv[i]) break; [heap[p], heap[i]] = [heap[i], heap[p]]; [hv[p], hv[i]] = [hv[i], hv[p]]; i = p; } };
    const pop = () => { const n = heap[0], l = heap.length - 1; heap[0] = heap[l]; hv[0] = hv[l]; heap.pop(); hv.pop(); let i = 0; for (;;) { const c = 2 * i + 1; if (c >= l) break; const m = c + 1 < l && hv[c + 1] < hv[c] ? c + 1 : c; if (hv[i] <= hv[m]) break; [heap[m], heap[i]] = [heap[i], heap[m]]; [hv[m], hv[i]] = [hv[i], hv[m]]; i = m; } return n; };
    const H = (n: number) => Math.hypot(this.x[n] - t.x, this.z[n] - t.z); const relax = (n: number, v: number, p: number, e: number) => { if (seen[n] === pass && g[n] <= v) return; seen[n] = pass; g[n] = v; from[n] = p; fromEdge[n] = e; push(n, v + H(n)); };
    relax(a[s.edge], cost[s.edge] * s.t, -1, s.edge); relax(b[s.edge], cost[s.edge] * (1 - s.t), -1, s.edge);
    const ta = a[t.edge], tb = b[t.edge]; let best = Infinity, end = -1;
    while (heap.length) {
      const f = hv[0], n = pop(); if (f >= best) break; const v = g[n]; if (f > v + H(n) + 1e-6) continue;
      if (n === ta && v + cost[t.edge] * t.t < best) { best = v + cost[t.edge] * t.t; end = n; } if (n === tb && v + cost[t.edge] * (1 - t.t) < best) { best = v + cost[t.edge] * (1 - t.t); end = n; }
      for (let e = first[n] === 0xffffffff ? -1 : first[n]; e >= 0; e = next[e]) { const k = via[e]; if (noSteps && this.isStep[k]) continue; relax(to[e], v + cost[k], n, k); }
    }
    if (end < 0) return null;
    const rev: number[] = [t.z, t.x]; let steps = 0, was = this.isStep[t.edge], n = end; steps += was; while (n >= 0) { rev.push(this.z[n], this.x[n]); const q = this.isStep[fromEdge[n]]; if (q && !was) steps++; was = q; n = from[n]; } rev.push(s.z, s.x); rev.reverse(); return done(rev, steps);
  }
}
/** Drops repeated and collinear points. */
function simplify(p: number[]): number[] {
  const q: number[] = [p[0], p[1]]; for (let i = 2; i < p.length; i += 2) { const x = p[i], z = p[i + 1], n = q.length; if (Math.hypot(x - q[n - 2], z - q[n - 1]) < 0.4 && i < p.length - 2) continue; if (n >= 4) { const ax = q[n - 2] - q[n - 4], az = q[n - 1] - q[n - 3], bx = x - q[n - 2], bz = z - q[n - 1]; if (Math.abs(ax * bz - az * bx) < 0.02 * Math.hypot(ax, az) * Math.hypot(bx, bz) && ax * bx + az * bz > 0) { q[n - 2] = x; q[n - 1] = z; continue; } } q.push(x, z); } return q;
}
