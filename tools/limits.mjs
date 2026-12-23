#!/usr/bin/env node
// Does anything ask for more than every telephone has? Compares all programs and textures with what WebGL 2 guarantees everywhere, and with what iPhones and cheap Android phones really offer.
//
//   node tools/limits.mjs [--quality low]
import { createServer } from 'vite';
import { chromium } from 'playwright-core';
import { dirname, resolve } from 'node:path';

const arg = {}, argv = process.argv.slice(2); for (let i = 0; i < argv.length; i++) if (argv[i].startsWith('--')) { const n = argv[i + 1]; arg[argv[i].slice(2)] = n === undefined || n.startsWith('--') ? true : (i++, n); }
process.on('uncaughtException', (e) => { if (e.code === 'EBUSY' || e.code === 'ENOENT') { console.log(`busy: ${e.path}`); return; } console.error(e); process.exit(1); });
const root = resolve(dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '..').replace(/%20/g, ' '), quality = arg.quality || 'low';
const server = await (await createServer({ root, configFile: resolve(root, 'vite.config.ts'), cacheDir: resolve(root, `.cache/vite/${process.pid}`), logLevel: 'error', server: { port: 20000 + Math.floor(Math.random() * 30000), hmr: false, watch: null } })).listen(), base = server.resolvedUrls.local[0].replace(/\/$/, '');
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] }), page = await (await browser.newContext({ viewport: { width: 1280, height: 720 } })).newPage(); page.on('pageerror', (e) => console.log('pageerror', e.message.slice(0, 200)));
await page.addInitScript(() => {
  const P = WebGL2RenderingContext.prototype, L = (window.__lim = { ext: new Set(), tex: [], linear32: new Set(), target32: new Set() }), bound = {}; let unit = 0; const who = () => (new Error().stack ?? '').split('\n').slice(3).map((l) => l.match(/src\/([^?:]+)/)?.[1]).find(Boolean) ?? 'three';
  const wrap = (n, f) => { const u = P[n]; P[n] = function (...a) { const r = u.apply(this, a); try { f.call(this, a, r); } catch {} return r; }; };
  wrap('getExtension', ([n], r) => { if (r) L.ext.add(n); }); wrap('activeTexture', ([u]) => { unit = u; }); wrap('bindTexture', ([t, x]) => { bound[`${unit}/${t}`] = x; }); const tex = (t) => bound[`${unit}/${t >= 0x8515 && t <= 0x851a ? 0x8513 : t}`], F32 = new Set([0x8814, 0x8815, 0x8230, 0x822e]);
  const put = (t, f, w, h, d) => { const o = tex(t); if (!o) return; o.__f = f; o.__s = [w, h, d]; o.__w = who(); L.tex.push([w, h, d, f, o.__w, t]); };
  wrap('texStorage2D', ([t, , f, w, h]) => put(t, f, w, h, 1)); wrap('texStorage3D', ([t, , f, w, h, d]) => put(t, f, w, h, d)); wrap('texImage2D', (a) => { if (a[1] !== 0) return; if (a.length > 6) put(a[0], a[2], a[3], a[4], 1); else put(a[0], a[2], a[5]?.width ?? 0, a[5]?.height ?? 0, 1); });
  wrap('texParameteri', ([t, p, v]) => { const o = tex(t); if (o && (p === 0x2800 || p === 0x2801)) { (o.__p ??= {})[p] = v; } }); L.check = () => { for (const o of Object.values(bound)) if (o && F32.has(o.__f) && Object.values(o.__p ?? {}).some((v) => v !== 0x2600 && v !== 0x2700)) L.linear32.add(`${o.__s.join('x')} fmt ${o.__f.toString(16)} ${o.__w}`); };
  wrap('framebufferTexture2D', ([, , t, x]) => { if (x && F32.has(x.__f)) L.target32.add(`${x.__s?.join('x')} fmt ${x.__f.toString(16)} ${x.__w}`); }); for (const n of ['drawElements', 'drawArrays', 'drawElementsInstanced']) wrap(n, () => { if (Math.random() < 0.05) L.check(); });
});
await page.goto(`${base}/index.html?test&quality=${quality}`, { waitUntil: 'commit' }); await page.waitForFunction(() => window.__ready, null, { timeout: 170000 }); await page.evaluate(() => window.__ui.begin()); await page.waitForTimeout(9000);
const r = await page.evaluate(() => {
  const R = window.__game.campus.engine.renderer, gl = R.getContext(), rows = [], comps = { [gl.FLOAT_MAT4]: 4, [gl.FLOAT_MAT3]: 3, [gl.FLOAT_MAT2]: 2 }, samplers = new Set([gl.SAMPLER_2D, gl.SAMPLER_3D, gl.SAMPLER_CUBE, gl.SAMPLER_2D_SHADOW, gl.SAMPLER_2D_ARRAY, gl.SAMPLER_2D_ARRAY_SHADOW, gl.SAMPLER_CUBE_SHADOW, gl.INT_SAMPLER_2D, gl.INT_SAMPLER_3D, gl.INT_SAMPLER_CUBE, gl.INT_SAMPLER_2D_ARRAY, gl.UNSIGNED_INT_SAMPLER_2D, gl.UNSIGNED_INT_SAMPLER_3D, gl.UNSIGNED_INT_SAMPLER_CUBE, gl.UNSIGNED_INT_SAMPLER_2D_ARRAY]);
  for (const p of R.info.programs) {
    const g = p.program; if (!gl.isProgram(g)) continue; const sh = gl.getAttachedShaders(g) ?? []; let u = 0, s = 0; const n = gl.getProgramParameter(g, gl.ACTIVE_UNIFORMS); for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(g, i); if (samplers.has(a.type)) s += a.size; else u += (comps[a.type] ?? 1) * a.size; }
    const X = gl.getExtension('WEBGL_debug_shaders'), src = sh.map((x) => [gl.getShaderParameter(x, gl.SHADER_TYPE), gl.getShaderSource(x) ?? '', X?.getTranslatedShaderSource(x) ?? '']), of = (t) => src.find((x) => x[0] === t) ?? [0, '', ''], fs = of(gl.FRAGMENT_SHADER), vs = of(gl.VERTEX_SHADER), V = vs[1], F = fs[1]; let vary = 0; // the browser's own translation holds only what is really used
    const at = fs[2].indexOf('// Varyings'); if (at >= 0) for (const line of fs[2].slice(at + 11).split('\n').slice(1)) { const m = line.match(/^\s*static\s+(?:nointerpolation\s+|centroid\s+)?(\w+)\s+\w+\s*(?:\[(\d+)\])?\s*=/); if (!m) { if (line.trim()) break; continue; } vary += Number(m[2] ?? 1) * (/3x|4x|2x/.test(m[1]) ? Number(m[1].match(/(\d)x/)[1]) : 1); }
    rows.push({ name: p.name, uniforms: u, samplers: s, varyings: vary, attribs: gl.getProgramParameter(g, gl.ACTIVE_ATTRIBUTES), vs: V.length, fs: F.length });
  }
  const L = window.__lim; return { rows, ext: [...L.ext], tex: L.tex.filter(([w, h, d]) => w > 4096 || h > 4096 || d > 256), big: L.tex.filter(([w, h]) => w > 2048 || h > 2048).map((t) => `${t[0]}x${t[1]}x${t[2]} fmt ${t[3].toString(16)} ${t[4]}`), linear32: [...L.linear32], target32: [...L.target32], v3d: L.tex.filter((t) => t[5] === 0x806f && Math.max(t[0], t[1], t[2]) > 256) };
});
console.log(`${quality}: ${r.rows.length} programs. Guaranteed everywhere: 15 varyings, 16 samplers a stage, 224 fragment and 256 vertex uniform vectors, 16 attributes, textures of 2048 (4096 on every phone since 2014), 256 layers`);
const over = r.rows.filter((p) => p.varyings > 15 || p.samplers > 16 || p.uniforms > 224 || p.attribs > 16); console.log(over.length ? 'over the limit:' : 'no program is over a limit'); for (const p of over) console.log('  ', JSON.stringify(p)); console.log('closest to the limits:'); for (const k of ['varyings', 'samplers', 'uniforms', 'attribs', 'fs']) console.log('  ', k, [...r.rows].sort((a, b) => b[k] - a[k]).slice(0, 4).map((p) => `${p.name} ${p[k]}`).join(', '));
console.log('textures over 4096 or 256 layers:', r.tex.length ? JSON.stringify(r.tex) : 'none'); console.log('over 2048:', [...new Set(r.big)].join('; ') || 'none'); console.log('32-bit float with smooth sampling (iPhones cannot):', r.linear32.join('; ') || 'none'); console.log('drawing into 32-bit float (some phones cannot):', r.target32.join('; ') || 'none'); console.log('extensions in use:', r.ext.join(' '));
await browser.close(); await server.close(); process.exit(0);
