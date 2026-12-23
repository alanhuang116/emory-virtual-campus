#!/usr/bin/env node
// What a bad line does to the campus: requests that fail or break off, a connection that goes away for a while, files that are missing for good.
//
//   node tools/flaky.mjs [some cut head break dead gone people ground buildings trees props sky life audio ui start] [--dist .cache/dist_b] [--quality low] [--browser firefox|webkit] [--jobs 2]
//
// some: one request in eight breaks at once. cut: one file in four breaks off half-way. head: program and style sheet of the beginning break off twice each. break: the line goes away for 14 s in the middle of loading. dead: it stands still for 25 s without an error. gone: away again while one walks about.
// The rest: files of that part are missing for good (404), and everything else must still be there.
import { chromium, firefox, webkit } from 'playwright-core'; import { hush, SILENT } from './hush.mjs'; import { serve } from './serve.mjs';
const arg = {}, names = [], argv = process.argv.slice(2); for (let i = 0; i < argv.length; i++) if (argv[i].startsWith('--')) { const n = argv[i + 1]; arg[argv[i].slice(2)] = n === undefined || n.startsWith('--') ? true : (i++, n); } else names.push(argv[i]);
const GONE = { people: /^assets\/(people|characters)\//, ground: /^assets\/ground\/(?!height|walk|solid)/, buildings: /^assets\/buildings\//, trees: /^assets\/vegetation\//, props: /^assets\/props\//, sky: /^assets\/sky\//, life: /^assets\/life\//, audio: /^assets\/audio\//, ui: /^assets\/(map|ui)\//, start: /^views\// }, WAYS = ['some', 'cut', 'head', 'break', 'dead', 'gone'], run = names.length ? names : [...WAYS, ...Object.keys(GONE)], dist = arg.dist ?? '.cache/dist_b';
const rnd = (seed) => { let x = seed; return () => (x = (x * 16807) % 2147483647) / 2147483647; }, KIND = { firefox: () => firefox.launch({ firefoxUserPrefs: { ...SILENT } }), webkit: () => webkit.launch() };
const browser = await (KIND[arg.browser] ?? (() => chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] })))();
async function one(name) {
  const r = rnd(name.length * 7919 + 13), fault = name === 'some' ? (p, n) => (p !== 'index.html' && r() < 0.125 ? 'reset' : undefined) : name === 'cut' ? (p, n) => (p !== 'index.html' && n === 1 && r() < 0.25 ? 0.5 : undefined) : name === 'head' ? (p, n) => (/^assets\/main-[^/]+\.(css|js)$/.test(p) && n <= 2 ? 0.5 : undefined) : GONE[name] ? (p) => (GONE[name].test(p) ? 404 : undefined) : () => undefined;
  const s = await serve(dist, { fault, mbit: name === 'break' || name === 'dead' ? 60 : 0 }), page = await (await browser.newContext({ viewport: { width: 1280, height: 720 } })).newPage(), said = new Set(), errors = []; page.on('pageerror', (e) => { const t = e.message.slice(0, 160); if (!said.has(t)) { said.add(t); errors.push(t); } }); page.on('console', (m) => { if (m.type() !== 'error') return; const t = m.text().slice(0, 160); if (!said.has(t) && !/Failed to load resource/.test(t)) { said.add(t); errors.push(`console: ${t}`); } });
  await hush(page); await page.addInitScript(() => { window.__line = []; document.addEventListener('em:line', (e) => window.__line.push([Math.round(performance.now()), e.detail.down])); }); const t0 = Date.now(); let out = '';
  try {
    await page.goto(`${s.url}?test&quality=${arg.quality ?? 'low'}`, { waitUntil: 'commit', timeout: 60000 }).catch((e) => { out += ` page: ${e.message.slice(0, 60)}`; });
    if (name === 'break' || name === 'dead') { await page.waitForTimeout(2200); s.state.hard = name === 'break'; s.state.down = true; const seen = page.waitForTimeout(6000).then(() => page.screenshot({ path: `.cache/shots/flaky_${name}_away.jpg`, type: 'jpeg', quality: 80 }).catch(() => {})); await page.waitForTimeout(name === 'break' ? 14000 : 25000); s.state.down = false; await seen; }
    const ready = await page.waitForFunction(() => window.__ready, null, { timeout: 100000 }).then((x) => x.jsonValue()).catch(() => 'never'), secs = ((Date.now() - t0) / 1000).toFixed(1);
    const have = await page.evaluate(async () => {
      const g = window.__game; if (!g) return null; window.__ui?.begin(); await new Promise((f) => setTimeout(f, 2500)); const c = g.campus, y = c.systems, n = (f) => { try { return f() ?? null; } catch (e) { return `? ${e.message.slice(0, 40)}`; } };
      return { failed: Object.fromEntries(Object.entries(c.failed).map(([k, v]) => [k, String(v).slice(0, 90)])), parts: Object.keys(y).join(' '), people: n(() => { const l = []; y.crowd.around(-60, 30, 400, l); return l.length; }), draws: c.engine.renderer.info.render.calls, triangles: c.engine.renderer.info.render.triangles, fps: Math.round(c.engine.fps), dressed: getComputedStyle(document.querySelector('.em-ui') ?? document.body).position !== 'static', line: window.__line };
    }).catch((e) => ({ error: e.message.slice(0, 120) }));
    if (name === 'gone' && have && !have.error) { // walk away from the start without a line, then it comes back
      s.state.hard = true; s.state.down = true; const go = async (x, z) => { await page.evaluate(([x, z]) => window.__game.campus.player.teleport(x, z, 40), [x, z]); await page.waitForTimeout(5000); }; await go(262, -262); await page.screenshot({ path: '.cache/shots/flaky_gone_away.jpg', type: 'jpeg', quality: 80 }); s.state.down = false; await page.waitForTimeout(9000); await page.screenshot({ path: '.cache/shots/flaky_gone_back.jpg', type: 'jpeg', quality: 80 }); have.line = await page.evaluate(() => window.__line);
    }
    await page.screenshot({ path: `.cache/shots/flaky_${name}.jpg`, type: 'jpeg', quality: 80 }).catch(() => {}); console.log(`${ready === true ? (have?.dressed && (GONE[name] || !Object.keys(have.failed ?? { x: 1 }).length) ? 'ok ' : 'NOT') : 'NOT'} ${name}: ready ${ready} after ${secs} s, ${s.state.log.length} faults (${s.state.log.slice(0, 3).join('; ')})${out}\n      ${JSON.stringify(have)}${errors.length ? `\n      said: ${errors.slice(0, 6).join(' | ')}` : ''}`);
  } catch (e) { console.log(`NOT ${name}: ${e.message.slice(0, 200)}`); }
  await page.context().close(); s.close();
}
const queue = [...run], lane = async () => { while (queue.length) await one(queue.shift()); }; await Promise.all(Array.from({ length: Number(arg.jobs ?? 2) }, lane)); await browser.close(); process.exit(0);
