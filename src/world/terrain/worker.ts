import { CutCells, type CutSource } from './cut.ts';
import { Piece, type TileData } from './data.ts';
import { crackTexture, noiseTexture, paveTexture, type GroundMaps } from './noise.ts';
import { Relief, type Heights } from './relief.ts';

export interface InitMessage { init: true; heights: Heights; cuts: CutSource | null }
export interface PieceMessage { piece: number; data: ArrayBuffer }
export interface ForgetMessage { forget: number }
/** Tile number `at` of a piece; u0, v1: its south-west corner, metres east and south of the core's north-west corner. */
export interface TileRequest { id: number; from: number; at: number; u0: number; v1: number }
/** Memory of a tile that is on the card by now, for the next one. */
export interface BackMessage { back: ArrayBuffer }
export interface TileReply { id: number; tile: TileData | null; ms: number; maps?: GroundMaps }

let relief: Relief; const pieces = new Map<number, Piece>(), spare: ArrayBuffer[] = [], say = (m: TileReply, t: Transferable[]): void => (self as unknown as { postMessage(m: TileReply, t: Transferable[]): void }).postMessage(m, t);
/** A buffer that comes back from the page, or a new one with some room to spare. */
const room = (n: number): ArrayBuffer => { const k = spare.findIndex((b) => b.byteLength >= n); return k >= 0 ? spare.splice(k, 1)[0] : new ArrayBuffer(Math.max(131072, Math.ceil((n * 1.2) / 65536) * 65536)); };
if (typeof self !== 'undefined' && 'postMessage' in self && typeof document === 'undefined') self.onmessage = (e: MessageEvent<InitMessage | PieceMessage | ForgetMessage | BackMessage | TileRequest>): void => {
  const d = e.data;
  if ('init' in d) { relief = new Relief(d.heights, d.cuts ? new CutCells(d.cuts) : null); const maps = { noise: noiseTexture(), crack: crackTexture(), pave: paveTexture() }; say({ id: -1, tile: null, ms: 0, maps }, Object.values(maps).map((m) => m.buffer as ArrayBuffer)); return; }
  if ('piece' in d) { pieces.set(d.piece, new Piece(d.data)); return; }
  if ('forget' in d) { pieces.delete(d.forget); return; }
  if ('back' in d) { if (spare.length < 4) spare.push(d.back); return; }
  const t = performance.now(), tile = pieces.get(d.from)?.tile(d.at, d.u0, d.v1, relief, room) ?? null; say({ id: d.id, tile, ms: performance.now() - t }, tile ? [tile.data] : []);
};
