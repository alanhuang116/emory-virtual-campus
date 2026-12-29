import { chapters } from '../audio/voices.ts';
import type { App } from './app.ts';
import type { Link, Place } from './content.ts';
import { group, groupKey } from './content.ts';
import { h } from './dom.ts';
import { getLang, heading, pick, t } from './i18n.ts';
import { icon, type IconName } from './icons.ts';
import { listen } from './listen.ts';
import { press } from './press.ts';

/** Telephone numbers stay on one line, and a phone can dial them. */
const phones = (text: string): (HTMLElement | string)[] => text.split(/\b(\d{3}-\d{3}-\d{4})\b/).map((x, i) => (i % 2 ? h('a', { class: 'plain tel', href: `tel:+1${x.replace(/-/g, '')}` }, x) : x));
/** Paragraphs and simple "- " lists from content text; never HTML. */
export function prose(text: string): HTMLElement[] {
  const out: HTMLElement[] = [];
  for (const block of text.split(/\n\s*\n/)) {
    let para: string[] = [], list: HTMLElement | null = null; const flush = () => { if (para.length) out.push(h('p', null, phones(para.join(' ')))); para = []; };
    for (const line of block.split('\n').map((x) => x.trim()).filter(Boolean)) {
      if (/^[-•*] /.test(line)) { flush(); if (!list) out.push((list = h('ul'))); list.append(h('li', null, phones(line.slice(2)))); } else { list = null; para.push(line); }
    }
    flush();
  }
  return out;
}
/** Long addresses and paths may break after a slash, a dot or a line, not in the middle of a word. */
export const soft = (text: string): (Node | string)[] => (text.match(/[^/_.-]*[/_.-]+|[^/_.-]+$/g) ?? [text]).flatMap((x, i) => (i ? [document.createElement('wbr'), x] : [x])); // without looking back: older Safaris cannot read that, and then the whole program is lost
const tail = (parts: (Node | string)[]): (Node | string)[] => [...parts.slice(0, -1), h('span', { class: 'nb' }, parts[parts.length - 1])];
/** A link that leaves the site. The sign for that never stands alone on a line: it keeps to the last word. */
export function outLink(label: string, url: string, cls = 'ext'): HTMLElement {
  if (!/^https?:/.test(url)) return h('span', null, label);
  return h('a', { class: cls, href: url, target: '_blank', rel: 'noopener noreferrer' }, ...(cls === 'plain' ? tail(/\s/.test(label) ? [label.slice(0, label.lastIndexOf(' ') + 1), label.slice(label.lastIndexOf(' ') + 1)] : soft(label)) : [h('span', null, label), icon('external')]), h('span', { class: 'sr' }, ` (${t('newTab')})`));
}
/** Icon and name of a place's category. */
export function category(p: Place): HTMLElement { const g = group(p.category); return h('p', { class: 'cat' }, icon((g === 'other' ? 'pin' : g) as IconName), t(groupKey(g))); }
/** On campus the signs are in English, so Chinese readers see both names. */
export function englishName(p: Place): HTMLElement | null { return getLang() === 'zh' && p.name.en && p.name.en !== p.name.zh ? h('p', { class: 'alt', lang: 'en' }, p.name.en) : null; }

/** What a visitor wants to know before walking up to a building: may I go in, and where is the way without steps. */
export function entry(p: Place): HTMLElement | null {
  const row = (ic: IconName, k: 'place.door' | 'place.access', text: string) => h('div', null, h('dt', null, icon(ic), t(k)), h('dd', null, phones(text))), door = pick(p.door?.text), free = pick(p.access);
  return door || free ? h('dl', { class: 'entry' }, door ? row(p.door!.open === 'public' || p.door!.open === 'guest' ? 'door' : 'card', 'place.door', door) : null, free ? row('wheel', 'place.access', free) : null) : null;
}

/** Where something is said: title as a link, then who published it. */
export function sourceList(list: readonly Link[]): HTMLElement | null { return list.length ? h('details', { class: 'src' }, h('summary', null, t('place.sources')), h('ol', null, list.map((q) => h('li', null, outLink(pick(q.label), q.url, 'plain'), q.by && !pick(q.label).includes(q.by) ? h('small', null, q.by) : null)))) : null; }

/** The place panel, set like a page of the university's own site: name on blue, lead, story, facts, tip, then where it all comes from. */
export function placeSheet(app: App, p: Place, onMap: boolean, close: () => void): HTMLElement {
  const section = (key: 'place.facts' | 'place.tip', cls: string, ...c: (HTMLElement | HTMLElement[])[]) => h('section', { class: cls }, h('h3', { class: 'cap' }, t(key)), c);
  const facts = p.facts.length ? section('place.facts', 'sh-facts', h('dl', { class: 'facts' }, p.facts.map((f) => h('div', null, h('dt', null, pick(f.label)), h('dd', null, phones(pick(f.value))))))) : null;
  const tip = p.visitorTip ? section('place.tip', 'tip', prose(pick(p.visitorTip))) : null;
  const spot = () => app.atlas?.spot(p) ?? { id: p.id, name: p.name, x: p.x, y: p.y, building: null };
  const btn = (cls: string, ic: IconName, label: string, go: () => void) => h('button', { type: 'button', class: cls, onclick: go }, icon(ic), h('span', null, label));
  const ear = listen(app, `place/${p.id}`, (l) => chapters(p, l), 'btn');
  const title = h('h2', { id: 'sheet-title', tabindex: '-1' }, heading(p.name)), strip = h('div', { class: 'sh-strip bar', 'aria-hidden': 'true' }, h('span', null, heading(p.name))), scroll = h('div', { class: 'sh-scroll', tabindex: '-1' },
    h('header', { class: 'sh-head bar' }, category(p), title, englishName(p)),
    h('div', { class: 'sh-body' }, ear?.el, pick(p.summary) ? h('p', { class: 'lede' }, pick(p.summary)) : null, h('div', { class: 'prose' }, prose(pick(p.about))), entry(p), facts, tip, p.link ? h('p', { class: 'official' }, outLink(t('place.official'), p.link)) : null, sourceList(p.sources)));
  const cross = h('button', { type: 'button', class: 'x sh-x', 'aria-label': t('close') }, icon('close')); press(cross, { tap: close }); // the sheet may still be sliding in: then the finger is on the cross when it comes down, but not when it goes up, and no click would come of it
  const sheet = h('article', { class: `sheet${onMap ? ' on-map' : ''}`, role: 'dialog', 'aria-labelledby': 'sheet-title' },
    cross, strip, scroll,
    h('footer', { class: 'sh-foot' }, btn('btn main', 'flag', t('map.guide'), () => app.guideTo(spot())), onMap ? btn('btn', 'teleport', t('map.go'), () => app.goTo(spot())) : btn('btn', 'map', t('place.show'), () => app.openPage('map', p.id))));
  new IntersectionObserver((es) => { const e = es[es.length - 1]; /* the first may date from before the sheet had a place */ sheet.classList.toggle('past', !e.isIntersecting && e.boundingClientRect.height > 0 && e.boundingClientRect.bottom < e.rootBounds!.top + 60); }, { root: scroll, rootMargin: '-8px 0px 0px' }).observe(title); return sheet;
}
