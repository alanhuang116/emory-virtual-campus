import './core/old.ts';
import type { Game, Light } from './game.ts';
import { speed } from './core/bench.ts';
import { again, curtain, forget, keep, type Here } from './core/here.ts';
import { part } from './core/line.ts';
import { keepOffline } from './core/offline.ts';
import { closes, device, fitTier, guessTier } from './core/quality.ts';
import type { QualityTier } from './core/types.ts';
import type { UIHost } from './ui/host.ts';
import { loadSettings, read, saveSettings, write } from './ui/store.ts';
import { UISystem } from './ui/ui.ts';
import { short } from './ui/where.ts';
import { cover, here as left, open, served, start, url, view } from './views/first.ts';
import type { Reason } from './views/pictures.ts';
import type { Tour } from './views/tour.ts';
import type { View } from './views/view.ts';

/**
 * The page. A picture of the campus is up already (src/views/first.ts, which has called this file); now comes the interface, and the 3D world, a separate chunk, is built behind both and takes the picture's place.
 * Until the world exists the interface talks to stand-ins that remember what was asked.
 */
let game: Game | null = null; /** The visitor has chosen another place than the start before the campus stood. */ let away: [x: number, z: number, heading?: number, y?: number] | null = null, stands = false; /** The browser has taken the graphics system from the page. */ let lost = false; /** He was on the campus a moment ago, in this tab, and is on his way back there. */ let here: Here | null = left;
const q = new URLSearchParams(location.search), app = document.getElementById('app')!, saved = loadSettings();
const asked = { sensitivity: saved.sensitivity, invertY: saved.invertY, fov: saved.fov, tier: (q.get('quality') as QualityTier | null) ?? saved.quality, volume: { ...saved.volume } };
if (q.has('test')) { // for tools that cannot listen from outside (tools/safari.mjs)
  const said: string[] = ((window as unknown as { __said: string[] }).__said = []), note = (s: unknown): void => { if (said.length < 40) said.push(String((s as Error)?.stack ?? s).slice(0, 400)); }, was = console.error.bind(console);
  addEventListener('error', (e) => note(e.message)); addEventListener('unhandledrejection', (e) => note(e.reason)); console.error = (...a: unknown[]) => { note(a.map((x) => String((x as Error)?.stack ?? x)).join(' ')); was(...a); };
}
/** The quality that the campus has been given. While it is being built, another one that he chooses is taken up between two steps (`suit`), never in the middle of one; from then on (`steady`) at once. */
let given = asked.tier, steady = false;
async function suit(g: Game): Promise<boolean> { if (given === asked.tier) return false; while (given !== asked.tier) await g.engine.setTier((given = asked.tier), false); return true; }
/** The quality that he had chosen himself is too much for this device: from now on the campus chooses by itself again, at the next start as well. An address that names a quality would ask for the same one again. */
function ease(): void { ui.ease(asked.tier as QualityTier); asked.tier = given = 'auto'; const u = new URL(location.href); if (u.searchParams.has('quality')) { u.searchParams.delete('quality'); history.replaceState(null, '', u); } }
const need = (): Game => { if (!game) throw new Error('the campus is still loading'); return game; };

const host: UIHost = {
  avatars: () => need().avatars(), setAvatar: (id) => void game?.setAvatar(id), teleport: (x, z, h, y) => { if (stands) game!.campus.player.teleport(x, z, h, y); else away = [x, z, h, y]; },
  fly: (x, z, h, y, look, roof) => (stands ? game!.fly(x, z, h, y, look, roof) : null), land: (w) => (stands ? game?.lander?.find(w) : undefined), get bounds() { return game?.campus.player.bounds; },
  sky: { setTime: (h) => game?.sky?.setTime(h), setSeason: (s) => game?.sky?.setSeason(s), setDay: (d) => game?.sky?.setDay(d), setWeather: (w, s, air) => game?.sky?.setWeather(w, s, air), get timeScale() { return game?.sky?.timeScale ?? 1; }, set timeScale(v) { if (game?.sky) game.sky.timeScale = v; } },
  quality: { get tier() { return game?.engine.tier ?? guessTier(device.speed?.name ?? ''); }, set: (t) => { asked.tier = t; if (steady) { given = t; void game!.engine.setTier(t); } } },
  capture: () => need().engine.capture(), interactable: () => game?.interactable() ?? null, get taken() { return game?.taken ?? false; }, setPaused: (on) => { if (game) game.engine.paused = on; },
  controls: {
    get sensitivity() { return asked.sensitivity; }, set sensitivity(v) { asked.sensitivity = v; if (game) game.campus.input.sensitivity = v; },
    get invertY() { return asked.invertY; }, set invertY(v) { asked.invertY = v; if (game) game.campus.input.invertY = v; },
    get fov() { return asked.fov; }, set fov(v) { asked.fov = v; if (game) game.campus.player.baseFov = v; },
    touchMove: (x, y, s) => game?.campus.input.touchMove(x, y, s), touchLook: (dx, dy) => game?.campus.input.touchLook(dx, dy), jump: () => game?.campus.input.fire('jump'), bell: () => game?.campus.input.fire('bell'), view: () => game?.campus.input.fire('view'), touchUse: (on) => game?.campus.input.touchUse(on),
    touchJump: (on) => game?.campus.input.touchJump(on), touchLookEnd: () => game?.campus.input.touchLookEnd(), touchPinch: (k) => game?.campus.input.touchPinch(k), touchLock: (on, sprint) => game?.campus.input.touchLock(on, sprint), lock: () => game?.campus.input.lock(),
    rumble: (a, b, ms) => game?.campus.input.rumble(a, b, ms), get going() { return game?.campus.input.going ?? false; }, get device() { return game?.campus.input.device ?? 'mouse'; },
    frame: (above, below) => { if (game) { const { rig } = game.campus.player; rig.above = above; rig.cover = below; } },
  },
  get drone() { return game?.drone?.sight; },
  photo: { enter() {}, exit() {}, get fov() { return game?.free.fov ?? 50; }, set fov(v) { if (game) game.free.fov = v; } }, // Game follows the 'ui:mode' event
  autopilot: (p) => game?.autopilot(p),
  audio: { play: (s) => game?.audio?.play(s), setVolume: (b, v) => { asked.volume[b] = v; game?.audio?.setVolume(b, v); }, piece: () => game?.audio?.piece() ?? null },
};

let shown = 0; document.addEventListener('visibilitychange', () => { shown = performance.now(); });
document.addEventListener('em:gpu-lost', (e) => { // the page starts again by itself and leads back to the same spot; the third time within five minutes it does so in pictures, which any device can draw
  lost = true; const lighter = (): boolean => { const ok = (e as CustomEvent<() => boolean>).detail(); if (ok && asked.tier !== 'auto') ease(); return ok; }; // a telephone takes it from a page that wants too much, and so does any device that does it twice: then a lighter quality comes next
  if (!stands) { e.stopImmediatePropagation(); if (remembers && again() === 1 && lighter()) { noteView(); location.reload(); } else toPictures('lost'); return; } // while it is being built: this device has not got what it takes, unless a lighter quality does
  if (!game || !remembers) return; e.stopImmediatePropagation(); const more = again(); if (more > 1 || (closes() && !document.hidden && performance.now() - shown > 3e3 /* not while he was looking at something else */)) lighter(); const go = (): void => { if (more) location.reload(); else toPictures('lost'); }; if (ui.started) { remember(game); curtain(); ui.leaving(); } setTimeout(() => { if (document.hidden) document.addEventListener('visibilitychange', go, { once: true }); else go(); }, 1000);
});
const ui = new UISystem(host); ui.tells = !q.has('test') || q.has('tell'); if (view) picture(view); else if (here) ui.early = (inside) => { if (!inside) home(); }; ui.mount(document.body); if (here) ui.resume();

/** The visitor looks about in the picture as he will on the campus: his settings hold for it too. */
function picture(v: View): void {
  v.rest = false; v.wish = { get calm() { return ui.reduced; }, get fov() { return ui.settings.fov; }, get sensitivity() { return ui.settings.sensitivity; }, get invertY() { return ui.settings.invertY; } };
  ui.early = (inside) => { if (inside) { v.enter(!q.has('test') && !ui.touch); void ways(v); } else v.leave(); }; v.onLeave = () => ui.lockLost(); v.pass = (dx, dy, touch) => { if (touch) game?.campus.input.touchLook(dx, dy); };
}
/** He need not wait where he is: W, or a tap on an arrow, leads on to the next picture until the campus stands (src/views/tour.ts). */
let tour: Tour | null = null;
async function ways(v: View): Promise<void> {
  if (tour) return; const m = await import('./views/tour.ts').catch(() => null); if (!m || tour || v.taken || v !== view || ui.pictures) return;
  tour = new m.Tour(m.stops(start), v, url, { ...m.signs((id) => { const p = ui.place(id); return p && short(p); }), missing: () => undefined }); tour.ahead = false; // the line belongs to the campus
}

/** On his way back he would rather see the start page: the usual beginning, while the campus goes on loading. */
function home(): void { here = null; forget(); game?.begin(); const v = open(); if (v) picture(v); else ui.early = null; void cover?.fade(0.5); }

/** For tools: with `?test` every visit begins at the beginning, with `?test=back` it does not. */
const remembers = !q.has('test') || q.get('test') === 'back', /** Noted in this tab: why it has to make do with the pictures. src/views/first.ts reads it too. */ WHY = 'campus.why';
/** Keeps in this tab where he is and what hangs in the sky. `picture`: also what he sees. */
function remember(g: Game, picture = false): void {
  const { env, player: { position: p } } = g.engine.ctx, { yaw, pitch } = g.campus.player; if (ui.started && stands) keep({ x: p.x, y: p.y, z: p.z, yaw, pitch, hour: env.hour, day: env.dayOfYear, season: env.season, weather: env.weather, timeScale: g.sky?.timeScale ?? 1, live: ui.settings.live, playing: true }, picture ? g.glimpse() : undefined);
}
/** What is still to be noted when he leaves. The engine gives the graphics card back right after that (Engine.leave), and the note holds a picture: so this has to hear of it first. */
let gone = (): void => undefined; addEventListener('pagehide', () => gone());
function watch(g: Game): void {
  if (!remembers) return; let last = -1e9; gone = () => { const t = performance.now(); if (lost || t - last < 1000) return; last = t; remember(g, true); };
  setInterval(() => { if (!document.hidden && !lost) remember(g); }, 5000); document.addEventListener('visibilitychange', () => { if (document.hidden) gone(); });
}

/** From now on a jump to a place that takes long to arrive goes through a small picture of it instead of through darkness. */
async function bridge(g: Game): Promise<void> {
  const { Bridge } = await part(() => import('./views/bridge.ts')), { stops } = await part(() => import('./views/tour.ts')), { camera, ctx } = g.engine, d = camera.position.clone();
  g.bridge = new Bridge(stops(start), url, ctx.env, () => { camera.getWorldDirection(d); return { yaw: Math.atan2(d.x, -d.z), pitch: Math.asin(Math.max(-1, Math.min(1, d.y))) }; }, { get calm() { return ui.reduced; }, get fov() { return asked.fov; }, sensitivity: 1, invertY: false });
}

/** Safari without a graphics card hands out contexts that are lost from the beginning: those do not count. */
function webgl2(): boolean { try { const gl = document.createElement('canvas').getContext('webgl2'), alive = !!gl && !gl.isContextLost(); gl?.getExtension('WEBGL_lose_context')?.loseContext(); return alive; } catch { return false; } }

/** Whoever has not asked for the living campus himself gets the pictures on a device where it would only stumble. (Tools always get what they have come for.) */
const spare = (): boolean => asked.tier === 'auto' && !read('walk', false) && (!q.has('test') || q.get('view') === 'auto'), SLOW = 'the living campus is too slow here';
/** The living campus stands behind the picture and takes its place: the same spot, the same direction, seen first through the picture and then alone. Whoever has turned round, or gone on to another picture, meanwhile finds himself there. */
async function takeOver(g: Game, usual: Light | null): Promise<void> {
  const { engine, campus: { player } } = g, d = engine.camera.position.clone(); let led = false, over = false;
  const proof = async (): Promise<void> => { await g.seen(3); if (!(await g.shows())) throw new Error('WebGL: the campus is drawn, but nothing is to be seen'); }, measure = async (): Promise<void> => { await g.measure(spare()); if (engine.hopeless && spare()) { engine.stop(); throw new Error(SLOW); } if (await suit(g)) await g.measure(); steady = true; }; // then he gets the pictures: nobody fades into black, or into a picture that moves twice a second
  if (here) { g.stand(null, here.yaw, here.pitch); stands = true; g.covered = true; engine.start(); await proof(); await measure(); if (here) { g.covered = false; ui.ready(); await cover!.fade(ui.reduced ? 0.2 : 0.6); return; } stands = false; } // and if he has turned to the start page meanwhile:
  if (usual) { g.stand(); await g.light(usual, true); } const v = view;
  if (!v || away) { g.stand(); stands = true; if (away) { const [x, z, heading, up] = away, a = ui.landing({ x, y: -z, heading, up }); player.teleport(a.x, -a.y, a.heading, a.up); } g.covered = !!v; engine.start(); await proof(); await measure(); g.covered = false; ui.ready(); await v?.fade(0.5); return; }
  const stand = (): void => g.stand(v.pose, v.pose.yaw, v.pose.pitch); let at = v.at; g.covered = true; stand();
  engine.onFrame((dt) => {
    if (over) return; if (!led) { player.yaw = v.pose.yaw; player.pitch = v.pose.pitch; return; }
    const c = engine.camera; c.getWorldDirection(d); v.follow({ x: c.position.x, y: c.position.y, z: c.position.z, yaw: Math.atan2(d.x, -d.z), pitch: Math.asin(Math.max(-1, Math.min(1, d.y))), fov: c.fov }, dt);
  });
  engine.start(); await proof(); performance.mark('campus: drawn'); await measure(); performance.mark('campus: measured'); v.rest = true; tour?.halt(); for (; at !== v.at || v.moving; await g.seen(8)) { at = v.at; if (!v.moving) stand(); } // measuring alone takes some twenty pictures: by then the eye has got used to the light
  led = stands = true; while (v.arriving > 0) await new Promise((f) => setTimeout(f, 16)); g.covered = false; ui.ready(); for (const code of v.held) document.body.dispatchEvent(new KeyboardEvent('keydown', { code, bubbles: true })); /* he walks on without pressing the key again */ performance.mark('campus: handed over'); await v.fade(ui.reduced ? 0.2 : 0.5); over = true; tour?.dispose(); tour = null;
}

// ---- the campus in pictures: where there can be no living one ----
/** Before the campus stands: where he is among the pictures, for the page that comes next. */
function noteView(): void { const v = view; if (v && ui.el.dataset.screen === 'look') keep({ x: v.pose.x, z: v.pose.z, yaw: v.pose.yaw, pitch: v.pose.pitch, hour: 10.5, day: 295, season: 'autumn', weather: 'partly', timeScale: 1, live: ui.settings.live, playing: true }, lost ? undefined : v.glimpse()); }
/** The page starts again, in pictures: what the living campus holds of the memory has to go first. This tab stays with them, also when a telephone has closed it in the background, until he asks for the living campus. The address does not say so: whoever gets it from him comes to the living one. */
function toPictures(why: Reason): void {
  const u = new URL(location.href), p = u.searchParams; p.delete('quality'); write('walk', false); try { sessionStorage.setItem(WHY, why); } catch { p.set('view', 'pictures'); /* nothing can be noted here */ }
  if (remembers) { if (game && stands) remember(game, !lost && why !== 'weak'); else noteView(); } history.replaceState(null, '', u); location.reload();
}
/** And from there to the living campus: he has asked for it, so it comes even if this device seems too weak. */
function toCampus(tier: QualityTier | 'auto'): void { const s = loadSettings(), u = new URL(location.href); if (s.quality !== tier) saveSettings({ ...s, quality: tier }); write('walk', true); try { sessionStorage.removeItem(WHY); } catch { /* it was not noted either */ } document.dispatchEvent(new Event('campus:leave')); u.searchParams.delete('view'); history.replaceState(null, '', u); location.reload(); }
/** Whether this tab has to make do with them, and why. In the address only tools ask for them. */
function asksForPictures(): Reason | null {
  const named = q.get('view') === 'pictures'; try { return (sessionStorage.getItem(WHY) as Reason | null) ?? (named && q.has('test') ? 'wish' : null); } catch { return named ? 'wish' : null; }
}
async function pictures(reason: Reason): Promise<void> {
  const v = view ?? open(!!here); if (!v) { ui.fail(reason === 'line' ? 'network' : 'webgl'); return; } picture(v); ui.early = (inside) => { if (inside) v.enter(false); else { v.leave(); if (here) { here = null; forget(); void cover?.fade(0.5); } } }; if (document.pointerLockElement === v.el) document.exitPointerLock(); tour?.dispose(); tour = null;
  const able = reason !== 'webgl' && typeof WebAssembly === 'object' && (reason !== 'wish' || v.modern || webgl2()), { startViews } = await part(() => import('./views/pictures.ts')), t = await startViews({ ui, host, view: v, first: start, url, reason, here, remembers, living: able ? toCampus : null });
  stands = true; await cover?.fade(ui.reduced ? 0.2 : 0.6); performance.mark('campus: ready'); if (!q.has('test') || q.has('keep')) setTimeout(() => void keepOffline(), 15e3); if (q.has('test')) Object.assign(window, { __ui: ui, __view: v, __tour: t, __speed: device.speed, __ready: true });
}

async function run(): Promise<void> {
  await served; if (here?.live) ui.settings.live = true; /* the same visit goes on */ const asks = asksForPictures(); if (asks) { await pictures(asks).catch((e: unknown) => { console.error(e); ui.fail('network'); }); return; } if (ui.settings.live) ui.live.start(); const world = part(() => import('./game.ts')); world.catch(() => undefined); // the picture comes first, then three.js and the world
  // While that is on its way: how fast is this device? The answer chooses the quality, and the make of one that the visitor has chosen himself. (Tools name one in the address, and get it as it is, or with &light as weaker devices do.)
  if (q.has('light')) device.light = q.get('light') !== '0'; let no: Reason | null = null; if (asked.tier === 'auto' || !q.has('quality')) { device.speed = await speed(); if (!device.speed) no = 'webgl'; else if (spare() && (fitTier(device.speed).weak || Date.now() - read('slow', 0) < 7 * 864e5 /* it has been tried here */)) no = 'weak'; } else if (!view?.modern && !webgl2()) no = 'webgl'; if (typeof WebAssembly !== 'object') no = 'webgl'; // the pictures on walls and lawns are unpacked by such a program
  if (no) { await pictures(no).catch((e: unknown) => { console.error(e); ui.fail('webgl'); }); return; }
  try {
    const { Game } = await world;
    const g = await Game.start(app, (given = asked.tier), { progress: (done, total) => ui.setProgress(done, total), skip: new Set((q.get('skip') ?? '').split(',')), at: here }); game = g; if (g.engine.eased) ease(); await suit(g); if (q.has('test')) Object.assign(window, { __engine: g.engine }); if (!here) g.begin(); const usual = here && await g.light(here);
    performance.mark('campus: before interface'); await ui.init(g.engine.ctx); performance.mark('campus: interface'); const today = await ui.live.first(2500); if (today) { const l = { hour: today.hour, day: today.day, timeScale: 1, weather: today.weather ?? g.engine.ctx.env.weather, air: today.air }; await g.light(l); if (usual) Object.assign(usual, l); } host.play = await g.play(ui); performance.mark('campus: gameplay'); g.engine.add(ui); g.say = (who, line) => ui.say(who, line); const { input, player } = g.campus;
    input.onAction((a) => ui.action(a)); input.onLockLost(() => ui.lockLost()); input.sensitivity = asked.sensitivity; input.invertY = asked.invertY; player.baseFov = asked.fov; g.engine.onFrame(() => { player.calm = ui.reduced; });
    while (!(await g.warm(spare(), () => given !== asked.tier)) || given !== asked.tier) await suit(g); if (lost) return; if (g.engine.hopeless && spare()) throw new Error(SLOW); void g.loadAudio(asked.volume); await takeOver(g, usual); performance.mark('campus: ready'); watch(g); if (!q.has('test') || q.get('view') === 'auto') setTimeout(() => void bridge(g).catch(() => undefined), 4e3); if (!q.has('test') || q.has('keep')) setTimeout(() => void keepOffline(), 15e3); if (q.has('test')) Object.assign(window, { __game: g, __ui: ui, __speed: device.speed, __ready: true });
  } catch (e) {
    if (lost || game?.engine.taken()) return; // whatever has failed: the page is on its way to a lighter quality, or to the pictures (em:gpu-lost)
    const slow = (e as Error)?.message === SLOW; if (slow) { write('slow', Date.now()); console.info(SLOW, game?.engine.looks); } else console.error(e); if (q.has('test')) Object.assign(window, { __ready: `error: ${String((e as Error)?.stack ?? e)}` }); const gl = /WebGL|context/i.test(String(e)), why = slow ? 'weak' : gl ? 'webgl' : 'line'; if (!ui.ctx) try { await pictures(why); return; } catch (e) { console.error(e); } else if (remembers) { toPictures(why); return; } /* the interface stands in the living campus already, so the page starts again */ ui.fail(gl ? 'webgl' : 'network');
  }
}
void run();
