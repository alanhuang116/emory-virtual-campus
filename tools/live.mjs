#!/usr/bin/env node
// Opens the published site in real Chrome and says whether it works: time until ready, downloads, errors, pictures.
//   node tools/live.mjs [url] [--query "quality=medium"]      pictures: .cache/shots/live0.jpg …
import { chromium } from 'playwright-core'; import { mkdirSync } from 'node:fs';
const argv = process.argv.slice(2), qi = argv.indexOf('--query'), query = qi >= 0 ? argv.splice(qi, 2)[1] : 'quality=medium', url = argv[0] ?? 'https://alanhuang116.github.io/emory-virtual-campus/'; mkdirSync('.cache/shots', { recursive: true });
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--force-color-profile=srgb', '--autoplay-policy=no-user-gesture-required'] });
const page = await (await browser.newContext({ viewport: { width: 1280, height: 720 } })).newPage(), said = new Map(), say = (s) => said.set(s, (said.get(s) ?? 0) + 1); let bytes = 0, files = 0, atReady = null;
page.on('pageerror', (e) => say('pageerror ' + e)); page.on('console', (m) => { if (m.type() === 'error' || (m.type() === 'warning' && !/X3595|X4000/.test(m.text()))) say(`${m.type()} ${m.text()}`.slice(0, 300)); }); page.on('response', (r) => { if (r.status() >= 400) say(`${r.status()} ${r.url()}`); });
page.on('requestfinished', async (r) => { try { const s = await r.sizes(); bytes += s.responseBodySize; files++; } catch { /* gone */ } });
const t0 = Date.now(); await page.goto(`${url}?test&${query}`, { waitUntil: 'commit' }); await page.waitForTimeout(2500); await page.screenshot({ path: '.cache/shots/live0.jpg', type: 'jpeg', quality: 88 });
const ready = await page.waitForFunction(() => window.__ready, null, { timeout: 120000 }).then((x) => x.jsonValue()).catch((e) => String(e).split('\n')[0]); atReady = [Date.now() - t0, bytes, files];
console.log(JSON.stringify({ ready, seconds: atReady[0] / 1000, MB: +(atReady[1] / 1e6).toFixed(1), files: atReady[2] }));
if (ready === true) {
  await page.screenshot({ path: '.cache/shots/live1.jpg', type: 'jpeg', quality: 88 });
  await page.evaluate(async () => { const a = await window.__game.avatars(); if (a[0]) await window.__game.setAvatar(a[0].id); window.__ui.begin(); }); await page.waitForTimeout(5000); await page.screenshot({ path: '.cache/shots/live2.jpg', type: 'jpeg', quality: 88 });
  console.log(await page.evaluate(() => JSON.stringify({ failed: window.__game.campus.failed, alive: window.__game.campus.systems.crowd?.stats?.alive, parts: window.__game.engine.systems.map((s) => s.name).join(' ') })));
}
for (const [s, n] of said) console.log(n > 1 ? `${s} (x${n})` : s); await browser.close(); process.exit(ready === true ? 0 : 1);
