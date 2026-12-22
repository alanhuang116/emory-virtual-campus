#!/usr/bin/env node
// Opens the game in Firefox and in WebKit (the engine of Safari) and reports what breaks there.
//   PLAYWRIGHT_BROWSERS_PATH=.cache/browsers npx playwright-core install firefox webkit      once
//   node tools/browsers.mjs [firefox|webkit|chromium] [--query "quality=low"] [--dist folder]     pictures: .cache/shots/<browser>.png, <browser>-play.png
// --dist: the finished site in folder/dist instead of the sources.
// WebKit on Windows is not Safari on a Mac, but it finds missing functions, wrong syntax and shaders that only Chrome accepts.
import { createServer, preview } from 'vite'; import { resolve, dirname } from 'node:path'; import { rmSync } from 'node:fs';
const root = resolve(dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '..').replace(/%20/g, ' '); process.env.PLAYWRIGHT_BROWSERS_PATH ??= resolve(root, '.cache/browsers');
const pw = await import('playwright-core'), argv = process.argv.slice(2), qi = argv.indexOf('--query'), query = qi >= 0 ? argv.splice(qi, 2)[1] : 'quality=low', di = argv.indexOf('--dist'), site = di >= 0 ? resolve(argv.splice(di, 2)[1]) : '', which = argv.length ? argv : ['firefox', 'webkit'];
process.on('uncaughtException', (e) => { if (e.code === 'EBUSY' || e.code === 'ENOENT') return; console.error(e); process.exit(1); });
await Promise.all(which.map(async (name) => {
  const cacheDir = resolve(root, `.cache/vite/${process.pid}-${name}`), server = site ? await preview({ root: site, configFile: false, base: './', logLevel: 'error', preview: { port: 20000 + Math.floor(Math.random() * 30000) } }) : await (await createServer({ root, configFile: resolve(root, 'vite.config.ts'), cacheDir, logLevel: 'error', server: { port: 20000 + Math.floor(Math.random() * 30000), hmr: false, watch: null } })).listen(), base = server.resolvedUrls.local[0].replace(/\/$/, '');
  const browser = await pw[name].launch({ headless: true, firefoxUserPrefs: { 'webgl.force-enabled': true, 'webgl.disabled': false } }), said = new Map(), log = (s) => { const t = `[${name}] ${s}`.slice(0, 700); said.set(t, (said.get(t) ?? 0) + 1); if (said.get(t) === 1) console.log(t); };
  try {
    const page = await (await browser.newContext({ viewport: { width: 1280, height: 720 } })).newPage(); page.on('pageerror', (e) => log('pageerror ' + String(e.stack ?? e))); page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') log(`${m.type()} ${m.text()}`); });
    page.on('crash', () => log('the page crashed')); const t0 = Date.now(); await page.goto(`${base}/index.html?test&${query}`, { waitUntil: 'commit' });
    log('graphics: ' + await page.evaluate(() => { const g = document.createElement('canvas').getContext('webgl2'); if (!g) return 'no WebGL 2'; const d = g.getExtension('WEBGL_debug_renderer_info'); return [d ? g.getParameter(d.UNMASKED_RENDERER_WEBGL) : g.getParameter(g.RENDERER), 'layers ' + g.getParameter(g.MAX_ARRAY_TEXTURE_LAYERS), 'units ' + g.getParameter(g.MAX_TEXTURE_IMAGE_UNITS), 'missing: ' + ['EXT_color_buffer_float', 'EXT_color_buffer_half_float', 'OES_texture_float_linear', 'EXT_texture_filter_anisotropic', 'WEBGL_multi_draw', 'KHR_parallel_shader_compile', 'EXT_disjoint_timer_query_webgl2', 'WEBGL_compressed_texture_s3tc', 'EXT_texture_compression_bptc', 'WEBGL_compressed_texture_astc', 'WEBGL_compressed_texture_etc'].filter((e) => !g.getExtension(e)).join(' ')].join(', '); }));
    const ready = await page.waitForFunction(() => window.__ready, null, { timeout: 75000 }).then((x) => x.jsonValue()).catch((e) => String(e).split('\n')[0]); log(`ready: ${ready} after ${Date.now() - t0} ms`); await page.screenshot({ path: resolve(root, `.cache/shots/${name}.png`) });
    if (ready === true) { await page.evaluate(async () => { const a = await window.__game.avatars(); if (a[0]) await window.__game.setAvatar(a[0].id); window.__ui.begin(); }); await page.waitForTimeout(5000); await page.screenshot({ path: resolve(root, `.cache/shots/${name}-play.png`) }); log('playing, frames per second: ' + await page.evaluate(() => Math.round(window.__game.engine.fps)) + ', scale ' + await page.evaluate(() => window.__game.engine.scale)); }
  } catch (e) { log('stopped: ' + String(e).split('\n')[0]); }
  await Promise.race([browser.close(), new Promise((r) => setTimeout(r, 3000))]); await server.close(); rmSync(cacheDir, { recursive: true, force: true });
}));
process.exit(0);
