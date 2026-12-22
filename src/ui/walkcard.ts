import type { App } from './app.ts';
import type { Walk } from './content.ts';
import { h } from './dom.ts';
import { heading, pick, t } from './i18n.ts';
import { icon } from './icons.ts';
import { prose } from './sheet.ts';

/** What there is to know at a stop of a walk: a small label at the right while one stands there. Nothing to press: walking on is enough. */
export class WalkCard {
  readonly el = h('aside', { class: 'card', 'aria-live': 'polite' }); /** Id of the place it speaks about. */ place = ''; private at: { w: Walk; i: number } | null = null;
  show(app: App, w: Walk, i: number): void {
    const p = app.place(w.stops[i].placeId)!, last = i === w.stops.length - 1; this.place = p.id; this.at = { w, i };
    this.el.replaceChildren(h('header', { class: 'bar' }, h('p', { class: 'cap' }, t('walks.stop', { i: i + 1, n: w.stops.length })), h('h2', null, heading(p.name))), h('button', { type: 'button', class: 'x', tabindex: '-1', 'aria-label': t('close'), onclick: () => this.hide() }, icon('close')), h('div', { class: 'card-in' }, h('div', { class: 'prose' }, prose(pick(w.stops[i].narration))), last ? h('p', { class: 'note' }, icon('check'), t('walks.done')) : ''));
    this.el.classList.add('on');
  }
  retell(app: App): void { if (this.open && this.at) this.show(app, this.at.w, this.at.i); }
  hide(): void { this.el.classList.remove('on'); }
  get open(): boolean { return this.el.classList.contains('on'); }
}
