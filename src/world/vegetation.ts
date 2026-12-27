import * as THREE from 'three';
import { pace } from '../core/pace.ts';
import type { GameContext, GameSystem, QualitySettings } from '../core/types.ts';
import { SunMap } from '../render/sunMap.ts';
import { plainHeight } from './cushion.ts';
import { Clumps } from './vegetation/clumps.ts';
import { loadKit, refine, type Kit, type Model } from './vegetation/data.ts';
import { daylight } from './vegetation/day.ts';
import { FallenMap } from './vegetation/fallen.ts';
import { Litter } from './vegetation/litter.ts';
import { PlantField, type Plant } from './vegetation/plants.ts';
import { Late } from './vegetation/pool.ts';
import { HEIGHT, Turf } from './vegetation/turf.ts';
import { Undergrowth } from './vegetation/undergrowth.ts';
import { readWoods, RING, walking, WOODS, type Woods } from './vegetation/woods.ts';

/** What `addShrubs` understands. `evergreen` lets the module choose a broad-leaved evergreen that suits the size. */
export type ShrubKind = 'boxwood' | 'hedge' | 'holly' | 'laurel' | 'laurel_hedge' | 'azalea' | 'dwarf' | 'ivy' | 'evergreen';
export interface ShrubSpec { x: number; z: number; kind?: ShrubKind | string; height?: number; radius?: number; /** direction of a hedge, radians, 0 = along x */ yaw?: number }

/** Kinds in shrubs.bin.gz, in the order of tools/vegetation/shrubs.py. */
const BED_KINDS = ['boxwood', 'hedge', 'holly', 'laurel', 'laurel_hedge', 'azalea', 'dwarf'] as const;
/** Shrubs that fit in besides the trees. */
const ROOM = 34000;
/** Pixels along a side of the map of fallen leaves. */
const FALLEN: Record<QualitySettings['tier'], number> = { mini: 256, low: 512, medium: 1024, high: 1024, ultra: 1024 };
const hash = (a: number, b: number, s: number): number => { let n = Math.imul(Math.round(a * 20), 374761393) + Math.imul(Math.round(b * 20), 668265263) + Math.imul(s, 1274126177); n = Math.imul(n ^ (n >>> 13), 1274126177); n ^= n >>> 16; return (n >>> 0) / 4294967296; };
const clamp = (x: number, a: number, b: number): number => Math.min(b, Math.max(a, x));

export class VegetationSystem implements GameSystem {
  readonly name = 'vegetation';
  private ctx!: GameContext; private kit!: Kit; field!: PlantField; turf?: Turf; fallen?: FallenMap; litter?: Litter; clumps?: Clumps; wild?: Undergrowth; private later!: Late; private posts: number[] = []; private crowns: number[] = []; private focus = new THREE.Vector3(); private pictures = 0; private work: Generator<void> | null = null; private furnished = false; /** size of the pictures of leaves and bark that has been asked for: 0 half, 1 whole, 2 finer leaves */ private fine = 0; private finer: Promise<void> = Promise.resolve(); private rings: Promise<void> | null = null; private arrived!: () => void;
  /** Done when everything stands there that is fetched after the start, for tests. */
  readonly late = new Promise<void>((done) => { this.arrived = done; });
  /** `trees: false` starts without the campus trees (test pages plant their own). */
  constructor(private o: { trees?: boolean; reserve?: number } = {}) {}

  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; this.later = new Late(ctx.renderer, ctx.scene, ctx.camera); const [kit, data] = await Promise.all([loadKit(ctx.assets, ctx.quality.textureScale >= 1), this.o.trees === false ? null : this.loadTrees(ctx)]); this.kit = kit; this.field = new PlantField(ctx.renderer, ctx.scene, kit, ctx.quality, (data?.all ?? 0) + (this.o.reserve ?? (data ? ROOM : 6000)));
    if (data) { await this.wood(data); SunMap.plants = this.field; this.fallen = new FallenMap(ctx.renderer, this.field, this.field.shared, this.posts.length / 3, [-620, -960, 1440], FALLEN[ctx.quality.tier]); this.clumps = new Clumps(ctx, this.later); } this.dress(ctx.quality);
  }
  /** Trees block by block; the page stays awake meanwhile. */
  private async wood(w: Woods): Promise<void> { for (let b = 1; b < w.blocks.length; b++) { this.field.add(this.grow(w, w.blocks[b - 1], w.blocks[b]), true); this.field.settle(); await pace(); } this.field.show(); }
  /** Grass, loose leaves and whatever else needs the map of the ground: made when a quality asks for it for the first time, so that small devices never have it in memory. */
  private dress(q: QualitySettings): void {
    const { ctx, fallen } = this, gl = ctx.renderer.getContext() as WebGL2RenderingContext; fallen?.resize(FALLEN[q.tier]); if (q.tier === 'mini') return;
    if (!this.turf && !/[?&]turf=0/.test(location.search) && gl.getParameter(gl.MAX_DRAW_BUFFERS) >= 5) { this.turf = new Turf(ctx); this.field.standOn(this.turf.map, this.later); this.clumps?.standOn(this.turf.map); } // that map writes five pictures at once
    if (this.turf && fallen && !this.litter) { const l = (this.litter = new Litter(ctx, this.kit, this.turf.map, fallen, HEIGHT, Float32Array.from(this.crowns), this.later)); this.rings = ctx.assets.bytes('vegetation/rings.bin.gz').then((b) => l.rings(new Float32Array(b)), () => {}); }
    if (this.turf && fallen && !this.wild && q.grass.density > 0) { const u = (this.wild = new Undergrowth(ctx, this.turf.map, this.later)); void ctx.assets.bytes('vegetation/climbers.bin.gz').then((b) => this.climb(u, b), () => {}); }
  }
  /** Ivy on walls, cell by cell. */
  private climb(u: Undergrowth, b: ArrayBuffer): void {
    const [c, n] = new Uint32Array(b, 0, 2), key = new Uint16Array(b, 8, c), many = new Uint16Array(b, 8 + 2 * c, c), o = 8 + 4 * c, B = (k: number) => new Uint8Array(b, o + k * n, n), y = new Uint16Array(b.slice(o + 2 * n, o + 4 * n)), all = { x: B(0), z: B(1), y, yaw: B(4), size: B(5) }; for (let i = 0, from = 0; i < c; from += many[i++]) u.climb(-620 + (key[i] % 180) * 8, -960 + Math.floor(key[i] / 180) * 8, all, from, many[i]);
  }
  /** What can wait until the visitor sees the campus: the beds with their shrubs, the closer trees of the ring, and the largest level of the leaves and barks. */
  private async furnish(): Promise<void> {
    if (this.fallen) { walking(); this.sharpen(); const get = this.ctx.assets.bytes(RING).then(readWoods, () => null), beds = /[?&]beds=0/.test(location.search) ? null : await this.ctx.assets.bytes('vegetation/shrubs.bin.gz').catch(() => null); await new Promise<void>((done) => { this.work = this.plant(beds, done); }); this.later.start(); const ring = await get; if (ring) await new Promise<void>((done) => { this.work = this.thicken(ring, done); }); }
    this.later.start(); this.furnished = true; await this.refine(); await this.rings; this.arrived();
  }
  /** The small pictures of a phone get along with half the pictures of distant trees. */
  private sharpen(): void { void this.field.impostors.refine(this.ctx.quality.tier === 'mini'); }
  private async refine(): Promise<void> {
    if (!this.furnished) return; this.sharpen(); const { quality: q, assets, renderer } = this.ctx, want = q.textureScale < 1 ? 0 : q.tier === 'high' || q.tier === 'ultra' ? 2 : 1;
    while (this.fine < want) { const fine = ++this.fine > 1; this.finer = this.finer.then(() => refine(this.kit, assets, renderer, fine)); } await this.finer;
  }
  /** The dark ground at the feet of the trunks, then the beds of the campus as tools/vegetation/shrubs.py planted them: block by block, the nearest first. One step takes a small part of a millisecond. */
  private *plant(b: ArrayBuffer | null, done: () => void): Generator<void> {
    const { clumps, field } = this; clumps?.trunks(this.trunks()); yield;
    if (b) {
      const [n, m, c] = new Uint32Array(b, 0, 3), T = (i: number) => new Uint16Array(b, 12 + 2 * c * i, c), key = T(0), nShrub = T(1), nClump = T(2), B = (o: number, k: number) => new Uint8Array(b, 12 + 6 * c + o, k), [sx, sz, kind, high, wide, yaw] = [0, 1, 2, 3, 4, 5].map((i) => B(i * n, n)), [qx, qz, ks] = [0, 1, 2].map((i) => B(6 * n + i * m, m)), eye = this.ctx.camera.position;
      /** Blocks: distance from the eye, then number of the cell, first shrub, first clump and again. */ const blocks = new Map<number, number[]>(), S = 160; for (let q = 0, i = 0, j = 0; q < c; i += nShrub[q], j += nClump[q++]) { const x = Math.floor((-616 + (key[q] % 180) * 8) / S), z = Math.floor((-956 + Math.floor(key[q] / 180) * 8) / S), k = (x + 32) * 64 + z + 32, l = blocks.get(k); if (l) l.push(q, i, j); else blocks.set(k, [Math.hypot((x + 0.5) * S - eye.x, (z + 0.5) * S - eye.z), q, i, j]); }
      clumps?.sow(key, nClump, nShrub, { x: qx, z: qz, kind: ks }, { x: sx, z: sz, r: wide }); yield; let plants: Plant[] = [], load = 0, near = true;
      for (const l of [...blocks.values()].sort((p, q) => p[0] - q[0])) {
        if (near && l[0] > 220) { near = false; field.show(); }
        for (let a = 1; a < l.length; a += 3) {
          const q = l[a], x0 = -620 + (key[q] % 180) * 8, z0 = -960 + Math.floor(key[q] / 180) * 8;
          for (let i = l[a + 1], e = i + nShrub[q]; i < e; i++) { const x = x0 + (sx[i] + 0.5) / 32, z = z0 + (sz[i] + 0.5) / 32, r = wide[i] / 100; plants.push(this.shrub({ x, z, kind: BED_KINDS[kind[i]], height: high[i] / 100, radius: r, yaw: (yaw[i] / 256) * 2 * Math.PI })); }
          if ((load += nShrub[q]) > 50) { field.add(plants, true); plants = []; load = 0; yield; }
        }
        field.add(plants, true); plants = []; field.settle(); yield;
      }
      if (field.count >= field.capacity) console.warn('vegetation: more shrubs than room for them'); field.show();
    }
    done();
  }
  private *thicken(w: Woods, done: () => void): Generator<void> { for (let b = 1; b < w.blocks.length; b++) { this.field.add(this.grow(w, w.blocks[b - 1], w.blocks[b]), true); this.field.settle(); yield; } this.field.show(); done(); }
  private async loadTrees(ctx: GameContext): Promise<Woods> { return readWoods(await ctx.assets.bytes(WOODS)); }
  /** The trees from number `from` up to `to` as plants; those of the campus also become posts that one cannot walk through. */
  private *grow(w: Woods, from = 0, to = w.n): Generator<Plant> {
    for (let i = from; i < to; i++) {
      const x = w.x[i], z = w.z[i], r = w.r[i], m = this.kit.models[w.model[i]], p = this.shape(m, x, plainHeight(this.ctx.world, x, z) + (w.lift.get(i) ?? 0), z, w.h[i], r, w.crowd[i] / 255); p.base = w.base[i] / 255; if (i < w.core) { this.posts.push(x, z, Math.max(0.05, (m.dbh / 2) * Math.sqrt(p.sx * p.sy) * 1.12)); this.crowns.push(x, z, r); } yield p;
    }
  }
  /** Fit a model to a measured height and crown radius. */
  private shape(m: Model, x: number, y: number, z: number, h: number, r: number, crowd: number, yaw = hash(x, z, 1) * 6.2832): Plant {
    const sy = clamp(h / m.H, 0.3, 2.2), sx = clamp(r / m.rc, 0.42 * sy, 2.4 * sy); return { x, y, z, model: m.index, yaw, sx, sy, leaf: clamp(Math.sqrt(sx * Math.sqrt(sx * sy)), 0.62, 1.45), crowd, seed: hash(x, z, 2) };
  }

  /** Positions of trunks in the core area for collision: [x, z, radius, …]. */
  trunks(): Float32Array { return Float32Array.from(this.posts); }

  /** The shrubs round a place: x, y, z, height and radius of each. */
  bushes(x: number, z: number, r: number): number[] { return this.field?.bushes(x - r, z - r, x + r, z + r) ?? []; }
  /** Plant shrubs, hedges and ground covers. Heights and radii in metres; what is left out is chosen by kind. */
  addShrubs(list: readonly ShrubSpec[]): void { this.field.add(list.map((s) => this.shrub(s))); }
  private shrub(s: ShrubSpec): Plant {
    const { kit } = this, pick = (): string => {
      const q = hash(s.x, s.z, 7), h = s.height ?? 1; switch (s.kind) {
        case 'boxwood': return h < 0.8 ? 'boxwood_low' : 'boxwood'; case 'hedge': return h > 1.35 ? 'laurel_hedge' : 'hedge'; case 'laurel_hedge': return 'laurel_hedge'; case 'holly': return 'holly_shrub'; case 'laurel': return h < 1.4 ? 'laurel_low' : 'laurel'; case 'azalea': return h < 0.85 ? 'azalea_low' : 'azalea'; case 'dwarf': return 'dwarf'; case 'ivy': return 'ivy';
        default: return h < 0.5 ? (q < 0.6 ? 'dwarf' : 'boxwood_low') : h < 0.9 ? (q < 0.5 ? 'azalea_low' : 'boxwood_low') : h < 1.5 ? (q < 0.42 ? 'azalea' : q < 0.75 ? 'boxwood' : 'holly_shrub') : q < 0.5 ? 'holly_shrub' : 'laurel';
      }
    }, m = kit.models[kit.modelIndex(pick())]; return this.shape(m, s.x, plainHeight(this.ctx.world, s.x, s.z) - 0.03, s.z, s.height ?? m.H, s.radius ?? m.R, 0, s.yaw ?? hash(s.x, s.z, 1) * 6.2832);
  }
  /** Start the programs of everything that is not drawn with the scene. */
  compile(): void { this.fallen?.compile(); this.turf?.compile(); }
  /** Draw once what is drawn only later. */
  rehearse(): void { this.turf?.rehearse(); }
  setQuality(q: QualitySettings): void { if (this.field) this.dress(q); this.field?.setQuality(q); this.turf?.setQuality(q); this.litter?.setQuality(q); this.clumps?.setQuality(q); this.wild?.setQuality(q); void this.refine(); }
  update(dt = 0): void {
    if (this.pictures < 6 && ++this.pictures === 6) void this.furnish(); if (this.work) { const end = performance.now() + Math.min(3, Math.max(1, dt * 60)); do if (this.work.next().done) { this.work = null; break; } while (performance.now() < end); }
    const { camera, player } = this.ctx, c = camera.position, far = Math.hypot(player.position.x - c.x, player.position.z - c.z) > 40; this.focus.copy(far ? c : player.position); if (far) this.focus.y = this.ctx.world.groundHeight(c.x, c.z); daylight(c.y); this.field.update(camera, this.focus); if (this.fallen?.update()) this.turf?.refresh(); this.turf?.update(camera, player.position); this.litter?.update(camera, this.turf!.floor); this.clumps?.update(camera, player.position); this.wild?.update(camera, player.position);
  }
}
