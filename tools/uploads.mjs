#!/usr/bin/env node
// What the game sends to the graphics card, when, how long the call takes and who asked for it. Large pieces after the start are felt as a hitch.
//   node tools/uploads.mjs [--query "quality=medium"] [--over 0.5] [--walk 12] [--slow 1] [--profile 2] [--wait 3] [--bare]
// --bare        leave the drawing calls alone: only frames and the profile, without the cost of watching
// --wait S      seconds on the first page before "start"
// --profile S   which functions took the time in the first S seconds after the start
// --over MB   only pieces above this size        --walk S   seconds to run across the Quad after the start        --slow N   CPU slowdown, as a stand-in for a laptop
import { createServer } from 'vite'; import { chromium } from 'playwright-core'; import { resolve } from 'node:path';
const arg = {}, argv = process.argv.slice(2); for (let i = 0; i < argv.length; i++) if (argv[i].startsWith('--')) { const n = argv[i + 1]; arg[argv[i].slice(2)] = n === undefined || n.startsWith('--') ? true : (i++, n); }
const root = process.cwd(), server = await (await createServer({ root, configFile: resolve(root, 'vite.config.ts'), cacheDir: resolve(root, `.cache/vite/${process.pid}`), logLevel: 'error', server: { port: 21000 + Math.floor(Math.random() * 9000), hmr: false, watch: null } })).listen(), base = server.resolvedUrls.local[0].replace(/\/$/, '');
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] }), page = await (await browser.newContext({ viewport: { width: 1280, height: 720 } })).newPage();
await page.addInitScript((bare) => {
  const P = WebGL2RenderingContext.prototype, L = (window.__up = []), frames = (window.__fr = []); let last = 0; const tick = (t) => { if (last) frames.push([t, t - last]); last = t; requestAnimationFrame(tick); }; requestAnimationFrame(tick); if (bare) return;
  for (const n of ['bufferData', 'bufferSubData', 'texImage2D', 'texSubImage2D', 'texImage3D', 'texSubImage3D', 'compressedTexImage2D', 'compressedTexSubImage2D', 'compressedTexImage3D', 'compressedTexSubImage3D', 'texStorage2D', 'texStorage3D', 'generateMipmap']) {
    const o = P[n]; if (!o) continue;
    P[n] = function (...a) { const t = performance.now(), r = o.apply(this, a), d = performance.now() - t, data = a.find((x) => ArrayBuffer.isView(x) || x instanceof ArrayBuffer), size = data?.byteLength ?? 0, px = { texSubImage2D: a[4] * a[5], texSubImage3D: a[5] * a[6] * a[7] }[n], bytes = n === 'bufferData' && typeof a[1] === 'number' ? a[1] : n === 'bufferSubData' && a[4] ? a[4] * (data?.BYTES_PER_ELEMENT ?? 1) : px ? Math.min(size, px * 16) : size; if (bytes > 65536 || d > 2) L.push({ n, t, d, bytes, args: a.filter((x) => typeof x === 'number').slice(0, 9).join(','), who: (new Error().stack ?? '').split('\n').slice(2).filter((s) => !/three\.module|three\.core|deps\/three/.test(s)).slice(0, 4).map((s) => s.trim().replace(/^at /, '').replace(/https?:\/\/[^/]+/, '')).join(' < ') }); return r; };
  }
}, !!arg.bare);
await page.goto(`${base}/index.html?test&${arg.query ?? 'quality=medium'}`, { waitUntil: 'commit' }); await page.waitForFunction(() => window.__ready, null, { timeout: 170000, polling: 20 });
await page.waitForTimeout(1000 * (arg.wait ?? 3)); // somebody reads the first page
const cdp = await page.context().newCDPSession(page); if (arg.profile) { await cdp.send('Profiler.enable'); await cdp.send('Profiler.setSamplingInterval', { interval: 250 }); await cdp.send('Profiler.start'); }
const ready = await page.evaluate(() => performance.now()); if (arg.slow) await cdp.send('Emulation.setCPUThrottlingRate', { rate: +arg.slow });
await page.evaluate(() => { window.__ui.begin(); window.__game.campus.input.press('KeyW', true); window.__game.campus.input.press('ShiftLeft', true); }); if (arg.profile) {
  await page.waitForTimeout(1000 * arg.profile); const { profile: p } = await cdp.send('Profiler.stop'), own = new Map(), all = new Map(), by = new Map(p.nodes.map((n) => [n.id, n])), up = new Map(); for (const n of p.nodes) for (const c of n.children ?? []) up.set(c, n.id);
  const name = (n) => `${n.callFrame.functionName || '(anonymous)'} ${n.callFrame.url.replace(/^https?:\/\/[^/]+/, '').replace(/\?.*/, '')}:${n.callFrame.lineNumber + 1}`; p.samples.forEach((id, i) => { const d = (p.timeDeltas[i + 1] ?? 0) / 1000, seen = new Set(); own.set(name(by.get(id)), (own.get(name(by.get(id))) ?? 0) + d); for (let k = id; k; k = up.get(k)) { const m = name(by.get(k)); if (!seen.has(m)) { seen.add(m); all.set(m, (all.get(m) ?? 0) + d); } } });
  const top = (m, n) => [...m].sort((a, b) => b[1] - a[1]).slice(0, n).map(([k, v]) => `${v.toFixed(1).padStart(8)} ms  ${k}`).join('\n'); console.log(`own time, first ${arg.profile} s\n${top(own, 24)}\nwith everything they call\n${top(all, 46)}`);
}
await page.waitForTimeout(1000 * (arg.walk ?? 12));
const { L, F } = await page.evaluate(() => ({ L: window.__up, F: window.__fr })), min = (arg.over ?? 0.5) * 1048576, after = L.filter((e) => e.t > ready);
console.log(`ready after ${(ready / 1000).toFixed(1)} s; before it ${(L.filter((e) => e.t <= ready).reduce((s, e) => s + e.bytes, 0) / 1048576).toFixed(0)} MB sent, after it ${(after.reduce((s, e) => s + e.bytes, 0) / 1048576).toFixed(1)} MB in ${after.length} calls, longest call ${Math.max(0, ...after.map((e) => e.d)).toFixed(1)} ms`);
for (const e of after.filter((e) => e.bytes > min || e.d > 4).slice(0, 60)) console.log(`${((e.t - ready) / 1000).toFixed(2).padStart(6)} s  ${(e.bytes / 1048576).toFixed(2).padStart(6)} MB  ${e.d.toFixed(1).padStart(6)} ms  ${e.n}(${e.args})  ${e.who.slice(0, 260)}`);
console.log('longest frames after ready:', F.filter((f) => f[0] > ready).sort((a, b) => b[1] - a[1]).slice(0, 12).map((f) => `${f[1].toFixed(0)} ms at ${((f[0] - ready) / 1000).toFixed(2)} s`).join(', '));
await browser.close(); await server.close(); process.exit(0);
