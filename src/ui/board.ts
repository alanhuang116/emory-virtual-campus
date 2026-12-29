import type { Board } from '../play/contracts.ts';
import { Flag, h, Said } from './dom.ts';
import { pick } from './i18n.ts';

/** A few numbers about the game that is being played, at the upper left. The page is only written where a word has really changed: one style or word in a frame costs a phone two milliseconds. */
export class BoardBox {
  readonly el: HTMLElement; private title = h('b'); private list = h('dl'); private note = h('p'); private of: Board | null = null; private rows: { label: Said; value: Said; hot: Flag }[] = []; private name: Said; private hint: Said; private bare: Flag;
  constructor() { this.el = h('div', { class: 'board' }, this.title, this.list, this.note); this.name = new Said(this.title); this.hint = new Said(this.note); this.bare = new Flag(this.note, 'none'); }
  language(): void { this.of = null; }
  show(b: Board | null): void {
    if (b === this.of) return; this.of = b; if (!b) return; this.name.set(pick(b.title)); const s = pick(b.note); this.hint.set(s); this.bare.set(!s);
    if (b.rows.length !== this.rows.length) { this.rows = []; this.list.className = 'n' + b.rows.length; this.list.replaceChildren(...b.rows.map(() => { const label = h('dt'), value = h('dd'), row = h('div', null, label, value); this.rows.push({ label: new Said(label), value: new Said(value), hot: new Flag(row, 'hot') }); return row; })); }
    for (const [i, r] of b.rows.entries()) { const q = this.rows[i]; q.label.set(pick(r.label)); q.value.set(r.value); q.hot.set(!!r.hot); }
  }
}
