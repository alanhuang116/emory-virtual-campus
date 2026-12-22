#!/usr/bin/env node
// Plays the real game on an imitation of an ordinary laptop and says how smooth it was.
//
//   node tools/laptop.mjs --profile                      which functions the main thread spends its time in
//   node tools/laptop.mjs [--cpu 3] [--gpu 22] [--seconds 40] [--quality auto|medium|low] [--sky 11.9,partly,autumn] [--url https://…]   default: the sources
//
// Processor: Chrome slows the page down by --cpu. Graphics: after every frame a second WebGL context keeps the graphics unit busy for (gpu - 1) times as long as the frame
// itself took, and the game's own clock for the graphics unit shows the longer time. So the game sees a machine that is --gpu times slower, can react to it (resolution, quality),
// and its reaction really makes the frames shorter. The frame's own time is the cheapest of the last 24: other programs on the same graphics unit only add to it. What this cannot show: slow memory, a shared one of 8 GB, a hot case. A visitor runs along the main walks, looking ahead.
import { createServer } from 'vite'; import { chromium } from 'playwright-core'; import { existsSync, mkdirSync, rmSync, statSync, writeFileSync } from 'node:fs'; import { dirname, resolve } from 'node:path';
process.on('uncaughtException', (e) => { if (e.code === 'EBUSY' || e.code === 'ENOENT') { console.log(`busy: ${e.path}`); return; } console.error(e); process.exit(1); });
const arg = {}, argv = process.argv.slice(2); for (let i = 0; i < argv.length; i++) if (argv[i].startsWith('--')) { const n = argv[i + 1]; arg[argv[i].slice(2)] = n === undefined || n.startsWith('--') ? true : (i++, n); }
const root = resolve(dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '..').replace(/%20/g, ' '), cpu = Number(arg.cpu ?? 3), gpu = Number(arg.gpu ?? 22), seconds = Number(arg.seconds ?? 40), quality = arg.quality ?? 'medium', [hour, weather, season] = String(arg.sky ?? '11.9,partly,autumn').split(','), lock = resolve(root, '.cache/perf.lock');
const server = arg.url ? null : await (await createServer({ root, configFile: resolve(root, 'vite.config.ts'), cacheDir: resolve(root, `.cache/vite/${process.pid}`), logLevel: 'error', server: { port: 20000 + Math.floor(Math.random() * 30000), hmr: false, watch: null } })).listen(), base = arg.url ?? server.resolvedUrls.local[0];
for (let i = 0; i < 240 && existsSync(lock) && Date.now() - statSync(lock).mtimeMs < 90e3; i++) await new Promise((r) => setTimeout(r, 500));
mkdirSync(dirname(lock), { recursive: true }); writeFileSync(lock, String(process.pid)); const keep = setInterval(() => writeFileSync(lock, String(process.pid)), 15e3); keep.unref();
/** Self time and time with everything below, per frame, by function. */
function report(p, frames) {
  const N = new Map(p.nodes.map((n) => [n.id, { ...n, self: 0 }])), dt = p.timeDeltas; p.samples.forEach((id, i) => { N.get(id).self += dt[i] / 1000; }); const name = (c) => `${c.functionName || '(anonymous)'}  ${c.url.replace(/^.*?\/(src|node_modules|assets)\//, '').replace(/\?.*$/, '')}:${c.lineNumber + 1}`;
  const self = new Map(), all = new Map(), walk = (n, seen) => { const k = name(n.callFrame), had = seen.has(k); seen.add(k); let t = n.self; for (const c of n.children ?? []) t += walk(N.get(c), seen); if (!had) { all.set(k, (all.get(k) ?? 0) + t); seen.delete(k); } self.set(k, (self.get(k) ?? 0) + n.self); return t; }; walk(N.get(p.nodes[0].id), new Set());
  const top = (m, n) => [...m].filter(([k]) => !/^\((idle|root)\)/.test(k)).sort((a, b) => b[1] - a[1]).slice(0, n).map(([k, t]) => `  ${(t / frames).toFixed(3).padStart(8)}  ${k}`).join('\n'); console.log(`main thread, ms per frame over ${frames} frames\n own time\n${top(self, 45)}\n with everything below\n${top(all, 60)}`);
}
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--enable-precise-memory-info', '--force-color-profile=srgb', '--autoplay-policy=no-user-gesture-required'] }); let code = 0;
try {
  const page = await (await browser.newContext({ viewport: { width: 1366, height: 768 } })).newPage(), said = new Set(); page.on('pageerror', (e) => { const t = e.message.slice(0, 300); if (!said.has(t)) { said.add(t); console.log('pageerror', t); } });
  await page.addInitScript((K) => {
    const P = WebGL2RenderingContext.prototype, get = P.getQueryParameter, raf = window.requestAnimationFrame.bind(window), B = (window.__burn = { on: false, real: 1, last: [], spent: 0, k: K, perMs: 40 }); let g = null, prog, loc, tq, qs = [], last = -1;
    const start = () => {
      g = document.createElement('canvas').getContext('webgl2'); tq = g.getExtension('EXT_disjoint_timer_query_webgl2'); prog = g.createProgram();
      for (const [t, s] of [[g.VERTEX_SHADER, '#version 300 es\nvoid main(){gl_Position=vec4(vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.),0.,1.);}'], [g.FRAGMENT_SHADER, '#version 300 es\nprecision highp float;uniform int n;out vec4 o;void main(){vec4 a=gl_FragCoord.xyxy*.001;for(int i=0;i<n;i++)a=fract(a*1.37+a.yzwx*.71+.13);o=a;}']]) { const s0 = g.createShader(t); g.shaderSource(s0, s); g.compileShader(s0); g.attachShader(prog, s0); }
      g.linkProgram(prog); g.useProgram(prog); loc = g.getUniformLocation(prog, 'n'); const t = g.createTexture(); g.bindTexture(g.TEXTURE_2D, t); g.texStorage2D(g.TEXTURE_2D, 1, g.RGBA8, 512, 512); g.bindFramebuffer(g.FRAMEBUFFER, g.createFramebuffer()); g.framebufferTexture2D(g.FRAMEBUFFER, g.COLOR_ATTACHMENT0, g.TEXTURE_2D, t, 0); g.viewport(0, 0, 512, 512);
    };
    const burn = () => { // pieces of at most 4 ms, their length corrected by what they really took
      if (!g) start(); while (qs.length && get.call(g, qs[0].q, g.QUERY_RESULT_AVAILABLE)) { const { q, n } = qs.shift(), ms = get.call(g, q, g.QUERY_RESULT) / 1e6; g.deleteQuery(q); if (ms > 0.05) B.perMs = Math.max(B.perMs * 0.999, n / ms); }
      if (K <= 1) return; let left = Math.min(400, B.real * (K - 1)); B.spent = left; while (left > 0.1) { const ms = Math.min(4, left), n = Math.max(1, Math.round(ms * B.perMs)); left -= ms; const q = qs.length < 60 ? g.createQuery() : null; if (q) g.beginQuery(tq.TIME_ELAPSED_EXT, q); g.uniform1i(loc, n); g.drawArrays(g.TRIANGLES, 0, 3); if (q) { g.endQuery(tq.TIME_ELAPSED_EXT); qs.push({ q, n }); } } g.flush();
    };
    P.getQueryParameter = function (q, p) { const v = get.call(this, q, p); if (this !== g && p === 0x8866 && B.on && v > 0) { B.last.push(v / 1e6); if (B.last.length > 24) B.last.shift(); B.real = Math.min(...B.last); return B.real * 1e6 * K; } return v; };
    window.requestAnimationFrame = (f) => raf((t) => { f(t); if (B.on && t !== last) { last = t; setTimeout(burn, 0); } });
  }, gpu);
  const t0 = Date.now(), cdp = await page.context().newCDPSession(page); await page.goto(`${base.replace(/\/?$/, '/')}?test&quality=${quality}`, { waitUntil: 'commit' }); if (cpu > 1) await cdp.send('Emulation.setCPUThrottlingRate', { rate: cpu });
  const ready = await page.waitForFunction(() => window.__ready, null, { timeout: 180000 }).then((x) => x.jsonValue()); console.log(`ready: ${ready} after ${((Date.now() - t0) / 1000).toFixed(1)} s with the processor ${cpu} times slower`);
  await page.evaluate(async ([h, w, s]) => { const G = window.__game; await G.setAvatar('f05'); window.__ui.begin(); G.sky.setTime?.(h); G.sky.setWeather?.(w); G.sky.setSeason?.(s); window.__burn.on = true; await new Promise((r) => setTimeout(r, 4000)); }, [Number(hour), weather, season]);
  await page.evaluate(async () => {
    const c = window.__game.campus, spent = {}, info = c.engine.renderer.info, S = (window.__run = { t: [], marks: [], stalls: [], done: false }), count = () => [info.programs.length, info.memory.textures, info.memory.geometries], wrap = (o, k, n) => { const u = o[k].bind(o); o[k] = (...a) => { const q = performance.now(), r = u(...a); spent[n] = (spent[n] ?? 0) + performance.now() - q; return r; }; };
    for (const x of c.engine.systems) wrap(x, 'update', x.name); wrap(c.engine.post, 'render', 'drawing');
    const nav = await c.engine.assets.json('world/nav.json'), stops = [[-60, 30], [60, -60], [18, -185], [30, -316], [115, -418], [228, -338], [250, -262], [260, -50], [232, 100], [227, 173], [12, 236], [-100, 244], [-235, 148], [-230, 65], [-150, 2], [-60, 30]];
    const near = (x, z) => { let b = 0, d = 1e9; nav.nodes.forEach((n, i) => { const q = (n[0] - x) ** 2 + (n[1] - z) ** 2; if (q < d) { d = q; b = i; } }); return b; }, adj = nav.nodes.map(() => []); for (const [i, j, l] of nav.edges) { adj[i].push([j, l]); adj[j].push([i, l]); }
    const path = []; for (let s = 0; s + 1 < stops.length; s++) { const a = near(...stops[s]), b = near(...stops[s + 1]), D = new Float64Array(nav.nodes.length).fill(1e9), Q = new Int32Array(nav.nodes.length).fill(-1), open = [[0, a]]; D[a] = 0; while (open.length) { let k = 0; for (let i = 1; i < open.length; i++) if (open[i][0] < open[k][0]) k = i; const [d, i] = open.splice(k, 1)[0]; if (i === b) break; if (d > D[i]) continue; for (const [j, l] of adj[i]) if (d + l < D[j]) { D[j] = d + l; Q[j] = i; open.push([d + l, j]); } } const way = []; for (let i = b; i >= 0; i = Q[i]) way.push(nav.nodes[i]); path.push(...way.reverse()); }
    const pl = c.player; pl.teleport(path[0][0], path[0][1], 40); let k = 1, last = 0, had = count(), stuck = 0, px = 0, pz = 0, sec = 0, prev = {};
    const wrapA = (a) => Math.atan2(Math.sin(a), Math.cos(a));
    const tick = (now) => {
      if (last) { const dt = now - last, n = count(), p = c.engine.ctx.player.position; S.t.push(dt); if (dt > 66) S.stalls.push([+(S.t.reduce((a, b) => a + b, 0) / 1000).toFixed(1), Math.round(dt), Math.round(p.x), Math.round(p.z), Object.entries(prev).sort((a, b) => b[1] - a[1]).slice(0, 4).map(([k, v]) => `${k} ${v.toFixed(0)}`).join(', '), n.map((v, i) => v - had[i]).join('/')]); had = n;
        sec += dt; if (sec > 5000) { sec = 0; S.marks.push([c.engine.tier, c.engine.scale, window.__burn.real * window.__burn.k, c.engine.probe.lastCpuMs]); }
        while (k + 1 < path.length && Math.hypot(path[k][0] - p.x, path[k][1] - p.z) < 5) k++; const want = Math.atan2(path[k][0] - p.x, -(path[k][1] - p.z)); pl.yaw = pl.yaw + wrapA(want - pl.yaw) * Math.min(1, dt / 350); stuck += dt; if (stuck > 1500) { if (Math.hypot(p.x - px, p.z - pz) < 1.5) { pl.teleport(path[k][0], path[k][1], (want * 180) / Math.PI); if (k + 1 < path.length) k++; } px = p.x; pz = p.z; stuck = 0; } }
      last = now; prev = { ...spent }; for (const q in spent) spent[q] = 0; if (!S.done) requestAnimationFrame(tick);
    }; requestAnimationFrame(tick);
  });
  if (arg.profile) { await cdp.send('Profiler.enable'); await cdp.send('Profiler.setSamplingInterval', { interval: 250 }); await cdp.send('Profiler.start'); }
  await page.keyboard.down('ShiftLeft'); await page.keyboard.down('KeyW'); await page.waitForTimeout(seconds * 1000); if (arg.profile) report((await cdp.send('Profiler.stop')).profile, await page.evaluate(() => window.__run.t.length)); await page.screenshot({ path: resolve(root, '.cache/shots/laptop.jpg'), type: 'jpeg', quality: 88, timeout: 60000 }).catch(() => {}); await page.keyboard.up('KeyW'); await page.keyboard.up('ShiftLeft');
  const r = await page.evaluate(() => { window.__run.done = true; return window.__run; }), T = r.t.slice(5), sorted = [...T].sort((a, b) => a - b), sum = T.reduce((a, b) => a + b, 0), q = (p) => sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * p))], share = (ms) => ((100 * T.filter((v) => v > ms).reduce((a, b) => a + b, 0)) / sum).toFixed(1);
  console.log(`processor ${cpu} times, graphics ${gpu} times slower, ${quality}: ${(1000 * T.length / sum).toFixed(0)} frames a second; median ${q(0.5).toFixed(0)} ms, 95 % ${q(0.95).toFixed(0)}, 99 % ${q(0.99).toFixed(0)}, worst ${q(1).toFixed(0)}; time spent in frames over 50 ms ${share(50)} %, over 100 ms ${share(100)} %`);
  console.log('every 5 s: quality, resolution, graphics ms, processor ms  ' + r.marks.map((m) => `${m[0]} ${m[1].toFixed(2)} ${m[2].toFixed(0)} ${m[3].toFixed(0)}`).join(' | ')); console.log(`${r.stalls.length} frames over 66 ms: second, ms, x, z, longest parts of that frame (ms), new programs/textures/geometries`); for (const s of r.stalls.slice(0, 40)) console.log('  ' + s.join('  '));
} catch (e) { console.log('failed:', e.message.slice(0, 600)); code = 1; }
await browser.close(); await server?.close(); rmSync(lock, { force: true }); process.exit(code);
