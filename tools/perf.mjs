#!/usr/bin/env node
// What a frame of the assembled campus costs, place by place, and what every part of it costs.
//
//   node tools/perf.mjs                                  medium, all viewpoints of dev/views.ts, one line each
//   node tools/perf.mjs --quality low --views quad,cox   some of them at another quality
//   node tools/perf.mjs --parts quad                     hides one part after the other and prints the difference
//   node tools/perf.mjs --walk [--from 0 --to 800]       flies along the main walks at running speed and lists every hitch with its cause
//   --size 1280x720   --sky "15,partly,autumn"           defaults
//   --skip crowd,props                                  leaves modules out
//
// Needs a machine with a discrete GPU to be comparable with the numbers in docs/ARCHITECTURE.md: at most 1.4 ms GPU and 4 ms JS at medium on
// the RTX 4090 used for development, assumed to be 20 to 25 times faster than the graphics unit of an ordinary laptop. Every value is the best of three samples,
// because other programs disturb the measurement only in one direction.
import { createServer } from 'vite';
import { chromium } from 'playwright-core';
import { existsSync, mkdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';

// Another agent may be writing an asset at this very moment: that file fails once, the tool goes on.
process.on('uncaughtException', (e) => { if (e.code === 'EBUSY' || e.code === 'ENOENT') { console.log(`busy: ${e.path}`); return; } console.error(e); process.exit(1); });
const arg = {}, argv = process.argv.slice(2); for (let i = 0; i < argv.length; i++) if (argv[i].startsWith('--')) { const n = argv[i + 1]; arg[argv[i].slice(2)] = n === undefined || n.startsWith('--') ? true : (i++, n); }
const root = resolve(dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '..').replace(/%20/g, ' '), [w, h] = String(arg.size || '1280x720').split('x').map(Number), quality = arg.quality || 'medium', [hour, weather, season] = String(arg.sky || '15,partly,autumn').split(',');
const cacheDir = resolve(root, `.cache/vite/${process.pid}`), lock = resolve(root, '.cache/perf.lock');
const server = await (await createServer({ root, configFile: resolve(root, 'vite.config.ts'), cacheDir, logLevel: 'error', server: { port: 20000 + Math.floor(Math.random() * 30000), hmr: false, watch: null } })).listen(), base = server.resolvedUrls.local[0].replace(/\/$/, '');
for (let i = 0; i < 240 && existsSync(lock) && Date.now() - statSync(lock).mtimeMs < 90e3; i++) await new Promise((r) => setTimeout(r, 500));
mkdirSync(dirname(lock), { recursive: true }); writeFileSync(lock, String(process.pid)); const keep = setInterval(() => writeFileSync(lock, String(process.pid)), 15e3); keep.unref();
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--disable-frame-rate-limit', '--disable-gpu-vsync', '--enable-precise-memory-info', '--force-color-profile=srgb'] }); let code = 0;
try {
  const page = await (await browser.newContext({ viewport: { width: w, height: h } })).newPage(); const said = new Set(); page.on('pageerror', (e) => { const t = e.message.slice(0, 300); if (!said.has(t)) { said.add(t); console.log('pageerror', t); } });
  if (arg.walk) await page.addInitScript(() => { const P = WebGL2RenderingContext.prototype, S = (window.__gl = {}); for (const n of Object.getOwnPropertyNames(P)) { if (!/^(buffer|tex|compressedTex|copyTex|copyBuf|link|compile|getProgram|getUniform|getActive|getAttrib|draw|readPixels|clientWait|getBufferSub|generateMip|blit|clear$|useProgram|bindFramebuffer|checkFrame|invalidate|flush|finish|getQuery|fenceSync|deleteB|deleteT)/.test(n)) continue; const d = Object.getOwnPropertyDescriptor(P, n); if (typeof d.value !== 'function') continue; const o = d.value; P[n] = function (...a) { const t = performance.now(), r = o.apply(this, a), q = performance.now() - t; if (q > 0.6) S[n] = (S[n] ?? 0) + q; return r; }; } });
  await page.goto(`${base}/dev/world.html?quality=${quality}&hour=${hour}&weather=${weather}&season=${season}&skip=${arg.skip ?? ''}`, { waitUntil: 'commit' }); await page.waitForFunction(() => window.__ready, null, { timeout: 90000 });
  const failed = await page.evaluate(() => window.__campus.failed); if (Object.keys(failed).length) console.log('missing parts:', JSON.stringify(failed).slice(0, 600));
  await page.evaluate(() => {
    /** Best of three short samples: noise from other programs only ever adds time. */
    window.__best = async (ms = 700) => { const o = []; for (let i = 0; i < 3; i++) o.push(await window.__perf.sample(ms)); o.sort((a, b) => (a.gpuMs?.p50 ?? 0) - (b.gpuMs?.p50 ?? 0)); const s = o[0]; return { gpu: s.gpuMs?.p50 ?? 0, gpu95: s.gpuMs?.p95 ?? 0, cpu: Math.min(...o.map((v) => v.cpuMs.p50)), cpu95: Math.min(...o.map((v) => v.cpuMs.p95)), draws: s.draws, tris: s.tris }; };
    window.__go = async (v) => { window.__view(v.x, v.z, v.h ?? 1.65, v.yaw, v.pitch ?? 2, v.fov ?? 55); await new Promise((r) => setTimeout(r, 1500)); };
  });
  const views = await page.evaluate(() => window.__views), f = (v, n = 2) => v.toFixed(n).padStart(7);
  if (arg.parts) {
    const name = arg.parts === true ? 'quad' : arg.parts; await page.evaluate(async (v) => window.__go(v), views[name]);
    const rows = await page.evaluate(async () => {
      const c = window.__campus, all = await window.__best(900), out = [['everything', all.gpu, all.cpu, all.draws, all.tris]], scene = c.engine.scene;
      const own = new Map(); scene.children.forEach((o, i) => own.set(o, o.name || `${o.type} ${i}`));
      for (const [o, n] of own) { if (!o.visible || o.isLight || o.isCamera) continue; o.visible = false; const s = await window.__best(500); o.visible = true; out.push([n, all.gpu - s.gpu, all.cpu - s.cpu, all.draws - s.draws, all.tris - s.tris]); }
      const t = {}; for (const [k, s] of Object.entries(c.systems)) { const u = s.update.bind(s); const a = []; s.update = (dt) => { const q = performance.now(); u(dt); a.push(performance.now() - q); }; t[k] = a; } await new Promise((r) => setTimeout(r, 1500));
      return { out, js: Object.entries(t).map(([k, a]) => { a.sort((x, y) => x - y); return [k, a[a.length >> 1], a[Math.floor(a.length * 0.95)]]; }) };
    });
    console.log(`${name}, ${quality}, ${w}x${h}: what disappears with each part\n  GPU ms  JS ms   draws      tris  part`); for (const [n, g, c, d, t] of rows.out) console.log(`${f(g, 3)}${f(c)}${String(d).padStart(8)}${String(t).padStart(10)}  ${n}`);
    console.log('\nJS of the systems, ms: median, 95 %'); for (const [k, a, b] of rows.js) console.log(`${f(a, 3)}${f(b, 3)}  ${k}`);
  } else if (arg.walk) {
    const r = await page.evaluate(async ([from, to]) => {
      const c = window.__campus, spent = {}, info = c.engine.renderer.info, count = () => [info.programs.length, info.memory.textures, info.memory.geometries], wrap = (o, k, n) => { const u = o[k].bind(o); o[k] = (...a) => { const q = performance.now(), r = u(...a); spent[n] = (spent[n] ?? 0) + performance.now() - q; return r; }; };
      for (const x of c.engine.systems) wrap(x, 'update', x.name); wrap(c.engine.post, 'render', 'drawing'); let had = count();
      const nav = await c.engine.assets.json('world/nav.json'), stops = [[-60, 30], [60, -60], [18, -185], [30, -316], [115, -418], [228, -338], [250, -262], [260, -50], [232, 100], [227, 173], [12, 236], [-100, 244], [-235, 148], [-230, 65], [-150, 2], [-60, 30]];
      const near = (x, z) => { let b = 0, d = 1e9; nav.nodes.forEach((n, i) => { const q = (n[0] - x) ** 2 + (n[1] - z) ** 2; if (q < d) { d = q; b = i; } }); return b; }, adj = nav.nodes.map(() => []); for (const [i, j, l] of nav.edges) { adj[i].push([j, l]); adj[j].push([i, l]); }
      const path = []; for (let s = 0; s + 1 < stops.length; s++) { const a = near(...stops[s]), b = near(...stops[s + 1]), D = new Float64Array(nav.nodes.length).fill(1e9), P = new Int32Array(nav.nodes.length).fill(-1), open = [[0, a]]; D[a] = 0; while (open.length) { let k = 0; for (let i = 1; i < open.length; i++) if (open[i][0] < open[k][0]) k = i; const [d, i] = open.splice(k, 1)[0]; if (d > D[i]) continue; if (i === b) break; for (const [j, l] of adj[i]) { const len = Math.hypot(nav.nodes[i][0] - nav.nodes[j][0], nav.nodes[i][1] - nav.nodes[j][1]); if (d + len < D[j]) { D[j] = d + len; P[j] = i; open.push([d + len, j]); } } } const seg = []; for (let i = b; i >= 0; i = P[i]) seg.push(nav.nodes[i]); path.push(...seg.reverse()); }
      let total = 0; const cum = path.map((p, i) => (total += i ? Math.hypot(p[0] - path[i - 1][0], p[1] - path[i - 1][1]) : 0)); const cam = c.engine.camera, hitches = [], times = [], speed = 14; let heap = performance.memory.usedJSHeapSize, made = 0, swept = 0; let s = from, k = 1, last = 0, yaw = 0, worst = 0; to = Math.min(to, total);
      await new Promise((done) => { let first = true; c.engine.onFrame(() => { const now = performance.now(); if (first) { first = false; last = now; return; } const dt = now - last; last = now; if (s >= to) { done(); return; } times.push(dt); s += (speed * Math.min(dt, 100)) / 1000; while (k + 1 < cum.length && cum[k] < s) k++; const a = path[k - 1], b = path[k], l = cum[k] - cum[k - 1] || 1, t = Math.min(1, Math.max(0, (s - cum[k - 1]) / l)), x = a[0] + (b[0] - a[0]) * t, z = a[1] + (b[1] - a[1]) * t, want = Math.atan2(b[0] - a[0], -(b[1] - a[1])); yaw += Math.atan2(Math.sin(want - yaw), Math.cos(want - yaw)) * Math.min(1, dt / 350); const y = c.world.floorHeight(x, z, c.world.groundHeight(x, z) + 1.2) + 1.7; cam.position.set(x, y, z); cam.lookAt(x + Math.sin(yaw), y, z - Math.cos(yaw)); c.engine.focus.set(x, y - 1.7, z); c.engine.ctx.player.position.set(x, y - 1.7, z); const n = count(); if (dt > 24) hitches.push([Math.round(s), Math.round(x), Math.round(z), Math.round(dt), +c.engine.probe.lastCpuMs.toFixed(1), Object.entries(spent).filter((e) => e[1] > 3).sort((a, b) => b[1] - a[1]).map((e) => `${e[0]} ${e[1].toFixed(0)}`).join(', ') + '  [' + Object.entries(window.__gl).filter((e) => e[1] > 1.5).sort((a, b) => b[1] - a[1]).map((e) => `${e[0]} ${e[1].toFixed(0)}`).join(', ') + ']' + (heap - performance.memory.usedJSHeapSize > 4e6 ? `  garbage ${Math.round((heap - performance.memory.usedJSHeapSize) / 1e6)} MB` : '') + ['programs', 'textures', 'geometries'].map((t, i) => (n[i] > had[i] ? `  +${n[i] - had[i]} ${t}` : '')).join('')]); had = n; worst = Math.max(worst, dt); for (const q in spent) spent[q] = 0; for (const q in window.__gl) window.__gl[q] = 0; { const m = performance.memory.usedJSHeapSize; if (m > heap) made += m - heap; else swept++; heap = m; } }); });
      times.sort((a, b) => a - b); return { metres: Math.round(to - from), seconds: +(times.reduce((a, b) => a + b, 0) / 1000).toFixed(1), median: times[times.length >> 1], p99: times[Math.floor(times.length * 0.99)], worst, hitches, made: made / 1e6, swept };
    }, [Number(arg.from ?? 0), Number(arg.to ?? 1e9)]);
    console.log(`${quality}: ${r.metres} m in ${r.seconds} s at 14 m/s (twice a sprint); frame median ${r.median.toFixed(2)} ms, 99 % ${r.p99.toFixed(2)} ms, worst ${r.worst.toFixed(0)} ms; ${(r.made / r.seconds).toFixed(1)} MB of garbage a second, collected ${r.swept} times`); console.log(`${r.hitches.length} frames over 24 ms (metre of the walk, x, z, ms between frames, ms of our own JS, systems over 3 ms, new things on the card):`); for (const q of r.hitches.slice(0, 60)) console.log('  ', q.join('  '));
  } else {
    const list = arg.views && arg.views !== true ? String(arg.views).split(',') : Object.keys(views).filter((k) => k !== 'top');
    console.log(`${quality}, ${w}x${h}, ${hour}:00 ${weather} ${season}\n    GPU   95 %     JS   95 %   draws      tris  view`); for (const k of list) { await page.evaluate(async (v) => window.__go(v), views[k]); const s = await page.evaluate(() => window.__best()); console.log(`${f(s.gpu)}${f(s.gpu95)}${f(s.cpu)}${f(s.cpu95)}${String(s.draws).padStart(8)}${String(s.tris).padStart(10)}  ${k}${s.gpu > 1.4 || s.cpu > 4 ? '   OVER BUDGET' : ''}`); }
  }
} catch (e) { console.log('failed:', e.message); code = 1; }
await browser.close(); await server.close(); rmSync(lock, { force: true }); rmSync(cacheDir, { recursive: true, force: true }); process.exit(code);
