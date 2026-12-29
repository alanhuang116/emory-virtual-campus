import type { GameContext, WorldQuery } from '../../../core/types.ts';
import { pace } from '../../../core/pace.ts';
import { G } from '../../../render/globals.ts';
import { plainHeight } from '../../../world/cushion.ts';
import { fitted } from '../../../world/vegetation/fitted.ts';
import { TRUNK, unoct, unpackShapes, type Shape } from '../../../world/vegetation/shapes.ts';
import { forest, type Forest } from '../../../world/vegetation/woods.ts';

/**
 * The trees of the campus for whoever aims at one or walks up to it: which one it is, and where its trunk and its boughs are as they are drawn.
 * Nothing here is drawn or changed. The numbers are the ones that src/world/vegetation.ts (`shape`) and the shaders of the plants use; whoever changes them there must do it here as well.
 */
interface Model extends Shape { id: string; kind: string; sp: number; H: number; rc: number; b8: number; dbh: number; /** Twigs that stand for one of its boughs near by, and how long they are, metres. */ nt: number; tw: number; /** How deep its bark is furrowed, metres. */ deep: number }
type V3 = { x: number; y: number; z: number };

/** One of them. `x`, `y`, `z`: its foot in the world; everything else counts from there, in the directions of the world, in metres. */
export interface Tree {
  /** Its place in the list of trees. */ readonly i: number; readonly x: number; readonly y: number; readonly z: number;
  /** As the list has it: height, radius of the crown, how much of the height is bare trunk. */ readonly h: number; readonly r: number; readonly bare: number;
  /** The kind that it wears: name in the kit, not a survey. */ readonly kind: string; /** Radius of the trunk where one would put a tape round it. */ readonly girth: number;
  /** The trunk from the ground up: x, y, z, radius of every joint. */ readonly stem: Float32Array; /** The boughs: foot (3), direction (3), length. */ readonly boughs: Float32Array;
  /** The twigs that are drawn in place of the boughs near by and through a glass, once somebody has asked for them: foot (3), direction (3), which way its leaves face (3), length, picture (0 or 1, + 2 when it is mirrored). */ twigs?: Float32Array;
}
/** The highest twig of a tree as it looks from one place. */
export interface Top { /** Radians over the horizon. */ up: number; /** Metres over the foot of the tree. */ y: number; /** Level metres from the eye to that twig, and how much nearer than the trunk it is. */ far: number; near: number; /** Which way it is, radians from north. */ way: number }

const CELL = 8, key = (x: number, z: number): number => (Math.floor(x / CELL) + 4096) * 8192 + Math.floor(z / CELL) + 4096, clamp = (x: number, a: number, b: number): number => (x < a ? a : x > b ? b : x), TAU = Math.PI * 2;
const hash = (a: number, b: number, s: number): number => { let n = Math.imul(Math.round(a * 20), 374761393) + Math.imul(Math.round(b * 20), 668265263) + Math.imul(s, 1274126177); n = Math.imul(n ^ (n >>> 13), 1274126177); n ^= n >>> 16; return (n >>> 0) / 4294967296; };
/** Where the twigs sit that are drawn in place of a bough: along it, away from it, round it (src/world/vegetation/data.ts, `twigAt` and `grow`). */
const twigAt = (q: number, n: number): [number, number, number] => { if (!q) return [0.40, 0.08, 0.3]; const u = (q - 0.5) / (n - 1); return [0.06 + 0.40 * u, 1.0 - 0.42 * u, q % 3 === 0 ? 1.5 : q % 2 ? 0.3 : 3.45]; };
/** The rim of the leaves in the picture of a twig: across and along it, two letters for a point (0 … z are 0 … 61). Taken from the pictures that tools/vegetation/pack_tiles.py packs; the last four are bare. */
const RIM: Record<string, string> = {
  white_oak_0: 'r6pIgjavXyLyEx7u1Z4EU0r3', white_oak_1: 'uVnofvazOxJqHk7E77V0i7uH', willow_oak_0: 'vKlliqeuZxVyLyIxDq6N6AJ0V0n4uF', red_maple_0: 'wLpomtgxWzMxJv9Y7P7JI9U0j8wJ', red_maple_1: 'oMnWkicsVyAv9bASDCG2V0f6', tulip_0: 'rEnedybzBw7r1g6D95D2U0n2rA', sweetgum_0: 'vIofYvIxDv5k4g3G6AA4I1V0n3p5',
  beech_0: 'mqjuhwOyLxEq8O9AB2G1V0f2l6pC', magnolia_0: 'yBnidvXyGy8u2V4AA2V0x5', magnolia_1: 'vJtVlrgwTyNxFqAk8XECH8U0v7', dogwood_0: 'zSuuVyMsEjAXAFU0q3s5wH', crape_0: 'qRlkirbwXxHyFyBs8f7BB6V0pE', cherry_0: 'yMmrhuZyLy5d4V8MU0n1r3', holly_0: 'xNopksRyLxInCGD7E5I2U0l2', cedar_0: 'mYbxYyOxCs9o5g9KE6V0m8oI',
  pine_0: 'zkovUzLzExCv8hGKU0i4o9wOze', pine_1: 'tPqXfqVyUzKzCvAtAKU0g4k8nB', bare_oak_0: 'pcnyizQpHbFWU0nI', bare_fine_0: 'gKebRyIyDbE6V0gI', bare_small_0: 'qikrgtUzMy1EF3V0l7', bare_crape_0: 'jbayVzEeEWFGHBV0eJhQ',
};
/** What they are pictures of in winter; kinds that are missing here keep their leaves (BARE in src/world/vegetation/data.ts). */
const BARE: Record<string, string> = { white_oak: 'oak', tulip: 'oak', sweetgum: 'oak', willow_oak: 'fine', red_maple: 'fine', sugar_maple: 'fine', beech: 'fine', dogwood: 'small', cherry: 'small', crape: 'crape' };
/** The picture that a kind wears when it has none of its own (WEARS in tools/vegetation/build.mjs). */ const WEARS: Record<string, string> = { sugar_maple: 'red_maple' };
/** How far the foot of a trunk runs out into roots, by kinds (FOOT in src/world/vegetation/season.ts). */
const ROOTS: Record<string, number> = { white_oak: 1, willow_oak: 1.05, red_maple: 0.9, sugar_maple: 1.15, tulip: 0.8, sweetgum: 0.85, beech: 1.2, dogwood: 0.55, crape: 0.25, cherry: 0.75, magnolia: 0.85, holly: 0.65, pine: 0.45, cedar: 0.95 };
/** Beyond the campus the woods go on; so far out a tree may still stand behind another one: x and z from, x and z to. */ const ROUND: readonly [number, number, number, number] = [-720, -1060, 920, 580];
let shared: Promise<Stand> | null = null;
const rims = new Map<string, Float32Array>(), rim = (name: string): Float32Array | null => { let r = rims.get(name); const s = RIM[name]; if (r || !s) return r ?? null; const v = (i: number): number => { const c = s.charCodeAt(i); return (c < 58 ? c - 48 : c < 91 ? c - 55 : c - 61) / 61; }; r = Float32Array.from({ length: s.length }, (_, i) => v(i) - (i & 1 ? 0.02 : 0.5)); rims.set(name, r); return r; };

export class Stand {
  private cells = new Map<number, number[]>(); private made = new Map<number, Tree>();
  private constructor(private f: Forest, private models: readonly Model[], private names: readonly string[], private raw: Uint32Array, private world: WorldQuery) {}
  /** One for all who ask, fetched when somebody asks for the first time. */
  static common(ctx: GameContext): Promise<Stand> { return (shared ??= Stand.load(ctx, ROUND).catch((e: unknown) => { shared = null; throw e; })); }
  /** `box`: how far beyond the campus trees still matter: x and z from, x and z to. */
  static async load(ctx: GameContext, box: readonly [number, number, number, number]): Promise<Stand> {
    const { assets } = ctx, [f, js, b] = await Promise.all([forest(assets, true), assets.json<{ species: { name: string; bark: number }[]; /** name, width, colour, depth of the furrows in metres */ bark: (string | number)[][]; models: Model[]; tiles: (string | number)[][] }>('vegetation/models.json'), assets.bytes('vegetation/shapes.bin.gz')]), g = unpackShapes(b, js.models); let r = g.next(); while (!r.done) { await pace(); r = g.next(); }
    const raw = r.value, names = js.species.map((s) => s.name), pic = (n: string): [size: number, cover: number] => { const t = js.tiles.find((q) => q[0] === n)!; return [t[5] as number, t[6] as number]; };
    for (const m of js.models) if (m.kind === 'tree') { const [size, cover] = pic(`${names[m.sp]}_0`), [, wide] = pic(`b_${names[m.sp]}_0`), n = Math.ceil(m.cards / 16) * 16; let area = 0; for (let i = 0; i < n; i++) area += (((raw[(m.card0 + i) * 8 + 1] >>> 16) & 255) * (4 / 255)) ** 2; m.tw = size; m.nt = Math.min(8, Math.max(3, Math.round((area / m.cards) * ((0.95 * wide) / (cover * size * size))))); m.deep = (js.bark[js.species[m.sp].bark][5] as number) ?? 0; }
    const s = new Stand(f, js.models, names, raw, ctx.world); for (let i = 0; i < f.n; i++) { if (!(i & 1023)) await pace(); const x = f.x[i], z = f.z[i]; if (i >= f.core && (x < box[0] || z < box[1] || x > box[2] || z > box[3])) continue; const k = key(x, z), l = s.cells.get(k); if (l) l.push(i); else s.cells.set(k, [i]); } return s;
  }
  /** It stands on the campus, not in the woods round it. */ own(i: number): boolean { return i < this.f.core; }
  /** Which trees there are in the squares within `r` of a place. */
  private around(x: number, z: number, r: number, see: (i: number) => void): void { const x0 = Math.floor((x - r) / CELL), x1 = Math.floor((x + r) / CELL), z0 = Math.floor((z - r) / CELL), z1 = Math.floor((z + r) / CELL); for (let a = x0; a <= x1; a++) for (let b = z0; b <= z1; b++) { const l = this.cells.get((a + 4096) * 8192 + b + 4096); if (l) for (const i of l) see(i); } }
  /** The model it wears, how much wider and taller that is drawn, and how much larger its leaves are. */
  private scale(i: number): [m: Model, sx: number, sy: number, leaf: number] { const f = this.f, m = this.models[f.model[i]]; return [m, ...fitted(m, f.h[i], f.r[i])]; }
  /** The nearest trunk whose bark is within `r` of a place, or −1; `turn`: only what lies ahead in this direction (radians, 0 north, to the right), within `wide`; `ok`: only such as this. */
  near(x: number, z: number, r: number, turn?: number, wide = 1, ok?: (i: number) => boolean): number {
    const { f } = this; let best = r, who = -1; this.around(x, z, r + 1.2, (i) => { const dx = f.x[i] - x, dz = f.z[i] - z, l = Math.hypot(dx, dz), [m, sx, sy] = this.scale(i), d = l - (m.dbh / 2) * Math.sqrt(sx * sy); if (d >= best) return; if (turn !== undefined && l > 0.05) { const a = Math.atan2(dx, -dz) - turn; if (Math.abs(a - TAU * Math.round(a / TAU)) > wide) return; } if (ok && !ok(i)) return; best = d; who = i; }); return who;
  }
  kind(i: number): string { return this.names[this.models[this.f.model[i]].sp]; }
  height(i: number): number { return this.f.h[i]; }
  crown(i: number): number { return this.f.r[i]; }
  place(i: number): [x: number, z: number] { return [this.f.x[i], this.f.z[i]]; }
  /** Metres of its height that are bare trunk. */ clear(i: number): number { const { f } = this, m = this.models[f.model[i]]; return (f.base[i] ? f.base[i] / 255 : m.b8) * f.h[i]; }
  /** How many trees the campus has, and which share of them is lower than so many metres. */ get count(): number { return this.f.core; }
  below(h: number): number { const { f } = this; let n = 0; for (let i = 0; i < f.core; i++) if (f.h[i] < h) n++; return n / f.core; }

  tree(i: number): Tree {
    const had = this.made.get(i); if (had) return had; const { f, raw } = this, [m, sx, sy, leaf] = this.scale(i), h = f.h[i], x0 = f.x[i], z0 = f.z[i], yaw = (Math.round(hash(x0, z0, 1) * 256) / 256) * TAU, c = Math.cos(yaw), s = Math.sin(yaw), low = f.base[i], yb = m.b8 * m.H, yt = low ? (low / 255) * m.H : yb, k0 = yt / Math.max(yb, 0.01), k1 = (m.H - yt) / Math.max(m.H - yb, 0.01), thick = Math.sqrt(sx * sy), D: [number, number, number] = [0, 0, 0];
    const X = (u: number): number => ((u & 65535) / 65535 - 0.5) * 2 * m.E * sx, Y = (u: number): number => ((u & 65535) / 65535) * m.Y - 1, up = (y: number, trunk: boolean): number => sy * (y < yb ? (trunk ? y * k0 : yt + (y - yb) * Math.min(k0, 1)) : yt + (y - yb) * k1), stem: number[] = [], boughs: number[] = [];
    const way = (oct: number, y: number, o: [number, number, number]): void => { unoct(oct, D); const a = D[0] * sx, b = D[1] * sy * clamp(y < yb ? Math.min(k0, 1) : k1, 0.65, 1.5), d = D[2] * sx, l = 1 / Math.hypot(a, b, d); o[0] = a * l; o[1] = b * l; o[2] = d * l; }, Ta: [number, number, number] = [0, 0, 0], Tb: [number, number, number] = [0, 0, 0];
    for (let o = m.wood0 * 8, e = o + m.tubes * 128; o < e; o += 8) { // the trunk: pieces of wood that are marked as such, one after the other, each of them bent as it is drawn from near by
      if (!((raw[o + 6] >>> 24) & TRUNK) || !raw[o + 3]) continue; const put = (x: number, y: number, z: number, r: number): void => { stem.push(c * x + s * z, y, c * z - s * x, r); };
      const y0 = Y(raw[o] >>> 16), y1 = Y(raw[o + 2]), ax = X(raw[o]), ay = up(y0, true), az = X(raw[o + 1]), dx = X(raw[o + 1] >>> 16) - ax, dy = up(y1, true) - ay, dz = X(raw[o + 2] >>> 16) - az, ra = (raw[o + 3] & 65535) / 32767.5 * thick, rb = (raw[o + 3] >>> 16) / 32767.5 * thick, l = Math.hypot(dx, dy, dz); way(raw[o + 4], y0, Ta); way(raw[o + 4] >>> 16, y1, Tb);
      for (let q = stem.length ? 1 : 0; q <= 5; q++) { const u = q / 5, v = 1 - u, w = u * u * (3 - 2 * u), a = u * v * v * l, b = u * u * v * l; put(ax + dx * w + Ta[0] * a - Tb[0] * b, ay + dy * w + Ta[1] * a - Tb[1] * b, az + dz * w + Ta[2] * a - Tb[2] * b, ra + (rb - ra) * u); }
    }
    for (let q = 0, o = m.card0 * 8; q < m.cards; q++, o += 8) {
      const size = ((raw[o + 1] >>> 16) & 255) * (4 / 255), y = Y(raw[o] >>> 16); if (!size || (k0 !== 1 && y < yb * 0.72)) continue; const x = X(raw[o]), z = X(raw[o + 1]); unoct(raw[o + 2], D);
      let dx = D[0] * sx, dy = D[1] * sy * clamp(y < yb ? Math.min(k0, 1) : k1, 0.65, 1.5), dz = D[2] * sx; const l = 1 / Math.hypot(dx, dy, dz); dx *= l; dy *= l; dz *= l; boughs.push(c * x + s * z, up(y, false), c * z - s * x, c * dx + s * dz, dy, c * dz - s * dx, size * leaf);
    }
    const t: Tree = { i, x: x0, y: plainHeight(this.world, x0, z0) + (f.lift.get(i) ?? 0), z: z0, h, r: f.r[i], bare: (yt / m.H) * h, kind: this.names[m.sp], girth: (m.dbh / 2) * thick, stem: Float32Array.from(stem), boughs: Float32Array.from(boughs) };
    if (this.made.size > 40) this.made.clear(); this.made.set(i, t); return t;
  }
  /** Where the middle of the trunk is so many metres over the ground, and how thick it is there. */
  stem(t: Tree, y: number, out: { x: number; z: number; r: number }): void {
    const s = t.stem, n = s.length; if (n < 8) { out.x = out.z = 0; out.r = t.girth; return; } let o = 0; while (o + 8 < n && s[o + 5] < y) o += 4; const h = s[o + 5] - s[o + 1], k = h > 1e-3 ? clamp((y - s[o + 1]) / h, 0, 1) : 0; out.x = s[o] + (s[o + 4] - s[o]) * k; out.z = s[o + 2] + (s[o + 6] - s[o + 2]) * k; out.r = s[o + 3] + (s[o + 7] - s[o + 3]) * k;
  }
  private at = { x: 0, z: 0, r: 0 };
  /**
   * How far the bark is from the middle of the trunk, so many metres over the ground and toward one side (its east and its south, together 1): the foot spreads into roots, and a trunk is never quite round (`spread` in src/world/vegetation/shaders.ts).
   * `rough`: near by, and from the quality `medium` on, the ridges of the bark stand out.
   */
  bark(t: Tree, y: number, east: number, south: number, rough: boolean): number {
    const { at } = this; this.stem(t, y, at); const { r } = at, k = ROOTS[t.kind] ?? 0.5, seed = (Math.floor(hash(t.x, t.z, 2) * 65536) + 0.5) / 65536, yaw = (Math.round(hash(t.x, t.z, 1) * 256) / 256) * TAU, c = Math.cos(yaw), s = Math.sin(yaw), ph = -Math.atan2(s * east + c * south, c * east - s * south), q = seed * 43, e = Math.max(y, -0.06), many = 4 + Math.floor(((seed * 7.7) % 1) * 2.99), root = 0.5 + 0.5 * Math.sin(ph * many + q + 0.8 * Math.sin(ph * 2 + q * 1.7));
    const all = r * (1 + 0.15 * k * Math.exp(-e / (1.6 * r)) + 0.66 * k * Math.exp(-e / (0.42 * r + 0.06)) * root * root * (0.72 + 0.38 * Math.sin(ph + q * 2.3)) + (0.02 + 0.026 * k) * Math.sin(ph * 3 + y * 0.8 + q)); return rough ? all + 0.36 * this.models[this.f.model[t.i]].deep * Math.min(1, all / 0.22) : all;
  }
  /** The first trunk that a ray meets within `max` metres: `slack` radians beside the bark still count, a hand is never quite still. `far`: metres along the ray to the bark. */
  trunk(o: V3, d: V3, max: number, slack: number): { tree: Tree; far: number } | null {
    const flat = Math.hypot(d.x, d.z); if (flat < 1e-3) return null; const ux = d.x / flat, uz = d.z / flat, seen = new Set<number>(), { f, at } = this; let best: { tree: Tree; far: number } | null = null, lim = max * flat;
    for (let t = 0; t <= lim + CELL; t += CELL) this.around(o.x + ux * t, o.z + uz * t, 2, (i) => {
      if (seen.has(i)) return; seen.add(i); const dx = f.x[i] - o.x, dz = f.z[i] - o.z, a = dx * ux + dz * uz; if (a < 0.4 || a > lim + 2 || Math.abs(dx * uz - dz * ux) > 2.4) return; const tree = this.tree(i), y = o.y + (d.y / flat) * a - tree.y; if (y < -0.7 || y > Math.min(tree.h * 0.92, Math.max(tree.bare * 1.5, tree.h * 0.5))) return;
      this.stem(tree, Math.max(0, y), at); const px = dx + at.x, pz = dz + at.z, b = px * ux + pz * uz, side = Math.abs(px * uz - pz * ux), r = at.r; if (side > r + b * slack + 0.02) return; const far = b - Math.sqrt(Math.max(0, r * r - side * side)); if (far < lim) { lim = far; best = { tree, far: far / flat }; }
    }); return best;
  }
  /** The trees that have leaves on a ray within `max` metres, apart from `but`, and where: metres along the ray. One bough at the edge is a gap, so it takes two of them. */
  private along(o: V3, d: V3, max: number, but: number): { tree: Tree; far: number }[] {
    const flat = Math.hypot(d.x, d.z), ux = d.x / (flat || 1), uz = d.z / (flat || 1), seen = new Set<number>(), { f } = this, found: { tree: Tree; far: number }[] = [];
    for (let t = 0; t <= max * flat + CELL; t += CELL) this.around(o.x + ux * t, o.z + uz * t, 14, (i) => {
      if (seen.has(i)) return; seen.add(i); if (i === but) return; const dx = f.x[i] - o.x, dz = f.z[i] - o.z, a = dx * ux + dz * uz, r = f.r[i] * 1.3 + 1; if (a < -r || a > max * flat + r || Math.abs(dx * uz - dz * ux) > r) return; const far = this.hits(this.tree(i), o, d, max); if (far < max) found.push({ tree: this.tree(i), far });
    }); return found.sort((a, b) => a.far - b.far);
  }
  /** The first of them. */
  leaves(o: V3, d: V3, max: number, but = -1): { tree: Tree; far: number } | null { return this.along(o, d, max, but)[0] ?? null; }
  /** Whether what a ray meets `max` metres away is hidden by the leaves of other trees than `but`: a twig keeps back three fifths of the light in its middle and nothing at its rim, and where a seventh of it is left nobody sees a trunk. Bare twigs hide nothing. */
  veiled(o: V3, d: V3, max: number, but: number): boolean {
    let left = 1; const winter = G.uEmSeason.value.w > 0.5;
    for (const { tree: t } of this.along(o, d, max, but)) {
      if (winter && BARE[t.kind]) continue; const w = (t.twigs ??= this.sprigs(t)), x = o.x - t.x, y = o.y - t.y, z = o.z - t.z;
      for (let k = 0; k < w.length; k += 11) { const s = w[k + 9], q = s * 0.5, px = w[k] + w[k + 3] * q - x, py = w[k + 1] + w[k + 4] * q - y, pz = w[k + 2] + w[k + 5] * q - z, a = px * d.x + py * d.y + pz * d.z, m = px * px + py * py + pz * pz - a * a; if (a > 0.5 && a < max && m < s * s * 0.5 && (left *= 1 - 0.62 * clamp(1.53 - (2.13 * Math.sqrt(m)) / s, 0, 1)) < 0.15) return true; }
    } return false;
  }
  /** Whether a twig of another tree reaches over `up` where one looks (`way`, and `wide` to both sides, radians): then one takes it for one of the tree in front of it or behind it. What hangs far over that, from a tree beside him, does not count. */
  higher(o: V3, way: number, up: number, wide: number, max: number, but: number): boolean {
    const ux = Math.sin(way), uz = -Math.cos(way), rise = Math.tan(up), roof = Math.tan(Math.min(1.5, up + 0.1)), side = Math.tan(wide), seen = new Set<number>(), { f } = this, list: [far: number, i: number][] = [];
    for (let t = 0; t <= max + CELL; t += CELL) this.around(o.x + ux * t, o.z + uz * t, 14, (i) => {
      if (seen.has(i)) return; seen.add(i); if (i === but) return; const dx = f.x[i] - o.x, dz = f.z[i] - o.z, a = dx * ux + dz * uz, r = f.r[i] * 1.25 + 0.8; if (a < 1 || a > max + r || Math.abs(dx * uz - dz * ux) > r + a * side) return; if (plainHeight(this.world, f.x[i], f.z[i]) + (f.lift.get(i) ?? 0) + f.h[i] * 1.04 - o.y > rise * Math.max(1, a - r)) list.push([a, i]);
    }); list.sort((a, b) => a[0] - b[0]);
    for (const [, i] of list.slice(0, 14)) { const t = this.tree(i), w = (t.twigs ??= this.sprigs(t)), x0 = t.x - o.x, y0 = t.y - o.y, z0 = t.z - o.z; for (let k = 0; k < w.length; k += 11) { const s = w[k + 9] * 0.8, x = x0 + w[k] + w[k + 3] * s, z = z0 + w[k + 2] + w[k + 5] * s, a = x * ux + z * uz, y = y0 + w[k + 1] + w[k + 4] * s; if (a > 1 && Math.abs(x * uz - z * ux) < a * side && y > rise * a && y < roof * a) return true; } } return false;
  }
  /** Metres along a ray until it is among the leaves of this tree; Infinity when it passes them. */
  hits(t: Tree, o: V3, d: V3, max: number): number {
    const b = t.boughs, x = o.x - t.x, y = o.y - t.y, z = o.z - t.z; let first = Infinity, second = Infinity;
    for (let k = 0; k < b.length; k += 7) { const l = b[k + 6], q = l * 0.5, px = b[k] + b[k + 3] * q - x, py = b[k + 1] + b[k + 4] * q - y, pz = b[k + 2] + b[k + 5] * q - z, a = px * d.x + py * d.y + pz * d.z; if (a < 0.5 || a > max) continue; const s = px * px + py * py + pz * pz - a * a; if (s > l * l * 0.12) continue; if (a < first) { second = first; first = a; } else if (a < second) second = a; } return second < first + 8 ? first : Infinity;
  }
  /** Every twig as src/world/vegetation/data.ts (`grow`) makes it, and as the shaders place it. */
  private sprigs(t: Tree): Float32Array {
    const { f, raw, models } = this, mi = f.model[t.i], [m, sx, sy, leaf] = this.scale(t.i), yaw = (Math.round(hash(t.x, t.z, 1) * 256) / 256) * TAU, c = Math.cos(yaw), s = Math.sin(yaw), low = f.base[t.i], yb = m.b8 * m.H, yt = low ? (low / 255) * m.H : yb, k0 = yt / Math.max(yb, 0.01), k1 = (m.H - yt) / Math.max(m.H - yb, 0.01), K = m.nt, places = Array.from({ length: K }, (_, q) => twigAt(q, K)), out: number[] = [], D: [number, number, number] = [0, 0, 0], N: [number, number, number] = [0, 0, 0];
    let seed = 1; const luck = (): number => { seed ^= seed << 13; seed ^= seed >>> 17; seed ^= seed << 5; return (seed >>> 0) / 4294967296; }; if (!models[mi]) return new Float32Array(0);
    for (let i = 0, o = m.card0 * 8, n = Math.ceil(m.cards / 16) * 16; i < n; i++, o += 8) {
      const size = ((raw[o + 1] >>> 16) & 255) * (4 / 255); if (!size) continue; unoct(raw[o + 2], D); unoct(raw[o + 2] >>> 16, N); seed = Math.imul(mi * 4096 + i + 1, 0x9e3779b1) | 1; luck(); const px = ((raw[o] & 65535) / 65535 - 0.5) * 2 * m.E, py = ((raw[o] >>> 16) / 65535) * m.Y - 1, pz = ((raw[o + 1] & 65535) / 65535 - 0.5) * 2 * m.E, [dx, dy, dz] = D, [nx, ny, nz] = N, ax = dy * nz - dz * ny, ay = dz * nx - dx * nz, az = dx * ny - dy * nx, turned = (raw[o + 4] >>> 24) & 2 ? Math.PI : 0;
      for (let q = 0; q < K; q++) {
        const [t0, a, ph] = places[q], len = m.tw * (0.86 + 0.28 * luck()), A = a * (0.85 + 0.3 * luck()), F = ph + turned + (luck() - 0.5) * 0.8, cf = Math.cos(F), sf = Math.sin(F) * 0.85, l = Math.sin(A) / Math.sqrt(cf * cf + sf * sf), ca = Math.cos(A), at = t0 * size, x = px + dx * at, y = py + dy * at, z = pz + dz * at; let ex = dx * ca + (ax * cf + nx * sf) * l, ey = dy * ca + (ay * cf + ny * sf) * l, ez = dz * ca + (az * cf + nz * sf) * l;
        const k = nx * ex + ny * ey + nz * ez; let vx = nx - ex * k, vy = ny - ey * k, vz = nz - ez * k, v = Math.sqrt(vx * vx + vy * vy + vz * vz); if (v < 0.15) { vx = ey * az - ez * ay; vy = ez * ax - ex * az; vz = ex * ay - ey * ax; v = Math.sqrt(vx * vx + vy * vy + vz * vz) || 1; } vx /= v; vy /= v; vz /= v;
        const roll = (luck() - 0.5) * 1.3, cr = Math.cos(roll), sr = Math.sin(roll), wx = vx * cr + (ey * vz - ez * vy) * sr, wy = vy * cr + (ez * vx - ex * vz) * sr, wz = vz * cr + (ex * vy - ey * vx) * sr; luck(); const look = Math.floor(luck() * 4); if (k0 !== 1 && y < yb * 0.72) continue; // `grow` draws one number more for the shade
        const h = sy * clamp(y < yb ? Math.min(k0, 1) : k1, 0.65, 1.5); ex *= sx; ey *= h; ez *= sx; let r = 1 / Math.hypot(ex, ey, ez); ex *= r; ey *= r; ez *= r; let ux = wx / sx, uy = wy / h, uz = wz / sx; r = 1 / Math.hypot(ux, uy, uz); ux *= r; uy *= r; uz *= r; r = ux * ex + uy * ey + uz * ez; ux -= ex * r; uy -= ey * r; uz -= ez * r; r = 1 / Math.hypot(ux, uy, uz);
        out.push((c * x + s * z) * sx, sy * (y < yb ? yt + (y - yb) * Math.min(k0, 1) : yt + (y - yb) * k1), (c * z - s * x) * sx, c * ex + s * ez, ey, c * ez - s * ex, (c * ux + s * uz) * r, uy * r, (c * uz - s * ux) * r, len * leaf, look);
      }
    } return Float32Array.from(out);
  }
  /** The highest leaf as one sees it from `o`: every twig turns toward the eye as src/world/vegetation/shaders.ts (CARD) turns it, and its rim counts. */
  top(t: Tree, o: V3): Top {
    const w = (t.twigs ??= this.sprigs(t)), x = o.x - t.x, y = o.y - t.y, z = o.z - t.z, from = Math.hypot(x, z), out: Top = { up: -1, y: 0, far: from, near: 0, way: Math.atan2(-x, z) }, worn = WEARS[t.kind] ?? t.kind, bare = G.uEmSeason.value.w > 0.5 && BARE[t.kind], r0 = rim(bare ? `bare_${bare}_0` : `${worn}_0`), r1 = (bare ? null : rim(`${worn}_1`)) ?? r0; let best = -1e9; if (!r0 || !r1) return out;
    for (let k = 0; k < w.length; k += 11) {
      const s = w[k + 9], q = s * 0.5, fx = w[k], fy = w[k + 1], fz = w[k + 2]; let dx = w[k + 3], dy = w[k + 4], dz = w[k + 5], vx = x - fx - dx * q, vy = y - fy - dy * q, vz = z - fz - dz * q; const flat = Math.hypot(vx, vz), up = s * 0.72 - vy; if (up / Math.max(0.5, up > 0 ? flat - s * 0.72 : flat + s * 0.72) <= best) continue;
      const away = Math.hypot(vx, vy, vz), a = clamp((away - 2.2) / 6.8, 0, 1), far = a * a * (3 - 2 * a); vx /= away; vy /= away; vz /= away; let h = (dx * vx + dy * vy + dz * vz) * (0.45 + 0.27 * far); dx -= vx * h; dy -= vy * h; dz -= vz * h; h = 1 / Math.hypot(dx, dy, dz); dx *= h; dy *= h; dz *= h;
      h = dx * vx + dy * vy + dz * vz; let gx = vx - dx * h, gy = vy - dy * h, gz = vz - dz * h; h = 1 / Math.max(1e-3, Math.hypot(gx, gy, gz)); gx *= h; gy *= h; gz *= h; let nx = w[k + 6], ny = w[k + 7], nz = w[k + 8]; const fd = gx * nx + gy * ny + gz * nz, g = fd * (2.2 - far) + clamp((fd * 8) / Math.max(1 - far, 1e-3), -1, 1) * 2.2 * far; nx += gx * g; ny += gy * g; nz += gz * g; h = 1 / Math.hypot(nx, ny, nz); nx *= h; ny *= h; nz *= h;
      const look = w[k + 10], e = look & 1 ? r1 : r0, m = look & 2 ? -s : s, ax = (dy * nz - dz * ny) * m, ay = (dz * nx - dx * nz) * m, az = (dx * ny - dy * nx) * m; for (let j = 0; j < e.length; j += 2) { const u = e[j], v = e[j + 1] * s, py = fy + dy * v + ay * u, px = fx + dx * v + ax * u - x, pz = fz + dz * v + az * u - z, l = Math.max(0.5, Math.hypot(px, pz)), tan = (py - y) / l; if (tan > best) { best = tan; out.y = py; out.far = l; out.way = Math.atan2(px, -pz); } }
    } out.up = Math.atan(best); out.near = from - out.far; return out;
  }
}
