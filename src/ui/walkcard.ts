import type { App } from './app.ts';
import type { Walk } from './content.ts';
import { h, tx } from './dom.ts';
import { heading, pick, t } from './i18n.ts';
import { icon } from './icons.ts';
import { press } from './press.ts';
import { prose } from './sheet.ts';

/** What there is to know at a stop of a walk: a small label while one stands there. Nothing to press: walking on is enough. On a phone it begins with three lines, and a finger opens the rest. */
export class WalkCard {
  readonly el = h('aside', { class: 'card', 'aria-live': 'polite' }); /** Id of the place it speaks about. */ place = ''; private at: { w: Walk; i: number } | null = null;
  show(app: App, w: Walk, i: number): void {
    const p = app.place(w.stops[i].placeId)!, last = i === w.stops.length - 1; this.place = p.id; this.at = { w, i };
    const x = h('button', { type: 'button', class: 'x', tabindex: '-1', 'aria-label': t('close') }, icon('close')), more = h('button', { type: 'button', class: 'card-more', tabindex: '-1', 'aria-expanded': 'false' }, tx('span', 'card.more'), icon('next')); press(x, { tap: () => this.hide() }); press(more, { tap: () => { const on = this.fold(!this.el.classList.contains('full')), s = more.firstElementChild as HTMLElement; more.setAttribute('aria-expanded', String(on)); s.dataset.t = on ? 'card.less' : 'card.more'; s.textContent = t(on ? 'card.less' : 'card.more'); if (!on) this.el.querySelector('.card-in')!.scrollTop = 0; } }); this.fold(false);
    this.el.replaceChildren(h('header', { class: 'bar' }, h('p', { class: 'cap' }, t('walks.stop', { i: i + 1, n: w.stops.length })), h('h2', null, heading(p.name))), x, h('div', { class: 'card-in' }, h('div', { class: 'prose' }, prose(pick(w.stops[i].narration))), last ? h('p', { class: 'note' }, icon('check'), t('walks.done')) : ''), more);
    this.el.classList.add('on');
  }
  retell(app: App): void { if (this.open && this.at) this.show(app, this.at.w, this.at.i); }
  /** Opened wide it has the view for itself; what else is written there waits. */
  private fold(wide: boolean): boolean { this.el.classList.toggle('full', wide); this.el.closest('.hud')?.classList.toggle('reading', wide); return wide; }
  hide(): void { this.el.classList.remove('on'); this.fold(false); }
  get open(): boolean { return this.el.classList.contains('on'); }
}
