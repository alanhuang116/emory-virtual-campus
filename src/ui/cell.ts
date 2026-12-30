import type { Sight } from '../play/drone/sight.ts';
import { Flag, h } from './dom.ts';
import { t } from './i18n.ts';
import { type Eyes, press } from './press.ts';

/**
 * The battery of the drone, above at the left: how full it is, how long one can still fly, and on its scale a golden mark for what the way home will take.
 * It is a button: touched once, it says what it is there for; touched again, the drone comes home. Nothing of it is written more than once a second.
 */
export class Cell {
  readonly el: HTMLButtonElement; private fill = h('i'); private mark = h('b'); private full = h('span', { class: 'c-full' }); private left = h('span', { class: 'c-left' }); private was = ''; private low: Flag; private last: Flag;
  constructor(tap: () => void, eyes: Eyes) { this.el = h('button', { type: 'button', class: 'cell', tabindex: '-1', 'data-hand': 'battery' }, h('span', { class: 'c-body', 'aria-hidden': 'true' }, this.fill, this.mark), this.full, this.left); this.low = new Flag(this.el, 'low'); this.last = new Flag(this.el, 'last'); press(this.el, { tap }, eyes); }
  language(): void { this.was = ''; }
  update(s: Sight): void {
    const { cell: c } = s, home = s.phase === 'home', n = Math.round(c.level * 100), l = Math.ceil(c.left), m = Math.round(c.need * 100), is = `${n} ${home ? '' : l} ${m} ${c.stage}${c.forced ? 1 : 0}`; if (is === this.was) return; this.was = is;
    this.fill.style.transform = `scaleX(${c.level.toFixed(3)})`; this.mark.style.transform = `translateX(${m}%)`; this.full.textContent = `${n}%`; this.left.textContent = home ? '' : `${Math.floor(l / 60)}:${String(l % 60).padStart(2, '0')}`; this.el.setAttribute('aria-label', `${t('dr.cell')} ${n}%`); this.low.set(c.stage === 1); this.last.set(c.stage === 2 || c.forced);
  }
}
