import type { Gesture, Play, TalkView } from '../play/contracts.ts';
import { Flag, h } from './dom.ts';
import type { UiSound } from './host.ts';
import { pick, t } from './i18n.ts';
import { icon, type IconName } from './icons.ts';
import { cap } from './keycaps.ts';
import { press, through, type Eyes, type Give } from './press.ts';

/** What the camera counts with while nobody talks (src/player/camera.ts). */
const REST = 0.38;

/** The key of a choice; on a controller there are no numbers, and A takes the marked one. */
const keycap = (k: string): HTMLElement => h('kbd', null, h('span', { class: 'by-key', 'data-cap': k }, cap(k)), h('span', { class: 'by-pad' }, 'A'));

/** A conversation in the lower third: who speaks on the blue bar, what they say, up to four answers. Keys 1–4, E or Enter for the marked one, wheel and arrows to mark, mouse and thumb. */
export class TalkBox {
  readonly el: HTMLElement; private body: HTMLElement; private who = h('b'); private role = h('span'); private line = h('p', { class: 'tk-line' }); /** The numbers at the end of a game. */ private marks = h('dl', { class: 'tk-marks' }); private list = h('ol', { class: 'tk-answers' }); private shown = -1; private at = 0; private n = 0; private view: TalkView | null = null; private up: Flag; /** Share of the picture's height under the box, as the camera has been told, and as it is. */ private told = REST; private cover = REST;
  constructor(private play: () => Play | undefined, private on: { sound(s: UiSound): void; /** So much of the picture is covered from above and from below: the camera keeps the face clear of it. */ frame(above: number, below: number): void; give: Give }) { this.body = h('div', { class: 'tk-body' }, this.marks, this.line, this.list); this.el = h('div', { class: 'talk', role: 'dialog', 'aria-live': 'polite' }, h('header', { class: 'bar' }, this.who, this.role), this.body); through(this.el, on.give); this.up = new Flag(this.el, 'on'); new ResizeObserver(() => this.measure()).observe(this.el); }
  get open(): boolean { return this.view !== null; }
  language(): void { this.shown = -1; }
  /** `v` is null while nobody talks to the visitor. */
  show(v: TalkView | null): void {
    if (!v) { if (this.view) { this.view = null; this.cover = REST; this.shown = -1; this.up.set(false); this.on.sound('close'); } return; } if (v.id === this.shown) return; const first = !this.view; this.view = v; this.shown = v.id; this.who.textContent = pick(v.who); this.role.textContent = pick(v.role); this.line.textContent = pick(v.line); this.marks.replaceChildren(...(v.figures ?? []).map((q) => h('div', { class: q.best ? 'best' : '' }, h('dt', null, pick(q.label)), h('dd', null, q.value)))); this.marks.hidden = !v.figures?.length; this.el.setAttribute('aria-label', t('talk.with', { name: pick(v.who) })); this.n = v.choices.length;
    const id = v.id, row = (i: number, k: string, text: string, cls = '') => { const b = h('button', { type: 'button', class: cls, tabindex: '-1', onpointermove: () => { if (this.at !== i) this.mark(i); } }, keycap(k), h('span', null, text)); press(b, { tap: () => { if (this.view?.id === id) this.choose(i); } }, undefined, this.on.give); return h('li', { style: { '--i': String(i) } }, b); }; // the answer to this line, not to the next one
   
    this.list.replaceChildren(...(this.n ? v.choices.map((c, i) => row(i, String(i + 1), pick(c.text), c.leave ? 'leave' : '')) : [row(0, 'E', t('hud.goon'), 'go')])); this.mark(0); this.line.classList.remove('in'); if (!first) void this.line.offsetWidth; this.line.classList.add('in'); this.up.set(true); this.on.sound(first ? 'open' : 'page'); this.measure(); if (first) this.on.frame(0, (this.told = this.cover));
  }
  private measure(): void { const p = this.el.offsetParent, b = this.body; if (!this.view || !p) return; this.cover = Math.min(0.8, 1 - this.el.offsetTop / p.clientHeight); this.el.classList.toggle('long', b.scrollHeight > b.clientHeight + 1); /* then a finger that slides up and down reads on */ }
  /** The camera follows what it is told at once, so it is told little by little when the box grows or goes. */
  update(dt: number, quick: boolean): void { const d = this.cover - this.told; if (!d) return; this.told = quick || Math.abs(d) < 0.002 ? this.cover : this.told + d * (1 - Math.exp(-dt * 7)); this.on.frame(0, this.told); }
  private mark(i: number): void { this.at = i; [...this.list.children].forEach((li, j) => li.firstElementChild!.classList.toggle('at', j === i && this.n > 0)); }
  move(d: number): void { if (this.n > 1) { this.mark((this.at + d + this.n) % this.n); this.on.sound('tick'); } }
  /** A tap somewhere on the picture: yes, go on; but it never picks one of several answers. */
  pass(): void { if (this.n < 2) this.choose(0); }
  choose(i = this.at): void { if (!this.view || (this.n && i >= this.n)) return; this.on.sound('select'); this.play()?.choose(this.n ? i : 0); }
}

/** Key Q: a row of gestures. Q again or the wheel moves on, a number or E does it; it goes away by itself. */
export class GestureBar {
  readonly el = h('div', { class: 'gestures', role: 'menu' }); private at = 0; private left = 0; private list: readonly Gesture[] = []; private up = new Flag(this.el, 'on');
  constructor(private play: () => Play | undefined, private on: { sound(s: UiSound): void; eyes: Eyes; /** The page of games, which belongs to the interface. */ games(): void }) {}
  get open(): boolean { return this.left > 0; }
  toggle(): void { if (this.open) { this.move(1); return; } this.list = this.play()?.gestures() ?? []; if (!this.list.length) return; this.left = 5; this.el.replaceChildren(...this.list.map((g, i) => { const b = h('button', { type: 'button', role: 'menuitem', tabindex: '-1', 'data-gesture': g.id }, icon(g.id as IconName), h('span', null, pick(g.name)), keycap(String(i + 1))); press(b, { tap: () => this.choose(i) }, this.on.eyes); return b; })); this.mark(0); this.up.set(true); this.on.sound('open'); }
  private mark(i: number): void { this.at = i; [...this.el.children].forEach((b, j) => b.classList.toggle('at', j === i)); }
  move(d: number): void { if (!this.open) return; this.left = 5; this.mark((this.at + d + this.list.length) % this.list.length); this.on.sound('tick'); }
  choose(i = this.at): void { const g = this.list[i]; if (!this.open || !g) return; this.close(); this.on.sound('select'); if (g.id === 'games') this.on.games(); else this.play()?.gesture(g.id); }
  close(): void { this.left = 0; this.up.set(false); }
  update(dt: number): void { if (this.left > 0 && (this.left -= dt) <= 0) this.up.set(false); }
}
