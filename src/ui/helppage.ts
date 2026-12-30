import type { App, Page } from './app.ts';
import { logo } from './brand.ts';
import { h } from './dom.ts';
import { pick, t, type Key } from './i18n.ts';
import { icon, type IconName } from './icons.ts';
import { kbd } from './keycaps.ts';

const keys = (list: string) => list.split(' ').map((k) => (k.startsWith('key.') ? h('kbd', null, t(k as Key)) : kbd(k)));
const foot = (app: App) => h('footer', { class: 'colophon' }, logo(true), h('p', null, t('independent')), h('button', { type: 'button', class: 'link', onclick: () => app.openPage('credits') }, t('credits')));
/** With thumbs there are no keys to list, only places to touch. */
function hands(app: App): Page {
  const row = (ic: IconName, l: Key) => h('div', null, h('dt', null, h('i', { class: 'spot' }, icon(ic))), h('dd', null, t(l))), block = (k: Key, ...rows: HTMLElement[]) => h('section', { class: 'block' }, h('h3', null, t(k)), h('dl', { class: 'keylist byhand' }, rows));
  return { el: h('div', { class: 'pg scroll' }, h('div', { class: 'sheet-wide' }, h('header', { class: 'intro' }, h('h2', { tabindex: '-1' }, t('help.hands'))), h('div', { class: 'blocks three' },
    block('help.walk', row('walk', 'hand.walk'), row('lock', 'hand.lock'), row('locate', 'hand.look'), row('search', 'hand.pinch'), row('eye', 'lesson.see.how'), row('run', 'hand.run'), row('jump', 'hand.jump')), block('help.see', row('hand', 'hand.hold'), row('map', 'hand.map'), row('close', 'hand.end')),
    block('help.do', row('book', 'hand.use'), row('sky', 'key.time'), row('camera', 'key.photo'), row('drone', 'hand.drone'), row('wave', 'hand.wave'), row('menu', 'key.menu'))), h('div', { class: 'help-notes' }, h('p', null, icon('pad'), t('help.pad'))), foot(app))) };
}
/** Going from picture to picture (src/views/pictures.ts). */
function pictures(app: App): Page {
  const row = (k: string | IconName, l: Key) => h('div', null, h('dt', null, app.touch ? h('i', { class: 'spot' }, icon(k as IconName)) : keys(k)), h('dd', null, t(l))), block = (k: Key, ...rows: HTMLElement[]) => h('section', { class: 'block' }, h('h3', null, t(k)), h('dl', { class: app.touch ? 'keylist byhand' : 'keylist' }, rows));
  return { el: h('div', { class: 'pg scroll' }, h('div', { class: 'sheet-wide' }, h('header', { class: 'intro' }, h('h2', { tabindex: '-1' }, t('pic.title'))), h('div', { class: 'blocks three' },
    ...(app.touch ? [block('help.walk', row('ahead', 'pic.tap'), row('locate', 'pic.swipe'), row('search', 'pic.pinch')), block('help.see', row('hand', 'hand.hold'), row('map', 'hand.map'), row('close', 'hand.end')), block('help.do', row('book', 'pic.sign'), row('menu', 'key.menu'))]
      : [block('help.walk', row('W S', 'pic.go'), row('key.shift', 'key.faster'), row('W W', 'key.twice'), row('C', 'key.walk'), row('A D', 'pic.turn'), row('key.mouse', 'pic.arrow'), row('key.mouse', 'pic.drag'), row('key.wheel', 'pic.zoom')), block('help.see', row('N', 'key.names'), row('M', 'key.map'), row('G', 'guide.menu'), row('Z', 'key.range')), block('help.do', row('E', 'pic.read'), row('H', 'key.help'), row('Esc', 'key.menu'))])), foot(app))) };
}
/** Every key at any time; what the bicycle or the disc can do comes first while one is using it. */
export function helpPage(app: App): Page {
  if (app.pictures) return pictures(app); if (app.touch) return hands(app);
  const row = (k: string, l: Key) => h('div', null, h('dt', null, keys(k)), h('dd', null, t(l))), act = app.started ? app.host.play?.activity() : null, block = (k: Key, ...rows: HTMLElement[]) => h('section', { class: k === 'help.now' ? 'block now' : 'block' }, h('h3', null, t(k)), h('dl', { class: 'keylist' }, rows));
  return { el: h('div', { class: 'pg scroll' }, h('div', { class: 'sheet-wide' }, h('header', { class: 'intro' }, h('h2', { tabindex: '-1' }, t('help.lead'))), h('div', { class: 'blocks three' },
    act?.hints.length ? block('help.now', ...act.hints.map((q) => h('div', null, h('dt', null, kbd(q.key)), h('dd', null, pick(q.text))))) : null,
    block('help.walk', row('W A S D', 'key.move'), row('key.shift', 'key.sprint'), row('W W', 'key.twice'), row('C', 'key.walk'), row('key.space', 'key.jump'), row('key.mouse', 'key.look'), row('key.right', 'key.near'), row('key.wheel', 'key.zoom'), row('V', 'key.view')),
    block('help.see', row('N', 'key.names'), row('M', 'key.map'), row('G', 'key.guide'), row('Z', 'key.range')),
    block('help.do', row('E', 'key.use'), row('1 2 3 4', 'key.answer'), row('Q', 'key.gesture'), row('F', 'key.drone'), row('B', 'key.bell'), row('T', 'key.time'), row('P', 'key.photo'), row('H', 'key.help'), row('Esc', 'key.menu'))),
    h('div', { class: 'help-notes' }, h('p', null, icon('pad'), t('help.pad'))), foot(app))) };
}
