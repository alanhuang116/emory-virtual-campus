#!/usr/bin/env node
// Do the shoes stand on what one sees? Compares, wherever a visitor gets to, the height of the drawn floor with the height at which the feet are set down (dev/ride-floors.ts), without a browser.
//
//   node tools/ground/floors.mjs                                      the whole campus: nine boxes, three side by side (--jobs n), about a minute (--one: in one go, two minutes)
//   node tools/ground/floors.mjs math-science                         one building (part of its name is enough) and 15 m round it
//   node tools/ground/floors.mjs -165,-10,-120,20                     a box: x0,z0,x1,z1
//   node tools/ground/floors.mjs --at -193.4,43.2                    everything that carries and everything that is drawn at one point, from above (--round 2: and round it)
//     --out file.json   everything it found, for other tools (--every file.json: every single look that is wrong)          --rows n   how many places to print (60)          --strict   exit code 1 if a place is left that anybody would notice
//
// "sinks": the shoes are in the drawn floor by more than 2.5 cm; "floats": they stand more than 4 cm over it; "nothing": no floor is drawn within half a metre under them; "inside": a floor is drawn between the knees
// and the chest, and nothing keeps the visitor out of it.
// Reads public/assets as it is now, so run it after packing. Positions are those of the scene: x east, y up, z south, metres.
import { build } from 'esbuild';
import { spawn } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { constants, setPriority, tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

process.chdir(resolve(dirname(fileURLToPath(import.meta.url)), '../..')); try { setPriority(constants.priority.PRIORITY_BELOW_NORMAL); } catch { /* not everywhere */ }
globalThis.addEventListener ??= () => {}; globalThis.matchMedia ??= () => ({ matches: false, addEventListener() {} }); globalThis.document ??= { addEventListener() {}, createElement: () => ({ addEventListener() {} }), pointerLockElement: null }; globalThis.navigator ??= {};
const args = process.argv.slice(2), flag = (n, has = true) => { const i = args.indexOf(n); return i < 0 ? null : has ? args.splice(i, 2)[1] : (args.splice(i, 1), true); }, out = flag('--out'), rows = +(flag('--rows') ?? 60), strict = flag('--strict', false), spot = flag('--at'), every = flag('--every'), round = +(flag('--round') ?? 0), one = flag('--one', false), jobs = +(flag('--jobs') ?? 3), dir = mkdtempSync(join(tmpdir(), 'campus-floors-')), t0 = Date.now(), say = (s) => console.log(`  ${((Date.now() - t0) / 1000).toFixed(0)} s: ${s}`);
/** Would somebody who walks there notice it? A shoe is 0.28 m long and 0.1 m wide. What stops a visitor at a car or a bench is a plain box: whoever climbs on it does not stand as exactly. */
const noticed = (s) => s.area >= 0.12 && s.walked !== 'top of a solid' && (s.kind === 'nothing' || s.mid > (s.kind === 'sinks' ? (/lawn|bed/.test(s.drawn) ? 0.055 : 0.03) : /lawn|bed/.test(s.drawn) ? 0.06 : 0.045));
/** The whole campus as nine boxes, `jobs` of them at a time, each in a process of its own; what they found put together. */
async function boxes() {
  const list = [], cut = [0, 1, 2, 3].map((k) => k / 3), all = []; for (let j = 0; j < 3; j++) for (let i = 0; i < 3; i++) list.push([-599.5 + 1399 * cut[i], -939.5 + 1399 * cut[j], -599.5 + 1399 * cut[i + 1], -939.5 + 1399 * cut[j + 1]].map((v) => v.toFixed(2)).join());
  const work = async () => { for (let b; (b = list.shift());) { const to = join(dir, `box${all.push(null)}.json`), at = all.length - 1; await new Promise((ok, no) => { const p = spawn(process.execPath, [fileURLToPath(import.meta.url), b, '--whole', to], { stdio: ['ignore', 'ignore', 'inherit'] }); p.on('error', no); p.on('exit', (c) => (c ? no(new Error(`the box ${b} came to nothing`)) : ok())); }); all[at] = JSON.parse(readFileSync(to, 'utf8')); say(`${b}: ${all[at].spots.length} places that differ`); } };
  await Promise.all(Array.from({ length: Math.max(1, jobs) }, work)); const sum = (f) => all.reduce((s, r) => s + f(r), 0);
  return { spots: all.flatMap((r) => r.spots).sort((a, b) => b.area * Math.min(b.mid, 0.3) - a.area * Math.min(a.mid, 0.3)), bad: all.flatMap((r) => r.bad), looks: sum((r) => r.looks), metres: sum((r) => r.metres), stands: { feetTooLow: sum((r) => r.stands.feetTooLow), places: sum((r) => r.stands.places), where: all.flatMap((r) => r.stands.where).sort((a, b) => +b.split(': ').pop() - +a.split(': ').pop()).slice(0, 20), some: all.flatMap((r) => r.stands.some) } };
}
const whole = flag('--whole');
try {
  const file = join(dir, 'floors.mjs'); await build({ stdin: { contents: "export * from './dev/ride-floors.ts'; export { campusWorld } from './dev/ride-campus.ts';", resolveDir: process.cwd(), loader: 'ts' }, bundle: true, format: 'esm', platform: 'node', outfile: file, logLevel: 'error' });
  const m = await import(pathToFileURL(file).href); if (spot) { console.log((await m.look(await m.campusWorld(), ...spot.split(',').map(Number), round)).join('\n')); throw null; }
  const r = args[0] || one ? await m.floors(await m.campusWorld(), args[0] ?? '', { say }) : await boxes(), big = r.spots.filter(noticed), sum = (k, l = r.spots) => { const q = l.filter((s) => s.kind === k); return `${q.length} (${q.reduce((s, x) => s + x.area, 0).toFixed(1)} m²)`; };
  if (whole) writeFileSync(whole, JSON.stringify(r));
  if (every) writeFileSync(every, JSON.stringify(r.bad.map((b) => [+b.x.toFixed(4), +b.z.toFixed(4), +b.y.toFixed(3), +Math.min(b.d, 99).toFixed(3), b.kind, b.drawn, b.walked])));
  if (out) writeFileSync(out, JSON.stringify(r.spots.map((s) => ({ ...s, x: +s.x.toFixed(3), y: +s.y.toFixed(3), z: +s.z.toFixed(3), mid: +s.mid.toFixed(3), most: +s.most.toFixed(3) })), null, 0).replace(/\},\{/g, '},\n{'));
  console.log(`${r.metres.toFixed(0)} m² where he gets to, looked at ${r.looks} times\nsinks: ${sum('sinks')}, floats: ${sum('floats')}, nothing under the feet: ${sum('nothing')}, inside a floor: ${sum('inside')}\nof these somebody would notice: sinks ${sum('sinks', big)}, floats ${sum('floats', big)}, nothing ${sum('nothing', big)}, inside ${sum('inside', big)}`);
  for (const s of big.slice(0, rows)) console.log(`  ${s.kind.padEnd(7)} ${(s.mid * 100).toFixed(1).padStart(5)} cm (most ${(s.most * 100).toFixed(1)})  ${s.area.toFixed(2).padStart(7)} m²  ${s.size.map((v) => v.toFixed(1)).join(' x ').padEnd(12)} round (${s.x.toFixed(2)}, ${s.y.toFixed(2)}, ${s.z.toFixed(2)})  ${s.at}: drawn by ${s.drawn}, walked on ${s.walked}`);
  if (big.length > rows) console.log(`  … ${big.length - rows} more`); console.log(`bodies on something the feet know nothing of: ${r.stands.feetTooLow} of ${r.stands.places} places; ${r.stands.where.join(', ')}`); if (process.env.SOME) console.log(r.stands.some.join('\n')); if (strict && big.length) process.exitCode = 1;
} catch (e) { if (e) { console.error(e); process.exitCode = 1; } } finally { rmSync(dir, { recursive: true, force: true }); }
process.stdout.write('', () => process.exit());
