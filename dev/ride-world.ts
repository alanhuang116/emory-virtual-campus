// The real campus without pictures, for measurements in node and in the page: ground, stairs, walls, trunks and the posts and boxes of the props, put together as src/play/boot.ts does it.
import type { SurfaceType } from '../src/core/types.ts';
import { PropSystem } from '../src/world/props.ts';
import { loadLibrary, type PropLibrary } from '../src/world/props/library.ts';
import { loadPlaces, type Places } from '../src/world/props/places.ts';
import { addPlugs, type Plugs } from '../src/play/plugs.ts';
import { Cushion } from '../src/world/cushion.ts';
import { World } from '../src/world/query.ts';
import { addSteps, CutCells, type CutInfo } from '../src/world/terrain/cut.ts';
import { loadTerrain, type WorldInfo } from '../src/world/terrainData.ts';
import { VegetationSystem } from '../src/world/vegetation.ts';

/** Where the data comes from: the disk in node (ride-campus.ts), `ctx.assets` in the page. */
export interface Files { bytes(path: string): Promise<ArrayBuffer>; json<T>(path: string): Promise<T> }
export interface Thing { type: number; x: number; y: number; z: number; heading: number }
export interface Real { world: World; files: Files; places: Places; lib: PropLibrary; bikes: Thing[]; /** Every prop, its model by number in `lib.types`. */ things: Thing[] }
/** A system without its constructor, of which only the collisions are wanted: any list it keeps for something else begins empty. */
const lists = (proto: object): object => new Proxy(Object.create(proto) as Record<string | symbol, unknown>, { get: (t, k) => { if (typeof k === 'string' && !(k in t)) t[k] = []; return t[k]; } });
/** Triangles of a collision file: points, then corners. */
export async function soup(files: Files, path: string, put: (p: Float32Array, i: Uint32Array) => void): Promise<void> { const b = await files.bytes(path), h = new Uint32Array(b, 0, 2); put(new Float32Array(b, 8, h[0] * 3), new Uint32Array(b, 8 + h[0] * 12, h[1])); }

/** `plugged`: with the plates of ride-seal.ts before the holes in houses, as in the game. */
export async function makeWorld(files: Files, plugged = true): Promise<Real> {
  const terrain = await loadTerrain(files), g = terrain.core.info, steps = (g as { cut?: CutInfo }).cut; if (steps) addSteps(terrain.core, new CutCells({ data: await files.bytes(steps.file), offset: g.offset, scale: g.scale })); // as src/world/terrain.ts does
  const world = new World(terrain), s = (terrain.world as WorldInfo).surface!; world.setSurface({ data: new Uint8Array(await files.bytes(s.file)), cols: s.cols, rows: s.rows, x0: s.x0, y1: s.y1, res: s.res, names: s.classes as SurfaceType[] });
  await files.bytes('ground/cushion.bin.gz').then((b) => world.setCushion(new Cushion(b)), () => {}); await soup(files, 'ground/walk.bin.gz', (p, i) => world.addWalkable(p, i)); await soup(files, 'ground/solid.bin.gz', (p, i) => world.addSolid(p, i)); await soup(files, 'buildings/colliders.bin.gz', (p, i) => { world.addSolid(p, i); world.addWalkable(p, i); });
  type Veg = { ctx: unknown; posts: number[]; kit: { models: unknown[] }; loadTrees(c: unknown): Promise<unknown>; grow(d: unknown): Iterable<unknown>; trunks(): Float32Array }; const v = lists(VegetationSystem.prototype) as Veg, own = { world, assets: files }, js = await files.json<{ models: object[] }>('vegetation/models.json'); v.ctx = own; v.posts = []; v.kit = { models: js.models.map((m, index) => ({ ...m, index })) }; for (const _ of v.grow(await v.loadTrees(own))) void _;
  const t = v.trunks(), n = t.length / 3, q = new Float32Array(n * 5); for (let i = 0; i < n; i++) { const y = world.groundHeight(t[i * 3], t[i * 3 + 1]); q.set([t[i * 3], t[i * 3 + 1], t[i * 3 + 2], y - 1, y + 4], i * 5); } world.addPosts(q);
  type Pr = { places: Places; lib: PropLibrary; ground: unknown; autumn: number[]; items: Thing[]; build(): Thing[]; colliders(): { posts: Float32Array; pos: Float32Array; idx: Uint32Array } }; const p = lists(PropSystem.prototype) as Pr, places = await loadPlaces(files), lib = await loadLibrary(files); p.places = places; p.lib = lib; p.ground = terrain; p.autumn = []; p.items = [];
  // Somebody may be at work on the props.
  try { p.items = p.build(); const k = p.colliders(); world.addPosts(k.posts); world.addSolid(k.pos, k.idx); } catch (e) { console.warn('the campus without its props:', e); } if (plugged) addPlugs(world, await files.json<Plugs>('world/plugs.json').catch(() => null)); world.build(); const bike = places.types.indexOf('bike'); return { world, files, places, lib, bikes: p.items.filter((_, i) => places.type[i] === bike), things: p.items };
}
