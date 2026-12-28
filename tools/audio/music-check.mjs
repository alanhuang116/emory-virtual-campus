#!/usr/bin/env node
// Plays the real game in real Chrome and writes down what the music does: when files are asked for, what sounds, how loud.
//
//   node tools/audio/music-check.mjs                 the game (index.html?test): start, settings, map, hidden page
//   node tools/audio/music-check.mjs --page lab      dev/music.html: fades, pauses, choice, faults, refused autoplay
//   --quality low|medium   default low               --dist [folder]   use a production build, by default the one in dist
//   --gap                  only the real pause: a piece ends, 40 to 90 seconds of campus, the next one (about two minutes)
//   --forbidden            as in the browser of an app that forbids sounds inside a page: every piece must come written into its address
import { createServer, preview } from 'vite';
import { chromium } from 'playwright-core';
import { rmSync } from 'node:fs';
import { dirname, resolve } from 'node:path';

// Another agent may be writing an asset at this very moment: that file fails once, the check goes on.
process.on('uncaughtException', (e) => { if (e.code === 'EBUSY' || e.code === 'ENOENT') console.log(`busy: ${e.path}`); else { console.error(e); process.exit(1); } });
const argv = process.argv.slice(2), arg = (k, d) => { const i = argv.indexOf(`--${k}`); return i < 0 ? d : argv[i + 1]?.startsWith('--') || argv[i + 1] === undefined ? true : argv[i + 1]; };
const root = resolve(dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '../..').replace(/%20/g, ' '), port = 20000 + Math.floor(Math.random() * 30000), cacheDir = resolve(root, `.cache/vite/${process.pid}`);
const server = arg('dist') ? await preview({ root, configFile: resolve(root, 'vite.config.ts'), logLevel: 'error', build: { outDir: arg('dist') === true ? 'dist' : arg('dist') }, preview: { port, strictPort: false } }) : await (await createServer({ root, configFile: resolve(root, 'vite.config.ts'), cacheDir, logLevel: 'error', server: { port, hmr: false, watch: null } })).listen();
const base = (server.resolvedUrls?.local?.[0] || `http://localhost:${port}/`).replace(/\/$/, ''), lab = arg('page') === 'lab', forbidden = !!arg('forbidden');
// The strict rule for sound is the point of the test: no flag that lifts it, except where the lab page asks for the opposite.
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=user-gesture-required'] }); let code = 0; const t0 = Date.now(), say = (...m) => console.log(((Date.now() - t0) / 1000).toFixed(1).padStart(6), ...m);
try {
  const context = await browser.newContext({ viewport: { width: 960, height: 540 } }), page = await context.newPage(), asked = []; page.on('pageerror', (e) => { code = 1; say('PAGE ERROR', e.message); }); page.on('console', (m) => { if (m.type() === 'error' || /music|sound/.test(m.text())) say(`${m.type()}:`, m.text().slice(0, 200)); });
  page.on('request', (r) => { if (/audio\/music\//.test(r.url())) { asked.push(r.url().split('/music/')[1].split('?')[0]); say('request', asked.at(-1), r.headers().range ?? ''); } });
  if (forbidden) await context.route(/audio\/music\//, (r) => r.request().resourceType() === 'media' ? r.abort('blockedbyclient') : r.continue());
  const wait = (ms) => page.waitForTimeout(ms), ok = (name, yes, more = '') => { if (!yes) code = 1; say(yes ? 'ok  ' : 'FAIL', name, more); };
  if (lab) {
    await page.goto(`${base}/dev/music.html`); await page.waitForFunction(() => window.__ready); await page.mouse.click(300, 200); const r = await page.waitForFunction(() => window.__result, null, { timeout: 110e3 }).then((x) => x.jsonValue()); for (const [name, yes, more] of r) ok(name, yes, more);
  } else {
    await page.goto(`${base}/index.html?test&quality=${arg('quality', 'low')}`); const ready = await page.waitForFunction(() => window.__ready, null, { timeout: 90e3 }).then((x) => x.jsonValue()); say('ready', ready); await page.waitForFunction(() => window.__game.audio, null, { timeout: 30e3 }); await wait(1500);
    const state = () => page.evaluate(() => { const m = window.__game.audio.music; return { state: m.state, left: Math.round(m.left * 10) / 10, now: m.now?.title ?? null }; }), playing = (ms = 12e3) => page.waitForFunction(() => window.__game.audio.music.state === 'play', null, { timeout: ms }).then(async () => !forbidden || await page.evaluate(() => window.__game.audio.music.el.src.startsWith('data:audio/mpeg;base64,')), () => false);
    // a meter on the music bus: loudest quarter second, in decibels
    const meter = () => page.evaluate(async () => { const d = window.__game.audio.desk, a = (window.__meter ??= (() => { const n = d.ac.createAnalyser(); n.fftSize = 32768; d.bus.music.connect(n); return n; })()), x = new Float32Array(32768); let best = 0; for (let i = 0; i < 6; i++) { await new Promise((r) => setTimeout(r, 250)); a.getFloatTimeDomainData(x); let s = 0; for (const v of x) s += v * v; best = Math.max(best, s / x.length); } return Math.round(100 * Math.log10(best + 1e-12)) / 10; });
    ok('nothing asked for while the campus loads', asked.length === 0); await page.mouse.click(5, 5); await wait(4000); ok('nothing asked for on the start page, even after a click', asked.length === 0, JSON.stringify(await state()));
    await page.evaluate(() => window.__ui.begin()); const t = Date.now(); ok('a piece begins after entering', await playing(), `${((Date.now() - t) / 1000).toFixed(1)} s, ${JSON.stringify(await state())}`); say('level while fading in', await meter()); await wait(5000); say('level afterwards', await meter());
    if (arg('gap')) {
      const one = (await state()).now, at = (s, ms) => page.waitForFunction((want) => (window.__game.audio.music.state === 'rest') === want, s, { timeout: ms }); await page.evaluate(() => { const e = window.__game.audio.music.el; e.currentTime = e.duration - 8; }); await at(true, 30e3); const end = Date.now(), before = asked.length; say('the piece is over, planned pause', (await state()).left, 's');
      await at(false, 100e3); const gap = (Date.now() - end) / 1000; ok('40 to 90 seconds with the campus alone', gap > 39 && gap < 92, `${gap.toFixed(1)} s`); ok('then another piece', await playing() && (await state()).now !== one, `${one}, then ${(await state()).now}`); ok('asked for only when it was about to play', asked.length === before + (forbidden ? 2 : 1)); throw 0;
    }
    const n = asked.length; await page.evaluate(() => window.__ui.save((s) => { s.music = false; })); await wait(400); say('level right after switching off', await meter()); await wait(2500); ok('switched off: stopped, nothing loading', (await state()).state === 'rest' && await page.evaluate(() => !window.__game.audio.music.el.hasAttribute('src')), JSON.stringify(await state())); await wait(6000); ok('switched off: no further request', asked.length === n);
    const enter = async () => { await page.waitForFunction(() => window.__ready, null, { timeout: 90e3 }); await page.waitForFunction(() => window.__game.audio, null, { timeout: 30e3 }); await page.mouse.click(5, 5); await page.evaluate(() => window.__ui.begin()); };
    // the switch outlives a visit
    await page.reload(); await enter(); await wait(9000); ok('next visit, still switched off: silent, nothing asked for', asked.length === n && (await state()).state === 'rest', JSON.stringify(await state()));
    await page.evaluate(() => window.__ui.save((s) => { s.music = true; })); ok('switched on: a piece soon', await playing(), JSON.stringify(await state())); const first = (await state()).now;
    // a tab in the background: a browser without a screen never hides its page, so the page is told that it is hidden
    const look = () => page.evaluate(() => { const g = window.__game.audio, m = g.music; return { paused: m.el.paused, at: Math.round(m.el.currentTime * 10) / 10, sound: g.desk.ac.state }; }), hide = (on) => page.evaluate((h) => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => h }); document.dispatchEvent(new Event('visibilitychange')); }, on);
    await wait(2500); await hide(true); await wait(900); const h1 = await look(); await wait(1500); const h2 = await look(); ok('hidden tab: music and sound stand still', h1.paused && h1.sound === 'suspended' && h1.at === h2.at, JSON.stringify(h2)); await hide(false); await wait(2500); const h3 = await look(); ok('tab seen again: goes on where it was', !h3.paused && h3.sound === 'running' && h3.at > h2.at && h3.at < h2.at + 3, JSON.stringify(h3));
    // next visit with music on: not the same piece again
    await page.reload(); await enter(); ok('next visit: another piece than last time', await playing() && (await state()).now !== first, `${first}, then ${(await state()).now}`); say('all asked for:', asked.join(', '));
  }
} catch (e) { if (e !== 0) { code = 1; console.log('harness error:', e.stack || e); } }
await browser.close(); await (server.close ? server.close() : new Promise((r) => server.httpServer.close(r))); rmSync(cacheDir, { recursive: true, force: true }); process.exit(code);
