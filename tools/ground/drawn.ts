// The finished tiles of the ground in node, as the browser draws them from near by: for tools that compare or use what one sees (tools/ground/raised.mjs, dev/ride-floors.ts).
import { CutCells, type CutInfo } from '../../src/world/terrain/cut.ts';
import { CORE, Piece, PIECE, pieceFile, pieceOf, SIZE, TILES } from '../../src/world/terrain/data.ts';
import { Relief } from '../../src/world/terrain/relief.ts';
import type { TerrainData } from '../../src/world/terrainData.ts';

/** Metres along a tile, tiles in a row; the north-west corner of the first one. */
export const TILE = SIZE[0], ACROSS = TILES[0], WEST = CORE.x0, NORTH = -(CORE.y0 + CORE.side);
/** Kinds of ground, in the order of src/world/terrain/material.ts. */
export const KINDS = ['lawn', 'concrete', 'brick (running)', 'brick (herringbone)', 'street', 'parking lot', 'bed', 'gravel', 'stone', 'track', 'court', 'clay', 'sand', 'pond', 'kerb', 'pavers', 'far'] as const, BED = 6, POND = 13;
export interface Tile { /** Three numbers per vertex, metres of the scene. */ pos: Float32Array; idx: Uint32Array; /** Kind of the ground at a vertex. */ kind(v: number): number }
export interface Reader { bytes(path: string): Promise<ArrayBuffer> }

/** tile(column from the west, row from the north), or null where nothing is drawn. Neighbours one after the other are quick: the last file stays open. */
export async function drawnGround(files: Reader, terrain: TerrainData): Promise<(tx: number, tz: number) => Promise<Tile | null>> {
  const core = terrain.core, i = core.info, cut = (i as { cut?: CutInfo }).cut, cuts = cut ? new CutCells({ data: await files.bytes(cut.file), offset: i.offset, scale: i.scale }) : null, relief = new Relief({ data: core.data, offset: i.offset, scale: i.scale, cols: i.cols, rows: i.rows, x0: i.x0, y1: i.y1 }, cuts), M = PIECE / TILE; let piece: Piece | null = null, no = -1;
  return async (tx, tz) => {
    const iy = ACROSS - 1 - tz, n = pieceOf(0, tx, iy); if (n !== no) { piece = new Piece(await files.bytes(pieceFile(n))); no = n; } const d = piece!.tile((iy % M) * M + (tx % M), tx * TILE, CORE.side - iy * TILE, relief, (b) => new ArrayBuffer(b)); if (!d) return null;
    const mat = new Uint8Array(d.data, d.verts * 24, d.verts * 4); return { pos: new Float32Array(d.data, 0, d.verts * 3), idx: new Uint32Array(d.data, d.verts * 32, d.groups[0] + d.groups[1] + d.groups[2]), kind: (v) => mat[v * 4] & 31 };
  };
}
/** All tiles, those of one file after the other. */
export function inOrder(): [number, number][] { const T: [number, number][] = []; for (let z = 0; z < ACROSS; z++) for (let x = 0; x < ACROSS; x++) T.push([x, z]); return T.sort((a, b) => pieceOf(0, a[0], ACROSS - 1 - a[1]) - pieceOf(0, b[0], ACROSS - 1 - b[1])); }
