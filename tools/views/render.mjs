#!/usr/bin/env node
// Renders "the campus in pictures": what one sees in all directions from the start and from a net of places along the walks (net.mjs). Run it again before every release, after the world has changed.
//   node tools/views/render.mjs                         everything: the start, then the net
//   node tools/views/render.mjs --only start            the start alone (or --only net, or --only cox-hall,w012)
//   node tools/views/render.mjs --only net --near 70    for tests: only what lies within 70 m of the start
//   [--places 150] how many places the net has  [--most 77] MB for all files together: what is left after the usual pictures goes into finer ones for large screens, first for the places with a name, then along the busiest way
//   [--jobs 5] browser pages side by side, each needs 2 GB on the graphics card  [--samples 48] [--room 430] kB for a place at most  [--keep] also the plain pictures, .cache/views/<place>/<size>-<face>.png
// Writes public/views/*, src/views/start.json, src/views/net.json, src/views/ground.json. Exit code 2: the world was changed meanwhile.
import { createServer } from 'vite'; import { chromium } from 'playwright-core'; import sharp from 'sharp';
import { mkdirSync, rmSync, existsSync, statSync, writeFileSync, readFileSync, readdirSync } from 'node:fs'; import { dirname, resolve } from 'node:path'; import { spawnSync } from 'node:child_process';
import { aside, net } from './net.mjs'; import { blur, distances, pack, packPlace, packSharp, sheet, Store } from './pack.mjs'; import { sheets } from './sheets.mjs';

// Pictures are packed in the threads that also read files for the pages. Four of them, as usual, would let the pages wait; how many there are has to be known before the program starts.
if (!process.env.UV_THREADPOOL_SIZE) process.exit(spawnSync(process.execPath, process.argv.slice(1), { stdio: 'inherit', env: { ...process.env, UV_THREADPOOL_SIZE: '20' } }).status ?? 1); sharp.concurrency(2);
const root = resolve(dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '../..').replace(/%20/g, ' '), arg = {}, argv = process.argv.slice(2);
for (let i = 0; i < argv.length; i++) if (argv[i].startsWith('--')) { const n = argv[i + 1]; arg[argv[i].slice(2)] = n === undefined || n.startsWith('--') ? true : (i++, n); }
process.on('uncaughtException', (e) => { if (e.code === 'EBUSY' || e.code === 'ENOENT') { console.log(`busy: ${e.path}`); return; } console.error(e); process.exit(1); });
const lock = resolve(root, '.cache/perf.lock'); for (let i = 0; i < 150 && existsSync(lock) && Date.now() - statSync(lock).mtimeMs < 45e3; i++) await new Promise((r) => setTimeout(r, 500));
const t0 = Date.now(), said = (s) => console.log(`${((Date.now() - t0) / 1000).toFixed(1).padStart(6)} s  ${s}`);
/** The youngest file of the world: pictures of a world that changes while they are taken do not fit together. */
const youngest = (dir) => { let t = 0; for (const e of readdirSync(dir, { withFileTypes: true, recursive: true })) if (e.isFile()) try { t = Math.max(t, statSync(resolve(e.parentPath ?? e.path, e.name)).mtimeMs); } catch { /* just gone */ } return t; }, age = () => Math.max(youngest(resolve(root, 'public/assets')), ...['world', 'vegetation', 'sky', 'render', 'core', 'characters', 'life'].filter((d) => existsSync(resolve(root, 'src', d))).map((d) => youngest(resolve(root, 'src', d))));

/** The pages send their pixels here: place → what → bytes. A page goes on to the next place while they are on their way. */
const got = new Map(), all = async (id, n) => { const l = got.get(id); if (l.size < n) await new Promise((ok, no) => { l.full = () => { if (l.size >= n) ok(); }; setTimeout(() => no(new Error(`${id}: ${l.size} of ${n} pictures have arrived`)), 120000).unref(); }); got.delete(id); return l; }, inbox = { name: 'views-inbox', configureServer(s) { s.middlewares.use('/__views', (req, res) => { const q = new URL(req.url, 'http://x').searchParams, parts = []; req.on('data', (b) => parts.push(b)); req.on('end', () => { const l = got.get(q.get('place')); l?.set(q.get('what'), Buffer.concat(parts)); l?.full?.(); res.end('ok'); }); }); } };
const cacheDir = resolve(root, `.cache/vite/${process.pid}`), server = await (await createServer({ root, configFile: resolve(root, 'vite.config.ts'), cacheDir, plugins: [inbox], logLevel: 'error', server: { port: 20000 + Math.floor(Math.random() * 30000), hmr: false, watch: null } })).listen(), base = server.resolvedUrls.local[0].replace(/\/$/, '');
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--force-color-profile=srgb', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows'] });
async function open(query) {
  const page = await (await browser.newContext({ viewport: { width: 1280, height: 720 } })).newPage(), faults = []; page.on('pageerror', (e) => faults.push(String(e.stack ?? e).slice(0, 500))); page.on('console', (m) => { if (m.type() === 'error') faults.push(m.text().slice(0, 500)); });
  await page.goto(`${base}/dev/surround.html?${query}`, { waitUntil: 'commit' }); const fell = new Promise((_, no) => page.once('pageerror', no)); fell.catch(() => {}); // it says so at once, not after four minutes
  await Promise.race([page.waitForFunction(() => window.__ready, null, { timeout: 240000 }), fell]).catch((e) => { throw new Error(`${String(e).split('\n')[0]}\n${faults.join('\n')}`); }); return { page, faults };
}
/** All directions from one place: { x, y, z, covered, eyes, ms, rest: Promise<{ far, faces: { size: [raw, raw, …] } }> }. */
async function shoot(page, id, o) {
  got.set(id, new Map()); const r = await page.evaluate((o) => window.__shoot(o), { ...o, to: `/__views?place=${id}` }); return { ...r, rest: rest(id, o) };
}
async function rest(id, o) {
  const files = await all(id, o.sizes.length * 6 + 1), faces = {}; for (const n of o.sizes) faces[n] = [0, 1, 2, 3, 4, 5].map((f) => files.get(`${n}-${f}`));
  if (arg.keep) { const dir = resolve(root, '.cache/views', id); mkdirSync(dir, { recursive: true }); writeFileSync(`${dir}/far.f32`, files.get('far')); for (const n of o.sizes) await Promise.all(faces[n].map((b, f) => sharp(b, { raw: { width: n, height: n, channels: 4 } }).removeAlpha().png({ compressionLevel: 3 }).toFile(`${dir}/${n}-${f}.png`))); }
  return { far: distances(files.get('far')), faces };
}

let code = 0; const before = age(), kb = (b) => `${Math.round(b.length / 1000)} kB`, samples = Number(arg.samples ?? 48), only = typeof arg.only === 'string' ? arg.only.split(',') : null, file = (f) => resolve(root, 'src/views', f), read = (f) => JSON.parse(readFileSync(file(f), 'utf8')), folder = resolve(root, 'public/views');
// The campus takes more than a minute to stand in a page: while the start is made the pages for the net get ready, all but one.
const some = only?.filter((o) => o !== 'start' && o !== 'net') ?? [], pages = (n) => Math.max(1, Math.min(Number(arg.jobs ?? 5), Math.ceil(n / 4))), early = !only || (only.includes('start') && only.length > 1) ? Array.from({ length: pages(some.length || 99) - 1 }, () => open('people=1')) : []; for (const p of early) p.catch(() => {});
try {
  if (!only || only.includes('start')) {
    // Nobody stands in this picture: the people of the living campus come in with it.
    const { page, faults } = await open(''), store = new Store(folder); said('the campus stands'); const s = await page.evaluate(() => window.__start()); said(`start ${JSON.stringify(s)}`);
    const r = await shoot(page, 'start', { x: s.x, y: s.y, z: s.z, yaw: s.heading, like: [s.heading, s.pitch, s.eye], sizes: [2048, 1024], samples }); Object.assign(r, await r.rest); said(`start: ${r.ms.join(' + ')} ms`); await page.close();
    const [small, a1, w1, a2, w2, first] = await Promise.all([sheet(r.faces[1024], 1024, 256, 40), pack(r.faces[1024], 1024, r.far, 'avif', 46), pack(r.faces[1024], 1024, r.far, 'webp', 34), pack(r.faces[2048], 2048, r.far, 'avif', 41), pack(r.faces[2048], 2048, r.far, 'webp', 30), blur(r.faces[1024][0], 1024)]);
    const files = { x: +s.x.toFixed(4), y: +s.y.toFixed(4), z: +s.z.toFixed(4), yaw: +s.heading.toFixed(3), pitch: +s.pitch.toFixed(4), on: r.on, sheet: store.add('start.256', 'webp', small), fine: { avif: store.add('start.1024.avif', 'bin', a1), webp: store.add('start.1024.webp', 'bin', w1) }, wide: { avif: store.add('start.2048.avif', 'bin', a2), webp: store.add('start.2048.webp', 'bin', w2) }, blur: first };
    writeFileSync(file('start.json'), `${JSON.stringify(files, null, 1)}\n`); store.write((f) => f.startsWith('start.')); said(`start: preview ${kb(small)}, 1024 px ${kb(a1)} / ${kb(w1)}, 2048 px ${kb(a2)} / ${kb(w2)}`); if (faults.length) { console.log(faults.join('\n')); code = 1; }
  }
  if (!only || only.includes('net') || some.length) {
    const S = read('start.json'), all = await net(Number(arg.places ?? 150), S), old = some.length && existsSync(file('net.json')) ? new Map(read('net.json').places.map((p) => [p.id, p])) : new Map(), done = new Map(), store = new Store(folder), room = Number(arg.room ?? 430) * 1000, most = Number(arg.most ?? 77) * 1e6;
    const worth = all.filter((p) => p.id !== 'start').sort((a, b) => /^w\d/.test(a.id) - /^w\d/.test(b.id) || aside(a.x, a.z) - aside(b.x, b.z)).map((p) => p.id), first = readdirSync(folder).filter((f) => f.startsWith('start.')).reduce((s, f) => s + statSync(resolve(folder, f)).size, 0), fine = new Set(worth.slice(0, Math.max(0, Math.floor((most - first - worth.length * 335e3) / 330e3))));
    let list = all.filter((p) => p.id !== 'start' && (some.length ? some.includes(p.id) : !arg.near || Math.hypot(p.x - S.x, p.z - S.z) < Number(arg.near))); said(`${list.length} of ${all.length - 1} places`);
    // Neighbours one after the other, so that a page has little to load from place to place; each page gets its own quarter of the campus and helps the others when it has finished.
    const row = []; let at = S; const left = [...list]; while (left.length) { left.sort((a, b) => Math.hypot(a.x - at.x, a.z - at.z) - Math.hypot(b.x - at.x, b.z - at.z)); at = left.shift(); row.push(at); } const jobs = pages(row.length), queue = Array.from({ length: jobs }, (_, i) => row.slice(Math.round((i * row.length) / jobs), Math.round(((i + 1) * row.length) / jobs)));
    let ground = null, spent = 0; const packing = []; await Promise.all(queue.map(async (mine, k) => {
      let { page, faults } = await (early[k] ?? open('people=1')), falls = 0; said(`page ${k + 1}: the campus stands`); ground ??= { x0: -620, z0: -960, step: 15, cols: 97, rows: 97, h: page.evaluate(() => window.__heights(-620, -960, 15, 97, 97)) };
      let last; for (;;) {
        let p = mine.shift(); if (!p) { const most = queue.reduce((a, b) => (b.length > a.length ? b : a)); if (most.length < 2) break; p = most.pop(); } const t = Date.now(); let r; try { r = await shoot(page, p.id, { x: p.x, z: p.z, yaw: p.yaw, walls: p.walls, top: p.top, enough: /^w\d/.test(p.id) ? 0.012 : 0.004 /* people come to a place with a name on purpose: no pole before their eyes */, sizes: fine.has(p.id) ? [2048, 1024] : [1024], samples: Math.max(4, Math.round(samples / 4)) }); } catch (e) { if (++falls > 2) throw e; said(`page ${k + 1} has given up at ${p.id}, another one goes on: ${String(e).split('\n')[0]} ${faults.join(' ').slice(0, 300)}`); mine.unshift(p); await page.close().catch(() => {}); ({ page, faults } = await open('people=1')); continue; } spent += Date.now() - t;
        last = r.rest; packing.push(r.rest.then((q) => Promise.all([packPlace(q.faces[1024], 1024, q.far, room), q.faces[2048] && packSharp(q.faces[2048], 2048, 400e3)])).then(([b, s]) => { done.set(p.id, { x: +r.x.toFixed(2), y: +r.y.toFixed(2), z: +r.z.toFixed(2), on: r.on, file: store.add(p.id, 'bin', b.bytes), head: 36 + b.bytes.readUInt32LE(4) + b.bytes.readUInt32LE(8), size: b.bytes.length, ...(s ? { sharp: store.add(`${p.id}.2048`, 'bin', s.bytes), more: s.bytes.length } : {}) }); said(`${p.id}: ${r.ms.join(' + ')} ms, ${kb(b.bytes)} at ${b.q}${s ? `, fine ${kb(s.bytes)} at ${s.q}` : ''}${Math.hypot(r.x - p.x, r.z - p.z) > 0.5 ? `, moved ${Math.hypot(r.x - p.x, r.z - p.z).toFixed(1)} m` : ''}${r.covered > 0.02 ? `, ${Math.round(r.covered * 100)} % covered` : ''}`); }));
      }
      await last; if (faults.length) { console.log(faults.join('\n')); code = 1; } await page.close();
    })); await Promise.all(packing);
    // The finer pictures get what is left of the room, no more.
    if (!some.length && !arg.near) { let sum = first + [...done.values()].reduce((s, d) => s + d.size + (d.more ?? 0), 0); for (const id of worth.slice().reverse()) { const d = done.get(id); if (sum <= most) break; if (d?.sharp) { sum -= d.more; store.now.delete(d.sharp); delete d.sharp; delete d.more; } } said(`${[...done.values()].filter((d) => d.sharp).length} places with finer pictures`); }
    // Links to places that have no picture (yet) are left out; `to` holds numbers of places.
    const here = all.filter((p) => p.id === 'start' || done.has(p.id) || old.has(p.id)), num = new Map(here.map((p, i) => [p.id, i])), h = ground && (await ground.h), low = h && Math.min(...h);
    const places = here.map((p) => { const d = done.get(p.id) ?? old.get(p.id) ?? { x: S.x, y: S.y, z: S.z, on: S.on }; return { id: p.id, x: d.x, y: d.y, z: d.z, yaw: p.id === 'start' ? S.yaw : p.yaw, to: p.to.filter((o) => num.has(o)).map((o) => num.get(o)), ...(p.also ? { also: p.also } : {}), ...(d.on ? { on: d.on } : {}), ...(d.file ? { file: d.file, head: d.head } : {}), ...(d.sharp ? { sharp: d.sharp } : {}) }; });
    writeFileSync(file('net.json'), `${JSON.stringify({ places })}\n`); writeFileSync(file('ground.json'), `${JSON.stringify({ x0: ground.x0, z0: ground.z0, step: ground.step, cols: ground.cols, low, unit: 0.25, data: Buffer.from(h.map((v) => Math.round((v - low) / 0.25))).toString('base64') })}\n`); // the heights only for whoever stays in the pictures (src/views/pictures.ts)
    const keep = new Set(places.flatMap((p) => [p.file, p.sharp])); store.write((f) => !f.startsWith('start.') && !keep.has(f)); said(`${done.size} places, ${(spent / 1000 / Math.max(1, done.size)).toFixed(1)} s each, ${Math.round([...done.values()].reduce((s, d) => s + d.size, 0) / Math.max(1, done.size) / 1000)} kB each`);
  }
  const files = readdirSync(folder); said(`${files.length} files, ${(files.reduce((s, f) => s + statSync(resolve(folder, f)).size, 0) / 1e6).toFixed(1)} MB in public/views`); if (!some.length && (!only || only.includes('net'))) said(`${await sheets()} sheets in .cache/views/sheets: look at them, the places are chosen by rules`);
  if (age() > before) { console.log('The world was changed while the pictures were taken. Before a release, run this again when nobody is working on it.'); code ||= 2; }
} catch (e) { console.error(e); code = 1; }
await browser.close(); await server.close(); rmSync(cacheDir, { recursive: true, force: true }); said('done'); process.exit(code);
