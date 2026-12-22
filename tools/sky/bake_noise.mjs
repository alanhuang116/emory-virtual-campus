#!/usr/bin/env node
// Computes the cloud noise on the GPU (dev/sky-noise.html) and writes public/assets/sky/noise.bin.gz.   node tools/sky/bake_noise.mjs
import { spawnSync } from 'node:child_process';
import { mkdirSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gzipSync } from 'node:zlib';
const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const r = spawnSync(process.execPath, ['tools/shot.mjs', '--page', 'dev/sky-noise.html', '--size', '1600x800', '--eval', 'window.__bake()'], { cwd: root, encoding: 'utf8', maxBuffer: 1 << 28 });
const line = r.stdout.split('\n').find((l) => l.startsWith('{"eval":')); if (!line) { console.error(r.stdout.slice(0, 2000), r.stderr.slice(0, 2000)); process.exit(1); }
const raw = Buffer.from(JSON.parse(line).eval, 'base64'), gz = gzipSync(raw, { level: 9 }); mkdirSync(resolve(root, 'public/assets/sky'), { recursive: true }); writeFileSync(resolve(root, 'public/assets/sky/noise.bin.gz'), gz);
console.log(`public/assets/sky/noise.bin.gz: ${(gz.length / 1024).toFixed(0)} KB (${(raw.length / 1024).toFixed(0)} KB unpacked)`);
