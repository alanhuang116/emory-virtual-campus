// The real campus without pictures, for measurements in node: ground, stairs, walls, trunks and the posts and boxes of the props, put together as src/play/boot.ts does it.
// @ts-expect-error the project has no types of node
import { readFileSync } from 'node:fs';
// @ts-expect-error the project has no types of node
import { gunzipSync } from 'node:zlib';
import type { SurfaceType } from '../src/core/types.ts';
import { PropSystem } from '../src/world/props.ts';
import { loadLibrary, type PropLibrary } from '../src/world/props/library.ts';
import { loadPlaces, type Places } from '../src/world/props/places.ts';
import { World } from '../src/world/query.ts';
import { addSteps, CutCells, type CutInfo } from '../src/world/terrain/cut.ts';
import { loadTerrain, type WorldInfo } from '../src/world/terrainData.ts';
import { VegetationSystem } from '../src/world/vegetation.ts';

const read = (path: string): ArrayBuffer => { const raw = readFileSync(`public/assets/${path}`), b = raw[0] === 0x1f && raw[1] === 0x8b ? gunzipSync(raw) : raw; return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer; };
export const files = { bytes: async (p: string): Promise<ArrayBuffer> => read(p), json: async <T>(p: string): Promise<T> => JSON.parse(new TextDecoder().decode(read(p))) as T };
export interface Real { world: World; places: Places; lib: PropLibrary; bikes: Thing[]; /** Every prop, its model by number in `lib.types`. */ things: Thing[] }
export interface Thing { type: number; x: number; y: number; z: number; heading: number }
/** A system without its constructor, of which only the collisions are wanted: any list it keeps for something else begins empty. */
const lists = (proto: object): object => new Proxy(Object.create(proto) as Record<string | symbol, unknown>, { get: (t, k) => { if (typeof k === 'string' && !(k in t)) t[k] = []; return t[k]; } });
let made: Promise<Real> | null = null;
export function campusWorld(): Promise<Real> {
  return (made ??= (async () => {
    const terrain = await loadTerrain(files), g = terrain.core.info, steps = (g as { cut?: CutInfo }).cut; if (steps) addSteps(terrain.core, new CutCells({ data: read(steps.file), offset: g.offset, scale: g.scale })); // as src/world/terrain.ts does
    const world = new World(terrain), s = (terrain.world as WorldInfo).surface!; world.setSurface({ data: new Uint8Array(read(s.file)), cols: s.cols, rows: s.rows, x0: s.x0, y1: s.y1, res: s.res, names: s.classes as SurfaceType[] });
    const soup = (path: string, put: (p: Float32Array, i: Uint32Array) => void): void => { const b = read(path), h = new Uint32Array(b, 0, 2); put(new Float32Array(b, 8, h[0] * 3), new Uint32Array(b, 8 + h[0] * 12, h[1])); };
    soup('ground/walk.bin.gz', (p, i) => world.addWalkable(p, i)); soup('ground/solid.bin.gz', (p, i) => world.addSolid(p, i)); soup('buildings/colliders.bin.gz', (p, i) => { world.addSolid(p, i); world.addWalkable(p, i); });
    type Veg = { ctx: unknown; posts: number[]; kit: { models: unknown[] }; loadTrees(c: unknown): Promise<unknown>; grow(d: unknown): Iterable<unknown>; trunks(): Float32Array }; const v = lists(VegetationSystem.prototype) as Veg, own = { world, assets: files }, js = await files.json<{ models: object[] }>('vegetation/models.json'); v.ctx = own; v.posts = []; v.kit = { models: js.models.map((m, index) => ({ ...m, index })) }; for (const _ of v.grow(await v.loadTrees(own))) void _;
    const t = v.trunks(), n = t.length / 3, q = new Float32Array(n * 5); for (let i = 0; i < n; i++) { const g = world.groundHeight(t[i * 3], t[i * 3 + 1]); q.set([t[i * 3], t[i * 3 + 1], t[i * 3 + 2], g - 1, g + 4], i * 5); } world.addPosts(q);
    type Pr = { places: Places; lib: PropLibrary; ground: unknown; autumn: number[]; items: { type: number; x: number; y: number; z: number; heading: number }[]; build(): Pr['items']; colliders(): { posts: Float32Array; pos: Float32Array; idx: Uint32Array } }; const p = lists(PropSystem.prototype) as Pr, places = await loadPlaces(files), lib = await loadLibrary(files); p.places = places; p.lib = lib; p.ground = terrain; p.autumn = []; p.items = [];
    // Somebody may be at work on the props.
    try { p.items = p.build(); const k = p.colliders(); world.addPosts(k.posts); world.addSolid(k.pos, k.idx); } catch (e) { console.warn('the campus without its props:', e); } world.build(); const bike = places.types.indexOf('bike'); return { world, places, lib, bikes: p.items.filter((_, i) => places.type[i] === bike), things: p.items };
  })());
}
