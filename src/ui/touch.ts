import { Flag, h, tx } from './dom.ts';
import type { UIHost } from './host.ts';
import { t, type Key } from './i18n.ts';
import { icon, type IconName } from './icons.ts';
import type { Step } from './lesson.ts';
import { keep, press, type Presses } from './press.ts';

const query = (q: string): boolean => typeof matchMedia === 'function' && matchMedia(q).matches;
/** `?touch` in the address keeps the thumb controls on any machine. */
export const FORCED = /[?&]touch\b/.test(location.search);
/** Whether to begin with thumbs. Afterwards the visitor's own hands decide: a finger on the picture brings the thumb controls, a mouse or a key sends them away. */
export const isTouch = (): boolean => FORCED || query('(hover: none) and (pointer: coarse)');
export interface TouchEvents { map(): void; menu(): void; sky(): void; photo(): void; gesture(): void; /** The picture was pressed and held: what is that building? */ names(): void; /** A short tap that did not move. */ tap(): void }

interface Finger { role: 'walk' | 'look' | 'pinch'; x0: number; y0: number; x: number; y: number; t: number; far: number }
/** Pixels: the stick's own radius, how far beyond it he runs, half the size of its drawing, and how far above it the thumb is let go to walk on without it. */
const R = 52, RUN = 1.5, ROOM = 80, LOCK = 112;

/** Thumb controls: a stick that appears wherever the left thumb lands, looking with the right, two fingers to come nearer, and a few buttons in reach. */
export class TouchPad {
  /** The picture itself, under the thumbs. */ readonly el: HTMLElement; /** Sky, camera, gestures, menu: at the top. */ readonly bar: HTMLElement; /** Bell, first or third person, run, jump: at the right thumb. */ readonly row: HTMLElement; /** Two thin circles where the thumbs go, for a first visit. */ readonly circles: HTMLElement[];
  private fingers = new Map<number, Finger>(); private field = h('div', { class: 'tfield' }); private stick: HTMLElement; private knob = h('canvas'); private c = this.knob.getContext('2d')!; private left: HTMLElement; private right: HTMLElement; private runs: HTMLElement; private wave: HTMLElement; private eye: HTMLElement | null; private chart: HTMLElement;
  private shown: Flag; private offers: Flag; private near: Flag; private goes: Flag; private at = { x: 0, y: 0, run: false }; private dirty = false; private hold = 0; private gap = 0; private always = false; private since = 0; private d = 1;
  constructor(private host: UIHost, private on: TouchEvents) {
    const eyes = host.controls, button = (ic: IconName, label: Key, id: string, cls: string, p: Presses) => { const e = h('button', { type: 'button', class: `tb${cls}`, 'data-hand': id, 'data-ta': label, 'aria-label': t(label) }, icon(ic)); press(e, p, eyes); return e; }, b = (ic: IconName, label: Key, id: string, go: () => void) => button(ic, label, id, id === 'map' ? ' to-map' : '', { tap: go }), round = (ic: IconName, label: Key, id: string, p: Presses) => button(ic, label, id, ` round ${id}`, p);
    this.left = h('div', { class: 'thumb l used' }, icon('walk'), tx('span', 'touch.move')); this.right = h('div', { class: 'thumb r used' }, icon('locate'), tx('span', 'touch.look')); this.stick = h('div', { class: 'stick' }, this.knob, h('i', { class: 'tlock' }, icon('lock')), tx('span', 'touch.going'));
    this.shown = new Flag(this.stick, 'on'); this.offers = new Flag(this.stick, 'offers'); this.near = new Flag(this.stick, 'near'); this.goes = new Flag(this.stick, 'goes'); this.el = h('div', { class: 'touch', 'aria-hidden': 'true' }, this.field, this.stick); this.circles = [this.left, this.right];
    this.bar = h('div', { class: 'tbar' }, this.chart = b('map', 'hud.map', 'map', on.map), b('sky', 'hud.time', 'sky', on.sky), b('camera', 'hud.photo', 'photo', on.photo), this.wave = b('wave', 'hud.gesture', 'gesture', on.gesture), b('menu', 'hud.menu', 'menu', on.menu));
    this.runs = round('run', 'touch.run', 'run', { tap: () => { this.always = !this.always; this.runs.setAttribute('aria-pressed', String(this.always)); if (this.goes.on) { host.controls.touchLock?.(true, this.always); this.at.run = this.always; this.dirty = true; } else this.push(); } }); this.runs.setAttribute('aria-pressed', 'false');
    this.row = h('div', { class: 'trow' }, host.controls.bell ? round('bell', 'touch.bell', 'bell', { down: () => host.controls.bell?.() }) : null, (this.eye = host.controls.view ? round('eye', 'hud.view', 'view', { tap: () => host.controls.view?.() }) : null), this.runs, round('jump', 'touch.jump', 'jump', host.controls.touchJump ? { down: () => host.controls.touchJump!(true), up: () => host.controls.touchJump!(false), click: () => host.controls.jump() } : { down: () => host.controls.jump() }));
    const f = this.field; f.addEventListener('pointerdown', (e) => { if (e.pointerType !== 'mouse' || !e.button) this.take(e); }); f.addEventListener('pointermove', (e) => this.slide(e)); for (const n of ['pointerup', 'pointercancel', 'lostpointercapture'] as const) f.addEventListener(n, (e) => this.leave(e, n === 'pointerup'));
    keep(f); // also no magnifier, no page turned back from the edge, no click afterwards
  }
  /** Whether there is a figure that can wave: the campus in pictures has none, and the living one has it last of all. */
  set gestures(on: boolean) { this.wave.hidden = !on; }
  /** He stands and does not walk: both thumbs look about. */
  set stands(on: boolean) { if (on === this.stood) return; this.stood = on; if (on) this.release(); } private stood = false;
  private of(role: Finger['role']): Finger | undefined { for (const f of this.fingers.values()) if (f.role === role) return f; return undefined; }
  /** A finger comes down on the picture; also the very first one, which only brings the thumb controls and shall work at once, and one that came down at x, y on something else and has slid off it. */
  take(e: PointerEvent, x = e.clientX, y = e.clientY): void {
    const role = !this.stood && x < innerWidth * 0.44 && !this.of('walk') ? 'walk' : !this.of('look') ? 'look' : !this.of('pinch') ? 'pinch' : null; if (!role) return; try { this.field.setPointerCapture(e.pointerId); } catch { /* it has left already */ }
    this.fingers.set(e.pointerId, { role, x0: x, y0: y, x, y, t: performance.now(), far: 0 }); clearTimeout(this.hold); if (this.fingers.size === 1) this.hold = window.setTimeout(() => { const f = this.fingers.get(e.pointerId); if (f && this.fingers.size === 1 && f.far < 9) { f.far = 9; this.on.names(); } }, 450);
    if (role === 'walk') { if (this.goes.on) this.stop(); this.at = { x: 0, y: 0, run: false }; this.since = 0; this.lay(x, y); this.dirty = true; } else if (role === 'pinch') { const l = this.of('look')!; this.gap = Math.hypot(l.x - x, l.y - y); } if (e.type === 'pointermove') this.slide(e);
  }
  private slide(e: PointerEvent): void {
    const f = this.fingers.get(e.pointerId); if (!f) return; const dx = e.clientX - f.x, dy = e.clientY - f.y; f.x = e.clientX; f.y = e.clientY; f.far = Math.max(f.far, Math.hypot(f.x - f.x0, f.y - f.y0));
    if (f.role === 'walk') { this.at.x = f.x - f.x0; this.at.y = f.y - f.y0; if (f.far > 5) this.shown.set(true); if (f.far > 24) this.left.classList.add('used'); this.push(); return; } const l = this.of('look'), p = this.of('pinch');
    if (l && p) { const g = Math.hypot(l.x - p.x, l.y - p.y); if (this.gap > 8 && g > 8) this.host.controls.touchPinch?.(g / this.gap); this.gap = g; } else { if (f.far > 40) this.right.classList.add('used'); this.host.controls.touchLook(dx, dy); }
  }
  private leave(e: PointerEvent, good: boolean): void {
    const f = this.fingers.get(e.pointerId); if (!f) return; this.fingers.delete(e.pointerId); clearTimeout(this.hold); if (good && f.far < 9 && performance.now() - f.t < 350) this.on.tap();
    if (f.role === 'walk') { if (good && this.near.on) this.go(); else this.host.controls.touchMove(0, 0, false); if (!this.goes.on) this.shown.set(false); this.offers.set(false); this.near.set(false); }
    else if (f.role === 'look') { const p = this.of('pinch'); if (p) p.role = 'look'; else this.host.controls.touchLookEnd?.(); }
  }
  /** What the stick says. Up to its rim he walks, beyond it he runs; far above it waits the lock. */
  private push(): void {
    if (!this.of('walk')) return; const a = this.at, d = Math.hypot(a.x, a.y), k = d > R ? 1 / d : 1 / R, far = d > R * RUN; a.run = far || (this.always && d > R * 0.55); this.dirty = true; this.host.controls.touchMove(d < 6 ? 0 : a.x * k, d < 6 ? 0 : -a.y * k, a.run); if (!this.host.controls.touchLock) return;
    const ahead = far && -a.y > Math.abs(a.x) * 1.4; if (!ahead) this.since = 0; else if (!this.since) this.since = performance.now(); this.offers.set(ahead && performance.now() - this.since > 250); this.near.set(this.offers.on && -a.y > LOCK * 0.82 && Math.abs(a.x) < 46);
  }
  /** Let go in the lock: he goes on by himself, and the thumb is free. */
  private go(): void { this.host.controls.touchMove(0, 0, false); this.host.controls.touchLock?.(true, this.always); this.goes.set(true); this.at = { x: 0, y: -R, run: this.always }; this.dirty = true; }
  private stop(): void { this.goes.set(false); this.host.controls.touchLock?.(false); }
  /** The first lesson points at what it speaks of: the two circles, the button of the gestures, the one that changes the view, the one of the map. */
  point(step: Step | null): void { for (const e of [this.left, this.right]) e.classList.toggle('used', step !== 'go'); this.wave.classList.toggle('call', step === 'act'); this.eye?.classList.toggle('call', step === 'see'); this.chart.classList.toggle('call', step === 'map'); }
  /** After the help page: where the thumbs go. Each circle leaves when its thumb has been there, at the latest after twenty seconds. */
  teach(done: () => void): void { for (const e of [this.left, this.right]) e.classList.remove('used'); setTimeout(() => { for (const e of [this.left, this.right]) e.classList.add('used'); done(); }, 20000); }
  /** Nobody touches anything any more: another page opens, the phone is turned, the visitor looks at another application. */
  release(): void { clearTimeout(this.hold); this.fingers.clear(); this.host.controls.touchMove(0, 0, false); this.host.controls.touchLookEnd?.(); if (this.goes.on) this.stop(); this.shown.set(false); this.offers.set(false); this.near.set(false); }
  /** The stick goes to where the thumb is; the only style it writes until the thumb leaves. */
  private lay(x: number, y: number): void { const d = Math.min(3, devicePixelRatio || 1), k = this.knob; if (d !== this.d || !k.style.width) { this.d = d; k.width = k.height = 2 * ROOM * d; k.style.width = k.style.height = `${2 * ROOM}px`; } this.stick.style.transform = `translate(${x}px,${y}px)`; }
  /** Every frame. The stick is drawn, not moved about by styles: see MiniMap. */
  update(): void {
    if (this.goes.on && this.host.controls.going === false) { this.goes.set(false); this.shown.set(false); } if (!this.dirty || !this.shown.on) return; this.dirty = false;
    const { c, d, at: a } = this, l = Math.hypot(a.x, a.y), k = l > R ? R / l : 1; c.setTransform(d, 0, 0, d, ROOM * d, ROOM * d); c.clearRect(-ROOM, -ROOM, 2 * ROOM, 2 * ROOM); c.beginPath(); c.arc(0, 0, R, 0, 6.3); c.fillStyle = 'rgba(12,35,64,.3)'; c.fill(); c.lineWidth = a.run ? 3 : 2; c.strokeStyle = a.run ? '#f2a900' : 'rgba(255,255,255,.8)'; c.stroke(); c.beginPath(); c.arc(a.x * k, a.y * k, 23, 0, 6.3); c.fillStyle = 'rgba(255,255,255,.9)'; c.fill(); c.lineWidth = 1.5; c.strokeStyle = 'rgba(12,35,64,.5)'; c.stroke();
  }
}
