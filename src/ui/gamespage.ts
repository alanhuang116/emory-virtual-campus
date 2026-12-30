import type { Game } from '../play/contracts.ts';
import type { App, Page } from './app.ts';
import { h } from './dom.ts';
import { pick, t } from './i18n.ts';
import { icon, type IconName } from './icons.ts';
import { kbd } from './keycaps.ts';

const ORDER = ['drone', 'guess', 'darts', 'trees', 'squirrel', 'bubbles', 'frisbee'];
/** What there is to do besides walking about. Nothing here begins by itself, and nothing has to be done: he opens this page, reads one line, and starts what he likes. */
export function gamesPage(app: App): Page {
  const on = app.host.play?.activity()?.hints.some((q) => q.key === 'G') ? app.host.play.activity()!.id : null, list = [...(app.host.play?.games?.() ?? [])].sort((a, b) => ORDER.indexOf(a.id) - ORDER.indexOf(b.id)), card = (g: Game): HTMLElement => h('li', { class: 'gm' }, h('i', { class: 'gm-sign' }, icon(g.icon as IconName)), h('div', { class: 'gm-words' }, h('h3', null, pick(g.name), g.id === 'drone' && !app.touch ? kbd('F') : null), h('p', null, pick(g.line)), h('p', { class: 'gm-best' }, pick(g.best ?? null))), h('button', { type: 'button', class: g.id === on ? 'btn' : 'btn main', 'data-game': g.id, 'aria-label': `${pick(g.name)}: ${t(g.id === on ? 'play.exit' : 'games.go')}`, disabled: !app.started, onclick: () => (g.id === on ? app.quits() : app.play(g.id)) }, t(g.id === on ? 'play.exit' : 'games.go')));
  return { el: h('div', { class: 'pg scroll' }, h('div', { class: 'sheet-wide' }, h('header', { class: 'intro' }, h('h2', { tabindex: '-1' }, t('games.lead')), h('p', null, t('games.note'))), list.length ? h('ul', { class: 'gms' }, list.map(card)) : h('p', { class: 'empty' }, t('games.none')))) };
}
