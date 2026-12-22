import type { AssetLoader, WorldQuery } from '../../core/types.ts';
import type { WorldInfo } from '../terrainData.ts';
import { clamp, cos, len2, len3, sin, type Pause } from './num.ts';

/**
 * Bark and boughs as the vegetation module draws them: the same files and the same formulas as WOOD_VERT in vegetation/shaders.ts,
 * so that claws meet bark and birds sit on branches that are there. Only trees of the core area are kept.
 */
interface ModelInfo { id: string; kind: string; H: number; rc: number; b8: number; dbh: number; E: number; Y: number; wood0: number; tubes: number; ribbons: number }
interface Kind { m: ModelInfo; /** rows of 14: end a, end b, radius a, radius b, tangent a, tangent b; from the ground up */ trunk: Float64Array; segs: number; /** rows of 7: place, direction, radius of level boughs */ perch: Float32Array; perches: number }
const TAU = Math.PI * 2, CELL = 16, RING = 3;
const hash = (a: number, b: number, s: number): number => { let n = Math.imul(Math.round(a * 20), 374761393) + Math.imul(Math.round(b * 20), 668265263) + Math.imul(s, 1274126177); n = Math.imul(n ^ (n >>> 13), 1274126177); n ^= n >>> 16; return (n >>> 0) / 4294967296; };
function unoct(v: number, o: number[]): number[] { let x = (v & 255) / 127.5 - 1, z = ((v >>> 8) & 255) / 127.5 - 1; const y = 1 - Math.abs(x) - Math.abs(z), t = Math.max(-y, 0); x += x >= 0 ? -t : t; z += z >= 0 ? -t : t; const l = len3(x, y, z) || 1; o[0] = x / l; o[1] = y / l; o[2] = z / l; return o; }

export class Trunks {
  n = 0; x!: Float64Array; y!: Float64Array; z!: Float64Array; h!: Float32Array; r!: Float32Array; model!: Uint8Array; base!: Uint8Array;
  /** radius at breast height; height up to which the trunk is bare enough to run on (0: nothing to climb) */ girth!: Float32Array; bare!: Float32Array;
  private kinds: Kind[] = []; private cells = new Map<number, number[]>();

  async load(assets: AssetLoader, world: Pick<WorldQuery, 'groundHeight'>, pause?: Pause): Promise<void> {
    const w = await assets.json<WorldInfo>('world/world.json'), N = w.trees.count, V = 'vegetation/', [tb, pb, js, mb] = await Promise.all([assets.bytes(w.trees.file), assets.bytes(V + 'placement.bin.gz').catch(() => null), assets.json<{ models: ModelInfo[] }>(V + 'models.json').catch(() => null), assets.bytes(V + 'models.bin.gz').catch(() => null)]);
    const f = new Float32Array(tb, 0, N * 5), fits = !!pb && !!js && !!mb && new Uint32Array(pb, 0, 1)[0] === N, core: number[] = [], X: number[] = [], Y: number[] = [], Z: number[] = [];
    // trees that placement.bin.gz moves beside a walk (decimetres, core trees come first) or takes out (model 255), exactly as in vegetation.ts: turn and seed of a tree hang on its final place
    const K = w.trees.core, gone = fits ? new Uint8Array(pb!, 8, N) : null, foot = fits && pb!.byteLength >= 8 + 3 * N + 2 * K ? new Int8Array(pb!, 8 + 3 * N, 2 * K) : null;
    for (let i = 0; i < N; i++) {
      if (!(i & 255)) await pause?.(); if (gone?.[i] === 255) continue; let x = f[i], z = f[N + i], y = f[2 * N + i]; if (foot && i < K && (foot[i] || foot[K + i])) { const g = world.groundHeight(x, z); x += foot[i] / 10; z += foot[K + i] / 10; y += world.groundHeight(x, z) - g; }
      if (x > -620 && x < 820 && z > -960 && z < 480) { core.push(i); X.push(x); Y.push(y); Z.push(z); }
    }
    await pause?.(); const n = core.length, pick = (k: number): Float32Array => Float32Array.from(core, (i) => f[k * N + i]); this.x = Float64Array.from(X); this.y = Float64Array.from(Y); this.z = Float64Array.from(Z); this.h = pick(3); this.r = pick(4); this.girth = new Float32Array(n); this.bare = new Float32Array(n);
    const byte = (k: number): Uint8Array => { const a = fits && pb!.byteLength >= 8 + (k + 1) * N ? new Uint8Array(pb!, 8 + k * N, N) : null; return Uint8Array.from(core, (i) => a?.[i] ?? 0); }; this.model = byte(0); this.base = byte(2);
    if (fits) { const raw = new Uint32Array(mb!); for (const m of js!.models) { await pause?.(); this.kinds.push(this.digest(m, raw)); } }
    for (let i = 0; i < n; i++) {
      if (!(i & 127)) await pause?.();
      const k = this.kinds[this.model[i]]; if (k) { const s = this.scale(i, S); this.girth[i] = (k.m.dbh / 2) * Math.sqrt(s.sx * s.sy); this.bare[i] = k.m.id === 'crape' || !k.segs ? 0 : Math.min(9, s.yt * s.sy * 0.92, (k.trunk[(k.segs - 1) * 14 + 4] < s.yb ? s.yt : 99) * s.sy); } else { this.girth[i] = 0.012 * this.h[i]; this.bare[i] = Math.min(6, this.h[i] * 0.3); }
      const c = this.key(this.x[i], this.z[i]), l = this.cells.get(c); if (l) l.push(i); else this.cells.set(c, [i]);
    }
    this.n = n;
  }
  private key(x: number, z: number): number { return (Math.floor(x / CELL) + 512) * 1024 + Math.floor(z / CELL) + 512; }
  /** Trees whose foot lies within r of a point, into `out` (reused); returns their number. */
  near(x: number, z: number, r: number, out: number[]): number {
    let n = 0; for (let cx = Math.floor((x - r) / CELL); cx <= Math.floor((x + r) / CELL); cx++) for (let cz = Math.floor((z - r) / CELL); cz <= Math.floor((z + r) / CELL); cz++) { const l = this.cells.get((cx + 512) * 1024 + cz + 512); if (l) for (const i of l) { const dx = this.x[i] - x, dz = this.z[i] - z; if (dx * dx + dz * dz < r * r) out[n++] = i; } } out.length = n; return n;
  }
  /** How plants.ts fits a model to the measured tree. */
  scale(i: number, o: Fit): Fit {
    const m = this.kinds[this.model[i]].m, sy = clamp(this.h[i] / m.H, 0.3, 2.2), x = this.x[i], z = this.z[i], b = this.base[i] / 255; o.sy = sy; o.sx = clamp(this.r[i] / m.rc, 0.42 * sy, 2.4 * sy); const yaw = hash(x, z, 1) * 6.2832; o.c = cos(yaw); o.s = sin(yaw); o.seed = hash(x, z, 2);
    const low = b ? Math.max(1, Math.round(Math.min(0.9, b) * 255)) : 0; o.yb = m.b8 * m.H; o.yt = low ? (low / 255) * m.H : o.yb; o.k0 = o.yt / Math.max(o.yb, 0.01); o.k1 = (m.H - o.yt) / Math.max(m.H - o.yb, 0.01); return o;
  }
  /** Unpacks the main stem and the boughs one could sit on. */
  private digest(m: ModelInfo, raw: Uint32Array): Kind {
    const X = (v: number): number => (v / 65535 - 0.5) * 2 * m.E, Y = (v: number): number => (v / 65535) * m.Y - 1, stem: number[][] = [], per: number[][] = [], fat: number[][] = [], a = [0, 0, 0], b = [0, 0, 0]; if (m.kind !== 'tree') return { m, trunk: new Float64Array(0), segs: 0, perch: new Float32Array(0), perches: 0 };
    for (let k = m.wood0 * 8, e = k + (m.tubes + m.ribbons) * 128; k < e; k += 8) {
      if (!raw[k + 3]) continue; const p = [X(raw[k] & 65535), Y(raw[k] >>> 16), X(raw[k + 1] & 65535), X(raw[k + 1] >>> 16), Y(raw[k + 2] & 65535), X(raw[k + 2] >>> 16), ((raw[k + 3] & 65535) / 65535) * 2, ((raw[k + 3] >>> 16) / 65535) * 2]; unoct(raw[k + 4] & 65535, a); unoct(raw[k + 4] >>> 16, b);
      if (p[6] + p[7] > 0.09) fat.push(p); if ((raw[k + 6] >>> 24) & 1) { if (p[4] > p[1]) stem.push([...p, ...a, ...b]); continue; }
      const dx = p[3] - p[0], dy = p[4] - p[1], dz = p[5] - p[2], l = len3(dx, dy, dz), r = (p[6] + p[7]) / 2, out = len2(p[0] + p[3], p[2] + p[5]) / 2; if (l > 0.12 && Math.abs(dy) < l * 0.42 && r > 0.006 && r < 0.05 && out > m.rc * 0.3) per.push([(p[0] + p[3]) / 2 + (a[0] - b[0]) * l * 0.125, (p[1] + p[4]) / 2 + (a[1] - b[1]) * l * 0.125, (p[2] + p[5]) / 2 + (a[2] - b[2]) * l * 0.125, dx / l, dy / l, dz / l, r]);
    }
    stem.sort((p, q) => p[1] - q[1]); const line: number[][] = []; for (const s of stem) { const t = line[line.length - 1]; if (!t || (s[1] >= t[4] - 0.02 && len2(s[0] - t[3], s[2] - t[5]) < 0.2)) line.push(s); else if (line.length > 3 && s[1] > t[1] + 0.3) break; }
    // a bird needs room: nothing thick may stand where its body would be
    const room = (p: number[]): boolean => fat.every((f) => { const x = p[0], y = p[1] + 0.1, z = p[2], ux = f[3] - f[0], uy = f[4] - f[1], uz = f[5] - f[2], t = clamp(((x - f[0]) * ux + (y - f[1]) * uy + (z - f[2]) * uz) / (ux * ux + uy * uy + uz * uz || 1), 0, 1); return len3(x - f[0] - ux * t, y - f[1] - uy * t, z - f[2] - uz * t) > (f[6] + f[7]) / 2 + 0.13; });
    per.sort((p, q) => p[1] - q[1]); const step = Math.max(1, per.length / 110), keep: number[][] = []; for (let i = 0; i < per.length && keep.length < 60; i += step) { const p = per[Math.floor(i)]; if (room(p)) keep.push(p); }
    return { m, trunk: Float64Array.from(line.flat()), segs: line.length, perch: Float32Array.from(keep.flat()), perches: keep.length };
  }
  kind(i: number): Kind | undefined { return this.kinds[this.model[i]]; }
  /** The k-th bough of tree i to sit on: writes place (on top of the wood), direction and the amplitude of its sway; false when there is none. */
  bough(i: number, k: number, o: Float64Array): boolean {
    const d = this.kinds[this.model[i]]; if (!d?.perches) return false; const f = this.scale(i, S), p = d.perch, j = (k % d.perches) * 7, x = p[j] * f.sx, y0 = p[j + 1], z = p[j + 2] * f.sx, y = (y0 < f.yb ? y0 * f.k0 : f.yt + (y0 - f.yb) * f.k1) * f.sy, r = p[j + 6] * Math.sqrt(f.sx * f.sy), H = d.m.H * f.sy, u = clamp(y / H, 0, 1);
    o[0] = this.x[i] + f.c * x + f.s * z; o[1] = this.y[i] + y + r; o[2] = this.z[i] + f.c * z - f.s * x; const dx = p[j + 3] * f.sx, dz = p[j + 5] * f.sx, l = len2(dx, dz) || 1; o[3] = (f.c * dx + f.s * dz) / l; o[4] = (f.c * dz - f.s * dx) / l; o[5] = Math.min(len2(x, z) * 0.03, 0.26) + u * u * H * 0.011; o[6] = y; return true;
  }
}
interface Fit { sx: number; sy: number; c: number; s: number; seed: number; yb: number; yt: number; k0: number; k1: number }
const S: Fit = { sx: 1, sy: 1, c: 1, s: 0, seed: 0, yb: 0, yt: 0, k0: 1, k1: 1 };

/** The skin of one trunk. Heights h count from the foot, azimuth a names the side: direction (sin a, 0, cos a). */
export class Bark {
  id = -1; x = 0; y = 0; z = 0; top = 0; girth = 0.2; private n = 0; private seed = 0;
  /** per ring: height, centre x, z, radius, then the two axes angles are counted from, and the tangent */ private ring = new Float64Array(64 * 13);
  private p0 = new Float64Array(3); private p1 = new Float64Array(3); private q0 = new Float64Array(3); private q1 = new Float64Array(3);

  set(t: Trunks, i: number): this {
    if (this.id === i) return this; this.id = i; this.x = t.x[i]; this.y = t.y[i]; this.z = t.z[i]; this.top = t.bare[i]; this.girth = t.girth[i]; const k = t.kind(i), R = this.ring; this.n = 0;
    if (!k?.segs) { for (const h of [-0.5, 0, 0.5, 1, 9]) { R.set([h, 0, 0, this.girth, 1, 0, 0, 0, 0, -1, 0, 1, 0], this.n++ * 13); } return this; }
    const f = t.scale(i, S), s = k.trunk, w = (o: number[], y: number, v: number): number[] => { const q = clamp(v < f.yb ? f.k0 : f.k1, 0.65, 1.5), x = o[0] * f.sx, z = o[2] * f.sx, yy = o[1] * f.sy * q, l = len3(x, yy, z) || 1; void y; return [(f.c * x + f.s * z) / l, yy / l, (f.c * z - f.s * x) / l]; }, rs = Math.sqrt(f.sx * f.sy); this.seed = f.seed; const lift = (y: number): number => (y < f.yb ? y * f.k0 : f.yt + (y - f.yb) * f.k1) * f.sy;
    for (let g = 0; g < k.segs && this.n < 60; g++) {
      const o = g * 14, ax = s[o] * f.sx, az = s[o + 2] * f.sx, bx = s[o + 3] * f.sx, bz = s[o + 5] * f.sx, a = [f.c * ax + f.s * az, lift(s[o + 1]), f.c * az - f.s * ax], b = [f.c * bx + f.s * bz, lift(s[o + 4]), f.c * bz - f.s * bx], ta = w([s[o + 8], s[o + 9], s[o + 10]], 0, s[o + 1]), tb = w([s[o + 11], s[o + 12], s[o + 13]], 0, s[o + 4]), len = len3(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
      for (let q = 0; q < RING; q++) {
        const u = q / 2, T = [0, 1, 2].map((c) => ta[c] + (tb[c] - ta[c]) * u), l = len3(T[0], T[1], T[2]), P = [0, 1, 2].map((c) => a[c] + (b[c] - a[c]) * u + (q === 1 ? (ta[c] - tb[c]) * len * 0.125 : 0)); for (let c = 0; c < 3; c++) T[c] /= l;
        // angles are counted from cross( T, up ) with up = the turned z axis, as in the shader
        const ux = f.s, uz = f.c; let xx = T[1] * uz, xy = T[2] * ux - T[0] * uz, xz = -T[1] * ux; const m = len3(xx, xy, xz) || 1; xx /= m; xy /= m; xz /= m; if (this.n && P[1] < R[(this.n - 1) * 13] + 1e-4) continue;
        R.set([P[1], P[0], P[2], (s[o + 6] + (s[o + 7] - s[o + 6]) * u) * rs, xx, xy, xz, xy * T[2] - xz * T[1], xz * T[0] - xx * T[2], xx * T[1] - xy * T[0], T[0], T[1], T[2]], this.n++ * 13);
      }
      if (s[o + 4] * f.k0 * f.sy > 12) break;
    }
    return this;
  }
  private one(k: number, a: number, o: Float64Array): void {
    const R = this.ring, i = k * 13, dx = sin(a), dz = cos(a), t = dx * R[i + 10] + dz * R[i + 12]; let nx = dx - R[i + 10] * t, ny = -R[i + 11] * t, nz = dz - R[i + 12] * t; const l = 1 / len3(nx, ny, nz); nx *= l; ny *= l; nz *= l;
    const ph = Math.atan2(nx * R[i + 7] + ny * R[i + 8] + nz * R[i + 9], nx * R[i + 4] + ny * R[i + 5] + nz * R[i + 6]), y = R[i], fl = Math.exp(-Math.max(y, 0) / (0.9 * R[i + 3] + 0.12)), r = R[i + 3] * (1 + fl * (0.42 + 0.34 * sin(ph * 5 + this.seed * 20) * sin(ph * 2 + this.seed * 9)) + 0.045 * sin(ph * 3 + y * 0.8 + this.seed * 6)); o[0] = this.x + R[i + 1] + nx * r; o[1] = this.y + y + ny * r; o[2] = this.z + R[i + 2] + nz * r;
  }
  private below(h: number): number { const R = this.ring; let k = 0; while (k < this.n - 2 && R[(k + 1) * 13] <= h) k++; return k; }
  /** Point on the bark. */
  at(h: number, a: number, o: Float64Array): Float64Array { const k = this.below(h), R = this.ring, h0 = R[k * 13], u = clamp((h - h0) / (R[k * 13 + 13] - h0), 0, 1); this.one(k, a, this.p0); this.one(k + 1, a, this.p1); for (let c = 0; c < 3; c++) o[c] = this.p0[c] + (this.p1[c] - this.p0[c]) * u; return o; }
  /** Centre of the trunk at height h: x and z. */
  centre(h: number, o: Float64Array): Float64Array { const k = this.below(h), R = this.ring, i = k * 13, u = clamp((h - R[i]) / (R[i + 13] - R[i]), 0, 1); o[0] = this.x + R[i + 1] + (R[i + 14] - R[i + 1]) * u; o[1] = this.y + h; o[2] = this.z + R[i + 2] + (R[i + 15] - R[i + 2]) * u; return o; }
  /** Mean radius at height h, with the flare of the foot. */
  radius(h: number): number { const k = this.below(h), R = this.ring, i = k * 13, u = clamp((h - R[i]) / (R[i + 13] - R[i]), 0, 1), r = R[i + 3] + (R[i + 16] - R[i + 3]) * u; return r * (1 + 0.42 * Math.exp(-Math.max(h, 0) / (0.9 * r + 0.12))); }
  /** Azimuth of a point in the world, seen from the axis at its height. */
  side(x: number, y: number, z: number): number { const c = this.centre(y - this.y, this.q0); return Math.atan2(x - c[0], z - c[2]); }
  /** Point, outward normal and the direction "up along the bark" at (h, a): 9 numbers. */
  frame(h: number, a: number, o: Float64Array): void {
    const r = Math.max(0.05, this.radius(h)), e = 0.035, d = Math.min(0.5, e / r), { q0, q1 } = this; this.at(h + e, a, q1); this.at(h - e, a, q0); let ux = q1[0] - q0[0], uy = q1[1] - q0[1], uz = q1[2] - q0[2], l = 1 / len3(ux, uy, uz); ux *= l; uy *= l; uz *= l; this.at(h, a + d, q1); this.at(h, a - d, q0); const sx = q1[0] - q0[0], sy = q1[1] - q0[1], sz = q1[2] - q0[2];
    let nx = sy * uz - sz * uy, ny = sz * ux - sx * uz, nz = sx * uy - sy * ux; l = 1 / len3(nx, ny, nz); nx *= l; ny *= l; nz *= l; this.at(h, a, q0); o[0] = q0[0]; o[1] = q0[1]; o[2] = q0[2]; o[3] = nx; o[4] = ny; o[5] = nz; o[6] = ux; o[7] = uy; o[8] = uz;
  }
}
export { TAU };
