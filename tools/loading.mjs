#!/usr/bin/env node
// What a first visitor downloads until the campus can be entered, in which order and how long it takes on an ordinary home line (25 Mbit/s, 40 ms).
//   npx vite build --outDir .cache/dist_test --emptyOutDir ; node tools/loading.mjs [Mbit/s] [number of files to list] [--write]
// --write notes the sums for the loading bar in src/ui/first.json; do that before a release and build again.
import { preview } from 'vite'; import { chromium } from 'playwright-core'; import { resolve } from 'node:path'; import { writeFileSync } from 'node:fs';
const write = process.argv.includes('--write'); process.argv = process.argv.filter((a) => a !== '--write');
const root = process.cwd(), server = await preview({ root, configFile: resolve(root, 'vite.config.ts'), logLevel: 'error', build: { outDir: '.cache/dist_test' }, preview: { port: 21000 + Math.floor(Math.random() * 9000) } }), base = server.resolvedUrls.local[0].replace(/\/$/, '');
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] }), page = await (await browser.newContext({ viewport: { width: 1366, height: 768 } })).newPage(), cdp = await page.context().newCDPSession(page); await cdp.send('Network.enable');
const mbit = Number(process.argv[2] ?? 25); await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 40, downloadThroughput: mbit * 125000, uploadThroughput: 1e6 });
const t0 = Date.now(), url = new Map(), got = []; cdp.on('Network.requestWillBeSent', (e) => url.set(e.requestId, [e.request.url, Date.now() - t0])); cdp.on('Network.loadingFinished', (e) => { const u = url.get(e.requestId); if (u) got.push([u[0].replace(base, '').replace(/\?.*/, ''), u[1], Date.now() - t0, e.encodedDataLength]); });
await page.goto(`${base}/index.html?test&quality=medium`, { waitUntil: 'commit' }); await page.waitForFunction(() => document.querySelector('.em-ui, [class*=em-]'), null, { timeout: 30000 }).catch(() => {}); console.log('interface visible after', Date.now() - t0, 'ms'); await page.waitForTimeout(1200); await page.screenshot({ path: '.cache/shots/loading.png' });
await page.waitForFunction(() => window.__ready, null, { timeout: 100000 }); const ready = Date.now() - t0; let sum = 0; for (const g of got) sum += g[3];
console.log(`ready after ${ready} ms at ${mbit} Mbit/s, ${(sum / 1e6).toFixed(1)} MB in ${got.length} files`); const part = {}; for (const g of got) { const k = g[0].startsWith('/assets/') && g[0].split('/').length > 3 ? g[0].split('/')[2] : 'program'; part[k] = (part[k] ?? 0) + g[3]; } console.log('  by part:', Object.entries(part).sort((a, b) => b[1] - a[1]).map(([k, v]) => `${k} ${(v / 1e6).toFixed(1)}`).join(', '));
for (const g of got.sort((a, b) => b[3] - a[3]).slice(0, Number(process.argv[3] ?? 40))) console.log(`${(g[3] / 1e6).toFixed(2).padStart(6)} MB  asked ${String(g[1]).padStart(6)}  done ${String(g[2]).padStart(6)}  ${g[0]}`);
const m = await page.evaluate(() => [performance.getEntriesByType('mark').filter((e) => e.name.startsWith('campus')).map((e) => [e.name.slice(8), Math.round(e.startTime)]), window.__game.engine.renderer.info.programs.length]); console.log('stages:', m[0].map((e) => e.join(' ')).join(' | '), '| programs', m[1]);
if (write) {
  const first = {}; for (const q of ['mini', 'low', 'medium', 'high', 'ultra']) { const p = await (await browser.newContext({ viewport: { width: 1366, height: 768 } })).newPage(); await p.goto(`${base}/index.html?test&quality=${q}`, { waitUntil: 'commit' }); await p.waitForFunction(() => window.__ready, null, { timeout: 100000 }); first[q] = Math.round((await p.evaluate(() => window.__ui.asked)) / 1e5) * 1e5; await p.close(); }
  writeFileSync('src/ui/first.json', JSON.stringify(first) + '\n'); console.log('src/ui/first.json', first);
}
await browser.close(); await new Promise((r) => server.httpServer.close(r)); process.exit(0);
