import type { AssetLoader } from '../core/types.ts';

/** An entrance: the foot of the door in world units. `heading` is where somebody looks who comes out. */
export interface Door { id: string; /** Of places.json. */ place: string | null; /** Of the house, as it is on the map. */ name: string | null; x: number; y: number; z: number; heading: number; w: number }
/** Metres on foot that a side door has to save before anybody is sent to it instead of a main entrance, which is wide; how many doors of one place are looked at; and how far from the footpaths a door may be. */
const SIDE = 60, MAIN = 1.5, MOST = 8, AWAY = 25;
const sound = (d: Partial<Door> | null): d is Door => !!d && typeof d === 'object' && typeof d.id === 'string' && [d.x, d.y, d.z, d.heading].every((v) => Number.isFinite(v));

/**
 * The doors of the houses. They begin as positions from the map and give way to exact ones as houses are finished, so they are read while the game runs and written down
 * nowhere else. Without the file there are simply no doors.
 *
 *     const doors = await Doors.load(ctx.assets), d = doors.nearest('white-hall', p.x, p.z, (a, b, c, e) => graph.route(a, b, c, e)), end = d && front(d);
 */
export class Doors {
  private by = new Map<string, Door[]>();
  constructor(readonly all: readonly Door[] = []) { for (const d of all) for (const k of [d.place, d.id.replace(/-\d+$/, '')]) if (k) { const l = this.by.get(k); if (l) l.push(d); else this.by.set(k, [d]); } }
  static async load(assets: Pick<AssetLoader, 'json'>): Promise<Doors> { try { const l = await assets.json<unknown>('buildings/doors.json'); return new Doors((Array.isArray(l) ? l : []).filter(sound)); } catch (e) { console.warn('doors', e); return new Doors(); } }
  /** By the place, or by the house on the map ("way-123"). */
  of(id: string): readonly Door[] { return this.by.get(id) ?? []; }
  /** The main entrance with the shortest way on foot; what lies between the end of the footpath and the door counts double, and a loading dock that no footpath leads to is the last resort. `own`: does it belong to the place itself? Some places are
   *  groups of houses, and a hall next door is not where one wanted to go. */
  nearest(id: string, x: number, z: number, route?: (x0: number, z0: number, x1: number, z1: number) => { length: number; points?: Float32Array } | null, own?: (d: Door) => boolean): Door | null {
    const l = this.of(id).filter((d) => !own || own(d)).map((d) => { const f = front(d), side = d.w < MAIN ? SIDE : 0; return { d, f, side, far: Math.hypot(f.x - x, f.z - z) + side }; }).sort((a, b) => a.far - b.far).slice(0, MOST); let best: Door | null = null, low = Infinity;
    for (const { d, f, side, far } of l) { const r = route?.(x, z, f.x, f.z), p = r?.points, n = p?.length ?? 0, gap = n > 1 ? Math.hypot(p![n - 2] - f.x, p![n - 1] - f.z) : 0, v = r ? r.length + side + 2 * gap + (gap > AWAY ? 1e4 : 0) : 1e5 + far; if (v < low) { low = v; best = d; } } return best;
  }
}
/** Where one stands who is about to go in. */
export function front(d: Door, m = 2): { x: number; z: number } { const a = (d.heading * Math.PI) / 180; return { x: d.x + Math.sin(a) * m, z: d.z - Math.cos(a) * m }; }
