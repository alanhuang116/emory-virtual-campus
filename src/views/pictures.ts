import { voices } from '../audio/voices.ts';
import './pictures.css';
import MANIFEST from 'virtual:assets';
import { Events } from '../core/events.ts';
import { keep, type Here } from '../core/here.ts';
import { part, retry } from '../core/line.ts';
import type { EnvironmentState, GameContext, GameEvents, QualityTier } from '../core/types.ts';
import { h, retranslate } from '../ui/dom.ts';
import type { Text, UIAction, UIHost } from '../ui/host.ts';
import { icon } from '../ui/icons.ts';
import type { Key } from '../ui/i18n.ts';
import { pick } from '../ui/i18n.ts';
import type { UISystem } from '../ui/ui.ts';
import { short } from '../ui/where.ts';
import GROUND from './ground.json';
import { AXES, turned, type Pose } from './paint.ts';
import { EDGE, GRID, metres, type Place } from './pano.ts';
import { signs, stops, Tour, type Stop } from './tour.ts';
import type { Files, View } from './view.ts';

/** Why the campus comes in pictures: the address asks for them (tools), a browser without WebGL 2, a device that would stutter, a graphics system that gave up while the campus was being built or again and again afterwards, or a living campus that did not arrive. */
export type Reason = 'wish' | 'webgl' | 'weak' | 'lost' | 'line';
const WHY: Record<Reason, Text> = {
  wish: { en: 'You see the campus in pictures: all around, from place to place.', zh: '这是图片版校园：可以环顾四周，从一处走到另一处。' },
  webgl: { en: 'This browser cannot draw the campus in 3D, so here it is in pictures, all around and from place to place.', zh: '这个浏览器无法绘制三维校园，因此这里以图片呈现：可以环顾四周，从一处走到另一处。' },
  weak: { en: 'So that everything runs smoothly on this device, you see the campus in pictures, all around and from place to place.', zh: '为了在这台设备上保持流畅，校园以图片呈现：可以环顾四周，从一处走到另一处。' },
  lost: { en: 'The graphics system of this device has stopped, so here the campus is in pictures, all around and from place to place.', zh: '这台设备的图形系统中断了，因此这里以图片呈现：可以环顾四周，从一处走到另一处。' },
  line: { en: 'The 3D campus has not arrived. Until it does, here it is in pictures, all around and from place to place.', zh: '三维校园没有加载完成。您可以先看图片版：环顾四周，从一处走到另一处。' },
};
const WORDS = { missing: { en: 'This picture has not arrived. Check your connection and try again.', zh: '这里的图片没有加载成功，请检查网络后再试。' }, hint: { en: 'Swipe to look around, tap an arrow to go on.', zh: '滑动环顾四周，点按箭头前进。' } } satisfies Record<string, Text>;

export interface Start {
  ui: UISystem; host: UIHost; view: View; /** The start, whose pictures lie elsewhere, as it stands in `view`. */ first: Place & { files: Files; sheet: string }; url(name: string): string; reason: Reason;
  /** He was on the campus a moment ago: here. */ here: Here | null; /** Where he is is kept in this tab. */ remembers: boolean;
  /** To the living campus, at the same spot; null: this device has none. */ living: ((tier: QualityTier | 'auto') => void) | null;
}

/** The light of all pictures: what a first visitor finds. */
const SKY = { hour: 10.5, dayOfYear: 295, season: 'autumn', weather: 'partly', sunElevation: 0.6, night: 0, cloudCover: 0.4, wind: { x: 2.2, y: 0, z: 1.3 }, rain: 0, snowfall: 0, wetness: 0, snowCover: 0, fog: 0, exposure: 1 } as unknown as EnvironmentState;
const EYES = 1.72, KEYS: Readonly<Record<string, UIAction>> = { KeyM: 'map', KeyH: 'help', KeyG: 'guide', KeyE: 'use', KeyN: 'names', KeyZ: 'range' };
const clamp = (v: number, a: number, b: number): number => (v < a ? a : v > b ? b : v);

/** As much of a vector of three.js as the interface asks for. */
class V {
  constructor(public x = 0, public y = 0, public z = 0) {}
  set(x: number, y: number, z: number): this { this.x = x; this.y = y; this.z = z; return this; } copy(v: V): this { return this.set(v.x, v.y, v.z); } clone(): V { return new V(this.x, this.y, this.z); }
  multiplyScalar(k: number): this { return this.set(this.x * k, this.y * k, this.z * k); } length(): number { return Math.hypot(this.x, this.y, this.z); }
}

/** Height of the ground, from one number every fifteen metres: enough for the names over the houses. */
const land = Uint8Array.from(atob(GROUND.data), (c) => c.charCodeAt(0)), rows = land.length / GROUND.cols;
function ground(x: number, z: number): number {
  const { cols, step } = GROUND, u = clamp((x - GROUND.x0) / step, 0, cols - 1.001), v = clamp((z - GROUND.z0) / step, 0, rows - 1.001), i = u | 0, j = v | 0, a = u - i, b = v - j, at = (m: number, n: number): number => land[n * cols + m];
  return GROUND.low + GROUND.unit * ((at(i, j) * (1 - a) + at(i + 1, j) * a) * (1 - b) + (at(i, j + 1) * (1 - a) + at(i + 1, j + 1) * a) * b);
}
/** How far one sees from a place in this direction (of length one): its pictures know it for 64 x 64 points each. */
function sight(p: Place, far: Uint8Array, v: V): number {
  const c = turned([v.x, v.y, v.z], -p.yaw), dot = (a: readonly number[]): number => a[0] * c[0] + a[1] * c[1] + a[2] * c[2]; let f = 0, k = 0; AXES.forEach((a, i) => { const q = dot(a[2]); if (q > k) { k = q; f = i; } });
  const x = dot(AXES[f][0]) / k, y = dot(AXES[f][1]) / k, cell = (q: number): number => clamp(Math.floor((q / EDGE / 2 + 0.5) * GRID), 0, GRID - 1); return metres(far[(f * GRID + cell(-y)) * GRID + cell(x)]) * Math.hypot(1, x, y);
}

/** The files of the interface. Over a bad line they are asked for again, as those of the living campus are (src/core/assets.ts). */
const file = (path: string): string => `${import.meta.env.BASE_URL}assets/${path}${MANIFEST[path] ? `?${MANIFEST[path][1]}` : ''}`;
async function get(path: string): Promise<ArrayBuffer> {
  for (let n = 1; ; n++) { let bad: unknown, none = false; try { const r = await fetch(file(path)); if (r.ok) return await r.arrayBuffer(); none = r.status === 404; bad = new Error(`${path}: HTTP ${r.status}`); } catch (e) { bad = e; } const next = none ? 'no' : await retry(n); if (next === 'no') throw bad; if (next === 'anew') n = 0; }
}
/** Some servers have unpacked a .gz file already, so look at the first two bytes instead of the name. `size`: once unpacked, if it is known. */
async function unpack(b: ArrayBuffer, size?: number): Promise<ArrayBuffer> {
  const u = new Uint8Array(b); if (u[0] !== 0x1f || u[1] !== 0x8b) return b; if (typeof DecompressionStream === 'function') return new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  const o = await (await part(() => import('../core/inflate.ts'))).gunzip(u, size); return o.length === o.buffer.byteLength ? (o.buffer as ArrayBuffer) : (o.slice().buffer as ArrayBuffer); // an old Safari
}
const assets = { url: file, json: async (path: string) => JSON.parse(new TextDecoder().decode(await get(path))) as unknown, bytes: async (path: string) => unpack(await get(path), MANIFEST[path]?.[2]) };

/**
 * The campus in pictures as the whole visit: for devices that cannot show the living campus. Nobody can choose it. The same interface stands before it, with the same map, places, routes and walks;
 * it talks to a stand-in for the game that knows where the lens is and what the pictures show. What only the living campus can do is not offered.
 */
export async function startViews(o: Start): Promise<Tour> {
  const { ui, host, view, here } = o, events = new Events(), eye = new V(), feet = new V(), speed = new V(), turn = { x: 0, y: 0, z: 0, w: 1 }, player = { position: feet, velocity: speed, heading: 0, mode: 'walk', grounded: true, avatar: '' }, camera = { position: eye, quaternion: turn, matrixWorld: { elements: new Float32Array(16) }, fov: 62 };
  let mode: GameEvents['ui:mode']['mode'] = 'menu', sound: { update(dt: number): void } | null = null, trod = 0, left = false, awake = 0, quick = false, timer = 0, seen = performance.now(), version = -1;
  const again = o.living; ui.inPictures(WHY[o.reason], again && (() => again('auto')), WORDS.hint); view.grab = true; if (o.reason === 'weak' || o.reason === 'line') void view.regain(); // the graphics system has nothing else to do any more

  // ---- where the lens is ----
  const look = (p: Pose): void => {
    const now = performance.now(), v = view.pace, y = -p.yaw / 2, q = p.pitch / 2; speed.set(v, 0, 0); eye.set(p.x, p.y, p.z); feet.set(p.x, p.y - EYES, p.z); player.heading = (p.yaw * 180) / Math.PI; camera.fov = p.fov;
    turn.x = Math.cos(y) * Math.sin(q); turn.y = Math.sin(y) * Math.cos(q); turn.z = -Math.sin(y) * Math.sin(q); turn.w = Math.cos(y) * Math.cos(q); wake(now);
    const m = camera.matrixWorld.elements, sy = Math.sin(p.yaw), cy = Math.cos(p.yaw), sp = Math.sin(p.pitch), cp = Math.cos(p.pitch); m.set([cy, 0, sy, 0, -sy * sp, cp, cy * sp, 0, -sy * cp, -sp, cy * cp, 0, p.x, p.y, p.z, 1]); // which way his ears are turned
    if (v && now - trod > 500 / v * (0.85 + 0.5 * v)) { trod = now; left = !left; events.emit('player:step', { surface: tour.at.on ?? 'concrete', speed: v, left, position: feet } as unknown as GameEvents['player:step']); } // the length of a step as in src/player/camera.ts
  };
  const was = view.onDraw; view.onDraw = (p) => { was?.(p); look(p); }; const tour = new Tour(stops(o.first), view, o.url, { ...signs((id) => { const p = ui.place(id); return p && short(p); }), missing: () => ui.toast(pick(WORDS.missing), 'offline') });
  const ctx = {
    env: SKY, player, camera, events, assets, quality: { tier: 'low' }, time: { now: 0, dt: 0, frame: 0 },
    world: { groundHeight: ground, floorHeight: ground, surfaceAt: () => 'concrete', resolveCapsule: () => false, groundNormal: (_x: number, _z: number, n: V) => n.set(0, 1, 0), raycast(_from: V, to: V, most: number) { const far = view.far(tour.at), d = far ? sight(tour.at, far, to) : most; return d < most ? { distance: d, point: eye.clone().set(eye.x + to.x * d, eye.y + to.y * d, eye.z + to.z * d) } : null; } },
  } as unknown as GameContext;

  // ---- what the interface asks for ----
  const face = (x: number, z: number, from: { x: number; z: number }): number => Math.atan2(x - from.x, from.z - z);
  Object.assign(host, {
    avatars: () => [], setAvatar: () => undefined, interactable: () => null, setPaused: () => undefined, capture: () => Promise.reject(new Error('there is no camera')), sky: { setTime() {}, setSeason() {}, setDay() {}, setWeather() {}, timeScale: 1 }, photo: { enter() {}, exit() {}, fov: 50 }, controls: { sensitivity: 1, invertY: false, fov: 62, touchMove() {}, touchLook() {}, jump() {}, device: 'mouse' },
    quality: { tier: 'low', set: (t) => again?.(t) },
    /** To the picture that lies nearest; from there he looks at what he would have seen from the spot itself. */
    teleport(x, z, heading) { const to = tour.nearest(x, z), a = ((heading ?? 0) * Math.PI) / 180, off = Math.hypot(to.x - x, to.z - z); void tour.jump(to, heading === undefined ? undefined : off < 3 ? a : face(x + Math.sin(a) * 18, z - Math.cos(a) * 18, to)).then(() => { events.emit('player:teleport', { x: to.x, z: to.z, heading }); }); },
    autopilot(path) { const g = path && ui.guide.target; if (!g) tour.halt(); else void tour.walk(tour.way(tour.at, tour.nearest(g.x, g.z), path)); },
  } satisfies Partial<UIHost>);
  let shown = '';
  /** The arrow that belongs to the route he follows, and a look in its direction, once at every place, when it lies outside the picture. Where no picture lies nearer to the goal he has arrived. */
  const lead = (): void => {
    version = ui.guide.version; const g = ui.guide.target; if (!g) { tour.guide(null); return; } const goal = tour.nearest(g.x, g.z), way = goal === tour.at ? [] : tour.way(tour.at, goal, ui.guide.points);
    if (way.length) { tour.guide(way[0]); const yaw = face(way[0].x, way[0].z, tour.at), half = Math.atan((Math.tan((camera.fov * Math.PI) / 360) * view.width) / view.height), off = yaw - view.heading, now = `${g.id} ${tour.at.id}`; if (!view.moving && now !== shown) { shown = now; if (Math.cos(off) < Math.cos(half * 0.75)) view.turnTo(yaw); } return; } tour.guide(null); if (view.moving) return; ui.guide.finish(); version = ui.guide.version;
  };
  /** He is there, perhaps while he is still gliding: a look at the door, or at the thing itself. */
  let goal: { cx: number; cz: number } | null = null; const there = (): void => { if (goal && !view.moving) { view.turnTo(face(goal.cx, goal.cz, tour.at)); goal = null; } };
  tour.onArrive = () => { speed.set(0, 0, 0); ui.known(); lead(); there(); }; view.onHold = () => { ui.action('names'); ui.action('namesOff'); }; // like a short tap on N: the names stay for some seconds
  events.on('ui:mode', (e) => { mode = e.mode; if (mode === 'play') view.enter(false); else view.leave(); wake(performance.now() + 600); }); events.on('lang:changed', () => { tour.tell(); label(); });
  addEventListener('keydown', (e) => { wake(performance.now() + 900); const a = KEYS[e.code]; if (mode !== 'play' || !a || e.repeat || e.ctrlKey || e.metaKey || e.altKey) return; e.preventDefault(); ui.action(a); }); addEventListener('keyup', (e) => { if (e.code === 'KeyN') ui.action('namesOff'); wake(performance.now() + 900); });
  for (const n of ['pointerdown', 'pointermove', 'pointerup'] as const) addEventListener(n, () => wake(performance.now() + 500), { passive: true });
  // With a mouse there is something to point at, and nothing on the screen says how to get to the map and the menu.
  const button = (name: 'map' | 'menu', key: Key, a: UIAction): HTMLButtonElement => h('button', { type: 'button', class: 'vw-tool', 'data-ta': key, 'data-a': a, onclick: () => ui.action(a) }, icon(name), h('span')), bar = h('div', { class: 'vw-bar' }, button('map', 'hud.map', 'map'), button('menu', 'hud.menu', 'pause'));
  const label = (): void => { for (const b of bar.children) (b.lastElementChild as HTMLElement).textContent = b.getAttribute('aria-label'); };

  // ---- the signs over the picture: in every frame while something moves, else ten times a second ----
  function wake(until: number): void { awake = Math.max(awake, until); if (!quick) { quick = true; clearTimeout(timer); requestAnimationFrame(step); } }
  function step(): void {
    const now = performance.now(), dt = Math.min(0.1, (now - seen) / 1000); seen = now; if (ui.guide.version !== version && !view.moving) lead(); ui.update(dt); sound?.update(dt); quick = now < awake + 250 && !document.hidden; if (quick) requestAnimationFrame(step); else { speed.set(0, 0, 0); timer = window.setTimeout(step, document.hidden ? 1000 : 100); }
  }

  /** Birds, the wind in the leaves, his steps and now and then a piece of light music, as on the living campus. All that comes when the pictures of this place are there, and not at all over a slow line: the pictures are more important. */
  const hear = async (): Promise<void> => {
    const line = (navigator as { connection?: { effectiveType?: string; saveData?: boolean } }).connection; if (line?.saveData || /2g|3g/.test(line?.effectiveType ?? '')) return; let quick: boolean | null; while ((quick = tour.quick()) === null) { await new Promise((f) => setTimeout(f, 700)); await tour.settled(); } if (!quick) return;
    try {
      const { AudioSystem } = await part(() => import('../audio/audio.ts')), a = new AudioSystem(); await a.init(ctx); host.audio = { play: (s) => a.play(s), setVolume: (b, v) => a.setVolume(b, v), piece: () => a.piece() }; sound = a; voices.attach(a); ui.silent = false; ui.save(() => undefined); /* the volumes */
      events.emit('player:step', { surface: 'concrete', speed: 0, left, position: feet } as unknown as GameEvents['player:step']); // nobody hears this one, but it tells the music that he is there
    } catch (e) { console.warn('sound', e); }
  };
  const off = events.on('ui:mode', (e) => { if (e.mode !== 'play') return; off(); void hear(); });

  await ui.init(ctx); const told = ui.guide.onArrive; ui.guide.onArrive = (to) => { told?.(to); tour.halt(); goal = to; there(); }; ui.el.append(bar); retranslate(bar); label();
  if (here) { await tour.jump(tour.nearest(here.x, here.z), here.yaw); view.pose.pitch = clamp(here.pitch, -1, 1); view.refresh(); } else look(view.pose);
  const inside = !!here || ui.el.dataset.screen === 'look'; ui.ready(); step(); if (inside && o.reason !== 'wish') ui.toast(pick(WHY[o.reason]), 'locate', 9000); /* he has not seen the sentence on the start page */ if (o.remembers) remember(); return tour;

  /** Whoever comes back to this tab goes on where he was, here or on the living campus (src/core/here.ts). */
  function remember(): void {
    const note = (picture: boolean): void => { const p = view.pose; if (ui.started) keep({ x: p.x, y: p.y - EYES, z: p.z, yaw: p.yaw, pitch: p.pitch, hour: SKY.hour, day: SKY.dayOfYear, season: SKY.season, weather: SKY.weather, timeScale: 1, playing: true }, picture ? view.glimpse() : undefined); }; let last = -1e9;
    const gone = (): void => { const t = performance.now(); if (t - last < 1000) return; last = t; note(true); }; setInterval(() => { if (!document.hidden) note(false); }, 5000); document.addEventListener('visibilitychange', () => { if (document.hidden) gone(); }); addEventListener('pagehide', gone); document.addEventListener('campus:leave', gone);
  }
}
