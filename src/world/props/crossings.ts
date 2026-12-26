import type { Lane } from './traffic.ts';

/** Where people cross the streets: the painted stripes and every footway that leads over a lane. Those who drive and those who walk both ask here, so that both sides know what the other one is going to do. */

/** What is needed of the footways; a `WalkGraph` is one. */
export interface Ways { readonly count: number; readonly nx: ArrayLike<number>; readonly nz: ArrayLike<number>; readonly a: ArrayLike<number>; readonly b: ArrayLike<number>; readonly len: ArrayLike<number>; readonly ux: ArrayLike<number>; readonly uz: ArrayLike<number>; readonly width: ArrayLike<number>; readonly road: ArrayLike<number>; readonly decks: ReadonlyMap<number, number[]>; /** Is it already known where on this way people go? Then `lo` and `hi` say from where to where; on stairs that stays as it is. */ aisle(e: number, dir: number, s: number): boolean; laned(e: number): boolean; readonly lo: number; readonly hi: number }
export interface Spot { x: number; y: number; z: number }
/** Somebody on foot, as the crowd knows them (`Agent`). */
export interface Walker extends Readonly<Spot> { readonly row: number; readonly yaw: number; readonly speed: number; readonly mode: string; readonly edge: number; readonly dir: number; readonly s: number; readonly next: number; readonly part: unknown; readonly tour: unknown; readonly group: { readonly members: readonly unknown[] } | null; /** The vehicle they look at before they step on the road. */ heed: Spot | null }
/** The visitor: place, speed and where he looks. */
export interface Visitor { x: number; y: number; z: number; vx: number; vz: number; fx: number; fz: number }
/** The ground under a crossing. */
export interface Ground { height(x: number, z: number): number; surface(x: number, z: number): string }

/** A vehicle that comes to a crossing, as it was seen last. */
interface Approach extends Spot { id: number; t: number; /** Metres from the bumper to the stripes; negative: on them, or past them. */ d: number; v: number; /** Its lane, metres from the first kerb; half its width with the room it needs, its length. */ p: number; half: number; len: number; /** It stands or is going to stand before them. */ yields: boolean; /** Seconds it has been standing for people. */ wait: number; /** It could not stop any more. */ late: boolean; /** Where it points. */ fx: number; fz: number }
interface Want { who: number; t: number; /** Metres to the kerb, and how fast they come. */ d: number; v: number }
export interface Crossing extends Spot { /** From here, the first kerb, to the other one: direction and metres; half of what people use of the width. */ ux: number; uz: number; len: number; half: number; /** Between these the vehicles drive. */ from: number; to: number; /** The lights of the street it leads over, or -1. */ group: number; /** Painted. */ marked: boolean; cars: Approach[]; wants: Want[]; /** Those on the road and those who come: place and speed along it, and which of the two they are. */ folk: Float32Array; n: number; seen: number; /** Until then those at the kerb let the vehicles go. */ hold: number }
/** Where a lane, or a line of the shuttle, leads over a crossing: metres along the lane, and across from the first kerb. */
export interface Over { x: Crossing; s: number; p: number }

/** Metres between the bumper and the stripes, between the toes and the kerb, and how far ahead people think of the road; seconds after which news is old. */
const STAND = 1.9, KERB = 0.45, AHEAD = 9, FRESH = 0.35, CELL = 16, ROAD = 2, COMES = 1;
const key = (x: number, z: number): number => (Math.floor(x / CELL) + 4096) * 8192 + Math.floor(z / CELL) + 4096;
interface Hit { e: number; t: number; lane: number; s: number; x: number; y: number; z: number; ux: number; uz: number; w: number; of: number }

export class Crossings {
  readonly list: Crossing[] = []; /** Those of every lane, in the order of driving. */ readonly on: Over[][] = []; private byWay = new Map<number, Crossing[]>(); private ways: Ways | null = null; private now = 0; private still = 0; /** The visitor as he is now; null while he sits in a vehicle. */ him: Visitor | null = null; private cells = new Map<number, Crossing[]>(); /** Pieces of the lanes: lane, and where its points begin. */ private grid = new Map<number, number[]>();
  /** Everybody within r metres: set by the game. */ within: ((x: number, z: number, r: number, f: (a: Walker) => boolean | void) => void) | null = null; /** The visitor, while he is on his own feet or on a bicycle. */ visitor: (() => Visitor | null) | null = null;
  /** For the tests: how often a vehicle stood for somebody, how often it could not. */ readonly stats = { yields: 0, late: 0 };
  /** `cycle`: seconds since the lights of a group turned green, 0 … 60; the last 31 are red. */
  constructor(private lanes: readonly Lane[], private cycle: (group: number) => number) {}

  /** The pieces of lanes (lane, and where its points begin, two numbers each) that may touch this box; how many numbers. */
  private near: number[] = []; private pieces(x0: number, z0: number, x1: number, z1: number, more: number): number {
    const l = this.near, a0 = Math.floor((Math.min(x0, x1) - more) / CELL), a1 = Math.floor((Math.max(x0, x1) + more) / CELL), b0 = Math.floor((Math.min(z0, z1) - more) / CELL), b1 = Math.floor((Math.max(z0, z1) + more) / CELL); let n = 0; for (let a = a0; a <= a1; a++) for (let b = b0; b <= b1; b++) { const q = this.grid.get((a + 4096) * 8192 + b + 4096); if (q) for (let i = 0; i < q.length; i++) l[n++] = q[i]; } return n;
  }
  /** Of these pieces only those that come within so many metres of a way. */
  private close(n: number, ax: number, az: number, ux: number, uz: number, L: number, r: number): number {
    const l = this.near; let k = 0; for (let m = 0; m < n; m += 2) { const p = this.lanes[l[m]].p, i = l[m + 1], x = p[i] - ax, z = p[i + 2] - az, X = p[i + 3] - ax, Z = p[i + 5] - az, a = x * uz - z * ux, A = X * uz - Z * ux, b = x * ux + z * uz, B = X * ux + Z * uz; if ((a > r && A > r) || (a < -r && A < -r) || (b < -r && B < -r) || (b > L + r && B > L + r)) continue; l[k++] = l[m]; l[k++] = i; } return k;
  }

  // ---- where they are ----------------------------------------------------------------------------------------------------------------------
  build(ways: Ways | null, ground: Ground): void {
    const { lanes } = this, grid = (this.grid = new Map<number, number[]>()), hits: Hit[] = []; this.ways = ways; this.list.length = this.on.length = 0; this.byWay.clear(); this.cells.clear();
    lanes.forEach((l, i) => { for (let k = 0; k + 5 < l.p.length; k += 3) { const n = Math.max(1, Math.ceil(Math.hypot(l.p[k + 3] - l.p[k], l.p[k + 5] - l.p[k + 2]) / (CELL / 2))); let last = NaN; for (let j = 0; j <= n; j++) { const c = key(l.p[k] + ((l.p[k + 3] - l.p[k]) * j) / n, l.p[k + 2] + ((l.p[k + 5] - l.p[k + 2]) * j) / n); if (c === last) continue; last = c; const q = grid.get(c); if (q) q.push(i, k); else grid.set(c, [i, k]); } } });
    // every footway that leads over a lane on the same level, but not along it
    const had = new Set<number>(), Q = this.near; if (ways) for (let e = 0; e < ways.count; e++) {
      if (ways.road[e]) continue; const L = ways.len[e], ux = ways.ux[e], uz = ways.uz[e], ax = ways.nx[ways.a[e]], az = ways.nz[ways.a[e]], n = this.pieces(ax, az, ax + ux * L, az + uz * L, CELL / 2); had.clear();
      for (let m = 0; m < n; m += 2) {
        const i = Q[m], k = Q[m + 1], l = lanes[i], p = l.p, bx = p[k + 3] - p[k], bz = p[k + 5] - p[k + 2], b = Math.hypot(bx, bz) || 1, x = ux * bz - uz * bx; if (Math.abs(x) < 0.35 * b) continue;
        const dx = p[k] - ax, dz = p[k + 2] - az, t = (dx * bz - dz * bx) / x, s = (dx * uz - dz * ux) / x; if (t < 0 || t > L || s < 0 || s > 1 || had.has(i * 4096 + k)) continue; had.add(i * 4096 + k); const X = ax + ux * t, Z = az + uz * t, y = p[k + 1] + (p[k + 4] - p[k + 1]) * s, h = ways.decks.get(e), f = h ? h[Math.min(h.length - 1, Math.round((t / L) * (h.length - 1)))] : ground.height(X, Z); if (Math.abs(f - y) > 1.6) continue; // a bridge
        hits.push({ e, t, lane: i, s: l.s[k / 3] + b * s, x: X, y, z: Z, ux, uz, w: ways.width[e], of: hits.length });
      }
    }
    lanes.forEach((l, i) => { for (const s of l.cross) { let k = 0; while (k + 2 < l.s.length && l.s[k + 1] < s) k++; const p = l.p, a = k * 3, b = Math.hypot(p[a + 3] - p[a], p[a + 5] - p[a + 2]) || 1, fx = (p[a + 3] - p[a]) / b, fz = (p[a + 5] - p[a + 2]) / b, r = s - l.s[k]; hits.push({ e: -1, t: 0, lane: i, s, x: p[a] + fx * r, y: p[a + 1], z: p[a + 2] + fz * r, ux: -fz, uz: fx, w: 3, of: hits.length }); } });
    // lanes side by side, crossed on one line, are one crossing: nobody stops in the middle of it
    const top = (i: number): number => { while (hits[i].of !== i) i = hits[i].of = hits[hits[i].of].of; return i; }, near = new Map<number, number[]>(); hits.forEach((h, i) => { const c = key(h.x, h.z), q = near.get(c); if (q) q.push(i); else near.set(c, [i]); });
    hits.forEach((h, i) => { for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) for (const j of near.get(key(h.x + a * CELL, h.z + b * CELL)) ?? []) { if (j <= i) continue; const o = hits[j], dx = o.x - h.x, dz = o.z - h.z, bare = h.e < 0 || o.e < 0, d = Math.hypot(dx, dz); if (d > 6.8 || Math.abs(o.y - h.y) > 1.5) continue; const turn = Math.abs(h.ux * o.ux + h.uz * o.uz); if (ways && !bare && h.e !== o.e && turn > 0.55 && [ways.a[h.e], ways.b[h.e]].some((n) => n === ways.a[o.e] || n === ways.b[o.e])) { hits[top(j)].of = top(i); continue; } /* a way with a bend in the middle of the road */ if (turn < 0.8 || (h.e !== o.e || bare ? Math.min(Math.abs(dz * h.ux - dx * h.uz), Math.abs(dz * o.ux - dx * o.uz)) > (bare ? 2.4 : 1.5) : false)) continue; hits[top(j)].of = top(i); } });
    const from: (Lane | undefined)[] = []; for (const l of lanes) if (!l.kind) for (const i of l.next) if (lanes[i].kind) from[i] = l;
    const sets = new Map<number, Hit[]>(); hits.forEach((h, i) => { const t = top(i), q = sets.get(t); if (q) q.push(h); else sets.set(t, [h]); });
    for (const all of sets.values()) {
      const real = all.filter((h) => h.e >= 0), H = real.length ? real : all; let ux = 0, uz = 0, x = 0, z = 0, y = 0, w = 0; for (const h of H) { const k = ux * h.ux + uz * h.uz < 0 ? -1 : 1; ux += h.ux * k; uz += h.uz * k; x += h.x / H.length; z += h.z / H.length; y += h.y / H.length; w = Math.max(w, h.w); } const l = Math.hypot(ux, uz) || 1; ux /= l; uz /= l; let lo = 1e9, hi = -1e9, wide = 0; for (const h of all) { const p = (h.x - x) * ux + (h.z - z) * uz; lo = Math.min(lo, p); hi = Math.max(hi, p); } for (const h of H) wide = Math.max(wide, Math.abs((h.z - z) * ux - (h.x - x) * uz) + h.w / 2);
      const kerb = (from: number, k: number): number => { for (let d = 1.75; d < 3.6; d += 0.15) if (!/asphalt|road/.test(ground.surface(x + ux * (from + k * d), z + uz * (from + k * d)))) return from + k * d; return from + k * 2.2; }, a = kerb(lo, -1), b = kerb(hi, 1); let group = -1, other = -1; for (const h of all) { const q = lanes[h.lane], p = q.kind ? from[h.lane] : q; if (!p || p.rule !== 2) continue; if (q.kind ? h.s < 6 : q.len - h.s < Crossings.LAST) group = p.group; else if (q.kind && !q.sign) other = p.group; } if (group < 0) group = other; // the light of those who drive straight on over it, not of those who turn in
      const c: Crossing = { x: x + ux * a, y, z: z + uz * a, ux, uz, len: b - a, half: Math.min(3, Math.max(1.2, wide)), from: lo - a - 1.7, to: hi - a + 1.7, group, marked: all.some((h) => h.e < 0), cars: [], wants: [], folk: new Float32Array(3 * 24), n: 0, seen: -9, hold: -9 }; this.list.push(c); for (const h of real) { const q = this.byWay.get(h.e); if (!q) this.byWay.set(h.e, [c]); else if (!q.includes(c)) q.push(c); }
      const n = Math.ceil(c.len / CELL) + 1, seen = new Set<number>(); for (let j = 0; j <= n; j++) { const q = key(c.x + (ux * c.len * j) / n, c.z + (uz * c.len * j) / n); if (seen.has(q)) continue; seen.add(q); const m = this.cells.get(q); if (m) m.push(c); else this.cells.set(q, [c]); }
    }
    for (const l of lanes) this.on.push(this.along(l.p, 3, l.s)); this.edges = ways ? this.beside(ways, ground) : [];
  }
  /** Footways that lie so close to a street that people would walk on it: how far to the left and right of their middle there is room, written as in `Lanes` (characters/walkGraph.ts). */ edges: [number, string][] = []; /** Nobody walks there: streets with traffic, and footways that the map puts on a lane. */ shut: number[] = [];
  private beside(ways: Ways, ground: Ground): [number, string][] {
    const out: [number, string][] = [], { lanes, near } = this; this.shut = []; for (let e = 0; e < ways.count; e++) {
      const L = ways.len[e], ux = ways.ux[e], uz = ways.uz[e], ax = ways.nx[ways.a[e]], az = ways.nz[ways.a[e]], Q = this.close(this.pieces(ax, az, ax + ux * L, az + uz * L, CELL / 2), ax, az, ux, uz, L, ways.width[e] / 2 + 3); if (!Q) continue; if (ways.road[e]) { if (this.driven(ax, az, ux, uz, L, Q, ground)) this.shut.push(e); continue; } if (ways.decks.has(e) || ways.laned(e)) continue; const n = Math.max(1, Math.ceil(L / 3)), half = Math.max(0.05, ways.width[e] / 2 - 0.48); let text = '', cut = false, bad = 0, was = 99;
      for (let j = 0; j <= n; j++) {
        const x = ax + (ux * L * j) / n, z = az + (uz * L * j) / n, wide = half + 2.4; let lo = -half, hi = half, right = 99, left = -99; if (ways.aisle(e, 1, (L * j) / n)) { lo = ways.lo; hi = ways.hi; } const l = lo, h = hi; for (let m = 0; m < Q; m += 2) {
          const p = lanes[near[m]].p, k = near[m + 1], bx = p[k + 3] - p[k], bz = p[k + 5] - p[k + 2], b = Math.hypot(bx, bz) || 1, dx = x - p[k], dz = z - p[k + 2], o = (dx * bz - dz * bx) / b, t = (dx * bx + dz * bz) / b; if (Math.abs(o) > wide || t < -1 || t > b + 1) continue; const c = (ux * bx + uz * bz) / b; if (Math.abs(c) < 0.86 || Math.abs(ground.height(x, z) - p[k + 1]) > 1.6) continue;
          const r = c > 0 ? o : -o; cut = true; if (r > 0) right = Math.min(right, r); else left = Math.max(left, r); // the middle of the lane lies r metres to the right; whoever makes room for somebody has to stay on the pavement too
        }
        const r = right < -left ? right : left; if (Math.abs(r) < 90) { if (Math.abs(was) < 90 && r * was < 0 && Math.abs(r - was) < 4) bad++; was = r; } // from one side of the lane to the other, almost along it: that is no way over a street
        // as far from the vehicles as there is room, but not less than their sides need; where the way itself lies on the street, beside it
        for (const m of [2, 1.7]) { lo = Math.max(l, left + m); hi = Math.min(h, right - m); if (lo <= hi) break; } if (lo > hi) { if (right < 99 && left > -99) { lo = hi = (left + right) / 2; bad++; } else if (right < 99) { lo = hi = Math.max(right - 1.7, l - 1.2); if (right - hi < 1.4) bad++; } else { lo = hi = Math.min(left + 1.7, h + 1.2); if (lo - left < 1.4) bad++; } } text += String.fromCharCode(80 + Math.round(lo * 10), 80 + Math.round(hi * 10));
      } if (bad && !this.byWay.has(e)) this.shut.push(e); else if (cut) out.push([e, text]);
    } return out;
  }
  /** Is this a street that the traffic uses? Then there is a lane beside its middle everywhere. */
  private driven(ax: number, az: number, ux: number, uz: number, L: number, Q: number, ground: Ground): boolean {
    const n = Math.max(1, Math.ceil(L / 6)); let on = 0; for (let j = 0; j <= n; j++) { const x = ax + (ux * L * j) / n, z = az + (uz * L * j) / n; for (let m = 0; m < Q; m += 2) { const p = this.lanes[this.near[m]].p, k = this.near[m + 1], bx = p[k + 3] - p[k], bz = p[k + 5] - p[k + 2], t = Math.max(0, Math.min(1, ((x - p[k]) * bx + (z - p[k + 2]) * bz) / (bx * bx + bz * bz || 1))); if ((p[k] + bx * t - x) ** 2 + (p[k + 2] + bz * t - z) ** 2 < 2.6 ** 2 && Math.abs(ground.height(x, z) - p[k + 1]) < 2) { on++; break; } } } return on > n / 2 + 0.6; // one that only ends at it is not
  }
  /** Do vehicles pass within so many metres of this place? Nobody settles down there. */
  street(x: number, z: number, more: number): boolean {
    const r = 1.6 + more; for (let m = 0, n = this.pieces(x, z, x, z, r); m < n; m += 2) {
      const p = this.lanes[this.near[m]].p, k = this.near[m + 1], bx = p[k + 3] - p[k], bz = p[k + 5] - p[k + 2], t = Math.max(0, Math.min(1, ((x - p[k]) * bx + (z - p[k + 2]) * bz) / (bx * bx + bz * bz || 1))); if ((p[k] + bx * t - x) ** 2 + (p[k + 2] + bz * t - z) ** 2 < r * r) return true;
    } return false;
  }
  /** The crossings on a line of points (`step` numbers each: x first, z last), in the order of driving. `s`: metres to each point; without them they are counted. */
  along(p: ArrayLike<number>, step: number, s: ArrayLike<number> | null, metres = 1): Over[] {
    const out: Over[] = [], had = new Set<Crossing>(); for (let i = 0; i + step < p.length; i += step) {
      const x = p[i], z = p[i + step - 1], bx = p[i + step] - x, bz = p[i + 2 * step - 1] - z, l = Math.hypot(bx, bz) || 1, near = new Set<Crossing>(); for (let d = 0; ; d += CELL / 2) { const t = Math.min(1, d / l); for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) for (const c of this.cells.get(key(x + bx * t + a * 4, z + bz * t + b * 4)) ?? []) near.add(c); if (t >= 1) break; }
      for (const c of near) { const k = c.ux * bz - c.uz * bx; if (Math.abs(k) < 0.12 * l || had.has(c)) continue; const dx = x - c.x, dz = z - c.z, q = (dx * bz - dz * bx) / k, t = (dx * c.uz - dz * c.ux) / k; if (q < -0.2 || q > c.len + 0.2 || t < 0 || t > 1) continue; had.add(c); const n = i / step; out.push({ x: c, s: s ? s[n] + (s[n + 1] - s[n]) * t : (n + t) * metres, p: q }); }
    } return out.sort((a, b) => a.s - b.s);
  }

  // ---- who is there ------------------------------------------------------------------------------------------------------------------------
  tick(dt: number): void { this.now += dt; const m = (this.him = this.visitor?.() ?? null); if (m) this.still = Math.hypot(m.vx, m.vz) > 0.5 ? 0 : this.still + dt; }
  private at!: Crossing;
  private put(q: number, v: number, kind: number): void { const c = this.at, f = c.folk, o = c.n * 3; if (o + 3 > f.length) return; f[o] = q; f[o + 1] = v; f[o + 2] = kind; c.n++; }
  private note = (a: Walker): void => {
    const c = this.at; if (Math.abs(a.y - c.y) > 2.5) return; const dx = a.x - c.x, dz = a.z - c.z, q = dx * c.ux + dz * c.uz; if (Math.abs(dz * c.ux - dx * c.uz) > c.half + 1) return; const v = (Math.sin(a.yaw) * c.ux + Math.cos(a.yaw) * c.uz) * a.speed;
    if (q > c.from && q < c.to) this.put(q, v, ROAD); else if (a.part || a.tour) { const to = q < 0 ? v : -v; if (to > 0.3 && (q < 0 ? -q : q - c.len) < 2.6 * to) this.put(q, v, COMES); } // the others say so themselves, see `heed`
  };
  /** Eight times a second: who is on the road there, and who comes. */
  private look(c: Crossing): void {
    if (this.now - c.seen < 0.12) return; c.seen = this.now; c.n = 0; this.at = c; this.within?.(c.x + (c.ux * c.len) / 2, c.z + (c.uz * c.len) / 2, c.len / 2 + 4, this.note); const m = this.him; if (!m || Math.abs(m.y - c.y) > 2.5) return;
    const dx = m.x - c.x, dz = m.z - c.z, q = dx * c.ux + dz * c.uz; if (q < -14 || q > c.len + 14) return; const v = m.vx * c.ux + m.vz * c.uz, out = q < 0 ? -q : q - c.len, side = q < c.len / 2 ? 1 : -1, l = dz * c.ux - dx * c.uz, across = m.vz * c.ux - m.vx * c.uz, soon = v * side > 0.3 ? Math.min(3, Math.max(0, out) / (v * side)) : 0;
    if (q > c.from && q < c.to) { if (Math.abs(l) < c.half + 1.2) this.put(q, v, ROAD); } else if (Math.abs(l + across * soon) < c.half + 0.9 && (v * side > 0.3 ? out < Math.max(1.7, 2.8 * v * side) : out < 1.7 && this.still < 8 && (m.fx * c.ux + m.fz * c.uz) * side > 0.5)) this.put(q, v, COMES); // whoever only stands there for a while is not waiting for the street
  }
  /** Seconds until the first of those on the road is in this lane. */ private soon = 0;
  /** 2: somebody is on the road and has this lane before him; 1: somebody will be, or waits for it; 0: nobody. `t`: seconds until the vehicle would be over it. */
  private need(c: Crossing, p: number, half: number, t: number): number {
    let k = 0; this.soon = 1e9; const f = c.folk; for (let i = 0; i < c.n; i++) {
      const q = f[i * 3], v = f[i * 3 + 1]; if (f[i * 3 + 2] === COMES) { if ((q < 0 ? -q : q - c.len) / Math.max(0.8, Math.abs(v)) < t + 1) k = 1; continue; }
      const m = v > 0.15 ? p - q : v < -0.15 ? q - p : -Math.abs(p - q); if (Math.abs(v) <= 0.15 ? m > -half - 1 : m > -half - 0.35 && m < 7.5) { k = 2; this.soon = Math.min(this.soon, Math.abs(v) <= 0.15 ? 0 : Math.max(0, m - half - 0.35) / Math.abs(v)); } else if (m > 0 && !k) k = 1;
    } if (k === 2) return k;
    if (!k && this.now >= c.hold) for (const w of c.wants) if (this.now - w.t < FRESH && w.d / Math.max(0.9, w.v) < t + 1) return 1; return k;
  }

  // ---- those who drive ---------------------------------------------------------------------------------------------------------------------
  /**
   * The vehicle `id` comes to a crossing: its bumper is `d` metres before the stripes, it drives v m/s, is `len` long, needs `half` metres on each side of its lane, and its driver sits at x, y, z.
   * True: it has to stand `STAND` metres before them. Whoever cannot do that any more without a hard brake drives on, and those at the kerb see that. To be asked in every step from 45 m on until it has left.
   */
  ask(o: Over, id: number, d: number, v: number, half: number, len: number, x: number, y: number, z: number, fx: number, fz: number): boolean {
    const c = o.x; let e: Approach | null = null, old: Approach | null = null; for (const q of c.cars) { if (q.id === id) { e = q; break; } if (this.now - q.t > 2) old = q; } if (!e) { e = old ?? { id, t: -9, d, v, p: 0, half, len, yields: false, wait: 0, late: false, x, y, z, fx, fz }; e.id = id; e.t = -9; if (!old) c.cars.push(e); } const dt = this.now - e.t; if (dt > 1) { e.yields = e.late = false; e.wait = 0; }
    e.t = this.now; e.d = d; e.v = v; e.p = o.p; e.half = half; e.len = len; e.x = x; e.y = y; e.z = z; e.fx = fx; e.fz = fz; if (d < 0.25 || d > 45) { e.yields = false; e.wait = 0; return false; }
    this.look(c); const t = (d + 2 * c.half + len) / Math.max(v, 1.8), k = this.need(c, o.p, half, t), brake = (v * v) / (2 * Math.max(0.15, d - STAND)), was = e.yields; let stop = k === 2 && (was || brake < 3.4 || this.soon < t); if (k === 1 && !(c.group >= 0 && this.cycle(c.group) < 29)) stop = was || brake < 2.6; // with a green light one drives, unless somebody is on the road
    e.yields = stop && brake < 6; if (e.yields && !was) this.stats.yields++; if (k && !stop && !e.late) { e.late = true; this.stats.late++; } if (stop && v < 0.1) { if ((e.wait += Math.min(dt, 0.2)) > 12 && this.now > c.hold + 6) c.hold = this.now + 5; } else if (!stop) e.wait = 0; return stop;
  }
  /**
   * For a vehicle with a line of its own (`l`: what `along` found on it), the shuttle the visitor rides in. `off`: metres from its bumper to a station of the line; `room`: metres until it stands behind the one in front.
   * Metres it may go until it has to stand for people, 1e9 when all is free. Nobody stops on the stripes.
   */
  stand(l: readonly Over[], off: (s: number) => number, id: number, v: number, half: number, len: number, room: number, at: Spot, fx: number, fz: number): number {
    let best = 1e9; for (const o of l) {
      const d = off(o.s) - o.x.half; if (d < -2 * o.x.half - len - 1 || d > 60) continue; const stop = this.ask(o, id, d, v, half, len, at.x, at.y, at.z, fx, fz), left = Math.max(0, d - STAND);
      if (left < best && (stop || (d > 0.3 && room < d + 2 * o.x.half + len + 1.2 && v * v < 4.6 * Math.max(0.1, left)))) best = left;
    } return best;
  }
  /** Is somebody on the road there who has this lane before him? */
  taken(o: Over, half: number): boolean { this.look(o.x); return this.need(o.x, o.p, half, 0) === 2; }
  static readonly STAND = STAND; /** So near the end of a lane the stripes belong to the junction: one stops before them. */ static readonly LAST = 14;

  // ---- those who walk ----------------------------------------------------------------------------------------------------------------------
  private far = 0; private side = 1; private room = 0; /** The nearest vehicle that lets them pass. */ private kind: Approach | null = null;
  /** The next crossing on way e for somebody s metres after its beginning: metres to the kerb they come from into `far`, from which side into `side`. */
  private next(e: number, dir: number, s: number): Crossing | null {
    const l = this.byWay.get(e); if (!l) return null; const W = this.ways!, n = dir > 0 ? W.a[e] : W.b[e]; let best: Crossing | null = null; this.far = AHEAD;
    for (const c of l) { const k = (W.ux[e] * c.ux + W.uz[e] * c.uz) * dir, q = (W.nx[n] - c.x) * c.ux + (W.nz[n] - c.z) * c.uz, d = ((k > 0 ? 0 : c.len) - q) / k - s; if (d < this.far && d > 0.1 - c.len / Math.abs(k)) { this.far = d; this.side = k > 0 ? 1 : -1; best = c; } } return best;
  }
  /** The vehicle that somebody has to let pass who will be at the kerb in d metres (negative: is on the road) and walks at v m/s; `tail`: so many metres behind him come his friends. Metres to its lane go into `room`. */
  private danger(c: Crossing, who: Walker, d: number, v: number, tail: number): Approach | null {
    this.kind = null; for (const e of c.cars) {
      if (this.now - e.t > FRESH) continue; const out = e.d + 2 * c.half + e.len; if (out < 0) continue; const to = d + (this.side > 0 ? e.p : c.len - e.p), a = to - e.half - 0.3, b = to + e.half + 0.3 + tail; if (b < 0) continue; const speed = Math.max(e.v, 0.3); if (e.d < 28 && (!this.kind || e.d < this.kind.d)) this.kind = e;
      if (e.d >= 0.25 && (e.v < 0.25 || (e.yields && (e.v < 2.2 || e.d > 3 + 1.6 * e.v)))) continue; // it stands and looks before it starts, or it slows down for them
      if (e.v < 0.25 && d < 0 && (who.x - e.x) * e.fx + (who.z - e.z) * e.fz > 1.6) continue; // it stands on the stripes, but they are in front of it already
      if (e.d / speed > b / v + 1 || out / speed < a / v - 0.5) continue; this.room = a; return e;
    } return null;
  }
  /** Where the nearest lane is, seen from here: the direction, or NaN without one. */
  toward(x: number, z: number): number {
    let best = 14 ** 2, yaw = NaN; for (let m = 0, n = this.pieces(x, z, x, z, 14); m < n; m += 2) { const p = this.lanes[this.near[m]].p, k = this.near[m + 1], bx = p[k + 3] - p[k], bz = p[k + 5] - p[k + 2], t = Math.max(0, Math.min(1, ((x - p[k]) * bx + (z - p[k + 2]) * bz) / (bx * bx + bz * bz || 1))), dx = p[k] + bx * t - x, dz = p[k + 2] + bz * t - z, d = dx * dx + dz * dz; if (d < best) { best = d; yaw = Math.atan2(dx, dz); } } return yaw;
  }
  /** For everybody who leads the way, in each of their steps: how fast they may go. They look before they step on the road, wait at the kerb for whoever cannot stop any more and for the lights, and say that they want to cross. */
  heed(a: Walker, want: number): number {
    a.heed = null; const W = this.ways; if (!W || want <= 0) return want; let c = this.next(a.edge, a.dir, a.s); if (!c && a.next) { const rest = W.len[a.edge] - a.s; if (rest < AHEAD) c = this.next(Math.abs(a.next) - 1, Math.sign(a.next), -Math.max(0, rest)); } if (!c) return want;
    const d = this.far, n = a.group ? a.group.members.length : 1, tail = n > 1 ? 1.2 * Math.ceil(n / 2) : 0, v = Math.max(0.6, a.speed, Math.min(want, 1.2));
    if (d < -0.15) { const o = this.danger(c, a, d, v, 0); if (!o) { a.heed = this.kind; return want; } a.heed = o; return this.room > 0.15 ? Math.min(want, Math.sqrt(3 * this.room)) : (a.x - o.x) * o.fx + (a.z - o.z) * o.fz < 1.9 ? 0 : Math.max(want, 2.3); } // in the middle of the road: before its lane, or quickly out of it
    let w: Want | null = null, old: Want | null = null; for (const q of c.wants) { if (q.who === a.row) { w = q; break; } if (this.now - q.t > 1) old = q; } if (!w) { w = old ?? { who: a.row, t: 0, d, v }; w.who = a.row; if (!old) c.wants.push(w); } w.t = this.now; w.d = d; w.v = Math.max(0.9, a.speed);
    let wait = this.now < c.hold && d > 0; if (c.group >= 0) { const t = this.cycle(c.group); wait = t < 29.5 || 60 - t < (d + c.len + tail) / v - 2.5; } const o = this.danger(c, a, d, v, tail); if (o) { wait = true; a.heed = o; } else if (d < 3.5) a.heed = this.kind; if (!wait) return want;
    const left = d - KERB; return left < 0.1 ? 0 : Math.min(want, Math.sqrt(2.2 * left));
  }
}
