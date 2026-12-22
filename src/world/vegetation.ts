import * as THREE from 'three';
import type { GameContext, GameSystem, QualitySettings } from '../core/types.ts';
import { Clumps } from './vegetation/clumps.ts';
import { loadKit, type Kit, type Model } from './vegetation/data.ts';
import { FallenMap } from './vegetation/fallen.ts';
import { Litter } from './vegetation/litter.ts';
import { PlantField, type Plant } from './vegetation/plants.ts';
import { HEIGHT, Turf } from './vegetation/turf.ts';
import type { WorldInfo } from './terrainData.ts';

/** What `addShrubs` understands. `evergreen` lets the module choose a broad-leaved evergreen that suits the size. */
export type ShrubKind = 'boxwood' | 'hedge' | 'holly' | 'laurel' | 'laurel_hedge' | 'azalea' | 'dwarf' | 'ivy' | 'evergreen';
export interface ShrubSpec { x: number; z: number; kind?: ShrubKind | string; height?: number; radius?: number; /** direction of a hedge, radians, 0 = along x */ yaw?: number }

/** Kinds in shrubs.bin.gz, in the order of tools/vegetation/shrubs.py. */
const BED_KINDS = ['boxwood', 'hedge', 'holly', 'laurel', 'laurel_hedge', 'azalea', 'dwarf'] as const;
const hash = (a: number, b: number, s: number): number => { let n = Math.imul(Math.round(a * 20), 374761393) + Math.imul(Math.round(b * 20), 668265263) + Math.imul(s, 1274126177); n = Math.imul(n ^ (n >>> 13), 1274126177); n ^= n >>> 16; return (n >>> 0) / 4294967296; };
const clamp = (x: number, a: number, b: number): number => Math.min(b, Math.max(a, x));

export class VegetationSystem implements GameSystem {
  readonly name = 'vegetation';
  private ctx!: GameContext; private kit!: Kit; field!: PlantField; turf?: Turf; fallen?: FallenMap; litter?: Litter; clumps?: Clumps; private posts: number[] = []; private crowns: number[] = []; private focus = new THREE.Vector3();
  /** `trees: false` starts without the campus trees (test pages plant their own). */
  constructor(private o: { trees?: boolean; reserve?: number } = {}) {}

  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; const [kit, data, beds] = await Promise.all([loadKit(ctx.assets), this.o.trees === false ? null : this.loadTrees(ctx), this.o.trees === false || !/[?&]beds=1/.test(location.search) ? null : ctx.assets.bytes('vegetation/shrubs.bin.gz').catch(() => null)]); this.kit = kit; this.field = new PlantField(ctx.renderer, ctx.scene, kit, ctx.quality, (data?.n ?? 0) + (beds ? new Uint32Array(beds, 0, 1)[0] : 0) + (this.o.reserve ?? 6000));
    if (data) { this.field.add(this.grow(data)); this.fallen = new FallenMap(ctx.renderer, this.field, this.field.shared, this.posts.length / 3, [-620, -960, 1440], ctx.quality.tier === 'low' ? 512 : 1024); } if (!/[?&]turf=0/.test(location.search)) this.turf = new Turf(ctx);
    if (this.turf && this.fallen) { const rings = await ctx.assets.bytes('vegetation/rings.bin.gz').catch(() => null); this.litter = new Litter(ctx, kit, this.turf.map, this.fallen, HEIGHT, Float32Array.from(this.crowns), rings && new Float32Array(rings)); }
    if (beds) this.plant(beds);
  }
  /** The beds of the campus, planted by tools/vegetation/shrubs.py. */
  private plant(b: ArrayBuffer): void {
    const [n, m, c] = new Uint32Array(b, 0, 3), T = (i: number) => new Uint16Array(b, 12 + 2 * c * i, c), key = T(0), B = (o: number, k: number) => new Uint8Array(b, 12 + 6 * c + o, k), [sx, sz, kind, high, wide, yaw] = [0, 1, 2, 3, 4, 5].map((i) => B(i * n, n)), [qx, qz, ks] = [0, 1, 2].map((i) => B(6 * n + i * m, m));
    /** Metres from the number of the cell and the place inside it. */
    const place = (count: Uint16Array, u: Uint8Array, v: Uint8Array): [Float32Array, Float32Array] => { const x = new Float32Array(u.length), z = new Float32Array(u.length); let i = 0; for (let q = 0; q < c; q++) for (let k = count[q]; k > 0; k--, i++) { x[i] = -620 + (key[q] % 180) * 8 + (u[i] + 0.5) / 32; z[i] = -960 + Math.floor(key[q] / 180) * 8 + (v[i] + 0.5) / 32; } return [x, z]; };
    const [X, Z] = place(T(1), sx, sz), [x, z] = place(T(2), qx, qz), list = Array.from({ length: n }, (_, i): ShrubSpec & { x: number; z: number; radius: number } => ({ x: X[i], z: Z[i], kind: BED_KINDS[kind[i]], height: high[i] / 100, radius: wide[i] / 100, yaw: (yaw[i] / 256) * 2 * Math.PI })); this.addShrubs(list);
    if (this.turf) this.clumps = new Clumps(this.ctx, { n: m, x, z, kind: ks.map((v) => v & 3), size: ks.map((v) => v >> 2), shrubs: list.map((s) => ({ x: s.x, z: s.z, r: s.radius })) }, this.turf.map);
  }
  private async loadTrees(ctx: GameContext): Promise<{ n: number; f: Float32Array; model: Uint8Array | null; crowd: Uint8Array | null; base: Uint8Array | null; foot: Int8Array | null }> {
    const w = await ctx.assets.json<WorldInfo>('world/world.json'), n = w.trees.count, [b, p] = await Promise.all([ctx.assets.bytes(w.trees.file), ctx.assets.bytes('vegetation/placement.bin.gz').catch(() => null)]), head = p ? new Uint32Array(p, 0, 2) : [0, 0];
    const fits = !!p && head[0] === n; if (!fits) console.warn('vegetation: placement.bin.gz does not belong to this trees.bin.gz, run tools/vegetation/assign.py'); return { n, f: new Float32Array(b, 0, n * 5), model: fits ? new Uint8Array(p, 8, n) : null, crowd: fits ? new Uint8Array(p, 8 + n, n) : null, base: fits && p.byteLength >= 8 + 3 * n ? new Uint8Array(p, 8 + 2 * n, n) : null, foot: fits && p.byteLength >= 8 + 3 * n + 2 * w.trees.core ? new Int8Array(p, 8 + 3 * n, 2 * w.trees.core) : null };
  }
  private *grow({ n, f, model, crowd, base, foot }: { n: number; f: Float32Array; model: Uint8Array | null; crowd: Uint8Array | null; base: Uint8Array | null; foot: Int8Array | null }): Generator<Plant> {
    const M = this.kit.models, trees = M.filter((m) => m.kind === 'tree'), w = this.ctx.world, core = foot ? foot.length / 2 : 0;
    for (let i = 0; i < n; i++) {
      if (model && model[i] === 255) continue; // the aerial photograph shows no tree here
      let x = f[i], z = f[n + i], y = f[2 * n + i]; if (i < core && (foot![i] || foot![core + i])) { const a = w.groundHeight(x, z); x += foot![i] / 10; z += foot![core + i] / 10; y += w.groundHeight(x, z) - a; } // the trunk stands beside the walk
      const h = f[3 * n + i], r = f[4 * n + i], m: Model = model ? M[model[i]] : trees.reduce((a, b) => (Math.abs(Math.log(h / b.H)) + Math.abs(Math.log(r / b.rc)) + hash(x, z, b.index) * 0.6 < Math.abs(Math.log(h / a.H)) + Math.abs(Math.log(r / a.rc)) + hash(x, z, a.index) * 0.6 ? b : a)), p = this.shape(m, x, y, z, h, r, crowd ? crowd[i] / 255 : 0); if (base) p.base = base[i] / 255; if (x > -620 && x < 820 && z > -960 && z < 480) { this.posts.push(x, z, Math.max(0.05, (m.dbh / 2) * Math.sqrt(p.sx * p.sy) * 1.12)); this.crowns.push(x, z, r); } yield p;
    }
  }
  /** Fit a model to a measured height and crown radius. */
  private shape(m: Model, x: number, y: number, z: number, h: number, r: number, crowd: number, yaw = hash(x, z, 1) * 6.2832): Plant {
    const sy = clamp(h / m.H, 0.3, 2.2), sx = clamp(r / m.rc, 0.42 * sy, 2.4 * sy); return { x, y, z, model: m.index, yaw, sx, sy, leaf: clamp(Math.sqrt(sx * Math.sqrt(sx * sy)), 0.62, 1.45), crowd, seed: hash(x, z, 2) };
  }

  /** Positions of trunks in the core area for collision: [x, z, radius, …]. */
  trunks(): Float32Array { return Float32Array.from(this.posts); }

  /** Plant shrubs, hedges and ground covers. Heights and radii in metres; what is left out is chosen by kind. */
  addShrubs(list: readonly ShrubSpec[]): void {
    const pick = (s: ShrubSpec): string => {
      const q = hash(s.x, s.z, 7), h = s.height ?? 1; switch (s.kind) {
        case 'boxwood': return h < 0.8 ? 'boxwood_low' : 'boxwood'; case 'hedge': return h > 1.35 ? 'laurel_hedge' : 'hedge'; case 'laurel_hedge': return 'laurel_hedge'; case 'holly': return 'holly_shrub'; case 'laurel': return h < 1.4 ? 'laurel_low' : 'laurel'; case 'azalea': return h < 0.85 ? 'azalea_low' : 'azalea'; case 'dwarf': return 'dwarf'; case 'ivy': return 'ivy';
        default: return h < 0.5 ? (q < 0.6 ? 'dwarf' : 'boxwood_low') : h < 0.9 ? (q < 0.5 ? 'azalea_low' : 'boxwood_low') : h < 1.5 ? (q < 0.42 ? 'azalea' : q < 0.75 ? 'boxwood' : 'holly_shrub') : q < 0.5 ? 'holly_shrub' : 'laurel';
      }
    }, { kit, ctx } = this;
    this.field.add(list.map((s) => { const m = kit.models[kit.modelIndex(pick(s))]; return this.shape(m, s.x, ctx.world.groundHeight(s.x, s.z) - 0.03, s.z, s.height ?? m.H, s.radius ?? m.R, 0, s.yaw ?? hash(s.x, s.z, 1) * 6.2832); }));
  }
  /** Start the programs of everything that is not drawn with the scene. */
  compile(): void { this.field?.impostors.compile(); this.fallen?.compile(); this.turf?.compile(); }
  setQuality(q: QualitySettings): void { this.field?.setQuality(q); this.turf?.setQuality(q); this.litter?.setQuality(q); this.clumps?.setQuality(q); }
  update(): void { const { camera, player } = this.ctx, c = camera.position, far = Math.hypot(player.position.x - c.x, player.position.z - c.z) > 40; this.focus.copy(far ? c : player.position); if (far) this.focus.y = this.ctx.world.groundHeight(c.x, c.z); this.field.update(camera, this.focus); if (this.fallen?.update()) this.turf?.refresh(); this.turf?.update(camera, player.position); this.litter?.update(camera, this.turf!.floor); this.clumps?.update(camera, player.position); }
}
