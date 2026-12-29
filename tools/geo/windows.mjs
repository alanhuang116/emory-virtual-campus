#!/usr/bin/env node
// The light of the windows at night, for tools/geo/bake_lamps.py.   node tools/geo/windows.mjs [folder with the packed buildings]
// Every pane of the modelled houses: where it is, which way it looks, and how much light comes out of it on an evening at half past nine: area x share of the rooms that are lit then (src/world/buildings/uses.ts) x what
// the glass lets through. Panes that look the same way are taken together in squares of two metres. Writes .cache/buildings/windows.bin: six floats each: x, y, z, the way it looks (x, z), power.
import { build } from 'esbuild';
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gunzipSync } from 'node:zlib';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..'), dir = resolve(process.argv[2] ?? join(root, 'public/assets/buildings')), HOUR = 21.5, SQUARE = 2;
const lib = await build({ stdin: { contents: `export { decodePage } from './src/world/buildings/decode.ts'; export { STEP, CELL, ORIGIN, SASH } from './src/world/buildings/format.ts'; export { MATERIALS } from './src/world/buildings/table.ts'; export { writeUses, ROOM_TONE, USE_NAMES } from './src/world/buildings/uses.ts';`, resolveDir: root, loader: 'ts' }, bundle: true, write: false, format: 'esm', logLevel: 'error' });
const { decodePage, STEP, CELL, ORIGIN, SASH, MATERIALS, writeUses, ROOM_TONE, USE_NAMES } = await import(`data:text/javascript;base64,${Buffer.from(lib.outputFiles[0].contents).toString('base64')}`);
const index = JSON.parse(readFileSync(join(dir, 'index.json'), 'utf8')), kind = new Map(MATERIALS.map((m) => [m.id, m])), uses = new Float32Array(USE_NAMES.length * 8); writeUses(uses, HOUR);
const CLEAR = { glass: 0.85, glass_curtain: 0.7, glass_dark: 0.15, glass_blue: 0.45, glass_petrol: 0.5, glass_teal: 0.45, glass_frosted: 0.4, stained_glass: 0.05 };
const clear = (id) => (id >= SASH.first ? (id - SASH.first >= 28 ? 0.6 : 0.72) : kind.get(id)?.kind === 'glass' ? CLEAR[kind.get(id).name] ?? 0.6 : 0); /* the bars of a drawn sash keep something back */
const light = USE_NAMES.map((_, u) => { const o = u * 8, t = ROOM_TONE[u]; return uses[o + 3] * (1 - 0.55 * uses[o + 7]) * (0.2126 * uses[o + 4] * t[0] + 0.7152 * uses[o + 5] * t[1] + 0.0722 * uses[o + 6] * t[2]); });
// The finest shipped level of every house, as in tools/buildings/pack/tops.mjs.
const finest = new Map(); for (const c of index.chunks) { const l = index.files[c[0]][1]; if (l < 3) finest.set(c[1], Math.min(finest.get(c[1]) ?? 9, l)); }
const wanted = new Map(); for (const c of index.chunks) if (index.files[c[0]][1] === finest.get(c[1])) { if (!wanted.has(c[0])) wanted.set(c[0], []); wanted.get(c[0]).push(c); }
const sum = new Map(); let panes = 0, area = 0; const T = new Float64Array(9);
for (const [f, list] of wanted) {
  const b = gunzipSync(readFileSync(join(dir, `${index.files[f][0]}.bin.gz`))), g = decodePage(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)), P = g.aPos, I = g.index, E = g.aEm, U = g.aUv; if (!E || !U) continue;
  for (const c of list) for (let i = c[2], end = c[2] + c[3] + (c[4] ?? 0) + (c[5] ?? 0); i < end; i += 3) {
    const v = I[i], k = clear(E[v * 4]); if (!k) continue; for (let n = 0; n < 3; n++) { const o = I[i + n] * 4, w = P[o + 3]; T[n * 3] = P[o] / STEP + (w & 31) * CELL + ORIGIN[0]; T[n * 3 + 1] = P[o + 1] / STEP + (w >> 10) * CELL + ORIGIN[1]; T[n * 3 + 2] = P[o + 2] / STEP + ((w >> 5) & 31) * CELL + ORIGIN[2]; }
    const ax = T[3] - T[0], ay = T[4] - T[1], az = T[5] - T[2], bx = T[6] - T[0], by = T[7] - T[1], bz = T[8] - T[2], nx = ay * bz - az * by, ny = az * bx - ax * bz, nz = ax * by - ay * bx, l = Math.hypot(nx, ny, nz), h = Math.hypot(nx, nz); if (l < 1e-4 || Math.abs(ny) > 0.5 * l) continue;
    const x = (T[0] + T[3] + T[6]) / 3, y = (T[1] + T[4] + T[7]) / 3, z = (T[2] + T[5] + T[8]) / 3, p = (l / 2) * k * (light[E[v * 4 + 1] & 15] ?? 0.2), way = Math.round(Math.atan2(nx, nz) / (Math.PI / 8)), key = `${c[1]}|${way}|${Math.floor(x / SQUARE)}|${Math.floor(z / SQUARE)}|${Math.floor(y / 3)}`; panes++; area += l / 2;
    let s = sum.get(key); if (!s) sum.set(key, (s = [0, 0, 0, 0, 0, 0])); s[0] += x * p; s[1] += y * p; s[2] += z * p; s[3] += (nx / h) * p; s[4] += (nz / h) * p; s[5] += p;
  }
}
const out = [...sum.values()].filter((s) => s[5] > 0.02), F = new Float32Array(out.length * 6); out.forEach((s, i) => { const p = s[5], n = Math.hypot(s[3], s[4]) || 1; F.set([s[0] / p, s[1] / p, s[2] / p, s[3] / n, s[4] / n, p], i * 6); }); writeFileSync(join(root, '.cache/buildings/windows.bin'), Buffer.from(F.buffer));
console.log(panes, 'triangles of glass,', Math.round(area), 'm²;', out.length, 'places that shine, power', Math.round(out.reduce((a, s) => a + s[5], 0)), '; per use', USE_NAMES.map((n, i) => `${n} ${light[i].toFixed(2)}`).join(', '));
