import type { Game } from './game.ts';
import type { QualityTier } from './core/types.ts';
import type { UIHost } from './ui/host.ts';
import { loadSettings } from './ui/store.ts';
import { UISystem } from './ui/ui.ts';

/**
 * The page. The loading wall is up at once; the 3D world, a separate chunk, is built behind it.
 * Until the world exists the interface talks to stand-ins that remember what was asked.
 */
let game: Game | null = null;
const q = new URLSearchParams(location.search), app = document.getElementById('app')!, saved = loadSettings();
const asked = { sensitivity: saved.sensitivity, invertY: saved.invertY, fov: saved.fov, tier: ((q.get('quality') as QualityTier | null) ?? saved.quality) as QualityTier | 'auto', volume: { ...saved.volume } };
const need = (): Game => { if (!game) throw new Error('the campus is still loading'); return game; };

const host: UIHost = {
  avatars: () => need().avatars(), setAvatar: (id) => void game?.setAvatar(id), teleport: (x, z, h) => game?.campus.player.teleport(x, z, h),
  sky: { setTime: (h) => game?.sky?.setTime(h), setSeason: (s) => game?.sky?.setSeason(s), setWeather: (w, s) => game?.sky?.setWeather(w, s), get timeScale() { return game?.sky?.timeScale ?? 1; }, set timeScale(v) { if (game?.sky) game.sky.timeScale = v; } },
  quality: { get tier() { return game?.engine.tier ?? 'medium'; }, set: (t) => { asked.tier = t; game?.engine.setTier(t); } },
  capture: () => need().engine.capture(), interactable: () => game?.interactable() ?? null, setPaused: (on) => { if (game) game.engine.paused = on; },
  controls: {
    get sensitivity() { return asked.sensitivity; }, set sensitivity(v) { asked.sensitivity = v; if (game) game.campus.input.sensitivity = v; },
    get invertY() { return asked.invertY; }, set invertY(v) { asked.invertY = v; if (game) game.campus.input.invertY = v; },
    get fov() { return asked.fov; }, set fov(v) { asked.fov = v; if (game) game.campus.player.baseFov = v; },
    touchMove: (x, y, s) => game?.campus.input.touchMove(x, y, s), touchLook: (dx, dy) => game?.campus.input.touchLook(dx, dy), jump: () => game?.campus.input.fire('jump'), bell: () => game?.campus.input.fire('bell'), touchUse: (on) => game?.campus.input.touchUse(on),
  },
  photo: { enter() {}, exit() {}, get fov() { return game?.free.fov ?? 50; }, set fov(v) { if (game) game.free.fov = v; } }, // Game follows the 'ui:mode' event
  autopilot: (p) => game?.autopilot(p),
  audio: { play: (s) => game?.audio?.play(s), setVolume: (b, v) => { asked.volume[b] = v; game?.audio?.setVolume(b, v); }, piece: () => game?.audio?.piece() ?? null },
};

const ui = new UISystem(host); ui.mount(document.body);

function webgl2(): boolean { try { const gl = document.createElement('canvas').getContext('webgl2'); gl?.getExtension('WEBGL_lose_context')?.loseContext(); return !!gl; } catch { return false; } }

async function run(): Promise<void> {
  if (!webgl2()) { ui.fail('webgl'); return; }
  try {
    const { Game } = await import('./game.ts'); // three.js and the world
    const g = await Game.start(app, asked.tier, { progress: (done, total) => ui.setProgress(done, total), skip: new Set((q.get('skip') ?? '').split(',')) }); game = g;
    performance.mark('campus: before interface'); await ui.init(g.engine.ctx); performance.mark('campus: interface'); host.play = await g.play(ui); performance.mark('campus: gameplay'); g.engine.add(ui); g.say = (who, line) => ui.say(who, line); const { input, player } = g.campus;
    input.onAction((a) => ui.action(a)); input.onLockLost(() => ui.lockLost()); input.sensitivity = asked.sensitivity; input.invertY = asked.invertY; player.baseFov = asked.fov; g.engine.onFrame(() => { player.calm = ui.reduced; });
    await g.warm(); g.engine.start(); void g.loadAudio(asked.volume); await ui.ready(); performance.mark('campus: ready'); if (q.has('test')) Object.assign(window, { __game: g, __ui: ui, __ready: true });
  } catch (e) { console.error(e); if (q.has('test')) Object.assign(window, { __ready: `error: ${String((e as Error)?.stack ?? e)}` }); ui.fail(/WebGL|context/i.test(String(e)) ? 'webgl' : 'network'); }
}
void run();
