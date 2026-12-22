import * as THREE from 'three';
import type { GameContext, GameSystem, QualitySettings } from '../core/types.ts';
import { Clumps } from './vegetation/clumps.ts';
import { loadKit, refine, type Kit, type Model } from './vegetation/data.ts';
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
/** Shrubs that fit in besides the trees. */
const ROOM = 34000;
const hash = (a: number, b: number, s: number): number => { let n = Math.imul(Math.round(a * 20), 374761393) + Math.imul(Math.round(b * 20), 668265263) + Math.imul(s, 1274126177); n = Math.imul(n ^ (n >>> 13), 1274126177); n ^= n >>> 16; return (n >>> 0) / 4294967296; };
const clamp = (x: number, a: number, b: number): number => Math.min(b, Math.max(a, x));

export class VegetationSystem implements GameSystem {
  readonly name = 'vegetation';
  private ctx!: GameContext; private kit!: Kit; field!: PlantField; turf?: Turf; fallen?: FallenMap; litter?: Litter; clumps?: Clumps; private posts: number[] = []; private crowns: number[] = []; private focus = new THREE.Vector3(); private pictures = 0; private work: Generator<void> | null = null; private furnished = false; private fine = false; private arrived!: () => void;
  /** Done when everything stands there that is fetched after the start, for tests. */
  readonly late = new Promise<void>((done) => { this.arrived = done; });
  /** `trees: false` starts without the campus trees (test pages plant their own). */
  constructor(private o: { trees?: boolean; reserve?: number } = {}) {}

  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; const own = this.o.trees === false, [kit, data, rings] = await Promise.all([loadKit(ctx.assets), own ? null : this.loadTrees(ctx), own ? null : ctx.assets.bytes('vegetation/rings.bin.gz').catch(() => null)]); this.kit = kit; this.field = new PlantField(ctx.renderer, ctx.scene, kit, ctx.quality, (data?.n ?? 0) + (this.o.reserve ?? (data ? ROOM : 6000)));
    if (data) { this.field.add(this.grow(data)); this.fallen = new FallenMap(ctx.renderer, this.field, this.field.shared, this.posts.length / 3, [-620, -960, 1440], ctx.quality.tier === 'low' ? 512 : 1024); } const gl = ctx.renderer.getContext() as WebGL2RenderingContext; if (!/[?&]turf=0/.test(location.search) && gl.getParameter(gl.MAX_DRAW_BUFFERS) >= 5) { this.turf = new Turf(ctx); this.field.standOn(this.turf.map); } // the map of the ground writes five pictures at once
    if (this.turf && this.fallen) { this.litter = new Litter(ctx, kit, this.turf.map, this.fallen, HEIGHT, Float32Array.from(this.crowns), rings && new Float32Array(rings)); this.clumps = new Clumps(ctx, this.turf.map); }
  }
  /** What can wait until the visitor sees the campus: the beds with their shrubs, and the largest level of the leaves and barks. */
  private async furnish(): Promise<void> {
    if (this.fallen) { const beds = /[?&]beds=0/.test(location.search) ? null : await this.ctx.assets.bytes('vegetation/shrubs.bin.gz').catch(() => null); await new Promise<void>((done) => { this.work = this.plant(beds, done); }); }
    this.furnished = true; await this.refine(); this.arrived();
  }
  private async refine(): Promise<void> { if (this.fine || !this.furnished || this.ctx.quality.textureScale < 1) return; this.fine = true; await refine(this.kit, this.ctx.assets, this.ctx.renderer); }
  /** The dark ground at the feet of the trunks, then the beds of the campus as tools/vegetation/shrubs.py planted them: block by block, the nearest first. One step takes a small part of a millisecond. */
  private *plant(b: ArrayBuffer | null, done: () => void): Generator<void> {
    const { clumps, field, posts } = this, feet = new Map<number, number[]>(), W = 24; clumps?.reserve(0, posts.length / 3);
    for (let i = 0; i < posts.length; i += 3) { const k = (Math.floor(posts[i] / W) + 512) * 1024 + Math.floor(posts[i + 1] / W) + 512, l = feet.get(k), r = posts[i + 2] * 1.9 + 0.18; if (l) l.push(posts[i], posts[i + 1], r); else feet.set(k, [posts[i], posts[i + 1], r]); } yield;
    for (const [k, l] of feet) clumps?.add((Math.floor(k / 1024) - 512) * W, ((k % 1024) - 512) * W, W, null, 0, 0, l); clumps?.show(); yield;
    if (b) {
      const [n, m, c] = new Uint32Array(b, 0, 3), T = (i: number) => new Uint16Array(b, 12 + 2 * c * i, c), key = T(0), nShrub = T(1), nClump = T(2), B = (o: number, k: number) => new Uint8Array(b, 12 + 6 * c + o, k), [sx, sz, kind, high, wide, yaw] = [0, 1, 2, 3, 4, 5].map((i) => B(i * n, n)), [qx, qz, ks] = [0, 1, 2].map((i) => B(6 * n + i * m, m)), cover = { x: qx, z: qz, kind: ks }, eye = this.ctx.camera.position;
      /** Blocks: distance from the eye, then number of the cell, first shrub, first clump and again. */ const blocks = new Map<number, number[]>(), S = 160; for (let q = 0, i = 0, j = 0; q < c; i += nShrub[q], j += nClump[q++]) { const x = Math.floor((-616 + (key[q] % 180) * 8) / S), z = Math.floor((-956 + Math.floor(key[q] / 180) * 8) / S), k = (x + 32) * 64 + z + 32, l = blocks.get(k); if (l) l.push(q, i, j); else blocks.set(k, [Math.hypot((x + 0.5) * S - eye.x, (z + 0.5) * S - eye.z), q, i, j]); }
      clumps?.reserve(m, n); yield; let plants: Plant[] = [], load = 0, near = true;
      for (const l of [...blocks.values()].sort((p, q) => p[0] - q[0])) {
        if (near && l[0] > 220) { near = false; field.show(); clumps?.show(); }
        for (let a = 1; a < l.length; a += 3) {
          const q = l[a], x0 = -620 + (key[q] % 180) * 8, z0 = -960 + Math.floor(key[q] / 180) * 8, discs: number[] = [];
          for (let i = l[a + 1], e = i + nShrub[q]; i < e; i++) { const x = x0 + (sx[i] + 0.5) / 32, z = z0 + (sz[i] + 0.5) / 32, r = wide[i] / 100; discs.push(x, z, r); plants.push(this.shrub({ x, z, kind: BED_KINDS[kind[i]], height: high[i] / 100, radius: r, yaw: (yaw[i] / 256) * 2 * Math.PI })); }
          clumps?.add(x0, z0, 8, cover, l[a + 2], nClump[q], discs); if ((load += nShrub[q] * 8 + nClump[q]) > 400) { field.add(plants, true); plants = []; load = 0; yield; }
        }
        field.add(plants, true); plants = []; field.settle(); yield;
      }
      if (field.count >= field.capacity) console.warn('vegetation: more shrubs than room for them'); field.show(); clumps?.show();
    }
    done();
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
  addShrubs(list: readonly ShrubSpec[]): void { this.field.add(list.map((s) => this.shrub(s))); }
  private shrub(s: ShrubSpec): Plant {
    const { kit } = this, pick = (): string => {
      const q = hash(s.x, s.z, 7), h = s.height ?? 1; switch (s.kind) {
        case 'boxwood': return h < 0.8 ? 'boxwood_low' : 'boxwood'; case 'hedge': return h > 1.35 ? 'laurel_hedge' : 'hedge'; case 'laurel_hedge': return 'laurel_hedge'; case 'holly': return 'holly_shrub'; case 'laurel': return h < 1.4 ? 'laurel_low' : 'laurel'; case 'azalea': return h < 0.85 ? 'azalea_low' : 'azalea'; case 'dwarf': return 'dwarf'; case 'ivy': return 'ivy';
        default: return h < 0.5 ? (q < 0.6 ? 'dwarf' : 'boxwood_low') : h < 0.9 ? (q < 0.5 ? 'azalea_low' : 'boxwood_low') : h < 1.5 ? (q < 0.42 ? 'azalea' : q < 0.75 ? 'boxwood' : 'holly_shrub') : q < 0.5 ? 'holly_shrub' : 'laurel';
      }
    }, m = kit.models[kit.modelIndex(pick())]; return this.shape(m, s.x, this.ctx.world.groundHeight(s.x, s.z) - 0.03, s.z, s.height ?? m.H, s.radius ?? m.R, 0, s.yaw ?? hash(s.x, s.z, 1) * 6.2832);
  }
  /** Start the programs of everything that is not drawn with the scene. */
  compile(): void { this.field?.impostors.compile(); this.fallen?.compile(); this.turf?.compile(); }
  setQuality(q: QualitySettings): void { this.field?.setQuality(q); this.turf?.setQuality(q); this.litter?.setQuality(q); this.clumps?.setQuality(q); void this.refine(); }
  update(dt = 0): void {
    if (this.pictures < 6 && ++this.pictures === 6) void this.furnish(); if (this.work) { const end = performance.now() + Math.min(3, Math.max(1, dt * 60)); do if (this.work.next().done) { this.work = null; break; } while (performance.now() < end); }
    const { camera, player } = this.ctx, c = camera.position, far = Math.hypot(player.position.x - c.x, player.position.z - c.z) > 40; this.focus.copy(far ? c : player.position); if (far) this.focus.y = this.ctx.world.groundHeight(c.x, c.z); this.field.update(camera, this.focus); if (this.fallen?.update()) this.turf?.refresh(); this.turf?.update(camera, player.position); this.litter?.update(camera, this.turf!.floor); this.clumps?.update(camera, player.position);
  }
}
