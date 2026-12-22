#!/usr/bin/env node
// What one visitor downloads: serves the production build, opens it with an empty cache, starts playing and adds up the bytes by folder.
//   npx vite build && node tools/size.mjs [--quality medium] [--seconds 30] [--dir dist]
import { preview } from 'vite'; import { chromium } from 'playwright-core'; import { resolve, dirname } from 'node:path';
const arg = {}; const a = process.argv.slice(2); for (let i = 0; i < a.length; i += 2) arg[a[i].slice(2)] = a[i + 1];
const root = resolve(dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '..').replace(/%20/g, ' ');
const server = await preview({ root, configFile: resolve(root, 'vite.config.ts'), logLevel: 'error', build: { outDir: arg.dir ?? 'dist' }, preview: { port: 21000 + Math.floor(Math.random() * 9000) } });
const base = server.resolvedUrls.local[0].replace(/\/$/, ''), browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const page = await (await browser.newContext({ viewport: { width: 1366, height: 768 } })).newPage(), cdp = await page.context().newCDPSession(page); await cdp.send('Network.enable');
const url = new Map(), got = []; cdp.on('Network.requestWillBeSent', (e) => url.set(e.requestId, e.request.url)); cdp.on('Network.loadingFinished', (e) => got.push([url.get(e.requestId) ?? '?', e.encodedDataLength]));
const bad = []; page.on('response', (r) => { if (r.status() >= 400) bad.push(`${r.status()} ${r.url().replace(base, '')}`); }); page.on('pageerror', (e) => bad.push(String(e).slice(0, 200)));
const t0 = Date.now(); await page.goto(`${base}/index.html?test&quality=${arg.quality ?? 'medium'}`, { waitUntil: 'commit' }); const ready = await page.waitForFunction(() => window.__ready, null, { timeout: 90000 }).then((x) => x.jsonValue()).catch((e) => String(e).split('\n')[0]);
const sum = () => got.reduce((s, x) => s + x[1], 0) / 1e6, first = sum(), ms = Date.now() - t0; await page.evaluate(() => window.__ui?.begin()); await page.waitForTimeout(Number(arg.seconds ?? 30) * 1000);
const by = {}; for (const [u, n] of got) { const p = u.replace(base, '').replace(/\?.*/, ''), k = p.startsWith('/assets/') ? (p.split('/').length > 3 ? p.split('/').slice(0, 3).join('/') : '/assets (code)') : p; (by[k] ??= [0, 0])[0] += n; by[k][1]++; }
console.log(JSON.stringify({ ready, readyMs: ms, untilReadyMB: +first.toFixed(1), totalMB: +sum().toFixed(1), requests: got.length, problems: bad.slice(0, 8) }));
for (const [k, [n, c]] of Object.entries(by).sort((x, y) => y[1][0] - x[1][0])) console.log(`${(n / 1e6).toFixed(2).padStart(7)} MB ${String(c).padStart(4)}  ${k}`);
console.log('largest:'); for (const [u, n] of got.sort((x, y) => y[1] - x[1]).slice(0, 14)) console.log(`${(n / 1e6).toFixed(2).padStart(7)} MB  ${u.replace(base, '')}`);
await browser.close(); await new Promise((r) => server.httpServer.close(r)); process.exit(0);
