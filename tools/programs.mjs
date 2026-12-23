#!/usr/bin/env node
// How long the browser needs to make each graphics program of the campus, one after the other, as Firefox does it always and Chrome nearly so on a laptop with few cores. The visitor waits for the sum before he can walk.
//   node tools/programs.mjs --dist .cache/dist_test [--quality mini,medium] [--top 25]     collects the sources from a real start and makes them again in a fresh browser without its store of finished programs
//   node tools/programs.mjs --dist .cache/dist_test --quality mini --dump DIR              writes them to files, NAME.vert and NAME.frag; change these by hand and see at once what helps:
//   node tools/programs.mjs --time DIR [--only ground] [--runs 3]                          makes the files of a folder, the best of so many runs
// On Windows the time goes to Direct3D's compiler. It writes every function out wherever it is called, unrolls loops in which a picture is read with its own level of detail (texture instead of textureLod or textureGrad), and works
// through both sides of every branch. What helps: one call with chosen arguments instead of the same call in two branches, textureLod and textureGrad inside loops and branches, no code for things that this program never shows,
// one program with a number from outside instead of several that differ in a constant.
import { chromium } from 'playwright-core'; import { mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs'; import { join } from 'node:path'; import { serve } from './serve.mjs';
const arg = {}, argv = process.argv.slice(2); for (let i = 0; i < argv.length; i++) if (argv[i].startsWith('--')) { const n = argv[i + 1]; arg[argv[i].slice(2)] = n === undefined || n.startsWith('--') ? true : (i++, n); }
const flags = ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--disable-gpu-shader-disk-cache'], open = async () => { const b = await chromium.launch({ channel: 'chrome', headless: true, args: flags }); return [b, await (await b.newContext({ viewport: { width: 1280, height: 720 } })).newPage()]; };
/** Vertex and fragment sources of all programs until the campus is ready. */
async function collect(url) {
  const [b, p] = await open(); await p.addInitScript(() => { const P = WebGL2RenderingContext.prototype, src = new WeakMap(), parts = new WeakMap(), L = (window.__src = []), wrap = (k, f) => { const o = P[k]; P[k] = function (...x) { f(x); return o.apply(this, x); }; }; wrap('shaderSource', (x) => src.set(x[0], x[1])); wrap('attachShader', (x) => { const l = parts.get(x[0]) ?? []; l.push(x[1]); parts.set(x[0], l); }); wrap('linkProgram', (x) => { const s = parts.get(x[0]).map((y) => src.get(y)); L.push(/gl_Position/.test(s[0]) ? s : [s[1], s[0]]); }); });
  await p.goto(url, { waitUntil: 'commit' }); await p.waitForFunction(() => window.__ready, null, { timeout: 120000 }); const all = await p.evaluate(() => window.__src); await b.close(); const seen = new Set(); return all.filter((s) => { const k = s.join('\0'); if (seen.has(k)) return false; seen.add(k); return true; });
}
/** Milliseconds for each, one after the other. */
async function time(list) {
  const [b, q] = await open(); await q.setContent('<title>x</title>'); const r = await q.evaluate(async (list) => {
    const g = document.createElement('canvas').getContext('webgl2'); for (const e of g.getSupportedExtensions()) g.getExtension(e);
    const make = async (v, f) => { const t = performance.now(), sh = (k, s) => { const x = g.createShader(k); g.shaderSource(x, s); g.compileShader(x); return x; }, a = sh(g.VERTEX_SHADER, v), c = sh(g.FRAGMENT_SHADER, f), p = g.createProgram(); g.attachShader(p, a); g.attachShader(p, c); g.linkProgram(p); g.flush(); while (!g.getProgramParameter(p, 0x91b1)) await new Promise((k) => setTimeout(k, 1)); const ms = performance.now() - t, ok = g.getProgramParameter(p, g.LINK_STATUS); return [ms, ok, ok ? '' : `${g.getProgramInfoLog(p)} ${g.getShaderInfoLog(a)} ${g.getShaderInfoLog(c)}`.slice(0, 400)]; };
    await make('#version 300 es\nvoid main(){gl_Position=vec4(0.0);}', '#version 300 es\nprecision highp float; out vec4 o; void main(){o=vec4(1.0);}'); const out = []; for (const [v, f] of list) out.push(await make(v, f)); return out;
  }, list); await b.close(); return r;
}
const name = (s) => { const t = s.join('\n'); return (t.match(/#define SHADER_NAME (.+)/) ?? t.match(/#define SHADER_TYPE (.+)/) ?? [0, `? ${(s[1].match(/(?:void|float|vec[234]) (?!main)(\w+)\s*\(/g) ?? []).slice(-2).join(' ')}`])[1].trim(); };
const show = (title, L) => { L.sort((x, y) => y.ms - x.ms); console.log(`\n${title}: ${L.length} programs, one after the other ${(L.reduce((t, e) => t + e.ms, 0) / 1000).toFixed(1)} s`); for (const e of L.filter((e) => !e.ok)) console.log(`NOT LINKED ${e.n}: ${e.why}`); for (const e of L.slice(0, Number(arg.top ?? 25))) console.log(`${e.ms.toFixed(0).padStart(6)} ms  ${e.n.padEnd(28)} ${(e.v / 1000).toFixed(1).padStart(6)}k + ${(e.f / 1000).toFixed(1).padStart(5)}k characters`); };
if (arg.time) {
  const all = readdirSync(arg.time).filter((f) => f.endsWith('.frag') && (!arg.only || f.includes(arg.only))).map((f) => f.slice(0, -5)), list = all.map((n) => ['vert', 'frag'].map((e) => readFileSync(join(arg.time, `${n}.${e}`), 'utf8'))); let best = null; for (let i = 0; i < Number(arg.runs ?? 2); i++) { const r = await time(list); best = best ? best.map((b, k) => (r[k][0] < b[0] ? r[k] : b)) : r; }
  show(arg.time, all.map((n, i) => ({ n, ms: best[i][0], ok: best[i][1], why: best[i][2], v: list[i][0].length, f: list[i][1].length }))); process.exit(0);
}
const site = await serve(arg.dist ?? 'dist'); for (const tier of String(arg.quality ?? 'mini,medium').split(',')) {
  const list = await collect(`${site.url}?test&quality=${tier}`); if (arg.dump) { mkdirSync(arg.dump, { recursive: true }); const used = new Map(); for (const s of list) { let n = name(s).replace(/[^\w-]+/g, '_'); const k = (used.get(n) ?? 0) + 1; used.set(n, k); if (k > 1) n += `_${k}`; writeFileSync(join(arg.dump, `${n}.vert`), s[0]); writeFileSync(join(arg.dump, `${n}.frag`), s[1]); } console.log(`${list.length} programs in ${arg.dump}`); continue; }
  const r = await time(list); show(tier, list.map((s, i) => ({ n: name(s), ms: r[i][0], ok: r[i][1], why: r[i][2], v: s[0].length, f: s[1].length })));
}
site.close(); process.exit(0);
