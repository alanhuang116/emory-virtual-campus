#!/usr/bin/env node
// Open a page in real Chrome (hardware GPU, headless), wait until it is ready, take screenshots, report
// console errors and optionally GPU/CPU frame cost.
//
//   node tools/shot.mjs --page index.html --query "view=quad&quality=medium" --out .cache/shots/quad.png
//   node tools/shot.mjs --page dev/trees.html --steps steps.json --perf 3
//
// --size WxH       viewport, default 1600x900        --dpr N        device pixel ratio, default 1
// --timeout S      ready timeout, default 45         --settle MS    extra wait after ready, default 600
// --eval JS        run once after ready (may be async); its return value is printed
// --steps FILE     JSON [{ "eval": "...", "wait": 400, "out": "a.png" }, ...] run in order on one page load
// --perf S         measure S seconds uncapped and print ms per frame
// --swap a=b,c=d   serve file b where the page asks for a file whose name starts with a (to compare two versions of an asset)
// --dist [DIR]     serve a production build (default: dist/) instead of the dev server
// Ready signal: the page sets window.__ready = true (or a string starting with "error").
import { createServer, preview } from 'vite';
import { chromium } from 'playwright-core';
import { mkdirSync, readFileSync, rmSync, existsSync, writeFileSync, statSync } from 'node:fs';
import { dirname, resolve } from 'node:path';

// Another agent may be writing an asset at this very moment: that file fails once, the tool goes on.
let onBusy = null; process.on('uncaughtException', (e) => { if (e.code === 'EBUSY' || e.code === 'ENOENT') { console.log(`busy: ${e.path}`); onBusy?.(); return; } console.error(e); process.exit(1); });
const arg = {}; const argv = process.argv.slice(2);
for (let i = 0; i < argv.length; i++) if (argv[i].startsWith('--')) { const n = argv[i + 1]; arg[argv[i].slice(2)] = n === undefined || n.startsWith('--') ? true : (i++, n); }
const root = resolve(dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '..').replace(/%20/g, ' ');
const [w, h] = String(arg.size || '1600x900').split('x').map(Number);
const out = []; const log = (o) => out.push(o);
const port = 20000 + Math.floor(Math.random() * 30000);
const cacheDir = resolve(root, `.cache/vite/${process.pid}`);

const server = arg.dist
  ? await preview({ root, configFile: resolve(root, 'vite.config.ts'), logLevel: 'error', build: { outDir: resolve(root, arg.dist === true ? 'dist' : arg.dist) }, preview: { port, strictPort: false } })
  : await (await createServer({ root, configFile: resolve(root, 'vite.config.ts'), cacheDir, logLevel: 'error', server: { port, hmr: false, watch: null } })).listen();
const base = (server.resolvedUrls?.local?.[0] || `http://localhost:${port}/`).replace(/\/$/, '');
const lock = resolve(root, '.cache/perf.lock');
const flags = ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--enable-webgl-developer-extensions', '--autoplay-policy=no-user-gesture-required', '--force-color-profile=srgb'];
if (arg.perf) {
  flags.push('--disable-frame-rate-limit', '--disable-gpu-vsync');
  for (let i = 0; i < 240 && existsSync(lock) && Date.now() - statSync(lock).mtimeMs < 90e3; i++) await new Promise((r) => setTimeout(r, 500));
  mkdirSync(dirname(lock), { recursive: true }); writeFileSync(lock, String(process.pid));
}
// Somebody is measuring speed: leave the graphics unit alone for a moment, or the numbers are worth nothing.
else for (let i = 0; i < 150 && existsSync(lock) && Date.now() - statSync(lock).mtimeMs < 45e3; i++) await new Promise((r) => setTimeout(r, 500));
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: flags });
let code = 0;
try {
  const page = await (await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: Number(arg.dpr || 1) })).newPage();
  const seen = new Map();
  const note = (k, t) => { const s = `${k}: ${t}`.slice(0, 900); seen.set(s, (seen.get(s) || 0) + 1); };
  page.on('console', (m) => { const t = m.type(); if (t === 'error' || t === 'warning' || (t === 'log' && m.text().startsWith('[shot]'))) note(t, m.text()); });
  page.on('pageerror', (e) => note('pageerror', e.stack || e.message));
  page.on('requestfailed', (r) => note('requestfailed', `${r.url().replace(base, '')} ${r.failure()?.errorText}`));
  page.on('response', (r) => { if (r.status() >= 400) note('http', `${r.status()} ${r.url().replace(base, '')}`); });
  if (arg.swap) for (const pair of String(arg.swap).split(',')) { const [name, file] = pair.split('='); await page.route((u) => u.pathname.split('/').pop().startsWith(name), (r) => r.fulfill({ path: resolve(root, file), contentType: 'application/octet-stream' })); }
  const t0 = Date.now();
  await page.goto(`${base}/${arg.page || 'index.html'}${arg.query ? '?' + arg.query : ''}`, { waitUntil: 'commit' });
  // The request for a file that was being written never ends, so the page is opened again a moment later.
  let again = 0, timer; onBusy = () => { if (again > 3) return; clearTimeout(timer); timer = setTimeout(() => { again++; page.reload({ waitUntil: 'commit' }).catch(() => {}); }, 2500); };
  const until = Date.now() + Number(arg.timeout || 45) * 1000; let ready; for (;;) { const n = again; ready = await page.waitForFunction(() => window.__ready, null, { timeout: Math.max(1000, until - Date.now()) }).then((x) => x.jsonValue()).catch((e) => `error: not ready (${e.message.split('\n')[0]})`); if (n === again || Date.now() > until) break; }
  onBusy = null; clearTimeout(timer);
  log({ ready, readyMs: Date.now() - t0 }); if (String(ready).startsWith('error')) code = 2;
  await page.waitForTimeout(Number(arg.settle ?? 600));
  if (arg.eval) log({ eval: await page.evaluate(async (s) => await (0, eval)(`(async()=>{${s.includes('return') ? s : 'return (' + s + ')'}})()`), arg.eval).catch((e) => 'error: ' + e.message) });
  // a page that loads its surroundings piece by piece says when they are complete (dev/world.ts)
  const shot = async (f) => { const p = resolve(root, f); mkdirSync(dirname(p), { recursive: true }); await page.evaluate(() => window.__settled?.().then(() => 0)).catch(() => 0); await page.screenshot({ path: p, type: /\.jpe?g$/.test(p) ? 'jpeg' : 'png', ...(/\.jpe?g$/.test(p) ? { quality: 90 } : {}) }); log({ saved: f }); };
  if (arg.out) await shot(arg.out);
  if (arg.steps) for (const s of JSON.parse(readFileSync(resolve(root, arg.steps), 'utf8'))) {
    if (s.eval) { const r = await page.evaluate(async (c) => await (0, eval)(`(async()=>{${c}})()`), s.eval).catch((e) => 'error: ' + e.message); if (r !== undefined && r !== null) log({ step: r }); }
    await page.waitForTimeout(s.wait ?? 400); if (s.out) await shot(s.out);
  }
  if (arg.perf) log({ perf: await page.evaluate((s) => window.__perf ? window.__perf.sample(s * 1000) : 'page has no window.__perf', Number(arg.perf)) });
  for (const [m, n] of seen) log(n > 1 ? `${m} (x${n})` : m);
} catch (e) { log('harness error: ' + (e.stack || e)); code = 1; }
await browser.close(); await (server.close ? server.close() : new Promise((r) => server.httpServer.close(r)));
if (arg.perf) rmSync(lock, { force: true }); rmSync(cacheDir, { recursive: true, force: true });
for (const o of out) console.log(typeof o === 'string' ? o : JSON.stringify(o));
process.exit(code);
