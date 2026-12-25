import './finest.css';
import { device } from '../core/quality.ts';
import type { QualityTier } from '../core/types.ts';
import { h, whole } from './dom.ts';
import { t } from './i18n.ts';

/** From light to rich, as in the settings. */
const TIERS: readonly QualityTier[] = ['mini', 'low', 'medium', 'high', 'ultra'];

/**
 * One card before the first step, for whoever does not see the campus in its finest quality: which one he has, that there is a finer one, and what to do if that stutters. Five bars say the same without words: blue as far as he has come,
 * yellow for the finest. Whoever has that already never sees this card, and nobody sees it a second time once he has answered (UISystem, `offer`).
 */
export class FinestCard {
  readonly el: HTMLElement; /** Where the focus belongs. */ readonly take: HTMLButtonElement; private title = h('h2', { id: 'fn-title' }); private bars = h('div', { class: 'fn-bars', 'aria-hidden': 'true' }, TIERS.map(() => h('i'))); private keep: HTMLElement;
  constructor(tier: QualityTier, on: { take(): void; keep(): void; settings(): void }) {
    this.take = h('button', { type: 'button', class: 'btn main', onclick: on.take }, t('finest.take')); this.keep = h('button', { type: 'button', class: 'btn', onclick: on.keep });
    this.el = h('div', { class: 'finest', role: 'dialog', 'aria-modal': 'true', 'aria-labelledby': 'fn-title', 'aria-describedby': 'fn-text' }, h('div', null, h('header', { class: 'bar' }, this.title), h('div', { class: 'fn-in' }, this.bars,
      h('p', { id: 'fn-text' }, whole(t('finest.how')), device.speed?.single ? ` ${t('finest.single')}` : null), h('div', { class: 'acts' }, this.take, this.keep, h('button', { type: 'button', class: 'link', onclick: on.settings }, t('finest.settings'))))));
    this.el.addEventListener('keydown', (e) => { if (e.repeat && /^(Enter|NumpadEnter|Space)$/.test(e.code)) e.preventDefault(); }); this.say(tier); // the key that brought him here may still be down
  }
  /** The quality that the campus has now; automatic may have thought better of it. */
  say(tier: QualityTier): void { const name = t(`set.${tier}`), n = TIERS.indexOf(tier); this.title.textContent = t('finest.now', { tier: name }); this.keep.textContent = t('finest.keep', { tier: name }); [...this.bars.children].forEach((b, i) => b.classList.toggle('on', i <= n)); }
}
