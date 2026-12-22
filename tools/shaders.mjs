#!/usr/bin/env node
// Which shader programs the game links, when, how long each takes and which calls make the page wait for them.
//   node tools/shaders.mjs [--query "quality=medium"] [--all]
// Reads the production build in .cache/dist_test (npx vite build --outDir .cache/dist_test), without the browser's shader cache.
import { preview } from 'vite'; import { chromium } from 'playwright-core'; import { resolve } from 'node:path';
const arg = {}, argv = process.argv.slice(2); for (let i = 0; i < argv.length; i++) if (argv[i].startsWith('--')) { const n = argv[i + 1]; arg[argv[i].slice(2)] = n === undefined || n.startsWith('--') ? true : (i++, n); }
const root = process.cwd(), server = await preview({ root, configFile: resolve(root, 'vite.config.ts'), logLevel: 'error', build: { outDir: '.cache/dist_test' }, preview: { port: 21000 + Math.floor(Math.random() * 9000) } }), base = server.resolvedUrls.local[0].replace(/\/$/, '');
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--disable-gpu-shader-disk-cache'] }), page = await (await browser.newContext({ viewport: { width: 1366, height: 768 } })).newPage();
await page.addInitScript(() => {
  const P = WebGL2RenderingContext.prototype, S = (window.__shaders = { list: [], wait: 0, waits: {} }), src = new WeakMap(), parts = new WeakMap(), info = new WeakMap(), COMPLETION = 0x91b1;
  const wrap = (n, f) => { const o = P[n]; P[n] = function (...a) { return f.call(this, o, a); }; };
  wrap('shaderSource', function (o, a) { src.set(a[0], a[1]); return o.apply(this, a); });
  wrap('attachShader', function (o, a) { const l = parts.get(a[0]) ?? []; l.push(a[1]); parts.set(a[0], l); return o.apply(this, a); });
  wrap('linkProgram', function (o, a) {
    const t = performance.now(), s = (parts.get(a[0]) ?? []).map((x) => src.get(x) ?? ''), f = s.find((x) => x.includes('pc_fragColor') || x.includes('gl_FragCoord') || x.includes('fragColor')) ?? s[1] ?? '', all = s.join('\n');
    const e = { name: (all.match(/#define SHADER_NAME (.+)/) ?? all.match(/#define SHADER_TYPE (.+)/) ?? [0, '?'])[1], type: (all.match(/#define SHADER_TYPE (.+)/) ?? [0, ''])[1], hint: '', chars: f.length, start: Math.round(t), end: 0, wait: 0 };
    if (!e.name || e.name === '?' || e.name === 'ShaderMaterial') e.hint = (f.match(/(?:void|float|vec3|vec4) (?!main)(\w+)\(/g) ?? []).slice(-3).join(' ').slice(0, 90);
    S.list.push(e); info.set(a[0], e); const r = o.apply(this, a), gl = this, poll = () => { if (gl.isContextLost()) return; if (gpp.call(gl, a[0], COMPLETION)) e.end ||= Math.round(performance.now()); else setTimeout(poll, 8); }; setTimeout(poll, 1); return r;
  });
  const gpp = P.getProgramParameter;
  for (const n of ['getProgramParameter', 'getProgramInfoLog', 'getUniformLocation', 'getAttribLocation', 'getActiveUniform', 'getActiveAttrib', 'useProgram', 'getUniformBlockIndex', 'getActiveUniformBlockParameter', 'drawElements', 'drawArrays', 'drawElementsInstanced', 'drawArraysInstanced', 'readPixels', 'getError', 'clientWaitSync', 'finish', 'getShaderInfoLog', 'getShaderParameter', 'texStorage3D', 'compressedTexSubImage3D', 'bufferData', 'checkFramebufferStatus'])
    if (P[n]) wrap(n, function (o, a) { const t = performance.now(), r = o.apply(this, a), d = performance.now() - t; if (d > 2) { S.wait += d; S.waits[n] = (S.waits[n] ?? 0) + d; const e = info.get(a[0]); if (e) e.wait += d; } return r; });
});
await page.goto(`${base}/index.html?test&${arg.query ?? 'quality=medium'}`, { waitUntil: 'commit' }); await page.waitForFunction(() => window.__ready, null, { timeout: 110000 });
const r = await page.evaluate(() => ({ s: window.__shaders, m: performance.getEntriesByType('mark').filter((e) => e.name.startsWith('campus')).map((e) => `${e.name.slice(8)} ${Math.round(e.startTime)}`) }));
const L = r.s.list.map((e) => ({ ...e, ms: (e.end || e.start) - e.start })).sort((a, b) => b.ms - a.ms);
console.log('stages:', r.m.join(' | ')); console.log(`${L.length} programs, first link at ${Math.min(...L.map((e) => e.start))}, last done at ${Math.max(...L.map((e) => e.end))} ms; the page waited ${Math.round(r.s.wait)} ms:`, Object.entries(r.s.waits).sort((a, b) => b[1] - a[1]).map(([k, v]) => `${k} ${Math.round(v)}`).join(', '));
for (const e of L.slice(0, arg.all ? 999 : 34)) console.log(`${String(e.ms).padStart(6)} ms  from ${String(e.start).padStart(6)} to ${String(e.end).padStart(6)}  waited ${String(Math.round(e.wait)).padStart(5)}  ${(e.chars / 1000).toFixed(0).padStart(4)}k chars  ${e.name} ${e.type !== e.name ? e.type : ''} ${e.hint}`);
await browser.close(); await new Promise((r2) => server.httpServer.close(r2)); process.exit(0);
