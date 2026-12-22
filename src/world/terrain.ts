import * as THREE from 'three';
import type { GameContext, GameSystem, QualitySettings } from '../core/types.ts';
import { LAYER_SHADOW_PROXY } from '../render/globals.ts';
import type { GroundTable } from './terrain/data.ts';
import { GroundMaterial } from './terrain/material.ts';
import { FarGround, GroundCaster, NearGround } from './terrain/tiles.ts';
import { loadTerrain, type TerrainData } from './terrainData.ts';

/** Where the walk begins; the ground there is ready before the loading screen goes away. */
const START = new THREE.Vector3(-60, 0, 30);
/** Reach of the finest and the middle level of detail in metres. */
const REACH: Record<QualitySettings['tier'], [number, number]> = { low: [36, 100], medium: [52, 140], high: [80, 200], ultra: [120, 300] };

/** Lawns, walks, streets, kerbs and everything else underfoot. */
export class TerrainSystem implements GameSystem {
  readonly name = 'terrain'; private ctx!: GameContext; private rush = 0; data!: TerrainData; near!: NearGround; far!: FarGround; caster!: GroundCaster; material!: GroundMaterial;

  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; const a = ctx.assets, [data, table, ground, soil, material] = await Promise.all([loadTerrain(a), a.json<GroundTable>('ground/ground.json'), a.bytes('ground/ground.bin.gz'), a.bytes('ground/soil.bin.gz'), GroundMaterial.load(a, ctx.quality)]);
    this.data = data; this.material = material; const c = data.core, i = c.info, heights = { data: c.data, cols: i.cols, rows: i.rows, x0: i.x0, y1: i.y1 };
    this.near = new NearGround(table, { init: true, table, ground, heights, soil: { data: new Uint8Array(soil), cols: 720, rows: 720, res: 2 } }, c, material.near); this.far = new FarGround(c, data.outer, material.far); this.caster = new GroundCaster(c, LAYER_SHADOW_PROXY);
    this.near.onCovered = () => this.far.hide(this.near.covered); this.near.onNoise = (n) => material.setNoise(n); this.near.mesh.userData.textures = material.textures; ctx.scene.add(this.near.mesh, ...this.near.layers, this.far.mesh, this.caster.mesh); this.setQuality(ctx.quality);
    ctx.events.on('player:teleport', () => { this.rush = 90; }); const p = ctx.player.position, at = (p.lengthSq() > 1 ? p : START).clone(); at.y = data.height(at.x, at.z) + 1.7;
    let ready = false; void this.near.settled().then(() => { ready = true; }); for (let t = performance.now(); !ready && performance.now() - t < 8000;) { this.near.update(at, 40); await new Promise((f) => setTimeout(f, 4)); } this.rush = 120;
  }
  update(dt: number): void { if (this.rush > 0) this.rush--; this.near.update(this.ctx.camera.position, this.rush ? 12 : 2); this.material.update(dt); }
  setQuality(q: QualitySettings): void { [this.near.r0, this.near.r1] = REACH[q.tier]; this.material.setQuality(q); }
}
