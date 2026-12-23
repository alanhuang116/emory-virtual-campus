// Invisible plates in front of the holes in houses. Behind their walls the houses are hollow, and where a pane or the corner of a wall has no solid a visitor would walk or jump into them.
// tools/play/check.mjs pits --seal finds the holes with the visitor's own body and writes public/assets/world/plugs.json; tools/refresh.mjs does it again whenever houses have been packed.
import type { World } from '../world/query.ts';

/** Both ends (x east, z south), lower and upper edge in metres, and the house, for whoever reads the file. */
export type Plate = [x0: number, z0: number, x1: number, z1: number, low: number, high: number, house: string];
export interface Plugs { plates: Plate[] }

/** Two triangles for every plate. */
export function plateSoup(l: readonly Plate[]): { pos: Float32Array; idx: Uint32Array } {
  const pos = new Float32Array(l.length * 12), idx = new Uint32Array(l.length * 6); l.forEach(([x0, z0, x1, z1, low, high], i) => { pos.set([x0, low, z0, x1, low, z1, x1, high, z1, x0, high, z0], i * 12); idx.set([0, 1, 2, 0, 2, 3].map((v) => v + i * 4), i * 6); }); return { pos, idx };
}
/** Before `world.build()`. */
export function addPlugs(world: World, file: Plugs | null): void { if (file?.plates.length) { const s = plateSoup(file.plates); world.addSolid(s.pos, s.idx); } }
