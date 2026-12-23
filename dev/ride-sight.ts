// What one sees of the houses: the upright faces of every model as they are drawn from near by, or its floors and roofs, read from the published pages, in a world of their own where rays can ask for them. The tool
// that closes the holes in houses (ride-seal.ts) compares them with the solids, which are made separately and by hand: a pane or a front that was forgotten there can be walked through. `floats` in ride-ways.ts
// compares the floors: does one stand on what one sees?
import { decodePage } from '../src/world/buildings/decode.ts';
import { CELL, ORIGIN, STEP } from '../src/world/buildings/format.ts';
import { World } from '../src/world/query.ts';
import type { Real } from './ride-world.ts';

export interface Sight { world: World; /** Nine numbers a triangle. */ pos: Float32Array }
type Index = { files: [string, number, ...number[]][]; buildings: number[][]; chunks: number[][]; panes?: [string, number, number, number, number[], number[][]] };
const FROM = [-600, -940, 800, 460];

export async function sightOf(R: Real, floors = false): Promise<Sight> {
  const ix = await R.files.json<Index>('buildings/index.json'), best = new Int8Array(ix.buildings.length).fill(9), here = (b: readonly number[]): boolean => b[3] > FROM[0] && b[0] < FROM[2] && b[5] > FROM[1] && b[2] < FROM[3], pages = new Map<number, number[][]>(), out: number[] = [], q = new Float64Array(9);
  for (const c of ix.chunks) { const l = ix.files[c[0]][1]; if (l < 3) best[c[1]] = Math.min(best[c[1]], l); } // the finest level a house has
  for (const c of ix.chunks) if (ix.files[c[0]][1] === best[c[1]] && here(ix.buildings[c[1]])) { const l = pages.get(c[0]); if (l) l.push(c); else pages.set(c[0], [c]); }
  const take = (d: ReturnType<typeof decodePage>, first: number, count: number): void => { for (let i = first; i < first + count; i += 3) {
    for (let k = 0; k < 3; k++) { const o = d.index[i + k] * 4, w = d.aPos[o + 3]; q[k * 3] = d.aPos[o] / STEP + (w & 31) * CELL + ORIGIN[0]; q[k * 3 + 1] = d.aPos[o + 1] / STEP + (w >> 10) * CELL + ORIGIN[1]; q[k * 3 + 2] = d.aPos[o + 2] / STEP + ((w >> 5) & 31) * CELL + ORIGIN[2]; }
    const ax = q[3] - q[0], ay = q[4] - q[1], az = q[5] - q[2], bx = q[6] - q[0], by = q[7] - q[1], bz = q[8] - q[2], nx = ay * bz - az * by, ny = az * bx - ax * bz, nz = ax * by - ay * bx, l = Math.hypot(nx, ny, nz);
    if (l > 1e-4 && (floors ? Math.abs(ny) > 0.5 * l : Math.abs(ny) < 0.5 * l && Math.max(q[1], q[4], q[7]) - Math.min(q[1], q[4], q[7]) > 0.15)) for (let k = 0; k < 9; k++) out.push(q[k]);
  } };
  for (const [f, l] of pages) { const d = decodePage(await R.files.bytes(`buildings/${ix.files[f][0]}.bin.gz`)); for (const c of l) take(d, c[2], c[3] + c[4] + c[5]); }
  if (ix.panes && !floors) { const d = decodePage(await R.files.bytes(`buildings/${ix.panes[0]}.bin.gz`)); for (const [, first, count, ...b] of ix.panes[5]) if (here(b)) take(d, first, count); }
  const pos = new Float32Array(out), idx = new Uint32Array(pos.length / 3); for (let i = 0; i < idx.length; i++) idx[i] = i; const world = new World(R.world.terrain); world.addSolid(pos, idx); world.build(); return { world, pos };
}
