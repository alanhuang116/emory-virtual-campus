#!/usr/bin/env node
// Measures the real campus with the visitor's own body, without a browser (dev/ride-real.ts).
//
//   node tools/play/check.mjs tops [building or x0,z0,x1,z1]     stairs without a floor behind their upper edge
//   node tools/play/check.mjs doors [building or x0,z0,x1,z1]    doors one can walk or jump through, into the hollow house
//   node tools/play/check.mjs pits [building or x0,z0,x1,z1]     yards, decks and hollow houses he gets into and not out of again (everything: two minutes)
//   node tools/play/check.mjs pits --seal [building]              closes the holes in houses with invisible plates and writes public/assets/world/plugs.json (dev/ride-seal.ts; --threads n, --to file)
//   node tools/play/check.mjs ways [building or x0,z0,x1,z1]     footpaths where he is stopped or falls (everything: a minute)
//   node tools/play/check.mjs roam [building or box] [run]       what somebody falls off who runs about without a plan (walk, run or sprint)
//   node tools/play/check.mjs floats [building or box]            decks, bridges and terraces whose drawn floor is not where one stands
//
// Reads public/assets as it is now, so run it after packing. Positions are those of the scene: x east, y up, z south, metres.
import { build } from 'esbuild';
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { cpus, tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { isMainThread, parentPort, Worker, workerData } from 'node:worker_threads';

if (isMainThread) process.chdir(resolve(dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '../..').replace(/%20/g, ' '));
globalThis.addEventListener ??= () => {}; globalThis.matchMedia ??= () => ({ matches: false, addEventListener() {} }); globalThis.document ??= { addEventListener() {}, createElement: () => ({ addEventListener() {} }), pointerLockElement: null }; globalThis.navigator ??= {};

/** One of several threads: it has the whole campus and takes one house after the other. */
async function work() { const m = await import(workerData.lib), T = await m.tools(await m.campusWorld(false)); parentPort.on('message', ({ i, house, plates }) => parentPort.postMessage({ i, r: plates ? m.tryOut(T, plates, house) : m.sealHouse(T, house) })); parentPort.postMessage({}); }
async function seal(m, lib, where, threads) {
  const list = await m.houses(m.files, where), n = Math.max(1, Math.min(threads, list.length)), crew = Array.from({ length: n }, () => new Worker(new URL(import.meta.url), { workerData: { lib } }));
  const each = (jobs) => new Promise((done, fail) => { const out = []; let next = 0, left = jobs.length; for (const w of crew) { const give = () => { if (next < jobs.length) w.postMessage({ i: next, ...jobs[next++] }); }; w.removeAllListeners(); w.on('error', fail).on('message', ({ i, r }) => { if (i !== undefined) { out[i] = r; if (!--left) return done(out); } give(); }); if (w.ready) give(); w.ready = true; } }); // the first word of a thread says that it has loaded the campus
  const l = await each(list.map((house) => ({ house }))), plates = m.merge(l), open = await each(l.map((house) => ({ house, plates }))); for (const w of crew) w.terminate(); return { plates, report: m.report(l, open, plates) };
}

async function main() {
  const args = process.argv.slice(2), flag = (name) => { const i = args.indexOf(name); return i < 0 ? null : args.splice(i, name === '--seal' ? 1 : 2).at(-1); }, sealing = flag('--seal'), to = flag('--to'), threads = +(flag('--threads') ?? Math.max(1, Math.min(8, cpus().length - 2))), [what = 'tops', ...rest] = args, dir = mkdtempSync(join(tmpdir(), 'campus-check-'));
  try {
    const out = join(dir, 'check.mjs'), lib = pathToFileURL(out).href; await build({ stdin: { contents: "export * from './dev/ride-real.ts'; export * from './dev/ride-ways.ts'; export * from './dev/ride-seal.ts'; export { campusWorld, files } from './dev/ride-campus.ts';", resolveDir: process.cwd(), loader: 'ts' }, bundle: true, format: 'esm', platform: 'node', outfile: out, logLevel: 'error' });
    const m = await import(lib); if (typeof m[what] !== 'function') throw new Error(`no check called ${what}`); const t = Date.now(); let r;
    if (sealing) { const s = await seal(m, lib, rest[0], threads); r = s.report; if (to || !rest.length) writeFileSync(to ?? 'public/assets/world/plugs.json', `{"plates":[\n${s.plates.map((p) => JSON.stringify(p)).join(',\n')}\n]}\n`); } else r = await m[what](await m.campusWorld(), ...rest);
    for (const [k, v] of Object.entries(r)) console.log(Array.isArray(v) ? `${k}:\n  ${v.map((q) => (typeof q === 'string' ? q : JSON.stringify(q))).join('\n  ')}` : `${k}: ${typeof v === 'object' ? JSON.stringify(v) : v}`); console.log(`(${((Date.now() - t) / 1000).toFixed(0)} s)`);
  } catch (e) { console.error(e); process.exitCode = 1; } finally { rmSync(dir, { recursive: true, force: true }); }
  process.stdout.write('', () => process.exit()); // src/core/pace.ts keeps a channel open, which would hold node back
}
await (isMainThread ? main() : work());
