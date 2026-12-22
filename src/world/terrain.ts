import * as THREE from 'three';
import type { GameContext, GameSystem, QualitySettings } from '../core/types.ts';
import { G, LAYER_SHADOW_PROXY } from '../render/globals.ts';
import { addSteps, CutCells, type CutInfo } from './terrain/cut.ts';
import type { GroundTable } from './terrain/data.ts';
import { GroundMaterial } from './terrain/material.ts';
import { FarGround, GroundCaster, NearGround } from './terrain/tiles.ts';
import { loadTerrain, type TerrainData } from './terrainData.ts';

/** Where the walk begins; the ground there is ready before the loading screen goes away. */
const START = new THREE.Vector3(-60, 0, 30);
/** Reach of the finest and the middle level of detail in metres. */
const REACH: Record<QualitySettings['tier'], [number, number]> = { low: [36, 100], medium: [52, 140], high: [80, 200], ultra: [120, 300] };
/** Slots for ground tiles (100 kB each on the card): what 99 of 100 places on the campus need at that reach (.cache/scripts/slots.py); where they do not suffice, the reach shrinks. */
const SLOTS: Record<QualitySettings['tier'], number> = { low: 288, medium: 352, high: 528, ultra: 896 };

/** Seconds from the first picture to the files that only make it finer; on the development pages they follow at once. */
const LATER = import.meta.env.DEV ? 0 : 2.5;
const wait = (ms: number): Promise<void> => new Promise((f) => setTimeout(f, ms));

/** Lawns, walks, streets, kerbs and everything else underfoot. */
export class TerrainSystem implements GameSystem {
  readonly name = 'terrain'; private ctx!: GameContext; private rush = 0; private start = 0; private done!: () => void; data!: TerrainData; near!: NearGround; far!: FarGround; caster!: GroundCaster; material!: GroundMaterial;
  /** Resolves when nothing more is on its way: full textures and the ground of the whole campus. */
  readonly whole = new Promise<void>((f) => { this.done = f; });

  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; const a = ctx.assets, p = ctx.player.position, at = (p.lengthSq() > 1 ? p : START).clone(), reach = REACH[ctx.quality.tier][1] + 8, first: [number, ArrayBuffer | null][] = [];
    const [data, table, material, cut] = await Promise.all([loadTerrain(a), a.json<GroundTable>('ground/ground.json').then(async (t) => { await Promise.all(Array.from({ length: t.pieces ** 2 }, async (_, k) => { const s = t.piece, x = t.x0 + (k % t.pieces) * s, z = -t.y0 - Math.floor(k / t.pieces) * s; if (Math.hypot(Math.max(x - at.x, 0, at.x - x - s), Math.max(z - s - at.z, 0, at.z - z)) < reach) first.push([k, await this.piece(t, k)]); })); return t; }), GroundMaterial.load(a, ctx.quality), a.bytes('ground/cuts.bin.gz').catch((e) => { console.error('ground:', e); return null; })]);
    this.data = data; this.material = material; const c = data.core, i = c.info, heights = { data: c.data, cols: i.cols, rows: i.rows, x0: i.x0, y1: i.y1 }, cuts = (i as { cut?: CutInfo }).cut && cut ? { data: cut, offset: i.offset, scale: i.scale } : null; if (cuts) addSteps(c, new CutCells(cuts));
    this.near = new NearGround(table, { init: true, table, heights, cuts }, c, material.near, SLOTS[ctx.quality.tier]); for (const [k, b] of first) this.near.add(k, b); this.near.onMissing = (k) => void this.fetch(k); this.far = new FarGround(c, data.outer, material.far); this.caster = new GroundCaster(c, LAYER_SHADOW_PROXY);
    this.near.onCovered = () => this.far.hide(this.near.covered); this.near.onNoise = (n) => material.setNoise(n); this.near.mesh.userData.textures = material.textures; ctx.scene.add(this.near.mesh, ...this.near.layers, this.far.mesh, this.caster.mesh); this.setQuality(ctx.quality);
    ctx.events.on('player:teleport', () => { this.rush = 90; }); at.y = data.height(at.x, at.z) + 1.7;
    let ready = false; void this.near.settled().then(() => { ready = true; }); for (let t = performance.now(); !ready && performance.now() - t < 8000;) { this.near.update(at, 40); await wait(4); } this.rush = 120;
  }
  private async piece(t: GroundTable, k: number): Promise<ArrayBuffer | null> { try { return await this.ctx.assets.bytes(`ground/t/${Math.floor(k / t.pieces)}${k % t.pieces}.bin.gz`); } catch (e) { console.error('ground:', e); return null; } }
  private async fetch(k: number): Promise<void> { this.near.add(k, await this.piece(this.near.table, k)); }
  /** Rain, drying and snow have programs of their own, made when the weather turns for the first time: 0 none, 1 in the making, 2 ready. */
  private weather = 0; private calm = 1e3;
  private turned(): boolean { const w = G.uEmWeather.value; return w.x > 0.003 || w.z > 0.001; }
  private async prepare(): Promise<void> {
    if (this.weather) return; this.weather = 1; const { renderer: r, camera, scene } = this.ctx, was = r.getRenderTarget(), rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType }); let job: Promise<unknown>; try { r.setRenderTarget(rt); job = r.compileAsync(this.near.samples(this.material.weather), camera, scene); } finally { r.setRenderTarget(was); rt.dispose(); } await job; this.weather = 2;
  }
  compile(): void { if (!this.turned()) return; this.ctx.renderer.compile(this.near.samples(this.material.weather), this.ctx.camera, this.ctx.scene); this.weather = 2; this.calm = 0; this.near.use(this.material.weather); }
  /** What the first picture can do without: the sharpest level of the textures, then the rest of the campus, the nearest ground first. */
  private async rest(): Promise<void> {
    await this.material.sharpen(this.ctx.assets, this.ctx.renderer); const lane = async (): Promise<void> => { for (;;) { const p = this.ctx.camera.position, k = this.near.next(p.x, p.z); if (k < 0) return; await this.fetch(k); } }; await Promise.all([lane(), lane(), import.meta.env.DEV ? this.prepare() : null]); this.done();
  }
  update(dt: number): void {
    if (this.rush > 0) this.rush--; this.near.update(this.ctx.camera.position, this.rush ? 12 : 2); this.material.update(dt); if (this.turned()) { this.calm = 0; void this.prepare(); } else this.calm += dt; this.near.use(this.weather === 2 && this.calm < 5 ? this.material.weather : this.material.near); const now = performance.now(); if (!this.start) this.start = now; else if (this.start > 0 && now - this.start > LATER * 1000) { this.start = -1; void this.rest(); }
  }
  setQuality(q: QualitySettings): void { [this.near.r0, this.near.r1] = REACH[q.tier]; this.near.grow(SLOTS[q.tier]); this.material.setQuality(q); if (this.weather === 2) this.weather = 0; /* other shadows, other programs */ if (this.start < 0) void this.material.sharpen(this.ctx.assets, this.ctx.renderer); }
}
