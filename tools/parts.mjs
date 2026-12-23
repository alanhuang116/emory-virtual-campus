#!/usr/bin/env node
// Script time of a frame, by part of the game: what each system takes, what three.js takes to draw, how many WebGL calls there are. Quick (half a minute) and exact enough to compare two builds.
//
//   node tools/parts.mjs [--dist .cache/dist_a,.cache/dist_b] [--quality mini] [--size 390x844@3] [--touch] [--at -20,30,330] [--rounds 3] [--still]      without --dist: the sources
//
// Nothing is slowed down here: a mid-range phone needs about four times as long, a cheap one eight times (budget at mini: 2.5 ms here). Chrome's own brake (cpu.mjs --slow) is far from linear on Windows: 4 was 12. Several builds are open at the same time and take turns of 4 s, so that they suffer alike from
// whatever else the machine is doing; the figure of a part is the median over the turns of its mean in a turn.
import { createServer, preview } from 'vite'; import { chromium } from 'playwright-core'; import { dirname, resolve } from 'node:path';
import { goFirst } from './first.mjs';

process.on('uncaughtException', (e) => { if (e.code === 'EBUSY' || e.code === 'ENOENT') { console.log(`busy: ${e.path}`); return; } console.error(e); process.exit(1); });
const arg = {}, argv = process.argv.slice(2); for (let i = 0; i < argv.length; i++) if (argv[i].startsWith('--')) { const n = argv[i + 1]; arg[argv[i].slice(2)] = n === undefined || (n.startsWith('--') && n.length > 2) ? true : (i++, n); }
const root = resolve(dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '..').replace(/%20/g, ' '), port = () => 20000 + Math.floor(Math.random() * 30000), [, W, H, D] = String(arg.size ?? '390x844@3').match(/(\d+)x(\d+)@?([\d.]*)/).map(Number), [x, z, h] = String(arg.at ?? '-20,30,330').split(',').map(Number), rounds = Number(arg.rounds ?? 3);
const builds = arg.dist ? String(arg.dist).split(',') : ['sources'], servers = [], pages = [];
for (const b of builds) servers.push(b === 'sources' ? await (await createServer({ root, configFile: resolve(root, 'vite.config.ts'), cacheDir: resolve(root, `.cache/vite/${process.pid}`), logLevel: 'error', server: { port: port(), hmr: false, watch: null } })).listen() : await preview({ root, configFile: resolve(root, 'vite.config.ts'), logLevel: 'error', build: { outDir: resolve(root, b) }, preview: { port: port() } }));
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
await Promise.all(servers.map(async (s, i) => {
  const page = await (await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: D || 1, hasTouch: !!arg.touch, isMobile: !!arg.touch })).newPage(); pages[i] = page; page.on('pageerror', (e) => console.log(`${builds[i]}: pageerror`, e.message.slice(0, 200)));
  await page.goto(`${s.resolvedUrls.local[0].replace(/\/$/, '')}/index.html?test&quality=${arg.quality ?? 'mini'}`, { waitUntil: 'commit' }); await page.waitForFunction(() => window.__ready, null, { timeout: 170000 });
  await page.evaluate(([x, z, h]) => {
    window.__ui.begin(); const c = window.__game.campus, e = c.engine, P = (window.__parts = { on: false, sum: {}, frames: 0, calls: 0 }); c.player.teleport(x, z, h); e.capped = false;
    const wrap = (o, k, n) => { const u = o[k].bind(o); o[k] = (...a) => { const t = performance.now(); try { return u(...a); } finally { if (P.on) P.sum[n] = (P.sum[n] ?? 0) + performance.now() - t; } }; };
    for (const s of e.systems) wrap(s, 'update', s.name); wrap(e.shadows, 'update', 'shadow plan'); wrap(e.renderer.shadowMap, 'render', 'shadow maps'); wrap(e.post, 'render', 'picture (with shadow maps)'); wrap(e, 'frame', 'frame');
    const G = WebGL2RenderingContext.prototype, skip = new Set(['getExtension', 'getParameter']); for (const n of Object.getOwnPropertyNames(G)) { const d = Object.getOwnPropertyDescriptor(G, n); if (typeof d.value !== 'function' || skip.has(n)) continue; const f = d.value; G[n] = function (...a) { if (P.count) P.calls++; return f.apply(this, a); }; }
  }, [x, z, h]);
}));
await goFirst(); await Promise.all(pages.map((p) => p.waitForTimeout(7000))); for (const p of pages) await p.evaluate(() => { window.__game.campus.engine.paused = true; });
const turns = builds.map(() => []);
for (let r = 0; r < rounds; r++) for (let i = 0; i < pages.length; i++) turns[i].push(await pages[i].evaluate(async (still) => {
  const P = window.__parts, c = window.__game.campus, e = c.engine; e.paused = false; if (!still) c.input.press('KeyW', true); await new Promise((f) => setTimeout(f, 700)); P.sum = {}; const f0 = c.engine.ctx.time.frame; P.on = true; await new Promise((f) => setTimeout(f, 3300)); P.on = false; const n = c.engine.ctx.time.frame - f0;
  P.calls = 0; const f1 = c.engine.ctx.time.frame; P.count = true; await new Promise((f) => setTimeout(f, 250)); P.count = false; const calls = P.calls / Math.max(1, c.engine.ctx.time.frame - f1); c.input.press('KeyW', false); e.paused = true; return { n, calls, sum: Object.fromEntries(Object.entries(P.sum).map(([k, v]) => [k, v / n])) };
}, !!arg.still));
const mid = (l) => [...l].sort((a, b) => a - b)[l.length >> 1], names = [...new Set(turns.flat().flatMap((t) => Object.keys(t.sum)))], col = (v) => (Number.isFinite(v) ? v.toFixed(3) : '-').padStart(10), rows = names.map((n) => [n, turns.map((l) => mid(l.map((t) => t.sum[n] ?? NaN)))]).sort((a, b) => b[1][0] - a[1][0]);
console.log(`${arg.quality ?? 'mini'}, ${W}x${H}: script time in ms a frame, this machine as it is (frames in a turn: ${turns.map((l) => l.map((t) => t.n).join(' ')).join(' | ')})\n${' '.repeat(28)}${builds.map((b) => b.replace(/^.*\//, '').slice(-9).padStart(10)).join('')}`); for (const [n, v] of rows) console.log(`${n.slice(0, 27).padEnd(28)}${v.map(col).join('')}`); console.log(`${'WebGL calls'.padEnd(28)}${turns.map((l) => mid(l.map((t) => t.calls)).toFixed(0).padStart(10)).join('')}`);
await browser.close(); for (const s of servers) if (s.close) await s.close(); else s.httpServer.close(); process.exit(0);
