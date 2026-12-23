// What is inside of a house and what is outside? Behind their walls the houses are hollow, with holes in the walls and without solid roofs, so nothing simply encloses a place. But the walls look outward: added up with
// their signs, the angles under which somebody sees them make a full turn when they enclose him and nothing when they do not. In a hole it is half a turn, and it changes evenly from one side to the other
// (the winding number of A. Jacobson, L. Kavan, O. Sorkine-Hornung, "Robust inside-outside segmentation using generalized winding numbers", 2013). The walls are cut where the eyes of somebody are who goes round the
// house on the ground: the floor of a hollow house may lie storeys below the feet of its walls, and an upper storey that stands out over a walk on columns encloses nobody.
import type { WorldQuery } from '../src/core/types.ts';
import type { Real } from './ride-world.ts';
import { soup } from './ride-world.ts';

/** Metres between two cuts, over the ground where they are made, and between two looks at the ground along a wall. */
const CUT = 0.25, EYES = 1.6, STEP = 0.5;

/** The cheapest pairs of rows and columns of a square table (the Hungarian method). Gives the column of every row. */
function pairs(cost: Float64Array, n: number): Int32Array {
  const u = new Float64Array(n + 1), v = new Float64Array(n + 1), p = new Int32Array(n + 1), way = new Int32Array(n + 1), min = new Float64Array(n + 1), used = new Uint8Array(n + 1);
  for (let i = 1; i <= n; i++) {
    p[0] = i; let j0 = 0; min.fill(Infinity); used.fill(0);
    do { used[j0] = 1; const i0 = p[j0]; let d = Infinity, j1 = 0; for (let j = 1; j <= n; j++) if (!used[j]) { const c = cost[(i0 - 1) * n + j - 1] - u[i0] - v[j]; if (c < min[j]) { min[j] = c; way[j] = j0; } if (min[j] < d) { d = min[j]; j1 = j; } } for (let j = 0; j <= n; j++) if (used[j]) { u[p[j]] += d; v[j] -= d; } else min[j] -= d; j0 = j1; } while (p[j0]);
    do { const j1 = way[j0]; p[j0] = p[j1]; j0 = j1; } while (j0);
  }
  const out = new Int32Array(n); for (let j = 1; j <= n; j++) out[p[j] - 1] = j - 1; return out;
}
/** What is missing in a line of walls so that every piece has a next one: the shortest pieces that close it. A screen that stands alone is closed along itself and encloses nobody; beside a part of the house that is closed by itself the way costs nothing. */
export function gaps(c: Float32Array): Float32Array {
  const n = c.length / 4, next = new Int32Array(n).fill(-1), prev = new Int32Array(n).fill(-1), at = new Map<string, number[]>(), key = (x: number, z: number): string => `${Math.round(x / 0.3)},${Math.round(z / 0.3)}`; for (let i = 0; i < n; i++) { const k = key(c[i * 4], c[i * 4 + 1]), l = at.get(k); if (l) l.push(i); else at.set(k, [i]); }
  const near: [number, number, number][] = []; for (let i = 0; i < n; i++) { const x = c[i * 4 + 2], z = c[i * 4 + 3], a = Math.round(x / 0.3), b = Math.round(z / 0.3); for (let u = a - 1; u <= a + 1; u++) for (let v = b - 1; v <= b + 1; v++) for (const j of at.get(`${u},${v}`) ?? []) { const d = Math.hypot(c[j * 4] - x, c[j * 4 + 1] - z); if (d < 0.2 && (i !== j || n === 1)) near.push([d, i, j]); } } for (const [, i, j] of near.sort((a, b) => a[0] - b[0])) if (next[i] < 0 && prev[j] < 0) { next[i] = j; prev[j] = i; }
  const ends: number[] = [], starts: number[] = [], chain = new Int32Array(n).fill(-1); for (let i = 0; i < n; i++) if (prev[i] < 0) { let k = i; while (true) { chain[k] = starts.length; if (next[k] < 0) break; k = next[k]; } starts.push(i); ends.push(k); } const m = starts.length; if (!m) return new Float32Array(0);
  let x0 = Infinity, z0 = Infinity, x1 = -Infinity, z1 = -Infinity; for (let i = 0; i < n * 2; i++) { x0 = Math.min(x0, c[i * 2]); x1 = Math.max(x1, c[i * 2]); z0 = Math.min(z0, c[i * 2 + 1]); z1 = Math.max(z1, c[i * 2 + 1]); } x0 -= 1.5; z0 -= 1.5; const W = Math.ceil((x1 - x0) * 2) + 4, H = Math.ceil((z1 - z0) * 2) + 4, wall = new Uint8Array(W * H);
  for (let i = 0; i < n; i++) if (chain[i] < 0) { const dx = c[i * 4 + 2] - c[i * 4], dz = c[i * 4 + 3] - c[i * 4 + 1], s = Math.ceil(Math.hypot(dx, dz) * 4) || 1; for (let k = 0; k <= s; k++) { const u = Math.round((c[i * 4] + (dx * k) / s - x0) * 2), v = Math.round((c[i * 4 + 1] + (dz * k) / s - z0) * 2); for (let b = v - 1; b <= v + 1; b++) for (let a = u - 1; a <= u + 1; a++) wall[b * W + a] = 1; } }
  const cost = new Float64Array(m * m); for (let i = 0; i < m; i++) for (let j = 0; j < m; j++) { const ax = c[ends[i] * 4 + 2], az = c[ends[i] * 4 + 3], dx = c[starts[j] * 4] - ax, dz = c[starts[j] * 4 + 1] - az, d = Math.hypot(dx, dz); let l = d; if (i !== j && d > 1) { const s = Math.ceil(d * 2); let open = 0; for (let k = 0; k <= s; k++) if (!wall[Math.round((az + (dz * k) / s - z0) * 2) * W + Math.round((ax + (dx * k) / s - x0) * 2)]) open++; l = (open / (s + 1)) * d + 0.04 * d; } cost[i * m + j] = l; }
  const to = pairs(cost, m), out: number[] = []; for (let i = 0; i < m; i++) { const j = to[i]; out.push(c[ends[i] * 4 + 2], c[ends[i] * 4 + 3], c[starts[j] * 4], c[starts[j] * 4 + 1]); } return new Float32Array(out);
}

type Ring = readonly (readonly [number, number])[];
/** Metres from the edge of a ground plan (x east, y north), less than nothing outside. */
function depth(rings: readonly Ring[], x: number, z: number): number {
  let best = -Infinity; for (const r of rings) { let inside = false, d = Infinity; for (let a = 0, b = r.length - 1; a < r.length; b = a++) { const [ax, ay] = r[a], [bx, by] = r[b], y = -z; if (ay > y !== by > y && x < ((bx - ax) * (y - ay)) / (by - ay) + ax) inside = !inside; const ux = bx - ax, uy = by - ay, t = Math.min(1, Math.max(0, ((x - ax) * ux + (y - ay) * uy) / (ux * ux + uy * uy || 1))); d = Math.min(d, Math.hypot(x - ax - ux * t, y - ay - uy * t)); } best = Math.max(best, inside ? d : -d); } return best;
}

interface Shell { box: number[]; /** Pieces of its walls half a metre long, seven numbers each: from, to (the outside on the left), lower and upper edge there, the ground on its higher side. */ walls: Float32Array; cuts: Map<number, Float32Array> }
export class Shells {
  private list: Shell[] = [];
  /** How well the pieces fit their houses (metres, all together), and the houses whose walls have two faces. */ odd = 0; double: string[] = [];
  /** The points and corners of all houses one after the other, and their boxes in the same order: no house shares a point with another. */
  constructor(P: Float32Array, I: Uint32Array, boxes: readonly (readonly number[])[], world: WorldQuery) {
    const n = I.length / 3, last = new Uint32Array(n); let top = 0; for (let i = 0; i < n; i++) last[i] = top = Math.max(top, I[i * 3], I[i * 3 + 1], I[i * 3 + 2]);
    const parts: number[] = [n]; let low = Infinity; for (let i = n - 1; i >= 0; i--) { low = Math.min(low, I[i * 3], I[i * 3 + 1], I[i * 3 + 2]); if (!i || last[i - 1] < low) parts.push(i); } parts.reverse(); // pieces that hang together, in the order of the file
    // whose piece is it? The houses come in their order, so the pieces are dealt out in order too, each to a house whose box it stands out of as little as can be
    const K = parts.length - 1, N = boxes.length, from = new Int16Array(K * N), of: number[][] = boxes.map(() => []); let cost = new Float64Array(N), then = new Float64Array(N); for (let k = 0; k < K; k++) {
      let ax = 1e9, az = 1e9, bx = -1e9, bz = -1e9; for (let i = parts[k] * 3; i < parts[k + 1] * 3; i++) { const x = P[I[i] * 3], z = P[I[i] * 3 + 2]; ax = Math.min(ax, x); az = Math.min(az, z); bx = Math.max(bx, x); bz = Math.max(bz, z); }
      let low = 0; for (let g = 0; g < N; g++) { if (cost[g] <= cost[low]) low = g; const b = boxes[g]; from[k * N + g] = low; then[g] = cost[low] + Math.max(b[0] - ax, b[2] - az, bx - b[3], bz - b[5], 0.05) + 1e-5 * (b[3] - b[0] + b[5] - b[2]); } [cost, then] = [then, cost];
    }
    let g = 0; for (let i = 1; i < N; i++) if (cost[i] < cost[g]) g = i; this.odd = cost[g]; for (let k = K - 1; k >= 0; k--) { of[g].push(k); g = from[k * N + g]; }
    of.forEach((l, i) => { const w: number[] = []; for (const k of l) for (let j = parts[k]; j < parts[k + 1]; j++) this.wall(P, I[j * 3] * 3, I[j * 3 + 1] * 3, I[j * 3 + 2] * 3, world, w); const b = boxes[i]; if (w.length) this.list.push({ box: [b[0] - 1, b[2] - 1, b[3] + 1, b[5] + 1], walls: new Float32Array(w), cuts: new Map() }); });
  }
  private wall(P: Float32Array, a: number, b: number, c: number, world: WorldQuery, out: number[]): void {
    const ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2]; let nx = uy * vz - uz * vy, nz = ux * vy - uy * vx; const ny = uz * vx - ux * vz, l = Math.hypot(nx, nz); if (l < 1e-5 || Math.abs(ny) > 2 * l) return; nx /= l; nz /= l; // floors and roofs enclose nobody
    const along = (v: number): number => P[v + 2] * nx - P[v] * nz, q = [a, b, c].map((v) => [along(v), P[v + 1]]), u0 = Math.min(q[0][0], q[1][0], q[2][0]), u1 = Math.max(q[0][0], q[1][0], q[2][0]), m = Math.max(1, Math.ceil((u1 - u0) / STEP)), s = (u1 - u0) / m, d = (P[a] + P[b] + P[c]) / 3 * nx + (P[a + 2] + P[b + 2] + P[c + 2]) / 3 * nz; if (u1 - u0 < 0.01) return;
    for (let i = 0; i < m; i++) {
      const u = u0 + (i + 0.5) * s; let lo = Infinity, hi = -Infinity; for (let k = 0; k < 3; k++) { const [ua, ya] = q[k], [ub, yb] = q[(k + 1) % 3]; if (ua > u === ub > u) continue; const y = ya + ((yb - ya) * (u - ua)) / (ub - ua); lo = Math.min(lo, y); hi = Math.max(hi, y); } if (!(hi > lo)) continue;
      const x = nx * d - nz * u, z = nz * d + nx * u, e = s / 2; out.push(x + nz * e, z - nx * e, x - nz * e, z + nx * e, lo, hi, Math.max(world.groundHeight(x + nx * 0.9, z + nz * 0.9), world.groundHeight(x - nx * 0.9, z - nz * 0.9))); // both faces of a free wall between two levels are cut at one height
    }
  }
  /** The line of the walls for somebody whose feet are at a height, and at the end what closes it. */
  private cut(s: Shell, i: number): Float32Array {
    let c = s.cuts.get(i); if (c) return c; const { walls: w } = s, y = i * CUT, l: number[] = []; for (let o = 0; o < w.length; o += 7) {
      const h = Math.max(y, w[o + 6]) + EYES; if (h < w[o + 4] || h >= w[o + 5]) continue; const n = l.length; if (n && Math.abs(l[n - 2] - w[o]) + Math.abs(l[n - 1] - w[o + 1]) < 1e-3 && Math.abs((l[n - 2] - l[n - 4]) * (w[o + 3] - w[o + 1]) - (l[n - 1] - l[n - 3]) * (w[o + 2] - w[o])) < 1e-3) { l[n - 2] = w[o + 2]; l[n - 1] = w[o + 3]; } else l.push(w[o], w[o + 1], w[o + 2], w[o + 3]);
    }
    const line = new Float32Array(l), more = gaps(line); c = new Float32Array(l.length + more.length); c.set(line); c.set(more, l.length); s.cuts.set(i, c); return c;
  }
  /** Turns of the walls round somebody whose feet are here: 1 inside, 0 outside, in a hole between. */
  at(x: number, y: number, z: number): number {
    let best = 0; for (const s of this.list) { const b = s.box; if (x < b[0] || x > b[2] || z < b[1] || z > b[3]) continue; const c = this.cut(s, Math.round(y / CUT)); let sum = 0; for (let i = 0; i < c.length; i += 4) { const ax = c[i] - x, az = c[i + 1] - z, bx = c[i + 2] - x, bz = c[i + 3] - z; sum += Math.atan2(ax * bz - az * bx, ax * bx + az * bz); } best = Math.max(best, sum / (2 * Math.PI)); } return best;
  }
  /** Some houses have walls with two faces, as they are built: those enclose nobody but themselves. Of such walls only the face that looks away from the middle of the ground plan stays. Says whether this was one. */
  thin(box: readonly number[], rings: readonly Ring[], world: WorldQuery): boolean {
    const s = this.list.find(({ box: b }) => Math.abs(b[0] + 1 - box[0]) + Math.abs(b[1] + 1 - box[2]) + Math.abs(b[2] - 1 - box[3]) + Math.abs(b[3] - 1 - box[5]) < 0.2); if (!s) return false; let all = 0, inside = 0; const own = this.near(0, 0, 0, 0); own.list = [s];
    for (let z = box[2]; z < box[5]; z += 2) for (let x = box[0]; x < box[3]; x += 2) if (depth(rings, x, z) > 1.5) { all++; if (own.at(x, world.groundHeight(x, z), z) > 0.5) inside++; } if (!all || inside > 0.2 * all) return false;
    const { walls: w } = s, n = w.length / 7, cells = new Map<string, number[]>(), mid = (i: number): [number, number, number, number] => { const o = i * 7, dx = w[o + 2] - w[o], dz = w[o + 3] - w[o + 1], l = Math.hypot(dx, dz) || 1; return [(w[o] + w[o + 2]) / 2, (w[o + 1] + w[o + 3]) / 2, dz / l, -dx / l]; }; for (let i = 0; i < n; i++) { const [x, z] = mid(i), k = `${Math.floor(x)},${Math.floor(z)}`, l = cells.get(k); if (l) l.push(i); else cells.set(k, [i]); }
    const keep: number[] = []; for (let i = 0; i < n; i++) {
      const [x, z, nx, nz] = mid(i), o = i * 7; let two = false; for (let v = Math.floor(z) - 1; v <= Math.floor(z) + 1 && !two; v++) for (let u = Math.floor(x) - 1; u <= Math.floor(x) + 1 && !two; u++) for (const j of cells.get(`${u},${v}`) ?? []) { const [a, b, mx, mz] = mid(j), back = (x - a) * nx + (z - b) * nz; if (nx * mx + nz * mz < -0.9 && back > 0.05 && back < 0.9 && Math.abs((x - a) * nz - (z - b) * nx) < 0.6 && w[j * 7 + 4] < w[o + 5] && w[j * 7 + 5] > w[o + 4]) { two = true; break; } }
      if (!two || depth(rings, x + nx * 0.7, z + nz * 0.7) < depth(rings, x - nx * 0.7, z - nz * 0.7)) for (let k = 0; k < 7; k++) keep.push(w[o + k]);
    } s.walls = new Float32Array(keep); s.cuts.clear(); return true;
  }
  /** Only the houses in this piece of the ground. */
  near(x0: number, z0: number, x1: number, z1: number): Shells { const s = Object.create(Shells.prototype) as Shells; s.list = this.list.filter(({ box: b }) => b[2] > x0 && b[0] < x1 && b[3] > z0 && b[1] < z1); return s; }
}
/** The walls of the houses alone: cars, fences and hedges have no outside. */
export async function shellsOf(R: Real): Promise<Shells> {
  const { buildings } = await R.files.json<{ buildings: number[][] }>('buildings/index.json'); let s!: Shells; await soup(R.files, 'buildings/colliders.bin.gz', (p, i) => { s = new Shells(p, i, buildings, R.world); });
  const map = await R.files.json<{ buildings: { id: string; ring: [number, number][] }[] }>('world/map.json'), plan = new Map(map.buildings.map((b) => [b.id, b.ring])); // parking decks have such walls too, but there one is meant to walk
  for (const h of await R.files.json<{ slug: string; name?: string; osmIds?: string[]; bbox: number[]; doors: unknown[] }[]>('buildings/buildings.json')) if (h.doors.length > 1 && !/parking|deck/i.test(`${h.slug} ${h.name}`)) { const rings = (h.osmIds ?? []).flatMap((id) => { const r = plan.get(id); return r ? [r] : []; }); if (rings.length && s.thin(h.bbox, rings, R.world)) s.double.push(h.slug); } return s;
}
