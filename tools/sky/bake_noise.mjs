#!/usr/bin/env node
// Computes the cloud noise on the GPU (dev/sky-noise.html) and writes public/assets/sky/noise.bin.gz, and from it noise-small.bin.gz with half the resolution for the start and for small devices.
//   node tools/sky/bake_noise.mjs           both
//   node tools/sky/bake_noise.mjs --small   only the small one, from the big one that is there
import { spawnSync } from 'node:child_process';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gunzipSync, gzipSync } from 'node:zlib';
const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..'), dir = resolve(root, 'public/assets/sky'); mkdirSync(dir, { recursive: true });
const write = (name, raw) => { const gz = gzipSync(raw, { level: 9 }); writeFileSync(resolve(dir, name), gz); console.log(`public/assets/sky/${name}: ${(gz.length / 1024).toFixed(0)} KB (${(raw.length / 1024).toFixed(0)} KB unpacked)`); };
if (!process.argv.includes('--small')) {
  const r = spawnSync(process.execPath, ['tools/shot.mjs', '--page', 'dev/sky-noise.html', '--size', '1600x800', '--eval', 'window.__bake()'], { cwd: root, encoding: 'utf8', maxBuffer: 1 << 28 });
  const line = r.stdout.split('\n').find((l) => l.startsWith('{"eval":')); if (!line) { console.error(r.stdout.slice(0, 2000), r.stderr.slice(0, 2000)); process.exit(1); }
  write('noise.bin.gz', Buffer.from(JSON.parse(line).eval, 'base64'));
}

// Sizes and steps as in src/sky/noise.ts: [volume of shapes, volume of details, weather map, cirrus], size and step of each.
const FINE = [[96, 3], [56, 3], [256, 1], [512, 1]], SMALL = [[48, 6], [28, 6], [128, 3], [256, 5]], CHANNELS = [1, 1, 4, 3];
const src = gunzipSync(readFileSync(resolve(dir, 'noise.bin.gz'))), parts = []; let at = 0;
/** Running sums along x, y and z, the inverse of `pack`. */
const unpack = (s, depth) => { const d = new Uint8Array(s * s * depth), v = (x, y, z) => (x < 0 || y < 0 || z < 0 ? 0 : d[(z * s + y) * s + x]); for (let z = 0; z < depth; z++) for (let y = 0; y < s; y++) { let run = 0; for (let x = 0; x < s; x++) { run += src[at++]; d[(z * s + y) * s + x] = run + v(x, y - 1, z) + v(x, y, z - 1) - v(x, y - 1, z - 1); } } return d; };
const pack = (d, s, depth) => { const o = Buffer.alloc(d.length), v = (x, y, z) => (x < 0 || y < 0 || z < 0 ? 0 : d[(z * s + y) * s + x]), e = (x, y, z) => v(x, y, z) - v(x, y - 1, z) - v(x, y, z - 1) + v(x, y - 1, z - 1); let i = 0; for (let z = 0; z < depth; z++) for (let y = 0; y < s; y++) for (let x = 0; x < s; x++) o[i++] = e(x, y, z) - e(x - 1, y, z); return o; };
/** Half the size: every new point is the mean of the old ones around it, across the edges as well, because the noise repeats. Means are flatter than what they come from; stretched to the old contrast, they give clouds of the same size. */
const half = (d, s, deep, from, to) => {
  const h = s / 2, n = deep ? h : 1, f = new Float64Array(h * h * n), w = deep ? [0, 1, 1, 0] : [1, 3, 3, 1], m = w.reduce((a, b) => a + b) ** (deep ? 3 : 2);
  for (let z = 0; z < n; z++) for (let y = 0; y < h; y++) for (let x = 0; x < h; x++) { let t = 0; for (let c = 0; c < (deep ? 4 : 1); c++) for (let b = 0; b < 4; b++) for (let a = 0; a < 4; a++) { const k = w[a] * w[b] * (deep ? w[c] : 1); if (k) t += k * d[((deep ? (2 * z - 1 + c + s) % s : 0) * s + ((2 * y - 1 + b + s) % s)) * s + ((2 * x - 1 + a + s) % s)]; } f[(z * h + y) * h + x] = (t * from) / m; }
  const mean = (l, k) => l.reduce((a, b) => a + b * k, 0) / l.length, spread = (l, k, c) => Math.sqrt(l.reduce((a, b) => a + (b * k - c) ** 2, 0) / l.length), a = mean(d, from), b = mean(f, 1), k = spread(d, from, a) / spread(f, 1, b);
  return Uint8Array.from(f, (v) => Math.max(0, Math.min(Math.floor(255 / to), Math.round((a + (v - b) * k) / to))));
};
FINE.forEach(([s, from], i) => { const deep = i < 2; for (let c = 0; c < CHANNELS[i]; c++) { const d = unpack(s, deep ? s : 1); parts.push(pack(half(d, s, deep, from, SMALL[i][1]), SMALL[i][0], deep ? SMALL[i][0] : 1)); } });
if (at !== src.length) { console.error('noise.bin.gz has another size than expected'); process.exit(1); }
write('noise-small.bin.gz', Buffer.concat(parts));
