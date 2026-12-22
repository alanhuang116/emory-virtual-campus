import type { App, Page } from './app.ts';
import type { VisitTopic } from './content.ts';
import { h, roving } from './dom.ts';
import { date, pick, t } from './i18n.ts';
import { outLink, prose, sourceList } from './sheet.ts';

/** Practical information for a real visit, one topic at a time, each with the day it was checked. */
export function visitPage(app: App, arg?: string): Page {
  const topics = app.content.visit; if (!topics.length) return { el: h('div', { class: 'pg' }, h('p', { class: 'empty' }, t('visit.empty'))) };
  let now = topics.find((v) => v.id === arg) ?? topics[0]; const article = h('article', { class: 'topic', tabindex: '-1', 'aria-live': 'polite' }), scroller = h('div', { class: 'topic-scroll' }, article);
  const nav = h('nav', { class: 'topics', 'aria-label': t('visit.title') }, topics.map((v) => h('button', { type: 'button', 'data-id': v.id, onclick: () => { show(v); app.sound('tick'); } }, pick(v.title)))); roving(nav, 'button');
  function show(v: VisitTopic): void {
    now = v; for (const b of nav.children) { const on = (b as HTMLElement).dataset.id === v.id; if (on) b.setAttribute('aria-current', 'true'); else b.removeAttribute('aria-current'); (b as HTMLElement).tabIndex = on ? 0 : -1; }
    article.replaceChildren(h('h2', null, pick(v.title)), h('div', { class: 'prose' }, prose(pick(v.body))), v.links.length ? h('ul', { class: 'links' }, v.links.map((l) => h('li', null, outLink(pick(l.label), l.url)))) : '', v.checkedOn ? h('p', { class: 'when' }, t('visit.checked', { date: date(v.checkedOn) })) : '', sourceList(v.sources) ?? ''); scroller.scrollTop = 0;
  }
  show(now); return { el: h('div', { class: 'pg split visit' }, h('div', { class: 'side' }, h('div', { class: 'intro' }, h('h2', null, t('visit.title')), h('p', null, t('visit.lead'))), nav), scroller), state: () => now.id };
}
