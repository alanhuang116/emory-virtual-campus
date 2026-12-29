// Panes that the ground covers. The land inside a house is as high as the survey says, often a storey higher than the doorstep on the low side; where the surface rises to it before the wall instead of behind it, a
// bank of earth or a slab of concrete stands in front of the glass. For every pane near the ground this asks how high the land lies a hand's breadth in front of it, and how high where somebody stands who looks at it.
import { decodePage } from '../src/world/buildings/decode.ts';
import { CELL, ORIGIN, STEP } from '../src/world/buildings/format.ts';
import type { Real } from './ride-world.ts';
import { ACROSS, drawnGround, NORTH, TILE as SIDE, WEST } from '../tools/ground/drawn.ts';

type Index = { files: [string, number, ...number[]][]; buildings: number[][]; chunks: number[][] };
/** `cliff`: free where one stands, covered right before the glass. `buried`: the land lies that high farther out too. Square metres, the place where most of it is, metres of the highest cover. */
export interface Covered { name: string; house: number; cliff: number; buried: number; x: number; y: number; z: number; most: number }
const NEAR = 0.04, OUT = 1.6, OVER = 0.08;

export async function covered(R: Real, only: (name: string) => boolean = () => true): Promise<Covered[]> {
  const ix = await R.files.json<Index>('buildings/index.json'), best = new Int8Array(ix.buildings.length).fill(9), page = ix.buildings.map(() => ''), pages = new Map<number, number[][]>(), q = new Float64Array(9), g = (x: number, z: number): number => R.world.groundHeight(x, z);
  for (const c of ix.chunks) { const l = ix.files[c[0]][1]; if (l < 3) best[c[1]] = Math.min(best[c[1]], l); }
  for (const c of ix.chunks) if (ix.files[c[0]][1] === best[c[1]]) { page[c[1]] ||= ix.files[c[0]][0].replace('near/', ''); if (c[5] && only(page[c[1]])) { const l = pages.get(c[0]); if (l) l.push(c); else pages.set(c[0], [c]); } }
  // first by the heights of the land alone, which is quick; then the drawn surface is asked at the places that are left: under most of a house none is drawn
  interface Look { house: number; x: number; y: number; z: number; px: number; py: number; pz: number; area: number; low: boolean } const by = new Map<string, Look[]>();
  for (const [f, l] of pages) { const d = decodePage(await R.files.bytes(`buildings/${ix.files[f][0]}.bin.gz`)); for (const c of l) for (let i = c[2] + c[3] + c[4]; i < c[2] + c[3] + c[4] + c[5]; i += 3) {
    for (let k = 0; k < 3; k++) { const o = d.index[i + k] * 4, w = d.aPos[o + 3]; q[k * 3] = d.aPos[o] / STEP + (w & 31) * CELL + ORIGIN[0]; q[k * 3 + 1] = d.aPos[o + 1] / STEP + (w >> 10) * CELL + ORIGIN[1]; q[k * 3 + 2] = d.aPos[o + 2] / STEP + ((w >> 5) & 31) * CELL + ORIGIN[2]; }
    const ax = q[3] - q[0], ay = q[4] - q[1], az = q[5] - q[2], bx = q[6] - q[0], by_ = q[7] - q[1], bz = q[8] - q[2]; let nx = ay * bz - az * by_, nz = ax * by_ - ay * bx; const ny = az * bx - ax * bz, a = Math.hypot(nx, ny, nz); if (a < 0.02 || Math.abs(ny) > 0.3 * a) continue;
    const h = Math.hypot(nx, nz); nx /= h; nz /= h; const N = 4, area = a / 2 / ((N * (N + 1)) / 2);
    for (let u = 0; u < N; u++) for (let v = 0; v < N - u; v++) {
      const s = (u + 1 / 3) / N, t = (v + 1 / 3) / N, px = q[0] + ax * s + bx * t, py = q[1] + ay * s + by_ * t, pz = q[2] + az * s + bz * t, x = px + nx * NEAR, z = pz + nz * NEAR; if (g(x, z) < py) continue;
      const tx = Math.floor((x - WEST) / SIDE), tz = Math.floor((z - NORTH) / SIDE), key = `${tx},${tz}`, o = { house: c[1], x, y: 0, z, px, py, pz, area, low: g(px + nx * OUT, pz + nz * OUT) < py }, m = by.get(key); if (m) m.push(o); else by.set(key, [o]);
    }
  } }
  const tile = await drawnGround(R.files, R.world.terrain), all = new Map<number, Covered>();
  for (const [key, l] of by) {
    const [tx, tz] = key.split(',').map(Number); if (tx < 0 || tz < 0 || tx >= ACROSS || tz >= ACROSS) continue; const t = await tile(tx, tz); if (!t) continue; const { pos: P, idx: I } = t; for (const o of l) o.y = -1e9;
    let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9; for (const o of l) { x0 = Math.min(x0, o.x); x1 = Math.max(x1, o.x); z0 = Math.min(z0, o.z); z1 = Math.max(z1, o.z); }
    for (let i = 0; i < I.length; i += 3) {
      const a = I[i] * 3, b = I[i + 1] * 3, c = I[i + 2] * 3, ax = P[a], az = P[a + 2], bx = P[b], bz = P[b + 2], cx = P[c], cz = P[c + 2]; if (Math.max(ax, bx, cx) < x0 || Math.min(ax, bx, cx) > x1 || Math.max(az, bz, cz) < z0 || Math.min(az, bz, cz) > z1) continue; const d = (bx - ax) * (cz - az) - (cx - ax) * (bz - az); if (Math.abs(d) < 1e-9) continue;
      for (const o of l) { const u = ((o.x - ax) * (cz - az) - (cx - ax) * (o.z - az)) / d, v = ((bx - ax) * (o.z - az) - (o.x - ax) * (bz - az)) / d; if (u >= -1e-4 && v >= -1e-4 && u + v <= 1.0001) o.y = Math.max(o.y, P[a + 1] + (P[b + 1] - P[a + 1]) * u + (P[c + 1] - P[a + 1]) * v); }
    }
    for (const o of l) { const over = o.y - o.py; if (over < OVER) continue; let r = all.get(o.house); if (!r) all.set(o.house, (r = { name: page[o.house], house: o.house, cliff: 0, buried: 0, x: 0, y: 0, z: 0, most: 0 })); if (o.low) { r.cliff += o.area; if (over > r.most) { r.most = over; r.x = o.px; r.y = o.py; r.z = o.pz; } } else r.buried += o.area; }
  }
  return [...all.values()].sort((a, b) => b.cliff - a.cliff);
}
