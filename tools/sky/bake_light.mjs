#!/usr/bin/env node
// Measures the light of the sky for every weather, height of the sun, haze and height of the moon (dev/sky-light.html, with the shaders of the game) and writes public/assets/sky/light.bin.gz.
// Run it again whenever clouds, haze or colours of the sky are changed (src/sky: atmosphere, clouds, dome, sky, weather). About three minutes.
//   node tools/sky/bake_light.mjs
//   node tools/sky/bake_light.mjs --compare 60     only compares the table with fresh measurements
import { spawn } from 'node:child_process';
import { writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gzipSync } from 'node:zlib';
const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..'), i = process.argv.indexOf('--compare'), n = i > 0 ? Number(process.argv[i + 1] ?? 40) : 0;
const run = (expr) => new Promise((ok, no) => { const p = spawn(process.execPath, ['tools/shot.mjs', '--page', 'dev/sky-light.html', '--query', 'quality=high', '--size', '320x180', '--timeout', '170', '--eval', expr], { cwd: root }); let o = ''; p.stdout.on('data', (d) => (o += d)); p.stderr.on('data', (d) => (o += d)); p.on('close', () => { const l = o.split('\n').find((x) => x.startsWith('{"eval":')); if (l) ok(JSON.parse(l).eval); else no(new Error(o.slice(0, 3000))); }); });
if (n) { const r = await run(`window.__compare(${n})`), off = (k) => r.map((x) => [].concat(x[k])[0]).map((v) => Math.abs(Math.log(v))).sort((a, b) => a - b); for (const x of r) console.log(JSON.stringify(x)); for (const k of ['up', 'sunny', 'away', 'under', 'far']) { const o = off(k); console.log(k.padEnd(6), 'middle', (o[o.length >> 1] * 100).toFixed(1) + ' %', '90 of 100 within', (o[Math.floor(o.length * 0.9)] * 100).toFixed(1) + ' %', 'worst', (o[o.length - 1] * 100).toFixed(1) + ' %'); } process.exit(0); }
const total = await run('window.__total'), parts = 6, step = Math.ceil(total / parts), out = new Array(parts); let next = 0;
await Promise.all([0, 1].map(async () => { while (next < parts) { const k = next++; out[k] = Buffer.from(await run(`window.__bake(${k * step}, ${(k + 1) * step})`), 'base64'); console.log('part', k + 1, 'of', parts, out[k].length); } }));
const all = Buffer.concat(out), h = new Uint16Array(all.buffer, all.byteOffset, all.length / 2), rows = total, wide = h.length / rows, m = h.length, raw = Buffer.alloc(2 * m); // packed as src/sky/skylight.ts expects it: number by number, as differences without their last three bits, low bytes before high ones
for (let p = 0, o = 0, was = 0; p < wide; p++) for (let e = 0; e < rows; e++, o++) { const v = Math.min(0xffff >> 3, (h[e * wide + p] + 4) >> 3), d = (v - was) & 0xffff; was = v; raw[o] = d & 255; raw[m + o] = d >> 8; }
const gz = gzipSync(raw, { level: 9 }); writeFileSync(resolve(root, 'public/assets/sky/light.bin.gz'), gz); console.log(`public/assets/sky/light.bin.gz: ${(gz.length / 1024).toFixed(0)} KB (${(raw.length / 1024).toFixed(0)} KB unpacked, ${total} entries)`);
