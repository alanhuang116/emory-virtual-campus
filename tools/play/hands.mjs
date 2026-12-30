#!/usr/bin/env node
// Everything one can do on campus, done with nothing but thumbs on the glass, a game controller, or keys and mouse: real events through the browser's debugging protocol, or a mocked
// controller. The page is only asked what a visitor sees and where he is; every movement and every press goes the way a visitor's would.
//
//   node tools/play/hands.mjs touch [walk,jump,…] [--size 390x844@3] [--quality mini] [--slow 4] [--fps 25] [--out .cache/shots/hands] [--lang zh] [--query …]
//   node tools/play/hands.mjs pad   [walk,jump,…]
//   node tools/play/hands.mjs keys  [walk,jump,…] [--drag]      --drag: the pointer cannot be locked, the view turns while the button is down
//
// Without a list everything is tried. --slow slows the processor down, --fps drops frames: a cheap phone. Prints one line a task: ok or not, what was measured, and the page's complaints.
import { createServer } from 'vite';
import { chromium } from 'playwright-core';
import { mkdirSync } from 'node:fs';
import { dirname, resolve } from 'node:path';

const argv = process.argv.slice(2), kind = ['pad', 'keys'].includes(argv[0]) ? argv[0] : 'touch', arg = {}, words = []; for (let i = 1; i < argv.length; i++) if (argv[i].startsWith('--')) { const n = argv[i + 1]; arg[argv[i].slice(2)] = n === undefined || n.startsWith('--') ? true : (i++, n); } else words.push(argv[i]);
process.on('uncaughtException', (e) => { if (e.code === 'EBUSY' || e.code === 'ENOENT') { console.log(`busy: ${e.path}`); return; } console.error(e); process.exit(1); });
const root = resolve(dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '../..').replace(/%20/g, ' '), touch = kind === 'touch', [, W, H, D] = String(arg.size || (touch ? '390x844@3' : '1280x720@1')).match(/(\d+)x(\d+)@?([\d.]*)/).map(Number), out = resolve(root, String(arg.out || '.cache/shots/hands')); mkdirSync(out, { recursive: true });
const server = arg.url ? null : arg.dist ? await (await import('../serve.mjs')).serve(resolve(arg.dist)) : await (await createServer({ root, configFile: resolve(root, 'vite.config.ts'), cacheDir: resolve(root, `.cache/vite/${process.pid}`), logLevel: 'error', server: { port: 20000 + Math.floor(Math.random() * 30000), hmr: false, watch: null } })).listen(), base = arg.url || (arg.dist ? server.url : server.resolvedUrls.local[0]).replace(/\/$/, '');
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] }), ctx = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: D || 1, hasTouch: touch, isMobile: touch }), page = await ctx.newPage(), said = new Map();
const note = (k, t) => { if (/X3595|WebGLProgram|X4008|X4000|GPU stall|favicon/.test(t)) return; const s = `${k}: ${t}`.slice(0, 260); said.set(s, (said.get(s) ?? 0) + 1); }; page.on('pageerror', (e) => note('pageerror', e.message)); page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') note(m.type(), m.text()); });
await page.addInitScript(() => { delete Element.prototype.requestPointerLock; }); // the mouse of whoever sits at this machine stays his
if (kind === 'pad') await page.addInitScript(() => { const g = { id: 'mock (STANDARD GAMEPAD)', index: 0, connected: true, mapping: 'standard', timestamp: 0, axes: [0, 0, 0, 0], buttons: Array.from({ length: 17 }, () => ({ pressed: false, touched: false, value: 0 })), vibrationActuator: { playEffect: async (_k, o) => { window.__buzz = (window.__buzz ?? 0) + o.duration; } } }; window.__pad = g; navigator.getGamepads = () => [g, null, null, null]; addEventListener('load', () => setTimeout(() => dispatchEvent(new Event('gamepadconnected')), 50)); });
if (arg.fps) await page.addInitScript((fps) => { const raf = window.requestAnimationFrame.bind(window); let next = 0; const q = []; const run = (t) => { if (t >= next - 2) { next = Math.max(next + 1000 / fps, t); const l = q.splice(0); for (const f of l) f.f(t); } if (q.length) raf(run); }; let id = 1; window.requestAnimationFrame = (f) => { q.push({ f, id }); if (q.length === 1) raf(run); return id++; }; window.cancelAnimationFrame = (i) => { const k = q.findIndex((e) => e.id === i); if (k >= 0) q.splice(k, 1); }; }, Number(arg.fps));
await page.addInitScript((lang) => { if (lang) localStorage.setItem('emory-campus:settings', JSON.stringify({ lang })); }, arg.lang || '');
const cdp = await ctx.newCDPSession(page), rest = (ms) => new Promise((r) => setTimeout(r, ms)), wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a)), clamp = (v, a, b) => Math.max(a, Math.min(b, v));

// ---- what one sees ----------------------------------------------------------------------------------------------------------------
const install = () => page.evaluate(() => {
  const G = window.__game, U = window.__ui, P = G.campus.player, ev = (window.__ev = []); for (const k of ['player:step', 'player:jump', 'player:land', 'player:climb', 'ride:on', 'ride:off', 'ride:bell', 'ride:bump', 'disc:throw', 'disc:catch', 'disc:drop', 'shuttle:board', 'shuttle:leave', 'shuttle:doors']) G.engine.events.on(k, (e) => ev.push({ k, t: performance.now(), e: JSON.parse(JSON.stringify(e ?? null)) }));
  let n = 0, last = 0; window.__frames = []; G.engine.onFrame(() => { const t = performance.now(); if (last) window.__frames.push(t - last); last = t; n++; }); const on = (q) => { const e = document.querySelector(q); return !!e && e.checkVisibility({ opacityProperty: true, visibilityProperty: true }); };
  window.__peek = () => { const p = G.engine.ctx.player, m = P.motor, pr = document.querySelector('.em-ui .prompt'), t = G.engine.systems.find((s) => s.name === 'play')?.talk?.() ?? null, a = G.engine.systems.find((s) => s.name === 'play')?.activity?.() ?? null, c = G.engine.camera; return { x: p.position.x, y: p.position.y, z: p.position.z, yaw: P.rig.yaw, pitch: P.rig.pitch, mode: p.mode, v: Math.hypot(p.velocity.x, p.velocity.z), up: p.grounded, sit: P.seated, ride: P.riding, first: P.firstPerson, screen: U.screen, prompt: on('.em-ui .prompt.on') ? pr.innerText.replace(/\s+/g, ' ').trim() : '', act: a?.id ?? null, value: a?.value?.en ?? '', talk: t ? { line: t.line.en, aside: !!t.aside, n: t.choices.length, leave: t.choices.findIndex((q) => q.leave), at: t.at?.() ?? null } : null, fov: c.fov, aspect: c.aspect, cam: c.position.toArray(), t: performance.now(), ground: G.engine.ctx.world.groundHeight(p.position.x, p.position.z) }; };
}); let late = false; const see = async () => { if (late) throw new Error('given up'); return page.evaluate(() => window.__peek()); }, events = (k, since = 0) => page.evaluate(([k, since]) => window.__ev.filter((e) => e.k === k && e.t > since), [k, since]), now = () => page.evaluate(() => performance.now()), shot = (name) => page.screenshot({ path: resolve(out, `${kind}_${name}.jpg`), type: 'jpeg', quality: 82, timeout: 15000 }).catch((e) => note('picture', e.message.split('\n')[0]));
/** Where a control lies, and whether a finger put there would really hit it. */
const spot = (sel) => page.evaluate((sel) => { const e = [...document.querySelectorAll(sel)].find((q) => q.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && q.getBoundingClientRect().width > 0); if (!e) return null; const r = e.getBoundingClientRect(), x = r.x + r.width / 2, y = r.y + r.height / 2, h = document.elementFromPoint(x, y); return { x, y, w: r.width, h: r.height, hit: !!h && (h === e || e.contains(h) || h.contains(e)), by: h ? `${h.tagName}.${h.className}` : 'nothing' }; }, sel);

/** Presses that met nothing. */ const missed = [];

// ---- hands ------------------------------------------------------------------------------------------------------------------------
class Thumbs {
  on = new Map(); L = 0; R = 0; lx = 0; ly = 0;
  points() { return [...this.on].map(([id, p]) => ({ id, x: p.x, y: p.y, radiusX: 9, radiusY: 9, force: 0.6 })); }
  async down(id, x, y) { this.on.set(id, { x, y }); await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: this.points() }); }
  async move(id, x, y) { const p = this.on.get(id); if (!p) return; p.x = x; p.y = y; await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: this.points() }); }
  /** The end names the finger that goes: with the list of those that stay, the browser would leave it on the glass. */
  async up(id) { const p = this.points().filter((q) => q.id === id); if (!this.on.delete(id)) return; await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: p }); }
  async tap(sel, ms = 70) { const s = typeof sel === 'string' ? await spot(sel) : sel, no = (why) => { missed.push(why); return why; }; if (!s) return no(`${sel}: not there`); if (s.hit === false) return no(`${sel}: covered by ${s.by}`); await this.down(7, s.x, s.y); await rest(ms); await this.up(7); return ''; }
  /** The left thumb: forward 0…1, beyond 1 a sprint; aside −1…1. */
  async go(y, x = 0, fast = false) {
    const R = fast ? 92 : 52, X = W * 0.2, Y = H * 0.74; if (!x && !y) { if (this.L) { this.L = 0; await this.up(1); } return; } const l = Math.max(1, Math.hypot(x, y)); if (!this.L) { this.L = 1; await this.down(1, X, Y); } await this.move(1, X + (x / l) * R, Y - (y / l) * R);
  }
  /** The right thumb slides until the view points where it should; it is put back to the middle before it runs off the glass. */
  async turn(e, p = 0) {
    if (Math.abs(e) < 0.03 && Math.abs(p) < 0.05) return; const dx = clamp(e * 70, -26, 26), dy = clamp(-p * 60, -14, 14); if (this.R && (this.lx + dx < W * 0.55 || this.lx + dx > W * 0.97 || this.ly + dy < H * 0.2 || this.ly + dy > H * 0.8)) { this.R = 0; await this.up(2); } if (!this.R) { this.R = 1; this.lx = W * (e > 0 ? 0.62 : 0.9); this.ly = H * 0.48; await this.down(2, this.lx, this.ly); } this.lx += dx; this.ly += dy; await this.move(2, this.lx, this.ly);
  }
  async still() { if (this.R) { this.R = 0; await this.up(2); } }
  async rest() { await this.go(0); await this.still(); for (const id of [...this.on.keys()]) await this.up(id); }
  jump(ms = 70) { return this.tap('.em-ui [data-hand=jump], .em-ui .tb.jump', ms); }
  use(ms = 70) { return this.tap('.em-ui .prompt.on', ms); }
  async hold() { const s = await spot('.em-ui .prompt.on'); if (!s) return 'no prompt'; if (!s.hit) return `prompt covered by ${s.by}`; this.hx = s.x; this.hy = s.y; await this.down(8, s.x, s.y); return ''; }
  /** Aims with the finger that holds the prompt. */ async slide(e, p = 0) { if (!this.on.has(8)) return; this.hx += clamp(e * 60, -20, 20); this.hy += clamp(-p * 50, -12, 12); await this.move(8, this.hx, this.hy); }
  letGo() { return this.up(8); }
  bell() { return this.tap('.em-ui [data-hand=bell], .em-ui .tb.bell'); }
  off() { return this.tap('.em-ui .quit.on, .em-ui [data-hand=off], .em-ui .tb.off'); } /* out of a game above at the right, off the bicycle beside the thumb */
  gestures() { return this.tap('.em-ui [data-hand=gesture]'); }
  gesture(i, id) { return this.tap(`.em-ui .gestures [data-gesture=${id}]`); }
  answer(i) { return this.tap(`.em-ui .tk-answers li:nth-child(${i + 1}) button`); }
  goOn() { return this.tap('.em-ui .tk-answers button'); }
  start() { return this.tap('.em-ui .btn.go'); }
  async close() { for (let i = 0; i < 20; i++) { const s = await spot('.em-ui .sh-x'); if (s?.hit) break; await rest(60); } /* it slides in first: nobody presses what he does not see yet */ return this.tap('.em-ui .sh-x'); }
  async brake(on) { await this.go(on ? -1 : 0); }
}
class Pad {
  set(i, on, v = on ? 1 : 0) { return page.evaluate(([i, on, v]) => { const b = window.__pad.buttons[i]; b.pressed = b.touched = on; b.value = v; }, [i, on, v]); }
  axes(...a) { return page.evaluate((a) => { a.forEach((v, i) => { if (v !== null) window.__pad.axes[i] = v; }); }, a); }
  async press(i, ms = 90) { await this.set(i, true); await rest(ms); await this.set(i, false); await rest(40); return ''; }
  /** Three quarters of the stick's way are a walk, its rim is a run. */ async go(y, x = 0, fast = false) { const k = fast ? 1 : 0.76; await this.axes(x * k, -y * k, null, null); await this.set(7, fast); }
  async turn(e, p = 0) { const f = (v) => (Math.abs(v) < 0.02 ? 0 : clamp(Math.sign(v) * (0.16 + Math.abs(v) * 1.1), -1, 1)); await this.axes(null, null, f(e), f(-p)); }
  async still() { await this.axes(null, null, 0, 0); }
  async rest() { await this.axes(0, 0, 0, 0); await this.set(7, false); await this.set(6, false); }
  jump(ms = 90) { return this.press(0, ms); } use(ms = 90) { return this.press(2, ms); }
  async hold() { await this.set(2, true); return ''; } slide(e, p) { return this.turn(e, p); } async letGo() { await this.set(2, false); await this.still(); }
  bell() { return this.press(1); } off() { return this.press(13); } gestures() { return this.press(5); }
  /** The cross moves along the row, X does it. */ async gesture(i) { for (let k = 0; k < i; k++) await this.press(15); return this.press(2); }
  async answer(i) { for (let k = 0; k < i; k++) await this.press(13); return this.press(0); } goOn() { return this.press(0); } start() { return this.press(0); } close() { return this.press(1); }
  async brake(on) { await this.set(6, on); }
}
/** Left hand on the keys, right hand on the mouse. */
class Keys {
  on = new Set(); slow = false; x = W / 2; y = H / 2; dragging = false;
  async key(code, on) { if (on === this.on.has(code)) return; if (on) this.on.add(code); else this.on.delete(code); await (on ? page.keyboard.down(code) : page.keyboard.up(code)); }
  async press(code, ms = 80) { await page.keyboard.down(code); await rest(ms); await page.keyboard.up(code); return ''; }
  async go(y, x = 0, fast = false) { const s = Math.max(Math.abs(x), Math.abs(y)) > 0.05 && Math.hypot(x, y) < 0.62; if (s !== this.slow && (x || y)) { this.slow = s; await this.press('KeyC', 20); } await this.key('KeyW', y > 0.38 || (y > 0.2 && Math.abs(x) < 0.4)); await this.key('KeyS', y < -0.38); await this.key('KeyD', x > 0.38); await this.key('KeyA', x < -0.38); await this.key('ShiftLeft', fast); }
  /** Before the edge of the window the hand goes back to the middle: with the button up, or in a jump that the game takes for a slip of the driver. */
  async turn(e, p = 0) {
    if (Math.abs(e) < 0.015 && Math.abs(p) < 0.03) return; const g = arg.drag ? 0.0042 : 0.0021, dx = clamp(e / g / 3, -90, 90), dy = clamp(-p / g / 3, -40, 40); if (this.x + dx < 60 || this.x + dx > W - 60 || this.y + dy < 60 || this.y + dy > H - 60) { if (arg.drag) await this.still(); this.x = W / 2; this.y = H / 2; await page.mouse.move(this.x, this.y); } if (arg.drag && !this.dragging) { this.dragging = true; await page.mouse.move(this.x, this.y); await page.mouse.down(); } this.x += dx; this.y += dy; await page.mouse.move(this.x, this.y);
  }
  async still() { if (this.dragging) { this.dragging = false; await page.mouse.up(); } }
  async rest() { await this.still(); for (const k of [...this.on]) await this.key(k, false); if (this.slow) { this.slow = false; await this.press('KeyC', 20); } }
  jump(ms = 80) { return this.press('Space', ms); } use(ms = 80) { return this.press('KeyE', ms); } async hold() { await page.keyboard.down('KeyE'); return ''; } slide(e, p) { return this.turn(e, p); } async letGo() { await page.keyboard.up('KeyE'); }
  bell() { return this.press('KeyB'); } off() { return this.press('KeyG'); } gestures() { return this.press('KeyQ'); } gesture(i) { return this.press(`Digit${i + 1}`); } answer(i) { return this.press(`Digit${i + 1}`); } goOn() { return this.press('KeyE'); }
  async start() { const s = await spot('.em-ui .btn.go'); if (!s) return 'no button to start'; await page.mouse.click(s.x, s.y); this.x = s.x; this.y = s.y; return ''; } close() { return this.press('Escape'); }
  async brake(on) { await this.key('KeyS', on); }
}
const hand = touch ? new Thumbs() : kind === 'keys' ? new Keys() : new Pad();

// ---- skills -----------------------------------------------------------------------------------------------------------------------
/** Walks to a point as one does: turn there, push on, slow down in front of it. `to` may be a function when the goal moves. */
async function walkTo(to, { near = 0.7, fast = false, max = 25, slow = 2.2, until = null } = {}) {
  const t0 = Date.now(); let s = await see(); while (Date.now() - t0 < max * 1000) { s = await see(); const g = typeof to === 'function' ? await to(s) : to; if (!g) break; const dx = g.x - s.x, dz = g.z - s.z, d = Math.hypot(dx, dz); if (d < near || (until && until(s, d))) { await hand.go(0); await hand.still(); return { ok: true, d, s, t: (Date.now() - t0) / 1000 }; } const e = wrap(Math.atan2(dx, -dz) - s.yaw); await hand.turn(e); const k = d < slow ? 0.55 : 1; if (Math.abs(e) > 1.1) await hand.go(0); else await hand.go(k * Math.cos(e), Math.sin(e) * k, (fast || d > 10) && d > 6 && Math.abs(e) < 0.6); await rest(30); } // far ways he runs
  await hand.rest(); return { ok: false, d: Math.hypot((typeof to === 'function' ? s.x : to.x) - s.x, (typeof to === 'function' ? s.z : to.z) - s.z), s, t: (Date.now() - t0) / 1000 };
}
/** Turns the view to a point. */
async function lookAt(p, max = 5) { const t0 = Date.now(); for (;;) { const s = await see(), g = typeof p === 'function' ? await p() : p, e = wrap(Math.atan2(g.x - s.x, -(g.z - s.z)) - s.yaw), v = g.y === undefined ? 0 : Math.atan2(g.y - s.y - 1.6, Math.hypot(g.x - s.x, g.z - s.z)) - s.pitch; if ((Math.abs(e) < 0.06 && Math.abs(v) < 0.1) || Date.now() - t0 > max * 1000) { await hand.still(); return Math.abs(e) < 0.1; } await hand.turn(e, v); await rest(30); } }
/** Waits until something is so; the last look. */
async function until(f, max = 10, every = 60) { const t0 = Date.now(); let s; do { s = await see(); const r = await f(s); if (r) return s; await rest(every); } while (Date.now() - t0 < max * 1000); return null; }
/** A place to begin: the only thing that is not done by hand. The picture stays dark for a moment after it. */
async function put(x, z, h = 0, y) { await hand.rest(); await page.evaluate(([x, z, h, y]) => window.__game.campus.player.teleport(x, z, h, y ?? undefined), [x, z, h, y]); await rest(1500); }
const world = (f, a) => page.evaluate(f, a), rows = [], r2 = (v) => (typeof v === 'number' ? +v.toFixed(2) : v);
async function task(name, f) { if (words.length && !words.join(',').split(',').includes(name)) return; const n0 = [...said.values()].reduce((a, b) => a + b, 0), t0 = Date.now(); let r; missed.length = 0; try { const job = f(); r = await Promise.race([job, rest(Number(arg.limit || 170) * 1000).then(() => ({ ok: false, why: 'took too long' }))]); if (r.why === 'took too long') { late = true; await Promise.race([job.catch(() => {}), rest(15000)]); late = false; } /* or it would go on pressing keys during the next one */ } catch (e) { late = false; r = { ok: false, why: `broke: ${e.message.split('\n')[0]}` }; } await hand.rest().catch(() => {}); if (await page.evaluate(() => document.querySelector('.em-ui')?.dataset.screen === 'sheet').catch(() => false)) await page.keyboard.press('Escape'); await shot(name); const n1 = [...said.values()].reduce((a, b) => a + b, 0), { ok, ...more } = r; rows.push({ name, ok }); console.log(`${ok ? 'ok ' : 'NOT'} ${name.padEnd(9)} ${((Date.now() - t0) / 1000).toFixed(0).padStart(3)} s  ${Object.entries(more).map(([k, v]) => `${k} ${typeof v === 'object' ? JSON.stringify(v) : r2(v)}`).join(', ')}${missed.length ? `  [missed: ${missed.join('; ')}]` : ''}${n1 > n0 ? `  [${n1 - n0} complaints]` : ''}`); }

// ---- the visit --------------------------------------------------------------------------------------------------------------------
const t0 = Date.now(); await page.goto(`${base}/index.html?test&quality=${arg.quality || 'mini'}${arg.query ? '&' + arg.query : ''}`, { waitUntil: 'commit' }); await page.waitForFunction(() => window.__ready, null, { timeout: 170000 }); const ready = await page.evaluate(() => window.__ready); if (arg.patch) { const said = await page.evaluate((await import('node:fs')).readFileSync(arg.patch, 'utf8')); if (said) console.log(typeof said === 'string' ? said : JSON.stringify(said)); } /* a change tried in the running page before it is asked for */ if (ready !== true) { console.log(ready); process.exit(1); } await install(); if (arg.drag) await page.evaluate(() => { window.__game.engine.onFrame(() => { window.__game.campus.input.locked = false; }); }); console.log(`${kind}, ${W}x${H}, ${arg.quality || 'mini'}${arg.slow ? `, processor/${arg.slow}` : ''}${arg.fps ? `, ${arg.fps} pictures a second` : ''}: open after ${((Date.now() - t0) / 1000).toFixed(0)} s`);
if (Number(arg.slow) > 1) await cdp.send('Emulation.setCPUThrottlingRate', { rate: Number(arg.slow) }); await rest(700);
const { default: visit } = await import('./visit.mjs'); await visit({ page, hand, see, walkTo, lookAt, until, put, world, task, events, now, rest, shot, spot, wrap, clamp, touch, kind, arg, W, H, note, cdp });
if (arg.after) console.log(await page.evaluate((await import('node:fs')).readFileSync(arg.after, 'utf8')));
const fr = await page.evaluate(() => window.__frames.slice(30).sort((a, b) => a - b)); console.log(`pictures: ${(1000 / fr[fr.length >> 1]).toFixed(0)} a second in the middle, slowest 5 % ${(1000 / fr[Math.floor(fr.length * 0.95)]).toFixed(0)}; ${rows.filter((r) => r.ok).length} of ${rows.length} done`); if (said.size) { console.log('the page complains:'); for (const [k, n] of [...said].slice(0, 14)) console.log(`  ${n}× ${k}`); }
await browser.close(); await server?.close(); process.exit(rows.some((r) => !r.ok) ? 1 : 0);
