import type { Cue } from '../play/contracts.ts';
import { Flag, h, Said } from './dom.ts';
import { pick } from './i18n.ts';
import { icon, setIcon, type IconName } from './icons.ts';

/**
 * What there is to do at this moment in a game, large, in the middle below: a sign that shows what the hand does, one short sentence, and small letters for whoever wants to know more.
 * A game that explains itself here, step by step, needs no page of instructions. The page is only written where something has really changed.
 */
export class CueBox {
  readonly el: HTMLElement; private sign = icon('check'); private head = h('b'); private line = h('span'); private more = h('span', { class: 'cue-more' }); private word = h('span'); private cap: HTMLElement; private next: HTMLElement; private of: Cue | null = null; private says: Said[]; private bare: Flag; private good: Flag; private calls: Flag; private ends: Flag; private keyed = '';
  /** `key`: a key as it is called on what he plays with. */
  constructor(private key: (k: string, pad?: string) => HTMLElement) {
    this.cap = key('key.left', 'A'); this.next = h('div', { class: 'cue-next' }, this.cap, this.word); this.el = h('div', { class: 'cue' }, h('i', { class: 'cue-sign' }, this.sign), h('div', { class: 'cue-words', role: 'status', 'aria-live': 'polite' }, this.head, this.line, this.more), this.next);
    this.says = [this.head, this.line, this.more, this.word].map((e) => new Said(e)); this.bare = new Flag(this.el, 'bare'); this.good = new Flag(this.el, 'good'); this.calls = new Flag(this.el, 'calls'); this.ends = new Flag(this.el, 'goes');
  }
  language(): void { this.of = null; }
  show(c: Cue | null): void {
    if (c === this.of) return; this.of = c; if (!c) return; const { sign, next: n } = c, s = sign ?? (c.good ? 'check' : ''); [c.text, c.line, c.more, n?.text].forEach((t, i) => this.says[i].set(pick(t))); if (s) setIcon(this.sign, s as IconName);
    this.bare.set(!s); this.good.set(!!c.good); this.calls.set(/-(up|down)$/.test(s)); this.ends.set(!!n); const k = n ? `${n.key}|${n.pad ?? ''}` : ''; if (n && k !== this.keyed) { this.keyed = k; const e = this.key(n.key, n.pad); this.cap.replaceWith(e); this.cap = e; }
  }
}
