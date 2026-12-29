// One visit to the campus, the same for every browser and device: open the page, wait until the campus stands, begin, walk, run, jump, go to other places, rain, snow, night, another quality, the drone and the games, map.
// Says what is slow and what breaks. tools/browsers.mjs drives it through Playwright, tools/safari.mjs through Apple's safaridriver.
const rest = (ms) => new Promise((f) => setTimeout(f, ms));
/**
 * `go(url)` opens an address, `page(f, ...a)` runs a function in the page, `later` one that returns a promise, `shot(name)` keeps a picture, `say(line)` writes the report. Returns how many checks failed.
 * short: only the start and a few steps.
 */
export async function visit({ url, go, page, later, shot, say, wait = 240, short = false }) {
  let bad = 0; const check = (ok, what, more = '') => { if (!ok) bad++; say(`${ok ? 'ok ' : 'NOT'} ${what} ${typeof more === 'string' ? more : JSON.stringify(more)}`); };
  try {
    const t0 = Date.now(), secs = () => ((Date.now() - t0) / 1000).toFixed(1); await go(url); await rest(1200); await shot('1-first');
    say(JSON.stringify(await page(() => { const g = document.createElement('canvas').getContext('webgl2'); if (!g || g.isContextLost()) return 'no WebGL 2'; const d = g.getExtension('WEBGL_debug_renderer_info'), n = (k) => g.getParameter(g[k]), o = { card: d ? g.getParameter(d.UNMASKED_RENDERER_WEBGL) : n('RENDERER'), screen: [innerWidth, innerHeight, devicePixelRatio], units: n('MAX_COMBINED_TEXTURE_IMAGE_UNITS'), vectors: n('MAX_FRAGMENT_UNIFORM_VECTORS'), layers: n('MAX_ARRAY_TEXTURE_LAYERS'), has: g.getSupportedExtensions().filter((e) => /multi_draw|provoking|timer|parallel|astc|etc|s3tc|bptc|anisotropic|float/.test(e)).join(' '), agent: navigator.userAgent }; g.getExtension('WEBGL_lose_context')?.loseContext(); return o; })));
    let ready = null, was = '', half = false; while (Date.now() - t0 < wait * 1000) {
      ready = await page(() => window.__ready ?? null).catch((e) => `page: ${String(e.message ?? e).slice(0, 100)}`); if (ready) break;
      was = await page(() => document.querySelector('.em-ui')?.innerText?.replace(/\s+/g, ' ').slice(0, 160) ?? '').catch(() => ''); if (Date.now() - t0 > 12e3 && !half) { half = true; await shot('2-loading'); } await rest(500);
    }
    check(ready === true, `ready after ${secs()} s`, String(ready)); if (ready !== true) { await shot('x-stuck'); say(was); say(JSON.stringify(await page(() => window.__said ?? []).catch(() => []))); return bad; }
    if (await page(() => !!window.__tour)) { say(`this device gets the campus in pictures: ${await page(() => performance.getEntriesByType('mark').filter((m) => m.name.startsWith('campus')).map((m) => `${m.name.slice(8)} ${Math.round(m.startTime)}`).join(' | '))}`); await shot('3-pictures'); return bad; }
    say(JSON.stringify(await page(() => { const g = window.__game, e = g.engine; return { speed: window.__speed, quality: e.tier, scale: e.scale, picture: [e.renderer.domElement.width, e.renderer.domElement.height], failed: g.campus.failed, marks: performance.getEntriesByType('mark').filter((m) => m.name.startsWith('campus')).map((m) => `${m.name.slice(8)} ${Math.round(m.startTime)}`).join(' | ') }; })));
    check(!(await page(() => Object.keys(window.__game.campus.failed).length)), 'every part of the campus is there');
    const smooth = (s) => later((s) => { const t = []; let l = 0; return new Promise((f) => { const end = performance.now() + s * 1000, k = (n) => { if (l) t.push(n - l); l = n; if (performance.now() < end) requestAnimationFrame(k); else f(); }; requestAnimationFrame(k); }).then(() => { t.sort((a, b) => a - b); const e = window.__game.engine; if (!t.length) return { fps: 0, quality: e.tier, scale: e.scale }; return { fps: +(1000 / (t.reduce((a, b) => a + b, 0) / t.length)).toFixed(1), slowest: +t[Math.floor(t.length * 0.95)].toFixed(0), worst: +t[t.length - 1].toFixed(0), script: +e.probe.lastCpuMs.toFixed(1), card: +e.probe.lastGpuMs.toFixed(1), quality: e.tier, scale: e.scale }; }); }, s);
    const at = () => page(() => { const p = window.__game.engine.ctx.player.position; return [p.x, p.y, p.z]; }), key = (k, on) => page((k, on) => { window.__game.campus.input.press(k, on); }, k, on), far = (a, b) => +Math.hypot(b[0] - a[0], b[2] - a[2]).toFixed(1);
    await shot('3-start'); await page(() => { window.__ui.begin(); }); await rest(4000); await shot('4-campus'); say(`standing ${JSON.stringify(await smooth(short ? 2 : 5))}`);
    // a computer without a graphics card draws one to three pictures a second, and the campus never steps further than a tenth of a second at once: there it has to be so much for every picture
    const enough = (metres, { fps }, seconds, all, each) => metres > Math.min(all, each * fps * seconds);
    // While the quality changes itself the world stands still behind its last picture, on a slow machine for seconds: whoever is measured then has not moved. It is waited for, and what fell into it is measured again.
    const still = () => page(() => !!window.__game.engine.changing), tier = () => page(() => window.__game.engine.tier);
    const moved = async (s) => { for (let i = 0; ; i++) { for (let k = 0; k < 60 && (await still()); k++) await rest(500); const was = await tier(), a = await at(), v = await smooth(s), m = far(a, await at()); if (i === 3 || ((await tier()) === was && !(await still()))) return { metres: m, ...v }; say('the quality has changed itself meanwhile: once more'); } };
    await key('KeyW', true); const walk = await moved(short ? 2 : 4); check(enough(walk.metres, walk, short ? 2 : 4, 1.5, 0.06), 'walks', walk);
    await key('ShiftLeft', true); const run = await moved(short ? 2 : 3); await key('ShiftLeft', false); await key('KeyW', false); check(enough(run.metres, run, short ? 2 : 3, 2.5, 0.12), 'runs', run);
    // for the same reason a jump may take many seconds there: watch until the highest point is behind him
    const up = await later(() => { const p = window.__game.engine.ctx.player.position, y = p.y; let top = 0; window.__game.campus.input.fire('jump'); return new Promise((f) => { const from = performance.now(), k = () => { const h = p.y - y, t = performance.now() - from; top = Math.max(top, h); if (t < 1500 || (h > top - 0.05 && t < 15000)) requestAnimationFrame(k); else f(+top.toFixed(2)); }; requestAnimationFrame(k); }); }); check(up > 0.25, 'jumps', `${up} m`);
    for (const [k, x, z, h] of short ? [['circle', 22, -178, 40]] : [['circle', 22, -178, 40], ['clifton', 321, -60, 0], ['wagner', 122, -408, 200], ['village', -150, 345, 70]]) { await page((x, z, h) => { window.__game.campus.player.teleport(x, z, h); }, x, z, h); await rest(short ? 3000 : 6000); await shot(`5-${k}`); say(`${k} ${JSON.stringify(await smooth(short ? 2 : 3))}`); }
    if (!short) {
      const sky = (season, weather, hour) => page((s, w, h) => { const k = window.__game.sky; k.setSeason(s); k.setWeather(w, 0); k.setTime(h); }, season, weather, hour);
      await page(() => { window.__game.campus.player.teleport(-60, 30, 40); }); await sky('autumn', 'rain', 17); await rest(5000); await shot('6-rain'); say(`rain ${JSON.stringify(await smooth(2))}`); await sky('winter', 'snow', 10); await rest(5000); await shot('7-snow'); await sky('summer', 'clear', 21.5); await rest(5000); await shot('8-night'); say(`night ${JSON.stringify(await smooth(2))}`); await sky('autumn', 'partly', 15); await rest(1500);
      // another quality and back, as the page does it by itself when a device turns out slower or faster than expected
      const tier = await page(() => window.__game.engine.tier), other = tier === 'mini' ? 'low' : 'mini'; for (const [t, n] of [[other, '9-other'], [tier, '9-back']]) { const ms = await later((t) => { const s = performance.now(); return window.__game.engine.change(t).then(() => Math.round(performance.now() - s)); }, t); await rest(2500); await shot(n); const now = await page(() => window.__game.engine.tier); check(now === t, `quality ${t}`, `${ms} ms, ${JSON.stringify(await smooth(2))}`); }
    }
    if (!short) {
      // the drone: he sits down, lets it go from his hand, it flies by itself and by hand, sees the campus with its laser, and comes home. A slow machine needs its time for that: nothing goes faster than a tenth of a second for each picture
      const phase = () => page(() => window.__game.drone?.phase ?? 'none'), till = async (p, s) => { for (let i = 0; i < s; i++) { if ((await phase()) === p) return true; await rest(1000); } return false; }, act = (a) => page((a) => { window.__game.drone.act(a); }, a), where = () => page(() => { const p = window.__game.drone.flight.pos; return [p.x, p.y, p.z]; });
      await page(() => { window.__game.campus.player.teleport(-30, 22, 200); }); await rest(2500); await page(() => { window.__game.played.start('drone'); }); await rest(3000); await shot('a-launch'); const flies = await till('fly', 180); check(flies, 'the drone flies', await phase());
      if (flies) {
        await rest(4000); await shot('a-drone'); await key('KeyW', true); const a = await where(), v = await smooth(4), m = far(a, await where()); await key('KeyW', false); check(enough(m, v, 4, 6, 0.12), 'it goes where one wants', { metres: m, ...v }); await act('use'); await rest(6000); await shot('a-scan'); say(`scan ${JSON.stringify(await smooth(2))}`); await act('use'); await rest(2500); await act('view'); await rest(2500); await shot('a-pilot'); await act('drone'); check(await till('off', 180), 'it comes home', await phase()); await shot('a-home');
      }
    }
    await page(() => { window.__ui.action('map'); }); await rest(2500); await shot('a-map'); check(await page(() => document.querySelector('.em-ui')?.dataset.screen !== 'play'), 'the map opens'); await page(() => { window.__ui.action('map'); }); await rest(700);
    const lost = await page(() => window.__game.engine.taken()); check(!lost, 'the graphics system stays');
    const broken = lost ? [] : await page(() => { const { renderer } = window.__game.engine, gl = renderer.getContext(); return renderer.info.programs.filter((p) => !gl.getProgramParameter(p.program, gl.LINK_STATUS)).map((p) => `${p.name || p.type}: ${(gl.getProgramInfoLog(p.program) || '').slice(0, 160)}`); }); check(!broken.length, 'every program links', broken.slice(0, 6)); const said = await page(() => window.__said ?? []); check(!said.length, 'nothing reported by the page', said.slice(0, 12));
  } catch (e) { bad++; say(`stopped: ${String(e.message ?? e).slice(0, 600)}`); }
  return bad;
}
