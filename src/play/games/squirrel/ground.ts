import * as THREE from 'three';
import type { Habitat } from '../../../world/life/habitat.ts';
import { clamp, cos, len2, sin } from '../../../world/life/num.ts';
import { STEP } from '../../../world/query.ts';

const P = new THREE.Vector3();
/** Edge of a square and of the whole field, metres. */
const S = 0.5, SIDE = 88, N = SIDE / S;
/** Half as wide as whoever runs after it, and a little more: a thin rail may run slantwise between two squares, 35 cm from the middle of either, and one of the two has to touch it. */ const WIDE = 0.385;
/** What a squirrel runs on. Not on the street, not into the water; and a deck is no lawn. */
const FEET = /^(grass|turf|dirt|mulch|concrete|brick|stone|gravel)$/;

/**
 * Where a squirrel can run, in squares of half a metre round the place where the game began: soft ground and walkways, no edge, nothing that lies or stands over it, no shrub, no trunk; and only where whoever runs after it can go as well, so through no fence and no hedge.
 * Every square is looked at when somebody asks for it for the first time, and costs nothing afterwards: a chase asks for a thousand of them in a second.
 */
export class Ground {
  private seen = new Uint8Array(N * N); private x0 = 0; private z0 = 0; /** Shrubs: x, y, z, height, radius. */ private low: number[] = []; private near: number[] = [];
  /** Trunks it can climb: their numbers. */ readonly trees: number[] = [];
  constructor(private hab: Habitat, private shrubs: (x: number, z: number, r: number) => number[], private fits: (tree: number) => boolean) {}

  /** The field goes along with whoever runs in it: near its edge it is laid out anew round him. */
  follow(x: number, z: number): void {
    if (this.edge(x, z) <= 0) return; const u = this.x0, v = this.z0, old = this.seen; this.seen = this.spare; this.spare = old; this.set(x, z); const di = (this.x0 - u) / S, dj = (this.z0 - v) / S, i0 = Math.max(0, -di), i1 = Math.min(N, N - di); for (let j = Math.max(0, -dj); j < Math.min(N, N - dj); j++) if (i1 > i0) this.seen.set(old.subarray((j + dj) * N + i0 + di, (j + dj) * N + i1 + di), j * N + i0); /* what it knows already it need not look at again */
  }
  private spare = new Uint8Array(N * N); /** How far it has looked round, square by square, and from where. */ private spiral = 0; private wx = 0; private wz = 0;
  /** A few squares more round a place, from the middle outwards, in every picture: when it bolts it has to know six hundred of them at once, while it runs two hundred with every thought, and on a telephone that picture would come late. */
  learn(x: number, z: number): void { if (len2(x - this.wx, z - this.wz) > 1) { this.wx = x; this.wz = z; this.spiral = 0; } for (let n = 0; n < 12 && this.spiral < 1900; n++) { const i = this.spiral++, r = 0.2 * Math.sqrt(i), a = 2.39996 * i; this.free(x + sin(a) * r, z + cos(a) * r); } }
  /** Begins anew round a place. */
  set(x: number, z: number): void {
    this.seen.fill(0); this.spiral = 0; this.x0 = Math.round(x) - SIDE / 2; this.z0 = Math.round(z) - SIDE / 2; this.low = this.shrubs(x, z, SIDE / 2); const n = this.near; this.hab.trunks.near(x, z, SIDE / 2 - 2, n); this.trees.length = 0; for (const t of n) if (this.fits(t)) this.trees.push(t);
  }
  free(x: number, z: number): boolean {
    const i = Math.floor((x - this.x0) / S), j = Math.floor((z - this.z0) / S); if (i < 0 || j < 0 || i >= N || j >= N) return false; const k = j * N + i; let v = this.seen[k]; if (!v) v = this.seen[k] = this.look(this.x0 + (i + 0.5) * S, this.z0 + (j + 0.5) * S) ? 1 : 2; return v === 1;
  }
  private look(x: number, z: number): boolean {
    const { hab: H, low, near } = this, w = H.ctx.world, y = H.height(x, z); if (!FEET.test(w.surfaceAt(x, z)) || !H.level(x, z, 0.26)) return false;
    for (let i = 0; i < low.length; i += 5) if (len2(low[i] - x, low[i + 2] - z) < low[i + 4] + 0.12) return false; const T = H.trunks; T.near(x, z, 1.6, near); for (const t of near) if (len2(T.x[t] - x, T.z[t] - z) < T.girth[t] * 1.6 + 0.22) return false;
    if (w.floorHeight(x, z, y + 2.4) >= y + 0.06) return false; P.set(x, y + 0.05, z); w.resolveCapsule(P, WIDE, 1.7); if (len2(P.x - x, P.z - z) > 0.02) return false;
    // A stone or a low wall that a person steps over: that body does not feel it, a squirrel does. So another one, from the ankle to the knee, and a look from above for whatever is wider than that.
    P.set(x, y + 0.13 - STEP, z); w.resolveCapsule(P, WIDE, STEP + 0.5); return len2(P.x - x, P.z - z) < 0.02 && !H.ray(x, y + 0.9, z, 0, -1, 0, 0.77);
  }
  /** Metres it can run from there that way (heading as squirrels count it: sine for x, cosine for z), up to `far`. From a square on which it should not be, between chairs or at the foot of a trunk, it may cross two metres of such squares to get out; they are taken off. */
  way(x: number, z: number, a: number, far: number): number {
    const s = sin(a), c = cos(a), { hab: H } = this; let was = H.height(x, z), on = this.free(x, z), out = 0; for (let r = 0.45; r < far; r += 0.45) { const u = x + s * r, v = z + c * r, y = H.height(u, v), f = this.free(u, v); if ((!f && (on || r > 2)) || y - was > 0.42 || was - y > 0.42) return on ? r - 0.45 - out : 0; if (f && !on) { on = true; out = r - 0.45; } was = y; } return on ? far - out : 0;
  }
  /** Metres to where it would come down, when `over` has found a way. */ reach = 0;
  /** It is shut in, by stones or by whatever it got between: how high it has to jump in that direction to come down on open ground within two metres, 0: it cannot. */
  over(x: number, z: number, a: number): number {
    const s = sin(a), c = cos(a), { hab: H } = this, y0 = H.height(x, z); let top = 0.2; for (let r = 0.2; r < 2.3; r += 0.2) { const u = x + s * r, v = z + c * r, y = H.height(u, v), h = H.ray(u, y + 1.1, v, 0, -1, 0, 1.04); if (y - y0 > 0.6 || y0 - y > 0.6) return 0; top = Math.max(top, (h ? h.point.y : y) - y0 + 0.1); if (top > 0.9) return 0; if (!h && r > 0.5 && this.free(u, v)) { this.reach = r + 0.1; return top * 1.25; } } return 0;
  }
  /** Is there something on both sides, and less than two and a half metres between? Who has run into such a gap after it cannot be passed. */
  narrow(x: number, z: number): boolean {
    for (let i = 0; i < 4; i++) { const u = i === 1 ? 0 : S, v = i === 0 ? 0 : i === 3 ? -S : S, n = i < 2 ? 3 : 2; let l = 1, r = 1; while (l <= n && this.free(x + u * l, z + v * l)) l++; if (l > n) continue; while (r <= n && this.free(x - u * r, z - v * r)) r++; if (r <= n) return true; } return false;
  }
  /** Metres it could go on from there, one way or another, up to 3: next to nothing in a dead end. */
  onward(x: number, z: number, a: number): number { let best = 0; for (let i = 0; i < 5 && best < 3; i++) { const b = a + (i & 1 ? 0.75 : -0.75) * ((i + 1) >> 1), s = sin(b), c = cos(b); let r = 0.5; while (r < 3.1 && this.free(x + s * r, z + c * r)) r += 0.5; if (r - 0.5 > best) best = r - 0.5; } return best; }
  /** Is the straight line between two places open? The last `but` metres do not count: a trunk stands there. */
  open(x0: number, z0: number, x1: number, z1: number, but = 0): boolean { const d = len2(x1 - x0, z1 - z0); return d <= but || this.way(x0, z0, Math.atan2(x1 - x0, z1 - z0), d - but) >= d - but - 0.01; }
  /** How much of the ground round a place is open, 0 … 1. */
  room(x: number, z: number, r = 7): number { let n = 0, all = 0; for (let q = r / 3; q <= r + 0.01; q += r / 3) for (let i = 0; i < 12; i++) { all++; if (this.free(x + sin(i * 0.5236 + q) * q, z + cos(i * 0.5236 + q) * q)) n++; } return n / all; }
  /** Trunks it could climb within r metres. */
  woods(x: number, z: number, r: number): number { const T = this.hab.trunks; let n = 0; for (const t of this.trees) if (len2(T.x[t] - x, T.z[t] - z) < r) n++; return n; }
  /** Is there a trunk within twenty-two metres that it can get to from there, not only see over a wall? */
  refuge(x: number, z: number): boolean { const T = this.hab.trunks; let tries = 0; for (const t of this.trees) { const d = len2(T.x[t] - x, T.z[t] - z); if (d < 22 && tries++ < 6 && this.walk(x, z, T.x[t], T.z[t]) < d * 1.5 + 6) return true; } return false; }
  /** Can he go straight from one place to the other, over whatever ground there is: down some steps, across a street, through no railing? */
  private goes(x0: number, z0: number, x1: number, z1: number): boolean {
    const w = this.hab.ctx.world, n = Math.max(1, Math.ceil(len2(x1 - x0, z1 - z0) / 0.3)); let was = w.groundHeight(x0, z0); for (let i = 1; i <= n; i++) { const x = x0 + ((x1 - x0) * i) / n, z = z0 + ((z1 - z0) * i) / n, y = w.groundHeight(x, z); if (Math.abs(y - was) > 0.4) return false; was = y; P.set(x, y + 0.05, z); w.resolveCapsule(P, 0.3, 1.7); if (len2(P.x - x, P.z - z) > 0.06) return false; } return true;
  }
  /**
   * Metres to walk from where he is to another place, round everything that is in the way; Infinity when there is no way, or none that he would find. He may stand on steps or on the street: then he goes to the nearest open ground first.
   * The usual search for the shortest way, square by square, those first that seem to lie on it.
   */
  walk(x0: number, z0: number, x1: number, z1: number): number {
    let i0 = -1, j0 = 0, first = 0; for (let r = 0; r < 7 && i0 < 0; r += 0.5) for (let i = 0, n = Math.max(1, Math.round(r * 6)); i < n; i++) { const a = (i / n) * 6.2832 + Math.atan2(x1 - x0, z1 - z0), x = x0 + sin(a) * r, z = z0 + cos(a) * r; if (this.free(x, z) && (r < 0.4 || this.goes(x0, z0, x, z))) { i0 = Math.floor((x - this.x0) / S); j0 = Math.floor((z - this.z0) / S); first = r; break; } } if (i0 < 0) return Infinity;
    const i1 = (x1 - this.x0) / S, j1 = (z1 - this.z0) / S, cost = new Float32Array(N * N), at: number[] = [], key: number[] = [], add = (n: number, k: number): void => { let i = at.length; at.push(n); key.push(k); while (i) { const p = (i - 1) >> 1; if (key[p] <= k) break; at[i] = at[p]; key[i] = key[p]; i = p; } at[i] = n; key[i] = k; }, est = (i: number, j: number): number => len2(i + 0.5 - i1, j + 0.5 - j1) * 1.15; cost[j0 * N + i0] = 1; add(j0 * N + i0, est(i0, j0));
    for (let seen = 0; at.length && seen < 1600; seen++) {
      const n = at[0], last = at.pop()!, k = key.pop()!; if (at.length) { let i = 0; for (;;) { let c = 2 * i + 1; if (c >= at.length) break; if (c + 1 < at.length && key[c + 1] < key[c]) c++; if (key[c] >= k) break; at[i] = at[c]; key[i] = key[c]; i = c; } at[i] = last; key[i] = k; }
      const i = n % N, j = (n - i) / N, g = cost[n]; if (len2(i + 0.5 - i1, j + 0.5 - j1) < 3) return first + (g - 1) * S + 1; for (let b = -1; b < 2; b++) for (let a = -1; a < 2; a++) { if (!a && !b) continue; const u = i + a, v = j + b; if (u < 0 || v < 0 || u >= N || v >= N) continue; const m = v * N + u, c = g + (a && b ? 1.4142 : 1); if ((cost[m] && cost[m] <= c + 1e-4) || !this.square(u, v) || (a && b && !(this.square(i, v) && this.square(u, j)))) continue; cost[m] = c; add(m, c + est(u, v)); }
    } return Infinity;
  }
  private square(i: number, j: number): boolean { return this.free(this.x0 + (i + 0.5) * S, this.z0 + (j + 0.5) * S); }
  /** 0 … 1: how far out in the field a place lies, for whoever should not run out of it. */
  edge(x: number, z: number): number { const h = SIDE / 2; return clamp((Math.max(Math.abs(x - this.x0 - h), Math.abs(z - this.z0 - h)) - h + 12) / 10, 0, 1); }
}
