import * as THREE from 'three';
import type { GameContext, GameSystem, QualitySettings } from '../core/types.ts';
import { pace } from '../core/pace.ts';
import { G, LAYER_SHADOW_PROXY } from '../render/globals.ts';
import { addSteps, CutCells, type CutInfo } from './terrain/cut.ts';
import { pieceFile } from './terrain/data.ts';
import { FarGround, GroundCaster } from './terrain/far.ts';
import { GroundMaterial, isSmall } from './terrain/material.ts';
import { RunMesh } from './terrain/runs.ts';
import { NOISE } from './terrain/noise.ts';
import { NearGround } from './terrain/tiles.ts';
import { keepClouds } from './snow.ts';
import { loadTerrain, type TerrainData } from './terrainData.ts';

/** Where the walk begins; the ground there is ready before the loading screen goes away. */
const START = new THREE.Vector3(-60, 0, 30);
interface Reach { /** Metres to the end of the fine and of the coarse tiles. */ near: [number, number]; /** Metres to the end of the finer cells of the distance. */ far: number; /** Room for so many vertices to begin with, and bytes on the card at the most. */ verts: number; most: number; /** Pieces of the ground file in the worker's memory, of either kind. */ keep: number }
const REACH: Record<QualitySettings['tier'], Reach> = {
  mini: { near: [0, 64], far: 200, verts: 60e3, most: 8e6, keep: 9 }, low: { near: [30, 96], far: 220, verts: 90e3, most: 12e6, keep: 12 }, medium: { near: [52, 140], far: 280, verts: 160e3, most: 24e6, keep: 20 },
  high: { near: [80, 200], far: 420, verts: 300e3, most: 40e6, keep: 32 }, ultra: { near: [120, 300], far: 600, verts: 500e3, most: 80e6, keep: 60 },
};
/** Seconds from the first picture to the files that only make it finer; on the development pages they follow at once. */
const LATER = import.meta.env.DEV ? 0 : 2.5;
/** Bytes that go to the card in one picture: while somebody walks, and while the picture is held dark after a jump. */
const STEADY = 2e5, RUSH = 1e9;
const wait = (ms: number): Promise<void> => new Promise((f) => setTimeout(f, ms));

/** Lawns, walks, streets, kerbs and everything else underfoot. */
export class TerrainSystem implements GameSystem {
  readonly name = 'terrain'; private ctx!: GameContext; private rush = 0; private start = 0; private done!: () => void; private loading = 0; data!: TerrainData; near!: NearGround; far!: FarGround; caster!: GroundCaster; material!: GroundMaterial;
  /** Resolves when nothing more is on its way: full textures and the ground some way beyond what is drawn. */
  readonly whole = new Promise<void>((f) => { this.done = f; });

  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; const a = ctx.assets, p = ctx.player.position, at = (p.lengthSq() > 1 ? p : START).clone(), few = !ctx.renderer.extensions.has('WEBGL_multi_draw'), none = (e: unknown): null => { console.error('ground:', e); return null; };
    const [data, material, cut, away] = await Promise.all([loadTerrain(a), GroundMaterial.load(a, ctx.quality, ctx.renderer), a.bytes('ground/cuts.bin.gz').catch(none), a.bytes('ground/far.bin.gz').catch(none)]);
    this.data = data; this.material = material; const c = data.core, i = c.info, heights = { data: c.data, offset: i.offset, scale: i.scale, cols: i.cols, rows: i.rows, x0: i.x0, y1: i.y1 }, cuts = (i as { cut?: CutInfo }).cut && cut ? { data: cut, offset: i.offset, scale: i.scale } : null; if (cuts) addSteps(c, new CutCells(cuts));
    this.near = new NearGround(ctx.renderer, { init: true, heights, cuts }, c, material.near, REACH[ctx.quality.tier].verts, few); this.near.onMissing = (k) => void this.fetch(k); await pace(); this.far = await FarGround.make(data, material.far, away, few); this.caster = new GroundCaster(c, LAYER_SHADOW_PROXY); await pace();
    this.near.onCovered = () => this.far.hide(this.near.covered); this.near.onMaps = (m) => { keepClouds(m.noise, NOISE); material.setMaps(m); }; this.near.mesh.userData.textures = material.textures; ctx.scene.add(this.near.mesh, ...this.near.layers, this.far.mesh, this.caster.mesh); this.setQuality(ctx.quality);
    ctx.events.on('player:teleport', () => { this.rush = 90; }); at.y = data.height(at.x, at.z) + 1.7;
    let ready = false; void this.near.settled().then(() => { ready = true; }); for (let t = performance.now(); !ready && performance.now() - t < 8000;) { this.near.update(at, RUSH); await wait(4); } this.far.update(at); this.caster.update(G.uEmSunDir.value.y); this.rush = 120;
  }
  private async fetch(k: number): Promise<void> { let b: ArrayBuffer | null = null; this.loading++; try { b = await this.ctx.assets.bytes(pieceFile(k)); } catch (e) { console.error('ground:', e); } this.loading--; this.near.add(k, b); }
  /** Rain, drying and snow have programs of their own, made when the weather turns for the first time: 0 none, 1 in the making, 2 ready. */
  private weather = 0; private calm = 1e3;
  private turned(): boolean { const w = G.uEmWeather.value; return w.x > 0.003 || w.z > 0.001; }
  private async prepare(): Promise<void> {
    if (this.weather) return; this.weather = 1; const m = this.material, make = this.small ? [m.shortWeather] : m.weather; const { renderer: r, camera, scene } = this.ctx, was = r.getRenderTarget(), rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType }); let job: Promise<unknown>; try { r.setRenderTarget(rt); job = r.compileAsync(this.near.samples(make), camera, scene); } finally { r.setRenderTarget(was); rt.dispose(); } await job; await new Promise((ok) => setTimeout(ok, 2000)); /* the driver is not done yet when the browser says so: put on at once, the next picture would wait for it, 0.1 s here and three times that on a laptop; the rain needs these seconds to wet the ground anyway */ if (make[0] === (this.small ? m.shortWeather : m.weather[0]) && this.weather === 1) this.weather = 2;
  }
  /** One program for everything on small devices, four long ones on all others. */
  private small = false; private wish = 0;
  private get nears(): THREE.Material[] { const m = this.material, wet = this.weather === 2 && this.calm < 5; return this.small ? [wet ? m.shortWeather : m.short] : wet ? m.weather : m.near; }
  private wear(): void { const m = this.nears; this.near.use(m); this.far.mesh.material = this.small ? m[0] : this.material.far; }
  private dress(small: boolean): void { if (small !== this.small) this.weather = 0; this.small = small; this.wear(); }
  /** After a change of quality: at once when nothing is missing, otherwise when the maps and programs are there. */
  private async redress(q: QualitySettings): Promise<void> {
    const at = ++this.wish, small = isSmall(q), m = this.material; if (small) this.dress(true); await m.fit(this.ctx.assets, q); if (at !== this.wish || small === this.small) return;
    const { renderer: r, camera, scene } = this.ctx, was = r.getRenderTarget(), rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType }), s = this.near.samples(m.near); s.add(new RunMesh(this.far.mesh.geometry, m.far, 'ground-far')); let job: Promise<unknown> = Promise.resolve();
    try { r.setRenderTarget(rt); job = r.compileAsync(s, camera, scene); } finally { r.setRenderTarget(was); rt.dispose(); } await job; if (at === this.wish) this.dress(false);
  }
  compile(): void { if (!this.turned()) return; const m = this.material; this.ctx.renderer.compile(this.near.samples(this.small ? [m.shortWeather] : m.weather), this.ctx.camera, this.ctx.scene); this.weather = 2; this.calm = 0; this.wear(); }
  /** What the first picture can do without: the sharpest level of the textures, and the ground that comes into reach within the next hundred steps. */
  private async rest(): Promise<void> { try { await this.material.sharpen(this.ctx.assets); } catch (e) { console.error('ground:', e); } try { while (await this.ahead()); if (import.meta.env.DEV && !this.small) await this.prepare(); } finally { this.done(); } }
  /** Loads the nearest piece that will soon be needed; false when there is none. */
  private async ahead(): Promise<boolean> { const p = this.ctx.camera.position, k = this.loading < 2 ? this.near.next(p.x, p.z, 80) : -1; if (k < 0) return false; await this.fetch(k); return true; }
  update(dt: number): void {
    const now = performance.now(), eye = this.ctx.player.soon ?? this.ctx.camera.position; if (this.rush > 0) this.rush--; this.near.update(eye, this.rush ? RUSH : STEADY); this.far.update(eye); this.caster.update(G.uEmSunDir.value.y); this.material.update(dt);
    if (this.turned()) { this.calm = 0; void this.prepare(); } else this.calm += dt; this.wear();
    if (!this.start) this.start = now; else if (this.start > 0 && now - this.start > LATER * 1000) { this.start = -1; void this.rest(); } else if (this.start < 0 && !this.loading && this.material.uniforms.uGrFrame.value === 0) void this.ahead();
  }
  setQuality(q: QualitySettings): void { const r = REACH[q.tier], n = this.near; [n.r0, n.r1] = r.near; n.most = r.most; n.keep = r.keep; this.far.reach = r.far; this.material.setQuality(q); if (this.weather === 2) this.weather = 0; /* other shadows, other programs */ if (this.start < 0) void this.material.sharpen(this.ctx.assets); if (this.dressed) void this.redress(q); else { this.dressed = true; this.dress(isSmall(q)); } }
  private dressed = false;
}
