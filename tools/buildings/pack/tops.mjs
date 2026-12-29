#!/usr/bin/env node
// What of the houses stands in the way of somebody who flies.   node tools/buildings/pack/tops.mjs [folder with the packed buildings]
// The solids (soup.mjs) are for somebody on foot: outer walls up to about twelve metres, and no roofs. Here the finest shipped level of every house is laid on a grid of one metre. For each square of it that anything stands or hangs on:
//   how high what stands on the ground reaches (a wall: to its top; a flight of steps: to the step; a house is solid from its floor to its roof), and from where to where something hangs above it with room for a drone in between (a canopy, the gable of a porch, a bridge between two houses).
// pack.mjs calls this at its end, so the file always belongs to the models of the same pack. It is downloaded when somebody flies for the first time (src/play/drone/roofs.ts).
// File, little endian: u32 tiles across, tiles down; f32 x and z of the corner, metres of a square; u32 number of tiles that have something; u16 for each tile its number + 1, 0: nothing there;
// then three layers of i16, half metres of world height (top of what stands, underside and top of what hangs; NOTHING where there is none), each as differences from the square to the left (first in a row: from the one above), zigzag, low bytes first, then the high ones.
import { build } from 'esbuild';
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { gunzipSync, gzipSync } from 'node:zlib';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '../../..'), TILE = 16, NOTHING = -200;
/** Metres: how fine heights are counted; so much room between floor and ceiling lets a drone through; the campus as far as one can fly, with a margin. */
const BIN = 0.25, ROOM = 2.2, EDGE = 64, UNIT = 0.5;

/** Every triangle of a packed folder at its finest level: calls each(positions of its three corners). */
export async function triangles(dir, box, each) {
  const lib = await build({ stdin: { contents: `export { decodePage } from './src/world/buildings/decode.ts'; export { STEP, CELL, ORIGIN } from './src/world/buildings/format.ts';`, resolveDir: root, loader: 'ts' }, bundle: true, write: false, format: 'esm', logLevel: 'error' });
  const { decodePage, STEP, CELL, ORIGIN } = await import(`data:text/javascript;base64,${Buffer.from(lib.outputFiles[0].contents).toString('base64')}`), index = JSON.parse(readFileSync(join(dir, 'index.json'), 'utf8'));
  const finest = new Map(); for (const c of index.chunks) { const l = index.files[c[0]][1]; if (l < 3) finest.set(c[1], Math.min(finest.get(c[1]) ?? 9, l)); }
  const wanted = new Map(); for (const c of index.chunks) { const f = index.files[c[0]], b = index.buildings[c[1]]; if (f[1] !== finest.get(c[1]) || b[3] < box[0] || b[0] > box[2] || b[5] < box[1] || b[2] > box[3]) continue; if (!wanted.has(c[0])) wanted.set(c[0], []); wanted.get(c[0]).push(c); }
  const T = new Float64Array(9), read = (name) => { const b = gunzipSync(readFileSync(join(dir, `${name}.bin.gz`))); return decodePage(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)); }; let n = 0;
  const run = (g, from, count, of) => { const P = g.aPos, I = g.index; for (let i = from; i < from + count; i += 3) { for (let k = 0; k < 3; k++) { const o = I[i + k] * 4, w = P[o + 3]; T[k * 3] = P[o] / STEP + (w & 31) * CELL + ORIGIN[0]; T[k * 3 + 1] = P[o + 1] / STEP + (w >> 10) * CELL + ORIGIN[1]; T[k * 3 + 2] = P[o + 2] / STEP + ((w >> 5) & 31) * CELL + ORIGIN[2]; } each(T, of); n++; } };
  for (const [f, list] of wanted) { const g = read(index.files[f][0]); for (const c of list) run(g, c[2], c[3] + (c[4] ?? 0) + (c[5] ?? 0), c[1]); }
  if (index.panes) { const g = read(index.panes[0]); for (const [b, from, count] of index.panes[5]) { const q = index.buildings[b]; if (q[3] >= box[0] && q[0] <= box[2] && q[5] >= box[1] && q[2] <= box[3]) run(g, from, count, b); } }
  return n;
}

/** The part of a triangle over each square of the grid it touches: at(square, lowest, highest). */
function spread(T, x0, z0, cols, rows, at) {
  const lx = Math.min(T[0], T[3], T[6]) - x0, hx = Math.max(T[0], T[3], T[6]) - x0, lz = Math.min(T[2], T[5], T[8]) - z0, hz = Math.max(T[2], T[5], T[8]) - z0, c0 = Math.max(0, Math.floor(lx)), c1 = Math.min(cols - 1, Math.floor(hx)), r0 = Math.max(0, Math.floor(lz)), r1 = Math.min(rows - 1, Math.floor(hz)); if (c1 < c0 || r1 < r0) return;
  if (c0 === c1 && r0 === r1) { at(r0 * cols + c0, Math.min(T[1], T[4], T[7]), Math.max(T[1], T[4], T[7])); return; }
  const whole = [[T[0] - x0, T[1], T[2] - z0], [T[3] - x0, T[4], T[5] - z0], [T[6] - x0, T[7], T[8] - z0]];
  const cut = (l, k, v, up) => { const o = []; for (let i = 0; i < l.length; i++) { const a = l[i], b = l[(i + 1) % l.length], p = up ? a[k] - v : v - a[k], q = up ? b[k] - v : v - b[k]; if (p >= 0) o.push(a); if (p > 0 !== q > 0 && p !== q) { const t = p / (p - q); o.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]); } } return o; };
  for (let r = r0; r <= r1; r++) { const s = cut(cut(whole, 2, r, true), 2, r + 1, false); if (!s.length) continue; for (let c = c0; c <= c1; c++) { const q = cut(cut(s, 0, c, true), 0, c + 1, false); if (!q.length) continue; let a = 1e9, b = -1e9; for (const p of q) { a = Math.min(a, p[1]); b = Math.max(b, p[1]); } at(r * cols + c, a, b); } }
}

/** Makes the file and returns what is in it. `ground(x, z)`: world height of the ground. */
export async function tops(dir, ground, { core }) {
  const x0 = Math.floor((core[0] - EDGE) / TILE) * TILE, z0 = Math.floor((-core[3] - EDGE) / TILE) * TILE, tx = Math.ceil((core[2] + EDGE - x0) / TILE), tz = Math.ceil((-core[1] + EDGE - z0) / TILE), cols = tx * TILE, rows = tz * TILE;
  // Heights in steps of a quarter of a metre: one bit for each step of a square. The town lies between −64 and +128 metres.
  const LOW = -64, WORDS = Math.ceil(192 / BIN / 32), at = new Int32Array(cols * rows).fill(-1); let bits = new Uint32Array(WORDS * 65536), used = 0;
  const count = await triangles(dir, [x0, z0, x0 + cols, z0 + rows], (T) => spread(T, x0, z0, cols, rows, (q, a, b) => {
    let i = at[q]; if (i < 0) { i = at[q] = used++; if (used * WORDS > bits.length) { const n = new Uint32Array(bits.length * 2); n.set(bits); bits = n; } } const l = Math.max(0, Math.floor((a - LOW) / BIN)), h = Math.min(WORDS * 32 - 1, Math.floor((b - LOW) / BIN)); for (let k = l; k <= h; k++) bits[i * WORDS + (k >> 5)] |= 1 << (k & 31);
  }));
  const stands = new Int16Array(cols * rows).fill(NOTHING), under = stands.slice(), over = stands.slice(), gap = Math.round(ROOM / BIN), up = (k) => Math.ceil((LOW + k * BIN) / UNIT), down = (k) => Math.floor((LOW + k * BIN) / UNIT), low = new Uint8Array(cols * rows).fill(1); let hung = 0, high = -1e9;
  for (let q = 0; q < at.length; q++) {
    const i = at[q]; if (i < 0) continue; const on = (k) => (bits[i * WORDS + (k >> 5)] >>> (k & 31)) & 1, g = Math.floor((ground(x0 + (q % cols) + 0.5, z0 + Math.floor(q / cols) + 0.5) - LOW) / BIN); let top = WORDS * 32 - 1; while (top > 0 && !on(top)) top--; high = Math.max(high, LOW + (top + 1) * BIN - ground(x0 + (q % cols) + 0.5, z0 + Math.floor(q / cols) + 0.5));
    // From the ground up: what stands there ends where the first gap begins that is high enough.
    let foot = g, free = 0, k = g + 1; for (; k <= top; k++) { if (on(k)) { if (free >= gap) break; foot = k; free = 0; } else free++; } low[q] = foot - g <= 8 ? 1 : 0; if (foot > g + 3) stands[q] = up(foot + 1); if (k <= top) { under[q] = down(k); over[q] = up(top + 1); }
  }
  // Under some of what hangs one gets from outside, at the height of a man; the rest is the inside of a house, and that is solid.
  const reach = new Uint8Array(cols * rows), stack = []; for (let q = 0; q < reach.length; q++) if (low[q] && over[q] === NOTHING) { reach[q] = 1; stack.push(q); }
  while (stack.length) { const q = stack.pop(), c = q % cols; for (const n of [c ? q - 1 : -1, c < cols - 1 ? q + 1 : -1, q - cols, q + cols]) if (n >= 0 && n < reach.length && !reach[n] && low[n]) { reach[n] = 1; stack.push(n); } }
  for (let q = 0; q < reach.length; q++) if (over[q] !== NOTHING) { if (reach[q]) hung++; else { stands[q] = over[q]; under[q] = over[q] = NOTHING; } }
  // Only tiles that have something, one after the other.
  const table = new Uint16Array(tx * tz), list = []; for (let t = 0; t < table.length; t++) { const c = (t % tx) * TILE, r = Math.floor(t / tx) * TILE; let any = false; for (let i = 0; i < TILE && !any; i++) for (let j = 0; j < TILE; j++) if (stands[(r + i) * cols + c + j] !== NOTHING || over[(r + i) * cols + c + j] !== NOTHING) { any = true; break; } if (any) { list.push([c, r]); table[t] = list.length; } }
  const n = list.length * TILE * TILE, body = Buffer.alloc(24 + table.byteLength + n * 6), head = new DataView(body.buffer, body.byteOffset, 24); head.setUint32(0, tx, true); head.setUint32(4, tz, true); head.setFloat32(8, x0, true); head.setFloat32(12, z0, true); head.setFloat32(16, 1, true); head.setUint32(20, list.length, true); Buffer.from(table.buffer).copy(body, 24);
  [stands, under, over].forEach((L, l) => { const o = 24 + table.byteLength + l * n * 2; let i = 0; for (const [c, r] of list) for (let a = 0; a < TILE; a++) for (let b = 0; b < TILE; b++, i++) { const q = (r + a) * cols + c + b, d = L[q] - (b ? L[q - 1] : a ? L[q - cols] : NOTHING), z = d >= 0 ? d * 2 : -d * 2 - 1; body[o + i] = z & 255; body[o + n + i] = z >> 8; } });
  const gz = gzipSync(body, { level: 9 }); writeFileSync(join(dir, 'tops.bin.gz'), gz); return { bytes: gz.length, triangles: count, squares: used, tiles: list.length, hung, high, cols, rows };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const t = Date.now(), dir = resolve(process.argv[2] ?? join(root, 'public/assets/buildings')), world = JSON.parse(readFileSync(join(root, 'public/assets/world/world.json'), 'utf8'));
  const lib = await build({ stdin: { contents: `export * from './src/world/terrainData.ts';`, resolveDir: root, loader: 'ts' }, bundle: true, write: false, format: 'esm', logLevel: 'error', define: { 'import.meta.env': '{}' } }), F = await import(`data:text/javascript;base64,${Buffer.from(lib.outputFiles[0].contents).toString('base64')}`);
  const grid = (g) => { const b = gunzipSync(readFileSync(join(root, 'public/assets', g.file))); return new F.HeightGrid(g, F.decodeDelta2(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength), g.cols, g.rows)); }, land = new F.TerrainData(world, grid(world.terrain.core), grid(world.terrain.outer));
  const r = await tops(dir, (x, z) => land.height(x, z), world); console.log(`${join(dir, 'tops.bin.gz')}: ${(r.bytes / 1024).toFixed(0)} KB; ${r.triangles} triangles on ${r.squares} squares in ${r.tiles} tiles of ${r.cols} × ${r.rows}, something hangs over ${r.hung} of them; the highest is ${r.high.toFixed(0)} m; ${((Date.now() - t) / 1000).toFixed(1)} s`);
}
