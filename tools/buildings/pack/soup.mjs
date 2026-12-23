// Packs triangles for collisions to a third of their size; src/world/buildings/soup.ts reads the result (and the plain files as well).
//   node tools/buildings/pack/soup.mjs IN.bin.gz OUT.bin.gz      IN: gzipped (number of vertices, number of indices, float32 positions, uint32 indices)
import { readFileSync, writeFileSync } from 'node:fs';
import { gunzipSync, gzipSync } from 'node:zlib';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

/** pos: three numbers per vertex, metres; idx: three per triangle. Places are rounded to 1/step m, equal ones joined, triangles without an area left out. */
export function packSoup(pos, idx, step = 64) {
  const seen = new Map(), P = [], I = []; const at = (v) => { const q = [0, 1, 2].map((c) => Math.round(pos[v * 3 + c] * step)), k = q.join(','); let r = seen.get(k); if (r === undefined) { r = -1 - seen.size; seen.set(k, r); P.push(q); } return r; };
  const order = new Int32Array(idx.length); let m = 0; for (let i = 0; i < idx.length; i += 3) { const t = [at(idx[i]), at(idx[i + 1]), at(idx[i + 2])]; if (t[0] === t[1] || t[1] === t[2] || t[0] === t[2]) continue; for (const v of t) order[m++] = -1 - v; }
  const now = new Int32Array(P.length).fill(-1), use = []; for (let i = 0; i < m; i++) { const v = order[i]; if (now[v] < 0) { now[v] = use.length; use.push(v); } I.push(now[v]); }
  const n = use.length, b = Buffer.alloc(16 + n * 9 + m * 3); [0x70756f73, n, m, step].forEach((v, i) => b.writeUInt32LE(v, i * 4));
  for (let c = 0; c < 3; c++) { let p = 0; for (let i = 0; i < n; i++) { const v = P[use[i]][c], d = v - p, z = (d << 1) ^ (d >> 31); p = v; if (z >>> 24) throw new Error('two neighbours lie too far apart'); for (let k = 0; k < 3; k++) b[16 + (c * 3 + k) * n + i] = (z >>> (8 * k)) & 255; } }
  let next = 0; for (let i = 0; i < m; i++) { const d = next - I[i]; if (d === 0) next++; for (let k = 0; k < 3; k++) b[16 + n * 9 + k * m + i] = (d >>> (8 * k)) & 255; } return gzipSync(b, { level: 9 });
}
if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [from, to] = process.argv.slice(2), b = gunzipSync(readFileSync(from)), a = b.buffer.slice(b.byteOffset, b.byteOffset + b.length), [n, m] = new Uint32Array(a, 0, 2); if (8 + n * 12 + m * 4 !== a.byteLength) throw new Error(`${from} is not a triangle soup`);
  const out = packSoup(new Float32Array(a, 8, n * 3), new Uint32Array(a, 8 + n * 12, m)); writeFileSync(to, out); console.log(`${to}: ${(out.length / 1024).toFixed(0)} KB, was ${(readFileSync(from).length / 1024).toFixed(0)} KB`);
}
