import type { PinMap } from '../play/contracts.ts';
import { EXIT } from '../play/exit.ts';
import type { App } from './app.ts';
import type { Cartographer, View } from './cartography.ts';
import { clamp, h, quietly, s, Said, trap } from './dom.ts';
import type { Atlas } from './geo.ts';
import type { Text } from './host.ts';
import { height, pick, t } from './i18n.ts';
import { icon } from './icons.ts';
import { kbd } from './keycaps.ts';
import { MapView } from './mapview.ts';
import './pinmap.css';
import { press } from './press.ts';
import { rem } from './sizes.ts';

/** What a game says about such a map besides what every game says. */
export interface PinJob extends PinMap {
  /** Which place this is, and of how many. */ readonly step?: readonly [n: number, of: number];
  /** Where the telephone is on which he looks at the map: its middle and its width on the screen, pixels. The page grows out of it and goes back into it. */ from?(): [x: number, y: number, width: number] | null;
  /** The next place is got ready while the answer is being looked at: nobody sees the campus now. Settles when he could go on at once. */ ahead?(): Promise<void>;
  /** What was seen of the map when he left it last. */ view?: View;
  /** The game has ended while the map was open; the page sets this. The world is at rest then, so nobody would look by himself. */ over?(): void;
  readonly result: (NonNullable<PinMap['result']> & { /** Metres between his pin and the place. */ off?: number; choices: readonly { text: Text; go(): void | Promise<void> }[] }) | null;
}

const T = (en: string, zh: string): Text => ({ en, zh });
const TAP = T('Tap the map where you think you are.', '点一下地图，把图钉插在你以为的位置。'), CLICK = T('Click on the map where you think you are.', '点一下地图，把图钉插在你以为的位置。'), PINNED = T('Your pin:', '图钉在：'), SURE = T('Is this where you are?', '就猜这里？'), YES = T('This is my guess', '就猜这里'), AGAIN = T('Look round again', '再看看'), STICK = T('Move the pin with the left stick to where you think you are, then press A.', '用左摇杆把图钉移到你以为的位置，按 A 插上。'), WAIT = T('One moment…', '稍等……'), HERE = T('You are here', '你在这里');
const KEYS = { move: T('move', '移动'), near: T('zoom', '缩放'), pin: T('pin', '插图钉'), yes: T('guess', '确定'), back: T('back', '回去') };
const STEP = (n: number, of: number): Text => T(`Place ${n} of ${of}`, `第 ${n} 个地方，共 ${of} 个`);
/** How far off, in small steps: it runs along with the line. */
const farther = (m: number): string => height(m).replace(/^\d{4,}/, (n) => n.replace(/\B(?=(\d{3})+$)/g, ','));
/** What there is to say about a distance, up to so many metres. */
const WORDS: readonly (readonly [number, Text])[] = [[5, T('Exactly here.', '一步不差。')], [12, T('As good as here.', '几乎就在脚下。')], [30, T('A few steps away.', '就差几步。')], [80, T('Just round the corner.', '拐个弯就到。')], [200, T('Not far off.', '离得不远。')], [450, T('Quite a walk away.', '还得走上一段。')], [800, T('Another part of campus altogether.', '完全是校园的另一片。')], [1e9, T('At the other end of campus.', '跑到校园另一头去了。')]];

/** The part of campus one walks about in, for the first look: x0, y0, x1, y1. */
const ALL = [-560, -430, 760, 900] as const;
/** Milliseconds: the page grows out of the telephone and goes back into it; the map glides, the line runs, the pin drops. */
const GROW = 210, SHRINK = 230, GLIDE = 640, RUN = 480, DROP = 420, /** So long the answer has to stand there before a press can mean that he has seen it. */ SEEN = 600;
/** An arrow key moves the pin by so many pixels at once; held down it goes on at so many a second, at first and in the end. */
const STEPS = [8, 130, 720] as const;
/** What the map keeps for itself: how far it can be moved, and a flight that is still going on. */
interface Inner { limit(v: View): View; fly: unknown; again: unknown }
/** What the painter keeps for himself: the finer shading and the cover of the trees, as soon as he has them. */
interface Ground { atlas: Atlas; fine: unknown; far: unknown }
/**
 * The same painter, who does without trees for as long as their cover is not made (`open` does that little by little). To paint every single crown holds a telephone up for a second, and that twice before the map stands still.
 */
const light = (c: Cartographer): Cartographer => { const i = c as unknown as Ground, all = i.atlas, bare = Object.create(all, { trees: { value: null } }) as Atlas; return Object.create(c, { atlas: { get: () => (i.far ? all : bare) } }) as Cartographer; };
/** The whole campus, as far as one walks about in it. */
const whole = (m: MapView): View => { const [w, hh] = m.room, [x0, y0, x1, y1] = ALL; return { x: (x0 + x1) / 2, y: (y0 + y1) / 2, scale: Math.max(0.24, Math.min(w / (w < hh ? 1120 : x1 - x0), hh / (y1 - y0))) }; };
/**
 * The first look at the map, once where nobody sees it. A game does that while he is being set down at the first place and the picture is dark. All those names with their white rims hold a telephone up for most of a second when it draws them for the first time, and
 * hardly at all from then on; with the page round them it is the same.
 */
export async function rehearse(atlas: Atlas, carto: Cartographer): Promise<void> {
  const ui = document.querySelector('.em-ui'); if (!ui) return; const no = (): void => undefined, app = { ctx: null, atlas, carto, reduced: false, touch: ui.classList.contains('is-touch'), host: { controls: {} }, spotName: () => '', sound: no, pinned: no } as unknown as App, page = new PinScreen(app, { title: SURE, step: [1, 1], pin: null, result: null, answer: no, shut: no } as PinJob, true), el = h('div', { class: 'backstage', 'aria-hidden': 'true' }, page.el);
  el.inert = true; ui.prepend(el); await new Promise<void>((ok) => { requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(ok, 160))); }); page.dispose(); el.remove();
}
/** What a pin is measured in, pixels: `--p` in pinmap.css. Large letters do not make it larger than a small map can bear. */
const unit = (): number => Math.min(rem(), innerWidth * 0.054, innerHeight * 0.054);
const MIME = 'M16 42.500C7 30 2.500 23.500 2.500 15.500a13.500 13.500 0 0 1 27 0c0 8-4.500 14.500-13.500 27Z';

/** A pin that comes down on paper: a dry tap, and a smaller one after the little jump. `high`: the other pin sounds a little brighter. */
const stuck = (first: number, high: number) => (ac: BaseAudioContext, out: AudioNode, at: number): number => {
  const tap = (t0: number, loud: number): void => {
    const o = ac.createOscillator(), g = ac.createGain(); o.frequency.setValueAtTime(310 * high, t0); o.frequency.exponentialRampToValueAtTime(150 * high, t0 + 0.05); g.gain.setValueAtTime(0.0001, t0); g.gain.exponentialRampToValueAtTime(0.22 * loud, t0 + 0.003); g.gain.exponentialRampToValueAtTime(0.0001, t0 + 0.09); o.connect(g).connect(out); o.start(t0); o.stop(t0 + 0.1);
    const n = Math.ceil(ac.sampleRate * 0.03), b = ac.createBuffer(1, n, ac.sampleRate), d = b.getChannelData(0); for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / n) ** 3; const q = ac.createBufferSource(), f = ac.createBiquadFilter(), k = ac.createGain(); q.buffer = b; f.type = 'bandpass'; f.frequency.value = 2300 * high; f.Q.value = 0.8; k.gain.value = 0.16 * loud; q.connect(f).connect(k).connect(out); q.start(t0);
  };
  tap(at + first, 1); if (first > 0) tap(at + first + 0.17, 0.28); return first + 0.35;
};

/** One pin: it lies on the map without taking any room there. */
class Pin {
  readonly el: HTMLElement; private body: SVGElement; private shade = h('i', { class: 'pn-shade' }); private at = ''; private lean = 0;
  constructor(cls: string) { this.body = s('svg', { viewBox: '0 0 32 44', 'aria-hidden': 'true' }, s('path', { d: MIME }), s('circle', { cx: 16, cy: 15.5, r: 5.5 })); this.el = h('div', { class: `pn-pin ${cls}`, hidden: true }, this.shade, this.body, h('b', { class: 'pn-grip' })); }
  get shown(): boolean { return !this.el.hidden; }
  hide(): void { this.el.hidden = true; }
  /** `lean`: degrees by which it leans, so that the heads of two pins that stand close together do not cover each other. */
  put(x: number, y: number, lean = 0): void { const at = `translate3d(${x.toFixed(1)}px,${y.toFixed(1)}px,0)`; if (at !== this.at) this.el.style.transform = this.at = at; if (Math.abs(lean - this.lean) > 0.3) { this.lean = lean; this.el.style.setProperty('--lean', `${lean.toFixed(1)}deg`); } }
  /** It falls, goes into the paper, and gives a little. */
  drop(calm: boolean): void {
    this.el.hidden = false; if (calm || !this.body.animate) return; const e = unit(), up = (y: number, x = 1, z = 1): string => `translateY(${(-y * e).toFixed(1)}px) scale(${x},${z})`;
    this.body.animate([{ transform: up(2.8), opacity: 0, easing: 'cubic-bezier(.5,0,.9,.6)' }, { transform: up(1.6), opacity: 1, offset: 0.2, easing: 'cubic-bezier(.4,.2,.9,.7)' }, { transform: up(0), opacity: 1, offset: 0.46, easing: 'ease-out' }, { transform: up(0, 1.12, 0.86), offset: 0.58, easing: 'ease-in-out' }, { transform: up(0.34, 0.98, 1.03), offset: 0.78, easing: 'ease-in' }, { transform: up(0), offset: 1 }], { duration: DROP });
    this.shade.animate([{ transform: 'scale(.2)', opacity: 0 }, { transform: 'scale(1)', opacity: 1, offset: 0.46 }, { transform: 'scale(1.18)', offset: 0.58 }, { transform: 'scale(.8)', offset: 0.78 }, { transform: 'scale(1)', opacity: 1 }], { duration: DROP });
  }
  /** Held between two fingers, or let go. */ lift(on: boolean): void { this.el.classList.toggle('up', on); }
}

/** The big map, on which a place has to be pointed out: the visitor puts a pin on it, says that this is his answer, and sees where it really was. */
export class PinScreen {
  readonly el: HTMLElement; private readonly job: PinJob; private readonly m: MapView; private readonly stage: HTMLElement; private readonly tools: HTMLElement; private readonly card: HTMLElement; private readonly mine = new Pin('mine'); private readonly truth = new Pin('truth'); private readonly ghost = new Pin('ghost');
  private readonly line = s('svg', { class: 'pn-line', 'aria-hidden': 'true' }, s('path', { class: 'under' }), s('path', { class: 'over' })); private readonly far = h('b', { class: 'pn-far', hidden: true }); private readonly said = new Said(this.far);
  private readonly head = h('h2', { id: 'pn-title' }); private readonly step = h('p', { class: 'cap' }); private readonly ask = h('p', { class: 'pn-ask', 'aria-live': 'polite' }); private readonly told = h('div', { class: 'pn-told', hidden: true, role: 'status' }); private readonly body: HTMLElement; private readonly keys = h('p', { class: 'pn-keys', 'aria-hidden': 'true' }); /** Out of the game, from here as from everywhere in it. */ private readonly out: HTMLButtonElement; private readonly outs = h('span'); private readonly yes: HTMLButtonElement; private readonly no: HTMLButtonElement; private readonly next: HTMLButtonElement;
  /** Asked, on the way to the answer, told. */ private state: 'asks' | 'runs' | 'told' = 'asks'; private alive = true; /** How far the line has come from his pin to the place. */ private k = 0; /** Where the point of the pin is that is being carried about, in pixels on the map; null: none is. */ private cur: [x: number, y: number] | null = null; /** Arrow keys that are down, and for how long. */ private held = new Set<string>(); private pace = 0; /** When a key has put the pin in: the same key again right afterwards was not meant as a yes. */ private put = 0; private hurry = false; private since = 0; private busy = false; private free: (() => void) | null = null; private off: (() => void)[] = []; private raf = 0; private shot: HTMLElement | null = null; private size = ''; /** `unit()`, as it was when the size of the page last changed. */ private z = 16; /** Has the ground of the map made ready, and whether it is as fine as it will become. */ private ground: (sparing?: boolean) => void = () => undefined; private crisp = true;
  /** A controller: which buttons are down, and which were down already when the page came. */ private pads: boolean[] | null = null; private padAt = -1e9; private last = 0;

  /** `dry`: nobody sees it, see `rehearse`. */
  constructor(private readonly app: App, map: PinMap, private readonly dry = false) {
    const job = (this.job = map as PinJob); job.over = () => app.pinned(); const { ctx, carto, atlas } = app, tool = (ic: 'plus' | 'minus', k: 'map.in' | 'map.out', f: number): HTMLElement => { const b = h('button', { type: 'button', 'aria-label': t(k), title: t(k), 'data-ta': k }, icon(ic)); press(b, { tap: () => this.m.zoom(f) }); return b; };
    const m = (this.m = new MapView(atlas!, light(carto!), pick(job.title), { pick: (_hit, x, y) => this.point(x, y), move: () => this.follow() })); m.season = ctx?.env.season ?? 'summer'; m.reduced = app.reduced; const g = carto as unknown as Ground; let { fine, far } = g; this.ground = (sparing) => void carto!.open(m.season, () => { if (this.alive && (g.fine !== fine || g.far !== far)) m.refresh(); ({ fine, far } = g); }, sparing); this.crisp = dry || app.touch; if (!dry) this.ground(true);
    const button = (cls: string, go: () => void): HTMLButtonElement => { const b = h('button', { type: 'button', class: `btn ${cls}` }); press(b, { tap: go }); return b; }; this.yes = button('main pn-yes', () => this.answer()); this.no = button('pn-no', () => this.back()); this.next = button('main pn-next', () => void this.on()); this.yes.disabled = true; this.next.hidden = true; this.out = h('button', { type: 'button', class: 'pn-exit' }, icon('close'), this.outs, kbd(EXIT.key)); press(this.out, { tap: () => app.quits() });
    this.tools = h('div', { class: 'map-tools' }, tool('plus', 'map.in', 1.6), tool('minus', 'map.out', 1 / 1.6)); this.stage = h('div', { class: 'map-stage' }, m.el, this.tools, h('p', { class: 'map-data' }, h('a', { href: 'https://www.openstreetmap.org/copyright', target: '_blank', rel: 'noopener noreferrer', 'data-t': 'map.osm' }, t('map.osm')), h('span', { 'data-t': 'map.data' }, t('map.data'))));
    this.body = h('div', { class: 'pn-body' }, this.ask, this.told); this.card = h('aside', { class: 'pn-card' }, h('header', { class: 'bar' }, this.head, this.step), this.body, h('div', { class: 'pn-do' }, this.yes, this.next, this.no), this.keys);
    this.el = h('section', { class: 'pins', role: 'dialog', 'aria-modal': 'true', 'aria-labelledby': 'pn-title', tabindex: '-1' }, this.stage, h('div', { class: 'pn-marks', 'aria-hidden': 'true' }, this.line, this.mine.el, this.truth.el, this.ghost.el, this.far), this.card, this.out);
    this.el.addEventListener('keydown', (e) => this.key(e), true); this.el.addEventListener('focusin', (e) => this.focus(e.target as HTMLElement)); this.el.addEventListener('pointerdown', () => { if (this.state === 'runs') this.hurry = true; this.lay(); }, true); this.grip(); this.el.addEventListener('click', (e) => { if (!e.detail && e.target === m.el) { e.stopPropagation(); this.does(true); } }, true); /* a controller, or somebody who has the page read to him */ this.el.addEventListener('pointermove', (e) => { if (e.pointerType === 'mouse' && (e.movementX || e.movementY)) { this.lay(); this.el.classList.remove('keyed'); } }, true);
    this.el.addEventListener('em:pan', (e) => { const d = (e as CustomEvent<{ x: number; y: number }>).detail; e.stopPropagation(); if (this.state === 'runs') return; if (this.state === 'asks' && !this.job.pin) this.carry(0, 0); this.slide(d.x, d.y); }, true); /* the right stick */ const up = (e: KeyboardEvent): void => void this.held.delete(e.key), away = (): void => this.held.clear(); addEventListener('keyup', up, true); addEventListener('blur', away); this.off.push(() => { removeEventListener('keyup', up, true); removeEventListener('blur', away); });
    if (ctx) this.off.push(ctx.events.on('lang:changed', () => { m.el.setAttribute('aria-label', pick(job.title)); this.words(); m.redraw(); })); const plug = (): void => this.poll(); addEventListener('gamepadconnected', plug); this.off.push(() => removeEventListener('gamepadconnected', plug)); this.words(); queueMicrotask(() => this.enter());
  }

  /** It hangs in the page now, so there is something to measure. */
  private enter(): void {
    if (!this.alive || !this.el.isConnected) return; const { m, job } = this, r = job.result; this.z = unit(); m.resize(); m.view = job.view ? { ...job.view } : whole(m); if (this.dry) { this.mine.put(90, 150); this.mine.drop(true); this.truth.put(150, 190, 9); this.truth.drop(true); this.el.classList.add('pinned'); this.warp(false); return; }
    if (job.pin) { this.mine.drop(true); } this.free = trap(this.el, m.el); quietly(m.el); this.poll(); const size = new ResizeObserver(() => this.sized()); size.observe(this.stage); this.off.push(() => size.disconnect()); if (r) { this.state = 'told'; this.k = 1; this.truth.drop(true); this.el.classList.add('told'); this.show(r); m.resize(); this.frame(0); void this.prepare(); } this.warp(false);
  }
  private get low(): boolean { return this.stage.offsetWidth >= this.el.offsetWidth - 2; }
  /** Another size of the window, or the telephone has been turned: both pins stay in view. */
  private sized(): void { const n = `${this.stage.offsetWidth}x${this.stage.offsetHeight}`; if (n === this.size) return; const was = this.size; this.size = n; this.z = unit(); this.lay(); if (was) requestAnimationFrame(() => { if (!this.alive) return; if (this.state === 'told') this.frame(0); else if (this.state === 'asks') this.keep(); }); }
  /** The pin he has put in is still to be seen: the map comes along no farther than it has to. */
  private keep(): void { const p = this.job.pin, { m, z } = this; if (!p) return; const [x, y] = m.spot(p.x, p.y), [w, hh] = m.room, out = (v: number, a: number, b: number): number => (v < a ? v - a : v > b ? Math.max(0, v - b) : 0), dx = out(x, 2 * z, w - 2 * z), dy = out(y, 4 * z, hh - 2 * z); const v = m.view; if (dx || dy) m.flyTo(v.x + dx / v.scale, v.y - dy / v.scale, v.scale, 240); }

  /** Everything that is to be read, in the language of the moment. */
  private words(): void {
    const { job, app } = this, touch = app.touch, r = this.state === 'told' ? job.result : null, st = job.step; this.step.textContent = st ? pick(STEP(st[0], st[1])) : ''; this.head.textContent = pick(r ? HERE : job.title); this.yes.replaceChildren(h('span', null, pick(YES))); this.no.replaceChildren(h('span', null, pick(AGAIN))); this.outs.textContent = pick(EXIT.text);
    const p = job.pin, name = p ? app.spotName(p.x, p.y).replace(/^Near /, 'near ') : ''; this.ask.replaceChildren(...(p ? [h('b', null, pick(SURE)), ' ', h('span', null, name ? `${pick(PINNED)}${/[\u4e00-\u9fff]/.test(pick(PINNED)) ? '' : ' '}${name}` : '')] : [h('span', null, pick(job.note ?? (app.host.controls.device === 'pad' ? STICK : touch ? TAP : CLICK)))])); this.yes.disabled = !p || this.state !== 'asks'; this.el.classList.toggle('pinned', !!p); if (r) this.tell(r); this.hints();
  }
  /** What the keys do, for whoever has some. */
  private hints(): void {
    const dev = this.app.host.controls.device, one = (k: string, x: Text): HTMLElement => h('span', null, kbd(k), pick(x)); this.keys.hidden = this.state !== 'asks' || (dev !== 'pad' && this.app.touch); if (this.keys.hidden) return; this.keys.replaceChildren(...(dev === 'pad' ? [one('A', KEYS.pin), one('X', KEYS.yes), one('LT RT', KEYS.near), one('B', KEYS.back)] : [one('← ↑ ↓ →', KEYS.move), one('+ −', KEYS.near), one(pick(T('Space', '空格')), KEYS.pin), one('Enter', KEYS.yes), one('Esc', KEYS.back)]));
  }

  // ---- the pin ---------------------------------------------------------------------------------------------------------------------
  private point(x: number, y: number): void {
    if (this.state !== 'asks') return; const first = !this.job.pin; this.job.pin = { x, y }; this.lay(); this.put = 0; this.mine.drop(this.app.reduced); this.tap(1); this.words(); if (first) this.yes.classList.add('new'); this.follow();
  }
  /** One hears it go into the paper, and feels it where the thing in his hands can do that. */
  private tap(high: number): void { const { app } = this, wait = app.reduced ? 0 : DROP * 0.46; app.ctx?.events.emit('play:sound', { make: stuck(wait / 1000, high), gain: 0.55 }); setTimeout(() => { if (!this.alive) return; if (app.host.controls.device === 'pad') app.host.controls.rumble?.(0.12, 0.35, 45); else if (app.touch) navigator.vibrate?.(9); }, wait); }
  /** It can be taken by its head and carried somewhere else. */
  private grip(): void {
    const { el } = this.mine, g = el.lastElementChild as HTMLElement; let id = -1, x = 0, y = 0, px = 0, py = 0, far = false;
    g.addEventListener('pointerdown', (e) => { if (id >= 0 || e.button || this.state !== 'asks' || !this.job.pin) return; id = e.pointerId; g.setPointerCapture(id); [px, py] = this.m.spot(this.job.pin.x, this.job.pin.y); x = e.clientX; y = e.clientY; far = false; e.stopPropagation(); }); g.addEventListener('touchstart', (e) => { if (e.cancelable) e.preventDefault(); }, { passive: false });
    g.addEventListener('pointermove', (e) => { if (e.pointerId !== id) return; const dx = e.clientX - x, dy = e.clientY - y; if (!far && Math.hypot(dx, dy) < 5) return; if (!far) { far = true; this.mine.lift(true); } const [w, hh] = this.m.room, v = this.m.view; this.job.pin = { x: v.x + (px + dx - w / 2) / v.scale, y: v.y - (py + dy - hh / 2) / v.scale }; this.follow(); });
    const up = (e: PointerEvent): void => { if (e.pointerId !== id) return; id = -1; if (!far) return; this.mine.lift(false); const p = this.job.pin; if (p) this.point(p.x, p.y); }; g.addEventListener('pointerup', up); g.addEventListener('pointercancel', up);
  }
  /** The map has moved, or something on it: pins, line and distance go along. */
  private follow(): void {
    if (!this.crisp && this.m.view.scale * devicePixelRatio > 1) { this.crisp = true; this.ground(); } /* on a large screen somebody who comes close sees the shading of single roofs */ const { m, job, mine, truth, far, line } = this, p = job.pin, r = this.state === 'asks' ? null : job.result; if (!p) { mine.hide(); return; } const [x, y] = m.spot(p.x, p.y); if (!r) { mine.put(x, y); return; }
    const [u, v] = m.spot(r.x, r.y), d = Math.hypot(u - x, v - y), lean = truth.shown || this.k > 0.9 ? clamp((1 - Math.hypot((u - x) * 1.4, v - y) / (2.6 * this.z)) * 20, 0, 20) * (u >= x ? 1 : -1) : 0; mine.put(x, y, -lean); truth.put(u, v, lean); const k = this.k, a = x + (u - x) * k, b = y + (v - y) * k, way = k > 0 ? `M${x.toFixed(1)} ${y.toFixed(1)}L${a.toFixed(1)} ${b.toFixed(1)}` : 'M0 0'; for (const e of line.children) e.setAttribute('d', way); if (k <= 0) { far.hidden = true; return; }
    const off = r.off ?? Math.hypot(p.x - r.x, p.y - r.y); far.hidden = false; this.said.set(farther(off * k)); /* at the middle of the line; beneath the pins where the line is too short for it */ const e = this.z, short = d * k < 5.4 * e, mx = (x + a) / 2, my = short ? Math.max(y, b) + 1.3 * e : (y + b) / 2; far.style.transform = `translate3d(${mx.toFixed(1)}px,${my.toFixed(1)}px,0) translate(-50%,-50%)`;
  }

  // ---- the answer ------------------------------------------------------------------------------------------------------------------
  private answer(): void {
    const { job } = this; if (this.state !== 'asks' || !job.pin) return; job.answer(); const r = job.result; if (!r) return; this.state = 'runs'; this.lay(); this.yes.disabled = this.no.disabled = true; this.el.classList.add('runs'); this.app.sound('select'); this.hints(); void this.reveal(r);
  }
  /** Waits, unless he is in a hurry. */
  private pause(ms: number): Promise<void> { const t0 = performance.now(); return new Promise((ok) => { const go = (): void => { if (!this.alive || this.hurry || performance.now() - t0 >= ms) ok(); else requestAnimationFrame(go); }; go(); }); }
  private async reveal(r: NonNullable<PinJob['result']>): Promise<void> {
    const calm = this.app.reduced; this.tell(r); const low = this.low, tall = low ? this.measure() : 0; this.frame(calm ? 0 : GLIDE, tall); if (!calm) await this.pause(GLIDE); if (!this.alive) return;
    if (!calm) { const t0 = performance.now(); await new Promise<void>((ok) => { const go = (): void => { const q = this.hurry ? 1 : clamp((performance.now() - t0) / RUN, 0, 1); this.k = q < 0.5 ? 2 * q * q : 1 - 2 * (1 - q) * (1 - q); if (this.alive) this.follow(); if (q < 1 && this.alive) requestAnimationFrame(go); else ok(); }; go(); }); } if (!this.alive) return;
    this.k = 1; this.truth.drop(calm || this.hurry); this.tap(1.35); this.follow(); if (!calm) await this.pause(DROP + 120); if (!this.alive) return; const change = (): void => { this.state = 'told'; this.el.classList.add('told'); this.show(r); }; if (low && !calm) this.swap(change); else change(); this.frame(low ? 260 : 0); if (calm) await this.pause(40); /* without a movement all of this happens within the tap itself: first he sees the answer, then the campus is woken up */ if (this.alive) void this.prepare();
  }
  /** What the card says: how close he was, where it is, and a sentence about it. */
  private tell(r: NonNullable<PinJob['result']>): void {
    const off = r.off ?? 0; this.told.replaceChildren(h('h3', null, pick(r.name)), h('dl', { class: 'pn-figs' }, ...r.figures.map((f, i) => h('div', { class: i === 1 ? 'hot' : '' }, h('dt', null, pick(f.label)), h('dd', null, f.value)))), h('p', { class: 'pn-word' }, pick(WORDS.find((w) => off <= w[0])![1])), r.line ? h('p', { class: 'pn-line-about' }, pick(r.line)) : ''); if (!this.busy) this.label(r.choices[0].text);
  }
  private label(x: Text): void { this.next.replaceChildren(h('span', null, pick(x)), icon('next')); }
  private show(r: NonNullable<PinJob['result']>): void { this.ask.hidden = true; this.told.hidden = false; this.yes.hidden = this.no.hidden = true; this.next.hidden = false; this.since = performance.now(); this.tell(r); this.words(); quietly(this.next); this.body.scrollTop = 0; }
  /** How high the card at the lower edge will be, before it is shown. */
  private measure(): number { const { card, told, ask, yes, no, next } = this, was = card.style.cssText; card.style.cssText = 'position:absolute;left:0;right:0;visibility:hidden'; this.el.classList.add('told'); const hid = [ask.hidden, yes.hidden, no.hidden]; ask.hidden = yes.hidden = no.hidden = true; told.hidden = next.hidden = false; const n = card.offsetHeight; [ask.hidden, yes.hidden, no.hidden] = hid; told.hidden = next.hidden = true; this.el.classList.remove('told'); card.style.cssText = was; return n; }

  /** Brings both pins into the part of the map that can be seen, with room for their heads. `tall`: so many pixels at its lower edge will be under the card, which covers less now. */
  private frame(ms: number, tall = 0): void {
    const { m, job } = this, p = job.pin, r = job.result; if (!p || !r) return; const [w, all] = m.room, now = tall ? this.card.offsetHeight : 0, less = Math.max(0, tall - now), hh = all - less, e = rem(), z = this.z, side = Math.min(3.4 * z, w * 0.15), right = Math.max(side, w - this.tools.offsetLeft + 1.7 * z) /* not under the buttons */, top = Math.min(4.4 * z, hh * 0.3), foot = Math.min((w < 38.75 * e ? 4.6 : 3.3) * e, hh * 0.2) /* nor on the scale */, dx = Math.abs(p.x - r.x), dy = Math.abs(p.y - r.y);
    const fit = (above: number): [number, number, number] => { const k = clamp(Math.min((w - side - right) / Math.max(dx, 1), (hh - above - foot) / Math.max(dy, 1)), 0.24, 4.2); return [(p.x + r.x + (right - side) / k) / 2, (p.y + r.y) / 2 - ((all - hh) / 2 + (foot - above) / 2) / k, k]; }; let [x, y, k] = fit(top);
    /* where the way out of the game stands over the map, neither pin goes beneath it */ const { out } = this, edge = out.offsetLeft + out.offsetWidth, low = out.offsetTop + out.offsetHeight + 3.5 * z; if (edge < w && [p, r].some((q) => w / 2 + (q.x - x) * k < edge + 1.4 * z && all / 2 - (q.y - y) * k < low)) [x, y, k] = fit(Math.min(low, hh * 0.4)); const calm = m.reduced; if (ms <= 0) m.reduced = true; m.flyTo(x, y, k, ms); m.reduced = calm;
  }
  /** Another layout without a black picture in between: the map is painted anew one frame later, and until then a copy of it stands there. What it gives up at its lower edge is covered by the card as that comes up. */
  private swap(change: () => void): void {
    const { stage, m, el, card } = this, w = stage.clientWidth, was = stage.clientHeight, shot = h('canvas', { class: 'pn-shot' }), g = shot.getContext('2d')!, from = card.offsetHeight; for (const c of stage.querySelectorAll('canvas')) { if (!shot.width || shot.width !== c.width) { shot.width = c.width; shot.height = c.height; } g.drawImage(c, 0, 0); } shot.style.width = `${w}px`; shot.style.height = `${was}px`; this.shot = shot; el.insertBefore(shot, stage.nextSibling);
    change(); const now = stage.clientHeight, to = card.offsetHeight; m.view.y += (was - now) / 2 / m.view.scale; m.resize(); let n = 0; const later = (): void => { if (++n < 3) requestAnimationFrame(later); else shot.style.clipPath = `inset(${now}px 0 0 0)`; }; later(); const a = card.animate?.([{ transform: `translateY(${to - from}px)` }, { transform: 'none' }], { duration: 280, easing: 'cubic-bezier(.22,.7,.2,1)' }), end = (): void => { shot.remove(); shot.width = shot.height = 0; if (this.shot === shot) this.shot = null; }; if (a) { a.onfinish = end; a.oncancel = end; } else end();
  }
  /** Behind the map the campus wakes up for as long as it takes to set him down at the next place. */
  private async prepare(): Promise<void> { const { app, job } = this; if (!job.ahead) return; app.host.setPaused(false); try { await job.ahead(); } catch (e) { console.warn('ahead', e); } finally { if (this.alive) app.host.setPaused(true); } }
  /** On to what comes next. Not in the first moment: the tap that was in a hurry, or the second one of two, was not meant for a button that has only just come up under the finger, and he would never see the answer. */
  private async on(): Promise<void> {
    const r = this.job.result; if (this.state !== 'told' || !r || this.busy || performance.now() - this.since < SEEN) return; this.busy = true; this.app.sound('tick'); this.next.setAttribute('aria-busy', 'true'); const slow = window.setTimeout(() => { if (this.alive) this.label(WAIT); }, 220); try { await this.prepare(); /* he would wait for ever for a place that is got ready in a world at rest */ if (this.alive) await r.choices[0].go(); } finally { clearTimeout(slow); this.busy = false; if (this.alive) this.app.pinned(); }
  }

  // ---- keys and controllers --------------------------------------------------------------------------------------------------------
  /** Where there is no pointer, arrow keys or a stick carry a pin about over the map: the mouse has one that looks the same. Near an edge the map comes along. */
  private carry(dx: number, dy: number): void {
    const { m, job } = this, [w, hh] = m.room, e = rem(); if (!this.cur) { const p = job.pin, q = p ? m.spot(p.x, p.y) : null; this.cur = q && q[0] > 8 && q[0] < w - 8 && q[1] > 8 && q[1] < hh - 8 ? [q[0], q[1]] : [w / 2, hh / 2]; this.ghost.el.hidden = false; this.el.classList.add('keyed'); if (document.activeElement !== m.el) quietly(m.el); }
    const c = this.cur, mx = Math.min(5 * e, w * 0.2), my = Math.min(5 * e, hh * 0.22), x = c[0] + dx, y = c[1] + dy, over = (to: number, was: number, d: number, a: number, b: number): number => (d > 0 ? Math.max(0, to - Math.max(was, b)) : d < 0 ? Math.min(0, to - Math.min(was, a)) : 0), ox = over(x, c[0], dx, mx, w - mx), oy = over(y, c[1], dy, my, hh - my), [sx, sy] = ox || oy ? this.slide(ox, oy) : [0, 0]; c[0] = clamp(x - sx, 8, w - 8); c[1] = clamp(y - sy, 8, hh - 8); this.ghost.put(c[0], c[1]);
  }
  /** There is a pointer again, or the pin is in. */ private lay(): void { if (this.cur) { this.cur = null; this.ghost.hide(); } }
  /** Moves the map by so many pixels, and says how far it went: it has an end. */
  private slide(dx: number, dy: number): [number, number] { const { m } = this, v = m.view, x = v.x, y = v.y, i = m as unknown as Inner; i.fly = i.again = null; v.x += dx / v.scale; v.y -= dy / v.scale; i.limit(v); m.redraw(); return [(v.x - x) * v.scale, (y - v.y) * v.scale]; }
  /** Closer or farther: what is under the pin that is being carried stays there. */
  private zoomed(f: number, ms: number): void {
    const { m } = this, v = m.view, [w, hh] = m.room, [cx, cy] = this.cur ?? [w / 2, hh / 2], q = { ...v, scale: clamp(v.scale * f, 0.24, 7) }; (m as unknown as Inner).limit(q); const k = 1 / v.scale - 1 / q.scale, x = v.x + (cx - w / 2) * k, y = v.y - (cy - hh / 2) * k; if (ms) { m.flyTo(x, y, q.scale, ms); return; } v.scale = q.scale; v.x = x; v.y = y; this.slide(0, 0);
  }
  /** Enter, the space bar, A: the pin goes in where it is being carried. Once it is in, the same key again means yes, but not the space bar. */
  private does(yes: boolean): void {
    if (this.state !== 'asks') return; const c = this.cur, { m, job } = this, v = m.view, [w, hh] = m.room; if (c) { this.point(v.x + (c[0] - w / 2) / v.scale, v.y - (c[1] - hh / 2) / v.scale); this.put = performance.now(); } else if (!job.pin) { if (this.app.host.controls.device === 'pad') this.carry(0, 0); else this.point(v.x, v.y); } else if (yes && performance.now() - this.put > DROP) this.answer();
  }
  private key(e: KeyboardEvent): void {
    const on = document.activeElement === this.m.el || document.activeElement === this.el, arrow = /^Arrow/.test(e.key), stop = (): void => { e.preventDefault(); e.stopPropagation(); }; if (e.code === 'KeyG') { stop(); if (!e.repeat) this.app.quits(); return; } if (e.code === 'KeyH') { e.stopPropagation(); return; } /* the page of keys is about walking; those of this page stand on its card */ if (this.state === 'runs') { if (e.key === 'Enter' || e.key === ' ') { this.hurry = true; stop(); } return; }
    if (arrow) { stop(); if (!e.isTrusted && pad()) return; /* pad.ts turns stick and cross into keys, but nobody would let go of them again; both are looked at below */ if (!this.held.has(e.key)) { if (!this.held.size) this.pace = 0; this.held.add(e.key); const [x, y] = this.cross(null); this.goes(x * STEPS[0], y * STEPS[0]); this.poll(); } return; }
    if (/^[+=-]$/.test(e.key)) { stop(); this.zoomed(e.key === '-' ? 1 / 1.5 : 1.5, 220); return; } if (this.state === 'asks' && on && (e.key === 'Enter' || e.key === ' ')) { stop(); if (!e.repeat) this.does(e.key === 'Enter'); }
  }
  /** The pin while he looks for the place, the map itself once he knows. */
  private goes(dx: number, dy: number): void { if (!dx && !dy) return; if (this.state === 'asks') this.carry(dx, dy); else if (this.state === 'told') this.slide(dx, dy); }
  /** Arrow keys and the cross of a controller: −1, 0 or 1. */
  private cross(g: readonly boolean[] | null): [number, number] { const h = this.held, on = (k: string, i: number): number => (h.has(k) || g?.[i] ? 1 : 0); return [on('ArrowRight', 15) - on('ArrowLeft', 14), on('ArrowDown', 13) - on('ArrowUp', 12)]; }
  /** A stick that carries the pin is not meant to walk from button to button besides. */
  private focus(el: HTMLElement): void { if (performance.now() - this.padAt > 250) return; const to = this.state === 'told' ? this.next : this.m.el; if (el !== to) to.focus({ preventScroll: true }); }
  private poll(): void { if (this.alive && !this.raf && (this.held.size || pad())) this.raf = requestAnimationFrame((n) => this.tick(n)); }
  private tick(now: number): void {
    this.raf = 0; if (!this.alive) return; const g = pad(), dt = clamp((now - this.last) / 1000, 0, 0.05), u = rem() / 16; this.last = now; let x = 0, y = 0;
    if (g) {
      const first = !this.pads, down = g.buttons.map((b) => b.pressed), was = this.pads ?? down, a = g.axes, live = (v: number): number => (Math.abs(v) < 0.18 ? 0 : (v - Math.sign(v) * 0.18) / 0.82); this.pads = down; if (first) this.words(); x = live(a[0]); y = live(a[1]); const l = Math.min(1, Math.hypot(x, y)), k = l ? (dt * u * (90 * l + 800 * l ** 2.4)) / l : 0; x *= k; y *= k; for (let i = 12; i < 16; i++) if (down[i] && !was[i] && !this.held.size) { this.pace = 0; const [p, q] = this.cross(down); x += p * STEPS[0]; y += q * STEPS[0]; }
      if (x || y || down.slice(12, 16).some(Boolean) || Math.abs(a[2] ?? 0) > 0.2 || Math.abs(a[3] ?? 0) > 0.2) this.padAt = performance.now(); const z = (g.buttons[7]?.value ?? 0) - (g.buttons[6]?.value ?? 0); if (Math.abs(z) > 0.08 && this.state !== 'runs') this.zoomed(Math.exp(z * dt * 1.9), 0);
      if (was[2] && !down[2] && !first) { if (this.state === 'asks') this.answer(); else if (this.state === 'told') void this.on(); else this.hurry = true; } if (was[0] && !down[0] && this.state === 'runs') this.hurry = true;
    } else this.pads = null;
    const [p, q] = this.cross(this.pads); if (p || q) { this.pace += dt; const v = this.pace < 0.2 ? 0 : STEPS[1] + (STEPS[2] - STEPS[1]) * Math.min(1, (this.pace - 0.2) / 0.9), n = (v * u * dt) / Math.hypot(p, q); x += p * n; y += q * n; } this.goes(x, y); this.poll();
  }

  // ---- back and away ---------------------------------------------------------------------------------------------------------------
  /** Something on it has changed. */ look(): void { this.words(); this.follow(); }
  /** One step back: to the campus, for another look. After the answer there is only one way, and that is on. */
  back(): void {
    if (this.state === 'runs') { this.hurry = true; return; } if (this.state === 'told') { void this.on(); return; } this.job.shut(); this.app.sound('close'); this.app.pinned();
  }
  /** The page grows out of the telephone in his hand, or goes back into it. */
  private warp(out: boolean): Animation | null {
    const { el } = this, W = el.clientWidth, H = el.clientHeight; if (this.app.reduced || !el.animate || W < 2) return null; const [x, y, w] = this.job.from?.() ?? [W / 2, H * 0.78, Math.min(W, H) * 0.05], tall = 2.05, wide = W > H / tall, k = wide ? (w * tall) / H : w / W, ix = wide ? (W - H / tall) / 2 : 0, iy = wide ? 0 : Math.max(0, (H - W * tall) / 2), c = 0.15 * Math.min(H / tall, W);
    const small = { transform: `translate(${(x - W / 2).toFixed(1)}px,${(y - H / 2).toFixed(1)}px) scale(${Math.max(0.01, k).toFixed(4)})`, clipPath: `inset(${iy.toFixed(0)}px ${ix.toFixed(0)}px round ${c.toFixed(0)}px)` }, full = { transform: 'translate(0px,0px) scale(1)', clipPath: 'inset(0px 0px round 0px)' }; const a = el.animate(out ? [full, small] : [small, full], { duration: out ? SHRINK : GROW, easing: out ? 'cubic-bezier(.5,0,.8,.5)' : 'cubic-bezier(.2,.65,.25,1)', fill: out ? 'forwards' : 'none' }); if (!out) { el.classList.add('grows'); a.onfinish = a.oncancel = () => el.classList.remove('grows'); } return a;
  }
  dispose(): void {
    if (!this.alive) return; if (this.state === 'asks') this.job.view = { ...this.m.view }; this.alive = false; cancelAnimationFrame(this.raf); for (const f of this.off) f(); this.free?.(); if (!this.dry) this.app.carto?.close(); const { el, m } = this, end = (): void => { m.dispose(); this.shot?.remove(); el.remove(); }; el.inert = true; el.removeAttribute('aria-modal'); el.setAttribute('aria-hidden', 'true'); el.classList.add('leaves'); const a = el.isConnected && !this.dry ? this.warp(true) : null; if (a) { a.onfinish = a.oncancel = end; } else end();
  }
}
function pad(): Gamepad | null { const l = navigator.getGamepads?.(); if (l) for (const g of l) if (g && g.connected && g.mapping === 'standard') return g; return null; }
