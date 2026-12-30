import type { Sight } from '../play/drone/sight.ts';
import { Flag, h, s as svg, Said } from './dom.ts';
import { t } from './i18n.ts';
import { icon } from './icons.ts';
import { type Eyes, press } from './press.ts';
import { read, write } from './store.ts';

/**
 * One press, and he sits down with his drone. With a mouse it is a round sign below at the right, across from the round map and made like it, and it always stands there, whatever he does on foot, on wheels, on a bench or in a talk: that comes to its end first.
 * With thumbs it is a button under the row at the top, there whenever he could start; yellow and with its name until he has flown for the first time, from then on its sign is enough. While the battery is on its charger it says how far that has come, and so does its rim.
 */
export class FlyButton {
  readonly el: HTMLButtonElement; private word = h('span'); private said = new Said(this.word); /** The rim: so much of the battery is full, in hundredths. */ private rim = svg('circle', { cx: 50, cy: 50, r: 48.7, pathLength: 100 }); private full = -1; private shows: Flag; private fresh: Flag; private waits: Flag; private flown = read('flown', false);
  constructor(key: HTMLElement, tap: () => void, eyes: Eyes) {
    this.el = h('button', { type: 'button', class: 'fly', tabindex: '-1', 'data-hand': 'drone', 'data-ta': 'dr.title', 'aria-label': t('dr.title') }, key, icon('drone'), svg('svg', { class: 'rim', viewBox: '0 0 100 100', 'aria-hidden': 'true', focusable: 'false' }, this.rim), this.word); this.shows = new Flag(this.el, 'on'); this.fresh = new Flag(this.el, 'fresh'); this.waits = new Flag(this.el, 'waits');
    press(this.el, { tap }, eyes); this.el.addEventListener('mousedown', (e) => e.preventDefault()); /* it never takes the focus, or the space bar would press it once more */
  }
  get on(): boolean { return this.shows.on; }
  /** `free`: nothing else stands or happens here. */
  update(s: Sight | undefined, free: boolean): void {
    this.shows.set(!!s && free && s.phase === 'off'); if (!s) return; if (s.phase === 'fly' && !this.flown) write('flown', (this.flown = true)); const { cell: c } = s;
    const n = c.spent ? Math.round(c.level * 100) : 100;
    this.fresh.set(!this.flown); this.waits.set(c.spent); this.said.set(c.spent ? t('dr.charging', { n }) : t('dr.short')); if (n !== this.full) this.rim.setAttribute('stroke-dasharray', `${(this.full = n)} 100`);
  }
}
