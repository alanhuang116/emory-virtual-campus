import { DataUtils, Vector3 } from 'three';
import type { WeatherId } from '../core/types.ts';

/**
 * The light of the sky, measured in advance.
 *
 * What a sky sheds on the ground depends on the weather, the height of the sun, the haze of the season and the moon, and under a closed deck on how thick it is just here (`Clouds.deck`). tools/sky/bake_light.mjs lets the
 * shaders that paint the sky run through all of that once and adds up what they shine; here it is looked up. So the light is the same on every device, it is there from the
 * first moment on, and nobody has to ask the graphics card for it: on a busy phone the answer takes two whole pictures, and the page would stand still meanwhile.
 */
export const KINDS: WeatherId[] = ['clear', 'partly', 'overcast', 'rain', 'storm', 'fog', 'snow'];
/** Heights of the sun in degrees, haze of the season, and heights of the moon for which there are entries. */
export const HEIGHTS = [-16, -14, -12, -10, -8, -7, -6, -5, -4, -3, -2, -1, 0, 0.75, 1.5, 3, 5, 8, 11, 15, 20, 26, 33, 42, 53, 66, 80], HAZES = [0.06, 0.135, 0.21], MOONS = [3, 8, 16, 28, 45, 65, 85];
/** Numbers in an entry, all red, green, blue: nine SH coefficients of the upper hemisphere with the sun or the moon above +x; colour along the horizon, and what is added toward the sun; what the clear sky and what sky and clouds together shed on level ground. */
export const PARTS = 39;
/** Every entry is kept as the logarithm of its brightness and its numbers relative to that: at dusk the light halves with every degree. */
const ROW = PARTS + 1, SUNS = KINDS.length * HAZES.length * HEIGHTS.length, NIGHTS = SUNS + KINDS.length * MOONS.length;
/** Rows of the table: the sun for each weather, haze and height; the moon at full brightness 1 for each weather and height; the city and the sky of a moonless night for each weather, seen as they stand. */
export const ROWS = NIGHTS + KINDS.length;
/** The last bits of the 16 bit numbers are not worth their way: 0.4 % is exact enough. */
export const DROP = 3;

export interface Light { sh: Float32Array; far: Float32Array; lobe: Float32Array; clear: Vector3; under: Vector3 }
export const dark = (): Light => ({ sh: new Float32Array(27), far: new Float32Array(3), lobe: new Float32Array(3), clear: new Vector3(), under: new Vector3() });

/** Turns nine coefficients (r, g, b each) about the vertical: what stood above +x then stands above (x, z). */
export function turn(c: Float32Array, x: number, z: number): void {
  for (let i = 0; i < 3; i++) {
    const a = c[9 + i], b = c[6 + i]; c[9 + i] = x * a - z * b; c[6 + i] = z * a + x * b; const p = c[12 + i], q = c[15 + i]; c[12 + i] = x * p - z * q; c[15 + i] = z * p + x * q;
    const zz = 0.630784 * c[18 + i], xx = 0.546274 * c[24 + i] - 0.315392 * c[18 + i], xz = 0.546274 * c[21 + i], yy = -xx - zz, X = x * x * xx - 2 * x * z * xz + z * z * zz, Z = z * z * xx + 2 * x * z * xz + x * x * zz;
    c[18 + i] = Z / 0.630784; c[21 + i] = (x * z * (xx - zz) + (x * x - z * z) * xz) / 0.546274; c[24 + i] = (X - yy) / 1.092548;
  }
}

export class SkyLight {
  private rows: Float32Array; private sum = new Float32Array(PARTS); private one = new Float32Array(ROW);
  constructor(bytes: ArrayBuffer) {
    const b = new Uint8Array(bytes), n = ROWS, m = n * PARTS; if (b.length !== 2 * m) throw new Error('sky/light.bin.gz does not fit: run tools/sky/bake_light.mjs'); const r = (this.rows = new Float32Array(n * ROW)), h = new Uint16Array(m);
    let v = 0; for (let p = 0, o = 0; p < PARTS; p++) for (let e = 0; e < n; e++, o++) { v = (v + b[o] + 256 * b[m + o]) & 0xffff; h[e * PARTS + p] = v << DROP; } // differences between neighbours, low bytes before high ones
    for (let e = 0; e < n; e++) { let s = 1e-7; for (let i = 0; i < 3; i++) s += Math.max(0, DataUtils.fromHalfFloat(h[e * PARTS + i])) + Math.max(0, DataUtils.fromHalfFloat(h[e * PARTS + 36 + i])); r[e * ROW] = Math.log(s); for (let i = 0; i < PARTS; i++) r[e * ROW + 1 + i] = DataUtils.fromHalfFloat(h[e * PARTS + i]) / s; }
  }
  private mix(e: number, w: number): void { const { one, rows } = this; if (w > 0) for (let i = 0, o = e * ROW; i < ROW; i++) one[i] += rows[o + i] * w; }
  /** The clear sky above does not care how thick the clouds are. */
  private add(w: number, deck: number): void { const { one, sum } = this, s = Math.exp(one[0]) * w, d = s * deck; for (let i = 0; i < PARTS; i++) sum[i] += one[i + 1] * (i < 33 || i > 35 ? d : s); }
  private pass(out: Light, x: number, z: number, share: number): void {
    const { sum } = this, l = Math.hypot(x, z) || 1; turn(sum, x / l, z / l); for (let i = 0; i < 27; i++) out.sh[i] += sum[i];
    for (let i = 0; i < 3; i++) { out.far[i] += sum[27 + i]; out.lobe[i] += sum[30 + i] * share; } out.clear.x += sum[33]; out.clear.y += sum[34]; out.clear.z += sum[35]; out.under.x += sum[36]; out.under.y += sum[37]; out.under.z += sum[38]; sum.fill(0);
  }
  /**
   * `kinds`: how much of each weather there is, `decks`: how bright its deck shines just here (`Clouds.deck`). `sun` and `moon` point toward them, `alt` is the height of the sun in degrees, `moonlight` the light of the moon on a surface that faces it, `night` how much the lights of the city count.
   */
  read(out: Light, kinds: ArrayLike<number>, decks: ArrayLike<number>, alt: number, haze: number, sun: Vector3, moon: Vector3, moonlight: number, night: number): void {
    out.sh.fill(0); out.far.fill(0); out.lobe.fill(0); out.clear.set(0, 0, 0); out.under.set(0, 0, 0); const { one } = this, H = HEIGHTS.length, A = HAZES.length;
    let i = 0; while (i < H - 2 && alt > HEIGHTS[i + 1]) i++; const t = Math.min(1, Math.max(0, (alt - HEIGHTS[i]) / (HEIGHTS[i + 1] - HEIGHTS[i]))); let j = 0; while (j < A - 2 && haze > HAZES[j + 1]) j++; const f = Math.min(1, Math.max(0, (haze - HAZES[j]) / (HAZES[j + 1] - HAZES[j])));
    for (let k = 0; k < KINDS.length; k++) { if (!(kinds[k] > 1e-3)) continue; const e = (k * A + j) * H + i; one.fill(0); this.mix(e, (1 - t) * (1 - f)); this.mix(e + 1, t * (1 - f)); this.mix(e + H, (1 - t) * f); this.mix(e + H + 1, t * f); this.add(kinds[k], decks[k]); }
    this.pass(out, sun.x, sun.z, moonlight > 0 ? 0 : 1);
    if (night > 0) { for (let k = 0; k < KINDS.length; k++) if (kinds[k] > 1e-3) { one.fill(0); this.mix(NIGHTS + k, 1); this.add(kinds[k] * night, 1); } this.pass(out, 1, 0, 0); } if (!(moonlight > 0)) return;
    const h = (Math.asin(Math.min(1, moon.y)) * 180) / Math.PI, M = MOONS.length; let m = 0; while (m < M - 2 && h > MOONS[m + 1]) m++; const u = Math.min(1, Math.max(0, (h - MOONS[m]) / (MOONS[m + 1] - MOONS[m])));
    for (let k = 0; k < KINDS.length; k++) { if (!(kinds[k] > 1e-3)) continue; const e = SUNS + k * M + m; one.fill(0); this.mix(e, 1 - u); this.mix(e + 1, u); this.add(kinds[k] * moonlight, decks[k]); }
    this.pass(out, moon.x, moon.z, 1);
  }
}
