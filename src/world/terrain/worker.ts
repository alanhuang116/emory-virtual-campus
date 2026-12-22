import { GroundData, type GroundTable, type Soil } from './data.ts';
import { noiseTexture } from './noise.ts';
import { Mesher, setOf, type Heights, type TileMesh } from './build.ts';
import { CutCells, type CutSource } from './cut.ts';

export interface InitMessage { init: true; table: GroundTable; heights: Heights; cuts: CutSource | null }
export interface PieceMessage { piece: number; data: ArrayBuffer }
export interface TileRequest { id: number; lod: 0 | 1; ix: number; iy: number; maxVerts: number; maxIndex: number }
export interface TileReply { id: number; parts: TileMesh[]; ms: number; noise?: Uint8Array }

/** Triangles in the order of the programs that draw them. */
function bySet(m: TileMesh): TileMesh {
  const n: [number, number, number] = [0, 0, 0], idx = new Uint32Array(m.idx.length); for (let t = 0; t < m.idx.length; t += 3) n[setOf(m.mat[m.idx[t] * 4])] += 3;
  const at = [0, n[0], n[0] + n[1]]; for (let t = 0; t < m.idx.length; t += 3) { const k = setOf(m.mat[m.idx[t] * 4]), a = at[k]; idx[a] = m.idx[t]; idx[a + 1] = m.idx[t + 1]; idx[a + 2] = m.idx[t + 2]; at[k] = a + 3; }
  m.idx = idx; m.groups = n; return m;
}
/** Cut a mesh into pieces that fit the fixed slots of the ground batch. */
export function chop(m: TileMesh, maxV: number, maxI: number): TileMesh[] {
  const nv = m.pos.length / 3; if (nv <= maxV && m.idx.length <= maxI) return [bySet(m)];
  const out: TileMesh[] = [], map = new Int32Array(nv).fill(-1); let list: number[] = [], idx: number[] = [];
  const flush = (): void => {
    if (!idx.length) return; const n = list.length, p = new Float32Array(n * 3), q = new Int8Array(n * 4), u = new Float32Array(n * 2), a = new Uint8Array(n * 4), b = new Uint8Array(n * 4); let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, z0 = 1e9, z1 = -1e9;
    list.forEach((v, i) => { for (let k = 0; k < 3; k++) p[i * 3 + k] = m.pos[v * 3 + k]; for (let k = 0; k < 4; k++) { q[i * 4 + k] = m.nrm[v * 4 + k]; a[i * 4 + k] = m.mat[v * 4 + k]; b[i * 4 + k] = m.mix[v * 4 + k]; } u[i * 2] = m.uv[v * 2]; u[i * 2 + 1] = m.uv[v * 2 + 1]; x0 = Math.min(x0, p[i * 3]); x1 = Math.max(x1, p[i * 3]); y0 = Math.min(y0, p[i * 3 + 1]); y1 = Math.max(y1, p[i * 3 + 1]); z0 = Math.min(z0, p[i * 3 + 2]); z1 = Math.max(z1, p[i * 3 + 2]); map[v] = -1; });
    out.push(bySet({ pos: p, nrm: q, uv: u, mat: a, mix: b, idx: new Uint32Array(idx), tris: idx.length / 3, sphere: [(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, Math.hypot(x1 - x0, y1 - y0, z1 - z0) / 2] })); list = []; idx = [];
  };
  for (let t = 0; t < m.idx.length; t += 3) {
    if (list.length + 3 > maxV || idx.length + 3 > maxI) flush();
    for (let k = 0; k < 3; k++) { const v = m.idx[t + k]; if (map[v] < 0) { map[v] = list.length; list.push(v); } idx.push(map[v]); }
  }
  flush(); return out;
}

let mesher: Mesher | null = null, ground: GroundData, soil: Soil, side = 0; const say = (m: TileReply, t: Transferable[]): void => (self as unknown as { postMessage(m: TileReply, t: Transferable[]): void }).postMessage(m, t);
if (typeof self !== 'undefined' && 'postMessage' in self && typeof document === 'undefined') self.onmessage = (e: MessageEvent<InitMessage | PieceMessage | TileRequest>): void => {
  const d = e.data;
  if ('init' in d) { side = d.heights.cols; soil = { data: new Uint8Array(720 * 720 * 4 + side * d.heights.rows), cols: 720, rows: 720, res: 2 }; ground = new GroundData(d.table); mesher = new Mesher(ground, d.heights, soil, d.cuts ? new CutCells(d.cuts) : null); const n = noiseTexture(); say({ id: -1, parts: [], ms: 0, noise: n }, [n.buffer as ArrayBuffer]); return; }
  if ('piece' in d) { ground.add(d.piece, d.data, soil, side); return; }
  const t = performance.now(), m = mesher!.build(d.lod, d.ix, d.iy), parts = m ? chop(m, d.maxVerts, d.maxIndex) : []; say({ id: d.id, parts, ms: performance.now() - t }, parts.flatMap((p) => [p.pos.buffer, p.nrm.buffer, p.uv.buffer, p.mat.buffer, p.mix.buffer, p.idx.buffer]));
};
