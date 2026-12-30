#!/usr/bin/env node
// Packs every .cache/buildings/<slug>.npz into public/assets/buildings.   node tools/buildings/pack/pack.mjs
//   --in DIR --out DIR   other folders (test pieces)        --examples   include files whose name starts with "_"
//   --clone N            performance test: put copies of the input on the N largest university buildings
//   --force              ignore the cache in .cache/work/bpack
//   --use SLUG=FILE,…    another file for one building, for example its last version while the ground under the new one is not built yet
// <slug> in .cache/buildings/hold.txt: this model is not ready, its stand-in stays
// Safe to run at any time: one run at a time (a second one waits), a broken or half-written model is reported and skipped (its last good version or its stand-in stays),
// and the finished files replace the old ones only at the very end, index.json last.
//   --fewer              publish even when buildings, doors or triangles have become noticeably fewer than in the live files (without it such a pack stops and changes nothing)
//   --backs DIR          other lists of faces that need a back as well (backs.mjs; written by tools/buildings/peep.py into .cache/buildings/backs), `none` = without
//   --barefoot            solids as the generators made them, without underfoot.mjs: what one sees under one's feet carries, and nothing else does (a minute, for the whole campus)
//   --bare               without the massing of buildings that have no model yet (massing.py makes it from data/geo/buildings.json; run by itself when that changes)
// Writes near/*.bin.gz (detail for ≤ 60 m, one file per big building, 128 m tiles for small ones), mid_*.bin.gz (60–200 m, 256 m tiles), far_*.bin.gz (the rest),
// shadow.bin.gz (proxies), panes.bin.gz (see-through glass of the whole campus, sheets.mjs), index.json (what src/world/buildings.ts reads), buildings.json (doors, lamps, seats for other modules), soup.bin.gz (walls and floors, soup.mjs; the same as colliders.bin.gz: plain floats, for tools).
import { build } from 'esbuild';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { closeSync, copyFileSync, existsSync, mkdirSync, openSync, readdirSync, readFileSync, renameSync, rmSync, statSync, writeFileSync, writeSync } from 'node:fs';
import { cpus } from 'node:os';
import { basename, dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { deserialize, serialize } from 'node:v8';
import { isMainThread, parentPort, Worker, workerData } from 'node:worker_threads';
import { gunzipSync, gzipSync } from 'node:zlib';
import { airOf, listOf, together } from './backs.mjs';
import { convert, ready } from './convert.mjs';
import { massing, standIns } from './massing.mjs';
import { packSoup } from './soup.mjs';
import { tops } from './tops.mjs';
import { ready as joiner, underfoot } from './underfoot.mjs';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '../../..'), arg = (k, d) => { const i = process.argv.indexOf(`--${k}`); return i < 0 ? d : process.argv[i + 1]?.startsWith('--') || process.argv[i + 1] === undefined ? true : process.argv[i + 1]; };
const WORK = join(root, '.cache/work/bpack'), LIB = join(WORK, 'lib.mjs'), LEAF = JSON.parse(readFileSync(join(root, 'tools/buildings/materials.json'), 'utf8')).filter((m) => m.name === 'leaf_green' || m.name === 'leaf_bright').map((m) => m.id);

async function context() {
  const F = await import(pathToFileURL(LIB)), w = JSON.parse(readFileSync(join(root, 'public/assets/world/world.json'), 'utf8')), grid = (g) => { const b = gunzipSync(readFileSync(join(root, 'public/assets', g.file))); return new F.HeightGrid(g, F.decodeDelta2(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength), g.cols, g.rows)); };
  const terrain = new F.TerrainData(w, grid(w.terrain.core), grid(w.terrain.outer)), osm = new Map(JSON.parse(readFileSync(join(root, 'data/geo/buildings.json'), 'utf8')).map((b) => [b.id, b]));
  const kindOf = (m) => { const o = (m.osmIds ?? []).map((i) => osm.get(i)).filter(Boolean), k = m.kind ?? o[0]?.kind ?? '', n = `${m.name ?? ''} ${o[0]?.name ?? ''}`; return /church|chapel/i.test(k + n) ? 'church' : /dormitory|residence|resident|apartments/i.test(k + n) ? 'dorm' : /house|detached|residential|bungalow|cottage/i.test(k) || /cottage/i.test(n) ? 'house' : 'office'; };
  return { F, world: w, osm, ground: (x, z) => terrain.height(x, z), kindOf };
}

if (!isMainThread) {
  await ready; const { F, ground, kindOf } = await context();
  parentPort.on('message', ({ i, file, move, backs, at }) => { let r; try { r = convert(file, F, F, ground, kindOf, move, statSync(file).mtimeMs === at ? backs : undefined); } catch (e) { r = { error: String(e?.stack ?? e) }; } parentPort.postMessage({ i, r }); });
} else { const free = await lock(); try { await main(); } finally { free(); } }

/** Only one packer at a time: a file that names the running process. */
async function lock() {
  mkdirSync(WORK, { recursive: true }); const file = join(WORK, 'pack.lock'), alive = (pid) => { try { process.kill(pid, 0); return true; } catch (e) { return e.code === 'EPERM'; } };
  for (let t = 0; ; t++) {
    try { const h = openSync(file, 'wx'); writeSync(h, String(process.pid)); closeSync(h); break; } catch (e) { if (e.code !== 'EEXIST') throw e; }
    let pid = 0; try { pid = +readFileSync(file, 'utf8'); } catch { continue; } if (pid && !alive(pid)) { rmSync(file, { force: true }); continue; }
    if (t === 0) console.log(`another packer is running (process ${pid}), waiting`); if (t > 1200) throw new Error('the other packer did not finish within ten minutes'); await new Promise((r) => setTimeout(r, 500));
  }
  const free = () => { try { if (+readFileSync(file, 'utf8') === process.pid) rmSync(file); } catch { /* gone already */ } }; for (const s of ['SIGINT', 'SIGTERM']) process.on(s, () => { free(); process.exit(1); }); process.on('exit', free); return free;
}

async function main() {
  const t0 = Date.now(), IN = resolve(root, arg('in', '.cache/buildings')), DEST = resolve(root, arg('out', 'public/assets/buildings')), OUT = join(WORK, `out-${process.pid}`); mkdirSync(join(WORK, 'cache'), { recursive: true }); for (const f of readdirSync(WORK)) if (/^out-\d+$/.test(f)) rmSync(join(WORK, f), { recursive: true, force: true }); mkdirSync(join(OUT, 'near'), { recursive: true }); mkdirSync(join(DEST, 'near'), { recursive: true });
  // the runtime's own modules, and which materials belong to the program for patterns
  const from = (contents) => ({ stdin: { contents, resolveDir: root, loader: 'ts' }, format: 'esm', bundle: true, external: ['three'], logLevel: 'error' }), T = await import(`data:text/javascript;base64,${Buffer.from((await build({ ...from("export { albedoOf, COUNT, ID, isGlass, isPlain, isSpecial } from './src/world/buildings/table.ts';"), write: false })).outputFiles[0].contents).toString('base64')}`);
  await build({ ...from(['buildings/format', 'buildings/uses', 'buildings/decode', 'terrainData'].map((f) => `export * from './src/world/${f}.ts';`).join('') + `export const SPECIAL = new Set(${JSON.stringify(Array.from({ length: T.COUNT }, (_, i) => i).filter(T.isSpecial))}), GLASS = new Set(${JSON.stringify(Array.from({ length: T.COUNT }, (_, i) => i).filter(T.isGlass))}), BLIND = new Set(${JSON.stringify([T.ID.glass_frosted, T.ID.stained_glass])}), PLAIN = new Set(${JSON.stringify(Array.from({ length: T.COUNT }, (_, i) => i).filter(T.isPlain))}), ALBEDO = ${JSON.stringify(Array.from({ length: T.COUNT }, (_, i) => T.albedoOf(i)))}, WATER = ${JSON.stringify([T.ID.water_pool, T.ID.water_fall])}, CLEAR = ${T.ID.glass_clear};`), outfile: LIB });
  const C = await context(), { F } = C, version = createHash('md5').update(readFileSync(LIB)).update(readFileSync(join(root, 'tools/buildings/pack/convert.mjs'))).update(readFileSync(join(root, 'tools/buildings/pack/occluder.mjs'))).update(readFileSync(join(root, 'tools/buildings/pack/lids.mjs'))).update(readFileSync(join(root, 'tools/buildings/pack/along.mjs'))).update(readFileSync(join(root, 'tools/buildings/pack/sash.mjs'))).update(readFileSync(join(root, 'tools/buildings/pack/sheets.mjs'))).update(readFileSync(join(root, 'tools/buildings/pack/layers.mjs'))).digest('hex').slice(0, 8);
  const hold = new Set(existsSync(join(IN, 'hold.txt')) ? readFileSync(join(IN, 'hold.txt'), 'utf8').split(/\s+/) : []);
  let jobs = (existsSync(IN) ? readdirSync(IN) : []).filter((f) => f.endsWith('.npz') && !f.includes('.tmp') && !hold.has(basename(f, '.npz')) && (arg('examples') || !f.startsWith('_'))).sort().map((f) => ({ file: join(IN, f), name: basename(f, '.npz') })); const other = typeof arg('use') === 'string' ? arg('use').split(',').map((s) => s.split('=')) : []; for (const [name, file] of other) { const j = jobs.find((q) => q.name === name); if (j) j.file = resolve(root, file); else jobs.push({ name, file: resolve(root, file) }); }
  if (arg('clone')) jobs = clones(jobs, +arg('clone'), C); const bare = !!arg('bare') || !!arg('in') || !!arg('clone'); if (!jobs.length && bare) return console.log(`nothing to pack in ${IN}`);
  // ---- convert, side by side, unchanged buildings from the cache
  const BACKS = resolve(root, arg('backs', join(IN, 'backs'))), doubling = createHash('md5').update(readFileSync(join(root, 'tools/buildings/pack/backs.mjs'))).digest('hex').slice(0, 8), stale = [], unseen = [];   // a new list alone packs its building again
  const results = new Array(jobs.length), todo = []; jobs.forEach((j, i) => { const s = statSync(j.file), list = listOf(join(BACKS, `${j.name}.json`), s); if (list?.old) { stale.push(j.name); console.error(`backs of ${j.name} are out of date`); } const air = airOf(join(BACKS, 'air', `${j.name}.json`), s); if (air?.old) unseen.push(j.name); j.backs = together(list, air); j.at = s.mtimeMs; j.stem = `${j.name}-${createHash('md5').update(`${version}|${j.file}|${JSON.stringify(j.move ?? 0)}`).digest('hex').slice(0, 10)}-`; j.cache = join(WORK, 'cache', `${j.stem}${createHash('md5').update(`${s.mtimeMs}|${s.size}${list?.key ? `|${doubling}|${list.key}` : ''}${air?.key ? `|${doubling}|air|${air.key}` : ''}`).digest('hex').slice(0, 8)}.v8`); if (!arg('force') && existsSync(j.cache)) results[i] = deserialize(readFileSync(j.cache)); else todo.push(i); });
  if (todo.length) await new Promise((done, fail) => {
    let left = todo.length, next = 0; for (let k = 0; k < Math.min(cpus().length - 1, 12, todo.length); k++) {
      const w = new Worker(fileURLToPath(import.meta.url), { workerData: 1 }), give = () => { if (next < todo.length) { const i = todo[next++]; w.postMessage({ i, file: jobs[i].file, move: jobs[i].move, backs: jobs[i].backs, at: jobs[i].at }); } else w.terminate(); };   // at: a model written again since the start gets no copies from the list of the old one
      w.on('message', ({ i, r }) => {
        const j = jobs[i], old = readdirSync(join(WORK, 'cache')).filter((f) => f.startsWith(`${j.name}-`) && /^-[0-9a-f]{10}-[0-9a-f]{8}\.v8$|^-[0-9a-f]{12}\.v8$/.test(f.slice(j.name.length))), last = old.find((f) => f.startsWith(j.stem)); r = sane(r);
        if (r.error) { results[i] = last ? deserialize(readFileSync(join(WORK, 'cache', last))) : r; console.error(`! ${j.name}: ${basename(j.file)} skipped, ${r.error.split('\n')[0].replace(/^Error: /, '')}; ${last ? 'the last good version stays' : 'its stand-in stays'}`); } else { results[i] = r; for (const f of old) rmSync(join(WORK, 'cache', f)); writeFileSync(`${j.cache}.tmp`, serialize(r)); renameSync(`${j.cache}.tmp`, j.cache); }
        if (--left === 0) done(); give();
      }); w.on('error', fail); give();
    }
  });
  const B = []; jobs.forEach((j, i) => { const r = results[i]; if (!r || r.error || !r.levels.some(Boolean)) return; const l = r.levels; l[2] ??= l[1] ?? l[0]; l[1] ??= l[2]; l[0] ??= l[1]; B.push({ ...r, slug: j.name, box: boxOf(l[1]) }); });

  // ---- everything without a model of its own
  if (!bare) {
    const file = join(WORK, 'massing.npz'), src = ['tools/buildings/pack/massing.py', 'tools/buildings/pack/surfaces.py', 'tools/buildings/pack/ground.py', 'tools/buildings/pack/ways.py', 'tools/buildings/ordinary/own.json', 'data/geo/buildings.json', 'data/geo/measured_heights.json', 'tools/buildings/kit/skeleton.py', `public/assets/${C.world.terrain.core.file}`, `public/assets/${C.world.surface.file}`].filter((f) => existsSync(join(root, f))).map((f) => statSync(join(root, f)).mtimeMs); if (arg('force') || !existsSync(file) || statSync(file).mtimeMs < Math.max(...src)) execFileSync(join(root, '.cache/tools/venv/Scripts/python.exe'), ['-X', 'utf8', join(root, 'tools/buildings/pack/massing.py')], { stdio: 'inherit' });
    const s = statSync(file), key = join(WORK, 'cache', `=massing-${createHash('md5').update(`${version}|${s.mtimeMs}|${s.size}`).update(readFileSync(join(root, 'tools/buildings/pack/massing.mjs'))).digest('hex').slice(0, 12)}.v8`); let all;
    if (!arg('force') && existsSync(key)) all = deserialize(readFileSync(key)); else { all = standIns(file, F, C.ground); for (const f of readdirSync(join(WORK, 'cache'))) if (f.startsWith('=massing-')) rmSync(join(WORK, 'cache', f)); writeFileSync(`${key}.tmp`, serialize(all)); renameSync(`${key}.tmp`, key); }
    B.push(...massing(all, new Set(B.flatMap((b) => b.meta.osmIds ?? []))));
  }
  // ---- pages
  const core = C.world.core, inCore = (b) => { const x = (b.box[0] + b.box[3]) / 2, y = -(b.box[2] + b.box[5]) / 2; return x > core[0] - 60 && x < core[2] + 60 && y > core[1] - 60 && y < core[3] + 60; }, tile = (b, s, off = 0) => `${Math.floor(((b.box[0] + b.box[3]) / 2 - off) / s)}_${Math.floor(((b.box[2] + b.box[5]) / 2 - off) / s)}`;   // off: no border runs across the Quadrangle
  const like = new Map();   // solid faces of materials from 200 on that lie more than 256 m along: phones and old laptops would see glass there (format.ts, bSash)
  const pages = new Map(), add = (name, level, i) => { let p = pages.get(name); if (!p) pages.set(name, p = { name, level, list: [] }); p.list.push(i); };
  // neighbours stay neighbours in the file: order along a Morton curve
  const morton = (b) => { let x = Math.floor(((b.box[0] + b.box[3]) / 2 + 2048) / 48), y = Math.floor(((b.box[2] + b.box[5]) / 2 + 2560) / 48), m = 0; for (let k = 0; k < 8; k++) m |= ((x >> k) & 1) << (2 * k) | ((y >> k) & 1) << (2 * k + 1); return m; }; B.sort((a, b) => morton(a) - morton(b));
  // far: what a visitor may see from where he enters (400 m), the rest of the campus, the town around
  B.forEach((b, i) => { const c = inCore(b), same01 = b.levels[0] === b.levels[1], same12 = b.levels[1] === b.levels[2]; if (!same01) add(b.levels[0].idx.length > 9000 || b.levels[0].water ? `near/${b.slug}` : `near/t${tile(b, 128)}`, 0, i); if (!same12) add(c ? `mid_${tile(b, 256, 128)}` : `mid_o${tile(b, 768)}`, 1, i); if (b.levels[2]) add(!c ? 'far_outer' : Math.hypot((b.box[0] + b.box[3]) / 2, (b.box[2] + b.box[5]) / 2 - 30) < 400 ? 'far_core' : 'far_rim', 2, i); if (c && b.shadow.idx.length) add('shadow', 3, i); });
  
  const index = { v: 2, stamp: '', files: [], buildings: B.map((b) => [...b.box.map(r2), ...b.occ]), chunks: [] }, size = {}, hash = createHash('md5');
  for (const p of pages.values()) {
    const src = p.list.flatMap((i) => (p.level === 3 ? { ...proxy(F, B[i]), of: i } : (B[i].parts ?? [B[i].levels[p.level]]).map((l) => ({ ...l, of: i })))), n = src.reduce((s, l) => s + l.n, 0), m = src.reduce((s, l) => s + l.idx.length, 0), idx = new Uint32Array(m), S = F.STREAMS.slice(0, p.level === 3 ? 1 : 4).map(([k, c, b]) => ({ k, c, b, a: new (b === 1 ? Uint8Array : Uint16Array)(n * c) })); const frames = []; let v0 = 0, i0 = 0; const f = index.files.length, box = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9];
    src.forEach((l) => {
      const own = B[l.of], last = index.chunks.at(-1); frames.push({ start: v0, ...(l.frame ?? own.frame) });
      for (const s of S) s.a.set(s.k === 'aNrm' ? new Uint16Array(l.aNrm.buffer, l.aNrm.byteOffset, l.aNrm.length) : l[s.k].subarray(0, l.n * s.c), v0 * s.c); for (let i = 0; i < l.idx.length; i++) idx[i0 + i] = l.idx[i] + v0;
      for (const c of l.chunks) { if (!own.parts) index.chunks.push([f, l.of, c[0] + i0, c[1], c[2], c[3], ...(p.level === 0 || (p.level === 1 && l.chunks.length > 1) ? c.slice(4).map(r2) : [])]); else if (last?.[1] === l.of && last[0] === f) last[3] += c[1] + c[2]; else index.chunks.push([f, l.of, c[0] + i0, c[1] + c[2], 0, 0]); for (let k = 0; k < 3; k++) { box[k] = Math.min(box[k], c[4 + k]); box[k + 3] = Math.max(box[k + 3], c[7 + k]); } } v0 += l.n; i0 += l.idx.length;
    });
    if (p.level < 3) for (const l of src) for (const c of l.chunks) for (let t = c[0]; t < c[0] + c[1] + c[2]; t += 3) { const v = l.idx[t] * 4, far = l.aUv[v + 2] & 255; if (l.aEm[v] >= F.SASH.first && far && Math.abs(far - 127.5) > 2) { const s = B[l.of].slug; like.set(s, (like.get(s) ?? 0) + 1); } }
    const gz = gzipSync(encodePage(S, n, idx, p.level === 3, frames), { level: 9 }); writeFileSync(join(OUT, `${p.name}.bin.gz`), gz); hash.update(gz); index.files.push([p.name, p.level, gz.length, n, m, ...box.map(r2), ...(src.some((l) => l.water) ? [1] : [])]); const s = (size[p.level] ??= { files: 0, bytes: 0, tris: 0, verts: 0, max: 0 }); s.files++; s.bytes += gz.length; s.tris += m / 3; s.verts += n; s.max = Math.max(s.max, gz.length);
    const t = F.decodePage(gunzipSync(gz).buffer.slice(0)); check(F, t, S, idx, frames, p.name);
  }
  // see-through panes: one small file, an entry of its own in the index: name, bytes, vertices, indices, box, then for every building its number, first index, number of indices, box
  const free = B.flatMap((b, i) => (b.panes ? [{ ...b.panes, of: i }] : [])); if (free.length) {
    const n = free.reduce((s, l) => s + l.n, 0), m = free.reduce((s, l) => s + l.idx.length, 0), S = F.STREAMS.map(([k, c, b]) => ({ k, c, b, a: new (b === 1 ? Uint8Array : Uint16Array)(n * c) })), idx = new Uint32Array(m), frames = [], list = [], box = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9]; let v0 = 0, i0 = 0;
    for (const l of free) {
      frames.push({ start: v0, ...B[l.of].frame }); for (const s of S) s.a.set(s.k === 'aNrm' ? new Uint16Array(l.aNrm.buffer, l.aNrm.byteOffset, l.aNrm.length) : l[s.k], v0 * s.c); for (let i = 0; i < l.idx.length; i++) idx[i0 + i] = l.idx[i] + v0;
      const b = l.chunks[0].slice(4); list.push([l.of, i0, l.idx.length, ...b.map(r2)]); for (let k = 0; k < 3; k++) { box[k] = Math.min(box[k], b[k]); box[k + 3] = Math.max(box[k + 3], b[k + 3]); } v0 += l.n; i0 += l.idx.length;
    }
    const gz = gzipSync(encodePage(S, n, idx, false, frames), { level: 9 }); writeFileSync(join(OUT, 'panes.bin.gz'), gz); hash.update(gz); index.panes = ['panes', gz.length, n, m, box.map(r2), list]; check(F, F.decodePage(gunzipSync(gz).buffer.slice(0)), S, idx, frames, 'panes');
  }
  if (like.size) { console.error(`! ${[...like].map(([s, n]) => `${s} (${n})`).join(', ')}: solid faces that the short program takes for glass; their texture coordinate u has to stay within 250 m`); process.exitCode = 1; }
  index.stamp = hash.digest('hex').slice(0, 8); writeFileSync(join(OUT, 'index.json'), JSON.stringify(index));
  // ---- metadata for everybody else
  writeFileSync(join(OUT, 'buildings.json'), JSON.stringify(B.filter((b) => b.meta.name || (b.meta.doors?.length && !b.meta.massing) || b.meta.lights?.length || b.meta.seats?.length).map((b) => ({ slug: b.meta.slug ?? b.slug, name: b.meta.name, osmIds: b.meta.osmIds, bbox: b.box.map(r2), doors: b.meta.doors ?? [], lights: b.meta.lights ?? [], seats: b.meta.seats ?? [], views: b.meta.views ?? [] }))));
  const cols = B.map((b) => (b.col.idx.length || !b.levels[2] ? b.col : b.solid ?? b.shadow)), floors = bare || arg('barefoot') ? null : await underfeet(C, B, cols); /* each house keeps its place in the file: dev/ride-shell.ts counts on it */ const cv = cols.reduce((s, c) => s + c.pos.length, 0), ci = cols.reduce((s, c) => s + c.idx.length, 0), buf = new ArrayBuffer(8 + cv * 4 + ci * 4), P = new Float32Array(buf, 8, cv), I = new Uint32Array(buf, 8 + cv * 4, ci); new Uint32Array(buf, 0, 2).set([cv / 3, ci]); let a = 0, b = 0;
  for (const c of cols) { for (let i = 0; i < c.pos.length; i++) P[a + i] = Math.round(c.pos[i] * 64) / 64; for (let i = 0; i < c.idx.length; i++) I[b + i] = c.idx[i] + a / 3; a += c.pos.length; b += c.idx.length; } const cg = gzipSync(Buffer.from(buf), { level: 9 }), cs = packSoup(P, I); writeFileSync(join(OUT, 'colliders.bin.gz'), cg); writeFileSync(join(OUT, 'soup.bin.gz'), cs);
  // ---- doors for the game: what is behind them is told by data/content/places.json
  const places = JSON.parse(readFileSync(join(root, 'data/content/places.json'), 'utf8')), doors = [];
  for (const b of B) {
    const place = places.find((p) => p.osmIds?.some((o) => b.meta.osmIds?.includes(o)))?.id ?? null; let k = 0; const own = []; if (b.meta.massing && !place && !b.meta.name) continue;   // nobody asks what is inside a private house
    for (const d of b.meta.doors ?? []) { if (d.kind === 'service' || d.kind === 'garage') continue; if (own.some((o) => Math.hypot(o.x - d.x, o.z - d.z) < 1.2 && Math.abs(o.y - d.y) < 2)) continue; own.push(d); doors.push({ id: `${b.meta.slug ?? b.slug}-${++k}`, place, name: b.meta.name ?? null, x: r2(d.x), y: r2(d.y), z: r2(d.z), heading: Math.round(d.heading * 10) / 10, w: r2(d.w ?? 1.8) }); }
  }
  writeFileSync(join(OUT, 'doors.json'), JSON.stringify(doors));
  // ---- a pack that lost buildings never takes the place of a good one: a tool before it may have failed quietly. `--fewer` says that it is meant
  if (!bare && !arg('fewer') && existsSync(join(DEST, 'index.json')) && existsSync(join(DEST, 'doors.json'))) {
    const old = JSON.parse(readFileSync(join(DEST, 'index.json'), 'utf8')), was = JSON.parse(readFileSync(join(DEST, 'doors.json'), 'utf8')).length, sum = (ix, l) => ix.files.reduce((s, f) => s + (f[1] === l ? f[4] / 3 : 0), 0);
    const lost = [['buildings', old.buildings.length, index.buildings.length, 0.02], ['doors', was, doors.length, 0.02], ...['near', 'mid', 'far', 'shadow'].map((n, l) => [`${n} triangles`, sum(old, l), sum(index, l), 0.1])].filter(([, a, b, share]) => b < a * (1 - share)).map(([n, a, b]) => `${n} ${a} -> ${b}`);
    if (lost.length) throw new Error(`NOT published, the new pack is smaller than the live one: ${lost.join(', ')}. The live files are untouched. If this is meant: --fewer`);
  }
  // ---- the same houses for somebody who flies
  const air = await tops(OUT, (x, z) => C.ground(x, z), C.world); console.log(`tops: ${(air.bytes / 1024).toFixed(0)} KB, something hangs over ${air.hung} squares`);
  await publish(OUT, DEST);
  // ---- report
  const kb = (v) => `${(v / 1024).toFixed(0)} KB`; console.log(`${B.length} buildings (${todo.length} converted, ${jobs.length - todo.length} from the cache)`);
  for (const [l, s] of Object.entries(size)) console.log(`  ${['near', 'mid', 'far', 'shadow'][l].padEnd(7)} ${String(s.files).padStart(4)} files  ${kb(s.bytes).padStart(8)}  largest ${kb(s.max).padStart(7)}  ${String(s.tris).padStart(8)} triangles  ${String(s.verts).padStart(8)} vertices  ${(s.verts * 24 / 1e6 + s.tris * 6 / 1e6).toFixed(1)} MB on the card`);
  if (index.panes) console.log(`  panes      1 file   ${kb(index.panes[1]).padStart(8)}  see-through glass of ${index.panes[5].length} buildings, ${index.panes[3] / 3} triangles`);
  const twins = B.filter((b) => b.backs?.faces), add3 = (k) => twins.reduce((q, b) => q + b.backs[k], 0); console.log(`  backs: ${add3('faces')} faces of ${twins.length} houses${twins.length ? ` (${add3('had')} left out, a face lies there already; ${add3('moved')} set back behind one)` : ''}${stale.length ? `; OUT OF DATE, without copies: ${stale.join(', ')}` : ''}${unseen.length ? `; marks from the air out of date (above.py): ${unseen.join(', ')}` : ''}`);
  if (floors) console.log(`  under the feet (underfoot.mjs): ${floors.gone} triangles of the solids hung over the floor one sees; ${floors.patches} floors in ${floors.houses} houses, ${floors.area.toFixed(0)} m², that no solid carried: ${floors.tris} triangles`);
  const meta = ['index.json', 'buildings.json'].map((f) => gzipSync(readFileSync(join(DEST, f))).length); console.log(`  index ${kb(meta[0])}, buildings.json ${kb(meta[1])} (gzipped by the server), ${doors.length} doors, colliders ${kb(cs.length)} (soup.bin.gz for the game; colliders.bin.gz for tools ${kb(cg.length)}, ${ci / 3} triangles)`);
  const tex = readdirSync(DEST).filter((f) => /\.ktx2$|slabs/.test(f)).reduce((s, f) => s + statSync(join(DEST, f)).size, 0); console.log(`  textures ${(tex / 1e6).toFixed(2)} MB; everything ${((tex + cs.length + meta[0] + meta[1] + Object.values(size).reduce((s, v) => s + v.bytes, 0)) / 1e6).toFixed(2)} MB; ${((Date.now() - t0) / 1000).toFixed(1)} s`);
}

/** Puts right in the solids, house by house, what does not carry where one sees a floor (underfoot.mjs). */
async function underfeet(C, B, cols) {
  const { F } = C, at = join(root, 'public/assets/ground'), read = (f) => { const b = gunzipSync(readFileSync(join(at, f))); return b.buffer.slice(b.byteOffset, b.byteOffset + b.length); }, soup = (f) => { const a = read(f), [n, m] = new Uint32Array(a, 0, 2); return { pos: new Float32Array(a, 8, n * 3), idx: new Uint32Array(a, 8 + n * 12, m) }; }; if (!existsSync(join(at, 'walk.bin.gz'))) return null; await joiner;
  const { Cushion } = await import(`data:text/javascript;base64,${Buffer.from((await build({ entryPoints: [join(root, 'src/world/cushion.ts')], format: 'esm', bundle: true, write: false, logLevel: 'error' })).outputFiles[0].contents).toString('base64')}`), soft = existsSync(join(at, 'cushion.bin.gz')) ? new Cushion(read('cushion.bin.gz')) : null;
  const models = B.map((b) => {
    const l = b.parts ?? [b.levels[0]], n = l.reduce((s, q) => s + (q?.n ?? 0), 0), idx = []; if (!n || b.box[3] < -602 || b.box[0] > 802 || b.box[5] < -942 || b.box[2] > 462) return { name: b.slug, pos: [], idx }; const pos = new Float32Array(n * 3), no = new Uint8Array(n); let v = 0;
    for (const q of l) { const p = q.aPos.slice(0, q.n * 4); F.toCampus({ start: 0, ...(q.frame ?? b.frame) }, q.n, p); for (const i of q.idx) idx.push(v + i); for (let i = 0; i < q.n; i++, v++) { const w = p[i * 4 + 3], m = q.aEm[i * 4]; pos[v * 3] = p[i * 4] / F.STEP + (w & 31) * F.CELL + F.ORIGIN[0]; pos[v * 3 + 1] = p[i * 4 + 1] / F.STEP + (w >> 10) * F.CELL + F.ORIGIN[1]; pos[v * 3 + 2] = p[i * 4 + 2] / F.STEP + ((w >> 5) & 31) * F.CELL + F.ORIGIN[2]; no[v] = F.WATER.includes(m) || LEAF.includes(m) ? 1 : 0; } } return { name: b.slug, pos, idx, skip: (i) => no[i] === 1 };
  });
  let patches = 0, area = 0; const houses = new Set(), { more, gone, instead } = underfoot(models, { carries: [{ ...soup('walk.bin.gz'), kept: true }, ...cols], walls: [soup('solid.bin.gz')], ground: (x, z) => C.ground(x, z) + (soft?.height(x, z) ?? 0), within: (x, z) => x > -602 && x < 802 && z > -942 && z < 462, low: 0.02, close: 0.015, edge: 0.25, note: (q) => { if (q.plate) return; patches++; area += q.area; houses.add(q.k); } });
  cols.forEach((c, i) => { const g = gone[i + 1], add = [instead[i + 1], more[i]].filter((q) => q?.idx.length); if (!g && !add.length) return; const pos = [...c.pos], idx = g ? Array.from(c.idx).filter((_, j) => !g.has(Math.floor(j / 3))) : [...c.idx]; for (const q of add) { const v = pos.length / 3; for (const x of q.pos) pos.push(x); for (const j of q.idx) idx.push(v + j); } cols[i] = { pos, idx }; });
  return { patches, area, houses: houses.size, gone: gone.reduce((s, g) => s + (g?.size ?? 0), 0), tris: more.reduce((s, q) => s + q.idx.length / 3, 0) };
}

/** Finished files take the place of the old ones, index.json last; pages nobody lists any more go. A file that somebody is reading right now is tried again. */
async function publish(from, to) {
  const list = [...readdirSync(join(from, 'near')).map((f) => `near/${f}`), ...readdirSync(from).filter((f) => f !== 'near' && f !== 'index.json'), 'index.json'];
  for (const f of list) for (let t = 0; ; t++) { try { renameSync(join(from, f), join(to, f)); break; } catch (e) { if (t > 40) throw e; if (e.code === 'EXDEV') { copyFileSync(join(from, f), `${join(to, f)}.new`); rmSync(join(from, f)); renameSync(`${join(to, f)}.new`, join(to, f)); break; } await new Promise((r) => setTimeout(r, 100)); } }
  const keep = new Set(list); for (const f of [...readdirSync(join(to, 'near')).map((n) => `near/${n}`), ...readdirSync(to).filter((n) => /^(mid_|far_|shadow|panes).*\.bin\.gz$/.test(n))]) if (!keep.has(f)) rmSync(join(to, f), { force: true }); rmSync(from, { recursive: true, force: true });
}
/** A model must have triangles and stand on the map. */
function sane(r) {
  if (r.error) return r; const l = r.levels?.find(Boolean); if (!l || !l.idx.length) return { error: 'it has no triangles' };
  const b = boxOf(l); return b.every(Number.isFinite) && b[0] > -1792 && b[3] < 2304 && b[2] > -2304 && b[5] < 1792 && b[1] > -100 && b[4] < 250 ? r : { error: `it lies outside the map (${b.map((v) => Math.round(v))})` };
}
function r2(v) { return Math.round(v * 100) / 100; }
function boxOf(l) { const b = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9]; for (const c of l.chunks) for (let k = 0; k < 3; k++) { b[k] = Math.min(b[k], c[4 + k]); b[k + 3] = Math.max(b[k + 3], c[7 + k]); } return b; }
function proxy(F, { shadow: s, frame: f }) {
  const n = s.pos.length / 3, L = new Float32Array(n * 3), box = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9]; for (let i = 0; i < n; i++) { const x = s.pos[i * 3] - f.x, z = s.pos[i * 3 + 2] - f.z; L[i * 3] = x * f.cos - z * f.sin + F.ORIGIN[0] + 2048; L[i * 3 + 1] = s.pos[i * 3 + 1] - f.y + F.ORIGIN[1] + 4096; L[i * 3 + 2] = x * f.sin + z * f.cos + F.ORIGIN[2] + 2048; for (let k = 0; k < 3; k++) { box[k] = Math.min(box[k], s.pos[i * 3 + k]); box[k + 3] = Math.max(box[k + 3], s.pos[i * 3 + k]); } }
  const e = F.encode({ n, pos: L, nrm: new Float32Array(n * 3).fill(1), uv: new Float32Array(n * 2), em: new Uint8Array(n * 4) }), o = new Int32Array(n).fill(-1), idx = new Uint32Array(s.idx.length), a = new Uint16Array(n * 4); let u = 0; for (let i = 0; i < idx.length; i++) { const v = s.idx[i]; if (o[v] < 0) { o[v] = u; a.set(e.aPos.subarray(v * 4, v * 4 + 4), u++ * 4); } idx[i] = o[v]; }
  return { n: u, aPos: a.subarray(0, u * 4), idx, chunks: [[0, idx.length, 0, 0, ...box]] };
}
function encodePage(S, n, idx, positions, frames) {
  const m = idx.length, code = new Uint32Array(m); let next = 0, top = 0; for (let i = 0; i < m; i++) { const c = next - idx[i]; if (c < 0) throw new Error('vertices are not in order of use'); code[i] = c; if (c === 0) next++; if (c > top) top = c; } const planes = top > 0xffffff ? 4 : top > 0xffff ? 3 : top > 255 ? 2 : 1;
  const head = 16 + frames.length * 24, out = Buffer.alloc(head + S.reduce((s, q) => s + n * q.c * q.b, 0) + m * planes); out.writeUInt32LE(n, 0); out.writeUInt32LE(m, 4); out.writeUInt32LE(positions ? 1 : 0, 8); out.writeUInt32LE(planes | frames.length << 8, 12); frames.forEach((f, i) => { out.writeUInt32LE(f.start, 16 + i * 24); [f.cos, f.sin, f.x, f.y, f.z].forEach((v, k) => out.writeFloatLE(v, 20 + i * 24 + k * 4)); }); let at = head;
  for (const { a, c, b } of S) { for (let k = 0; k < c; k++) { let p = 0; for (let i = 0; i < n; i++) { const v = a[i * c + k]; if (b === 1) out[at + k * n + i] = (v - p) & 255; else { const d = ((v - p) << 16) >> 16, z = ((d << 1) ^ (d >> 31)) & 65535; out[at + k * n + i] = z & 255; out[at + (c + k) * n + i] = z >> 8; } p = v; } } at += n * c * b; }
  for (let p = 0; p < planes; p++) for (let i = 0; i < m; i++) out[at++] = (code[i] >>> (8 * p)) & 255; return out;
}
/** Decode what was written and compare: indices and texture coordinates exactly, positions to a lattice step, normals to a tenth of a degree. */
function check(F, t, S, idx, frames, name) {
  const bad = (w, d = '') => { throw new Error(`${name}: ${w} does not survive packing ${d}`); }; for (let i = 0; i < idx.length; i++) if (t.index[i] !== idx[i]) bad('index'); const { STEP, CELL, ORIGIN } = F;
  for (const s of S) if (s.k === 'aUv' || s.k === 'aEm') for (let i = 0; i < s.a.length; i++) if (t[s.k][i] !== s.a[i]) bad(s.k); const P = S[0].a; let worst = 0;
  frames.forEach((f, q) => { for (let i = f.start; i < (frames[q + 1]?.start ?? t.vertices); i++) { const o = i * 4, get = (a, k, c) => a[o + k] / STEP + c * CELL, w = P[o + 3], v = t.aPos[o + 3], x = get(P, 0, (w & 31) - 16), y = get(P, 1, (w >> 10) - 32), z = get(P, 2, ((w >> 5) & 31) - 16); worst = Math.max(worst, Math.abs(x * f.cos + z * f.sin + f.x - get(t.aPos, 0, v & 31) - ORIGIN[0]), Math.abs(y + f.y - get(t.aPos, 1, v >> 10) - ORIGIN[1]), Math.abs(z * f.cos - x * f.sin + f.z - get(t.aPos, 2, (v >> 5) & 31) - ORIGIN[2])); } }); if (worst > 1.01 / STEP) bad('position', worst);
}

/** Copies of the test pieces on real footprints. */
function clones(jobs, n, C) {
  const core = C.world.core, T = [...C.osm.values()].filter((b) => b.core).map((b) => { const xs = b.footprint.map((p) => p[0]), ys = b.footprint.map((p) => p[1]); return { x: (Math.min(...xs) + Math.max(...xs)) / 2, y: (Math.min(...ys) + Math.max(...ys)) / 2, area: b.area }; }).filter((b) => b.x > core[0] && b.x < core[2] && b.y > core[1] && b.y < core[3]).sort((a, b) => b.area - a.area).slice(0, n), info = new Map();
  return T.map((t, k) => { const j = jobs[k % jobs.length]; if (!info.has(j.file)) { const r = convert(j.file, C.F, C.F, C.ground, C.kindOf), b = r.meta.bbox; info.set(j.file, { x: (b[0] + b[3]) / 2, z: (b[2] + b[5]) / 2, y: C.ground((b[0] + b[3]) / 2, (b[2] + b[5]) / 2) }); } const o = info.get(j.file), a = k * 1.7, c = Math.cos(a), s = Math.sin(a); return { ...j, name: `${j.name}-c${k}`, move: { c, s, x: t.x - (o.x * c - o.z * s), z: -t.y - (o.x * s + o.z * c), y: C.ground(t.x, -t.y) - o.y } }; });
}
