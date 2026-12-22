#!/usr/bin/env node
// Yale Bright Star Catalogue, 5th rev. ed. (Hoffleit & Warren 1991, public domain) → public/assets/sky/stars.bin
//   curl -A campus-research-script/1.0 -o .cache/sky/bsc5/BSC5 http://tdc-www.harvard.edu/catalogs/BSC5 && node tools/sky/build_stars.mjs
// 8 bytes per star, brightest first: int16 x, y, z (J2000 equatorial unit vector × 32767), uint8 (magnitude + 2) × 32, uint8 colour temperature / 160 K.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..'), b = readFileSync(resolve(root, '.cache/sky/bsc5/BSC5')), LIMIT = 5.6;
const n = Math.abs(b.readInt32LE(8)), size = b.readInt32LE(24), T = { O: [40000, 30000], B: [28000, 10500], A: [9800, 7600], F: [7400, 6100], G: [5950, 5300], K: [5250, 4000], M: [3850, 2900], C: [3000, 2600], S: [3300, 2800], W: [40000, 40000], N: [3000, 2700], R: [4500, 3800] }, stars = [];
for (let i = 0; i < n; i++) {
  const o = 28 + i * size, ra = b.readDoubleLE(o + 4), dec = b.readDoubleLE(o + 12), cls = String.fromCharCode(b[o + 20]), sub = b[o + 21] - 48, mag = b.readInt16LE(o + 22) / 100; if (!(mag <= LIMIT) || (ra === 0 && dec === 0)) continue;
  const [hot, cool] = T[cls] ?? [6500, 6500], k = sub >= 0 && sub <= 9 ? sub / 10 : 0.5; stars.push([Math.cos(dec) * Math.cos(ra), Math.cos(dec) * Math.sin(ra), Math.sin(dec), mag, hot * (cool / hot) ** k]);
}
stars.sort((x, y) => x[3] - y[3]); const out = Buffer.alloc(stars.length * 8);
stars.forEach(([x, y, z, m, t], i) => { const o = i * 8; out.writeInt16LE(Math.round(x * 32767), o); out.writeInt16LE(Math.round(y * 32767), o + 2); out.writeInt16LE(Math.round(z * 32767), o + 4); out[o + 6] = Math.max(0, Math.min(255, Math.round((m + 2) * 32))); out[o + 7] = Math.min(255, Math.round(t / 160)); });
mkdirSync(resolve(root, 'public/assets/sky'), { recursive: true }); writeFileSync(resolve(root, 'public/assets/sky/stars.bin'), out);
console.log(`${stars.length} stars to magnitude ${LIMIT}, ${(out.length / 1024).toFixed(1)} KB; brightest ${stars[0][3]} at dec ${(Math.asin(stars[0][2]) * 57.2958).toFixed(2)}°`);
