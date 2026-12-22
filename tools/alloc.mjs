#!/usr/bin/env node
// Who makes garbage while the game runs? Every byte that is thrown away has to be collected, and collecting costs a slow computer a frame now and then.
//   node tools/alloc.mjs [seconds=8] [--query "quality=medium"] [--stand]      without --stand the figure runs in a circle
// Prints kilobytes per frame and the functions that allocate most (own allocations, sampled every 4 kB).
import { createServer } from 'vite'; import { chromium } from 'playwright-core'; import { resolve } from 'node:path';
process.on('uncaughtException', (e) => { if (e.code === 'EBUSY' || e.code === 'ENOENT') return; console.error(e); process.exit(1); });
const argv = process.argv.slice(2), qi = argv.indexOf('--query'), query = qi >= 0 ? argv.splice(qi, 2)[1] : 'quality=medium', stand = argv.includes('--stand'), seconds = Number(argv.find((a) => /^\d+$/.test(a)) ?? 8), root = process.cwd();
const server = await (await createServer({ root, configFile: resolve(root, 'vite.config.ts'), cacheDir: resolve(root, `.cache/vite/${process.pid}`), logLevel: 'error', server: { port: 20000 + Math.floor(Math.random() * 30000), hmr: false, watch: null } })).listen();
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] }), page = await (await browser.newContext({ viewport: { width: 1280, height: 720 } })).newPage();
await page.goto(`http://localhost:${server.config.server.port}/index.html?test&${query}`, { waitUntil: 'commit' }); await page.waitForFunction(() => window.__ready, null, { timeout: 90000 });
await page.evaluate((stand) => { window.__ui.begin?.(); const g = window.__game.campus; if (!stand) { g.input.press('KeyW', true); g.input.press('ShiftLeft', true); setInterval(() => { g.player.yaw += 0.03; }, 50); } window.__n = 0; const f = () => { window.__n++; requestAnimationFrame(f); }; f(); }, stand); await page.waitForTimeout(12000);
const cdp = await page.context().newCDPSession(page); await cdp.send('HeapProfiler.enable'); await cdp.send('HeapProfiler.collectGarbage'); const n0 = await page.evaluate(() => window.__n);
await cdp.send('HeapProfiler.startSampling', { samplingInterval: 4096, includeObjectsCollectedByMajorGC: true, includeObjectsCollectedByMinorGC: true }); await page.waitForTimeout(seconds * 1000);
const { profile } = await cdp.send('HeapProfiler.stopSampling'), frames = (await page.evaluate(() => window.__n)) - n0, by = new Map(); let total = 0;
const walk = (n, up) => { const c = n.callFrame, file = c.url.replace(/^.*?\/(src|node_modules|\.cache)\//, '$1/').replace(/\?.*$/, ''), key = c.url ? `${c.functionName || '(anonymous)'}  ${file}:${c.lineNumber + 1}` : `${c.functionName || '(native)'}  ← ${up}`; if (n.selfSize) { by.set(key, (by.get(key) ?? 0) + n.selfSize); total += n.selfSize; } for (const k of n.children) walk(k, c.url ? `${c.functionName || '(anonymous)'} ${file}:${c.lineNumber + 1}` : up); }; walk(profile.head, '');
console.log(`${query}: ${(total / frames / 1024).toFixed(1)} kB a frame, ${(total / 1048576 / seconds).toFixed(2)} MB a second, ${frames} frames`); for (const [k, v] of [...by].sort((a, b) => b[1] - a[1]).slice(0, 28)) console.log(`${(v / frames / 1024).toFixed(2).padStart(8)} kB  ${k}`);
await browser.close(); await server.close(); process.exit(0);
