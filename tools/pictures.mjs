#!/usr/bin/env node
// Makes the pictures for README.md and public/share.jpg (the preview when somebody shares the link) from the running game, so that they always show the campus as it is.
//   node tools/pictures.mjs [name,name]        → docs/images/*.jpg, public/share.jpg
import { createServer } from 'vite'; import { chromium } from 'playwright-core'; import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'; import { resolve } from 'node:path';
/** x, z, height above ground, heading, pitch, field of view (vertical), hour, weather, season. */
const SHOTS = {
  'quad-autumn': [-31, 24, 1.7, 214, 4, 54, 14.6, 'partly', 'autumn'],
  'quad-spring': [-20, 30, 1.8, 330, 3, 50, 10.4, 'clear', 'spring'],
  'library': [113, -41, 1.9, 190, 6, 56, 8.2, 'clear', 'summer'],
  'cox-bridge': [77, -138, 1.7, 316, 0, 58, 15.5, 'partly', 'autumn'],
  'glenn-memorial': [-47.5, 224.5, 1.7, 104.0, 13, 58, 15.8, 'partly', 'autumn'],
  'rain': [-26, 30, 1.7, 205, 3, 52, 14, 'rain', 'autumn'],
  'snow': [0, -20, 1.7, 250, 4, 52, 14, 'snow', 'winter'],
  'night': [215, 120, 1.7, 30, 4, 52, 21.5, 'clear', 'autumn'],
  'aerial': [-260, 260, 120, 40, -20, 46, 16.4, 'partly', 'autumn'],
};
const SHARE = 'quad-spring', want = process.argv[2] ? process.argv[2].split(',') : [...Object.keys(SHOTS), 'share'], root = process.cwd(), out = resolve(root, 'docs/images'); mkdirSync(out, { recursive: true });
process.on('uncaughtException', (e) => { if (e.code === 'EBUSY' || e.code === 'ENOENT') { console.log(`busy: ${e.path}`); return; } console.error(e); process.exit(1); });
const server = await (await createServer({ root, configFile: resolve(root, 'vite.config.ts'), cacheDir: resolve(root, `.cache/vite/${process.pid}`), logLevel: 'error', server: { port: 20000 + Math.floor(Math.random() * 30000), hmr: false, watch: null } })).listen(), base = `http://localhost:${server.config.server.port}`;
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--force-color-profile=srgb'] });
const shots = want.filter((n) => SHOTS[n]); if (want.includes('share') && !shots.includes(SHARE)) shots.push(SHARE);
const page = await (await browser.newContext({ viewport: { width: 1920, height: 1080 } })).newPage(); const faults = []; page.on('console', (m) => { if (m.type() === 'error') faults.push(m.text().slice(0, 300)); }); page.on('pageerror', (e) => faults.push(String(e).slice(0, 300))); await page.goto(`${base}/dev/world.html?quality=ultra`, { waitUntil: 'commit' }); await page.waitForFunction(() => window.__ready, null, { timeout: 90000 }); const raw = {};
for (const n of shots) {
  const [x, z, h, yaw, pitch, fov, hour, w, s] = SHOTS[n]; await page.evaluate(([a, b]) => { window.__sky(...a); window.__view(...b); }, [[hour, w, s], [x, z, h, yaw, pitch, fov]]); await page.waitForTimeout(['rain', 'snow'].includes(w) ? 14000 : 7000);
  await page.evaluate(() => window.__settled?.().then(() => 0)); raw[n] = await page.screenshot({ type: 'png' });
}
// A file that was being written while the page loaded leaves a hole in the campus (once all the buildings): no picture is better than a wrong one.
if (faults.length) { console.error(`nothing written, the page reported:\n${[...new Set(faults)].join('\n')}`); await browser.close(); await server.close(); process.exit(1); }
// Scale down with a good filter and compress; the share picture gets its title.
const lab = await (await browser.newContext({ viewport: { width: 1200, height: 630 } })).newPage(); await lab.goto(`${base}/icon.svg`);
const shrink = (b, w, h, q) => lab.evaluate(async ([d, w, h, q]) => { const i = await createImageBitmap(await (await fetch(d)).blob()), k = Math.max(w / i.width, h / i.height), c = new OffscreenCanvas(w, h), g = c.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(i, (w - i.width * k) / 2, (h - i.height * k) / 2, i.width * k, i.height * k); const b = new Uint8Array(await (await c.convertToBlob({ type: 'image/jpeg', quality: q })).arrayBuffer()); let s = ''; for (let o = 0; o < b.length; o += 32768) s += String.fromCharCode(...b.subarray(o, o + 32768)); return btoa(s); }, [`data:image/png;base64,${b.toString('base64')}`, w, h, q]);
for (const n of shots) if (want.includes(n)) { const b = Buffer.from(await shrink(raw[n], 1600, 900, 0.86), 'base64'); writeFileSync(resolve(out, `${n}.jpg`), b); console.log(`docs/images/${n}.jpg`, Math.round(b.length / 1000), 'kB'); }
if (want.includes('share')) {
  const font = (f) => `data:font/woff2;base64,${readFileSync(resolve(root, `public/assets/ui/fonts/${f}.woff2`)).toString('base64')}`;
  const card = await (await browser.newContext({ viewport: { width: 1200, height: 630 } })).newPage(); await card.setContent(`<style>@font-face{font-family:C;src:url(${font('crimson')});font-weight:200 500}@font-face{font-family:O;src:url(${font('opensans')});font-weight:400 700}
    *{margin:0;box-sizing:border-box}body{width:1200px;height:630px;background:#002F6C url(data:image/png;base64,${raw[SHARE].toString('base64')}) 350px 0/auto 100% no-repeat;position:relative;overflow:hidden}
    .p{position:absolute;left:0;top:0;bottom:0;width:470px;background:#002F6C;border-right:8px solid #F2A900;padding:0 50px;display:flex;flex-direction:column;justify-content:center;color:#fff}
    h1{font:400 76px/1 C;letter-spacing:-.01em}p{font:400 25px/1.45 O;margin-top:28px;color:#DDE6F2}img{position:absolute;left:50px;bottom:44px;width:350px}h1{margin-top:-60px}</style>
    <div class="p"><h1>Emory Virtual Campus</h1><p>Walk the Atlanta campus in your browser, at any hour, in any season and weather.</p><img src="data:image/png;base64,${readFileSync(resolve(root, 'public/assets/ui/logo-white.png')).toString('base64')}"></div>`);
  await card.evaluate(() => document.fonts.ready); await card.waitForTimeout(300); const b = await card.screenshot({ type: 'jpeg', quality: 86, path: resolve(root, 'public/share.jpg') }); console.log('public/share.jpg', Math.round(b.length / 1000), 'kB');
}
await browser.close(); await server.close(); process.exit(0);
