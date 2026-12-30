#!/usr/bin/env node
// Brings everything that depends on the buildings up to date, in the right order. Run it after a building model, the ground or the trees have changed.
//   node tools/refresh.mjs                all steps
//   node tools/refresh.mjs pack shrubs    only these steps
// After a new ground (tools/ground/publish.py) run tools/ground/under.py first: it lays soil below the joints between ground and structures; then tools/ground/rails.py: the railway lies on that ground.
// Where thickets grow is in data/geo/thickets.json (tools/geo/thickets.py); tools/vegetation/thickets.py and woods.py make their young trees, the step shrubs their shrubs. After pack, tools/shades.mjs shows what the game leaves out wrongly.
// pack:   building models and stand-ins → public/assets/buildings
// props:  benches, lamps, bins, bicycles, cars, rails … placed on the ground beside the buildings; writes lamps.json, so it comes before lamps
// shrubs: planting along walls; reads the real walls and doors, so it comes after pack
// ivy:    ivy on the retaining walls; reads the lines and models of the walls that the ground build makes
// treads: where the steps of the stairs lie (the collision is a smooth ramp), for the visitor's feet; reads the finished models
// seal:   closes the gaps through which one would fall or walk into a hollow house; reads the finished collision
// paths:  takes ways that run into walls out of the walkway graph; reads the finished collision, so it comes last
// windows: where the panes of the houses are and how much light falls out of them in the evening, for lamps; reads the packed buildings
// light:  daylight that reaches the ground between buildings and trees; lamps: light of lamps and windows at night (both read buildings, trees and ground)
import { spawn } from 'node:child_process'; import { existsSync } from 'node:fs'; import { resolve } from 'node:path';
const venv = resolve('.cache/tools/venv/Scripts/python.exe'), python = process.env.PYTHON ?? (existsSync(venv) ? venv : 'python');
const STEPS = { pack: [process.execPath, ['tools/buildings/pack/pack.mjs']], props: [python, ['-X', 'utf8', 'tools/props/run.py']], shrubs: [python, ['-X', 'utf8', 'tools/vegetation/shrubs.py']], ivy: [python, ['-X', 'utf8', 'tools/vegetation/climbers.py']], light: [python, ['-X', 'utf8', 'tools/geo/build_light.py']], windows: [process.execPath, ['tools/geo/windows.mjs']], lamps: [python, ['-X', 'utf8', 'tools/geo/bake_lamps.py']], seal: [process.execPath, ['tools/play/check.mjs', 'pits', '--seal']], paths: [process.execPath, ['tools/geo/cut_paths.mjs']], treads: [process.execPath, ['tools/characters/treads.mjs']] };
const ORDER = [['pack'], ['props', 'shrubs', 'ivy', 'treads', 'windows'], ['light', 'lamps'], ['seal'], ['paths']], want = process.argv.slice(2), wrong = want.filter((w) => !STEPS[w]);
if (wrong.length) { console.error(`unknown step: ${wrong.join(', ')} (there are ${Object.keys(STEPS).join(', ')})`); process.exit(2); }
const run = (name) => new Promise((done) => { const t = Date.now(), [cmd, args] = STEPS[name], p = spawn(cmd, args, { stdio: ['ignore', 'pipe', 'pipe'] }); let out = ''; p.stdout.on('data', (d) => (out += d)); p.stderr.on('data', (d) => (out += d)); p.on('error', (e) => done([name, 1, String(e), 0])); p.on('close', (code) => done([name, code, out, Date.now() - t])); });
for (const group of ORDER) for (const [name, code, out, ms] of await Promise.all(group.filter((n) => !want.length || want.includes(n)).map(run))) {
  console.log(`${code ? 'FAILED ' : ''}${name}  ${(ms / 1000).toFixed(0)} s\n${out.trimEnd().split(/\r?\n/).slice(code ? -20 : -6).map((l) => `  ${l}`).join('\n')}`); if (code) process.exitCode = 1;
}
