#!/usr/bin/env node
// What every material of the picture costs: draws, triangles and time on the graphics card, for the picture itself and for the shadow maps.
// One material a frame is timed, turn by turn, so the figures are true costs and not differences between two noisy frames.
//
//   node tools/cost.mjs [--quality low] [--views quad,cox] [--size 1280x720] [--sky 15,partly,autumn] [--rounds 24] [--query light]
//
// µs are those of the RTX 4090 used for development. A phone or an old laptop needs 100 to 150 times as long, an ordinary laptop 20 to 25 times.
import { createServer } from 'vite';
import { chromium } from 'playwright-core';
import { dirname, resolve } from 'node:path';

const arg = {}, argv = process.argv.slice(2); for (let i = 0; i < argv.length; i++) if (argv[i].startsWith('--')) { const n = argv[i + 1]; arg[argv[i].slice(2)] = n === undefined || n.startsWith('--') ? true : (i++, n); }
process.on('uncaughtException', (e) => { if (e.code === 'EBUSY' || e.code === 'ENOENT') { console.log(`busy: ${e.path}`); return; } console.error(e); process.exit(1); });
const root = resolve(dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '..').replace(/%20/g, ' '), quality = arg.quality || 'low', [W, H] = String(arg.size || '1280x720').split('x').map(Number), [hour, weather, season] = String(arg.sky || '15,partly,autumn').split(',');
const server = await (await createServer({ root, configFile: resolve(root, 'vite.config.ts'), cacheDir: resolve(root, `.cache/vite/${process.pid}`), logLevel: 'error', server: { port: 20000 + Math.floor(Math.random() * 30000), hmr: false, watch: null } })).listen(), base = server.resolvedUrls.local[0].replace(/\/$/, '');
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--disable-frame-rate-limit', '--disable-gpu-vsync'] }), page = await (await browser.newContext({ viewport: { width: W, height: H } })).newPage(); page.on('pageerror', (e) => console.log('pageerror', e.message.slice(0, 200)));
await page.goto(`${base}/dev/world.html?quality=${quality}&hour=${hour}&weather=${weather}&season=${season}&skip=${arg.skip ?? ''}${arg.query ? `&${arg.query}` : ''}`, { waitUntil: 'commit' }); await page.waitForFunction(() => window.__ready, null, { timeout: 120000 });
for (const v of String(arg.views || 'quad,cox').split(',')) {
  const r = await page.evaluate(async ([k, rounds]) => {
    const w = window.__views[k]; window.__view(w.x, w.z, w.h ?? 1.65, w.yaw, w.pitch ?? 2, w.fov ?? 55); await window.__settled(); await new Promise((f) => setTimeout(f, 1500));
    const e = window.__campus.engine, R = e.renderer, gl = R.getContext(), T = gl.getExtension('EXT_disjoint_timer_query_webgl2'); e.probe.ext = null; // only one clock can run at a time
    const own = R.renderBufferDirect, rows = new Map(), list = [], open = []; let turn = -1, frame = -1, shadow = false;
    const sm = R.shadowMap.render; R.shadowMap.render = function (...a) { shadow = true; try { sm.apply(this, a); } finally { shadow = false; } };
    R.renderBufferDirect = function (cam, scene, geo, mat, obj, group) {
      const f = e.ctx.time.frame; if (f !== frame) { frame = f; turn++; for (const o of rows.values()) o.seen = 0; }
      const key = `${shadow ? 'S ' : '  '}${mat.name || obj.name || mat.type}`; let o = rows.get(key); if (!o) { o = { key, draws: 0, tris: 0, frames: 0, last: -1, t: new Map() }; rows.set(key, o); list.push(o); }
      if (o.last !== f) { o.last = f; o.frames++; } o.draws++; const t0 = R.info.render.triangles, mine = list[turn % list.length] === o; let q = null; if (mine) { q = gl.createQuery(); gl.beginQuery(T.TIME_ELAPSED_EXT, q); }
      own.call(this, cam, scene, geo, mat, obj, group); if (q) { gl.endQuery(T.TIME_ELAPSED_EXT); open.push([o, f, q]); } o.tris += R.info.render.triangles - t0;
      for (let i = 0; i < 4 && open.length > 200; i++) read();
    };
    const read = () => { const [o, f, q] = open[0]; if (!gl.getQueryParameter(q, gl.QUERY_RESULT_AVAILABLE)) return false; open.shift(); o.t.set(f, (o.t.get(f) ?? 0) + gl.getQueryParameter(q, gl.QUERY_RESULT) / 1000); gl.deleteQuery(q); return true; };
    const f0 = e.ctx.time.frame; await new Promise((ok) => { const f = () => { while (open.length && read()); if (list.length && turn >= rounds * list.length) ok(); else setTimeout(f, 4); }; f(); }); const n = e.ctx.time.frame - f0;
    R.renderBufferDirect = own; R.shadowMap.render = sm; const end = performance.now(); while (open.length && performance.now() - end < 2000) if (!read()) await new Promise((f) => setTimeout(f, 5));
    return list.map((o) => { const t = [...o.t.values()].sort((a, b) => a - b); return { key: o.key, draws: o.draws / n, tris: o.tris / n, us: t.length ? (t[t.length >> 2] * o.frames) / n : 0 }; });
  }, [v, Number(arg.rounds || 24)]);
  const sum = (f, s) => r.filter(f).reduce((a, o) => a + o[s], 0), S = (o) => o.key.startsWith('S '); r.sort((a, b) => b.us - a.us); console.log(`\n${v}, ${quality}, ${W}x${H}, ${hour}:00 ${weather} ${season}\n      µs   draws       tris  material (S: into a shadow map)`); for (const o of r) if (o.us > 0.5 || o.tris > 500) console.log(`${o.us.toFixed(1).padStart(8)}${o.draws.toFixed(2).padStart(8)}${Math.round(o.tris).toString().padStart(11)}  ${o.key}`);
  console.log(`${sum(() => true, 'us').toFixed(0).padStart(8)}${sum(() => true, 'draws').toFixed(1).padStart(8)}${Math.round(sum(() => true, 'tris')).toString().padStart(11)}  all; shadow maps ${sum(S, 'us').toFixed(0)} µs, ${Math.round(sum(S, 'tris'))} triangles`);
}
await browser.close(); await server.close(); process.exit(0);
