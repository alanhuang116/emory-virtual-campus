#!/usr/bin/env node
// Second visits: what comes over the line the first time, the second time, and whether the campus opens without any connection (public/sw.js, src/core/offline.ts).
// The two films have pages of their own that are not kept: the start page leads there and the pages lead back, and without a connection they are not offered.
//   node tools/again.mjs [--dist .cache/dist_b] [--quality low]
import { preview } from 'vite'; import { chromium } from 'playwright-core'; import { resolve } from 'node:path';
const arg = {}, argv = process.argv.slice(2); for (let i = 0; i < argv.length; i++) if (argv[i].startsWith('--')) { const n = argv[i + 1]; arg[argv[i].slice(2)] = n === undefined || n.startsWith('--') ? true : (i++, n); }
const root = process.cwd(), server = await preview({ root, configFile: resolve(root, 'vite.config.ts'), logLevel: 'error', build: { outDir: resolve(root, arg.dist || 'dist') }, preview: { port: 20000 + Math.floor(Math.random() * 30000) } }), base = server.resolvedUrls.local[0].replace(/\/$/, '');
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] }), ctx = await browser.newContext({ viewport: { width: 1366, height: 768 } }), fail = [];
const visit = async (name, keep) => {
  const page = await ctx.newPage(), bad = []; let bytes = 0, files = 0; page.on('pageerror', (e) => bad.push(String(e).slice(0, 200))); page.on('requestfailed', (r) => bad.push(`${r.url().replace(base, '')} ${r.failure()?.errorText}`));
  const cdp = await ctx.newCDPSession(page); await cdp.send('Network.enable'); if (name === 'no connection') await cdp.send('Network.emulateNetworkConditions', { offline: true, latency: 0, downloadThroughput: 0, uploadThroughput: 0 }); /* said here once more, or the page believes this session, which knows of nothing */ cdp.on('Network.loadingFinished', (e) => { if (e.encodedDataLength > 0) { bytes += e.encodedDataLength; files++; } });
  const t = Date.now(); await page.goto(`${base}/index.html?test&keep&quality=${arg.quality || 'low'}`, { waitUntil: 'commit' }); const ok = await page.waitForFunction(() => window.__ready, null, { timeout: 90000 }).then((h) => h.jsonValue()).catch((e) => String(e).slice(0, 120)); const ready = Date.now() - t; if (ok !== true) fail.push(`${name}: ${ok}`);
  await page.waitForTimeout(3000); const lost = await page.evaluate(() => JSON.stringify(window.__game?.campus?.failed ?? 'no campus')); console.log(`${name}: ${ok === true ? `ready after ${ready} ms` : ok}, ${(bytes / 1e6).toFixed(2)} MB over the line in ${files} files, parts missing ${lost}${bad.length ? `, faults: ${[...new Set(bad)].slice(0, 6).join(' | ')}` : ''}`);
  if (keep) {
    let last = -1, same = 0; const until = Date.now() + 90000; // the worker starts 15 s after the campus stands, and then takes one file after the other
    while (Date.now() < until && same < 3) { await page.waitForTimeout(2000); const n = await page.evaluate(async () => (await (await caches.open('campus')).keys()).length); same = n > 60 && n === last ? same + 1 : 0; last = n; }
    console.log(`  kept: ${await page.evaluate(async () => { const e = await navigator.storage.estimate(); return `${(await (await caches.open('campus')).keys()).length} files, ${(e.usage / 1e6).toFixed(1)} MB used of ${(e.quota / 1e9).toFixed(1)} GB`; })}`);
    if (same < 3) fail.push(`${name}: the store was not finished`);
  }
  const films = await page.evaluate(() => [...document.querySelectorAll('.start .film')].map((e) => !e.hidden)), online = name !== 'no connection'; if (films.length !== 2 || films.some((f) => f !== online)) fail.push(`${name}: films offered: ${films}`);
  if (name === 'second visit') for (const [dir, called] of [['year', 'A Year in One Day'], ['drone', 'Drone View']]) try {
    await page.reload({ waitUntil: 'commit' }); await page.click(`.start .film[href$="/${dir}/"]`, { timeout: 30000 }); await page.waitForURL(`**/${dir}/`, { timeout: 15000 }); const title = await page.title(), worker = await page.evaluate(() => !!navigator.serviceWorker?.controller); if (!title.startsWith(called)) fail.push(`the film: “${title}”`);
    await page.locator('a[href="../"]:visible').first().click({ timeout: 15000 }); await page.waitForSelector('.em-ui[data-screen=start] .start .go', { timeout: 30000 }); console.log(`  the film and back: “${title}”${worker ? ', past the worker' : ''}, then ${page.url().replace(base, '')}`);
  } catch (e) { fail.push(`the film and back: ${String(e).split('\n')[0]}`); }
  await page.close();
};
await visit('first visit', true); await visit('second visit', false); await ctx.setOffline(true); await new Promise((r) => server.httpServer.close(r)); server.httpServer.closeAllConnections?.(); await visit('no connection', false);
if (fail.length) { console.log('FAILED', fail); process.exitCode = 1; } await browser.close(); process.exit(process.exitCode ?? 0);
