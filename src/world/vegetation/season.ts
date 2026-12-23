import * as THREE from 'three';
import { BARE, dataTexture, type Kit } from './data.ts';

type RGB = [number, number, number];
/** How a species goes through the year. Colours are linear leaf albedo; the turned colours are for the peak week in Atlanta. */
interface Look {
  /** Three hues the crowns of this species turn to; every tree gets its own mix, the third is rare. */
  a: RGB; b: RGB; c: RGB;
  /** When it turns relative to the others (above 1 = early) and the share of leaves an early tree has already dropped at the peak. */
  turn: number; drop: number;
  /** Leaves in deep winter, 0 bare … 1 evergreen. */
  winter: number; gloss: number; trans: number;
  /** Correction of the tile colour toward summer foliage of the species. */ green?: RGB;
  /** Share of branches in flower. */
  spring?: number; summer?: number; flowers?: [RGB, number, RGB, number, RGB];
}
const WHITE: RGB = [0.76, 0.75, 0.70], PINK: RGB = [0.68, 0.30, 0.42], ROSE: RGB = [0.58, 0.075, 0.20], LILAC: RGB = [0.46, 0.27, 0.52], CORAL: RGB = [0.70, 0.15, 0.13], BLUSH: RGB = [0.78, 0.60, 0.63], CREAM: RGB = [0.56, 0.495, 0.345];
const EVER = { a: [0.1, 0.1, 0.03] as RGB, b: [0.1, 0.1, 0.03] as RGB, c: [0.1, 0.1, 0.03] as RGB, turn: 0, drop: 0, winter: 1 };
const LOOK: Record<string, Look> = {
  white_oak: { a: [0.202, 0.076, 0.030], b: [0.170, 0.090, 0.037], c: [0.128, 0.112, 0.034], turn: 0.94, drop: 0.24, winter: 0, gloss: 0.12, trans: 0.55 },
  willow_oak: { a: [0.225, 0.135, 0.040], b: [0.165, 0.095, 0.035], c: [0.108, 0.118, 0.033], turn: 0.70, drop: 0.16, green: [0.92, 1.0, 0.95], winter: 0, gloss: 0.18, trans: 0.5 },
  red_maple: { a: [0.371, 0.089, 0.030], b: [0.360, 0.165, 0.036], c: [0.300, 0.034, 0.022], turn: 1.12, drop: 0.36, winter: 0, gloss: 0.12, trans: 0.7 },
  sugar_maple: { a: [0.420, 0.192, 0.034], b: [0.408, 0.246, 0.043], c: [0.360, 0.110, 0.029], turn: 1.10, drop: 0.30, winter: 0, gloss: 0.12, trans: 0.7 },
  tulip: { a: [0.392, 0.238, 0.048], b: [0.320, 0.190, 0.044], c: [0.245, 0.215, 0.044], turn: 1.16, drop: 0.5, winter: 0, gloss: 0.12, trans: 0.75 },
  sweetgum: { a: [0.330, 0.150, 0.036], b: [0.260, 0.080, 0.034], c: [0.190, 0.034, 0.032], turn: 1.0, drop: 0.3, winter: 0, gloss: 0.18, trans: 0.65 },
  beech: { a: [0.340, 0.205, 0.047], b: [0.250, 0.135, 0.040], c: [0.215, 0.195, 0.044], turn: 0.98, drop: 0.14, winter: 0, gloss: 0.12, trans: 0.75 },
  dogwood: { a: [0.205, 0.048, 0.030], b: [0.215, 0.080, 0.034], c: [0.130, 0.092, 0.032], turn: 1.2, drop: 0.32, winter: 0, gloss: 0.08, trans: 0.65, spring: 0.9, flowers: [WHITE, 0.86, WHITE, 0.86, PINK] },
  crape: { a: [0.330, 0.115, 0.032], b: [0.345, 0.180, 0.036], c: [0.240, 0.055, 0.028], turn: 1.08, drop: 0.32, winter: 0, gloss: 0.2, trans: 0.65, summer: 0.55, flowers: [ROSE, 0.36, WHITE, 0.62, PINK] },
  cherry: { a: [0.330, 0.170, 0.040], b: [0.265, 0.100, 0.034], c: [0.205, 0.165, 0.038], turn: 1.18, drop: 0.5, winter: 0, gloss: 0.12, trans: 0.7, spring: 0.92, flowers: [BLUSH, 0.6, WHITE, 0.8, PINK] },
  magnolia: { ...EVER, gloss: 0.95, trans: 0.12, summer: 0.075, flowers: [CREAM, 1, CREAM, 1, CREAM] }, holly: { ...EVER, gloss: 0.85, trans: 0.12 }, pine: { ...EVER, green: [0.70, 0.90, 0.82], gloss: 0.30, trans: 0.35 }, cedar: { ...EVER, gloss: 0.10, trans: 0.2 },
  box: { ...EVER, green: [1.22, 1.20, 0.92], gloss: 0.16, trans: 0.36 }, dwarf: { ...EVER, green: [1.20, 1.16, 0.95], gloss: 0.12, trans: 0.36 }, laurel: { ...EVER, green: [1.10, 1.10, 0.95], gloss: 0.5, trans: 0.28 }, ivy: { ...EVER, gloss: 0.4, trans: 0.3 },
  azalea: { ...EVER, a: [0.10, 0.075, 0.03], turn: 0.4, gloss: 0.2, trans: 0.45, spring: 0.93, flowers: [WHITE, 0.30, ROSE, 0.62, CORAL] },
};
/** Foot of the trunk: how far the roots spread, how much moss, how much pale lichen. */
const FOOT: Record<string, [number, number, number]> = {
  white_oak: [1, 0.62, 0.75], willow_oak: [1.05, 0.55, 0.4], red_maple: [0.9, 0.55, 0.7], sugar_maple: [1.15, 0.5, 0.5], tulip: [0.8, 0.48, 0.42], sweetgum: [0.85, 0.48, 0.38], beech: [1.2, 0.62, 0.62], dogwood: [0.55, 0.5, 0.55], crape: [0.25, 0.12, 0.1], cherry: [0.75, 0.42, 0.5], magnolia: [0.85, 0.38, 0.5], holly: [0.65, 0.4, 0.6], pine: [0.45, 0.22, 0.12], cedar: [0.95, 0.32, 0.38],
};
const COLS = 14;

/** Writes the species table for the current season weights. Returns the texture used by every plant shader. */
export class SeasonTable {
  readonly texture: THREE.DataTexture; private d: Float32Array; private last = new THREE.Vector4(-1, -1, -1, -1); private looks: Look[];
  constructor(private kit: Kit) { this.d = new Float32Array(COLS * 4 * kit.species.length); this.texture = dataTexture(this.d, COLS, kit.species.length); this.looks = kit.species.map((s) => LOOK[s.name] ?? { ...EVER, gloss: 0.2, trans: 0.4 }); }

  /** True when the season moved enough to change the picture (then the impostors need new pictures too). */
  update(w: THREE.Vector4, force = false): boolean {
    if (!force && Math.abs(w.x - this.last.x) + Math.abs(w.y - this.last.y) + Math.abs(w.z - this.last.z) + Math.abs(w.w - this.last.w) < 0.012) return false; this.last.copy(w);
    const { kit, d } = this, [sp, su, au, wi] = [w.x, w.y, w.z, w.w], T = (n: string) => kit.tileIndex(n), T2 = (n: string) => (T(`${n}_1`) >= 0 ? T(`${n}_1`) : T(`${n}_0`));
    kit.species.forEach((s, i) => {
      const L = this.looks[i], o = i * COLS * 4, bark = kit.bark[s.bark], put = (c: number, ...v: number[]) => d.set(v, o + c * 4), decid = 1 - L.winter, fresh = sp * decid, hard = L.winter >= 0.5;
      // April leaves are small, thin and yellow-green; by July they are thick and dark
      put(0, (L.green?.[0] ?? 1) * 0.95 * (1 + 0.62 * fresh + 0.10 * au * (hard ? 0 : 1) - 0.06 * wi), (L.green?.[1] ?? 1) * 0.94 * (1 + 0.52 * fresh), (L.green?.[2] ?? 1) * 1.12 * (1 + 0.12 * fresh - 0.08 * au), hard ? 1 : Math.max(0, 1 - 0.22 * sp - wi * (1 - L.winter) * 1.02));
      put(1, ...L.a, L.turn * Math.min(1, au + (hard ? 0 : wi * 1.2))); put(2, ...L.b, 0); put(3, ...L.c, L.drop * Math.min(1, au));
      const bloom = (L.spring ?? 0) * THREE.MathUtils.smoothstep(sp, 0.35, 0.95) + (L.summer ?? 0) * THREE.MathUtils.smoothstep(su, 0.4, 0.95); put(4, bloom, L.gloss, L.trans * (1 + 0.25 * fresh), s.name === 'crape' ? 0.42 : 0.85);
      const b = T(`b_${s.name}_0`), bare = BARE[s.name]; put(5, T(`${s.name}_0`), T2(s.name), b >= 0 ? b : T(`${s.name}_0`), b >= 0 ? T2(`b_${s.name}`) : T2(s.name));
      const bt = bare ? T(bare[0]) : -1, bb = bare ? T(`${bare[1]}_0`) : -1, bb2 = bare ? T2(bare[1]) : -1, ft = T(`${s.name}_bloom_0`), fb = T(`b_${s.name}_bloom_0`); put(6, bt, bt, bb, bb2); put(7, ft, ft, fb >= 0 ? fb : ft, fb >= 0 ? fb : ft); put(13, s.bark, bark.width, 0, 0);
      const f = L.flowers ?? [WHITE, 1, WHITE, 1, WHITE]; put(8, ...f[0], f[1]); put(9, ...f[2], f[3]); put(10, ...f[4], 1); put(11, ...bark.rgb, 0); const g = FOOT[s.name] ?? [0.5, 0.4, 0.4]; put(12, g[0], bark.relief, g[1], g[2]);
    });
    this.texture.needsUpdate = true; return true;
  }
}
