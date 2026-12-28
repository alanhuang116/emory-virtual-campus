#!/usr/bin/env node
// Some apps show a link in a sheet that a finger can pull away (docs/ANY_DEVICE.md): does the page keep every touch for itself that is meant to turn or push something? Goes over every screen with a finger, point by point. Half a minute.
//
//   node tools/play/fingers.mjs [--dist dist] [--size 402x716] [--step 34] [--out .cache/shots/fingers]
import { preview } from 'vite'; import { chromium } from 'playwright-core'; import { mkdirSync } from 'node:fs'; import { dirname, resolve } from 'node:path';
const argv = process.argv.slice(2), arg = (k, d) => { const i = argv.indexOf(`--${k}`); return i < 0 ? d : argv[i + 1]; }, root = resolve(dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '../..').replace(/%20/g, ' '), out = resolve(root, arg('out', '.cache/shots/fingers')); mkdirSync(out, { recursive: true });
const [w, h] = arg('size', '402x716').split('x').map(Number), step = Number(arg('step', 34)), server = await preview({ root, configFile: resolve(root, 'vite.config.ts'), logLevel: 'error', build: { outDir: arg('dist', 'dist') }, preview: { port: 20000 + Math.floor(Math.random() * 30000), strictPort: false } }), base = server.resolvedUrls.local[0];
/** What on every screen is moved with a finger. Everything else there may be pushed like a page, or is pressed. */
const OURS = { look: '.vw, .vw *, .em-ui *', play: '.em-ui *, canvas, html', book: '.map-view *', sky: '.dial-grip, .sun-hit, .sun-disc', photo: 'canvas, html' };
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--mute-audio', '--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] }); let bad = 0; const t0 = Date.now(), say = (ok, what) => { if (!ok) bad++; console.log(`${((Date.now() - t0) / 1000).toFixed(0).padStart(3)} s  ${ok ? 'ok ' : 'NOT'} ${what}`); };
const visit = async (early) => {
  const c = await browser.newContext({ viewport: { width: w, height: h }, screen: { width: w, height: h }, deviceScaleFactor: 2, hasTouch: true, isMobile: true }), p = await c.newPage(), cdp = await c.newCDPSession(p), touch = (type, x, y) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: x === undefined ? [] : [{ x, y }] }), wait = (ms) => p.waitForTimeout(ms), screen = () => p.evaluate(() => document.querySelector('.em-ui')?.dataset.screen); p.on('pageerror', (e) => say(false, `fault: ${e.message}`));
  await p.addInitScript(() => addEventListener('touchstart', (e) => { window.__hit = { kept: e.defaultPrevented, at: e.target }; }, { passive: true }));
  const over = async () => {
    const name = await screen(), not = new Map(); let ours = 0, kept = 0; for (let y = step / 2; y < h; y += step) for (let x = step / 2; x < w; x += step) {
      await p.evaluate(() => { window.__hit = null; }); await touch('touchStart', x, y); const r = await p.evaluate((q) => { const t = window.__hit; if (!t) return null; const n = t.at.closest('[class]'); return { ours: t.at.matches(q), kept: t.kept, name: `${n?.tagName.toLowerCase()}.${n?.getAttribute('class').split(' ')[0]}` }; }, OURS[name] ?? '*'); await touch('touchCancel');
      if (r?.ours) { ours++; if (r.kept) kept++; else not.set(r.name, (not.get(r.name) ?? 0) + 1); }
    }
    say(ours > 0 && kept === ours, `${name}: ${kept} of ${ours} points where a finger moves something belong to the page${not.size ? `; not ${[...not].map(([k, n]) => `${n}× ${k}`).join(', ')}` : ''}`); await p.screenshot({ path: `${out}/${name}.jpg`, type: 'jpeg', quality: 60 });
  };
  await p.goto(`${base}?test`); await p.waitForSelector('.st-in button', { timeout: 60e3 }); await wait(700);
  if (early) { await p.tap('.st-in button'); await wait(500); if (await p.evaluate(() => !!window.__ready)) say(false, 'the campus was there before the picture could be tried'); else await over(); return c.close(); }
  await p.waitForFunction(() => window.__ready, null, { timeout: 100e3 }); await p.tap('.st-in button'); await wait(2000); if ((await screen()) !== 'play') { await p.evaluate(() => window.__ui.close()); await wait(700); } await over();
  for (const a of ['map', 'time', 'photo']) { await p.evaluate((k) => window.__ui.action(k), a); await wait(1500); await over(); await p.evaluate(() => window.__ui.close()); await wait(900); } await c.close();
};
await Promise.all([visit(true), visit(false)].map((v) => v.catch((e) => say(false, String(e.message).slice(0, 300))))); await browser.close(); server.httpServer.closeAllConnections?.(); server.httpServer.close(); console.log(bad ? `${bad} not good` : 'all good'); process.exit(bad ? 1 : 0);
