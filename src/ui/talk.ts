import type { Gesture, Play, TalkView } from '../play/contracts.ts';
import { h } from './dom.ts';
import type { UiSound } from './host.ts';
import { pick, t } from './i18n.ts';
import { icon, type IconName } from './icons.ts';

const flag = (el: Element, c: string, on: boolean) => { if (el.classList.contains(c) !== on) el.classList.toggle(c, on); };

/** A conversation in the lower third: who speaks on the blue bar, what they say, up to four answers. Keys 1–4, E or Enter for the marked one, wheel and arrows to mark, mouse and thumb. */
export class TalkBox {
  readonly el: HTMLElement; private who = h('b'); private role = h('span'); private line = h('p', { class: 'tk-line' }); private list = h('ol', { class: 'tk-answers' }); private shown = -1; private at = 0; private n = 0; private view: TalkView | null = null;
  constructor(private play: () => Play | undefined, private on: { sound(s: UiSound): void; touch: boolean }) { this.el = h('div', { class: 'talk', role: 'dialog', 'aria-live': 'polite' }, h('header', { class: 'bar' }, this.who, this.role), h('div', { class: 'tk-body' }, this.line, this.list)); }
  get open(): boolean { return this.view !== null; }
  language(): void { this.shown = -1; }
  /** `v` is null while nobody talks to the visitor. */
  show(v: TalkView | null): void {
    if (!v) { if (this.view) { this.view = null; this.shown = -1; flag(this.el, 'on', false); this.on.sound('close'); } return; } if (v.id === this.shown) return; const first = !this.view; this.view = v; this.shown = v.id; this.who.textContent = pick(v.who); this.role.textContent = pick(v.role); this.line.textContent = pick(v.line); this.el.setAttribute('aria-label', t('talk.with', { name: pick(v.who) })); this.n = v.choices.length;
    const key = (k: string) => (this.on.touch ? null : h('kbd', null, k)), row = (i: number, k: string, text: string, cls = '') => h('li', { style: { '--i': String(i) } }, h('button', { type: 'button', class: cls, tabindex: '-1', onclick: () => this.choose(i), onpointermove: () => { if (this.at !== i) this.mark(i); } }, key(k), h('span', null, text)));
    this.list.replaceChildren(...(this.n ? v.choices.map((c, i) => row(i, String(i + 1), pick(c.text), c.leave ? 'leave' : '')) : [row(0, 'E', t('hud.goon'), 'go')])); this.mark(0); this.line.classList.remove('in'); if (!first) void this.line.offsetWidth; this.line.classList.add('in'); flag(this.el, 'on', true); this.on.sound(first ? 'open' : 'page');
  }
  private mark(i: number): void { this.at = i; [...this.list.children].forEach((li, j) => flag(li.firstElementChild!, 'at', j === i && this.n > 0)); }
  move(d: number): void { if (this.n > 1) { this.mark((this.at + d + this.n) % this.n); this.on.sound('tick'); } }
  choose(i = this.at): void { if (!this.view || (this.n && i >= this.n)) return; this.on.sound('select'); this.play()?.choose(this.n ? i : 0); }
}

/** Key Q: a row of gestures. Q again or the wheel moves on, a number or E does it; it goes away by itself. */
export class GestureBar {
  readonly el = h('div', { class: 'gestures', role: 'menu' }); private at = 0; private left = 0; private list: readonly Gesture[] = [];
  constructor(private play: () => Play | undefined, private on: { sound(s: UiSound): void; touch: boolean }) {}
  get open(): boolean { return this.left > 0; }
  toggle(): void { if (this.open) { this.move(1); return; } this.list = this.play()?.gestures() ?? []; if (!this.list.length) return; this.left = 5; this.el.replaceChildren(...this.list.map((g, i) => h('button', { type: 'button', role: 'menuitem', tabindex: '-1', onclick: () => this.choose(i) }, icon(g.id as IconName), h('span', null, pick(g.name)), this.on.touch ? null : h('kbd', null, i + 1)))); this.mark(0); flag(this.el, 'on', true); this.on.sound('open'); }
  private mark(i: number): void { this.at = i; [...this.el.children].forEach((b, j) => flag(b, 'at', j === i)); }
  move(d: number): void { if (!this.open) return; this.left = 5; this.mark((this.at + d + this.list.length) % this.list.length); this.on.sound('tick'); }
  choose(i = this.at): void { const g = this.list[i]; if (!this.open || !g) return; this.close(); this.on.sound('select'); this.play()?.gesture(g.id); }
  close(): void { if (this.left > 0) { this.left = 0; flag(this.el, 'on', false); } }
  update(dt: number): void { if (this.left > 0 && (this.left -= dt) <= 0) flag(this.el, 'on', false); }
}
