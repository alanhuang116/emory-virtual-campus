import { logo } from './brand.ts';
import { h, roving, trap } from './dom.ts';
import type { UIHost } from './host.ts';
import { t, type Key } from './i18n.ts';
import { icon, type IconName } from './icons.ts';
import { kbd } from './keycaps.ts';
import { outLink } from './sheet.ts';

/** The switch for the music, and what is playing: title and author, linked to the page it comes from. Silent about it in the pauses between two pieces. */
export function musicRow(on: boolean, set: (on: boolean) => void, audio: UIHost['audio']): { el: HTMLElement; free(): void } {
  const box = h('input', { type: 'checkbox', role: 'switch', id: 'menu-music', checked: on, onchange: () => { set(box.checked); look(); } }), line = h('small', { lang: 'en', 'aria-live': 'polite' }); let shown = '';
  const look = () => { const p = box.checked ? audio?.piece?.() ?? null : null, k = p ? p.source + p.title : ''; if (k === shown) return; shown = k; line.replaceChildren(...(p ? [outLink(`${p.title} – ${p.author}`, p.source, 'plain')] : [])); }; look(); const timer = setInterval(look, 1000);
  return { el: h('div', { class: 'menu-music' }, icon('music'), h('div', null, h('label', { for: 'menu-music' }, t('pause.music')), line), h('label', { class: 'check' }, box, h('i', { 'aria-hidden': 'true' }))), free: () => clearInterval(timer) };
}
export interface MenuItem { key: Key; /** In place of the words of the key. */ text?: string; icon: IconName; hint?: string; go: () => void }
/** The menu over the living view: a white page at the left edge under the blue bar. `here`: where one is and what the sky does. */
export class Menu {
  readonly el: HTMLElement; private free: () => void = () => undefined;
  constructor(items: MenuItem[], foot: HTMLElement[], here: [IconName, string] | null, private gone: () => void) {
    const list = h('nav', { class: 'menu-list' }, items.map((i, n) => h('button', { type: 'button', class: n ? (n === 1 ? 'after' : '') : 'first', 'data-key': i.key, onclick: i.go }, icon(i.icon), h('span', null, i.text ?? t(i.key)), i.hint ? kbd(i.hint) : null))); roving(list, 'button', false);
    this.el = h('section', { class: 'menu', role: 'dialog', 'aria-modal': 'true', 'aria-label': t('hud.menu') }, h('header', { class: 'bar' }, logo(), h('h1', null, t('title')), here ? h('p', { class: 'menu-here' }, icon(here[0]), h('span', null, here[1])) : null), list, h('footer', null, foot));
  }
  open(): void { this.free = trap(this.el, this.el.querySelector<HTMLElement>('.first')); }
  close(): void { this.gone(); this.free(); this.el.remove(); }
}
