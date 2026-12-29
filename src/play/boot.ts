import * as THREE from 'three';
import { Engine } from '../core/engine.ts';
import { part } from '../core/line.ts';
import type { GameSystem, QualityTier, SurfaceType } from '../core/types.ts';
import { Input } from '../player/input.ts';
import { PlayerSystem, type AvatarLike } from '../player/player.ts';
import { loadBakedLight, loadLamps, refineBakedLight } from '../render/bakedLight.ts';
import { readSoup } from '../world/buildings/soup.ts';
import { Cushion } from '../world/cushion.ts';
import { World } from '../world/query.ts';
import { loadTerrain, type WorldInfo } from '../world/terrainData.ts';
import { InteractSystem, type Seat } from './interact.ts';
import { addPlugs, type Plugs } from './plugs.ts';

export interface Campus {
  engine: Engine; world: World; input: Input; player: PlayerSystem; interact: InteractSystem;
  systems: Partial<Record<ModuleName, GameSystem>>; failed: Partial<Record<ModuleName, string>>;
}

/** Placeholder until the real avatar has loaded: invisible, so nobody ever sees a capsule. */
export const ghost = (): AvatarLike => ({ object3D: new THREE.Group(), update() {} });

/** The parts of the world, each in its own chunk. A part that fails to load is left out; the rest of the campus still opens. */
const MODULES = import.meta.glob(['../sky/sky.ts', '../world/terrain.ts', '../world/buildings.ts', '../world/vegetation.ts', '../world/props.ts', '../world/life.ts', '../characters/crowd.ts']) as Record<string, () => Promise<Record<string, new () => GameSystem>>>;
const PARTS = { crowd: ['../characters/crowd.ts', 'CrowdSystem'], life: ['../world/life.ts', 'LifeSystem'], props: ['../world/props.ts', 'PropSystem'], vegetation: ['../world/vegetation.ts', 'VegetationSystem'], buildings: ['../world/buildings.ts', 'BuildingSystem'], terrain: ['../world/terrain.ts', 'TerrainSystem'], sky: ['../sky/sky.ts', 'SkySystem'] } as const;
export type ModuleName = keyof typeof PARTS;

export async function loadWorld(engine: Engine): Promise<World> {
  const terrain = await loadTerrain(engine.assets), world = new World(terrain), info = terrain.world as WorldInfo; engine.ctx.world = world;
  const s = info.surface, jobs: Promise<unknown>[] = [loadBakedLight(engine.assets, engine.tier === 'mini' || engine.tier === 'low')];
  engine.events.on('quality:changed', () => { if (engine.tier !== 'mini' && engine.tier !== 'low') void refineBakedLight(); });
  if (s) jobs.push(engine.assets.bytes(s.file).then((b) => world.setSurface({ data: new Uint8Array(b), cols: s.cols, rows: s.rows, x0: s.x0, y1: s.y1, res: s.res, names: s.classes as SurfaceType[] })));
  let n = 0; engine.onFrame(() => { if (++n === 45) void loadLamps(engine.assets, engine.tier === 'mini' || engine.tier === 'low'); }); // half a megabyte nobody needs before the first picture
  await Promise.all(jobs); return world;
}

export async function createCampus(host: HTMLElement, tier: QualityTier | 'auto', progress?: (done: number, total: number) => void): Promise<Campus> {
  const engine = new Engine(host, tier); if (progress) engine.assets.onProgress(progress); const world = await loadWorld(engine), input = new Input(engine.renderer.domElement);
  const player = new PlayerSystem(input), interact = new InteractSystem(); await Promise.all([player.init(engine.ctx), interact.init(engine.ctx)]); player.setAvatar(ghost());
  interact.seated = () => player.seated; interact.heading = () => player.yaw; engine.add(player); return { engine, world, input, player, interact, systems: {}, failed: {} };
}

/** Loads the parts side by side, then registers them in drawing order: people before things, the sky last because it meters the light. */
export async function loadModules(c: Campus, skip: ReadonlySet<string> = new Set()): Promise<Record<string, number>> {
  const t0 = performance.now(), times: Record<string, number> = {};
  await Promise.all((Object.keys(PARTS) as ModuleName[]).map(async (k) => {
    const [file, cls] = PARTS[k], load = MODULES[file]; if (skip.has(k)) return; if (!load) { c.failed[k] = 'not built yet'; return; }
    try { const s = new (await part(load))[cls](); await s.init(c.engine.ctx); c.systems[k] = s; times[k] = Math.round(performance.now() - t0); } catch (e) { c.failed[k] = String((e as Error)?.stack ?? e).slice(0, 600); console.error(`module ${k}`, e); }
  }));
  for (const k of Object.keys(PARTS) as ModuleName[]) { const s = c.systems[k]; if (s) c.engine.add(s); } return times;
}

/** Everything that stops or carries the player. */
export async function loadCollision(c: Campus): Promise<void> {
  const { engine, world, systems, interact } = c, soup = async (path: string, put: (p: Float32Array, i: Uint32Array) => void) => {
    // Plain as the tools write them (tools/ground/raised.mjs, tools/buildings/pack), packed to a third of that in the published campus (vite.config.ts): readSoup knows both.
    try { put(...readSoup(await engine.assets.bytes(path))); } catch (e) { console.error(`collision ${path}`, e); }
  };
  const plugs = engine.assets.json<Plugs>('world/plugs.json').catch(() => null); // invisible plates in front of the holes in houses (tools/play/check.mjs pits --seal)
  await Promise.all([engine.assets.bytes('ground/cushion.bin.gz').then((b) => world.setCushion(new Cushion(b)), () => {}), soup('ground/walk.bin.gz', (p, i) => world.addWalkable(p, i)), soup('ground/solid.bin.gz', (p, i) => world.addSolid(p, i)), soup('buildings/colliders.bin.gz', (p, i) => { world.addSolid(p, i); world.addWalkable(p, i); })]);
  const veg = systems.vegetation as unknown as { trunks?(): Float32Array } | undefined, props = systems.props as unknown as { seats?(): Seat[]; colliders?(): { posts?: ArrayLike<number>; pos?: Float32Array; idx?: Uint32Array } } | undefined;
  if (veg?.trunks) { const t = veg.trunks(), n = t.length / 3, q = new Float32Array(n * 5); for (let i = 0; i < n; i++) { const x = t[i * 3], z = t[i * 3 + 1], g = world.groundHeight(x, z); q.set([x, z, t[i * 3 + 2], g - 1, g + 4], i * 5); } world.addPosts(q); }
  if (props?.colliders) { const k = props.colliders(); if (k.posts) world.addPosts(k.posts); if (k.pos && k.idx) world.addSolid(k.pos, k.idx); }
  addPlugs(world, await plugs); if (props?.seats) interact.addSeats(props.seats()); world.build();
}
