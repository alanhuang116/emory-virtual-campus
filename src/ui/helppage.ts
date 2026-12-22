import type { App, Page } from './app.ts';
import { h } from './dom.ts';
import { pick, t, type Key } from './i18n.ts';
import { icon } from './icons.ts';

const keys = (list: string) => list.split(' ').map((k) => h('kbd', null, k.startsWith('key.') ? t(k as Key) : k));
/** Every key at any time; what the bicycle or the disc can do comes first while one is using it. */
export function helpPage(app: App): Page {
  const row = (k: string, l: Key) => h('div', null, h('dt', null, keys(k)), h('dd', null, t(l))), act = app.started ? app.host.play?.activity() : null, block = (k: Key, ...rows: HTMLElement[]) => h('section', { class: k === 'help.now' ? 'block now' : 'block' }, h('h3', null, t(k)), h('dl', { class: 'keylist' }, rows));
  return { el: h('div', { class: 'pg scroll' }, h('div', { class: 'sheet-wide' }, h('header', { class: 'intro' }, h('h2', { tabindex: '-1' }, t('help.lead'))), h('div', { class: 'blocks three' },
    act?.hints.length ? block('help.now', ...act.hints.map((q) => h('div', null, h('dt', null, h('kbd', null, q.key)), h('dd', null, pick(q.text))))) : null,
    block('help.walk', row('W A S D', 'key.move'), row('key.shift', 'key.sprint'), row('C', 'key.walk'), row('key.space', 'key.jump'), row('key.mouse', 'key.look'), row('key.right', 'key.near'), row('key.wheel', 'key.zoom'), row('V', 'key.view')),
    block('help.see', row('N', 'key.names'), row('M', 'key.map'), row('G', 'key.guide'), row('Z', 'key.range')),
    block('help.do', row('E', 'key.use'), row('1 2 3 4', 'key.answer'), row('Q', 'key.gesture'), row('B', 'key.bell'), row('T', 'key.time'), row('P', 'key.photo'), row('H', 'key.help'), row('Esc', 'key.menu'))),
    h('div', { class: 'help-notes' }, h('p', null, icon('hand'), t('help.touch')), h('p', null, icon('pad'), t('help.pad'))),
    h('footer', { class: 'colophon' }, h('p', null, t('independent')), h('button', { type: 'button', class: 'link', onclick: () => app.openPage('credits') }, t('credits'))))) };
}
