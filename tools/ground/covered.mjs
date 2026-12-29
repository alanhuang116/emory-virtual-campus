#!/usr/bin/env node
// Does earth or paving stand before a window or a door? (dev/ride-covered.ts), without a browser.
//
//   node tools/ground/covered.mjs              every house, worst first
//   node tools/ground/covered.mjs nursing      one house (part of its name is enough)
//
// Reads public/assets as it is now, so run it after packing. Positions are those of the scene: x east, y up, z south, metres.
import { build } from 'esbuild';
import { mkdtempSync, rmSync } from 'node:fs';
import { constants, setPriority, tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

process.chdir(resolve(dirname(fileURLToPath(import.meta.url)), '../..')); try { setPriority(constants.priority.PRIORITY_BELOW_NORMAL); } catch { /* not everywhere */ }
globalThis.addEventListener ??= () => {}; globalThis.matchMedia ??= () => ({ matches: false, addEventListener() {} }); globalThis.document ??= { addEventListener() {}, createElement: () => ({ addEventListener() {} }), pointerLockElement: null }; globalThis.navigator ??= {};
const dir = mkdtempSync(join(tmpdir(), 'campus-covered-')), want = process.argv[2] ?? '';
try {
  const file = join(dir, 'covered.mjs'); await build({ stdin: { contents: "export * from './dev/ride-covered.ts'; export { campusWorld } from './dev/ride-campus.ts';", resolveDir: process.cwd(), loader: 'ts' }, bundle: true, format: 'esm', platform: 'node', outfile: file, logLevel: 'error' });
  const m = await import(pathToFileURL(file).href), l = (await m.covered(await m.campusWorld(), (n) => n.includes(want))).filter((o) => o.cliff > 0.1 || o.buried > 0.5), sum = (k) => l.reduce((s, o) => s + o[k], 0).toFixed(1);
  console.log(`${l.length} houses: ${sum('cliff')} m² of glass behind a bank that one looks at from below, ${sum('buried')} m² under ground`);
  for (const o of l.slice(0, 60)) console.log(`  ${o.name.padEnd(36)} bank ${o.cliff.toFixed(2).padStart(6)} m², up to ${o.most.toFixed(2)} m over the pane at (${o.x.toFixed(1)}, ${o.y.toFixed(1)}, ${o.z.toFixed(1)}); buried ${o.buried.toFixed(2)} m²`);
} catch (e) { console.error(e); process.exitCode = 1; } finally { rmSync(dir, { recursive: true, force: true }); }
process.stdout.write('', () => process.exit());
